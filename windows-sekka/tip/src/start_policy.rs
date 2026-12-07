// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! When a TIP may start the dictionary server
//!
//! The server holds the user's dictionary, so it must run as the user at
//! medium integrity. A TIP in an application run as administrator (high
//! integrity) would start an elevated server; a TIP inside an AppContainer or
//! at low integrity would start a server confined like itself (its child
//! inherits the container at low integrity). Only a medium-integrity TIP
//! outside any AppContainer starts it; the others wait for one to.

use std::time::{Duration, Instant};

/// The lowest integrity RID of the medium level (`SECURITY_MANDATORY_MEDIUM_RID`)
pub const MEDIUM_RID: u32 = 0x2000;

/// The lowest integrity RID of the high level (`SECURITY_MANDATORY_HIGH_RID`)
pub const HIGH_RID: u32 = 0x3000;

/// How often one TIP may start the server at most
pub const START_INTERVAL: Duration = Duration::from_secs(5);

/// Whether a TIP whose token has the integrity RID `integrity_rid` and is (or
/// is not) inside an AppContainer may start the server
pub fn may_start_server(integrity_rid: u32, is_app_container: bool) -> bool {
    !is_app_container && (MEDIUM_RID..HIGH_RID).contains(&integrity_rid)
}

/// Keeps one TIP from starting the server more often than once per interval
#[derive(Debug, Clone)]
pub struct StartThrottle {
    interval: Duration,
    last: Option<Instant>,
}

impl StartThrottle {
    /// A throttle that allows one start per `interval`
    pub fn new(interval: Duration) -> StartThrottle {
        StartThrottle {
            interval,
            last: None,
        }
    }

    /// Whether a start is allowed at `now`; when it is, `now` counts as the
    /// last start
    pub fn try_start(&mut self, now: Instant) -> bool {
        let allowed = match self.last {
            Some(last) => now.saturating_duration_since(last) >= self.interval,
            None => true,
        };
        if allowed {
            self.last = Some(now);
        }
        allowed
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const UNTRUSTED: u32 = 0x0000;
    const LOW: u32 = 0x1000;
    const MEDIUM_PLUS: u32 = 0x2100;
    const SYSTEM: u32 = 0x4000;
    const PROTECTED: u32 = 0x5000;

    #[test]
    fn e11_a_medium_tip_starts_the_server() {
        assert!(may_start_server(MEDIUM_RID, false));
        assert!(may_start_server(MEDIUM_PLUS, false));
        assert!(may_start_server(HIGH_RID - 1, false));
    }

    #[test]
    fn e11_a_high_tip_run_as_administrator_does_not() {
        assert!(!may_start_server(HIGH_RID, false));
        assert!(!may_start_server(HIGH_RID + 0x100, false));
    }

    #[test]
    fn e11_low_system_and_untrusted_tips_do_not() {
        for rid in [UNTRUSTED, LOW, MEDIUM_RID - 1, SYSTEM, PROTECTED] {
            assert!(!may_start_server(rid, false), "{rid:#x}");
        }
    }

    #[test]
    fn e11_an_app_container_tip_does_not_at_any_level() {
        for rid in [LOW, MEDIUM_RID, MEDIUM_PLUS, HIGH_RID, SYSTEM] {
            assert!(!may_start_server(rid, true), "{rid:#x}");
        }
    }

    #[test]
    fn e11_one_start_per_interval() {
        let mut throttle = StartThrottle::new(START_INTERVAL);
        let t0 = Instant::now();
        assert!(throttle.try_start(t0));
        assert!(!throttle.try_start(t0));
        assert!(!throttle.try_start(t0 + Duration::from_millis(4_999)));
        assert!(throttle.try_start(t0 + START_INTERVAL));
        assert!(!throttle.try_start(t0 + START_INTERVAL + Duration::from_secs(1)));
    }
}
