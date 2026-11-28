# Intent — fcitx5-sekka M008

Lane: quick   <!-- キー表の変更（libsekka・E2E・README）と版上げの2 task を1 wave に収められ、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: Sekka の入力（fcitx5 の入力パネルとアプリへの確定）, 単語登録のポップアップ（fcitx5 の入力パネル）, README（libsekka・fcitx5-sekka の日英）

## Summary

M008 は、変換と選び直しのキーを2つ直し、M007 と合わせて 0.7.2 を出す準備をする milestone。1つ目: Ctrl-J で第1候補を置いた直後に Ctrl-U でひらがな、Ctrl-I・Ctrl-K でカタカナへ、候補ウインドウを開かずに切り替えられるようにする（今は選び直しの中でしか効かず、Ctrl-J をもう1回押す必要がある）。2つ目: 選び直しの間のスペース（次候補）と `q`（取り消し）を外し、候補を選んだ直後に空白や `q` で始まる語をそのまま打てるようにする。README（日英）は選び直しのキーを一覧で書く。両サブツリーの版を 0.7.2 にする。公開ミラーへの push とタグは ship と merge の後の手作業。

## Problem

- 切り替えのキー（`select_hiragana`・`select_katakana` ほか）は選び直しの状態でしか動かない（`libsekka/src/context.rs:1415-1450`）。Ctrl-J の直後に Ctrl-U・Ctrl-K を押すと、D-12 のとおりその語を確定・学習してからキーをアプリへ渡す（Ctrl-K ならアプリで行末まで削除）。カタカナにするには Ctrl-J Ctrl-J Ctrl-K の3打が要る。
- 選び直しの間はスペースが次の候補、`q` が取り消し（`libsekka/src/capi.rs:195-203`）。候補を選んだ直後に空白を打つと次の候補へ移り、`q` で始まる語を打つと取り消しになる。
- 憲章は選び直しのキーを文書化することを求める（MUST）が、README（日英）は「本家に準拠する」とだけ書き、Space・Ctrl-N・Ctrl-P・Ctrl-M・`q`・BackSpace を挙げていない（DOCS-AUDIT #3、stale）。
- M007 は master にあるが未公開で、版は 0.7.1 のまま。

## Users

開発者本人（yuta、単独）と、公開ミラーの fcitx5-sekka の利用者。日本語話者。

## Success criteria

