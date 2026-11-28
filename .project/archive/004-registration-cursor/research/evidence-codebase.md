# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28（Audited HEAD 07431668c5e59d4fe671e3418094605b61159d51、verify sidecar `inspect-codebase` で実行）
Checks run: `(cd libsekka && cargo test --offline)` → 517 pass / 0 fail / 1 ignored（lib 460+1 ignored、統合テスト 21・14・3・18・1、doctest 0）; `cargo clippy --offline --all-targets -- -D warnings` → 警告 0; `cargo fmt --check` → 差分なし; `cargo cinstall --offline --release --prefix=<sidecar>/.sekka-prefix --libdir=lib` → 成功; `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON ...` + `cmake --build` + `cmake --install` → 成功; `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 85/85 pass; `python3 -m pytest -q -p no:cacheprovider tools/tests` → 60 pass; `(cd e2e && pytest -p no:cacheprovider -q)` → 244 passed, 1 xfailed（Henka、strict）、skip 0、287.85s（フル辞書は Nix store の SKK-JISYO.L で解決）

## Map

- **Stack**: Rust（crate `sekka` 0.7.0、edition 2021、依存 sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、dev に criterion 0.5・tempfile 3。`libsekka/Cargo.toml`）。C++ の fcitx5 アドオン（`project(fcitx5-sekka VERSION 0.7.0 LANGUAGES CXX)`、fcitx5 >= 5.1.13 必須、GoogleTest。`fcitx5-sekka/CMakeLists.txt:2`）。Python 3 の pytest + jeepney による E2E（`e2e/`）。開発環境は Nix flake（nixpkgs-unstable + fenix latest の Rust、fcitx5、dbus、gtest。`flake.nix`）。CI は GitHub Actions、C++ と E2E は `archlinux:latest` コンテナ（`.github/workflows/ci.yml`）。
- **Entry points**: libsekka の C ABI（`libsekka/src/capi.rs`、`extern "C" fn` 30 本、cbindgen + cargo-c でヘッダと pkg-config を生成）; fcitx5 アドオン `sekka.so`（`fcitx5-sekka/src/sekka.cpp` の `SekkaState::keyEvent` → `sekka_context_process_key_event` / `sekka_context_trigger`）; CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）; examples 2 本・bench 1 本; 公開用 `tools/mirror.sh`、件名検査 `tools/commitlint.py`; CI 用 `.github/ci/e2e.sh`。
- **Architecture**: fcitx5 のキーイベントを `sekka.cpp` が keysym と修飾ビット（Ctrl 0x4・Alt 0x8・Super 0x40）に写し、トリガーキー判定だけ C++ 側で行って残りを libsekka に渡す。libsekka の `SekkaContext`（`context.rs`）が状態機械で、`romaji.rs` のローマ字→かな、`dictionary/`（mmap した読み取り専用のマスター辞書 `immutable_dict.rs`＋独自形式 `dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）の完全一致、`roman_index.rs` + `fuzzy.rs`（Jaro-Winkler）と `symspell.rs`（編集距離 1）のあいまい層を合わせて候補を組む（`lookup_dictionary`、`context.rs:1653`）。C++ 側は消費の可否・確定文字列・プリエディット・候補・forward key を C ABI で取り出して fcitx5 の InputContext/CandidateList に写すだけ。
- **Conventions**: 公開サブツリー内のコメントは英語、`e2e/` と文書とモノレポのコミットは日本語（CLAUDE.md、実ファイルもそのとおり）。コメントに決定 ID（`D-185` など）を残して理由を書く文化が強い。Rust のテストは各ファイル末尾の `#[cfg(test)]`（`context.rs` は 1832 行目以降、`capi.rs` は 1598 行目以降がテスト）と `libsekka/tests/*.rs` の公開 API だけの統合テスト。E2E は `e2e/conftest.py` の隔離ハーネス経由、マーカー `e2e`/`slow`/`fulldict`/`record_only`（`e2e/pytest.ini`）。期待値を弱めず `xfail(strict=True)` で赤を残す方針（`e2e/test_fuzzy_search.py:180`）。コミットは GSD Path の `T###:`・`build:`・`plan:`・`ship:` 件名と Conventional Commits。`unsafe` は `capi.rs` と `immutable_dict.rs:63` の `Mmap::map` だけ（grep で確認）。
- **Maturity**: 3 層のテスト（Rust 517、GoogleTest 85、E2E 245 件（テスト関数 186、パラメータ展開込み）、うち xfail 1）がすべて期待どおり。CI はルートに 5 ジョブ（libsekka・fcitx5-sekka・commitlint（PR のみ）・tools-tests・e2e）。公開ミラー用に各サブツリーにも独自 CI（`libsekka/.github/workflows/ci.yml`・`fcitx5-sekka/.github/workflows/ci.yml`）。scaffolding 的な未到達コードは見当たらない。
- **Recent activity**: GSD Path 移行（af0ddd7）以降は M001（大文字救済・文書整理）、M002（0.7.0 の版上げ・mirror.sh・commitlint）、M003（ガイド E2E の不安定修正、CI に tools-tests・e2e ジョブ追加、ローカルタグ整理）。M003 の差分（6744c4f..HEAD）は `.github/`・`e2e/`・`tools/tests/` だけで、`libsekka/`・`fcitx5-sekka/` は 0.7.0 公開以降変わっていない。

