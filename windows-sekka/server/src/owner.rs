// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The owner thread: the one thread that holds the dictionaries and every
//! input context
//!
//! libsekka's dictionaries are neither `Send` nor `Sync`, so they and the
//! contexts that share them are created, used and freed on this thread alone.
//! Connections only send it commands over a channel.

use crate::paths::{default_master_dict, default_user_dict};
use crate::session::Session;
use crate::ServerConfig;
use sekka::capi::{self, SekkaDictionaryFfi};
use sekka_config::{Loaded, Settings};
use sekka_protocol::{CallError, Request, Response, Transport};
use std::collections::HashMap;
use std::ffi::{c_int, CString};
use std::path::{Path, PathBuf};
use std::ptr;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::thread::{self, JoinHandle};
use std::time::Duration;

/// What a connection asks of the owner thread
enum Command {
    /// A new connection: create its context
    Open(u64),
    /// A request of a connection, answered on `reply`
    Call {
        conn: u64,
        request: Request,
        reply: Sender<Response>,
    },
    /// The connection closed: free its context
    ///
    /// The user dictionary is not saved here: a save flushes it to disk, and
    /// every other connection's next answer would wait behind that flush.
    Close(u64),
    /// Free everything, save the user dictionary and stop
    Shutdown,
}

/// A running server: the owner thread and the way to reach it
pub struct Server {
    commands: Sender<Command>,
    next_conn: Arc<AtomicU64>,
    owner: Option<JoinHandle<()>>,
}

impl Server {
    /// Starts the owner thread, which reads the settings file and opens the
    /// dictionaries of `config`, and returns once they are open
    ///
    /// So a server that can be reached (the pipe is made after this returns)
    /// can also answer: a client's first key does not wait for the
    /// dictionaries to open, which can take longer than the key's time limit.
    ///
    /// A dictionary that cannot be opened does not stop the server: it keeps
    /// running without it and says so in every `Hello` response. So does a
    /// settings file with invalid values: those items take their defaults.
    pub fn start(config: ServerConfig) -> Server {
        Server::spawn(move || Owner::open(&config))
    }

    /// [`Server::start`], with every save of the user dictionary taking
    /// `save_delay` longer, as a slow disk would
    #[cfg(test)]
    fn start_with_save_delay(config: ServerConfig, save_delay: Duration) -> Server {
        Server::spawn(move || Owner {
            save_delay,
            ..Owner::open(&config)
        })
    }

    /// Starts the owner thread with the owner `open` makes, and returns once
    /// it is made
    fn spawn(open: impl FnOnce() -> Owner + Send + 'static) -> Server {
        let (commands, receiver) = mpsc::channel();
        let (ready, opened) = mpsc::sync_channel(1);
        let owner = thread::Builder::new()
            .name("sekka-owner".to_string())
            .spawn(move || {
                let owner = open();
                let _ = ready.send(());
                owner.run(receiver);
            })
            .expect("the owner thread starts");
        // An owner thread that died while opening drops `ready`; its server
        // then answers every connection with `Disconnected`, as before.
        let _ = opened.recv();
        Server {
            commands,
            next_conn: Arc::new(AtomicU64::new(1)),
            owner: Some(owner),
        }
    }

    /// A new connection in this process, with its own input context
    pub fn connect_in_process(&self) -> InProcessConnection {
        let id = self.next_conn.fetch_add(1, Ordering::Relaxed);
        let open = self.commands.send(Command::Open(id)).is_ok();
        InProcessConnection {
            id,
            commands: open.then(|| self.commands.clone()),
        }
    }

    /// Stops the server: every context is freed and the user dictionary saved
    ///
    /// Connections still open get [`CallError::Disconnected`] from then on.
    pub fn shutdown(self) {
        // Drop does the work.
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.commands.send(Command::Shutdown);
        if let Some(owner) = self.owner.take() {
            let _ = owner.join();
        }
    }
}

/// A connection to a [`Server`] in the same process
///
/// It behaves like the pipe client: a call that times out closes the
/// connection, and every later call returns [`CallError::Disconnected`].
/// Dropping it closes the connection.
pub struct InProcessConnection {
    id: u64,
    /// `None` once the connection is closed
    commands: Option<Sender<Command>>,
}

