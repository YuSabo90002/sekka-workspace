---
id: T001
title: tools/mirror.sh と tools/bump_version.py を ibus-sekka に広げ、その道具で libsekka を 0.19.1 に、ibus-sekka の libsekka のタグを v0.19.1 にする
wave: 1
deps: []
status: done
agent: build_T001
base: f848d461786876fe53b00336d3643ef5b2ccb907
worktree: null
task_branch: null
files:
  - tools/mirror.sh
  - tools/bump_version.py
  - tools/tests/test_bump_version.py
  - tools/tests/test_mirror.py
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - windows-sekka/Cargo.lock
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
---

# T001 — tools/mirror.sh と tools/bump_version.py を ibus-sekka に広げ、その道具で libsekka を 0.19.1 に、ibus-sekka の libsekka のタグを v0.19.1 にする

## Context

M032 は ibus-sekka を4つ目の公開ミラーにする。公開の道具（`tools/mirror.sh`・`tools/bump_version.py`）には ibus-sekka の枝が無く、`bump_version.py libsekka` は `ibus-sekka/Cargo.lock` の `sekka` の項（ルートの `.cargo/config.toml` の `[patch]` による path の項）を書き換えないので、次の libsekka の版上げでルート CI の ibus-sekka の `--locked` が落ちる（evidence-codebase.md）。さらに計画で、公開 libsekka v0.19.0 に ibus-sekka が呼ぶ C ABI `sekka_keysym_from_ibus_key` が無いことが分かった（PLAN.md「決めたこと」）。利用者の裁定 INTENT Corrections C1（2026-12-22）が Constraints の「libsekka v0.19.0 に git で依存する」「libsekka の版も変えない」を改めたので、この task が作る道具で libsekka を 0.19.1（パッチ版、関数を足すだけ、SONAME は `libsekka.so.0.19` のまま）にし、ibus-sekka の git 依存のタグを `v0.19.1` にする。この task の land の後、作者が libsekka 0.19.1 を公開する（PLAN.md の H1）。SYNTHESIS Settled「公開ミラー・版上げ・リリースの広げ方」「版」、INTENT SC6・E12・E13・版上げの道具の裁定（windows-sekka と同じ形）。

## Approach

- `tools/mirror.sh`: prefix の case に `ibus-sekka) remote=ibus-sekka-public ;;` を足す。ほかの prefix とスクリプトの流れは変えない。
- `tools/bump_version.py`: サブコマンド `ibus-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]` を windows-sekka の枝と同じ形（`bump_windows_sekka`・`Tree`・`one_match`・`replace_value`・`require_newer`）で足す。版も `--libsekka` も無いときは誤り。モジュールの docstring と `--help` の説明に ibus-sekka を足す。
  - 自分の版: `ibus-sekka/Cargo.toml` の `[package]` の `version`、`ibus-sekka/data/sekka.xml.in` の `<version>…</version>` の1行、`ibus-sekka/Cargo.lock` の `name = "ibus-sekka"` の項の `version`（`--locked` でビルドするため。windows-sekka の自分の版と同じ扱い）。3つの今の版がそろっていなければ止まる。
  - `--libsekka`: `ibus-sekka/Cargo.toml` の `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }` の1行のタグ。ibus-sekka の公開 flake（flake.nix） があればその `    libsekka.url = "github:YuSabo90002/libsekka/v<X.Y.Z>";` の1行（fcitx5-sekka の `FLAKE_URL_RE` と同じ形）も同じ版にし、同じ所の flake.lock があれば消す（fcitx5-sekka の `--libsekka` と同じ。公開 flake は T004 が足すので、今は無い）。`--libsekka` の新しい版は今のタグより新しくなければ止まる（既存の枝と同じ「今と同じかより古いときは何も書き換えずに 0 以外」）。
  - `bump_libsekka`: `ibus-sekka/Cargo.lock` があれば、その `name = "sekka"` の項の `version` も同じ版にする（windows-sekka の lock と同じ扱い: 項が無ければ誤り、ファイルが無ければ飛ばす）。
