# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-11（Audited HEAD af0ddd732b159f8b96dac93bb66358e61adcce95、verify sidecar `inspect-codebase` で実行）
Checks run:
- `nix develop <sidecar> --offline -c cargo --version` → `cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13)`、`rustc 1.96.0-nightly (03749d625 2026-03-14)`（fenix nightly）。オフライン評価で bootstrap 系 drv の `Cannot build` が出たが shell は起動した（`bash-interactive` は `error (ignored)`）。
- `cd libsekka && cargo test --all --offline` → lib 452 passed / 1 ignored、bin `sekka-dict-tool` 21 passed、`tests/realtime_guide.rs` 14、`tests/romaji_debt.rs` 3、`tests/slash_separator.rs` 18 passed、失敗 0。
- `cd libsekka && cargo clippy --all-targets --offline -- -D warnings` → 警告なしで完了。
- `cd libsekka && cargo fmt --check` → 差分なし。
- `cargo cinstall --offline --release --prefix=$SEKKA_PREFIX --libdir=lib` → 成功（sidecar の `.sekka-prefix/`）。
- `cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build --parallel && ctest --output-on-failure` → 85/85 passed。
- pytest E2E（`e2e/`）は**未実行**: 隔離 fcitx5 と dbus-daemon の起動が要るため、ユーザー制約に従い実行しない。静的に `def test_` 177 本、`xfail(strict=True)` 1 本を確認。
- 静的比較: `capi.rs` の `extern "C" fn sekka_*` 集合と `fcitx5-sekka/src/sekka.h` の宣言集合を `diff` → 一致（30 関数）。

## Map

- **Stack**: Rust 2021 crate `sekka` 0.6.0（`libsekka/Cargo.toml`、crate-type cdylib/staticlib/rlib、依存 sled 0.34・strsim・serde/serde_json・memmap2・encoding_rs、dev: criterion・tempfile）。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.6.0（`fcitx5-sekka/CMakeLists.txt`、Fcitx5Core ≥ 5.1.13、Fcitx5ModuleNotifications、pkg-config `sekka>=0.1`、gettext、GTest、`-Wall -Wextra -Werror`）。E2E は Python pytest + jeepney（`e2e/`）。開発環境は Nix flake（`flake.nix`: nixpkgs-unstable、fenix latest、cargo-c、cbindgen、cmake、gtest、dbus、gettext、nkf、fcitx5）。CI は GitHub Actions（ルート `.github/workflows/ci.yml` と各サブツリーの `ci.yml`）。
- **Entry points**: fcitx5 が読み込む `sekka.so`（`fcitx5-sekka/src/CMakeLists.txt` の `sekka-module`、`FCITX_ADDON_FACTORY_V2`）。`SekkaEngine::keyEvent` → `SekkaState::keyEvent`（`fcitx5-sekka/src/sekka.cpp:77,469`）が入口。Rust 側は C ABI 30 関数（`libsekka/src/capi.rs:604-1558`）。CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`、マスター辞書の生成・ユーザー辞書の dump）。`examples/` 2 本、`benches/conversion_bench.rs`。
- **Architecture**: libsekka が状態機械（`context.rs` の `SekkaContext`、`ConversionState::{Input,Converting,Selecting}`）、ローマ字→かな（`romaji.rs`/`kana_romaji.rs`）、候補生成・並べ替え（`candidate.rs`・`conversion.rs`）、あいまい検索（`fuzzy.rs` の Jaro-Winkler、`symspell.rs`、`roman_index.rs`）、辞書（`dictionary/`: 不変 mmap マスター辞書 `immutable_dict.rs`/`dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）を持つ。fcitx5-sekka は fcitx5 のキーイベントを `sekka_context_process_key_event` などへ渡し、preedit・候補リスト（`sekkacandidatelist.cpp`）・auxUp のガイド・通知を fcitx5 の UI に写すだけの薄い層。辞書パスの解決は `sekkadictpath.cpp`（fcitx::StandardPaths）。ヘッダは cbindgen 生成ではなく手書きの `fcitx5-sekka/src/sekka.h`。
- **Conventions**: コミットは Conventional Commits（ルート CI の commitlint ジョブ、PR 時のみ）で、モノレポの件名は日本語、スコープは GSD のフェーズ番号（`feat(16-03): …`）かサブツリー名。**ソースのコメント・テスト名は英語**（`libsekka/src`・`fcitx5-sekka/src` はほぼ英語、`e2e/` は日本語。`7e8740c`/`88aa5b1`/`d81e61e` で英訳）。コメントに決定 ID（D-NNN、CR-01、WR-01 等）を書いて根拠をたどれるようにする。Rust: clippy `-D warnings`・rustfmt、`unsafe` は `capi.rs`（199 箇所）と mmap 作成 1 箇所（`immutable_dict.rs:63`）、FFI は `catch_unwind`（33 箇所）。単体テストは各モジュール末尾の `#[cfg(test)]`、統合テストは `libsekka/tests/`。C++: `.clang-format`/`.clang-tidy`、GTest。E2E: 隔離 dbus-daemon と専用 HOME/XDG を `conftest.py` が起動前に検査（`assert_isolation_invariants`）。SPDX ヘッダ（GPL-3.0-or-later）。
- **Maturity**: cargo 508 テスト（lib 452 + bin 21 + 統合 35）と ctest 85 はこの HEAD で全緑。E2E は未実行（上記）。CI には E2E ジョブが無い（3 つの `ci.yml` に pytest が無い）。v0.6.0 がタグ済み（`v0.6.0` = `2bf154c`）、`mirror/libsekka`・`mirror/fcitx5-sekka` は `dbff5fa`、公開ミラーのツリーは HEAD のサブツリーと一致。
- **Recent activity**: 全 869 コミット（2026-03 に 1、2026-09 に 674、2026-10 に 193、2026-11 に 1）。2026-09-28 以降の変更ファイルは `.planning/` 515、`libsekka/` 80、`e2e/` 33、`fcitx5-sekka/` 29。最後の機能作業は v1.5（Phase 14 ローマ字の負債、15 `/` 区切り、16 リアルタイムガイド、2026-10-11〜12）。HEAD `af0ddd7` は GSD Core → GSD Path への切替だけ。

