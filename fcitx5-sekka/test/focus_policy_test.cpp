// focus_policy_test.cpp — D-14/D-15判定関数のGoogleTest
//
// commitPendingOnDeactivate()をInputContextのモックなしで直接検証する。

#include "focuspolicy.h"

#include <gtest/gtest.h>

// D-14の核心。実フォーカス喪失（別アプリへ移りうる）では未コミットの文字列を
// コミットしない。これがG-01.1-4（fcitx5上流のcommitStringDelegateがIC引数を
// 無視して別アプリへ着弾させるバグ）の再発防止線になる。
TEST(SekkaFocusPolicyTest, FocusOutDoesNotCommitPending) {
    EXPECT_FALSE(
        fcitx::commitPendingOnDeactivate(fcitx::EventType::InputContextFocusOut));
}

// D-15の核心。同一アプリ内での入力メソッド切替（トリガーキー・グループ切替・
// capability変化はすべてこのEventTypeで届く。RESEARCH.md Pattern 2）では、
// 宛先が変わらないので未コミットの文字列をコミットする。
TEST(SekkaFocusPolicyTest, SwitchInputMethodCommitsPending) {
    EXPECT_TRUE(fcitx::commitPendingOnDeactivate(
        fcitx::EventType::InputContextSwitchInputMethod));
}

// 想定外のEventTypeが来たときの安全側フォールバック固定（RESEARCH.md
// `## Security Domain` V5 Input Validation）。deactivateに届く想定がない
// 種別を2つ渡し、どちらもコミットしない側へ倒れることを確認する。
TEST(SekkaFocusPolicyTest, UnknownEventTypeDoesNotCommitPending) {
    EXPECT_FALSE(
        fcitx::commitPendingOnDeactivate(fcitx::EventType::InputContextFocusIn));
    EXPECT_FALSE(
        fcitx::commitPendingOnDeactivate(fcitx::EventType::InputContextKeyEvent));
}
