# Phase 16: リアルタイムガイド - Pattern Map

**Mapped:** 2026-10-11
**Files analyzed:** 10（変更 4、新規 6。UAT 記録を含む）
**Analogs found:** 10 / 10（実装 4 本は「同じファイル内の既存の並び」が最良の手本。テスト・UAT は既存の同種ファイルが手本）

このフェーズは新しい仕組みを 1 つだけ足す。libsekka に「最後のトリガーキーから 30 秒」の期限と第 1 候補の取り出し口を足し、C++ が auxUp に `[第1候補]` を出して fcitx5 の 1 回きり time event で 30 秒の時点に打鍵なしで消す。差分の実測結果（cargo/ctest/pytest の 3 層ゲート、実時間 30.0 秒の消去）は `16-RESEARCH.md` の Pattern 1〜4 に既にあるので、ここでは再掲を最小にし、**実在する手本の行番号と抜粋**を示す。

行番号は 2026-10-11 時点（HEAD `d3f9844`）で、Phase 16 の実装前の値。以下のパスはすべて `git ls-files` で追跡を確認済み（新規ファイルは予定パスで、mirror パスなし）。

covered_files の境界（ROADMAP 方針）: 入れるのは `libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.cpp`・`fcitx5-sekka/src/sekka.h` と新規テスト・UAT・PLAN／SUMMARY。`romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`e2e/conftest.py`・`e2e/dbus_helpers.py` は触らない。`e2e/test_full_dict_latency.py` は無変更（回帰ガードとして走らせるだけ。触るなら covered_files に入れる）。

## File Classification

| 新規/変更ファイル | Role | Data Flow | 最も近い Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/context.rs`（`guide_deadline`・`extend/stop/remaining/guide_text(_at)`・`build_candidate_list_for`・`reset` で消去・`#[cfg(test)]`） | service（入力状態機械） | transform | 自身の `registration_prompt`（:968）・`REGISTRATION_LABEL`（:328）・`reset`（:644）・`build_candidate_list`（:1326） | exact |
| `libsekka/src/capi.rs`（`sekka_context_get_guide`・`sekka_context_guide_remaining_ms`・trigger 先頭と process_key_event 入口のフック） | controller（C ABI） | request-response（文字列を返す） | 自身の `sekka_context_get_registration_prompt`（:1390）・`sekka_context_trigger`（:1490）・`sekka_context_process_key_event`（:700） | exact |
| `fcitx5-sekka/src/sekka.cpp`（`updatePreedit` の auxUp・`syncGuideTimer`・`keyEvent` 末尾・`reset`・デストラクタ） | provider（fcitx5 UI 殻） | event-driven（time event） | 自身の `updateRegistrationPanel`（:272-）・`reset`（:186）・`~SekkaState`（:67） | role-match（time event は前例なし） |
| `fcitx5-sekka/src/sekka.h`（手書き C ABI の前方宣言 2 本、`SekkaState` のメンバー） | config（手書きヘッダ） | — | 自身の `sekka_context_get_registration_prompt` 宣言（:71）・`SekkaState` private（:114-） | exact |
| `libsekka/tests/realtime_guide.rs`（新規） | test | event-driven（C ABI 経由のキー列） | `libsekka/tests/slash_separator.rs` | exact |
| `fcitx5-sekka/test/guide_test.cpp`（新規）＋ `fcitx5-sekka/test/CMakeLists.txt`（1 行追加） | test | request-response（C ABI 契約） | `fcitx5-sekka/test/registration_test.cpp` | exact |
| `e2e/test_realtime_guide.py`（新規） | test | request-response（隔離 DBus、実時間待ち） | `e2e/test_word_registration.py`（auxUp の body[2]）＋ `e2e/test_slash_separator.py`（辞書フィクスチャ） | exact |
| GUIDE-05 の遅延計測（`test_realtime_guide.py` 内に置く。`test_full_dict_latency.py` は無変更） | test | request-response（計測） | `e2e/test_full_dict_latency.py` | role-match |
| `.planning/phases/16-realtime-guide/16-UAT.md`（新規） | docs（目視 UAT 記録） | — | `.planning/milestones/v1.4-phases/12-mru/12-UAT.md` | exact |
| README（日英、任意） | docs | — | 既存の README（Phase 16 で 1 回だけ、Phase 15 の `/` もまとめる） | 任意 |

## Pattern Assignments

### `libsekka/src/context.rs`（service, transform）

