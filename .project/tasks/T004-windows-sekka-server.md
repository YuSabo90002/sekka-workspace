---
id: T004
title: windows-sekka を新設し、x64 の辞書サーバ（libsekka を rlib でリンク・所有スレッド・利用者ごとの SDDL 付きパイプ）とプロトコル、[patch]、ルート CI の windows-sekka ジョブ（打鍵表と AppContainer の接続）を作る
wave: 1
deps: [T001, T002, T003]
status: done
agent: build_T004
base: e26b379c3acab6b9f8321c71dcb414bf2473ce17
worktree: null
task_branch: null
files:
  - .cargo/config.toml
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/rustfmt.toml
  - windows-sekka/clippy.toml
  - windows-sekka/protocol
  - windows-sekka/server
  - windows-sekka/server/Cargo.toml
  - windows-sekka/server/tests/sessions.rs
  - windows-sekka/server/tests/appcontainer.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/testsupport
  - windows-sekka/testsupport/src/main.rs
  - .github/workflows/ci.yml
  - tools/tests/test_public_workflows.py
---

# T004 — windows-sekka を新設し、x64 の辞書サーバ（libsekka を rlib でリンク・所有スレッド・利用者ごとの SDDL 付きパイプ）とプロトコル、[patch]、ルート CI の windows-sekka ジョブ（打鍵表と AppContainer の接続）を作る

## Context

Windows 版は、各アプリのプロセスに入る薄い TIP（T005）と、利用者ごとに1つだけ Medium の整合性で動く辞書サーバ（この task）に分ける。サーバが libsekka を rlib で静的にリンクして `sekka::capi::sekka_*` だけを呼び、マスター辞書の mmap とユーザー辞書（sled、既定 `%APPDATA%\Sekka\user-dict.db`）を1プロセスだけで開き、TIP の接続ごとに libsekka の context を1つ持つ。libsekka の状態（Send/Sync の無い `Dictionary` を含む）は1本の所有スレッドだけが持ち、パイプの入出力スレッドとはメッセージで受け渡す。パイプは `\\.\pipe\` 直下の利用者 SID を含む名前で、SDDL は DACL に AC（ALL APPLICATION PACKAGES）・SY・BA・利用者 SID への許可、SACL に Low の必須ラベル（program SYNTHESIS「プロセス構成とユーザー辞書の共有」、CorvusSKK・Mozc・PIME と同じ形）。windows crate は 0.62 系に固定し `Cargo.lock` をコミット、GPL-3.0-or-later。`windows-sekka/` の Cargo.toml は公開 libsekka の版タグ（`v0.13.0`）への git 依存とし、ルートの `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"]` で `libsekka/` に差し替える（program SYNTHESIS「libsekka への依存の張り方」）。この task は program の wave-1 blocker のうち (3) パイプと AppContainer、(6) `[patch]`、windows crate 0.62 が Rust 1.100.1 で通るか、を Windows の CI に載せる。T001（憲章 6.2.0）が land した後に `windows-sekka/` の最初のコミットになる。

## Approach

