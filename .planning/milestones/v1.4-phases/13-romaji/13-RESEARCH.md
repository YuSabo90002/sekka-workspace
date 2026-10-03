# Phase 13: ローマ字規則の補完 - Research

**Researched:** 2026-10-03
**Domain:** Rust 製の状態機械 `RomajiConverter`（`libsekka/src/romaji.rs`）の規則表に 46 規則を足し、`wi`/`we` の出力を変え、カタカナ候補で「う゛」を 1 文字の「ヴ」に合成する。入力形の分類（`Symbol` → `HiraganaConvertible`）が広がることを単体テストと隔離 fcitx5 の E2E 煙テストで固定する。
**Confidence:** HIGH（現行ツリーの該当ファイルは全てこのセッションで読んだ。規則追加後の挙動は、現行ツリーの scratch コピーに 46 規則と `hiragana_to_katakana` の置換を当てて `cargo test` を全件通し、旧表と新表の `RomajiConverter` を並べた差分走査（28 文字 × 長さ 1〜4 の全 637,420 文字列）で実測した。E2E の期待値だけは、同じ入力を `SekkaContext` の公開 API に通した実測からの導出で、隔離 fcitx5 の実行はしていない）

<user_constraints>
## User Constraints (from CONTEXT.md)

> `.planning/phases/13-romaji/13-CONTEXT.md` の Decisions / Claude's Discretion / Deferred Ideas を逐語コピー。

### Locked Decisions

milestone 開始時の決定 R1〜R5（`REQUIREMENTS.md` の ROMA-01〜06）と研究の推奨（`research/SUMMARY.md` の未決事項 #1〜#5・#9・#10）を、このフェーズの実装決定として D 番号で引き直した（D-205〜D-210）。今回の discuss で新たに決めたのは D-211・D-212。

#### 追加する規則（ROMA-01・03・04・05）
- **D-205（追加する規則の一覧）:** 次を `rule!` で足す。すべて小文字だけで書く（大文字は `feed` が小文字化するので、`Tye`・`kaTye` のような先頭大文字・語中大文字でも同じ規則が効く）。
  - -ye 拗音（ROMA-01、`rye` を含む。R3）: `che`/`tye`→ちぇ、`she`/`sye`→しぇ、`je`/`jye`/`zye`→じぇ、`dye`→ぢぇ、`kye`→きぇ、`gye`→ぎぇ、`nye`→にぇ、`hye`→ひぇ、`bye`→びぇ、`pye`→ぴぇ、`mye`→みぇ、`rye`→りぇ
  - w 系（ROMA-03）: `whi`→うぃ、`whe`→うぇ、`who`→うぉ。ゐ／ゑ は `yi`/`wyi`→ゐ、`wye`→ゑ
  - -yi 系（ROMA-04。R1 (b)）: `kyi`/`gyi`/`syi`/`zyi`/`jyi`/`tyi`/`dyi`/`nyi`/`hyi`/`byi`/`pyi`/`myi`/`ryi`→きぃ／ぎぃ／しぃ／じぃ／じぃ／ちぃ／ぢぃ／にぃ／ひぃ／びぃ／ぴぃ／みぃ／りぃ
  - t/d 系（ROMA-04。R1 (b)）: `thu`→てゅ、`dhu`→でゅ（本家の てぅ／でぅ ではなく他3 IME に寄せる）
  - `l` 小書き（ROMA-05）: `lya`/`lyu`/`lyo`/`lwa`→ゃ／ゅ／ょ／ゎ
- **D-206（`wi`/`we` を変える。R2 (b) / ROMA-03）:** `wi`→うぃ、`we`→うぇ に変える（現行は ゐ／ゑ）。既存規則の出力を変えるのはこの2本だけ。ゐ／ゑ は D-205 の `yi`/`wyi`/`wye` で打つ。
- **D-207（v 行の字形とヴ合成。R5 (b) / ROMA-02）:** `vu`/`va`/`vi`/`ve`/`vo`→う゛／う゛ぁ／う゛ぃ／う゛ぇ／う゛ぉ。「う゛」は U+3046 U+309B（間隔つき濁点）の2文字で、U+3094 の `ゔ` や結合濁点 U+3099 は使わない（マスター辞書・SKK-JISYO.L の見出しの字形と一致させる。取り違えると完全一致が黙って外れる）。カタカナ候補では `hiragana_to_katakana` が +0x60 の前に「う゛」を1文字の「ヴ」（U+30F4）へ置き換える（`Vaiorin` のカタカナ候補が「ヴァイオリン」）。ひらがな候補・読み（ユーザー辞書の見出し）は「う゛」の2文字のまま。単体テストでコードポイントを assert する。本家は未対応なので、これはこの実装の上乗せ。

#### 変えないもの・足さないもの（ROMA-06）
- **D-208（足さない規則と触らないコード）:** `c` 行（`ca` 等）と `cye` は足さない（R4。Mozc は `ca`→か で意味が逆。todo に `cye` が挙がっていたが対象外）。`wha`/`whu`/`ye` は足さない（ROMA-F1）。促音の特例行は足さない（`ttye`→っちぇ、`jje`→っじぇ、`vva`→っう゛ぁ、`wwhe`→っうぇ は現行の同一子音の汎用規則で動く。テストで確かめる）。`try_convert`/`is_strictly_convertible` の本体、逆表 `kana_romaji.rs`、マスター辞書の `FORMAT_VERSION` と再生成には触らない。
- **D-209（`dyu` は ぢゅ のまま、同綴りの規則を作らない）:** `rule_map` は後勝ち（本家は先勝ち）なので、本家に合わせて写すと `dyu` が変わりうる。`dyu`→ぢゅ を維持する。`rule_map` の構築で同じ綴りの規則が2本あると片方が黙って消えるので、規則の入力綴りが一意であることを単体テストで固定する（現行 151 規則に重複は無い）。
- **D-210（既存規則の出力不変の確かめ方）:** 現行 151 規則の入力すべてについて、変更前の `convert()` の出力をスナップショットとしてテストに持ち、変更後と全件比較する（`wi`/`we` だけ期待値を変える）。規則の追加で前方一致が広がり、`kyi`（現行 `kyい`）・`she`（現行 `sへ`）などの中間状態が変わることは意図した変化として個別の期待値で固定する。

