# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled. -->

## Settled

- 修正の場所 — SC1 の修正は E2E の隔離ハーネス（`e2e/conftest.py`）側で行い、libsekka・fcitx5-sekka のガイドの挙動（30秒の窓・Ctrl-G・フォーカス喪失）は変えない。原因は fcitx5 本体の入力メソッド名の表示で、製品のガイドではない（INTENT N2；evidence-pitfalls.md §「`'石'` は fcitx5 本体が出す入力メソッド名の表示で、Sekka のガイドではない」）
- 隔離 — fcitx5 の設定は隔離 HOME の下の `XDG_CONFIG_HOME/fcitx5/config` にだけ書く。`~/.config/fcitx5` に書かない、`dbus-run-session` を使わない（INTENT Constraints・N4；CLAUDE.md「E2E の安全」）
- 判定を弱めない — `_aux(step) == ""` の assert、待ち時間、マーカーは変えない。retry・sleep の延長・xfail・skip で通さない（INTENT N1・Constraints）
- SC2 のコマンド — ジョブが回すのは `python3 -m pytest -p no:cacheprovider tools/tests` そのもの（INTENT SC2）
- SC2 のトリガー — 既存の `on:` は `push`（`master` を含む）と `pull_request`（`master`）を持つので、新しいジョブは `if:` を付けずに置けば両方で走る（.github/workflows/ci.yml:3-7；INTENT E2）
- commitlint ジョブ — PR 限定のまま変えない。SC2 が求めるのは `tools/tests` のジョブで、commitlint の実行条件は対象外（.github/workflows/ci.yml:63-74；INTENT Scope: in）
- tools/tests の git の身元 — テストは `GIT_AUTHOR_*`・`GIT_COMMITTER_*`・`GIT_CONFIG_GLOBAL=/dev/null`・専用 HOME を自分で設定するので、CI のジョブで `git config user.*` は要らない（tools/tests/test_mirror.py:27-36、tools/tests/test_commitlint.py:124-125）
- 履歴不足の現状 — `test_M001の範囲の件名はすべて通る` は `subprocess.run(..., check=True)` で `af0ddd7..4dd6b58` を読むので、履歴が無ければ今も例外で失敗し skip はしない。tools/tests に skip は無い（tools/tests/test_commitlint.py:84-108、`grep skip tools/tests` 0件）。E3 は held-out なので、これを固定するテストを足す
- SC3 の範囲 — 消すのはローカルの `v0.7.0` だけ。公開2リポジトリの `v0.7.0`（libsekka-public 18616ff、fcitx5-sekka-public a9101b7）とローカルの `v0.1.0`〜`v0.6.0`・接頭辞付きタグ・古いリモート追跡 ref は変えない（INTENT SC3・E4・N3・Scope: out；DOCS-AUDIT R9）
- PUBLISHING.md の規則 — 「ローカルにタグを作らず refspec で直接押す」は正しい規則のまま。直すのはコード（ref）側（DOCS-AUDIT User rulings #1 fix-code）
- 統合 — pull-request。PR は merge commit か rebase merge（INTENT Constraints；STATE.md integration）
- 言語 — e2e/・tools/tests・文書・モノレポのコミットは日本語、公開サブツリー内のコメントは英語（INTENT Constraints）
- 対象外 — Henka の xfail（D-97）、ローマ字の残り C3・C5、C13〜C20、Meta・Hyper（C18）、`.planning/`・`specs/` の書き換え、公開側のタグ・ブランチ・Release（INTENT Scope: out）
- project Verify — `tools/tests`・cargo test・clippy `-D warnings`・`cargo fmt --check`・ctest・`e2e/` の pytest を、M002 の Project verify と同じ順で1つの sidecar で回す（INTENT SC4；DOCS-AUDIT R0〜R7；CLAUDE.md「コマンド」）

## Decisions

### D1 SC1 の修正: 隔離プロファイルで fcitx5 の入力メソッド名の表示を切る

