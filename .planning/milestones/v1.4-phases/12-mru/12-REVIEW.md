---
phase: 12-mru
reviewed: 2026-10-03T00:00:00Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - e2e/test_candidate_ranking.py
  - e2e/test_learning_persistence.py
  - e2e/test_mru_learning.py
  - e2e/test_user_dict_default_path.py
  - e2e/test_word_registration.py
  - libsekka/README.en.md
  - libsekka/README.md
  - libsekka/bin/sekka-dict-tool.rs
  - libsekka/examples/inspect-candidates.rs
  - libsekka/examples/make-legacy-user-dict.rs
  - libsekka/src/candidate.rs
  - libsekka/src/context.rs
  - libsekka/src/dictionary/mod.rs
  - libsekka/src/dictionary/user_dict.rs
  - specs/001-fcitx5-sekka-impl/data-model.md
  - specs/001-fcitx5-sekka-impl/spec.md
findings:
  critical: 0
  warning: 2
  info: 5
  total: 7
status: issues_found
---

# Phase 12: コードレビュー報告

**Reviewed:** 2026-10-03
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

Phase 12（頻度カウントから MRU への切り替え）の変更を、`diff_base` 以降の差分を中心に、呼び出し先
（`update_entries_atomically`、`flush_last_commit`、`finish_registration`、`dict_format` の値ブロブ）まで
たどって確認した。`cargo test --offline` は全件緑（lib 422 件通過・1 件は計測用の `#[ignore]`、
`sekka-dict-tool` 21 件通過）。

実装の中心である移行ロジックは、設計決定どおりに働いている。

- `plan_migration` は、旧エントリを frequency 昇順・読みのバイト列・保存位置の降順の順に 1 から採番する。
  同じ読みの中で、v1.3 の `lookup`（安定ソート）の並びを逆転させない。
- 旧エントリが 1 件も無いときは何も書かない。`Batch` は 1 回で、`flush` まで行ってから `Self` を返す。
- 並行記録のテスト（別語 × 8 スレッドで 8 件・一意・最大 800、同一語で 800）は決定的で、不安定な要素は無い。
- `next_seq` はクロージャの外で 1 回だけ採番し、クロージャは `max` を取る。CAS の再実行で番号を消費しない。
- `record_registration` の撤去漏れ、`frequency` の残骸（コード上）、C ABI への影響は見つからなかった。

BLOCKER は無い。残る問題は、移行を支える `open` の堅牢性（読み取りエラーの握りつぶし）と、
`open_with(path, false)` が公開 API として書き込み可能なハンドルを返す点の 2 件の WARNING と、
保守性・テストの精度に関する 5 件の INFO である。

## Warnings

### WR-01: `open` の全件走査が sled の読み取りエラーを黙って捨て、移行の `base` と書き込み対象を不完全にする

**File:** `libsekka/src/dictionary/user_dict.rs:199`
**Issue:** `for (key, value) in db.iter().flatten()` は `Err` の要素を黙って飛ばす。この走査は Phase 12 から、
(a) `base`（採番の開始点＝既存の最大 `last_selected`）の再構成と、(b) 移行対象の収集の両方を担う。
走査中に I/O エラーや破損で一部のキーが読めないと、そのキーの `last_selected` が `base` に入らない。
すると移行が `base` より小さい番号から振られ、読めなかった行に残る大きい番号より下に並ぶ。
同様に、`record_selection` の再開後の採番が既存の番号と衝突する。
`.flatten()` 自体は Phase 12 より前からあったが、このときは索引の構築にしか使われておらず、
取りこぼしても順位に影響しなかった。今回、順位と書き込みの正しさがこの走査の完全性に依存するようになった。
キーが UTF-8 でない、値が JSON でない、という「意図して飛ばす」ケースと、sled が `Err` を返す
「飛ばしてはいけない」ケースが、同じ `continue` / `flatten` で区別されていない。
**Fix:** sled の `Err` は `open` から `DictError::BackendError` で返し、意図して飛ばす 2 ケースだけを `continue` にする。

