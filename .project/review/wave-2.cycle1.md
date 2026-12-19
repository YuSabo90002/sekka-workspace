# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

Inspection mode: immutable patch。sidecar は b84d782（T006 の landing 0a07849 の後に `.project/build/verify-ledger.jsonl` を記録するだけのコミットが1つ乗った checkout）。T006 は `git diff 0a07849^ 0a07849` で見た。同一性の証明:
(a) `git log -1 --format=%P 0a07849` は 59af0d322864381c26d16425c91e4cda5969a0c5 で、T006 の task ファイルに記録された base と一致する。
(b) `git diff --name-only 0a07849 b84d782` は `.project/build/verify-ledger.jsonl` だけで、判断に使ったファイル（`e2e-ibus/` の6つのテスト、`e2e-ibus/conftest.py`・`e2e-ibus/ibus_helpers.py`、`ibus-sekka/src/*.rs`）はどれも、sidecar の blob が landing の blob と同じである。
Verify の証拠: orchestrator の isolated Verify（sidecar `gsd-path-verify/task-t006-verify`、base 59af0d3 に T006 の patch だけを当てたもの）は exit 0。記録 `.git/gsd-path/dispatch/gsd-path-M029/T006/manual-2026-12-19T114428+0000/verify.json` の stdout には次がある: ibus-sekka の `cargo test --locked` が「29 passed; 0 failed」、T006 の6ファイルが「16 workers [20 items] … 20 passed in 1.15s」、`e2e-ibus` 全体が「16 workers [57 items] … 57 passed in 1.60s」。`set -e` の下で `cargo fmt --check` と `cargo clippy --locked --all-targets -- -D warnings` もその前に通っている。landing の時に、T003 と T004 の Verify も回帰として exit 0 で通っている（同じ verify.json の `regressions`。T003 は 29 passed、T004 は 37 passed と tools の 39 passed）。

## T006 — e2e-ibus に打鍵表の5行と Enter での確定・素通し・カーソル・Ctrl 付きの英字の大小・離し・フォーカスの喪失と reset の E2E を足す: pass

