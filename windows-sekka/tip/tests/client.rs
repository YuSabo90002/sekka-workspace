// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The TIP's decisions against a real server: the key table, committing
//! before a forwarded key, a slow server, a server that goes away, and (on
//! Windows) servers started by two TIPs at once
//!
//! Every test drives [`Client`] the way TSF does: the test stage first, the
//! real stage only when the test stage said so, and a key that is not eaten
//! reaches the application after the edit is written. After each stage the
//! pending notice is taken and shown, as the text service does. A small
//! document model records what the application ends up with, in order, and
//! the notices the user saw.
//!
//! On every platform the server runs in this process; on Windows the same
//! tests also run over the pipe of a real `sekka-server.exe` (`cargo build
//! --workspace` first).

use sekka::dictionary::dict_format::write_dict;
use sekka::dictionary::DictEntry;
use sekka_protocol::{CallError, KeyInput, Output, Request, Response, Transport};
use sekka_server::{Server, ServerConfig};
use sekka_tip::client::{Client, ClientConfig, Connector, SERVER_DOWN_NOTICE};
use std::cell::{Cell, RefCell};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::time::{Duration, Instant};

const SHIFT: u32 = 0x1;
const CTRL: u32 = 0x4;

/// fcitx5-sekka's README key table: what is typed before Ctrl-J, and the
/// preedit Ctrl-J leaves
const KEY_TABLE: [(&str, &str); 4] = [
    ("kanji", "かんじ"),
    ("Kanji", "漢字"),
    ("kanJi", "感じ"),
    ("KAnji", "漢字"),
];

/// A scratch folder with a small master dictionary, removed on drop
struct Fixture {
    dir: PathBuf,
}

