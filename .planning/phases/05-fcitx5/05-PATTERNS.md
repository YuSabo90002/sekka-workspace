# Phase 5: fcitx5統合・設定検証 - Pattern Map

**Mapped:** 2026-09-26
**Files analyzed:** 17（既存改修 12 + 新設 e2e 6 + ctest 1 は既存ファイル拡張に含む）
**Analogs found:** 17 / 17

このフェーズはポリグロット（Rust `libsekka/` / C++ `fcitx5-sekka/` / pytest `e2e/`）で、
層ごとに analog が異なる。**層を跨いだ analog の代用は行わない。**

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `fcitx5-sekka/src/sekka.h`（`getConfig`/`setConfig` override 追加） | addon (C++ header) | request-response | 同ファイル既存の `reloadConfig()`/`save()` override 宣言 | exact（同ファイル内の既存 override と同型） |
| `fcitx5-sekka/src/sekka.cpp`（`getConfig`/`setConfig` 実装、`reloadConfig()`合流） | addon (C++) | CRUD（設定の読み書き） | 同ファイル `SekkaEngine::reloadConfig()`（237-240行）+ `reloadDictionaries()`（268-293行） | exact |
| `fcitx5-sekka/src/sekka.cpp`（`SekkaState::keyEvent` にトリガー判定を挿入） | addon (C++) | event-driven（キー入力） | 同ファイル `SekkaState::keyEvent()`（41-88行、既存の keysym/modifiers 計算＋`sekka_context_process_key_event`呼び出し） | exact |
| `fcitx5-sekka/src/sekka.cpp`（`openDictionaries()` の3分岐に通知を追加） | addon (C++) | event-driven（エラー通知） | 同ファイル `openDictionaries()` の既存 `switch(dictError)` ログ分岐（316-336行） | exact |
| `fcitx5-sekka/src/sekkaconfig.h`（`FuzzyThreshold` 削除） | config schema (C++) | CRUD | 同ファイル `FCITX_CONFIGURATION(SekkaConfig, ...)`（14-29行、他の`Option<>`フィールド） | exact |
| `fcitx5-sekka/src/sekkacandidatelist.cpp`（ラベル非数字化、`select()`実装） | component (C++, UI) | request-response（クリック確定） | 同ファイル `SekkaCandidateWord::select()`（17-20行、空実装）+ `loadCandidates()`のラベル生成（52-56行） | exact |
| `fcitx5-sekka/src/sekka.conf.in` / `sekka-addon.conf.in.in` / `CMakeLists.txt` / `src/CMakeLists.txt` | config (メタデータ) | config | fcitx5-skk 5.1.10 の配布物比較（`nix store` 上の `skk.conf`/`inputmethod/skk.conf`）＋自リポジトリの既存 `.conf.in` | role-match（外部パッケージの配布物が唯一の比較基準） |
| `libsekka/src/capi.rs`（`sekka_context_trigger()` 新設、旧2スタブ削除） | service (Rust FFI) | event-driven | 同ファイル `sekka_context_confirm_candidate()`（862-870行）+ `sekka_context_process_key_event()`のSelecting分岐（337-377行） | exact |
| `libsekka/src/fuzzy.rs`（変更なし、`FuzzySearchConfig.threshold`はそのまま残す） | model (Rust) | CRUD | 変更対象外。既存 `FuzzySearchConfig`（16-22行）を確認のみ | n/a（No Analog Found 扱いにはしない — 変更しないことが決定） |
| `e2e/conftest.py`（変更なし、`fcitx5_launcher`をそのまま利用） | fixture (pytest) | request-response | 変更対象外。既存 `fcitx5_launcher`（652-750行付近）をそのまま再利用 | n/a |
| `e2e/test_config_dictionary_path.py`（新設、FR-004） | test (e2e) | request-response（DBus RPC） | `e2e/test_dict_error_e2e.py`（`sekka_session_factory`起動＋`_assert_blocks_nothing`型の確認関数） + RESEARCH.md Code Examples の `GetConfig`/`SetConfig` 実測コード | role-match |
| `e2e/test_config_trigger_key.py`（新設、FR-007/D-109） | test (e2e) | event-driven（キー入力＋DBus RPC） | `e2e/test_key_operations.py`（キー入力→シグナル確認の型）+ RESEARCH.md `SetConfig`呼び出し例 | role-match |
| `e2e/test_addon_registration.py`（新設、FR-008） | test (e2e) | request-response（DBus RPC のみ、キー入力なし） | RESEARCH.md Code Examples の `AvailableInputMethods`/`GetAddonsV2` 実測 + `e2e/dbus_helpers.py`のDBusAddress組み立てパターン | role-match |
| `e2e/test_dict_error_notification.py`（新設、FR-009/D-105） | test (e2e) | pub-sub（フェイクD-Busサービス） | `e2e/test_dict_error_e2e.py`（辞書障害の起こし方＝存在しないパス・壊れたヘッダ）+ RESEARCH.md の `org.freedesktop.Notifications`偽装コード | role-match（辞書障害の起こし方は exact、フェイクdaemon部分はRESEARCH.mdのコード例が唯一の実装済み参考） |
| `e2e/test_startup_timing.py`（新設、SC-006/D-118/D-119） | test (e2e) | batch（計測） | `e2e/test_full_dict_latency.py`（`_rss_breakdown`ヘルパー、`_wait_for_fcitx5_name`を使う計測構造） | role-match |
| `e2e/test_candidate_ui.py`（新設、FR-006自動側） | test (e2e) | event-driven（DBusシグナル） | `e2e/dbus_helpers.py`の`drain_all`/`candidates_from_client_side_ui`/`match_rule_for`（既存シグナル待受ヘルパー）+ `e2e/test_full_dict_latency.py`のセッション利用パターン | exact（ヘルパーそのものを再利用） |
| `fcitx5-sekka/test/`配下（新設 ctest、`SekkaCandidateList::select()`単体） | test (ctest, C++) | request-response | `fcitx5-sekka/test/dict_error_test.cpp`（既存ctestケースの構造。RESEARCH.md `test_dict_error_e2e.py`のコメントが参照） | role-match |

