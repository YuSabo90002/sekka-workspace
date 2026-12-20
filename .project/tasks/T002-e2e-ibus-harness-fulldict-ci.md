---
id: T002
title: e2e-ibus のハーネスを候補表と補助の文字が観測できる形に作り替え、フル辞書の fixture と歩く骨組みの E2E（候補表 → ページ送り → ラベルで確定）を通し、CI の e2e-ibus ジョブにフル辞書の取得とキャッシュを足す
wave: 1
deps: [T001]
status: done
agent: build_T002
base: 868e4d3786ba50816f9492d0e88b4aa38d04aa53
worktree: null
task_branch: null
files:
  - e2e-ibus/ibus_helpers.py
  - e2e-ibus/conftest.py
  - e2e-ibus/test_candidate_window.py
  - e2e-ibus/test_isolation_invariants.py
  - .github/ci/e2e-ibus.sh
  - .github/workflows/ci.yml
  - tools/tests/test_public_workflows.py
---

# T002 — e2e-ibus のハーネスを候補表と補助の文字が観測できる形に作り替え、フル辞書の fixture と歩く骨組みの E2E（候補表 → ページ送り → ラベルで確定）を通し、CI の e2e-ibus ジョブにフル辞書の取得とキャッシュを足す

## Context

今の e2e-ibus（M029、60 件）は候補表と補助の文字を観測できない: ハーネス（`e2e-ibus/ibus_helpers.py` の `IBusSession`）は `SetCapabilities` に `PREEDIT_TEXT | FOCUS` だけを送り、`--panel=disable` の ibus-daemon は capabilities のビットだけで「クライアントへ DBus のシグナル」か「パネルへ glib のシグナル」かを振り分けるので、ビットが無いと `UpdateLookupTable`・`UpdateAuxiliaryText` は黙って消える（evidence-pitfalls.md）。今のハーネスは新しいシグナルを読み捨て、0.2 秒の静けさで抜ける待ち方は時計の表示を取り違えうる。SYNTHESIS の決定「E2E のハーネスの作り替え」: (1) capabilities を `PREEDIT_TEXT | AUXILIARY_TEXT | LOOKUP_TABLE | FOCUS` にする（パネルは起こさない）、(2) 候補表と aux の信号を既存の `events` と別の記録の列に入れ、Update と Show/Hide から今の見える状態を組み立てる、(3)「この状態になるまで待つ」補助、(4) ビットが入っていることを事前条件にして「出ないこと」（E2）が偽の合格にならないようにする、(5) FocusOut で daemon 自身が送る空の `Update*` をエンジン由来と区別しない判定。決定「e2e-ibus のフル辞書の取り方」: CI の `e2e-ibus` ジョブ（`archlinux:latest`）で fcitx5 の `e2e` ジョブと同じ pin（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の commit と SHA256）で SKK-JISYO.L を取り `actions/cache` で持つ、pin は1か所から読み値を写さない、conftest の fixture は環境変数 → 手元の候補の順で探して SHA256 を確かめ、無いか合わなければ skip でなく失敗にする、変換は session（worker ごとに1回）。ジョブの key は fcitx5 と共有しない（path が違うと共有されない）。この task が歩く骨組み（SYNTHESIS「Walking skeleton」）の E2E を通す: `Kanji` + Ctrl-J → 第1候補、もう一度 Ctrl-J → 候補表（今のページ、ラベル `a. `〜、縦、cursor）→ Ctrl-N → ラベルのキーで確定 → 候補表が隠れる。エンジンの表示は T001 が Interface contract のとおりに送る。

## Approach