impl Fixture {
    fn new(name: &str) -> Fixture {
        let dir =
            std::env::temp_dir().join(format!("sekka-tip-test-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).expect("create the scratch folder");
        let words = |list: &[&str]| list.iter().map(|w| DictEntry::new(*w)).collect::<Vec<_>>();
        let mut entries = BTreeMap::new();
        entries.insert("かんじ".to_string(), words(&["漢字", "感じ", "幹事"]));
        entries.insert("かんj".to_string(), words(&["感"]));
        write_dict(&dir.join("master-dict.db"), &entries).expect("write the master dictionary");
        Fixture { dir }
    }

    fn master_dict(&self) -> PathBuf {
        self.dir.join("master-dict.db")
    }

    fn user_dict(&self) -> PathBuf {
        self.dir.join("user").join("user-dict.db")
    }

    fn config(&self) -> ServerConfig {
        ServerConfig {
            master_dict: Some(self.master_dict()),
            user_dict: Some(self.user_dict()),
            reply_delay: Duration::ZERO,
        }
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

fn press(vk: u32, ch: u32, ch_plain: u32, modifiers: u32) -> KeyInput {
    KeyInput {
        vk,
        scan_code: 0,
        extended: false,
        is_release: false,
        modifiers,
        ch,
        ch_plain,
    }
}

fn release(key: KeyInput) -> KeyInput {
    KeyInput {
        is_release: true,
        ..key
    }
}

fn letter(c: char) -> KeyInput {
    let shift = if c.is_ascii_uppercase() { SHIFT } else { 0 };
    press(c.to_ascii_uppercase() as u32, c as u32, c as u32, shift)
}

/// Ctrl+J as Windows reports it: `ToUnicodeEx` gives LF with Ctrl down
fn ctrl_j() -> KeyInput {
    press(0x4A, 0x0A, 'j' as u32, CTRL)
}

fn enter() -> KeyInput {
    press(0x0D, 0x0D, 0x0D, 0)
}

fn tab() -> KeyInput {
    press(0x09, 0x09, 0x09, 0)
}

/// What the application ends up with: the text written into it (commits and
/// the keys that reached it, in order) and the composition it shows; and the
/// notices popped up over it, in order
#[derive(Default)]
struct Document {
    text: String,
    preedit: String,
    cursor: u32,
    notices: Vec<String>,
}

/// One key through the client the way TSF calls it, returning the test
/// stage's answer and whether the real stage ate the key
fn tsf_key<C: Connector>(
    client: &mut Client<C>,
    doc: &mut Document,
    key: KeyInput,
    shown: &str,
) -> (bool, bool) {
    let tested = client.test_key(key);
    // The text service shows the notice after the test stage as well: a key
    // the test stage passes never reaches the real stage.
    doc.notices.extend(client.take_notice());
    let eaten = if tested {
        let action = client.process_key(key);
        if let Some(edit) = action.edit {
            doc.text.push_str(&edit.commit);
            doc.preedit = edit.preedit;
            doc.cursor = edit.cursor;
        }
        doc.notices.extend(client.take_notice());
        action.eaten
    } else {
        false
    };
    if !eaten && !key.is_release {
        doc.text.push_str(shown);
    }
    (tested, eaten)
}

/// Types ASCII letters, presses and releases
fn type_text<C: Connector>(client: &mut Client<C>, doc: &mut Document, text: &str) {
    for c in text.chars() {
        let key = letter(c);
        tsf_key(client, doc, key, &c.to_string());
        tsf_key(client, doc, release(key), "");
    }
}

/// A server in this process that tests can stop and start again
#[derive(Clone)]
struct InProcess {
    server: Rc<RefCell<Option<Server>>>,
    starts: Rc<Cell<usize>>,
}

impl InProcess {
    fn start(config: ServerConfig) -> InProcess {
        InProcess {
            server: Rc::new(RefCell::new(Some(Server::start(config)))),
            starts: Rc::new(Cell::new(0)),
        }
    }

    fn none() -> InProcess {
        InProcess {
            server: Rc::new(RefCell::new(None)),
            starts: Rc::new(Cell::new(0)),
        }
    }

    fn stop(&self) {
        if let Some(server) = self.server.borrow_mut().take() {
            server.shutdown();
        }
    }

    fn restart(&self, config: ServerConfig) {
        self.stop();
        *self.server.borrow_mut() = Some(Server::start(config));
    }
}

impl Connector for InProcess {
    fn connect(&mut self, _timeout: Duration) -> Result<Box<dyn Transport>, CallError> {
        match self.server.borrow().as_ref() {
            Some(server) => Ok(Box::new(server.connect_in_process())),
            None => Err(CallError::Disconnected),
        }
    }

    fn start_server(&mut self) {
        self.starts.set(self.starts.get() + 1);
    }
}

// --- bodies shared by the in-process and the pipe tests ---

/// Each row of the key table: the preedit after Ctrl-J, then Enter commits
/// it first and the Enter itself reaches the application
fn key_table<C: Connector>(mut new_client: impl FnMut() -> Client<C>) {
    for (typed, expected) in KEY_TABLE {
        let mut client = new_client();
        let mut doc = Document::default();
        type_text(&mut client, &mut doc, typed);
        assert_eq!(doc.preedit, typed, "{typed}: the romaji is the preedit");

        let (tested, eaten) = tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
        assert!(tested && eaten, "{typed}: Ctrl-J is eaten");
        assert_eq!(doc.preedit, expected, "{typed} + Ctrl-J");
        assert_eq!(
            doc.cursor as usize,
            expected.chars().count(),
            "{typed}: cursor at the end, in UTF-16 units"
        );
        assert_eq!(doc.text, "", "{typed}: Ctrl-J commits nothing");

        let (tested, eaten) = tsf_key(&mut client, &mut doc, enter(), "⏎");
        assert!(
            tested,
            "{typed}: the test stage takes Enter (commit, then forward)"
        );
        assert!(!eaten, "{typed}: Enter is not eaten (pfEaten=FALSE)");
        assert_eq!(
            doc.text,
            format!("{expected}⏎"),
            "{typed}: the word first, then Enter"
        );
        assert_eq!(doc.preedit, "", "{typed}: the composition is closed");
        assert!(doc.notices.is_empty(), "{typed}: {:?}", doc.notices);
    }
}

/// With no preedit, Ctrl-J and Enter are what libsekka makes of them: passed
/// on untouched, as on Linux
fn empty_preedit<C: Connector>(
    mut new_client: impl FnMut() -> Client<C>,
    mut raw: Box<dyn Transport>,
) {
    let timeout = Duration::from_secs(5);
    let hello = raw.call(
        &Request::Hello {
            version: sekka_protocol::PROTOCOL_VERSION,
        },
        timeout,
    );
    assert!(matches!(hello, Ok(Response::Hello { .. })), "{hello:?}");
    for (key, shown) in [(ctrl_j(), "^J"), (enter(), "⏎")] {
        let server = raw.call(&Request::ProcessKey(key), timeout);
        let Ok(Response::Output(server)) = server else {
            panic!("{server:?}");
        };
        assert_eq!(
            server,
            Output::default(),
            "{shown}: libsekka passes it and changes nothing"
        );

        let mut client = new_client();
        let mut doc = Document::default();
        let (tested, eaten) = tsf_key(&mut client, &mut doc, key, shown);
        assert!(!tested && !eaten, "{shown}: passed in the test stage");
        assert_eq!(doc.text, shown, "{shown}: the application gets the key");
        assert_eq!(doc.preedit, "");
        // An application that skips the test stage gets the same answer.
        let action = client.process_key(key);
        assert!(
            !action.eaten && action.edit.is_none(),
            "{shown}: {action:?}"
        );
    }
}

/// A server slower than the key budget: the key is not eaten and goes to the
/// application without waiting for the late answer, and the user is told once
fn slow_server<C: Connector>(mut client: Client<C>) {
    let mut doc = Document::default();
    let started = Instant::now();
    let (tested, eaten) = tsf_key(&mut client, &mut doc, letter('a'), "a");
    let waited = started.elapsed();
    assert!(!tested && !eaten, "the key passes");
    assert!(
        waited < Duration::from_millis(150),
        "gave up after the 100ms budget, not after the 150ms answer: {waited:?}"
    );
    assert_eq!(doc.text, "a", "the application gets the key");
    assert_eq!(
        doc.notices,
        [SERVER_DOWN_NOTICE],
        "told at the key the test stage passed"
    );

    let started = Instant::now();
    let action = client.process_key(letter('b'));
    assert!(!action.eaten, "the real stage alone passes it too");
    assert!(started.elapsed() < Duration::from_millis(150));
    assert_eq!(client.take_notice(), None, "told once per outage");
}

/// The server goes away while a preedit shows: the preedit is committed as it
/// is, the key and the keys after it reach the application, the user is told
/// once
fn server_lost<C: Connector>(mut client: Client<C>, stop: impl FnOnce()) -> (Client<C>, Document) {
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.preedit, "漢字");
    assert!(doc.notices.is_empty(), "{:?}", doc.notices);

    stop();

    let (tested, eaten) = tsf_key(&mut client, &mut doc, letter('a'), "a");
    assert!(tested, "the real stage gets the key to commit the preedit");
    assert!(!eaten, "the key goes on");
    assert_eq!(
        doc.text, "漢字a",
        "nothing typed is lost, and the order holds"
    );
    assert_eq!(doc.preedit, "", "the composition is closed");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE], "told at that key");

    type_text(&mut client, &mut doc, "bc");
    assert_eq!(doc.text, "漢字abc", "later keys pass");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE], "told once per outage");
    (client, doc)
}

