# Phase 10: 単語登録 - Pattern Map

**Mapped:** 2026-09-28
**Files analyzed:** 8（新規ファイルなし。すべて既存ファイルへの追記）
**Analogs found:** 8 / 8（対象ファイル自身が最良の手本 = 同一ファイル内の既存関数を写す形）

このフェーズは10-RESEARCH.mdの結論どおり「新規ファイルは無く、既存ファイルへの追記のみ」。したがって各対象ファイルの"analog"は別ファイルではなく、**同じファイル内にある構造的に近い既存関数**である。以下はすべて `git ls-files` で追跡を確認済み。

## File Classification

| 変更対象ファイル | Role | Data Flow | 最も近いAnalog（同一ファイル内） | Match Quality |
|---|---|---|---|---|
| `libsekka/src/context.rs`（`RegistrationSession`新設、`registration`フィールド、`begin/finish/cancel_registration`） | model / state-machine | event-driven | 同ファイル内 `SekkaContext::reset`（:520-529）, `finalize_staged`（:690-693）, `confirm`/`cancel`/`begin_reselect` | exact（同型の状態遷移メソッド群） |
| `libsekka/src/capi.rs`（`handle_registration_key`新設、`sekka_context_process_key_event`への1段追加、C ABI getter追加） | controller（FFI境界） | request-response | 同ファイル内 `dispatch_input`（:227-）, `handle_selecting_key`（:116-191）, `sekka_context_process_key_event`（:416-） | exact |
| `libsekka/src/dictionary/mod.rs`（`Dictionary`トレイトに`record_registration`の既定`Err`実装追加） | model（trait定義） | CRUD | 同ファイル内 `record_selection`の既定実装 | exact |
| `libsekka/src/dictionary/user_dict.rs`（`UserDict::record_registration`新設） | service / repository | CRUD | 同ファイル内 `record_selection`（:160-232） | exact |
| `fcitx5-sekka/src/sekka.h`（新規C ABI関数の手書き宣言） | config（ヘッダー宣言） | request-response | 同ファイル内 `sekka_context_get_candidate_index`等の既存宣言列 | exact |
| `fcitx5-sekka/src/sekka.cpp`（`updatePreedit()`に登録中分岐、`reset(bool)`拡張） | controller（UI描画・ライフサイクル） | request-response | 同ファイル内 `updatePreedit`の`if/else`（:211-214）, `SekkaState::reset`（:167-192） | exact |
| `fcitx5-sekka/src/sekkacandidatelist.{h,cpp}` | component（委譲） | request-response | 変更不要見込み（既存の委譲構造がそのまま動く） | exact（無改修） |
| `libsekka/src/dictionary/user_dict.rs`（テスト追加） | test | CRUD | 同ファイル内 `record_selection`の既存テスト群（並行性テスト含む） | exact |
| `fcitx5-sekka/test/registration_test.cpp`（新設） | test | request-response | `fcitx5-sekka/test/candidate_list_test.cpp`（Instance無し、`sekka.h`直接includeの軽量パターン） | role-match |
| `e2e/test_word_registration.py`（新設） | test | request-response | `e2e/test_backspace_after_conversion.py`, `e2e/test_learning_persistence.py` | role-match |

## Pattern Assignments

### `libsekka/src/context.rs`（`RegistrationSession` / `begin_registration` / `finish_registration` / `cancel_registration`）

**Analog:** 同ファイル内 `SekkaContext::reset`（:520-529）、`finalize_staged`（:690-693）

**既存の状態破棄パターン**（`reset`, :520-529）:
```rust
pub fn reset(&mut self) {
    self.romaji_buffer.clear();
    self.preedit.clear();
    self.state = ConversionState::Input;
    self.candidates.clear();
    self.candidate_index = -1;
    self.committed_output = None;
    // D-06: a focus change, an input method switch or a reset invalidates the last commit.
    self.last_commit = None;
}
```
→ `registration`フィールド追加時は、ここに `self.registration = None;` を1行足すだけでよい（D-180対応）。`Box<RegistrationSession>`の中に`inner: SekkaContext`が入れ子でも、Rustの`Drop`が再帰的に解放するため多段でも1行で足りる（10-RESEARCH.md Pattern 5参照）。

