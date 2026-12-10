// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The TIP's decisions against a real server: the key table, committing
//! before a forwarded key, a slow server, a server that goes away, word
//! registration, and (on Windows) servers started by two TIPs at once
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
use sekka_protocol::{
    CallError, KeyInput, Output, PreeditState, Request, Response, Transport, PROTOCOL_VERSION,
};
use sekka_server::{Server, ServerConfig};
use sekka_tip::client::{
    Client, ClientConfig, Connector, KeyAction, RegistrationView, TestOutcome, View,
    SERVER_DOWN_NOTICE,
};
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
        // Word registration, as the server's tests try it: `Sekka` Ctrl-J
        // stages 赤化, and `Seki` Ctrl-J, `Ka` Ctrl-J assemble 石火.
        entries.insert("せっか".to_string(), words(&["赤化"]));
        entries.insert("せき".to_string(), words(&["石", "席"]));
        entries.insert("か".to_string(), words(&["火"]));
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

/// Ctrl+`c` as Windows reports it: the control character with Ctrl down
fn ctrl(c: char) -> KeyInput {
    press(
        c.to_ascii_uppercase() as u32,
        c as u32 & 0x1F,
        c as u32,
        CTRL,
    )
}

/// Ctrl+R (word registration)
fn ctrl_r() -> KeyInput {
    ctrl('r')
}

/// Ctrl+G (cancel)
fn ctrl_g() -> KeyInput {
    ctrl('g')
}

fn escape() -> KeyInput {
    press(0x1B, 0x1B, 0x1B, 0)
}

/// ← (VK_LEFT): an extended key with no character
fn left() -> KeyInput {
    KeyInput {
        scan_code: 0x4B,
        extended: true,
        ..press(0x25, 0, 0, 0)
    }
}

/// What the application ends up with: the text written into it (commits and
/// the keys that reached it, in order) and the composition it shows; the
/// notices popped up over it, in order; and what the candidate window and
/// the guide show
#[derive(Default)]
struct Document {
    text: String,
    preedit: String,
    cursor: u32,
    state: PreeditState,
    notices: Vec<String>,
    view: View,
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
            doc.state = edit.state;
        }
        doc.view = action.view;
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

/// The keys of `Kanji` Ctrl-J Ctrl-J, each letter pressed and released
fn kanji_window_keys() -> Vec<KeyInput> {
    let mut keys = Vec::new();
    for c in "Kanji".chars() {
        keys.push(letter(c));
        keys.push(release(letter(c)));
    }
    keys.extend([ctrl_j(), ctrl_j()]);
    keys
}

/// The server's own answer to `keys` on a fresh connection: the last output
fn server_output(server: &InProcess, keys: &[KeyInput]) -> Output {
    let timeout = Duration::from_secs(5);
    let mut raw = server.clone().connect(timeout).unwrap();
    let hello = raw.call(
        &Request::Hello {
            version: PROTOCOL_VERSION,
        },
        timeout,
    );
    assert!(matches!(hello, Ok(Response::Hello { .. })), "{hello:?}");
    let mut last = Output::default();
    for key in keys {
        match raw.call(&Request::ProcessKey(*key), timeout) {
            Ok(Response::Output(output)) => {
                if !key.is_release {
                    last = output;
                }
            }
            other => panic!("{key:?}: {other:?}"),
        }
    }
    last
}

/// `Kanji` Ctrl-J Ctrl-J through the client, the way TSF calls it
fn open_window<C: Connector>(client: &mut Client<C>, doc: &mut Document) {
    type_text(client, doc, "Kanji");
    tsf_key(client, doc, ctrl_j(), "^J");
    assert_eq!(doc.view, View::default(), "Ctrl-J alone opens no window");
    let (tested, eaten) = tsf_key(client, doc, ctrl_j(), "^J");
    assert!(tested && eaten, "the second Ctrl-J is eaten");
}

