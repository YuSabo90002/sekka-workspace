---
id: T002
title: エンジンが SIGTERM・SIGINT を受けたらユーザー辞書を1回だけ保存して閉じ 0 で終わるようにし、再起動で登録が残る E2E を足す
wave: 1
deps: [T001]
status: done
agent: build_T002
base: 20a42895219bf8448dccca6c80f2820db005d303
worktree: null
task_branch: null
files:
  - ibus-sekka/src/main.rs
  - ibus-sekka/src/shutdown.rs
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
  - e2e-ibus/test_sigterm_save.py
---

# T002 — エンジンが SIGTERM・SIGINT を受けたらユーザー辞書を1回だけ保存して閉じ 0 で終わるようにし、再起動で登録が残る E2E を足す

## Context

エンジン（`ibus-sekka/src/main.rs`）はシグナルを扱わず、ユーザー辞書は IBus のバスの接続が閉じた後の `Dictionaries::close`（`sekka_dictionary_save`、`ibus-sekka/src/sekka_ffi.rs:477-498`）でしか保存しない。ログアウトや `ibus restart` の終わらせ方次第で SIGTERM の既定の動き（即座に終わる）になり、登録・学習が消えるおそれがある（INTENT Problem、evidence-codebase.md）。INTENT の裁定「M032 で直す」と SYNTHESIS Settled「SIGTERM」により、SIGTERM（と SIGINT）を受けたらユーザー辞書を保存して閉じて終わるようにし、回帰の E2E を足す。`e2e-ibus/conftest.py` の `IsolatedIBus.restart_engine()` はエンジンのプロセスに SIGTERM を送って終わるのを待ち（既定 10 秒）、新しいエンジンで Sekka を選び直す。パッケージで実デスクトップに出す前に直す（SC3 の前提）。この task は T001 の land と H1（公開 libsekka v0.19.1 のタグ、cargo の解決に要る）の後に走る。

## Approach

- シグナルは `unsafe` を足さない手段で受ける（憲章 I の ibus-sekka の規定: `unsafe` は libsekka の C ABI と Send の包みだけ。N5）。候補は、今の非同期の土台（`async-io`・`async-executor`）と同じ smol 系の `async-signal`（`Signals::new` は安全な API）か、`signal-hook` の安全な API（`signal_hook::flag`・`iterator`）。`signal_hook::low_level::register` のような `unsafe` の API、libc の直呼び、libibus・GObject・C の殻は使わない。crate を選んだ理由を Log に書く。依存を足すと `ibus-sekka/Cargo.lock` が変わる（`cargo` が書く。モノレポの `[patch]` の `sekka` の項は変えない）。
- 終わり方の流れ: `serve` の「接続が閉じるのを待つ」と「SIGTERM か SIGINT を受ける」のどちらか先に来た方で待ちを抜け、今の `main` の終わりの処理（`Dictionaries::close` で保存して閉じ、ログを出し、`ExitCode` を返す）を通す。SIGTERM・SIGINT で終わるときの終了コードは 0。
- ちょうど1回（E11）: シグナルの後にバスが閉じても、バスが閉じた後にシグナルが来ても、保存と閉じはちょうど1回で、パニックしない。この「1回だけ閉じる」責務を新しいモジュール `ibus-sekka/src/shutdown.rs` に置き、`#[cfg(test)]` の単体テストで両方の順（とシグナルが2回来る場合）を確かめる。`Dictionaries::close` を2回呼ばない形にする（2回目の `sekka_dictionary_save` を呼ばない）。
- ログ（標準エラー）は「SIGTERM を受けたのでユーザー辞書を保存して終わる」の種類だけで、打鍵・プリエディット・辞書の中身を出さない（憲章 I、N5）。公開サブツリーなのでコメントは英語。すべての公開の型・関数に doc コメント。
- E2E（`e2e-ibus/test_sigterm_save.py`、日本語のコメント）: 隔離したハーネス（`e2e-ibus/conftest.py` の `ibus_env_factory`・`start_isolated_ibus`、`restart_engine`）だけを通す（CLAUDE.md「E2E の安全」）。`e2e-ibus/test_word_registration.py` の登録の打鍵（`Sekka` C-j C-r … Enter）に倣って語を登録した直後、ほかの打鍵なしに `restart_engine()`（SIGTERM）で止めて起動し直し、同じ読みの変換の第1候補が登録した語になることを確かめる（E10）。エンジンが SIGTERM の後 timeout の内に終わることは `restart_engine` が確かめる。比べる値は「登録した語」そのもので、空のユーザー辞書の固定の語に頼らない。`conftest.py` は変えない（T003 が触る）。`pytest-xdist` の並列で走ること。
- 既存の e2e-ibus（`restart_engine` を使う `test_config.py` を含む）と M029〜M031 の E2E は緑のまま（INTENT Scope: out）。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

