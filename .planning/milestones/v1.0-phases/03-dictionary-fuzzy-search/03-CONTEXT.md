# Phase 3: 辞書・あいまい検索検証 - Context

**Gathered:** 2026-09-23
**Updated:** 2026-09-23（Phase 2.1 完了後の再討議。D-78 以降を追加、実測値を差し替え）
**Status:** Ready for planning

<domain>
## Phase Boundary

マスター辞書のロード、あいまい検索、辞書障害時の振る舞い、変換のローカル完結性を
**隔離 fcitx5 環境の実機で検証し**、見つかった不具合を修正して再検証する。

**Phase 2.1 は完了済み**（6/6 plans、UAT 23/23、VERIFICATION 8/8、SECURITY threats_open 0、
code-review の Critical 1件・Warning 5件も修正済み）。初版 CONTEXT が「Phase 2.1 を挿入して
先に直す」と書いていた4件（D-57〜D-64）はすべて着地した。したがって **Phase 3 は
「Phase 2.1 が作ったものを実機で測る」に純化されている**。D-66（SC3 改訂）と D-72（FR-016 の
v2 移管）も ROADMAP / REQUIREMENTS へ反映済みで、文書作業の残りは無い。

### Phase 3 が持つもの（検証のみ）

- FR-005 / FR-015 — 本物のマスター辞書がビルドで生成され、ロードされ、変換に使われる
- FR-011 / SC-007 — タイプミスを含む入力であいまい検索が意図した候補を返す
- FR-009 / SC-003 — 辞書障害時も入力がブロックされず、エラー種別が識別できる（D-66）
- FR-010 — 変換処理中に外部ネットワーク通信が発生しない
- SC-001 — **フル辞書での** Ctrl-J の E2E 遅延が 100ms 以下（D-69）

### スコープ外

- 辞書エラーのユーザーへの提示（notifications アドオン連携）— Phase 5（D-65）
- 設定フレームワーク経由の辞書パス／あいまい検索閾値の変更 — Phase 5
  （`sekka_context_set_fuzzy_threshold()` が no-op スタブである件を含む）
- ユーザー辞書の永続化と学習の実機検証 — Phase 4
- FR-016（Wikipedia 日本語コーパス・IPADIC からの語彙抽出）— v2（D-72、反映済み）
- SymSpell による曖昧検索の第2層 — Deferred（D-58）
- RSS 20MB 制約の合否判定 — 記録のみ（D-87）

</domain>

<decisions>
## Implementation Decisions

**決定番号は Phase 02 の D-54 から継続する。Phase 2.1 が D-73〜D-77 を使ったので、
本フェーズの新規決定は D-78 以降。**

---

## Ⅰ. Phase 2.1 完了後の実測（2026-09-23、判断の土台）

**すべて推測ではなく実測である。以下の数値は本 discuss で実際に動かして得た。**

### 辞書生成（`sekka-dict-tool convert`、release ビルド）

| 項目 | 値 |
|---|---|
| 所要時間 | **0.19 秒** |
| 出力 | **21,741,302 バイト（21MB）の単一ファイル、モード 0444** |
| 見出し語数 | 175,789（総行数 175,844 / スキップ 53 / エラー 0） |
| 候補総数 | 240,299 |
| ローマ字索引件数 | 133,292 |

旧 sled 版は 62MB。**「辞書生成は重いからキャッシュが要る」という前提は消えた**（0.19 秒）。

SKK-JISYO.L のソースは `FetchSkkJisyo.cmake` の `EXPECTED_HASH`
（`c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40`）と
**バイト一致するコピーが nix store に実在する**
（`/nix/store/0bx82znf8lkz7r7ryg1ixh7plhli69l2-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`。
sha256sum で確認済み）。E2E はネットワークを使わずにフル辞書を用意できる。

### あいまい検索（Rust 層、release、フル辞書、`ImmutableFileDict` + `SekkaContext`）

1回目 Ctrl-J = 確定表示の生成、再 Ctrl-J = 選び直しの候補列生成。

