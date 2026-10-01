# Feature Research

**Domain:** 日本語IME（fcitx5 アドオン / 本家 kiyoka/sekka の再実装）— v1.4「候補学習の MRU 化」と「ローマ字規則の補完」
**Researched:** 2026-10-02
**Confidence:** HIGH（本家 `0f73ee9` のソース・ddskk・libskk・Mozc の規則表/学習コードを一次資料として直読。他 IME の「実際の使われ方」の一般論は載せていない）

## 前提: PROJECT.md がすでに確定した判断（本書は覆さない）

- 学習: 全体で単調増加する「最後に選んだ通し番号」（A1）／段（D-144: 完全一致が常にあいまい一致の上）は残し段内を MRU で並べる（A2）／単語登録（D-182 の最大＋1）を確定と同じ「先頭へ移す」に統合（A3）／重複マージは大きいほうの通し番号（A4、D-147 の段制限は維持）／既存辞書は読みごとの frequency 降順を保って一度だけ移行（A5）／D-40（選んだ語だけの疎オーバーレイ）維持／学習の単位（読み→語）は変えない（RANK-F1 は持ち越し）。
- ローマ字: 本家の非 AZIK 表に合わせて -ye 拗音すべて・v 行（「う゛」2文字）・`whi/whe/who`・`dyi/thu/dhu`・`tyi`・`lya/lyu/lyo/lwa`・`yi`→ゐ を足す。`cye` は対象外。
- 本家は判断材料であって準拠は必須ではない（v1.2 以降の方針。メモリ「本家Sekkaは判断材料」）。**したがって下の「未決の出力」は覆しではなく、todo が出力を指定していない細部の確認**である。

## 調査で分かった要点（先に読む）

1. **MRU の「毎確定で記録するか」は IME ごとに割れている。** ddskk と Mozc は確定ごとに更新、libskk と本家 Sekka は「すでに先頭なら何もしない」。本実装は現行コード（`flush_last_commit`）がすでに第1候補の確定も記録しているので、**「毎回記録」を維持するのが無変更で安全**。グローバル通し番号ではあいまい段の読み間アキ順位に効くので意味もある（後述）。
2. **本家のあいまい確定は「その候補が属する辞書キーの先頭へ移すだけ」**（`sekka.el:522-535` が候補の第3要素＝辞書キーを渡す）。読みをまたぐ学習は本家には無く、A1 のグローバル通し番号は本実装の独自拡張（D-145 をそのまま MRU で表す手段）。
3. **todo の指定外だが、ローマ字表で本家・ddskk・libskk・Mozc の4つ全部と食い違う箇所が現行にある: `wi`→ゐ / `we`→ゑ。** 4表とも `wi`→うぃ、`we`→うぇ。今回 `whi`→うぃ と `yi`→ゐ を足すと、`wi` だけが取り残される。**要判断（下の「未決」O-2）。**
4. **todo は `dyi/thu/dhu/tyi` の出力を指定していない。本家の出力は ddskk・libskk・Mozc の3表すべてと食い違う外れ値**（本家: でぃ / てぅ / でぅ / ち、他3表: ぢぃ / てゅ / でゅ / ちぃ）。**要判断（O-1）。**
5. **v 行は「う゛」にしても、そのままではカタカナ候補が「ウ゛ァ」になる。** `candidate.rs` の `hiragana_to_katakana` は U+3041〜U+3093 だけ +0x60 するので `゛`(U+309B) が残る（本家 `sekka-hiragana->katakana` も同じ範囲で同じ欠陥）。SKK-JISYO.L で見出しに「う゛」を持つのは175,791キー中たった2件（`ぐるーう゛かん`・`しう゛ぁ`）なので、v 行の実利はほぼ **カタカナ候補（ヴァイオリン）と単語登録** にある。ここを直さないと v 行は半端な機能になる。
6. **`kana_romaji.rs`（逆表）は触らない。** 原典の逐語移植で、マスター辞書のローマ字索引を作る入力。変えると索引の中身が変わり `master-dict.db` の再生成が要る。ついでに `("う゛ぁ", "va")` 等の3文字キーは2文字窓の実装ゆえ**本家・本実装とも到達不能**（`う゛ぁ`→`vua`）だが、影響は上の2キーだけ。直さず Backlog に回す。

---

## Part A: MRU 学習

### A-1. 他 IME・本家の挙動（一次資料）

