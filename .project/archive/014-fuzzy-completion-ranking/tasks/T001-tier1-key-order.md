---
id: T001
title: libsekka の tier1（SymSpell の段）のキーの並べ方を「末尾足しを先 → Hepburn の距離」にし、新しい並びを単体テストで固定する
wave: 1
deps: []
status: done
agent: build_T001
base: 03de5064dc810d65a2877ccf2f172041b3ef42d0
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
---

# T001 — libsekka の tier1（SymSpell の段）のキーの並べ方を「末尾足しを先 → Hepburn の距離」にし、新しい並びを単体テストで固定する

## Context

読みの末尾が1かな足りない入力（`Henka`＝へんかん の ん 落ち など）で、狙った語が選び直しの候補の奥に埋もれる（Henka の 変換 は 270 件中 262、0始まり）。原因は `libsekka/src/context.rs` の `SekkaContext::lookup_dictionary` の中で `symspell_hits`（tier1 のキーと距離）を並べるソート（今は `context.rs:2266-2293`、「距離昇順 → 送りありキーを後ろ → |長さの差| 昇順 → かなキー昇順」）で、長さが同じ置き換えのキーが、読みに1かな足したキーより必ず前に来ること。SYNTHESIS の Decision（案 d、confidence high）は、このキー単位のソートだけを「距離昇順 → 送りありキーを後ろ → 末尾足しのキーを先 → `levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))` 昇順 → |長さの差| 昇順 → かなキー昇順」に置き換えること。C ABI 経路の実測では Henka 変換 262→3、Jika 時間 629→19、Shinbu 新聞 340→2、Setsume 説明 72→0、Benkyo 勉強 34→0 で、候補の多重集合と件数は変わらず、既存の `cargo test` はすべて通った（lib 565 passed）。

## Approach

