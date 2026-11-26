# Review — wave 1, cycle 1

Reviewed HEAD: 58f6c7cd867238830a1303bcdec8bd6d956457ea
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product（brief の verify sidecar `wave-1-cycle-1` は HEAD 58f6c7c。T001 の landing `bfaf831` の親 = 記録 base `844fd82`、T002 の landing `faffdd0` の親 = 記録 base `b2e2d63`（`bfaf831` を含む）。間の `b2e2d63`・`58f6c7c` は `.project/build/verify-ledger.jsonl` だけを変える）。task Verify・project Verify は再実行せず、各 task Log の orchestrator Verify と `.git/gsd-path/dispatch/gsd-path-M002/T00N/*/verify.json`（どちらも exit_code 0、sidecar で実行）を証拠とした。

## T001 — mirror.sh に公開用メッセージの指定を足し、commitlint を GSD Path の件名に対応させ、公開手順・CLAUDE.md・憲章を直す: pass

- ✅ T001/AC1 — `tools/mirror.sh:28-63` で `<prefix> [--messages <dir>] [--push]` を順不同に解析。`:83-110` で再生対象の全コミットについて先にメッセージを決め、ファイルの無い非 ASCII（`LC_ALL=C tr -d '\000-\177'`、件名・本文の `%B` 全体）と空・空白だけのファイルを全 SHA 列挙して exit 1、`pub/<prefix>`・タグ・push に到達しない。`:112-128` でファイルがあれば `cat`、無ければ元の `%B` を `commit-tree` に渡す。`tools/tests/test_mirror.py` の16件が E1（`:162`・`:171`・`:180`）、E2（`:189` 空／空白だけ）、E3（`:200` 途中に不正があっても1本も再生しない・`pub` とタグ不変）、E4（`:219`・`:227`）、E5（`:234` 2回目は `nothing new to replay`、履歴は3本のまま）、author 名・メール・日付の保持（`:135`、再生側の環境を別 author にして判定）、`--push` なしで bare remote とタグ不変（`:263`）、`--push` ありで進む（`:275`）、停止時は push もしない（`:293`）を別々に assert。orchestrator Verify: `test_mirror.py ................` を含む 58 passed、exit 0。
- ✅ T001/AC2 — `.github/workflows/ci.yml:72-74` の commitlint ジョブは `python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"` だけを呼ぶ（旧 `grep -qE` の判定は削除、ジョブ自体は残る＝N2）。判定は `tools/commitlint.py:37-40` の1つの正規表現（Conventional 11種＋`plan|ship|integrate`、任意の `(scope)`、`T[0-9]{3}`、続けて `: .+`）。`tools/tests/test_commitlint.py` は同じモジュールを import して ACCEPTED 20件・REJECTED 18件（`T12: x`・`T0001: x`・`Plan: x`・`update stuff` ほか）を判定し、`af0ddd7..4dd6b58` の非 merge 14件名すべて合格（`:84`）、スクリプトが範囲で 0 を返す（`:100`）、不合格を出して非0で終わる（`:130`）、ci.yml がこのスクリプトを呼ぶ（`:159`）を確かめる。orchestrator Verify で 42件 passed。
- ✅ T001/AC3 — `PUBLISHING.md`（`--messages` の手順4段、`--push` なしの再実行、公開順序 libsekka→タグ→fcitx5-sekka→タグ→`mirror/*` を origin へ、「公開に出るメッセージは英語」へ直す＝#1・#2）、`CLAUDE.md`（GSD Path 件名の例外＝#4、PLAN.md の参照に archive を足す＝#3）、憲章（`c_tests/` を構成・原則II・品質ゲートから外し `capi.rs` 単体テスト＋GoogleTest へ＝#5、`-DENABLE_TEST=ON`＝#6、clang-format・clang-tidy を手元確認にしゲート表から外す＝#7、`gsd-path/M###` から PR で `master`＝#8、Conventional Commits の例外＝#9）。DOCS-AUDIT User rulings #1〜#9 の Planned = T001 とすべて対応。Verify の grep 群（`--messages`・`tools/commitlint.py`・`ENABLE_TEST=ON`・`GOOGLETEST=on` 無し・`c_tests` 無し・`gsd-path/M`・`T###`）成立、exit 0。
- ✅ T001/IF1 — `tools/tests/` はリポジトリの根から `python3 -m pytest -p no:cacheprovider tools/tests` で走り、T002 の orchestrator Verify（verify.json stdout）で `collected 58 items` / `58 passed` を記録。

