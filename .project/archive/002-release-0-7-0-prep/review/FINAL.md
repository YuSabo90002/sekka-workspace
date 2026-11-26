# Final Review — reused full wave

Reviewed HEAD: 5919263ff3e61a81b07e808e2dd1a92bdc326ebd
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 58f6c7cd867238830a1303bcdec8bd6d956457ea

## Success criteria

### SC1 — `tools/mirror.sh <prefix> --messages <dir>` は、`<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットをそのファイルの内容をメッセージとして再生し、author 名・メール・author date は元のコミットのまま残す。ファイルが無いコミットのメッセージ（件名か本文）に ASCII 以外の文字が1つでもあるとき、またはファイルが空のときは、1つ目のコミットを再生する前に該当コミットの SHA を表示して 0 以外で終了し、`pub/<prefix>` を変えない。ASCII だけのメッセージでファイルが無いコミットは元のメッセージで再生する。`--push` を付けたときだけ push し、`--push` なしで2回続けて実行すると2回目は再生するものが無い。テスト用の一時リポジトリで、この挙動を固定するテストが通る。

- **Verdict**: met
- **Check**: Surface contract Walkthrough 1〜3: (1) T001 と T002 の orchestrator Verify の記録出力で `tools/tests/test_mirror.py ................`（16件）が passed、skip なし、(2) `tools/tests/test_mirror.py` を読んで E1・E2・E3・E4・E5・`--push` なしで remote 不変・author 保持の assert を確認、(3) `tools/mirror.sh:4-7`・`:29` の usage と `PUBLISHING.md` の「2回目以降」の `tools/mirror.sh <name> [--messages <dir>] [--push]` を突き合わせる。
- **Observed**: empty — `test_E5_…` の2回目と `test_サブツリーに触れないコミットは対象外` が `nothing new to replay` を出して 0 で終わり `pub/libsekka` 不変。loading — 該当なし（同期実行）。error — 非 ASCII・空ファイル・ディレクトリ無しで非0、該当 SHA が stderr に出て `pub/libsekka`・`mirror/libsekka`・bare remote の master が不変。success — 指定ファイルのメッセージ（無ければ ASCII の元メッセージ）で再生され、`%an`・`%ae`・`%aI` が元コミットと一致、`--push` 付きのときだけ bare remote の master と `mirror/libsekka` が進む。usage 行と PUBLISHING.md の引数形は一致（PUBLISHING は `<prefix>` を `<name>` と書く）。
- **Reference**: .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1 の証拠のとおり、`tools/mirror.sh:83-128` が指定ファイルのメッセージで再生し author 名・メール・日付を元のまま残す。不正なコミットは1本目の再生前に全 SHA を出して exit 1、`pub/<prefix>` 不変。`--push` のときだけ push。held-out E1（`test_E1_件名に非ASCIIがありファイルが無ければ止める`・`test_E1_本文だけに非ASCIIがあっても止める`・`test_E1_messages無しでも非ASCIIなら止める`）、E2（`test_E2_メッセージファイルが空なら止める[空]`・`[空白だけ]`）、E4（`test_E4_ASCIIだけでファイルが無いコミットは元のメッセージで再生`・`test_E4_messages無しでもASCIIなら元のまま再生`）、E5（`test_E5_pushなしで2回続けて実行すると2回目は再生するものなし`）はすべて記録された Verify 出力で passed（`test_mirror.py` 16件・skip なし）。criterion E3 は `test_E3_途中のコミットで止まるとき1本も再生しない` と `tools/mirror.sh:83-110`（再生ループの前に判定）で満たす。N1（criterion SC1）は `test_pushなしではremoteもタグも動かない`・`test_止まったときはpushもしない`・`test_E1_messages無しでも非ASCIIなら止める` で守られる。
- **Finding**: none
- **Fix direction**: none
- **Surface**: tools/mirror.sh（開発者が打つ公開ミラー用コマンド）