```rust
for item in db.iter() {
    let (key, value) = item.map_err(DictError::BackendError)?;
    let Ok(reading) = std::str::from_utf8(&key) else { continue };
    // ...以下は現行どおり
}
```

`migrate == false`（`dump`）でも、読めない行を黙って欠かさず、既存の「ロックされている／開けない」の
経路と同じ形で失敗させるほうが `dump` の出力としても安全である。

### WR-02: 公開 API の `open_with(path, false)` が書き込み可能な `UserDict` を返し、「書いてはいけない」は doc コメントだけで守られている

**File:** `libsekka/src/dictionary/user_dict.rs:159-191`
**Issue:** `open_with(path, false)` は `dump` 専用の読み取り入口として作られているが、戻り値は通常の
`UserDict` で、`record_selection`・`save` を呼べる。doc コメントは「書いてはいけない。書くと、触れた読みが
新形式に書き換えられ、その読みの旧エントリは二度と移行できない」と警告している。
実際に `update_entries_atomically` は `Vec<DictEntry>` で読み直すので、旧エントリの `frequency` は捨てられ、
`last_selected` は 0 になる。同じ読みの旧エントリが全部 0 になり、v1.3 の順位がそのまま消える。
一度書き換えられた行は `is_legacy` の対象外になり、`open` を何度繰り返しても復元されない（D-195 / D-196 が
one-way であることと合わせると、データの欠損が静かに起きる）。
この不変条件の維持が、`pub` な引数 `migrate: bool` の呼び出し側の注意に任されている。
将来の呼び出し側（別 bin、テスト、C ABI の拡張）が `open_with(.., false)` で開いて記録すると、
テストでも検出されない。
**Fix:** 書き込みを型で塞ぐ。次のいずれかが現実的である。

- `migrate == false` で開いたときは内部フラグ（例 `read_only: bool`）を立て、`record_selection` / `save` が
  `DictError::ReadOnlyViolation` を返す（このエラー型は既にある）。
- または `open_for_dump(path) -> Result<ReadOnlyUserDict, _>` のように `lookup` / `prefix_search` だけを
  公開する別の型を返す。

どちらの場合も、`open_with(.., false)` 後の `record_selection` が `Err` になり旧行が無傷であることを
確かめるテストを 1 本足す。

## Info

### IN-01: `StoredEntry` が厳格すぎる行は移行されず、あとで 1 回選ぶと静かに順位を失う

**File:** `libsekka/src/dictionary/user_dict.rs:206`、`libsekka/src/dictionary/user_dict.rs:263-271`
**Issue:** `Vec<StoredEntry>` として読めない行（例: `frequency` が負・小数・`u32` 超、`word` 欠落）は、
`continue` で移行の対象から外れる。一方 `load_entries` / `update_entries_atomically` が使う
`Vec<DictEntry>` は未知フィールドを無視するので、同じ行の多くはこちらでは読めてしまう。
つまり「`StoredEntry` では不可・`DictEntry` では可」の行が存在し、`lookup` では全要素が `last_selected = 0` の
未学習として並び、その読みで 1 回選ぶと `record_selection` が行全体を新形式で書き直す。
そのとき残りの要素の旧 `frequency` は消える。テスト `open_leaves_an_unparseable_value_untouched_...` は
`frequency: -1` の行が「変更されない」ことだけを固定していて、その後の挙動は固定していない。
v1.3 が書けない値なので発生する見込みは低い。
**Fix:** 方針（飛ばして消さない）を維持するなら、`StoredEntry` の `frequency` を `Option<serde_json::Number>` 等で
受けて「旧形式の可能性がある行」を検知し、移行しない行があるときに限り何らかの形で気づける手段
（`open` の戻りではなくテスト用の検査関数でもよい）を用意する。あるいは doc コメントに
「この種の行は移行されず、次の記録で順位が失われる」と明記する。

### IN-02: `sekka-dict-tool.rs` の import と `open_for_dump` の型表記が不統一

