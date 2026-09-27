# Phase 8: 候補順位の再設計（学習が完全一致を追い越さない） - Context

**Gathered:** 2026-09-27
**Status:** Ready for planning

<domain>
## Phase Boundary

`libsekka` の候補の並べ順を直す。学習の有無にかかわらず、読みが完全一致する候補があいまい一致の候補より常に上に来るようにする（RANK-01）。完全一致の候補の中では、これまでどおり学習した候補が上に来る（RANK-02）。

変更は `libsekka/src/candidate.rs` の `sort_candidates` と `libsekka/src/context.rs` の `merge_candidate` に閉じる。`fcitx5-sekka/`（C++）と C ABI（`Candidate` の構造体）は変えない。学習の記録単位（読み → 単語）とユーザー辞書フォーマットも変えない（RANK-F1 は v1.2 の対象外）。

**実測した前提**（2026-09-27、full 辞書、`cargo run --release --example inspect-candidates`）: `Ato` の候補は456件。完全一致（tier 0）は10件、SymSpell（tier 1）は446件。「元」は tier 1（もと ↔ あと、かなの編集距離1）の index 348 にある。現行の比較順は D-96（我々の決定、Phase 03.1）の `group_rank → frequency → tier → score` である。このため `Moto`→元 を1回学習すると、元が `Ato` の第1候補に跳ぶ。todo の見立てはこれで確認済み。

**本家の挙動**（`.planning/research/FEATURES.md` Topic 3、kiyoka/sekka `0f73ee9` の直読、HIGH）: 本家は完全一致の結果リストと曖昧一致の結果リストを別々に作り、`append` で連結するだけである（`emacs/sekka-henkan.el:137`）。学習（`sekka-jisyo-kakutei`、`emacs/sekka-jisyo.el:479-509`）は、確定した語をその読みキー自身の候補リストの先頭へ移すだけ。したがって学習が tier の境界を跨ぐことはない。本家を準拠目標にはせず、判断材料の一つとして扱う（v1.2 の前提）。

</domain>

<decisions>
## Implementation Decisions

### 比較順（RANK-01 / RANK-02）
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
  **理由:** RANK-01 の文言（完全一致 > あいまい一致）と、本家の exact/approx の2リストにそのまま対応する。tier を厳密に先に比べると、tier 2 でしか拾えないローマ字の打ち間違いでは、学習しても数百件の tier 1 の後ろに残る。そうなると RANK-F1 の挙動が残らない。

### 重複候補マージの頻度
- **D-147（頻度は同じ段から来たものだけ畳む）:** `merge_candidate` は、同じ表記の候補が異なる段（完全一致 / 曖昧）から来たとき、曖昧段の候補の頻度を完全一致段の候補へ持ち越さない。同じ段の中の重複（送りあり動詞の活用子音ごとのキー（G-01.1-6a）、マスター辞書とユーザー辞書の同じ語）は、これまでどおり max で畳む。マージ後の `tier` は、関わった候補のうち最小の値にする（Pitfall 7 への備え）。
  **理由:** 学習の単位は読みである。現行の max では、別の読みで学習した頻度が完全一致の候補を押し上げる。例: `Kado`→角 を学習すると、`Kaku` の完全一致候補「角」（かくの読みでは未学習）が、かど（距離1）の頻度を受け取って完全一致段の先頭に出る。これは RANK-01 と同じ種類の「読みを跨ぐ学習」である。
  現行の呼び出し順（`lookup_dictionary` は tier 0 → tier 1 → tier 2 の順に `merge_candidate` を呼ぶ）では、完全一致が必ず先に入る。そのため tier は今も実質的に最小値になっている。この順序を前提にしてよいかはテストで固める。
  `Kado`/`Kaku` の持ち越しが full 辞書で実際に起きるかは未実測である。research 時に `inspect-candidates` で確かめる。起きなくても、この規則は Mock 辞書の単体テストで固定する。

### テストと止まる条件
- **D-148（cargo test で固めるもの）:**
  - `sort_candidates` の規則: 未学習の完全一致が学習済みの曖昧候補より上に来る（RANK-01）。学習済みの完全一致が未学習の完全一致より上に来る（RANK-02）。学習済みの tier 2 が未学習の tier 1 より上に来る（D-146）。未学習どうしは tier 1 → tier 2 の順になる。
  - `merge_candidate`: 段を跨ぐ頻度は持ち越さない。同じ段の中の頻度は max で畳む。tier は最小値になる（D-147）。
  - context レベル: `MockDictionary` と一時ディレクトリの `UserDict` を使い、`Moto`→元 を確定・記録したあとの `Ato` の第1候補が 後 になる。`Moto` の第1候補は 元 のままになる。
