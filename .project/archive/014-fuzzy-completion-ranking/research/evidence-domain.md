# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。

## Finding: 本家 sekka（現行の pure elisp 版）の SymSpell の並びは「距離 → 長さの差 → 送りあり後」だけで、頻度も前方一致も同点の決め手も無い

- **Claim**: kiyoka/sekka（commit `0f73ee9dc98f8ed5214e9a4013505e9ff3e05015`）の `sekka-symspell-search` は `(dist . key)` を「距離昇順、同距離ではクエリとの長さの差の昇順」で sort し、`sekka-jisyo-approximate-search` はクエリがひらがなのとき「距離昇順 → 送りありキーを後ろ」で sort し直すだけである。結果の元の並びは `maphash` で作ったリストで、同点の順は定義されていない。`sekka-henkan--okuri-nashi` は「完全一致 → JW=1.0 → SymSpell（dist>0）→ JW<1.0」の順に `append` し、件数の上限は `limit` 引数のみ。よって本家にも Henka の埋没を解く仕組みは無い（libsekka の今の並びは本家準拠＋かな昇順の決め手）。
- **Source**: https://github.com/kiyoka/sekka/blob/0f73ee9dc98f8ed5214e9a4013505e9ff3e05015/emacs/sekka-symspell.el （`sekka-symspell-search` の末尾の sort）、同 `emacs/sekka-jisyo.el`（`sekka-jisyo-approximate-search`・`sekka-jisyo--okuri-key-score`）、同 `emacs/sekka-henkan.el:83-140`（`sekka-henkan--okuri-nashi`）
- **Confidence**: high
- **Why it matters here**: 本家準拠のままでは SC1 を満たせない。並べ方は v1.2 以降の方針どおり本家から離れて選ぶ必要がある（INTENT の Problem の「並べ方の出どころ」）。

## Finding: 旧本家 sekka（Ruby/Nendo サーバ版）はあいまい候補を「ローマ字どうしの Jaro-Winkler の降順 → ローマ字キー昇順」で並べていた

- **Claim**: 旧 `lib/sekka/henkan.nnd`（commit `e6c06e20dd58210e0d9ddcfcbed537021e633007`）の `approximate-search` は、ローマ字キーに対する JW 検索（閾値 0.94、逆順文字列の検索 `"r"` は 0.970）の結果に `nn-heuristics`（入力・キーの `nn` と読みの「ん」の数が合えば点数を 1.1 倍）をかけ、`(1.0 - score, roman-key)` で sort していた。かなの SymSpell は無く、並びはローマ字の類似度そのものだった。逆順文字列でも JW を引くのは、語頭側の誤りを拾うための別経路である。
- **Source**: https://github.com/kiyoka/sekka/blob/e6c06e20dd58210e0d9ddcfcbed537021e633007/lib/sekka/henkan.nnd （`nn-heuristics` 50-68 行、`approximate-search` 77-112 行、`henkan-okuri-nashi` 153-176 行）
- **Confidence**: high
- **Why it matters here**: 「ローマ字どうしの JW で並べる」は本家自身の先例があり、「ん」（`n`）の扱いを特別に重み付けした先例もある。N1（語の名指し禁止）に触れない一般的な性質による並べ方の例になる。

## Finding: SymSpell 本来の並びは「編集距離 → 語の頻度」で、頻度が唯一の同点の決め手

- **Claim**: SymSpell の README は Verbosity `All` を "All suggestions within maxEditDistance, suggestions ordered by edit distance, then by term frequency"、`Closest` を "All suggestions of smallest edit distance found, suggestions ordered by term frequency" と定める。距離が同じ候補を分けるのは頻度だけで、編集の位置・種類は見ない。
- **Source**: https://github.com/wolfgarbe/SymSpell （README の Verbosity の節）
- **Confidence**: high
- **Why it matters here**: SKK-JISYO.L には頻度が無いので、SymSpell の設計どおりにすると距離1の数百件が同点のまま残る。頻度の代わりになる別の信号が要る（INTENT の Risks の1つ目）。

## Finding: Jaro-Winkler の前方一致の加点は「誤りは語頭ほど少なく、右へ行くほど単調に増える」という実測に基づく

