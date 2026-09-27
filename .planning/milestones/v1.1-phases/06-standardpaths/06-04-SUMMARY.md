---
phase: 06-standardpaths
plan: 04
subsystem: dictionary-path-resolution
tags: [fcitx5, standardpaths, gtest, dictionary-loading, user-dictionary]

requires:
  - phase: 06-standardpaths
    provides: "06-01〜06-03のStandardPathsProviderシームとreadSekkaConfig()/kLegacyDefaultDictionaryPath"
provides:
  - "UserDictionaryPathが空のとき、ユーザー辞書の既定パスをStandardPaths::userDirectory(PkgData)/sekka/user-dict.dbから作るdefaultUserDictionaryPath()。XDG_DATA_HOME未設定ならv1.0と文字列として同一のパスになり学習データを引き継ぐ"
  - "provider例外・空・非絶対パスのいずれでも例外を出さず空を返す例外境界(D-35)。HOME/XDG_*_HOME/FCITX_*_HOMEが全て無い環境で実fcitx5のコンストラクタが投げる例外を実証"
  - "openDictionaries()のユーザー辞書ブロックがStandardPathsのみで既定パスを解決し、sekka.cppから環境変数の直読みが消えた(BUILD-01)。親ディレクトリ作成が非例外版になり、読み取り専用XDG_DATA_HOMEでもクラッシュしない(D-35)"
affects: [07-verification-docs]

actuals:
  tokens: 6221
  tasks: 2
  commits: 3
  plan_head_before: f70a0ec497e31afb02dd16113a572a91fc378914

tech-stack:
  added: []
  patterns:
    - "defaultUserDictionaryPath()はresolveMasterDictionaryCandidates()と同じStandardPathsProviderシームを再利用し、本番はStandardPaths::global、テストは一時ディレクトリ上のローカルインスタンスを渡す"
    - "std::filesystem::create_directoriesの非例外版(std::error_codeを取るオーバーロード)を使い、失敗はFCITX_WARNに落として処理を続ける。例外版は初期化中に使わない"

key-files:
  created:
    - .planning/phases/06-standardpaths/red-evidence/06-04-task1-red-1.json
    - .planning/phases/06-standardpaths/red-evidence/06-04-task1-ctest-raw.txt
  modified:
    - fcitx5-sekka/src/sekkadictpath.h
    - fcitx5-sekka/src/sekkadictpath.cpp
    - fcitx5-sekka/test/sekkadictpath_test.cpp
    - fcitx5-sekka/src/sekka.cpp

key-decisions:
  - "PLAN.md原案のRelativeXdgDataHomeYieldsEmptyテストは、実fcitx5 5.1.16の挙動と食い違うことが判明した。相対なXDG_DATA_HOMEはStandardPathsPrivateの内部でHOMEに対して再アンカリングされ、userDirectory(PkgData)には決して相対パスのまま届かない(スタンドアロンprobeで実証)。相対パスがそのまま届くのはFCITX_DATA_HOME自体を相対値に設定した場合のみだったため、テスト名(PLANのverifyゲートが要求する識別子)はそのままに、内部で操作する環境変数をXDG_DATA_HOMEからFCITX_DATA_HOMEへ差し替えた"
  - "openDictionaries()のユーザー辞書既定パス組み立てをdefaultUserDictionaryPath(&StandardPaths::global).string()の1行に置き換え、明示指定(非空)の経路は1文字も変えなかった(USER-03)"
  - "親ディレクトリ作成をstd::error_codeを取る非例外版に変更し、失敗時はFCITX_WARNを出して後続のsekka_user_dict_new()の失敗経路(既存のユーザー辞書通知)に合流させた。例外版のままだと読み取り専用XDG_DATA_HOMEでfilesystem_errorがアドオン初期化中に漏れる"

patterns-established:
  - "既定パス解決関数の例外境界は、provider呼び出しをcatchするtryブロックと、結果の空・非絶対チェックの2段構えにし、どちらもFCITX_WARNで理由だけをログに残して空を返す"

requirements-completed: [USER-01, USER-02, USER-03]

