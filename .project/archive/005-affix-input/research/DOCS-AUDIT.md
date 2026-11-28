# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar でのみ実行した。
     brief の指示（前回の監査なし・changed set なし）に従い、carried 行は作らず全件を確かめ直した。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-28
Audited HEAD: c8bcb83d5931cbe0e0d35570ccf06b6ab3a1593b
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 140 |
| stale | 1 |
| aspirational | 0 |
| unverifiable | 2 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 憲章の原則 III は変換キー以外の独自バインディングを「文書化しなければならない（MUST）」と定めるが、M004 で入った単語登録ポップアップ内のカーソル操作（←/→/Home/End で移動、Delete で後ろの1文字を消す）は公開 README（日英）のどこにも書かれていない。

実行した検証（いずれも sidecar、Audited HEAD）:

- M004 の Project verify の連鎖（`.project/archive/004-registration-cursor/plan/PLAN.md:5`、prefix は sidecar の `.sekka-prefix`、basetemp だけ scratchpad へ替えた）: `python3 -m pytest -p no:cacheprovider tools/tests` → 60 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 466 passed / 1 ignored、ほか 21・14・3・18・1 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → Finished（警告なし）。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` → `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 failed out of 86。`(cd e2e && pytest)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 257 passed, 1 xfailed in 299.79s（`test_fuzzy_search.py` の既知の strict xfail）。全体 exit 0。
- E2E 追加計測（`pytest -s`、隔離ハーネス）: `test_rss_budget.py` → 定常 VmRSS 差 39,076kB（39.1MB）。`test_startup_timing.py` → 起動時間差 −0.069ms、初回アクティベート 0.287ms。`test_latency.py`・`test_full_dict_latency.py` → Ctrl-J 遅延 中央値 0.406〜1.712ms、最大 1.984ms、起動後初回 0.933ms。9 passed。
- E2E が生成したフル辞書 `master-dict.db` → `-r--r--r--`、36,597,042 バイト（cmake の `-DSEKKA_BUILD_DICT=ON` 経由のものも同じ）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。
- 公開の版との対応は、ローカルブランチ `pub/libsekka`・`pub/fcitx5-sekka`（公開リポジトリの履歴）の release コミットを `git log`・`git show` で読んだ。公開リモートへの通信はしていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（`ls -a` で確認） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:2`、`libsekka/src/{context,romaji,candidate,capi}.rs`、`libsekka/src/dictionary/` が実在 |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 86/86 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest)` → 257 passed, 1 xfailed |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在 |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`、`.project/archive/001〜004` が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:62-63` |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar で実行: build Finished、cinstall 成功、test 全通過（lib 466 passed）、clippy 警告なし、fmt exit 0 |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 failed out of 86 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行 → 257 passed, 1 xfailed in 299.79s |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（M005 inspect 中）。`.project/archive/004-registration-cursor/plan/PLAN.md:5` に Project verify があり、実行して exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`:100`（servicedir を書かない）、`:44`・`:127`（XDG_CONFIG_HOME・HOME）、`:80`・`:138-139`（DISPLAY 系を unset）。`git diff --stat 07431668 HEAD` に conftest.py は無い |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-74`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`） |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 60 件が通過 |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `.specify/memory/constitution.md:24`。`git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜004`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ（`ls -a .specify .specify/memory`） |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:1644`（`#[cfg(test)]`） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs` の3件はコメント）。直前の `:49-62` に `// SAFETY:` |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:794`（直前 `:786-793` に理由）、`:1976`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過…`cargo fmt`によるフォーマットチェックを通過" | command | verified | sidecar: `cargo clippy --offline --all-targets -- -D warnings` → Finished、`cargo fmt --check` → exit 0 |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:1644` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/basic_test.cpp`（`sekka_` を含む行 144）ほか `registration_test.cpp` 等、ctest 86/86 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `.specify/memory/constitution.md:139-141`・`:253`。`e2e/test_candidate_ui.py:33` 等が通過（257 passed）、CI は `.github/workflows/ci.yml:94-110`（e2e ジョブ、`bash .github/ci/e2e.sh`） |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `e2e/test_candidate_ui.py:33`（プリエディットと候補列が標準シグナルだけで届く）通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:588-627`（notifications アドオン経由、`:627` で `notifications()`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23`（`FCITX_CONFIGURATION(SekkaConfig, …)`） |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `.specify/memory/constitution.md:170-171`。`fcitx5-sekka/src/sekkaconfig.h:50`（`triggerKey`）、`e2e/test_config_trigger_key.py:43` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | stale | Ctrl-R・Ctrl-G・選び直しのキーは `fcitx5-sekka/README.md:35-37`・`:53-65`（英語版 `README.en.md:64-68` 付近）に書かれている。しかし M004 で入った単語登録中のカーソル操作（Left/Right/Home/End とテンキー版で移動、Delete で後ろの1文字を消す: `libsekka/src/capi.rs:470-475`、`e2e/test_registration_cursor.py`）は README 4本のどこにも無い（`grep -n 'Home\|←\|Delete\|カーソル\|cursor' fcitx5-sekka/README*.md libsekka/README*.md` → 0 件） |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | verified | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）が中央値 0.406〜1.712ms、最大 1.984ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py` を `-s` で実行）。全体が 5ms 未満なので内訳の fcitx5-sekka 分も 5ms 未満 |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体ではフル辞書 `Kanji` の中央値 1.712ms で、libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion、`libsekka/Cargo.toml:34`）を実行して読む必要がある |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過、実測は最大 1.984ms |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 60,600kB − 21,524kB = 39,076kB（39.1MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:1-12`・`:170`（差 ≤10ms で assert）。実測 差 −0.069ms、初回アクティベート 0.287ms。maps 直後は sekka.so・辞書とも未ロード（遅延ロード） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 30 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -v 'fn sekka_'` → 0 件）、不透明型は `SekkaContextFfi`（`:615`）・`SekkaDictionaryFfi`（`:627`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:39-46`（capi メタデータ）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29` |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 30 個に対し `catch_unwind` 33 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | `git branch -a` に `master`・`gsd-path/M005`。HEAD `c8bcb83` は「Merge pull request #4 from YuSabo90002/gsd-path/M004」 |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | `.github/workflows/ci.yml:21-28`（Rust の4ゲート）、`:31-58`（C++ のビルドと ctest）、`:64-74`（commitlint）、`:94-110`（e2e） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | `.specify/memory/constitution.md:38-45`。公開サブツリーの英語文書は `libsekka/README.en.md`・`fcitx5-sekka/README.en.md` だけで、どちらも日本語版 `README.md` と並ぶ |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出しが1対1（libsekka 7・fcitx5-sekka 8）、コードフェンス行（8/8・6/6）、表の行（9/9・12/12）、箇条書きの行（13/13・15/15）が一致。M004 の版表記の直し（`git diff 07431668 HEAD -- '*README*'`）も日英で同じ箇所を直している |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | unverifiable | 可視性はリポジトリの外（GitHub の設定）にあり、本監査は公開リモートへの通信を禁じられている。`gh repo view --json visibility` 等で確かめる必要がある |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git ls-tree --name-only pub/libsekka`・`pub/fcitx5-sekka` にどれも無い |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `git log --oneline -1 pub/libsekka` → `18616ff chore(libsekka): release 0.7.0`（公開の現在の先頭）。`git rev-list --max-parents=0 pub/libsekka pub/fcitx5-sekka` → `ae9257e`（initial public release of libsekka 0.1.0）・`e20bfa6`（同 fcitx5-sekka） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 60 件が通過 |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`） |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:84`・`:98`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:143-144` |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.7.0`）、`fcitx5-sekka/bin/sekka_version.sh:5` がその行を読む |
| "`git log mirror/libsekka..HEAD -- libsekka`"（次回の差分確認） | command | verified | sidecar で実行 → 2 行（`mirror/libsekka` = `cb44cff` 以降の M004 の libsekka 変更、未公開）。`mirror/fcitx5-sekka..HEAD -- fcitx5-sekka` も 2 行 |
| "公開リモート…を fetch するときは `--no-tags` を付ける（既定のタグの自動追従が…版タグ（例: `v0.7.0`）をローカルに作り直すため）" | config | verified | `PUBLISHING.md:88`。`git tag -l v0.7.0` → 空（M003 で消したローカルタグが作り直されていない）。公開の版タグは `PUBLISHING.md:81`・`:84` のとおり refspec で直接押す。fetch そのものは公開リモートへの通信になるので実行していない |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40`（大文字規則4パターン）通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/src/candidate.rs:61`（段の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs` |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` は 36,597,042 バイト（`[fulldict_db] 生成: … 36597042バイト`）。entry_count は `dict_format.rs:80-81` のヘッダ配置どおりで、`test_full_dict_latency.py` 等フル辞書の E2E が通過 |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml:22`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成（0.38秒）が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、生成物 `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった"（節「更新の注意（0.5.0）」の版表記） | status | verified | 公開履歴 `pub/libsekka`: `8c86faf chore(libsekka): release 0.4.0` の `src/dictionary/mod.rs:28-29` は `frequency: u32`（選んだ回数）、`8b37039 … release 0.5.0` の同ファイルは `last_selected: u64`（最後に選んだ通し番号）。公開の版 0.x と一致（`libsekka/Cargo.toml:3` は `0.7.0`） |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180`（順位を保って一度だけ移行）通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`pub/libsekka` の `8b37039`）の `DictEntry.last_selected` は `#[serde(default)]` で、旧 blob の count キーは未知フィールドとして無視される（`src/dictionary/mod.rs` の diff）。0.4.0（`8c86faf`）の `frequency: u32` には default が無い（`src/dictionary/mod.rs:29`）ので新 blob は読めない。`FORMAT_VERSION = 2` は両版で同じ（`dict_format.rs:68`）。括弧内の症状（生成候補だけになる）は旧版バイナリを動かしておらず再現していない |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs:2` に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama` |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/src/candidate.rs:61`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs` |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、生成物 36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml:22`、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、生成物 `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order"（節 "Upgrading to 0.5.0" の版表記） | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/dictionary/mod.rs:29` は `frequency`、`8b37039`（release 0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認: 0.5.0 `last_selected` は `#[serde(default)]`、0.4.0 `frequency` は default なし（`pub/libsekka` の `8b37039`・`8c86faf` の `src/dictionary/mod.rs`）。括弧内の症状は旧版バイナリでは再現していない |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs:2` |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…語幹からかながまだ1文字もできていないとき、その2つ目の大文字は小文字として扱う…打った文字は書き換えないので…`KAnji` が出る" | feature | verified | `e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／次候補） | feature | verified | `e2e/test_key_operations.py:92`、`e2e/test_candidate_ui.py:33` 通過 |
| "Ctrl-A 漢字 / Ctrl-U ひらがな / Ctrl-I・Ctrl-K カタカナ / Ctrl-L 半角英字 / Ctrl-E 全角英字、Enter 確定、Esc 取消" | feature | verified | `e2e/test_key_operations.py:148`・`:191`・`:233` 通過 |
| "候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22`（`SekkaCandidateWord::select`） |
| "数字キーによる番号選択は…実装していない（候補に番号ラベルも出さない）" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "確定はトリガー以外の次のキーまで遅延する" | feature | verified | `e2e/test_key_operations.py:325`・`:371`・`:399` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）"（版表記） | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/romaji.rs:338-339` は `rule!("wi", "ゐ")`・`rule!("we", "ゑ")`、`8b37039`（release 0.5.0）の `:340-341` は「うぃ」「うぇ」 |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`libsekka/tests/slash_separator.rs` 通過 |
| "Ctrl-J を押してから30秒の間は…第1候補が入力パネルの上の行に `[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `libsekka/src/context.rs:337`（`GUIDE_WINDOW` 30秒）、`e2e/test_realtime_guide.py:190`・`:228`・`:402`・`:531`・`:630`・`:669` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `e2e/test_word_registration.py:193`・`:309`・`:534`・`:728`・`:1078` 通過、`e2e/test_registration_cursor.py` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:603-627`（null なら何もしない）、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 86/86 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…`${FCITX_INSTALL_PKGDATADIR}/sekka/` へ 0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`。E2E の cmake-build 生成物 `master-dict.db` が `-r--r--r--` |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:59`・`:69`（`kLegacyDefaultDictionaryPath`）。公開の 0.1.0（`pub/fcitx5-sekka` の `e20bfa6`）の `src/sekkaconfig.h:24` が既定値 `/usr/share/fcitx5/sekka/master-dict.db`。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`…）/ 変換キー `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-52`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43` 通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される。空に戻すと探索に切り替わる" | feature | verified | `e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3`（SPDX） |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…that second uppercase letter is treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過 |
| "Ctrl-J means three different things depending on the state" | feature | verified | `e2e/test_key_operations.py:92`、`e2e/test_candidate_ui.py:33` 通過 |
| "Ctrl-A kanji / Ctrl-U hiragana / Ctrl-I and Ctrl-K katakana / Ctrl-L half-width / Ctrl-E full-width, Enter to confirm and Esc to cancel" | feature | verified | `e2e/test_key_operations.py:148`・`:191`・`:233` 通過 |
| "A candidate can also be committed by clicking it" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22` |
| "Numeric selection by digit keys…is not implemented (so no numeric labels are shown)" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "The commit is deferred until the next key that is not the trigger" | feature | verified | `e2e/test_key_operations.py:325`・`:371`・`:399` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)"（版表記） | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（release 0.5.0）`:340-341` は うぃ／うぇ |
| "Typing `/` in the middle of romaji commits the romaji typed so far…(`Linux/Nihongo` + Ctrl-J → Linux日本語)…(`and/or` + space → and/or)" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "For 30 seconds after Ctrl-J…the first candidate…is shown on the top line of the input panel in the form `[日本語]`" | feature | verified | `libsekka/src/context.rs:337`、`e2e/test_realtime_guide.py:190`・`:630`・`:669` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…no limit on the depth…Ctrl-R does nothing for a conversion with okurigana" | feature | verified | `e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…Alt combined with Ctrl or Super are forwarded" | feature | verified | `e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:603-627`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 86/86 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:31`、E2E の cmake-build 生成物 `-r--r--r--` |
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

