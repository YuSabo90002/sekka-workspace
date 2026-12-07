# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-06（Audited HEAD 5b3afa77aa41d76a5bf362f53abe60ce4567d257、検証用サイドカーで実施）
Checks run:
- `nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests`（サイドカー）→ 153 passed
- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・`nix build` は実行していない（M020 の ship の project Verify が同じ製品の内容で通過済み。`.project/archive/020-fcitx5-sekka-0-12-1/MANIFEST.md:5`「all criteria met; project verify passed」。`5b3afa7` は ship commit の merge で、`.project/` 以外の差分は無い）
- 読み取りのみ: `git diff --stat d183493 5b3afa7 -- . ':!.project'` → `fcitx5-sekka/CMakeLists.txt`・`flake.lock`・`flake.nix`・`metainfo.xml.in` の4ファイル（9行追加・8行削除）
- 読み取りのみ: `git ls-remote origin` → master＝`5b3afa7`、`mirror/fcitx5-sekka`＝`5b3afa7`、`mirror/libsekka`＝`d183493`、`milestone/020-fcitx5-sekka-0-12-1`（注釈つき）→`5b3afa7`
- 読み取りのみ: `git ls-remote https://github.com/YuSabo90002/libsekka.git` → HEAD・master・`v0.12.1`＝`0fa5c3a`、`v0.12.0`＝`e6c8133`。`git ls-remote https://github.com/YuSabo90002/fcitx5-sekka.git` → HEAD・master・`v0.12.1`＝`6d66f41`、`v0.12.0`＝`7e15d6e`
- 読み取りのみ: tree の照合 `gh api repos/YuSabo90002/<repo>/git/commits/<sha> -q .tree.sha` と `git rev-parse 5b3afa7:<subtree>` → fcitx5-sekka `6d66f41`＝`5b3afa7:fcitx5-sekka`＝`aaf5f14d…`、libsekka `0fa5c3a`＝`5b3afa7:libsekka`＝`7bcdda19…`
- 読み取りのみ: `gh release list` → 両リポジトリとも `v0.12.1` が Latest（libsekka 2026-12-06T11:56:57Z、fcitx5-sekka 2026-12-06T12:53:59Z）。`gh release view v0.12.1 --repo YuSabo90002/fcitx5-sekka` の添付 → `.rpm` 2（fc44・fc45）・`.deb` 1（ubuntu26.04）・`SHA256SUMS`。`gh run list --repo YuSabo90002/fcitx5-sekka --limit 4` → `v0.12.1` の Release・Nix、master の CI・Nix がすべて success
- 読み取りのみ: `gh issue list --repo YuSabo90002/{fcitx5-sekka,libsekka,sekka-workspace} --state all`・`gh issue view 4|2|3|1 --repo YuSabo90002/fcitx5-sekka` → 開いているのは fcitx5-sekka の #4・#2 だけ（libsekka・sekka-workspace に issue は無い。開いた PR も無い）
- 読み取りのみ: `git log windows-sekka-plan`・`git show windows-sekka-plan:.project/ROADMAP.md` → ローカルブランチ `windows-sekka-plan`（`097f44f roadmap: program roadmap approved`、基点は M014 の merge `9f597a2`）に Windows 版 program の CHARTER・ROADMAP（M001 tsf-walking-skeleton〜M006 publish-windows-sekka）がある
- 静的: `git grep` で xfail・skip・TODO・FIXME を検索、`wc -l`・`grep -c` でテストの数を数えた（下の Map）

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml:3` `version = "0.12.1"`、SONAME `libsekka.so.0.12`、依存は sled・strsim・serde/serde_json・memmap2・encoding_rs）。ツールチェーン Rust 1.100.1（`rust-toolchain.toml`）。C++20 の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.12.1)`、`:28-29` `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.1`・`sekka>=0.12.1`、`find_package(Fcitx5Core 5.1.13)`）。E2E は pytest＋jeepney（`e2e/`）、`tools/tests` は pytest。Nix flake は3つ（ルートの dev shell、`libsekka/flake.nix`、`fcitx5-sekka/flake.nix` は公開 libsekka `v0.12.1` を固定）。配布は nFPM（.deb・.rpm）と Cachix。モノレポの CI は `.github/workflows/ci.yml` の1本。
- **Entry points**: C ABI `libsekka/src/capi.rs`（8392行、単体テストを含む）、CLI `libsekka/bin/sekka-dict-tool.rs`、アドオン `fcitx5-sekka/src/sekka.cpp`（`SekkaEngine`、913行）と `sekkacandidatelist.cpp`・`sekkadictpath.cpp`。公開は `tools/mirror.sh`（手順は `PUBLISHING.md`）。
- **Architecture**: libsekka が状態機械（`context.rs` 7651行、`ConversionState` は `Input`・`Converting`・`Selecting` の3つに、`last_commit` の「第1候補を置いた状態」が加わる）・ローマ字・候補・あいまい検索（`fuzzy.rs`・`symspell.rs`・`roman_index.rs`）・ヒント（`hint.rs` 119行）・辞書（マスターは mmap、ユーザーは sled）を持ち、`capi.rs` の C ABI で公開する。fcitx5-sekka はキーイベントと設定（変換キー・SandS・StickyShiftKey・HintKey・SelectionKeys・CandidateLayout）を C ABI に渡し、プリエディット・候補ウィンドウ・ガイドを fcitx5 の UI に写す薄い層。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・モノレポのコミットは日本語。コミットは Conventional Commits＋`T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`）。公開ミラーのコミットは英語（`--messages`）。Rust の変更には `#[cfg(test)]` のテスト、C ABI には `capi.rs` のテストと GoogleTest、操作の変化には `e2e/` のテストを付ける（憲章 II）。操作の変更は README（日英）の「操作」の表を同時に直す（M010・M012・M013 の前例）。設定のキーを足すときは `e2e/test_config_trigger_key.py` の期待の集合を変えることを define で例外として書く（`.project/LESSONS.md` の 010 の行）。integration は pull-request（`STATE.md`）。
- **Maturity**: M020 の ship で project Verify（flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/`）が通過済み。今回の `tools/tests` は 153 passed。テストの数（静的に数えた）: Rust の `#[test]` 573、GoogleTest の `TEST*` 120、`e2e/` は42ファイル・277関数。xfail・`#[ignore]`・DISABLED は無い（`GTEST_SKIP` は root で実行したときの権限のテスト5か所、`tools/tests/test_fetch_skkjisyo.py` は cmake が無いときだけ skip）。公開の両リポジトリはモノレポ HEAD と tree が一致し、`v0.12.1` の Release と CI が success。
- **Recent activity**: 入力機能の最後の追加は M012（ヒント、0.9.0）・M013（候補ウィンドウのページ送り・ラベル、0.10.0）・M014（あいまい補完の並べ方）。M015〜M020 の6つはすべて版上げ・配布・安定化（0.11.0、リリースバイナリ、0.12.0、0.12.0 の公開準備とロック待ち、libsekka 0.12.1、fcitx5-sekka 0.12.1）。M020 の製品の差分は版の文字列と `flake.lock` の4ファイルだけ。

