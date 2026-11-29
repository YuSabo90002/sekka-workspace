---
id: T001
title: libsekka にヒントによる候補の絞り込みと、ヒントのキーを渡す C ABI を入れ、版を 0.9.0 にする
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
  - libsekka/src/capi.rs
  - libsekka/src/key_options.rs
  - libsekka/src/lib.rs
  - libsekka/src/hint.rs
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
---

# T001 — libsekka にヒントによる候補の絞り込みと、ヒントのキーを渡す C ABI を入れ、版を 0.9.0 にする

## Context

M012 は SKK（ddskk の skk-hint）のヒントによる候補の絞り込みを Sekka に入れる（`.project/intent/INTENT.md`、fcitx5-sekka issue #3）。`Kandou;aida` + Ctrl-J は、`Kandou` の候補のうち、ヒント「あいだ」のぴったり一致の候補（SKK-JISYO.L では 間/相田/愛田/藍田/会田/合田/英田）に含まれる字を持つ「間道」だけに絞る。候補は `libsekka/src/context.rs` の `build_candidate_list_for`（Ctrl-J の `convert_and_stage` とガイドの `guide_text_at` が共用）が作り、ぴったり一致の引きは同じファイルの `lookup_dictionary_exact` がある。`;` は `capi.rs` の `is_romaji_char` でローマ字バッファに入る文字で、`+` などはそうでない（`commit_with_trailing_char` で確定する）。sticky shift のキーは `capi.rs` の `SekkaContextFfi.keys`（`key_options.rs` の `KeyState`）が持つ。fcitx5 側の設定・呼び出し・E2E・README は T002 が行う。

## Approach

- 規則は INTENT.md の SC1〜SC5 と Edge coverage の Detail が正。ここに書くのはその読み方と置き場所。
- 対象の判定: ヒントの区切り（下の「効いているヒントのキー」）がローマ字（`/` の保留を外した後）に含まれ、最初の区切りより前（本体）が `classify_input_shape` で `CaseBased`、`analyze_input` で送り仮名なし、`romaji_to_kana` で1文字以上のかなになるときだけ対象にする。判定は区切りで分けてから本体だけに行う（ヒントの大文字を送り仮名と読まない: `Kandou;Aida`、E4）。対象でない入力（`kandou;aida`・`OkonaU;aida`・`kanJi;aida`・`12;34`・`K;aida`）は、今の `build_candidate_list_for` にローマ字全体をそのまま渡す（SC3、N1）。
- 対象のとき: 本体の候補は、本体のローマ字で今の `CaseBased` の道を通して作る。ただし半角・全角の英字の候補は打ったローマ字全体（`Kandou;aida`）から作る（SC4 の Ctrl-L）。登録・学習の読み（`build_candidate_list_for` の返す reading）は本体のかな（「かんどう」）だけ（SC4、N3）。ヒントは最初の区切りの後ろ全部を小文字にしてかなにし（E3・E4）、`lookup_dictionary_exact` と同じぴったり一致の引き（全辞書、ユーザー辞書を含む、あいまい検索なし）で候補を取り、その候補のすべての字（かなを含む、E7）の集合を作る。本体の候補のうち、表示の文字列がその集合の字を1文字でも含むものだけを元の順で残す（E5）。残りが0件なら本体の候補をそのまま使う（SC2、E1・E6・E8・E9）。
- ガイドは `build_candidate_list_for` を通るので、絞り込んだ第1候補が出る（SC4）。Ctrl-J・Ctrl-N・Ctrl-P・Esc・Ctrl-G は絞り込んだ候補の中で動く（E10）。BackSpace は今の規則どおり打ったローマ字全体から最後の1文字を消して戻す（E11）。
- 種類の切り替え（選び直し中の Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-J 直後の Ctrl-U・Ctrl-I・Ctrl-K）は、絞り込んだ候補にその種類が無いときは本体の絞り込む前の候補（英字は打ったローマ字全体）から選ぶ。結果: Ctrl-U は「かんどう」、Ctrl-I・Ctrl-K は「カンドウ」、Ctrl-L は `Kandou;aida`（SC4）。
- 効いているヒントのキー: `sekka_context_set_hint_key` で受け付けたキーで、かつ今の sticky shift のキー（`sekka_context_set_key_options` の `sticky_keysym`）と違うとき（SC5、N8）。どちらの関数を後に呼んでも同じ結果になるよう、両方の呼び出しで決め直す。打っている途中で変えたときは Ctrl-J を押した（ガイドを作った）ときのキーで判定する（E14）。
- 区切りのキーの押し: 効いているヒントのキーが `is_romaji_char` に入っていない記号（`+` など）のとき、ローマ字バッファが対象の本体（上の判定）か、その後ろにすでに区切りを持つときだけバッファに入れる。それ以外の押しは今と同じ処理（`commit_with_trailing_char` など）に落とす（SC3、N1）。`;` のように `is_romaji_char` に入っているキーの押しは今と同じ。
- FFI の関数はパニックを `catch_unwind` で捕捉する。`unsafe` は `capi.rs` だけ。公開型・関数に英語の doc コメント。分割・絞り込みの純粋な処理は新しい `libsekka/src/hint.rs`（`lib.rs` に `mod`）か `context.rs` に置く（どちらでもよい）。`#[cfg(test)]` の単体テストを付ける。
- 版: `libsekka/Cargo.toml` の `[package]` を `version = "0.9.0"` にし、`libsekka/Cargo.lock` は `name = "sekka"` の項の `version` の1行だけを変える（`cargo update` などで依存の版を動かさない）。
- `sekka_context_set_key_options` のシグネチャ・返り値・動きは変えない（INTENT SC5）。
- N2（judgment）: 絞り込みは libsekka の中だけに置き、fcitx5-sekka が候補を絞り・並べ替える前提の C ABI を作らない。N4（judgment）: 既存の単体テストの期待値を緩めない・`#[ignore]`・`#[allow]` を足さない。N6（judgment）: push・タグを付けない。

