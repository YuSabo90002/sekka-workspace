---
id: T002
title: Inno Setup の setup.exe の入れる道を作る（sekka.iss の配置・regserver・HKLM の Run・スタートメニューの設定のショートカット・ライセンスの表示、サーバの --add-profile/--remove-profile で利用者の権限の InstallLayoutOrTip、windows-latest で版を固定した Inno Setup で作って artifact に上げる、tools の静的な検査）
wave: 1
deps: [T001]
status: done
agent: build_T002
base: a52fb94c8e5b1be83507414ed59799c81c6d995a
worktree: null
task_branch: null
files:
  - windows-sekka/installer/sekka.iss
  - windows-sekka/server/src/cli.rs
  - windows-sekka/server/src/main.rs
  - windows-sekka/server/src/lib.rs
  - windows-sekka/server/src/profile.rs
  - windows-sekka/server/Cargo.toml
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/tip/src/lib.rs
  - .github/workflows/ci.yml
  - tools/tests/test_windows_installer.py
---

# T002 — setup.exe の入れる道

## Context

SYNTHESIS「インストーラ」: Inno Setup で 64 ビットのインストーラ1つ（`ArchitecturesInstallIn64BitMode`）。x64 の TIP・サーバ・設定 exe・マスター辞書・`DICTIONARY`・`LICENSE` を Program Files\Sekka に、x86 の TIP を Program Files (x86)\Sekka に置く（`%WINDIR%\IME` には置かない）。配置はコードに焼き込まれている: x64 の TIP は自分の DLL と同じフォルダの `sekka-server.exe`、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし（`windows-sekka/tip/src/launch.rs`・`start_policy.rs`）、サーバは exe と同じフォルダの `master-dict.db` を開く（`windows-sekka/server/src/paths.rs`）。登録は TIP の `DllRegisterServer`（`windows-sekka/tip/src/register.rs`、中で `RegisterProfile` とカテゴリ）を 64 ビットと 32 ビットで呼び、利用者の入力方式への追加は `InstallLayoutOrTip` を利用者の権限で呼ぶ（管理者のプロセスから呼ぶと管理者の利用者だけに足される、SYNTHESIS Pitfalls）。サーバは HKLM の Run に登録し、インストールの最後に起こす。Inno Setup の版は CI で固定して記録する。setup.exe の版は windows-sekka の版（0.1.0）をそのまま使う（INTENT Q4 (a)）。リポジトリにはまだ `.iss` も Inno Setup の CI の段も無い。T001 が artifact `sekka-master-dict`（windows-sekka ジョブでは `windows-sekka/target/master-dict/` の下の `master-dict.db`）と `windows-sekka/LICENSE`・`DICTIONARY` を用意する。サーバの exe（`windows-sekka/server/src/main.rs`・`cli.rs`）は今は `--master-dict`・`--user-dict`・`--settings`・`--endpoint-suffix`・`--reply-delay-ms` だけを取って動き続ける。TIP の CLSID は `E33736E7-1F00-45E5-A275-BA13BCDBD607`、プロファイルの GUID は `CEF5A5CD-D367-46D4-B5DD-B2ECD7FD715F`、LANGID は 0x0411（`windows-sekka/tip/src/lib.rs`）。削除と入れ直しの道（`--stop` と強制終了、E4）は wave 2 の T007 が足す。

## Approach