#### 文書（今回の discuss）
- **D-211（`wi`/`we` の変更を fcitx5-sekka の README に書く）:** `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「操作」の節に、v1.4 で `wi`/`we` が うぃ／うぇ になり、ゐ／ゑ は `yi`（または `wyi`）／`wye` で打つことを短く書く。`libsekka/README*.md`・`spec.md`・`data-model.md` は Phase 12 の covered_files なので触らない（ROADMAP の「Phase 13 は文書を触らない」は Phase 12 の VERIFICATION を stale にしないための制約で、fcitx5-sekka の README は Phase 12 の covered_files に入っていないので、この追加はその趣旨に反しない）。ほかの新規則（追加のみで既存の打ち方を変えないもの）は README に列挙しない。

#### 小文字入力の分類の変化（今回の discuss）
- **D-212（小文字の英単語が Ctrl-J でひらがな候補になる範囲の拡大を受け入れる）:** 規則の追加で `is_strictly_convertible` の前方一致が広がり、小文字だけの入力のうち新規則だけで綴りきれるもの（`java`→じゃう゛ぁ、`live`→ぃう゛ぇ、`video`→う゛ぃでお、`she`→しぇ など）は、`Symbol`（記号の完全一致＋全角・半角英字）から `HiraganaConvertible`（ひらがな優先＋あいまい検索）に移る。Ctrl-J を押したときの第1候補が全角英字からひらがなに変わるが、これを受け入れる。英単語の特別扱いはしない（`tea`→てあ など既存の振る舞いと同じ性質）。半角英字は Ctrl-L で選べ、候補の中に残る。Ctrl-J を押さずに打つ場合は変わらない。末尾に綴りきれない子音が残る語（`vim`）は `Symbol` のまま。`classify_input_shape` の単体テストにこの移動を足し、E2E で `java` の挙動を1件固定する。

### Claude's Discretion
- 規則の `romaji.rs` 内での置き場所（既存の節に混ぜるか新しい節を作るか）とコメントの書き方。
- スナップショットの持ち方（テスト内の定数表か、生成した期待値の配列か）。
- `hiragana_to_katakana` の置換の実装（文字列置換を先にかけるか、文字列走査で `う`＋`゛` を見るか）。`hiragana_to_katakana` は `katakana_candidate` からしか呼ばれていないので、変更の影響はカタカナ候補だけに閉じる。
- 単体テストを「小文字のみ」「先頭大文字」「語中大文字（送りあり）」の3形でどこまで網羅するか（少なくとも `tye`/`Tye` と v 行の1本は3形で）。
- E2E 煙テストのファイル名とテスト名（新規ファイル1つ。`conftest.py` は触らない）。`Vaiorin` は Ctrl-J のあと Ctrl-K でカタカナ候補を選んで「ヴァイオリン」を確かめる。
- プランの分け方（研究案は 13-01 規則と単体テスト・ヴ合成／13-02 E2E 煙テストと README）。

### Deferred Ideas (OUT OF SCOPE)
- ROMA-F1: `wha`/`whu`、`ye`（いぇ）
- ROMA-F2: 逆表 `kana_romaji.rs` の非対称（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い、3文字キー `う゛ぁ` 等が到達不能）の解消。マスター辞書の再生成と同時に行う。それまで新しい読みはあいまい一致で拾いにくい（完全一致には影響しない。あいまい一致で当たることを期待するテストは書かない）
- `c` 行・`cye`（R4 で不採用）、`ゔ`（U+3094）で v 行を出すこと

Reviewed Todos (not folded): Claude Code chat input loses committed text when a non-printable key is forwarded right after the commit（ローマ字規則と無関係）／ Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first（RANK-F1 系、範囲外）／ Decide phase branch model and restore worktree isolation without origin（ツール、範囲外）。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ROMA-01 | -ye 拗音 16 綴りを打てる（`rye` を含む） | `rule!` を 16 本足すだけで成立する。scratch で `tye`→ちぇ、`kanye`→かにぇ など 16 本すべてを実測。`n`＋`y` は `try_convert` が「ん」にしないので `nye` も効く（romaji.rs:128-134）。Pattern 1 の配置表 |
| ROMA-02 | v 行 5 規則（ひらがなは「う゛」2文字）。カタカナ候補は 1 文字の「ヴ」 | `rule!` 5 本（出力は `\u{…}` エスケープで書く）＋ `hiragana_to_katakana` に `.replace("\u{3046}\u{309B}", "\u{30F4}")` を +0x60 の前に 1 行。scratch で `Vaiorin`→ひらがな `う゛ぁいおりん`／カタカナ `ヴァイオリン` を `SekkaContext` 経由で実測（Code Examples 2・3） |
| ROMA-03 | w 系（`whi`/`whe`/`who`）、`wi`/`we` の出力変更、ゐ／ゑ の新しい打ち方（`yi`/`wyi`/`wye`） | 既存 2 行の出力を書き換え、新規 6 本。変わるのは `wi`/`we` の 2 件だけであることを 151 件のスナップショット照合で実測（Pattern 3） |
| ROMA-04 | -yi 系 13 本と `thu`/`dhu` | 新規 15 本。`yi`→ゐ を足す副作用で `kyi` が `kゐ` になる件は、13 本を足すことで消える。ただし `xyi`/`lyi`/`fyi`/`vyi`/`cyi`/`qyi` は `x`＋ゐ のようになる（Open Question 1） |
| ROMA-05 | `lya`/`lyu`/`lyo`/`lwa` | 新規 4 本。`xya`/`xyu`/`xyo`/`xwa` と対になる |
| ROMA-06 | `wi`/`we` 以外の既存規則の出力が不変。`dyu`→ぢゅ のまま、`c` 行なし。同綴りの規則の黙った消失が無い | (1) 151 件スナップショット（現行ソースから機械生成、新表との照合で差は `wi`/`we` の 2 件のみを実測）。(2) `rule_map.len() == rules.len()`（現行 151 = 151、追加後 197 = 197 を実測）。(3) `dyu`・`ca` 系の明示 assert |
| TEST-06 | 追加規則を `convert()` の単体テストと E2E の煙テストで固定し、3層ゲートを通す | 単体は Pattern 1〜4、E2E は新規 `e2e/test_romaji_rules.py`（Code Examples 5）。ゲートの前に必ず `workflow.build_command` を走らせる（`sekka_addon_fresh` が古い `.so` を弾く） |
</phase_requirements>

## Summary

このフェーズの本体は `libsekka/src/romaji.rs` の `build_romaji_rules()` への `rule!` 追加（現行 151 本 → 197 本、`wi`/`we` の出力変更 2 本を含む）と、`libsekka/src/candidate.rs` の `hiragana_to_katakana` への 1 行である。`try_convert` / `is_strictly_convertible` の本体は変更不要で、どちらも規則表を共有して前方一致を `starts_with` 走査で見る（romaji.rs:160-163, 233-236）ので、規則を足せば自動で追従する。scratch コピーに 46 規則と置換 1 行を当てて `cargo test` を全件通したところ、**既存の単体テストは 1 件も壊れなかった**（lib 423 件 passed・1 ignored、bin 21 件 passed。追加前の現行ツリーと同数）。E2E と C++ のテストが打つローマ字（`ka`・`Kanji`・`Nihongo`・`kanJi`・`OkonaU`・`nihongo` など）も、e2e/*.py の引用符付き文字列 227 件を旧表・新表で比べた結果、変換結果・分類が変わるのは `with`・`reqwest`・`convert` など**キー入力ではない文字列**だけだった。

実測で分かった要点が 3 つある。(1) 旧表と新表の差分走査（長さ 1〜4）で、**`is_strictly_convertible` の変化はすべて `false → true`**（3,048 件）で、`true → false` は 0 件。規則を足しても今まで `HiraganaConvertible` だったものが `Symbol` に落ちることは無い。(2) 変換結果が変わる「最小の入力」は 35 綴り（ほかに、`yi` を部分文字列に含むため最小に数えられない -yi 系 13 本と `wyi`）で、すべて D-205/D-206 が名指しした規則か、それに伴う中間状態（`vv`→`っv`）に帰着する。それ以外の入力で出力が変わることは無い。(3) `yi`→ゐ を足すと、規則の無い `xyi`/`lyi`/`fyi`/`vyi`/`cyi`/`qyi` は「`x`＋ゐ」のようになる（今までは「`x`＋`y`＋い」）。これは D-205 の範囲の副作用で、テストで固定するかどうかは planner の裁量（Open Question 1）。

**Primary recommendation:** 13-01 を「ガードのテストを先に書いて現行表で緑にする（151 件スナップショット＋一意性）→ 規則 46 本を足して `wi`/`we` の期待値だけ更新する → `hiragana_to_katakana` の置換 → `classify_input_shape` のテスト」の順にし、13-02 で新規 `e2e/test_romaji_rules.py`（`tye`・`Vaiorin`・`java`・`vim`）と `fcitx5-sekka` の README 2 本を書く。毎プランのゲートの前に `workflow.build_command` を走らせる。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| ローマ字 → かな規則表 | libsekka `romaji.rs`（Rust） | — | 規則表の唯一の所有者。C ABI・C++ は規則を知らない（`fcitx5-sekka/src` は変更しない） |
| 入力形の分類（`Symbol` ↔ `HiraganaConvertible`） | libsekka `conversion.rs::classify_input_shape` | `romaji.rs::is_strictly_convertible` | 分類は規則表の前方一致の副産物。コードは変えず、テストだけ足す |
| 大文字位置による変換種別・送り仮名の分割 | libsekka `conversion.rs`（`analyze_input` / `split_okuri`） | `context.rs::build_candidate_list` | `feed` は小文字化するだけ（romaji.rs:65-69）。語幹と送り仮名は別々にかなへ直る（context.rs:1280-1286） |
| カタカナ候補の「ヴ」合成 | libsekka `candidate.rs::hiragana_to_katakana` | — | `katakana_candidate` からしか呼ばれない（candidate.rs:223）ので影響はカタカナ候補に閉じる |
| 逆表（かな → ヘボン式、索引用） | libsekka `kana_romaji.rs` | — | **触らない**（D-208）。順方向と非対称のまま（ROMA-F2 へ持ち越し） |
| 操作の説明（`wi`/`we` の変更） | `fcitx5-sekka/README.md`・`README.en.md` | — | Phase 12 の covered_files に入っていない唯一の文書の置き場（D-211） |
| 候補の並び（MRU・段） | libsekka `candidate.rs::sort_candidates` | — | 触らない。Phase 12 の成果物 |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust std のみ | rustc/cargo 1.96.0-nightly（`cargo --version` 実測）。`libsekka/clippy.toml` は `msrv = "1.70.0"` | 規則表は `Vec<RomajiRule>` と `HashMap<String, usize>`。ヴ合成は `str::replace` | 既存の構造に `rule!` 行を足すだけで、新しい依存は要らない |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| tempfile | `tempfile = "3"`（dev-dependency、`libsekka/Cargo.toml` で確認） | 既存の単体テスト用 | このフェーズでは使わない |
| pytest + jeepney | pytest（`e2e/` の既存）、jeepney 0.9.0（`python3 -c "import jeepney"` で確認） | 隔離 fcitx5 の E2E | 13-02 の新規ファイルで既存ヘルパーを使う |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `str::replace` を `chars().map` の前にかける | 文字列走査で `う`＋`゛` を見る | 走査版は 1 パスだが `Peekable` が要り、`ぁ`〜`ん` の範囲判定と二重になる。`replace` は 1 行で、`う゛` が `ヴ` 以外の語境界をまたぐ心配が無い（U+309B は単独で意味を持つ文字）。**`replace` を採る**（Claude's Discretion） |
| `rule!` のテスト用スナップショットを手で書く | 現行ソースから機械生成 | 手書きは転記ミスで「スナップショットが現行と違う」事故になる。**生成する**（Pattern 3） |

**Installation:** なし（`Cargo.toml` 無変更）。

**Version verification:** 新規パッケージが無いので registry 照会は不要。

## Package Legitimacy Audit

このフェーズは外部パッケージを一切追加しない（`Cargo.toml` 無変更）。監査対象なし。

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| （追加なし） | — | — | — | — | — | — |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 打鍵（大文字は保持、小文字化しない）
   │  "Vaiorin" / "tye" / "java" / "kaTye"
   ▼
 SekkaContext::process_key  ──▶ romaji_buffer（生の綴りのまま溜める。変換は Ctrl-J まで走らない）
   │
   │ Ctrl-J
   ▼
 classify_input_shape(raw)                       conversion.rs:149-172
   ├─ 大文字あり ─────────────▶ CaseBased ─────────┐
   ├─ 数字のみ／数字始まり ────▶ NumberOnly/Prefixed │（このフェーズで変わらない）
   ├─ is_strictly_convertible ─▶ HiraganaConvertible ┤  ◀── 規則を足すと false→true になる入力が増える（D-212）
   │    （規則表の完全一致→n+子音→促音→前方一致）     │
   └─ それ以外 ───────────────▶ Symbol（辞書の完全一致→全角→半角）
                                                    ▼
 build_candidate_list（context.rs:1274-1304）: CaseBased / HiraganaConvertible
   split_okuri(raw, okuri_position) → 語幹・送り仮名（別々に小文字化）
   romaji_to_kana(語幹) / romaji_to_kana(送り仮名)  = RomajiConverter::feed を全文字に流して flush
        └─ 規則表 197 本（rule_map: HashMap、同綴りは後勝ち）                  ◀── ここに 46 本足す
   lookup_dictionary(...)  + hiragana_candidate(full_kana)
                           + katakana_candidate(full_kana) ─ hiragana_to_katakana ◀── 「う゛」→「ヴ」を足す
                           + 全角英字 + 半角英字
   sort_candidates(group_rank → 段 → last_selected → tier → score)（変更なし）
   ▼
 プリエディットに第1候補。Ctrl-J（2回目）で選び直し、Ctrl-K でカタカナ候補、Ctrl-L で半角英字候補
```

