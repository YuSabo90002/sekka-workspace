# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。; 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。

<!-- 実験の条件（全 finding 共通）
- 基準線: HEAD 950fadf の /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/lib/libsekka.so（以下 base）。
- 試作: libsekka を scratch（/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/09655e16-d4fa-47f6-a564-c16233ecf773/scratchpad/proto/libsekka）へ写し、
  `context.rs` の `lookup_dictionary` の tier1 のソートだけを環境変数 SEKKA_VARIANT で切り替える形にして、
  repo の flake の dev shell（rustc 1.100.1）で `cargo build --release --offline`。variant "0" は base と同じ並び（全語で一致を確認）。
- 辞書: SKK-JISYO.L（/nix/store/0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11）を `sekka-dict-tool convert` した full.db。
- 測り方: ctypes で C ABI を呼び、ローマ字を1字ずつ送って `sekka_context_trigger` を2回、`sekka_context_get_candidates` で
  選び直しの候補列を全件取る（E2E と同じく2回目の Ctrl-J の候補列。fcitx5 経由ではない）。順位は0始まり。
- 遅延: 1回目の `sekka_context_trigger`（候補を組み立てる呼び出し）の壁時計時間。50回または300回の中央値/最大。
- 一般性: SKK-JISYO.L の送りなし・ひらがなだけのキー（3〜5かな）から乱数（seed 14）で選び、末尾1かなを落とした読みを
  ヘボン式ローマ字にして打つ（ローマ字→かなで元に戻るものだけ、完全一致の候補に狙う語が含まれるものは除く）。
  狙う語は落とす前のキーの辞書の先頭の語。385 件。
- 測ったものは repo に一切書いていない（出力はこのファイルだけ）。
-->

## Finding: 埋没の主因は tier1 の「長さの差の昇順」で、置き換え（差0）がすべて末尾足し（差1）より前に来る

- **Claim**: 今の tier1 のソート（距離 → 送りあり後 → |長さの差| 昇順 → かなキー昇順、`libsekka/src/context.rs:2270-2293`）では、距離1のキーのうち長さが同じ置き換え（|差|=0、例 えんか・てんか・へいか）が、読みに1かな足したキー（|差|=1、へんかん）より必ず前に並ぶ。この「同距離内では長さの差が小さい順」は本家 `sekka-symspell-search` のソート（`sekka-symspell.el` の「距離昇順、同距離内ではクエリとの長さの差が小さい順」）そのままで、末尾1かな落ちの語を構造的に後ろへ送る。base の `Henka` では 変化・返歌（完全一致2件）の直後から 安価・行火・案下… の置き換えが並び、変換 は 262。
- **Source**: `libsekka/src/context.rs:2270-2293`、本家 `sekka-symspell.el`（scratchpad/up/sekka-symspell.el の結果ソート部）・`sekka-jisyo.el` の `sekka-jisyo-approximate-search`、base の実測（Henka 上位30件）
- **Confidence**: high
- **Why it matters here**: SC1・SC2 の直し方は「長さの差」の段を、末尾足しを前に出す基準へ置き換えるか、その前に段を足すことだと分かる。件数の上限（D-97）に触れずに済む。

## Finding: 7つの並べ方の試作で、5語の順位はこう変わる（SC1・SC2）

