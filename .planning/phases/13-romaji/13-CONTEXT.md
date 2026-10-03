# Phase 13: ローマ字規則の補完 - Context

**Gathered:** 2026-10-03
**Status:** Ready for planning

<domain>
## Phase Boundary

本家 kiyoka/sekka の非 AZIK 表にあってこの実装に無いローマ字規則（-ye 拗音・v 行・w 系・-yi 系・t/d 系・`l` 小書き）を `libsekka/src/romaji.rs` の `rule!` に足す。本家と他3 IME（ddskk・libskk・Mozc）で割れる規則は他3 IME に寄せる。v 行のカタカナ候補が1文字の「ヴ」になるよう `libsekka/src/candidate.rs` の `hiragana_to_katakana` を直す。既存規則の出力は `wi`/`we` 以外変えない。追加した規則を単体テストと E2E の煙テストで固定する。

対象の要件: ROMA-01〜ROMA-06、TEST-06。逆表 `kana_romaji.rs` の非対称の解消（ROMA-F2）、`wha`/`whu`/`ye`（ROMA-F1）は持ち越し。

</domain>

<decisions>
## Implementation Decisions

milestone 開始時の決定 R1〜R5（`REQUIREMENTS.md` の ROMA-01〜06）と研究の推奨（`research/SUMMARY.md` の未決事項 #1〜#5・#9・#10）を、このフェーズの実装決定として D 番号で引き直した（D-205〜D-210）。今回の discuss で新たに決めたのは D-211・D-212。

### 追加する規則（ROMA-01・03・04・05）
- **D-205（追加する規則の一覧）:** 次を `rule!` で足す。すべて小文字だけで書く（大文字は `feed` が小文字化するので、`Tye`・`kaTye` のような先頭大文字・語中大文字でも同じ規則が効く）。
  - -ye 拗音（ROMA-01、`rye` を含む。R3）: `che`/`tye`→ちぇ、`she`/`sye`→しぇ、`je`/`jye`/`zye`→じぇ、`dye`→ぢぇ、`kye`→きぇ、`gye`→ぎぇ、`nye`→にぇ、`hye`→ひぇ、`bye`→びぇ、`pye`→ぴぇ、`mye`→みぇ、`rye`→りぇ
  - w 系（ROMA-03）: `whi`→うぃ、`whe`→うぇ、`who`→うぉ。ゐ／ゑ は `yi`/`wyi`→ゐ、`wye`→ゑ
  - -yi 系（ROMA-04。R1 (b)）: `kyi`/`gyi`/`syi`/`zyi`/`jyi`/`tyi`/`dyi`/`nyi`/`hyi`/`byi`/`pyi`/`myi`/`ryi`→きぃ／ぎぃ／しぃ／じぃ／じぃ／ちぃ／ぢぃ／にぃ／ひぃ／びぃ／ぴぃ／みぃ／りぃ
  - t/d 系（ROMA-04。R1 (b)）: `thu`→てゅ、`dhu`→でゅ（本家の てぅ／でぅ ではなく他3 IME に寄せる）
  - `l` 小書き（ROMA-05）: `lya`/`lyu`/`lyo`/`lwa`→ゃ／ゅ／ょ／ゎ
- **D-206（`wi`/`we` を変える。R2 (b) / ROMA-03）:** `wi`→うぃ、`we`→うぇ に変える（現行は ゐ／ゑ）。既存規則の出力を変えるのはこの2本だけ。ゐ／ゑ は D-205 の `yi`/`wyi`/`wye` で打つ。
- **D-207（v 行の字形とヴ合成。R5 (b) / ROMA-02）:** `vu`/`va`/`vi`/`ve`/`vo`→う゛／う゛ぁ／う゛ぃ／う゛ぇ／う゛ぉ。「う゛」は U+3046 U+309B（間隔つき濁点）の2文字で、U+3094 の `ゔ` や結合濁点 U+3099 は使わない（マスター辞書・SKK-JISYO.L の見出しの字形と一致させる。取り違えると完全一致が黙って外れる）。カタカナ候補では `hiragana_to_katakana` が +0x60 の前に「う゛」を1文字の「ヴ」（U+30F4）へ置き換える（`Vaiorin` のカタカナ候補が「ヴァイオリン」）。ひらがな候補・読み（ユーザー辞書の見出し）は「う゛」の2文字のまま。単体テストでコードポイントを assert する。本家は未対応なので、これはこの実装の上乗せ。

