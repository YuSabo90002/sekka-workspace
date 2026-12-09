// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The TIP's decisions, apart from TSF
//!
//! [`Client`] turns each key into requests to the server and the server's
//! answers into what TSF must do: eat the key or let it through, commit text,
//! show a preedit, tell the user something. It also decides what happens when
//! the server is not there, answers too slowly or goes away. It makes no
//! conversion decision: every key goes to the server, and libsekka decides.
//!
//! While a word is being registered (Ctrl-R), the document shows libsekka's
//! registration reading (the outermost step's) as the composition, and the
//! prompt and the word being assembled go to [`View::registration`] for the
//! popup. Which string goes where is the only thing decided here.
//!
//! It runs on any platform over any [`Transport`]; the TSF layer (Windows only)
//! only maps its results onto TSF. What the user sees besides the document
//! (the candidate window, the guide) is the server's snapshot in [`View`],
//! passed on as it came: the client never reorders, filters or makes up a
//! candidate, a label or a page.

use crate::cursor::utf8_to_utf16;
use crate::start_policy::{StartThrottle, START_INTERVAL};
use sekka_protocol::{
    CallError, CandidatePage, Guide, KeyInput, Output, PreeditState, Registration, Request,
    Response, Transport, Verdict, PROTOCOL_VERSION,
};
use std::time::{Duration, Instant};

/// How long one key may wait for the server, all calls together (the
/// end-to-end limit of the constitution, principle IV)
pub const KEY_BUDGET: Duration = Duration::from_millis(100);

/// What the user sees while the server cannot be reached
pub const SERVER_DOWN_NOTICE: &str =
    "Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）";

/// How the TIP reaches the server
pub trait Connector {
    /// Opens a new connection, or fails at once when there is no server
    fn connect(&mut self, timeout: Duration) -> Result<Box<dyn Transport>, CallError>;

    /// Starts a server in the background without waiting for it
    fn start_server(&mut self);
}

/// How a [`Client`] behaves
#[derive(Debug, Clone)]
pub struct ClientConfig {
    /// The time limit of one key ([`KEY_BUDGET`])
    pub key_budget: Duration,
    /// Whether this TIP may start the server (see
    /// [`crate::start_policy::may_start_server`])
    pub may_start_server: bool,
    /// How often the server may be started at most ([`START_INTERVAL`])
    pub start_interval: Duration,
}

impl Default for ClientConfig {
    fn default() -> ClientConfig {
        ClientConfig {
            key_budget: KEY_BUDGET,
            may_start_server: false,
            start_interval: START_INTERVAL,
        }
    }
}

/// A change to the document: commit text, then show the preedit
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Edit {
    /// Text to commit first (ending any composition), empty for none
    pub commit: String,
    /// The preedit afterwards; empty means no composition
    pub preedit: String,
    /// The cursor in `preedit`, in UTF-16 code units
    pub cursor: u32,
    /// libsekka's state of `preedit`: being typed, or a conversion result
    pub state: PreeditState,
}

/// The popup's lines while a word is being registered: libsekka's prompt and
/// the word being assembled, as the server sent them
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct RegistrationView {
    /// libsekka's prompt: every nested step's reading followed by `登録 `
    pub prompt: String,
    /// The word being assembled in the innermost step
    pub word: String,
    /// The cursor in `word`, in UTF-16 code units (libsekka sends a UTF-8 byte
    /// offset)
    pub cursor: u32,
}

impl RegistrationView {
    /// The lines of the server's `registration`, the cursor converted to
    /// UTF-16
    fn from_server(registration: &Registration) -> RegistrationView {
        RegistrationView {
            prompt: registration.prompt.clone(),
            word: registration.word.clone(),
            cursor: utf8_to_utf16(&registration.word, registration.cursor),
        }
    }
}

/// What to show besides the document after a request: the server's snapshot,
/// unchanged
///
/// The default (all `None`) shows nothing.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct View {
    /// The shown page of the candidate window, exactly as the server sent it;
    /// `None` closes the window. While registering, the innermost step's page.
    pub candidates: Option<CandidatePage>,
    /// The real-time guide, exactly as the server sent it; `None` when there
    /// is none
    pub guide: Option<Guide>,
    /// The prompt and the word while a word is being registered; `None`
    /// otherwise
    pub registration: Option<RegistrationView>,
}

/// What TSF must do with a key in the real stage (or with a click)
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct KeyAction {
    /// The answer to TSF (`pfEaten`): `false` lets the key reach the
    /// application, after `edit` is written
    pub eaten: bool,
    /// The change to write first, `None` when nothing changes
    pub edit: Option<Edit>,
    /// What to show afterwards besides the document
    pub view: View,
}

/// Whether the server is reachable, as far as this client knows
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Link {
    /// Nothing tried yet
    Unknown,
    /// The server answered a key in time
    Up,
    /// Unreachable; the user has been told
    Down,
}

