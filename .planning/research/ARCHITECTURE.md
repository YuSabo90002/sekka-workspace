# Architecture Patterns

**Domain:** fcitx5 日本語 IME（libsekka = Rust 状態機械 + C ABI、fcitx5-sekka = C++20 フロントエンド）
**Milestone:** v1.4 MRU 学習とローマ字規則の補完（既存アプリへの追加）
**Researched:** 2026-10-02
**Overall confidence:** HIGH（既存コードの全文 grep と読解、sled 0.34.7 のソース確認、本家 `0f73ee9` の表を実際に取得して機械的に差分を取った。HIGH/MEDIUM は節ごとに明記）

## 結論（先に要点）

1. **C ABI（`capi.rs`）と C++ アドオンは `frequency` を一切読み書きしていない。** grep で `capi.rs`・`sekka.h`・`sekka.cpp`・`sekkacandidatelist.*`・`fcitx5-sekka/test/` は 0 件。MRU 化は libsekka 内部（`dictionary/`・`candidate.rs`・`context.rs`）と、ダンプ形式を経由して E2E の Python に閉じる。**C ABI のシグネチャ変更なし、C++ 変更なし。**
2. **A4（`merge_candidate` を「合算から最大値へ」）は、現行コードがすでに最大値で畳んでいる。** `context.rs:127` は `if candidate.frequency > existing.frequency { existing.frequency = candidate.frequency }`、合算はどこにも無い（`UserDict` 内にも無い）。A4 の実体は「名前の置換 + doc/テスト名の更新」だけで、挙動変更ではない。D-147 の段の制限もそのまま。PROJECT.md / todo の「合算」という記述は現状と合っていない。
3. **マスター辞書は FORMAT_VERSION の bump も再生成も不要。** 逆表 `kana_romaji.rs` は `kana_to_hepburn` の一方向・正規ヘボン表（本家の `sekka-jarowinkler--kana-to-hepburn-alist` の逐語移植）で、ローマ字規則の追加は触らない。`roman_index` / `symspell_index` は辞書の**かな見出し**から作られ、`romaji.rs` に依存しない。MRU もマスター辞書の形式には触れない（`DictEntry.frequency` は `dict_format.rs` に現れない）。
4. **ローマ字の追加は `romaji.rs` だけで完結する。** 追加すべき規則は本家の非 AZIK 表との機械比較でちょうど 32 本（PROJECT.md の列挙と完全に一致）。状態機械（`try_convert` / `is_strictly_convertible`）は `rules` を総当たりで前方一致させるので、規則を足せば前方一致の待ち状態は自動で拡張される。新たに「待ち」になる文字列は `v` と `wh` と `ly`/`lw` だけ。
5. **ユーザー辞書の移行は `UserDict::open` の中で、1 回の原子的 `Batch` として行う。** 全体の順位が要る（D-145 のあいまい段は読みをまたいで比べる）ので per-key の lazy 移行は成立しない。ただし `sekka-dict-tool dump` も `UserDict::open` を呼ぶため、**ダンプは移行しない開き方が必要**（T-04-03-02「dump は辞書を変更しない」と既存テスト `dump_walks_every_entry_without_writing`）。

---

## 推奨アーキテクチャ（変更後）

構成は変えない。変わるのは「ユーザー辞書の 1 フィールドの意味」と「その周辺の 1 つの原子操作」だけである。

```
fcitx5-sekka (C++)                         ← 変更なし
   │ C ABI（sekka_user_dict_new / sekka_dictionary_save / ...）← シグネチャ変更なし
   ▼
libsekka
 ┌───────────────────────────────────────────────────────────────────┐
 │ SekkaContext                                                        │
 │   flush_last_commit ──(learn_pair Some)──▶ dict.record_selection   │ ← 学習の唯一の出口（D-34/D-37）
 │   finish_registration ─────────────────▶ dict.record_selection     │ ← record_registration を廃止して統合（A3）
 │   lookup_dictionary_exact / lookup_dictionary                        │
 │      └ build_candidates ─▶ merge_candidate(最大値, 同段のみ) ─▶ sort_candidates │
 ├───────────────────────────────────────────────────────────────────┤
 │ UserDict（sled・ReadWrite）                                         │
 │   open(): 全値走査 ─▶ 索引構築 + 旧形式検出 + 移行 Batch + next_seq 初期化 │ ← 新規
 │   record_selection(reading, word): seq = next_seq++ ─▶ CAS で last_selected = seq │ ← 変更
 │   lookup / prefix_search: last_selected 降順                         │ ← 変更（キー名のみ）
 ├───────────────────────────────────────────────────────────────────┤
 │ romaji.rs: build_romaji_rules() に 32 規則を追加                     │ ← 変更（他は無改修）
 │ kana_romaji.rs / roman_index.rs / symspell.rs / dict_format.rs       │ ← 変更なし
 └───────────────────────────────────────────────────────────────────┘
```

### 新規 / 変更 / 無変更の一覧