coverage:
  - id: D1
    description: "UserDictionaryPathが空のとき、ユーザー辞書がStandardPaths::userDirectory(PkgData)/sekka/user-dict.dbに作られ読み込まれる。XDG_DATA_HOMEを一時ディレクトリに向けるとその配下になる(USER-01)"
    requirement: "USER-01"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.FollowsXdgDataHome"
        status: pass
    human_judgment: false
  - id: D2
    description: "XDG_DATA_HOME未設定なら、既定パスがv1.0の手組み($HOME/.local/share/fcitx5/sekka/user-dict.db)と文字列として完全一致し、v1.0の学習データをそのまま読む。ローカルのStandardPathsと本番のglobalインスタンスの両方、HOMEに末尾スラッシュがある場合も含めて固定した(USER-02)"
    requirement: "USER-02"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.MatchesV1FileWhenHomeHasTrailingSlash"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset"
        status: pass
    human_judgment: false
  - id: D3
    description: "UserDictionaryPathを明示指定したときはそのパスをそのまま使い、StandardPathsに一切触れない(USER-03)。既存E2E(明示指定のユーザー辞書で学習の永続化・SetConfig往復を確かめる全テスト)が無改変で緑"
    requirement: "USER-03"
    verification:
      - kind: other
        ref: "sed+grepによるソースassertion: openDictionaries()がconfig_.userDictionaryPath.value()を読み、空のときだけdefaultUserDictionaryPath(&StandardPaths::global)を呼ぶ"
        status: pass
      - kind: e2e
        ref: "e2e/test_learning_persistence.py (7 tests, unmodified)"
        status: pass
      - kind: e2e
        ref: "e2e/test_config_dictionary_path.py (4 tests, unmodified)"
        status: pass
    human_judgment: false
  - id: D4
    description: "HOMEとXDG_DATA_HOMEの両方が無い、provider例外、userDirectoryが空・相対、のどれでもdefaultUserDictionaryPathは例外を出さず空を返し、アドオンはユーザー辞書なしで動き続ける(D-35)。実fcitx5のstd::runtime_error(\"Home is not set\")と合成例外の両方で固定"
    verification:
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.ProviderExceptionYieldsEmpty"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.HomeAndXdgDataHomeUnsetYieldsEmptyWithoutThrowing"
        status: pass
      - kind: unit
        ref: "fcitx5-sekka/test/sekkadictpath_test.cpp#SekkaUserDictPathTest.RelativeXdgDataHomeYieldsEmpty"
        status: pass
    human_judgment: false
  - id: D5
    description: "sekka.cppは環境変数を直接読んでユーザー辞書のパスを組み立てなくなり、既定パスはfcitx::StandardPathsだけで解決する(BUILD-01)。std::getenv/#include <cstdlib>はsekka.cppから消えた"
    requirement: "USER-01"
    verification:
      - kind: other
        ref: "grep -c getenv fcitx5-sekka/src/sekka.cpp -> 0"
        status: pass
    human_judgment: false
  - id: D6
    description: "ユーザー辞書の親ディレクトリを作れない(読み取り専用のXDG_DATA_HOMEなど)ときも例外で落ちず、FCITX_WARNを出し、続くsekka_user_dict_newの失敗が既存のユーザー辞書失敗通知(lastNotifiedUserDictError_のドメイン)に乗る(D-35)"
    verification:
      - kind: other
        ref: "sed+grepによるソースassertion: create_directories(parentDir, ec)とstd::error_codeの使用、sekka_user_dict_new/notifyDictionaryError/userDictPath_保持/lastNotifiedUserDictError_.clear()が変わっていないことを固定"
        status: pass
      - kind: other
        ref: "フルビルド(-Werror)とcmake --install"
        status: pass
    human_judgment: false
  - id: D7
    description: "旧パスからのユーザー辞書の移動・複製・削除は一切行わない(REQUIREMENTS.md Out of Scope)。既定パス変更に伴うデータ移行コードは書いていない"
    human_judgment: true
    rationale: "移行しないこと自体はコードに移行処理が存在しないことで示せるが、既存学習データを持つ利用者がXDG_DATA_HOMEを設定した際に実際にどう見えるかは実機での人間の確認が必要(Phase 7のTEST-02が担当)"

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 6 Plan 4: ユーザー辞書の既定パスをStandardPathsに置き換え Summary

**`UserDictionaryPath` が空のときのユーザー辞書の既定パスを、v1.0 の `HOME` 環境変数の手組みから `fcitx::StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` へ置き換え、`XDG_DATA_HOME` 未設定なら v1.0 と文字列として完全一致するパスで学習データを引き継ぐようにした。provider 例外・空・非絶対パスのいずれでも落ちない例外境界を実 `fcitx::StandardPaths`（ローカルインスタンスと本番の `global()` の両方）で固定し、`sekka.cpp` から環境変数の直読みと例外を投げるディレクトリ作成を除いた。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27 (dispatch)
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 6 (2 created, 4 modified)

