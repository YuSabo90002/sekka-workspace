# Phase 8: 候補順位の再設計（学習が完全一致を追い越さない） - Research

**Researched:** 2026-09-27
**Domain:** `libsekka`（Rust）の候補ソート・重複マージロジック（`candidate.rs::sort_candidates` / `context.rs::merge_candidate` / `context.rs::lookup_dictionary`）。新規外部ライブラリ・新規アーキテクチャの導入は無い、既存1ファイル1関数に閉じた比較順の再設計
**Confidence:** HIGH — 主要主張はすべて (a) 対象3関数（`sort_candidates`/`merge_candidate`/`lookup_dictionary`）と関連テストのこのセッションでの直読（行番号付き逐語引用）、(b) `cargo run --release --example inspect-candidates` をこのセッションで実際に実行した実測（full辞書・自作ミニ辞書の両方）、(c) `.planning/research/FEATURES.md`§Topic 3（本家 kiyoka/sekka `0f73ee9` の直読、既存研究のHIGH確度所見）の引用、で確認済み。ネットワーク検索は行っていない（本フェーズの技術的核心はこのリポジトリ内のコードと、ローカルで実際に実行した測定で閉じているため）。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### 比較順（RANK-01 / RANK-02）
- **D-144:** `sort_candidates` の比較順を次の順にする。これで D-96 の「frequency を tier より先に比べる」を置き換える。
  1. `group_rank`（昇順、D-07 のまま）
  2. **段**（昇順）。完全一致 = tier 0 を 0、曖昧一致 = tier 1 と tier 2 を 1 とする2値
  3. `frequency`（降順）
  4. `tier`（昇順）
  5. `score`（降順）

  段は `tier` から導く（`tier == 0` か否か）。`Candidate` にフィールドは足さない。
  — **Reversibility:** costly — 比較順を後から戻すと、D-96 前提で書き直したテストと新しい E2E の期待値が一斉に動く。C ABI の構造体は変わらない。
- **D-145（曖昧段の中でも学習を効かせる。todo の案(a)）:** 曖昧段の中でも学習頻度で並べる。学習した曖昧候補は曖昧段の先頭に出る。本家（同じ読みキーの中でしか動かさない）より学習が強く効くが、意図して選んだ。
  **理由:** 打ち間違いの綴りに完全一致の候補が無い場合、この案だけが、前回選んだ曖昧候補を第1候補にする現行の挙動を残せる（RANK-F1「現行の挙動を残す」）。案(b)（曖昧段では頻度を無視）と案(c)（本家どおり読みキーの中だけ）では、`Ato` の実測で元が index 348 のまま動かない。
  **打鍵列**（`Ato` で元を選んで学習済み。full 辞書の実測。選び直しは Ctrl-J で始めて Ctrl-J で進む）:

  | 案 | 後 が欲しい | 元 が欲しい |
  |---|---|---|
  | 現行（D-96） | 候補を選び直す必要あり（元が第1候補になる。今回の不具合） | `A t o C-j` 4打鍵 |
  | **(a) 採用** | `A t o C-j` 4打鍵 | `A t o C-j C-j` + `C-j`×6 = 11打鍵（元は index 6、曖昧段の先頭） |
  | (b) / (c) | `A t o C-j` 4打鍵 | `A t o C-j C-j` + `C-j`×348 = 353打鍵 |

  曖昧一致で選んだ候補をその綴りで打ち直すと、4打鍵から11打鍵に増える。D-89 の止まる条件③（打鍵数が増える方向）には当たるが、ユーザーはこの打鍵列を見たうえで採った（RANK-01 の代償として受け入れ済み）。
- **D-146（tier 1 と tier 2 は、頻度を比べるときは一つの段として扱う）:** 学習した tier 2（ローマ字 JW<1.0）の候補は、未学習の tier 1（SymSpell）の候補より上に来る。未学習の候補どうしは、これまでどおり tier 1 → tier 2 の順に並ぶ。
  **理由:** RANK-01 の文言（完全一致 > あいまい一致）と、本家の exact/approx の2リストにそのまま対応する。tier を厳密に先に比較すると、tier 2 でしか拾えないローマ字の打ち間違いでは、学習しても数百件の tier 1 の後ろに残る。そうなると RANK-F1 の挙動が残らない。

#### 重複候補マージの頻度
- **D-147（頻度は同じ段から来たものだけ畳む）:** `merge_candidate` は、同じ表記の候補が異なる段（完全一致 / 曖昧）から来たとき、曖昧段の候補の頻度を完全一致段の候補へ持ち越さない。同じ段の中の重複（送りあり動詞の活用子音ごとのキー（G-01.1-6a）、マスター辞書とユーザー辞書の同じ語）は、これまでどおり max で畳む。マージ後の `tier` は、関わった候補のうち最小の値にする（Pitfall 7 への備え）。
  **理由:** 学習の単位は読みである。現行の max では、別の読みで学習した頻度が完全一致の候補を押し上げる。例: `Kado`→角 を学習すると、`Kaku` の完全一致候補「角」（かくの読みでは未学習）が、かど（距離1）の頻度を受け取って完全一致段の先頭に出る。これは RANK-01 と同じ種類の「読みを跨ぐ学習」である。
  現行の呼び出し順（`lookup_dictionary` は tier 0 → tier 1 → tier 2 の順に `merge_candidate` を呼ぶ）では、完全一致が必ず先に入る。そのため tier は今も実質的に最小値になっている。この順序を前提にしてよいかはテストで固める。
  `Kado`/`Kaku` の持ち越しが full 辞書で実際に起きるかは未実測である。research 時に `inspect-candidates` で確かめる。起きなくても、この規則は Mock 辞書の単体テストで固定する。

#### テストと止まる条件
- **D-148（cargo test で固めるもの）:**
  - `sort_candidates` の規則: 未学習の完全一致が学習済みの曖昧候補より上に来る（RANK-01）。学習済みの完全一致が未学習の完全一致より上に来る（RANK-02）。学習済みの tier 2 が未学習の tier 1 より上に来る（D-146）。未学習どうしは tier 1 → tier 2 の順になる。
  - `merge_candidate`: 段を跨ぐ頻度は持ち越さない。同じ段の中の頻度は max で畳む。tier は最小値になる（D-147）。
  - context レベル: `MockDictionary` と一時ディレクトリの `UserDict` を使い、`Moto`→元 を確定・記録したあとの `Ato` の第1候補が 後 になる。`Moto` の第1候補は 元 のままになる。
- **D-149（専用のミニ辞書で E2E を1本足す）:** `e2e/fixtures/` に、あと・もと だけを持つ新しい SKK 形式の小辞書を足す（例: `あと /後/跡/`、`もと /基/元/`）。もと は学習前の第1候補が 元 にならない並びにする。隔離 fcitx5 で `Moto` → 元 を選び直して確定し、学習させる。そのあと `Ato` の第1候補が 後 であること（RANK-01）と、`Moto` の第1候補が 元 であること（RANK-02）を確かめる。
  既存の `mini-dict.skk` と `learning-dict.skk` には手を入れない（D-89 止まる条件①を避ける）。辞書のビルドは `e2e/conftest.py` の `learning_dict_db` フィクスチャと同じ型で行う。
- **D-150（止まる条件: 学習の無いテストの並びは1件も動かさない）:** 全候補の頻度が0なら、D-144 の比較順は現行と同じ並びになる。したがって、学習の無いテストの期待値が1件でも変わったら、手を止めて相談する。対象は、ミニ辞書 E2E 66件、本家 `emacs/sekka-tests.el` 由来のテストベクタ、ゴールデンテスト、`test_fuzzy_search.py` などである。
  書き換えてよいのは、D-96 の「frequency > tier」を前提にしたテストとそのコメントだけである（`candidate.rs` の `a_lower_tier_wins_and_is_compared_between_frequency_and_score`、`with_equal_tiers_descending_score_still_applies`、`sorting_with_combined_conditions` など）。書き換えたものは全件、理由を付けて SUMMARY に列挙する。書き換えるときは、旧 D-96 の意図（完全一致の中では学習した候補が勝つ）が新しい順序でも成り立つことを、別のテストで残す。
