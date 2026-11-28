# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M009 の再点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar でのみ実行した。
     前回の監査（M008 inspect、Audited HEAD 75a8edc）を引き継ぎ、changed set（75a8edc..HEAD）に入る文書と、
     証拠が changed set のパス（またはその親ディレクトリ）を名指す行、コマンドの行はすべて確かめ直した。
     どちらにも当たらない verified の行だけを `unchanged: ` 付きで写した。
     M009 は CI の clippy の lint を直し、CI の Rust のツールチェーンを固定する予定なので、CI のゲートと
     ツールチェーンについての主張（憲章の品質ゲート・開発ワークフロー、CLAUDE.md、PUBLISHING.md）を重点的に見た。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-28
Audited HEAD: 893f7422a9407e473013c2c0951682e7292ef1e8
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 167 |
| stale | 2 |
| aspirational | 0 |
| unverifiable | 3 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 憲章は「`cargo clippy`を警告ゼロで通過しなければならない（MUST）」「CIパイプラインはマージ前に通過しなければならない（MUST）」と定めるが、M008 の T001（`ef5ec33`）が足した `libsekka/src/capi.rs:525` の `if` が CI の stable（rustc 1.100.1）の `clippy::needless_bool` に当たり、ルート CI の libsekka (Rust) ジョブは PR #8（run 46145293251）でも、その merge 後の master の HEAD `893f742`（run 46146327422）でも failure のまま。PR #8 はその失敗のまま、PR に承認の記録なしで merge された。dev shell のツールチェーン（fenix の nightly、rustc 1.96.0-nightly 2026-03-14、`flake.lock` で固定）では同じ `cargo clippy --all-targets -- -D warnings` が通るため、手元の Project verify では見えない。

実行した検証（いずれも sidecar、Audited HEAD）:

- M008 の Project verify の連鎖（`.project/archive/008-staged-kana-switch-and-space/plan/PLAN.md:5`、prefix は sidecar の `.sekka-prefix`、basetemp だけ scratchpad へ替え、E2E は `-s` を付けた。`cargo build --release --offline` も足した）: `python3 -m pytest -p no:cacheprovider tools/tests` → 60 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 500 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → Finished（警告なし、dev shell の rustc 1.96.0-nightly 2026-03-14）。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` → `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 86。`(cd e2e && pytest -s)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 293 passed, 1 xfailed in 333.70s（`test_fuzzy_search.py` の既知の strict xfail）。全体 exit 0。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 60,824kB − 21,488kB = 39,336kB（39.3MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 起動時間差 0.158ms（なし 7.724ms・あり 7.881ms の中央値）、初回アクティベート 0.432ms、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.422ms・最大 0.702ms、`test_full_dict_latency.py` → 中央値 0.609ms（Nihongo、最大 0.767ms）・1.763ms（Kanji、最大 2.304ms）、起動後初回 0.730ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 3.416ms（Kanji）。前回の監査（Kanji 最大 7.298ms）より小さい。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。
- CI の結果は `gh run list`・`gh run view`・`gh pr view 8`・`gh api repos/YuSabo90002/sekka-workspace/branches/master` で読んだだけ（読み取りのみ）。PR #8（`gsd-path/M008`、head `1e82a29`）の run 46145293251: libsekka (Rust) failure（Clippy の手順で `error: this \`if\` guard returns a bool literal and is followed by another --> src/capi.rs:525:5`、`-D clippy::needless-bool implied by -D warnings`）、fcitx5-sekka (C++) skipped（`needs: libsekka`）、e2e・commitlint・tools tests は success。CI の rustc は `rustc 1.100.1 (20ddd0171 2026-11-25)`（`dtolnay/rust-toolchain@stable`）。merge 後の master（`893f742`）の push の run 46146327422 も libsekka (Rust) failure。前回の監査の HEAD `75a8edc` の push の run 46133954685 は success。
- 公開の版との対応は、ローカルブランチ `pub/libsekka`・`pub/fcitx5-sekka` とリモート追跡ブランチ `libsekka-public/master`・`fcitx5-sekka-public/master` を `git log`・`git diff` で読んだ。公開リモートへの通信（fetch・push）はしていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | unchanged: `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（`ls -a` で確認） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:2`、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`、`libsekka/src/dictionary/` が実在（`ls`） |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.7.2 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 86/86 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest)` → 293 passed, 1 xfailed in 333.70s（`test_fuzzy_search.py` の既知の strict xfail） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | unchanged: `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在 |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`、`.project/archive/001〜008`（`ls .project/archive` → 8 件、最新は `008-staged-kana-switch-and-space`）が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | unchanged: 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | unchanged: `flake.nix:62-63`（`git diff --stat f1a7854 HEAD` に flake.nix は無い） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell で実行: build Finished、cinstall 成功、test 全通過（lib 500 passed）、clippy 警告なし、fmt exit 0。ただし clippy が通るのは dev shell のツールチェーン（rustc 1.96.0-nightly 2026-03-14、`flake.nix:18-24` の fenix `latest` を `flake.lock` が固定）での話で、CI の stable 1.100.1 では同じコマンドが `libsekka/src/capi.rs:525` の `clippy::needless_bool` で失敗する（憲章の行を参照）。この文書は開発環境を dev shell と書くだけで、CI と同じツールチェーンだとは書いていない |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 86 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行 → 293 passed, 1 xfailed in 333.70s（`test_fuzzy_search.py` の既知の strict xfail） |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（M009 inspect 中、`ls .project` → `STATE.md`・`archive`・`research`）。直近に出荷した `.project/archive/008-staged-kana-switch-and-space/plan/PLAN.md:5` に Project verify があり、実行して exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`:100`（servicedir を書かない）、`:44`・`:127`（XDG_CONFIG_HOME・HOME）、`:80`・`:138-139`（DISPLAY 系を unset）。`git diff --stat 75a8edc HEAD` に conftest.py は無い。M008 で足した `e2e/test_staged_kana_switch.py` も `sekka_session_factory`（conftest のハーネス）だけを使う |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | unchanged: `.github/workflows/ci.yml:64-74`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`） |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | unchanged: `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`:98`（`LC_ALL=C tr -d '\000-\177'` で判定）、`tools/tests/test_mirror.py` を含む 60 件が通過 |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | unchanged: `.specify/memory/constitution.md:24`。`git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜008`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | unchanged: `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:1742`（`#[cfg(test)]`） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:` |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:820`（直前 `:813-819` に理由）、`:2097`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | stale | dev shell（rustc 1.96.0-nightly 2026-03-14）の sidecar では `cargo clippy --offline --all-targets -- -D warnings` → Finished（警告なし）。しかし品質ゲートとして走る CI（`.github/workflows/ci.yml:18-24`、`dtolnay/rust-toolchain@stable` で版を固定していない）の stable rustc 1.100.1 では、PR #8 の run 46145293251 と、merge 後の master `893f742` の push の run 46146327422 の両方で `error: this \`if\` guard returns a bool literal and is followed by another --> src/capi.rs:525:5`（`clippy::needless_bool`）で失敗。該当は M008 T001（`ef5ec33`）で足した `libsekka/src/capi.rs:525-528`（`if keysym == 0xFF08 \|\| is_printable_ascii(keysym) { return false; } true`）。`75a8edc`（M007）の run 46133954685 は success。公開ミラーの CI（`libsekka/.github/workflows/ci.yml` も `dtolnay/rust-toolchain@stable`）も同じ lint に当たるはず（未公開のため未確認） |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の run 46145293251 でも Check formatting の手順は通り、失敗は次の Clippy の手順 |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:1742` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/basic_test.cpp` ほか、ctest 86/86 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `.specify/memory/constitution.md:139-141`・`:253`。`e2e/test_candidate_ui.py:33` 等が通過（293 passed, 1 xfailed in 333.70s（`test_fuzzy_search.py` の既知の strict xfail））、CI は `.github/workflows/ci.yml:93-110`（e2e ジョブ、PR #8 の run でも success） |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `e2e/test_candidate_ui.py:33`（プリエディットと候補列が標準シグナルだけで届く）通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:588-627`（notifications アドオン経由）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23`（`FCITX_CONFIGURATION(SekkaConfig, …)`） |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:50`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`e2e/test_staged_kana_switch.py:407`（TriggerKey=space でも選び直しが働く）通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | M008 T001（`ef5ec33`）で README に選び直しのキーの表が入った: `fcitx5-sekka/README.md:35-45`・`README.en.md:38-48`（Ctrl-J・Ctrl-N 次候補 / Ctrl-P 前候補 / Enter・Ctrl-M 決定 / Esc・Ctrl-G 取消 / BackSpace ローマ字へ戻す / Ctrl-A・U・I・K・L・E 種別の切り替え / Ctrl-R 登録）。表に無いキー（スペース・`q` を含む）の扱いは `README.md:47-51`・`README.en.md:50-56`、Ctrl-J 直後の Ctrl-U・I・K は `README.md:53-58`・`README.en.md:58-65`、Ctrl-R・Ctrl-G・登録中のカーソルキー・`>` も README にある。表は実装 `libsekka/src/capi.rs:133-209`（`handle_selecting_key`: BackSpace `:140-152`、Ctrl-J/N・P・M・G・A・U・I/K・L・E・R `:154-196`、Enter/KP_Enter `:199-202`、Esc `:203-206`）と一致し、表と同じ集合を `is_selecting_table_key`（`:219-240`）が持つ。前回の stale（Space・Ctrl-N・Ctrl-P・Ctrl-M・`q`・BackSpace が無い）は解消。KP_Enter は表では「Enter」に含めて書かれている |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）が、今回の実行では中央値 0.422〜1.763ms・最大 2.304ms（フル辞書 `Kanji`）、起動後初回 0.730ms、ガイド有りの1打鍵の往復も最大 3.416ms で、すべての標本で全体が 5ms 未満だった（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行）。ただし前回の監査（M008 inspect）の実行では最大が 7.298ms で、実行ごとに揺れる。fcitx5-sekka 分だけを切り出して合否で測る計測は無いので、今回の上限だけでは MUST を確かめたことにならない。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る（Queue #4 で accept-drift と裁定済み） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体ではフル辞書 `Kanji` の中央値 1.763ms で、libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion、`libsekka/Cargo.toml:34`）を実行して読む必要がある |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過、実測は最大 3.416ms（ガイド有りの1打鍵の往復、`Kanji`）、Ctrl-J の遅延の最大は 2.304ms（フル辞書 `Kanji`） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 60,824kB − 21,488kB = 39,336kB（39.3MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:1-12`・`:170`（差 ≤10ms で assert）。実測 差 0.158ms（なし 7.724ms・あり 7.881ms の中央値）、初回アクティベート 0.432ms。maps 直後は sekka.so・辞書とも未ロード（遅延ロード） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 30 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:713`）・`SekkaDictionaryFfi`（`:725`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:39-46`（capi メタデータ）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29` |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 30 個に対し `catch_unwind` 33 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | `.specify/memory/constitution.md:228-229`。`git branch -a` に `gsd-path/M009`。HEAD `893f742` は「Merge pull request #8 from YuSabo90002/gsd-path/M008」（`gh pr view 8` → MERGED 2026-11-28T12:46:36Z） |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | stale | `.specify/memory/constitution.md:233-234`。PR #8 は `statusCheckRollup` が libsekka (Rust) FAILURE・fcitx5-sekka (C++) SKIPPED のまま merge された（`gh pr view 8 --json statusCheckRollup,mergedAt`）。PR の本文は Archive・Ship・Default・Branch の4行と GSD Path の署名だけで、コメントもレビューも0件（例外の承認の記録が無い）。master にブランチ保護は無い（`gh api …/branches/master` → `protected: false`、`required_status_checks.enforcement_level: off`）ので、失敗した check は merge を止めない。直近の M006・M007 の PR の run 46126449870・46132999388 は success だった |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:21-28`（Rust の4ゲート）、`:30-61`（C++ のビルドと ctest）、`:63-74`（commitlint）、`:93-110`（e2e）。設定どおり clippy のゲートは PR #8 で失敗を報告した（ゲートが働いていないのではなく、失敗のまま merge された。上の2行を参照）。Rust のツールチェーンは `dtolnay/rust-toolchain@stable`（`:18`）で版の固定は無く、表もツールチェーンの版には触れていない |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | `.specify/memory/constitution.md:38-45`。公開サブツリーの英語文書は `libsekka/README.en.md`・`fcitx5-sekka/README.en.md` だけで、どちらも日本語版 `README.md` と並ぶ。M008 で足したコメント（`libsekka/src/capi.rs:128-132`・`:340-342`、`libsekka/src/context.rs:1450-1460` ほか）も英語 |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（libsekka 7/7・fcitx5-sekka 8/8）、コードフェンス行（libsekka 9/9・fcitx5-sekka 6/6、`^\`\`\``）、表の行（17/17・21/21、`^\|`）、箇条書きの行（libsekka 17/17・fcitx5-sekka 18/18）が一致。M008 の追記（`git diff 75a8edc HEAD -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md`）は日英とも同じ4か所（選び直しのキーの表7行、表に無いキーとスペース・`q` の段落、Ctrl-J 直後の Ctrl-U・I・K の段落、登録中の同じ働きの1文）を同じ内容で足している。libsekka の README は M008 で変わっていない |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | unchanged: `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | unverifiable | `PUBLISHING.md:3`・`:8-9`。公開2リポジトリの可視性はリポジトリの外（GitHub の設定）にあり、本監査は公開リモートへの通信をしない。`sekka-workspace` については、`gh api repos/YuSabo90002/sekka-workspace/rulesets` が「Upgrade to GitHub Pro or make this repository public to enable this feature.」（HTTP 403）を返し、private であることと合う。公開2リポジトリは `gh repo view --json visibility` 等で確かめる必要がある |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | unchanged: `git ls-tree --name-only pub/libsekka`・`pub/fcitx5-sekka` にどれも無い |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | `PUBLISHING.md:15`。`git show --name-only --format= 1e82a29`（ship: M008 — staged-kana-switch-and-space）の `.project/` 以外のパス → 0 件（`grep -vc '^\.project/'` → 0） |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | unchanged: `git log --oneline -1 pub/libsekka` → `2878e88 chore(libsekka): release 0.7.1`、`libsekka-public/master` も `2878e88`。`pub/fcitx5-sekka` と `fcitx5-sekka-public/master` はともに `6840dc1 chore(fcitx5-sekka): release 0.7.1 and require libsekka >= 0.7.1`。`git rev-list --max-parents=0 pub/libsekka pub/fcitx5-sekka` → `ae9257e`・`e20bfa6`（initial public release 0.1.0） |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | unchanged: `mirror/libsekka`・`mirror/fcitx5-sekka` → どちらも `f1a7854`（Merge PR #6 from gsd-path/M006、0.7.1 の公開）。`git diff --quiet f1a7854:libsekka pub/libsekka`・`f1a7854:fcitx5-sekka pub/fcitx5-sekka` → どちらも差なし（tree が公開の先頭 0.7.1 と一致）。M007 の `0c05aea` は未公開（下の行）で、HEAD `75a8edc` の tree とは違う |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 60 件が通過（sidecar） |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | unchanged: `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`） |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | unchanged: `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | unchanged: `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | unchanged: `tools/mirror.sh:142-147`（`--push` のときだけ `git push "$remote" "pub/$prefix:refs/heads/master"`、それ以外は `not pushed`） |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `repository: YuSabo90002/libsekka`、`ref: v${{ steps.sekka.outputs.version }}`）。`git diff --stat 75a8edc HEAD` に `fcitx5-sekka/.github/` は無い |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.7.2`、M008 T002 `4e799ac` で更新）、`fcitx5-sekka/bin/sekka_version.sh:5` がその行を読む。版は `libsekka/Cargo.toml:3`（`0.7.2`）・`libsekka/Cargo.lock` の `sekka` `0.7.2`・`fcitx5-sekka/CMakeLists.txt:2`（`VERSION 0.7.2`）・`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:17`（`release version="0.7.2"`）と揃い、下限は `fcitx5-sekka/CMakeLists.txt:29`（`sekka>=0.7.1`）のまま。公開 libsekka の `v0.7.2` はまだ無い（0.7.2 は未公開、下の行）ので、公開の順序（libsekka を先に出す）を守る必要がある |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | sidecar で実行 → 3 行 `0c05aea T001: 登録ポップアップで…`（M007）・`4e799ac T002: 両サブツリーの版を 0.7.2 にそろえる`・`ef5ec33 T001: Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K で直接切り替え…`（M008）、どれも未公開。`mirror/fcitx5-sekka..HEAD -- fcitx5-sekka` も同じ 3 行。日本語の件名なので、公開には `--messages` が要る（`tools/mirror.sh:15-21`） |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | unchanged: `PUBLISHING.md:79-84`。`git tag -l 'v*'` → `v0.1.0`〜`v0.6.0`（モノレポのコミットを指す）と `v1.0`〜`v1.5` だけ。公開済みの `v0.7.0`・`v0.7.1` はローカルに無い（refspec で直接押した手順と合う）。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が…版タグ（例: `v0.7.0`）をローカルに作り直すため）" | config | verified | unchanged: `PUBLISHING.md:88`。`git tag -l v0.7.0`・`git tag -l v0.7.1` → どちらも空（作り直されていない）。fetch そのものは公開リモートへの通信になるので実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:76-86`。順序の理由は fcitx5-sekka 公開 CI が libsekka の `v<版>` を checkout すること（`fcitx5-sekka/.github/workflows/ci.yml:29-34`）。0.7.1 の公開の跡はこの順と合う: `pub/libsekka` の `2878e88` の committer date 2026-11-28T17:49:03、`pub/fcitx5-sekka` の `6840dc1` が 17:49:05（libsekka が先）。ローカルの `mirror/libsekka`・`mirror/fcitx5-sekka` は `f1a7854` のままで、その tree は公開の先頭と一致（`git diff --quiet f1a7854:libsekka pub/libsekka` → 差なし）。0.7.2 は未公開。push は実行していない |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40`（大文字規則4パターン）通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/src/candidate.rs:61`（段の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs`（M008 で変わっていない） |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>` を変換すると読み「ちょう>」（超）を…`>teki` を変換すると読み「>てき」（的）を引く…`>` を打った時点で、表示中の語は確定する…変換しなければ…そのままの文字で確定する（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:44`（`AFFIX_MARKER = '>'`）・`:1650-1652`（`>` を含むバッファは `build_affix_candidates` へ）。`e2e/test_affix_input.py:168`（超）・`:312`（日本の直後の `>` で日本が確定し 的）・`:380`（`a>b`）通過 |
| "`>` を含む読みは完全一致と生成候補（ひらがな・カタカナ・ローマ字）だけで引き、あいまい検索はかけない。逆に、`>` を含まない普通の変換には、接頭辞・接尾辞の読みにしか無い語は出ない。送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:1796-1805`（`build_affix_candidates`: `lookup_dictionary_exact` と生成候補だけ）、`:1956`・`:1977`・`:1997`・`:2060`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452`（普通の変換に出ない）、`cargo test` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と → で1文字ずつ、Home と End で先頭と末尾へ…（テンキーの同じキーも含む）…BackSpace は…前の1文字を、Delete は…後ろの1文字を消す。ローマ字の打ちかけや変換中にこれらのキーを押すと、次の字を打ったときと同じもの（選び直しの間は選んでいる候補）をまずカーソルの位置に確定し、それから動く（Delete はカーソルの後ろの1文字を消す）" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:535-544`（Left/Right/Home/End/Delete と KP_ 版）、`:657-680`（まず `route_key` で外と同じ確定をし、`absorb_registration_output` で単語に入れてから `move_registration_cursor`/`delete_registration_draft_forward`）、選び直し中は `route_key` の `:459-470`（選択中の候補を `confirm`）。単体テスト `registration_cursor_keys_commit_first_romaji_being_typed`（`:5473`）・`…_a_staged_candidate`（`:5500`）・`…_the_selected_candidate`（`:5526`）・`…_and_learn_like_the_next_character`（`:5586`）、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` は 36,597,042 バイト（`[fulldict_db] 生成: 0.38秒 / 36597042バイト`）。フル辞書の E2E が通過 |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml:22`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過（lib 500 passed） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、E2E が生成した `full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった"（節「更新の注意（0.5.0）」の版表記） | status | verified | 公開履歴 `pub/libsekka`: `8c86faf chore(libsekka): release 0.4.0` の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039 … release 0.5.0` は `last_selected: u64`。現行の版は `libsekka/Cargo.toml:3`（`0.7.2`） |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180`（順位を保って一度だけ移行）通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | unchanged: 静的に確認: 0.5.0（`pub/libsekka` の `8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い（`src/dictionary/mod.rs:29`）。`FORMAT_VERSION = 2` は両版で同じ（`dict_format.rs:68`）。括弧内の症状は旧版バイナリを動かしておらず再現していない |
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
| "Prefixes and suffixes are looked up under readings marked with `>`…Converting `chou>` looks up the reading ちょう> (超)…`>teki`…>てき (的)…Typing the `>` commits the word that is displayed…(`a>b` → a>b)" | feature | verified | `libsekka/README.en.md:37-43`。`libsekka/src/context.rs:44`・`:1650-1652`、`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "Readings containing `>` are looked up by exact match and the generated candidates…without fuzzy search…an ordinary conversion without `>` never offers words that exist only under prefix or suffix readings. Suffixes with okurigana are not supported." | feature | verified | `libsekka/README.en.md:43-46`。`libsekka/src/context.rs:1796-1805`・`:1956`・`:1977`・`:1997`・`:2060`、`e2e/test_affix_input.py:452` 通過 |
| "During word registration, the word being registered has a cursor. ← and → … Home and End … (including the same keys on the keypad)…BackSpace…Delete…While romaji is half-typed or a conversion is in progress, these keys first commit at the cursor what typing the next character would commit (during reselection, the selected candidate), and then move (Delete deletes the character after the cursor)." | feature | verified | `libsekka/README.en.md:48-54`。`libsekka/src/capi.rs:535-544`・`:657-680`・`:459-470`、`capi.rs:5473`・`:5500`・`:5526` の単体テスト、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、E2E が生成した `master-dict.db` は 36,597,042 バイト（`[fulldict_db] 生成: 0.38秒 / 36597042バイト`）。フル辞書の E2E が通過 |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml:22`、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、E2E が生成した `full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order"（節 "Upgrading to 0.5.0" の版表記） | status | verified | unchanged: `pub/libsekka` の `8c86faf`（release 0.4.0）`src/dictionary/mod.rs:29` は `frequency`、`8b37039`（release 0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | unchanged: 日本語版と同じ静的確認: 0.5.0 `last_selected` は `#[serde(default)]`、0.4.0 `frequency` は default なし（`pub/libsekka` の `8b37039`・`8c86faf` の `src/dictionary/mod.rs`）。括弧内の症状は旧版バイナリでは再現していない |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules` で `sekka>=0.7.1`） |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…語幹からかながまだ1文字もできていないとき、その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／次候補） | feature | verified | `fcitx5-sekka/README.md:29-33`。`e2e/test_key_operations.py:93`、`e2e/test_candidate_ui.py:33` 通過 |
| 選び直し中のキーの表（"Ctrl-J・Ctrl-N 次候補 / Ctrl-P 前候補 / Enter・Ctrl-M 選んでいる候補に決めて候補ウィンドウを閉じる（確定は次のキーまで遅延する） / Esc・Ctrl-G 取消 / BackSpace 候補ウィンドウを閉じ、元のローマ字に戻して最後の1文字を消す / Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E 漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字 / Ctrl-R 単語登録に入る"） | feature | verified | `fcitx5-sekka/README.md:35-45`。`libsekka/src/capi.rs:133-209`（`handle_selecting_key`）。`e2e/test_key_operations.py:93`（Ctrl-J・Ctrl-N）・`:116`（Ctrl-P）・`:149`（Enter・Ctrl-M で確定表示状態へ戻る）・`:193`（Ctrl-G・Esc）・`:235`（直接切替）、`e2e/test_backspace_after_conversion.py:95`（ウインドウを閉じてローマ字に戻り何も送らない）、`e2e/test_word_registration.py:377`（候補ウインドウから登録に入る）通過 |
| "表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない…（`Kanji` Ctrl-J Ctrl-J スペース → 「漢字 」）、`q` は選んでいる候補を確定して次の入力のローマ字になる（本家 Sekka のスペースの次候補・`q` の取消とは違う）" | feature | verified | `fcitx5-sekka/README.md:47-50`。`libsekka/src/capi.rs:128-132`（M008: Space と `q` を表から外した）・`:459-470`（その他のキーは `confirm` してから入力として処理し直す）。`e2e/test_staged_kana_switch.py:307`（`[("漢字 ",)]`）・`:328`（q）、`e2e/test_key_operations.py:259`、`e2e/test_realtime_guide.py:586`（q で「英語」が確定し q が次のローマ字）通過 |
| "候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22`（`SekkaCandidateWord::select`） |
| "数字キーによる番号選択は…実装していない（候補に番号ラベルも出さない）" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "Ctrl-J で第1候補を置いた直後（候補ウィンドウは閉じている）は、Ctrl-U でひらがなの候補に、Ctrl-I・Ctrl-K でカタカナの候補に、候補ウィンドウを開かずに表示が替わる（`Kanji` Ctrl-J Ctrl-K → カンジ）。何も確定せず、替わった語は次のキーで確定する（生成したひらがな・カタカナは学習しない）。その読みに目当ての種類の候補が無ければ何も変えない。続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる。このときのほかの Ctrl＋英字…は、表示中の語を確定してからアプリへ渡す" | feature | verified | `fcitx5-sekka/README.md:53-58`。`libsekka/src/capi.rs:340-354`（`restage_hiragana`・`restage_katakana`、D-12 の確定より前に判定）、`libsekka/src/context.rs:1450-1460`（何も確定・学習しない。確定時の学習は候補の `learn_pair` に従い、生成したひらがな・カタカナは持たない）・`:1491`。`e2e/test_staged_kana_switch.py:138`（Ctrl-U・Ctrl-K、スペースで確定）・`:160`（Ctrl-I）・`:182`（くり返し）・`:207`（続く Ctrl-J）・`:251`（候補が無ければ何も変えない）・`:272`（ほかの Ctrl＋英字は確定してアプリへ）通過 |
| "確定はトリガー以外の次のキーまで遅延する" | feature | verified | `e2e/test_key_operations.py:327`・`:373`・`:401` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509`（`git diff --stat 75a8edc HEAD` に romaji.rs は無い） |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）"（版表記） | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/romaji.rs:338-339` は `rule!("wi", "ゐ")`・`rule!("we", "ゑ")`、`8b37039`（release 0.5.0）の `:340-341` は「うぃ」「うぇ」 |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`e2e/test_affix_input.py:403` 通過 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ。`chou>` を打って Ctrl-J を押すと…「超」…続けて次の語のローマ字を打つと「超」が確定する…`Nihon` Ctrl-J で「日本」を出してから `>teki`…「的」が出る（日本的）" | feature | verified | `fcitx5-sekka/README.md:73-78`。`e2e/test_affix_input.py:168`（超、次の語で確定）・`:312`（日本の直後の `>` で日本が確定し 的）通過 |
| "Ctrl-J をくり返すと、接頭辞・接尾辞の候補を順に替える。Ctrl-J を押さなければ、`>` はこれまでどおり文字のまま確定する（`a>b` + 空白 → a>b）。全角の「＞」は印にならない。送り仮名付きの接尾辞と、Ctrl-R での接頭辞・接尾辞の登録には対応していない" | feature | verified | `fcitx5-sekka/README.md:78-81`。`e2e/test_affix_input.py:214`（Ctrl-J のくり返し）・`:380`（`a>b`）・`:430`（全角＞）通過。`>` を含む読みは `build_affix_candidates`（`libsekka/src/context.rs:1796`）だけを通り、登録の読みは空（`:1646-1652`） |
| "Ctrl-J を押してから30秒の間は…第1候補が入力パネルの上の行に `[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `fcitx5-sekka/README.md:82-87`。`libsekka/src/context.rs:361`（`GUIDE_WINDOW` 30秒）、`e2e/test_realtime_guide.py:190`・`:228`・`:402`・`:531`・`:639`・`:678` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `fcitx5-sekka/README.md:88-94`。`e2e/test_word_registration.py:193`・`:309`・`:534`・`:728`・`:1079` 通過 |
| "登録する単語を組み立てる段でも、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は同じに働き（入れ子ではいちばん内側の段だけ）、替わった語は次のキーで単語のカーソルの位置に入る" | feature | verified | `fcitx5-sekka/README.md:94-96`。`libsekka/src/capi.rs:518-523`（登録中の Ctrl-R・U・I・K は内側の段に表示中の候補があるときだけ内側へ渡す）。`e2e/test_staged_kana_switch.py:474`（登録のポップアップでも替わり次のキーで単語に入る）・`:520`（入れ子ではいちばん内側だけ）・`:561`（内側に表示が無いときは何もしない）通過 |
| "登録する単語の中では、← と → でカーソルを1文字ずつ、Home と End で先頭と末尾へ動かせる（テンキーの同じキーも使える）…ローマ字の打ちかけや変換の表示・選び直しの間にこれらのカーソルキーを押すと、次の字を打ったときと同じもの（選び直しの間は選んでいる候補）をまずカーソルの位置に確定し、それから動く…例えば「語」を変換した直後に ← を押すと「語」が確定してカーソルがその手前に移り、続けて「日本」を変換すると「日本語」になる。登録していないときのこれらのキーは、これまでどおりアプリへ渡る" | feature | verified | `fcitx5-sekka/README.md:98-104`。`libsekka/src/capi.rs:535-544`・`:657-680`、`e2e/test_registration_cursor.py:296`（先に確定してから動く）・`:358`（フル辞書で「語」を変換→←→「日本」で「日本語」）・`:587`（登録外はアプリへ渡る）通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `fcitx5-sekka/README.md:106-`。`e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1`。`:29` の下限は `sekka>=0.7.1`（README は下限の版を書いていないが、記述そのものは偽ではない） |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:603-627`（null なら何もしない）、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 86/86 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…`${FCITX_INSTALL_PKGDATADIR}/sekka/` へ 0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`。E2E の cmake-build 生成物 `cmake-build0/master-dict.db`・インストール先 `cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:59`・`:69`（`kLegacyDefaultDictionaryPath`）。公開の 0.1.0（`pub/fcitx5-sekka` の `e20bfa6`）の `src/sekkaconfig.h:24` が既定値。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`…）/ 変換キー `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-52`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43` 通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される。空に戻すと探索に切り替わる" | feature | verified | `e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3`（SPDX） |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…that second uppercase letter is treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-29`。`e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過 |
| "Ctrl-J means three different things depending on the state" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`e2e/test_key_operations.py:93`、`e2e/test_candidate_ui.py:33` 通過 |
| The table of keys during reselection ("Ctrl-J, Ctrl-N next candidate / Ctrl-P previous candidate / Enter, Ctrl-M settle on the selected candidate and close the candidate window (the commit is still deferred until the next key) / Esc, Ctrl-G cancel / BackSpace close the candidate window, revert to the original romaji and delete its last character / Ctrl-A, Ctrl-U, Ctrl-I, Ctrl-K, Ctrl-L, Ctrl-E switch to the kanji, hiragana, katakana, katakana, half-width alphabet or full-width alphabet candidate / Ctrl-R start word registration") | feature | verified | `fcitx5-sekka/README.en.md:38-48`。`libsekka/src/capi.rs:133-209`、`e2e/test_key_operations.py:93`・`:116`・`:149`・`:193`・`:235`、`e2e/test_backspace_after_conversion.py:95`、`e2e/test_word_registration.py:377` 通過 |
| "Any key not in the table commits the selected candidate first and is then handled. Space and `q` are not special keys either…(`Kanji` Ctrl-J Ctrl-J Space → \"漢字 \")…`q` commits the selected candidate and becomes the romaji of the next input (unlike upstream Sekka, where Space is the next candidate and `q` cancels)" | feature | verified | `fcitx5-sekka/README.en.md:50-54`。`libsekka/src/capi.rs:128-132`・`:459-470`、`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:259`、`e2e/test_realtime_guide.py:586` 通過 |
| "A candidate can also be committed by clicking it" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22` |
| "Numeric selection by digit keys…is not implemented (so no numeric labels are shown)" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "Right after Ctrl-J places the first candidate (the candidate window is closed), Ctrl-U switches the display to the hiragana candidate and Ctrl-I or Ctrl-K to the katakana candidate, without opening the candidate window (`Kanji` Ctrl-J Ctrl-K → カンジ). Nothing is committed…(generated hiragana and katakana are not learned). If the reading has no candidate of that kind, nothing changes. Pressing Ctrl-J next starts reselection with the switched candidate selected. The other Ctrl + letter keys at this point…commit the displayed word and then pass the key to the application." | feature | verified | `fcitx5-sekka/README.en.md:58-65`。`libsekka/src/capi.rs:340-354`、`libsekka/src/context.rs:1450-1460`・`:1491`、`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "The commit is deferred until the next key that is not the trigger" | feature | verified | `e2e/test_key_operations.py:327`・`:373`・`:401` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)"（版表記） | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）`:340-341` は うぃ／うぇ |
| "Typing `/` in the middle of romaji commits the romaji typed so far…(`Linux/Nihongo` + Ctrl-J → Linux日本語)…(`and/or` + space → and/or)" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`e2e/test_affix_input.py:403` 通過 |
| "Prefixes and suffixes are typed with `>`, as in SKK. Typing `chou>` and pressing Ctrl-J shows the candidates for the prefix reading ちょう> (the first candidate is 超)…typing `>teki` commits 日本 at the `>`…the first candidate is 的, giving 日本的" | feature | verified | `fcitx5-sekka/README.en.md:83-89`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Pressing Ctrl-J again cycles through the prefix or suffix candidates. Without Ctrl-J, a `>` is committed as a character…(`a>b` + space → a>b). The full-width ＞ is not treated as the marker. Suffixes with okurigana and registering prefixes or suffixes with Ctrl-R are not supported." | feature | verified | `fcitx5-sekka/README.en.md:89-92`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "For 30 seconds after Ctrl-J…the first candidate…is shown on the top line of the input panel in the form `[日本語]`" | feature | verified | `fcitx5-sekka/README.en.md:94-`。`libsekka/src/context.rs:361`、`e2e/test_realtime_guide.py:190`・`:639`・`:678` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…no limit on the depth…Ctrl-R does nothing for a conversion with okurigana" | feature | verified | `fcitx5-sekka/README.en.md:102-111`。`e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "While building the word to register, Ctrl-U, Ctrl-I and Ctrl-K right after Ctrl-J work the same way (only in the innermost step when registrations are nested), and the switched word goes in at the word's cursor with the next key." | feature | verified | `fcitx5-sekka/README.en.md:111-113`。`libsekka/src/capi.rs:518-523`、`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "Inside the word being registered, ← and → move the cursor one character at a time, and Home and End move it to the start and the end (the same keys on the keypad work too)…While romaji is half-typed, or while a conversion is displayed or being reselected, these cursor keys first commit at the cursor what typing the next character would commit (during reselection, the selected candidate), and then move…pressing ← right after converting 語 commits 語 and moves the cursor before it, so converting 日本 next gives 日本語. Outside registration these keys go to the application as before." | feature | verified | `fcitx5-sekka/README.en.md:115-123`。`libsekka/src/capi.rs:535-544`・`:657-680`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…Alt combined with Ctrl or Super are forwarded" | feature | verified | `fcitx5-sekka/README.en.md:125-`。`e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1`。`:29` の下限は `sekka>=0.7.1`（README は下限の版を書いていないが、記述そのものは偽ではない） |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:603-627`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 86/86 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`、E2E の cmake-build 生成物 `cmake-build0/master-dict.db`・インストール先 `cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:59`、`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）`src/sekkaconfig.h:24`、`e2e/test_dictionary_search.py:294` 通過 |
| "Dictionary path empty / User dictionary path empty / Conversion key `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-52`、`e2e/test_config_trigger_key.py:43` 通過 |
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

