---
phase: 02-core-conversion-flow
plan: 07
subsystem: testing
tags: [pytest, cargo-test, ctest, cmake, e2e, phase-gate, build-config]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plans 04/05/06)
    provides: 大文字規則4パターン・遅延計測(SC1/SC2)、選び直しキーマップ・確定表示状態キー種別(SC3/SC4)、記号・数字入力形分岐(SC5)を固定したE2Eテスト66本。3プランとも production コード（libsekka/fcitx5-sekka）を1行も変更せず、Wave 3全体としての不具合報告はゼロ件だった
provides:
  - ROADMAP Phase 2 SC6（検証で発見した不具合はすべて修正され、SC1〜SC5が再検証済みである）の充足記録（不具合ゼロという事実の記録＋3層フルパイプライン一括グリーン）
  - .planning/config.json workflow.build_command への cmake --install ステップ追加（02-03由来のdeferred item解消。.sekka-prefix/lib64/fcitx5/sekka.soが再ビルド後に確実に更新されるようになった）
  - SC1〜SC5とE2Eテスト関数名の対応表、SC2の実測中央値・最大値、E2Eフルスイート実行時間の記録
affects: [03-dictionary-fuzzy-search, "/gsd-verify-work のPhase 2確認"]

# Actuals (#2632) — chars/4 over the files actually changed, NOT a harness token count.
actuals:
  tokens: 816
  tasks: 2
  commits: 1
plan_head_before: 3c7bfa6d9b5dde29dbef72a0664852341d2db2a4

tech-stack:
  added: []
  patterns:
    - "Wave 3（不具合検出役）とWave 4（不具合修正役）の分離が想定どおりに機能し、赤が0件だった場合にその事実をそのまま記録する運用（修正の捏造をしない）を実際に踏んだ最初のケースになった"
    - "workflow.build_command の変更検証は「変更前mtime記録→ソースをtouch→build_command再実行→変更後mtimeが進んでいることを確認」という最小の実験で行い、cmakeの再設定オプション（-DCMAKE_INSTALL_PREFIX明示）もあわせて固定した"

key-files:
  created: []
  modified:
    - .planning/config.json
    - .planning/phases/02-core-conversion-flow/deferred-items.md

key-decisions:
  - "Wave 3の3プラン（02-04/02-05/02-06）のSUMMARYを確認した結果、.planning/debug/にg-02-*.mdが1件も無く、e2e/にxfailマーカーも無く、git diff --stat 92d5e07..HEAD -- libsekka fcitx5-sekkaが空であることから、修正すべき不具合はゼロ件と判断した。修正を捏造せず、その事実をそのままTask 1のacceptance_criteria確認結果として記録した"
  - "orchestratorのassigned_handoffに従い、02-03がdeferred-items.mdへ送った「workflow.build_commandがcmake --installを含まない」不備をTask 1の一部として解消した。.planning/config.jsonは本プランのfiles_modified外だが、次にfcitx5-sekka/src/を変更するかconfig.jsonを扱うプランで対応するよう明示的に指名されていたため、Rule 2/3相当の認可済み逸脱として実施した"
  - "cmake設定行に-DCMAKE_INSTALL_PREFIX=\"$SEKKA_PREFIX\"を明示追加した。既存のCMakeCacheはすでに.sekka-prefixを指していたため実害はなかったが、インストール先をキャッシュの暗黙値に依存させず明示することで、fcitx5-sekka/buildを新規に作り直した場合でも同じ結果になるようにした"
  - "SC2の実測値はTask 2のフルパイプライン再ビルド後に再計測した値（中央値0.441ms・最大値0.662ms・最小値0.320ms、20サンプル）を正として記録した。02-04時点の値（中央値0.532ms・最大値0.700ms）とは別回のマシン負荷下の実測であり、どちらも100ms閾値に対して2桁以上の余裕がある"

requirements-completed: [FR-001, FR-002, FR-003, FR-014]

