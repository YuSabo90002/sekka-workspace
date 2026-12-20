---
id: T003
title: ibus-sekka にリアルタイムガイドの時計（async-executor の executor、世代の番号、InterfaceRef の書き込みロックの下での照合）を足し、子音の打ちかけで止まると約 0.4 秒で切り替わるガイドと E5・E6 の E2E を通す
wave: 1
deps: [T001, T002]
status: done
agent: build_T003
base: 0120bfe311304cca93903bef215dfe0e18e7d388
worktree: null
task_branch: null
files:
  - ibus-sekka/src/main.rs
  - ibus-sekka/src/factory.rs
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/sekka_ffi.rs
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
  - e2e-ibus/test_realtime_guide.py
---

# T003 — ibus-sekka にリアルタイムガイドの時計（async-executor の executor、世代の番号、InterfaceRef の書き込みロックの下での照合）を足し、子音の打ちかけで止まると約 0.4 秒で切り替わるガイドと E5・E6 の E2E を通す

## Context

リアルタイムガイドは、ローマ字を打つたびに Ctrl-J で出る第1候補を `[日本語]` の形で出し、子音の打ちかけ（`nihongoh` の `h`）ではその前のガイドを保ち、打つのを約 0.4 秒止めるとそのまま Ctrl-J を押したら出るものに切り替わる（`fcitx5-sekka/docs/usage.md` 113〜118 行、INTENT SC2）。T001 は打鍵のたびの `sekka_context_get_live_guide` を aux に出すが、打鍵なしで切り替えるには時計が要る。今のエンジンはメソッドの呼び出しの中でしか信号を送らない（INTENT Risks）。SYNTHESIS の決定「ガイドの時計のタスクの置き場所」（confidence medium）: `main.rs` で `async_executor::Executor`（`Arc` で共有、`'static`）を1つ作り、`async_io::block_on(executor.run(serve(...)))` で回す。factory がエンジンを作るときに executor・`Connection`・エンジンのオブジェクトのパスを渡す。エンジンは今の時計を「Task の Option」として1つ持ち、入れ替えるときに古い Task を drop して取り消す。`async-executor` を直接の依存に足す（1.14.1 は Cargo.lock にすでにある）。時計は `async_io::Timer::after(ms)`。決定「E6 の守り方と、時計が出す文」: (1) エンジンに世代の番号（u64）を持ち、状態を変える全てのメソッド（`ProcessKeyEvent`・`Reset`・`FocusOut`・`Disable`）の中で信号を送る前に増やし、古い時計の Task を drop する。(2) メソッドの終わりで `sekka_context_live_guide_change_ms` が 0 より大きく、プロンプトが出ていなければ、その時点で `sekka_context_get_settled_guide` を読み（Windows 版の形）、世代 g・待ちのミリ秒・その文を持つ時計を出す。(3) 時計は `Timer::after(ms)` の後、`connection.object_server().interface::<_, SekkaEngine>(path)` で InterfaceRef を取り（`Destroy` の後の `InterfaceNotFound` なら何もしない）、`get_mut().await` でメソッドと同じ書き込みロックを取って、世代が g のときだけロックを持ったまま `UpdateAuxiliaryText(文, 文が空でないか)` を送る。時計は Context に触れず、確定・キーの消費・プリエディットの変更をしない。メソッドの中から自分の InterfaceRef の `get_mut()` を待たない（デッドロック）。待ちの長さは libsekka の返す値だけで、ibus-sekka に 400ms の定数を持たない。決定「E6 の E2E の形」と「ガイドの時間の判定の幅（E5）」は Approach に写す。fcitx5 版の時計は `fcitx5-sekka/src/sekka.cpp:303-349`、E2E は `e2e/test_realtime_guide.py`（読むだけ）。

## Approach