- **Decision**: 隔離ハーネスがプロファイルを書くところ（`e2e/conftest.py` の `_write_profile`、または `fcitx5_launcher` の起動前）で、隔離 `XDG_CONFIG_HOME/fcitx5/config` に `[Behavior]` の `ShowInputMethodInformation=False` を書く。Sekka ありの起動だけでなく、Sekka なしの基準の起動（`test_rss_budget.py`・`test_startup_timing.py` の比較相手）も同じ設定にして、比較の条件をそろえる。原因（fcitx5 5.1.16 が起動時のグループ変更から30ms のタイマーで auxUp に Label `'石'` を1秒出し、CPU が混むと FocusIn の後に届いて step の最後の `UpdateClientSideUI` になる）を task の Log と修正のコミットの本文に書く。
- **Runner-up**: (a) テストのヘルパー `_aux` で `'石'` の auxUp を捨てる — 本体が出す余計な UI 更新を読み飛ばすことで assert の意味を弱め、Label を変えれば壊れ、本当に `'石'` が出る退行も見逃すので N1（判定を弱めない）に反する。(b) 起動から FocusIn までに 0.5 秒待つ — 実測で 5/5 消えたが、CPU の空き具合しだいで足りなくなる待ち時間で、N1 が禁じる「待ち時間」による回避そのもの。設定は原因の表示を止めるので待ちに頼らない。
- **Evidence**: evidence-pitfalls.md §「表示のきっかけは起動時の30msのタイマーで、FocusIn より後に発火すると IC に届く」（設定で 5/5 届かない）、§「隔離設定で表示を切れば、負荷の下でも対象テストは毎回通る」（10/10 FAILED → 10/10 PASSED）、§「落ちるのは、その表示が一つの打鍵の後の最後の `UpdateClientSideUI` になったとき」、§「CPU を奪い合う条件では、このテストは毎回 auxUp の `'石'` で落ちる」
- **Confidence**: high
- **Confidence note**: どの watcher が出したかは fcitx5 のソースと時刻の一致からの推定（evidence-pitfalls の medium の項）。ただし設定で止まることと、止めると負荷の下で通ることは実測済みで、修正の選択はこの推定に依存しない。

### D2 SC1 の回帰テストと、直したことの証拠

- **Decision**: 憲章 II（バグ修正には回帰テスト）に従い、e2e/ に回帰テストを1本足す。第一案は、負荷に頼らず fcitx5 の入力メソッド名の表示を決定的に起こす操作（例: DBus の Controller1 による入力メソッドの切り替えやグループの切り替え）の後、一定時間 drain して auxUp に `'石'` が来ないことを確かめるテスト。設定を外すと落ちる（red）ことを task の Log に示せることを条件とする。決定的なきっかけが見つからなければ、隔離プロファイルの `fcitx5/config` に `ShowInputMethodInformation=False` があることを、Sekka あり・なしの両方の起動について確かめるテストに落とし、その旨を Log に書く。これとは別に、task の証拠として CPU を1つに固定した再現を使う: 修正前の base で `taskset -c` で1つの CPU に固定し同じ CPU に busy loop を4本置いて対象テストを回すと落ちる（red-before、Log に記録）、修正後は同じ手順で10回とも通る（green-after、task Verify に入れる）。CPU の番号は固定値ではなく `nproc` から選ぶ。これは task の受け入れを強めるだけで、SC1 の文は変えないので define の Corrections は要らない。
- **Runner-up**: SC1 の受け入れ（同時実行の全体を3回・単独20回）だけで済ませる — 16コアの機械では修正前から3回とも、単独150回とも通っており、直したことを示す力が無い。固定 CPU の再現を suite の常設テストにする案は、`taskset`・busy loop・CPU 数に依存し、実行時間も長く、2 CPU の共有ランナーでほかのテストの時間の閾値を巻き込むので退けた。
- **Evidence**: evidence-pitfalls.md §「16コアでの普通の同時実行では、まれにしか再現しない」、§「CPU を奪い合う条件では、このテストは毎回 auxUp の `'石'` で落ちる」（20/20）、§「隔離設定で表示を切れば、負荷の下でも対象テストは毎回通る」；scratchpad m003-repro/run_single.sh（`taskset -c` を使う手順が手元の worktree で動いた）；evidence-stack.md §「時間の閾値を持つ E2E が、2 CPU の共有ランナーで不安定になるおそれがある」
- **Confidence**: low
- **Confidence note**: 固定 CPU の再現が手元の worktree で動くことは実測済み（medium 以上）。低いのは回帰テストの第一案で、Controller1 の切り替えで表示が決定的に出るかは確かめていない。wave 1 の最初に確かめる。