| 入力 | 1回目Ctrl-J | 確定表示 | 候補数 | 先頭 |
|---|---|---|---|---|
| `Nihongo` | 192µs | 日本語 | 19 | 日本語 日本語音 日本語化 日本語可 日本 二本 |
| `Nihogno`（転置） | 95µs | **日本語** ✓ | 7 | 日本語 日本 二本 にほgの |
| `Nihonngo`（n重複） | 98µs | 日本語 ✓ | 6 | 日本語 日本語音 にほんご |
| `Kanji` | **1.32ms** | 漢字 | **54** | 漢字 幹事 監事 感じ 寛治 莞爾 |
| `Kanzi`（訓令式） | 1.02ms | 漢字 ✓ | 34 | 同上 |
| `Kannji`（撥音重複） | 1.03ms | 漢字 ✓ | 30 | 同上 |
| `Henkan` | 197µs | 変換 | 17 | 変換 返還 変化 返歌 |
| `Henka`（脱落） | 144µs | 変化 | 14 | 変化 返歌 変改 **変換**(4番目) |
| `Shizengengoshori` | 102µs | 自然言語処理 | 5 | |
| `Shizengengos`（途中） | **75µs** | 自然言語 | 6 | 自然言語 **自然言語処理**(2番目) |
| `Konnichiha` | 138µs | 今日は ✓ | 6 | 今日は 今日 こんいちは |
| `Konnitiha`（訓令式） | 105µs | **こんいちは** ✗ | 4 | こんいちは コンイチハ … ← **今日は に届かない** |
| `Matcha` | 303µs | 抹茶 | 6 | 抹茶 マテ茶 |
| `Nikki` | 320µs | 日記 | 19 | 日記 日揮 肉桂 |
| `Henkann` | 106µs | 変換 | 10 | |
| `Hennkan` | 97µs | 変換 | 6 | |

### 初版 CONTEXT の実測との対比（Phase 2.1 の効果）

| 入力 | 2.1 前 | 2.1 後 |
|---|---|---|
| `Nihongo` | 4.6ms / 295候補 | **192µs / 19候補** |
| `Kanji` | 24.5ms / 556候補 | **1.32ms / 54候補** |
| `Nihogno` | 4.0ms / **二歩** / 6候補 | **95µs / 日本語 / 7候補** |

**効いてほしい場面で効き、要らない場面で膨らまない**という当初の狙いは達成されている。
遅延も候補数も1〜2桁改善した。

---

## Ⅱ. 初版 discuss で確定した Phase 3 の決定（D-67〜D-72。継続有効）

Phase 2.1 へ送った実装側の決定（D-55〜D-66）は完了済みなので、詳細は
`02.1-CONTEXT.md` と `02.1-VERIFICATION.md`、および本ファイルの git 履歴を見ること。
以下は **Phase 3 が今も守る決定**である。

- **D-67（ミニ辞書とフル辞書を使い分ける）:** Phase 2 が固定したミニ辞書 E2E はそのまま
  回帰テストとして残し、Phase 3 が追加するテストだけフル辞書を使う。pytest のマーカーで
  分ける。フル辞書はビルド時生成物なので、無ければ自動生成するか skip する
  （→ D-78 / D-79 / D-81 で具体化した）。
  — **Reversibility:** reversible — D-52 の「期待値がミニ辞書に紐づく」costly 評価を
  そのまま尊重する設計。ミニ辞書テストの期待値は書き換えない

- **D-68（SC-007 の物差しは本家のテストベクタを移植する）:** 本家 `emacs/sekka-tests.el` の
  JW 類似度テストとかな→正準ヘボンのテストを `cargo test` に移植して完全一致で固定する。
  **Phase 2.1 で実施済み**（JW 3件・かな→ヘボン 5件）。E2E は代表的なタイプミス数件に絞る
  （→ D-83 で6類型に具体化した）。
  — **Reversibility:** reversible

- **D-69（フル辞書での遅延を Phase 3 の成功基準に追加する）:** SC-001 は本来フル辞書での
  話であり、Phase 2 のミニ辞書での測定だけでは満たしたことにならない。ROADMAP Phase 3 の
  成功基準に「フル辞書でも 100ms 以下」を明示的に追加する（**反映済み** — SC5）。
  Phase 2 の `measure_ctrl_j_latency` ヘルパーと計測区間（02-CONTEXT.md Claude's Discretion
  第1項: Ctrl-J の `ProcessKeyEvent` 送信から `UpdateFormattedPreedit` 受信まで）を
  そのまま使う（→ D-85 / D-86 で具体化した）。
  — **Reversibility:** reversible

- **D-70（候補列の期待値は D-49 の粒度を維持する）:** フル辞書でも「第1候補が期待の語」
  「グループ順が崩れていない」までを見る。数百件の全列をゴールデン固定しない
  （→ D-84 がベクタごとの2段に細分化した）。
  — **Reversibility:** reversible

- **D-71（FR-010 の検証方法）:** 依存クレートの静的監査＋E2E 実行中の動的確認（`strace`）の
  二段。**→ D-88 が具体化し、本決定を置き換える。**

- **D-72 [informational]（FR-016 の扱い）:** Phase 3 では実装しない。`REQUIREMENTS.md` のトレーサビリティ表の
  FR-016 を v2 へ移し、Phase 3 の Requirements 行からも外す。**実施済み**（REQUIREMENTS.md
  24行・72行、DICT-V2-01 / DICT-V2-02 が引き継ぐ）。Phase 3 に残作業は無い。
  `[informational]` は plan-phase の決定カバレッジゲート向けの注記であり、この決定は discuss 時点で
  既に完了しているため、どのプランからも参照されないのが正である（追跡対象外）。

