// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Safe wrappers around the libsekka C ABI (`sekka::capi::sekka_*`)
//!
//! This module is the only place in ibus-sekka with `unsafe`: the calls into
//! the C ABI and the `Send`/`Sync` wrappers that let the handles live inside
//! the zbus interfaces. Every decision about keys, conversion and commits is
//! libsekka's; these wrappers only pass values in and copy results out.

use sekka::capi::{self, SekkaContextFfi, SekkaDictionaryFfi};
use std::ffi::{c_char, c_int, CStr, CString};
use std::path::Path;
use std::ptr;

/// A key event read by libsekka from an IBus key event
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SekkaKey {
    /// The keysym `sekka_context_handle_key` takes
    pub keysym: u32,
    /// Shift `0x1`, Ctrl `0x4`, Alt `0x8`, Super `0x40`
    pub modifiers: u32,
    /// Whether the event is a key release
    pub is_release: bool,
}

/// Reads an IBus key event (`keyval`, `keycode`, `state`) as libsekka's key
/// with `sekka_keysym_from_ibus_key`; `None` when libsekka gives no key
pub fn key_from_ibus(keyval: u32, keycode: u32, state: u32) -> Option<SekkaKey> {
    let mut keysym: u32 = 0;
    let mut modifiers: u32 = 0;
    let mut is_release: c_int = 0;
    // SAFETY: the three output pointers point to live, writable locals of the
    // types the C ABI declares (`u32`, `u32`, `int`), and the call keeps no
    // pointer after it returns.
    let written = unsafe {
        capi::sekka_keysym_from_ibus_key(
            keyval,
            keycode,
            state,
            &mut keysym,
            &mut modifiers,
            &mut is_release,
        )
    };
    (written == 1).then_some(SekkaKey {
        keysym,
        modifiers,
        is_release: is_release != 0,
    })
}

/// Reads a key written the way fcitx5 writes it (`Control+j`, `semicolon`)
/// with `sekka_key_from_string`: its keysym and modifiers; `(0, 0)` for the
/// empty string (no key); `None` when libsekka cannot read it (also for a
/// string holding a NUL)
pub fn key_from_string(text: &str) -> Option<(u32, u32)> {
    let text = CString::new(text).ok()?;
    let mut keysym: u32 = 0;
    let mut modifiers: u32 = 0;
    // SAFETY: `text` is a live NUL-terminated string and both output pointers
    // point to live, writable `u32` locals; none is kept after the call.
    let read = unsafe { capi::sekka_key_from_string(text.as_ptr(), &mut keysym, &mut modifiers) };
    (read == 1).then_some((keysym, modifiers))
}

/// Takes ownership of a string libsekka returned, copies it and frees it
///
/// # Safety
/// `raw` must be NULL or an unfreed string returned by libsekka, not used again
/// after this call.
unsafe fn take_string(raw: *mut c_char) -> Option<String> {
    if raw.is_null() {
        return None;
    }
    // SAFETY: the caller guarantees `raw` is a live NUL-terminated string from
    // libsekka; it is copied before being freed.
    let text = unsafe { CStr::from_ptr(raw) }
        .to_string_lossy()
        .into_owned();
    // SAFETY: `raw` came from libsekka, is freed exactly once here and is not
    // used afterwards.
    unsafe { capi::sekka_free_string(raw) };
    Some(text)
}

/// One libsekka input context (`SekkaContextFfi`), freed on drop
///
/// One engine object owns one context and uses it from one place at a time
/// (it sits inside a `Mutex`).
pub struct Context(*mut SekkaContextFfi);

// SAFETY: the context is a Box owned by this wrapper alone. Its contents (the
// conversion state and `Arc`s of dictionaries that are safe to use from any
// thread) are not tied to the thread that made them, and the wrapper is only
// reached through a `Mutex`, so it is used by one thread at a time.
unsafe impl Send for Context {}

impl Context {
    /// Creates a context with libsekka's defaults (the trigger key is Ctrl+j,
    /// the same as fcitx5-sekka's default) and no dictionaries; `None` when
    /// libsekka fails to create one
    pub fn new() -> Option<Context> {
        let raw = capi::sekka_context_new();
        (!raw.is_null()).then_some(Context(raw))
    }

    /// Hands a key to libsekka (`sekka_context_handle_key`); whether libsekka
    /// consumed it
    pub fn handle_key(&mut self, key: SekkaKey) -> bool {
        // SAFETY: `self.0` is a live context from `sekka_context_new`, used by
        // this thread alone while `&mut self` is held.
        let consumed = unsafe {
            capi::sekka_context_handle_key(
                self.0,
                key.keysym,
                key.modifiers,
                c_int::from(key.is_release),
            )
        };
        consumed != 0
    }

