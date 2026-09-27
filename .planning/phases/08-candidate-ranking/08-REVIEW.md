---
phase: 08-candidate-ranking
reviewed: 2026-09-27T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - e2e/conftest.py
  - e2e/fixtures/ranking-dict.skk
  - e2e/test_candidate_ranking.py
  - libsekka/src/candidate.rs
  - libsekka/src/context.rs
findings:
  critical: 0
  warning: 3
  info: 1
  total: 4
status: issues_found
---

# Phase 08: Code Review Report

**Reviewed:** 2026-09-27T00:00:00Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

対象は D-144（`sort_candidates` への段（match stage）比較の挿入）と D-147（`merge_candidate` の段ごとの頻度折り畳み）、およびそれらを固定する新規テスト・E2E一式（`ranking-dict.skk` / `test_candidate_ranking.py` / `conftest.py` の `ranking_dict_db`）。

`libsekka/src/candidate.rs` の `match_stage` / `sort_candidates` と `libsekka/src/context.rs` の `merge_candidate` の実装を、diff に追加された全ユニットテスト（`an_unlearned_exact_match_outranks_learned_fuzzy_candidates` 系列、`merge_candidate_*` 系列）に対して手動でトレースしたが、比較の優先順位（group_rank → 段 → frequency → tier → score）と `merge_candidate` の段クロス時の頻度・tier 折り畳みロジックは、テストが主張する仕様と矛盾なく実装されている。E2E（`test_candidate_ranking.py`）も、`ranking-dict.skk`（あと/もと、編集距離1、SymSpell 無条件収録・`MIN_INDEX_ROMAN_LEN=2` を超える）を前提に、RANK-01/RANK-02/D-145 の主張が実装と整合していることを確認した。ランキングアルゴリズム自体に致命的なロジック不具合は見つからなかった。

一方で、同じ diff の中でドキュメントコメントが自己矛盾している箇所（D-96 の挙動を逆に記述）、`merge_candidate` の段クロス防御分岐で `learn_pair` の正しさがテストで検証されないまま残っている点、E2E ヘルパー関数が既存ファイルからほぼ丸ごとコピーされている重複を検出した。いずれも即座に誤動作を起こすものではないが、将来の保守性・正確性のリスクとして記録する。

## Warnings

### WR-01: `context.rs` の D-96 の記述が `candidate.rs` の記述と矛盾している（同一 diff 内の自己矛盾）

**File:** `libsekka/src/context.rs:937`
**Issue:** `lookup_dictionary` の "Order:" 節に追加された一文が、D-96 時代の比較順を「frequency after tier」（tier の後に frequency を比較していた）と記述しているが、これは事実と逆である。同じ diff の `libsekka/src/candidate.rs:757`（および `:790`、旧 docstring の "Placing it after frequency keeps the existing behaviour" の記述）は一貫して D-96 は「frequency **before** tier」（tier より先に frequency を比較していた）だったとしている。`sort_candidates` の実際の実装（diff前）も `frequency.cmp` が `tier.cmp` より先に呼ばれていた（`.then_with(|| b.frequency.cmp(&a.frequency)).then_with(|| a.tier.cmp(&b.tier))`）ことからも、`candidate.rs` 側の記述が正しく、`context.rs:937` の記述が誤りだと判断できる。この一文だけを読んだ将来の保守者が、D-144 が何を置き換えたのかを逆に理解する恐れがある。
**Fix:**
```rust
/// (D-144/D-146, replacing D-96's "frequency before tier"). The push order here only
```
「frequency after tier」を「frequency before tier」に訂正する。

### WR-02: `merge_candidate` の段クロス防御分岐（fuzzy 到着後に exact 到着）で `learn_pair` の正しさが未検証

**File:** `libsekka/src/context.rs:107-140`（実装）、`libsekka/src/context.rs:2265-2313`（対応テスト `merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one`）
**Issue:** D-147 で `merge_candidate` は「fuzzy 重複が先に到着し、後から同じ表示文字列の exact match が到着する」という、現在の `lookup_dictionary` の push 順（tier 0 → 1 → 2）では到達しない防御的な分岐を持つ。この分岐は `frequency` と `tier` を正しく「exact match 自身の値」へ上書きする（テストで検証済み）が、`learn_pair` はどちらの分岐でも一切触られず、常に「最初に到着した候補（＝この防御分岐では fuzzy 側）の `learn_pair`」が残る。

