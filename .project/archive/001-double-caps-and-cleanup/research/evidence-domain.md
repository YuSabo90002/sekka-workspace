# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: `romaji.rs` で「完成したかなが1文字以上か」を判定する最小の方法（既存の `romaji_to_kana`／バッファ判定の再利用で足りるか）。

## Finding: `romaji_to_kana` はそのままでは判定に使えない（単独 `n` を「ん」にしてしまう）

- **Claim**: `romaji_to_kana` は最後に `flush` を呼び、`flush` はバッファが `"n"` だけのとき「ん」を出す。そのため `romaji_to_kana("n") == "ん"` となり、E2（`NAka` の語幹 `n` は未確定の子音）を満たせない。ほかの子音だけの語幹（`k`・`sh`・`ky`）は `flush` によってローマ字のまま返る（`"k"`・`"sh"`）ので、「出力が空か」でも「かなを含むか」でも判定できない。
- **Source**: `libsekka/src/romaji.rs:74-87`（`flush`、78行の `if self.buffer == "n"`）、`romaji.rs:254-266`（`romaji_to_kana` が `flush` を呼ぶ）
- **Confidence**: high
- **Why it matters here**: SC1・E2 の判定に、既存の関数をそのまま使うことはできない。

## Finding: `RomajiConverter::feed` の戻り値を `flush` せずに見る方法が、SKK の「完成したかな」と一致する

- **Claim**: `RomajiConverter::new()` に語幹を1文字ずつ `feed` し、`flush` は呼ばずに、どれか1回でも空でない `Vec` が返ったかを見る。これで「完成した出力が1つ以上あるか」が分かる。`feed` と `new` は `pub` なので、`conversion.rs` から `crate::romaji::RomajiConverter` として呼べる。`romaji.rs` は変更しなくてよい。コードを追うと、各語幹の戻り値は次のとおり（実行はしていない）。
  - `k`・`s`・`t`・`x`・`l`・`n` → 規則の前方一致（`has_prefix_match`、160-168行）で待つので `[]`（0）。
  - `sh`・`ch`・`ts`・`ky` → `shi`・`chi`・`tsu`・`kya` の前方一致なので `[]`（0）。
  - 単独の `n` → `[]`（0）。「ん」になるのは `flush` を通るときだけ。→ E2 を特別扱いなしで満たす。
  - `kk` → 促音の分岐（142-157行）で `["っ"]`（1以上）。
  - `nn` → 規則 `nn`→ん（364行）で `["ん"]`（1以上）。
  - `n'` → 121-125行で `["ん"]`（1以上）。
  - `ka`・`a` など → かな（1以上）。
  
  ただし、規則に当たらない文字は素通しで出力される（170-172行）。そのため次の語幹はかなが0でも出力が空でない。`xn` → `["x"]`（`xn` という規則は無い。`x` で始まる規則は 524-543行のみ）、`k1` → `["k","1"]`、`q` → `["q"]`。
- **Source**: `libsekka/src/romaji.rs:61-69`（`feed`）、`romaji.rs:99-176`（`try_convert`）、`romaji.rs:364`、`romaji.rs:523-549`
- **Confidence**: high
- **Confidence note**: （コードの読解による。テストは実行していない）
- **Why it matters here**: SC1・E1・E2 の判定に要るのは、述語1つと1行程度の追加だけ。素通しした文字を「完成したかな」に数えるかどうかは決める必要がある（`xn`・数字・記号を含む語幹）。

## Finding: `is_strictly_convertible` の末尾の判定は流用できない

- **Claim**: `is_strictly_convertible` は「バッファ全体が規則で変換できるか」を返す関数で、246行の `buffer.is_empty() || buffer == "n"` は、変換できなかった残りが空か単独の `n` かを見ているだけである。かなが出たかどうかは記録しない。また、規則に当たらない文字が1つでもあれば `false` を返す（242行）。どちらも「完成したかなが1つ以上あるか」とは違う問いに答えている。
- **Source**: `libsekka/src/romaji.rs:179-247`
- **Confidence**: high
- **Why it matters here**: 「既存のバッファ判定を再利用する」案はそのままでは成り立たない。流用するなら、これとは別の数え方が要る。