- 構成: `windows-sekka/Cargo.toml` は workspace（members は `protocol`・`server`・`testsupport`。T005 が `tip`、T006 が `tsf-testhost` を足す）。`[workspace.package]` に `license = "GPL-3.0-or-later"`・`edition = "2021"`・`rust-version` は書かなくてよい。`windows` の依存は `[workspace.dependencies]` に 0.62 系（`"0.62"` か `"=0.62.x"`）で1か所に書き、各 crate が `workspace = true` で使う。`rustfmt.toml`・`clippy.toml` は libsekka のものにそろえる。各ファイルの先頭は libsekka と同じ SPDX の注記。コメントは英語。
- `protocol`（crate `sekka-protocol`、lib `sekka_protocol`）: Interface contract のメッセージの型・符号化・`Endpoint`・`pipe_sddl`・`Transport`・`CallError`、`#[cfg(windows)]` の `PipeClient`。OS に依らない部分（符号化と復号、名前と SDDL の組み立て）は Linux で単体テストする。SDDL の単体テスト（名前の頭 `sddl_`）は、文字列に SY・BA・利用者 SID・AC の許可と `S:(ML;;NW;;;LW)` があり、`BU`・`WD`・`AU` が無いことを確かめる（N2 judgment: パイプの SDDL が AC・SY・BA・利用者 SID と Low のラベルだけで、BU・WD（Everyone）・AU を含まないことを最終レビューがコードで確かめる）。符号化の往復の単体テストは名前の頭 `frame_`。符号化の形式は protocol の中に閉じる（serde_json などでよい）。
- `PipeClient`（`#[cfg(windows)]`）: `CreateFileW` で開き、メッセージモード、重ねた I/O と待ちで呼び出しごとの時間切れを守る。時間切れのときは I/O を取り消して接続を閉じ、以後の呼び出しは `CallError::Disconnected`（遅れて届く応答で後の打鍵がずれないように）。パイプが無ければすぐ `Disconnected` を返し、待たない。
- `server`（crate `sekka-server`、lib `sekka_server`、bin `sekka-server`）:
  - 本番のコードが呼ぶ libsekka は `sekka::capi::sekka_*`（と定数）だけ（program SYNTHESIS。Verify が `sekka::` の他のモジュールの使用を探す）。テストのコードは辞書の fixture を作るのに `sekka::dictionary::dict_format::write_dict` を使ってよい。
  - 所有スレッド（`owner.rs`）が libsekka の辞書と全 context を持つ。接続（パイプでもプロセス内でも）は要求を channel で所有スレッドへ送り、応答を待つ。`unsafe impl Send/Sync` を書かない。
  - 要求の扱い（`session.rs`）: `Hello` は版を照らして `Response::Hello`（マスター辞書を開けなかったら `notice` に日本語の1行）。`TestKey` は `sekka_keysym_from_windows_key` で写して `sekka_context_query_key` の答えを `Verdict` に。`ProcessKey` は写して `sekka_context_handle_key`、`sekka_context_poll_output`（全部）・`sekka_context_take_forward_key`・`sekka_context_get_preedit`・`sekka_context_get_preedit_cursor_pos` を `Output` に。写せないキーは `Verdict::Pass`・`eaten: false` の `Output`。`Reset` は `sekka_context_finalize_for_reset` の後の確定文字列を `Output` で返し、プリエディットを空にする。接続が切れたら context を解き、ユーザー辞書を保存する。サーバを止めるときも保存する。変換キーは既定（Ctrl+j）のまま（設定は M004）。
  - 辞書（`paths.rs`）: マスター辞書の既定は exe と同じフォルダの `master-dict.db`、ユーザー辞書の既定は `%APPDATA%\Sekka\user-dict.db`（フォルダが無ければ作る）。どちらも CLI で差し替えられる。マスター辞書を開けなくてもサーバは動き続け、`Hello` の `notice` で知らせる（憲章 III）。
  - パイプのサーバ（`pipe_server.rs`、`#[cfg(windows)]`）: `Endpoint::for_user` の名前、`pipe_sddl` を `ConvertStringSecurityDescriptorToSecurityDescriptorW` で記述子にして `CreateNamedPipeW`（メッセージモード、`PIPE_REJECT_REMOTE_CLIENTS`）。接続ごとに入出力のスレッド。利用者ごとに1つだけ動く: 同じ `Endpoint` のサーバが既に居れば（名前付きの mutex `instance_name` か最初のパイプのインスタンスで判定）すぐ 0 で終わる（E10 の土台。E10 のテストは T005）。release のビルドでコンソールの窓を出さない（`windows_subsystem = "windows"` など）。Linux では bin は「Windows 専用」と出して 0 以外で終わってよい（workspace が Linux でビルドとテストできること）。
  - `unsafe` は Win32 と `sekka::capi` の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 6.2.0 原則 I）。
  - 打った文字・プリエディット・確定した文字をファイル・ログ・標準出力・ネットワークに出さない（N1 judgment: TIP とサーバのコードに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる）。