### D3 SC1 の同時実行の受け入れを、どこでどう回すか

- **Decision**: SC1 の「E2E 全体を2つの worktree で同時に回すことを3回」と「単独で20回」は、SC1 を持つ task の Verify に入れる（owned SC が名指すので許される）。task の sidecar の中で、`--basetemp` を分けた2本の `pytest`（`e2e/` 全体）を同時に起こすことを3回くり返し、6本すべて 0 で終わることを確かめる。2本目の独立した checkout が要るとレビューで判断された場合は、orchestrator が `isolation.py` で同じ base の使い捨ての worktree をもう1つ用意する（coder が `git worktree add` を作らない）。所要は1回あたり約280秒で、3回で約15分。
- **Runner-up**: ship の project Verify（1つの sidecar で1回だけ回る）に任せる — 同時実行にならず、SC1 の受け入れを満たさない。手作業で2つの worktree を作って回す案は、task Verify の再現性が無く、AGENTS の「worktree は isolation.py が作る」に反する。
- **Evidence**: evidence-pitfalls.md §Dead ends「共有の一時ディレクトリ」（`--basetemp` を分ければ2つの suite は何も共有しない、dbus のソケット名と HOME・XDG はテストごとに別）、§「16コアでの普通の同時実行では、まれにしか再現しない」（各 269〜281 秒）；evidence-codebase.md §「E2E のガイドのテスト1件が、全体の実行で1回落ち、単独では3回とも通った」
- **Confidence**: medium
- **Confidence note**: 同じ sidecar で2本を同時に回すことは「2つの worktree」の文字どおりではない。suite が状態を共有しないことは調べてあるが、最終レビューがこれを SC1 の証拠と認めるかは判断になる。

### D4 SC2 のジョブの形

- **Decision**: `.github/workflows/ci.yml` に `tools-tests` ジョブを足す。`runs-on: ubuntu-latest`（既存ジョブと同じ）、コンテナは使わない。手順は `actions/checkout@v4`（`with: fetch-depth: 0`）→ `actions/setup-python@v5`（`python-version: "3.12"`）→ `python3 -m pip install pytest` → `python3 -m pytest -p no:cacheprovider tools/tests`。`needs:` も `if:` も付けない（既存の `on:` で pull_request と master への push の両方で走る）。git の身元の設定は不要（Settled）。初回の PR の CI の結果を task または最終レビューの証拠にする。
- **Runner-up**: archlinux コンテナで `python-pytest` を pacman で入れる — tools/tests は python・git・bash だけで足り、コンテナと pacman の更新の時間とローリングの版の揺れを持ち込む理由が無い。ランナーのシステムの python に直接 `pip install` する案は、Ubuntu の外部管理の python（PEP 668）で拒まれうるので setup-python を使う。
- **Evidence**: .github/workflows/ci.yml:3-7・:63-74（既存の on とチェックアウトの形）；evidence-codebase.md §「CI は E2E と `tools/tests` を実行しない」；evidence-stack.md §「ubuntu-latest は Ubuntu 26.04 に移り…」（ubuntu-latest が移行中である点。tools/tests は fcitx5 に依存しないので影響しない）；tools/mirror.sh:1（bash）、tools/tests の import（標準ライブラリと pytest だけ）
- **Confidence**: medium
- **Confidence note**: ランナー上では未実行。PEP 668 の拒否はこの evidence に無い一般知識で、setup-python を使えば問題にならない。

### D5 E3（履歴不足で skip せず失敗）を固定する held-out テスト

