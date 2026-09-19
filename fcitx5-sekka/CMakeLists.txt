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