## Accomplishments

- Task 1 (TDD): `sekkadictpath.h/.cpp` に `kUserDictionaryRelativePath` と `defaultUserDictionaryPath(const StandardPathsProvider &)` を追加。provider 呼び出しを `std::exception` の捕捉で囲み、結果が空か非絶対パスなら空を返す2段の例外境界を実装。`SekkaUserDictPathTest` 7本を RED→GREEN の TDD サイクルで追加し、`gsd-tools check tdd-red-evidence` で `RED_EVIDENCE_OK` を確認した
- Task 2: `sekka.cpp` の `openDictionaries()` のユーザー辞書ブロックを `defaultUserDictionaryPath(&StandardPaths::global).string()` の1行に置き換え、明示指定の経路は変更せず。親ディレクトリ作成を `std::error_code` を取る非例外版に変更し、`std::getenv`/`#include <cstdlib>` を削除した
- 実測: 実 fcitx5 5.1.16 で `HOME`/`XDG_*_HOME`/`FCITX_*_HOME` が全て無いと `StandardPaths` のコンストラクタが `std::runtime_error("Home is not set")` を実際に投げることを、独立した probe プログラムで確認した
- PLAN.md 原案の `RelativeXdgDataHomeYieldsEmpty` テストの前提を実測で修正: 相対な `XDG_DATA_HOME` は実 fcitx5 5.1.16 では `userDirectory(PkgData)` に相対のまま届かない（`StandardPathsPrivate` が内部で `HOME` に対して再アンカリングする）。相対パスがそのまま届くのは `FCITX_DATA_HOME` 自体を相対値に設定した場合のみだったため、テスト名は PLAN の `<verify>` ゲートが要求する識別子のまま、内部で操作する環境変数を差し替えて実際に到達可能なコードパスを検証するようにした
- フルビルド（`-Werror`）・`cmake --install`・3層テスト（`cargo test` 319+19 passed、`ctest` 67/67、`pytest` 116 passed + 1 pre-existing xfail）が全て緑。既存 E2E（`test_learning_persistence.py` 7本、`test_config_dictionary_path.py` 4本、他）は無改変のまま緑

## Task Commits

TDD タスク（Task 1）は RED→GREEN の2コミット、Task 2 は通常の1コミット:

1. **Task 1 RED: `SekkaUserDictPathTest` を先に書く** - `7d2893f` (test)
2. **Task 1 GREEN: `defaultUserDictionaryPath` を実装** - `cf06bf7` (feat)
3. **Task 2: `openDictionaries()` の既定パスを StandardPaths に切り替え、ディレクトリ作成を非例外化** - `18b12a0` (feat)

REFACTOR コミットはなし（両 GREEN 実装がそのまま最終形で、明確な改善余地が無かったため）。

## Files Created/Modified

- `fcitx5-sekka/src/sekkadictpath.h` - `kUserDictionaryRelativePath`/`defaultUserDictionaryPath` の宣言を追加（std のみに依存）
- `fcitx5-sekka/src/sekkadictpath.cpp` - `defaultUserDictionaryPath` の実装（例外境界・空/非絶対パス検査）
- `fcitx5-sekka/test/sekkadictpath_test.cpp` - `SekkaUserDictPathTest`（USER-01/USER-02/D-35 を固定する7本）
- `fcitx5-sekka/src/sekka.cpp` - `openDictionaries()` のユーザー辞書ブロックを StandardPaths 経由の既定パス解決に置き換え、ディレクトリ作成を非例外版へ、`std::getenv`/`<cstdlib>` を削除
- `.planning/phases/06-standardpaths/red-evidence/06-04-task1-red-1.json` / `06-04-task1-ctest-raw.txt` - Task 1 RED フェーズの証跡

## Decisions Made

