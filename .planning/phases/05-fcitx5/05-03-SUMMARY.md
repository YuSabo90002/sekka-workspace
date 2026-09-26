---
phase: 05-fcitx5
plan: 03
subsystem: fcitx5-integration
tags: [fcitx5, candidatelist, dbus, click-select, ctest, gtest]

# Dependency graph
requires:
  - phase: 05-01
    provides: "Key::checkKeyList/Key::normalize()によるトリガーキー判定パターン、および候補ラベル・select()実装対象のsekkacandidatelist.h/.cpp/sekka.cppがこのプランで初めて手を入れる状態のまま残っていたこと"
provides:
  - "SekkaCandidateList::SelectCallback（std::function<void()>）と、絶対インデックスを持つSekkaCandidateWordによるクリック確定経路（selectAt()）"
  - "候補ラベルの空文字列化（D-115）。番号選択が実装されていないことをUIが示唆しない"
  - "SekkaState::updatePreedit()からcheckAndCommit()/updatePreedit()を呼ぶコールバックを候補リストへ渡す配線（D-116/SC-005。クリック確定の出力経路とキー入力の出力経路が一致する）"
  - "fcitx5-sekka/test/candidate_list_test.cpp（SekkaCandidateListTestスイート5本）とe2e/test_candidate_ui.py（4本）。sekka.hを一切includeせずsekkacandidatelist.cppだけをctestにリンクする独立性を保ったパターン"
affects: [05-06]

# Actuals (#2632)
actuals:
  tokens: 5770
  tasks: 2
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "候補選択のクリック確定を、候補リストからSekkaStateへの直接依存ではなくstd::function<void()>コールバックとして注入する設計。候補リストのヘッダはsekka.h（SekkaState/SekkaEngine定義）をincludeしないままでいられ、ctestがsekka.cpp（Instance/InputContextManagerを要する）をリンクせずに単体テストできる独立性を保つ"
    - "候補の絶対インデックス（pageStart_ + i）をSekkaCandidateWordに持たせ、ページ内位置と絶対インデックスの混同（クリック時に別の候補がコミットされる）を構造的に防ぐ"
    - "C++でのTDD RED/GREENは、新API（コールバック引数・絶対インデックス）をヘッダに先に確定させてテストを書き、実装側は新シグネチャに合わせてコンパイルは通しつつ挙動は変えない中間状態を経由することで、コンパイルエラーではなく実際のアサーション失敗としてRED（3/5テスト失敗）を得られる"

key-files:
  created:
    - fcitx5-sekka/test/candidate_list_test.cpp
    - e2e/test_candidate_ui.py
  modified:
    - fcitx5-sekka/src/sekkacandidatelist.h
    - fcitx5-sekka/src/sekkacandidatelist.cpp
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/test/CMakeLists.txt

key-decisions:
  - "D-115の非数字ラベルのうち空文字列を採用した（記号ラベルは『列挙されている＝選べる』という示唆を残すため不採用、プラン本文の指示どおり）"
  - "select()実行中の候補リスト差し替え対策として、libsekka呼び出しを先に済ませコールバックを最後に1回だけ呼ぶ実装にした。InputPanel::candidateList()がstd::shared_ptrを返す（5.1.16 inputpanel.h:67）という前提へのbackstop依存は解消しておらず、実Waylandでのクリック確定は05-06の目視UATで初めて実際に踏まれる"
  - "C++のRED/GREEN分離は、ヘッダの新シグネチャ確定→挙動未変更のまま新シグネチャに合わせた実装（RED、5本中3本失敗）→実際の挙動実装（GREEN、5本とも成功）の順で行った。tdd.mdのRED-evidenceチェッカーがNode/TAP形式専用のため、gtestのRUN/OK/FAILEDログをTAP互換の`# tests`/`# pass`/`# fail`+`ok`/`not ok`形式へ変換してcheck tdd-red-evidenceで検証した（Phase 01.1のcargo test変換と同じ手法をctestへ適用）"

patterns-established:
  - "候補リストからのコールバック注入パターン: fcitx5のCandidateWord::select()はconstメンバであり、かつ自分自身が呼び出し中に差し替わりうるため、確定処理を持つ上位クラス（SekkaState）への直接依存を避け、コンストラクタ注入のstd::function経由で呼ぶ"

requirements-completed: [FR-006]

