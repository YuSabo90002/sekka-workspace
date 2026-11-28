# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-29（Audited HEAD 0cec663d120dd6a73d6bea64bdf040ed1e5de632、verify サイドカー上）
Checks run:
- `python3 -m pytest -p no:cacheprovider tools/tests -q` → 60 passed
- `(cd libsekka && cargo test --quiet)` → 542 passed / 1 ignored（lib）、統合テスト 21・14・3・18・1・0 passed、失敗 0
- `git ls-remote --tags libsekka-public` / `fcitx5-sekka-public` → 両方とも v0.5.0〜v0.7.2（読み取りのみ）
- `readelf -d` / `nm -D` を主リポジトリの `.sekka-prefix/lib/libsekka.so.0.7.2` に対して実行（読み取りのみ）→ SONAME `libsekka.so.0.7`、`sekka_context_set_key_options` を定義
- fcitx5-sekka の cmake/ctest と e2e は実行していない（隔離 fcitx5 の起動はこの調査の範囲外）

## Map

- **Stack**: Rust（edition 2021、`rust-toolchain.toml` で 1.100.1、CI も同じ）の crate `sekka` 0.7.2（`libsekka/Cargo.toml:3`）。依存は sled 0.34・strsim 0.11・serde・memmap2 0.9・encoding_rs。crate-type は cdylib/staticlib/rlib、cargo-c（`[package.metadata.capi]`）で `sekka.pc` とヘッダを出す。C++20 の fcitx5 アドオン fcitx5-sekka 0.7.2（`fcitx5-sekka/CMakeLists.txt:2`）、Fcitx5Core ≥ 5.1.13、GoogleTest。E2E は pytest（`e2e/`）。開発環境は Nix flake。
- **Entry points**: libsekka の C ABI（`libsekka/src/capi.rs`、`sekka_*`）、補助バイナリ `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）。fcitx5 側は `FCITX_ADDON_FACTORY_V2` で登録する `fcitx5-sekka/src/sekka.cpp`。公開ミラーは `tools/mirror.sh`。
- **Architecture**: fcitx5 の keyEvent → `sekka.cpp` が C ABI（手書きの前方宣言 `fcitx5-sekka/src/sekka.h:34-100`）を呼ぶ → libsekka の context 状態機械（`context.rs`・`romaji.rs`・`key_options.rs` ほか）が辞書（`dictionary/`、mmap のマスター辞書＋sled のユーザー辞書）を引いて preedit・候補・出力を返す → fcitx5-sekka が fcitx5 の UI に写す。モノレポ（private, origin = sekka-workspace）が canonical で、`libsekka/`・`fcitx5-sekka/` を commit 単位の再生で公開リポジトリ2つへミラーする。
- **Conventions**: コミットは Conventional Commits＋GSD Path 件名（`tools/commitlint.py`）。モノレポのコミットは日本語、公開ミラーは英語（`--messages <dir>/<SHA>.txt`）。版上げは「両サブツリーの版をそろえる」単独タスクとして行ってきた（`f6e2201` M006、`4e799ac` M008 の T002）。触るファイルは `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`（`project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限）・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in`（`<release>` 行を先頭に追加）。公開サブツリーのコメントは英語。
- **Maturity**: libsekka のテストは全通過（上記）。tools のテストも全通過。三層（Rust 単体・capi.rs 単体・GoogleTest＋e2e）のテストが揃い、ルート CI（`.github/workflows/ci.yml`）が libsekka・fcitx5-sekka・commitlint・tools-tests・e2e を回す。
- **Recent activity**: 直近の milestone M006〜M010 はすべて 2026-11-28 前後。M006 は 0.7.1 の版上げ、M008 に 0.7.2 の版上げ（T002）、M009 は Rust toolchain の固定、M010（`31a4d88`・`2592770`）は SandS と sticky shift と新 C ABI `sekka_context_set_key_options`。2026-11-20 以降の変更の大半は `.project/`（345 件）、次いで libsekka（33）・fcitx5-sekka（27）・e2e（17）。

## Finding: 公開 v0.7.2 タグには新 C ABI が無く、M010 の fcitx5-sekka をそのまま出すと公開 CI が落ちる

- **Claim**: 公開 libsekka の `v0.7.2` タグは `1170ecc`（M009 の toolchain 固定まで）を指し、M010 の `31a4d88` は未公開。一方 fcitx5-sekka は `sekka_context_set_key_options` を呼び（`fcitx5-sekka/src/sekka.cpp:864`、`fcitx5-sekka/test/key_options_test.cpp`）、公開 fcitx5-sekka の CI は `bin/sekka_version.sh` が読む `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`（`fcitx5-sekka/CMakeLists.txt:28`）の `v0.7.2` を checkout してビルドする（`fcitx5-sekka/.github/workflows/ci.yml`）。このまま fcitx5-sekka だけ出すとリンク時に未定義シンボルになる。
- **Source**: `git ls-remote --tags libsekka-public`（v0.7.2 → 1170ecc）、`git rev-parse pub/libsekka`（1170ecc）、`git log mirror/libsekka..HEAD -- libsekka`（31a4d88 のみ）、`git log mirror/fcitx5-sekka..HEAD -- fcitx5-sekka`（2592770 のみ）
- **Confidence**: high
- **Why it matters here**: 公開の順序（libsekka を出してタグ → fcitx5-sekka）と、`GITHUB_ACTION_BUILD_SEKKA_VERSION` を新しい版に上げることが M011 の必須作業になる。

## Finding: fcitx5-sekka の libsekka 下限は 29 行目で `sekka>=0.7.1`、新 ABI を持たない版も通してしまう

- **Claim**: `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.7.1)` は `fcitx5-sekka/CMakeLists.txt:29`（brief の「26 行目」ではない。26〜28 行目はその説明コメントと CI 用の版の行）。0.7.1・公開 0.7.2 は configure を通るが `sekka_context_set_key_options` を持たないので、失敗が configure でなくリンク時に出る。M006 は同じ理由で下限を上げている（`f6e2201`）。
- **Source**: `fcitx5-sekka/CMakeLists.txt:26-29`、`git show --stat f6e2201` の件名
- **Confidence**: high
- **Why it matters here**: 版上げでは `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限の3か所を一緒に動かす必要がある。

