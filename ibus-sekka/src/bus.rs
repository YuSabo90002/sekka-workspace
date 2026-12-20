// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Finding the address of the IBus bus
//!
//! The same order libibus's `ibus_get_address` uses: the `IBUS_ADDRESS`
//! variable, then the `IBUS_ADDRESS=` line of the address file. The address
//! file is `IBUS_ADDRESS_FILE`, or else
//! `$XDG_CONFIG_HOME/ibus/bus/<machine-id>-<host>-<display>`, where host and
//! display come from `WAYLAND_DISPLAY` or `DISPLAY` and are `unix` and `0`
//! when neither is set. The environment is passed in, so the rules are pure
//! functions.

use std::fmt;
use std::path::{Path, PathBuf};

/// The environment the bus address is looked up in
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct BusEnv {
    /// `IBUS_ADDRESS`
    pub ibus_address: Option<String>,
    /// `IBUS_ADDRESS_FILE`
    pub ibus_address_file: Option<String>,
    /// `XDG_CONFIG_HOME`
    pub xdg_config_home: Option<String>,
    /// `HOME`
    pub home: Option<String>,
    /// `WAYLAND_DISPLAY`
    pub wayland_display: Option<String>,
    /// `DISPLAY`
    pub display: Option<String>,
    /// The machine id (`/etc/machine-id`, else `/var/lib/dbus/machine-id`)
    pub machine_id: Option<String>,
}

/// The machine id files, in the order they are read
pub const MACHINE_ID_FILES: [&str; 2] = ["/etc/machine-id", "/var/lib/dbus/machine-id"];

/// The machine id libibus uses when no machine id file can be read
pub const FALLBACK_MACHINE_ID: &str = "machine-id";

impl BusEnv {
    /// Reads the environment of this process and the machine id files
    pub fn from_process() -> BusEnv {
        let var = |name: &str| std::env::var(name).ok();
        BusEnv {
            ibus_address: var("IBUS_ADDRESS"),
            ibus_address_file: var("IBUS_ADDRESS_FILE"),
            xdg_config_home: var("XDG_CONFIG_HOME"),
            home: var("HOME"),
            wayland_display: var("WAYLAND_DISPLAY"),
            display: var("DISPLAY"),
            machine_id: read_machine_id(|path| std::fs::read_to_string(path).ok()),
        }
    }
}

/// The first machine id file that `read` can read, trimmed
pub fn read_machine_id(read: impl Fn(&Path) -> Option<String>) -> Option<String> {
    MACHINE_ID_FILES.iter().find_map(|file| {
        let id = read(Path::new(file))?;
        let id = id.trim();
        (!id.is_empty()).then(|| id.to_owned())
    })
}

/// Why no bus address was found
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BusAddressError {
    /// Neither `XDG_CONFIG_HOME` nor `HOME` is set, so there is no address file
    NoConfigDir,
    /// The address file could not be read
    Unreadable(PathBuf),
    /// The address file has no `IBUS_ADDRESS=` line
    NoAddressLine(PathBuf),
}

impl fmt::Display for BusAddressError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            BusAddressError::NoConfigDir => {
                write!(f, "neither IBUS_ADDRESS, XDG_CONFIG_HOME nor HOME is set")
            }
            BusAddressError::Unreadable(path) => {
                write!(f, "cannot read the address file {}", path.display())
            }
            BusAddressError::NoAddressLine(path) => {
                write!(f, "no IBUS_ADDRESS line in {}", path.display())
            }
        }
    }
}

/// A variable that counts as set only when it is not empty
fn non_empty(value: &Option<String>) -> Option<&str> {
    value.as_deref().filter(|v| !v.is_empty())
}