**Analog:** 自身の `registration_prompt`（:968）と `reset`（:644）、`build_candidate_list`（:1326）

**文字列を組んで `Option<String>` で返す前例**（:960-979。ガイドの `[ ]` 整形も libsekka 側で同じ形にする。ラベルは定数 `REGISTRATION_LABEL`（:328）。ガイドは `GUIDE_WINDOW` 定数を同じ並びに置く）:
```rust
    pub fn registration_prompt(&self) -> Option<String> {
        let session = self.registration.as_ref()?;
        let mut prompt = String::new();
        let mut current = session.inner.registration.as_ref();
        while let Some(inner_session) = current {
            prompt.push_str(&inner_session.reading);
            prompt.push(' ');
            current = inner_session.inner.registration.as_ref();
        }
        prompt.push_str(REGISTRATION_LABEL);
        Some(prompt)
    }
```

**`reset` の末尾に期限消去を足す**（:644-657。`self.registration = None;` の次に `self.guide_deadline = None;`。D-231 の IM 切替・フォーカス喪失・明示リセットが 1 か所で止まる）:
```rust
    pub fn reset(&mut self) {
        self.romaji_buffer.clear();
        ...
        self.last_commit = None;
        self.registration = None;
    }
```

**`build_candidate_list` の引数化**（:1326。`build_candidate_list_for(&self, romaji: &str)` に本体を移し、旧関数は `self.build_candidate_list_for(&self.romaji_buffer)` の薄い包みで残す。`convert_and_stage`（:1210）は無変更。`build_symbol_candidates` も `romaji` 引数を受ける形に）。ガイドの本体・時計の口（`*_at(now: Instant)`）・境目の値は `16-RESEARCH.md` Pattern 1・2 の実測済みコードをそのまま使う。

**単体テスト**（`#[cfg(test)]` は :1743 から。`reset_clears_all_state`（:2008）と `reset_invalidates_the_last_commit`（:2391）の並びに、`guide_*` を足す。29.999 秒／30.000 秒／延長／`stop_guide`／`reset` を `Instant` の加算で固定する）。

---

### `libsekka/src/capi.rs`（controller, request-response）

**Analog:** `sekka_context_get_registration_prompt`（:1390）、`sekka_context_trigger`（:1490）、`sekka_context_process_key_event`（:700）

**インポート**（:14-24）。`use std::time::Instant;` を 1 行足す:
```rust
use std::ffi::{CStr, CString};
use std::os::raw::{c_char, c_int};
use std::panic::catch_unwind;
use std::ptr;
```

**文字列 C ABI の形**（:1390-1405。`sekka_free_string` で解放、空は NULL でなく空文字列、NULL ctx は NULL）。`sekka_context_get_guide` はこの形をそのまま写す:
```rust
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_registration_prompt(
    ctx: *mut SekkaContextFfi,
) -> *mut c_char {
    if ctx.is_null() {
        return ptr::null_mut();
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        let prompt = ctx.ctx.registration_prompt().unwrap_or_default();
        match CString::new(prompt) {
            Ok(cstr) => cstr.into_raw(),
            Err(_) => ptr::null_mut(),
        }
    }))
    .unwrap_or(ptr::null_mut())
}
```
`sekka_context_guide_remaining_ms` は整数を返す版（NULL は 0、`catch_unwind(...).unwrap_or(0)`。`sekka_context_trigger` の `-> c_int` と同じ書き方）。

**トリガーのフック位置**（:1490-1510。`ctx.forward_key = false;` の直後、`if ctx.ctx.is_registering()` より前に `ctx.ctx.extend_guide();`。D-230 で登録中・素通し(0)でも必ず通る）:
```rust
        let ctx = unsafe { &mut *ctx };
        ctx.forward_key = false;

        // Phase 10: while registering, the trigger is just an ordinary key ...
        if ctx.ctx.is_registering() {
```

**Ctrl-G のフック位置**（:700-724。`is_modifier_keysym` の早期 return の直後、登録中の分岐より前。`ctrl_letter`（:30）が既存。キー自体の扱いは変えない）:
```rust
        ctx.forward_key = false;
        if is_modifier_keysym(keysym) {
            return 0;
        }
        // ここに: Ctrl(+Alt/Super なし)+G なら ctx.ctx.stop_guide();
```

---

### `fcitx5-sekka/src/sekka.cpp`（provider, event-driven）

**Analog:** 自身の `updateRegistrationPanel`（:272-）、`reset`（:186-215）、`~SekkaState`（:67-72）、`keyEvent` の末尾（:155-184）

