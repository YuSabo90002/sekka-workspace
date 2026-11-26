# Intent — fcitx5-sekka M002

Lane: quick   <!-- 2 task（mirror.sh・CI・文書／版上げ）を1 wave に収められ、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: tools/mirror.sh（開発者が打つ公開ミラー用コマンド）

## Summary

M001（`KAnji` の救済ほか）を公開ミラーへ反映した後、公開2リポジトリに付けるリリースタグの版がまだ 0.6.0 のままで、正しい番号のタグを打てない。M002 は 0.7.0 リリースの準備をする。両サブツリーの版を 0.7.0 にそろえ、公開用の英語メッセージを `tools/mirror.sh` に渡せるようにして日本語のコミットが誤って公開されるのを止め、ルート CI の commitlint が GSD Path の件名を通すようにし、inspect で見つかった公開手順・CLAUDE.md・憲章のずれを直す。公開への push と `v0.7.0` のタグ付けは ship 後の手作業とする。

## Problem

- 版の表記5か所（libsekka の Cargo.toml・Cargo.lock、fcitx5-sekka の CMake `project()`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・metainfo）が 0.6.0 のまま。公開の `v0.6.0` は M001 より前のコミットにあり、M001 の内容に打てる番号が無い。
- `tools/mirror.sh` はモノレポのメッセージをそのまま再生する。GSD Path の件名は日本語（`T###: …`）なので、文書どおり `--push` すると日本語が公開履歴に出る（DOCS-AUDIT #1・#2）。M001 は手作業で英語のコミットに作り直して公開した。
- ルート CI の commitlint は Conventional Commits の11種類しか通さず、GSD Path の件名（`T###:`・`plan:`・`ship:`・`integrate:`）で毎回失敗する。PR #1 も失敗のまま merge した（#4・#9）。
- 憲章と CLAUDE.md に実態と食い違う記述が残っている（#3・#5〜#8）。

## Users

開発者本人（yuta、単独）。公開ミラーの利用者は、正しい版のタグとリリースを受け取る側。

## Success criteria

1. `tools/mirror.sh <prefix> --messages <dir>` は、`<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットをそのファイルの内容をメッセージとして再生し、author 名・メール・author date は元のコミットのまま残す。ファイルが無いコミットのメッセージ（件名か本文）に ASCII 以外の文字が1つでもあるとき、またはファイルが空のときは、1つ目のコミットを再生する前に該当コミットの SHA を表示して 0 以外で終了し、`pub/<prefix>` を変えない。ASCII だけのメッセージでファイルが無いコミットは元のメッセージで再生する。`--push` を付けたときだけ push し、`--push` なしで2回続けて実行すると2回目は再生するものが無い。テスト用の一時リポジトリで、この挙動を固定するテストが通る。
2. ルート CI（`.github/workflows/ci.yml`）の commitlint は、Conventional Commits の11種類（`feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert`、任意のスコープ付き）に加えて、`plan`・`ship`・`integrate` の件名と `T` に数字3桁を続けた件名（`T001: …`）を通し、それ以外（例: `T12: x`、`Plan: x`、`update stuff`）は今までどおり弾く。commitlint と同じ判定をテストで確かめ、`af0ddd7..4dd6b58` の件名がすべて通り、規則に合わない見本がすべて弾かれる。
3. 版の5か所が 0.7.0 にそろう: `libsekka/Cargo.toml` と `libsekka/Cargo.lock` の sekka、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION 0.7.0 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の先頭に追記した `<release version="0.7.0" date="…"/>`（日付は版を上げるコミットの日付）。`git grep 0.6.0` が、metainfo の過去の release 行以外で `libsekka/`・`fcitx5-sekka/` に0件。
4. 文書が裁定どおりに直っている: `PUBLISHING.md` が「モノレポのメッセージは日本語、公開には `--messages` で英語メッセージを渡す」手順と、公開の順序（libsekka を push して `v<版>` タグ → fcitx5-sekka を push して `v<版>` タグ）を書いている／`CLAUDE.md` が GSD Path の件名の例外を書き、検証コマンドの参照を計画の無い期間でも辿れる書き方にしている／憲章が、C ABI の検証を `capi.rs` の単体テストと GoogleTest で行うこと、`-DENABLE_TEST=ON`、clang-format・clang-tidy を手元確認とすること、`gsd-path/M###` から PR で `master` に取り込むこと、Conventional Commits の GSD Path の例外を記している。
5. project Verify（cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest、SC1・SC2 のテストを含む）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | encoding | held-out | 件名・本文のどこかに ASCII 以外の文字（バイト値 0x80 以上）が1つでもあれば、メッセージ指定が無い限り止める。仮名を引用した英語メッセージも指定すれば通る |
| E2 | SC1 | empty | held-out | 指定のメッセージファイルが空（空白だけを含む）ならエラーとして止める |
| E3 | SC1 | ordering | criterion SC1 | 1つ目のコミットを再生する前に全コミットを調べ、途中まで再生した状態を残さない |
| E4 | SC1 | adjacency | held-out | ASCII だけのメッセージでファイルが無いコミットは、元のメッセージのまま再生する（現行どおり） |
| E5 | SC1 | idempotency | held-out | `--push` なしで2回続けて実行すると、2回目は再生するものなしになり、`pub/<prefix>` に重ねて積まない |
| E6 | SC2 | boundary | held-out | 通すのは Conventional の11種類（任意のスコープ）、`plan`・`ship`・`integrate`、`T` に数字ちょうど3桁＋`: `。`T12:`・`T0001:`・`Plan:` は弾く |
| E7 | SC3 | none | dismissed | 固定の版文字列の置き換えで、境界になる値が無い（日付はコミット日に固定） |
| E8 | SC4 | none | dismissed | 文書の記載の有無だけで、境界になる値が無い |
| E9 | SC5 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | `--push` なしで外部へ送ること、メッセージ指定の無い日本語のコミットを公開に載せること | criterion SC1 | |
| N2 | SC2 | commitlint を外す、または何でも通すようにすること | criterion SC2 | |
| N3 | SC3 | 版を上げるコミットで挙動や C ABI を変えること | judgment | 版上げの task の差分が版文字列・Cargo.lock の sekka の版・metainfo の release 行だけか |
| N4 | SC4 | none | dismissed | 開発文書の修正で、人に直接影響する価値の問題が無い |
| N5 | SC5 | テストの期待値を緩めたり xfail・skip を足したりして通すこと | judgment | 既存テストの期待値・マーカーに弱める差分が無いか |

