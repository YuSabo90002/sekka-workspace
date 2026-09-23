# Phase 3: 辞書・あいまい検索検証 - Context

**Gathered:** 2026-09-23
**Status:** Ready for planning（ただし **Phase 2.1 の挿入が先行条件**。下記 D-55 を参照）

<domain>
## Phase Boundary

マスター辞書のロード、あいまい検索、辞書障害時の振る舞い、変換のローカル完結性を
**隔離 fcitx5 環境の実機で検証し**、見つかった不具合を修正して再検証する。

**ただし本 discuss で、検証を始める前に潰しておくべき設計上の乖離が4件見つかった。**
いずれも「検証フェーズの最中に仕様と辞書フォーマットが動く」たぐいのもので、
Phase 01.1〜01.4 と同じ理由から **Phase 2.1 を挿入して先に直す**（D-55）。
その結果 Phase 3 は「直したものを実機で検証する」に純化される。

### Phase 2.1 が持つもの（実装）

1. あいまい検索を本家準拠のローマ字ベース Jaro-Winkler に作り直す（D-57〜D-60）
2. マスター辞書を不変フォーマットへ移し、ローマ字索引を同梱する（D-61）
3. 辞書生成を CMake のビルドプロセスへ統合する（D-62 / D-63）
4. 辞書エラーの3種別を C ABI へ上げる（D-64）

### Phase 3 が持つもの（検証）

- FR-005 / FR-015 — 本物のマスター辞書がビルドで生成され、ロードされ、変換に使われる
- FR-011 / SC-007 — タイプミスを含む入力であいまい検索が意図した候補を返す
- FR-009 / SC-003 — 辞書障害時も入力がブロックされず、エラー種別が識別できる（D-66）
- FR-010 — 変換処理中に外部ネットワーク通信が発生しない
- SC-001 — **フル辞書での** Ctrl-J の E2E 遅延が 100ms 以下（D-69。Phase 2 はミニ辞書でしか測れていない）

### スコープ外

- 辞書エラーのユーザーへの提示（notifications アドオン連携）— Phase 5（D-65）
- 設定フレームワーク経由の辞書パス／あいまい検索閾値の変更 — Phase 5
  （`sekka_context_set_fuzzy_threshold()` が no-op スタブである件を含む）
- ユーザー辞書の永続化と学習の実機検証 — Phase 4
- FR-016（Wikipedia 日本語コーパス・IPADIC からの語彙抽出）— v2（D-72）
- SymSpell による曖昧検索の第2層 — Deferred（D-58）

</domain>

<decisions>
## Implementation Decisions

**決定番号は Phase 02 の D-54 から継続する（D-55 以降）。**

### フェーズ境界

- **D-55（Phase 2.1 を挿入し、方式の作り直しを検証の前に置く）:** あいまい検索の比較対象の変更、
  辞書フォーマットの変更、辞書生成のビルド統合、エラー種別の C ABI 追加は、いずれも
  `spec.md` FR-005 / FR-009 / FR-011、`contracts/libsekka-capi.md`、候補列の期待値を同時に動かす。
  Phase 3 は「仕様どおりか」を実機で測るフェーズなので、その最中に仕様とフォーマットが動くと
  Phase 2 の discuss が述べた「物差しを作りながら目盛りを動かす」状態になる。
  Phase 01.1 / 01.2 / 01.3 / 01.4 と同じ扱いで、検証フェーズの前に挿入する。
  — **Reversibility:** costly — ROADMAP の構成と REQUIREMENTS のトレーサビリティを書き換える。
  取り消すには両方を戻したうえで Phase 3 の成功基準を統合し直す必要がある

  **ROADMAP への反映が必要（未実施）:** `/gsd-phase` で Phase 2.1 を挿入し、Phase 3 の
  Success Criteria を D-66 / D-69 に合わせて改訂すること。本 CONTEXT を書いた時点では未実施。

- **D-56（Phase 2.1 と Phase 3 の担当分け）:** 実装はすべて Phase 2.1、実機での検証はすべて
  Phase 3。エラー種別の C ABI 追加も Phase 2.1 に置く（不変フォーマット導入で open の
  失敗条件がその場で定まるため、同じフェーズで定義するのが自然）。
  — **Reversibility:** reversible

### あいまい検索（実装 = Phase 2.1、検証 = Phase 3）

**本家の調査結果（`emacs/sekka-jarowinkler.el` / `emacs/sekka-henkan.el` を読んで確認、2026-09-23）:**