**File:** `libsekka/bin/sekka-dict-tool.rs:24-26`、`libsekka/bin/sekka-dict-tool.rs:76-80`
**Issue:** 先頭で `UserDict` と `DictError` を `use` しているのに、`open_for_dump` の戻り値は
`sekka::dictionary::user_dict::UserDict` / `sekka::dictionary::DictError` の完全修飾のまま、
`dump` の戻り値も `sekka::dictionary::DictError` のままで、同じファイルに 2 つの書き方が混在している。
同様に `plan_migration`（`user_dict.rs:93`）は `std::collections::HashMap` を完全修飾で使っており、
添え字の `.0` / `.1` / `.3` で読むタプル `(u32, &str, usize, usize)` は意味が読み取りにくい。
**Fix:** `use std::collections::HashMap;` を足し、`legacy` の要素は小さな構造体
（`struct LegacyRef { frequency: u32, reading: &str, row: usize, position: usize }`）にして並べ替えの
キーを名前で読めるようにする。`sekka-dict-tool.rs` は `use` した名前を使うように揃える。

### IN-03: 古くなったコメントが残っている

**File:** `libsekka/src/candidate.rs:555`、`libsekka/src/context.rs:70-72`
**Issue:** `candidate.rs:555` のテスト内コメント「The frequencies are equal, so the order is by descending
score.」は、`last_selected` が等しいという意味に直っていない（同じテストの値は `last_selected: 0` に
置換済み）。`context.rs:70-72` の `merge_candidate` の doc は、一文の途中に Phase 12 の説明を挟んで
行が長くなり、旧規則の説明も「replacing the old "always take the maximum value and score" rule」と
読み取りにくい形になっている。
**Fix:** `candidate.rs:555` を「The last_selected values are equal」に直す。`context.rs` の doc は、
Phase 12 の補足を独立した 1 文に切り出して折り返す。

### IN-04: E2E の LEARN-03 は「そのまま確定」の経路を踏んでおらず、docstring と実際の打鍵が一致しない

**File:** `e2e/test_mru_learning.py:114-121`、`e2e/test_learning_persistence.py:73-120`
**Issue:** `test_第1候補の語をそのまま確定しても記録される` は、docstring と行内コメントで「Ctrl-J で進まずに
そのまま確定する操作」としているが、使っている `_学習を1回記録する` は必ず「Ctrl-J → 再 Ctrl-J（選び直し）
→ Return → Escape」を打つ。つまり第 1 候補でも選び直し状態を経由するので、`Ctrl-J → Escape` で確定する
「第 1 候補をそのまま確定」の経路（D-192 が直接指す経路）は、E2E では通っていない。
この経路自体は単体テスト（`commit_first_candidate_as_it_stands`）が押さえていて、記録点は同じ
`flush_last_commit` の 1 か所なので、現状のバグではない。E2E の名前が主張する範囲より狭い、というテストの精度の問題である。
**Fix:** docstring を実際の打鍵（選び直しを経由する）に合わせて直すか、`Sekka` → `Ctrl-J` → `Escape`
だけを打つ小さなヘルパーを足して、本当にそのまま確定した場合の通し番号を確かめる。

### IN-05: D-199（移行は何も出さない）のログ確認が弱い

**File:** `e2e/test_mru_learning.py:233-236`
**Issue:** `"migrat" not in ログ.lower()` は、fcitx5 のログに英単語 `migrat` が無いことしか見ていない。
実装は移行時に何も出さない（`open_with` に `println!` / `eprintln!` は無い）ので現状は通るが、
将来、日本語の通知文や別の語（例: `convert`・`upgrade`・`移行`）で知らせる実装が入っても検出できない。
また、ログに出るのは Rust 側の標準エラーとは限らない。
**Fix:** 文言に依存する確認をやめ、「移行を伴う起動で追加された fcitx5 のログ行が、移行を伴わない起動の
ログ行と同じ集合であること」に置き換えるか、少なくとも `移行` / `upgrad` / `convert` も含めて検索する。

---

_Reviewed: 2026-10-03_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
