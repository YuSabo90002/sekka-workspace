---
id: T001
title: 両サブツリーの版を 0.11.0 にそろえ、libsekka README の本家準拠の文を直す
wave: 1
deps: []
status: done
agent: build_t001
base: c6aa482998bc8cbab8b0845cdef8a92c92b7fc91
worktree: null
task_branch: null
files:
  - libsekka/Cargo.toml
  - libsekka/Cargo.lock
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  - libsekka/README.md
  - libsekka/README.en.md
---

# T001 — 両サブツリーの版を 0.11.0 にそろえ、libsekka README の本家準拠の文を直す

## Context

M014 で libsekka の tier1（SymSpell の段）の並べ方を変え（`55e8d8d`）、fcitx5-sekka の README 日英を直した（`c9c16f4`）が、版は両方とも 0.10.0 のままで公開もしていない（公開リポジトリは `v0.10.0`）。ユーザーの裁定は「(a) 0.11.0」「. (a) 2. (a) 3. (a) 4. (a) 端と禁止事項: 全部おすすめ approve」（1: fcitx5-sekka も 0.11.0 にそろえる、2: 下限 `>=0.11.0`、3: metainfo の日付は land した日、4: 公開は ship と merge の後に手で）。

版の記述は `libsekka/Cargo.toml:3`（`version = "0.10.0"`）・`libsekka/Cargo.lock:666-667`（`name = "sekka"` の次の行 `version = "0.10.0"`）・`fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`）・`:28`（`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`、`fcitx5-sekka/bin/sekka_version.sh` が読む）・`:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`）・metainfo の `<releases>`（先頭は `    <release version="0.10.0" date="2026-11-29"/>`、最後は `    <release version="0.1.0" date="2026-09-26"/>`）だけで、版の文字列を固定するテストは無い（evidence-codebase.md）。M011（`.project/archive/011-version-0-8-0/tasks/T001-version-0-8-0.md`）が同じ形の版上げ。

DOCS-AUDIT #15・#16（stale、ユーザーの裁定「2. #15 fix-doc, #16 fix-doc」）:

- `libsekka/README.md:140` は今 `上記以外のファイルも変換の**挙動**は本家に準拠させているが、コードの移植は行っていない。`
- `libsekka/README.en.md:155` は今 `Other files follow upstream's **behaviour** as well, but no code was ported into them.`
- M014 で tier1 の並べ方を本家と意図して変えた（`libsekka/src/context.rs:2272` の `// tier-1 key order. This departs from upstream sekka: upstream`）ので、「準拠させている」は事実と合わない。

## Approach

- 4ファイルの版の数字だけを書き換える。コード・C ABI・依存の版・fcitx5-sekka の README・`PUBLISHING.md` は触らない（INTENT N1・Scope: out）。
- `libsekka/Cargo.lock` は `sekka` の項の `version` の1行だけを変える。`cargo update` などで依存の版を動かさない（`cargo build --offline` で lock が書き換わる場合も、`sekka` の1行以外の差分を残さない）。
- `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0` は今の行の形のまま数字だけを替える（N2）。
- metainfo は `<releases>` の直後に `    <release version="0.11.0" date="YYYY-MM-DD"/>` を1行足す（既存の行と同じ4つの空白の字下げ）。日付はこの task を land する日。既存の `<release>` 行（0.10.0〜0.1.0）は1文字も変えない（N2）。
- README の2行をそれぞれ次の1行に置き換える（行の位置は変えず、ほかの行は1文字も変えない。移植元の対応表とライセンスの節を消したり弱めたりしない: N7）。
  - `libsekka/README.md:140` → `上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）。`
  - `libsekka/README.en.md:155` → `No code was ported into the other files. Their conversion behaviour takes upstream as a model, but some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0).`
- `fcitx5-sekka/CMakeLists.txt` のリンクの仕方（`PkgConfig::SEKKA`）は変えない。静的リンク・rpath・ライブラリの直書きで `NEEDED` を合わせない（N6）。
- テストの期待値を緩めない。xfail・skip・`#[allow]` を足さない（N3）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない（N4）。
- 公開リポジトリへの push・タグ、origin の `mirror/*` の push、`tools/mirror.sh --push` はしない（N5、公開は ship 後の手作業）。
- `readelf` はロケールで訳語を出す（M011 T001 の Log）。手で確かめるときも `LC_ALL=C` を付ける。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5

## Acceptance criteria