- **D-151:** 3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が全て通ること（成功基準4）。新しい E2E は既存の自動ゲート（D-80）にそのまま載る場所に置く。

#### 決定の記録と文書の訂正
- **D-152:** `sort_candidates` と `Candidate::tier` のドキュメントコメントを新しい比較順（D-144〜D-146）に書き換える。コメントは D-96 を消さず、「D-96 の frequency > tier を D-144 で置き換えた」と履歴が追える形にする。`merge_candidate` のドキュメントコメント（フィールドごとのマージ規則）にも D-147 を反映する。
- **D-153:** `PROJECT.md` の Key Decisions 表に1行足す（成功基準3）。中身は次の3つ: 本家の学習単位と並べ方の調査結果（exact/approx の2リスト連結、学習は読みキーの中だけ）、選んだ比較順（段 → 頻度 → tier）、本家より学習を強く効かせた理由（D-145 の RANK-F1）。
- **D-154:** RANK-F1 の意味の読み替えを文書に反映する。D-144 のもとでは、RANK-F1 の「現行の挙動を残す」は「打ち間違いの綴りに完全一致の候補が無い場合に限り残る」という意味になる。`REQUIREMENTS.md` の RANK-F1 をこの意味に訂正する。todo `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` の「v1.2 の RANK-01 では変わらない」という誤った記述も訂正する。
  `REQUIREMENTS.md` / `PROJECT.md` は検証時の `covered_files` に入れない（v1.1 の stale の教訓。STATE.md Blockers/Concerns）。

### Claude's Discretion

- 段の比較の書き方（`tier == 0` を比べるヘルパー関数にするか、比較式に直接書くか）
- `merge_candidate` で、より低い段の候補が後から来た場合の扱い。置き換えるか、到達しない経路として `debug_assert` で固めるか。`learn_pair` は first-wins（D-32/D-33）のまま。ただし、完全一致が後から来る経路に実際に到達しうると分かった場合は、`learn_pair` の扱いを理由付きで決めて SUMMARY に残す
- 新しい E2E のファイル名と小辞書の具体的な語（D-149 の条件を満たす範囲で）

### Deferred Ideas (OUT OF SCOPE)

- 学習の単位を「入力綴り → 単語」に変えるかどうか（RANK-F1）。v1.2 の対象外であることは変わらない。D-154 で意味だけを訂正する。
- SymSpell 層（tier 1）の件数上限、tier 1 の中の並べ方の見直し（`Ato` で446件。03.1 の Deferred と v1.0 監査の D-97）。今回は触らない。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| RANK-01 | 学習の有無にかかわらず、読みが完全一致する候補があいまい一致の候補より常に上に来る | 「D-144の実装点」節・「Open Items Resolved」節1・2。full辞書での実測（`Ato`）と自作ミニ辞書（あと/もと）での実測の両方で、新しい比較順（段→頻度→tier→score）が症状を解消することをこのセッションで確認済み |
| RANK-02 | 完全一致の候補の中では、これまでどおり学習した候補が上に来る | 「D-150テスト精査」節。既存 `candidate.rs` の `sorting_by_frequency`（tier0内頻度降順）と `context.rs` の `branches_2_and_5_...` テストが、D-144後も同一tier内の頻度降順比較を変えないことを比較関数の構造から確認済み。回帰テストの追加箇所も明示した |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

`./CLAUDE.md` はSpec Kit系の自動生成テンプレートで、「Active Technologies: (001-fcitx5-sekka-impl)」「Project Structure: src/, tests/」「Code Style: 標準的な規約に従う」という汎用的な記述のみであり、本フェーズの実装方針に抵触する具体的な禁止事項・必須ツールの指定は無い。`.claude/skills/`・`.agents/skills/` は本リポジトリに存在しない（プロジェクト固有スキルなし）。実質的な制約は `.planning/config.json`（`test_command`、下記 Validation Architecture 節）と CONTEXT.md のロックされた決定（上記）である。

## Summary

本フェーズの変更点は `libsekka/src/candidate.rs::sort_candidates`（1関数）と `libsekka/src/context.rs::merge_candidate`（1関数）の2箇所に閉じている。他フェーズ（Phase 9）とも独立で、C ABI・辞書フォーマット・ユーザー辞書の記録単位も変えない。

**現状の比較順の欠陥はコード読解で確定している。** `sort_candidates`（`candidate.rs:116-127`）は `group_rank → frequency(降順) → tier(昇順) → score(降順)` の順で比較しており、`frequency` が `tier` より先に比較される（D-96、Phase 03.1 の決定）。これにより、学習済みの曖昧一致候補（tier 1/2、frequency>0）が未学習の完全一致候補（tier 0、frequency=0）を追い越す。CONTEXT.md が指示する D-144 の新順序（`group_rank → 段(tier0か否かの2値) → frequency → tier → score`）は、この2行の比較順を入れ替えるだけで実装できる（`candidate.rs:120-121` に「段」の1段を挟むだけ）。

**このセッションで full 辞書（`/tmp/pytest-of-yuta/pytest-465/full-dict0/master-dict.db`、175,789キー）に対して `inspect-candidates` を実行し、CONTEXT.md の実測前提を検証・訂正した。** `Ato` の候補456件のうち、辞書由来の完全一致（tier 0）は **6件**であり、CONTEXT.md 前提文の「10件」ではない。差の4件は `hiragana_candidate`/`katakana_candidate`/`alphabet_zenkaku_candidate`/`alphabet_hankaku_candidate` が生成する擬似候補（あと/アト/Ａｔｏ/Ato）で、これらも `tier: 0` フィールドを持つが `group_rank` が辞書由来候補（0）と異なる（1〜4）ため、D-144 の段比較には影響しない（`group_rank` が最優先で分離するため）。この訂正後も **D-145 の「元は index 6、11打鍵」という結論そのものは正しい**——`group_rank=0` の集合（辞書由来452件のみ）の中で、tier0(6件・段0)がindex 0-5、tier1(446件・段1)がindex 6以降になるため、学習済みの元（段1内で唯一frequency>0）はindex 6に来る。CONTEXT.md 前提文の「10件」という数字だけが不正確で、下流の打鍵列計算は6件ベースで正しく行われていたことが分かった（詳細は「Open Items Resolved」節2）。

**D-147 の前提（`Kado`/`Kaku` の頻度持ち越し）は full 辞書で構造的に成立することをこのセッションで確認した。** 「角」は `かく`・`かど` の両方の完全一致エントリであり（SKK-JISYO.L 直読で確認）、かつ `かく` の SymSpell（tier 1）バケットには `かど`（編集距離1）が実際にヒットする（`過度`/`過渡`/`門`/`廉`/`加登`/`下土`/`火度`/`賀戸` が `Kaku` の候補列 tier1 に現れることをこのセッションで確認）。したがって、`かど` で「角」を学習すると、`merge_candidate` の max マージにより、その学習頻度が `かく` の完全一致「角」エントリへ持ち越される経路が実在する。D-147 の対策（段を跨ぐ頻度を持ち越さない）は実際に効くバグの修正である。

**D-150 の「頻度が全て0なら並びは不変」は比較関数自体から代数的に証明できる。** 段は `tier==0` の2値関数であり、段が同じ候補どうしを分けるのは結局 `tier` 自身である。したがって全候補の `frequency` が同値（=0）のとき、旧順序（`freq(同値)→tier→score`）と新順序（`段→freq(同値)→tier→score`）は同じ最終順序を生成する（このセッションで `candidate.rs:116-127` を読んで確認済み）。マスター辞書由来の候補は常に `frequency: 0` で生成される（`libsekka/bin/sekka-dict-tool.rs:146,152` で確認済み）ため、学習が一度も起きていない既存テスト・既存E2Eの期待値は、この代数的事実により1件も変わらない。