## Finding: 公開・取り込みに残りは無く、M021 は白紙から始まる

- **Claim**: origin の master・`mirror/fcitx5-sekka` はともに `5b3afa7`、`mirror/libsekka` は `d183493`（その後 libsekka のサブツリーに変更は無い）。公開 fcitx5-sekka `6d66f41`・libsekka `0fa5c3a` の tree はモノレポ HEAD のサブツリーと同一で、両方の `v0.12.1` の Release（各 .rpm 2・.deb 1・`SHA256SUMS`）と CI・Nix が success。アクティブな `.project/` には `research/` が無く、DOCS-AUDIT の持ち越し（`planned: no`）も CHARTER・ROADMAP も無い（単一 milestone の流れ）。
- **Source**: Checks run の `git ls-remote`・tree の照合・`gh release`・`gh run list`、`ls .project`（`LESSONS.md`・`STATE.md`・`archive` のみ）
- **Confidence**: high
- **Why it matters here**: M021 には前の milestone から引き継ぐ義務（公開待ち・lock 待ち・持ち越しの裁定）が無い。目標は define で一から決める。

## Finding: 開いている issue は2つで、#4 は打鍵の表と決めることを既に書いてある

- **Claim**: fcitx5-sekka issue #4「変換した後（候補を選んでいる最中）にもヒントで絞り込みたい」（2026-12-03、作者本人）は、今の動き（`Kandou` Ctrl-J → 感動、続けて `;` で感動が確定し `;` から次の入力）、ddskk の skk-hint の▼モードの動き（`skk-hint-inhibit-kakutei` で確定を止め、`;aida` SPC で▼間道）、決めること3つ（受け付ける状態＝第1候補を置いただけの状態か選び直しの状態か、選び直し中の `;` の後の `aida` と既定のラベル `a s d f j k l` の `a`・`d` のぶつかり、ヒントの入力を終えるキーと取消の戻り先）を書いている。送り仮名のあるヒントは 0.9.0 で見送ったままと書く。issue #2「Windows版」は本文が空。libsekka・sekka-workspace には issue が無い。#1（SandS）・#3（ヒント）は v0.8.0・v0.9.0 で閉じた。
- **Source**: `gh issue view 4 --repo YuSabo90002/fcitx5-sekka --json title,body,…`、`gh issue list --state all`
- **Confidence**: high
- **Why it matters here**: #4 を M021 に選ぶなら、define で問うべき論点は issue に揃っている。操作の変化なので、打鍵の表で全案を並べてから決める形になる（作者の記録の方針）。

## Finding: 今のヒントは「変換前の入力状態」だけで受け付ける作りで、#4 は状態機械の変更になる

