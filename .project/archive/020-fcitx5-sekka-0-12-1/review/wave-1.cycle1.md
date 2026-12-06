# Review — wave 1, cycle 1

Reviewed HEAD: ac0cd307e64ea41925ecabb1f1d20fcff4f6c0a2
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: reconstructed product（verify sidecar `gsd-path-verify/wave-1-cycle-1`、HEAD `ac0cd307e64ea41925ecabb1f1d20fcff4f6c0a2`）。landing commit の親 `ac0cd30^` = `e562dcc3893c9fd75b39f5100f2d309018633be0` = task の `base` を `git rev-parse` で確かめた。task の証拠は task Log の `orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0`。task Verify と project Verify は再実行していない。

## T001 — fcitx5-sekka の版を 0.12.1 にし、flake.lock を公開 libsekka v0.12.1 で作り直す: pass

- ✅ T001/AC1 — `git show ac0cd30` で `fcitx5-sekka/CMakeLists.txt:2` が `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`、`:28` が `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`、`:29` が `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix:7` が `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";`（数字だけの変更）。sidecar の `fcitx5-sekka` で `./bin/sekka_version.sh` → `0.12.1`、`./bin/check_libsekka_tag.sh` → rc=0。metainfo `:16` `<releases>` の次の `:17` が `    <release version="0.12.1" date="2026-12-06"/>`（land した commit の日付 2026-12-06 と一致）、`git diff --numstat d183493 HEAD` は `1	0`（1行追加だけ、既存行不変）。recorded Verify の同じ grep 連鎖も exit 0。
- ✅ T001/AC2 — sidecar で python により HEAD と `d183493` の `fcitx5-sekka/flake.lock` を比べ、`nodes.libsekka.original.ref` = `v0.12.1`、`locked.rev` = `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`、libsekka の `lastModified`・`narHash`・`rev`・`ref` を除くと全体が一致（`other-equal True`）。diff も libsekka 節の4行だけ。lock のとおりの `nix build ./fcitx5-sekka --no-link`、閉包の `libsekka-0.12.1`、`sekka.so` の `NEEDED` の `libsekka.so.0.12` は recorded Verify（exit 0、`&&` 連鎖の `nix path-info -r … | grep -q -- '-libsekka-0\.12\.1$'` と `readelf -d "$F/lib/fcitx5/sekka.so" | grep -qF "Shared library: [libsekka.so.0.12]"`）が証拠。
- ✅ T001/AC3 — recorded Verify（exit 0）の連鎖が `cargo cinstall` → `pkg-config --modversion sekka` = `0.12.1` → cmake・build・install・ctest → install した `sekka.so` の `NEEDED` に `libsekka.so.0.12`、および `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` を含み、すべて通った。出力 tail に `Compiling sekka v0.12.1` と cinstall の install 行がある。
- ✅ T001/AC4 — `git diff --name-only d183493f727b272691882cd4575551a8cc6feb29 HEAD` は `.project/` 以外では `fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.lock`・`fcitx5-sekka/flake.nix`・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の4つだけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/` は変化なし。project Verify は ship で走る（本レビューの対象外）。
- ✅ 変更パスの範囲 — landing commit の変更は task の `files` の4つと task file だけ。task file の変化は orchestrator が持つ `status`・`agent`・`base` と Log の追記だけで、契約本文の変更はない。

Warnings (non-blocking):
- recorded Verify の output tail は cinstall の行で終わり、ctest の `120/120` 行は tail に出ていない（stdout と stderr の取り込み順の都合とみられる）。`&&` 連鎖全体の exit 0 が ctest の通過を示すので判定は変えない。

## Intent coverage

### SC1 — fcitx5-sekka の版が 0.12.1 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";` がある（行の形は変えず数字だけ）。`fcitx5-sekka` の根で `./bin/sekka_version.sh` が `0.12.1` を出し、`./bin/check_libsekka_tag.sh` が終了コード 0。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.12.1" date="YYYY-MM-DD"/>` で、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.12.0〜0.1.0）は1文字も変わらない。: pass
- ✅ T001/AC1 の証拠のとおり。diff は4行とも数字だけの変更（E1: 0.12.0 の残りなし、下限 `>=0.12.1`、タグ `v0.12.1`）。metainfo の新しい行は `<releases>` の直後で日付 `2026-12-06` は landing commit `ac0cd30` の日付と一致、numstat `1	0`（E2）。`sekka_version.sh` → `0.12.1`、`check_libsekka_tag.sh` → rc=0 を sidecar で確認。

### SC2 — `fcitx5-sekka/flake.lock` が libsekka `v0.12.1` を固定する: `nodes.libsekka.original.ref` が `v0.12.1`、`nodes.libsekka.locked.rev` が `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。lock は `nix flake lock` で作り（手で書かない）、base からの変化は `libsekka` の節（`lastModified`・`narHash`・`rev`・`ref`）だけで、ほかの節（nixpkgs など）は変わらない。lock のとおりの `nix build ./fcitx5-sekka --no-link`（`--override-input` なし）が成功し、その出力の `lib/fcitx5/sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。: pass
- ✅ sidecar の python 比較で ref `v0.12.1`・rev `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`、ほかは同一（E3・E4）。`narHash`・`lastModified` が実在の値に変わっており、Log に `nix flake lock ./fcitx5-sekka` で作った記録がある。lock のとおりの build と `NEEDED` は recorded Verify（exit 0）が証拠。
- ✅ N1（judgment）: task Log・commit・diff に公開リモートへの push・`--push`・`gh release`・`mirror/*` の push・トークンの値は無い（`git grep` で該当は Approach の禁止文と Log の「push・タグ・gh release はしていない」だけ）。`git ls-remote fcitx5-sekka-public 'refs/tags/v0.12*'` は `v0.12.0`＝`7e15d6e` だけ（公開済みタグ不変、`v0.12.1` は未作成）、`git ls-remote origin 'refs/heads/mirror/*'` は0件。

### SC3 — 0.12.1 の libsekka（モノレポの `libsekka/`）を cinstall した開発環境で、fcitx5-sekka の cmake（`sekka>=0.12.1` を満たす）・ビルド・install・ctest が通る。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` も成功する。: pass
- ✅ T001/AC3 の証拠のとおり（recorded Verify exit 0、`pkg-config --modversion sekka` = `0.12.1` の確認を含む連鎖）。

### SC4 — 差分は `fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・`fcitx5-sekka/flake.lock`・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` と `.project/` だけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・README・`PUBLISHING.md` は変わらない。project Verify（M019 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ `git diff --name-only d183493f727b272691882cd4575551a8cc6feb29 HEAD` は上の4ファイルと `.project/` だけ（README・`PUBLISHING.md`・`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/` は含まれない、N2 も満たす）。PLAN.md の Project verify は M019 と同じコマンドで、ship の `prepare-final` が HEAD で走らせる（本レビューでは未実行、その節の判定は ship の記録に委ねる）。
- ✅ N3（judgment）: この wave の Verify・diff に `dbus-run-session`・`~/.config/fcitx5` への書き込みは無く、E2E は走らせていない（task Verify は E2E を含まない）。E2E は ship の project Verify の `(cd e2e && pytest …)` だけで、`e2e/conftest.py` の隔離ハーネスを通る。`e2e/` は本 milestone で変わっていない。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: recorded Verify の tail に ctest の行が出ていない（exit 0 で通過は示されている）。SC4 の project Verify は ship で走る。
