---
phase: 06-standardpaths
plan: 02
subsystem: dictionary-path-resolution
tags: [fcitx5, standardpaths, gtest, dictionary-loading, notifications, i18n]

requires:
  - phase: 06-standardpaths
    provides: "06-01 の resolveMasterDictionaryCandidates/walkDictionaryCandidates パイプラインとStandardPathsProviderシーム"
provides:
  - "候補の順序（ユーザー→XDG_DATA_DIRS→組み込み）・書き込み可能候補の非読み込み・壊れた/開けない候補の飛ばし・明示指定の非フォールバック・provider例外時の候補0件を、実StandardPathsのテストで固定する回帰テスト10本"
  - "summarizeSearchLocations/dictionaryNoticeDedupKey/buildMasterDictionaryNoticesという、StandardPathsにもi18nにも依存しない純粋関数群（探索場所の要約・通知の束のキー・マスター辞書通知の組み立て）"
  - "SekkaEngine::notifyDictionaryErrors()による1回のopenDictionaries()分の通知の束送信と、探索で見つからない/全候補飛ばし時の「探索場所に見つかりません」通知（D-127）"
affects: [06-03, 06-04, 07-verification-docs]

actuals:
  tokens: 16637
  tasks: 3
  commits: 4
  plan_head_before: e9ee7bd9a2be62ffd2d5888fc72abc523056f0ef

tech-stack:
  added: []
  patterns:
    - "候補ごとの通知組み立てを switch 文からデータ駆動の buildMasterDictionaryNotices() へ移した。呼び出し側は MasterDictionaryNoticeTexts の2インスタンス（通知用=翻訳済み、ログ用=v1.0英語そのまま）を用意するだけで、通知とログが同じ規則（候補ごと→要約）を共有する"
    - "notifyDictionaryError（1件版）を notifyDictionaryErrors（束版）への1要素委譲にし、1件の束のキーをv1.0のキーと完全一致させることで、既存のドメイン別重複抑止（05-REVIEW CR-01）を後方互換のまま束対応に拡張した"

key-files:
  created:
    - .planning/phases/06-standardpaths/red-evidence/06-02-task2-red-1.json
  modified:
    - fcitx5-sekka/src/sekkadictpath.h
    - fcitx5-sekka/src/sekkadictpath.cpp
    - fcitx5-sekka/test/sekkadictpath_test.cpp
    - fcitx5-sekka/src/sekka.h
    - fcitx5-sekka/src/sekka.cpp
    - fcitx5-sekka/po/ja.po

key-decisions:
  - "Task 1の10本はいずれも06-01の実装に対して最初から緑になった（コード修正なし）。CR-01のwritable判定とD-125のskip-and-continueロジックは、複数候補・実libsekkaのCORRUPT/UNREADABLEを含む環境でも06-01の時点で正しく動いていたことが実測された"
  - "通知用テキストとログ用テキストを別々のMasterDictionaryNoticeTextsインスタンスにして、同じbuildMasterDictionaryNotices()を2回（ログは件数無制限、通知はkMaxShownSearchLocations=3で畳む）呼ぶ設計にした。これにより文面の重複を避けつつ、ログと通知で異なる詳細度を持たせられる"
  - "notifyDictionaryErrorsは空の束でdedupSlotをclearしてreturnする（05-REVIEW CR-01の「成功時クリア」の束版）。openDictionaries()側に明示的なclear呼び出しは残していない"

patterns-established:
  - "1回の処理で複数件出うる通知は「束（vector）+ 束全体のキー」でまとめ、1件の束のキーを旧来の単一通知のキーと完全一致させることで後方互換を保つ"

requirements-completed: [PATH-01, PATH-03, PATH-06]