- 依存（`ibus-sekka/Cargo.toml`・`ibus-sekka/Cargo.lock`）: `async-executor` を直接の依存に足し、Cargo.lock を同じ task で更新して `--locked` を通す（SYNTHESIS (g)）。zbus の `#[doc(hidden)]` の `connection.executor().spawn` は使わない（版上げで壊れうる）。CI の e2e-ibus は Arch の rolling の rust でビルドし、手元の dev shell は 1.100.1 なので、1.100.1 で通る書き方にする。Nix の package（`.#ibus-sekka-dev`）は Cargo.lock から vendoring するので、`nix build .#ibus-sekka-dev` が通ることも確かめる。
- 時計（`ibus-sekka/src/main.rs`・`factory.rs`・`engine.rs`）: Context の決定のとおり。`spawn = false` のメソッドは接続の1つのタスクの中で届いた順に await されるので、メソッドの中から自分の `InterfaceRef::get_mut()` を待つとデッドロックする（受け入れ条件）。`Destroy` の後に鳴った時計は `InterfaceNotFound` で何もせず、パニックしない。時計のパニックも捕捉し、エンジンを落とさない（憲章 I）。
- 世代と取り消し（E6）: 確定・取消（Esc・Ctrl-G）・`Reset`・`FocusOut`・`Disable`・次の打鍵（押しと離しの両方の `ProcessKeyEvent`）のどれでも世代を進めて古い時計を drop し、古い settled のガイドを後から送らない。離しで時計を出し直すときに締め切りが押しから伸びないことを確かめる（`sekka_context_live_guide_change_ms` は「残りの時間」を返す。`libsekka/src/capi.rs` の doc を読む）。プロンプト（Ctrl-X）が出ている間は時計を出さない。
- 時計がすること（INTENT N3、judgment: 「ガイドは表示だけ。時計が起こす処理は表示の更新（ガイドを出す・切り替える）に限る」）: `UpdateAuxiliaryText` を1つ送るだけ。`CommitText`・`UpdatePreeditText`・`UpdateLookupTable` を送らず、Context のロックを取らず、キーを食べない。
- ガイドとプロンプトは aux だけ（INTENT N5、judgment: 「ガイドとプロンプトは表示だけで、`CommitText` に入るのは libsekka が確定した文だけ」）。ログに打鍵・ガイドの文を出さない（INTENT N1、judgment: 「ibus-sekka の `eprintln!` などのログの出力に、候補・ガイド・プロンプト・プリエディット・確定の文が入らない」）。
- E2E（`e2e-ibus/test_realtime_guide.py`、新しいファイル、テストとコメントは日本語）: `dict_from_skk` で fcitx5 版の `e2e/test_realtime_guide.py` の `guide_dict_db` と同じ見出しの小さな辞書を作り、`ibus_sekka_factory` で起こす。fcitx5 版のテストのうち SC2 に当たるものを同じ期待で写す: Ctrl-J を押す前からガイドが aux に出る（`Nihongo` → `[日本語]`、`nihongo` → `[にほんご]`）、第1候補の表示中と選び直し中は出ない、子音を打ちかけている間は直前のガイドを保つ、子音で止まると打鍵なしで切り替わる（英字のままのガイドが消える・Ctrl-J の結果が出る）、Ctrl-G で消える、フォーカスの喪失で消え戻ってから打てば出る、明示の reset の後も打てば出る、何も無いときの Ctrl-J と Ctrl-G は素通しのまま。単語登録（Ctrl-R）に入るテストは写さない（M031、INTENT Scope: out）。
- E5（held-out、裁定は「子音の打ちかけで止まったとき、約 0.4 秒より前には切り替えず、その後（目安 0.4〜1.0 秒の間）に切り替わる。時間の幅は E2E のテストに書く」）: fcitx5 版と同じく t0 を打鍵の送信の前に取り、`0.35 ≤ 経過 ≤ 1.0` 秒で判定する（決定「ガイドの時間の判定の幅」）。上限を黙って広げない。各回の経過を `[GUIDE-E5] elapsed=<秒>` の1行で標準出力に出す（`-rA` で CI のログに残り、分布を集められる）。
- E6（held-out、裁定は「切り替えの時計が鳴る前に確定・取消・フォーカスの喪失・reset・次の打鍵があったときは、古いガイドを送らない（遅れて届いた古い表示で上書きしない）」）: 打鍵・確定・取消・reset・次の打鍵の後は、その操作の後 1 秒を超えて `wait_for` で待ち、古い settled のガイドが届かない（最後の aux が操作の後の状態のまま）ことで判定する。フォーカスの喪失は FocusOut → FocusIn の後に 1 秒を超えて待って判定する（FocusOut の直後だけを見ると、大域のエンジンでは fake context に捨てられて必ず通るため。決定「E6 の E2E の形」）。daemon が FocusOut で自分で送る空の Update はエンジン由来と区別しない。
- 各テストの後に daemon のログ（エンジンの標準エラーを含む）に打ったローマ字とガイドの文が無いこと（N1）を、`e2e-ibus/test_preedit_underline.py` の N2 の検査と同じ形で確かめる。
- 時間の分布（SYNTHESIS「For the planner」の wave-1 blocker (3)）: 手元で `-n auto` の全体と一緒に `test_realtime_guide.py` を繰り返し走らせ、`[GUIDE-E5]` の値の最小・最大を task の Log に残す。CI の `-n auto` での分布は PLAN.md の Dependency notes「CI の証拠」で集める。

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

