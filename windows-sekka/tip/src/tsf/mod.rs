// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The TSF text service: receives TSF's callbacks and maps the client's
//! decisions onto TSF
//!
//! The state lives in `RefCell`s. No borrow is held across a call into TSF,
//! because TSF may call back into the service from inside it (a synchronous
//! edit session, a terminated composition).

mod edit;
mod keys;
mod notice;

use crate::client::{Client, ClientConfig, Edit};
use crate::dll::{guard, InUse};
use crate::launch::{this_process_may_start_server, PipeConnector};
use edit::{CompositionSlot, EditSession, Op};
use std::cell::RefCell;
use std::rc::Rc;
use windows::core::{implement, IUnknown, IUnknownImpl, Interface, Ref, BOOL, GUID};
use windows::Win32::Foundation::{HWND, LPARAM, WPARAM};
use windows::Win32::UI::TextServices::{
    ITfComposition, ITfCompositionSink, ITfCompositionSink_Impl, ITfContext, ITfDocumentMgr,
    ITfEditSession, ITfKeyEventSink, ITfKeyEventSink_Impl, ITfKeystrokeMgr, ITfSource,
    ITfTextInputProcessorEx, ITfTextInputProcessorEx_Impl, ITfTextInputProcessor_Impl,
    ITfThreadFocusSink, ITfThreadFocusSink_Impl, ITfThreadMgr, ITfThreadMgrEventSink,
    ITfThreadMgrEventSink_Impl, TF_CONTEXT_EDIT_CONTEXT_FLAGS, TF_ES_ASYNCDONTCARE,
    TF_ES_READWRITE, TF_ES_SYNC,
};
use windows::Win32::UI::WindowsAndMessaging::GetForegroundWindow;

/// What the service holds while it is active on a thread
struct Active {
    thread_mgr: ITfThreadMgr,
    client_id: u32,
    /// Sink cookies on the thread manager's ITfSource
    cookies: Vec<u32>,
    key_sink: bool,
}

/// The Sekka text service, one per thread that activates it
#[implement(
    ITfTextInputProcessorEx,
    ITfThreadMgrEventSink,
    ITfThreadFocusSink,
    ITfKeyEventSink,
    ITfCompositionSink,
    Agile = false
)]
pub(crate) struct TextService {
    _in_use: InUse,
    active: RefCell<Option<Active>>,
    client: RefCell<Option<Client<PipeConnector>>>,
    composition: CompositionSlot,
}

impl TextService {
    pub(crate) fn new() -> TextService {
        TextService {
            _in_use: InUse::new(),
            active: RefCell::new(None),
            client: RefCell::new(None),
            composition: Rc::new(RefCell::new(None)),
        }
    }
}

impl TextService_Impl {
    /// Runs `f` on the client, if the service is active; the borrow ends
    /// before this returns
    fn with_client<T>(&self, f: impl FnOnce(&mut Client<PipeConnector>) -> T) -> Option<T> {
        self.client.borrow_mut().as_mut().map(f)
    }

    fn client_id(&self) -> Option<u32> {
        self.active.borrow().as_ref().map(|a| a.client_id)
    }

    /// Runs an edit session on `context`
    fn edit(
        &self,
        context: &ITfContext,
        op: Op,
        flags: TF_CONTEXT_EDIT_CONTEXT_FLAGS,
    ) -> windows::core::Result<()> {
        let Some(client_id) = self.client_id() else {
            return Ok(());
        };
        let session: ITfEditSession = EditSession {
            context: context.clone(),
            composition: self.composition.clone(),
            sink: self.to_interface::<ITfCompositionSink>(),
            op,
        }
        .into();
        // SAFETY: `context` is a live context of this thread, the session a
        // live COM object; TSF calls it before returning (synchronous) or
        // later on this thread.
        let result =
            unsafe { context.RequestEditSession(client_id, &session, flags | TF_ES_READWRITE) }?;
        result.ok()
    }

    /// Writes `edit` into `context` synchronously
    fn write(&self, context: Option<&ITfContext>, edit: Edit) -> windows::core::Result<()> {
        match context {
            Some(context) => self.edit(context, Op::Write(edit), TF_ES_SYNC),
            None => Ok(()),
        }
    }

