---
id: T006
title: ibus-sekka の日英の README と docs/usage の日英（fcitx5 版への参照を公開 URL に）を書き、日英の組と README の中身を検査で縛る
wave: 2
deps: [T003, T004]
status: done
agent: build_T006
base: faac103f8ffac0402c4de66ebe67801f19c71ebb
worktree: null
task_branch: null
files:
  - ibus-sekka/README.md
  - ibus-sekka/README.en.md
  - ibus-sekka/docs/usage.md
  - ibus-sekka/docs/usage.en.md
  - tools/tests/test_docs_pairs.py
  - tools/tests/test_ibus_usage.py
  - tools/tests/test_ibus_readme.py
---

# T006 — ibus-sekka の日英の README と docs/usage の日英（fcitx5 版への参照を公開 URL に）を書き、日英の組と README の中身を検査で縛る

## Context

INTENT SC1: 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の入れ方）・入力ソースへの足し方・消し方・使い方の文書（`ibus-sekka/docs/usage.md` と `ibus-sekka/docs/usage.en.md`）への案内・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。今の `ibus-sekka/` には README が無く、`ibus-sekka/docs/usage.md` は fcitx5 版へ相対リンク（../../fcitx5-sekka/docs/usage.md、公開ミラーでは切れる）し、`tools/tests/test_ibus_usage.py:99-100` がその文字列とファイルの存在を縛っている（evidence-codebase.md）。INTENT の文書の裁定: fcitx5 版への参照は公開 `fcitx5-sekka` の URL にし、`usage.en.md` を同じ内容で作る。`manual-check.md` は windows-sekka と同じく日本語だけ（`JA_ONLY`）。日英の組の検査（`tools/tests/test_docs_pairs.py`）の `SUBTREES` に ibus-sekka を足す。公開の GitHub ページそのもの（surface）は初回公開の後に T008 が確かめる。

## Approach

