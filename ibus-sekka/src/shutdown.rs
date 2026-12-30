// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! How the engine stops: the first of the bus connection closing, SIGTERM or
//! SIGINT ends the wait, and the dictionaries are saved and closed exactly once
//!
//! The signals are received with `zruntime::signal`, whose API is safe; this
//! module holds no FFI.

use std::process::ExitCode;
use zruntime::signal::{Signal, Signals};
use zruntime::{Shared, SharedRuntime};

/// What ended the engine's wait
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stop {
    /// The IBus bus connection closed
    BusClosed,
    /// SIGTERM arrived (logout, `ibus restart`, the session manager)
    Terminated,
    /// SIGINT arrived (Ctrl-C in a terminal)
    Interrupted,
}

impl Stop {
    /// The stop a received signal stands for; `None` for a signal the engine
    /// does not listen to
    pub fn from_signal(signal: Signal) -> Option<Self> {
        match signal {
            Signal::Terminate => Some(Stop::Terminated),
            Signal::Interrupt => Some(Stop::Interrupted),
            _ => None,
        }
    }

    /// The name used in the log line
    pub fn describe(self) -> &'static str {
        match self {
            Stop::BusClosed => "the IBus bus connection closed",
            Stop::Terminated => "received SIGTERM",
            Stop::Interrupted => "received SIGINT",
        }
    }
}

/// Listens for SIGTERM and SIGINT on `runtime`; an error when they cannot be
/// listened to
///
/// Dropping the result gives the signals back to the OS, whose default is to
/// end the process at once. Keep it until the dictionaries are saved, so that
/// a second signal does not cut the save short.
pub fn listen(runtime: &SharedRuntime) -> std::io::Result<Signals<Shared>> {
    Signals::new(runtime, [Signal::Terminate, Signal::Interrupt])
}

/// Waits for the next SIGTERM or SIGINT from `signals`; never returns when
/// `signals` is `None` or can no longer be waited on
///
/// When waiting fails, `signals` becomes `None`, which gives the signals back
/// to the OS: they then end the process, rather than being taken and ignored.
pub async fn next_signal(signals: &mut Option<Signals<Shared>>) -> Stop {
    while let Some(listening) = signals {
        match listening.recv().await {
            Ok(signal) => {
                if let Some(stop) = Stop::from_signal(signal) {
                    return stop;
                }
            }
            Err(e) => {
                eprintln!(
                    "ibus-engine-sekka: warning: cannot wait for SIGTERM and SIGINT ({})",
                    e.kind()
                );
                *signals = None;
            }
        }
    }
    std::future::pending().await
}

/// Runs the closing of the dictionaries once, on the first stop it is told of
///
/// Later stops (the bus closing after a signal, a signal after the bus
/// closed, a second signal) close nothing.
pub struct Shutdown<F: FnOnce() -> bool> {
    close: Option<F>,
}

impl<F: FnOnce() -> bool> Shutdown<F> {
    /// A shutdown that runs `close` (which saves and closes the dictionaries
    /// and tells whether the save succeeded) on the first stop
    pub fn new(close: F) -> Self {
        Shutdown { close: Some(close) }
    }

    /// Tells of `stop`; whether the save succeeded when this call ran the
    /// closing, `None` when an earlier stop already ran it
    pub fn stop(&mut self, _stop: Stop) -> Option<bool> {
        self.close.take().map(|close| close())
    }
}

/// The exit code for the engine stopped by `stop`; `bus_ok` is whether the
/// bus connection worked until then
///
/// A signal is an asked-for stop and always exits with 0.
pub fn exit_code(stop: Stop, bus_ok: bool) -> ExitCode {
    exit_status(stop, bus_ok).into()
}

/// The numeric exit status behind `exit_code`
fn exit_status(stop: Stop, bus_ok: bool) -> u8 {
    match stop {
        Stop::Terminated | Stop::Interrupted => 0,
        Stop::BusClosed if bus_ok => 0,
        Stop::BusClosed => 1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    /// A shutdown whose closing counts its runs in `count`
    fn counted(count: &Cell<u32>) -> Shutdown<impl FnOnce() -> bool + '_> {
        Shutdown::new(move || {
            count.set(count.get() + 1);
            true
        })
    }

    #[test]
    fn signal_then_bus_closed_closes_once() {
        let count = Cell::new(0);
        let mut shutdown = counted(&count);
        assert_eq!(shutdown.stop(Stop::Terminated), Some(true));
        assert_eq!(shutdown.stop(Stop::BusClosed), None);
        assert_eq!(count.get(), 1);
        assert_eq!(exit_status(Stop::Terminated, true), 0);
    }

    #[test]
    fn bus_closed_then_signal_closes_once() {
        let count = Cell::new(0);
        let mut shutdown = counted(&count);
        assert_eq!(shutdown.stop(Stop::BusClosed), Some(true));
        assert_eq!(shutdown.stop(Stop::Terminated), None);
        assert_eq!(shutdown.stop(Stop::Interrupted), None);
        assert_eq!(count.get(), 1);
    }

    #[test]
    fn two_signals_close_once() {
        let count = Cell::new(0);
        let mut shutdown = counted(&count);
        assert_eq!(shutdown.stop(Stop::Interrupted), Some(true));
        assert_eq!(shutdown.stop(Stop::Interrupted), None);
        assert_eq!(shutdown.stop(Stop::Terminated), None);
        assert_eq!(count.get(), 1);
        assert_eq!(exit_status(Stop::Interrupted, true), 0);
    }

    #[test]
    fn nothing_closes_before_a_stop() {
        let count = Cell::new(0);
        let _shutdown = counted(&count);
        assert_eq!(count.get(), 0);
    }

    #[test]
    fn a_failed_save_is_reported() {
        let mut shutdown = Shutdown::new(|| false);
        assert_eq!(shutdown.stop(Stop::Terminated), Some(false));
        assert_eq!(shutdown.stop(Stop::BusClosed), None);
    }

    #[test]
    fn signals_exit_with_zero_even_after_a_bus_error() {
        assert_eq!(exit_status(Stop::Terminated, true), 0);
        assert_eq!(exit_status(Stop::Interrupted, true), 0);
        assert_eq!(exit_status(Stop::Terminated, false), 0);
        assert_eq!(exit_status(Stop::Interrupted, false), 0);
        assert_eq!(exit_status(Stop::BusClosed, true), 0);
        assert_eq!(exit_status(Stop::BusClosed, false), 1);
    }

    #[test]
    fn only_term_and_int_are_stops() {
        assert_eq!(Stop::from_signal(Signal::Terminate), Some(Stop::Terminated));
        assert_eq!(
            Stop::from_signal(Signal::Interrupt),
            Some(Stop::Interrupted)
        );
        assert_eq!(Stop::from_signal(Signal::Hangup), None);
    }

    #[test]
    fn a_signal_ends_the_wait() {
        let runtime = SharedRuntime::current().expect("a runtime");
        let mut signals = Some(listen(&runtime).expect("listen for SIGTERM and SIGINT"));
        // The signal is raised through the standard library's safe process
        // API: the test sends SIGINT to its own process with `kill`.
        let status = std::process::Command::new("kill")
            .args(["-INT", &std::process::id().to_string()])
            .status()
            .expect("run kill");
        assert!(status.success());
        let stop = runtime.block_on(next_signal(&mut signals));
        assert_eq!(stop, Stop::Interrupted);
    }
}
