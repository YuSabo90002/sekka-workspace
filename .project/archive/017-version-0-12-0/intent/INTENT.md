# Intent — fcitx5-sekka M017

Lane: quick   <!-- 版の数字と SONAME の記述の書き換え（libsekka 4ファイル・fcitx5-sekka 4ファイル・.github/ci/packages.sh）で、1 task・1 wave に収まる。RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- 版の数字と文書・コメントの書き換えだけで、キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない。公開（利用者が flake・Release・パッケージを手にする所）は ship と merge の後の手作業で、この milestone の成果物ではない（「3. (a)」）。 -->

## Summary

M016 で公開2リポジトリ用の Nix flake・Cachix へ push する CI・`v*` のタグで deb/rpm を GitHub Release に添付する CI と、README のインストールの節を足し、`FetchSkkJisyo.cmake` の不具合を直したが、版は 0.11.0 のままで公開もしていない（公開リポジトリは `v0.11.0`、origin の `mirror/*` は `e186de3`）。M017 は両サブツリーの版を 0.12.0 にそろえ、fcitx5-sekka の CI 用の版の行・libsekka の下限・`fcitx5-sekka/flake.nix` の libsekka のタグを 0.12.0 に上げ、metainfo に 0.12.0 の `<release>` を足す。版上げで変わる SONAME（`libsekka.so.0.11` → `libsekka.so.0.12`）の記述を、libsekka の README 日英・`fcitx5-sekka/packaging/nfpm.yaml` のコメント・`.github/ci/packages.sh`（コメントと ldd の確認）で直す。公開（`tools/mirror.sh --push`・公開リポジトリへの `v0.12.0` タグ・`fcitx5-sekka/flake.lock` の作成・origin の `mirror/*`）は ship と merge の後の手作業（`PUBLISHING.md` の順）。

## Problem

- M016 の成果（flake・Cachix・Release・deb/rpm）は公開されておらず、利用者に届いていない。公開リポジトリの `release.yml` は `v*` のタグで動くので、新しい版のタグが要る（evidence-codebase.md）。
- 手元の libsekka・fcitx5-sekka は配布まわりが変わったのに版は公開済みの 0.11.0 と同じ。
- `fcitx5-sekka/flake.nix:7` の libsekka のタグ（`v0.11.0`）は `GITHUB_ACTION_BUILD_SEKKA_VERSION` と一致しなければ `bin/check_libsekka_tag.sh`（tools/tests と公開 CI が呼ぶ）が落ちる。
- `lib/libsekka.so.0.11` の記述は「0.11.0」で探しても当たらず、版上げで実際のファイル名と食い違う（`libsekka/README.md:66`・`README.en.md:77`・`fcitx5-sekka/packaging/nfpm.yaml:14`・`.github/ci/packages.sh:15,145`）。

## Users

開発者本人（単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者と CI。

## Success criteria