/// The `<host>-<display>` part of the address file name
///
/// `WAYLAND_DISPLAY` gives `unix-<name>`; `DISPLAY` `host:number.screen` gives
/// `host-number` (host `unix` when empty); neither gives `unix-0`.
pub fn display_part(env: &BusEnv) -> String {
    if let Some(wayland) = env.wayland_display.as_deref() {
        return format!("unix-{wayland}");
    }
    let Some(display) = env.display.as_deref() else {
        return "unix-0".to_owned();
    };
    let (host, rest) = match display.split_once(':') {
        Some((host, rest)) => (host, rest),
        None => (display, "0"),
    };
    let number = rest.split('.').next().unwrap_or("0");
    let host = if host.is_empty() { "unix" } else { host };
    format!("{host}-{number}")
}

/// The address file to read: `IBUS_ADDRESS_FILE`, else the file under
/// `$XDG_CONFIG_HOME/ibus/bus/` (`$HOME/.config` when `XDG_CONFIG_HOME` is not
/// set); `None` when neither directory is known
pub fn address_file(env: &BusEnv) -> Option<PathBuf> {
    if let Some(file) = non_empty(&env.ibus_address_file) {
        return Some(PathBuf::from(file));
    }
    let config = match non_empty(&env.xdg_config_home) {
        Some(dir) => PathBuf::from(dir),
        None => Path::new(non_empty(&env.home)?).join(".config"),
    };
    let machine_id = env.machine_id.as_deref().unwrap_or(FALLBACK_MACHINE_ID);
    let name = format!("{machine_id}-{}", display_part(env));
    Some(config.join("ibus").join("bus").join(name))
}

/// The value of the last `IBUS_ADDRESS=` line of an address file
///
/// Comment lines (starting with `#`) are skipped, as libibus does.
pub fn parse_address_file(contents: &str) -> Option<String> {
    contents.lines().rev().find_map(|line| {
        let address = line.strip_prefix("IBUS_ADDRESS=")?.trim_end_matches('\r');
        (!address.is_empty()).then(|| address.to_owned())
    })
}

