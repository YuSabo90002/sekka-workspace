---
id: T002
title: 両サブツリーの版を 0.7.2 にそろえる
wave: 1
deps: []
status: done
agent: build_T002
base: 03526d995f0de82cea69bf2e1562d56f1fa2667c
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
---

# T002 — 両サブツリーの版を 0.7.2 にそろえる

## Context

M007（登録ポップアップのカーソル）と M008 を公開ミラーへ出すための版上げ（INTENT SC4）。版の表記は M006 と同じ5か所で、今はすべて 0.7.1: `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の `name = "sekka"` の項目の `version`、`fcitx5-sekka/CMakeLists.txt:2` の `project(fcitx5-sekka VERSION 0.7.1 LANGUAGES CXX)`、`:28` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1`、metainfo の `<releases>` の先頭の `<release version="0.7.1" date="2026-11-28"/>`。`fcitx5-sekka/CMakeLists.txt:29` の `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)` は変えない（ユーザーの裁定「1-7: 全部 recommended」の Q6 (a): M007・M008 は C ABI も fcitx5-sekka のコードも変えない）。前例は M006 T001（0.7.0 → 0.7.1）。

## Approach

- 4つのファイルの版の5か所を 0.7.2 にする。`Cargo.lock` は sekka の項目の `version` だけを変える（Verify の `cargo build --offline --locked` が、lock の書き換えを要すると失敗する）。
- metainfo は `<releases>` の先頭に `<release version="0.7.2" date="YYYY-MM-DD"/>` を1行足す。日付は版を上げる日（このコミットの日付）。`<description>` は付けない。既存の行は消さない・書き換えない。インデントは既存の行にそろえる。
- `pkg_check_modules` の下限、挙動、テスト、README は変えない（N7）。

## Interface contract

- None

## Intent coverage

- SC4

## Acceptance criteria

1. SC4: 版の5か所が 0.7.2 になる（`Cargo.toml` の `version = "0.7.2"`、`Cargo.lock` の sekka の `version = "0.7.2"`、`project(fcitx5-sekka VERSION 0.7.2 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` の直後の行が `<release version="0.7.2" date="YYYY-MM-DD"/>`）。既存の release 行は残り、`pkg_check_modules` は `sekka>=0.7.1` のまま。`libsekka/`・`fcitx5-sekka/` の追跡ファイルで `0.7.1` を含むのは metainfo の `<release version="0.7.1" date="2026-11-28"/>` と `pkg_check_modules` の行だけ。

## Verify

```bash
! git grep -n '0\.7\.1' -- libsekka fcitx5-sekka | grep -vF 'fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:18:    <release version="0.7.1" date="2026-11-28"/>' | grep -vF 'fcitx5-sekka/CMakeLists.txt:29:pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)' | grep -q . && grep -qF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.7\.2" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF 'version = "0.7.2"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.7.2"' && grep -qF 'project(fcitx5-sekka VERSION 0.7.2 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2' fcitx5-sekka/CMakeLists.txt && grep -qF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)' fcitx5-sekka/CMakeLists.txt && export CARGO_NET_OFFLINE=true && (cd libsekka && cargo build --offline --locked)
```

Heavy: no

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — build_T002: 版の5か所を 0.7.1 → 0.7.2 にした（`libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の sekka の `version`、`fcitx5-sekka/CMakeLists.txt:2` の `project(...)`、`:28` の `GITHUB_ACTION_BUILD_SEKKA_VERSION`）。metainfo の `<releases>` の直後に `    <release version="0.7.2" date="2026-11-28"/>` を1行足した（既存の行は残し、0.7.1 の行は 18 行目へ）。`pkg_check_modules(... sekka>=0.7.1)` は変えていない。
- 2026-11-28 — build_T002: Verify をワークツリーの根で書かれたとおりに実行し pass（exit 0、`cargo build --offline --locked` が `sekka v0.7.2` をビルド、Cargo.lock の書き換えなし）。
- 2026-11-28 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0; output tail:
  ```
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
  ```
