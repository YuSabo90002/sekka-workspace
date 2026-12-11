---
id: T001
title: x86 の TIP（i686-pc-windows-msvc）をビルドする土台（rust-toolchain・開発環境の sha256・+crt-static・CI のビルドと clippy と C ランタイムの import の検査と artifact）を作り、x86 の TIP が %ProgramW6432%\Sekka\sekka-server.exe を起こすようにする
wave: 1
deps: []
status: done
agent: build_T001
base: 2dad6d100cce6e37986592528485de999037bab7
worktree: null
task_branch: null
files:
  - rust-toolchain.toml
  - flake.nix
  - windows-sekka/.cargo/config.toml
  - .github/workflows/ci.yml
  - windows-sekka/tip/src/launch.rs
  - windows-sekka/tip/src/start_policy.rs
---

# T001 — x86 の TIP（i686-pc-windows-msvc）をビルドする土台を作り、x86 の TIP が %ProgramW6432%\Sekka\sekka-server.exe を起こすようにする

## Context

CHARTER の「4. (b)」で、32 ビットのアプリでも同じに動くことが完了の条件。program SYNTHESIS「32 ビットのアプリとストアアプリへの対応」で、TIP だけを `i686-pc-windows-msvc` でビルドし、同じ CLSID・同じファイル名（`sekka_tip.dll`）で `C:\Program Files (x86)\Sekka\` に置いて 32 ビットの `regsvr32` で登録する。libsekka とサーバは 64 ビットだけで、x86 の TIP も同じ 64 ビットのサーバにパイプ（名前は利用者 SID から決まりビット数に依らない）でつなぐ。今は i686 の土台が何も無い: `rust-toolchain.toml` の targets は `x86_64-pc-windows-msvc` だけ、`windows-sekka/.cargo/config.toml` の `+crt-static` は x86_64 だけ、CI の `windows-sekka` ジョブは x64 だけ（evidence-codebase.md § x86 のビルドの土台が無い）。また TIP は自分の DLL と同じフォルダの `sekka-server.exe` を起こすので、`Program Files (x86)` の x86 の TIP はサーバを見つけられない（§ x86 の TIP はサーバを起こせない）。INTENT 問い 3 (a)・E9・N6 で、x86 の TIP の予備の起こしは `%ProgramW6432%\Sekka\sekka-server.exe`（管理者だけが書ける 64 ビットの Program Files）の絶対パスと決めた。問い 4 (a) で、i686 は build・clippy・C ランタイムの import の検査だけで、テストは回さない（dev-dependency の libsekka・サーバを i686 でビルドしない）。

## Approach

- `rust-toolchain.toml` の `targets` に `i686-pc-windows-msvc` を足す（channel 1.100.1・components は変えない）。ルートの `flake.nix` は `fenix.fromToolchainFile` でこのファイルを読み `sha256` を固定しているので、targets を変えると開発環境が評価できなくなる。`sha256` を新しい値に合わせる（例: 一度 `pkgs.lib.fakeSha256` などにして `nix develop` の出す正しい値を写す）。`flake.lock` と `libsekka/flake.nix`・`fcitx5-sekka/flake.nix` は変えない。合わせた後、`nix develop` の `rustc --print sysroot` の `lib/rustlib/` に `i686-pc-windows-msvc` が出ること。
- `windows-sekka/.cargo/config.toml` に `[target.i686-pc-windows-msvc]` の `rustflags = ["-C", "target-feature=+crt-static"]` を足す（M023 の教訓: 付け忘れると新しい Windows で 32 ビットの TIP が読めない、ファイル冒頭のコメント）。コメントを i686 にも当てはまる書き方に直す。`[build] rustflags`・`RUSTFLAGS` は使わない（コメントのとおり target の表を上書きする）。
- `.github/workflows/ci.yml` の `windows-sekka` ジョブ:
  - `dtolnay/rust-toolchain` の `with:` に `targets: i686-pc-windows-msvc` を足す（rust-toolchain.toml の override に任せず明示する）。
  - x86 の TIP だけを i686 でビルドする: `cargo build -p sekka-tip --release --locked --target i686-pc-windows-msvc`、clippy は `cargo clippy -p sekka-tip --lib --locked --target i686-pc-windows-msvc -- -D warnings`（`--all-targets` にしない: dev-dependency の libsekka・サーバを i686 でビルドしない、問い 4 (a)）。i686 で `cargo test` は回さない。
  - 既存の「C ランタイムの DLL を import しない」検査のステップ（PE の import 表と遅延 import 表を読む Python）の引数に i686 の release の sekka_tip.dll（target/i686-pc-windows-msvc/release/ の下） を足す（E13）。Python は PE32（magic 0x10B）の data directory の位置を既に扱っている（`112 if magic == 0x20B else 96`）が、i686 の DLL で正しく読めることを確かめる。ファイルが無ければ落ちる（今のまま）。
  - artifact `windows-sekka-x86` に i686 の release の sekka_tip.dll（windows-sekka/target/i686-pc-windows-msvc/release/ の下） を上げる（`if-no-files-found: error`）。`windows-sekka-x64` は変えない。
  - ジョブの冒頭のコメントに x86 の TIP のことを足す。ほかのジョブ（Linux・`libsekka-windows`・`windows-sekka-tsf`・commitlint）は変えない。
- サーバの exe の場所を決める純粋な関数を `windows-sekka/tip/src/start_policy.rs`（全 OS でテストが走るモジュール）に足す。形は coder が決めるが、次を満たす（E9）:
  - 64 ビットの TIP は今のとおり、自分の DLL のフォルダの `sekka-server.exe`。
  - 32 ビットの TIP は、環境変数 `ProgramW6432` の値が `X:\` の形の絶対パス（ドライブ文字・コロン・バックスラッシュで始まる。Linux でもテストできるよう文字列で判定する）のときだけ `<その値>\Sekka\sekka-server.exe`。値が無い・空・相対・ドライブ文字の無い形なら「起こさない」（`None`）。`%ProgramFiles%`（32 ビットのプロセスでは `Program Files (x86)` を指す）・作業フォルダ・PATH の検索は使わない（N6）。
  - AppContainer・Low の TIP が起こさないこと（`may_start_server`）は変えない（M023 のまま）。
  - 単体テストの名前は `e9_` で始める: 64 ビットは DLL のフォルダ、32 ビットは `C:\Program Files\Sekka\sekka-server.exe`、32 ビットで値が無い・空・相対（`Program Files`）・`\\server\share` の形は `None`、など。
- `windows-sekka/tip/src/launch.rs` の `server_exe()` は、`cfg!(target_pointer_width = "32")` と `std::env::var_os("ProgramW6432")` と自分の DLL のフォルダ（`module_path()`）をその純粋な関数に渡すだけにする。`launch_server` は今のとおり絶対パスを `CreateProcessW` の lpApplicationName に渡す（PATH を探さない）。doc を x86 のことを書くように直す。
- N6（judgment、SC3）: Must not「x86 の TIP が、利用者や他のプログラムが書き換えられる場所（作業フォルダ・PATH・`%ProgramFiles%` が指す32ビット側の取り違えなど）の exe を起こす」。Detail「x86 の TIP が起こす exe が `%ProgramW6432%\Sekka\sekka-server.exe`（管理者だけが書ける 64 ビットの Program Files）の絶対パスだけで、PATH の検索や相対パスを使わないことを最終レビューがコードで確かめる」。
- N4（judgment、SC2）: Must not「ストアアプリの中の TIP がファイルやレジストリを読み書きする（パッケージごとの振り替えに当たる）」。Detail「TIP に辞書・設定のファイルとレジストリの読み書きが無い（全部サーバ側）ことを最終レビューがコードで確かめる。x86 の TIP が `%ProgramW6432%` の環境変数を読むのは除く」。環境変数を読む以外のファイル・レジストリの読み書きを足さない。
- `unsafe` を足すなら COM・Win32 の FFI 境界だけで、直前に `// SAFETY:`（憲章 原則 I）。TIP のコードにはポインタ幅に依る書き方がほぼ無い（`isize` は `LRESULT(MA_NOACTIVATE as isize)` の2か所）が、i686 の clippy で出た警告は直す（`#[allow]` で抑えるなら理由のコメント）。
- 手順書（`windows-sekka/docs/manual-check.md`）と PUBLISHING.md は T004 が書く。ここでは触らない。

