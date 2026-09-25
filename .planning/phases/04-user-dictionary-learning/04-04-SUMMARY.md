---
phase: 04-user-dictionary-learning
plan: 04
subsystem: input-method
tags: [cpp, fcitx5, rust-ffi, sled, gtest, ctest, pytest, e2e]

# Dependency graph
requires:
  - phase: 04-user-dictionary-learning (plan 01)
    provides: D-98の保存タイミング決定（選択②`save()`フックのみ）とD-98ベースライン実測
  - phase: 04-user-dictionary-learning (plan 02)
    provides: "libsekka側の保存経路（Dictionary::save()/UserDict::save()/SekkaContext::save_dictionaries()/sekka_context_save_dictionaries()/sekka_dictionary_save()）"
  - phase: 04-user-dictionary-learning (plan 03)
    provides: sekka-dict-tool dumpサブコマンドとsekka_dict_toolフィクスチャ（本プランでは未使用だが同一フェーズの前提）
provides:
  - "SekkaEngine::save()（AddonInstance::save()のoverride）。D-98②のとおりsekka_dictionary_save(userDict_)を呼び、非0をFCITX_WARNへ（読み・語・候補列は出さない）"
  - "sekka.hの手書きC ABI前方宣言へint sekka_dictionary_save(SekkaDictionaryFfi*)を追加（capi.rsと1文字もずれない）"
  - "SekkaSaveTest（GoogleTest 5本）— C ABI保存関数2本の0/非0契約をctestで固定"
  - "SC3の合否E2E 2本（SIGTERM再起動 / fcitx5 -r置き換え）"
  - "SIGKILLの記録専用E2E 1本（合否には含めない。D-100）"
affects: [04-05-docs-and-concerns]

# Actuals (#2632)
actuals:
  tokens: 3863
  tasks: 3
  commits: 3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "fcitx5アドオンライフサイクルフック（AddonInstance::save()）のoverrideをreloadConfig()の直後に置く既存パターンをsave()にも適用"
    - "辞書ハンドル単位の実パスをSekkaEngineのprivateメンバ（userDictPath_）へキャッシュし、openDictionaries()で設定・closeDictionaries()でクリアする——masterDict_/userDict_と同じ生存期間管理"

key-files:
  created:
    - fcitx5-sekka/test/save_test.cpp
  modified:
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/test/CMakeLists.txt
    - e2e/test_learning_persistence.py

key-decisions:
  - "04-SAVE-TIMING.mdの選択②（save()フックのみ）をそのまま実装した。①（record_selection直後のflush）と③（reloadDictionaries直前の明示flush）はいずれも実装しない——libsekka/src/dictionary/user_dict.rsは1行も変更していない"
  - "SekkaEngineにuserDictPath_（openDictionaries()が実際に使ったユーザー辞書パス）を新設した。plan Task 1の<action>が「FCITX_WARNに辞書パスを出す」ことを要求しているが、既存コードはそのパスをopenDictionaries()内のローカル変数としてしか持っていなかったため、save()から参照できる形でキャッシュした（files_modifiedに含まれるsekka.h/sekka.cpp内の変更であり境界外ではない）"

patterns-established:
  - "AddonInstance::save()のoverrideはreloadConfig()と同じ場所（直後）に置き、doc commentに『いつ呼ばれるか』（終了時・idle saveタイマー・明示的な保存要求）を明記する"

requirements-completed: [FR-013]

coverage:
  - id: D1
    description: "SekkaEngine::save()がAddonInstance::save()をoverrideし、sekka_dictionary_save(userDict_)を呼んで非0をFCITX_WARNへ出す（D-98②/D-102）。masterDict_は対象外。例外は投げず入力は止めない"
    requirement: FR-013
    verification:
      - kind: integration
        ref: "フルビルド（cargo cinstall → cmake → build → install）"
        status: pass
      - kind: unit
        ref: "libsekka cargo test --lib（313+19 passed）"
        status: pass
    human_judgment: false
  - id: D2
    description: "手書きC ABI前方宣言（sekka.h）にsekka_dictionary_saveを追加し、capi.rsのシグネチャと1文字もずれていないことをフルビルドで証明"
    verification:
      - kind: integration
        ref: "フルビルド成功（コンパイルエラー無し）"
        status: pass
    human_judgment: false
  - id: D3
    description: "C ABIの保存関数2本（sekka_dictionary_save/sekka_context_save_dictionaries）のNULL非0・正常ハンドル0契約をGoogleTest 5本で固定（SekkaSaveTest）"
    requirement: FR-013
    verification:
      - kind: unit
        ref: "ctest -R SekkaSaveTest（5/5 passed）"
        status: pass
      - kind: unit
        ref: "ctest全体（26/26 passed、既存テストへの退行なし）"
        status: pass
    human_judgment: false
  - id: D4
    description: "SC3の合否E2E: SIGTERM終了→再起動後も第1候補が学習済みの幹事のまま"
    requirement: FR-013
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_学習がSIGTERM再起動後も保持される"
        status: pass
    human_judgment: false
  - id: D5
    description: "SC3の合否E2E: fcitx5 -rによる置き換え後も第1候補が学習済みの幹事のまま（ROADMAP SC3そのものの検証）"
    requirement: FR-013
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_学習がfcitx5_rによる置き換え後も保持される"
        status: pass
    human_judgment: false
  - id: D6
    description: "SIGKILL後の学習残存状況を記録する（D-100。合否には含めない）"
    verification:
      - kind: e2e
        ref: "e2e/test_learning_persistence.py::test_SIGKILL後の学習の残存を記録する"
        status: pass
    human_judgment: false

