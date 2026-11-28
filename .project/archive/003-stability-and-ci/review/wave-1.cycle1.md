# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

Inspection mode: reconstructed product（brief の verify sidecar `wave-1-cycle-1` は review base `3371cf9`）。3 task とも記録 base は `e4aec31`。T002 の landing `b56a6a8` の親は `e4aec31`。T003 の landing `03998bd` の親 `b56a6a8` と T001 の landing `cbc87c5` の親 `03998bd` は base と異なるが、`git diff --stat e4aec31 b56a6a8 -- PUBLISHING.md` と `git diff --stat e4aec31 03998bd -- e2e/conftest.py e2e/test_fcitx5_im_information.py` がどちらも空なので、各 task の `commit^..commit` の差分は base にそのまま当たり、base＋その差分だけの product と blob が一致する。`3371cf9` は `.project/build/verify-ledger.jsonl` の1行の追加だけ。task Verify と project Verify は再実行せず、各 task Log の `orchestrator Verify (isolate gsd-path-task/T00N)` と `.git/gsd-path/dispatch/gsd-path-M003/T00N/manual-*/verify.json`（3件とも exit_code 0、場所は各 task の isolate）を証拠とした。

## T001 — 隔離プロファイルで fcitx5 の入力メソッド名の表示を切り、ガイドのテストの不安定を直す: pass

- ✅ T001/AC1 — `e2e/conftest.py` の `_write_profile`（`:207-245`）が `fcitx5/config` に `[Behavior]` と `ShowInputMethodInformation=False` の2行だけを書く。呼び出しは `fcitx5_launcher` の `_launch` の `:956` `assert_isolation_invariants(env)` の直後 `:958-959`（`xdg_config_home = Path(env["XDG_CONFIG_HOME"])`、`_write_profile(xdg_config_home)`）の1か所で、Sekka ありと `enable_addons` から `sekka` を外した起動の両方がここを通る。回帰テスト `test_隔離プロファイルの起動でfcitx5が入力メソッド名の表示を切っている[Sekkaあり]`・`[Sekkaなしの基準]` が、両方の起動でファイルの中身と `GetConfig("fcitx://config/global")` の `Behavior/ShowInputMethodInformation == ("s","False")` を確かめ、verify.json の `3 passed in 5.74s` に含まれる。
- ✅ T001/AC2 — 新しい `e2e/test_fcitx5_im_information.py`（98行、`@pytest.mark.e2e` のテスト2関数＝3件）。skip・xfail は無い（Verify の `! grep -nE 'pytest\.mark\.(skip|xfail)|...'` が通過、diff で確認）。記録出力 `3 passed`。Log に第一案（Controller1 の `SetInputMethodGroupInfo("Default","us",[("sekka","")])` で `CurrentGroupChanged` を起こす）を採ったこと、設定なしで10/10「実測 ['', '石', '']」で落ちた（red）こと、設定の有無を確かめる parametrize 2件も足したことが書いてある。
- ✅ T001/AC3 — Log の red-before: base `e4aec31`、`nproc`=16 から CPU 15、`timeout 900 taskset -c 15 sh -c 'while :; do :; done'` を4本、対象テストを10回、pass=0 fail=10。assert は「第1候補の表示中に auxUp が出ている（D-232）: 実測 '石'」8回、「まだトリガーしていないのに auxUp が出ている（GUIDE-02）: 実測 '石'」2回。green-after は Verify の CPU 固定の10回で、verify.json に `1 passed in 0.6x s` が10行連続して記録されている。
- ✅ T001/AC4 — Log に原因（fcitx5 5.1.16 の `instance.cpp:1187-1204` の `InputMethodGroupChanged` の watcher の30ms のタイマーで `showInputMethodInformation`（`instance.cpp:512-520`）が auxUp に `'石'` を1秒出す、既定 `globalconfig.cpp:194-196` の True、CPU が混むと FocusIn の後に届き最後の `UpdateClientSideUI` になる）がある。修正のコミット `cbc87c5` には、この原因が `e2e/conftest.py:232-240` のコメントとコミット内の task Log の両方で入っている。ただしコミットメッセージの本文は landing helper の固定形（Task/Base/Files）で、原因の文は入っていない（Warnings 参照）。
- ✅ T001/AC5 — `git diff --stat e4aec31 cbc87c5 -- e2e/test_realtime_guide.py libsekka fcitx5-sekka` は `e2e/conftest.py`（+18）と `e2e/test_fcitx5_im_information.py`（+98）だけを返し、`test_realtime_guide.py`・`libsekka/`・`fcitx5-sekka/` は変わっていない。追加行は設定ファイルの書き込みと docstring・コメントだけで、retry・待ち時間の延長・skip・xfail は無い（N1・N2）。新しいテストの `drain_all(settle=1.5, hard_timeout=5.0)` は新しいテストの観測窓で、既存の待ち時間は変えていない。書き先は `assert_isolation_invariants` を通った `XDG_CONFIG_HOME` だけ。差分に `dbus-run-session`・`.config/fcitx5` は無い（N4）。
- ✅ T001/AC6 — verify.json の stdout: 単独20回は `1 passed in 0.41s` 前後が20行。同時実行は `==> /tmp/sekka-e2e-T001-r{1,2,3}{a,b}.log <==` の6本すべて `244 passed, 1 xfailed`（r1 274.42s、r2 270.87s、r3 270.95s）で、exit 0（Verify は `test "$ra" -eq 0 && test "$rb" -eq 0 || exit 1`）。
- ✅ T001/AC7 — 同じ verify.json に、`tools/tests` `58 passed`（base には T002 がまだ無いので58件）、cargo test（460+21+14+3+18+1 passed、1 ignored）、clippy `-D warnings`・`cargo fmt --check` の通過（`&&` の連鎖で exit 0）、ctest `100% tests passed, 0 tests failed out of 85`、`e2e/` 全体 `244 passed, 1 xfailed` ×6 が記録されている。
- T001 の Interface contract は `None`（IF の項目なし）。