coverage:
  - id: D1
    description: "候補ラベルが空文字列になり、クリック確定（selectAt）が絶対インデックスで正しい候補を選び、libsekkaの状態が選び直しを抜けてコールバックが1回だけ呼ばれることをctestで固定（D-115/D-116）"
    requirement: "FR-006"
    verification:
      - kind: integration
        ref: "fcitx5-sekka/test/candidate_list_test.cpp#SekkaCandidateListTest.LabelsAreEmpty"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/candidate_list_test.cpp#SekkaCandidateListTest.LabelCountMatchesCandidateCount"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/candidate_list_test.cpp#SekkaCandidateListTest.SelectCommitsTheClickedCandidateNotTheFirst"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/candidate_list_test.cpp#SekkaCandidateListTest.SelectWithoutCallbackDoesNotCrash"
        status: pass
      - kind: integration
        ref: "fcitx5-sekka/test/candidate_list_test.cpp#SekkaCandidateListTest.PagingApiUnchanged"
        status: pass
    human_judgment: false
  - id: D2
    description: "プリエディット・候補列・確定がUpdateFormattedPreedit/UpdateClientSideUI/CommitString/ForwardKeyのfcitx5標準シグナルだけで届くことをE2Eで観測（FR-006/D-117自動側）"
    requirement: "FR-006"
    verification:
      - kind: e2e
        ref: "e2e/test_candidate_ui.py#test_プリエディットと候補列が標準シグナルだけで届く"
        status: pass
    human_judgment: false
  - id: D3
    description: "UpdateClientSideUIのbody[4]を直接読み、候補ラベルがすべて空文字列であることを外部観測で固定（D-115）"
    requirement: "FR-006"
    verification:
      - kind: e2e
        ref: "e2e/test_candidate_ui.py#test_候補のラベルがすべて空文字列である"
        status: pass
    human_judgment: false
  - id: D4
    description: "layoutHint（body[6]）がVertical(1)固定であることを記録として固定（将来の変更判断で気づけるようにする）"
    verification:
      - kind: e2e
        ref: "e2e/test_candidate_ui.py#test_候補ウィンドウのレイアウトヒントがVerticalである"
        status: pass
    human_judgment: false
  - id: D5
    description: "選び直し中の数字キーが番号選択ではなく表示中の候補を確定して数字を新しいローマ字入力にすることをE2Eで固定（D-115/D-12/D-13）"
    requirement: "FR-006"
    verification:
      - kind: e2e
        ref: "e2e/test_candidate_ui.py#test_選び直し中の数字キーは番号選択ではなく確定して数字を入力する"
        status: pass
    human_judgment: false
  - id: D6
    description: "既存のページング挙動・既存テスト3層（cargo test/ctest/pytest）が無改変で緑（回帰なし）"
    verification:
      - kind: unit
        ref: "cargo test (libsekka、19件)"
        status: pass
      - kind: integration
        ref: "ctest --test-dir fcitx5-sekka/build（31件、新規5件含む）"
        status: pass
      - kind: integration
        ref: 'pytest -m "not fulldict" (e2e/、95件)'
        status: pass
      - kind: integration
        ref: "pytest (e2e/ 全体、fulldict含む107件+既存xfail1件)"
        status: pass
    human_judgment: false
  - id: D7
    description: "候補のマウスクリック確定・テーマ追従・候補ウィンドウの見た目はheadless E2Eでは検証できない。select()実行中の候補リスト差し替え安全性がInputPanel::candidateList()のshared_ptr返却という前提に依存している"
    human_judgment: true
    rationale: "分裂配置(headless)ではclassicuiを積んでいないため実際のクリック操作・見た目・テーマ追従を自動検証できない（D-117）。またselect()実行中に候補リスト自身が差し替わっても安全というT-05-03-02の保証は、fcitx5のInputPanel::candidateList()がstd::shared_ptrを返すという前提（5.1.16 inputpanel.h:67で確認済みだがコード上のbackstopに留まる）に依存しており、実Waylandでの実クリックによる検証は05-06の目視UATで初めて行われる"

duration: single-session
completed: 2026-09-26
status: complete
---

# Phase 05 Plan 3: 候補ラベルの空文字列化とクリック確定の実装 Summary

**候補ラベルの番号表示（1.〜0.）を廃止して空文字列にし（D-115）、`SekkaCandidateWord::select()`の空実装を絶対インデックス経由のクリック確定（`selectAt()`）へ差し替え（D-116）、プリエディット・候補列・確定がfcitx5標準の`InputContext1`シグナルだけで届いていることをE2Eで観測した（FR-006/D-117自動側）**

## Performance

- **Duration:** single-session
- **Completed:** 2026-09-26
- **Tasks:** 2/2
- **Files modified:** 4（+新規2）

