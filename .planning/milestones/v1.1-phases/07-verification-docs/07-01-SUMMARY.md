---
phase: 07-verification-docs
plan: 01
subsystem: testing
tags: [e2e, pytest, fcitx5, standardpaths, dictionary-search, isolation]

requires:
  - phase: 06-standardpaths
    provides: StandardPaths化した辞書探索の実装（resolveMasterDictionaryCandidates / walkDictionaryCandidates）と06-01 SUMMARYが実測した3スロット探索構造
provides:
  - "DictionaryPathを書かずXDG_DATA_DIRSを一時prefixだけに向けた隔離fcitx5が、その prefixの辞書で変換できることを実fcitx5で初めて確認するE2E（OMIT_LINEセンチネル、package_prefixフィクスチャ）"
  - "fcitx5_launcher/sekka_session_factoryのenv_overrides（XDG_DATA_DIRS/XDG_DATA_HOMEに限定）と、その門番がfcitx5起動前に発火することを固定した独立テスト"
  - "辞書がどこにも見つからないときの「探索場所に見つからない」通知がユーザー側・prefix側の両方のパスを含んで実fcitx5から届き、入力が止まらないことを確認するE2E（D-132）"
affects: [07-02, 07-03]

actuals:
  tokens: 7348
  tasks: 2
  commits: 3
  plan_head_before: 0a4d5451ce72ef876a4fa368702a0f6c73b9b77b

tech-stack:
  added: []
  patterns:
    - "sekka.confへの行の省略をOMIT_LINEセンチネルで表す（Noneはuser_dict_pathの既定フォールバックに既に使われているため衝突を避けた）"
    - "env_overridesは許可リスト（_OVERRIDABLE_ENV_VARS）で絞り、上書き後のenvそのものをassert_isolation_invariants()に通してから同じenvでプロセスを起動する（検査対象と起動対象を分離しない）"
    - "package_prefixフィクスチャでパッケージ相当の一時prefix（addon/inputmethodのsekka.confコピー＋任意の辞書）を作り、XDG_DATA_DIRSをそれ1件だけに絞ってfcitx5の組み込み探索先とユーザー側からの混入が無いことをテスト内で明示的に前提assertする"

key-files:
  created:
    - e2e/test_dictionary_search.py
    - e2e/test_launcher_env_overrides.py
  modified:
    - e2e/conftest.py

key-decisions:
  - "07-RESEARCH.md Pattern 1のNone案をOMIT_LINEセンチネルに置き換えた。user_dict_path=Noneは既にfcitx5_launcherで『隔離HOME配下の従来パスを明示的に書く』という意味を持っており、行の省略にはそれと衝突しない別の値が要ったため"
  - "env_overridesの許可リストはXDG_DATA_DIRS/XDG_DATA_HOMEの2つのみに限定し、許可外キーはsekka.confを書く前・fcitx5を起動する前にAssertionErrorで止める（T-07-01のmitigate）"
  - "D-132のfake_notification_daemonフィクスチャ関数はtest_dict_error_notification.pyから import せず、このプランのtest_dictionary_search.py内にローカル定義した（クラスFakeNotificationDaemonのみimportして流用）。フィクスチャ関数のモジュール跨ぎimportは依存が暗黙になるため"

patterns-established:
  - "OMIT_LINEセンチネル: sekka.confの特定キーの行を書かない（新規インストール相当の『未指定』）ことを表す型。D-133（v1.0旧既定値の読み替え）の07-02もこの型を前提にできる"

requirements-completed: [TEST-01, TEST-03]

coverage:
  - id: D1
    description: "DictionaryPathを書かずXDG_DATA_DIRSを一時prefixだけに向けた隔離fcitx5が、その prefixのミニ辞書でNihongoを日本語に変換・確定できる（TEST-01/D-129/D-131のトレーサー）"
    requirement: "TEST-01"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる"
        status: pass
    human_judgment: false
  - id: D2
    description: "env_overridesは許可外キー・隔離HOME外のXDG_DATA_HOMEのどちらも、fcitx5を起動する前・sekka.confを書く前にAssertionErrorで拒否する（T-07-01のmitigate）"
    verification:
      - kind: e2e
        ref: "e2e/test_launcher_env_overrides.py#test_env_overridesで許可外の変数を上書きしようとするとfcitx5を起動する前に失敗する"
        status: pass
      - kind: e2e
        ref: "e2e/test_launcher_env_overrides.py#test_env_overridesでXDG_DATA_HOMEを隔離HOMEの外へ向けるとfcitx5を起動する前に失敗する"
        status: pass
    human_judgment: false
  - id: D3
    description: "辞書がどこにも見つからないとき、探した場所（ユーザー側・prefix側）を含む通知がちょうど1件届き、そのあとも入力（にほんご確定）が止まらない（D-132/PATH-06）"
    requirement: "TEST-03"
    verification:
      - kind: e2e
        ref: "e2e/test_dictionary_search.py#test_探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない"
        status: pass
    human_judgment: false
  - id: D4
    description: "isolated_env / assert_isolation_invariantsの本体は58e41bbから1文字も変わっておらず、ハーネスの拡張は既存E2Eの挙動（sekka.confの中身、起動環境）を一切変えていない（D-130）"
    verification:
      - kind: other
        ref: "cmp: sed抽出したisolated_env/assert_isolation_invariantsの本体が58e41bbとバイト一致"
        status: pass
      - kind: e2e
        ref: "workflow.test_command 3層（cargo test / ctest / pytest、既存E2E無改変）"
        status: pass
    human_judgment: false

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 7 Plan 1: 隔離fcitx5でのStandardPaths辞書探索E2Eトレーサー Summary