## Finding: C ABI は手書きヘッダと 30 関数で完全一致している

- **Claim**: `libsekka/src/capi.rs` が公開する `sekka_*` 関数 30 個と `fcitx5-sekka/src/sekka.h` の宣言 30 個は名前の集合が一致し、cbindgen/cargo-c の生成ヘッダは fcitx5-sekka のビルドで使われていない。
- **Source**: `diff <(grep -oP 'extern "C" fn \Ksekka_\w+' libsekka/src/capi.rs | sort) <(… fcitx5-sekka/src/sekka.h …)` → 差分なし。`fcitx5-sekka/src/sekka.cpp:6` が `#include "sekka.h"`、`src/CMakeLists.txt` が `CMAKE_CURRENT_SOURCE_DIR` を include。`libsekka/cbindgen.toml:20-26` のコメントが「fcitx5-sekka は手書き宣言を使う」と記す。
- **Confidence**: high（名前の集合のみ。引数型の一致は ctest/E2E の実リンクで間接的に担保）
- **Why it matters here**: C ABI を変えるタスクは `capi.rs` と `sekka.h`（と `sekkacandidatelist.h`・`specs/.../contracts/libsekka-capi.md`）を同時に直す必要がある。生成ヘッダを正と思い込むと宣言のずれを作る。

## Finding: コメント言語の規約（日本語）と現物（英語）が食い違う

- **Claim**: `.specify/memory/constitution.md:43` と `.planning/PROJECT.md:217` は「コメントとコミットメッセージは日本語（MUST）」とするが、`libsekka/src` と `fcitx5-sekka/src` のコメントは英語で書かれている（日本語を含むコメント行は libsekka/src 236 行、fcitx5-sekka/src 1 行、対して `e2e/` 605 行）。英訳は 2026-09-26〜27 のコミット `7e8740c`・`88aa5b1`・`d81e61e` で意図的に行われた。
- **Source**: `grep` による行数、`git log`（上記 3 コミット）、`PUBLISHING.md`（公開ミラーは英語履歴）。
- **Confidence**: high
- **Why it matters here**: 計画者が憲章どおり日本語コメントを書くと、公開ミラーへ日本語が混入する。実際の規約は「公開サブツリーのコード内は英語、e2e と文書・モノレポのコミットは日本語」に見える。define で明示的に確定させる必要がある。

## Finding: 公開ミラーのコミットは英訳されているが、`tools/mirror.sh` はメッセージをそのまま再生する