| 観点 | 本家 kiyoka/sekka | 我々の現状 |
|---|---|---|
| JW の比較対象 | **ローマ字同士**（辞書のひらがなキーを正準ヘボンに変換して索引、クエリは生のローマ字入力） | **かな同士**（ローマ字を1通りのかなに変換してから比較） |
| JW の閾値 | 0.94 | 0.8 |
| 候補の絞り込み | ローマ字 2/3/4 文字プレフィックスの事前索引（クエリ長で適応: ≥11→4、≥7→3、他→2）＋長さ差足切り（min/max ≥ 0.70） | かな1文字の `prefix_search` を Ctrl-J のたびに実行 |
| 第2の機構 | SymSpell（かなキー、編集距離 ≤ 1） | なし |
| 組み立て順 | 完全一致 → JW=1.0 も完全一致扱い → SymSpell → JW<1.0 | 完全一致 → JW |

**フル辞書（175,789 キー）での実測（release ビルド、Rust 単体、2026-09-23）:**

```
入力          1回目Ctrl-J   確定表示    再Ctrl-Jの候補数   先頭
Nihongo        4.6ms        日本語        295 件         日本語 日本語化 日本語可 日本 二本 …
Kanji         24.5ms        漢字          556 件         漢字 幹事 監事 感じ 寛治 莞爾 …
Nihogno       4.0ms        二歩            6 件         二歩 日本物 にほgの ニホgノ …   ← タイプミスから復帰できていない
```

つまり現行実装は**効いてほしい場面（タイプミス）で効かず、要らない場面（正しい綴り）で
数百件に膨らむ**。原因は比較対象がかなであること（`Nihogno` は「にほgの」という別物になり、
「にほんご」と比較しても 0.8 に届かない）と、閾値が緩いこと。

- **D-57（JW の比較対象をローマ字同士にする / 本家準拠）:** 辞書のひらがなキーを正準ヘボン
  ローマ字に変換して索引し、クエリはユーザーが打った生のローマ字をそのまま使う。閾値は
  本家と同じ **0.94**。長さ差足切り（min/max ≥ 0.70）も本家どおり入れる。
  — **Reversibility:** costly — `lookup_dictionary` のあいまい検索経路と辞書フォーマットの
  両方を同時に変える。戻すには両方を戻したうえで候補列の期待値を書き直すことになる

  かな→正準ヘボンの変換表は本家 `sekka-jarowinkler--kana-to-hepburn-alist` を基準にする
  （`ん`＝`n` 単独、`っ`＝次の子音を重ねる、`っ`＋`ch*`＝`t`、長音`ー`＝`-`）。
  これは `libsekka/src/romaji.rs` の入力側変換表とは**別物**である（入力側は複数の綴りを
  受け入れるが、こちらは1つの正準形に落とす一方向の写像）。同一視しないこと。

- **D-58（SymSpell は入れない）:** `spec.md` FR-011 は「Jaro-Winkler 類似度によるあいまい検索」
  としか要求しておらず、SymSpell は要件に無い。本家の二段構えのうち JW の層だけを準拠させ、
  SymSpell は Deferred に置く。
  — **Reversibility:** reversible — 後から第2層として足せる

- **D-59（ローマ字索引はビルド時に辞書へ焼き込む）:** `sekka-dict-tool` が SKK-JISYO.L を
  変換する際に、ローマ字プレフィックス（2/3/4 文字）→ ひらがなキー群 の索引も同じ辞書
  ファイルに書き込む。実行時はバケットを引くだけにし、起動時のインデックス構築も
  Ctrl-J ごとの全走査も行わない。
  — **Reversibility:** costly — 辞書フォーマットに索引領域が入るため、既存の辞書を
  作り直す必要がある。D-61 と同時に実施すること

  本家は起動時にメモリ上へインクリメンタル構築する（Emacs をブロックしないよう 2000 キー
  ずつタイマー分割）が、我々はビルド時生成物を持てるので前倒しできる。SC-006
  「起動を遅らせない」と RSS 20MB 以下の制約にも有利。

- **D-60（候補件数の上限は置かない）:** 本家 `sekka-henkan` は `limit` 引数を持つが通常の
  変換では 0（無制限）を渡している。件数が膨らまないのは閾値が厳しいからであり、
  人為的な上限で候補を切り落とさない。Phase 3 の検証で実際の件数を測り、それでも多ければ
  その時点で上限を検討する。
  — **Reversibility:** reversible

