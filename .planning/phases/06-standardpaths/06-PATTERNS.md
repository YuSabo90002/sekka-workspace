# Phase 6: 辞書パスのStandardPaths探索化 - Pattern Map

**Mapped:** 2026-09-26
**Files analyzed:** 6（新規1 + 変更5）
**Analogs found:** 6 / 6（すべて同一リポジトリ内に強い自己参照アナログあり。外部アドオンの参照は補助のみ）

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `fcitx5-sekka/src/sekkadictpath.h`（新規） | utility（pure logic） | transform（候補列 → 採用パス/飛ばし理由） | `fcitx5-sekka/src/sekkacandidatelist.h` | role-match（fcitx5依存を薄いラッパーに留め、pure logicを分離する既存の分離パターン） |
| `fcitx5-sekka/src/sekkadictpath.cpp`（新規） | utility（pure logic） | transform | `fcitx5-sekka/src/sekkacandidatelist.cpp` | role-match |
| `fcitx5-sekka/src/sekkaconfig.h`（変更） | config | CRUD（Option既定値・メタデータ） | 変更対象自身（既存の`FCITX_CONFIGURATION`ブロック） | exact（同ファイル内の他Optionの記法を流用） |
| `fcitx5-sekka/src/sekka.cpp`（変更: `openDictionaries()`/`reloadConfig()`/コンストラクタ/`notifyDictionaryError()`） | controller（addonのイベントハンドラ相当） | request-response + event-driven（設定リロード・辞書オープンのトリガー起点） | 変更対象自身（既存の`openDictionaries()`のCR-01/D-64判定、`notifyDictionaryError()`） | exact（新規ロジックは既存関数を候補列に対して繰り返す形で組み込む） |
| `fcitx5-sekka/CMakeLists.txt`（変更: L13 バージョン指定） | config（ビルド設定） | batch（configure時の一括チェック） | 変更対象自身（同ファイルL8-13、5.1.12指定＋理由コメント） | exact |
| `fcitx5-sekka/po/ja.po`（変更: Tooltip追加） | config（i18nリソース） | transform（msgid→msgstr） | 変更対象自身（同ファイルのDictionaryPath/UserDictionaryPathエントリ） | exact |
| `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規、推奨） | test | transform | `fcitx5-sekka/test/dict_error_test.cpp` | exact（GTest単体プロセス実行・`std::filesystem`一時ファイルでのD-64種別再現パターンがそのまま使える） |

## Pattern Assignments

### `fcitx5-sekka/src/sekkadictpath.h` / `.cpp`（新規, utility, transform）

**Analog:** `fcitx5-sekka/src/sekkacandidatelist.h` / `.cpp`

このリポジトリには「fcitx5固有の薄い依存」と「fcitx5に依存しないpure logic」を分離する既存の型がまだ無いが、`sekkacandidatelist`が採用している**ヘッダは前方宣言のみ・実装は自己完結**という記法をそのまま流用できる。

**ヘッダの型・namespace規約**（`fcitx5-sekka/src/sekkacandidatelist.h:1-13,27-35`）:
```cpp
// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

// sekkacandidatelist.h - header of the Sekka candidate list implementation
#ifndef SEKKA_CANDIDATE_LIST_H
#define SEKKA_CANDIDATE_LIST_H

#include <functional>
#include <string>
#include <vector>

