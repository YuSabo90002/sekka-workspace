# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28
Checks run:
- サイドカー（HEAD dbed14a3ba6b320266f823f46941467528243b30、作業ツリーはクリーン）で `nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`SEKKA_PREFIX` はサイドカー内の `.sekka-prefix` を指す
- サイドカーで `nix develop --command bash -c 'cd libsekka && cargo fmt --check'` → 終了コード 0
- 同 `cargo clippy --all-targets -- -D warnings` → 警告ゼロ、終了コード 0
- 同 `cargo test` → 終了コード 0。unit 500 passed・1 ignored、統合テスト 21・14・3・18・1 passed、doc-test 0（失敗 0）
- 同 `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` → 0、`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"` → 0、`cmake --build ... --parallel` → 0、`cmake --install` → 0
- 同 `ctest --test-dir fcitx5-sekka/build --output-on-failure` → `100% tests passed, 0 tests failed out of 86`
- 同 `(cd e2e && pytest -q)` → `293 passed, 1 xfailed in 331.25s`（skip 0。フル辞書は nix store の SKK-JISYO.L で生成された。xfail は `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる` の strict xfail）
- 同 `python3 -m pytest -q -p no:cacheprovider tools/tests` → `60 passed in 0.81s`
- `gh run list -L 5`（主ワークツリーの読み取り）→ master の dbed14a（PR #9 のマージ）の push CI は走行中だったが、再確認の `gh run list -L 1` で completed / success。PR #9 の CI（46149787898）は success。M008 のマージ時の CI 2本は failure（M009 で修正済みの clippy 違反）
- `gh api repos/YuSabo90002/libsekka/tags`・`.../fcitx5-sekka/tags` → どちらも最新は v0.7.2
- `git diff --stat libsekka-public/master dbed14a:libsekka`・`git diff --stat fcitx5-sekka-public/master dbed14a:fcitx5-sekka` → どちらも出力なし（ツリー一致）

## Map

