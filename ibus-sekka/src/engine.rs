// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The engine object: `org.freedesktop.IBus.Engine` on top of one libsekka
//! context
//!
//! The pure part (`process_key`, `focus_out`, `reset`) turns libsekka's
//! results into what goes back to IBus: the committed strings, the preedit and
//! the answer to `ProcessKeyEvent`. The interfaces only send those as signals
//! and reply. No decision about keys lives here: libsekka maps the IBus key
//! (`sekka_keysym_from_ibus_key`) and decides what it does
//! (`sekka_context_handle_key`).
//!
//! Nothing here logs a key, a preedit or a committed string.

use crate::ibus_text::{ibus_text, preedit_ibus_text};
use crate::sekka_ffi::{key_from_ibus, Context};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::{Mutex, PoisonError};
use zbus::object_server::SignalEmitter;
use zbus::zvariant::{OwnedObjectPath, Value};
use zbus::{interface, ObjectServer};

/// `IBUS_ENGINE_PREEDIT_CLEAR`: the daemon drops the preedit, without
/// committing it, when the focus moves
pub const PREEDIT_MODE_CLEAR: u32 = 0;

/// A preedit to show with `UpdatePreeditText`
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Preedit {
    /// The text
    pub text: String,
    /// The cursor, in characters (code points) from the start
    pub cursor: u32,
    /// Whether it is shown (false for an empty preedit)
    pub visible: bool,
}

impl Preedit {
    /// The empty, hidden preedit
    pub fn empty() -> Preedit {
        Preedit {
            text: String::new(),
            cursor: 0,
            visible: false,
        }
    }

    /// A preedit from libsekka's text and its cursor as a UTF-8 byte offset
    pub fn from_sekka(text: String, cursor_byte: i64) -> Preedit {
        if text.is_empty() {
            return Preedit::empty();
        }
        let cursor = cursor_chars(&text, cursor_byte);
        Preedit {
            text,
            cursor,
            visible: true,
        }
    }
}

/// The number of characters (code points) of `text` before the byte offset
/// `byte`
///
/// An offset outside the text, or inside a character, is taken as the end.
pub fn cursor_chars(text: &str, byte: i64) -> u32 {
    let end = text.chars().count() as u32;
    match usize::try_from(byte) {
        Ok(byte) if byte <= text.len() && text.is_char_boundary(byte) => {
            text[..byte].chars().count() as u32
        }
        _ => end,
    }
}

/// What a key event gives back to IBus
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct KeyOutcome {
    /// Strings to send with `CommitText`, in order, before the preedit
    pub commits: Vec<String>,
    /// The preedit to send with `UpdatePreeditText`, if it is to be sent
    pub preedit: Option<Preedit>,
    /// The answer to `ProcessKeyEvent`: true when the application must not
    /// get the key
    pub handled: bool,
}

impl KeyOutcome {
    /// Nothing is sent and the application gets the key
    pub fn pass() -> KeyOutcome {
        KeyOutcome {
            commits: Vec::new(),
            preedit: None,
            handled: false,
        }
    }
}

/// Reads the preedit of `ctx`
fn current_preedit(ctx: &mut Context) -> Preedit {
    let (text, cursor) = ctx.preedit();
    Preedit::from_sekka(text, cursor)
}

/// Handles one IBus key event
///
/// - libsekka gives no key, or does not consume it: nothing is sent and the
///   application gets the key (releases included).
/// - consumed without a forward request: the commits and the preedit are sent
///   and the key is handled.
/// - consumed with a forward request: the commits and the preedit are sent,
///   then the application gets the key itself.
pub fn process_key(ctx: &mut Context, keyval: u32, keycode: u32, state: u32) -> KeyOutcome {
    let Some(key) = key_from_ibus(keyval, keycode, state) else {
        return KeyOutcome::pass();
    };
    if !ctx.handle_key(key) {
        return KeyOutcome::pass();
    }
    let forward = ctx.take_forward_key();
    KeyOutcome {
        commits: ctx.take_commits(),
        preedit: Some(current_preedit(ctx)),
        handled: !forward,
    }
}

/// A real focus loss: the state is discarded without committing anything
/// (fcitx5-sekka's `reset(false)`); the preedit to send
pub fn focus_out(ctx: &mut Context) -> Preedit {
    ctx.reset();
    Preedit::empty()
}