coverage:
  - id: D1
    description: "大文字規則4パターン（nihongo→にほんご、Nihongo→日本語、kanJi→感じ、OkonaU→行う、D-47）がROADMAP Phase 2 SC1として再検証済みである"
    requirement: "FR-002"
    verification:
      - kind: e2e
        ref: "e2e/test_uppercase_patterns.py::test_大文字規則4パターンが遅延コミットで正しく確定する (4 parametrize cases)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Ctrl-JのE2E遅延が100ms以下であることがSC2として再ビルド後の同一成果物に対して再実測・再検証されている（中央値0.441ms・最大値0.662ms・最小値0.320ms、20サンプル）"
    requirement: "FR-014"
    verification:
      - kind: e2e
        ref: "e2e/test_latency.py::test_ctrl_jのE2E遅延が中央値と最大値ともに100ms未満である（実測: 中央値0.441ms 最大値0.662ms 最小値0.320ms）"
        status: pass
    human_judgment: false
  - id: D3
    description: "選び直しモードのキーマップ全分岐（次候補/前候補/確定/取消/直接切替/その他/01.1 D-06）がSC3として再検証済みである"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_key_operations.py（選び直しモード関連ケース、direnv exec . pytest e2e/test_key_operations.py -v）"
        status: pass
    human_judgment: false
  - id: D4
    description: "確定表示状態のキー種別（非文字キー/文字キー）・単一フラッシュ点、辞書に一致がない語・未変換ローマ字・記号のみバッファ・空バッファのエッジケースがSC4として再検証済みである"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_key_operations.py（確定表示状態関連ケース）、e2e/test_edge_cases.py（全5件）"
        status: pass
    human_judgment: false
  - id: D5
    description: "記号・数字の入力形分岐（分岐3=数字のみ/分岐4=数字始まり/分岐6=記号）と混在バッファの記号分岐フォールバックがSC5として再検証済みである"
    requirement: "FR-003"
    verification:
      - kind: e2e
        ref: "e2e/test_symbol_number.py（全6件）"
        status: pass
    human_judgment: false
  - id: D6
    description: "ROADMAP Phase 2 SC6（検証で発見した不具合はすべて修正され、SC1〜SC5が再検証済みである）が充足された。Wave 3が記録した不具合はゼロ件（.planning/debug/にg-02-*.md無し、xfailマーカー無し、libsekka/fcitx5-sekkaへの差分ゼロ）であり、その事実をそのまま記録したうえで、フルパイプライン再ビルド後の同一成果物に対してcargo test(218+9件)/ctest(18/18件)/pytest e2e(66件)の3層が連続実行され全緑（期待失敗・想定外成功0件）だった"
    verification:
      - kind: unit
        ref: "cd libsekka && cargo test（218 passed + 9 passed、0 failed）"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build --output-on-failure（18/18 passed）"
        status: pass
      - kind: e2e
        ref: "direnv exec . pytest e2e/ -v（66 passed in 28.67s、xfailed/xpassed 0件）"
        status: pass
    human_judgment: false

# Metrics
duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 2 Plan 7: Wave 3不具合ゼロの確定記録と3層フェーズゲート再検証 Summary

**Wave 3（02-04/02-05/02-06）が記録した不具合はゼロ件であったことを確認・記録し、`.planning/config.json`のビルドコマンドにインストール漏れの修正を1件加えたうえで、フルパイプライン再ビルド後にcargo test(218+9)/ctest(18/18)/pytest e2e(66)の3層を同一成果物に対して一括グリーンにしてROADMAP Phase 2 SC6を充足した**

## Performance

- **Duration:** single-session
- **Started:** 2026-09-23（頃）
- **Completed:** 2026-09-22T16:38:13Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Task 1: Wave 3の3プラン（02-04/02-05/02-06）のSUMMARYと`.planning/debug/`・`e2e/`を確認し、修正すべき不具合が1件も無いことを確定した（`git diff --stat 92d5e07..HEAD -- libsekka fcitx5-sekka`が空、`.planning/debug/`直下にg-02-*.mdが0件、`e2e/`にxfailマーカーが0件、`cargo test --lib`/`cargo clippy -- -D warnings`/`cargo fmt --check`すべて緑）。修正を捏造せず、この事実をそのまま記録した
- Task 1（assigned_handoff）: `deferred-items.md`が指名していた「`workflow.build_command`が`cmake --install`を含まず、`fcitx5-sekka/src/`変更後に`.sekka-prefix/lib64/fcitx5/sekka.so`が更新されない」不備を解消した。`fcitx5-sekka/src/sekka.cpp`をtouchして更新後のコマンドを実行し、`sekka.so`のmtimeが実際に進む（1790090787→1790094888）ことを確認した。`deferred-items.md`のstatusを`resolved`に更新した
- Task 2: `.planning/config.json`の`workflow.build_command`でフルパイプラインを再ビルド（`cargo build`→`cargo cinstall --release`→`cmake -S ... -B ... -DENABLE_TEST=ON`→`cmake --build`→`cmake --install`）し、同一成果物に対して`cargo test`（218+9 passed）・`ctest`（18/18 passed）・`pytest e2e/ -v`（66 passed、xfailed/xpassed 0件）を連続実行し全緑を確認した
- Task 2: ROADMAP Phase 2のSC1〜SC5について、対応するE2Eテスト関数の一覧表（下記）とSC2の実測値（中央値0.441ms・最大値0.662ms・最小値0.320ms、20サンプル）、E2Eフルスイート実行時間（28.67秒、66件）、単一ファイル実行時間（`test_smoke.py`、0.52秒、pytest計測）を記録した