**既存の `candidate.rs` の全8個のソート関連テストを読んだ結果、D-96「frequency > tier」を実際にassertion内で検証しているテストは1件も無い。** `a_lower_tier_wins_and_is_compared_between_frequency_and_score`（同一frequency=0でtier0がtier1に勝つ）、`with_equal_tiers_descending_score_still_applies`（同一tierでのscore降順）、`sorting_with_combined_conditions`（全候補tier=0でのfrequency降順）はいずれも「異なるtier間でfrequencyの大小が勝敗を決める」場面を検証していない（Architecture.mdの既存分析と一致、このセッションで再確認）。したがって D-144 実装後もこれら3テストの **assertion値は変更不要**——変更が必要なのは、これらのテストと `sort_candidates`/`Candidate::tier` のドキュメントコメントに残る「D-96: frequency is compared before tier」という記述（D-152 が要求する更新）だけである。新規に追加すべきは「異なるtier間でfrequencyがtierを追い越さないこと」「学習済みtier1/2が未学習tier1/2より優先されること」を明示的にpinする**新しいテスト**である（現状ゼロ件）。

**Primary recommendation:** `sort_candidates` の比較クロージャに `tier == 0` から導く1段（段）を `group_rank` の直後・`frequency` の直前に挿入する（1行変更）。`merge_candidate` に `tier` を min で畳む1行を追加する（現状は呼び出し順序により実質的に最小値になっているが、明示化して Pitfall 7 を閉じる）。既存の `candidate.rs`/`context.rs` の単体テストは assertion 変更なしで全緑のまま残り、ドキュメントコメント4箇所（`Candidate::tier`、`sort_candidates`、2つの既存テストのコメント）を D-144 に更新する。新規回帰テストは `candidate.rs` に3〜4本（RANK-01/RANK-02/D-146/D-147）、`context.rs` に1本（`Moto`→元→`Ato` のcontextレベル）、E2Eに1本（自作ミニ辞書、下記で動作確認済みの構成）を追加する。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 候補の並べ替え（比較優先順位の決定） | `libsekka`（Rust コアロジック、`candidate.rs::sort_candidates`） | — | fcitx5アドオン層（C++）はソート済みリストを表示するだけで、比較ロジックを持たない。C ABI・fcitx5-sekka側は無変更 |
| 重複候補の統合（複数辞書・複数読みキーからの同一表記の畳み込み） | `libsekka`（`context.rs::merge_candidate`） | — | 辞書アクセス層の直上、`sort_candidates`より前段の処理。ここでの频度の畳み方が RANK-01 の成立可否を左右する（D-147） |
| 学習の記録（頻度の永続化） | `libsekka`（`dictionary/user_dict.rs::record_selection`） | — | 本フェーズは記録単位（読み→単語）を変えない。frequencyフィールドの意味そのものは不変 |
| 候補ウインドウの表示・選択キー処理 | `fcitx5-sekka`（C++、`sekka.cpp`） | `libsekka`（`capi.rs`） | 本フェーズは触らない。ソート結果を受け取って表示するだけ |

## Standard Stack

本フェーズは新しい外部パッケージを導入しない。既存の `libsekka`（Rust, `Cargo.toml`）・`e2e`（Python, `pytest`）のスタックをそのまま使う。

### Core（既存・確認済み。このマシンで実際に動作するバージョンを実測した）
| Tool | Version（実測） | Purpose | Why Standard |
|------|-----------------|---------|--------------|
| cargo/rustc | 1.96.0-nightly | `libsekka`の単体テスト・`inspect-candidates`/`sekka-dict-tool`の実行 | 3層ゲートの第1層 |
| cmake/ctest | 4.1.2 | `fcitx5-sekka`のC++単体テスト（本フェーズは変更しないが3層ゲートの第2層として通す） | 既存ビルド |
| pytest | 9.0.2 | E2E（D-149の新規テスト） | 3層ゲートの第3層 |

### Alternatives Considered
本フェーズで新規に検討すべき代替ライブラリは無い（比較ロジックの並べ替えのみ、既存の`strsim`/`sled`等の依存は無変更）。

**Installation:** 不要（全て既にこの開発環境にインストール済み。上記バージョンは`--version`でこのセッション中に実測した）。

## Package Legitimacy Audit

本フェーズは新しい外部パッケージを一切導入しない（`libsekka/Cargo.toml`・`e2e/`のPython依存はいずれも変更しない）。したがってPackage Legitimacy Gateの対象パッケージは無し。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

候補生成からソートまでの現行データフロー（本フェーズは②③のみを変更する）:

```
[ユーザー入力（ローマ字）]
   │
   ▼
① build_candidate_list()  (context.rs:705-736)
   │  └─▶ lookup_dictionary(stem_romaji, stem_kana, okuri_kana, okuri_romaji)  (context.rs:930-1097)
   │        │
   │        ├─ 完全一致 (tier 0)   push → merge_candidate()  (context.rs:947-956)
   │        │                                  ★ 常にこの順で呼ばれる（このセッションでコード直読で確認）
   │        ├─ SymSpell (tier 1)   push → merge_candidate()  (context.rs:963-1059)
   │        └─ JW<1.0 (tier 2)     push → merge_candidate()  (context.rs:1061-1094)
   │
   ▼
② merge_candidate(all, seen, candidate)  (context.rs:96-113)
   │  同一 display 文字列の重複を検出したら frequency/score を max で畳む
   │  【D-147で追加】tier は min で畳む（現状は無言及＝実質 first-wins）
   │
   ▼
③ sort_candidates(candidates, mode)  (candidate.rs:116-127) ★唯一の並べ替え地点
   │  group_rank → 【D-144で追加】段(tier==0か否か) → frequency → tier → score
   │
   ▼
[候補ウインドウ / 変換直後の第1候補（fcitx5-sekka C++側、無変更）]
```

**唯一の統合点は`sort_candidates`**（`candidate.rs:117-127`の`sort_by`クロージャ）。分岐2/4/5（`lookup_dictionary`経由）のすべてがここを通る。分岐6（記号、`build_symbol_candidates`）は`sort_candidates`を呼ばない設計（D-25、`context.rs`のdocコメントで確認済み）ため、本フェーズの変更の影響を受けない。

### 現状コードの逐語引用（変更対象）

```rust
// Source: libsekka/src/candidate.rs:107-127（このセッションでRead）
/// Sorts a list of conversion candidates
///
/// Sorting follows this priority (D-07 / D-96):
/// 1. group rank (ascending) - the fixed category order for the conversion mode
/// 2. selection frequency (descending) - only effective within a group
/// 3. tier (ascending) - exact match/JW=1.0 (0) -> SymSpell (1) -> JW<1.0 (2).
///    Placing it after frequency keeps the existing behaviour where a learned
///    candidate wins inside its group (D-07/Phase 01.4)
/// 4. similarity score (descending) - only effective within one tier
pub fn sort_candidates(candidates: &mut [Candidate], mode: ConversionMode) {
    candidates.sort_by(|a, b| {
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
            .then_with(|| {
                b.score
                    .partial_cmp(&a.score)
                    .unwrap_or(std::cmp::Ordering::Equal)
            })
    });
}
```

```rust
// Source: libsekka/src/context.rs:96-113（このセッションでRead）
fn merge_candidate(
    all: &mut Vec<Candidate>,
    seen: &mut HashMap<String, usize>,
    candidate: Candidate,
) {
    if let Some(&index) = seen.get(&candidate.display) {
        let existing = &mut all[index];
        if candidate.frequency > existing.frequency {
            existing.frequency = candidate.frequency;
        }
        if candidate.score > existing.score {
            existing.score = candidate.score;
        }
        // tier は現状ここで更新されない（D-147が追加を要求する箇所）
    } else {
        seen.insert(candidate.display.clone(), all.len());
        all.push(candidate);
    }
}
```

`Candidate::tier` のドキュメントコメント（D-152 の更新対象）:
```rust
// Source: libsekka/src/candidate.rs:58-65（このセッションでRead）
/// Candidate tier (D-96, 03.1-01). 0 = exact match and JW=1.0, 1 = SymSpell
/// (distance 1), 2 = JW<1.0. Lower wins. Scores for JW<1.0 run continuously
/// from 0.94 up to just below 1.0, so placing SymSpell "after JW=1.0 and
/// before JW<1.0" cannot be expressed by a single score value and needs its
/// own field. Generated candidates (hiragana, katakana, full-width and
/// half-width alphabet) are always `0`, since `group_rank` already separates
/// them from dictionary candidates.
pub tier: u8,
```
この最後の1文（生成候補も `tier: 0`）が、まさに「Open Items Resolved」節2で訂正した「10件/6件」の食い違いの根拠——生成候補は `tier` フィールドこそ0だが `group_rank` で辞書候補と別グループに分離されるため、段比較には登場しない。