### SC2 — ルート CI（`.github/workflows/ci.yml`）の commitlint は、Conventional Commits の11種類（`feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert`、任意のスコープ付き）に加えて、`plan`・`ship`・`integrate` の件名と `T` に数字3桁を続けた件名（`T001: …`）を通し、それ以外（例: `T12: x`、`Plan: x`、`update stuff`）は今までどおり弾く。commitlint と同じ判定をテストで確かめ、`af0ddd7..4dd6b58` の件名がすべて通り、規則に合わない見本がすべて弾かれる。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC2 の証拠のとおり。CI と test が同じ `tools/commitlint.py` を使い（INTENT の Risk を解消）、held-out E6 は `tools/tests/test_commitlint.py` の `test_規則に合わない件名は弾く[T12: x]`・`[T0001: x]`・`[Plan: x]` と `test_規則に合う件名は通る`（11種＋スコープ、`plan`・`ship`・`integrate`、`T000`/`T001`/`T999`）で、記録された Verify 出力の 42件 passed。`af0ddd7..4dd6b58` の非 merge 件名14件がすべて通る（`test_M001の範囲の件名はすべて通る`）。N2（criterion SC2）はジョブが残り、不合格で非0を返すこと（`test_スクリプトは不合格の件名を出して0以外で終わる`）で守られる。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — 版の5か所が 0.7.0 にそろう: `libsekka/Cargo.toml` と `libsekka/Cargo.lock` の sekka、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION 0.7.0 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の先頭に追記した `<release version="0.7.0" date="…"/>`（日付は版を上げるコミットの日付）。`git grep 0.6.0` が、metainfo の過去の release 行以外で `libsekka/`・`fcitx5-sekka/` に0件。

- **Verdict**: met
- **Check**: none
- **Observed**: T002/AC1 の証拠のとおり5か所が 0.7.0、metainfo 先頭の release は `0.7.0` で日付 2026-11-26 = 版上げコミット `faffdd0` の author date、`git grep 0.6.0` は metainfo の過去の release 行だけ。judgment N3: `git show faffdd0` の product 差分は版文字列3行、Cargo.lock の sekka の版1行、metainfo の release 1行の追加だけで、挙動・C ABI・他の依存の変更は無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — 文書が裁定どおりに直っている: `PUBLISHING.md` が「モノレポのメッセージは日本語、公開には `--messages` で英語メッセージを渡す」手順と、公開の順序（libsekka を push して `v<版>` タグ → fcitx5-sekka を push して `v<版>` タグ）を書いている／`CLAUDE.md` が GSD Path の件名の例外を書き、検証コマンドの参照を計画の無い期間でも辿れる書き方にしている／憲章が、C ABI の検証を `capi.rs` の単体テストと GoogleTest で行うこと、`-DENABLE_TEST=ON`、clang-format・clang-tidy を手元確認とすること、`gsd-path/M###` から PR で `master` に取り込むこと、Conventional Commits の GSD Path の例外を記している。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC3 の証拠のとおり、`PUBLISHING.md`（`--messages` で英語メッセージを渡す手順、libsekka push → `v<版>` → fcitx5-sekka push → `v<版>` の順序）、`CLAUDE.md`（GSD Path 件名の例外、archive の PLAN.md を辿れる参照）、`.specify/memory/constitution.md`（`capi.rs` 単体テストと GoogleTest による C ABI 検証、`-DENABLE_TEST=ON`、clang-format・clang-tidy は手元確認、`gsd-path/M###` から PR で `master`、Conventional Commits の GSD Path 例外、版 6.0.0）がすべて記載されている。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none

### SC5 — project Verify（cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest、SC1・SC2 のテストを含む）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: T002 の landing `faffdd0` で project Verify を含む orchestrator Verify が exit 0（tools/tests 58 passed＝SC1・SC2 のテストを含む、cargo test 517 passed / 1 ignored、clippy・fmt 通過、ctest 85/85、e2e 241 passed / 1 xfailed）。レビュー対象 HEAD `58f6c7c` は `faffdd0` に `.project/build/verify-ledger.jsonl` の1行を足しただけで product は同一。judgment N5: `844fd82..58f6c7c` の `.project` 以外の差分で既存のテストファイルは変更されておらず（`tools/tests/` は新規2ファイルのみ）、xfail・skip・ignore の追加も無い（唯一の一致は `tools/commitlint.py` の docstring の “skipped”）。1 xfailed・1 ignored は M001 時点（INTENT Current state）からの既存。
- **Reference**: .project/review/wave-1.cycle1.md — SC5
- **Finding**: none
- **Fix direction**: none
