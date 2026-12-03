# Intent — fcitx5-sekka M015

Lane: quick   <!-- 版の数字の書き換え（libsekka 2ファイル・fcitx5-sekka 2ファイル）と libsekka README 日英の1文ずつの直しで、1〜2 task・1 wave に収まる。RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- 版の数字と README の1文の書き換えだけで、キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない。公開（利用者が新しい版を手にする所）は ship と merge の後の手作業で、この milestone の成果物ではない。 -->

## Summary

M014 で libsekka の tier1（SymSpell の段）の候補の並べ方を変え（`55e8d8d`）、fcitx5-sekka の README 日英を直した（`c9c16f4`）が、版は 0.10.0 のままで公開もしていない（公開リポジトリは `v0.10.0`、origin の `mirror/*` は `950fadf`）。M015 は両サブツリーの版を 0.11.0 にそろえ、fcitx5-sekka の CI 用の版の行と libsekka の下限を 0.11.0 に上げ、metainfo に 0.11.0 の `<release>` を足す。あわせて DOCS-AUDIT #15・#16（libsekka README 日英の「挙動は本家に準拠」が M014 後に事実と合わない）を fix-doc で直す。公開（`tools/mirror.sh --push`・公開リポジトリへのタグ・origin の `mirror/*`）は ship と merge の後の手作業。

## Problem

- 公開 libsekka・fcitx5-sekka は `v0.10.0` で、M014 の改善（Henka の 変換 が 262 位→3 位など）が利用者に届いていない（evidence-codebase.md）。
- 手元の libsekka は並べ方が変わったのに版は公開済みの 0.10.0 と同じで、同じ「0.10.0」が2種類の挙動を指している。
- `libsekka/README.md:140`「上記以外のファイルも変換の**挙動**は本家に準拠させているが、コードの移植は行っていない」と `libsekka/README.en.md:155` は、M014 で本家と意図して変えた並べ方（`libsekka/src/context.rs:2272`「This departs from upstream sekka」）と合わない（DOCS-AUDIT #15・#16、stale）。

## Users

開発者本人（単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者と CI。

## Success criteria

1. libsekka の版が 0.11.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.11.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.11.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.11.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.11.0` があってその SONAME が `libsekka.so.0.11` である。
2. fcitx5-sekka の版の3か所が 0.11.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.11.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.10.0〜0.1.0）は1文字も変わらない。
3. 0.11.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.11` があり、`libsekka.so.0.10` は無い。
4. `libsekka/README.md` の `:140` の文が「上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの SymSpell の段の中の候補の並べ方）」の趣旨になり、「本家に準拠させている」という断定が無くなる。`libsekka/README.en.md` の `:155` も同じ内容の英文になる（日英の同じ内容を保つ）。README のほかの行は変わらない。
5. 差分は SC1・SC2・SC4 の6ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo・`libsekka/README.md`・`libsekka/README.en.md`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M014 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版の文字列はちょうど `0.11.0`（`0.11`・`0.11.0-dev`・`v0.11.0` ではない）。SONAME はちょうど `libsekka.so.0.11` |
| E2 | SC2 | boundary | criterion SC2 | CMakeLists の3か所はどれもちょうど `0.11.0`。下限は `>=0.11.0`（`>0.10.0` や `>=0.11` ではない） |
| E3 | SC2 | ordering | criterion SC2 | 新しい `<release>` 行は `<releases>` の先頭（0.10.0 の行の前）。日付は land した日で、`YYYY-MM-DD` の形 |
| E4 | SC3 | adjacency | criterion SC3 | `.sekka-prefix/lib` には古い `libsekka.so.0.1`〜`0.10` が残っている。install した `sekka.so` がそれらでなく `libsekka.so.0.11` に結び付く |
| E5 | SC4 | encoding | criterion SC4 | 日英の2文が同じ内容（日本語版と英語版で例に挙げる変更点と版が同じ）。ほかの行は1文字も変わらない |
| E6 | SC5 | none | dismissed | コマンドの合否と差分のファイル一覧だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC5 | 版上げのついでにコード・C ABI・挙動・依存の版を変えること | criterion SC5 | |
| N2 | SC2 | 既存の `<release>` 行を書き換えたり消したりすること、`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えること（`bin/sekka_version.sh` が読む） | criterion SC2 | |
| N3 | SC5 | テストの期待値を緩める・xfail・skip・`#[allow]` を足して通すこと | judgment | 差分に期待値やマーカーを弱める変更が無いか |
| N4 | SC5 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC1 | milestone の中で公開リポジトリへ push・タグを付けること、origin の `mirror/*` を動かすこと | judgment | task の記録・コマンドに `--push`・公開リモートへの push・`mirror/*` の push が無いか |
| N6 | SC3 | `NEEDED` を合わせるために、CMake のリンクの仕方（静的リンク・rpath・リンクするライブラリの直書き）を変えること | judgment | `fcitx5-sekka/CMakeLists.txt` の差分が版の3か所だけか（`PkgConfig::SEKKA` でリンクしたまま） |
| N7 | SC4 | README の直しで、本家（kiyoka/sekka）の作者への帰属やライセンスの記述を消したり弱めたりすること | judgment | `libsekka/README.md`・`README.en.md` の差分が `:140`・`:155` の1文だけで、移植元の対応表とライセンスの節が変わっていないか |

