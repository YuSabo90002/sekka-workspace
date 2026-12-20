---
id: T006
title: e2e-ibus にヒントによる候補の絞り込み（変換する前と後）と Ctrl-X の辞書の項目の削除（確認のプロンプト、送り仮名付きの E4）の行を fcitx5 版の E2E と同じ期待で足す
wave: 2
deps: [T001, T002]
status: done
agent: build_T006
base: 7768fa29262f5888365b74ba042686625376b3eb
worktree: null
task_branch: null
files:
  - e2e-ibus/test_hint_narrowing.py
  - e2e-ibus/test_hint_after_conversion.py
  - e2e-ibus/test_purge_candidate.py
---

# T006 — e2e-ibus にヒントによる候補の絞り込み（変換する前と後）と Ctrl-X の辞書の項目の削除（確認のプロンプト、送り仮名付きの E4）の行を fcitx5 版の E2E と同じ期待で足す

## Context

INTENT SC1 のうち、ヒント（`;`）による候補の絞り込み（変換する前と、変換した後のヒント）と Ctrl-X（辞書の項目の削除、確認つき）の行をこの task が持つ（候補・ページ・選び直し・取消・文字種は T005）。wave 1 で、エンジンは context を作るたびにヒントのキー `;` と選択キー `asdfjkl` を設定し（M029 ではヒントのキーが libsekka の既定の 0 で off だった）、Ctrl-X のプロンプトをガイドより優先して `UpdateAuxiliaryText` に写す（T001）。ハーネスは `aux_state()`・`lookup_state()`・`fulldict_db`・`dict_from_skk` を持つ（T002）。操作の正は `fcitx5-sekka/docs/usage.md`（ヒントの節と 148〜165 行の Ctrl-X の節: 第1候補の表示中の Ctrl-X で「削除 感じ（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」、選び直し中は「削除 消す候補のキーを押す（Esc: やめる）」、消すと「削除 …を辞書から消した」が次のキーまで残る、辞書の語でなければ「削除 かんじは辞書の語ではないので消せない」、ローマ字の途中や何も変換していないときの Ctrl-X はこれまでどおり）。fcitx5 版の E2E の期待（読むだけ、`e2e/` は変えない）: `e2e/test_hint_narrowing.py`・`e2e/test_hint_after_conversion.py`・`e2e/test_purge_candidate.py`。INTENT の held-out の E4（encoding）はこの task の Ctrl-X のテストで縛る: 送り仮名付きの Ctrl-X のプロンプトが fcitx5 版と同じ文 `削除 感じ（かん*）を…` になる（libsekka の UTF-8 をそのまま IBusText に）。

## Approach

