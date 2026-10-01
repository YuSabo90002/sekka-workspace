---
phase: 11-alt
plan: 04
subsystem: testing
tags: [fcitx5, libsekka, e2e, alt-passthrough, word-registration, test-04, d177, d185]

requires:
  - phase: 11-alt
    provides: "11-01〜11-03 の Alt 素通しの分岐と test_alt_passthrough.py の30ケース"
  - phase: 10-word-registration
    provides: "登録中のキー表（D-177）と Phase 10 の登録の E2E"
provides:
  - "単語登録と Alt 素通しを1本でつなぐ隔離 DBus E2E（登録中の Alt は何もしない → 登録した語の確定表示で Alt を外して連結 → 登録後の空の Alt+d も素通し）"
  - "`would_forward_outside_registration` のドキュメントへの D-185 の説明（本体は不変）"
  - "3層ゲート（cargo test / ctest / pytest e2e）の全通過で TEST-04 を閉じた"
affects: [11-05]

actuals:
  tokens: 2500
  tasks: 1
  commits: 1
plan_head_before: e236bcb652c6eb9ee1f804103a8d69bb655241ce

tech-stack:
  added: []
  patterns:
    - "登録との組み合わせ E2E は Phase 10 の補助（_client_preedit / _panel）を import せず同じ形で足し、Phase 10 のファイルは変えない"

key-files:
  created: []
  modified:
    - e2e/test_alt_passthrough.py
    - libsekka/src/capi.rs

key-decisions:
  - "挙動は変えない。テストとドキュメントコメントだけを足した（本体の変更なし）"
  - "Alt / Super について would_forward_outside_registration の答えは『登録の外なら転送される』より『登録中は何もしない』の意味になった、とドキュメントに明記した"

requirements-completed: [TEST-04]

coverage:
  - id: D1
    description: "登録中の Alt+d / Alt+Shift+d / Alt+Shift+; / Alt+3 は何もしない（CommitString・ForwardKey なし、単語欄は漢字のまま、続く C-j の候補列の先頭は漢字）"
    requirement: TEST-04
    verification:
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する"
        status: pass
    human_judgment: false
  - id: D2
    description: "C-n Enter で幹事だけが確定して登録され、Nihongo C-j の preedit が幹事（REG-07）。そこで Alt+d は「幹事d」、登録後の空の Alt+d は「d」"
    requirement: TEST-04
    verification:
      - kind: e2e
        ref: "e2e/test_alt_passthrough.py::test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する"
        status: pass
    human_judgment: false
  - id: D3
    description: "3層ゲートが全通過し、test_alt_passthrough.py の31ケースが全て PASSED、Phase 10 の test_word_registration.py は無改変で全て PASSED"
    requirement: TEST-04
    verification:
      - kind: other
        ref: "plan 11-04 Task 1 の <verify> 2ブロック（cargo test / ctest / pytest e2e とノード ID の grep、構造の不変条件）"
        status: pass
    human_judgment: false
  - id: D4
    description: "Wayland の実機での仮想キーボード経由の届き方、Alacritty 上の Vim、nixpkgs のビルドがタグと同じか"
    verification: []
    human_judgment: true
    rationale: "隔離 DBus E2E は fcitx5 の仮想キーボードと Wayland のアプリ側を通らない。11-05 の UAT（D-189）で確かめる"

duration: 約 10 min
completed: 2026-10-01
status: complete
---

# Phase 11 Plan 04: 単語登録との組み合わせと3層ゲート Summary

**登録中の Alt 印字キーは何もせず、登録した語の確定表示では Alt を外して「幹事d」と連結し、登録後は空の Alt+d も「d」を確定する、という両機能をまたぐ流れを隔離 DBus E2E 1本で固定し、3層ゲートの全通過で TEST-04 を閉じた。**

## Performance

- **Duration:** 約 10 min
- **Completed:** 2026-10-01
- **Tasks:** 1
- **Files modified:** 2（新規なし）

## Accomplishments

- `e2e/test_alt_passthrough.py` に補助 `_client_preedit`・`_panel` と、E2E `test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する` を追加（打鍵列は docstring に省略なしで記載）。初回から PASSED。
- `libsekka/src/capi.rs` の `would_forward_outside_registration` に D-185 の説明（登録の外では Alt だけの印字キーが Alt を外した文字として確定されるようになったが、登録中は今までどおりここで吸われる。D-185 表の5行目は D-177 のまま）を足した。本体と名前は不変。

## Task Commits

1. **Task 1: 登録との組み合わせの E2E とドキュメント更新、3層ゲート** - `3812071` (test)

**Plan metadata:** 後続の docs コミット

## ゲート結果（3層）