- **Decision**: `tools/tests/test_commitlint.py` に、履歴を読むテストが前提にするコミット（`af0ddd7`・`4dd6b58`）の有無を確かめる関数を置く。無ければ `pytest.fail`（skip ではない）で、「履歴が足りない。`fetch-depth: 0` で checkout すること」という日本語のメッセージを出す。履歴を読む2本のテストは最初にこれを呼ぶ。held-out テストは `git clone --depth 1` で作った浅い clone に対してこの関数を呼び、`pytest.fail` の例外（Failed）が上がり、Skipped ではないことを assert する。PLAN.md の `## Held-out checks` に E3 の行を置き、task の Verify でこのファイルを回す。
- **Runner-up**: 浅い clone の中で pytest を子プロセスとして回し、終了コードと「failed」の出力を見る — sidecar の未コミットの差分が clone に入らず、テスト対象のファイルが古い版になりうる。今の `check=True` の例外に任せて何も足さない案は、E3 が held-out（名前の付いたテストが固定する）であることを満たさない。
- **Evidence**: tools/tests/test_commitlint.py:84-108（`af0ddd7..4dd6b58` の読み方）；INTENT E3；evidence-codebase.md §「CI は E2E と `tools/tests` を実行しない」
- **Confidence**: medium
- **Confidence note**: 設計の判断で、実測は無い。テストの中で `git clone --depth 1 file://` を使うのは test_mirror.py が一時リポジトリを作るのと同じ種類の操作。

### D6 SC3 のローカルタグ `v0.7.0` の消し方と確かめ方

- **Decision**: SC3 を持つ task の中で、消す前に `git show-ref --tags` の全行を Log に写し、`git tag -d v0.7.0` を実行し、消した後の `git show-ref --tags` を Log に写す（差分が `refs/tags/v0.7.0` の1行だけであることが E4 の証拠）。ref はコミットに載らないので、task のファイルとしては PUBLISHING.md の「公開の順序とタグ」に一行足す: 公開リモートを fetch するときは `--no-tags` を付ける（既定のタグの自動追従は、取り込んだコミット 18616ff を指す公開の `v0.7.0` をローカルに作り直すため）。Verify は `test -z "$(git tag -l v0.7.0)"`、`git rev-parse v0.1.0 ... v0.6.0` が Log の値と一致すること、`git ls-remote --tags libsekka-public` と `fcitx5-sekka-public` の `v0.7.0` がそれぞれ 18616ff・a9101b7 のままであること、PUBLISHING.md にその一行があること。ガードが `git tag -d` を拒んだら task は blocked として返し、ユーザーがチャットで `! git tag -d v0.7.0` を実行する（Log にその旨を書く）。task 完了の後、最終レビューまでの間に公開リモートを `--no-tags` なしで fetch しない。
- **Runner-up**: plan の承認のときにユーザーが先に `! git tag -d v0.7.0` を打つ — 確実だが、消す前の全タグの記録が task の Log に残らず、E4 の証拠が弱くなる。orchestrator が build の外で消す案は、どの task の Verify にも結び付かず、SC3 を持つ task が無くなる。PUBLISHING.md を変えない案は、同じ食い違いが次の fetch でまた生じうるのを放置する。
- **Evidence**: INTENT SC3・E4・N3・Risks（「guard が拒む可能性がある」）；DOCS-AUDIT.md §PUBLISHING.md の stale の行と R9；PUBLISHING.md:74-81；evidence-codebase.md §「ローカルのタグ `v0.x` は今も2つの付け方が混在し、`v0.7.0` だけ公開 libsekka の commit を指す」；ガードのソース（~/.gsd-path/runtimes/e05c5aad…/guard_hook.py:3387 は `tag` を既知のコマンドとして並べるだけで、削除を名指しで拒む規則は `update-ref` の削除（:418-426・:3931-3965）にしか見当たらない。:4834-4838 のコメントは「既定のタグの自動追従は、取り込んだコミットを指す欠けたタグを作る」と書く）
- **Confidence**: medium
- **Confidence note**: ガードが `git tag -d` を通すかは静的に読んだだけで、実行していない。`v0.7.0` が fetch の自動追従で入ったかは repo から判別できない（DOCS-AUDIT）。PUBLISHING.md の一行は再発を防ぐための追加で、ルーリング #1（fix-code）の範囲を広げないこと（タグの規則そのものは変えない）。

### D7 E2E の CI ジョブ（Q1 の裁定「Q1: (a)」）