- SC2

## Acceptance criteria

1. SC2: `e2e-ibus/test_realtime_guide.py` が、隔離した ibus-daemon を通った aux を読み、打鍵のたびに Ctrl-J で出る第1候補のガイド（`Nihongo` → `[日本語]` など、fcitx5 版の `e2e/test_realtime_guide.py` と同じ期待）が Ctrl-J を押す前から出ること、第1候補の表示中と選び直し中は出ないこと、子音の打ちかけでは直前のガイドを保つこと、Ctrl-G・フォーカスの喪失・reset で消えて、その後に打てばまた出ることを確かめて `-n auto` で緑。
2. SC2・E5（held-out、裁定は「子音の打ちかけで止まったとき、約 0.4 秒より前には切り替えず、その後（目安 0.4〜1.0 秒の間）に切り替わる。時間の幅は E2E のテストに書く」）: 同じファイルが、t0 を打鍵の送信の前に取り、子音で止まったあと打鍵なしでガイドが切り替わるまでの経過が `0.35 ≤ 経過 ≤ 1.0` 秒であることを確かめ、各回の経過を `[GUIDE-E5] elapsed=<秒>` の行で出す。手元で `-n auto` の下で3回以上繰り返した最小・最大を task の Log に残す。
3. SC2・E6（held-out、裁定は「切り替えの時計が鳴る前に確定・取消・フォーカスの喪失・reset・次の打鍵があったときは、古いガイドを送らない（遅れて届いた古い表示で上書きしない）。E2E のテストで縛る」）: 同じファイルが、子音で止まってから約 0.4 秒より前に確定・取消（Esc・Ctrl-G）・reset・次の打鍵をした後に 1 秒を超えて待っても古い settled のガイドが届かないこと、FocusOut → FocusIn の後に 1 秒を超えて待っても古いガイドが届かないことを確かめて緑。
4. 時計は `main.rs` の `async_executor::Executor` から出し、世代の番号を `InterfaceRef::get_mut()` の書き込みロックの下で照合してから `UpdateAuxiliaryText` だけを送る。メソッドの中から自分の InterfaceRef の `get_mut()` を待たない（デッドロックしない）。`Destroy` の後に鳴っても何もせず落ちない（単体テストか E2E のどちらかで確かめる）。ibus-sekka のソースに 400 ms の定数が無く、待ちの長さは `sekka_context_live_guide_change_ms` の値だけ。時計は `CommitText`・`UpdatePreeditText`・`UpdateLookupTable` を送らない（N3）。ログにガイドの文が入らない（N1）。
5. `async-executor` が `ibus-sekka/Cargo.toml` の直接の依存で、`cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked`・`cargo build --release --locked` と `nix build .#ibus-sekka-dev` が緑。`(cd e2e-ibus && python3 -m pytest -n auto)` の全体が緑。

## Verify

