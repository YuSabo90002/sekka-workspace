---
phase: 09-backspace
verified: 2026-09-27T10:57:02Z
status: human_needed
score: 2/4 roadmap success criteria verified (2 require human decision)
covered_files: [".planning/phases/09-backspace/09-01-PLAN.md", ".planning/phases/09-backspace/09-01-SUMMARY.md", ".planning/phases/09-backspace/09-02-PLAN.md", ".planning/phases/09-backspace/09-02-SUMMARY.md", ".planning/phases/09-backspace/09-03-PLAN.md", ".planning/phases/09-backspace/09-03-SUMMARY.md", ".planning/phases/09-backspace/09-04-PLAN.md", ".planning/phases/09-backspace/09-04-SUMMARY.md", ".planning/phases/09-backspace/09-CONTEXT.md", ".planning/phases/09-backspace/09-D155-LOG.md", ".planning/phases/09-backspace/09-D156-UAT.md", ".planning/phases/09-backspace/09-DISCUSSION-LOG.md", ".planning/phases/09-backspace/09-PATTERNS.md", ".planning/phases/09-backspace/09-RESEARCH.md", ".planning/phases/09-backspace/09-REVIEW.md", ".planning/phases/09-backspace/uat/README.md", ".planning/phases/09-backspace/uat/common.sh", ".planning/phases/09-backspace/uat/setup.sh", ".planning/phases/09-backspace/uat/start.sh", ".planning/phases/09-backspace/uat/app.sh", ".planning/phases/09-backspace/uat/stop.sh", ".planning/phases/09-backspace/uat/guide.sh", ".planning/phases/09-backspace/uat/dbus.conf", ".planning/phases/09-backspace/d155-logs/session-header.txt", ".planning/phases/09-backspace/d155-logs/fcitx5-excerpt.txt", ".planning/phases/09-backspace/d155-logs/alacritty-wayland-excerpt.txt", ".planning/phases/09-backspace/d155-logs/gedit-wayland-excerpt.txt", ".planning/phases/09-backspace/d155-logs/d155-alacritty-cells.tsv", ".planning/phases/09-backspace/d155-logs/d155-gedit-cells.tsv", ".planning/phases/09-backspace/red-evidence/09-02-task2-cargo-red.txt", ".planning/phases/09-backspace/red-evidence/09-02-task2-e2e-red.txt", ".planning/phases/09-backspace/red-evidence/09-03-task1-cargo-red.txt", ".planning/phases/09-backspace/d156-logs/session-header.txt", ".planning/phases/09-backspace/d156-logs/d156-alacritty-checks.tsv", ".planning/phases/09-backspace/d156-logs/d156-gedit-checks.tsv", "libsekka/src/context.rs", "libsekka/src/capi.rs", "fcitx5-sekka/src/sekka.cpp", "fcitx5-sekka/test/basic_test.cpp", "e2e/test_printable_key_commit.py", "e2e/test_backspace_after_conversion.py", "e2e/test_key_operations.py", "e2e/test_edge_cases.py"]
covered_digest: "v1:sha256:9ef5066b1068feedbce81b6982b1bff3105589a244d0f715efc76d4eb3755fe7"
behavior_unverified: 0
overrides_applied: 0
behavior_unverified_items: []
human_verification:
  - test: "COMMIT-02 の一般的な主張（確定と同時に Enter/Esc/Tab/矢印/Ctrl 系を押しても確定文字列とキー効果の両方が必ずアプリに届く）を、ロードマップ文言どおり無条件の真として認めるか、それとも todo `.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` へ切り出した例外（Alacritty 上の Claude Code チャット入力欄でのみ確定文字列が消える）を明示的な適用範囲外として受理するかを判断する"
    expected: "cat/nano/gedit では COMMIT-02 は成立する（D156-05〜10 で実機確認済み、全てOK）。しかし Claude Code のチャット入力欄（実際の TUI）では 09-01（D-155）で少なくとも1回 `A-C-esc` の消失が実機ログで確認されており、D-163 の再確認でもこの消失自体は否定されていない（Claude Code 固有の入力処理に起因すると推定されているのみ）。ロードマップの成功基準2は「Enter・Esc・Tab・矢印・Ctrl系のキーを押しても」と無条件に書かれており、TUI を除外する記述はない"
    why_human: "「一般的な真」と「特定のアプリ限定の既知の例外」のどちらとして扱うかは、コードや実機ログでは決められない価値判断であり、ロードマップ成功基準の文言をそのまま満たすとみなせるか、文言を Phase 9 の結果に合わせて訂正すべきかの意思決定が必要"
  - test: "COMMIT-04（成功基準4）の『Alacritty または WezTerm 内の TUI を実際に操作し…目視で確認できる』という要求が、実際に行われた実機確認（Alacritty 上の `cat` と gedit）で満たされたと言えるかを判断する"
    expected: "`cat` は行バッファ方式（canonical mode）で動く単純なパイプツールであり、raw mode で自前の入力ループを持つ実際の TUI（例: nano、Claude Code のチャット欄）とは入力処理の性質が異なる。D-155 の途中の決定（09-04 は `cat`/`nano` と gedit で行うと明記）でも `nano` が挙げられていたが、実際の `09-D156-UAT.md` の28行の表には `cat`（Alacritty）と gedit のみが記録されており、`nano` を含む実際の TUI での確認結果は残っていない。かつ、唯一実際に確認された TUI（Claude Code）はこのフェーズの外側の todo として消失が未解決のまま残っている"
    why_human: "『cat を伴う Alacritty でのテストが成功基準4の言う「TUI」の確認に相当するか』は、成功基準の文言の解釈（TUI の定義をどこまで緩めるか）に関わる判断であり、コードからは決められない。次の一手（成功基準4を Phase 9 の結果に合わせて訂正する／別途 nano 等での確認を追加する／このままロードマップ文言との差異を承知の上で受理する）を選ぶ必要がある"
