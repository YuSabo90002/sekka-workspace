---
id: T002
title: libsekka と fcitx5-sekka の版を 0.7.0 に上げ、project Verify を通す
wave: 1
deps: [T001]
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

# T002 — libsekka と fcitx5-sekka の版を 0.7.0 に上げ、project Verify を通す

## Context

版の表記は5か所あり、どれも 0.6.0 のまま（evidence-codebase.md）: `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の `name = "sekka"` の次の行、`fcitx5-sekka/CMakeLists.txt:2` の `project(fcitx5-sekka VERSION 0.6.0 LANGUAGES CXX)`、同 `:28` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.6.0`（公開 fcitx5-sekka の CI がこの版の libsekka タグでビルドする）、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>`（先頭が `<release version="0.6.0" date="2026-10-12"/>`）。0.6.0 以降の変更は libsekka の挙動の追加（KAnji の救済）と文書だけで、C ABI は変わっていない。両方とも 0.7.0 にする（INTENT Q1 (a)）。

## Approach

- `libsekka/Cargo.toml` の `version` を `0.7.0` にし、`Cargo.lock` は手で書き換えず `cargo` に更新させる（`cargo update -p sekka --offline` か build）。lock の他の依存の版は変えない。
- `fcitx5-sekka/CMakeLists.txt` の `project()` と `GITHUB_ACTION_BUILD_SEKKA_VERSION` を 0.7.0 に。
- metainfo の `<releases>` の先頭（0.6.0 の行の上）に `<release version="0.7.0" date="YYYY-MM-DD"/>` を足す。日付はこの task を実装する日（版を上げるコミットの日）。既存の行は消さない。
- 挙動・C ABI・他のファイルは変えない（N3）。テストの期待値も触らない（N5）。
- Verify は project Verify（SC5 が名指しする）と版のチェック。使い捨て worktree で cinstall からビルドする。`dbus-run-session` は使わず、E2E は `e2e/conftest.py` の隔離だけ。`~/.config/fcitx5` に書かない。

## Interface contract

- `tools/tests/`（pytest のテストディレクトリ）は、リポジトリの根で `python3 -m pytest -p no:cacheprovider tools/tests` として実行でき、T002 の Verify（project Verify）がこのコマンドを使う。

## Intent coverage

- SC3
- SC5

## Acceptance criteria

1. SC3: 5か所が 0.7.0 になり、`git grep -n '0\.6\.0' -- libsekka fcitx5-sekka` の結果が metainfo の `<release version="0.6.0" date="2026-10-12"/>` の1行だけ。metainfo の先頭の release が `0.7.0` で、日付が実装日。
2. SC5: project Verify（PLAN.md）がこの task の landing でそのまま通る（`tools/tests` を含む）。

## Verify

```bash
grep -qF 'version = "0.7.0"' libsekka/Cargo.toml && grep -A1 -F 'name = "sekka"' libsekka/Cargo.lock | grep -qF 'version = "0.7.0"' && grep -qF 'project(fcitx5-sekka VERSION 0.7.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qF 'GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0' fcitx5-sekka/CMakeLists.txt && grep -qF '<release version="0.7.0"' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qF '<release version="0.6.0" date="2026-10-12"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && ! git grep -n '0\.6\.0' -- libsekka fcitx5-sekka ':!fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in' && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T002)
```

Heavy: yes

## Log

- 2026-11-26 — created by orchestrator (quick lane)