| コンポーネント | 区分 | 内容 |
|---|---|---|
| `dictionary/mod.rs` `DictEntry` | **変更** | `frequency: u32` → `last_selected: u64`（0 = 未選択、大きいほど新しい）。`#[serde(default)]` を付ける。`with_frequency` → `with_last_selected`。`Dictionary::record_registration` を**削除**（既定実装・doc・テスト 1 本も） |
| `dictionary/user_dict.rs` | **変更（中核）** | `next_seq: AtomicU64` を持つ。`record_selection` が移動先頭化を担う。`open` に移行と `next_seq` 初期化を足す。`lookup`/`prefix_search` の `Reverse(e.frequency)` を `Reverse(e.last_selected)` に。`record_registration` 実装を削除 |
| `candidate.rs` `Candidate` | **変更（名前のみ）** | `frequency` → `last_selected`（`build_candidates` は `entry.last_selected` を写すだけ） |
| `candidate.rs` `sort_candidates` | **変更（1 行）** | `b.frequency.cmp(&a.frequency)` → `b.last_selected.cmp(&a.last_selected)`。`group_rank → match_stage → 新しい順 → tier → score` の骨格は無変更（A2/D-144） |
| `context.rs` `merge_candidate` | **変更（名前と doc）** | 挙動は既に最大値（上記の結論 2）。D-147 の 3 分岐（同段 = 最大 / exact が後着 = exact 自身の値で置換 / fuzzy が後着 = 触らない）はそのまま |
| `context.rs` `finish_registration` | **変更（1 行）** | `record_registration` → `record_selection`。直後の明示 `save()` は残す（登録は SIGKILL 後も残す要件 D-182） |
| `context.rs` `flush_last_commit` | 無変更 | `record_selection` を呼ぶ唯一の通常経路（D-34/D-37/D-35） |
| `capi.rs` / `sekka.h` / `fcitx5-sekka/src/*` | **無変更** | `frequency` への参照 0 件。`sekka_user_dict_new` は `UserDict::open` の `Err` を null に落とすだけ（C++ 側が通知する既存経路） |
| `bin/sekka-dict-tool.rs` | **変更** | `dump` の 3 列目の意味が「通し番号」に変わる（列数・タブ区切りは維持）。`dump` は**移行しない開き方**を使う。マスター辞書ビルド側の `frequency: 0` 3 箇所はリネーム |
| `examples/inspect-candidates.rs` | **変更（名前のみ）** | 出力列の名前 |
| `romaji.rs` | **変更** | `build_romaji_rules()` に 32 規則 + テスト |
| `kana_romaji.rs` / `roman_index.rs` / `symspell.rs` / `dict_format.rs` / `immutable_dict.rs` | **無変更** | FORMAT_VERSION = 2 のまま |
| E2E（Python） | **変更** | ダンプの絶対値アサーション（`test_word_registration.py:1290` の `== 2`）を相対アサーションへ。MRU の新規 E2E と、ローマ字規則の煙テスト |
| docs | **変更** | `specs/.../data-model.md`（85/87/108/176/239 行）、`spec.md`（330/454-458/496/513 行付近）、`libsekka/README.md:38`、`README.en.md:42` |

---

## `frequency` の読み書き箇所の全地図

grep 対象: `*.rs *.cpp *.h *.hpp *.py *.c`（`libsekka/ fcitx5-sekka/ e2e/ tools/ specs/`）。件数は `frequency|record_selection|record_registration|merge_candidate|sort_candidates|learn_pair` の合計。

| ファイル | 件数 | 実体 | v1.4 での扱い |
|---|---:|---|---|
| `libsekka/src/dictionary/mod.rs` | 24 | `DictEntry.frequency`（29 行）、`with_frequency`（49 行）、トレイト `record_selection`（167 行）と `record_registration`（183 行）の doc と既定実装 | リネーム・`record_registration` 削除。トレイト doc 内の「将来 MRU に切り替える」の記述を書き換える。serde テスト（284 行 `{"word":"東京","annotation":"地名","frequency":100}`）は旧形式の読み込みテストへ |
| `libsekka/src/dictionary/user_dict.rs` | 102 | **書き込み 2 箇所**: `record_selection`（243-258 行、`+= 1`）と `record_registration`（268-285 行、最大 + 1）。**読み 2 箇所**: `lookup`（199 行）と `prefix_search`（218 行）の `sort_by_key(Reverse(frequency))`。共通 CAS は `update_entries_atomically`（90-165 行） | 中核の変更。書き込みを 1 本に統合 |
| `libsekka/src/candidate.rs` | 154 | `Candidate.frequency`（57 行）、`sort_candidates` の比較（155 行）、`build_candidates`（189 行）、生成候補（208/225/241/257 行、`0`）。残りの約 130 件はテスト構造体リテラルと doc | `sort_candidates` 以外は機械的リネーム。**テストの意味はリネームだけでそのまま成立**（下記） |
| `libsekka/src/context.rs` | 137 | `merge_candidate`（116-145 行）、`flush_last_commit` の `record_selection`（601 行）、`finish_registration` の `record_registration`（769 行）、`lookup_dictionary_exact`（1437 行）/`lookup_dictionary`（1532/1631/1666 行）の `merge_candidate` 呼び出し。テスト用モック `add_entry_with_frequency`（1760 行） | リネーム + 769 行の 1 行 + テストの意味変更が必要な箇所（下記） |
| `libsekka/bin/sekka-dict-tool.rs` | 17 | `format_dump_line`（63 行、3 列目 = `entry.frequency`）、マスター辞書ビルドの `frequency: 0`（146/152/520 行）、テスト | リネーム。`dump` の開き方を変える |
| `libsekka/examples/inspect-candidates.rs` | 3 | 候補ごとの表示列 | リネーム |
| `libsekka/src/capi.rs` | 0 | — | 無変更。`record_selection` を呼ぶ経路は `SekkaContext` 経由のみ。学習配線テスト（3650 行付近）は頻度の値を直接見ない |
| `fcitx5-sekka/src/*.cpp/.h`・`test/*.cpp` | 0 | — | **無変更** |
| `libsekka/tests/`・`c_tests/`・`benches/` | 0 | — | 無変更 |
| `e2e/test_word_registration.py` | 2 | 168-189 行 `_ダンプする`（`int(frequency)` で 3 列目を整数として読む）、1290 行 `assert ishibi_rows[0][2] == 2`（「1 回目 0+1、2 回目 1+1」） | **1290 行は意味が変わる**。通し番号は他の学習とのインターリーブに依存するので、「2 回目の番号 > 1 回目の番号」の相対アサーションにする |
| `e2e/test_learning_persistence.py` | 3 | 149-171 行の `_ダンプする`（3 列目は捨てる）と docstring | 列の意味の説明だけ |
| `e2e/test_candidate_ranking.py` | 1 | docstring のみ | 実行結果は不変（`Moto`→元 / `Ato` の第 1 候補・`[後, 跡, 元, 基]` は MRU でも同じ） |
| `specs/001-fcitx5-sekka-impl/` | 6+ | `data-model.md`、`spec.md`、`tasks.md` | 文書更新。`tasks.md` は完了済みの履歴なので触らない |

