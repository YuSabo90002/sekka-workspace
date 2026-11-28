# Intent — fcitx5-sekka M006

Lane: quick   <!-- 版上げの1 task を1 wave に収められ、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- 版の文字列とビルドの下限だけで、人が開いて使う画面やコマンドの挙動は変わらない。公開ミラーへの push は ship 後の手作業（Scope: out）。 -->

## Summary

M004（登録ポップアップのカーソル）と M005（`>` による接頭辞・接尾辞の入力）を公開ミラーへ出すため、両サブツリーの版を 0.7.1 にそろえる milestone。版の表記5か所を 0.7.1 にし、fcitx5-sekka が求める libsekka の下限を `sekka>=0.7.1` に上げて、古い libsekka と組み合わせたまま黙ってビルドが通らないようにする。公開ミラーへの push、`v0.7.1` のタグ付け、origin の `mirror/*` の更新は、M002 と同じく ship と merge の後の手作業とする（英語のメッセージはサブツリーごとに orchestrator が書き、push の前にユーザーに見せる）。

## Problem

- 版の表記5か所（`libsekka/Cargo.toml`・`libsekka/Cargo.lock` の sekka、`fcitx5-sekka/CMakeLists.txt` の `project()` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`、metainfo の release 行）が 0.7.0 のまま。公開の `v0.7.0` は M004・M005 より前のコミットにあり、その内容に打てる番号が無い（evidence-codebase.md）。
- `fcitx5-sekka/CMakeLists.txt:29` の `pkg_check_modules(SEKKA ... sekka>=0.1)` のため、libsekka 0.7.0 と組み合わせてもビルドが通り、登録中のカーソルが README の説明どおりに動かない（`sekka_context_get_preedit_cursor_pos` の登録中の意味は M004 で変わった）。

## Users

開発者本人（yuta、単独）。公開ミラーの利用者は、正しい版のタグを受け取る側。

## Success criteria

1. 版の5か所が 0.7.1 にそろう: `libsekka/Cargo.toml` の `version = "0.7.1"`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.1 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に足した `<release version="0.7.1" date="…"/>`（日付は版を上げるコミットの日付、`<description>` は付けない）。既存の release 行（0.7.0〜0.1.0）はそのまま残る。`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.0` を含むのは metainfo の過去の release 行だけになる。
2. `fcitx5-sekka/CMakeLists.txt` の `pkg_check_modules` が `sekka>=0.7.1` を求め、`cargo cinstall` した libsekka 0.7.1 に対して fcitx5-sekka の configure とビルドが通る。
3. project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | adjacency | criterion SC1 | 新しい release 行は先頭に足し、既存の 0.7.0〜0.1.0 の行は消さない・書き換えない |
| E2 | SC2 | boundary | criterion SC2 | 下限はちょうど `0.7.1`（`0.7` や `0.7.0` ではない）。libsekka 0.7.1 自身は条件を満たす |
| E3 | SC3 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 版上げのついでに変換の挙動や C ABI を変えること | judgment | 差分が版の文字列・`Cargo.lock` の sekka の版・metainfo の release 行・`pkg_check_modules` の下限だけか |
| N2 | SC2 | 下限を上げる以外に、ビルドの条件や依存を変えること | judgment | `CMakeLists.txt` の差分が `project()` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限の3か所だけか |
| N3 | SC3 | テストの期待値を緩めたり xfail・skip を足したりして通すこと | judgment | 既存テストの期待値・マーカーに弱める差分が無いか |

裁定（2026-11-28）: 端と禁止事項は「E1-E3, N1-N3: 全部 recommended   approve」。

## Scope: in

- 版の5か所を 0.7.1 にする（SC1）。
- `pkg_check_modules` の下限を `sekka>=0.7.1` にする（SC2）。

## Scope: out (vetoes)

- 公開リポジトリへの push、`v0.7.1` のタグ付け、origin の `mirror/*` の更新 — 「1-6: 全部 recommended」の Q1 (a): M002 と同じく ship と merge の後の手作業。英語のメッセージはサブツリーごとに分けて orchestrator が書き、push の前に見せる（Q4 (a)）。強制 push はユーザーが `!` で打つ。
- GitHub Release の作成 — Q5 (a): 作らない。
- metainfo の `<description>`（変更点）— Q2 (a): release 行は版と日付だけ。
- 変換の挙動・C ABI の変更（N1）。
- libsekka と fcitx5-sekka を別の番号にすること（M002 の方針どおり両方同じ番号）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- 公開（ship 後の手作業、成功基準に入れない）: `PUBLISHING.md` のとおり、libsekka を `--messages` 付きで push → 公開 libsekka に `v0.7.1`（refspec で直接）→ fcitx5-sekka を push → 公開 fcitx5-sekka に `v0.7.1` → origin の `mirror/*` を更新。公開 fcitx5-sekka の CI は公開 libsekka の `v0.7.1` タグでビルドするので、この順を守る。
- integration は pull-request（project default）。PR は merge commit か rebase merge で取り込む。
- Project verify は M005 と同じコマンド（`.project/archive/005-affix-input/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: M005 出荷後の `9ffeca2`。libsekka（Rust、C ABI）と fcitx5-sekka（C++ アドオン）は 0.7.0。この HEAD で project verify が通る（tools/tests 60、cargo test lib 481、ctest 86/86、E2E 269 passed + 1 xfailed、RSS の差 40.1MB）。公開2リポジトリは 0.7.0（`mirror/*` = `cb44cff`）で、公開を待つコミットは両サブツリーとも4本（f61fb3e・87df59c・b5318b0・ccd32a2、件名は日本語）。README に版の記載は無く、CHANGELOG も無い。
- **Must not break**: 変換の挙動と C ABI、既存の metainfo の release 行、公開 fcitx5-sekka の CI が公開 libsekka の `v<版>` タグでビルドすること。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#1（libsekka のローカル処理 1ms が測れない）・#2（各リポジトリの可視性を確かめられない）は accept-drift。原文: 「1-6: 全部 recommended」（Q6 (a): 前回の accept-drift を引き継ぐ）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 下限を上げると、手元の古い `.sekka-prefix` にある libsekka 0.7.0 では configure が失敗する。project Verify は先に `cargo cinstall` するので通る見込み。

## Open questions

- none

## Corrections