    /// Ends the composition, leaving its text where it is, and makes the
    /// server forget the preedit
    fn finish_composition(&self) {
        let composition = self.composition.borrow().clone();
        if let Some(composition) = composition {
            // SAFETY: a live composition owned by this service.
            let context = unsafe { composition.GetRange() }.and_then(|r| unsafe { r.GetContext() });
            if let Ok(context) = context {
                let _ = self.edit(&context, Op::End, TF_ES_ASYNCDONTCARE);
            }
        }
        self.with_client(Client::reset);
    }

    /// Shows the client's pending notice, near `context`'s window
    fn show_notice(&self, context: Option<&ITfContext>) {
        let Some(Some(text)) = self.with_client(Client::take_notice) else {
            return;
        };
        notice::show(&text, owner_window(context));
    }

    /// The test stage of a key
    ///
    /// The notice is shown here too: a key the test stage passes never
    /// reaches the real stage, and with no preedit an unreachable server
    /// makes the test stage pass every key, so the user would not be told
    /// until the server is back.
    fn test_key(
        &self,
        context: Option<&ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
        is_release: bool,
    ) -> BOOL {
        let key = keys::collect(wparam, lparam, is_release);
        let eat = self.with_client(|c| c.test_key(key)).unwrap_or(false);
        self.show_notice(context);
        eat.into()
    }

    /// The real stage of a key
    fn process_key(
        &self,
        context: Option<&ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
        is_release: bool,
    ) -> windows::core::Result<BOOL> {
        let key = keys::collect(wparam, lparam, is_release);
        let action = self.with_client(|c| c.process_key(key)).unwrap_or_default();
        if let Some(edit) = action.edit {
            // A failed write must not eat the key silently: the result goes
            // back as the error of the callback.
            self.write(context, edit)?;
        }
        self.show_notice(context);
        Ok(action.eaten.into())
    }

    /// Releases every sink, the client and the popup
    fn shut_down(&self) {
        self.finish_composition();
        *self.composition.borrow_mut() = None;
        let active = self.active.borrow_mut().take();
        if let Some(active) = active {
            if active.key_sink {
                if let Ok(keystrokes) = active.thread_mgr.cast::<ITfKeystrokeMgr>() {
                    // SAFETY: unadvises the sink this service advised.
                    let _ = unsafe { keystrokes.UnadviseKeyEventSink(active.client_id) };
                }
            }
            if let Ok(source) = active.thread_mgr.cast::<ITfSource>() {
                for cookie in active.cookies {
                    // SAFETY: each cookie came from AdviseSink on this source.
                    let _ = unsafe { source.UnadviseSink(cookie) };
                }
            }
        }
        *self.client.borrow_mut() = None;
        notice::close();
    }
}

/// The window that owns the notice: the context's view, else the foreground
/// window
fn owner_window(context: Option<&ITfContext>) -> Option<HWND> {
    let from_view = context.and_then(|c| {
        // SAFETY: a live context of this thread.
        let view = unsafe { c.GetActiveView() }.ok()?;
        // SAFETY: as above.
        unsafe { view.GetWnd() }.ok()
    });
    // SAFETY: no arguments; returns null when there is none.
    let window = from_view.unwrap_or_else(|| unsafe { GetForegroundWindow() });
    (!window.is_invalid()).then_some(window)
}

impl ITfTextInputProcessor_Impl for TextService_Impl {
    fn Activate(&self, ptim: Ref<ITfThreadMgr>, tid: u32) -> windows::core::Result<()> {
        ITfTextInputProcessorEx_Impl::ActivateEx(self, ptim, tid, 0)
    }

    fn Deactivate(&self) -> windows::core::Result<()> {
        guard(|| {
            self.shut_down();
            Ok(())
        })
    }
}

impl ITfTextInputProcessorEx_Impl for TextService_Impl {
    fn ActivateEx(
        &self,
        ptim: Ref<ITfThreadMgr>,
        tid: u32,
        _dwflags: u32,
    ) -> windows::core::Result<()> {
        guard(|| {
            let thread_mgr = ptim.ok()?.clone();
            *self.active.borrow_mut() = Some(Active {
                thread_mgr: thread_mgr.clone(),
                client_id: tid,
                cookies: Vec::new(),
                key_sink: false,
            });
            let config = ClientConfig {
                may_start_server: this_process_may_start_server(),
                ..ClientConfig::default()
            };
            *self.client.borrow_mut() = Some(Client::new(PipeConnector::for_this_user(), config));

            let advised = self.advise(&thread_mgr, tid);
            if advised.is_err() {
                self.shut_down();
            }
            advised
        })
    }
}