**C ABI 文字列の取り出しと解放**（:289-293。ガイドも同じ書き方。入力内容はログに出さない D-102/D-105）:
```cpp
    char *promptStr = sekka_context_get_registration_prompt(ctx_);
    std::string prompt(promptStr ? promptStr : "");
    if (promptStr) {
        sekka_free_string(promptStr);
    }
```

**auxUp の組み方**（:306-308。`Text` に append して `setAuxUp`）:
```cpp
        Text auxUpText;
        auxUpText.append(prompt);
        ic_.inputPanel().setAuxUp(auxUpText);
```
ただしガイドは `Preedit` capability の有無で分けない（`16-RESEARCH.md` Pitfall 6、実測済み）。`updateRegistrationPanel` の capability 分岐（:301 以降）は参考に留める。

**`updatePreedit` の差し込み位置**（:217-253）。登録中の早期 return（:224-227）の中に `guideShown_ = false;` を足し、登録中でない側は `inputPanel.reset()`（:232）の**後**、`attachCandidateList()`（:248）の後・`ic_.updatePreedit()`（:250）の前に auxUp を足す（reset が auxUp を消すため）:
```cpp
    if (sekka_context_is_registering(ctx_)) {
        updateRegistrationPanel();
        return;
    }
```

**`reset` と デストラクタ**: `sekka_context_reset(ctx_);`（:210）の後に `guideShown_ = false; syncGuideTimer();`。`~SekkaState()`（:67）の先頭に `guideTimer_.reset();`（タイマーのコールバックが `this` を捕まえるため、解放前に必ず取り消す）。

**`keyEvent` の末尾**: `if (consumed) { ... }`（:155-183）の閉じ括弧の**外**に `syncGuideTimer();`（消費の有無に依らず D-230）。

**time event（前例なし）**: `syncGuideTimer` の全体は `16-RESEARCH.md` Pattern 4 の実測済みコードを使う。注意点 3 つ: `accuracy` は 1（µs）、コールバックは `true` を返す、`setTime` + `setOneShot` で組み直す。

---

### `fcitx5-sekka/src/sekka.h`（config, 手書きヘッダ）

**Analog:** 自身の C ABI 前方宣言（:71-74）と `SekkaState`（:99-）

**宣言の並び**（:71-74。`sekka_context_get_guide` は `char *` を返し `sekka_free_string` で解放、`sekka_context_guide_remaining_ms` は `int`）:
```cpp
char *sekka_context_get_registration_prompt(SekkaContextFfi *ctx);
...
void sekka_free_string(char *str);
```
`SekkaState` の private（:114-）に `void syncGuideTimer();`・`bool guideShown_ = false;`・`std::unique_ptr<EventSourceTime> guideTimer_;` を足し、include に `<fcitx-utils/event.h>` と `<memory>` を足す（:9-10 の `<string>`/`<vector>` の並び、:20 付近の fcitx include の並び）。cbindgen の生成ヘッダは参照されず自動同期されないので、手で直す（:30-35 のコメント参照）。

---

### `libsekka/tests/realtime_guide.rs`（test, event-driven）

**Analog:** `libsekka/tests/slash_separator.rs`

**ヘッダとインポート**（:1-24。SPDX 3 行、`//!` の説明、C ABI だけを使う方針、covered_files の理由）:
```rust
use std::collections::BTreeMap;
use std::ffi::{CStr, CString};

use sekka::capi::*;
use sekka::dictionary::dict_format;
use sekka::dictionary::DictEntry;

const MOD_CTRL: u32 = 0x4;
const MOD_ALT: u32 = 0x8;
```

**辞書の組み立て**（`Session::new`、:43-70。`tempfile::tempdir`、`write_dict`、`sekka_file_dict_new`、`sekka_context_set_dictionaries`）。`Session` 構造体（ctx・dict・`_dir`・app・commits・forwarded）と `press` をそのまま使い、`sekka_context_get_guide`（`sekka_free_string` で解放）と `sekka_context_guide_remaining_ms` を読む補助を足す。時刻は `Instant` を渡せない C ABI なので、境目（29.999／30.000 秒）は `context.rs` の `#[cfg(test)]` で固定し、本ファイルは「Ctrl-J 前は空」「Ctrl-J 後に `[日本語]`」「Ctrl-G／リセットで空」「登録中は空」「`/` 保留中は後ろだけ」「残りミリ秒が 0 超 30000 以下」を固定する。

---