coverage:
  - id: D1
    description: "候補の優先順位（ユーザー→XDG_DATA_DIRS各prefix→組み込み）が実StandardPathsで固定され、先頭が採用される（PATH-01）"
    requirement: "PATH-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SearchOrderIsUserThenDataDirsThenBuiltIn"
        status: pass
    human_judgment: false
  - id: D2
    description: "書き込み可能な候補（CR-01）はローダーに一切渡らず飛ばされ、読み取り専用のユーザー辞書はシステム辞書より優先される（PATH-03）"
    requirement: "PATH-03"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SkipsWritableCandidateAndAdoptsNext"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.PrefersReadOnlyUserDictionaryOverSystem"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.AllCandidatesSkippedAdoptsNothing"
        status: pass
    human_judgment: false
  - id: D3
    description: "実libsekkaが返す壊れている（CORRUPT）/開けない（UNREADABLE）候補は飛ばされ、次候補で変換が続く（D-125）"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SkipsCorruptCandidateAndAdoptsNext"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SkipsUnreadableCandidateAndAdoptsNext"
        status: pass
    human_judgment: false
  - id: D4
    description: "明示指定パスの失敗は探索へフォールバックせず、provider は一切呼ばれない（D-126）。provider の例外は候補0件に落ちる"
    requirement: "PATH-06"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.ExplicitPathFailureDoesNotFallBackToSearch"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.ProviderExceptionYieldsNoCandidates"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.OutcomeFromEveryDictError"
        status: pass
    human_judgment: false
  - id: D5
    description: "探索場所の要約（先頭3件＋件数畳み）と通知の束のキー（1件はv1.0互換、複数件は内容・件数・順序に反応）が、StandardPathsにもi18nにも依存しない純粋関数で実装・固定された（D-127/PATH-06）"
    requirement: "PATH-06"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.SummaryShowsUserLocationFirstAndFoldsTheRest"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.DedupKeyOfOneNoticeMatchesV1Key"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.DedupKeyChangesWithEveryNoticeAndOrder"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.NoticesForEmptySearchNameTheSearchedLocations"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.NoticesForSkippedCandidatesEndWithTheSummary"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaDictPathTest.NoticesForExplicitFailureHaveNoSummary"
        status: pass
    human_judgment: false
  - id: D6
    description: "openDictionaries() のマスター辞書ドメインが notifyDictionaryErrors() で1回だけ束送信し、候補ごとの単発通知（06-01）が完全に置き換わっている。sendNotification 呼び出しはこの関数の1箇所だけ"
    verification:
      - kind: other
        ref: "sed + grep によるソースassertion（sendNotification 1箇所、buildMasterDictionaryNotices が openDictionaries 内で2回、notifyDictionaryErrors(lastNotifiedMasterDictError_ が1回、旧notifyDictionaryError(lastNotifiedMasterDictError_ が0回）"
        status: pass
      - kind: other
        ref: "フルビルド（-Werror）と cmake --install"
        status: pass
    human_judgment: false
  - id: D7
    description: "既存E2E（test_dict_error_notification.py 6本、test_dict_error_e2e.py 2本、test_config_dictionary_path.py 4本）が無改変で緑のまま。明示指定の失敗通知の本文・件数・重複抑止はv1.0と同一"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_notification.py (6 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_dict_error_e2e.py (2 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py (4 tests, unmodified)"
        status: pass
    human_judgment: false
  - id: D8
    description: "po/ja.po に D-127 の訳が追加され、msgfmt -c と msgcmp（ソースの全 _() msgid が ja.po に存在すること）が通る"
    verification:
      - kind: other
        ref: "msgfmt -c -o /dev/null fcitx5-sekka/po/ja.po && xgettext + msgcmp"
        status: pass
    human_judgment: false
  - id: D9
    description: "探索で候補が見つからない/全候補が飛ばされたときに実 fcitx5 上で通知（Notify）が実際にデスクトップへ届くことは、本フェーズでは未確認（単体テストとソースassertionのみ）"
    human_judgment: true
    rationale: "実 fcitx5 + 通知デーモンでの Notify 到達は E2E で未検証。Phase 7 の TEST-01 隔離ハーネスで XDG_DATA_DIRS を空 prefix に向けた実機確認が必要（下記 Next Phase Readiness 参照）"

duration: 単一セッション
completed: 2026-09-26
status: complete
---

# Phase 6 Plan 2: マスター辞書探索の全候補固定と「見つからない」通知の束化 Summary

**候補の順序・書き込み可能/壊れた/開けない候補の飛ばし・明示指定の非フォールバックを実 `fcitx::StandardPaths` の10本の回帰テストで固定し、探索で見つからないときの「探索場所に見つかりません」通知（探索場所を先頭3件＋件数に畳んだ要約付き）を、1回の読み込み分をまとめて重複抑止する束として `SekkaEngine::notifyDictionaryErrors()` に実装した。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-26T14:34Z ごろ
- **Completed:** 2026-09-26T14:51Z ごろ
- **Tasks:** 3
- **Files modified:** 7 (1 created, 6 modified)

## Accomplishments

- Task 1: `SekkaDictPathTest` に PATH-01/PATH-03/D-124/D-125/D-126 を固定する10本のテストを追加。全て06-01の実装に対して最初から緑（コード修正不要）。`SearchFixture` ヘルパーで、ユーザー側・N個のXDG_DATA_DIRS prefix・組み込みの4スロットを持つ実 `StandardPaths` インスタンスを一時ディレクトリに構築できるようにした
- Task 2: `sekkadictpath.h/.cpp` に `summarizeSearchLocations` / `kMaxShownSearchLocations` / `DictionaryErrorNotice` / `dictionaryNoticeDedupKey` / `MasterDictionaryNoticeTexts` / `buildMasterDictionaryNotices` を、RED→GREENのTDDサイクルで実装（10本のテスト、RED証跡は `check tdd-red-evidence` で `RED_EVIDENCE_OK`）
- Task 3: `SekkaEngine::notifyDictionaryErrors()` を新設し、`openDictionaries()` のマスター辞書ドメインの通知を候補ごとの単発送信から1回の束送信へ置き換え。探索で候補が見つからない/全候補が飛ばされたときに「探索場所に見つかりません」通知（D-127）が末尾に1件加わるようにした。`po/ja.po` に訳を追加
- フルビルド（`-Werror`）・`cmake --install`・3層テスト（`cargo test` 319+19 passed、`ctest` 53/53、`pytest` 116 passed + 1 pre-existing xfail）が全て緑。既存の通知系E2E（`test_dict_error_notification.py` 6本、`test_dict_error_e2e.py` 2本）は無改変のまま緑

## Task Commits

TDDタスク（Task 2）はRED→GREENの2コミット、Task 1・Task 3は通常の1コミットずつ:

1. **Task 1: 候補の順序・飛ばし・非フォールバックの回帰テスト** - `3bc8df7` (test)
2. **Task 2 RED: 要約・束のキー・通知組み立てのテストを先に書く** - `64ef367` (test)
3. **Task 2 GREEN: summarizeSearchLocations/dictionaryNoticeDedupKey/buildMasterDictionaryNotices を実装** - `764998b` (feat)
4. **Task 3: notifyDictionaryErrors の新設と openDictionaries() の束化配線、po/ja.po の訳追加** - `29ef358` (feat)

REFACTORコミットはなし（Task 2のGREEN実装がそのまま最終形で、明確な改善余地が無かったため）。

## Files Created/Modified

- `fcitx5-sekka/src/sekkadictpath.h` - `kMaxShownSearchLocations`/`summarizeSearchLocations`/`DictionaryErrorNotice`/`dictionaryNoticeDedupKey`/`MasterDictionaryNoticeTexts`/`buildMasterDictionaryNotices` の宣言を追加（std のみに依存）
- `fcitx5-sekka/src/sekkadictpath.cpp` - 上記6シンボルの実装
- `fcitx5-sekka/test/sekkadictpath_test.cpp` - `SearchFixture` ヘルパーと20本の新規テスト（Task 1で10本、Task 2で10本）
- `fcitx5-sekka/src/sekka.h` - `sekkadictpath.h` のインクルード、`notifyDictionaryErrors` の宣言、doc コメント更新
- `fcitx5-sekka/src/sekka.cpp` - `notifyDictionaryErrors` の実装、`notifyDictionaryError` を1要素委譲に変更、`openDictionaries()` のマスター辞書ブロックを `buildMasterDictionaryNotices` 経由の束送信に置き換え
- `fcitx5-sekka/po/ja.po` - D-127の訳（`master dictionary not found in the search locations: ` → `マスター辞書が探索場所に見つかりません: `）
- `.planning/phases/06-standardpaths/red-evidence/06-02-task2-red-1.json` - Task 2 RED フェーズの証跡

## Decisions Made

- 通知用（翻訳済み `_()`）とログ用（v1.0英語そのまま）で別々の `MasterDictionaryNoticeTexts` インスタンスを用意し、同じ `buildMasterDictionaryNotices()` を異なる `maxShownLocations`（ログは `SIZE_MAX` で無制限、通知は `kMaxShownSearchLocations`=3）で2回呼ぶ設計にした
- `notifyDictionaryErrors` は空の束で `dedupSlot.clear()` して return する形にし、`openDictionaries()` 側の明示的なクリア呼び出しを削除した（束が空＝そのドメインがきれいに読めた、という意味を関数側に寄せた）
- 1件の束のキーをv1.0の `path + "\n" + body` と完全一致させ、`notifyDictionaryError`（1件版）を `notifyDictionaryErrors` への1要素委譲にすることで、既存E2Eの重複抑止の振る舞いを変えなかった

## Deviations from Plan

None - plan executed exactly as written. Task 1の10本のテストは06-01の実装に対して最初から全て緑になり（プランが見込んでいたとおり）、`sekkadictpath.cpp` への修正は不要だった。

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 6 の残り（06-03: 既定値の空文字化、06-04: ユーザー辞書の既定パス）に、`sekkadictpath.h` の16シンボルと `SekkaEngine::notifyDictionaryErrors` が土台として使える
- 既存 E2E（`test_config_dictionary_path.py` 4本、`test_dict_error_notification.py` 6本、`test_dict_error_e2e.py` 2本）は無改変のまま緑

### 申し送り: 実測結果とPhase 7への引き継ぎ

1. **Task 1で赤になったテストはなかった。** 10本とも06-01の実装（`resolveMasterDictionaryCandidates`/`walkDictionaryCandidates`）に対して最初から緑で、`sekkadictpath.cpp` への修正は一切不要だった。06-01のCR-01判定（`::access(path, W_OK) == 0`）とD-125のskip-and-continueロジックは、複数候補・実libsekkaのCORRUPT/UNREADABLEエラーを含む環境でも正しく動作していたことが実測された
2. **通知本文の実例（探索で0件のとき）:** テスト `NoticesForEmptySearchNameTheSearchedLocations` の入力を使うと、`searched = [u, p1, b]`・`texts.notFoundInSearchLocations = "S:"` に対して通知は1件、`body = "S:u, p1, b"` になる。実運用の文面では `texts.notFoundInSearchLocations` が `"master dictionary not found in the search locations: "` の翻訳（`マスター辞書が探索場所に見つかりません: `）になるので、例えば `searched` が `[$XDG_DATA_HOME/fcitx5/sekka/master-dict.db, <prefix1>/fcitx5/sekka/master-dict.db, <builtin>/sekka/master-dict.db]` の3件なら通知本文は「マスター辞書が探索場所に見つかりません: /home/user/.local/share/fcitx5/sekka/master-dict.db, /usr/share/fcitx5/sekka/master-dict.db, /usr/share/fcitx5/sekka/master-dict.db」のような形になる
3. **開発機の実 `XDG_DATA_DIRS` で組んだ場合の見え方（NixOS実測、実際には実行していない・値の観測のみ）:** この開発環境の `XDG_DATA_DIRS` は `/nix/store/...(rust-mixed)/share:/nix/store/...(pkg-config-wrapper)/share:/nix/store/...(cmake)/share:...` など16個の `/nix/store` prefixを含む長い列だった（実測、`echo $XDG_DATA_DIRS` で観測、実 `StandardPaths`/実 fcitx5 は一切実行していない）。もしこの環境でマスター辞書がどこにも無い状態で探索すると、`searched` は 1（ユーザー側）+16（各prefix）+1（組み込み）=18件になり、ログ（`FCITX_WARN`）には18件全てが出るが、通知は `kMaxShownSearchLocations`=3 で畳まれ「ユーザー側のパス, 最初のprefixのパス, 2番目のprefixのパス, ... (+15)」の形になる。これは06-CONTEXT.mdが懸念していた「NixOSでXDG_DATA_DIRSが十数件」というシナリオがまさにこの開発機で再現することを裏付ける
4. **ログ用文面と通知用文面の対応:** `writableRefused` のみログ側が v1.0 の "refusing to load..." で通知側が "refused to load..." と微妙に異なる（v1.0からの既存の差異をそのまま踏襲）。他の4種別（`notFound`/`unreadable`/`corrupt`/`other`）と新設の `notFoundInSearchLocations` は、ログ側が翻訳なしの英語、通知側が `_()` 経由の翻訳という違いだけで、プレフィックス文言自体はログ・通知で同一
5. **Phase 7 への申し送り（06-01 SUMMARY からの継続）:** 探索時の「見つからない」通知（D-127）は本プランでも単体テストとソースassertionのみで固定しており、実 fcitx5 + 通知デーモンで `Notify` が実際に届くことは未確認。TEST-01 の隔離ハーネス（`e2e/conftest.py`）で `XDG_DATA_DIRS` を空の一時prefixへ向け、マスター辞書をどこにも置かない状態で `openDictionaries()` を経由させれば、同じ偽通知デーモン経由でこの通知の到達を確認できる

## Self-Check: PASSED

- `fcitx5-sekka/src/sekkadictpath.h` — FOUND
- `fcitx5-sekka/src/sekkadictpath.cpp` — FOUND
- `fcitx5-sekka/test/sekkadictpath_test.cpp` — FOUND
- `fcitx5-sekka/src/sekka.h` — FOUND
- `fcitx5-sekka/src/sekka.cpp` — FOUND
- `fcitx5-sekka/po/ja.po` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-02-task2-red-1.json` — FOUND
- commit `3bc8df7` (test) — FOUND in `git log --oneline --all`
- commit `64ef367` (test) — FOUND in `git log --oneline --all`
- commit `764998b` (feat) — FOUND in `git log --oneline --all`
- commit `29ef358` (feat) — FOUND in `git log --oneline --all`
- `ctest -R 'SekkaDictPathTest\.'` — 22/22 passed
- Full three-layer `workflow.test_command` (`cargo test` / `ctest` / `pytest`) — all green (319+19 cargo, 53/53 ctest, 116 passed + 1 pre-existing xfail pytest)
- `msgfmt -c` on `po/ja.po` — passed; `msgcmp` against `xgettext` output — no missing msgid
- Source assertions (sendNotification single call site, buildMasterDictionaryNotices called twice in openDictionaries, single batch send, no leftover per-candidate notifyDictionaryError call) — all passed

---
*Phase: 06-standardpaths*
*Completed: 2026-09-26*