## Pattern Assignments

### `fcitx5-sekka/src/sekka.h` / `sekka.cpp`（`getConfig()`/`setConfig()`、D-104）

**Analog:** 同ファイル既存の `reloadConfig()` override（`sekka.h:133`宣言、`sekka.cpp:237-240`実装）

**既存宣言パターン**（`fcitx5-sekka/src/sekka.h:132-137`）:
```cpp
    /// 設定を再読み込みする
    void reloadConfig() override;

    /// アドオンのデータを保存する（fcitx5の終了時・idle saveタイマー・
    /// 明示的な保存要求で呼ばれる）
    void save() override;
```
新設する2つの override はこの直後に同じ形で足す:
```cpp
    const Configuration *getConfig() const override { return &config_; }
    void setConfig(const RawConfig &config) override;
```

**既存 `reloadConfig()` 実装**（`fcitx5-sekka/src/sekka.cpp:237-240`）:
```cpp
void SekkaEngine::reloadConfig() {
    fcitx::readAsIni(config_, "conf/sekka.conf");
    reloadDictionaries();
}
```
`setConfig()` はこれに合流させる（RESEARCH.md Pattern 1 のコード例、`config_.load(config, true)` → `safeSaveAsIni(config_, "conf/sekka.conf")` → `reloadConfig()`）。辞書パス変更の「再起動なしの反映」は `reloadDictionaries()`（`sekka.cpp:268-293`、下記）にすでに配線済みであり、新規に書く必要はない。