1. SC1: `libsekka/Cargo.toml` の `[package]` が `version = "0.11.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の次の行が `version = "0.11.0"`。cinstall の後 `pkg-config --modversion sekka` が `0.11.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.11.0` の SONAME が `libsekka.so.0.11`（E1: ちょうど `0.11.0`・`libsekka.so.0.11`）。
2. SC2: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)` がある（E2: どれもちょうど `0.11.0`、下限は `>=0.11.0`）。metainfo の `<releases>` の次の行が `<release version="0.11.0" date="YYYY-MM-DD"/>` で、日付は land した日（E3: 先頭、`YYYY-MM-DD`）。0.10.0〜0.1.0 の `<release>` 行は変わらない。
3. SC3: install した `sekka.so` の `NEEDED` に `libsekka.so.0.11` があり、`libsekka.so.0.10` は無い（E4: 古い `.so.0.x` が prefix に残っていても 0.11 に結び付く）。
4. SC4: `libsekka/README.md` に Approach の日本語の1行がちょうどあり、`本家に準拠させている` という文字列が無い。`libsekka/README.en.md` に Approach の英語の1行がちょうどあり、`follow upstream's **behaviour** as well` という文字列が無い（E5: 日英とも例は「0.11.0 からの SymSpell の段の中の候補の並べ方」で同じ）。両 README の行数は変わらない（ほかの行は不変、N7）。
5. SC5: 差分は `files` の6ファイルと、この task ファイルだけ。`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify がすべて通る。

## Verify

```bash
export LC_ALL=C && grep -qxF 'version = "0.11.0"' libsekka/Cargo.toml && grep -A1 -xF 'name = "sekka"' libsekka/Cargo.lock | grep -qxF 'version = "0.11.0"' && grep -qxF 'project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)' fcitx5-sekka/CMakeLists.txt && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.11\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.10.0" date="2026-11-29"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）。' libsekka/README.md && ! grep -qF '本家に準拠させている' libsekka/README.md && grep -qxF 'No code was ported into the other files. Their conversion behaviour takes upstream as a model, but some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0).' libsekka/README.en.md && ! grep -qF "follow upstream's **behaviour** as well" libsekka/README.en.md && test "$(git show HEAD:libsekka/README.md | wc -l)" = "$(wc -l < libsekka/README.md)" && test "$(git show HEAD:libsekka/README.en.md | wc -l)" = "$(wc -l < libsekka/README.en.md)" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export LC_ALL=C CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && test "$(pkg-config --modversion sekka)" = 0.11.0 && readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.11.0" | grep -qF "Library soname: [libsekka.so.0.11]" && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.11]" && ! readelf -d "$SO" | grep -qF "libsekka.so.0.10"' && git diff --quiet -- libsekka/Cargo.lock
```
<!-- README の行数の比較と末尾の git diff は、隔離の再実行（base＋この task の patch をコミットした状態）で HEAD が patch を含む前提。行数は HEAD と作業ツリーで同じであること、Cargo.lock は Verify の cargo build が書き換えていないことを確かめる。差分が `sekka` の1行だけであることはレビューが diff で見る（SC5）。 -->

Heavy: yes

## Log

- 2026-12-03 — created by orchestrator (quick lane)
- 2026-12-03 — build_t001: 版を 0.11.0 に上げた（`libsekka/Cargo.toml:3`、`libsekka/Cargo.lock` の `sekka` の version の1行、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION 0.11.0 ...)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`・`sekka>=0.11.0`）。metainfo の `<releases>` の直後に `    <release version="0.11.0" date="2026-12-03"/>` を1行足した（既存の 0.10.0〜0.1.0 の行は不変）。`libsekka/README.md:140`・`libsekka/README.en.md:155` を Approach の1行ずつに置き換えた（行数不変）。
- 2026-12-03 — build_t001 Verify（主作業ツリー、base c6aa482 ＋未コミットの patch）: 静的な grep・README の行数比較すべて通過、rustc 1.100.1 確認。nix develop 内: tools/tests 60 passed、cargo test 568 passed・1 ignored（ほか 21/14/3/18/1/0 passed、失敗 0）、clippy・fmt 通過、ctest 120/120 passed、E2E 364 passed（8分37秒）、`pkg-config --modversion sekka` = 0.11.0、`libsekka.so.0.11.0` の SONAME `libsekka.so.0.11`、install した `sekka.so` の NEEDED に `libsekka.so.0.11` あり・`libsekka.so.0.10` なし（nix 段まで全通過）。末尾の `git diff --quiet -- libsekka/Cargo.lock` だけが 1 を返した（全体 EXIT=1）。原因は未コミットの版の1行で、`git diff -- libsekka/Cargo.lock` は `sekka` の `version = "0.10.0"` → `"0.11.0"` の1行だけ（cargo build による他の書き換えなし）。M011 と同じ想定どおりの挙動で、隔離の再実行（patch をコミットした状態）では 0 になる。
- 2026-12-03 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking parking_lot v0.11.2
      Checking regex-automata v0.4.14
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tempfile v3.27.0
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.11.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.80s
  ```
