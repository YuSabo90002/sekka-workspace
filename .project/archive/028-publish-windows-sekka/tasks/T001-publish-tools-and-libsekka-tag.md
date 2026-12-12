---
id: T001
title: 公開の道具（mirror.sh・bump_version.py）を windows-sekka に広げ、5つの git 依存を libsekka v0.14.0 にする
wave: 1
deps: []
status: done
agent: build_T001
base: 1b98a62a56a862e23b60166c5e58f86836d0833a
worktree: null
task_branch: null
files:
  - tools/mirror.sh
  - tools/bump_version.py
  - tools/tests/test_bump_version.py
  - tools/tests/test_mirror.py
  - tools/tests/test_windows_publish.py
  - windows-sekka/config/Cargo.toml
  - windows-sekka/server/Cargo.toml
  - windows-sekka/settings/Cargo.toml
  - windows-sekka/tip/Cargo.toml
  - windows-sekka/tsf-testhost/Cargo.toml
  - windows-sekka/Cargo.lock
---

# T001 — 公開の道具（mirror.sh・bump_version.py）を windows-sekka に広げ、5つの git 依存を libsekka v0.14.0 にする

## Context

M028 は公開ミラー `windows-sekka` を立ち上げる。公開の道具は libsekka と fcitx5-sekka の2つにしか対応していない。program SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」(1)(3)(4) と INTENT Scope: in のとおり、`tools/mirror.sh` の case に `windows-sekka) remote=windows-sekka-public ;;` を足し、`tools/bump_version.py` に `windows-sekka [<版>] [--libsekka <版>]` の枝（SONAME の規則は流用しない）を足し、tools のテストに windows-sekka の検査を Linux の `SUBTREES` とは別に足す。windows-sekka の5つの crate（config・server・settings・tip・tsf-testhost）は `sekka` を公開 libsekka の `tag = "v0.13.0"` の git 依存で書くが、公開 v0.13.0 には windows-sekka が呼ぶ C ABI の関数が 15 個無い。版は libsekka 0.14.0 のまま公開し（INTENT Q2 (a)）、この task が `bump_version.py windows-sekka --libsekka 0.14.0` で5つのタグを `v0.14.0` にする（SYNTHESIS「版」）。モノレポではルートの `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"]` が手元の `libsekka/` に差し替えるので（変えない）、ルート CI の Windows のジョブは `--locked` のまま通らなければならない（SC5）。この task の dispatch の前に、公開 libsekka にタグ `v0.14.0` が出ている（PLAN の P1）。

## Approach

- `tools/mirror.sh`: case に `windows-sekka) remote=windows-sekka-public ;;` を足すだけ。再生・メッセージ・push・タグの振る舞いは変えない（`tools/tests/test_mirror.py` の既存のテストはそのまま通る）。`test_mirror.py` に、prefix `windows-sekka` が `windows-sekka-public` へ `pub/windows-sekka:refs/heads/master` を push し `mirror/windows-sekka` を進めることを、既存の tmp のモノレポと bare の形で確かめるテストを足す（本物の公開リポジトリ・origin・このリポジトリの `pub/*`・`mirror/*` には触れない）。
- `tools/bump_version.py`: サブコマンド `windows-sekka`（位置引数の版は省略可、`--libsekka`）を足す。どちらも無ければ誤り。`--date` は無い。
  - 自分の版: `windows-sekka/Cargo.toml` の `[workspace.package]` の `version` を書き換え、`windows-sekka/Cargo.lock` の8つの workspace の crate（各 crate の `Cargo.toml` の `[package] name`。`sekka-config`・`sekka-imm-probe`・`sekka-protocol`・`sekka-server`・`sekka-settings`・`sekka-testsupport`・`sekka-tip`・`sekka-tsf-testhost`。名前は member の Cargo.toml から読む）の項の `version` も同じ版にする（`--locked` でビルドするため）。`sekka` の項は変えない。
  - `--libsekka`: 5つの Cargo.toml の `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }` の版の数字だけを書き換える。5つがちょうど1行ずつあり、すべて同じ URL・同じタグであることを先に確かめ、違えば何も書き換えずに誤り（E10）。今のタグより新しくなければ誤り。
  - E9（held-out、ruling）: 版が `X.Y.Z` でない・今と同じかより古いときは、何も書き換えずに理由を標準エラーに出して 0 以外で終わる（既存の枝と同じ `BumpError` と `Tree` の「全部の検証が通ってから書き込む」を使う）。SONAME の箇所・libsekka・fcitx5-sekka のファイルは書き換えない。出力は書き換えたファイルの根からの相対パスを1行に1つ。コミット・push・タグ・ネットワークは使わない（既存の `test_command_does_not_commit_push_tag_or_call_gh` が縛る）。
  - docstring・`--help` の metavar（`{libsekka,fcitx5-sekka}`）を3つにする。
