---
phase: 03-dictionary-fuzzy-search
plan: 03
subsystem: testing
tags: [pytest, e2e, strace, cargo-tree, dictionary-error, network-isolation, ctest]

# Dependency graph
requires:
  - phase: 03-01
    provides: "fulldict_db / sekka_session_factory fixture（フル辞書生成とlaunch_prefix対応の隔離fcitx5起動）"
provides:
  - "辞書が無い／壊れている2ケースで実機のローマ字入力・確定表示・確定コミットがブロックされないことを固めたE2E（e2e/test_dict_error_e2e.py、D-90、SC3前半・FR-009検知側の実機検証）"
  - "FR-010（変換処理中のネットワーク非到達）をcargo tree静的監査＋strace動的確認の二段で固めたE2E（e2e/test_no_network.py、D-88）"
  - "「観測できていない」を緑にしない2つの機械的ガード: 静的監査の依存クレート数下限assert、動的確認のsocket(行0件即失敗"
affects: [03-06]

# Actuals (#2632)
actuals:
  tokens: 4041
  tasks: 2
  commits: 2

# Commit ledger (#3968) — measured via git rev-list --count against the base recorded below.
commits: 2
plan_head_before: b0fdc7c0897d0d8705a83732378540dc59e26d7b

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "D-90: 辞書エラー3種別（NotFound/Unreadable/Corrupt）の識別はctest（dict_error_test.cpp）に一任し、E2Eは『入力がブロックされないこと』だけを見る二層の責務分担"
    - "D-88: FR-010の合否をcargo tree静的監査＋strace動的確認の二段にし、strace側は第1引数のアドレスファミリ一致（AF_INET/AF_INET6）で判定。全件陽性（Unixドメイン混入）にならないよう許可リストではなく一致で拾う"
    - "観測成立チェックを必須にする: 静的監査は解析できた依存クレート数の下限assert、動的確認はsocket(行が1件も無ければ即失敗（『通信していない』と『観測できていない』を取り違えない）"

key-files:
  created:
    - e2e/test_dict_error_e2e.py
    - e2e/test_no_network.py
  modified: []

key-decisions:
  - "壊れた辞書ファイルのケースはchmod 0444してから渡した。CR-01のaccess(W_OK)ガードに先に弾かれると『壊れている』ではなく『書き込み可能だからロード拒否』という別経路を測ってしまうため"
  - "静的監査の禁止クレート判定は行頭トークンの集合一致にし、部分文字列一致（serde_jsonがserdeを含む等）による偽陽性を避けた"
  - "strace動的確認はlaunch_prefix経由で配下起動し、-pアタッチは使わなかった（D-88の1項。アタッチは起動直後の通信を取りこぼす）"
  - "FR-010はshared-idゲート（requirements.ready-ids、03-06と共有宣言）で0/1 readyのため、本プランではrequirements.mark-completeを実行しなかった。03-06の完了を待つ"
  - "[Rule 1] strace -f -o <file>のPIDプレフィックスは実機観測（strace 7.2）で`[pid NNNN] `ではなく裸の`NNNN `形式だった。CONTEXT.mdのClaude's Discretionが仮定していた形式と食い違っていたため、両形式を許容する正規表現に修正した"
  - "[Rule 1] launch_prefixで起動したsession.procはstrace自身のプロセスであり、terminate()直後のwait(timeout=10)がタイムアウトすることが実機で発生した（トレース対象fcitx5の終了処理が間に合わない）。conftest.pyの_terminate_processと同じterminate→wait→kill→waitの順に修正して解消した"

requirements-completed: []  # FR-010はshared-idゲート（03-06も宣言、0/1 ready）のため書き戻さず

