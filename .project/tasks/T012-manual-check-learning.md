---
id: T012
title: 手順書の M024 の確認の表に学習の注を足し、期待を学習で変わらない書き方（その時の第1候補・ヒントのキーを打つ前の表示）に直す（DOCS-AUDIT #9）
wave: 6
deps: [T007]
status: done
agent: build_T012
base: 059dd1ff51539a72db46b43ffa7f78fe29760b1a
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T012 — 手順書の M024 の確認の表に学習の注を足し、期待を学習で変わらない書き方（その時の第1候補・ヒントのキーを打つ前の表示）に直す（DOCS-AUDIT #9）

## Context

- docs-audit の patch mode。対象は `.project/research/DOCS-AUDIT.md` の Remediation queue #9 だけ。
- Remediation queue #9（そのまま）: `| 9 | windows-sekka/docs/manual-check.md | M024 の確認の表の期待が学習の無いユーザー辞書を前提に特定の語を第1候補として書く（M024-SC3-3 ほか） | stale | fix-doc | 準備に「確定は学習し第1候補が変わる。表の語は空のユーザー辞書での例」の注を足し、期待を語でなく「その時の第1候補」「ヒントのキーを打つ前の表示」で書く。M024-SC3-3 は「Esc で `Kandou` + Ctrl-J で出た第1候補に戻る」 |`
- 主張の行（`## Doc: windows-sekka/docs/manual-check.md`、そのまま）: `| M024 の確認の表の期待が特定の語を第1候補として書く（M024-SC3-3「Esc で …… 感動 に戻る」、M024-SC3-2・SC2-9 の「（感動）」「（漢字 の表示中）」、M024-SC1-1「先頭（漢字）」、M024-SC2-7「Ctrl-A で 漢字」、M024-SC4-1「Ctrl-J の後の 漢字」） | feature | stale | 2026-12-10 利用者の指摘。確定は学習する: libsekka/src/context.rs:956 `record_selection`、学習した語が先に並ぶ: libsekka/src/candidate.rs:159（`last_selected` を先に比べる）、ヒントでの確定も本体の読みで学習する: fcitx5-sekka/README.md:191。表の順に打つと M024-SC3-1・SC3-2 で 間道 を学習し、M024-SC3-3 の `Kandou` + Ctrl-J は 間道 を出すので期待「感動 に戻る」が外れる。M024-SC1-1・SC1-2 の確定も かんじ の並びを変える。生成したかな（Ctrl-U・Ctrl-I・Ctrl-K）は学習しない（fcitx5-sekka/README.md:75） |`
- User rulings #9（そのまま）: `| 9 | fix-doc | "1"（選択肢「手順書を直す (推奨)」への返答。提示した文言: 「1（手順書を直す patch を通す: 期待を「その時の第1候補」に書き換え、準備に学習の注を足す）」） | T012 |`
- 手順書 `windows-sekka/docs/manual-check.md` は T007（wave 2、done）が `## M024 の確認の表`（M024-SC1-1〜M024-E14 の20行）と M024 の記録欄を足したもの。表は「各行は、前の行の確定が終わった空のプリエディットから始める」と書き、上から順に打つ前提なので、前の行の確定の学習が後の行の第1候補を変える。

## Approach