- **Claim**: Winkler（Census Bureau RR94/05）は、前方一致の加点（先頭4文字まで）を "based on ideas from a very large empirical study by Pollock and Zamora (1984) ... The study showed that the fewest errors typically occur at the beginning of a string and the error rates by character position increase monotonically as the position moves to the right." と説明している。
- **Source**: https://www.census.gov/content/dam/Census/library/working-papers/1994/adrm/rr94-5.pdf （§2 Approximate String Comparison。PDF のストリームを展開して該当文を確認）（確度の注: （JW の作者自身の説明。ただし Pollock & Zamora の原著は開けていない））
- **Confidence**: high
- **Why it matters here**: 末尾の1かな落ち（Henka＝へんかん）は「語末の誤り」で、語頭が一致する候補を前に出すのは文献の裏付けがある。逆に今の tier1 は語頭の置き換え（あんか・いんか…）を語末の挿入（へんかん）より前に並べている。

## Finding: 編集の位置（語頭・語中・語末）で誤りの確率を変えると、頻度が一様でも訂正精度が上がる

- **Claim**: Brill & Moore（ACL 2000）は編集を位置 {start of word, middle of word, end of word} で条件付け、"Positional information is a powerful conditioning feature for rich edit operations" と述べる。言語モデルが一様（"a language model that assigns uniform probability to all words"）の条件で、1文字の編集だけ（max window 0）でも 1-best が 87.0% → 88.7%（"a 13% relative improvement in 1-best accuracy"）、window 4 では 22% の相対改善。
- **Source**: https://aclanthology.org/P00-1037.pdf （§2 と Table 1・2。LZW ストリームを展開して確認）
- **Confidence**: high
- **Why it matters here**: 頻度の無い SKK-JISYO.L と同じ「一様な言語モデル」の条件で、編集の位置が並べ方の有効な信号になることの実証。「置き換え・挿入・削除の種類や位置で重みを変える」案の根拠。

## Finding: Mozc の予測の並びは「言語モデルのコスト − 500·log(1 + 残りの読みの長さ)」で、長い補完ほど加点される

- **Claim**: `DictionaryPredictor::SetPredictionCost` は `result.cost = cost - kCostFactor * log(1.0 + max(0, key_len - query_len))`（`kCostFactor = 500`）で、コメントは "lang_prob(w) * (1 + remain_length) represents how user can reduce the total types by choosing this candidate" とする。同じ読みの候補の順は言語モデル（頻度由来の語のコスト）だけで決まる。
- **Source**: https://github.com/google/mozc/blob/022575cac15d137e593cda8899f9aeeaecde8c90/src/prediction/dictionary_predictor.cc （`SetPredictionCost`、793-863 行）
- **Confidence**: high
- **Why it matters here**: Mozc の予測は打鍵の節約を目的に長い補完を優遇するが、主たる順位は頻度。頻度の無い sekka で長さの加点だけを真似ると、へんかん（+1）より長い読みが前に来て SC1 と逆向きになる。sekka の tier1（長さの差が小さいほど前）とは方向が食い違う（矛盾として記録）。

## Finding: Mozc はローマ字入力に特有の誤りを規則で直しており、「ん」の n の数・っの重ね・ゅの後の「う」落ちを名指ししている

- **Claim**: `src/converter/key_corrector.cc` は `RewriteNN`（「んあ」→「んな」など n が少ない誤り）、`RewriteDoubleNN`（n の重ね過ぎ）、`RewriteNI`（「にゃ」→「んや」）、`RewriteM`（「m[ばぱ…]」→「ん[ばぱ…]」）、`RewriteSmallTSU`（「っっ」→「っ」）、`RewriteYu`（「きゅ[^う]」→「きゅう」など、き・し・ち・に・ひ・り＋ゅの後の長音「う」落ち）を順に試す。`RewriteYu` は後ろに文字が続くときだけ働き、語末の落ちは直さない。
- **Source**: https://github.com/google/mozc/blob/022575cac15d137e593cda8899f9aeeaecde8c90/src/converter/key_corrector.cc （47-110 行、310-360 行、401-406 行）
- **Confidence**: high
- **Why it matters here**: 「ん」と長音の「う」はローマ字入力の誤りとして実在の IME が特に扱う類である。5語の落ちたかな（ん・ん・ん・い・う）はこの類に入る。ただし Mozc は語末の落ちを規則では扱っていない。

## Finding: ddskk の読みの補完は個人辞書の「最近使った順」だけで、大辞書（SKK-JISYO.L）は既定では引かず、類似度でも並べない