### Recommended Project Structure

```
libsekka/src/
├── romaji.rs        # 規則 46 本の追加、wi/we の出力変更、テスト（スナップショット・一意性・3形・コードポイント）
├── candidate.rs     # hiragana_to_katakana の 1 行、テスト（コードポイント、Vaiorin を SekkaContext 経由で）
└── conversion.rs    # classify_input_shape のテスト追加（D-212）と okurigana 境界のテスト
e2e/
└── test_romaji_rules.py   # 新規 1 ファイル。conftest.py・dbus_helpers.py は触らない
fcitx5-sekka/
├── README.md        # 「操作」に wi/we の注記（D-211）
└── README.en.md     # 同（Usage 節）
```

### Pattern 1: `rule!` の置き場所（Claude's Discretion の推奨）

**What:** 規則の照合は `rule_map`（`HashMap`）と全規則への `starts_with` 走査で、**表の中の順序は結果に影響しない**（同綴りの重複があるときだけ後勝ちで影響する）。したがって置き場所は読みやすさだけで決めてよい。`wi`/`we` は元の行（romaji.rs:338-339、WA 行）をその場で書き換え、新規は次の節に分けて足す。 `[VERIFIED: libsekka/src/romaji.rs:50-52 の rule_map 構築と :109, :160-163 の照合を読んだ]`

**配置表（現行行番号は HEAD `087c7a0`）:**

| 場所 | 追加・変更 | 本数 |
|------|-----------|------|
| WA 行（:336-340）の `wi`/`we` | 出力を `うぃ`/`うぇ` へ。コメントに「v1.4: ゐ/ゑ から変更。ゐ/ゑ は yi/wyi/wye」 | 変更 2 |
| PYA 行（:443-446）の後に新節 `Youon: -ye` | `che tye she sye je jye zye dye kye gye nye hye bye pye mye rye` | 16 |
| 続けて新節 `Youon: -yi` | `kyi gyi syi zyi jyi tyi dyi nyi hyi byi pyi myi ryi` | 13 |
| 続けて新節 `W row extensions` | `whi whe who`、`yi wyi wye`（ゐ/ゑ の新しい打ち方） | 6 |
| 続けて新節 `V row`（U+3046 U+309B） | `vu va vi ve vo`。出力は `\u{3046}\u{309B}` エスケープで書く（Pitfall 1） | 5 |
| Small kana 節（:448-466）の `xwa` の後 | `lya lyu lyo lwa` | 4 |
| Special combinations 節（:478-479）の `thi`/`dhi` の後 | `thu dhu` | 2 |
| **合計** | 151 + 46 = **197** 本（scratch で `rule!` 行を数えて 197、入力綴りの一意数も 197 を実測） | 追加 46 |

### Pattern 2: 3 層の防御テスト（D-209 / D-210）

**What:** 規則の追加は (a) 同綴りの重複、(b) 既存規則の出力変化、(c) 中間状態の変化、の 3 種類の黙った退行を起こしうる。それぞれ別のテストで固定する。

1. **一意性（D-209）:** `RomajiConverter::new()` の直後に `conv.rule_map.len() == conv.rules.len()`（`rule_map` は `HashMap::insert` で作るので、重複があると map のほうが小さくなる）。あわせて `rules.len() == 197` を assert して「何本あるか」も固定する。`[VERIFIED: romaji.rs:50-52 を読んだ。重複なしの現行は 151 = 151、新表は 197 = 197 を scratch で実測]`
2. **既存規則の不変（D-210）:** Pattern 3 のスナップショット。
3. **中間状態（D-210）:** 意図して変わる入力を個別の期待値で固定する（下の「実測した中間状態の変化」）。

### Pattern 3: 現行 151 件のスナップショットの作り方（D-210）

**What:** スナップショットは **現行ソースから機械生成**し、**規則を足す前**にテストへ入れる。先に現行表で緑にしてから規則を足し、`wi`/`we` の期待値だけを書き換えるので、ガードが本当に効くこと（規則を 1 本いじると赤になる）を作業中に確認できる。

**生成コマンド（実行して 151 行が出ることを確認済み。コミット `087c7a0` に固定するので、Phase 13 の最初のコード変更より前なら何度流しても同じ）:**

```bash
cd "$(git rev-parse --show-toplevel)" && git show 087c7a0:libsekka/src/romaji.rs | python3 -c "
import re,sys
s=sys.stdin.read()
a=s.index('fn build_romaji_rules'); b=s.index('#[cfg(test)]')
pairs=re.findall(r'^    rule!\(\"([^\"]+)\", \"([^\"]+)\"\);',s[a:b],re.M)
assert len(pairs)==151
print('const LEGACY_RULES: [(&str, &str); %d] = [' % len(pairs))
for i,o in pairs: print('    (\"%s\", \"%s\"),' % (i,o))
print('];')
"
```

**実測した性質（旧表 = 現行ツリーの `romaji.rs`、新表 = 46 規則追加後）:**

- 151 件すべてで、旧表の `convert(input) == rule の出力`（不一致 0）。つまりスナップショットは「規則表そのもの」と一致する。`[VERIFIED: scratch で旧 RomajiConverter に 151 入力を流した]`
- 3 引数形の `rule!(入力, 出力, 残り)` は現行表に 0 本（上の正規表現が 151 本ちょうどを拾い、3 引数形のパターンでの再走査でも 0 本）。**スナップショットは 2 引数形だけで足りる。**
- 新表で出力が変わるのは `wi`（ゐ→うぃ）と `we`（ゑ→うぇ）の **2 件だけ**。`[VERIFIED: scratch で新 RomajiConverter に同じ 151 入力を流した]`
- テストの形: `LEGACY_RULES` の全件で `convert(input)` が期待と一致（`wi`/`we` は別表 `CHANGED_RULES = [("wi","うぃ"),("we","うぇ")]` の値を使う）。あわせて全件で `is_strictly_convertible(input)` が `true` のまま、を assert する。

### Pattern 4: 3 形テスト（Claude's Discretion の推奨）

`feed` が小文字化する（romaji.rs:65-69）ので、`romaji.rs` の `convert()` ヘルパーで確かめられるのは「大文字でも同じ規則が効く」ことまで。**語幹と送り仮名の分割は `conversion.rs::split_okuri` の仕事**（context.rs:1280-1286）なので、送りありの 3 形目は `conversion.rs` のテストで「`analyze_input` → `split_okuri` → 各部分を `convert`」の形にする。

| 形 | 入力 | 期待 | 置き場 |
|----|------|------|--------|
| 小文字のみ | `tye` | ちぇ | `romaji.rs` `convert()` |
| 先頭大文字 | `Tye` | ちぇ（`feed` が小文字化。分類は `CaseBased`、モード `KanjiConvert`） | `romaji.rs`（`convert`）＋ `conversion.rs`（分類） |
| 語中大文字（送りあり） | `kaTye` | `split_okuri` が語幹 `ka`・送り `tye` に割る → `か` ＋ `ちぇ` | `conversion.rs` |
| v 行 3 形 | `va` / `Va` / `kaVa` | `\u{3046}\u{309B}\u{3041}` / 同 / `か`＋同 | 同上 |