## Finding: 一つの変更で Ctrl-J・リアルタイムガイド・`/` 区切りのすべてに効く（SC3）

- **Claim**: `analyze_input` を本番コードで呼んでいるのは `context.rs:1413` の `build_candidate_list_for` だけである。Ctrl-J（`convert_and_stage` → `build_candidate_list`、1403行）とリアルタイムガイド（`guide_text_at`、1065行）は、どちらもこの関数を通る。`/` 区切りは、`/` より前を `commit_and_hold_slash` で確定し、バッファの先頭に `/` を1つ残す（472-484行）。この `/` は、Ctrl-J では `build_candidate_list` の前（1302-1305行）で、ガイドでは `strip_prefix('/')`（1060-1061行）で落とされる。そのため `Linux/KAnji` も `analyze_input("KAnji")` に届く。`fcitx5-sekka/src` と `capi.rs` には大文字で分岐するコードが無い（grep で確認）。
- **Source**: `libsekka/src/context.rs:1060-1065`、`context.rs:1286-1305`、`context.rs:1402-1440`、`context.rs:472-484`、`libsekka/src/conversion.rs:60-96`
- **Confidence**: high
- **Why it matters here**: `analyze_input`（または `find_second_uppercase`）で `okuri_position` を選び直すだけで、SC1 と SC3 を同時に満たせる。

## Finding: `okuri_position` だけを変えれば、打った文字は書き換わらず、学習の鍵も `Kanji` と同じになる（SC4・E6）

- **Claim**: 半角英字・全角英字の候補は、`romaji` の原文から作られる（`context.rs:1433-1434` の `alphabet_*_candidate(romaji)`）。語幹と送り仮名は `split_okuri` が小文字にして返し（`conversion.rs:203-212`）、辞書を引く鍵と学習の鍵は、小文字にした `stem_romaji` と `stem_kana` から作られる（`context.rs:1414-1430`、1643-1658行）。`KAnji` で `okuri_position = None`・`mode = KanjiConvert` にすれば、語幹は `"kanji"` になり、`Kanji` と同じ鍵で引かれる。登録に使う読み（`reading`）も、送り仮名が空のときの `full_kana` になるので、`Kanji` と同じになる（1421-1425行）。
- **Source**: `libsekka/src/context.rs:1410-1440`、`context.rs:1643-1670`、`libsekka/src/conversion.rs:203-212`
- **Confidence**: high
- **Why it matters here**: SC4（`KAnji` を書き換えない）と E6（学習の共有）は、入力の文字列を書き換えずに位置だけを変える実装なら、自動的に満たされる。N1 も同じ理由で守られる。

## Finding: ddskk は、未確定の接頭辞（単独 `n`・促音前の子音を含む）しか無いときの大文字を、送り仮名の開始にしない

- **Claim**: `skk-set-henkan-point` では、送り仮名を始める条件が次の二つのどちらかである。(a) `(not (skk-get-prefix skk-current-rule-tree))`、つまり未確定の接頭辞が無い（コメントは「`;; for KAnji, KanJIru`」、`skk.el:3009-3010`）。(b) `(/= skk-kana-start-point skk-henkan-start-point)`、つまり▽のあとに何かが確定している（3011-3016行）。`skk-set-henkan-point-subr` は、▽の直後に `skk-henkan-start-point` を置く（3311-3317行）。`skk-kana-input` は、接頭辞が始まるたびに `skk-kana-start-point` を現在位置に置く（1173-1176行）。そのため `NAka` では、接頭辞 `n` が残り、二つの点が一致する。(a)・(b) ともに偽なので、`A` は `(when normal ... (skk-kana-input))`（3099-3101行）に回り、小文字 `a` として `na`→な になる。`KKa` では、促音フラグ（2979-2981行、接頭辞と同じ文字）は立つ。それでも二つの点が一致するので送り仮名にはならず、`k` が入力されて規則 `("kk" "k" ("ッ" . "っ"))`（`skk-vars.el:781`）により「っ」+接頭辞 `k` になる。単独 `n` の規則 `("n" nil ("ン" . "ん"))`（`skk-vars.el:802`）が使われるのは `skk-kana-cleanup` のときだけで、その呼び出しは (b) の枝の中（3015行「`; for NEko`」）にしかない。さらに、直前の文字が数字のときは送り仮名にしない、という条件もある（3018-3031行）。
- **Source**: https://github.com/skk-dev/ddskk の clone（`e8bf68b`）、`ddskk/skk.el:2975-3101`、`ddskk/skk.el:1112-1200`、`ddskk/skk.el:3298-3320`、`ddskk/skk-macs.el:343-364`、`ddskk/skk-vars.el:781,802`
- **Confidence**: high
- **Why it matters here**: E2（単独 `n` は未確定）と、「促音前の子音だけ（`KKa`）は救済の対象」とする扱いを、一次ソースで裏づける。数字を含む語幹で SKK がどう振る舞うかの判断材料にもなる。