- **Claim**: ddskk の `skk-completion-prog-list` の既定は `((skk-comp-by-history) (skk-comp-from-jisyo skk-jisyo) (skk-look-completion))` で、`skk-comp-from-jisyo` は辞書バッファを `skk-okuri-nasi-min` から前へ検索して、前方一致する見出し語をバッファ上の順に返す。マニュアルは「補完される見出し語がどのような順で表示されるかと言うと「最近使われた語から」となります」「個人辞書では、最近使われたエントリほど上位に来るようになっているためです」と説明する。
- **Source**: https://github.com/skk-dev/ddskk/blob/e8bf68b27021c29781dbfa6a8ef7b770565bdb5b/skk-vars.el （3239-3247 行）、同 `skk-comp.el`（283-325 行 `skk-comp-from-jisyo`・`skk-comp-search-current-buffer`）、https://ddskk.readthedocs.io/ja/latest/06_apps.html （6.4.1 読みの補完）
- **Confidence**: high
- **Why it matters here**: ddskk の答えは「学習（最近使った順）」で、sekka では D-191 がすでに同じ役を持つ（SC4 で保つ）。学習の無い初回に大辞書の候補をどう並べるかについて、ddskk には先例が無い。

## Finding: SKK-JISYO.L から計算した試算では、ローマ字の JW（または「前方一致 → ローマ字の編集距離」）で並べると5語の狙うキーが tier1 のほぼ先頭に来る

- **Claim**: SKK-JISYO.L（nix store の 2026-04-11 版）の送りなしかなキーで、読みとのかな距離1のキー（≒tier1）を信号ごとに並べ、狙うキーより前の候補数（表示文字列の数の和）を数えた（自作の Hepburn 表による近似。`kana_to_hepburn` そのものではない）。

  | 並べ方（同点はかな昇順） | Henka 変換 | Jika 時間 | Shinbu 新聞 | Setsume 説明 | Benkyo 勉強 |
  |---|---|---|---|---|---|
  | 今（長さの差 → かな） | 264 | 618 | 344 | 71 | 34 |
  | 前方一致のキーを先 → 長さの差 → かな | 5 | 23 | 3 | 0 | 0 |
  | ローマ字の Levenshtein → かな | 79 | 38 | 25 | 1 | 11 |
  | ローマ字の JW 降順 → かな | 1 | 9 | 4 | 0 | 0 |
  | 前方一致のキーを先 → ローマ字の Levenshtein → かな | 1 | 9 | 0 | 0 | 0 |
  | ローマ字の JW 降順 → 語数の降順 → かな | 0 | 9 | 4 | 2 | 0 |

  「今」の行は実測（262・629・340・72・34）とほぼ一致し、試算の模型が妥当なことを示す。Henka は完全一致2件（変化・返歌）の後なので、全体の順位は表の値＋2。「前方一致を先 → かな」は 変換 が全体で7番目になり SC1（上位5件）を満たさない（INTENT の Problem と一致）。JW の行では へんかい（変改、1語）だけが 変換 の前に残り、全体で3番目。
- **Source**: `/nix/store/4f2hd789gdqxgalc897xppj7fy0anj9n-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`（EUC-JP、送りなしのひらがなキーのみ）を読む使い捨てのスクリプト（scratchpad、リポジトリ外）。JW は p=0.1・前方4文字の標準式。（確度の注: （ローマ字表が近似、辞書の版が E2E と同じかは未確認、merge_candidate の重複除去・tier2 との関係を含まない。stack の実測で確かめる必要がある））
- **Confidence**: medium
- **Why it matters here**: SC1・SC2 を同時に満たしうる信号は「ローマ字の類似度（語頭を重く見る）」か「前方一致のキー＋ローマ字の距離」で、どちらも辞書と読みの一般的な性質だけで決まる（N1 に触れない）。

## Finding: 効く理由は「足りないかなのローマ字の長さ」で、ん・い・う は1文字、か・く・ず は2文字になる

- **Claim**: 5語で落ちたかなは ん（n）・ん・ん・い（i）・う（u）で、ローマ字では1文字の削除にあたる。同じ前方一致のキーでも へんかく（henkaku）・へんかず（henkazu）・じかけ（jikake）は2文字の差で、ローマ字の距離・JW では後ろに下がる。一方、へんかい（henkai）・じかい（jikai）・せつめん（setsumen）は1文字差で狙う語と同点になり、最後の決め手（かな昇順）で前後が決まる（へんかい < へんかん、じかい（9語）< じかん、せつめい < せつめん）。SKK-JISYO.L の送りなしキー 131,835 件のうち「1文字短い形も見出し語」のキー 30,052 件の末尾のかなは ん 2,504・き 1,671・く 1,607・う 1,571・い 1,547・し 1,493・か 1,485 で、ん・う・い が特に多いわけではない。
- **Source**: 上と同じ SKK-JISYO.L と使い捨てのスクリプト。
- **Confidence**: medium
- **Why it matters here**: 信号の正体は「かなの種類」ではなく「ローマ字で何文字ぶん違うか」なので、ん・い・う を名指しする規則（N1 に近づく）を作らずに済む。ただし1文字差どうしの同点は残り、そこを語数で割ると Setsume が後退する（説明 0→2、上の表）ので、同点の決め手の選び方は stack・pitfalls で詰める必要がある。

