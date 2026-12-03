# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版 — 両サブツリーとも 0.11.0。libsekka の SONAME は cargo-c の規則で `libsekka.so.0.11` になる（INTENT SC1・SC2、「(a) 0.11.0」「. (a)」（1. そろえる））
- 書き換える所 — `libsekka/Cargo.toml:3`・`libsekka/Cargo.lock:667`（`name = "sekka"` の項）・`fcitx5-sekka/CMakeLists.txt:2,28,29`・metainfo の `<releases>` の先頭。M011（`.project/archive/011-version-0-8-0/`）と同じファイル。版の文字列を固定するテストは無い（evidence-codebase.md）
- 下限 — `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`（INTENT SC2、「2. (a)」）
- metainfo の日付 — 版上げの task が bound branch に land した日（INTENT SC2、「3. (a)」）
- 公開 — ship と merge の後の手作業。milestone の中では push もタグも付けない（INTENT Scope: out、「4. (a)」）
- README の直し — DOCS-AUDIT #15（`libsekka/README.md:140`）・#16（`libsekka/README.en.md:155`）を fix-doc で直す。根拠は `libsekka/src/context.rs:2272`「This departs from upstream sekka」（INTENT SC4、「2. #15 fix-doc, #16 fix-doc」）
- 検証の安全・言語・project Verify — M014 と同じ（INTENT Constraints・N4）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が4ファイルの版を 0.11.0 にし、libsekka README 日英の1文ずつを直し、project Verify の後に `pkg-config`・`readelf` で SONAME と `sekka.so` の結び付きを確かめる。
- **Pitfalls → tasks**: SONAME が変わるので fcitx5-sekka は libsekka の cinstall の後に再ビルドが要る → T001（project Verify の順で確かめる）。`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えると `bin/sekka_version.sh` が読めない → T001（N2）。M011 T001 の Log: `readelf` はロケールで訳語を出すので Verify では `LC_ALL=C` を付ける → T001。

## User rulings

- 「(a) 0.11.0」（2026-12-03、define の目標）
- 「. (a) 2. (a) 3. (a) 4. (a) 端と禁止事項: 全部おすすめ approve」（2026-12-03、define）
- 「2. #15 fix-doc, #16 fix-doc」（2026-12-03、define の DOCS-AUDIT の裁定）

## Still unknown

- なし