- 変えるのは `lookup_dictionary` の `symspell_hits` のソートだけ（キー単位）。tier1 の score（`SYMSPELL_TIER_SCORE = 1.0`）、`candidate.rs` の `sort_candidates`、`merge_candidate`、tier2（`fuzzy.rs` の JW）、4つの経路でキーを集める段、件数無制限（D-97）には触れない。キー単位の並べ替えなので、同じキーの中の候補の辞書順（`realistic_mock_dictionary` の 缶・勘・間・感・観）は残る。
- 比較の段（この順、すべて昇順）: (1) 距離。(2) 送りありキー（`roman_index::ends_with_ascii_alpha(key)` が真）を後ろ。今の段をそのまま、ローマ字の基準より前に残す（送りありの慣習キー かんj は `kana_to_hepburn` で `kanj` になり、ローマ字では偽に近く出るため。evidence-pitfalls）。(3) 末尾足しのキーを先: キーが `stem_kana` で始まり、文字数がちょうど1多い。(4) `strsim::levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))`。比べるのは打った生のローマ字ではなく、読みとキーの両方を `crate::kana_romaji::kana_to_hepburn` で正規化したもの。(5) |キーの文字数 − `stem_kana` の文字数|。(6) かなキーの昇順（同点の最後の決め手、INTENT E1）。
- 費用: 比較関数の中で毎回 `kana_to_hepburn` を呼ばない。読みのローマ字は1回、キーのローマ字はキーごとに1回だけ作る（`sort_by_cached_key` か、キーと一緒に前計算した値で並べる）。表や索引は足さない（憲章 IV のメモリの余裕約 4.8MB に当たらないように）。
- `kana_to_hepburn` はひらがな以外（`#`・ASCII など）をそのまま通す。そうしたキーが混ざってもパニックせず、並びが決定的であること（FFI のパニック禁止、憲章 FFI 境界規約）。
- ソートの上の英語のコメント（今は本家 `sekka-jisyo-approximate-search`・`sekka-symspell-search` 準拠の説明）を、新しい基準と理由に書き直す: 本家から離れた点（長さの差の段の前に、末尾足しを先・Hepburn の距離の2段を足した）、末尾1かな落ちの語を前に出すため、送りあり後ろの段をローマ字より前に残す理由、同点はかなキーの昇順。あわせて、キーを引く順が変わるので、同じ表示が複数の距離1のキーから来るときの位置と、確定したときにユーザー辞書へ記録する読み（`merge_candidate` と `learn_pair` の first-wins、D-32・D-33・D-147）は新しい順で先に来たキーに従う、という帰結を英語で1文書く（SYNTHESIS Decision「merge_candidate の first-wins」。wave review はこれを既知の挙動として読む）。コメントは英語（公開サブツリー）。
- 新しい単体テスト（`context.rs` の `#[cfg(test)] mod tests`、名前は Acceptance criteria のとおり）は `dict_format::write_dict` で作った `ImmutableFileDict`（`symspell_bucket` を持ち、経路3・4も通る。既存の `symspell_sorts_okuri_ari_keys_last_within_the_same_distance` と同じ作り方）を使う。単体テストの中で使う語・読みは自由。
- N1（judgment）: 測る5語（Henka・Jika・Shinbu・Setsume・Benkyo）やその読み、特定のかな（ん など）を名指しして合格させない（語ごとの例外表、テストの語を本番コードに埋め込むことを含む）。並べ方は読み・ローマ字・辞書キーの一般的な性質だけで決める。
- N5（judgment）: 並べ方の変更は libsekka の中だけに置く。fcitx5-sekka には触れない（憲章 III）。
- N3（judgment）: 既存の Rust の単体テストの期待値を変えない。`#[ignore]`・`#[allow(...)]` を足して通さない。とくに `symspell_sorts_okuri_ari_keys_last_within_the_same_distance`（`["缶","感"]`）、`realistic_mock_dictionary` を使う全列比較（`kanji`・`Kanji`）、`the_symspell_order_is_deterministic`、`no_cap_is_placed_on_the_symspell_count`、candidate.rs の学習・tier のテスト（`unlearned_fuzzy_candidates_keep_tier_1_before_tier_2` など）は期待値そのままで通ること。崩れたら並べ方を直す。直せなければ `NEEDS-ORCHESTRATOR:` で止める。
- 版は上げない（`libsekka/Cargo.toml` は files に無い）。C ABI の関数とシグネチャは変えない。

## Interface contract

- libsekka の選び直しの候補列（`SekkaContext::lookup_dictionary` の結果。C ABI `sekka_context_get_candidate_count`・`sekka_context_get_candidate` 等を通って fcitx5-sekka の候補ウィンドウにそのまま写る。シグネチャは変えない）の順:
  - 段の順は今と同じ: 完全一致（tier0）→ tier1（SymSpell、距離1のかなキー）→ tier2（ローマ字の Jaro-Winkler）。学習した候補はその段の先頭（D-144・D-191・D-146、`sort_candidates` は不変）。
  - tier1 のキーの順（学習していない候補どうし）: 距離昇順 → 送りありキー（`roman_index::ends_with_ascii_alpha` が真）を後ろ → 末尾足しのキー（`stem_kana` で始まり文字数がちょうど1多い）を先 → `levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))` 昇順 → |文字数の差| 昇順 → かなキー昇順。同じキーの中の候補は辞書の順。
  - 候補の表示文字列の多重集合と件数は HEAD `950fadf` と同じ（並べ替えだけ）。同じ辞書・同じ入力では毎回同じ並び。

## Intent coverage

- SC1
- SC4

## Acceptance criteria

