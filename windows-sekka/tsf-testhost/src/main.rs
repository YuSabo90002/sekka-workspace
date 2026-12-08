// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `sekka-tsf-testhost.exe`: drives the registered Sekka TIP through TSF
//!
//! A spike for the fourth test layer, not a gate. The host writes a small
//! master dictionary to a scratch folder, starts `sekka-server.exe` (from its
//! own folder) on this user's endpoint with it, then, on a thread with its
//! own TSF thread manager and text store, activates the Sekka profile for
//! this process, sends `Kanji` + Ctrl-J and Enter through
//! `ITfKeystrokeMgr` and checks the document. It does this [`script::RUNS`]
//! times and prints `[TSF-HOST] run <n>: ok` or `[TSF-HOST] run <n>: fail
//! <reason>` for each run. Then it brings its window to the front and types
//! the same keys [`script::SENDINPUT_RUNS`] times as real input (`SendInput`
//! through its message loop, with a real Ctrl), printing `[TSF-HOST]
//! sendinput <n>: ok|fail <reason>`. After a failed run it prints a
//! `[TSF-HOST] diag` line (the server process, a Hello of its own, the
//! foreground key sink); while the real Ctrl is held it prints the three
//! readings of VK_CONTROL. `[TSF-HOST] summary ok=<n> fail=<m>` counts both
//! kinds of runs and comes last, and the host exits with 0 only when every
//! run passed.
//!
//! The TIP must be registered first (`regsvr32 sekka_tip.dll`), and no other
//! Sekka server may be running for this user: a second server on the same
//! endpoint exits at once and the TIP would talk to the first one.

// On other platforms only the unit tests use the script.
#[cfg_attr(not(windows), allow(dead_code))]
mod script;

use std::process::ExitCode;

#[cfg(windows)]
mod host;

#[cfg(windows)]
fn main() -> ExitCode {
    host::main()
}

#[cfg(not(windows))]
fn main() -> ExitCode {
    eprintln!("sekka-tsf-testhost runs on Windows only");
    ExitCode::FAILURE
}