**既存 `reloadDictionaries()` の D-15 規律**（`fcitx5-sekka/src/sekka.cpp:268-293`、抜粋）:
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
トリガーキー変更時の未確定入力の扱い（Claude's Discretion 項目）もこの `reset(true)` の規律に揃えるのが自然（CONTEXT.md Reusable Assets）。

**エラー処理方針:** このパスに try/catch は無い。fcitx5コアの `RawConfig`/`Configuration::load` はfcitx5側で例外を投げない設計（既存コードに例外処理が一つも無いことからも確認）。失敗時は既存の「ログにユーザーの入力を載せない」規律（`sekka.cpp:262-264`のコメント）をここにも適用し、パスと戻り値のみ `FCITX_WARN` に出す。

---

### `fcitx5-sekka/src/sekka.cpp` — `SekkaState::keyEvent` のトリガー判定（D-108/D-110）

**Analog:** 同関数自身（`fcitx5-sekka/src/sekka.cpp:41-88`）

**既存の全体構造**（そのまま維持し、判定を割り込ませる箇所を明示）:
```cpp
void SekkaState::keyEvent(KeyEvent &event) {
    if (!ctx_) { return; }
    if (event.isRelease()) { return; }
    auto key = event.key();
    if (key.isModifier()) { return; }

    uint32_t keysym = key.sym();
    uint32_t modifiers = 0;
    if (key.states().test(KeyState::Ctrl)) { modifiers |= 0x4; }
    if (key.states().test(KeyState::Alt)) { modifiers |= 0x8; }
    if (key.states().test(KeyState::Super)) { modifiers |= 0x40; }

    int consumed =
        sekka_context_process_key_event(ctx_, keysym, modifiers, 0);   // ← ここを分岐させる（RESEARCH Pattern 3）

    if (consumed) {
        event.filterAndAccept();
        checkAndCommit();
        updatePreedit();
        if (sekka_context_take_forward_key(ctx_)) {
            ic_.forwardKey(event.rawKey(), false);
        }
    }
}
```
`keysym`/`modifiers` 計算の直後、既存の `sekka_context_process_key_event` 呼び出しを次のように分岐させる（RESEARCH.md Pattern 3 のコード例）:
```cpp
int consumed;
if (key.checkKeyList(engine_->config().triggerKey.value())) {
    consumed = sekka_context_trigger(ctx_);
} else {
    consumed = sekka_context_process_key_event(ctx_, keysym, modifiers, 0);
}
```
`consumed` 以降の処理（`filterAndAccept()`/`checkAndCommit()`/`updatePreedit()`/forwardKey）は一切変えない。

---

### `libsekka/src/capi.rs` — `sekka_context_trigger()` 新設・旧2スタブ削除（D-110/D-112）

**Analog:** 同ファイル `sekka_context_confirm_candidate()`（862-870行）— 引数なし・状態変更のみで戻り値を持たない近縁の関数。ただし新設関数は `int`（`c_int`）を返す必要があるため、戻り値の組み立て方は `sekka_context_process_key_event()`（337-377行）の `Selecting` 分岐を参考にする。

**削除対象スタブ**（両方とも `capi.rs:944-957`付近、そのまま消す）:
```rust
/// 変換トリガーキーを設定する
#[no_mangle]
pub extern "C" fn sekka_context_set_trigger_key(
    _ctx: *mut SekkaContextFfi,
    _keysym: u32,
    _modifiers: u32,
) {
}

/// あいまい検索の閾値を設定する
#[no_mangle]
pub extern "C" fn sekka_context_set_fuzzy_threshold(_ctx: *mut SekkaContextFfi, _threshold: f64) {}
```

