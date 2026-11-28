# Intent — fcitx5-sekka M011

Lane: quick   <!-- 版の数字を書き換える4ファイル（＋Cargo.lock）だけの1つの task に収まり、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- 版の数字の書き換えだけで、キー入力・設定画面・README の挙動や表示は変わらない。公開（利用者が新しい版を手にする所）は ship 後の手作業で、この milestone の成果物ではない。 -->

## Summary

M010 で libsekka に C ABI の関数 `sekka_context_set_key_options` を足し、fcitx5-sekka がそれを呼ぶようになったが、版は 0.7.2 のままで、公開 libsekka の `v0.7.2` にはその関数が無い。このまま fcitx5-sekka を公開すると、公開 fcitx5-sekka の CI（公開 libsekka の `v0.7.2` でビルドする）がリンクで落ちる。M011 は両サブツリーの版を 0.8.0 にそろえ、fcitx5-sekka の CI 用の版の行と libsekka の下限を 0.8.0 に上げ、metainfo に 0.8.0 の `<release>` を足す。公開（`tools/mirror.sh --push`・公開リポジトリへのタグ・origin の `mirror/*`）は ship と merge の後の手作業。

## Problem

- 公開 libsekka の `v0.7.2`（`1170ecc`）には `sekka_context_set_key_options` が無い。fcitx5-sekka は `fcitx5-sekka/src/sekka.cpp:864` でそれを呼び、公開 fcitx5-sekka の CI は `fcitx5-sekka/CMakeLists.txt:28` の `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2` が指す公開 libsekka の `v0.7.2` でビルドする（evidence-codebase.md）。
- 下限の `pkg_check_modules(... sekka>=0.7.1)`（`CMakeLists.txt:29`）は新しい関数を持たない版も通すので、古い libsekka に対する失敗が configure でなくリンク時に出る。
- 手元の `.sekka-prefix` の `libsekka.so.0.7.2` は新しい関数を含み、公開の 0.7.2 は含まない。同じ「0.7.2」が2種類の ABI を指している。SONAME は `libsekka.so.0.7` のままなので、新しい fcitx5-sekka が古い 0.7 の .so に実行時に結び付きうる。

## Users

開発者本人（yuta、単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者と CI。

## Success criteria

1. libsekka の版が 0.8.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.8.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.8.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.8.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.8.0` があってその SONAME が `libsekka.so.0.8` である。
2. fcitx5-sekka の版の3か所が 0.8.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.8.0" date="<YYYY-MM-DD>"/>` が1行増え、日付は版上げの task が bound branch に land した日（ユーザーの裁定「取り込む日」）。既存の `<release>` 行（0.7.2〜0.1.0）は1文字も変わらない。
3. 0.8.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.8` があり、`libsekka.so.0.7` は無い。
4. 差分は SC1・SC2 の4ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M010 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版の文字列はちょうど `0.8.0`（`0.8`・`0.8.0-dev`・`v0.8.0` ではない）。SONAME はちょうど `libsekka.so.0.8` |
| E2 | SC2 | boundary | criterion SC2 | CMakeLists の3か所はどれもちょうど `0.8.0`。下限は `>=0.8.0`（`>0.7.2` や `>=0.8` ではない） |
| E3 | SC2 | ordering | criterion SC2 | 新しい `<release>` 行は `<releases>` の先頭（0.7.2 の行の前）。日付は land した日で、`YYYY-MM-DD` の形 |
| E4 | SC3 | adjacency | criterion SC3 | `.sekka-prefix/lib` には古い `libsekka.so.0.1`〜`0.7` が残っている。install した `sekka.so` がそれらでなく `libsekka.so.0.8` に結び付く |
| E5 | SC4 | none | dismissed | コマンドの合否と差分のファイル一覧だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC4 | 版上げのついでにコード・C ABI・挙動・依存の版を変えること | criterion SC4 | |
| N2 | SC2 | 既存の `<release>` 行を書き換えたり消したりすること、`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えること（`bin/sekka_version.sh` が読む） | criterion SC2 | |
| N3 | SC4 | テストの期待値を緩める・xfail・skip・`#[allow]` を足して通すこと | judgment | 差分に期待値やマーカーを弱める変更が無いか |
| N4 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC1 | milestone の中で公開リポジトリへ push・タグを付けること、origin の `mirror/*` を動かすこと | judgment | task の記録・コマンドに `--push`・公開リモートへの push・`mirror/*` の push が無いか |
| N6 | SC3 | `NEEDED` を合わせるために、CMake のリンクの仕方（静的リンク・rpath・リンクするライブラリの直書き）を変えること | judgment | `fcitx5-sekka/CMakeLists.txt` の差分が版の3か所だけか（`PkgConfig::SEKKA` でリンクしたまま） |

