---
id: reload-dictionaries-drops-pending
created: 2026-09-20
source: code-review-01.2
severity: critical
status: resolved
suggested_phase: 5
origin: "01.2-REVIEW.md WR-03"
re_reported: "01.4-REVIEW.md CR-01（2026-09-22、Criticalへ格上げ）"
resolved: 2026-09-22
resolved_in: "commit 9d565cc"
---

# 設定リロードで未コミットの語が確認なしに消える

## 問題

`fcitx5-sekka/src/sekka.cpp:241-256` の `SekkaEngine::reloadDictionaries()` は、
全 InputContext に対して無条件に `sekka_context_set_dictionaries(ctx, nullptr, 0)` を
呼ぶ。この中で `reset()` が走るため、**確定表示状態の未コミット語もローマ字バッファも
確認なしに失われる**。

```cpp
icManager.foreach([this](InputContext *ic) {
    sekka_context_set_dictionaries(ic->propertyFor(&factory_)->context(),
                                   nullptr, 0);   // ← 内部で reset される
    return true;
});
```

## なぜ効くか

Phase 01.2 は D-14 / D-15 で「フォーカス移動では捨てる・同一アプリ内なら**コミットしてから**
消す」という規律を `SekkaEngine::deactivate()` に作り込んだ。`reloadDictionaries()` は
**その規律の外にある経路**で、ユーザーが設定画面で辞書パスを変えた瞬間に入力中の語が
黙って消える。

## 踏む条件

設定リロード（fcitx5 の設定 UI で辞書パス等を変更 → `reloadConfig()` 経由）。
Phase 5「fcitx5統合・設定検証」が設定フレームワーク経由の辞書パス変更を検証するので、
そこで必ず踏む。

## 直し方の方針

D-15 と同じ扱い（同一アプリ内なので**コミットしてから**消す）にするのが対称で説明しやすい。
`focuspolicy.h` の判定関数を再利用するか、`SekkaState::reset(true)` を明示的に呼ぶ。

## 関連

`sekka_context_set_trigger_key` / `sekka_context_set_fuzzy_threshold`
（`libsekka/src/capi.rs:764-773`）は**中身が空のスタブ**（`{}`）である。
FR-007（変換トリガーキーの設定変更、MUST）は `.planning/REQUIREMENTS.md` で
Phase 5 / Pending に割り当て済みだが、**実装は 0% であり部分実装ではない**点に注意。

---

## 解決（2026-09-22、commit `9d565cc`）

**severity を major → critical に訂正した。** `01.4-REVIEW.md` が独立に再発見し
CR-01（Critical / BLOCKER相当）として報告しているため、起票時の見積りが低すぎた。

`SekkaEngine::reloadDictionaries()` で辞書参照を外す前に `SekkaState::reset(true)`
を通すようにした。これは D-15 と同じ規律（同一アプリ内の明示的な状態変更なので
コミットしてから消す）で、捨てる側（D-14）にしなかったのは、設定保存が
フォーカス喪失ではなくユーザーの明示操作であり、宛先の入力コンテキストが
別アプリに変わっていないため。

あわせて `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` に
`sekka_context_set_dictionaries` の破棄副作用を明記した。これまでこの副作用は
どの契約書にも書かれておらず、呼び出し側が気づけない状態だった（再発の構造的原因）。

**残る検証:** C++ 側は `Instance` / `InputContextManager` を要するため既存の
GoogleTest ハーネスでは単体テストが書けない。実経路（設定 UI での辞書パス変更）の
検証は **Phase 5「fcitx5統合・設定検証」**に残る。