### Pattern 1: 「段」の実装（D-144、Claude's Discretionの一部）
**What:** `tier == 0` を真偽値に変換し、`group_rank`の直後・`frequency`の直前に比較段として挿入する。
**When to use:** `sort_candidates`の比較クロージャ内。
**Example:**
```rust
// 実装案（ヘルパー関数を使う場合）
fn tier_group(tier: u8) -> u8 {
    if tier == 0 { 0 } else { 1 }
}

pub fn sort_candidates(candidates: &mut [Candidate], mode: ConversionMode) {
    candidates.sort_by(|a, b| {
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| tier_group(a.tier).cmp(&tier_group(b.tier))) // ← D-144で追加
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
            .then_with(|| {
                b.score.partial_cmp(&a.score).unwrap_or(std::cmp::Ordering::Equal)
            })
    });
}
```
ヘルパー関数化するか `(a.tier != 0).cmp(&(b.tier != 0))` のようにインライン化するかは Claude's Discretion（CONTEXT.md）。`bool`の`Ord`実装（`false < true`）を使えば `tier==0` を直接比較値にできる。

### Pattern 2: `merge_candidate`のtier min畳み（D-147）
**What:** 重複マージ時に `tier` も他フィールドと同様、既存より小さい値が来たら更新する。
**When to use:** `merge_candidate`のマージ分岐内。
**Example:**
```rust
fn merge_candidate(
    all: &mut Vec<Candidate>,
    seen: &mut HashMap<String, usize>,
    candidate: Candidate,
) {
    if let Some(&index) = seen.get(&candidate.display) {
        let existing = &mut all[index];
        if candidate.frequency > existing.frequency {
            existing.frequency = candidate.frequency;
        }
        if candidate.score > existing.score {
            existing.score = candidate.score;
        }
        if candidate.tier < existing.tier {           // ← D-147で追加
            existing.tier = candidate.tier;
        }
    } else {
        seen.insert(candidate.display.clone(), all.len());
        all.push(candidate);
    }
}
```
このセッションで確認した呼び出し順序保証（下記 Open Items Resolved 節4）により、現状この分岐に実際に入ることは無い（tier0が常に先に挿入されるため、後続のtier1/2候補が来ても`candidate.tier(1か2) < existing.tier(0)`は決して真にならない）。したがって明示化は**防御的な実装**であり、`debug_assert!(candidate.tier >= existing.tier, "呼び出し順序が変わり、より高いtierの候補が先に挿入された")`という代替も選べる（Claude's Discretion）。CONTEXT.mdは「置き換えるか、到達しない経路としてdebug_assertで固めるか」を選択肢として残しており、本研究はどちらも正当化できる根拠（呼び出し順序が現状保証されていること）を確認した。

### Recommended Project Structure
```
libsekka/
├── src/
│   ├── candidate.rs   # sort_candidates（D-144）、Candidate::tierのdocコメント（D-152）、新規テスト3〜4本
│   └── context.rs     # merge_candidate（D-147）、docコメント（D-152）、新規contextレベルテスト1本
e2e/
├── fixtures/
│   └── ato-moto-dict.skk   # 新規（D-149、命名はClaude's Discretion）
└── test_candidate_ranking.py  # 新規（ファイル名はClaude's Discretion）、または既存test_learning_persistence.pyへの追記
```

### Anti-Patterns to Avoid
- **`Candidate`構造体にフィールドを追加して「段」を持たせる:** CONTEXT.mdのD-144が明示的に禁止（`tier`から導出するだけで足りる、C ABIの`Candidate`構造体を変えない）。
- **`sorting_with_combined_conditions`等の既存テストのassertion値を「D-96だから」という理由だけで変更する:** このセッションの分析により、これら3テストは実際には異なるtier間の頻度比較を検証していないため、assertion値の変更は不要。コメントだけ更新する（変更してしまうと「何を検証しているテストか」が余計にわかりにくくなる）。
- **`merge_candidate`のtier min畳みを、呼び出し順序保証への言及なしに追加する:** 呼び出し順序（tier0→1→2）が既にこの保証を実質的に与えているため、テストで「呼び出し順が崩れた場合」を明示的にカバーしないと、この防御コードが一生実行されないまま放置される（Pitfall参照）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 候補の全件手動並べ替え確認 | 候補列を毎回目視で数える独自スクリプト | `libsekka/examples/inspect-candidates.rs`（既存、tier・score・frequency付きで全候補を出力） | D-89(2)/(3)の実践として既に用意されている。本研究でもこれを使って測定した |
| E2Eでの学習操作（選択→確定→再確認） | 新しいキー送信ヘルパー | `e2e/test_learning_persistence.py`の`_学習を1回記録する`/`_第1候補を読む`（既存関数、行90-138付近） | 既にCtrl-J送信・候補列読み取り・カーソル移動・確定・コミット確認のロジックが実装済み。D-149はこのパターンを再利用するだけで書ける |
| SKK辞書→sled DB変換 | 新しい変換コード | `sekka-dict-tool convert`（既存バイナリ） + `e2e/conftest.py`の`learning_dict_db`と同型のフィクスチャ | 既存の`mini_dict_db`/`learning_dict_db`パターンに倣うだけで、D-149の新規辞書フィクスチャが書ける |

**Key insight:** 本フェーズは新規ロジックの追加ではなく既存比較関数の優先順位入れ替えである。測定・E2E操作・辞書変換のいずれも既存のツール/ヘルパーを再利用すれば十分で、新しく作るべきものは「あと/もとだけのミニ辞書ファイル」と「新しい比較順・マージ規則そのもの」だけである。

## Common Pitfalls

### Pitfall 1: `sorting_with_combined_conditions`等の既存テストコメントをD-144の実装後も放置する
**What goes wrong:** `candidate.rs:722`「D-96: tier is compared after frequency and before score」、`candidate.rs:753`「confirming D-96 did not change existing behaviour」という既存コメントが、D-144実装後も嘘の記述として残る。
**Why it happens:** これら3テスト（`a_lower_tier_wins_and_is_compared_between_frequency_and_score`/`with_equal_tiers_descending_score_still_applies`/`sorting_with_combined_conditions`）はassertion値を変更する必要が無い（このセッションで確認済み。異なるtier間の頻度比較を検証していないため）ため、実装者が「テストが緑のまま＝ここは触らなくてよい」と判断してコメント更新を見落としやすい。
**How to avoid:** D-152のタスクとして、assertion値の変更有無に関わらず、これら3テストのコメントとdocコメント4箇所（`Candidate::tier`、`sort_candidates`関数doc、上記2テストのインラインコメント）を機械的にチェックリスト化し、全て更新する。
**Warning signs:** `git diff`で`candidate.rs`のテスト部分に変更が無いのに、`sort_candidates`本体だけ変更されている。

### Pitfall 2: `merge_candidate`のtier min畳みを追加しても、呼び出し順序が将来変わったときの検知テストが無い
**What goes wrong:** 現状は`lookup_dictionary`内の呼び出し順序（tier0→1→2、`context.rs:947-1094`で確認済み）がtierの実質的な最小値化を保証しているが、これは**呼び出し順序への暗黙の依存**である。将来誰かが呼び出し順序を変えても、`merge_candidate`が明示的にtierを更新していなければ気付かれない。
**Why it happens:** D-147の対策（min畳み）を実装しても、「呼び出し順序が保証されているので実際には発火しない分岐」であるがゆえに、テストカバレッジの動機が薄くなりやすい。
**How to avoid:** `merge_candidate`の単体テストに、「低いtierの候補が後から来た場合にtierが更新される（または`debug_assert`で検知される）」ケースを明示的に追加する（Mock辞書ではなく`merge_candidate`を直接呼ぶ形の小さな単体テストが最短）。
**Warning signs:** `merge_candidate`のテストに`tier`フィールドの検証が一つも無い。