| 観点 | 本家 Sekka (`0f73ee9`) | ddskk | libskk（fcitx5-skk の中身） | Mozc | 本実装 v1.3 |
|------|-----------------------|-------|----------------------------|------|-------------|
| 順位の持ち方 | キーごとの候補リストの並び（先頭＝直近） | 同左（見出しごとの並び） | 同左 | LRU ストレージのスコア（文脈特徴量つき、`user_segment_history_rewriter.cc`） | 頻度 u32 |
| 確定時の動作 | 語をそのキーの先頭へ移す（`sekka-jisyo-kakutei`、`sekka-jisyo.el:479-509`） | 語を先頭にして見出しを再挿入（`skk-update-jisyo-original`、`skk.el:4215-`）。`skk-jisyo-fix-order` で無効化可 | **先頭と入れ替え**（swap。3番目を選ぶと3番目↔先頭、`user-dict.vala:271-292`） | 確定した文節ごとに記憶（`Finish`） | +1 |
| 第1候補を確定したとき | 並びが変わらなければ**書かない**（`unless (string= val new-val)`） | 毎回更新（見出し自体を辞書先頭へ動かす。補完のため） | 先頭なら**何もしない**（`return false`） | 毎回記録 | **毎回記録**（`flush_last_commit` は `learn_pair` が `Some` なら index によらず記録） |
| あいまい一致で確定したとき | 候補のキー（＝一致した辞書キー）の先頭へ。打った綴りには効かない | あいまい一致自体が無い | 同左（キー単位） | 文節キー単位 | 候補の `learn_pair`＝一致した読みに記録。あいまい段内は読みをまたいで頻度で並ぶ（D-145） |
| 辞書にまだ無い語を確定 | 該当しない（学習は辞書由来 `kind == 'j` のみ） | 個人辞書に先頭で追加 | 先頭に挿入 | 追加 | 疎オーバーレイに頻度1で追加（D-40） |
| 単語登録 | 先頭に挿入。**登録済みなら nil を返し移動しない**（`sekka-jisyo.el:600-625`） | 通常確定と同じ更新経路 | 通常確定と同じ | – | その読みの最大頻度＋1（D-182）→ 通常確定と別経路 |
| 学習から外す | `kind` が辞書由来でない候補（かな・カタカナ・英字）は対象外 | `skk-search-excluding-word-pattern-function` | – | 数字文節・`NO_HISTORY_LEARNING` 属性・`history_learning_level`（DEFAULT/READ_ONLY/NO_HISTORY）| `learn_pair == None` の候補は対象外（D-34） |
| 取り消し | – | – | – | `revert_cache`（16件）で確定の取消しに学習を巻き戻す | 変換後 BackSpace は確定前に戻る（遅延コミット）ので学習しない（D-160/161） |

### A-2. 質問への答え

- **MRU は第1候補の確定でも記録するか。** 割れている（上表）。本実装の推奨は **毎確定で記録（現行維持）**。理由: (1) 第1候補がマスター辞書由来で通し番号 0 のままだと、別の語を1度選んだだけで（通し番号 > 0）それより下に落ち、第1候補だったのに「学習されていない」扱いになる。(2) あいまい段は読みをまたいで通し番号を比べるので、直近に選んだ事実は先頭候補でも要る。(3) 書き込み量は現状（毎確定 +1 の CAS）と同じ。Sekka 本家型の「変わらなければ書かない」は読み内だけで完結する設計だから成り立つ。
- **あいまい一致で確定した候補はどうなるか。** 候補自体の `learn_pair`（一致した辞書キーと生の語）に通し番号を付ける。段（D-144）は崩さないので、完全一致の候補を追い越さない。あいまい段の中だけ「直近に選んだ語が先頭」。同じ表記が完全一致とあいまいの両方に出たときのマージは、現行 D-147 どおり「同じ段の中でだけ最大」。
- **通し番号 0（未学習）同士はどう並ぶか。** マスター辞書の格納順を保つ（`sort_by` は安定ソート、段 → 通し番号降順 → tier → score）。

