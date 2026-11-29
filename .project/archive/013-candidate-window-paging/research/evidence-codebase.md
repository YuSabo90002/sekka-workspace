# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-29（Audited HEAD `830e9d60e2eaac867fc804be7b6377ba3b6a9040`、M012 取り込み後）
Checks run: すべて verify sidecar（`.../verify/inspect-codebase`、HEAD `830e9d6`、作業ツリーはクリーン）で `nix develop --command` の中から実行。M012 の Project verify と同じ順。
- `rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 60 passed
- `(cd libsekka && cargo build --offline)` → rc 0
- `cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib` → rc 0
- `cargo test --offline` → lib 557 passed・1 ignored、bin（sekka-dict-tool）21、tests/realtime_guide 14、romaji_debt 3、slash_separator 18、uppercase_rescue 1、doctest 0。合計 614 passed、0 failed、rc 0
- `cargo clippy --offline --all-targets -- -D warnings` → rc 0
- `cargo fmt --check` → rc 0
- `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"`・`cmake --build ... --parallel`・`cmake --install ...` → いずれも rc 0（Fcitx5Core 5.1.16）
- `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 110/110 passed
- `SEKKA_E2E_REQUIRE_FULLDICT=1 pytest -p no:cacheprovider -q -rs --basetemp=/tmp/inspect-codebase-e2e -s`（`e2e/` で、`e2e/conftest.py` の隔離ハーネス経由）→ 337 passed, 1 xfailed in 468.85s、rc 0。フル辞書は `/nix/store/0z0b15x7...-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L` から生成。`[RSS]` 差 = 40176kB（40.2MB）
- 読み取りのみ: `gh issue list`（3 リポジトリ）、`gh release list`・`gh run list`（公開2リポジトリ）、`git ls-remote --tags`（公開2リモート）
- ログ: `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/0dc8bd3c-483a-4add-9f52-0a3aceb7f0fd/scratchpad/inspect-codebase-{rust,cpp,e2e}.log`

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1 固定、edition 2021）の crate `sekka` 0.9.0（`libsekka/Cargo.toml`、cdylib/staticlib/rlib、依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、dev は criterion・tempfile）。cbindgen + cargo-c で C ヘッダと pkg-config（`sekka`）を出す。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.9.0（`fcitx5-sekka/CMakeLists.txt`、Fcitx5Core ≥ 5.1.13、Fcitx5ModuleNotifications、`pkg_check_modules(SEKKA ... sekka>=0.9.0)`、`-Wall -Wextra -Werror`、GoogleTest）。E2E は Python（pytest + jeepney、自前 dbus-daemon）。開発環境は Nix flake（nixpkgs-unstable + fenix）。
- **Entry points**: fcitx5 がアドオン `sekka.so` を読み込む（`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine`、`FCITX_ADDON_FACTORY_V2`）。キーは `SekkaEngine::keyEvent` → `SekkaState::keyEvent`（`sekka.cpp:78`）から C ABI `sekka_context_process_key_event`（`libsekka/src/capi.rs:986`）へ。辞書変換 CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）。C ABI は `extern "C"` 32 関数（`capi.rs:773`〜`1971`、M012 で `sekka_context_set_hint_key` が増えた）。
- **Architecture**: libsekka が状態機械（`context.rs` の `SekkaContext`・`ConversionState`）・ローマ字（`romaji.rs`・`roman_index.rs`・`kana_romaji.rs`）・候補構築（`candidate.rs`・`conversion.rs`、あいまい検索 `fuzzy.rs`（Jaro-Winkler）と `symspell.rs`）・ヒント（`hint.rs`）・キー設定（`key_options.rs`、SandS・sticky shift・ヒントのキー）・辞書（mmap のマスター辞書 `immutable_dict.rs`/`dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）を持つ。fcitx5-sekka は設定（`sekkaconfig.h`）・辞書パス探索（`sekkadictpath.cpp`、`fcitx::StandardPaths`）・候補リスト表示（`sekkacandidatelist.cpp`）・通知の薄い層で、キーを渡しプリエディット・候補・ガイド・登録パネルを読み返して写す。E2E は隔離 fcitx5 に DBus の `ProcessKeyEvent` を送ってプリエディットと確定文字列を見る。
- **Conventions**: Rust は snake_case・clippy 警告ゼロ・fmt。`unsafe` は `capi.rs` と `immutable_dict.rs:63` の `Mmap::map` だけ（grep で確認）。C++ は fcitx5 流の camelCase。公開サブツリー内のコメントは英語、`e2e/` と文書は日本語。テストは Rust 内蔵の `#[cfg(test)]`（`capi.rs` に 177、`context.rs` に 154 の `#[test]`）＋ `libsekka/tests/` の統合、GoogleTest（`fcitx5-sekka/test/*_test.cpp` 11 ファイル）、E2E（`e2e/test_*.py` 39 ファイル、関数 258 個、マーカー `e2e`・`fulldict`・`slow`）。期待値を弱めずに赤を残すときは `xfail(strict=True)`。コミット件名は Conventional Commits と GSD Path の `T###:`・`plan:`・`build:`・`ship:`・`integrate:`（`tools/commitlint.py`）。1 milestone ＝ 1 機能または版上げ、quick lane の 1〜2 task、両サブツリーの版を同じ番号にそろえる。
- **Maturity**: 全ゲートが緑（Checks run）。公開ミラー libsekka・fcitx5-sekka はともに `v0.9.0` タグがあり、公開側 CI の直近の push 実行は success（`gh run list`、2026-11-29）。シナリオの大半が E2E で固定されている（変換・確定・登録・選び直し・ガイド・SandS・sticky shift・ヒント・辞書エラー通知・起動時間・遅延・RSS）。足場だけのものは見当たらない。`.planning/`・`specs/` は凍結履歴。
- **Recent activity**: 998 コミット。2026-11-25〜11-29 に M001〜M012 をすべて出荷（M010・M011・M012 は 11-29 の1日）。直近は M010 SandS/sticky shift（fcitx5-sekka issue #1）→ M011 版 0.8.0 → M012 SKK ヒント絞り込み（issue #3）と版 0.9.0。変更は `.project/` を除くと `libsekka/src`・`fcitx5-sekka/src`・両 README に集中。