## Finding: 手元の `.sekka-prefix` の libsekka.so.0.7.2 は既に新 ABI を含み、「0.7.2」が2種類の ABI を指している

- **Claim**: 主リポジトリの `.sekka-prefix/lib/libsekka.so.0.7.2`（11-29 01:05 ビルド）は `sekka_context_set_key_options` を定義し、`sekka.pc` は `Version: 0.7.2`。公開 v0.7.2 にはその関数が無い。cargo-c の SONAME は `libsekka.so.0.7`（0.x では major.minor）なので、0.8.0 に上げると SONAME が `libsekka.so.0.8` に変わり、fcitx5-sekka の再リンクが要る（旧 `.so.0.x` は prefix に残り続けている：0.1〜0.7）。
- **Source**: `readelf -d`・`nm -D` を `/home/yuta/Documents/sekka-fcitx5/.sekka-prefix/lib/libsekka.so.0.7.2` に実行、`ls .sekka-prefix/lib`
- **Confidence**: high
- **Why it matters here**: 0.7.x のまま（例 0.7.3）にすると SONAME は変わらず、新 ABI を必要とする fcitx5-sekka が古い 0.7 の .so に実行時リンクされうる。0.8.0 か 0.7.3 かの判断材料になる。

## Finding: `sekka_get_version` は Cargo の版をそのまま返し、版の文字列を固定するテストは無い

- **Claim**: `static VERSION = concat!(env!("CARGO_PKG_VERSION"), "\0")`（`libsekka/src/capi.rs:734`）。capi.rs のテスト（1972 行）は `CARGO_PKG_VERSION` と比べるだけ、GoogleTest（`fcitx5-sekka/test/basic_test.cpp:36-40`）は非 NULL・非空だけ。e2e・tools に版の文字列を固定するテストは無い（`git grep` で `sekka_get_version|PROJECT_VERSION|modversion` を e2e・test・tools に対して検索）。アドオンの `Version=` は `@PROJECT_VERSION@` から生成（`fcitx5-sekka/src/sekka-addon.conf.in.in:4`）。
- **Source**: 上記ファイルと行、`git grep` の結果
- **Confidence**: high
- **Why it matters here**: 版上げで既存テストの期待値を直す必要は無い。逆に言えば、版上げが正しいことを示す既存テストも無く、Verify は `grep`／`pkg-config --modversion`／`git ls-remote` などで作る必要がある。

## Finding: 版はモノレポ内の決まった5か所にあり、それ以外に版の記述は無い