- `tools/tests/test_bump_version.py`: 既存の fixture（`BASE` の木を `git archive` した tmp の木。`EXPORTED` に `windows-sekka` の要るファイルを足してよい）で、windows-sekka の枝を縛るテストを `test_e9_` で始まる名前で足す: 自分の版だけ・`--libsekka` だけ・両方で、書き換わる行がちょうどその行だけ（Cargo.toml の版の1行、lock の8項の版、5つのタグの行）であること。`0.1`・`v0.1.1`・`0.1.0`（今と同じ）・`0.0.9`（古い）・`--libsekka 0.13.0`（今と同じ）で 0 以外かつ木が不変。既存の libsekka・fcitx5-sekka のテストは変えない（`BASE` の fixture の libsekka の版は `windows-sekka/Cargo.lock` の sekka の項の版と合うこと。合わないなら fixture を作るとき合わせる）。
- `tools/tests/test_windows_publish.py`（新規）: `test_e10_` で始まるテストで、実の木の windows-sekka の5つの Cargo.toml の `sekka` の git 依存がすべて `https://github.com/YuSabo90002/libsekka` の同じタグを指し、5つのほかに `YuSabo90002/libsekka` への依存が無いこと（E10、held-out、ruling: 1か所でも違えば落ちる。モノレポの libsekka の版との一致は縛らない）。加えて `tools/mirror.sh` の case が `windows-sekka` を `windows-sekka-public` に写すこと（静的）、Linux の検査の `SUBTREES`（`test_public_workflows.py`・`test_readme_install.py`）が `["libsekka", "fcitx5-sekka"]` のままであること（INTENT Scope: out）。
- 5つの Cargo.toml は `python3 tools/bump_version.py windows-sekka --libsekka 0.14.0` の出力のとおりに書き換える（手で別の行を変えない）。
- `windows-sekka/Cargo.lock` は、タグを変えた後の `cargo metadata --locked` が通るなら変えない。通らないときだけ、`sekka` が path のまま（source 無し）であることを保って最小の変更をし、Log に理由を書く。ルートの `.cargo/config.toml` の `[patch]` は変えない。
- N4（judgment）: 公開のために libsekka の C ABI の既存の関数の形や fcitx5-sekka の挙動を変えない。この task は `libsekka/`・`fcitx5-sekka/`・`e2e/`・ルートの `.github/workflows/ci.yml` に触れない（ルート CI のジョブを変えないので `tools/tests/test_public_workflows.py` のジョブ名の集合もそのまま、E11）。
- 依存の初回の解決で公開 libsekka の v0.14.0 を取りにネットワークが要る（M023 T004 の記録）。Verify の最初の `cargo metadata` はオンラインで走らせ、以後の project Verify の `--offline` はそのキャッシュを使う。

## Interface contract

- `tools/mirror.sh windows-sekka [--messages <dir>] [--push]`: リモート名 `windows-sekka-public`、push 先 `pub/windows-sekka:refs/heads/master`、タグ `mirror/windows-sekka`（既存の2つと同じ形。T001 が作り、T004 が PUBLISHING.md と CLAUDE.md に書く）。
- `python3 tools/bump_version.py [--root DIR] windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]`: 自分の版は `windows-sekka/Cargo.toml` の `[workspace.package] version` と `windows-sekka/Cargo.lock` の workspace の crate の版、`--libsekka` は5つの Cargo.toml のタグを書き換える（T001 が作り、T004 が PUBLISHING.md と CLAUDE.md に書く）。
- 5つの依存の行の形: `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }`（`windows-sekka/{config,server,settings,tip,tsf-testhost}/Cargo.toml` に1行ずつ、同じタグ。T001 が書き、T002 の release がこの形から libsekka のタグを読む）。

