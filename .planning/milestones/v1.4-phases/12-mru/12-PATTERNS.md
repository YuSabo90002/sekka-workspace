# Phase 12: MRU 学習 - Pattern Map

**Mapped:** 2026-10-02
**Files analyzed:** 17（新規3、既存の変更14）
**Analogs found:** 17 / 17（新規ファイルも同種の既存ファイルがある。多くは「同じファイル内の既存関数」が最良の手本）

このフェーズは新しい仕組みを足さず、既存の CAS（`update_entries_atomically`）・索引フック・3列契約・`save()` を再利用して「書く値」を替え、旧値を一度だけ新値に写す。以下のパスはすべて `git ls-files` で追跡を確認済み（新規ファイルは予定パスのまま。mirror パスなし）。行番号は 2026-10-02 時点で、実装前に `git diff` で再確認すること。

## File Classification

| 新規/変更ファイル | Role | Data Flow | 最も近い Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/dictionary/mod.rs`（`DictEntry.last_selected` / `with_last_selected` / `record_registration` 削除） | model + trait | CRUD | 同ファイル内 `DictEntry`（:21-40）と `record_selection` 既定実装（:160-168） | exact |
| `libsekka/src/dictionary/user_dict.rs`（`next_seq`・`record_selection` MRU 化・`open_with`・`StoredEntry`・`plan_migration`） | service（sled KVS） | CRUD + batch | 同ファイル内 `update_entries_atomically`（:122-189）・`open`（:49-69）・`record_selection`（:243-257） | exact |
| `libsekka/src/candidate.rs`（`Candidate.last_selected`、`sort_candidates` の識別子改名） | utility | transform | 同ファイル内 `sort_candidates`（:150-156）。**covered_files に入れない（D-203）** | exact |
| `libsekka/src/context.rs`（`merge_candidate` 改名、`finish_registration` の呼び先、`MockDictionary` 改名、`mru_` テスト） | service | event-driven | 同ファイル内 `flush_last_commit`（:589-607）・`finish_registration`（:738-775） | exact |
| `libsekka/bin/sekka-dict-tool.rs`（`dump_lines`、`open_with(false)`、3列目、`--help`、`convert` のリテラル） | utility（CLI） | file-I/O | 同ファイル内 `format_dump_line`（:62）・`dump`（:79）・`dump_walks_every_entry_without_writing`（:789） | exact |
| `libsekka/examples/inspect-candidates.rs`（`candidate.frequency` の改名3行） | utility | transform | 自身 | exact |
| `libsekka/examples/make-legacy-user-dict.rs`（新規。旧形式 fixture ビルダー） | utility（fixture 生成） | file-I/O | `libsekka/examples/inspect-candidates.rs`（examples の形）＋ `user_dict.rs` の `db.insert` 直書きテスト（:688 付近） | role-match |
| `libsekka/src/dictionary/dict_format.rs`（無改修の確認。`serde_json::to_vec(dict_entries)`:295 / `from_slice`:673） | model | file-I/O | 自身。`#[serde(default)]` の互換テストだけ追加先を決める | exact（変更禁止の確認） |
| `e2e/test_mru_learning.py`（新規） | test（隔離 E2E） | request-response | `e2e/test_user_dict_default_path.py`（helper を import して再利用する形）＋ `e2e/test_learning_persistence.py` | role-match |
| `e2e/test_learning_persistence.py`（絶対値 assert を相対へ。:209/212 付近） | test | request-response | 自身 | exact |
| `e2e/test_word_registration.py`（`石火 == 2` を相対へ。:1290 付近、docstring の「頻度」） | test | request-response | 自身 | exact |
| `e2e/test_user_dict_default_path.py`（:110 の `("かんじ","幹事",3)` を相対へ） | test | request-response | 自身 | exact |
| `e2e/test_candidate_ranking.py`（docstring の `frequency` のみ） | test | request-response | 自身 | exact |
| `specs/001-fcitx5-sekka-impl/spec.md`（FR-012 ほか） | doc | — | 自身（現行文の置換） | exact |
| `specs/001-fcitx5-sekka-impl/data-model.md`（85/87/108/176/239 付近） | doc | — | 自身 | exact |
| `libsekka/README.md` / `libsekka/README.en.md`（学習の説明＋更新の注意の新設） | doc | — | 自身（README.md:38 付近、README.en.md:42 付近） | exact |
| `.planning/phases/12-mru/12-UAT.md`（隔離 fcitx5 の UAT 記録。12-05） | doc | — | `.planning/milestones/v1.3-phases/11-alt/` の UAT 記録（前フェーズの慣習に倣う） | role-match |