### リネームはテストの意味を壊さない（HIGH）

`candidate.rs` のソート系テスト（`sorting_by_frequency`、`frequency_never_crosses_groups`、D-144〜D-146 の 6 本）は、`frequency` の値を「大きいほど優先」の順序値として使っているだけで、回数としての意味に依存していない。`last_selected` に読み替えれば（「大きいほど新しい」）**そのまま成立する**。これは A2「段は残し段内を MRU」が `sort_candidates` の 1 行置換で済むことの裏付けでもある。リネームだけの機械的なコミットを先に切れば、意味の変更（`user_dict.rs` のテスト書き換え）と差分が混ざらない。

### 意味が変わるテスト（書き換えが必要）

| テスト | 理由 |
|---|---|
| `user_dict.rs` `recording_a_selection_increases_the_frequency` / `recording_the_same_word_repeatedly_accumulates_frequency`（10 回で 10） | 回数を数えなくなる。「再選択で通し番号が増える」「最後に選んだ語が先頭」へ |
| `user_dict.rs` `lookup_results_are_sorted_by_descending_frequency`（5/3/1 回） | 選んだ順の逆順（最後に選んだ語が先頭）へ |
| `user_dict.rs` `calling_record_selection_twice...` / `record_selection_keeps_existing_frequencies...` / `...lands_on_exactly_800_with_8_threads_of_100` | 800 は「通し番号の最大値が呼び出し総数 800」へ読み替え可能（下記のカウンタ設計なら成立）。CAS の原子性という主張は維持 |
| `user_dict.rs` `record_registration_*` 6 本 | `record_selection` のテストへ統合。「最大 + 1」「重複しない（REG-06）」「索引に載る（REG-08）」「800 スレッド」「壊れた値を消さない」は移動先頭化でも同じ主張なので、関数名だけ替えて残す |
| `dictionary/mod.rs` `read_only_dictionaries_refuse_record_registration` | `record_selection` の既定拒否テストと重複するので削除 |
| `context.rs:4132`、`4359`、`4984-4986`（登録後の `[3, 2]`）、`5384`（`== 1`） | 絶対値 → 相対（順序と `>= 1`）へ |
| `context.rs` `merge_candidate_*` 3 本 | 値はそのまま（既に最大値）。名前のみ |

---

## 設計判断 1: 通し番号のカウンタ（A1）

**推奨: `UserDict` に `next_seq: AtomicU64` を持たせ、`open` で「既存の最大値」に初期化する。`record_selection` は 1 回の呼び出しにつき 1 回だけ `fetch_add` し、CAS クロージャの外で番号を決める。**

理由と要点:

- **`SekkaContext` ではなく `UserDict` に置く。** `Vec<Arc<dyn Dictionary>>` は全コンテキストと再帰登録の `RegistrationSession.inner` で共有される。通し番号は辞書の性質で、`flush_last_commit`（通常確定）も `finish_registration`（登録）も同じ辞書の同じカウンタを使う。これが A3 の「統合」を構造的に保証する。
- **`update_entries_atomically` のクロージャは CAS 競合で再実行される**（`user_dict.rs:98-105` の doc）。番号をクロージャ内で取ると再実行のたびに消費される。クロージャの外で 1 回だけ取り、クロージャ内は `entry.last_selected = entry.last_selected.max(seq)` とする（競合で番号が前後しても後退しない）。
- **sled の `generate_id()` は採らない。** 単調でクラッシュ後も安全（ソース確認: `db.rs:240-250`）だが、0 から始まるので「旧データの最大値より大きい」保証が別途要る。`open` の全値走査で最大値を求めて初期化すれば、永続化する状態が増えず、辞書に書かれた値そのものが唯一の真実になる（削除機能が無いので最大値は戻らない）。
- **型は `u64`。** `u32` でも 43 億回の確定まで足りるが、旧 `saturating_add` の飽和ケースを考えずに済む。serde_json は `u64` をそのまま扱える。
- **0 は「未選択」。** マスター辞書由来の候補は常に 0 で、`sort_candidates` は安定ソート（`slice::sort_by`）なので、同値（0）同士は push 順 = マスター辞書の格納順のまま（D-25 の「記号の第 1 候補は辞書の格納順」を維持）。

### 読み取り側のデータフロー（変更後）