1. Ctrl-J で第1候補を置いた直後（確定表示、候補ウインドウは閉じている）に、Ctrl-U を押すとその読みのひらがなの候補に、Ctrl-I か Ctrl-K を押すとカタカナの候補に、候補ウインドウを開かずに表示が替わる。何も確定せず、アプリには何も渡らない。表示が替わった後は、今の確定表示と同じく、次のキーで替わった語が確定する（生成したひらがな・カタカナは今と同じく学習しない）。例（フル辞書、学習の無い隔離プロファイル）: `Kanji` Ctrl-J で「漢字」、続けて Ctrl-U で「かんじ」、Ctrl-K で「カンジ」になり、続けてスペースを打つと「カンジ 」が確定する。これらを隔離した fcitx5 の E2E で確かめる。
2. 選び直しの間（候補ウインドウが開いている）、スペースと `q` は特別なキーでなくなる。スペースを押すと、選んでいる候補が確定し、その後ろに空白が付いて確定する。`q` を押すと、選んでいる候補が確定し、`q` は次の入力のローマ字になる。例: `Kanji` Ctrl-J Ctrl-J（ウインドウが開き「漢字」を選んでいる）の後にスペースで「漢字 」が確定する。次の候補へは Ctrl-J・Ctrl-N、取り消しは Esc・Ctrl-G で今までどおりできる。これを隔離した fcitx5 の E2E で確かめる。
3. README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のうち、選び直しと確定表示のキーを説明している箇所が、選び直しの間のキーを一覧で書き（Ctrl-J・Ctrl-N 次候補、Ctrl-P 前候補、Enter・Ctrl-M 確定、Esc・Ctrl-G 取消、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R）、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K を書き、スペースと `q` が選んだ候補を確定してから入ることを書いている。「本家に準拠する」の記述は無い。日本語版と英語版がそろっている。
4. 版の5か所が 0.7.2 にそろう: `libsekka/Cargo.toml`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.2 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` の先頭に足した `<release version="0.7.2" date="…"/>`（日付は版を上げるコミットの日付、既存の行は残す）。`pkg_check_modules` の下限は `sekka>=0.7.1` のまま。
5. project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。
6. 単語登録のポップアップ（隔離した fcitx5 の入力パネル）の中でも、SC1 と同じに動く: いちばん内側の段で Ctrl-J の後に Ctrl-U・Ctrl-I・Ctrl-K を押すと、その段の確定表示がひらがな・カタカナに替わり、候補ウインドウは開かず、単語は変わらない。次のキーで替わった語が単語のカーソルの位置に入る（M007 と同じ経路）。これを隔離した fcitx5 の E2E で、ポップアップの文字列として確かめる。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | ordering | criterion SC1 | 切り替えた後に Ctrl-J を押すと、選び直しが始まり、候補ウインドウは切り替えた候補（例: カンジ）を選んだ状態で開く |
| E2 | SC1 | adjacency | criterion SC1 | 切り替えた後の BackSpace は、今の確定表示と同じく元のローマ字に戻して最後の1文字を消す（D-160） |
| E3 | SC1 | idempotency | criterion SC1 | Ctrl-U を2回押しても2回目は何も変えない。Ctrl-U の後の Ctrl-K はカタカナに、Ctrl-K の後の Ctrl-U はひらがなに替わる |
| E4 | SC1 | empty | criterion SC1 | その読みに目当ての種類の候補が無いときは、選び直しの中と同じく何も変えない（キーは使われ、確定せず、アプリにも渡らない） |
| E5 | SC2 | boundary | criterion SC2 | 変換キー（TriggerKey）を Space に設定している場合は今までどおり（変換キーの判定が先）で、この変更の影響を受けない |
| E9 | SC6 | adjacency | criterion SC6 | 入れ子の登録では、いちばん内側の段の確定表示だけが替わる。外側の段は変わらない |
| E6 | SC3 | none | dismissed | 文書の記載の有無だけで、境界になる値が無い |
| E7 | SC4 | none | dismissed | 固定の版文字列の置き換えで、境界になる値が無い |
| E8 | SC5 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | Ctrl-J の直後の Ctrl-A・Ctrl-L・Ctrl-E とほかの Ctrl+英字の扱い（確定してアプリへ渡す）を変えること | criterion SC1 | 既存の単体テストと E2E のうち、これらのキーの期待値が変わらないこと |
| N2 | SC2 | 選び直しの間の Ctrl-J・Ctrl-N・Ctrl-P・Enter・Ctrl-M・Esc・Ctrl-G・BackSpace・Ctrl-R・Ctrl-A/U/I/K/L/E の扱いを変えること | criterion SC2 | 既存の期待値が変わらないこと |
| N9 | SC6 | ポップアップの中のほかのキー（BackSpace・Enter・Esc・Ctrl-G・Ctrl-R・M007 のカーソルキー）と、内側に何も表示していないときの Ctrl-U・Ctrl-I・Ctrl-K の扱いを変えること | criterion SC6 | 既存の登録の E2E と単体テストの期待値が変わらないこと |
| N3 | SC1 | 切り替えで、生成したひらがな・カタカナを学習するようになること、切り替えの時点で何かを確定すること | judgment | 学習の扱いが選び直しで同じ候補を選んだときと同じか |
| N4 | SC1 | 既存の C ABI 関数の型や意味を変えること | judgment | `fcitx5-sekka/src/sekka.h` と cbindgen のヘッダーが変わらないか |
| N5 | SC5 | テストの期待値を緩めたり xfail・skip を足したりして通すこと | judgment | 期待値が変わるのは「選び直しのスペースは次候補」「`q` は取り消し」「Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は確定してアプリへ渡す」を固定していたテストだけで、それぞれ新しい挙動を確かめる形に置き換わっているか |
| N6 | SC3 | README に実装と違うキーの説明を書くこと | judgment | 一覧が `handle_selecting_key` と新しい確定表示の扱いに合っていて、日英がそろっているか |
| N7 | SC4 | 版上げのついでに挙動や依存を変えること | judgment | 版上げの差分が版の文字列・`Cargo.lock` の sekka の版・metainfo の release 行だけか（`pkg_check_modules` の下限は変えない） |
| N8 | SC5 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

裁定（2026-11-28）: 挙動は「1-7: 全部 recommended」、端と禁止事項は「E1-E8, N1-N8: 全部 recommended   approve」。SC6・E9・N9 は C1 で足した（中身は SC1 の登録ポップアップの一文と同じ扱い）。

## Scope: in

- libsekka の確定表示での Ctrl-U・Ctrl-I・Ctrl-K（`capi.rs` の `dispatch_input`／`route_key`、`context.rs` の `select_*`）と、登録中の扱い（`would_forward_outside_registration` に Ctrl-R と同じ形の例外）。単体テスト。
- 選び直しの表（`handle_selecting_key` と、その写しの `is_selecting_table_key`）からスペースと `q` を外す。単体テスト。
- 隔離 fcitx5 の E2E（新しい挙動のテストと、古い挙動を固定していたテストの置き換え）。
- README 4本の選び直し・確定表示のキーの説明（DOCS-AUDIT #3 の fix-doc）。
- 版の5か所を 0.7.2 にする。

## Scope: out (vetoes)

- Ctrl-J の直後の Ctrl-A・Ctrl-L・Ctrl-E — 「1-7: 全部 recommended」の Q2 (a): ひらがな・カタカナだけにし、行頭・行末の扱いを残す。
- 切り替えで候補ウインドウを開くこと — Q1 (b) を選んでいない。
- `q` を取り消しのまま残すこと — Q4 (b) を選んでいない。
- `pkg_check_modules` の下限を上げること — Q6 (a)。
- fcitx5-sekka 側のオーバーヘッドの計測を足すこと — Q7 (a)（accept-drift）。
- 公開ミラーへの push・`v0.7.2` タグ・origin の `mirror/*`・GitHub Release — ship と merge の後の手作業（M006 と同じ）。
- SandS・sticky key — 「(a)」で M009 に分けた。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。
- 本家 Sekka は判断材料（v1.2 以降は準拠でなく、よりよい方法を選ぶ）: 本家は1回目の Ctrl-J ですぐ確定し、選び直しの中でだけ C-u・C-k などが効き、SPC は次候補、`q` は取り消し（`sekka.el:139-150`・`:888-914`、scratchpad の写し）。今回の2つは本家と違う挙動にする。
- 成功基準の例の候補は、固定のフル辞書で `inspect-candidates` により確かめた（2026-11-28: `Kanji` → 漢字、生成候補 かんじ・カンジ）。
- 公開（ship 後の手作業）: M006 と同じ手順（libsekka を `--messages` 付きで push → `v0.7.2` → fcitx5-sekka → `v0.7.2` → origin の `mirror/*`）。M007（`0c05aea`）と M008 の subtree のコミットが載る。
- Project verify は M007 と同じコマンド（`.project/archive/007-registration-cursor-after-convert/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: `75a8edc`（M007 取り込み後）。版は 0.7.1（公開済み）、M007 は未公開。この HEAD で project verify が通る（tools/tests 60、cargo test lib 487、ctest 86/86、E2E 279 passed + 1 xfailed）。選び直しのキーは `handle_selecting_key`（`capi.rs:128-210`）と写しの `is_selecting_table_key`（`:219-240`、両者の一致はテスト `capi.rs:5802` が固定）。
- **Must not break**: 変換と確定の規則（D-12・D-158・D-160）、選び直しのほかのキー（N2）、確定表示のほかの Ctrl+英字（N1）、登録の既存の挙動と M007 のカーソルキー、C ABI、変換キーの設定。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#3（選び直しのキーの文書化）は fix-doc。#1（libsekka 1ms）・#2（可視性）・#4（fcitx5-sekka 5ms）は accept-drift。原文: 「1-7: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 選び直しの表とその写し（`is_selecting_table_key`）の片方だけを直すと、登録中のキーの扱い（D-177）がずれる。両方を直し、一致のテストを通す。
- 確定表示での切り替えを `LastCommit` の書き換えで作るとき、BackSpace（D-160）や Ctrl-J の選び直し（`begin_reselect` は `last.index` から始まる、`context.rs:1557-1568`）と食い違わないようにする（E1・E2）。

## Open questions

- none

## Corrections
- C1 2026-11-28: 「(a)」— 計画のチェックで、SC1 が入力と単語登録のポップアップの2つの surface に共有されていると止まった。SC1 の「単語登録のポップアップの中でも同じに動く」の一文を抜き出し、SC6 として独立させる（M007 と同じく surface ごとに成功基準を分ける）。あわせて E9（入れ子はいちばん内側だけ）・N9（ポップアップのほかのキーを変えない）を足す。挙動の決め方（「1-7: 全部 recommended」）は変えない。