- `windows-sekka/installer/sekka.iss`（Inno Setup 6、コメントは英語）:
  - `[Setup]`: 固定の `AppId`（新しい GUID、以後変えない）、`AppName=Sekka`、`AppVersion={#AppVersion}`（CI が `/DAppVersion=` で渡す。版を直に書かない）、`DefaultDirName={commonpf64}\Sekka`、`DisableDirPage=yes`（TIP の焼き込みの配置と違う場所に入れさせない）、`DisableProgramGroupPage=yes`、`PrivilegesRequired=admin`（E3）、`ArchitecturesAllowed=x64compatible`・`ArchitecturesInstallIn64BitMode=x64compatible`、`LicenseFile` に `windows-sekka/LICENSE`（GPL-3.0-or-later をインストールの途中で示す、SC1・N1）、`OutputBaseFilename=sekka-{#AppVersion}-setup`、`CloseApplications=no`（TIP を読み込んだアプリを閉じさせない）、`UninstallDisplayName=Sekka`。言語は Inno Setup 同梱の `Japanese.isl`。ソースのフォルダは `/D` の定義（例 `BinDir`・`X86Dir`・`DictDir`・`SourceDir`）で受け、パスを直に書かない。
  - `[Files]`: `{app}` に x64 の `sekka_tip.dll`（`regserver restartreplace uninsrestartdelete ignoreversion`）・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`（`ignoreversion`）。`{commonpf32}\Sekka` に x86 の `sekka_tip.dll`（`32bit regserver restartreplace uninsrestartdelete ignoreversion`）。テスト用の exe（`sekka-tsf-testhost.exe`・`sekka-pipe-probe.exe`・`sekka-imm-probe.exe` など）は入れない。
  - `[Registry]`: `Root: HKLM64; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "Sekka"; ValueData: """{app}\sekka-server.exe"""; Flags: uninsdeletevalue` の1つだけ（ログオン時に利用者の権限でサーバが起きる）。TSF の `CLSID`・`CTF\TIP` のキーを直に書かない（N5: 登録は `DllRegisterServer` と `InstallLayoutOrTip` だけ）。
  - `[Icons]`: スタートメニューに「Sekka の設定」→ `{app}\sekka-settings.exe`。`runas` の verb・昇格の指定を付けない（N8: 利用者の権限で起き、その利用者の `%APPDATA%\Sekka\config.json` に書く）。
  - `[Run]`: (1) `{app}\sekka-server.exe` を `--add-profile` で `runasoriginaluser runhidden waituntilterminated`（N: 管理者のプロセスでなく元の利用者で `InstallLayoutOrTip`）、(2) `{app}\sekka-server.exe` を引数なしで `runasoriginaluser nowait runhidden`（インストールの最後にサーバを起こす）。終わりの画面に、入力方式の一覧に出ないときはサインインし直す・`Win+Space` で選ぶ、と日本語で案内する（`[Messages]` か `InfoAfterFile` など、SC1 の「案内どおりにした後で」）。
  - `[UninstallRun]`: `{app}\sekka-server.exe --remove-profile`（`runhidden`、`RunOnceId` 付き）。削除の残りの順（`--stop`・強制終了）は T007。
  - ネットワークにつながない（N4）: `http`・`https` の URL、`DownloadTemporaryFile`・`idp`・`ITD_` などのダウンロードを書かない。辞書は同梱する。
- サーバのコマンドライン（`windows-sekka/server/src/cli.rs`・`main.rs`、新しい `windows-sekka/server/src/profile.rs`）: `CommandLine` に `pub action: Action` を足す（`#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)] pub enum Action { #[default] Serve, AddProfile, RemoveProfile }`、`Action` は `sekka_server` から公開する）。`--add-profile` と `--remove-profile` は互いに、またほかの引数と一緒に渡すと拒む（`Err`、終了コード 2）。`main` は `AddProfile`・`RemoveProfile` のとき `profile::add()`・`profile::remove()`（`#[cfg(windows)]`、`windows::Win32::UI::TextServices::InstallLayoutOrTip(INPUT_PROFILE, 0)`・`ILOT_UNINSTALL`）を呼んで、成功で 0、失敗で 1 を返し、サーバとしては動かない。`unsafe` は Win32 の呼び出しの1か所だけで直前に `// SAFETY:`（憲章 I）。パニックしない。何も出力しない・ファイルに書かない（release ビルドはコンソールを持たない）。非 Windows では今の `main` のとおりエラーで終わる。`windows-sekka/server/Cargo.toml` の `windows` に要る feature（`Win32_UI_TextServices` など）を足す（`Cargo.lock` は変わらない）。`ServerConfig` に項目を足さない（LESSONS 026。`CommandLine` を全項目で組み立てているのは `cli.rs` だけ）。
- `sekka_protocol::INPUT_PROFILE`（`windows-sekka/protocol/src/lib.rs`）: `pub const INPUT_PROFILE: &str = "0411:{E33736E7-1F00-45E5-A275-BA13BCDBD607}{CEF5A5CD-D367-46D4-B5DD-B2ECD7FD715F}";` と doc コメント（`InstallLayoutOrTip` の形）。protocol の単体テストで形（`0411:` と2つの `{…}`）を、TIP の `#[cfg(all(test, windows))]` のテスト（`windows-sekka/tip/src/lib.rs`）で `LANGID_JAPANESE`・`CLSID_TEXT_SERVICE`・`GUID_PROFILE` から組み立てた文字列と大文字小文字を無視して同じことを縛る。TIP の振る舞いは変えない（TIP の読み書きはパイプだけ、N9）。
- ルート CI の `windows-sekka` ジョブ（T001 が足した辞書のダウンロードの後、release の x64・x86 のビルドと C ランタイムの import の検査の後）: (1) Inno Setup を版を固定して入れる（版は ci.yml の1か所、例えばジョブの `env:` の `INNO_SETUP_VERSION` に `6.x.y` の形で書き、`choco install innosetup --version=$INNO_SETUP_VERSION` などで入れ、ログに iscc の版を出す）、(2) `windows-sekka/Cargo.toml` の `[workspace.package] version` を読んで `/DAppVersion=` に渡し、`iscc` で `windows-sekka/installer/sekka.iss` から `sekka-<版>-setup.exe` を作る、(3) `actions/upload-artifact@v4` で artifact `windows-sekka-setup`（`if-no-files-found: error`）。既存の段と2つの artifact（`windows-sekka-x64`・`windows-sekka-x86`）は変えず、最初の `upload-artifact` が C ランタイムの検査の後に来る並び（`test_public_workflows.py::test_root_ci_windows_sekka_rejects_dynamic_crt`）を崩さない。
- `tools/tests/test_windows_installer.py`（日本語の docstring、成功基準・edge・禁止の id を名指す。`.iss` は行ごとの簡単な読み取り〔`[Section]` と `Key: value; Key: value` の項目〕で読む）: `test_sc1_*`（`PrivilegesRequired=admin`〔E3〕・64 ビットのモード・`LicenseFile` が windows-sekka の `LICENSE`・`DefaultDirName={commonpf64}\Sekka` と `DisableDirPage=yes`・`[Files]` の配置〔x64 の6つが `{app}`、x86 の TIP が `{commonpf32}\Sekka` で `32bit`〕・両方の TIP に `regserver`・HKLM の Run・`--add-profile` が `runasoriginaluser`・サーバの起動・版を直に書かない）、`test_n4_*`（URL・ダウンロードが無い）、`test_n5_*`（`[Registry]` に `CLSID`・`CTF`・`TIP` のキーが無く、HKLM の Run の1つだけ）、`test_n8_*`（`[Icons]` の設定のショートカットに `runas`・昇格が無い）、`test_ci_*`（windows-sekka ジョブが版を固定した Inno Setup を入れ、`windows-sekka/Cargo.toml` の版を渡して `sekka.iss` から作り、`windows-sekka-setup` を上げ、その段が release のビルドと辞書のダウンロードの後にある）。T007 が同じファイルに削除の道の検査を足すので、入れる道の検査は削除の道の項目（`[Code]`・`[UninstallRun]` の `--stop` など）が増えても落ちない書き方にする。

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
- setup.exe（T002 が定義し、T004・T007・T008 が使う）: `windows-sekka/installer/sekka.iss` から作る `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`）、artifact `windows-sekka-setup`。配置は `{app}` = `{commonpf64}\Sekka`（`C:\Program Files\Sekka`。`sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`）と、x86 の TIP の `{commonpf32}\Sekka`（`C:\Program Files (x86)\Sekka`。`sekka_tip.dll`）。HKLM の Run の値の名前は `Sekka`。スタートメニューの項目の名前は「Sekka の設定」。T004・T008 の手順書がこの名前を書く。
- マスター辞書の artifact（T001 が定義し、T002・T003 が使う）: ルート CI のジョブ `master-dict`（ubuntu-latest）が artifact `sekka-master-dict` を上げ、その根に `master-dict.db` がある。Windows のジョブ（`windows-sekka`・`windows-sekka-tsf`）は `needs: master-dict` と `actions/download-artifact@v4`（`name: sekka-master-dict`）で取り、`windows-sekka/target/master-dict/` の下に `master-dict.db` として置く（`windows-sekka` ジョブの iscc はここから同梱する）。
- 告知のファイル（T001 が定義し、T002 が同梱する）: `windows-sekka/LICENSE`（GPL-3.0 の本文）と `windows-sekka/DICTIONARY`（辞書の告知、英語）は windows-sekka の根に置く。インストーラのスクリプト（T002 の `sekka.iss`）がこの2つを `{app}`（`C:\Program Files\Sekka`）に置き、`LICENSE` をライセンスの画面に出す。

