---
phase: 06-standardpaths
reviewed: 2026-09-27T00:00:00Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - .github/workflows/ci.yml
  - fcitx5-sekka/.github/workflows/ci.yml
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/po/ja.po
  - fcitx5-sekka/src/CMakeLists.txt
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekkaconfig.h
  - fcitx5-sekka/src/sekkadictpath.cpp
  - fcitx5-sekka/src/sekkadictpath.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/config_test.cpp
  - fcitx5-sekka/test/sekkadictpath_test.cpp
findings:
  critical: 1
  warning: 2
  info: 3
  total: 6
status: issues_found
---

# Phase 06: Code Review Report

**Reviewed:** 2026-09-27T00:00:00Z
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

対象は D-121〜D-128（`DictionaryPath`/`UserDictionaryPath` の既定値を `fcitx::StandardPaths` 経由に切り替える一連の変更）。`sekkadictpath.cpp/.h` が新設され、`sekka.cpp`/`sekkaconfig.h` から辞書探索・通知組み立て・レガシー既定値の書き換えロジックがそこへ切り出されている。テスト（`sekkadictpath_test.cpp`/`config_test.cpp`）は実際の `fcitx::StandardPaths` インスタンスに対して検証しており、粒度・網羅性ともに高い。

その上で、`resolveMasterDictionaryCandidates()` の例外処理に本物のロジックバグを1件発見した（`sp.locateAll()` が成功した後に `sp.directories()` が例外を投げると、既に得られていた候補が握りつぶされる）。これはこのフェーズがまさに対応しようとしている「NixOS の `XDG_DATA_DIRS` に十数個の `/nix/store` パスが並ぶ」ケースで発火しうるため、Critical 相当とした。CR-01 の書き込み可否ガード（`::access(..., W_OK)` チェック）についても、複数候補への適用範囲がこのフェーズで広がったことに伴い、既知の TOCTOU ギャップが露出する面が増えている点を Warning として記録する。残りは軽微なコード品質上の指摘。

## Critical Issues

### CR-01: `sp.directories()` の例外で既に見つかった候補ごと握りつぶされる

**File:** `fcitx5-sekka/src/sekkadictpath.cpp:33-52`
**Issue:**
```cpp
result.isSearch = true;
try {
    const StandardPaths &sp = paths();
    result.candidates =
        sp.locateAll(StandardPathsType::PkgData, kMasterDictionaryRelativePath);
    for (const auto &dir : sp.directories(StandardPathsType::PkgData)) {
        result.searched.push_back(dir / kMasterDictionaryRelativePath);
    }
} catch (const std::exception &e) {
    FCITX_WARN() << ...;
    result.candidates.clear();
    result.searched.clear();
}
```
`sp.locateAll(...)` が候補を正しく見つけて `result.candidates` に代入した**後**に、`sp.directories(...)`（`searched` 一覧を作るためだけの呼び出し）が `std::filesystem::filesystem_error` を投げると、catch 節が `result.candidates` ごとクリアしてしまう。コメント自身が「`directories()`/`locateAll()` の存在チェックはどちらも `filesystem_error` を投げうる」と認めている（sekkadictpath.cpp:44-46）ため、これは想定内の例外パスである。

つまり、マスター辞書が実際には見つかっている（`locateAll` は成功済み）にもかかわらず、`searched` 一覧を作るための無関係な列挙処理が失敗しただけで「候補ゼロ」に格下げされ、辞書が読み込まれなくなる。`kMaxShownSearchLocations` のコメントが明示しているとおり NixOS 環境では `XDG_DATA_DIRS` に `/nix/store` パスが十数個並ぶことが想定されており、そのうちの1つでアクセス権や壊れたシンボリックリンクによる例外が起きる確率は無視できない。テストにもこの「locateAll 成功後に directories が失敗する」部分成功ケースを検証するものは無い（`ProviderExceptionYieldsNoCandidates` は `paths()` 自体が投げるケースのみ）。

**Fix:** 2つの呼び出しを独立させ、`locateAll()` が成功していればその結果を保持したまま、`directories()` の失敗は「`searched` が空になるだけ」に留める。例:
```cpp
try {
    const StandardPaths &sp = paths();
    result.candidates =
        sp.locateAll(StandardPathsType::PkgData, kMasterDictionaryRelativePath);
} catch (const std::exception &e) {
    FCITX_WARN() << "cannot resolve the master dictionary search locations: " << e.what();
    result.candidates.clear();
    return result;
}
try {
    const StandardPaths &sp = paths();
    for (const auto &dir : sp.directories(StandardPathsType::PkgData)) {
        result.searched.push_back(dir / kMasterDictionaryRelativePath);
    }
} catch (const std::exception &e) {
    FCITX_WARN() << "cannot enumerate the master dictionary search locations: " << e.what();
    result.searched.clear();
}
```

