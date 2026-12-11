---
id: T006
title: IMM32 で動き、届いたキーと IME のメッセージ（WM_KEYDOWN・WM_KEYUP・WM_CHAR・WM_IME_*）を VK と文字のコードとともに自分の窓に出すだけの診断アプリ sekka-imm-probe を足し、Windows の CI で x64 と x86 にビルドして artifact に入れる
wave: 3
deps: []
status: done
agent: build_T006
base: 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/imm-probe/Cargo.toml
  - windows-sekka/imm-probe/src/main.rs
  - windows-sekka/imm-probe/src/describe.rs
  - .github/workflows/ci.yml
---

# T006 — IMM32 の診断アプリ `sekka-imm-probe`

## Context

作者の手確認（PR #28、2026-12-10）で、Notepad++ 8.9.9.1 の 32 ビット版（IMM32 互換の層 CUAS の文脈）では `Kanji` + Ctrl-J の後の Enter が確定はするが改行が入らず、Tab は届いた。調べ（`.project/plan/enter-imm32-investigation.md`）の本命の仮説は「CUAS では Test 段で TRUE を返したキーの `WM_KEYDOWN` が `VK_PROCESSKEY`（0xE5）に置き換わり、本番段で FALSE を返しても元のキーに戻らない」だが、Tab が届く理由は未確定で、Windows の一次資料は無い。T005 が案 A（その文脈に限り Test 段で確定して FALSE）で直す。SYNTHESIS の Settled「IMM32 互換の文脈の素通し」で、同時に、IMM32 で動き届いたキーのメッセージを自分の窓に出すだけの診断アプリを CI の artifact に足し、作者の手確認1回で Enter の直りと Enter・Tab の届き方を記録すると決めた。案 A で直らなければ、その記録をもとに案 B（本番段で食べて同じ窓へ PostMessage）を相談する。Spy++ は仮想環境に無い（Visual Studio が要る）ので、自前の小さなアプリにする。CUAS のキーの経路はハードウェアの入力が `ImmProcessKey` を通る必要があり、CI では動かして確かめられない（ビルドと単体テストだけ）。

## Approach

