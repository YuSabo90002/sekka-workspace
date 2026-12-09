// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! `sekka-pipe-probe.exe`: a pipe client for the AppContainer test
//!
//! `sekka-pipe-probe.exe --pipe <pipe name>` connects to the server, says
//! Hello, types `Kanji` + Ctrl-J and checks the preedit is 漢字. It prints one
//! `[PROBE]` line per step (never the text itself) and exits with 0 when both
//! steps pass. It then starts a suspended child of itself and prints
//! `[SPIKE] child-token appcontainer=<bool> integrity=0x<rid>` for that
//! child's token: a record of what a process started from inside an
//! AppContainer gets, not part of the result.
//!
//! `sekka-pipe-probe.exe --idle` is that child; it does nothing.

use std::process::ExitCode;

#[cfg(windows)]
fn main() -> ExitCode {
    probe::main()
}

#[cfg(not(windows))]
fn main() -> ExitCode {
    eprintln!("sekka-pipe-probe runs on Windows only");
    ExitCode::FAILURE
}

#[cfg(windows)]
mod probe {
    use sekka_protocol::{
        Endpoint, KeyInput, PipeClient, Request, Response, Transport, PROTOCOL_VERSION,
    };
    use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
    use std::process::ExitCode;
    use std::time::Duration;
    use windows::core::{PCWSTR, PWSTR};
    use windows::Win32::Foundation::HANDLE;
    use windows::Win32::Security::{
        GetSidSubAuthority, GetSidSubAuthorityCount, GetTokenInformation, TokenIntegrityLevel,
        TokenIsAppContainer, TOKEN_MANDATORY_LABEL, TOKEN_QUERY,
    };
    use windows::Win32::System::Threading::{
        CreateProcessW, OpenProcessToken, TerminateProcess, CREATE_SUSPENDED, PROCESS_INFORMATION,
        STARTUPINFOW,
    };

    /// How long each step may take
    const TIMEOUT: Duration = Duration::from_secs(5);

    pub fn main() -> ExitCode {
        let args: Vec<String> = std::env::args().skip(1).collect();
        match args
            .iter()
            .map(String::as_str)
            .collect::<Vec<_>>()
            .as_slice()
        {
            ["--idle"] => ExitCode::SUCCESS,
            ["--pipe", pipe] => {
                let passed = probe_pipe(pipe);
                report_child_token();
                if passed {
                    ExitCode::SUCCESS
                } else {
                    ExitCode::FAILURE
                }
            }
            _ => {
                println!("[PROBE] usage: sekka-pipe-probe --pipe <name> | --idle");
                ExitCode::from(2)
            }
        }
    }

    /// Hello and `Kanji` + Ctrl-J over the pipe; true when both pass
    fn probe_pipe(pipe: &str) -> bool {
        let endpoint = Endpoint {
            pipe_name: pipe.to_string(),
            instance_name: String::new(),
        };
        let mut client = match PipeClient::connect(&endpoint, TIMEOUT) {
            Ok(client) => client,
            Err(e) => {
                println!("[PROBE] connect failed: {e}");
                return false;
            }
        };
        match client.call(
            &Request::Hello {
                version: PROTOCOL_VERSION,
            },
            TIMEOUT,
        ) {
            Ok(Response::Hello { version, .. }) if version == PROTOCOL_VERSION => {
                println!("[PROBE] hello ok");
            }
            Ok(_) => {
                println!("[PROBE] hello failed: unexpected response");
                return false;
            }
            Err(e) => {
                println!("[PROBE] hello failed: {e}");
                return false;
            }
        }
        let mut last = None;
        for key in kanji_ctrl_j() {
            match client.call(&Request::ProcessKey(key), TIMEOUT) {
                Ok(Response::Output(output)) => last = Some(output),
                Ok(_) => {
                    println!("[PROBE] conversion failed: unexpected response");
                    return false;
                }
                Err(e) => {
                    println!("[PROBE] conversion failed: {e}");
                    return false;
                }
            }
        }
        if last.is_some_and(|output| output.preedit == "漢字") {
            println!("[PROBE] conversion ok");
            true
        } else {
            println!("[PROBE] conversion failed: another preedit");
            false
        }
    }