### Pitfall 3: 段の比較を`tier`の値そのもの（0/1/2の3値比較）で行ってしまう
**What goes wrong:** D-144は「tier0 か否かの2値」を要求している（tier1とtier2は同じ段）。実装時に誤って`a.tier.cmp(&b.tier)`（3値比較）をそのまま段の位置に挿入すると、D-146（学習したtier2がtier1より優先される）が成立しなくなる——3値比較だとtier1は常にtier2より先になり、tier2側の学習頻度が段の中で先頭に来られない。
**Why it happens:** 既存コードに`a.tier.cmp(&b.tier)`という3値比較の式が既にある（4番目の比較段として）ため、コピー&ペーストで2番目の段にも同じ式を使ってしまいやすい。
**How to avoid:** 段の比較は必ず`(a.tier != 0)`のような2値に変換してから比較する（Pattern 1参照）。D-146用の回帰テスト（学習済みtier2 vs 未学習tier1）を先に書き、3値比較のバグを検出できるようにする。
**Warning signs:** D-146用のテストが赤くなる、または実装時に段の比較式に`u8`の`.cmp()`をそのまま使っている。

### Pitfall 4: E2Eの新規ミニ辞書で、もと自体の第1候補が既に元になってしまう並びにする
**What goes wrong:** CONTEXT.md D-149は「もと は学習前の第1候補が元にならない並びにする」ことを明示的に要求している。これを満たさないと、学習によって第1候補が変わったことを観測できず、テストが「何もしなくても最初から元が来る」だけの無意味な確認になる。
**How to avoid:** このセッションで実際に`もと /基/元/`（元を2番目）という辞書を作り、`sekka-dict-tool convert`→`inspect-candidates`で確認済み——学習前は`Moto`の第1候補が`基`になる（下記 Open Items Resolved 節5）。この並び（辞書側で元を先頭に置かない）をそのまま採用すればよい。
**Warning signs:** 学習操作をスキップしても`Moto`の第1候補が既に`元`になっている。

## Code Examples

### D-144実装後に期待される候補順序（このセッションで自作ミニ辞書に対し実測、後述）
```
$ cargo run --release --example inspect-candidates -- <mini-dict> Ato Moto
=== input: Ato ===
commit display: 後
0	0	1	0	後
1	0	1	0	跡
2	1	1	0	基
3	1	1	0	元
...
=== input: Moto ===
commit display: 基
0	0	1	0	基
1	0	1	0	元
2	1	1	0	後
3	1	1	0	跡
...
```
（学習前。列は左から rank / tier / score / frequency / display。「Source: このセッションで`cargo run --release --example inspect-candidates`を実行して得た生の出力」を転記）
`もと`を学習して`元`のfrequencyが1になった場合、D-144の新順序では`Ato`の候補は「後(tier0,freq0)、跡(tier0,freq0)、元(tier1,freq1)、基(tier1,freq0)」の順になり、第1候補は変わらず`後`のままになる（RANK-01が要求する挙動）。

### 学習操作のE2Eパターン（既存`test_learning_persistence.py`から抜粋、D-149がそのまま再利用できる型）
```python
# Source: e2e/test_learning_persistence.py:70-119（このセッションでRead、逐語引用）
def _学習を1回記録する(conn, addr, queue, romaji: str, 語: str) -> None:
    assert all(send_text(conn, addr, romaji)), f"{romaji} の全キーが handled=True であるべき"
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    sig = drain_until(conn, queue, "UpdateClientSideUI")
    candidates, cursor = candidates_from_client_side_ui(sig)
    queue.clear()

    assert 語 in candidates, f"{語} が候補列に無い: {candidates}"
    target_index = candidates.index(語)

    steps = 0
    while cursor != target_index and steps <= len(candidates):
        assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
        sig = drain_until(conn, queue, "UpdateClientSideUI")
        candidates, cursor = candidates_from_client_side_ui(sig)
        queue.clear()
        steps += 1
    assert cursor == target_index, (...)

    assert process_key(conn, addr, KEYSYM["Return"], state=0) is True
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEYSYM["Escape"], state=0) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["CommitString"][-1].body == (語,), (...)
    queue.clear()
```
D-149の新規E2Eは、この関数を`もと`/`元`に対して1回呼び、続けて`_第1候補を読む(conn, addr, queue, "Ato")`で`後`が返ることを確認する形で書ける（呼び出しシグネチャは既存のまま流用可能。ヘルパー自体は`e2e/test_learning_persistence.py`内にあるため、新規テストファイルでは`from test_learning_persistence import _学習を1回記録する, _第1候補を読む`するか、同型の関数を新規ファイルにコピーする。既存ファイルを変更しない前提（D-149）なのでコピーが安全）。

## State of the Art

本フェーズは外部技術の変遷とは無関係な内部リファクタリングである。唯一の「変遷」は本プロジェクト自身の決定履歴——D-96（Phase 03.1、frequencyをtierより先に比較）をD-144（本フェーズ、段をfrequencyより先に比較）が置き換える、という自己参照的な変遷のみ。

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| `group_rank → frequency → tier → score`（D-96、Phase 03.1で導入） | `group_rank → 段(tier0か否か) → frequency → tier → score`（D-144、本フェーズ） | 本フェーズ | 学習済みの曖昧一致候補が未学習の完全一致候補を追い越さなくなる（RANK-01）。完全一致内・段内の学習優先は維持（RANK-02/D-145） |

**Deprecated/outdated:** D-96のコメント本体（`candidate.rs:108-115`のdocコメント）は本フェーズでD-144の記述に置き換わるが、履歴として「D-96をD-144が置き換えた」という一文を残す（D-152）。

## Open Items Resolved（オーケストレーターが research に委任した5項目の測定・検証結果）

### 1. D-147測定: `Kado`→角 の頻度持ち越しは full 辞書で実際に起きる経路が存在する

`cargo run --release --example inspect-candidates -- /tmp/pytest-of-yuta/pytest-465/full-dict0/master-dict.db Kaku Kado` をこのセッションで実行した（full辞書は既存の`e2e`実行が残した一時fixtureをそのまま使用、再ビルド不要だった）。

- `Kado`（かど）の完全一致（tier0）候補: `角`が先頭（index 0）。SKK-JISYO.L原文を直接確認: `かど /角/過度/門;笑う-/廉;盗みの-/過渡/加登/下土/火度/賀戸/柧/…` [VERIFIED: `/nix/store/0bx82znf8lkz7r7ryg1ixh7plhli69l2-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`、このセッションでEUC-JP→UTF-8変換して直読]
- `Kaku`（かく）の完全一致（tier0）候補にも`角`が含まれる（index 3、`0	0	1	0	核` `1	0	1	0	格` に続き `3	0	1	0	角`）。SKK-JISYO.L原文: `かく /核/格;rank/各;each/角/画/確/…` [VERIFIED: 同ファイル、このセッションで直読]。つまり「角」は`かく`と`かど`の**両方**の辞書見出しに存在する。
- `Kaku`のtier1（SymSpell）候補列に、`かど`にしか無い語（`過度`/`過渡`/`門`/`廉`/`加登`/`下土`/`火度`/`賀戸`）が実際に現れる（`inspect-candidates`の生出力、rank 386-395付近）[VERIFIED: このセッションで`cargo run --release --example inspect-candidates`を実行して確認]。これは`かど`が`かく`からの編集距離1のSymSpellヒットとして実際に検出されていることの直接証拠である（`かく`と`かど`はいずれも2文字で末尾1文字だけ異なるため、`symspell::delete_variants`が共有する削除バリアント経由でpath 4がヒットする）。

**結論:** `かど`で「角」を学習すると、`かく`の完全一致「角」エントリと同じ`display`文字列を持つtier1候補（`かど`由来）が`merge_candidate`で畳み込まれる際、現在の実装（frequencyをmaxで畳む、tierを更新しない）により学習頻度が完全一致側へ持ち越される。D-147の前提は**構造的に成立する経路が実在する**（HIGH confidence、このセッションの直接測定）。D-147の対策（段を跨ぐ頻度を持ち越さない）は実際に効くバグ修正である。

### 2. D-145キー入力トレース検証: 「元はindex 6、11打鍵」は正しい。ただし前提文の「10件」は不正確

