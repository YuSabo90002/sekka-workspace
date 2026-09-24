---
id: symspell-second-layer-for-kunreisiki-fuzzy-match
created: 2026-09-23
source: 03-05
severity: major
status: resolved
suggested_phase: 3.1
origin: "03-05-PLAN.md Task 2（checkpoint:decision, D-82の①②③④）/ Task 3（03-05-SUMMARY.md）"
related_threat: "03-05-PLAN.md T-03-05-05（Elevation of Privilege: 修正がスコープ外へ広がる）"
resolved: 2026-09-25
resolved_in: 03.1-symspell-2
---

# SymSpell第2層をD-58のDeferredから引き上げ、訓令式ローマ字のあいまい検索不到達を解消する

## 背景（Phase 3.1が調べ直さずに済む密度で書く）

Phase 3（03-05 Task 1）で、`Konnitiha`（訓令式ローマ字）→「今日は」が届かない
D-82の原因を本家調査つきで確定した。実測値と経路は次のとおり。

1. **JW層の構造は本家と完全一致**（閾値0.94・長さ差足切りmin/max≥0.70・プレフィックス索引）。
   `jaro_winkler_similarity("konnitiha", "konnichiha")` = 0.9333333333333333 < 0.94。
   `length_ok`は通るので、落ちているのは閾値側であり長さ差足切りではない。本家のJW層に
   通しても同じく届かない。
2. **しかし本家はJW層だけに頼っていない。** `emacs/sekka-henkan.el`の
   `sekka-henkan--okuri-nashi`はJWと**SymSpell**（かな変換結果に対する編集距離≤1、
   `emacs/sekka-symspell.el`）を並行して呼び、どちらかが拾えば候補に入る。`Konnitiha`の
   かな変換結果「こんいちは」は辞書キー「こんにちは」から編集距離1なので、本家では
   SymSpell層が拾っている。`libsekka/src/context.rs`の`lookup_dictionary`コメント
   （811-813行付近）が明記するとおり、我々はD-58でSymSpellをDeferredにしており、それが
   このギャップの正体である。
3. **03-CONTEXT.md D-82の記述に事実誤りがあった（03-05 Task 1で訂正済み）。** D-82は
   「`Kanzi`→漢字 が通るのはzi/jiが長さの変わらない1文字差だから」と書いていたが、実測では
   `jaro_winkler_similarity("kanzi", "kanji")` = 0.9066666666666667で閾値未満であり、
   JWでは通っていない。`Kanzi`が実際に届く理由は、`romaji.rs`の`rule!("zi","じ")`と
   `rule!("ji","じ")`がどちらも同じかな「かんじ」を出すため、**かな変換後の完全一致経路**
   （`lookup_dictionary`の`exact_candidates`、JW=1.0扱い）に乗るからであり、JW層を経由
   していない。訂正の全文は`03-CONTEXT.md`のD-82直後「訂正（03-05 Task 1実測）」を参照。

## 4案の比較と④が選ばれた理由

Task 2のcheckpoint:decisionで人間に提示した4案:

| 案 | 内容 | 長所 | 短所 |
|---|---|---|---|
| ① | ローマ字索引に訓令式の別名キーを足す | 入力側（romaji.rs）に触らず済む | 辞書サイズ・生成時間が増える。索引適格性規則（roman_index.rs / dict_format.rs）を両方直す必要 |
| ② | クエリ側を正準ヘボンへ正規化してからJWにかける | サイズ増なし | D-57（romaji.rsとkana_romaji.rsを同一視しない）の分離を崩す |
| ③ | 本家準拠として受け入れ、期待値を改める | コード変更ゼロ | Task 1で「本家はSymSpellで拾っている」と判明したため、③は「本家準拠」にならない。不採用 |
| ④ | SymSpell第2層をDeferredから引き上げる | 本家と同じ4段構造（完全一致→JW=1.0→SymSpell→JW<1.0）に戻る | D-58を覆す設計変更。検証フェーズのスコープを大きく超える |

**人間は④を選んだ。** 理由: 本家はこの語をSymSpellで拾っており、③（本家準拠）はTask 1の
調査結果と矛盾するため採れない。①②はいずれも「JWだけで頑張る」対症療法であり、本家が
最初から2層構造（JW + SymSpell）を採っている設計そのものを尊重する方が筋が良い。

**そして人間は、実装を03-05プラン内で続けず、独立したPhase 3.1へ切り出すことを選んだ。**
理由（人間の言葉）: D-58を覆す設計変更にはdiscuss-phaseからのサイクルが相応しく、索引構造・
生成コスト・候補の並びを別フェーズで検証できる。Phase 3は検証フェーズのまま閉じ、
`Konnitiha`は`xfail`のまま残し、SC6は「原因特定と方針決定までを完了」として閉じる。

## Phase 3.1が触ることになるファイル

- `libsekka/src/context.rs`の`lookup_dictionary`（790〜885行付近）— 完全一致→JW→SymSpellの
  組み立て順をここに挟む。本家`sekka-henkan.el`の`sekka-henkan--okuri-nashi`（83〜140行、
  `/tmp/claude-1000/sekka-upstream/emacs/sekka-henkan.el`に読み取り専用の参照が残っていれば
  それを使う。無ければ公開URLから再取得）の組み立て順序を移植の基準にすること