## Finding: libsekka にはすでにかな→Hepburn（ん→`n`）と JW の関数があり、入力のローマ字は生のまま小文字化されている

- **Claim**: `libsekka/src/kana_romaji.rs:207` の `kana_to_hepburn` は「ん」を `n` 1文字に写し、`libsekka/src/fuzzy.rs:59` の `jaro_winkler_similarity` と `fuzzy_filter_roman`（JW 降順 → かな昇順）が tier2 で使われている。tier2 のクエリは `stem_romaji.to_lowercase()`（生の入力、`context.rs` の tier2 の直前）。訓令式などで打った入力（例 `Kanzi`）は Hepburn のキーと綴りが違うので、生の入力と比べるか、`kana_to_hepburn(stem_kana)` と比べるかで値が変わる。
- **Source**: `libsekka/src/kana_romaji.rs:199-240`、`libsekka/src/fuzzy.rs:50-125`、`libsekka/src/context.rs:2187-2330`（HEAD `950fadf` の作業ツリー）
- **Confidence**: high
- **Why it matters here**: ローマ字の類似度で tier1 を並べる部品は揃っており、新しい索引を足さずに済む（憲章 IV の RSS の余裕 約4.8MB に当たらない）。比べる相手（生の入力か Hepburn に正規化した読みか）は、`Kanzi` → 漢字 など既存の E2E の第1候補（SC4）に関わる。

## Assigned questions — answers

- あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。 → 先行例のどれも「頻度の無い辞書で、あいまい一致の段の中を並べる」答えをそのまま持たない。SymSpell と Mozc は頻度（言語モデル）が主で、ddskk は最近使った順（D-191 と同じ役）だけ、現行の本家 sekka は距離と長さの差だけ（いずれも上の Finding）。頻度の代わりに使える信号として文献と先例が支えるのは (1) 編集の位置（語頭の一致を重く、語末の誤りを軽く。Winkler/Pollock & Zamora、Brill & Moore は一様な言語モデルで効果を示した）と (2) ローマ字どうしの類似度（旧本家 sekka が JW 降順で並べていた）。SKK-JISYO.L での試算では「ローマ字の JW 降順 → かな昇順」と「前方一致のキーを先 → ローマ字の Levenshtein → かな昇順」が5語すべてで今より前、Henka の 変換 は全体3番目（SC1 を満たす見込み）。「前方一致を先 → かな昇順」だけでは 変換 が7番目で SC1 を満たさない。ローマ字の Levenshtein だけでは語頭の置き換え（けんか・てんか…）と同点になり不十分。SC4（完全一致の無い入力の第1候補、`Nihogno`・`Kanzi` など）と遅延への影響は、この dimension では測っていない（stack・pitfalls の担当）。決定はしない。

## Dead ends

- 日本語のローマ字入力の誤り（脱落・挿入・置き換えの割合、語末の「ん」落ちの頻度）を数えた一次資料 — 検索で FIT2018 J-042（キーボード入力のミスタイプ分類）が見つかったが PDF は 403 で開けず、ほかに数値のある資料は見つからなかった。no reliable source found。
- Pollock & Zamora（1984, CACM 27）の原著と Kukich（1992, ACM Computing Surveys）の全文 — 前者は開けず、後者は uni-leipzig のミラーが証明書不一致と 404。位置ごとの誤り率は Winkler の要約（RR94/05）で代えた。
- 本家 sekka の SymSpell の同点の順 — `maphash` → `push` → 安定 sort なので順はハッシュ表の走査順に依存する。Emacs のハッシュ表の走査順を保証する文書は確かめられず（GNU のマニュアルは 429）、本家の同点の順は「定義されていない」として扱った。
- Mozc の typing correction（`use_typing_correction`、`typing_model_*.tsv`）— モバイルのキー配置（QWERTY mobile・フリック）向けの確率モデルで、言語モデルのコストと組み合わせて使う。頻度の無い sekka にそのまま移せないため深追いしなかった。
