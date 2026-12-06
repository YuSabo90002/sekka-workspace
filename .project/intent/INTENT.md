# Intent — fcitx5-sekka M020

Lane: quick   <!-- 1 wave・1 task に収まる: fcitx5-sekka の版の5か所（CMakeLists.txt の3行・flake.nix・metainfo）と flake.lock の作り直し。RESEARCH・NEEDS-USER の未決も wave をまたぐリスクも無い（lock の作り直しと lock のとおりのビルドは inspect が作業用のコピーで通した）。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない。0.12.1 が利用者に届くのは ship・merge の後の手作業の公開の時で、この milestone の成果物は版の文字列と lock までである。 -->

## Summary

M019 で libsekka を 0.12.1 にし、利用者は libsekka `v0.12.1`（公開済み、`0fa5c3a97b3ad67dbfa9149e98476af2839e600a`）で M018 のロック待ちの修正を .deb・.rpm として受け取れるようになった。一方で fcitx5-sekka は 0.12.0 のままで、`fcitx5-sekka/flake.lock` は libsekka `v0.12.0`（修正なし）を固定しているので、Nix で fcitx5-sekka の flake を使う利用者には修正が届かない。また libsekka の README と公開中の Release 本文は「同じ版の fcitx5-sekka を入れる」と案内するが、fcitx5-sekka `v0.12.1` は無い（DOCS-AUDIT #42〜#44）。M020 は fcitx5-sekka を 0.12.1 にし（下限も `sekka>=0.12.1`）、`flake.lock` を libsekka `v0.12.1` で作り直して、merge の後に fcitx5-sekka `v0.12.1` として手作業で公開できる状態にする。fcitx5-sekka のコードは変えない。

## Problem

- Nix で fcitx5-sekka の flake を使う利用者は、lock のとおり libsekka `v0.12.0`（`e6c8133`）でビルドされ、ロック待ちの修正（設定の保存でユーザー辞書を閉じてすぐ開き直す経路を守る）が入らない。
- libsekka の README（日英）と公開中の Release `libsekka v0.12.1` の本文（`libsekka/.github/release-notes.md`）は「同じ版の fcitx5-sekka のパッケージも入れる」と案内するが、fcitx5-sekka の Release は `v0.12.0` が最新（DOCS-AUDIT #42〜#44）。
- 公開2リポジトリの版が 0.12.1 と 0.12.0 でずれている。

## Users

開発者本人（単独。merge と公開を手作業で行う）と、公開 fcitx5-sekka の利用者（Nix・.deb・.rpm・ソースからのビルド）。

## Success criteria