// --- in process, on every platform ---

fn in_process_client(server: &InProcess) -> Client<InProcess> {
    Client::new(server.clone(), ClientConfig::default())
}

#[test]
fn e4_key_table_in_process() {
    let fixture = Fixture::new("e4-table");
    let server = InProcess::start(fixture.config());
    key_table(|| in_process_client(&server));
    server.stop();
}

#[test]
fn e4_empty_preedit_ctrl_j_and_enter_pass_in_process() {
    let fixture = Fixture::new("e4-empty");
    let server = InProcess::start(fixture.config());
    let raw = server.clone().connect(Duration::from_secs(5)).unwrap();
    empty_preedit(|| in_process_client(&server), raw);
    server.stop();
}

#[test]
fn e8_slow_server_key_passes_in_process() {
    let fixture = Fixture::new("e8-slow");
    let server = InProcess::start(ServerConfig {
        reply_delay: Duration::from_millis(150),
        ..fixture.config()
    });
    slow_server(in_process_client(&server));
    server.stop();
}

#[test]
fn e9_server_lost_commits_the_preedit_in_process() {
    let fixture = Fixture::new("e9-lost");
    let server = InProcess::start(fixture.config());
    let (mut client, mut doc) = server_lost(in_process_client(&server), || server.stop());

    // The server comes back: the next keys connect and convert again.
    server.restart(fixture.config());
    type_text(&mut client, &mut doc, "Kanji");
    assert!(client.is_connected());
    assert_eq!(doc.preedit, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.preedit, "漢字");
    assert_eq!(doc.text, "漢字abc");
    server.stop();
}