## Intent coverage

- SC4
- SC5

## Acceptance criteria

1. SC4・E9（held-out、ruling: `bump_version.py windows-sekka [<版>] [--libsekka <版>]` は、自分の版は `windows-sekka/Cargo.toml` の `[workspace.package]` を、`--libsekka` は windows-sekka の5つの `Cargo.toml` の `tag = "v<版>"` をすべて書き換え、版が `X.Y.Z` でない・今と同じかより古いときは何も書き換えずに 0 以外で終わり、SONAME の書き換えは行わない）: `tools/tests/test_bump_version.py` の `test_e9_` のテストがこれを tmp の木で縛り、緑。自分の版の書き換えは `windows-sekka/Cargo.lock` の8つの workspace の crate の版もそろえ、`sekka` の項は変えない。
2. SC4・E10（held-out、ruling: windows-sekka の5つの `Cargo.toml` の `sekka` の git 依存は、すべて同じ `https://github.com/YuSabo90002/libsekka` の同じタグを指し、1か所でも違えば検査が落ちる。モノレポの libsekka の版との一致は縛らない）: `tools/tests/test_windows_publish.py` の `test_e10_` が実の木で緑。`tools/mirror.sh` の case が `windows-sekka) remote=windows-sekka-public ;;` を持ち、`test_mirror.py` の windows-sekka のテストが tmp の bare に `master` を push し `mirror/windows-sekka` を進めることを確かめて緑。Linux の `SUBTREES` は2つのまま。
3. 5つの Cargo.toml の依存がすべて `tag = "v0.14.0"` で、`v0.13.0` がどこにも無い。windows-sekka の版は `0.1.0` のまま。
4. SC5: モノレポで `windows-sekka` の `cargo metadata --locked` が通り、`sekka` は1つで source が無く（`[patch]` の path）、版が `0.14.0`。`tools/tests` が全部緑（`test_public_workflows.py` のルート CI のジョブ名の集合を含む）。この task は `libsekka/`・`fcitx5-sekka/`・`e2e/`・`.github/workflows/ci.yml` を base 79c54f9 から変えない。land の後のルート CI の run（使い捨てのブランチ `wip/m028-ci` の draft PR）で、Windows のジョブ（`libsekka-windows`・`master-dict`・`windows-sekka`〔x86 の TIP と setup.exe の作成を含む〕）と Linux の既存のジョブ（`libsekka`・`fcitx5-sekka`・`commitlint`・`tools-tests`・`e2e`・`nix`）が緑（wave review が run の結論を見て判定する）。

## Verify

