# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-27（Audited HEAD cb44cffd9ef74dfb256e71ae2c78fce5ac650a24、sidecar `verify/inspect-codebase`）
Checks run:
- sidecar で M002 の project Verify と同じ順のコマンドを実行（`SEKKA_PREFIX` は sidecar 直下の `.sekka-prefix`、cargo は `--offline`。`SEKKA_E2E_REQUIRE_FULLDICT=1` は付けていない）:
  - `python3 -m pytest -p no:cacheprovider tools/tests` → 58 passed
  - `cargo build --offline`・`cargo cinstall --offline --release` → 成功
  - `cargo test --offline` → 460 + 21 + 14 + 3 + 18 + 1 + 0 = 517 passed、0 failed、1 ignored（`user_dict.rs:1494` の計時専用テスト）
  - `cargo clippy --offline --all-targets -- -D warnings` → 0、`cargo fmt --check` → 0
  - cmake 構成・ビルド・install → 成功、`ctest` → 85/85 passed
  - `(cd e2e && pytest -q -p no:cacheprovider)` → 1 failed, 240 passed, 1 xfailed（277.67s）。failed は `test_realtime_guide.py::test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る`、xfail は `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる`。フル辞書は `/nix/store/*-skk-jisyo-l-*` から見つかり、フル辞書テストは skip されていない
  - 失敗したテストだけを3回続けて再実行 → 3/3 passed（各 0.4s）
- `git ls-remote` で origin（sekka-workspace）と公開2リポジトリの refs、`git rev-parse <public>/master^{tree}` と `cb44cff:<subtree>` を比較
- `gh run list`（3リポジトリ）、`gh release list`（公開2リポジトリ）、`gh issue list`（3リポジトリ）、`gh pr list -R YuSabo90002/sekka-workspace --state all`
- `git tag -l`、`git branch -a`、`git grep`（TODO/FIXME、xfail/skip、ローマ字の残りの規則）

## Map

- **Stack**: Rust（edition 2021、crate `sekka` 0.7.0、依存 sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、crate-type cdylib/staticlib/rlib、cargo-c＋cbindgen）＋ C++20（CMake ≥3.13、`project(fcitx5-sekka VERSION 0.7.0)`、Fcitx5Core ≥5.1.13、Fcitx5ModuleNotifications、gettext、GoogleTest）＋ Python pytest/jeepney の E2E と `tools/` のテスト。開発環境は Nix flake（手元の fcitx5 は 5.1.16）。CI はモノレポ `.github/workflows/ci.yml`（Rust ジョブ、archlinux コンテナの C++ ジョブ、PR 限定の commitlint）と各公開サブツリーの `.github/workflows/ci.yml`。
- **Entry points**: fcitx5 アドオン `fcitx5-sekka/src/sekka.cpp`（`FCITX_ADDON_FACTORY_V2`）。C ABI は `libsekka/src/capi.rs`（ヘッダは手書きの `fcitx5-sekka/src/sekka.h`）。補助バイナリ `libsekka/bin/sekka-dict-tool.rs`、examples 2本、bench 1本。開発ツール `tools/mirror.sh`（公開ミラー、`--messages`）・`tools/commitlint.py`。
- **Architecture**: fcitx5 のキーイベントを fcitx5-sekka が C ABI 経由で libsekka の状態機械（`context.rs` 6434行・`conversion.rs`・`romaji.rs`・`candidate.rs`・`symspell.rs`・`fuzzy.rs`）へ渡し、返った preedit・候補・ガイドを fcitx5 標準 UI に写す。辞書は `dictionary/` の mmap マスター辞書（読み取り専用）＋ sled のユーザー辞書。libsekka は pkg-config `sekka` で検出。E2E は自前 dbus-daemon 上の隔離 fcitx5 に DBus で接続する。
- **Conventions**: 公開サブツリー内コメントは英語、文書・e2e・モノレポのコミットは日本語。モノレポの件名は GSD Path の `T###:`・`plan:`・`build:`・`ship:`・`integrate:`（`tools/commitlint.py` で許可）。公開ミラーの履歴は英語 Conventional Commits（`tools/mirror.sh --messages` で英語メッセージを渡す）。リリースは公開側の `chore(<name>): release X.Y.Z` に `vX.Y.Z` タグ、版は5か所（Cargo.toml・Cargo.lock・CMakeLists.txt 2行・metainfo）。統合は PR（`integration_default: pull-request`）。
- **Maturity**: 本スキャンで cargo 517 passed、ctest 85/85、tools 58 passed、E2E 240 passed・1 failed（単独再実行では合格、下の Finding）・1 xfailed。コード中に TODO/FIXME/`todo!` は0件。E2E の意図的な xfail は1件（下の Finding）。
- **Recent activity**: 2026-11-11 の GSD Core → Path 移行の後、M001（11-24 merge、KAnji 救済・README・文書整理・RSS 計測）と M002（11-26 merge、mirror.sh `--messages`・commitlint・文書・0.7.0）だけ。2026-11 以降の非 merge コミットはすべてパイプライン（build 12・T00N 7・plan/ship 各2）。製品の機能追加は M001 の KAnji 救済が最後。