- 道具を足した後、モノレポの根で `python3 tools/bump_version.py libsekka 0.19.1` と `python3 tools/bump_version.py ibus-sekka --libsekka 0.19.1` を打ち、出力（書き換えたファイル）を Log に残す。書き換わるのは `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`windows-sekka/Cargo.lock`・`ibus-sekka/Cargo.lock`・`ibus-sekka/Cargo.toml` だけ（パッチ版なので SONAME の箇所は変わらない）。`windows-sekka/` の4つの Cargo.toml のタグ（`v0.19.0`）は変えない（windows-sekka は出さない、INTENT Scope: out）。`windows-sekka/Cargo.lock` の `sekka` の版の行だけの変更は C1 が認めたもので、N6 の製品のコードの変更に当たらない。
- `ibus-sekka/Cargo.toml` の `[package]` に `repository = "https://github.com/YuSabo90002/ibus-sekka"` と `homepage = "https://github.com/YuSabo90002/ibus-sekka"` を足す（INTENT Scope: in）。`publish = false` と版 0.1.0 は変えない。
- 検査（`tools/tests/test_bump_version.py`・`tools/tests/test_mirror.py`）: 既存の検査と同じく tmp の木（fixture）で、E12（自分の版で3ファイル、`--libsekka` で Cargo.toml のタグと flake.nix の行と flake.lock の削除、flake.nix・flake.lock が無いときは飛ばす、`X.Y.Z` でない・同じかより古い版で何も書き換えず 0 以外、3つの今の版の不揃いで止まる）と E13（`libsekka <版>` が `ibus-sekka/Cargo.lock` の `sekka` の版も書き換える、`mirror.sh` の prefix `ibus-sekka` が remote `ibus-sekka-public` に写る）を縛る。実の木で `ibus-sekka/Cargo.toml` の依存の行・`ibus-sekka/data/sekka.xml.in` の `<version>` の行・`ibus-sekka/Cargo.lock` の2つの項がこの道具の正規表現にちょうど1つずつ当たることも確かめる。テストの旧い値は fixture の版から組み立てる（LESSONS 022）。既存の libsekka・fcitx5-sekka・windows-sekka の検査は緑のまま。
- この task では cargo を走らせなくてよい（公開 libsekka にタグ `v0.19.1` ができる H1 の前は、`[patch]` があっても cargo の解決が git の元を取りに行って落ちる。PLAN.md Dependency notes）。lock の書き換えは道具だけで行い、手で直さない。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。公開リモートへ push しない（H1 は作者が行う）。

## Interface contract

<!-- C1: 公開の道具（T001 が定める。T004・T007 が使う） -->

- 公開リモートは `ibus-sekka-public`（`https://github.com/YuSabo90002/ibus-sekka.git`）、グラフト点のブランチは `pub/ibus-sekka`、公開した位置のタグは `mirror/ibus-sekka`。`tools/mirror.sh ibus-sekka [--messages <dir>] [--push]` で2回目以降を出す。
- `python3 tools/bump_version.py ibus-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]`: 自分の版は `ibus-sekka/Cargo.toml` の `[package]` の `version`・`ibus-sekka/data/sekka.xml.in` の `<version>X.Y.Z</version>` の1行・`ibus-sekka/Cargo.lock` の `name = "ibus-sekka"` の項の `version` を書き換える。`--libsekka` は `ibus-sekka/Cargo.toml` の1行 `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "vX.Y.Z" }` のタグと、ibus-sekka の公開 flake（flake.nix） があればその1行 `    libsekka.url = "github:YuSabo90002/libsekka/vX.Y.Z";` を書き換え、同じ所の flake.lock があれば消す。書き換えた・消したファイルを1行に1つ出して 0。誤りは何も書き換えずに 0 以外。
- `python3 tools/bump_version.py libsekka <X.Y.Z>` は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`windows-sekka/Cargo.lock` に加えて `ibus-sekka/Cargo.lock` の `name = "sekka"` の項の `version` を書き換える。
- この task の後の木: `ibus-sekka/Cargo.toml` の依存の行は `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }`、`[package]` に `repository`・`homepage` が `https://github.com/YuSabo90002/ibus-sekka`。`libsekka/Cargo.toml` の版は `0.19.1`。

## Intent coverage

- SC6

## Acceptance criteria