- ハーネス（`e2e-ibus/ibus_helpers.py`）: Interface contract「e2e-ibus のハーネスの API」をそのまま実装する。`_move_signals` で `UpdateLookupTable`（`(sa{sv}uubbiavav)` の variant を読み解く。jeepney の variant は `(signature, value)` の組で、候補とラベルの各要素は IBusText の variant）・`ShowLookupTable`・`HideLookupTable`・`UpdateAuxiliaryText`・`ShowAuxiliaryText`・`HideAuxiliaryText` を `ui_events` に入れ、既存の `events`（commit・preedit・reply）と `preedit_attrs` の形と順は変えない（既存の 60 件はタプルの形で比べている。LESSONS 013: 書き換えてよい既存のテストは打鍵の箇所から探す — 既存のテストは `events` と `preedit_attrs` と `_drain_quiet` の振る舞いだけに依るので、変えないことで守る）。`wait_until`・`wait_for` は締切まで `recv_messages` で受け取り続け、0.2 秒の静けさで抜けない。`lookup_state`・`aux_state` は「最後の Update の visible とその後の Show/Hide」から見える状態を組み立て、FocusOut で daemon 自身が送る空の Update もエンジン由来と同じに扱う。
- 事前条件（決定の (4)）: `start()` で capabilities に `CAP_AUXILIARY_TEXT` と `CAP_LOOKUP_TABLE` が入っていなければ `IBusError` にし、`e2e-ibus/test_isolation_invariants.py` に、セッションの `capabilities` が4つのビットを持つことの検査を足す。
- フル辞書（`e2e-ibus/conftest.py`）: `fulldict_db`・`dict_from_skk`・`ibus_sekka_factory` を Interface contract のとおりに足す。SHA256 の期待値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` から読み（値をテストに写さない）、探し方は `e2e/conftest.py` の `_skkjisyo_candidates`・`_find_skkjisyo` と同じ順を e2e-ibus 側に写す（`e2e/` は import も変更もしない。INTENT Scope: out）。SHA256 が合わない候補は使わず次へ、全滅なら `pytest.fail`（`SEKKA_E2E_REQUIRE_FULLDICT` の有無に関わらず）。生成した辞書の書き込みビットが無いこと（CR-01）を既存の `master_dict_db` と同じく確かめる。探し方の純粋な部分（候補の順・SHA の合わない候補を飛ばす・全滅で失敗）を `test_isolation_invariants.py` で、実際の辞書を作らずに確かめる。既存の `start_isolated_ibus(master_dict)` を `ibus_sekka_factory` から使い、隔離の規則（テストごとに自前の dbus-daemon と ibus-daemon、servicedir なし、専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし、`dbus-run-session` と `ibus-daemon --replace` は使わない、`--panel=disable` のまま）は変えない（`CLAUDE.md`「E2E の安全」）。
- 歩く骨組みの E2E（`e2e-ibus/test_candidate_window.py`、新しいファイル、テストとコメントは日本語）: `ibus_sekka_factory(fulldict_db)` で、`Kanji` + Ctrl-J の後は候補表が見えない（第1候補の表示中）、もう一度 Ctrl-J で候補表が見え、page_size 7・orientation 1・cursor_visible true・round false・cursor_pos 0・ラベルが `("a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. ")`・候補が7件、Ctrl-N で候補が入れ替わる（ラベルは同じ）、ラベルのキー `a` でそのページの先頭の候補が `CommitText` に届き、候補表が隠れ、Ctrl-J 以外で確定した後の `reply` が True（改行が入らない）。期待の候補の文は fcitx5 版の E2E（`e2e/test_candidate_paging.py`・`e2e/test_key_operations.py` など、読むだけ）の同じ辞書の期待から写す。`-n auto` で並列に走り、テスト同士で何も共有しない。
- CI（`.github/ci/e2e-ibus.sh`・`.github/workflows/ci.yml`）: `e2e-ibus` ジョブに、cache の key を出すステップ（`.github/ci/e2e-ibus.sh` に `--skkjisyo-sha256` のような、pin を `FetchSkkJisyo.cmake` から読んで出すだけの入口を足す形など）と `actions/cache@v4`（e2e-ibus のジョブだけの path と key）を足す。`actions/cache` は tar と zstd を使うので、コンテナに無ければその前のステップで入れる。スクリプトは cache の path にファイルがあり SHA256 が合えば使い、無ければ pin の commit から `curl` で取り `sha256sum -c` で確かめ、`SEKKA_SKKJISYO_SOURCE` を付けてテストを走らせる（`.github/ci/e2e.sh` の形に倣うが、`e2e.sh` は変えない）。ほかのジョブ（`e2e`・`ibus-sekka` を含む）は変えない。CI の e2e-ibus は Arch の rolling の rust でビルドするので、1.100.1 より新しい機能に頼らない（SYNTHESIS (g)）。
- ワークフローの検査（`tools/tests/test_public_workflows.py`）: ルート ci.yml の `e2e-ibus` ジョブが `archlinux:latest` で `actions/cache@v4` を持ち、その key が `.github/ci/e2e-ibus.sh` の出す SHA256 から作られ、スクリプトが `FetchSkkJisyo.cmake` から pin を読むことの検査を足す。既存の検査（ジョブの並び `test_root_ci_jobs` など）は緑のまま。
- ログ・表示の中身をテストの出力に書くのはよいが、ハーネスはエンジンのログに何も足させない。

## Interface contract

<!-- エンジンの表示の信号（T001 が定める。T002・T003・T005・T006 が使う） -->

- `org.freedesktop.IBus.Engine.UpdateLookupTable(v table, b visible)`。`table` は `(sa{sv}uubbiavav)` の variant: `("IBusLookupTable", {}, page_size: u32, cursor_pos: u32, cursor_visible: bool, round: bool, orientation: i32, candidates: av, labels: av)`。`candidates`・`labels` の各要素は `ibus_text()` の IBusText `(sa{sv}sv)`（属性なし）の variant。
- 候補があるとき（`sekka_context_get_candidate_count` > 0 かつ `sekka_context_get_page_start` ≥ 0）: page_size = 7（選択キー `asdfjkl` の数）、candidates = `sekka_context_get_candidates` の `[page_start, page_start + page_candidate_count)`（libsekka の順のまま）、labels = `sekka_context_get_page_label(0 .. page_candidate_count)` の文そのまま（例 `"a. "`、末尾の空白を含む。候補と同じ数）、cursor_pos = `get_candidate_index - get_page_start`、cursor_visible = true、round = false、orientation = 1、visible = true。
- 候補が無いとき: page_size = 7、cursor_pos = 0、cursor_visible = true、round = false、orientation = 1、candidates と labels は空、visible = false。
- `org.freedesktop.IBus.Engine.UpdateAuxiliaryText(v text, b visible)`。`text` は `ibus_text()` の IBusText（属性なし）の variant。中身は `sekka_context_get_purge_prompt` が空でなければそれ、空なら `sekka_context_get_live_guide`（ガイドの時計が鳴ったときは T003 の時計が持つ settled guide）。visible = 中身が空でないこと。
- 送り方: `Show*`/`Hide*` 系の信号は使わず、Update の2つを毎回 visible を明示して送る。`ProcessKeyEvent` で libsekka がキーを取ってプリエディットを送るとき、と `Reset`・`FocusOut`・`Disable` の終わりに、`CommitText`（0 個以上）→ `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText` の順に送る。
- context を作るとき（factory の `CreateEngine`）に、ヒントのキー `;`（修飾なし、`sekka_context_set_hint_key_with_modifiers`）と選択キー `asdfjkl`（`sekka_context_set_selection_keys_v2`）を設定する。

<!-- e2e-ibus のハーネスの API（T002 が定める。T003・T005・T006 が使う） -->

<!-- `e2e-ibus/ibus_helpers.py`: -->

- 定数: `CAP_PREEDIT_TEXT = 1 << 0`、`CAP_AUXILIARY_TEXT = 1 << 1`、`CAP_LOOKUP_TABLE = 1 << 2`、`CAP_FOCUS = 1 << 3`、`KEYVAL_ESCAPE = 0xFF1B`、`KEYVAL_SPACE = 0x20`、`KEYVAL_SEMICOLON = 0x3B`、`KEYVAL_SLASH = 0x2F`（既存の `SHIFT_MASK`・`CONTROL_MASK`・`RELEASE_MASK`・`KEYVAL_RETURN`・`KEYVAL_BACKSPACE` はそのまま）。
- `keycode_of(keyval: int) -> int` は、既存の英字・Return・BackSpace に加えて Escape → 1、space → 57、`;` → 39、`/` → 53 を返す。
- `@dataclasses.dataclass(frozen=True) class LookupTable`: `page_size: int`、`cursor_pos: int`、`cursor_visible: bool`、`round: bool`、`orientation: int`、`candidates: Tuple[str, ...]`、`labels: Tuple[str, ...]`（ラベルは IBusText の本文そのまま。`"a. "` の空白を削らない）。
- `IBusSession.capabilities: int` — `SetCapabilities` で送った値。`start()` は `CAP_PREEDIT_TEXT | CAP_AUXILIARY_TEXT | CAP_LOOKUP_TABLE | CAP_FOCUS` を送り、`capabilities` が `CAP_AUXILIARY_TEXT` と `CAP_LOOKUP_TABLE` を含まなければ `IBusError` を上げる。
- `IBusSession.ui_events: List[tuple]` — `events` とは別の、届いた順の記録。要素は `("lookup", LookupTable, visible: bool)`（UpdateLookupTable）・`("lookup-show",)`・`("lookup-hide",)`・`("aux", text: str, visible: bool)`（UpdateAuxiliaryText）・`("aux-show",)`・`("aux-hide",)`。`events` の要素の形と既存の名前は変えない。`clear_events()` は `ui_events` も空にする。
- `IBusSession.lookup_state() -> Optional[LookupTable]` — `ui_events` の最後の `lookup` とその後の show/hide から組み立てた、今見えている候補表。隠れている・一度も来ていなければ None。
- `IBusSession.aux_state() -> Optional[str]` — 同じく今見えている補助の文字の本文。隠れている・一度も来ていなければ None。
- `IBusSession.key(keyval: int, state: int = 0) -> bool` — `keycode_of(keyval)` で押しと離しを送り、押しの返答を返す。
- `IBusSession.type_text(text: str) -> List[bool]` — ASCII の英字と `;`・`/` を打つ（英大文字は Shift 付き）。押しの返答の列を返す。
- `IBusSession.wait_until(predicate: Callable[["IBusSession"], bool], timeout: float = 3.0) -> bool` — 締切まで受け取り続けて記録に移し、`predicate(self)` が真になった時点で True、締切で False を返す。
- `IBusSession.wait_for(seconds: float) -> None` — ちょうど `seconds` 秒のあいだ受け取り続けて記録に移す（「届かないこと」の判定用）。

<!-- `e2e-ibus/conftest.py`: -->

- fixture `fulldict_db`（scope="session"）-> `pathlib.Path`: SKK-JISYO.L（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` と一致するもの）を `sekka-dict-tool convert` で変換したマスター辞書。探す順は環境変数 `SEKKA_SKKJISYO_SOURCE` → nix store の `*-skk-jisyo-l-*/share/skk/SKK-JISYO.L` → fcitx5-sekka の CMake の build ディレクトリの SKK-JISYO.L（`e2e/conftest.py` の `_skkjisyo_candidates` の3番目と同じ）。見つからない・SHA256 が合わないときは `pytest.fail`（skip にしない）。
- fixture `dict_from_skk`（scope="session"）-> `Callable[[str, str], pathlib.Path]`: `(name, skk_text)` の SKK 形式の本文を変換したマスター辞書のパス。
- fixture `ibus_sekka_factory` -> `Callable[[pathlib.Path], IBusSession]`: 渡したマスター辞書で隔離した IBus の一式を起こし、エンジン Sekka を選んで `events`・`ui_events` が空の `IBusSession` を返す。テストの終わりに止める。daemon のログは失敗の報告に付く。
- 既存の fixture `ibus_sekka`・`isolated_ibus`・`isolated_ibus_factory`・`master_dict_db` は名前と意味を変えない。

