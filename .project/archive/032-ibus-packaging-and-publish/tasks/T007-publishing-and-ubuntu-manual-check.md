---
id: T007
title: PUBLISHING.md に ibus-sekka の公開（初回公開・secret・タグ・2回目以降・版の運用）を足し、手順書に Ubuntu 26.04 の仮想環境でリリースの deb を入れて全行を打つ M032 の節と記録欄・作者の返答の形を足す
wave: 2
deps: [T001, T003, T004, T005]
status: done
agent: build_T007
base: 6357386bfedcd521b74f7017846b044c6feb6280
worktree: null
task_branch: null
files:
  - PUBLISHING.md
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
  - tools/tests/test_ibus_publishing.py
  - CLAUDE.md
  - .specify/memory/constitution.md
---

# T007 — PUBLISHING.md に ibus-sekka の公開（初回公開・secret・タグ・2回目以降・版の運用）を足し、手順書に Ubuntu 26.04 の仮想環境でリリースの deb を入れて全行を打つ M032 の節と記録欄・作者の返答の形を足す

## Context

INTENT SC6 は `PUBLISHING.md` に ibus-sekka の枝があること、SC3 は作者が Ubuntu 26.04 の仮想環境でリリースのページから deb を取り `SHA256SUMS` と一致することを確かめて入れ、入力ソースの一覧に Sekka がアイコン付きで出て足せ、テキストエディタで手順書の全項目（M029〜M031 の行）が fcitx5 版と同じ結果になり、作者が記録欄に結果を残すこと。INTENT Constraints「公開の順と人の操作」（公開リポジトリの作成・初回の push〔windows-sekka と同じ `git commit-tree HEAD:ibus-sekka`〕・push の許可の ref・secret の登録・`v0.1.0` のタグ・PR のマージは作者、`--no-tags`、`git subtree split --onto` を使わない）と「手確認の仮想環境」（イメージはリポジトリの外、作者の実デスクトップの入力メソッドの設定に触れない、ホストとの受け渡しは共有フォルダなどリポジトリを変えない手段、返答の形を先に渡す）。LESSONS 016（既存の公開の経路を通してから手順を書く: libsekka 0.19.1 の公開 H1 で通した）、023・024（手順書の期待を実の動きと突き合わせる、「その時の第1候補」）、025・028（記録の書き方は検査の抜き出しの規則を見てから決める）、029・030（返答の形は入れる前の項と外す手順の各項を別の欄に）、031（共有フォルダでの受け渡し）。手順書の今の準備（NixOS の仮想環境）は T004 が公開 flake のパッケージに直した上で、M032 の節を足す。INTENT Corrections C2（2026-12-22）: 公開の後に古くなる `CLAUDE.md` と憲章 `.specify/memory/constitution.md` の「ibus-sekka の公開ミラーは M032（で立ち上げる予定）」の文を M032 で直す（M028 で windows-sekka について同じ文を直した前例どおり）。憲章は表現の修正なので PATCH（6.6.0 → 6.6.1）、承認は milestone の PR で取る。今の該当は4か所: `CLAUDE.md` の構成の表の `ibus-sekka/` の行の末尾「公開ミラーは M032」、憲章の基本方針の括弧書き「ibus-sekkaは公開ミラーをM032で立ち上げる予定」、憲章の ibus-sekka の箇条の「公開ミラーはM032で立ち上げる予定。」、憲章のプロジェクト構成の木の ibus-sekka の行の「公開ミラーは M032」。INTENT Corrections C1 で libsekka は 0.19.1 を公開する（H1）ので、PUBLISHING.md の版の運用はそれを前提に書く。

## Approach