- ✅ T006/AC1 — `e2e-ibus/test_conversion_table.py:14-20` の `CONVERSION_TABLE` は、5行（kanji→かんじ、Kanji→漢字、kanJi→感じ、OkonaU→行う、KAnji→漢字）を parametrize する。`:44-55` で、ローマ字の各押しが True であること、Ctrl-J の押しが True で離しが False であること、最後の `preedit` が `(expected, True)` であること、確定が無いことを確かめる。辞書はハーネスの `ibus_sekka` fixture（T004、`e2e/fixtures/uppercase-rescue-dict.skk` を変換したもの）を使い、T006 はハーネスに手を入れていない。isolated Verify の 20 passed に含まれる。どれかの行の変換を違えれば、`assert (text, visible) == (expected, True)` で落ちる。
- ✅ T006/AC2 — `test_conversion_table.py:58-80`: `Kanji` と Ctrl-J の後、Enter の押しの返答は False で、`commit` は `[("commit", "漢字")]` だけ。`events.index(("commit", "漢字")) < events.index(("reply", False))` で、確定が返答より先に届くこと（E1）を確かめる。その後のプリエディットは `("", False)` で、Enter の離しも False で確定は無い。N2: どちらのテストも、最後に `_assert_log_has_no_content` で `daemon_log` に `_SECRETS`（打ったローマ字5つと、かんじ・漢字・感じ・行う）が無いことを確かめる（`:23`、`:37-41`）。`daemon_log` は ibus-daemon の stdout と stderr で（`e2e-ibus/conftest.py:359-364`、`stderr=subprocess.STDOUT`）、ibus-daemon が起こすエンジンはこれを継ぐ。
- ✅ T006/AC3 — E2（held-out）。裁定は AC3 に字句どおりにある。`e2e-ibus/test_preedit_cursor.py:20-31` は、`kanj` の後が `("kanj", 4, True)`、`Kanji` と Ctrl-J の後が `("漢字", 2, True)` であることを確かめる。カーソルをバイトの位置（6）のまま渡せば落ちる。PLAN の Held-out checks の行 E2→T006→`e2e-ibus/test_preedit_cursor.py` があり、このファイルは T006 の files にあって Verify が名前で走らせる。結果は 20 passed に含まれる。
- ✅ T006/AC4 — E3（held-out）。裁定は AC4 にあり、orchestrator の裁定 (a)（commit dbbbdf6 で直した AC）に合う。`e2e-ibus/test_ctrl_letter_case.py:22-39` は、`j`+CONTROL・`J`+CONTROL|LOCK・`j`+CONTROL|MOD2 の3つで、押しが True、離しが False、プリエディットが `("漢字", True)`、確定が無いことを確かめる。`:42-54` は `J`+CONTROL|SHIFT で次を確かめる: 返答が False、`[("commit", "Kanji")]` が返答より先に届く、漢字 のプリエディットは1度も出ない、最後のプリエディットが `("", False)`。fcitx5 版の `normalize()` 後と同じ形である。Held-out checks の行 E3 のファイルで、files にあり、Verify が走らせる。
- ✅ T006/AC5 — E4（held-out）。裁定は AC5 にある。`e2e-ibus/test_release_once.py:20-52` は、`Kanji` の各文字で、押しの後のプリエディットが打った分と同じになることを確かめる（2度入れば `typed` と食い違う）。各文字の離しは、`events == [("reply", False)]` を厳密に確かめる。Ctrl-J の押しでは、プリエディットの列が `["漢字"]` のちょうど1つで、確定は無い。Ctrl-J の離しは `events == [("reply", False)]` だけ。続く Enter の tap の確定は `[("commit", "漢字")]` の1つだけ。Held-out checks の行 E4 のファイルで、files にあり、Verify が走らせる。
- ✅ T006/AC6 — E6（held-out）。裁定は AC6 にある。`e2e-ibus/test_focus_and_reset.py:26-37`: 漢字 に変換した後の `focus_out()` で確定は届かない。`focus_in()` の後に `a` を打つと、最後のプリエディットは `("a", 1, True)` になる（前の 漢字 は残らない）。`:40-49`: `reset()` で `[("commit", "漢字")]` が届き、確定より後のプリエディットの最後は `("", False)`。Held-out checks の行 E6 のファイルで、files にあり、Verify が走らせる。
- ✅ T006/AC7 — `e2e-ibus/test_passthrough.py:12-17` は、Ctrl-A・Enter・BackSpace・Ctrl-J（E5）を parametrize する。`:25-36` は、何も打っていないときの tap が `(False, False)` で、確定も、文字や表示のあるプリエディットも無いこと（N5）を確かめる。その後に `Kanji` と Ctrl-J を打つと、`("漢字", 2, True)` になる。`:39-44` は、4キーを続けて打っても同じであることを確かめる。キーを1つでも食べれば `(False, False)` で落ちる。
- ✅ T006/AC8 — verify.json の最後の段 `cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto` は 57 passed（T004 の `test_walking_skeleton.py`・`test_isolation_invariants.py` を含む）。`ibus-sekka/src/engine.rs` は変えていない（`git diff --name-only 0a07849^ 0a07849` に無い）。それでも Verify の ibus-sekka の fmt・clippy・`cargo test --locked`（29 passed）・release ビルドは通っている。
- ✅ T006/IF1, T006/IF2, T006/IF3, T006/IF4, T006/IF5, T006/IF6, T006/IF7, T006/IF8, T006/IF9 — T006 は Interface contract の API だけを使う: fixture `ibus_sekka`、`process_key`・`tap`・`type_text`・`events`・`clear_events`・`focus_out`・`focus_in`・`reset`・`daemon_log`、定数 `CONTROL_MASK`・`LOCK_MASK`・`MOD2_MASK`・`SHIFT_MASK`・`RELEASE_MASK`・`KEYVAL_RETURN`・`KEYVAL_BACKSPACE`、`keycode_of`。`e2e-ibus/ibus_helpers.py` と `e2e-ibus/conftest.py` は変えていない（diff に無い）ので、名前と形は T004 のままである。`e2e/` からの import は無い。
- ✅ パスの範囲 — 変えたパスは files の6つ（`e2e-ibus/test_*.py`）と T006 の task ファイルだけ。task ファイルで変わったのは、orchestrator の持つ `status`・`agent`・`base` と、Log への追記だけ（`git diff 0a07849^ 0a07849 -- .project`）。契約の本文は変わっていない。M030〜M032 の範囲（候補ウィンドウ、選び直し、単語登録、設定、通知、パッケージ）に触れるテストは無い。