## Finding: 0.7.0 は公開まで完了しており、モノレポと公開2リポジトリの tree が一致している

- **Claim**: `libsekka-public/master`（18616ff `chore(libsekka): release 0.7.0`、タグ `v0.7.0`）の tree は `cb44cff:libsekka` と一致（265feb4…）、`fcitx5-sekka-public/master`（a9101b7、タグ `v0.7.0`）の tree は `cb44cff:fcitx5-sekka` と一致（5bc836f…）。`mirror/libsekka`・`mirror/fcitx5-sekka` タグは origin で cb44cff。公開2リポジトリの最新 push CI はどちらも success（2026-11-26 15:01Z）。
- **Source**: `git rev-parse libsekka-public/master^{tree} cb44cff:libsekka …`；`git ls-remote --tags` ×3；`gh run list -R YuSabo90002/{libsekka,fcitx5-sekka} -L 2`
- **Confidence**: high
- **Why it matters here**: M003 に「出荷の残り作業」は無い。M003 は新しい目的（機能・負債・運用のどれか）を利用者が決めないと始まらない。

## Finding: GitHub Release は公開2リポジトリとも0件、issue は3リポジトリとも0件

- **Claim**: `gh release list` は libsekka・fcitx5-sekka とも空（タグ `v0.1.0`〜`v0.7.0` のみ）。`gh issue list` は sekka-workspace・libsekka・fcitx5-sekka とも空。PR は sekka-workspace の #1・#2（どちらも merged）だけ。
- **Source**: `gh release list -R …`、`gh issue list -R …`、`gh pr list -R YuSabo90002/sekka-workspace --state all`
- **Confidence**: high
- **Why it matters here**: 外部利用者からの要望・不具合報告は GitHub 上に存在しない。M003 の候補は、過去の持ち越し（IMPORT.md の C 表）と利用者本人の使用感からしか出てこない。

## Finding: E2E のガイドのテスト1件が、全体の実行で1回落ち、単独では3回とも通った