**analog: `sekka_context_confirm_candidate`（状態変更・NULLガード・catch_unwindの型）**:
```rust
pub unsafe extern "C" fn sekka_context_confirm_candidate(ctx: *mut SekkaContextFfi) {
    if ctx.is_null() {
        return;
    }
    let _ = catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &mut *ctx };
        ctx.ctx.finalize_staged();
    }));
}
```
`sekka_context_trigger()` はこの型（NULLガード＋`catch_unwind`）を踏襲しつつ、戻り値 `c_int`（consumed=1/0）を返す点は `sekka_context_process_key_event` の戻り値組み立て（`catch_unwind(...).unwrap_or(0)`、337-345行の冒頭ガード含む）を参照する:
```rust
if ctx.is_null() {
    return 0;
}
catch_unwind(std::panic::AssertUnwindSafe(|| {
    let ctx = unsafe { &mut *ctx };
    // 状態に応じた3分岐（変換／選び直し開始／次候補）はここに閉じる（D-110）
    ...
}))
.unwrap_or(0)
```
状態3分岐の内部実装（初期状態＝変換、確定表示状態＝選び直しに入る、選び直し中＝次候補）は `ctx.ctx.state()`（`ConversionState`）を見て振り分ける。`ConversionState::Selecting` の判定は既存 `sekka_context_select_candidate`（821-835行）の
```rust
if ctx.ctx.state() != ConversionState::Selecting {
    return;
}
```
と同じ import・同じ型（`crate::context::ConversionState`）を使う。

**エラー処理方針:** すべてのFFI関数と同じ規律 — NULLは静かにno-op、パニックは`catch_unwind`で握って伝播させない（ファイル冒頭コメント、`capi.rs:1-8`）。

---

### `fcitx5-sekka/src/sekkaconfig.h` — `FuzzyThreshold` 削除（D-112）

**Analog:** 同ファイル自身。他の3フィールドの記法をそのまま維持し、`fuzzyThreshold` の1行だけを消す。

```cpp
FCITX_CONFIGURATION(
    SekkaConfig,
    fcitx::Option<std::string> dictionaryPath{
        this, "DictionaryPath", "辞書パス",
        "/usr/share/fcitx5/sekka/master-dict.db"};
    fcitx::Option<std::string> userDictionaryPath{
        this, "UserDictionaryPath", "ユーザー辞書パス", ""};
    fcitx::Option<fcitx::KeyList> triggerKey{
        this, "TriggerKey", "変換キー",
        {fcitx::Key("Control+j")}};
    // ↓ この行を削除（D-112）
    fcitx::Option<int> fuzzyThreshold{
        this, "FuzzyThreshold", "あいまい検索閾値", 80};);
```
`libsekka/src/fuzzy.rs:16-22` の `FuzzySearchConfig.threshold`（実在フィールド、テストが0.7を注入）は**変更しない**。UI経路（`SekkaConfig`）とRust内部の口（`FuzzySearchConfig`）は別物であることをそのまま維持する。

---

### `fcitx5-sekka/src/sekkacandidatelist.cpp` — ラベル非数字化・`select()`実装（D-115/D-116）

**Analog:** 同ファイル自身。

**ラベル生成の現状**（52-56行、変更対象）:
```cpp
    // ラベルを生成する（1-9, 0）
    for (int i = 0; i < count; ++i) {
        int labelNum = (i + 1) % 10;
        labels_.emplace_back(Text(std::to_string(labelNum) + ". "));
    }
```
非数字/空ラベルへの変更方針（具体はClaude's Discretion）は、`Text(...)` の中身だけを変える最小差分で足りる。ループ構造・`labels_`への積み方は変えない。

**`select()`の現状**（17-20行、空実装）:
```cpp
void SekkaCandidateList::SekkaCandidateWord::select(
    InputContext * /*ic*/) const {
    // 候補選択はSekkaStateのkeyEventで処理する
}
```
D-116の実装は C ABI の `sekka_context_select_candidate` + `sekka_context_confirm_candidate` を呼ぶ形（`fcitx5-sekka/src/sekka.h:48-49`で前方宣言済み）。呼び出し後の確定出力・プリエディット更新は `SekkaState::keyEvent` が `consumed` 後に行う処理（`checkAndCommit()`/`updatePreedit()`、`sekka.cpp:76-87`）と同じ2手順をここでも呼ぶ必要がある。`select()` は `const` メンバのため、この2手順を呼べる `SekkaState`（または `SekkaCandidateList` が保持する `SekkaEngine`/`InputContext` 経由の非constな手続き）への参照を新たに持たせる設計判断が必要（`SekkaCandidateWord`/`SekkaCandidateList`のコンストラクタ引数を見て、既存の`ctx_`（`SekkaContextFfi*`）に加えて`InputContext`側の更新経路を通す形になる）。