- **D-149（専用のミニ辞書で E2E を1本足す）:** `e2e/fixtures/` に、あと・もと だけを持つ新しい SKK 形式の小辞書を足す（例: `あと /後/跡/`、`もと /基/元/`）。もと は学習前の第1候補が 元 にならない並びにする。隔離 fcitx5 で `Moto` → 元 を選び直して確定し、学習させる。そのあと `Ato` の第1候補が 後 であること（RANK-01）と、`Moto` の第1候補が 元 であること（RANK-02）を確かめる。
  既存の `mini-dict.skk` と `learning-dict.skk` には手を入れない（D-89 止まる条件①を避ける）。辞書のビルドは `e2e/conftest.py` の `learning_dict_db` フィクスチャと同じ型で行う。
- **D-150（止まる条件: 学習の無いテストの並びは1件も動かさない）:** 全候補の頻度が0なら、D-144 の比較順は現行と同じ並びになる。したがって、学習の無いテストの期待値が1件でも変わったら、手を止めて相談する。対象は、ミニ辞書 E2E 66件、本家 `emacs/sekka-tests.el` 由来のテストベクタ、ゴールデンテスト、`test_fuzzy_search.py` などである。
  書き換えてよいのは、D-96 の「frequency > tier」を前提にしたテストとそのコメントだけである（`candidate.rs` の `a_lower_tier_wins_and_is_compared_between_frequency_and_score`、`with_equal_tiers_descending_score_still_applies`、`sorting_with_combined_conditions` など）。書き換えたものは全件、理由を付けて SUMMARY に列挙する。書き換えるときは、旧 D-96 の意図（完全一致の中では学習した候補が勝つ）が新しい順序でも成り立つことを、別のテストで残す。
- **D-151:** 3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が全て通ること（成功基準4）。新しい E2E は既存の自動ゲート（D-80）にそのまま載る場所に置く。

### 決定の記録と文書の訂正
- **D-152:** `sort_candidates` と `Candidate::tier` のドキュメントコメントを新しい比較順（D-144〜D-146）に書き換える。コメントは D-96 を消さず、「D-96 の frequency > tier を D-144 で置き換えた」と履歴が追える形にする。`merge_candidate` のドキュメントコメント（フィールドごとのマージ規則）にも D-147 を反映する。
- **D-153:** `PROJECT.md` の Key Decisions 表に1行足す（成功基準3）。中身は次の3つ: 本家の学習単位と並べ方の調査結果（exact/approx の2リスト連結、学習は読みキーの中だけ）、選んだ比較順（段 → 頻度 → tier）、本家より学習を強く効かせた理由（D-145 の RANK-F1）。
- **D-154:** RANK-F1 の意味の読み替えを文書に反映する。D-144 のもとでは、RANK-F1 の「現行の挙動を残す」は「打ち間違いの綴りに完全一致の候補が無い場合に限り残る」という意味になる。`REQUIREMENTS.md` の RANK-F1 をこの意味に訂正する。todo `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` の「v1.2 の RANK-01 では変わらない」という誤った記述も訂正する。
  `REQUIREMENTS.md` / `PROJECT.md` は検証時の `covered_files` に入れない（v1.1 の stale の教訓。STATE.md Blockers/Concerns）。

### Claude's Discretion
- 段の比較の書き方（`tier == 0` を比べるヘルパー関数にするか、比較式に直接書くか）
- `merge_candidate` で、より低い段の候補が後から来た場合の扱い。置き換えるか、到達しない経路として `debug_assert` で固めるか。`learn_pair` は first-wins（D-32/D-33）のまま。ただし、完全一致が後から来る経路に実際に到達しうると分かった場合は、`learn_pair` の扱いを理由付きで決めて SUMMARY に残す
- 新しい E2E のファイル名と小辞書の具体的な語（D-149 の条件を満たす範囲で）

### Folded Todos
- **Stop learned fuzzy candidates outranking exact-reading candidates (check original Sekka)**（`.planning/todos/pending/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md`、resolves_phase: 8）— このフェーズの本体。todo の調査項目1（inspect-candidates で 元 の tier を確認）は discuss 中に実測済み（tier 1、index 348）。項目2（本家の調査）は research/FEATURES.md で済んでいる。項目3は D-144〜D-147 で決めた。項目4（テスト）は D-148〜D-149 で扱う。todo の Solution にある案(a) は、D-146 で「tier1/2 を一つの段とする」形に修正して採った。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件とロードマップ
- `.planning/ROADMAP.md` §Phase 8 — ゴールと成功基準4つ
- `.planning/REQUIREMENTS.md` — RANK-01 / RANK-02、RANK-F1（D-154 で訂正する対象）
- `.planning/PROJECT.md` — Key Decisions 表（D-153 の追記先）、v1.2 の前提（本家は判断材料）