impl Transport for InProcessConnection {
    fn call(&mut self, request: &Request, timeout: Duration) -> Result<Response, CallError> {
        let commands = self.commands.as_ref().ok_or(CallError::Disconnected)?;
        let (reply, response) = mpsc::channel();
        let sent = commands.send(Command::Call {
            conn: self.id,
            request: request.clone(),
            reply,
        });
        if sent.is_err() {
            self.commands = None;
            return Err(CallError::Disconnected);
        }
        match response.recv_timeout(timeout) {
            Ok(response) => Ok(response),
            Err(RecvTimeoutError::Timeout) => {
                self.close();
                Err(CallError::Timeout)
            }
            Err(RecvTimeoutError::Disconnected) => {
                self.commands = None;
                Err(CallError::Disconnected)
            }
        }
    }
}

impl InProcessConnection {
    fn close(&mut self) {
        if let Some(commands) = self.commands.take() {
            let _ = commands.send(Command::Close(self.id));
        }
    }
}

impl Drop for InProcessConnection {
    fn drop(&mut self) {
        self.close();
    }
}

/// The state of the owner thread
///
/// The user dictionary is saved only when the server stops. What a connection
/// learns reaches the disk by sled's own background flush (libsekka opens it
/// with sled's default `flush_every_ms`, 500ms), so no answer waits for a
/// flush. The trade-off: if the server process is killed or the power fails,
/// about the last 500ms of learning can be lost.
struct Owner {
    dicts: Dictionaries,
    /// The settings every new context gets, read when the server started
    settings: Settings,
    sessions: HashMap<u64, Session>,
    notice: Option<String>,
    reply_delay: Duration,
    /// How much longer each save of the user dictionary takes (tests only)
    #[cfg(test)]
    save_delay: Duration,
}

impl Owner {
    fn open(config: &ServerConfig) -> Owner {
        let loaded = read_settings(config);
        let settings = loaded.settings.clone();
        let master = config
            .master_dict
            .clone()
            .or_else(|| configured_path(&settings.dictionary_path))
            .or_else(default_master_dict);
        let user = config
            .user_dict
            .clone()
            .or_else(|| configured_path(&settings.user_dictionary_path))
            .or_else(default_user_dict);
        let (dicts, dict_notice) = Dictionaries::open(master, user);
        Owner {
            dicts,
            settings,
            sessions: HashMap::new(),
            notice: joined_notice(dict_notice, loaded.notice()),
            reply_delay: config.reply_delay,
            #[cfg(test)]
            save_delay: Duration::ZERO,
        }
    }

    fn save_user_dict(&self) {
        #[cfg(test)]
        thread::sleep(self.save_delay);
        self.dicts.save_user_dict();
    }

    fn run(mut self, commands: Receiver<Command>) {
        // A closed channel (every sender gone) stops the thread like Shutdown.
        while let Ok(command) = commands.recv() {
            match command {
                Command::Open(conn) => {
                    let dicts = self.dicts.in_priority_order();
                    if let Some(session) = Session::new(&dicts, &self.settings) {
                        self.sessions.insert(conn, session);
                    }
                }
                Command::Call {
                    conn,
                    request,
                    reply,
                } => {
                    let response = match self.sessions.get_mut(&conn) {
                        Some(session) => session.respond(&request, self.notice.as_deref()),
                        None => Response::Error("no input context for this connection".to_string()),
                    };
                    if !self.reply_delay.is_zero() && !matches!(request, Request::Hello { .. }) {
                        thread::sleep(self.reply_delay);
                    }
                    let _ = reply.send(response);
                }
                Command::Close(conn) => {
                    self.sessions.remove(&conn);
                }
                Command::Shutdown => break,
            }
        }
        // Contexts share the dictionaries, so they go first.
        self.sessions.clear();
        self.save_user_dict();
    }
}

/// The dictionary handles, freed on drop
struct Dictionaries {
    master: *mut SekkaDictionaryFfi,
    user: *mut SekkaDictionaryFfi,
}

