# Review — wave 6, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

## T012 — 手順書の M024 の確認の表に学習の注を足し、期待を学習で変わらない書き方（その時の第1候補・ヒントのキーを打つ前の表示）に直す（DOCS-AUDIT: pass

検査方式: orchestrator が書く verify-only。証拠は landing c90789785968d8ec8d191c80d7ace88bb2dc6f8b（base 059dd1ff51539a72db46b43ffa7f78fe29760b1a）の orchestrator の isolated Verify（`dispatch_driver.py finish` の再実行、exit 0、ledger に記録、checkpoint 9a47a99）と、同じ landing での T007 の Verify の再実行（regressions、exit 0）。`git diff --stat 059dd1f c907897` は `windows-sekka/docs/manual-check.md`（22行）と task file だけ。

- ✅ T012/AC1 — Verify（exit 0）が `## M024 の確認の表` の節に「学習」「空のユーザー辞書」があることを確かめた。注は表の直前にあり、確定（Enter・ラベルのキー・クリック・ヒントでの確定・次のキーでの確定）が学習して第1候補が変わること、ヒントでの確定は本体の読みで学習すること、生成したかな（Ctrl-U・Ctrl-I・Ctrl-K）は学習しないことを書く。
- ✅ T012/AC2 — Verify が M024-SC3-3 の行に「第1候補」があり「感動」が無いこと、M024-SC3-2 に「感動」が無く「間道」が残ることを確かめた。SC3-3 の期待は「Esc でヒントのキーを押す前の表示（`Kandou` + Ctrl-J で出た第1候補）に戻る」。
- ✅ T012/AC3 — Verify が SC1-1「先頭（漢字）」・SC2-7「Ctrl-A で 漢字」・SC2-9「第1候補 漢字」・SC4-1「Ctrl-J の後の 漢字」・SC4-2「漢字 が確定」の不在を確かめた。各行は「その時の第1候補」「確定した候補」の相対の書き方で同じことを確かめる。SC2-7 の Ctrl-A は libsekka の `select_kanji`（`libsekka/src/context.rs:1818`、候補の中の最初の漢字の候補へ移る）に合い、大文字で始まる `Kanji` の候補は漢字の候補が先に並ぶ（学習した語も漢字）ので、「その時の第1候補」と一致する。
- ✅ T012/AC4 — Verify が SC2-8 の `Ctrl-K → カンジ` と SC2-9 の `カンジ が確定` が残ること、M024 の行の id の並びが e96f261 と同じ（20行）ことを確かめた。
- ✅ T012/AC5 — Verify が `## M024 の確認の表` の見出しまで（M023 の行を含む）と `## 記録欄` から後ろが e96f2617cc07b319885413e47907a3008aad98d2 と同じことを確かめた。
- ✅ T012/AC6 — 同じ landing で T007 の Verify を orchestrator が再実行し exit 0（`dispatch_driver.py finish` の regressions）。
- ✅ T012/IF1 — Interface contract は `None`。diff は declared file と task file の Log・記録欄だけ。

Warnings (non-blocking):
- 手確認（作者）はこの直した表で行う。

Contract violations (blocking):
- none

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: none
