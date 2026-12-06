# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 版の場所 — `fcitx5-sekka/CMakeLists.txt:2`（`project`）・`:28`（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）・`:29`（`pkg_check_modules` の下限）、`fcitx5-sekka/flake.nix:7`、metainfo の `<releases>` の先頭（`:17`）。README・release-notes・`e2e/`・`tools/tests` に版の文字列は無い（evidence-codebase.md、INTENT SC1、「1. (a)」「3. (a)」「5. (a)」2026-12-06）
- lock — `nix flake lock ./fcitx5-sekka` で作り直す。公開 libsekka `v0.12.1`＝`0fa5c3a97b3ad67dbfa9149e98476af2839e600a`。inspect の試しで変化は libsekka の節の `lastModified`・`narHash`・`rev`・`ref` の4行だけ、`check_libsekka_tag.sh` は 0、lock のとおりの `nix build` は成功（INTENT SC2・E3・E4、「4. (a)」、evidence-codebase.md）
- nFPM の依存 — `GITHUB_ACTION_BUILD_SEKKA_VERSION` を `bin/sekka_version.sh` が読み、`build-packages.sh` が `SEKKA_LIB_VERSION` として `libsekka >= <版>` にするので、`nfpm.yaml` は変えない（evidence-codebase.md）
- 文書 — README・release-notes・`PUBLISHING.md` は変えない。DOCS-AUDIT #42〜#44 は fix-code として公開で解消（INTENT Scope: out、「2. (a)」「6. (a)」）
- 公開 — ship と merge の後の手作業。milestone の中で公開リポジトリへ push・タグを付けない（INTENT N1）
- 検証の安全・言語・project Verify — M019 と同じ（INTENT Constraints・N3）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に1つの task。T001 が fcitx5-sekka の版の4ファイル（`CMakeLists.txt`・`flake.nix`・`flake.lock`・metainfo）。
- **Pitfalls → tasks**: `flake.lock` は手で書かず `nix flake lock` で作る（ネットワーク）→ T001。lock のほかの節（nixpkgs・fenix）を動かさない → T001 の Verify で base の lock と比べる。`readelf` は `LC_ALL=C`。スクリプトはガードの都合で `./bin/...` で呼ぶ。`finish` は未コミットの isolate で Verify を走らせるので、HEAD との `git diff --quiet` は使わず、固定の base SHA と比べる（M019 の T001 の Log）。

## User rulings

- 「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」（2026-12-06、M020 の目的・#42〜#44・下限・lock・metainfo の日付・PUBLISHING）
- 「端と禁止事項: 全部おすすめ approve」（2026-12-06）
- alignment queue: #42〜#44 は「2. (a)」（fix-code、M020 で fcitx5-sekka 0.12.1 を出す）で既にこの milestone の範囲と裁定されたので、T001 に入れる
