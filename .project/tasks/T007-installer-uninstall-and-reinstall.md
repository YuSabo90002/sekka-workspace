---
id: T007
title: インストーラの削除と入れ直しの道を作る（--stop → 時間切れの後の強制終了 → 入力方式からの削除 → DllUnregisterServer、辞書とサーバはサーバを止めてから置き換え使用中の DLL だけ再起動時、%APPDATA%\Sekka を残す、tools の検査で E4 の順を縛る）
wave: 2
deps: [T002, T006]
status: done
agent: build_T007
base: b0e4d6f6007499e0a2f731ab9796be3ee184da62
worktree: null
task_branch: null
files:
  - windows-sekka/installer/sekka.iss
  - tools/tests/test_windows_installer.py
---

# T007 — 削除と入れ直し

## Context

SYNTHESIS「インストーラ」「更新の置き換え」（INTENT Q5 (a)・E4・E5・E7・N2）: 削除はサーバを止め、`DllUnregisterServer` と入力方式からの削除を呼び、使用中で消せないファイルは再起動時の削除にして再起動を求める。辞書とサーバの exe はサーバを止めてから置き換え、置き換えられない（使用中の）ファイルだけ再起動時の置き換えにする。`%APPDATA%\Sekka`（利用者辞書・`config.json`）は削除でも残す。インストーラはまず `sekka-server.exe --stop` で停止の要求を送り、応じない・版の違うサーバ（M026 までのプロトコル 4 の開発版、wave 1 の setup.exe で入れた版も版 4）で通じないときは時間切れの後に強制終了する（E4）。T002 が `windows-sekka/installer/sekka.iss` の入れる道（`[Files]` の `regserver restartreplace uninsrestartdelete`、`CloseApplications=no`、HKLM の Run の `uninsdeletevalue`、`[UninstallRun]` の `--remove-profile`）と `tools/tests/test_windows_installer.py`（`test_sc1_*`・`test_n4_*`・`test_n5_*`・`test_n8_*`・`test_ci_*`）を作った。T006 が `sekka-server.exe --stop`（終了コード 0 = 止まったか居なかった・3 = 拒んだ・4 = 5 秒以内に終わらなかった、強制終了はしない）を作った。Inno Setup の regserver の DLL は削除の途中で `DllUnregisterServer` が呼ばれる（64 ビットと 32 ビット）。

## Approach

