---
id: T013
title: 手順書の「M024 の記録」欄と M024 の確認の表の「合否」列に作者の手確認の記録（2026-12-10・26200.8037・run 48338862272・20行すべて合）を書き写す（final review P001〜P005）
wave: 7
deps: [T012]
status: done
agent: build_T013
base: 6b4e50b321b3c58e807baf70d3fe8a28ec1b9ada
worktree: null
task_branch: null
supersedes: [T012]
files:
  - windows-sekka/docs/manual-check.md
---

# T013 — 手順書の「M024 の記録」欄と M024 の確認の表の「合否」列に作者の手確認の記録を書き写す（final review P001〜P005）

## Context

- final review の patch mode。hand-off は `.project/review/PATCH-FINDINGS.md`（P001〜P005、Locator SC1〜SC5、出どころ `.project/review/FINAL.md`）。5件はどれも「作者の記録が手順書の記録欄と PR に無い」で、直す場所は同じ1つの file（`windows-sekka/docs/manual-check.md`）の同じ2か所（「M024 の記録」欄と M024 の確認の表の「合否」列）なので、1つの task にまとめた（wave 7 の Goal）。各 finding のそのままの文は下の `## Review findings`。
- 利用者の裁定（2026-12-10、STATE.md に記録、そのまま）: 「手順書と PR の両方 (recommended)」。手順書の「### M024 の記録」欄と M024 の表の「合否」列を文書だけの patch task（この task）で埋める。PR のコメントへの記録の貼り付けは作者が自分のアカウントで別に行い、この task でも agent の作業でもない。
- 作者の記録（オーケストレーターが中継したもの。事実はこのとおりに写す）:
  - 日付: 2026-12-10
  - Windows のビルド番号（`winver`）: 25H2（OS ビルド 26200.8037）。M023 と同じ。
  - CI の run の URL（artifact を取った run）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272 （head 32f4fec、T010・T011 を含む）。`sekka_tip.dll` と `sekka-server.exe` は同じ artifact（`windows-sekka-x64`）から取った。ただし M024-E14 のサーバだけは、わざと M023 の版（プロトコル版 1、https://github.com/YuSabo90002/sekka-workspace/actions/runs/47939244866 の artifact）を使った（表の M024-E14 の手順どおり）。
  - 確認表の版: c907897（T012 で学習の注を足し、期待を相対の書き方にした表）。32f4fec と c907897 の製品の差分は手順書（T012）だけで、バイナリは同じ。
  - 確かめた PR: PR #26（`wip/m024-ci` の draft PR、Windows の CI を回したもの）。milestone の PR はまだ無く、統合で作る（「統合で作る milestone の PR」と書いておく）。
  - 各行の合否: M024 の確認の表の20行（M024-SC1-1・SC1-2・SC2-1〜SC2-9・SC3-1〜SC3-3・SC4-1・SC4-2・SC5-1・E8・E9・E14）すべて 合。利用者の言葉（そのまま）: 「全部合格」。
  - 「確認の表」（M023）の行の確かめ直し: なし。
  - 気づいたこと: 表を上から順に打つと前の行の確定が学習され第1候補が変わるので、期待を「その時の第1候補」で書くように手順書を直した（T012）。
- 今の手順書（HEAD は c907897 と同じ内容）では、M024 の表の各行の末尾が `|  |  |`（合否・備考が空）、`### M024 の記録` の欄の各項目（日付・Windows のビルド番号・CI の run の URL・確かめた PR・各行の合否・M023 の行の確かめ直し・気づいたこと）は `:` の後が空。

## Approach