`e2e/conftest.py` と `libsekka/src/romaji.rs` は触らない（D-203、Phase 13 と交差するため）。C ABI（`libsekka/src/capi.rs`）と `fcitx5-sekka/src` も無改修（`frequency` を参照しない）。

## Pattern Assignments

### `libsekka/src/dictionary/mod.rs`（model + trait, CRUD）

**Analog:** 同ファイル `DictEntry`（:18-40）と `record_selection` の既定実装（:160-168）

**現行の DictEntry**（:21-40）:
```rust
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DictEntry {
    pub word: String,
    pub annotation: Option<String>,
    /// Selection frequency (used by the user dictionary only).
    pub frequency: u32,
}

impl DictEntry {
    pub fn new(word: impl Into<String>) -> Self {
        Self { word: word.into(), annotation: None, frequency: 0 }
    }
```

**適用:**
- 12-01（識別子のみ）: `frequency` → `last_selected`、`with_frequency` → `with_last_selected`。書式不変のため `#[serde(rename = "frequency")]` を一時付与し、型は `u32` のまま（Pitfall 5）。
- 12-02: `rename` を外し、`#[serde(default)] pub last_selected: u64` にする。D-204 によりこの `#[serde(default)]` は必須（`dict_format.rs:295` の `serde_json::to_vec(dict_entries)` が `DictEntry` をマスター辞書の値ブロブにも使うため。外すと既存 master-dict.db が全キーで `missing field` になる）。
- `Dictionary::record_registration`（:170-186 付近。doc 込みで丸ごと）を削除。別名を残さない（D-194）。
- 削除に伴い、`read_only_dictionaries_refuse_record_registration`（mod.rs:295-311 付近）は消さず、`record_selection` を対象にした `read_only_dictionaries_refuse_record_selection` に書き替える（Pitfall 7）。既存の `restoring_from_json`（:283-290 付近、`"frequency":100` を読む）は旧マスターブロブ互換テスト（`[{"word":"東京","annotation":null,"frequency":0}]` が `last_selected == 0` で読める）に書き直す。

---

### `libsekka/src/dictionary/user_dict.rs`（service, CRUD + batch）

**Analog:** 同ファイルの `update_entries_atomically`（:122-189）・`open`（:49-69）・`record_selection`/`record_registration`（:243-284）

**Imports（:10-15）:**
```rust
use std::path::{Path, PathBuf};
use std::sync::RwLock;

use crate::dictionary::{DictEntry, DictError, Dictionary, DictionaryMode, RomanKey};
use crate::roman_index::MemoryRomanIndex;
use crate::symspell::MemorySymSpellIndex;
```
追加: `use std::sync::atomic::{AtomicU64, Ordering};`、`use serde::Deserialize;`（`StoredEntry` 用）。

**走査（`open` の核, :53-61）— 値も読むよう同じループに相乗りさせる:**
```rust
for item in db.iter().flatten() {
    let (key, _) = item;
    if let Ok(reading) = std::str::from_utf8(&key) {
        roman_index.insert(reading);
        symspell_index.insert(reading);
    }
}
```
非 UTF-8 キーは従来どおり黙って飛ばし、JSON として読めない値も飛ばす（消さない）。`pub fn open(path)` は `open_with(path, true)` を呼ぶ。`open_with(path, false)` は走査と `next_seq` の再構成だけで書かない。