- **Claim**: `tools/mirror.sh:47-51` はモノレポのコミットメッセージ（`%B`）をそのまま `commit-tree` に渡すが、`pub/libsekka`・`pub/fcitx5-sekka` の件名は英語（例: モノレポ `f20aa46`「style(libsekka): cargo fmt を通す…」↔ 公開 `1e2b94d`「style(libsekka): run cargo fmt …」）。スクリプトに無い英訳工程がどこかで行われている。なお `pub/libsekka` には日本語文字を含む件名が 5 件ある（`07520ac` など、かな文字を引用したもの）。
- **Source**: `tools/mirror.sh`、`git log pub/libsekka`、`git log -1 f20aa46`。ツリーは一致（`HEAD:libsekka` = `pub/libsekka^{tree}`、fcitx5-sekka も同様）。
- **Confidence**: medium（英訳工程がどこにあるかは確認できなかった）
- **Why it matters here**: ship/integration の方式（IMPORT.md Q5 は未決）と公開手順が噛み合わないと、Path の ship 後に誰がどうミラーを押すかが曖昧になる。

## Finding: E2E は CI に載っておらず、この inspect でも走らせていない

- **Claim**: 3 つの CI（ルート、`libsekka/.github`、`fcitx5-sekka/.github`）は cargo fmt/clippy/test、cargo-c、cmake/ctest、commitlint だけで、`e2e/`（177 テスト関数）を実行するジョブは無い。E2E は実機 fcitx5 を隔離 dbus で起動するため、ここでは静的確認のみ。
- **Source**: 各 `ci.yml`、`e2e/conftest.py:1-15`、`e2e/pytest.ini`。
- **Confidence**: high
- **Why it matters here**: 「3 層ゲート（cargo / ctest / pytest）」の 3 層目は手元実行に依存する。Path の task Verify や project Verify に pytest を入れるなら、隔離ハーネスがエージェントの sidecar で安全に動くかを先に決める必要がある（ユーザー制約で今回は不可）。

## Finding: 意図的に赤のまま残した E2E と、合否外のテストがある

- **Claim**: `e2e/test_fuzzy_search.py:180-198` に `xfail(strict=True)` の `test_脱落_Henkaでは変換が上位5件に含まれる` がある（SymSpell 層で `変換` が rank 262 に沈む、D-97「件数無制限」の帰結）。Rust 側の 1 ignored は `user_dict.rs:1494` の計時テスト（`#[ignore = "records timings for SC-006; not a pass/fail gate"]`）。pytest には `record_only` マーカーもある。
- **Source**: 上記ファイル行、`cargo test` の `1 ignored`。
- **Confidence**: high
- **Why it matters here**: 全緑の判定は xfail 1・ignored 1 を含む。SymSpell 層に件数上限を入れる（IMPORT C8）と XPASS で strict xfail が赤になる。

## Finding: Phase 15 WR-02 の修正は空候補の防御枝でも `/` を確定に残し、テストは無い

- **Claim**: `ac0d4a6` は `convert_and_stage` の `held_slash` の復元を `candidates.is_empty()` の分岐前へ移し、空候補の枝でも `/` を `committed_output` に入れるようにした。コミット本文は「公開 API から到達できない枝なのでテストは足さない」とする。
- **Source**: `git show ac0d4a6 -- libsekka/src/context.rs`（現 `context.rs` 1246 行付近）。
- **Confidence**: medium（到達不能性は D-05 に依存し、ここでは証明していない）
- **Why it matters here**: IMPORT B1 の確認対象。挙動は 15-RESEARCH OQ2 の推奨と逆であり、変更するなら define で裁定が要る。

## Finding: `unsafe` は capi.rs 以外にも 1 箇所ある

- **Claim**: 憲章 `.specify/memory/constitution.md:93` は `unsafe` を `capi.rs` に限るが、`libsekka/src/dictionary/immutable_dict.rs:63` に `unsafe { Mmap::map(&file) }` がある（`dict_format.rs:51-53` がこれを唯一の例外として記述）。
- **Source**: `grep -n unsafe libsekka/src/dictionary/*.rs`
- **Confidence**: high
- **Why it matters here**: 憲章は「それ以外の使用は PR レビューで正当性確認」を許しており違反ではないが、計画者が「capi.rs 以外 unsafe ゼロ」を不変条件として verify に書くと誤る。

## Finding: 小さな未使用・名残