### マスター辞書のフォーマットと生成（実装 = Phase 2.1）

**実測で判明した構造的な問題（2026-09-23、sled 0.34 を直接叩いて確認）:**

| ケース | `sled::open` の結果 | 現状の見え方 |
|---|---|---|
| パスが存在しない | **Ok**（空の DB を新規作成する） | `sekka_file_dict_new` が成功し、辞書が無いのに警告も通知も出ず、漢字候補ゼロのまま静かに動く |
| ファイルが破損 | `Err`（Read corrupted data） | null → `FCITX_WARN` のログのみ |
| 親ディレクトリが書き込み不可 | `Err`（Permission denied） | 同上 |
| **辞書ディレクトリ自体が読み取り専用** | **`Err`（Permission denied）** | **`/usr/share/fcitx5/sekka/` に root 所有で置くと原理的に開けない** |

sled は読み取り専用のマスター辞書であってもディレクトリへの書き込み権限を要求する。
既定の配布先である `/usr/share/fcitx5/sekka/` に置いた瞬間に一般ユーザーの fcitx5 からは
開けなくなる。開発環境で動いていたのは `.sekka-prefix` 配下（書き込み可）だったからにすぎない。

- **D-61（マスター辞書だけ不変フォーマットへ移す）:** マスター辞書はビルド後に一切書き換わら
  ないのに、書き込み前提の埋め込み DB（sled）を使っているのが問題の根。キー順にソートした
  自前のバイナリ（オフセット表＋値領域、ローマ字索引バケットを同梱）を `sekka-dict-tool` が
  生成し、実行時は mmap して二分探索する。**ユーザー辞書は sled のまま**。
  — **Reversibility:** one-way — 辞書フォーマットが変わるため既存の `master-dict.db` は
  読めなくなり、再生成が必要。`FileDict` の実装と `sekka_file_dict_new` の失敗条件、
  `contracts/libsekka-capi.md` の記述も同時に変わる

  副次的に解決するもの:
  - root 所有 644 のファイルを複数ユーザーが同時に開ける
  - CONCERNS「sled Database Lock Contention」（複数コンテキストのロック競合）
  - CONCERNS の性能ボトルネック。現行は `prefix_search` が**全エントリの JSON を
    デシリアライズ**している（実測: プレフィックス「し」で 10,623 キー・6.2ms）。
    さらに `dict_keys.contains()` による O(n²) の重複除去が 23.4ms かかっている
  - FR-005「Sekka オリジナルの KVS 形式辞書」の文言は改訂が必要（Claude's Discretion）

- **D-62（辞書生成は CMake のビルドプロセスに統合する）:** `fcitx5-sekka/CMakeLists.txt` に
  カスタムターゲットを足し、`sekka-dict-tool` を呼んで辞書を生成し `install` する。
  flake.nix はその CMake を呼ぶだけにする。将来 `fcitx5-sekka` を fcitx5 organization へ
  分離しても Nix 前提が残らない形にするため。既に `install(FILES data/dictionary_list.in ...)`
  の前例がある。
  — **Reversibility:** reversible

  現状は自動化が**一切存在しない**。`.sekka-prefix/share/sekka/master-dict.db`（62MB、
  git 管理外）は手動の `nkf` ＋ `sekka-dict-tool` で作られたもので、リポジトリには
  SKK-JISYO.L のソースも生成手順を書いた README も無い。FR-015「ビルドプロセスは
  SKK-JISYO.L からマスター辞書を生成・同梱する」は実体が無い。

- **D-63（SKK-JISYO.L はビルド時にハッシュ固定で取得する）:** バージョンとチェックサムを
  固定して取得し、UTF-8 化を経て `sekka-dict-tool` に渡す。リポジトリを太らせず、生成元の
  版が明で残る。オフラインビルドのための逃げ道（取得済みソースを指すオプション）を用意する。
  — **Reversibility:** reversible

  FR-010「変換処理はすべてローカルで完結し外部サーバーへ通信しない」はランタイムの要件で
  あり、ビルド時の取得は抵触しない。ただし Phase 3 の FR-010 検証はこの区別を明示すること。

### 辞書エラーの検知と通知

