# Phase 15: スラッシュ区切り - Pattern Map

**Mapped:** 2026-10-11
**Files analyzed:** 4（新規2、既存の変更2）
**Analogs found:** 4 / 4（実装2本は「同じファイル内の既存の並び」が最良の手本。テスト2本は Phase 14 の統合テストと既存 E2E が手本）

このフェーズは新しい仕組みを足さない。`dispatch_input` に `/` の分岐を1つ足し、`SekkaContext` にヘルパーを1つ足し、`convert_and_stage` で先頭の `/` を1つ外す。以下のパスはすべて `git ls-files` で追跡を確認済み（新規の2本は予定パスで、mirror パスなし）。行番号は 2026-10-11 時点（HEAD `187db30`）で、Phase 15 の実装前の値。差分の実測結果（`cargo test`・clippy・隔離 E2E 13本・3層ゲート）は `15-RESEARCH.md` の Pattern 1〜4 と CONFIRMED 表に既にある（再掲は最小限にする）。

covered_files の境界（ROADMAP 方針）: 入れるのは `libsekka/tests/slash_separator.rs`・`e2e/test_slash_separator.py` と PLAN／SUMMARY。`libsekka/src/context.rs`・`libsekka/src/capi.rs` は入れない。`conversion.rs`・`romaji.rs`・`kana_romaji.rs`・`sekka.cpp`・`sekka.h`・`e2e/conftest.py`・README は触らない。

## File Classification

| 新規/変更ファイル | Role | Data Flow | 最も近い Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/capi.rs`（`dispatch_input` に `/` 分岐、doc コメント更新） | controller（キー→動作の分岐表） | event-driven（キー入力） | 自身の `dispatch_input`（:291-374）の D-160 BackSpace 分岐（:312-314）と D-158 分岐（:333-339） | exact |
| `libsekka/src/context.rs`（`commit_and_hold_slash` 追加、`convert_and_stage` に先頭 `/` の除去） | service（入力状態機械） | transform | 自身の `commit_raw_romaji`（:433-447）・`commit_with_trailing_char`（:468-477）・`convert_and_stage`（:1183-1234） | exact |
| `libsekka/tests/slash_separator.rs`（新規の統合テスト） | test | event-driven（C ABI 経由のキー列） | `libsekka/tests/romaji_debt.rs`（辞書の組み立て・ヘッダ）＋ capi.rs の C ABI 関数群 | role-match |
| `e2e/test_slash_separator.py`（新規の E2E） | test | request-response（隔離 DBus） | `e2e/test_backspace_after_conversion.py`（BS・preedit の観測）／`e2e/test_printable_key_commit.py`（CommitString 列・D-158）／`e2e/test_word_registration.py`（辞書フィクスチャ・`ClientUnfocusCommit`・登録） | exact |

触らない: `e2e/conftest.py`（import するだけ）、`fcitx5-sekka/src/sekka.cpp`（D-14／D-15 の `reset` 分岐は無変更で成り立つ）、`is_romaji_char`（`/` を入れない）、`backspace`・`finish_registration`・`reset`・`finalize_for_reset`（無変更）。

## Pattern Assignments

### `libsekka/src/capi.rs`（controller, event-driven）

**Analog:** 自身の `dispatch_input`（:291-374）

**変数の前提**（:297-299）。新しい分岐はこの `ctrl`・`other` をそのまま使う:
```rust
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
    let alt_only = (modifiers & MOD_ALT) != 0 && !ctrl && (modifiers & MOD_SUPER) == 0;
```

**キー1つにつき1分岐で `ctx` のメソッドを呼ぶ形**（:312-314 の D-160。Rust の戻り値は `c_int`、消費は 1）:
```rust
    if !ctrl && !other && keysym == 0xFF08 {
        return if ctx.backspace() { 1 } else { 0 };
    }
```

**挿入位置**（:320 の `let flushed = ctx.flush_last_commit();` の直後、:322 の `is_romaji_char` 分岐の前）。`15-RESEARCH.md` Pattern 1 で実測済みの差分:
```rust
    // D-220 (Phase 15): `/` with something in the romaji buffer commits the buffer
    // as it is (the left side is not converted) and holds the `/` at the head of
    // the buffer. With an empty buffer it is not handled here and falls through to
    // D-158 below, as before (SLASH-04). ...
    if !ctrl && !other && keysym == 0x2F && ctx.commit_and_hold_slash() {
        debug_assert!(!flushed);
        return 1;
    }