duration: 35min
completed: 2026-09-25
status: complete
---

# Phase 04 Plan 04: SekkaEngine::save()フック配線とSC3合否E2E Summary

**`AddonInstance::save()`のoverrideでD-98②（`save()`フックのみ）を配線し、SC3（`fcitx5 -r`再起動後も学習済みの優先順位が保持される）を自動E2E 2本で合否判定できる状態にした**

## Performance

- **Duration:** 35 min
- **Started:** 2026-09-25T22:13:14Z
- **Completed:** 2026-09-25T22:48:09Z
- **Tasks:** 3
- **Files modified:** 5（新規1・変更4）

## Accomplishments
- `SekkaEngine::save()`（`AddonInstance::save()`のoverride）を実装。`sekka_dictionary_save(userDict_)`を呼び、非0は`FCITX_WARN`へ辞書パスと戻り値だけを出す（読み・語・候補列は出さない。D-35/D-102）
- `sekka.h`の手書きC ABI前方宣言に`sekka_dictionary_save`を追加し、`capi.rs`のシグネチャと揃えた
- C ABIの保存関数2本を`SekkaSaveTest`（GoogleTest 5本）でctest固定
- SC3の合否E2E 2本（SIGTERM再起動 / `fcitx5 -r`置き換え）を追加。いずれも緑
- SIGKILLの記録専用E2E 1本を追加。合否には含めず`[D-100 SIGKILL]`の1行として記録

## Task Commits

Each task was committed atomically:

1. **Task 1: `04-SAVE-TIMING.md`の選択どおりに保存タイミングを実装する（D-98/D-102）** - `b0d8f5c` (feat)
2. **Task 2: C ABIの保存関数2本をctestで固定する（D-102/02.1-REVIEW WR-04）** - `a25ccbd` (test)
3. **Task 3: SC3の合否E2E 2本とSIGKILLの記録専用テストを書く（D-99/D-100）** - `efb698d` (feat)

**Plan metadata:** 本コミット（`docs(04-04)`）

_Note: Task 2はtdd="true"だが、対象のC ABI関数は04-02実装済み・Task 1で配線済みのため最初から全5テストがPASSした（TDD Gate Complianceを参照）。単一コミットとした。_

## Files Created/Modified
- `fcitx5-sekka/src/sekka.h` - `sekka_dictionary_save`の手書き前方宣言、`SekkaEngine::save() override`宣言、`userDictPath_`メンバを追加
- `fcitx5-sekka/src/sekka.cpp` - `SekkaEngine::save()`を実装（`reloadConfig()`直後）。`openDictionaries()`/`closeDictionaries()`で`userDictPath_`を管理
- `fcitx5-sekka/test/save_test.cpp` - 新規。`SekkaSaveTest`スイート5本
- `fcitx5-sekka/test/CMakeLists.txt` - `save_test.cpp`をソース一覧へ追加
- `e2e/test_learning_persistence.py` - SC3の合否E2E 2本、SIGKILLの記録専用E2E 1本、モジュールdocstringへの追記

## Decisions Made
- D-98②のみを実装し、①③は実装しない（`04-SAVE-TIMING.md`の選択を実装の都合で読み替えない、というplanの禁止事項どおり）
- `SekkaEngine`に`userDictPath_`（実際に使ったユーザー辞書パスのキャッシュ）を新設。`openDictionaries()`のローカル変数のままでは`save()`から辞書パスを参照できなかったため

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - 実装詳細の補完] `SekkaEngine`に`userDictPath_`メンバを追加**
- **Found during:** Task 1
- **Issue:** plan Task 1の`<action>`は`FCITX_WARN`に「ユーザー辞書パス」を出すことを要求しているが、既存コードは`userDictPath`を`openDictionaries()`内のローカル変数としてしか持っておらず、`save()`から参照できなかった
- **Fix:** `SekkaEngine`へ`std::string userDictPath_`を新設し、`openDictionaries()`で`userDict_`のロードに成功した時だけ設定、`closeDictionaries()`で`userDict_`を解放する際にクリアする
- **Files modified:** `fcitx5-sekka/src/sekka.h`, `fcitx5-sekka/src/sekka.cpp`（いずれもplanの`files_modified`に含まれる。境界外ファイルではない）
- **Verification:** フルビルド成功、`SekkaSaveTest`含むctest 26/26 green
- **Committed in:** `b0d8f5c`（Task 1のコミット）

---

**Total deviations:** 1 auto-fixed（Rule 2: 実装詳細の補完）
**Impact on plan:** `files_modified`宣言済みの2ファイル内の追加のみ。境界外ファイルへの変更は無い。