**CAS の核（:122-189）はそのまま再利用:** クロージャは副作用なし・再実行可、`serialize_error = None` を毎回リセット、失敗時は元バイトを `Some` で返す（`None` を返すとキーが消える）、索引フックは CAS 成功後に1回。`record_selection` は次の形にする（クロージャの外で発番し、中は `max`）:
```rust
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let seq = self.next_seq(); // クロージャの外で1回だけ（D-190）
    self.update_entries_atomically(reading, |entries| {
        match entries.iter_mut().find(|e| e.word == word) {
            Some(e) => e.last_selected = e.last_selected.max(seq),
            None => entries.push(DictEntry::new(word).with_last_selected(seq)),
        }
    })
}
```
`next_seq` は `fetch_update(.., |v| Some(v.saturating_add(1)))`。`as u32` の切り詰め禁止。

**並びの置換**（:199 と :218）:
```rust
entries.sort_by_key(|e| std::cmp::Reverse(e.frequency));
// -> Reverse(e.last_selected)
```

**移行（12-03）:** 旧値は私有 `StoredEntry { word, #[serde(default)] annotation: Option<String>, #[serde(default)] frequency: Option<u32>, #[serde(default)] last_selected: Option<u64> }` で受ける（`serde(alias)` は禁止）。旧形式の判定は `last_selected.is_none() && frequency.is_some()`。順序規則は sled から切り離した純関数 `plan_migration(rows, base)` に切り出す。整列キーは `(frequency 昇順, 読みのバイト列 昇順, 保存位置 降順)`、採番は `base + 1 + rank`（frequency 0 でも 1 以上）、旧形式 0 件なら `None`（何も書かない）。書き込みは `Self` を返す前に1回の `sled::Batch` + `apply_batch` + `flush`、失敗は `DictError::BackendError`。移行成功時はログ・通知を出さない（D-199）。

**テストの手本（既存）:**
- `create_test_dict` と、閉じてから reopen する形（:455-476 付近。sled の排他ロックのため `{ ... }` で drop。Pitfall 8）。
- 旧 JSON を直接書く形: `dict.db.insert("かんじ".as_bytes(), b"not json".to_vec())`（`record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value`, :685 付近）を旧 JSON の文字列に替えて使う。
- 並行テスト `record_selection_lands_on_exactly_800_with_8_threads_of_100`（:655）は D-201 に従い、8スレッドが別語を記録して「ちょうど8件・`last_selected` が全て一意・最大値 800 以下」の形へ置換。`record_registration_*`（:710-830, :833）は `record_selection` 版へ統合または削除。
- テストの書き直し表は 12-RESEARCH「テスト書き直し表」にある。テスト名・コメントは英語（リポジトリの規約）。

---

### `libsekka/src/candidate.rs`（utility, transform）— covered_files に入れない（D-203）

**Analog:** 同ファイル `sort_candidates`（:150-156）

**現行の比較（frequency の位置だけを置き換える）:**
```rust
candidates.sort_by(|a, b| {
    group_rank(&a.kind, mode)
        .cmp(&group_rank(&b.kind, mode))
        .then_with(|| match_stage(a.tier).cmp(&match_stage(b.tier)))
        .then_with(|| b.frequency.cmp(&a.frequency))
        .then_with(|| a.tier.cmp(&b.tier))
        .then_with(|| { b.score.partial_cmp(&a.score).unwrap_or(std::cmp::Ordering::Equal) })
```
`b.frequency.cmp(&a.frequency)` → `b.last_selected.cmp(&a.last_selected)`。`Candidate.frequency: u32` は `last_selected: u64` に。doc の 3. と D-96/D-144 の段落も MRU の文言に直す。`sort_by` は安定なので未学習どうし（0 と 0）は従来どおり `tier → score → 辞書の登録順`。**Phase 13 がヴ合成でこのファイルを触るため、12-01/12-02 では識別子の改名に限定し、VERIFICATION の covered_files に含めない。**

---

### `libsekka/src/context.rs`（service, event-driven）

**Analog:** 同ファイル `flush_last_commit`（:589-607）と `finish_registration`（:738-775）

