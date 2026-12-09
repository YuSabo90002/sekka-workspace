# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 2

## T008 — 版上げの道具に windows-sekka/Cargo.lock の sekka の版を合わせる処理を足し、libsekka と fcitx5-sekka を 0.14.0 に上げる（タグ v0.13.0 は据え置き）: pass

検査方式: orchestrator が書く verify-only。証拠は landing 6c87ade5b9e2dcf7d5e871c9b66ac1acb01830f5（base 0d9caa116db50836c5e0e499be96debe8172169e）の orchestrator の isolated Verify（sidecar gsd-path-verify/task-t008-verify、exit 0、`build_state.py verify-lookup` が同じコマンド・同じコミットで `reuse: true` を返す ledger の記録）と、`git diff --name-status 0d9caa1 6c87ade` の範囲の確かめ。

- ✅ T008/AC1 — Verify（exit 0）が版の文字列を確かめて通った。diff でも `libsekka/Cargo.toml:3` `version = "0.14.0"`、`libsekka/Cargo.lock:667` と `windows-sekka/Cargo.lock:209` の `sekka` が 0.14.0、`fcitx5-sekka/CMakeLists.txt:2` `VERSION 0.14.0`・`:28` `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.14.0`・`:29` `sekka>=0.14.0`、metainfo の `<release version="0.14.0"`、`fcitx5-sekka/flake.nix:7` の `v0.14.0`、SONAME の行（`libsekka/README.md:166`・`README.en.md:192`・`.github/ci/packages.sh:158`・`fcitx5-sekka/packaging/nfpm.yaml:16`）が `libsekka.so.0.14`。windows-sekka の git 依存のタグは `tip/Cargo.toml:36`・`server/Cargo.toml:18`・`tsf-testhost/Cargo.toml:16` とも `v0.13.0` のまま（N9）。Linux での `cargo metadata --locked` は Verify の中で通った。
- ✅ T008/AC2 — `tools/tests/test_bump_version.py` に windows-sekka/Cargo.lock の書き換え・項が無いときの誤り・ファイルが無いときの飛ばしの3テストが足され、Verify の `tools/tests` が全部通った（exit 0）。既存のテストの期待値は diff で変わっていない。
- ✅ T008/AC3 — Verify の記録で cinstall が `sekka v0.14.0` を作り、fcitx5-sekka の GoogleTest が 127/127 通り（ledger の出力「100% tests passed, 0 tests failed out of 127」）、`sekka.so` が `libsekka.so.0.14` を要求することを Verify が確かめた。
- ✅ T008/IF1 — Interface contract は `None`。diff は declared files と task file の Log・記録欄だけ（`fcitx5-sekka/flake.lock` の削除は bump_version.py の既定の動作で declared files に入っている）。

Warnings (non-blocking):
- SC8 の「Windows の CI が `--locked` で通る」は、run 48321535242（head 09b33e2、T008 を含む）の windows-sekka ジョブで `--locked` の clippy・metadata・build が通った。T009 の後の head の CI は、次の push で確かめる。
- wave 2 のレビューの警告（README の型名とヘッダの食い違い）は、作者の裁定で足した T009 が直した。

Contract violations (blocking):
- none

## T009 — cbindgen の設定を直し、インストールされるヘッダの不透明型を SekkaContextFfi・SekkaDictionaryFfi、公開の定数を SEKKA_ で始まる名前で出し、C でコンパイルできることを CI で確かめる: pass

検査方式: orchestrator が書く verify-only。証拠は landing 92d7c91e503146e1fd9ac9c0350159b69fc08536（base 5b6e53131cdfea8126959f1a32c800b5966b66e0）の orchestrator の isolated Verify（sidecar gsd-path-verify/task-t009-verify、exit 0、ledger に記録）と `git diff 5b6e531 92d7c91`（変更は `libsekka/cbindgen.toml`・`libsekka/tests/c/header_check.c`・`.github/workflows/ci.yml` と task file の Log・記録欄だけ）。

- ✅ T009/AC1 — Verify（exit 0）が新しい一時の prefix に `cargo cinstall` したヘッダで `typedef struct SekkaContextFfi SekkaContextFfi;`・`typedef struct SekkaDictionaryFfi SekkaDictionaryFfi;` の行、`SekkaSekka` の不在、`#define` がすべて `SEKKA_` で始まること、`SEKKA_PREEDIT_EMPTY`・`SEKKA_DICT_OK` の存在を確かめて通った。diff の `libsekka/cbindgen.toml` は `prefix = "Sekka"` を外し、`exclude` に内部の定数11個を並べた。
- ✅ T009/AC2 — Verify が `libsekka/tests/c/header_check.c`（`SekkaContextFfi`・`SekkaDictionaryFfi`・`SEKKA_DICT_OK`・`SEKKA_PREEDIT_EMPTY` を使う）を `cc -std=c11 -Wall -Wextra -Werror -fsyntax-only` でインストールされたヘッダに対して検査して通った。
- ✅ T009/AC3 — `.github/workflows/ci.yml` の fcitx5-sekka（C++）のジョブの libsekka のインストールの直後に「Check the installed C header」の段があり、同じ C の検査と `SekkaSekka`・`#define Sekka[A-Z]`・`SEKKA_` 以外の `#define` の不在を grep で確かめる（diff の ci.yml 50〜57行目）。他の段・ジョブは変わっていない。
- ✅ T009/AC4 — Verify が libsekka の `cargo test`・`cargo clippy --all-targets -- -D warnings` と、新しいヘッダの libsekka に対する fcitx5-sekka のビルドと GoogleTest（ctest）を通した。C ABI の関数は diff で変わっていない（`capi.rs` は diff に無い）。
- ✅ T009/IF1 — Interface contract は `None`。他の task と受け渡すシンボル・形式は無く、README（T006）と手書きの宣言はすでに `SekkaContextFfi` と書いている。

Warnings (non-blocking):
- 手元の `libsekka/target` は `cbindgen.toml` の変更を見ないため、主のチェックアウトで `cargo cinstall` すると古いヘッダが出うる（task の Log）。CI と Verify は新しい worktree なので影響しない。

Contract violations (blocking):
- none

## Intent coverage

### SC8 — libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、`windows-sekka/Cargo.lock` の sekka の版も同じ版に合って Windows の CI が `--locked` で通る（`tools/bump_version.py` がこれを書き換える。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く）。libsekka の日英の README に C ABI の節があり、この milestone で足した関数と M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が同じ内容で書かれている。: pass
- ✅ 版の分は T008/AC1〜AC3 の Verify（exit 0）と diff で確かめた。README の C ABI の節は wave 2 の T006 で確かめ済み（`.project/review/wave-2.cycle1.md`）。README の C ABI の節と同じ名前でヘッダが出ることは T009/AC1・AC2 で確かめた。Windows の CI の `--locked` は run 48321535242 の windows-sekka ジョブで `cargo clippy --workspace --all-targets --locked`・`cargo metadata --locked`・`cargo build --workspace --locked` が通った（同じジョブのテストの1件の失敗は wave 2 の範囲で、別に扱う）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: the windows-sekka Windows job of run 48321535242 failed one TIP pipe test (e10, wave 2 scope), handled separately; README type name vs header fixed by T009.