- None

## Intent coverage

- SC5

## Acceptance criteria

1. SC5・E10（held-out、裁定は「語を登録した直後（ほかの打鍵なし）にエンジンを SIGTERM で止めて起動し直しても、登録した語が第1候補になる。e2e-ibus のテスト（`restart_engine` は SIGTERM）で縛る」）: `e2e-ibus/test_sigterm_save.py` が隔離した ibus-daemon で、語の登録の直後に `restart_engine()` で SIGTERM を送って起動し直し、同じ読みの変換の第1候補が登録した語であることを確かめて緑。変更の前の木（シグナルを扱わないエンジン）ではこのテストが落ちる。
2. SC5・E11（held-out、裁定は「SIGTERM の後に IBus のバスが閉じても、またはその逆の順でも、ユーザー辞書の保存と閉じはちょうど1回で、エンジンはパニックせずに 0 で終わる。単体テストか E2E で縛る」）: `ibus-sekka/src/shutdown.rs` の単体テストが、シグナル→バスの終わり、バスの終わり→シグナル、シグナル2回のどの順でも保存と閉じの処理がちょうど1回で、SIGTERM・SIGINT での終わりの終了コードが 0 であることを確かめて緑。`ibus-sekka/src/main.rs`・`shutdown.rs` に `unsafe` のブロック・関数・impl が無い（N5）。
3. `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo build --release --locked`・`cargo test --locked` が ibus-sekka で通り、e2e-ibus の全体（`-n auto`）が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked)
test -f ibus-sekka/src/shutdown.rs
! grep -nE "unsafe[[:space:]]*(\{|fn|impl)" ibus-sekka/src/main.rs ibus-sekka/src/shutdown.rs
python3 -m pytest -p no:cacheprovider -n auto -rA e2e-ibus/test_sigterm_save.py
(cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto)'
```

Heavy: yes

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — coder: `ibus-sekka/src/shutdown.rs` を足した（`Stop`（BusClosed・Terminated・Interrupted）、`listen`・`next_signal`、1回だけ閉じる `Shutdown`、終了コード `exit_code`。SIGTERM・SIGINT は常に 0）。`main.rs` の `serve` は `futures_lite::future::or` で「接続が閉じる」と「SIGTERM か SIGINT」の先に来た方で待ちを抜け、`Shutdown` を通して `Dictionaries::close` を1回だけ呼ぶ。シグナルは接続の前から受ける。ログは「received SIGTERM; exiting」などの種類だけ。crate は `async-signal = "0.2"`: 理由は、今の土台（async-io・async-executor）と同じ smol 系で `Signals::new` が安全な API、しかも `ibus-sekka/Cargo.lock` に async-process 経由で既に 0.2.15 が入っていて新しいパッケージが増えない（lock の差分は ibus-sekka の依存の1行だけ、`[patch]` の sekka の項は不変）。`unsafe` は足していない。
- 2026-12-22 — coder: E2E `e2e-ibus/test_sigterm_save.py`（登録の直後に `restart_engine()`、第1候補が「石火」、ログに `received SIGTERM` があり中身が無い）。変更の前のエンジン（base 20a4289 を別の場所でビルドして差し替え）では、このテストは `received SIGTERM` の確かめで落ちた。第1候補の確かめは base でも通った: sled の既定の背景の flush（500ms ごと）が SIGTERM の前に書いた場合があるためで、候補の確かめだけでは時刻次第になる。落ちることの決め手はログの行。差し替えた実行ファイルは元に戻し、試しのディレクトリは消した。
- 2026-12-22 — coder: Verify（dispatch_driver verify）pass: ibus-sekka の fmt・clippy・release build・test 94 passed（shutdown の単体テスト 8 件を含む）、`test_sigterm_save.py` 1 passed、e2e-ibus 全体 329 passed（-n auto）。注: `test_word_registration.py`・`test_config.py` の docstring の「エンジンは SIGTERM を捕まえない」は古くなったが、この task の files に無いので変えていない。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling async-recursion v1.2.0
     Compiling async-trait v0.1.92
     Compiling polling v3.12.0
     Compiling async-io v2.7.0
     Compiling tracing v0.1.45
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling serde v1.0.230
     Compiling zvariant_utils v4.2.0
     Compiling zcheapstr v1.4.0
     Compiling enumflags2 v0.7.12
     Compiling sekka v0.19.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/ibus-sekka)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 7.34s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/257ad6c4fe43e377/out/ibus_engine_sekka-257ad6c4fe43e377)
  ```
