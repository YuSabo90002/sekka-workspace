// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! The Windows side of the test host: the scratch dictionary, the server,
//! and the TSF thread manager the keys go through

mod store;

use crate::script::{
    key_lparam, run_line, script, summary_line, RunOutcome, Stroke, EXPECTED, RUNS,
};
use sekka::dictionary::dict_format::write_dict;
use sekka::dictionary::DictEntry;
use sekka_protocol::{
    current_user_sid, Endpoint, PipeClient, Request, Response, Transport, PROTOCOL_VERSION,
};
use sekka_tip::launch::{launch_server, LaunchedServer};
use sekka_tip::{CLSID_TEXT_SERVICE, GUID_PROFILE, LANGID_JAPANESE};
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::rc::Rc;
use std::time::{Duration, Instant};
use store::Document;
use windows::core::{w, Interface};
use windows::Win32::Foundation::{HWND, LPARAM, WPARAM};
use windows::Win32::System::Com::{
    CoCreateInstance, CoInitializeEx, CoUninitialize, CLSCTX_INPROC_SERVER,
    COINIT_APARTMENTTHREADED,
};
use windows::Win32::UI::Input::KeyboardAndMouse::{
    GetKeyboardState, MapVirtualKeyW, SetKeyboardState, HKL, MAPVK_VK_TO_VSC, VK_CONTROL,
    VK_LCONTROL, VK_LSHIFT, VK_SHIFT,
};
use windows::Win32::UI::TextServices::{
    CLSID_TF_InputProcessorProfiles, CLSID_TF_ThreadMgr, ITfContext, ITfContextComposition,
    ITfInputProcessorProfileMgr, ITfKeystrokeMgr, ITfThreadMgr, GUID_TFCAT_TIP_KEYBOARD,
    TF_INPUTPROCESSORPROFILE, TF_IPPMF_FORPROCESS, TF_POPF_ALL, TF_PROFILETYPE_INPUTPROCESSOR,
};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DestroyWindow, DispatchMessageW, PeekMessageW, TranslateMessage, MSG,
    PM_REMOVE, WINDOW_EX_STYLE, WS_OVERLAPPEDWINDOW,
};

/// How long the server may take to answer its first Hello
const SERVER_START: Duration = Duration::from_secs(15);

/// How long one Hello may take
const CALL_TIMEOUT: Duration = Duration::from_secs(2);

pub fn main() -> ExitCode {
    let scratch = Scratch::new();
    let outcomes = match scratch.and_then(|s| start_server(&s).map(|server| (s, server))) {
        Ok((_scratch, server)) => {
            let outcomes = run_all();
            server.terminate();
            outcomes
        }
        Err(reason) => {
            let outcome: RunOutcome = Err(format!("setup: {reason}"));
            (1..=RUNS)
                .map(|n| {
                    println!("{}", run_line(n, &outcome));
                    outcome.clone()
                })
                .collect()
        }
    };
    println!("{}", summary_line(&outcomes));
    if outcomes.iter().all(Result::is_ok) {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    }
}

/// A scratch folder with the test master dictionary, removed on drop
struct Scratch {
    dir: PathBuf,
}