**既知の境界（テストで固定しない）:** `TYE` のように語中に大文字が混ざると語幹 `t`・送り `ye` に割れて規則をまたげない。現行と同じ挙動で後退ではない（PITFALLS Pitfall 20）。

### 実測した中間状態の変化（D-210 の「個別の期待値」）

旧表と新表で `convert()` を並べた**最小の差分**（`kyi`〜`ryi` の 13 本と `wyi` は `yi` を含むため最小の一覧からは外れるが、表では別行に載せた。他のすべての入力は、これらのどれかを部分文字列に含むときだけ変わる。長さ 4 までの差分 25,078 件のうち、長さ 3 以下の差分に含まれない長さ 4 の差分は 0 件）。`[VERIFIED: scratch の旧表・新表差分走査]`

| 入力 | 現行 | 追加後 | 意図 |
|------|------|--------|------|
| `che` / `tye` / `sye` / `she` / `je` / `jye` / `zye` / `dye` / `kye` / `gye` / `nye` / `hye` / `bye` / `pye` / `mye` / `rye` | `cへ` / `tyえ` / `syえ` / `sへ` / `jえ` / `jyえ` / `zyえ` / `dyえ` / `kyえ` … | ちぇ / ちぇ / しぇ / しぇ / じぇ / じぇ / じぇ / ぢぇ / きぇ … | D-205 |
| `vu` `va` `vi` `ve` `vo` | `vう` `vあ` `vい` `vえ` `vお` | `う゛` `う゛ぁ` `う゛ぃ` `う゛ぇ` `う゛ぉ` | D-205/D-207 |
| `wi` / `we` | ゐ / ゑ | うぃ / うぇ | D-206 |
| `whi` / `whe` / `who` | `wひ` / `wへ` / `wほ` | うぃ / うぇ / うぉ | D-205 |
| `yi` / `wyi` / `wye` | `yい` / `wyい` / `wyえ` | ゐ / ゐ / ゑ | D-205 |
| `kyi` … `ryi`（13 本） | `kyい` … | きぃ … | D-205（`yi` の副作用 `kゐ` を作らない） |
| `thu` / `dhu` | `tふ` / `dふ` | てゅ / でゅ | D-205 |
| `lya` / `lyu` / `lyo` / `lwa` | `lや` / `lゆ` / `lよ` / `lわ` | ゃ / ゅ / ょ / ゎ | D-205 |
| `vv` | `vv` | `っv`（`v` は次の文字待ちでバッファに残る） | 同一子音の汎用促音規則が `v` にも効く（D-208）。`vva`→`っう゛ぁ` |

**促音の特例行は不要（D-208 の確認）:** `ttye`→`っちぇ`、`jje`→`っじぇ`、`vva`→`っう゛ぁ`、`wwhe`→`っうぇ`（scratch で実測。`ccha`→`っちゃ`、`ddyu`→`っぢゅ` も現行どおり）。

**変わらないことを確認した例（テストに入れてよい）:** `dyu`→ぢゅ、`dya`→ぢゃ、`dyo`→ぢょ、`ca`→`cあ`、`ce`→`cえ`、`ci`→`cい`、`wha`→`wは`、`whu`→`wふ`、`ye`→`yえ`、`wo`→を、`thi`→てぃ、`dhi`→でぃ、`tha`→`tは`、`xwa`→ゎ、`nnye`→`んyえ`（`nn` が先に「ん」を消費する。ROMA-F1 の `ye` が無いため `yえ` が残る）、`n'ye`→`んyえ`。

### Pattern 5: 入力形の分類の変化（D-212）

**実測（`is_strictly_convertible`、旧 → 新）:**

| 入力 | 旧 | 新 | 備考 |
|------|----|----|------|
| `java` | false | **true**（`じゃう゛ぁ`） | Symbol → HiraganaConvertible |
| `live` | false | **true**（`ぃう゛ぇ`） | 〃 |
| `love` | false | true（`ぉう゛ぇ`） | 〃 |
| `video` | false | **true**（`う゛ぃでお`） | 〃 |
| `vision` / `violin` | false | true | 〃 |
| `she` / `che` / `dye` / `thule` | false | true | 〃 |
| `vim` | false | **false**（`う゛ぃm`） | `m` が綴りきれない → Symbol のまま |
| `vivid` / `view` / `level` / `web` / `weekend` | false | false | 末尾が綴りきれない |
| `the` / `cat` / `cafe` / `type` / `style` / `tyler` | false | false | 変わらない |
| `wine` | true（`ゐね`） | true（`うぃね`） | もとから HiraganaConvertible。**読みが変わる**（`wi` の変更） |
| `tea` / `change` / `dyu` / `ya` | true | true | 変わらない |

**不変条件（実測）:** 28 文字（`a-z`・`-`・`'`）の長さ 1〜4 すべてで、分類の変化は `false → true` の 3,048 件だけ。`true → false` は 0 件。

**第1候補の見た目（`SekkaContext` 経由の実測、辞書なし）:** `java`→第1候補 `じゃう゛ぁ`（候補列は ひらがな／`ジャヴァ`／`ｊａｖａ`／`java`）、Ctrl-L のあとのプリエディット `java`。`vim`→第1候補 `ｖｉｍ`（候補列は `ｖｉｍ`／`vim`）。`tye`→`ちぇ`／`チェ`／`ｔｙｅ`／`tye`。`Tye`→`ちぇ`（全角英字は `Ｔｙｅ`、半角は `Tye`）。`she`→`しぇ`／`シェ`。

### Anti-Patterns to Avoid
- **スナップショットの手書き:** 転記ミスで現行と食い違う。必ずコミット固定の生成コマンドから作る。
- **規則を足したあとでスナップショットを作る:** 新表から作ると `wi`/`we` の退行を検出できない。**足す前に**テストへ入れる。
- **「う゛」を文字リテラルで書く:** `ゔ`（U+3094）や結合濁点（U+3099）と見分けが付かず、エディタや整形で化けると完全一致が黙って外れる。`\u{3046}\u{309B}` のエスケープで書く（Pitfall 1）。
- **`context.rs` にテストを足す:** `context.rs` は Phase 12 の covered_files。`SekkaContext` を通す確認は `candidate.rs` / `conversion.rs` のテストか E2E に置く（`SekkaContext::new` / `process_key` / `select_katakana` / `get_preedit` は公開 API）。
- **`c` 行・`cye`・`wha`・`ye` を足す:** D-208 / ROMA-F1 で対象外。
- **逆表 `kana_romaji.rs` を「ついでに」直す:** D-208。マスター辞書の再生成が要る。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 促音（`ttye`→`っちぇ`） | 規則ごとの `っ` 特例行（本家は約 100 行持つ） | 現行の同一子音の汎用規則（romaji.rs:143-157） | 本家の表を写すと状態機械と二重になる。scratch で `ttye`/`jje`/`vva`/`wwhe` が汎用規則で動くことを実測 |
| 「う゛」→「ヴ」 | `ヴァ` `ヴィ` などの組ごとの変換表 | `replace("\u{3046}\u{309B}", "\u{30F4}")` を +0x60 の前に 1 回 | `ぁぃぇぉ` は +0x60 が正しく `ァィェォ` にするので、「う゛」だけ置換すれば `ヴァ`〜`ヴォ` が全部出る（`う゛ぁいおりん`→`ヴァイオリン` を実測） |
| 同綴り重複の検出 | 入力綴りを集めて自前で重複走査 | `rule_map.len() == rules.len()` | `rule_map` が既に `insert` で一意化している |
| 旧表の「正解」 | 現行表を目で見て期待値を書く | 現行ソースからの機械生成（Pattern 3） | 151 件の転記ミスを防ぐ |
| 3 形の送り仮名分割 | テスト内で自前の分割 | `analyze_input` / `split_okuri`（conversion.rs:60, 203） | 本番の分割と同じ経路で確かめる |

**Key insight:** このフェーズの仕事の大半は「表に行を足す」ことで、難しいのは**足した結果が既存の入力を黙って変えないことの証明**である。証明の手段は 3 つ（一意性・151 件スナップショット・実測した中間状態の個別期待値）で、どれも新しい仕組みを作らずに済む。

## Runtime State Inventory

