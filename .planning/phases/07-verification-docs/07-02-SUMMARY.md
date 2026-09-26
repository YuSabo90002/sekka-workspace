---
phase: 07-verification-docs
plan: 02
subsystem: testing
tags: [e2e, pytest, fcitx5, standardpaths, dictionary-search, cr-01, dictionary-priority]

requires:
  - phase: 07-01
    provides: "OMIT_LINEセンチネル、_OVERRIDABLE_ENV_VARS、convert_skk_dictionary()、package_prefixフィクスチャ、fcitx5_launcher/sekka_session_factoryのenv_overrides"
provides:
  - "旧既定値のDictionaryPathが探索に読み替えられ、GetConfigが空を返し、sekka.confが起動中も終了時も書き戻されないことを実fcitx5で確認するE2E（D-133/PATH-05/D-122）"
  - "SetConfigでDictionaryPathを空にすると再起動なしで探索した辞書へ切り替わることを確認するE2E（D-134/PATH-07）"
  - "$XDG_DATA_HOMEに0444で置いた辞書がprefixの辞書より優先され、0644（書き込み可能）ならCR-01で拒否されてprefixの辞書へフォールバックすることを確認するE2E（D-135(a)/(b)、PATH-03、CR-01）"
affects: [07-03]

actuals:
  tokens: 3665
  tasks: 2
  commits: 2
  plan_head_before: 2546ed55b895572782373e496376de78fa67ab76

tech-stack:
  added: []
  patterns:
    - "旧既定値の期待値をテストに直書きするだけで終わらせず、_legacy_default_from_header()でsekkaconfig.hのkLegacyDefaultDictionaryPathを正規表現で読み突き合わせる（conftest.pyの_expected_skkjisyo_sha256と同じ体裁、D-79）"
    - "2つの辞書（prefix側=ミニ辞書、ユーザー側=学習用辞書）をそれぞれにしか無い語（OkonaU→行う、Kanji→漢字）で区別し、採用ログの有無・候補列の有無の両方向から観測する"

key-files:
  created: []
  modified:
    - e2e/test_dictionary_search.py

key-decisions:
  - "D-133のテストはset_configを一度も呼ばない実装にした。呼ぶと製品が正当にsekka.confを保存するため『書き戻されない』という観測そのものが成り立たなくなる"
  - "D-135(a)/(b)のテストは、プリエディットの実測値との不等号比較（!=）と等号比較（==）を使い分けた。(a)は『prefix側にしか無い語（行う）にならないこと』しか主張せず、実際の変換結果（おこなう、ひらがなフォールバック）を固定しない。理由はユーザー側辞書にはOkonaUに対応する語彙が無く、変換結果自体はこのテストの主題ではないため（Claude's Discretion）"

patterns-established: []

requirements-completed: [TEST-01, TEST-03]

coverage:
  - id: D1
    description: "sekka.confに残ったv1.0の旧既定値DictionaryPathが探索に読み替えられ、prefixの辞書でNihongoが日本語に変換・確定でき、GetConfigのDictionaryPathは空を返し、sekka.confは変換・GetConfig後・SIGTERM終了後のどの時点でも書き戻されない（D-133/PATH-05/D-122）"
    requirement: "TEST-01"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_旧既定値のDictionaryPathは探索に読み替えられGetConfigは空を返しconfは書き戻されない"
        status: pass
    human_judgment: false
  - id: D2
    description: "明示パス（辞書A）で起動したfcitx5にSetConfigでDictionaryPathを空にすると、再起動なしで探索した辞書（辞書B）へ切り替わり、Bにしか無い語が候補に出る（D-134/PATH-07）"
    requirement: "TEST-01"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_SetConfigでDictionaryPathを空にすると再起動なしで探索した辞書へ切り替わる"
        status: pass
    human_judgment: false
  - id: D3
    description: "$XDG_DATA_HOME/fcitx5/sekka/master-dict.dbに0444で置いた辞書がprefixの辞書より優先して読まれ、ユーザー側にしか無い語（漢字）が候補に出てprefix側にしか無い語（行う）は出ない（D-135(a)/PATH-03）"
    requirement: "TEST-01"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_XDG_DATA_HOMEに0444で置いた辞書がprefixの辞書より優先される"
        status: pass
    human_judgment: false
  - id: D4
    description: "同じ場所に0644（書き込み可能）で置くとCR-01の拒否通知（writable文言＋ユーザー側パス）が届き、その候補は飛ばされてprefixの辞書で変換でき、『見つからない』通知は出ない（D-135(b)/CR-01/D-124/D-125）"
    requirement: "TEST-01"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_XDG_DATA_HOMEの辞書が書き込み可能なら拒否通知が出てprefixの辞書で変換できる"
        status: pass
    human_judgment: false
  - id: D5
    description: "このプランで追加した4テストが既定のpytestに収集され、e2e/test_dictionary_search.pyの6テストがすべてPASSED、3層ゲート（cargo test/ctest/pytest）が全て緑（TEST-03/D-138）"
    requirement: "TEST-03"
    verification:
      - kind: e2e
        ref: "workflow.test_command 3層（cargo test 338 passed / ctest 70/70 / pytest 124 passed, 1 xfailed）"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 7 Plan 2: 設定経路と優先順位のE2E固定（D-133/D-134/D-135）Summary