## Scope: in

- `tools/mirror.sh` への `--messages <dir>` の追加と、そのテスト（一時リポジトリを使う pytest など）。
- `.github/workflows/ci.yml` の commitlint の判定の拡張と、そのテスト。
- 版の5か所を 0.7.0 にする。
- DOCS-AUDIT の fix-code 2件（#1・#4）と fix-doc 7件（#2・#3・#5〜#9）。

## Scope: out (vetoes)

- 公開リポジトリへの push、`v0.7.0` タグ付け、GitHub Release の作成 — 「Q2: (a) M001 と同じく ship 後の手作業」。GitHub Release は作らない。
- モノレポのローカルタグ `v0.4.0`〜`v0.6.0` の整理 — Q2 で (c) を選んでいない。
- C ABI・変換の挙動の変更（N3）。
- CI への clang-format・clang-tidy の追加 — 「Q5: (a) 憲章を実態に合わせる」。
- `.planning/`・`specs/` の書き換え — 凍結した履歴（#10〜17 accept-drift）。
- libsekka と fcitx5-sekka を別の番号にすること — 「Q1: (a) 両方とも 0.7.0」。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。`tools/` のスクリプトのコメントは既存に合わせて英語。
- 公開（ship 後の手作業）: libsekka のミラーを `--messages` 付きで push → 公開 libsekka に軽量タグ `v0.7.0` → fcitx5-sekka のミラーを push → 公開 fcitx5-sekka に `v0.7.0`。モノレポの `mirror/*` タグを origin へ更新する。成功基準には入れない。
- integration は pull-request（project default）。PR は merge commit か rebase merge で取り込む。
- 既存のテストの判定を弱めない（N5）。

## Current state (brownfield only)

- **What exists**: M001 出荷後の `4dd6b58`。libsekka（Rust、C ABI 30関数）と fcitx5-sekka（C++ アドオン）は 0.6.0 のまま。cargo test 517（1 ignored）、ctest 85/85、pytest 241 passed + 1 xfailed がこの HEAD で通る。公開2リポジトリは M001 まで反映済み（英語のコミット、`mirror/*` = `4dd6b58`）、タグは `v0.1.0`〜`v0.6.0`、GitHub Release は0件。
- **Must not break**: 変換の挙動と C ABI、mirror.sh の既存の再開の仕組み（`pub/<prefix>` に載った分を tree 一致で飛ばす）、`--push` なしでは push しないこと、commitlint が規則に合わない件名を弾くこと。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#1・#4 は fix-code、#2・#3・#5〜#9 は fix-doc、#10〜17 は accept-drift。原文: 「Q1-Q6: 全部 recommended」「E1-E7, N1-N4: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- `tools/mirror.sh` のテストを Verify から走らせるとき、GSD Path の guard がシェルスクリプトの実行や環境変数の指定を拒む可能性がある。テストは pytest から subprocess で呼ぶ。
- commitlint の判定は ci.yml の中のシェルにあるので、テストが ci.yml の正規表現そのものを読んで使わないと、テストと CI がずれる。

## Open questions

- none

## Corrections