## Interface contract

- C ABI 関数 `sekka_context_set_hint_key`（Rust 側の定義は T001 の `libsekka/src/capi.rs`、C の宣言は T002 の `fcitx5-sekka/src/sekka.h`）:
  - Rust: `pub unsafe extern "C" fn sekka_context_set_hint_key(ctx: *mut SekkaContextFfi, hint_keysym: u32) -> c_int`
  - C: `int sekka_context_set_hint_key(SekkaContextFfi *ctx, uint32_t hint_keysym);`
  - `hint_keysym`: 0 でヒント OFF。それ以外はヒントのキーの keysym で、0x21〜0x7E のうち英数字（0-9・A-Z・a-z）と `-`（0x2D）・`/`（0x2F）・`>`（0x3E）を除いた値だけを受け付ける。
  - 返り値: 反映したら 1（0 で OFF にしたときも 1）。`ctx` が NULL かパニックを捕捉したら 0。受け付けない値なら、ヒントを OFF にして 0 を返す。
  - `sekka_context_new` の直後はヒント OFF（0 と同じ）。ほかの状態（ローマ字バッファ・候補・Space を押している状態・sticky の保留）は変えない。
  - ヒントのキーが `sekka_context_set_key_options` の `sticky_keysym` と同じ値のときは、sticky shift を優先し、ヒントは働かない。呼ぶ順に関わらない。

## Intent coverage

- None

## Acceptance criteria

1. `sekka_context_set_hint_key` が Interface contract のシグネチャと返り値で `libsekka/src/capi.rs` にあり、パニックを捕捉する。`sekka_context_set_key_options` のシグネチャと既存のテストは変わらない。
2. `capi.rs` の C ABI 経由の単体テストが、ヒントのキーを `;` にして次を確かめる（辞書は SKK-JISYO.L と同じ形の小さな辞書: かんどう /感動/勘当/完動/間道/官道/貫道/、あいだ /間/相田/愛田/藍田/会田/合田/英田/、わ /和/輪/環/話/羽/、へいわ /平和/、かんあつ /感圧/缶圧/）: `Kandou;aida` + 変換の第1候補が「間道」で、候補は本体の候補のうち規則に合うものだけを元の順で並べる（SC1・E5・E7）。`Wa;heiwa` は「和」（SC1）。`Kandou;Aida` は `Kandou;aida` と同じ（E4）。重なる字が無いヒント `Kandou;heiwa`（平和の 平・和 はかんどうの候補に無い）・見出しの無いヒント・`Kandou;`・`Kandou;aid`・`Kandou;ai;da` は `Kandou` と同じ候補（SC2・E1・E3・E6・E8・E9）。
3. 同じテストで、`kandou;aida`・`OkonaU;aida`・`kanJi;aida`・`12;34`・`K;aida` の結果が、ヒント OFF のときと同じ（SC3・E2）。ヒントのキーを sticky shift のキーと同じ `;` にすると、`;kanji` は `Kanji` と同じで、`Kandou;aida` は絞り込まない（SC5・E13）。受け付けない値（`a`・`1`・Space・`-`・`/`・`>`・0x7F）で 0 が返りヒントが OFF になる（SC5・E12）。
4. 同じテストで、絞り込んだ後のガイドが `[間道]`、学習・登録の読みが「かんどう」（ユーザー辞書に「あいだ」「かんどうあいだ」が入らない）、Ctrl-J 直後の Ctrl-U が「かんどう」・Ctrl-K が「カンドウ」、選び直し中の Ctrl-L が `Kandou;aida`、BackSpace がローマ字 `Kandou;aid` に戻すことを確かめる（SC4・E10・E11）。ヒントのキーを `+` にすると `Kandou+aida` が絞り込まれ、先頭が小文字の `kandou` の後の `+` は今と同じく `kandou+` を確定する（SC3）。
5. `libsekka/Cargo.toml` が `version = "0.9.0"`、`libsekka/Cargo.lock` の `sekka` の版が `0.9.0` で、lock の差分はその1行だけ（SC7 の libsekka 側）。
6. `cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check` が通り、既存の単体テストは期待値を変えずに通る。

## Verify

```bash
grep -qF 'fn sekka_context_set_hint_key' libsekka/src/capi.rs && grep -qxF 'version = "0.9.0"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.9.0"' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true && cd libsekka && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- 最後の git diff は、cargo build が Cargo.lock を書き換えていないこと（lock の版を手で合わせ忘れていないこと）を確かめる。lock の差分が `sekka` の1行だけであることはレビューが diff で見る。 -->

Heavy: no

## Log

- 2026-11-29 — created by orchestrator (quick lane)