## SC1〜SC5 とテスト関数の対応表（SC6の根拠）

| SC | 内容 | 対応テスト | 結果 |
|----|------|-----------|------|
| SC1 | 大文字規則4パターン（D-47） | `e2e/test_uppercase_patterns.py::test_大文字規則4パターンが遅延コミットで正しく確定する`（4 parametrize） | PASS |
| SC2 | E2E遅延100ms以下 | `e2e/test_latency.py::test_ctrl_jのE2E遅延が中央値と最大値ともに100ms未満である`（実測: 中央値0.441ms・最大値0.662ms・最小値0.320ms、20サンプル） | PASS |
| SC3 | 選び直しモードのキーマップ全分岐 | `e2e/test_key_operations.py`（次候補/前候補/確定/取消/直接切替/その他/01.1 D-06、17ケース） | PASS |
| SC4 | 確定表示状態のキー種別・単一フラッシュ点・エッジケース | `e2e/test_key_operations.py`（非文字キー5/文字キー13/単一フラッシュ点/ローマ字非文字キー、20ケース）+ `e2e/test_edge_cases.py`（辞書非一致2/未変換ローマ字1/記号のみ1/空バッファ1、5ケース） | PASS |
| SC5 | 記号・数字の入力形分岐 | `e2e/test_symbol_number.py`（分岐3/4/6、混在バッファ、6ケース） | PASS |
| SC6 | 検証で発見した不具合の修正＋SC1〜SC5の再検証 | Wave 3の不具合0件を確認・記録＋本プランの3層一括グリーン（本表自体がSC6の根拠） | PASS |

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 3の不具合ゼロ確認とbuild_commandインストール漏れの修正** - `c074d8d` (fix)
2. **Task 2: フルパイプライン再ビルドと3層の全面再検証（フェーズゲート）** - コード変更なし（検証専用タスクのため、production/testファイルへの差分は無し。結果は本SUMMARYに記録）

**Plan metadata:** 本コミットで確定

## Files Created/Modified
- `.planning/config.json` - `workflow.build_command`に`cmake --install fcitx5-sekka/build`を追加し、`-DCMAKE_INSTALL_PREFIX`を明示（02-03由来のdeferred item解消）
- `.planning/phases/02-core-conversion-flow/deferred-items.md` - 上記項目のstatusを`open`から`resolved`へ更新

## Decisions Made

- Wave 3の3プランのSUMMARY・`.planning/debug/`・`e2e/`のxfailマーカー・`libsekka`/`fcitx5-sekka`へのgit diffの4点をすべて確認したうえで「修正すべき不具合はゼロ件」と判断した。修正を捏造しない、というprohibitionを文字通り実行した
- assigned_handoffに従い、本プランの`files_modified`に含まれない`.planning/config.json`を認可済み逸脱として修正した。修正内容は`cmake --install`の追加と`-DCMAKE_INSTALL_PREFIX`の明示の2点のみに留め、新しい抽象を発明しなかった
- SC2の実測値はTask 2で再計測した値（中央値0.441ms・最大値0.662ms）を正として記録した。02-04時点の値（中央値0.532ms）とは別回の実測でありマシン負荷の揺らぎの範囲内だが、どちらも100ms閾値に対して2桁以上の余裕があることに変わりはない

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking, orchestrator-authorized] `.planning/config.json`のworkflow.build_commandにcmake --installステップを追加**
- **Found during:** Task 1（assigned_handoffによりorchestratorから明示的に指名）
- **Issue:** `workflow.build_command`が`cmake --build`までしか実行せず、`cmake --install`を含まないため、`fcitx5-sekka/src/`を変更したあとに`build_command`をそのまま実行しても`.sekka-prefix/lib64/fcitx5/sekka.so`（fcitx5が実際にロードするインストール済み成果物）が更新されなかった（02-03で発見、`deferred-items.md`に記録済みだった既知の不備）
- **Fix:** `workflow.build_command`の末尾に`&& cmake --install fcitx5-sekka/build`を追加し、`cmake -S ... -B ...`の設定行に`-DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"`を明示した
- **Files modified:** `.planning/config.json`, `.planning/phases/02-core-conversion-flow/deferred-items.md`
- **Verification:** `fcitx5-sekka/src/sekka.cpp`をtouchしてから更新後の`workflow.build_command`を実行し、`.sekka-prefix/lib64/fcitx5/sekka.so`のmtimeが1790090787→1790094888へ実際に進むことを確認した
- **Committed in:** `c074d8d`

