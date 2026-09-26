---
id: record-selection-lost-update
created: 2026-09-22
source: code-review-01.4
severity: major
status: completed
suggested_phase: 4
origin: "01.4-REVIEW.md WR-02（01.2-REVIEW.md WR-02 の再確認・未解消）"
related_threat: "01.4-SECURITY.md T-01.4-02 / R-01.4-01"
completed: 2026-09-26
---

# `UserDict::record_selection` が排他制御のない read-modify-write で頻度を取りこぼす

## 問題

`libsekka/src/dictionary/user_dict.rs:105-125`。

```rust
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let mut entries = self.load_entries(reading)?;   // ← read
    ... entry.frequency += 1 ...                     // ← modify
    self.store_entries(reading, &entries)?;          // ← write
}
```

read → modify → write が**アトミックでない**。同じ読みに対して2つの
`SekkaContext` がほぼ同時に記録すると、後の `store_entries` が先の加算を
含まないエントリ列で丸ごと上書きし、**加算が1回分失われる**（lost update）。

## なぜ契約違反か

`Dictionary` トレイトの doc コメント（`libsekka/src/dictionary/mod.rs:135-143`）は
こう明言している:

> `&self`なのは、sledの内部可変性を使って`Vec<Arc<dyn Dictionary>>`の
> 共有のまま呼べるようにするため。

sled の `Db` が `Send + Sync` であることは**メモリ安全性**を保証するが、
load-modify-store の**アトミック性は保証しない**。ドキュメントが約束している
「共有のまま呼べる」は、実装が満たしていない。

## Phase 01.4 の脅威受理との関係（重要）

`01.4-SECURITY.md` は `T-01.4-02`（複数 `SekkaContext` による並行書き込み）を
`R-01.4-01` として accept したが、その受理根拠は「sled 0.34.7 の `Db` は
`Send + Sync`」であり、**メモリ安全性にしか答えていない**。本 todo が指摘する
lost update は別レイヤの問題で、受理根拠はこれをカバーしていない。
`01.4-SECURITY.md` 側は 2026-09-22 に受理根拠を訂正済み（本 todo を参照）。

## 踏む条件

複数の入力コンテキスト（複数ウィンドウ・複数アプリ）で同じ読みをほぼ同時に
確定する場合。学習頻度が1回分ずれるだけで機能は壊れないため severity は major
に留める。ただし**現状は学習がプロセス終了で消える**（`sekka_context_save_dictionaries()`
が未実装スタブ、D-42）ため、実害が観測できるのは永続化が入る Phase 4 以降。

## 直し方の方針

- sled の `Tree::fetch_and_update`（compare-and-swap ベースのリトライ）で
  read-modify-write を1つの原子操作にまとめる、または
- `UserDict` 内部に読み単位のロックを持つ

前者が sled の想定した使い方で、`&self` のまま実現できるためトレイトの
doc コメントの主張とも整合する。**Phase 4（ユーザー辞書・学習機能検証）で
永続化を実装する際に併せて直すのが自然。**
