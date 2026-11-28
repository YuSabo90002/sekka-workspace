# Final Review — fcitx5-sekka M003（stability-and-ci）

Reviewed HEAD: 449c57c3d95467d9da103c91536b17b3c7df08b4
Overall verdict: pass

## Success criteria

### SC1 — `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が落ちた原因を特定して task の Log と修正のコミットに記録し、それを直す。直したあとは、E2E 全体を2つの worktree で同時に回すことを3回くり返してすべて通り、さらにこのテストを単独で20回くり返して毎回通る。

- **Verdict**: met
- **Check**: `.git/gsd-path/dispatch/gsd-path-M003/T001/manual-2026-11-28T004100+0000/verify.json`（T001 の orchestrator Verify の記録）の stdout を読み、`1 passed` の行数と `==> /tmp/sekka-e2e-T001-r{1,2,3}{a,b}.log <==` の要約を数えた。`git show cbc87c5 -- e2e/conftest.py`、`git diff --stat e4aec31 449c57c -- e2e libsekka fcitx5-sekka tools .github PUBLISHING.md`、追加行の `dbus-run-session|\.config/fcitx5|xfail|mark\.skip|retry|sleep` の grep、`.project/tasks/T001-suppress-im-information.md` の `## Log` を読んだ。
- **Observed**: verify.json は exit_code 0。`1 passed` の行が30行（単独20回＋CPU 固定の10回）。同時実行は r1・r2・r3 の a/b の6本すべて `244 passed, 1 xfailed`（274.42s／270.87s／270.95s）。E1（criterion SC1）はこの記録出力で満たす。原因（fcitx5 5.1.16 の `instance.cpp:1187-1204` の30ms のタイマーで `showInputMethodInformation` が auxUp に `'石'` を出し、既定 `ShowInputMethodInformation=True`、CPU が混むと FocusIn の後に届く）は T001 の Log（`## Log` の1項目目）と、修正のコミット `cbc87c5` の `e2e/conftest.py` のコメントに記録されている（コミットメッセージの本文は landing helper の固定形なので、原因はコミットの中身に入る。wave-1 の Warnings と同じ判断）。red-before は Log に pass=0 fail=10（「実測 '石'」）、回帰テスト `e2e/test_fcitx5_im_information.py` は設定なしで 10/10 red、設定ありで passed。judgment N1: 修正は原因の設定を隔離プロファイルで切る `[Behavior]`／`ShowInputMethodInformation=False` の書き込みだけで原因に直接対応し、M003 の product 差分は追加のみ（削除0行）、`test_realtime_guide.py` と conftest の既存の待ち時間・マーカーに差分は無く、追加行に retry・sleep・xfail・skip は無い（grep の一致は `.github/ci/e2e.sh` の `curl --retry 3` の辞書取得だけでテストの再試行ではない）。judgment N2: `libsekka/`・`fcitx5-sekka/`・`e2e/test_realtime_guide.py` は差分 0 で、ガイドの挙動（30秒の窓・Ctrl-G・フォーカス喪失）と既存の期待値は変わらず、project Verify で cargo test・ctest 85/85・E2E 244 passed も通る。
- **Reference**: .project/tasks/T001-suppress-im-information.md（## Log）; e2e/conftest.py（`_write_profile` の追加 +18 行）; e2e/test_fcitx5_im_information.py; .project/review/wave-1.cycle1.md — T001/AC3〜AC6・SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — ルート CI（`.github/workflows/ci.yml`）に `python3 -m pytest -p no:cacheprovider tools/tests` を回すジョブがあり、pull_request と master への push の両方で走り、テストが1件でも落ちればジョブが失敗する。checkout は履歴をすべて取り込む（`fetch-depth: 0`）。履歴が足りない checkout では、commitlint のテストは skip で黙って通らず失敗する。