---

# Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正 Verification Report

**Phase Goal:** 確定と同時に後続キーが転送されても確定文字列がアプリに届くようにし、候補ウインドウ表示中のBackSpaceがアプリへ漏れないようにし、その効果をWayland実機で確認する。
**Verified:** 2026-09-27T10:57:02Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (ROADMAP Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | 未変換ローマ字の直後に記号キー（`+`等）を打っても、それまでの入力が消えずアプリへ届く | ✓ VERIFIED | `libsekka/src/capi.rs:100-102` `is_printable_ascii`（0x20-0x7E）、`dispatch_input` の D-158 分岐（`commit_with_trailing_char`）。単体テスト `context::tests::commit_with_trailing_char_appends_to_whatever_this_key_event_committed` を個別実行し pass を確認。実機: `09-D156-UAT.md` D156-01〜04（Alacritty・gedit とも OK） |
| 2 | 確定と同時にEnter・Esc・Tab・矢印・Ctrl系のキーを押しても、確定文字列とキーの効果の両方がアプリに届く | ? UNCERTAIN（human_verification参照） | 実機: D156-05〜10（cat/gedit）は全てOK。ただし 09-D155-LOG.md `## 追記` により、Claude Code のチャット入力欄（実際のTUI）では非印字キー転送直後の確定文字列消失が別途確認されており（`.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` へ切り出し）、ロードマップ文言は無条件（TUI除外の記載なし）。一般則として真かは human 判断が必要 |
| 3 | 候補ウインドウ表示中にBackSpaceを押してもキーがアプリへ漏れず、その扱いが決め直されている | ✓ VERIFIED | `libsekka/src/context.rs` `backspace()` 全面書き換え（`LastCommit.raw_romaji` 追加、D-160/D-161）、`libsekka/src/capi.rs:123-134` `handle_selecting_key` の BackSpace エントリ。単体テスト `capi::tests::backspace_in_selection_mode_closes_the_window_and_reverts_to_the_romaji`、`context::tests::backspace_after_confirming_a_reselected_word_reverts_to_the_same_raw_romaji` を個別実行し pass を確認。09-CONTEXT.md に本家/ddskk/D-09/D-13比較の記録あり。実機: D156-11〜14（cat/gedit とも最終判定OK、D156-14の生`ng`は用語誤解と09-D156-UAT.md注記で説明済み） |
| 4 | Wayland（Hyprland）上のAlacritty/WezTerm内のTUIを操作し1〜3を目視確認。実デスクトップのfcitx5設定を書き換えない手順。隔離DBus E2Eの緑だけを根拠にしない | ? UNCERTAIN（human_verification参照） | 手順自体は `uat/README.md`・`uat/*.sh` としてリポジトリに存在し、実デスクトップ fcitx5 を書き換えない設計（`/proc/*/exe`判定、専用HOME/XDG_*、絶対パスWAYLAND_DISPLAY）を確認。実機確認は行われ、隔離DBus E2Eの緑だけを根拠にしていないと明記されている（D-157、09-D156-UAT.md）。ただし実際に操作したのは Alacritty 上の `cat`（非TUI）と gedit（GUI、非ターミナル）のみで、実際のTUI（nano等）は09-D155-LOG.mdのD-163改訂で「09-04はcat/nanoとgeditで行う」と明記されていたにもかかわらず、`09-D156-UAT.md`の最終28行の表にはnanoの結果が無い |

**Score:** 2/4 truths verified, 2 require human decision (0 present-but-behavior-unverified)

### Additional Plan-Level Truths (supporting detail)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 5 | D-158範囲: 0x1F/0x7Fは従来どおり確定+転送、0x20/0x7Eは連結 | ✓ VERIFIED | `is_printable_ascii_covers_exactly_0x20_to_0x7e` テストが境界を固定（コード確認、既存 `cargo test` 346件緑の一部） |
| 6 | D-158の実装層: C ABI・`is_romaji_char`本体は無改変 | ✓ VERIFIED | `grep`で`pub extern "C" fn`宣言・`fn is_romaji_char`本体を確認、09-02/09-03/09-04のprohibitionsと矛盾なし |
| 7 | D-166: sekka.cppはコメントのみ変更（ロジック不変） | ✓ VERIFIED | `git show 6bd67c6 -- fcitx5-sekka/src/sekka.cpp` の diff がコメント行のみであることを確認 |
| 8 | D-166: PROJECT.md Key Decisionsの既存行は不変、新規1行のみ追加 | ✓ VERIFIED | `git show 4c179a8 --stat` で `.planning/PROJECT.md \| 1 +`（挿入のみ、削除なし）を確認 |
| 9 | REQUIREMENTS.mdのCOMMIT-01〜04が孤立要件でなく全てPhase 9のいずれかのPLANに宣言されている | ✓ VERIFIED | 4件ともPLAN frontmatterの`requirements:`に出現（09-01: COMMIT-02/04, 09-02: COMMIT-01/02, 09-03: COMMIT-03, 09-04: 全4件）。孤立要件なし |
| 10 | WR-01（`handle_selecting_key`のBackSpace分岐が`backspace()`の戻り値を無視し`debug_assert!`のみに依存） | ⚠️ 既知の警告（現状は不変条件が保たれ実害なし） | `09-REVIEW.md` WR-01、コード確認済み。リリースビルドでは`debug_assert!`が効かないため将来のリグレッションを検出できない設計だが、現時点で `Selecting` 状態に入る経路は `begin_reselect()`（`last_commit.is_some()`必須）のみで、不変条件が破られる経路は無い |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `libsekka/src/capi.rs` | `is_printable_ascii`とD-158分岐、D-09表へのBackSpace追加 | ✓ VERIFIED | 関数・分岐とも存在し、`dispatch_input`/`handle_selecting_key`から呼ばれている |
| `libsekka/src/context.rs` | `LastCommit.raw_romaji`、`commit_with_trailing_char`、`backspace()`書き換え | ✓ VERIFIED | 全て存在、テスト付き |
| `fcitx5-sekka/src/sekka.cpp` | D-155ログに基づくコメント訂正（コード不変） | ✓ VERIFIED | diffで確認済み |
| `fcitx5-sekka/test/basic_test.cpp` | `NonCharKeyCommitsRomajiAndForwards`をD-03/D-162固定に戻す | ✓ VERIFIED | Tabキーでの確定+転送テストとして存在 |
| `e2e/test_printable_key_commit.py` | D-158の隔離DBus E2E（5本） | ✓ VERIFIED | 5テスト収集確認（`pytest --collect-only`） |
| `e2e/test_backspace_after_conversion.py` | D-160/D-161の隔離DBus E2E（4本） | ✓ VERIFIED | 4テスト収集確認 |
| `.planning/phases/09-backspace/uat/` 一式 | 実デスクトップfcitx5を書き換えない手順 | ✓ VERIFIED | README.md・7スクリプト全て存在、`common.sh`に`/proc/*/exe`判定の記述あり |
| `.planning/phases/09-backspace/09-D155-LOG.md` | 48セルの実機ログとCOMMIT-02判定 | ✓ VERIFIED | 行列・判定行（`COMMIT-02 判定: LOSS`）・原因節すべて存在 |
| `.planning/phases/09-backspace/09-D156-UAT.md` | 修正後の実機確認28行とCOMMIT-04判定 | ✓ VERIFIED | 28行の表と`COMMIT-04 判定: PASS`が存在。ただし対象アプリがcat/geditのみである点は上記Truth 4参照 |
| `.planning/PROJECT.md` | Key DecisionsへのD-166の1行 | ✓ VERIFIED | 該当行を確認、既存行は無改変 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| `libsekka/src/capi.rs` (`dispatch_input`) | `libsekka/src/context.rs` (`commit_with_trailing_char`) | D-158分岐 | ✓ WIRED | `grep`で呼び出し確認 |
| `libsekka/src/capi.rs` (`dispatch_input`/`handle_selecting_key`) | `libsekka/src/context.rs` (`backspace()`) | D-160/D-161統一分岐 | ✓ WIRED | 両関数から`backspace()`呼び出し確認 |
| `.planning/phases/09-backspace/09-D155-LOG.md` (`## 原因`) | `fcitx5-sekka/src/sekka.cpp` コメント | D-166訂正 | ✓ WIRED | コメント文言がログの結論（送出順序は正しいがクライアント反映完了は未保証、Claude Code TUI限定の消失）と一致 |
| `.planning/phases/09-backspace/09-D156-UAT.md` (`COMMIT-04 判定:`) | `.planning/PROJECT.md` Key Decisions | Outcome転記 | ✓ WIRED | PROJECT.mdの新規行が`COMMIT-04 判定: PASS`を含む文言と一致 |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| D-158連結（印字キー） | `cargo test --lib context::tests::commit_with_trailing_char_appends_to_whatever_this_key_event_committed -- --exact`（libsekka） | 1 passed | ✓ PASS |
| D-161（選び直し中BackSpace） | `cargo test --lib capi::tests::backspace_in_selection_mode_closes_the_window_and_reverts_to_the_romaji -- --exact`（libsekka） | 1 passed | ✓ PASS |
| D-160（選び直し確定後もLastCommit.raw_romajiを引き継ぐ） | `cargo test --lib context::tests::backspace_after_confirming_a_reselected_word_reverts_to_the_same_raw_romaji -- --exact`（libsekka） | 1 passed | ✓ PASS |
| E2E新規テストの存在 | `pytest e2e/test_printable_key_commit.py e2e/test_backspace_after_conversion.py --collect-only -q` | 9 tests collected | ✓ PASS |
| デバッグマーカー（TBD/FIXME/XXX） | `grep -nE "TBD|FIXME|XXX"` on 全変更ファイル | 該当なし | ✓ PASS |
| 最終ツリー3層テストゲート（オーケストレータ報告、本セッションでは個別テストのみ再実行） | `cargo test`（346）/`ctest`（70/70）/`pytest e2e`（134+1 xfail） | オーケストレータが09-04後に実行し全緑と報告 | ? 再確認は個別テストのみ（フルスイートの再実行は本検証では行っていない、#25/#753の方針どおり） |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| COMMIT-01 | 09-02 | 未変換ローマ字直後の記号キーで入力が消えない | ✓ SATISFIED | Truth 1 |
| COMMIT-02 | 09-01, 09-02 | 確定+非印字キーの両方がアプリへ届く | ? NEEDS HUMAN | Truth 2 |
| COMMIT-03 | 09-03 | 候補ウインドウ表示中BackSpaceの扱いの決め直し | ✓ SATISFIED | Truth 3 |
| COMMIT-04 | 09-01, 09-04 | Wayland実機TUIでの目視確認 | ? NEEDS HUMAN | Truth 4 |

孤立要件（PLANに宣言されずREQUIREMENTS.mdにのみ存在するもの）: なし。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `libsekka/src/capi.rs` | 123-134 | `handle_selecting_key`のBackSpace分岐が`backspace()`の戻り値を無視し、リリースビルドで不変条件破れを検出できない（`debug_assert!`のみ） | ⚠️ Warning | 09-REVIEW.md WR-01。現状は実害なし（`Selecting`状態は常に`last_commit`がSomeで入るため）だが、将来の変更で不変条件が崩れてもリリースビルドで静かにキーを握りつぶすリスクが残る |
| `e2e/test_backspace_after_conversion.py` / `e2e/test_printable_key_commit.py` | 各ファイルの`_コミット列` | 同一実装のヘルパー関数が2ファイルに重複 | ℹ️ Info | 09-REVIEW.md IN-01。保守性の懸念のみ、機能への影響なし |
| `libsekka/src/context.rs` | 436-440 | `backspace()`冒頭の選び直しウインドウを閉じる3行が`cancel()`等と重複（既存パターンの6件目） | ℹ️ Info | 09-REVIEW.md IN-02。既存スタイルの踏襲、機能への影響なし |

デバッグマーカー（`TBD`/`FIXME`/`XXX`）は本フェーズで変更された実装ファイルには見つからなかった（切り出したtodoファイル自体には`TBD（要調査）`があるが、これはフェーズのfiles_modified対象外）。

### Human Verification Required

#### 1. COMMIT-02の一般性の受理判断

**Test:** ロードマップ成功基準2「確定と同時にEnter・Esc・Tab・矢印・Ctrl系のキーを押しても、確定文字列とキーの効果の両方がアプリに届く」を無条件の真として受理するか、Claude CodeチャットTUIでの既知の例外を明示的スコープ外として承認するかを判断する
**Expected:** cat/nano/gedit では全て確認済みでOK（D156-05〜10）。Claude Codeのチャット入力欄では09-01（D-155）の実機ログで少なくとも1回、確定文字列の消失（`A-C-esc`、当時の打鍵先はAlacritty上の`cat`）が観測されており、その後のユーザー再確認は「Claude Code限定、cat/nanoでは起きない」としたが、この2つの観測は09-D155-LOG.md自身が「未解決のまま残す」と明記した食い違いを含む
**Why human:** ロードマップの文言をそのまま満たすとみなすか、Phase 9の結果（D-163: proceed、todoへの切り出し）に合わせて文言を訂正するかは価値判断であり、コード上の検証だけでは決められない

#### 2. COMMIT-04「TUI」要件の充足判断

**Test:** 成功基準4「Alacritty または WezTerm内のTUIを実際に操作し…確認できる」が、実際に行われた確認（Alacritty上の`cat`とgedit）で満たされたと言えるかを判断する
**Expected:** `cat`はcanonicalモードの単純なパイプツールで、実際のTUI（raw modeで自前の入力処理を持つnanoやClaude Codeのチャット欄など）とは性質が異なる。09-D155-LOG.mdのD-163改訂では「09-04の実機確認はAlacritty上のcat/nanoとgeditで行う」と明記されていたが、実際の`09-D156-UAT.md`の28行の表にはnanoが含まれておらず、唯一実際に確認されたTUI（Claude Code）はこのフェーズの外の未解決todoとして残っている
**Why human:** 「catでの確認がTUI要件を満たすか」は成功基準の文言解釈の問題であり、次の一手（成功基準4の文言を訂正する／nano等での追加確認を行う／現状のまま受理する）を選ぶ必要がある

### Gaps Summary

コードレベルの欠落・stub・未配線は見つからなかった。COMMIT-01とCOMMIT-03は実装・単体テスト・実機確認のいずれからも十分な証拠がある。COMMIT-02とCOMMIT-04は、コードと実機記録自体は本フェーズが計画どおり作成しているが、ロードマップ文言（「Enter・Esc・Tab・矢印・Ctrl系のキーを押しても」を無条件に書く成功基準2、「TUIを実際に操作し」と明記する成功基準4）と、実際に確認された範囲（非TUIのcat/gedit止まり、Claude CodeというTUIでは消失が未解決のまま切り出されている）との間に、コードでは埋められない解釈上の差がある。これは実装の不備ではなく、Phase 9が実機ログとユーザーとの対話を通じてすでに一度下した意思決定（D-163: proceed）の射程をロードマップの成功基準の文言に照らしてどう扱うか、という人による最終確認を要する論点として報告する。

---

*Verified: 2026-09-27T10:57:02Z*
*Verifier: Claude (gsd-verifier)*