- 新設するSymSpell索引 — 本家`emacs/sekka-symspell.el`（`/tmp/claude-1000/sekka-upstream/emacs/`
  に残っていなければ`https://raw.githubusercontent.com/kiyoka/sekka/master/emacs/sekka-symspell.el`
  から再取得）の索引構造（かなキーの編集距離1候補をどう事前計算するか）を移植の基準にする。
  自己流のアルゴリズムを組まない
- `libsekka/src/dictionary/dict_format.rs` / `libsekka/src/roman_index.rs` — SymSpell索引を
  ビルド時に生成する場合、ここに新しいテーブルが増える可能性がある。①の検討時に洗い出した
  「索引適格性規則はビルド時write_dictと実行時roman_bucketが共有する」という制約
  （roman_index.rsのMIN_INDEX_ROMAN_LEN）が、SymSpell索引にも同種の制約を課すかを確認すること

## 回帰リスク（discuss-phaseがゼロから調べ直さずに済むように明記）

- **候補の並びが変わる。** SymSpellが新しく候補を拾うようになると、`libsekka/src/context.rs`の
  ゴールデンテスト（「実辞書に近い構成での分岐2と分岐5の候補列固定」、1780〜1870行付近）の
  期待値が動きうる。D-89止まる条件③（打鍵数を増やす方向の修正を採らない）を継承すること――
  第1候補が変わるベクタが1つでもあれば実行を止めて相談する規律を、Phase 3.1でも維持する
- **ミニ辞書E2E 66件の期待値が動きうる。** SymSpellは辞書サイズに関わらず動く経路なので、
  ミニ辞書でも新しく候補が拾われる可能性がある。D-77 / D-89止まる条件①（ミニ辞書E2Eの期待値は
  書き換えない。割れたら止まって相談する）を継承すること
- **辞書サイズ・生成時間が増える可能性。** SymSpell索引をビルド時に事前計算する設計を採る場合、
  現状の辞書生成（0.19秒 / 21,741,302バイト、03-CONTEXT.md §Ⅰ）との差分を実測して記録すること

## 直し方の方針（Claude's Discretion ではなく、discuss-phaseで決めること）

- SymSpell索引を事前計算（ビルド時）にするか実行時計算にするかは、本家`sekka-symspell.el`の
  実装を読んでから決める。本家は編集距離1固定なので、事前計算（Symmetric Delete等）が
  現実的な可能性が高いが、確認が必要
- 完全一致→JW→SymSpell→JW<1.0という本家の順序を`lookup_dictionary`にどう組み込むか
  （既存のJW呼び出しの前か後か、候補の重複排除をどう行うか）は本家`sekka-henkan--okuri-nashi`
  を読んでから決める

## 決着（Phase 03.1、2026-09-25）

SymSpell第2層は本家`sekka-symspell.el`からの移植として、ビルド時mmap索引（辞書
FORMAT_VERSION=2、CSRハッシュ表＋ポスティング配列、D-91/D-92）の形で入った。
本家と意図的に違えたのは**索引の置き場所（ビルド時mmap vs 本家の実行時構築）と
その表現（ハッシュのみ vs 文字列保持）だけ**であり、索引構造・4経路の検索
（完全一致／削除バリアントが辞書キー／クエリが索引にヒット／削除バリアントが
索引にヒット）・組み立て順序（完全一致→JW=1.0→SymSpell→JW<1.0、D-96）は
すべて本家`sekka-symspell.el`/`sekka-henkan.el`の移植である（03.1-01〜03.1-02）。

`e2e/test_fuzzy_search.py`の`test_訓令式_Konnitihaの第1候補が今日はになる`から
`xfail(strict=True)`が外れ、実機で「こんいちは」→「今日は」（経路4）に到達
することを確認した（03.1-05 Task 1）。フル辞書での実測（03.1-04）で、増えた
候補はすべて本家4経路のいずれかで説明可能、第1候補は本ベクタ以外で完全不変、
消えた候補は0件であることを確認し、`checkpoint:decision`で人間が`proceed`を
選択して進行を承認した。

副作用として`Henka`の`変換`が候補数膨張（14→270件）でtier1ブロックの奥
（rank262、0始まり）へ沈んだが、これはD-96のtier順序が本家
`sekka-henkan--okuri-nashi`の組み立て順そのままであることの帰結であり、本家
でも同じ埋没が起きる（移植ミスではない）。`変換`は消えていないため、
`e2e/test_fuzzy_search.py`のテストは上位5件包含から到達可能性判定へ改めた
（03.1-05 Task 1）。

SC5（フル辞書でのCtrl-J遅延）は中央値・最大値ともに100ms予算に対し十分な
余裕を保ったまま緑（`Nihongo`中央値0.779ms/`Kanji`中央値1.921ms、いずれも
Phase 3ベースラインの2〜3倍程度の増加に留まる）。詳細は`03.1-05-SUMMARY.md`
を参照。
