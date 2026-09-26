# Phase 4: ユーザー辞書・学習機能検証 - Pattern Map

**Mapped:** 2026-09-26
**Files analyzed:** 8（変更7 + 新規1）
**Analogs found:** 8 / 8

## File Classification

| 変更/新規ファイル | Role | Data Flow | 最近傍 Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/dictionary/mod.rs`（`Dictionary::save()` 追加） | trait定義（model層） | CRUD（既定実装つきメソッド追加） | 同ファイル内 `record_selection`（`:153-161`） | exact（同一ファイル・同一パターン） |
| `libsekka/src/dictionary/user_dict.rs`（`record_selection` CAS化） | model（sledバックエンドrepository） | CRUD（read-modify-write→CAS） | 同ファイル `UserDict::save()`（`:64-67`）と `record_selection` 現行実装（`:135-173`） | exact（既存関数の書き換え） |
| `libsekka/src/context.rs`（`save_dictionaries` 追加） | service（aggregate root） | CRUD（複数辞書への委譲） | 同ファイル `SekkaContext` の他の集約メソッド（`set_dictionaries` 相当） | exact |
| `libsekka/src/capi.rs`（`sekka_context_save_dictionaries` 実装） | controller（C ABI境界） | request-response | 同ファイル内の他の `#[no_mangle] pub extern "C" fn sekka_context_*` 群（`catch_unwind` パターン使用箇所） | exact |
| `libsekka/bin/sekka-dict-tool.rs`（`dump` サブコマンド追加） | CLIツール（utility/controller） | file-I/O | 同ファイル `"convert"` 分岐（`:286-358`） | exact |
| `fcitx5-sekka/src/sekka.cpp` / `sekka.h`（`SekkaEngine::save()` override） | controller（fcitx5アドオンライフサイクルフック） | event-driven | 同ファイル `reloadConfig()`（`:237-240`）と `reloadDictionaries()`（`:242-267`） | exact |
| `e2e/conftest.py`（`extra_args`、`_attach_sekka_session`、`sekka_restart_session_factory`） | fixture/utility | event-driven（プロセスライフサイクル） | 同ファイル `fcitx5_launcher`（`:603-698`）と `sekka_session_factory`（`:751-820`） | exact（既存フィクスチャの分割・複製） |
| `e2e/test_learning_persistence.py`（新規） | test（E2E） | event-driven（プロセス再起動を跨ぐ検証） | `e2e/test_dict_error_e2e.py` | role-match（構造が最も近い） |

## Pattern Assignments

### `libsekka/src/dictionary/mod.rs`（trait, CRUD）

**Analog:** 同ファイル `trait Dictionary` 内 `record_selection` の既定実装パターン（`:153-161`）

**既存の「既定実装で無害に倒す」パターン**（`libsekka/src/dictionary/mod.rs:159-161`）:
```rust
fn record_selection(&self, _reading: &str, _word: &str) -> Result<(), DictError> {
    Err(DictError::ReadOnlyViolation)
}
```

RESEARCH.md が提示する `save()` は方向が逆（読み取り専用辞書は無害な `Ok(())`、書き込み可能な `UserDict` だけが実処理をオーバーライド）だが、「既定実装をトレイト本体に書き、`UserDict` だけが override する」構造そのものは `roman_bucket` / `symspell_bucket`（`:169-171`, `:184-186`、どちらも `Ok(Vec::new())` を既定に返す）と同型。3つ目の実例として揃える:
```rust
fn save(&self) -> Result<(), DictError> {
    Ok(())
}
```

`ImmutableFileDict`（`libsekka/src/dictionary/immutable_dict.rs:71-` `impl Dictionary for ImmutableFileDict`）側は override せず既定の `Ok(())` を継承すればよい——`roman_bucket`/`symspell_bucket` は `ImmutableFileDict` がオーバーライドする側だが、`save()` は逆に `UserDict` がオーバーライドする側である点に注意。

---

### `libsekka/src/dictionary/user_dict.rs`（model, CRUD → CAS原子化）