---

### `fcitx5-sekka/src/sekka.conf.in` / `sekka-addon.conf.in.in` / `CMakeLists.txt`（D-107）

**Analog:** fcitx5-skk 5.1.10 の配布物（`nix store` 上、RESEARCH.md Sourcesで実読み確認済み）

**現状**（`sekka.conf.in`、`Configurable=True`が無い）:
```ini
[InputMethod]
Name=Sekka
Icon=fcitx-sekka
Label=石
LangCode=ja
Addon=sekka
```
D-107①（`Configurable=True`追加）・④（`Icon=`行削除）を適用した形:
```ini
[InputMethod]
Name=Sekka
Label=石
LangCode=ja
Addon=sekka
Configurable=True
```

**現状**（`sekka-addon.conf.in.in`、すでに`Configurable=True`あり、`[Addon/Dependencies]`が無い）:
```ini
[Addon]
Name=Sekka
Category=InputMethod
Version=@PROJECT_VERSION@
Library=sekka
Type=SharedLibrary
OnDemand=True
Configurable=True
```
D-107②（`[Addon/Dependencies]`追加）を適用した形（fcitx5-skk 5.1.10の`skk.conf`にある `0=core:5.1.13` と同じ書式。実際のバージョン番号値は plan-phase / 実装側が実機の core バージョンで確認すること）:
```ini
[Addon/Dependencies]
0=core
```

**D-107③（`dictionary_list.in` の削除）** — `fcitx5-sekka/CMakeLists.txt` の以下のブロックをまるごと削除する:
```cmake
install(FILES data/dictionary_list.in
    DESTINATION "${FCITX_INSTALL_PKGDATADIR}/sekka"
    RENAME dictionary_list)
```
`fcitx5-sekka/data/dictionary_list.in` ファイル自体も削除する。

---

### `e2e/test_config_dictionary_path.py`（新設、FR-004）

**Analog:** `e2e/test_dict_error_e2e.py`（セッション起動と確認関数の型）+ RESEARCH.md Code Examples（`GetConfig`/`SetConfig`の実際の呼び出し）

**セッション起動と確認の型**（`e2e/test_dict_error_e2e.py:74-86`から抜粋、`sekka_session_factory`フィクスチャの使い方）:
```python
@pytest.mark.e2e
def test_マスター辞書が見つからなくても入力と確定が平常どおり動く(
    sekka_session_factory, tmp_path: Path
):
    missing_path = tmp_path / "does-not-exist.db"
    assert not missing_path.exists()

    session = sekka_session_factory(dict_path=missing_path)
    _assert_blocks_nothing(session)
```

**`GetConfig`/`SetConfig`の実測ワイヤ形状**（RESEARCH.md Code Examples、jeepney 0.9.0）:
```python
from jeepney import DBusAddress, new_method_call
from jeepney.wrappers import unwrap_msg

controller = DBusAddress(
    "/controller", bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.Controller1",
)
reply = conn.send_and_get_reply(
    new_method_call(controller, "GetConfig", "s", ("fcitx://config/addon/sekka",)),
    timeout=5,
)
value, desc = unwrap_msg(reply)

conn.send_and_get_reply(
    new_method_call(
        controller, "SetConfig", "sv",
        ("fcitx://config/addon/sekka", ("a{sv}", {
            "DictionaryPath": ("s", "/path/to/new-dict.db"),
        })),
    ),
    timeout=5,
)
```
**重要（Pitfall 1）:** `RawConfig`のDBusワイヤ値は**すべて文字列**（`Boolean`/`Integer`/`KeyList`も`("s", "...")`）。`isinstance(value, bool)`のようなアサートを書かない。期待値も文字列で書く。
合否判定は「ファイルが書かれた」で止めず、`SetConfig`後に`send_text`/`process_key`で実際に変換して新しい辞書パスの語が引けることまで確認する（D-106）。