## Intent coverage

- SC1
- SC4
- SC8

## Acceptance criteria

1. SC1: `sekka.iss` が `PrivilegesRequired=admin`（E3）・64 ビットのモードで、`LICENSE`（GPL-3.0-or-later）をライセンスの画面に出し、x64 の TIP・サーバ・設定 exe・`master-dict.db`・`LICENSE`・`DICTIONARY` を `{commonpf64}\Sekka` に、x86 の TIP を `{commonpf32}\Sekka` に置き、両方の TIP を `regserver`（`DllRegisterServer`）で登録し、HKLM の Run にサーバを書き、元の利用者の権限で `sekka-server.exe --add-profile` を呼んでからサーバを起こし、入力方式の一覧に出ないときの案内を日本語で出す。TSF のキーを直に書かず（N5）、ネットワークにつながない（N4）。`tools/tests/test_windows_installer.py` の `test_sc1_*`・`test_n4_*`・`test_n5_*` が緑。
2. SC4: スタートメニューに「Sekka の設定」（`{app}\sekka-settings.exe`）があり、`runas`・昇格を伴わない（N8）。`test_n8_*` が緑。
3. SC8: ルート CI の `windows-sekka` ジョブが、ci.yml の1か所に固定した版の Inno Setup を入れて版をログに出し、`windows-sekka/Cargo.toml` の版を `/DAppVersion=` に渡して `sekka.iss` から setup.exe を作り、artifact `windows-sekka-setup` に上げる。既存の段・artifact は変わらず、`test_ci_*` と `test_public_workflows.py` が緑。
4. SC1: `sekka-server.exe --add-profile`・`--remove-profile` が `sekka_protocol::INPUT_PROFILE` で `InstallLayoutOrTip` を呼び（成功 0・失敗 1・引数の誤り 2、サーバとしては動かない）、`cli.rs` の単体テスト（名前に `profile` を含む）が引数の読み取りと拒みを確かめ、`INPUT_PROFILE` の形を protocol のテストが、TIP の GUID との一致を TIP の Windows のテストが縛る。

