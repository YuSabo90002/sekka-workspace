// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Telling the user about failures: a desktop notification on the session
//! bus and a line in the auxiliary text
//!
//! Three kinds of failure are told, in this order: the master dictionary
//! (not found, or cannot be opened), the user dictionary (cannot be opened,
//! also when another process holds it) and the settings file (unreadable, or
//! with values that are not accepted). Each notice is a fixed Japanese
//! sentence; its body names the kind and what to do, and may hold a
//! dictionary path or setting names, but never what was typed, a preedit, a
//! dictionary entry or a setting's value.
//!
//! The process keeps one [`Notices`] (never one per engine object, which
//! IBus makes again on each engine switch). For each kind it keeps the notice
//! told last; the same notice is not told again until its condition goes away
//! (the settings are fixed) and comes back. The dictionaries are opened once
//! per process, so their notices last until the engine restarts.
//!
//! A notification is sent on a second connection, to the session bus the
//! process inherited (`DBUS_SESSION_BUS_ADDRESS`), made the first time one is
//! needed and given up after [`CONNECT_TIMEOUT`]. `Notify` is sent with
//! `NO_REPLY_EXPECTED` and its reply is never awaited. Everything runs in a
//! task spawned on the process's executor, so no D-Bus method of the engine
//! and nothing before the IBus connection waits for a notification server.
//!
//! The auxiliary line shows the notices not shown yet from the next key press
//! that leaves a preedit, until the preedit is empty again; after that it is
//! not shown again.
//!
//! Logs name the kind of notice and the kind of error only.

use crate::config::ConfigProblem;
use crate::engine::CatchPanic;
use crate::sekka_ffi::DictOpen;
use async_executor::Executor;
use std::collections::HashMap;
use std::future::Future;
use std::path::Path;
use std::sync::{Arc, Mutex, PoisonError};
use std::time::Duration;
use zbus::message::{Flags, Message};
use zbus::zvariant::Value;
use zbus::Connection;

/// The bus name of the desktop notification server
pub const NOTIFICATIONS_NAME: &str = "org.freedesktop.Notifications";

/// The object path of the desktop notification server
pub const NOTIFICATIONS_PATH: &str = "/org/freedesktop/Notifications";

/// The interface of the desktop notification server
pub const NOTIFICATIONS_INTERFACE: &str = "org.freedesktop.Notifications";

/// The application name of every notification
pub const APP_NAME: &str = "Sekka";

/// The urgency hint of every notification: normal
pub const URGENCY_NORMAL: u8 = 1;

/// The expiration timeout of every notification: the server's default
pub const EXPIRE_DEFAULT: i32 = -1;

/// What starts a notification's summary and the auxiliary line
pub const PREFIX: &str = "Sekka: ";

/// What joins the notices on the auxiliary line
pub const SEPARATOR: &str = " / ";

/// How long connecting to the session bus may take before it is given up
pub const CONNECT_TIMEOUT: Duration = Duration::from_secs(5);

/// The sentence of a master dictionary that was not found
pub const MASTER_NOT_FOUND: &str = "マスター辞書が見つかりません";

/// The sentence of a master dictionary that cannot be opened
pub const MASTER_CANNOT_OPEN: &str = "マスター辞書を開けません";

/// The sentence of a user dictionary that cannot be opened
pub const USER_CANNOT_OPEN: &str = "ユーザー辞書を開けません";

/// The sentence of a settings file with a problem
pub const CONFIG_INVALID: &str = "設定に誤りがあります";

/// The prefix of every log line
const LOG: &str = "ibus-engine-sekka";

/// The kind of a notice, in the order they are shown
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NoticeKind {
    /// The master dictionary
    MasterDictionary,
    /// The user dictionary
    UserDictionary,
    /// The settings file
    Config,
}

impl NoticeKind {
    /// Every kind, in the order they are shown
    pub const ALL: [NoticeKind; 3] = [
        NoticeKind::MasterDictionary,
        NoticeKind::UserDictionary,
        NoticeKind::Config,
    ];