- PLAN.md 原案の `RelativeXdgDataHomeYieldsEmpty` テストは実 fcitx5 5.1.16 の挙動と食い違うことが判明した。相対な `XDG_DATA_HOME` は `StandardPathsPrivate` の内部で `HOME` に対して再アンカリングされ、`userDirectory(PkgData)` には決して相対パスのまま届かない（スタンドアロン probe で実証）。相対パスがそのまま届くのは `FCITX_DATA_HOME` 自体を相対値に設定した場合のみだったため、テスト名（PLAN の `<verify>` ゲートが要求する識別子）はそのままに、内部で操作する環境変数を `XDG_DATA_HOME` から `FCITX_DATA_HOME` へ差し替えた
- `openDictionaries()` のユーザー辞書既定パス組み立てを `defaultUserDictionaryPath(&StandardPaths::global).string()` の1行に置き換え、明示指定（非空）の経路は1文字も変えなかった（USER-03）
- 親ディレクトリ作成を `std::error_code` を取る非例外版に変更し、失敗時は `FCITX_WARN` を出して後続の `sekka_user_dict_new()` の失敗経路（既存のユーザー辞書通知）に合流させた

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] PLAN.md原案の`RelativeXdgDataHomeYieldsEmpty`テストの前提を実測で修正**
- **Found during:** Task 1（GREEN 実装後のテスト実行で1本だけ失敗）
- **Issue:** PLAN.md の `<behavior>` は「`XDG_DATA_HOME` を `relative/data` にすると結果が空」としていたが、実 fcitx5 5.1.16 の `StandardPathsPrivate::defaultPaths()` は、`FCITX_DATA_HOME`（PkgData の実際の入力変数）が未設定のとき、そのフォールバック値（`dataDirs_[0] / "fcitx5"`、これは `XDG_DATA_HOME` から来る）が絶対パスでなければ実際の `HOME` 環境変数に対して再アンカリングする。そのため相対な `XDG_DATA_HOME` は `userDirectory(PkgData)` に相対のまま届かず、`defaultUserDictionaryPath` の絶対パス検査に引っかからず、テストは空でない結果を返して失敗した
- **Fix:** 独立したスタンドアロン probe プログラム（`g++` で `libFcitx5Utils` と直接リンク）で `XDG_DATA_HOME=relative/data`（絶対パスになる）と `FCITX_DATA_HOME=relative/data`（相対のまま届く）の両方を実測し、後者が実際に絶対パス検査を発火させることを確認した。テストの識別子（PLAN の `<verify>` が `grep` で要求する `SekkaUserDictPathTest.RelativeXdgDataHomeYieldsEmpty`）はそのままに、テスト内部で操作する環境変数を `FCITX_DATA_HOME` に差し替え、コメントで実測結果と理由を記録した
- **Files modified:** `fcitx5-sekka/test/sekkadictpath_test.cpp`
- **Verification:** `ctest -R 'SekkaUserDictPathTest\.RelativeXdgDataHomeYieldsEmpty'` が緑、他6本への影響なし
- **Committed in:** `cf06bf7` (Task 1 GREEN コミット)

---

**Total deviations:** 1 auto-fixed（Rule 1: PLAN.md 原案のテスト前提の誤りをコードでなくテスト自体の修正で解消）
**Impact on plan:** 挙動の設計（相対パスを拒む絶対パス検査）自体は PLAN.md の意図通りに実装済み。修正はテストが正しいコードパスを実際に exercise するようにしただけで、スコープの逸脱や機能追加は無い。

## Issues Encountered

None（上記の PLAN.md 前提の食い違いは Deviations として記録済み）。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 6（06-01〜06-04）が完了し、マスター辞書・ユーザー辞書の両方の既定パスが `fcitx::StandardPaths` だけで解決されるようになった
- 既存 E2E（`test_config_dictionary_path.py` 4本・`test_dict_error_notification.py` 6本・`test_dict_error_e2e.py` 2本・`test_addon_registration.py` 5本・`test_learning_persistence.py` 7本、他）は無改変のまま緑

### 申し送り: 実測結果

