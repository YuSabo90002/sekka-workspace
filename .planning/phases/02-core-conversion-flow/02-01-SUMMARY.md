---
phase: 02-core-conversion-flow
plan: 01
subsystem: testing
tags: [roadmap, spec-alignment, regression-test, romaji, hyphen]

# Dependency graph
requires:
  - phase: 01.4-learning-wiring
    provides: 学習の記録配線（D-32〜D-41）が確定し、Phase 2 の物差しとして参照できる操作モデルの累積結果
provides:
  - ROADMAP.md Phase 2 節の成功基準6項目（D-08改の遅延コミット観測点で書き直したもの）
  - 検証経路（ヘッドレスDBus一本、D-43/D-44）の明文化
  - ハイフン`-`が文字キーであることの三者一致確認と回帰テスト3件
affects: [02-02, 02-03, 02-04, 02-05, 02-06, 02-07]

# Actuals (#2632)
actuals:
  tokens: 1789
  tasks: 2
  commits: 2

# Tech tracking
tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - .planning/ROADMAP.md
    - libsekka/src/capi.rs
    - libsekka/src/conversion.rs
    - libsekka/src/romaji.rs

key-decisions:
  - "spec.md FR-003/FR-014・REQUIREMENTS.md FR-003・実装（is_romaji_char / classify_input_shape / romaji.rsのrule!）の三者はすでに一致していたため、実装修正は行わずテスト追加のみでOpen Question 1を閉じた"
  - "ROADMAP.md Phase 2節はEditツールによる区間置換のみで書き換え、Write全体置換は行わなかった（T-02-01-01のmitigation）"

requirements-completed: [FR-003, FR-014]

coverage:
  - id: D1
    description: "ROADMAP Phase 2の成功基準をD-50改訂表どおり6項目へ書き換え、検証経路（D-43/D-44）段落を追加"
    requirement: ""
    verification:
      - kind: other
        ref: "sed -n '/^### Phase 2.../,/^### Phase 3:/p' .planning/ROADMAP.md による新文言5語存在・旧文言2件不在・6項目確認（02-01-PLAN.md Task 1 <verify>）"
        status: pass
    human_judgment: false
  - id: D2
    description: "ハイフン`-`が文字キーであることをspec.md・REQUIREMENTS.md・実装の三者で確認し、cargo testの回帰テスト3件で固定"
    requirement: "FR-003"
    verification:
      - kind: unit
        ref: "libsekka/src/capi.rs#is_romaji_charはハイフンを文字キーとして受理する"
        status: pass
      - kind: unit
        ref: "libsekka/src/conversion.rs#classify_input_shapeはハイフンを含む入力を正しく分類する"
        status: pass
      - kind: unit
        ref: "libsekka/src/romaji.rs#convertはハイフンを長音記号として変換する"
        status: pass
    human_judgment: false

# Metrics
duration: 25min
completed: 2026-09-23
status: complete
---

# Phase 2 Plan 01: 物差しを先に正す（ROADMAP改訂とハイフン分類確定）Summary

**ROADMAP Phase 2の成功基準をD-08改の遅延コミット観測点へ全面改訂し、ハイフン`-`が文字キーであることをspec.md・REQUIREMENTS.md・実装の三者一致で確認して回帰テスト3件で固定した**

## Performance

- **Duration:** 25 min
- **Started:** 2026-09-23T00:00:00Z（概算）
- **Completed:** 2026-09-23
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- ROADMAP.md「### Phase 2: コア変換フロー検証」節の成功基準を、Phase 1.1時点の文言（Ctrl-J即確定・取消で元の確定語に戻る等）から、D-08改（遅延コミット）・D-09・D-12準拠の6項目へ書き換えた。新SC5（記号・数字の入力形分岐、D-51）を追加し、検証経路段落（D-43ヘッドレスDBus一本・D-44 waylandim不再検証）を新設した
- Phase 2節以外（Phase 3以降）の記述は1行も変えていない（`git diff --stat`で確認済み。差分は該当区間の1箇所のみ）
- 02-RESEARCH.md Open Question 1（ハイフン`-`の分類が未決）を、spec.md FR-003/FR-014・REQUIREMENTS.md FR-003・実装（`is_romaji_char`・`classify_input_shape`・`romaji.rs`の`rule!("-", "ー")`）を実際に読んで突き合わせ、閉じた。三者はすでに一致しており（`-`は文字キー）、実装修正は不要だった
- `capi.rs`・`conversion.rs`・`romaji.rs`に1件ずつ回帰テストを追加し、`cargo test --lib`は218/218 pass、`cargo clippy -- -D warnings`・`cargo fmt --check`も通ることを確認した

## Task Commits

Each task was committed atomically:

1. **Task 1: ROADMAP Phase 2の成功基準をD-50の改訂表どおりに書き換える** - `a5c6b6a` (docs)
2. **Task 2: ハイフン`-`の分類を仕様と実装の突き合わせで確定し、回帰テストで固定する** - `bdf7d83` (test)

**Plan metadata:** （このコミットで確定）

## Files Created/Modified

- `.planning/ROADMAP.md` - Phase 2節の成功基準6項目と検証経路段落を改訂（区間Editのみ）
- `libsekka/src/capi.rs` - `is_romaji_char`単体でハイフンを固定するテストを1件追加
- `libsekka/src/conversion.rs` - `classify_input_shape`でハイフンを含む2入力（`ra-men`/`2023-nen`）を固定するテストを1件追加
- `libsekka/src/romaji.rs` - `convert("ra-men")`を`らーめん`に固定するテストを1件追加

## Decisions Made

- **三者一致の確認結果（Task 2の裁定）**: spec.md FR-003（341行付近）・FR-014（349行付近）はいずれも文字キー集合に`-`を明記しており、REQUIREMENTS.md FR-003の説明文も同じ集合を列挙している。実装側は`is_romaji_char`末尾の`|| keysym == b'-' as u32`、`classify_input_shape`の`NumberPrefixed`文字クラス`matches!(c, '@' | ';' | '-')`、`romaji.rs`の`rule!("-", "ー")`のいずれも`-`を文字キー／長音記号として扱っている。**三者は食い違っておらず、実装修正は不要だった**。02-CONTEXT.md Claude's Discretionの裁定ルール（spec.mdを正とする）を適用する場面自体が発生しなかった
- ROADMAP.mdの書き換えはEditツールによる区間置換のみとし、Write全体書き換えは一切行わなかった（脅威T-02-01-01のmitigation。`git diff --stat`で変更が該当区間1箇所のみであることを確認）

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None。Task 2の`read_first`で指示された実装済みの事実（`is_romaji_char`・`rule!("-", "ー")`・`NumberPrefixed`の文字クラス）はすべて実際のソースを読んで確認し、記載どおりであることを検証した。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- ROADMAP Phase 2の成功基準がD-08改以降の仕様と整合し、後続プラン（02-02〜02-07）のE2E期待値が正しい物差しを参照できる状態になった
- ハイフン`-`の分類が三者一致で確定し、cargo testの回帰テストで固定されたため、02-04（大文字規則）・02-06（記号・数字分岐）でこの分類を前提にした期待値を安心して書ける
- ブロッカーなし。次は02-02-PLAN.md（E2E実行環境の導入）

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-23*

## Self-Check: PASSED