- **D-64（エラーは3種別を区別して C ABI へ上げる）:** ①ファイルが無い ②権限等で開けない
  ③マジック／バージョン／長さが合わない（壊れている）の3つを区別する。不変フォーマット
  （D-61）ならヘッダを見るだけで③を確実に検知でき、①は open がそのまま失敗するので
  「黙って空 DB を作る」現在の挙動も消える。
  — **Reversibility:** reversible

  変換中の `lookup` / `prefix_search` の失敗（現状 `if let Ok` で空結果に潰れている。
  CONCERNS「Silent Failure on Dictionary Errors」）は本フェーズでは扱わない。ロード時の
  3種別に絞る。

- **D-65（ユーザーへの提示は Phase 5 へ送る）:** `fcitx5-sekka/src/sekka.cpp` には通知連携の
  コードが一行も無く（`FCITX_WARN` のログのみ）、notifications アドオンを optional
  dependency として引く作業は fcitx5 統合そのものである。Phase 5（fcitx5 統合・設定検証）で
  扱う。Phase 3 ではログのままとする。
  — **Reversibility:** reversible

- **D-66（ROADMAP Phase 3 の SC3 を改訂する）:** 現在の文言「fcitx5 の通知機構でエラーが
  伝達される」は D-65 と矛盾する。「①辞書障害時もローマ字入力と確定が平常どおり動く
  ②存在しない／開けない／壊れているの3種別が C ABI 経由で識別できる」へ差し替える。
  FR-009 は **Phase 3（検知）と Phase 5（提示）にまたがる二相要件**として扱う。
  — **Reversibility:** reversible

  **⚠️ 二相要件の既知の罠:** FR-012 で同じ扱いをしたとき、`phase.complete` がフェーズ配下の
  全 PLAN の `requirements` 宣言を集約して `requirements.mark-complete` を呼ぶため、
  `REQUIREMENTS.md` の Status が2度 Complete へ誤って書き戻された
  （`REQUIREMENTS.md` の「再発記録」を参照）。FR-009 を宣言する PLAN の frontmatter は
  Phase 5 完了まで `requirements: [FR-009]` を持たせないこと。

### 検証の物差しと辞書（Phase 3）

- **D-67（ミニ辞書とフル辞書を使い分ける）:** Phase 2 が固定した 11 件のミニ辞書テスト
  （D-52）はそのまま回帰テストとして残し、Phase 3 が追加するテストだけフル辞書を使う。
  pytest のマーカーで分ける。フル辞書はビルド時生成物なので、無ければ自動生成するか
  skip する。
  — **Reversibility:** reversible — D-52 の「期待値がミニ辞書に紐づく」costly 評価を
  そのまま尊重する設計。ミニ辞書テストの期待値は書き換えない

- **D-68（SC-007 の物差しは本家のテストベクタを移植する）:** 本家 `emacs/sekka-tests.el` の
  JW 類似度テスト（`henka`→`henkan` が 0.94 以上、`shizengengos`→`shizengengoshori` が
  0.94 以上、`henkan` vs `xyz` が 0.5 未満、プレフィックスブースト）と、かな→正準ヘボンの
  テスト（`へんかん`→`henkan`、`しぜんげんごしょり`→`shizengengoshori`、`にっき`→`nikki`、
  `まっちゃ`→`matcha`、`かんじ`→`kanji`）を `cargo test` に移植して完全一致で固定する。
  E2E は代表的なタイプミス数件に絞る。Phase 01.3 で位取り漢数字を
  `emacs/sekka-tests.el:139-216` から移植したのと同じやり方。
  — **Reversibility:** reversible

- **D-69（フル辞書での遅延を Phase 3 の成功基準に追加する）:** SC-001（Ctrl-J から
  `UpdateFormattedPreedit` まで 100ms 以下）は本来フル辞書での話であり、Phase 2 の
  ミニ辞書での測定だけでは満たしたことにならない。ROADMAP Phase 3 の成功基準に
  「フル辞書でも 100ms 以下」を明示的に追加する。Phase 2 の `measure_ctrl_j_latency`
  ヘルパーと計測区間（02-CONTEXT.md Claude's Discretion 第1項）をそのまま使う。
  — **Reversibility:** reversible

- **D-70（候補列の期待値は D-49 の粒度を維持する）:** フル辞書でも「第1候補が期待の語」
  「グループ順が崩れていない」までを見る。数百件の全列をゴールデン固定しない。
  — **Reversibility:** reversible

### Claude's Discretion