### A-3. Table Stakes

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| 確定のたびに（読み, 語）へ次の通し番号を付ける。重複エントリを作らない | MRU の定義そのもの。全 IME が1語1エントリ | LOW | `UserDict::record_selection` を置換。通し番号の採番は `sled::Db::generate_id()`（単調・再起動をまたぐ・非連続、sled 0.34.7 `db.rs:240-250`）が使える。**u64**（現行 `frequency: u32` には入らない）。CAS クロージャは再実行されるので `generate_id()` はクロージャの外で1回だけ呼ぶ |
| `sort_candidates`: 群 → 段（D-144）→ **通し番号降順** → tier → score | A2。段の保持が RANK-01 の回帰防止 | LOW | `b.frequency.cmp(&a.frequency)` を置換。`candidate.rs` のテスト約6本（RANK-01/02・D-145・D-146）を期待値ごと更新 |
| 重複マージ: 同じ段の中で最大の通し番号、別段の通し番号は持ち込まない | A4。D-147 の `Kado`→角 経路を再発させない | LOW | `merge_candidate` のフィールド名と比較のみ。ロジックは不変 |
| 単語登録 = 確定と同じプリミティブ（先頭へ移す） | A3。経路が2本あるとインデックスフック（D-73/D-95）の取りこぼしを生む（`update_entries_atomically` の注記） | LOW | `record_registration` は `record_selection` の別名にするか削除。REG-06（同一組は1エントリ）・REG-07（登録語が次の変換で第1候補）・REG-08（あいまいでも出る）は維持。グローバル採番なので登録語は**全読み横断で最新**になる（現行の「その読みの最大＋1」より強い） |
| 一度きりの移行（A5）: 読みごとの frequency 降順を保つ | 学習の中身を黙って失わない。ddskk には頻度が無いので前例は無く、本実装固有の責務 | MEDIUM | 下の O-4 参照。**冪等かつ途中で落ちても再実行で完走**すること。移行後に旧 `frequency` を残さない |
| 学習点は `flush_last_commit` 1か所のまま（D-34/D-37）。選び直しの途中の候補・BackSpace で戻った確定は記録しない | 回帰防止。Mozc の `revert_cache` に当たる要求を、遅延コミット（D-08改）がすでに満たしている | LOW | 変更不要。テストは既存を通すだけ |
| 永続化: SIGKILL 後も残る（REG-09 の `save()` 規律）。記録失敗は確定を止めない（D-35） | 既存要件の維持 | LOW | 通し番号の採番失敗（`generate_id` の `Err`）も D-35 と同じく捨てて確定を続ける |
| `sekka-dict-tool dump` の3列タブ区切り（読み・語・数値）を維持 | `e2e/test_learning_persistence.py:170`・`test_word_registration.py:187` が `int(...)` でパース。列数を変えるとE2Eが落ちる（D-101） | LOW | 3列目の意味が「通し番号」に変わるだけ。値は assert されていない。`examples/inspect-candidates.rs`・`libsekka/README.en.md:42`・`specs/.../data-model.md:85,108,176`・`.planning/intel/constraints.md:18,32` の「選択頻度」の記述も更新 |
| 学習の単体テスト全面更新（`user_dict.rs` の frequency 参照約25箇所、`candidate.rs` 約20、`context.rs` 約10） | 期待値が「回数」から「順序」へ変わる | MEDIUM | 「8スレッド×100回で正確に800」型は「全エントリの通し番号が互いに異なり、最後に書いた語が最大」型へ置き換える（CAS 不変条件の言い換え） |

### A-4. Differentiators

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| グローバル通し番号によるあいまい段内の読み横断 MRU（打ち間違いでも「直前に選んだ語」が先頭） | 本家・ddskk・libskk に無い。D-145 の「前回選んだあいまい候補を第1候補にする」を回数でなく新しさで保てる | LOW（A1 の副産物） | 効く範囲はあいまい段のみ。完全一致段は読み内で完結する見かけは本家と同じ |
| 移行で**読み横断**の順序も現行どおりに残す | 移行直後にあいまい段の並びが変わらない（現行は頻度で読み横断に並べている） | LOW〜MEDIUM | 全（読み, 語）を `(frequency 昇順, 読み内の Vec 位置の降順, 読み昇順)` で並べて 1.. の通し番号を割る。読み内の順序は現行の安定ソート（同頻度は Vec 先頭が上）と一致する |
| 再登録で先頭へ移す | 本家は登録済みなら動かさない。本実装は D-182 から既に動かす | LOW（既存を維持） | A3 の統合で自然に残る |

### A-5. Anti-Features

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| 頻度＋新しさの混合スコア・減衰（Mozc 型） | 誤選択1回で第1候補が入れ替わる MRU の弱点を和らげたい | A1 の決定と衝突。重みづけ・減衰の調整面が増える。調整に使う実使用データが無い | 判断は MRU のまま。弱点は A-6 のとおり「受け入れ済みのトレードオフ」として記録 |
| 学習単位を「入力綴り→語」へ（RANK-F1） | 打ち間違いを同じ綴りで打ち直したとき完全に再現できる | ユーザー辞書の形式変更を伴う。v1.4 の範囲外と確定済み | 持ち越し |
| libskk 式の「先頭と入れ替え」 | 実装が単純 | 3番目を選ぶと元の先頭が3番目に落ち、残りの順序が MRU でなくなる | 通し番号の降順ソート（自然に先頭移動・残りは相対順を保つ） |
| LRU 容量上限・エビクション・エイジング | 辞書が際限なく伸びるのを避けたい | Mozc が容量を持つのはハッシュストレージゆえ。本実装は疎オーバーレイ（D-40）でエントリが小さく、上限の根拠になる実測が無い | 持たない。肥大が実害になってから別 milestone |
| 学習の無効化・順序固定トグル（ddskk の `skk-jisyo-fix-order`、Mozc のシークレット） | プライバシー・順序の予測可能性 | 設定トグルは「モードを一つ作る」扱い（モードレス優先） | v1.3 の Alt 素通しと同じ扱いで入れない |
| 旧 `frequency` と通し番号の二重保持（ダウングレード互換） | 0.4.0 に戻せる | 二重管理は A5 の「一度だけ移行」を壊し、整合性の検査対象が倍になる | 片道移行と明記。リリースノートに書く |
| 数字・記号を学習から除外（Mozc 型） | 数字は毎回違う | 本実装の記号は D-25 で「第1候補は辞書順、先頭化は学習に任せる」と決め済み。`#` の数字候補は `learn_pair == None` で既に対象外 | 現状維持 |
| 読みごとのローカル通し番号 | 実装が局所的 | 読み横断（あいまい段）の比較ができなくなり A1 の目的が消える | グローバル採番 |

