# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M015 の点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar の `nix develop --command …` でのみ実行した。
     brief の指定どおり、前回の監査も changed set も無い扱いなので、引き継いだ行（`unchanged: `）は無く、
     すべての主張を確かめ直した。直近の出荷は M014（fuzzy-completion-ranking、`.project/archive/014-fuzzy-completion-ranking/`、
     PR #14 の merge `9f597a2`）で、950fadf..9f597a2 で `.project/` 以外に変わったのは 7 ファイル（`libsekka/src/context.rs`
     の tier1（SymSpell の段）のキーの並べ方と単体テスト、`e2e/test_fuzzy_reselect_order.py`・`e2e/make_fuzzy_reselect_baseline.py`・
     `e2e/fixtures/fuzzy-reselect-baseline.json` の新設、`e2e/test_fuzzy_search.py`、両 README の日英）。版は 0.10.0 のまま。
     監査対象の文書で変わったのは `fcitx5-sekka/README.md`（2行追加、`:38-39`）・`fcitx5-sekka/README.en.md`（3行追加、`:41-44`）だけ
     （前回の #13・#14 の fix-doc、M014 T002 の `c9c16f4`）。そのため両 README の `:37`（英語版 `:41`）より後の行番号は前回の監査から
     日本語版で +2、英語版で +3 ずれている。`libsekka/src/context.rs` は `:25` に1行足したので `:2269` までの行番号は +1。
     brief は読み取りのみの `gh` を許したので、CI と可視性の主張を GitHub から読んで確かめた。push・tag・fetch・
     リモートへの書き込みはしていない。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-30
Audited HEAD: 9f597a2eec51f4e2e9293ee3e7edf98549cc0913
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 207 |
| stale | 2 |
| aspirational | 0 |
| unverifiable | 2 |
| descriptive docs (no testable claims) | 446 |

Worst drift: `libsekka/README.md:140`（英語版 `README.en.md:155`）の「上記以外のファイルも変換の**挙動**は本家に準拠させている」は、M014 で `libsekka/src/context.rs:2272-2311` の tier1（SymSpell の段）のキーの並べ方を「本家から外れる」（コードのコメント `This departs from upstream sekka`）並べ方（距離 → 送りありを後ろ → 読みの末尾に1かな足したキーを先 → Hepburn ローマ字の編集距離 → 長さの差 → かなキー）に変えたことで、候補の並びという利用者に見える挙動について事実でなくなった（`e2e/test_fuzzy_search.py` の `Henka` で 変換 の位置（0始まり）が 3、本家準拠の並びの M013 では 262）。ほかに、前回 stale だった #13・#14（候補ウィンドウを開いたときに選んでいる候補の例外）は M014 T002 で直り verified になった。憲章 IV の 5ms・1ms は区間を合否で測るテストが無い（M011 で accept-drift の裁定済み）。

実行した検証（いずれも sidecar、Audited HEAD）:

- M014 の Project verify の連鎖（`.project/archive/014-fuzzy-completion-ranking/plan/PLAN.md:5`。basetemp は `/tmp/inspect-docs-m015-e2e` へ替え、E2E は `-s` を付け、`cargo build --release --offline` を足した）: `nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 60 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → 警告なし。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`（`sekka>=0.10.0` を満たした）→ `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 120。`(cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/inspect-docs-m015-e2e)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 364 passed in 520.68s（xfail 0。M014 の `e2e/test_fuzzy_reselect_order.py` を含む）。全体 `EXIT=0`（ログは sidecar の外の scratchpad）。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,620kB − 21,380kB = 40,240kB（40.2MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 起動時間差 0.036ms（なし 8.637ms・あり 8.673ms の中央値）、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.510ms・最大 0.758ms、`test_full_dict_latency.py` → 中央値 0.681ms（Nihongo、最大 0.882ms）・2.248ms（Kanji、最大 2.518ms）、起動後初回 0.857ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 2.948ms（Kanji）。`[fulldict_db] 生成: 0.37秒 / 36597042バイト`。`test_fuzzy_reselect_order.py` → Henka 変換 位置 3・Jika 時間 19・Shinbu 新聞 2・Setsume 説明 0・Benkyo 勉強 0（950fadf では 262・629・340・72・34）、候補数は基準線と同じ（270・660・363・95・40）。
- `python3 -B tools/commitlint.py 950fadf..b999218`（M014 の範囲）→ `9 commit subject(s) checked, all accepted`、exit 0。
- GitHub の読み取り（`gh`、読み取りのみ）: `gh pr view 14 --repo YuSabo90002/sekka-workspace --json state,mergedAt,mergeCommit,baseRefName,headRefName,statusCheckRollup` → `MERGED` 2026-11-30T12:58:30Z、merge commit `9f597a2`、`gsd-path/M014` → `master`、checks 5 件すべて SUCCESS（`Commit Message Lint` 12:39:29Z、`tools tests (mirror.sh, commitlint)` 12:39:34Z、`libsekka (Rust)` 12:41:12Z、`fcitx5-sekka (C++)` 12:43:20Z、`e2e (isolated fcitx5)` 12:51:45Z。すべて merge より前）。`gh repo view YuSabo90002/<name> --json visibility` → `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`。`gh api …/git/ref/tags/v0.10.0` → libsekka `e2f1545`・fcitx5-sekka `f1bafff`、両 master の先頭（`gh api …/commits/master`）も同じ、origin の `refs/tags/mirror/*` → `950fadf`、公開2リポジトリの最新 CI（`gh run list -L 1`）は success（headSha `e2f1545`・`f1bafff`）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。
- 公開ミラーの状態: 0.10.0 は公開済み、M014 は未公開（brief のとおり）。`pub/libsekka` → `e2f1545`、`pub/fcitx5-sekka` → `f1bafff`、`mirror/*` → `950fadf`（M013 の merge）。`git diff --quiet 950fadf:libsekka pub/libsekka`・`950fadf:fcitx5-sekka pub/fcitx5-sekka` → 差なし。`git log --format='%h %s' mirror/libsekka..9f597a2 -- libsekka` → `55e8d8d T001: …`（1行）、`mirror/fcitx5-sekka..9f597a2 -- fcitx5-sekka` → `c9c16f4 T002: …`（1行）が未公開。版は `libsekka/Cargo.toml:3`・`fcitx5-sekka/CMakeLists.txt:2`・`:28`・`:29` がすべて 0.10.0（M014 で変わっていない）。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（sidecar の `ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3`（`version = "0.10.0"`）、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`・`hint.rs`、`libsekka/src/dictionary/` が実在。cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 120/120 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 364 passed in 520.68s（xfail 0。M014 で `test_fuzzy_search.py` の Henka の strict xfail を外した）（M014 の `e2e/test_fuzzy_reselect_order.py` を含む） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 60 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`・`.project/LESSONS.md`、`.project/archive/001〜014`（`ls .project/archive` → 14 件、最新は `014-fuzzy-completion-ranking`）が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25 00:50:29 +0900` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた（`Checking for module 'sekka>=0.10.0'`） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1 (20ddd0171 2026-11-25)）で実行: build Finished、cinstall 成功、test 全通過（lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed）、clippy 警告なし、fmt exit 0。PR #14 の `libsekka (Rust)` は SUCCESS（`gh pr view 14 --json statusCheckRollup`） |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 120 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行（`-s`・`-p no:cacheprovider`・`--basetemp=/tmp/inspect-docs-m015-e2e`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 364 passed in 520.68s（xfail 0。M014 で `test_fuzzy_search.py` の Henka の strict xfail を外した） |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（M015 inspect 中、`ls .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/014-fuzzy-completion-ranking/plan/PLAN.md:5` に Project verify があり、同じ連鎖を実行して全段 exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`:100`（servicedir を書かない）、`:44`・`:127`・`:855`（XDG_CONFIG_HOME・HOME）、`:80`・`:138-139`・`:846`（DISPLAY 系を unset）。M014（`950fadf..9f597a2`）で `e2e/conftest.py` は変わっていない（`git diff --stat 950fadf 9f597a2 -- e2e/conftest.py` → 空）。M014 の `e2e/test_fuzzy_reselect_order.py` も同じハーネスの fixture を使う |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py 950fadf..b999218` → `9 commit subject(s) checked, all accepted`、exit 0。PR #14 の `Commit Message Lint` は SUCCESS |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 60 passed。0.10.0 の公開の件名は英語（`pub/libsekka` の `e2f1545`、`pub/fcitx5-sekka` の `f1bafff`）。M014 の2コミット（`55e8d8d`・`c9c16f4`）は日本語の件名で未公開（公開するなら `--messages` が要る） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜014`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | sidecar の `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:2104`（`mod tests {`。M014 で capi.rs は変わっていない） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:`。M014 の `context.rs` の変更に `unsafe` は無い |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:914`（直前 `:907-913` に理由）、`:2376`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar（rustc 1.100.1 (20ddd0171 2026-11-25)）で `cargo clippy --offline --all-targets -- -D warnings` → 警告なし。PR #14 の `libsekka (Rust)` は SUCCESS |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も PR #14 で SUCCESS |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:2104` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/selection_keys_test.cpp`・`hint_key_test.cpp`・`basic_test.cpp` ほか、ctest 120/120 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33`・`e2e/test_candidate_paging.py`・M014 の `e2e/test_fuzzy_reselect_order.py`（候補ウィンドウの候補列から順位と多重集合を読む）等が通過（364 passed in 520.68s（xfail 0。M014 で `test_fuzzy_search.py` の Henka の strict xfail を外した））、CI は `.github/workflows/ci.yml:94-111`（e2e ジョブ）、PR #14 の `e2e (isolated fcitx5)` は SUCCESS |
| "本モジュールは、libsekkaから受け取った変換結果を忠実に表示…候補の並び替えやフィルタリング等…をfcitx5-sekka側で行ってはならない" | feature | verified | M014 の並べ方の変更は libsekka の中だけ（`git diff --stat 950fadf 9f597a2 -- fcitx5-sekka/src` → 空、変わったのは `libsekka/src/context.rs:2272-2311`）。fcitx5-sekka は libsekka の選択に従う: `fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:47`・`:172` 以降。候補の順を変える処理は無い。`fcitx5-sekka/test/selection_keys_test.cpp:111`・`:145` 通過 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.h`（`label()`・`layoutHint()` は fcitx5 の CandidateList の override、`:69`・`:73`）。`e2e/test_candidate_ui.py:33`・`:81`（ラベル）・`:110`（レイアウトヒント）通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:663-692`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:40`（`FCITX_CONFIGURATION(`）。`SelectionKeys`・`CandidateLayout`（`:85-95`、`FCITX_CONFIG_ENUM_NAME` `:27`・`FCITX_CONFIG_ENUM_NAME_WITH_I18N` `:37`）も同じ枠組み |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:67-69`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`:140` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:41-52`・`README.en.md:46-57`（選び直しのキーの表。ラベルのキーとページ送りを含む）、`README.md:54-67`・`README.en.md:59-76`（表に無いキー・ラベルのキーの範囲）、Ctrl-J 直後の Ctrl-U・I・K `README.md:68-74`・`README.en.md:78-85`、SandS と sticky shift `README.md:129-159`・`README.en.md:155-188`、ヒントのキー `README.md:161-192`・`README.en.md:190-229`。表は実装 `libsekka/src/capi.rs:148-245`（`handle_selecting_key`）と、同じ集合を持つ `is_selecting_table_key`（`:262-284`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）は今回すべての標本で 5ms 未満（Ctrl-J 中央値 0.510〜2.248ms・最大 2.518ms、起動後初回 0.857ms、ガイド有りの1打鍵の往復の最大 2.948ms）（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行）。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無い。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体の値（上の行）からは libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 で accept-drift（同 Queue #10） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過。実測の最大は 2.948ms（ガイド有りの1打鍵の往復、`Kanji`） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,620kB − 21,380kB = 40,240kB（40.2MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.036ms（なし 8.637ms・あり 8.673ms の中央値）。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 33 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:767`）・`SekkaDictionaryFfi`（`:800`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:3`（`version = "0.10.0"`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`）を cmake が満たした |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 33 個に対し `catch_unwind` 36 箇所（`grep -c`）。M014 で capi.rs は変わっていない |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `9f597a2` は「Merge pull request #14 from YuSabo90002/gsd-path/M014」。`gh pr view 14` → `MERGED`、base `master`、head `gsd-path/M014`、merge commit `9f597a2` |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | verified | `gh pr view 14 --repo YuSabo90002/sekka-workspace --json statusCheckRollup,mergedAt` → 5 件すべて SUCCESS（最後の完了は `e2e (isolated fcitx5)` 12:51:45Z）、mergedAt 2026-11-30T12:58:30Z（すべて merge より前）。Queue #11 は M012 で accept-drift だが、今回も brief が読み取りのみの `gh` を許したので確かめられた |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:18-29`（Rust の4ゲート）、`:30-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:94-111`（e2e）。M014 で `.github/` は変わっていない（`git diff --stat 950fadf 9f597a2 -- .github` → 空）。同じゲートを sidecar で実行して全通過（release build・fmt・clippy・test・ctest・E2E・commitlint） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | 公開サブツリーの英語文書は `libsekka/README.en.md`・`fcitx5-sekka/README.en.md` だけで、どちらも日本語版 `README.md` と並ぶ。M014 で足したコードのコメント（`libsekka/src/context.rs:2272-2297` の tier-1 key order の説明、`:4219-` のテストの doc コメント）は英語 |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 7/7・fcitx5-sekka 10/10）、コードフェンス行（8/8・6/6）、表の行（`^\|`: 9/9・39/39）、箇条書きの行（13/13・20/20）が一致。M014 の差分も日英で同じ箇所・同じ内容（`README.md:38-39`・`README.en.md:41-44` の例外の文、同じコミット `c9c16f4`） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | verified | `PUBLISHING.md:3`・`:8-9`。`gh repo view YuSabo90002/<name> --json visibility` → `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`（Queue #12 は M012 で accept-drift だが、今回も読み取りのみの `gh` で確かめられた） |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git diff --quiet 950fadf:libsekka pub/libsekka`・`950fadf:fcitx5-sekka pub/fcitx5-sekka` → 差なしで、公開ツリーはサブディレクトリの中身だけ（`e2e`・`.project`・`.planning`・`flake.nix` を含まない） |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | `git show --name-only b999218 98d3149 996867e f4ba31b b921116 03de506 a71d1d6`（ship 1件、build 5件、plan 1件）は `.project/` だけ（`.project/` 以外のパスの行 → 0）。`.project/` 以外の 7 ファイルは `T001` の `55e8d8d`・`T002` の `c9c16f4` のもの |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `pub/libsekka` → `e2f1545`、`pub/fcitx5-sekka` → `f1bafff`。公開リポジトリの先頭（`gh api repos/YuSabo90002/libsekka/commits/master`・`…/fcitx5-sekka/commits/master`）も `e2f15452…`・`f1baffff…` で一致。`git rev-list --max-parents=0 pub/libsekka pub/fcitx5-sekka` → `ae9257e`・`e20bfa6` |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | `git rev-parse --short mirror/libsekka`・`mirror/fcitx5-sekka` → どちらも `950fadf`（M013 の merge。公開中の 0.10.0 の元）。origin の `refs/tags/mirror/*` も `950fadf6…`（`gh api repos/YuSabo90002/sekka-workspace/git/matching-refs/tags/mirror`）。M014 は未公開なので HEAD（`9f597a2`）より後ろにあるのが正しい |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 60 passed（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過 |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`（`--push` のときだけ push、それ以外は `not pushed`） |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `repository: YuSabo90002/libsekka`、`ref: v${{ steps.sekka.outputs.version }}`）。公開 `fcitx5-sekka` の `f1bafff` の CI は success（`gh run list --repo YuSabo90002/fcitx5-sekka -L 1`） |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.10.0`）、`fcitx5-sekka/bin/sekka_version.sh:5` がその行を読む。`:29` の `sekka>=0.10.0`、`libsekka/Cargo.toml:3` の `0.10.0` と一致。公開 `libsekka` の `v0.10.0` タグは `e2f1545`（`gh api repos/YuSabo90002/libsekka/git/ref/tags/v0.10.0`） |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | 実行 → `mirror/libsekka..9f597a2 -- libsekka` は `55e8d8d`（M014 T001）の1行、`mirror/fcitx5-sekka..9f597a2 -- fcitx5-sekka` は `c9c16f4`（M014 T002）の1行。M014 が未公開であることと一致し、コマンドは期待どおりに働く |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v0.*'` → `v0.1.0`〜`v0.6.0` だけで、公開版の `v0.7.0`〜`v0.10.0` はローカルに無い。公開側には `v0.10.0` が両リポジトリにある（`e2f1545`・`f1bafff`）。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が…版タグ（例: `v0.7.0`）をローカルに作り直すため）" | config | verified | `PUBLISHING.md:88`。`git tag -l 'v0.*'` に `v0.7`〜`v0.10` は無い（作り直されていない）。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:76-86`。0.10.0 の公開の跡はこの順と合う: `pub/libsekka` の `e2f1545` の committer date 2026-11-29T16:45:04+09:00、`pub/fcitx5-sekka` の `f1bafff` が 16:45:06（libsekka が先）、公開側の `v0.10.0` タグは両方にあり、origin の `mirror/*` タグは `950fadf` |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL、`gh repo view` で PUBLIC |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造で、本家に準拠する…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/README.md:24-29`。段の構造（完全一致 → JW=1.0 → SymSpell 距離1 → JW≥0.94）は今も本家どおり: `libsekka/src/candidate.rs:60-63`（tier の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs`。M014 が変えたのは SymSpell の段の中のキーの並べ方だけで、段の構造・件数無制限（D-97）は変えていない（並べ方の本家からの逸脱は下の `:140` の行） |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py` 通過（M014 で Henka の strict xfail を外した。`[Henka] 変換 の位置 3、候補 270 件`） |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>`…（超）…`>teki`…（的）…`>` を打った時点で、表示中の語は確定する…（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:47`（`AFFIX_MARKER = '>'`）・`:1912`。`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "`>` を含む読みは完全一致と生成候補…だけで引き、あいまい検索はかけない…送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:2058`（`build_affix_candidates`）、`:2218`・`:2239`・`:2259`・`:2339`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と →…Home と End…（テンキーの同じキーも含む）…BackSpace…Delete…ローマ字の打ちかけや変換中にこれらのキーを押すと、次の字を打ったときと同じもの…をまずカーソルの位置に確定し、それから動く" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:586-595`（`registration_cursor_key`: Left/Right/Home/End/Delete と KP_ 版）、`:710-720`（まず `route_key` で外と同じ確定をしてから動く）。`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` は 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml`（sled 依存）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過（lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、E2E が生成した `/tmp/inspect-docs-m015-e2e/full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった" | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039`（release 0.5.0）は `last_selected: u64` |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`pub/libsekka` の `8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い（`src/dictionary/mod.rs:29`）。`FORMAT_VERSION = 2` は両版で同じ。旧版バイナリは動かしていない |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama`（`grep -n Kiyoka`） |
| "上記以外のファイルも変換の**挙動**は本家に準拠させているが、コードの移植は行っていない" | feature | stale | `libsekka/README.md:140`。「コードの移植は行っていない」は正しいが、「挙動は本家に準拠」は M014 で事実でなくなった: `libsekka/src/context.rs:2272-2311`（M014 T001 `55e8d8d`）の tier1 のキーの並べ方は、コメント自身が「This departs from upstream sekka」と書くとおり、本家（`sekka-jisyo-approximate-search`・`sekka-symspell-search`）の「距離 → 送りあり後 → 長さの差」の間に「読みの末尾に1かな足したキーを先」と「Hepburn ローマ字の編集距離」を挟んだ。利用者に見える結果: `e2e/test_fuzzy_search.py` の `Henka` で 変換 は 4 番目（0始まりの位置 3、`[Henka] 変換 の位置 3、候補 270 件`）（本家準拠の並びの M013 では位置 262（0始まり）、`.project/archive/014-fuzzy-completion-ranking/intent/INTENT.md:25`）。選び直しのキーも本家と意図して違う（`libsekka/src/capi.rs:131-135`、M008 のスペースと `q`、「This differs from upstream Sekka on purpose」）。M014 の INTENT `:31` は「v1.2 以降は本家準拠でなく良い方を選ぶ方針」と記す |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The fcitx5 addon lives in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.en.md:7-8`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages, following upstream…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/README.en.md:27-32`。段の構造は本家どおり: `libsekka/src/candidate.rs:60-63`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs`。M014 が変えたのは SymSpell の段の中の並べ方だけ（下の `:155` の行） |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py` 通過 |
| "Prefixes and suffixes are looked up under readings marked with `>`…`chou>`…(超)…`>teki`…(的)…Typing the `>` commits the word that is displayed…(`a>b` → a>b)" | feature | verified | `libsekka/README.en.md:37-43`。`libsekka/src/context.rs:47`・`:1912`、`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "Readings containing `>` are looked up by exact match and the generated candidates…without fuzzy search…Suffixes with okurigana are not supported." | feature | verified | `libsekka/README.en.md:43-46`。`libsekka/src/context.rs:2058`・`:2218`・`:2239`・`:2259`・`:2339`、`e2e/test_affix_input.py:452` 通過 |
| "During word registration, the word being registered has a cursor…these keys first commit at the cursor what typing the next character would commit…and then move" | feature | verified | `libsekka/README.en.md:48-54`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、E2E が生成した `master-dict.db` は 36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、E2E が生成した `/tmp/inspect-docs-m015-e2e/full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order" | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/dictionary/mod.rs:29` は `frequency`、`8b37039`（release 0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認: 0.5.0 `last_selected` は `#[serde(default)]`、0.4.0 `frequency` は default なし（`pub/libsekka` の `8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目 |
| "Other files follow upstream's **behaviour** as well, but no code was ported into them." | feature | stale | `libsekka/README.en.md:155`。日本語版 `README.md:140` と同じ: `libsekka/src/context.rs:2272-2311`（M014 T001）の tier1 のキーの並べ方は「This departs from upstream sekka」、`libsekka/src/capi.rs:131-135`「This differs from upstream Sekka on purpose」（M008 の選び直しのスペースと `q`）。`e2e/test_fuzzy_search.py` の `Henka` で 変換 は 4 番目（0始まりの位置 3、`[Henka] 変換 の位置 3、候補 270 件`）（本家準拠の並びでは位置 262（0始まり）） |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29` |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `fcitx5-sekka/README.md:14-19`。`e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／選び直し中は次のページへ進む） | feature | verified | `fcitx5-sekka/README.md:29-33`。`libsekka/src/capi.rs:175-177`（選び直し中の Ctrl-J・Ctrl-N は `next_page`）。`e2e/test_candidate_ui.py:33`、`e2e/test_candidate_paging.py:451`（SC3）、`e2e/test_config_trigger_key.py:140` 通過 |
| "候補ウィンドウの各候補には、候補を選ぶキー（設定の `SelectionKeys`）のラベルが付く。既定は…`a s d f j k l` で、1ページに7件ずつ…数字（`1 2 3 4 5 6 7 8 9 0`）にすると1ページに10件ずつ" | feature | verified | `fcitx5-sekka/README.md:35-37`。`fcitx5-sekka/src/sekkaconfig.h:26-27`（`"asdfjkl"`・`"1234567890"`）・`:89-90`（既定 `HomeRow`）、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`（ページの件数はキーの数）・`:68-72`（ラベル `a. ` など）、`libsekka/src/context.rs:511-513`（`page_size`）。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`（SC2 既定）・`:390`（SC2 数字で10件）通過 |
| "候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる。ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは（後述）、替えた候補を選び、その候補のあるページを開く" | feature | verified | `fcitx5-sekka/README.md:37-39`（前回 stale の #13。M014 T002 `c9c16f4` で例外を足した）。普通の Ctrl-J Ctrl-J は先頭（`e2e/test_candidate_paging.py:266` の `page.cursor == 0`）。例外は実装どおり: `libsekka/src/context.rs:1810-1822`（`begin_reselect` は `last.index` を選ぶ）、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`（選んでいる候補のページを出す）、`e2e/test_staged_kana_switch.py:207`（`Kanji` C-j C-k C-j で「カンジ」を選んで開く）通過。同じ README の `:72-73`（「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」）と食い違わない |
| 選び直し中のキーの表（ラベルのキー その位置の候補を確定（改行は入らない）/ Ctrl-J・Ctrl-N 次のページの先頭（最後の次は最初）/ Ctrl-P 前のページの先頭（最初の前は最後）/ Enter・Ctrl-M 確定してキーをアプリへ渡す / Esc・Ctrl-G 取消 / BackSpace / Ctrl-A・U・I・K・L・E / Ctrl-R 単語登録） | feature | verified | `fcitx5-sekka/README.md:41-52`。`libsekka/src/capi.rs:148-245`（`handle_selecting_key`: `:160-172` BackSpace、`:175-181` 次・前のページ、`:183-187`・`:221-227` Ctrl-M・Enter は `finalize_staged` と `forward_key = true`、`:188-191`・`:228-231` 取消、`:192-211` 種別の切替、`:212-217` Ctrl-R、`:235-242` ラベルのキー）、`libsekka/src/context.rs:1425-1457`（`next_page`・`prev_page` の折り返し）・`:1466-1479`（`select_by_label`）。`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`（SC1 Enter・Ctrl-M）・`:313`・`:329`（SC2）・`:451`（SC3 端は反対の端）、`e2e/test_key_operations.py:149`・`:183`・`:225`、`e2e/test_backspace_after_conversion.py`、`e2e/test_word_registration.py` 通過 |
| "表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない…（`Kanji` Ctrl-J Ctrl-J スペース → 「漢字 」）…候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/README.md:54-57`。`libsekka/src/capi.rs:504`（`route_key`）、`fcitx5-sekka/src/sekkacandidatelist.cpp:22-25`（`SekkaCandidateWord::select` → `selectAt`）。`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過 |
| "ラベルのキーは修飾キーの無い小文字の英字・数字だけで、大文字（Shift・SandS・sticky shift で大文字になったもの）とラベルに使っていないキー…は表に無いキーとして、選んでいる候補を確定してから入る" | feature | verified | `fcitx5-sekka/README.md:59-62`。`libsekka/src/key_options.rs:65-71`（`is_valid_selection_keys`: 小文字の英字か数字）、`libsekka/src/capi.rs:154-158`（Alt・Super は表の外）・`:174-219`（Ctrl はラベルにならない）・`:248-250`（keysym がラベルの文字と同じときだけ）。`e2e/test_candidate_paging.py:365`（E3 Shift の `A`、E4 `g`・`1`）通過 |
| "最後のページで候補の無い位置のラベルのキーは何もしない。ページが1つしかないときの Ctrl-J・Ctrl-N・Ctrl-P は、そのページの先頭の候補を選ぶ。ページを移っても何も確定しない。ページを移った後の Esc・Ctrl-G も、選び直しを始める前の候補に戻る" | feature | verified | `fcitx5-sekka/README.md:62-64`。`libsekka/src/context.rs:1466-1479`（`target < len` のときだけ確定、どちらでも消費）・`:1425-1457`（1ページなら先頭、確定しない）。`e2e/test_candidate_paging.py:342`（E2）・`:481`（E1）・`:495`（E7 Esc・Ctrl-G）、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "ラベルのキーや Enter で確定した語はすぐアプリへ送られるので、続けて Ctrl-J を押しても選び直しにはならない" | feature | verified | `fcitx5-sekka/README.md:64-65`。`libsekka/src/context.rs:1577-1580`（`finalize_staged` は `confirm` の後に `flush_last_commit`）。`e2e/test_candidate_paging.py:248`（E5 ラベル・Enter）通過 |
| "候補ウィンドウの外（ローマ字の入力中・第1候補の表示中）の英字・数字・Ctrl-N・Ctrl-P・Enter の働きは変わらない（第1候補の表示中の Enter は第1候補を確定して改行する）" | feature | verified | `fcitx5-sekka/README.md:65-66`。`libsekka/src/capi.rs:367`（`dispatch_input`、ラベルの判定は `handle_selecting_key` の中だけ）。`e2e/test_candidate_paging.py:235`（SC1 ローマ字入力中の Enter）・`:411`（N1）、`e2e/test_key_operations.py:315` 通過 |
| "候補は縦（既定）か横に並べられる（設定の `CandidateLayout`）" | config | verified | `fcitx5-sekka/README.md:67`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`（既定 `Vertical`）、`fcitx5-sekka/src/sekka.cpp:319-322`（`CandidateLayoutHint` に写す）、`fcitx5-sekka/src/sekkacandidatelist.cpp:143`（`layoutHint`）。`fcitx5-sekka/test/selection_keys_test.cpp:204`・`:213`、`e2e/test_candidate_ui.py:110`、`e2e/test_candidate_paging.py:533`（SC4）通過 |
| "Ctrl-J で第1候補を置いた直後…Ctrl-U でひらがなの候補に、Ctrl-I・Ctrl-K でカタカナの候補に…（`Kanji` Ctrl-J Ctrl-K → カンジ）…続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる" | feature | verified | `fcitx5-sekka/README.md:68-74`。`libsekka/src/capi.rs:386-392`（`restage_hiragana`・`restage_katakana`）、`libsekka/src/context.rs:1657`・`:1690-1699`。`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "第1候補の確定はトリガー以外の次のキーまで遅延する" | feature | verified | `fcitx5-sekka/README.md:76-77`。`e2e/test_key_operations.py:315`・`:361`・`:389` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）" | status | verified | `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）の `:340-341` は うぃ／うぇ |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `fcitx5-sekka/README.md:83-87`。`e2e/test_slash_separator.py:128`・`:363`・`:398`、`e2e/test_affix_input.py` 通過 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ…「超」…（日本的）" | feature | verified | `fcitx5-sekka/README.md:89-94`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "もう一度 Ctrl-J を押すと、接頭辞・接尾辞の候補の候補ウィンドウが開く…（`a>b` + 空白 → a>b）。全角の「＞」は印にならない。送り仮名付きの接尾辞と、Ctrl-R での接頭辞・接尾辞の登録には対応していない" | feature | verified | `fcitx5-sekka/README.md:94-96`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過、`libsekka/src/context.rs:1912`・`:2058` |
| "Ctrl-J を押してから30秒の間は…`[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `fcitx5-sekka/README.md:98-102`。`libsekka/src/context.rs:386`（`GUIDE_WINDOW` 30秒）、`e2e/test_realtime_guide.py` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `fcitx5-sekka/README.md:104-110`。`e2e/test_word_registration.py:193`・`:309`・`:534`・`:728` 通過 |
| "登録する単語を組み立てる段でも、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は同じに働き（入れ子ではいちばん内側の段だけ）…" | feature | verified | `fcitx5-sekka/README.md:110-112`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "単語を組み立てる段の候補ウィンドウでもラベルのキーが使え、選んだ候補が単語のカーソルの位置に入る。この候補ウィンドウの Enter は、これまでどおり選んでいる候補を単語に入れて登録を終える" | feature | verified | `fcitx5-sekka/README.md:112-114`。`libsekka/src/capi.rs:657-665`（`handle_registration_key` の1. Enter は `finish_registration`）、`libsekka/src/context.rs:495-503`（選ぶキーは登録の段にも渡る）。`e2e/test_candidate_paging.py:266`（SC1・E6）通過 |
| "登録する単語の中では、← と → でカーソルを1文字ずつ、Home と End で…（テンキーの同じキーも使える）…まずカーソルの位置に確定し、それから動く…「日本語」になる。登録していないときのこれらのキーは、これまでどおりアプリへ渡る" | feature | verified | `fcitx5-sekka/README.md:116-122`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `fcitx5-sekka/README.md:124-127`。`e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "SandS…スペースを押している間はスペースが Shift になる…スペースだけを押して離す → スペースが1つ入る（押しっぱなしでも1つ）" | feature | verified | `fcitx5-sekka/README.md:129-141`。`libsekka/src/key_options.rs`（押しで保留、オートリピートは捨てる、使わずに離せば `SpaceTap`）、`fcitx5-sekka/src/sekka.cpp`（離しも libsekka へ渡す）。`e2e/test_sands_sticky.py:131`（SC1）・`:156`（SC2）通過 |
| "Shift を掛けるのは英字 a〜z だけで、数字・記号には掛けない。押している時間（タイムアウト）は見ない" | feature | verified | `fcitx5-sekka/README.md:132-133`。`libsekka/src/key_options.rs`（`keysym_is_lower_letter` のときだけ大文字、`grep -n 'Instant\|Duration'` → 0 件）。`e2e/test_sands_sticky.py:318`（E1）・`:369`（E2）通過 |
| "Sekka の機能なので、IM を無効にすれば（ゲームなど）どちらも効かなくなる" | feature | verified | 状態は libsekka の文脈の `keys: KeyState`（`libsekka/src/capi.rs:774`）にあり、届くのは `SekkaEngine::keyEvent`（`fcitx5-sekka/src/sekka.cpp`）経由だけ。fcitx5 は有効な IM のエンジンにしかキーを渡さない（静的確認、IM を切り替える E2E は無い） |
| "スペースを押している間に英字以外…を打つと…Shift なしでいつもどおり働き…本物の Shift・Ctrl・Alt・Super と一緒に押したスペースは SandS にならない" | feature | verified | `fcitx5-sekka/README.md:142-146`。`fcitx5-sekka/src/sekka.cpp:862`（`applyKeyOptions`、変換キーにスペースがあるかを渡す）。`e2e/test_sands_sticky.py:318`（E1）・`:419`（E4）・`:487`（E7）通過 |
| "sticky shift…設定したキーの次の英字1文字が大文字になる…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → `;` が1つ入る" | feature | verified | `fcitx5-sekka/README.md:148-154`。`libsekka/src/key_options.rs:40-42`（`is_valid_sticky_keysym`）。`e2e/test_sands_sticky.py:203`（SC3）・`:303`（E13）通過 |
| "`;` を押して次を打つ前は、プリエディットに `;` が仮に出る…`;` の次の BackSpace は sticky を取り消すだけ…フォーカスが移ると…`;` は確定せずに消える" | feature | verified | `fcitx5-sekka/README.md:155-159`。`e2e/test_sands_sticky.py:508`（E8）・`:522`（E9）・`:539`（E10）・`:568`（E11）・`:583`（E12）通過 |
| "SKK のヒント変換（ddskk の skk-hint）と同じく…ヒントのキー（設定の `HintKey`、既定は `;`）と別の読みを打って Ctrl-J を押す"（`Kandou;aida` + Ctrl-J → 間道、`Wa;heiwa` + Ctrl-J → 和） | feature | verified | `fcitx5-sekka/README.md:163-170`。`libsekka/src/context.rs:1840-1868`（`build_conversion`: `split_hint`→`is_hint_body`→候補の字で絞る）、`libsekka/src/hint.rs:23-61`。`e2e/test_hint_narrowing.py` の SC1 通過 |
| "残る候補…並びは本体だけを変換したとき…の順のまま…大文字と小文字は区別しない…候補ウィンドウは絞り込んだ候補をページに分け、Ctrl-J・Ctrl-N・Ctrl-P とラベルのキーはその中で働き、Esc・Ctrl-G は絞り込んだ第1候補に戻る" | feature | verified | `fcitx5-sekka/README.md:171-176`。`libsekka/src/hint.rs:23-27`・`:42`（`to_ascii_lowercase`）・`:55-61`（順を保ってフィルタ）。`e2e/test_hint_narrowing.py`（E4・E5・E7・E10）・`e2e/test_candidate_paging.py:510`（E8）通過 |
| "0件のとき: 重なる字が無い、ヒントの読みの見出しが辞書に無い、ヒントが空（`Kandou;`）、ヒントのローマ字が打ちかけ（`Kandou;aid`）、ヒントにもう1つ区切りがある（`Kandou;ai;da`）のどれでも、本体だけを変換したとき…と同じ候補になる" | feature | verified | `fcitx5-sekka/README.md:177-179`。`libsekka/src/context.rs:1840-1871`（0件なら本体の候補そのもの）。`e2e/test_hint_narrowing.py`（SC2・E3）通過 |
| "働く範囲: 先頭が大文字で送り仮名が無く、本体の読みにかなが1文字以上あるときだけ働く…結果は `HintKey` を空にしたときと同じ" | feature | verified | `fcitx5-sekka/README.md:180-183`。`libsekka/src/hint.rs:34-38`（`is_hint_body`、単体テスト `:90-99`）。`e2e/test_hint_narrowing.py`（SC3）通過 |
| "表示と読み: 打っている途中のプリエディットには打ったとおり（`Kandou;aida`）が出る…ガイドには…（`[間道]`）…学習…単語登録の読み…Ctrl-U・Ctrl-I・Ctrl-K は本体の読み（かんどう）だけを使い…Ctrl-L…は `Kandou;aida` を出し、BackSpace はローマ字 `Kandou;aid` に戻す" | feature | verified | `fcitx5-sekka/README.md:184-188`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "設定の `HintKey`: 既定は `semicolon`（`;`）。印字できる記号だけを受け付け、英字・数字・空白・`-`…`/`…`>`…は選べない…`StickyShiftKey` と同じキーにしたときは sticky shift を優先し、絞り込みは働かない" | config | verified | `fcitx5-sekka/README.md:189-192`。`fcitx5-sekka/src/sekkaconfig.h:83-84`（既定 `fcitx::Key("semicolon")`）、`libsekka/src/key_options.rs:49-51`（`is_valid_hint_keysym`）、`libsekka/src/capi.rs:950`（`sekka_context_set_hint_key`）。`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py`（SC5・E12・E13・E14）通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/README.md:196`。`fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:663-692`（`notifications()` が null なら何もしない）、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`。E2E の `/tmp/inspect-docs-m015-e2e/cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/README.md:231`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/README.md:234`。`fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/README.md:237-251`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/README.md:252-253`。`fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/README.md:254-255`。`fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/README.md:256-259`。`fcitx5-sekka/src/sekkaconfig.h:102`（`kLegacyDefaultDictionaryPath`）・`:124-130`。`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）の `src/sekkaconfig.h:24` が既定値。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空 / 変換キー `Control+j` / SandS OFF / sticky shift のキー 空 / ヒントのキー `semicolon` / 候補を選ぶキー（`SelectionKeys`）`asdfjkl`（1ページ7件）、`1234567890`（1ページ10件）も選べる / 候補の並び（`CandidateLayout`）`Vertical`、`Horizontal` も選べる" | config | verified | `fcitx5-sekka/README.md:265-274`。`fcitx5-sekka/src/sekkaconfig.h:40-96`（`:69` `Control+j`・`:72` `false`・`:77` `fcitx::Key()`・`:84` `semicolon`・`:27`・`:90` `asdfjkl`／`1234567890` 既定 `HomeRow`・`:37`・`:95` `Vertical`／`Horizontal` 既定 `Vertical`）。`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:533`（SC4）通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される…SandS と sticky shift のキー、ヒントのキーの変更も、再起動せずにすぐ効く。候補を選ぶキーと候補の並びの変更は、再起動せずに次に開く候補ウィンドウから効く" | feature | verified | `fcitx5-sekka/README.md:276-278`。`fcitx5-sekka/src/sekka.cpp:540-549`（`reloadConfig` で各文脈に `applyKeyOptions`）・`:314-330`（候補ウィンドウを作るたびに選ぶキーと並びを読み直す）。`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`（SC5）・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:548`（SC4・E9）通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.md:282`、`fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3`（SPDX） |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-30`。`e2e/test_uppercase_rescue.py` 通過 |
| "Ctrl-J means three different things depending on the state…during reselection: advance to the next page" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`libsekka/src/capi.rs:175-177`、`e2e/test_candidate_paging.py:451`、`e2e/test_candidate_ui.py:33` 通過 |
| "Each candidate in the candidate window is labeled with a candidate selection key (the `SelectionKeys` setting)…`a s d f j k l`, with 7 candidates per page. With the digits…10 candidates" | feature | verified | `fcitx5-sekka/README.en.md:38-40`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "When the candidate window opens, the first candidate of the first page is selected. The exception is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K right after Ctrl-J placed the first candidate (see below): then the switched candidate is selected and the window opens on the page that holds it." | feature | verified | `fcitx5-sekka/README.en.md:40-44`（前回 stale の #14。M014 T002 `c9c16f4` で例外を足した。日本語版 `README.md:37-39` と同じ内容）。`libsekka/src/context.rs:1810-1822`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_candidate_paging.py:266`（普通は先頭）・`e2e/test_staged_kana_switch.py:207`（C-k の後の C-j は「カンジ」を選んで開く）通過。同じ README の `:82-83` と食い違わない |
| The table of keys during reselection (a label key / Ctrl-J, Ctrl-N next page / Ctrl-P previous page / Enter, Ctrl-M commit and pass the key / Esc, Ctrl-G / BackSpace / Ctrl-A, U, I, K, L, E / Ctrl-R) | feature | verified | `fcitx5-sekka/README.en.md:46-57`。`libsekka/src/capi.rs:148-245`、`libsekka/src/context.rs:1425-1479`、`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`・`:313`・`:329`・`:451`、`e2e/test_key_operations.py:149`・`:183`・`:225` 通過 |
| "Any key not in the table commits the selected candidate first and is then handled. Space and `q` are not special keys either…A candidate can also be committed by clicking it." | feature | verified | `fcitx5-sekka/README.en.md:59-63`。`libsekka/src/capi.rs:504`、`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過 |
| "The label keys are only unmodified lowercase letters and digits. An uppercase letter (made by Shift, SandS or sticky shift) and a key not used as a label…commit the selected candidate first and are then handled." | feature | verified | `fcitx5-sekka/README.en.md:65-68`。`libsekka/src/key_options.rs:65-71`、`libsekka/src/capi.rs:154-158`・`:248-250`、`e2e/test_candidate_paging.py:365`（E3・E4）通過 |
| "On the last page, the label key of a position with no candidate does nothing. With a single page…select the first candidate of that page. Moving between pages commits nothing. Esc and Ctrl-G after moving between pages still go back…" | feature | verified | `fcitx5-sekka/README.en.md:68-71`。`libsekka/src/context.rs:1425-1479`、`e2e/test_candidate_paging.py:342`（E2）・`:481`（E1）・`:495`（E7）、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "A word committed with a label key or Enter is sent to the application at once, so a Ctrl-J right after it does not reselect it." | feature | verified | `fcitx5-sekka/README.en.md:71-73`。`libsekka/src/context.rs:1577-1580`、`e2e/test_candidate_paging.py:248`（E5）通過 |
| "Outside the candidate window…letters, digits, Ctrl-N, Ctrl-P and Enter work as before (Enter on the first candidate commits it and inserts a newline)." | feature | verified | `fcitx5-sekka/README.en.md:73-75`。`e2e/test_candidate_paging.py:235`・`:411`（N1）、`e2e/test_key_operations.py:315` 通過 |
| "The candidates can be laid out vertically (the default) or horizontally (the `CandidateLayout` setting)." | config | verified | `fcitx5-sekka/README.en.md:75-76`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`、`fcitx5-sekka/src/sekka.cpp:319-322`、`fcitx5-sekka/test/selection_keys_test.cpp:204`、`e2e/test_candidate_ui.py:110` 通過 |
| "Right after Ctrl-J places the first candidate…Ctrl-U switches the display to the hiragana candidate and Ctrl-I or Ctrl-K to the katakana candidate…pressing Ctrl-J next starts reselection with the switched candidate selected" | feature | verified | `fcitx5-sekka/README.en.md:78-85`。`libsekka/src/capi.rs:386-392`、`libsekka/src/context.rs:1690-1699`、`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "The commit of the first candidate is deferred until the next key that is not the trigger" | feature | verified | `fcitx5-sekka/README.en.md:87-89`。`e2e/test_key_operations.py:315`・`:361`・`:389` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)" | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）`:340-341` は うぃ／うぇ |
| "Typing `/` in the middle of romaji commits the romaji typed so far…" | feature | verified | `fcitx5-sekka/README.en.md:95-101`。`e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "Prefixes and suffixes are typed with `>`, as in SKK…超…日本的" | feature | verified | `fcitx5-sekka/README.en.md:103-109`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Pressing Ctrl-J once more opens the candidate window for the prefix or suffix candidates…The full-width ＞ is not treated as the marker…not supported." | feature | verified | `fcitx5-sekka/README.en.md:109-113`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "For 30 seconds after Ctrl-J…shown on the top line of the input panel in the form `[日本語]`" | feature | verified | `fcitx5-sekka/README.en.md:115-121`。`libsekka/src/context.rs:386`、`e2e/test_realtime_guide.py` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…no limit on the depth…Ctrl-R does nothing for a conversion with okurigana" | feature | verified | `fcitx5-sekka/README.en.md:123-132`。`e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "While building the word to register, Ctrl-U, Ctrl-I and Ctrl-K right after Ctrl-J work the same way (only in the innermost step…)" | feature | verified | `fcitx5-sekka/README.en.md:132-134`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "The label keys also work in the candidate window while building the word, and the chosen candidate goes in at the word's cursor. Enter in this candidate window, as before, puts the selected candidate in the word and finishes the registration." | feature | verified | `fcitx5-sekka/README.en.md:134-137`。`libsekka/src/capi.rs:657-665`、`libsekka/src/context.rs:495-503`、`e2e/test_candidate_paging.py:266`（SC1・E6）通過 |
| "Inside the word being registered, ← and → move the cursor…Outside registration these keys go to the application as before." | feature | verified | `fcitx5-sekka/README.en.md:139-147`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…Alt combined with Ctrl or Super are forwarded" | feature | verified | `fcitx5-sekka/README.en.md:149-153`。`e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "SandS (the `SandS` option): while Space is held, it acts as Shift…press and release Space alone → one space" | feature | verified | `fcitx5-sekka/README.en.md:155-167`。`e2e/test_sands_sticky.py:131`（SC1）・`:156`（SC2）通過 |
| "Only the letters a-z get Shift; digits and symbols never do. How long a key is held (a timeout) is never looked at." | feature | verified | `fcitx5-sekka/README.en.md:159-160`。`libsekka/src/key_options.rs`（`Instant`・`Duration` の参照なし）、`e2e/test_sands_sticky.py:318`（E1）・`:369`（E2）通過 |
| "They are features of Sekka, so disabling the input method (for a game, say) disables them too." | feature | verified | `fcitx5-sekka/README.en.md:158-159`。状態は `libsekka/src/capi.rs:774` の `keys: KeyState`、届くのは `SekkaEngine::keyEvent` 経由だけ（静的確認） |
| "A key other than a letter…typed while Space is held works as usual without Shift…A Space pressed together with a real Shift, Ctrl, Alt or Super is not SandS." | feature | verified | `fcitx5-sekka/README.en.md:169-173`。`fcitx5-sekka/src/sekka.cpp:862`、`e2e/test_sands_sticky.py:318`（E1）・`:419`（E4）・`:487`（E7）通過 |
| "Sticky shift (the `StickyShiftKey` option): the one letter after the configured key is uppercase…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → one `;`" | feature | verified | `fcitx5-sekka/README.en.md:175-182`。`libsekka/src/key_options.rs:40-42`、`e2e/test_sands_sticky.py:203`（SC3）・`:303`（E13）通過 |
| "After `;`…a provisional `;` is shown in the preedit…BackSpace after `;` only cancels the sticky shift…When the focus moves, the provisional `;` disappears without being committed." | feature | verified | `fcitx5-sekka/README.en.md:183-188`。`e2e/test_sands_sticky.py:508`（E8）・`:522`（E9）・`:539`（E10）・`:568`（E11）・`:583`（E12）通過 |
| "As with SKK's hint conversion (ddskk's skk-hint)…type the hint key (the `HintKey` option, `;` by default) and another reading, then press Ctrl-J"（`Kandou;aida` → 間道、`Wa;heiwa` → 和） | feature | verified | `fcitx5-sekka/README.en.md:190-200`。`libsekka/src/context.rs:1840-1868`、`libsekka/src/hint.rs:23-61`、`e2e/test_hint_narrowing.py`（SC1）通過 |
| "The candidates that stay…keep the order of the body converted alone…not case sensitive…The candidate window splits the narrowed candidates into pages, Ctrl-J, Ctrl-N, Ctrl-P and the label keys work within them, and Esc and Ctrl-G go back to the first narrowed candidate." | feature | verified | `fcitx5-sekka/README.en.md:201-208`。`libsekka/src/hint.rs:23-27`・`:42`・`:55-61`、`e2e/test_hint_narrowing.py`（E4・E5・E7・E10）・`e2e/test_candidate_paging.py:510`（E8）通過 |
| "When none stays…the candidates are the same as for the body converted alone" | feature | verified | `fcitx5-sekka/README.en.md:209-212`。`libsekka/src/context.rs:1840-1871`、`e2e/test_hint_narrowing.py`（SC2・E3）通過 |
| "Where it works: only when the input starts with an uppercase letter, has no okurigana and the reading of the body has at least one kana…the result is the same as with `HintKey` empty." | feature | verified | `fcitx5-sekka/README.en.md:213-217`。`libsekka/src/hint.rs:34-38`・`:90-99`、`e2e/test_hint_narrowing.py`（SC3）通過 |
| "Display and readings: while typing, the preedit shows what was typed…the guide shows the first narrowed candidate (`[間道]`)…Ctrl-L…gives `Kandou;aida`, and BackSpace goes back to the romaji `Kandou;aid`." | feature | verified | `fcitx5-sekka/README.en.md:218-223`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "The `HintKey` option: `semicolon` (`;`) by default. Only a printable symbol is accepted…When it is the same key as `StickyShiftKey`, sticky shift comes first and narrowing does not work" | config | verified | `fcitx5-sekka/README.en.md:224-229`。`fcitx5-sekka/src/sekkaconfig.h:83-84`、`libsekka/src/key_options.rs:49-51`、`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py`（SC5・E12・E13・E14）通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/README.en.md:233`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`、E2E の `/tmp/inspect-docs-m015-e2e/cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/README.en.md:269`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/README.en.md:272`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/README.en.md:277-290`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/README.en.md:291`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/README.en.md:297`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`、`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）`src/sekkaconfig.h:24`、`e2e/test_dictionary_search.py:294` 通過 |
| "Dictionary path empty / User dictionary path empty / Conversion key `Control+j` / SandS off / Sticky shift key empty / Hint key `semicolon` / Candidate selection keys (`SelectionKeys`) `asdfjkl` (7 per page), `1234567890` (10 per page) / Candidate layout (`CandidateLayout`) `Vertical`, `Horizontal`" | config | verified | `fcitx5-sekka/README.en.md:308-317`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:37`・`:40-96`、`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:533`（SC4）通過 |
| "A change to the dictionary path takes effect without restarting fcitx5…Changes to SandS, the sticky shift key and the hint key also take effect at once…Changes to the candidate selection keys and the candidate layout take effect from the next candidate window, without a restart." | feature | verified | `fcitx5-sekka/README.en.md:319-322`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`、`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`・`e2e/test_candidate_paging.py:548`（SC4・E9）通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.en.md:326`、`fcitx5-sekka/LICENSE` |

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
     下の6行は、M014 の監査（`.project/archive/014-fuzzy-completion-ranking/research/DOCS-AUDIT.md` の User rulings）を
     そのまま写した履歴。brief が伝えるユーザーの指示（同じ主張が再び現れたら同じ番号と同じ accept-drift の裁定を保つ）に従う。
     #11・#12 の主張は今回も `gh` の読み取りで verified、#13・#14 の主張は M014 T002 で直って verified になったので、
     Remediation queue には出していない（裁定の行は履歴として残す）。新しい行は #15 から振った。 -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 9 | accept-drift | 「#9 accept-drift, #10 accept-drift」（2026-11-29、M011 define） | n/a (accept-drift) |
| 10 | accept-drift | 「#9 accept-drift, #10 accept-drift」（2026-11-29、M011 define） | n/a (accept-drift) |
| 11 | accept-drift | 「#11 accept-drift, #12 accept-drift approve」（2026-11-29、M012 define） | n/a (accept-drift) |
| 12 | accept-drift | 「#11 accept-drift, #12 accept-drift approve」（2026-11-29、M012 define） | n/a (accept-drift) |
| 13 | fix-doc | 「2. #13 fix-doc, #14 fix-doc」（2026-11-30、M014 define） | T002 |
| 14 | fix-doc | 「2. #13 fix-doc, #14 fix-doc」（2026-11-30、M014 define） | T002 |
| 15 | fix-doc | 「2. #15 fix-doc, #16 fix-doc」（2026-12-03、M015 define） | T001 |
| 16 | fix-doc | 「2. #15 fix-doc, #16 fix-doc」（2026-12-03、M015 define） | T001 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。主張は変わらず再び現れたので同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 15 | libsekka/README.md | "上記以外のファイルも変換の**挙動**は本家に準拠させているが、コードの移植は行っていない" | stale | fix-doc | `:140` を「コードの移植は行っていない。挙動は本家を手本にしているが、選び直しのキーや SymSpell の段の中の並べ方（0.10.0 の後）など、意図して変えた所がある」旨に直す（M014 の INTENT `:31` の方針「v1.2 以降は本家準拠でなく良い方を選ぶ」とコード `context.rs:2272` が正）。版の書き方（「次の版から」）は公開の時に合わせる |
| 16 | libsekka/README.en.md | "Other files follow upstream's **behaviour** as well, but no code was ported into them." | stale | fix-doc | #15 と同じ直しを `:155` に入れ、日英の同じ内容を保つ |
