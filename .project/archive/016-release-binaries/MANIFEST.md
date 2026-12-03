# Archive — 016-release-binaries

Milestone: release-binaries
Shipped: 2026-12-04
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 7 done / 7 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 公開 libsekka のツリー（モノレポの `libsekka/`）に `flake.nix` と `flake.lock` があり、`packages.x86_64-linux.default` が libsekka を出す。モノレポの根で `nix build ./libsekka` が通り、結果に `lib/libsekka.so.0.11`（SONAME）・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` が `0.11.0`）・C ヘッダ・`bin/sekka-dict-tool` がある。 | met | libsekka/flake.nix、libsekka/flake.lock、libsekka/Cargo.toml:3、.project/review/wave-1.cycle1.md（T001）、.project/review/final-gap-1.md |
| 公開 fcitx5-sekka のツリー（モノレポの `fcitx5-sekka/`）に `flake.nix` と `flake.lock` があり、入力 `libsekka` は公開 libsekka の flake（`github:YuSabo90002/libsekka`、タグで固定）。`packages.x86_64-linux.default` が fcitx5 のアドオン（`sekka.so`、addon・inputmethod の `sekka.conf`）と、SKK-JISYO.L（今の `FetchSkkJisyo.cmake` と同じ固定コミット・SHA256）から生成した `share/fcitx5/sekka/master-dict.db`（0444）を出す。モノレポの根で `nix build ./fcitx5-sekka --override-input libsekka path:./libsekka` がネットワークを固定ハッシュの取得以外に使わずに通る。 | met | fcitx5-sekka/flake.nix:7-10・32-36・80・93-101、fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30-32、tools/tests/test_fcitx5_sekka_flake.py、INTENT.md Corrections C5・C6、.project/review/wave-1.cycle1.md（T002/AC1〜AC8）、.project/review/final-gap-1.md、.project/review/final-gap-2.md |
| SC2 で build したパッケージだけを使った隔離 fcitx5（`e2e/conftest.py` の隔離ハーネス）で、Sekka を選んで `Kanji` + Ctrl-J を打つと 漢字 がプリエディットに出て、続けて Enter で確定する。辞書は SC2 のパッケージに入っているものが使われ、手で置いた辞書や `.sekka-prefix` の辞書は使われない。 | met | e2e/test_nix_package.py:52-109、e2e/conftest.py（`nix_packages`・`nix_package_launcher`・`assert_nix_package_env`）、fcitx5-sekka/flake.nix（`fcitx5-with-sekka`）、.project/review/wave-2.cycle1.md（T004）、.project/review/final-gap-1.md |
| 公開2リポジトリの CI に、`master` への push と `v*` のタグの push で `nix build` を行い、結果を Cachix の公開キャッシュ `sekka` へ push するジョブがある（`cachix/cachix-action`、`authToken` は secret `CACHIX_AUTH_TOKEN`）。fork からの PR では push しない。 | met | libsekka/.github/workflows/nix.yml:1-45、fcitx5-sekka/.github/workflows/nix.yml:6-41、tools/tests/test_public_workflows.py、.project/review/wave-3.cycle1.md（T005/AC1・AC4）、.project/review/final-gap-2.md |
| 公開2リポジトリの CI に、`v*` のタグの push で GitHub Release を作り、decide で決めた成果物を添付するジョブがある。同じタグで再実行しても Release や添付が重複しない。 | met | fcitx5-sekka/.github/workflows/release.yml:1-100、libsekka/.github/workflows/release.yml、.project/research/SYNTHESIS.md:94-103、.project/tasks/T003-distro-packages.md（Log）、.project/review/wave-3.cycle1.md（T005/AC2・AC3、Intent coverage SC5）、.project/review/final-gap-2.md |
| Debian 系・Red Hat 系について、research が示した「fcitx5 5.1.13 以降を持つディストリの版」と配り方の比較から decide が範囲を決め、決めた範囲の成果物（例: .deb・.rpm、リポジトリ、tarball のどれか）を SC5 のジョブが作る。決めた範囲が空のときは、README に対応しない理由（fcitx5 の版など）と手でビルドする手順を書く。 | met | .project/research/SYNTHESIS.md:94-110、INTENT.md Corrections C7、fcitx5-sekka/.github/release-notes.md、libsekka/.github/release-notes.md、fcitx5-sekka/.github/workflows/release.yml:41、.project/tasks/T003-distro-packages.md（Log）、.project/review/final-gap-2.md |
| 公開2リポジトリの README（日英）のインストールの節に、Nix flake での入れ方（`nix profile install`・`nix build`）、NixOS で `i18n.inputMethod.fcitx5.addons` に入れる設定例、Cachix の使い方（`cachix use sekka`、または `substituters` と `trusted-public-keys`）、SC6 で決めた Debian 系・Red Hat 系の入れ方（または対応しない理由）、GitHub Release の成果物の説明がある。日英は同じ内容。 | met | fcitx5-sekka/README.md（## インストール〜## 依存）、fcitx5-sekka/README.en.md:231-366、libsekka/README.md:56-157、libsekka/README.en.md:67-171、tools/tests/test_readme_install.py、PUBLISHING.md:74-156、.project/review/wave-3.cycle1.md（T006） |
| 既存の挙動と検証を変えない: 版は 0.11.0 のまま、`libsekka/src/`・`fcitx5-sekka/src/`・C ABI は変わらない。モノレポの開発環境（`nix develop`）と M015 の Project verify（tools/tests・cargo・cmake・ctest・E2E）が通り、既存のテストの期待値は変わらない。公開2リポジトリの既存の CI ジョブ（archlinux コンテナのビルドとテスト）は残る。 | met | .project/build/verify-ledger.jsonl（commit 454de72950f4c967c97a986fb16bc3d4c78a6564）、.project/review/final-gap-1.md、.project/review/final-gap-3.md、.project/review/wave-2.cycle1.md（T004/AC6）、libsekka/Cargo.toml:3、fcitx5-sekka/CMakeLists.txt:2 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/RESEARCH.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- research/evidence-domain.md
- research/evidence-pitfalls.md
- research/evidence-similar.md
- research/evidence-stack.md
- review/FINAL.md
- review/final-gap-1.md
- review/final-gap-2.md
- review/final-gap-3.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-libsekka-flake.md
- tasks/T002-fcitx5-sekka-flake.md
- tasks/T003-distro-packages.md
- tasks/T004-nix-package-e2e.md
- tasks/T005-public-ci-workflows.md
- tasks/T006-readme-install-publishing.md
- tasks/T007-fetch-skkjisyo-hash.md

## Notes

- none