- テスト:
  - `windows-sekka/server/tests/common/mod.rs`: 小さなマスター辞書を一時フォルダに作る（`write_dict`。かんじ→漢字・感じ・幹事、かんj→感、おこなu→行 など fcitx5-sekka の README の打鍵表（`fcitx5-sekka/README.md:14-20`）が通る見出し）、`KeyInput` の打鍵列を作る小道具、`sekka-server.exe` の場所（テストの exe の `current_exe()` の親の親、つまり同じ target のプロファイルのフォルダ）。
  - `windows-sekka/server/tests/sessions.rs`: 同じテストの本体を、プロセス内の接続（`Server::connect_in_process`、全 OS）と、`#[cfg(windows)]` では実のサーバ（`sekka-server.exe --endpoint-suffix <テストごと> --master-dict ... --user-dict ...` を起こす）に `PipeClient` でつないだ接続の両方で回す。打鍵表（名前の頭 `keystroke_table_`）: `kanji`/`Kanji`/`kanJi`/`OkonaU`/`KAnji` + Ctrl-J のプリエディットが README の表と同じ（かんじ・漢字・感じ・行う・漢字）で、続く Enter で確定して `forward: true`（確定してから素通し）。E14（名前の頭 `e14_`）: 2つの接続が同時につないで交互に打っても、プリエディットは接続ごとに別で混ざらない（E14 held-out: 2つのクライアントが同時につないで交互に打っても、プリエディットはクライアント（TIP の文脈）ごとに別で混ざらない。サーバの統合テストで縛る）。
  - `windows-sekka/server/tests/appcontainer.rs`（`#[cfg(windows)]`、Windows の CI で走る）: 実のサーバを起こし、`testsupport` の `sekka-pipe-probe.exe` を `CreateAppContainerProfile` で作った AppContainer の中に起こして、パイプにつながり `Hello` と `Kanji` + Ctrl-J が通ることを確かめる（probe の exe とそのフォルダに `icacls` などで ALL APPLICATION PACKAGES の読み取りと実行を足す必要がある）。プロファイルは終わりに消す。probe は AppContainer の中から子のプロセスを起こし、子のトークンが AppContainer か・整合性の RID を `[SPIKE] child-token appcontainer=<bool> integrity=0x<rid>` の1行で標準出力に出す（記録だけで合否に入れない。SC10 の「AppContainer から起こした子のトークン」の材料）。
- `testsupport`（crate `sekka-testsupport`、`publish = false`、bin `sekka-pipe-probe`）: 上の probe。Linux では何もせず 0 以外で終わってよい。
- `.cargo/config.toml`（ルート、公開サブツリーの外）: `[patch."https://github.com/YuSabo90002/libsekka"]` に `sekka = { path = "libsekka" }`。`windows-sekka/server/Cargo.toml` の依存は `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.13.0" }`。手元の libsekka で `cargo metadata` の `sekka` の source が無し（path）で manifest が `libsekka/Cargo.toml` になる。`libsekka/` の中での cargo（build・test・cinstall）が今までどおり通ること（使われない patch の警告は出てよい。patch を公開サブツリーの中に移さない）。git の依存の初回の解決でネットワークが要るなら coder の実行で取り込む（以後の Verify は `--offline`）。
- ルート `.github/workflows/ci.yml` に job id `windows-sekka` を `libsekka-windows` の後に足す: `runs-on: windows-latest`、`defaults.run.working-directory: windows-sekka`、checkout、`dtolnay/rust-toolchain@master`（1.100.1、clippy・rustfmt）、`cargo fmt --all --check`・`cargo clippy --workspace --all-targets --locked -- -D warnings`・`cargo build --workspace --locked`・`cargo build --workspace --release --locked`・`cargo test --workspace --locked`（build を test より先に、同じプロファイルで。テストが `sekka-server.exe` を使う）、`[patch]` が効いていることを `cargo metadata --locked --format-version 1` で確かめる手順（`sekka` の source が null）、`actions/upload-artifact@v4` で `windows-sekka/target/release/*.exe` と `windows-sekka/target/release/*.dll` を上げる（作者が仮想環境に運ぶ。T005 の DLL も同じ glob で上がる）。`continue-on-error` なし。既存のジョブと `on:` は変えない。`tools/tests/test_public_workflows.py::test_root_ci_jobs` の並びに `"windows-sekka"` を足す（T002 の Interface contract の並び）。
- libsekka・fcitx5-sekka・`e2e/` は触らない。版上げ・公開・`tools/mirror.sh` の変更はしない（M006）。

