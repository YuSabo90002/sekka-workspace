# Intent — fcitx5-sekka M022

Lane: quick   <!-- 1 wave・2 task に収まる見込み: (T001) 版上げのコマンドとそのテスト・それを使った libsekka 0.13.0／fcitx5-sekka 0.13.0 の版上げ・lock の削除・パッケージの依存の上限、(T002) PUBLISHING.md・CLAUDE.md・README 日英・release-notes の文書。ファイルは重ならない。RESEARCH・NEEDS-USER の未決も wave をまたぐリスクも無い（仕組みの読み直しは define で済んだ）。 -->

Review panel: off

Finding skeptics: off

Surfaces: 版上げのコマンド（開発者が monorepo の根で打つ `tools/` の CLI）   <!-- キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない。0.13.0 が利用者に届くのは ship・merge の後の手作業の公開の時。 -->

## Summary

M021（変換した後のヒント、issue #4）は `master`（`f16c486`）にあるが未公開で、これまでの運用では公開のたびに「libsekka の版上げ milestone → 公開 → fcitx5-sekka の版上げと `flake.lock` の milestone → 公開」と milestone を2つ回していた。これから Windows 版（libsekka の3つ目の利用者）を作るので、その前に版上げと公開の仕組みを作り直す。M022 は、(1) 利用者（fcitx5-sekka、将来の Windows 版）が自分の版を持ち libsekka には下限で依存する運用を文書で決め、(2) 版の書き換えを1つのコマンドにまとめ、(3) `fcitx5-sekka/flake.lock` は monorepo から消して公開の途中で `nix flake lock` と小さな PR で入れ直す手順にし、(4) .deb・.rpm の libsekka への依存に次のマイナー版の手前までの上限を足し（SONAME の変化で壊れる組み合わせを apt・dnf が拒む）、(5) 版上げは機能の milestone の最後の task で行う決まりにする。そのうえで新しい仕組みで libsekka と fcitx5-sekka を 0.13.0 に上げ、merge の後の手作業の公開1回で M021 を出せる状態にする。

## Problem

- 公開のたびに milestone を2つ回す。原因は `fcitx5-sekka/bin/check_libsekka_tag.sh` が `flake.lock` の libsekka のタグを `GITHUB_ACTION_BUILD_SEKKA_VERSION` と照らし、`flake.lock` は公開済みのタグでしか作れないことと、版上げだけの milestone を別に作ってきた運用（M019・M020）。
- fcitx5-sekka の版と「依存する libsekka の版」（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）は仕組みの上では別の行だが、習慣で同じ番号にしてきた。文書（libsekka の README・release-notes の「同じ版の fcitx5-sekka」、fcitx5-sekka の README の「同じ版の libsekka」）もそれを前提にしている。
- libsekka はマイナー版ごとに SONAME が変わる（`libsekka.so.0.12` → `.so.0.13`）のに、fcitx5-sekka の .deb・.rpm の依存は `libsekka (>= 0.12.1)` だけで上限が無い（`fcitx5-sekka/packaging/nfpm.yaml`）。libsekka 0.13.0 だけを入れ替えると fcitx5-sekka 0.12.1 の `sekka.so` が読み込めなくなる。
- 版の文字列が `libsekka/Cargo.toml`・`Cargo.lock`・README 日英（SONAME）・`.github/ci/packages.sh`・`fcitx5-sekka/CMakeLists.txt` の3行・`flake.nix`・metainfo・`nfpm.yaml` の注記に散っていて、毎回手で書き換えている。
- Windows 版の計画（ローカルブランチ `windows-sekka-plan` の ROADMAP M001）も windows-sekka を公開 libsekka の版タグへの git 依存にする形で、今の運用のままでは同じ手間が増える。

## Users

開発者本人（単独。版上げ・merge・公開を手作業で行う）と、公開 libsekka・fcitx5-sekka の利用者（.deb・.rpm・Nix・ソースからのビルド）。

## Success criteria

