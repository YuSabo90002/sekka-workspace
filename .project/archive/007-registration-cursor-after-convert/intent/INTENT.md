# Intent — fcitx5-sekka M007

Lane: quick   <!-- libsekka のキーの扱い・E2E・README の直しを1つの縦の task に収められ、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: 単語登録のポップアップ（fcitx5 の入力パネル）, README（libsekka・fcitx5-sekka の日英）

## Summary

M007 は、単語登録のポップアップで、ローマ字の打ちかけ・変換の表示（Ctrl-J の後）・候補ウインドウのどれかがあるときにも ←/→/Home/End/Delete を効かせる milestone。今はこれらのキーが何もしない（M004 の D3）ため、変換した語の手前に別の語を入れるといった直しができない。これからは、ポップアップの中で次の字を打ったときと同じ確定をしてから、カーソルを動かす（Delete は後ろの1文字を消す）。登録の外の「確定してからアプリへ渡す」（D-03・D-12）の、渡す先をポップアップのカーソルに置き換えた形にそろえる。README（日英）の説明も直す。版上げと公開は含めない。

## Problem

- `move_registration_cursor`・`delete_registration_draft_forward`（`libsekka/src/context.rs:1032-1080`）は、内側の段が何も表示していない（`inner_is_idle()`）ときだけ動き、それ以外は何も変えずに false を返す。`handle_registration_key` の手順4（`libsekka/src/capi.rs:615-628`）がこれを呼ぶ。
- このため、例えば「語」を変換した直後に ← を押しても「語」の変換表示が残ったまま何も起きない。ポップアップの中には、変換の表示だけを確定するキーが無い（Enter は登録になる）。「語」の手前に「日本」を入れて「日本語」にする、といった直しができない。
- README 4本と `e2e/test_registration_cursor.py` の `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` は、今の「何もしない」を書き、固定している。

## Users

開発者本人（yuta、単独）と、公開ミラーの fcitx5-sekka の利用者。日本語話者で、単語登録（Ctrl-R）を使う人。

## Success criteria

1. 単語登録のポップアップ（隔離した fcitx5 の入力パネル）で、ローマ字の打ちかけ・変換の表示・候補ウインドウのどれかがあるときに ←/→/Home/End（テンキーを含む）・Delete を押すと、まず、そのときポップアップの中で次の字を打った場合と同じものが、同じ扱い（学習を含む）でカーソルの位置に確定し、カーソルはその後ろに移る。続けて、そのキーが何も表示していないときと同じ動きをする（← と → は1文字、Home と End は単語の先頭と末尾、Delete はカーソルの後ろの1文字を消す）。候補ウインドウでは、そのとき選んでいる候補が確定する。例（フル辞書、学習の無い隔離プロファイル）: 読みの登録中に `Go` Ctrl-J（「語」）← `Nihon` Ctrl-J Enter と打つと、← で「語」が確定してカーソルが「語」の手前に動き、「日本」がそこに入って、「日本語」が登録される。これを隔離した fcitx5 の E2E で、ポップアップの文字列とカーソルの位置として確かめる。
2. README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）の単語登録の段落が、打ちかけ・変換の表示・選び直しの間のカーソルキーは「先に確定してから動く（Delete は後ろを消す）」と書き、「何もしない（何も確定しない）」の記述が無い。日本語版と英語版がそろっている。
3. project Verify（`tools/tests`・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | adjacency | criterion SC1 | 確定の後の ← は、確定した語の後ろから1文字だけ戻る（語の手前まで一気には戻らない）。1文字の語なら語の手前になる。Home は単語の先頭へ行く |
| E2 | SC1 | boundary | criterion SC1 | 単語の末尾で確定してからの → と End、Delete は、確定のほかは何も変えない（M004 の E1 と同じ） |
| E3 | SC1 | ordering | criterion SC1 | 確定してから動く順で、確定した字がカーソルの位置に入ってから動く。動いてから入れることはない |
| E4 | SC1 | adjacency | criterion SC1 | 入れ子の登録では、いちばん内側の段の打ちかけ・変換を確定し、その段のカーソルを動かす。外側の段は変わらない |
| E5 | SC1 | empty | criterion SC1 | 何も表示していないときの ←/→/Home/End/Delete は、今と同じ（M004 のとおり） |
| E6 | SC2 | none | dismissed | 文書の記載の有無だけで、境界になる値が無い |
| E7 | SC3 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 登録していないときの ←/→/Home/End/Delete の扱い（確定してアプリに渡す）を変えること | criterion SC1 | 登録外の既存の E2E と単体テストの期待値が変わらないこと |
| N2 | SC1 | ポップアップの中の BackSpace（D-160 の戻し）・Enter・Esc・Ctrl-G・Ctrl-R の扱いを変えること | criterion SC1 | 既存の期待値が変わらないこと |
| N3 | SC1 | 既存の C ABI 関数の型や意味を変えること | judgment | `fcitx5-sekka/src/sekka.h` と cbindgen のヘッダーが変わらないか |
| N4 | SC3 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC3 | テストの期待値を緩めたり xfail・skip を足したりして通すこと | judgment | 期待値が変わるのは「打ちかけ・変換中のカーソルキーは何もしない」を固定していたテストだけで、それが新しい挙動を確かめる形に置き換わっているか |
| N6 | SC2 | README に実装と違う挙動を書くこと | judgment | 日英の段落が SC1 の挙動（先に確定してから動く、Delete は後ろを消す）どおりで、日英がそろっているか |