#[test]
fn commit_then_forward_tab_comes_after_the_word() {
    let fixture = Fixture::new("tab");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    let (tested, eaten) = tsf_key(&mut client, &mut doc, tab(), "⇥");
    assert!(
        tested && !eaten,
        "test stage TRUE, real stage pfEaten=FALSE"
    );
    assert_eq!(doc.text, "漢字⇥");
    assert_eq!(doc.preedit, "");
    server.stop();
}

#[test]
fn reset_forgets_the_preedit_without_writing() {
    let fixture = Fixture::new("reset");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    client.reset();
    assert_eq!(client.preedit(), "");
    let mut after = Document::default();
    type_text(&mut client, &mut after, "ka");
    assert_eq!(after.text, "", "nothing of the old preedit is written");
    assert_eq!(after.preedit, "ka");
    server.stop();
}

#[test]
fn a_server_notice_is_shown_once() {
    let fixture = Fixture::new("notice");
    let server = InProcess::start(ServerConfig {
        master_dict: Some(fixture.dir.join("missing").join("master-dict.db")),
        ..fixture.config()
    });
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "k");
    let [notice] = doc.notices.as_slice() else {
        panic!("the server's notice once: {:?}", doc.notices);
    };
    assert!(notice.contains("マスター辞書"), "{notice}");
    type_text(&mut client, &mut doc, "a");
    assert_eq!(doc.notices.len(), 1, "{:?}", doc.notices);
    server.stop();
}

#[test]
fn a_missing_server_is_started_at_most_once_per_interval() {
    let connector = InProcess::none();
    let mut client = Client::new(
        connector.clone(),
        ClientConfig {
            may_start_server: true,
            ..ClientConfig::default()
        },
    );
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "ab");
    assert_eq!(
        doc.text, "ab",
        "the keys pass without waiting for the server"
    );
    assert_eq!(connector.starts.get(), 1, "started once in five seconds");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE]);

    let mut forbidden = Client::new(connector.clone(), ClientConfig::default());
    let mut doc = Document::default();
    type_text(&mut forbidden, &mut doc, "c");
    assert_eq!(
        connector.starts.get(),
        1,
        "a TIP that may not start never does"
    );
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE]);
}

