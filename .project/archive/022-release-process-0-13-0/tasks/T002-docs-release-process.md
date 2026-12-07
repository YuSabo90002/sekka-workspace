---
id: T002
title: PUBLISHING.md・CLAUDE.md・README 日英・release-notes に版を別々に持つ運用と版上げのコマンドと公開の途中の lock の PR を書く
wave: 1
deps: [T001]
status: done
agent: build_t002
base: c9a0d6899384e510c2c8e9e23eb1598cb28960ce
worktree: null
task_branch: null
files:
  - PUBLISHING.md
  - CLAUDE.md
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - libsekka/.github/release-notes.md
  - fcitx5-sekka/.github/release-notes.md
---

# T002 — PUBLISHING.md・CLAUDE.md・README 日英・release-notes に版を別々に持つ運用と版上げのコマンドと公開の途中の lock の PR を書く

## Context

T001 が `tools/bump_version.py`（Interface contract）を作り、それで libsekka と fcitx5-sekka を 0.13.0 にし、`fcitx5-sekka/flake.lock` を消し、fcitx5-sekka の .deb/.rpm の libsekka への依存に次のマイナー版の手前までの上限（0.13.0 なら deb `libsekka (<< 0.14)`、rpm `libsekka < 0.14`）を足した。ユーザーの裁定（2026-12-07）: 利用者（fcitx5-sekka、将来の Windows 版）は自分の版を持ち libsekka には下限で依存する、`flake.lock` は milestone の中では消して公開の途中に小さな PR で入れ直す、版上げは機能の milestone の最後の task で行い版上げだけの milestone を作らない、版上げのコマンドは `tools/` に置き公開しない。

今の文書（`f16c486`）:

- `PUBLISHING.md:91-159` の「### 公開の順序とタグ」: 手順 1〜5。手順 2 の後・3 の前の段（`:111-131`）で `nix flake lock ./fcitx5-sekka`・`fcitx5-sekka/bin/check_libsekka_tag.sh` の実行・`git add fcitx5-sekka/flake.lock`・`git commit -m …` を書くが、そのコミットを `master` に入れる道（PR）は書いていない。`:161-175` の「## 注意」に `GITHUB_ACTION_BUILD_SEKKA_VERSION` と flake のタグを同じ版に上げる注意（`:167-173`）。「PR の取り込み（merge）」の節（`gh pr checks <PR> --watch` で checks の完了を待つ、merge commit か rebase merge）は M019 で足した。
- 「同じ版」を前提にした記述: `libsekka/README.md:141-143`（「fcitx5 で使うときは、同じ版の fcitx5-sekka のパッケージも一緒に入れる」）と `libsekka/README.en.md:155-156`、`fcitx5-sekka/README.md:313-314`（「fcitx5-sekka のパッケージは同じ版の libsekka のパッケージに依存するので、両方の Release から自分の版のパッケージを1つずつ取る」）と `fcitx5-sekka/README.en.md:365-366`、`fcitx5-sekka/README.md:326`・`:330` と英語版 `:379`・`:383` のインストールのコマンド（`libsekka_<版>…` と `fcitx5-sekka_<版>…` が同じ置き場所）、`libsekka/.github/release-notes.md:26`、`fcitx5-sekka/.github/release-notes.md:13`・`:16-17`。
- `CLAUDE.md` の「## コマンド」の節に版上げのコマンドは無い。

守る制約:

- `tools/tests/test_readme_install.py:243`: `PUBLISHING.md` と4つの README は `e186de3` の各行を同じ順で残す。「同じ版」を書いた上の行は `e186de3` に無いので書き換えてよいが、`e186de3` からある行（例 `PUBLISHING.md` の手順 1〜5 の行・「`fcitx5-sekka` の CI は … `v<version>` タグを参照する」の段）は変えず、書き足しで直す（M021 の P001 の教訓）。
- `test_readme_install.py:250`: `PUBLISHING.md` の手順 2 と 3 の間に `nix.yml`・`release.yml`・`fcitx5-sekka/bin/check_libsekka_tag.sh` を指す `bin/…` の行・`git add fcitx5-sekka/flake.lock`・`git commit`・`nix flake lock ./fcitx5-sekka` が残る。
- `test_readme_install.py`（E10）: 日英の各組でインストールの節のコードブロックの集合が同じ（`<…>` の置き場所は `<>` にそろえて比べる）。`test_public_workflows.py` が release-notes の対応する版・対応しない版の記述を確かめる。

## Approach

