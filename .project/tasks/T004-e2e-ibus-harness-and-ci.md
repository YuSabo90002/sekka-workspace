---
id: T004
title: e2e-ibus に隔離した ibus-daemon の E2E のハーネスと歩く骨組みのテストを作って pytest-xdist で通し、ルート CI に ibus-sekka と e2e-ibus のジョブを足す
wave: 1
deps: [T003]
status: done
agent: build_T004
base: 6cd255e51d825d28c12a3515ae23afa4414d1306
worktree: null
task_branch: null
files:
  - e2e-ibus/conftest.py
  - e2e-ibus/pytest.ini
  - e2e-ibus/ibus_helpers.py
  - e2e-ibus/test_walking_skeleton.py
  - e2e-ibus/test_isolation_invariants.py
  - .github/workflows/ci.yml
  - .github/ci/e2e-ibus.sh
  - tools/tests/test_public_workflows.py
---

# T004 — e2e-ibus に隔離した ibus-daemon の E2E のハーネスと歩く骨組みのテストを作って pytest-xdist で通し、ルート CI に ibus-sekka と e2e-ibus のジョブを足す

## Context

IBus 版の E2E は新しい最上位のディレクトリ `e2e-ibus/`（自前の `conftest.py`・`pytest.ini`、テストとコメントは日本語）に置き、既存の `e2e/` のファイルは import も変更もしない（SYNTHESIS 決定「隔離した ibus-daemon の E2E のハーネス」、INTENT Scope: out「`e2e/conftest.py` の変更」）。各テストが自前の dbus-daemon と ibus-daemon を持ち、何も共有せず、最初から `pytest-xdist` で並列に走らせて CI のゲートに入れる（INTENT SC2・E7、Constraints「E2E の CI」）。研究の実験（evidence-pitfalls.md）で、完全に隔離した ibus-daemon にエンジンを登録して打鍵からプリエディットと確定を読み取れ、8並列でも干渉せず実デスクトップの IBus のファイルも変わらなかったが、pytest-xdist そのものと ibus-sekka のエンジンではまだ走らせていない（confidence medium）。この task が T003 のエンジンをその形で通す歩く骨組みで、ルート CI に `ibus-sekka`（cargo のゲート）と `e2e-ibus`（Arch のコンテナの ibus 1.5.35）のジョブを足す（決定「ルート CI のジョブの形」）。

## Approach