`.planning/**`・`specs/**` は GSD Core・spec-kit 時代の凍結した履歴で、`CLAUDE.md:14` と憲章（`.specify/memory/constitution.md:34-36`）が凍結した履歴と定める。中身は各時点の計画・要約・状態の記録で、現在の挙動についての主張ではないので、記述文書に入れた（`git log -1 -- .planning specs` → 最後の変更は `a85a0f7`、2026-11-25）。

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

<!-- この監査ではまだ裁定の聞き取りをしていない。brief の指示（前回の監査なし）に従い、
     前回までの裁定は持ち越していない。M004 の裁定（Queue #6 libsekka の 1ms = accept-drift、
     Queue #8 可視性 = accept-drift、orchestrator が 2026-11-28 に `gh repo view` で
     PRIVATE・PUBLIC・PUBLIC を確認）は
     .project/archive/004-registration-cursor/research/DOCS-AUDIT.md の User rulings にある。 -->

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | 「M1-M7: 全部 recommended   R1-R3: 全部 recommended」（2026-11-28） — R1 recommended: 登録中の ←/→/Home/End（テンキーを含む）・Delete を README（日英）の単語登録の段落に書き足す | T002 |
| 2 | accept-drift | 「M1-M7: 全部 recommended   R1-R3: 全部 recommended」（2026-11-28） — R2 recommended: M004 の accept-drift を引き継ぐ（測る手段を足さない） | n/a (accept-drift) |
| 3 | accept-drift | 「M1-M7: 全部 recommended   R1-R3: 全部 recommended」（2026-11-28） — R3 recommended: M004 で `gh repo view` により記述どおりと確認済み | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | .specify/memory/constitution.md | "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | stale | NEEDS-USER | 単語登録中の ←/→/Home/End（テンキー版を含む）と Delete を README（日英）の単語登録の段落に書き足すか、標準の編集キーは「独自バインディング」に当たらないと憲章に明記するかを決める |
| 2 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M004 で accept-drift（測る手段を足さない）と裁定済み。同じ裁定を引き継ぐか、`cargo bench` か合否付きのテストを足すかを確認する |
| 3 | PUBLISHING.md | "`sekka-workspace`、private" / 公開2リポジトリは "public" | unverifiable | NEEDS-USER | M004 で accept-drift（orchestrator が `gh repo view` で記述どおりと確認）と裁定済み。同じ裁定を引き継ぐかを確認する |
