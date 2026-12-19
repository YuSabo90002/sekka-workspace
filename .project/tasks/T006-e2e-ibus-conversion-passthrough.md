---
id: T006
title: e2e-ibus に打鍵表の5行と Enter での確定・素通し・カーソル・Ctrl 付きの英字の大小・離し・フォーカスの喪失と reset の E2E を足す
wave: 2
deps: [T004]
status: done
agent: build_T006
base: 59af0d322864381c26d16425c91e4cda5969a0c5
worktree: null
task_branch: null
files:
  - e2e-ibus/ibus_helpers.py
  - e2e-ibus/test_conversion_table.py
  - e2e-ibus/test_preedit_cursor.py
  - e2e-ibus/test_ctrl_letter_case.py
  - e2e-ibus/test_release_once.py
  - e2e-ibus/test_focus_and_reset.py
  - e2e-ibus/test_passthrough.py
  - ibus-sekka/src/engine.rs
---

# T006 — e2e-ibus に打鍵表の5行と Enter での確定・素通し・カーソル・Ctrl 付きの英字の大小・離し・フォーカスの喪失と reset の E2E を足す

## Context

wave 1 で、T003 のエンジンが T004 の隔離した ibus-daemon のハーネスで `Kanji` + Ctrl-J → 漢字、Enter で確定を通した（歩く骨組み）。この task は、SC1（`fcitx5-sekka/docs/usage.md` の打鍵表の5行 `kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J が fcitx5 版と同じプリエディット、第1候補の表示中の Enter は確定してから Enter をアプリへ渡す）と SC5（Sekka が使わない Ctrl 付きのキーと、何も打っていないときの Enter・BackSpace は素通し）を隔離した ibus-daemon の E2E で確かめ、held-out の E2・E3・E4・E6 をそれぞれテストで縛る（INTENT Success criteria・Edge coverage、SYNTHESIS「For the planner」の held-out の割り当て）。期待は fcitx5 版の E2E（`e2e/test_uppercase_patterns.py`・`e2e/test_uppercase_rescue.py`）と同じ辞書の素材 `e2e/fixtures/uppercase-rescue-dict.skk` での結果に合わせる。E2E で見つかったエンジンの不具合は `ibus-sekka/src/engine.rs` で直す（判断は libsekka にあり、エンジンは値を写すだけ）。

## Approach

- テストは T004 のハーネスの API（Interface contract）だけで書き、各テストは fixture `ibus_sekka` の自前の dbus-daemon と ibus-daemon を使う（テスト同士で何も共有しない、`-n auto` で並列）。テストとコメントは日本語。`e2e/` のファイルは読む（辞書の素材）だけで import も変更もしない。
- 打鍵は GTK と同じ keyval・state で合成し、押しと離しの両方を送る（`type_text`・`tap`）。Ctrl-J は keyval `j`（0x6A）と `CONTROL_MASK`、Enter は `KEYVAL_RETURN`。足りない補助（例: 名前付きのキーの tap）は `e2e-ibus/ibus_helpers.py` に足してよいが、Interface contract の名前と形は変えず、T004 のテスト（`test_walking_skeleton.py`・`test_isolation_invariants.py`）を緑のまま保つ。
- SC1（`test_conversion_table.py`）: 5行を parametrize し、ローマ字を打った後の Ctrl-J の押しの後の最後の `preedit` が、`kanji` → かんじ、`Kanji` → 漢字、`kanJi` → 感じ、`OkonaU` → 行う、`KAnji` → 漢字。`Kanji` の行で続けて Enter を tap し、Enter の押しで `("commit", "漢字")` が `("reply", False)` より先に届き（E1: 確定の文字が改行より先。`reply` が False なのでキーはアプリへ渡る）、プリエディットが空になり、Enter の離しも False であること。
- E2（`test_preedit_cursor.py`、held-out）: `kanj` を打った後のプリエディットのカーソルが 4、`Kanji` + Ctrl-J の後が 2（漢字 の後ろ。libsekka のバイトの位置 6 を文字の位置に直した値）。
- E3（`test_ctrl_letter_case.py`、held-out）: `Kanji` の後の変換キーを keyval `j` と CONTROL、keyval `J` と CONTROL|LOCK で押し、どちらもプリエディットが 漢字 になり返答が True。NumLock（`MOD2_MASK`）を足した Ctrl-J も同じ。keyval `J` と CONTROL|SHIFT は fcitx5 版の `normalize()` 後と同じく Shift 付きの Ctrl-J として扱われ、変換キーにならない（fcitx5 版と同じく `Kanji` が確定する。T002 の `capi.rs` のテストと同じ結果）。
- E4（`test_release_once.py`、held-out）: `Kanji` の各文字の押しと離しの後のプリエディットが `Kanji`（文字が2度入らない）。Ctrl-J の押しで変換のプリエディット 漢字 が1回出て、Ctrl-J の離しでは `commit` も `preedit` も出ず返答が False（変換は1回）。続く Enter の押しと離しで `commit` 漢字 は1回だけ。
- E6（`test_focus_and_reset.py`、held-out）: `Kanji` + Ctrl-J（プリエディット 漢字）の後に `focus_out()` すると `commit` が1つも届かず、`focus_in()` の後に `a` を打つとプリエディットが `a`（前の 漢字 が残らない）。別のテストで、`Kanji` + Ctrl-J の後に `reset()` すると `("commit", "漢字")` が届き、その後のプリエディットが空。
- SC5・E5・N5（`test_passthrough.py`）: 何も打っていない状態で、Ctrl-A（keyval `a` と CONTROL）・Enter・BackSpace・Ctrl-J の押しと離しが、どれも返答 False で `commit` も表示のある `preedit` も出ない（Sekka が食べずにアプリへ渡す。Ctrl-J は fcitx5 版と同じく素通し）。続けて `Kanji` + Ctrl-J が普通に 漢字 になる（素通しで状態が壊れない）。
- 判断の禁止 N2（INTENT Prohibitions、criterion SC1）: Must not「打った文字・変換した語をログやファイルに出す」。Detail「エンジンのログ（デバッグ出力を含む）に打鍵・プリエディット・確定の中身を出さない（fcitx5 版の FCITX_DEBUG と同じ方針）」。`test_conversion_table.py` で、各行の後に `daemon_log`（エンジンの標準エラーを含む）に打ったローマ字（`Kanji` など）と変換・確定した語（漢字・感じ・行う）が現れないことを確かめる。エンジンを直すときもログに中身を足さない。
- エンジンを直すとき（`ibus-sekka/src/engine.rs`）: 決定「確定と素通しの返し方」「フォーカスの喪失と reset」の形を保ち、変換の判断を IBus 側に書かない（CHARTER veto）。`unsafe` を足すなら `// SAFETY:` を付ける。T003 の単体テストと clippy を緑に保つ。