## Interface contract

- ルート CI の job id の並び（`tools/tests/test_public_workflows.py::test_root_ci_jobs` が固定する）: `["libsekka", "fcitx5-sekka", "commitlint", "tools-tests", "e2e", "nix", "libsekka-windows", "windows-sekka", "windows-sekka-tsf"]`。T002 が `libsekka-windows`、T004 が `windows-sekka`、T006 が `windows-sekka-tsf` をこの順で末尾に足し、足すたびに同じテストの期待の並びも足す。既存の6つの job の中身と `on:` は誰も変えない。
- `libsekka/src/capi.rs` に足す（T004 の辞書サーバが `sekka::capi::*` として呼ぶ）:
  ```rust
  /// Verdicts of `sekka_context_query_key`.
  pub const SEKKA_KEY_PASS: c_int = 0;
  pub const SEKKA_KEY_EAT: c_int = 1;
  pub const SEKKA_KEY_COMMIT_AND_FORWARD: c_int = 2;

  /// `keys` holds `count` (keysym, modifiers) pairs flattened: keys[2*i] = keysym, keys[2*i+1] = modifiers.
  pub unsafe extern "C" fn sekka_context_set_trigger_keys(
      ctx: *mut SekkaContextFfi, keys: *const u32, count: usize) -> c_int;
  pub unsafe extern "C" fn sekka_context_handle_key(
      ctx: *mut SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_context_query_key(
      ctx: *const SekkaContextFfi, keysym: u32, modifiers: u32, is_release: c_int) -> c_int;
  pub unsafe extern "C" fn sekka_keysym_from_windows_key(
      vk: u32, scan_code: u32, extended: c_int, ch: u32, ch_plain: u32, modifiers: u32,
      out_keysym: *mut u32, out_modifiers: *mut u32) -> c_int;
  ```
- 意味:
  - `sekka_context_set_trigger_keys`: `count` 個の (keysym, modifiers) の組を変換キーの集合にする（0〜16 個、0 は変換キーなし）。適用したら 1。NULL の ctx、`count > 0` で NULL の配列、範囲外の `count`、パニックは 0 で前の集合のまま。新しい context は Ctrl+j（`(0x6A, 0x4)`）だけ。修飾なしの Space が集合にあるかを SandS の `space_is_trigger` に反映する。
  - `sekka_context_handle_key`: 変換キーの判定・SandS の Space の先回しを含む押下・離しの入口。戻り値は消費したら 1、しなかったら 0（NULL・パニックは 0）。確定文字列は `sekka_context_poll_output`、転送は `sekka_context_take_forward_key`、プリエディットは `sekka_context_get_preedit`・`sekka_context_get_preedit_cursor_pos`（UTF-8 のバイト位置）で取る（既存の関数のまま）。
  - `sekka_context_query_key`: 同じ状態で `sekka_context_handle_key` を呼んだら、戻り値 0 → `SEKKA_KEY_PASS`、戻り値 1 で転送のフラグなし → `SEKKA_KEY_EAT`、戻り値 1 で転送のフラグあり → `SEKKA_KEY_COMMIT_AND_FORWARD` を返す。状態・辞書・学習を変えない。NULL・パニックは `SEKKA_KEY_PASS`。
  - `sekka_keysym_from_windows_key`: `vk` は Windows の仮想キー（wParam）、`scan_code` は lParam の bit 16〜23、`extended` は lParam の bit 24、`ch` は修飾そのままの `ToUnicodeEx` の文字（UTF-32、無ければ 0、VK_PACKET はその文字）、`ch_plain` は Ctrl・Alt を落としたキー状態での `ToUnicodeEx` の文字（無ければ 0）、`modifiers` は Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40。`handle_key`・`query_key` に渡す keysym と修飾を `out_*` に書いて 1。keysym の無いキー・NULL の出力・パニックは 0 で `out_*` に書かない。OS の API を呼ばない。
