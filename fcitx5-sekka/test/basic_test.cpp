// basic_test.cpp — Sekka基本テスト
//
// libsekkaのC ABIを通じた基本的な動作検証

#include <gtest/gtest.h>

extern "C" {
struct SekkaContextFfi;
SekkaContextFfi *sekka_context_new(void);
void sekka_context_free(SekkaContextFfi *ctx);
void sekka_context_reset(SekkaContextFfi *ctx);
int sekka_context_process_key_event(SekkaContextFfi *ctx, uint32_t keysym,
                                     uint32_t modifiers, int is_release);
char *sekka_context_get_preedit(SekkaContextFfi *ctx);
char *sekka_context_poll_output(SekkaContextFfi *ctx);
int sekka_context_get_candidate_count(SekkaContextFfi *ctx);
int sekka_context_take_pending_delete(SekkaContextFfi *ctx);
int sekka_context_get_candidate_index(SekkaContextFfi *ctx);
int sekka_context_take_forward_key(SekkaContextFfi *ctx);
void sekka_free_string(char *str);
const char *sekka_get_version(void);
}

// コンテキストの生成と解放
TEST(SekkaBasicTest, CreateAndFreeContext) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);
    sekka_context_free(ctx);
}

// バージョン文字列の取得
TEST(SekkaBasicTest, GetVersion) {
    const char *version = sekka_get_version();
    ASSERT_NE(version, nullptr);
    EXPECT_GT(strlen(version), 0);
}

// NULLポインタへの安全な操作
TEST(SekkaBasicTest, NullPointerSafety) {
    sekka_context_free(nullptr);
    sekka_context_reset(nullptr);
    EXPECT_EQ(sekka_context_process_key_event(nullptr, 0, 0, 0), 0);
    EXPECT_EQ(sekka_context_get_preedit(nullptr), nullptr);
    EXPECT_EQ(sekka_context_poll_output(nullptr), nullptr);
    EXPECT_EQ(sekka_context_take_pending_delete(nullptr), 0);
    EXPECT_EQ(sekka_context_get_candidate_index(nullptr), -1);
    EXPECT_EQ(sekka_context_take_forward_key(nullptr), 0);
    sekka_free_string(nullptr);
}

// ローマ字入力とプリエディット更新
TEST(SekkaBasicTest, RomajiInput) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    // 'a' を入力
    int consumed = sekka_context_process_key_event(ctx, 'a', 0, 0);
    EXPECT_EQ(consumed, 1);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "a");
    sekka_free_string(preedit);

    sekka_context_free(ctx);
}

// キーリリースは無視される
TEST(SekkaBasicTest, KeyReleaseIgnored) {
    auto *ctx = sekka_context_new();
    int consumed = sekka_context_process_key_event(ctx, 'a', 0, 1);
    EXPECT_EQ(consumed, 0);
    sekka_context_free(ctx);
}

// リセットでプリエディットがクリアされる
TEST(SekkaBasicTest, ResetClearsPreedit) {
    auto *ctx = sekka_context_new();
    sekka_context_process_key_event(ctx, 'k', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);

    sekka_context_reset(ctx);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "");
    sekka_free_string(preedit);

    sekka_context_free(ctx);
}

// Ctrl-Jで第1候補がプリエディットに置かれる（候補ウィンドウは出ない、
// committed_outputも出さない、D-08改）
TEST(SekkaOperationTest, CtrlJStagesFirstCandidateInPreedit) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    int consumed = sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    EXPECT_EQ(output, nullptr);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "か");
    sekka_free_string(preedit);

    EXPECT_EQ(sekka_context_get_candidate_count(ctx), 0);
    EXPECT_EQ(sekka_context_take_forward_key(ctx), 0);
    // 選び直しの入口に限らず、プリエディットに置いた時点でも削除要求は出ない
    EXPECT_EQ(sekka_context_take_pending_delete(ctx), 0);

    sekka_context_free(ctx);
}

// 確定表示状態の再Ctrl-Jで選び直しモードに入り、選択インデックス・
// プリエディットがlibsekkaの状態と一致する。削除要求は一切発生しない
// （D-06/D-08改/D-18第1段）
TEST(SekkaOperationTest, CtrlJRightAfterStagingEntersReselect) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    // Ctrl-Jはプリエディットに置くだけでコミットしない（D-08改）
    char *staged = sekka_context_poll_output(ctx);
    EXPECT_EQ(staged, nullptr);

    int consumed = sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    EXPECT_EQ(consumed, 1);
    // D-18第1段: 選び直しの入口では削除要求が一切発生しない。
    // 取り出し関数自体は01.2-05がC ABIごと撤去するので、そのときに
    // このEXPECT_EQが消えるのは退行ではない。
    EXPECT_EQ(sekka_context_take_pending_delete(ctx), 0);
    EXPECT_GE(sekka_context_get_candidate_count(ctx), 2);
    EXPECT_EQ(sekka_context_get_candidate_index(ctx), 0);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "か");
    sekka_free_string(preedit);

    char *noOutput = sekka_context_poll_output(ctx);
    EXPECT_EQ(noOutput, nullptr);

    // 次候補へ（fcitx5はCtrl+英字を大文字keysymに正規化する）
    consumed = sekka_context_process_key_event(ctx, 'J', 0x4, 0);
    EXPECT_EQ(consumed, 1);
    EXPECT_EQ(sekka_context_get_candidate_index(ctx), 1);

    preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "カ");
    sekka_free_string(preedit);

    // Enterで確定表示状態へ戻るだけで、まだコミットしない（D-08改）
    consumed = sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
    EXPECT_EQ(consumed, 1);
    EXPECT_EQ(sekka_context_get_candidate_count(ctx), 0);

    char *output = sekka_context_poll_output(ctx);
    EXPECT_EQ(output, nullptr);
    preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "カ");
    sekka_free_string(preedit);

    sekka_context_free(ctx);
}