- 写す範囲: 上の3つの fcitx5 版の E2E のうち SC1 のヒントと Ctrl-X の行に当たるテストを、同じ打鍵列と同じ期待（候補表の中身・ラベル、プリエディット、確定の文字、aux のプロンプトとガイドの文、キーの素通し）で写す。期待の文は fcitx5 版のテストの値を写す。写さないもの: 設定でヒントのキーを変える・空にする（`HintKey`、M031）、`StickyShiftKey`（M031）、選び直し中の Ctrl-R の単語登録（M031、INTENT Scope: out）、fcitx5 のプロセスを起こし直して消した語が戻らないことの検査（e2e-ibus のハーネスはテストごとに HOME を作り直すので、同じ HOME での起こし直しは持たない。消した語が同じセッションの候補から消えることは確かめる）。写さなかったテストの名前と理由を task の Log に並べる。
- fcitx5 の観測点との対応: fcitx5 の `UpdateClientSideUI` の auxUp → `aux_state()`、候補 → `lookup_state()` の `candidates`・`labels`、client preedit → `events` の `preedit`、`CommitString` → `commit`、`ForwardKey`／返答 → `reply`。
- ヒント（`e2e-ibus/test_hint_narrowing.py`、フル辞書）: `Kandou;aida` + Ctrl-J の第1候補が 間道 で候補が Kandou の候補を あいだ の字で絞ったもの、`Wa;heiwa` → 和、ヒントのローマ字の大小を区別しない、区切りが2つ、選び直しの Ctrl-J・Ctrl-N・Ctrl-P・ラベルが絞り込んだ候補の中で働き Esc・Ctrl-G で第1候補に戻る、絞り込みが0件なら本体と同じ候補、絞り込みが働かない入力、打っている途中のプリエディットは打ったとおりでガイドは絞り込んだ第1候補、絞り込んだ候補を確定してもヒントの読みとつながった読みを学習しない、Ctrl-J の直後の Ctrl-U・Ctrl-K は本体の読み、選び直し中の Ctrl-L は打ったとおりの英字、選び直し中の BackSpace。
- 変換した後のヒント（`e2e-ibus/test_hint_after_conversion.py`、フル辞書）: `Kandou` を変換した後の `;aida` で 間道（候補は変換前のヒントと同じ）、`Wa` の後の `;heiwa` で 和、大小を区別しない、`/` で区切った本体、選び直しからの `;` でウィンドウが閉じ `aida` はラベルでなくローマ字になる、Ctrl-J の直後に Ctrl-U・I・K で替えた後の `;`、ヒントを打っている途中の Esc・Ctrl-G、BackSpace、絞り込みが0件、ヒントを付けられない本体の後の `;` は表示中の語を確定、打っている途中のガイド、学習しない。
- Ctrl-X（`e2e-ibus/test_purge_candidate.py`）: `dict_from_skk` で fcitx5 版の `purge_dict_db`（`かんじ /漢字/感じ/幹事/`）と同じ見出しの辞書を作り、`Kanji` Ctrl-J Ctrl-X で「削除 漢字（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」が aux に出て、Enter で消すと次の候補が第1候補になりアプリへ何も出ず aux に「消した」が残る、続く Ctrl-J の候補表に 漢字 が無い、選び直し中の Ctrl-X で「削除 消す候補のキーを押す（Esc: やめる）」、ラベルのキー `s` で2番目の候補を消すかを聞き Esc でやめると候補表はそのままでその語も残る、辞書の語でない読みの Ctrl-X の文、ローマ字の途中・何も変換していないときの Ctrl-X はこれまでどおり（確定して渡す）。プロンプトが出ている間はガイドでなくプロンプトが aux に出る（T001 の契約の優先）。
- E4（held-out、裁定は「候補・ラベル・プロンプトの文は libsekka の返す UTF-8 をそのまま IBusText にする。送り仮名付きの Ctrl-X のプロンプト（`削除 感じ（かん*）を…`）が fcitx5 版と同じ文になる。E2E のテストで縛る」）: 同じファイルで、送り仮名付きの読み（`kanJi` + Ctrl-J で 感じ。辞書は `dict_from_skk` で送り仮名の見出し（例 `かんj /感/`）を持つものを作るか、フル辞書を使う）の Ctrl-X のプロンプトの文全体が、fcitx5 版の Ctrl-X の文の形（`削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）`）と1文字も違わないこと、全角の括弧・`*`・`／`・`：` がそのままであることを確かめる。期待の文は libsekka の `sekka_context_get_purge_prompt` の文と fcitx5 版の E2E・`fcitx5-sekka/docs/usage.md` から決め、食い違いがあれば NEEDS-ORCHESTRATOR で止まる。
- 判定の仕方: 打鍵の後は `wait_until` で期待の状態を待ち、0.2 秒の静けさに頼らない。各テストは自分の隔離した IBus（`ibus_sekka_factory`）を起こし、テスト同士で何も共有しない（`-n auto`、学習はテストごとの HOME で独立。LESSONS 024）。各テストの後に daemon のログ（エンジンの標準エラーを含む）に打鍵・候補・プロンプト・確定の文が無いこと（N1、judgment: 「ibus-sekka の `eprintln!` などのログの出力に、候補・ガイド・プロンプト・プリエディット・確定の文が入らない」）を `e2e-ibus/test_preedit_underline.py` の N2 の検査と同じ形で確かめる。プロンプトとガイドが `commit` に入らないこと（N5、judgment: 「ガイドとプロンプトは表示だけで、`CommitText` に入るのは libsekka が確定した文だけ」）も確かめる。
- エンジンのファイル・`e2e-ibus/conftest.py`・`ibus_helpers.py`・`e2e/` は変えない。足りない補助はテストのファイルの中に書く。ibus-sekka の不具合（ヒントのキーが効かない・プロンプトが出ないなど）を見つけたら、直さずに NEEDS-ORCHESTRATOR で止まり、再現の打鍵と観測を書く（fix の task になる）。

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