## Interface contract

- E2E のハーネスの API（T004 が作り、T006 が使う）:
  - `e2e-ibus/conftest.py` の関数スコープの fixture `ibus_sekka` が `IBusSession`（`e2e-ibus/ibus_helpers.py`）を返す。返す時点で、そのテスト専用の dbus-daemon と ibus-daemon が動き、InputContext に `SetCapabilities`（PREEDIT_TEXT と FOCUS）と `FocusIn` を済ませ、`SetGlobalEngine("sekka")` でエンジン Sekka が選ばれ、`events` は空。マスター辞書は `e2e/fixtures/uppercase-rescue-dict.skk` を `sekka-dict-tool convert` したもの
  - `IBusSession.process_key(keyval: int, keycode: int, state: int) -> bool`: `ProcessKeyEvent` を1つ送って返答を返し、返答を `("reply", 返答)` として `events` に足す。返答より前に届いたシグナルは、それより前に `events` に入っている
  - `IBusSession.tap(keyval: int, keycode: int, state: int = 0) -> tuple[bool, bool]`: 押し（`state`）と離し（`state | RELEASE_MASK`）を続けて `process_key` で送り、2つの返答を返す
  - `IBusSession.type_text(text: str) -> list[bool]`: ASCII の英字を1文字ずつ GTK と同じ keyval・state（大文字は大文字の keyval と `SHIFT_MASK`）と `keycode_of` の keycode で `tap` し、押しの返答の列を返す
  - `IBusSession.events: list[tuple]`: 届いた順の記録。`("commit", text: str)`・`("preedit", text: str, cursor_pos: int, visible: bool)`・`("reply", handled: bool)`
  - `IBusSession.clear_events() -> None`、`IBusSession.focus_out() -> None`、`IBusSession.focus_in() -> None`、`IBusSession.reset() -> None`（InputContext の `FocusOut`・`FocusIn`・`Reset` を呼び、それによって届くシグナルを `events` に入れ終えてから返る）
  - `IBusSession.daemon_log: pathlib.Path`: ibus-daemon の標準出力と標準エラーのファイル（エンジンはこれを継ぐ）
  - `e2e-ibus/ibus_helpers.py` の定数と関数: `SHIFT_MASK = 1 << 0`・`LOCK_MASK = 1 << 1`・`CONTROL_MASK = 1 << 2`・`MOD1_MASK = 1 << 3`・`MOD2_MASK = 1 << 4`・`MOD4_MASK = 1 << 6`・`SUPER_MASK = 1 << 26`・`RELEASE_MASK = 1 << 30`・`KEYVAL_RETURN = 0xFF0D`・`KEYVAL_BACKSPACE = 0xFF08`、`keycode_of(keyval: int) -> int`（英字・Return・BackSpace の evdev の keycode を返す）