1. SC6・E12（held-out、裁定は「`bump_version.py ibus-sekka [<版>] [--libsekka <版>]`: 自分の版は `ibus-sekka/Cargo.toml` と `ibus-sekka/data/sekka.xml.in` の両方を、`--libsekka` は `ibus-sekka/Cargo.toml` の `tag = "v<版>"` を書き換える。版が `X.Y.Z` でない・今と同じかより古いときは何も書き換えずに 0 以外で終わる（既存の枝と同じ）」）: `tools/bump_version.py` に ibus-sekka の枝があり、`tools/tests/test_bump_version.py` が tmp の木で、自分の版の書き換え（Cargo.toml・`ibus-sekka/data/sekka.xml.in`・Cargo.lock の ibus-sekka の項）、`--libsekka` のタグの書き換え（と flake.nix の行・flake.lock の削除、無いときは飛ばす）、版の形の誤りと同じ・古い版で何も変えずに 0 以外になることを確かめて緑。
2. SC6・E13（held-out、裁定は「`bump_version.py libsekka <版>` は `libsekka/Cargo.lock`・`windows-sekka/Cargo.lock` に加えて `ibus-sekka/Cargo.lock` の `sekka` の版も書き換える。`tools/mirror.sh` は prefix `ibus-sekka` を remote `ibus-sekka-public` に写す」）: `tools/tests/test_bump_version.py` が `libsekka <版>` で `ibus-sekka/Cargo.lock` の `sekka` の版が変わることを、`tools/tests/test_mirror.py` が prefix `ibus-sekka` の remote が `ibus-sekka-public` であることを確かめて緑。
3. SC6: 実の木で `libsekka/Cargo.toml` の版が `0.19.1`、`libsekka/Cargo.lock`・`windows-sekka/Cargo.lock`・`ibus-sekka/Cargo.lock` の `name = "sekka"` の項の版が `0.19.1`、`ibus-sekka/Cargo.toml` の依存のタグが `v0.19.1` で `repository`・`homepage` が公開 URL。`windows-sekka/` の Cargo.toml と ibus-sekka の自分の版 0.1.0 は変わらない。`tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_bump_version.py tools/tests/test_mirror.py
grep -q "ibus-sekka) remote=ibus-sekka-public ;;" tools/mirror.sh
grep -qx "version = \"0.19.1\"" libsekka/Cargo.toml
grep -qxF "sekka = { git = \"https://github.com/YuSabo90002/libsekka\", tag = \"v0.19.1\" }" ibus-sekka/Cargo.toml
grep -qxF "repository = \"https://github.com/YuSabo90002/ibus-sekka\"" ibus-sekka/Cargo.toml
grep -qxF "homepage = \"https://github.com/YuSabo90002/ibus-sekka\"" ibus-sekka/Cargo.toml
grep -qx "version = \"0.1.0\"" ibus-sekka/Cargo.toml
for f in libsekka/Cargo.lock windows-sekka/Cargo.lock ibus-sekka/Cargo.lock; do grep -A1 -x "name = \"sekka\"" "$f" | grep -qx "version = \"0.19.1\""; done
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — build_T001: `tools/mirror.sh` の prefix に `ibus-sekka) remote=ibus-sekka-public ;;` を足した。`tools/bump_version.py` に `bump_ibus_sekka`（自分の版: Cargo.toml の [package]・`data/sekka.xml.in` の `<version>`・Cargo.lock の ibus-sekka の項、3つの不揃いで止まる。`--libsekka`: Cargo.toml のタグ、`ibus-sekka/flake.nix` があればその `libsekka.url` の行、`ibus-sekka/flake.lock` があれば削除）を足し、`bump_libsekka` が `ibus-sekka/Cargo.lock` の sekka の項も書き換えるようにした（docstring・`--help` に ibus-sekka を追記）。検査は `test_bump_version.py` に `test_e12_`・`test_e13_`（fixture は IBUS_BASE=d3b9f69 の `git archive`、旧い値は fixture の版から組み立てる、実の木の行が正規表現にちょうど1つずつ当たる検査を含む）、`test_mirror.py` に ibus-sekka の prefix の push の検査を足した。
- 2026-12-22 — build_T001: 実の木で `python3 tools/bump_version.py libsekka 0.19.1` → 出力 `libsekka/Cargo.toml` `libsekka/Cargo.lock` `windows-sekka/Cargo.lock` `ibus-sekka/Cargo.lock`（rc=0）。`python3 tools/bump_version.py ibus-sekka --libsekka 0.19.1` → 出力 `ibus-sekka/Cargo.toml`（rc=0）。続けて `ibus-sekka/Cargo.toml` の [package] に `repository`・`homepage`（公開 URL）を手で足した。windows-sekka の Cargo.toml・ibus-sekka の版 0.1.0 は変えていない。cargo は走らせていない（H1 の前）。
- 2026-12-22 — build_T001: Verify（dispatch_driver.py verify）pass — tools/tests の対象 81 passed、全体 463 passed、grep の検査すべて通過。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_manual_check.py .................................. [ 48%]
  ....                                                                     [ 49%]
  tools/tests/test_ibus_usage.py .......                                   [ 50%]
  tools/tests/test_icon.py ............                                    [ 53%]
  tools/tests/test_libsekka_flake.py .....                                 [ 54%]
  tools/tests/test_mirror.py .................                             [ 58%]
  tools/tests/test_package_deps.py .............                           [ 61%]
  tools/tests/test_public_workflows.py ................................... [ 68%]
  .....                                                                    [ 69%]
  tools/tests/test_readme_install.py ..................................... [ 77%]
  .....                                                                    [ 78%]
  tools/tests/test_windows_dictionary.py ........                          [ 80%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 90%]
  tools/tests/test_windows_publish.py ....                                 [ 91%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 463 passed in 3.84s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify' is dirty
  ```