- 不変マスター辞書のファイルレイアウト（マジック、バージョン番号、オフセット表の幅、
  ローマ字索引バケットの格納方法、アラインメント）と、そのバージョン不一致の検知方法。
- D-63 のオフラインビルドの逃げ道の形（CMake オプション名、ソース配置の規約）。
- 既存の 62MB `master-dict.db` の移行手順（作り直すだけでよいか、旧形式の読み取り互換を
  一時的に残すか）。`.sekka-prefix` は git 管理外なので捨てて作り直すのが素直。
- FR-005「Sekka オリジナルの KVS 形式辞書を読み込み」の文言改訂（`spec.md` /
  `REQUIREMENTS.md`）。マスター辞書とユーザー辞書でフォーマットが分かれた事実を反映する。
- pytest のマーカー名とフル辞書 fixture の作り方（生成 / キャッシュ / skip の判断）。
- あいまい検索の結果を完全一致の後ろに置く並べ方（本家は「完全一致 → JW=1.0 も完全一致
  扱い → あいまい」。JW=1.0 を完全一致扱いにするかは実装時に決めてよい）。
- **D-71（FR-010 の検証方法。既定案として採用）:** 依存クレートの静的監査（libsekka の
  依存に通信クレートが無いこと）＋ E2E 実行中の動的確認（`strace` で `connect` / `socket`
  を観測。隔離環境なので副作用なし）の二段。
- **D-72（FR-016 の扱い。既定案として採用）:** Phase 3 では実装しない。`REQUIREMENTS.md` の
  トレーサビリティ表の FR-016 を v2 へ移し、Phase 3 の Requirements 行からも外して、
  `PROJECT.md`「Out of Scope」との矛盾を解消する文書修正だけ行う。

### Folded Todos

- **`get-candidates-count-mismatch`**（`.planning/todos/pending/get-candidates-count-mismatch.md`、
  `suggested_phase: 3`）— `sekka_context_get_candidates` の `count` が「書き込んだ要素数」では
  なく「`CString::new` に成功した要素数」で、NUL バイトを含む辞書エントリがあると
  `sekka_free_candidate_list` が範囲外の確保済みポインタを解放し損ねてリークする。
  `01.2-REVIEW` WR-01 → `01.4-REVIEW` WR-01 で2度指摘され未解消。辞書ロードとエラーを
  扱う本フェーズで塞ぐ。**ただし実装は Phase 2.1 に寄せる**（D-56 の分け方に従う。
  不変フォーマット導入で候補生成経路を触るため）。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 本家 Sekka（あいまい検索と辞書の基準。**最重要**）

- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-jarowinkler.el — JW の実装。
  ローマ字比較、閾値 0.94、かな→正準ヘボン変換表、2/3/4 プレフィックス索引、長さ差足切り、
  適応型プレフィックス長。D-57 / D-59 の原典
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-henkan.el — `sekka-henkan--okuri-nashi`。
  完全一致 → JW=1.0 → SymSpell → JW<1.0 の組み立て順と `limit` の扱い。D-60 の原典
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-tests.el — JW とかな→ローマ字の
  テストベクタ。D-68 で移植する対象
- https://github.com/kiyoka/sekka/blob/master/emacs/sekka-symspell.el — 採らなかった第2層（D-58）
- https://github.com/kiyoka/sekka/blob/master/doc/Sekka.Emacs.md — 本家のキーマップ一覧

### 本フェーズが検証する仕様

- `specs/001-fcitx5-sekka-impl/spec.md` — FR-005 / FR-009 / FR-010 / FR-011 / FR-015 / FR-016、
  SC-003 / SC-007。**D-57 / D-61 / D-66 に合わせた改訂が Phase 2.1 で入る**
- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` — C ABI 契約。辞書生成関数の
  失敗条件とエラー種別（D-64）、`sekka_context_get_candidates` の `count` の意味
  （folded todo）が改訂対象
- `specs/001-fcitx5-sekka-impl/data-model.md` — 辞書エントリと候補の構造
- `.planning/REQUIREMENTS.md` — FR-009 の二相化（D-66）と FR-016 の v2 移動（D-72）。
  **「再発記録」節の `requirements.mark-complete` の罠を必ず読むこと**

### 直前のフェーズから引き継ぐ検証基盤

- `.planning/phases/02-core-conversion-flow/02-CONTEXT.md` — D-43〜D-54。特に D-45 / D-46
  （隔離 fixture と不変条件）、D-47 / D-48（観測点）、D-49（候補列の粒度）、D-52（ミニ辞書、
  reversibility costly）、D-53（テストごとに使い捨て）
- `e2e/conftest.py` / `e2e/dbus_helpers.py` — 隔離 dbus-daemon ＋ ヘッドレス fcitx5 の fixture。
  Phase 3 はこれを拡張する
- `e2e/test_latency.py` — `measure_ctrl_j_latency`。D-69 でフル辞書に向ける
- `e2e/fixtures/` — ミニ辞書の SKK ソース

### コードベース（Phase 2.1 が触る箇所）

- `libsekka/src/fuzzy.rs` — 現行の JW。`FuzzySearchConfig::default()` の閾値 0.8（CONCERNS
  「根拠なくハードコード」）
- `libsekka/src/context.rs` の `lookup_dictionary`（810行付近）— あいまい検索の呼び出し元。
  かな1文字プレフィックス走査、`dict_keys.contains()` の O(n²)、`FuzzySearchConfig::default()`
- `libsekka/src/dictionary/file_dict.rs` — `FileDict::open` は `sled::open` をそのまま呼ぶ。
  D-61 で差し替える対象。`prefix_search` が全エントリを JSON デシリアライズしている
- `libsekka/src/dictionary/mod.rs` — `DictError`（`NotFound` / `IoError` / `BackendError` /
  `SerializationError` / `ReadOnlyViolation`）。D-64 の3種別の受け皿
- `libsekka/src/dictionary/user_dict.rs` — ユーザー辞書。**sled のまま据え置く**
- `libsekka/src/capi.rs` — `sekka_file_dict_new`（497行）は `Err` をすべて null に潰している。
  `sekka_context_get_candidates`（637行付近）は folded todo の対象。
  `sekka_context_set_fuzzy_threshold`（806行）は no-op スタブ（Phase 5）
- `libsekka/bin/sekka-dict-tool.rs` — `parse_skk_line`。D-59 / D-61 / D-62 の中心
- `fcitx5-sekka/src/sekka.cpp` の `openDictionaries` / `reloadDictionaries`（241行付近）—
  失敗時は `FCITX_WARN` のみ。通知連携なし（D-65）
- `fcitx5-sekka/CMakeLists.txt` — D-62 の辞書生成ターゲットを足す先。既存の
  `install(FILES data/dictionary_list.in ...)` が前例
- `flake.nix` — devShell に `nkf` がある（手動生成の名残）

### プロジェクト制約

- `.planning/PROJECT.md` §Context「検証環境の制約（重要）」— 隔離 dbus-daemon の手順、
  `dbus-run-session` 使用禁止の理由、辞書パスの既定値
- `.planning/PROJECT.md` §Constraints — 遅延 1ms / FFI 5ms / E2E 100ms、RSS 20MB 以下、
  ネットワーク禁止、言語ポリシー（ドキュメント・コメント・コミットは日本語）
- `.planning/codebase/CONCERNS.md` — 「Prefix Search Limited to Single First Character」
  「Silent Failure on Dictionary Errors」「Candidate List Unbounded」「No Dictionary Size
  Validation」「sled Database Lock Contention」「Fuzzy search threshold hardcoded」。
  **本 discuss の実測はこれらが現実の問題であることを確認した**
- `.planning/STATE.md` §Blockers/Concerns

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `e2e/` の Phase 2 ハーネス一式（conftest / dbus_helpers / 11件のテスト）— そのまま拡張できる。
  `_assert_common_invariants`、`candidates_from_client_side_ui`、`measure_ctrl_j_latency`、
  `assert_isolation_invariants` が揃っている
- `libsekka/bin/sekka-dict-tool.rs` — SKK 形式のパーサ（`parse_skk_line`、注釈 `;` の分離）は
  そのまま使える。出力側（sled への書き込み）を D-61 の不変フォーマットに差し替える
- `libsekka/src/dictionary/mod.rs` の `Dictionary` トレイト — `lookup` / `prefix_search` /
  `path` / `mode` / `record_selection` の境界は維持できる。マスター辞書の実装だけ入れ替える形
- `.sekka-prefix/share/sekka/master-dict.db` — 現行の 62MB 辞書（git 管理外）。
  新形式への移行で作り直す。175,789 キー

### Established Patterns

- ビルドは `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` でこのワークツリーの
  `.sekka-prefix` へ入れたうえで CMake。周囲の `PKG_CONFIG_PATH` が別ワークツリーの prefix を
  指していることがあるので必ず自分の `.sekka-prefix` を先頭に置く（Phase 01.1 で踏んだ）
- `.planning/config.json` の `workflow.build_command` に `cmake --install` が入っている
  （Phase 02 で追加済み。`fcitx5-sekka/src/` を変えたら `sekka.so` が更新される）
- テスト関数名は日本語可（`.planning/codebase/TESTING.md`）
- 本家の挙動を移植するときはテストベクタを完全一致で固定する（Phase 01.3 の位取り漢数字）

### Integration Points

- `sekka_file_dict_new` / `sekka_free_dictionary` / `sekka_context_set_dictionaries` —
  C ABI の辞書境界。D-64 のエラー種別はここに乗せる
- `SekkaEngine::openDictionaries` / `closeDictionaries` / `reloadDictionaries` /
  `applyDictionaries` — C++ 側の辞書ライフサイクル。ユーザー辞書を先頭に置いて優先する
  規約（Phase 01.4 D-39）は維持する
- `org.fcitx.Fcitx.InputContext1` のシグナル（`CommitString` / `UpdateFormattedPreedit` /
  `UpdateClientSideUI` / `ForwardKey`）— E2E の観測点。Phase 2 から変わらない

</code_context>

<specifics>
## Specific Ideas

- **本家の実装を先に読んでから決める。** 本 discuss の4領域すべてで、判断の根拠は
  kiyoka/sekka の実コード（`sekka-jarowinkler.el` / `sekka-henkan.el` / `sekka-tests.el`）に
  置いた。Phase 01.1〜01.3 と同じ規律であり、Phase 2.1 / Phase 3 でも維持すること。
- **実測してから決める。** 本 discuss では sled の open 挙動（4ケース）、フル辞書の
  キー数・プレフィックス走査コスト・候補数・Ctrl-J の所要時間を実際に測ってから決定した。
  推測で仕様を動かさない。
- 設計案を提示するときは打鍵列を並べて示すのが有効（Phase 01.2 からの申し送り）。
  ユーザーは打鍵数の増加に敏感で、打鍵数が増える案は採らない。あいまい検索の変更は
  打鍵数を変えないが、**候補の並びが変われば選び直しの打鍵数は変わる**ので、
  Phase 2.1 の検証では第1候補が変わる語がないかを見ること。

</specifics>

<deferred>
## Deferred Ideas

- **SymSpell（かなキー、編集距離 ≤ 1）による曖昧検索の第2層** — 本家にはあるが `spec.md`
  FR-011 は要求していない（D-58）。JW だけで SC-007 を満たせなかった場合に再検討する
- **辞書エラーのユーザーへの提示**（notifications アドオン連携、または入力パネルへの表示）
  — Phase 5（D-65）
- **変換中の `lookup` / `prefix_search` 失敗のエラー伝搬** — CONCERNS「Silent Failure on
  Dictionary Errors」。D-64 はロード時の3種別に絞ったため、引きの失敗は未着手のまま
- **候補件数の上限** — D-60 で置かないと決めたが、Phase 3 の実測次第で再検討する
- **FR-016（Wikipedia 日本語コーパス・IPADIC からの語彙抽出）** — v2（D-72）
- **辞書サイズ上限・ストリーミング検索・トライ最適化** — CONCERNS のスケーリング課題。
  D-61 の不変フォーマット＋mmap で一部は自然に緩和されるが、上限の明示は現行スコープ外
- **fcitx5 上流への issue 報告**（`WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を
  破棄する件）— Phase 02 から未着手のまま継続

### Reviewed Todos (not folded)

- `record-selection-lost-update`（`UserDict::record_selection` の排他制御なし
  read-modify-write による lost update）— 学習の永続化を実装する **Phase 4** の担当。
  実害が観測できるのも永続化が入って以降。`suggested_phase: 4` どおり据え置き
- `merge-candidate-learn-pair-asymmetry`（`merge_candidate` の重複除去で `learn_pair` だけ
  先勝ちなのが未文書）— 記録される読みの正しさを確認する文脈なので **Phase 4** の担当。
  ただし D-57 で `lookup_dictionary` のあいまい検索経路を作り直すため、Phase 2.1 の実装時に
  `merge_candidate` を触るなら**そのついでに doc コメントを足してよい**

</deferred>

---

*Phase: 03-dictionary-fuzzy-search*
*Context gathered: 2026-09-23*