## Finding: レビュー対象 HEAD で全テストが緑、件数は M011 時点から増えている

- **Claim**: HEAD `830e9d6` で tools/tests 60、cargo test 614 passed（1 ignored）、ctest 110/110、E2E 337 passed + 1 xfailed。M012 の INTENT が記す M011 時点（cargo 599、ctest 101、E2E 313 + 1 xfailed）から、cargo +15、ctest +9、E2E +24。
- **Source**: Checks run の各コマンド、`.project/archive/012-skk-hint-narrowing/intent/INTENT.md:105`
- **Confidence**: high
- **Why it matters here**: M013 の「既存の期待値を変えない」の基準線になる数。

## Finding: 唯一の xfail は「Henka で 変換 が上位5件に入らない」で、Phase 03.1 から赤のまま残っている

- **Claim**: `e2e/test_fuzzy_search.py:176-199` の `test_脱落_Henkaでは変換が上位5件に含まれる` が `xfail(strict=True)`。SymSpell 層で tier1 が 270 件に膨らみ、「変換」が rank 262 に沈む。理由文は解消の方向として「SymSpell層の件数上限」か「tier1内ソート基準の見直し」を挙げ、別途検討が要るとする。
- **Source**: `e2e/test_fuzzy_search.py:18-27,176-199`、E2E 実行結果の `1 xfailed`
- **Confidence**: high
- **Why it matters here**: 候補の多さの問題は M012 のヒント絞り込みと同じ動機を持つ。次の milestone の候補になりうる既知の赤で、直すと strict xfail が XPASS で落ちるので、期待値（マーカー）の変更を成功基準で先に許す必要がある。

## Finding: 憲章 IV のメモリ上限 45MB に対し実測は 40.2MB

- **Claim**: `e2e/test_rss_budget.py` の実測は差 40176kB（40.2MB）、うち辞書の mmap 33436kB。憲章の記録（40.5〜40.8MB）と同じ水準。
- **Source**: E2E ログの `[RSS]` 行、`.specify/memory/constitution.md` 原則 IV
- **Confidence**: high
- **Why it matters here**: 余裕は約 4.8MB。辞書や索引を増やす機能（例: ヒントの別索引、SymSpell の拡張）はこの枠に当たる。テストは記録専用で合否に入らない。