- **Claim**: tier1 のソートキーだけを替えた試作で、狙う語の順位（0始まり、base → 各案）は次のとおり。qr はクエリの読み（stem_kana）を `kana_to_hepburn` したもの、kr は辞書キーを同じく変換したもの、ext は「キーが読みで始まり、ちょうど1かな長い」（末尾足し）。

  | 案 | tier1 のソートキー（距離・送りあり後の後ろ、最後はかなキー昇順） | Henka 変換 | Jika 時間 | Shinbu 新聞 | Setsume 説明 | Benkyo 勉強 | SC1 | SC2 |
  |---|---|---|---|---|---|---|---|---|
  | base | |長さの差| | 262 | 629 | 340 | 72 | 34 | × | — |
  | a | levenshtein(qr, kr) → |長さの差| | 97 | 124 | 35 | 2 | 13 | × | ○ |
  | a2 | Jaro-Winkler(qr, kr) 降順 → |長さの差| | 3 | 20 | 6 | 0 | 0 | ○ | ○ |
  | b | 末尾足しを先 → |長さの差| | 7 | 33 | 5 | 0 | 0 | × | ○ |
  | c | 編集の種類（挿入0・置換1・削除2）→ 末尾からの位置 → levenshtein(qr, kr) | 3 | 19 | 2 | 0 | 0 | ○ | ○ |
  | d | 末尾足しを先 → levenshtein(qr, kr) → |長さの差| | 3 | 19 | 2 | 0 | 0 | ○ | ○ |
  | e | a2 の並びに加え、tier1 の score を JW(qr, kr) にし `sort_candidates` の tier 比較を外して tier1・tier2 を score で混ぜる | 3 | 20 | 6 | 0 | 0 | ○ | ○ |
  | f | 末尾からの位置 → 編集の種類 → levenshtein(qr, kr) | 3 | 19 | 2 | 0 | 0 | ○ | ○ |
  | g | d に「末尾足しで足したかなが ん なら先」を足す | 2 | 10 | 2 | 2 | 0 | ○ | ○ |

  c・d・f はこの5語で同じ結果。上位5件は d で `Henka` → 変化・返歌・変改・変換・返還、`Shinbu` → 深部・神武・新聞・神仏・真物、`Setsume` → 説明・雪面・接面・冊目・列目、`Benkyo` → 勉強・謙虚・検挙・原拠・選挙。
- **Source**: 試作 `scratchpad/proto/libsekka/src/context.rs`（SEKKA_VARIANT 分岐）、`scratchpad/meas.py`・`rep.py`、結果 `scratchpad/res/{base,0,a,a2,b,c,d,e,f,g}.json`（確度の注: （同じ C ABI 経路の実測。E2E〔fcitx5 経由〕では未確認））
- **Confidence**: high
- **Why it matters here**: SC1 を満たすのは「末尾足しを先にし、そのなかをローマ字の近さで並べる」型（c・d・f）か、ローマ字の Jaro-Winkler（a2・e）。ローマ字の編集距離だけ（a）と末尾足しを先にするだけ（b）は SC1 に届かない（INTENT の Problem の「かなの順では8番目」と同じ現象を b で再現: 7）。

## Finding: SC1 は語の名指しなしで満たせるが、余裕は1枠で、辞書の中身とかなの並びに頼る

- **Claim**: d（または a2・c・e・f）で `Henka` の 変換 は 3。前にあるのは完全一致の2件（へんか: 変化・返歌）と、同点（末尾足し・ローマ字距離1: henkai と henkan）をかなキー昇順で割った へんかい の1件（変改）だけ。へんかく（henkaku、距離2）・へんかず（henkazu、距離2）はローマ字の距離で後ろへ回る。へんかい の語が2件以上あるか、へんか の完全一致が1件増えると 変換 は 4、さらに1件で 5 になり上位5件を外れる。末尾足しで足したかなが ん のキーを先にする g は 2 になり余裕が増えるが、Setsume 0→2・Sense 0→9 と、ん 以外の落ちを後ろへ回す（下の一般性の finding）。どの案も 5語やその読みの文字列を参照しておらず、使っているのは読み・ローマ字・辞書キーの一般的な性質だけ（N1 に触れない）。g の「ん を先」は特定のかな1字を名指しする規則で、N1 の「読みを特別扱い」に当たるかは judgment が要る。
- **Source**: SKK-JISYO.L の `へんか /変化/返歌/`・`へんかい /変改/`・`へんかく /変革/偏角/変格/`・`へんかず /変化図/`・`へんかん /変換/返還/`（`iconv -f EUC-JP` で grep）、`scratchpad/res/d.json`・`g.json`（確度の注: （実測）／ 余裕の見積もりは辞書内容からの推論で medium）
- **Confidence**: high
- **Why it matters here**: Risks の「SC1 を全体の改善だけで満たせない可能性」は、SKK-JISYO.L では外れる（満たせる）。ただし頻度の無い辞書で、同点を割る最後の段（かなキー昇順、E1）が結果を決めている。ユーザー辞書に へんかい の語が入る・辞書が更新されると崩れうる。