```
dict.lookup(reading)              ユーザー辞書: last_selected 降順 / マスター: 格納順（全て 0）
  └ build_candidates              last_selected を写す・learn_pair = (reading, word)
      └ merge_candidate           同じ display を最大値で畳む（同じ段のみ。D-147）
          └ sort_candidates       group_rank → 段（tier 0 / それ以外）→ last_selected 降順 → tier → score
```

### 書き込み側のデータフロー（変更後）

```
確定 ─▶ flush_last_commit ─▶ learn_pair が Some なら ─▶ dict.record_selection(reading, word)
登録 ─▶ finish_registration ───────────────────────────▶ dict.record_selection(reading, word) ─▶ save()
                                  │
                                  ▼
            seq = next_seq.fetch_add(1) + 1   （クロージャの外・1 回）
            fetch_and_update(reading): 該当語があれば last_selected = max(旧, seq)、なければ push（D-40: 疎オーバーレイ）
            CAS 成功後に roman_index / symspell_index へ insert（既存のフック。登録語の索引追加 REG-08 もここ）
```

挙動の帰結（打鍵列は discuss-phase で必ず示す。メモリの「打鍵列を並べて示す」方針）:

- 「赤化を 5 回選んだあと石火を 1 回選ぶ」と石火が先頭になる（現行は石火が 2 番目のまま）。
- 先頭の候補を選び直しても番号は進む（先頭のまま）。2 番目を選ぶと先頭と入れ替わる。**A と B を交互に選ぶと毎回入れ替わる**のが MRU の定義上の代償（ユーザー決定済みの A1）。
- あいまい段（D-145）は、読みをまたいで「最後に選んだ語が先頭」になる。全体で単調な番号にした A1 の狙いがここ。

## 設計判断 2: 既存ユーザー辞書の移行（A5）

### 移行フックは `UserDict::open` の中（eager・1 回）。lazy per key は不可

| 案 | 判定 | 理由 |
|---|---|---|
| **`open` で全値を走査し 1 回の `apply_batch` で書き換える** | **採用** | `open` はすでに `db.iter()` で全キーを走査して索引を作っている（`user_dict.rs:55-60`）。値を読む走査に変えるだけ。ユーザー辞書は千キー規模なので問題にならない見込み（下記の計測を要する）。`apply_batch` は原子的（sled 0.34.7 `tree.rs:376`）で、途中クラッシュでも旧形式のまま残り、次回の `open` が再実行する |
| 読み込み時に per key で lazy 移行 | 却下 | 通し番号の割り当てには全体の順位が要る。per-key では他の読みとの前後関係が決められず、`&self` の読み取り経路（`lookup`）が書き込みを持つ |
| 旧 `frequency` をそのまま通し番号と解釈（移行なし）。`next_seq` を最大値から開始 | 却下（次善） | 動くが「一度だけ移行」（A5）にならず、旧値 50 の語が通し番号 50 を名乗り続ける。キー名が同じなので新旧が区別できず、将来の保守で意味が混ざる |
| 別の sled ツリー `meta` にバージョンマーカー | 不要 | 形式が自己識別できるので足さない（下記）。マーカーを足すと `apply_batch`（既定ツリー）とマーカー書き込みを 2 ツリーのトランザクションにする必要が出る |

### 形式の自己識別（マーカー不要にする）

- 新形式は常に `last_selected` を直列化する（`skip_serializing_if` は付けない）。旧形式は `frequency` だけを持つ。
- 検出は `serde_json::Value` で行う: **値の配列要素のどれかが `frequency` を持ち `last_selected` を持たない → 旧形式**。`DictEntry` 自体は `#[serde(default)]` の `last_selected` だけを持つので、旧形式を `DictEntry` として読んでも失敗せず `last_selected = 0` になる（serde は既定で未知フィールドを無視する）。移行処理だけが `Value` で `frequency` を拾う。`DictEntry` に旧フィールドを持ち込まない。
- 壊れた値（JSON として読めない）は飛ばす。**消さない**（既存の `record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value` と同じ方針、`open` を失敗させない方針は非 UTF-8 キーと同じ）。

### 割り当て順（読みごとの頻度降順を保ち、読みをまたぐ順位も保つ）

全エントリを `(frequency 昇順, 保存順の逆, 読み)` で並べ、`max(既存の新形式の最大値, 0) + 1` から連番を振る。`frequency == 0` は 0 のまま（未選択）。

- 読み内の頻度降順は保たれる（A5 の要求）。同頻度は、現行の `lookup` が安定ソートで保存順を保っていたとおり、**保存順の早いほうが新しい番号**になるよう逆順を使う。
- **読みごとに 1..k を独立に振る案は採らない**: D-145 のあいまい段は読みをまたいで比べるため、独立採番だと別の読みの同じ番号が衝突し、移行直後の順位が移行前と変わる。全体で頻度昇順に採番すれば、読みをまたぐ相対順位も移行前の比較（頻度の大小）と同じになる。同頻度のまたぎは任意（読みの辞書順で決定的にする）。
- 移行後に `db.flush()` する（再実行は冪等なので必須ではないが、起動直後の SIGKILL で再計算が走るのを避ける）。

### `sekka-dict-tool dump` は移行してはいけない（重要な統合点）

- `dump` は `UserDict::open` を呼ぶ（`sekka-dict-tool.rs:80`）。移行が `open` に入ると**閲覧コマンドが辞書を書き換える**。これは T-04-03-02 と `dump_walks_every_entry_without_writing`（同ファイル 789-821 行）に反する。
- 対策: `UserDict::open_with(path, OpenOptions { migrate })` のような入口を設け、`open` = `migrate: true`、`dump` = `migrate: false` にする。`migrate: false` では `next_seq` の初期化と索引構築だけ行う。旧形式をダンプすると 3 列目は 0 になる（診断ツールなのでこれを許容し、`--help` に 1 行書く）。
- E2E は fcitx5 稼働中の `dump` がロック競合で失敗することを記録専用で見ている（`test_learning_persistence.py:222-`）。この性質は変わらない。