    /// The position of the kind in [`NoticeKind::ALL`]
    fn index(self) -> usize {
        match self {
            NoticeKind::MasterDictionary => 0,
            NoticeKind::UserDictionary => 1,
            NoticeKind::Config => 2,
        }
    }

    /// The kind's name in logs
    fn log_name(self) -> &'static str {
        match self {
            NoticeKind::MasterDictionary => "master dictionary",
            NoticeKind::UserDictionary => "user dictionary",
            NoticeKind::Config => "settings",
        }
    }
}

/// One notice: its kind, its sentence and the body of its notification
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Notice {
    /// The kind
    pub kind: NoticeKind,
    /// The short sentence, shown after [`PREFIX`]
    pub text: &'static str,
    /// What went wrong and what to do
    pub body: String,
}

impl Notice {
    /// The notice of how opening the master dictionary at `path` went;
    /// `None` when it was opened
    pub fn master_dictionary(result: DictOpen, path: Option<&Path>) -> Option<Notice> {
        let (text, body) = match result {
            DictOpen::Opened => return None,
            DictOpen::NoPath => (
                MASTER_NOT_FOUND,
                "マスター辞書（master-dict.db）が見つからないので、変換できません。\
                 辞書を入れるか設定の DictionaryPath を直してから、IBus を再起動してください。"
                    .to_owned(),
            ),
            DictOpen::Failed(code) => (
                MASTER_CANNOT_OPEN,
                format!(
                    "マスター辞書 {} を開けないので（コード {code}）、変換できません。\
                     辞書を入れ直してから、IBus を再起動してください。",
                    shown_path(path)
                ),
            ),
        };
        Some(Notice {
            kind: NoticeKind::MasterDictionary,
            text,
            body,
        })
    }

    /// The notice of how opening the user dictionary at `path` went; `None`
    /// when it was opened or there is no place for one
    pub fn user_dictionary(result: DictOpen, path: Option<&Path>) -> Option<Notice> {
        match result {
            DictOpen::Opened | DictOpen::NoPath => None,
            DictOpen::Failed(_) => Some(Notice {
                kind: NoticeKind::UserDictionary,
                text: USER_CANNOT_OPEN,
                body: format!(
                    "ユーザー辞書 {} を開けません。ほかのプログラム（fcitx5 版の Sekka など）が\
                     使っていないかを確かめてから、IBus を再起動してください。\
                     それまでマスター辞書で変換し、学習と単語登録は残りません。",
                    shown_path(path)
                ),
            }),
        }
    }

    /// The notice of a settings file with `problem`; `None` when there is none
    pub fn config(problem: &ConfigProblem) -> Option<Notice> {
        let body = match problem {
            ConfigProblem::None => return None,
            ConfigProblem::Unreadable => {
                "設定ファイル（ibus-sekka/config.json）を読めないので、すべての項目を既定値で動かします。\
                 ファイルを直すと、次にフォーカスしたときから効きます。"
                    .to_owned()
            }
            ConfigProblem::Rejected(names) => format!(
                "設定ファイル（ibus-sekka/config.json）の次の項目を受け付けられないので、\
                 既定値で動かします: {}。直すと、次にフォーカスしたときから効きます。",
                names.join("、")
            ),
        };
        Some(Notice {
            kind: NoticeKind::Config,
            text: CONFIG_INVALID,
            body,
        })
    }

    /// The summary of the notice's notification
    pub fn summary(&self) -> String {
        format!("{PREFIX}{}", self.text)
    }
}

/// A path as shown in a notification
fn shown_path(path: Option<&Path>) -> String {
    path.map_or_else(|| "(なし)".to_owned(), |path| path.display().to_string())
}

/// The `Notify` call of `notice`: `(susssasa{sv}i)` to the notification
/// server, with no reply expected
pub fn notify_message(notice: &Notice) -> zbus::Result<Message> {
    let hints: HashMap<&str, Value<'_>> = HashMap::from([("urgency", Value::U8(URGENCY_NORMAL))]);
    let body = (
        APP_NAME,
        0u32,
        "",
        notice.summary(),
        notice.body.as_str(),
        Vec::<&str>::new(),
        hints,
        EXPIRE_DEFAULT,
    );
    Message::method_call(NOTIFICATIONS_PATH, "Notify")?
        .destination(NOTIFICATIONS_NAME)?
        .interface(NOTIFICATIONS_INTERFACE)?
        .with_flags(Flags::NoReplyExpected)?
        .build(&body)
}

