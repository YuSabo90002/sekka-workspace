// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The settings file: `$XDG_CONFIG_HOME/ibus-sekka/config.json`
//!
//! It holds fcitx5-sekka's eight settings with the same names and defaults, in
//! the same JSON form as the Windows version's `config.json`. ibus-sekka only
//! reads it; nothing here writes a file.
//!
//! Whether a key is accepted is libsekka's decision: key strings are read with
//! `sekka_key_from_string`, and the trigger keys, the sticky shift key, the
//! hint key and the selection keys are tried on a throwaway libsekka context.
//!
//! The process keeps one [`SharedConfig`]. `main` reads it once before opening
//! the dictionaries (the two dictionary paths are taken from that read only);
//! `CreateEngine` and each engine's `FocusIn` read the file again and, when
//! its bytes changed, parse it and move to a new generation. Key events never
//! read it.
//!
//! Nothing here logs what was typed; problems are named by setting only.

use crate::sekka_ffi::{key_from_string, Context};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

/// The directory under the config home that holds the settings file
pub const DIR_NAME: &str = "ibus-sekka";

/// The file name of the settings file
pub const FILE_NAME: &str = "config.json";

/// The default keys that pick a candidate: the home row, seven a page
pub const DEFAULT_SELECTION_KEYS: &str = "asdfjkl";

/// The most trigger keys libsekka takes (`sekka_context_set_trigger_keys`)
const MAX_TRIGGER_KEYS: usize = 16;

/// The environment the settings file is looked up in
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct ConfigEnv {
    /// `XDG_CONFIG_HOME`
    pub xdg_config_home: Option<String>,
    /// `HOME`
    pub home: Option<String>,
}

impl ConfigEnv {
    /// Reads the environment of this process
    pub fn from_process() -> ConfigEnv {
        ConfigEnv {
            xdg_config_home: std::env::var("XDG_CONFIG_HOME").ok(),
            home: std::env::var("HOME").ok(),
        }
    }
}

/// The settings file: `$XDG_CONFIG_HOME/ibus-sekka/config.json`, or
/// `$HOME/.config/ibus-sekka/config.json` when `XDG_CONFIG_HOME` is not set,
/// empty or relative; `None` when neither directory is known
pub fn config_path(env: &ConfigEnv) -> Option<PathBuf> {
    let xdg = env
        .xdg_config_home
        .as_deref()
        .filter(|dir| !dir.is_empty() && Path::new(dir).is_absolute());
    let config = match xdg {
        Some(dir) => PathBuf::from(dir),
        None => Path::new(env.home.as_deref().filter(|home| !home.is_empty())?).join(".config"),
    };
    Some(config.join(DIR_NAME).join(FILE_NAME))
}

/// How the lookup table lays out the candidates
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum CandidateLayout {
    /// One candidate a row
    #[default]
    Vertical,
    /// The candidates in one row
    Horizontal,
}

impl CandidateLayout {
    /// The layout written as `text` in the file
    fn from_json(text: &str) -> Option<CandidateLayout> {
        match text {
            "Vertical" => Some(CandidateLayout::Vertical),
            "Horizontal" => Some(CandidateLayout::Horizontal),
            _ => None,
        }
    }
}

/// The eight settings, as fcitx5-sekka has them
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Settings {
    /// `DictionaryPath`: the master dictionary; empty takes the default search
    pub dictionary_path: String,
    /// `UserDictionaryPath`: the user dictionary; empty takes the default place
    pub user_dictionary_path: String,
    /// `TriggerKey`: the conversion keys, written the way fcitx5 writes keys
    pub trigger_keys: Vec<String>,
    /// `SandS`: Space held down is Shift
    pub sands: bool,
    /// `StickyShiftKey`: the sticky shift key; empty is none
    pub sticky_shift_key: String,
    /// `HintKey`: the hint key; empty is none
    pub hint_key: String,
    /// `SelectionKeys`: the keys that pick a candidate, in label order
    pub selection_keys: String,
    /// `CandidateLayout`
    pub candidate_layout: CandidateLayout,
}

impl Default for Settings {
    /// fcitx5-sekka's defaults
    fn default() -> Settings {
        Settings {
            dictionary_path: String::new(),
            user_dictionary_path: String::new(),
            trigger_keys: vec!["Control+j".to_owned()],
            sands: false,
            sticky_shift_key: String::new(),
            hint_key: "semicolon".to_owned(),
            selection_keys: DEFAULT_SELECTION_KEYS.to_owned(),
            candidate_layout: CandidateLayout::Vertical,
        }
    }
}