/// With no preedit and the server stopped, the test stage passes every key,
/// so the real stage never runs: the user is told at the first key all the
/// same, once, and not again late once the server is back
#[test]
fn a_down_server_is_told_at_the_first_passed_key() {
    let fixture = Fixture::new("down-first-key");
    let server = InProcess::none();
    let mut client = in_process_client(&server);
    let mut doc = Document::default();

    let (tested, eaten) = tsf_key(&mut client, &mut doc, letter('k'), "k");
    assert!(!tested && !eaten, "the key passes in the test stage");
    assert_eq!(doc.text, "k", "the application gets the key");
    assert_eq!(
        doc.notices,
        [SERVER_DOWN_NOTICE],
        "told at the first key, which never reached the real stage"
    );

    type_text(&mut client, &mut doc, "anji");
    assert_eq!(doc.text, "kanji", "later keys pass");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE], "told once per outage");

    server.restart(fixture.config());
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.preedit, "漢字", "converts once the server is back");
    assert!(
        doc.notices.is_empty(),
        "no stale notice once the server is back: {:?}",
        doc.notices
    );
    assert_eq!(client.take_notice(), None);
    server.stop();
}

// --- over the pipe of a real sekka-server.exe, on Windows ---

/// `target/<profile>/`: the nearest folder above this test's exe that holds
/// `sekka-server.exe` (see the server's tests)
#[allow(dead_code)] // used on Windows only
fn target_dir() -> PathBuf {
    let exe = std::env::current_exe().expect("the test's own path");
    let server = format!("sekka-server{}", std::env::consts::EXE_SUFFIX);
    exe.ancestors()
        .skip(1)
        .find(|dir| dir.join(&server).is_file())
        .or_else(|| exe.parent().and_then(Path::parent))
        .expect("the test exe sits under target/<profile>/")
        .to_path_buf()
}

#[cfg(windows)]
mod pipe {
    use super::*;
    use sekka_protocol::{current_user_sid, Endpoint, PipeClient};
    use sekka_tip::launch::{launch_server, LaunchedServer, PipeConnector};

    /// A `sekka-server.exe` on an endpoint of its own, ended on drop
    struct RunningServer {
        process: LaunchedServer,
        endpoint: Endpoint,
    }

    fn server_args(fixture: &Fixture, suffix: &str, delay_ms: u64) -> Vec<String> {
        vec![
            "--endpoint-suffix".to_string(),
            suffix.to_string(),
            "--master-dict".to_string(),
            fixture.master_dict().to_string_lossy().into_owned(),
            "--user-dict".to_string(),
            fixture.user_dict().to_string_lossy().into_owned(),
            "--reply-delay-ms".to_string(),
            delay_ms.to_string(),
        ]
    }

    fn endpoint(suffix: &str) -> Endpoint {
        Endpoint::for_user(&current_user_sid().expect("the user's SID"), Some(suffix))
    }

    fn server_exe() -> PathBuf {
        let exe = target_dir().join("sekka-server.exe");
        assert!(
            exe.is_file(),
            "{} (cargo build --workspace first)",
            exe.display()
        );
        exe
    }

    /// Waits until the endpoint accepts a connection
    fn wait_listening(endpoint: &Endpoint) {
        let deadline = Instant::now() + Duration::from_secs(20);
        loop {
            match PipeClient::connect(endpoint, Duration::from_secs(5)) {
                Ok(_) => return,
                Err(CallError::Disconnected) if Instant::now() < deadline => {
                    std::thread::sleep(Duration::from_millis(50));
                }
                Err(e) => panic!("connect to {}: {e}", endpoint.pipe_name),
            }
        }
    }

    impl RunningServer {
        fn start(fixture: &Fixture, name: &str, delay_ms: u64) -> RunningServer {
            let suffix = format!("tip-{}-{name}", std::process::id());
            let args = server_args(fixture, &suffix, delay_ms);
            let args: Vec<&str> = args.iter().map(String::as_str).collect();
            let process = launch_server(&server_exe(), &args).expect("start sekka-server.exe");
            let endpoint = endpoint(&suffix);
            wait_listening(&endpoint);
            RunningServer { process, endpoint }
        }