```
- バッファが空なら `commit_and_hold_slash` は false を返すので、:333-339 の D-158 に落ちる（SLASH-04。行頭の `/` は未消費、変換直後の `/` は「日本語/」）。
- `!other` により Alt+`/` は D-185（:350-353）、Ctrl+`/` は D-03／D-162（:363-372）のまま。
- `is_romaji_char`（:71）には `/`（0x2F）を入れない。入れると `Linux/` が最初の `/` でバッファに入り、D-220 の「左を確定」が起きない。

**D-158 の既存形**（:333-339。バッファが空の `/` が落ちる先。変更しない）:
```rust
    if !ctrl && !other && is_printable_ascii(keysym) {
        return if ctx.commit_with_trailing_char(keysym as u8 as char) {
            1
        } else {
            0
        };
    }
```

**doc コメント**: `dispatch_input` の上の doc（:285 付近まで続く D-158 などの説明）に、D-220 の1段落を足す。コメントは英語、既存の書き方（`D-NNN (Phase N):` で始める）に合わせる。

---

### `libsekka/src/context.rs`（service, transform）

**Analog:** 自身の `commit_raw_romaji`（:433-447）と `convert_and_stage`（:1183-1234）

**再利用する既存メソッド**（:433-447。バッファをそのまま `committed_output` に移して preedit を消す。先頭で D-12 の flush を呼ぶが、バッファ非空なら `last_commit` は None なので no-op）:
```rust
    pub fn commit_raw_romaji(&mut self) -> bool {
        let flushed = self.flush_last_commit();
        if self.state != ConversionState::Input || self.romaji_buffer.is_empty() {
            return flushed;
        }
        let text = std::mem::take(&mut self.romaji_buffer);
        self.committed_output = Some(text);
        self.preedit.clear();
        true
    }
```

**追加するメソッド**（`commit_raw_romaji` の直後、:447 の次。`15-RESEARCH.md` Pattern 1 で実測済み。doc コメントは `///` で `# Returns` を持つ既存メソッドの形に合わせる）:
```rust
    /// Commits the romaji buffer as it is and holds a `/` at the head of the buffer
    /// (D-219/D-220, Phase 15)
    pub fn commit_and_hold_slash(&mut self) -> bool {
        if self.state != ConversionState::Input || self.romaji_buffer.is_empty() {
            return false;
        }
        debug_assert!(
            self.last_commit.is_none(),
            "the romaji buffer is empty in the commit display state (revised D-08)"
        );
        self.commit_raw_romaji();
        self.romaji_buffer.push('/');
        self.preedit = self.romaji_buffer.clone();
        true
    }
```
`debug_assert!` の文言は :1223-1226 の既存の不変条件と同じ文面にする。

**`convert_and_stage` の変更**（:1183-1186 の `if self.romaji_buffer.is_empty() { return false; }` の直後に足し、:1204 の `let raw_romaji` を `let mut` にする）。現状:
```rust
    fn convert_and_stage(&mut self) -> bool {
        if self.romaji_buffer.is_empty() {
            return false;
        }
        // Move to the Converting state.
        self.state = ConversionState::Converting;
        ...
        let (candidates, reading) = self.build_candidate_list();
        ...
        let raw_romaji = std::mem::take(&mut self.romaji_buffer);
```
足す内容（`15-RESEARCH.md` Pattern 2。実測済み）:
```rust
        // D-221a: バッファが "/" だけなら consume して何も変えない（Pitfall 4: false だと Ctrl-J がアプリに届く）
        if self.romaji_buffer == "/" {
            return true;
        }
        // D-221: 先頭の "/" をちょうど 1 文字だけ外して build_candidate_list に渡す
        let held_slash = self.romaji_buffer.starts_with('/');
        if held_slash {
            self.romaji_buffer.remove(0);
        }
        ...
        let mut raw_romaji = std::mem::take(&mut self.romaji_buffer);
        ...
        // else 枝（LastCommit 作成）の直前
            if held_slash {
                raw_romaji.insert(0, '/');   // D-222: BackSpace の戻し先に "/" を残す
            }
```
- `/` を外す位置は `state = Converting` と `build_candidate_list()` の前。`analyze_input` は先頭文字の大文字判定とバイトオフセットを使うので、外す前に呼ぶと誤判定する。
- `candidates.is_empty()` の防御枝（:1206-1212）は `/` を外した `raw_romaji` をそのまま出す。`/` は出ない（Open Questions 2。変えない）。
- `LastCommit { text, candidates, index, raw_romaji, reading }`（:1216-1222）の `reading` は `build_candidate_list` の `full_kana` なので `/` は入らない。単語登録の読みと学習も同じ。