## Finding: どの案も候補の多重集合と件数を変えない（SC3）

- **Claim**: 全案で、5語（Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）を含む 26 入力と、一般性の 385 入力のすべてで、候補の表示文字列のソート済みリストが base と完全に同じ。変えたのは tier1 のキーを辞書から引く順だけで、`merge_candidate` の畳み込み（D-147）と件数無制限（D-97）には触れていない。
- **Source**: `scratchpad/rep.py` の「multiset same」（全案 `[]`）、385 件の集計（multiset-diff 0）
- **Confidence**: high
- **Why it matters here**: SC3・N2 は並べ替えだけの変更なら構造的に守られる。E3（同じ表示が複数キーから来る）も多重集合で変わらない。ただし表示の重複を畳むとき、先に引いたキーの候補の位置に残るので、どのキーの位置に出るかは引く順に従って変わる。

## Finding: E2E が固定する第1候補と完全一致の段は、全案で変わらない（SC4）

- **Claim**: 全案で `Nihogno`→日本語、`Kanzi`→漢字、`Nihonngo`→日本語、`Konnitiha`→今日は、`Henka`→変化、`Kanji`→漢字（2番目 幹事・3番目 監事も同じ）、`Nihongo`→日本語、`Henkan`→変換 の第1候補は base と同じ。完全一致のある入力では、base との最初の違いは必ず完全一致の段の後（Kanji・Kannji は 12、Henka・Henkan は 2、Nihongo は 1、Jika は 10）。`Shizengengos` の 自然言語処理 は全案 1（上位5件のまま）、`Nihong` の 日本語 は 3 → 2（d・a2・c・e・f・g）、3（b）。同じ入力を同じプロセスで2回変換すると同じ並び（d で5語を確認）。
- **Source**: `scratchpad/res/*.json`、`e2e/test_fuzzy_search.py:103-142,210,306`、`e2e/test_alt_passthrough.py:564-568`、`e2e/test_candidate_paging.py:214-222`（確度の注: （C ABI 経路。fcitx5 経由の E2E は未実行））
- **Confidence**: high
- **Why it matters here**: SC4 の「既存の E2E が固定する第1候補」「完全一致が先（D-144）」は tier1 の中の並べ替えでは壊れない。E6 の `Nihong` は順位が良くなる方向にだけ動く（E2E で位置を固定しているテストは見つからなかった）。

## Finding: libsekka の単体テストは、tier をまたいで混ぜる案（e）だけが落ちる

- **Claim**: 試作の各案を `SEKKA_VARIANT=<案> cargo test --offline` で回すと、0・a・a2・b・c・d・f は全テスト通過（lib 565 passed・1 ignored、tests 21・14・3・18・1）。e は `candidate::tests::unlearned_fuzzy_candidates_keep_tier_1_before_tier_2` が落ちる（tier1 を tier2 より前に置く D-146 の決まりを外すため）。学習（D-191）・`merge_candidate`（D-147）・`the_symspell_order_is_deterministic` の各テストは全案で通る。
- **Source**: 試作ディレクトリでの `cargo test` 出力（`test result` 行と FAILED 行）
- **Confidence**: high
- **Why it matters here**: tier1 の中だけの並べ替え（a2・c・d・f・g）は既存の単体テストの期待値を変えずに入る。e は D-146 の変更になり、SC4 の「今の並びの決まりを保つ」とぶつかる。ただし tier1 の並びを直接固定する新しい単体テスト（E1 の held-out）は別に要る。

## Finding: 遅延の増分は 0.05ms 以下で、測りの揺れ（約 0.3ms）より小さい