## Finding: 設定できるキーは個別の3項目で、汎用のキー割り当ては M012 で意図的に見送った

- **Claim**: `fcitx5-sekka/src/sekkaconfig.h` の項目は `DictionaryPath`・`UserDictionaryPath`・`TriggerKey`（KeyList）・`SandS`・`StickyShiftKey`・`HintKey` の6つ。M012 の Scope out は「キーを自由に割り当て直す汎用の仕組み」を見送り、「後で作るときは TriggerKey・StickyShiftKey・HintKey を取り込む」と書く。同じく「区切りキーをプリエディットで隠すこと」「送り仮名のある変換でのヒント」「ヒントの読みにあいまい検索」も見送り。
- **Source**: `fcitx5-sekka/src/sekkaconfig.h:33-66`、`.project/archive/012-skk-hint-narrowing/intent/INTENT.md:80-88`
- **Confidence**: high
- **Why it matters here**: M013 の候補として明示的に残された項目。設定キーを足すと `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（`.project/LESSONS.md` の M010 の教訓）。

## Finding: 残る未解決 issue は fcitx5-sekka の #2「Windows版」だけで、本文は空

- **Claim**: issue は公開リポジトリ `YuSabo90002/fcitx5-sekka` にだけあり（#1 SandS・#3 絞り込みは CLOSED、#2「Windows版」は OPEN、2026-11-28 作成、作成者は所有者本人、本文とコメントは空）。`sekka-workspace`・`libsekka` に issue は無い。
- **Source**: `gh issue list -R YuSabo90002/{sekka-workspace,libsekka,fcitx5-sekka} --state all`、`gh issue view 2 -R YuSabo90002/fcitx5-sekka --json title,body,comments,author,createdAt`
- **Confidence**: high
- **Why it matters here**: 直近2つの milestone は issue を1つずつ閉じる形だった。#2 が次の対象なら、何を「Windows版」と呼ぶかは issue から読み取れない。

## Finding: Windows 対応は fcitx5-sekka の延長ではなく、新しいフロントエンドと憲章の構成変更を要する

- **Claim**: fcitx5-sekka は fcitx5 ≥ 5.1.13 の API（`StandardPaths`・`FCITX_ADDON_FACTORY_V2`・通知アドオン）と Linux の DBus E2E に依存し、CI は ubuntu と archlinux コンテナだけ（Windows ジョブ無し）。libsekka 側の OS 依存は `sekka-dict-tool.rs:337,770` の `#[cfg(unix)]`（生成辞書を 0444 にする）だけで、依存 crate（sled・memmap2・encoding_rs）は OS 非依存の API を使っている。fcitx5-sekka の `openDictionaries` は書き込める辞書パスを拒む（CR-01、`access(W_OK)` 前提の設計、CI の ctest は root を避けて実行）。憲章はサブディレクトリを libsekka と fcitx5-sekka の2つに定める。
- **Source**: `fcitx5-sekka/CMakeLists.txt:8-23`、`.github/workflows/ci.yml`、`libsekka/bin/sekka-dict-tool.rs:330-345`、`libsekka/Cargo.toml`、`.specify/memory/constitution.md`「基本方針」「プロジェクト構成」
- **Confidence**: medium（Windows でのビルドは試していない。libsekka の可搬性は静的な確認だけ）
- **Why it matters here**: Windows 版が「Windows の IME（TSF など）として動く Sekka」なら、第3のサブツリーか別リポジトリ、Windows CI、E2E の別方式、憲章の改訂（全員一致）が要り、quick lane には収まらない。「libsekka を Windows でビルド・テストできるようにする」なら範囲は小さい。

## Finding: C ABI と状態機械が2つの巨大ファイルに集中している

- **Claim**: `libsekka/src/capi.rs` 7945 行（32 関数、`#[test]` 177）、`libsekka/src/context.rs` 7399 行（`#[test]` 154）。次に大きい `user_dict.rs` 1525 行、`candidate.rs` 1322 行。fcitx5-sekka は `sekka.cpp` 896 行。
- **Source**: `wc -l`（tracked files）、`grep -c '#\[test\]'`
- **Confidence**: high
- **Why it matters here**: 新機能はほぼ必ずこの2ファイルに触れる。task の `files` が重なりやすく、同じ wave で並列にしにくい（M010・M012 が libsekka → fcitx5-sekka の2 task 直列だったのと同じ形）。