- **Stack**: Rust（`libsekka/Cargo.toml`: crate `sekka` 0.7.2、edition 2021、crate-type cdylib/staticlib/rlib、依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、dev は criterion 0.5・tempfile）。toolchain はルートの `rust-toolchain.toml`（channel 1.100.1、clippy・rustfmt・rust-src）を `flake.nix` が fenix の `fromToolchainFile` で読む。`libsekka/clippy.toml` は `msrv = "1.70.0"`。C++20（`fcitx5-sekka/CMakeLists.txt`: VERSION 0.7.2、`find_package(Fcitx5Core 5.1.13)`、`pkg_check_modules(SEKKA ... sekka>=0.7.1)`、`-Wall -Wextra -Werror`、GoogleTest）。E2E は Python（pytest・jeepney、dbus-daemon）。開発環境の fcitx5 は 5.1.16（nixpkgs）。
- **Entry points**: (1) fcitx5 アドオン `SekkaFactory`（`fcitx5-sekka/src/sekka.h:335`）→ `SekkaEngine : InputMethodEngineV2`（`sekka.h:199`）→ 入力コンテキストごとの `SekkaState`（`sekka.h:140`、`sekka.cpp:61` で `sekka_context_new()`）。(2) libsekka の C ABI 30関数（`libsekka/src/capi.rs`、`sekka_context_*`・`sekka_*_dict_*`・`sekka_free_*` 等）。(3) CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`、SKK-JISYO から読み取り専用の単一ファイル辞書を作る）。(4) examples 2本・bench 1本。(5) ルート CI `.github/workflows/ci.yml`（jobs: libsekka・fcitx5-sekka・commitlint・tools-tests・e2e、e2e の手順は `.github/ci/e2e.sh`）と公開ミラー用の `libsekka/.github/workflows/ci.yml`・`fcitx5-sekka/.github/workflows/ci.yml`。
- **Architecture**: キーは `SekkaState::keyEvent`（`sekka.cpp:77-192`）で受け、離鍵・単独修飾キーを捨て、Ctrl/Alt/Super をビットに写し、設定のトリガーキー（既定 Ctrl-J）なら `sekka_context_trigger`、そうでなければ `sekka_context_process_key_event` を呼ぶ。消費されたら `checkAndCommit`（`poll_output`）・`updatePreedit`・`take_forward_key` による転送を行い、最後に `syncGuideTimer`。変換の状態機械・ローマ字・候補構築・辞書はすべて libsekka 側（`context.rs` の `SekkaContext`／`ConversionState { Input, Converting, Selecting }`、`romaji.rs`・`candidate.rs`・`fuzzy.rs`・`symspell.rs`・`roman_index.rs`・`kana_romaji.rs`・`conversion.rs`）。辞書はマスター（`dictionary/immutable_dict.rs` + `dict_format.rs`、mmap の読み取り専用）とユーザー（`dictionary/user_dict.rs`、sled）の2系統。fcitx5-sekka 側は候補表示（`sekkacandidatelist.*`）、辞書パス解決（`sekkadictpath.*`、`fcitx::StandardPaths`）、設定（`sekkaconfig.h`）、エラー通知（notifications アドオン）を持つ薄い層。
- **Conventions**: Rust は rustfmt・`clippy -D warnings`、`#[allow]` は `context.rs:820`（`unnecessary_unwrap`）と `context.rs:2097`（`non_snake_case`、テスト名用）の2か所でどちらも理由付き。`unsafe` は `capi.rs` と `immutable_dict.rs:63` の `Mmap::map` のみ。テストは各モジュール末尾の `#[cfg(test)]`（`capi.rs` は 1739 行目以降が単体テスト、`context.rs` は 2096 行目以降）と `libsekka/tests/*.rs`。C++ は camelCase メンバ・PascalCase 型、コメント英語、決定 ID（`D-185` 等）をコメントに残す。E2E は日本語のコメント・docstring、`e2e/conftest.py` の隔離ハーネス経由、フル辞書が無ければ `fulldict_db` が skip（`SEKKA_E2E_REQUIRE_FULLDICT=1` で fail に変わる）。コミットは Conventional Commits と GSD Path 件名（`tools/commitlint.py`）、`T###:` 件名の本文は日本語。
- **Maturity**: 手元の開発環境（1.100.1）で fmt・clippy・cargo test・cinstall・cmake build・ctest 86件・E2E がすべて通る（Checks run）。C ABI 30関数、E2E 39ファイル（約 13,500 行）、GoogleTest 10ファイル。v0.7.2 が両公開ミラーにタグ付き。スキャフォールドや未到達の機能は見当たらない（TODO/FIXME/`todo!`/`unimplemented!` は `libsekka/src`・`bin`・`fcitx5-sekka/src`・`e2e`・`tools` に 0件）。
- **Recent activity**: 2026-11-25 以降は GSD Path の M001〜M009 が1日1〜数本の速さで出荷（`build:` 49・`plan:` 11・`ship:` 9・`T###:` 20 本）。製品コードで最も触られたのは `libsekka/src/capi.rs`（5回）・`context.rs`（4回）と両 README（4〜5回）、CI の YAML（4回）。M007 は登録ポップアップのカーソル、M008 は Ctrl-J 直後の Ctrl-U/I/K と版 0.7.2、M009 は clippy 修正と Rust 1.100.1 の固定。

## Finding: 全ゲートがクリーンなベースラインで通る

- **Claim**: HEAD dbed14a で、Project verify 相当（fmt・clippy・cargo test・cinstall・cmake・ctest・E2E・tools/tests）がサイドカーですべて通る。
- **Source**: Checks run の各コマンド
- **Confidence**: high（E2E は skip 0 で、フル辞書のテストも走った）
- **Why it matters here**: M010 は赤の修理から始める必要がない。M009 の目的（手元と CI の Rust 一致）は手元側で成立している。

## Finding: Rust の版の固定は dtolnay のジョブだけで、Arch コンテナの3か所はローリングのまま