- 直すのは `## M024 の確認の表` の節（見出しの行の次から `## 記録欄` の見出しの前まで）だけ。`## M024 の確認の表` の見出しまでの部分（準備 1〜6・M023 の確認の表）と `## 記録欄` から後ろ（M023・M024 の記録欄・前提の記録）は1バイトも変えない（Verify が HEAD の e96f261 と比べる）。そのため学習の注は準備 6 でなく、M024 の表の前の説明の段落（「手確認ではフル辞書…を使うので、候補の並びそのものは辞書による。」の辺り）に置く。
- 注に書くこと: 確定（Enter・ラベルのキー・クリック・ヒントでの確定・次の打鍵での確定）はユーザー辞書に学習され、同じ読みの第1候補が変わる。表に書いた語（漢字・感動 など）は空のユーザー辞書（`%APPDATA%\Sekka\user-dict.db` が無い状態）での例で、期待は「その時の第1候補」に対して判定する。生成したかな（Ctrl-U・Ctrl-I・Ctrl-K）の確定は学習しない（fcitx5-sekka/README.md:75）。文言は「学習」と「空のユーザー辞書」の語を含める（Verify が見る）。
- 行の書き直し（各行が確かめること自体は変えない。id・手順の打鍵・列の数は変えない）:
  - M024-SC3-3: 手順の「（感動）」を語でない書き方（例「（第1候補の表示）」）に、期待を「Esc でヒントのキーを押す前の表示（`Kandou` + Ctrl-J で出た第1候補）に戻る（変換対象の下線）。何も確定しない。Enter でその候補が確定して改行が入る」の趣旨に。行に「感動」を残さない。
  - M024-SC3-2: 手順の「（感動）」と期待の「（感動 は確定しない）」を、`Kandou` + Ctrl-J で出た第1候補のことと分かる書き方に。間道 の期待（ヒント `aida` で絞った結果）はそのまま。行に「感動」を残さない。
  - M024-SC2-9: 「（第1候補 漢字 の表示中、…）」を「（第1候補の表示中、…）」の趣旨に。Ctrl-K → カンジ・Enter で カンジ が確定 の期待はそのまま（生成したかなは読みから作るので学習で変わらない）。
  - M024-SC1-1: 「1ページ目の先頭（漢字）を選んでいる」を「先頭（その時の第1候補）」の趣旨に。
  - M024-SC2-7: 「Ctrl-A で 漢字 の候補に」を、Ctrl-L の前に選んでいた候補（その時の第1候補）に戻ることと分かる書き方に。libsekka の Ctrl-A の意味（fcitx5-sekka/README.md の選び直しの操作表）と食い違わないこと。
  - M024-SC4-1: 「Ctrl-J の後の 漢字（変換対象）」「確定した 漢字 には」を第1候補・確定した候補の書き方に。下線の期待はそのまま。
  - M024-SC4-2: 「`N` を打った時点で 漢字 が確定する」を第1候補の書き方に。ガイドの `[日本語]` の形の説明は例として残してよい。
  - ほかの M024 の行でも、前の行の確定の学習で外れうる固定の語が期待にあれば同じ趣旨で直す。M024-SC2-8 の Ctrl-U → かんじ・Ctrl-I → カンジ・Ctrl-K → カンジ・Ctrl-L → Kanji・Ctrl-E → Ｋａｎｊｉ は学習で変わらないので変えない。