このフェーズはリネーム／移行ではないが、`wi`/`we` は**既存の打鍵の結果を変える**ため、保存済みデータへの影響を確認した。

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | ユーザー辞書・マスター辞書のキーは**かな**の読み（ローマ字ではない）。`wi` で打った読みは変換時に `romaji_to_kana` を通ってから辞書を引く（context.rs:1280-1291 を読んだ）。過去に `wi` で登録した語の読みは `ゐ…` のまま辞書に残る。 | 移行不要。ただし**同じ語を引くには打鍵が `yi`（または `wyi`）に変わる**（D-211 の README の注記）。送りありの辞書キー末尾の英字は送り仮名ローマ字の先頭 1 文字（`w`）で、`wi`/`we` の変更では変わらない（PITFALLS Pitfall 20 の記述、`okuri_key_suffix` context.rs:58-65 を引用）。 |
| Live service config | None — fcitx5 の設定にローマ字規則は無い（規則は `romaji.rs` のコンパイル済み表） | なし |
| OS-registered state | None — 規則を含む常駐登録・タスクは無い | なし |
| Secrets/env vars | None | なし |
| Build artifacts | `.sekka-prefix/lib64/fcitx5/sekka.so` と `libsekka.so` は旧規則のまま。E2E は `sekka_addon_fresh` が mtime で古さを検査し、古ければ失敗する（`e2e/conftest.py` の `sekka_addon_fresh`） | 各プランのゲートの前に `workflow.build_command`（`cargo cinstall` → cmake → install）を走らせて `.so` を更新する |

## Common Pitfalls

### Pitfall 1: 「う゛」のコードポイントの取り違え
**What goes wrong:** `ゔ`（U+3094）や結合濁点（U+3099）、あるいは NFC/NFKC 正規化された形で出力すると、辞書の見出し（`う゛` = U+3046 U+309B）と一致せず、完全一致が黙って外れる。
**Why it happens:** 3 つの字形は見た目がほぼ同じ。エディタ・整形・コピペで化ける。
**How to avoid:** `rule!` の出力は `"\u{3046}\u{309B}"`、`"\u{3046}\u{309B}\u{3041}"` のようにエスケープで書く。コードポイントを assert するテストを置く（Code Examples 2）。逆表の `("う゛", "vu")` が U+3046 U+309B であることは `kana_romaji.rs:178` を読んで確認済み（`['U+3046', 'U+309B']`）。差分に U+3094 / U+3099 が混ざっていないことは `git diff | grep -nP '\x{3094}|\x{3099}'` が空で確かめる。
**Warning signs:** `Vaiorin` のカタカナ候補が `ウ゛ァイオリン` になる、またはユーザー辞書の見出しが SKK-JISYO.L の `う゛` と一致しない。

### Pitfall 2: スナップショットを規則追加の「後」に作る
**What goes wrong:** 新表から作ったスナップショットは `wi`→うぃ を「正解」としてしまい、退行を検出できない。
**How to avoid:** ガードのテスト（スナップショット・一意性）を**先に**書いて現行表で緑にし、そのあとで規則を足して、赤になる `wi`/`we` の 2 件だけを意図して書き換える（Pattern 3）。
**Warning signs:** スナップショットの `wi` の期待値が最初から `うぃ`。

### Pitfall 3: 最初に GREEN を見ないガード
**What goes wrong:** 一意性テストが「重複があっても通る」書き方（例: `rule_map.len() > 0`）だと何も守らない。
**How to avoid:** `rule_map.len() == rules.len()` と `rules.len() == 197`。規則を 1 本重複させて赤になることを手元で確かめる（作業中の使い捨て）。

### Pitfall 4: `yi` の副作用で「ゐ」が混入する
**What goes wrong:** `yi`→ゐ を足すと、規則の無い `xyi`/`lyi`/`fyi`/`vyi`/`cyi`/`qyi` が「`x`＋ゐ」のようになる（現行は `x`＋`y`＋`い`）。`kyi` 〜 `ryi` の 13 本は D-205 で足すので `kゐ` にはならない。
**Why it happens:** `try_convert` は一致しない先頭 1 文字を素通しして残りを再処理する（romaji.rs:170-172）ため、`yi` が単独で一致する。
**How to avoid:** 仕様どおりで直さない。13 本のテストで `kyi`→きぃ を固定する。`xyi`/`lyi` を ぃ にするかは Open Question 1（このフェーズでは足さない推奨）。
**実測:** `xyi`→`xゐ`、`lyi`→`lゐ`、`fyi`→`fゐ`、`vyi`→`vゐ`、`cyi`→`cゐ`、`qyi`→`qゐ`、`tsyi`→`tしぃ`。

### Pitfall 5: E2E の `.so` が古い
**What goes wrong:** `libsekka/src` を編集したあと `workflow.build_command` を走らせずに `pytest` を流すと、`sekka_addon_fresh` が「ビルド成果物が古い」で失敗する（E2E は `.sekka-prefix` の `sekka.so` を読む）。
**How to avoid:** ゲートは必ず `build_command` → `cargo test` → `ctest` → `pytest` の順（Validation Architecture のゲートコマンド）。README だけの編集はこの検査に影響しない（検査対象は `libsekka/src/**/*.rs` と `fcitx5-sekka/src/**/*`）。

### Pitfall 6: Phase 12 の covered_files を触る
**What goes wrong:** Phase 12 の `12-VERIFICATION.md` の `covered_files`（`libsekka/src/context.rs`、`libsekka/src/dictionary/mod.rs`、`libsekka/src/dictionary/user_dict.rs`、`libsekka/bin/sekka-dict-tool.rs`、`libsekka/examples/inspect-candidates.rs`、`libsekka/examples/make-legacy-user-dict.rs`、`libsekka/README.md`、`libsekka/README.en.md`、`specs/001-fcitx5-sekka-impl/data-model.md`、`specs/001-fcitx5-sekka-impl/spec.md`、`e2e/test_mru_learning.py`、`e2e/test_learning_persistence.py`、`e2e/test_user_dict_default_path.py`、`e2e/test_word_registration.py`、`e2e/test_candidate_ranking.py`、Phase 12 の PLAN/SUMMARY 12 本）を 1 バイトでも変えると Phase 12 の VERIFICATION が stale になる。`[VERIFIED: .planning/phases/12-mru/12-VERIFICATION.md の covered_files 行を読んだ]`
**How to avoid:** Phase 13 が触るのは `romaji.rs`・`candidate.rs`・`conversion.rs`（テストを足す場合）・`e2e/test_romaji_rules.py`（新規）・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` に限る。`candidate.rs`・`romaji.rs` は Phase 12 の covered_files に**入っていない**ことを確認済み。`e2e/conftest.py`・`e2e/dbus_helpers.py` も触らない。`libsekka/examples/inspect-candidates.rs` は**読み取り専用で実行するのはよい**（候補の目視確認に使える）が、編集しない。

### Pitfall 7: `cargo clippy -D warnings` をゲートに入れる
**What goes wrong:** 現行ツリーで `cargo clippy --offline --all-targets -- -D warnings` は `libsekka/src/dictionary/user_dict.rs:70` の `very complex type` で失敗する（Phase 12 の成果物で、Phase 13 は直せない）。`[VERIFIED: 実行して error を確認]`
**How to avoid:** ゲートは `workflow.test_command` のまま。`cargo fmt --check` は現行で緑なので、触るファイルの整形だけ `cargo fmt --check` で確かめるのは可。clippy を足すなら `romaji.rs` / `candidate.rs` / `conversion.rs` の警告に限り、`-D warnings` でプロジェクト全体を落とさない。

### Pitfall 8: 英単語を小文字で打つ人の第1候補が変わる（D-212、受け入れ済み）
**What goes wrong:** `java`/`live`/`love`/`video`/`vision`/`violin`/`she`/`dye` を Ctrl-J すると、第1候補が全角英字からひらがなに変わる。
**How to avoid:** 直さない（D-212 で受け入れ済み）。Ctrl-L で半角英字が選べ、候補の中に残ることを E2E（`java`）で固定する。
**Warning signs:** E2E の `java` が `Symbol` を期待して落ちる（現行のどのテストもこれを期待していないことは、scratch の全件 `cargo test` と e2e の文字列走査で確認済み）。

### Pitfall 9: 逆表の非対称を「バグ」として直す
**What goes wrong:** `ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が逆表に無く、3 文字キー `う゛ぁ` 等が 2 文字窓に届かない。あいまい一致のテストを書くと失敗する。
**How to avoid:** D-208 / ROMA-F2。`tye`・`sye`・`jye`・`zye`・`dyi`・`whe` などの正準でない綴りがあいまい一致で拾いにくいのは D-82 と同じ性質。**あいまい一致で当たることを期待するテストは書かない。** 完全一致（かなに直した読みで引く）は影響を受けない。

## Code Examples

### 1. 規則の追加（出力の字形はエスケープで固定）