---

### `e2e/test_config_trigger_key.py`（新設、FR-007/D-109）

**Analog:** `e2e/test_key_operations.py`（キー送信→シグナル確認の既存の型）+ RESEARCH.md `SetConfig`のKeyList形状

**`SetConfig`でのKeyList指定**（RESEARCH.md Code Examples）:
```python
new_method_call(
    controller, "SetConfig", "sv",
    ("fcitx://config/addon/sekka", ("a{sv}", {
        "TriggerKey": ("a{sv}", {"0": ("s", "Control+space")}),
    })),
)
```
`SetConfig`後、①新トリガー（例 Ctrl-Space）で変換できる ②旧Ctrl-Jでは変換しない ③選び直し中の「次候補」も新トリガーに追従する（D-109）、の3点を`process_key`/`drain_all`で確認する。キー送信・シグナル確認のヘルパーは`e2e/dbus_helpers.py`の`process_key`/`drain_all`/`KEYSYM`/`CONTROL`をそのまま使う（下記 Shared Patterns参照）。

---

### `e2e/test_addon_registration.py`（新設、FR-008）

**Analog:** RESEARCH.md Code Examplesの`AvailableInputMethods`/`GetAddonsV2`実測 + `e2e/dbus_helpers.py`のDBusAddress組み立て（`IM_ADDR`と同じ形でControllerアドレスを作る）

```python
controller = DBusAddress(
    "/controller", bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.Controller1",
)
reply = conn.send_and_get_reply(new_method_call(controller, "AvailableInputMethods"), timeout=5)
methods = unwrap_msg(reply)[0]
sekka_row = next(m for m in methods if m[0] == "sekka")
assert sekka_row[6] is True  # AvailableInputMethods: a(ssssssb) の末尾bがConfigurable（Pitfall 3）

reply = conn.send_and_get_reply(new_method_call(controller, "GetAddonsV2"), timeout=5)
addons = unwrap_msg(reply)[0]
sekka_addon = next(a for a in addons if a[0] == "sekka")
assert sekka_addon[7] or sekka_addon[8]  # 末尾2つのas、どちらかに依存文字列が現れる（Pitfall 4）
```
**注意:** `GetAddonsV2`の`bbb`/`as`/`as`各フィールドの意味は未確定（RESEARCH.md Assumptions A1）。実装後に既知の比較対象（`keyboard`など）と並べて実測し、意味を確定させてからアサートを書くこと。

---

### `e2e/test_dict_error_notification.py`（新設、FR-009/D-105）

**Analog:** `e2e/test_dict_error_e2e.py`（辞書障害の起こし方）+ RESEARCH.md `org.freedesktop.Notifications`偽装コード（唯一の動作実証済み参考）