- **Verdict**: met
- **Surface**: ルート CI（GitHub Actions の PR・push のチェック）
- **Check**: Surface contract の Walkthrough を repo と記録から行った。(1) sidecar の `.github/workflows/ci.yml` を開き、`on:`（`:3-7`）と `tools-tests` ジョブ（`:76-91`）を読み、`continue-on-error`・`|| true` を grep した。(2) T002 の Verify の記録出力（task Log）と、レビュー対象 HEAD の project Verify の ledger 行（`.project/build/verify-ledger.jsonl` の最終行）の `tools/tests` の要約を読み、`tools/tests/test_commitlint.py:88-103`・`:192-213` を読んだ。(3) M003 の PR の Checks 欄 — PR はまだ開かれておらず、GitHub のランナーの結果は存在しない（実施不能）。
- **Observed**: empty — 該当なし（tools/tests は60件）。loading — 実ランナーの表示は未観測（PR 未作成）。error — ジョブに `if:`・`continue-on-error`・`|| true` が無く、step `python3 -m pytest -p no:cacheprovider tools/tests` が非0ならジョブは失敗する定義。履歴が足りない checkout では `_M001の履歴があることを確かめる` が `pytest.fail` で「`fetch-depth: 0` で checkout すること」を出す（skip の分岐なし）。held-out E3: `test_履歴が足りない浅いcloneではskipせず失敗する` が `--depth 1` の clone で `pytest.fail.Exception` を確かめ、`pytest.skip.Exception` なら失敗させる。T002 の記録 Verify で `test_commitlint.py` 44 passed（`-rs`、skip なし）、レビュー対象 HEAD の project Verify で `tools/tests` `60 passed`（skip なし）。success — `on:` が `push`（`master, main, "0*"`）と `pull_request`（`master, main`）の両方を持ち、`tools-tests` は `if:` が無いので両方で走る（E2、criterion SC2）。`actions/checkout@v4` に `fetch-depth: 0`。Walkthrough 3 の Checks 欄の緑は未観測だが、SC2 の文面はジョブの定義（コマンド・トリガー・`fetch-depth: 0`）と失敗の意味（1件でも落ちれば失敗、履歴不足で skip せず失敗）を求めるもので、これらはすべて ci.yml と記録された passed の出力で確かめた。ランナー上の結果は SYNTHESIS Q2 の裁定（「ランナー上の結果は M003 の PR の CI で確かめ、緑になるまで merge しない」）と D4 のとおり PR の merge 前に確かめる。
- **Reference**: .github/workflows/ci.yml:3-7, :76-91; tools/tests/test_commitlint.py:88-103, :192-213, :237; .project/tasks/T002-tools-tests-ci.md（Log「Verify 実行 pass（test_commitlint.py 44 passed、skip なし。tools/tests 全体 60 passed）」）; .project/build/verify-ledger.jsonl（commit 449c57c、`60 passed in 0.78s`）; .project/research/SYNTHESIS.md D4・Q2
- **Finding**: none
- **Fix direction**: none

### SC3 — モノレポのローカルタグ `v0.7.0` が無い。search space はモノレポのローカルのタグ、check は `git tag -l v0.7.0`、absent result は出力が空。公開2リポジトリの `v0.7.0`（`git ls-remote --tags libsekka-public` と `fcitx5-sekka-public` で見える）と、ローカルの `v0.1.0`〜`v0.6.0` は変わらない。

- **Verdict**: met
- **Check**: 主 worktree で `git tag -l v0.7.0`、`git rev-parse v0.1.0 v0.2.0 v0.3.0 v0.4.0 v0.5.0 v0.6.0`、`git ls-remote --tags libsekka-public v0.7.0`、`git ls-remote --tags fcitx5-sekka-public v0.7.0`（読み取りのみ）
- **Observed**: `git tag -l v0.7.0` の出力は空（absent）。`v0.1.0`〜`v0.6.0` は e20bfa6c…、03d51069…、c6042cae…、7843b89c…、bd48c257…、2bf154ca… で T003 の Context の値と一致（E4、criterion SC3）。公開側は libsekka-public `18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6 refs/tags/v0.7.0`、fcitx5-sekka-public `a9101b77f0637e0d185fd8e9e4abe39691c78047 refs/tags/v0.7.0` で、T003 の記録値のまま（N3、criterion SC3: 公開のタグは消えも動きもしていない）。
- **Reference**: .project/tasks/T003-remove-local-v0-7-0-tag.md（Context・Log の前後の `show-ref`）; .project/review/wave-1.cycle1.md — T003
- **Finding**: none
- **Fix direction**: none

### SC4 — project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none（project Verify は再実行していない。`/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md` と `.project/build/verify-ledger.jsonl` の最終行を読んだ）
- **Observed**: ledger 行は commit `449c57c3d95467d9da103c91536b17b3c7df08b4`、`result: pass`、`exit_code: 0`。stdout に `tools/tests` `60 passed`、cargo test 460+21+14+3+18+1 passed（1 ignored）、`&&` の連鎖で clippy `-D warnings`・`cargo fmt --check` の通過、ctest `100% tests passed, 0 tests failed out of 85`、E2E `244 passed, 1 xfailed`。gap 1 は `Gap verdict: pass`。judgment N4: project Verify の E2E は `e2e/conftest.py` の隔離ハーネスを通る pytest だけで、M003 の差分（追加のみ）に `dbus-run-session`・`~/.config/fcitx5` は無い。conftest の新しい書き込み先は `assert_isolation_invariants(env)` を通った隔離 `XDG_CONFIG_HOME` だけで、`.github/ci/e2e.sh` も root かつコンテナ以外では拒み、conftest の隔離を通す（wave-2 T004/AC5）。1 xfailed・1 ignored は M003 以前（INTENT Current state）からの既存。
- **Reference**: .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl — 449c57c3d95467d9da103c91536b17b3c7df08b4
- **Finding**: none
- **Fix direction**: none
