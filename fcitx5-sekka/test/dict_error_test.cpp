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

// 02.1-REVIEW WR-04: 手書きの並行コピーではなく実ヘッダを直接includeする。
// これで`SekkaDictError`/`SEKKA_DICT_ERROR_*`とFFI宣言（`sekka_file_dict_new_with_error`
// 等）は`capi.rs`/`sekka.h`と常に一致し、値やシグネチャがずれてもリンクエラーでは
// なくコンパイルエラーになる（02.1-RESEARCH.md Pitfall 1の対象が2箇所から
// 1箇所に減る）。
#include "sekka.h"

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

    int outError = SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, SEKKA_DICT_ERROR_NOT_FOUND);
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

    int outError = SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, SEKKA_DICT_ERROR_UNREADABLE);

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

    int outError = SEKKA_DICT_OK;
    auto *dict =
        sekka_file_dict_new_with_error(path.c_str(), "UTF-8", &outError);

    EXPECT_EQ(dict, nullptr);
    EXPECT_EQ(outError, SEKKA_DICT_ERROR_CORRUPT);

    if (dict) {
        sekka_free_dictionary(dict);
    }
    std::filesystem::remove(path);
}