/// An explicit reset: what is pending is committed, then the state is cleared
/// (fcitx5-sekka's `reset(true)`); the commits and the preedit to send
pub fn reset(ctx: &mut Context) -> (Vec<String>, Preedit) {
    ctx.finalize_for_reset();
    let commits = ctx.take_commits();
    ctx.reset();
    (commits, Preedit::empty())
}

/// Sends the commits, then the preedit
async fn emit(emitter: &SignalEmitter<'_>, commits: &[String], preedit: Option<&Preedit>) {
    for text in commits {
        if SekkaEngine::commit_text(emitter, ibus_text(text))
            .await
            .is_err()
        {
            eprintln!("ibus-engine-sekka: failed to send CommitText");
        }
    }
    if let Some(preedit) = preedit {
        let sent = SekkaEngine::update_preedit_text(
            emitter,
            preedit_ibus_text(&preedit.text),
            preedit.cursor,
            preedit.visible,
            PREEDIT_MODE_CLEAR,
        )
        .await;
        if sent.is_err() {
            eprintln!("ibus-engine-sekka: failed to send UpdatePreeditText");
        }
    }
}

/// The `org.freedesktop.IBus.Engine` interface of one engine object
pub struct SekkaEngine {
    ctx: Mutex<Context>,
    content_type: (u32, u32),
}

impl SekkaEngine {
    /// An engine on the context `ctx`
    pub fn new(ctx: Context) -> SekkaEngine {
        SekkaEngine {
            ctx: Mutex::new(ctx),
            content_type: (0, 0),
        }
    }

    /// Runs `f` on the context, catching a panic; `None` after a panic
    fn with_ctx<T>(&self, f: impl FnOnce(&mut Context) -> T) -> Option<T> {
        let result = catch_unwind(AssertUnwindSafe(|| {
            let mut ctx = self.ctx.lock().unwrap_or_else(PoisonError::into_inner);
            f(&mut ctx)
        }));
        if result.is_err() {
            eprintln!("ibus-engine-sekka: a panic was caught in the engine");
        }
        result.ok()
    }

    /// Drops the state without committing it and hides the preedit
    async fn drop_state(&self, emitter: &SignalEmitter<'_>) {
        if let Some(preedit) = self.with_ctx(focus_out) {
            emit(emitter, &[], Some(&preedit)).await;
        }
    }
}

// The methods IBus calls; the ones M029 has no use for accept the call and do
// nothing, so a daemon that calls them does not get an error. `FocusId`,
// `FocusInId` and `FocusOutId` are left out on purpose, so the daemon uses
// `FocusIn` and `FocusOut`. `spawn = false` handles the calls one by one in
// the order they arrive, so keys are never reordered.
#[interface(name = "org.freedesktop.IBus.Engine", spawn = false)]
impl SekkaEngine {
    /// A key was pressed or released; true when the application must not get it
    async fn process_key_event(
        &mut self,
        #[zbus(signal_emitter)] emitter: SignalEmitter<'_>,
        keyval: u32,
        keycode: u32,
        state: u32,
    ) -> bool {
        let Some(outcome) = self.with_ctx(|ctx| process_key(ctx, keyval, keycode, state)) else {
            return false;
        };
        emit(&emitter, &outcome.commits, outcome.preedit.as_ref()).await;
        outcome.handled
    }

    /// The focus left: nothing is committed
    async fn focus_out(&mut self, #[zbus(signal_emitter)] emitter: SignalEmitter<'_>) {
        self.drop_state(&emitter).await;
    }

    /// The engine is turned off; the daemon calls `FocusOut` first, so this is
    /// the same
    async fn disable(&mut self, #[zbus(signal_emitter)] emitter: SignalEmitter<'_>) {
        self.drop_state(&emitter).await;
    }

    /// An explicit reset: commit what is pending, then clear
    async fn reset(&mut self, #[zbus(signal_emitter)] emitter: SignalEmitter<'_>) {
        if let Some((commits, preedit)) = self.with_ctx(reset) {
            emit(&emitter, &commits, Some(&preedit)).await;
        }
    }

    /// The focus came in
    fn focus_in(&mut self) {}

    /// The engine is turned on
    fn enable(&mut self) {}

    /// The client's capabilities
    fn set_capabilities(&mut self, _caps: u32) {}

    /// Where the cursor is on the screen
    fn set_cursor_location(&mut self, _x: i32, _y: i32, _w: i32, _h: i32) {}