**通常の確定の記録点（D-192。位置 index は見ず、`learn_pair` が `Some` なら常に記録＝LEARN-03）:**
```rust
if let Some(last) = self.last_commit.take() {
    if let Some(candidate) = last.candidates.get(last.index) {
        if let Some((reading, word)) = &candidate.learn_pair {
            if let Some(dict) = self.dictionaries.iter()
                .find(|d| d.mode() == DictionaryMode::ReadWrite)
            {
                let _ = dict.record_selection(reading, word);   // D-35: 記録失敗は確定を止めない
            }
        }
    }
```
ロジックは変えない。

**登録（D-194）— 呼び先だけ替え、明示 `save()`（REG-09）は残す（:764-772 付近）:**
```rust
if let Some(dict) = self.dictionaries.iter().find(|d| d.mode() == DictionaryMode::ReadWrite) {
    if dict.record_registration(&reading, &word).is_ok() {   // -> record_selection
        let _ = dict.save();
    }
}
```

**`merge_candidate`（:70-135）:** 同段の最大値を採るロジックは不変（D-193）。`existing.frequency` を `last_selected` に改名し、doc（:83-110）を MRU の語に直す。D-147 の3分岐（段を跨いだ値を持ち越さない）と `learn_pair` の先勝ちが不変であることをテストで確認する。

**`MockDictionary`（:1760 付近）:** `add_entry_with_frequency` を `add_entry_with_last_selected` 等に改名（12-01）。`record_registration` の override は無い（削除は trait と `UserDict` の2箇所）。

**テスト:** 新規テスト名は `mru_` で始める（LEARN-01 の赤化×5→石火×1、LEARN-03 の `mru_first_candidate`、読み横断の `mru_fuzzy`）。読み横断のレシピは既存の `かく/かど` テスト（context.rs:4386-4459 付近）に倣う（`MockDictionary` に かく/核・かど/角・かぎ/鍵 を置き `UserDict` を併用）。Pitfall 2 の表の脆い assert（context.rs:4984-4986, 5074, 5384, 5578, 5657 付近）は相対比較に直す。

---

### `libsekka/bin/sekka-dict-tool.rs`（utility CLI, file-I/O）

**Analog:** 同ファイル `format_dump_line`（:62）・`dump`（:79）・`dump_walks_every_entry_without_writing`（:789）

**現行（3列契約 D-101、`println!` 直書き）:**
```rust
fn format_dump_line(reading: &str, entry: &DictEntry) -> String {
    format!("{}\t{}\t{}", reading, entry.word, entry.frequency)
}

fn dump(path: &str) -> Result<(), sekka::dictionary::DictError> {
    let dict = match sekka::dictionary::user_dict::UserDict::open(path) {
        Ok(dict) => dict,
        Err(e) => {
            eprintln!("error: cannot open the user dictionary: {}", e);
            eprintln!("(fcitx5 may be using this file; try again after it exits)");
            process::exit(1);
        }
    };
    let results = sekka::dictionary::Dictionary::prefix_search(&dict, "")?;
    for (reading, entries) in results { for entry in entries { println!("{}", format_dump_line(&reading, &entry)); } }
    Ok(())
}
```
**適用:** `open` → `open_with(path, false)`（D-197、T-04-03-02）。`dump_lines(path) -> Result<Vec<String>, DictError>` を切り出し、`open` 失敗時の `process::exit(1)` は呼び出し側 `dump` に残す。3列目は `last_selected`（旧形式は `#[serde(default)]` により 0）。`--help` の dump 行（:38 付近）に「旧形式は 0、dump は移行しない」を1行で書く。`convert` の `DictEntry` リテラル（:146, :152 の `frequency: 0`）は `last_selected: 0` に改名（`dict_format.rs` の値ブロブに書かれる）。

**テストの手本:** `dump_walks_every_entry_without_writing`（:789-821）は前後とも `UserDict::open`（移行する）で比べているため、旧形式では何も保証しない。旧形式用に書き直し、`sled::open` で生の旧 JSON を書き、`dump_lines` の前後で生バイトの全件スナップショットが等しいことを見る（`bin` は別 crate で `db` が private のため。`dump` が drop した後に開き直す）。