/// The TIP's state for one thread: its connection and what it last showed
pub struct Client<C: Connector> {
    connector: C,
    config: ClientConfig,
    conn: Option<Box<dyn Transport>>,
    link: Link,
    /// The preedit the document shows now
    preedit: String,
    /// The cursor shown in `preedit` (UTF-16)
    cursor: u32,
    /// libsekka's state of the shown preedit
    state: PreeditState,
    /// Whether the server is registering a word (the shown preedit is then
    /// the registration reading)
    registering: bool,
    /// The key the test stage last saw, so the real stage of the same key does
    /// not spend the budget again on reconnecting
    tested: Option<KeyInput>,
    throttle: StartThrottle,
    /// The notice to show, taken by [`Client::take_notice`]
    notice: Option<String>,
    /// The last notice the server sent in `Hello`
    server_notice: Option<String>,
}

impl<C: Connector> Client<C> {
    /// A client that has not connected yet; it connects on the first key
    pub fn new(connector: C, config: ClientConfig) -> Client<C> {
        let throttle = StartThrottle::new(config.start_interval);
        Client {
            connector,
            config,
            conn: None,
            link: Link::Unknown,
            preedit: String::new(),
            cursor: 0,
            state: PreeditState::Empty,
            registering: false,
            tested: None,
            throttle,
            notice: None,
            server_notice: None,
        }
    }

    /// The preedit the document shows now
    pub fn preedit(&self) -> &str {
        &self.preedit
    }

    /// Whether a word is being registered, as far as the last answer told
    pub fn is_registering(&self) -> bool {
        self.registering
    }

    /// Whether a connection is open
    pub fn is_connected(&self) -> bool {
        self.conn.is_some()
    }

    /// The test stage (`OnTestKeyDown`/`OnTestKeyUp`): whether TSF should
    /// hand the key to the real stage
    ///
    /// True when the server would eat the key or commit and then forward it,
    /// and also when the server cannot answer while a preedit is shown, so the
    /// real stage can commit that preedit before the key goes on.
    pub fn test_key(&mut self, key: KeyInput) -> bool {
        let deadline = Instant::now() + self.config.key_budget;
        self.tested = Some(key);
        if !self.ensure_connected(deadline) {
            return !self.preedit.is_empty();
        }
        match self.call(&Request::TestKey(key), deadline) {
            Ok(Response::Verdict(verdict)) => {
                self.link = Link::Up;
                matches!(verdict, Verdict::Eat | Verdict::CommitThenForward)
            }
            Ok(_) | Err(_) => {
                self.lose_connection();
                !self.preedit.is_empty()
            }
        }
    }

    /// The real stage (`OnKeyDown`/`OnKeyUp`): what to write and whether the
    /// key is eaten
    ///
    /// The server's real answer decides, even when the state changed since
    /// the test stage. A key that commits and then forwards is not eaten: its
    /// commit is written first and the key goes on. When the server cannot
    /// answer, the preedit is committed as it is and the key goes on.
    pub fn process_key(&mut self, key: KeyInput) -> KeyAction {
        let deadline = Instant::now() + self.config.key_budget;
        let tested = self.tested.take() == Some(key);
        // The test stage of this key already tried to connect.
        let connected = if tested {
            self.conn.is_some()
        } else {
            self.ensure_connected(deadline)
        };
        if !connected {
            return self.fall_back();
        }
        match self.call(&Request::ProcessKey(key), deadline) {
            Ok(Response::Output(output)) => {
                self.link = Link::Up;
                self.action(output, |output| output.eaten && !output.forward)
            }
            Ok(_) | Err(_) => {
                self.lose_connection();
                self.fall_back()
            }
        }
    }

    /// A click on the candidate at absolute `index`
    /// ([`CandidatePage::first_index`] plus its position on the page): the
    /// server commits it
    ///
    /// The answer has the shape of [`Client::process_key`]'s, never eaten (no
    /// key is involved). Within the same time limit as one key; when the
    /// server cannot answer, the preedit is committed as it is.
    pub fn click(&mut self, index: u32) -> KeyAction {
        let deadline = Instant::now() + self.config.key_budget;
        self.tested = None;
        if !self.ensure_connected(deadline) {
            return self.fall_back();
        }
        match self.call(&Request::Click { index }, deadline) {
            Ok(Response::Output(output)) => {
                self.link = Link::Up;
                self.action(output, |_| false)
            }
            Ok(_) | Err(_) => {
                self.lose_connection();
                self.fall_back()
            }
        }
    }

    /// The composition ended outside the TIP, or the focus moved to another
    /// document: the server forgets the preedit
    ///
    /// What the server commits is not written: the application keeps the text
    /// of the ended composition as it is. While a word is being registered,
    /// the server ends the registration and registers nothing; the reading it
    /// commits is thrown away too (the text service has already taken the
    /// reading out of the composition it ends). Never connects.
    pub fn reset(&mut self) {
        self.tested = None;
        self.preedit.clear();
        self.cursor = 0;
        self.state = PreeditState::Empty;
        self.registering = false;
        if self.conn.is_some() {
            let deadline = Instant::now() + self.config.key_budget;
            match self.call(&Request::Reset, deadline) {
                Ok(Response::Output(_)) => {}
                Ok(_) | Err(_) => self.lose_connection(),
            }
        }
    }