**既存の確定パターン**（`finalize_staged`, :690-693）:
```rust
pub fn finalize_staged(&mut self) {
    self.confirm();
    self.flush_last_commit();
}
```
→ D-181対応では、`self.registration`が`Some`なら**この2行を呼ばず**、`RegistrationSession.reading`をそのまま`committed_output`へ出す別分岐にする（10-RESEARCH.md Pattern 5のスケッチ参照。通常経路と登録中経路は排他）。

**新規追加の型のひな型**（10-RESEARCH.md Pattern 1、ARCHITECTURE.md案C、10-CONTEXT.md D-170/D-171で正式採用）:
```rust
struct RegistrationSession {
    reading: String,          // D-168: 打ったローマ字をかなにしたもの
    inner: SekkaContext,      // 登録モードの入力欄そのもの。再帰的に registration を持ちうる
    draft: String,            // inner が確定を出すたびに追記される「組み立て中の単語」
}

pub struct SekkaContext {
    // ...既存フィールドは無変更（romaji_buffer, preedit, state, candidates,
    //     candidate_index, dictionaries, committed_output, last_commit）...
    registration: Option<Box<RegistrationSession>>,
}
```

**エラー処理/防御の規律:** `flush_last_commit`は登録中は学習を記録しない防御ガードが要る（Claude's Discretion）。既存の`finalize_staged`が`confirm()`→`flush_last_commit()`の順で呼ぶのと同じ規律に、`is_registering()`チェックを先頭に足す形にする。

---

### `libsekka/src/capi.rs`（`handle_registration_key`新設・キー分岐）

**Analog:** 同ファイル内 `dispatch_input`（:227-）

**既存のBackSpace早期return→D-12フラッシュの順序**（:231-245、コメントも含め引用）:
```rust
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // D-160: BackSpace is judged before the single D-12 flush point below
    if !ctrl && !other && keysym == 0xFF08 {
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    // The single flush point of D-12, for every key other than BackSpace
    let flushed = ctx.ctx.flush_last_commit();
    // ...
```
→ D-167の要求（`flush_last_commit`より前にCtrl-R判定を置く）は、この**BackSpaceの早期return（:237-239）とD-12フラッシュ（:245）の間**に新しい分岐を挿入する形で満たす。`ctrl_letter`ヘルパー（:26-33、既存）を再利用:
```rust
if ctrl && !other && ctrl_letter(keysym, b'r') {
    return if ctx.ctx.begin_registration() { 1 } else { 0 };
}
```

**既存のルーティング分岐**（`sekka_context_process_key_event`, :442-461相当）に「登録中かどうか」を最優先でチェックする1段を追加する:
```rust
use crate::context::ConversionState;
if ctx.ctx.is_registering() {
    return handle_registration_key(ctx, keysym, modifiers);
}
if ctx.ctx.state() == ConversionState::Selecting {
    if handle_selecting_key(ctx, keysym, modifiers) { return 1; }
    ctx.ctx.confirm();
    let result = dispatch_input(ctx, keysym, modifiers);
    // ...
}
dispatch_input(ctx, keysym, modifiers)
```
理由: 外側の`SekkaContext.state`は登録開始時点の値のまま凍結され得るため、`is_registering()`を先に見ないと誤って`handle_selecting_key`（外側向け）に流れる（10-RESEARCH.md Pattern 2）。

**候補ウインドウ中のCtrl-R**は`handle_selecting_key`（:116-191）のctrlブロック（:137-175、`a`/`u`/`i`/`k`/`l`/`e`/`m`/`j`/`n`/`p`/`g`の既存分岐、`r`は未使用で衝突なし）に同様の分岐を追加する。

**新規C ABI関数の型（NULLチェック・catch_unwind規律）:**
既存の`sekka_context_get_candidate_index`（:962-978付近）と同じ形:
```rust
#[no_mangle]
pub unsafe extern "C" fn sekka_context_is_registering(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        if ctx.ctx.is_registering() { 1 } else { 0 }
    }))
    .unwrap_or(0)
}
```