**v1.0旧既定値の読み替え（PATH-05）、SetConfigでの再起動なし切り替え（PATH-07）、`$XDG_DATA_HOME`の0444優先とCR-01拒否フォールバック（PATH-03）の3件を実fcitx5のE2Eで固定し、製品側のgapは見つからなかった。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 1

## Accomplishments

- `_V1_0_DEFAULT_DICTIONARY_PATH`（テスト側の直書き定数）と`_legacy_default_from_header()`（`sekkaconfig.h`の`kLegacyDefaultDictionaryPath`を正規表現で読む）を追加し、両者が一致することをテスト自身がassertする形で導入（D-79の作法）
- D-133: `sekka.conf`にv1.0の旧既定値を書いて起動すると、探索でprefixの辞書が読まれ`Nihongo`→`日本語`に変換・確定でき、`GetConfig`の`DictionaryPath`が空文字列を返し、`sekka.conf`のバイト列が変換・`GetConfig`後・SIGTERM終了後のどの時点でも起動直後と同一（書き戻されない）ことを確認
- D-134: 明示パス（ミニ辞書）で起動したfcitx5に`SetConfig`で`DictionaryPath`を空文字列にすると、再起動なしで探索した辞書（学習用辞書）へ切り替わり、切り替え後にだけ候補列に`漢字`が現れることを確認
- D-135(a): `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db`に0444で置いた学習用辞書が、prefixのミニ辞書より優先して読まれ（採用ログはユーザー側のみ）、`OkonaU`はprefix側にしか無い`行う`に変換されず、`Kanji`の候補に`漢字`が出ることを確認
- D-135(b): 同じ場所に0644（書き込み可能）で置くとCR-01の拒否通知（`refused to load the master dictionary for safety because its path is writable`＋ユーザー側パス）が届き、「見つからない」通知は出ず、候補は飛ばされてprefixのミニ辞書で変換でき（`OkonaU`→`行う`）、`Kanji`の候補に`漢字`は出ないことを確認
- `e2e/test_dictionary_search.py`の6テスト（07-01の2本＋本プランの4本）が全て`PASSED`、3層ゲート（`cargo test`/`ctest`/`pytest`）が全て緑

## Task Commits

各タスクを個別にコミット:

1. **Task 1: D-133（旧既定値の読み替え）/D-134（SetConfigでの再起動なし切り替え）をE2Eで固定** - `9a7ce33` (test)
2. **Task 2: D-135(a)/(b)（XDG_DATA_HOME優先とCR-01拒否）をE2Eで固定し、3層ゲートを通す** - `163bb61` (test)

REFACTORコミットはなし（各タスクとも一度のテスト追加で完結）。

## Files Created/Modified

- `e2e/test_dictionary_search.py` - `_LEARNING_DICT_SKK`/`_V1_0_DEFAULT_DICTIONARY_PATH`/`_legacy_default_from_header()`の追加、D-133/D-134/D-135(a)/D-135(b)の4テストを追加（07-01の2テストに追記、6テストに）

## Decisions Made