- **Claim**: 1回目の `sekka_context_trigger` の中央値（ms、300回×2セット、base / d / a2 / e）は、Henka 0.25 / 0.26〜0.27 / 0.27〜0.28 / 0.28〜0.32、Jika 0.60 / 0.61〜0.81 / 0.63〜0.65 / 0.65〜0.66、Kanj 1.01 / 1.02〜1.03 / 1.03〜1.06 / 1.04、Kanji 1.09〜1.12 / 1.11 / 1.12〜1.36 / 1.15〜1.16、Kannji 1.20 / 1.23 / 1.24〜1.50 / 1.25〜1.26、Shigo（813件）1.33 / 1.34〜1.74 / 1.37〜1.39 / 1.37、Nihongo 0.10 / 0.10 / 0.10 / 0.10。最大はどれも 2.6ms 以下。同じ base の variant 0 でもセット間で 0.25→0.36（Henka）・1.11→1.37（Kanji）と揺れており、案の差はその揺れの中。足した計算は tier1 のキー1つごとの `kana_to_hepburn` 1回と `strsim::levenshtein` または `jaro_winkler` 1回で、索引や表は足していない（RSS の増分は 0 の見込み、実測はしていない）。
- **Source**: `scratchpad/res/t{0,a2,d,e,f}_{1,2}.json`・`tb{1,2}.json`、`e2e/test_full_dict_latency.py:63-120`（予算 100ms）、DOCS-AUDIT の `test_full_dict_latency.py` 実測（Kanji 中央値 1.734ms）（確度の注: （ライブラリ単体の計時。E2E の Ctrl-J 往復は測っていない））
- **Confidence**: medium
- **Why it matters here**: 憲章 IV の 100ms と RSS の余裕 4.8MB に対して、どの案も実質の影響が無い。`test_full_dict_latency.py` の結果は今と同じ桁（Kanji 1〜3ms）にとどまる見込み。

## Finding: 末尾1かな落ちの一般の入力でも、末尾足しを先にする案が最も効く

- **Claim**: 一般性の 385 入力（辞書キーの末尾1かなを落としたローマ字）で、狙う語の順位は次のとおり。

  | 案 | 第1候補 | 上位5件 | 上位10件 | 中央値 | 平均 | 最大 |
  |---|---|---|---|---|---|---|
  | base | 2% | 12% | 17% | 74 | 211.6 | 2171 |
  | a | 8% | 21% | 26% | 44 | 160.8 | 1991 |
  | a2 | 34% | 58% | 70% | 2 | 16.1 | 385 |
  | b | 44% | 74% | 84% | 1 | 8.0 | 251 |
  | c・d・f | 44% | 73% | 84% | 1 | 7.8 | 230 |
  | e | 29% | 56% | 68% | 3 | 16.8 | 395 |
  | g | 42% | 72% | 85% | 1 | 7.8 | — |

  手で選んだ末尾1かな落ち（base → d）: Gakko 学校 77→0、Sense 先生 231→0、Ryoko 旅行 101→0、Kenkyu 研究 15→0、Keisa 計算 245→1、Unte 運転 47→1、Shigo 仕事 729→12、Tomoda 友達 89→1。a2・e は Shigo 34・55、Tomoda 23 と、ローマ字の JW だけでは末尾足しを取りこぼす。d でも残る悪い例は短い読み（Sou→総身 230、Kan→感度 224、Ken→件目 201）で、末尾足しのキーそのものが数十〜数百ある（頻度が無いと割れない）。
- **Source**: `scratchpad/sample.tsv`（生成は SKK-JISYO.L から seed 14）、`scratchpad/res/s*.json`、`scratchpad/res/{base,d,a2,e,g}.json`（確度の注: （実測）／ 狙う語を「キーの辞書の先頭の語」にした標本の取り方は近似で medium）
- **Confidence**: high
- **Why it matters here**: Scope の「末尾の1かな落ち全般を直し、5語で測る」（veto「Henka の1語だけに合わせた直し」）に対し、c・d・f は5語以外でも効くことを示す。g（ん を先）は5語の Henka・Jika を良くするが、一般の標本では d とほぼ同じか少し悪い。

## Finding: 完全一致の無い入力の約半分で第1候補が変わる（E2 の大きさ）

- **Claim**: 385 入力のうち、a2・b・c・d・e・f・g は約 200 件（a は 133 件）で第1候補が base と違う。いずれも完全一致の無い入力（第1候補があいまい一致の段から来る）。例: `Shinbu` は完全一致 しんぶ があるので変わらない一方、`Tomoda`（ともだ に完全一致なし）は第1候補が 友達 になる。
- **Source**: 385 件の集計（first-changed 列）
- **Confidence**: high
- **Why it matters here**: E2 が許す「固定されていない入力の第1候補の変化」は、どの案でも広く起きる。目に見える挙動の変化として README や wave review で扱う必要があるかを decide が決める材料。