---

## Ⅲ. Phase 3 の新規決定（D-78 以降）

### フル辞書 E2E の回し方

- **D-78（フル辞書の出どころは物差しごとに使い分ける）:** SC1（ビルドで生成された辞書が
  ロードされ変換に使われる）の検証だけ `-DSEKKA_BUILD_DICT=ON` の **CMake 生成物**を使い、
  1件のテストで固める。あいまい検索（SC-007）と遅延（SC-001）のテストは **fixture が
  `sekka-dict-tool` を直接叩いて**生成した辞書を使う（0.19 秒なので CMake ビルド済みを
  前提にする必要がない）。失敗したときに「CMake 統合の問題」と「変換の問題」を切り分け
  られる形にするため。
  — **Reversibility:** reversible

- **D-79（SKK-JISYO.L はネットワークを使わずローカルを探す）:** fixture は
  `SEKKA_SKKJISYO_SOURCE` 相当の探索を持ち、見つけたファイルの **SHA256 を
  `FetchSkkJisyo.cmake` の `EXPECTED_HASH` と照合してから**使う。照合に失敗したファイルは
  使わない。テスト自身がダウンロードすることはしない。**E2E は FR-010（変換中にネット
  通信しない）を `strace` で測る場でもあり、テストランナー自身が通信すると観測区間が
  汚れる**ため。
  — **Reversibility:** reversible

  探索先の既定候補（実在を確認済み、実装時に増やしてよい）:
  `/nix/store/*-skk-jisyo-l-*/share/skk/SKK-JISYO.L`、`$SEKKA_SKKJISYO_SOURCE` 環境変数、
  `fcitx5-sekka/build/SKK-JISYO.L`（CMake が取得済みの場合）。

- **D-80（pytest E2E 全体を自動ゲートに載せる）:** `.planning/config.json` の
  `workflow.build_command` / `workflow.test_command` を
  `cargo test && ctest && pytest e2e` へ拡張する。現在 `test_command` は
  `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build` だけで、
  **pytest E2E 66件はどの自動ゲートにも入っていない**（手で回さないと誰も回さない）。
  実機検証フェーズで E2E がゲート外という状態をここで終わらせる。
  — **Reversibility:** reversible — `config.json` の1行。代償はゲートの所要時間が
  伸びること（fcitx5 起動待ちが支配的）

- **D-81（SKK-JISYO.L 不在時は skip して緑。ただし黙らせない）:** ソースが見つからない
  環境ではフル辞書テストを skip し、ゲートは緑のままにする。ただし skip を沈黙させず、
  pytest の `-ra`（`addopts` に既にある）で出る skip 理由に「フル辞書テストが N 件
  skip された」と明示的に残す。鍵を握るのはフェーズ完了時の検証であり、日常のゲートを
  環境差で赤くしない。
  — **Reversibility:** reversible

### タイプミスの検証ベクタ

- **D-82（訓令式ローマ字の不到達を「赤いベクタ」として入れ、Phase 3 で直す）:**
  `Konnichiha`→今日は は通るのに、訓令式の `Konnitiha` は こんいちは で止まり 今日は に
  届かない（上表）。原因は D-57 の構造そのもの —— **索引側は正準ヘボン1本なのに、入力側
  （`libsekka/src/romaji.rs`）は訓令式を含む複数の綴りを受け付ける**ため、`ti`/`chi` の
  ように長さが変わる差は JW 0.94 に届かない。`Kanzi`→漢字 が通るのは長さが同じ1文字差
  だからにすぎず、偶然である。これを検証ベクタに入れて **Phase 3 を赤から始める**。
  SC6（発見した不具合はすべて修正し再検証）の対象として扱う。
  — **Reversibility:** reversible（ベクタの追加自体は。ただし修正方針は下記のとおり未定）

  **直し方は Phase 3 の調査に委ねる。** 少なくとも3つの方向がある:
  ①ローマ字索引に訓令式の別名キーを足す（辞書サイズと生成時間が増える）
  ②クエリ側を正準ヘボンへ正規化してから JW にかける（`romaji.rs` の入力表と
  `kana_romaji.rs` の正準表を初めて接続することになる。D-57 が「同一視しないこと」と
  明示的に釘を刺した箇所なので、やるなら理由を残すこと）
  ③本家 `sekka-jarowinkler.el` を再調査し、本家も同じ振る舞いなら準拠として受け入れる。
  **③を先に確かめること** —— 本家が基準という規律（`original-sekka-is-reference`）に従う。

  **訂正（03-05 Task 1 実測）:** 上記の「`Kanzi`→漢字 が通るのは `zi`/`ji` が長さの変わらない
  1文字差だからにすぎない」という記述は誤りだった。実測では
  `jaro_winkler_similarity("kanzi", "kanji")` = 0.9066666666666667 であり、これも閾値 0.94
  未満で JW 層では通っていない。`Kanzi` が実際に「漢字」へ届く経路は JW ではなく、
  `romaji.rs` の `rule!("zi","じ")` と `rule!("ji","じ")` がどちらも同じかな「かんじ」を
  出すため、かな変換後の**完全一致**経路（`lookup_dictionary` の `exact_candidates`、
  JW=1.0 相当）に乗るからである。また、Task 1 の本家調査（`sekka-henkan.el`
  `sekka-henkan--okuri-nashi`）で、本家は JW 層だけでなく SymSpell 層（`sekka-symspell.el`、
  かなキー同士の編集距離 ≤ 1）を並行して呼んでおり、`Konnitiha` のかな変換結果
  「こんいちは」は辞書キー「こんにちは」から編集距離1のため本家では SymSpell 層が拾って
  いることが判明した。我々は D-58 で SymSpell を Deferred としたため、この安全網を持たない。
  したがって③（本家準拠として受け入れる）は「本家も届かない」という前提が成立せず採れない。
  Task 2 で人間は④（SymSpell 第2層を Deferred から引き上げる）を選び、実装は独立した
  Phase 3.1 へ切り出された（03-05-SUMMARY.md 参照）。