/// SC1: `Kanji` Ctrl-J Ctrl-J gives the server's page as it is (page 1 of
/// seven candidates, the labels `a. ` to `l. `, the first selected); the
/// preedit is a conversion result; the label key `s` commits the second
/// candidate and closes the window
#[test]
fn view_candidates_are_the_servers_page_in_process() {
    let fixture = Fixture::new("view");
    let server = InProcess::start(fixture.config());
    let expected = server_output(&server, &kanji_window_keys());
    let expected_page = expected
        .candidates
        .clone()
        .expect("the server opens a page");

    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    open_window(&mut client, &mut doc);
    assert_eq!(
        doc.view,
        View {
            candidates: Some(expected_page.clone()),
            guide: expected.guide.clone(),
            ..View::default()
        },
        "the server's snapshot, unchanged"
    );
    let page = doc.view.candidates.clone().unwrap();
    assert_eq!(page.candidates.len(), 7, "{page:?}");
    assert_eq!(page.candidates[..3], ["漢字", "感じ", "幹事"]);
    assert_eq!(
        page.labels,
        ["a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. "]
    );
    assert_eq!((page.selected, page.page, page.first_index), (0, 0, 0));
    assert_eq!(doc.preedit, "漢字");
    assert_eq!(doc.state, PreeditState::Converted, "a conversion result");
    assert_eq!(doc.text, "");

    // The label key `s` commits the second candidate, with no newline.
    let (tested, eaten) = tsf_key(&mut client, &mut doc, letter('s'), "s");
    assert!(tested && eaten, "the label key is eaten");
    assert_eq!(doc.text, "感じ");
    assert_eq!(doc.preedit, "");
    assert_eq!(doc.state, PreeditState::Empty);
    assert_eq!(doc.view, View::default(), "the window closes");
    tsf_key(&mut client, &mut doc, release(letter('s')), "");
    assert_eq!(doc.text, "感じ", "nothing else reaches the document");
    assert!(doc.notices.is_empty(), "{:?}", doc.notices);
    server.stop();
}

/// Each edit carries libsekka's preedit state: typed romaji is being typed,
/// and after Ctrl-J the preedit is a conversion result
#[test]
fn view_edit_carries_the_preedit_state_in_process() {
    let fixture = Fixture::new("view-state");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    assert_eq!(doc.state, PreeditState::Input, "being typed");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.state, PreeditState::Converted);
    server.stop();
}

/// SC4: the preedit state of each edit is libsekka's: `kanji` being typed is
/// input, Ctrl-J makes it a conversion result, and Enter's commit leaves no
/// preedit
#[test]
fn state_follows_input_conversion_and_commit_in_process() {
    let fixture = Fixture::new("state");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "kanji");
    assert_eq!(doc.preedit, "kanji");
    assert_eq!(doc.state, PreeditState::Input, "being typed");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.preedit, "かんじ");
    assert_eq!(doc.state, PreeditState::Converted, "a conversion result");
    tsf_key(&mut client, &mut doc, enter(), "\n");
    assert_eq!(doc.text, "かんじ\n", "Enter commits, then reaches the app");
    assert_eq!(doc.preedit, "");
    assert_eq!(
        doc.state,
        PreeditState::Empty,
        "no preedit after the commit"
    );
    server.stop();
}

/// SC4: after `Kanji` Ctrl-J, typing `nihongo` brings the server's guide as it
/// is, with time left and no candidate window; Ctrl-J Ctrl-J then opens the
/// candidate window, and the guide is gone (never both at once)
#[test]
fn guide_is_the_servers_and_gives_way_to_the_candidates_in_process() {
    let fixture = Fixture::new("guide");
    let server = InProcess::start(fixture.config());
    let typed = [typing_keys("Kanji"), vec![ctrl_j()], typing_keys("nihongo")].concat();
    let expected = server_output(&server, &typed)
        .guide
        .expect("the server shows a guide while typing after Ctrl-J");

    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    type_text(&mut client, &mut doc, "nihongo");
    assert_eq!(doc.text, "漢字", "the next word commits the conversion");
    let guide = doc.view.guide.clone().expect("a guide while typing");
    assert_eq!(guide.text, expected.text, "the server's text, unchanged");
    assert!(!guide.text.is_empty());
    assert!(
        guide.remaining_ms > 0 && guide.remaining_ms <= 30_000,
        "{guide:?}"
    );
    assert_eq!(doc.view.candidates, None, "no candidate window with it");

    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    let (tested, eaten) = tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert!(tested && eaten);
    assert_eq!(doc.view.guide, None, "the guide gives way");
    assert!(doc.view.candidates.is_some(), "to the candidate window");
    assert!(doc.notices.is_empty(), "{:?}", doc.notices);
    server.stop();
}

/// The keys that type `text`, each letter pressed and released
fn typing_keys(text: &str) -> Vec<KeyInput> {
    text.chars()
        .flat_map(|c| [letter(c), release(letter(c))])
        .collect()
}