## Finding: 製品コードは 0.7.0 公開時点から変わっていない

- **Claim**: M002 の ship（6744c4f）から HEAD までの差分に `libsekka/` と `fcitx5-sekka/` のファイルは含まれない。変わったのは `.github/ci/e2e.sh`・`.github/workflows/ci.yml`・`e2e/conftest.py`・`e2e/test_fcitx5_im_information.py`・`tools/tests/test_commitlint.py` の 5 ファイル（+333 行）。
- **Source**: `git diff --stat 6744c4f HEAD -- libsekka fcitx5-sekka e2e tools .github`
- **Confidence**: high
- **Why it matters here**: M004 が製品の挙動を変えれば、公開ミラーの次の版（0.7.1 / 0.8.0）と mirror.sh・版上げの手順が範囲に入る。M003 までは公開ミラーへの再公開を伴っていない。

## Finding: Henka の `変換` 埋没が xfail(strict=True) のまま残っている

- **Claim**: `test_脱落_Henkaでは変換が上位5件に含まれる` は `xfail(strict=True)`。SymSpell 第2層の導入で `Henka` の候補が 270 件になり、`変換` は rank 262 に沈んでいる。到達可能性の方は別テスト `test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する` で固定している。解消の方向としてコード内に書かれているのは「SymSpell 層の件数上限（D-97 の Deferred）」か「tier1 内ソート基準の見直し（D-96 に触れる）」の二つ。
- **Source**: `e2e/test_fuzzy_search.py:1-30`、`e2e/test_fuzzy_search.py:177-213`
- **Confidence**: high
- **Why it matters here**: これを直すと xfail が XPASS になり strict なので E2E が赤になる。修正タスクはマーカー外しを同時に含めないと検証が通らない。D-96 の tier 順序は本家準拠として決めたもので、変えるかは利用者の裁定が要る（メモリ上「v1.2 以降は本家準拠でなく、よりよい方法を選ぶ」）。

## Finding: SymSpell 層には件数上限が無い

- **Claim**: `symspell.rs`・`context.rs` に SymSpell の結果件数を切る定数・処理は見当たらない（`MAX_`・上限の grep で該当なし。`context.rs:1114` の `max_index` は候補カーソルの境界）。
- **Source**: `grep -rn -i 'symspell.*\(cap\|limit\|上限\)\|MAX_' libsekka/src/symspell.rs libsekka/src/context.rs`
- **Confidence**: medium（静的 grep のみ。別名で切っている可能性は読み通していない）
- **Why it matters here**: Henka 埋没の直し方の一案（D-97）は新規実装になる。件数上限は他の語（Konnitiha など SymSpell で救っている語）の到達性に影響しうるので、回帰の対象は `e2e/test_fuzzy_search.py` 全体と `fulldict` 系。

## Finding: Meta・Hyper 修飾は libsekka に渡らない

- **Claim**: `SekkaState::keyEvent` が修飾ビットに写すのは Ctrl・Alt・Super の3つだけ。`KeyState::Meta`・`KeyState::Hyper` は落とされ、libsekka 側も `MOD_CTRL`/`MOD_ALT`/`MOD_SUPER` しか見ない。このため Hyper+a や Meta+a は修飾なしの `a` として扱われ、ローマ字バッファに入りうる（静的推論、実機では未確認）。
- **Source**: `fcitx5-sekka/src/sekka.cpp:97-107`、`libsekka/src/capi.rs:37-41,125-126`
- **Confidence**: medium（挙動は静的推論。E2E に Meta/Hyper のテストは無い：`grep -i hyper e2e/` 該当なし）
- **Why it matters here**: 申し送りの C18 に当たる。直すなら C++ 側でビットを足すか「その他の修飾」として 0x8/0x40 と同じ扱いに寄せるかの選択があり、C ABI のビット定義（公開ヘッダ）に触れるかどうかで公開ミラーへの影響が変わる。

## Finding: ローマ字の残債は統合テスト 1 ファイルに集約されている

- **Claim**: `libsekka/tests/romaji_debt.rs` は「v1.4 から残ったローマ字の債務」用の統合テストで、現在は `Vyi`（ヴィ）・`yuwe`（ゆゑ）・`awi`/`wido`（ゐ）の3件を固定している。他の残債（申し送りの C3/C5）に対応するテストはこのファイルには無い。
- **Source**: `libsekka/tests/romaji_debt.rs:1-20,22,68,85`
- **Confidence**: medium（C3/C5 の中身は `.project/archive` を走査対象外としたため照合していない）
- **Why it matters here**: ローマ字残債を範囲に入れるなら、テストの置き場所と書き方（公開 API のみ、`dict_format::write_dict` 経由の辞書、IN-02 の禁止）はこのファイルの冒頭コメントが規約になる。