- **D-83（E2E のタイプミスベクタは6類型）:** 型ごとに1件ずつ、重複なく拾う。
  | 類型 | ベクタ | 期待 |
  |---|---|---|
  | 転置 | `Nihogno` | 日本語 |
  | 訓令式 | `Kanzi` | 漢字 |
  | 撥音重複 | `Nihonngo` | 日本語 |
  | 脱落 | `Henka` | 変換（ただし D-84 の緩い粒度） |
  | 途中停止 | `Shizengengos` | 自然言語処理（同上） |
  | 現状失敗 | `Konnitiha` | 今日は（D-82、修正後に緑になる） |
  — **Reversibility:** reversible

- **D-84（合否の粒度はベクタごとに使い分ける）:** D-70 の「第1候補とグループ順の性質のみ」を
  基本としつつ、**ベクタの性質で2段に分ける**。各ベクタにどちらを使うかを明記すること。
  - **第1候補で固める**（誤りが明らかな綴り）: `Nihogno` / `Kanzi` / `Nihonngo` / `Konnitiha`
  - **上位5件に含まれることで固める**（正しい語になりうる綴り）: `Henka`（→変化 が第1候補で
    変換 は4番目）/ `Shizengengos`（→自然言語 が第1候補で 自然言語処理 は2番目）

  理由: `Henka`→変化 は「本当は正しい振る舞い」であり、これを一律に不具合扱いすると、
  **打鍵数が増える方向（選び直しが増える）へ修正を呼び込む**。ユーザーは打鍵数の増加に
  敏感であり、Phase 01.2 からの申し送りに反する。逆に一律に上位5件へ緩めると、
  `Nihogno` が 二歩 の次に 日本語 を出すような退行を見逃す。
  — **Reversibility:** reversible

### SC-001（フル辞書での遅延）

- **D-85（ウォーム定常に加えてコールド初回を別テストで固める）:** 既存
  `e2e/test_latency.py` の形式（23回試行・最初の3回をウォームアップとして破棄・
  中央値と最大値の両方が 100ms 未満）をそのままフル辞書に向ける。**加えて、
  fcitx5 起動後の最初の1回**だけを測る独立したテストを追加する。
  既存のウォームアップ3回破棄の根拠は「sled ページキャッシュ」だったが **sled はもう
  いない**。現在は 21MB の mmap で、ページフォルトはログイン直後の1回に集中する。
  ユーザーがログイン後に最初に打つ1回がそれであり、今は誰も測っていない。
  — **Reversibility:** reversible

  コールド初回の閾値は実測してから決めてよい（Claude's Discretion）。100ms を超えるなら
  それ自体が SC6 の対象の不具合である。

- **D-86（測る語に最悪語 Kanji を足す）:** 既存は `Nihongo` 固定だが、Rust 層の実測では
  語によって **75µs〜1.32ms と 18 倍の開き**がある（候補数 5 件 vs 54 件）。
  `Nihongo`（既存との連続性）に加えて `Kanji`（フル辞書で最も重く、あいまい検索の候補が
  最多）でも測る。SC-001 は最悪ケースで満たさないと意味がない。
  — **Reversibility:** reversible

