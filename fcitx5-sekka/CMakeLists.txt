cmake_minimum_required(VERSION 3.13)
project(fcitx5-sekka VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Fcitx5Core 5.0.0 REQUIRED)
find_package(PkgConfig REQUIRED)

pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka)

include("${FCITX_INSTALL_CMAKECONFIG_DIR}/Fcitx5Utils/Fcitx5CompilerSettings.cmake" OPTIONAL)

add_compile_options(-Wall -Wextra -Werror)

add_subdirectory(src)

option(ENABLE_TEST "テストを有効にする" OFF)
if(ENABLE_TEST)
    enable_testing()
    add_subdirectory(test)
endif()

# データファイルのインストール
install(FILES data/dictionary_list.in
    DESTINATION "${FCITX_INSTALL_PKGDATADIR}/sekka"
    RENAME dictionary_list)

# マスター辞書のビルド時生成（D-62 / D-63 / D-76、FR-015）。
# 既定OFF: 175,789キー・62MBの生成とSKK-JISYO.L（4.5MB）の取得を毎回走らせると
# 開発ループが壊れるため、明示的に -DSEKKA_BUILD_DICT=ON を指定したときだけ走る。
# 既定構成ではこのブロックの中身が一切実行されない（file(DOWNLOAD)もincludeもしない）。
#
# Phase 3への申し送り: フル辞書はビルド時生成物であり、`-DSEKKA_BUILD_DICT=ON` を
# 明示してビルドしたうえで検証すること（クリーンなワークツリーからのSC1検証時も同様）。
option(SEKKA_BUILD_DICT "SKK-JISYO.Lからマスター辞書をビルドする（D-76: 既定OFF）" OFF)
if(SEKKA_BUILD_DICT)
    list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
    include(FetchSkkJisyo)
endif()