/// SC1: a click commits that candidate through `Request::Click`; the key is
/// not involved, so nothing is eaten, and the window closes
#[test]
fn click_commits_the_clicked_candidate_in_process() {
    let fixture = Fixture::new("click");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    open_window(&mut client, &mut doc);
    let page = doc.view.candidates.clone().expect("the window is open");

    let action = client.click(page.first_index + 1);
    assert!(!action.eaten, "a click eats no key");
    let edit = action.edit.expect("the click commits");
    assert_eq!(edit.commit, page.candidates[1], "the second candidate");
    assert_eq!(edit.commit, "感じ");
    assert_eq!(edit.preedit, "");
    assert_eq!(edit.state, PreeditState::Empty);
    assert_eq!(action.view, View::default(), "the window closes");
    assert_eq!(client.preedit(), "");
    assert_eq!(client.take_notice(), None);

    // The next word starts afresh.
    let mut after = Document::default();
    type_text(&mut client, &mut after, "ka");
    assert_eq!(after.text, "");
    assert_eq!(after.preedit, "ka");
    server.stop();
}

/// Without a server a click commits the preedit as it is and closes the
/// window, and the user is told once
#[test]
fn click_without_the_server_keeps_the_preedit_in_process() {
    let fixture = Fixture::new("click-down");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    open_window(&mut client, &mut doc);
    server.stop();

    let action = client.click(1);
    assert!(!action.eaten);
    assert_eq!(action.edit.map(|e| e.commit).as_deref(), Some("漢字"));
    assert_eq!(action.view, View::default());
    assert_eq!(client.take_notice().as_deref(), Some(SERVER_DOWN_NOTICE));
}

/// A server that speaks version 1 only: it refuses the version 2 `Hello`
struct VersionOneServer {
    hellos: Rc<Cell<usize>>,
}

impl Transport for VersionOneServer {
    fn call(&mut self, request: &Request, _timeout: Duration) -> Result<Response, CallError> {
        match request {
            Request::Hello { version } if *version == 1 => Ok(Response::Hello {
                version: 1,
                notice: None,
            }),
            Request::Hello { version } => {
                self.hellos.set(self.hellos.get() + 1);
                Ok(Response::Error(format!(
                    "protocol version {version} is not supported (the server speaks 1)"
                )))
            }
            _ => Err(CallError::Protocol("not connected yet".to_string())),
        }
    }
}

#[derive(Clone)]
struct VersionOneConnector {
    hellos: Rc<Cell<usize>>,
}

impl Connector for VersionOneConnector {
    fn connect(&mut self, _timeout: Duration) -> Result<Box<dyn Transport>, CallError> {
        Ok(Box::new(VersionOneServer {
            hellos: self.hellos.clone(),
        }))
    }

    fn start_server(&mut self) {}
}

/// E14: a server that speaks version 1 only is a server the TIP cannot reach:
/// the keys reach the application untouched, and the user is told once
#[test]
fn e14_version_error_passes_keys_and_tells_once() {
    let connector = VersionOneConnector {
        hellos: Rc::new(Cell::new(0)),
    };
    let mut client = Client::new(connector.clone(), ClientConfig::default());
    let mut doc = Document::default();
    type_text(&mut client, &mut doc, "Kanji");
    let (tested, eaten) = tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert!(!tested && !eaten, "Ctrl-J passes too");
    assert_eq!(doc.text, "Kanji^J", "every key reaches the application");
    assert_eq!(doc.preedit, "");
    assert_eq!(doc.view, View::default(), "no window");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE], "told once, not silent");
    assert!(!client.is_connected());
    assert!(
        connector.hellos.get() > 0,
        "the version 2 Hello was refused"
    );
}

// --- word registration ---

/// The popup's lines while registering: the prompt `登録 `, the word and its
/// cursor in UTF-16 units
fn lines(word: &str, cursor: u32) -> Option<RegistrationView> {
    Some(RegistrationView {
        prompt: "登録 ".to_string(),
        word: word.to_string(),
        cursor,
    })
}

/// `Sekka` Ctrl-J stages 赤化, and Ctrl-R starts registering a word for せっか
fn begin_registration<C: Connector>(client: &mut Client<C>, doc: &mut Document) {
    begin_registration_of(client, doc, "Sekka", "赤化");
}

/// `typed` Ctrl-J stages `staged`, and Ctrl-R starts registering a word for
/// its reading
fn begin_registration_of<C: Connector>(
    client: &mut Client<C>,
    doc: &mut Document,
    typed: &str,
    staged: &str,
) {
    type_text(client, doc, typed);
    tsf_key(client, doc, ctrl_j(), "^J");
    assert_eq!(doc.preedit, staged);
    assert!(!client.is_registering());
    let (tested, eaten) = tsf_key(client, doc, ctrl_r(), "^R");
    assert!(tested && eaten, "Ctrl-R is eaten");
}