- 新しい crate `windows-sekka/imm-probe/`（package 名 `sekka-imm-probe`、bin 名 `sekka-imm-probe`、`publish = false`、workspace の version・edition・license・authors を継ぐ、SPDX の頭書きは既存の crate と同じ）を `windows-sekka/Cargo.toml` の workspace の members に足し、`windows-sekka/Cargo.lock` を合わせる（`cargo` の offline で更新する。新しい外部の crate を足さない。使ってよいのは workspace の `windows`〔features は要るものを crate 側で足す〕だけで、`sekka`・`sekka-protocol`・`sekka-tip` には依らない）。
- Windows では、TSF を使わない普通の Win32 のトップレベルの窓1つ（`RegisterClassW`・`CreateWindowExW`、メッセージループは Notepad++ と同じ `GetMessageW` → `TranslateMessage` → `DispatchMessageW`）。`CoInitialize`・`ITfThreadMgr` など TSF の API を呼ばない。`ImmDisableIME`・`ImmAssociateContext` などで IME を変えない（CUAS で Sekka が IMM32 の IME として働く状態を作るため）。
- 窓のプロシージャは、受けた `WM_KEYDOWN`・`WM_KEYUP`・`WM_SYSKEYDOWN`・`WM_SYSKEYUP`・`WM_CHAR`・`WM_SYSCHAR`・`WM_IME_SETCONTEXT`・`WM_IME_STARTCOMPOSITION`・`WM_IME_COMPOSITION`・`WM_IME_ENDCOMPOSITION`・`WM_IME_NOTIFY`・`WM_IME_CHAR`・`WM_IME_KEYDOWN`・`WM_IME_KEYUP`・`WM_IME_REQUEST` を1行ずつ記録して窓を描き直し、どれも `DefWindowProcW` に渡す（既定の IME の処理で `WM_IME_COMPOSITION` の結果が `WM_IME_CHAR`・`WM_CHAR` になるようにする）。キーの処理（改行を入れるなど）はしない。
- 描画は GDI（`WM_PAINT` で `TextOutW` など）。DPI を宣言しない。窓の中身は Interface contract の形。行は新しいものを下に、最新の 40 行ほどを持つ（古い行は捨てる）。
- 出力は自分の窓だけ: ファイル・レジストリ・ネットワーク・標準出力・デバッグ出力（`OutputDebugString`）・クリップボードに何も出さない。読みもしない。
- 行の組み立て（メッセージの番号・wParam・lParam から1行の文字列、VK の名前、`WM_IME_COMPOSITION` の lParam の `GCS_*` の名前、`text:` の行の組み立て）は Win32 に依らない純粋な関数にして、どの platform でもコンパイルされるモジュール `windows-sekka/imm-probe/src/describe.rs` に置き（窓とメッセージループは `windows-sekka/imm-probe/src/main.rs`。この3つのファイルのほかに crate のファイルを足さない）、`#[cfg(test)]` の単体テスト（名前は `describe_` で始め、少なくとも3つ: `VK_RETURN` の `WM_KEYDOWN` の行、`VK_PROCESSKEY` の行、`WM_CHAR` の `U+000D` と `text:` の `<CR>`、`WM_IME_COMPOSITION` の `GCS_RESULTSTR`）で確かめる。Win32 の定数の値（0x0100 など）は、純粋なモジュールでは自分で持ってよい（Linux でもテストするため）。
- Windows でないときの `main` は、既存の `testsupport`・`tsf-testhost` と同じく「Windows でだけ動く」と stderr に出して失敗で終える。`unsafe` は Win32 の FFI の呼び出しだけで、各ブロックの直前に `// SAFETY:` を付ける（憲章 I）。窓のプロシージャでパニックを外へ出さない（`catch_unwind` などで捕まえて `DefWindowProcW` に落とす）。
- `.github/workflows/ci.yml` の `windows-sekka` ジョブ: 既存の x64 の build（`cargo build --workspace --release`）で x64 の `sekka-imm-probe.exe` ができ、今の `windows-sekka-x64` の upload（`target/release/*.exe`）に入る。足すもの: (1) `cargo clippy -p sekka-imm-probe --bins --tests --locked --target i686-pc-windows-msvc -- -D warnings`、(2) `cargo build -p sekka-imm-probe --release --locked --target i686-pc-windows-msvc`、(3) C ランタイムの import の検査の `run` に、i686 の release の出力フォルダ（`sekka_tip.dll` と同じフォルダ）の `sekka-imm-probe.exe` を足す（i686 も `+crt-static`、T001 の `.cargo/config.toml`）、(4) `windows-sekka-x86` の artifact の `path` に、同じ i686 の release の出力フォルダの `sekka-imm-probe.exe` を足す（`sekka_tip.dll` はそのまま）。i686 でテストは回さない（T001 の Verify が `i686` と `cargo test` を同じ run に書くことを落とす）。既存のステップ・ジョブ（`windows-sekka-tsf` ほか）は変えない。
- この task が触る `ci.yml` は wave 1 の T001 の files なので、T001 の Verify（i686 の toolchain、`-p sekka-tip` の i686 の build と clippy、import の検査が x64 の `sekka_tip.dll`・`sekka-server.exe` と i686 の `sekka_tip.dll` を見ること、`windows-sekka-x86` の path に i686 の `sekka_tip.dll`、`windows-sekka-x64` があること）も通す。
- N2 の趣旨（打鍵をファイル・ログ・ネットワークに出さない、M023・M024 の N2 を引き継ぐ）は診断アプリにも当てる。窓に出すのは VK・文字のコードとメッセージの名前で、作者が手で書き写す。

## Interface contract