## Finding: `context.rs`・`capi.rs` は巨大だが半分以上がテスト

- **Claim**: `context.rs` 6434 行（本体 1831 行、以降テスト）、`capi.rs` 5637 行（本体 1597 行、以降テスト）。
- **Source**: `wc -l`、`grep -n '#\[cfg(test)\]'`
- **Confidence**: high
- **Why it matters here**: 両ファイルを同時に触るタスクは並列化できない（同一ファイル）。計画の file scope の分割単位になる。

## Finding: `.e2e-ci/` は .gitignore に入っていない

- **Claim**: `.github/ci/e2e.sh` はリポジトリ直下の `.e2e-ci/`（SKK-JISYO.L と `fcitx5-sekka-build`）に書くが、`.gitignore` に `.e2e-ci` の行は無い。`fcitx5-sekka-build` は `build/` 規則に掛からない名前。
- **Source**: `.github/ci/e2e.sh:13,67,76`、`.gitignore` 全文
- **Confidence**: high（ファイル内容）／影響は low（CI では使い捨てコンテナ。手元の podman でリポジトリを bind mount した場合だけ未追跡ファイルが残る）
- **Why it matters here**: 手元で e2e.sh を bind mount で回すと作業ツリーが dirty になり、GSD Path の clean-worktree 前提のゲートに引っかかりうる。

## Finding: Rust ツールチェーンが CI と開発環境で異なる

- **Claim**: dev shell は fenix の `latest`（nightly）、ルート CI の libsekka ジョブは `dtolnay/rust-toolchain@stable`、fcitx5-sekka・e2e ジョブは Arch の `rust` パッケージ。いずれも版を固定していない。
- **Source**: `flake.nix:17-23`、`.github/workflows/ci.yml`（libsekka ジョブ・e2e は `.github/ci/e2e.sh` の pacman 行）
- **Confidence**: high
- **Why it matters here**: nightly でだけ出る clippy の新しい lint で手元が赤・CI が緑（またはその逆）になりうる。`archlinux:latest` も固定していないので、fcitx5 の上流更新で E2E が突然変わる余地がある（M003 のガイド不安定はこの種の環境差だった）。

## Finding: E2E の不安定対策は隔離プロファイルの設定で入っている

- **Claim**: M003 で `e2e/conftest.py` が隔離 HOME の fcitx5 設定に `[Behavior] ShowInputMethodInformation=False` を書くようになり、`e2e/test_fcitx5_im_information.py` がそれを固定している。
- **Source**: `e2e/test_fcitx5_im_information.py:7-13,82`、`e2e/conftest.py:240`
- **Confidence**: high
- **Why it matters here**: 隔離プロファイルに書く `[Behavior]` キーを増やすと、この固定テストとの整合を取る必要がある。

## Apparent intent

- 製品は 0.7.0 で機能的に安定し、直近 3 milestone は品質・CI・公開手順の整備に寄っていた。次は残債（Henka 埋没、ローマ字残債、Meta/Hyper、C13〜C20）の消化か、新機能・次の公開版のどちらかに進む段階と見える — 根拠は M001〜M003 の件名と、M003 で製品コードが無変更であること（推論）。
- 公開ミラー（libsekka 個人アカウント、fcitx5-sekka は fcitx5 org 移管予定）を見据え、公開サブツリーは英語コメント・独自 CI・pkg-config で単独ビルドできる形を保とうとしている — 根拠は憲章とサブツリー内の `.github/workflows/ci.yml`（推論）。

## Open questions for define

- M004 の目標は残債の消化か、新機能か、次の公開版（0.7.1 / 0.8.0）か。製品コードを変えるなら公開ミラーへの再公開を範囲に含めるか。
- Henka 埋没（xfail）は直すか。直すなら SymSpell の件数上限（D-97）と tier1 内ソートの見直し（D-96）のどちらの方向か。本家準拠からの逸脱を許すか。
- Meta・Hyper を Alt/Super と同じ「その他の修飾」として扱うか。C ABI のビット定義を増やすか。
- 申し送りのローマ字残債 C3/C5 と C13〜C20 のうち、どれを今回の範囲に入れるか（中身は archive 側の記録にあり、本走査では照合していない）。
- Rust ツールチェーンと `archlinux:latest` の版を固定するか（現状は CI と dev shell で別系統、いずれも未固定）。

## Blocked areas

- `.project/archive/**` — brief の除外規則により走査していない。申し送り C3/C5・C13〜C20・C18 の正確な定義は照合していない。
- Meta/Hyper の実機挙動 — 静的推論のみ。実デスクトップの fcitx5 には触れない制約のため、隔離ハーネスにも該当テストが無い現状では未確認。
- `.planning/`・`specs/`（凍結履歴）・`.claude/`・`.gsd-path/` のスキル・ランタイム — 範囲外として走査していない。
