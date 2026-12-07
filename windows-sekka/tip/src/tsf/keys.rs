// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Collecting one key event as the server needs it
//!
//! Only collection happens here: the virtual key, the scan code, the
//! modifiers and the characters `ToUnicodeEx` gives. Which keysym the key is
//! decides the server (libsekka's `sekka_keysym_from_windows_key`).

use sekka_protocol::KeyInput;
use windows::Win32::Foundation::{LPARAM, WPARAM};
use windows::Win32::UI::Input::KeyboardAndMouse::{
    GetKeyboardLayout, GetKeyboardState, ToUnicodeEx, VIRTUAL_KEY, VK_CONTROL, VK_LCONTROL,
    VK_LMENU, VK_LWIN, VK_MENU, VK_PACKET, VK_RCONTROL, VK_RMENU, VK_RWIN, VK_SHIFT,
};

const SHIFT: u32 = 0x1;
const CTRL: u32 = 0x4;
const ALT: u32 = 0x8;
const SUPER: u32 = 0x40;

/// `ToUnicodeEx`'s flag that keeps the keyboard state (dead keys) unchanged
const DO_NOT_CHANGE_KEYBOARD_STATE: u32 = 1 << 2;

/// The key event of a TSF key sink callback
pub(crate) fn collect(wparam: WPARAM, lparam: LPARAM, is_release: bool) -> KeyInput {
    let vk = (wparam.0 & 0xFFFF) as u32;
    let lparam = lparam.0 as usize;
    let scan_code = ((lparam >> 16) & 0xFF) as u32;
    let extended = (lparam >> 24) & 1 == 1;

    let mut state = [0u8; 256];
    // SAFETY: `state` is the 256-byte buffer GetKeyboardState fills. On
    // failure it stays all up, as if no modifier were held.
    let _ = unsafe { GetKeyboardState(&mut state) };
    let down = |key: VIRTUAL_KEY| state[usize::from(key.0)] & 0x80 != 0;
    let mut modifiers = 0;
    if down(VK_SHIFT) {
        modifiers |= SHIFT;
    }
    if down(VK_CONTROL) {
        modifiers |= CTRL;
    }
    if down(VK_MENU) {
        modifiers |= ALT;
    }
    if down(VK_LWIN) || down(VK_RWIN) {
        modifiers |= SUPER;
    }

    let (ch, ch_plain) = if vk == u32::from(VK_PACKET.0) {
        // An injected character (SendInput with KEYEVENTF_UNICODE) comes in
        // the high word of the lParam.
        let c = ((lparam >> 16) & 0xFFFF) as u32;
        (c, c)
    } else {
        let scan = scan_code | if is_release { 0x8000 } else { 0 };
        let ch = to_char(vk, scan, &state);
        let mut plain = state;
        for key in [
            VK_CONTROL,
            VK_LCONTROL,
            VK_RCONTROL,
            VK_MENU,
            VK_LMENU,
            VK_RMENU,
        ] {
            plain[usize::from(key.0)] = 0;
        }
        (ch, to_char(vk, scan, &plain))
    };

    KeyInput {
        vk,
        scan_code,
        extended,
        is_release,
        modifiers,
        ch,
        ch_plain,
    }
}

/// The character the key gives with `state`, 0 when none (or a dead key)
fn to_char(vk: u32, scan: u32, state: &[u8; 256]) -> u32 {
    let mut buffer = [0u16; 8];
    // SAFETY: reads the layout of this thread; no handle to free.
    let layout = unsafe { GetKeyboardLayout(0) };
    // SAFETY: `state` and `buffer` are valid for the call, and the flag keeps
    // the keyboard state (pending dead keys) unchanged.
    let written = unsafe {
        ToUnicodeEx(
            vk,
            scan,
            state,
            &mut buffer,
            DO_NOT_CHANGE_KEYBOARD_STATE,
            Some(layout),
        )
    };
    if written <= 0 {
        return 0;
    }
    let units = &buffer[..(written as usize).min(buffer.len())];
    char::decode_utf16(units.iter().copied())
        .next()
        .and_then(Result::ok)
        .map_or(0, u32::from)
}