impl Dictionaries {
    /// Opens both dictionaries, with the notice for the user when either fails
    fn open(
        master_path: Option<PathBuf>,
        user_path: Option<PathBuf>,
    ) -> (Dictionaries, Option<String>) {
        let mut problems = Vec::new();

        let master = master_path.as_deref().map_or(ptr::null_mut(), open_master);
        if master.is_null() {
            problems.push(format!(
                "マスター辞書を開けませんでした（{}）。漢字に変換できません。",
                shown(master_path.as_deref())
            ));
        }

        let user = user_path.as_deref().map_or(ptr::null_mut(), open_user);
        if user.is_null() {
            problems.push(format!(
                "ユーザー辞書を開けませんでした（{}）。学習した語は保存されません。",
                shown(user_path.as_deref())
            ));
        }

        let notice = (!problems.is_empty()).then(|| format!("Sekka: {}", problems.join(" ")));
        (Dictionaries { master, user }, notice)
    }

    /// The handles a context uses, the user dictionary first so it wins
    fn in_priority_order(&self) -> Vec<*mut SekkaDictionaryFfi> {
        [self.user, self.master]
            .into_iter()
            .filter(|dict| !dict.is_null())
            .collect()
    }

    fn save_user_dict(&self) {
        if !self.user.is_null() {
            // SAFETY: `self.user` is a live handle owned by this struct.
            unsafe { capi::sekka_dictionary_save(self.user) };
        }
    }
}

impl Drop for Dictionaries {
    fn drop(&mut self) {
        // SAFETY: each handle is null or came from libsekka, and is freed only
        // here; the contexts that shared them are already gone.
        unsafe {
            capi::sekka_free_dictionary(self.master);
            capi::sekka_free_dictionary(self.user);
        }
    }
}

/// The settings file of `config`, read; the defaults when there is no place
/// for it (`APPDATA` is not set)
fn read_settings(config: &ServerConfig) -> Loaded {
    match config.settings.clone().or_else(sekka_config::default_path) {
        Some(path) => sekka_config::load(&path),
        None => Loaded {
            settings: Settings::default(),
            invalid: Vec::new(),
            unreadable: false,
        },
    }
}

/// A dictionary path of the settings; `None` when it is empty
fn configured_path(path: &str) -> Option<PathBuf> {
    (!path.is_empty()).then(|| PathBuf::from(path))
}

/// The dictionaries' notice and the settings' notice as one line
fn joined_notice(dicts: Option<String>, settings: Option<String>) -> Option<String> {
    match (dicts, settings) {
        (Some(dicts), Some(settings)) => {
            let settings = settings.strip_prefix("Sekka: ").unwrap_or(&settings);
            Some(format!("{dicts} {settings}"))
        }
        (dicts, settings) => dicts.or(settings),
    }
}

/// How a dictionary path appears in the notice
fn shown(path: Option<&Path>) -> String {
    path.map_or_else(
        || "場所が分かりません".to_string(),
        |p| p.display().to_string(),
    )
}

/// The path as the NUL-terminated UTF-8 string libsekka takes
fn c_path(path: &Path) -> Option<CString> {
    CString::new(path.to_str()?).ok()
}

/// Opens the master dictionary; null on failure
fn open_master(path: &Path) -> *mut SekkaDictionaryFfi {
    let Some(path) = c_path(path) else {
        return ptr::null_mut();
    };
    let mut error: c_int = capi::SEKKA_DICT_OK;
    // SAFETY: `path` and `error` outlive the call; the encoding may be null.
    unsafe { capi::sekka_file_dict_new_with_error(path.as_ptr(), ptr::null(), &mut error) }
}

/// Opens the user dictionary, creating its folder; null on failure
fn open_user(path: &Path) -> *mut SekkaDictionaryFfi {
    if let Some(folder) = path.parent().filter(|f| !f.as_os_str().is_empty()) {
        // A failure shows up as the open below failing.
        let _ = std::fs::create_dir_all(folder);
    }
    let Some(path) = c_path(path) else {
        return ptr::null_mut();
    };
    // SAFETY: `path` outlives the call; the encoding may be null.
    unsafe { capi::sekka_user_dict_new(path.as_ptr(), ptr::null()) }
}

#[cfg(test)]
mod tests {
    use super::*;
    use sekka_protocol::{KeyInput, Output, PROTOCOL_VERSION};
    use std::path::PathBuf;
    use std::time::Instant;