1. libsekka の版が 0.13.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.13.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.13.0"`（`Cargo.lock` の変化はこの1行だけ）。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.13.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` があってその SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` がある。SONAME を書いている箇所（`libsekka/README.md`・`libsekka/README.en.md` のインストールされるファイルの列挙、`.github/ci/packages.sh` の注記と `ldd` の確認、`fcitx5-sekka/packaging/nfpm.yaml` の注記）がすべて `libsekka.so.0.13` になり、`libsekka.so.0.12` は monorepo（`.planning/`・`specs/`・`.project/` を除く）に残らない。
2. fcitx5-sekka の版が 0.13.0 になり、依存する libsekka も 0.13.0 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.13.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.13.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.13.0";`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.13.0" date="YYYY-MM-DD"/>`（日付は版上げの task が bound branch に land した日。既存の `<release>` 行は1文字も変わらない）。`fcitx5-sekka/flake.lock` は削除されている。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0（lock が無いので `flake.nix` と版だけを照らす）。0.13.0 の libsekka を cinstall した開発環境で fcitx5-sekka の cmake・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.13` がある。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` が lock 無しで成功する。
3. fcitx5-sekka の .deb・.rpm の libsekka への依存に上限が付く: `GITHUB_ACTION_BUILD_SEKKA_VERSION` が `0.13.0` のとき、.deb は `libsekka (>= 0.13.0)` と `libsekka (<< 0.14)`、.rpm は `libsekka >= 0.13.0` と `libsekka < 0.14` に依存する。上限は `GITHUB_ACTION_BUILD_SEKKA_VERSION` から `fcitx5-sekka/packaging/build-packages.sh` が計算し、`CMakeLists.txt` に版の行を増やさない。計算は、メジャーが 0 のときは次のマイナー（`0.13.0`→`0.14`、`0.9.3`→`0.10`）、メジャーが 1 以上のときは次のメジャー（`1.2.0`→`2`）。この計算と `nfpm.yaml` の依存の行は `tools/tests` のテストで確かめる（コンテナでのパッケージのビルドは project Verify に入れない）。
4. 版上げのコマンドが `tools/` にあり、開発者は1回の実行で1つのサブツリーの版の書き換えを済ませられる: libsekka の版を指定すると SC1 の箇所（Cargo.toml・Cargo.lock の `sekka` の1行・マイナー以上が変わったときの SONAME の箇所）を書き換える。fcitx5-sekka の版を指定すると project の版と metainfo の新しい `<release>` 行（日付は引数か今日）を書き換え、依存する libsekka の版を指定すると `GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限・`flake.nix` のタグを書き換えて `fcitx5-sekka/flake.lock` を消す。書き換えた（消した）ファイルの一覧を出して終了コード 0 で終わる。`X.Y.Z` の形でない版・今と同じかより古い版は、何も書き換えずに理由を出して 0 以外で終わる。コミット・push・タグはしない。SC1・SC2 の版上げは、このコマンドの出力そのもので作る（手で直した差分を混ぜない）。コマンドの振る舞いは `tools/tests` のテスト（tmp に写した木で実行）で確かめる。
5. 文書が新しい運用を書く: `PUBLISHING.md` に (i) 利用者（fcitx5-sekka、将来の Windows 版）は自分の版を持ち、libsekka には `GITHUB_ACTION_BUILD_SEKKA_VERSION`（下限・flake のタグ・.deb/.rpm の依存の下限）で依存すること、libsekka のマイナー版上げでは SONAME が変わるので fcitx5-sekka も上げて出し直すこと、パッチ版だけなら fcitx5-sekka を出し直さなくてよいこと、(ii) 版上げは SC4 のコマンドで行い、機能の milestone の最後の task で行う（版上げだけの milestone を作らない）こと、(iii) `fcitx5-sekka/flake.lock` は monorepo に置かず、公開の手順 2 と 3 の間で `nix flake lock ./fcitx5-sekka` を走らせ、普通のブランチにコミットして PR を出し、checks の成功を待って merge してから fcitx5-sekka を公開すること（`master` へ直接 push しない）を書く。`CLAUDE.md` のコマンドの節に版上げのコマンドがある。libsekka の README 日英・`libsekka/.github/release-notes.md` と fcitx5-sekka の README 日英・`fcitx5-sekka/.github/release-notes.md` の「同じ版の libsekka／fcitx5-sekka」を前提にした記述は、「fcitx5-sekka が求める版の libsekka（同じマイナー版の中でそれ以上）」に直り、日英は同じ内容。`tools/tests/test_readme_install.py`（`e186de3` の行を同じ順で残すこと、`PUBLISHING.md` のリリースの段の順）は変えずに通る。
6. project Verify（M021 と同じコマンド）がレビュー対象 HEAD ですべて通る。`libsekka/src/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・`e2e/` は変わらない（変換・確定・ヒントなどの振る舞いと C ABI は変わらない）。`fcitx5-sekka/bin/check_libsekka_tag.sh` と既存の `tools/tests` のテストは変えない（新しいテストのファイルを足すのはよい）。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版はちょうど 0.13.0、SONAME はちょうど `libsekka.so.0.13`。`.so.0.12` を残さない |
| E2 | SC1 | adjacency | criterion SC1 | `Cargo.lock` は `sekka` の版の1行だけ変わる。依存の版を動かさない |
| E3 | SC2 | boundary | criterion SC2 | 4か所（project の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限・flake のタグ）はどれもちょうど 0.13.0（下限は `>=0.13.0`、タグは `v0.13.0`） |
| E4 | SC2 | ordering | criterion SC2 | metainfo の新しい行は `<releases>` の直後（先頭）。既存の行は変えない |
| E5 | SC2 | empty | criterion SC2 | `flake.lock` が無い状態で `check_libsekka_tag.sh` は 0、`--override-input` のビルドは成功する |
| E6 | SC3 | boundary | criterion SC3 | 上限の計算: `0.13.0`→`0.14`、`0.9.3`→`0.10`（桁上がり）、`1.2.0`→`2`（メジャー 1 以上は次のメジャー） |
| E7 | SC4 | boundary | criterion SC4 | パッチ版だけの上げ（例 0.13.0→0.13.1）では SONAME の箇所を書き換えず、マイナー以上の上げでだけ書き換える |
| E8 | SC4 | empty | criterion SC4 | 版の引数が無い・`X.Y.Z` の形でない（`0.13`・`v0.13.0`・`0.13.0-rc1`）ときは何も書き換えずに 0 以外で終わる |
| E9 | SC4 | idempotency | criterion SC4 | 今と同じ版・より古い版を指定すると何も書き換えずに 0 以外で終わる（2回目の実行で metainfo の行が2つにならない） |
| E10 | SC4 | ordering | held-out | fcitx5-sekka で依存する libsekka の版だけを上げて自分の版を変えないこと、自分の版だけを上げて依存を変えないことの両方ができる（tmp の木でのテストが、どちらも変えるべき箇所だけが変わることを確かめる） |
| E11 | SC5 | none | dismissed | 文書の記述の有無と既存の行の保存で、境界になる値が無い（既存の行の保存は `test_readme_install.py` が確かめる） |
| E12 | SC6 | none | dismissed | コマンドの合否と差分のファイルの集合だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC4 | milestone の中で公開リポジトリへ push・タグを付けること、公開済みのタグ・Release を変えること、origin の `mirror/*` を動かすこと、Cachix のトークンの値をどこかに書くこと。版上げのコマンドがコミット・push・タグ・公開をすること | judgment | task の記録・コマンド・差分に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンが無いか。コマンドのコードに `git commit`・`git push`・`git tag`・`gh` の呼び出しが無いか |
| N2 | SC6 | `check_libsekka_tag.sh` の確認を変える・緩めること、既存の `tools/tests` のテストを書き換えて通すこと | criterion SC6 | |
| N3 | SC6 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N4 | SC5 | README・release-notes の日英の内容がずれること、利用者に壊れる組み合わせ（SONAME の違う libsekka と fcitx5-sekka）を入れるよう案内すること | judgment | 日英の組で同じことを書いているか。インストールの案内が「fcitx5-sekka が求める版の libsekka」を入れさせているか |
| N5 | SC3 | none | dismissed | パッケージの依存の式だけで、人の安全・個人情報・公平に関わる値が無い（壊れる組み合わせを防ぐ向きの変更） |
| N6 | SC1 | none | dismissed | 版の文字列と SONAME の書き換えだけで、人に向く振る舞いを変えない |
| N7 | SC2 | none | dismissed | 版の文字列・metainfo の日付・lock の削除だけで、人に向く振る舞いを変えない |

裁定: 目標は「作り直しをやるマイルストーンとするのはどうだ?この版をリリースしおわったらWindows版を作ろうとしていたから」（2026-12-07）。範囲は「1. (a) 2. (a) 3. (a) 4. (a)」（2026-12-07。1: 公開の仕組みの作り直しと M021 を出す 0.13.0 の版上げを1つの milestone で、2: 利用者は自分の版を持ち libsekka には下限で依存する、3: 今回の fcitx5-sekka は 0.13.0 にそろえる、4: milestone の中では lock を消し、公開の途中に小さな PR で入れ直す）。「1. (a) 2. (a)」（2026-12-07。1: .deb・.rpm の依存に次のマイナー版の手前までの上限を M022 で足す、2: 版上げのコマンドは `tools/` に置き、公開しない）。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-07）。

## Scope: in

- 版上げのコマンド（`tools/`、公開しない）とその `tools/tests` のテスト: SC4。
- そのコマンドでの libsekka 0.13.0（Cargo.toml・Cargo.lock・SONAME の箇所）: SC1。
- そのコマンドでの fcitx5-sekka 0.13.0（CMakeLists.txt の3行・flake.nix・metainfo）と `fcitx5-sekka/flake.lock` の削除: SC2。
- `fcitx5-sekka/packaging/build-packages.sh`・`nfpm.yaml` の依存の上限とそのテスト: SC3。
- `PUBLISHING.md`・`CLAUDE.md`・libsekka と fcitx5-sekka の README 日英・`.github/release-notes.md`（両サブツリー）: SC5。

## Scope: out (vetoes)

- 公開（libsekka・fcitx5-sekka の公開 master への push と `v0.13.0` のタグ、`flake.lock` を入れ直す PR、origin の `mirror/*` の push、GitHub Release）— ship と merge の後の手作業。公開済みのタグと Release は変えない。
- issue #4 を閉じること（公開の後）、issue #2「Windows版」と windows-sekka の作業。
- `check_libsekka_tag.sh` の確認の変更（define で、版の縛りは `GITHUB_ACTION_BUILD_SEKKA_VERSION` の行にあり、確認を作り直す必要が無いとわかった）。
- libsekka・fcitx5-sekka のコード・C ABI・テストの変更、`e2e/` の変更。
- 憲章の改訂（版の運用は `PUBLISHING.md` に書く）。
- 憲章 IV の 5ms・1ms を測る計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- 変換・確定・登録・SandS・sticky shift・ヒント（M012・M021）・候補ウィンドウのページ送り・M014 の並べ方・M016 の flake・パッケージ・公開 CI・M018 のロック待ちを壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/`・`tools/` の文書は日本語。公開サブツリー内のコメントは英語。`README.en.md` は `README.md` と同じ内容。
- task の Verify は固定の base SHA と比べる（HEAD 比較の `git diff --quiet` を使わない。M019 の教訓）。
- `README.md`・`README.en.md`（両サブツリー）・`PUBLISHING.md` は `tools/tests/test_readme_install.py` が `e186de3` の行を同じ順で残すことを求める。既存の行は変えず、書き足しで直す（M021 の P001 の教訓）。
- integration は pull-request。PR は checks の完了・成功を待ってから merge commit か rebase merge で取り込む（`PUBLISHING.md`「PR の取り込み（merge）」）。
- Cachix のトークンの値はどこにも書かない（M016 N1）。
- Project verify は M021 と同じコマンド（`.project/archive/021-post-conversion-hint/plan/PLAN.md`）。deb/rpm のコンテナのビルド（`.github/ci/packages.sh`）は入れない。

## Current state (brownfield only)

- **What exists**: `f16c486`（M021 取り込み後）。libsekka 0.12.1（SONAME `libsekka.so.0.12`）、fcitx5-sekka 0.12.1。公開は両方 `v0.12.1`（libsekka `0fa5c3a`、fcitx5-sekka `6d66f41`）で M020 の中身、M021 は未公開。`fcitx5-sekka/flake.lock` は libsekka `v0.12.1` を固定。`check_libsekka_tag.sh` は `flake.nix`（と lock）のタグを `GITHUB_ACTION_BUILD_SEKKA_VERSION`（`bin/sekka_version.sh`）と照らし、fcitx5-sekka 自身の版は公開側の `release.yml` がタグと照らすだけ。`build-packages.sh` は `bin/sekka_version.sh` を .deb/.rpm の依存の下限 `SEKKA_LIB_VERSION` にする（上限なし）。monorepo の CI は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` でしかビルドしない。project Verify は `f16c486` で通る（E2E 398 passed、ctest 120/120、tools/tests 153）（evidence-codebase.md・DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方、ユーザー辞書の開き方（M018 のロック待ち）、C ABI、M016 の flake・パッケージ・公開 CI、公開ミラーの手順（`tools/mirror.sh`）。
- **Doc-vs-code rulings**: 新しいずれは無い。#9・#10 → accept-drift（M011）。#39 → accept-drift（M018）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- lock を消した後の `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` は、nixpkgs を `libsekka/nixpkgs` の follows で `libsekka/flake.lock` から決める見込みだが、lock 無しで通ることは未確認。
- 上限の計算と依存の式は tools/tests の静的なテストでしか確かめず、実際の .deb・.rpm での apt・dnf の振る舞いはルート CI の packages ジョブ（project Verify の外）と公開の Release で確かめる。
- 公開の途中の lock の PR が増えるので、公開の手順が1段長くなる。
- README の既存の行を残したまま「同じ版」の前提を直すので、書き足しの置き場所を誤ると `test_readme_install.py` が落ちる。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