## Finding: 憲章 IV の 5ms・1ms は測っていない（accept-drift のまま）

- **Claim**: fcitx5-sekka 側オーバーヘッド 5ms・libsekka ローカル処理 1ms を分けて測るテストは無く、M011 の裁定「#9 accept-drift, #10 accept-drift」が M012 でも保たれた。測っているのは E2E の起動時間（`test_startup_timing.py`）とフル辞書の遅延（`test_full_dict_latency.py`）と RSS。
- **Source**: `.project/archive/012-skk-hint-narrowing/intent/INTENT.md:90,107`、`e2e/` のファイル一覧
- **Confidence**: high
- **Why it matters here**: 性能に触れる milestone を選ぶと、この drift の扱いを再び決める必要がある。

## Finding: 計時用の ignored テストと doctest 0 件

- **Claim**: `user_dict.rs:1494` の `open_scan_time_is_recorded_for_1k_10k_100k_keys` は `#[ignore = "records timings for SC-006; not a pass/fail gate"]`。doctest は 0 件（公開型の doc コメントはあるがコード例は実行されない）。
- **Source**: `libsekka/src/dictionary/user_dict.rs:1492-1495`、`cargo test` の出力
- **Confidence**: high
- **Why it matters here**: 「1 ignored」は意図どおりで不具合ではない。

## Finding: 主作業ツリーの STATE.md は未コミットの変更を持ち、HEAD の STATE は M012 shipped のまま

- **Claim**: HEAD の `.project/STATE.md` は `milestone: skk-hint-narrowing`・`phase: shipped`・`branch: gsd-path/M012`。主作業ツリーは `gsd-path/M013` にいて `.project/STATE.md` が変更済み（git status の ` M`）。CHARTER.md・ROADMAP.md は無く、単一 milestone の流れ。
- **Source**: sidecar の `.project/STATE.md`、会話冒頭の git status、`ls .project`
- **Confidence**: high
- **Why it matters here**: M013 の目標はどの成果物にも書かれていない。define が一から決める。

## Apparent intent

- 利用者（作者本人）の要望を issue 1件ずつ小さな milestone で入れ、そのたびに両サブツリーの版をそろえて公開する運用に落ち着いている — M010（#1）・M012（#3）と版上げの M011、3つとも 2026-11-29 に出荷（推測）。
- SKK（ddskk）の操作感を取り込む方向にある — M010 の sticky shift、M012 の skk-hint、M012 INTENT が ddskk の文書を出典にしている（推測）。
- 次の候補として見えるもの（推測）: (a) issue #2「Windows版」、(b) M012 で見送った汎用キー割り当て・区切りキーを隠す表示・送り仮名ヒント・あいまい検索ヒント、(c) 長く赤い xfail（Henka → 変換 の埋没）の解消、(d) 憲章 IV の 5ms・1ms の計測。

## Open questions for define

- M013 の目標は何か。issue #2「Windows版」か、M012 の見送り項目か、Henka の xfail か、それ以外か。
- #2 を選ぶなら「Windows版」はどれを指すか: (1) libsekka が Windows でビルド・テストできること（CI の追加と `#[cfg(unix)]` の扱い）、(2) Windows の IME として動くフロントエンド（TSF など）、(3) 他の手段（WSL 上の fcitx5 など）。(2) なら第3のサブツリー・別リポジトリ・憲章の改訂・Windows での E2E の方式を決める必要がある。
- 汎用のキー割り当てを作るなら、既存の `TriggerKey`・`StickyShiftKey`・`HintKey` を取り込む形（M012 の見送り理由）か、設定ファイルの互換を保つか。
- Henka の埋没を直すなら、tier 設計（D-96）や SymSpell 層の件数上限（D-97）に手を入れてよいか。strict xfail を外すことを成功基準で許すか。
- 版上げ（0.10.0 など）と公開をこの milestone に含めるか（M012 は含めた）。

## Blocked areas

- Windows でのビルド・実行 — この環境は Linux のみで、試していない（静的な確認だけ）。
- 公開ミラー側の CI のうち PR 実行や Windows 相当のジョブ — 存在しないので確認対象なし。push 実行の直近3件だけ読んだ。