- **Claim**: cb44cff の sidecar で E2E 全体を1回走らせると `e2e/test_realtime_guide.py:190` の `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が FAILED（ほかは 240 passed・1 xfailed）。同じ sidecar・同じインストールでこのテストだけを3回続けて走らせると3回とも passed。全体の実行は、docs auditor の sidecar での同じスイートの実行と同時刻に重なっていた（`pgrep` で確認）。失敗時の assert のメッセージは、出力を `tail -8` で切ったため残っていない。M001 の ship 時の記録は 241 passed・1 xfailed（M002 archive の evidence-codebase.md の Maturity 行による。M002 の ledger の数は確かめていない）。このテストは、キー1つごとに `UpdateClientSideUI` を待つヘルパー（同 ファイル:171-183、`drain_until(..., timeout=2.0)`）で auxUp を読む。
- **Source**: 本スキャンの `pytest -q` の出力；単独再実行 ×3；e2e/test_realtime_guide.py:171-230
- **Confidence**: medium（1回の失敗のみで、原因は特定していない。負荷が重なったことによるタイミングの問題という見立ては推測）
- **Why it matters here**: 憲章 II は「既定ブランチでの不安定なテストは許容されない」とする。負荷が高いと信号の取りこぼしや順序で落ちる可能性がある。ship の project Verify が同じように並列の負荷の下で走ると、まれに赤になりうる。調べるかどうかは利用者の判断。

## Finding: CI は E2E と `tools/tests` を実行しない

- **Claim**: ルート `.github/workflows/ci.yml` のジョブは `libsekka`（fmt・clippy・build・`cargo test --all`）、`fcitx5-sekka`（ctest）、`commitlint`（`tools/commitlint.py` の実行のみ）の3つ。`e2e/` の pytest と `tools/tests/`（test_commitlint.py・test_mirror.py、58件）を走らせるジョブは無い。公開側の CI も cargo/ctest だけ。E2E と `tools/tests` は project Verify（手元・ship 時）でしか回らない。
- **Source**: .github/workflows/ci.yml 全体；libsekka/.github/workflows/ci.yml・fcitx5-sekka/.github/workflows/ci.yml の `run:` 行
- **Confidence**: high
- **Why it matters here**: IMPORT.md C7（CI-F1）は現在も未解決。commitlint の判定を変える PR で `test_commitlint.py` が壊れても CI は赤にならない。E2E を CI に載せるには fcitx5・dbus・フル辞書（SKK-JISYO.L、SHA256 固定）の用意が要り、隔離の制約（`dbus-run-session` 禁止）を CI でも守る形になる。

## Finding: E2E の xfail 1件は「`Henka` で `変換` が SymSpell 層に埋もれて rank 262」で、C8（SymSpell 件数上限なし）と同じ根

- **Claim**: `e2e/test_fuzzy_search.py:177-215` の `test_脱落_Henkaでは変換が上位5件に含まれる` は `xfail(strict=True)`。理由文は、Phase 03.1 の SymSpell 第2層で tier1 が270件に膨らみ `変換` が rank 262 に沈んだこと、D-97（本家どおり件数無制限）により是認済みだが「選び直しで `変換` へ到達する打鍵数が実用範囲に収まる」不変条件は今も有効で、解消の方向は SymSpell 層の件数上限か tier1 内ソートの見直し、と書いている。`libsekka/src/symspell.rs` に件数上限の設定は見当たらない。
- **Source**: e2e/test_fuzzy_search.py:177-215；`grep -n -i "limit\|max_\|cap" libsekka/src/symspell.rs`（該当なし）
- **Confidence**: high（上限が無いことは grep による静的確認で medium）
- **Why it matters here**: 機能面の候補で、既存テストが「直ったら XPASS で知らせる」形で待っている唯一の項目。ただし D-96（tier 順）・D-97（無制限）という過去の決定に触れるので、採るなら利用者の裁定が要る。

## Finding: ローマ字の持ち越し（ROMA-F1・D-214）は、現在の出力を固定するテストとして残っている

- **Claim**: `libsekka/src/romaji.rs:1120-1150` の `rules_left_out_keep_their_current_output` は `wha`→`wは`、`whu`→`wふ`、`ye`→`yえ`、`fyi`/`cyi`/`qyi`→`fゐ`/`cゐ`/`qゐ`、`ca`→`cあ`、`cye`→`cyえ` を assert し、コメントは「Carried over to ROMA-F: change these expectations when one of them is fixed」。`vya`→`vや` も別テスト（同 1185-1200）で固定。
- **Source**: libsekka/src/romaji.rs:1120-1200
- **Confidence**: high
- **Why it matters here**: IMPORT.md C3・C5 は未着手のまま。直すときはこの期待値を書き換えることになる。`ca`・`cye` は D-208 で「足さない」と決まっているので、C3/C5 と混ぜないこと。

## Finding: fcitx5-sekka が libsekka に渡す修飾キーは Ctrl/Alt/Super だけで、Meta/Hyper は渡らない

- **Claim**: `fcitx5-sekka/src/sekka.cpp:98-106` は `KeyState::Ctrl`・`Alt`・`Super` だけをビットに写す。Meta・Hyper の分岐は無い。
- **Source**: fcitx5-sekka/src/sekka.cpp:98-120
- **Confidence**: medium（実機で Meta/Hyper を送った挙動は確かめていない）
- **Why it matters here**: IMPORT.md C18 の 11-REVIEW WR-01（未修正の warning）がコード上もそのまま残っている。

## Finding: ローカルのタグ `v0.x` は今も2つの付け方が混在し、`v0.7.0` だけ公開 libsekka の commit を指す

- **Claim**: ローカル `v0.7.0` は 18616ff（公開 libsekka のリリース commit、`pub/libsekka` と同じ）。一方 `v0.6.0` は 2bf154c（モノレポ側の `chore(libsekka): release 0.6.0`、公開 libsekka の `v0.6.0`=6a572c9 とは別）。`v0.1.0`〜`v0.3.0` は接頭辞なしで2リポジトリ分が混在し、`libsekka-v0.1.0〜0.3.0`・`fcitx5-sekka-v0.1.0〜0.3.0` も残る。origin には `v0.x` は無い。ほかに `remotes/origin/tags/milestone/{001,002}-…` という名前の古いリモート追跡ブランチがあるが、origin の heads は `master` だけ。ローカルブランチ `001-fcitx5-sekka-impl`（spec-kit 時代）も残る。
- **Source**: `git tag -l`；`git rev-parse v0.7.0 v0.6.0 pub/libsekka`；`git ls-remote --heads origin`；`git branch -a`
- **Confidence**: high
- **Why it matters here**: M002 の inspect で指摘された食い違いは、整理されずに1つ増えた形で残っている。`git push --tags` を誤って打つと、食い違ったタグが外へ出る。整理するかは利用者の判断（機能には影響しない）。

## Finding: マイルストーンのブランチは origin から消えており、PR 統合は merge commit で着地している

- **Claim**: origin の heads は `master` だけ（`gsd-path/M001`・`M002` は merge 後に削除）。`milestone/001-…`（4dd6b58）・`milestone/002-…`（cb44cff）の注釈タグは origin にある。PR #2 の commitlint を含む CI は success（M001 の PR #1 は commitlint で failure のまま merge されていた。M002 で解消）。
- **Source**: `git ls-remote https://github.com/YuSabo90002/sekka-workspace.git`；`gh run list -R YuSabo90002/sekka-workspace -L 5`
- **Confidence**: high
- **Why it matters here**: M003 も同じ pull-request 統合で問題なく回る前提がそろっている。