/// Types `text` and presses Ctrl-J
fn convert<C: Connector>(client: &mut Client<C>, doc: &mut Document, text: &str) {
    type_text(client, doc, text);
    tsf_key(client, doc, ctrl_j(), "^J");
}

/// E1: right after Ctrl-R the word is empty, yet the composition keeps the
/// reading せっか, being typed, with the cursor at its end; the popup has the
/// prompt and the empty word with the cursor at 0
fn e1_body<C: Connector>(mut client: Client<C>) {
    let mut doc = Document::default();
    begin_registration(&mut client, &mut doc);
    assert!(client.is_registering());
    assert_eq!(doc.preedit, "せっか", "the composition is not ended");
    assert_eq!(client.preedit(), "せっか");
    assert_eq!(doc.cursor, 3, "the cursor at the end of the reading");
    assert_eq!(doc.state, PreeditState::Input, "shown as being typed");
    assert_eq!(doc.text, "", "nothing committed");
    assert_eq!(doc.view.registration, lines("", 0));
    assert_eq!(doc.view.candidates, None);
    assert_eq!(doc.view.guide, None);
    assert!(doc.notices.is_empty(), "{:?}", doc.notices);
}

/// SC1: the word and its cursor change in the popup while the composition
/// keeps the reading; a click on the step's candidate window puts that
/// candidate into the word; Enter commits the word in place of the reading
/// and registers it; Esc and Ctrl-G go back to what was shown before Ctrl-R
fn registration_body<C: Connector>(mut new_client: impl FnMut() -> Client<C>) {
    let mut client = new_client();
    let mut doc = Document::default();
    begin_registration(&mut client, &mut doc);

    type_text(&mut client, &mut doc, "Seki");
    assert_eq!(
        doc.view.registration,
        lines("Seki", 4),
        "romaji being typed"
    );
    assert_eq!(doc.preedit, "せっか", "the composition keeps the reading");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    assert_eq!(doc.view.registration, lines("石", 1));
    convert(&mut client, &mut doc, "Ka");
    assert_eq!(doc.view.registration, lines("石火", 2));
    let (tested, eaten) = tsf_key(&mut client, &mut doc, left(), "←");
    assert!(tested && eaten, "← moves inside the word");
    assert_eq!(doc.view.registration, lines("石火", 1), "UTF-16 cursor");
    assert_eq!(doc.preedit, "せっか");
    assert_eq!(doc.state, PreeditState::Input);
    assert_eq!(doc.text, "");

    let (tested, eaten) = tsf_key(&mut client, &mut doc, enter(), "⏎");
    assert!(tested && eaten, "Enter registers, and is eaten");
    assert_eq!(doc.text, "石火", "the word replaces the reading");
    assert_eq!(doc.preedit, "");
    assert_eq!(doc.view, View::default(), "the popup goes");
    assert!(!client.is_registering());

    let mut again = Document::default();
    convert(&mut client, &mut again, "Sekka");
    assert_eq!(again.preedit, "石火", "the registered word comes first");
    tsf_key(&mut client, &mut again, enter(), "⏎");

    // The step's candidate window: the server's page below the lines, and a
    // click puts the clicked candidate into the word.
    let mut client = new_client();
    let mut doc = Document::default();
    begin_registration_of(&mut client, &mut doc, "Kanji", "漢字");
    assert_eq!(doc.preedit, "かんじ");
    convert(&mut client, &mut doc, "Seki");
    tsf_key(&mut client, &mut doc, ctrl_j(), "^J");
    let page = doc.view.candidates.clone().expect("the step's window");
    assert_eq!(page.candidates[..2], ["石", "席"]);
    assert_eq!(page.labels[..2], ["a. ", "s. "]);
    assert_eq!(doc.view.registration, lines("石", 1));
    let action = client.click(page.first_index + 1);
    assert!(!action.eaten);
    assert_eq!(action.edit, None, "the composition keeps the reading");
    assert_eq!(action.view.registration, lines("席", 1));
    assert_eq!(action.view.candidates, None, "the window closes");
    tsf_key(&mut client, &mut doc, escape(), "⎋");

    for cancel in [escape(), ctrl_g()] {
        let mut client = new_client();
        let mut doc = Document::default();
        convert(&mut client, &mut doc, "Kanji");
        let before = (doc.preedit.clone(), doc.cursor, doc.state);
        tsf_key(&mut client, &mut doc, ctrl_r(), "^R");
        assert_eq!(doc.preedit, "かんじ", "{cancel:?}: the reading");
        convert(&mut client, &mut doc, "Seki");
        let (tested, eaten) = tsf_key(&mut client, &mut doc, cancel, "⎋");
        assert!(tested && eaten, "{cancel:?} is eaten");
        assert_eq!(
            (doc.preedit.clone(), doc.cursor, doc.state),
            before,
            "{cancel:?}: back to 漢字"
        );
        assert_eq!(doc.view, View::default(), "{cancel:?}: the popup goes");
        assert!(!client.is_registering());
        assert_eq!(doc.text, "", "{cancel:?}: nothing committed");
    }
}