coverage:
  - id: D1
    description: "マスター辞書が見つからない／壊れている状態でも、隔離fcitx5実機のローマ字入力・Ctrl-J確定表示・確定コミットが平常どおり動き、プロセスも生存する（SC3前半、FR-009の検知側の実機検証。3種別の識別自体はctestが担保済みでE2Eと重複させない）"
    verification:
      - kind: e2e
        ref: "e2e/test_dict_error_e2e.py（pytest test_dict_error_e2e.py -ra）— 2 passed, 0 skipped"
        status: pass
      - kind: unit
        ref: "ctest --test-dir fcitx5-sekka/build -R SekkaDictError — 3 tests passed, 0 tests failed"
        status: pass
    human_judgment: false
  - id: D2
    description: "FR-010（変換処理中に外部サーバーへ通信しない）が静的監査（cargo tree）と動的確認（strace）の二段で確認され、インターネットドメインのソケット生成が1件も観測されない。かつ『観測できている』ことも機械的に確かめられている"
    requirement: "FR-010"
    verification:
      - kind: unit
        ref: "e2e/test_no_network.py#test_libsekkaの依存にネットワーク通信クレートが無い"
        status: pass
      - kind: e2e
        ref: "e2e/test_no_network.py#test_変換処理中にインターネットドメインのソケットが開かれない"
        status: pass
    human_judgment: false

duration: single-session
completed: 2026-09-23
status: complete
---

# Phase 3 Plan 3: 辞書障害の非ブロック確認とFR-010の二段確認 Summary

**辞書が無い／壊れている2ケースで隔離fcitx5実機の入力がブロックされないことを固め（D-90）、FR-010をcargo tree静的監査とstrace動的確認の二段で固めた（D-88）。動的確認では実機観測でstraceのPIDプレフィックス形式がCONTEXT.mdの想定と食い違っていることが判明し修正した**

## Performance

- **Duration:** single-session
- **Tasks:** 2
- **Files modified:** 2（e2e/test_dict_error_e2e.py, e2e/test_no_network.py いずれも新規）