- **Decision**: `.github/workflows/ci.yml` に `e2e` ジョブを足す。`runs-on: ubuntu-latest`、`container: archlinux:latest`、`if:` は付けない（既存の `on:` で pull_request と master への push の両方で走る）。手順は1本のシェルスクリプト（例: `.github/ci/e2e.sh`）にまとめ、ワークフローはそれを呼ぶだけにする。スクリプトは (1) pacman で既存ジョブの依存に `python-pytest`・`python-jeepney`・`dbus`・`strace` を足して入れる、(2) libsekka を `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib`（`SEKKA_PREFIX` はリポジトリ直下の `.sekka-prefix`）、(3) fcitx5-sekka を `-DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" -DCMAKE_INSTALL_LIBDIR=lib64` で構成・ビルド・install（conftest の `lib64` の固定パスに CI 側で合わせ、conftest は変えない）、(4) `useradd -m tester` と `chown -R tester:` の後、`runuser -u tester -- env HOME=/home/tester SEKKA_PREFIX=... SEKKA_SKKJISYO_SOURCE=... SEKKA_E2E_REQUIRE_FULLDICT=1 python3 -m pytest -p no:cacheprovider e2e` を回す。SKK-JISYO.L はワークフローの `actions/cache` で、`FetchSkkJisyo.cmake` の SHA256 を鍵にキャッシュし、無ければ固定コミット `14a1df7e…` の raw URL から取得して `sha256sum -c` で確かめる。ランナーに近い条件の証拠として、task の Verify はこのスクリプトを手元の `podman run --cpus=2 archlinux:latest` の中で3回回し、3回とも 0 で終わることを確かめる（podman は手元にある。コンテナの中なので実デスクトップの fcitx5 にも `~/.config/fcitx5` にも触れない）。最初の1回を時間の閾値の実測として Log に残す。外れたテストが出たら閾値を緩めず（N1）、task を blocked で返してユーザーの裁定を求める。GitHub のランナー上での実際の結果は M003 の PR の CI で確かめ、憲章どおり CI が緑になるまで merge しない。
- **Runner-up**: (c) ubuntu-26.04 ネイティブ — conftest の `FCITX_ADDON_DIRS` の組み立てを multiarch パスに合わせて直す必要があり、`FCITX_ADDON_DIRS` の置き換えの挙動も未確認。(d) Nix — 手元と同じ fcitx5 5.1.16 だが closure の取得時間が未計測で、辞書が flake に無い。conftest の `lib64` の固定パスを直す案は、T-A と同じ `e2e/conftest.py` に触れて wave 内のファイルが重なるうえ、CI の1引数で済むので退けた。手順をワークフローの YAML に直接書く案は、手元のコンテナで同じ手順を再現できず、task Verify がランナーの手順と食い違うので退けた。
- **Evidence**: evidence-stack.md §「既存の archlinux コンテナのジョブで、E2E に要る fcitx5・dbus-daemon・jeepney がそろう」、§「conftest が `.sekka-prefix/lib64/fcitx5/sekka.so` を固定で見ており…」、§「コンテナのジョブは root で動き、E2E は一般ユーザーで回す必要がある」、§「隔離ハーネスはヘッドレスのランナーでそのまま成り立つ」、§「フル辞書は CI に無く、取得とキャッシュと `SEKKA_E2E_REQUIRE_FULLDICT=1` が要る」、§「時間の閾値を持つ E2E が、2 CPU の共有ランナーで不安定になるおそれがある」、§「archlinux:latest はローリングで…」；.github/workflows/ci.yml:29-61（既存の Arch ジョブ）；`which podman docker`（手元に両方ある、2026-11-28）
- **Confidence**: medium
- **Confidence note**: パッケージとパスは一次資料で確か。ランナーでも手元のコンテナでも、まだ一度も回していない。2 CPU で時間の閾値が通るかは low で、wave 2 の最初に実測する。手元の `--cpus=2` は共有 VM の揺れまでは再現しない。

## For the planner