### 変えないもの・足さないもの（ROMA-06）
- **D-208（足さない規則と触らないコード）:** `c` 行（`ca` 等）と `cye` は足さない（R4。Mozc は `ca`→か で意味が逆。todo に `cye` が挙がっていたが対象外）。`wha`/`whu`/`ye` は足さない（ROMA-F1）。促音の特例行は足さない（`ttye`→っちぇ、`jje`→っじぇ、`vva`→っう゛ぁ、`wwhe`→っうぇ は現行の同一子音の汎用規則で動く。テストで確かめる）。`try_convert`/`is_strictly_convertible` の本体、逆表 `kana_romaji.rs`、マスター辞書の `FORMAT_VERSION` と再生成には触らない。
- **D-209（`dyu` は ぢゅ のまま、同綴りの規則を作らない）:** `rule_map` は後勝ち（本家は先勝ち）なので、本家に合わせて写すと `dyu` が変わりうる。`dyu`→ぢゅ を維持する。`rule_map` の構築で同じ綴りの規則が2本あると片方が黙って消えるので、規則の入力綴りが一意であることを単体テストで固定する（現行 151 規則に重複は無い）。
- **D-210（既存規則の出力不変の確かめ方）:** 現行 151 規則の入力すべてについて、変更前の `convert()` の出力をスナップショットとしてテストに持ち、変更後と全件比較する（`wi`/`we` だけ期待値を変える）。規則の追加で前方一致が広がり、`kyi`（現行 `kyい`）・`she`（現行 `sへ`）などの中間状態が変わることは意図した変化として個別の期待値で固定する。

