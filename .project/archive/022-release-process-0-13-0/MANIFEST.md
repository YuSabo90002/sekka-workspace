# Archive — 022-release-process-0-13-0

Milestone: release-process-0-13-0
Shipped: 2026-12-08
Final verdict: all criteria met; project verify passed
Waves: 2  Tasks: 3 done / 3 total  Review cycles used: 2/2
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| libsekka の版が 0.13.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.13.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.13.0"`（`Cargo.lock` の変化はこの1行だけ）。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.13.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.13.0` があってその SONAME が `libsekka.so.0.13`。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` がある。SONAME を書いている箇所（`libsekka/README.md`・`libsekka/README.en.md` のインストールされるファイルの列挙、`.github/ci/packages.sh` の注記と `ldd` の確認、`fcitx5-sekka/packaging/nfpm.yaml` の注記）がすべて `libsekka.so.0.13` になり、`libsekka.so.0.12` は monorepo（`.planning/`・`specs/`・`.project/` を除く）に残らない。 | met | libsekka/Cargo.toml:3、libsekka/README.md:66、libsekka/README.en.md:77、.github/ci/packages.sh:15・:158、fcitx5-sekka/packaging/nfpm.yaml:16、.project/build/verify-ledger.jsonl（de20fd3・8372c14） |
| fcitx5-sekka の版が 0.13.0 になり、依存する libsekka も 0.13.0 になる: `fcitx5-sekka/CMakeLists.txt` に `project(fcitx5-sekka VERSION 0.13.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.13.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.13.0)`、`fcitx5-sekka/flake.nix` に `    libsekka.url = "github:YuSabo90002/libsekka/v0.13.0";`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の次の行が `    <release version="0.13.0" date="YYYY-MM-DD"/>`（日付は版上げの task が bound branch に land した日。既存の `<release>` 行は1文字も変わらない）。`fcitx5-sekka/flake.lock` は削除されている。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0（lock が無いので `flake.nix` と版だけを照らす）。0.13.0 の libsekka を cinstall した開発環境で fcitx5-sekka の cmake・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.13` がある。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` が lock 無しで成功する。 | met | fcitx5-sekka/CMakeLists.txt:2・:28・:29、fcitx5-sekka/flake.nix:7、fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:16-17、.project/build/verify-ledger.jsonl（de20fd3・8372c14） |
| fcitx5-sekka の .deb・.rpm の libsekka への依存に上限が付く: `GITHUB_ACTION_BUILD_SEKKA_VERSION` が `0.13.0` のとき、.deb は `libsekka (>= 0.13.0)` と `libsekka (<< 0.14)`、.rpm は `libsekka >= 0.13.0` と `libsekka < 0.14` に依存する。上限は `GITHUB_ACTION_BUILD_SEKKA_VERSION` から `fcitx5-sekka/packaging/build-packages.sh` が計算し、`CMakeLists.txt` に版の行を増やさない。計算は、メジャーが 0 のときは次のマイナー（`0.13.0`→`0.14`、`0.9.3`→`0.10`）、メジャーが 1 以上のときは次のメジャー（`1.2.0`→`2`）。この計算と `nfpm.yaml` の依存の行は `tools/tests` のテストで確かめる（コンテナでのパッケージのビルドは project Verify に入れない）。 | met | fcitx5-sekka/packaging/nfpm.yaml:39-40・:63-64、fcitx5-sekka/packaging/build-packages.sh:207-208、tools/tests/test_package_deps.py、.project/build/verify-ledger.jsonl（8372c14） |
| 版上げのコマンドが `tools/` にあり、開発者は1回の実行で1つのサブツリーの版の書き換えを済ませられる: libsekka の版を指定すると SC1 の箇所（Cargo.toml・Cargo.lock の `sekka` の1行・マイナー以上が変わったときの SONAME の箇所）を書き換える。fcitx5-sekka の版を指定すると project の版と metainfo の新しい `<release>` 行（日付は引数か今日）を書き換え、依存する libsekka の版を指定すると `GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限・`flake.nix` のタグを書き換えて `fcitx5-sekka/flake.lock` を消す。書き換えた（消した）ファイルの一覧を出して終了コード 0 で終わる。`X.Y.Z` の形でない版・今と同じかより古い版は、何も書き換えずに理由を出して 0 以外で終わる。コミット・push・タグはしない。SC1・SC2 の版上げは、このコマンドの出力そのもので作る（手で直した差分を混ぜない）。コマンドの振る舞いは `tools/tests` のテスト（tmp に写した木で実行）で確かめる。 | met | tools/bump_version.py、tools/tests/test_bump_version.py（E10: test_e10_libsekka_dependency_only・test_e10_own_version_only、N1: test_command_does_not_commit_push_tag_or_call_gh）、.project/plan/PLAN.md `## Surface contract`、.project/build/verify-ledger.jsonl（de20fd3・8372c14） |
| 文書が新しい運用を書く: `PUBLISHING.md` に (i) 利用者（fcitx5-sekka、将来の Windows 版）は自分の版を持ち、libsekka には `GITHUB_ACTION_BUILD_SEKKA_VERSION`（下限・flake のタグ・.deb/.rpm の依存の下限）で依存すること、libsekka のマイナー版上げでは SONAME が変わるので fcitx5-sekka も上げて出し直すこと、パッチ版だけなら fcitx5-sekka を出し直さなくてよいこと、(ii) 版上げは SC4 のコマンドで行い、機能の milestone の最後の task で行う（版上げだけの milestone を作らない）こと、(iii) `fcitx5-sekka/flake.lock` は monorepo に置かず、公開の手順 2 と 3 の間で `nix flake lock ./fcitx5-sekka` を走らせ、普通のブランチにコミットして PR を出し、checks の成功を待って merge してから fcitx5-sekka を公開すること（`master` へ直接 push しない）を書く。`CLAUDE.md` のコマンドの節に版上げのコマンドがある。libsekka の README 日英・`libsekka/.github/release-notes.md` と fcitx5-sekka の README 日英・`fcitx5-sekka/.github/release-notes.md` の「同じ版の libsekka／fcitx5-sekka」を前提にした記述は、「fcitx5-sekka が求める版の libsekka（同じマイナー版の中でそれ以上）」に直り、日英は同じ内容。`tools/tests/test_readme_install.py`（`e186de3` の行を同じ順で残すこと、`PUBLISHING.md` のリリースの段の順）は変えずに通る。 | met | PUBLISHING.md:91-129・:150-180、CLAUDE.md:50-54、libsekka/README.md:141-149、libsekka/README.en.md:155-164、fcitx5-sekka/README.md、fcitx5-sekka/README.en.md、libsekka/.github/release-notes.md、fcitx5-sekka/.github/release-notes.md、.project/build/verify-ledger.jsonl（cdf3fc9・8372c14） |
| project Verify（M021 と同じコマンド）がレビュー対象 HEAD ですべて通る。`libsekka/src/`・`fcitx5-sekka/src/`・`fcitx5-sekka/test/`・`e2e/` は変わらない（変換・確定・ヒントなどの振る舞いと C ABI は変わらない）。`fcitx5-sekka/bin/check_libsekka_tag.sh` と既存の `tools/tests` のテストは変えない（新しいテストのファイルを足すのはよい）。 | met | .project/build/verify-ledger.jsonl（8372c14）、.project/review/final-gap-1.md、e2e/conftest.py |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- plan/build-recovery-25b92ea27fef22aab9b697439093d9029069c5cb/review/wave-1.cycle1.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-1.cycle2.md
- review/wave-2.cycle1.md
- review/wave-2.cycle2.md
- tasks/T001-bump-command-and-0-13-0.md
- tasks/T002-docs-release-process.md
- tasks/T003-fix-wave-1-cycle-1.md

## Notes

- none
