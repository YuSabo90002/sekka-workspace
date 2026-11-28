---
id: T001
title: 両サブツリーの版を 0.7.1 にそろえ、fcitx5-sekka が求める libsekka の下限を 0.7.1 に上げる
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
---

# T001 — 両サブツリーの版を 0.7.1 にそろえ、fcitx5-sekka が求める libsekka の下限を 0.7.1 に上げる

## Context

M006 は M004（登録ポップアップのカーソル）と M005（`>` による接頭辞・接尾辞の入力）を公開ミラーへ出すための版上げ（INTENT Summary）。版の表記は5か所で、今はすべて 0.7.0: `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の `name = "sekka"` の項目の `version`（:667）、`fcitx5-sekka/CMakeLists.txt:2` の `project(fcitx5-sekka VERSION 0.7.0 LANGUAGES CXX)`、`:28` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:17` の `<release version="0.7.0" date="2026-11-26"/>`（`<releases>` の先頭）。README・CHANGELOG に版の記載は無い。`fcitx5-sekka/CMakeLists.txt:29` の `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.1)` のため、libsekka 0.7.0 と組み合わせても黙ってビルドが通る（M004 で `sekka_context_get_preedit_cursor_pos` の登録中の意味が変わった）。前例は M002 T002（0.6.0 → 0.7.0、同じ5か所）。ユーザーの裁定は「1-6: 全部 recommended」と「E1-E3, N1-N3: 全部 recommended   approve」（INTENT）。

## Approach

- 4つのファイルの版の5か所を 0.7.1 にする。`Cargo.lock` は sekka の項目の `version` だけを変え、ほかのパッケージには触れない（Verify の `cargo build --offline --locked` が、lock の書き換えを要すると失敗する）。
- metainfo は `<releases>` の先頭に `<release version="0.7.1" date="YYYY-MM-DD"/>` を1行足す。日付は版を上げる日（このコミットの日付、2026-11-28 の想定）。`<description>` は付けない。既存の 0.7.0〜0.1.0 の行は消さない・書き換えない（E1）。インデントは既存の行にそろえる。
- `pkg_check_modules` の下限をちょうど `sekka>=0.7.1` にする（`0.7` や `0.7.0` ではない、E2）。ほかのビルドの条件・依存は変えない（N2）。
- 挙動・C ABI・テストは変えない（N1・N3）。`.planning/`・`specs/`・README・`CLAUDE.md`・憲章は変えない。
- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけを通す。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3

## Acceptance criteria

1. SC1・E1: 版の5か所が 0.7.1 になる（`Cargo.toml` の `version = "0.7.1"`、`Cargo.lock` の sekka の `version = "0.7.1"`、`project(fcitx5-sekka VERSION 0.7.1 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、metainfo の `<releases>` の直後の行が `<release version="0.7.1" date="YYYY-MM-DD"/>`）。既存の release 行は残り、`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.0` を含むのは metainfo の `<release version="0.7.0" date="2026-11-26"/>` だけ。
2. SC2・E2: `fcitx5-sekka/CMakeLists.txt` の `pkg_check_modules` が `sekka>=0.7.1` を求め、cinstall した libsekka 0.7.1 に対して configure とビルドが通る。
3. SC3: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
! git grep -n '0\.7\.0' -- libsekka fcitx5-sekka | grep -vF 'fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:18:    <release version="0.7.0" date="2026-11-26"/>' | grep -q . && grep -qF '    <release version="0.7.0" date="2026-11-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.7\.1" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF 'version = "0.7.1"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.7.1"' && grep -qF 'project(fcitx5-sekka VERSION 0.7.1 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1' fcitx5-sekka/CMakeLists.txt && grep -qF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)' fcitx5-sekka/CMakeLists.txt && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline --locked && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-0-7-1)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