/// A focus move while registering (`Client::reset`): nothing is written or
/// committed, the registration ends, and the word being assembled is not
/// registered
fn registration_reset_body<C: Connector>(mut client: Client<C>) {
    let mut doc = Document::default();
    begin_registration(&mut client, &mut doc);
    convert(&mut client, &mut doc, "Seki");
    type_text(&mut client, &mut doc, "Ka");
    assert!(client.is_registering());
    client.reset();
    assert!(!client.is_registering());
    assert_eq!(client.preedit(), "");
    assert_eq!(doc.text, "", "nothing committed");

    let mut after = Document::default();
    convert(&mut client, &mut after, "Sekka");
    assert_eq!(after.text, "", "neither the reading nor the word");
    assert_eq!(after.preedit, "赤化", "the word was not registered");
    assert_eq!(after.view.registration, None);
}

#[test]
fn e1_empty_word_keeps_the_reading_in_process() {
    let fixture = Fixture::new("e1-registration");
    let server = InProcess::start(fixture.config());
    e1_body(in_process_client(&server));
    server.stop();
}

#[test]
fn registration_commits_clicks_and_cancels_in_process() {
    let fixture = Fixture::new("registration");
    let server = InProcess::start(fixture.config());
    registration_body(|| in_process_client(&server));
    server.stop();
}

#[test]
fn registration_reset_registers_and_commits_nothing_in_process() {
    let fixture = Fixture::new("registration-reset");
    let server = InProcess::start(fixture.config());
    registration_reset_body(in_process_client(&server));
    server.stop();
}

// --- the IMM32 compatibility layer (CUAS) ---

/// Whether the text service's synchronous write in the test stage succeeds
#[derive(Clone, Copy, PartialEq, Eq)]
enum TestWrite {
    Succeeds,
    /// `RequestEditSession` fails (`TF_E_SYNCHRONOUS` and the like)
    Fails,
}

/// Writes `action` into the document model, as the text service does
fn write_action(doc: &mut Document, action: KeyAction) {
    if let Some(edit) = action.edit {
        doc.text.push_str(&edit.commit);
        doc.preedit = edit.preedit;
        doc.cursor = edit.cursor;
        doc.state = edit.state;
    }
    doc.view = action.view;
}

/// The test stage of `key` the way the text service runs it, in a context
/// that is CUAS's (`cuas`) or not: the test stage's answer to TSF, and
/// whether it processed the key itself
fn cuas_test_stage<C: Connector>(
    client: &mut Client<C>,
    doc: &mut Document,
    key: KeyInput,
    cuas: bool,
    write: TestWrite,
) -> (bool, bool) {
    // The text service reads the context only for a key-down.
    let outcome = client.test_key_in(key, cuas && !key.is_release);
    let answer = match outcome {
        TestOutcome::Pass => (false, false),
        TestOutcome::Eat => (true, false),
        TestOutcome::Processed(action) => match write {
            TestWrite::Succeeds => {
                assert!(!action.eaten, "a processed key goes on: {action:?}");
                write_action(doc, *action);
                (false, true)
            }
            TestWrite::Fails => {
                client.defer(key, *action);
                (true, true)
            }
        },
    };
    doc.notices.extend(client.take_notice());
    answer
}

/// One key through the client the way TSF calls it in a CUAS context (or
/// not): the test stage, the real stage only when the test stage said TRUE,
/// and the key reaching the application when it is not eaten
///
/// Returns the test stage's answer, whether the test stage processed the key,
/// and whether the real stage ate it.
fn cuas_key<C: Connector>(
    client: &mut Client<C>,
    doc: &mut Document,
    key: KeyInput,
    shown: &str,
    cuas: bool,
    write: TestWrite,
) -> (bool, bool, bool) {
    let (tested, processed) = cuas_test_stage(client, doc, key, cuas, write);
    let eaten = if tested {
        let action = client.process_key(key);
        let eaten = action.eaten;
        write_action(doc, action);
        doc.notices.extend(client.take_notice());
        eaten
    } else {
        false
    };
    if !eaten && !key.is_release {
        doc.text.push_str(shown);
    }
    (tested, processed, eaten)
}