/// The address of the IBus bus: `IBUS_ADDRESS`, else the address file read
/// with `read`
pub fn find_address(
    env: &BusEnv,
    read: impl Fn(&Path) -> Option<String>,
) -> Result<String, BusAddressError> {
    if let Some(address) = non_empty(&env.ibus_address) {
        return Ok(address.to_owned());
    }
    let file = address_file(env).ok_or(BusAddressError::NoConfigDir)?;
    let contents = read(&file).ok_or_else(|| BusAddressError::Unreadable(file.clone()))?;
    parse_address_file(&contents).ok_or(BusAddressError::NoAddressLine(file))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    fn env() -> BusEnv {
        BusEnv {
            home: Some("/home/u".into()),
            machine_id: Some("abc123".into()),
            ..BusEnv::default()
        }
    }

    fn files(entries: &[(&str, &str)]) -> impl Fn(&Path) -> Option<String> {
        let map: HashMap<PathBuf, String> = entries
            .iter()
            .map(|(p, c)| (PathBuf::from(p), (*c).to_owned()))
            .collect();
        move |path| map.get(path).cloned()
    }

    #[test]
    fn ibus_address_comes_first() {
        let env = BusEnv {
            ibus_address: Some("unix:path=/run/a".into()),
            ibus_address_file: Some("/tmp/file".into()),
            ..env()
        };
        let read = files(&[("/tmp/file", "IBUS_ADDRESS=unix:path=/run/b\n")]);
        assert_eq!(find_address(&env, read).unwrap(), "unix:path=/run/a");
    }

    #[test]
    fn ibus_address_file_comes_second() {
        let env = BusEnv {
            ibus_address_file: Some("/tmp/file".into()),
            xdg_config_home: Some("/xdg".into()),
            ..env()
        };
        let read = files(&[
            (
                "/tmp/file",
                "# comment\nIBUS_ADDRESS=unix:path=/run/b\nIBUS_DAEMON_PID=7\n",
            ),
            (
                "/xdg/ibus/bus/abc123-unix-0",
                "IBUS_ADDRESS=unix:path=/run/c\n",
            ),
        ]);
        assert_eq!(find_address(&env, read).unwrap(), "unix:path=/run/b");
    }

    #[test]
    fn without_display_the_file_is_unix_0_under_xdg_config_home() {
        let env = BusEnv {
            xdg_config_home: Some("/xdg".into()),
            ..env()
        };
        assert_eq!(
            address_file(&env).unwrap(),
            PathBuf::from("/xdg/ibus/bus/abc123-unix-0")
        );
        let read = files(&[(
            "/xdg/ibus/bus/abc123-unix-0",
            "IBUS_ADDRESS=unix:path=/run/c\n",
        )]);
        assert_eq!(find_address(&env, read).unwrap(), "unix:path=/run/c");
    }

    #[test]
    fn without_xdg_config_home_the_file_is_under_home_config() {
        assert_eq!(
            address_file(&env()).unwrap(),
            PathBuf::from("/home/u/.config/ibus/bus/abc123-unix-0")
        );
        let empty_xdg = BusEnv {
            xdg_config_home: Some(String::new()),
            ..env()
        };
        assert_eq!(
            address_file(&empty_xdg).unwrap(),
            PathBuf::from("/home/u/.config/ibus/bus/abc123-unix-0")
        );
    }

    #[test]
    fn display_and_wayland_display_name_the_file() {
        let x = BusEnv {
            display: Some(":1".into()),
            ..env()
        };
        assert_eq!(display_part(&x), "unix-1");
        let remote = BusEnv {
            display: Some("host:2.0".into()),
            ..env()
        };
        assert_eq!(display_part(&remote), "host-2");
        let wayland = BusEnv {
            wayland_display: Some("wayland-0".into()),
            display: Some(":1".into()),
            ..env()
        };
        assert_eq!(display_part(&wayland), "unix-wayland-0");
        assert_eq!(display_part(&env()), "unix-0");
    }

    #[test]
    fn missing_machine_id_uses_the_libibus_fallback() {
        let env = BusEnv {
            machine_id: None,
            ..env()
        };
        assert_eq!(
            address_file(&env).unwrap(),
            PathBuf::from("/home/u/.config/ibus/bus/machine-id-unix-0")
        );
    }

    #[test]
    fn machine_id_is_read_from_etc_then_var_lib_dbus() {
        let both = files(&[
            ("/etc/machine-id", "etc-id\n"),
            ("/var/lib/dbus/machine-id", "dbus-id\n"),
        ]);
        assert_eq!(read_machine_id(both).as_deref(), Some("etc-id"));
        let only_dbus = files(&[("/var/lib/dbus/machine-id", "dbus-id\n")]);
        assert_eq!(read_machine_id(only_dbus).as_deref(), Some("dbus-id"));
        assert_eq!(read_machine_id(files(&[])), None);
    }

    #[test]
    fn errors_when_nothing_is_found() {
        assert_eq!(
            find_address(&BusEnv::default(), files(&[])),
            Err(BusAddressError::NoConfigDir)
        );
        assert_eq!(
            find_address(&env(), files(&[])),
            Err(BusAddressError::Unreadable(PathBuf::from(
                "/home/u/.config/ibus/bus/abc123-unix-0"
            )))
        );
        let read = files(&[("/home/u/.config/ibus/bus/abc123-unix-0", "# nothing\n")]);
        assert!(matches!(
            find_address(&env(), read),
            Err(BusAddressError::NoAddressLine(_))
        ));
    }

    #[test]
    fn address_line_parsing_skips_comments() {
        assert_eq!(
            parse_address_file("#IBUS_ADDRESS=no\nIBUS_ADDRESS=unix:path=/s,guid=1\r\n").as_deref(),
            Some("unix:path=/s,guid=1")
        );
        assert_eq!(parse_address_file("IBUS_DAEMON_PID=3\n"), None);
    }
}