```rust
// Source: libsekka/src/romaji.rs の rule! マクロ（romaji.rs:254-269）に 2 引数形で追加。
// wi/we は WA 行（romaji.rs:338-339）をその場で書き換える。
    // === WA row ===
    rule!("wa", "わ");
    // v1.4: wi/we は うぃ/うぇ（ゐ/ゑ から変更。ゐ/ゑ は yi / wyi / wye で打つ）。
    rule!("wi", "うぃ");
    rule!("we", "うぇ");
    rule!("wo", "を");

    // === Youon: -ye ===
    rule!("che", "ちぇ");
    rule!("tye", "ちぇ");
    rule!("she", "しぇ");
    rule!("sye", "しぇ");
    rule!("je", "じぇ");
    rule!("jye", "じぇ");
    rule!("zye", "じぇ");
    rule!("dye", "ぢぇ");
    rule!("kye", "きぇ");
    rule!("gye", "ぎぇ");
    rule!("nye", "にぇ"); // `n` + `y` は try_convert が「ん」にしない（romaji.rs:128-134）
    rule!("hye", "ひぇ");
    rule!("bye", "びぇ");
    rule!("pye", "ぴぇ");
    rule!("mye", "みぇ");
    rule!("rye", "りぇ");

    // === V row: う゛ = U+3046 U+309B（間隔つき濁点。U+3094 や U+3099 ではない）===
    rule!("vu", "\u{3046}\u{309B}");
    rule!("va", "\u{3046}\u{309B}\u{3041}");
    rule!("vi", "\u{3046}\u{309B}\u{3043}");
    rule!("ve", "\u{3046}\u{309B}\u{3047}");
    rule!("vo", "\u{3046}\u{309B}\u{3049}");
```

（`-yi` 13 本・`whi`/`whe`/`who`・`yi`/`wyi`/`wye`・`thu`/`dhu`・`lya`/`lyu`/`lyo`/`lwa` は D-205 の表どおりに 2 引数形で足す。scratch に入れた 46 本の実測値は Pattern 3 と「実測した中間状態の変化」の表。）

### 2. コードポイントと一意性のテスト（`romaji.rs` の `mod tests`）

```rust
// Source: romaji.rs:487-504 の convert() ヘルパーを使う。
#[test]
fn v_row_outputs_use_the_spacing_voiced_mark_u3099_is_never_used() {
    assert_eq!(convert("vu"), "\u{3046}\u{309B}");
    assert_eq!(convert("va"), "\u{3046}\u{309B}\u{3041}");
    // 3 形（小文字／先頭大文字）
    assert_eq!(convert("Va"), convert("va"));
    for s in ["vu", "va", "vi", "ve", "vo"] {
        let out = convert(s);
        assert!(!out.contains('\u{3094}') && !out.contains('\u{3099}'), "{s}: {out:?}");
        assert!(out.starts_with("\u{3046}\u{309B}"), "{s}: {out:?}");
    }
}

#[test]
fn every_rule_input_is_unique_so_rule_map_never_drops_a_rule() {
    // rule_map は HashMap::insert で作るので、同綴りの規則があると map のほうが小さくなる。
    let conv = RomajiConverter::new();
    assert_eq!(conv.rule_map.len(), conv.rules.len());
    assert_eq!(conv.rules.len(), 197); // 151 + 46（D-205）
}
```

### 3. `hiragana_to_katakana` の変更（`candidate.rs:289-301`）とテスト

```rust
// Source: libsekka/src/candidate.rs:289-301（現行は chars().map の +0x60 だけ）。scratch で動作を確認済み。
fn hiragana_to_katakana(input: &str) -> String {
    input
        // 「う゛」(U+3046 U+309B) は 1 文字の「ヴ」(U+30F4) へ。+0x60 の前に置く。
        .replace("\u{3046}\u{309B}", "\u{30F4}")
        .chars()
        .map(|c| {
            if ('\u{3041}'..='\u{3093}').contains(&c) {
                char::from_u32(c as u32 + 0x60).unwrap_or(c)
            } else {
                c
            }
        })
        .collect()
}

// candidate.rs の mod tests（既存 :457-468 の隣）。scratch で 2 本とも緑を確認済み。
#[test]
fn spaced_voiced_mark_after_u_becomes_a_single_vu_in_katakana() {
    assert_eq!(hiragana_to_katakana("\u{3046}\u{309B}"), "\u{30F4}");
    assert_eq!(hiragana_to_katakana("う\u{309B}ぁいおりん"), "ヴァイオリン");
    assert_eq!(hiragana_to_katakana("う\u{309B}ぃ"), "ヴィ");
    assert_eq!(hiragana_to_katakana("う"), "ウ");                       // 単独の う は従来どおり
    assert_eq!(hiragana_to_katakana("か\u{309B}"), "カ\u{309B}");      // う以外の ゛ は触らない
}

#[test]
fn vaiorin_typed_through_the_context_reaches_the_katakana_candidate() {
    use crate::context::SekkaContext;
    let mut ctx = SekkaContext::new();
    for ch in "Vaiorin".chars() {
        ctx.process_key(ch, false);
    }
    assert!(ctx.process_key('\0', true)); // Ctrl-J: 第1候補をプリエディットへ
    assert!(ctx.process_key('\0', true)); // Ctrl-J: 選び直し
    assert!(ctx.select_katakana());       // Ctrl-K 相当
    assert_eq!(ctx.get_preedit(), "ヴァイオリン");
    // ひらがな候補は「う゛」2文字のまま
    let hira: Vec<_> = ctx.get_candidates().iter()
        .filter(|c| c.kind == CandidateKind::Hiragana).map(|c| c.display.clone()).collect();
    assert_eq!(hira, vec!["\u{3046}\u{309B}\u{3041}いおりん".to_string()]);
}
```

（`SekkaContext::process_key(ch, is_ctrl_j)`、`select_katakana`、`get_preedit`、`get_candidates` は `pub fn`（context.rs:393, 1160, 545, 550 を確認）。context.rs のテスト用ヘルパー `commit_then_reselect` は私有なので、上のように直接書く。）

### 4. 分類のテスト（`conversion.rs:219` の `classify_input_shape_branches` の隣）

```rust
#[test]
fn newly_spellable_lowercase_words_move_from_symbol_to_hiragana_convertible() {
    // D-212: 規則を足して前方一致が広がった結果、旧表では Symbol だった入力が移る。
    for input in ["che", "tye", "she", "je", "va", "whi", "thu", "dyi", "java", "live", "video"] {
        assert_eq!(classify_input_shape(input), InputShape::HiraganaConvertible, "input={input:?}");
    }
    // 末尾に綴りきれない子音が残るもの・規則の無い綴りは Symbol のまま。
    for input in ["vim", "vivid", "web", "cat", "the", "type"] {
        assert_eq!(classify_input_shape(input), InputShape::Symbol, "input={input:?}");
    }
}

#[test]
fn okurigana_boundary_splits_a_new_youon_rule_into_stem_and_okuri() {
    // kaTye: 語幹 "ka"、送り "tye"。規則は境界をまたがず、別々にかなへ直る（context.rs:1280-1286）。
    let req = analyze_input("kaTye");
    assert_eq!(req.mode, ConversionMode::KanjiWithOkuri);
    let (stem, okuri) = split_okuri("kaTye", req.okuri_position);
    assert_eq!((stem.as_str(), okuri.as_str()), ("ka", "tye"));
    // ここから各部分を RomajiConverter に通して か / ちぇ を確かめる。
}
```

（上の 2 本の期待値のうち分類は、`is_strictly_convertible` の実測表から導いた値。`conversion.rs` に追加した分は VERIFICATION の covered_files に入る（D-211 で承認済み）。）

### 5. E2E 煙テストの骨格（新規 `e2e/test_romaji_rules.py`）

```python
# Source: e2e/test_uppercase_patterns.py と e2e/test_symbol_number.py の構成を模す。
# conftest.py・dbus_helpers.py は触らない。fixture は sekka_session（mini_dict_db を使う）。
import pytest
from dbus_helpers import (
    CONTROL, KEYSYM, candidates_from_client_side_ui,
    drain_all, drain_until, process_key, send_text,
)

def _first_candidate_preedit(conn, addr, queue, romaji):
    assert all(send_text(conn, addr, romaji)), f"{romaji}: 全キー handled=True"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert "CommitString" not in step          # D-47: 遅延コミット
    first = step["UpdateFormattedPreedit"][-1].body[0]
    queue.clear()
    return first

def _enter_reselect(conn, addr, queue):
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, _cursor = candidates_from_client_side_ui(sig)
    queue.clear()
    return candidates

@pytest.mark.e2e
def test_tyeがちぇに変換される(sekka_session):
    c, a, q = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert _first_candidate_preedit(c, a, q, "tye") == [("ちぇ", 0)]

@pytest.mark.e2e
def test_Vaiorinのカタカナ候補がヴァイオリンになる(sekka_session):
    c, a, q = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert _first_candidate_preedit(c, a, q, "Vaiorin") == [("う゛ぁいおりん", 0)]
    candidates = _enter_reselect(c, a, q)
    assert "ヴァイオリン" in candidates          # 1文字の ヴ（U+30F4）
    assert process_key(c, a, KEYSYM["k"], state=CONTROL) is True   # Ctrl-K: カタカナ候補へ
    step = drain_all(c, q, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("ヴァイオリン", 0)]

@pytest.mark.e2e
def test_小文字のjavaがCtrlJでひらがな候補になりCtrlLで半角英字を選べる(sekka_session):
    c, a, q = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert _first_candidate_preedit(c, a, q, "java") == [("じゃう゛ぁ", 0)]   # 現行は ｊａｖａ（D-212）
    candidates = _enter_reselect(c, a, q)
    assert "java" in candidates
    assert process_key(c, a, KEYSYM["l"], state=CONTROL) is True   # Ctrl-L: 半角英字
    step = drain_all(c, q, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("java", 0)]

@pytest.mark.e2e
def test_vimは小文字でもSymbolのまま全角英字が第1候補(sekka_session):
    c, a, q = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert _first_candidate_preedit(c, a, q, "vim") == [("ｖｉｍ", 0)]
```