- `PUBLISHING.md`（日本語）: 冒頭の表に `ibus-sekka/` → `YuSabo90002/ibus-sekka`（public）を足し、「3つのサブディレクトリ」などの数を直す。節 `## ibus-sekka の初回公開` を `## windows-sekka の初回公開` の後に足す: (1) 作者が空の public リポジトリ `YuSabo90002/ibus-sekka` を作る（README・LICENSE・.gitignore を足さない）、(2) Cachix の push の token を `gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/ibus-sekka`（値は標準入力、リポジトリ・コミット・ログに書かない。無くても `nix.yml` は落ちず push しないだけ）、(3) `git remote add ibus-sekka-public https://github.com/YuSabo90002/ibus-sekka.git`（fetch は `--no-tags`）、(4) `git commit-tree HEAD:ibus-sekka` で親なしの初回の commit（メッセージは 2026-12-14 からの方針で日本語、例 `初回の公開: ibus-sekka <版>`）と、木が `ibus-sekka/` の中身だけであることの確かめ（`git ls-tree --name-only`）、(5) `git branch pub/ibus-sekka "$root"` と `git push ibus-sekka-public pub/ibus-sekka:refs/heads/master`、(6) `git tag mirror/ibus-sekka HEAD`（ローカル）、(7) 公開側の CI と Nix が `master` で緑になるのを待つ、(8) `git push ibus-sekka-public pub/ibus-sekka:refs/tags/v<版>`。ローカルタグ `v0.1.0` との名前の重なり（`git push ibus-sekka-public v<版>` や `--tags` は使わない）、`git subtree split --onto` を使わない、ガードと `mirror/*` タグ（bound branch から出したら origin への `mirror/ibus-sekka`・`mirror/libsekka` の push は取り込みの後に `master` で `tools/mirror.sh ibus-sekka --push` を打ち直してから、PLAN.md の H5）を書く。
- `PUBLISHING.md` の「2回目以降」に `ibus-sekka`（remote `ibus-sekka-public`）、「版の運用」に ibus-sekka（libsekka に `ibus-sekka/Cargo.toml` の git 依存のタグと `ibus-sekka/flake.nix` の入力のタグで依存、rlib なので SONAME の規則は無い、`ibus-sekka/Cargo.lock` はモノレポの path の項のまま1つで公開側は `cargo update --workspace` の後に `--locked`、公開 libsekka にタグが無い間は公開 ibus-sekka の CI が落ちるので libsekka を先に出す、`--libsekka` で上げたら `flake.lock` は消えるので libsekka の公開の後に `nix flake lock ./ibus-sekka` と `sh bin/check_libsekka_tag.sh` で作り直して PR で `master` に入れる、fcitx5-sekka の手順 2 と同じ形）、版上げのコマンドの例に `python3 tools/bump_version.py ibus-sekka [<版>] [--libsekka <版>]` と libsekka の枝が `ibus-sekka/Cargo.lock` も書き換えること、「公開の順序とタグ」に ibus-sekka の 2回目以降（`./tools/mirror.sh ibus-sekka --push` → CI が緑 → refspec でタグ → `git push -f origin mirror/ibus-sekka`）と公開側の3つの workflow の説明（T005 の Interface contract）、最初のリリースの前の Cachix の secret の公開リポジトリの一覧に ibus-sekka、`--no-tags` の fetch の一覧に `ibus-sekka-public` を足す。libsekka・fcitx5-sekka・windows-sekka の既存の文は変えない（数の言い換えを除く）。
- `ibus-sekka/docs/manual-check.md`（日本語だけ、`JA_ONLY`）に節 `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` を `## 記録欄` の前に足し、少なくとも次の小節を持たせる:
  - `### Ubuntu 26.04 の仮想環境を用意する（ホスト）`: 作者の実デスクトップに deb を入れない・実デスクトップの入力メソッドの設定を変えない（N4）。作業の場所はリポジトリの外の ~/.cache/sekka-ubuntu-vm/。Ubuntu 26.04 の desktop の ISO と、そのリリースの `SHA256SUMS` を Ubuntu の公式のリリースのページ（`https://releases.ubuntu.com/`）から取って `sha256sum -c --ignore-missing` で確かめる、`qemu-img create -f qcow2` のディスクのイメージ、`nix shell nixpkgs#qemu_kvm` などで入る QEMU（KVM、メモリ 4096 MB 以上）で ISO から入れて起動する。ホストに QEMU や virt-manager を常に入れることは求めない。起動のコマンドはこの節の fenced code block に書く。
  - `### ホストとの受け渡し（共有フォルダ）`: ホストの ~/.cache/sekka-ubuntu-vm/shared（リポジトリの外）を QEMU の 9p（`-virtfs local,path=…,mount_tag=sekka-shared,security_model=none`）で渡し、仮想環境で `sudo mount -t 9p -o trans=virtio sekka-shared /mnt/shared` で見る。手で打つ長いコマンド・JSON・作者の返答の枠はここにメモで置いてコピーする（LESSONS 031）。リポジトリにも、ホストの入力メソッドの設定にも何も書かない。
  - `### 入れる前の設定（M032）`: 入力ソースの一覧と、動いている入力メソッドのフレームワーク（`pgrep -a ibus-daemon`・`pgrep -a fcitx5`）を記録する。版（`/etc/os-release` の `PRETTY_NAME`、`ibus version`、`gnome-shell --version`）を控える。
  - `### リリースの deb を入れる（仮想環境）`: 仮想環境の中でリリースのページ（`https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0`）から deb と `SHA256SUMS` を取り、`sha256sum -c --ignore-missing SHA256SUMS` の結果、`sudo apt install ./ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb`、ログインし直し。マスター辞書の確かめ（`grep -i dic /proc/$(pgrep -f engine-sekka)/maps` に `/usr/share/ibus-sekka/master-dict.db`）。
  - 確認の表（列 `| id | 手順 | 期待 | 合否 | 備考 |`、合否と備考は空）: `M032-PK-1`（SHA256SUMS の一致）、`M032-PK-2`（apt で入り、Interface contract の置き場所にファイルがある）、`M032-IC-1`（設定 → キーボード → 入力ソース → ＋ → 日本語に Sekka がアイコン付きで出て足せる）、続けて既存の `## 確認の表` の M029〜M031 の全20行（`E9-1`・`SC4-1`〜`SC4-3`・`SC5-1`〜`SC5-3`・`M030-CW-1`〜`M030-ED-5`・`M031-RG-1`〜`M031-NT-1`）に対応する `M032-<既存の id>` の行を同じ順で。手順と期待は既存の行を名指して「同じ」と書き、Ubuntu で違うところ（マスター辞書のパスが `/usr/share/ibus-sekka/master-dict.db`、仮想環境のユーザー・テキストエディターの名前、`ibus restart` の打ち方）だけを書き換える。期待は「その時の第1候補」の相対の書き方で、学習の注を表の前に置く（LESSONS 024）。M031-NT-1 の相当行の設定ファイルは仮想環境の中の ~/.config/ibus-sekka/config.json だけ。
  - `### 外す手順（M032）`: (1) 入力ソースから Sekka を外し一覧が入れる前に戻ったことを見る、(2) `sudo apt remove ibus-sekka`、(3) 仮想環境を止める、(4) ホストで ~/.cache/sekka-ubuntu-vm/（ディスクのイメージ・ISO・共有フォルダ）を消す。
  - `## 記録欄` に `### M032 の記録` と、Interface contract の項目（値は空）と `#### 作者の返答の形`（fenced code block）。
