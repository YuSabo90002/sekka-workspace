# Plan — fcitx5-sekka M022（release-process-0-13-0）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M021 と同じ（SYNTHESIS Settled、INTENT Constraints・SC6）。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 版上げと公開の仕組みの作り直しと 0.13.0

Goal: `tools/` に版上げのコマンドを置き、それで libsekka と fcitx5-sekka を 0.13.0（依存も 0.13.0）に上げ、`fcitx5-sekka/flake.lock` を消し、.deb/.rpm の libsekka への依存に次のマイナー版の手前までの上限を足す（T001）。そのうえで `PUBLISHING.md`・`CLAUDE.md`・README 日英・release-notes に、版を別々に持つ運用・コマンドでの版上げを機能の milestone の最後の task で行う決まり・公開の途中の lock の PR を書く（T002）。コード・C ABI・`check_libsekka_tag.sh`・既存のテストは変えない。
Review depth: full

## Surface contract

### 版上げのコマンド（開発者が monorepo の根で打つ `tools/` の CLI） — T001

Criteria: SC4
Entry: monorepo の根で `python3 tools/bump_version.py [--root DIR] libsekka <X.Y.Z>` と `python3 tools/bump_version.py [--root DIR] fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]`（`--root` の既定は monorepo の根）
States: 空（引数なし・サブツリーなし）→ 使い方を出して 0 以外。形の誤り（`0.13`・`v0.13.0`・`0.13.0-rc1`）・今と同じかより古い版 → 理由を出して 0 以外、ファイルは1つも変わらない。成功 → 書き換えた・消したファイルの monorepo の根からの相対パスを1行に1つ出して 0。2回目の同じ実行 → 同じ版なので 0 以外で何も変えない
Walkthrough:
1. `git archive f16c486` を tmp に書き出した木で `--root <tmp> libsekka 0.13.0` を打ち、出力のパスの一覧（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・SONAME の4ファイル）と終了コード 0、木の中の `version = "0.13.0"`・`libsekka.so.0.13` を見る。同じコマンドをもう一度打って 0 以外と、ファイルが変わらないことを見る（E9）。
2. 同じ木で `--root <tmp> fcitx5-sekka 0.13.0 --libsekka 0.13.0 --date 2026-12-07` を打ち、CMakeLists.txt の3行・flake.nix のタグ・metainfo の先頭の `<release>` 行・`fcitx5-sekka/flake.lock` の削除が出力に並び、木がそのとおりであることを見る。
3. 新しい木で `--root <tmp> libsekka 0.12.2`（パッチ版）を打ち、SONAME の箇所が出力に無く `.so.0.12` のままであることを見る（E7）。`0.13`・`v0.13.0`・`0.13.0-rc1`・`0.12.0` を打ち、0 以外と理由の表示、木が変わらないことを見る（E8・E9）。
4. 新しい木で `fcitx5-sekka --libsekka 0.12.2` だけを打ち、project の版と metainfo が変わらず依存の4か所だけが変わること、`fcitx5-sekka 0.12.2` だけを打ち依存の箇所と lock が変わらないことを見る（E10）。

## Wave 2 — fix wave 1 cycle 1 review findings

Goal: Repair the blocking findings of the wave 1 cycle 1 review without changing source task contracts.
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T003 | Fix wave 1 cycle 1 review findings in T001 | T001 | .github/ci/packages.sh, fcitx5-sekka/CMakeLists.txt, fcitx5-sekka/bin/sekka_version.sh, fcitx5-sekka/flake.lock, fcitx5-sekka/flake.nix, fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in, fcitx5-sekka/packaging/build-packages.sh, fcitx5-sekka/packaging/nfpm.yaml, libsekka/Cargo.lock, libsekka/Cargo.toml, libsekka/README.en.md, libsekka/README.md, tools/bump_version.py, tools/tests/test_bump_version.py, tools/tests/test_package_deps.py |

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T001 | AC4 |
| SC5 | T002 | AC1 |
| SC6 | T001 | AC5 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E10 | T001 | tools/tests/test_bump_version.py |

## Dependency notes

- T002 → T001: T002 は T001 の Interface contract のコマンドの使い方（`tools/bump_version.py` の引数の形）を `PUBLISHING.md`・`CLAUDE.md` に書く。また `libsekka/README.md`・`libsekka/README.en.md` は T001 のコマンドが SONAME の行を書き換え、T002 が「同じ版」の段落を書き換えるので、T002 は T001 の landing の後の base で触る（レビューは T002 の base の README に `libsekka.so.0.13` があることで見る）。
- T003 supersedes T001（build-repair、2026-12-07）: T001 の Verify は `libsekka/README.md`・`README.en.md` の全体をコマンドの出力と `cmp` し、`f16c486` からの変わったファイルを T001 の files に限るので、同じ wave で後に landing した T002（SC5）の後では必ず落ちる。landed の T001 は変えられないので、wave 2 の T003（T001 と files が重なる）に `supersedes: [T001]` を置き、T003 の Verify（T001 の files を同じ形で確かめ、README は除外なしの旧 SONAME の grep で見て、T002 の files を許す）が T001 の Verify の代わりに走る。reviewer は T003 の landing の receipt の `retired` と Log の `regression Verify of T001 … retired: superseded by T003` で見る。