- **Claim**: ルート CI の `libsekka` ジョブと公開 libsekka の CI は `toolchain: 1.100.1` を使うが、ルートの `fcitx5-sekka` ジョブ（`.github/workflows/ci.yml` の `pacman -Syu ... rust cargo-c`）、`.github/ci/e2e.sh`、公開 `fcitx5-sekka/.github/workflows/ci.yml` は Arch の pacman の rust を使う。M009 の SC3 がこれを「変えない」と明記した意図的な残置。
- **Source**: `.github/workflows/ci.yml`、`libsekka/.github/workflows/ci.yml`、`.project/archive/009-ci-rust-toolchain-pin/MANIFEST.md`（SC3）
- **Confidence**: high
- **Why it matters here**: Arch 側は clippy を走らせないので lint の差では落ちないが、新しい rustc の非互換で build が落ちる余地は残る。M010 で触るかどうかは利用者の判断。

## Finding: libsekka の状態機械と C ABI が2つの巨大ファイルに集中している

- **Claim**: `libsekka/src/context.rs` は 7,246 行（うち 2096 行目以降がテスト）、`libsekka/src/capi.rs` は 6,663 行（1739 行目以降がテスト）で、libsekka の Rust ソース全体の過半を占める。最近の機能 milestone（M004・M005・M007・M008）の変更もこの2ファイルに入っている。
- **Source**: `wc -l`、`grep -n '#\[cfg(test)\]'`、`git log --since=2026-11-25 --name-only`
- **Confidence**: high
- **Why it matters here**: 新しいキー操作の追加はほぼ確実に `context.rs`・`capi.rs` と E2E の同時変更になる。同じ wave で並行タスクを作ると file scope が衝突しやすい。

## Finding: `ConversionState::Converting` は観測されない過渡状態

- **Claim**: `ConversionState::Converting` の doc コメントは「never observed; it only occurs inside the immediate-commit path」とし、代入は `context.rs:1533`（本体）と `context.rs:2543`（テスト）の2か所だけ。
- **Source**: `libsekka/src/context.rs:61-70,1533,2543`
- **Confidence**: high
- **Why it matters here**: 状態の名前から「変換中」の状態があると推測すると誤る。実際に外から見える状態は Input と Selecting（Ctrl-J 2回目の選び直し）。

## Finding: ユーザー辞書は sled、マスター辞書は自前形式の mmap

- **Claim**: ユーザー辞書は `sled = "0.34"`（`DictError::BackendError(sled::Error)`、`dictionary/mod.rs:81-123`、`capi.rs:1136` の `sekka_user_dict_new`）、マスター辞書は `dict_format.rs`（1,000 行、境界検査付きの自前形式）を `immutable_dict.rs:63` で mmap する。
- **Source**: `libsekka/Cargo.toml`、`libsekka/src/dictionary/*.rs`
- **Confidence**: high
- **Why it matters here**: ユーザー辞書の形式・ロック（sled は同じパスを排他ロックする、`capi.rs:6106` のテスト）に関わる変更は sled の仕様に縛られる。sled 0.34 は依存の中で唯一の DB エンジン。

## Finding: フル辞書の E2E は SKK-JISYO.L の在りかに依存して skip しうる

- **Claim**: `fulldict_db`（`e2e/conftest.py:541-`）は SKK-JISYO.L を `SEKKA_SKKJISYO_SOURCE`・`/nix/store/*-skk-jisyo-l-*`・`fcitx5-sekka/build/SKK-JISYO.L` の順に SHA256 照合で探し、無ければネットワークに出ずに skip する。`SEKKA_E2E_REQUIRE_FULLDICT=1` のときだけ fail に変わる。
- **Source**: `e2e/conftest.py:337-365,541-560`
- **Confidence**: high
- **Why it matters here**: 「E2E が通った」は skip の件数と合わせて読まないと、フル辞書の遅延・RSS・あいまい検索の確認が抜けていることがある。Verify にフル辞書を含めるなら環境変数が要る。

## Finding: 公開ミラーは HEAD のサブツリーと同じ内容で、未公開の変更は無い