impl Scratch {
    fn new() -> Result<Scratch, String> {
        let dir = std::env::temp_dir().join(format!("sekka-tsf-testhost-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).map_err(|e| format!("create {}: {e}", dir.display()))?;
        let scratch = Scratch { dir };
        write_master_dict(&scratch.master_dict())?;
        Ok(scratch)
    }

    fn master_dict(&self) -> PathBuf {
        self.dir.join("master-dict.db")
    }

    fn user_dict(&self) -> PathBuf {
        self.dir.join("user").join("user-dict.db")
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

/// The headwords `Kanji` + Ctrl-J needs (as in the server's tests)
fn write_master_dict(path: &Path) -> Result<(), String> {
    let words = |list: &[&str]| list.iter().map(|w| DictEntry::new(*w)).collect::<Vec<_>>();
    let mut entries = BTreeMap::new();
    entries.insert("かんじ".to_string(), words(&["漢字", "感じ", "幹事"]));
    entries.insert("かんj".to_string(), words(&["感"]));
    write_dict(path, &entries).map_err(|e| format!("write the master dictionary: {e}"))
}

/// Starts `sekka-server.exe` from this exe's folder on this user's endpoint
/// and waits until it answers Hello without a notice
fn start_server(scratch: &Scratch) -> Result<LaunchedServer, String> {
    let exe = std::env::current_exe()
        .map_err(|e| format!("current_exe: {e}"))?
        .with_file_name("sekka-server.exe");
    if !exe.is_file() {
        return Err(format!("{} is missing", exe.display()));
    }
    let sid = current_user_sid().map_err(|e| format!("the user's SID: {e}"))?;
    let endpoint = Endpoint::for_user(&sid, None);
    let master = scratch.master_dict().to_string_lossy().into_owned();
    let user = scratch.user_dict().to_string_lossy().into_owned();
    let args = ["--master-dict", &master, "--user-dict", &user];
    let server = launch_server(&exe, &args).map_err(|e| format!("start the server: {e}"))?;

    let deadline = Instant::now() + SERVER_START;
    loop {
        if let Some(code) = server.wait_exit(Duration::ZERO) {
            return Err(format!(
                "the server exited with {code} (is another Sekka server running for this user?)"
            ));
        }
        match hello(&endpoint) {
            Ok(None) => return Ok(server),
            Ok(Some(notice)) => {
                server.terminate();
                return Err(format!("the server reports a problem: {notice}"));
            }
            Err(_) if Instant::now() < deadline => std::thread::sleep(Duration::from_millis(100)),
            Err(e) => {
                server.terminate();
                return Err(format!("the server did not answer: {e}"));
            }
        }
    }
}

/// Says Hello; the server's notice, if it has one
fn hello(endpoint: &Endpoint) -> Result<Option<String>, String> {
    let mut client = PipeClient::connect(endpoint, CALL_TIMEOUT).map_err(|e| e.to_string())?;
    let request = Request::Hello {
        version: PROTOCOL_VERSION,
    };
    match client.call(&request, CALL_TIMEOUT) {
        Ok(Response::Hello { version, notice }) if version == PROTOCOL_VERSION => Ok(notice),
        Ok(other) => Err(format!("unexpected answer to Hello: {other:?}")),
        Err(e) => Err(e.to_string()),
    }
}

/// Runs the script [`RUNS`] times on a COM apartment of this thread and
/// prints each run's line as it ends
fn run_all() -> Vec<RunOutcome> {
    // SAFETY: initialises COM on this thread as a single-threaded apartment,
    // which TSF needs; balanced by CoUninitialize below.
    let init = unsafe { CoInitializeEx(None, COINIT_APARTMENTTHREADED) };
    if let Err(e) = init.ok() {
        failed_runs(&format!("setup: CoInitializeEx: {e}"))
    } else {
        // Every COM object is released inside this block, before CoUninitialize.
        let outcomes = match Tsf::start() {
            Ok(tsf) => {
                let outcomes = (1..=RUNS)
                    .map(|n| {
                        let outcome = tsf.run();
                        println!("{}", run_line(n, &outcome));
                        outcome
                    })
                    .collect();
                tsf.stop();
                outcomes
            }
            Err(reason) => failed_runs(&format!("setup: {reason}")),
        };
        // SAFETY: balances the successful CoInitializeEx above.
        unsafe { CoUninitialize() };
        outcomes
    }
}

/// Every run failed for `reason`; prints their lines
fn failed_runs(reason: &str) -> Vec<RunOutcome> {
    (1..=RUNS)
        .map(|n| {
            let outcome: RunOutcome = Err(reason.to_string());
            println!("{}", run_line(n, &outcome));
            outcome
        })
        .collect()
}

/// Adds what was being done to a COM error
fn ctx<T>(result: windows::core::Result<T>, what: &str) -> Result<T, String> {
    result.map_err(|e| format!("{what}: {e}"))
}

/// This thread's TSF thread manager with the Sekka profile active
struct Tsf {
    thread_mgr: ITfThreadMgr,
    client_id: u32,
    keystrokes: ITfKeystrokeMgr,
    window: HWND,
}

impl Tsf {
    /// Activates TSF on this thread and the Sekka profile for this process
    fn start() -> Result<Tsf, String> {
        // SAFETY: creates a hidden window of the system STATIC class, owned by
        // this thread; destroyed in `stop`.
        let window = ctx(
            unsafe {
                CreateWindowExW(
                    WINDOW_EX_STYLE(0),
                    w!("STATIC"),
                    w!("sekka-tsf-testhost"),
                    WS_OVERLAPPEDWINDOW,
                    0,
                    0,
                    320,
                    120,
                    None,
                    None,
                    None,
                    None,
                )
            },
            "CreateWindowExW",
        )?;
        // SAFETY: creates TSF's thread manager in this (initialised) apartment.
        let thread_mgr: ITfThreadMgr = ctx(
            unsafe { CoCreateInstance(&CLSID_TF_ThreadMgr, None, CLSCTX_INPROC_SERVER) },
            "create the thread manager",
        )?;
        // SAFETY: activates the thread manager this thread just created.
        let client_id = ctx(unsafe { thread_mgr.Activate() }, "ITfThreadMgr::Activate")?;
        let keystrokes: ITfKeystrokeMgr = ctx(thread_mgr.cast(), "ITfKeystrokeMgr")?;
        let tsf = Tsf {
            thread_mgr,
            client_id,
            keystrokes,
            window,
        };
        if let Err(reason) = tsf.activate_profile() {
            tsf.stop();
            return Err(reason);
        }
        Ok(tsf)
    }

    /// Makes Sekka the active keyboard profile of this process
    fn activate_profile(&self) -> Result<(), String> {
        // SAFETY: creates TSF's profile manager in this apartment.
        let profiles: ITfInputProcessorProfileMgr = ctx(
            unsafe {
                CoCreateInstance(&CLSID_TF_InputProcessorProfiles, None, CLSCTX_INPROC_SERVER)
            },
            "create the profile manager",
        )?;
        // SAFETY: the GUIDs are constants that outlive the call.
        ctx(
            unsafe {
                profiles.ActivateProfile(
                    TF_PROFILETYPE_INPUTPROCESSOR,
                    LANGID_JAPANESE,
                    &CLSID_TEXT_SERVICE,
                    &GUID_PROFILE,
                    HKL::default(),
                    TF_IPPMF_FORPROCESS,
                )
            },
            "ActivateProfile (is sekka_tip.dll registered?)",
        )?;
        let mut active = TF_INPUTPROCESSORPROFILE::default();
        // SAFETY: `active` is a valid out pointer for the call.
        ctx(
            unsafe { profiles.GetActiveProfile(&GUID_TFCAT_TIP_KEYBOARD, &mut active) },
            "GetActiveProfile",
        )?;
        if active.clsid != CLSID_TEXT_SERVICE || active.guidProfile != GUID_PROFILE {
            return Err(format!(
                "the active keyboard profile is {:?}, not Sekka",
                active.clsid
            ));
        }
        Ok(())
    }

    /// Deactivates TSF on this thread and destroys the window
    fn stop(self) {
        // SAFETY: deactivates the thread manager `start` activated.
        let _ = unsafe { self.thread_mgr.Deactivate() };
        // SAFETY: the window `start` created on this thread.
        let _ = unsafe { DestroyWindow(self.window) };
    }

    /// One run: a fresh document gets the focus, the script is typed into it,
    /// and the document is checked
    fn run(&self) -> RunOutcome {
        let doc = Rc::new(RefCell::new(Document::default()));
        let store = store::text_store(&doc, self.window);
        // SAFETY: the thread manager is active on this thread.
        let doc_mgr = ctx(
            unsafe { self.thread_mgr.CreateDocumentMgr() },
            "CreateDocumentMgr",
        )?;
        let mut context: Option<ITfContext> = None;
        let mut edit_cookie = 0u32;
        // SAFETY: `store` is a live text store; the out pointers are valid.
        ctx(
            unsafe {
                doc_mgr.CreateContext(self.client_id, 0, &store, &mut context, &mut edit_cookie)
            },
            "CreateContext",
        )?;
        let context = context.ok_or("CreateContext gave no context")?;
        // SAFETY: pushes the context just created onto its document manager.
        ctx(unsafe { doc_mgr.Push(&context) }, "ITfDocumentMgr::Push")?;
        // SAFETY: focuses the document manager of this thread manager.
        let typed = ctx(unsafe { self.thread_mgr.SetFocus(&doc_mgr) }, "SetFocus")
            .and_then(|()| self.type_script(&doc, &context));
        // SAFETY: pops the context pushed above.
        let _ = unsafe { doc_mgr.Pop(TF_POPF_ALL) };
        pump();
        // Breaks the cycle between the store and TSF's sink.
        doc.borrow_mut().sink = None;
        typed
    }

    /// Types the script and checks the preedit after Ctrl-J and the
    /// document after Enter
    fn type_script(&self, doc: &Rc<RefCell<Document>>, context: &ITfContext) -> RunOutcome {
        for stroke in script() {
            let forwarded = self.send(stroke)?;
            if stroke.is_enter() {
                if !forwarded {
                    return Err("Enter did not go on to the application after the commit".into());
                }
            } else if forwarded {
                return Err(format!(
                    "{} went to the application instead of the TIP (no answer from the server?)",
                    stroke.name()
                ));
            }
            if stroke.ctrl {
                let text = doc.borrow().text();
                if text != EXPECTED {
                    return Err(format!(
                        "the document after Ctrl-J is {text:?}, not {EXPECTED:?}"
                    ));
                }
                if !has_composition(context)? {
                    return Err("no composition is open after Ctrl-J".into());
                }
            }
        }
        let text = doc.borrow().text();
        if text != EXPECTED {
            return Err(format!(
                "the document after Enter is {text:?}, not {EXPECTED:?}"
            ));
        }
        if has_composition(context)? {
            return Err("the composition is still open after Enter".into());
        }
        Ok(())
    }

    /// Sends one press and release the way an application's message loop
    /// does: the test stage first, the real stage only when the test stage
    /// says the TIP wants the key. Returns whether the press went on to the
    /// application.
    fn send(&self, stroke: Stroke) -> Result<bool, String> {
        // SAFETY: a pure lookup in the current keyboard layout.
        let scan = unsafe { MapVirtualKeyW(u32::from(stroke.vk), MAPVK_VK_TO_VSC) };
        let wparam = WPARAM(usize::from(stroke.vk));
        set_modifiers(stroke.shift, stroke.ctrl)?;

        let down = LPARAM(key_lparam(scan, false));
        // SAFETY: the keystroke manager of the active thread manager.
        let wanted = ctx(
            unsafe { self.keystrokes.TestKeyDown(wparam, down) },
            "TestKeyDown",
        )?;
        let eaten = if wanted.as_bool() {
            // SAFETY: as above.
            ctx(unsafe { self.keystrokes.KeyDown(wparam, down) }, "KeyDown")?.as_bool()
        } else {
            false
        };
        pump();

        let up = LPARAM(key_lparam(scan, true));
        // SAFETY: as above.
        let wanted = ctx(
            unsafe { self.keystrokes.TestKeyUp(wparam, up) },
            "TestKeyUp",
        )?;
        if wanted.as_bool() {
            // SAFETY: as above.
            let _ = ctx(unsafe { self.keystrokes.KeyUp(wparam, up) }, "KeyUp")?;
        }
        pump();

        set_modifiers(false, false)?;
        Ok(!eaten)
    }
}

/// Sets this thread's Shift and Ctrl state, which the TIP reads with
/// GetKeyboardState and ToUnicodeEx
fn set_modifiers(shift: bool, ctrl: bool) -> Result<(), String> {
    let mut state = [0u8; 256];
    // SAFETY: `state` is the 256-byte buffer the call fills.
    ctx(unsafe { GetKeyboardState(&mut state) }, "GetKeyboardState")?;
    let flag = |down: bool| if down { 0x80 } else { 0 };
    for key in [VK_SHIFT, VK_LSHIFT] {
        state[usize::from(key.0)] = flag(shift);
    }
    for key in [VK_CONTROL, VK_LCONTROL] {
        state[usize::from(key.0)] = flag(ctrl);
    }
    // SAFETY: `state` is a 256-byte keyboard state for this thread.
    ctx(unsafe { SetKeyboardState(&state) }, "SetKeyboardState")
}

/// Whether `context` has an open composition
fn has_composition(context: &ITfContext) -> Result<bool, String> {
    let compositions: ITfContextComposition = ctx(context.cast(), "ITfContextComposition")?;
    // SAFETY: a live context of this thread.
    let views = ctx(
        unsafe { compositions.EnumCompositions() },
        "EnumCompositions",
    )?;
    let mut first = [None];
    let mut fetched = 0u32;
    // SAFETY: `first` and `fetched` are valid for the call.
    ctx(unsafe { views.Next(&mut first, &mut fetched) }, "Next")?;
    Ok(fetched > 0)
}

/// Dispatches the messages waiting for this thread (TSF and the TIP may post
/// some)
fn pump() {
    let mut msg = MSG::default();
    // SAFETY: `msg` is a valid out pointer; the messages belong to this thread.
    while unsafe { PeekMessageW(&mut msg, None, 0, 0, PM_REMOVE) }.as_bool() {
        // SAFETY: `msg` was just filled by PeekMessageW.
        unsafe {
            let _ = TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    }
}