### A-6. 受け入れ済みのトレードオフ（記録のみ）

誤って2番目を1回選ぶと、次から第1候補が入れ替わる（todo の例: 赤化×5 → 石火×1 で石火が先頭）。頻度方式にあった「何度も選んだ語が簡単には落ちない」安定性は失われる。ユーザーの確定判断なので緩和策は持ち込まない。

---

## Part B: ローマ字規則の補完

### B-1. 4表の比較（規則表を機械抽出して突き合わせた）

本家は `sekka-roman-lib.el` の `sekka-kana->roman-alist-short`（同じローマ字が複数あるときは**先に出た側が勝つ**＝`sekka--alist-to-roman->kana-hash`）。ddskk は `skk-vars.el` の `skk-rom-kana-base-rule-list`、libskk は `rules/default/rom-kana/default.json`、Mozc は `data/preedit/romanji-hiragana.tsv`。

| キー | 本家（非AZIK） | ddskk | libskk | Mozc | 現行 v1.3 | 推奨 |
|------|---------------|-------|--------|------|-----------|------|
| che / tye | ちぇ | ちぇ | ちぇ | ちぇ | 無 | ちぇ（4表一致） |
| cye | 無 | ちぇ | ちぇ | ちぇ | 無 | 対象外（確定済み。他3表にはある旨のみ記録） |
| she / sye | しぇ | しぇ | しぇ | しぇ | 無 | しぇ |
| je / jye / zye | じぇ | じぇ | じぇ | じぇ | 無 | じぇ |
| dye | ぢぇ | ぢぇ | ぢぇ | ぢぇ | 無 | ぢぇ |
| kye / gye / nye / hye / bye / pye / mye | きぇ/ぎぇ/にぇ/ひぇ/びぇ/ぴぇ/みぇ | 同左 | 同左 | 同左 | 無 | 同左 |
| rye | **無**（`っりぇ` の `rrye` 行はあるのに基底行が無い。逆表 `kana_romaji.rs` には `りぇ` あり） | りぇ | りぇ | りぇ | 無 | りぇ（O-5） |
| tyi | **ち** | ちぃ | ちぃ | ちぃ | 無 | **O-1** |
| dyi | **でぃ**（`dhi` の別名） | ぢぃ | ぢぃ | ぢぃ | 無 | **O-1** |
| thu | **てぅ** | てゅ | てゅ | てゅ | 無 | **O-1** |
| dhu | **でぅ** | でゅ | でゅ | でゅ | 無 | **O-1** |
| wi / we | うぃ / うぇ | うぃ / うぇ | うぃ / うぇ | うぃ / うぇ | **ゐ / ゑ** | **O-2** |
| whi / whe / who | うぃ / うぇ / うぉ | 無 | 無 | うぃ / うぇ / うぉ | 無 | うぃ / うぇ / うぉ |
| wha / whu | 無 / う（AZIK 除外リストに `whu`） | 無 | 無 | うぁ / う | 無 | 任意（B-3 の D-R2） |
| yi | ゐ | 無 | 無 | **無** | 無 | ゐ（確定。他3表に同キーの別割当は無いので衝突しない） |
| wyi / wye | 無 | 無 | 無 | ゐ / ゑ | 無 | 任意（D-R3） |
| ye | 無 | いぇ | いぇ | いぇ | 無 | 任意（D-R4） |
| vu / va / vi / ve / vo | う゛ / う゛ぁ / う゛ぃ / う゛ぇ / う゛ぉ | 同左 | 同左 | ゔ(U+3094) 系 | 無 | **う゛（U+309B）**（確定。マスター辞書の見出しと一致） |
| lya / lyu / lyo / lwa | ゃ / ゅ / ょ / ゎ | 無 | 無 | 同左 | 無（`xwa`・`xya` 系はある） | 同左（確定） |
| nyi / kyi / hyi 等 `-yi` 系 | 無 | にぃ / きぃ / ひぃ | 同左 | 同左 | 無 | 任意（D-R1） |
| ca ci cu ce co | ちゃ ち ちゅ ちぇ ちょ | 無 | 無 | **か し く せ こ**（c を k/s の別名に） | 無 | 入れない（A-R2） |

本家の非 AZIK 表の定義: 本家は逆引き側だけを `sekka-azik-exclude-list` で絞る（順引き `sekka-roman->kana-hash-short` は絞らない）。todo の「AZIK 専用キーを除く」はこの除外リストを基準にした読み。除外されていない `q`→ん・`wso`→うぉ・`xxa` 系・`@`/`;` の促音は AZIK 由来と見て取り込まない。

### B-2. 質問への答え（エッジケース）

