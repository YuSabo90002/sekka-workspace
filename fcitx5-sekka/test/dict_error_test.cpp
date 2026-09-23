// dict_error_test.cpp — 辞書エラー3種別のGoogleTest（D-64/SC6）
//
// libsekkaのC ABI（sekka_file_dict_new_with_error）を通じて、存在しない
// パス・読み取り権限のないファイル・ヘッダが壊れたファイルの3ケースが
// C++側から識別できることを確認する。

#include <gtest/gtest.h>

#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include <sys/stat.h>
#include <unistd.h>

extern "C" {
struct SekkaDictionaryFfi;

enum SekkaDictErrorForTest {
    TEST_SEKKA_DICT_OK = 0,
    TEST_SEKKA_DICT_ERROR_INVALID_ARG = 1,
    TEST_SEKKA_DICT_ERROR_NOT_FOUND = 2,
    TEST_SEKKA_DICT_ERROR_UNREADABLE = 3,
    TEST_SEKKA_DICT_ERROR_CORRUPT = 4,
    TEST_SEKKA_DICT_ERROR_OTHER = 5,
};

SekkaDictionaryFfi *sekka_file_dict_new_with_error(const char *path,
                                                    const char *encoding,
                                                    int *out_error);
void sekka_free_dictionary(SekkaDictionaryFfi *dict);
}

namespace {

// テスト用の一時ディレクトリ配下にユニークなパスを作る（既存ファイルとは
// 衝突しない）。
std::filesystem::path uniqueTempPath(const std::string &name) {
    auto dir = std::filesystem::temp_directory_path() /
               ("sekka_dict_error_test_" + std::to_string(::getpid()));
    std::filesystem::create_directories(dir);
    return dir / name;
}

} // namespace

// 存在しないパスを渡すと戻り値がnullptrでout_errorがSEKKA_DICT_ERROR_NOT_FOUND
// になり、そのパスにファイルもディレクトリも作られないことを確認する
// （sledの「黙って空のDBを作る」挙動が消えたことの証明）。
TEST(SekkaDictErrorTest, NotFoundPath) {
    auto path = uniqueTempPath("does-not-exist.dict");
    ASSERT_FALSE(std::filesystem::exists(path));

    int outError = TEST_SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, TEST_SEKKA_DICT_ERROR_NOT_FOUND);
    EXPECT_FALSE(std::filesystem::exists(path));

    if (dict) {
        sekka_free_dictionary(dict);
    }
}

// 読み取り権限のないファイルを渡すとout_errorがSEKKA_DICT_ERROR_UNREADABLEに
// なることを確認する。root実行時は権限エラーを再現できないためスキップする。
TEST(SekkaDictErrorTest, UnreadableFile) {
    if (::geteuid() == 0) {
        GTEST_SKIP() << "root実行時は権限エラーを再現できない";
    }

    auto path = uniqueTempPath("unreadable.dict");
    {
        std::ofstream out(path, std::ios::binary);
        ASSERT_TRUE(out.is_open());
        out << "dummy";
    }
    ASSERT_EQ(::chmod(path.c_str(), 0), 0);

    int outError = TEST_SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, TEST_SEKKA_DICT_ERROR_UNREADABLE);

    if (dict) {
        sekka_free_dictionary(dict);
    }
    // 後始末（chmod 0のままだとテストディレクトリのクリーンアップに支障するため）
    ::chmod(path.c_str(), 0644);
    std::filesystem::remove(path);
}

// マジックバイト列と一致しない64バイトを書いたファイルを渡すと
// out_errorがSEKKA_DICT_ERROR_CORRUPTになることを確認する。
TEST(SekkaDictErrorTest, CorruptHeader) {
    auto path = uniqueTempPath("corrupt.dict");
    {
        std::ofstream out(path, std::ios::binary);
        ASSERT_TRUE(out.is_open());
        std::vector<char> garbage(64, '\xAA');
        out.write(garbage.data(), static_cast<std::streamsize>(garbage.size()));
    }

    int outError = TEST_SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, TEST_SEKKA_DICT_ERROR_CORRUPT);

    if (dict) {
        sekka_free_dictionary(dict);
    }
    std::filesystem::remove(path);
}
