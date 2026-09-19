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