    /// The text around the cursor
    fn set_surrounding_text(&mut self, _text: Value<'_>, _cursor_pos: u32, _anchor_pos: u32) {}

    /// The purpose and hints of the input field, as a method
    #[zbus(name = "SetContentType")]
    fn set_content_type_call(&mut self, _purpose: u32, _hints: u32) {}

    /// The lookup table's previous page
    fn page_up(&mut self) {}

    /// The lookup table's next page
    fn page_down(&mut self) {}

    /// The lookup table's cursor up
    fn cursor_up(&mut self) {}

    /// The lookup table's cursor down
    fn cursor_down(&mut self) {}

    /// A candidate of the lookup table was clicked
    fn candidate_clicked(&mut self, _index: u32, _button: u32, _state: u32) {}

    /// A property was activated
    fn property_activate(&mut self, _name: String, _state: u32) {}

    /// A property is shown
    fn property_show(&mut self, _name: String) {}

    /// A property is hidden
    fn property_hide(&mut self, _name: String) {}

    /// A handwriting stroke
    fn process_hand_writing_event(&mut self, _coordinates: Vec<f64>) {}

    /// Handwriting strokes are cancelled
    fn cancel_hand_writing(&mut self, _n_strokes: u32) {}

    /// An event from a panel extension
    fn panel_extension_received(&mut self, _event: Value<'_>) {}

    /// Keys a panel extension registers
    fn panel_extension_register_keys(&mut self, _data: Value<'_>) {}

    /// The purpose and hints of the input field (set with
    /// `org.freedesktop.DBus.Properties.Set`); stored and not used
    #[zbus(property)]
    fn content_type(&self) -> (u32, u32) {
        self.content_type
    }

    /// Stores the purpose and hints of the input field
    #[zbus(property)]
    fn set_content_type(&mut self, value: (u32, u32)) {
        self.content_type = value;
    }

    /// Text to commit
    #[zbus(signal)]
    async fn commit_text(emitter: &SignalEmitter<'_>, text: Value<'_>) -> zbus::Result<()>;

    /// The preedit, its cursor in characters, whether it is shown, and the
    /// mode for a focus change
    #[zbus(signal)]
    async fn update_preedit_text(
        emitter: &SignalEmitter<'_>,
        text: Value<'_>,
        cursor_pos: u32,
        visible: bool,
        mode: u32,
    ) -> zbus::Result<()>;
}

/// The `org.freedesktop.IBus.Service` interface of an engine object:
/// `Destroy` removes the object and frees its context
pub struct EngineService {
    path: OwnedObjectPath,
}

impl EngineService {
    /// The service of the engine object at `path`
    pub fn new(path: OwnedObjectPath) -> EngineService {
        EngineService { path }
    }
}

#[interface(name = "org.freedesktop.IBus.Service", spawn = false)]
impl EngineService {
    /// Removes the engine object; its context is freed with it
    async fn destroy(&self, #[zbus(object_server)] server: &ObjectServer) {
        if server.remove::<SekkaEngine, _>(&self.path).await.is_err() {
            eprintln!("ibus-engine-sekka: the engine object to destroy was not found");
        }
        if server.remove::<EngineService, _>(&self.path).await.is_err() {
            eprintln!("ibus-engine-sekka: the engine service to destroy was not found");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const SHIFT: u32 = 1 << 0;
    const CONTROL: u32 = 1 << 2;
    const RELEASE: u32 = 1 << 30;
    const RETURN: u32 = 0xff0d;
    const BACKSPACE: u32 = 0xff08;

    fn press(ctx: &mut Context, keyval: u32, state: u32) -> KeyOutcome {
        process_key(ctx, keyval, 0, state)
    }

    /// Presses and releases each letter of `text`; the outcome of each press
    fn type_text(ctx: &mut Context, text: &str) -> Vec<KeyOutcome> {
        text.chars()
            .map(|c| {
                let (keyval, state) = if c.is_ascii_uppercase() {
                    (c as u32, SHIFT)
                } else {
                    (c as u32, 0)
                };
                let pressed = press(ctx, keyval, state);
                let released = press(ctx, keyval, state | RELEASE);
                assert_eq!(released, KeyOutcome::pass(), "a release must pass");
                pressed
            })
            .collect()
    }

    fn shown(text: &str, cursor: u32) -> Option<Preedit> {
        Some(Preedit {
            text: text.into(),
            cursor,
            visible: true,
        })
    }

    #[test]
    fn cursor_bytes_become_characters() {
        assert_eq!(cursor_chars("漢字", 6), 2);
        assert_eq!(cursor_chars("漢字", 3), 1);
        assert_eq!(cursor_chars("かんj", 7), 3);
        assert_eq!(cursor_chars("kanj", 4), 4);
        assert_eq!(cursor_chars("kanj", 2), 2);
        assert_eq!(cursor_chars("", 0), 0);
    }

    #[test]
    fn cursor_outside_or_inside_a_character_goes_to_the_end() {
        assert_eq!(cursor_chars("漢字", 7), 2);
        assert_eq!(cursor_chars("漢字", 100), 2);
        assert_eq!(cursor_chars("漢字", -1), 2);
        assert_eq!(cursor_chars("漢字", 1), 2);
        assert_eq!(cursor_chars("漢字", 4), 2);
        assert_eq!(cursor_chars("かんj", 5), 3);
    }

    #[test]
    fn an_empty_preedit_is_hidden() {
        assert_eq!(Preedit::from_sekka(String::new(), 0), Preedit::empty());
        assert_eq!(
            Preedit::from_sekka("漢字".into(), 6),
            Preedit {
                text: "漢字".into(),
                cursor: 2,
                visible: true
            }
        );
    }

    #[test]
    fn typing_shows_the_preedit_and_is_handled() {
        let mut ctx = Context::new().unwrap();
        let outcomes = type_text(&mut ctx, "aiu");
        let last = outcomes.last().unwrap();
        assert!(last.handled);
        assert!(last.commits.is_empty());
        assert_eq!(last.preedit, shown("aiu", 3));
        assert!(outcomes.iter().all(|o| o.handled && o.preedit.is_some()));
    }

    #[test]
    fn ctrl_j_converts_and_enter_commits_then_passes_the_key() {
        let mut ctx = Context::new().unwrap();
        type_text(&mut ctx, "kanji");
        let converted = press(&mut ctx, 'j' as u32, CONTROL);
        assert!(converted.handled);
        assert!(converted.commits.is_empty());
        assert_eq!(converted.preedit, shown("かんじ", 3));
        // The release of Ctrl-J does not convert again.
        assert_eq!(
            press(&mut ctx, 'j' as u32, CONTROL | RELEASE),
            KeyOutcome::pass()
        );

        let entered = press(&mut ctx, RETURN, 0);
        assert_eq!(entered.commits, vec!["かんじ".to_owned()]);
        assert_eq!(entered.preedit, Some(Preedit::empty()));
        assert!(!entered.handled, "Enter must reach the application");
        assert_eq!(press(&mut ctx, RETURN, RELEASE), KeyOutcome::pass());
    }

    #[test]
    fn keys_with_nothing_typed_pass_without_signals() {
        let mut ctx = Context::new().unwrap();
        assert_eq!(press(&mut ctx, 'a' as u32, CONTROL), KeyOutcome::pass());
        assert_eq!(press(&mut ctx, RETURN, 0), KeyOutcome::pass());
        assert_eq!(press(&mut ctx, BACKSPACE, 0), KeyOutcome::pass());
        assert_eq!(press(&mut ctx, 'j' as u32, CONTROL), KeyOutcome::pass());
        assert_eq!(press(&mut ctx, 'a' as u32, RELEASE), KeyOutcome::pass());
    }

    #[test]
    fn keyval_zero_passes() {
        let mut ctx = Context::new().unwrap();
        assert_eq!(press(&mut ctx, 0, 0), KeyOutcome::pass());
    }

    #[test]
    fn focus_out_commits_nothing_and_clears() {
        let mut ctx = Context::new().unwrap();
        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        assert_eq!(focus_out(&mut ctx), Preedit::empty());
        assert!(ctx.take_commits().is_empty());
        assert_eq!(ctx.preedit().0, "");
    }

    #[test]
    fn reset_commits_then_clears() {
        let mut ctx = Context::new().unwrap();
        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        let (commits, preedit) = reset(&mut ctx);
        assert_eq!(commits, vec!["かんじ".to_owned()]);
        assert_eq!(preedit, Preedit::empty());
        assert_eq!(ctx.preedit().0, "");
    }

    #[test]
    fn the_preedit_mode_is_clear() {
        assert_eq!(PREEDIT_MODE_CLEAR, 0);
    }
}