## Intent coverage

- SC1
- SC5

## Acceptance criteria

1. SC1: `e2e-ibus/test_conversion_table.py` が、エンジン Sekka で打鍵表の5行（`kanji` → かんじ、`Kanji` → 漢字、`kanJi` → 感じ、`OkonaU` → 行う、`KAnji` → 漢字）の Ctrl-J の後のプリエディットを確かめて緑。fcitx5 版の E2E と同じ辞書の素材（`e2e/fixtures/uppercase-rescue-dict.skk`）を使う。
2. SC1・E1: 同じファイルで、`Kanji` + Ctrl-J の後の Enter の押しで `("commit", "漢字")` が `("reply", False)` より先に届き、プリエディットが空になり、Enter の離しも False であることを確かめて緑。各行の後の `daemon_log` に打ったローマ字と変換・確定した語が無い（N2）。
3. E2（held-out の辺で、裁定は「プリエディットのカーソルの位置は、libsekka が返すバイトの位置を IBus の文字（コードポイント）の位置に直して渡す。`Kanji` + Ctrl-J の後のカーソルは 2（漢字 の後ろ）、`kanj` の途中は 4」）: `e2e-ibus/test_preedit_cursor.py` が両方の位置を確かめて緑。
4. E3（held-out の辺で、裁定は「IBus が渡す Ctrl 付きの英字の keyval は、小文字でも大文字でも（Shift・CapsLock の有無で変わっても）fcitx5 版と同じキーとして libsekka に渡す。`j`+Ctrl と `J`+Ctrl+Shift の扱いは fcitx5 版の `normalize()` 後と同じ」）: `e2e-ibus/test_ctrl_letter_case.py` が `j`+CONTROL・`J`+CONTROL|LOCK・NumLock 付きの Ctrl-J のどれでも `Kanji` が 漢字 になり、`J`+CONTROL|SHIFT では fcitx5 版と同じく変換されず `Kanji` が確定することを確かめて緑。
5. E4（held-out の辺で、裁定は「キーの離し（`IBUS_RELEASE_MASK`）で変換や確定が2度起きない。`Kanji` + Ctrl-J の押しと離しで、変換は1回」）: `e2e-ibus/test_release_once.py` が、文字が2度入らないこと、Ctrl-J の離しで `commit` も `preedit` も出ず返答 False であること、Enter の確定が1回であることを確かめて緑。
6. E6（held-out の辺で、裁定は「プリエディットがあるままフォーカスが外れたときは fcitx5 版と同じ: 本当にフォーカスが外れたときは何も確定せずに消し、`reset` のときは確定してから消す」）: `e2e-ibus/test_focus_and_reset.py` が、`focus_out` で確定が届かず状態が捨てられること、`reset` で 漢字 が確定してからプリエディットが空になることを確かめて緑。
7. SC5: `e2e-ibus/test_passthrough.py` が、何も打っていないときの Ctrl-A・Enter・BackSpace・Ctrl-J（E5）の押しと離しが返答 False で、確定も表示のあるプリエディットも出ないこと（N5: Sekka が使わないキーを黙って食べない）と、その後の `Kanji` + Ctrl-J が 漢字 になることを確かめて緑。
8. `(cd e2e-ibus && python3 -m pytest -n auto)` の全体（T004 のテストを含む）が緑。`ibus-sekka/src/engine.rs` を変えたときは `ibus-sekka` の `cargo test --locked`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo fmt --check` が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
python3 -m pytest -p no:cacheprovider -c e2e-ibus/pytest.ini --rootdir e2e-ibus -n auto e2e-ibus/test_conversion_table.py e2e-ibus/test_preedit_cursor.py e2e-ibus/test_ctrl_letter_case.py e2e-ibus/test_release_once.py e2e-ibus/test_focus_and_reset.py e2e-ibus/test_passthrough.py
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — coder (build_T006): `e2e-ibus/` に6ファイルを足した（T004 のハーネスの API だけで書き、`e2e/` は辞書の素材を読むだけ）。`test_conversion_table.py`（打鍵表の5行を parametrize して Ctrl-J の押し True・離し False と最後のプリエディット、`Kanji`+Ctrl-J の後の Enter の押しで `("commit","漢字")` が `("reply",False)` より先・プリエディットが空で非表示・Enter の離しも False で確定なし（E1）、各テストの後に `daemon_log` に打ったローマ字5つと かんじ・漢字・感じ・行う が無いこと（N2））、`test_preedit_cursor.py`（E2: `kanj` で ("kanj",4,True)、`Kanji`+Ctrl-J で ("漢字",2,True)）、`test_ctrl_letter_case.py`（E3: `j`+CONTROL・`J`+CONTROL|LOCK・`j`+CONTROL|MOD2 で 漢字 と押し True。`J`+CONTROL|SHIFT は返答 False、`("commit","Kanji")` が返答より先、漢字 のプリエディットは出ず空になる — T002 の Orchestrator answer (a) のとおり fcitx5 版の normalize() 後と同じ）、`test_release_once.py`（E4: 各文字の離しは返答 False でシグナル無し、Ctrl-J の押しで 漢字 のプリエディット1回、離しは `[("reply",False)]` だけ、Enter の押しと離しで確定 漢字 は1回）、`test_focus_and_reset.py`（E6: focus_out で確定なし、focus_in の後の `a` が ("a",1,True)。reset で `("commit","漢字")` の後に空で非表示のプリエディット）、`test_passthrough.py`（SC5・E5・N5: 空のときの Ctrl-A・Enter・BackSpace・Ctrl-J の押しと離しが (False,False) で確定も表示のあるプリエディットも無く、続く `Kanji`+Ctrl-J が 漢字。4キーを続けて打つ場合も）。エンジンの不具合は見つからず、`ibus-sekka/src/engine.rs`・`e2e-ibus/ibus_helpers.py` は変えていない。終わった後に ibus-daemon・ibus-engine-sekka の残りは無い（pgrep で確認）。Verify（dispatch_driver.py verify）: pass（exit 0。ibus-sekka の fmt・clippy・cargo test 29 passed・release ビルド、T006 の6ファイル 20 passed、e2e-ibus 全体 57 passed）。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling async-trait v0.1.92
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling zcheapstr v1.4.0
     Compiling enumflags2 v0.7.12
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 10.22s
  ```