- 変えるのは2か所だけ: (1) `## M024 の確認の表` の20行の「合否」の欄（各行の末尾の `|  |  |` を `| 合 |  |` にする。備考の欄は空のまま）、(2) `### M024 の記録` の見出しから `## 前提の記録` の見出しの前までの欄（各項目の `:` の後に上の事実を書く）。ほかは1バイトも変えない（M023 の確認の表・`### M023 の記録`（空のまま。M023 は PR #24 のコメントで記録した）・`## 前提の記録` の表・M024 の表の手順と期待の欄・学習の注）。
- 記録の欄の項目の名前（`- 日付:` など）と、欄の説明の文（「作者が記入する。…」）は残し、値を足す書き方にする。`- 各行の合否:` の項目は「上の「M024 の確認の表」の「合否」の欄に書く（表ごと PR に貼る）」の文を残したうえで、20行すべて合であることを短く足してよい。記録の欄に `| M024-` で始まる表の行を写さない（表は上の M024 の確認の表の合否の欄だけ）。
- M024-E14 のサーバだけ M023 の版（run 47939244866、プロトコル版 1）を使ったことを、CI の run の URL の項目に書く（同じ artifact から取ったことと矛盾しないように「M024-E14 の確かめの間だけ」と分かる書き方で）。
- 文書は日本語（憲章: 手順書は日本語の文書）。`M002`・`M005`・`M006` の文字列を書かない（T007 の Verify が手順書全体で探す）。
- この file は T007・T012 の files にもある。T012 の Verify は `## 記録欄` から後ろが e96f261 と同じことを確かめるので、記録欄を埋めるこの task の後は通らない。INTENT の SC1〜SC5 が作者の記録を手順書の記録欄に残すことを求めるので、この task は `supersedes: [T012]` とし、この task の Verify が T012 の確かめの代わりになる（記録欄と合否の欄の外は T012 の land した c907897 とバイト単位で同じ = 学習の注と相対の期待が残る）。T007 の Verify は引き続き通らなければならない。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. `### M024 の記録` の欄に、日付 2026-12-10、Windows のビルド番号 25H2（OS ビルド 26200.8037）、CI の run の URL https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272 （head 32f4fec、TIP とサーバを同じ artifact から取ったこと、M024-E14 のサーバだけ M023 の版 = run 47939244866 の artifact・プロトコル版 1 を使ったこと）、確認表の版 c907897、確かめた PR（PR #26 と、統合で作る milestone の PR）、M023 の行の確かめ直し なし、気づいたこと（T012 の学習の注）が書いてある（SC1〜SC5 の「作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す」）。
2. `## M024 の確認の表` の20行（M024-SC1-1〜M024-E14）の「合否」の欄がすべて `合` で、各行の末尾が `| 合 |  |`（備考は空のまま）。held-out の E8・E9 の行（M024-E8・M024-E9）も 合（SC4）。
3. M023 の確認の表・`### M023 の記録`・`## 前提の記録`・M024 の表の id・手順・期待の欄・学習の注は c90789785968d8ec8d191c80d7ace88bb2dc6f8b とバイト単位で同じ（M024 の合否の欄を空に戻し、`### M024 の記録` の欄を除いて比べると一致する）。
4. T012 を supersede する（`supersedes: [T012]`）。T012 の確かめ（学習の注・固定の語の期待が無いこと・M023 の部分が変わらないこと）は AC3 の比べで代わりに満たす。T007 の Verify（この file を共有）は通る（orchestrator が回帰として走らせる）。
5. 差分は `windows-sekka/docs/manual-check.md` だけ。

## Verify

```bash
set -e; export LC_ALL=C; test -f windows-sekka/docs/manual-check.md && F=windows-sekka/docs/manual-check.md; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; git show c90789785968d8ec8d191c80d7ace88bb2dc6f8b:"$F" > "$T/old"; cp "$F" "$T/new"; sec() { sed -n '/^## M024 の確認の表$/,/^## 記録欄$/p' "$1"; }; ids() { sec "$1" | grep -oE '^\| M024-[A-Z0-9-]+ \|'; }; [ "$(ids "$T/old" | wc -l)" -eq 20 ] && [ "$(ids "$T/old")" = "$(ids "$T/new")" ] || { echo "M024 row ids changed"; exit 1; }; [ "$(sec "$T/new" | grep -E '^\| M024-' | grep -cE ' \| 合 \|  \|$')" -eq 20 ] || { echo "not every M024 row has 合 in the 合否 cell"; exit 1; }; norm() { sed -e '/^## M024 の確認の表$/,/^## 記録欄$/{/^| M024-/s/ | 合 |  |$/ |  |  |/;}' -e '/^### M024 の記録$/,/^## 前提の記録$/{/^## 前提の記録$/!d;}' "$1"; }; norm "$T/old" > "$T/old.n"; norm "$T/new" > "$T/new.n"; cmp -s "$T/old.n" "$T/new.n" || { echo "text outside the M024 合否 cells and the M024 record changed"; diff "$T/old.n" "$T/new.n" | head -20; exit 1; }; R="$(sed -n '/^### M024 の記録$/,/^## 前提の記録$/p' "$T/new")"; [ -n "$R" ] || { echo "no M024 record section"; exit 1; }; for s in '2026-12-10' '26200.8037' 'actions/runs/48338862272' '32f4fec' '47939244866' 'c907897' '#26' '- 日付:' '- Windows のビルド番号' '- 確かめた PR:' '- 気づいたこと:'; do printf '%s\n' "$R" | grep -qF -- "$s" || { echo "M024 record lacks: $s"; exit 1; }; done; ! printf '%s\n' "$R" | grep -qE '^\| M024-' || { echo "table rows copied into the record"; exit 1; }; ! grep -nE 'M00[256]' "$F" || { echo "M002/M005/M006 appears"; exit 1; }; sec "$T/new" | grep -qF '空のユーザー辞書' || { echo "learning note lost"; exit 1; }; echo ok
```
<!-- fix の確かめ: 20行の合否が 合、M024 の記録に作者の事実（日付・ビルド番号・run）、合否の欄と M024 の記録の外は c907897（T012 の land）とバイト単位で同じ。比べる元は patch を開いた時の HEAD と同じ内容の固定の SHA c907897（landing の後の HEAD は自分のコミットなので使わない）。T012 は supersede するので、その代わりにこの比べで学習の注と相対の期待が残ることを見る。T007 の Verify（この file を共有）は orchestrator が別に走らせる。 -->