    /// `Kanji` (Shift with the K) and Ctrl+J, as Windows reports them
    fn kanji_ctrl_j() -> Vec<KeyInput> {
        let press = |vk: u32, ch: u32, ch_plain: u32, modifiers: u32| KeyInput {
            vk,
            scan_code: 0,
            extended: false,
            is_release: false,
            modifiers,
            ch,
            ch_plain,
        };
        let mut keys: Vec<KeyInput> = "Kanji"
            .chars()
            .map(|c| {
                let shift = if c.is_ascii_uppercase() { 0x1 } else { 0 };
                press(c.to_ascii_uppercase() as u32, c as u32, c as u32, shift)
            })
            .collect();
        keys.push(press(0x4A, 0x0A, 'j' as u32, 0x4));
        keys
    }

    /// Starts a suspended child of this exe and prints what its token is
    fn report_child_token() {
        match child_token() {
            Ok((app_container, integrity)) => println!(
                "[SPIKE] child-token appcontainer={app_container} integrity=0x{integrity:04x}"
            ),
            Err(e) => println!("[SPIKE] child-token error={e}"),
        }
    }

    /// (whether the token is an AppContainer token, its integrity RID)
    fn child_token() -> windows::core::Result<(bool, u32)> {
        let exe = std::env::current_exe().map_err(|_| windows::core::Error::from_thread())?;
        let mut command_line: Vec<u16> = format!("\"{}\" --idle", exe.display())
            .encode_utf16()
            .chain(std::iter::once(0))
            .collect();
        let startup = STARTUPINFOW {
            cb: std::mem::size_of::<STARTUPINFOW>() as u32,
            ..Default::default()
        };
        let mut process = PROCESS_INFORMATION::default();
        // SAFETY: every pointer refers to a live local; the command line buffer
        // is writable as CreateProcessW requires; nothing is inherited.
        unsafe {
            CreateProcessW(
                PCWSTR::null(),
                Some(PWSTR(command_line.as_mut_ptr())),
                None,
                None,
                false,
                CREATE_SUSPENDED,
                None,
                PCWSTR::null(),
                &startup,
                &mut process,
            )
        }?;
        // SAFETY: CreateProcessW succeeded, so both handles are open and ours.
        let (child, _thread) = unsafe {
            (
                OwnedHandle::from_raw_handle(process.hProcess.0),
                OwnedHandle::from_raw_handle(process.hThread.0),
            )
        };
        let child = HANDLE(child.as_raw_handle());
        let result = token_facts(child);
        // SAFETY: `child` is an open handle to the suspended child, which has
        // done nothing and is not needed any more.
        let _ = unsafe { TerminateProcess(child, 0) };
        result
    }

    fn token_facts(process: HANDLE) -> windows::core::Result<(bool, u32)> {
        let mut raw = HANDLE::default();
        // SAFETY: `process` is an open process handle; `raw` receives the token.
        unsafe { OpenProcessToken(process, TOKEN_QUERY, &mut raw) }?;
        // SAFETY: OpenProcessToken succeeded, so `raw` is an open handle we own.
        let token = unsafe { OwnedHandle::from_raw_handle(raw.0) };
        let token = HANDLE(token.as_raw_handle());

        let mut is_app_container = 0u32;
        let mut length = 0u32;
        // SAFETY: TokenIsAppContainer writes one DWORD into `is_app_container`.
        unsafe {
            GetTokenInformation(
                token,
                TokenIsAppContainer,
                Some((&mut is_app_container as *mut u32).cast()),
                std::mem::size_of::<u32>() as u32,
                &mut length,
            )
        }?;

        let mut needed = 0u32;
        // SAFETY: a size query; only `needed` is written.
        let _ = unsafe { GetTokenInformation(token, TokenIntegrityLevel, None, 0, &mut needed) };
        // u64 elements keep the buffer aligned for TOKEN_MANDATORY_LABEL.
        let mut buffer = vec![0u64; (needed as usize + 7) / 8];
        // SAFETY: `buffer` holds at least `needed` writable bytes.
        unsafe {
            GetTokenInformation(
                token,
                TokenIntegrityLevel,
                Some(buffer.as_mut_ptr().cast()),
                needed,
                &mut needed,
            )
        }?;
        // SAFETY: the buffer now holds a TOKEN_MANDATORY_LABEL whose SID points
        // into the same buffer; the last sub-authority of that SID is the RID.
        let rid = unsafe {
            let label = &*(buffer.as_ptr() as *const TOKEN_MANDATORY_LABEL);
            let count = *GetSidSubAuthorityCount(label.Label.Sid);
            *GetSidSubAuthority(label.Label.Sid, u32::from(count.saturating_sub(1)))
        };
        Ok((is_app_container != 0, rid))
    }
}