- **`nye` と `n`+`ye`。** 本家は文字列全体の最長一致（4→3→2→1文字）なので `nye`→にぇ が勝つ。本実装の状態機械でも `n` の直後の `y` は `try_convert` が「ん」にせず保留するので同じ結果（`romaji.rs:128-134`）。`nye` を足しても `n` の処理は変わらない。「ん」+「ye」を打ちたいときは `nn` か `n'`。ただし `ye` 規則は本家に無いので `n'ye` は「んyえ」になる（ddskk・libskk・Mozc は `ye`→いぇ）。
- **`nn` の消費。** `nn`→ん が先に確定するので `kannya` は「かんや」。「かんにゃ」は `kannnya`。Mozc・libskk も `nn`→ん なので他 IME と同じ。今回の対象外。
- **`yi`→ゐ。** 4表のうち本家だけ。他3表は `yi` を割り当てていないので衝突は無い。現行は `yi` を打つと「yい」になる。**副作用:** `try_convert` は一致しない先頭1文字を素通しして残りを再処理するので、`-yi` 系（`kyi` 等、本家に規則が無い）は今まで「kyい」だったものが「kゐ」になる。ゐ が混入するのは見た目に紛らわしい。D-R1（`-yi` 系の補完）で消せる。
- **`who`→うぉ。** 本家と Mozc が一致（ddskk・libskk は `wh` 系が無い）。`wh` が有効な接頭辞になるので、`wha` は現行どおり「wは」のまま（`wh` 接頭辞は残るが `wha` に規則が無く `w` が素通しされる）。気になるなら D-R2。
- **v 行の字形。** 「う゛」は U+3046 + U+309B（SKK-JISYO.L の見出しも同じ。実測で `ゔ` U+3094 の見出しは 0 件、U+3099 結合文字も 0 件）。Mozc だけが `ゔ`。字形を取り違えると**索引に一致しないまま黙って辞書を引けない**。単体テストでコードポイントを固定すること。
- **促音との組み合わせ。** `ttye`→っちぇ、`jje`→っじぇ、`vva`→っう゛ぁ は現行の汎用促音規則（同じ子音の連続、母音と `n` を除く）で解決する。本家は `っ` 行を約100行持つが、**写さない**（汎用規則で足りる。表を写すと本実装の状態機械と二重になる）。
- **`is_strictly_convertible` の範囲拡大。** 小文字だけの入力で、新しく有効になった音節のみで構成されるもの（例 `java` = `ja`+`va`）は `Symbol` から `HiraganaConvertible` に移る。辞書経路でも半角・全角英字の4フォールバックは必ず付くので実害は小さいが、E2E で ASCII 語（`java` など）の挙動を1件固定しておく。

### B-3. Table Stakes

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| -ye 拗音の全規則（`che/tye`, `she/sye`, `je/jye/zye`, `dye`, `kye`, `gye`, `nye`, `hye`, `bye`, `pye`, `mye`） | 4表一致。現状は逆表（`kana_romaji.rs`）だけが「ちぇ」を知る非対称（todo 記載）。ユーザー報告の `tye` | LOW | `romaji.rs` の `rule!` を足すだけ。各規則に `convert()` テスト |
| v 行 `va/vi/vu/ve/vo`→「う゛」「う゛ぁ」… | todo 確定。3表が同字形 | LOW | 出力は `"\u{3046}\u{309B}"` を含む |
| **v 行のカタカナ候補を「ヴ」にする**（`う゛`→`ヴ`、`う゛ぁ`→`ヴァ`） | これが無いと「ヴァイオリン」を Ctrl-K（カタカナ）で出せず、登録モードで語を組み立てるときにも出せない（辞書側の見出しは2キーしか無い） | LOW | `candidate.rs` の `hiragana_to_katakana`（285行付近）で `う゛`→`ヴ` を先に置換してから +0x60。本家は未対応なので本実装の上乗せ。これを v 行の完了条件に含める |
| `whi/whe/who`、`lya/lyu/lyo/lwa`、`yi`→ゐ | todo 確定 | LOW | `yi` の副作用は B-2 |
| 規則追加後も既存規則に届く（`ch`/`sh`/`ty`/`ky`/`w`/`l`/`v`/`y` の接頭辞、`nya`・`n'`・`nn`、促音）。`is_strictly_convertible` の同期（同関数は規則表を共有するので追加で自動追従するが境界テストを足す） | 状態機械の接頭辞判定は全規則への `starts_with` 走査（`romaji.rs:160-163`）。規則を足すと「次の文字を待つ」状態が増える | LOW〜MEDIUM | `wh`・`v`・`lw`・`yi` が新しい待ち状態。`feed` 単位のテスト（途中状態のバッファ）を付ける |
| 逆表（`kana_romaji.rs`）は変更しない | 索引の入力。変えると `master-dict.db` の再生成が要る | LOW | todo 手順3の「対になっているか確認」は確認だけ。しぇ・じぇ・きぇ… は逆表に既にある（ぢぇ・うぃ等の欠落は索引の正準形が Hepburn 1通りなので問題にならない） |