<!-- この監査ではまだ裁定の聞き取りをしていない。前回の監査（M008 inspect、Audited HEAD 75a8edc）の
     User rulings の行と planned の値をそのまま写した。Queue #3（README に選び直しのキーを一覧で書く、
     fix-doc）は M008 T001（`ef5ec33`）で README に入り、今回の監査で verified になったので Remediation queue
     からは外れた（行と planned の値は引き継いだまま。T001 との対応は define で orchestrator が記録する）。
     Queue #1・#2・#4 の項目は下の Remediation queue でも同じ番号を保っている。 -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | accept-drift | 「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」（2026-11-28） — R1 recommended: M004〜M006 の accept-drift を引き継ぐ（測る手段を足さない） | n/a (accept-drift) |
| 2 | accept-drift | 「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」（2026-11-28） — R2 recommended: M004〜M006 の accept-drift を引き継ぐ（M004 で `gh repo view` により記述どおりと確認済み） | n/a (accept-drift) |
| 3 | fix-doc | 「1-7: 全部 recommended」（2026-11-28） — Q5 recommended: 「選び直し中のキー割り当ては本家に準拠する」を実際のキーの一覧（日英）に置き換える | M008 T001 |
| 4 | accept-drift | 「1-7: 全部 recommended」（2026-11-28） — Q7 recommended: 測る手段を足さない（足すなら M009 などで別に扱う） | n/a (accept-drift) |
| 5 | fix-code | 「1-7: 全部 recommended」（2026-11-28） — Q1・Q2 recommended: `capi.rs:525-528` を clippy の提案どおりに直し、手元と CI の Rust を `rust-toolchain.toml` の 1.100.1 にそろえる | T001 |
| 6 | accept-drift | 「1-7: 全部 recommended」（2026-11-28） — Q7 (a) recommended: PR #8 に例外を認めたコメントをユーザーが後から残して記録を補う | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M004〜M008 で accept-drift（測る手段を足さない）と裁定済み（Queue #1）。同じ裁定を引き継ぐか、`cargo bench` か合否付きのテストを足すかを確認する |
| 2 | PUBLISHING.md | "`sekka-workspace`、private" / 公開2リポジトリは "public" | unverifiable | NEEDS-USER | M004〜M008 で accept-drift（M004 で orchestrator が `gh repo view` で記述どおりと確認）と裁定済み（Queue #2）。同じ裁定を引き継ぐかを確認する |
| 4 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M008 で accept-drift（測る手段を足さない、足すなら M009 などで別に扱う）と裁定済み（Queue #4）。同じ裁定を引き継ぐか、M009 で fcitx5-sekka 側の区間を計る計測を足すかを決める |
| 5 | .specify/memory/constitution.md | "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | stale | fix-code | `libsekka/src/capi.rs:525-528` を `clippy::needless_bool` に当たらない形（例: `!(keysym == 0xFF08 \|\| is_printable_ascii(keysym))` を返す）に直し、CI の stable で clippy を通す。あわせて CI（`.github/workflows/ci.yml:18`、公開ミラーの `libsekka/.github/workflows/ci.yml`・`fcitx5-sekka` の CI も）の `dtolnay/rust-toolchain@stable` を固定の版にし、dev shell（`flake.lock` の fenix nightly 1.96 2026-03-14）と CI の clippy の差をなくすか、差がある前提を文書に書く（M009 の予定の範囲） |
| 6 | .specify/memory/constitution.md | "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | stale | NEEDS-USER | PR #8 は libsekka (Rust) の失敗のまま、承認の記録なしで merge された（master にブランチ保護なし）。憲章の「違反の処理」（マージ後に発見された違反は現在の開発サイクル内で解決）に従い M009 で #5 を直すのに加え、PR #8 への例外の記録を後から残すか、ship・integrate の前に CI の結果を確かめる手順（または private のままではブランチ保護が使えない事情）をどこに書くかを決める |