/// The notices of the process and which of them the auxiliary line has shown
///
/// This is the pure part of [`Notices`].
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct NoticeBoard {
    /// The notice of each kind now, by [`NoticeKind::index`]
    current: [Option<Notice>; 3],
    /// Whether the notice of each kind is still to be shown on the line
    unshown: [bool; 3],
    /// Whether the notice of each kind is on the line now
    showing: [bool; 3],
}

impl NoticeBoard {
    /// Sets the notice of `kind` to `notice`; the notice to send as a
    /// notification, when it differs from the one told last
    ///
    /// `None` clears the kind, so the same notice later is told again.
    pub fn update(&mut self, kind: NoticeKind, notice: Option<Notice>) -> Option<Notice> {
        let i = kind.index();
        match notice {
            None => {
                self.current[i] = None;
                self.unshown[i] = false;
                self.showing[i] = false;
                None
            }
            Some(notice) if self.current[i].as_ref() == Some(&notice) => None,
            Some(notice) => {
                self.current[i] = Some(notice.clone());
                self.unshown[i] = true;
                self.showing[i] = false;
                Some(notice)
            }
        }
    }

    /// The notice line of a view, and its effect on what is shown
    ///
    /// - `preedit_shown`: whether the view has a preedit. When it has none, the
    ///   line ends: the notices on it are never shown again.
    /// - `free`: whether nothing above the notices (the registration, the
    ///   Ctrl-X prompt) is shown; when something is, the notices wait.
    /// - `starts`: whether the view answers a key press, which puts the
    ///   notices not shown yet on the line.
    pub fn line(&mut self, preedit_shown: bool, free: bool, starts: bool) -> Option<String> {
        if !preedit_shown {
            self.showing = [false; 3];
            return None;
        }
        if !free {
            return None;
        }
        if starts {
            for i in 0..3 {
                if self.unshown[i] {
                    self.unshown[i] = false;
                    self.showing[i] = true;
                }
            }
        }
        let texts: Vec<&str> = NoticeKind::ALL
            .iter()
            .filter(|kind| self.showing[kind.index()])
            .filter_map(|kind| self.current[kind.index()].as_ref())
            .map(|notice| notice.text)
            .collect();
        (!texts.is_empty()).then(|| format!("{PREFIX}{}", texts.join(SEPARATOR)))
    }

    /// Whether the line shows a notice now
    pub fn showing(&self) -> bool {
        self.showing.iter().any(|&showing| showing)
    }
}

/// The connection to the session bus for notifications
enum SessionBus {
    /// Not tried yet
    Unopened,
    /// Being made; these notices wait for it
    Opening(Vec<Notice>),
    /// Made
    Open(Connection),
    /// It could not be made: no notification is sent
    Unavailable,
}

/// The process's state behind [`Notices`]
struct NoticeState {
    board: NoticeBoard,
    bus: SessionBus,
}

/// The process's one holder of the notices, shared by `main`, the factory and
/// every engine object
#[derive(Clone)]
pub struct Notices {
    state: Arc<Mutex<NoticeState>>,
    executor: Arc<Executor<'static>>,
}

impl Notices {
    /// No notices; notifications are sent from tasks on `executor`
    pub fn new(executor: Arc<Executor<'static>>) -> Notices {
        Notices {
            state: Arc::new(Mutex::new(NoticeState {
                board: NoticeBoard::default(),
                bus: SessionBus::Unopened,
            })),
            executor,
        }
    }

    /// Runs `f` on the board
    fn with_board<T>(&self, f: impl FnOnce(&mut NoticeBoard) -> T) -> T {
        f(&mut self
            .state
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .board)
    }