## Verify

```bash
set -e; export LC_ALL=C; I=windows-sekka/installer/sekka.iss ; test -f "$I"; grep -qiE '^[[:space:]]*PrivilegesRequired[[:space:]]*=[[:space:]]*admin[[:space:]]*$' "$I"; grep -qiE '^[[:space:]]*ArchitecturesInstallIn64BitMode[[:space:]]*=' "$I"; grep -qiE '^[[:space:]]*LicenseFile[[:space:]]*=' "$I"; grep -qF -- '--add-profile' "$I"; grep -qiF 'runasoriginaluser' "$I"; grep -qF 'pub const INPUT_PROFILE: &str = "0411:{E33736E7-1F00-45E5-A275-BA13BCDBD607}{CEF5A5CD-D367-46D4-B5DD-B2ECD7FD715F}";' windows-sekka/protocol/src/lib.rs ; for a in --add-profile --remove-profile; do grep -qF -- "\"$a\"" windows-sekka/server/src/cli.rs || { echo "cli.rs lacks $a"; exit 1; }; done; grep -qF 'InstallLayoutOrTip' windows-sekka/server/src/profile.rs ; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_installer.py tools/tests/test_windows_dictionary.py tools/tests/test_public_workflows.py; C="$(python3 -m pytest -p no:cacheprovider -q --collect-only tools/tests/test_windows_installer.py)"; for p in test_sc1_ test_n4_ test_n5_ test_n8_ test_ci_; do printf "%s\n" "$C" | grep -qF "::$p" || { echo "missing $p tests"; exit 1; }; done; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-server --lib -- --list 2>/dev/null)"; printf "%s\n" "$L" | grep -qE "cli::tests::[A-Za-z0-9_]*profile[A-Za-z0-9_]*: test$" || { echo "no cli test for the profile flags"; exit 1; }; echo ok'
```
<!-- setup.exe の作成（iscc）と Inno Setup の版、`InstallLayoutOrTip` の呼び出し、TIP の GUID との一致のテストの合否は Windows の CI の windows-sekka ジョブでだけ出る。手元では sekka.iss の静的な検査・CI の定義・cli の単体テスト・Windows のターゲットの clippy を確かめる。入れた setup.exe の振る舞いは T004・T005 の先行確認が証拠。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T002: 実装。`windows-sekka/installer/sekka.iss`（UTF-8 BOM 付き・LF。`/D` の AppVersion・SourceDir・BinDir・X86Dir・DictDir を `#ifndef … #error` で必須にし、AppId は新しい固定の GUID `1252DF7D-78EE-4685-AFA6-6C68BBC663EB`、`[Messages]` の FinishedLabel・FinishedLabelNoIcons にサインインし直し・Win+Space の案内、`[Icons]` は `{autoprograms}\Sekka の設定`）、`sekka_protocol::INPUT_PROFILE`（Verify の grep の1行のために `#[rustfmt::skip]`）と protocol の形のテスト、TIP の `#[cfg(all(test, windows))]` の一致のテスト、サーバの `Action`・`--add-profile`/`--remove-profile`（cli の単体テスト `the_profile_flags_are_read`・`the_profile_flags_take_no_other_argument`）、`server/src/profile.rs`、ルート CI の windows-sekka ジョブに `env: INNO_SETUP_VERSION: 6.5.4`・「Install Inno Setup」（choco、ISCC.exe の ProductVersion をログに出し違えば落ちる）・「Build the installer (setup.exe)」（pwsh、tomllib で Cargo.toml の版）・artifact `windows-sekka-setup` の段を既存の2つの upload の後に足した。`tools/tests/test_windows_installer.py`（test_sc1_*・test_n4_*・test_n5_*・test_n8_*・test_ci_*）。
- 2026-12-12 — build_T002: Approach からの逸脱（記録）: `windows::Win32::UI::TextServices::InstallLayoutOrTip` は windows 0.62.2 に存在しない（input.dll の関数で import library も無い）。`profile.rs` で `windows::core::link!("input.dll" "system" fn InstallLayoutOrTip(psz: PCWSTR, dwflags: u32) -> BOOL)`（windows-core が再公開する raw-dylib のリンク）で宣言し、`ILOT_UNINSTALL = 1` を自前の定数にした。`unsafe` はその呼び出しの1か所で直前に `// SAFETY:`。新しい feature は要らず `server/Cargo.toml` と `Cargo.lock` は変えていない。Inno Setup の版は chocolatey に 6.4.3 が無いので 6.5.4 にした。setup.exe の作成・InstallLayoutOrTip の呼び出し・TIP の一致のテストの合否は Windows の CI でだけ出る。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
       Running tests/appcontainer.rs (target/debug/build/sekka-server/5c734594173b809f/out/appcontainer-5c734594173b809f)
       Running tests/candidates.rs (target/debug/build/sekka-server/7b942871cc3afea4/out/candidates-7b942871cc3afea4)
       Running tests/full_dict.rs (target/debug/build/sekka-server/25c5146952194823/out/full_dict-25c5146952194823)
       Running tests/registration.rs (target/debug/build/sekka-server/af57a615184daa9e/out/registration-af57a615184daa9e)
       Running tests/reload.rs (target/debug/build/sekka-server/7f565c3e7fc5a43b/out/reload-7f565c3e7fc5a43b)
       Running tests/sessions.rs (target/debug/build/sekka-server/e4e6830b0aab78b2/out/sessions-e4e6830b0aab78b2)
       Running tests/settings.rs (target/debug/build/sekka-server/409d40db5a08894b/out/settings-409d40db5a08894b)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/ac00aee87679fa66/out/sekka_settings-ac00aee87679fa66)
       Running unittests src/main.rs (target/debug/build/sekka-settings/8bd5d6564bc4d695/out/sekka_settings-8bd5d6564bc4d695)
       Running tests/keyname.rs (target/debug/build/sekka-settings/ac071c16a94e3641/out/keyname-ac071c16a94e3641)
       Running tests/resource.rs (target/debug/build/sekka-settings/ffb3dee872ae4ffb/out/resource-ffb3dee872ae4ffb)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/de32d73f468a06f5/out/sekka_tip-de32d73f468a06f5)
       Running tests/client.rs (target/debug/build/sekka-tip/093a47ea26947208/out/client-093a47ea26947208)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
