---
id: T005
title: e2e-ibus に候補・ページ送り・ラベル・選び直し・取消・文字種の切り替えの行を fcitx5 版の E2E と同じ期待で足し（E1・E2・E3 を含む）、見つかったエンジンの不具合を直す
wave: 2
deps: [T001, T002, T003]
status: done
agent: build_T005
base: 7768fa29262f5888365b74ba042686625376b3eb
worktree: null
task_branch: null
files:
  - e2e-ibus/test_candidate_paging.py
  - e2e-ibus/test_reselect_and_cancel.py
  - e2e-ibus/test_kana_switch.py
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/ibus_text.rs
  - ibus-sekka/src/sekka_ffi.rs
---

# T005 — e2e-ibus に候補・ページ送り・ラベル・選び直し・取消・文字種の切り替えの行を fcitx5 版の E2E と同じ期待で足し（E1・E2・E3 を含む）、見つかったエンジンの不具合を直す

## Context

INTENT SC1: 隔離した ibus-daemon の E2E で、`fcitx5-sekka/docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる（候補表の中身・ページ・ラベル、プリエディット、確定の文字、確認のプロンプトの文）。この task はそのうち候補・ページ送り・ラベル・選び直し・取消・文字種の切り替えを持つ（ヒントと Ctrl-X は T006）。wave 1 で、エンジンは libsekka の今のページを `UpdateLookupTable` に、プロンプトとガイドを `UpdateAuxiliaryText` に写し（T001）、ハーネスは候補表と aux を `lookup_state()`・`aux_state()` で読め、フル辞書の `fulldict_db` がある（T002）。操作の正は `fcitx5-sekka/docs/usage.md` 24〜89 行（Ctrl-J の3つの意味、候補ウィンドウのラベル `a s d f j k l` で1ページ7件、選び直し中のキーの表: ラベルのキー・Ctrl-J／Ctrl-N で次のページ（最後のページの次は最初）・Ctrl-P で前のページ（最初の前は最後）・Enter／Ctrl-M・Esc／Ctrl-G の取消・BackSpace・Ctrl-A/U/I/K/L/E の切り替え、表に無いキーは確定してから入る、Ctrl-J の直後と打っている途中の Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）。fcitx5 版の E2E の期待（読むだけ、`e2e/` は変えない）: `e2e/test_candidate_paging.py`・`e2e/test_key_operations.py`・`e2e/test_staged_kana_switch.py`・`e2e/test_candidate_ui.py`。INTENT の held-out の E1（boundary）・E2（empty）・E3（ordering）はこの task のテストで縛る。

## Approach

- 写す範囲: 上の fcitx5 版の E2E のうち、SC1 の行（候補・ページ送り・ラベル・選び直し・取消・文字種の切り替え）に当たるテストを、同じ打鍵列と同じ期待（候補の文・ラベル・ページ・プリエディット・確定の文字・キーの素通し）で `e2e-ibus/` に写す。期待の候補の文は fcitx5 版のテストの値を写し、ibus-sekka から import しない。写さないもの: 単語登録（Ctrl-R、M031）、SandS・sticky shift（M031）、設定（選択キーを数字や Dvorak にする・`CandidateLayout`、M031）、候補のクリック・パネルのボタン（INTENT Scope: out「パネルでのマウスの操作」）、fcitx5 のプロセスを起こし直す検査。写さなかったテストの名前と理由を task の Log に並べる。
- fcitx5 の観測点との対応: fcitx5 の `UpdateClientSideUI` の候補・選択の位置・ラベル → `lookup_state()` の `candidates`・`cursor_pos`・`labels`、fcitx5 の client preedit → `events` の `preedit`、`CommitString` → `commit`、`ForwardKey`／返答 → `reply`。fcitx5 版で候補ウィンドウが閉じているとき（第1候補の表示中など）は `lookup_state()` が None。
- E1（held-out、裁定は「最初のページで前のページへ・最後のページで次のページへ送ったときの結果（ページ・候補・ラベル）が fcitx5 版の E2E と同じ。E2E のテストで縛る」）: `e2e-ibus/test_candidate_paging.py` で、フル辞書の複数ページの語（fcitx5 版と同じ `Kanji` など）で、最初のページで Ctrl-P、最後のページで Ctrl-J・Ctrl-N を押したときの候補・ラベル・cursor_pos を fcitx5 版の期待と比べる。1ページだけの語での Ctrl-J・Ctrl-N・Ctrl-P（そのページの先頭を選ぶ）も同じ。
- E2（held-out、裁定は「候補の無い状態（変換していない・確定した・取消した直後）では候補表を出さない（隠す）。候補が1つだけのときも候補表の形は fcitx5 版と同じ。E2E のテストで縛る」）: 同じファイルで、ローマ字を打っている間・Ctrl-J を1回押した第1候補の表示中・ラベルや Enter で確定した後・Esc／Ctrl-G で取消した後に `lookup_state()` が None であり、最後の `lookup` の事象の visible が False であることを確かめる。capabilities にビットが入っていること（T002 の事前条件）を前提にして偽の合格にしない。候補が1つだけの読み（fcitx5 版の E2E にある語か、`dict_from_skk` で作る小さな辞書）で、候補表の形（候補1つ・ラベル `a. ` 1つ・page_size 7）が fcitx5 版の候補ウィンドウの形と同じことを確かめる。
- E3（held-out、裁定は「候補表に送るのは libsekka の今のページだけで、候補の順とラベルは libsekka の返す順のまま（ibus-sekka で並べ替え・絞り込みをしない）。E2E のテストで縛る（裁定「libsekka の今のページだけ」）」）: 同じファイルで、各ページの `candidates` が fcitx5 版の E2E の同じページの候補と同じ順・同じ数（最大7）で、`labels` が `("a. ", "s. ", "d. ", "f. ", "j. ", "k. ", "l. ")` の先頭からその数だけ、`page_size` が 7、前後のページの候補を含まないことを確かめる。
- 選び直しと取消（`e2e-ibus/test_reselect_and_cancel.py`）: Enter・Ctrl-M で選んでいる候補を確定してキーを渡す、Esc・Ctrl-G で選び直しを始める前の候補に戻る（ページを移った後も）、BackSpace で元のローマ字に戻して最後の1文字を消す、表に無いキー（スペース・`q`・大文字・ラベルに使っていない英字）で確定してから入る、候補の無い位置のラベルのキーは何もしない、ラベルや Enter で確定した後の Ctrl-J は選び直しにならない、候補ウィンドウの外の英字・Ctrl-N・Ctrl-P・Enter は今と同じ。
- 文字種（`e2e-ibus/test_kana_switch.py`）: Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（候補ウィンドウを開かずに表示が替わる、何も確定しない、次のキーで確定、くり返し、Ctrl-J で替わった候補を選んで選び直しが始まる、BackSpace、目当ての種類が無ければ何も変えない、Ctrl-A は確定して渡す）、打っている途中のローマ字への同じキー、選び直し中の Ctrl-A/U/I/K/L/E。
- 判定の仕方: 打鍵の後は `wait_until` で期待の状態を待ち、0.2 秒の静けさに頼らない。各テストは `ibus_sekka_factory(fulldict_db)`（または `dict_from_skk` の小さな辞書）で自分の隔離した IBus を起こし、テスト同士で何も共有しない（`-n auto`、テストごとに隔離した HOME で学習が独立。LESSONS 024）。各テストの後に daemon のログ（エンジンの標準エラーを含む）に打ったローマ字・候補・確定の文が無いこと（N1、judgment: 「ibus-sekka の `eprintln!` などのログの出力に、候補・ガイド・プロンプト・プリエディット・確定の文が入らない」）を `e2e-ibus/test_preedit_underline.py` の N2 の検査と同じ形で確かめる。
- エンジンの修正: E2E で ibus-sekka の不具合（候補表の値・送る時点・aux の優先の誤り）を見つけたら、`ibus-sekka/src/engine.rs`・`ibus_text.rs`・`sekka_ffi.rs` で Interface contract「エンジンの表示の信号」どおりに直し、回帰の単体テストを足す（憲章 II「バグ修正には回帰テスト」）。直しても libsekka の結果を忠実に表示するだけにし、並べ替え・絞り込み・作り変えをしない（INTENT N2、judgment: 「憲章 III「libsekka の結果を忠実に表示」。候補表・ラベル・ページは libsekka の返すものだけから作る」）。fcitx5 版と結果が違う原因が libsekka の判断にあるなら、libsekka は変えず NEEDS-ORCHESTRATOR で止まる（INTENT Constraints「libsekka」・CHARTER veto）。ガイドの時計（T003）の世代と取り消しを壊さない。
- `e2e/` のファイルは読むだけで変えず、`e2e-ibus/conftest.py`・`ibus_helpers.py`（T002）は変えない（足りない補助はテストのファイルの中に書く）。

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

- SC1

## Acceptance criteria

1. SC1・E1（held-out、裁定は「最初のページで前のページへ・最後のページで次のページへ送ったときの結果（ページ・候補・ラベル）が fcitx5 版の E2E と同じ。E2E のテストで縛る」）: `e2e-ibus/test_candidate_paging.py` が、フル辞書の複数ページの語で、ページ送り（Ctrl-J・Ctrl-N・Ctrl-P）の各ページの候補・ラベル・cursor_pos と、最初のページの前（最後のページになる）・最後のページの次（最初のページになる）・1ページだけの語でのページ送りの結果が fcitx5 版の E2E の期待と同じことを確かめて緑。ラベルのキーがそのページのその位置の候補を確定して改行しない（次のページでも）ことも確かめる。
2. SC1・E2（held-out、裁定は「候補の無い状態（変換していない・確定した・取消した直後）では候補表を出さない（隠す）。候補が1つだけのときも候補表の形は fcitx5 版と同じ。E2E のテストで縛る」）: 同じファイルが、ローマ字を打っている間・第1候補の表示中・確定の後・取消の後に `lookup_state()` が None で最後の `lookup` の visible が False であること、候補が1つだけの読みの候補表が候補1つ・ラベル `a. ` 1つ・page_size 7 であることを確かめて緑。
3. SC1・E3（held-out、裁定は「候補表に送るのは libsekka の今のページだけで、候補の順とラベルは libsekka の返す順のまま（ibus-sekka で並べ替え・絞り込みをしない）。E2E のテストで縛る（裁定「libsekka の今のページだけ」）」）: 同じファイルが、各ページの `candidates` が fcitx5 版の同じページの候補と同じ順・同じ数（最大7）で、前後のページの候補を含まず、`labels` が `a. `〜 の先頭からその数だけ、page_size 7 であることを確かめて緑。
4. SC1: `e2e-ibus/test_reselect_and_cancel.py` と `e2e-ibus/test_kana_switch.py` が、選び直し（Enter・Ctrl-M・BackSpace・表に無いキー・候補の無い位置のラベル・確定の後の Ctrl-J）・取消（Esc・Ctrl-G、ページを移った後も）・文字種の切り替え（Ctrl-J の直後・打っている途中・選び直し中の Ctrl-A/U/I/K/L/E）の行を、fcitx5 版の E2E と同じ打鍵と同じ期待（候補表・プリエディット・確定の文字・キーの素通し）で確かめて緑。写さなかった fcitx5 版のテストとその理由（M031 の機能・設定・マウス）が task の Log にある。各テストの後に daemon のログに打鍵・候補・確定の文が無い（N1）。
5. 3つのファイルと e2e-ibus の全体が `-n auto` で緑。エンジンを直したなら、その回帰の単体テストがあり、`ibus-sekka` の `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked` が緑。`e2e/`・`e2e-ibus/conftest.py`・`e2e-ibus/ibus_helpers.py`・`libsekka/src` に変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- e2e libsekka/src
python3 -m pytest -p no:cacheprovider -c e2e-ibus/pytest.ini --rootdir e2e-ibus -n auto e2e-ibus/test_candidate_paging.py e2e-ibus/test_reselect_and_cancel.py e2e-ibus/test_kana_switch.py
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T005: `e2e-ibus/test_candidate_paging.py`（19 件。SC1 の Enter・Ctrl-M・ラベル・ページ送り、E1 の最初のページの Ctrl-P と最後のページの Ctrl-J・Ctrl-N、1ページだけの語（`chou>`）、E2 のローマ字の間・第1候補の表示中・ラベルと Enter の確定の後・Esc と Ctrl-G の取消の後に `lookup_state()` が None で最後の `lookup` の visible が False、候補が1つだけ（`dict_from_skk` の小さな辞書で `Kanji;ji` → 漢字）の候補表が候補1つ・ラベル `a. `・page_size 7、E3 の各ページが7件まで・ラベルが先頭からその数・隣のページの候補を含まない・`Kanji` の最初のページが libsekka の順のまま）、`e2e-ibus/test_reselect_and_cancel.py`（36 件。ミニ辞書は fcitx5 版と同じ `libsekka/tests/fixtures/mini-dict.skk` を `dict_from_skk` で変換）、`e2e-ibus/test_kana_switch.py`（24 件）を足した。打鍵の後は `wait_until` で表示（UpdateLookupTable と続く UpdateAuxiliaryText）の到着を待ち、素通しのときだけ 0.3 秒届かないことを見る。各テストの後に daemon のログに打ったローマ字・候補・プリエディット・確定の文が無いこと（N1）を `drive` fixture の後始末で確かめる。共通の補助は `test_candidate_paging.py` に置き、ほかの2つが import する（`ibus_helpers.py`・`conftest.py` は変えていない）。
- 2026-12-20 — build_T005: エンジンの不具合は見つからなかった（fcitx5 版と同じ期待で全件緑）。`ibus-sekka/src/` は変えていない。
- 2026-12-20 — build_T005: 写さなかった fcitx5 版のテストと理由: `e2e/test_candidate_paging.py` の `test_SC1_E6_単語登録の候補ウィンドウでは…`（Ctrl-R、M031）・`test_SC2_数字の設定では1ページ10件で…`・`test_SC4_GetConfigに2つの項目があり…`・`test_SC4_E9_並びと選ぶキーは再起動せずに…`（選択キー・並びの設定、M031）。`e2e/test_staged_kana_switch.py` の `test_変換キーをスペースにすると…`（変換キーの設定、M031）・`test_登録のポップアップでも…`・`test_入れ子の登録では…`・`test_登録中に内側に何も無いときの…`（Ctrl-R、M031）。`e2e/test_key_operations.py` の `test_確定表示状態のヒントのキーは確定せず…`（ヒントの行は T006）と `DeleteSurroundingText` の検査（IBus のエンジンにその信号が無い）。`e2e/test_candidate_ui.py` の `test_候補ウィンドウのレイアウトヒントがVerticalである`（縦は `assert_page_shape` が全ページで確かめる）。候補のクリック・パネルのボタンは INTENT Scope: out。
- 2026-12-20 — build_T005: Verify（`dispatch_driver.py verify --task-id T005`）: pass（ibus-sekka の fmt・clippy・49 件の単体テスト、3ファイルの 79 件、e2e-ibus 全体の 167 件、`-n auto`）。
- 2026-12-20 — build_T005: 調べに使った `e2e-ibus/test_zz_probe.py`（中身はコメント1行、テスト無し）が、ガード（destructive target is pipeline state）で消せずに worktree に残っている。コミットには入れない。オーケストレーターが消すこと。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling async-trait v0.1.92
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling zvariant_utils v4.2.0
     Compiling enumflags2 v0.7.12
     Compiling zcheapstr v1.4.0
     Compiling async-process v2.6.0
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 10.11s
  ```