**辞書障害の起こし方**（`e2e/test_dict_error_e2e.py:82-86`、`101-106`とそのまま同じ手法を使う）:
```python
missing_path = tmp_path / "does-not-exist.db"
session = sekka_session_factory(dict_path=missing_path)
# または
corrupt_path = tmp_path / "corrupt.db"
corrupt_path.write_bytes(b"\xaa" * 64)
corrupt_path.chmod(0o444)
session = sekka_session_factory(dict_path=corrupt_path)
```
**フェイク通知デーモン**（RESEARCH.md Code Examples、動作実証済み。Pitfall 5に注意）:
```python
from jeepney import new_method_call, new_method_return, MessageType
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import open_dbus_connection, Proxy

server_conn = open_dbus_connection(bus=address)
res = Proxy(message_bus, server_conn, timeout=3).RequestName(
    "org.freedesktop.Notifications"
)
assert res == (1,)  # 1 = 名前を奪取できた

msg = server_conn.receive(timeout=5)
assert msg.header.message_type == MessageType.method_call
assert msg.header.fields[3] == "Notify"

reply = new_method_return(msg, "u", (42,))
server_conn.send_message(reply)
```
**Pitfall 5に対する対策（重要）:** 上記の素朴な`receive()`は他のバス活動（`NameAcquired`等）と混ざり得る。`e2e/dbus_helpers.py`が確立している`conn.filter(match_rule)` + 受信待ちパターン（`drain_until`と同じ設計思想）をここにも適用し、`Notify`を確実に待つラッパーを書くか、`match_rule_for`型のフィルタを組み合わせる。
このフィクスチャは`fcitx5_launcher`の`extra_args`（`--enable`に`notifications`アドオンを追加する形、`e2e/conftest.py`の`fcitx5_launcher`docstringに使い方の説明あり）と組み合わせる必要がある。

---

### `e2e/test_startup_timing.py`（新設、SC-006/D-118/D-119）

**Analog:** `e2e/test_full_dict_latency.py`（`_rss_breakdown`ヘルパーと`_wait_for_fcitx5_name`を使う計測構造）

**`_rss_breakdown`（そのまま再利用、記録専用でassertなし）** は `e2e/test_full_dict_latency.py:122`に定義済み。`session.proc.pid`を渡して呼ぶだけでよい（同ファイル213行の使用例）。

**起動待ち計測の型:** `_wait_for_fcitx5_name(bus_address, timeout)`（`e2e/conftest.py:219`）が`org.fcitx.Fcitx5`名の出現を待つ既存関数。D-118①（sekka有無での起動時間差）は、`fcitx5_launcher`の`extra_args`/`--enable`を切り替えた2条件でこの待ち時間を計測し差分を取る形になる。D-118②（初回アクティベート時間）は`test_full_dict_latency.py`のD-85該当テスト（「最初の1回のCtrl-J遅延」）と同じ発想で、初回の辞書アクセス（`process_key`でCtrl-Jを1回打つ）にかかる時間を測る。
D-119: 絶対値ではなく**差**で判定する。具体的な許容差はプラン側が実測を見てから置く（決定済み事項）。

---

### `e2e/test_candidate_ui.py`（新設、FR-006自動側）

**Analog:** `e2e/dbus_helpers.py`のシグナル待受ヘルパー群（そのまま再利用、新しい待受方式を作らない）

```python
from dbus_helpers import (
    CAPS_FOR_E2E,
    drain_all,
    candidates_from_client_side_ui,
    match_rule_for,
    process_key,
    send_text,
    KEYSYM,
    CONTROL,
)

# InputContext1の全シグナル型を1つのキューで拾う（既存パターン）
rule = match_rule_for(ic_path)
```
`UpdateFormattedPreedit`/`UpdateClientSideUI`の到着確認は`drain_all`（`e2e/dbus_helpers.py:139-167`）、候補列の取り出しは`candidates_from_client_side_ui`（同ファイル189-200行）をそのまま使う。**新しいDBus通信方式を自作しない**（RESEARCH.mdのフェーズ固有ノートが明記する「D-Bus と話す唯一の経路」）。
CandidateLayoutHintが`Vertical`固定であること（`sekkacandidatelist.cpp:102-104`）はUpdateClientSideUIのボディの`layoutHint`フィールド（`candidates_from_client_side_ui`のボディ型コメント参照）で確認できる。

---

### `fcitx5-sekka/test/`（新設ctest、`SekkaCandidateList::select()`単体、D-116）

