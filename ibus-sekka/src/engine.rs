// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The engine object: `org.freedesktop.IBus.Engine` on top of one libsekka
//! context
//!
//! The pure part (`process_key`, `focus_out`, `reset`) turns libsekka's
//! results into what goes back to IBus: the committed strings, the view (the
//! preedit, the lookup table and the auxiliary text) and the answer to
//! `ProcessKeyEvent`. The interfaces only send those as signals and reply. No
//! decision about keys lives here: libsekka maps the IBus key
//! (`sekka_keysym_from_ibus_key`) and decides what it does
//! (`sekka_context_handle_key`). The lookup table is libsekka's shown page as
//! it is (candidates, labels and selection), never reordered or filtered.
//!
//! The view is always sent whole, in the order `UpdatePreeditText`,
//! `UpdateLookupTable`, `UpdateAuxiliaryText`, each with its visibility
//! spelled out; the `Show*`/`Hide*` signals are not used.
//!
//! While a consonant waits for its vowel, libsekka keeps showing the guide
//! from before it and says how long until the guide settles
//! (`sekka_context_live_guide_change_ms`). Each method that changes the state
//! then arms a one-shot timer, on the process's runtime, holding the guide
//! libsekka says will be shown then (`sekka_context_get_settled_guide_text`). When
//! it fires it only sends that guide with `UpdateAuxiliaryText`: it never
//! touches the context, commits, eats a key or changes the preedit. Every such
//! method first moves the engine to a new generation and drops the pending
//! timer; a timer sends only if the engine is still in its generation, which
//! it checks under the same write lock the methods hold while they send, so a
//! stale guide never lands after a newer view.
//!
//! While a word is being registered (`sekka_context_is_registering`), the
//! preedit is the word being assembled, underlined only over the part being
//! typed or converted, and the auxiliary text is the registration's reading
//! and prompt; the guide timer leaves the auxiliary text alone meanwhile.
//!
//! Nothing here logs a key, a preedit, a committed string, a candidate, a
//! guide, a prompt or a registration's reading or word.

use crate::config::{parse_trigger_keys, CandidateLayout, Settings, SharedConfig};
use crate::ibus_text::{
    ibus_lookup_table, ibus_text, preedit_ibus_text_with_underline, whole_underline, LookupTable,
    IBUS_ORIENTATION_HORIZONTAL, IBUS_ORIENTATION_VERTICAL,
};
use crate::notify::Notices;
use crate::sekka_ffi::{key_from_ibus, key_from_string, Context};
use std::future::Future;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::pin::Pin;
use std::sync::{Mutex, PoisonError};
use std::task::{Context as TaskContext, Poll};
use std::time::Duration;
use zbus::object_server::SignalEmitter;
use zbus::{interface, Connection, ObjectServer, OwnedObjectPath, Variant};
use zruntime::{Shared, SharedRuntime, Task};

/// `IBUS_ENGINE_PREEDIT_CLEAR`: the daemon drops the preedit, without
/// committing it, when the focus moves
pub const PREEDIT_MODE_CLEAR: u32 = 0;

/// The keysym libsekka means when it asks, on a consumed key release, for the
/// key to be forwarded: Space (`sekka_context_handle_key` reads that request
/// as "deliver a Space press and release")
pub const FORWARDED_SPACE_KEYSYM: u32 = 0x20;

/// `IBUS_FORWARD_MASK` of ibustypes.h: the key was forwarded by an engine
pub const IBUS_FORWARD_MASK: u32 = 1 << 25;

/// `IBUS_RELEASE_MASK` of ibustypes.h: the key is a release
pub const IBUS_RELEASE_MASK: u32 = 1 << 30;

/// How the lookup table is laid out, from the settings
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct TableLayout {
    /// How many candidates a page holds: the number of selection keys
    pub page_size: u32,
    /// `IBUS_ORIENTATION_*`: vertical or horizontal
    pub orientation: i32,
}

impl TableLayout {
    /// The layout the settings give: the page size is the number of selection
    /// keys, the orientation the candidate layout's
    pub fn from_settings(settings: &Settings) -> TableLayout {
        TableLayout {
            page_size: u32::try_from(settings.selection_keys.chars().count()).unwrap_or(u32::MAX),
            orientation: match settings.candidate_layout {
                CandidateLayout::Vertical => IBUS_ORIENTATION_VERTICAL,
                CandidateLayout::Horizontal => IBUS_ORIENTATION_HORIZONTAL,
            },
        }
    }
}

impl Default for TableLayout {
    /// The layout of the default settings: seven candidates, vertical
    fn default() -> TableLayout {
        TableLayout::from_settings(&Settings::default())
    }
}

/// Hands the key settings to `ctx`, as fcitx5-sekka's `applyKeyOptions` does,
/// and returns the lookup table layout they give
///
/// Each value goes as it is; libsekka decides what it means (a key it cannot
/// read turns that feature off). Applied again to a context in use, the
/// preedit stays, and a Space held down and a pending sticky shift are
/// dropped, as libsekka's setting functions document. A setting libsekka
/// refuses is logged by its name only.
pub fn configure(ctx: &mut Context, settings: &Settings) -> TableLayout {
    if !ctx.set_trigger_keys(&parse_trigger_keys(&settings.trigger_keys)) {
        eprintln!("ibus-engine-sekka: warning: libsekka refused TriggerKey");
    }
    if !ctx.set_sands(settings.sands) {
        eprintln!("ibus-engine-sekka: warning: libsekka refused SandS");
    }
    let (keysym, modifiers) = key_from_string(&settings.sticky_shift_key).unwrap_or((0, 0));
    if !ctx.set_sticky_key(keysym, modifiers) {
        eprintln!("ibus-engine-sekka: warning: libsekka refused StickyShiftKey");
    }
    let (keysym, modifiers) = key_from_string(&settings.hint_key).unwrap_or((0, 0));
    if !ctx.set_hint_key(keysym, modifiers) {
        eprintln!("ibus-engine-sekka: warning: libsekka refused HintKey");
    }
    if !ctx.set_selection_keys(&settings.selection_keys) {
        eprintln!("ibus-engine-sekka: warning: libsekka refused SelectionKeys");
    }
    TableLayout::from_settings(settings)
}

/// A preedit to show with `UpdatePreeditText`
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Preedit {
    /// The text
    pub text: String,
    /// The cursor, in characters (code points) from the start
    pub cursor: u32,
    /// Whether it is shown (false for an empty preedit)
    pub visible: bool,
    /// The characters `[start, end)` with a single underline; `None` for no
    /// underline
    pub underline: Option<(u32, u32)>,
}

impl Preedit {
    /// The empty, hidden preedit
    pub fn empty() -> Preedit {
        Preedit {
            text: String::new(),
            cursor: 0,
            visible: false,
            underline: None,
        }
    }

    /// A preedit from libsekka's text and its cursor as a UTF-8 byte offset,
    /// underlined as a whole
    pub fn from_sekka(text: String, cursor_byte: i64) -> Preedit {
        if text.is_empty() {
            return Preedit::empty();
        }
        let cursor = cursor_chars(&text, cursor_byte);
        Preedit {
            underline: whole_underline(&text),
            text,
            cursor,
            visible: true,
        }
    }