    /// Takes whether the previous key should also reach the application
    /// (`sekka_context_take_forward_key`)
    pub fn take_forward_key(&mut self) -> bool {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_take_forward_key(self.0) != 0 }
    }

    /// Takes every committed string libsekka has queued, in order
    /// (`sekka_context_poll_output` until it is empty)
    pub fn take_commits(&mut self) -> Vec<String> {
        let mut commits = Vec::new();
        loop {
            // SAFETY: `self.0` is a live context, used by this thread alone.
            let raw = unsafe { capi::sekka_context_poll_output(self.0) };
            // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
            match unsafe { take_string(raw) } {
                Some(text) => commits.push(text),
                None => break,
            }
        }
        commits
    }

    /// The preedit and its cursor as a UTF-8 byte offset
    /// (`sekka_context_get_preedit`, `sekka_context_get_preedit_cursor_pos`)
    pub fn preedit(&mut self) -> (String, i64) {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_preedit(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        let text = unsafe { take_string(raw) }.unwrap_or_default();
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let cursor = unsafe { capi::sekka_context_get_preedit_cursor_pos(self.0) };
        (text, i64::from(cursor))
    }

    /// Discards the state without committing anything (`sekka_context_reset`)
    pub fn reset(&mut self) {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_reset(self.0) };
    }

    /// Queues what an explicit reset commits
    /// (`sekka_context_finalize_for_reset`)
    pub fn finalize_for_reset(&mut self) {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_finalize_for_reset(self.0) };
    }

    /// Gives the context the open dictionaries, the user dictionary first
    /// (`sekka_context_set_dictionaries`, the order fcitx5-sekka uses)
    pub fn set_dictionaries(&mut self, dictionaries: &Dictionaries) {
        let mut handles: Vec<*mut SekkaDictionaryFfi> = [dictionaries.user, dictionaries.master]
            .into_iter()
            .filter(|handle| !handle.is_null())
            .collect();
        let count = handles.len() as c_int;
        // SAFETY: `self.0` is a live context used by this thread alone, and
        // `handles` holds `count` live dictionary handles that outlive the
        // call (libsekka takes its own references to them).
        unsafe { capi::sekka_context_set_dictionaries(self.0, handles.as_mut_ptr(), count) };
    }

    /// Sets the hint key from a keysym and its modifiers
    /// (`sekka_context_set_hint_key_with_modifiers`); whether libsekka took it
    pub fn set_hint_key(&mut self, keysym: u32, modifiers: u32) -> bool {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_set_hint_key_with_modifiers(self.0, keysym, modifiers) != 0 }
    }

    /// Sets the conversion trigger keys, as (keysym, modifiers) pairs
    /// (`sekka_context_set_trigger_keys`); whether libsekka took them (it
    /// takes at most 16, and keeps the previous keys when it refuses)
    pub fn set_trigger_keys(&mut self, keys: &[(u32, u32)]) -> bool {
        let flat: Vec<u32> = keys
            .iter()
            .flat_map(|&(keysym, modifiers)| [keysym, modifiers])
            .collect();
        // SAFETY: `self.0` is a live context used by this thread alone, and
        // `flat` holds `2 * keys.len()` readable values that outlive the call
        // (libsekka copies them).
        unsafe { capi::sekka_context_set_trigger_keys(self.0, flat.as_ptr(), keys.len()) == 1 }
    }

    /// Turns SandS on or off (`sekka_context_set_sands`); whether libsekka
    /// applied it
    pub fn set_sands(&mut self, enabled: bool) -> bool {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_set_sands(self.0, c_int::from(enabled)) == 1 }
    }

    /// Sets the sticky shift key from a keysym and its modifiers, `(0, 0)` for
    /// none (`sekka_context_set_sticky_key`); whether libsekka took it (when
    /// it does not, sticky shift is off)
    pub fn set_sticky_key(&mut self, keysym: u32, modifiers: u32) -> bool {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_set_sticky_key(self.0, keysym, modifiers) == 1 }
    }

    /// Sets the selection keys (`sekka_context_set_selection_keys_v2`);
    /// whether libsekka took them (false also for a string holding a NUL)
    pub fn set_selection_keys(&mut self, keys: &str) -> bool {
        let Ok(keys) = CString::new(keys) else {
            return false;
        };
        // SAFETY: `self.0` is a live context used by this thread alone, and
        // `keys` is a live NUL-terminated string not kept after the call.
        unsafe { capi::sekka_context_set_selection_keys_v2(self.0, keys.as_ptr()) == 1 }
    }

    /// The number of candidates (`sekka_context_get_candidate_count`); 0 when
    /// the candidate window is closed
    pub fn candidate_count(&mut self) -> i32 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_get_candidate_count(self.0) }
    }

    /// The index of the selected candidate
    /// (`sekka_context_get_candidate_index`); -1 when nothing is selected
    pub fn candidate_index(&mut self) -> i32 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_get_candidate_index(self.0) }
    }

    /// The index of the first candidate of the shown page
    /// (`sekka_context_get_page_start`); -1 when the candidate window is closed
    pub fn page_start(&mut self) -> i32 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_get_page_start(self.0) }
    }

    /// The number of candidates on the shown page
    /// (`sekka_context_get_page_candidate_count`); 0 when the window is closed
    pub fn page_candidate_count(&mut self) -> i32 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_get_page_candidate_count(self.0) }
    }

    /// Up to `max_count` candidates from `offset`, in libsekka's order
    /// (`sekka_context_get_candidates`, freed with `sekka_free_candidate_list`)
    ///
    /// A candidate libsekka cannot pass as a C string (it holds a NUL) comes
    /// back empty, so the positions still match libsekka's.
    pub fn candidates(&mut self, offset: i32, max_count: i32) -> Vec<String> {
        let Ok(len) = usize::try_from(max_count) else {
            return Vec::new();
        };
        if len == 0 {
            return Vec::new();
        }
        let mut slots: Vec<*mut c_char> = vec![ptr::null_mut(); len];
        // SAFETY: `self.0` is a live context used by this thread alone, and
        // `slots` has `max_count` writable entries.
        let written = unsafe {
            capi::sekka_context_get_candidates(self.0, slots.as_mut_ptr(), max_count, offset)
        };
        let count = usize::try_from(written).unwrap_or(0).min(len);
        let candidates = slots[..count]
            .iter()
            .map(|&slot| {
                if slot.is_null() {
                    String::new()
                } else {
                    // SAFETY: a non-NULL slot is a live NUL-terminated string
                    // libsekka just wrote; it is copied before the list is freed.
                    unsafe { CStr::from_ptr(slot) }
                        .to_string_lossy()
                        .into_owned()
                }
            })
            .collect();
        // SAFETY: `slots` holds the `written` entries libsekka just wrote (the
        // count it returned is passed back as it is), freed once here and not
        // used again.
        unsafe { capi::sekka_free_candidate_list(slots.as_mut_ptr(), written) };
        candidates
    }

    /// The label of `position` on the shown page
    /// (`sekka_context_get_page_label`, such as `"a. "`); empty when there is
    /// none
    pub fn page_label(&mut self, position: i32) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_page_label(self.0, position) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// The always-on real-time guide now (`sekka_context_get_live_guide_text`);
    /// empty when nothing is shown
    pub fn live_guide(&mut self) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_live_guide_text(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// What the real-time guide shows once the typing stops
    /// (`sekka_context_get_settled_guide_text`); empty when nothing is shown then
    // Read by the guide timer, which the engine does not have yet.
    #[allow(dead_code)]
    pub fn settled_guide(&mut self) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_settled_guide_text(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// The milliseconds until the real-time guide may change without a key
    /// (`sekka_context_live_guide_change_ms`); 0 when it will not
    // Read by the guide timer, which the engine does not have yet.
    #[allow(dead_code)]
    pub fn live_guide_change_ms(&mut self) -> u32 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let ms = unsafe { capi::sekka_context_live_guide_change_ms(self.0) };
        u32::try_from(ms).unwrap_or(0)
    }

    /// The line about deleting a dictionary entry with Ctrl-X
    /// (`sekka_context_get_purge_prompt`); empty when there is none
    pub fn purge_prompt(&mut self) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_purge_prompt(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// Whether a word is being registered (`sekka_context_is_registering`)
    pub fn is_registering(&mut self) -> bool {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        unsafe { capi::sekka_context_is_registering(self.0) != 0 }
    }

    /// The reading of the outermost registration step
    /// (`sekka_context_get_registration_reading`, okurigana joined by `*`);
    /// empty when not registering
    pub fn registration_reading(&mut self) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_registration_reading(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// The registration prompt (`sekka_context_get_registration_prompt`): the
    /// readings of the nested steps, then "登録 "; empty when not registering
    pub fn registration_prompt(&mut self) -> String {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        let raw = unsafe { capi::sekka_context_get_registration_prompt(self.0) };
        // SAFETY: `raw` is NULL or a fresh string from libsekka, used only here.
        unsafe { take_string(raw) }.unwrap_or_default()
    }

    /// Where the part being typed or converted starts in the word being
    /// registered, as a UTF-8 byte offset into the preedit
    /// (`sekka_context_get_registration_segment_start`); -1 when not
    /// registering
    pub fn registration_segment_start(&mut self) -> i64 {
        // SAFETY: `self.0` is a live context, used by this thread alone.
        i64::from(unsafe { capi::sekka_context_get_registration_segment_start(self.0) })
    }
}

impl Drop for Context {
    fn drop(&mut self) {
        // SAFETY: `self.0` came from `sekka_context_new` and is freed exactly
        // once, here.
        unsafe { capi::sekka_context_free(self.0) };
    }
}

/// How opening a dictionary went
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DictOpen {
    /// It was opened
    Opened,
    /// No path was given for it
    NoPath,
    /// It could not be opened; for the master dictionary, libsekka's error code
    Failed(i32),
}

/// The process's dictionaries: the read-only master dictionary and the
/// read-write user dictionary, either of which may be missing
///
/// They are opened once per process (the user dictionary's database can be
/// locked only once) and shared by every context. `close` saves the user
/// dictionary and frees both; dropping does the same.
pub struct Dictionaries {
    master: *mut SekkaDictionaryFfi,
    user: *mut SekkaDictionaryFfi,
}

// SAFETY: each handle is libsekka's Box of an `Arc` of an `ImmutableFileDict`
// (a file and its read-only mmap) or a `UserDict` (a sled database, `RwLock`s
// and atomics); both are safe to use from any thread and the `Arc` count is
// atomic. The process keeps them in a `Mutex`, so one thread at a time hands
// them to contexts or frees them in `close`.
unsafe impl Send for Dictionaries {}

impl Dictionaries {
    /// No dictionaries
    pub fn none() -> Dictionaries {
        Dictionaries {
            master: ptr::null_mut(),
            user: ptr::null_mut(),
        }
    }

    /// Opens the master dictionary at `master` and the user dictionary at
    /// `user`; a dictionary that cannot be opened is left out
    pub fn open(master: Option<&Path>, user: Option<&Path>) -> (Dictionaries, DictOpen, DictOpen) {
        let mut dictionaries = Dictionaries::none();
        let master_result = match master.and_then(path_to_cstring) {
            None if master.is_none() => DictOpen::NoPath,
            None => DictOpen::Failed(capi::SEKKA_DICT_ERROR_INVALID_ARG),
            Some(path) => {
                let mut error: c_int = capi::SEKKA_DICT_OK;
                // SAFETY: `path` is a live NUL-terminated string, the encoding
                // is a static NUL-terminated string, and `error` is a live,
                // writable `int`; none is kept after the call.
                dictionaries.master = unsafe {
                    capi::sekka_file_dict_new_with_error(
                        path.as_ptr(),
                        c"UTF-8".as_ptr(),
                        &mut error,
                    )
                };
                if dictionaries.master.is_null() {
                    DictOpen::Failed(error)
                } else {
                    DictOpen::Opened
                }
            }
        };
        let user_result = match user.and_then(path_to_cstring) {
            None if user.is_none() => DictOpen::NoPath,
            None => DictOpen::Failed(capi::SEKKA_DICT_ERROR_INVALID_ARG),
            Some(path) => {
                // SAFETY: `path` and the encoding are live NUL-terminated
                // strings, not kept after the call.
                dictionaries.user =
                    unsafe { capi::sekka_user_dict_new(path.as_ptr(), c"UTF-8".as_ptr()) };
                if dictionaries.user.is_null() {
                    DictOpen::Failed(capi::SEKKA_DICT_ERROR_OTHER)
                } else {
                    DictOpen::Opened
                }
            }
        };
        (dictionaries, master_result, user_result)
    }

    /// Saves the user dictionary and frees both handles (the order
    /// fcitx5-sekka shuts down in); whether the save succeeded (true when there
    /// is no user dictionary)
    ///
    /// Contexts keep their own references, so they stay usable; a second call
    /// does nothing.
    pub fn close(&mut self) -> bool {
        let mut saved = true;
        if !self.user.is_null() {
            // SAFETY: `self.user` is a live handle from `sekka_user_dict_new`,
            // and `&mut self` means nothing else uses it now.
            saved = unsafe { capi::sekka_dictionary_save(self.user) } == 0;
            // SAFETY: the handle is freed exactly once and nulled right after.
            unsafe { capi::sekka_free_dictionary(self.user) };
            self.user = ptr::null_mut();
        }
        if !self.master.is_null() {
            // SAFETY: `self.master` is a live handle from
            // `sekka_file_dict_new_with_error`, freed exactly once and nulled.
            unsafe { capi::sekka_free_dictionary(self.master) };
            self.master = ptr::null_mut();
        }
        saved
    }
}

impl Drop for Dictionaries {
    fn drop(&mut self) {
        self.close();
    }
}

/// A path as a C string; `None` when it is not UTF-8 or holds a NUL
fn path_to_cstring(path: &Path) -> Option<CString> {
    CString::new(path.to_str()?).ok()
}