## Accomplishments
- `e2e/test_dict_error_e2e.py`を新設し、マスター辞書が「見つからない」「壊れている（マジックバイト不一致64バイト）」の2ケースで、隔離fcitx5実機のローマ字入力→Ctrl-J確定表示→続く1キーでの確定コミットが平常どおり動き、fcitx5プロセスも生存することを確認した（SC3前半・D-90）
- 3種別の識別自体は`fcitx5-sekka/test/dict_error_test.cpp`のctest（NotFoundPath/UnreadableFile/CorruptHeader）が担保済みであることを再確認し、E2Eでは重複させなかった
- `e2e/test_no_network.py`を新設し、FR-010を静的監査（`cargo tree`の依存グラフに通信クレートが無いことを行頭トークン一致で確認、依存クレート数下限assert付き）と動的確認（`strace -f -e trace=socket,connect`配下でフル辞書変換を行い、インターネットドメインのsocket/connectが1件も無いことをアドレスファミリ一致で確認）の二段で固めた
- 動的確認に「socket(行が1件も無ければ失敗」の観測成立チェックを組み込み、「通信していない」と「観測できていない」を機械的に区別できるようにした
- 実機観測でstraceのPIDプレフィックス形式が`[pid NNNN] `ではなく裸の`NNNN `だったこと、およびstrace自身のプロセスへのterminate()直後waitがタイムアウトしうることを発見し、両方とも修正した（Rule 1、下記）

## Task Commits

Each task was committed atomically:

1. **Task 1: 辞書が無い／壊れている状態でも入力がブロックされないことを実機で確認する（D-90）** - `fea6dd9` (feat)
2. **Task 2: FR-010 — 依存クレートの静的監査とstraceによる動的確認の二段（D-88）** - `f3f3841` (feat)

## Files Created/Modified
- `e2e/test_dict_error_e2e.py` - 辞書無し／壊れの2ケースでSC3前半（入力ブロックなし）を固めるE2E（新規、2本）
- `e2e/test_no_network.py` - FR-010の静的監査＋strace動的確認の二段E2E（新規、2本）

## Decisions Made
- 壊れた辞書ファイルはchmod 0444してから渡した（CR-01のaccess(W_OK)ガードを先に踏まないため）
- 静的監査の禁止クレート判定は行頭トークンの集合一致にし、部分文字列一致による偽陽性（serde_json ⊃ serde）を避けた
- strace動的確認は`launch_prefix`経由の配下起動のみを使い、`-p`アタッチは使わなかった（D-88の1項）
- FR-010はshared-idゲート（03-06と共有宣言、0/1 ready）により本プランでは`requirements.mark-complete`を実行しなかった

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] straceのPIDプレフィックス形式が想定と食い違っていた**
- **Found during:** Task 2（動的確認テストの初回実行）
- **Issue:** `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md`のClaude's Discretionは`[pid NNNN] `プレフィックスを想定していたが、本環境のstrace 7.2で`-f -o <file>`を使うと実際には裸の`NNNN `形式（角括弧なし）だった。想定形式のみを剥がす正規表現では全行が`socket(`で始まらず判定され、「socket(行が1件も無い」の観測成立チェックに引っかかって失敗していた
- **Fix:** `_PID_PREFIX_RE`を`[pid NNNN] `と裸の`NNNN `の両形式を許容する正規表現に修正
- **Files modified:** e2e/test_no_network.py
- **Verification:** `pytest test_no_network.py -ra -q -s`で2本とも緑（socket(行総数2、インターネットドメイン0）
- **Committed in:** `f3f3841`（Task 2コミット）

**2. [Rule 1 - Bug] strace自身のプロセスへのterminate()直後waitがタイムアウトすることがあった**
- **Found during:** Task 2（動的確認テストの初回実行）
- **Issue:** `launch_prefix`で起動した`session.proc`はstrace自身のプロセスであり、`terminate()`直後の`wait(timeout=10)`がタイムアウトした（トレース対象fcitx5の終了処理がSIGTERM直後には間に合わないため）。テストが`TimeoutExpired`で失敗していた
- **Fix:** `e2e/conftest.py`の`_terminate_process`と同じ`terminate()→wait(timeout=10)→(タイムアウト時)kill()→wait()`の順に修正
- **Files modified:** e2e/test_no_network.py
- **Verification:** 修正後、動的確認テストが安定して緑になることを2回の実行で確認
- **Committed in:** `f3f3841`（Task 2コミット）

---

**Total deviations:** 2 auto-fixed（いずれもRule 1: 実機観測で判明したバグ修正）
**Impact on plan:** どちらも「観測が正しく成立すること」自体に関わる修正であり、テストの合否判定意図（インターネットドメイン通信の非検出、および観測成立チェック）を実際に機能させるために必要だった。スコープ外の変更は無い。

## Issues Encountered
None（上記2件はDeviations from Planに記載済み）

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `e2e/test_dict_error_e2e.py`（D-90）と`e2e/test_no_network.py`（D-88）が揃い、SC3前半・FR-010の実機検証が完了した
- FR-010のCompleteへの書き戻しは03-06の完了後にshared-idゲートが自動で許可する
- FR-009は本プランで実質的に検証済み（検知側・SC3前半）だが、frontmatterには意図的に宣言していない。Phase 5（notifications連携）完了までREQUIREMENTS.mdでは`Pending`が正である（`.planning/REQUIREMENTS.md`「Note on FR-009」参照）
- 03-06（FR-005/FR-010/FR-011/FR-015の集約）が本プランの2ファイルを参照できる状態になった

---
*Phase: 03-dictionary-fuzzy-search*
*Completed: 2026-09-23*

## Self-Check: PASSED

- FOUND: e2e/test_dict_error_e2e.py
- FOUND: e2e/test_no_network.py
- FOUND commit: fea6dd9
- FOUND commit: f3f3841