### B-4. Differentiators（任意。todo 外。Complexity は LOW、`romaji.rs` に行を足すだけ）

| ID | Feature | Value | Notes |
|----|---------|-------|-------|
| D-R1 | `-yi` 系（`kyi gyi syi zyi jyi tyi dyi nyi hyi byi pyi myi ryi`）→ きぃ… | `yi`→ゐ の副作用で「kゐ」が出るのを消す。ddskk・libskk・Mozc が持つ | O-1 の `tyi`/`dyi` を ちぃ/ぢぃ にするならこの族の一員として自然に入る |
| D-R2 | `wha`→うぁ、`whu`→う | `wh` 行の穴埋め（Mozc は持つ。本家は AZIK 除外のため無し） | 入れないなら `wha` は現状どおり「wは」 |
| D-R3 | `wyi`→ゐ、`wye`→ゑ | Mozc の標準的な ゐ・ゑ の綴り。`wi`/`we` を うぃ/うぇ に直す（O-2）場合の逃げ道 | `yi`→ゐ（確定）と併存して問題なし |
| D-R4 | `ye`→いぇ | ddskk・libskk・Mozc 一致。`n'ye` の「んyえ」を消す | マスター辞書の見出しは `いぇん` 1件のみで実利は小さい |

### B-5. Anti-Features

| ID | Feature | Why Requested | Why Problematic | Alternative |
|----|---------|---------------|-----------------|-------------|
| A-R1 | AZIK 専用キー（`kf`, `kz`, `kq`, `q`→ん, `wso` 等）と `@`/`;` の促音 | 本家の表にそのまま載っている | 確定済み範囲外。`q` や `;` を食うと通常入力と衝突 | 取り込まない |
| A-R2 | `c` 行（`ca ci cu ce co`） | 本家の非 AZIK 表に載っている | **本家は ca→ちゃ、Mozc は ca→か（c を k/s の別名）で意味が真逆。** 利用者の期待が割れ、どちらを選んでも誰かの手癖を壊す | 入れない（`cye` を対象外にした判断と同じ筋。`cye` 自体は ddskk・libskk・Mozc にある） |
| A-R3 | 本家の `っ` 行（約100行）の転記 | 表を丸写しすれば本家と一致 | 汎用促音規則と二重定義になり、不一致が出たときどちらが正か分からなくなる | 汎用規則のまま。新規則ごとに `tt`+規則の結合テストで担保 |
| A-R4 | 本家の文字列全体最長一致への置換 | 本家と同じ実装になる | 本家は1文字でも不一致なら全体が `nil`（失敗）になる。本実装は未確定のバッファを保ち、一致しない文字を素通しする設計（D-26）と別物 | 現行の状態機械を維持 |
| A-R5 | `ゔ`（U+3094）で v 行を出す | 現代的な字形（Mozc） | マスター辞書の見出し「う゛」と一致せず、辞書を黙って引けない | 「う゛」(U+3046 U+309B)。カタカナ側で `ヴ` に直す |
| A-R6 | ローマ字表のユーザー設定化 | Mozc の「ローマ字テーブル」のように調整したい | 設定面（モード）が増える。モードレス優先 | 固定表。規則の追加は milestone ごとに |

---

## 決めてから実装に入る点（Open Decisions）

todo が出力を指定していない、または todo の外に現行との食い違いがある箇所。いずれも**推奨を付けた**ので、異論が無ければ discuss-phase で追認だけでよい。

| ID | 論点 | 選択肢 | 推奨と根拠 |
|----|------|--------|------------|
| O-1 | `tyi` / `dyi` / `thu` / `dhu` の出力 | (a) 本家の値（ち / でぃ / てぅ / でぅ）。(b) 他3表の値（ちぃ / ぢぃ / てゅ / でゅ） | **(b)**。ddskk・libskk・Mozc の3表が全部一致し、本家だけが外れ値。`てぅ` は標準の小書き結合ではない（デュ・トゥ はあるが テゥ は無い）。`tyi`→ち だと `ti`→ち と同じで規則が冗長。`dyi`→でぃ は同じ表の `dya/dyu/dyo`=ぢゃ/ぢゅ/ぢょ と族がずれる。(b) なら D-R1 の `-yi` 系に一貫して収まる。マスター辞書の見出しは `でゅ` 1・`てぅ` 0・`でぅ` 0・`ちぃ` 0・`ぢぃ` 0 件でどちらにも決め手は無い。打鍵例: (a)(b) とも `thu` は3打鍵 |
| O-2 | `wi` / `we`（現行 ゐ / ゑ） | (a) 現状維持。(b) うぃ / うぇ に変える（ゐ・ゑ は `yi`＋D-R3 の `wyi/wye`） | **(b)**。本家・ddskk・libskk・Mozc の4表すべてが `wi`→うぃ。現行だけが ゐ。今回 `whi`→うぃ と `yi`→ゐ を足すと、`wi`→ゐ は「ゐ に行く経路が2本・うぃ は `whi` の1本」という歪みになる。マスター辞書は 見出し `うぃ` 4・`うぇ` 10・`うぉ` 1 に対し `ゐ` 3（うち1件は送りあり `ゐr`）。ただし**既存の挙動変更**なので todo の外。(a) を選ぶなら理由を記録する |
| O-3 | 第1候補の確定を記録するか | (a) 毎回記録（現行）。(b) 先頭のままなら書かない | **(a)**。A-2 の3理由。(b) は読み内で完結する本家の前提 |
| O-4 | 移行の方式 | 旧エントリの検出: (a) JSON のフィールド有無（自己記述的）。(b) 別 tree / 版数キー | 実装前に ARCHITECTURE で決める。**要件は3つ: 冪等、読みごと途中で落ちても再実行で完走、移行前に UserDict の `lookup` を返さない。** 順序の割り振りは A-4 の `(frequency, Vec位置, 読み)` |
| O-5 | `rye` を足すか | 足す / 足さない | **足す**。本家に `っりぇ` の `rrye` 行（意図）と逆表 `りぇ` があるのに基底の `rye` だけ抜けた穴で、他3表にある。todo の列挙（`gye, nye, hye, bye, pye, mye`）にも無いが「-ye 拗音すべて」という目的に沿う |