- **D-87（RSS は測って記録に止める。合否にはしない）:** `PROJECT.md` の制約は
  RSS 20MB 以下だが、マスター辞書は 21MB を mmap する。mmap はファイルバックドなので
  触ったページ分しか RSS に乗らず、メモリ圧迫時には回収される。フル辞書 E2E のついでに
  fcitx5 プロセスの RSS と内訳（file-backed / anonymous）を測って SUMMARY に残すが、
  **Phase 3 の成功基準には加えない** —— RSS 20MB は SC-006 系の制約で、ROADMAP の
  Phase 3 Success Criteria に入っていないため。
  — **Reversibility:** reversible — 測定コードは残るので、後から合否に昇格できる

### 検証の進め方

- **D-88（FR-010 の測り方。既定案として採用）:** D-71 を具体化する。
  1. **動的確認:** 隔離 fcitx5 を `strace -f -e trace=socket,connect -o <file>` の
     **配下で起動する**（`-p` でのアタッチは起動直後の通信を取りこぼす）。
  2. **合否:** `AF_INET` / `AF_INET6` の `socket(2)` が一切現れないこと。
     **`AF_UNIX` は DBus と Wayland が使うので第1引数で除外する** —— ここを誤ると
     全件陽性になり、テストが何も言わなくなる。
  3. **静的監査:** `cargo tree` で libsekka の依存に通信クレート
     （reqwest / hyper / curl / tokio の net feature 等）が無いことを確認する。
  4. **対象外:** ビルド時の SKK-JISYO.L 取得。切り分けの理由は既に
     `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の冒頭コメントに書かれている。
  — **Reversibility:** reversible

- **D-89（不具合の境界と止まる条件）:**
  **Phase 3 で直すもの:** Phase 2.1 が作った辞書・あいまい検索・辞書エラー検知の経路の
  不具合（`Konnitiha`（D-82）はここに当たる）。
  **送るもの:** 学習・永続化に属する不具合は Phase 4 へ、fcitx5 統合・設定・通知に属する
  ものは Phase 5 へ、いずれも todo に落として送る。
  **止まる条件（3つ。どれかに当たったら手を止めて相談する）:**
  1. ミニ辞書 E2E 66 件の期待値を書き換えたくなったら（D-77 / D-52 の継承）
  2. 本家 `emacs/sekka-tests.el` 由来のテストベクタ（JW 3件・かな→正準ヘボン 5件）の
     期待値を書き換えたくなったら（D-68 の継承）
  3. 修正が**打鍵数を増やす方向**になるなら（候補の並びが変われば選び直しの打鍵数が
     変わる。Phase 01.2 からの申し送り）
  — **Reversibility:** reversible

- **D-90（辞書障害の E2E は2件に絞る。Claude 裁量として確定）:** 3種別の識別は既に
  `fcitx5-sekka/test/dict_error_test.cpp` の3ケース（NotFoundPath / UnreadableFile /
  CorruptHeader）が ctest で担保している。E2E では重複させず、**「辞書が無い」
  「壊れている」の2件**だけ隔離 fcitx5 を起動して **SC3 前半（ローマ字入力と確定が
  平常どおり動く）**を見る。「権限で開けない」は root 所有ファイルが必要で隔離環境では
  作りにくいため ctest 側に任せる。
  — **Reversibility:** reversible

### Claude's Discretion

- pytest のマーカー名（例: `fulldict`）と、フル辞書 fixture の scope
  （session scope が素直。生成 0.19 秒なので function scope でも実害は無い）。
- フル辞書 fixture が生成する辞書のモードと配置。**`sekka-dict-tool` は 0444 で出力し、
  `fcitx5-sekka/src/sekka.cpp:272` の `access(dictPath, W_OK)` ガード（CR-01 対策）が
  書き込み可能なパスを拒否する。**Phase 2.1 はここで E2E を 31/66 fail させ、
  commit `c9bfcda` で解消した。フル辞書 fixture も同じ制約下にある。
- D-85 のコールド初回テストの閾値と、何を「起動後の最初の1回」とみなすか
  （fcitx5 起動直後か、辞書ロード直後か）。
- RSS の内訳の取り方（`/proc/<pid>/smaps_rollup` か `status` か）。
- D-88 の strace 出力のパース方法と、ログを SUMMARY にどう残すか。
- SC1 の「クリーンなワークツリーからビルド」をどう再現するか
  （`git worktree` で別ディレクトリを切るか、`build/` を消して構成し直すか）。
- `Konnitiha` の直し方（D-82 の①②③）。**③本家の再調査を先に行うこと。**

### Folded Todos

- **`get-candidates-count-mismatch`** — **Phase 2.1 で解消済み**（02.1-VERIFICATION 観測
  真実7。`sekka_context_get_candidates` の count が実際に書き込んだ要素数と一致し、
  `sekka_free_candidate_list` が解放し損ねない）。Phase 3 では再検証の対象に含めるだけで、
  新たな実装作業は無い。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 本家 Sekka（あいまい検索と辞書の基準。**最重要**）

- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-jarowinkler.el — JW の実装。
  ローマ字比較、閾値 0.94、かな→正準ヘボン変換表、2/3/4 プレフィックス索引、長さ差足切り。
  **D-82（訓令式の不到達）の調査でまずここを読み、本家も同じ振る舞いか確かめること**
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-henkan.el — `sekka-henkan--okuri-nashi`。
  完全一致 → JW=1.0 → SymSpell → JW<1.0 の組み立て順と `limit` の扱い（D-60）
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-tests.el — JW とかな→ローマ字の
  テストベクタ。Phase 2.1 が `cargo test` へ移植済み。**D-89 の止まる条件②の対象**
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-symspell.el — 採らなかった第2層（D-58）

### 本フェーズが検証する仕様

- `specs/001-fcitx5-sekka-impl/spec.md` — FR-005 / FR-009 / FR-010 / FR-011 / FR-015、
  SC-003 / SC-007。**Phase 2.1 で D-57 / D-61 / D-66 に合わせて改訂済み**（FR-007 の
  二相状態も追記済み）
- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` — C ABI 契約。辞書ロードの
  エラー3種別（D-64）と `sekka_context_get_candidates` の count の意味。Phase 2.1 で改訂済み