- 手順書の書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則（`_section`・`_table_rows`・記録欄の項目の名前・N4 の禁止の語〔ホストの dconf・IBus・fcitx5 の設定に触れる手順〕）を読んでから決める。記録欄に 64 桁の16進（SHA-256 の値）を書かせず、`sha256sum -c` の結果の文（`…: OK`）を書かせる（LESSONS 028）。表の値に `|` を入れない。
- `tools/tests/test_ibus_manual_check.py`: M032 の節・小節・表（`M032-PK-1`・`M032-PK-2`・`M032-IC-1` と、既存の M029〜M031 の全行の id に `M032-` を付けた行がちょうど揃い同じ順、5列）・記録欄の項目と返答の形の有無を確かめる検査を足す（値の空・非空は見ない。値は T008 が埋めて検査を足す）。準備の手順が ~/.cache/sekka-ubuntu-vm などリポジトリの外を使い、ホストの入力メソッドの設定に触れないこと（N4）も見る。M029〜M031 と T004 が直した検査は変えない。
- `tools/tests/test_ibus_publishing.py`（静的）: PUBLISHING.md の表の ibus-sekka の行、`## ibus-sekka の初回公開` の節の `git commit-tree HEAD:ibus-sekka`・`ibus-sekka-public`・`--no-tags`・`CACHIX_AUTH_TOKEN`・`pub/ibus-sekka:refs/tags/v`・`mirror/ibus-sekka`、「2回目以降」の `ibus-sekka`、版上げの例の `bump_version.py ibus-sekka`、`git subtree split --onto` を使わない注を確かめる。
- `CLAUDE.md` と `.specify/memory/constitution.md`（INTENT C2）: Context の4か所の文だけを、ibus-sekka が公開ミラー `YuSabo90002/ibus-sekka` で公開されている（M032 で立ち上げた）趣旨に直す。`CLAUDE.md` の行は windows-sekka の行と同じく「公開ミラーあり」の形にする。憲章の末尾の行は `**Version**: 6.6.1 | **Ratified**: 2026-03-03 | **Last Amended**: <直した日 YYYY-MM-DD>` にする。ほかの文・節・行の折り返しは変えない（`CLAUDE.md` は1行、憲章は4行の差し替えだけ）。
- 文書は日本語。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- C1: 公開の道具（T001 が定める。T004・T007 が使う） -->