1. SC1: `e2e-ibus/test_hint_narrowing.py` が、ヒント `;` による絞り込みの行（`Kandou;aida` → 間道 と絞った候補、`Wa;heiwa` → 和、大小、区切り2つ、絞った候補の中での選び直しと取消、0件、働かない入力、打っている途中のガイド、学習しない、Ctrl-U・Ctrl-K・Ctrl-L・BackSpace）を fcitx5 版の `e2e/test_hint_narrowing.py` と同じ打鍵と同じ期待で確かめて `-n auto` で緑。
2. SC1: `e2e-ibus/test_hint_after_conversion.py` が、変換した後のヒントの行（`Kandou` の後の `;aida` → 間道、`Wa` の後の `;heiwa` → 和、大小、`/` の本体、選び直しからの `;`、切り替えた後の `;`、Esc・Ctrl-G、BackSpace、0件、付けられない本体、ガイド、学習しない）を fcitx5 版の `e2e/test_hint_after_conversion.py` と同じ打鍵と同じ期待で確かめて `-n auto` で緑。写さなかった fcitx5 版のテスト（HintKey・StickyShiftKey の設定、Ctrl-R）とその理由が task の Log にある。
3. SC1: `e2e-ibus/test_purge_candidate.py` が、Ctrl-X の行（第1候補の表示中の確認のプロンプトの文、Enter で消して次の候補が第1候補になりアプリへ何も出ない、「消した」の文、続く候補表に消した語が無い、選び直し中のラベルのキーでの確認、Esc でやめると候補表もその語も残る、辞書の語でない読みの文、ローマ字の途中と何も変換していないときの Ctrl-X はこれまでどおり）を fcitx5 版の `e2e/test_purge_candidate.py`・`fcitx5-sekka/docs/usage.md` と同じ文で確かめ、プロンプトが出ている間はガイドでなくプロンプトが aux に出ることを確かめて緑。起こし直しの検査を写さなかった理由が task の Log にある。
4. SC1・E4（held-out、裁定は「候補・ラベル・プロンプトの文は libsekka の返す UTF-8 をそのまま IBusText にする。送り仮名付きの Ctrl-X のプロンプト（`削除 感じ（かん*）を…`）が fcitx5 版と同じ文になる。E2E のテストで縛る」）: 同じファイルが、送り仮名付きの 感じ の Ctrl-X のプロンプトの文全体が `削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）` と1文字も違わないことを確かめて緑。
5. 3つのファイルの各テストの後に daemon のログに打鍵・候補・プロンプト・確定の文が無く（N1）、プロンプトとガイドが `commit` に入らない（N5）。e2e-ibus の全体が `-n auto` で緑。ibus-sekka・`e2e-ibus/conftest.py`・`e2e-ibus/ibus_helpers.py`・`e2e/` に変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo build --release --locked)
git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- e2e libsekka/src
grep -qF "（かん*）を辞書から消す？" e2e-ibus/test_purge_candidate.py
python3 -m pytest -p no:cacheprovider -c e2e-ibus/pytest.ini --rootdir e2e-ibus -n auto e2e-ibus/test_hint_narrowing.py e2e-ibus/test_hint_after_conversion.py e2e-ibus/test_purge_candidate.py
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T006: `e2e-ibus/test_hint_narrowing.py`（19 件）・`e2e-ibus/test_hint_after_conversion.py`（30 件）・`e2e-ibus/test_purge_candidate.py`（5 件）を足した。fcitx5 版の打鍵列と期待の文を写し、auxUp → `aux_state()`（fcitx5 の空の auxUp は None）、候補 → `lookup_state()`、ForwardKey → 押しの返答が偽、と読み替えた。IBusLookupTable に「次のページがあるか」が無いので、候補の全体は Ctrl-N で 7 件に満たないページか最初のページへ戻る（libsekka の `next_page` は最後の次で先頭へ回る）まで読む。打鍵の後は表示（エンジンが最後に送る aux）が届くまで `wait_until` で待つ。各テストの後に daemon のログに打鍵・候補・プロンプト・確定の文が無いこと（N1）と、ガイド・プロンプトが commit に入らないこと（N5）を確かめる。エンジン・conftest・ibus_helpers・e2e/ は変えていない。エンジンの不具合は見つからなかった。
- 2026-12-20 — build_T006: 写さなかった fcitx5 版のテストと理由:
  - `test_hint_narrowing.py` の `test_SC3_絞り込みが働かない入力はHintKeyを空にしたときと同じ`: HintKey を空にする設定は M031。代わりに同じ5つの入力（`12;34` は数字の keycode をテストのファイルに持つ）で、打ったとおりに表示し絞り込まない（第1候補が 間道 でない）ことを確かめる `test_SC3_絞り込みが働かない入力は絞り込まない` を置いた。
  - 同 `test_SC4_選び直し中のCtrl_Rの単語登録の読みは本体の読み`: Ctrl-R の単語登録は M031（INTENT Scope: out）。
  - 同 `test_SC5_設定にHintKeyが出て既定はセミコロンで変えると再起動なしで効く`・`test_E12_選べないキーのときは絞り込まずHintKeyを空にしたときと同じ`・`test_E14_打っている途中で変えたらCtrl_Jを押したときの設定を使う`: HintKey の設定は M031。
  - 同 `test_E13_StickyShiftKeyと同じキーならstickyを優先し絞り込まない`: StickyShiftKey は M031。
  - `test_hint_after_conversion.py` の `test_SC4_ヒントを付けられない本体を変換した後のセミコロンは今と同じに表示中の語を確定する` の HintKey を空にしたときとの比べ方: 設定は M031。`;` で表示中の語が確定し `;` から次の入力になることの直接の確かめは写した。
  - 同 `test_SC4_StickyShiftKeyがセミコロンのときはsticky_shiftを優先し今と同じ`: StickyShiftKey は M031。
  - 同 `test_SC5_変換した後のヒントの選び直しのCtrl_Rの単語登録の読みは本体の読み`: Ctrl-R は M031。
  - `test_purge_candidate.py` の「fcitx5 を止めて起こし直しても 漢字 は戻らない」の部分: e2e-ibus のハーネスはテストごとに HOME を作り直し、同じ HOME での起こし直しを持たない。代わりに同じセッションでもう一度 `Kanji` + Ctrl-J を変換し、漢字 が第1候補にも候補表にも戻らないことを確かめる。
- 2026-12-20 — build_T006: E4 の期待の文は libsekka の `purge_prompt`（context.rs の `{PURGE_LABEL}{}を辞書から消す？（Enter: 消す／Esc: やめる）`、送り仮名の単体テスト）・fcitx5 版の E2E・usage.md と一致。task の Approach の「`：` がそのまま」は、実の文では `Enter: `・`Esc: ` の半角の `:` なので、コードポイントの列で文全体を比べ、全角の `（` `）` `？` `／` と半角の `*` `:` があることを確かめる（食い違いでなく Approach の表記の揺れとして扱った）。第1候補の表示中はガイドが空なので、プロンプトの優先は「打っている途中は aux がガイド `[漢字]`、Ctrl-X の後は aux がプロンプトの文そのもの」で確かめる。
- 2026-12-20 — build_T006: dispatch_driver の verify は pass（3ファイル 54 passed、e2e-ibus 全体 142 passed、`git diff --quiet ed0b3af -- e2e libsekka/src` と E4 の grep も通る）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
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
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/libsekka)
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 9.99s
  ```