**Analog:** 同ファイル内 `UserDict::save()`（`:64-67`）と現行 `record_selection`（`:135-173`）

**既存の `save()` 実装**（コピー元そのもの。`impl Dictionary for UserDict::save()` はこれへ委譲するだけ）:
```rust
// libsekka/src/dictionary/user_dict.rs:64-67
pub fn save(&self) -> Result<(), DictError> {
    self.db.flush()?;
    Ok(())
}
```

**現行 `record_selection`**（CAS化前。read-modify-write構造と、落としてはいけない索引フック2本の位置が分かる。`:135-173`）:
```rust
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let mut entries = self.load_entries(reading)?;
    let mut found = false;
    for entry in entries.iter_mut() {
        if entry.word == word {
            entry.frequency += 1;
            found = true;
            break;
        }
    }
    if !found {
        entries.push(DictEntry::new(word).with_frequency(1));
    }
    self.store_entries(reading, &entries)?;

    // D-73/D-95のフック点（store_entries成功直後）
    if let Ok(mut idx) = self.roman_index.write() {
        idx.insert(reading);
    }
    if let Ok(mut idx) = self.symspell_index.write() {
        idx.insert(reading);
    }
    Ok(())
}
```

**CAS化後の形は RESEARCH.md Code Examples の `fetch_and_update` 版（`04-RESEARCH.md:530-584`）をそのまま採用する。** 索引フック2本（`roman_index.write()` / `symspell_index.write()`）は `fetch_and_update` クロージャの**外**、CAS成功確定後に1回だけ置く（RESEARCH.md Pitfall 2）。クロージャが `None` を返すとキーが削除される罠（Pitfall 1）に注意し、デシリアライズ/シリアライズ失敗時は変更前バイト列を `Some(...)` として返す。

**エラー型:** `self.db.flush()?` と同様、`sled::Error` は `?` で `DictError::BackendError` へ自動変換される（`From<sled::Error> for DictError` が既に存在する前提。`libsekka/src/dictionary/mod.rs` の `DictError` 定義を確認すること）。

---

### `libsekka/src/context.rs`（service, CRUD）

**Analog:** RESEARCH.md Code Examples（`04-RESEARCH.md:461-483`）がそのまま実装案。同ファイル内の `dictionaries: Vec<Arc<dyn Dictionary>>` フィールド（`:202`）への既存アクセスパターンに倣う。

```rust
/// 保持しているすべての辞書へ保存を指示する
///
/// 1つでも失敗すれば最初のエラーを返す（他の辞書への保存は試行し続ける）。
pub fn save_dictionaries(&self) -> Result<(), DictError> {
    let mut first_err = None;
    for dict in &self.dictionaries {
        if let Err(e) = dict.save() {
            if first_err.is_none() {
                first_err = Some(e);
            }
        }
    }
    match first_err {
        Some(e) => Err(e),
        None => Ok(()),
    }
}
```

---

### `libsekka/src/capi.rs`（controller, request-response）

**Analog:** 同ファイル内の既存スタブそのもの（置き換え対象、`:885-889`）。`catch_unwind` によるパニック境界の張り方は同ファイル内の他の `#[no_mangle] pub extern "C" fn` 群（例: `sekka_context_get_candidates` 等）に倣う。

**現行スタブ**（置き換え対象）:
```rust
/// ユーザー辞書をディスクに保存する
#[no_mangle]
pub extern "C" fn sekka_context_save_dictionaries(_ctx: *mut SekkaContextFfi) -> c_int {
    0
}
```

**実装案**（RESEARCH.md `04-RESEARCH.md:486-502`。D-102の「戻り値を生かす」契約どおり0/非0を返す）:
```rust
#[no_mangle]
pub unsafe extern "C" fn sekka_context_save_dictionaries(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 1;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        match ctx.ctx.save_dictionaries() {
            Ok(()) => 0,
            Err(_) => 1,
        }
    }))
    .unwrap_or(1)
}
```