**無変更で成り立つ箇所**（読んで確認済み。触らない）: `backspace`（:515-542。`last_commit.raw_romaji` を戻して末尾を `pop`）、`finish_registration`（:752-756。内側の `commit_raw_romaji` で `/IP` を語に足す）、`reset`／`finalize_for_reset`／`finalize_staged`（D-225）。

**Error handling**: この層に `Result` は無い。戻り値の bool が「消費したか」を表し、capi.rs が `c_int` に変える。

---

### `libsekka/tests/slash_separator.rs`（test, event-driven）

**Analog:** `libsekka/tests/romaji_debt.rs`（ヘッダ・辞書の組み立て）。ただし `romaji_debt.rs` は `SekkaContext` を直接使う。`dispatch_input` は private なので、本ファイルは `sekka::capi::*` の C ABI を通す（`15-RESEARCH.md` Pattern 3 の `Session` 骨格を土台にする）。

**ヘッダとモジュールコメント**（`romaji_debt.rs:1-10` を踏襲。SPDX 3行＋`//!` の説明。公開 API だけを使い、変換手順を写さない旨を書く）:
```rust
// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

//! Phase 14 integration tests (the romaji debt left over from v1.4)
//!
//! These tests use only the public API of the library. ...
```
Phase 15 では `//! Phase 15 integration tests (the slash separator, SLASH-01 to 05)` に替える。

**辞書の書き方**（`romaji_debt.rs:42-55`。`write_dict` で一時ファイルに書く。`dir` は辞書より先に宣言し、辞書ファイルより長生きさせる）:
```rust
    let dir = tempfile::tempdir().expect("create a temporary directory");
    let mut map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
    for (reading, word) in entries {
        map.entry((*reading).to_string())
            .or_default()
            .push(DictEntry::new(*word));
    }
    let path = dir.path().join("mini.dict");
    dict_format::write_dict(&path, &map).expect("write the dictionary");
```
C ABI 版では、後半の `ImmutableFileDict::open` の代わりに `sekka_file_dict_new(path: *const c_char, encoding: *const c_char) -> *mut SekkaDictionaryFfi`（capi.rs:956）を使い、`sekka_context_set_dictionaries(ctx, dicts: *mut *mut SekkaDictionaryFfi, count: c_int)`（:1077）で渡す。辞書の中身は `にほんご→日本語`、`えいご→英語` の2語（E2E と同じ）。

**C ABI の関数（キーを打つ側）**（`Session` に包む）:
- `sekka_context_new()`（:587）／`sekka_context_free`（:607）／`sekka_free_dictionary`（:1014）
- `sekka_context_process_key_event(ctx, keysym: u32, modifiers: u32, is_release: c_int) -> c_int`（:684）
- `sekka_context_trigger(ctx) -> c_int`（:1474、Ctrl-J）
- `sekka_context_poll_output`（:814）／`sekka_context_take_forward_key`（:736）／`sekka_context_get_preedit`（:764）。返り値の文字列は `sekka_free_string`（:644）で解放
- `sekka_context_reset`（:625）／`sekka_context_finalize_for_reset`（:1304）／`sekka_context_is_registering`（:1321）／`sekka_context_get_registration_reading`（:1347）

**Session の振る舞い**（`15-RESEARCH.md` Pattern 3）: 打鍵ごとに C++ の `keyEvent` を再現する。consumed なら `poll_output` を空になるまで `app` に足し、`take_forward_key` が 1 ならアプリへの転送を印として足す。未消費なら素通し（印字可能 ASCII は文字、BackSpace は `app.pop()`）。`reset(true)` は D-15（`finalize_for_reset` → `poll_output` → `reset`）、`reset(false)` は D-14（`reset` だけ）。`Drop` で `ctx` を先に、`dict` を後に free し、`TempDir` はフィールドで最後に落とす。