## Accomplishments

- `fcitx5-sekka/src/sekkacandidatelist.h`/`.cpp`: 候補ラベル生成を`Text(std::to_string(labelNum) + ". ")`から`Text("")`へ変更し、番号選択が実装されていないことをUIが示唆しないようにした（D-115）
- `SekkaCandidateWord`に絶対インデックス（`pageStart_ + i`）を持たせ、`select()`が`owner_->selectAt(absoluteIndex_)`を呼ぶ形にした。`selectAt()`は`sekka_context_select_candidate`（絶対インデックス）→`sekka_context_confirm_candidate`の順に呼び、最後に1回だけ`SelectCallback`（`std::function<void()>`）を呼ぶ（D-116/T-05-03-01/T-05-03-02/T-05-03-03）
- `fcitx5-sekka/src/sekka.cpp`の`SekkaState::updatePreedit()`が、`checkAndCommit()`→`updatePreedit()`を呼ぶラムダを`SekkaCandidateList`のコンストラクタへ渡し、クリック確定の出力経路をキー入力の出力経路（`keyEvent`の`consumed`後の2手順）と一致させた
- `fcitx5-sekka/test/candidate_list_test.cpp`（新規、`SekkaCandidateListTest`5本）: ラベル空文字列化・ラベル/候補数の同期・クリック確定が2番目の候補を正しくコミットすること・コールバック無しでもクラッシュしないこと・既存ページングAPIの無改変を固定。`sekka.h`を一切includeせずctestが`sekka.cpp`をリンクしない独立性を保った
- `e2e/test_candidate_ui.py`（新規、4テスト）: 標準シグナルのmember集合の部分集合性、候補ラベルの外部観測（`body[4]`直接読み）、`layoutHint`の実測記録、選び直し中の数字キーの本家挙動（確定して数字を入力）を固定
- 既存テスト3層（`cargo test` 19件・`ctest` 31件（新規5件含む）・`pytest` 95件（fulldict除く）/107件+xfail1件（全体））が無改変で緑

## Task Commits

Each task was committed atomically (Task 1はTDDのRED→GREENで2コミットに分割):

1. **Task 1（候補ラベルを空へ変え、クリック確定を実装してctestで固定、D-115/D-116）:**
   - `87f2c3e` test(05-03): add failing tests for candidate label emptying and click-select (D-115/D-116)
   - `1dce027` feat(05-03): empty candidate labels and wire click-select to libsekka (D-115/D-116)
2. **Task 2（プリエディットと候補列が標準シグナルだけで届くことをE2Eで観測、D-117/FR-006）:**
   - `0bbb1a8` test(05-03): observe standard fcitx5 signals for candidate UI via DBus (D-117/FR-006)

**Plan metadata:** (このコミット)

_Note: Task 1のRED（`87f2c3e`）は、ヘッダ（`sekkacandidatelist.h`）に新シグネチャ（`SelectCallback`・絶対インデックス付きコンストラクタ・`selectAt()`宣言）を確定させ、実装（`.cpp`）は新シグネチャに合わせてコンパイルは通しつつ挙動は変えない中間状態（番号ラベルのまま、`selectAt()`は空実装）を経由することで、テストが実際に実行され意図した理由でアサーション失敗する形のREDを得た（5本中3本失敗: `LabelsAreEmpty`/`SelectCommitsTheClickedCandidateNotTheFirst`/`SelectWithoutCallbackDoesNotCrash`。挙動が変わらない`LabelCountMatchesCandidateCount`/`PagingApiUnchanged`は先行してGREEN）。tdd.mdのRED-evidenceチェッカーがNode/TAP形式専用のため、gtestの`[ RUN ]`/`[ OK ]`/`[ FAILED ]`ログを`# tests`/`# pass`/`# fail`+`ok`/`not ok`のTAP互換形式へ変換した記録で`gsd_run check tdd-red-evidence`を実行し、`RED_EVIDENCE_OK`（target_test: `SekkaCandidateListTest.LabelsAreEmpty`）を確認してからGREENへ進んだ。この手法はPhase 01.1がcargo testの出力をTAP互換形式へ変換した前例（STATE.md）をctestへ適用したもの。_

## Files Created/Modified