注意: 既存スタブは `pub extern "C" fn`（`unsafe` なし）。null チェックを追加する場合は他の `sekka_context_*` 関数のシグネチャ（`unsafe extern "C"` か否か）と揃えること。`libsekka/src/capi.rs` の他関数の null チェック慣行を計画時に確認する。

---

### `libsekka/bin/sekka-dict-tool.rs`（CLIツール, file-I/O）

**Analog:** 同ファイル `"convert"` サブコマンド分岐（`:286-358`）。`match args[1].as_str()` の1アーム追加という構造がそのまま雛形。

**既存の分岐構造**:
```rust
match args[1].as_str() {
    "convert" => {
        if args.len() < 3 {
            eprintln!("エラー: 入力ファイルが指定されていません。");
            print_usage();
            process::exit(1);
        }
        // ... オプションパース ...
        if let Err(e) = convert(input_file, output_path, encoding, force) {
            eprintln!("エラー: {}", e);
            process::exit(1);
        }
    }
    "--help" | "-h" | "help" => {
        print_usage();
    }
    other => {
        eprintln!("エラー: 不明なサブコマンド: {}", other);
        print_usage();
        process::exit(1);
    }
}
```

**`dump` 追加案**（RESEARCH.md `04-RESEARCH.md:371-396`。`UserDict::prefix_search("")` で全件走査。sled排他ロックにより fcitx5 起動中は失敗する制約をエラーメッセージに明記すること）:
```rust
"dump" => {
    if args.len() < 3 {
        eprintln!("エラー: ユーザー辞書のパスが指定されていません。");
        process::exit(1);
    }
    let path = &args[2];
    match sekka::dictionary::user_dict::UserDict::open(path) {
        Ok(dict) => match sekka::dictionary::Dictionary::prefix_search(&dict, "") {
            Ok(results) => {
                for (reading, entries) in results {
                    for entry in entries {
                        println!("{}\t{}\t{}", reading, entry.word, entry.frequency);
                    }
                }
            }
            Err(e) => { eprintln!("エラー: {}", e); process::exit(1); }
        },
        Err(e) => {
            eprintln!("エラー: ユーザー辞書を開けません: {}", e);
            eprintln!("（fcitx5がこのファイルを使用中の可能性があります。終了後に再試行してください）");
            process::exit(1);
        }
    }
}
```
`print_usage()` にも `dump <path>` の1行を足すこと（既存 `convert` の使い方説明の並びに倣う）。

---

### `fcitx5-sekka/src/sekka.cpp` / `sekka.h`（controller, event-driven）

**Analog:** 同ファイル `reloadConfig()`（`:237-240`）と `reloadDictionaries()`（`:242-267`）。「override を追加する場所」と「外す前に必ず `reset(true)` を通す」規律の両方がここにある。

**既存の override 位置と最小形**（`sekka.cpp:237-240`）:
```cpp
void SekkaEngine::reloadConfig() {
    fcitx::readAsIni(config_, "conf/sekka.conf");
    reloadDictionaries();
}
```

**`reloadDictionaries()` が持つ規律**（`:242-267`。`sekka_context_set_dictionaries` 呼び出し前に必ず `state->reset(true)` を通す。「外す前に確定してから消す」という同じ規律は `save()` には直接は適用されないが、デストラクタ順序に依存する既存コードの一例として参照する）:
```cpp
void SekkaEngine::reloadDictionaries() {
    auto &icManager = instance_->inputContextManager();
    icManager.foreach([this](InputContext *ic) {
        auto *state = ic->propertyFor(&factory_);
        state->reset(true);
        sekka_context_set_dictionaries(state->context(), nullptr, 0);
        return true;
    });
    closeDictionaries();
    openDictionaries();
    icManager.foreach([this](InputContext *ic) {
        applyDictionaries(ic->propertyFor(&factory_)->context());
        return true;
    });
}
```

**デストラクタの既存形**（`sekka.cpp:182`。`save()` が何を呼べるか・呼べないかの参考——デストラクタは `closeDictionaries()` だけを呼び、`icManager` を経由した辞書アクセスはしていない）:
```cpp
SekkaEngine::~SekkaEngine() { closeDictionaries(); }
```

