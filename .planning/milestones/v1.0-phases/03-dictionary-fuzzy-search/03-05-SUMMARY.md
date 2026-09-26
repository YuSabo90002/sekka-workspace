---
phase: 03-dictionary-fuzzy-search
plan: 05
subsystem: testing
tags: [jaro-winkler, symspell, fuzzy-search, xfail, checkpoint-decision, dictionary]

# Dependency graph
requires:
  - phase: 03-02
    provides: "Konnitihaのxfail(strict=True)ベクタ（D-82の赤いベクタ）"
provides:
  - "D-82の決定記録: 人間が④（SymSpell第2層をD-58のDeferredから引き上げる）を選択し、実装を独立したPhase 3.1へ切り出した"
  - "本家調査に基づくKanziの到達経路（JWではなくかな変換後の完全一致）の事実誤り訂正（03-CONTEXT.md D-82直後）"
  - "Phase 3.1への引き渡しtodo（symspell-second-layer-for-kunreisiki-fuzzy-match.md、4案比較・本家調査の事実・回帰リスクを記録）"
affects: [03-06, "3.1"]

# Actuals (#2632)
actuals:
  tokens: 7066
  tasks: 3
  commits: 2

# Commit ledger (#3968) — measured via git rev-list --count against the base recorded below.
commits: 2
plan_head_before: f6bccbbb6408298d0c8ec6805de1631fb81709a6

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "checkpoint:decisionの結果が『採用案の実装』ではなく『決定の確定と次フェーズへの引き渡し』になりうる場合、SUMMARYのDeviationsで明示し、todo経由でハンドオフする（黙って別のことをやったように見せない）"
    - "xfail(strict=True)を維持したまま、reasonとdocstringだけを更新して原因の理解を最新化する（skipへの格下げはしない――skipは『測っていない』の意味になる）"

key-files:
  created:
    - .planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md
  modified:
    - libsekka/src/fuzzy.rs
    - libsekka/src/dictionary/dict_format.rs
    - libsekka/bin/sekka-dict-tool.rs
    - e2e/test_fuzzy_search.py
    - .planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md

key-decisions:
  - "Task 2: 人間は④（SymSpell第2層をD-58のDeferredから引き上げる）を選択した。本家はJW層に加えてSymSpell層を並行して呼んでおり、Konnitihaは本家ではSymSpellが拾っているため、③（本家準拠として受け入れる）はTask 1の調査結果と矛盾し不採用となった"
  - "実装は03-05プラン内で続けず、独立したPhase 3.1へ切り出す（人間の追加決定）。D-58を覆す設計変更にはdiscuss-phaseからのサイクルが相応しく、索引構造・生成コスト・候補の並びを別フェーズで検証できるため"
  - "Konnitihaのxfail(strict=True)はPhase 3.1でSymSpellが実装されるまで維持する。skipにはしない"
  - "D-82の『Kanziが通るのは長さの変わらない1文字差だから』という記述は誤りだった。実測ではJW(kanzi,kanji)=0.9067で閾値未満であり、実際の到達経路はromaji.rsのzi/jiが同じかな『かんじ』を出すことによる完全一致（JW=1.0相当）である。03-CONTEXT.mdのD-82直後に訂正を追記した"

patterns-established:
  - "決定チェックポイントの結果が実装ではなくスコープの切り出しになった場合、プランのacceptance_criteriaのうち満たせなくなった項目を1つずつ名指しし、期待値を書き換えずに逸脱として記録する"

requirements-completed: []  # FR-011はshared-idゲート（requirements.ready-ids、0/1 ready）のため書き戻さず。03-06の完了を待つ