```bash
set -e; export LC_ALL=C; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_bump_version.py tools/tests/test_mirror.py tools/tests/test_windows_publish.py ; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests; grep -qxF '    windows-sekka) remote=windows-sekka-public ;;' tools/mirror.sh; test "$(grep -hF 'sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.14.0" }' windows-sekka/config/Cargo.toml windows-sekka/server/Cargo.toml windows-sekka/settings/Cargo.toml windows-sekka/tip/Cargo.toml windows-sekka/tsf-testhost/Cargo.toml | wc -l)" = 5; ! grep -rnF 'v0.13.0' windows-sekka --include=Cargo.toml; grep -qxF 'version = "0.1.0"' windows-sekka/Cargo.toml; nix develop --command bash -c 'cd windows-sekka && cargo metadata --locked --format-version 1' | grep '^{' | python3 -c 'import json,sys; s=[p for p in json.load(sys.stdin)["packages"] if p["name"]=="sekka"]; assert len(s)==1 and s[0]["source"] is None and s[0]["version"]=="0.14.0", s'; git diff --quiet 79c54f981b7b944c39fd604ec3f123fdf7a649ba -- libsekka fcitx5-sekka e2e .github/workflows/ci.yml .cargo/config.toml
```

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T001: 実装。`tools/mirror.sh` の case に `windows-sekka) remote=windows-sekka-public ;;`。`tools/bump_version.py` に `windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]` の枝（`[workspace.package]` の版と、members の `[package] name` から引いた8 crate の lock の版。`--libsekka` は5つの依存の行が1行ずつ・同じタグ・`YuSabo90002/libsekka` がほかに無いことを先に確かめる。docstring・metavar を3つに）。`test_bump_version.py` に `test_e9_` のテスト（BASE f16c486 には windows-sekka が無く、既存の「lock が無ければ飛ばす」テストが頼るので、別の fixture `WINDOWS_BASE` = 79c54f9 の libsekka 0.14.0・lock の sekka 0.14.0 の木を使う）。`test_mirror.py` の `Mono` に prefix を足し（既定 libsekka、既存テストは不変）、windows-sekka の push とタグのテストを追加。`tools/tests/test_windows_publish.py` を新規（`test_e10_` 2件・mirror.sh の case・SUBTREES が2つのまま）。5つの Cargo.toml は `python3 tools/bump_version.py windows-sekka --libsekka 0.14.0` の出力で書き換え。`windows-sekka/Cargo.lock` は `cargo metadata --locked` が通るので変えていない。
- 2026-12-12 — build_T001: Verify 実行。pytest 3ファイル 74 passed、`tools/tests` 263 passed、mirror.sh の grep・5行の v0.14.0・v0.13.0 無し・版 0.1.0・`git diff --quiet 79c54f9 -- libsekka fcitx5-sekka e2e .github/workflows/ci.yml .cargo/config.toml` はすべて通る。`cargo metadata --locked` は rc=0 で、出力の JSON から sekka は1つ・source None・0.14.0（manifest は手元の libsekka/Cargo.toml）を確かめた。ただし Verify の `nix develop --command bash -c '... cargo metadata ...' | python3 -c 'json.load(...)'` は、ルートの `flake.nix` の shellHook が「sekka-fcitx5 開発環境」などのバナーを標準出力に無条件で出すため JSON の前にバナーが混ざり、`json.load` が `JSONDecodeError: Expecting value: line 1 column 1` で落ちる（`set -e` の下で Verify は失敗）。`flake.nix` はこの task の files に無いので直せない。BLOCKED: Verify の定義の不具合（files の外）。直し方の例: `nix develop --command bash -c 'cd windows-sekka && cargo metadata --locked --format-version 1' | sed -n '/^{/,$p' | python3 -c ...`、または `nix develop --command bash -c 'cd windows-sekka && cargo metadata ... | python3 -c ...'` のように python を dev shell の中で同じパイプに入れる。
- 2026-12-12 — orchestrator: plan defect の直し（Verify）。dev shell の shellHook が標準出力にバナーを出すので、`cargo metadata` の JSON の前に `grep '^{'` を挟んだ（確かめる中身は変えない、build_T001 の報告どおり）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 97%]
  ..                                                                       [100%]
  74 passed in 2.52s
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 27%]
  ........................................................................ [ 54%]
  ........................................................................ [ 82%]
  ...............................................                          [100%]
  263 passed in 3.32s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  ```
- 2026-12-12 — orchestrator: 試行1の差分（tools・windows-sekka の11ファイル、patch の sha256 761951af…13ba）は Verify の欠陥だけで落ちたので、差分を退避して primary を基に戻し、task を pending に戻した。再試行では同じ差分を当て直す（1回の記録した redispatch）。
- 2026-12-12 — build_T001（再試行、orchestrator が当て直し）: 試行1の差分（sha256 761951af…13ba）と tools/tests/test_windows_publish.py を基 1b98a62 に当て直した。実装は試行1と同じ。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 97%]
  ..                                                                       [100%]
  74 passed in 2.57s
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................................................ [ 27%]
  ........................................................................ [ 54%]
  ........................................................................ [ 82%]
  ...............................................                          [100%]
  263 passed in 3.49s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  ```
