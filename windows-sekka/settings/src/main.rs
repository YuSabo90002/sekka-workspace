// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `sekka-settings.exe`: the Sekka settings dialog
//!
//! The dialog is a template in `settings.rc` (id [`IDD_SETTINGS`]), embedded
//! by the build script and shown with `DialogBoxParamW`. The save and close
//! buttons, and the close box, end the dialog. This program writes nothing
//! anywhere.

// A GUI program: no console window opens when it is started by double-click.
#![cfg_attr(windows, windows_subsystem = "windows")]

use std::process::ExitCode;

/// The resource id of the settings dialog template in `settings.rc`.
// On other platforms there is no dialog to show.
#[cfg_attr(not(windows), allow(dead_code))]
const IDD_SETTINGS: u16 = 100;

#[cfg(windows)]
mod dialog {
    use std::panic::{catch_unwind, AssertUnwindSafe};
    use std::process::ExitCode;

    use windows::core::{w, PCWSTR};
    use windows::Win32::Foundation::{HINSTANCE, HWND, LPARAM, WPARAM};
    use windows::Win32::System::LibraryLoader::GetModuleHandleW;
    use windows::Win32::UI::WindowsAndMessaging::{
        DialogBoxParamW, EndDialog, MessageBoxW, IDCANCEL, IDOK, MB_ICONERROR, MB_OK, WM_CLOSE,
        WM_COMMAND, WM_INITDIALOG,
    };

    use crate::IDD_SETTINGS;

    /// Shows the dialog and waits until it is closed.
    pub fn main() -> ExitCode {
        match run() {
            Ok(()) => ExitCode::SUCCESS,
            Err(error) => {
                let text: Vec<u16> = format!("sekka-settings could not start: {error}")
                    .encode_utf16()
                    .chain(Some(0))
                    .collect();
                // SAFETY: `text` and the caption are NUL-terminated UTF-16
                // strings that outlive the call, and no owner window is given.
                unsafe {
                    MessageBoxW(
                        None,
                        PCWSTR(text.as_ptr()),
                        w!("Sekka"),
                        MB_OK | MB_ICONERROR,
                    );
                }
                ExitCode::FAILURE
            }
        }
    }

    /// Loads the dialog template from this executable and runs it modally.
    fn run() -> windows::core::Result<()> {
        // SAFETY: a null module name asks for this executable's own handle.
        let module = unsafe { GetModuleHandleW(None) }?;
        // MAKEINTRESOURCEW: an integer id in the low word of the pointer.
        let template = PCWSTR(usize::from(IDD_SETTINGS) as *const u16);
        // SAFETY: `module` is this executable, which holds the template;
        // the template name is an integer resource id; `dialog_proc` matches
        // DLGPROC; there is no owner window and no init parameter.
        let result = unsafe {
            DialogBoxParamW(
                Some(HINSTANCE::from(module)),
                template,
                None,
                Some(dialog_proc),
                LPARAM(0),
            )
        };
        if result == -1 {
            return Err(windows::core::Error::from_thread());
        }
        Ok(())
    }

    /// The dialog procedure. A panic is caught here and the message is
    /// reported as not handled.
    extern "system" fn dialog_proc(hwnd: HWND, msg: u32, wparam: WPARAM, lparam: LPARAM) -> isize {
        catch_unwind(AssertUnwindSafe(|| handle(hwnd, msg, wparam, lparam))).unwrap_or(0)
    }

    /// Handles one message; returns nonzero when the message was handled.
    fn handle(hwnd: HWND, msg: u32, wparam: WPARAM, _lparam: LPARAM) -> isize {
        match msg {
            // Nonzero: let the system put the focus on the default button.
            WM_INITDIALOG => 1,
            WM_COMMAND => {
                // The control id is the low word of wparam.
                let id = (wparam.0 & 0xFFFF) as i32;
                if id == IDOK.0 || id == IDCANCEL.0 {
                    end(hwnd, id);
                    1
                } else {
                    0
                }
            }
            WM_CLOSE => {
                end(hwnd, IDCANCEL.0);
                1
            }
            _ => 0,
        }
    }

    /// Ends the dialog with `id` as its result.
    fn end(hwnd: HWND, id: i32) {
        // SAFETY: `hwnd` is the dialog this procedure was called for, and
        // the call is on the thread that runs it.
        unsafe {
            let _ = EndDialog(hwnd, id as isize);
        }
    }
}

#[cfg(windows)]
fn main() -> ExitCode {
    dialog::main()
}

#[cfg(not(windows))]
fn main() -> ExitCode {
    eprintln!("sekka-settings runs on Windows only");
    ExitCode::FAILURE
}