- `tools/tests/test_docs_pairs.py`: `SUBTREES` に `ibus-sekka` を、`JA_ONLY` に `ibus-sekka/docs/manual-check.md` を足す。検査の規則は変えない（見出しのレベルの列・表の本体の行数の列・コードブロックの数・切り替えのリンク・README から同じ言語の docs への全部のリンク〔日本語の README は `ibus-sekka/docs/manual-check.md` へも〕・相対リンクとアンカー・公開リポジトリの URL は手元のサブツリーで確かめる `MIRROR_RE`）。`ibus-sekka/docs/manual-check.md` の中のリンク（今は `usage.md` だけ）はこの検査に通る（manual-check.md は T007 が書き足すので、この task では変えない）。
- `ibus-sekka/docs/usage.md`: fcitx5 版への2つの参照を `https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`（必要なら `#<見出し>` のアンカー付き）に替え、モノレポの相対パス（`../../fcitx5-sekka/`）を残さない（E2）。先頭に英語版への切り替えのリンクを足す。ほかの中身（設定・知らせ・既知の制限など、`tools/tests/test_ibus_usage.py` が縛る文）は変えない。
- `ibus-sekka/docs/usage.en.md`: `usage.md` と同じ内容の英語版（見出しの数と並び、表の行数、コードブロックの数が同じ、日本語版への切り替えのリンク）。fcitx5 版への参照は公開 `fcitx5-sekka` の `ibus-sekka/docs/usage.en.md` の URL。
- `ibus-sekka/README.md`（日本語）と `README.en.md`（英語）: 先頭に相手の言語への切り替えのリンク。節は少なくとも、概要・入れ方（Ubuntu 26.04 の deb、Fedora 44・45 の rpm: リリースのページ `https://github.com/YuSabo90002/ibus-sekka/releases` からパッケージと `SHA256SUMS` を取り `sha256sum -c --ignore-missing SHA256SUMS` で確かめて `sudo apt install ./<deb>` か `sudo dnf install ./<rpm>` で入れ、ログインし直す。NixOS: T004 の Interface contract の flake の書き方と Cachix の案内）・入力ソースへの足し方（GNOME の「設定 → キーボード → 入力ソース → ＋ → 日本語 → Sekka」）・消し方（入力ソースから外し、`sudo apt remove ibus-sekka` か `sudo dnf remove ibus-sekka`、NixOS は engines から外す。ユーザー辞書 ~/.local/share/fcitx5/sekka/user-dict.db と設定 ~/.config/ibus-sekka/config.json は残ること）・使い方（`ibus-sekka/docs/usage.md`／`ibus-sekka/docs/usage.en.md` への案内）・手確認の手順書（日本語の README だけが `ibus-sekka/docs/manual-check.md` に案内）・ライセンス（エンジンは GPL-3.0-or-later で `LICENSE`、マスター辞書は SKK-JISYO.L 由来で GPL-2.0-or-later で `DICTIONARY`、パッケージでは `/usr/share/doc/ibus-sekka/`）。fcitx5-sekka の README・`fcitx5-sekka/docs/install.md` の書き方（Cachix の公開鍵の値を書かずページの鍵を写す案内など）に倣う。
- N1（judgment: 「日英の README のライセンスの節が両方を指し、入れ方・消し方が入力ソースの一覧とパッケージ管理だけで済むことを最終レビューが確かめる」）: README・usage のどこにも `ibus-daemon --replace`、`dconf write`・`dconf reset`、`gsettings set`（入力ソースの直接の書き換え）を案内しない。入力ソースは設定の画面で足し・外す。
- `tools/tests/test_ibus_usage.py`: fcitx5 版へのリンクの検査を、公開 URL（`https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`）で、`../../fcitx5-sekka/` が残らないことを確かめる形に替える（E2）。ほかの検査は変えない。
- `tools/tests/test_ibus_readme.py`（静的）: SC1 の各項目（日英の両方に、リリースのページの URL・`SHA256SUMS` と `sha256sum -c`・deb と rpm のファイル名の形・NixOS の `i18n.inputMethod.ibus.engines` と flake の入力・入力ソースへの足し方・消し方・`ibus-sekka/docs/usage.md`／`ibus-sekka/docs/usage.en.md` へのリンク・`GPL-3.0-or-later` と `GPL-2.0-or-later` と `LICENSE`・`DICTIONARY`）と N1 の禁止の語が無いことを確かめる。
- 文書の内容（パッケージのファイル名・入る先・flake の書き方）は T003・T004 の Interface contract を写す。公開サブツリーの英語版は日本語版と同じ内容に保つ（憲章）。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- C2: パッケージ・component・アイコン・辞書の告知（T003 が定める。T004・T005・T006・T007・T008 が使う） -->

- 入る先（deb・rpm 共通、Nix では `/usr` を `$out` に読み替える）: 実行ファイル `/usr/libexec/ibus-engine-sekka`、component `/usr/share/ibus/component/sekka.xml`、マスター辞書 `/usr/share/ibus-sekka/master-dict.db`（0444）、アイコン `/usr/share/ibus-sekka/icons/ibus-sekka.svg`、`/usr/share/doc/ibus-sekka/LICENSE`、`/usr/share/doc/ibus-sekka/DICTIONARY`。依存は `ibus` だけ。
- component の雛形 `ibus-sekka/data/sekka.xml.in`: `<exec>@ENGINE_EXEC@ --ibus</exec>`、`<engine>` の中の `<icon>@ENGINE_ICON@</icon>`、`<version>X.Y.Z</version>`（Cargo.toml の版）、`<homepage>https://github.com/YuSabo90002/ibus-sekka</homepage>`。作る側は `@ENGINE_EXEC@` を実行ファイルの絶対パス、`@ENGINE_ICON@` をアイコンの絶対パスに置き換える。アイコンの元は `ibus-sekka/data/icons/ibus-sekka.svg`、辞書の告知の元は `ibus-sekka/DICTIONARY`。
- SKK-JISYO.L の固定: `ibus-sekka/packaging/build-packages.sh` の行 `SKKJISYO_COMMIT="<40桁の16進>"` と `SKKJISYO_SHA256="<64桁の16進>"`（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ値）。
- `bash packaging/build-packages.sh <out-dir>`: ibus-sekka の根から、`ubuntu:26.04`・`fedora:44`・`fedora:45` の使い捨てのコンテナの中で root として走り、`<out-dir>` にちょうど1つ `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`（中の release は `1~ubuntu26.04`）か `ibus-sekka-<版>-1.fc<NN>.x86_64.rpm` を書く。`<版>` は Cargo.toml の `[package]` の `version`。
- `bash packaging/check-installed.sh <package-file>`: ibus-sekka の根から、同じイメージの新しいコンテナの中で root として走り、入れて確かめ、すべて合えば 0。
- `bash tools/ibus_packages.sh`: モノレポの根で、`SEKKA_CONTAINER_ENGINE`（docker か podman）で上の2つを3つのイメージで回す。