coverage:
  - id: D1
    description: "本家sekka-jarowinkler.el/sekka-henkan.el/sekka-symspell.el/sekka-roman-lib.elを読み、訓令式konnitihaがJW閾値0.94未満で落ちること（長さ差足切りではない）と、対照のkanzi/kanjiも実はJW閾値未満であることをcargo testベクタとして実測固定した（Task 1、commit 0915e8d）"
    requirement: "FR-011"
    verification:
      - kind: unit
        ref: "libsekka/src/fuzzy.rs（cargo test --lib fuzzy）"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-82の修正方針（①②③④）を人間の明示的な判断として記録した。人間は④（SymSpell第2層の引き上げ）を選び、実装は独立したPhase 3.1へ切り出す追加決定を行った"
    verification: []
    human_judgment: true
    rationale: "checkpoint:decisionへの人間の応答そのものが証跡であり、自動テストで検証できる性質の判断ではない"
  - id: D3
    description: "e2e/test_fuzzy_search.pyのKonnitihaはxfail(strict=True)のまま維持し、reason/docstringを本家SymSpell層の存在・D-58のDeferred・Phase 3.1への切り出しを説明する内容へ更新した（skipにはしていない）"
    requirement: "FR-011"
    verification:
      - kind: e2e
        ref: "e2e/test_fuzzy_search.py（pytest test_fuzzy_search.py -ra -q）— 5 passed, 1 xfailed"
        status: pass
    human_judgment: false
  - id: D4
    description: "03-CONTEXT.mdのD-82直後に訂正を追記した（Kanziの到達経路がJWではなく完全一致であること、実測値0.9066666666666667）"
    verification:
      - kind: other
        ref: "grep -n '訂正（03-05 Task 1 実測）' .planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md"
        status: pass
    human_judgment: false
  - id: D5
    description: "Phase 3.1への引き渡しtodoを新設した（4案比較・本家調査の事実・触ることになるファイル・回帰リスクを含む）"
    verification:
      - kind: other
        ref: ".planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md（存在確認）"
        status: pass
    human_judgment: false
  - id: D6
    description: "libsekka/のあいまい検索ロジックに機能変更を入れず、3層フルゲート（cargo test/ctest/pytest e2e）が同一の再ビルド成果物に対して無傷であることを確認した"
    verification:
      - kind: unit
        ref: "cargo test --lib — 268 passed; cargo clippy -- -D warnings — clean; cargo fmt --check — clean"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build — 100% tests passed (21/21)"
        status: pass
      - kind: e2e
        ref: "pytest -m 'not fulldict' -ra -q — 69 passed, 12 deselected"
        status: pass
      - kind: e2e
        ref: "pytest -ra -q（e2e全体）— 80 passed, 1 xfailed"
        status: pass
    human_judgment: false

duration: 継続実行（Task 2以降）single-session
completed: 2026-09-23
status: complete
---

# Phase 3 Plan 5: D-82（訓令式ローマ字の不到達）決定記録とPhase 3.1切り出しSummary

**D-82（`Konnitiha`が`今日は`に届かない）の原因を本家調査で実測固定し、人間は④（SymSpell第2層をD-58のDeferredから引き上げる）を選んだうえで実装を独立したPhase 3.1へ切り出す追加決定を行った——本プランはlibsekka/のあいまい検索ロジックに機能変更を入れず、xfail(strict=True)を維持したまま決定の記録とPhase 3.1への引き渡しを完了した**

## Performance

- **Duration:** 継続実行（Task 2の人間回答受領後、Task 3を実施）
- **Tasks:** 3（Task 1は前段の実行で完了済み。本継続実行はTask 2の決定確定とTask 3を実施）
- **Files modified:** 3（03-CONTEXT.md、e2e/test_fuzzy_search.py、todo新規1件）本継続実行分

