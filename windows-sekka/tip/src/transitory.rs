// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The IMM32 compatibility layer (CUAS): how to tell its contexts apart, and
//! how the test stage answers a key in them
//!
//! A legacy IMM32 application (for example the 32-bit Notepad++) reaches the
//! TIP through CUAS (`msctfime.ime`). There, a key the test stage takes
//! (`OnTestKeyDown` returns TRUE) has its `WM_KEYDOWN` rewritten to
//! `VK_PROCESSKEY` before the real stage runs, and answering FALSE in the real
//! stage does not give the original key back: a key libsekka commits and then
//! forwards (Enter after a staged candidate) would never reach the
//! application.
//!
//! So in a CUAS context only, a key-down libsekka commits and then forwards
//! is processed in the test stage itself: the commit is written there and the
//! test stage answers FALSE, so the key reaches the application untouched.
//! Every other key, every key-up and every other context keep the usual
//! answers (TRUE for a key the server eats or commits and forwards, processed
//! in the real stage). Whether a key commits and then forwards is still
//! libsekka's verdict; nothing here decides about conversion.
//!
//! The context is told apart as Mozc does (`tip_transitory_extension.cc`):
//! the context's static flags carry [`TF_SS_TRANSITORY`], and the document
//! manager's compartment [`GUID_COMPARTMENT_EMULATED_DOCUMENTMGR`]
//! (undocumented) holds a `VT_I4` with [`EMULATED_DOCUMENT_BIT`] set. The
//! transitory flag alone is not enough: TSF-aware controls that use the
//! transitory extension (EDIT, RichEdit) carry it too.

use sekka_protocol::Verdict;

/// `TF_SS_TRANSITORY` (`TS_SS_TRANSITORY`): the context's document is a
/// short-lived one, as CUAS makes for an IMM32 application
pub const TF_SS_TRANSITORY: u32 = 0x4;

/// The compartment of a document manager that CUAS emulates
/// (`{A94C5FD2-C471-4031-9546-709C17300CB9}`, Mozc's
/// `kTsfEmulatedDocumentMgrGuid`; not documented by Microsoft)
pub const GUID_COMPARTMENT_EMULATED_DOCUMENTMGR: u128 = 0xa94c5fd2_c471_4031_9546_709c17300cb9;

/// The bit of [`GUID_COMPARTMENT_EMULATED_DOCUMENTMGR`]'s `VT_I4` value that
/// marks the document manager as CUAS's
pub const EMULATED_DOCUMENT_BIT: i32 = 0x01;

/// The value of the [`GUID_COMPARTMENT_EMULATED_DOCUMENTMGR`] compartment, as
/// the text service could read it
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CompartmentValue {
    /// No value (`VT_EMPTY`), or the compartment could not be read
    Missing,
    /// A `VT_I4`
    I4(i32),
    /// A value of another type
    Other,
}

/// Whether static flags read from the context (`ITfContext::GetStatus`) say
/// transitory; `None` when they could not be read
pub fn is_transitory(static_flags: Option<u32>) -> bool {
    static_flags.is_some_and(|flags| flags & TF_SS_TRANSITORY != 0)
}

/// Whether a context is one of CUAS's: transitory, and its document manager
/// marked as emulated
///
/// Anything that could not be read counts as "not CUAS", which keeps the
/// usual answers.
pub fn is_cuas(static_flags: Option<u32>, emulated: CompartmentValue) -> bool {
    is_transitory(static_flags)
        && matches!(emulated, CompartmentValue::I4(value) if value & EMULATED_DOCUMENT_BIT != 0)
}

/// How the test stage answers a key
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TestAnswer {
    /// FALSE: the key goes to the application; the real stage does not come
    Pass,
    /// TRUE: the real stage processes the key
    Eat,
    /// Process the key now, write its commit, then answer FALSE so the key
    /// reaches the application untouched
    ProcessNow,
}

/// The test stage's answer from the server's `verdict`, whether the context
/// is CUAS's ([`is_cuas`]) and whether the key is a release
///
/// Only a key-down that commits and then forwards, in a CUAS context, is
/// processed now; everything else answers as it always has.
pub fn test_answer(verdict: Verdict, cuas: bool, is_release: bool) -> TestAnswer {
    match verdict {
        Verdict::Pass => TestAnswer::Pass,
        Verdict::Eat => TestAnswer::Eat,
        Verdict::CommitThenForward if cuas && !is_release => TestAnswer::ProcessNow,
        Verdict::CommitThenForward => TestAnswer::Eat,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const OTHER_FLAGS: u32 = 0x2;

    #[test]
    fn cuas_needs_both_the_transitory_flag_and_the_emulated_document() {
        let both = is_cuas(
            Some(TF_SS_TRANSITORY | OTHER_FLAGS),
            CompartmentValue::I4(0x01),
        );
        assert!(both);
        assert!(is_cuas(Some(TF_SS_TRANSITORY), CompartmentValue::I4(0x03)));

        // The transitory flag alone (EDIT, RichEdit with the transitory
        // extension) is not CUAS.
        for value in [
            CompartmentValue::Missing,
            CompartmentValue::Other,
            CompartmentValue::I4(0),
            CompartmentValue::I4(0x02),
        ] {
            assert!(!is_cuas(Some(TF_SS_TRANSITORY), value), "{value:?}");
        }
        // The emulated document alone is not either.
        assert!(!is_cuas(Some(OTHER_FLAGS), CompartmentValue::I4(0x01)));
        assert!(!is_cuas(Some(0), CompartmentValue::I4(0x01)));
    }

    #[test]
    fn cuas_is_false_when_the_flags_cannot_be_read() {
        assert!(!is_cuas(None, CompartmentValue::I4(0x01)));
        assert!(!is_cuas(None, CompartmentValue::Missing));
        assert!(!is_transitory(None));
        assert!(is_transitory(Some(TF_SS_TRANSITORY)));
    }

    #[test]
    fn cuas_commit_then_forward_key_down_is_processed_now() {
        assert_eq!(
            test_answer(Verdict::CommitThenForward, true, false),
            TestAnswer::ProcessNow
        );
    }

    #[test]
    fn cuas_eat_pass_and_key_up_keep_their_answers() {
        assert_eq!(test_answer(Verdict::Eat, true, false), TestAnswer::Eat);
        assert_eq!(test_answer(Verdict::Pass, true, false), TestAnswer::Pass);
        assert_eq!(test_answer(Verdict::Eat, true, true), TestAnswer::Eat);
        assert_eq!(test_answer(Verdict::Pass, true, true), TestAnswer::Pass);
        assert_eq!(
            test_answer(Verdict::CommitThenForward, true, true),
            TestAnswer::Eat
        );
    }

    #[test]
    fn cuas_other_contexts_keep_every_answer() {
        for is_release in [false, true] {
            assert_eq!(
                test_answer(Verdict::CommitThenForward, false, is_release),
                TestAnswer::Eat
            );
            assert_eq!(
                test_answer(Verdict::Eat, false, is_release),
                TestAnswer::Eat
            );
            assert_eq!(
                test_answer(Verdict::Pass, false, is_release),
                TestAnswer::Pass
            );
        }
    }

    #[test]
    fn cuas_compartment_guid_is_mozcs() {
        assert_eq!(
            format!("{GUID_COMPARTMENT_EMULATED_DOCUMENTMGR:032x}"),
            "a94c5fd2c47140319546709c17300cb9"
        );
    }
}