- D-133のテストは`set_config`を一度も呼ばない実装にした。呼ぶと製品が正当に`sekka.conf`を保存するため「書き戻されない」という観測そのものが成り立たなくなるため
- D-135(a)のテストは、`OkonaU`の変換結果を「`行う`にならないこと」（不等号）でだけ確かめ、実際の変換結果自体（ひらがなフォールバック`おこなう`。ユーザー側辞書に`おこなu`エントリが無いため）は固定しなかった。テストの主題は優先順位であり変換結果そのものではないため（Claude's Discretion。実測値は下記「申し送り」参照）
- 4つの新テストとも、辞書ファイルの生成は`convert_skk_dictionary`（07-01）を再利用し、独自のsubprocess呼び出しを増やさなかった

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None。製品側（`fcitx5-sekka/src` / `libsekka/src`）の不一致は見つからなかった（gap なし）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- TEST-01（D-129〜D-135）とTEST-03（D-138）はこのプランで全て固定済み。07-03（ユーザー辞書の既定パス、D-136/D-137）はこのまま進められる
- `e2e/conftest.py`は本プランで一切変更していない（プランの禁止事項どおり）

### 申し送り（実測結果、Output要求の4点）

1. **D-135(b)で受け取った拒否通知のbody全文（実測、一時ディレクトリのパス）:**
   ```
   refused to load the master dictionary for safety because its path is writable (deploying it root-owned with mode 644 is recommended): /tmp/pytest-of-yuta/pytest-453/home0/.local/share/fcitx5/sekka/master-dict.db
   ```
   通知タプル全体: `app_name="sekka"`, `replaces_id=0`, `app_icon="dialog-error"`, `summary="Sekka: failed to load a dictionary"`, `expire_timeout=5000`。「見つからない」要約通知（`master dictionary not found in the search locations: `で始まるもの）は1件も届かなかった（prefix側で採用できたため、`buildMasterDictionaryNotices`が要約を付けない）。
2. **D-135(a)で`OkonaU`が実際に何になったか（実測プリエディット）:**
   ```
   [("おこなう", 0)]
   ```
   `行う`（prefix側にしか無い語）にはならず、ユーザー側の学習用辞書に`おこなu`エントリが無いためひらがなフォールバックした。テストのassertはこの実測値そのものを固定せず、「`行う`にならないこと」だけを確かめている（上記Decisions参照）。
3. **D-133でfcitx5ログに`DictionaryPath was the v1.0 default`のINFO行が出たか:** 出た（実測で確認済み）。`readSekkaConfig()`が`applyLegacyDictionaryPathDefault()`で読み替えを行うたびに`FCITX_INFO()`でこの行を出す実装どおり。
4. **`pytest`の最終行と07-01からの増分:**
   ```
   124 passed, 1 xfailed in 79.48s (0:01:19)
   ```
   （07-01実行後は120 passed, 1 xfailed。本プランの新規4テスト分の純増）。3層ゲート全体は`cargo test`が`test result: ok.`（338 passed）、`ctest`が`100% tests passed, 0 tests failed out of 70`、`pytest`が上記。
5. **製品側のgap:** 見つからなかった。D-133/D-134/D-135(a)/(b)のいずれも、Phase 6で実装済みのStandardPaths探索・CR-01判定・設定保存経路（`readSekkaConfig`/`setConfig`/`reloadConfig`）にテストの追加だけで到達でき、アプリ側コードへの変更は一切不要だった。

## Self-Check: PASSED

- `e2e/test_dictionary_search.py` — FOUND（6テストとも存在）
- commit `9a7ce33` (test) — FOUND in `git log --oneline --all`
- commit `163bb61` (test) — FOUND in `git log --oneline --all`
- ノード指名テスト4本（D-133/D-134/D-135(a)/(b)） — 全て`PASSED`
- `e2e/test_dictionary_search.py`の6テスト全体 — 全て`PASSED`
- 既定`pytest --collect-only`の収集結果 — 新規4本すべて1行ずつ出現（125 tests collected）
- 3層ゲート（`cargo test` / `ctest` / `pytest`） — 全て緑（124 passed, 1 xfailed）
- `git diff --quiet 58e41bb -- fcitx5-sekka/src libsekka/src fcitx5-sekka/test libsekka/tests e2e/test_config_dictionary_path.py e2e/test_dict_error_notification.py e2e/pytest.ini .planning/config.json` — 無変更を確認
- `e2e/`配下の変更ファイルが許可リスト（`conftest.py`/`test_dictionary_search.py`/`test_launcher_env_overrides.py`/`test_user_dict_default_path.py`）内に収まっていることを確認（本プランは`test_dictionary_search.py`のみ変更）

---
*Phase: 07-verification-docs*
*Completed: 2026-09-27*