## Feature Dependencies

```
[グローバル通し番号の採番 (generate_id, u64)]
    ├──requires──> [UserDict の保存形式変更 (frequency u32 → 通し番号 u64)]
    │                  └──requires──> [一度きりの移行 (A5)]  ← open() の中で lookup より前に完了
    ├──enables───> [sort_candidates の段内 MRU (A2)]
    │                  └──requires──> [merge_candidate の同段最大 (A4)]
    └──enables───> [単語登録 = 確定の「先頭へ移す」統合 (A3)]
                       └──requires──> [REG-06/07/08/09 のテスト再通過]

[sekka-dict-tool dump の3列維持] ──constrains──> [保存形式変更]  (E2E が int() でパース)

[v 行の「う゛」規則] ──requires──> [hiragana_to_katakana の 「う゛」→「ヴ」]  (無いと「ウ゛ァ」)
[wi/we の変更 (O-2)] ──enhances──> [whi/yi の追加]  (ゐ/うぃ の経路が一貫する)
[-yi 系 (D-R1)] ──mitigates──> [yi→ゐ の「kゐ」副作用]
[kana_romaji.rs] ──independent──  (触らない。触ると master-dict.db 再生成)
```

### 依存メモ（既存コード）

- **MRU と ローマ字は独立**（共有ファイルなし）。別フェーズにでき、並行可能。
- MRU 側が触る既存点: `libsekka/src/dictionary/user_dict.rs`（`record_selection`/`record_registration`/`lookup`/`prefix_search` のソート、`open`）、`dictionary/mod.rs`（`DictEntry.frequency`・トレイトの2メソッド）、`candidate.rs`（`Candidate.frequency`・`sort_candidates`・`build_candidates`）、`context.rs`（`merge_candidate`・`flush_last_commit`・登録の `finish_registration`）、`bin/sekka-dict-tool.rs`（dump 書式）、`examples/inspect-candidates.rs`。
- 通し番号は u32→u64。`Candidate.frequency` を `u64` へ広げるか名前を替えるかで `candidate.rs` のテスト構築子が全部変わる（`frequency: 0` の直書きが約30箇所）。**名前も `seq`/`recency` に替える**のを推奨（意味が頻度でなくなるので、頻度のままだと将来の読み手を誤誘導する）。
- ローマ字側が触る既存点: `libsekka/src/romaji.rs`（規則表のみ。`try_convert`・`is_strictly_convertible` は変更不要）、`candidate.rs`（`hiragana_to_katakana`）。E2E: `Vaiorin` の Ctrl-K、`tye` 等の1〜2件。
- `kana_romaji.rs` はマスター辞書のビルド入力。**触らない**（B-3）。

## MVP Definition

### v1.4 に入れる（P1）

- [ ] 通し番号による学習（採番・記録・段内ソート・同段マージ・登録の統合）— A1〜A4
- [ ] 既存ユーザー辞書の一度きりの移行（読み内順序保持、読み横断順も保つ）— A5
- [ ] -ye 拗音の全規則＋`rye`・v 行・`whi/whe/who`・`lya/lyu/lyo/lwa`・`yi`→ゐ
- [ ] v 行のカタカナ「ヴ」変換
- [ ] O-1 / O-2 の決定（実装前）

### 余力があれば（P2）

- [ ] D-R1 `-yi` 系（O-1 を (b) にするなら実質セット）
- [ ] D-R3 `wyi/wye`（O-2 を (b) にするなら実質セット）
- [ ] 隔離 fcitx5 の E2E: MRU（2番目を選ぶ→次回先頭、あいまい段の読み横断）、`tye`→ちぇ、`Vaiorin` の Ctrl-K