- **Claim**: (1) Cargo feature `capi = []` は定義だけで `cfg(feature = "capi")` の使用箇所が無い。(2) `ConversionState::Converting` は「観測されない一時状態」とコメントされ、`context.rs:1308` で一度だけ代入される。(3) ルート `CLAUDE.md` は spec-kit の自動生成スタブ（`# Add commands for` のまま）、`.specify/`・`specs/001-fcitx5-sekka-impl/`・ブランチ `001-fcitx5-sekka-impl`（`44167f2`）は初期の spec-kit 期の名残。(4) `.planning/` は 512 ファイルが追跡されたまま。
- **Source**: `grep -rn 'feature = "capi"' libsekka`（0 件）、`context.rs:41,1308`、`CLAUDE.md`、`git for-each-ref`、`git ls-files .planning | wc -l`。
- **Confidence**: high
- **Why it matters here**: 片付けの候補だが、`specs/.../contracts/libsekka-capi.md` は C ABI 変更時の更新先として現役扱いの可能性がある（IMPORT の制約）。消す前に裁定が要る。

## Finding: Nix 開発環境はオフラインでも起動したが、大量の drv 評価エラーを出す

- **Claim**: `nix develop --offline` は bootstrap 系（stage0-posix、mes-libc、tinycc、bash ソース等）の `Cannot build` を多数出力しつつ、devShell 自体は起動してビルド・テストを完走した。
- **Source**: sidecar での `nix develop … --offline -c …` の出力（scratchpad ログ）。
- **Confidence**: medium（オンライン時の挙動は未確認。store に既存の出力があったため通った可能性）
- **Why it matters here**: エージェントの Verify コマンドを `nix develop -c` で包むと、ネットワーク状況次第で長時間化・失敗しうる。

## Apparent intent

- 推測: ローカル完結の日本語 IME（Sekka 方式の大文字規則）を、fcitx5 の上流（fcitx org）へ寄贈できる品質の公開アドオンに育てようとしている — `PUBLISHING.md` の「fcitx org への寄贈が決まったら canonical に昇格」、英語コメント化、Arch CI、metainfo.xml、po/ja.po。
- 推測: 機能面は v1.5 で一区切りで、次は負債整理（IMPORT C13〜C23）か小粒の機能（ROMA-F1/F2、LEARN-F1 の上限、CI の E2E）が候補 — 2026-10-12 以降に製品コードの変更が無く、`.planning` の Future/Backlog が多数残る。
- 推測: テストは「判定を弱めず赤のまま残す」文化で、計画者は期待値を緩める修正をしてはならない — `e2e/test_fuzzy_search.py` の xfail 理由、`test_dictionary_search.py:11` などの「アプリ側を直してテストを通してはならない」注記。

## Open questions for define

- ソースコメントの言語規約はどちらが正か: 憲章の「日本語 MUST」か、現物の「公開サブツリー内は英語」か。
- 公開ミラーの英訳工程（`tools/mirror.sh` には無い）は誰がどこで行うか。Path の ship（Q5: pull-request 方向）とミラー push の順序・責任は。
- E2E（pytest）を Path の task/project Verify に含めるか。含めるなら、エージェントの sidecar で隔離ハーネスを走らせてよいか（今回の制約では不可）。CI への E2E 追加（C7）を範囲に入れるか。
- `ac0d4a6` の空候補の枝で `/` を残す挙動を受け入れるか（IMPORT B1）。
- spec-kit の名残（`CLAUDE.md` スタブ、`.specify/`、`specs/`、ブランチ `001-fcitx5-sekka-impl`）と追跡中の `.planning/` を残すか片付けるか。`specs/.../contracts/libsekka-capi.md` を C ABI 契約として維持するか。
- 次の milestone の範囲（IMPORT C 表のどれを入れるか）。

## Blocked areas

- E2E（`e2e/`、pytest）— 隔離 fcitx5・dbus-daemon の起動が必要で、ユーザー制約により実行しなかった。結果は unverifiable。
- `SEKKA_BUILD_DICT=ON` のフル辞書生成 — SKK-JISYO.L のダウンロードが要り、オフライン制約で未実行。
- 公開ミラーの英訳工程の所在 — リポジトリ内に該当スクリプトが見当たらず特定できなかった。
- 実デスクトップ上の UAT 記録（`.planning/milestones/*/UAT`）— 歴史的主張として扱い、検証していない。