1. **`HomeAndXdgDataHomeUnsetYieldsEmptyWithoutThrowing` の実測経路:** `HOME`/`XDG_CONFIG_HOME`/`XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_STATE_HOME`/`FCITX_CONFIG_HOME`/`FCITX_DATA_HOME` を全て外した環境で `fcitx::StandardPaths` を構築すると、独立した probe プログラム（`env -i` でクリーンな環境から実行、`libFcitx5Utils.so` と直接リンク）で **コンストラクタが実際に `std::runtime_error("Home is not set")` を投げる** ことを確認した（空や相対パスを返す経路ではない）。`defaultUserDictionaryPath` の provider 呼び出しを囲む `catch (const std::exception &e)` がこの実例外を受け止める
2. **`GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset` の1プロセス前提:** `fcitx5-sekka/test/CMakeLists.txt` の `gtest_discover_tests(sekka_test)` は各 `TEST` ケースを ctest の個別エントリとして登録し、それぞれ `--gtest_filter` で絞った同一バイナリの別プロセス起動になる。したがって `StandardPaths::global()` を呼ぶのはこのテストの1プロセス内だけであり、他のテストが先に環境変数の異なる状態でシングルトンを初期化してしまう心配はない。コメントにこの前提を明記した
3. **フェーズ全体の Phase 7 への申し送り（06-01〜06-03 の申し送りと合わせて1か所にまとめる）:**
   - **TEST-01**（`XDG_DATA_DIRS` を一時 prefix だけに向けた探索の E2E）と **TEST-02**（`XDG_DATA_HOME` を一時ディレクトリに向けたユーザー辞書の作成と学習の永続化の E2E）は本フェーズ全体で単体テスト・ソースassertionのみで固定しており、実 fcitx5（隔離 dbus 環境）の E2E では確かめていない。`e2e/conftest.py` の `_write_sekka_conf()` は常に `DictionaryPath`/`UserDictionaryPath` を明示的な非空値として書くため、既存 E2E は探索・既定パス解決の経路を一切 exercise しない
   - 探索時の「見つからない」通知（D-127）は実 fcitx5 + 通知デーモンでの `Notify` 到達が未確認（06-02 SUMMARY で記録済み、継続）
   - **PATH-05**（`sekka.conf` に旧既定値がある環境で起動すると探索で辞書が読まれる）と **PATH-07**（設定UIで `DictionaryPath` を消去して保存すると再起動なしで探索へ切り替わる）は 06-03 SUMMARY で記録済みの継続項目
   - **README（日英）の設定表**は本フェーズ後、辞書パス・ユーザー辞書パスの既定値表記（`/usr/share/...` や `$HOME/.local/share/sekka/user-dict.db` など）が実態と食い違っている。探索順・明示指定・0444 の説明も含めて更新が必要（DOC-01、06-01 SUMMARY で最初に記録）
   - 本プランで発見した「相対な `XDG_DATA_HOME` は `StandardPathsPrivate` が内部で `HOME` に再アンカリングする」という fcitx5 5.1.16 の実装詳細は、Phase 7 の実機 E2E 設計（特に `XDG_DATA_HOME` を相対値にするようなテストケースを書く場合）で踏まえておくとよい

## Self-Check: PASSED

- `fcitx5-sekka/src/sekkadictpath.h` — FOUND
- `fcitx5-sekka/src/sekkadictpath.cpp` — FOUND
- `fcitx5-sekka/test/sekkadictpath_test.cpp` — FOUND
- `fcitx5-sekka/src/sekka.cpp` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-04-task1-red-1.json` — FOUND
- `.planning/phases/06-standardpaths/red-evidence/06-04-task1-ctest-raw.txt` — FOUND
- commit `7d2893f` (test) — FOUND in `git log --oneline --all`
- commit `cf06bf7` (feat) — FOUND in `git log --oneline --all`
- commit `18b12a0` (feat) — FOUND in `git log --oneline --all`
- `ctest -R 'SekkaUserDictPathTest\.'` — 7/7 passed
- Full three-layer `workflow.test_command` (`cargo test` / `ctest` / `pytest`) — all green (319+19 cargo, 67/67 ctest, 116 passed + 1 pre-existing xfail pytest)
- Source assertions (kUserDictionaryRelativePath/defaultUserDictionaryPath declarations, userDirectory(PkgData) call, is_absolute() check, 2 catch(std::exception) blocks in sekkadictpath.cpp, header std-only includes, openDictionaries() global-provider call, explicit-path read, non-throwing create_directories, getenv count 0 in sekka.cpp) — all passed

## TDD Gate Compliance

- Task 1 (`tdd="true"`): RED commit `7d2893f` (`test(06-04): ...`) precedes GREEN commit `cf06bf7` (`feat(06-04): ...`). RED evidence verified via `gsd-tools check tdd-red-evidence` as `RED_EVIDENCE_OK` (target test `SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset`, exit 8, 4/7 failing on real assertions). No REFACTOR commit — GREEN implementation required no further cleanup.

---
*Phase: 06-standardpaths*
*Completed: 2026-09-27*
