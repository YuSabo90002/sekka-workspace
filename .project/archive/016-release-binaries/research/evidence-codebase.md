# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-03（Audited HEAD `e186de39874a20366215055d96437e553974f64c`、M015 取り込み後）
Checks run: すべて verify sidecar（`.../verify/inspect-codebase`、HEAD `e186de3`、開始時の作業ツリーはクリーンで `--ignored` も空）で `nix develop --command` の中から実行。M015 の Project verify（`.project/archive/015-version-0-11-0/plan/PLAN.md:5`）と同じ順。
- `rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`（dev shell の表示は cmake 4.1.2・fcitx5 5.1.16）
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 60 passed
- `(cd libsekka && cargo build --offline)` → rc 0
- `cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib` → rc 0、`pkg-config --modversion sekka` → `0.11.0`
- `cargo test --offline` → lib 568 passed・1 ignored、bin 21、tests 14・3・18・1、doctest 0。合計 625 passed、0 failed
- `cargo clippy --offline --all-targets -- -D warnings` → rc 0
- `cargo fmt --check` → rc 0
- `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"`・`cmake --build ... --parallel`・`cmake --install ...` → いずれも rc 0
- `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 120/120 passed
- `SEKKA_E2E_REQUIRE_FULLDICT=1 pytest -p no:cacheprovider -q -rsx -s --basetemp=/tmp/inspect-codebase-m016-e2e`（`e2e/` で、`e2e/conftest.py` の隔離ハーネス経由）→ 364 passed in 526.29s、xfail 0、rc 0。`[RSS]` 差 = 61596kB − 21380kB = 40216kB（40.2MB）、うち辞書 33424kB。`[SC5]` フル辞書 Kanji Ctrl-J 中央値 1.661ms・最大 2.203ms。`[M014]` 5語の位置 3・19・2・0・0、件数 270・660・363・95・40
- 読み取りのみ: `gh issue list --state all`・`gh run list`・`gh release list`（3 リポジトリ）、`gh issue view 2 -R YuSabo90002/fcitx5-sekka`、`git ls-remote`（origin、公開2リポジトリ）、`git log`・`git diff --stat`・`git show windows-sekka-plan:...`（主作業ツリーの読み取り）
- ログ: `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/09655e16-d4fa-47f6-a564-c16233ecf773/scratchpad/m016/verify.log`
- 後片付け: `/tmp/inspect-codebase-m016-e2e` は削除した。sidecar には git 無視のビルド出力（`.sekka-prefix/`・`libsekka/target/`・`fcitx5-sekka/build/` など6項目）が残る。追跡ファイルの変更・未追跡ファイルは無い（`git status --short` は空）。

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1 固定、edition 2021）の crate `sekka` 0.11.0（`libsekka/Cargo.toml:3`、cdylib/staticlib/rlib、依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8）。cbindgen + cargo-c で C ヘッダと pkg-config（`sekka`、SONAME `libsekka.so.0.11`）。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.11.0（`fcitx5-sekka/CMakeLists.txt:2,28-29`、`pkg_check_modules(SEKKA ... sekka>=0.11.0)`、Fcitx5Core 5.1.13 以上、`-Wall -Wextra -Werror`、GoogleTest）。E2E は Python（pytest + jeepney、自前 dbus-daemon）。開発環境は Nix flake。M015 で変わったのは版の数字だけで、依存・ツールチェーンは不変。
- **Entry points**: fcitx5 がアドオン `sekka.so` を読み込む（`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine`）。キーは `SekkaEngine::keyEvent` → `SekkaState::keyEvent` → C ABI `sekka_context_process_key_event`。辞書変換 CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）。C ABI は `extern "C"` 33 関数（`libsekka/src/capi.rs`、M013 以降不変）。
- **Architecture**: libsekka が状態機械（`context.rs` の `SekkaContext`）・ローマ字・候補構築（`candidate.rs`、`context.rs` の `lookup_dictionary` と tier1 の並べ方）・あいまい検索（`fuzzy.rs` の Jaro-Winkler、`symspell.rs`）・ヒント・キー設定・辞書（mmap のマスター辞書、sled のユーザー辞書）を持つ。fcitx5-sekka は設定（8項目）・辞書パス探索・候補ウィンドウ（libsekka の順と位置を写すだけ）・通知の薄い層。E2E は隔離 fcitx5 に DBus の `ProcessKeyEvent` を送り、プリエディット・確定文字列・`UpdateClientSideUI` を見る。M015 で構造は変わっていない。
- **Conventions**: Rust は snake_case・clippy 警告ゼロ・fmt。`unsafe` は `capi.rs` と `immutable_dict.rs` の `Mmap::map` だけ。C++ は fcitx5 流の camelCase。公開サブツリー内のコメントと `README.en.md` は英語、`e2e/` と文書は日本語。テストは Rust 内蔵＋`libsekka/tests/`、GoogleTest（`fcitx5-sekka/test/*_test.cpp` 12 ファイル）、E2E（`e2e/test_*.py` 41 ファイル、`def test_` 275 個）。版上げは M011・M015 と同じ形（`Cargo.toml`・`Cargo.lock` の1行、`CMakeLists.txt` の3か所、metainfo の `<release>` を先頭に1行）。既存期待値を変えないことを成功基準に置く運用。コミット件名は Conventional Commits と GSD Path の `T###:`・`plan:`・`build:`・`ship:`・`integrate:`（`tools/commitlint.py`）。公開ミラーの件名は英語（`tools/mirror.sh --messages`）。
- **Maturity**: 全ゲートが緑（Checks run）。件数は M014・M015 の出荷時と同じ（cargo 625、ctest 120、E2E 364、xfail 0）。ignored は計時用の1件だけ。足場だけのものは見当たらない。`.planning/`・`specs/` は凍結履歴。
- **Recent activity**: 1027 コミット（`git log --oneline | wc -l`）。2026-11-25〜12-03 に M001〜M015 を出荷。M014（`9f597a2`）→ M015（`e186de3`）は8コミットで、`.project/` を除く差分は6ファイル +8/−7（版の数字と libsekka README 日英の1文）。M013（`950fadf`）からでは13ファイル +1959/−109 で、中身は `libsekka/src/context.rs`（tier1 の並べ方）と `e2e/` の4ファイル。`fcitx5-sekka/src/`・`capi.rs` は M013 以降変わっていない（`git diff --stat 950fadf e186de3 -- fcitx5-sekka/src libsekka/src/capi.rs` が空）。

## Finding: レビュー対象 HEAD で全テストが緑、件数は M015 の出荷時と一致

- **Claim**: HEAD `e186de3` で tools/tests 60、cargo test 625 passed（1 ignored）、ctest 120/120、E2E 364 passed・xfail 0。`pkg-config --modversion sekka` は `0.11.0`。M015 wave review の記録（tools/tests 60、E2E 364 passed）と一致する。
- **Source**: Checks run の各コマンド、`.project/archive/015-version-0-11-0/review/wave-1.cycle1.md:11`
- **Confidence**: high
- **Why it matters here**: M016 の「既存の期待値を変えない」の基準線になる数。

## Finding: M015 の公開は済んでいて、公開待ちの変更は無い

- **Claim**: origin の `mirror/libsekka`・`mirror/fcitx5-sekka` タグはともに `e186de3`。公開 libsekka の `master` と `v0.11.0` は `842cca7`（件名 `chore(libsekka): release 0.11.0`、直前に M014 の `f629811 feat(libsekka): put readings that add one kana at the end first among fuzzy matches`）、公開 fcitx5-sekka の `master` と `v0.11.0` は `4c84138`（直前に `f07cb13 docs(fcitx5-sekka): ...`）。公開2リポジトリの `release 0.11.0` の push CI はともに success（libsekka run 47117475308、fcitx5-sekka run 47117493630）。origin の master の push CI（PR #15 の取り込み、run 47115275619）も success。origin に `milestone/015-version-0-11-0` タグ（→ `e186de3`）がある。
- **Source**: `git ls-remote` origin・公開2リポジトリ、`git log --oneline -4 {libsekka,fcitx5-sekka}-public/master`、`gh run list -R YuSabo90002/{sekka-workspace,libsekka,fcitx5-sekka} --limit 3`
- **Confidence**: high
- **Why it matters here**: M015 の時のように「未公開の変更を出す版上げ」が前提になる milestone ではない。M016 は機能から選べる。次に公開するときは 0.11.x / 0.12.0 の版上げが要る。

## Finding: GitHub Release は公開2リポジトリとも1つも無い

- **Claim**: `gh release list -R YuSabo90002/libsekka`・`-R YuSabo90002/fcitx5-sekka` の出力は空。公開はタグ（`v0.1.0`〜`v0.11.0` のうち少なくとも `v0.10.0`・`v0.11.0`）だけで行われている。
- **Source**: `gh release list` の2コマンド、`git ls-remote` の `refs/tags/v0.1[01].0`
- **Confidence**: high
- **Why it matters here**: M015 INTENT は GitHub Release を Scope out の公開手順に含めていた。利用者向けの配布物（リリースノート・tarball）を作るなら別の作業になる。

## Finding: Windows版の program は取りやめられ、材料はローカルブランチだけにある

- **Claim**: ローカルブランチ `windows-sekka-plan`（先頭 `097f44f roadmap: program roadmap approved`、親は `9f597a2`）に `.project/CHARTER.md`（windows-sekka、TSF の薄い層・第3のサブツリー `windows-sekka/`・憲章改訂を含む）・`ROADMAP.md`・`SYNTHESIS.md`・研究の evidence 6本がある（計 12 ファイル +2175）。master には入っていない。M015 の inspect の STATE ログに「Windows版 program (097f44f) cancelled by user, kept on local branch windows-sekka-plan」。公開 fcitx5-sekka の issue #2「Windows版」は OPEN のままで、本文もコメントも空。
- **Source**: `git log --oneline -5 windows-sekka-plan`、`git diff --stat e186de3...windows-sekka-plan`、`git show windows-sekka-plan:.project/CHARTER.md`、sidecar の `.project/STATE.md`（2026-12-03 inspect の行）、`gh issue view 2 -R YuSabo90002/fcitx5-sekka --json body,comments`
- **Confidence**: high
- **Why it matters here**: 取りやめは issue #2 を閉じる・保留にする操作を伴っていない。M016 で Windows 対応を扱わない場合も、issue #2 をどう扱うか（コメント・ラベル・close）は利用者に見える未決として残る。Windows の材料は master に無いので、M016 の inspect・define の入力にはならない。

## Finding: 憲章 IV のメモリ上限 45MB に対し実測は 40.2MB で変わらない

- **Claim**: `e2e/test_rss_budget.py` の実測は差 40216kB（40.2MB）、うち辞書の mmap 33424kB、libsekka.so 1548kB、sekka.so 156kB。M014 inspect 時の 40204kB とほぼ同じ。
- **Source**: E2E ログの `[RSS]` 行、`.specify/memory/constitution.md` 原則 IV
- **Confidence**: high
- **Why it matters here**: 余裕は約 4.8MB。索引や辞書を増やす機能はこの枠に当たる。テストは記録専用で合否に入らない。

## Finding: あいまい一致の並び（M014）の位置は M014 出荷時のまま

- **Claim**: E2E の `[M014]` 行で、変換（Henka）3、時間（Jika）19、新聞（Shinbu）2、説明（Setsume）0、勉強（Benkyo）0。件数 270・660・363・95・40 は基準線どおり。Jika の 時間 は 19 で、1ページ7件の候補ウィンドウでは3ページ目。tier2（JW<1.0）の中の並び、末尾以外の1かな落ちは M014 の範囲外で未測定。
- **Source**: E2E ログの `[M014]` 行（`e2e/test_fuzzy_reselect_order.py`）
- **Confidence**: high
- **Why it matters here**: あいまい一致の並びをさらに触る milestone では、この位置と多重集合の基準線（`e2e/fixtures/fuzzy-reselect-baseline.json`）が「変えない」の基準になる。

## Finding: M012・M013・M014 からの見送り項目は M015 でも未着手

- **Claim**: 設定は `fcitx5-sekka/src/sekkaconfig.h` の8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）で不変。M012 の見送り（汎用のキー割り当て・区切りキーをプリエディットで隠す・送り仮名のある変換でのヒント・ヒントの読みにあいまい検索）、M013 wave review の非ブロッキングの読み（単語登録の候補ウィンドウの Ctrl-M・選び直し中の Ctrl-M）は、M014・M015 の差分（`fcitx5-sekka/src/` 無し）に含まれない。M014 の非ブロッキングの指摘 (1) `e2e/test_fuzzy_search.py:188` の docstring「xfailマーカーと理由のみを足してある」も残っている（実ファイルの `:186-189`）。
- **Source**: `git diff --stat 950fadf e186de3 -- fcitx5-sekka/src libsekka/src/capi.rs e2e`、`fcitx5-sekka/src/sekkaconfig.h:50-93`、`e2e/test_fuzzy_search.py:186-189`、`.project/archive/015-version-0-11-0/research/evidence-codebase.md`（M015 inspect の同じ Finding）
- **Confidence**: high
- **Why it matters here**: M016 の候補の多くはここから出る。設定キーを足すと `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（`.project/LESSONS.md` の M010 の教訓）。選び直し・登録に触れる E2E を task の files に並べるときは打鍵する箇所から探す（M013 の教訓）。

## Finding: 憲章 IV の 5ms・1ms は測っていない（accept-drift のまま）

- **Claim**: fcitx5-sekka 側オーバーヘッド 5ms・libsekka ローカル処理 1ms を分けて測るテストは無い。M011 の裁定「#9 accept-drift, #10 accept-drift」が M015 でも Scope out と Doc-vs-code rulings に置かれた。測っているのは E2E の起動時間・フル辞書の Ctrl-J 遅延（Kanji 中央値 1.661ms）・RSS。M015 MANIFEST の Carried forward は none。
- **Source**: `.project/archive/015-version-0-11-0/intent/INTENT.md`（Scope out・Current state）、`.project/archive/015-version-0-11-0/MANIFEST.md:7`
- **Confidence**: high
- **Why it matters here**: 性能に触れる milestone を選ぶと、この drift の扱いを再び決める必要がある。DOCS-AUDIT の carry-forward は無い。

## Finding: 主作業ツリーは gsd-path/M016 で STATE.md が inspect/active、ローカルの master は古い

- **Claim**: HEAD の `.project/STATE.md` は M015 shipped（`branch: gsd-path/M015`、`archive: .project/archive/015-version-0-11-0`）。主作業ツリーは `gsd-path/M016` にいて、未コミットの STATE.md が `milestone: null`・`phase: inspect`・`status: active`・`branch: gsd-path/M016` で、ログに base `e186de3` の bind の行が足されている。CHARTER.md・ROADMAP.md は master に無く単一 milestone の流れ。`.project/LESSONS.md` は2行（M010・M013）。ローカルの `master` は `af0ddd7`（2026-11-11）のままで、`origin/master` は `e186de3`。
- **Source**: sidecar の `.project/STATE.md:1-15`、主作業ツリーの `git diff .project/STATE.md`、`git log -3 master`、`git ls-remote origin refs/heads/master`
- **Confidence**: high
- **Why it matters here**: M016 の目標はどの成果物にも書かれていない。define が一から決める。ローカル master の遅れは WORKFLOW が「harmless」とする範囲で、bind は remote の SHA を使っている。

## Apparent intent

- 作者本人の要望や長く残った赤を小さな milestone で1つずつ片付け、機能の milestone と版上げ・公開の milestone を交互に置いている — M011（0.8.0）、M012〜M014（機能）、M015（0.11.0）（推測）。
- 大きな方向転換（Windows版）は一度 program として計画まで進めたうえで取りやめ、Linux（fcitx5）版の磨き込みに戻った（推測、`windows-sekka-plan` と STATE ログから）。
- 次の候補として見えるもの（推測）: (a) M012 の見送り（汎用キー割り当て・区切りキーを隠す表示・送り仮名のある変換でのヒント・ヒントの読みのあいまい検索）、(b) あいまい一致の並びの続き（tier2 の中、末尾以外の1かな落ち、Jika の 時間 が19位）、(c) M013 の非ブロッキングの読み（登録中・選び直し中の Ctrl-M）の締め、(d) 小さな後始末（`e2e/test_fuzzy_search.py:188` の古い docstring）、(e) 憲章 IV の 5ms・1ms の計測、(f) issue #2 の扱いの整理、(g) 配布（GitHub Release など）。

## Open questions for define

- M016 の目標は何か。M012 の見送り項目（どれか）、あいまい一致の並びの続き、M013 の残りの読み（Ctrl-M）、後始末、性能計測、配布、それ以外のどれか。
- issue #2「Windows版」を M016 で扱うか（close・取りやめの説明のコメント・保留のまま）。扱わないなら Scope out に明記するか。
- M016 の結果を公開するか。するなら版上げ（0.11.1 / 0.12.0）を同じ milestone に入れるか、M011・M015 のように別にするか。
- あいまい一致をさらに触るなら、M014 の5語の位置（3・19・2・0・0）と多重集合の基準線を「変えない」の基準にするか。完全一致の無い入力の第1候補が変わることを再び許すか。
- 設定キーを足す目標を選ぶなら、`e2e/test_config_trigger_key.py` の期待集合に新しいキーを足すことを define で先に例外として書くか（LESSONS M010）。

## Blocked areas

- Windows でのビルド・実行 — この環境は Linux のみで試していない（`windows-sekka-plan` の文書を読んだだけ）。
- sidecar の git 無視のビルド出力 — 削除しなかった（追跡ファイル・未追跡ファイルの変更は無い）。