    /// The notice to show now, if any (each one once)
    pub fn take_notice(&mut self) -> Option<String> {
        self.notice.take()
    }

    /// Connects when there is no connection, within `deadline`
    ///
    /// On failure the user is told (once per outage) and, when allowed, the
    /// server is started for the keys to come; this key does not wait for it.
    fn ensure_connected(&mut self, deadline: Instant) -> bool {
        if self.conn.is_some() {
            return true;
        }
        let remaining = deadline.saturating_duration_since(Instant::now());
        let mut conn = match self.connector.connect(remaining) {
            Ok(conn) => conn,
            Err(_) => {
                self.mark_down();
                if self.config.may_start_server && self.throttle.try_start(Instant::now()) {
                    self.connector.start_server();
                }
                return false;
            }
        };
        let remaining = deadline.saturating_duration_since(Instant::now());
        let hello = Request::Hello {
            version: PROTOCOL_VERSION,
        };
        match conn.call(&hello, remaining) {
            Ok(Response::Hello { version, notice }) if version == PROTOCOL_VERSION => {
                // The link counts as up only once a key is answered in time,
                // so a server that accepts but answers too slowly is not
                // announced again on every key.
                self.conn = Some(conn);
                if notice.is_some() && notice != self.server_notice {
                    self.notice.clone_from(&notice);
                }
                self.server_notice = notice;
                true
            }
            Ok(_) | Err(_) => {
                self.mark_down();
                false
            }
        }
    }

    /// One call within `deadline`
    fn call(&mut self, request: &Request, deadline: Instant) -> Result<Response, CallError> {
        let conn = self.conn.as_mut().ok_or(CallError::Disconnected)?;
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() {
            return Err(CallError::Timeout);
        }
        conn.call(request, remaining)
    }

    /// The connection failed: close it and tell the user
    fn lose_connection(&mut self) {
        self.conn = None;
        self.mark_down();
    }

    /// The server is unreachable; the first time since it was last reached,
    /// the user is told
    fn mark_down(&mut self) {
        if self.link != Link::Down {
            self.notice = Some(SERVER_DOWN_NOTICE.to_string());
        }
        self.link = Link::Down;
    }

    /// Without the server: commit the preedit as it is (nothing typed is lost)
    /// and let the key through
    ///
    /// While a word is being registered, the shown preedit is the
    /// registration reading: that reading is committed, as it is what the
    /// document shows, and the registration is gone with the server.
    fn fall_back(&mut self) -> KeyAction {
        self.registering = false;
        if self.preedit.is_empty() {
            return KeyAction::default();
        }
        let commit = std::mem::take(&mut self.preedit);
        self.cursor = 0;
        self.state = PreeditState::Empty;
        KeyAction {
            eaten: false,
            edit: Some(Edit {
                commit,
                preedit: String::new(),
                cursor: 0,
                state: PreeditState::Empty,
            }),
            view: View::default(),
        }
    }

    /// The action for the server's `output`: the edit it needs and the view it
    /// carries, with `eaten` deciding the answer to TSF
    fn action(&mut self, output: Output, eaten: impl FnOnce(&Output) -> bool) -> KeyAction {
        let eaten = eaten(&output);
        let edit = self.apply(&output);
        KeyAction {
            eaten,
            edit,
            view: View {
                registration: output
                    .registration
                    .as_ref()
                    .map(RegistrationView::from_server),
                candidates: output.candidates,
                guide: output.guide,
            },
        }
    }

    /// Records the server's output as shown and returns the edit it needs,
    /// `None` when the document already shows it
    ///
    /// While registering, the composition shows the registration reading,
    /// being typed, with the cursor at its end; it is never empty, so the
    /// composition stays even while the word is empty. Otherwise it shows
    /// libsekka's preedit, cursor and state as they came.
    fn apply(&mut self, output: &Output) -> Option<Edit> {
        let (preedit, cursor, state) = match &output.registration {
            Some(registration) => {
                let reading = registration.reading.as_str();
                let end = u32::try_from(reading.len()).unwrap_or(u32::MAX);
                (reading, utf8_to_utf16(reading, end), PreeditState::Input)
            }
            None => (
                output.preedit.as_str(),
                utf8_to_utf16(&output.preedit, output.cursor),
                output.state,
            ),
        };
        self.registering = output.registration.is_some();
        if output.commit.is_empty()
            && preedit == self.preedit
            && cursor == self.cursor
            && state == self.state
        {
            return None;
        }
        self.preedit = preedit.to_string();
        self.cursor = cursor;
        self.state = state;
        Some(Edit {
            commit: output.commit.clone(),
            preedit: preedit.to_string(),
            cursor,
            state,
        })
    }
}