- 文書は日本語（憲章: 公開サブツリーのコメントは英語だが、この手順書は日本語の文書）。表の行は1行のまま（Markdown の表を崩さない）。
- この file は T007 の files にもある。T007 の Verify（行 id・`同じ artifact`・M002/M005/M006 が無いこと・M027/M028・M023 の SC3-1 の行）を壊さない。

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. `## M024 の確認の表` の節に、確定が学習して第1候補が変わること・表の語は空のユーザー辞書での例であること・生成したかなは学習しないことの注がある（「学習」「空のユーザー辞書」の語を含む）。
2. M024-SC3-3 の期待が「ヒントのキーを押す前の表示（`Kandou` + Ctrl-J で出た第1候補）に戻る」の趣旨で、行に「感動」が無い。M024-SC3-2 の行にも「感動」が無く、間道 の期待は残る。
3. M024-SC1-1 に「先頭（漢字）」、M024-SC2-7 に「Ctrl-A で 漢字」、M024-SC2-9 に「第1候補 漢字」、M024-SC4-1 に「Ctrl-J の後の 漢字」、M024-SC4-2 に「漢字 が確定」が無く、それぞれ同じことを「その時の第1候補」などの相対の書き方で確かめる。
4. M024-SC2-8 の `Ctrl-K → カンジ` と M024-SC2-9 の `カンジ が確定` は残る。M024 の行の id の並び（20行）は HEAD と同じ。
5. `## M024 の確認の表` の見出しまで（M023 の行を含む）と `## 記録欄` から後ろは HEAD（e96f2617cc07b319885413e47907a3008aad98d2）とバイト単位で同じ。
6. T007 の Verify も通る（この file を共有するため）。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && O="$(git show e96f2617cc07b319885413e47907a3008aad98d2:windows-sekka/docs/manual-check.md)"; N="$(cat windows-sekka/docs/manual-check.md)"; pre() { sed -n '1,/^## M024 の確認の表$/p'; }; post() { sed -n '/^## 記録欄$/,$p'; }; sec() { sed -n '/^## M024 の確認の表$/,/^## 記録欄$/p'; }; ids() { grep -oE '^\| *M024-[A-Z0-9-]+ *\|'; }; row() { printf '%s\n' "$N" | sec | grep -E "^\| *$1 *\|"; }; [ "$(printf '%s\n' "$O" | pre)" = "$(printf '%s\n' "$N" | pre)" ] || { echo "text before the M024 table changed (M023 rows)"; exit 1; }; [ "$(printf '%s\n' "$O" | post)" = "$(printf '%s\n' "$N" | post)" ] || { echo "record section changed"; exit 1; }; [ "$(printf '%s\n' "$O" | sec | ids)" = "$(printf '%s\n' "$N" | sec | ids)" ] || { echo "M024 row ids changed"; exit 1; }; S="$(printf '%s\n' "$N" | sec)"; printf '%s\n' "$S" | grep -qF '学習' || { echo "no learning note"; exit 1; }; printf '%s\n' "$S" | grep -qF '空のユーザー辞書' || { echo "no empty-user-dictionary note"; exit 1; }; R="$(row M024-SC3-3)"; printf '%s\n' "$R" | grep -qF '第1候補' && ! printf '%s\n' "$R" | grep -qF '感動' || { echo "M024-SC3-3 still fixes 感動"; exit 1; }; ! row M024-SC3-2 | grep -qF '感動' || { echo "M024-SC3-2 still fixes 感動"; exit 1; }; row M024-SC3-2 | grep -qF '間道' || { echo "M024-SC3-2 lost 間道"; exit 1; }; ! row M024-SC1-1 | grep -qF '先頭（漢字）' || { echo "M024-SC1-1 still fixes 漢字"; exit 1; }; ! row M024-SC2-7 | grep -qF 'Ctrl-A で 漢字' || { echo "M024-SC2-7 still fixes 漢字"; exit 1; }; ! row M024-SC2-9 | grep -qF '第1候補 漢字' || { echo "M024-SC2-9 still fixes 漢字"; exit 1; }; ! row M024-SC4-1 | grep -qF 'Ctrl-J の後の 漢字' || { echo "M024-SC4-1 still fixes 漢字"; exit 1; }; ! row M024-SC4-2 | grep -qF '漢字 が確定' || { echo "M024-SC4-2 still fixes 漢字"; exit 1; }; row M024-SC2-8 | grep -qF 'Ctrl-K → カンジ' && row M024-SC2-9 | grep -qF 'カンジ が確定' || { echo "generated-kana expectations lost"; exit 1; }; echo ok
```
<!-- fix-doc の確かめ（DOCS-AUDIT の主張の再確認）: 学習の注があり、主張の行が挙げた固定の語の期待が無くなり、M023 の部分と記録欄が HEAD のままであること。比べる元は patch を開いた時の HEAD e96f261 の固定の SHA（landing の後の HEAD は自分のコミットなので使わない）。T007 の Verify（この file を共有）は orchestrator が別に走らせる。 -->

Heavy: no

## Log

- 2026-12-10 — created by planner（docs-audit patch mode、DOCS-AUDIT #9）
- 2026-12-10 — build_T012: `## M024 の確認の表` の説明の段落の後に学習の注（確定は学習し第1候補が変わる・ヒントでの確定も本体の読みで学習・表の語は空のユーザー辞書 `%APPDATA%\Sekka\user-dict.db` が無い状態での例・生成したかなは学習しない）を足した。M024-SC1-1・SC2-7・SC2-9・SC3-2・SC3-3・SC4-1・SC4-2 の固定の語（漢字・感動）を「その時の第1候補」「`Kandou` + Ctrl-J で出た第1候補」「確定した候補」に書き換えた。行の id・手順の打鍵・列は不変、SC2-8・SC2-9 の生成したかなの期待と SC3-1・SC3-2 の 間道 は残した。Verify（dispatch_driver verify）: pass（`ok`）。T007 の Verify の文書の部分（行 id・同じ artifact・M00[256] 無し・M027/M028・SC3-1）を手で確かめ ok（cargo の部分は未実行、文書だけの変更）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-09 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.88s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/d4589abc81e78628/out/sekka_server-d4589abc81e78628)
       Running unittests src/main.rs (target/debug/build/sekka-server/333a6a3f3c327392/out/sekka_server-333a6a3f3c327392)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/ac49286aa8c6f0b7/out/appcontainer-ac49286aa8c6f0b7)
       Running tests/candidates.rs (target/debug/build/sekka-server/28261e2385a127aa/out/candidates-28261e2385a127aa)
       Running tests/sessions.rs (target/debug/build/sekka-server/527baa8e2b4cb758/out/sessions-527baa8e2b4cb758)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/1e9ce1176f5ddf05/out/sekka_tip-1e9ce1176f5ddf05)
       Running tests/client.rs (target/debug/build/sekka-tip/66023eeb1f213094/out/client-66023eeb1f213094)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