---

### `libsekka/examples/make-legacy-user-dict.rs`（新規, utility fixture 生成, file-I/O）

**Analog:** `libsekka/examples/inspect-candidates.rs`（examples の形・ライセンスヘッダ・引数の取り方）、`user_dict.rs` の `db.insert` による直書き

**適用（12-RESEARCH Code Examples 5）:** `sled::open(path)` に v1.3 形の旧 JSON（フィールド順 `word, annotation, frequency`）を `db.insert` し `flush`。`かんじ`: `[漢字 f=1, 幹事 f=5]`（旧順は 幹事 → 漢字）、`かんj`: `[感 f=2]`。E2E 側は `cargo build --release --example make-legacy-user-dict` で作る（`learning_dict_db` が `cargo build --release --bin sekka-dict-tool` を呼ぶ作法、`e2e/conftest.py:383-410`）。fixture 関数は `e2e/test_mru_learning.py` 内に置き、`conftest.py` は触らない。実装前コミットの `record_selection` が書く実 JSON と一致することを一度確認する。

---

### `e2e/test_mru_learning.py`（新規, test 隔離 E2E, request-response）

**Analog:** `e2e/test_user_dict_default_path.py`（helper の import と、起動 → 終了 → dump の流れ）

**Imports の形（:1-21）:**
```python
from pathlib import Path

import pytest

from conftest import OMIT_LINE, _terminate_process
from test_dictionary_search import _process_environ
from test_learning_persistence import (
    _KANJI_ROMAJI,
    _KANJI_WORD,
    _ダンプする,
    _学習を1回記録する,
    _第1候補を読む,
)
```
**マーカー・fixture:** `@pytest.mark.e2e` / `@pytest.mark.ダンプ`、引数に `sekka_restart_session_factory, sekka_dict_tool, learning_dict_db, isolated_home, isolated_env`。docstring は日本語で「打鍵列:」を書く慣例。テスト関数名は日本語。

**テスト案（12-RESEARCH Pattern 6 / 6.）:** LEARN-01（`幹事`×5→`漢字`×1→第1候補が `漢字`、続けて `幹事`×1 で入れ替わる）、LEARN-03（先頭の `漢字` を確定→終了→dump に `("かんじ","漢字", ≥1)`、`幹事` 確定後は `幹事` の値 > `漢字` の値）、LEARN-05/06（旧形式 fixture に `dump` 2回で全行 `0`・同一、起動で `Kanji` の第1候補が `幹事`、終了後 dump は全行 ≥1 で `幹事` > `漢字`、再起動後も dump が一致）。fcitx5 の起動中に `dump` するとロック競合になるので、必ず終了後に `dump` する（`test_learning_persistence.py:222-254` の記録専用テストが見ている性質）。ユーザーの実辞書は触らない（`isolated_home`）。

---

### 既存 E2E 3 ファイルの絶対値 assert の書き直し（12-02 に含める。Pitfall 2/3）

**Analog:** 各ファイル自身。相対比較の書き方は新規 `test_mru_learning.py` に揃える。

| 場所 | 現行 | 書き直し方 |
|---|---|---|
| `e2e/test_learning_persistence.py:209` | `("かんじ","幹事",3) in rows` | 相対（1行・値 ≥ 1） |
| `e2e/test_learning_persistence.py:212` | `("かんj","感",1) in rows` | `感` の値 > `幹事` の値、両方 ≥ 1 |
| `e2e/test_word_registration.py:1290` | `ishibi_rows[0][2] == 2` | 石火の行は1行、値が全行の最大（登録が最後）かつ ≥ 2 |
| `e2e/test_user_dict_default_path.py:110`（docstring の `("かんじ","幹事",3)` も） | `("かんじ","幹事",3) in rows` | 相対 |

