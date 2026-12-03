# Archive — 017-version-0-12-0

Milestone: version-0-12-0
Shipped: 2026-12-04
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| libsekka の版が 0.12.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.0` があってその SONAME が `libsekka.so.0.12` である。 | met | .project/review/wave-1.cycle1.md — SC1 |
| fcitx5-sekka の版の4か所が 0.12.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0";`。`bin/check_libsekka_tag.sh` が実際のツリーで終了コード 0 を返す。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.12.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.11.0〜0.1.0）は1文字も変わらない。 | met | .project/review/wave-1.cycle1.md — SC2 |
| 0.12.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` があり、`libsekka.so.0.11` は無い。flake のビルド（`nix build ./libsekka` と `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`）の出力にも `lib/libsekka.so.0.12` があり、`sekka.so` の `NEEDED` が `libsekka.so.0.12` である。 | met | .project/review/wave-1.cycle1.md — SC3 |
| SONAME の記述が `libsekka.so.0.12` になる: `libsekka/README.md:66` と `libsekka/README.en.md:77` の `lib/libsekka.so.0.11`、`fcitx5-sekka/packaging/nfpm.yaml:14` のコメント、`.github/ci/packages.sh:15` のコメントと `:145` の `grep -q "libsekka.so.0.11 => /"`。直した後、版上げで変える行の外のこれらのファイルの行は変わらず、`libsekka/README.md:242`・`README.en.md:260` の「0.11.0 から」の経緯の文と `PUBLISHING.md:96` の「`v0.11.0` には flake が無い」は残る。 | met | .project/review/wave-1.cycle1.md — SC4 |
| 差分は SC1〜SC4 の9ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・metainfo・`fcitx5-sekka/packaging/nfpm.yaml`・`.github/ci/packages.sh`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。`fcitx5-sekka/flake.lock` は作らない。project Verify（M016 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC5 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-version-0-12-0.md

## Notes

- none