### 調査
- `.planning/research/SUMMARY.md` — 不具合B の位置づけ、推奨順
- `.planning/research/FEATURES.md` §Topic 3 — 本家の exact/approx 2リスト連結と学習の単位（本家 `emacs/sekka-henkan.el:137`、`emacs/sekka-jisyo.el:403-509` の引用つき）、案(a)(b)(c) の比較
- `.planning/research/PITFALLS.md` Pitfall 6/7/8 — テストの意味の書き換え漏れ、`merge_candidate` の tier、曖昧候補の学習可否の記録漏れ
- `.planning/research/ARCHITECTURE.md` — `sort_candidates` が唯一の統合点であること

### 過去の決定（置き換える・継承するもの）
- `.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-CONTEXT.md` D-96 — 置き換える元の決定。tier の割り当て（0 = 完全一致と JW=1.0、1 = SymSpell、2 = JW<1.0）はそのまま使う
- `.planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-CONTEXT.md` D-89 — 止まる条件（D-150 の元）
- `.planning/todos/pending/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md` — 取り込んだ todo
- `.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md` — RANK-F1 の todo（D-154 で記述を訂正する）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `libsekka/examples/inspect-candidates.rs`: 候補全件を tier・score・frequency 付きで出す。D-147 の `Kado`/`Kaku` の実測と、変更前後の並びの diff に使う。full 辞書の例は `/tmp/pytest-of-yuta/pytest-*/full-dict0/master-dict.db`（E2E が作る一時物。無ければ `sekka-dict-tool` で作る）
- `libsekka/src/context.rs` の `commit_then_reselect`（テストヘルパー、1269行付近）と、`MockDictionary` + 一時ディレクトリの `UserDict` を使う学習テストの型（3200行付近の `branch_6_…` など）
- `e2e/test_learning_persistence.py` と `e2e/fixtures/learning-dict.skk`、`e2e/conftest.py` の `learning_dict_db` フィクスチャ（383行付近）: 学習を E2E で観測する型。D-149 はこれに倣う

### Established Patterns
- `libsekka/src/candidate.rs:107-127` `sort_candidates`: `sort_by` の `then_with` 連鎖。分岐 2/5/6 のすべてから呼ばれる
- `libsekka/src/context.rs:96-113` `merge_candidate`: `frequency`/`score` は max、`learn_pair` は first-wins（D-32/D-33）、`tier` は明示の扱いなし（実質 first-wins）
- `libsekka/src/context.rs:930-` `lookup_dictionary`: tier 0（完全一致）→ tier 1（SymSpell、score 1.0 固定の `SYMSPELL_TIER_SCORE`）→ tier 2（JW<1.0）の順に `merge_candidate` を呼ぶ。送りあり（D-74）は完全一致だけで返る
- D-96 由来のテスト: `candidate.rs` の `a_lower_tier_wins_and_is_compared_between_frequency_and_score`（721行）、`with_equal_tiers_descending_score_still_applies`（751行）、`sorting_with_combined_conditions`（780行）、`frequency_never_crosses_groups`（668行）
- ユーザー辞書の学習は読み → 単語の単位（`libsekka/src/dictionary/user_dict.rs` の `record_selection`）。記録点は `flush_last_commit` の1か所（D-34/D-37）

### Integration Points
- 変換直後の第1候補（Ctrl-J 1回目でプリエディットに置く語）も、候補ウインドウの並びも、同じ `sort_candidates` の結果を使う。比較順を変えると両方が変わる
- `e2e/test_fuzzy_search.py` は D-96 の tier 順序に言及している（18行、183-197行）。学習の無いテストなので、D-150 により期待値は動かないはず

</code_context>

<specifics>
## Specific Ideas

- 再現例は ROADMAP の成功基準そのまま: `Moto`→元 を学習したあと、`Ato` の先頭は 後。
- 読みを跨ぐマージの例: `Kado`→角 を学習したあとの `Kaku`（D-147）。

</specifics>

<deferred>
## Deferred Ideas

- 学習の単位を「入力綴り → 単語」に変えるかどうか（RANK-F1）。v1.2 の対象外であることは変わらない。D-154 で意味だけを訂正する。
- SymSpell 層（tier 1）の件数上限、tier 1 の中の並べ方の見直し（`Ato` で446件。03.1 の Deferred と v1.0 監査の D-97）。今回は触らない。

### Reviewed Todos (not folded)
- `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` — RANK-F1。学習キーの変更はスコープ外なので取り込まない。記述の誤り（「RANK-01 では変わらない」）の訂正だけを D-154 で行う
- `2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md` — Phase 9（COMMIT-01〜04）
- `2026-09-27-add-user-word-registration.md` — 新機能。v1.2 の対象外
- `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` — ツーリング。フェーズの対象外

</deferred>

---

*Phase: 08-candidate-ranking*
*Context gathered: 2026-09-27*