Warnings (non-blocking):
- T001/AC4 の「修正のコミットの本文」は、コミットメッセージの本文とも読める。landing helper がメッセージを固定形（Task/Base/Files）で書くので、原因はメッセージではなくコミットの中身（`e2e/conftest.py:232-240` のコメントとコミット内の task Log）に入っている。SC1 の「修正のコミットに記録」はこれで満たすと判断した。今後この形の AC を書くときは、「コミットに入る task Log とコード中のコメント」と書くこと。
- 同時実行の各回で a と b のログが同じ（`md5sum /tmp/sekka-e2e-T001-r1a.log /tmp/sekka-e2e-T001-r1b.log` が一致、所要時間も 0.01s まで一致）。ただし basetemp の `/tmp/sekka-e2e-T001-r1a` と `r1b` は別ディレクトリとしてどちらも存在し、それぞれ543項目あり、作成時刻は 1ms 差なので、2つのプロセスは別々に走っている。証拠としては受け入れる。

Contract violations (blocking):
- none。変わったのは `files` の2件と、自分の task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

## T002 — ルート CI に tools-tests ジョブを足し、履歴不足の checkout で commitlint のテストが skip せず失敗することを固定する: pass

- ✅ T002/AC1 — `git diff b56a6a8^ b56a6a8 -- .github` は `.github/workflows/ci.yml` の末尾に `tools-tests` ジョブを足すだけ（+17）。`runs-on: ubuntu-latest`、`if:` なし、`actions/checkout@v4` に `fetch-depth: 0`、`actions/setup-python@v5`（3.12）、`python3 -m pip install pytest`、`python3 -m pytest -p no:cacheprovider tools/tests`。`continue-on-error` も `|| true` も無い。`on:`（`ci.yml:3-7`、push の `master, main, "0*"`、pull_request の `master, main`）と既存の3ジョブは差分に無い。
- ✅ T002/AC2 — `tools/tests/test_commitlint.py` の `_M001の履歴があることを確かめる` は、`af0ddd7`・`4dd6b58` が無ければ `pytest.fail` を呼び（skip の分岐は無い）、メッセージに `fetch-depth: 0` を出す。`test_M001の範囲の件名はすべて通る` と `test_スクリプトはM001の範囲で0を返す` は最初にこれを呼ぶ。held-out `test_履歴が足りない浅いcloneではskipせず失敗する` は `--depth 1` の `file://` clone で `pytest.fail.Exception` を確かめ、`pytest.skip.Exception` ならば AssertionError にする。orchestrator Verify の記録出力 `tools/tests/test_commitlint.py` は `44 passed`（`-rs` で skip の要約なし）。
- ✅ T002/AC3 — `test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す` は、ジョブの範囲を名前で切り出して `fetch-depth: 0`・コマンドがあること、`if:`・`continue-on-error`・`|| true` が無いこと、`on:` に push と pull_request があることを確かめる。`44 passed` に含まれる。`tools/tests` 全体は `60 passed`（skip なし）。Verify の `! grep -nE 'pytest\.skip\(|mark\.skip|importorskip'` も通過した。
- ✅ T002/IF1 — ジョブ ID の綴りは `tools-tests`、`runs-on: ubuntu-latest`、`if:` なし、`fetch-depth: 0`、コマンドは契約どおり。CI の形のテストは `_ジョブの範囲(text, "tools-tests")` で名前によって切り出すので、`e2e` ジョブが足されても結果は変わらない。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none。変わったのは `files` の2件と、自分の task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