## Finding: libskk・skkeleton・AquaSKK も「確定した出力が空なら送り仮名を始めない」。libskk にはさらに追加の条件がある

- **Claim**:
  - libskk は、`is_upper && state.rom_kana_converter.output.length > 0 && !state.rom_kana_converter.can_consume(lower_code, true)` のときだけ送り仮名を始める（`state.vala:1117-1122`）。`output` は確定したかなで、未確定は `preedit` に分かれている。単独 `n` が「ん」になるのは `output_nn_if_any`（`rom-kana.vala:217-225`）が呼ばれたときで、それは送り仮名に入ったあと（`state.vala:1127`）に限られる。追加の条件 `can_consume(lower_code, preedit_only=true)` は、未確定の `preedit` がその文字を受け取れるなら送り仮名にしない、というもの（`rom-kana.vala:301-314`）。そのため、かなが1つ以上確定していても、未確定の子音が続く `KakU` のような入力は送り仮名にならない。ddskk の「`ArukU`」の例外（`skk.el:3071-3087`）にあたる挙動である。
  - skkeleton の `henkanPoint` には、`if (state.mode === "okurinasi" && state.henkanFeed.length === 0) return;` という分岐があり、コメントは「`// don't transition to okuri mode when henkan str is empty`」である（`input.ts:139-142`）。`henkanFeed` には確定したかなだけが入り（`kakuteiKana`、`input.ts:37-38`）、未確定は `feed` に分かれる。`kanaInput` は `henkanPoint` を呼んだあと、小文字で入力し直す（`input.ts:94-101`）。促音は規則 `["kk", ["っ", "k"]]`（`rom_hira.ts:109`）、単独 `n` は `["n", ["ん", ""]]`（`rom_hira.ts:129`）である。
  - AquaSKK は、`if(param.IsUpperCases() && !context_->entry.IsEmpty())` のときだけ `OkuriInput` に移る（`SKKStateComposing-inl.h:186-188`）。`entry` は `SKKComposingEditor::update` で `composing_.LeftString()` から作られる（`SKKComposingEditor.cpp:109-111`）。`composing_` に入るのは確定した `fixed` だけで、未確定の `queue` は捨てられる（`SKKComposingEditor.cpp:52-54`、`SKKInputEngine.cpp:308-315`）。
- **Source**: https://github.com/ueno/libskk の clone（`147beaf`）`libskk/state.vala:1113-1150`、`libskk/rom-kana.vala:217-314`。https://github.com/vim-skk/skkeleton の clone（`42f460d`）`denops/skkeleton/function/input.ts:21-166`、`denops/skkeleton/kana/rom_hira.ts:109,129`。https://github.com/codefirst/aquaskk の clone（`e90a04b`）`src/engine/state/SKKStateComposing-inl.h:185-188`、`src/engine/editor/SKKComposingEditor.cpp:29-111`、`src/engine/editor/SKKInputEngine.cpp:305-315`、`src/engine/entry/SKKEntry.cpp:152-154`
- **Confidence**: high
- **Why it matters here**: 4実装とも、判定の基準は「確定したかなの数」で、未確定の単独 `n` は数えない。これは feed 方式（flush しない）と一致する。libskk の追加条件（`KakU` の扱い）は、かなが1つ以上ある語幹に関わる。SC2 はその場合の現行挙動を変えないと定めているので、この milestone の対象外である。