**`DictionaryPath`を書かず`XDG_DATA_DIRS`を一時prefixだけに向けた隔離fcitx5が、その prefixの辞書で変換できることを実fcitx5で初めて確認し、`env_overrides`の門番と「見つからない」通知（D-132）を独立テストで固定した。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 3（2 created, 1 modified）

## Accomplishments

- `e2e/conftest.py`に`OMIT_LINE`センチネル（`sekka.conf`にキーの行を書かない）、`_OVERRIDABLE_ENV_VARS`（`XDG_DATA_DIRS`/`XDG_DATA_HOME`のみ）、`convert_skk_dictionary()`、`package_prefix`フィクスチャを追加。`fcitx5_launcher`/`sekka_session_factory`に`env_overrides`引数を足し、許可外キーはファイル書き込み・起動より前にassertで拒否、上書き後の`env`そのものを`assert_isolation_invariants()`に通してから同じ`env`で起動する形にした
- 新規`e2e/test_dictionary_search.py`にトレーサー`test_XDG_DATA_DIRSの一時prefixにだけある辞書で変換できる`を実装し、`RED`（`OMIT_LINE`の`ImportError`）を先に確認してから`GREEN`にした。パッケージ相当の一時prefixだけに辞書を置き、`DictionaryPath`未指定で`Nihongo`→`日本語`の変換・確定を実fcitx5で確認
- 同ファイルにD-132のテスト`test_探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない`を追加。辞書をどこにも置かないpackage_prefixで起動し、「見つからない」通知がユーザー側・prefix側の両方のパスを含んでちょうど1件届き、`にほんご`への変換・確定が止まらないことを確認
- 新規`e2e/test_launcher_env_overrides.py`で`env_overrides`の門番（許可外キー、隔離HOME外の`XDG_DATA_HOME`）がfcitx5を起動する前に`AssertionError`で発火することを確認。`isolated_env`/`assert_isolation_invariants`の本体は58e41bbからバイト単位で不変、既存E2E（118本）は無改変のまま緑

## Task Commits

Task 1はTDD（RED→GREEN）の2コミット、Task 2は通常の1コミット:

1. **Task 1 RED: トレーサーテストを先に書く** - `9d07cb2` (test)
2. **Task 1 GREEN: `OMIT_LINE`/`env_overrides`ハーネスを実装** - `153bf20` (feat)
3. **Task 2: `env_overrides`門番とD-132のテストを追加** - `8badfeb` (feat)

REFACTORコミットはなし（GREENの実装がそのまま最終形）。

## Files Created/Modified

- `e2e/test_dictionary_search.py` - TEST-01のトレーサー（D-129/D-131）とD-132の「見つからない」通知テスト
- `e2e/test_launcher_env_overrides.py` - `env_overrides`の門番2本（許可外キー、隔離HOME外）
- `e2e/conftest.py` - `OMIT_LINE`/`_OVERRIDABLE_ENV_VARS`/`convert_skk_dictionary`/`package_prefix`の追加、`_write_sekka_conf`の行省略対応、`fcitx5_launcher`/`sekka_session_factory`への`env_overrides`配線

## Decisions Made

- `OMIT_LINE`センチネルの導入（07-RESEARCH.md Pattern 1の`None`案を置き換え）。理由は上記key-decisions参照
- `env_overrides`の許可リストを`XDG_DATA_DIRS`/`XDG_DATA_HOME`の2つのみに限定
- `fake_notification_daemon`フィクスチャ関数は`test_dictionary_search.py`にローカル定義し、クラスのみ`test_dict_error_notification.py`からimportした

