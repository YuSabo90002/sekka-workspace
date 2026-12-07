# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-07（Audited HEAD f16c48654934f1514258aab4ae57966204fe9eff、検証用サイドカーで実施）
Checks run:
- `nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests`（サイドカー）→ 153 passed
- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・`nix build` は実行していない（M021 の ship の project Verify が通過済み。`.project/archive/021-post-conversion-hint/MANIFEST.md:5`「all criteria met; project verify passed」、Verify の記録は commit `8546bd0`。読み取りのみの `git diff --stat 8546bd0 f16c486 -- . ':!.project'` は空で、製品の内容は同じ）
- 読み取りのみ: `git diff --stat 5b3afa7 f16c486 -- . ':!.project'` → 7ファイル（1291行追加・6行削除）: `e2e/test_hint_after_conversion.py`（新規 644行）・`e2e/test_key_operations.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`libsekka/src/capi.rs`・`libsekka/src/context.rs`・`libsekka/src/hint.rs`。`fcitx5-sekka/src`・`fcitx5-sekka/test` の差分は無い
- 読み取りのみ: `git ls-remote origin refs/heads/master …` → master＝`f16c486`（`gsd-path/M021` の remote ブランチは無い）。タグ `milestone/021-post-conversion-hint`→`f16c486`、`mirror/fcitx5-sekka`＝`5b3afa7`、`mirror/libsekka`＝`d183493`
- 読み取りのみ: `git ls-remote` 公開 libsekka → HEAD＝`v0.12.1`＝`0fa5c3a`、公開 fcitx5-sekka → HEAD＝`v0.12.1`＝`6d66f41`。`gh api repos/YuSabo90002/<repo>/git/commits/<sha> -q .tree.sha` と `git rev-parse <rev>:<subtree>` → 公開 libsekka の tree `7bcdda19…`＝`5b3afa7:libsekka`≠`f16c486:libsekka`（`515e1845…`）、公開 fcitx5-sekka の tree `aaf5f14d…`＝`5b3afa7:fcitx5-sekka`≠`f16c486:fcitx5-sekka`（`c0ddf53d…`）
- 読み取りのみ: `gh release list` → 両リポジトリとも Latest は `v0.12.1`（libsekka 2026-12-06T11:56:57Z、fcitx5-sekka 2026-12-06T12:53:59Z）
- 読み取りのみ: `gh issue list --state open`・`gh pr list`（fcitx5-sekka・libsekka・sekka-workspace）→ 開いているのは fcitx5-sekka の #4（変換した後のヒント、2026-12-03）と #2（Windows版、2026-11-28）だけ。`gh issue view 4 --json state` → OPEN。開いた PR は無い
- 静的: `git grep` で `#[test]`・`TEST(`/`TEST_F(`・`def test_`・xfail/`#[ignore]`/DISABLED_・TODO/FIXME を数えた、`wc -l`、`git log`、`git branch -a`

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml:3` `version = "0.12.1"`、crate-type cdylib/staticlib/rlib、依存は sled 0.34・strsim・serde/serde_json・memmap2・encoding_rs、CLI `sekka-dict-tool`）。ツールチェーン Rust 1.100.1（`rust-toolchain.toml`、CI も同じ）。C++20 の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt:2` `VERSION 0.12.1`、`find_package(Fcitx5Core 5.1.13)`、`GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`pkg_check_modules(… sekka>=0.12.1)`、`-Wall -Wextra -Werror`）。E2E は pytest（`e2e/`、隔離ハーネス `e2e/conftest.py` 1491行）、`tools/tests` は pytest。Nix flake は3つ（ルートの dev shell、`libsekka/flake.nix`、`fcitx5-sekka/flake.nix:7` は公開 libsekka `github:YuSabo90002/libsekka/v0.12.1` を固定）。配布は nFPM（`*/packaging/`、.deb・.rpm）と Cachix。モノレポの CI は `.github/workflows/ci.yml`（libsekka・fcitx5-sekka（Arch コンテナ）・commitlint・tools-tests・e2e（`.github/ci/e2e.sh`）・nix）。
- **Entry points**: C ABI `libsekka/src/capi.rs`（8805行、単体テストを含む）、CLI `libsekka/bin/sekka-dict-tool.rs`、アドオン `fcitx5-sekka/src/sekka.cpp`（913行）と `sekkacandidatelist.cpp`・`sekkadictpath.cpp`・`focuspolicy.h`・`sekkaconfig.h`。公開は `tools/mirror.sh`（手順は `PUBLISHING.md`）。
- **Architecture**: libsekka が状態機械（`context.rs` 7763行）・ローマ字（`romaji.rs`）・候補（`candidate.rs`）・あいまい検索（`fuzzy.rs`・`symspell.rs`・`roman_index.rs`）・ヒント（`hint.rs` 144行）・キーの設定（`key_options.rs`）・辞書（マスターは mmap、ユーザーは sled）を持ち、`capi.rs` の C ABI でキーの振り分け（`dispatch_input`・`route_key`）まで行う。fcitx5-sekka はキーイベントと設定（変換キー・SandS・StickyShiftKey・HintKey・SelectionKeys・CandidateLayout）を C ABI に渡し、プリエディット・候補ウィンドウ・ガイドを fcitx5 の UI に写す薄い層（HintKey は `sekka.cpp:882-885` で `sekka_context_set_hint_key` に渡すだけ）。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・モノレポのコミットは日本語。コミットは Conventional Commits＋`T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`）。公開ミラーのコミットは英語（`tools/mirror.sh --messages`）。Rust の変更には `#[cfg(test)]` のテスト、C ABI には `capi.rs` のテストと GoogleTest、操作の変化には `e2e/` のテストを付ける（憲章 II）。操作の変更は README 日英を同時に直す。新しい振る舞いは `// M0NN:` のコメントで出どころを示す（`context.rs` の M021 の差分）。版上げは機能と別の milestone で行い、libsekka → 公開 → fcitx5-sekka（`flake.lock` を公開タグで作る）の順（M019・M020、`PUBLISHING.md`「公開の順序とタグ」）。integration は pull-request（`STATE.md`）。
- **Maturity**: M021 の ship で project Verify（flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/`）が通過済みで、今回の `tools/tests` は 153 passed。テストの数（静的に数えた）: Rust の `#[test]` 644（M021 前は 573）、GoogleTest の `TEST*` 120（変化なし）、`e2e/` は43ファイル・`def test_` 294。xfail・`#[ignore]`・DISABLED_ の実際の印は無い（`git grep` の当たりはコメントの中の経緯の説明だけ）。`libsekka/src`・`fcitx5-sekka/src` に TODO・FIXME は無い。
- **Recent activity**: 直近の M021（変換した後のヒント、issue #4）は libsekka の状態機械と C ABI のテスト、e2e、fcitx5-sekka の README 日英だけを変えた（2 wave・3 task、T003 は README の既存行を戻す patch）。その前の M015〜M020 は版上げ・配布・安定化（0.11.0、リリースバイナリ、0.12.0、ロック待ち、libsekka 0.12.1、fcitx5-sekka 0.12.1）。入力機能の追加は M012（ヒント）・M013（ページ送り・ラベル）・M014（あいまい補完の並べ方）・M021。