    /// A scratch folder of one test, removed on drop
    struct Scratch(PathBuf);

    impl Scratch {
        fn new(test: &str) -> Scratch {
            let dir = std::env::temp_dir()
                .join(format!("sekka-server-unit-{}-{test}", std::process::id()));
            let _ = std::fs::remove_dir_all(&dir);
            std::fs::create_dir_all(&dir).unwrap();
            Scratch(dir)
        }

        /// Dictionaries that are not there, so nothing outside this folder is touched
        fn config(&self) -> ServerConfig {
            ServerConfig {
                master_dict: Some(self.0.join("missing").join("master-dict.db")),
                user_dict: Some(self.0.join("user-dict.db")),
                settings: Some(self.0.join("missing").join("config.json")),
                reply_delay: Duration::ZERO,
            }
        }
    }

    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    /// Regression: `start` used to return before the owner thread had opened
    /// the dictionaries, so the pipe listened while the first key still had
    /// to wait for them, past its 100ms limit
    #[test]
    fn start_returns_once_the_dictionaries_are_open() {
        let scratch = Scratch::new("ready");
        let user_dict = scratch.0.join("user").join("user-dict.db");
        let server = Server::start(ServerConfig {
            user_dict: Some(user_dict.clone()),
            ..scratch.config()
        });
        assert!(
            user_dict.exists(),
            "the user dictionary is open when start returns"
        );
        server.shutdown();
    }

    /// The TIP's time limit of one key (`KEY_BUDGET` in `tip/src/client.rs`)
    const KEY_BUDGET: Duration = Duration::from_millis(100);

    /// The press of one ASCII letter, with Shift when it is uppercase
    fn letter(c: char) -> KeyInput {
        let shift = if c.is_ascii_uppercase() { 0x1 } else { 0 };
        KeyInput {
            vk: c.to_ascii_uppercase() as u32,
            ch: c as u32,
            ch_plain: c as u32,
            modifiers: shift,
            ..KeyInput::default()
        }
    }

    /// Sends `request` within `deadline`, as the TIP does, and returns the output
    fn output(conn: &mut InProcessConnection, request: &Request, deadline: Instant) -> Output {
        let left = deadline.saturating_duration_since(Instant::now());
        match conn.call(request, left) {
            Ok(Response::Output(output)) => output,
            other => panic!("{request:?}: {other:?}"),
        }
    }

    /// Regression: closing a connection that had learned used to save the
    /// user dictionary on the owner thread, and the next connection's first
    /// key waited behind that flush, past its 100ms limit (the `Kanji` row of
    /// the TIP's key table lost its `Ka`)
    #[test]
    fn a_close_does_not_make_the_next_key_wait_for_a_save() {
        let scratch = Scratch::new("close-save");
        let server = Server::start_with_save_delay(scratch.config(), Duration::from_millis(300));

        // Connection A types, converts and commits (libsekka learns), then closes.
        let mut a = server.connect_in_process();
        let deadline = Instant::now() + Duration::from_secs(5);
        for c in "kanji".chars() {
            output(&mut a, &Request::ProcessKey(letter(c)), deadline);
        }
        let ctrl_j = KeyInput {
            vk: 0x4A,
            ch: 0x0A,
            ch_plain: 'j' as u32,
            modifiers: 0x4,
            ..KeyInput::default()
        };
        output(&mut a, &Request::ProcessKey(ctrl_j), deadline);
        let enter = KeyInput {
            vk: 0x0D,
            ch: 0x0D,
            ch_plain: 0x0D,
            ..KeyInput::default()
        };
        output(&mut a, &Request::ProcessKey(enter), deadline);
        drop(a);

        // Connection B's first key, Hello included, as the TIP sends it.
        let mut b = server.connect_in_process();
        let deadline = Instant::now() + KEY_BUDGET;
        let hello = b.call(
            &Request::Hello {
                version: PROTOCOL_VERSION,
            },
            deadline.saturating_duration_since(Instant::now()),
        );
        assert!(
            matches!(hello, Ok(Response::Hello { .. })),
            "Hello within the key budget: {hello:?}"
        );
        let mut last = output(&mut b, &Request::ProcessKey(letter('K')), deadline);
        for c in "anji".chars() {
            let deadline = Instant::now() + KEY_BUDGET;
            last = output(&mut b, &Request::ProcessKey(letter(c)), deadline);
        }
        assert_eq!(last.preedit, "Kanji", "Kanji: the romaji is the preedit");
        server.shutdown();
    }

