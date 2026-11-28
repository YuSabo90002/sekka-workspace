# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar でのみ実行した。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-28
Audited HEAD: 07431668c5e59d4fe671e3418094605b61159d51
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 125 |
| stale | 10 |
| aspirational | 1 |
| unverifiable | 4 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 公開 README（libsekka・fcitx5-sekka の日英4本）が利用者向けの互換性・移行の説明を「v1.3／v1.4」の版で書いているが、公開の版は 0.x（`Cargo.toml:3` の `0.7.0`、公開タグ `v0.7.0`）で、公開の利用者は自分の版がどちらに当たるかを読み取れない。

実行した検証（いずれも sidecar、Audited HEAD）:

- `cd libsekka && cargo fmt --check` → exit 0。`cargo test` → lib 460 passed / 1 ignored、bin 21、tests 14+3+18+1、すべて 0 failed。`cargo clippy --all-targets -- -D warnings` → exit 0。`cargo build --release --offline` → Finished。
- M003 の Project verify の連鎖（`.project/archive/003-stability-and-ci/plan/PLAN.md:5`、basetemp だけ scratchpad へ替えた）: `python3 -m pytest tools/tests` → 60 passed、`cargo cinstall --release --prefix=$SEKKA_PREFIX --libdir=lib` → 成功（`.sekka-prefix/lib/pkgconfig/sekka.pc` ができた）、`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` → `cmake --build` → `cmake --install` 成功、`ctest` → 100% tests passed, 0 failed out of 85、`(cd e2e && pytest)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 244 passed, 1 xfailed（`test_fuzzy_search.py:179` の既知の strict xfail）。全体 exit 0。
- E2E 追加計測（`pytest -s`、隔離ハーネス）: `test_rss_budget.py` → 定常 VmRSS 差 39,804kB（39.8MB）。`test_startup_timing.py` → 起動時間差 −0.176ms、初回アクティベート 0.797ms。`test_latency.py`・`test_full_dict_latency.py` → Ctrl-J 遅延 中央値 0.611〜2.244ms、最大 2.694ms、起動後初回 0.823ms。
- E2E が生成したフル辞書 `master-dict.db` → `-r--r--r--`、36,597,042 バイト（cmake の `-DSEKKA_BUILD_DICT=ON` でインストールしたものも同じ）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（`ls` で確認） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:2`（package `sekka`）、`libsekka/src/{context,romaji,candidate,capi}.rs`、`libsekka/src/dictionary/` が実在 |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 85/85 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest)` → 244 passed, 1 xfailed |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在 |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`、`.project/archive/001〜003` が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25 T003: …古い成果物を削除する` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:62-63` |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar で実行: fmt exit 0、test 全通過（lib 460 passed）、clippy exit 0、cinstall 成功 |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 failed out of 85 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行 → 244 passed, 1 xfailed in 287.71s |
| "計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（M004 inspect 中）。`.project/archive/003-stability-and-ci/plan/PLAN.md:5` に Project verify があり、実行して exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`:100`（servicedir を書かない）、`:44`・`:127`（XDG_CONFIG_HOME・HOME）、`:80`・`:138-139`（DISPLAY 系を unset） |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-74`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`） |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`:98` |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-fcitx5）は開発用メタリポジトリ" | structure | stale | 開発用モノレポである点は正しいが、名前は `CLAUDE.md:3`・`PUBLISHING.md:3` と `git remote -v`（origin = `YuSabo90002/sekka-workspace`）では `sekka-workspace`。憲章 `:1`・`:5` だけが `sekka-fcitx5` と呼ぶ（ローカルのディレクトリ名とは一致） |
| "speckit管理（仕様書、計画書、タスク一覧等）は本メタリポジトリに一元化し" | structure | stale | 現在の管理は GSD Path の `.project/`（`CLAUDE.md:3-4`・`:14`、憲章自身の「開発ワークフロー」節）。`specs/` は `CLAUDE.md:14` で凍結した履歴とされ、最後の変更は `a85a0f7`（2026-11-25） |
| "`.specify/` # speckit テンプレート・スクリプト"（プロジェクト構成） | structure | stale | `.specify/` には `memory/constitution.md` しか無い（`ls -a .specify .specify/*`）。テンプレート・スクリプトは無い。構成図に `.project/`・`e2e/`・`tools/` も無い |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:1598`（`#[cfg(test)]`） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（他はコメント）。直前の `:49-62` に `// SAFETY:` |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `libsekka/src/context.rs:740-745`（直前に理由）、`:1833`（行内に理由）。`grep -rn '#\[allow'` の該当はこの2件だけ |
| "`cargo clippy`を警告ゼロで通過…`cargo fmt`によるフォーマットチェックを通過" | command | verified | sidecar: `cargo clippy --all-targets -- -D warnings` exit 0、`cargo fmt --check` exit 0 |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:1598` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/basic_test.cpp`（`sekka_` 呼び出し 144 箇所）、ctest 85/85 |
| "fcitx5のテスト基盤を使用した統合テストで、入力シーケンスから候補表示までの一連のフローを検証しなければならない"（品質ゲート表「統合テスト: fcitx5テスト基盤で全通過」も同じ） | feature | stale | `fcitx5-sekka/test/CMakeLists.txt:1-33` は GTest・Fcitx5::Core・Notifications だけをリンクし、fcitx5 の testfrontend 等のテスト基盤を使うテストは無い（`grep -l testfrontend\|TestFrontend fcitx5-sekka/test` → 該当なし）。入力から候補表示までのフローは `e2e/`（実 fcitx5 を DBus で駆動、`.github/workflows/ci.yml:94-110`）が担っている |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `e2e/test_candidate_ui.py:33`（プリエディットと候補列が標準シグナルだけで届く）通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:618-623`（notifications アドオン経由）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23`（`FCITX_CONFIGURATION(SekkaConfig, …)`） |
| "独自バインディングは文書化し、ユーザーが設定可能でなければならない" | config | aspirational | 設定項目は辞書パス・ユーザー辞書パス・変換キーの3つだけ（`fcitx5-sekka/src/sekkaconfig.h:23-55`）。設定できるのは変換キー（`triggerKey`）だけで、README が文書化している Ctrl-R（単語登録）・Ctrl-G・選び直し中の Ctrl-A/U/I/K/L/E・Enter・Esc は設定できない（`fcitx5-sekka/README.md:35-37`・`:59`、`:143-147`） |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | verified | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）が中央値 0.611〜2.244ms、最大 2.694ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py` を `-s` で実行）。全体が 5ms 未満なので内訳の fcitx5-sekka 分も 5ms 未満 |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体ではフル辞書 `Kanji` の中央値 2.244ms で、libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して入力状態遷移の時間を読む必要がある |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過、実測は最大 2.694ms |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用、assert は計測の成立だけ）。`-s` で実行 → 定常の差 39,804kB（39.8MB）< 45MB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:1-12`・`:170`（sekka ありなしの差 ≤10ms で assert、OnDemand による遅延ロード）。実測 差 −0.176ms、初回アクティベート 0.797ms |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 30 個がすべて `sekka_` 始まり、不透明型は `SekkaContextFfi`（`:572`）・`SekkaDictionaryFfi`（`:584`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:41-46`（capi メタデータ）、cinstall で `sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29` |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 30 個に対し `catch_unwind` 33 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ" | status | verified | 現在のブランチ `gsd-path/M004`、`git branch -a` に `master`、HEAD `0743166` は `gsd-path/M003` の PR マージ |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`tools/commitlint.py`） | integration | verified | `.github/workflows/ci.yml:21-28`（Rust の4ゲート）、`:31-58`（C++ のビルドと ctest）、`:64-74`（commitlint）。統合テストの行は上の「fcitx5のテスト基盤」の行を参照 |
| "すべてのドキュメント…は日本語で作成しなければならない（MUST）。ただし、公開サブツリー…内のコメントは…英語" | structure | stale | 公開サブツリーに英語の文書 `libsekka/README.en.md`・`fcitx5-sekka/README.en.md` がある。憲章が英語を認めるのは「コメント」だけで、英語版 README は規定に無い（日本語版 `README.md` は併存） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | unverifiable | 可視性はリポジトリの外（GitHub の設定）にあり、本監査は公開リモートへの通信を禁じられている。`gh repo view --json visibility` 等で確かめる必要がある |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git ls-tree --name-only pub/libsekka`・`pub/fcitx5-sekka` にどれも無い |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` がその commit を指す"（`git rev-parse pub/libsekka # 公開リポジトリのルート commit`） | status | stale | `git rev-list --count pub/libsekka` → 64、`pub/fcitx5-sekka` → 43。`pub/libsekka` の先頭は `chore(libsekka): release 0.7.0` で、ルート commit ではなく公開の現在の先頭を指す（`tools/mirror.sh:24` も「current public head」と書く） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 60 件が通過 |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`） |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:84`・`:98`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:143-144` |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.7.0`）、`fcitx5-sekka/bin/sekka_version.sh:5` がその行を読む |
| "`git log mirror/libsekka..HEAD -- libsekka`"（次回の差分確認） | command | verified | sidecar で実行 → 0 行（`mirror/libsekka` = `cb44cff` 以降に libsekka の変更なし）。`mirror/fcitx5-sekka` も同じく 0 行 |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40`（大文字規則4パターン）通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/src/candidate.rs:61`（段の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs` |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py:98`（Nihogno → 日本語）・`:129`（Konnitiha → 今日は）通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` のヘッダ: magic `SEKKADI1`、format_version 2、entry_count 175789（`dict_format.rs:80-81` のオフセットで読んだ）、サイズ 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml:22`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを `--prefix=$SEKKA_PREFIX` で実行 → 成功、`.sekka-prefix/lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、生成物 `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180`（dump は書き換えない）通過 |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180`（順位を保って一度だけ移行）通過 |
| "v1.4 で学習が「選んだ回数」（v1.3 まで）から「最後に選んだ順」に変わった"（節「更新の注意（v1.4）」の版表記） | status | stale | 公開の版は 0.x（`libsekka/Cargo.toml:3` の `version = "0.7.0"`、公開タグ `v0.7.0`＝`PUBLISHING.md:79`）。`v1.3`・`v1.4` はモノレポだけのタグ（`git tag` に `v1.0`〜`v1.5` と `v0.1.0`〜`v0.6.0` が併存）で、公開ミラーの利用者は自分の版がどちらに当たるか分からない |
| "v1.3 の `sekka-dict-tool` で作った `master-dict.db` は v1.4 でそのまま読める…v1.4 で作り直したものは v1.3 以前のバイナリでは読めない" | feature | unverifiable | 旧版のバイナリでの読み込みはこのチェックアウトだけでは確かめられない。`v1.3` タグのビルドで新旧の辞書を相互に読む試験が要る |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs:2` に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama`。Kiyoka を含む `.rs` はこの6つだけ |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/src/candidate.rs:61`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs` |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py:98`・`:129` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、生成物ヘッダ entry_count 175789、36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml:22`、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | `--prefix=$SEKKA_PREFIX` で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、生成物 `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "In v1.4 learning changed from a selection count (up to v1.3) to most-recently-selected order"（節 "Upgrading to v1.4" の版表記） | status | stale | 公開の版は 0.x（`libsekka/Cargo.toml:3` の `0.7.0`、公開タグ `v0.7.0`＝`PUBLISHING.md:79`）。`v1.3`・`v1.4` はモノレポだけのタグで、公開の利用者は対応が分からない |
| "A `master-dict.db` built with the v1.3 `sekka-dict-tool` is read by v1.4 as it is…rebuilt with v1.4 cannot be read by a v1.3 (or earlier) binary" | feature | unverifiable | 旧版バイナリでの相互読み込みはこのチェックアウトだけでは確かめられない。`v1.3` タグのビルドで試験が要る |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs:2` |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…語幹からかながまだ1文字もできていないとき、その2つ目の大文字は小文字として扱う…打った文字は書き換えないので…`KAnji` が出る" | feature | verified | `e2e/test_uppercase_rescue.py:118`・`:145`・`:228` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／次候補） | feature | verified | `e2e/test_key_operations.py:92`、`e2e/test_candidate_ui.py:33` 通過 |
| "Ctrl-A 漢字 / Ctrl-U ひらがな / Ctrl-I・Ctrl-K カタカナ / Ctrl-L 半角英字 / Ctrl-E 全角英字、Enter 確定、Esc 取消" | feature | verified | `e2e/test_key_operations.py:148`・`:191`・`:233` 通過 |
| "候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22`（`SekkaCandidateWord::select`）、`:105` |
| "数字キーによる番号選択は…実装していない（候補に番号ラベルも出さない）" | feature | verified | `e2e/test_candidate_ui.py:83`（ラベルが空）・`:136`（数字キーは確定して数字を入力）通過 |
| "確定はトリガー以外の次のキーまで遅延する" | feature | verified | `e2e/test_key_operations.py:325`・`:371`・`:399` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は v1.4 から…（v1.3 までは「ゐ」「ゑ」）"（版表記） | status | stale | 公開の版は 0.x（`fcitx5-sekka/CMakeLists.txt:2` の `VERSION 0.7.0`、公開タグ `v0.7.0`＝`PUBLISHING.md:82`）。`v1.3`・`v1.4` はモノレポだけのタグで、公開の利用者は対応が分からない |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398`、`libsekka/tests/slash_separator.rs` 通過 |
| "Ctrl-J を押してから30秒の間は…第1候補が入力パネルの上の行に `[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `libsekka/src/context.rs:337`（`GUIDE_WINDOW` 30秒）、`e2e/test_realtime_guide.py:190`・`:228`・`:402`・`:531`・`:630`・`:669` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `e2e/test_word_registration.py:193`・`:309`・`:534`・`:728`・`:1078` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:594-618`（null なら何もしない）、`e2e/test_dict_error_notification.py:337` 通過。なおビルド時は `fcitx5-sekka/CMakeLists.txt:22` が `Fcitx5ModuleNotifications` のヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・`CMAKE_INSTALL_PREFIX=$SEKKA_PREFIX` で実行（sudo なし）→ 成功、ctest 85/85 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…`${FCITX_INSTALL_PKGDATADIR}/sekka/` へ 0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:56`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:31-33`、install の `PERMISSIONS OWNER_READ GROUP_READ WORLD_READ`。E2E の cmake-install 生成物が `share/fcitx5/sekka/master-dict.db`・`-r--r--r--` |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`（`StandardPaths` の PkgData）、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "v1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:59`（`kLegacyDefaultDictionaryPath`）、`e2e/test_dictionary_search.py:294` 通過 |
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
| "A candidate can also be committed by clicking it" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.cpp:22`・`:105` |
| "Numeric selection by digit keys…is not implemented (so no numeric labels are shown)" | feature | verified | `e2e/test_candidate_ui.py:83`・`:136` 通過 |
| "The commit is deferred until the next key that is not the trigger" | feature | verified | `e2e/test_key_operations.py:325`・`:371`・`:399` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of v1.4, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to v1.3)"（版表記） | status | stale | 公開の版は 0.x（`fcitx5-sekka/CMakeLists.txt:2` の `0.7.0`、公開タグ `v0.7.0`＝`PUBLISHING.md:82`）。`v1.3`・`v1.4` はモノレポだけのタグ |
| "Typing `/` in the middle of romaji commits the romaji typed so far…(`Linux/Nihongo` + Ctrl-J → Linux日本語)…(`and/or` + space → and/or)" | feature | verified | `e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "For 30 seconds after Ctrl-J…the first candidate…is shown on the top line of the input panel in the form `[日本語]`" | feature | verified | `libsekka/src/context.rs:337`、`e2e/test_realtime_guide.py:190`・`:630`・`:669` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…no limit on the depth…Ctrl-R does nothing for a conversion with okurigana" | feature | verified | `e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…Alt combined with Ctrl or Super are forwarded" | feature | verified | `e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:594-618`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 85/85 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:56`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:31-33`、E2E の cmake-install 生成物 `-r--r--r--` |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:25-31`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the v1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:59`、`e2e/test_dictionary_search.py:294` 通過 |
| "Dictionary path empty / User dictionary path empty / Conversion key `Control+j`" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:23-52`、`e2e/test_config_trigger_key.py:43` 通過 |
| "A change to the dictionary path takes effect without restarting fcitx5" | feature | verified | `e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/LICENSE` |

## Descriptive docs

`AGENTS.md`・`WORKFLOW.md` は、このリポジトリが導入している GSD Path（依存）のパイプライン内部の規約で、製品（libsekka・fcitx5-sekka・e2e・tools）についての主張を含まないため、スコープ外として記述文書に入れた。

`.planning/**`・`specs/**` は GSD Core・spec-kit 時代の凍結した履歴で、`CLAUDE.md:14` が「書き換えない」と定め、`PUBLISHING.md:17-18` も凍結した履歴として扱う。中身は各時点の計画・要約・状態の記録で、現在の挙動についての主張ではなく、fix-doc の対象にもならないので、記述文書に入れた（`git log -1 -- .planning specs` → 最後の変更は `a85a0f7`、2026-11-25）。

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

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R1 recommended: リポジトリ名を sekka-workspace に揃える | T002 |
| 2 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R1 recommended: speckit 管理の記述を GSD Path（.project/）に改める | T002 |
| 3 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R1 recommended: 構成図を現状に直す | T002 |
| 4 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R2 recommended: 原則 II と品質ゲート表の統合テストを e2e（隔離 fcitx5 に DBus で接続）で満たすと書き直す | T002 |
| 5 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R3 recommended: 設定可能なのは変換キー、ほかの独自キーは文書化すると原則 III を書き直す | T002 |
| 6 | accept-drift | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R4 recommended: libsekka 単体の 1ms は測る手段を足さない | n/a (accept-drift) |
| 7 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R5 recommended: 公開サブツリーの README.en を言語規定の例外として憲章に書く | T002 |
| 8 | accept-drift | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — 可視性は orchestrator が 2026-11-28 に `gh repo view` で確かめた（PRIVATE・PUBLIC・PUBLIC、記述どおり） | n/a (accept-drift) |
| 9 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R1 recommended: `pub/<name>` は公開の現在の先頭を指すと書き直す | T002 |
| 10 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R6 recommended: 公開の版 0.x で書き直す | T002 |
| 11 | accept-drift | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R7 recommended: 旧版との辞書の互換性の記述は残す | n/a (accept-drift) |
| 12 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R6 recommended: 公開の版 0.x で書き直す | T002 |
| 13 | accept-drift | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R7 recommended: 記述は残す | n/a (accept-drift) |
| 14 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R6 recommended: 公開の版 0.x で書き直す | T002 |
| 15 | fix-doc | 「D1-D4: 全部 recommended   R1-R7: 全部 recommended」（2026-11-28） — R6 recommended: 公開の版 0.x で書き直す | T002 |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | .specify/memory/constitution.md | "本リポジトリ（sekka-fcitx5）は開発用メタリポジトリ" | stale | fix-doc | リポジトリ名を `sekka-workspace` に揃える（または CLAUDE.md・PUBLISHING.md 側を直す） |
| 2 | .specify/memory/constitution.md | "speckit管理（仕様書、計画書、タスク一覧等）は本メタリポジトリに一元化し" | stale | fix-doc | 「speckit 管理を一元化」を GSD Path（`.project/`）での管理に改める |
| 3 | .specify/memory/constitution.md | "`.specify/` # speckit テンプレート・スクリプト"（プロジェクト構成） | stale | fix-doc | プロジェクト構成図を現状（`.specify/memory/` のみ、`.project/`・`e2e/`・`tools/` あり）に直す |
| 4 | .specify/memory/constitution.md | "fcitx5のテスト基盤を使用した統合テストで、入力シーケンスから候補表示までの一連のフローを検証しなければならない"（品質ゲート表「統合テスト: fcitx5テスト基盤で全通過」も同じ） | stale | NEEDS-USER | 原則 II と品質ゲート表の「fcitx5のテスト基盤」を e2e（DBus の隔離 fcitx5）で満たすと書き直すか、testfrontend の統合テストを足すかを決める |
| 5 | .specify/memory/constitution.md | "独自バインディングは文書化し、ユーザーが設定可能でなければならない" | aspirational | NEEDS-USER | 変換キー以外の独自キー（Ctrl-R・Ctrl-G・選び直しキー）を設定可能にするか、原則 III の文言を変換キーに絞るかを決める |
| 6 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | libsekka 単体の 1ms 上限を測る手段（`cargo bench` か合否付きのテスト）を用意するか、原則の測り方を決める |
| 7 | .specify/memory/constitution.md | "すべてのドキュメント…は日本語で作成しなければならない（MUST）。ただし、公開サブツリー…内のコメントは…英語" | stale | NEEDS-USER | 公開サブツリーの英語版 README を言語規定の例外として憲章に書き足すかを決める |
| 8 | PUBLISHING.md | "`sekka-workspace`、private" / 公開2リポジトリは "public" | unverifiable | NEEDS-USER | GitHub で3リポジトリの可視性を確かめる（`gh repo view --json visibility`） |
| 9 | PUBLISHING.md | "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` がその commit を指す"（`git rev-parse pub/libsekka # 公開リポジトリのルート commit`） | stale | fix-doc | `pub/<name>` は公開の現在の先頭を指すと書き直し、ルート commit の確かめ方は `git rev-list --max-parents=0 pub/<name>` にする |
| 10 | libsekka/README.md | "v1.4 で学習が「選んだ回数」（v1.3 まで）から「最後に選んだ順」に変わった"（節「更新の注意（v1.4）」の版表記） | stale | NEEDS-USER | 公開の版（0.x）で書き直すか、v1.x と公開版の対応を README に書くかを決める |
| 11 | libsekka/README.md | "v1.3 の `sekka-dict-tool` で作った `master-dict.db` は v1.4 でそのまま読める…v1.4 で作り直したものは v1.3 以前のバイナリでは読めない" | unverifiable | NEEDS-USER | 旧版との辞書の相互読み込みを試験で確かめるか、記述を残すかを決める |
| 12 | libsekka/README.en.md | "In v1.4 learning changed from a selection count (up to v1.3) to most-recently-selected order"（節 "Upgrading to v1.4" の版表記） | stale | NEEDS-USER | 日本語版と同じ扱いにする（公開の版 0.x で書くか対応表を足す） |
| 13 | libsekka/README.en.md | "A `master-dict.db` built with the v1.3 `sekka-dict-tool` is read by v1.4 as it is…rebuilt with v1.4 cannot be read by a v1.3 (or earlier) binary" | unverifiable | NEEDS-USER | 日本語版と同じ扱いにする |
| 14 | fcitx5-sekka/README.md | "`wi` / `we` は v1.4 から…（v1.3 までは「ゐ」「ゑ」）"（版表記） | stale | NEEDS-USER | libsekka の README と同じ方針で版表記を直す |
| 15 | fcitx5-sekka/README.en.md | "As of v1.4, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to v1.3)"（版表記） | stale | NEEDS-USER | 日本語版と同じ扱いにする |