**`sekka.h` の C ABI 前方宣言**（`:19-68`。手書き・cbindgenと非同期。`sekka_context_save_dictionaries` は既に宣言済み——`capi.rs` のシグネチャを `unsafe extern "C"` に変える場合、ここの宣言自体は変更不要だが、コメント冒頭の「C ABIを変えたらここを手で直すこと」の規律を思い出すこと）:
```cpp
int sekka_context_save_dictionaries(SekkaContextFfi *ctx);
```

**override 追加案**（RESEARCH.md Open Questions #1 のとおり、「代表コンテキスト経由」か「辞書ハンドル直接API新設」かは計画時に確定すること。`sekka.h` の `public:` セクションへ `void save() override;` を `reloadConfig()` 宣言の近くに追加する形は `reloadConfig()` の既存宣言パターンに倣う）。

---

### `e2e/conftest.py`（fixture, event-driven）

**Analog:** 同ファイル `fcitx5_launcher`（`:603-698`）と `sekka_session_factory`（`:751-820`）。

**`fcitx5_launcher` の `_launch` シグネチャと argv 構築**（`:632-680`。`extra_args` を足す挿入位置は `"-D"` の後ろ）:
```python
def _launch(
    *,
    dict_path: Path,
    user_dict_path: Optional[Path] = None,
    launch_prefix: tuple = (),
    startup_timeout: float = 10.0,
):
    ...
    proc = subprocess.Popen(
        [
            *launch_prefix,
            fcitx5_bin,
            "--enable=sekka,keyboard,dbus,dbusfrontend",
            "--disable=all",
            "-D",
        ],
        env=isolated_env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
    )
    stack.callback(_terminate_process, proc, name="fcitx5", log_path=log_path)
    ...
```
`extra_args: tuple = ()` を追加し、`"-D"` の後ろへ `*extra_args` を展開する（`fcitx5 -r` のテストで `extra_args=("-r",)` を渡すため）。デフォルト値 `()` により既存呼び出しは無変更で通る。

**`sekka_session_factory` のセッション組み立て部分**（`:783-813`。`_attach_sekka_session` ヘルパーへ切り出す対象）:
```python
nonlocal called
assert not called, "sekka_session_factory は1テストにつき1回しか呼べません"
called = True

proc, log_path = fcitx5_launcher(
    dict_path=dict_path,
    user_dict_path=user_dict_path,
    launch_prefix=launch_prefix,
    startup_timeout=startup_timeout,
)

bus_address = isolated_env["DBUS_SESSION_BUS_ADDRESS"]
conn = open_dbus_connection(bus=bus_address)
stack.callback(conn.close)

ic_path = create_input_context(conn, "sekka-e2e-test")
addr = ic_addr(ic_path)
rule: MatchRule = match_rule_for(ic_path)

queue = stack.enter_context(conn.filter(rule, bufsize=64))
conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
queue.clear()

return SekkaSession(
    conn=conn, addr=addr, queue=queue, proc=proc,
    dict_path=dict_path, log_path=log_path,
)
```

**新設フィクスチャの形は RESEARCH.md が既に具体案を持つ**（`04-RESEARCH.md:280-317`。`_attach_sekka_session` + `sekka_restart_session_factory`）。`sekka_session_factory` 自体（`:751-820`）の1回制限は変更しない（既存テスト群の前提を壊さないため、RESEARCH.md Pitfall 3）。

**`_terminate_process` の既存動作**（`:127-147`。graceful再起動テストの後片付けに使う。既に「死んでいるプロセスへの安全なno-op」であることを確認済み）は変更不要——そのまま呼び出せる。

---

### `e2e/test_learning_persistence.py`（新規, test）

**Analog:** `e2e/test_dict_error_e2e.py`。理由: 本フェーズの新規テストと同様に「モジュールdocstringで背景・スコープ外・合否線引きを日本語で詳しく説明してから import する」という構造が、`e2e/` 内で最も近い先例。両者とも決定番号（D-90 / D-98〜D-103相当）を根拠に「何を測り、何を測らないか」を明記する書き方をしている。