## Finding: 本家 kiyoka/sekka `33408ff` は先頭1文字を小文字にするだけで、`HEnkan` は候補なしになる

- **Claim**: コミット `33408ff` は、`lib/henkan.nnd` で `string-downcase-first` によって先頭1文字を小文字にしてから `[a-z][A-Z]` を照合する（`AU`→`aU`→合う）。テストでは `"HEnkan"`・`"HENkan"` の期待値が `'()`（候補なし）に変わり、`"ERu"` は得る・獲る・選る になった。`emacs/sekka-henkan.el` は、このコミットでは変わっていない。
- **Source**: https://github.com/kiyoka/sekka/commit/33408ff （WebFetch で開いた。ローカルの clone は scratchpad に無かった）
- **Confidence**: medium
- **Confidence note**: （WebFetch の要約を通した読解。diff の原文は直接は見ていない）
- **Why it matters here**: INTENT の「本家は `KAnji` を救っていない」を裏づける。本家は判断材料で、準拠対象ではない。

## Assigned questions — answers

- `romaji.rs` で「完成したかなが1文字以上か」を判定する最小の方法（既存の `romaji_to_kana`／バッファ判定の再利用で足りるか）。 → **`romaji_to_kana` も `is_strictly_convertible` も、そのままでは足りない。** `romaji_to_kana` は `flush` で単独 `n` を「ん」にするので E2 を破る（`romaji.rs:74-87,254-266`）。`is_strictly_convertible` は変換できるかを答える関数で、かなの数は答えない（`romaji.rs:193-247`）。**最小の方法は、既存の `pub` な `RomajiConverter::new()`／`feed` を `flush` せずに使うこと**で、`romaji.rs` は変更しなくてよい。たとえば `conversion.rs` の `analyze_input` の `(true, Some(pos))` の枝で、語幹 `raw_input[..pos]` を1文字ずつ `feed` し、どれも空を返さなければ救済の対象とする。この判定は SKK 4実装の「確定した出力」と一致し、`k`・`sh`・`ky`・`ch`・`ts`・単独 `n` は 0、`kk`（っ）・`nn`・`n'`（ん）は 1以上になる（上の Finding とソース）。救済するときは `raw_input` を書き換えず、`pos` より後ろにある次の大文字の位置を `okuri_position` にする。次の大文字が無ければ `None`、つまり `KanjiConvert` にする。これで `KAnJi` は位置 3、`KAnji` は `None`、`KANJI` は位置 2（`KaNJI` と同じ）になる。SC4・E6 は、この方式なら自動的に満たされる（`context.rs:1410-1440`）。SC3 も同じ変更で満たされる（`analyze_input` を呼ぶのは `context.rs:1413` だけで、ガイドと `/` 区切りもここに届く）。**decide が決めることは2点**。(1) 規則に当たらずに素通しされた文字（`xn` の `x`、数字、`q` など）を「完成したかな」に数えるか。「出力が空でないか」で数えれば、これらは救済されない。「出力に ASCII 以外の文字があるか」で数えれば救済される。ddskk は直前の文字が数字なら送り仮名にしないので、後者に近い（`skk.el:3018-3031`）。(2) 判定し直した結果、次の語幹もまた0かなになるとき（たとえば `KSHIneru`。語幹 `ks` は (1) の数え方によって 0 にも 1 にもなる）、規則をもう一度当てるか。E3 は「最初の1文字だけ」と定めている。

## Dead ends

- 本家 kiyoka/sekka のローカルの clone（指示にあった `scratchpad/kiyoka/sekka`）— このディレクトリは存在しなかった。代わりに GitHub のコミットページを WebFetch で読んだ。
- `romaji_to_kana(stem)` の結果に非 ASCII 文字があるかで判定する案 — 語幹 `n` が「ん」になるので E2 を破る。`stem == "n"` を特別扱いすれば通るが、`flush` の規則と二重に持つことになり、ずれる危険がある（INTENT Risks）。
- 既存のテストで、救済の対象になる入力（2文字目が大文字で、語幹がかな0）を探した。`libsekka/src`・`e2e`・`fcitx5-sekka/test` を grep したが、該当する入力は無かった。SC2 で期待値が変わるテストは見つからなかった。