1. libsekka の版が 0.12.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.0` があってその SONAME が `libsekka.so.0.12` である。
2. fcitx5-sekka の版の4か所が 0.12.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。`bin/check_libsekka_tag.sh` が実際のツリーで終了コード 0 を返す。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.12.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.11.0〜0.1.0）は1文字も変わらない。
3. 0.12.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` があり、`libsekka.so.0.11` は無い。flake のビルド（`nix build ./libsekka` と `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`）の出力にも `lib/libsekka.so.0.12` があり、`sekka.so` の `NEEDED` が `libsekka.so.0.12` である。
4. SONAME の記述が `libsekka.so.0.12` になる: `libsekka/README.md:66` と `libsekka/README.en.md:77` の `lib/libsekka.so.0.11`、`fcitx5-sekka/packaging/nfpm.yaml:14` のコメント、`.github/ci/packages.sh:15` のコメントと `:145` の `grep -q "libsekka.so.0.11 => /"`。直した後、版上げで変える行の外のこれらのファイルの行は変わらず、`libsekka/README.md:242`・`README.en.md:260` の「0.11.0 から」の経緯の文と `PUBLISHING.md:96` の「`v0.11.0` には flake が無い」は残る。
5. 差分は SC1〜SC4 の9ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・metainfo・`fcitx5-sekka/packaging/nfpm.yaml`・`.github/ci/packages.sh`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。`fcitx5-sekka/flake.lock` は作らない。project Verify（M016 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版の文字列はちょうど `0.12.0`（`0.12`・`0.12.0-dev`・`v0.12.0` ではない）。SONAME はちょうど `libsekka.so.0.12` |
| E2 | SC2 | boundary | criterion SC2 | CMakeLists の3か所はどれもちょうど `0.12.0`、下限は `>=0.12.0`。flake.nix のタグはちょうど `v0.12.0`（`v` 付き） |
| E3 | SC2 | ordering | criterion SC2 | 新しい `<release>` 行は `<releases>` の先頭（0.11.0 の行の前）。日付は land した日で、`YYYY-MM-DD` の形 |
| E4 | SC3 | adjacency | criterion SC3 | `.sekka-prefix/lib` には古い `libsekka.so.0.1`〜`0.11` が残っている。install した `sekka.so` がそれらでなく `libsekka.so.0.12` に結び付く |
| E5 | SC4 | adjacency | criterion SC4 | 「0.11」を含む行のうち、経緯の文（README の「0.11.0 から」・`PUBLISHING.md:96`）と `strsim = "0.11"`・依存 crate の版は版上げの対象でないので変えない |
| E6 | SC5 | none | dismissed | コマンドの合否と差分のファイル一覧だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC5 | 版上げのついでにコード・C ABI・挙動・依存の版を変えること | criterion SC5 | |
| N2 | SC2 | 既存の `<release>` 行を書き換えたり消したりすること、`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えること（`bin/sekka_version.sh`・`bin/check_libsekka_tag.sh` が読む） | criterion SC2 | |
| N3 | SC5 | テストの期待値を緩める・xfail・skip・`#[allow]` を足して通すこと、`check_libsekka_tag.sh` の確認を緩めること | judgment | 差分に期待値やマーカー・確認を弱める変更が無いか |
| N4 | SC5 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC1 | milestone の中で公開リポジトリへ push・タグを付けること、origin の `mirror/*` を動かすこと、`fcitx5-sekka/flake.lock` を作ること、Cachix のトークンの値をどこかに書くこと | judgment | task の記録・コマンド・差分に `--push`・公開リモートへの push・`mirror/*` の push・`flake.lock`・トークンが無いか |
| N6 | SC3 | `NEEDED` を合わせるために、CMake のリンクの仕方（静的リンク・rpath・リンクするライブラリの直書き）を変えること | judgment | `fcitx5-sekka/CMakeLists.txt` の差分が版の3か所だけか（`PkgConfig::SEKKA` でリンクしたまま） |
| N7 | SC4 | 経緯の文（「0.11.0 から」・`v0.11.0` には flake が無い）を 0.12 に書き換えること | criterion SC4 | |

裁定（2026-12-04）: 目標は「版上げ」。範囲は「1. (a) 2. (a) 3. (a) 4. (a)」（1: libsekka・fcitx5-sekka とも 0.12.0、下限 `>=0.12.0`、flake.nix のタグ `v0.12.0`、2: `libsekka.so.0.11` の記述を `.so.0.12` に直す、3: 公開は ship と merge の後の手作業で、#17〜#30 は公開まで accept-drift、4: metainfo の日付は版を上げる作業の日、release-notes は今の版によらない書き方のまま）。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-04）。

## Scope: in

