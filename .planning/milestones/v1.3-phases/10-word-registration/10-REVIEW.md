---
phase: 10-word-registration
reviewed: 2026-09-29T00:00:00Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - e2e/test_word_registration.py
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/registration_test.cpp
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/src/dictionary/mod.rs
  - libsekka/src/dictionary/user_dict.rs
findings:
  critical: 0
  warning: 0
  info: 3
  total: 3
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-09-29
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

対象は `git diff c54483718bcd1bafda5727a7e4993780f7889863^..HEAD`（本フェーズの差分のみ）に限定し、`.planning/phases/10-word-registration/10-CONTEXT.md`（D-167〜D-183）を判断材料として読んだ上でレビューした。

`libsekka/src/context.rs`（`RegistrationSession` の入れ子、`begin_registration`/`finish_registration`/`cancel_registration`/`absorb_registration_output`/`discard_staged`/`finalize_for_reset` 一式）と `libsekka/src/capi.rs`（`route_key`/`would_forward_outside_registration`/`handle_registration_key` の新しいキー分配）は、特に再帰（D-171）・取消の段ごとの効き方（D-174/D-179）・フォーカス喪失と明示リセットの違い（D-180/D-181）・BS/記号キーの単語欄への反映（D-175/D-177）について、以下の観点で手でトレースし、実際に反証を試みた:

- 3段ネストでの `registration_prompt()`/`registration_word()` の「いちばん内側」判定が一致するか（`inner.registration` を辿る起点が異なる2つの実装）
- `finish_registration` が最内層と最外層のどちらで完了しても、`absorb_registration_output` が正しく `draft` を1段ずつ上へ運ぶか（`committed_output` の一時的な置き場所として機能するか）
- `would_forward_outside_registration` が `dispatch_input` の実際のフォールスルー条件と食い違う場合に、`handle_registration_key` の branch 4/5 の境界で二重処理や取りこぼしが起きないか
- `finalize_for_reset`／`reset()` が入れ子全体を1回の `Option::take()`/`drop` でまとめて破棄できているか（再帰的に辿る必要がないことの確認）
- `record_registration` の CAS 一本化と、REG-06（重複なし）・REG-07（頻度 max+1）の整合性

これらはいずれも反証できず、設計どおりに動作することを確認した。BLOCKER・WARNING に分類できる不具合は見つからなかった。以下はコード品質面の指摘（INFO）のみである。

## Info

### IN-01: `updateRegistrationPanel` の重複コード

**File:** `fcitx5-sekka/src/sekka.cpp:282-312`
**Issue:** `updateRegistrationPanel()` の `if (ic_.capabilityFlags().test(CapabilityFlag::Preedit))` の分岐で、`wordText` の組み立て（`append(word); setCursor(word.size()); setPreedit(wordText);`）が if/else の両方に一字一句同じ形で重複している。加えて、末尾の `attachCandidateList(); ic_.updatePreedit(); ic_.updateUserInterface(UserInterfaceComponent::InputPanel);` の3行は `updatePreedit()`（229-232行目）とも重複している（`attachCandidateList()` 自体は既に共通化済みだが、その呼び出しを含む末尾ブロックまでは共通化されていない）。振る舞いに影響はないが、今後どちらか一方だけ変更されて挙動がずれるリスクがある。
**Fix:**
```cpp
void SekkaState::updateRegistrationPanel() {
    auto &inputPanel = ic_.inputPanel();
    inputPanel.reset();

    // ...reading/prompt/word の取得はそのまま...

    Text wordText;
    wordText.append(word);
    wordText.setCursor(word.size());

    if (ic_.capabilityFlags().test(CapabilityFlag::Preedit)) {
        Text clientPreeditText;
        clientPreeditText.append(reading, TextFormatFlag::Underline);
        ic_.inputPanel().setClientPreedit(clientPreeditText);
        ic_.inputPanel().setAuxUp(Text(prompt));
    } else {
        ic_.inputPanel().setAuxUp(Text(reading + " " + prompt));
    }
    ic_.inputPanel().setPreedit(wordText);

    finishPanelUpdate(); // attachCandidateList() + ic_.updatePreedit() + updateUserInterface() を共通化
}
```

### IN-02: `handle_registration_key` の Esc/Ctrl-G 分岐だけ `discarded_forward` の防御チェックが無い

**File:** `libsekka/src/capi.rs:462-472`
**Issue:** branch 3（BackSpace, 475-484行目）と branch 5（それ以外, 493-501行目）は `route_key` 呼び出し後に `debug_assert!(!discarded_forward)` を入れて「登録中は何もアプリへ転送されない」という不変条件を明示的に検査しているが、branch 2（Esc/Ctrl-G, 462-472行目）の `route_key(ctx.active_mut(), &mut discarded_forward, keysym, modifiers)` 呼び出しにはこの assert が無い。手でトレースした限りこの経路（`ctx.active().state() == Selecting` かつ Esc/Ctrl-G）は必ず `handle_selecting_key` の D-09 テーブル内で消費され `forward_key` は立たないため実害は無いが、他の2箇所と防御パターンが揃っていない。将来 `handle_selecting_key` のテーブルが変わったときにこの分岐だけ検知漏れになる。
**Fix:**
```rust
if ctx.active().state() == ConversionState::Selecting {
    let mut discarded_forward = false;
    route_key(ctx.active_mut(), &mut discarded_forward, keysym, modifiers);
    debug_assert!(!discarded_forward);
} else {
    ctx.cancel_registration();
}
```

### IN-03: `sekka_context_get_preedit_cursor_pos` に足した登録中分岐が C++ 側から一度も呼ばれていない

**File:** `libsekka/src/capi.rs:744-756`, `fcitx5-sekka/src/sekka.h:59`
**Issue:** 本フェーズで `sekka_context_get_preedit_cursor_pos` に `registration_word()` を見る分岐が追加されたが、`fcitx5-sekka/src/*.cpp` 全体を検索してもこの関数を呼んでいる箇所が無い（`updateRegistrationPanel` はカーソル位置を `word.size()` として自前で計算しており、この getter を使っていない）。追加された分岐は `capi.rs` 内の Rust 単体テストでしか実行されず、実アプリの経路では検証されない。関数自体は本フェーズ以前から未使用だったが、今回わざわざ登録対応の分岐を足した以上、実際に使う予定が無いなら追加の必要性を再検討する余地がある（使うなら `updateRegistrationPanel` 側を `word.size()` の自前計算からこの getter 呼び出しに置き換えて、二重管理を無くす方が安全）。
**Fix:** どちらかに倒す。(a) `sekka.cpp` の `wordText.setCursor(word.size())` をやめて `sekka_context_get_preedit_cursor_pos(ctx_)` を呼ぶ、または (b) 今回追加した分岐が本当に必要か再確認し、不要なら追加しない。

---

_Reviewed: 2026-09-29_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