/// Types ASCII letters in a CUAS context, presses and releases
fn cuas_type<C: Connector>(client: &mut Client<C>, doc: &mut Document, text: &str) {
    for c in text.chars() {
        let key = letter(c);
        cuas_key(client, doc, key, &c.to_string(), true, TestWrite::Succeeds);
        cuas_key(client, doc, release(key), "", true, TestWrite::Succeeds);
    }
}

/// `Kanji` Ctrl-J in a CUAS context: 漢字 staged, Ctrl-J eaten as always
fn cuas_stage_kanji<C: Connector>(client: &mut Client<C>, doc: &mut Document) {
    cuas_type(client, doc, "Kanji");
    let (tested, processed, eaten) =
        cuas_key(client, doc, ctrl_j(), "^J", true, TestWrite::Succeeds);
    assert!(
        tested && !processed && eaten,
        "Ctrl-J is eaten in the real stage, as in every context"
    );
    assert_eq!(doc.preedit, "漢字");
    assert_eq!(doc.text, "");
}

/// Enter and Tab after a staged candidate in a CUAS context: the test stage
/// writes 漢字 and lets the key through, so the key comes after the word
fn cuas_commit_then_forward<C: Connector>(mut new_client: impl FnMut() -> Client<C>) {
    for (key, shown) in [(enter(), "⏎"), (tab(), "⇥")] {
        let mut client = new_client();
        let mut doc = Document::default();
        cuas_stage_kanji(&mut client, &mut doc);
        let (tested, processed, eaten) =
            cuas_key(&mut client, &mut doc, key, shown, true, TestWrite::Succeeds);
        assert!(processed, "{shown}: processed in the test stage");
        assert!(!tested, "{shown}: the test stage answers FALSE");
        assert!(!eaten, "{shown}: the real stage does not come");
        assert_eq!(
            doc.text,
            format!("漢字{shown}"),
            "the word first, then {shown}"
        );
        assert_eq!(doc.preedit, "", "the composition is closed");
        assert_eq!(doc.view, View::default(), "nothing else is shown");
        assert!(doc.notices.is_empty(), "{:?}", doc.notices);

        let (tested, processed, _) = cuas_key(
            &mut client,
            &mut doc,
            release(key),
            "",
            true,
            TestWrite::Succeeds,
        );
        assert!(!processed, "{shown}: a key-up is never processed early");
        assert!(!tested, "{shown}: its key-up passes");
        assert_eq!(doc.text, format!("漢字{shown}"));
    }
}

/// After the test stage processed Enter, a second test stage and a real
/// stage of the same key find nothing left: no second commit
fn cuas_following<C: Connector>(mut client: Client<C>) {
    let mut doc = Document::default();
    cuas_stage_kanji(&mut client, &mut doc);
    let (tested, processed) =
        cuas_test_stage(&mut client, &mut doc, enter(), true, TestWrite::Succeeds);
    assert!(processed && !tested, "processed now, FALSE");
    assert_eq!(doc.text, "漢字");

    let (tested, processed) =
        cuas_test_stage(&mut client, &mut doc, enter(), true, TestWrite::Succeeds);
    assert!(
        !tested && !processed,
        "a second test stage of the same Enter passes"
    );
    let action = client.process_key(enter());
    assert!(
        !action.eaten && action.edit.is_none(),
        "a real stage that comes anyway neither eats nor writes: {action:?}"
    );
    write_action(&mut doc, action);
    assert_eq!(doc.text, "漢字", "committed once");
    assert_eq!(doc.preedit, "");

    // Typing goes on as usual afterwards.
    cuas_type(&mut client, &mut doc, "ka");
    assert_eq!(doc.preedit, "ka");
    assert_eq!(doc.text, "漢字");
}

