# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

## T008 — 版上げの道具に windows-sekka/Cargo.lock の sekka の版を合わせる処理を足し、libsekka と fcitx5-sekka を 0.14.0 に上げる（タグ v0.13.0 は据え置き）: pass

検査方式: orchestrator が書く verify-only。証拠は landing 6c87ade5b9e2dcf7d5e871c9b66ac1acb01830f5（base 0d9caa116db50836c5e0e499be96debe8172169e）の orchestrator の isolated Verify（sidecar gsd-path-verify/task-t008-verify、exit 0、`build_state.py verify-lookup` が同じコマンド・同じコミットで `reuse: true` を返す ledger の記録）と、`git diff --name-status 0d9caa1 6c87ade` の範囲の確かめ。

- ✅ T008/AC1 — Verify（exit 0）が版の文字列を確かめて通った。diff でも `libsekka/Cargo.toml:3` `version = "0.14.0"`、`libsekka/Cargo.lock:667` と `windows-sekka/Cargo.lock:209` の `sekka` が 0.14.0、`fcitx5-sekka/CMakeLists.txt:2` `VERSION 0.14.0`・`:28` `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.14.0`・`:29` `sekka>=0.14.0`、metainfo の `<release version="0.14.0"`、`fcitx5-sekka/flake.nix:7` の `v0.14.0`、SONAME の行（`libsekka/README.md:166`・`README.en.md:192`・`.github/ci/packages.sh:158`・`fcitx5-sekka/packaging/nfpm.yaml:16`）が `libsekka.so.0.14`。windows-sekka の git 依存のタグは `tip/Cargo.toml:36`・`server/Cargo.toml:18`・`tsf-testhost/Cargo.toml:16` とも `v0.13.0` のまま（N9）。Linux での `cargo metadata --locked` は Verify の中で通った。
- ✅ T008/AC2 — `tools/tests/test_bump_version.py` に windows-sekka/Cargo.lock の書き換え・項が無いときの誤り・ファイルが無いときの飛ばしの3テストが足され、Verify の `tools/tests` が全部通った（exit 0）。既存のテストの期待値は diff で変わっていない。
- ✅ T008/AC3 — Verify の記録で cinstall が `sekka v0.14.0` を作り、fcitx5-sekka の GoogleTest が 127/127 通り（ledger の出力「100% tests passed, 0 tests failed out of 127」）、`sekka.so` が `libsekka.so.0.14` を要求することを Verify が確かめた。
- ✅ T008/IF1 — Interface contract は `None`。diff は declared files と task file の Log・記録欄だけ（`fcitx5-sekka/flake.lock` の削除は bump_version.py の既定の動作で declared files に入っている）。

Warnings (non-blocking):
- SC8 の「Windows の CI が `--locked` で通る」は Linux の `cargo metadata --locked` で確かめただけで、windows-latest の CI は wave 2・3 の head でまだ走っていない（scratch PR #26 で回す）。最終レビューで CI の結果を確かめる。
- wave 2 のレビューの警告: README の C ABI の節の型名 `SekkaContextFfi` と、cbindgen のヘッダの `SekkaSekkaContextFfi`（`libsekka/cbindgen.toml:10` の `prefix = "Sekka"`）の食い違いは未解決で、作者の判断待ち。

Contract violations (blocking):
- none

## Intent coverage

### SC8 — libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、`windows-sekka/Cargo.lock` の sekka の版も同じ版に合って Windows の CI が `--locked` で通る（`tools/bump_version.py` がこれを書き換える。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く）。libsekka の日英の README に C ABI の節があり、この milestone で足した関数と M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が同じ内容で書かれている。: pass
- ✅ 版の分は T008/AC1〜AC3 の Verify（exit 0）と diff で確かめた。README の C ABI の節は wave 2 の T006 で確かめ済み（`.project/review/wave-2.cycle1.md`）。Windows の CI の `--locked` は未着で、最終レビューで確かめる。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: Windows CI on the wave 2–3 head is pending; README type name vs cbindgen header awaits the author's ruling.