- `fcitx5-sekka/src/sekkacandidatelist.h` - `SelectCallback`型・`selectAt()`宣言・`onSelect_`メンバ・絶対インデックス付き`SekkaCandidateWord`コンストラクタを追加。`sekka.h`は引き続きincludeしない
- `fcitx5-sekka/src/sekkacandidatelist.cpp` - ラベル生成を空文字列化、`selectAt()`実装（libsekka呼び出し+コールバック）、候補生成の絶対インデックス配線
- `fcitx5-sekka/src/sekka.cpp` - `SekkaState::updatePreedit()`の`make_unique<SekkaCandidateList>`にクリック確定後のコールバック（`checkAndCommit`/`updatePreedit`）を追加
- `fcitx5-sekka/test/CMakeLists.txt` - `candidate_list_test.cpp`と`sekkacandidatelist.cpp`を`sekka_test`ターゲットへ追加（`sekka.cpp`は追加せず）
- `fcitx5-sekka/test/candidate_list_test.cpp` - 新規、`SekkaCandidateListTest`5本
- `e2e/test_candidate_ui.py` - 新規、4テスト（FR-006自動側）

## Decisions Made

- D-115の非数字ラベルのうち空文字列を採用（記号ラベルは「列挙されている＝選べる」示唆が残るため不採用、プランの指示どおり）
- select()実行中の候補リスト差し替え対策として、libsekka呼び出しを先に済ませコールバックを最後に1回だけ呼ぶ実装にした。`InputPanel::candidateList()`が`std::shared_ptr`を返す（5.1.16 `inputpanel.h:67`）という前提へのbackstop依存は解消しておらず、実Waylandでのクリック確定は05-06の目視UATで初めて実際に踏まれる
- C++でのTDD RED/GREEN分離は、ヘッダの新シグネチャ確定→挙動未変更の中間実装（RED）→実際の挙動実装（GREEN）の順で行い、gtestログをTAP互換形式へ変換して`gsd_run check tdd-red-evidence`で検証した（詳細はTask Commitsの注記参照）
- `e2e/test_candidate_ui.py`のテスト4（数字キー）は、既存`e2e/test_key_operations.py`の「その他のキー」テストが文字キー`d`のみを使い数字キーをカバーしていなかったことを確認したうえで、重複を避けつつD-115との関係だけを1本で追加した

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 候補ラベルの空文字列化（D-115）とクリック確定（D-116）が実装・ctestで固定され、プリエディット・候補列・確定がfcitx5標準シグナルだけで届いていることがE2Eで観測された（FR-006の自動で固められる範囲）
- FR-006は本プランの他に05-06も宣言しているため、shared-idゲート（`requirements.ready-ids`）により本プランでは`requirements.mark-complete`が実行されない見込み（両方の宣言元プランが完了するまでPendingのまま）
- テーマ追従・見た目・候補のマウスクリック確定の実際の操作感（`InputPanel::candidateList()`のshared_ptr前提への実地検証を含む）は05-06の目視UATに明示的に残されている（省略していない、D-117）
- `select()`実行中の候補リスト差し替え安全性は、fcitx5 5.1.16の`InputPanel::candidateList()`が`std::shared_ptr<CandidateList>`を返すという事実（コード上のbackstopとして`must_haves`に明示）に依存している。将来のfcitx5バージョンでこの型が変わった場合は再検証が必要
- `e2e/test_key_operations.py`には数字キー専用のテストは無かった（「その他のキー」テストは文字キー`d`のみ）ため、`e2e/test_candidate_ui.py`のテスト4は既存テストとの重複ではなく新規のD-115観測点である

## Self-Check: PASSED

- FOUND: fcitx5-sekka/test/candidate_list_test.cpp
- FOUND: e2e/test_candidate_ui.py
- FOUND: fcitx5-sekka/src/sekkacandidatelist.h (SelectCallback/selectAt/onSelect_/functional include, sekka.h not included)
- FOUND: fcitx5-sekka/src/sekkacandidatelist.cpp (Text("") labels, selectAt implemented, pageStart_ + i)
- FOUND: fcitx5-sekka/src/sekka.cpp (make_unique<SekkaCandidateList> callback wired)
- FOUND: fcitx5-sekka/test/CMakeLists.txt (candidate_list_test.cpp + sekkacandidatelist.cpp added, sekka.cpp absent)
- FOUND commits: 87f2c3e, 1dce027, 0bbb1a8 (all present in git log)
- cargo test: 19 passed, 0 failed
- ctest: 31/31 passed (including 5 new SekkaCandidateListTest)
- pytest -m "not fulldict": 95 passed
- pytest (full, incl. fulldict): 107 passed, 1 xfailed (pre-existing, unrelated to this plan)

---
*Phase: 05-fcitx5*
*Completed: 2026-09-26*