裁定（2026-11-28）: 挙動は「1-4: 全部 recommended」、端と禁止事項は「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」。

## Scope: in

- `libsekka` の登録中のカーソルキーの扱い（`capi.rs` の `handle_registration_key`、`context.rs` のカーソル移動と前方削除）と、その単体テスト。
- 隔離 fcitx5 の E2E（`e2e/test_registration_cursor.py` の該当テストの置き換えと追加）。
- README 4本の単語登録の段落の直し。
- `capi.rs:638-639` と `context.rs:1089-1091` の古い "append" のコメントのうち、この task が触る範囲にあるものの直し（コードの挙動に合わせる）。

## Scope: out (vetoes)

- 版上げと公開ミラーへの push・タグ — 「1-4: 全部 recommended」の Q4 (a): M006 と同じく後で別の milestone にする。
- Delete だけを今のとおりにすること — Q2 (b) を選んでいない。
- 打ちかけの間だけ今のとおりにすること — Q1 (b) を選んでいない。
- 確定に別の扱い（学習しないなど）を足すこと — Q3 (b) を選んでいない。
- 登録していないときのキーの扱いの変更（N1）、C ABI の変更（N3）。
- Emacs 風の Ctrl-B/F/A/E での移動（M004 の D1 で選んでいない）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request（project default）。PR は merge commit か rebase merge で取り込む。
- FFI 境界規約（憲章）。
- 成功基準の例の第1候補は、固定のフル辞書（SKK-JISYO.L 由来）で `inspect-candidates` により確かめた（2026-11-28: `Go` → 語、`Nihon` → 日本、`Ni` → 二）。
- Project verify は M006 と同じコマンド（`.project/archive/006-release-0-7-1/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: 0.7.1（`f1a7854`、M006 出荷後、公開済み）。この HEAD で project verify が通る（tools/tests 60、cargo test lib 481、ctest 86/86、E2E 269 passed + 1 xfailed、RSS の差 40.2MB）。キーの振り分けは `capi.rs` の FFI でない関数（`handle_selecting_key`・`dispatch_input`・`route_key`・`handle_registration_key`、およそ 128〜980 行）にある。
- **Must not break**: 登録の既存の挙動（Ctrl-R での開始、Enter での登録、Esc・Ctrl-G での取り消し、入れ子、REG-02 の「登録中はアプリに何も渡さない」、BackSpace の D-160）、何も表示していないときのカーソルキー（M004）、登録外のキーの扱い、既存の C ABI。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#1（libsekka のローカル処理 1ms が測れない）・#2（各リポジトリの可視性を確かめられない）は accept-drift（M004〜M006 から引き継ぐ）。原文: 「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 内側の段の確定を `handle_registration_key` から呼ぶとき、次の字を打ったときの経路（D-12 のフラッシュ、候補ウインドウの確定）と別の道を作ると、学習や `>` の扱い（M005）がずれる。今の経路を使う。

## Open questions

- none

## Corrections