## Interface contract

- CI の artifact（T001 が作り、T004 の手順書が書く）:
  - `windows-sekka-x86`: `sekka_tip.dll` 1つ（`i686-pc-windows-msvc`・release・`+crt-static`、x64 の TIP と同じ CLSID `e33736e7-1f00-45e5-a275-ba13bcdbd607`・同じ profile・同じファイル名）。
  - `windows-sekka-x64`: 今のまま（x64 の `sekka_tip.dll`・`sekka-server.exe`・テスト用の exe）。
- 置き場所と登録（T004 が手順書に書く前提）: x86 の TIP は `C:\Program Files (x86)\Sekka\sekka_tip.dll` に置き、`%SystemRoot%\SysWOW64\regsvr32.exe` で登録・`/u` で削除する。x64 の TIP とサーバは今のとおり `C:\Program Files\Sekka\`。
- サーバの起こし方: サーバに届かず、AppContainer でも Low でもない TIP のうち、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe`（通常 `C:\Program Files\Sekka\sekka-server.exe`）を起こし、x64 の TIP は自分の DLL と同じフォルダの `sekka-server.exe` を起こす。

## Intent coverage

- SC3
- SC6

## Acceptance criteria

1. SC6（x86 の TIP の分）: `rust-toolchain.toml` の targets に `i686-pc-windows-msvc` があり、`nix develop` の Rust にその標準ライブラリが入っている（`flake.nix` の sha256 を合わせた）。`windows-sekka/.cargo/config.toml` に x86_64 と i686 の両方の `+crt-static` の表がある。CI の `windows-sekka` ジョブが i686 の `sekka-tip` の release のビルドと `--lib` の clippy（`-D warnings`）を回し、`windows-sekka-x86` の artifact を上げる（緑は Windows の CI の run が証拠）。E13（held-out）: i686 の `sekka_tip.dll` も x64 と同じく C ランタイムの DLL を import しない（`+crt-static`）ことを、CI の import の検査のステップ（`.github/workflows/ci.yml`）が `target/i686-pc-windows-msvc/release/sekka_tip.dll` も調べて縛る。手元では `cargo clippy -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings` が通る。
2. SC3（サーバの起こしの分）: E9（held-out）: サーバが居ないとき、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし、x64 の TIP は今のとおり自分と同じフォルダの exe を起こす（AppContainer・Low の TIP は起こさない、M023 のまま）ことを、exe のパスを決める純粋な関数の単体テスト（`windows-sekka/tip/src/start_policy.rs` の `e9_` で始まるテスト）が縛る。`ProgramW6432` が無い・空・相対・ドライブ文字の無い値なら起こさない（N6）。`launch.rs` の `server_exe()` はその関数を使う。
3. 既存のテスト（`start_policy.rs` の `e11_`、`launch.rs` の `arguments_are_quoted_only_when_needed` ほか）と CI のほかのジョブ・ステップは変わらず通る。windows-sekka の `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、`cargo test --workspace` が緑。

## Verify

```bash
set -e; export LC_ALL=C; test -f .github/workflows/ci.yml && test -f windows-sekka/tip/src/start_policy.rs && grep -qE '^targets *= *\[.*"i686-pc-windows-msvc"' rust-toolchain.toml && grep -qE '^targets *= *\[.*"x86_64-pc-windows-msvc"' rust-toolchain.toml && grep -qF 'ProgramW6432' windows-sekka/tip/src/start_policy.rs windows-sekka/tip/src/launch.rs && ! grep -nE 'Command::new|SearchPathW|current_dir' windows-sekka/tip/src/launch.rs && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc || { echo "dev shell lacks i686-pc-windows-msvc"; exit 1; }; python3 - <<"PY"
import tomllib, yaml
c = tomllib.load(open("windows-sekka/.cargo/config.toml", "rb"))["target"]
for t in ("x86_64-pc-windows-msvc", "i686-pc-windows-msvc"):
    assert "target-feature=+crt-static" in c[t]["rustflags"], t