        fn client(&self) -> Client<PipeConnector> {
            let connector = PipeConnector::new(Some(self.endpoint.clone()), None, Vec::new());
            Client::new(connector, ClientConfig::default())
        }
    }

    impl Drop for RunningServer {
        fn drop(&mut self) {
            self.process.terminate();
            let _ = self.process.wait_exit(Duration::from_secs(10));
        }
    }

    #[test]
    fn e4_key_table_over_the_pipe() {
        let fixture = Fixture::new("e4-table-pipe");
        let server = RunningServer::start(&fixture, "e4-table", 0);
        key_table(|| server.client());
    }

    #[test]
    fn e4_empty_preedit_ctrl_j_and_enter_pass_over_the_pipe() {
        let fixture = Fixture::new("e4-empty-pipe");
        let server = RunningServer::start(&fixture, "e4-empty", 0);
        let raw = PipeClient::connect(&server.endpoint, Duration::from_secs(5)).unwrap();
        empty_preedit(|| server.client(), Box::new(raw));
    }

    #[test]
    fn e8_slow_server_key_passes_over_the_pipe() {
        let fixture = Fixture::new("e8-slow-pipe");
        let server = RunningServer::start(&fixture, "e8-slow", 150);
        slow_server(server.client());
    }

    #[test]
    fn e9_server_lost_commits_the_preedit_over_the_pipe() {
        let fixture = Fixture::new("e9-lost-pipe");
        let server = RunningServer::start(&fixture, "e9-lost", 0);
        let client = server.client();
        server_lost(client, || {
            server.process.terminate();
            assert!(server.process.wait_exit(Duration::from_secs(10)).is_some());
        });
    }

    /// Two TIPs start the server at the same moment: one server keeps
    /// running, the later one exits with 0 at once, and both TIPs connect
    #[test]
    fn e10_two_tips_starting_the_server_at_once_share_one() {
        let fixture = Fixture::new("e10-race");
        let suffix = format!("tip-{}-e10", std::process::id());
        let args = server_args(&fixture, &suffix, 0);
        let exe = server_exe();
        let barrier = std::sync::Barrier::new(2);
        let launched: Vec<LaunchedServer> = std::thread::scope(|scope| {
            let handles: Vec<_> = (0..2)
                .map(|_| {
                    scope.spawn(|| {
                        let args: Vec<&str> = args.iter().map(String::as_str).collect();
                        barrier.wait();
                        launch_server(&exe, &args).expect("start sekka-server.exe")
                    })
                })
                .collect();
            handles.into_iter().map(|h| h.join().unwrap()).collect()
        });

        // Wait for the later one to give up.
        let deadline = Instant::now() + Duration::from_secs(20);
        let mut exits = [None, None];
        while exits.iter().all(Option::is_none) && Instant::now() < deadline {
            for (exit, process) in exits.iter_mut().zip(&launched) {
                *exit = process.wait_exit(Duration::from_millis(50));
            }
        }
        let finished: Vec<_> = exits.iter().flatten().collect();
        assert_eq!(
            finished,
            [&0],
            "exactly one server exits, with 0: {exits:?}"
        );
        let survivor = &launched[exits.iter().position(Option::is_none).unwrap()];

        let endpoint = endpoint(&suffix);
        wait_listening(&endpoint);
        let tips: Vec<_> = (0..2)
            .map(|_| {
                let connector = PipeConnector::new(Some(endpoint.clone()), None, Vec::new());
                Client::new(connector, ClientConfig::default())
            })
            .collect();
        for mut client in tips {
            let mut doc = Document::default();
            type_text(&mut client, &mut doc, "Kanji");
            tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
            assert!(client.is_connected());
            assert_eq!(doc.preedit, "漢字");
        }
        assert_eq!(
            survivor.wait_exit(Duration::ZERO),
            None,
            "the one server is still running"
        );
        survivor.terminate();
        let _ = survivor.wait_exit(Duration::from_secs(10));
    }
}