Warnings (non-blocking):
- T006 の Log の「orchestrator Verify」の output tail は stderr の末尾（Compiling の行）だけで、pytest の結果が見えない。pass の証拠は verify.json の stdout（20 passed・57 passed）から取った。
- N2 の検査は否定の形（ログに中身が無い）なので、仮に `daemon_log` が空でも通る。ただし、エンジンの stderr が `daemon_log` に入ることはハーネスの構造（`conftest.py:359-364`）で決まっている。`ibus-sekka/src/*.rs` の `eprintln!` は固定の文言と辞書のパスだけで、打鍵・プリエディット・確定の中身は出していない（`engine.rs:153,166,193,348,351`、`main.rs:47-84`）。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、 続けて Enter を打つと 漢字 が確定し、Enter はアプリへ渡る（fcitx5 版と同じく改行が入る）。fcitx5-sekka の `docs/usage.md` の打鍵表の5行（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J）が fcitx5 版と同じ プリエディットになる。: pass
- ✅ T006/AC1（打鍵表の5行のプリエディット）と T006/AC2（Enter の押しで `("commit","漢字")` が `("reply", False)` より先に届き、Enter がアプリへ渡る）は、隔離した ibus-daemon で緑である（isolated Verify で 20 passed・57 passed、exit 0）。E1（criterion SC1、ordering）は `test_conversion_table.py:72` の index の比較で縛られている。held-out の辺の結果: E2 は `e2e-ibus/test_preedit_cursor.py`、E3 は `e2e-ibus/test_ctrl_letter_case.py`、E4 は `e2e-ibus/test_release_once.py`、E6 は `e2e-ibus/test_focus_and_reset.py` で、4つとも T006 の Verify の2段目（6ファイルを名前で指定、20 passed）と3段目（全体、57 passed）に入っている。それぞれの裁定に合うことは T006/AC3〜AC6 で見た。N2（judgment）: エンジンのログに打鍵・プリエディット・確定の中身は出ない。E2E の `_assert_log_has_no_content` が、各行の後の `daemon_log` を見て確かめている。エンジンの `eprintln!` も固定の文言だけである（`engine.rs:153,166,193,348,351`）。N1（judgment、ハーネス）: T006 は `e2e-ibus/conftest.py` を変えていない。環境は空から組み、`DISPLAY`・`WAYLAND_DISPLAY`・`IBUS_ADDRESS` は禁止、`--replace` は禁止の引数、servicedir は無く、`dbus-run-session` も使わない（`conftest.py:55-77,95,138`）。

### SC5 — 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの Enter・BackSpace は、Sekka が何もせずアプリへ渡る。: pass
- ✅ T006/AC7: `e2e-ibus/test_passthrough.py` は、隔離した ibus-daemon で、何も打っていないときの Ctrl-A・Enter・BackSpace・Ctrl-J の押しと離しが `(False, False)` で、確定も表示のあるプリエディットも無いことを確かめ、緑である（isolated Verify で 57 passed）。E5（criterion SC5）: 空のときの Ctrl-J・Enter・BackSpace の素通しは、同じテストの parametrize の行である。N5（criterion SC5）: キーを黙って食べないことは、返答の False の厳密な比較で縛られている。素通しの後に `Kanji` と Ctrl-J が `("漢字", 2, True)` になるので、状態も壊れない。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T006 の Log の Verify の output tail には stderr しか無い（pytest の結果は verify.json の stdout にある）。N2 は否定の検査である（エンジンの stderr が daemon_log に入ることはハーネスの構造で保証される）。