- 隔離（ハーネス、`e2e-ibus/conftest.py`）: テストごとに `tempfile.mkdtemp(dir="/tmp", prefix="sekka-ibus-")` の短い一意のディレクトリを作り（`tmp_path` を `XDG_CACHE_HOME` にするとソケットのパスが 108 バイトで黙って切られて並列で衝突する）、その下に HOME・`XDG_CONFIG_HOME`・`XDG_CACHE_HOME`・`XDG_DATA_HOME`・`XDG_DATA_DIRS`・`XDG_RUNTIME_DIR`・component のディレクトリ・アドレスファイルを置く。
- 自前の dbus-daemon: servicedir を書かず、policy は既存の `e2e/conftest.py` の `_DBUS_CONF_TEMPLATE` と同じ（減らすと ibus-daemon への返答が落ちる）。中身は写す（import しない）。`dbus-run-session` は使わない。バス名は推測しにくい一意の名前にする。
- ibus-daemon の環境は `os.environ.copy()` からの引き算でなく空から組む: `PATH`・上の HOME と XDG の6つ・`DBUS_SESSION_BUS_ADDRESS`（自前のバス）・`IBUS_ADDRESS_FILE`（一時ディレクトリの下の固定のファイル。コンテナに machine-id が無いことがあるので名前を計算しない）・`IBUS_COMPONENT_PATH`（一時ディレクトリの下の component のディレクトリ）・`GSETTINGS_BACKEND=memory`・`LANG` など最小限。`DISPLAY`・`WAYLAND_DISPLAY`・`IBUS_ADDRESS` は入れない。`USER` は上書きしない（ibus-daemon のログインユーザーの検査）。
- 起動の引数: `ibus-daemon --panel=disable --emoji-extension=disable --config=disable --cache=none --address=unix:tmpdir=` ＋一時ディレクトリ ＋ `--verbose`。`--replace`・`--xim`・`--single` は付けない（実デスクトップの fcitx5 が IBus を装っていて、環境が漏れると即終了か実の fcitx5 に `Exit` が飛ぶ。evidence-pitfalls.md）。`--cache=none` は固定（システムのキャッシュで Sekka が見つからない不定の失敗を防ぐ）。標準出力と標準エラーは一時ディレクトリの下のログに書く（エンジンはこれを継ぐ）。`start_new_session=True` で新しいプロセスグループにする。
- 門番: 起動の前に、環境と引数を検査する関数（例 `assert_ibus_isolation(env, argv)`）を必ず通す。既存の `assert_isolation_invariants` の3条件（自前のバス・HOME と XDG が隔離先の下・`DISPLAY`・`WAYLAND_DISPLAY` が無い）に、`IBUS_ADDRESS` が無いこと、`IBUS_ADDRESS_FILE`・`IBUS_COMPONENT_PATH` が一時ディレクトリの下であること、引数に `--replace` が無く `--cache=none`・`--config=disable`・`--panel=disable`・`--emoji-extension=disable` があることを足す。
- component: T003 の雛形 `ibus-sekka/data/sekka.xml.in` の `@ENGINE_EXEC@` を実行ファイルの絶対パスに置き換え、テストごとの component のディレクトリに `sekka.xml` として置く。
- 辞書: `sekka-dict-tool convert` で `e2e/fixtures/uppercase-rescue-dict.skk`（読むだけ。打鍵表の5行に要る かんじ・かんj・おこなu がある）を変換し、xdist の worker ごとに1回（`scope="session"` の fixture と `tmp_path_factory`）。変換した辞書はテストごとの `XDG_DATA_DIRS` の下のディレクトリ `ibus-sekka` にファイル `master-dict.db` として置き（本番と同じ探し方でエンジンに見つけさせる。テスト専用の口を作らない）、ユーザー辞書はテストごとの `XDG_DATA_HOME` の下にできる。生成した辞書は書き込みビットが無い（root では書き込みの検査が常に通って CR-01 がマスター辞書を拒むので、E2E は一般ユーザーで走らせる）。
- 実行ファイル: Interface contract の2つの build の成果物を使い、ハーネスでは `cargo build` を走らせない（xdist の worker ごとに走らせない）。無ければ skip でなく、build のコマンドを示して失敗にする。凍結した `.planning/config.json` は読まない。
- クライアント（`e2e-ibus/ibus_helpers.py`）: jeepney（既存の依存。PyGObject は足さない）。手順は、シグナルのフィルタを先に張る（jeepney の `send_and_get_reply` は待っている間に届いたシグナルを捨てる）→ `org.freedesktop.IBus.CreateInputContext` → `SetCapabilities`（PREEDIT_TEXT `1 << 0` と FOCUS `1 << 3`）→ `FocusIn` → `org.freedesktop.IBus.SetGlobalEngine("sekka")`（InputContext の `SetEngine` は使えない）→ エンジンが起動するのを待つ。打鍵は GTK と同じ keyval・state（`K` は keyval `K` と SHIFT、`j`+Ctrl は keyval `j` と CONTROL、離しは RELEASE を足す、keycode は X の値から 8 を引いた evdev の値）で合成し、押しと離しの両方を送る。ポータルへの Ping の失敗のログは失敗扱いしない。
- 後始末: ibus-daemon のプロセスグループごと `os.killpg` で止め（エンジンは daemon のプロセスグループに入り、接続が切れたら終わる）、dbus-daemon を止め、一時ディレクトリを消す。テストが失敗したときはログの末尾を失敗の文に含める。
- 歩く骨組みのテスト（`test_walking_skeleton.py`）: エンジン Sekka が選ばれていること（`GetGlobalEngine` の名前が `sekka`）、`Kanji` を打って Ctrl-J でプリエディットが 漢字・カーソル 2、続く Enter で `("commit", "漢字")` が `("reply", False)` より先に届くこと。
- 隔離の不変条件のテスト（`test_isolation_invariants.py`）: 門番の関数が、`IBUS_ADDRESS` の漏れ・`DISPLAY`・`WAYLAND_DISPLAY` の漏れ・隔離先の外の HOME と XDG・自前でないバス・`--replace` の付いた引数・`--cache=none` の無い引数をそれぞれ拒むこと。fixture が起こした ibus-daemon とエンジンの `/proc/PID/environ`・`/proc/PID/cmdline` が不変条件を満たすこと。2つのテストが同時に走っても一時ディレクトリ・バス・アドレスファイルが別であること（E7）。
- 判断の禁止 N1（INTENT Prohibitions、criterion SC2）: Must not「実デスクトップの IBus・fcitx5 の設定（`~/.config/ibus`・`~/.config/fcitx5`・dconf）や、動いている ibus-daemon に触れる」。Detail「E2E と試作は専用の HOME・XDG・自前の dbus-daemon だけを使い、`dbus-run-session` を使わず、`DISPLAY`・`WAYLAND_DISPLAY` を外す。レビューはハーネスの環境変数と起動の引数を見る」。実の `~/.config/ibus` などのパスをハーネスに書かない。
- ルート CI（`.github/workflows/ci.yml`）: 既存の10のジョブと `.github/ci/e2e.sh` には触れず、末尾に2つ足す。(1) `ibus-sekka`: `ubuntu-latest`、`dtolnay/rust-toolchain@master` で 1.100.1（clippy・rustfmt）、`working-directory: ibus-sekka` で `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo build --release --locked`・`cargo test --locked`、windows-sekka のジョブと同じ「`[patch]` が手元の libsekka を使う」の検査（`cargo metadata` で `sekka` の source が無く、manifest がモノレポの `libsekka/Cargo.toml`）。(2) `e2e-ibus`: `ubuntu-latest` に `container: archlinux:latest`、checkout の後に `bash .github/ci/e2e-ibus.sh` の1段だけ（手順はスクリプトに置く。既存の `e2e` ジョブと同じ考え方）。
- `.github/ci/e2e-ibus.sh`: `set -euo pipefail`。`.github/ci/e2e.sh` と同じく、root で使い捨てのコンテナの中でだけ走る検査をする。pacman で `base-devel git rust ibus dbus python-pytest python-pytest-xdist python-jeepney` などを入れ、一般ユーザー `tester` を作り、`sekka-dict-tool` と ibus-sekka を Interface contract のコマンドで一度ビルドし、`runuser -u tester -- env HOME=/home/tester ... python3 -m pytest -p no:cacheprovider -n auto` を `e2e-ibus/` で走らせる（`USER` は runuser が設定するので上書きしない）。
- `tools/tests/test_public_workflows.py` の `test_root_ci_jobs` が固定しているルート ci.yml のジョブの一覧に `ibus-sekka`・`e2e-ibus` を足す（ほかのテストと期待は変えない）。
- CI の run（SC2 の緑）: この task の land の後、orchestrator が使い捨てのブランチ `wip/m029-ci` の draft PR でルート CI を回し、run の結論とジョブの id を task の Log に残す（作者の push の許可が要る。LESSONS 023・024）。

