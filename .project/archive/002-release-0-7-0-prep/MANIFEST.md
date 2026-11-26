# Archive — 002-release-0-7-0-prep

Milestone: release-0-7-0-prep
Shipped: 2026-11-26
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| `tools/mirror.sh <prefix> --messages <dir>` は、`<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットをそのファイルの内容をメッセージとして再生し、author 名・メール・author date は元のコミットのまま残す。ファイルが無いコミットのメッセージ（件名か本文）に ASCII 以外の文字が1つでもあるとき、またはファイルが空のときは、1つ目のコミットを再生する前に該当コミットの SHA を表示して 0 以外で終了し、`pub/<prefix>` を変えない。ASCII だけのメッセージでファイルが無いコミットは元のメッセージで再生する。`--push` を付けたときだけ push し、`--push` なしで2回続けて実行すると2回目は再生するものが無い。テスト用の一時リポジトリで、この挙動を固定するテストが通る。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1 の証拠のとおり、`tools/mirror.sh:83-128` が指定ファイルのメッセージで再生し author 名・メール・日付を元のまま残す。不正なコミットは1本目の再生前に全 SHA を出して exit 1、`pub/<prefix>` 不変。`--push` のときだけ push。held-out E1（`test_E1_件名に非ASCIIがありファイルが無ければ止める`・`test_E1_本文だけに非ASCIIがあっても止める`・`test_E1_messages無しでも非ASCIIなら止める`）、E2（`test_E2_メッセージファイルが空なら止める[空]`・`[空白だけ]`）、E4（`test_E4_ASCIIだけでファイルが無いコミットは元のメッセージで再生`・`test_E4_messages無しでもASCIIなら元のまま再生`）、E5（`test_E5_pushなしで2回続けて実行すると2回目は再生するものなし`）はすべて記録された Verify 出力で passed（`test_mirror.py` 16件・skip なし）。criterion E3 は `test_E3_途中のコミットで止まるとき1本も再生しない` と `tools/mirror.sh:83-110`（再生ループの前に判定）で満たす。N1（criterion SC1）は `test_pushなしではremoteもタグも動かない`・`test_止まったときはpushもしない`・`test_E1_messages無しでも非ASCIIなら止める` で守られる。 |
| ルート CI（`.github/workflows/ci.yml`）の commitlint は、Conventional Commits の11種類（`feat\|fix\|docs\|style\|refactor\|perf\|test\|build\|ci\|chore\|revert`、任意のスコープ付き）に加えて、`plan`・`ship`・`integrate` の件名と `T` に数字3桁を続けた件名（`T001: …`）を通し、それ以外（例: `T12: x`、`Plan: x`、`update stuff`）は今までどおり弾く。commitlint と同じ判定をテストで確かめ、`af0ddd7..4dd6b58` の件名がすべて通り、規則に合わない見本がすべて弾かれる。 | met | .project/review/wave-1.cycle1.md — SC2 |
| 版の5か所が 0.7.0 にそろう: `libsekka/Cargo.toml` と `libsekka/Cargo.lock` の sekka、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION 0.7.0 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の先頭に追記した `<release version="0.7.0" date="…"/>`（日付は版を上げるコミットの日付）。`git grep 0.6.0` が、metainfo の過去の release 行以外で `libsekka/`・`fcitx5-sekka/` に0件。 | met | .project/review/wave-1.cycle1.md — SC3 |
| 文書が裁定どおりに直っている: `PUBLISHING.md` が「モノレポのメッセージは日本語、公開には `--messages` で英語メッセージを渡す」手順と、公開の順序（libsekka を push して `v<版>` タグ → fcitx5-sekka を push して `v<版>` タグ）を書いている／`CLAUDE.md` が GSD Path の件名の例外を書き、検証コマンドの参照を計画の無い期間でも辿れる書き方にしている／憲章が、C ABI の検証を `capi.rs` の単体テストと GoogleTest で行うこと、`-DENABLE_TEST=ON`、clang-format・clang-tidy を手元確認とすること、`gsd-path/M###` から PR で `master` に取り込むこと、Conventional Commits の GSD Path の例外を記している。 | met | .project/review/wave-1.cycle1.md — SC4 |
| project Verify（cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest、SC1・SC2 のテストを含む）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC5 |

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
- tasks/T001-publish-tooling.md
- tasks/T002-release-0-7-0.md

## Notes

- none
