// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `ibus-engine-sekka`: the IBus engine of the Sekka Japanese input method
//!
//! Started by ibus-daemon as `ibus-engine-sekka --ibus`. It opens the
//! dictionaries, connects to the IBus bus, serves the factory at
//! `/org/freedesktop/IBus/Factory`, takes the name
//! `org.freedesktop.IBus.Sekka`, and runs until the bus connection closes or
//! SIGTERM or SIGINT arrives (see `shutdown`). Then it saves the user
//! dictionary once and exits.
//!
//! It speaks IBus's D-Bus interfaces directly with zbus (no libibus). Every
//! conversion decision is libsekka's, through its C ABI.
//!
//! A dictionary that cannot be opened and a settings file with a problem are
//! also told to the user (see `notify`): as a desktop notification sent once
//! the component name is taken, never awaited, and on the auxiliary text at
//! the next key press.
//!
//! Logs go to standard error only and never hold what was typed, the preedit,
//! committed text, candidates, the real-time guide or a prompt: only paths,
//! kinds of failure and codes.

mod bus;
mod config;
mod dict_path;
mod engine;
mod factory;
mod ibus_text;
mod notify;
mod sekka_ffi;
mod shutdown;

use bus::BusEnv;
use config::{ConfigEnv, ConfigProblem, Settings, SharedConfig};
use dict_path::DictEnv;
use factory::{SekkaFactory, FACTORY_PATH};
use notify::{Notice, NoticeKind, Notices};
use sekka_ffi::{DictOpen, Dictionaries};
use shutdown::{Shutdown, Stop};
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::sync::{Arc, Mutex, PoisonError};
use zruntime::signal::Signals;
use zruntime::{Shared, SharedRuntime};

/// The bus name of the component
pub const COMPONENT_NAME: &str = "org.freedesktop.IBus.Sekka";

/// The prefix of every log line
const LOG: &str = "ibus-engine-sekka";

/// Opens the master and user dictionaries: where the settings
/// `DictionaryPath` and `UserDictionaryPath` say, or where `env` says when
/// they are empty; a dictionary that cannot be opened is left out with a
/// warning and its notice set in `notices`; the dictionaries, and the notices
/// to send once the IBus name is taken
///
/// A `DictionaryPath` with no file there is the same as no master dictionary
/// found. A user dictionary that does not exist yet is created, wherever it is.
fn open_dictionaries(
    env: &DictEnv,
    settings: &Settings,
    notices: &Notices,
) -> (Dictionaries, Vec<Notice>) {
    let master = if settings.dictionary_path.is_empty() {
        dict_path::find_master_dict(env, Path::exists)
    } else {
        Some(PathBuf::from(&settings.dictionary_path)).filter(|path| path.exists())
    };
    let user = if settings.user_dictionary_path.is_empty() {
        dict_path::user_dict_path(env)
    } else {
        Some(PathBuf::from(&settings.user_dictionary_path))
    };
    if let Some(parent) = user.as_deref().and_then(Path::parent) {
        if let Err(e) = std::fs::create_dir_all(parent) {
            eprintln!(
                "{LOG}: warning: cannot create {} ({})",
                parent.display(),
                e.kind()
            );
        }
    }
    let (dictionaries, master_result, user_result) =
        Dictionaries::open(master.as_deref(), user.as_deref());
    report("master", master.as_deref(), master_result);
    report("user", user.as_deref(), user_result);
    let to_send = [
        notices.update(
            NoticeKind::MasterDictionary,
            Notice::master_dictionary(master_result, master.as_deref()),
        ),
        notices.update(
            NoticeKind::UserDictionary,
            Notice::user_dictionary(user_result, user.as_deref()),
        ),
    ];
    (dictionaries, to_send.into_iter().flatten().collect())
}

/// Logs how opening one dictionary went
fn report(kind: &str, path: Option<&Path>, result: DictOpen) {
    let shown = path.map_or_else(|| PathBuf::from("(none)"), Path::to_path_buf);
    match result {
        DictOpen::Opened => eprintln!("{LOG}: {kind} dictionary: {}", shown.display()),
        DictOpen::NoPath => {
            eprintln!("{LOG}: warning: no {kind} dictionary found; continuing without it")
        }
        DictOpen::Failed(code) => eprintln!(
            "{LOG}: warning: cannot open the {kind} dictionary {} (code {code}); continuing without it",
            shown.display()
        ),
    }
}

/// Logs what is wrong with the settings file, by setting name only
fn report_config(problem: &ConfigProblem) {
    match problem {
        ConfigProblem::None => {}
        ConfigProblem::Unreadable => {
            eprintln!("{LOG}: warning: cannot read the settings file; using the defaults")
        }
        ConfigProblem::Rejected(names) => eprintln!(
            "{LOG}: warning: invalid settings ({}); using their defaults",
            names.join(", ")
        ),
    }
}