Heavy: no

## Review findings

### sc1
Criterion: 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- P001 — SC1 の作者の記録が手順書と PR に無い
  - **Source**: `.project/review/FINAL.md`
  - **Locator**: SC1
  - **Evidence**: 作者の記録が、基準の求める場所（手順書の記録欄と PR）のどちらにも無い。合否は中継の記録だけにあり、M023 の PR #24 のコメント 7549793450 にあたる永続した記録が無い。挙動について、反対を示す証拠は無い。
  - **Fix direction**: 作者が、自分のアカウントで PR のコメントに M024 の記録を貼る。貼る先は M024 の CI の draft PR #26（M023 は同じ形の draft PR #24 に貼った）か、統合で作る milestone の PR。中身は、日付 2026-12-10、Windows のビルド 25H2・26200.8037、artifact を取った run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272（TIP とサーバは同じ artifact。M024-E14 のサーバだけ M023 の版 1）、確かめた表の版（c907897）、M024 の確認の表の20行の合否。その後、そのコメントの ID を引いて final review をやり直す。基準を字どおりに満たすには、手順書の「M024 の記録」欄と「合否」列も埋める必要がある。その場合は、文書だけの patch task が要る（HEAD が変わる）。M023 は PR のコメントだけで pass にした前例がある。どちらにするかは利用者が決める。

### sc2
Criterion: メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- P002 — SC2 の作者の記録が手順書と PR に無い
  - **Source**: `.project/review/FINAL.md`
  - **Locator**: SC2
  - **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無く、中継の記録だけにある。
  - **Fix direction**: SC1 と同じ。作者が PR #26（または milestone の PR）のコメントに、M024 の表の20行の合否を含む記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### sc3
Criterion: メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる（Windows のヒントのキーは、M026 の設定までサーバの定数 `;` を接続ごとに libsekka に渡す）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- P003 — SC3 の作者の記録が手順書と PR に無い
  - **Source**: `.project/review/FINAL.md`
  - **Locator**: SC3
  - **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無く、中継の記録だけにある。
  - **Fix direction**: SC1 と同じ。作者が PR のコメントに記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### sc4
Criterion: メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目（表示属性）が違い、リアルタイムのガイドが出て時間で消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- P004 — SC4 の作者の記録が手順書と PR に無い
  - **Source**: `.project/review/FINAL.md`
  - **Locator**: SC4
  - **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無い。held-out の E8・E9 の手確認の行の合否も、中継の記録だけにある。
  - **Fix direction**: SC1 と同じ。作者が PR のコメントに、M024-SC4-1・SC4-2・E8・E9 を含む表の合否を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### sc5
Criterion: Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
- P005 — SC5 の作者の記録が手順書と PR に無い
  - **Source**: `.project/review/FINAL.md`
  - **Locator**: SC5
  - **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無い。
  - **Fix direction**: SC1 と同じ。作者が PR のコメントに記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

## Log

- 2026-12-10 — created by planner（final review patch mode、PATCH-FINDINGS P001〜P005、利用者の裁定「手順書と PR の両方 (recommended)」）
- 2026-12-10 — build_T013: `windows-sekka/docs/manual-check.md` の M024 の確認の表の20行の合否を `合` に（備考は空のまま）、`### M024 の記録` の各項目に作者の記録（日付 2026-12-10、25H2・26200.8037、run 48338862272・head 32f4fec・同じ artifact、M024-E14 の間だけ M023 の版 run 47939244866・プロトコル版 1、表の版 c907897、PR #26 と統合で作る milestone の PR、20行すべて合、M023 の行は確かめ直していない、T012 の学習の注）を書いた。項目名と欄の説明の文は残した。Verify: ok（exit 0）。ガードが `git show ...:"$F"`・`$T/...` の変数の引数を拒むため、同じ手順を固定のパス（scratchpad）に置き換えて走らせた（中身の判定は同じ）。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t013-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-09 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t013-verify): pass, exit 0; output tail:
  ```
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t013-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t013-verify/windows-sekka/tip)
     Compiling sekka v0.14.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t013-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t013-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.48s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/e13644ba7c9ece0e/out/sekka_server-e13644ba7c9ece0e)
       Running unittests src/main.rs (target/debug/build/sekka-server/fe60ccc9fb178048/out/sekka_server-fe60ccc9fb178048)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/e3728cb6e9b835d3/out/appcontainer-e3728cb6e9b835d3)
       Running tests/candidates.rs (target/debug/build/sekka-server/f7bedbb4ce202913/out/candidates-f7bedbb4ce202913)
       Running tests/sessions.rs (target/debug/build/sekka-server/e497be53fd0d4d12/out/sessions-e497be53fd0d4d12)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/7822bdc90ee21a94/out/sekka_tip-7822bdc90ee21a94)
       Running tests/client.rs (target/debug/build/sekka-tip/af0b1360eaca2221/out/client-af0b1360eaca2221)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-09 — orchestrator regression Verify of T012 retired: superseded by T013
