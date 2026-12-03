# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版 — 両サブツリーとも 0.12.0。libsekka の SONAME は cargo-c の規則で `libsekka.so.0.12` になる（INTENT SC1・SC2、「1. (a)」）
- 書き換える所 — `libsekka/Cargo.toml:3`・`libsekka/Cargo.lock:667`（`name = "sekka"` の項）・`fcitx5-sekka/CMakeLists.txt:2,28,29`・`fcitx5-sekka/flake.nix:7`・metainfo の `<releases>` の先頭。M015（`.project/archive/015-version-0-11-0/`）と同じファイルに、M016 で増えた flake.nix のタグを足したもの。flake.nix のタグと `GITHUB_ACTION_BUILD_SEKKA_VERSION` の一致は `fcitx5-sekka/bin/check_libsekka_tag.sh` が確かめ、tools/tests（`tools/tests/test_fcitx5_sekka_flake.py`）が実際のツリーで呼ぶ（evidence-codebase.md）
- 下限 — `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`（INTENT SC2、「1. (a)」）
- SONAME の記述 — `libsekka/README.md:66`・`libsekka/README.en.md:77`・`fcitx5-sekka/packaging/nfpm.yaml:14`・`.github/ci/packages.sh:15,145` を `libsekka.so.0.12` に直す。経緯の文（`libsekka/README.md:242`・`README.en.md:260`・`PUBLISHING.md:96`）は変えない（INTENT SC4・E5・N7、「2. (a)」）
- metainfo の日付 — 版上げの task が bound branch に land した日。release-notes は変えない（INTENT SC2、「4. (a)」）
- 公開 — ship と merge の後の手作業。milestone の中では push・タグ・`fcitx5-sekka/flake.lock` の作成をしない。DOCS-AUDIT #17〜#30 は公開まで accept-drift（INTENT Scope: out・N5、「3. (a)」）
- 検証の安全・言語・project Verify — M016 と同じ（INTENT Constraints・N4）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が9ファイルの版と SONAME の記述を 0.12.0 にし、project Verify（flake のビルドを含む）の後に `pkg-config`・`readelf` で SONAME と `sekka.so` の結び付きを、開発環境の prefix と flake の出力の両方で確かめる。
- **Pitfalls → tasks**: SONAME が変わるので fcitx5-sekka は libsekka の cinstall の後に再ビルドが要る → T001（project Verify の順で確かめる）。flake.nix のタグを CMake の版と別にすると `check_libsekka_tag.sh` と tools/tests が落ちる → T001（SC2）。`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えると `bin/sekka_version.sh`・`check_libsekka_tag.sh` が読めない → T001（N2）。M011 T001 の Log: `readelf` はロケールで訳語を出すので Verify では `LC_ALL=C` を付ける → T001。M016 T001 の Log: 未コミットの isolate では `git archive HEAD` が新しい変更を含まないので、サブツリーだけのツリーの flake のビルドは project Verify（コミット後）に任せる → T001。

## User rulings

- 「版上げ」（2026-12-04、define の目標）
- 「1. (a) 2. (a) 3. (a) 4. (a)」（2026-12-04、define の範囲と DOCS-AUDIT #17〜#30 の裁定）
- 「端と禁止事項: 全部おすすめ approve」（2026-12-04、define）

## Still unknown

- なし