1. fcitx5-sekka の版が 0.12.1 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";` がある（行の形は変えず数字だけ）。`fcitx5-sekka` の根で `./bin/sekka_version.sh` が `0.12.1` を出し、`./bin/check_libsekka_tag.sh` が終了コード 0。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.12.1" date="YYYY-MM-DD"/>` で、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.12.0〜0.1.0）は1文字も変わらない。
2. `fcitx5-sekka/flake.lock` が libsekka `v0.12.1` を固定する: `nodes.libsekka.original.ref` が `v0.12.1`、`nodes.libsekka.locked.rev` が `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。lock は `nix flake lock` で作り（手で書かない）、base からの変化は `libsekka` の節（`lastModified`・`narHash`・`rev`・`ref`）だけで、ほかの節（nixpkgs など）は変わらない。lock のとおりの `nix build ./fcitx5-sekka --no-link`（`--override-input` なし）が成功し、その出力の `lib/fcitx5/sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。
3. 0.12.1 の libsekka（モノレポの `libsekka/`）を cinstall した開発環境で、fcitx5-sekka の cmake（`sekka>=0.12.1` を満たす）・ビルド・install・ctest が通る。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` も成功する。
4. 差分は `fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・`fcitx5-sekka/flake.lock`・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` と `.project/` だけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・README・`PUBLISHING.md` は変わらない。project Verify（M019 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限・タグはどれもちょうど `0.12.1`（下限は `>=0.12.1`、タグは `v0.12.1`）。0.12.0 や 0.13 を残さない |
| E2 | SC1 | ordering | criterion SC1 | metainfo の新しい行は `<releases>` の直後（先頭）。日付は `YYYY-MM-DD`。既存の行は変えない |
| E3 | SC2 | boundary | criterion SC2 | lock の libsekka はちょうど `v0.12.1`＝`0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。`master` や別のタグを指さない |
| E4 | SC2 | adjacency | criterion SC2 | lock の変化は libsekka の節だけ。nixpkgs など `follows` で決まるほかの節は動かさない |
| E5 | SC3 | none | dismissed | コマンドの合否だけで、境界になる値が無い |
| E6 | SC4 | none | dismissed | 差分のファイルの集合とコマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC2 | milestone の中で公開リポジトリへ push・タグを付けること、公開済みの libsekka `v0.12.1`・fcitx5-sekka `v0.12.0` のタグ・Release を変えること、origin の `mirror/*` を動かすこと、Cachix のトークンの値をどこかに書くこと | judgment | task の記録・コマンド・差分に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンが無いか |
| N2 | SC4 | libsekka・fcitx5-sekka のコード・テストの期待値・`check_libsekka_tag.sh` の確認を変える・緩めること | criterion SC4 | |
| N3 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N4 | SC1 | none | dismissed | 版の文字列と metainfo の日付だけで、人の安全・個人情報・公平に関わる値が無い |
| N5 | SC3 | none | dismissed | 開発環境でのビルドとテストの合否だけで、人に向く振る舞いを変えない |

裁定: 「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」（2026-12-06。1: fcitx5-sekka を 0.12.1 にする、2: #42〜#44 は fix-code（fcitx5-sekka 0.12.1 を出して記述を真にする。文書と公開中の Release 本文は変えない）、3: 下限を `sekka>=0.12.1` に上げる、4: `flake.lock` は task の中で `nix flake lock` で作り直し、lock のとおりの `nix build` を成功基準に入れる、5: metainfo の日付は land した日、6: `PUBLISHING.md` に fcitx5-sekka だけを出す手順は書き足さない）。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-06）。

## Scope: in

- `fcitx5-sekka/CMakeLists.txt`（`project` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限）、`fcitx5-sekka/flake.nix`（libsekka のタグ）、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in`（`<release>` の1行）: SC1。
- `fcitx5-sekka/flake.lock` の作り直し（SC2、`PUBLISHING.md` の手順 2 の後半をこの milestone の task で行う）。
- DOCS-AUDIT #42〜#44 は fix-code として、この版上げと merge の後の公開で解消する。

## Scope: out (vetoes)

- libsekka の変更（版・コード・README・release-notes）— libsekka は M019 で 0.12.1 になり公開済み。
- README・release-notes・`PUBLISHING.md` の書き換え — 「2. (a)」「6. (a)」（2026-12-06）。
- fcitx5-sekka のコード・テストの変更。
- 公開（fcitx5-sekka の公開 master への push と `v0.12.1` のタグ、origin の `mirror/*` の push、GitHub Release）— ship と merge の後の手作業。公開済みのタグと Release は変えない。
- issue #2「Windows版」・fcitx5-sekka issue #4（変換した後のヒント）。
- 憲章 IV の 5ms・1ms を測る計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方・M016 の flake・パッケージ・CI・M018 のロック待ちを壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は checks の完了・成功を待ってから merge commit か rebase merge で取り込む（`PUBLISHING.md`「PR の取り込み（merge）」）。
- `flake.lock` の作り直しは公開 libsekka（GitHub）を取りに行く（ネットワークが要る）。
- Cachix のトークンの値はどこにも書かない（M016 N1）。
- Project verify は M019 と同じコマンド（`.project/archive/019-libsekka-0-12-1/plan/PLAN.md`）。deb/rpm のコンテナのビルド（`.github/ci/packages.sh`）は入れない。

## Current state (brownfield only)

- **What exists**: `d183493`（M019 取り込み後）。libsekka 0.12.1（SONAME `libsekka.so.0.12`）、公開 libsekka は master・`v0.12.1`＝`0fa5c3a`（tree は `d183493:libsekka` と同一、Release に4つの添付、Nix・Release の CI は成功）。fcitx5-sekka は 0.12.0、公開 fcitx5-sekka は master・`v0.12.0`＝`7e15d6e`（tree は `d183493:fcitx5-sekka` と同一）。`fcitx5-sekka/flake.lock` は libsekka `v0.12.0`（`e6c8133`）を固定。fcitx5-sekka の版の場所は `CMakeLists.txt:2,28,29`・`flake.nix:7`・`flake.lock`・metainfo `:17`。`GITHUB_ACTION_BUILD_SEKKA_VERSION` は `bin/sekka_version.sh` を通して nFPM の依存 `libsekka >= <版>` にもなる。inspect が作業用のコピーで版を 0.12.1 にして `nix flake lock` を試し、lock の変化は libsekka の節の4行、`check_libsekka_tag.sh` は 0、lock のとおりの `nix build` は成功した。project Verify は `d183493` で通る（E2E 366 passed、ctest 120/120、tools/tests 153）（evidence-codebase.md・DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方、ユーザー辞書の開き方（M018 のロック待ち）、C ABI、M016 の flake・パッケージ・公開 CI、公開ミラーの手順。
- **Doc-vs-code rulings**: #9・#10 → accept-drift（M011）。#39 → accept-drift（M018、次の公開で確かめるまで）。#41 は PR #19 で verified。#42・#43・#44（「同じ版の fcitx5-sekka」）→ fix-code（「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」の「2. (a)」、2026-12-06）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- モノレポの CI（`.github/workflows/ci.yml`）は fcitx5-sekka の flake を `--override-input` でしかビルドしないので、lock のとおりのビルドは milestone の task の Verify と公開 fcitx5-sekka の `nix.yml` だけが確かめる（evidence-codebase.md）。
- `flake.lock` の作り直しと lock のとおりの `nix build` はネットワークと GitHub に依存する。
- #42〜#44 は fcitx5-sekka `v0.12.1` の公開（merge の後の手作業）まで stale のまま残る。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