## T003 — モノレポのローカルタグ v0.7.0 を消し、PUBLISHING.md に公開リモートの fetch は --no-tags と一行足す: pass

- ✅ T003/AC1 — `git tag -l v0.7.0` を sidecar と主 worktree の両方で読み取りとして実行し、出力は空。`git rev-parse v0.1.0 … v0.6.0` は e20bfa6…、03d5106…、c6042ca…、7843b89…、bd48c25…、2bf154c… で Context の値と一致。公開側の `git ls-remote --tags libsekka-public v0.7.0` が `18616ff76117…`、`fcitx5-sekka-public` が `a9101b77f063…` であることは orchestrator Verify（exit 0、Verify の末尾2つの `grep -q`）で確かめた（E4・N3）。
- ✅ T003/AC2 — Log に、消す前（23行）と消した後（22行）の `git show-ref --tags` の全行がある。2つの集合の差は `18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6 refs/tags/v0.7.0` の1行だけ（Log の2つの `text` ブロックをスクリプトで比べた）。ガードの拒否は無く、`Deleted tag 'v0.7.0' (was 18616ff)`。fetch も push もしていない。
- ✅ T003/AC3 — `git diff 03998bd^ 03998bd -- PUBLISHING.md` は手順の5番の後に `--no-tags` と理由の一行と空行を足す +2 行だけ。`PUBLISHING.md:78` の「ローカルにタグを作らず refspec で直接押す」は残っている。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none。変わったのは `files` の `PUBLISHING.md` と、自分の task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

## Intent coverage

### SC1 — `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が落ちた原因を特定して task の Log と修正のコミットに記録し、それを直す。直したあとは、E2E 全体を2つの worktree で同時に回すことを3回くり返してすべて通り、さらにこのテストを単独で20回くり返して毎回通る。: pass
- ✅ 原因（fcitx5 本体が起動時に出す入力メソッド名の表示 `'石'`）は T001/AC3 の red-before で再現し、T001/AC2 の決定的なきっかけでも再現した（10/10 red）。原因は T001 の Log と修正のコミット `cbc87c5` の中身（`e2e/conftest.py:232-240` のコメントとコミット内の Log）に記録されている。コミットメッセージの本文には無い（T001 の Warnings）。修正の後、同時実行3回の6本すべてが `244 passed, 1 xfailed`、単独20回が20/20 passed（T001/AC6）。E1（criterion SC1）はこの記録出力で満たす。
- ✅ judgment N1: 修正の差分は、Log に書いた原因（既定 `ShowInputMethodInformation=True` の表示）をその設定で切るもので、原因にそのまま対応している。`test_realtime_guide.py` の assert・`_aux`・drain・マーカーと conftest の既存の待ち時間に差分は無く、retry・sleep の延長・xfail・skip は無い（T001/AC5）。
- ✅ judgment N2: `libsekka/`・`fcitx5-sekka/` と既存のガイドの E2E（`test_realtime_guide.py`）に差分は無く、ガイドの挙動（30秒の窓・Ctrl-G・フォーカス喪失）と期待値は変わっていない。cargo test（`tests/realtime_guide.rs` を含む）と ctest 85/85 も通る。
- ✅ judgment N4: 再現も同時実行も `e2e/conftest.py` の隔離ハーネスを通る pytest だけで行われた（Verify と Log のコマンドは `pytest`/`taskset` だけ）。設定の書き先は `assert_isolation_invariants(env)` を通った `env["XDG_CONFIG_HOME"]`（`conftest.py:956-959`）だけで、差分にも Log のコマンドにも `dbus-run-session`・`~/.config/fcitx5` は無い。