---

**Total deviations:** 1 auto-fixed（Rule 3、orchestrator-authorized handoff）
**Impact on plan:** `.planning/config.json`は本プランの`files_modified`外だが、orchestratorのassigned_handoffにより明示的に指名された対応であり、スコープ外の巻き込み修正ではない。修正内容もdeferred-items.mdが指定した2行分の変更に限定され、新しい抽象や設計変更は行っていない。

## Issues Encountered

None。Wave 3から本プランへ引き渡された不具合報告そのものが無かったため、Task 1の「不具合修正」フェーズは実質的に「不具合が無いことの確認」となり、計画どおりの分岐（`<objective>`の「赤が0件だった場合も正常な結果」）をそのまま辿った。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- ROADMAP Phase 2の全成功基準（SC1〜SC6）が自動テストで固定・再検証済みとなり、Phase 2は完了状態になった
- `.planning/REQUIREMENTS.md`のFR-001/FR-002/FR-003/FR-014は`requirements.ready-ids`で4件ともreadyと判定され、`requirements.mark-complete`実行時点ですでにComplete（`already_complete`）だった。FR-012は本プランの`requirements`に含めておらず、`.planning/STATE.md` §Blockersの2度の再発記録どおりPendingのまま維持される
- `.planning/config.json`の`workflow.build_command`修正により、以降のフェーズ（Phase 3以降）で`fcitx5-sekka/src/`を変更した場合も`.sekka-prefix`が正しく再インストールされ、E2Eが古いバイナリを検証してしまう事故を構造的に防げる状態になった
- ブロッカーなし。Phase 3（辞書・あいまい検索検証）へ進む準備が整っている

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: .planning/config.json（`cmake --install fcitx5-sekka/build`を含むbuild_commandに更新済み）
- FOUND: .planning/phases/02-core-conversion-flow/deferred-items.md（status: resolved）
- FOUND commit: c074d8d（Task 1: build_commandインストール漏れ修正）
- FOUND commit: 590c4f0（本SUMMARYの確定コミット、事後検証時点）
- Re-ran acceptance criteria（Task 1）: `.planning/debug/`直下にg-02-*.mdが0件（PASS）、`e2e/`にxfailマーカーが0件（PASS）、`cargo test --lib`/`cargo clippy -- -D warnings`/`cargo fmt --check`すべて緑（PASS）
- Re-ran acceptance criteria（Task 2）: フルパイプライン再ビルドが終了コード0（PASS）、`cargo test`が218+9 passed（PASS）、`ctest`が18/18 passed（PASS）、`pytest e2e/ -v`が66 passed・xfailed/xpassed 0件（PASS）、`pytest e2e/ --collect-only`が66件（≥50、PASS）
- Re-ran plan-level `<verification>` 6項目: すべてPASS（未解決診断0件／フルパイプライン再ビルド成功／cargo test・ctest緑／pytest e2e緑でxfailed/xpassed 0件／収集66件≥50／SC1〜SC5対応表とSC2実測値・実行時間がSUMMARYに記録済み）
- テスト実行後にfcitx5/dbus-daemonプロセスが残存していないことを`ps aux`で確認（ユーザーの実デスクトップfcitx5のみ残存、無関係）
- `git status --short` でproduction/testディレクトリ（libsekka/, fcitx5-sekka/, e2e/）に差分が残っていないことを確認
