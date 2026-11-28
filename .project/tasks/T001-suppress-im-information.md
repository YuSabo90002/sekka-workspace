---
id: T001
title: 隔離プロファイルで fcitx5 の入力メソッド名の表示を切り、ガイドのテストの不安定を直す
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - e2e/conftest.py
  - e2e/test_fcitx5_im_information.py
---

# T001 — 隔離プロファイルで fcitx5 の入力メソッド名の表示を切り、ガイドのテストの不安定を直す

## Context

M003 の inspect で、E2E 全体を2本同時に回したとき `e2e/test_realtime_guide.py` の `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が1回落ちた（INTENT Problem）。原因は research で特定済み（evidence-pitfalls.md、SYNTHESIS D1）: fcitx5 5.1.16 は起動時のグループ変更から30ms のタイマーで、フォーカスのある IC に入力メソッド名の表示（auxUp に Sekka の Label `'石'`、`fcitx5-sekka/src/sekka.conf.in` の `Label=石`）を1秒出す。既定は `ShowInputMethodInformation=true` で、`e2e/conftest.py` の `_write_profile` は `fcitx5/profile` だけを書き fcitx5 の `config` を書かないので既定のまま動く。CPU が混むとこの表示が FocusIn の後に届き、最初の2つの step の最後の `UpdateClientSideUI` になって、`_aux(step) == ""` の assert が「実測 '石'」で落ちる（`e2e/test_realtime_guide.py` の GUIDE-02・D-232 の assert）。製品のガイドは原因ではない。修正は隔離ハーネスで、隔離 `XDG_CONFIG_HOME/fcitx5/config` に `[Behavior]` の `ShowInputMethodInformation=False` を書くこと（D1）。研究では、1 CPU に固定した負荷の下で、書かないと 10/10 落ち、書くと 10/10 通った。回帰テストと証拠の形は D2、SC1 の同時実行の受け入れは D3 のとおり。この task は SC4（project Verify のコマンドの組がすべて通る）も持つ。

## Approach

- 設定を書く場所は `e2e/conftest.py` の `_write_profile`（`fcitx5_launcher` の `_launch` が起動のたびに呼ぶ）か、その直後の `_launch` の中。`_launch` は Sekka ありの起動と、`enable_addons` から `sekka` を外した基準の起動（`e2e/test_rss_budget.py`・`e2e/test_startup_timing.py` の比較相手）の両方が通る1か所なので、両方に同じ設定が入るようにする（D1。基準の起動だけ条件がずれる pitfall を避ける）。`sekka_restart_session_factory` の再起動も同じ経路を通ることを確かめる。
- 書き先は隔離 HOME の下の `XDG_CONFIG_HOME/fcitx5/config`（環境の `XDG_CONFIG_HOME`）だけ。fcitx5 の `config` の形式は INI（`[Behavior]` 節に `ShowInputMethodInformation=False`）。ほかの `[Behavior]` のキーは既定のまま書かない。
- 回帰テストは新しいファイル `e2e/test_fcitx5_im_information.py`（日本語のテスト名とコメント、`@pytest.mark.e2e`）。第一案（D2）: 負荷に頼らず fcitx5 の入力メソッド名の表示を決定的に起こす操作（例: DBus の `org.fcitx.Fcitx.Controller1` による入力メソッドやグループの切り替え）の後、一定時間 drain して auxUp に `'石'` が来ないことを確かめる。設定を外すと落ちる（red）ことを Log に示せることが条件。決定的なきっかけが見つからなければ、隔離プロファイルの `fcitx5/config` に `ShowInputMethodInformation=False` があることを、Sekka ありと Sekka なし（`enable_addons=("keyboard","dbus","dbusfrontend")`）の両方の起動について確かめるテストに落とす。どちらにしたか、第一案で試した操作と結果を Log に書く。このファイルに skip・xfail を付けない。
- 直したことの証拠（D2）: 修正前の base で、対象テストを `taskset -c` で1つの CPU に固定し、同じ CPU に busy loop を4本置いて回すと落ちる（red-before）ことを Log に記録する（実行したコマンド、回数、落ちた assert の文と実測値）。CPU の番号は固定値にせず `nproc` から選ぶ（Verify は `$(( $(nproc) - 1 ))`）。修正後の同じ手順の10回は Verify に入っている（green-after）。
- 原因（上の Context の仕組み、fcitx5 のソースの位置 `instance.cpp` の `showInputMethodInformation` と起動時のグループ変更のタイマー、`globalconfig.cpp` の既定値）を Log と修正のコミットの本文に書く（SC1「原因を特定して task の Log と修正のコミットに記録」）。
- N1（judgment）— Must not: 原因が分からないまま、再試行・待ち時間の延長・xfail・skip でテストを通すこと。Detail: 修正の差分が、Log に書いた原因に対応しているか。retry・sleep の延長・マーカーの追加だけで済ませていないか。→ `e2e/test_realtime_guide.py` の `_aux` の読み方と `_aux(step) == ""` の assert、drain の待ち時間、マーカーは変えない（この task の files に無い）。テストのヘルパーで `'石'` の auxUp を捨てる案と、起動から FocusIn までに待ちを足す案は SYNTHESIS D1 で退けた。conftest の既存の待ち時間（`_wait_for_fcitx5_name` の timeout・poll_interval など）も延ばさない。
- N2（judgment）— Must not: 製品側を直す場合に、ガイドの挙動（30秒の窓、Ctrl-G、フォーカス喪失で止まる）を変えること。Detail: 既存のガイドの E2E と単体テストの期待値に差分が無いか。→ この task は製品（`libsekka/`・`fcitx5-sekka/`）に触れない。既存のテストの期待値も変えない。
- N4（judgment）— Must not: `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと。Detail: E2E と負荷の再現が `e2e/conftest.py` の隔離だけを通っているか。→ 再現も同時実行も、`e2e/conftest.py` の隔離ハーネスを通る pytest だけで行う。実 HOME や実デスクトップの fcitx5 に触れない。設定の書き先は `assert_isolation_invariants` を通った環境の `XDG_CONFIG_HOME` に限る。
- research の一時プローブ（研究用の別 worktree に未追跡で残る `test_zz_probe_auxinfo.py`）をこの task の差分に入れない。中身を下書きにするなら、名前・構成をこのリポジトリの e2e の書き方にそろえて新しいファイルに書く。
- SC1 の同時実行（D3）: 同じ sidecar の中で `--basetemp` を分けた2本の `pytest`（`e2e/` 全体）を同時に起こすことを3回くり返す（Verify）。2つの suite は dbus のソケット名・HOME・XDG をテストごとに分け、何も共有しない（evidence-pitfalls.md Dead ends）。レビューで2本目の独立した checkout が要ると判断されたら、orchestrator が `isolation.py` で用意する。coder は `git worktree add` を打たない。
- 言語: `e2e/` のコメント・テスト名・docstring は日本語。

