# Archive — 021-post-conversion-hint

Milestone: post-conversion-hint
Shipped: 2026-12-07
Final verdict: all criteria met; project verify passed
Waves: 2  Tasks: 3 done / 3 total  Review cycles used: 1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 第1候補の表示からのヒント（キー入力）: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou` Ctrl-J（プリエディット 感動）→ `;` でプリエディットが `Kandou;` になり何も確定しない → `aida` で `Kandou;aida` → Ctrl-J で第1候補「間道」、もう一度 Ctrl-J で開く候補ウィンドウの候補（並びとページを含む）は `Kandou;aida` + Ctrl-J + Ctrl-J と同じ。`Wa` Ctrl-J `;heiwa` Ctrl-J の第1候補は「和」。ヒントのローマ字の大文字と小文字は区別しない（`Kandou` Ctrl-J `;Aida` Ctrl-J も「間道」）。`/` で区切った後の本体（`Linux/Nihongo` Ctrl-J → Linux が確定して 日本語 を表示）で `;` を押すと、残っていた `/Nihongo` に `;` を足した入力に戻る（`Linux` は確定済みのまま）。 | met | .project/build/verify-ledger.jsonl（commit 8546bd0c5a37cc818d3ccecb625c0afe74d74339）、.project/review/final-gap-1.md、e2e/test_hint_after_conversion.py:286-378 |
| 選び直しからのヒント（キー入力）: `Kandou` Ctrl-J Ctrl-J（候補ウィンドウが開いている）→ `;` で候補ウィンドウが閉じ、プリエディットが `Kandou;` になり何も確定しない → 続けて打つ `aida` はラベル（既定 `a s d f j k l`）として働かずローマ字になり `Kandou;aida` → Ctrl-J で第1候補「間道」（候補ウィンドウは閉じている）。ページを移った後（Ctrl-N）や2つ目以降の候補を選んでいるときの `;` も同じ。Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えた後の `;` も、元のローマ字 `Kandou;` に戻る。 | met | .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:379-433 |
| 取消（キー入力）: 第1候補の表示から `;` `ai` まで打った（プリエディット `Kandou;ai`）ところで Esc を押すと、プリエディットが `;` を押す前の 感動 に戻り、何も確定せず、Esc はアプリへ渡らない。Ctrl-G も同じ。選び直しから `;` を押していたときは、選び直しを始める前の第1候補（感動）の表示に戻る（選び直し中の Esc と同じ）。Ctrl-U・Ctrl-I・Ctrl-K で替えていたときは替えた表示（カンドウなど）に戻る。戻った後の Esc は、今の第1候補の表示の Esc と同じに働く。BackSpace は1文字ずつ消し（`Kandou;ai` → `Kandou;a` → `Kandou;` → `Kandou`）、`;` を消した後は `;` を押す前の表示を覚えておらず、Esc は今のローマ字入力と同じく `Kandou` を文字のまま確定して Esc をアプリへ渡す。 | met | .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:434-495 |
| 0件と働く範囲（キー入力）: `Kandou` Ctrl-J の後の `;heiwa`（重なる字が無い）・`;xyzq`（見出しが無い）・`;`（ヒントが空）・`;aid`（打ちかけ）・`;ai;da`（区切りがもう1つ）+ Ctrl-J は、どれも `Kandou` + Ctrl-J と同じ候補になる。ヒントを付けられない本体（先頭が小文字の `kandou`、送り仮名ありの `OkonaU`、接尾辞の `>teki`）を Ctrl-J で変換した後の `;` `aida` Ctrl-J は、レビュー対象の base（`5b3afa7`）と同じ出力（CommitString とプリエディット）になる。`StickyShiftKey` を `HintKey` と同じキーにしたときも、base と同じ出力になる（sticky shift が優先）。 | met | .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:496-557 |
| 表示・学習・フォーカス（キー入力）: `;` の後に打っている途中のプリエディットは打ったとおりのローマ字（`Kandou;aida`）。Ctrl-J から30秒の間に打っているときのガイドには絞り込んだ第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習と、選び直し中の Ctrl-R の単語登録の読みは本体の読み（かんどう）だけを使い、ヒントの読みやつながった読みはユーザー辞書に入らない。`Kandou;ai` まで打ったところで、同じアプリの中で入力メソッドを切り替えたときや明示的なリセット（D-15）では `;` を押す前の表示（感動）が確定し、`Kandou;ai` は出ない。別のアプリへ移りうる本当のフォーカスの移動（D-14）では、第1候補の表示のときと同じく何も確定しない（C1）。 | met | .project/build/verify-ledger.jsonl（commit 8546bd0）、e2e/test_hint_after_conversion.py:558-644、fcitx5-sekka/src/sekka.cpp:217-241,498-510 |
| README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の「ヒントによる候補の絞り込み」に、変換した後のヒント（第1候補の表示・選び直しの両方、`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 の例）、取消（Esc・Ctrl-G・BackSpace の戻り先）、働く範囲とフォーカスが移ったときの扱いが書かれ、選び直し中のキーの説明（「表に無いキーは確定してから入る」）と食い違わない。日英は同じ内容。 | met | fcitx5-sekka/README.md:59-61,169,175,199-219、fcitx5-sekka/README.en.md:65-68,200-201,207,238-266、.project/review/wave-2.cycle1.md |
| 版は変わらない（libsekka・fcitx5-sekka とも 0.12.1、SONAME `libsekka.so.0.12`）。既存のテストの期待値は変えない。唯一の例外は、Ctrl-J の後のヒントのキー（第1候補の表示・選び直しでの `;`）が表示中の語を確定するという今の動きを固定しているテストで、plan がその箇所を打鍵する箇所から探して task の files に並べたものだけを、この milestone の動きに書き換えてよい。project Verify（M020 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | libsekka/Cargo.toml:3、fcitx5-sekka/CMakeLists.txt:2、.project/build/verify-ledger.jsonl（commit 8546bd0c5a37cc818d3ccecb625c0afe74d74339）、.project/review/final-gap-1.md |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/PATCH-FINDINGS.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- tasks/T001-libsekka-hint-after-conversion.md
- tasks/T002-e2e-readme-hint-after-conversion.md
- tasks/T003-restore-readme-baseline-lines.md

## Notes

- none
