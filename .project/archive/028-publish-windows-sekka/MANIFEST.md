# Archive — 028-publish-windows-sekka

Milestone: publish-windows-sekka
Shipped: 2026-12-12
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 6 done / 6 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 公開リポジトリ `windows-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ節の並びと同じ表）で、入れ方（リリースのページから setup.exe を取り `SHA256SUMS` で確かめる手順を含む）・消し方・打鍵表と操作表・設定・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意が書かれている。 | met | windows-sekka/README.md:12,56,67,76,84,210,230; windows-sekka/README.en.md:14,67,79,90,98,243,266; tools/tests/test_windows_readme.py; .project/review/wave-2.cycle1.md (T003); .project/review/wave-3.cycle1.md (T006/AC1) |
| 公開 `windows-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った setup.exe と `SHA256SUMS` があり、作者が Win11 x64 の仮想環境で（M027 で入れた版をインストールされているアプリの一覧から削除した後に）リリースのページから setup.exe を取り、`SHA256SUMS` の値と一致することを確かめ、SmartScreen の警告が出たら README の手順で越えて入れると、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。警告が出なかったときは「出なかった」と記録する。作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否・リリースの URL）を残す。 | met | windows-sekka/docs/manual-check.md:883-916,1051-1066; windows-sekka/installer/sekka.iss:49,68,69; windows-sekka/.github/workflows/release.yml:181-189; .project/tasks/T006-initial-publication-record.md |
| 公開 `windows-sekka` の CI（`master` への push とタグの push で動く）が、モノレポの `[patch]` なしで公開 libsekka の `v0.14.0` への git 依存だけで、`sekka` の lock の項だけを解き直した（`cargo update --workspace`。C3）後に `--locked` で fmt・clippy・build（x64 のサーバ・TIP・設定 exe、x86 の TIP）・test を通して緑。 | met | windows-sekka/.github/workflows/ci.yml; tools/tests/test_windows_public_workflows.py; .project/review/wave-1.cycle1.md (T002); .project/review/wave-3.cycle1.md (T006/AC3) |
| 公開 libsekka に `v0.14.0` のタグがあり、その `capi.rs` がこの program で足した C ABI の関数（windows-sekka が呼ぶ `sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key` など）を含み、公開 libsekka の release が緑。`tools/bump_version.py` の windows-sekka の枝と `tools/tests/` の windows-sekka の検査（`mirror.sh` の prefix、公開側の ci・release の形、README の節）があって緑。 | met | tools/bump_version.py; tools/mirror.sh:57; tools/tests/test_bump_version.py; tools/tests/test_windows_publish.py; .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl |
| ルート CI の Windows のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。 | met | .project/review/final-gap-1.md; .project/review/wave-2.cycle1.md (CI evidence paragraph) |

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
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-publish-tools-and-libsekka-tag.md
- tasks/T002-public-ci-and-release.md
- tasks/T003-windows-sekka-readme.md
- tasks/T004-publishing-constitution-claude.md
- tasks/T005-manual-check-m028-release.md
- tasks/T006-initial-publication-record.md

## Notes

- none
