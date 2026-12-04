---
id: T001
title: ユーザー辞書を開くときに sled のロックが外れるのを上限つきで待ち、開き直すテストの断続的な失敗を直す
wave: 1
deps: []
status: done
agent: build_t001
base: 476d10e2abd9ea803b294f8fd8713ec8869a844d
worktree: null
task_branch: null
files:
  - libsekka/src/dictionary/user_dict.rs
  - libsekka/bin/sekka-dict-tool.rs
  - libsekka/src/capi.rs
---

# T001 — ユーザー辞書を開くときに sled のロックが外れるのを上限つきで待ち、開き直すテストの断続的な失敗を直す

## Context

公開 libsekka の v0.12.0 の `nix.yml`（`nix build` の checkPhase で cargo test）で、ユーザー辞書を閉じた直後に開き直すテストが断続的に落ちた（v0.12.0 では `dictionary::user_dict::tests::opening_skips_an_unparseable_value_when_rebuilding_the_sequence`、master では `a_non_migrating_handle_refuses_to_record_and_leaves_legacy_rows_intact`。どちらも `could not acquire lock on ".../test_user_dict/db": Os { code: 11, kind: WouldBlock, … }`、567 passed / 1 failed、再実行で通過）。手元でも CPU を絞ると `user_dict` のテストが 200〜300 回に1回落ちる（evidence-codebase.md）。憲章 II は既定ブランチの不安定なテストを許さない（DOCS-AUDIT #40、ユーザーの裁定「1. (a)」: ユーザー辞書を開くときに上限つきでロックを待つ、回帰テスト付き）。

原因（evidence-codebase.md、sled 0.34.7 のソースから。中程度の確からしさ）: sled は開くときに非ブロックの排他 flock を取り（`config.rs:579-606`）、取れなければすぐ `Io` エラーを返す。ロックは最後の `Arc<File>` が消えたときに外れる。`Db::drop` は flusher のスレッドを待つが、書き込みは sled の共有スレッドプール（`sled-io`）が `iobufs.clone()` を持って行い（`iobuf.rs:1182`）、一部の解放は後回しになる（`iobuf.rs:1164`）ので、`drop` が返った後もロックが残ることがある。sled にロックが外れるのを待つ API は無い。

今のコード:

- `libsekka/src/dictionary/user_dict.rs:158` `UserDict::open` → `:198` `UserDict::open_with(path, migrate)` が `:200` `let db = sled::open(&path)?;` を1回だけ呼ぶ。`DictError`（`libsekka/src/dictionary/mod.rs:76`）の `BackendError(sled::Error)` に `From` で変わる。
- テストの補助: `user_dict.rs:1246` `write_v13_dictionary`（`open_with(path, false)` で書いて閉じる）、`:1257` `raw_snapshot`（生の `sled::open(path)`）。閉じた直後に開き直すテストは `user_dict.rs` に 11 件（evidence-codebase.md）。
- `libsekka/bin/sekka-dict-tool.rs` の `dump_walks_every_entry_without_writing`（`:848`）・`dump_leaves_a_v13_dictionary_byte_for_byte_unchanged`（`:882`）と `:911` 付近のテストも、閉じた直後に開き直す。
- `libsekka/src/capi.rs:6460` の `set_dictionaries_during_registration_drops_the_inner_steps` は、閉じた直後の `sekka_user_dict_new` が成功することを確かめる。
- 製品: fcitx5-sekka は設定を保存すると辞書を閉じてすぐ開き直す（`fcitx5-sekka/src/sekka.cpp:615-624`、`sekka_user_dict_new` → `UserDict::open`）。

## Approach

- `user_dict.rs` に、ロックを取れなかったときだけ開き直しを繰り返す開き方（private の関数）を足し、`open_with` の `sled::open` をそれに替える。
  - ロックの失敗の見分け: sled の `Error::Io` で、中の `io::Error` が EWOULDBLOCK（`raw_os_error` が `libc::EWOULDBLOCK`/`EAGAIN` 相当、または sled が包んだ Custom のメッセージが `could not acquire lock` を含む）のときだけ。sled の版で包み方が変わっても誤って待たないよう、見分けは1か所の関数にまとめ、単体テストで確かめる。新しい依存の crate は足さない（`libc` が既に依存にあるかは確かめ、無ければ文言で見分ける）。
  - 間隔は短く（例: 5〜20ms から少しずつ延ばす）、合計 1 秒（`Duration` の定数1つ）を超えたら最後のエラーを `DictError::BackendError` として返す。待ち続けない（N2）。
  - ロックがすぐ取れるときは1回目で返り、待たない。ほかのエラーは待たずに返す（E2）。
  - sled の排他ロックを外す・弱める・共有にすることはしない（N1）。`unsafe` は使わない（憲章 I）。
  - 公開の関数・型・C ABI は変えない。docコメントは英語で、待つ理由（sled がロックを後で放すこと）と上限を書く。