### 持ち越し（P3）

- [ ] D-R2 `wha/whu`、D-R4 `ye`→いぇ
- [ ] `kana_romaji.rs` の3文字キー（`う゛ぁ`）到達不能の修正（2キーのみに影響。直すなら `master-dict.db` 再生成と同時）
- [ ] RANK-F1（入力綴り単位の学習）、混合スコア

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| 通し番号による MRU（記録・ソート・マージ） | HIGH | MEDIUM | P1 |
| 登録の確定への統合 | MEDIUM | LOW | P1 |
| 既存辞書の移行 | HIGH（データを失わない） | MEDIUM | P1 |
| -ye 拗音（`tye` 報告の解消） | HIGH | LOW | P1 |
| v 行（規則）＋ヴ変換 | MEDIUM | LOW | P1 |
| `whi/whe/who`・`lya…lwa`・`yi` | LOW〜MEDIUM | LOW | P1 |
| O-2 `wi`→うぃ | MEDIUM（ウィンドウ・ウェブ等） | LOW | P1（要判断） |
| `-yi` 系 / `wyi,wye` | LOW | LOW | P2 |
| `wha/whu`・`ye` | LOW | LOW | P3 |
| 混合スコア・容量上限・学習トグル | LOW | HIGH | 見送り |

## 他 IME との機能比較（要約）

| 機能 | 本家 Sekka | ddskk | libskk | Mozc | 本実装の方針 |
|------|-----------|-------|--------|------|--------------|
| 学習 | キー内の先頭移動 | キー内の先頭移動＋見出し再挿入 | キー内の swap | LRU＋文脈スコア | **グローバル通し番号の MRU、段（完全/あいまい）は保つ** |
| 第1候補の確定を記録 | しない | する | しない | する | する（現行維持） |
| 単語登録の位置づけ | 先頭挿入、登録済みは動かさない | 通常確定と同経路 | 同左 | – | 通常確定と同経路（先頭へ移す） |
| 規則表の `wi` | うぃ | うぃ | うぃ | うぃ | うぃ（O-2、要判断） |
| `thu`/`dhu` | てぅ/でぅ | てゅ/でゅ | てゅ/でゅ | てゅ/でゅ | てゅ/でゅ（O-1、要判断） |
| v 行 | う゛ | う゛ | う゛ | ゔ | う゛＋カタカナは ヴ |

## Sources

- 本家 kiyoka/sekka `0f73ee9`（ローカル clone）: `emacs/sekka-roman-lib.el`（表と `sekka-azik-exclude-list`、`sekka--alist-to-roman->kana-hash` の先勝ち）、`emacs/sekka-jisyo.el:479-509`（`sekka-jisyo-kakutei`）・`:600-625`（`sekka-jisyo-register-word`）、`emacs/sekka.el:522-535`（確定時に `kouho` の第3要素＝辞書キーを渡す、`kind == 'j` のみ学習）— HIGH
- ddskk `skk.el`（`skk-update-jisyo-original`、`skk-update-jisyo-1`、`skk-jisyo-fix-order`）と `skk-vars.el`（`skk-rom-kana-base-rule-list`）— https://github.com/skk-dev/ddskk — HIGH
- libskk `libskk/user-dict.vala:271-292`（`select_candidate`）と `rules/default/rom-kana/default.json` — https://github.com/ueno/libskk — HIGH
- Mozc `src/rewriter/user_segment_history_rewriter.cc`（`Finish`/`Rewrite`、`history_learning_level`、`kRevertCacheSize`）と `src/data/preedit/romanji-hiragana.tsv` — https://github.com/google/mozc — HIGH（学習のスコア式・文脈特徴量の詳細は未精読のため本書では断定していない）
- SKK-JISYO.L（nix store の `skk-jisyo-l-0-unstable-2026-04-11`、EUC-JP を復号して集計）: 見出しの `う゛`(U+309B) 2件・`ゔ`(U+3094) 0件・`ゐ` 3・`うぃ` 4・`うぇ` 10・`うぉ` 1・`でゅ` 1・`てぅ`/`でぅ`/`ちぃ`/`ぢぃ` 0 — HIGH（実測）
- sled 0.34.7 `src/db.rs`（`Db::generate_id` の単調性・永続性・非連続）— HIGH
- ローカルコード: `libsekka/src/{romaji,kana_romaji,candidate,context,conversion}.rs`・`dictionary/{user_dict,mod}.rs`・`bin/sekka-dict-tool.rs`・`e2e/test_{learning_persistence,word_registration}.py`・`.planning/todos/pending/2026-09-28-switch-learning-to-mru.md`・`2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md` — HIGH
- Web 検索（Mozc の romaji 表の概観、ローマ字表の一般解説 sljfaq.org）は一次資料の裏取り程度にのみ使用 — LOW〜MEDIUM

---
*Feature research for: fcitx5-sekka v1.4（MRU 学習とローマ字規則の補完）*
*Researched: 2026-10-02*