1. SC1: `lookup_dictionary` の tier1 のキーの比較が Interface contract の順になっている。新しい単体テスト `symspell_tier_1_full_order_on_a_mixed_dictionary` が、末尾足しのキー（足したかなのローマ字が1文字のもの）・置き換えのキー・ローマ字で2文字差の末尾足しのキー（足したかなのローマ字が2文字のもの）・送りありキーを混ぜた辞書で、ある読みの候補の全列を `assert_eq!` で固定する。並びは「末尾足し（ローマ字1文字差）→ 末尾足し（ローマ字2文字差）→ 置き換え → 送りあり」の形を含み、HEAD `950fadf` の並べ方（長さの差が先）では落ちる。
2. E1（held-out、INTENT Edge coverage の Detail）: 新しい基準で同点になった候補の最後の決め手はかなキーの昇順（今と同じ最後の段）で、同じ辞書・同じ入力で2回引くと完全に同じ並びになる。新しい単体テスト `symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key` が、末尾足し・同じ Hepburn の距離・同じ長さの差で同点になる2つ以上のキーがかなキーの昇順に並ぶことを固定し、既存の `the_symspell_order_is_deterministic` が期待値そのままで通る。
3. SC4: 既存の Rust の単体テスト（`symspell_sorts_okuri_ari_keys_last_within_the_same_distance`、`realistic_mock_dictionary` の全列比較、`no_cap_is_placed_on_the_symspell_count`、candidate.rs の学習・tier・段のテストを含む）が期待値を1つも変えずに通る。完全一致が先（D-144）、学習した候補が段の先頭（D-191）、tier1 が tier2 の前（D-146）は変わらない。
4. 新しい単体テスト `symspell_order_handles_non_kana_keys_without_panicking` が、`#` や ASCII の英字を含む距離1のキーが混ざる辞書でパニックせず、2回引いて同じ並びになることを確かめる。
5. ソートの上の英語のコメントが新しい基準・本家から離れた点・first-wins の帰結（重複表示の位置と学習の記録先が新しい順で先に来たキーに従う）を書いている。`kana_to_hepburn` は読みに1回・キーごとに1回だけ呼ぶ。`cargo clippy --all-targets -- -D warnings` と `cargo fmt --check` が通る。

## Verify

```bash
grep -qF 'fn symspell_tier_1_full_order_on_a_mixed_dictionary()' libsekka/src/context.rs && grep -qF 'fn symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key()' libsekka/src/context.rs && grep -qF 'fn symspell_order_handles_non_kana_keys_without_panicking()' libsekka/src/context.rs && grep -qF 'fn the_symspell_order_is_deterministic()' libsekka/src/context.rs && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true && cd libsekka && cargo build --offline && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && out="$(cargo test --offline --lib -- --exact context::tests::the_symspell_order_is_deterministic context::tests::symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key context::tests::symspell_tier_1_full_order_on_a_mixed_dictionary context::tests::symspell_order_handles_non_kana_keys_without_panicking context::tests::symspell_sorts_okuri_ari_keys_last_within_the_same_distance 2>&1)" && printf "%s\n" "$out" && printf "%s\n" "$out" | grep -qF "test result: ok. 5 passed"'
```
<!-- 前半の grep で新しいテストと held-out E1 のテスト（libsekka/src/context.rs）があることを確かめ、後半で libsekka の build・全テスト・clippy・fmt を流し、E1 を含む5本を名指しで走らせて5件とも通ったことを確かめる。 -->

Heavy: no

## Log

- 2026-11-30 — created by planner
- 2026-11-30 — build_T001: `libsekka/src/context.rs` の `lookup_dictionary` の `symspell_hits` のソートを `sort_by_cached_key`（距離 → 送りあり後ろ → 末尾足し先 → `levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))` → |文字数の差| → かなキー）に置き換えた。読みの Hepburn はソート前に1回、キーの Hepburn はキャッシュキーでキーごとに1回。ソート上の英語コメントを新しい基準・本家から離れた点・first-wins の帰結で書き直した。単体テスト3本（`symspell_tier_1_full_order_on_a_mixed_dictionary`・`symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key`・`symspell_order_handles_non_kana_keys_without_panicking`）と共通の辞書作成ヘルパーを足した。既存テストの期待値は変えていない。Verify: pass（exit 0、lib 568 passed / 1 ignored（既存）、clippy・fmt 通過、名指し5本 ok）。
- 2026-11-30 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking parking_lot_core v0.8.6
      Checking fs2 v0.4.3
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.10.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.90s
  ```