- 削除（`[Code]` の `CurUninstallStepChanged(usUninstall)` か `[UninstallRun]` の並び、coder が選ぶ。ファイルの削除と `DllUnregisterServer` より前に走ること）: (1) `{app}\sekka-server.exe --remove-profile`（入力方式からの削除）、(2) `{app}\sekka-server.exe --stop`（終わるまで待つ。`--stop` 自身が最大 5 秒待つ）、(3) 続けて必ず `taskkill /F /IM sekka-server.exe`（`{sys}\taskkill.exe`、隠して、終わるまで待つ。居なければ何もしない。版の違うサーバ・応じないサーバ・ほかの利用者のサーバも落とす）。その後で Inno Setup がファイルを消し、TIP の `DllUnregisterServer` を呼ぶ。使用中の DLL（アプリが読み込んだ `sekka_tip.dll`）は `uninsrestartdelete` で再起動時に消え、再起動を求める。
- 入れ直し・更新（`[Code]` の `PrepareToInstall`、ファイルを置き換える前）: 前に入っている（`{app}\sekka-server.exe` がある）なら `--stop` → `taskkill /F /IM sekka-server.exe` の順で止める（版 4 のサーバには `--stop` が 3 で終わり、すぐ強制終了に落ちる）。辞書とサーバの exe はそれで置き換えられる。使用中の TIP の DLL だけ `restartreplace` で再起動時の置き換えにして、終わりで再起動を案内する（SC3・E7）。同じ版の入れ直しが失敗で終わらない（`ignoreversion`）。入れ直しの最後は入れる道と同じく `--add-profile` とサーバの起動（T002 の `[Run]`）。
- `--stop` と `taskkill` は、インストーラ・アンインストーラのプロセス（管理者）から呼んでよい（利用者の SID は昇格しても同じなのでエンドポイントは同じ。UAC が有効で別の管理者の資格で昇格した場合は `--stop` が居ないと見て 0 で終わり、`taskkill` が落とす）。`--remove-profile` は削除のときは管理者のプロセスから呼ぶ（Inno Setup の削除には元の利用者の概念が無い。昇格しても同じ利用者の HKCU に効く）。
- `%APPDATA%\Sekka` を消さない（N2・E5）: `[UninstallDelete]`・`[Code]` に `{userappdata}`・`{localappdata}`・`APPDATA` を消すものを書かない。`{app}` と `{commonpf32}\Sekka` のフォルダは空になれば消える（`[UninstallDelete]` で `{app}` の下の Sekka のファイルだけ）。
- ネットワークにつながない（N4）。TSF のキーを直に書かない（N5）。`taskkill` の代わりに独自のプロセスの列挙を書いてもよいが、`[Code]` は短く保つ。
- `tools/tests/test_windows_installer.py` に足す（日本語の docstring、id を名指す）: `test_e4_*`（削除の道と入れ直しの道の両方で、`--stop` を呼ぶ行が `taskkill /F /IM sekka-server.exe` より前にあり、`taskkill` があり、`--stop` の結果に関わらず `taskkill` に進む。入れ直しの道は `PrepareToInstall` の中）、`test_sc2_*`（削除で `--remove-profile` が呼ばれ、それと `--stop` がファイルの削除〔usUninstall か UninstallRun〕の段で走る、両方の TIP が `regserver` と `uninsrestartdelete`、HKLM の Run が `uninsdeletevalue`）、`test_sc3_*`（`CloseApplications=no`、TIP の DLL が `restartreplace`、辞書・サーバの exe が `ignoreversion` で、`PrepareToInstall` で止めてから置き換える）、`test_n2_*`（`userappdata`・`localappdata`・`APPDATA` を消すものが無い）。T002 の入れる道の検査は変えずに残す。

## Interface contract


- サーバのコマンドライン（T002 が定義し、T006 が `Stop` を足し、T002・T007 の `windows-sekka/installer/sekka.iss` が呼ぶ）:
  ```rust
  /// What sekka-server.exe does
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
  pub enum Action {
      /// Serve the user's pipe (no action flag)
      #[default]
      Serve,
      /// --add-profile: InstallLayoutOrTip(INPUT_PROFILE, 0) for the calling user
      AddProfile,
      /// --remove-profile: InstallLayoutOrTip(INPUT_PROFILE, ILOT_UNINSTALL)
      RemoveProfile,
  }
  // CommandLine gains `pub action: Action`
  ```
  `sekka-server.exe --add-profile`・`sekka-server.exe --remove-profile`: 成功で終了コード 0、失敗で 1、引数の誤りで 2。サーバとしては動かない。
- サーバのコマンドライン（T006 が T002 の `Action` に `Stop` を足し、T007 の `windows-sekka/installer/sekka.iss` が呼ぶ）: `sekka-server.exe --stop [--endpoint-suffix NAME]`。終了コード 0 = 止まった（利用者辞書を書き出してプロセスが終わった）か居なかった、3 = 答えたが拒んだ（版の違うサーバ）、4 = 5 秒以内に終わらなかった・答えなかった、2 = 引数の誤り。強制終了はしない。
  ```rust
  pub enum Action {
      #[default]
      Serve,
      AddProfile,
      RemoveProfile,
      /// --stop: ask the user's server to stop and wait up to 5 seconds
      Stop,
  }
  ```