裁定（2026-11-29）: 挙動は「1: a（0.8.0） 2: a（そろえる） 3: a（>=0.8.0） 4: a（ship 後に手で） 5: a（取り込む日） #9 accept-drift, #10 accept-drift」、端と禁止事項は「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」。

## Scope: in

- `libsekka/Cargo.toml`・`libsekka/Cargo.lock` の版を 0.8.0 にする（SC1）。
- `fcitx5-sekka/CMakeLists.txt` の `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限を 0.8.0 にし、metainfo に 0.8.0 の `<release>` を足す（SC2）。

## Scope: out (vetoes)

- 公開（`tools/mirror.sh --push`、公開 libsekka・fcitx5-sekka への `v0.8.0` タグ、origin の `mirror/*` の push、GitHub Release）— 「4: a（ship 後に手で）」: ship と merge の後の手作業。
- 版 0.7.3 — 「1: a（0.8.0）」。
- fcitx5-sekka を 0.7.2 に据え置くこと — 「2: a（そろえる）」。
- 下限を `>=0.7.1` のまま残すこと — 「3: a（>=0.8.0）」。
- metainfo の日付を公開する日にすること — 「5: a（取り込む日）」。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」。
- コード・C ABI・README・`PUBLISHING.md`・`.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 版上げは M006（`f6e2201`）・M008 T002（`4e799ac`）と同じ形の単独 task にする。
- 公開（ship 後の手作業）: `PUBLISHING.md` の「公開の順序とタグ」のとおり libsekka を先に出す。M010 の `31a4d88`・`2592770` と M011 の版上げのコミットが載り、どれも件名が日本語なので `tools/mirror.sh --messages` の英語メッセージが要る。
- Project verify は M010 と同じコマンド（`.project/archive/010-sands-sticky-shift/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: `0cec663`（M010 取り込み後）。版は両サブツリーとも 0.7.2（公開済みの 0.7.2 は M009 まで）。M010 の未公開コミットは libsekka `31a4d88`・fcitx5-sekka `2592770`。project Verify は `0cec663` で通る（tools/tests 60、cargo test lib 542、ctest 101/101、E2E 313 passed + 1 xfailed、RSS の差 40.1MB）。PR #10 と master の CI は全部成功。版の記述は `libsekka/Cargo.toml:3`・`Cargo.lock`・`fcitx5-sekka/CMakeLists.txt:2,28,29`・metainfo の `<release>` 行だけで、版の文字列を固定するテストは無い（evidence-codebase.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift の挙動（M001〜M010）、C ABI、公開ミラーの手順。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#9・#10（憲章 IV の 5ms・1ms が測れない）は accept-drift。原文: 「#9 accept-drift, #10 accept-drift」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 0.8.0 で SONAME が `libsekka.so.0.8` に変わるので、手元の fcitx5-sekka は libsekka の cinstall の後に再ビルド・再 install が要る。project Verify はその順で走るので SC3・SC4 で確かめる。
- 公開 fcitx5-sekka の CI が新しい `v0.8.0` で通ることは、公開リポジトリへのタグ push の後にしか確かめられない（ship 後の手作業）。

## Open questions

- none

## Corrections