## Interface contract

- None

## Intent coverage

- SC1
- SC4

## Acceptance criteria

1. `e2e/conftest.py` の隔離ハーネスが、`fcitx5_launcher` の起動のたびに、隔離 `XDG_CONFIG_HOME/fcitx5/config` に `[Behavior]` 節と `ShowInputMethodInformation=False` を書く。Sekka ありの起動と `sekka` を外した基準の起動の両方に入る。
2. 新しい `e2e/test_fcitx5_im_information.py` が回帰テストを持ち、passed になる。skip・xfail が無い。Log に、第一案（決定的なきっかけ）と設定の有無を確かめる案のどちらにしたか、試した操作と結果、設定を外したときに落ちたこと（第一案のとき）が書いてある。
3. Log に、修正前の base で CPU を1つに固定し busy loop を4本置いた再現で対象テストが落ちた記録（コマンド、CPU の番号の選び方、回数、assert の文と実測値 `'石'`）がある。修正後の同じ手順の10回は Verify で毎回通る。
4. Log と修正のコミットの本文に、原因（fcitx5 本体が起動時に出す入力メソッド名の表示が、CPU が混むと FocusIn の後に届き、step の最後の `UpdateClientSideUI` になる）が書いてある。
5. `e2e/test_realtime_guide.py`、`libsekka/`、`fcitx5-sekka/` に差分が無い。差分は `e2e/conftest.py` と `e2e/test_fcitx5_im_information.py` だけで、retry・待ち時間の延長・skip・xfail を足していない（N1・N2）。設定は隔離 HOME の下だけに書き、`dbus-run-session` を使わない（N4）。
6. SC1: Verify の中で、E2E 全体を `--basetemp` を分けた2本で同時に回すことを3回くり返し、6本すべて 0 で終わる。対象テスト `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` を単独で20回くり返し、毎回通る。
7. SC4: project Verify のコマンドの組（`tools/tests`・cargo test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest）が、この task の landing ですべて通る。

## Verify

```bash
export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && grep -qF 'ShowInputMethodInformation=False' e2e/conftest.py && test -f e2e/test_fcitx5_im_information.py && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_fcitx5_im_information.py && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-reg test_fcitx5_im_information.py || exit 1
node='test_realtime_guide.py::test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る'
cpu=$(( $(nproc) - 1 )); busy=""; for i in 1 2 3 4; do timeout 900 taskset -c "$cpu" sh -c 'while :; do :; done' & busy="$busy $!"; done; trap 'kill $busy 2>/dev/null' EXIT
for i in $(seq 1 10); do taskset -c "$cpu" pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-pin "$node" || exit 1; done
kill $busy 2>/dev/null; wait 2>/dev/null; trap - EXIT
for i in $(seq 1 20); do pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-solo "$node" || exit 1; done
for r in 1 2 3; do pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-r${r}a > /tmp/sekka-e2e-T001-r${r}a.log 2>&1 & pa=$!; pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-r${r}b > /tmp/sekka-e2e-T001-r${r}b.log 2>&1 & pb=$!; wait $pa; ra=$?; wait $pb; rb=$?; tail -n 3 /tmp/sekka-e2e-T001-r${r}a.log /tmp/sekka-e2e-T001-r${r}b.log; test "$ra" -eq 0 && test "$rb" -eq 0 || exit 1; done
```

Heavy: yes

## Log

- 2026-11-28 — created by planner
