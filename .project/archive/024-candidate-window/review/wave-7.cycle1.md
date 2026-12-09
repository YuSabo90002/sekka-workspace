# Review — wave 7, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

## T013 — 手順書の「M024 の記録」欄と M024 の確認の表の「合否」列に作者の手確認の記録（2026-12-10・26200.8037・run 48338862272・20行すべて合）を書き写す（final review P001〜P005）: pass

検査方式: orchestrator が書く verify-only。証拠は landing b3907a7921e5772d06b1d14c9131a68f7c3ebec0（base 6b4e50b321b3c58e807baf70d3fe8a28ec1b9ada）の orchestrator の isolated Verify（`dispatch_driver.py finish` の再実行、sidecar gsd-path-verify/task-t013-verify、exit 0、stdout `ok`、ledger に記録、checkpoint 26730bd）と、同じ landing での T007 の Verify の再実行（regressions、exit 0）。`git diff --stat 6b4e50b b3907a7` は `windows-sekka/docs/manual-check.md`（27行の入れ替え）と task file だけ。

- ✅ T013/AC1 — Verify が `### M024 の記録` の節に 2026-12-10・26200.8037・actions/runs/48338862272・32f4fec・47939244866・c907897・#26 と、項目「- 日付:」「- Windows のビルド番号」「- 確かめた PR:」「- 気づいたこと:」があり、表の行を写していないことを確かめた。M023 の行は「確かめ直していない」と書いてある。
- ✅ T013/AC2 — Verify が M024 の表の20行（M024-SC1-1〜M024-E14、held-out の M024-E8・M024-E9 を含む）の末尾がすべて `| 合 |  |` であることを確かめた（SC1〜SC5 の手確認の合否、作者の記録 2026-12-10）。
- ✅ T013/AC3 — Verify が、M024 の合否の欄を空に戻し `### M024 の記録` の欄を除いた文書が c90789785968d8ec8d191c80d7ace88bb2dc6f8b とバイト単位で同じこと、`M00[256]` が無いこと、学習の注（空のユーザー辞書）が残ることを確かめた。
- ✅ T013/AC4 — task file が `supersedes: [T012]` を持ち、T012 の回帰の Verify は superseded として退いた（task Log）。同じ landing で T007 の Verify を orchestrator が再実行し exit 0。
- ✅ T013/AC5 — 製品の差分は `windows-sekka/docs/manual-check.md` だけ（他は task file の Log・状態）。
- ✅ T013/IF1 — Interface contract は `None`。
- ✅ SC1 / SC2 / SC3 / SC4 / SC5 — 手順書の記録欄と合否の列に作者の手確認（2026-12-10、25H2・26200.8037、run 48338862272）が残った。PR のコメントへの貼り付けは作者が行い、最終レビューで確かめる。

Warnings (non-blocking):
- coder の報告: 手元の pre-tool ガードが Verify の変数の引数を拒んだため、coder は固定のパスに置き換えて走らせた。正の証拠は orchestrator の sidecar での Verify（そのままの文、exit 0）。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ T013/AC1・AC2: 手順書の `M024-SC1-1`・`M024-SC1-2` の合否が `合`、`### M024 の記録` に作者の記録（2026-12-10、25H2・26200.8037、run 48338862272・32f4fec、表の版 c907897、PR #26）。isolated Verify exit 0（b3907a7）。E1・E2（held-out）と N1・N4（judgment）は wave 2 の証拠のまま。PR へのコメントは作者が貼り、最終レビューで確かめる。

### SC2 — メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ T013/AC1・AC2: `M024-SC2-1`〜`M024-SC2-9` の合否が `合`、記録欄に作者の記録（メモ帳と Edge）。isolated Verify exit 0（b3907a7）。E5・E6（held-out）は wave 2 の証拠のまま。

### SC3 — メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる（Windows のヒントのキーは、M026 の設定までサーバの定数 `;` を接続ごとに libsekka に渡す）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ T013/AC1・AC2: `M024-SC3-1`〜`M024-SC3-3` の合否が `合`（SC3-3 は T012 で直した「その時の第1候補」の書き方）、記録欄に作者の記録。isolated Verify exit 0（b3907a7）。E7（held-out）と N7（judgment）は wave 2 の証拠のまま。

### SC4 — メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目（表示属性）が違い、リアルタイムのガイドが出て時間で消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ T013/AC2: `M024-SC4-1`・`M024-SC4-2` と held-out の `M024-E8`・`M024-E9` の合否が `合`（E8・E9 の作者の記録がそろった）、記録欄に作者の記録。isolated Verify exit 0（b3907a7）。N2（judgment）は wave 2 の証拠のまま。

### SC5 — Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ T013/AC1・AC2: SC5 の行（`M024-SC5-1`、`M024-E14` を含む）の合否が `合`、記録欄に M024-E14 の間だけ M023 のサーバ（run 47939244866、プロトコル版 1）を使ったことを記録。isolated Verify exit 0（b3907a7）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: none