- `specs/001-fcitx5-sekka-impl/data-model.md` — 辞書エントリと候補の構造。Phase 2.1 で
  不変フォーマットを反映済み
- `.planning/REQUIREMENTS.md` — FR-009 の二相化（D-66）と FR-016 の v2 移管（D-72）は
  反映済み。**「再発記録」節を必ず読むこと**（下記の罠）

### ⚠️ `phase.complete` による REQUIREMENTS 誤書き戻し（4度再発、対策は検出のみ）

`gsd_run query phase.complete <phase>` が二相要件（FR-005 / FR-009 / FR-011 / FR-012 /
FR-015）を勝手に `Complete` へ書き戻す。**PLAN frontmatter から `requirements:` 宣言を
外す予防策は効かないことが確定している**（3度目の再発記録）。実質やることが無い再実行でも
発火する（4度目）。

**唯一有効な防御は検出と差し戻し:** フェーズ境界をまたぐたびに、`phase.complete` の
実行**前**に `.planning/REQUIREMENTS.md` を退避し、実行**後**に `diff` を取り、
二相要件が `Pending` のままであることを確認する。書き換わっていたら退避から戻す。

### 直前のフェーズから引き継ぐ検証基盤

- `.planning/phases/02-core-conversion-flow/02-CONTEXT.md` — D-43〜D-54。特に D-45 / D-46
  （隔離 fixture と不変条件）、D-47 / D-48（観測点）、D-49（候補列の粒度）、D-52（ミニ辞書、
  reversibility costly）、D-53（テストごとに使い捨て）、Claude's Discretion 第1項（計測区間）
- `.planning/phases/02.1-fuzzy-search-dictionary-format/02.1-CONTEXT.md` — D-73〜D-77。
  特に **D-77（ミニ辞書 E2E の期待値は動かさない。割れたら止まって相談する）**、
  D-74（送りあり変換はあいまい検索を行わない）、D-76（辞書生成は既定 OFF）
- `.planning/phases/02.1-fuzzy-search-dictionary-format/02.1-VERIFICATION.md` —
  8/8 の観測真実と、CR-01 修正が E2E を 31/66 fail させた回帰の経緯（commit `c9bfcda`）
- `e2e/conftest.py` / `e2e/dbus_helpers.py` — 隔離 dbus-daemon ＋ ヘッドレス fcitx5 の
  fixture。`mini_dict_db`（244行）がフル辞書版の雛形になる。`_write_sekka_conf`（206行）が
  `DictionaryPath` / `UserDictionaryPath` を書く
- `e2e/test_latency.py` — `measure_ctrl_j_latency` と 23回・3回破棄・中央値/最大値の判定形式。
  D-85 / D-86 の土台
- `e2e/pytest.ini` — マーカー定義（`e2e` / `slow`）と `addopts = -ra`。D-81 / D-83 で拡張
- `e2e/fixtures/mini-dict.skk` / `mini-dict-eucjp.skk` — ミニ辞書の SKK ソース

### コードベース（Phase 2.1 の成果物。Phase 3 が測る対象）

- `libsekka/src/fuzzy.rs` — 閾値 0.94、本家テストベクタ3件
- `libsekka/src/kana_romaji.rs` — かな→正準ヘボン。本家テストベクタ5件。**D-82 の②を
  採るならここが `romaji.rs` と接続される**