**冒頭のdocstring構造**（`e2e/test_dict_error_e2e.py:1-22`。この型で「スコープ外」「切り分け」節を明記する書き方をそのまま踏襲する）:
```python
"""辞書障害時（マスター辞書が見つからない／壊れている）でも入力操作が
一切ブロックされないことを実機で確認するE2E（D-90、SC3前半、FR-009の検知側）。

**切り分け（D-90）:** ...

**スコープ外（D-65/D-66）:** ...
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    drain_all,
    process_key,
    send_text,
)
```

新規ファイルでは D-98/D-99/D-100/D-101 を同様に明記し、「SIGKILLは記録のみで合否対象外」（D-100）と「SC2（dump検証）とSC3（再起動後候補順）は別の主張」（RESEARCH.md「D-98(a)」節）を冒頭で線引きすること。fixture は `sekka_restart_session_factory`（新設）と `mini_dict_db` / `fulldict_db`（Claude's Discretionでどちらか選択）を使う。テスト名は日本語（言語ポリシー）。マーカーは `fulldict_db` を使う場合のみ `fulldict` マーカーを付ける（`test_dict_error_e2e.py` が付けていない理由と同じ判断基準）。

---

## Shared Patterns

### エラー型変換（`sled::Error` → `DictError`）
**Source:** `libsekka/src/dictionary/user_dict.rs:64-67`（`self.db.flush()?`）
**適用対象:** `UserDict::save()`、CAS化後の `record_selection`
`?` 演算子による自動変換に頼る。新規に `From<sled::Error>` 実装を書き足す必要はない（既存の `save()` / `open()` が同じ変換に依存している）。

### 「既定実装 + オーバーライド」構造
**Source:** `libsekka/src/dictionary/mod.rs:153-186`（`record_selection` / `roman_bucket` / `symspell_bucket`）
**適用対象:** `Dictionary::save()`
トレイト本体に無害な既定実装を書き、`UserDict` だけが意味のある実装を持つ。既存3メソッドと合わせて4つ目の実例になる。

### C ABI境界の `catch_unwind` パニック境界
**Source:** `libsekka/src/capi.rs`（既存 `#[no_mangle] pub extern "C" fn` 群）
**適用対象:** `sekka_context_save_dictionaries`
Rust側パニックがC++側へ伝播しないよう `catch_unwind` で包み、`.unwrap_or(<エラー値>)` で握り潰す。

### fcitx5アドオンoverrideの追加位置
**Source:** `fcitx5-sekka/src/sekka.cpp:237-240`（`reloadConfig()`）、`sekka.h` の `public:` セクション宣言順
**適用対象:** `SekkaEngine::save()`
既存の1個目のoverride（`reloadConfig()`）のすぐ近くに宣言・実装を並べる。

### fixtureの「共通ロジックを崩さず新設で迂回する」規律
**Source:** `e2e/conftest.py`（`fcitx5_launcher` と `sekka_session_factory` の分離、RESEARCH.md Pitfall 3）
**適用対象:** `sekka_restart_session_factory`
既存フィクスチャの1回制限アサートを直接崩さず、共通ロジックを別ヘルパーへ切り出して新設フィクスチャから呼ぶ。03-REVIEW.md CR-01（起動ロジック二重化の再発）を再発させない。

## No Analog Found

なし。8ファイルすべてに role-match 以上の analog が見つかった。

## Metadata

**Analog search scope:** `libsekka/src/`, `libsekka/bin/`, `fcitx5-sekka/src/`, `e2e/`
**Files scanned:** `libsekka/src/dictionary/mod.rs`, `user_dict.rs`, `immutable_dict.rs`, `libsekka/src/context.rs`, `libsekka/src/capi.rs`, `libsekka/bin/sekka-dict-tool.rs`, `fcitx5-sekka/src/sekka.cpp`, `sekka.h`, `e2e/conftest.py`, `e2e/test_dict_error_e2e.py`（+ RESEARCH.md Code Examples を一次資料として全面採用）
**Pattern extraction date:** 2026-09-26
</content>