### `fcitx5-sekka/test/guide_test.cpp` ＋ `fcitx5-sekka/test/CMakeLists.txt`（test, request-response）

**Analog:** `fcitx5-sekka/test/registration_test.cpp`

**ヘッダと include**（:1-22。`sekka.h` を直接 include して手書きヘッダのずれをビルドエラーで拾う。`sekka.cpp` 自体はリンクしない）:
```cpp
#include "sekka.h"

#include <gtest/gtest.h>

#include <string>
```

**NULL 安全の最小テスト**（:25-29 の形）:
```cpp
TEST(SekkaRegistrationTest, NewFunctionsAreNullSafe) {
    EXPECT_EQ(sekka_context_is_registering(nullptr), 0);
    EXPECT_EQ(sekka_context_get_registration_reading(nullptr), nullptr);
}
```
ガイド版は `sekka_context_get_guide(nullptr) == nullptr`、`sekka_context_guide_remaining_ms(nullptr) == 0`、さらに `sekka_context_new()` から Ctrl-J → `nihongo` 相当の打鍵で `[` で始まり `]` で終わる文字列、起動直後は空文字列、を固定する。

**CMake 登録**（`fcitx5-sekka/test/CMakeLists.txt:3-13`）。`sekka_test` の source 列に `guide_test.cpp` を 1 行足す（`registration_test.cpp` の次）:
```cmake
add_executable(sekka_test
    main.cpp
    ...
    registration_test.cpp
    sekkadictpath_test.cpp
    config_test.cpp
```

---

### `e2e/test_realtime_guide.py`（test, request-response）

**Analog:** `e2e/test_word_registration.py`（auxUp の読み方）、`e2e/test_slash_separator.py`（フィクスチャ・FocusOut）

**auxUp を `UpdateClientSideUI` の body[2] で読むヘルパー**（`test_word_registration.py:69-93`。そのまま新規ファイルに書き写す。`conftest.py` と `dbus_helpers.py` は触らない）:
```python
def _テキスト(segments) -> str:
    return "".join(text for text, _flag in segments)

def _panel(step):
    signals = step.get("UpdateClientSideUI")
    if not signals:
        return None
    sig = signals[-1]
    body = sig.body
    candidates, _selected = candidates_from_client_side_ui(sig)
    return (_テキスト(body[0]), _テキスト(body[2]), candidates)
```

**打鍵ヘルパー**（`test_word_registration.py:96-122`。`_打つ`・`_文字列を打つ`・`_メソッドを呼ぶ` の 3 本をそのまま）。

**インポートと辞書フィクスチャ**（`test_slash_separator.py:20-56`）:
```python
from conftest import convert_skk_dictionary
from dbus_helpers import (
    CAPS_FOR_E2E, CONTROL, KEYSYM, drain_all, process_key, send_text,
)

_DICT_SKK = """;; Phase 16 のリアルタイムガイド E2E 専用。
にほんご /日本語/
"""

@pytest.fixture(scope="module")
def guide_dict_db(sekka_dict_tool, tmp_path_factory):
```
FocusOut／Reset を送るテストは `_CAP_CLIENT_UNFOCUS_COMMIT = 1 << 5`（`test_slash_separator.py:37`）を立てる（`test_word_registration.py` と同じ）。

**テストの書き方**: `@pytest.mark.e2e`、日本語の関数名、docstring に打鍵列と決定番号（`test_slash_separator.py:127-139`）。D-229 の 31 秒待ちは 1 本だけ（`time.sleep` 後に打鍵なしで届く `UpdateClientSideUI` の body[2] が空であることを `drain_all` で読む）。それ以外（D-230〜D-232 の各行）は 30 秒の期間内で速く確かめる。

**GUIDE-05 の遅延計測**: `test_full_dict_latency.py` の語・予算・形式を写す（下記）。「ガイド無し／有り」の対で打鍵ごとの往復を測って記録するテストは、本ファイル内に置く（既存ファイルは無変更）。

---

### GUIDE-05 の遅延計測（`test_realtime_guide.py` 内）

**Analog:** `e2e/test_full_dict_latency.py`

**インポートと予算**（:46-64）:
```python
import statistics
import pytest
from dbus_helpers import KEYSYM, drain_all, measure_ctrl_j_latency, process_key, send_text

TOTAL_ROUNDS = 23
WARMUP_ROUNDS = 3
LATENCY_BUDGET_MS = 100.0
```
`measure_ctrl_j_latency` は区間を作り直さず再利用する（Phase 2 の測定値と比較可能にする）。フル辞書のフィクスチャは `fulldict_db`（conftest）を使い、閾値は語ごとに変えない（D-86）。assert は中央値・最大値とも `LATENCY_BUDGET_MS` 未満。