namespace fcitx {

/// Sekka candidate list
///
/// ...(doc comment describing role)...
class SekkaCandidateList : ...
```
`sekkadictpath.h`もこれに合わせ、`#include <filesystem>` `<vector>` `<string>`のみに依存し、`fcitx-utils/standardpaths.h`は**インクルードしない**（RESEARCH.mdのPattern 1が要求する「GTestからStandardPathsの状態を一切触らずに検証できる」ことを型シグネチャで保証する）。関数シグネチャの候補（実装のスケッチ、既存コードの引用ではない）:
```cpp
namespace fcitx {

/// One candidate's outcome after being walked by walkDictionaryCandidates().
enum class DictCandidateSkipReason { WritableRefused, NotFound, Unreadable, Corrupt, Other };

struct DictCandidateWalkResult {
    std::filesystem::path adopted;      // empty if none adopted
    std::vector<std::pair<std::filesystem::path, DictCandidateSkipReason>> skipped;
};

// pure: no fcitx5 API calls inside. Caller (sekka.cpp) supplies the candidate list from
// StandardPaths::locateAll() and performs the actual sekka_file_dict_new_with_error() call
// via an injected loader function, so this stays testable with plain std::filesystem fixtures.
DictCandidateWalkResult walkDictionaryCandidates(
    const std::vector<std::filesystem::path> &candidates,
    const std::function<int(const std::filesystem::path &)> &tryLoad);

} // namespace fcitx
```

**実装の型（namespace + 冒頭コメント形式）**（`fcitx5-sekka/src/sekkacandidatelist.cpp:1-13`）:
```cpp
// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

// sekkacandidatelist.cpp - Sekka candidate list implementation
#include "sekkacandidatelist.h"

#include <algorithm>
#include <cstring>
#include <string>

namespace fcitx {
```

**候補ウォークの中核ロジック**（RESEARCH.md Pattern 1のスケッチを土台に、既存のCR-01 `access(W_OK)`判定とD-64 `switch(dictError)`判定を候補ごとに繰り返す形に組む。判定文自体は`sekka.cpp:412-489`からそのまま移植可能）。

---

### `fcitx5-sekka/src/sekkaconfig.h`（変更, config, CRUD）

**Analog:** 変更対象自身（既存の`FCITX_CONFIGURATION`ブロック）

**現状**（`fcitx5-sekka/src/sekkaconfig.h:19-30`, 全文）:
```cpp
FCITX_CONFIGURATION(
    SekkaConfig,
    /// Path of the dictionary file.
    fcitx::Option<std::string> dictionaryPath{
        this, "DictionaryPath", _("Dictionary path"),
        "/usr/share/fcitx5/sekka/master-dict.db"};
    /// Path of the user dictionary.
    fcitx::Option<std::string> userDictionaryPath{
        this, "UserDictionaryPath", _("User dictionary path"), ""};
    /// The conversion trigger key (default: Ctrl+J).
    fcitx::Option<fcitx::KeyList> triggerKey{
        this, "TriggerKey", _("Conversion key"),
        {fcitx::Key("Control+j")}};);
```

**変更方針:**
- `dictionaryPath`の既定値を`"/usr/share/fcitx5/sekka/master-dict.db"`から`""`へ変更（D-123: 旧既定値は別定数`kLegacyDefaultDictionaryPath`等として`sekka.cpp`側かこのヘッダの外に保持し、比較専用に使う。`Option`の第4引数自体は新既定値の空文字列にする）
- 両`Option`に`fcitx::ToolTipAnnotation`（D-128）を追加。`Option`のテンプレート引数にアノテーション型を足す形式は`fcitx-config/option.h:75-86`（本フェーズのRESEARCH.md Code Examples節で確認済み）のAPIに従う。ラベル文字列（`_("Dictionary path")`等）は変更しない
- `#include <fcitx-config/option.h>`の`ToolTipAnnotation`が既存の`#include <fcitx-config/configuration.h>`経由で既に見えているか確認し、見えていなければ明示的にインクルードを追加する

---

### `fcitx5-sekka/src/sekka.cpp`（変更, controller, request-response + event-driven）

**Analog:** 変更対象自身（`openDictionaries()` / `reloadConfig()` / コンストラクタ / `notifyDictionaryError()`）

**設定読込フックの配線点**（Pattern 3, 2か所）:

コンストラクタ（`fcitx5-sekka/src/sekka.cpp:223-229`）:
```cpp
SekkaEngine::SekkaEngine(Instance *instance)
    : instance_(instance),
      factory_(
          [this](InputContext &ic) { return new SekkaState(this, ic); }) {
    // Registering the factory creates the SekkaState of any existing input context, so the
    // configuration and the dictionaries are loaded first.
    fcitx::readAsIni(config_, "conf/sekka.conf");
    openDictionaries();
```

`reloadConfig()`（`fcitx5-sekka/src/sekka.cpp:287-290`）:
```cpp
void SekkaEngine::reloadConfig() {
    fcitx::readAsIni(config_, "conf/sekka.conf");
    reloadDictionaries();
}
```

両方の`fcitx::readAsIni(config_, "conf/sekka.conf");`の直後に、D-121/D-122の読み替え共有ヘルパー（例: `applyLegacyDictionaryPathDefault(config_);`）を1回ずつ挿入する。`setConfig()`（`sekka.cpp:301-310`）は最終的に`reloadConfig()`を呼ぶため、追加の配線は不要（RESEARCH.md Pattern 3の結論通り）。

**CR-01/D-64判定の移植元**（`fcitx5-sekka/src/sekka.cpp:411-489`、既存の単一パス判定。これを`walkDictionaryCandidates()`（新規）へ繰り返し形で移植する際の入力そのもの）:
```cpp
void SekkaEngine::openDictionaries() {
    // Load the master dictionary.
    auto dictPath = config_.dictionaryPath.value();
    if (!dictPath.empty() && ::access(dictPath.c_str(), W_OK) == 0) {
        // 02.1-REVIEW CR-01: ...
        FCITX_WARN() << "refusing to load the master dictionary for safety because its "
                        "path is writable ...";
        notifyDictionaryError(lastNotifiedMasterDictError_, dictPath, ...);
        dictPath.clear();
    }
    if (!dictPath.empty()) {
        int dictError = SEKKA_DICT_OK;
        masterDict_ = sekka_file_dict_new_with_error(dictPath.c_str(), "UTF-8", &dictError);
        if (!masterDict_) {
            switch (dictError) {
            case SEKKA_DICT_ERROR_NOT_FOUND: ... break;
            case SEKKA_DICT_ERROR_UNREADABLE: ... break;
            case SEKKA_DICT_ERROR_CORRUPT: ... break;
            default: ... break;
            }
        } else {
            lastNotifiedMasterDictError_.clear();
        }
    }
```

**ユーザー辞書パスの手組み立て**（置き換え対象。`fcitx5-sekka/src/sekka.cpp:492-501`）:
```cpp
    // Load the user dictionary.
    auto userDictPath = config_.userDictionaryPath.value();
    if (userDictPath.empty()) {
        // Build the default path.
        auto *home = std::getenv("HOME");
        if (home) {
            userDictPath = std::string(home) +
                           "/.local/share/fcitx5/sekka/user-dict.db";
        }
    }
```
`std::getenv("HOME")`による手組み立てを`StandardPaths::global().userDirectory(StandardPathsType::PkgData) / "sekka/user-dict.db"`に置き換える。RESEARCH.md Pattern 2 / Common Pitfall 1 の通り、`StandardPaths::global()`の呼び出し全体を`try { ... } catch (const std::runtime_error &) { /* HOME/XDG_DATA_HOME 両方未設定: v1.0と同じくユーザー辞書なしとして続行 */ }`で囲むこと。`if (home)`の分岐構造（「取得できなければ空のまま続行し、入力を止めない」というD-35の形）はそのまま保つ。

**通知の再利用**（`fcitx5-sekka/src/sekka.cpp:393-408`、`notifyDictionaryError`はそのまま。D-124/D-125で飛ばした候補ごとに同じ関数を呼ぶだけでよい）:
```cpp
void SekkaEngine::notifyDictionaryError(std::string &dedupSlot,
                                         const std::string &path,
                                         const std::string &body) {
    auto key = path + "\n" + body;
    if (key == dedupSlot) {
        return;
    }
    auto *n = notifications();
    if (!n) {
        return;
    }
    n->call<fcitx::INotifications::sendNotification>(
        "sekka", 0, "dialog-error", _("Sekka: failed to load a dictionary"), body,
        std::vector<std::string>{}, 5000, fcitx::NotificationActionCallback{},
        fcitx::NotificationClosedCallback{});
    dedupSlot = key;
}
```
D-127（全滅時の「見つからない」通知に探索場所を含む）は、この関数をそのまま使い、`body`にPATH-06相当の要約（ユーザー側の場所を明示＋残りは件数に畳む、CONTEXT.md discretion節の方針）を渡すだけで実現できる。新しい通知経路は不要。

---

### `fcitx5-sekka/CMakeLists.txt`（変更, config, batch）

**Analog:** 変更対象自身（同ファイルL8-13）

**現状**（`fcitx5-sekka/CMakeLists.txt:8-13`, 全文）:
```cmake
# fcitx5 5.1.12 or later is required: src/sekka.cpp registers the addon with
# FCITX_ADDON_FACTORY_V2, and that macro was added to fcitx/addoninstance.h in 5.1.12.
# Declaring 5.0.0 here only moved the failure from configure time to a confusing
# "expected constructor, destructor, or type conversion" compile error (measured on
# Ubuntu 24.04, which ships 5.1.2).
find_package(Fcitx5Core 5.1.12 REQUIRED)
```
**変更方針:** `5.1.12`を`5.1.13`に変更し、理由コメントをBUILD-01/02の趣旨（新`StandardPaths` APIが5.1.13で追加されたこと）に更新する。既存コメントの「なぜバージョンを上げるとconfigureで明確に止まるか」という説明構造（機構の名前＋実測結果を書く体裁）はそのまま維持する。

---

### `fcitx5-sekka/po/ja.po`（変更, config, transform）

**Analog:** 変更対象自身（同ファイルのDictionaryPath/UserDictionaryPathエントリ）

**現状**（`fcitx5-sekka/po/ja.po:18-24`, 全文）:
```po
#: src/sekkaconfig.h
msgid "Dictionary path"
msgstr "辞書パス"

#: src/sekkaconfig.h
msgid "User dictionary path"
msgstr "ユーザー辞書パス"
```
**変更方針:** `ToolTipAnnotation`が`dumpDescription()`を通じて生成する新しい`msgid`（Tooltip文言の英語原文、`sekkaconfig.h`側の`_("...")`と対）を追記する。既存エントリと同じ`#: src/sekkaconfig.h`コメント＋`msgid`/`msgstr`の3行1組の書式に従う。ラベル文字列自体（`msgid "Dictionary path"`等）は変更しない。

---

### `fcitx5-sekka/test/sekkadictpath_test.cpp`（新規, test, transform）

**Analog:** `fcitx5-sekka/test/dict_error_test.cpp`

**冒頭のライセンス表記・目的コメントの形式**（`fcitx5-sekka/test/dict_error_test.cpp:1-9`）:
```cpp
// SPDX-FileCopyrightText: 2026 yuta <yusabo90002@gmail.com>
//
// SPDX-License-Identifier: GPL-3.0-or-later

// dict_error_test.cpp - GoogleTest for the three kinds of dictionary error (D-64/SC6)
//
// Confirms through libsekka's C ABI (sekka_file_dict_new_with_error) that the C++ side can
// distinguish three cases: a path that does not exist, a file without read permission and a
// file with a broken header.
```

**一時ファイルの組み立てヘルパー**（`fcitx5-sekka/test/dict_error_test.cpp:31-37`）:
```cpp
std::filesystem::path uniqueTempPath(const std::string &name) {
    auto dir = std::filesystem::temp_directory_path() /
               ("sekka_dict_error_test_" + std::to_string(::getpid()));
    std::filesystem::create_directories(dir);
    return dir / name;
}
```
`sekkadictpath_test.cpp`はこのヘルパーをそのまま（あるいは同じ形式で複製して）使い、`walkDictionaryCandidates()`へ渡す複数候補パスを作る。RESEARCH.md Pitfall 5の通り、`gtest_discover_tests()`が各`TEST()`を個別プロセスとして実行するため、`setenv("HOME", ...)`等を使うテストケースも安全に追加できる（`fcitx5-sekka/test/CMakeLists.txt:13-19`で`Fcitx5::Core`をリンク済み、`fcitx5-sekka/build/test/sekka_test[1]_tests.cmake:1`で個別プロセス実行を確認済み）。

## Shared Patterns

### CR-01書込拒否 + D-64エラー種別判定
**Source:** `fcitx5-sekka/src/sekka.cpp:412-489`（既存の単一パス判定。判定文自体は変更せず、候補列に対して繰り返す）
**Apply to:** `sekkadictpath.cpp`（新規）、`sekka.cpp` `openDictionaries()`（変更）

### 通知の重複抑止スロット（ドメイン別）
**Source:** `fcitx5-sekka/src/sekka.cpp:393-408`（`notifyDictionaryError`）
**Apply to:** `sekka.cpp` `openDictionaries()`内の候補ウォーク呼び出し全箇所（マスター辞書ドメイン`lastNotifiedMasterDictError_`／ユーザー辞書ドメイン`lastNotifiedUserDictError_`を維持したまま、飛ばした候補ごとに同じ関数を呼ぶ）

### 設定読込フックの二重配線
**Source:** `fcitx5-sekka/src/sekka.cpp:226`（コンストラクタ）、`fcitx5-sekka/src/sekka.cpp:288`（`reloadConfig()`）
**Apply to:** D-121/D-122の旧既定値読み替えヘルパー。**両方の`readAsIni`呼び出しの直後**に同じヘルパーを挿入すること（1か所だけだとPitfall 3の再現条件のズレを生む）

### 「失敗しても入力を止めない」（D-35/D-105）
**Source:** `fcitx5-sekka/src/sekka.cpp`全体の既存規律（`FCITX_WARN` + 任意の通知、例外を投げない）
**Apply to:** `StandardPaths::global().userDirectory(PkgData)`の`try/catch(const std::runtime_error&)`境界（Pattern 2）、候補ウォーク全体

## No Analog Found

なし。全対象ファイルに同一リポジトリ内の強い自己参照アナログが存在する（このフェーズは既存関数の内部ロジックを候補列に対して繰り返す形の変更が中心であり、新規パターンの持ち込みは`sekkadictpath.h/.cpp`のみで、これも`sekkacandidatelist.h/.cpp`の分離パターンを踏襲できる）。

## Metadata

**Analog search scope:** `fcitx5-sekka/src/`, `fcitx5-sekka/test/`, `fcitx5-sekka/po/`, `fcitx5-sekka/CMakeLists.txt`
**Files scanned:** `sekka.cpp`, `sekka.h`, `sekkaconfig.h`, `sekkacandidatelist.h`, `sekkacandidatelist.cpp`, `CMakeLists.txt`, `po/ja.po`, `test/dict_error_test.cpp`, `test/CMakeLists.txt`
**Pattern extraction date:** 2026-09-26
