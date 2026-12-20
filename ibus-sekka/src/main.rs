// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `ibus-engine-sekka`: the IBus engine of the Sekka Japanese input method
//!
//! Started by ibus-daemon as `ibus-engine-sekka --ibus`. It opens the
//! dictionaries, connects to the IBus bus, serves the factory at
//! `/org/freedesktop/IBus/Factory`, takes the name
//! `org.freedesktop.IBus.Sekka`, and runs until the bus connection closes.
//! Then it saves the user dictionary and exits.
//!
//! It speaks IBus's D-Bus interfaces directly with zbus (no libibus). Every
//! conversion decision is libsekka's, through its C ABI.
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
mod sekka_ffi;

use async_executor::Executor;
use bus::BusEnv;
use config::{ConfigEnv, ConfigProblem, Settings, SharedConfig};
use dict_path::DictEnv;
use factory::{SekkaFactory, FACTORY_PATH};
use sekka_ffi::{DictOpen, Dictionaries};
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::sync::{Arc, Mutex, PoisonError};

/// The bus name of the component
pub const COMPONENT_NAME: &str = "org.freedesktop.IBus.Sekka";

/// The prefix of every log line
const LOG: &str = "ibus-engine-sekka";

/// Opens the master and user dictionaries: where the settings
/// `DictionaryPath` and `UserDictionaryPath` say, or where `env` says when
/// they are empty; a dictionary that cannot be opened is left out with a
/// warning
///
/// A `DictionaryPath` with no file there is the same as no master dictionary
/// found. A user dictionary that does not exist yet is created, wherever it is.
fn open_dictionaries(env: &DictEnv, settings: &Settings) -> Dictionaries {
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
    dictionaries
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
/// component name, and waits until the connection closes; the engines share
/// the settings `config` and run their real-time guide timers on `executor`
async fn serve(
    address: &str,
    dictionaries: Arc<Mutex<Dictionaries>>,
    executor: Arc<Executor<'static>>,
    config: SharedConfig,
) -> zbus::Result<()> {
    let connection = zbus::connection::Builder::address(address)?
        .serve_at(
            FACTORY_PATH,
            SekkaFactory::new(dictionaries, executor, config),
        )?
        .name(COMPONENT_NAME)?
        .build()
        .await?;
    eprintln!("{LOG}: connected to the IBus bus");
    connection.closed().await;
    Ok(())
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

    // The settings are read once here; the dictionary paths come from this
    // read alone (the dictionaries are never opened again), while the key
    // settings are read again on `CreateEngine` and `FocusIn`.
    let config = SharedConfig::load(config::config_path(&ConfigEnv::from_process()));
    let startup = config.snapshot();
    report_config(&startup.problem);
    let dictionaries = Arc::new(Mutex::new(open_dictionaries(
        &DictEnv::from_process(),
        &startup.settings,
    )));
    // The executor runs the real-time guide timers of the engines while it
    // drives `serve`; it stops with it.
    let executor = Arc::new(Executor::new());
    let result = async_io::block_on(executor.run(serve(
        &address,
        Arc::clone(&dictionaries),
        Arc::clone(&executor),
        config,
    )));

    // The bus is gone (or was never reached): save and close the dictionaries
    // before exiting, as fcitx5-sekka does on shutdown.
    let saved = dictionaries
        .lock()
        .unwrap_or_else(PoisonError::into_inner)
        .close();
    if !saved {
        eprintln!("{LOG}: warning: failed to save the user dictionary");
    }
    match result {
        Ok(()) => {
            eprintln!("{LOG}: the IBus bus connection closed; exiting");
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("{LOG}: IBus bus error: {e}");
            ExitCode::FAILURE
        }
    }
}