## Accomplishments
- Task 1（前段完了、commit `0915e8d`）: 本家4ファイルを読み、`jaro_winkler_similarity("konnitiha","konnichiha")` = 0.9333333333333333（閾値0.94未満）を実測固定し、本家がJW層に加えてSymSpell層を並行して呼んでいる構造を発見した
- Task 2: 人間はTask 1の調査結果（本家はSymSpellで拾っている＝③は本家準拠にならない）を踏まえ、④（SymSpell第2層の引き上げ）を選択した。さらに実装を03-05プラン内で続けず独立したPhase 3.1へ切り出す追加決定を行った
- Task 3（本継続実行）: `e2e/test_fuzzy_search.py`の`Konnitiha`テストは`xfail(strict=True)`のまま維持し、reason/docstringを本家SymSpell層・D-58・Phase 3.1切り出しの説明へ更新した
- `.planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md`を新設し、4案比較・本家調査の事実・Phase 3.1が触ることになるファイル・回帰リスク（ゴールデンテスト・ミニ辞書E2E・辞書サイズ）をdiscuss-phaseが調べ直さずに済む密度で記録した
- `03-CONTEXT.md`のD-82直後に訂正を追記した: `Kanzi`が届く経路はJWではなく、`romaji.rs`の`zi`/`ji`ルールが同じかな「かんじ」を出すことによる完全一致（JW=1.0相当）である。実測`jaro_winkler_similarity("kanzi","kanji")` = 0.9066666666666667も閾値未満であることを記録した
- `.planning/config.json`の`workflow.build_command`を通してから、`cargo test --lib`・`cargo clippy -- -D warnings`・`cargo fmt --check`・`ctest`・`pytest`（ミニ辞書・フル辞書双方）を同一の再ビルド成果物に対して実行し、すべて無傷であることを確認した

## Task Commits

Each task was committed atomically:

1. **Task 1: 本家 `sekka-jarowinkler.el` を読み、訓令式の扱いと現状のJWスコアを実測で固定する** - `0915e8d` (feat) ※前段の実行で完了済み
2. **Task 2: 訓令式の不到達をどう直すか（D-82の①②③④）を決める** - checkpoint:decision（コード変更なし。人間の回答は本ドキュメント冒頭の決定として記録）
3. **Task 3: 決定④の記録とPhase 3.1への切り出し（採用案の実装ではなく決定の確定）** - `92fe581` (docs)

**Plan metadata:** 本コミット（このSUMMARY自体の commit）

_Note: Task 2はcheckpoint:decisionであり、決定そのものはコード変更を伴わない。_

## Files Created/Modified
- `.planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md` - Phase 3.1への引き渡しtodo（新規）
- `e2e/test_fuzzy_search.py` - `Konnitiha`のxfail reason/docstringを本家SymSpell層・Phase 3.1切り出しの説明へ更新（`xfail(strict=True)`は維持、削除していない）
- `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md` - D-82直後に訂正を追記（`Kanzi`の到達経路の事実誤り訂正）
- `libsekka/src/fuzzy.rs` - Task 1（前段）で4本のテスト関数を追加（本継続実行での変更なし）
- `libsekka/src/dictionary/dict_format.rs` / `libsekka/bin/sekka-dict-tool.rs` - Task 1（前段）でpre-existingなrustfmtドリフトを整形（空白のみ、本継続実行での変更なし）

## Decisions Made
- Task 2: 人間は④（SymSpell第2層の引き上げ）を選択し、実装をPhase 3.1へ切り出すことを決めた（詳細はfrontmatter `key-decisions` 参照）

## Deviations from Plan

### Task 2 の結果が「採用案の実装」ではなく「決定の確定とPhase 3.1への引き渡し」になった

**プランのTask 3は本来、Task 2で採用された案（①②③④のいずれか）をこのプラン内で実装することを
想定していた。** しかし人間は④（SymSpell第2層の引き上げ）を選んだうえで、プラン自身が④に
対して定めていた分岐（Task 3 `action` 第1項「④を採った場合は実装に入る前に必ず新しいプランへ
切り出すことを提案し、人間の確認を取る」）に従い、実装を独立したPhase 3.1へ切り出すことを
明示的に決めた。**これはClaude単独の判断による縮小ではなく、プラン自身が想定していた分岐と、
それに対する人間の明示的な回答の結果である。**

したがってTask 3として実施したのは、①②③④いずれの実装でもなく、(a) `Konnitiha`のxfailを
維持しつつreasonを最新化する、(b) Phase 3.1への引き渡しtodoを書く、(c) D-82の事実誤りを
記録する、(d) 回帰が無いことを確かめる、の4点である。`libsekka/`のあいまい検索ロジックに
機能変更は一切入れていない。

### 満たせなかった acceptance_criteria（プランの想定どおり、期待値は書き換えていない）