---

### `.planning/phases/16-realtime-guide/16-UAT.md`（docs）

**Analog:** `.planning/milestones/v1.4-phases/12-mru/12-UAT.md`

**フロントマター**（:1-7。先頭に `status:` が必須）:
```markdown
---
status: complete
phase: 12-mru
source: [12-VERIFICATION.md, 12-06-PLAN.md]
started: 2026-10-03T00:21:56+09:00
updated: 2026-10-03T16:52:45+09:00
---
```
Phase 16 では `status: pending`（実施前）→ `complete`／`SKIPPED` と書き換える形にする。章立ては「目的」「安全規則」（Phase 9 の `uat/README.md` に従い、隔離ディレクトリだけ `/tmp/sekka-uat-p16`。`dbus-run-session` は使わない、実 HOME に書かない）、確認項目（`[日本語]` の見え方、30 秒で消えること、Ctrl-G／フォーカス喪失で消えること、登録中は登録のプロンプトのままであること）、判定。隔離 DBus の E2E が緑であることを見え方の根拠にしない、と書く。

## Shared Patterns

### C ABI の文字列の所有権（D-102/D-105）
**Source:** `libsekka/src/capi.rs:1390-1405`、`fcitx5-sekka/src/sekka.cpp:289-293`
**Apply to:** `sekka_context_get_guide` と C++ 側の受け取り、`guide_test.cpp`
Rust は `CString::into_raw`、C++ は `std::string` に写して `sekka_free_string`。NULL ctx は NULL、空は空文字列。入力内容（ローマ字・候補・ガイド）は一切ログに出さない。

### 手書きヘッダの同期
**Source:** `fcitx5-sekka/src/sekka.h:30-35`
**Apply to:** `capi.rs` に足す 2 関数
cbindgen の生成ヘッダは参照されず自動同期されない。`sekka.h` を手で直し、`guide_test.cpp` が `sekka.h` を直接 include してずれをビルドエラーで拾う。

### テストの置き場（covered_files の境界）
**Source:** `libsekka/tests/slash_separator.rs:12-14`、`e2e/test_slash_separator.py`
**Apply to:** 全テスト
E2E ヘルパーは各テストファイル内に置き、`conftest.py`・`dbus_helpers.py` は触らない。libsekka の統合テストは新規ファイル、時計の境目は `context.rs` の `#[cfg(test)]`。

### 時計の差し替え口は引数（D-233）
**Source:** `16-RESEARCH.md` Pattern 1
**Apply to:** `context.rs` の `*_at(now: Instant)`、C ABI は `Instant::now()` を渡す薄い版のみ
環境変数・設定・隠しトグルは作らない（モードレス優先）。

### E2E 安全
**Source:** `e2e/` の fixture、MEMORY の「fcitx5 の隔離実行」
**Apply to:** `test_realtime_guide.py` と UAT
実デスクトップの fcitx5 に触れない。`dbus-run-session` を使わない。fcitx5 を自分で起動しない。

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `sekka.cpp` の `syncGuideTimer`（fcitx5 の `EventSourceTime`） | provider | event-driven | 既存コードに time event の使用例がない。`16-RESEARCH.md` Pattern 4 の実測済みコードを使う（`accuracy` は 1µs、コールバックは `true` を返す、`setTime`＋`setOneShot`、デストラクタで先に `reset()`） |
| 31 秒の実時間待ちの E2E | test | request-response | 既存 E2E に実時間待ちで「打鍵なしの信号」を読む前例がない。`drain_all(..., settle=...)`（`dbus_helpers.py`）を `time.sleep` の後に使う形を新規に書く |

## Metadata

**Analog search scope:** `libsekka/src/`、`libsekka/tests/`、`fcitx5-sekka/src/`、`fcitx5-sekka/test/`、`e2e/`、`.planning/milestones/*/`（UAT）、`.planning/phases/15-slash-separator/`
**Files scanned:** 約 25（Read 10、grep／ls-files で位置確認 15）
**Pattern extraction date:** 2026-10-11
**UAT 手本の注意:** Phase 12 の UAT は `.planning/milestones/v1.4-phases/12-mru/12-UAT.md`（マイルストーン配下に移動済み）。`.planning/phases/12-*/12-UAT.md` は存在しない。
