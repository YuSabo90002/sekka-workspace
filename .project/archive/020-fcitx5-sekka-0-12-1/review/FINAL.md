# Final Review — reused full wave

Reviewed HEAD: 527dcc7d3fafb41932a49c3fee69584f267b713a
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: ac0cd307e64ea41925ecabb1f1d20fcff4f6c0a2

## Success criteria

### SC1 — fcitx5-sekka の版が 0.12.1 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";` がある（行の形は変えず数字だけ）。`fcitx5-sekka` の根で `./bin/sekka_version.sh` が `0.12.1` を出し、`./bin/check_libsekka_tag.sh` が終了コード 0。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.12.1" date="YYYY-MM-DD"/>` で、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.12.0〜0.1.0）は1文字も変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC1 の証拠のとおり。diff は4行とも数字だけの変更（E1: 0.12.0 の残りなし、下限 `>=0.12.1`、タグ `v0.12.1`）。metainfo の新しい行は `<releases>` の直後で日付 `2026-12-06` は landing commit `ac0cd30` の日付と一致、numstat `1	0`（E2）。`sekka_version.sh` → `0.12.1`、`check_libsekka_tag.sh` → rc=0 を sidecar で確認。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — `fcitx5-sekka/flake.lock` が libsekka `v0.12.1` を固定する: `nodes.libsekka.original.ref` が `v0.12.1`、`nodes.libsekka.locked.rev` が `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。lock は `nix flake lock` で作り（手で書かない）、base からの変化は `libsekka` の節（`lastModified`・`narHash`・`rev`・`ref`）だけで、ほかの節（nixpkgs など）は変わらない。lock のとおりの `nix build ./fcitx5-sekka --no-link`（`--override-input` なし）が成功し、その出力の `lib/fcitx5/sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。

- **Verdict**: met
- **Check**: none
- **Observed**: sidecar の python 比較で ref `v0.12.1`・rev `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`、ほかは同一（E3・E4）。`narHash`・`lastModified` が実在の値に変わっており、Log に `nix flake lock ./fcitx5-sekka` で作った記録がある。lock のとおりの build と `NEEDED` は recorded Verify（exit 0）が証拠。 N1（judgment）: task Log・commit・diff に公開リモートへの push・`--push`・`gh release`・`mirror/*` の push・トークンの値は無い（`git grep` で該当は Approach の禁止文と Log の「push・タグ・gh release はしていない」だけ）。`git ls-remote fcitx5-sekka-public 'refs/tags/v0.12*'` は `v0.12.0`＝`7e15d6e` だけ（公開済みタグ不変、`v0.12.1` は未作成）、`git ls-remote origin 'refs/heads/mirror/*'` は0件。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — 0.12.1 の libsekka（モノレポの `libsekka/`）を cinstall した開発環境で、fcitx5-sekka の cmake（`sekka>=0.12.1` を満たす）・ビルド・install・ctest が通る。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` も成功する。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC3 の証拠のとおり（recorded Verify exit 0、`pkg-config --modversion sekka` = `0.12.1` の確認を含む連鎖）。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — 差分は `fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・`fcitx5-sekka/flake.lock`・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` と `.project/` だけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・README・`PUBLISHING.md` は変わらない。project Verify（M019 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: `git diff --name-only d183493f727b272691882cd4575551a8cc6feb29 HEAD` は上の4ファイルと `.project/` だけ（README・`PUBLISHING.md`・`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/` は含まれない、N2 も満たす）。PLAN.md の Project verify は M019 と同じコマンドで、ship の `prepare-final` が HEAD で走らせる（本レビューでは未実行、その節の判定は ship の記録に委ねる）。 N3（judgment）: この wave の Verify・diff に `dbus-run-session`・`~/.config/fcitx5` への書き込みは無く、E2E は走らせていない（task Verify は E2E を含まない）。E2E は ship の project Verify の `(cd e2e && pytest …)` だけで、`e2e/conftest.py` の隔離ハーネスを通る。`e2e/` は本 milestone で変わっていない。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none