## TDD Gate Compliance

Task 2（`fcitx5-sekka/test/save_test.cpp`、`tdd="true"`）は真のRED→GREENサイクルを踏んでいない。理由:

- 対象の`sekka_dictionary_save` / `sekka_context_save_dictionaries`はいずれも04-02で実装済みであり、C++側の手書き前方宣言と`SekkaEngine::save()`は本プランのTask 1（直前のコミット`b0d8f5c`）で既に配線済みだった
- Task 2でテストファイルを書いてCMakeLists.txtに登録し、そのままビルド・実行した時点で`SekkaSaveTest`の5本は最初から全てPASSした（実測: `ctest -R SekkaSaveTest` 5/5 passed、RED無し）
- これは`gsd-core/references/tdd.md`のError Handling節が明記する「Test doesn't fail in RED phase: Feature may already exist - investigate」に該当するケースであり、investigateの結果、対象機能が本当に既に正しく実装済みであることを確認した
- `04-04-PLAN.md`のfrontmatterは`type: execute`（`type: tdd`ではない）であり`.planning/config.json`に`workflow.tdd_mode`の設定も無いため、`check tdd-red-evidence`によるINVALID_RED強制検出は本タスクに適用されない。これは`03.1-01-SUMMARY.md`のTDD Gate Compliance節が扱った状況と同じ扱いである
- Task 2は`test(04-04): ...`の単一コミット（`a25ccbd`）とした。この5本は既存の正しい振る舞いを固定する回帰テストとして機能する

## D-98の実装前後の実測比較

04-01ベースライン（実装ゼロ、記録専用）:
```
[D-98ベースライン] 経路=SIGTERM 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
[D-98ベースライン] 経路=replace 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
```

04-04実装後、SIGKILLの記録専用テスト（本プランTask 3、合否には含めない）:
```
[D-100 SIGKILL] 再起動後の第1候補=幹事 学習残存=あり 候補列=幹事,漢字,感,かんじ,カンジ,Ｋａｎｊｉ
```

観測された値そのもの（`幹事`が残る）はベースラインから変わっていない——`SekkaEngine::save()`の実装が耐久性を新たに生んだわけではなく、04-SAVE-TIMING.mdの分析どおりsledの既定`flush_every_ms`（500ms）と`Db`のDrop時フラッシュが両方のケースで既に効いていた。実装前後で変わったのは**保証の性質**である: 実装前は「fcitx5コアのidle save/終了イベントが`save()`に何も接続していない」ため、保存タイミングはsledの内部タイマーと`~Instance()`の破棄順序だけに依存していた。実装後は`AddonInstance::save()`が`SekkaEngine::save()`経由でユーザー辞書へ明示的に接続され、失敗時は`FCITX_WARN`で可観測になった（D-102）。graceful経路（SIGTERM/`fcitx5 -r`）はこの経路を通ることがTask 3のE2E 2本で緑と確認できており、SC3はもはや「たまたまsledのタイマーが間に合った」結果ではなく、明示的なフックにテストで固定されている。SIGKILLは意図的にこのフックを経由しない（プロセスが即座に消える）ため、記録専用のまま——今回の実測でも`幹事`が残ったが、これはsledの500ms窓にたまたま収まった結果であり、D-100の線引きどおり合否には含めない。

## Issues Encountered
None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `04-05`（ドキュメント更新・CONCERNS整理）が前提とする実装はすべて揃った。`04-SAVE-TIMING.md`の「申し送り」節が指示するとおり、「`save()`を実装したから永続化されるようになった」という書き方をせず、sledの既定フラッシュが担っている部分と`save()`フックが足す部分（明示的なタイミング制御・失敗の可観測化）を区別すること
- `libsekka/src/dictionary/user_dict.rs`は本プランで無変更。①③は実装していない
- FR-013は04-01/04-02/04-03/04-04/04-05で共有する要件であり、04-05のSUMMARYがまだ無いため`.planning/REQUIREMENTS.md`のStatusは引き続き`Pending`のまま（shared-id gate。`requirements.ready-ids`で未readyを確認済み）

---
*Phase: 04-user-dictionary-learning*
*Completed: 2026-09-25*

## Self-Check: PASSED

All key files found on disk (`fcitx5-sekka/src/sekka.h`, `fcitx5-sekka/src/sekka.cpp`,
`fcitx5-sekka/test/save_test.cpp`, `fcitx5-sekka/test/CMakeLists.txt`,
`e2e/test_learning_persistence.py`). All 3 task commit hashes (`b0d8f5c`, `a25ccbd`,
`efb698d`) verified present in `git log`. Acceptance criteria and plan-level
`<verification>` re-run: D-98選択② readable and matching implementation (1
`sekka_dictionary_save` call site in `sekka.cpp`), full build green, `ctest -R
SekkaSaveTest` 5/5 pass, `ctest` overall 26/26 pass, `pytest -k "保持される"` 2
passed, `pytest -s -k "SIGKILL"` 1 passed with exactly one `[D-100 SIGKILL]` line,
3-layer full test suite green (cargo test 332/332, ctest 26/26, pytest 76 passed/13
deselected).