**Analog:** `fcitx5-sekka/test/dict_error_test.cpp`（既存ctestケースのCMake登録・構造。ファイル自体は本セッションで直接読んでいないため、`add_test`の登録方法は既存`test/CMakeLists.txt`のパターンをそのまま踏襲すること）

## Shared Patterns

### 「失敗は入力を止めない」規律
**Source:** `fcitx5-sekka/src/sekka.cpp:255-266`（`save()`のD-102コメント）、`sekka.cpp:316-336`（`openDictionaries()`の3分岐ログ）
**Apply to:** `setConfig()`の保存失敗、通知アドオン呼び出しの失敗（D-105が明記する「通知の失敗が入力を止めてはならない」）
```cpp
int rc = sekka_dictionary_save(userDict_);
if (rc != 0) {
    FCITX_WARN() << "ユーザー辞書の保存に失敗しました: " << userDictPath_
                 << " (code=" << rc << ")";
}
```
戻り値は捨てるか警告ログに出すだけで、コミット・変換・プリエディットのいずれもブロックしない。

### 「ログにユーザーの入力を載せない」規律
**Source:** `fcitx5-sekka/src/sekka.cpp:262-264`, `199-201`のコメント
**Apply to:** 新設する通知の文面（D-105）、`getConfig()`/`setConfig()`関連の警告ログ。読み・語・候補列は出さず、パスと戻り値だけを出す。

### C ABIの手書きヘッダは自動同期されない
**Source:** `fcitx5-sekka/src/sekka.h:16-20`のコメント
**Apply to:** `libsekka/src/capi.rs`でC ABIを変える（`sekka_context_trigger()`追加、旧2スタブ削除）たびに、`fcitx5-sekka/src/sekka.h`の`extern "C"`ブロック（21-71行）を必ず手で同期する。cbindgen生成ヘッダはC++側が参照しない。

### E2Eのキー送信・シグナル待受は`e2e/dbus_helpers.py`に一本化
**Source:** `e2e/dbus_helpers.py`全体（`process_key`/`send_text`/`drain_until`/`drain_all`/`assert_no_signal`/`measure_ctrl_j_latency`/`match_rule_for`）
**Apply to:** Wave 0の新設6ファイルすべて。新しいDBus通信方式・新しいシグナル待受ループを自作しない。フェイク通知デーモン（D-105）だけは既存ヘルパーに無い新規のパターンだが、その受信待ちにもPitfall 5対策として同じ「フィルタ＋タイムアウト付き受信」の設計思想を適用する。

### `fcitx5_launcher`共通フィクスチャの再利用
**Source:** `e2e/conftest.py`の`fcitx5_launcher`（652-750行付近）、`sekka_addon_fresh`鮮度検査、`assert_isolation_invariants`
**Apply to:** すべての新設e2eファイル。`extra_args`/`--enable`を差し替えるだけでclassicui/notificationsアドオンを追加できる（CONTEXT.md Reusable Assets）。鮮度検査・隔離不変条件の検査は`fcitx5_launcher`1箇所に既に集約されているため、これを迂回する独自起動ロジックを書かない。

## No Analog Found

なし。すべての変更対象ファイルについて、同ファイル内の既存パターンまたは同リポジトリ内の直近analogが見つかった。外部配布物比較（fcitx5-skk 5.1.10）が唯一の比較基準となる`.conf`系のみ「role-match」止まり。

## Metadata

**Analog search scope:** `fcitx5-sekka/src/`（全ファイル）、`libsekka/src/capi.rs`・`fuzzy.rs`、`e2e/*.py`（全13ファイル + `conftest.py`/`dbus_helpers.py`）、`.planning/codebase/CONCERNS.md`、`/nix/store/*/fcitx5-skk-5.1.10/`（配布物比較、RESEARCH.md経由）
**Files scanned:** 約20（リポジトリ内） + RESEARCH.mdが実機/nix storeで確認した外部ソース
**Pattern extraction date:** 2026-09-26