- `PUBLISHING.md` に書き足す（既存の行は変えない）:
  - 版の運用の節（「### 公開の順序とタグ」より前が望ましい）: (i) libsekka・fcitx5-sekka（将来の Windows 版）はそれぞれ自分の版を持ち、fcitx5-sekka は `fcitx5-sekka/CMakeLists.txt` の `GITHUB_ACTION_BUILD_SEKKA_VERSION`（CMake の下限・flake のタグ・.deb/.rpm の依存の下限、上限は次のマイナー版の手前）で libsekka に依存すること。(ii) libsekka のマイナー版を上げると SONAME が変わるので、fcitx5-sekka の依存も上げて両方を出すこと。パッチ版だけなら libsekka だけを出してよい（.deb/.rpm の利用者は libsekka だけ入れ替えればよく、Nix の利用者に届くのは fcitx5-sekka の依存を上げて出したとき）。(iii) 版上げは `tools/bump_version.py` で行い（両方の使い方の例を書く）、機能の milestone の最後の task で行う。版上げだけの milestone を作らない。コマンドはコミットしない。依存を上げると `fcitx5-sekka/flake.lock` が消え、公開まで monorepo に lock は無い（monorepo の CI は `--override-input` でビルドするので困らない）。
  - 手順 2 と 3 の間の lock の段の後に、lock のコミットを `master` に入れる道: 普通のブランチを切ってコミットし、`gh pr create` で PR を出し、「PR の取り込み（merge）」の節どおり `gh pr checks <PR> --watch` で checks の成功を待って merge してから、更新した `master` で手順 3 に進む。`master` へ直接 push しない。lock が要るのは fcitx5-sekka の依存を上げた公開のときだけ（libsekka のパッチ版だけの公開では手順 3・4 も要らない）。
- `CLAUDE.md` の「## コマンド」の節に版上げのコマンドの2つの形を足し、版上げは機能の milestone の最後の task で行うこと、手順は `PUBLISHING.md` を一文で書く。
- README 日英・release-notes の「同じ版」の記述を「fcitx5-sekka が求める版の libsekka（同じマイナー版の中でそれ以上）」に直す。fcitx5-sekka の README・release-notes は、求める libsekka の版がどこでわかるか（例: パッケージの依存、`apt show`・`rpm -qpR` での確かめ方、または fcitx5-sekka の Release と同じ版を案内する場合はそれが条件を満たすこと）を書き、インストールのコマンドの例では libsekka と fcitx5-sekka の版の置き場所を別の名前にする（日英で同じ形）。利用者に SONAME の違う組み合わせを入れさせない（N4）。libsekka の README・release-notes は「fcitx5 で使うときは、その libsekka の版を求める fcitx5-sekka のパッケージを入れる」向きに直す。
- 日英は同じ内容にする（憲章、N4）。`libsekka/README.md:66`・`README.en.md:77` の `libsekka.so.0.13`（T001 がコマンドで書き換えた行）は変えない。
- テストの期待値を変えない（既存の `tools/tests` は変えない、SC6）。`tools/`・`libsekka/src/`・`fcitx5-sekka/` のコード・`.github/` のワークフローを触らない。
- 公開リポジトリへの push・タグ、`gh release`、origin の `mirror/*` の push はしない（N1）。

## Interface contract

- コマンド: `python3 tools/bump_version.py [--root DIR] libsekka <X.Y.Z>` と `python3 tools/bump_version.py [--root DIR] fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]`。`--root` の既定は monorepo の根（スクリプトの1つ上）。成功すると書き換えた・消したファイルの monorepo の根からの相対パスを1行に1つ標準出力に出して終了コード 0。誤りは理由を標準エラーに出して 0 以外で、ファイルを変えない。コミット・push・タグはしない。

## Intent coverage

- SC5

## Acceptance criteria

1. SC5: `PUBLISHING.md` が版を別々に持つ運用（`GITHUB_ACTION_BUILD_SEKKA_VERSION` での依存、マイナー版で両方を出す・パッチ版は libsekka だけでよい）、`tools/bump_version.py` での版上げを機能の milestone の最後の task で行う決まり、手順 2 と 3 の間の lock を普通のブランチと `gh pr create` の PR で入れ `gh pr checks` で成功を待って merge してから手順 3 に進むこと（`master` へ直接 push しない）を書く。`CLAUDE.md` に `tools/bump_version.py` がある。`libsekka/README.md`・`fcitx5-sekka/README.md` に「同じ版の」が無く、`libsekka/README.en.md`・`fcitx5-sekka/README.en.md`・両方の `.github/release-notes.md` に「same release」が無い。直した記述は「fcitx5-sekka が求める版の libsekka（同じマイナー版の中でそれ以上）」を案内し、日英は同じ内容（N4）。`tools/tests/test_readme_install.py` と `tools/tests/test_public_workflows.py` が変更なしで通る。base からの差分（`.project/` を除く）は `files` の中だけ。