## Interface contract

- IBus 版の手元のコマンド（`CLAUDE.md` のコマンドの節に書く。T004 のハーネスはこの形で動く）:
  - `(cd ibus-sekka && cargo build --release --locked)`
  - `(cd ibus-sekka && cargo test --locked)`
  - `(cd ibus-sekka && cargo clippy --locked --all-targets -- -D warnings)`
  - `(cd ibus-sekka && cargo fmt --check)`
  - `(cd libsekka && cargo build --release --bin sekka-dict-tool)`
  - `(cd e2e-ibus && pytest -n auto)`
  - E2E のハーネスは、上の2つの build の成果物 `ibus-sekka/target/release/ibus-engine-sekka` と `libsekka/target/release/sekka-dict-tool` を使い、無ければ skip でなく失敗にする。
- エンジンの成果物（T003 が作り、T004 と T005 が使う）:
  - crate: `ibus-sekka/Cargo.toml` の package `ibus-sekka`、実行ファイル `ibus-engine-sekka`。`ibus-sekka/` で `cargo build --release --locked` すると `ibus-sekka/target/release/ibus-engine-sekka` ができる。`sekka` への依存は `{ git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.0" }` で、モノレポではルートの `.cargo/config.toml` の `[patch]` で `libsekka/` になる
  - 起動: `ibus-engine-sekka --ibus`。IBus のバスを、環境変数 `IBUS_ADDRESS` → `IBUS_ADDRESS_FILE` が指すファイルの `IBUS_ADDRESS=` の行 → `$XDG_CONFIG_HOME/ibus/bus/` の下の machine-id とホストと表示番号の名前のファイル（`XDG_CONFIG_HOME` が無ければ `$HOME/.config`、`DISPLAY`・`WAYLAND_DISPLAY` が無ければ `unix-0`）の `IBUS_ADDRESS=` の行、の順で探してつなぎ、名前 `org.freedesktop.IBus.Sekka` を取り、`/org/freedesktop/IBus/Factory` に `org.freedesktop.IBus.Factory.CreateEngine` を出す。エンジンの名前は `sekka`。バスとの接続が切れたら終わる
  - component の雛形: `ibus-sekka/data/sekka.xml.in`。根の要素が `component` で、その `name` が `org.freedesktop.IBus.Sekka`、`exec` の要素は1行で中身がちょうど `@ENGINE_EXEC@ --ibus`、`engines` の下に `engine` が1つで、その `name` が `sekka`・`language` が `ja`・`layout` が `default`・`longname` が `Sekka`。使う側は文字列 `@ENGINE_EXEC@` を実行ファイルの絶対パスに置き換え、`sekka.xml` という名前で component のディレクトリに置く
  - 辞書: ユーザー辞書は `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（`XDG_DATA_HOME` が無いか空なら `$HOME/.local/share`）。マスター辞書は相対パス（ディレクトリ `ibus-sekka` の下のファイル `master-dict.db`）を、`$XDG_DATA_HOME`、`$XDG_DATA_DIRS` の各要素（無いか空なら `/usr/local/share:/usr/share`）、ビルド時の環境変数 `IBUS_SEKKA_DATADIR`（`option_env!`、ビルドのときに与えられたときだけ）の順に探し、最初に見つかったものを開く。開けなければ無しで続ける
  - ログ: 標準エラーだけに出し、打鍵・プリエディット・確定の中身を含めない（パス・件数・失敗の種類は出してよい）
- E2E のハーネスの API（T004 が作り、T006 が使う）:
  - `e2e-ibus/conftest.py` の関数スコープの fixture `ibus_sekka` が `IBusSession`（`e2e-ibus/ibus_helpers.py`）を返す。返す時点で、そのテスト専用の dbus-daemon と ibus-daemon が動き、InputContext に `SetCapabilities`（PREEDIT_TEXT と FOCUS）と `FocusIn` を済ませ、`SetGlobalEngine("sekka")` でエンジン Sekka が選ばれ、`events` は空。マスター辞書は `e2e/fixtures/uppercase-rescue-dict.skk` を `sekka-dict-tool convert` したもの
  - `IBusSession.process_key(keyval: int, keycode: int, state: int) -> bool`: `ProcessKeyEvent` を1つ送って返答を返し、返答を `("reply", 返答)` として `events` に足す。返答より前に届いたシグナルは、それより前に `events` に入っている
  - `IBusSession.tap(keyval: int, keycode: int, state: int = 0) -> tuple[bool, bool]`: 押し（`state`）と離し（`state | RELEASE_MASK`）を続けて `process_key` で送り、2つの返答を返す
  - `IBusSession.type_text(text: str) -> list[bool]`: ASCII の英字を1文字ずつ GTK と同じ keyval・state（大文字は大文字の keyval と `SHIFT_MASK`）と `keycode_of` の keycode で `tap` し、押しの返答の列を返す
  - `IBusSession.events: list[tuple]`: 届いた順の記録。`("commit", text: str)`・`("preedit", text: str, cursor_pos: int, visible: bool)`・`("reply", handled: bool)`
  - `IBusSession.clear_events() -> None`、`IBusSession.focus_out() -> None`、`IBusSession.focus_in() -> None`、`IBusSession.reset() -> None`（InputContext の `FocusOut`・`FocusIn`・`Reset` を呼び、それによって届くシグナルを `events` に入れ終えてから返る）
  - `IBusSession.daemon_log: pathlib.Path`: ibus-daemon の標準出力と標準エラーのファイル（エンジンはこれを継ぐ）
  - `e2e-ibus/ibus_helpers.py` の定数と関数: `SHIFT_MASK = 1 << 0`・`LOCK_MASK = 1 << 1`・`CONTROL_MASK = 1 << 2`・`MOD1_MASK = 1 << 3`・`MOD2_MASK = 1 << 4`・`MOD4_MASK = 1 << 6`・`SUPER_MASK = 1 << 26`・`RELEASE_MASK = 1 << 30`・`KEYVAL_RETURN = 0xFF0D`・`KEYVAL_BACKSPACE = 0xFF08`、`keycode_of(keyval: int) -> int`（英字・Return・BackSpace の evdev の keycode を返す）

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: `e2e-ibus/` のハーネスが、テストごとに一意の短い一時ディレクトリ・servicedir の無い自前の dbus-daemon・空から組んだ環境の ibus-daemon（Approach の引数、`--replace` なし）を起こし、起動の前に門番を通し、後始末でプロセスグループごと止める。`(cd e2e-ibus && python3 -m pytest -n 4 test_walking_skeleton.py test_isolation_invariants.py)` が dev shell（ibus 1.5.33）で緑で、並列のテストが一時ディレクトリ・バス・アドレスファイルを共有しない（E7）。
2. 歩く骨組み: `test_walking_skeleton.py` が、エンジン Sekka が選ばれ、`Kanji` + Ctrl-J でプリエディットが 漢字・カーソル 2、続く Enter で 漢字 の確定が返答 FALSE より先に届くことを確かめて緑。
3. SC2: ルート ci.yml に `ibus-sekka`（fmt・clippy 警告ゼロ・release の build・test、`--locked`、`[patch]` の検査）と `e2e-ibus`（`archlinux:latest` のコンテナで `bash .github/ci/e2e-ibus.sh`）のジョブが加わり、既存の10のジョブは base 01c61ac と同じ。`.github/ci/e2e-ibus.sh` が `pytest -n auto` を一般ユーザー `tester` で走らせる。`tools/tests/test_public_workflows.py` が新しいジョブの一覧で緑。
4. N1: `test_isolation_invariants.py` が、門番が漏れた環境（`IBUS_ADDRESS`・`DISPLAY`・`WAYLAND_DISPLAY`・隔離先の外の HOME と XDG・自前でないバス）と危険な引数（`--replace`、`--cache=none` の欠け）を拒み、起こした ibus-daemon の環境と引数が不変条件を満たすことを確かめて緑。ハーネスは `dbus-run-session` を使わず、実の `~/.config/ibus`・`~/.config/fcitx5` を読まない。
5. `e2e/` と `.github/ci/e2e.sh` は base 01c61ac から変わらない。`e2e-ibus/` は `e2e/` のモジュールを import せず、`.planning/` を読まない。
6. land の後のルート CI の run（使い捨てのブランチの draft PR）で `ibus-sekka`・`e2e-ibus` と既存のジョブが緑であることを、orchestrator が run の結論とジョブの id で Log に残す（この task の Verify の外）。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo build --release --locked)
bash -n .github/ci/e2e-ibus.sh
grep -qF -- "-n auto" .github/ci/e2e-ibus.sh
python3 -m pytest -p no:cacheprovider tools/tests/test_public_workflows.py
B="$(mktemp)"
git show 01c61ac02b12f07c6db24cb75b5799e27c591f58:.github/workflows/ci.yml > "$B"
python3 -c "import sys, yaml; o = yaml.safe_load(open(sys.argv[1])); n = yaml.safe_load(open(\".github/workflows/ci.yml\")); assert all(n[\"jobs\"].get(k) == v for k, v in o[\"jobs\"].items()), \"既存のジョブが変わった\"; assert set(n[\"jobs\"]) - set(o[\"jobs\"]) == {\"ibus-sekka\", \"e2e-ibus\"}; j = n[\"jobs\"][\"e2e-ibus\"]; assert j[\"container\"] == \"archlinux:latest\"; assert any(\"e2e-ibus.sh\" in s.get(\"run\", \"\") for s in j[\"steps\"])" "$B"
rm -f "$B"
git diff --quiet 01c61ac02b12f07c6db24cb75b5799e27c591f58 -- e2e .github/ci/e2e.sh
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n 4 test_walking_skeleton.py test_isolation_invariants.py'
```

