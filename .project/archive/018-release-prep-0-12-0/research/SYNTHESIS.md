# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- ロック待ちの場所 — libsekka の `UserDict::open_with`（`libsekka/src/dictionary/user_dict.rs:198`）の `sled::open` を、ロックを取れなかったときだけ繰り返す開き方に替える。fcitx5-sekka は `sekka_user_dict_new` → `UserDict::open` を通るので、設定の保存での開き直し（`fcitx5-sekka/src/sekka.cpp:615-624`）も同じ開き方になり、`fcitx5-sekka/src/` は変えない（INTENT SC1・Scope: out、「1. (a)」）
- 待ち方 — sled 0.34.7 はロックを取れないと `Io` エラー（`could not acquire lock on …`、`WouldBlock`）をすぐ返し、待つ API が無い（`config.rs:579-606`）。そのエラーのときだけ短い間隔で開き直し、合計 1 秒で諦めて今と同じ `DictError::BackendError` を返す。ほかのエラーは待たない（INTENT SC1・E1・E2・N1・N2、evidence-codebase.md）
- テスト — 閉じた直後に開き直すのは `user_dict.rs` の 11 件（補助 `write_v13_dictionary`・`raw_snapshot` を含む）、`libsekka/bin/sekka-dict-tool.rs` の 3 件（`:848`・`:882`・`:911` 付近）、`libsekka/src/capi.rs:6460` の 1 件。テストの補助の生の `sled::open` も同じ待ち方を通す（INTENT SC2・N3）
- .deb のファイル名 — `build-packages.sh` の `release="1~ubuntu${VERSION_ID}"`（libsekka `:59`、fcitx5-sekka `:73`）はそのままにし、nFPM の `--target` にディレクトリでなく `~` を含まないファイル名（`…_<版>-1.ubuntu${VERSION_ID}_amd64.deb`）を渡す。`release.yml` は `dist/*.deb` の glob なので変えない（INTENT SC3・N4、「2. (a)」）
- 文書 — README 日英（`libsekka/README.md:119,134`・`README.en.md:132,147`・`fcitx5-sekka/README.md:282,299`・`README.en.md:324,342`）・両 `release-notes.md`（`:9`・`:16`）・`tools/tests/test_readme_install.py:154`・`.github/ci/packages.sh:164-165` を `.` の名前に合わせる。`nfpm.yaml` の `SEKKA_RELEASE` の説明は変えない（INTENT SC4・E6、DOCS-AUDIT #31〜#36 fix-doc）
- flake.lock — 公開 libsekka の `v0.12.0` は `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`。`nix flake lock ./fcitx5-sekka` で作り、`check_libsekka_tag.sh` で確かめる（`PUBLISHING.md:94-112`、INTENT SC5、「4. (a)」）。下書きの作業ツリーで lock と確認が通ることを inspect が確かめた（DOCS-AUDIT.md）
- 版・Cachix・公開 — 版は上げない。`nix.yml` は変えない。公開は ship と merge の後の手作業（INTENT Scope: out、「3. (b)」「4. (a)」）
- 検証の安全・言語・project Verify — M017 と同じ（INTENT Constraints・N7）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの独立した task。T001 が libsekka の開き方とテスト（`libsekka/src`・`libsekka/bin`）、T002 が配布の準備（.deb のファイル名・文書・`tools/tests`・`fcitx5-sekka/flake.lock`）。ファイルは重ならない。
- **Pitfalls → tasks**: ロックの残りはテストで必ず再現できない → T001 は「別のハンドルが少し後に放す」回帰テストと CPU を絞った繰り返しで確かめる。sled の I/O エラーは `kind: Other` の Custom で包まれているので、ロックの失敗の見分けは文言か `raw_os_error`（EWOULDBLOCK）で行い、ほかのエラーを待たない → T001。`readelf`・`dpkg` の出力はロケールで変わる → `LC_ALL=C`。コンテナのビルド（`.github/ci/packages.sh`）は podman を使い重い → T002 だけが走らせる。`nix flake lock` はネットワークを使う → T002。

## User rulings

- 「1. (a) 2. (a)」（2026-12-04、v0.12.0 の公開の後の手当てと M018 の範囲）
- 「1. (a) 2. (a) 3. (b) 4. (a)」（2026-12-04、define の範囲と DOCS-AUDIT #18・#21・#31〜#40 の裁定）
- 「端と禁止事項: 全部おすすめ approve」（2026-12-04、define）

## Still unknown

- なし