### SC2 — ルート CI（`.github/workflows/ci.yml`）に `python3 -m pytest -p no:cacheprovider tools/tests` を回すジョブがあり、pull_request と master への push の両方で走り、テストが1件でも落ちればジョブが失敗する。checkout は履歴をすべて取り込む（`fetch-depth: 0`）。履歴が足りない checkout では、commitlint のテストは skip で黙って通らず失敗する。: pass
- ✅ ジョブ `tools-tests` は T002/AC1 のとおり `if:` を持たず、`on:` の push（`master` を含む）と pull_request（`master`）の両方で走る（E2、criterion SC2）。`continue-on-error` も `|| true` も無いので、pytest が0以外で終わればジョブは失敗する。`fetch-depth: 0` がある。held-out E3 は `tools/tests/test_commitlint.py` の `test_履歴が足りない浅いcloneではskipせず失敗する` で、orchestrator Verify の記録出力では passed（`test_commitlint.py` 44 passed、skip なし）。履歴を読む2本は最初に `_M001の履歴があることを確かめる` を呼んで `pytest.fail` する。
- ✅ Surface contract の Walkthrough 1（ci.yml を読む）と 2（記録出力）はここで確かめた。3（M003 の PR の Checks 欄で `tools-tests` が緑になること）は GitHub のランナーの結果がまだ無く、PR で確かめる（SYNTHESIS D4）。wave の契約には入っていないので、ここでは blocking にしない。ship の最終レビューでの surface の確認に残す。

### SC3 — モノレポのローカルタグ `v0.7.0` が無い。search space はモノレポのローカルのタグ、check は `git tag -l v0.7.0`、absent result は出力が空。公開2リポジトリの `v0.7.0`（`git ls-remote --tags libsekka-public` と `fcitx5-sekka-public` で見える）と、ローカルの `v0.1.0`〜`v0.6.0` は変わらない。: pass
- ✅ search space（ローカルのタグ）で `git tag -l v0.7.0` を実行し、出力は空（absent）。`v0.1.0`〜`v0.6.0` は Context の値のまま。公開2リポジトリの `v0.7.0` は orchestrator Verify の `ls-remote` で `18616ff…`・`a9101b7…` のまま（T003/AC1）。E4（criterion SC3）は、Log の前後の `show-ref` の差が `v0.7.0` の1行だけであることで満たす（T003/AC2）。N3（criterion SC3）: T003 では push も fetch もしておらず、公開側のタグは変わっていない。

### SC4 — project Verify（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。: pass
- ✅ wave の範囲では T001/AC7 で判定した。T001 の landing の product で、組み立てに入るコマンドがすべて通っている（tools/tests 58 passed、cargo test 517 passed/1 ignored、clippy・fmt 通過、ctest 85/85、e2e 244 passed + 1 xfailed）。T002 と T003 の product は `tools/tests` が 60 passed（T002）で、ほかは Verify の対象外。最終のレビュー対象 HEAD での project Verify は、ship の `prepare-final` で1回実行する（AGENTS.md）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T001/AC4 の「修正のコミットの本文」は、landing helper の固定のメッセージとは一致しない（原因はコミットの中身に入っている）。SC2 の Surface の Walkthrough 3（PR の Checks 欄で `tools-tests` が緑）は PR で確かめる。同時実行のログ a/b は内容が同じだが、basetemp は別々に存在する。