判断を求められた点:
- `GIT_AUTHOR_*` が `git log`（パイプライン先頭）にかかり `commit-tree` に届いていなかった既存の不具合の修正（`tools/mirror.sh:119-128`）は、SC1 の「author 名・メール・author date は元のコミットのまま残す」を満たすのに必須で、回帰テスト `test_メッセージファイルの内容で再生しauthorは元のまま` を伴う（憲章 II「バグ修正には回帰テスト」）。SC1 の範囲内。
- 憲章 5.0.0 → 6.0.0: `c_tests/` の MUST と CI の clang ゲートの削除は「原則の削除または互換性のない再定義」に当たり、憲章自身の規則で MAJOR が正しい。Last Amended 2026-11-26。
- `git push <remote> pub/<name>:refs/tags/v<版>` はブランチの指すコミットに軽量タグを直接作る正しい refspec で、ローカルタグ `v0.4.0`〜`v0.6.0` と衝突しない（INTENT の Q2 で整理は scope out）。
- `--no-merges`: GitHub の PR の checkout（`refs/pull/N/merge`）では範囲に合成 merge commit が入るため、除外しないと CI は毎回落ちる。T001 Approach が明示的に指定した挙動。

Warnings (non-blocking):
- `af0ddd7..4dd6b58` には merge commit `4dd6b58`（`Merge pull request #1 …`）自体も含まれ、その件名は述語では不合格（REJECTED に入っている）。commitlint が `--no-merges` で除外するので SC2 の「commitlint と同じ判定」では全件合格で、承認済みの T001 Approach どおり。
- `tools/mirror.sh` は `--messages` なしでも非 ASCII メッセージで止まるようになった（N1 に沿う強化。PUBLISHING.md に記載あり）。

Contract violations (blocking):
- none。変更パスは `files` の8件と自 task ファイル（`status`・`agent`・`base` と Log の追記のみ）。

## T002 — libsekka と fcitx5-sekka の版を 0.7.0 に上げ、project Verify を通す: pass