    /// Sets the notice of `kind` (see [`NoticeBoard::update`]); the notice to
    /// send, which the caller sends with [`Notices::send`] when it may
    pub fn update(&self, kind: NoticeKind, notice: Option<Notice>) -> Option<Notice> {
        self.with_board(|board| board.update(kind, notice))
    }

    /// Sets the settings notice from `problem` and sends its notification
    /// when it is new; nothing is awaited
    pub fn update_config(&self, problem: &ConfigProblem) {
        if let Some(notice) = self.update(NoticeKind::Config, Notice::config(problem)) {
            self.send(notice);
        }
    }

    /// The notice line of a view (see [`NoticeBoard::line`])
    pub fn line(&self, preedit_shown: bool, free: bool, starts: bool) -> Option<String> {
        self.with_board(|board| board.line(preedit_shown, free, starts))
    }

    /// Whether the auxiliary line shows a notice now
    pub fn showing(&self) -> bool {
        self.with_board(|board| board.showing())
    }

    /// Sends the notification of `notice` from a spawned task; returns at once
    pub fn send(&self, notice: Notice) {
        let mut state = self.state.lock().unwrap_or_else(PoisonError::into_inner);
        match &mut state.bus {
            SessionBus::Open(connection) => {
                let connection = connection.clone();
                drop(state);
                self.spawn(async move { send_notice(&connection, &notice).await });
            }
            SessionBus::Opening(waiting) => waiting.push(notice),
            SessionBus::Unavailable => eprintln!(
                "{LOG}: warning: no notification sent ({}): no session bus",
                notice.kind.log_name()
            ),
            SessionBus::Unopened => {
                state.bus = SessionBus::Opening(vec![notice]);
                drop(state);
                let notices = self.clone();
                self.spawn(async move { notices.open_bus().await });
            }
        }
    }

    /// Connects to the session bus, then sends the notices that waited for it
    async fn open_bus(self) {
        let connected = connect_session().await;
        let (waiting, connection) = {
            let mut state = self.state.lock().unwrap_or_else(PoisonError::into_inner);
            let waiting = match std::mem::replace(&mut state.bus, SessionBus::Unavailable) {
                SessionBus::Opening(waiting) => waiting,
                _ => Vec::new(),
            };
            match connected {
                Ok(connection) => {
                    state.bus = SessionBus::Open(connection.clone());
                    (waiting, Some(connection))
                }
                Err(kind) => {
                    eprintln!("{LOG}: warning: cannot connect to the session bus ({kind}); no notification is sent");
                    (waiting, None)
                }
            }
        };
        if let Some(connection) = connection {
            for notice in &waiting {
                send_notice(&connection, notice).await;
            }
        }
    }

    /// Runs `future` on the executor, a panic ending it
    fn spawn(&self, future: impl Future<Output = ()> + Send + 'static) {
        self.executor.spawn(CatchPanic(Box::pin(future))).detach();
    }
}

/// Connects to the session bus, giving up after [`CONNECT_TIMEOUT`]; the kind
/// of error when it fails
async fn connect_session() -> Result<Connection, &'static str> {
    let connect = async {
        match zbus::connection::Builder::session() {
            Ok(builder) => builder.build().await.map_err(|e| error_kind(&e)),
            Err(e) => Err(error_kind(&e)),
        }
    };
    let timeout = async {
        async_io::Timer::after(CONNECT_TIMEOUT).await;
        Err("timeout")
    };
    futures_lite::future::or(connect, timeout).await
}

/// Sends the notification of `notice` on `connection`, without waiting for a
/// reply; a failure is logged by its kind only
async fn send_notice(connection: &Connection, notice: &Notice) {
    let sent = match notify_message(notice) {
        Ok(message) => connection.send(&message).await,
        Err(e) => Err(e),
    };
    if let Err(e) = sent {
        eprintln!(
            "{LOG}: warning: failed to send a notification ({}): {}",
            notice.kind.log_name(),
            error_kind(&e)
        );
    }
}

