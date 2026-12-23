# Archive — 032-ibus-packaging-and-publish

Milestone: ibus-packaging-and-publish
Shipped: 2026-12-24
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 8 done / 8 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ 節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の 入れ方）・入力ソースへの足し方・消し方・使い方の文書（`docs/usage.md` と `docs/usage.en.md`）への案内・ライセンス （GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。 | met | https://github.com/YuSabo90002/ibus-sekka（master 0fc52ef17d4292c009b439476dd8c0f364100322）、ibus-sekka/README.md、ibus-sekka/README.en.md、ibus-sekka/docs/usage.md、ibus-sekka/docs/usage.en.md、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・ 45）と `SHA256SUMS` がある。公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで 公開 libsekka のタグへの git 依存だけで、fmt・clippy・build・test とパッケージの作成を通して緑。 | met | https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0、https://github.com/YuSabo90002/ibus-sekka/actions/runs/51097983600、https://github.com/YuSabo90002/ibus-sekka/actions/runs/51096407120、ibus-sekka/.github/workflows/release.yml、ibus-sekka/.github/workflows/ci.yml、tools/tests/test_ibus_public_workflows.py:168-408、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka が出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。 | met | ibus-sekka/docs/manual-check.md（「M032 の確かめ」と「M032 の記録」）、https://github.com/YuSabo90002/sekka-workspace/pull/67#issuecomment-7997986780、https://github.com/YuSabo90002/ibus-sekka/actions/runs/51097983600、ibus-sekka/packaging/check-installed.sh、ibus-sekka/packaging/nfpm.yaml、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| NixOS で ibus-sekka の flake のパッケージを `i18n.inputMethod.ibus.engines` に足すと、Sekka を選べる: ルート CI の nix ジョブが、サブツリーだけの木から ibus-sekka の flake を作り、それを `i18n.inputMethod.ibus.engines` に足した NixOS の構成を作る。手確認の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）は公開の flake のパッケージで 入れる形に変わる。 | met | https://github.com/YuSabo90002/sekka-workspace/actions/runs/51369968664、.github/workflows/ci.yml:147-170、ibus-sekka/flake.nix、flake.nix、nix/ibus-sekka-engines-check.nix、nix/ibus-sekka-manual-check-vm.nix:18-22、tools/tests/test_ibus_flake.py:236-262、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| エンジンが SIGTERM を受けて終わるとき、ユーザー辞書を保存する: 隔離した ibus-daemon の E2E で、語を登録した後に エンジンを SIGTERM で止めて起動し直すと、登録した語が次の変換の第1候補になる。 | met | ibus-sekka/src/shutdown.rs:63-101、ibus-sekka/src/main.rs:206-253、ibus-sekka/src/sekka_ffi.rs の `Dictionaries::close`、e2e-ibus/test_sigterm_save.py、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを 書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。 | met | tools/mirror.sh:57、tools/bump_version.py、PUBLISHING.md:37-54,129-202,296-340,423-426、tools/tests/test_bump_version.py:681-845、tools/tests/test_mirror.py:328、.project/build/verify-ledger.jsonl（commit e860c32 の行） |
| ルート CI のジョブ（ibus-sekka・e2e-ibus・nix を含む）がすべて緑のまま。 | met | https://github.com/YuSabo90002/sekka-workspace/actions/runs/51369968664 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- plan/build-recovery-4224c2575912e290decc02948e593a0e1618d0e4/review/wave-1.cycle1.md
- plan/build-recovery-4224c2575912e290decc02948e593a0e1618d0e4/review/wave-2.cycle1.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-publish-tools-and-libsekka-0-19-1.md
- tasks/T002-engine-sigterm-save.md
- tasks/T003-mirror-build-and-packages.md
- tasks/T004-public-flake-and-nixos.md
- tasks/T005-public-ci-release-nix.md
- tasks/T006-readme-and-usage-ja-en.md
- tasks/T007-publishing-and-ubuntu-manual-check.md
- tasks/T008-initial-publication-and-manual-check-record.md

## Notes

- none