Heavy: yes

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — coder (build_T004): `e2e-ibus/` を新設。`conftest.py` はテストごとに `tempfile.mkdtemp(dir="/tmp", prefix="sekka-ibus-")` の下に HOME・XDG・component のディレクトリ・`IBUS_ADDRESS_FILE` を作り、servicedir の無い自前の dbus-daemon（policy は `e2e/conftest.py` の `_DBUS_CONF_TEMPLATE` を写したもの、バス名 `sekka-ibus-e2e-<pid>-<uuid>`、環境は PATH・HOME・LANG だけ）と、空から組んだ環境（許す変数の一覧を assert）の ibus-daemon（`--panel=disable --emoji-extension=disable --config=disable --cache=none --address=unix:tmpdir=<root>/s --verbose`、`start_new_session=True`）を起こす。起動の前に門番 `assert_ibus_isolation(env, argv, root)`（自前のバス・HOME/XDG/IBUS_ADDRESS_FILE/IBUS_COMPONENT_PATH が隔離先の下・XDG_DATA_DIRS は隔離先の下か読むだけの /nix/store（nix の ibus-daemon のラッパーが前に足すため）・IBUS_ADDRESS/DISPLAY/WAYLAND_DISPLAY のキーが無い・`--replace`/`-r`/`--xim`/`--single` が無く4つの disable/none がある・ソケットが隔離先の下）を通す。component は `sekka.xml.in` の `@ENGINE_EXEC@` を置き換えて置き、辞書は worker ごとに1回 `sekka-dict-tool convert` したものを `XDG_DATA_DIRS/ibus-sekka/master-dict.db` に写す。実行ファイルが無ければ build のコマンドを示して fail。後始末は ibus-daemon と dbus-daemon をプロセスグループごと SIGTERM（残れば SIGKILL）し一時ディレクトリを消す。失敗したテストの報告に daemon のログの末尾を足す（`pytest_runtest_makereport`）。fixture は Interface contract の `ibus_sekka`、ほかに `isolated_ibus`・`isolated_ibus_factory`・`master_dict_db`。`ibus_helpers.py` は jeepney で、接続の直後に signal のフィルタを張り、返答ごとにフィルタの中身を `events` に移してから `("reply", …)` を足す。FocusOut/FocusIn/Reset は返答の後 0.2 秒静かになるまで受け取る。`.github/workflows/ci.yml` の末尾に `ibus-sekka`・`e2e-ibus` を足し（既存の10は不変）、`.github/ci/e2e-ibus.sh` は pacman → `tester` → 2つの build → `runuser -u tester -- env HOME=… python3 -m pytest -p no:cacheprovider -rA -n auto`。`tools/tests/test_public_workflows.py` の `test_root_ci_jobs` の一覧に2つ足した。`e2e/`・`.github/ci/e2e.sh` は触れていない。実の `~/.config/ibus` などのパスはハーネスに無い。
  - 手元（dev shell、ibus 1.5.33）: `pytest -n 4 test_walking_skeleton.py test_isolation_invariants.py` 37 passed（0.7 秒台）、`-n 8` の全体を5回続けて 37 passed ×5、後に `/tmp/sekka-ibus-*` とエンジンのプロセスは残っていない。`[patch]` の検査のスクリプトは手元で `sekka comes from …/libsekka/Cargo.toml`。Arch のコンテナ（ibus 1.5.35）と CI では未実行（AC6 は land の後に orchestrator）。
  - Verify（`dispatch_driver.py verify --task-id T004`）: status pass、exit 0（tools/tests 39 passed、e2e-ibus 37 passed。この出力はエビデンスではない）。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling async-trait v0.1.92
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling polling v3.12.0
     Compiling tracing v0.1.45
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling enumflags2 v0.7.12
     Compiling zcheapstr v1.4.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 11.59s
  ```
- orchestrator CI evidence（AC6・SC2）: 使い捨てのブランチ wip/m029-ci（head eda1accf4f97695745e70e83a95241e76dc7c1f9）の draft PR #61 のルート CI run 50481253119 が success（全12ジョブ緑）。e2e-ibus（Arch の ibus 1.5.35-1、job 155763592614）は `-n auto` で 4 workers・`37 passed in 0.95s`、ibus-sekka（job 155763592703）も success。既存の10のジョブも緑。URL: https://github.com/YuSabo90002/sekka-workspace/actions/runs/50481253119