/// The names of the settings in the file, in order
pub const ITEM_NAMES: [&str; 8] = [
    "DictionaryPath",
    "UserDictionaryPath",
    "TriggerKey",
    "SandS",
    "StickyShiftKey",
    "HintKey",
    "SelectionKeys",
    "CandidateLayout",
];

/// What is wrong with the settings file
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ConfigProblem {
    /// Nothing (also when there is no file, or it is empty)
    None,
    /// The file could not be read, or is not a JSON object: every setting is
    /// the default
    Unreadable,
    /// These settings (named as in the file, in [`ITEM_NAMES`] order) were
    /// present but not valid, and are back at their defaults
    Rejected(Vec<&'static str>),
}

/// The settings as one read left them
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigSnapshot {
    /// Goes up each time the file's bytes change
    pub generation: u64,
    /// The settings, every invalid one back at its default
    pub settings: Settings,
    /// What is wrong with the file
    pub problem: ConfigProblem,
}

/// What reading the file gave
#[derive(Debug, Clone, PartialEq, Eq)]
enum FileRead {
    /// There is no file, or no place for one
    Missing,
    /// Its bytes
    Bytes(Vec<u8>),
    /// Reading failed for a reason other than its absence
    Failed,
}

/// Reads the file at `path`
fn read_file(path: Option<&Path>) -> FileRead {
    let Some(path) = path else {
        return FileRead::Missing;
    };
    match std::fs::read(path) {
        Ok(bytes) => FileRead::Bytes(bytes),
        Err(error) if error.kind() == io::ErrorKind::NotFound => FileRead::Missing,
        Err(_) => FileRead::Failed,
    }
}

/// Parses what reading the file gave
fn parse_read(read: &FileRead) -> (Settings, ConfigProblem) {
    match read {
        FileRead::Missing => (Settings::default(), ConfigProblem::None),
        FileRead::Failed => (Settings::default(), ConfigProblem::Unreadable),
        FileRead::Bytes(bytes) => parse(bytes),
    }
}

/// Parses the bytes of a settings file
///
/// A leading UTF-8 BOM is dropped. Empty contents, or only white space, give
/// the defaults with no problem. Contents that are not a JSON object give the
/// defaults and [`ConfigProblem::Unreadable`]. A missing setting takes its
/// default; one that is present but not valid takes its default and is named
/// in [`ConfigProblem::Rejected`]. Unknown names are ignored.
pub fn parse(bytes: &[u8]) -> (Settings, ConfigProblem) {
    let text = bytes.strip_prefix(b"\xEF\xBB\xBF").unwrap_or(bytes);
    if text.iter().all(u8::is_ascii_whitespace) {
        return (Settings::default(), ConfigProblem::None);
    }
    let Ok(serde_json::Value::Object(object)) = serde_json::from_slice(text) else {
        return (Settings::default(), ConfigProblem::Unreadable);
    };
    let mut settings = Settings::default();
    let mut rejected = Vec::new();
    for name in ITEM_NAMES {
        let Some(value) = object.get(name) else {
            continue;
        };
        if !read_item(&mut settings, name, value) {
            rejected.push(name);
        }
    }
    let problem = if rejected.is_empty() {
        ConfigProblem::None
    } else {
        ConfigProblem::Rejected(rejected)
    };
    (settings, problem)
}

/// Sets the setting `name` of `settings` from `value` when it is valid; false
/// (and `settings` untouched) when it is not
fn read_item(settings: &mut Settings, name: &str, value: &serde_json::Value) -> bool {
    use serde_json::Value;
    match (name, value) {
        ("DictionaryPath", Value::String(path)) => {
            settings.dictionary_path = path.clone();
            true
        }
        ("UserDictionaryPath", Value::String(path)) => {
            settings.user_dictionary_path = path.clone();
            true
        }
        ("TriggerKey", Value::Array(keys)) => {
            let keys = keys
                .iter()
                .map(|key| key.as_str().map(str::to_owned))
                .collect::<Option<Vec<_>>>();
            match keys {
                Some(keys) if trigger_keys_valid(&keys) => {
                    settings.trigger_keys = keys;
                    true
                }
                _ => false,
            }
        }
        ("SandS", Value::Bool(sands)) => {
            settings.sands = *sands;
            true
        }
        ("StickyShiftKey", Value::String(key)) if sticky_key_valid(key) => {
            settings.sticky_shift_key = key.clone();
            true
        }
        ("HintKey", Value::String(key)) if hint_key_valid(key) => {
            settings.hint_key = key.clone();
            true
        }
        ("SelectionKeys", Value::String(keys)) if selection_keys_valid(keys) => {
            settings.selection_keys = keys.clone();
            true
        }
        ("CandidateLayout", Value::String(text)) => match CandidateLayout::from_json(text) {
            Some(layout) => {
                settings.candidate_layout = layout;
                true
            }
            None => false,
        },
        _ => false,
    }
}

/// The trigger keys as libsekka reads them; a key it cannot read is left out
pub fn parse_trigger_keys(keys: &[String]) -> Vec<(u32, u32)> {
    keys.iter()
        .filter(|key| !key.is_empty())
        .filter_map(|key| key_from_string(key))
        .collect()
}

/// 1 to 16 keys, each one libsekka can read (the empty string is no key), and
/// libsekka takes them as the trigger keys
fn trigger_keys_valid(keys: &[String]) -> bool {
    if !(1..=MAX_TRIGGER_KEYS).contains(&keys.len()) {
        return false;
    }
    let parsed = parse_trigger_keys(keys);
    parsed.len() == keys.len() && with_throwaway(|ctx| ctx.set_trigger_keys(&parsed))
}

/// Empty (no sticky shift), or a key libsekka takes as the sticky shift key
fn sticky_key_valid(key: &str) -> bool {
    key_accepted(key, Context::set_sticky_key)
}

/// Empty (no hint key), or a key libsekka takes as the hint key
fn hint_key_valid(key: &str) -> bool {
    key_accepted(key, Context::set_hint_key)
}

/// Whether libsekka takes `keys` as the selection keys
fn selection_keys_valid(keys: &str) -> bool {
    with_throwaway(|ctx| ctx.set_selection_keys(keys))
}

/// Whether `key` is empty, or libsekka can read it and `apply` (a setter tried
/// on a throwaway context) takes it
fn key_accepted(key: &str, apply: impl FnOnce(&mut Context, u32, u32) -> bool) -> bool {
    if key.is_empty() {
        return true;
    }
    let Some((keysym, modifiers)) = key_from_string(key) else {
        return false;
    };
    with_throwaway(|ctx| apply(ctx, keysym, modifiers))
}

/// Runs `test` on a fresh context that is dropped right after; false when no
/// context can be made
fn with_throwaway(test: impl FnOnce(&mut Context) -> bool) -> bool {
    Context::new().is_some_and(|mut ctx| test(&mut ctx))
}

/// The shared state behind [`SharedConfig`]
#[derive(Debug)]
struct ConfigState {
    path: Option<PathBuf>,
    last: FileRead,
    snapshot: ConfigSnapshot,
}

/// The process's one settings holder, shared by the factory and every engine
#[derive(Debug, Clone)]
pub struct SharedConfig(Arc<Mutex<ConfigState>>);

impl SharedConfig {
    /// Reads the settings file at `path` once (no file when `path` is `None`)
    pub fn load(path: Option<PathBuf>) -> SharedConfig {
        let last = read_file(path.as_deref());
        let (settings, problem) = parse_read(&last);
        SharedConfig(Arc::new(Mutex::new(ConfigState {
            path,
            last,
            snapshot: ConfigSnapshot {
                generation: 1,
                settings,
                problem,
            },
        })))
    }

    /// Reads the whole file again; when its bytes (or its absence) differ
    /// from the last read, parses it and moves to a new generation
    pub fn refresh(&self) {
        let mut state = self.0.lock().unwrap_or_else(PoisonError::into_inner);
        let read = read_file(state.path.as_deref());
        if read == state.last {
            return;
        }
        let (settings, problem) = parse_read(&read);
        state.last = read;
        state.snapshot = ConfigSnapshot {
            generation: state.snapshot.generation.wrapping_add(1),
            settings,
            problem,
        };
    }

    /// The settings as the last read left them
    pub fn snapshot(&self) -> ConfigSnapshot {
        self.0
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .snapshot
            .clone()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parsed(json: &str) -> (Settings, ConfigProblem) {
        parse(json.as_bytes())
    }

    /// A fresh directory under the temporary directory, removed on drop
    struct TempDir(PathBuf);

    impl TempDir {
        fn new(name: &str) -> TempDir {
            let dir = std::env::temp_dir().join(format!(
                "ibus-sekka-config-test-{}-{name}",
                std::process::id()
            ));
            let _ = std::fs::remove_dir_all(&dir);
            std::fs::create_dir_all(&dir).unwrap();
            TempDir(dir)
        }
    }

    impl Drop for TempDir {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn the_eight_settings_have_fcitx5_sekkas_names_and_defaults() {
        assert_eq!(
            ITEM_NAMES,
            [
                "DictionaryPath",
                "UserDictionaryPath",
                "TriggerKey",
                "SandS",
                "StickyShiftKey",
                "HintKey",
                "SelectionKeys",
                "CandidateLayout",
            ]
        );
        let defaults = Settings::default();
        assert_eq!(defaults.dictionary_path, "");
        assert_eq!(defaults.user_dictionary_path, "");
        assert_eq!(defaults.trigger_keys, vec!["Control+j".to_owned()]);
        assert!(!defaults.sands);
        assert_eq!(defaults.sticky_shift_key, "");
        assert_eq!(defaults.hint_key, "semicolon");
        assert_eq!(defaults.selection_keys, "asdfjkl");
        assert_eq!(defaults.candidate_layout, CandidateLayout::Vertical);
    }

    #[test]
    fn the_file_is_under_xdg_config_home_else_home_config() {
        let env = |xdg: Option<&str>, home: Option<&str>| ConfigEnv {
            xdg_config_home: xdg.map(str::to_owned),
            home: home.map(str::to_owned),
        };
        assert_eq!(
            config_path(&env(Some("/x/cfg"), Some("/home/u"))),
            Some(PathBuf::from("/x/cfg/ibus-sekka/config.json"))
        );
        for xdg in [None, Some(""), Some("relative/cfg")] {
            assert_eq!(
                config_path(&env(xdg, Some("/home/u"))),
                Some(PathBuf::from("/home/u/.config/ibus-sekka/config.json"))
            );
        }
        assert_eq!(config_path(&env(None, None)), None);
        assert_eq!(config_path(&env(Some("rel"), Some(""))), None);
    }

    #[test]
    fn empty_or_blank_contents_are_the_defaults_with_no_problem() {
        for contents in ["", " ", "\n\t \r\n", "\u{feff}", "\u{feff}  \n"] {
            assert_eq!(
                parsed(contents),
                (Settings::default(), ConfigProblem::None),
                "{contents:?}"
            );
        }
    }

    #[test]
    fn contents_that_are_not_a_json_object_are_unreadable() {
        for contents in ["{", "not json", "[]", "\"Control+j\"", "1", "null"] {
            assert_eq!(
                parsed(contents),
                (Settings::default(), ConfigProblem::Unreadable),
                "{contents:?}"
            );
        }
        assert_eq!(
            parse(b"\xff\xfe{}"),
            (Settings::default(), ConfigProblem::Unreadable)
        );
    }

    #[test]
    fn every_setting_is_read() {
        let (settings, problem) = parsed(
            r#"{
                "DictionaryPath": "/d/master.db",
                "UserDictionaryPath": "/d/user.db",
                "TriggerKey": ["Control+k", "Alt+space"],
                "SandS": true,
                "StickyShiftKey": "semicolon",
                "HintKey": "colon",
                "SelectionKeys": "12345",
                "CandidateLayout": "Horizontal"
            }"#,
        );
        assert_eq!(problem, ConfigProblem::None);
        assert_eq!(
            settings,
            Settings {
                dictionary_path: "/d/master.db".into(),
                user_dictionary_path: "/d/user.db".into(),
                trigger_keys: vec!["Control+k".into(), "Alt+space".into()],
                sands: true,
                sticky_shift_key: "semicolon".into(),
                hint_key: "colon".into(),
                selection_keys: "12345".into(),
                candidate_layout: CandidateLayout::Horizontal,
            }
        );
    }

    #[test]
    fn a_missing_setting_takes_its_default_and_unknown_names_are_ignored() {
        let (settings, problem) = parsed(r#"{"SandS": true, "Unknown": 3, "sands": "x"}"#);
        assert_eq!(problem, ConfigProblem::None);
        assert_eq!(
            settings,
            Settings {
                sands: true,
                ..Settings::default()
            }
        );
    }

    #[test]
    fn a_bom_is_dropped() {
        let mut bytes = b"\xEF\xBB\xBF".to_vec();
        bytes.extend_from_slice(br#"{"HintKey": ""}"#);
        let (settings, problem) = parse(&bytes);
        assert_eq!(problem, ConfigProblem::None);
        assert_eq!(settings.hint_key, "");
    }

    #[test]
    fn a_wrong_type_puts_only_that_setting_back_and_names_it() {
        let (settings, problem) = parsed(
            r#"{
                "DictionaryPath": 1,
                "TriggerKey": "Control+k",
                "SandS": "yes",
                "SelectionKeys": "qwer",
                "CandidateLayout": "vertical"
            }"#,
        );
        assert_eq!(
            problem,
            ConfigProblem::Rejected(vec![
                "DictionaryPath",
                "TriggerKey",
                "SandS",
                "CandidateLayout"
            ])
        );
        assert_eq!(
            settings,
            Settings {
                selection_keys: "qwer".into(),
                ..Settings::default()
            }
        );
    }

    #[test]
    fn keys_libsekka_refuses_put_only_that_setting_back_and_name_it() {
        let (settings, problem) = parsed(
            r#"{
                "TriggerKey": ["control+j"],
                "StickyShiftKey": "Control+a",
                "HintKey": "NoSuchKey",
                "SelectionKeys": "aab",
                "SandS": true
            }"#,
        );
        assert_eq!(
            problem,
            ConfigProblem::Rejected(vec![
                "TriggerKey",
                "StickyShiftKey",
                "HintKey",
                "SelectionKeys"
            ])
        );
        assert_eq!(
            settings,
            Settings {
                sands: true,
                ..Settings::default()
            }
        );
    }

    #[test]
    fn trigger_keys_need_one_to_sixteen_readable_keys() {
        assert!(matches!(
            parsed(r#"{"TriggerKey": []}"#).1,
            ConfigProblem::Rejected(ref names) if names == &["TriggerKey"]
        ));
        assert!(matches!(
            parsed(r#"{"TriggerKey": [""]}"#).1,
            ConfigProblem::Rejected(ref names) if names == &["TriggerKey"]
        ));
        let seventeen = format!(r#"{{"TriggerKey": [{}]}}"#, vec!["\"F1\""; 17].join(","));
        assert!(matches!(
            parsed(&seventeen).1,
            ConfigProblem::Rejected(ref names) if names == &["TriggerKey"]
        ));
        let sixteen = format!(r#"{{"TriggerKey": [{}]}}"#, vec!["\"F1\""; 16].join(","));
        assert_eq!(parsed(&sixteen).1, ConfigProblem::None);
    }

    #[test]
    fn a_missing_file_is_the_defaults_with_no_problem() {
        let dir = TempDir::new("missing");
        let config = SharedConfig::load(Some(dir.0.join("config.json")));
        let snapshot = config.snapshot();
        assert_eq!(snapshot.settings, Settings::default());
        assert_eq!(snapshot.problem, ConfigProblem::None);
        let none = SharedConfig::load(None).snapshot();
        assert_eq!(none.settings, Settings::default());
        assert_eq!(none.problem, ConfigProblem::None);
    }

    #[test]
    fn a_file_that_cannot_be_read_is_unreadable() {
        // A directory where the file should be: reading fails, but not with
        // NotFound.
        let dir = TempDir::new("dir");
        let snapshot = SharedConfig::load(Some(dir.0.clone())).snapshot();
        assert_eq!(snapshot.settings, Settings::default());
        assert_eq!(snapshot.problem, ConfigProblem::Unreadable);
    }

    #[test]
    fn refresh_moves_to_a_new_generation_only_when_the_bytes_change() {
        let dir = TempDir::new("refresh");
        let path = dir.0.join("config.json");
        let config = SharedConfig::load(Some(path.clone()));
        let first = config.snapshot().generation;

        config.refresh();
        assert_eq!(config.snapshot().generation, first, "still no file");

        std::fs::write(&path, r#"{"SandS": true}"#).unwrap();
        config.refresh();
        let second = config.snapshot();
        assert_eq!(second.generation, first + 1);
        assert!(second.settings.sands);

        // The same bytes written again: nothing changes.
        std::fs::write(&path, r#"{"SandS": true}"#).unwrap();
        config.refresh();
        assert_eq!(config.snapshot().generation, second.generation);

        std::fs::write(&path, r#"{"SandS": false}"#).unwrap();
        config.refresh();
        let third = config.snapshot();
        assert_eq!(third.generation, second.generation + 1);
        assert!(!third.settings.sands);

        std::fs::remove_file(&path).unwrap();
        config.refresh();
        let fourth = config.snapshot();
        assert_eq!(fourth.generation, third.generation + 1);
        assert_eq!(fourth.settings, Settings::default());

        // A clone shares the same holder.
        let clone = config.clone();
        std::fs::write(&path, "{").unwrap();
        clone.refresh();
        assert_eq!(config.snapshot().problem, ConfigProblem::Unreadable);
        assert_eq!(config.snapshot().generation, fourth.generation + 1);
    }
}