- ✅ T002/AC1 — `git show faffdd0`: `libsekka/Cargo.toml:3` `0.6.0→0.7.0`、`libsekka/Cargo.lock` の `name = "sekka"` の版だけ `0.7.0`（他の依存は不変）、`fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.7.0 LANGUAGES CXX)`・`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、metainfo `<releases>` 先頭に `<release version="0.7.0" date="2026-11-26"/>` を1行追加（コミット日 2026-11-26 と一致、既存行は残る）。sidecar の HEAD で `git grep -n '0\.6\.0' -- libsekka fcitx5-sekka` は `fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:18` の `<release version="0.6.0" date="2026-10-12"/>` の1行だけ。
- ✅ T002/AC2 — orchestrator Verify（sidecar task-t002-verify、exit_code 0）に project Verify を含む: tools/tests 58 passed、cargo test（460+21+14+3+18+1 = 517 passed、1 ignored）、clippy `-D warnings`・`cargo fmt --check` 通過（`Finished` で終了）、ctest `100% tests passed, 0 tests failed out of 85`、e2e `241 passed, 1 xfailed`。
- ✅ T002/IF1 — base `b2e2d63` は T001 の landing `bfaf831` を含み、Verify 内の `python3 -m pytest -p no:cacheprovider tools/tests` が 58 passed。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none。変更パスは `files` の4件と自 task ファイル（`status`・`agent`・`base` と Log の追記のみ）。

## Intent coverage

### SC1 — `tools/mirror.sh <prefix> --messages <dir>` は、`<dir>/<モノレポのコミットの完全な SHA>.txt` があるコミットをそのファイルの内容をメッセージとして再生し、author 名・メール・author date は元のコミットのまま残す。ファイルが無いコミットのメッセージ（件名か本文）に ASCII 以外の文字が1つでもあるとき、またはファイルが空のときは、1つ目のコミットを再生する前に該当コミットの SHA を表示して 0 以外で終了し、`pub/<prefix>` を変えない。ASCII だけのメッセージでファイルが無いコミットは元のメッセージで再生する。`--push` を付けたときだけ push し、`--push` なしで2回続けて実行すると2回目は再生するものが無い。テスト用の一時リポジトリで、この挙動を固定するテストが通る。: pass
- ✅ T001/AC1 の証拠のとおり、`tools/mirror.sh:83-128` が指定ファイルのメッセージで再生し author 名・メール・日付を元のまま残す。不正なコミットは1本目の再生前に全 SHA を出して exit 1、`pub/<prefix>` 不変。`--push` のときだけ push。held-out E1（`test_E1_件名に非ASCIIがありファイルが無ければ止める`・`test_E1_本文だけに非ASCIIがあっても止める`・`test_E1_messages無しでも非ASCIIなら止める`）、E2（`test_E2_メッセージファイルが空なら止める[空]`・`[空白だけ]`）、E4（`test_E4_ASCIIだけでファイルが無いコミットは元のメッセージで再生`・`test_E4_messages無しでもASCIIなら元のまま再生`）、E5（`test_E5_pushなしで2回続けて実行すると2回目は再生するものなし`）はすべて記録された Verify 出力で passed（`test_mirror.py` 16件・skip なし）。criterion E3 は `test_E3_途中のコミットで止まるとき1本も再生しない` と `tools/mirror.sh:83-110`（再生ループの前に判定）で満たす。N1（criterion SC1）は `test_pushなしではremoteもタグも動かない`・`test_止まったときはpushもしない`・`test_E1_messages無しでも非ASCIIなら止める` で守られる。
- **Surface**: tools/mirror.sh（開発者が打つ公開ミラー用コマンド）
- **Check**: Surface contract Walkthrough 1〜3: (1) T001 と T002 の orchestrator Verify の記録出力で `tools/tests/test_mirror.py ................`（16件）が passed、skip なし、(2) `tools/tests/test_mirror.py` を読んで E1・E2・E3・E4・E5・`--push` なしで remote 不変・author 保持の assert を確認、(3) `tools/mirror.sh:4-7`・`:29` の usage と `PUBLISHING.md` の「2回目以降」の `tools/mirror.sh <name> [--messages <dir>] [--push]` を突き合わせる。
- **Observed**: empty — `test_E5_…` の2回目と `test_サブツリーに触れないコミットは対象外` が `nothing new to replay` を出して 0 で終わり `pub/libsekka` 不変。loading — 該当なし（同期実行）。error — 非 ASCII・空ファイル・ディレクトリ無しで非0、該当 SHA が stderr に出て `pub/libsekka`・`mirror/libsekka`・bare remote の master が不変。success — 指定ファイルのメッセージ（無ければ ASCII の元メッセージ）で再生され、`%an`・`%ae`・`%aI` が元コミットと一致、`--push` 付きのときだけ bare remote の master と `mirror/libsekka` が進む。usage 行と PUBLISHING.md の引数形は一致（PUBLISHING は `<prefix>` を `<name>` と書く）。

### SC2 — ルート CI（`.github/workflows/ci.yml`）の commitlint は、Conventional Commits の11種類（`feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert`、任意のスコープ付き）に加えて、`plan`・`ship`・`integrate` の件名と `T` に数字3桁を続けた件名（`T001: …`）を通し、それ以外（例: `T12: x`、`Plan: x`、`update stuff`）は今までどおり弾く。commitlint と同じ判定をテストで確かめ、`af0ddd7..4dd6b58` の件名がすべて通り、規則に合わない見本がすべて弾かれる。: pass
- ✅ T001/AC2 の証拠のとおり。CI と test が同じ `tools/commitlint.py` を使い（INTENT の Risk を解消）、held-out E6 は `tools/tests/test_commitlint.py` の `test_規則に合わない件名は弾く[T12: x]`・`[T0001: x]`・`[Plan: x]` と `test_規則に合う件名は通る`（11種＋スコープ、`plan`・`ship`・`integrate`、`T000`/`T001`/`T999`）で、記録された Verify 出力の 42件 passed。`af0ddd7..4dd6b58` の非 merge 件名14件がすべて通る（`test_M001の範囲の件名はすべて通る`）。N2（criterion SC2）はジョブが残り、不合格で非0を返すこと（`test_スクリプトは不合格の件名を出して0以外で終わる`）で守られる。

### SC3 — 版の5か所が 0.7.0 にそろう: `libsekka/Cargo.toml` と `libsekka/Cargo.lock` の sekka、`fcitx5-sekka/CMakeLists.txt` の `project(... VERSION 0.7.0 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の先頭に追記した `<release version="0.7.0" date="…"/>`（日付は版を上げるコミットの日付）。`git grep 0.6.0` が、metainfo の過去の release 行以外で `libsekka/`・`fcitx5-sekka/` に0件。: pass
- ✅ T002/AC1 の証拠のとおり5か所が 0.7.0、metainfo 先頭の release は `0.7.0` で日付 2026-11-26 = 版上げコミット `faffdd0` の author date、`git grep 0.6.0` は metainfo の過去の release 行だけ。judgment N3: `git show faffdd0` の product 差分は版文字列3行、Cargo.lock の sekka の版1行、metainfo の release 1行の追加だけで、挙動・C ABI・他の依存の変更は無い。

### SC4 — 文書が裁定どおりに直っている: `PUBLISHING.md` が「モノレポのメッセージは日本語、公開には `--messages` で英語メッセージを渡す」手順と、公開の順序（libsekka を push して `v<版>` タグ → fcitx5-sekka を push して `v<版>` タグ）を書いている／`CLAUDE.md` が GSD Path の件名の例外を書き、検証コマンドの参照を計画の無い期間でも辿れる書き方にしている／憲章が、C ABI の検証を `capi.rs` の単体テストと GoogleTest で行うこと、`-DENABLE_TEST=ON`、clang-format・clang-tidy を手元確認とすること、`gsd-path/M###` から PR で `master` に取り込むこと、Conventional Commits の GSD Path の例外を記している。: pass
- ✅ T001/AC3 の証拠のとおり、`PUBLISHING.md`（`--messages` で英語メッセージを渡す手順、libsekka push → `v<版>` → fcitx5-sekka push → `v<版>` の順序）、`CLAUDE.md`（GSD Path 件名の例外、archive の PLAN.md を辿れる参照）、`.specify/memory/constitution.md`（`capi.rs` 単体テストと GoogleTest による C ABI 検証、`-DENABLE_TEST=ON`、clang-format・clang-tidy は手元確認、`gsd-path/M###` から PR で `master`、Conventional Commits の GSD Path 例外、版 6.0.0）がすべて記載されている。

### SC5 — project Verify（cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest、SC1・SC2 のテストを含む）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ T002 の landing `faffdd0` で project Verify を含む orchestrator Verify が exit 0（tools/tests 58 passed＝SC1・SC2 のテストを含む、cargo test 517 passed / 1 ignored、clippy・fmt 通過、ctest 85/85、e2e 241 passed / 1 xfailed）。レビュー対象 HEAD `58f6c7c` は `faffdd0` に `.project/build/verify-ledger.jsonl` の1行を足しただけで product は同一。judgment N5: `844fd82..58f6c7c` の `.project` 以外の差分で既存のテストファイルは変更されておらず（`tools/tests/` は新規2ファイルのみ）、xfail・skip・ignore の追加も無い（唯一の一致は `tools/commitlint.py` の docstring の “skipped”）。1 xfailed・1 ignored は M001 時点（INTENT Current state）からの既存。

## Fixed since last cycle

- none（cycle 1）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: `af0ddd7..4dd6b58` の merge commit `4dd6b58` は `--no-merges` で commitlint の対象外（承認済み Approach どおり）。`tools/mirror.sh` は `--messages` なしでも非 ASCII のコミットで止まる（N1 に沿う）。
