# Phase 11: Alt 素通しと統合検証 - Pattern Map

**Mapped:** 2026-09-29
**Files analyzed:** 6（新規ファイル1つ: `e2e/test_alt_passthrough.py`。残り5つは既存ファイルへの追記または無改修確認）
**Analogs found:** 6 / 6（新規E2Eファイル以外は、同一ファイル内の既存関数が最良の手本）

このフェーズは11-RESEARCH.mdの結論どおり「新しいC ABI関数もC++側の変更も無く、`libsekka/src/capi.rs::dispatch_input` 1関数への新分岐＋`libsekka/src/context.rs`への1メソッド追加、既存単体テストの分割改修、そして新規E2Eファイル1つ」に閉じる。したがって対象ファイルの"analog"は別ファイルではなく、**同じファイル内にある構造的に近い既存関数**であることが多い。以下はすべて `git ls-files` で追跡を確認済み（mirrorパスなし）。

## File Classification

| 変更対象ファイル | Role | Data Flow | 最も近いAnalog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/capi.rs`（`dispatch_input`へのAlt専用分岐追加） | controller（FFI境界のキー分岐） | request-response | 同ファイル内 D-158印字キー分岐（:318-324） | exact |
| `libsekka/src/capi.rs`（既存テスト`a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards`の分割・改修、:1822-1857） | test | request-response | 同テスト自身（分割元） | exact |
| `libsekka/src/context.rs`（`commit_alt_passthrough_char`新設） | model / state mutator | CRUD | 同ファイル内 `commit_with_trailing_char`（:465-474） | exact |
| `e2e/dbus_helpers.py`（`ALT = 1 << 3`定数追加） | utility（テストヘルパー） | — | 同ファイル内 `CONTROL = 1 << 2`（:86） | exact |
| `e2e/test_alt_passthrough.py`（新規） | test | request-response | `e2e/test_printable_key_commit.py`（D-158系、152行、最も近い規模・構造） | role-match（新規決定クラスタのため新規ファイル） |
| `libsekka/src/capi.rs`（`handle_selecting_key`・`would_forward_outside_registration`・`handle_registration_key`） | controller / guard | request-response | **無改修**。Pattern 2/3で既に正しいことを確認済み | exact（変更禁止の確認） |
| `.planning/phases/11-alt/11-D190-UAT.md`（新規、TEST-05記録） | test（manual UAT記録） | request-response | `.planning/phases/10-word-registration/10-D170-UAT.md` | exact |

## Pattern Assignments

### `libsekka/src/capi.rs` — `dispatch_input` への Alt 専用分岐（D-185/D-186、ALT-01/02）

**Analog:** 同ファイル内 D-158 印字キー分岐（`[VERIFIED: libsekka/src/capi.rs:318-324]`）

**既存の判定変数**（`[VERIFIED: capi.rs:283-284]`）:
```rust
let ctrl = (modifiers & MOD_CTRL) != 0;
let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
```

**コピー元となるD-158分岐**（`[VERIFIED: capi.rs:318-324]`）:
```rust
if !ctrl && !other && is_printable_ascii(keysym) {
    return if ctx.commit_with_trailing_char(keysym as u8 as char) {
        1
    } else {
        0
    };
}
```

**新設する分岐**（D-158分岐の直後、「anything else」分岐＝D-03/D-162より前に挿入）:
```rust
let alt = (modifiers & MOD_ALT) != 0;
let alt_only = alt && !ctrl && (modifiers & MOD_SUPER) == 0;
// ...
if alt_only && is_printable_ascii(keysym) {
    return if ctx.commit_alt_passthrough_char(keysym as u8 as char) {
        1
    } else {
        0
    };
}
```

**要点:**
- `is_printable_ascii`（`capi.rs:90-101`、D-158と同じ0x20–0x7E）をそのまま再利用する。範囲を独自に広げない（Don't Hand-Roll節）。
- `MOD_CTRL`/`MOD_ALT`/`MOD_SUPER`（`capi.rs:37-41`）をそのまま使う。新しいビット定数を作らない。
- **Pitfall 3を避ける:** D-158分岐と同じく `return if ctx.commit_alt_passthrough_char(...) { 1 } else { 0 };` のみで完結させる。`*forward_key = true;` には一切触れない（「anything else」分岐の書き方をコピーしない）。
- Shift付き（`Alt+Shift+d` → keysym `D`）は追加分岐不要（D-186）。keysym側にすでにShiftが反映されているため、この分岐がそのまま拾う。

---

### `libsekka/src/context.rs` — `commit_alt_passthrough_char` 新設（D-185の「空でも確定」）

**Analog:** 同ファイル内 `commit_with_trailing_char`（`[VERIFIED: libsekka/src/context.rs:465-474]`）

`commit_with_trailing_char` は「確定するものが何も無ければ `false`（未消費）」という規律を持つ。D-185は「空のときも消費して確定する」ため、**姉妹メソッド**として新設する（`commit_with_trailing_char`のすぐ後が自然な位置）:

```rust
// スケッチ（11-RESEARCH.md Pattern 1、未実装）。
// commit_with_trailing_char との唯一の違いは、committed_output が None の
// ときの扱い（D-185「空のときも消費して確定する」）。
pub fn commit_alt_passthrough_char(&mut self, ch: char) -> bool {
    self.commit_raw_romaji(); // D-12 flush を含む
    match &mut self.committed_output {
        Some(text) => text.push(ch),
        None => self.committed_output = Some(ch.to_string()),
    }
    true // 常に消費（D-158と違い、空でも「未消費」を返さない）
}
```

**要点:** `commit_raw_romaji`（`context.rs:430`）と `flush_last_commit`（`context.rs:571`）は無改修で再利用。D-12の学習フックはこれらの既存呼び出しの中でそのまま働く。

---

### `libsekka/src/capi.rs` — 既存テストの分割・改修（Pitfall 2、TEST-04の第1層）

**Analog:** 分割対象自身 `a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards`（`[VERIFIED: capi.rs:1822-1857]`）

現状は `for modifiers in [MOD_CTRL, MOD_ALT, MOD_SUPER]` の3通り全てで「`k` を確定してforward」を期待している。D-185実装後、`MOD_ALT` 単独ケースだけ期待値が変わるため、**実装前に**次の2本へ分割する:

1. **据え置きケース**（D-188、既存どおり残す）: `MOD_CTRL` / `MOD_SUPER` / `MOD_CTRL | MOD_ALT` / `MOD_SUPER | MOD_ALT` の4通り。期待値は元のテストのまま（`k` を確定してforward）。
2. **新しいケース**（D-185）: `MOD_ALT` 単独。期待値を「`k`（Altを外した文字）を確定し、forwardしない」に書き換える。

**警告サイン:** `cargo test` の該当テストが赤になる。3層ゲートの第1層で必ず検出される（`.planning/config.json` の `test_command`）。

---

### `libsekka/src/capi.rs` — `handle_selecting_key` / `would_forward_outside_registration` / `handle_registration_key`（無改修の確認）

**Analog:** 各関数自身の既存実装

- `handle_selecting_key`（`[VERIFIED: capi.rs:119-124]`）: Alt付きキーは `other` が真になり無条件で `false`（その他のキー）を返す。呼び出し元 `route_key`（`capi.rs:353-373`）が候補を確定してから `dispatch_input` に再投入するため、新分岐がそのまま拾う。**無改修**。
- `would_forward_outside_registration`（`[VERIFIED: capi.rs:391-407]`）: `if other { return true; }` により登録中のAlt+キーは無条件で消費のみ（D-177）。**無改修・変更禁止**。
- `handle_registration_key`（`[VERIFIED: capi.rs:486-491]`）: 上記の`true`を受けて`absorb_registration_output()`のみ呼ぶ。**無改修・変更禁止**。

**既存E2Eによる固定:** `e2e/test_word_registration.py:954-958`（`[VERIFIED]`）の `(KEYSYM["a"], 1 << 3)  # Alt-a` ケースが、Phase 11実装後も無改修でPASSし続けることが受け入れ条件。