裁定（2026-12-03）: 目標は「(a) 0.11.0」。挙動と端・禁止事項は「. (a) 2. (a) 3. (a) 4. (a) 端と禁止事項: 全部おすすめ approve」（1: fcitx5-sekka も 0.11.0 にそろえる、2: 下限 `>=0.11.0`、3: metainfo の日付は land した日、4: 公開は ship と merge の後に手で）。

## Scope: in

- `libsekka/Cargo.toml`・`libsekka/Cargo.lock` の版を 0.11.0 にする（SC1）。
- `fcitx5-sekka/CMakeLists.txt` の `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限を 0.11.0 にし、metainfo に 0.11.0 の `<release>` を足す（SC2）。
- `libsekka/README.md:140`・`libsekka/README.en.md:155` を直す（SC4、DOCS-AUDIT #15・#16 の fix-doc）。

## Scope: out (vetoes)

- 公開（`tools/mirror.sh --push`、公開 libsekka・fcitx5-sekka への `v0.11.0` タグ、origin の `mirror/*` の push、GitHub Release）— ship と merge の後の手作業（「4. (a)」）。
- 版 0.10.1 — 「(a) 0.11.0」。
- fcitx5-sekka を 0.10.0 に据え置くこと — 「. (a)」（1. そろえる）。
- 下限を `>=0.10.0` のまま残すこと — 「2. (a)」。
- metainfo の日付を公開する日にすること — 「3. (a)」。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- コード・C ABI・fcitx5-sekka の README・`PUBLISHING.md`・`.planning/`・`specs/` の書き換え。
- issue #2「Windows版」— この milestone では扱わない（Windows版の program は 2026-12-03 にユーザーが取りやめた。材料はローカルのブランチ `windows-sekka-plan`）。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントと `README.en.md` は英語（README は日英同じ内容）。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 版上げは M011（`.project/archive/011-version-0-8-0/`）と同じ形にする。
- 公開（ship 後の手作業）: `PUBLISHING.md` の「公開の順序とタグ」のとおり libsekka を先に出す。M014 の `55e8d8d`（libsekka）・`c9c16f4`（fcitx5-sekka）と M015 のコミットが載り、どれも件名が日本語なので `tools/mirror.sh --messages` の英語メッセージが要る（サブツリーごとにディレクトリを分ける）。
- Project verify は M014 と同じコマンド（`.project/archive/014-fuzzy-completion-ranking/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: `9f597a2`（M014 取り込み後、master の CI 成功）。版は両サブツリーとも 0.10.0（公開済みの 0.10.0 は M013 まで）。M014 の未公開コミットは libsekka `55e8d8d`・fcitx5-sekka `c9c16f4`（README）。project Verify は `9f597a2` で通る（tools/tests 60、cargo test 625、ctest 120/120、E2E 364 passed、RSS 40.2MB）。版の記述は `libsekka/Cargo.toml:3`・`Cargo.lock:667`・`fcitx5-sekka/CMakeLists.txt:2,28,29`・metainfo の `<release>` 行だけ（evidence-codebase.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方（M001〜M014）、C ABI、公開ミラーの手順。
- **Doc-vs-code rulings**: #9・#10（憲章 IV の 5ms・1ms）→ accept-drift（「#9 accept-drift, #10 accept-drift」、M011 の裁定を保つ）。#15（`libsekka/README.md:140`）・#16（`libsekka/README.en.md:155`）→ fix-doc（「2. #15 fix-doc, #16 fix-doc」、2026-12-03）。この milestone の SC4 で直す。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 0.11.0 で SONAME が `libsekka.so.0.11` に変わるので、手元の fcitx5-sekka は libsekka の cinstall の後に再ビルド・再 install が要る。project Verify はその順で走るので SC3・SC5 で確かめる。
- 公開 fcitx5-sekka の CI が新しい `v0.11.0` で通ることは、公開リポジトリへのタグ push の後にしか確かめられない（ship 後の手作業）。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