- **Claim**: 公開 libsekka・fcitx5-sekka の最新タグはどちらも v0.7.2。ローカルの mirror 参照 `libsekka-public/master`（1170ecc「ci(libsekka): pin the Rust toolchain to 1.100.1 and fix a needless_bool lint」）・`fcitx5-sekka-public/master`（0255f11）のツリーは、dbed14a の `libsekka/`・`fcitx5-sekka/` と `git diff --stat` で差分 0。M009 の変更も公開済み。
- **Source**: `gh api repos/YuSabo90002/{libsekka,fcitx5-sekka}/tags`、`git diff --stat libsekka-public/master dbed14a:libsekka`・`git diff --stat fcitx5-sekka-public/master dbed14a:fcitx5-sekka`（どちらも出力なし）
- **Confidence**: high（`gh api repos/YuSabo90002/libsekka/tags`・`commits/master` → v0.7.2 も master も 1170ecc、fcitx5-sekka は v0.7.2 も master も 0255f11。リモートとローカル参照が一致）
- **Why it matters here**: M010 に公開の積み残しは無い。公開 v0.7.2 は M009 の clippy 修正と版固定を含む。次に公開するなら版を 0.7.3 以降に上げる作業から入る。

## Finding: `.planning/`・`specs/` とワークスペースの古いタグが残る

- **Claim**: `.planning/`・`specs/` は凍結の履歴として追跡されており、最後の変更は 2026-11-25 の T003（古い成果物の削除）。ワークスペースには `v0.1.0`〜`v0.6.0`・`v1.0`〜`v1.5` のタグ（GSD Core 時代）と `milestone/001`〜`009` のタグが並ぶ。
- **Source**: `git log -1 -- .planning`、`git tag`
- **Confidence**: high
- **Why it matters here**: ワークスペースの `v1.x` タグは製品の版（0.7.2）とは別系列。版やタグを扱う作業でこれを製品版と取り違えない。

## Finding: E2E に意図的に赤いまま残した strict xfail が1件ある

- **Claim**: `e2e/test_fuzzy_search.py:180-` の `test_脱落_Henkaでは変換が上位5件に含まれる` は `xfail(strict=True)`。SymSpell 第2層の導入で `Henka` に対する `変換` が tier1 の 270 件の後方（rank 262）に沈む既知の問題で、解消すると XPASS で落ちる。解消の方向は SymSpell 層の件数上限か tier1 内のソート基準の見直し（理由文より）。
- **Source**: `e2e/test_fuzzy_search.py:19-44,180-206`、サイドカーの E2E 実行（1 xfailed）
- **Confidence**: high
- **Why it matters here**: あいまい検索の候補順に触る作業はこの xfail を XPASS に変えうる（その場合はマーカーを外す変更が要る）。逆にこれを直すことが M010 の候補にもなりうる。

## Apparent intent

- 本家 Sekka の再実装から、モードレス入力の操作モデルを詰める段階（キー操作・登録 UI・選び直し）に入っており、1 milestone = 1 操作の改善の小刻みな出荷を続けている — M004〜M008 の内容と `context.rs`・`capi.rs` への集中に基づく（推測）
- 品質ゲートを手元と CI で一致させ、公開ミラーへの出荷を定型化しようとしている — M003・M009（CI・toolchain）と `tools/mirror.sh`・`PUBLISHING.md` に基づく（推測）

## Open questions for define

- M010 の目的は何か。直近は操作モデルの改善（M007・M008）と CI の整備（M009）が交互に来ており、コードからは次の対象が決まらない。
- Arch コンテナ（ルートの fcitx5-sekka・e2e、公開 fcitx5-sekka）の rust をローリングのままにするか（M009 では意図的に残置）。
- `libsekka/clippy.toml` の `msrv = "1.70.0"` と `Cargo.toml` に `rust-version` が無いことをそのままにするか（固定版 1.100.1 との関係）。
- `Henka` → `変換` の埋没（strict xfail、rank 262）を直すことを範囲に入れるか。
- 新しい作業が `context.rs`・`capi.rs` を触る場合、ファイルの分割（状態機械・C ABI のテストの切り出し）を範囲に入れるか、触らないか（veto 候補）。
- Verify でフル辞書の E2E を必須にするか（`SEKKA_E2E_REQUIRE_FULLDICT=1`）。

## Blocked areas

- none