- テストの補助 `raw_snapshot` の生の `sled::open` も同じ開き方を通す（テストからその private の関数を呼ぶ）。`write_v13_dictionary` は `open_with` を通るので自動で待つ。
- `sekka-dict-tool.rs`・`capi.rs` の該当テストは、開き直しが `UserDict::open`・`sekka_user_dict_new` を通るなら変更は要らない。生の `sled::open` を使う所があれば、テストの中で同じ待ちを通す（`sekka-dict-tool` は別の crate のバイナリなので、ライブラリの公開の関数を新しく足さずに済む形を選ぶ。必要なら `UserDict::open` を通す形に書き換える）。
- 回帰テスト（`user_dict.rs` の `#[cfg(test)]`、憲章 II）:
  1. 別のハンドル（同じプロセス内で `sled::open` したもの）がロックを持ったまま、別のスレッドが少し後（例: 200ms）にそれを放す。その間に `UserDict::open` を呼ぶと成功する。待つ処理を外すと失敗する（ロックが残っている間の open は今は即失敗する）。
  2. ロックを放さないと、`UserDict::open` は上限の後に `DictError::BackendError` を返し、かかった時間が上限（1 秒）を大きく超えない（例: 3 秒未満）。
  3. ロック以外のエラー（例: 通常のファイルのパスの下にディレクトリを作ろうとする開き方）は待たずに返る（かかった時間が上限よりはっきり短い）。
  - ロックの見分けの関数の単体テスト（ロックの失敗は真、ほかの I/O エラーは偽）。
  - テストは固定の sleep だけで通すのでなく、待ちの仕組みを確かめる（N3）。不安定なテストを `#[ignore]`・削除・期待値を緩めて通さない（N3）。
- 版・`fcitx5-sekka/src/`・C ABI は変えない（N5）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない（N7）。
- 公開リポジトリへの push・タグはしない（N6）。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC6

## Acceptance criteria

1. SC1: `UserDict::open`・`open_with` は sled がロックを取れなかったときだけ開き直しを繰り返し、合計 1 秒以内に外れれば成功し、過ぎれば `DictError::BackendError` を返す。ロック以外のエラーとすぐ取れるときは待たない。回帰テスト1〜3が通り、待つ処理を外すと1が失敗する（E1・E2・E3、N1・N2）。
2. SC2: 閉じた直後に開き直すテスト（`user_dict.rs` の該当テストと補助、`sekka-dict-tool.rs` の3件、capi の `set_dictionaries_during_registration_drops_the_inner_steps`）がロックの残りで落ちない。`taskset -c 0` で `user_dict` のテストを 300 回、`sekka-dict-tool` のテストと capi の該当テストを各 100 回繰り返して失敗が 0 回（E4）。テストの無効化・削除・期待値の緩め・固定の sleep だけの直しが無い（N3）。
3. SC6: 版（0.12.0）・C ABI・`fcitx5-sekka/src/` は変わらない。project Verify の全段（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・E2E）が通る。

## Verify

```bash
export LC_ALL=C && ! grep -qF 'let db = sled::open(&path)?;' libsekka/src/dictionary/user_dict.rs && grep -qxF 'version = "0.12.0"' libsekka/Cargo.toml && grep -qxF 'project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo test --offline --no-run --lib --bins && n=0 && while [ $n -lt 300 ]; do taskset -c 0 cargo test --offline -q --lib dictionary::user_dict >/dev/null 2>&1 || { echo "user_dict failed at run $n"; exit 1; }; n=$((n+1)); done && n=0 && while [ $n -lt 100 ]; do taskset -c 0 cargo test --offline -q --bin sekka-dict-tool >/dev/null 2>&1 || { echo "sekka-dict-tool failed at run $n"; exit 1; }; taskset -c 0 cargo test --offline -q --lib set_dictionaries_during_registration_drops_the_inner_steps >/dev/null 2>&1 || { echo "capi reopen failed at run $n"; exit 1; }; n=$((n+1)); done && echo "repeat runs: user_dict 300, sekka-dict-tool 100, capi 100, failures 0") && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'
```
<!-- 回帰テスト1〜3は cargo test の中で走る（待つ処理を外すと1が落ちることは coder が Log に記録し、レビューが diff で見る）。繰り返しは CPU を1つに絞り、ロックが残りやすい条件で 0 回の失敗を確かめる（SC2・E4）。版の確認は SC6。 -->