- **Claim**: `git grep -E '0\.7\.[0-9]'`（libsekka・fcitx5-sekka・e2e・tools・.github・flake.nix・PUBLISHING.md・CLAUDE.md、Cargo.lock 除く）の結果は `libsekka/Cargo.toml:3`、`fcitx5-sekka/CMakeLists.txt:2,28,29`、metainfo の `<release>` 行（17〜19 行）、PUBLISHING.md の例示（81・84・88 行、`v0.7.0`）だけ。これに `libsekka/Cargo.lock:666-667` の `name = "sekka" version = "0.7.2"` が加わる。README（日英とも）に版番号は無い。CHANGELOG は無い。
- **Source**: 上記 `git grep`、`grep -n -A2 'name = "sekka"' libsekka/Cargo.lock`
- **Confidence**: high
- **Why it matters here**: 過去の版上げタスク（`4e799ac` の Files 一覧）と同じ5ファイルで足りる。

## Finding: 公開は `tools/mirror.sh` による commit 単位の再生で、未公開分は両サブツリーとも1コミットずつ

- **Claim**: `pub/libsekka` = `libsekka-public/master` = 1170ecc、`pub/fcitx5-sekka` = `fcitx5-sekka-public/master` = 0255f11（同期済み）。`mirror/libsekka`・`mirror/fcitx5-sekka` タグはともに dbed14a（M009 のマージ）。未公開は libsekka が `31a4d88`、fcitx5-sekka が `2592770` で、どちらも件名が日本語なので `--messages <dir>/<完全な SHA>.txt` が無いと `tools/mirror.sh` は再生前に止まる（`tools/mirror.sh` 冒頭のコメント）。過去の公開の英語件名は `chore(libsekka): release 0.7.2` のような形（`git log pub/libsekka`）。版上げのコミットが入ればそれも再生対象になり、英語メッセージが要る。
- **Source**: `git rev-parse pub/* */master`、`git log mirror/<name>..HEAD -- <name>`、`tools/mirror.sh:1-25`、`PUBLISHING.md`「公開の順序とタグ」
- **Confidence**: high
- **Why it matters here**: 公開の手順（libsekka push → 公開 libsekka に `v<版>` を refspec で付与 → fcitx5-sekka push → `v<版>` → `mirror/*` を origin に push）はネットワーク書き込みを伴い、pipeline の task Verify では実行できない。どこまでを milestone の成果物に含めるかを define で決める必要がある。

## Finding: fcitx5-sekka の C ABI 宣言は手書きで、cbindgen のヘッダは使われていない

- **Claim**: `fcitx5-sekka/src/sekka.h:34-39` のコメントが、cbindgen 生成ヘッダは参照されず手で同期すると明記。`sekka_context_set_key_options` の宣言は 66 行目にある。
- **Source**: `fcitx5-sekka/src/sekka.h:34-67`、`libsekka/cbindgen.toml`
- **Confidence**: high
- **Why it matters here**: 版上げそのものは宣言に触れないが、公開後に外部利用者が cbindgen ヘッダを使う場合の整合は別に確かめる必要がある（今回の範囲かどうかは未定）。

## Apparent intent

- 推測: M011 は M010 の SandS・sticky shift を公開利用者に届けるための「版上げ＋公開」milestone で、M006（0.7.1）・M008 T002（0.7.2）と同じ型の作業になる — 根拠は同型の過去コミット `f6e2201`・`4e799ac` と、未公開の M010 コミット。
- 推測: C ABI に関数を足しただけ（既存関数の変更なし）なので、0.x の semver では minor 相当の 0.8.0 が自然 — 根拠は `sekka.h` の差分が追加のみであることと、cargo-c の SONAME 規則（0.x は major.minor）。

## Open questions for define

- 版は 0.8.0 か 0.7.3 か。0.8.0 なら SONAME が `libsekka.so.0.8` になり、新 ABI を要る fcitx5-sekka が古い .so に結び付くことを防げる。
- fcitx5-sekka も同じ版（0.8.0）にそろえるか。これまでは両サブツリーをそろえてきた。
- `pkg_check_modules` の下限を新しい版（例 `sekka>=0.8.0`）に上げるか。
- 公開（`tools/mirror.sh --push`、公開リポジトリへのタグ push、`mirror/*` の origin push）を milestone の中で行うか、ship 後にユーザーが手で行うか。ネットワーク書き込みなので task Verify では確かめられない。
- metainfo の `<release>` の日付を何日にするか（公開する日か、版上げを land する日か）。

## Blocked areas

- fcitx5-sekka の cmake ビルド・ctest と e2e は実行していない（隔離 fcitx5 の起動と libsekka の cinstall がこの調査の範囲外）。新 ABI に対する GoogleTest・e2e の通過は M010 の記録に依る。
- `.project/archive/` は brief の除外規則により読んでいない（M006・M008 の版上げの PLAN・task の詳細は git のコミットからのみ把握）。