- 診断アプリ（T006 が作り、T007 の手順書が書く）:
  - exe: `sekka-imm-probe.exe`。x86（`i686-pc-windows-msvc`・release・`+crt-static`）を artifact `windows-sekka-x86` に `sekka_tip.dll` と並べて入れ、x64 を artifact `windows-sekka-x64` に入れる。置き場所は自由で、登録・インストールは要らない。引数なしでダブルクリックで起こす。
  - 窓のタイトル: x86 は `Sekka IMM probe (x86)`、x64 は `Sekka IMM probe (x64)`。
  - 窓の中身: 1行目が `text: ` に続けて、受けた `WM_CHAR` の文字を順に並べたもの（`U+000D` は `<CR>`、`U+0009` は `<TAB>`、そのほかの制御文字は `<U+XXXX>`）。2行目から下がメッセージの行で、新しい行が下。1行の形は `<通し番号> <メッセージ名> <中身>`:
    - キーのメッセージ（`WM_KEYDOWN`・`WM_KEYUP`・`WM_SYSKEYDOWN`・`WM_SYSKEYUP`・`WM_IME_KEYDOWN`・`WM_IME_KEYUP`）: `vk=0xHH <VK の名前> scan=0xHH`（key up と繰り返しはその旨を後ろに足してよい）。VK の名前は少なくとも `VK_RETURN`（0x0D）・`VK_TAB`（0x09）・`VK_PROCESSKEY`（0xE5）・`VK_CONTROL`・`VK_SHIFT`・`VK_MENU`・`VK_ESCAPE`・`VK_BACK`、英字は `VK_A` の形、ほかは空。
    - 文字のメッセージ（`WM_CHAR`・`WM_SYSCHAR`・`WM_IME_CHAR`）: `ch=U+XXXX` と、表示できる文字ならその文字。
    - `WM_IME_COMPOSITION`: `lparam=0x… ` と立っている `GCS_*` の名前（少なくとも `GCS_RESULTSTR`・`GCS_COMPSTR`）を `|` でつないだもの。
    - そのほかの `WM_IME_*`: `wparam=0x… lparam=0x…`。
  - メッセージ名は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION` など）。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6（Windows の CI のジョブが緑のまま、x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査に診断アプリを足す）: workspace に `sekka-imm-probe` があり、Linux と `x86_64-pc-windows-msvc`・`i686-pc-windows-msvc` の clippy が警告ゼロで通る。`ci.yml` の `windows-sekka` ジョブが x86 の `sekka-imm-probe.exe` を i686 の release でビルドし、i686 の clippy にかけ、C ランタイムの import の検査に入れ、`windows-sekka-x86` の artifact に `sekka_tip.dll` と並べて入れる。T001 の Verify の CI の確かめも通る。
2. 診断アプリが Interface contract の形で、受けたキーと IME のメッセージを自分の窓にだけ出し、すべて `DefWindowProcW` に渡す。TSF の API・IME を変える API・ファイル・レジストリ・ネットワーク・標準出力（Windows の動作中）・デバッグ出力を使わない。行の組み立ての `describe_` の単体テストが3つ以上あり Linux で通る。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/imm-probe/Cargo.toml && D=windows-sekka/imm-probe; test -f "$D/Cargo.toml" && grep -qE '^name *= *"sekka-imm-probe"' "$D/Cargo.toml" && grep -qE '"imm-probe"' windows-sekka/Cargo.toml && ! grep -nE '^(sekka|sekka-protocol|sekka-tip|sekka-server) *=|sekka-protocol\.workspace' "$D/Cargo.toml" && test -z "$(grep -rnE 'std::fs|std::net|File::|TcpStream|UdpSocket|OutputDebugString|RegSetValue|RegCreateKey|RegOpenKey|RegQueryValue|RegGetValue|RegDeleteKey|RegDeleteTree|CoInitialize|ITfThreadMgr|TextServices|ImmDisableIME|ImmAssociateContext|SetClipboardData|SetProcessDPIAware|SetProcessDpiAwareness|SetThreadDpiAwarenessContext' "$D")" && grep -rqF 'DefWindowProcW' "$D/src" && grep -rqF 'Sekka IMM probe' "$D/src" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 - <<"PY"
import yaml
job = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]["windows-sekka"]
steps = job["steps"]
runs = [s.get("run", "") for s in steps]
p = lambda *parts: "/".join(parts)
exe86 = p("target", "i686-pc-windows-msvc", "release", "sekka-imm-probe.exe")
assert any("build" in r and "-p sekka-imm-probe" in r and "--target i686-pc-windows-msvc" in r and "--release" in r for r in runs), "no i686 build of the probe"
assert any("clippy" in r and "-p sekka-imm-probe" in r and "--target i686-pc-windows-msvc" in r and "-D warnings" in r for r in runs), "no i686 clippy of the probe"
imp = [r for r in runs if "VCRUNTIME" in r]
assert imp and exe86 in imp[0] and p("target", "i686-pc-windows-msvc", "release", "sekka_tip.dll") in imp[0], "import check misses the x86 probe"
ups = [s for s in steps if "upload-artifact" in s.get("uses", "")]
x86 = [s for s in ups if s["with"]["name"] == "windows-sekka-x86"]
assert x86 and exe86 in x86[0]["with"]["path"] and p("i686-pc-windows-msvc", "release", "sekka_tip.dll") in x86[0]["with"]["path"], "windows-sekka-x86 lacks the probe or the TIP"
x64 = [s for s in ups if s["with"]["name"] == "windows-sekka-x64"]
assert x64 and "target/release/*.exe" in x64[0]["with"]["path"], "windows-sekka-x64 no longer takes every release exe"
assert not any("i686" in r and "cargo test" in r for r in runs), "tests must not run on i686"
print("ci ok")
PY
cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-imm-probe; L="$(cargo test --offline --locked -p sekka-imm-probe -- --list 2>/dev/null)"; n="$(printf "%s\n" "$L" | grep -cE "(^|::)describe_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 3 ] || { echo "expected at least 3 describe_ tests, got $n"; exit 1; }'
```
<!-- 診断アプリの x86 のビルド・import の検査・artifact の合否は Windows の CI の run が証拠。CUAS の中での表示は作者の手確認（T007 の IMM32 の確認の表、T008 の記録）。T001 の Verify（ci.yml を共有）は orchestrator がこの task の land にも走らせる。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner（build-repair、SYNTHESIS の Settled「IMM32 互換の文脈の素通し」の診断アプリ）
- 2026-12-10 — build_T006: crate `windows-sekka/imm-probe`（`sekka-imm-probe`、describe.rs に行の組み立てと `describe_` のテスト5つ、main.rs に GDI の窓と GetMessageW/TranslateMessage/DispatchMessageW のループ、windows_subsystem = "windows"、窓のプロシージャは catch_unwind して DefWindowProcW）を workspace に足し Cargo.lock を offline で合わせた。ci.yml の windows-sekka ジョブに i686 の clippy・release build・import の検査・`windows-sekka-x86` の path を足した。coder Verify（dispatch_driver verify）: pass（ci ok、clippy 3 target 警告ゼロ、describe_ 5 件 ok）。
- 2026-12-10 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
      Checking windows v0.62.2
      Checking sekka-imm-probe v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/imm-probe)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 1.67s
      Checking itoa v1.0.19
      Checking memchr v2.8.4
     Compiling serde_core v1.0.229
     Compiling zmij v1.0.23
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
      Checking windows-core v0.62.2
      Checking windows-collections v0.3.2
      Checking windows-future v0.3.2
      Checking windows-numerics v0.3.1
      Checking windows v0.62.2
      Checking sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/protocol)
      Checking sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/tip)
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 4.99s
     Compiling sekka-imm-probe v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/imm-probe)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.11s
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
  ```
- 2026-12-10 — orchestrator regression Verify of T001 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.52s
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/f00339edeaa0b642/out/sekka_server-f00339edeaa0b642)
       Running unittests src/main.rs (target/debug/build/sekka-server/3646e3e9a4e51acb/out/sekka_server-3646e3e9a4e51acb)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/4c3ac5a9a831f5b2/out/appcontainer-4c3ac5a9a831f5b2)
       Running tests/candidates.rs (target/debug/build/sekka-server/878c463d4274e077/out/candidates-878c463d4274e077)
       Running tests/registration.rs (target/debug/build/sekka-server/a19277b88e5c8f72/out/registration-a19277b88e5c8f72)
       Running tests/sessions.rs (target/debug/build/sekka-server/268c1652726077c9/out/sessions-268c1652726077c9)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/0712f2e57cd4f26c/out/sekka_tip-0712f2e57cd4f26c)
       Running tests/client.rs (target/debug/build/sekka-tip/4d689485dd9691f2/out/client-4d689485dd9691f2)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