/// The test stage's synchronous write fails: the test stage answers TRUE and
/// the real stage writes the same commit without asking the server, so the
/// document ends up as in any other context; a deferred commit whose real
/// stage never comes is written before the next key, or taken before the
/// composition ends
fn cuas_write_failure<C: Connector>(mut new_client: impl FnMut() -> Client<C>) {
    // The real stage of the same key comes, as TSF calls it after TRUE.
    let mut client = new_client();
    let mut doc = Document::default();
    cuas_stage_kanji(&mut client, &mut doc);
    let (tested, processed, eaten) =
        cuas_key(&mut client, &mut doc, enter(), "⏎", true, TestWrite::Fails);
    assert!(processed, "the test stage tried to write");
    assert!(tested, "the write failed: the test stage answers TRUE");
    assert!(!eaten, "the real stage writes the commit and lets Enter go");
    assert_eq!(doc.text, "漢字⏎", "nothing lost, the order holds");
    assert_eq!(doc.preedit, "");
    assert!(client.take_deferred().is_none(), "nothing is left waiting");

    // The real stage never comes; the next key writes the commit first.
    let mut client = new_client();
    let mut doc = Document::default();
    cuas_stage_kanji(&mut client, &mut doc);
    let (tested, _) = cuas_test_stage(&mut client, &mut doc, enter(), true, TestWrite::Fails);
    assert!(tested);
    let (tested, processed, eaten) = cuas_key(
        &mut client,
        &mut doc,
        letter('a'),
        "a",
        true,
        TestWrite::Succeeds,
    );
    assert!(
        tested && !processed,
        "the next key goes to the real stage to write the commit"
    );
    assert!(eaten, "a starts a new preedit");
    assert_eq!(doc.text, "漢字", "the deferred commit is written");
    assert_eq!(doc.preedit, "a");

    // The real stage never comes; the composition ends instead.
    let mut client = new_client();
    let mut doc = Document::default();
    cuas_stage_kanji(&mut client, &mut doc);
    cuas_test_stage(&mut client, &mut doc, enter(), true, TestWrite::Fails);
    let edit = client
        .take_deferred()
        .expect("the text service writes the deferred commit before it ends");
    assert_eq!(edit.commit, "漢字");
    assert_eq!(edit.preedit, "");
    client.reset();
    assert!(client.take_deferred().is_none());
}

/// Outside CUAS everything is as before (the test stage takes Enter, the
/// real stage commits and lets it go), and in CUAS a key the server eats
/// (Ctrl-J, letters) or passes (Enter with nothing shown) is as before too
fn cuas_other_contexts<C: Connector>(mut new_client: impl FnMut() -> Client<C>) {
    for (key, shown) in [(enter(), "⏎"), (tab(), "⇥")] {
        let mut client = new_client();
        let mut doc = Document::default();
        for c in "Kanji".chars() {
            let key = letter(c);
            let (_, processed, _) = cuas_key(
                &mut client,
                &mut doc,
                key,
                &c.to_string(),
                false,
                TestWrite::Succeeds,
            );
            assert!(!processed);
            cuas_key(
                &mut client,
                &mut doc,
                release(key),
                "",
                false,
                TestWrite::Succeeds,
            );
        }
        cuas_key(
            &mut client,
            &mut doc,
            ctrl_j(),
            "^J",
            false,
            TestWrite::Succeeds,
        );
        assert_eq!(doc.preedit, "漢字");
        let (tested, processed, eaten) = cuas_key(
            &mut client,
            &mut doc,
            key,
            shown,
            false,
            TestWrite::Succeeds,
        );
        assert!(tested, "{shown}: TRUE in the test stage");
        assert!(!processed, "{shown}: not processed early outside CUAS");
        assert!(!eaten, "{shown}: pfEaten=FALSE in the real stage");
        assert_eq!(doc.text, format!("漢字{shown}"));
    }

    // In CUAS: letters and Ctrl-J are eaten in the real stage, and Enter
    // with nothing shown passes in the test stage.
    let mut client = new_client();
    let mut doc = Document::default();
    for c in "Kanji".chars() {
        let (tested, processed, eaten) = cuas_key(
            &mut client,
            &mut doc,
            letter(c),
            &c.to_string(),
            true,
            TestWrite::Succeeds,
        );
        assert!(
            tested && !processed && eaten,
            "{c}: eaten in the real stage"
        );
        cuas_key(
            &mut client,
            &mut doc,
            release(letter(c)),
            "",
            true,
            TestWrite::Succeeds,
        );
    }
    let (tested, processed, eaten) = cuas_key(
        &mut client,
        &mut doc,
        ctrl_j(),
        "^J",
        true,
        TestWrite::Succeeds,
    );
    assert!(
        tested && !processed && eaten,
        "Ctrl-J: eaten in the real stage"
    );
    assert_eq!(doc.preedit, "漢字");
    assert_eq!(doc.text, "");

    let mut client = new_client();
    let mut doc = Document::default();
    let (tested, processed, eaten) = cuas_key(
        &mut client,
        &mut doc,
        enter(),
        "⏎",
        true,
        TestWrite::Succeeds,
    );
    assert!(
        !tested && !processed && !eaten,
        "Enter with nothing shown passes"
    );
    assert_eq!(doc.text, "⏎");
}