その結果、この分岐が実際に到達した場合（例えば将来 `lookup_dictionary` の push 順が変わった場合）、最終的に tier=0（完全一致扱い）としてユーザーに提示される候補が、実際には無関係な別の読み（fuzzy 側の reading）に紐付いた `learn_pair` を持ったままになる。この候補が確定されると、`flush_last_commit` は `learn_pair` の読みでユーザー辞書に学習を記録するため（`context.rs:412-431`）、誤った読みキーの下に頻度が記録されてしまう。

該当テスト `merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` は `tier` / `frequency` / `score` のみを assert しており、`learn_pair` については何も確認していない（`merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match` の方は exact が先に到着するケースなので、`learn_pair` が正しいままなのは「最初から exact 側だったから」であり、段クロスの防御分岐そのものの `learn_pair` 挙動は検証されていない）。ドキュメント（`context.rs:95-106`）は「`learn_pair` は first-wins であることは意図的な非対称性」と説明しているが、その説明はあくまで「通常の到着順（exact が先）」を前提にしたものであり、この防御分岐が実際に到達するケースまで想定した記述にはなっていない。

現状は push 順が固定（exact→symspell→JW）なのでこの分岐は到達せず、実害はない。しかし「`merge_candidate` はこの push 順に依存せず正しい結果を出す」ことを謳って書かれた防御分岐であるにもかかわらず、`learn_pair` だけがその主張から漏れている点は、テストでも文書でも明示されていない設計上の穴である。
**Fix:** 少なくとも、既存テストに `learn_pair` の assert を追加し、現状の「fuzzy 側の reading が残る」という挙動を意図した仕様として明示する（または、この分岐でも `learn_pair` を candidate（＝ exact 側）に差し替えるよう実装を直し、`tier`/`frequency` と同じ「exact 側の値を優先する」という一貫性を持たせる）。少なくとも `context.rs:95-106` のコメントに「この first-wins ルールは、tier/frequency のような段クロス補正の対象ではない」旨を明記し、読者が誤解しないようにする。

### WR-03: E2E ヘルパー関数の丸ごと重複（DRY違反）

**File:** `e2e/test_candidate_ranking.py:88-108`（`_第1候補を読む`）、`e2e/test_candidate_ranking.py:39-85`（`_学習を1回記録して候補列を返す`）
**Issue:** `_第1候補を読む` は `e2e/test_learning_persistence.py` の同名関数（`e2e/test_learning_persistence.py:103-121` 付近）とロジックが一字一句同一（コメントも含めほぼ完全に一致）。`_学習を1回記録して候補列を返す` も、同ファイルの `_学習を1回記録する`（`e2e/test_learning_persistence.py:70-101`）とほぼ同一で、差分は「学習前の候補列を返り値として持ち帰る」1点のみ。ファイルの docstring 自体が「あちらの関数は import も変更もしない（D-149）」と明記しており、これは意図的な決定ではあるが、結果として DBus のやり取りパターン（`send_text` → Ctrl-J → Ctrl-J → カーソル移動ループ → Return → Escape → CommitString assert）が2ファイルに独立して複製されている。将来この送信列や `drain_all`/`drain_until` の使い方に不具合修正や仕様変更が入った場合、両ファイルを同時に直さない限り整合性が崩れる（実際に事故がなくても、保守コストとテスト間の drift リスクは残る）。
**Fix:** 完全一致している `_第1候補を読む` だけでも `dbus_helpers.py`（共有モジュール）へ切り出し、両テストファイルからそれをインポートする形にするのが望ましい。差分がある2関数（学習系）についても、共通部分（候補位置までカーソルを進めるループ、Return→Escape→CommitString の確定シーケンス）を共有ヘルパーとして抽出し、返り値の違いだけをファイル固有のラッパーに残す形にすると重複を大幅に減らせる。D-149 が「既存ファイルを変更しない」ことを制約にしているなら、少なくとも新規の共有ヘルパー追加は既存ファイルの変更にはあたらないため、この制約と両立できる。

## Info

### IN-01: 候補選択ループの境界が緩い（`steps <= len(candidates)`）

**File:** `e2e/test_candidate_ranking.py:63`
**Issue:** `while cursor != target_index and steps <= len(candidates):` は `e2e/test_learning_persistence.py:82`（既存の `_学習を1回記録する`）からそのままコピーされたロジックで、本来の意図（候補数を超えて回さない）に対して `<=` が1回分余分にループを許してしまうオフバイワン。次の行で `assert cursor == target_index` があるため誤検出には繋がらないが、意図（`候補数`以内で到達すべき）を厳密に表すなら `<` にすべき。今回の diff で新規に持ち込まれたものではなく、既存パターンの複製なので優先度は低い。
**Fix:** `steps < len(candidates)` に統一する（両ファイルとも）。

---

_Reviewed: 2026-09-27T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
