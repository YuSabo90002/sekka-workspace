// save_test.cpp — C ABI保存関数2本のGoogleTest（D-102/02.1-REVIEW WR-04）
//
// D-102: C ABIの保存関数2本（`sekka_context_save_dictionaries` /
// `sekka_dictionary_save`）が0=成功/非0=エラーの契約を実際に守ることを
// C++側から確認する。

#include <gtest/gtest.h>

#include <cstdio>
#include <filesystem>
#include <string>

// 02.1-REVIEW WR-04: 手書きの並行コピーではなく実ヘッダを直接includeする。
// これでC ABI宣言（`sekka_dictionary_save`等）は`capi.rs`/`sekka.h`と常に
// 一致し、シグネチャがずれてもリンクエラーではなくコンパイルエラーになる
// （02.1-RESEARCH.md Pitfall 1）。
#include "sekka.h"

namespace {

// テスト用の一時ディレクトリ配下にユニークなパスを作る（既存ファイルとは
// 衝突しない）。
std::filesystem::path uniqueTempPath(const std::string &name) {
    auto dir = std::filesystem::temp_directory_path() /
               ("sekka_save_test_" + std::to_string(::getpid()));
    std::filesystem::create_directories(dir);
    return dir / name;
}

} // namespace

// sekka_dictionary_save(nullptr)は非0を返す。
TEST(SekkaSaveTest, DictionarySaveNullReturnsNonZero) {
    EXPECT_NE(sekka_dictionary_save(nullptr), 0);
}

// sekka_user_dict_newで作った辞書ハンドルに対するsekka_dictionary_saveは
// 0を返す。
TEST(SekkaSaveTest, DictionarySaveUserDictReturnsZero) {
    auto path = uniqueTempPath("user-dict-save.db");
    auto *dict = sekka_user_dict_new(path.c_str(), "UTF-8");
    ASSERT_NE(dict, nullptr);

    EXPECT_EQ(sekka_dictionary_save(dict), 0);

    sekka_free_dictionary(dict);
}

// sekka_context_save_dictionaries(nullptr)は非0を返す。
TEST(SekkaSaveTest, ContextSaveNullReturnsNonZero) {
    EXPECT_NE(sekka_context_save_dictionaries(nullptr), 0);
}

// 辞書を載せていないsekka_context_new()のコンテキストに対する
// sekka_context_save_dictionariesは0を返す。
TEST(SekkaSaveTest, ContextSaveEmptyContextReturnsZero) {
    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    EXPECT_EQ(sekka_context_save_dictionaries(ctx), 0);

    sekka_context_free(ctx);
}

// ユーザー辞書を載せたコンテキストに対するsekka_context_save_dictionariesは
// 0を返す。解放はコンテキストを先にsekka_context_freeし、そのあと
// sekka_free_dictionaryの順で行う（Arcクローンを先に落としてから最後の
// 参照を落とす。RESEARCH「D-98(a) 所有権グラフの確定」節が確定させた順序と
// 同じ）。
TEST(SekkaSaveTest, ContextSaveWithUserDictReturnsZero) {
    auto path = uniqueTempPath("user-dict-context-save.db");
    auto *dict = sekka_user_dict_new(path.c_str(), "UTF-8");
    ASSERT_NE(dict, nullptr);

    auto *ctx = sekka_context_new();
    ASSERT_NE(ctx, nullptr);

    SekkaDictionaryFfi *dicts[] = {dict};
    sekka_context_set_dictionaries(ctx, dicts, 1);

    EXPECT_EQ(sekka_context_save_dictionaries(ctx), 0);

    sekka_context_free(ctx);
    sekka_free_dictionary(dict);
}