- crate `sekka-protocol`（`windows-sekka/protocol`、lib `sekka_protocol`。T005 が使う）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 1;
  pub struct KeyInput { pub vk: u32, pub scan_code: u32, pub extended: bool, pub is_release: bool,
                        pub modifiers: u32, pub ch: u32, pub ch_plain: u32 }
  pub enum Request { Hello { version: u32 }, TestKey(KeyInput), ProcessKey(KeyInput), Reset }
  pub enum Verdict { Pass, Eat, CommitThenForward }
  pub struct Output { pub eaten: bool, pub forward: bool, pub commit: String,
                      pub preedit: String, pub cursor: u32 /* UTF-8 byte offset */ }
  pub enum Response { Hello { version: u32, notice: Option<String> }, Verdict(Verdict),
                      Output(Output), Error(String) }
  pub fn encode_request(r: &Request) -> Vec<u8>;   pub fn decode_request(b: &[u8]) -> Result<Request, String>;
  pub fn encode_response(r: &Response) -> Vec<u8>; pub fn decode_response(b: &[u8]) -> Result<Response, String>;
  pub enum CallError { Timeout, Disconnected, Protocol(String) }
  pub trait Transport { fn call(&mut self, request: &Request, timeout: std::time::Duration)
                            -> Result<Response, CallError>; }
  pub struct Endpoint { pub pipe_name: String, pub instance_name: String }
  impl Endpoint { pub fn for_user(user_sid: &str, suffix: Option<&str>) -> Endpoint; }
  pub fn pipe_sddl(user_sid: &str) -> String;
  #[cfg(windows)] pub fn current_user_sid() -> Result<String, CallError>;
  #[cfg(windows)] pub struct PipeClient;
  #[cfg(windows)] impl PipeClient { pub fn connect(endpoint: &Endpoint, timeout: std::time::Duration)
                                        -> Result<PipeClient, CallError>; }
  #[cfg(windows)] impl Transport for PipeClient {}
  ```
  `Verdict` は `SEKKA_KEY_*` と1対1（Pass=0・Eat=1・CommitThenForward=2）。1つの接続が libsekka の context 1つ。`PipeClient` は時間切れの後その接続を閉じ、以後は `Disconnected`。
- crate `sekka-server`（`windows-sekka/server`、lib `sekka_server`、bin `sekka-server`。T005 のテストが dev-dependency と exe で使う）:
  ```rust
  #[derive(Default)]
  pub struct ServerConfig { pub master_dict: Option<std::path::PathBuf>,
                            pub user_dict: Option<std::path::PathBuf>,
                            pub reply_delay: std::time::Duration /* tests only; zero in production */ }
  pub struct Server;
  impl Server { pub fn start(config: ServerConfig) -> Server;
                pub fn connect_in_process(&self) -> InProcessConnection;
                pub fn shutdown(self); }
  pub struct InProcessConnection; // impl sekka_protocol::Transport + Send; drop = close the connection
  ```
  bin の引数: `sekka-server.exe [--master-dict PATH] [--user-dict PATH] [--endpoint-suffix NAME] [--reply-delay-ms N]`。同じ `Endpoint` のサーバが居ればすぐ 0 で終わる。テストは `sekka-server.exe` を、テストの exe の `current_exe()` の親の親（`target/<profile>/`）で探す。CI はテストの前に同じプロファイルで `cargo build --workspace` する。

## Intent coverage

- SC8

## Acceptance criteria

1. SC8（windows-sekka の分）: ルート CI に `windows-sekka` ジョブ（`windows-latest`、working-directory `windows-sekka`、fmt・`clippy --workspace --all-targets --locked -- -D warnings`・`build --workspace`（debug と release）・`test --workspace --locked`・`cargo metadata` で `[patch]` を確かめる手順・artifact の upload、`continue-on-error` なし）があり、その test が打鍵表を実のサーバにパイプで流すテストと AppContainer の中のクライアントからの接続のテストを含む。`windows-sekka` が `[patch]` で手元の `libsekka/` を使う（手元の `cargo metadata` で `sekka` の source が null・manifest が `libsekka/Cargo.toml`）。既存のジョブと `on:` は base と同じ。Windows での緑はこの PR の CI が証拠。
2. E14（held-out）: `windows-sekka/server/tests/sessions.rs` の名前の頭 `e14_` のテストが、2つのクライアントが同時につないで交互に打っても、プリエディットはクライアント（TIP の文脈）ごとに別で混ざらないことを確かめる。Linux ではプロセス内の接続で、Windows の CI では実のパイプでも走る。
3. 打鍵表のテスト（`keystroke_table_`）が README の表（kanji・Kanji・kanJi・OkonaU・KAnji + Ctrl-J）と同じプリエディットを出し、Enter で確定して `forward: true` になる（Linux とプロセス内、Windows では実のパイプ）。
4. N2: `pipe_sddl` の単体テスト（`sddl_`）が AC・SY・BA・利用者 SID の許可と Low の必須ラベルだけで、`BU`・`WD`・`AU` が無いことを確かめる。
5. windows crate は 0.62 系に固定され、`windows-sekka/Cargo.lock` がコミットされ、各 crate の license が `GPL-3.0-or-later`。本番のサーバのコードは libsekka を `sekka::capi` 経由でだけ呼ぶ。`TcpStream`・`TcpListener`・`UdpSocket` を使わない。
6. Linux で `cargo fmt --all --check`・`cargo clippy --workspace --all-targets -- -D warnings`（ホストと `--target x86_64-pc-windows-msvc` の両方）・`cargo test --workspace` が緑。`libsekka/` での `cargo build`・`cargo test --no-run` がルートの `.cargo/config.toml` の下でも通る。`tools/tests/test_public_workflows.py` が通る。
7. AppContainer の probe が子のトークンを `[SPIKE] child-token ...` の1行で出す（記録だけ）。

## Verify

```bash
set -e
export LC_ALL=C && test -f windows-sekka/Cargo.lock && grep -qF '[patch."https://github.com/YuSabo90002/libsekka"]' .cargo/config.toml && test -z "$(grep -rnE 'sekka::(context|dictionary|key_options|key_map|candidate|romaji|conversion|hint|fuzzy|kana_romaji|roman_index|symspell)' windows-sekka/server/src)" && test -z "$(grep -rnE --exclude-dir=target 'TcpStream|TcpListener|UdpSocket' windows-sekka)" && grep -qF 'fn e14_' windows-sekka/server/tests/sessions.rs && grep -qF 'CreateAppContainerProfile' windows-sekka/server/tests/appcontainer.rs && grep -qF '[SPIKE] child-token' windows-sekka/testsupport/src/main.rs && nix develop --command python3 -c "
import tomllib, subprocess, json, os, yaml
ws = tomllib.load(open('windows-sekka/Cargo.toml', 'rb'))
for m in ['protocol', 'server', 'testsupport']:
    assert m in ws['workspace']['members'], m