- `libsekka/src/roman_index.rs` — `length_ok`（min/max ≥ 0.70）、`fuzzy_filter_roman`、
  `MemoryRomanIndex`。**D-82 の①を採るならここ**
- `libsekka/src/romaji.rs` — 入力側のローマ字表。訓令式を含む複数綴りを受け付ける側。
  **D-57 が「索引側と同一視しないこと」と釘を刺した箇所**
- `libsekka/src/context.rs` の `lookup_dictionary`（803行付近）— `stem_romaji.to_lowercase()`
  を生ローマ字クエリとして `dict.roman_bucket(&prefix)` へ渡す。`prefix_search` 呼び出しは 0 件
- `libsekka/src/dictionary/immutable_dict.rs` — `ImmutableFileDict::open`（34〜52行）。
  `File::open` ＋ 読み取り専用 `Mmap::map` のみ
- `libsekka/src/dictionary/dict_format.rs` — オンディスクレイアウト、`write_dict`、
  checked 算術（WR-01 修正済み）
- `libsekka/src/dictionary/user_dict.rs` — ユーザー辞書。sled のまま
- `libsekka/src/capi.rs` — 辞書ロード失敗の3種別を out-param で返す。
  `sekka_context_set_fuzzy_threshold` は no-op スタブ（Phase 5）
- `libsekka/bin/sekka-dict-tool.rs` — `convert`。`--force` ゲート（WR-05 修正）付き。
  出力は 0444
- `fcitx5-sekka/src/sekka.cpp` の `openDictionaries`（241行付近）— **272行に
  `access(dictPath, W_OK)` ガード（CR-01 対策）。書き込み可能なパスはロードを拒否する**。
  3種別のログ分岐あり、通知連携は無し（D-65）
- `fcitx5-sekka/test/dict_error_test.cpp` — 3種別の ctest（D-90 で E2E と重複させない根拠）
- `fcitx5-sekka/CMakeLists.txt` — `option(SEKKA_BUILD_DICT ... OFF)`（D-76）、
  `sekka-dict` カスタムターゲット、0444 での install。**D-78 の CMake 経路**
- `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` — 固定コミット
  `14a1df7ec8f84410f5fb006978cf00878768150a`、`EXPECTED_HASH` = `c791f578…`、
  `TLS_VERIFY ON`、`SEKKA_SKKJISYO_SOURCE` のオフライン逃げ道。**D-79 / D-88 の根拠**

### プロジェクト制約

- `.planning/PROJECT.md` §Context「検証環境の制約（重要）」— 隔離 dbus-daemon の手順、
  `dbus-run-session` 使用禁止の理由、辞書パスの既定値
- `.planning/PROJECT.md` §Constraints — 遅延 1ms / FFI 5ms / E2E 100ms、RSS 20MB 以下、
  ネットワーク禁止、言語ポリシー（ドキュメント・コメント・コミットは日本語）
- `.planning/config.json` — `workflow.test_command` / `workflow.build_command`。**D-80 で拡張する**
- `.planning/codebase/CONCERNS.md` — Phase 2.1 で「Prefix Search Limited to Single First
  Character」「sled Database Lock Contention」「Fuzzy search threshold hardcoded」は解消。
  残るのは「Silent Failure on Dictionary Errors」（引きの失敗）「Candidate List Unbounded」
  「No Dictionary Size Validation」

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `e2e/` の Phase 2 ハーネス一式（conftest / dbus_helpers / 66件のテスト）— そのまま拡張できる。
  `_assert_common_invariants`、`candidates_from_client_side_ui`、`measure_ctrl_j_latency`、
  `assert_isolation_invariants` が揃っている
- `e2e/conftest.py` の `mini_dict_db`（244行）— `cargo build --release --bin sekka-dict-tool`
  してから `convert` を呼ぶ形。**フル辞書 fixture はこれを SKK-JISYO.L 探索付きで複製すればよい**
- `e2e/test_latency.py` の 23回・3回破棄・中央値/最大値判定 — D-85 のウォーム側にそのまま使える
- `fcitx5-sekka/test/dict_error_test.cpp` — 3種別の ctest。D-90 で E2E と重複させない根拠
- nix store の SKK-JISYO.L（固定ハッシュとバイト一致）— D-79 の既定の探索先

### Established Patterns

- ビルドは `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` でこのワークツリーの
  `.sekka-prefix` へ入れたうえで CMake。周囲の `PKG_CONFIG_PATH` が別ワークツリーの prefix を
  指していることがあるので必ず自分の `.sekka-prefix` を先頭に置く（Phase 01.1 で踏んだ）