**テストの内容**: `15-RESEARCH.md` の Phase Requirements → Test Map と「D-224 ほかの全行の追跡」の表をそのまま行にする。
- **Pitfall 1（必須）:** 日本語に変換する行は `Nihongo`（先頭大文字）で打つ。全小文字は「にほんご」になる。VERIFICATION に注記する。
- **Pitfall 5:** `a/b/c` Ctrl-J の期待値は、`a/b` が確定済みで `/` が1つだけ消えることを見る（`c` 単独は全角「ｃ」）。
- RED になるテスト（`Linux/` 分岐、D-221a、D-222）を先に書いて赤→緑。SLASH-04 の行頭 `//`、変換直後の `/` は PIN（変更前も緑）。
- 変異確認: `raw_romaji.insert(0, '/')` を落とすと D-222 の行が赤になることを実装時に一度確かめる。
- `#![allow(clippy::missing_safety_doc)]` は不要（`unsafe` ブロックの中で呼ぶだけ）。`cargo clippy --all-targets -- -D warnings` を通す。

---

### `e2e/test_slash_separator.py`（test, request-response）

**Analogs:** `e2e/test_backspace_after_conversion.py`（BS・preedit）、`e2e/test_printable_key_commit.py`（D-158、CommitString 列）、`e2e/test_word_registration.py`（辞書フィクスチャ・`ClientUnfocusCommit`・Ctrl-R 登録）

**Imports**（`conftest.py` は触らず、import だけする。`test_word_registration.py:15-30` の前例）:
```python
import pytest
from jeepney import new_method_call

from conftest import convert_skk_dictionary
from dbus_helpers import (
    CAPS_FOR_E2E,
    CONTROL,
    KEYSYM,
    candidates_from_client_side_ui,
    drain_all,
    process_key,
    send_text,
)
```
- 使う fixture: `sekka_session`（辞書が `mini_dict_db` の既定。`にほんご→日本語` だけで足りる行）、`sekka_session_factory`（`dict_path=` を渡す。辞書を差し替える行と FocusOut の行）、`sekka_dict_tool`（辞書フィクスチャの引数）。`tmp_path_factory` は pytest 標準。
- `mini-dict.skk` に `えいご→英語` は無い。`日本語/英語` の行にはファイル内の辞書フィクスチャが要る。

**辞書フィクスチャ**（`test_word_registration.py:45-61` と同形。モジュール内に置く。`15-RESEARCH.md` Pattern 4）:
```python
_REGISTRATION_DICT_SKK = """;; Phase 10 の登録 E2E 専用。...
せっか /赤化/
"""

@pytest.fixture(scope="module")
def registration_dict_db(sekka_dict_tool, tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("registration-dict")
    src = out_dir / "registration-dict.skk"
    src.write_text(_REGISTRATION_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "registration-dict.db")
```
Phase 15 では `slash_dict_db`・`にほんご /日本語/`・`えいご /英語/` に替える。

**キーシンボル**: `dbus_helpers.KEYSYM` に `/` は無い。`test_printable_key_commit.py:26-27` の前例どおりモジュール定数にする:
```python
# dbus_helpers.KEYSYM に無いキーシンボル。X11 keysym は印字可能ASCII域で
# code point と一致する（dbus_helpers.py の KEYSYM 定義と同じ前提）。
KEY_SLASH = 0x2F
```
`send_text(conn, addr, "Linux/Nihongo")` は内部で `KEYSYM.get(ch, ord(ch))` を引くので `/` も打てる（`dbus_helpers.py:137-139`）。個別に確かめるときは `process_key(conn, addr, KEY_SLASH)`。

**観測ヘルパー**（`test_printable_key_commit.py:31-33`・`test_backspace_after_conversion.py:31-38` の2つをこのファイルに複製して使う。import はしない）:
```python
def _コミット列(step) -> list:
    """drain_all の結果から CommitString のボディ列だけを取り出す。"""
    return [sig.body for sig in step.get("CommitString", [])]


def _preedit(step):
    """drain_all の結果から UpdateFormattedPreedit の最後の body[0] を取り出す。"""
    return step["UpdateFormattedPreedit"][-1].body[0]
```