// 選び直し中のEscapeで確定表示状態のプリエディット（元の第1候補）に戻る
// （D-19で意味変更。コミットはしない）
TEST(SekkaOperationTest, EscapeInReselectRestoresStagedPreedit) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    char *staged = sekka_context_poll_output(ctx);
    EXPECT_EQ(staged, nullptr);

    sekka_context_process_key_event(ctx, 'j', 0x4, 0); // 選び直しに入る
    sekka_context_process_key_event(ctx, 'j', 0x4, 0); // 次候補へ

    int consumed = sekka_context_process_key_event(ctx, 0xFF1B, 0, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    EXPECT_EQ(output, nullptr);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "か");
    sekka_free_string(preedit);

    sekka_context_free(ctx);
}

// Ctrl-Jでプリエディットに置かれた語は、次のキー（Ctrl-J以外）でちょうど
// 1回だけコミットされ、そのキーもアプリへ転送される。libsekkaの状態機械
// からC ABIまでの縦断の証拠（D-08改/D-10/D-12）
TEST(SekkaOperationTest, StagedWordCommitsOnNextKeyAndForwards) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    char *staged = sekka_context_poll_output(ctx);
    EXPECT_EQ(staged, nullptr);

    int consumed = sekka_context_process_key_event(ctx, 0xFF0D, 0, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, "か");
    sekka_free_string(output);

    EXPECT_EQ(sekka_context_take_forward_key(ctx), 1);

    sekka_context_free(ctx);
}

// 入力中の非文字キーはローマ字のまま確定して転送される（D-03）
TEST(SekkaOperationTest, NonCharKeyCommitsRomajiAndForwards) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'h', 0, 0);
    sekka_context_process_key_event(ctx, 'i', 0, 0);
    int consumed = sekka_context_process_key_event(ctx, 0x20, 0, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, "hi");
    sekka_free_string(output);

    EXPECT_EQ(sekka_context_take_forward_key(ctx), 1);
    EXPECT_EQ(sekka_context_take_forward_key(ctx), 0);

    sekka_context_free(ctx);
}

// 修飾キー単独は消費されず、プリエディットも変わらない
TEST(SekkaOperationTest, ModifierOnlyKeyIsIgnored) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'k', 0, 0);
    int consumed = sekka_context_process_key_event(ctx, 0xFFE1, 0, 0);
    EXPECT_EQ(consumed, 0);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "k");
    sekka_free_string(preedit);

    sekka_context_free(ctx);
}

// 選び直し中のその他の文字キーは選択中の候補で確定し、入力を続ける（D-09）
TEST(SekkaOperationTest, OtherKeyInReselectConfirmsAndContinues) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    // Ctrl-Jはプリエディットに置くだけでコミットしない（D-08改）
    char *staged = sekka_context_poll_output(ctx);
    EXPECT_EQ(staged, nullptr);

    sekka_context_process_key_event(ctx, 'j', 0x4, 0); // 選び直しに入る

    int consumed = sekka_context_process_key_event(ctx, 'k', 0, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, "か");
    sekka_free_string(output);

    char *preedit = sekka_context_get_preedit(ctx);
    ASSERT_NE(preedit, nullptr);
    EXPECT_STREQ(preedit, "k");
    sekka_free_string(preedit);

    EXPECT_EQ(sekka_context_take_forward_key(ctx), 0);

    sekka_context_free(ctx);
}

// 選び直し中の非文字キーは選択中の候補で確定してから転送される（D-09）
TEST(SekkaOperationTest, NonCharKeyInReselectConfirmsAndForwards) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'K', 0, 0);
    sekka_context_process_key_event(ctx, 'a', 0, 0);
    sekka_context_process_key_event(ctx, 'j', 0x4, 0);
    // Ctrl-Jはプリエディットに置くだけでコミットしない（D-08改）
    char *staged = sekka_context_poll_output(ctx);
    EXPECT_EQ(staged, nullptr);

    sekka_context_process_key_event(ctx, 'j', 0x4, 0); // 選び直しに入る

    int consumed = sekka_context_process_key_event(ctx, 0xFF53, 0, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, "か");
    sekka_free_string(output);

    EXPECT_EQ(sekka_context_take_forward_key(ctx), 1);

    sekka_context_free(ctx);
}

// Alt付きのキーは非文字キーとして扱われる
TEST(SekkaOperationTest, AltKeyIsNonCharKey) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    sekka_context_process_key_event(ctx, 'k', 0, 0);
    int consumed = sekka_context_process_key_event(ctx, 'f', 0x8, 0);
    EXPECT_EQ(consumed, 1);

    char *output = sekka_context_poll_output(ctx);
    ASSERT_NE(output, nullptr);
    EXPECT_STREQ(output, "k");
    sekka_free_string(output);

    EXPECT_EQ(sekka_context_take_forward_key(ctx), 1);

    sekka_context_free(ctx);
}