- `.planning/config.json` の `workflow.build_command` に `cmake --install` が入っている
- テスト関数名は日本語可（`.planning/codebase/TESTING.md`）
- 本家の挙動を移植するときはテストベクタを完全一致で固定する（Phase 01.3 の位取り漢数字、
  Phase 02.1 の JW / かな→ヘボン）
- **辞書ファイルは 0444 で作る。** `sekka-dict-tool` の出力も CMake の install も 0444 で、
  `sekka.cpp:272` の `access(W_OK)` ガードがそれを前提にしている

### Integration Points

- `sekka_file_dict_new`（エラー3種別の out-param）/ `sekka_free_dictionary` /
  `sekka_context_set_dictionaries` — C ABI の辞書境界
- `SekkaEngine::openDictionaries` / `closeDictionaries` / `reloadDictionaries` /
  `applyDictionaries` — C++ 側の辞書ライフサイクル。ユーザー辞書を先頭に置いて優先する
  規約（Phase 01.4 D-39）は維持する
- `org.fcitx.Fcitx.InputContext1` のシグナル（`CommitString` / `UpdateFormattedPreedit` /
  `UpdateClientSideUI` / `ForwardKey`）— E2E の観測点。Phase 2 から変わらない

</code_context>

<specifics>
## Specific Ideas

- **本家の実装を先に読んでから決める。** Phase 01.1〜01.3、Phase 2.1 と同じ規律。
  **D-82（訓令式の不到達）は特にこれを守ること** —— 直し方を決める前に
  `sekka-jarowinkler.el` を読み、本家も同じ振る舞いかを確かめる。本家が同じなら準拠として
  受け入れるのが正しい可能性がある。
- **実測してから決める。** 本 discuss でも、辞書生成（0.19秒 / 21MB / 0444）、
  フル辞書での全ベクタの候補列と遅延、nix store のソースのハッシュ一致をすべて実際に
  測ってから決定した。推測で物差しを動かさない。
- **打鍵数を増やす方向の修正は採らない。** あいまい検索の変更は打鍵数そのものを変えないが、
  **候補の並びが変われば選び直しの打鍵数は変わる**。D-84 がベクタごとに粒度を分けたのも、
  D-89 の止まる条件③を置いたのも同じ理由（Phase 01.2 からの申し送り）。
- **E2E をゲートに載せる（D-80）のはこのフェーズが最後の機会。** 実機検証フェーズが終わって
  しまえば、誰も手で回さなくなる。

</specifics>

<deferred>
## Deferred Ideas

- **SymSpell（かなキー、編集距離 ≤ 1）による曖昧検索の第2層** — 本家にはあるが `spec.md`
  FR-011 は要求していない（D-58）。**D-82 の `Konnitiha` が JW だけでは直らないと分かった
  場合の有力な選択肢になる** —— かなキーの編集距離1なら「こんいちは」と「こんにちは」は拾える
- **辞書エラーのユーザーへの提示**（notifications アドオン連携、または入力パネルへの表示）
  — Phase 5（D-65）
- **変換中の `lookup` / `prefix_search` 失敗のエラー伝搬** — CONCERNS「Silent Failure on
  Dictionary Errors」。D-64 はロード時の3種別に絞ったため、引きの失敗は未着手のまま
- **候補件数の上限** — D-60 で置かないと決めた。Phase 2.1 後の実測では最多でも 54 件
  （`Kanji`）まで落ちており、上限の必要性は当面無い
- **RSS 20MB 制約の合否判定** — D-87 で記録のみとした。測定値が出たうえで合否に昇格するかは
  Phase 5 以降で判断する
- **FR-016（Wikipedia 日本語コーパス・IPADIC からの語彙抽出）** — v2（D-72、反映済み。
  REQUIREMENTS の DICT-V2-01 / DICT-V2-02 が引き継ぐ）
- **辞書サイズ上限・ストリーミング検索・トライ最適化** — CONCERNS のスケーリング課題
- **fcitx5 上流への issue 報告**（`WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を
  破棄する件）— Phase 02 から未着手のまま継続

### Reviewed Todos (not folded)

- `record-selection-lost-update`（`UserDict::record_selection` の排他制御なし
  read-modify-write による lost update）— 学習の永続化を実装する **Phase 4** の担当。
  実害が観測できるのも永続化が入って以降。`suggested_phase: 4` どおり据え置き
- `merge-candidate-learn-pair-asymmetry`（`merge_candidate` の重複除去で `learn_pair` だけ
  先勝ちなのが未文書）— 記録される読みの正しさを確認する文脈なので **Phase 4** の担当

</deferred>

---

*Phase: 03-dictionary-fuzzy-search*
*Context gathered: 2026-09-23（Phase 2.1 完了後に更新）*