- `libsekka/Cargo.toml`・`libsekka/Cargo.lock` の版を 0.12.0 にする（SC1）。
- `fcitx5-sekka/CMakeLists.txt` の `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限、`fcitx5-sekka/flake.nix` の libsekka のタグを 0.12.0 にし、metainfo に 0.12.0 の `<release>` を足す（SC2）。
- SONAME の記述を `libsekka.so.0.12` に直す: libsekka の README 日英、`fcitx5-sekka/packaging/nfpm.yaml` のコメント、`.github/ci/packages.sh` のコメントと ldd の確認（SC4、「2. (a)」）。

## Scope: out (vetoes)

- 公開（`tools/mirror.sh --push`、公開 libsekka・fcitx5-sekka への `v0.12.0` タグ、`fcitx5-sekka/flake.lock` の作成とコミット、origin の `mirror/*` の push、GitHub Release、Cachix への push）— ship と merge の後の手作業（「3. (a)」）。
- fcitx5-sekka だけを 0.12.0 にすること — 「1. (a)」。
- `libsekka.so.0.11` の記述をそのまま残すこと — 「2. (a)」。
- `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` に 0.12.0 の変更点を足すこと — 「4. (a)」。
- README のインストールの節（#17〜#30）を公開前の状態に合わせて書き換えること — 「3. (a)」（accept-drift）。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- コード・C ABI・`fcitx5-sekka/bin/check_libsekka_tag.sh`（`:21` のコメントは入力の形の例で、版の主張ではない）・`PUBLISHING.md`・`.planning/`・`specs/` の書き換え。
- issue #2「Windows版」・fcitx5-sekka issue #4（変換した後のヒント）— この milestone では扱わない。
- 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方・M016 の flake・パッケージ・CI を壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントと `README.en.md` は英語（README は日英同じ内容）。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 版上げは M015（`.project/archive/015-version-0-11-0/`）と同じ形にし、M016 で増えた `fcitx5-sekka/flake.nix` のタグを同じ版にそろえる。
- Cachix のトークンの値はどこにも書かない（M016 N1）。
- 公開（ship 後の手作業）: `PUBLISHING.md` の順（libsekka を公開してタグ → `nix flake lock ./fcitx5-sekka` → コミット → fcitx5-sekka を公開してタグ）。M016 と M017 のコミットは件名が日本語なので `tools/mirror.sh --messages` の英語メッセージが要る（サブツリーごとにディレクトリを分ける）。
- Project verify は M016 と同じコマンド（`.project/archive/016-release-binaries/plan/PLAN.md`）。deb/rpm のコンテナのビルド（`.github/ci/packages.sh`）は Project verify に入れない。

## Current state (brownfield only)

- **What exists**: `fb8e39b`（M016 取り込み後）。版は両サブツリーとも 0.11.0（公開済みの 0.11.0 は M015 まで）。0.11.0 からの製品コード（`libsekka/src`・`fcitx5-sekka/src`）の差分は無く、変わったのは配布まわり（flake・パッケージ・公開 CI）・README・`FetchSkkJisyo.cmake` の修正。project Verify は `fb8e39b` で通る（flake のビルド4つ、tools/tests 147、cargo test 568 passed 1 ignored、ctest 120/120、E2E 366 passed、RSS 40.2MB）。版の記述は `libsekka/Cargo.toml:3`・`Cargo.lock:667`・`fcitx5-sekka/CMakeLists.txt:2,28,29`・`fcitx5-sekka/flake.nix:7`・metainfo の `<release>` 行、SONAME の記述は `libsekka/README.md:66`・`README.en.md:77`・`fcitx5-sekka/packaging/nfpm.yaml:14`・`.github/ci/packages.sh:15,145`（evidence-codebase.md）。Cachix のキャッシュ `sekka` と secret `CACHIX_AUTH_TOKEN` は作成済みで、キャッシュは空（DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方（M001〜M014）、C ABI、M016 の flake・パッケージ・公開 CI、公開ミラーの手順。
- **Doc-vs-code rulings**: #9・#10（憲章 IV の 5ms・1ms）→ accept-drift（「#9 accept-drift, #10 accept-drift」、M011 の裁定を保つ）。#17〜#30（M016 のインストールの節の、公開して初めて真になる主張）→ accept-drift（「3. (a)」、2026-12-04。公開は ship と merge の後の手作業）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 0.12.0 で SONAME が `libsekka.so.0.12` に変わるので、手元の fcitx5-sekka は libsekka の cinstall の後に再ビルド・再 install が要る。project Verify はその順で走るので SC3・SC5 で確かめる。
- `.github/ci/packages.sh` の ldd の確認（SC4）はコンテナでのビルドが要り Project verify に入らない。task の Verify で文字列を静的に確かめる。
- 公開 CI（`nix.yml`・`release.yml`）が `v0.12.0` で通ることと、Cachix への push・Release の作成は、公開リポジトリへのタグ push の後にしか確かめられない（ship 後の手作業）。最初の本番の実行なので、失敗したタグは workflow の再実行では直せない。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