- 公開リモートは `ibus-sekka-public`（`https://github.com/YuSabo90002/ibus-sekka.git`）、グラフト点のブランチは `pub/ibus-sekka`、公開した位置のタグは `mirror/ibus-sekka`。`tools/mirror.sh ibus-sekka [--messages <dir>] [--push]` で2回目以降を出す。
- `python3 tools/bump_version.py ibus-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]`: 自分の版は `ibus-sekka/Cargo.toml` の `[package]` の `version`・`ibus-sekka/data/sekka.xml.in` の `<version>X.Y.Z</version>` の1行・`ibus-sekka/Cargo.lock` の `name = "ibus-sekka"` の項の `version` を書き換える。`--libsekka` は `ibus-sekka/Cargo.toml` の1行 `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "vX.Y.Z" }` のタグと、ibus-sekka の公開 flake（flake.nix） があればその1行 `    libsekka.url = "github:YuSabo90002/libsekka/vX.Y.Z";` を書き換え、同じ所の flake.lock があれば消す。書き換えた・消したファイルを1行に1つ出して 0。誤りは何も書き換えずに 0 以外。
- `python3 tools/bump_version.py libsekka <X.Y.Z>` は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`windows-sekka/Cargo.lock` に加えて `ibus-sekka/Cargo.lock` の `name = "sekka"` の項の `version` を書き換える。
- この task の後の木: `ibus-sekka/Cargo.toml` の依存の行は `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }`、`[package]` に `repository`・`homepage` が `https://github.com/YuSabo90002/ibus-sekka`。`libsekka/Cargo.toml` の版は `0.19.1`。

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

<!-- C4: 公開の workflow とリリース（T005 が定める。T007・T008 が使う） -->

- 公開リポジトリの根の `.github/workflows/ci.yml`（`name: CI`、`master` の push・`v*` タグの push・`master` への pull_request、`cargo update --workspace` の後に `--locked` で fmt・clippy・build・test）、`ibus-sekka/.github/workflows/release.yml`（`name: Release`、`v*` タグの push だけ、ジョブ `check-version` → `packages` → `install-check` → `release`）、`ibus-sekka/.github/workflows/nix.yml`（`name: Nix`、`master` の push・`v*` タグの push・pull_request、Cachix `sekka` に push、PR では push しない、secret `CACHIX_AUTH_TOKEN`）。
- リリース: タグ `v<版>`（`<版>` は Cargo.toml の `[package]` の `version` と `ibus-sekka/data/sekka.xml.in` の `<version>`）、Release の名前 `ibus-sekka v<版>`、本文 `ibus-sekka/.github/release-notes.md`、添付はちょうど `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`・`ibus-sekka-<版>-1.fc44.x86_64.rpm`・`ibus-sekka-<版>-1.fc45.x86_64.rpm`・`SHA256SUMS`（`sha256sum` の出力の形）の4つ。ページは `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v<版>`。同じタグの再実行は既存の Release を更新し同じ名前の添付を置き換える。