上の期待値（`ちぇ`・`ヴァイオリン`・`じゃう゛ぁ`・`java`・`ｖｉｍ`）は、`SekkaContext` の公開 API に同じ打鍵を通した実測（辞書なし）から導いたもの。E2E は mini 辞書（`libsekka/tests/fixtures/mini-dict.skk` の 6 エントリ、読みは `にほんご`/`かんj`/`おこなu`/`.`/`,`/`#ねん`）を使うので、これらの入力が辞書候補に当たらず第1候補が変わらないことは読みから確認したが、**隔離 fcitx5 での実行はしていない**（A1）。1 つの E2E ファイルに 4 本を入れても `sekka_session` は関数スコープで fcitx5 を毎回起動するため、本数は増やしすぎない（既存の 193 件 → 197 件）。

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `wi`→ゐ、`we`→ゑ（現行） | `wi`→うぃ、`we`→うぇ（本家・ddskk・libskk・Mozc の 4 表が一致） | このフェーズ（D-206） | 既存の打鍵の結果が変わる唯一の規則。README に書く（D-211） |
| `thu`→てぅ、`dhu`→でぅ、`dyi`→でぃ、`tyi`→ち（本家のみの外れ値） | `thu`→てゅ、`dhu`→でゅ、`dyi`→ぢぃ、`tyi`→ちぃ（他 3 IME） | このフェーズ（R1 (b)） | 本家は判断材料で、準拠は目的ではない（MEMORY: 本家Sekkaは判断材料） |
| 本家は `rule_map` 相当が先勝ち | 本実装は後勝ち | 既存 | 本家の表を写すと `dyu` が変わりうる（D-209）。規則表の一意性で守る |
| `hiragana_to_katakana` が `う゛` を `ウ゛` にする（本家も同じ欠陥） | `ヴ` に合成（本実装の上乗せ） | このフェーズ（D-207） | v 行の実利はカタカナ候補にある（SKK-JISYO.L で見出しに `う゛` を持つのは 2 件だけ。FEATURES.md） |

**Deprecated/outdated:** なし。

## Assumptions Log

> `[ASSUMED]` のタグを付けた主張。planner と discuss-phase はこの表で、実行前にユーザー確認が要る決定を見分ける。

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Code Examples 5 の E2E の期待値（`tye`→`ちぇ`、`Vaiorin` の Ctrl-J 後プリエディット `う゛ぁいおりん`、Ctrl-K 後 `ヴァイオリン`、`java`→`じゃう゛ぁ`・Ctrl-L 後 `java`、`vim`→`ｖｉｍ`）は、`SekkaContext` の公開 API での実測と、fcitx5 側が `ProcessKeyEvent` をこの API へそのまま渡すという読みからの導出。隔離 fcitx5 では未実行 | Code Examples 5 | 期待値の取り違えは 13-02 の最初の実行で赤になって分かる。fcitx5 側（C++）が Ctrl-K/Ctrl-L を選び直し中に別経路へ流す場合はキー送信の形を直す |
| A2 | 他 3 IME（ddskk・libskk・Mozc）と本家の規則比較（`wi`/`we`/`thu`/`dhu`/`tyi`/`dyi` の出力、`c` 行の意味）は、このセッションでは再取得せず、`.planning/research/FEATURES.md` の記述に拠る | State of the Art | D-205〜D-212 は locked でユーザー決定済み。比較表が誤っていても実装手順は変わらない |
| A3 | D-211 の README 文面（下の Open Questions 3 の案）は文言の提案であり、ユーザー確認済みの文面ではない | Open Questions | 文言の好みの差のみ。意味は D-211 に従う |

## Open Questions

1. **`xyi` / `lyi` / `fyi` / `vyi` / `cyi` / `qyi` が「`x`＋ゐ」になる件**
   - What we know: `yi`→ゐ（D-205）を足したため、`try_convert` が先頭 1 文字を素通しして残りの `yi` を ゐ にする。現行は「`x`＋`y`＋`い`」。どちらも「打てない綴り」の見た目でしかないが、ゐ が混じるほうが紛らわしい。
   - What's unclear: `xyi`/`lyi`→ぃ（Mozc にある）を足すか。D-205 の一覧には無い。
   - Recommendation: **足さない**（D-205 は locked で、R1 の範囲外）。副作用は仕様として受け入れ、必要なら ROMA-F 系の持ち越しに 1 行加える提案を SUMMARY に書く。テストで `xyi`→`xゐ` を固定するかは planner の裁量（固定しないほうが将来の追加を妨げない）。

2. **`ye`（いぇ）が無いことによる `n'ye`・`nnye` の `んyえ`**
   - What we know: ROMA-F1 で持ち越し（D-208）。現行どおり `yえ` が残る。
   - Recommendation: このフェーズでは対応しない。テストで固定する必要も無い。

3. **README の文面（D-211）**
   - What we know: 「操作」の節（`fcitx5-sekka/README.md:10`、英語版は `README.en.md:10` の `## Usage`）の表と Ctrl-J の説明の間か、節の末尾に短く足す。
   - 提案文（日本語）: 「ローマ字の `wi` / `we` は v1.4 から「うぃ」「うぇ」になる（v1.3 までは「ゐ」「ゑ」）。「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ。」
   - 提案文（英語）: 「As of v1.4, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to v1.3). Type ゐ / ゑ with `yi` (or `wyi`) / `wye`.」
   - Recommendation: 上の文面で書く。ほかの新規則は列挙しない（D-211）。確認は `grep -n "wyi" fcitx5-sekka/README.md fcitx5-sekka/README.en.md` が両方で 1 行以上出ること。

4. **`libsekka` の README・`spec.md` などに `wi`/`we` の記述が残っていないか**
   - What we know: リポジトリ全体（`.planning`・build 成果物を除く）で `ゐ`/`ゑ` を含むのは `romaji.rs:338-339` と逆表 `kana_romaji.rs:174-175` だけ（grep 実測）。つまり Phase 12 の文書に更新すべき記述は無く、D-211 の制約と衝突しない。
   - Recommendation: 対応不要。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo / rustc | 単体テスト・ビルド | ✓ | cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13) | — |
| cargo-c（`cargo cinstall`） | `workflow.build_command` | ✓ | `cargo cinstall --help` が成功 | — |
| cmake / ctest | C++ ビルドとテスト | ✓ | cmake 4.1.2 | — |
| fcitx5 | 隔離 E2E | ✓ | 5.1.16（nix store） | — |
| dbus-daemon | 隔離 E2E | ✓ | 1.16.2 | — |
| python3 / pytest / jeepney | E2E | ✓ | python 3.13.12、jeepney 0.9.0 | — |
| `.sekka-prefix/lib64/fcitx5/sekka.so` | E2E | ✓（ただし古い） | mtime 2026-10-03 17:07 | `workflow.build_command` で更新（Phase 13 で `libsekka/src` を編集するたびに必要） |

**Missing dependencies with no fallback:** なし。
**Missing dependencies with fallback:** なし（`.so` は build_command で更新する）。

## Validation Architecture

