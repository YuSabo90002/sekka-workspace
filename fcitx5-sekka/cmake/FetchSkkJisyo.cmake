# FetchSkkJisyo.cmake
#
# SKK-JISYO.L（skk-dev/dict）を取得し、完全性を検証するモジュール。
# `fcitx5-sekka/CMakeLists.txt` の `if(SEKKA_BUILD_DICT)` ブロック内からのみ
# `include(FetchSkkJisyo)` される（D-76: 既定OFFなので、このファイル自体が
# 既定構成では一切読み込まれない）。
#
# 取得元を「ブランチ名（master 等）」ではなく「固定コミットハッシュ」にしている
# 理由（D-63）: ブランチ追従では、ビルドのたびに辞書ソースの中身が無断で変わり得る。
# 生成される master-dict.db がどの版の SKK-JISYO.L に由来するかを常に一意に
# 特定できる状態を保つため、コミットを固定し、取得した内容を SHA256 で検証する。
# ハッシュが合わない取得は `file(DOWNLOAD ... EXPECTED_HASH ...)` が構成エラーで
# 止める。EXPECTED_HASH を外して検証を緩めてはならない（このプランの prohibition）。
#
# FR-010（「変換処理中に外部サーバーへ通信しない」というランタイム要件）との
# 切り分け: このダウンロードは *ビルド時* に一度だけ、開発者/パッケージャーの
# マシン上で `-DSEKKA_BUILD_DICT=ON` を明示したときに走る CMake 構成時ステップで
# あり、変換処理（fcitx5-sekka がユーザーの入力をかな漢字変換している最中の
# 実行時パス）ではない。FR-010 が禁じているのは「変換中」の通信であって、辞書の
# ビルド時生成に外部データを使うこと自体ではない。ビルドマシンとエンドユーザーの
# 実行環境は別物であり、生成された master-dict.db は完全にローカルなファイルとして
# エンドユーザーの環境へ配布・インストールされる。
#
# 既定の配信元（raw.githubusercontent.com）が落ちている場合の代替配信元:
# https://skk-dev.github.io/dict/SKK-JISYO.L.gz （GitHub Pages 経由、gzip 圧縮版。
# 展開してから `SEKKA_SKKJISYO_SOURCE` でローカルパスを指定する）。

set(SEKKA_SKKJISYO_COMMIT "14a1df7ec8f84410f5fb006978cf00878768150a" CACHE STRING
    "取得するskk-dev/dict内SKK-JISYO.Lのコミットハッシュ（D-63: ブランチ名ではなく固定コミット）")
set(SEKKA_SKKJISYO_SHA256 "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40"
    CACHE STRING "期待するSKK-JISYO.LのSHA256（上記コミット時点で実測済み。2026-09-23確認）")
set(SEKKA_SKKJISYO_URL_BASE "https://raw.githubusercontent.com/skk-dev/dict" CACHE STRING
    "SKK-JISYO.Lの取得元ベースURL（末尾に /<コミット>/SKK-JISYO.L を付与する）")
set(SEKKA_SKKJISYO_SOURCE "" CACHE FILEPATH
    "オフラインビルド用: 取得済みSKK-JISYO.Lのローカルパス（設定時はダウンロードを完全にスキップする。D-63のオフライン逃げ道）")

if(SEKKA_SKKJISYO_SOURCE)
    # オフライン逃げ道: ダウンロードを完全にスキップし、指定されたローカルファイルをそのまま使う。
    if(NOT EXISTS "${SEKKA_SKKJISYO_SOURCE}")
        message(FATAL_ERROR
            "SEKKA_SKKJISYO_SOURCE で指定されたファイルが見つかりません: "
            "${SEKKA_SKKJISYO_SOURCE}")
    endif()
    set(_skkjisyo_raw "${SEKKA_SKKJISYO_SOURCE}")
else()
    set(_skkjisyo_raw "${CMAKE_BINARY_DIR}/SKK-JISYO.L")
    file(DOWNLOAD
        "${SEKKA_SKKJISYO_URL_BASE}/${SEKKA_SKKJISYO_COMMIT}/SKK-JISYO.L"
        "${_skkjisyo_raw}"
        EXPECTED_HASH "SHA256=${SEKKA_SKKJISYO_SHA256}"
        TLS_VERIFY ON
        STATUS _download_status)
    list(GET _download_status 0 _download_code)
    if(NOT _download_code EQUAL 0)
        list(GET _download_status 1 _download_message)
        message(FATAL_ERROR
            "SKK-JISYO.Lの取得に失敗しました（${_download_message}）。"
            "オフライン環境、またはraw.githubusercontent.comに到達できない場合は、"
            "取得済みのSKK-JISYO.Lを用意したうえで "
            "-DSEKKA_SKKJISYO_SOURCE=<ローカルパス> を指定して構成し直してください。"
            "代替配信元: https://skk-dev.github.io/dict/SKK-JISYO.L.gz （要展開）")
    endif()
endif()