/// Connects to the IBus bus at `address`, serves the factory, takes the
/// component name, and waits until the connection closes or `signals` gives
/// SIGTERM or SIGINT, whichever comes first; what ended the wait; the engines share
/// the settings `config` and the failure notices `notices`, and run their
/// real-time guide timers on `runtime`
///
/// Once the name is taken, the notifications of `startup` (the notices found
/// before connecting) are sent from spawned tasks; nothing waits for them.
async fn serve(
    address: &str,
    dictionaries: Arc<Mutex<Dictionaries>>,
    runtime: SharedRuntime,
    config: SharedConfig,
    notices: Notices,
    startup: Vec<Notice>,
    signals: &mut Option<Signals<Shared>>,
) -> zbus::Result<Stop> {
    let connection = zbus::connection::Builder::address(address)
        .serve_at(
            FACTORY_PATH,
            SekkaFactory::new(dictionaries, runtime, config, notices.clone()),
        )
        .name(COMPONENT_NAME)
        .build()
        .await?;
    eprintln!("{LOG}: connected to the IBus bus");
    for notice in startup {
        notices.send(notice);
    }
    let stop = futures_lite::future::or(
        async {
            connection.closed().await;
            Stop::BusClosed
        },
        shutdown::next_signal(signals),
    )
    .await;
    Ok(stop)
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|a| a == "--help" || a == "-h") || !args.iter().any(|a| a == "--ibus") {
        eprintln!("usage: ibus-engine-sekka --ibus  (started by ibus-daemon)");
        return if args.iter().any(|a| a == "--help" || a == "-h") {
            ExitCode::SUCCESS
        } else {
            ExitCode::from(2)
        };
    }

    let address =
        match bus::find_address(&BusEnv::from_process(), |p| std::fs::read_to_string(p).ok()) {
            Ok(address) => address,
            Err(e) => {
                eprintln!("{LOG}: cannot find the IBus bus: {e}");
                return ExitCode::FAILURE;
            }
        };

    // The one runtime of the process: this thread runs it while it drives
    // `serve`. The IBus connection and its method calls, the real-time guide
    // timers, the notifications and the signals are all on it. It has to come
    // from `SharedRuntime::current`, which is where zbus looks for its runtime.
    let runtime = match SharedRuntime::current() {
        Ok(runtime) => runtime,
        Err(e) => {
            eprintln!("{LOG}: cannot start the async runtime ({})", e.kind());
            return ExitCode::FAILURE;
        }
    };
    // The settings are read once here; the dictionary paths come from this
    // read alone (the dictionaries are never opened again), while the key
    // settings are read again on `CreateEngine` and `FocusIn`.
    let notices = Notices::new(runtime.clone());
    let config = SharedConfig::load(config::config_path(&ConfigEnv::from_process()));
    let startup = config.snapshot();
    report_config(&startup.problem);
    let (dictionaries, mut to_send) =
        open_dictionaries(&DictEnv::from_process(), &startup.settings, &notices);
    let dictionaries = Arc::new(Mutex::new(dictionaries));
    to_send.extend(notices.update(NoticeKind::Config, Notice::config(&startup.problem)));
    // SIGTERM and SIGINT are listened to before connecting, so that one sent
    // at any point from here on saves the user dictionary.
    let mut signals = match shutdown::listen(&runtime) {
        Ok(signals) => Some(signals),
        Err(e) => {
            eprintln!(
                "{LOG}: warning: cannot listen for SIGTERM and SIGINT ({})",
                e.kind()
            );
            None
        }
    };
    let result = runtime.block_on(serve(
        &address,
        Arc::clone(&dictionaries),
        runtime.clone(),
        config,
        notices,
        to_send,
        &mut signals,
    ));
    // Never dropped: dropping it would let another SIGTERM or SIGINT end the
    // process while the user dictionary is being saved.
    std::mem::forget(signals);

    // The bus is gone (or was never reached) or a signal asked to stop: save
    // and close the dictionaries once before exiting, as fcitx5-sekka does on
    // shutdown.
    let stop = match &result {
        Ok(stop) => *stop,
        Err(_) => Stop::BusClosed,
    };
    let mut shutdown = Shutdown::new(|| {
        dictionaries
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .close()
    });
    if shutdown.stop(stop) == Some(false) {
        eprintln!("{LOG}: warning: failed to save the user dictionary");
    }
    match result {
        Ok(stop) => {
            eprintln!("{LOG}: {}; exiting", stop.describe());
            shutdown::exit_code(stop, true)
        }
        Err(e) => {
            eprintln!("{LOG}: IBus bus error: {e}");
            shutdown::exit_code(stop, false)
        }
    }
}