## Finding: M021 の変換した後のヒントは master にあるが未公開で、公開の両リポジトリの tree と食い違う

- **Claim**: 公開 libsekka（`0fa5c3a`、`v0.12.1`）と公開 fcitx5-sekka（`6d66f41`、`v0.12.1`）の tree は M020 の merge `5b3afa7` のサブツリーと同一で、`f16c486` のサブツリーとは異なる。`mirror/*` タグも `5b3afa7`・`d183493` のまま。差は M021 の libsekka（`context.rs`・`capi.rs`・`hint.rs`）と fcitx5-sekka の README 日英。版の文字列は両方 0.12.1 のままで、同じ「0.12.1」にヒントの機能あり（モノレポ master）と無し（公開タグ・Release）の2つの中身がある。issue #4 は OPEN のまま。
- **Source**: Checks run の tree の照合・`git ls-remote`・`git diff --stat 5b3afa7 f16c486`、`libsekka/Cargo.toml:3`、`fcitx5-sekka/CMakeLists.txt:2`、`gh issue view 4`
- **Confidence**: high
- **Why it matters here**: M021 の INTENT は「版は上げず、公開は後の版上げの milestone」（論点4 (a)）と決めていた。M022 がその版上げ・公開の準備かどうかは define で決める。M019 の INTENT と同じ「同じ版に2つの中身」の状態になっている。

## Finding: M021 は C ABI の関数を増やしておらず、機能は libsekka だけで届く

- **Claim**: `git diff 5b3afa7 f16c486 -- libsekka/src/capi.rs` で足されたのは既存の `dispatch_input`・`route_key`・`handle_registration_key` の中の分岐と `#[cfg(test)]` のテスト13本で、`extern "C"` の関数は増えていない。`fcitx5-sekka/src`・`fcitx5-sekka/test` の差分は無い。fcitx5-sekka の M021 の差分は README 日英だけ。
- **Source**: `git diff 5b3afa7 f16c486 -- libsekka/src/capi.rs | grep -E '^\+.*(extern "C"|fn |#\[test\])'`、`git diff --stat 5b3afa7 f16c486 -- fcitx5-sekka/src fcitx5-sekka/test`（空）
- **Confidence**: high
- **Why it matters here**: 公開するなら、M019 の前例（libsekka を patch 版で上げ SONAME `libsekka.so.0.12` を保てば、.deb・.rpm の fcitx5-sekka 0.12.1 の利用者は libsekka の更新だけで受け取れる）と同じ形が取れる可能性がある。ただし機能の追加なので 0.12.2 か 0.13.0（SONAME が `libsekka.so.0.13` に変わり fcitx5-sekka の再ビルドが要る）かは版の方針の判断。Nix の利用者は `fcitx5-sekka/flake.nix:7` が `v0.12.1` を固定しているので、fcitx5-sekka の flake の更新（M020 の形）までは届かない。README の変更は fcitx5-sekka の公開に入る。

