# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M012 の点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar でのみ実行した。
     brief の指定どおり、前回の監査も changed set も無い扱いなので、引き継いだ行（`unchanged: `）は無く、
     すべての主張を確かめ直した。直近の出荷は M011（version-0-8-0、`.project/archive/011-version-0-8-0/`）で、
     0cec663..HEAD で `.project/` 以外に変わったのは `fcitx5-sekka/CMakeLists.txt`（版 0.8.0・
     `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.8.0`・`sekka>=0.8.0`）・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in`
     （release 0.8.0 の1行）・`libsekka/Cargo.toml`・`libsekka/Cargo.lock`（版 0.8.0）の4ファイルだけ。監査対象の文書（.md）は
     変わっていない（`git diff --stat 0cec663 HEAD -- '*.md' ':!.project'` → 空）。
     brief の制約（push・tag・リモート操作なし）により、GitHub の API（`gh`）も fetch も使っていない。前回の監査が
     `gh` で確かめた主張のうち、ローカルの証拠で足りないもの（PR #11 の CI の結果、リポジトリの可視性）は unverifiable にした。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-29
Audited HEAD: 1920540e52c3f2dd5e2205019e29c25e30b83db1
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 182 |
| stale | 0 |
| aspirational | 0 |
| unverifiable | 4 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 文書と食い違う主張は無い。最も確かめにくいのは憲章 IV の「fcitx5-sekka側のオーバーヘッド…は合計5ms以下」と「libsekka内のローカル処理…は1ms以下」で、その区間だけを合否で測るテストが無い（E2E 全体ではすべての標本が 5ms 未満、最大 3.005ms。M011 で accept-drift の裁定済み）。ほかの unverifiable 2件（PR #11 の CI が merge 前に通ったか、3リポジトリの可視性）は、今回リモートを読まない制約によるもので、前回の監査では確かめられていた。

実行した検証（いずれも sidecar、Audited HEAD）:

- M011 の Project verify の連鎖（`.project/archive/011-version-0-8-0/plan/PLAN.md:5`。basetemp だけ scratchpad へ替え、E2E は `-s` を付け、`cargo build --release --offline` を足した）: `nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 60 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功（`.sekka-prefix/lib/pkgconfig/sekka.pc`）、`cargo test --offline` → lib 542 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → Finished（警告なし）。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`（`sekka>=0.8.0` を満たした）→ `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 101。`(cd e2e && pytest -s)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 313 passed, 1 xfailed in 343.11s（`test_fuzzy_search.py` の既知の strict xfail）。全体 `EXIT=0`。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,520kB − 21,384kB = 40,136kB（40.1MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 起動時間差 0.081ms（なし 7.834ms・あり 7.915ms の中央値）、初回アクティベート 0.427ms、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.379ms・最大 0.468ms、`test_full_dict_latency.py` → 中央値 0.533ms（Nihongo、最大 0.651ms）・2.017ms（Kanji、最大 2.161ms）、起動後初回 0.701ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 3.005ms（Kanji）。`[fulldict_db] 生成: 0.40秒 / 36597042バイト`。
- `python3 -B tools/commitlint.py 0cec663..8860993` → 7 件すべて accepted。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。
- 公開ミラーの状態（ローカルの ref だけで確認）: 0.8.0 は公開済み。`pub/libsekka` → `4477403`（`chore(libsekka): release 0.8.0`）、`pub/fcitx5-sekka` → `c4b516b`（`chore(fcitx5-sekka): release 0.8.0, requiring libsekka 0.8.0`）、`mirror/*` → HEAD `1920540`、`HEAD:libsekka`・`HEAD:fcitx5-sekka` の tree は `pub/*` と一致。前回の監査の注意（新しい C ABI に対して版が 0.7.2 のまま）は M011 で解消した（`libsekka/Cargo.toml:3`・`fcitx5-sekka/CMakeLists.txt:2`・`:28`・`:29` がすべて 0.8.0）。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（`ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3-6`、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`、`libsekka/src/dictionary/` が実在。cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.8.0 LANGUAGES CXX)`、M011 T001 `94b159e` で 0.7.2 から上げた）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 101/101 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 313 passed, 1 xfailed |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 60 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`・`.project/LESSONS.md`、`.project/archive/001〜011`（`ls .project/archive` → 11 件、最新は `011-version-0-8-0`）が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25T00:50:29+09:00` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1、`rust-toolchain.toml:2` を `flake.nix:19-22` の `fromToolchainFile` が読む）で実行: build Finished、cinstall 成功、test 全通過（lib 542 passed / 1 ignored）、clippy 警告なし、fmt exit 0。CI の libsekka ジョブも同じ 1.100.1 を指定（`.github/workflows/ci.yml:18-21`）。CI の実行結果は brief の制約（リモート操作なし）で読んでいない |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 101 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行 → 313 passed, 1 xfailed in 342.69s（`test_fuzzy_search.py` の既知の strict xfail） |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（M012 inspect 中、`ls .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/011-version-0-8-0/plan/PLAN.md:5` に Project verify があり、同じ連鎖を実行して exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`:100`（servicedir を書かない）、`:44`・`:127`（XDG_CONFIG_HOME・HOME）、`:80`・`:138-139`（DISPLAY 系を unset）。M011（`0cec663..HEAD`）で `e2e/` は変わっていない（`git diff --stat 0cec663 HEAD -- ':!.project'` は CMakeLists.txt・metainfo・Cargo.toml・Cargo.lock の4ファイルだけ） |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`if: github.event_name == 'pull_request'`、`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py 0cec663..8860993`（M011 の範囲）→ `7 commit subject(s) checked, all accepted`、exit 0 |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 60 件が通過。公開の先頭 `pub/libsekka` の `4477403`・`pub/fcitx5-sekka` の `c4b516b` までの件名は英語（`git log -3 --format=%s`: `chore(libsekka): release 0.8.0`・`feat(libsekka): add SandS and sticky shift…` など）。未公開のコミットは無い（`git log mirror/<name>..HEAD -- <name>` → 0 行） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜011`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:1922-1923`（`#[cfg(test)] mod tests`） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント、新規の `key_options.rs` に `unsafe` は無い）。直前の `:49-62` に `// SAFETY:` |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:820`（直前 `:813-819` に理由）、`:2097`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar（rustc 1.100.1）で `cargo clippy --offline --all-targets -- -D warnings` → Finished（警告なし）。CI も同じ版を指定（`.github/workflows/ci.yml:18-21`、`libsekka/.github/workflows/ci.yml:15-17`・`:33-35` が `toolchain: 1.100.1`）。CI の実行結果はリモート操作なしの制約で読んでいない |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も success |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:1923` の test モジュール（`cargo test` 通過、`sekka_context_set_key_options` は `:6956` ほかで検証）、`fcitx5-sekka/test/basic_test.cpp`・`key_options_test.cpp` ほか、ctest 101/101 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33` 等が通過（313 passed, 1 xfailed）、CI は `.github/workflows/ci.yml:94-111`（e2e ジョブ）に設定 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `e2e/test_candidate_ui.py:33`（プリエディットと候補列が標準シグナルだけで届く）通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:621-675`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23`（`FCITX_CONFIGURATION(…`）。M010 の `SandS`・`StickyShiftKey` も同じ枠組み（`:55`・`:59`） |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:50`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`e2e/test_staged_kana_switch.py:407` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:35-45`・`README.en.md:38-48`（選び直しのキーの表）、表に無いキー `README.md:47-51`・`README.en.md:50-56`、Ctrl-J 直後の Ctrl-U・I・K `README.md:53-58`・`README.en.md:58-65`、M010 の SandS（Space）と sticky shift のキー `README.md:111-141`・`README.en.md:131-164`。表は実装 `libsekka/src/capi.rs:134-211`（`handle_selecting_key`）と、同じ集合を持つ `is_selecting_table_key`（`:221-242`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）は今回すべての標本で 5ms 未満（Ctrl-J 中央値 0.379〜2.017ms・最大 2.161ms、起動後初回 0.701ms、ガイド有りの1打鍵の往復の最大 3.005ms。`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行）。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無く、実行ごとに揺れる。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 の監査で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」、`.project/archive/011-version-0-8-0/research/DOCS-AUDIT.md` の User rulings Queue #9）。M011 は版の数字だけを変え、この区間に触れていない |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体ではフル辞書 `Kanji` の Ctrl-J 中央値 2.017ms で、libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 の監査で accept-drift（同 Queue #10、ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過、実測の最大は 3.005ms（ガイド有りの1打鍵の往復、`Kanji`） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,520kB − 21,384kB = 40,136kB（40.1MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.081ms（なし 7.834ms・あり 7.915ms の中央値）、初回アクティベート 0.427ms。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 31 個（M010 の `sekka_context_set_key_options` を含む）がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:711`）・`SekkaDictionaryFfi`（`:725`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml` の capi メタデータ（`version = "0.8.0"`、`:3`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.8.0)`）を cmake が満たした |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 31 個に対し `catch_unwind` 34 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `1920540` は「Merge pull request #11 from YuSabo90002/gsd-path/M011」（親 `0cec663`・`8860993`、`git log -1 --format='%P %s'`）。`git branch -r --contains HEAD` → `origin/master`（`origin/HEAD -> origin/master`）、`STATE.md` の `default_branch: master`。M011 の作業は `gsd-path/M011` 上（`.project/STATE.md` の `branch: gsd-path/M011`） |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | unverifiable | 手順の側は確認できた: CI は `pull_request`（`master`・`main`）で走る（`.github/workflows/ci.yml:3-7`）、同じゲートの連鎖は sidecar で exit 0。だが PR #11 の CI が merge 前に通ったかは GitHub の checks を読む必要があり、brief の制約（リモート操作なし）で読んでいない（`gh pr view 11 --json statusCheckRollup,mergedAt` の読み取りが要る）。前回 M011 の監査は PR #10 でこれを読んで確かめた |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:22-29`（Rust の4ゲート、ツールチェーンは `:18-21` で 1.100.1）、`:30-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:94-111`（e2e）。同じゲートを sidecar で実行して全通過（release build・fmt・clippy・test・ctest 101/101・E2E 313 passed・commitlint） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | 公開サブツリーの英語文書は `libsekka/README.en.md`・`fcitx5-sekka/README.en.md` だけで、どちらも日本語版 `README.md` と並ぶ。M011 で公開サブツリーに足した行に日本語は無い（`git diff 0cec663 HEAD -- libsekka fcitx5-sekka \| grep '^+' \| grep -cP '[\p{Han}\p{Hiragana}\p{Katakana}]'` → 0）。変わったのは版の数字と metainfo の `<release version="0.8.0">` の1行だけ |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 7/7・fcitx5-sekka 9/9）、コードフェンス行（`^\`\`\``: 8/8・6/6）、表の行（`^\|`: 9/9・31/31）、箇条書きの行（`^ *[-*] `: 13/13・15/15）が一致。M011 で README は変わっていない（`git diff --stat 0cec663 HEAD -- '*.md' ':!.project'` → 空）。fcitx5-sekka の2つの最終変更は同じコミット `2592770`、libsekka の2つは `0c05aea`（`git log -1 -- <2ファイル>`）で、日英を同時に直している |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | unverifiable | `PUBLISHING.md:3`・`:8-9`。可視性は GitHub の設定で、確かめるには `gh repo view YuSabo90002/<name> --json visibility` の読み取りが要る。brief の制約（リモート操作なし）で読んでいない。前回 M011 の監査の読み取りでは `libsekka PUBLIC`・`fcitx5-sekka PUBLIC`・`sekka-workspace PRIVATE` |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git ls-tree --name-only pub/libsekka`・`pub/fcitx5-sekka` にどれも無い（`libsekka`: `.github .gitignore Cargo.lock Cargo.toml LICENSE README.en.md README.md benches bin …`、`fcitx5-sekka`: `.clang-format … po src test`）。`rust-toolchain.toml`（リポジトリの根）も公開ツリーに無い |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | `git show --name-only --format= 8860993 c6e8b41 7d6b5bf 62f14c8 ae391fa 8545b78`（ship: M011 — version-0-8-0、plan 1件、build 4件）の `.project/` 以外のパス → 0 件。コードを触ったのは `T001` の `94b159e` だけ |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `git rev-parse pub/libsekka` → `4477403`（`chore(libsekka): release 0.8.0`）、`pub/fcitx5-sekka` → `c4b516b`（`chore(fcitx5-sekka): release 0.8.0, requiring libsekka 0.8.0`）。公開リモートの先頭は読んでいない（リモート操作なし）が、`tools/mirror.sh:26` の `set -euo pipefail` の下で `:143` の push が通ったときだけ `:144` が `mirror/<name>` を進めるので、`mirror/*` が HEAD `1920540` にあることが push 済みの跡になる。`git rev-list --max-parents=0 pub/libsekka pub/fcitx5-sekka` → `ae9257e`・`e20bfa6` |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | `mirror/libsekka`・`mirror/fcitx5-sekka` → どちらも `1920540`（M011 の merge、HEAD）。`git diff --quiet HEAD:libsekka pub/libsekka`・`HEAD:fcitx5-sekka pub/fcitx5-sekka` → どちらも差なし（公開の先頭が HEAD の tree と一致） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 60 件が通過（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過 |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`（`--push` のときだけ `git push "$remote" "pub/$prefix:refs/heads/master"`、それ以外は `not pushed`） |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `repository: YuSabo90002/libsekka`、`ref: v${{ steps.sekka.outputs.version }}`）。公開 CI の実行結果はリモート操作なしの制約で読んでいない |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.8.0`、M011 で 0.7.2 から上げた）、`fcitx5-sekka/bin/sekka_version.sh:5` がその行を読む。`:29` の `sekka>=0.8.0`、`libsekka/Cargo.toml:3` の `0.8.0` と一致。公開側の `v0.8.0` タグの有無はリモート操作なしの制約で読んでいない（`pub/libsekka` の先頭 `4477403` は `release 0.8.0`） |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | sidecar で実行 → `mirror/libsekka..HEAD -- libsekka` は0行、`mirror/fcitx5-sekka..HEAD -- fcitx5-sekka` も0行（0.8.0 の公開で `mirror/*` が HEAD まで進んだ）。コマンドは期待どおりに働く |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v*'` → `v0.1.0`〜`v0.6.0`・`v1.0`〜`v1.5` だけで、公開版の `v0.7.0`〜`v0.8.0` はローカルに無い（`git for-each-ref 'refs/tags/v0.8*'` → 空）。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が…版タグ（例: `v0.7.0`）をローカルに作り直すため）" | config | verified | `PUBLISHING.md:88`。`git tag -l 'v0.7*'`・`'v0.8*'` → 空（作り直されていない）。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:76-86`。0.8.0 の公開の跡はこの順と合う: `pub/libsekka` の `4477403` の committer date 2026-11-29T09:21:15、`pub/fcitx5-sekka` の `c4b516b` が 09:21:17（libsekka が先）、`mirror/*` は `1920540`。公開側のタグと origin の `mirror/*` はリモート操作なしの制約で読んでいない |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/src/candidate.rs:61`（段の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs` |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>`…（超）…`>teki`…（的）…`>` を打った時点で、表示中の語は確定する…（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:44`（`AFFIX_MARKER = '>'`）・`:1650-1652`。`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "`>` を含む読みは完全一致と生成候補…だけで引き、あいまい検索はかけない…送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:1796-1805`（`build_affix_candidates`）、`:1956`・`:1977`・`:1997`・`:2060`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と →…Home と End…（テンキーの同じキーも含む）…BackSpace…Delete…ローマ字の打ちかけや変換中にこれらのキーを押すと、次の字を打ったときと同じもの…をまずカーソルの位置に確定し、それから動く" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:533-542`（`registration_cursor_key`: Left/Right/Home/End/Delete と KP_ 版）、`:655-678`（まず `route_key` で外と同じ確定をしてから動く）、選び直し中は `route_key` の `:460-471`。単体テスト `capi.rs:5653`・`:5680`・`:5706`・`:5766`、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` は 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml`（sled 依存）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過（lib 542 passed） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成（`[fulldict_db] 生成: 0.40秒 / 36597042バイト`）が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、E2E が生成した `full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった" | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039`（release 0.5.0）は `last_selected: u64` |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過（`[LEARN-05再起動後ダンプ]` の出力あり） |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`pub/libsekka` の `8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い（`src/dictionary/mod.rs:29`）。`FORMAT_VERSION = 2` は両版で同じ。旧版バイナリは動かしていない |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama`（`grep -n Kiyoka`） |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The fcitx5 addon lives in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.en.md:7-8`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/src/candidate.rs:61`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs` |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "Prefixes and suffixes are looked up under readings marked with `>`…`chou>`…(超)…`>teki`…(的)…Typing the `>` commits the word that is displayed…(`a>b` → a>b)" | feature | verified | `libsekka/README.en.md:37-43`。`libsekka/src/context.rs:44`・`:1650-1652`、`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "Readings containing `>` are looked up by exact match and the generated candidates…without fuzzy search…Suffixes with okurigana are not supported." | feature | verified | `libsekka/README.en.md:43-46`。`libsekka/src/context.rs:1796-1805`・`:1956`・`:1977`・`:1997`・`:2060`、`e2e/test_affix_input.py:452` 通過 |
| "During word registration, the word being registered has a cursor…these keys first commit at the cursor what typing the next character would commit…and then move" | feature | verified | `libsekka/README.en.md:48-54`。`libsekka/src/capi.rs:533-542`・`:655-678`・`:460-471`、単体テスト `capi.rs:5653`・`:5680`・`:5706`、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、E2E が生成した `master-dict.db` は 36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、E2E が生成した `full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order" | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/dictionary/mod.rs:29` は `frequency`、`8b37039`（release 0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認: 0.5.0 `last_selected` は `#[serde(default)]`、0.4.0 `frequency` は default なし（`pub/libsekka` の `8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29` |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／次候補） | feature | verified | `fcitx5-sekka/README.md:29-33`。`e2e/test_key_operations.py:93`、`e2e/test_candidate_ui.py:33` 通過 |
| 選び直し中のキーの表（Ctrl-J・Ctrl-N 次候補 / Ctrl-P 前候補 / Enter・Ctrl-M / Esc・Ctrl-G 取消 / BackSpace / Ctrl-A・U・I・K・L・E / Ctrl-R 単語登録） | feature | verified | `fcitx5-sekka/README.md:35-45`。`libsekka/src/capi.rs:134-211`（`handle_selecting_key`）。`e2e/test_key_operations.py:93`・`:116`・`:149`・`:193`・`:235`、`e2e/test_backspace_after_conversion.py:95`、`e2e/test_word_registration.py:377` 通過 |
| "表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない…（`Kanji` Ctrl-J Ctrl-J スペース → 「漢字 」）…" | feature | verified | `fcitx5-sekka/README.md:47-50`。`libsekka/src/capi.rs:129-133`・`:460-471`。`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:259`、`e2e/test_realtime_guide.py:586` 通過 |
| "候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22`（`SekkaCandidateWord::select`） |
| "数字キーによる番号選択は…実装していない（候補に番号ラベルも出さない）" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "Ctrl-J で第1候補を置いた直後…Ctrl-U でひらがなの候補に、Ctrl-I・Ctrl-K でカタカナの候補に…（`Kanji` Ctrl-J Ctrl-K → カンジ）…" | feature | verified | `fcitx5-sekka/README.md:53-58`。`libsekka/src/capi.rs:341-355`（`restage_hiragana`・`restage_katakana`）、`libsekka/src/context.rs:1450-1460`・`:1491`。`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "確定はトリガー以外の次のキーまで遅延する" | feature | verified | `e2e/test_key_operations.py:327`・`:373`・`:401` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）" | status | verified | `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）の `:340-341` は うぃ／うぇ |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`e2e/test_affix_input.py:403` 通過 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ…「超」…（日本的）" | feature | verified | `fcitx5-sekka/README.md:73-78`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Ctrl-J をくり返すと、接頭辞・接尾辞の候補を順に替える…（`a>b` + 空白 → a>b）。全角の「＞」は印にならない。送り仮名付きの接尾辞と、Ctrl-R での接頭辞・接尾辞の登録には対応していない" | feature | verified | `fcitx5-sekka/README.md:78-81`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過、`libsekka/src/context.rs:1646-1652`・`:1796` |
| "Ctrl-J を押してから30秒の間は…`[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `fcitx5-sekka/README.md:82-87`。`libsekka/src/context.rs:361`（`GUIDE_WINDOW` 30秒）、`e2e/test_realtime_guide.py:190`・`:228`・`:402`・`:531`・`:639`・`:678` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `fcitx5-sekka/README.md:88-94`。`e2e/test_word_registration.py:193`・`:309`・`:534`・`:728`・`:1079` 通過 |
| "登録する単語を組み立てる段でも、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は同じに働き（入れ子ではいちばん内側の段だけ）…" | feature | verified | `fcitx5-sekka/README.md:94-96`。`libsekka/src/capi.rs:516-521`（登録中の Ctrl-R・U・I・K は内側の段に表示中の候補があるときだけ内側へ）。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "登録する単語の中では、← と → でカーソルを1文字ずつ、Home と End で…（テンキーの同じキーも使える）…まずカーソルの位置に確定し、それから動く…「日本語」になる。登録していないときのこれらのキーは、これまでどおりアプリへ渡る" | feature | verified | `fcitx5-sekka/README.md:98-104`。`libsekka/src/capi.rs:533-542`・`:655-678`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `fcitx5-sekka/README.md:106-`。`e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "SandS…スペースを押している間はスペースが Shift になる…（スペースを押す → `k` → スペースを離す → `anji` + Ctrl-J → 漢字）…スペースだけを押して離す → スペースが1つ入る（押しっぱなしでも1つ）" | feature | verified | `fcitx5-sekka/README.md:117-122`。`libsekka/src/key_options.rs:161-176`（押しで保留、オートリピートは捨てる、押している間の英字を大文字に）、`:226-240`（使わずに離せば `SpaceTap`）。`fcitx5-sekka/src/sekka.cpp:86`・`:157`・`:199-200`（離しも libsekka へ渡す）。`e2e/test_sands_sticky.py:131`（SC1）・`:156`（SC2）通過 |
| "Shift を掛けるのは英字 a〜z だけで、数字・記号には掛けない。押している時間（タイムアウト）は見ない" | feature | verified | `libsekka/src/key_options.rs:171-175`（`keysym_is_lower_letter` のときだけ大文字）、`key_options.rs` に時刻・`Instant`・`Duration` の参照が無い（`grep -n 'Instant\|Duration'` → 0 件）。`e2e/test_sands_sticky.py:318`（E1）・`:369`（E2、押しの時点で決まる）通過 |
| "Sekka の機能なので、IM を無効にすれば（ゲームなど）どちらも効かなくなる" | feature | verified | 状態は libsekka の文脈の `keys: KeyState`（`libsekka/src/capi.rs:718`）にあり、届くのは `SekkaEngine::keyEvent`（`fcitx5-sekka/src/sekka.cpp:502`）経由だけ。fcitx5 は有効な IM のエンジンにしかキーを渡さない（静的確認、IM を切り替える E2E は無い） |
| "スペースを押している間に英字以外…を打つと…Shift なしでいつもどおり働き、スペースを離してもスペースは出ない。変換キーにスペースを入れているときは…変換キーとして働く。本物の Shift・Ctrl・Alt・Super と一緒に押したスペースは SandS にならない" | feature | verified | `fcitx5-sekka/README.md:123-127`。`libsekka/src/key_options.rs:161`（`plain && !shift` のときだけ）・`:172`（使った印）・`:236-239`（`trigger: space_is_trigger`）、`fcitx5-sekka/src/sekka.cpp:849-866`（変換キーにスペースがあるかを渡す）。`e2e/test_sands_sticky.py:318`（E1）・`:419`（E4）・`:487`（E7）通過 |
| "sticky shift…設定したキーの次の英字1文字が大文字になる。キーは印字できる記号（英数字・スペース以外）だけを受け付け…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → `;` が1つ入る" | feature | verified | `fcitx5-sekka/README.md:129-136`。`libsekka/src/key_options.rs:40-42`（`is_valid_sticky_keysym`: 0x21〜0x7E の英数字以外）、`:187-214`（2回目は1つ、次の英字は大文字）。`e2e/test_sands_sticky.py:203`（SC3）・`:303`（E13、英字のキーは効かない）通過 |
| "`;` を押して次を打つ前は、プリエディットに `;` が仮に出る…`;` `1` → `;1`…Enter・Esc・Ctrl-J など…も、`;` を入れてからいつもどおり働く。`;` の次の BackSpace は sticky を取り消すだけで、何も消さない…フォーカスが移ると…`;` は確定せずに消える" | feature | verified | `fcitx5-sekka/README.md:137-141`。`libsekka/src/key_options.rs:147`（`pending_sticky_char`）・`:215-221`（BackSpace は消費、ほかは `sticky: Some` で先に入れる）・`:243-248`（変換キーでも先に入れる）。`e2e/test_sands_sticky.py:508`（E8）・`:522`（E9）・`:539`（E10）・`:568`（E11）・`:583`（E12）通過 |
| "設定: SandS（`SandS`）OFF / sticky shift のキー（`StickyShiftKey`）空（sticky shift は OFF）…SandS と sticky shift のキーの変更も、再起動せずにすぐ効く" | config | verified | `fcitx5-sekka/README.md:219-223`。`fcitx5-sekka/src/sekkaconfig.h:55`（`SandS`、既定 `false`）・`:59-60`（`StickyShiftKey`、既定 `fcitx::Key()`）、`fcitx5-sekka/src/sekka.cpp:528-537`（`reloadConfig` で各文脈に `applyKeyOptions`）。`e2e/test_sands_sticky.py:227`（SC4、既定は今と同じ）・`:259`（SC5、型・既定・すぐ効く）・`:619`（E15）通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:650-675`（`notifications()` が null なら何もしない、`:660-662`）、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 101/101 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`。E2E の `cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:67`（`kLegacyDefaultDictionaryPath`）。`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）の `src/sekkaconfig.h:24` が既定値。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`…）/ 変換キー `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-61`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43` 通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される。空に戻すと探索に切り替わる" | feature | verified | `e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3`（SPDX） |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-29`。`e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過 |
| "Ctrl-J means three different things depending on the state" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`e2e/test_key_operations.py:93`、`e2e/test_candidate_ui.py:33` 通過 |
| The table of keys during reselection (Ctrl-J, Ctrl-N / Ctrl-P / Enter, Ctrl-M / Esc, Ctrl-G / BackSpace / Ctrl-A, U, I, K, L, E / Ctrl-R) | feature | verified | `fcitx5-sekka/README.en.md:38-48`。`libsekka/src/capi.rs:134-211`、`e2e/test_key_operations.py:93`・`:116`・`:149`・`:193`・`:235`、`e2e/test_backspace_after_conversion.py:95`、`e2e/test_word_registration.py:377` 通過 |
| "Any key not in the table commits the selected candidate first and is then handled. Space and `q` are not special keys either…" | feature | verified | `fcitx5-sekka/README.en.md:50-54`。`libsekka/src/capi.rs:129-133`・`:460-471`、`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:259`、`e2e/test_realtime_guide.py:586` 通過 |
| "A candidate can also be committed by clicking it" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22` |
| "Numeric selection by digit keys…is not implemented (so no numeric labels are shown)" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "Right after Ctrl-J places the first candidate…Ctrl-U switches the display to the hiragana candidate and Ctrl-I or Ctrl-K to the katakana candidate…" | feature | verified | `fcitx5-sekka/README.en.md:58-65`。`libsekka/src/capi.rs:341-355`、`libsekka/src/context.rs:1450-1460`・`:1491`、`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "The commit is deferred until the next key that is not the trigger" | feature | verified | `e2e/test_key_operations.py:327`・`:373`・`:401` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)" | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）`:340-341` は うぃ／うぇ |
| "Typing `/` in the middle of romaji commits the romaji typed so far…" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`e2e/test_affix_input.py:403` 通過 |
| "Prefixes and suffixes are typed with `>`, as in SKK…超…日本的" | feature | verified | `fcitx5-sekka/README.en.md:83-89`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Pressing Ctrl-J again cycles through the prefix or suffix candidates…The full-width ＞ is not treated as the marker…not supported." | feature | verified | `fcitx5-sekka/README.en.md:89-92`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "For 30 seconds after Ctrl-J…shown on the top line of the input panel in the form `[日本語]`" | feature | verified | `fcitx5-sekka/README.en.md:94-`。`libsekka/src/context.rs:361`、`e2e/test_realtime_guide.py:190`・`:639`・`:678` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…no limit on the depth…Ctrl-R does nothing for a conversion with okurigana" | feature | verified | `fcitx5-sekka/README.en.md:102-111`。`e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "While building the word to register, Ctrl-U, Ctrl-I and Ctrl-K right after Ctrl-J work the same way (only in the innermost step…)" | feature | verified | `fcitx5-sekka/README.en.md:111-113`。`libsekka/src/capi.rs:516-521`、`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "Inside the word being registered, ← and → move the cursor…Outside registration these keys go to the application as before." | feature | verified | `fcitx5-sekka/README.en.md:115-123`。`libsekka/src/capi.rs:533-542`・`:655-678`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…Alt combined with Ctrl or Super are forwarded" | feature | verified | `fcitx5-sekka/README.en.md:125-`。`e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "SandS (the `SandS` option): while Space is held, it acts as Shift…press Space → `k` → release Space → `anji` + Ctrl-J → 漢字…press and release Space alone → one space (just one, even when held down)" | feature | verified | `fcitx5-sekka/README.en.md:138-143`。`libsekka/src/key_options.rs:161-176`・`:226-240`、`fcitx5-sekka/src/sekka.cpp:86`・`:157`・`:199-200`。`e2e/test_sands_sticky.py:131`（SC1）・`:156`（SC2）通過 |
| "Only the letters a-z get Shift; digits and symbols never do. How long a key is held (a timeout) is never looked at." | feature | verified | `libsekka/src/key_options.rs:171-175`、`key_options.rs` に `Instant`・`Duration` の参照なし。`e2e/test_sands_sticky.py:318`（E1）・`:369`（E2）通過 |
| "They are features of Sekka, so disabling the input method (for a game, say) disables them too." | feature | verified | 状態は `libsekka/src/capi.rs:718` の `keys: KeyState`、届くのは `fcitx5-sekka/src/sekka.cpp:502` の `SekkaEngine::keyEvent` 経由だけ（静的確認） |
| "A key other than a letter…typed while Space is held works as usual without Shift, and releasing Space then types no space. When Space is one of the conversion keys…acts as the conversion key. A Space pressed together with a real Shift, Ctrl, Alt or Super is not SandS." | feature | verified | `fcitx5-sekka/README.en.md:145-148`。`libsekka/src/key_options.rs:161`・`:168`・`:236-239`、`fcitx5-sekka/src/sekka.cpp:849-866`。`e2e/test_sands_sticky.py:318`（E1）・`:419`（E4）・`:487`（E7）通過 |
| "Sticky shift (the `StickyShiftKey` option): the one letter after the configured key is uppercase. Only a printable symbol (not a letter, a digit or Space) is accepted…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → one `;`" | feature | verified | `fcitx5-sekka/README.en.md:150-157`。`libsekka/src/key_options.rs:40-42`・`:187-214`。`e2e/test_sands_sticky.py:203`（SC3）・`:303`（E13）通過 |
| "After `;`…a provisional `;` is shown in the preedit…(`;` `1` → `;1`)…Enter, Esc or Ctrl-J, also types `;` first…BackSpace after `;` only cancels the sticky shift and deletes nothing…When the focus moves, the provisional `;` disappears without being committed." | feature | verified | `fcitx5-sekka/README.en.md:159-164`。`libsekka/src/key_options.rs:147`・`:215-221`・`:243-248`。`e2e/test_sands_sticky.py:508`（E8）・`:522`（E9）・`:539`（E10）・`:568`（E11）・`:583`（E12）通過 |
| "SandS (`SandS`) off / Sticky shift key (`StickyShiftKey`) empty (sticky shift off)…Changes to SandS and the sticky shift key also take effect at once, without a restart." | config | verified | `fcitx5-sekka/README.en.md:248-253`。`fcitx5-sekka/src/sekkaconfig.h:55`・`:59-60`、`fcitx5-sekka/src/sekka.cpp:528-537`。`e2e/test_sands_sticky.py:227`（SC4）・`:259`（SC5）・`:619`（E15）通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:650-675`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 101/101 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`、E2E のインストール先 `cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--` |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:67`、`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）`src/sekkaconfig.h:24`、`e2e/test_dictionary_search.py:294` 通過 |
| "Dictionary path empty / User dictionary path empty / Conversion key `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-61`、`e2e/test_config_trigger_key.py:43` 通過 |
| "A change to the dictionary path takes effect without restarting fcitx5" | feature | verified | `e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/LICENSE` |

## Descriptive docs

`AGENTS.md`・`WORKFLOW.md` は、このリポジトリが導入している GSD Path（依存）のパイプライン内部の規約で、製品（libsekka・fcitx5-sekka・e2e・tools）についての主張を含まないため、スコープ外として記述文書に入れた。

`.planning/**`・`specs/**` は GSD Core・spec-kit 時代の凍結した履歴で、`CLAUDE.md:17` と憲章（`.specify/memory/constitution.md:34-36`）が凍結した履歴と定める。中身は各時点の計画・要約・状態の記録で、現在の挙動についての主張ではないので、記述文書に入れた（`git log -1 -- .planning specs` → 最後の変更は `a85a0f7`、2026-11-25）。

- .planning/INGEST-CONFLICTS.md
- .planning/MILESTONES.md
- .planning/PROJECT.md
- .planning/RETROSPECTIVE.md
- .planning/ROADMAP.md
- .planning/STATE.md
- .planning/WINDOWS.md
- .planning/debug/resolved/g-01.1-2-backspace-fallback.md
- .planning/debug/resolved/g-01.1-4-focus-commit-wrong-ic.md
- .planning/debug/resolved/g-01.1-6a-candidate-dedup.md
- .planning/debug/resolved/g-01.1-6b-kanji-ranking.md
- .planning/intel/SYNTHESIS.md
- .planning/intel/constraints.md
- .planning/intel/context.md
- .planning/intel/decisions.md
- .planning/intel/requirements.md
- .planning/milestones/v1.0-MILESTONE-AUDIT.md
- .planning/milestones/v1.0-REQUIREMENTS.md
- .planning/milestones/v1.0-ROADMAP.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-01-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-02-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-03-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-04-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-05-PLAN.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-PATTERNS.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-RESEARCH.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-REVIEW.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-UAT.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-VALIDATION.md
- .planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-01-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-02-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-03-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-04-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-05-PLAN.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-05-SUMMARY.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-CONTEXT.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-PATTERNS.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-RESEARCH.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-REVIEW.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-VALIDATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.2-reselection-redesign/reference-01.1-06-PLAN.superseded.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-01-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-02-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-03-PLAN.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-CONTEXT.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-PATTERNS.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-RESEARCH.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-REVIEW.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-UAT.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-VALIDATION.md
- .planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-VERIFICATION.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-01-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-01-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-02-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-02-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-03-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-03-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-04-PLAN.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-04-SUMMARY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-CONTEXT.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-PATTERNS.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-RESEARCH.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-REVIEW.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-SECURITY.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-UAT.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-VALIDATION.md
- .planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-VERIFICATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-01-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-01-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-02-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-02-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-03-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-03-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-04-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-04-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-05-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-05-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-06-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-06-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-07-PLAN.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-07-SUMMARY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-CONTEXT.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-PATTERNS.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-RESEARCH.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-REVIEW.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-SECURITY.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-VALIDATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/02-VERIFICATION.md
- .planning/milestones/v1.0-phases/02-core-conversion-flow/deferred-items.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-01-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-02-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-03-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-04-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-05-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-06-PLAN.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-06-SUMMARY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-CONTEXT.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-PATTERNS.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-RESEARCH.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-REVIEW.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-SECURITY.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-UAT.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-VALIDATION.md
- .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-01-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-01-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-02-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-02-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-03-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-03-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-04-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-04-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-05-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-05-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-06-PLAN.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-06-SUMMARY.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-CONTEXT.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-PATTERNS.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-REVIEW.md
- .planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-VERIFICATION.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-01-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-01-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-02-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-02-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-03-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-03-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-05-PLAN.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-05-SUMMARY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-CONTEXT.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-PATTERNS.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-RESEARCH.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-REVIEW.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-SECURITY.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-VALIDATION.md
- .planning/milestones/v1.0-phases/03.1-symspell-2/03.1-VERIFICATION.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-01-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-01-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-02-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-02-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-03-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-03-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-04-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-04-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-05-PLAN.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-05-SUMMARY.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-CONTEXT.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-PATTERNS.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REQUIREMENTS-GUARD.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-RESEARCH.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-REVIEW.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-SAVE-TIMING.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-VALIDATION.md
- .planning/milestones/v1.0-phases/04-user-dictionary-learning/04-VERIFICATION.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-01-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-01-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-02-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-02-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-03-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-03-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-04-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-04-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-05-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-05-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-06-PLAN.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-06-SUMMARY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-CONTEXT.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-DISCUSSION-LOG.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-PATTERNS.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-RESEARCH.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-REVIEW-FIX.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-REVIEW.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-SECURITY.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-UAT.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-VALIDATION.md
- .planning/milestones/v1.0-phases/05-fcitx5/05-VERIFICATION.md
- .planning/milestones/v1.1-MILESTONE-AUDIT.md
- .planning/milestones/v1.1-REQUIREMENTS.md
- .planning/milestones/v1.1-ROADMAP.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-01-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-01-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-02-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-02-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-03-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-03-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-04-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-04-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-05-PLAN.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-05-SUMMARY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-CONTEXT.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-DISCUSSION-LOG.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-PATTERNS.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-RESEARCH.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-REVIEW.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-SECURITY.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-UAT.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-VALIDATION.md
- .planning/milestones/v1.1-phases/06-standardpaths/06-VERIFICATION.md
- .planning/milestones/v1.1-phases/06-standardpaths/COVERAGE.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-01-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-01-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-02-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-02-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-03-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-03-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-04-PLAN.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-04-SUMMARY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-CONTEXT.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-DISCUSSION-LOG.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-PATTERNS.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-RESEARCH.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-REVIEW.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-SECURITY.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-UAT.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-VALIDATION.md
- .planning/milestones/v1.1-phases/07-verification-docs/07-VERIFICATION.md
- .planning/milestones/v1.2-MILESTONE-AUDIT.md
- .planning/milestones/v1.2-REQUIREMENTS.md
- .planning/milestones/v1.2-ROADMAP.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-01-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-01-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-02-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-02-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-03-PLAN.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-03-SUMMARY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-CONTEXT.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-DISCUSSION-LOG.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-PATTERNS.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-RESEARCH.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-REVIEW-FIX.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-REVIEW.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-SECURITY.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-UAT.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-VALIDATION.md
- .planning/milestones/v1.2-phases/08-candidate-ranking/08-VERIFICATION.md
- .planning/milestones/v1.2-phases/09-backspace/09-01-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-01-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-02-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-02-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-03-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-03-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-04-PLAN.md
- .planning/milestones/v1.2-phases/09-backspace/09-04-SUMMARY.md
- .planning/milestones/v1.2-phases/09-backspace/09-CONTEXT.md
- .planning/milestones/v1.2-phases/09-backspace/09-D155-LOG.md
- .planning/milestones/v1.2-phases/09-backspace/09-D156-UAT.md
- .planning/milestones/v1.2-phases/09-backspace/09-DISCUSSION-LOG.md
- .planning/milestones/v1.2-phases/09-backspace/09-PATTERNS.md
- .planning/milestones/v1.2-phases/09-backspace/09-RESEARCH.md
- .planning/milestones/v1.2-phases/09-backspace/09-REVIEW.md
- .planning/milestones/v1.2-phases/09-backspace/09-SECURITY.md
- .planning/milestones/v1.2-phases/09-backspace/09-UAT.md
- .planning/milestones/v1.2-phases/09-backspace/09-VALIDATION.md
- .planning/milestones/v1.2-phases/09-backspace/09-VERIFICATION.md
- .planning/milestones/v1.2-phases/09-backspace/uat/README.md
- .planning/milestones/v1.3-MILESTONE-AUDIT.md
- .planning/milestones/v1.3-REQUIREMENTS.md
- .planning/milestones/v1.3-ROADMAP.md
- .planning/milestones/v1.3-phases/10-word-registration/10-01-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-01-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-02-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-02-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-03-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-03-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-04-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-04-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-05-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-05-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-06-PLAN.md
- .planning/milestones/v1.3-phases/10-word-registration/10-06-SUMMARY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-CONTEXT.md
- .planning/milestones/v1.3-phases/10-word-registration/10-D170-UAT.md
- .planning/milestones/v1.3-phases/10-word-registration/10-DISCUSSION-LOG.md
- .planning/milestones/v1.3-phases/10-word-registration/10-PATTERNS.md
- .planning/milestones/v1.3-phases/10-word-registration/10-RESEARCH.md
- .planning/milestones/v1.3-phases/10-word-registration/10-REVIEW.md
- .planning/milestones/v1.3-phases/10-word-registration/10-SECURITY.md
- .planning/milestones/v1.3-phases/10-word-registration/10-VALIDATION.md
- .planning/milestones/v1.3-phases/10-word-registration/10-VERIFICATION.md
- .planning/milestones/v1.3-phases/11-alt/11-01-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-01-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-02-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-02-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-03-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-03-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-04-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-04-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-05-PLAN.md
- .planning/milestones/v1.3-phases/11-alt/11-05-SUMMARY.md
- .planning/milestones/v1.3-phases/11-alt/11-CONTEXT.md
- .planning/milestones/v1.3-phases/11-alt/11-D189-UAT.md
- .planning/milestones/v1.3-phases/11-alt/11-DISCUSSION-LOG.md
- .planning/milestones/v1.3-phases/11-alt/11-PATTERNS.md
- .planning/milestones/v1.3-phases/11-alt/11-RESEARCH.md
- .planning/milestones/v1.3-phases/11-alt/11-REVIEW.md
- .planning/milestones/v1.3-phases/11-alt/11-SECURITY.md
- .planning/milestones/v1.3-phases/11-alt/11-VALIDATION.md
- .planning/milestones/v1.3-phases/11-alt/11-VERIFICATION.md
- .planning/milestones/v1.4-MILESTONE-AUDIT.md
- .planning/milestones/v1.4-REQUIREMENTS.md
- .planning/milestones/v1.4-ROADMAP.md
- .planning/milestones/v1.4-phases/12-mru/12-01-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-01-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-02-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-02-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-03-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-03-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-04-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-04-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-05-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-05-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-06-PLAN.md
- .planning/milestones/v1.4-phases/12-mru/12-06-SUMMARY.md
- .planning/milestones/v1.4-phases/12-mru/12-CONTEXT.md
- .planning/milestones/v1.4-phases/12-mru/12-DISCUSSION-LOG.md
- .planning/milestones/v1.4-phases/12-mru/12-PATTERNS.md
- .planning/milestones/v1.4-phases/12-mru/12-RESEARCH.md
- .planning/milestones/v1.4-phases/12-mru/12-REVIEW-FIX.md
- .planning/milestones/v1.4-phases/12-mru/12-REVIEW.md
- .planning/milestones/v1.4-phases/12-mru/12-SECURITY.md
- .planning/milestones/v1.4-phases/12-mru/12-UAT.md
- .planning/milestones/v1.4-phases/12-mru/12-VALIDATION.md
- .planning/milestones/v1.4-phases/12-mru/12-VERIFICATION.md
- .planning/milestones/v1.4-phases/13-romaji/13-01-PLAN.md
- .planning/milestones/v1.4-phases/13-romaji/13-01-SUMMARY.md
- .planning/milestones/v1.4-phases/13-romaji/13-02-PLAN.md
- .planning/milestones/v1.4-phases/13-romaji/13-02-SUMMARY.md
- .planning/milestones/v1.4-phases/13-romaji/13-CONTEXT.md
- .planning/milestones/v1.4-phases/13-romaji/13-DISCUSSION-LOG.md
- .planning/milestones/v1.4-phases/13-romaji/13-PATTERNS.md
- .planning/milestones/v1.4-phases/13-romaji/13-RESEARCH.md
- .planning/milestones/v1.4-phases/13-romaji/13-REVIEW-FIX.md
- .planning/milestones/v1.4-phases/13-romaji/13-REVIEW.md
- .planning/milestones/v1.4-phases/13-romaji/13-SECURITY.md
- .planning/milestones/v1.4-phases/13-romaji/13-VALIDATION.md
- .planning/milestones/v1.4-phases/13-romaji/13-VERIFICATION.md
- .planning/milestones/v1.5-MILESTONE-AUDIT.md
- .planning/milestones/v1.5-REQUIREMENTS.md
- .planning/milestones/v1.5-ROADMAP.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-01-PLAN.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-01-SUMMARY.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-CONTEXT.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-PATTERNS.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-RESEARCH.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-REVIEW.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-SECURITY.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-VALIDATION.md
- .planning/milestones/v1.5-phases/14-romaji-debt/14-VERIFICATION.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-01-PLAN.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-01-SUMMARY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-02-PLAN.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-02-SUMMARY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-CONTEXT.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-PATTERNS.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-RESEARCH.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-REVIEW-FIX.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-REVIEW.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-SECURITY.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-VALIDATION.md
- .planning/milestones/v1.5-phases/15-slash-separator/15-VERIFICATION.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-01-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-01-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-02-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-02-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-03-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-03-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-04-PLAN.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-04-SUMMARY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-CONTEXT.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-DISCUSSION-LOG.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-PATTERNS.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-RESEARCH.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-REVIEW-FIX.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-REVIEW.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-SECURITY.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-UAT.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-VALIDATION.md
- .planning/milestones/v1.5-phases/16-realtime-guide/16-VERIFICATION.md
- .planning/research/ARCHITECTURE.md
- .planning/research/FEATURES.md
- .planning/research/PITFALLS.md
- .planning/research/STACK.md
- .planning/research/SUMMARY.md
- .planning/todos/completed/2026-09-27-add-user-word-registration.md
- .planning/todos/completed/2026-09-27-pass-through-alt-modified-keys-as-plain-keys-for-vim.md
- .planning/todos/completed/2026-09-28-switch-learning-to-mru.md
- .planning/todos/completed/2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md
- .planning/todos/completed/get-candidates-count-mismatch.md
- .planning/todos/completed/merge-candidate-learn-pair-asymmetry.md
- .planning/todos/completed/record-selection-lost-update.md
- .planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md
- .planning/todos/done/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md
- .planning/todos/done/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md
- .planning/todos/done/e2e-fcitx5-launch-logic-duplicated.md
- .planning/todos/done/punctuation-kutouten-conversion.md
- .planning/todos/done/reload-dictionaries-drops-pending.md
- .planning/todos/done/select-candidate-unbounded-loop.md
- .planning/todos/done/symspell-second-layer-for-kunreisiki-fuzzy-match.md
- .planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md
- .planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md
- AGENTS.md
- WORKFLOW.md
- specs/001-fcitx5-sekka-impl/checklists/requirements.md
- specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
- specs/001-fcitx5-sekka-impl/data-model.md
- specs/001-fcitx5-sekka-impl/plan.md
- specs/001-fcitx5-sekka-impl/quickstart.md
- specs/001-fcitx5-sekka-impl/research.md
- specs/001-fcitx5-sekka-impl/spec.md
- specs/001-fcitx5-sekka-impl/tasks.md

## User rulings

<!-- この監査ではまだ裁定の聞き取りをしていない。brief の指定どおり前回の監査は無い扱いで、
     active な `.project/research/` も無かった（carry-forward の `planned: no` の行は無い）。
     下の2行は、同じ主張についての M011 の監査（`.project/archive/011-version-0-8-0/research/DOCS-AUDIT.md`）の
     User rulings をそのまま写したもの。brief が伝えるユーザーの指示（同じ主張が再び現れたら accept-drift を保つ）に従う。
     番号の取り違えを避けるため、同じ主張は同じ番号（#9・#10）を保ち、新しい行は #11 から振った。 -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 9 | accept-drift | 「#9 accept-drift, #10 accept-drift」（2026-11-29、M011 define） | n/a (accept-drift) |
| 10 | accept-drift | 「#9 accept-drift, #10 accept-drift」（2026-11-29、M011 define） | n/a (accept-drift) |
| 11 | accept-drift | 「#11 accept-drift, #12 accept-drift approve」（2026-11-29、M012 define） | n/a (accept-drift) |
| 12 | accept-drift | 「#11 accept-drift, #12 accept-drift approve」（2026-11-29、M012 define） | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。主張は変わらず再び現れたので同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 11 | .specify/memory/constitution.md | "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | unverifiable | NEEDS-USER | リモートを読まない制約で PR #11 の checks を読んでいない。読み取りのみの `gh pr view 11 --json statusCheckRollup,mergedAt` を許すか、今回は確かめないことを認める（文書の誤りではない） |
| 12 | PUBLISHING.md | "`sekka-workspace`、private" / 公開2リポジトリは "public" | unverifiable | NEEDS-USER | リモートを読まない制約で可視性を読んでいない。読み取りのみの `gh repo view … --json visibility` を許すか、今回は確かめないことを認める（文書の誤りではない） |
