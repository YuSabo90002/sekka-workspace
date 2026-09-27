# Phase 8: 候補順位の再設計 - Pattern Map

**Mapped:** 2026-09-27
**Files analyzed:** 5（変更2 + 新規2 + ドキュメント1）
**Analogs found:** 5 / 5（全件、変更対象自身か直接の姉妹ファイルが analog）

このフェーズはリファクタリング（既存2関数の比較順・マージ規則の入れ替え）であり、新規モジュールを持たない。したがって「analog」は他ファイルではなく、変更対象自身の現行実装（置き換え前のコード）と、直接の姉妹ファイル（同じ形式のテスト・フィクスチャ）である。CONTEXT.md/RESEARCH.md がすでに該当箇所を行番号付きで直読済みのため、以下はその引用を PATTERNS.md の形式に整理したもの。

## File Classification

| 変更・新規ファイル | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/candidate.rs`（`sort_candidates` 関数） | utility（比較関数） | transform | 同ファイルの現行実装（`sort_candidates` 自身、107-127行） | exact（自己置換） |
| `libsekka/src/context.rs`（`merge_candidate` 関数） | service（重複マージ） | CRUD（畳み込み） | 同ファイルの現行実装（`merge_candidate` 自身、96-113行） | exact（自己置換） |
| `libsekka/src/candidate.rs`（新規回帰テスト3〜4本） | test | transform | 同ファイル既存テスト群（721-817行、8個のソート関連テスト） | exact |
| `libsekka/src/context.rs`（新規 context レベルテスト1本） | test | event-driven（学習→確定→再検索） | 同ファイル既存学習テスト（`branches_2_and_5_...`、`branch_6_...`、3200行付近） | exact |
| `e2e/test_candidate_ranking.py`（新規、D-149） | test | request-response（IPC） | `e2e/test_learning_persistence.py` | exact |
| `e2e/fixtures/ato-moto-dict.skk`（新規、D-149） | config（辞書フィクスチャ） | file-I/O | `e2e/fixtures/learning-dict.skk` | exact |

## Pattern Assignments

### `libsekka/src/candidate.rs` の `sort_candidates`（utility, transform）

**Analog:** 同関数の現行実装（`candidate.rs:107-127`）— これを書き換える。

**現行コード（置き換え対象、D-96 由来）:**
```rust
// Source: libsekka/src/candidate.rs:107-127
/// Sorting follows this priority (D-07 / D-96):
/// 1. group rank (ascending)
/// 2. selection frequency (descending) - only effective within a group
/// 3. tier (ascending) - exact match/JW=1.0 (0) -> SymSpell (1) -> JW<1.0 (2).
/// 4. similarity score (descending)
pub fn sort_candidates(candidates: &mut [Candidate], mode: ConversionMode) {
    candidates.sort_by(|a, b| {
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
            .then_with(|| {
                b.score.partial_cmp(&a.score).unwrap_or(std::cmp::Ordering::Equal)
            })
    });
}
```

**新実装パターン（D-144、`then_with` 連鎖に1段だけ挿入。既存の `sort_by`/`then_with` 慣用句はそのまま維持）:**
```rust
// D-144: 「段」(tier==0 か否かの2値) を group_rank の直後・frequency の直前に挿入
fn tier_group(tier: u8) -> u8 {
    if tier == 0 { 0 } else { 1 }
}