### 失敗時の方針

移行の書き込みが失敗した場合は `DictError::BackendError` として `open` から返す（sled の他の失敗と同じ扱い。`sekka_user_dict_new` が null を返し、C++ が既存の通知経路で知らせる）。辞書を開かずに学習なしで動き続けるのは、旧データを黙って捨てるのと変わらない。D-35（記録の失敗は確定をブロックしない）は `record_selection` の呼び出し側の規約であって `open` には及ばない。

### 一方向性（要明記）

移行後の値は `frequency` を持たないので、v0.4.0 以前のバイナリは `DictEntry` の読み込みで `missing field frequency` となり、ユーザー辞書は空として扱われる（データは消えない。`record_selection` は壊れた値を保持する）。ダウングレードは非対応と README / リリースノートに書く。`last_selected` を `frequency` へ二重書きしてダウングレード互換を残す案は、旧バイナリ側の意味が違う値を読むだけなので採らない。

### 計測すべきこと（LOW → 計測で HIGH にする）

`open` が全値を JSON パースするようになる。SC-006（起動を遅らせない）に対し、1k / 10k / 100k キーの `open` 時間を `cargo test` 内の記録専用ベンチで測る（現状の見積もりは「千キー規模なら 1 桁 ms 以下」だが未計測）。設定のリロードで辞書が再オープンされる経路があるので、移行後の通常 `open`（旧形式なし）の走査コストも記録する。

---

## 設計判断 3: `record_registration` の統合（A3）

- `Dictionary::record_registration`（トレイト・既定実装・`UserDict` 実装・doc・テスト）を**削除**し、呼び出し 1 箇所（`context.rs:769`）を `record_selection` にする。`record_selection` は「該当語があれば番号を進め、なければ作る」ので、登録の「新規 = 作る / 既存 = 置き換えて重複を作らない（REG-06）」と同じ操作になる。
- 登録側だけ直後に `save()` する現行の挙動（SIGKILL 後も残す D-182）は `finish_registration` に残す。通常確定は従来どおり sled の `flush_every_ms`（500ms）に任せる。
- 影響: 内側の再帰登録セッション（`RegistrationSession.inner`）が確定する語も同じ `UserDict` のカウンタを使うので、登録の途中で内側が確定した語（D-171）と最後に登録された単語の前後関係は通し番号で一貫する。

---

## 設計判断 4: `sort_candidates` / `merge_candidate` / `learn_pair`

| 対象 | 変更 | 注意 |
|---|---|---|
| `sort_candidates` | `frequency` 比較 → `last_selected` 比較（1 行）。doc の「selection frequency (descending)」を「most recently selected first」に | 骨格（`group_rank → match_stage → ... → tier → score`）は不変。**段の比較を新しい順より先に置く D-144 の位置は動かさない**（RANK-01 の回帰点） |
| `merge_candidate` | 名前のみ。同段 = 最大値、exact が後着 = exact 自身の値で置換、fuzzy が後着 = 触らない（D-147） | 最大値で畳むのは既に現行（結論 2）。新しく必要なのは「合算でない」ことを固定する既存テスト（`merge_candidate_folds_frequency_by_maximum_within_the_same_stage`）の名前変更だけ |
| `learn_pair` | **変更なし** | 先勝ち（段内）と、exact が後着のとき exact 自身の読みで置換（D-147）。MRU でも「どの読みに記録するか」は出どころ（D-32/D-33）で決まり、番号とは独立 |
| `tier` の畳み方 | 変更なし（最小値） | |

MRU になると学習済みの `last_selected` は事実上ユニークになる（0 を除く）ので、`sort_candidates` の `tier` / `score` の比較が効くのは「両方 0（どちらも未学習）」のときだけになる。段内の `tier` 比較（D-146「学習した tier 2 は未学習の tier 1 に勝つ」）は、新しい順を先に比べる現在の順序のまま成立する。

---

## ローマ字規則の追加（B3）

### 追加すべき規則（本家 `0f73ee9` の非 AZIK 表との機械比較。HIGH）

`emacs/sekka-roman-lib.el` の `sekka-kana->roman-alist-short`（AZIK 除外リスト `sekka-azik-exclude-list` を除く）から規則 583 本を抽出し、`romaji.rs` の `rule!` 151 本と突き合わせた。促音を含む規則（`kka` `ppya` `vva` など）は `try_convert` の同子音連続の汎用処理が既に同じ結果を出すので対象外。残る未収録は**ちょうど 32 本**で、PROJECT.md の列挙と一致する。

| 系列 | 規則 | 出力 |
|---|---|---|
| -ye 拗音（15） | `che`/`tye` `she`/`sye` `je`/`jye`/`zye` `dye` `kye` `gye` `nye` `hye` `bye` `pye` `mye` | ちぇ しぇ じぇ ぢぇ きぇ ぎぇ にぇ ひぇ びぇ ぴぇ みぇ |
| v 行（5） | `va` `vi` `vu` `ve` `vo` | `う゛ぁ` `う゛ぃ` `う゛` `う゛ぇ` `う゛ぉ`（`う` + U+309B。`kana_romaji.rs` の逆表と同じ 2 文字） |
| wh（3） | `whi` `whe` `who` | うぃ うぇ うぉ |
| その他（4+4+1） | `dyi` `thu` `dhu` `tyi` / `lya` `lyu` `lyo` `lwa` / `yi` | でぃ てぅ でぅ **ち** / ゃ ゅ ょ ゎ / ゐ |

