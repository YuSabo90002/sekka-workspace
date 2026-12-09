// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The edit session that writes into the document: commit, then the preedit
//! as a composition with the cursor in it; and where the composition is on
//! the screen, for the candidate window

use crate::client::Edit;
use crate::dll::guard;
use crate::placement::Rect;
use std::cell::{Cell, RefCell};
use std::mem::ManuallyDrop;
use std::rc::Rc;
use windows::core::{implement, Interface, BOOL};
use windows::Win32::Foundation::RECT;
use windows::Win32::UI::TextServices::{
    ITfComposition, ITfCompositionSink, ITfContext, ITfContextComposition, ITfEditSession,
    ITfEditSession_Impl, ITfInsertAtSelection, ITfRange, INSERT_TEXT_AT_SELECTION_FLAGS,
    TF_AE_NONE, TF_ANCHOR_END, TF_ANCHOR_START, TF_IAS_QUERYONLY, TF_SELECTION, TF_SELECTIONSTYLE,
};

/// The composition the text service owns, if any (shared with the service)
pub(crate) type CompositionSlot = Rc<RefCell<Option<ITfComposition>>>;

/// Where a session puts the composition's screen rectangle: `None` when there
/// is no composition, the application has no layout yet (`TS_E_NOLAYOUT`),
/// the session cannot read (`TF_E_NOLOCK`) or the rectangle is all zero
pub(crate) type AnchorSlot = Rc<Cell<Option<Rect>>>;

/// What an edit session does
pub(crate) enum Op {
    /// Commit, then show the preedit (or end the composition when it is empty)
    Write(Edit),
    /// End the composition and leave its text in the document as it is
    End,
    /// Change nothing; only measure the composition (with `anchor`)
    Locate,
}

/// One edit session on one context
#[implement(ITfEditSession, Agile = false)]
pub(crate) struct EditSession {
    pub(crate) context: ITfContext,
    pub(crate) composition: CompositionSlot,
    pub(crate) sink: ITfCompositionSink,
    pub(crate) op: Op,
    /// When set, the composition's screen rectangle after `op`
    pub(crate) anchor: Option<AnchorSlot>,
}

impl ITfEditSession_Impl for EditSession_Impl {
    fn DoEditSession(&self, ec: u32) -> windows::core::Result<()> {
        guard(|| {
            // The composition is taken out for the session and put back after
            // it, so no borrow is held while TSF runs.
            let mut current = self.composition.borrow_mut().take();
            let result = match &self.op {
                Op::Write(edit) => self.write(ec, edit, &mut current),
                Op::End => end(ec, current.take()),
                Op::Locate => Ok(()),
            };
            if let Some(anchor) = &self.anchor {
                let measured = match (&result, &current) {
                    (Ok(()), Some(composition)) => self.measure(ec, composition),
                    _ => None,
                };
                anchor.set(measured);
            }
            *self.composition.borrow_mut() = current;
            result
        })
    }
}

impl EditSession_Impl {
    fn write(
        &self,
        ec: u32,
        edit: &Edit,
        current: &mut Option<ITfComposition>,
    ) -> windows::core::Result<()> {
        if !edit.commit.is_empty() {
            let text = wide(&edit.commit);
            let range = match current.take() {
                Some(composition) => {
                    // SAFETY: a live composition of this context, in a
                    // read-write session `ec`.
                    let range = unsafe { composition.GetRange() }?;
                    // SAFETY: as above; `text` outlives the call.
                    unsafe { range.SetText(ec, 0, &text) }?;
                    // SAFETY: as above.
                    unsafe { composition.EndComposition(ec) }?;
                    range
                }
                None => {
                    let insert: ITfInsertAtSelection = self.context.cast()?;
                    // SAFETY: a read-write session `ec`; `text` outlives the call.
                    unsafe {
                        insert.InsertTextAtSelection(ec, INSERT_TEXT_AT_SELECTION_FLAGS(0), &text)
                    }?
                }
            };
            self.place_cursor(ec, &range, TF_ANCHOR_END, None)?;
        }

        if edit.preedit.is_empty() {
            if let Some(composition) = current.take() {
                // SAFETY: a live composition, in a read-write session `ec`.
                let range = unsafe { composition.GetRange() }?;
                // SAFETY: as above; clears the preedit text.
                unsafe { range.SetText(ec, 0, &[]) }?;
                // SAFETY: as above.
                unsafe { composition.EndComposition(ec) }?;
            }
            return Ok(());
        }

        let composition = match current.take() {
            Some(composition) => composition,
            None => self.start(ec)?,
        };
        // Put it back first, so an error below still leaves it owned.
        *current = Some(composition.clone());
        // SAFETY: a live composition, in a read-write session `ec`.
        let range = unsafe { composition.GetRange() }?;
        // SAFETY: as above; the text outlives the call.
        unsafe { range.SetText(ec, 0, &wide(&edit.preedit)) }?;
        self.place_cursor(ec, &range, TF_ANCHOR_START, Some(edit.cursor))
    }