## Apparent intent

- 推論: 製品は「開発者本人が日常で使う IME」として機能的には一区切りし、直近2つの milestone は公開と運用の整備だった。根拠は M001・M002 の内容、issue 0件、2026-11 の非パイプラインコミットが無いこと。
- 推論: 次に向かう先は (a) 変換の質（Henka の埋没＝SymSpell 件数上限、学習単位 C1）、(b) 持ち越しの負債の束（C13〜C23）、(c) CI の補強（C7）、(d) 大型の語彙拡張（C11）のいずれかだが、どれを選ぶかの手がかりはコードには無い。根拠は IMPORT.md C 表のうちコード上で未解決が確認できた項目（上の Finding）。

## Open questions for define

- M003 の目的は何か: 変換の質（例: `Henka` の xfail を解く SymSpell 件数上限・tier1 の並べ方）、持ち越し負債の整理、CI に E2E/`tools/tests` を載せる、ローマ字の残り（`wha`/`whu`/`ye`/`fyi`/`cyi`/`qyi`/`vya` 系）、大型の語彙拡張（DICT-V2）のどれか、あるいは別のものか。
- 全体の実行で1回落ちた `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る`（単独では通る）を M003 で調べるか。
- SymSpell 層に件数上限を入れることは D-97（本家どおり無制限）の見直しになる。見直してよいか。
- CI に E2E を載せる（C7）なら、フル辞書（SKK-JISYO.L）の取得と隔離ハーネスを CI 上でどう用意するか。`tools/tests` だけ先に載せるか。
- ローカルの食い違ったタグ（`v0.1.0`〜`v0.6.0`、接頭辞付き 0.1〜0.3）と古いリモート追跡ブランチ・`001-fcitx5-sekka-impl` を整理するか、そのまま置くか。
- GitHub Release（現在0件）を作る運用にするか。
- IMPORT.md の NEEDS-USER 項目（B2: Ctrl+Alt+G 等でガイドを閉じない、C10: 登録語の削除を Out of Scope のまま閉じるか、C9: waylandim の自動 E2E と D-157 の衝突）を M003 で裁定するか。

## Blocked areas

- IMPORT.md C 表の全28項目はコードで確かめていない。確かめたのは C3/C5（romaji.rs のテスト）、C7（CI）、C8（xfail と symspell.rs）、C18（修飾キー）の一部のみ。C12（`Ka` の記号誤一致）・C13（`syncGuideTimer` のクリック確定）・C22〜C24 などは未確認。
- E2E は `SEKKA_E2E_REQUIRE_FULLDICT=1` なしで実行した。ただしフル辞書は nix store から見つかっており、skip は0件だった。
- E2E のガイドのテストの失敗は、assert のメッセージを残していないので原因まで追えていない。
- 実機（実デスクトップ fcitx5）での挙動確認はしていない（制約により触れない）。