pub fn sort_candidates(candidates: &mut [Candidate], mode: ConversionMode) {
    candidates.sort_by(|a, b| {
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| tier_group(a.tier).cmp(&tier_group(b.tier))) // D-144で追加
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
            .then_with(|| {
                b.score.partial_cmp(&a.score).unwrap_or(std::cmp::Ordering::Equal)
            })
    });
}
```

**注意（Pitfall 3 / D-146）:** 段の比較は `tier` の3値比較（`a.tier.cmp(&b.tier)`）をコピーしてはいけない。`(a.tier != 0)` のような2値に変換すること。3値比較のままだと tier1 が常に tier2 より段の中で先に来て、学習済み tier2 が未学習 tier1 に勝てなくなる（D-146 破壊）。

**ドキュメントコメント更新（D-152、機械的に4箇所）:**
1. `Candidate::tier` のdocコメント（`candidate.rs:58-65`）
2. `sort_candidates` 関数のdocコメント（`candidate.rs:107-115`、上記）
3. `a_lower_tier_wins_and_is_compared_between_frequency_and_score` のインラインコメント（`candidate.rs:722-724`）
4. `with_equal_tiers_descending_score_still_applies` のインラインコメント（`candidate.rs:753`）

いずれも「D-96 の frequency > tier を D-144 が置き換えた」という履歴が追える文言にする（D-96 の記述を削除せず、置き換えの経緯を残す）。

---

### `libsekka/src/context.rs` の `merge_candidate`（service, CRUD畳み込み）

**Analog:** 同関数の現行実装（`context.rs:96-113`）。

**現行コード:**
```rust
// Source: libsekka/src/context.rs:96-113
fn merge_candidate(
    all: &mut Vec<Candidate>,
    seen: &mut HashMap<String, usize>,
    candidate: Candidate,
) {
    if let Some(&index) = seen.get(&candidate.display) {
        let existing = &mut all[index];
        if candidate.frequency > existing.frequency {
            existing.frequency = candidate.frequency;
        }
        if candidate.score > existing.score {
            existing.score = candidate.score;
        }
        // tier は現状ここで更新されない
    } else {
        seen.insert(candidate.display.clone(), all.len());
        all.push(candidate);
    }
}
```

**新実装パターン（D-147。既存の if-max 畳み込みの型に1行追加するだけ）:**
```rust
if candidate.tier < existing.tier {
    existing.tier = candidate.tier;
}
```
呼び出し順序保証（`lookup_dictionary` は tier0→1→2 の順に呼ぶ、`context.rs:947-1094`）により現状この分岐は実行されない。防御的な明示化として追加するか、`debug_assert!(candidate.tier >= existing.tier, ...)` で到達しない経路として固めるかは Claude's Discretion（RESEARCH.md Pattern 2 に両案あり）。

**マージ規則のスコープ変更（D-147 の本体、`merge_candidate` 呼び出し側 `lookup_dictionary` は変更不要）:** 「頻度は同じ段から来たものだけ畳む」という規則は、`merge_candidate` 単体のロジックではなく、**呼び出し側で段が異なる候補には別の `seen` キーを使う**か、`merge_candidate` 内で段の同値性を先にチェックしてから frequency の max 畳みをする形で実装する（具体的な分岐の書き方は Claude's Discretion。RESEARCH.md はこの点を明示的なコード例で示していない — プランナー/実装者が `tier_group` ヘルパーを再利用して判定することを想定）。

**ドキュメントコメント更新（D-152）:** `merge_candidate` のdocコメント（フィールドごとのマージ規則）に D-147 を反映。

---

### `libsekka/src/candidate.rs` 新規回帰テスト（test, transform）

**Analog:** 既存の8個のソート関連テスト（`candidate.rs:444-817`）、特に:
```rust
// Source: libsekka/src/candidate.rs:721-748（型のanalog）
// a_lower_tier_wins_and_is_compared_between_frequency_and_score
```
既存テストは `Candidate` のビルダー（`with_frequency`/`with_score`/`with_tier` 等、既存コードで使われている構築パターン）で候補を組み立て、`sort_candidates` を呼んで結果順序を assert する型。新規テストもこの型をそのまま複製する。

**追加すべき新規テスト（RESEARCH.md Open Items Resolved 節3で列挙済み）:**
- (a) tier1にfrequency>0、tier0にfrequency=0 を与え、tier0が勝つことを確認（RANK-01の核）
- (b) 学習済みtier2が未学習tier1に勝つ（D-146）
- (c) `merge_candidate` のtier min畳み単体テスト（Pitfall 2）

---

### `libsekka/src/context.rs` 新規 context レベルテスト（test, event-driven）

**Analog:** `context.rs` 内の既存学習テスト群（`branches_2_and_5_...`、`branch_6_...`、3200行付近）と `commit_then_reselect` ヘルパー（1269行付近）。

**型:** `MockDictionary` + 一時ディレクトリの `UserDict` を組み立て、`commit_then_reselect` 相当のヘルパーで確定・学習操作を行い、その後の候補列先頭を assert する。新規テストは `Moto`→元 を確定・記録したあと `Ato` の第1候補が 後、`Moto` の第1候補が 元 のままであることを確認する（D-148）。

---

### `e2e/test_candidate_ranking.py`（新規, request-response IPC）

**Analog:** `e2e/test_learning_persistence.py`（全体、特に70-138行のヘルパー関数）。

**Imports/ヘルパー再利用パターン（既存ファイルを変更しない前提のため、コピー推奨）:**
```python
# Source: e2e/test_learning_persistence.py:70-119（このセッションでRead済み、逐語）
def _学習を1回記録する(conn, addr, queue, romaji: str, 語: str) -> None:
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    assert 語 in candidates, f"{語} が候補列に無い: {candidates}"
    target_index = candidates.index(語)
    steps = 0
    while cursor != target_index and steps <= len(candidates):
        assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
        sig = drain_until(conn, queue, "UpdateClientSideUI")
        candidates, cursor = candidates_from_client_side_ui(sig)
        queue.clear()
        steps += 1
    assert cursor == target_index
    assert process_key(conn, addr, KEYSYM["Return"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()
    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (語,)
    queue.clear()
```
新規テストは `_学習を1回記録する(conn, addr, queue, "Moto", "元")` を1回呼び、続けて第1候補読み取りヘルパー（同ファイルの `_第1候補を読む` 相当、既存関数を流用またはコピー）で `Ato` の第1候補が `後` になることを確認する。**既存ファイル自体は変更しない**（D-149、D-89止まる条件①回避）ため、新規ファイルへヘルパーをコピーするか `from test_learning_persistence import _学習を1回記録する` の形にする（コピーの方が安全、と RESEARCH.md が明記）。

**フィクスチャのビルド型:** `e2e/conftest.py` の `learning_dict_db` フィクスチャ（383行付近）と同じ型で、`ato-moto-dict.skk` から一時 sled DB を作る（`sekka-dict-tool convert` 経由）。

---

### `e2e/fixtures/ato-moto-dict.skk`（新規, file-I/O config）

**Analog:** `e2e/fixtures/learning-dict.skk`（既存、同形式）。

**形式（RESEARCH.mdで実測済みの具体例。もと は学習前に元が先頭に来ないよう並べる、D-149/Pitfall 4）:**
```
あと /後/跡/
もと /基/元/
```
SKK形式で、UTF-8。既存 `mini-dict.skk`/`learning-dict.skk` には手を入れない。`file` コマンドで "Unicode text, UTF-8 text" であることを確認済み（RESEARCH.md実測）。

---

## Shared Patterns

### 比較関数の `then_with` 連鎖
**Source:** `libsekka/src/candidate.rs:116-127`（現行 `sort_candidates` 本体）
**Apply to:** `sort_candidates` の書き換えのみ。既存の `sort_by` + `then_with` の連鎖構造は変えず、1段挿入するだけ。

### if-max 畳み込みパターン
**Source:** `libsekka/src/context.rs:96-113`（現行 `merge_candidate` 本体）
**Apply to:** `merge_candidate` の tier min 畳み込み追加。既存の `if candidate.X > existing.X { existing.X = candidate.X; }` という型をそのまま `<` に変えて tier に適用する。

### 呼び出し順序の暗黙保証
**Source:** `libsekka/src/context.rs:947-1094`（`lookup_dictionary` の逐次呼び出し、tier0→1→2）
**Apply to:** `merge_candidate` のtier min畳みが「実際には発火しない防御コード」になる理由の説明。この保証が崩れた場合を検知するテスト（Pitfall 2）を書くときの前提として使う。

### E2E学習操作ヘルパーの型
**Source:** `e2e/test_learning_persistence.py:70-119`
**Apply to:** 新規 `e2e/test_candidate_ranking.py` のテスト本体全体。

### ドキュメントコメントの履歴保持パターン
**Source:** `libsekka/src/candidate.rs:58-65`（`Candidate::tier` のdocコメント）、`libsekka/src/candidate.rs:107-115`（`sort_candidates` のdocコメント）
**Apply to:** D-152が要求する4箇所すべて。「旧決定（D-96）→新決定（D-144〜D-147）」という置き換えの経緯を一文で残す書き方をテンプレートとして流用する。

## No Analog Found

なし。本フェーズは既存2関数の内部ロジック変更と、既存テスト/E2Eフィクスチャの直接の姉妹ファイル追加に閉じており、プロジェクト内に前例の無いファイル種別は発生しない。

## Metadata

**Analog search scope:** `libsekka/src/candidate.rs`, `libsekka/src/context.rs`, `libsekka/examples/inspect-candidates.rs`, `e2e/test_learning_persistence.py`, `e2e/fixtures/learning-dict.skk`, `e2e/conftest.py`（全てCONTEXT.md/RESEARCH.mdがこのセッション中に直読済みの範囲を引用。追加のGlob/Grep探索は不要と判断——変更対象自身が最良のanalogであるため）
**Files scanned:** 6（`git ls-files` で全てtracked source であることを確認済み）
**Pattern extraction date:** 2026-09-27