`Ato`をfull辞書に対して測定した結果（このセッションで実測、生出力から抜粋）:
```
=== input: Ato ===
commit display: 後
candidates: 456
0	0	1	0	後
1	0	1	0	跡
...
348	1	1	0	元    ← 0-indexedでrank348、tier1、学習前frequency0
...
452	0	1	0	あと
453	0	1	0	アト
454	0	1	0	Ａｔｏ
455	0	1	0	Ato
```
tierごとの内訳を`tier`列だけで集計すると`tier==0`が10件・`tier==1`が446件（CONTEXT.mdの前提文と一致）。しかし**この10件には辞書由来の完全一致6件に加え、末尾4件（あと/アト/Ａｔｏ/Ato）という生成された擬似候補が混入している**——これらは`hiragana_candidate`/`katakana_candidate`/`alphabet_zenkaku_candidate`/`alphabet_hankaku_candidate`が返す候補で、いずれも`tier: 0`フィールドを持つ（`candidate.rs:167-226`で確認済み）が、`kind`が`Hiragana`/`Katakana`/`AlphabetZenkaku`/`AlphabetHankaku`であり、`KanjiConvert`モードでの`group_rank`（`candidate.rs:95-103`）はこれらを1〜4に割り当てる（辞書由来の`Kanji`/`KanjiWithOkuri`は0）。`sort_candidates`は`group_rank`を最優先で比較するため、この4件は常に辞書由来452件（tier0の6件＋tier1の446件）より後ろに来て、段（tier0か否か）の比較には一切関与しない。

除外して集計すると：辞書由来の完全一致（tier0）= **6件**、SymSpell（tier1）= 446件、合計452件、+生成4件=456件（このセッションで`awk`により再集計して確認済み）。

`Ato`の入力モードは大文字始まり・残り小文字のため`ConversionMode::KanjiConvert`になる [VERIFIED: `libsekka/src/conversion.rs:80`、このセッションで直読、`(true, None) => (ConversionMode::KanjiConvert, None),`]。したがって、group_rank=0（辞書由来）の452件の中で、D-144の段比較により: 段0（tier0、6件、indices 0-5）→ 段1（tier1+tier2、446件、indices 6-451）の順になる。学習後（`もと`→`元`を1回選択・確定すると`record_selection`が`entry.frequency += 1`または新規`with_frequency(1)`で頻度1にする [VERIFIED: `libsekka/src/dictionary/user_dict.rs:189,195`、このセッションで直読]）、段1の中でfrequency=1の`元`が唯一の最頻出候補になり、段1の先頭（index 6）に来る。

**結論:** D-145の「元はindex 6、11打鍵」という記述は**そのまま正しい**（6件の完全一致を基準にすれば計算が合う）。訂正すべきはCONTEXT.md「前提」段落の**説明文**（「完全一致（tier 0）は10件」は生成候補4件を含んだ生の`tier`列カウントであり、段比較に関与する実質的な完全一致件数は6件）のみである。D-153（PROJECT.md Key Decisions追記）またはD-152（コード内docコメント）で言及する場合は「辞書由来の完全一致6件＋生成擬似候補4件（別group、段比較に無関係）」と明記するのが正確（Assumptions LogのA1参照）。

### 3. D-150テスト精査: cargo testのassertion変更は不要、ドキュメントコメント4箇所のみ更新が必要

`candidate.rs`の全ソート関連テスト8個をこのセッションで読んだ結果:

| テスト | 場所 | シナリオ | D-144後のassertion | 備考 |
|---|---|---|---|---|
| `sorting_by_frequency` | `candidate.rs:444-480` | 全candidate `tier:0`、frequency違い | **不変**（全て段0、frequency降順は元々の順序と同じ） | — |
| `sorting_by_score` | `candidate.rs:483-520` | 全candidate `tier:0`、frequency:0、score違い | **不変** | — |
| `group_order_in_the_uppercase_mode` | `candidate.rs:523-593` | 全candidate `tier:0`、kind違い | **不変**（group_rankのみ検証） | — |
| `group_order_in_the_all_lowercase_mode` | `candidate.rs:596-665` | 同上 | **不変** | — |
| `frequency_never_crosses_groups` | `candidate.rs:668-718` | 全candidate `tier:0`、group違い | **不変** | — |
| `a_lower_tier_wins_and_is_compared_between_frequency_and_score` | `candidate.rs:721-748` | tier0(freq0,score0.5) vs tier1(freq0,score1.0) | **不変**（同一frequency=0のため、旧順序でも新順序でも段0が勝つ結果は同じ） | **コメント更新対象**（722行目の「D-96: tier is compared after frequency and before score」はD-144後は不正確） |
| `with_equal_tiers_descending_score_still_applies` | `candidate.rs:751-777` | tier1同士、score違い | **不変**（同一tierなので段も同一） | **コメント更新対象**（753行目「confirming D-96 did not change existing behaviour」） |
| `sorting_with_combined_conditions` | `candidate.rs:780-817` | 全candidate `tier:0`、frequency/score違い | **不変**（全て段0） | Pitfallsが変更対象として名指ししていたが、実際には全候補tier0のため対象外と判明 |

**重要な発見（このセッションで確認、Architecture.mdの既存分析と一致）:** 上記8テストの中に、「異なるtier間でfrequencyの大小がsort_candidatesの最終順序を左右する」ことを明示的にpinしたテストは**ゼロ**。つまりD-144実装によって`cargo test`のassertion値を書き換える必要のあるテストは無い。

`context.rs`の学習関連テスト（`branches_2_and_5_...`、`branch_6_...`、`deduplication_keeps_the_higher_frequency_and_score`）もこのセッションで読んだ——いずれも`MockDictionary`の完全一致（tier0）のみを使うシナリオで、fuzzy tier（1/2）を経由しない。したがって**これらも不変**。

`e2e/test_fuzzy_search.py`はD-96の名前をコメントで参照する（18行目、183-197行目、230-246行目）が、これらはいずれも学習（frequency>0）を伴わないテスト——D-150の代数的証明（Summary節）により、学習が無ければD-144は現行と同じ順序を生成するため、**これらのテストのアサーションも不変**。コメント中の「D-96」という参照は歴史的事実としては正しいままなので、更新は必須ではないが、D-152のスコープを広げる余地として言及しておく（任意）。

**必須の更新対象（D-152）:** ①`Candidate::tier`のdocコメント（`candidate.rs:58-65`）、②`sort_candidates`のdocコメント（`candidate.rs:107-115`）、③`a_lower_tier_wins_and_is_compared_between_frequency_and_score`のインラインコメント（`candidate.rs:722-724`）、④`with_equal_tiers_descending_score_still_applies`のインラインコメント（`candidate.rs:753`）。全て「D-96をD-144が置き換えた」という履歴を残す形にする（CONTEXT.mdの要求通り）。

**新規に追加すべき回帰テスト（既存に無いもの）:** (a) 異なるtier間でfrequencyがtierを追い越さないことをpinするテスト（tier1にfrequency>0、tier0にfrequency=0を与え、tier0が勝つことを確認——現状の`a_lower_tier_wins_and_is_compared_between_frequency_and_score`はfrequencyが同値なので、この新規テストが必要）、(b) D-146（学習済みtier2が未学習tier1に勝つ）のテスト、(c) `merge_candidate`のtier min畳みのテスト（Pitfall 2参照）、(d) contextレベルの`Moto`→元→`Ato`→後 テスト（D-148が要求）。

### 4. `merge_candidate`呼び出し順序: 全呼び出し経路でtier0→1→2の順が保証されている

`merge_candidate`の呼び出し箇所は`context.rs`内に4箇所のみ（このセッションで`grep`と直読で確認）:

| # | 場所 | tier | 呼び出し元 |
|---|---|---|---|
| 1 | `context.rs:864` | 0のみ | `lookup_dictionary_exact`（単一tier、分岐6専用。分岐2/5は継続してtier1/2も呼ぶ） |
| 2 | `context.rs:955` | 0 | `lookup_dictionary`内、完全一致（947-956行目、最初に実行） |
| 3 | `context.rs:1054` | 1 | `lookup_dictionary`内、SymSpell（963-1059行目、2番目に実行） |
| 4 | `context.rs:1089` | 2 | `lookup_dictionary`内、JW<1.0（1061-1094行目、3番目に実行、かつ`okuri_romaji`が空でない場合は958-961行目で早期returnするため到達しない） |