### 要確認の差異（discuss-phase で決める。ユーザー決定の再審ではなく、PROJECT.md が出力を明記していない箇所）

1. **`tyi` の出力は本家では「ち」**（`("ち" "chi" "tyi" "ti" "ci")`）。SKK の慣習の「ちぃ」ではない。`dyi` も本家は「でぃ」（`("でぃ" "dyi" "dhi" "dci")`）で「ぢぃ」ではない。本家の表をそのまま写す方針なら `tyi`→ち、`dyi`→でぃ。
2. **既存規則と本家の食い違い（B3 の対象外のまま残る）**: `wi`/`we` は本家が「うぃ/うぇ」、現行は「ゐ/ゑ」。`dyu` は本家が「でぅ」（`("ぢゅ" "dyu")` と `("でぅ" "dyu" "dhu")` が衝突している）、現行は「ぢゅ」。B3 は `yi`→ゐ・`whi/whe/who` を足すだけで、これらは触らないという理解でよいか。
3. **PROJECT.md の列挙に無いが本家の非 AZIK 表にある**: c 行（`ca`→ちゃ `ci`→ち `cu`→ちゅ `ce`→ちぇ `co`→ちょ）、`wso`→うぉ（本家の綴り）。todo も `cye` は対象外としている。c 行を含めるかは範囲の判断（`ce` 等は todo の `cye` と同種の「ち行の別綴り」）。本家に `rye` は無い（`rrye` だけ）。
4. 本家の単独 `n`→ん・`q`→ん は、現行の `flush`/「`n` + 子音」処理が同じ結果を出すので不要。

### 状態機械への影響（コード読解、HIGH）

`try_convert` と `is_strictly_convertible` は、(1) `rule_map` の完全一致 → (2) `n` 処理 → (3) 同子音連続（促音） → (4) `rules` 総当たりの前方一致で待つ → (5) 一致なしなら先頭 1 文字を素通し、の順。規則表は `Vec` を総当たりで見るので、規則を足すだけで待ち状態が拡張される（状態機械の改修は不要）。

| 入力 | 現行 | 追加後 | 備考 |
|---|---|---|---|
| `v` | 規則の先頭文字ではないので即素通し（`v` が preedit に確定） | `va..vo` の前方一致で**待ち** | `k`/`s` などと同じ扱いに揃う。表示は romaji_buffer 経由で変わらず出る |
| `vi` `vu` など | `Symbol`（`is_strictly_convertible` が false） | `HiraganaConvertible` | `classify_input_shape` の分岐が変わる。小文字で `v` を含む英単語は元から崩れていたので退行ではない |
| `wh` | `wh` は前方一致なし → `w` を素通しして `h` を待つ | `whi/whe/who` の前方一致で待つ | `wha`・`whu`（本家で AZIK 除外）は行き止まり: `wは` のまま現行と同じ結果 |
| `ly` / `lw` | `l` は待ち（`la` 等）、`ly` で前方一致なし → `l` 素通し | `lya/lyu/lyo/lwa` の待ち | |
| `ty`・`dy`・`th`・`dh`・`ch`・`sh`・`jy`・`zy`・`ky`... | すでに待ち | `tyi`/`dyi`/`thu`/`dhu`/`che`/`she`/`jye`/`zye`/`kye` の完全一致が加わるだけ | 新しい待ち文字列は生まれない |
| `yi` | `y` 素通し + `い` | `ゐ` | 挙動が変わる（意図どおり） |
| `n` + 規則 | `ny` は待ち（`nya` 等で既存） | `nye` が加わるだけ | `n` + `v`/`w`/`l` は「`n` + vowel/`y`/`n` 以外 → ん + 子音を残す」の既存分岐のまま |
| `vv` `ww` `ll` | 促音 | 同じ（`vva`→`っう゛ぁ` は本家の `vva` と一致） | 促音の汎用処理が新しい子音にも効く |

完全一致と、より長い規則の前方一致が衝突する組は無い（新規則のどれも他の規則の接頭辞ではない）。

### `rule_map` の重複キーの罠（HIGH）

`RomajiConverter::new` は `rule_map.insert(rule.input.clone(), i)` で後勝ちに上書きする一方、`rules` の `Vec` は両方残す。**同じ入力綴りを 2 回 `rule!` するとエラーにならず、片方が黙って消える。** 本家の表自体が `dyu` で衝突している（上記 2.）ので、写し間違いが起きやすい。`build_romaji_rules()` の入力綴りの一意性を検査するユニットテスト（重複なら失敗）を同時に足す。

### `kana_romaji.rs` と索引は触らない（HIGH）