impl TextService_Impl {
    /// Advises the thread manager, thread focus and key event sinks
    fn advise(&self, thread_mgr: &ITfThreadMgr, tid: u32) -> windows::core::Result<()> {
        let source: ITfSource = thread_mgr.cast()?;
        let unknown = self.to_interface::<IUnknown>();
        for iid in [ITfThreadMgrEventSink::IID, ITfThreadFocusSink::IID] {
            // SAFETY: `unknown` implements both sink interfaces.
            let cookie = unsafe { source.AdviseSink(&iid, &unknown) }?;
            if let Some(active) = self.active.borrow_mut().as_mut() {
                active.cookies.push(cookie);
            }
        }
        let keystrokes: ITfKeystrokeMgr = thread_mgr.cast()?;
        let sink = self.to_interface::<ITfKeyEventSink>();
        // SAFETY: `sink` is this service's key event sink, advised in the
        // foreground for this client id.
        unsafe { keystrokes.AdviseKeyEventSink(tid, &sink, true) }?;
        if let Some(active) = self.active.borrow_mut().as_mut() {
            active.key_sink = true;
        }
        Ok(())
    }
}

impl ITfThreadMgrEventSink_Impl for TextService_Impl {
    fn OnInitDocumentMgr(&self, _pdim: Ref<ITfDocumentMgr>) -> windows::core::Result<()> {
        Ok(())
    }

    fn OnUninitDocumentMgr(&self, _pdim: Ref<ITfDocumentMgr>) -> windows::core::Result<()> {
        Ok(())
    }

    fn OnSetFocus(
        &self,
        _pdimfocus: Ref<ITfDocumentMgr>,
        _pdimprevfocus: Ref<ITfDocumentMgr>,
    ) -> windows::core::Result<()> {
        guard(|| {
            // The focus moved to another document: what is left of the
            // preedit stays where it was, and the server forgets it.
            self.finish_composition();
            Ok(())
        })
    }

    fn OnPushContext(&self, _pic: Ref<ITfContext>) -> windows::core::Result<()> {
        Ok(())
    }

    fn OnPopContext(&self, _pic: Ref<ITfContext>) -> windows::core::Result<()> {
        Ok(())
    }
}

impl ITfThreadFocusSink_Impl for TextService_Impl {
    fn OnSetThreadFocus(&self) -> windows::core::Result<()> {
        Ok(())
    }

    fn OnKillThreadFocus(&self) -> windows::core::Result<()> {
        Ok(())
    }
}

impl ITfKeyEventSink_Impl for TextService_Impl {
    fn OnSetFocus(&self, fforeground: BOOL) -> windows::core::Result<()> {
        guard(|| {
            if !fforeground.as_bool() {
                self.finish_composition();
            }
            Ok(())
        })
    }

    fn OnTestKeyDown(
        &self,
        pic: Ref<ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
    ) -> windows::core::Result<BOOL> {
        guard(|| Ok(self.test_key(pic.as_ref(), wparam, lparam, false)))
    }

    fn OnTestKeyUp(
        &self,
        pic: Ref<ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
    ) -> windows::core::Result<BOOL> {
        guard(|| Ok(self.test_key(pic.as_ref(), wparam, lparam, true)))
    }

    fn OnKeyDown(
        &self,
        pic: Ref<ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
    ) -> windows::core::Result<BOOL> {
        guard(|| self.process_key(pic.as_ref(), wparam, lparam, false))
    }

    fn OnKeyUp(
        &self,
        pic: Ref<ITfContext>,
        wparam: WPARAM,
        lparam: LPARAM,
    ) -> windows::core::Result<BOOL> {
        guard(|| self.process_key(pic.as_ref(), wparam, lparam, true))
    }

    fn OnPreservedKey(
        &self,
        _pic: Ref<ITfContext>,
        _rguid: *const GUID,
    ) -> windows::core::Result<BOOL> {
        Ok(false.into())
    }
}

impl ITfCompositionSink_Impl for TextService_Impl {
    fn OnCompositionTerminated(
        &self,
        _ecwrite: u32,
        _pcomposition: Ref<ITfComposition>,
    ) -> windows::core::Result<()> {
        guard(|| {
            // The application ended the composition and keeps its text; the
            // server only forgets the preedit, and nothing is written twice.
            *self.composition.borrow_mut() = None;
            self.with_client(Client::reset);
            Ok(())
        })
    }
}