## Verify

```bash
export LC_ALL=C && grep -qF 'tools/bump_version.py' PUBLISHING.md && grep -qF 'tools/bump_version.py' CLAUDE.md && S="$(sed -n '/^2\. 公開 libsekka に軽量タグ/,/^3\. fcitx5-sekka を/p' PUBLISHING.md)" && printf '%s\n' "$S" | grep -qF 'gh pr create' && printf '%s\n' "$S" | grep -qF 'gh pr checks' && printf '%s\n' "$S" | grep -qF 'nix flake lock ./fcitx5-sekka' && grep -qF 'GITHUB_ACTION_BUILD_SEKKA_VERSION' PUBLISHING.md && ! grep -nF '同じ版の' libsekka/README.md fcitx5-sekka/README.md && ! grep -niF 'same release' libsekka/README.en.md fcitx5-sekka/README.en.md libsekka/.github/release-notes.md fcitx5-sekka/.github/release-notes.md && grep -qF 'libsekka.so.0.13' libsekka/README.md && grep -qF 'libsekka.so.0.13' libsekka/README.en.md && test -z "$(git diff --name-only f16c48654934f1514258aab4ae57966204fe9eff -- . ':(exclude).project' ':(exclude)PUBLISHING.md' ':(exclude)CLAUDE.md' ':(exclude)libsekka/README.md' ':(exclude)libsekka/README.en.md' ':(exclude)fcitx5-sekka/README.md' ':(exclude)fcitx5-sekka/README.en.md' ':(exclude)libsekka/.github/release-notes.md' ':(exclude)fcitx5-sekka/.github/release-notes.md' ':(exclude)tools/bump_version.py' ':(exclude)tools/tests/test_bump_version.py' ':(exclude)tools/tests/test_package_deps.py' ':(exclude)libsekka/Cargo.toml' ':(exclude)libsekka/Cargo.lock' ':(exclude).github/ci/packages.sh' ':(exclude)fcitx5-sekka/CMakeLists.txt' ':(exclude)fcitx5-sekka/flake.nix' ':(exclude)fcitx5-sekka/flake.lock' ':(exclude)fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in' ':(exclude)fcitx5-sekka/packaging/nfpm.yaml' ':(exclude)fcitx5-sekka/packaging/build-packages.sh' ':(exclude)fcitx5-sekka/bin/sekka_version.sh')" && git diff --quiet f16c48654934f1514258aab4ae57966204fe9eff -- tools/tests/test_readme_install.py tools/tests/test_public_workflows.py && nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_readme_install.py tools/tests/test_public_workflows.py
```
<!-- `git diff <base> -- …` は固定の base（`f16c486`）と作業ツリーを比べる（HEAD との比較は使わない）。base から T001 の landing までの差分（T001 の files）も除外に入れてあるので、T002 の差分が files の外に出たときだけ落ちる。日英の内容の一致（N4）はレビューが見る。 -->

Heavy: no

## Log

- 2026-12-07 — created by orchestrator (quick lane)
- 2026-12-07 — build_t002: PUBLISHING.md に「### 版の運用」（自分の版を持つ運用・`GITHUB_ACTION_BUILD_SEKKA_VERSION` の下限と `--upper-bound` の上限・マイナー版は両方を出す／パッチ版は libsekka だけ・`tools/bump_version.py` の2つの例・機能の milestone の最後の task で版上げ・lock の削除）を足し、手順 2 と 3 の間の lock の段を普通のブランチ（`git switch -c build/flake-lock-v<版> origin/master`）にコミットする形にして、小手順 4（`gh pr create`・`gh pr checks <PR> --watch`・merge commit か rebase merge・`master` へ直接 push しない・rebase merge での SHA の注意）と lock が要る条件を書き足した。「## 注意」に `bump_version.py --libsekka` の一文。CLAUDE.md のコマンドの節に版上げの2つの形と決まり。README 日英・release-notes の「同じ版」を「fcitx5-sekka が求める版の libsekka（同じマイナー版の中でそれ以上）」に直し、fcitx5-sekka 側は `dpkg-deb -f … Depends`・`rpm -qpR … | grep libsekka` での確かめ方と、版の置き場所を `<libsekka の版>`／`<fcitx5-sekka の版>`（英 `<libsekka-version>`／`<fcitx5-sekka-version>`）に分けたインストールのコマンドにした。e186de3 の行は変えていない。Verify: pass（78 passed、exit 0）。`tools/tests` 全体: 197 passed。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 92%]
  ......                                                                   [100%]
  78 passed in 0.14s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify' is dirty
  ```