- **Claim**: `Context::accepts_hint_key`（`libsekka/src/context.rs:539-551`）は、`state != ConversionState::Input` か `last_commit.is_some()`（第1候補を置いた状態）のとき false を返す。ヒントの分割と絞り込み（`context.rs:1823-1870`、`hint::split_hint`・`hint::narrow`）は Ctrl-J の時点でローマ字バッファ全体（`Kandou;aida`）から作る。第1候補を置いた状態・選び直し中に、ヒントの読みを溜める場所は無い。選び直し中の英小文字はラベルのキーとして確定に使われる（README「操作」の表、`SelectionKeys` 既定 `asdfjkl`）。
- **Source**: `libsekka/src/context.rs:55-73,539-551,1823-1870`、`fcitx5-sekka/README.md:31-60,161-192`
- **Confidence**: high（コードの読み）。#4 の実装の大きさは medium（推論）
- **Why it matters here**: #4 は fcitx5-sekka だけでは閉じず、libsekka の状態（ヒントを打っている間の一時的な状態）と C ABI、fcitx5-sekka のキーの振り分け、README 日英、e2e を跨ぐ。版は libsekka・fcitx5-sekka の両方が動き、公開も両方になる見込み。

## Finding: Windows 版の program はローカルブランチに roadmap 承認済みのまま残っている

- **Claim**: ローカルブランチ `windows-sekka-plan`（`097f44f`、M014 の merge `9f597a2` から分岐）に CHARTER・ROADMAP・program SYNTHESIS・研究の成果（evidence 6件と DOCS-AUDIT）があり、ROADMAP は M001 tsf-walking-skeleton（active）〜M006 publish-windows-sekka の6つ。master の `.project/` には CHARTER・ROADMAP は無い。
- **Source**: `git log --oneline -5 windows-sekka-plan`、`git show windows-sekka-plan --stat`、`git show windows-sekka-plan:.project/ROADMAP.md`
- **Confidence**: high（存在）。取りやめの経緯は作者の記録による（medium）
- **Why it matters here**: issue #2 を M021 で扱うなら、このブランチの成果物は M014 時点の codebase に基づいており、そのまま使えるかは要確認。program flow（CHARTER）に戻すかは単一 milestone の流れと別の判断になる。

## Finding: 憲章 IV の 5ms・1ms は測られていないまま（裁定は accept-drift）

- **Claim**: `e2e/` には起動時間（`test_startup_timing.py`）・フル辞書の遅延（`test_full_dict_latency.py`）・RSS（`test_rss_budget.py`、記録専用）の計測はあるが、fcitx5-sekka 側 5ms・libsekka 内 1ms を分けて測るテストは無い。M011 で「#9 accept-drift, #10 accept-drift」と裁定され、M020 INTENT の Scope out もそれを保つ。
- **Source**: `ls e2e/test_*.py`、`.project/archive/020-fcitx5-sekka-0-12-1/intent/INTENT.md:68`
- **Confidence**: high
- **Why it matters here**: 新しい機能の milestone でも、性能の成功基準はこの裁定を保つかを define で確認する（docs auditor の持ち越しにも出うる）。

## Apparent intent

- 版上げ・配布の連続（M015〜M020）が終わり、公開の両リポジトリが 0.12.1 でそろったので、次は入力機能に戻る段階にある — 推論。根拠は Recent activity と、開いている issue が機能の要望（#4）とプラットフォーム（#2）だけであること。
- 最も具体化している次の機能は #4（変換した後のヒント）— 推論。根拠は作者本人が 2026-12-03 に打鍵の表・ddskk の出典・決めること3つまで書いて開いていること、M012 の「送り仮名のあるヒント」の見送りが関連として残ること。
- Windows 版は一度 roadmap まで進めて取りやめており、すぐには再開しない — 推論、作者の記録とブランチが master に入っていないことによる。

## Open questions for define

- M021 の目標は何か: (a) issue #4（変換した後のヒント）、(b) 送り仮名のあるヒント（M012 の見送り）、(c) issue #2（Windows 版、`windows-sekka-plan` の program を再開するか）、(d) その他の改善。
- #4 を選ぶ場合: ヒントを受け付ける状態（第1候補を置いただけの状態・選び直し中・両方）。
- #4 を選ぶ場合: `;` の後の英字とラベルのキー（既定 `asdfjkl`）のぶつかりをどう扱うか（ヒントを打っている間の一時的な状態を作るか）。ラベルが数字（`SelectionKeys`＝`1234567890`）のときに挙動を変えるか。
- #4 を選ぶ場合: ヒントの入力を終えるキー（Ctrl-J か）と、Esc・Ctrl-G・BackSpace の戻り先。絞り込みが0件のときの扱いを変換前のヒント（本体の候補のまま）とそろえるか。
- 機能の milestone で版上げと公開まで含めるか（M012・M013 は機能と版上げを分けずに出した前例を確認する）。issue #4 を閉じるのは公開の後の手作業か。

## Blocked areas

- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・`nix build` — 実行していない（M020 の ship の project Verify の記録に依拠。製品の内容は同じ）。
- issue #2 の本文が空のため、Windows 版の要望の中身は issue からは読めない（`windows-sekka-plan` の CHARTER を参照する必要がある。今回は ROADMAP の見出しだけを読んだ）。
