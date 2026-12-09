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
use sekka_protocol::{CallError, Request, Response, Transport};
use std::collections::HashMap;
use std::ffi::{c_int, CString};
use std::path::Path;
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
    /// The connection closed: free its context and save the user dictionary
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
    /// Starts the owner thread, which opens the dictionaries of `config`, and
    /// returns once they are open
    ///
    /// So a server that can be reached (the pipe is made after this returns)
    /// can also answer: a client's first key does not wait for the
    /// dictionaries to open, which can take longer than the key's time limit.
    ///
    /// A dictionary that cannot be opened does not stop the server: it keeps
    /// running without it and says so in every `Hello` response.
    pub fn start(config: ServerConfig) -> Server {
        let (commands, receiver) = mpsc::channel();
        let (ready, opened) = mpsc::sync_channel(1);
        let owner = thread::Builder::new()
            .name("sekka-owner".to_string())
            .spawn(move || {
                let owner = Owner::open(&config);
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

/// One connection's context on the owner thread
struct Connection {
    session: Session,
    /// Whether a request that may change the user dictionary (a key, a click,
    /// a reset) was handled, so closing must save it
    may_have_learned: bool,
}

/// The state of the owner thread
struct Owner {
    dicts: Dictionaries,
    sessions: HashMap<u64, Connection>,
    notice: Option<String>,
    reply_delay: Duration,
}

impl Owner {
    fn open(config: &ServerConfig) -> Owner {
        let (dicts, notice) = Dictionaries::open(config);
        Owner {
            dicts,
            sessions: HashMap::new(),
            notice,
            reply_delay: config.reply_delay,
        }
    }

    fn run(mut self, commands: Receiver<Command>) {
        // A closed channel (every sender gone) stops the thread like Shutdown.
        while let Ok(command) = commands.recv() {
            match command {
                Command::Open(conn) => {
                    if let Some(session) = Session::new(&self.dicts.in_priority_order()) {
                        let connection = Connection {
                            session,
                            may_have_learned: false,
                        };
                        self.sessions.insert(conn, connection);
                    }
                }
                Command::Call {
                    conn,
                    request,
                    reply,
                } => {
                    let response = match self.sessions.get_mut(&conn) {
                        Some(connection) => {
                            connection.may_have_learned |= may_change_user_dict(&request);
                            connection.session.respond(&request, self.notice.as_deref())
                        }
                        None => Response::Error("no input context for this connection".to_string()),
                    };
                    if !self.reply_delay.is_zero() && !matches!(request, Request::Hello { .. }) {
                        thread::sleep(self.reply_delay);
                    }
                    let _ = reply.send(response);
                }
                Command::Close(conn) => {
                    // A connection that only said `Hello` or tested keys (a
                    // probe, or one that timed out at its first key) changed
                    // nothing, and saving would only delay the other
                    // connections' answers.
                    let closed = self.sessions.remove(&conn);
                    if closed.is_some_and(|c| c.may_have_learned) {
                        self.dicts.save_user_dict();
                    }
                }
                Command::Shutdown => break,
            }
        }
        // Contexts share the dictionaries, so they go first.
        self.sessions.clear();
        self.dicts.save_user_dict();
    }
}

/// Whether handling `request` may change the user dictionary (libsekka learns
/// from what is committed)
fn may_change_user_dict(request: &Request) -> bool {
    !matches!(request, Request::Hello { .. } | Request::TestKey(_))
}

/// The dictionary handles, freed on drop
struct Dictionaries {
    master: *mut SekkaDictionaryFfi,
    user: *mut SekkaDictionaryFfi,
}

impl Dictionaries {
    /// Opens both dictionaries, with the notice for the user when either fails
    fn open(config: &ServerConfig) -> (Dictionaries, Option<String>) {
        let mut problems = Vec::new();

        let master_path = config.master_dict.clone().or_else(default_master_dict);
        let master = master_path.as_deref().map_or(ptr::null_mut(), open_master);
        if master.is_null() {
            problems.push(format!(
                "マスター辞書を開けませんでした（{}）。漢字に変換できません。",
                shown(master_path.as_deref())
            ));
        }

        let user_path = config.user_dict.clone().or_else(default_user_dict);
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
    use sekka_protocol::PROTOCOL_VERSION;
    use std::path::PathBuf;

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

    #[test]
    fn only_requests_that_may_learn_make_a_close_save() {
        let key = sekka_protocol::KeyInput::default();
        let hello = Request::Hello {
            version: PROTOCOL_VERSION,
        };
        assert!(!may_change_user_dict(&hello));
        assert!(!may_change_user_dict(&Request::TestKey(key)));
        assert!(may_change_user_dict(&Request::ProcessKey(key)));
        assert!(may_change_user_dict(&Request::Click { index: 0 }));
        assert!(may_change_user_dict(&Request::Reset));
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
