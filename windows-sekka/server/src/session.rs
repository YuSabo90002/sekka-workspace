// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! One connection's libsekka input context and how it answers requests
//!
//! Everything here runs on the owner thread. The only libsekka calls are the
//! C ABI (`sekka::capi::sekka_*`); the server makes no conversion decision of
//! its own.

use sekka::capi::{self, SekkaContextFfi, SekkaDictionaryFfi};
use sekka_protocol::{KeyInput, Output, Request, Response, Verdict, PROTOCOL_VERSION};
use std::ffi::{c_char, c_int, CStr};

/// A libsekka input context, freed on drop
pub(crate) struct Session {
    ctx: *mut SekkaContextFfi,
}

impl Session {
    /// A new context on `dicts` (higher priority first; null entries are
    /// skipped by libsekka)
    ///
    /// `None` when libsekka cannot create a context.
    pub(crate) fn new(dicts: &[*mut SekkaDictionaryFfi]) -> Option<Session> {
        let ctx = capi::sekka_context_new();
        if ctx.is_null() {
            return None;
        }
        let mut dicts = dicts.to_vec();
        // SAFETY: `ctx` is a fresh context; `dicts` holds `len` entries, each
        // null or a live dictionary handle owned by the owner thread, which
        // outlives every context.
        unsafe {
            capi::sekka_context_set_dictionaries(ctx, dicts.as_mut_ptr(), dicts.len() as c_int)
        };
        Some(Session { ctx })
    }

    /// The response to `request`
    ///
    /// `notice` is the line `Hello` carries when something is wrong with the
    /// dictionaries.
    pub(crate) fn respond(&mut self, request: &Request, notice: Option<&str>) -> Response {
        match request {
            Request::Hello { version } if *version == PROTOCOL_VERSION => Response::Hello {
                version: PROTOCOL_VERSION,
                notice: notice.map(str::to_string),
            },
            Request::Hello { version } => Response::Error(format!(
                "protocol version {version} is not supported (the server speaks {PROTOCOL_VERSION})"
            )),
            Request::TestKey(key) => Response::Verdict(self.test_key(key)),
            Request::ProcessKey(key) => Response::Output(self.process_key(key)),
            Request::Reset => Response::Output(self.reset()),
        }
    }

    /// What `process_key` would do with `key`, changing nothing
    fn test_key(&self, key: &KeyInput) -> Verdict {
        let Some((keysym, modifiers)) = map_key(key) else {
            return Verdict::Pass;
        };
        // SAFETY: `self.ctx` is a live context owned by this session.
        let verdict = unsafe {
            capi::sekka_context_query_key(self.ctx, keysym, modifiers, c_int::from(key.is_release))
        };
        match verdict {
            capi::SEKKA_KEY_EAT => Verdict::Eat,
            capi::SEKKA_KEY_COMMIT_AND_FORWARD => Verdict::CommitThenForward,
            _ => Verdict::Pass,
        }
    }

    /// Handles `key` and reports what came of it
    fn process_key(&mut self, key: &KeyInput) -> Output {
        let Some((keysym, modifiers)) = map_key(key) else {
            return Output {
                eaten: false,
                ..self.output()
            };
        };
        // SAFETY: `self.ctx` is a live context owned by this session.
        let eaten = unsafe {
            capi::sekka_context_handle_key(self.ctx, keysym, modifiers, c_int::from(key.is_release))
        };
        let mut output = self.output();
        output.eaten = eaten == 1;
        output
    }

    /// Commits what is pending and empties the preedit, as fcitx5-sekka does
    /// when a composition ends
    fn reset(&mut self) -> Output {
        // SAFETY: `self.ctx` is a live context owned by this session.
        unsafe { capi::sekka_context_finalize_for_reset(self.ctx) };
        let commit = self.take_commit();
        // SAFETY: as above.
        unsafe { capi::sekka_context_reset(self.ctx) };
        Output {
            eaten: false,
            forward: false,
            commit,
            ..self.output()
        }
    }

    /// The committed text, the forward request and the preedit now, taking
    /// the committed text and the forward request out of the context
    fn output(&mut self) -> Output {
        let commit = self.take_commit();
        // SAFETY: `self.ctx` is a live context owned by this session.
        let forward = unsafe { capi::sekka_context_take_forward_key(self.ctx) } == 1;
        // SAFETY: as above; the returned string is freed by `take_string`.
        let preedit = take_string(unsafe { capi::sekka_context_get_preedit(self.ctx) });
        // SAFETY: as above.
        let cursor = unsafe { capi::sekka_context_get_preedit_cursor_pos(self.ctx) };
        Output {
            eaten: false,
            forward,
            commit,
            preedit,
            cursor: u32::try_from(cursor).unwrap_or(0),
        }
    }

    /// Every committed string in the output queue, joined in order
    fn take_commit(&mut self) -> String {
        let mut commit = String::new();
        loop {
            // SAFETY: `self.ctx` is a live context owned by this session.
            let next = unsafe { capi::sekka_context_poll_output(self.ctx) };
            if next.is_null() {
                return commit;
            }
            commit.push_str(&take_string(next));
        }
    }
}

impl Drop for Session {
    fn drop(&mut self) {
        // SAFETY: `self.ctx` came from `sekka_context_new` and is freed only here.
        unsafe { capi::sekka_context_free(self.ctx) };
    }
}

/// The libsekka keysym and modifiers of a Windows key, `None` for a key that
/// has none
fn map_key(key: &KeyInput) -> Option<(u32, u32)> {
    let mut keysym = 0u32;
    let mut modifiers = 0u32;
    // SAFETY: both output pointers point to live locals.
    let mapped = unsafe {
        capi::sekka_keysym_from_windows_key(
            key.vk,
            key.scan_code,
            c_int::from(key.extended),
            key.ch,
            key.ch_plain,
            key.modifiers,
            &mut keysym,
            &mut modifiers,
        )
    };
    (mapped == 1).then_some((keysym, modifiers))
}

/// Copies a string libsekka returned and frees it; empty for NULL
fn take_string(ptr: *mut c_char) -> String {
    if ptr.is_null() {
        return String::new();
    }
    // SAFETY: a non-null string from libsekka is NUL-terminated and stays
    // valid until it is freed with `sekka_free_string` right after the copy.
    let text = unsafe { CStr::from_ptr(ptr) }
        .to_string_lossy()
        .into_owned();
    // SAFETY: `ptr` came from libsekka and is freed exactly once.
    unsafe { capi::sekka_free_string(ptr) };
    text
}
