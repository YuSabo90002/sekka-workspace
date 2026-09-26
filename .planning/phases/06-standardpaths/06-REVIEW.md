---
phase: 06-standardpaths
reviewed: 2026-09-27T00:00:00Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - fcitx5-sekka/src/sekkadictpath.cpp
  - fcitx5-sekka/src/sekkadictpath.h
  - fcitx5-sekka/test/sekkadictpath_test.cpp
findings:
  critical: 0
  warning: 1
  info: 1
  total: 2
status: issues_found
---

# Phase 06: Code Review Report

**Reviewed:** 2026-09-27T00:00:00Z
**Depth:** standard
**Files Reviewed:** 3
**Status:** issues_found

## Summary

これは `17052a1`（前回の 06-REVIEW.md 作成コミット）以降の差分に対する増分レビュー。対象は 06-05 ギャップクローズプラン（06-05-PLAN.md / 06-05-SUMMARY.md）が `resolveMasterDictionaryCandidates()` に加えた変更のみで、`walkDictionaryCandidates()` 本体・`sekka.cpp` は 06-05-SUMMARY.md の主張どおり1文字も変わっていないことを確認した（`buildMasterDictionaryNotices` / `summarizeSearchLocations` / `dictionaryNoticeDedupKey` / `defaultUserDictionaryPath` も無変更）。

**前回 CR-01 の解消状況: 解消済みと判断する。** 前回指摘した「`sp.locateAll()` が成功した後に `sp.directories()` が例外を投げると、既に見つかった候補ごと握りつぶされる」バグは、`resolveMasterDictionaryCandidates()` を locate 側（1つ目の `try`/`catch`、失敗で即 `return`）と searched 列挙側（2つ目の独立した `try`/`catch`、失敗は `result.searched.clear()` のみで `result.candidates` には触れない）の2つの例外境界に分離することで修正されている（`sekkadictpath.cpp:34-67`）。前回の Fix 案どおりの構造であり、`locateAll()` 成功後に `directories()` 側だけが失敗するケースを故障注入テスト `SearchLocationListingFailureKeepsLocatedCandidates`（`resolved.candidates.size()` が1件のまま保持されることを検証）で直接固定している。加えて「分離の反対側」（locate 自体の失敗時に列挙側が二重に走らないこと、`providerCalls == 1` で確認）を `LocateFailureSkipsSearchLocationListing` が、部分失敗後も CR-01 の書き込み可否ガードと D-127 の「見つからない」要約通知が引き続き効くことを `SearchLocationListingFailureStillRefusesWritableAndNotifies` が固定している。3本とも実装のロジックを正しく検証しており、既存22本を含め25本すべて緑という記述（06-05-SUMMARY.md）と実装内容は整合している。今回の再レビューでこの3件のテストに新たなバグは見つからなかった。

この増分差分自体に新規の Critical/Warning は見当たらなかった。ただし、前回指摘のうち今回のスコープ3ファイルに存在するもの（WR-01 の TOCTOU、IN-03 のフィールド命名）は、06-05-SUMMARY.md 自身が明記しているとおり「ユーザーの指示により本プランでは着手していない」ため、依然としてオープンとして持ち越す。`sekka.cpp` にあった IN-01（未使用 `#include <unistd.h>`）と IN-02（`notifyTexts`/`logTexts` の二重構築）は今回のレビュー対象ファイルリストに `sekka.cpp` が含まれていないためスコープ外とし、`17052a1` 時点の 06-REVIEW.md の git 履歴を参照する扱いとする。

## Warnings

### WR-01: 複数候補化に伴い CR-01 の書き込み可否チェックの TOCTOU ギャップが露出する面が広がった（前回から持ち越し・未対応）

**File:** `fcitx5-sekka/src/sekkadictpath.cpp:91-114`
**Issue:** `walkDictionaryCandidates()` は各候補に対して `::access(candidate.c_str(), W_OK) == 0` を確認し、書き込み可能ならロード自体を拒否する（SIGBUS 対策）。しかしこの判定はパス名に対する一回限りのチェックであり、直後の `tryLoad(candidate)`（内部で open+mmap する）とはアトミックではない。`access()` と実際の open/mmap の間に対象パスの実体が差し替えられれば古典的な TOCTOU（CWE-367）になる。06 フェーズで検索候補すべて（ユーザーディレクトリ、`XDG_DATA_DIRS` の各プレフィックス、ビルトイン pkgdatadir）に同じチェックが適用されるようになり、ユーザーが書き込み可能なディレクトリ配下が新たに探索対象へ加わったことで、この TOCTOU が有効な攻撃面としてより広く露出している。06-05 プランはこの関数自体（`walkDictionaryCandidates`）を意図的に1文字も変更していない（06-05-SUMMARY.md 確認済み）ため、この指摘は現在もそのまま有効。
**Fix:** 少なくとも、`tryLoad` 側で実ファイルを open した後の fd に対して `fstat` でオーナー/パーミッションを再検証する（パス名ではなく fd に対する判定に切り替える）ことを検討する。難しければ、この既知の制約をコード内コメントで「検索候補全体に拡大された」旨を明記し、将来のセキュリティレビューで見落とされないようにする。

## Info

### IN-03: `DictionaryErrorNotice::path` フィールドが D-127 の集約通知では「複数パスのカンマ区切り要約文字列」を保持しており名前と実体が食い違う（前回から持ち越し・未対応）

**File:** `fcitx5-sekka/src/sekkadictpath.cpp:219-222`, `fcitx5-sekka/src/sekkadictpath.h:172-179`
**Issue:** 通常の候補失敗通知では `path` は実際の1ファイルパスだが、D-127 の「探索場所に見つからない」集約通知だけは `path` に `summarizeSearchLocations(...)` の返す "u, p1, ... (+N)" 形式の要約文字列が入る。ヘッダのコメントは「dedup key の前半としてのみ使う」と説明しており実害はないが、フィールド名だけを見ると1パスだと誤解しやすい。この構造体自体は無変更のため指摘は継続。
**Fix:** `DictionaryErrorNotice` に `dedupKeyPart`（または `path_or_summary`）のような、実体を表す名前を付けるか、コメントをフィールド直上により目立つ形で残す。

## 今回のスコープ外（`17052a1` 時点の履歴を参照）

- IN-01（`fcitx5-sekka/src/sekka.cpp:28` の未使用 `#include <unistd.h>`）
- IN-02（`fcitx5-sekka/src/sekka.cpp:504-528` の `notifyTexts`/`logTexts` 二重構築）

いずれも `sekka.cpp` に対する指摘であり、今回の `files` スコープ（`sekkadictpath.cpp`/`.h`/`sekkadictpath_test.cpp`）には含まれない。06-05 プランもこのファイルには触れていない（06-05-SUMMARY.md の diff 確認記述と一致）。詳細は `git show 17052a17ca91b0913f8cb0ea5fbef17e61f74eb7:.planning/phases/06-standardpaths/06-REVIEW.md` を参照。

---

_Reviewed: 2026-09-27T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