Task 3の`<acceptance_criteria>`のうち、修正がこのプラン内に着地する前提で書かれていた
以下の項目は、④を採り実装をPhase 3.1へ送った以上、この継続実行では満たせない。**期待値を
書き換えて通ったように見せることはしていない。**

1. **「振る舞い: pytestの要約に`xfailed`/`xpassed`が1件も現れない（`Konnitiha`のマーカーが
   外れている）」** — 満たせない。理由: ④の実装（SymSpell第2層）がPhase 3.1へ切り出された
   ため、`Konnitiha`はまだJW単独では届かない。実測: `pytest test_fuzzy_search.py -ra -q` は
   `5 passed, 1 xfailed`
2. **「振る舞い: `e2e/test_fuzzy_search.py`の6本すべてがpassする（xfailedもxpassedも0件）」**
   — 満たせない。理由は同上。`Konnitiha`は意図的に`xfail(strict=True)`のまま残している
3. **frontmatter must_haves.truths「SC6/FR-011: 採用案の実装後、…6類型すべてが緑である」**
   — 満たせない。理由は同上。SC6は「原因特定と方針決定までを完了」として閉じる（人間の
   決定どおり）
4. **frontmatter must_haves.truths「修正による辞書サイズ・生成時間の変化（①を採った場合に
   特に効く）が実測され…差分が記録されている」** — 対象外。①ではなく④が採られ、かつ
   ④の実装自体がPhase 3.1へ送られたため、本プランでは辞書サイズ・生成時間の変化は発生していない

満たせている項目: `②を採った場合、D-57の分離を崩す理由が…`は②を採っていないため
非該当（N/Aとして扱う）。他のacceptance_criteria（本家調査の記録、4本のテスト関数、
既存テストの無傷、ミニ辞書E2E・本家由来ベクタ・ゴールデンテスト・ctestの無傷）はすべて
満たされている。

---

**Total deviations:** 1件（Task 2の結果に伴うTask 3のスコープ変更。プラン自身が④に対して
定めた分岐と人間の明示的な回答による）
**Impact on plan:** SC6は「原因特定と方針決定までを完了」として閉じ、`Konnitiha`の実際の
緑化はPhase 3.1へ引き継がれた。`libsekka/`への機能変更はゼロで、回帰は一切ない。

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- D-82（訓令式ローマ字の不到達）は人間の判断に基づいて決着している: 原因（本家のSymSpell層、
  D-58のDeferred）は特定済み、方針（④）は決定済み、実装はPhase 3.1へ正式に引き渡された
- `.planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md`がPhase 3.1の
  discuss-phaseの出発点になる（4案比較・本家調査の事実・触ることになるファイル・回帰リスクを
  記録済み）
- ミニ辞書E2E（69件）・本家由来`cargo test`ベクタ・ゴールデンテスト・ctestはすべて期待値
  無変更で緑。`libsekka/`への機能変更はゼロ
- `Konnitiha`のxfail(strict=True)はPhase 3.1でSymSpellが実装されるまで赤いまま残る（意図的）
- FR-011はshared-idゲート（requirements.ready-ids、0/1 ready）により本プランでは
  `requirements.mark-complete`を実行していない。03-06の完了を待つ
- `.planning/WINDOWS.md`にdeviationエントリ（id 2）を記録した。Phase 3.1でSymSpellが実装され
  `Konnitiha`が緑化したら`gsd-tools windows fixed 2`で解消すること

---
*Phase: 03-dictionary-fuzzy-search*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: .planning/phases/03-dictionary-fuzzy-search/03-05-SUMMARY.md
- FOUND: .planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md
- FOUND commit: 0915e8d (Task 1)
- FOUND commit: 92fe581 (Task 3)
- FOUND commit: 21b65a0 (SUMMARY metadata)
- pytest e2e/test_fuzzy_search.py: 5 passed, 1 xfailed (re-verified)
- pytest e2e全体: 80 passed, 1 xfailed (re-verified)
- cargo test --lib: 268 passed; clippy clean; fmt clean (re-verified)
- ctest: 100% tests passed, 21/21 (re-verified)