- setup.exe（T002 が定義し、T004・T007・T008 が使う）: `windows-sekka/installer/sekka.iss` から作る `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）、artifact `windows-sekka-setup`。配置は `{app}` = `{commonpf64}\Sekka`（`C:\Program Files\Sekka`。`sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`）と、x86 の TIP の `{commonpf32}\Sekka`（`C:\Program Files (x86)\Sekka`。`sekka_tip.dll`）。HKLM の Run の値の名前は `Sekka`。スタートメニューの項目の名前は「Sekka の設定」。T004・T008 の手順書がこの名前を書く。
- 削除・入れ直しの順（T007 が定義し、T008 の手順書の期待が書く）: 削除 = `--remove-profile` → `--stop` → `taskkill /F /IM sekka-server.exe` → ファイルの削除と `DllUnregisterServer`（使用中の DLL は再起動時）、`%APPDATA%\Sekka` は残る。入れ直し = `--stop` → `taskkill /F /IM sekka-server.exe` → ファイルの置き換え（使用中の TIP の DLL だけ再起動時）→ `--add-profile` → サーバの起動。

## Intent coverage

- SC2
- SC3

## Acceptance criteria

1. SC2（E4 held-out、ruling「削除・入れ直しのとき、インストーラはまず `sekka-server.exe --stop` で停止の要求を送り、応じない・版の違うサーバ（M026 までのプロトコル 4 の開発版）で通じないときは時間切れ（数秒、plan で決める）の後に強制終了する。setup の記述にこの順と強制終了の落とし所があることを `tools/tests/` の検査で縛り、`--stop` の振る舞いはサーバの統合テストで縛る」。時間切れは 5 秒で `--stop` の中）: `sekka.iss` の削除の道と入れ直しの道（`PrepareToInstall`）の両方で `--stop` が `taskkill /F /IM sekka-server.exe` より前にあり、`--stop` の結果に関わらず強制終了に進み、削除では `--remove-profile` が呼ばれ、ファイルの削除と `DllUnregisterServer` がその後に来る。`%APPDATA%\Sekka` を消すものが無い（N2・E5）。`tools/tests/test_windows_installer.py` の `test_e4_*`・`test_sc2_*`・`test_n2_*` が緑。
2. SC3: 入れ直しで、サーバを止めてから辞書とサーバの exe を置き換え、使用中の TIP の DLL だけ `restartreplace` で再起動時に置き換え、`CloseApplications=no` でアプリを閉じさせず、同じ版の入れ直しが失敗で終わらない（`ignoreversion`）。`test_sc3_*` が緑。T002 の入れる道の検査（`test_sc1_*`・`test_n4_*`・`test_n5_*`・`test_n8_*`・`test_ci_*`）が緑のまま。

## Verify

```bash
set -e; export LC_ALL=C; I=windows-sekka/installer/sekka.iss ; test -f "$I"; for k in '--stop' '--remove-profile' '--add-profile' 'taskkill' 'PrepareToInstall' 'restartreplace' 'uninsrestartdelete'; do grep -qF -- "$k" "$I" || { echo "sekka.iss lacks $k"; exit 1; }; done; grep -qiE '^[[:space:]]*CloseApplications[[:space:]]*=[[:space:]]*no[[:space:]]*$' "$I"; ! grep -niE '\{(userappdata|localappdata)\}' "$I" || { echo "N2: the installer touches the user data"; exit 1; }; nix develop --command bash -c 'set -euo pipefail; python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_installer.py tools/tests/test_windows_dictionary.py tools/tests/test_public_workflows.py; C="$(python3 -m pytest -p no:cacheprovider -q --collect-only tools/tests/test_windows_installer.py)"; for p in test_e4_ test_sc2_ test_sc3_ test_n2_ test_sc1_ test_n4_ test_n5_ test_n8_ test_ci_; do printf "%s\n" "$C" | grep -qF "::$p" || { echo "missing $p tests"; exit 1; }; done; echo ok'
```
<!-- setup の記述の静的な検査（E4 の順、N2、SC2・SC3 の置き換えの指定）だけを手元で確かめる。実の削除と入れ直しは作者の通しの手確認（T008 の表、T009 の記録）が証拠。setup.exe の作成は Windows の CI の windows-sekka ジョブ（T002 の段）。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T007: `sekka.iss` の `[UninstallRun]` を `--remove-profile` → `--stop` → `{sys}\taskkill.exe /F /IM sekka-server.exe` の順にした（Inno Setup の文書「Programs are executed in the order they appear in the script」、削除の最初の段でファイルの削除と DllUnregisterServer の前、終了コードは見ないので `--stop` の結果に関わらず強制終了に進む）。`[Code]` の `PrepareToInstall` で `{app}\sekka-server.exe` があれば `--stop` → `taskkill` を待って呼び、結果を見ず空の文字列を返す（入れるのを止めない）。BOM と LF は保った。`[UninstallDelete]` は足していない（入れたフォルダは空になれば Inno Setup が消す）。`tools/tests/test_windows_installer.py` に `test_e4_*`（2）・`test_sc2_*`（2）・`test_sc3_*`・`test_n2_*` を足し、`--stop` と `taskkill` の順を入れ替えると `test_e4_uninstall_stops_then_kills`・`test_sc2_uninstall_removes_profile_then_stops_before_files_go` が落ちることを確かめた（戻した）。Verify（dispatch_driver verify）: pass（72 passed、ok）。実の削除・入れ直しは Windows の CI と作者の手確認が証拠。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [100%]
  72 passed in 0.40s
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  ```
- 2026-12-12 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
       Running tests/candidates.rs (target/debug/build/sekka-server/614c7211992c97a7/out/candidates-614c7211992c97a7)
       Running tests/full_dict.rs (target/debug/build/sekka-server/6d411f503833bfce/out/full_dict-6d411f503833bfce)
       Running tests/registration.rs (target/debug/build/sekka-server/1bdba344a035936b/out/registration-1bdba344a035936b)
       Running tests/reload.rs (target/debug/build/sekka-server/97364c35970576fd/out/reload-97364c35970576fd)
       Running tests/sessions.rs (target/debug/build/sekka-server/30d38b874959ba87/out/sessions-30d38b874959ba87)
       Running tests/settings.rs (target/debug/build/sekka-server/6e1f654a5aa5c1b2/out/settings-6e1f654a5aa5c1b2)
       Running tests/stop.rs (target/debug/build/sekka-server/16405fb0c0532118/out/stop-16405fb0c0532118)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/752b6dfe55c13ac7/out/sekka_settings-752b6dfe55c13ac7)
       Running unittests src/main.rs (target/debug/build/sekka-settings/9ba4984ea2171e83/out/sekka_settings-9ba4984ea2171e83)
       Running tests/keyname.rs (target/debug/build/sekka-settings/2a792ae5e821e9a6/out/keyname-2a792ae5e821e9a6)
       Running tests/resource.rs (target/debug/build/sekka-settings/2f00dd9279e3f270/out/resource-2f00dd9279e3f270)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/9e4bb4480cd807aa/out/sekka_tip-9e4bb4480cd807aa)
       Running tests/client.rs (target/debug/build/sekka-tip/d610aac7a56aea7b/out/client-d610aac7a56aea7b)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T010 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  test perf::tests::e11_perf_keys_shift_wraps_the_key ... ok
  test perf::tests::e11_server_ready_line_in_milliseconds_with_the_probe_count ... ok
  test perf::tests::e11_server_ready_line_is_not_a_perf_line ... ok
  test script::tests::diag_line_keeps_each_pair_one_word ... ok
  test script::tests::diag_line_after_a_failure ... ok
  test script::tests::diag_line_of_the_ctrl_state ... ok
  test script::tests::lparam_carries_the_scan_code_and_the_release_bits ... ok
  test script::tests::report_lines ... ok
  test script::tests::sendinput_lines_are_counted_in_the_summary ... ok
  test script::tests::the_script_types_kanji_then_ctrl_j_then_enter ... ok
  test script::tests::the_perf_words_are_twenty_ascii_words_converted_with_ctrl_j ... ok
  
  test result: ok. 23 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
  ```