---

### `libsekka/src/dictionary/user_dict.rs`（`record_registration`新設）

**Analog:** 同ファイル内 `record_selection`（:160-232、全文）

```rust
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let mut serialize_error: Option<DictError> = None;
    self.db
        .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
            serialize_error = None;
            let mut entries: Vec<DictEntry> = /* デシリアライズ、失敗時は old をそのまま返す */;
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
            /* シリアライズして Some(json) を返す。失敗時は old をそのまま返す */
        })
        .map_err(DictError::BackendError)?;
    if let Some(e) = serialize_error { return Err(e); }
    // D-73/D-95 のフック（成功後、CASの外で1回だけ）
    if let Ok(mut idx) = self.roman_index.write() { idx.insert(reading); }
    if let Ok(mut idx) = self.symspell_index.write() { idx.insert(reading); }
    Ok(())
}
```

**`record_registration`はこのCAS→索引フック構造をそのまま写し、`entry.frequency += 1`の代わりに「そのreading配下の最大頻度+1」を使う**（D-182）。重複時は上書き、新規時はpush。呼び出し元は**`record_selection`とは別関数**（`finish_registration`側、`flush_last_commit`からは呼ばない — Pitfall 3）。

**並行性テストの手本:** 既存の`record_selection_lands_on_exactly_800_with_8_threads_of_100`と同型のテストを`record_registration`にも追加する（8スレッド×100回のCAS競合テスト）。

---

### `libsekka/src/dictionary/mod.rs`（`Dictionary`トレイトへの追加）

**Analog:** 同ファイル内 `record_selection`の既定実装（`Err(DictError::ReadOnlyViolation)`、:142-207付近）

同じ形で`record_registration`の既定実装を追加し、マスター辞書（読み取り専用）が誤ってオーバーライドしないことを構造的に保証する（Security Domain: Tampering対策）。

---

### `fcitx5-sekka/src/sekka.cpp`（`updatePreedit()`の分岐拡張）

**Analog:** 同ファイル内、既存の排他分岐（:211-214）

```cpp
if (ic_.capabilityFlags().test(CapabilityFlag::Preedit)) {
    ic_.inputPanel().setClientPreedit(preeditText);
} else {
    ic_.inputPanel().setPreedit(preeditText);
}
```
→ 登録中は**排他をやめ両方設定する**。`InputPanel::empty()`は`preedit`/`clientPreedit`/`candidate`/`auxUp`/`auxDown`のORで判定されるため両立可能（10-RESEARCH.md Pattern 3で検証済み、fcitx5本体`inputpanel.cpp:134-139`）:
```cpp
if (ic_.capabilityFlags().test(CapabilityFlag::Preedit)) {
    ic_.inputPanel().setClientPreedit(clientPreeditText);  // いちばん外側の読みのみ・下線
    ic_.inputPanel().setAuxUp(auxUpText);                  // 外側読み連鎖＋"登録 "ラベル
    ic_.inputPanel().setPreedit(innerPreeditText);         // 最内の組み立て中の単語/未確定ローマ字
} else {
    ic_.inputPanel().setPreedit(combinedText);             // 非対応アプリ向け、並べ方はClaudeの裁量
}
```

**`SekkaState::reset(bool commitPending)`（:167-192）** はC++側の呼び出し構造自体は無改修で動く（`commitPending`時は`sekka_context_confirm_candidate`→`checkAndCommit`、常に`sekka_context_reset`）。D-180/D-181の実際の挙動差は`libsekka`側の`reset()`/`finalize_staged()`の中身の変更で吸収する。

---

### `fcitx5-sekka/src/sekka.h`（C ABI宣言追加）

**Analog:** 既存の並び（`sekka_context_take_forward_key`等、:52-70付近）

手書き管理（cbindgen生成物とは別管理）のヘッダーに、既存の並びに合わせて新規宣言を追加する。少なくとも: `is_registering`, client preeditに出す文字列, panel auxUpに出す文字列, panel preeditに出す文字列の4つの取得系（名前・粒度はClaudeの裁量）。