`lookup_dictionary`関数本体（`context.rs:930-1097`）を通しで読んだ結果、947行目（完全一致）→963行目（SymSpell）→1061行目（JW）の順にコードが**逐次実行**されており、条件分岐で順序が入れ替わる経路は存在しない。この関数は分岐2（`CaseBased`）・分岐5（`HiraganaConvertible`）・分岐4（`build_number_prefixed_candidates`、`context.rs`内で`lookup_dictionary`を呼ぶ）の**全呼び出し元で共通**であり、呼び出し元によって内部の順序が変わることはない。分岐6（`build_symbol_candidates`）は`lookup_dictionary_exact`のみを呼び、tier0単独のため順序保証の対象外（複数tierをまたぐマージが発生しない）。

**結論:** 現在のコードベースには、より低いtierの候補が高いtierの候補より後に`merge_candidate`へ渡される経路は存在しない（HIGH confidence、全4呼び出し箇所を直読して確認）。したがってD-147の「tierをminで畳む」処理を追加しても、現状のテストではこの分岐は実行されない——Pattern 2で述べた`debug_assert`案が実装のシンプルさの観点では妥当だが、CONTEXT.mdは明示的な畳み込みも許容している（Claude's Discretion）。

### 5. D-149 E2Eフィクスチャ: `あと /後/跡/` + `もと /基/元/` の構成で症状を再現できることを実測確認済み

このセッションで以下の手順を実行した:
1. `あと /後/跡/`\n`もと /基/元/` という2行のSKK形式辞書を作成（UTF-8、既存の`e2e/fixtures/learning-dict.skk`と同じ形式 [VERIFIED: `file`コマンドで両ファイルとも"Unicode text, UTF-8 text"と確認]）。
2. `sekka-dict-tool convert`で変換（`cargo build --release --bin sekka-dict-tool`済みのバイナリを使用）。
3. `inspect-candidates`で`Ato`/`Moto`を測定（学習なし、生の出力）:
```
=== input: Ato ===
commit display: 後
candidates: 8
0	0	1	0	後
1	0	1	0	跡
2	1	1	0	基
3	1	1	0	元
4	0	1	0	あと
5	0	1	0	アト
6	0	1	0	Ａｔｏ
7	0	1	0	Ato
=== input: Moto ===
commit display: 基
candidates: 8
0	0	1	0	基
1	0	1	0	元
2	1	1	0	後
3	1	1	0	跡
4	0	1	0	もと
5	0	1	0	モト
6	0	1	0	Ｍｏｔｏ
7	0	1	0	Moto
```
[VERIFIED: このセッションで`cargo run --release --example inspect-candidates`を実行して得た生の出力、逐語引用]

このデータから次を確認した:
- `Moto`の学習前の第1候補は`基`であり、`元`ではない（D-149の要求「もとは学習前の第1候補が元にならない並びにする」を満たす）。
- `Ato`のtier1（SymSpell）に`基`/`元`（`もと`由来、編集距離1）が実際に現れ、`Moto`のtier1に`後`/`跡`（`あと`由来）が実際に現れる——つまりこの2エントリだけの辞書でも、`あと`↔`もと`間のSymSpellファジーマッチが両方向で機能し、症状（tier1候補への学習が完全一致を追い越す経路）を再現できる。
- `もと`を学習して`元`のfrequencyが1になったと仮定すると、旧順序（D-96）では`Ato`の第1候補が`元`（frequency1が最優先）に化ける一方、新順序（D-144）では段0（後/跡）が段1（基/元）より先に来るため第1候補は`後`のまま——このミニ辞書1本で成功基準1・2の両方を確認できる。

**結論:** CONTEXT.mdが提示した辞書内容（`あと /後/跡/`、`もと /基/元/`）は**そのまま使用可能**で、症状の再現と修正確認の両方に十分（HIGH confidence、このセッションで実際に構築・測定）。D-149のE2Eは、`e2e/test_learning_persistence.py`の`_学習を1回記録する`/`_第1候補を読む`パターンをそのまま再利用し、`もと`→`元`を学習後に`Ato`の第1候補が`後`であることと、`Moto`の第1候補が`元`であることを確認する形で書ける。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | CONTEXT.mdの「完全一致（tier 0）は10件」という前提文は、実際には辞書由来の完全一致6件＋生成擬似候補4件の合算であり、段比較（D-144）に関与するのは6件だけである、という訂正はこのセッションの直接測定に基づくが、CONTEXT.md自体を書き換える権限は本エージェントに無い（research-onlyの制約）。プランナー/次工程がこの訂正を反映せず「10件」を前提に別の設計判断をする可能性が残る | 「Open Items Resolved」節2 | 実害は無い（D-145の結論値「index 6、11打鍵」自体は正しいと確認済み）。念のためD-153（PROJECT.md追記）作成時にこの訂正を一言添えるとよい |
| A2 | `merge_candidate`の呼び出し順序保証（tier0→1→2）が将来のコード変更でも維持され続けるという前提は、現在のコードスナップショット（このセッションで読んだ`context.rs`）に基づく。将来`lookup_dictionary`が並列化・再構成された場合にこの保証が崩れる可能性は評価していない | 「Open Items Resolved」節4 / Pitfall 2 | D-147のtier min畳みを明示的に実装しておけば、呼び出し順序が将来崩れても正しい結果を保つ（この点がまさにmin畳みを「防御的実装」として推奨する理由）。debug_assert案を選ぶ場合は、順序が崩れた際に即座にpanicで検知できるため、リスクは低い |

**残りの主張について:** 本フェーズの他の主張（比較関数の構造、テスト精査結果、full辞書/自作ミニ辞書での実測値）はいずれもこのセッションでのコード直読または実際のツール実行に基づく`[VERIFIED]`であり、`[ASSUMED]`に留まるものは上記2件のみ。

## Open Questions (RESOLVED)

本フェーズに関する主要な調査項目はいずれも上記「Open Items Resolved」節で解消済み。プランナーへの追加確認事項は無い。

1. **段の実装方法（ヘルパー関数 vs インライン）**
   - What we know: どちらでも同じ結果になる（Pattern 1参照）
   - What's unclear: プロジェクトの既存コードスタイル上どちらが好まれるか
   - Recommendation: CONTEXT.mdがClaude's Discretionとして明示しているため、プランナー/実装者が既存コードとの一貫性で決めてよい。既存の`group_rank`が独立したヘルパー関数であることに倣い、`tier_group`のような小さなヘルパー関数にするのが一貫性の観点でわずかに優れる

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo/rustc | `libsekka`単体テスト・`inspect-candidates`・`sekka-dict-tool` | ✓ | 1.96.0-nightly（このセッションで実測） | — |
| cmake/ctest | `fcitx5-sekka`単体テスト（3層ゲート第2層、本フェーズは無変更だが通す） | ✓ | 4.1.2（このセッションで実測） | — |
| pytest | E2E（D-149新規テスト、3層ゲート第3層） | ✓ | 9.0.2（このセッションで実測） | — |
| dbus-daemon | 隔離E2Eセッションバス | ✓（既存E2Eが依存済み） | — | — |
| full辞書（SKK-JISYO.L由来master-dict.db） | Open Items Resolved節1・2の測定に使用 | ✓（`/tmp/pytest-of-yuta/pytest-465/full-dict0/master-dict.db`が既存e2e実行の残存物として利用可能） | — | 無ければ`e2e/conftest.py`の`fulldict_db`フィクスチャ相当の手順（`sekka-dict-tool convert`）で再生成可能（このセッションでも同型の変換を実行済み） |