#[test]
fn cuas_commit_then_forward_enter_and_tab_come_after_the_word_in_process() {
    let fixture = Fixture::new("cuas-forward");
    let server = InProcess::start(fixture.config());
    cuas_commit_then_forward(|| in_process_client(&server));
    server.stop();
}

#[test]
fn cuas_following_stages_pass_and_commit_once_in_process() {
    let fixture = Fixture::new("cuas-following");
    let server = InProcess::start(fixture.config());
    cuas_following(in_process_client(&server));
    server.stop();
}

#[test]
fn cuas_write_failure_falls_back_to_the_real_stage_in_process() {
    let fixture = Fixture::new("cuas-write-failure");
    let server = InProcess::start(fixture.config());
    cuas_write_failure(|| in_process_client(&server));
    server.stop();
}

#[test]
fn cuas_other_contexts_and_eaten_keys_are_unchanged_in_process() {
    let fixture = Fixture::new("cuas-other");
    let server = InProcess::start(fixture.config());
    cuas_other_contexts(|| in_process_client(&server));
    server.stop();
}

/// Without the server, a CUAS context answers as any other: TRUE while a
/// preedit shows, and the real stage commits it as it is
#[test]
fn cuas_server_lost_keeps_the_usual_answers_in_process() {
    let fixture = Fixture::new("cuas-lost");
    let server = InProcess::start(fixture.config());
    let mut client = in_process_client(&server);
    let mut doc = Document::default();
    cuas_stage_kanji(&mut client, &mut doc);
    server.stop();
    let (tested, processed, eaten) = cuas_key(
        &mut client,
        &mut doc,
        enter(),
        "⏎",
        true,
        TestWrite::Succeeds,
    );
    assert!(tested && !processed && !eaten);
    assert_eq!(doc.text, "漢字⏎");
    assert_eq!(doc.notices, [SERVER_DOWN_NOTICE]);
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

    /// Waits until the endpoint accepts a connection and answers `Hello`
    ///
    /// A readiness wait, with a long time limit of its own: the tests' keys
    /// that come after it keep the 100ms limit of every key.
    fn wait_listening(endpoint: &Endpoint) {
        let deadline = Instant::now() + Duration::from_secs(20);
        loop {
            match PipeClient::connect(endpoint, Duration::from_secs(5)) {
                Ok(mut probe) => {
                    let hello = probe.call(
                        &Request::Hello {
                            version: PROTOCOL_VERSION,
                        },
                        Duration::from_secs(5),
                    );
                    assert!(matches!(hello, Ok(Response::Hello { .. })), "{hello:?}");
                    return;
                }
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
    fn e1_empty_word_keeps_the_reading_over_the_pipe() {
        let fixture = Fixture::new("e1-registration-pipe");
        let server = RunningServer::start(&fixture, "e1-registration", 0);
        e1_body(server.client());
    }

    #[test]
    fn registration_commits_clicks_and_cancels_over_the_pipe() {
        let fixture = Fixture::new("registration-pipe");
        let server = RunningServer::start(&fixture, "registration", 0);
        registration_body(|| server.client());
    }

    #[test]
    fn registration_reset_registers_and_commits_nothing_over_the_pipe() {
        let fixture = Fixture::new("registration-reset-pipe");
        let server = RunningServer::start(&fixture, "registration-reset", 0);
        registration_reset_body(server.client());
    }

    #[test]
    fn cuas_commit_then_forward_enter_and_tab_come_after_the_word_over_the_pipe() {
        let fixture = Fixture::new("cuas-forward-pipe");
        let server = RunningServer::start(&fixture, "cuas-forward", 0);
        cuas_commit_then_forward(|| server.client());
    }

    #[test]
    fn cuas_following_stages_pass_and_commit_once_over_the_pipe() {
        let fixture = Fixture::new("cuas-following-pipe");
        let server = RunningServer::start(&fixture, "cuas-following", 0);
        cuas_following(server.client());
    }

    #[test]
    fn cuas_write_failure_falls_back_to_the_real_stage_over_the_pipe() {
        let fixture = Fixture::new("cuas-write-failure-pipe");
        let server = RunningServer::start(&fixture, "cuas-write-failure", 0);
        cuas_write_failure(|| server.client());
    }

    #[test]
    fn cuas_other_contexts_and_eaten_keys_are_unchanged_over_the_pipe() {
        let fixture = Fixture::new("cuas-other-pipe");
        let server = RunningServer::start(&fixture, "cuas-other", 0);
        cuas_other_contexts(|| server.client());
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