- 2026-12-20 — orchestrator regression Verify of T001 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [167 items]
  
  ........................................................................ [ 43%]
  ........................................................................ [ 86%]
  .......................                                                  [100%]
  ============================= 167 passed in 4.56s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/1dc94244484ab68f/out/ibus_engine_sekka-1dc94244484ab68f)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-20 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [167 items]
  
  ........................................................................ [ 43%]
  ........................................................................ [ 86%]
  .......................                                                  [100%]
  ============================= 167 passed in 4.87s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/1dc94244484ab68f/out/ibus_engine_sekka-1dc94244484ab68f)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.04s
  ```
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling async-trait v0.1.92
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling enumflags2 v0.7.12
     Compiling zcheapstr v1.4.0
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 10.13s
  ```
- 2026-12-20 — orchestrator regression Verify of T001 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [167 items]
  
  ........................................................................ [ 43%]
  ........................................................................ [ 86%]
  .......................                                                  [100%]
  ============================= 167 passed in 4.59s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/1dc94244484ab68f/out/ibus_engine_sekka-1dc94244484ab68f)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-20 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [167 items]
  
  ........................................................................ [ 43%]
  ........................................................................ [ 86%]
  .......................                                                  [100%]
  ============================= 167 passed in 4.55s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/1dc94244484ab68f/out/ibus_engine_sekka-1dc94244484ab68f)
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