## Intent coverage

- SC5

## Acceptance criteria

1. `e2e-ibus/ibus_helpers.py` と `e2e-ibus/conftest.py` が Interface contract「e2e-ibus のハーネスの API」のとおりで、`events`・`preedit_attrs` の形が変わらず、既存の e2e-ibus の全件（M029 の 60 件）が緑のまま。
2. `e2e-ibus/test_isolation_invariants.py` が、セッションの capabilities が `PREEDIT_TEXT | AUXILIARY_TEXT | LOOKUP_TABLE | FOCUS` であることと、フル辞書の探し方（候補の順、SHA256 の合わない候補を飛ばす、全滅なら失敗で skip しない）を確かめて緑。
3. `e2e-ibus/test_candidate_window.py`（フル辞書）が、隔離した ibus-daemon を通った候補表を読み、`Kanji` + Ctrl-J では候補表が見えず、もう一度 Ctrl-J で page_size 7・orientation 1・cursor_visible true・round false・cursor_pos 0・ラベル `a. `〜`l. `・候補7件の候補表が見え、Ctrl-N で候補が次のページのものに入れ替わり、ラベルのキー `a` でそのページの先頭の候補が確定して候補表が隠れることを確かめて、`-n auto` で緑。
4. ルート ci.yml の `e2e-ibus` ジョブが `actions/cache@v4` で SKK-JISYO.L を持ち（key は `FetchSkkJisyo.cmake` の SHA256 から）、`.github/ci/e2e-ibus.sh` が pin を `FetchSkkJisyo.cmake` から読んで取得と `sha256sum -c` を行い、`SEKKA_SKKJISYO_SOURCE` を付けて `-n auto` で走らせる。ほかのジョブは base（ed0b3af）と同じ。`tools/tests/test_public_workflows.py` がこれを確かめて緑。`e2e/` と `.github/ci/e2e.sh` に変更が無い。
5. SC5: 上の AC1〜4 が手元で緑で、ルート CI の全ジョブ（e2e-ibus を含む）が緑のまま保てる形になっている。CI の run の結論は PLAN.md の Dependency notes「CI の証拠」の `wip/m030-ci` の draft PR の run で確かめ、STATE の Log に残す（コーダーは push しない）。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo build --release --locked)
bash -n .github/ci/e2e-ibus.sh
grep -qF "FetchSkkJisyo.cmake" .github/ci/e2e-ibus.sh
grep -qF "SEKKA_SKKJISYO_SOURCE" .github/ci/e2e-ibus.sh
grep -qF -- "-n auto" .github/ci/e2e-ibus.sh
python3 -m pytest -p no:cacheprovider tools/tests/test_public_workflows.py
B="$(mktemp)"
git show ed0b3afb12b25ebfccf20524ea0cbdee026aba71:.github/workflows/ci.yml > "$B"
python3 -c "import sys, yaml; o = yaml.safe_load(open(sys.argv[1])); n = yaml.safe_load(open(\".github/workflows/ci.yml\")); assert list(n[\"jobs\"]) == list(o[\"jobs\"]); assert all(n[\"jobs\"][k] == v for k, v in o[\"jobs\"].items() if k != \"e2e-ibus\"), \"e2e-ibus 以外のジョブが変わった\"; j = n[\"jobs\"][\"e2e-ibus\"]; assert j[\"container\"] == \"archlinux:latest\"; assert any(str(s.get(\"uses\", \"\")).startswith(\"actions/cache@\") for s in j[\"steps\"])" "$B"
rm -f "$B"
git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- e2e .github/ci/e2e.sh
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto test_candidate_window.py test_isolation_invariants.py && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T002: ハーネス（`ibus_helpers.py`）に CAP_AUXILIARY_TEXT・CAP_LOOKUP_TABLE・keyval（Escape・space・`;`・`/`）・`LookupTable`・`check_capabilities`・`capabilities`・`ui_events`・`lookup_state`・`aux_state`・`key`・`wait_until`・`wait_for` を足し、`start()` は4ビットを送る（`events`・`preedit_attrs`・`_drain_quiet` は不変）。`conftest.py` に `expected_skkjisyo_sha256`（FetchSkkJisyo.cmake から読む）・`skkjisyo_candidates`（環境変数 → nix store → CMake build）・`find_skkjisyo`（SHA 不一致は飛ばし全滅で pytest.fail）と fixture `fulldict_db`・`dict_from_skk`・`ibus_sekka_factory` を足し、`master_dict_db` は共通の `_convert_dict`（CR-01 の確認込み）を使う。`test_isolation_invariants.py` に能力と探し方の検査（9 件）、新しい `test_candidate_window.py`（歩く骨組み 1 件）。CI: `e2e-ibus.sh` に `--skkjisyo-sha256` と pin からの取得・`sha256sum -c`・`SEKKA_SKKJISYO_SOURCE`、ci.yml の e2e-ibus に cache key のステップと `actions/cache@v4`（path `.e2e-ibus-ci/SKK-JISYO.L`、key `e2e-ibus-skkjisyo-l-<sha>`、e2e と共有しない）。tar・zstd・curl は e2e ジョブと同じく archlinux:latest にあるので入れていない。`test_public_workflows.py` に e2e-ibus のキャッシュの検査。Verify（dispatch_driver verify）: pass — tools/tests 40 passed、e2e-ibus の新規 45 passed、全体 70 passed（`-n auto`）。CI の実 run は未（draft PR は orchestrator の担当）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling async-trait v0.1.92
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling zcheapstr v1.4.0
     Compiling enumflags2 v0.7.12
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 9.96s
  ```
