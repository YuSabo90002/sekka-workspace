// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! What the test host types and how it reports, on any platform
//!
//! The Windows part only sends these strokes through TSF and reads the
//! document back; what is typed, what is expected and the `[TSF-HOST]` lines
//! live here so they are checked on Linux too.

/// How many times one invocation types the script
pub const RUNS: u32 = 5;

/// The word the script leaves in the document
pub const EXPECTED: &str = "漢字";

const VK_RETURN: u16 = 0x0D;

/// One key press and its release
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Stroke {
    /// The virtual key
    pub vk: u16,
    /// Shift is held while the key goes down and up
    pub shift: bool,
    /// Ctrl is held while the key goes down and up
    pub ctrl: bool,
}

impl Stroke {
    /// The stroke of one ASCII letter, with Shift when it is uppercase
    pub fn letter(c: char) -> Stroke {
        Stroke {
            vk: c.to_ascii_uppercase() as u16,
            shift: c.is_ascii_uppercase(),
            ctrl: false,
        }
    }

    /// Whether this is Enter
    pub fn is_enter(self) -> bool {
        self.vk == VK_RETURN
    }

    /// A short name for a report line
    pub fn name(self) -> String {
        let key = match self.vk {
            VK_RETURN => "Enter".to_string(),
            vk => char::from_u32(u32::from(vk)).map_or(format!("vk {vk:#04x}"), String::from),
        };
        match (self.ctrl, self.shift) {
            (true, _) => format!("Ctrl-{key}"),
            (false, true) => format!("Shift-{key}"),
            (false, false) if u8::try_from(self.vk).is_ok_and(|b| b.is_ascii_uppercase()) => {
                key.to_lowercase()
            }
            (false, false) => key,
        }
    }
}

/// `Kanji` + Ctrl-J (the preedit becomes 漢字), then Enter (漢字 is committed
/// and Enter goes on to the application)
pub fn script() -> Vec<Stroke> {
    let mut strokes: Vec<Stroke> = "Kanji".chars().map(Stroke::letter).collect();
    strokes.push(Stroke {
        vk: u16::from(b'J'),
        shift: false,
        ctrl: true,
    });
    strokes.push(Stroke {
        vk: VK_RETURN,
        shift: false,
        ctrl: false,
    });
    strokes
}

/// The lParam of a WM_KEYDOWN / WM_KEYUP for `scan_code`: a repeat count of
/// 1, the scan code, and for a release the previous-state and transition bits
pub fn key_lparam(scan_code: u32, is_release: bool) -> isize {
    let mut lparam: u32 = 1 | ((scan_code & 0xFF) << 16);
    if is_release {
        lparam |= (1 << 30) | (1 << 31);
    }
    // The bits are those of a 32-bit LPARAM; it is sign-extended like Windows does.
    lparam as i32 as isize
}

/// The outcome of one run
pub type RunOutcome = Result<(), String>;

/// The report line of run `n` (counted from 1)
pub fn run_line(n: u32, outcome: &RunOutcome) -> String {
    match outcome {
        Ok(()) => format!("[TSF-HOST] run {n}: ok"),
        Err(reason) => format!("[TSF-HOST] run {n}: fail {reason}"),
    }
}

/// The last report line
pub fn summary_line(outcomes: &[RunOutcome]) -> String {
    let ok = outcomes.iter().filter(|o| o.is_ok()).count();
    format!("[TSF-HOST] summary ok={ok} fail={}", outcomes.len() - ok)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_script_types_kanji_then_ctrl_j_then_enter() {
        let names: Vec<String> = script().into_iter().map(Stroke::name).collect();
        assert_eq!(names, ["Shift-K", "a", "n", "j", "i", "Ctrl-J", "Enter"]);
        assert!(script().last().is_some_and(|s| s.is_enter()));
    }

    #[test]
    fn lparam_carries_the_scan_code_and_the_release_bits() {
        assert_eq!(key_lparam(0x24, false), 0x0024_0001);
        assert_eq!(key_lparam(0x24, true), 0xC024_0001_u32 as i32 as isize);
        assert_eq!(key_lparam(0x1FF, false), 0x00FF_0001);
    }

    #[test]
    fn report_lines() {
        let outcomes = vec![Ok(()), Err("no composition".to_string()), Ok(())];
        assert_eq!(run_line(1, &outcomes[0]), "[TSF-HOST] run 1: ok");
        assert_eq!(
            run_line(2, &outcomes[1]),
            "[TSF-HOST] run 2: fail no composition"
        );
        assert_eq!(summary_line(&outcomes), "[TSF-HOST] summary ok=2 fail=1");
        assert_eq!(summary_line(&[]), "[TSF-HOST] summary ok=0 fail=0");
    }
}
