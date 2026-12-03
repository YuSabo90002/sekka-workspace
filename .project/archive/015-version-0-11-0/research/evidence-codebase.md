# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-30（Audited HEAD `9f597a2eec51f4e2e9293ee3e7edf98549cc0913`、M014 取り込み後）
Checks run: すべて verify sidecar（`.../verify/inspect-codebase`、HEAD `9f597a2`、開始時の作業ツリーはクリーン）で `nix develop --command` の中から実行。M014 の Project verify（`.project/archive/014-fuzzy-completion-ranking/plan/PLAN.md:5`）と同じ順。
- `rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`（dev shell の表示は cmake 4.1.2・fcitx5 5.1.16）
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 60 passed
- `(cd libsekka && cargo build --offline)` → rc 0
- `cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib` → rc 0、`pkg-config --modversion sekka` → `0.10.0`
- `cargo test --offline` → lib 568 passed・1 ignored、bin（sekka-dict-tool）21、tests/realtime_guide 14、romaji_debt 3、slash_separator 18、uppercase_rescue 1、doctest 0。合計 625 passed、0 failed、rc 0
- `cargo clippy --offline --all-targets -- -D warnings` → rc 0
- `cargo fmt --check` → rc 0
- `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"`・`cmake --build ... --parallel`・`cmake --install ...` → いずれも rc 0
- `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 120/120 passed
- `SEKKA_E2E_REQUIRE_FULLDICT=1 pytest -p no:cacheprovider -q -rsx --basetemp=/tmp/inspect-codebase-m015-e2e -s`（`e2e/` で、`e2e/conftest.py` の隔離ハーネス経由）→ 364 passed in 524.65s（xfail 0）、rc 0。`[RSS]` 差 = 61584kB − 21380kB = 40204kB（40.2MB）、うち辞書 33424kB。`[SC5]` フル辞書 Kanji Ctrl-J 中央値 1.623ms・最大 2.813ms
- 読み取りのみ: `gh issue list --state all`（3 リポジトリ）、`gh run list`（3 リポジトリ）、`git ls-remote`（origin のタグ・`mirror/*`、公開2リモートのタグ・ブランチ）
- ログ: `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/09655e16-d4fa-47f6-a564-c16233ecf773/scratchpad/{summary,rust,cpp,e2e}.log`
- 後片付け: 実行で生じた git 無視のビルド出力（`.sekka-prefix/`・`libsekka/target/`・`fcitx5-sekka/build/`・`__pycache__/`）は GSD Path のガードが削除を拒んだため sidecar に残っている（`git status --short` は空、`--ignored` で6項目）。`/tmp/inspect-codebase-m015-e2e` は削除した。

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1 固定、edition 2021）の crate `sekka` 0.10.0（`libsekka/Cargo.toml:3`、cdylib/staticlib/rlib、依存は sled・strsim・serde/serde_json・memmap2・encoding_rs）。cbindgen + cargo-c で C ヘッダと pkg-config（`sekka`）。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.10.0（`fcitx5-sekka/CMakeLists.txt:2,28-29`、`pkg_check_modules(SEKKA ... sekka>=0.10.0)`、`-Wall -Wextra -Werror`、GoogleTest）。E2E は Python（pytest + jeepney、自前 dbus-daemon）。開発環境は Nix flake。M014 で版・依存・ツールチェーンは変わっていない。
- **Entry points**: fcitx5 がアドオン `sekka.so` を読み込む（`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine`）。キーは `SekkaEngine::keyEvent` → `SekkaState::keyEvent` → C ABI `sekka_context_process_key_event`。辞書変換 CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）。C ABI は `extern "C"` 33 関数（`capi.rs`、M014 で不変）。
- **Architecture**: libsekka が状態機械（`context.rs` の `SekkaContext`）・ローマ字・候補構築（`candidate.rs` の `sort_candidates` が段の順と学習の先頭、`context.rs:2173` の `lookup_dictionary` が段ごとの候補を作る）・あいまい検索（`fuzzy.rs` の Jaro-Winkler、`symspell.rs`）・ヒント・キー設定・辞書（mmap のマスター辞書、sled のユーザー辞書）を持つ。M014 で tier1（SymSpell の段）のキー順が `context.rs:2300` の `sort_by_cached_key` のタプル（距離 → 送りあり後 → 末尾に1かな足したキーを先 → Hepburn どうしの Levenshtein → 長さの差 → かなキー昇順）になった。件数無制限（D-97、`context.rs:2313`）は不変。fcitx5-sekka は設定・辞書パス探索・候補ウィンドウ（libsekka の順と選ぶ位置を写すだけ）・通知の薄い層。E2E は隔離 fcitx5 に DBus の `ProcessKeyEvent` を送り、プリエディット・確定文字列・`UpdateClientSideUI` を見る。
- **Conventions**: Rust は snake_case・clippy 警告ゼロ・fmt。`unsafe` は `capi.rs` と `immutable_dict.rs` の `Mmap::map` だけ。C++ は fcitx5 流の camelCase。公開サブツリー内のコメントは英語、`e2e/` と文書は日本語。テストは Rust 内蔵（`capi.rs` に 184、`context.rs` に 157 の `#[test]`）＋ `libsekka/tests/`、GoogleTest（`fcitx5-sekka/test/*_test.cpp` 12 ファイル）、E2E（`e2e/test_*.py` 41 ファイル、`def test_` 275 個、マーカー `e2e`・`fulldict`・`slow`）。既存期待値を変えないことを成功基準に置き、変えてよい箇所を INTENT で名指しする運用（M014 SC6）。コミット件名は Conventional Commits と GSD Path の `T###:`・`plan:`・`build:`・`ship:`・`integrate:`（`tools/commitlint.py`）。直近の milestone は 2 task（libsekka → `e2e/`・fcitx5-sekka の直列）。
- **Maturity**: 全ゲートが緑（Checks run）。M014 で E2E に残っていた唯一の strict xfail（Henka）が消え、E2E の xfail は 0（`grep -rn '@pytest.mark.xfail' e2e/` が空）。ignored は計時用の1件だけ（`user_dict.rs:1494`）。足場だけのものは見当たらない。`e2e/make_fuzzy_reselect_baseline.py` はテストではなく基準線 `e2e/fixtures/fuzzy-reselect-baseline.json` を作る生成スクリプト（HEAD `950fadf` の libsekka を別にビルドして `inspect-candidates` を流す前提）。`.planning/`・`specs/` は凍結履歴。
- **Recent activity**: 1019 コミット。2026-11-25〜11-30 に M001〜M014 を出荷。M013（`950fadf`）→ M014（`9f597a2`）は10コミットで、`.project/` を除く差分は7ファイル +1951/−102（`git diff --stat 950fadf 9f597a2`）。中身は `libsekka/src/context.rs`（+159/−22、tier1 の並べ方と単体テスト）、`e2e/test_fuzzy_reselect_order.py`（新規）、`e2e/test_fuzzy_search.py`（xfail 外し・埋没テスト書き換え）、基準線 JSON と生成スクリプト、README 日英（#13・#14）。

## Finding: レビュー対象 HEAD で全テストが緑、件数は M014 の出荷時と一致

- **Claim**: HEAD `9f597a2` で tools/tests 60、cargo test 625 passed（1 ignored）、ctest 120/120、E2E 364 passed・xfailed 0。M013 時点（cargo 622、E2E 358 + 1 xfailed）から cargo +3（lib 565→568）、E2E +6（新規5＋xfail だった1件が pass）。M014 wave review の記録（`364 passed`、ctest 120）と一致。
- **Source**: Checks run の各コマンド、`.project/archive/014-fuzzy-completion-ranking/review/wave-1.cycle1.md:39`
- **Confidence**: high
- **Why it matters here**: M015 の「既存の期待値を変えない」の基準線になる数。

## Finding: M014 の並べ方で5語の位置は大きく前に出たが、候補の件数は変わらず、完全一致の無い入力の第1候補は変わりうる

- **Claim**: E2E の出力で、変換（Henka）3（旧 262）、時間（Jika）19（旧 629）、新聞（Shinbu）2（旧 340）、説明（Setsume）0（旧 72）、勉強（Benkyo）0（旧 34）。件数は 270・660・363・95・40 で基準線どおり。`Setsume`・`Benkyo` は第1候補自体が 説明・勉強 になっている（完全一致が無い入力は第1候補があいまい一致の段から来る。M014 INTENT E2 が「変わってよい」と認めた範囲）。Jika の 時間 は 19 で、1ページ7件の候補ウィンドウでは3ページ目。
- **Source**: E2E ログの `[M014]` 行（`e2e/test_fuzzy_reselect_order.py`）、`.project/archive/014-fuzzy-completion-ranking/intent/INTENT.md:52`
- **Confidence**: high
- **Why it matters here**: あいまい一致の並びをさらに触る milestone では、今の位置（3・19・2・0・0）と多重集合の基準線が新しい「変えない」基準になる。tier2（JW<1.0）の中の並び、中間の1かな落ち（末尾以外）は M014 の範囲外で未測定。

## Finding: M014 は公開されていない。公開には版上げが要る

- **Claim**: origin の `mirror/libsekka`・`mirror/fcitx5-sekka` タグはともに `950fadf`（M013）。公開 libsekka の `master` と `v0.10.0` は `e2f1545`、公開 fcitx5-sekka の `master` と `v0.10.0` は `f1baffff`。M014 は版上げを veto していた（INTENT Scope out「版上げ」）ので、両サブツリーの版は 0.10.0 のまま。公開の手順は公開リポジトリに `v<版>` タグを付けるので（`PUBLISHING.md:74-85`）、既に `v0.10.0` がある以上、M014 の libsekka の変更（`context.rs`）と fcitx5-sekka の README 修正を出すには 0.10.1 / 0.11.0 などの版上げが前提になる。
- **Source**: `git ls-remote https://github.com/YuSabo90002/sekka-workspace.git 'refs/tags/mirror/*'`、`git ls-remote` 公開2リポジトリ、`libsekka/Cargo.toml:3`、`fcitx5-sekka/CMakeLists.txt:2,28-29`
- **Confidence**: high
- **Why it matters here**: M011（版 0.8.0）のような「版上げ＋公開準備」だけの milestone が候補になる。版上げを含めるなら SONAME（`libsekka.so.0.10`）・metainfo の `<release>`・`GITHUB_ACTION_BUILD_SEKKA_VERSION` の書き換えが M013 T002 と同じ形で要る。

## Finding: master の push CI（M014 の取り込み）は観測時点で実行中

- **Claim**: `gh run list -R YuSabo90002/sekka-workspace` で、`Merge pull request #14`（master、push、run 46423752522）は 2026-11-30T12:58:32Z 開始・11分34秒の時点で `in_progress`。PR 側の実行（`integrate: M014 …`、run 46420716428）は success。公開2リポジトリの CI の直近は M013 公開時の push で success。
- **Source**: `gh run list -R YuSabo90002/{sekka-workspace,libsekka,fcitx5-sekka} --limit 3`
- **Confidence**: high（結果は未確定）
- **Why it matters here**: define の前に master の CI の結果を確かめる必要がある（ローカルでは同じコマンドが緑）。

## Finding: 憲章 IV のメモリ上限 45MB に対し実測は 40.2MB で変わらない

- **Claim**: `e2e/test_rss_budget.py` の実測は差 40204kB（40.2MB）、うち辞書の mmap 33424kB、libsekka.so 1548kB、sekka.so 156kB。M013 時点の 40204kB と同じ。
- **Source**: E2E ログの `[RSS]` 行、`.specify/memory/constitution.md` 原則 IV
- **Confidence**: high
- **Why it matters here**: 余裕は約 4.8MB。索引や辞書を増やす機能はこの枠に当たる。テストは記録専用で合否に入らない。

## Finding: 残る未解決 issue は fcitx5-sekka の #2「Windows版」だけで、本文は空のまま

- **Claim**: issue は公開リポジトリ `YuSabo90002/fcitx5-sekka` にだけある（#1・#3 は CLOSED、#2「Windows版」は OPEN、2026-11-28T10:34:53Z 作成）。`sekka-workspace`・`libsekka` に issue は無い。M013・M014 は issue に紐づかない改善だった。
- **Source**: `gh issue list -R YuSabo90002/{sekka-workspace,libsekka,fcitx5-sekka} --state all`
- **Confidence**: high
- **Why it matters here**: #2 を選ぶなら、何を「Windows版」と呼ぶかは issue から読み取れない。

## Finding: Windows 対応は fcitx5-sekka の延長ではなく、新しいフロントエンドと憲章の構成変更を要する（変化なし）

- **Claim**: ルート CI（`.github/workflows/ci.yml:12,35-36,66,81,99-100`）のジョブは ubuntu-latest と archlinux コンテナだけ。libsekka の OS 依存は `sekka-dict-tool.rs` の `#[cfg(unix)]` だけ。憲章はサブディレクトリを libsekka と fcitx5-sekka の2つに定める。
- **Source**: `.github/workflows/ci.yml` の `runs-on`・`container` 行、`.specify/memory/constitution.md`「基本方針」「プロジェクト構成」、M014 inspect の同じ確認
- **Confidence**: medium（Windows でのビルドは試していない）
- **Why it matters here**: 「Windows の IME として動く Sekka」なら第3のサブツリーか別リポジトリ、Windows CI、E2E の別方式、憲章の改訂（全員一致）が要り、1〜2 task の milestone に収まらない。

## Finding: M012・M013 からの見送り項目は M014 でも未着手

- **Claim**: 設定は `fcitx5-sekka/src/sekkaconfig.h` の8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`（2択の enum）・`CandidateLayout`）で M014 では不変。M012 の見送り（汎用のキー割り当て・区切りキーをプリエディットで隠す・送り仮名のある変換でのヒント・ヒントの読みにあいまい検索）と、M013 wave review の非ブロッキングの読み（単語登録の候補ウィンドウの Ctrl-M が単語に確定する、選び直し中の Ctrl-M はそのものをアプリへ転送する）は、M014 の差分（7ファイル、`fcitx5-sekka/src/` 無し）に含まれない。
- **Source**: `git diff --stat 950fadf 9f597a2`、`fcitx5-sekka/src/sekkaconfig.h`、M014 inspect の evidence-codebase の同じ Finding
- **Confidence**: high
- **Why it matters here**: 設定キーを足すと `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（`.project/LESSONS.md` の M010 の教訓）。選び直し・登録に触れる E2E を task の files に並べるときは打鍵する箇所から探す（M013 の教訓）。

## Finding: M014 の wave review が残した非ブロッキングの指摘が2つある

- **Claim**: (1) `e2e/test_fuzzy_search.py:188` の `test_脱落_Henka…` の docstring に「xfailマーカーと理由のみを足してある」が残る（SC1 が関数本体の1文字不変を要求したため。モジュール docstring `:19-25` では解消を記述）。(2) `.project/archive/014-.../tasks/T002-*.md` の `title:` が YAML の ` #` 以降をコメントとして読まれ「README 日英の」で切れる（コミット件名 `c9c16f4` も同じ所で切れている）。
- **Source**: `.project/archive/014-fuzzy-completion-ranking/review/wave-1.cycle1.md:51,80`、`git log --format=%s 950fadf..9f597a2`
- **Confidence**: high
- **Why it matters here**: (1) は docstring だけの古い記述で、直すなら M014 の「本体不変」の制約はもう縛らない。(2) は task の title に ` #` を含めない、という planner 向けの注意になる。

## Finding: 憲章 IV の 5ms・1ms は測っていない（accept-drift のまま）

- **Claim**: fcitx5-sekka 側オーバーヘッド 5ms・libsekka ローカル処理 1ms を分けて測るテストは無い。M011 の裁定「#9 accept-drift, #10 accept-drift」が M014 でも Scope out に置かれた（DOCS-AUDIT User rulings #9・#10）。測っているのは E2E の起動時間・フル辞書の遅延・RSS。
- **Source**: `.project/archive/014-fuzzy-completion-ranking/intent/INTENT.md:90`、`.project/archive/014-fuzzy-completion-ranking/research/DOCS-AUDIT.md:754-755,765-766`
- **Confidence**: high
- **Why it matters here**: 性能に触れる milestone を選ぶと、この drift の扱いを再び決める必要がある。DOCS-AUDIT の carry-forward（`planned: no`）は無く、#13・#14 は M014 の T002 で済み。

## Finding: HEAD の STATE は M014 shipped、主作業ツリーは gsd-path/M015 で STATE.md が未コミット

- **Claim**: HEAD の `.project/STATE.md` は `milestone: fuzzy-completion-ranking`・`phase: shipped`・`branch: gsd-path/M014`・`integration_default: pull-request`・`default_branch: master`。主作業ツリーは `gsd-path/M015` にいて `.project/STATE.md` が変更済み。CHARTER.md・ROADMAP.md は無く単一 milestone の流れ。`.project/LESSONS.md` は2行（M010・M013）。origin に `milestone/014-fuzzy-completion-ranking` タグ（→ `9f597a2`）がある。
- **Source**: sidecar の `.project/STATE.md:1-15`、`.project/LESSONS.md`、会話冒頭の git status、`git ls-remote` origin
- **Confidence**: high
- **Why it matters here**: M015 の目標はどの成果物にも書かれていない。define が一から決める。

## Apparent intent

- 作者本人の要望や長く残った赤を小さな milestone で1つずつ片付けている — M012（#3）・M013（ページ送り）・M014（長年の Henka xfail）と続き、M014 で E2E の xfail が 0 になった（推測）。
- 版上げと公開は機能の milestone と切り離せる運用 — M011 は版上げだけ、M014 は版上げを veto した。M014 は未公開で、次の版上げで M014 を含めて出す流れになると見られる（推測）。
- 次の候補として見えるもの（推測）: (a) 版上げ（0.10.1 か 0.11.0）と公開準備、(b) issue #2「Windows版」、(c) M012 からの見送り（汎用キー割り当て・区切りキーを隠す表示・送り仮名ヒント・あいまい検索ヒント）、(d) あいまい一致の並びの続き（tier2 の中、末尾以外の1かな落ち、Jika の 時間 が19位）、(e) M013 の非ブロッキングの読み（登録中・選び直し中の Ctrl-M）の締め、(f) 憲章 IV の 5ms・1ms の計測。

## Open questions for define

- M015 の目標は何か。版上げ・公開準備か、issue #2「Windows版」か、M012 の見送り項目か、あいまい一致の並びの続きか、M013 の残りの読みか、それ以外か。
- M014 の変更（tier1 の並べ方、README #13・#14）を公開するか。するなら版は 0.10.1（挙動の改善のみ）か 0.11.0 か、版上げを M015 に含めるか別 milestone にするか。
- master の push CI（run 46423752522）が成功したか。失敗していれば M015 の対象を先にそれにするか。
- #2 を選ぶなら「Windows版」はどれを指すか: (1) libsekka が Windows でビルド・テストできること、(2) Windows の IME として動くフロントエンド（TSF など）、(3) WSL 上の fcitx5 など。(2) なら憲章の改訂が要る。
- あいまい一致をさらに触るなら、M014 の5語の位置（3・19・2・0・0）と多重集合の基準線を「変えない」の基準にするか。完全一致の無い入力の第1候補が変わることを再び許すか。

## Blocked areas

- Windows でのビルド・実行 — この環境は Linux のみで試していない（静的な確認だけ）。
- master の push CI の結果 — 観測時点で実行中のため未確定。
- sidecar の後片付け — 実行で生じた git 無視のビルド出力の削除を GSD Path のガードが拒んだ（`rm -rf`・`git clean` とも）。追跡ファイルの変更・未追跡ファイルは出力ファイル以外に無い。