**Anti-pattern（Pitfall 1）:** Alt分岐をこれら3関数のいずれかに追加すること。候補ウインドウ中のフォールバック経路の二重化や、登録中のAlt素通し誤有効化（D-177の既存E2E破壊）を招く。

---

### `e2e/dbus_helpers.py` — `ALT` 定数の追加

**Analog:** 同ファイル内 `CONTROL = 1 << 2`（`[VERIFIED: e2e/dbus_helpers.py:86]`）

```python
# 既存
CONTROL = 1 << 2  # 既存の Ctrl 定数
# 追加（新規ファイル test_alt_passthrough.py が Alt を多用するため共有定数化）
ALT = 1 << 3
```

`process_key(conn, addr, keyval, state=0, is_release=False)`（`e2e/dbus_helpers.py:119-134`）はそのまま再利用する。

---

### `e2e/test_alt_passthrough.py`（新規、D-158系ファイルの慣例を踏襲）

**Analog:** `e2e/test_printable_key_commit.py`（152行、D-158クラスタの単一ファイル）。参考として `e2e/test_key_operations.py`（D-09クラスタ）、`e2e/test_word_registration.py`（Phase 10、登録中Alt無視のE2Eパターンの前例）。

**慣例:** 「1決定クラスタ＝1ファイル」。D-184〜D-189は新しい決定クラスタなので、既存ファイルへの追記ではなく新規ファイル。

