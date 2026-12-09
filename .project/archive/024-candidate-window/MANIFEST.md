# Archive — 024-candidate-window

Milestone: candidate-window
Shipped: 2026-12-10
Final verdict: all criteria met; project verify passed
Waves: 7  Tasks: 13 done / 13 total  Review cycles used: 1/4/1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:162-163,197-207、https://github.com/YuSabo90002/sekka-workspace/pull/26#issuecomment-7562322916、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4 の項、exit 0）、windows-sekka/server/src/session.rs:170-217、windows-sekka/tip/src/tsf/candidate_ui.rs:133-137,204-209、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md |
| メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:164-172,197-207、https://github.com/YuSabo90002/sekka-workspace/pull/26#issuecomment-7562322916、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4 の項、exit 0）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md |
| メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる（Windows のヒントのキーは、M026 の設定までサーバの定数 `;` を接続ごとに libsekka に渡す）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:173-175,197-207、https://github.com/YuSabo90002/sekka-workspace/pull/26#issuecomment-7562322916、libsekka/src/context.rs:552、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4 の項、exit 0）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md |
| メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目（表示属性）が違い、リアルタイムのガイドが出て時間で消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:176-180,197-207、https://github.com/YuSabo90002/sekka-workspace/pull/26#issuecomment-7562322916、windows-sekka/server/src/main.rs:38、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4 の項、exit 0）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md |
| Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:178,197-207、https://github.com/YuSabo90002/sekka-workspace/pull/26#issuecomment-7562322916、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md |
| fcitx5-sekka が新しい入口とページ・ラベル・sticky とヒントのキーの関数に乗り換えた後で、`fcitx5-sekka/src/` に次の判断が残っていない: 変換キーの集合との比較（変換キーの判定）、`space_is_trigger`、SandS の Space の先回し、sticky・ヒントのキーの修飾付きを 0 に落とす判断、候補のページの先頭・件数の計算とラベルの組み立て（最終レビューがこの5つを `fcitx5-sekka/src/` で探し、該当する処理が libsekka の関数の呼び出ししか無いことを確かめる）。そのうえで `e2e/` の既存のテストが期待値を変えずに全部通り、Linux の既存の CI のジョブが緑のまま。 | met | fcitx5-sekka/src/sekka.cpp:122-171,818-841、fcitx5-sekka/src/sekkacandidatelist.cpp:40-100、fcitx5-sekka/src/sekka.h:67、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272 |
| `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（df137f4）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md |
| libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、`windows-sekka/Cargo.lock` の sekka の版も同じ版に合って Windows の CI が `--locked` で通る（`tools/bump_version.py` がこれを書き換える。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く）。libsekka の日英の README に C ABI の節があり、この milestone で足した関数と M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が同じ内容で書かれている。 | met | libsekka/Cargo.toml:3、fcitx5-sekka/CMakeLists.txt:2,29、windows-sekka/server/Cargo.toml:18、windows-sekka/tip/Cargo.toml:36、windows-sekka/tsf-testhost/Cargo.toml:16、tools/bump_version.py:9-10、libsekka/README.md:56、libsekka/README.en.md:67、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- plan/build-recovery-e22e39c4e145701f32e4523faa7c3381e1f4f0c7/review/wave-1.cycle1.md
- plan/build-recovery-e22e39c4e145701f32e4523faa7c3381e1f4f0c7/review/wave-2.cycle1.md
- plan/build-recovery-e22e39c4e145701f32e4523faa7c3381e1f4f0c7/review/wave-3.cycle1.md
- research/DOCS-AUDIT.md
- research/RESEARCH.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- research/evidence-domain.md
- research/evidence-similar.md
- review/FINAL.md
- review/PATCH-FINDINGS.md
- review/final-gap-1.md
- review/final-gap-2.md
- review/final-gap-3.md
- review/final-gap-4.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-2.cycle2.md
- review/wave-2.cycle3.md
- review/wave-2.cycle4.md
- review/wave-3.cycle1.md
- review/wave-6.cycle1.md
- review/wave-7.cycle1.md
- tasks/T001-constitution-6-2-1.md
- tasks/T002-libsekka-page-key-state-abi.md
- tasks/T003-protocol-v2-server.md
- tasks/T004-tip-candidate-window.md
- tasks/T005-fcitx5-retrofit.md
- tasks/T006-libsekka-readme-c-abi.md
- tasks/T007-tip-display-attr-guide-manual-check.md
- tasks/T008-bump-0-14-0.md
- tasks/T009-cbindgen-type-names.md
- tasks/T010-fix-wave-2-cycle-2.md
- tasks/T011-fix-wave-2-cycle-3.md
- tasks/T012-manual-check-learning.md
- tasks/T013-manual-check-record.md

## Notes

- none