    /// The preedit while a word is being registered: libsekka's word, its
    /// cursor and the start of the part being typed or converted, both as
    /// UTF-8 byte offsets
    ///
    /// Only `[segment start, cursor)` is underlined, as fcitx5-sekka's
    /// `wordText` does; nothing is underlined when the start is negative,
    /// after the cursor or the same as it. An empty word is hidden.
    pub fn registering(text: String, cursor_byte: i64, segment_byte: i64) -> Preedit {
        if text.is_empty() {
            return Preedit::empty();
        }
        let cursor = cursor_chars(&text, cursor_byte);
        let underline = if segment_byte < 0 {
            None
        } else {
            let start = cursor_chars(&text, segment_byte);
            (start < cursor).then_some((start, cursor))
        };
        Preedit {
            text,
            cursor,
            visible: true,
            underline,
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

/// The shown page of libsekka's candidate window
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Page {
    /// The candidates of the page, in libsekka's order
    pub candidates: Vec<String>,
    /// The label of each candidate, as libsekka gives it (such as `"a. "`)
    pub labels: Vec<String>,
    /// The position of the selected candidate on the page
    pub cursor: u32,
}

/// A lookup table to send with `UpdateLookupTable`
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Lookup {
    /// The table
    pub table: LookupTable,
    /// Whether it is shown (false when there are no candidates)
    pub visible: bool,
}

impl Lookup {
    /// The lookup table for `page`, laid out as `layout`: the page as it is,
    /// shown; an empty, hidden table when there is no page
    pub fn from_page(page: Option<Page>, layout: TableLayout) -> Lookup {
        let (candidates, labels, cursor_pos, visible) = match page {
            Some(page) => (page.candidates, page.labels, page.cursor, true),
            None => (Vec::new(), Vec::new(), 0, false),
        };
        Lookup {
            table: LookupTable {
                page_size: layout.page_size,
                cursor_pos,
                cursor_visible: true,
                round: false,
                orientation: layout.orientation,
                candidates,
                labels,
            },
            visible,
        }
    }
}

/// An auxiliary text to send with `UpdateAuxiliaryText`
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AuxText {
    /// The text
    pub text: String,
    /// Whether it is shown (false for an empty text)
    pub visible: bool,
}

impl AuxText {
    /// The auxiliary text: the first that is not empty of the registration,
    /// the Ctrl-X prompt, the failure notice line and the real-time guide;
    /// hidden when all are empty
    pub fn compose(
        registration: String,
        prompt: String,
        notice: Option<String>,
        guide: String,
    ) -> AuxText {
        let text = [registration, prompt, notice.unwrap_or_default(), guide]
            .into_iter()
            .find(|text| !text.is_empty())
            .unwrap_or_default();
        let visible = !text.is_empty();
        AuxText { text, visible }
    }

    /// The auxiliary text: the Ctrl-X prompt when there is one, otherwise the
    /// real-time guide; hidden when both are empty
    pub fn from_prompt_and_guide(prompt: String, guide: String) -> AuxText {
        AuxText::compose(String::new(), prompt, None, guide)
    }
}

/// Everything shown for the input: the preedit, the lookup table and the
/// auxiliary text, sent together
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct View {
    /// The preedit
    pub preedit: Preedit,
    /// The lookup table
    pub lookup: Lookup,
    /// The auxiliary text
    pub aux: AuxText,
}

/// What a key event gives back to IBus
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct KeyOutcome {
    /// Strings to send with `CommitText`, in order, before the view
    pub commits: Vec<String>,
    /// The view to send, if it is to be sent
    pub view: Option<View>,
    /// The answer to `ProcessKeyEvent`: true when the application must not
    /// get the key
    pub handled: bool,
    /// Whether a Space press and release are to be forwarded to the
    /// application after the view (a SandS Space tapped alone)
    pub forward_space: bool,
}

impl KeyOutcome {
    /// Nothing is sent and the application gets the key
    pub fn pass() -> KeyOutcome {
        KeyOutcome {
            commits: Vec::new(),
            view: None,
            handled: false,
            forward_space: false,
        }
    }
}

/// Reads the preedit of `ctx`: the word being assembled while a word is
/// being registered, libsekka's preedit otherwise
fn current_preedit(ctx: &mut Context) -> Preedit {
    let (text, cursor) = ctx.preedit();
    if ctx.is_registering() {
        let segment = ctx.registration_segment_start();
        return Preedit::registering(text, cursor, segment);
    }
    Preedit::from_sekka(text, cursor)
}

/// The registration line of the auxiliary text: the reading, a space and the
/// prompt (fcitx5-sekka's auxUp for an application without a preedit of its
/// own); empty when not registering
fn registration_line(ctx: &mut Context) -> String {
    if !ctx.is_registering() {
        return String::new();
    }
    let reading = ctx.registration_reading();
    let prompt = ctx.registration_prompt();
    format!("{reading} {prompt}")
}

/// Reads the shown page of the candidate window of `ctx`; `None` when the
/// window is closed
fn current_page(ctx: &mut Context) -> Option<Page> {
    if ctx.candidate_count() <= 0 {
        return None;
    }
    let start = ctx.page_start();
    if start < 0 {
        return None;
    }
    let count = ctx.page_candidate_count();
    let candidates = ctx.candidates(start, count);
    let labels = (0..candidates.len())
        .map(|position| ctx.page_label(i32::try_from(position).unwrap_or(i32::MAX)))
        .collect();
    let cursor = u32::try_from(ctx.candidate_index() - start).unwrap_or(0);
    Some(Page {
        candidates,
        labels,
        cursor,
    })
}

/// Reads the auxiliary text of `ctx`, the first that is shown of: (1) the
/// registration, (2) the Ctrl-X prompt, (3) the failure notices of `notices`
/// not shown yet and (4) the real-time guide
///
/// `preedit_shown` says whether the view has a preedit and `starts` whether it
/// answers a key press; [`Notices::line`] says what they do to the notices.
/// While (1) or (2) is shown, the notices wait.
fn current_aux(
    ctx: &mut Context,
    notices: Option<&Notices>,
    preedit_shown: bool,
    starts: bool,
) -> AuxText {
    let registration = registration_line(ctx);
    let prompt = ctx.purge_prompt();
    let free = registration.is_empty() && prompt.is_empty();
    let notice = notices.and_then(|notices| notices.line(preedit_shown, free, starts));
    let guide = if free && notice.is_none() {
        ctx.live_guide()
    } else {
        String::new()
    };
    AuxText::compose(registration, prompt, notice, guide)
}

/// Reads the whole view of `ctx` as it is now, the lookup table laid out as
/// `layout`, with the failure notices of `notices` (see [`current_aux`])
pub fn current_view(
    ctx: &mut Context,
    layout: TableLayout,
    notices: Option<&Notices>,
    starts: bool,
) -> View {
    let preedit = current_preedit(ctx);
    let lookup = Lookup::from_page(current_page(ctx), layout);
    let aux = current_aux(ctx, notices, preedit.visible, starts);
    View {
        preedit,
        lookup,
        aux,
    }
}

/// What the real-time guide needs once a method has sent its view
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GuideStep {
    /// Nothing: the guide shown is the one to keep
    Keep,
    /// The guide settles in `after_ms` milliseconds without a key and then
    /// shows `text` (empty: nothing is shown)
    Settle {
        /// The wait libsekka gives, in milliseconds
        after_ms: u32,
        /// The guide to show then
        text: String,
    },
    /// The guide has already settled: show this auxiliary text now
    ShowNow(AuxText),
}

/// Decides what the real-time guide needs after a method, from the state of
/// `ctx` as it is now
///
/// `sent` is the auxiliary text the method sent with its view (`None` when it
/// sent no view), `was_pending` whether a timer was waiting when the method
/// began and `held` whether the auxiliary text shows a failure notice. While
/// a word is being registered, or the Ctrl-X prompt or a notice is shown, no
/// timer is armed and nothing else is shown, nor when the
/// settled guide is the one shown now. The wait comes from libsekka alone.
/// When it is already over, the guide is shown now if it differs from what
/// the method sent, or if the method sent nothing but dropped a pending timer
/// (a key held past the wait).
pub fn guide_step(
    ctx: &mut Context,
    sent: Option<&AuxText>,
    was_pending: bool,
    held: bool,
) -> GuideStep {
    if held || ctx.is_registering() || !ctx.purge_prompt().is_empty() {
        return GuideStep::Keep;
    }
    let after_ms = ctx.live_guide_change_ms();
    if after_ms > 0 {
        let text = ctx.settled_guide();
        // The guide shown until then is the live one; a timer that would show
        // the same text again is not needed.
        if text == ctx.live_guide() {
            return GuideStep::Keep;
        }
        return GuideStep::Settle { after_ms, text };
    }
    match sent {
        Some(sent) => {
            let now = current_aux(ctx, None, false, false);
            if now == *sent {
                GuideStep::Keep
            } else {
                GuideStep::ShowNow(now)
            }
        }
        None if was_pending => GuideStep::ShowNow(current_aux(ctx, None, false, false)),
        None => GuideStep::Keep,
    }
}

/// Handles one IBus key event
///
/// - libsekka gives no key, or does not consume it: nothing is sent and the
///   application gets the key (releases included).
/// - consumed without a forward request: the commits and the view are sent and
///   the key is handled.
/// - a press consumed with a forward request: the commits and the view are
///   sent, then the application gets the key itself.
/// - a release consumed with a forward request (libsekka's request to deliver
///   a Space press and release, a SandS Space tapped alone): the commits and
///   the view are sent, then a Space press and release are forwarded, and the
///   release itself is handled.
///
/// The lookup table is laid out as `layout`. A press may put the failure
/// notices of `notices` on the auxiliary text (see [`current_aux`]); the
/// notices never change whether the key is handled.
pub fn process_key(
    ctx: &mut Context,
    layout: TableLayout,
    notices: Option<&Notices>,
    keyval: u32,
    keycode: u32,
    state: u32,
) -> KeyOutcome {
    let Some(key) = key_from_ibus(keyval, keycode, state) else {
        return KeyOutcome::pass();
    };
    if !ctx.handle_key(key) {
        return KeyOutcome::pass();
    }
    let forward = ctx.take_forward_key();
    let forward_space = forward && key.is_release;
    KeyOutcome {
        commits: ctx.take_commits(),
        view: Some(current_view(ctx, layout, notices, !key.is_release)),
        handled: !forward || forward_space,
        forward_space,
    }
}

/// A real focus loss: the state is discarded without committing anything
/// (fcitx5-sekka's `reset(false)`); the view to send, read from the state
/// after that, which ends the failure notice line of `notices`
pub fn focus_out(ctx: &mut Context, layout: TableLayout, notices: Option<&Notices>) -> View {
    ctx.reset();
    current_view(ctx, layout, notices, false)
}

/// An explicit reset: what is pending is committed, then the state is cleared
/// (fcitx5-sekka's `reset(true)`); the commits and the view to send, read
/// from the state after that, which ends the failure notice line of `notices`
pub fn reset(
    ctx: &mut Context,
    layout: TableLayout,
    notices: Option<&Notices>,
) -> (Vec<String>, View) {
    ctx.finalize_for_reset();
    let commits = ctx.take_commits();
    ctx.reset();
    (commits, current_view(ctx, layout, notices, false))
}

/// Sends the commits, then the view: the preedit, the lookup table and the
/// auxiliary text, in that order
async fn emit(emitter: &SignalEmitter<'_>, commits: &[String], view: Option<&View>) {
    for text in commits {
        if SekkaEngine::commit_text(emitter, ibus_text(text))
            .await
            .is_err()
        {
            eprintln!("ibus-engine-sekka: failed to send CommitText");
        }
    }
    let Some(view) = view else {
        return;
    };
    let preedit = &view.preedit;
    let sent = SekkaEngine::update_preedit_text(
        emitter,
        preedit_ibus_text_with_underline(&preedit.text, preedit.underline),
        preedit.cursor,
        preedit.visible,
        PREEDIT_MODE_CLEAR,
    )
    .await;
    if sent.is_err() {
        eprintln!("ibus-engine-sekka: failed to send UpdatePreeditText");
    }
    let sent = SekkaEngine::update_lookup_table(
        emitter,
        ibus_lookup_table(&view.lookup.table),
        view.lookup.visible,
    )
    .await;
    if sent.is_err() {
        eprintln!("ibus-engine-sekka: failed to send UpdateLookupTable");
    }
    let sent =
        SekkaEngine::update_auxiliary_text(emitter, ibus_text(&view.aux.text), view.aux.visible)
            .await;
    if sent.is_err() {
        eprintln!("ibus-engine-sekka: failed to send UpdateAuxiliaryText");
    }
}

/// Forwards a Space press and then its release to the application, with the
/// keycode of the release that asked for it and the forward mask set
async fn emit_forward_space(emitter: &SignalEmitter<'_>, keycode: u32) {
    for state in [IBUS_FORWARD_MASK, IBUS_FORWARD_MASK | IBUS_RELEASE_MASK] {
        let sent =
            SekkaEngine::forward_key_event(emitter, FORWARDED_SPACE_KEYSYM, keycode, state).await;
        if sent.is_err() {
            eprintln!("ibus-engine-sekka: failed to send ForwardKeyEvent");
        }
    }
}

/// Sends the auxiliary text alone
async fn emit_aux(emitter: &SignalEmitter<'_>, aux: &AuxText) {
    let sent = SekkaEngine::update_auxiliary_text(emitter, ibus_text(&aux.text), aux.visible).await;
    if sent.is_err() {
        eprintln!("ibus-engine-sekka: failed to send UpdateAuxiliaryText");
    }
}

/// A future that turns a panic while it is polled into its end, so a task (a
/// guide timer, a notification) never takes the runtime (and the engine)
/// down
pub(crate) struct CatchPanic(pub(crate) Pin<Box<dyn Future<Output = ()> + Send>>);

impl Future for CatchPanic {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut TaskContext<'_>) -> Poll<()> {
        let inner = self.0.as_mut();
        match catch_unwind(AssertUnwindSafe(|| inner.poll(cx))) {
            Ok(poll) => poll,
            Err(_) => {
                eprintln!("ibus-engine-sekka: a panic was caught in a background task");
                Poll::Ready(())
            }
        }
    }
}

/// The real-time guide timer of one engine object: where timers run, the
/// object's path, the generation and the pending timer
pub struct GuideClock {
    runtime: SharedRuntime,
    path: OwnedObjectPath,
    generation: u64,
    timer: Option<Task<(), Shared>>,
}

impl GuideClock {
    /// The clock of the engine object at `path`, whose timers run on
    /// `runtime`
    pub fn new(runtime: SharedRuntime, path: OwnedObjectPath) -> GuideClock {
        GuideClock {
            runtime,
            path,
            generation: 0,
            timer: None,
        }
    }

    /// Moves to a new generation and drops the pending timer; whether one was
    /// pending
    fn advance(&mut self) -> bool {
        self.generation = self.generation.wrapping_add(1);
        self.timer.take().is_some()
    }

    /// Arms a timer that, after `after_ms` milliseconds, sends `text` as the
    /// auxiliary text if the engine is still in this generation
    fn arm(&mut self, connection: Connection, after_ms: u32, text: String) {
        let generation = self.generation;
        let path = self.path.clone();
        let delay = self
            .runtime
            .sleep(Duration::from_millis(u64::from(after_ms)));
        let timer = async move {
            delay.await;
            fire(connection, path, generation, text).await;
        };
        self.timer = Some(
            self.runtime
                .spawn("guide timer", CatchPanic(Box::pin(timer))),
        );
    }
}

/// A timer has fired: sends `text` as the auxiliary text of the engine object
/// at `path`, holding its write lock, if the engine is still in `generation`
///
/// After `Destroy` the object is gone and nothing is done. The timer runs
/// outside any method, so waiting for the lock here cannot deadlock.
async fn fire(connection: Connection, path: OwnedObjectPath, generation: u64, text: String) {
    let Ok(iface) = connection
        .object_server()
        .interface::<_, SekkaEngine>(&path)
        .await
    else {
        return;
    };
    let mut engine = iface.get_mut().await;
    // A failure notice or a registration on the auxiliary text is not
    // replaced by the guide.
    if engine.clock.generation != generation
        || engine.notices.showing()
        || engine.with_ctx(|ctx| ctx.is_registering()) != Some(false)
    {
        return;
    }
    // This is the pending timer of the generation: let it finish on its own.
    if let Some(timer) = engine.clock.timer.take() {
        timer.detach();
    }
    let aux = AuxText::from_prompt_and_guide(String::new(), text);
    emit_aux(iface.signal_emitter(), &aux).await;
}

/// The `org.freedesktop.IBus.Engine` interface of one engine object
pub struct SekkaEngine {
    ctx: Mutex<Context>,
    clock: GuideClock,
    content_type: (u32, u32),
    config: SharedConfig,
    applied: u64,
    layout: TableLayout,
    notices: Notices,
}

impl SekkaEngine {
    /// An engine on the context `ctx`, with the guide timer `clock`; `ctx`
    /// already has the settings of generation `applied` of `config`, which
    /// gave `layout`; it shows the process's failure notices `notices`
    pub fn new(
        ctx: Context,
        clock: GuideClock,
        config: SharedConfig,
        applied: u64,
        layout: TableLayout,
        notices: Notices,
    ) -> SekkaEngine {
        SekkaEngine {
            ctx: Mutex::new(ctx),
            clock,
            content_type: (0, 0),
            config,
            applied,
            layout,
            notices,
        }
    }

    /// Reads the settings file again, updates the settings notice (its
    /// notification goes from a spawned task) and, when the file is of a new
    /// generation, hands the key settings to the context and takes their
    /// table layout
    ///
    /// Only `FocusIn` calls this: the settings never change while keys are
    /// being typed. Nothing is awaited.
    fn reload_settings(&mut self) {
        let config = &self.config;
        let Ok(snapshot) = catch_unwind(AssertUnwindSafe(|| {
            config.refresh();
            config.snapshot()
        })) else {
            eprintln!("ibus-engine-sekka: a panic was caught while reading the settings");
            return;
        };
        self.notices.update_config(&snapshot.problem);
        if snapshot.generation == self.applied {
            return;
        }
        if let Some(layout) = self.with_ctx(|ctx| configure(ctx, &snapshot.settings)) {
            self.layout = layout;
            self.applied = snapshot.generation;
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

    /// Runs `f` on the context, then decides what the guide needs; the method
    /// must have called `clock.advance` first, which said `was_pending`
    fn change<T>(
        &self,
        was_pending: bool,
        f: impl FnOnce(&mut Context) -> (Vec<String>, Option<View>, T),
    ) -> Option<(Vec<String>, Option<View>, T, GuideStep)> {
        let notices = &self.notices;
        self.with_ctx(|ctx| {
            let (commits, view, extra) = f(ctx);
            let step = guide_step(
                ctx,
                view.as_ref().map(|view| &view.aux),
                was_pending,
                notices.showing(),
            );
            (commits, view, extra, step)
        })
    }

    /// Sends the commits and the view, then does what the guide needs
    async fn send(
        &mut self,
        emitter: &SignalEmitter<'_>,
        commits: &[String],
        view: Option<&View>,
        step: GuideStep,
    ) {
        emit(emitter, commits, view).await;
        match step {
            GuideStep::Keep => {}
            GuideStep::Settle { after_ms, text } => {
                self.clock.arm(emitter.connection().clone(), after_ms, text);
            }
            GuideStep::ShowNow(aux) => emit_aux(emitter, &aux).await,
        }
    }

    /// Drops the state without committing it and sends the view after that
    async fn drop_state(&mut self, emitter: &SignalEmitter<'_>) {
        let was_pending = self.clock.advance();
        let layout = self.layout;
        let notices = self.notices.clone();
        let changed = self.change(was_pending, |ctx| {
            (Vec::new(), Some(focus_out(ctx, layout, Some(&notices))), ())
        });
        if let Some((commits, view, (), step)) = changed {
            self.send(emitter, &commits, view.as_ref(), step).await;
        }
    }
}

// The methods IBus calls; the ones the engine has no use for accept the call
// and do nothing, so a daemon that calls them does not get an error. The
// panel's mouse operations on the lookup table (`PageUp`, `PageDown`,
// `CursorUp`, `CursorDown`, `CandidateClicked`) are among them: paging and
// choosing are done with keys, through libsekka. `FocusId`,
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
        // A press or a release: the pending timer belongs to the state
        // before it, so it goes, and is armed again from the state after.
        let was_pending = self.clock.advance();
        let layout = self.layout;
        let notices = self.notices.clone();
        let changed = self.change(was_pending, |ctx| {
            let outcome = process_key(ctx, layout, Some(&notices), keyval, keycode, state);
            (
                outcome.commits,
                outcome.view,
                (outcome.handled, outcome.forward_space),
            )
        });
        let Some((commits, view, (handled, forward_space), step)) = changed else {
            return false;
        };
        self.send(&emitter, &commits, view.as_ref(), step).await;
        if forward_space {
            emit_forward_space(&emitter, keycode).await;
        }
        handled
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
        let was_pending = self.clock.advance();
        let layout = self.layout;
        let notices = self.notices.clone();
        let changed = self.change(was_pending, |ctx| {
            let (commits, view) = reset(ctx, layout, Some(&notices));
            (commits, Some(view), ())
        });
        if let Some((commits, view, (), step)) = changed {
            self.send(&emitter, &commits, view.as_ref(), step).await;
        }
    }

    /// The focus came in: the key settings are read again, and applied when
    /// the settings file changed
    fn focus_in(&mut self) {
        self.reload_settings();
    }

    /// The engine is turned on
    fn enable(&mut self) {}

    /// The client's capabilities
    fn set_capabilities(&mut self, _caps: u32) {}

    /// Where the cursor is on the screen
    fn set_cursor_location(&mut self, _x: i32, _y: i32, _w: i32, _h: i32) {}

    /// The text around the cursor
    fn set_surrounding_text(&mut self, _text: Variant<'_>, _cursor_pos: u32, _anchor_pos: u32) {}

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
    fn panel_extension_received(&mut self, _event: Variant<'_>) {}

    /// Keys a panel extension registers
    fn panel_extension_register_keys(&mut self, _data: Variant<'_>) {}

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
    async fn commit_text(emitter: &SignalEmitter<'_>, text: Variant<'_>) -> zbus::Result<()>;

    /// The preedit, its cursor in characters, whether it is shown, and the
    /// mode for a focus change
    #[zbus(signal)]
    async fn update_preedit_text(
        emitter: &SignalEmitter<'_>,
        text: Variant<'_>,
        cursor_pos: u32,
        visible: bool,
        mode: u32,
    ) -> zbus::Result<()>;

    /// The lookup table (an `IBusLookupTable`) and whether it is shown
    #[zbus(signal)]
    async fn update_lookup_table(
        emitter: &SignalEmitter<'_>,
        table: Variant<'_>,
        visible: bool,
    ) -> zbus::Result<()>;

    /// The auxiliary text (an `IBusText`) and whether it is shown
    #[zbus(signal)]
    async fn update_auxiliary_text(
        emitter: &SignalEmitter<'_>,
        text: Variant<'_>,
        visible: bool,
    ) -> zbus::Result<()>;

    /// A key for the application, as the keyval, keycode and state of an IBus
    /// key event
    #[zbus(signal)]
    async fn forward_key_event(
        emitter: &SignalEmitter<'_>,
        keyval: u32,
        keycode: u32,
        state: u32,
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
        process_key(ctx, TableLayout::default(), None, keyval, 0, state)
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

    fn preedit_of(outcome: &KeyOutcome) -> Option<Preedit> {
        outcome.view.as_ref().map(|view| view.preedit.clone())
    }

    fn shown(text: &str, cursor: u32) -> Option<Preedit> {
        Some(Preedit {
            text: text.into(),
            cursor,
            visible: true,
            underline: whole_underline(text),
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
                visible: true,
                underline: Some((0, 2)),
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
        assert_eq!(preedit_of(last), shown("aiu", 3));
        assert!(outcomes.iter().all(|o| o.handled && o.view.is_some()));
    }

    #[test]
    fn ctrl_j_converts_and_enter_commits_then_passes_the_key() {
        let mut ctx = Context::new().unwrap();
        type_text(&mut ctx, "kanji");
        let converted = press(&mut ctx, 'j' as u32, CONTROL);
        assert!(converted.handled);
        assert!(converted.commits.is_empty());
        assert_eq!(preedit_of(&converted), shown("かんじ", 3));
        // The release of Ctrl-J does not convert again.
        assert_eq!(
            press(&mut ctx, 'j' as u32, CONTROL | RELEASE),
            KeyOutcome::pass()
        );

        let entered = press(&mut ctx, RETURN, 0);
        assert_eq!(entered.commits, vec!["かんじ".to_owned()]);
        assert_eq!(preedit_of(&entered), Some(Preedit::empty()));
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
        assert_eq!(
            focus_out(&mut ctx, TableLayout::default(), None).preedit,
            Preedit::empty()
        );
        assert!(ctx.take_commits().is_empty());
        assert_eq!(ctx.preedit().0, "");
    }

    #[test]
    fn reset_commits_then_clears() {
        let mut ctx = Context::new().unwrap();
        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        let (commits, view) = reset(&mut ctx, TableLayout::default(), None);
        assert_eq!(commits, vec!["かんじ".to_owned()]);
        assert_eq!(view.preedit, Preedit::empty());
        assert_eq!(ctx.preedit().0, "");
    }

    #[test]
    fn the_preedit_mode_is_clear() {
        assert_eq!(PREEDIT_MODE_CLEAR, 0);
    }

    fn configured() -> Context {
        let mut ctx = Context::new().unwrap();
        configure(&mut ctx, &Settings::default());
        ctx
    }

    /// The view after an empty state: nothing is shown
    fn hidden_view() -> View {
        View {
            preedit: Preedit::empty(),
            lookup: Lookup::from_page(None, TableLayout::default()),
            aux: AuxText::from_prompt_and_guide(String::new(), String::new()),
        }
    }

    #[test]
    fn a_page_becomes_the_lookup_table_as_it_is() {
        let lookup = Lookup::from_page(
            Some(Page {
                candidates: vec!["幹事".into(), "漢字".into(), "感じ".into()],
                labels: vec!["a. ".into(), "s. ".into(), "d. ".into()],
                cursor: 2,
            }),
            TableLayout::default(),
        );
        assert!(lookup.visible);
        assert_eq!(
            lookup.table,
            LookupTable {
                page_size: 7,
                cursor_pos: 2,
                cursor_visible: true,
                round: false,
                orientation: 1,
                candidates: vec!["幹事".into(), "漢字".into(), "感じ".into()],
                labels: vec!["a. ".into(), "s. ".into(), "d. ".into()],
            }
        );
    }

    #[test]
    fn no_page_is_an_empty_hidden_lookup_table() {
        let lookup = Lookup::from_page(None, TableLayout::default());
        assert!(!lookup.visible);
        assert_eq!(
            lookup.table,
            LookupTable {
                page_size: 7,
                cursor_pos: 0,
                cursor_visible: true,
                round: false,
                orientation: 1,
                candidates: Vec::new(),
                labels: Vec::new(),
            }
        );
    }

    #[test]
    fn the_default_settings_give_seven_candidates_a_page_vertically() {
        assert_eq!(
            TableLayout::default(),
            TableLayout {
                page_size: 7,
                orientation: 1
            }
        );
        let mut ctx = Context::new().unwrap();
        assert_eq!(
            configure(&mut ctx, &Settings::default()),
            TableLayout::default()
        );
    }

    #[test]
    fn five_selection_keys_and_horizontal_give_five_a_page_horizontally() {
        let settings = Settings {
            selection_keys: "qwert".into(),
            candidate_layout: CandidateLayout::Horizontal,
            ..Settings::default()
        };
        let layout = TableLayout {
            page_size: 5,
            orientation: 0,
        };
        let mut ctx = Context::new().unwrap();
        assert_eq!(configure(&mut ctx, &settings), layout);
        type_text(&mut ctx, "kanji");
        let converted = process_key(&mut ctx, layout, None, 'j' as u32, 0, CONTROL);
        assert!(!converted.view.unwrap().lookup.visible);
        let reselect = process_key(&mut ctx, layout, None, 'j' as u32, 0, CONTROL);
        let table = reselect.view.unwrap().lookup.table;
        assert_eq!(table.page_size, 5);
        assert_eq!(table.orientation, 0);
        assert!(!table.candidates.is_empty() && table.candidates.len() <= 5);
        let expected: Vec<String> = "qwert"
            .chars()
            .take(table.candidates.len())
            .map(|key| format!("{key}. "))
            .collect();
        assert_eq!(table.labels, expected);
    }

    #[test]
    fn changed_trigger_keys_convert_and_ctrl_j_does_not() {
        let settings = Settings {
            trigger_keys: vec!["Control+k".into()],
            ..Settings::default()
        };
        let mut ctx = Context::new().unwrap();
        configure(&mut ctx, &settings);
        type_text(&mut ctx, "kanji");
        // Ctrl-J is no longer a trigger key: nothing becomes かんじ.
        let not_converted = press(&mut ctx, 'j' as u32, CONTROL);
        assert_ne!(preedit_of(&not_converted), shown("かんじ", 3));
        assert!(not_converted.commits.iter().all(|c| !c.contains("かんじ")));
        assert_ne!(ctx.preedit().0, "かんじ");

        let mut ctx = Context::new().unwrap();
        configure(&mut ctx, &settings);
        type_text(&mut ctx, "kanji");
        let converted = press(&mut ctx, 'k' as u32, CONTROL);
        assert!(converted.handled);
        assert_eq!(preedit_of(&converted), shown("かんじ", 3));
    }

    /// A context with SandS on
    fn sands() -> Context {
        let mut ctx = Context::new().unwrap();
        configure(
            &mut ctx,
            &Settings {
                sands: true,
                ..Settings::default()
            },
        );
        ctx
    }

    const SPACE: u32 = 0x20;
    const SPACE_KEYCODE: u32 = 57;

    fn key(ctx: &mut Context, keyval: u32, keycode: u32, state: u32) -> KeyOutcome {
        process_key(ctx, TableLayout::default(), None, keyval, keycode, state)
    }

    #[test]
    fn a_sands_space_tapped_alone_is_forwarded_on_its_release() {
        let mut ctx = sands();
        let pressed = key(&mut ctx, SPACE, SPACE_KEYCODE, 0);
        assert!(pressed.handled, "the Space press is eaten");
        assert!(!pressed.forward_space);
        assert!(pressed.commits.is_empty());

        let released = key(&mut ctx, SPACE, SPACE_KEYCODE, RELEASE);
        assert!(released.handled, "the release is answered TRUE");
        assert!(released.forward_space);
        assert!(released.commits.is_empty());
        assert_eq!(ctx.preedit().0, "");
    }

    #[test]
    fn a_letter_typed_with_a_sands_space_held_is_capital_and_nothing_is_forwarded() {
        let mut ctx = sands();
        assert!(key(&mut ctx, SPACE, SPACE_KEYCODE, 0).handled);
        let typed = key(&mut ctx, 'k' as u32, 45, 0);
        assert!(typed.handled);
        assert!(!typed.forward_space);
        assert_eq!(preedit_of(&typed), shown("K", 1));
        let letter_released = key(&mut ctx, 'k' as u32, 45, RELEASE);
        assert!(!letter_released.forward_space);
        let released = key(&mut ctx, SPACE, SPACE_KEYCODE, RELEASE);
        assert!(!released.forward_space, "no Space after a letter");
        assert_eq!(ctx.preedit().0, "K");
    }

    #[test]
    fn without_sands_a_space_passes_and_nothing_is_forwarded() {
        let mut ctx = configured();
        assert_eq!(key(&mut ctx, SPACE, SPACE_KEYCODE, 0), KeyOutcome::pass());
        assert_eq!(
            key(&mut ctx, SPACE, SPACE_KEYCODE, RELEASE),
            KeyOutcome::pass()
        );
    }

    #[test]
    fn a_forward_asked_on_a_press_still_passes_the_key() {
        let mut ctx = configured();
        type_text(&mut ctx, "kanji");
        let entered = press(&mut ctx, RETURN, 0);
        assert!(!entered.handled);
        assert!(!entered.forward_space);
    }

    #[test]
    fn the_forward_masks_are_ibus_ones() {
        assert_eq!(FORWARDED_SPACE_KEYSYM, 0x20);
        assert_eq!(IBUS_FORWARD_MASK, 0x0200_0000);
        assert_eq!(IBUS_RELEASE_MASK, 0x4000_0000);
    }

    #[test]
    fn the_prompt_comes_before_the_guide() {
        assert_eq!(
            AuxText::from_prompt_and_guide("削除 消す候補のキーを押す".into(), "漢字".into()),
            AuxText {
                text: "削除 消す候補のキーを押す".into(),
                visible: true
            }
        );
        assert_eq!(
            AuxText::from_prompt_and_guide(String::new(), "漢字".into()),
            AuxText {
                text: "漢字".into(),
                visible: true
            }
        );
        assert_eq!(
            AuxText::from_prompt_and_guide(String::new(), String::new()),
            AuxText {
                text: String::new(),
                visible: false
            }
        );
    }

    #[test]
    fn the_guide_is_shown_only_as_the_auxiliary_text() {
        let mut ctx = configured();
        let mut guides = Vec::new();
        for outcome in type_text(&mut ctx, "kanji") {
            let view = outcome.view.expect("a typed key sends the view");
            assert!(outcome.commits.is_empty());
            if view.aux.visible {
                assert!(!view.aux.text.is_empty());
                assert!(!view.preedit.text.contains(&view.aux.text));
                guides.push(view.aux.text);
            }
            assert!(!view.lookup.visible);
        }
        let entered = press(&mut ctx, RETURN, 0);
        let view = entered.view.unwrap();
        for guide in &guides {
            assert!(entered.commits.iter().all(|c| !c.contains(guide.as_str())));
        }
        assert_eq!(view, hidden_view());
    }

    #[test]
    fn the_hint_key_is_taken_by_a_configured_context() {
        let mut ctx = configured();
        type_text(&mut ctx, "Kanji");
        let hinted = press(&mut ctx, ';' as u32, 0);
        assert!(hinted.handled);
        assert!(hinted.commits.is_empty());
        assert_eq!(preedit_of(&hinted), shown("Kanji;", 6));
        // libsekka reads `;` as the hint key: it is not part of the reading
        // Ctrl-J converts, as it is for a context without the hint key.
        let converted = press(&mut ctx, 'j' as u32, CONTROL);
        assert_eq!(preedit_of(&converted), shown("かんじ", 3));

        let mut plain = Context::new().unwrap();
        type_text(&mut plain, "Kanji");
        press(&mut plain, ';' as u32, 0);
        let converted = press(&mut plain, 'j' as u32, CONTROL);
        assert_eq!(preedit_of(&converted), shown("かんじ；", 4));
    }

    #[test]
    fn the_shown_page_becomes_the_lookup_table_with_asdfjkl_labels() {
        let mut ctx = configured();
        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        let reselect = press(&mut ctx, 'j' as u32, CONTROL);
        let view = reselect.view.unwrap();
        assert!(view.lookup.visible);
        let table = &view.lookup.table;
        let count = ctx.page_candidate_count();
        let start = ctx.page_start();
        assert!(count > 0 && start >= 0);
        assert_eq!(table.candidates, ctx.candidates(start, count));
        let expected: Vec<String> = "asdfjkl"
            .chars()
            .take(table.candidates.len())
            .map(|key| format!("{key}. "))
            .collect();
        assert_eq!(table.labels, expected);
        assert_eq!(
            i64::from(table.cursor_pos),
            i64::from(ctx.candidate_index() - start)
        );
        assert_eq!(table.page_size, 7);
        assert!(table.cursor_visible);
        assert!(!table.round);
        assert_eq!(table.orientation, 1);
        assert_eq!(
            current_view(&mut ctx, TableLayout::default(), None, false),
            view
        );
    }

    #[test]
    fn focus_out_and_reset_send_an_empty_view() {
        let mut ctx = configured();
        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        assert_eq!(
            focus_out(&mut ctx, TableLayout::default(), None),
            hidden_view()
        );

        type_text(&mut ctx, "kanji");
        press(&mut ctx, 'j' as u32, CONTROL);
        let (commits, view) = reset(&mut ctx, TableLayout::default(), None);
        assert_eq!(commits, vec!["かんじ".to_owned()]);
        assert_eq!(view, hidden_view());
    }

    /// The guide step after the press of each letter of `text`, read the way
    /// `ProcessKeyEvent` reads it
    fn steps_typing(ctx: &mut Context, text: &str) -> Vec<GuideStep> {
        text.chars()
            .map(|c| {
                let outcome = press(ctx, c as u32, 0);
                let view = outcome.view.expect("a typed key sends the view");
                let step = guide_step(ctx, Some(&view.aux), false, false);
                assert_eq!(press(ctx, c as u32, RELEASE), KeyOutcome::pass());
                step
            })
            .collect()
    }

    /// A configured context with an empty user dictionary in a fresh
    /// directory (libsekka builds no guide without a dictionary); the
    /// directory is removed when the returned guard drops
    struct GuideCtx {
        ctx: Context,
        _dictionaries: crate::sekka_ffi::Dictionaries,
        dir: std::path::PathBuf,
    }

    impl Drop for GuideCtx {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.dir);
        }
    }

    fn guide_ctx(name: &str) -> GuideCtx {
        let dir =
            std::env::temp_dir().join(format!("ibus-sekka-test-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let (dictionaries, _, user) =
            crate::sekka_ffi::Dictionaries::open(None, Some(&dir.join("user.db")));
        assert_eq!(user, crate::sekka_ffi::DictOpen::Opened);
        let mut ctx = configured();
        ctx.set_dictionaries(&dictionaries);
        GuideCtx {
            ctx,
            _dictionaries: dictionaries,
            dir,
        }
    }

    #[test]
    fn a_waiting_consonant_arms_a_timer_with_libsekkas_wait_and_settled_guide() {
        let mut g = guide_ctx("arm");
        let ctx = &mut g.ctx;
        let steps = steps_typing(ctx, "nihongoh");
        // A vowel or a trailing `n` leaves nothing to wait for.
        for i in [0, 1, 3, 4, 6] {
            assert_eq!(steps[i], GuideStep::Keep, "{steps:?}");
        }
        // `h` keeps the guide of `nihongo` until libsekka's wait is over, then
        // shows what Ctrl-J would give then.
        assert_eq!(ctx.live_guide(), "にほんご");
        match steps.last().unwrap() {
            GuideStep::Settle { after_ms, text } => {
                assert!(*after_ms > 0 && *after_ms <= 1000, "wait {after_ms}");
                assert_eq!(*text, ctx.settled_guide());
                assert_ne!(*text, ctx.live_guide());
            }
            other => panic!("no timer after a waiting consonant: {other:?}"),
        }
    }

    #[test]
    fn no_timer_when_the_settled_guide_is_the_one_shown() {
        let mut g = guide_ctx("same");
        let ctx = &mut g.ctx;
        // `t`, then `th`: nothing is shown, and nothing would be once settled
        // (no dictionary has `th` here).
        let steps = steps_typing(ctx, "th");
        assert!(ctx.live_guide_change_ms() > 0);
        assert_eq!(steps, vec![GuideStep::Keep, GuideStep::Keep]);
    }

    #[test]
    fn nothing_waits_after_converting_resetting_or_losing_the_focus() {
        let mut g = guide_ctx("stop");
        let ctx = &mut g.ctx;
        type_text(ctx, "nihongoh");
        let converted = press(ctx, 'j' as u32, CONTROL);
        let view = converted.view.unwrap();
        assert_eq!(
            guide_step(ctx, Some(&view.aux), true, false),
            GuideStep::Keep
        );

        type_text(ctx, "nihongoh");
        let (_, view) = reset(ctx, TableLayout::default(), None);
        assert_eq!(
            guide_step(ctx, Some(&view.aux), true, false),
            GuideStep::Keep
        );

        type_text(ctx, "nihongoh");
        let view = focus_out(ctx, TableLayout::default(), None);
        assert_eq!(
            guide_step(ctx, Some(&view.aux), true, false),
            GuideStep::Keep
        );
    }

    #[test]
    fn a_settled_guide_is_shown_now_when_the_method_did_not_show_it() {
        let mut g = guide_ctx("now");
        let ctx = &mut g.ctx;
        type_text(ctx, "nihongo");
        let now = current_aux(ctx, None, false, false);
        assert_eq!(now.text, "にほんご");
        assert_eq!(guide_step(ctx, Some(&now), true, false), GuideStep::Keep);
        assert_eq!(guide_step(ctx, None, false, false), GuideStep::Keep);
        // A key held past the wait: its release sends no view but drops the
        // pending timer, so the guide is shown at once.
        assert_eq!(
            guide_step(ctx, None, true, false),
            GuideStep::ShowNow(now.clone())
        );
        let stale = AuxText::from_prompt_and_guide(String::new(), String::new());
        assert_eq!(
            guide_step(ctx, Some(&stale), false, false),
            GuideStep::ShowNow(now)
        );
    }

    #[test]
    fn the_auxiliary_text_takes_the_first_of_registration_prompt_notice_and_guide() {
        let all = |registration: &str, prompt: &str, notice: Option<&str>, guide: &str| {
            AuxText::compose(
                registration.into(),
                prompt.into(),
                notice.map(str::to_owned),
                guide.into(),
            )
            .text
        };
        let notice = Some("Sekka: 設定に誤りがあります");
        assert_eq!(all("かんじ 登録 ", "削除", notice, "漢字"), "かんじ 登録 ");
        assert_eq!(all("", "削除", notice, "漢字"), "削除");
        assert_eq!(all("", "", notice, "漢字"), "Sekka: 設定に誤りがあります");
        assert_eq!(all("", "", None, "漢字"), "漢字");
        assert!(!AuxText::compose(String::new(), String::new(), None, String::new()).visible);
    }

    #[test]
    fn a_shown_notice_holds_the_guide_timer() {
        let mut g = guide_ctx("held");
        let ctx = &mut g.ctx;
        type_text(ctx, "nihongoh");
        assert!(ctx.live_guide_change_ms() > 0);
        let notice = AuxText::compose(
            String::new(),
            String::new(),
            Some("Sekka: マスター辞書が見つかりません".into()),
            String::new(),
        );
        assert_eq!(guide_step(ctx, Some(&notice), false, true), GuideStep::Keep);
        assert_eq!(guide_step(ctx, None, true, true), GuideStep::Keep);
    }

    #[test]
    fn notices_never_change_whether_a_key_is_handled() {
        let notices = Notices::new(SharedRuntime::current().unwrap());
        notices.update(
            crate::notify::NoticeKind::MasterDictionary,
            crate::notify::Notice::master_dictionary(crate::sekka_ffi::DictOpen::NoPath, None),
        );
        let mut ctx = configured();
        let layout = TableLayout::default();
        let typed = process_key(&mut ctx, layout, Some(&notices), 'a' as u32, 0, 0);
        assert!(typed.handled);
        let view = typed.view.unwrap();
        assert_eq!(view.preedit, shown("a", 1).unwrap());
        assert_eq!(view.aux.text, "Sekka: マスター辞書が見つかりません");
        // A key that passes sends nothing, so it shows nothing either.
        let mut empty = configured();
        assert_eq!(
            process_key(&mut empty, layout, Some(&notices), RETURN, 0, 0),
            KeyOutcome::pass()
        );
        // Committed: the preedit is empty and the line ends for good.
        let entered = process_key(&mut ctx, layout, Some(&notices), RETURN, 0, 0);
        assert!(!entered.handled);
        assert!(!entered.view.unwrap().aux.visible);
        let again = process_key(&mut ctx, layout, Some(&notices), 'a' as u32, 0, 0);
        assert!(again.handled);
        assert!(!again.view.unwrap().aux.text.starts_with("Sekka: "));
    }

    #[test]
    fn a_registered_word_is_underlined_only_from_the_segment_to_the_cursor() {
        // 石Bi: "Bi" (bytes 3 to 5, characters 1 to 3) is being typed.
        assert_eq!(
            Preedit::registering("石Bi".into(), 5, 3),
            Preedit {
                text: "石Bi".into(),
                cursor: 3,
                visible: true,
                underline: Some((1, 3)),
            }
        );
        // Ka石火 with the cursor after Ka: only Ka.
        let preedit = Preedit::registering("Ka石火".into(), 2, 0);
        assert_eq!((preedit.cursor, preedit.underline), (2, Some((0, 2))));
    }

    #[test]
    fn a_registered_word_has_no_underline_without_a_segment() {
        // Nothing is being typed: the start is the cursor.
        let preedit = Preedit::registering("石火".into(), 6, 6);
        assert_eq!((preedit.cursor, preedit.underline), (2, None));
        // -1, or a start after the cursor.
        assert_eq!(Preedit::registering("石火".into(), 3, -1).underline, None);
        assert_eq!(Preedit::registering("石火".into(), 3, 6).underline, None);
        assert_eq!(Preedit::registering("石火".into(), 0, 0).cursor, 0);
        // An empty word is hidden.
        assert_eq!(Preedit::registering(String::new(), 0, 0), Preedit::empty());
    }

    const ESCAPE: u32 = 0xff1b;

    #[test]
    fn registering_shows_the_word_and_the_reading_with_the_prompt() {
        let mut g = guide_ctx("register");
        let ctx = &mut g.ctx;
        type_text(ctx, "Sekka");
        press(ctx, 'j' as u32, CONTROL);
        let started = press(ctx, 'r' as u32, CONTROL);
        assert!(started.handled);
        assert!(started.commits.is_empty());
        let view = started.view.unwrap();
        assert_eq!(view.preedit, Preedit::empty());
        assert_eq!(
            view.aux,
            AuxText {
                text: "せっか 登録 ".into(),
                visible: true
            }
        );
        assert_eq!(
            guide_step(ctx, Some(&view.aux), true, false),
            GuideStep::Keep
        );

        // The romaji being typed is the segment.
        let typed = type_text(ctx, "Seki").pop().unwrap().view.unwrap();
        assert_eq!(typed.preedit.text, "Seki");
        assert_eq!(typed.preedit.cursor, 4);
        assert_eq!(typed.preedit.underline, Some((0, 4)));
        assert_eq!(typed.aux.text, "せっか 登録 ");
        let converted = press(ctx, 'j' as u32, CONTROL).view.unwrap();
        assert_eq!(converted.preedit.text, "せき");
        assert_eq!(converted.preedit.underline, Some((0, 2)));

        // Nested: the inner reading comes from libsekka's prompt.
        let nested = press(ctx, 'r' as u32, CONTROL).view.unwrap();
        assert_eq!(nested.aux.text, "せっか せき 登録 ");
        assert_eq!(nested.preedit, Preedit::empty());
        assert_eq!(
            guide_step(ctx, Some(&nested.aux), false, false),
            GuideStep::Keep
        );

        // Esc ends the inner step only.
        let back = press(ctx, ESCAPE, 0).view.unwrap();
        assert_eq!(back.aux.text, "せっか 登録 ");
        assert_eq!(back.preedit.text, "せき");

        // Esc again ends the registration: the conversion before Ctrl-R.
        let ended = press(ctx, ESCAPE, 0);
        assert!(ended.commits.is_empty());
        let ended = ended.view.unwrap();
        assert!(!ended.aux.text.contains("登録"));
        assert_eq!(ended.preedit, shown("せっか", 3).unwrap());
    }

    #[test]
    fn a_new_generation_drops_the_pending_timer() {
        let runtime = SharedRuntime::current().unwrap();
        let path = OwnedObjectPath::try_from("/org/freedesktop/IBus/Engine/1").unwrap();
        let mut clock = GuideClock::new(runtime.clone(), path);
        assert!(!clock.advance());
        clock.timer = Some(runtime.spawn("timer", async {}));
        let before = clock.generation;
        assert!(clock.advance());
        assert_eq!(clock.generation, before + 1);
        assert!(clock.timer.is_none());
        assert!(!clock.advance());
    }

    #[test]
    fn a_panicking_timer_ends_instead_of_unwinding() {
        let runtime = SharedRuntime::current().unwrap();
        let timer = CatchPanic(Box::pin(async { panic!("timer") }));
        let task = runtime.spawn("timer", timer);
        // An error would mean the panic reached the runtime.
        assert!(runtime.block_on(task).is_ok());
    }
}
