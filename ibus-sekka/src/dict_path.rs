// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Where the dictionaries are
//!
//! The user dictionary is shared with fcitx5-sekka:
//! `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`. The master dictionary is
//! `ibus-sekka/master-dict.db`, searched under `$XDG_DATA_HOME`, then each
//! directory of `$XDG_DATA_DIRS`, then the data directory given at build time
//! (`IBUS_SEKKA_DATADIR`). The environment is passed in, so the rules are pure
//! functions.

use std::path::{Path, PathBuf};

/// The user dictionary, relative to the data home
pub const USER_DICT_RELATIVE: &str = "fcitx5/sekka/user-dict.db";

/// The master dictionary, relative to each data directory
pub const MASTER_DICT_RELATIVE: &str = "ibus-sekka/master-dict.db";

/// `XDG_DATA_DIRS` when it is not set or empty
pub const DEFAULT_DATA_DIRS: &str = "/usr/local/share:/usr/share";

/// The data directory given at build time, if any
pub const BUILD_DATADIR: Option<&str> = option_env!("IBUS_SEKKA_DATADIR");

/// The environment the dictionaries are looked up in
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct DictEnv {
    /// `HOME`
    pub home: Option<String>,
    /// `XDG_DATA_HOME`
    pub xdg_data_home: Option<String>,
    /// `XDG_DATA_DIRS`
    pub xdg_data_dirs: Option<String>,
    /// The data directory given at build time (`IBUS_SEKKA_DATADIR`)
    pub build_datadir: Option<String>,
}

impl DictEnv {
    /// Reads the environment of this process and the build-time data directory
    pub fn from_process() -> DictEnv {
        let var = |name: &str| std::env::var(name).ok();
        DictEnv {
            home: var("HOME"),
            xdg_data_home: var("XDG_DATA_HOME"),
            xdg_data_dirs: var("XDG_DATA_DIRS"),
            build_datadir: BUILD_DATADIR.map(str::to_owned),
        }
    }
}

/// A variable that counts as set only when it is not empty
fn non_empty(value: &Option<String>) -> Option<&str> {
    value.as_deref().filter(|v| !v.is_empty())
}

/// The data home: `$XDG_DATA_HOME`, or `$HOME/.local/share` when it is not set
/// or empty; `None` when neither is known
pub fn data_home(env: &DictEnv) -> Option<PathBuf> {
    match non_empty(&env.xdg_data_home) {
        Some(dir) => Some(PathBuf::from(dir)),
        None => Some(Path::new(non_empty(&env.home)?).join(".local/share")),
    }
}

/// The user dictionary's path (shared with fcitx5-sekka)
pub fn user_dict_path(env: &DictEnv) -> Option<PathBuf> {
    Some(data_home(env)?.join(USER_DICT_RELATIVE))
}

/// The places the master dictionary is looked for, in order
pub fn master_dict_candidates(env: &DictEnv) -> Vec<PathBuf> {
    let mut dirs: Vec<PathBuf> = data_home(env).into_iter().collect();
    let data_dirs = non_empty(&env.xdg_data_dirs).unwrap_or(DEFAULT_DATA_DIRS);
    dirs.extend(
        data_dirs
            .split(':')
            .filter(|dir| !dir.is_empty())
            .map(PathBuf::from),
    );
    dirs.extend(non_empty(&env.build_datadir).map(PathBuf::from));
    dirs.into_iter()
        .map(|dir| dir.join(MASTER_DICT_RELATIVE))
        .collect()
}

/// The first master dictionary candidate for which `exists` holds
pub fn find_master_dict(env: &DictEnv, exists: impl Fn(&Path) -> bool) -> Option<PathBuf> {
    master_dict_candidates(env)
        .into_iter()
        .find(|path| exists(path))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn env() -> DictEnv {
        DictEnv {
            home: Some("/home/u".into()),
            ..DictEnv::default()
        }
    }

    #[test]
    fn user_dict_is_under_xdg_data_home() {
        let env = DictEnv {
            xdg_data_home: Some("/data".into()),
            ..env()
        };
        assert_eq!(
            user_dict_path(&env).unwrap(),
            PathBuf::from("/data/fcitx5/sekka/user-dict.db")
        );
    }

    #[test]
    fn user_dict_falls_back_to_home_local_share() {
        assert_eq!(
            user_dict_path(&env()).unwrap(),
            PathBuf::from("/home/u/.local/share/fcitx5/sekka/user-dict.db")
        );
        let empty = DictEnv {
            xdg_data_home: Some(String::new()),
            ..env()
        };
        assert_eq!(
            user_dict_path(&empty).unwrap(),
            PathBuf::from("/home/u/.local/share/fcitx5/sekka/user-dict.db")
        );
        assert_eq!(user_dict_path(&DictEnv::default()), None);
    }

    #[test]
    fn master_dict_order_is_data_home_data_dirs_then_build_dir() {
        let env = DictEnv {
            xdg_data_home: Some("/data".into()),
            xdg_data_dirs: Some("/a:/b".into()),
            build_datadir: Some("/opt/share".into()),
            ..env()
        };
        assert_eq!(
            master_dict_candidates(&env),
            vec![
                PathBuf::from("/data/ibus-sekka/master-dict.db"),
                PathBuf::from("/a/ibus-sekka/master-dict.db"),
                PathBuf::from("/b/ibus-sekka/master-dict.db"),
                PathBuf::from("/opt/share/ibus-sekka/master-dict.db"),
            ]
        );
    }

    #[test]
    fn master_dict_default_data_dirs_and_no_build_dir() {
        assert_eq!(
            master_dict_candidates(&env()),
            vec![
                PathBuf::from("/home/u/.local/share/ibus-sekka/master-dict.db"),
                PathBuf::from("/usr/local/share/ibus-sekka/master-dict.db"),
                PathBuf::from("/usr/share/ibus-sekka/master-dict.db"),
            ]
        );
        let empty = DictEnv {
            xdg_data_dirs: Some(String::new()),
            ..env()
        };
        assert_eq!(
            master_dict_candidates(&empty),
            master_dict_candidates(&env())
        );
    }

    #[test]
    fn the_first_existing_master_dict_wins() {
        let env = DictEnv {
            xdg_data_dirs: Some("/a:/b".into()),
            build_datadir: Some("/opt/share".into()),
            ..env()
        };
        let found = find_master_dict(&env, |p| {
            p == Path::new("/b/ibus-sekka/master-dict.db")
                || p == Path::new("/opt/share/ibus-sekka/master-dict.db")
        });
        assert_eq!(found, Some(PathBuf::from("/b/ibus-sekka/master-dict.db")));
        let build_only = find_master_dict(&env, |p| {
            p == Path::new("/opt/share/ibus-sekka/master-dict.db")
        });
        assert_eq!(
            build_only,
            Some(PathBuf::from("/opt/share/ibus-sekka/master-dict.db"))
        );
        assert_eq!(find_master_dict(&env, |_| false), None);
    }
}