assert ws['workspace']['package']['license'] == 'GPL-3.0-or-later'
win = ws['workspace']['dependencies']['windows']
ver = win if isinstance(win, str) else win['version']
assert ver.lstrip('=^~').startswith('0.62'), ver
lock = tomllib.load(open('windows-sekka/Cargo.lock', 'rb'))
assert any(p['name'] == 'windows' and p['version'].startswith('0.62.') for p in lock['package'])
srv = tomllib.load(open('windows-sekka/server/Cargo.toml', 'rb'))
dep = srv['dependencies']['sekka']
assert dep['git'] == 'https://github.com/YuSabo90002/libsekka' and dep['tag'] == 'v0.13.0', dep
md = json.loads(subprocess.run(['cargo', 'metadata', '--offline', '--locked', '--format-version', '1'], cwd='windows-sekka', capture_output=True, text=True, check=True).stdout)
s = [p for p in md['packages'] if p['name'] == 'sekka']
assert len(s) == 1 and s[0]['source'] is None, s
assert os.path.realpath(s[0]['manifest_path']) == os.path.realpath('libsekka/Cargo.toml'), s[0]['manifest_path']
old = yaml.safe_load(subprocess.run(['git', 'show', '205d4f2132ba1142179e1cbd3caf41fa39fad7ad:.github/workflows/ci.yml'], capture_output=True, text=True, check=True).stdout)
new = yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))
on = lambda w: w.get('on', w.get(True))
assert on(old) == on(new)
for name, job in old['jobs'].items():
    assert new['jobs'].get(name) == job, name