**打鍵と観測の核**（`test_printable_key_commit.py:42-67`。打ってから `queue.clear()`、観測するキーだけ `process_key`、`drain_all(conn, queue, settle=0.1)`）:
```python
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Ctrl")), "Ctrl の全キーが handled=True であるべき"
    drain_all(conn, queue, settle=0.1)
    queue.clear()

    assert process_key(conn, addr, KEY_PLUS) is True

    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Ctrl+",)], (...)
    assert "ForwardKey" not in step, (...)
    if "UpdateFormattedPreedit" in step:
        assert step["UpdateFormattedPreedit"][-1].body[0] == []
```
- テストは `@pytest.mark.e2e` を付け、名前は日本語の関数名、docstring に打鍵列を書く（`test_backspace_after_conversion.py:41-49`）。
- Ctrl-J は `process_key(conn, addr, KEYSYM["j"], state=CONTROL)`、preedit の期待値は `[("日本語", 0)]` の形（`test_backspace_after_conversion.py:57`）。
- **Pitfall 9:** 何も変わらないキー（D-221a の Ctrl-J など）は `UpdateFormattedPreedit` が出ないことがある。`step["UpdateFormattedPreedit"][-1]` でなく `step.get(...)` で読む（`test_backspace_after_conversion.py:217-218` の前例）。
- **行頭の `//`（SLASH-04）:** `process_key(...)` は `False` を返し、CommitString も ForwardKey も出ない。`is True` と期待しない。

**FocusOut の行**（`test_word_registration.py:32-43, 1094-1102`。`1 << 5` を自前の定数にして、そのテストだけ `SetCapability` を追加で立てる。立てないと fcitx5 コアが `reset()` より前に client preedit を commit してしまう。Pitfall 2）:
```python
_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5

    session = sekka_session_factory(dict_path=registration_dict_db)
    session.conn.send_and_get_reply(
        new_method_call(
            session.addr,
            "SetCapability",
            "t",
            (CAPS_FOR_E2E | _CAP_CLIENT_UNFOCUS_COMMIT,),
        )
    )
```
`test_word_registration.py` からは import しない（定数は複製する）。FocusOut／Reset を送るヘルパーは同ファイルの当該テスト（:985-1195）から送り方を読んで写す。

**Ctrl-R／登録の行**（D-226・D-227）: `test_word_registration.py` の `_文字列を打つ`・`_打つ` ヘルパー（:64 付近以降）と同じ形で `Nihongo` Ctrl-J Ctrl-R `TCP/IP` Enter →「TCP/IP」を固定する。読みは client preedit が「にほんご」であることで見る（`/` を含めない）。

**行の割り当て**: `15-RESEARCH.md` の Test Map（13本の構成）に従う。SLASH-04・D-225・D-226・D-227 は変更前の `.so` でも緑（回帰ピン）、残りは RED。E2E の前に `workflow.build_command` を走らせる（Pitfall 8。`sekka_addon_fresh` が古い `.so` を弾く）。

---

## Shared Patterns

### 状態機械の不変条件（D-12）
**Source:** `libsekka/src/context.rs:1198-1226`（`convert_and_stage`）と `libsekka/src/capi.rs:316-320`
**Apply to:** `commit_and_hold_slash`、`dispatch_input` の新しい分岐
「`last_commit` が Some ならローマ字バッファは空」を崩さない。flush は `dispatch_input` の :320 の1か所だけ。新しい分岐はその後に置く。

### 消費の戻り値
**Source:** `libsekka/src/context.rs:433-447`（`commit_raw_romaji` のコメント Pitfall 1）
**Apply to:** `commit_and_hold_slash`、`convert_and_stage` の D-221a
消費したのに false を返すと、確定がつぎのイベントに上書きされて消える（Ctrl-J がアプリへ届く）。D-221a は `true` を返す。

### 英語のコード内コメント
**Source:** `libsekka/src/capi.rs`・`context.rs` の既存コメント
**Apply to:** `src/` の追加行すべて
`D-NNN (Phase N):` で始める英語。本 PATTERNS.md は日本語だが、ソース内コメントは既存に合わせる。

### E2E の隔離
**Source:** `e2e/conftest.py:1045`（`sekka_session_factory`）
**Apply to:** `e2e/test_slash_separator.py`
fcitx5 を自前で起動しない。`dbus-run-session` を使わない。1テストにつき `sekka_session_factory` は1回だけ呼ぶ。

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| （なし） | — | — | 4本とも手本あり。ただし C ABI 経由でキー列を再現する `Session` ヘルパーは既存の統合テストに前例がなく、`15-RESEARCH.md` Pattern 3 の骨格を使う |

## Metadata

**Analog search scope:** `libsekka/src/`（capi.rs・context.rs）、`libsekka/tests/`、`e2e/`（test_*.py・dbus_helpers.py・conftest.py の fixture 定義）
**Files scanned:** 約 10（`git ls-files` で追跡を確認: capi.rs・context.rs・romaji_debt.rs・conftest.py・dbus_helpers.py・上記 E2E 3本）
**Pattern extraction date:** 2026-10-11