<!-- C5: 手順書の M032 の節と記録欄（T007 が定める。T008 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` の確認の表は列 `| id | 手順 | 期待 | 合否 | 備考 |` で、行の id は `` `M032-PK-1` ``・`` `M032-PK-2` ``・`` `M032-IC-1` `` と、既存の `## 確認の表` の全行の id に `M032-` を付けたもの（`M032-E9-1`〜`M032-M031-NT-1`、既存の表と同じ順）。合否と備考は T007 では空で、T008 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` の `### M032 の記録` は項目 `- 日付:`・`- Ubuntu の版（/etc/os-release の PRETTY_NAME）:`・`- IBus の版（ibus version）:`・`- GNOME の版（gnome-shell --version）:`・`- リリースの URL:`・`- deb のファイル名:`・`- deb の SHA256SUMS の確かめ（sha256sum -c の結果）:`・`- マスター辞書のパス（/proc の maps）:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順: 入力ソースの一覧が元に戻ったか:`・`- 外す手順: パッケージを外したか:`・`- 外す手順: 仮想環境を止めたか:`・`- 外す手順: ディスクのイメージと ISO と共有フォルダを消したか:`・`- 気づいたこと:` を1行ずつ持つ（T007 では値は空）。
- 同じ節に `#### 作者の返答の形` を置き、作者が PR のコメントにそのまま貼って埋める fenced code block（M032 の各行の `<id>: 合否= / 備考=` の行と、上の記録の項目を1行ずつ）を持つ。

## Intent coverage

- SC3
- SC6

## Acceptance criteria