job = yaml.safe_load(open(".github/workflows/ci.yml"))["jobs"]["windows-sekka"]
steps = job["steps"]
runs = [s.get("run", "") for s in steps]
tool = [s for s in steps if "rust-toolchain" in s.get("uses", "")][0]
assert "i686-pc-windows-msvc" in str(tool.get("with", {}).get("targets", "")), "toolchain step lacks the i686 target"
assert any("build" in r and "-p sekka-tip" in r and "--target i686-pc-windows-msvc" in r and "--release" in r for r in runs), "no i686 release build"
assert any("clippy" in r and "-p sekka-tip" in r and "--target i686-pc-windows-msvc" in r and "--lib" in r and "-D warnings" in r for r in runs), "no i686 clippy"
p = lambda *parts: "/".join(parts)
dll86 = p("target", "i686-pc-windows-msvc", "release", "sekka_tip.dll")
imp = [r for r in runs if "VCRUNTIME" in r]
assert imp and dll86 in imp[0] and p("target", "release", "sekka_tip.dll") in imp[0] and p("target", "release", "sekka-server.exe") in imp[0], "import check misses a binary"
ups = [s for s in steps if "upload-artifact" in s.get("uses", "")]
x86 = [s for s in ups if s["with"]["name"] == "windows-sekka-x86"]
assert x86 and dll86 in x86[0]["with"]["path"], "no windows-sekka-x86 artifact"
assert any(s["with"]["name"] == "windows-sekka-x64" for s in ups), "x64 artifact lost"
assert not any("i686" in r and "cargo test" in r for r in runs), "tests must not run on i686"
print("ci ok")
PY
cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$L" | grep -cE "(^|::)e9_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 3 ] || { echo "expected at least 3 e9_ tests, got $n"; exit 1; }; printf "%s\n" "$L" | grep -qE "(^|::)e11_[A-Za-z0-9_]*: test$" || { echo "e11_ tests lost"; exit 1; }'
```
<!-- i686 の build・C ランタイムの import の検査の合否（E13）は Windows の CI でだけ出る。手元では開発環境に i686 の標準ライブラリがあること・CI の定義・i686 の clippy・e9_ のテストで確かめる。dev shell の python3 には pyyaml がある（flake.nix）。 -->

Heavy: yes

## Log

- 2026-12-10 — created by planner
- 2026-12-10 — build_T001: rust-toolchain.toml の targets に i686-pc-windows-msvc を足した。flake.nix の sha256 は fenix の channel マニフェスト（channel-rust-1.100.1.toml）の hash で targets に依らないことを fakeSha256 で確かめた（got が元の値と同じ）ので変えていない。nix develop の sysroot の lib/rustlib に i686-pc-windows-msvc が出る。windows-sekka/.cargo/config.toml に i686 の +crt-static の表を足しコメントを直した。start_policy.rs に SERVER_EXE と純粋な server_exe_path(is_32_bit, ProgramW6432, DLL のフォルダ) と e9_ のテスト4つを足し、launch.rs の server_exe() はそれに cfg!(target_pointer_width = "32")・var_os("ProgramW6432")・module_path() の親を渡すだけにした（SERVER_EXE は pub use で残す）。ci.yml の windows-sekka ジョブに toolchain の targets・i686 の --lib clippy・i686 の release ビルド・import の検査の引数・windows-sekka-x86 の artifact を足した。手元で fmt・i686 の clippy・e9_ のテストが通った。
- 2026-12-10 — build_T001: dispatch_driver.py verify は status pass・exit 0（ci ok、fmt・ホストと x86_64 と i686 の clippy・cargo test --workspace が緑、e9_ のテスト4つ・e11_ のテストあり）。i686 のビルドと C ランタイムの import の検査の合否は Windows の CI でだけ出る。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
     Compiling serde_json v1.0.157
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.47s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/9b6ae5233b8c672a/out/sekka_server-9b6ae5233b8c672a)
       Running unittests src/main.rs (target/debug/build/sekka-server/327eca9cd8949bd2/out/sekka_server-327eca9cd8949bd2)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/19575aa33fb990c8/out/appcontainer-19575aa33fb990c8)
       Running tests/candidates.rs (target/debug/build/sekka-server/0bd63e0dac8c636a/out/candidates-0bd63e0dac8c636a)
       Running tests/sessions.rs (target/debug/build/sekka-server/a8210873eed8af2f/out/sessions-a8210873eed8af2f)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/f48f5c58d05fc455/out/sekka_tip-f48f5c58d05fc455)
       Running tests/client.rs (target/debug/build/sekka-tip/a56084a89d59c521/out/client-a56084a89d59c521)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