names = list(new['jobs'])
assert names.index('libsekka-windows') < names.index('windows-sekka')
job = new['jobs']['windows-sekka']
assert job['runs-on'] == 'windows-latest' and 'continue-on-error' not in job
assert job.get('defaults', {}).get('run', {}).get('working-directory') == 'windows-sekka'
runs = ' '.join(' '.join(s.get('run', '').split()) for s in job['steps'])
for cmd in ['cargo fmt --all --check', 'cargo clippy --workspace --all-targets --locked -- -D warnings', 'cargo build --workspace --locked', 'cargo build --workspace --release --locked', 'cargo test --workspace --locked', 'cargo metadata']:
    assert cmd in runs, cmd
assert runs.index('cargo build --workspace --locked') < runs.index('cargo test --workspace --locked')
assert any(s.get('uses', '').startswith('actions/upload-artifact@') for s in job['steps'])
" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace); L="$(cd windows-sekka && cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in sddl_ frame_ keystroke_table_ e14_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing test $p"; exit 1; }; done; (cd libsekka && cargo build --offline && cargo test --offline --no-run); python3 -m pytest -p no:cacheprovider -q tools/tests/test_public_workflows.py'
```
<!-- `[patch]` の差し替えは cargo metadata の source=null と manifest の実パスで見る。ci.yml は base の6つの job と on: の不変・windows-sekka の job の中身だけを見るので、T006 が job を足しても落ちない。AppContainer・実のパイプのテストは Windows の CI でだけ走る（手元では windows のターゲットの clippy でコンパイルだけ確かめる）。 -->

Heavy: yes

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — orchestrator: Interface contract の `libsekka/src/capi.rs` の rust ブロックが途切れていた計画の欠けを直し、T003 と同じ4つのシグネチャを足してブロックを閉じた（T003 の Log の Orchestrator answer を参照）。
- 2026-12-08 — coder (build_T004): 実装。`windows-sekka/` の workspace（`protocol`・`server`・`testsupport`、windows `=0.62.2`、GPL-3.0-or-later、`Cargo.lock`）、ルートの `.cargo/config.toml` の `[patch]`（手元の `cargo metadata` で `sekka` の source が null・manifest が `libsekka/Cargo.toml`）、`sekka-protocol`（型・serde_json の符号化・`Endpoint`・`pipe_sddl`＝`D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;<user>)(A;;GRGW;;;AC)S:(ML;;NW;;;LW)`・`Transport`・`CallError`・`#[cfg(windows)]` の `PipeClient`（重ねた I/O、時間切れで取り消して閉じ以後 `Disconnected`、パイプが無ければすぐ `Disconnected`）と `current_user_sid`）、`sekka-server`（所有スレッド `owner.rs`、`session.rs` は `sekka::capi::sekka_*` だけ、`paths.rs`、`cli.rs`、`pipe_server.rs`（mutex `instance_name` と `FILE_FLAG_FIRST_PIPE_INSTANCE` で利用者ごとに1つ、`PIPE_REJECT_REMOTE_CLIENTS`）、release は `windows_subsystem = "windows"`）、`reply_delay` は `Hello` 以外の要求に掛ける（T005 の E8 が Hello で落ちないように）。テスト: `sessions.rs`（`keystroke_table_`・`e14_`・Reset・写せないキー、プロセス内と `#[cfg(windows)]` の実のパイプ）、`appcontainer.rs`（`CreateAppContainerProfile`・`icacls` で AC に RX・probe の stdout を CI の log に出す）、probe の `[SPIKE] child-token` の行。ルート CI に `windows-sekka` ジョブ（test は `-- --show-output` で probe の報告を log に残す）、`test_root_ci_jobs` に `"windows-sekka"`。
- 2026-12-08 — coder (build_T004): 注記（T005 も影響を受ける）: Rust 1.100.1 の cargo は新しい build-dir の配置で、テストの exe が `target/<profile>/build/<package>/<hash>/out/` に出る（手元で確認）。Interface contract の「`current_exe()` の親の親」は `target/<profile>/` にならないので、`tests/common/mod.rs::target_dir` は `current_exe()` の祖先から `sekka-server.exe` のあるフォルダを探す形にした（意図の `target/<profile>/` は同じ。見つからなければ親の親）。`common::target_dir_holds_the_server_exe` が Linux で確かめる。
- 2026-12-08 — coder (build_T004): Verify（`dispatch_driver.py verify --task-id T004`）: pass（exit 0）。Windows の実のパイプ・AppContainer のテストは Linux では windows のターゲットの clippy でコンパイルだけ確かめた。Windows での合否は PR の CI。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
     Compiling criterion-plot v0.5.0
     Compiling clap v4.6.0
     Compiling tempfile v3.27.0
     Compiling serde_json v1.0.149
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling regex v1.12.3
     Compiling tinytemplate v1.2.1
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
     Compiling half v2.7.1
     Compiling ciborium-ll v0.2.2
     Compiling ciborium v0.2.2
     Compiling criterion v0.5.1
      Finished `test` profile [unoptimized + debuginfo] target(s) in 5.73s
    Executable unittests src/lib.rs (target/debug/build/sekka/527ee6841fd4ebc9/out/sekka-527ee6841fd4ebc9)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/8f1a9af0e269fbf7/out/sekka_dict_tool-8f1a9af0e269fbf7)
    Executable tests/realtime_guide.rs (target/debug/build/sekka/74d59772dfec7c22/out/realtime_guide-74d59772dfec7c22)
    Executable tests/romaji_debt.rs (target/debug/build/sekka/ca6bada1239c5c12/out/romaji_debt-ca6bada1239c5c12)
    Executable tests/slash_separator.rs (target/debug/build/sekka/0b33801f2fbc85c1/out/slash_separator-0b33801f2fbc85c1)
    Executable tests/uppercase_rescue.rs (target/debug/build/sekka/e4228529aa108e47/out/uppercase_rescue-e4228529aa108e47)
  ```