- `roman_index` はマスター辞書のビルド時（`dict_format.rs:304`）とユーザー辞書の `insert` で、**かな見出し**に `kana_to_hepburn` を掛けて作る。入力側の `romaji.rs` を通らない。あいまい検索はユーザーの**生のローマ字**と索引の正規ヘボンを JW で比べる（`fuzzy.rs` の長いコメント）。かな完全一致（`stem_kana` の辞書引き）の経路は `romaji.rs` で変換した結果を使うので、新規則が効くのはここ。
- 追加する 32 規則の出力かなを `kana_to_hepburn` に通すと、すべて ASCII だけの文字列になる（かなの素通しは起きない）。非正規形になるもの（`うぃ`→`ui`、`でぃ`→`di`、`てぅ`→`teu`、`ぢぇ`→`jie`）は、本家の逆表も同じ結果で、逐語移植の忠実性（D-57 のテストベクタ）を保つほうを優先する。
- よって **FORMAT_VERSION の bump も `master-dict.db` の再生成も不要**。もし将来 `kana_to_hepburn` に行を足すと索引の内容が変わり、bump と再ビルドが必要になる。**今回は足さない**ことを決定として固定する。
- 補助の保護策: 「新規則の出力を `kana_to_hepburn` に通しても非 ASCII が残らない」テストを 1 本（逆表との整合の機械的な検査。既存の非対称 `ti`→ち と `てぃ`→`ti` は触らない）。

---

## 推奨フェーズ分割とビルド順

2 つの機能は触るファイルが重ならない（MRU = `dictionary/`・`candidate.rs`・`context.rs`・dict tool・E2E、ローマ字 = `romaji.rs` のみ）。したがって順序は依存ではなくリスクで決める。**MRU を先、ローマ字を後を推奨**: MRU は移行（不可逆なユーザーデータ操作）と挙動の打鍵列の議論を含み、実機の目視で長く試したい。ローマ字は小さく独立で、単体テストが主体。

また、両フェーズの `covered_files` を**互いに交差させない**（MEMORY の「共有文書を covered_files に入れると milestone close が必ず override になる」）。ローマ字側は `romaji.rs` とそのテストだけ、README / data-model は MRU 側の docs プランに含める。

### Phase 12: MRU 学習（推奨 5 プラン）

| # | プラン | 内容 | 依存 |
|---|---|---|---|
| 12-01 | 機械的リネーム | `frequency` → `last_selected`（`u32` → `u64`）、`with_frequency` → `with_last_selected`、モックの `add_entry_with_frequency`。**意味は変えない**（`+1` のままでもテストが緑のはず）。3 層ゲートが無変更で通ることを確認 | なし |
| 12-02 | `UserDict` のカウンタと移動先頭化 | `next_seq`、`record_selection` の書き換え、`lookup`/`prefix_search` のキー、`record_registration` 削除と `finish_registration` の付け替え。`user_dict.rs` と `mod.rs` のテスト書き換え（上の表）、`context.rs` の絶対値テストの相対化 | 12-01 |
| 12-03 | 旧データの移行 | `open` の全値走査、旧形式検出（`serde_json::Value`）、全体順位の割り当て、`apply_batch`、`OpenOptions { migrate }`、`dump` の無移行化。移行テスト（旧 JSON を sled へ直接書いて `open` → 順位保存・冪等・壊れた値を消さない・`dump` が書かない）、`open` 時間の記録専用計測 | 12-02（`next_seq` 初期化を共有） |
| 12-04 | 候補順位とドキュメント | `sort_candidates` / `merge_candidate` の doc とテスト名の整理、D-144〜D-147 の位置づけの更新、context レベルの MRU テスト（赤化 5 回→石火 1 回で石火が先頭、あいまい段のクロス読み MRU、移行済み辞書で `Moto`/`Ato` の既存期待が不変）、`data-model.md`/`spec.md`/README | 12-02 |
| 12-05 | E2E と実機 | `test_word_registration.py:1290` の相対化、MRU の E2E（確定の入れ替わりと再起動後の保持）、可能なら旧形式の固定ファイルを使う移行の煙テスト（sled ディレクトリを fixture にしてコピーして使う）。隔離 fcitx5 での目視 UAT | 12-02, 12-03 |

要点:

- **12-01 を独立コミットにする**理由: 約 300 箇所の機械的置換が、意味の変更（12-02 以降）のレビューを埋もれさせるのを防ぐ。
- 12-03 を 12-02 と分けるのは、「通常の学習経路」と「不可逆なデータ移行」を別々に検証・差し戻しできるようにするため。
- 12-02 以降、`user_dict.rs` と `context.rs` は何度も触るので、同じフェーズ内でプランを逐次に積む（GSD は origin remote が無く逐次実行になる前提でも矛盾しない）。

### Phase 13: ローマ字規則の補完（推奨 2 プラン）

| # | プラン | 内容 |
|---|---|---|
| 13-01 | 規則と単体テスト | 32 規則（上記の要確認 1〜3 を discuss で決めた内容）、入力綴りの一意性テスト、規則ごとの `convert()` テスト（途中状態: `ty`/`wh`/`ly`/`lw`/`v` がバッファに残ること、`vva`、`nye`、`n`+`v`、`yi`）、`classify_input_shape` の変化の固定、新規則出力が `kana_to_hepburn` で非 ASCII を残さないテスト。`kana_romaji.rs`・FORMAT_VERSION は触らない |
| 13-02 | E2E の煙テストと実機確認 | `Tye` 相当の 1 本（`ちぇ` が候補/確定に出る）、`Vaiorin` 相当で `う゛ぁいおりん` がマスター辞書に当たる（SKK-JISYO.L の見出しが `う゛`）こと。実機での目視は任意 |

`vi`→`う゛ぃ` を辞書引きする経路について: SKK-JISYO.L の見出しは EUC-JP に `ゔ` が無いため `う゛`（`う` + U+309B）で、`kana_romaji.rs` の逆表と同じ。実装前に、フル辞書で `う゛ぁいおりん` のキーが存在すること、およびカタカナ候補の生成（`hiragana_to_katakana` は U+3041〜U+3093 だけを変換するので `゛`（U+309B）は変換されずに残る）が `ウ゛` になることを確認する。**v 行のカタカナ候補が `ヴ` にならない**点は B3 の範囲外だが、`Vi` のカタカナ表示に出るので todo として記録する（MEDIUM: コード読解のみ、実機未確認）。

