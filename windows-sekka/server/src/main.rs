// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `sekka-server.exe`: the per-user Sekka dictionary server
//!
//! `sekka-server.exe [--master-dict PATH] [--user-dict PATH] [--settings PATH]
//! [--endpoint-suffix NAME] [--reply-delay-ms N]`
//!
//! `--settings` names the settings file; without it the server reads
//! `%APPDATA%\Sekka\config.json`.
//!
//! Exits with 0 at once when a server for the same endpoint is already running.
//!
//! `sekka-server.exe --add-profile` and `sekka-server.exe --remove-profile`
//! add the text service to the calling user's input methods or remove it, and
//! exit with 0 on success and 1 on failure without serving.
//!
//! A bad command line exits with 2.

// A release build shows no console window: TIPs start it in the background.
#![cfg_attr(all(windows, not(debug_assertions)), windows_subsystem = "windows")]

use std::process::ExitCode;

#[cfg(windows)]
fn main() -> ExitCode {
    use sekka_protocol::{current_user_sid, Endpoint};
    use sekka_server::pipe_server::{run, Stopped};
    use sekka_server::{profile, Action, CommandLine};

    let Ok(args) = CommandLine::parse(std::env::args_os().skip(1)) else {
        return ExitCode::from(2);
    };
    let changed = match args.action {
        Action::Serve => None,
        Action::AddProfile => Some(profile::add()),
        Action::RemoveProfile => Some(profile::remove()),
    };
    if let Some(changed) = changed {
        return if changed {
            ExitCode::SUCCESS
        } else {
            ExitCode::FAILURE
        };
    }
    let Ok(sid) = current_user_sid() else {
        return ExitCode::FAILURE;
    };
    let endpoint = Endpoint::for_user(&sid, args.endpoint_suffix.as_deref());
    match run(&endpoint, &sid, args.server_config()) {
        Stopped::AlreadyRunning => ExitCode::SUCCESS,
        Stopped::Failed(_) => ExitCode::FAILURE,
    }
}

#[cfg(not(windows))]
fn main() -> ExitCode {
    eprintln!("sekka-server runs on Windows only");
    ExitCode::FAILURE
}