## Finding: 末尾の子音で止めた入力（`Kaish`・`Denw`）は別の類で、tier1 の並べ方では直らないことがある

- **Claim**: `Kaish`→会社 は全案で 15（e だけ 10）、`Denw`→電話 は base 28 → d 1・a2 0・b 28。読みの末尾がかなにならない子音で止まる入力は、末尾1かな落ちとは別の経路（ローマ字の JW の tier2 など）で拾われており、tier1 の並べ方の効き方が一定でない。
- **Source**: `scratchpad/res/*.json`（確度の注: （2例だけ））
- **Confidence**: medium
- **Why it matters here**: SC2 の4語はどれも末尾1かな落ちで、この類には当たらない。範囲を広げる誤解を避けるための注記。

## Assigned questions — answers

- あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。 → 実験した範囲で SC1・SC2・SC3・SC4（単体テストと E2E 固定の第1候補）を全部満たしたのは、tier1 の中を「距離 → 送りあり後 → (末尾足しを先) → ローマ字どうしの近さ → …→ かなキー昇順」で並べる案（c・d・f、5語の順位 3・19・2・0・0）と、ローマ字どうしの Jaro-Winkler 降順の案（a2、3・20・6・0・0）、および d に ん 優先を足した g（2・10・2・2・0）。ローマ字の編集距離だけ（a: Henka 97）・末尾足しを先にするだけ（b: Henka 7）は SC1 に届かない。tier1 と tier2 を score で混ぜる e は SC1・SC2 を満たすが D-146 の単体テストを落とす。一般の末尾1かな落ち 385 件では c・d・f が最も良く（上位5件 73%、中央値 1）、a2 は 58%。SC1 は語の名指しなしで満たせる（N1 に触れない）が、余裕は1枠で、同点を割るかなキー昇順（へんかい < へんかん）と辞書の中身（へんかい が1語）に頼る。ほかの IME（ddskk・Mozc）の並べ方はこの dimension では調べていない（domain の担当）。本家 sekka の「同距離内は長さの差の昇順」が埋没の原因であることは本家のコードで確かめた。
- 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。 → 基準は選んでいない（decide の担当）が、各案の値: 5語の順位は上の表。E2E が固定する第1候補（Nihogno・Nihonngo→日本語、Kanzi→漢字、Konnitiha→今日は、Henka→変化、Kanji→漢字・幹事・監事、Nihongo→日本語）は全案で不変、Shizengengos は全案 1、Nihong は 3→2。候補の多重集合は全案で不変。ライブラリ単体の変換時間の増分は中央値で 0.05ms 以下（測りの揺れ約 0.3ms の中）、最大 2.6ms 以下で、`test_full_dict_latency.py` の 100ms 予算に対して影響は無い見込み（E2E は未実行）。

## Dead ends

- ローマ字どうしの編集距離だけで並べる（a） — `henka` と距離1のローマ字（enka・tenka・henko…）が数十件あり、Henka 97・Shigo 547・Tomoda 89 で埋没が残る。
- 末尾足しを先にするだけで、その中をかなキー昇順のまま（b） — へんかい・へんかく（3語）・へんかず が 変換 より前に来て Henka 7。INTENT の Problem の見立て（かなの順で8番目）と同じ結論。
- tier1 の score を実の類似度にして tier1・tier2 を混ぜる（e） — 5語には効くが、D-146（tier1 を tier2 の前）の単体テストが落ち、一般の標本では a2 より少し悪い（上位5件 56%）。並べ替えの効果は tier1 の中だけで得られる。
- `Kaish`・`Denw` のような末尾の子音止めを一般性の標本に入れること — 経路が違い（上の finding）、末尾1かな落ちの評価から外した。
- 外部のウェブ検索 — この dimension は試作と実測の担当で、ほかの IME の並べ方の一次資料は domain に割られているため行っていない。