    /// The screen rectangle of `composition`'s text, from the active view
    /// (`ITfContextView::GetTextExt`)
    fn measure(&self, ec: u32, composition: &ITfComposition) -> Option<Rect> {
        // SAFETY: a live composition of this context, in session `ec`.
        let range = unsafe { composition.GetRange() }.ok()?;
        // SAFETY: a live context of this thread.
        let view = unsafe { self.context.GetActiveView() }.ok()?;
        let mut rect = RECT::default();
        let mut clipped = BOOL(0);
        // SAFETY: `range` belongs to this context; both out pointers are
        // valid. TS_E_NOLAYOUT and TF_E_NOLOCK come back as errors.
        unsafe { view.GetTextExt(ec, &range, &mut rect, &mut clipped) }.ok()?;
        let rect = Rect {
            left: rect.left,
            top: rect.top,
            right: rect.right,
            bottom: rect.bottom,
        };
        (!rect.is_zero()).then_some(rect)
    }

    /// Starts a composition at the selection
    fn start(&self, ec: u32) -> windows::core::Result<ITfComposition> {
        let insert: ITfInsertAtSelection = self.context.cast()?;
        // SAFETY: a read-write session `ec`; QUERYONLY inserts nothing and
        // returns the selection's range.
        let range = unsafe { insert.InsertTextAtSelection(ec, TF_IAS_QUERYONLY, &[]) }?;
        let composing: ITfContextComposition = self.context.cast()?;
        // SAFETY: as above; the sink is the text service's.
        unsafe { composing.StartComposition(ec, &range, &self.sink) }
    }

    /// Puts an empty selection in `range`: at its end, or `offset` units after
    /// its start
    fn place_cursor(
        &self,
        ec: u32,
        range: &ITfRange,
        anchor: windows::Win32::UI::TextServices::TfAnchor,
        offset: Option<u32>,
    ) -> windows::core::Result<()> {
        // SAFETY: `range` belongs to this context; read-write session `ec`.
        let cursor = unsafe { range.Clone() }?;
        // SAFETY: as above.
        unsafe { cursor.Collapse(ec, anchor) }?;
        if let Some(offset) = offset.filter(|o| *o > 0) {
            let count = i32::try_from(offset).unwrap_or(i32::MAX);
            let mut moved = 0;
            // SAFETY: as above; no halt condition. The end moves first so the
            // start never passes it.
            unsafe {
                cursor.ShiftEnd(ec, count, &mut moved, std::ptr::null())?;
                cursor.ShiftStart(ec, count, &mut moved, std::ptr::null())?;
            }
        }
        let selection = TF_SELECTION {
            range: ManuallyDrop::new(Some(cursor)),
            style: TF_SELECTIONSTYLE {
                ase: TF_AE_NONE,
                fInterimChar: BOOL(0),
            },
        };
        // SAFETY: as above; the selection is read during the call.
        let result = unsafe {
            self.context
                .SetSelection(ec, std::slice::from_ref(&selection))
        };
        // TF_SELECTION does not drop its range; release it here.
        drop(ManuallyDrop::into_inner(selection.range));
        result
    }
}

/// Ends `composition`, keeping its text
fn end(ec: u32, composition: Option<ITfComposition>) -> windows::core::Result<()> {
    match composition {
        // SAFETY: a live composition, in a read-write session `ec`.
        Some(composition) => unsafe { composition.EndComposition(ec) },
        None => Ok(()),
    }
}

/// `text` as UTF-16, without a terminator (TSF takes lengths)
fn wide(text: &str) -> Vec<u16> {
    text.encode_utf16().collect()
}