---

### `fcitx5-sekka/src/sekkacandidatelist.{h,cpp}`

**Analog:** 既存の委譲構造そのもの

`get_candidate_*`系が委譲チェーンの末端（登録の最内のinner）まで届く設計（Pattern 1）にすれば、このファイル自体は無改修で動く見込み。`context.rs`側で`get_preedit`/`get_candidates`/`get_candidate_index`/`next_candidate`/`prev_candidate`が`self.registration`がSomeのとき最内まで委譲するよう実装すること。

## Shared Patterns

### CAS書き込み→索引フックの規律（D-73/D-95/D-182共通）
**Source:** `libsekka/src/dictionary/user_dict.rs:160-232`（`record_selection`）
**Apply to:** `record_registration`
```rust
// 1. self.db.fetch_and_update(...) の中だけでシリアライズ/デシリアライズと頻度計算を行う
// 2. CAS成功後、CASの外で roman_index / symspell_index への insert を1回だけ行う
// 3. 索引フックを経由しない近道を作らない（Pitfall 1/4 — あいまい検索REG-08が壊れる）
```

### D-12フラッシュ点より前の早期return（D-160のBackSpaceと同じ理由）
**Source:** `libsekka/src/capi.rs:227-245`（`dispatch_input`）
**Apply to:** Ctrl-R判定（`begin_registration`の呼び出し）
```rust
// BackSpaceの早期returnとD-12フラッシュ（flush_last_commit）の間に新しい分岐を置く。
// フラッシュを先にすると last_commit が消え、読み（D-168）を拾えなくなる。
```

### 失敗しても確定を止めない（D-35）
**Source:** `.planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-CONTEXT.md`（D-35）、`user_dict.rs`の`record_selection`呼び出し元パターン
**Apply to:** `record_registration`の呼び出し、登録直後の明示save
```rust
// let _ = dict.record_registration(&session.reading, &word); のように、
// Result を握りつぶして確定/登録フローは止めない（ログのみ、D-105の規律に従う）
```

### NULLチェック + catch_unwind（C ABI境界の既存規律）
**Source:** `libsekka/src/capi.rs`（`sekka_context_get_candidate_index`等、全C ABI関数共通）
**Apply to:** 新規追加するすべての`#[no_mangle] pub unsafe extern "C"`関数
```rust
if ctx.is_null() { return <safe-default>; }
catch_unwind(std::panic::AssertUnwindSafe(|| { /* ... */ })).unwrap_or(<safe-default>)
```

## No Analog Found

なし。既存ファイルへの追記のみで完結する設計（10-RESEARCH.md「新規ファイルは不要」の結論どおり）。強いて挙げれば、以下2つは新規ファイルだがテスト層であり、既存の同種テストファイルを構造ごと写せば十分（role-match、上表参照）:

| File | Role | Data Flow | 理由 |
|------|------|-----------|------|
| `fcitx5-sekka/test/registration_test.cpp` | test | request-response | 新規ファイルだが`candidate_list_test.cpp`の構造をそのまま踏襲すればよく、独自パターンの発見は不要 |
| `e2e/test_word_registration.py` | test | request-response | 新規ファイルだが`test_backspace_after_conversion.py`/`test_learning_persistence.py`の打鍵列・dump検証パターンをそのまま踏襲すればよい |

## Metadata

**Analog search scope:** `libsekka/src/{context.rs, capi.rs, dictionary/{mod.rs, user_dict.rs}}`, `fcitx5-sekka/src/{sekka.cpp, sekka.h, sekkacandidatelist.{h,cpp}}`, `fcitx5-sekka/test/`, `e2e/`
**Files scanned:** 8（変更対象）＋ 4（テスト手本: `candidate_list_test.cpp`, `test_backspace_after_conversion.py`, `test_learning_persistence.py`, `save_test.cpp`）
**Pattern extraction date:** 2026-09-28
**Note:** 全行番号は10-RESEARCH.mdの`[VERIFIED]`引用、およびこのセッションでの`grep -n`再確認による。`git ls-files`で全対象ファイルの追跡を確認済み（mirrorパスなし）。