### 文書（今回の discuss）
- **D-211（`wi`/`we` の変更を fcitx5-sekka の README に書く）:** `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「操作」の節に、v1.4 で `wi`/`we` が うぃ／うぇ になり、ゐ／ゑ は `yi`（または `wyi`）／`wye` で打つことを短く書く。`libsekka/README*.md`・`spec.md`・`data-model.md` は Phase 12 の covered_files なので触らない（ROADMAP の「Phase 13 は文書を触らない」は Phase 12 の VERIFICATION を stale にしないための制約で、fcitx5-sekka の README は Phase 12 の covered_files に入っていないので、この追加はその趣旨に反しない）。ほかの新規則（追加のみで既存の打ち方を変えないもの）は README に列挙しない。

### 小文字入力の分類の変化（今回の discuss）
- **D-212（小文字の英単語が Ctrl-J でひらがな候補になる範囲の拡大を受け入れる）:** 規則の追加で `is_strictly_convertible` の前方一致が広がり、小文字だけの入力のうち新規則だけで綴りきれるもの（`java`→じゃう゛ぁ、`live`→ぃう゛ぇ、`video`→う゛ぃでお、`she`→しぇ など）は、`Symbol`（記号の完全一致＋全角・半角英字）から `HiraganaConvertible`（ひらがな優先＋あいまい検索）に移る。Ctrl-J を押したときの第1候補が全角英字からひらがなに変わるが、これを受け入れる。英単語の特別扱いはしない（`tea`→てあ など既存の振る舞いと同じ性質）。半角英字は Ctrl-L で選べ、候補の中に残る。Ctrl-J を押さずに打つ場合は変わらない。末尾に綴りきれない子音が残る語（`vim`）は `Symbol` のまま。`classify_input_shape` の単体テストにこの移動を足し、E2E で `java` の挙動を1件固定する。

### Claude's Discretion
- 規則の `romaji.rs` 内での置き場所（既存の節に混ぜるか新しい節を作るか）とコメントの書き方。
- スナップショットの持ち方（テスト内の定数表か、生成した期待値の配列か）。
- `hiragana_to_katakana` の置換の実装（文字列置換を先にかけるか、文字列走査で `う`＋`゛` を見るか）。`hiragana_to_katakana` は `katakana_candidate` からしか呼ばれていないので、変更の影響はカタカナ候補だけに閉じる。
- 単体テストを「小文字のみ」「先頭大文字」「語中大文字（送りあり）」の3形でどこまで網羅するか（少なくとも `tye`/`Tye` と v 行の1本は3形で）。
- E2E 煙テストのファイル名とテスト名（新規ファイル1つ。`conftest.py` は触らない）。`Vaiorin` は Ctrl-J のあと Ctrl-K でカタカナ候補を選んで「ヴァイオリン」を確かめる。
- プランの分け方（研究案は 13-01 規則と単体テスト・ヴ合成／13-02 E2E 煙テストと README）。

### Folded Todos
- **Add missing -ye romaji rules such as tye to che**（`.planning/todos/pending/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md`、resolves_phase 13）: Phase 10 の実機 UAT で `tye` が ちぇ にならないと報告されたもの。D-205 の -ye 拗音で解決する。todo の Solution 案 3（逆表との対応の確認）は、逆表を触らない（D-208）ことと、`ぢぇ` などの逆表欠落を ROMA-F2 に持ち越すことで答える。`cye` は D-208 で対象外。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件とロードマップ
- `.planning/REQUIREMENTS.md` — ROMA-01〜06・TEST-06（R1〜R5 の決定を含む）、持ち越しの ROMA-F1・ROMA-F2
- `.planning/ROADMAP.md` §Phase 13 — Success Criteria 1〜5、研究からの引き継ぎ、covered_files の境界（D-211 で fcitx5-sekka の README を追加）

### 研究
- `.planning/research/SUMMARY.md` — Phase 13 の範囲、ユーザー判断の未決事項 #1〜#5・#9・#10
- `.planning/research/FEATURES.md` — 本家・ddskk・libskk・Mozc の規則比較表、v 行の字形（U+309B）と SKK-JISYO.L の実測、促音の扱い、`is_strictly_convertible` の範囲拡大
- `.planning/research/PITFALLS.md` — Pitfall 6・7（規則表の共有と回帰）、Pitfall 17（Symbol→ひらがな分類の変化）、Pitfall 18（「う゛」の合成と逆表の非対称）、Pitfall 20（大文字規則とのテスト3形）、現行挙動のプローブ結果

### 由来の todo
- `.planning/todos/pending/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md` — 元の不具合報告

### 前のフェーズ
- `.planning/phases/12-mru/12-VERIFICATION.md` — Phase 12 の covered_files（Phase 13 はここに挙がったファイルを変更しない）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `libsekka/src/romaji.rs` `build_romaji_rules()`（250行〜）: `rule!(input, output)` マクロの並び。現行 151 規則。`la`〜`lo`・`ltu` など `l` 小書きの一部と `thi`/`dhi`/`dyu` は既にある。
- `libsekka/src/romaji.rs` テストの `convert()` ヘルパー（492行）: 規則の単体テストの入口。
- `libsekka/src/candidate.rs` `hiragana_to_katakana`（289行）: U+3041〜U+3093 を +0x60 するだけ。`katakana_candidate`（222行）からだけ呼ばれる。既存テスト 457〜468行。
- `libsekka/src/conversion.rs` `classify_input_shape`（149行）と `classify_input_shape_branches` テスト（219行）: D-212 の分類変化のテストを足す場所。

### Established Patterns
- `RomajiConverter::new` が `rules` から `rule_map: HashMap<String, usize>` を作り、同じ綴りは後勝ちになる（50〜52行）。
- `try_convert` と `is_strictly_convertible`（193行）は同じ表を使い、完全一致 → `n`＋子音 → 同一子音の促音 → 前方一致の順で見る。前方一致は全規則の `starts_with` で判定するので、規則を足すと中間状態の扱いが変わる。
- `feed` は入力を小文字化してから処理する。大文字の位置による変換の種類の判定は呼び出し側（`classify_input_shape`・`analyze_input`）の責任。
- 小文字入力の候補: `HiraganaConvertible` はひらがな→カタカナ→全角英字→半角英字の順（`group_rank` の `HiraganaOnly`）、`Symbol` は辞書の完全一致→全角英字→半角英字（`context.rs` `build_symbol_candidates` 1417行）。

### Integration Points
- E2E は `e2e/` の新規ファイルに置き、`e2e/dbus_helpers.py` の `send_text`/`process_key`/`candidates_from_client_side_ui` を使う。`e2e/conftest.py` は触らない。
- covered_files（D-211 を含む）: `libsekka/src/romaji.rs`、`libsekka/src/candidate.rs`、`libsekka/src/conversion.rs`（テストを足す場合）、Phase 13 の E2E 煙テスト（新規）、`fcitx5-sekka/README.md`、`fcitx5-sekka/README.en.md`。

</code_context>

<specifics>
## Specific Ideas

- 打鍵例（D-212）: `java` Ctrl-J → 第1候補 じゃう゛ぁ（現行は ｊａｖａ）、Ctrl-L で java。`vim` Ctrl-J は ｖｉｍ のまま。
- `Vaiorin` Ctrl-J → Ctrl-K で「ヴァイオリン」（1文字の ヴ）。ひらがな候補は「う゛ぁいおりん」。
- `tye` Ctrl-J → ちぇ。途中の `ty` はバッファに残り、`e` で ちぇ になる。

</specifics>

<deferred>
## Deferred Ideas

- ROMA-F1: `wha`/`whu`、`ye`（いぇ）
- ROMA-F2: 逆表 `kana_romaji.rs` の非対称（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い、3文字キー `う゛ぁ` 等が到達不能）の解消。マスター辞書の再生成と同時に行う。それまで新しい読みはあいまい一致で拾いにくい（完全一致には影響しない。あいまい一致で当たることを期待するテストは書かない）
- `c` 行・`cye`（R4 で不採用）、`ゔ`（U+3094）で v 行を出すこと

### Reviewed Todos (not folded)
- Claude Code chat input loses committed text when a non-printable key is forwarded right after the commit — キーワードが一致しただけでローマ字規則と無関係
- Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first — 学習の単位（RANK-F1 系）の話でこのフェーズの範囲外
- Decide phase branch model and restore worktree isolation without origin — ツールまわりで範囲外

</deferred>

---

*Phase: 13-romaji*
*Context gathered: 2026-10-03*
