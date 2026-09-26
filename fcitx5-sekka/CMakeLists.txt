cmake_minimum_required(VERSION 3.13)
project(fcitx5-sekka VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Fcitx5Core 5.0.0 REQUIRED)
# notificationsアドオンへの任意依存（D-105/FR-009）。このパッケージは
# Fcitx5::Module::Notificationsという INTERFACE ライブラリを定義し、
# notifications公開ヘッダのインクルードディレクトリだけを提供する
# （リンクするライブラリ本体は無い。アドオン間の呼び出しは実行時に
# AddonManager経由で解決されるため）。
find_package(Fcitx5ModuleNotifications REQUIRED)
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

# マスター辞書のビルド時生成（D-62 / D-63 / D-76、FR-015）。
# 既定OFF: 175,789キー・62MBの生成とSKK-JISYO.L（4.5MB）の取得を毎回走らせると
# 開発ループが壊れるため、明示的に -DSEKKA_BUILD_DICT=ON を指定したときだけ走る。
# 既定構成ではこのブロックの中身が一切実行されない（file(DOWNLOAD)もincludeもしない）。
#
# Phase 3への申し送り: フル辞書はビルド時生成物であり、`-DSEKKA_BUILD_DICT=ON` を
# 明示してビルドしたうえで検証すること（クリーンなワークツリーからのSC1検証時も同様）。
option(SEKKA_BUILD_DICT "SKK-JISYO.Lからマスター辞書をビルドする（D-76: 既定OFF）" OFF)
if(SEKKA_BUILD_DICT)
    # Phase 3への申し送り: フル辞書（175,789キー）はビルド時生成物であり、git管理外である。
    # クリーンなワークツリーから検証するとき（SC1）は、-DSEKKA_BUILD_DICT=ON を明示して
    # ビルドしたうえで、生成された master-dict.db を対象に検証すること。
    list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
    include(FetchSkkJisyo)

    # sekka-dict-tool（Rust側、libsekka/bin/sekka-dict-tool.rs）の場所を解決する（D-62）。
    # CMakeはlibsekkaをビルドしないため、見つからない場合はcargoでのビルド方法を案内する。
    set(SEKKA_DICT_TOOL "" CACHE FILEPATH
        "sekka-dict-toolバイナリのパス（未設定なら自動検出を試みる）")
    if(NOT SEKKA_DICT_TOOL)
        find_program(_sekka_dict_tool_found sekka-dict-tool
            HINTS
                "${CMAKE_CURRENT_SOURCE_DIR}/../libsekka/target/release"
                "${CMAKE_CURRENT_SOURCE_DIR}/../libsekka/target/debug"
                "${CMAKE_INSTALL_PREFIX}/bin")
        if(_sekka_dict_tool_found)
            set(SEKKA_DICT_TOOL "${_sekka_dict_tool_found}" CACHE FILEPATH
                "sekka-dict-toolバイナリのパス" FORCE)
        endif()
    endif()
    if(NOT SEKKA_DICT_TOOL)
        message(FATAL_ERROR
            "sekka-dict-tool が見つかりません。CMakeはlibsekka（Rust側）をビルドしないため、"
            "先に `cd libsekka && cargo build --release --bin sekka-dict-tool` を実行するか、"
            "-DSEKKA_DICT_TOOL=<パス> でバイナリの場所を指定してから構成し直してください。")
    endif()

    # マスター辞書の生成ターゲット（D-62）。ALLを付けているのはこのif(SEKKA_BUILD_DICT)
    # ブロックの内側だけなので、オプションOFF時（既定）はビルドに一切乗らない（D-76）。
    add_custom_command(OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/master-dict.db"
        COMMAND "${SEKKA_DICT_TOOL}" convert "${_skkjisyo_raw}"
                --output "${CMAKE_CURRENT_BINARY_DIR}/master-dict.db"
        DEPENDS "${_skkjisyo_raw}" "${SEKKA_DICT_TOOL}"
        COMMENT "SKK-JISYO.L からマスター辞書を生成しています（数分かかります）"
        VERBATIM)
    add_custom_target(sekka-dict ALL DEPENDS "${CMAKE_CURRENT_BINARY_DIR}/master-dict.db")

    # 生成したマスター辞書のインストール（D-62）。
    # ${FCITX_INSTALL_PKGDATADIR}/sekka へ置く規約に従う。
    # このinstallルールもif(SEKKA_BUILD_DICT)の内側にあるため、生成していないファイルを
    # installしようとして既定ビルドのcmake --installが壊れることはない。
    # PERMISSIONSを明示するのは、installの既定（0644）だと**インストールした
    # ユーザー自身から書き込み可能なパス**に辞書が置かれるためである。fcitx5側の
    # openDictionaries は書き込み可能な辞書パスのロードを拒否する（02.1-REVIEW CR-01、
    # mmap中の書き換えによるSIGBUS対策）ので、rootでない prefix（開発用の
    # .sekka-prefix など）へインストールした辞書が0644だと、そのまま読み込まれない。
    # sekka-dict-tool の生成物が0444であることと同じ不変条件をinstall側でも保つ。
    install(FILES "${CMAKE_CURRENT_BINARY_DIR}/master-dict.db"
        DESTINATION "${FCITX_INSTALL_PKGDATADIR}/sekka"
        PERMISSIONS OWNER_READ GROUP_READ WORLD_READ)
endif()