Heavy: yes

## Log

- 2026-12-04 — created by orchestrator (quick lane)
- 2026-12-04 — build_t001: `user_dict.rs` に private の `open_sled_waiting_for_lock`（ロックの取り合いのときだけ 5ms から倍々・最大 50ms の間隔で開き直し、合計 `LOCK_WAIT_LIMIT` = 1 秒で最後のエラーを返す）と `is_lock_contention`（sled の `Error::Io` で、文言が `could not acquire lock on` で始まり `WouldBlock` を含むときだけ真）を足し、`open_with` の `sled::open` を置き換えた。sled の排他ロックはそのまま（回帰テスト1で、開いている間の2つ目の生の open がロックの取り合いで失敗することを確かめる）。`libc` は依存に無いので文言で見分けた（sled 0.34.7 `config.rs:579-606` の `format!("could not acquire lock on {:?}: {:?}", …)`）。テストの補助 `raw_snapshot` も同じ関数を通す。
- 回帰テスト（`user_dict.rs`）: `open_waits_for_a_lock_that_another_handle_releases_soon`（1）、`open_gives_up_after_the_wait_limit_when_the_lock_is_kept`（2、上限以上・3 秒未満で BackendError）、`open_returns_a_non_lock_error_without_waiting`（3、通常のファイルの下のパス、上限の半分未満で返る）、`is_lock_contention_recognises_only_a_held_lock`（見分けの単体テスト）。
- `sekka-dict-tool.rs`: テストの生の `sled::open`（`raw_snapshot`・`write_v13_user_dict`）を、同じ規則（その文言のときだけ、合計 1 秒まで再試行）のテスト用の補助 `open_raw` に替えた。ライブラリの待つ関数は private なので公開の関数は足していない。`capi.rs` は `sekka_user_dict_new` → `UserDict::open` を通るので変更なし（`still_locked` の確認は 1 秒待ってから NULL になり、引き続き通る）。テストの無効化・削除・期待値の緩めは無い。
- 待つ処理を外すと回帰テスト1が落ちることの証拠: `open_with` の行を一時的に `let db = sled::open(&path)?;` に戻して `cargo test --offline -q --lib open_waits_for_a_lock` を実行 → `panicked at src/dictionary/user_dict.rs:1611:25: open should succeed once the lock is released: database error: IO error: could not acquire lock on "…/locked_user_dict/db": Os { code: 11, kind: WouldBlock, message: "Resource temporarily unavailable" }`、`test result: FAILED. 0 passed; 1 failed`。その後ファイルを元に戻した。
- Verify（worktree の根で task の Verify をそのまま実行）: 終了コード 0。cargo test 572 passed（lib）、`repeat runs: user_dict 300, sekka-dict-tool 100, capi 100, failures 0`、ctest `100% tests passed, 0 tests failed out of 120`、E2E `366 passed in 558.25s`。版・C ABI・`fcitx5-sekka/src/` は変更なし。
- 2026-12-04 — orchestrator Verify (isolate gsd-path-task/T001): pass, exit 0; output tail:
  ```
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 0.05s
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka/b7622779a23269cd/out/sekka-b7622779a23269cd)
       Running unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/2c827ff7957eec6d/out/sekka_dict_tool-2c827ff7957eec6d)
       Running tests/realtime_guide.rs (target/debug/build/sekka/2d8dd8c7e605a259/out/realtime_guide-2d8dd8c7e605a259)
       Running tests/romaji_debt.rs (target/debug/build/sekka/a06503b1eaa8aac5/out/romaji_debt-a06503b1eaa8aac5)
       Running tests/slash_separator.rs (target/debug/build/sekka/d48ffefe469946c0/out/slash_separator-d48ffefe469946c0)
       Running tests/uppercase_rescue.rs (target/debug/build/sekka/8822a0c2d2f568d5/out/uppercase_rescue-8822a0c2d2f568d5)
     Doc-tests sekka
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
    Executable unittests src/lib.rs (target/debug/build/sekka/b7622779a23269cd/out/sekka-b7622779a23269cd)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/2c827ff7957eec6d/out/sekka_dict_tool-2c827ff7957eec6d)
  ```