1. SC3: `ibus-sekka/docs/manual-check.md` に `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` があり、仮想環境の用意（イメージ・ISO はリポジトリの外、ISO の `SHA256SUMS` の確かめ、起動のコマンド）・共有フォルダでの受け渡し・入れる前の設定・リリースの deb の入れ方と `sha256sum -c`・確認の表（`M032-PK-1`・`M032-PK-2`・`M032-IC-1` と既存の M029〜M031 の全20行に対応する `M032-` の行が同じ順、5列）・外す手順の4項・`### M032 の記録` の項目と `#### 作者の返答の形` を持ち、`tools/tests/test_ibus_manual_check.py` がそれらとホストの入力メソッドの設定に触れないこと（N4）を確かめて緑。
2. SC6: `PUBLISHING.md` に ibus-sekka の表の行・`## ibus-sekka の初回公開`（空のリポジトリの作成・`CACHIX_AUTH_TOKEN`・`ibus-sekka-public` と `--no-tags`・`git commit-tree HEAD:ibus-sekka`・`pub/ibus-sekka`・`mirror/ibus-sekka`・CI が緑の後に refspec `pub/ibus-sekka:refs/tags/v<版>`・ローカルタグとの重なりの注・`git subtree split --onto` を使わない）・2回目以降と版の運用と版上げの例の ibus-sekka があり、`tools/tests/test_ibus_publishing.py` がそれらを確かめて緑。`tools/tests` の全体が緑。
3. INTENT Corrections C2（成功基準ではない裁定）: `CLAUDE.md` と `.specify/memory/constitution.md` に「M032 で立ち上げる予定」「公開ミラーは M032」の文が残らず、両方が `YuSabo90002/ibus-sekka` の公開を書き、憲章の版の行が `**Version**: 6.6.1`（Ratified 2026-03-03、Last Amended は直した日）で、M032 の base d3b9f69 からの差は `CLAUDE.md` が1行の差し替え、憲章が4行の差し替えだけ。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py tools/tests/test_ibus_publishing.py
grep -q "^## M032 の確かめ（Ubuntu 26.04 とリリースの deb）" ibus-sekka/docs/manual-check.md
grep -q "^### M032 の記録" ibus-sekka/docs/manual-check.md
grep -q "^## ibus-sekka の初回公開" PUBLISHING.md
grep -qF "git commit-tree HEAD:ibus-sekka" PUBLISHING.md
python3 -m pytest -p no:cacheprovider tools/tests
! grep -nE "M032 ?で立ち上げる予定|公開ミラーは ?M032" CLAUDE.md .specify/memory/constitution.md
grep -q "YuSabo90002/ibus-sekka" .specify/memory/constitution.md
grep -qE "^\| .ibus-sekka/. \|.*公開ミラーあり" CLAUDE.md
grep -qE "^\*\*Version\*\*: 6\.6\.1 \| \*\*Ratified\*\*: 2026-03-03 \| \*\*Last Amended\*\*: 2026-[0-9]{2}-[0-9]{2}$" .specify/memory/constitution.md
test "$(git diff --numstat d3b9f69faff0ac332d507f93cbd9749750553024 -- CLAUDE.md | cut -f1,2)" = "$(printf "1\t1")"
test "$(git diff --numstat d3b9f69faff0ac332d507f93cbd9749750553024 -- .specify/memory/constitution.md | cut -f1,2)" = "$(printf "4\t4")"'
```

Heavy: no

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — build_T007: PUBLISHING.md に表の行・`## ibus-sekka の初回公開`・2回目以降・版の運用・版上げの例・公開の順序とタグ（9〜11、3つの workflow）・`--no-tags` を足した（e186de3 の行は変えず、数の行だけ「4つ」に）。manual-check.md に `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）`（6小節、表は 23 行）と `### M032 の記録`・作者の返答の形を足した。テスト2本を足し、C2 で CLAUDE.md（1行）と憲章（4行、6.6.1・Last Amended 2026-12-22）を直した。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_publishing.py .......                              [ 55%]
  tools/tests/test_ibus_readme.py ..............                           [ 58%]
  tools/tests/test_ibus_usage.py .......                                   [ 59%]
  tools/tests/test_icon.py ..............                                  [ 61%]
  tools/tests/test_libsekka_flake.py .....                                 [ 62%]
  tools/tests/test_mirror.py .................                             [ 65%]
  tools/tests/test_package_deps.py .............                           [ 68%]
  tools/tests/test_public_workflows.py ................................... [ 74%]
  .....                                                                    [ 75%]
  tools/tests/test_readme_install.py ..................................... [ 81%]
  .....                                                                    [ 82%]
  tools/tests/test_windows_dictionary.py ........                          [ 84%]
  tools/tests/test_windows_installer.py .........................          [ 88%]
  tools/tests/test_windows_public_workflows.py .....................       [ 92%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 563 passed in 4.10s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  ```
- 2026-12-22 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  .....                                                                    [ 82%]
  tools/tests/test_windows_dictionary.py ........                          [ 84%]
  tools/tests/test_windows_installer.py .........................          [ 88%]
  tools/tests/test_windows_public_workflows.py .....................       [ 92%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 563 passed in 3.83s ==============================
  /nix/store/lpry8ayxwj55llf6yqin8dx9vs72xli0-nixos-vm.drvwarning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.IkYXY7kCFi/ibus-sekka?lastModified=1797951880&narHash=sha256-00IUaFfhJUuTkEJPM9iBaTN9SXCOwrm5kv%2BauY4/Udc%3D' (2026-12-22)
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.IkYXY7kCFi/ibus-sekka?lastModified=1797951880&narHash=sha256-00IUaFfhJUuTkEJPM9iBaTN9SXCOwrm5kv%2BauY4/Udc%3D' (2026-12-22)
  ```
