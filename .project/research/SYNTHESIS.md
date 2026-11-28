# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版 — 両サブツリーとも 0.8.0。libsekka の SONAME は cargo-c の規則で `libsekka.so.0.8` になる（INTENT SC1・SC2、「1: a（0.8.0） 2: a（そろえる）」、evidence-codebase.md の「手元の `.sekka-prefix` の libsekka.so.0.7.2 は既に新 ABI を含み…」）
- 書き換える所 — `libsekka/Cargo.toml:3`・`libsekka/Cargo.lock` の `sekka` の項・`fcitx5-sekka/CMakeLists.txt:2,28,29`・metainfo の `<releases>` の先頭。M006（`f6e2201`）・M008 T002（`4e799ac`）と同じファイル。版の文字列を固定するテストは無い（evidence-codebase.md）
- 下限 — `pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`（INTENT SC2、「3: a（>=0.8.0）」）
- metainfo の日付 — 版上げの task が bound branch に land した日（INTENT SC2、「5: a（取り込む日）」）
- 公開 — ship と merge の後の手作業。milestone の中では push もタグも付けない（INTENT Scope: out、「4: a（ship 後に手で）」）
- 検証の安全・言語・project Verify — M010 と同じ（INTENT Constraints・N4）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が4ファイルの版を 0.8.0 にし、project Verify の後に `pkg-config`・`readelf` で SONAME と `sekka.so` の結び付きを確かめる。
- **Pitfalls → tasks**: SONAME が変わるので fcitx5-sekka は libsekka の cinstall の後に再ビルドが要る → T001（project Verify の順で確かめる）。`GITHUB_ACTION_BUILD_SEKKA_VERSION` の行の形を変えると `bin/sekka_version.sh` が読めない → T001（N2）。

## User rulings

- 「1: a（0.8.0） 2: a（そろえる） 3: a（>=0.8.0） 4: a（ship 後に手で） 5: a（取り込む日） #9 accept-drift, #10 accept-drift」（2026-11-29、define）
- 「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」（2026-11-29、define）
- 「approve」（2026-11-29、define の INTENT 承認）

## Still unknown

- なし
