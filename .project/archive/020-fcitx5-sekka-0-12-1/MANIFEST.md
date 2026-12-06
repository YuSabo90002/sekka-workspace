# Archive — 020-fcitx5-sekka-0-12-1

Milestone: fcitx5-sekka-0-12-1
Shipped: 2026-12-06
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 1 done / 1 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| fcitx5-sekka の版が 0.12.1 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.12.1";` がある（行の形は変えず数字だけ）。`fcitx5-sekka` の根で `./bin/sekka_version.sh` が `0.12.1` を出し、`./bin/check_libsekka_tag.sh` が終了コード 0。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.12.1" date="YYYY-MM-DD"/>` で、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.12.0〜0.1.0）は1文字も変わらない。 | met | .project/review/wave-1.cycle1.md — SC1 |
| `fcitx5-sekka/flake.lock` が libsekka `v0.12.1` を固定する: `nodes.libsekka.original.ref` が `v0.12.1`、`nodes.libsekka.locked.rev` が `0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。lock は `nix flake lock` で作り（手で書かない）、base からの変化は `libsekka` の節（`lastModified`・`narHash`・`rev`・`ref`）だけで、ほかの節（nixpkgs など）は変わらない。lock のとおりの `nix build ./fcitx5-sekka --no-link`（`--override-input` なし）が成功し、その出力の `lib/fcitx5/sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。 | met | .project/review/wave-1.cycle1.md — SC2 |
| 0.12.1 の libsekka（モノレポの `libsekka/`）を cinstall した開発環境で、fcitx5-sekka の cmake（`sekka>=0.12.1` を満たす）・ビルド・install・ctest が通る。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` も成功する。 | met | .project/review/wave-1.cycle1.md — SC3 |
| 差分は `fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/flake.nix`・`fcitx5-sekka/flake.lock`・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` と `.project/` だけ。`libsekka/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・README・`PUBLISHING.md` は変わらない。project Verify（M019 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC4 |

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
- tasks/T001-fcitx5-sekka-0-12-1.md

## Notes

- none