## Deviations from Plan

None - plan executed exactly as written。

## Issues Encountered

None。製品側（`fcitx5-sekka/src` / `libsekka/src`）の不一致は見つからなかった（gap なし）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `OMIT_LINE`/`env_overrides`/`package_prefix`の形が確定したので、07-02（設定経路と優先順位、D-133/D-134/D-135）・07-03（ユーザー辞書、D-136/D-137）はこのまま拡張できる
- `sekka_restart_session_factory`は本プランでは触っていない（07-03の担当）
- 既存E2E（118本）と新規4本（本プランで2件、Task2で2件追加）を合わせて121本、3層ゲートすべて緑

### 申し送り（実測結果）

1. **トレーサーで実際に出たログの採用行（1行そのまま、実測パスは一時ディレクトリ）:**
   ```
   I2026-09-27 07:46:44.681585 sekka.cpp:538] loaded the master dictionary: /tmp/pytest-of-yuta/pytest-443/package-prefix0/share/fcitx5/sekka/master-dict.db
   ```
   `/proc/<pid>/environ`実測の`XDG_DATA_DIRS`は`/tmp/pytest-of-yuta/pytest-443/package-prefix0/share`（prefixの`share`1件のみ、`.sekka-prefix/share`を含まない）。
2. **D-132で偽通知デーモンが受け取った「探索場所に見つからない」通知のbody全文（実測、3スロットすべてが列挙、`kMaxShownSearchLocations=3`でも折り畳みなし）:**
   ```
   master dictionary not found in the search locations: /tmp/pytest-of-yuta/pytest-446/home0/.local/share/fcitx5/sekka/master-dict.db, /tmp/pytest-of-yuta/pytest-446/package-prefix0/share/fcitx5/sekka/master-dict.db, /nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/share/fcitx5/sekka/master-dict.db
   ```
   通知タプル全体: `app_name="sekka"`, `replaces_id=0`, `app_icon="dialog-error"`, `summary="Sekka: failed to load a dictionary"`, `expire_timeout=5000`。3スロット構造（ユーザー側 → `XDG_DATA_DIRS`のprefix側 → fcitx5組み込みpkgdatadir）が06-01 SUMMARYの実測と一致することを確認した。
3. **`pytest`の最終行（07-02/07-03がここから件数の増分を見る基準値）:**
   ```
   120 passed, 1 xfailed in 78.05s (0:01:18)
   ```
   （本プラン実行前は117 passed, 1 xfailed。新規4テスト分の純増）。3層ゲート全体は`cargo test`が`test result: ok.`、`ctest`が`100% tests passed, 0 tests failed out of 70`、`pytest`が上記。
4. **`OMIT_LINE`センチネルへの置き換え理由:** 07-RESEARCH.md Pattern 1は`None`で`sekka.conf`の行を省略する案だったが、`fcitx5_launcher`の`user_dict_path=None`は既に「隔離HOME配下の従来パスを明示的に書く」という意味を持っていた（既存呼び出しの大半が依存する既定フォールバック）。同じ`None`に「行を省略する」という2つ目の意味を持たせると既存呼び出しの意味が変わってしまうため、専用のセンチネルクラス`_OmitLine`（`OMIT_LINE`）を新設して置き換えた。
5. **製品側のgap:** 見つからなかった。トレーサー・D-132・門番2本のいずれも、実装済みのStandardPaths探索（Phase 6）・通知経路（`sekkadictpath.cpp`）・隔離不変条件（`assert_isolation_invariants`）にハーネス側の変更だけで到達でき、アプリ側コードへの変更は一切不要だった。

## Self-Check: PASSED

- `e2e/test_dictionary_search.py` — FOUND
- `e2e/test_launcher_env_overrides.py` — FOUND
- commit `9d07cb2` (test) — FOUND in `git log --oneline --all`
- commit `153bf20` (feat) — FOUND in `git log --oneline --all`
- commit `8badfeb` (feat) — FOUND in `git log --oneline --all`
- `isolated_env` / `assert_isolation_invariants` 本体 — `cmp`でe2e/conftest.pyの現行版と58e41bb版が一致（IDENTICAL）
- 4本のノード指名テスト — 全て`PASSED`
- 既定`pytest --collect-only`の収集結果 — 4本すべて1行ずつ出現
- 3層ゲート（`cargo test` / `ctest` / `pytest`） — 全て緑（120 passed, 1 xfailed）
- アプリ側ソース・既存単体テスト・`e2e/pytest.ini`・`.planning/config.json` — 58e41bbから無変更

---
*Phase: 07-verification-docs*
*Completed: 2026-09-27*