**構造のひな型**（`[VERIFIED: capi.rs`の分岐構造に対応、11-RESEARCH.md Pattern 4のスケッチ]`）:
```python
import pytest
from dbus_helpers import ALT, CONTROL, KEYSYM, drain_all, process_key, send_text

def _コミット列(step) -> list:
    return [sig.body for sig in step.get("CommitString", [])]

@pytest.mark.e2e
def test_空のときのAlt印字キーはAltを外して確定する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("d",)]
    assert "ForwardKey" not in step

@pytest.mark.e2e
def test_ローマ字入力中のAlt印字キーは連結して1回で確定する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "Kanj"))
    drain_all(conn, queue, settle=0.1); queue.clear()
    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Kanjd",)]
    assert "ForwardKey" not in step

@pytest.mark.e2e
def test_CtrlAltの印字キーはAltを外さずに転送する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "k"))
    drain_all(conn, queue, settle=0.1); queue.clear()
    assert process_key(conn, addr, KEYSYM["d"], state=ALT | CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("k",)]
    assert "ForwardKey" in step  # rawKeyがAlt+Ctrl+dのまま転送される
```

**網羅すべきケース**（D-185の状態表＋D-186〜D-188）: 空／ローマ字入力中／確定表示中（漢字）／候補ウインドウ中×Alt+印字キー、Alt+Shift+印字キー（`D`/`colon`）、Alt+非印字キー（据え置き）、Ctrl+Alt・Super+Alt（据え置き）、登録中のAlt+印字キー（無改修確認、既存`test_word_registration.py`と重複しても良い最小限の確認）。

**アサーション規律:** `"ForwardKey" not in step` / `"ForwardKey" in step` で二重出力（Pitfall 3）を検出する。`ForwardKey`シグナルのbodyには`key.rawKey().states()`がそのまま乗る（`[VERIFIED: /tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp:277-291]`）ため、Altビット消失の有無も確認できる。

---

### `.planning/phases/11-alt/11-D190-UAT.md`（新規、TEST-05記録）

**Analog:** `.planning/phases/10-word-registration/10-D170-UAT.md`（構造）、`.planning/milestones/v1.2-phases/09-backspace/09-D156-UAT.md`（安全規則の原本）

**手順の再利用**（`[VERIFIED: 10-D170-UAT.md:25-49の手順を再掲、11-RESEARCH.md Pattern 5]`）:
```bash
systemctl --user stop app-org.fcitx.Fcitx5@autostart.service
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/start.sh
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh alacritty
# ... D-189 の6項目を打鍵して確認表に記録 ...
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh gedit
# ... 続けて確認 ...
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/stop.sh
systemctl --user start app-org.fcitx.Fcitx5@autostart.service
```

**安全規則**（`uat/common.sh:1-40`、`09-D156-UAT.md`に原本）: 自前dbus-daemon（`dbus-run-session`禁止）、HOME/XDG_*は`/tmp/sekka-uat-pNN`限定、隔離fcitx5は`SEKKA_UAT_FCITX`で実デスクトップと別バージョン、実fcitx5稼働判定は`/proc/*/exe`実体名（`pgrep -x`不可）、アプリは隔離fcitx5起動後に`app.sh`で起動、executorは`setup.sh`のみ実行しユーザーが対話的に`start/app/stop`を実行する。

**記録すべき6項目:** D-189の表（`dd`、`3dd`、`:w`、キーリピート`j`、確定表示中`漢字d`のAlacritty/gedit両方、単語登録の再変換）。

## Shared Patterns

### D-158/D-162分岐点の直近への挿入規律
**Source:** `libsekka/src/capi.rs:277-341`（`dispatch_input`全体の分岐順）
**Apply to:** 新設するAlt専用分岐
```rust
// 順序: BackSpace早期return → D-12フラッシュ → is_romaji_char → D-158印字キー
// → ★NEW★ alt_only && is_printable_ascii → 「anything else」(D-03/D-162)
// 新分岐はD-158の直後、「anything else」より前に置く。この順序を守らないと
// Ctrl+Alt/Super+Altが誤ってAlt専用分岐に拾われる（alt_onlyの3条件判定が
// 正しければ本来起きないが、挿入位置がずれるとレビューで混乱を招く）。
```

### forward_keyに触れない規律（Pitfall 3対策）
**Source:** `libsekka/src/capi.rs:318-324`（D-158分岐、`commit_with_trailing_char`呼び出し）
**Apply to:** 新設するAlt専用分岐（`commit_alt_passthrough_char`呼び出し）
```rust
// D-158分岐と同じく、戻り値をそのままcの1/0に変換するだけで完結させる。
// *forward_key = true; には一切触れない。
```

### 既存C ABI・既存関数を変更しない規律（Anti-Patterns）
**Source:** 11-RESEARCH.md Anti-Patterns to Avoid節
**Apply to:** `handle_selecting_key` / `would_forward_outside_registration` / `handle_registration_key` / `sekka.h` / `sekka.cpp`
```
新しいC ABI関数を追加しない。既存の sekka_context_process_key_event /
poll_output / take_forward_key の3点セットで完結させる。C++側
（fcitx5-sekka/src/sekka.cpp・sekka.h）は無改修。
```

### `is_printable_ascii`・`MOD_*`定数の再利用（Don't Hand-Roll）
**Source:** `libsekka/src/capi.rs:90-101`（`is_printable_ascii`）、`capi.rs:37-41`（`MOD_CTRL`/`MOD_ALT`/`MOD_SUPER`）
**Apply to:** 新設するAlt専用分岐の判定式全体
```rust
// 独自の範囲チェック関数やビットマスク定数を新設しない。D-158と同じ
// 0x20-0x7Eの範囲、既存のMOD_*定数をそのまま使う。
```

## No Analog Found

なし。既存ファイルへの追記・既存関数の無改修確認・1新規E2Eファイル・1新規UATファイルで完結する設計（11-RESEARCH.mdの結論どおり）。新規ファイル2つ（`e2e/test_alt_passthrough.py`、UAT記録）はいずれも既存の同種ファイルの構造をそのまま踏襲すればよく、独自パターンの発見は不要（role-match、上表参照）。

## Metadata

**Analog search scope:** `libsekka/src/{capi.rs, context.rs}`, `e2e/{dbus_helpers.py, test_printable_key_commit.py, test_key_operations.py, test_word_registration.py}`, `.planning/phases/10-word-registration/`, `.planning/milestones/v1.2-phases/09-backspace/`
**Files scanned:** 6（変更・新規対象）＋ 4（テスト・UAT手本参照: `test_printable_key_commit.py`, `test_key_operations.py`, `10-D170-UAT.md`, `09-D156-UAT.md`）
**Pattern extraction date:** 2026-09-29
**Note:** 全行番号は11-RESEARCH.mdの`[VERIFIED]`引用による。`git ls-files`で対象ファイル全て（`libsekka/src/capi.rs`, `libsekka/src/context.rs`, `e2e/test_printable_key_commit.py`, `e2e/test_key_operations.py`, `e2e/test_word_registration.py`, `e2e/dbus_helpers.py`, `.planning/phases/10-word-registration/10-D170-UAT.md`, `.planning/milestones/v1.2-phases/09-backspace/09-D156-UAT.md`）の追跡を確認済み（mirrorパスなし）。`fcitx5-sekka/src/sekka.cpp`・`sekka.h`は本フェーズでは無改修（Standard Stack節）につき変更対象一覧から除外。