/// The kind of a zbus error, for logs
fn error_kind(error: &zbus::Error) -> &'static str {
    match error {
        zbus::Error::Address(_) => "address",
        zbus::Error::InputOutput(_) | zbus::Error::Connection(..) => "I/O",
        zbus::Error::Handshake(_) => "handshake",
        zbus::Error::MethodError(..) | zbus::Error::FDO(_) => "method error",
        _ => "other",
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::config::ConfigProblem;
    use std::path::PathBuf;

    fn master_missing() -> Notice {
        Notice::master_dictionary(DictOpen::NoPath, None).unwrap()
    }

    fn rejected(names: &[&'static str]) -> Option<Notice> {
        Notice::config(&ConfigProblem::Rejected(names.to_vec()))
    }

    #[test]
    fn each_failure_has_its_fixed_sentence() {
        let path = PathBuf::from("/x/master-dict.db");
        assert_eq!(master_missing().text, "マスター辞書が見つかりません");
        assert_eq!(
            Notice::master_dictionary(DictOpen::Failed(3), Some(&path))
                .unwrap()
                .text,
            "マスター辞書を開けません"
        );
        assert_eq!(
            Notice::master_dictionary(DictOpen::Opened, Some(&path)),
            None
        );
        let user = PathBuf::from("/x/user-dict.db");
        assert_eq!(
            Notice::user_dictionary(DictOpen::Failed(-1), Some(&user))
                .unwrap()
                .text,
            "ユーザー辞書を開けません"
        );
        assert_eq!(Notice::user_dictionary(DictOpen::Opened, Some(&user)), None);
        assert_eq!(Notice::user_dictionary(DictOpen::NoPath, None), None);
        assert_eq!(
            Notice::config(&ConfigProblem::Unreadable).unwrap().text,
            "設定に誤りがあります"
        );
        assert_eq!(
            rejected(&["SelectionKeys"]).unwrap().text,
            "設定に誤りがあります"
        );
        assert_eq!(Notice::config(&ConfigProblem::None), None);
        assert_eq!(
            master_missing().summary(),
            "Sekka: マスター辞書が見つかりません"
        );
    }

    #[test]
    fn bodies_name_the_kind_paths_and_settings_but_no_values() {
        let path = PathBuf::from("/x/user-dict.db");
        let user = Notice::user_dictionary(DictOpen::Failed(-1), Some(&path)).unwrap();
        assert!(user.body.contains("/x/user-dict.db"));
        let config = rejected(&["HintKey", "SelectionKeys"]).unwrap();
        assert!(config.body.contains("HintKey、SelectionKeys"));
        // Only the names come in: the rejected values never reach a notice.
        assert!(!config.body.contains("!!"));
    }

    #[test]
    fn the_same_notice_is_sent_once_until_it_goes_away() {
        let mut board = NoticeBoard::default();
        let first = rejected(&["SelectionKeys"]);
        assert_eq!(board.update(NoticeKind::Config, first.clone()), first);
        assert_eq!(board.update(NoticeKind::Config, first.clone()), None);
        // Fixed, then broken the same way again: told again.
        assert_eq!(board.update(NoticeKind::Config, None), None);
        assert_eq!(board.update(NoticeKind::Config, first.clone()), first);
        // Broken another way: told again.
        let second = rejected(&["HintKey"]);
        assert_eq!(board.update(NoticeKind::Config, second.clone()), second);
        // Kinds are apart: a dictionary notice does not clear the settings one.
        let master = Some(master_missing());
        assert_eq!(
            board.update(NoticeKind::MasterDictionary, master.clone()),
            master
        );
        assert_eq!(board.update(NoticeKind::Config, second), None);
    }

    #[test]
    fn the_line_joins_the_notices_in_order_and_lasts_until_the_preedit_is_empty() {
        let mut board = NoticeBoard::default();
        board.update(NoticeKind::Config, rejected(&["SelectionKeys"]));
        board.update(NoticeKind::MasterDictionary, Some(master_missing()));
        // Not before a key press that leaves a preedit.
        assert_eq!(board.line(true, true, false), None);
        assert_eq!(board.line(false, true, true), None);
        let line = "Sekka: マスター辞書が見つかりません / 設定に誤りがあります";
        assert_eq!(board.line(true, true, true).as_deref(), Some(line));
        assert!(board.showing());
        // It stays while the preedit does, also for views that are not presses.
        assert_eq!(board.line(true, true, false).as_deref(), Some(line));
        assert_eq!(board.line(true, true, true).as_deref(), Some(line));
        // The preedit is empty again: never shown again.
        assert_eq!(board.line(false, true, false), None);
        assert!(!board.showing());
        assert_eq!(board.line(true, true, true), None);
    }

    #[test]
    fn the_line_waits_while_something_above_it_is_shown() {
        let mut board = NoticeBoard::default();
        board.update(
            NoticeKind::UserDictionary,
            Notice::user_dictionary(DictOpen::Failed(-1), None),
        );
        assert_eq!(board.line(true, false, true), None);
        assert!(!board.showing());
        assert_eq!(
            board.line(true, true, true).as_deref(),
            Some("Sekka: ユーザー辞書を開けません")
        );
        assert_eq!(board.line(true, false, true), None);
        assert!(board.showing());
    }

    #[test]
    fn a_settings_notice_that_goes_away_leaves_the_line() {
        let mut board = NoticeBoard::default();
        board.update(
            NoticeKind::Config,
            Notice::config(&ConfigProblem::Unreadable),
        );
        assert!(board.line(true, true, true).is_some());
        board.update(NoticeKind::Config, None);
        assert_eq!(board.line(true, true, true), None);
        assert!(!board.showing());
    }

    #[test]
    fn notices_and_the_line_hold_no_typed_text() {
        let mut board = NoticeBoard::default();
        let notices = [
            master_missing(),
            Notice::user_dictionary(DictOpen::Failed(-1), Some(Path::new("/d/user-dict.db")))
                .unwrap(),
            rejected(&["TriggerKey"]).unwrap(),
        ];
        for notice in &notices {
            board.update(notice.kind, Some(notice.clone()));
        }
        let line = board.line(true, true, true).unwrap();
        for text in [
            line.as_str(),
            notices[0].body.as_str(),
            notices[1].body.as_str(),
            notices[2].body.as_str(),
        ] {
            for typed in ["kanji", "Kanji", "かんじ", "漢字"] {
                assert!(!text.contains(typed), "{text}");
            }
        }
    }

    #[test]
    fn notify_has_the_freedesktop_shape_and_expects_no_reply() {
        let notice = master_missing();
        let message = notify_message(&notice).unwrap();
        let header = message.header();
        assert!(header.primary().flags().contains(Flags::NoReplyExpected));
        assert!(!header.primary().flags().contains(Flags::NoAutoStart));
        assert_eq!(
            header.destination().unwrap().as_str(),
            "org.freedesktop.Notifications"
        );
        assert_eq!(
            header.interface().unwrap().as_str(),
            "org.freedesktop.Notifications"
        );
        assert_eq!(
            header.path().unwrap().as_str(),
            "/org/freedesktop/Notifications"
        );
        assert_eq!(header.member().unwrap().as_str(), "Notify");
        let body = message.body();
        // The signature header field is written without the structure's parens.
        assert_eq!(body.signature().to_string_no_parens(), "susssasa{sv}i");
        #[allow(clippy::type_complexity)] // the shape of Notify's arguments
        let (app, replaces, icon, summary, text, actions, hints, expire): (
            String,
            u32,
            String,
            String,
            String,
            Vec<String>,
            HashMap<String, Value<'_>>,
            i32,
        ) = body.deserialize().unwrap();
        assert_eq!(app, "Sekka");
        assert_eq!(replaces, 0);
        assert_eq!(icon, "");
        assert_eq!(summary, "Sekka: マスター辞書が見つかりません");
        assert_eq!(text, notice.body);
        assert!(actions.is_empty());
        assert_eq!(hints.len(), 1);
        assert_eq!(hints["urgency"], Value::U8(1));
        assert_eq!(expire, -1);
    }
}