- `cargo test`: lib 408 passed / 0 failed（11-03 と同数、本プランは Rust のテストを足していない）、bin 19 passed。`cargo fmt --check` 緑
- ctest: `100% tests passed, 0 tests failed out of 76`
- `pytest -v`（e2e 全体）: `189 passed, 1 xfailed in 123.13s (0:02:03)`（11-03 の 188 から +1。xfail は Phase 03.1 から strict で残る既存の `test_脱落_Henkaでは変換が上位5件に含まれる`）
- plan の `<verify>` 2ブロックはどちらも終了コード 0（`test_alt_passthrough.py` の PASSED が31件、指名したノード ID と Phase 10 の登録の E2E 2本・D-158 の未消費の E2E が全て PASSED）

## `test_alt_passthrough.py` が固定した31ケース（決定 ID ごと）

| 決定 ID | テスト（id） | ケース数 | プラン |
|---------|--------------|----------|--------|
| D-185 表の1行目（空） | `test_空のときのAlt印字キーはAltを外した文字を確定し転送しない` | 1 | 11-01 |
| D-185 表の2行目（ローマ字入力中） | `test_ローマ字入力中のAlt印字キーはローマ字に連結して1回で確定する` | 1 | 11-02 |
| D-185 表の3行目（確定表示中） | `test_確定表示中のAlt印字キーは確定語に連結して1回で確定する` | 1 | 11-02 |
| D-185 表の4行目と D-09 の表のキー | `test_候補ウインドウ中のAlt印字キーは選んでいる候補に連結して1回で確定する`（d / space / n / q / j） | 5 | 11-02 |
| D-185 / D-12（学習） | `test_Alt印字キーで確定した候補は学習される` | 1 | 11-02 |
| D-186 | `test_AltShiftや数字のAlt印字キーはそのままの文字を確定する`（AltShift_D / AltShift_colon / Alt_3） | 3 | 11-03 |
| D-189 項目4（自動版） | `test_Alt印字キーのキーリピートは押すたびに確定する` | 1 | 11-03 |
| D-187（確定してから Alt 付きで転送） | `test_Altと文字でないキーは確定してからAlt付きのまま転送する`（Enter / Esc / BackSpace / Tab / Right / F1） | 6 | 11-03 |
| D-187（空は未消費） | `test_空のときのAltと文字でないキーは消費されない`（同じ6 id） | 6 | 11-03 |
| D-188（確定してから修飾キー付きで転送） | `test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する`（CtrlAlt / SuperAlt） | 2 | 11-03 |
| D-188（空は未消費） | `test_空のときのCtrlやSuperが重なったAlt印字キーは消費されない`（同じ2 id） | 2 | 11-03 |
| release（Claude's Discretion） | `test_消費したAlt印字キーを離したイベントは消費しない` | 1 | 11-03 |
| D-185 表の5行目 / D-177 + 表の3行目 + REG-03 / REG-07 | `test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する` | 1 | 11-04 |
| **合計** | | **31** | |

## 構造の不変条件（`439ec88` との比較）

`handle_selecting_key`・`is_selecting_table_key`・`would_forward_outside_registration`・`handle_registration_key` の本体、C ABI の宣言の集合、`sekka.h`・`sekkaconfig.h`・`sekka.conf.in`・`e2e/conftest.py`・`e2e/dbus_helpers.py`・`e2e/test_word_registration.py`・E2E と libsekka の fixtures は不変（verify の2ブロック目で確認）。公開されるソースに `.planning/` のパスは無く、新しい E2E に `Popen`・`dbus-run-session` は無い。

## Decisions Made

- 挙動は変えず、テストとドキュメントコメントだけを足した（plan どおり）。

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## 11-05 への申し送り

実機で確かめる必要が残っている点（隔離 DBus E2E では見えない）:

- Wayland の仮想キーボード経由の届き方（消費した press に対する release が孤立してアプリへ届いたときの見え方）
- Alacritty 上の Vim での Alt 素通しの効き方
- 研究の A1: nixpkgs のビルドがタグと同じか

11-03 から引き継ぐ見どころ: 孤立した release（release 専用の処理は足していない）と、キーリピート（`Alt+j` の press を Repeat 付きで繰り返しても1回ずつ確定することは E2E で確認済みだが、実機のリピートの見え方は UAT）。

登録まわりで UAT に入れる価値があるもの: 登録中に Alt を押しても単語欄・アプリが変化しないこと（E2E は client preedit と panel の中身までを観測し、classicui の描画は見ていない）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

11-05（実機 UAT、`11-D189-UAT.md`）へ進める。ブロッカーなし。

---
*Phase: 11-alt*
*Completed: 2026-10-01*

## Self-Check: PASSED

- `e2e/test_alt_passthrough.py`・`libsekka/src/capi.rs` は存在し、コミット `3812071` が履歴にある
- 受け入れ基準: 新しい E2E が PASSED、D-185 の説明が足され本体は `439ec88` と同じ、3層ゲートが全て緑、`sekka.h`・共通ヘルパー・辞書は不変