## Warnings

### WR-01: 複数候補化に伴い CR-01 の書き込み可否チェックの TOCTOU ギャップが露出する面が広がった

**File:** `fcitx5-sekka/src/sekkadictpath.cpp:76-101`
**Issue:** `walkDictionaryCandidates()` は各候補に対して `::access(candidate.c_str(), W_OK) == 0` を確認し、書き込み可能ならロード自体を拒否する（SIGBUS 対策、02.1-REVIEW CR-01 由来）。しかしこの判定はパス名に対する一回限りのチェックであり、直後の `tryLoad(candidate)`（内部で open+mmap する）とはアトミックではない。`access()` と実際の open/mmap の間に対象パスの実体が差し替えられれば古典的な TOCTOU（CWE-367）になる。

これ自体は 06 フェーズ以前から存在した設計（従来は明示的な `DictionaryPath` 1つにのみ適用）だが、本フェーズで検索候補すべて（ユーザーディレクトリ、`XDG_DATA_DIRS` の各プレフィックス、ビルトイン pkgdatadir）に対して同じチェックが適用されるようになった。ユーザーが書き込み可能なディレクトリ配下（例えば `$XDG_DATA_HOME/fcitx5/sekka/`）が新たに探索対象へ加わったことで、この TOCTOU が有効な攻撃面としてより広く露出している。

**Fix:** 少なくとも、`tryLoad` 側で実ファイルを open した後の fd に対して `fstat` でオーナー/パーミッションを再検証する（パス名ではなく fd に対する判定に切り替える）ことを検討する。難しければ、この既知の制約をコード内コメントで「検索候補全体に拡大された」旨を明記し、将来のセキュリティレビューで見落とされないようにする。

## Info

### IN-01: `sekka.cpp` に未使用の `<unistd.h>` が残っている

**File:** `fcitx5-sekka/src/sekka.cpp:28`
**Issue:** 本フェーズで `::access()` 呼び出しは `sekkadictpath.cpp` へ移動済みで、`sekka.cpp` 側には POSIX API の直接呼び出しがもう存在しない（`grep` で確認済み）にもかかわらず `#include <unistd.h>` が残っている。
**Fix:** `sekka.cpp` から `#include <unistd.h>` を削除する。

### IN-02: `notifyTexts`/`logTexts` の二重構築がコピー&ペーストで乖離しうる

**File:** `fcitx5-sekka/src/sekka.cpp:504-528`
**Issue:** `MasterDictionaryNoticeTexts` を通知用（`_()` 翻訳あり）とログ用（v1.0 の英語そのまま）でほぼ同じ6フィールドを2回書き下ろしている。`writableRefused` は意図的に "refused" と "refusing" で違えているが、他の5フィールドは本来同じ英語文言を保つ必要があり、どちらか一方だけを将来更新すると気付かれないまま乖離するリスクがある。
**Fix:** 共通の英語原文を1箇所（定数または小さなテーブル）にまとめ、通知用はそれを `_()` に通す、ログ用はそのまま使う、という形にして単一の情報源にする。

### IN-03: `DictionaryErrorNotice::path` フィールドが D-127 の集約通知では「複数パスのカンマ区切り要約文字列」を保持しており名前と実体が食い違う

**File:** `fcitx5-sekka/src/sekkadictpath.cpp:204-207`, `fcitx5-sekka/src/sekkadictpath.h:161-164`
**Issue:** 通常の候補失敗通知では `path` は実際の1ファイルパスだが、D-127 の「探索場所に見つからない」集約通知だけは `path` に `summarizeSearchLocations(...)` の返す "u, p1, ... (+N)" 形式の要約文字列が入る。ヘッダのコメントは "used only as the first half of the dedup key" と説明しており実害はないが、フィールド名だけを見ると1パスだと誤解しやすい。
**Fix:** `DictionaryErrorNotice` に `dedupKeyPart`（または `path_or_summary`）のような、実体を表す名前を付けるか、コメントをフィールド直上により目立つ形で残す。

---

_Reviewed: 2026-09-27T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