- **Wave-1 blockers**: (1) D2 の回帰テストの第一案（Controller1 の切り替えなどで fcitx5 の入力メソッド名の表示を決定的に出せるか）を最初に確かめる。出せなければ設定の有無を確かめるテストに落とす。(2) D6 でガードが `git tag -d` を通すか。拒まれたら blocked で返し、ユーザーの `!` に回す。(3) Q1 は「Q1: (a)」と裁定された。E2E の CI の成功基準は define の Corrections（C1、SC5）で足してから計画する。wave 2 の blocker は D7 の 2 CPU での時間の閾値の実測。
- **Walking skeleton**: wave 1 の1つの wave に3つの task を並べる（ファイルが重ならないので並行できる）。T-A: `e2e/conftest.py`（D1）と回帰テストのファイル（D2）、SC1 を持ち、Verify は固定 CPU の再現10回・単独20回・同時実行の全体3回（D3）。T-B: `.github/workflows/ci.yml` と `tools/tests/test_commitlint.py`（D4・D5）、SC2 と E3 を持つ。T-C: `PUBLISHING.md` とローカルタグの削除（D6）、SC3 を持つ。SC4 は ship の project Verify。wave 1 は `full` のレビュー。wave 2 に T-D: `.github/workflows/ci.yml` の `e2e` ジョブと手順のスクリプト（D7）、SC5 を持ち、T-A（隔離設定の修正が無いと CI の E2E が揺れる）と T-B（同じ ci.yml）に依存する。Verify は `podman run --cpus=2 archlinux:latest` でスクリプトを3回。wave 2 も `full`。
- **Pitfalls → tasks**: fcitx5 の表示を、テストのヘルパーで `'石'` を捨てたり待ちを足したりして隠す → T-A（N1、D1 の Runner-up）。設定を Sekka ありの起動にだけ書き、Sekka なしの基準の起動（RSS・起動時間の比較相手）と条件がずれる → T-A。設定を `~/.config/fcitx5` や実 HOME に書く → T-A（N4）。修正の後でしか回さず、直したことの証拠が無い（16コアでは修正前も通る）→ T-A は固定 CPU の再現の red-before を Log に、green-after を Verify に。固定 CPU の番号を `3` のように決め打ちにする → T-A は `nproc` から選ぶ。同時実行の2本で `--basetemp` を共有する → T-A。試作のプローブ（worktree B の未追跡 `e2e/test_zz_probe_auxinfo.py`）を task のファイルに混ぜる → T-A（未追跡のまま、task の差分に入れない）。`fetch-depth` を書き忘れて浅い checkout のまま `af0ddd7..4dd6b58` が落ちる → T-B。履歴が無いときに skip する分岐を足す → T-B（E3）。新しいジョブに `if: github.event_name == 'pull_request'` を付けて push で走らなくなる → T-B（E2）。`v0.1.0`〜`v0.6.0` や公開側のタグに触れる、`git push --tags` を打つ → T-C（N3・E4）。task 完了の後に公開リモートを `--no-tags` なしで fetch して `v0.7.0` が戻る → T-C と ship（最終レビューの前に `git tag -l v0.7.0` を確かめる）。CI の E2E を root で回して CR-01 に当たる、`SEKKA_E2E_REQUIRE_FULLDICT=1` を忘れてフル辞書のテストが黙って skip する、`-DCMAKE_INSTALL_LIBDIR=lib64` を忘れて全件 fail する → T-D。2 CPU で時間の閾値が外れたのを閾値の拡大・skip・retry で通す → T-D（N1、blocked で返す）。手順をワークフローとスクリプトの二か所に書いて食い違う → T-D。

## User rulings

