# Intent — fcitx5-sekka M003

Lane: standard   <!-- RESEARCH の未決（ガイドのテストが落ちた原因、E2E を GitHub Actions で回せるか）があり、quick の条件（未決なし）を満たさない。 -->

Review panel: off

Finding skeptics: off

Surfaces: ルート CI（GitHub Actions の PR・push のチェック）

## Summary

M003 は安定化と CI の milestone。M003 の inspect で、E2E 全体を2本同時に回したときに `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が一度だけ落ち、単独では3回とも通った。憲章は master の不安定なテストを許さない（MUST NOT）。この原因を特定して直し、ルート CI で `tools/tests` を回すようにする。E2E を CI に載せるかは research で可否を確かめ、decide でユーザーが裁定する。あわせて、PUBLISHING.md の規則に反しているモノレポのローカルタグ `v0.7.0` を消す。

## Problem

- `e2e/test_realtime_guide.py:190` の `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が、E2E 全体を2つの worktree で同時に回した条件で1回落ちた（240 passed, 1 failed）。単独では3/3で通る。失敗時のメッセージは残っておらず、原因は分かっていない（evidence-codebase.md）。
- ルート CI（`.github/workflows/ci.yml`）は libsekka・fcitx5-sekka のビルドとテスト、PR 時の commitlint だけを回し、`tools/tests`（mirror.sh・commitlint の 58 件）も E2E も回していない。M002 で足した公開ツールの退行を CI で見つけられない。
- モノレポに、公開 libsekka のコミット `18616ff` を指すローカル軽量タグ `v0.7.0` がある。PUBLISHING.md は「ローカルにタグを作らず refspec で直接押す」と定め、`v0.1.0`〜`v0.6.0` はモノレポのコミットを指している（DOCS-AUDIT #1）。

## Users

開発者本人（yuta、単独）。CI の結果は PR を見る開発者本人が読む。

## Success criteria

1. `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が落ちた原因を特定して task の Log と修正のコミットに記録し、それを直す。直したあとは、E2E 全体を2つの worktree で同時に回すことを3回くり返してすべて通り、さらにこのテストを単独で20回くり返して毎回通る。
2. ルート CI（`.github/workflows/ci.yml`）に `python3 -m pytest -p no:cacheprovider tools/tests` を回すジョブがあり、pull_request と master への push の両方で走り、テストが1件でも落ちればジョブが失敗する。checkout は履歴をすべて取り込む（`fetch-depth: 0`）。履歴が足りない checkout では、commitlint のテストは skip で黙って通らず失敗する。
3. モノレポのローカルタグ `v0.7.0` が無い。search space はモノレポのローカルのタグ、check は `git tag -l v0.7.0`、absent result は出力が空。公開2リポジトリの `v0.7.0`（`git ls-remote --tags libsekka-public` と `fcitx5-sekka-public` で見える）と、ローカルの `v0.1.0`〜`v0.6.0` は変わらない。
4. project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | concurrency | criterion SC1 | E2E 全体を2つの worktree で同時に回すことを3回、すべて通る。加えて対象テストを単独で20回、毎回通る |
| E2 | SC2 | boundary | criterion SC2 | pull_request と master への push の両方で走る（commitlint のような PR のみにしない） |
| E3 | SC2 | empty | held-out | 履歴が足りない（`af0ddd7` が無い）checkout では、commitlint のテストは skip で通らず失敗する |
| E4 | SC3 | adjacency | criterion SC3 | 消すのはローカルの `v0.7.0` だけ。公開側の `v0.7.0` とローカルの `v0.1.0`〜`v0.6.0` は変えない |
| E5 | SC4 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 原因が分からないまま、再試行・待ち時間の延長・xfail・skip でテストを通すこと | judgment | 修正の差分が、Log に書いた原因に対応しているか。retry・sleep の延長・マーカーの追加だけで済ませていないか |
| N2 | SC1 | 製品側を直す場合に、ガイドの挙動（30秒の窓、Ctrl-G、フォーカス喪失で止まる）を変えること | judgment | 既存のガイドの E2E と単体テストの期待値に差分が無いか |
| N3 | SC3 | 公開リポジトリのタグを消したり動かしたりすること | criterion SC3 | |
| N4 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E と負荷の再現が `e2e/conftest.py` の隔離だけを通っているか |
| N5 | SC2 | none | dismissed | CI の設定の追加で、人に直接影響する価値の問題が無い（テストを黙って通さない点は E3 が持つ） |

## Scope: in

- ガイドのテストが落ちた原因の調査と修正（テスト側か製品側かは原因による）。
- ルート CI への `tools/tests` ジョブの追加と、履歴不足で commitlint のテストが skip しないようにすること。
- ローカルタグ `v0.7.0` の削除。
- E2E を CI に載せるかの調査（載せるかは decide でユーザーが裁定。載せるなら define の Corrections で成功基準を足す）。

## Scope: out (vetoes)

- `Henka` の xfail（SymSpell の件数上限、D-97 の見直し）— 「Q1: B」で (A) を選んでいない。
- ローマ字の残り（C3・C5）、持ち越した負債の束（C13〜C20）、Meta・Hyper（C18）— 同上。
- 公開リポジトリのタグ・ブランチの変更、ミラーへの push、GitHub Release の作成。
- ローカルの `v0.1.0`〜`v0.6.0`・古いリモート追跡 ref の整理 — 今回の裁定は `v0.7.0` だけ。
- `.planning/`・`specs/` の書き換え — 凍結した履歴（#2〜#9 accept-drift）。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E と負荷の再現は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/`・`tools/tests` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。
- 既存のテストの判定を弱めない（N1）。時間に依存する挙動は時刻を引数で受け取る（RETROSPECTIVE の教訓）。

## Current state (brownfield only)

- **What exists**: 0.7.0（`cb44cff`）。cargo test 517（1 ignored）、ctest 85/85、`tools/tests` 58、E2E は 241 passed + 1 xfailed（単独実行時）。公開2リポジトリは `v0.7.0` でモノレポと一致、CI は緑。ルート CI は libsekka・fcitx5-sekka のジョブと PR 時の commitlint だけ。
- **Must not break**: ガイドの挙動（30秒・Ctrl-G・フォーカス喪失）、既存テストの期待値、M002 の mirror.sh・commitlint の挙動、公開のタグ。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#1 は fix-code（ローカルタグ `v0.7.0` を消す）、#2〜#9 は accept-drift。原文: 「Q1: B  Q2: (a)  Q3: (a)」「E1-E5, N1-N4: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 失敗が負荷によるタイミングで、再現に時間がかかる（または再現しない）。
- GitHub Actions のランナーで fcitx5 と dbus を隔離して動かせない、またはフル辞書を用意できない。
- ローカルタグの削除は git の ref の操作で、task のコミットに載らない。guard が拒む可能性がある。

## Open questions

- [RESEARCH] `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が E2E 全体の同時実行で落ちる原因（タイミング、共有の一時ディレクトリ、DBus のシグナルの取りこぼしなど）と、再現の手順。
- [RESEARCH] E2E を GitHub Actions で回せるか（fcitx5・dbus の用意、隔離、所要時間、フル辞書の扱い）。結果をもとに decide でユーザーが載せるかを裁定する。

## Corrections