```bash
nix build .#ibus-sekka-dev --no-link && nix develop --command bash -c 'set -eo pipefail
grep -qE "^async-executor *=" ibus-sekka/Cargo.toml
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
if grep -rnwE "400|0\.4" ibus-sekka/src; then echo "ibus-sekka に 0.4 秒の定数がある" >&2; exit 1; fi
for i in 1 2 3; do python3 -m pytest -p no:cacheprovider -c e2e-ibus/pytest.ini --rootdir e2e-ibus -n auto -rA e2e-ibus/test_realtime_guide.py | grep -F "[GUIDE-E5]"; done
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T003（coder）実装: `ibus-sekka/Cargo.toml` に `async-executor = "1"` を直接の依存に足し、Cargo.lock は ibus-sekka の dependencies に `async-executor` の1行だけ増えた（1.14.1 は既存）。`main.rs` で `Arc<async_executor::Executor<'static>>` を作り `async_io::block_on(executor.run(serve(...)))` で回し、factory → エンジンへ executor とオブジェクトのパスを渡す（`GuideClock`）。`Connection` は factory で持たせず、状態を変えるメソッドの `SignalEmitter::connection()` を時計に渡す（エンジン → Connection → ObjectServer → エンジンの循環で終わりに解放されなくなるのを避けた。時計の Task が保留中の間だけ一時的に持つ）。エンジンは世代の番号（u64）と `Option<Task<()>>` を持ち、`ProcessKeyEvent`（押しと離しの両方）・`Reset`・`FocusOut`・`Disable` の始めに世代を進めて古い Task を drop する。メソッドの終わりに `guide_step`（純粋な関数）で、プロンプトが出ていれば何もしない／`sekka_context_live_guide_change_ms` > 0 でその時点の `sekka_context_get_settled_guide` が今のガイドと違えば `Timer::after(ms)` の時計を出す／待ちが既に過ぎていて（キーを 0.4 秒以上押したままの離しなど）出したものと今のガイドが違えば、その場で aux を送る。時計は `object_server().interface::<_, SekkaEngine>(path)`（`InterfaceNotFound` なら何もしない）→ `get_mut().await` → 世代が同じときだけロックを持ったまま `UpdateAuxiliaryText` を1つ送り、Context に触れない（N3）。時計の future は `CatchPanic` で包みパニックを捕捉する。ibus-sekka に 400ms の定数は無い（単体テストの上限 1000 のみ）。ログの追加は「送れなかった」「時計でパニックを捕捉した」の固定文だけ（N1）。
- 2026-12-20 — build_T003（coder）テスト: 単体テスト 6 件を追加（空のユーザー辞書を一時ディレクトリに開いて libsekka にガイドを作らせる: 子音で時計を出す・待ちと settled は libsekka の値・同じ文なら時計なし・変換/reset/FocusOut の後は時計なし・待ちが過ぎた後の即時表示・世代と Task の drop・時計のパニックの捕捉）。`e2e-ibus/test_realtime_guide.py`（18 件）: SC2 の写し（Ctrl-J 前の `[日本語]`・`[にほんご]`、第1候補と選び直し中は出ない、子音の打ちかけで保つ、Ctrl-G・選び直しの取消・何も無いときの素通し・フォーカスの喪失・reset の後も打てば出る）、E5 の2件（`nihongoh` で消える・`th` で `[θ]`、`0.35 ≤ 経過 ≤ 1.0`、`[GUIDE-E5] elapsed=` を出す、時計の後に届くのは aux だけ）、E6 の6件（Enter・Esc・Ctrl-G・次の打鍵・reset・FocusOut → FocusIn を時計より前の 0.3 秒以内に送り、1.2 秒待っても `[θ]` が届かない）、エンジンのオブジェクトを `org.freedesktop.IBus.Service.Destroy` で直に壊した後に時計が鳴っても何も送らずエンジンが答え続ける1件。各テストの後に daemon のログに打鍵・ガイドの文と `panic` が無いこと（N1）。観測: IBus の大域のエンジンは InputContext を壊しても残るので、Destroy はエンジンに直に呼んだ。ibus-sekka では Enter・Esc・Ctrl-G を「th」に押すと `th` を確定してキーをアプリへ渡す（返答 False）。選び直し中の Enter も返答 False なので、fcitx5 版の `handled is True` は写さず確定の文で確かめた。
- 2026-12-20 — build_T003（coder）変異の確かめ: 世代の照合と Task の drop を一時的に外したビルドでは E6 の6件と `th` の E5（N3 の aux だけの確かめ）の計7件が落ちることを確かめ、元に戻した。
- 2026-12-20 — build_T003（coder）Verify: `dispatch_driver.py verify --task-id T003` は pass（`nix build .#ibus-sekka-dev`・fmt・clippy・cargo test 49 件・release build・定数の grep・`test_realtime_guide.py` を `-n auto` で3回・e2e-ibus 全体 88 passed）。E5 の分布（手元、16 worker の `-n auto`）: Verify の3回で 6 値 0.401〜0.402 秒、続けて e2e-ibus 全体を `-n auto -rA` で5回走らせた 10 値も 0.401〜0.402 秒。合わせて最小 0.401・最大 0.402（n=16）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling log v0.4.29
     Compiling memchr v2.8.0
     Compiling multiversion_no_op v1.0.0
     Compiling itoa v1.0.17
     Compiling simdutf8 v0.1.5
     Compiling strsim v0.11.1
     Compiling fxhash v0.2.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.21s
  ```