---

## 避けるべきパターン

### アンチパターン 1: 閲覧ツールが移行を実行する
**何が悪いか:** `dump` が辞書を書き換える。fcitx5 停止中に診断で見ただけで形式が変わり、旧バイナリへ戻せなくなる。
**代わりに:** `migrate: false` の開き方を用意し、`dump` だけがそれを使う。

### アンチパターン 2: カウンタの取得を CAS クロージャの中で行う
**何が悪いか:** クロージャは競合時に再実行される。再実行ごとに番号を消費し、番号に穴が空く（実害は小さいが「全体で単調」の説明が崩れ、テストの `== 800` が成立しなくなる）。
**代わりに:** クロージャの外で 1 回取り、中では `max` で代入する。

### アンチパターン 3: 移行の割り当てを読みごとに独立させる
**何が悪いか:** D-145（あいまい段は読みをまたいで比べる）の移行前後の順位が変わる。
**代わりに:** 全体で頻度昇順に採番する。

### アンチパターン 4: 逆表 `kana_romaji.rs` に新規則に対応する行を足す
**何が悪いか:** 索引の内容が変わり、FORMAT_VERSION の bump とマスター辞書の再生成が必要になる。本家の逐語移植という忠実性（D-57）も崩れる。
**代わりに:** 触らない。整合は「非 ASCII が残らない」テストで機械的に守る。

### アンチパターン 5: `rule!` の追加で同じ入力綴りを 2 回書く
**何が悪いか:** `rule_map` が後勝ちで上書きし、`rules` の `Vec` には両方残るので前方一致は通る。気づかないまま片方の挙動が消える。
**代わりに:** 一意性のユニットテストを同時に入れる。

### アンチパターン 6: `learn_pair` を最大値畳みに揃える
**何が悪いか:** 学習が別の読みに記録される（既存の非対称は意図的）。MRU でも番号と出どころは独立。
**代わりに:** 触らない。

---

## 規模に関する考慮

| 懸念 | 千キー（現状想定） | 1 万キー | 10 万キー |
|---|---|---|---|
| `open` の全値走査（JSON パース + 移行検出） | 計測前の見積もりで 1 桁 ms 以下 | 数十 ms の見込み。**計測する** | 数百 ms の見込み。SC-006 に触れるなら移行検出を「旧形式マーカーキーで 1 回だけ」に変える |
| 初回の移行 Batch | 1 回・原子的 | 同左 | メモリ上に全エントリを持つ。1 万キーなら問題なし |
| `record_selection` | 1 キーの CAS + 番号 1 回 | 同左 | 同左（キー単位なので規模に依存しない） |
| カウンタ | `u64` で飽和なし | 同左 | 同左 |

ユーザー辞書は「選んだ語だけの疎オーバーレイ」（D-40）なので、規模の問題は実際には起きにくい。

## 信頼度

| 領域 | 信頼度 | 根拠 |
|---|---|---|
| `frequency` の読み書き箇所 | HIGH | grep と該当箇所の通読。C ABI/C++ は 0 件で確認 |
| A4 が既に最大値であること | HIGH | `context.rs:116-145` を読んだ。既存テスト名も `...folds_frequency_by_maximum...` |
| 移行方式（open・Batch・自己識別） | HIGH（設計）/ LOW（`open` 時間） | sled 0.34.7 の `apply_batch` と `generate_id` のソースを確認。時間は未計測 |
| ローマ字の 32 規則 | HIGH | 本家 `0f73ee9` の表を取得し、AZIK 除外リストを適用して機械比較 |
| 索引・FORMAT_VERSION 不要 | HIGH | `kana_romaji.rs`・`roman_index.rs`・`dict_format.rs:304` の呼び出し関係を確認 |
| 状態機械の影響 | HIGH | `try_convert`・`is_strictly_convertible`・`classify_input_shape` を読んだ。実機の打鍵確認はしていない |
| v 行のカタカナ候補が `ウ゛` になる | MEDIUM | `hiragana_to_katakana` の変換範囲の読解のみ |

## 出典

- 既存コード: `libsekka/src/{dictionary/mod.rs,dictionary/user_dict.rs,candidate.rs,context.rs,romaji.rs,kana_romaji.rs,roman_index.rs,conversion.rs,fuzzy.rs,capi.rs}`、`libsekka/bin/sekka-dict-tool.rs`、`fcitx5-sekka/src/sekka.cpp`、`e2e/test_word_registration.py`、`e2e/test_learning_persistence.py`、`e2e/test_candidate_ranking.py`
- `.planning/PROJECT.md`、`.planning/todos/pending/2026-09-28-switch-learning-to-mru.md`、`.planning/todos/pending/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md`
- 本家 `kiyoka/sekka` `0f73ee9` `emacs/sekka-roman-lib.el`（`sekka-kana->roman-alist-short`、`sekka-azik-exclude-list`）: https://raw.githubusercontent.com/kiyoka/sekka/0f73ee9/emacs/sekka-roman-lib.el （HIGH、機械比較に使用）
- sled 0.34.7 ソース（`~/.cargo/registry`）: `Tree::apply_batch`（`tree.rs:376`）、`Db::generate_id`（`db.rs:240-250`）（HIGH）