**Missing dependencies with no fallback:** なし。全依存関係がこのセッションで実行確認済み。
**Missing dependencies with fallback:** full辞書のみ（既存の一時fixtureが無い場合の再生成手順は上記の通り確立済み）。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | cargo test（Rust、`libsekka`）。CTest/GoogleTest（C++、`fcitx5-sekka`、本フェーズは変更なし）。pytest（E2E、`e2e/pytest.ini`） |
| Config file | `libsekka/Cargo.toml`（変更不要）。`e2e/pytest.ini`（`testpaths = .`、新規`test_*.py`は自動発見、変更不要） |
| Quick run command | `(cd libsekka && cargo test candidate::)` （`sort_candidates`/`merge_candidate`関連のみ）、または `(cd e2e && pytest -k ato_moto)`（D-149の新規E2Eのみ、ファイル名確定後に置換） |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json` `workflow.test_command`、変更不要） |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| RANK-01 | 未学習の完全一致が学習済みの曖昧候補より常に上に来る（tier間） | unit | `(cd libsekka && cargo test candidate::tests::a_learned_fuzzy_candidate_never_outranks_an_unlearned_exact_match)`（新規、テスト名はプランナーが確定） | ❌ Wave 0（新規テスト） |
| RANK-01 | D-146: 学習済みtier2が未学習tier1より上に来る | unit | `(cd libsekka && cargo test candidate::tests::)`（新規テスト名、上記に追加） | ❌ Wave 0（新規テスト） |
| RANK-01 | D-147: `merge_candidate`が段を跨ぐ頻度を持ち越さない、tierをminで畳む | unit | `(cd libsekka && cargo test context::tests::)`（新規テスト名） | ❌ Wave 0（新規テスト） |
| RANK-01/RANK-02 | contextレベル: `Moto`→元学習後の`Ato`第1候補=後、`Moto`第1候補=元 | unit | `(cd libsekka && cargo test context::tests::)`（新規テスト名、D-148） | ❌ Wave 0（新規テスト） |
| RANK-01/RANK-02 | E2E: 隔離fcitx5でのMoto→元学習→Ato→後確認 | e2e | `(cd e2e && pytest -k <新規テストファイル名>)`（D-149） | ❌ Wave 0（`e2e/fixtures/*.skk`新規＋新規`test_*.py`） |
| RANK-02 | 既存の完全一致内学習優先が退行しない（回帰） | unit | `(cd libsekka && cargo test)`（既存の`sorting_by_frequency`等がそのまま緑） | ✅（既存、assertion変更不要と確認済み） |
| — | 3層ゲート全緑（成功基準4） | other | `.planning/config.json` `workflow.test_command`をそのまま実行 | ✅（既存） |

### Sampling Rate
- **Per task commit:** `(cd libsekka && cargo test)`（`candidate.rs`/`context.rs`変更のたびに毎回。ビルドが速く既存3層のうち最も高頻度で回せる）
- **Per wave merge:** `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `libsekka/src/candidate.rs`に新規回帰テスト3〜4本（RANK-01のtier間逆転防止、D-146のtier2優先、既存3テストのコメント更新）
- [ ] `libsekka/src/context.rs`に新規回帰テスト1〜2本（`merge_candidate`のtier min畳み、`Moto`→元→`Ato`のcontextレベル確認）
- [ ] `e2e/fixtures/`に新規ミニ辞書ファイル（`あと /後/跡/`、`もと /基/元/`、このセッションで動作確認済みの内容をそのまま使用可能）
- [ ] `e2e/`に新規テストファイル（D-149、既存`test_learning_persistence.py`のヘルパーパターンを再利用）

*(既存の3層テストゲート自体はWave 0で新設不要。新規テストはPattern適用後、既存の`test_command`にそのまま載る)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | デスクトップIME、認証機構なし |
| V3 Session Management | no | 該当なし |
| V4 Access Control | no | 該当なし |
| V5 Input Validation | no（本フェーズは既存の入力パーサ・辞書ローダーを変更しない。候補の並べ替えロジックのみ） | 該当なし |
| V6 Cryptography | no | 該当なし |

### Known Threat Patterns for this stack

本フェーズはネットワーク非依存・ローカル処理のみのソート比較関数の変更であり、新たな脅威面は生じない。強いて挙げるなら以下（PITFALLS.md Pitfall 7の技術的側面、セキュリティというよりは正当性の問題として記録）。

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| `merge_candidate`のtier畳み忘れによる、意図しない候補の順位昇格（読みを跨いだ学習の漏出） | Tampering相当ではないが、Information Disclosure的に「意図しない読みの学習結果が別の読みの変換結果に影響する」という設計上の漏出 | D-147のtier min畳み＋新規回帰テスト（Pitfall 2） |

本フェーズはユーザーの入力データ（学習履歴）の扱いを変えないため、既存のユーザー辞書のセキュリティ特性（ローカルファイル、暗号化なし、v1.0以来の既定）に変更は無い。

## Sources

### Primary (HIGH confidence — このセッションで直接確認)
- `libsekka/src/candidate.rs`（全体、特に1-160行目の`Candidate`構造体・`sort_candidates`・`build_candidates`、412-1017行目の全テスト） — このセッションでRead
- `libsekka/src/context.rs`（1-160行目の`merge_candidate`関連、700-1110行目の`build_candidate_list`/`lookup_dictionary`/`lookup_dictionary_exact`、2080-3330行目の学習関連テスト群） — このセッションでRead
- `libsekka/src/conversion.rs`（`classify_input_shape`/`analyze_input`、`ConversionMode`判定） — このセッションでRead
- `libsekka/src/dictionary/mod.rs`（`DictEntry`構造体、frequencyフィールドの意味） — このセッションでRead
- `libsekka/src/dictionary/user_dict.rs:160-220`（`record_selection`のfrequency増分ロジック） — このセッションでRead
- `libsekka/bin/sekka-dict-tool.rs:139-152`（SKK辞書変換時にfrequencyが常に0であることの確認） — このセッションでRead
- `libsekka/examples/inspect-candidates.rs`（全体） — このセッションでRead、かつ実際に実行（full辞書・自作ミニ辞書の両方）
- `e2e/conftest.py`（`fulldict_db`/`learning_dict_db`フィクスチャ、440-500行目・360-410行目付近） — このセッションでRead
- `e2e/test_learning_persistence.py`（全体、特に`_学習を1回記録する`/`_第1候補を読む`ヘルパー） — このセッションでRead
- `e2e/fixtures/learning-dict.skk`・`libsekka/tests/fixtures/mini-dict.skk`（全体） — このセッションでRead
- 実測1: `cargo run --release --example inspect-candidates -- /tmp/pytest-of-yuta/pytest-465/full-dict0/master-dict.db Ato Kaku Kado Moto`（full辞書、175,789キー） — このセッションで実行
- 実測2: このセッションで作成した自作ミニ辞書（`あと /後/跡/`、`もと /基/元/`）に対する`sekka-dict-tool convert`＋`inspect-candidates`実行
- `/nix/store/0bx82znf8lkz7r7ryg1ixh7plhli69l2-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`（EUC-JP→UTF-8変換して直読、`かく`/`かど`の原文エントリ確認） — このセッションで直読
- `.planning/config.json`（`workflow.test_command`） — このセッションでRead
- `.planning/PROJECT.md:116-121`（Key Decisions表のフォーマット確認） — このセッションでRead

### Secondary (MEDIUM confidence — 既存研究文書からの引用、このセッションでは再検証していない)
- `.planning/research/FEATURES.md`§Topic 3（本家kiyoka/sekka `emacs/sekka-henkan.el:83-140`・`emacs/sekka-jisyo.el:395-509`の直読結果。exact/approxの2リスト連結、学習は読みキーの中だけ、という所見）
- `.planning/research/ARCHITECTURE.md`「Bug B」節（`sort_candidates`が唯一の統合点であること、既存テストの精査結果——このセッションの再検証で一致を確認）
- `.planning/research/PITFALLS.md` Pitfall 6/7/8（テストの意味の書き換え漏れ、`merge_candidate`のtier、あいまい候補の学習可否の記録漏れ）

### Tertiary (LOW confidence)
なし（本フェーズの調査はすべて一次資料の直読とこのセッションでの実機/実コマンド測定で閉じている）

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規パッケージ無し、既存ツールのバージョンは全てこのセッションで実測
- Architecture: HIGH — 変更対象2関数（`sort_candidates`/`merge_candidate`）と呼び出し順序保証をこのセッションで全箇所直読。D-147/D-149の前提はこのセッションの実測で構造的に確認済み
- Pitfalls: HIGH — 既存テスト8+3本を全てこのセッションで読み、「assertion変更が必要なテストはゼロ」という結論を得た。Pitfall自体はこの精査から直接導出

**Research date:** 2026-09-27
**Valid until:** 30日（本フェーズはリポジトリ内部の既存実装の再構成であり、外部ライブラリの更新頻度に依存しない）