> `.planning/config.json` に `workflow.nyquist_validation` の記載は無い（`workflow.build_command` / `test_command` / `_auto_chain_active` と `git.branching_strategy` のみ）ので、有効として扱う。

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3 層: `cargo test`（Rust 単体、現状 lib 423 件 passed・1 ignored ＋ bin 21 件 passed）／ `ctest`（GTest、`ctest -N` で 76 件）／ `pytest`（隔離 DBus E2E、`pytest --collect-only` で 193 件） |
| Config file | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini`（マーカー `e2e` / `slow` / `fulldict` / `record_only` / `ダンプ`） |
| Quick run command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test romaji)` |
| Full suite command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json` の `workflow.test_command` と同一） |
| E2E の前提 | **先に `workflow.build_command` を実行**（`.sekka-prefix` の `libsekka.so` と `sekka.so` を更新。`sekka_addon_fresh` が古ければ失敗させる）。Phase 12 の `12-05-PLAN.md` の `<automated>` に build + cargo test + ctest + pytest の一括コマンドがあるのでそれを使う |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ROMA-01 | -ye 拗音 16 綴りが `convert()` で期待のかなになる（`tye`/`Tye`/`kaTye` の 3 形を含む）。`ttye`→`っちぇ`、`jje`→`っじぇ` | unit | `(cd libsekka && cargo test romaji::tests::ye_)` | ❌ Wave 0（新規。テスト名は `ye_` で始める） |
| ROMA-02 | v 行 5 規則のコードポイント（U+3046 U+309B、U+3094/U+3099 を含まない）、カタカナ候補が `ヴ`（U+30F4）、`Vaiorin`→`ヴァイオリン` | unit（`romaji.rs`・`candidate.rs`）＋ E2E | `(cd libsekka && cargo test romaji::tests::v_row)` ／ `(cd libsekka && cargo test candidate::tests::spaced_voiced)` ／ `(cd libsekka && cargo test candidate::tests::vaiorin)` ／ `(cd e2e && pytest test_romaji_rules.py -k Vaiorin)` | ❌ Wave 0 |
| ROMA-03 | `whi`/`wi`→うぃ、`whe`/`we`→うぇ、`who`→うぉ、`yi`/`wyi`→ゐ、`wye`→ゑ | unit | `(cd libsekka && cargo test romaji::tests::w_series)` | ❌ Wave 0 |
| ROMA-04 | `kyi`〜`ryi` の 13 本（`tyi`→ちぃ、`dyi`→ぢぃ を含む）、`thu`→てゅ、`dhu`→でゅ | unit | `(cd libsekka && cargo test romaji::tests::yi_series)` ／ `(cd libsekka && cargo test romaji::tests::thu_dhu)` | ❌ Wave 0 |
| ROMA-05 | `lya`/`lyu`/`lyo`/`lwa`→ゃ／ゅ／ょ／ゎ | unit | `(cd libsekka && cargo test romaji::tests::l_small)` | ❌ Wave 0 |
| ROMA-06 | 151 件の出力が不変（`wi`/`we` を除く）、規則の入力綴りが一意（197 本）、`dyu`→ぢゅ、`ca` 等が従来どおり、`classify_input_shape` の Symbol→HiraganaConvertible の移動と `vim` が Symbol のまま | unit | `(cd libsekka && cargo test romaji::tests::legacy_rules)` ／ `(cd libsekka && cargo test romaji::tests::every_rule_input_is_unique)` ／ `(cd libsekka && cargo test conversion::tests::newly_spellable)` | ❌ Wave 0 |
| TEST-06 | 追加規則が `convert()` の単体と E2E 煙テスト（`tye`、`Vaiorin`、`java`、`vim`）で固定され、3 層が緑 | 3 層フル | 上の Full suite command（先に `build_command`）。E2E のみ: `(cd e2e && pytest test_romaji_rules.py)` | ❌ Wave 0（新規 E2E ファイル） |
| （D-211） | README 日英に `wi`/`we` の変更が書かれている | doc grep | `cd "$(git rev-parse --show-toplevel)" && grep -n "wyi" fcitx5-sekka/README.md fcitx5-sekka/README.en.md` | ❌ Wave 0（追記） |
| （境界） | Phase 12 の covered_files を Phase 13 が変更していない | git diff | `cd "$(git rev-parse --show-toplevel)" && git diff --name-only 087c7a0 -- libsekka/src/context.rs libsekka/src/dictionary libsekka/bin libsekka/examples libsekka/README.md libsekka/README.en.md specs e2e/conftest.py e2e/dbus_helpers.py e2e/test_mru_learning.py e2e/test_learning_persistence.py e2e/test_user_dict_default_path.py e2e/test_word_registration.py e2e/test_candidate_ranking.py`（空であること） | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`（約 数秒。scratch での全件実行は 0.1 秒台の実行時間）
- **Per wave merge / プランの終わり:** `build_command` → Full suite command（D-165 相当）
- **Phase gate:** Full suite が緑のうえで `/gsd-verify-work`。VERIFICATION は `code-review --fix` の後に回す（STATE.md の Blockers/Concerns）

### Wave 0 Gaps
- [ ] `libsekka/src/romaji.rs` の `mod tests` — `LEGACY_RULES`（151 件、生成コマンドから）・`CHANGED_RULES`（`wi`/`we`）・一意性・3 形・コードポイント・グループ別（`ye_`/`v_row`/`w_series`/`yi_series`/`thu_dhu`/`l_small`）
- [ ] `libsekka/src/candidate.rs` の `mod tests` — `spaced_voiced...`・`vaiorin...`
- [ ] `libsekka/src/conversion.rs` の `mod tests` — `newly_spellable...`・`okurigana_boundary...`
- [ ] `e2e/test_romaji_rules.py` — 新規（4 本）
- [ ] Framework install: 不要（既存）

## Security Domain

> `security_enforcement` は `.planning/config.json` に無く、有効として扱う。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes（限定的） | 入力は fcitx5 から渡る 1 文字ずつのキー。`RomajiConverter` は文字列スライスを `buffer[1..]`・`buffer[2..]` で切る（romaji.rs:123, 137, 154）が、対象は直前に ASCII と確認した位置。新規規則の入力はすべて ASCII 小文字（`feed` が `to_ascii_lowercase`）なのでバイト境界の問題は増えない。`hiragana_to_katakana` の `replace` は UTF-8 の文字列を扱い、境界を壊さない |
| V6 Cryptography | no | — |

### Known Threat Patterns for Rust 製の文字列状態機械

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 非 ASCII 入力でのバイト境界パニック | Denial of Service | 現行コードの前提（ASCII 判定してからスライス）を変えない。規則の追加は表だけ |
| 規則表の黙った上書き | Tampering（整合性） | `rule_map.len() == rules.len()` のテスト（Pattern 2） |
| 字形の取り違えによる辞書の誤引き | Tampering（整合性） | コードポイントを assert（Pitfall 1） |

新しい外部入力経路・ネットワーク・ファイル I/O・依存パッケージは増えない。

## Sources

### Primary (HIGH confidence)
- `libsekka/src/romaji.rs`（全体を読んだ。rule_map 構築 :50-52、`feed` :65-69、`try_convert` :100-176、`is_strictly_convertible` :193-247、`build_romaji_rules` :250-485、テスト :487-703）
- `libsekka/src/candidate.rs`（`katakana_candidate` :222-233、`hiragana_to_katakana` :289-301、`group_rank` と `sort_candidates` :100-165、テスト :457-468）
- `libsekka/src/conversion.rs`（全体。`analyze_input` :60、`classify_input_shape` :149-172、`split_okuri` :203、テスト :218-413）
- `libsekka/src/context.rs`（`build_candidate_list` :1274-1304、`select_katakana` :1160、公開 API の一覧）、`libsekka/src/capi.rs`（Ctrl-I/K/L の選び直しキー :169-176、選び直し専用キー判定 :229）
- `libsekka/src/kana_romaji.rs:174-182`（逆表の `ゐ`/`ゑ` と v 行。`う゛` が U+3046 U+309B であることをコードポイントで確認）
- `e2e/conftest.py`（`mini_dict_db`、`sekka_session`、`sekka_addon_fresh`）、`e2e/dbus_helpers.py`、`e2e/test_uppercase_patterns.py`・`e2e/test_symbol_number.py`・`e2e/test_candidate_ui.py`（E2E の構成）、`libsekka/tests/fixtures/mini-dict.skk`
- `.planning/phases/13-romaji/13-CONTEXT.md`、`.planning/phases/12-mru/12-VERIFICATION.md`（covered_files）、`.planning/phases/12-mru/12-RESEARCH.md`・`12-VALIDATION.md`（構成・ゲートの型）、`.planning/config.json`
- 実測（scratch、リポジトリ外）: 旧表・新表の差分走査（28 文字 × 長さ 1〜4）、151 件スナップショット照合、e2e 内の引用符付き文字列 227 件の旧新比較、46 規則＋ヴ合成を当てた `cargo test` 全件（lib 423 passed / 1 ignored、bin 21 passed）、`SekkaContext` 経由の `tye`/`Tye`/`java`/`vim`/`she`/`Vaiorin` の第 1 候補・候補列・Ctrl-K/Ctrl-L 相当、`cargo fmt --check`（緑）、`cargo clippy -D warnings`（`user_dict.rs:70` で失敗）

### Secondary (MEDIUM confidence)
- `.planning/research/FEATURES.md`（4 表の規則比較、`wi`/`we`・`thu`・`dyi` の出力、v 行の字形と SKK-JISYO.L の実測）、`.planning/research/PITFALLS.md`（Pitfall 6・7・17・18・19・20）、`.planning/research/SUMMARY.md`、`.planning/todos/pending/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md` — マイルストーン研究。現行ツリーに照らして上の差分走査で再確認したが、他 IME・本家の表そのものは再取得していない

### Tertiary (LOW confidence)
- なし

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規依存なし。既存の構造に行を足すだけ
- Architecture: HIGH — 変更箇所と影響範囲を実測（差分走査・全件 `cargo test`・e2e 文字列走査）
- Pitfalls: HIGH — 実測で確認できたもの（`xyi`→`xゐ`、`vv`→`っv`、`clippy` の既存エラー、`.so` の鮮度検査）が中心。E2E の期待値のみ導出（A1）

**Research date:** 2026-10-03
**Valid until:** 2026-11-02（規則表とテストは `libsekka/src` の現行ツリーに依存する。Phase 12 の後続変更で `romaji.rs`・`candidate.rs`・`conversion.rs` が動けば再確認）