## Finding: 開いている issue は #4（実装済み・未公開）と #2（Windows版、本文が空）だけ

- **Claim**: fcitx5-sekka の開いている issue は #4・#2 の2つ。libsekka・sekka-workspace には開いた issue・PR が無い。Windows 版の program の成果物はローカルブランチ `windows-sekka-plan`（`097f44f roadmap: program roadmap approved`）に残り、master の `.project/` に CHARTER・ROADMAP は無い（単一 milestone の流れ）。
- **Source**: `gh issue list --state open`・`gh pr list`（3リポジトリ）、`git branch -a`、`git log --oneline -1 windows-sekka-plan`、`ls .project`（`LESSONS.md`・`STATE.md`・`archive` のみ）
- **Confidence**: high
- **Why it matters here**: 公開・issue #4 を閉じること以外に、利用者からの未処理の要望は無い。M022 の目標は define で一から決める。

## Finding: アクティブな `.project/` に持ち越しは無い

- **Claim**: サイドカーの `.project/` は `STATE.md`（M021 の `shipped/done`、archive `021-post-conversion-hint`）・`LESSONS.md`・`archive/` だけで、`research/` は無い（DOCS-AUDIT の `planned: no` の持ち越しが無い）。M021 の MANIFEST は「Carried forward: none」。
- **Source**: `ls .project`、`ls .project/research`（無い）、`.project/archive/021-post-conversion-hint/MANIFEST.md:6`
- **Confidence**: high
- **Why it matters here**: 前の milestone から引き継ぐ義務は無い。LESSONS.md の3行（設定キーを足すときの `test_config_trigger_key.py`、置き換える操作の打鍵箇所を探して files に並べる、公開手順の経路を plan の前に一度通す）は planner に効く。

## Finding: 憲章 IV の 5ms・1ms は測られていないまま（裁定は accept-drift）

- **Claim**: `e2e/` には起動時間（`test_startup_timing.py`）・遅延（`test_latency.py`・`test_full_dict_latency.py`）・RSS（`test_rss_budget.py`、記録専用）の計測はあるが、fcitx5-sekka 側 5ms・libsekka 内 1ms を分けて測るテストは無い。M011 の「#9 accept-drift, #10 accept-drift」を M021 の INTENT の Scope out も保った。
- **Source**: `ls e2e/test_*.py`、`.project/archive/021-post-conversion-hint/intent/INTENT.md` の Scope: out
- **Confidence**: high
- **Why it matters here**: 機能・版上げのどちらの milestone でも、性能の成功基準はこの裁定を保つかを define で確認する。

## Apparent intent

- 次は M021 の機能を利用者に届ける版上げ（libsekka → 公開 → fcitx5-sekka の順で、M019・M020 と同じ2段）— 推論。根拠は M021 の INTENT の論点4 (a)「公開は後の版上げの milestone」と、M011・M015・M017・M019・M020 で機能と版上げを分けてきた前例、公開の tree が M021 を含まないこと。
- 公開の作業（mirror.sh の push・タグ・Release）そのものは milestone の外の手作業で、milestone は版の文字列・`flake.lock`・文書までを作る — 推論。根拠は `PUBLISHING.md`「公開の順序とタグ」と M019 の INTENT の Summary。
- Windows 版はすぐには再開しない — 推論。ブランチが master に入っておらず、issue #2 の本文が空。

## Open questions for define

- M022 の目標は何か: (a) M021 の機能を出す libsekka の版上げ、(b) libsekka と fcitx5-sekka の両方の版上げ（`flake.lock` は公開 libsekka のタグが要るので、1つの milestone では閉じない可能性）、(c) 別の機能（送り仮名のあるヒントなど）、(d) issue #2（Windows 版、`windows-sekka-plan` の再開）、(e) その他。
- 版上げなら版の番号: 機能の追加を 0.12.2（SONAME `libsekka.so.0.12` を保ち、既存の fcitx5-sekka 0.12.1 の .deb・.rpm がそのまま受け取れる）とするか、0.13.0（SONAME が変わり fcitx5-sekka の再ビルド・下限の変更が要る）とするか。
- fcitx5-sekka の README 日英の変更（変換した後のヒント）は fcitx5-sekka の公開でしか出ない。fcitx5-sekka も版を上げるか、README だけを master に push して版は上げないか。
- issue #4 を閉じる時点（公開の後の手作業か）。

## Blocked areas

- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・`nix build` — 実行していない（M021 の ship の project Verify の記録に依拠。`8546bd0` と `f16c486` の製品の内容は同じ）。
- issue #2 の本文が空のため、Windows 版の要望の中身は issue からは読めない（`windows-sekka-plan` の CHARTER は今回読んでいない）。