- Q1（NEEDS-USER）: E2E を GitHub Actions に載せるか。載せるなら define の Corrections で成功基準を足し、計画に wave を足す。費用は推定 6〜10 分／回（未計測）、Linux 2-core は $0.006/分で1回あたり約 $0.04〜0.06、モノレポは private なので月の無料枠（約2,000分）から引かれ、push と pull_request の両方で走らせると PR 1本で2回。選択肢: (a) 既存の archlinux コンテナのジョブを延長する（推奨。理由: 既存ジョブの pacman の依存・root と tester の回し方・所要 1分29秒がすでに実データで、追加の依存は `python-pytest`・`python-jeepney`・`dbus`・`strace` だけと一次資料で確かめてあり、載せる案の中で未知が最も少ない）— fcitx5 5.1.23、SKK-JISYO.L を固定コミットから取得して SHA を鍵に actions/cache、`SEKKA_SKKJISYO_SOURCE` と `SEKKA_E2E_REQUIRE_FULLDICT=1`、libsekka を `.sekka-prefix` に cinstall、`-DCMAKE_INSTALL_LIBDIR=lib64` を渡して conftest の `lib64` の固定パスに合わせる、`chown -R tester` して tester で pytest。残るリスク: 時間の閾値（起動差 10ms・往復 100ms）が 2 CPU の共有ランナーで揺れるおそれ（confidence low、未実測。N1 により閾値は広げられないので、外れたらもう一度裁定が要る）と、Arch のローリングで fcitx5 の版が手元の 5.1.16 から離れて動くこと（confidence high）。載せる場合は最初の task で数回の実測を取ること。(b) 今回は載せず後の milestone に回す — 安定化の milestone に未計測の不安定化の要因を持ち込まない。費用ゼロ、E2E は手元と ship の project Verify だけのまま。(c) ubuntu-26.04 ネイティブ — fcitx5 5.1.19、ただしアドオンが multiarch パスにあり conftest の `FCITX_ADDON_DIRS` の組み立てを直す必要がある（confidence medium）。(d) Nix（install-nix-action と `nix develop -c`）— 手元と同じ fcitx5 5.1.16 で版の揺れが最も小さいが、closure の取得時間は未計測で、SKK 辞書は flake に無く、Ubuntu ランナー上でも `lib64` の問題に当たりうる（confidence medium）。確度: 回せること自体は high に近い medium（ランナー上の実測は無い）。 → 裁定（2026-11-28）: 「Q1: (a)」。D7 に反映。成功基準は define の Corrections（C1）で SC5 として足す。
- Q2（plan の入口で生じた手続きの問い）: E2E の CI を成功基準としてどう扱うか。plan から define へ戻る修正の経路は、計画の下書きのコミットと research・decide のやり直しを要する。選択肢: (1) 成功基準を足さず、T-D を wave 2 に置いて Intent coverage を None とし、task の受け入れ基準と wave のレビューで確かめる（推奨）、(2) 正式な Corrections の経路で SC5 を足す、(3) M004 に分ける。 → 裁定（2026-11-28）: 「Q2: (1)」。INTENT の Scope: in の「載せるなら define の Corrections で成功基準を足す」はこの裁定で置き換える。最終レビューは E2E の CI を成功基準として判定しない。ランナー上の結果は M003 の PR の CI で確かめ、緑になるまで merge しない。
- Q3（plan の承認時）: DOCS-AUDIT #1 の「PUBLISHING.md は変えない」と D6 の `--no-tags` の一行が食い違う。 → 裁定（2026-11-28）: 「Q3: (a)  approve」。一行の追加を認め、タグの規則は変えない。

## Still unknown

- D2 の回帰テストで、fcitx5 の入力メソッド名の表示を決定的に起こせるか — wave-1 spike（T-A の最初）
- どの watcher が `'石'` を出したか（グループ変更の30msのタイマーという推定）を fcitx5 のログで直接確かめていない — accept risk（設定で止まること・止めると通ることは実測済みで、修正はこの推定に依存しない）
- M003 inspect の1回の失敗が同じ仕組みだったか（その時の assert の文は残っていない）— accept risk（同じテストの同じ step が、同じ値 `'石'` で再現している）
- ガードが `git tag -d v0.7.0` を通すか — wave-1 spike（T-C。拒まれたらユーザーの `!`）
- D3 の「同じ sidecar で2本を同時に」が SC1 の「2つの worktree」として認められるか — accept risk（認められなければ orchestrator が isolation.py で2つ目の使い捨ての worktree を用意する）
- 新しい `tools-tests` ジョブがランナー上で通るか（未実行）— accept risk（PR の CI の初回の結果で確かめる）
- 時間の閾値を持つ E2E が 2 CPU の共有ランナーで外れるか — wave-2 spike（T-D の最初に `--cpus=2` のコンテナで実測。外れたら blocked でユーザーの裁定）
- GitHub のランナー上で `e2e` ジョブが通るか — accept risk（M003 の PR の CI で確かめ、緑になるまで merge しない）
- 試作のプローブ `e2e/test_zz_probe_auxinfo.py`（research の worktree B に未追跡で残る）の片付け — accept risk（追跡していないファイルで、M003 の差分に入れない。消すならユーザーが手で消す）