    #[test]
    fn a_missing_master_dictionary_is_told_in_hello() {
        let scratch = Scratch::new("missing-master");
        let server = Server::start(scratch.config());
        let mut conn = server.connect_in_process();
        let hello = conn
            .call(
                &Request::Hello {
                    version: PROTOCOL_VERSION,
                },
                Duration::from_secs(5),
            )
            .unwrap();
        let Response::Hello { version, notice } = hello else {
            panic!("{hello:?}");
        };
        assert_eq!(version, PROTOCOL_VERSION);
        let notice = notice.expect("a notice");
        assert!(notice.contains("マスター辞書"), "{notice}");
        assert!(!notice.contains("ユーザー辞書"), "{notice}");
        assert!(!notice.contains('\n'));
        server.shutdown();
    }

    #[test]
    fn invalid_settings_are_told_in_hello_with_the_dictionaries() {
        let scratch = Scratch::new("settings-notice");
        let settings = scratch.0.join("settings").join("config.json");
        std::fs::create_dir_all(settings.parent().unwrap()).unwrap();
        std::fs::write(&settings, r#"{"HintKey": "Ctrl+;"}"#).unwrap();
        let server = Server::start(ServerConfig {
            settings: Some(settings),
            ..scratch.config()
        });
        let mut conn = server.connect_in_process();
        let hello = conn
            .call(
                &Request::Hello {
                    version: PROTOCOL_VERSION,
                },
                Duration::from_secs(5),
            )
            .unwrap();
        let Response::Hello { notice, .. } = hello else {
            panic!("{hello:?}");
        };
        let notice = notice.expect("a notice");
        assert!(notice.starts_with("Sekka: "), "{notice}");
        assert!(notice.contains("マスター辞書"), "{notice}");
        assert!(notice.contains("HintKey"), "{notice}");
        assert_eq!(notice.matches("Sekka: ").count(), 1, "{notice}");
        assert!(!notice.contains('\n'));
        server.shutdown();
    }

    #[test]
    fn notices_join_into_one_line() {
        let dicts = Some("Sekka: 辞書".to_string());
        let settings = Some("Sekka: 設定".to_string());
        assert_eq!(
            joined_notice(dicts.clone(), settings.clone()).as_deref(),
            Some("Sekka: 辞書 設定")
        );
        assert_eq!(joined_notice(dicts.clone(), None), dicts);
        assert_eq!(joined_notice(None, settings.clone()), settings);
        assert_eq!(joined_notice(None, None), None);
    }

    #[test]
    fn another_protocol_version_is_an_error() {
        let scratch = Scratch::new("version");
        let server = Server::start(scratch.config());
        let mut conn = server.connect_in_process();
        let response = conn
            .call(&Request::Hello { version: 0 }, Duration::from_secs(5))
            .unwrap();
        assert!(matches!(response, Response::Error(_)), "{response:?}");
    }

    #[test]
    fn calls_after_shutdown_are_disconnected() {
        let scratch = Scratch::new("shutdown");
        let server = Server::start(scratch.config());
        let mut conn = server.connect_in_process();
        server.shutdown();
        let result = conn.call(&Request::Reset, Duration::from_secs(5));
        assert_eq!(result, Err(CallError::Disconnected));
    }

    #[test]
    fn a_timed_out_connection_stays_closed() {
        let scratch = Scratch::new("timeout");
        let server = Server::start(ServerConfig {
            reply_delay: Duration::from_millis(200),
            ..scratch.config()
        });
        let mut conn = server.connect_in_process();
        let hello = Request::Hello {
            version: PROTOCOL_VERSION,
        };
        assert!(
            conn.call(&hello, Duration::from_secs(5)).is_ok(),
            "Hello is never delayed"
        );
        assert_eq!(
            conn.call(&Request::Reset, Duration::from_millis(20)),
            Err(CallError::Timeout)
        );
        assert_eq!(
            conn.call(&Request::Reset, Duration::from_secs(5)),
            Err(CallError::Disconnected)
        );
    }
}