<!-- C3: 公開 flake とルートの NixOS の構成（T004 が定める。T005・T006・T007 が使う） -->

- `ibus-sekka/flake.nix`: 入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";`・`nixpkgs.follows = "libsekka/nixpkgs";`。出力は `packages.x86_64-linux.default` と `packages.x86_64-linux.ibus-sekka`（同じ derivation、pname `ibus-sekka`、版は Cargo.toml、ストアのパスの名前は `ibus-sekka-<版>`）だけ。中身は `$out/libexec/ibus-engine-sekka`・`$out/share/ibus/component/sekka.xml`（`<exec>`・`<icon>` は `$out` の絶対パス）・`$out/share/ibus-sekka/master-dict.db`（0444）・`$out/share/ibus-sekka/icons/ibus-sekka.svg`・`$out/share/doc/ibus-sekka/LICENSE`・`$out/share/doc/ibus-sekka/DICTIONARY`、`meta.isIbusEngine = true`。`ibus-sekka/flake.lock` はコミットする。
- `ibus-sekka/bin/check_libsekka_tag.sh`: ibus-sekka の根から `sh bin/check_libsekka_tag.sh`。Cargo.toml の依存のタグ・flake.nix の入力のタグ・flake.lock の `nodes.libsekka.original.ref` が同じなら 0。
- NixOS の利用者の書き方: flake の入力 `ibus-sekka.url = "github:YuSabo90002/ibus-sekka";` と `i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ inputs.ibus-sekka.packages.x86_64-linux.default ]; };`。ビルドせずに入れるときの Cachix は `https://sekka.cachix.org`（公開鍵の値は書かず、Cachix のページの鍵を写すよう案内する、fcitx5-sekka と同じ）。
- ルートの flake: 入力 `ibus-sekka.url = "path:./ibus-sekka";`、`nixosConfigurations.ibus-sekka-manual-check`（手確認の仮想環境）と `nixosConfigurations.ibus-sekka-engines-check`（CI 用、`boot.isContainer = true`）の engines はその入力の `packages.x86_64-linux.default`。サブツリーだけの木は `--override-input ibus-sekka "path:$tree/ibus-sekka"` で差す。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1・E1（held-out、裁定は「「同じ内容」の読み: `ibus-sekka/README.md` と `README.en.md`、`ibus-sekka/docs/usage.md` と `ibus-sekka/docs/usage.en.md` は、見出しの数と並び・表の行数・コードブロックの数・切り替えリンクが同じ。`tools/tests/test_docs_pairs.py` の `SUBTREES` に ibus-sekka を足して縛る。`ibus-sekka/docs/manual-check.md` は windows-sekka と同じく日本語だけ（`JA_ONLY`）」）: `tools/tests/test_docs_pairs.py` の `SUBTREES` に `ibus-sekka`、`JA_ONLY` に `ibus-sekka/docs/manual-check.md` があり、ibus-sekka の2つの組（README・usage）が見出し・表・コードブロック・切り替えのリンク・相対リンクの検査を通って緑。
2. SC1・E2（held-out、裁定は「`ibus-sekka/docs/usage.md` の fcitx5 版への参照は公開 `fcitx5-sekka` の URL（`https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`）で、モノレポの相対パス（`../../fcitx5-sekka/`）は残らない。`tools/tests/test_ibus_usage.py` と日英の組の検査の相対リンクの確かめで縛る」）: `tools/tests/test_ibus_usage.py` が公開 URL のリンクと `../../fcitx5-sekka/` が無いことを確かめて緑。`ibus-sekka/docs/` と README に `../../` で始まるリンクが無い。
3. SC1: `tools/tests/test_ibus_readme.py` が日英の README に入れ方（リリースのページ・`SHA256SUMS`・`sha256sum -c`・deb と rpm・NixOS の flake と `i18n.inputMethod.ibus.engines`）・入力ソースへの足し方・消し方・使い方の文書へのリンク・ライセンス（`GPL-3.0-or-later` と `GPL-2.0-or-later`、`LICENSE` と `DICTIONARY`）があり、`ibus-daemon --replace`・`dconf write`・`gsettings set` が無いことを確かめて緑。`tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_docs_pairs.py tools/tests/test_ibus_usage.py tools/tests/test_ibus_readme.py
grep -q "\"ibus-sekka\"" tools/tests/test_docs_pairs.py
! grep -rn "\.\./\.\./fcitx5-sekka" ibus-sekka/README.md ibus-sekka/README.en.md ibus-sekka/docs/usage.md ibus-sekka/docs/usage.en.md
grep -qF "https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md" ibus-sekka/docs/usage.md
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — coder: ibus-sekka/README.md・README.en.md を新規（入れ方: リリースのページ・SHA256SUMS・sha256sum -c・deb/rpm の名前の表・apt/dnf、NixOS の flake と i18n.inputMethod.ibus.engines、Cachix は鍵の値を書かずページを写す案内／入力ソースへの足し方（GNOME の設定・ibus-setup）／消し方（入力ソースから外し apt/dnf remove、NixOS は engines から外す、ユーザー辞書と設定は残る）／文書（日本語だけ manual-check.md にも）／ライセンス GPL-3.0-or-later・GPL-2.0-or-later・LICENSE・DICTIONARY）。docs/usage.md は先頭に英語版への切り替えを足し、fcitx5 版への2つの参照を公開 fcitx5-sekka の URL に（2つ目は #sands-と-sticky-shift 付き）。docs/usage.en.md を同じ形で新規（fcitx5 版は usage.en.md の公開 URL）。test_docs_pairs.py の SUBTREES に ibus-sekka、JA_ONLY に ibus-sekka/docs/manual-check.md。test_ibus_usage.py のリンクの検査を公開 URL と ../../fcitx5-sekka/ の不在に。test_ibus_readme.py を新規（SC1 の各項目と N1 の禁止の語）。Verify（dispatch_driver verify）: pass — 99 passed / tools/tests 全体 515 passed。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_packaging.py .........                             [ 51%]
  tools/tests/test_ibus_readme.py ..............                           [ 54%]
  tools/tests/test_ibus_usage.py .......                                   [ 55%]
  tools/tests/test_icon.py ..............                                  [ 58%]
  tools/tests/test_libsekka_flake.py .....                                 [ 59%]
  tools/tests/test_mirror.py .................                             [ 62%]
  tools/tests/test_package_deps.py .............                           [ 65%]
  tools/tests/test_public_workflows.py ................................... [ 71%]
  .....                                                                    [ 72%]
  tools/tests/test_readme_install.py ..................................... [ 80%]
  .....                                                                    [ 80%]
  tools/tests/test_windows_dictionary.py ........                          [ 82%]
  tools/tests/test_windows_installer.py .........................          [ 87%]
  tools/tests/test_windows_public_workflows.py .....................       [ 91%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 515 passed in 4.00s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
  ```