- 2026-12-19 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  test engine::tests::keys_with_nothing_typed_pass_without_signals ... ok
  test engine::tests::keyval_zero_passes ... ok
  test engine::tests::the_preedit_mode_is_clear ... ok
  test engine::tests::typing_shows_the_preedit_and_is_handled ... ok
  test factory::tests::engine_paths_are_numbered ... ok
  test ibus_text::tests::attr_list_is_empty_with_the_ibus_signature ... ok
  test ibus_text::tests::empty_text_keeps_the_same_shape ... ok
  test ibus_text::tests::ibus_text_has_the_ibus_signature ... ok
  test ibus_text::tests::ibus_text_holds_type_name_attachments_text_and_attr_list ... ok
  test engine::tests::focus_out_commits_nothing_and_clears ... ok
  test engine::tests::ctrl_j_converts_and_enter_commits_then_passes_the_key ... ok
  test engine::tests::reset_commits_then_clears ... ok
  
  test result: ok. 29 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/7d90ccdab383f894/out/ibus_engine_sekka-7d90ccdab383f894)
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-19 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  plugins: xdist-3.8.0
  collected 39 items
  
  tools/tests/test_public_workflows.py ................................... [ 89%]
  ....                                                                     [100%]
  
  ============================== 39 passed in 0.17s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/e2e-ibus
  configfile: pytest.ini
  plugins: xdist-3.8.0
  created: 4/4 workers
  4 workers [37 items]
  
  .....................................                                    [100%]
  ============================== 37 passed in 0.71s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