`e2e/test_candidate_ranking.py` は docstring の `frequency` の語のみ。これらを 12-05 に回すと 12-02 のゲートが赤になる。E2E の前に必ず `workflow.build_command` で `.so` を更新する（`sekka_addon_fresh` が古い `.so` を弾く）。

---

### 文書（`specs/001-fcitx5-sekka-impl/spec.md`、`data-model.md`、`libsekka/README.md`、`libsekka/README.en.md`）

**Analog:** 各ファイルの現行記述。更新箇所は spec.md 330/454/458/496/513、data-model.md 85/87/108/176/239、README.md:38、README.en.md:42。`tasks.md` の完了済みタスク文は履歴なので触らない。

**README に新設する「更新の注意」（日英）:** D-196（新形式は v1.3 以前で読めず、ロールバックで学習と並べ替えが効かなくなる）、D-198（更新前に `user-dict.db` を手でコピーしておく。コピーが無いまま旧バイナリへ戻すと学習と登録語が使えない）、D-204（v1.4 の `sekka-dict-tool` で作り直した `master-dict.db` も v1.3 以前では読めない）。`dump` の出力とバックアップが入力履歴を平文で含むことも既存の dump の注意と同じ流儀で残す。検証は doc grep（LEARN-07/08）。

---

## Shared Patterns

### CAS と副作用なしクロージャ
**Source:** `libsekka/src/dictionary/user_dict.rs:122-189`
**Apply to:** `record_selection` の MRU 化、登録の統合（全ての書き込みは `update_entries_atomically` を通す）
`fetch_and_update` のクロージャは再実行されるため、発番は外で1回、中は `max(旧, seq)`。読めない値は元バイトを `Some` で返してキーを消さない。`serialize_error` は毎回リセット。

### 記録失敗は確定を止めない（D-35）
**Source:** `libsekka/src/context.rs:589-607`（`let _ = dict.record_selection(..)`）
**Apply to:** `flush_last_commit`、`finish_registration`（登録成功時のみ `save()`）。学習の出口はこの2か所のまま。

### 壊れた値は消さない・panic しない
**Source:** `user_dict.rs` の `update_entries_atomically`（:139-150）と `record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value`
**Apply to:** `open_with` の走査・移行（読めない値は飛ばし、書き込み対象にしない）、`StoredEntry` の読み込み（`frequency: -1` や u32 超過は `Err` → skip）。

### 一度きり・無音・書かない入口
**Source:** `sekka-dict-tool.rs` の `dump`（T-04-03-02「dump は書き換えない」）
**Apply to:** `open_with(path, false)`。移行成功はログ・通知なし（D-199）、旧形式 0 件なら何も書かない。失敗は `DictError::BackendError` で `open` から返し、`sekka_user_dict_new` が null を返す既存の通知経路に乗る（`capi.rs:979-992`、無改修）。

### 3層ゲート（D-202）
**Apply to:** 全プラン。`workflow.build_command` → `cargo test` / `ctest --test-dir fcitx5-sekka/build` / `pytest e2e`。verify コマンドは `cd "$(git rev-parse --show-toplevel)"` で始める。

### 命名と言語の規約
Rust のコメント・テスト名・メッセージは英語。E2E の関数名・docstring は日本語で「打鍵列:」を書く。計画文書は日本語。

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `plan_migration`（`user_dict.rs` 内の新規純関数） | utility | batch/transform | 同種の移行処理はコードベースに無い。12-RESEARCH Code Examples 2 の設計案と Pattern 3 の順序規則を使う |
| 旧形式 sled の一度きり移行（`open_with` の Batch 部分） | service | batch | `sled::Batch` の使用例が無い。12-RESEARCH Code Examples 3（`batch.rs:46-52`、`tree.rs:376`）を使う |

## Metadata

**Analog search scope:** `libsekka/src`、`libsekka/bin`、`libsekka/examples`、`e2e`、`specs/001-fcitx5-sekka-impl`、`libsekka/README*.md`
**Files scanned:** 17（`git ls-files` で追跡を確認）
**Pattern extraction date:** 2026-10-02
