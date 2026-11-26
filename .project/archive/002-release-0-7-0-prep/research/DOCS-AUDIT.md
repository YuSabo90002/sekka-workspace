# Docs Audit

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-11-26
Audited HEAD: 4dd6b58db41b54b3706fd081910153c07cabd7b7
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 99 |
| stale | 14 |
| aspirational | 2 |
| unverifiable | 1 |
| descriptive docs (no testable claims) | 436 |

Worst drift: PUBLISHING.md は「`tools/mirror.sh` がモノレポのコミットをメッセージ・author date ごとそのまま公開ミラーへ再生する」と書き、同時に「コミットメッセージは英語で書く」と求めるが、CLAUDE.md・憲章はモノレポのコミットを日本語と定め、M001 の実コミット（`T001:`〜`T005:` の日本語件名）もそうなっている。現在の公開履歴（pub/libsekka 8930c24・f7f594b・1f7f0c4、pub/fcitx5-sekka c7aca6e）は英語の別メッセージ・別 author date で手作業で作られており、文書どおり `tools/mirror.sh --push` を次に実行すると日本語のコミットが公開リポジトリに出る。

検証の実行記録（すべて sidecar `/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/inspect-docs` の HEAD 4dd6b58 で、`SEKKA_PREFIX=<sidecar>/.sekka-prefix`、`PKG_CONFIG_PATH` をその `lib/pkgconfig` で前置きして実行）:

- R1: `(cd libsekka && cargo fmt --check)` → exit 0
- R2: `(cd libsekka && cargo test --offline)` → exit 0。lib 460 passed / 1 ignored、bin 21、tests/realtime_guide 14、romaji_debt 3、slash_separator 18、uppercase_rescue 1
- R3: `(cd libsekka && cargo clippy --offline --all-targets -- -D warnings)` → exit 0
- R4: `(cd libsekka && cargo cinstall --offline --release --prefix=<sidecar>/.sekka-prefix --libdir=lib)` → exit 0
- R5: `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX=<sidecar>/.sekka-prefix` → `Found sekka, version 0.6.0`、`cmake --build … --parallel`・`cmake --install …` → exit 0
- R6: `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 failed out of 85
- R7: `(cd e2e && pytest -q -s)`（`e2e/conftest.py` の隔離ハーネスのみ）→ 241 passed, 1 xfailed in 277.69s。フル辞書の生成で `headwords: 175789`、生成物 `master-dict.db` 36,597,042 バイト・`-r--r--r--`。`[RSS] 差 = 62164kB − 21392kB = 40772kB（40.8MB）`

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字（Shift を押しすぎたときの救済。`Kanji` と同じ）" | feature | verified | libsekka/src/conversion.rs:551,571,579（救済の単体テスト）; libsekka/tests/uppercase_rescue.rs; R2 uppercase_rescue 1 passed; R7 241 passed（e2e/test_uppercase_rescue.py を含む） |
| "Ctrl-J は状態によって3つの意味を持つ（変換／選び直し開始／次候補）" | feature | verified | libsekka/src/capi.rs:146,222 ctrl_letter(b'j') の分岐; R7 |
| "選び直し中 Ctrl-A 漢字 / Ctrl-U ひらがな / Ctrl-I・Ctrl-K カタカナ / Ctrl-L 半角英字 / Ctrl-E 全角英字" | feature | verified | libsekka/src/capi.rs:146-182 の ctrl_letter j/n/p/m/g/a/u/i/k/l/e/r |
| "候補に番号ラベルも出さない" | feature | verified | fcitx5-sekka/src/sekkacandidatelist.cpp:49,70 labels_ は空の Text のみ |
| "`wi` / `we` は「うぃ」「うぇ」、「ゐ」「ゑ」は `yi`（`wyi`）／`wye`" | feature | verified | libsekka/src/romaji.rs:359-360,507-509 |
| "`/` で区切る（`Linux/Nihongo` + Ctrl-J → Linux日本語、`and/or` + 空白 → and/or）" | feature | verified | libsekka/tests/slash_separator.rs; R2 slash_separator 18 passed |
| "Ctrl-J を押してから30秒の間はガイドが出る" | feature | verified | libsekka/src/context.rs:337 GUIDE_WINDOW = 30s、:1021; R2 realtime_guide 14 passed |
| "Ctrl-R で単語登録。送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | libsekka/src/capi.rs:182,308,509 handle_registration_key; context.rs:4776（okuri-ari で begin_registration が拒否するテスト）; capi.rs:1351-1404 登録状態の C ABI |
| "Alt を押したまま印字できるキーは Alt を外した文字として確定、印字できないキーは転送" | feature | verified | fcitx5-sekka/src/sekka.cpp:98-114,162-174; libsekka/src/context.rs:526 commit_alt_passthrough_char |
| "fcitx5 5.1.13 以降。`FCITX_ADDON_FACTORY_V2` にも 5.1.12 以降が要る" | config | verified | fcitx5-sekka/CMakeLists.txt:17 find_package(Fcitx5Core 5.1.13 REQUIRED); fcitx5-sekka/src/sekka.cpp:817 FCITX_ADDON_FACTORY_V2 |
| "CMake 3.13 以降、C++20、gettext、GoogleTest は `-DENABLE_TEST=ON` のときのみ" | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,24,41-42 |
| "通知（任意）: notifications アドオン" | integration | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:13-14 [Addon/OptionalDependencies] 0=notifications |
| "libsekka の根で `cargo cinstall …`、fcitx5-sekka の根で `cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | R4・R5・R6（prefix は /usr でなく sidecar、`sudo cmake --install` はシステムを変えるため実行せず `cmake --install` を sidecar prefix で実行）。cwd は各リポジトリの根で一貫（README.md:83-96） |
| "`-DSEKKA_BUILD_DICT=ON` のときだけ辞書を生成し 0444 でインストール" | config | verified | fcitx5-sekka/CMakeLists.txt:57 option OFF、:112 PERMISSIONS OWNER_READ GROUP_READ WORLD_READ |
| "SKK-JISYO.L は固定コミット＋SHA256 で検証、`-DSEKKA_DICT_TOOL`・`-DSEKKA_SKKJISYO_SOURCE`" | config | verified | fcitx5-sekka/CMakeLists.txt:68-85; fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32,36-46 |
| "書き込み可能・壊れている・読めない辞書は通知して飛ばす" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:95-100 WritableRefused、:199 |
| "見つからないときは先頭3件と残りの件数を通知" | feature | verified | fcitx5-sekka/src/sekkadictpath.h:158 kMaxShownSearchLocations = 3 |
| "v1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` は空と同じに扱い、設定ファイルは書き換えない" | config | verified | fcitx5-sekka/src/sekkaconfig.h:59 kLegacyDefaultDictionaryPath、:81 applyLegacyDictionaryPathDefault |
| "設定: 辞書パス 空 / ユーザー辞書パス 空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）/ 変換キー `Control+j`" | config | verified | fcitx5-sekka/src/sekkaconfig.h:34,44,52; fcitx5-sekka/src/sekkadictpath.h:38 kUserDictionaryRelativePath |
| "辞書パスの変更は fcitx5 を再起動せずに反映される" | feature | verified | fcitx5-sekka/src/sekka.cpp:495 SekkaEngine::reloadConfig（:37-44 の注記どおり起動時と同じ経路） |
| "GPL-3.0-or-later" | structure | verified | fcitx5-sekka/LICENSE が存在 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long; same as `Kanji`)" | feature | verified | libsekka/src/conversion.rs:551,571,579; libsekka/tests/uppercase_rescue.rs; R2; R7 |
| "Ctrl-J means three different things depending on the state" | feature | verified | libsekka/src/capi.rs:146,222 |
| "reselection keys Ctrl-A / Ctrl-U / Ctrl-I・Ctrl-K / Ctrl-L / Ctrl-E" | feature | verified | libsekka/src/capi.rs:146-182 |
| "no number labels on the candidates" | feature | verified | fcitx5-sekka/src/sekkacandidatelist.cpp:49,70 |
| "`wi` / `we` give うぃ / うぇ; ゐ / ゑ via `yi` (`wyi`) / `wye`" | feature | verified | libsekka/src/romaji.rs:359-360,507-509 |
| "`/` separator (`Linux/Nihongo` + Ctrl-J → Linux日本語)" | feature | verified | libsekka/tests/slash_separator.rs; R2 slash_separator 18 passed |
| "realtime guide for 30 seconds after Ctrl-J" | feature | verified | libsekka/src/context.rs:337,1021; R2 realtime_guide 14 passed |
| "Ctrl-R word registration; Ctrl-R does nothing with okurigana" | feature | verified | libsekka/src/capi.rs:182,308,509; context.rs:4776 |
| "printable key with Alt is committed without Alt; non-printable keys are forwarded" | feature | verified | fcitx5-sekka/src/sekka.cpp:98-114,162-174; libsekka/src/context.rs:526 |
| "fcitx5 5.1.13 or later; `FCITX_ADDON_FACTORY_V2` also needs 5.1.12" | config | verified | fcitx5-sekka/CMakeLists.txt:17; fcitx5-sekka/src/sekka.cpp:817 |
| "CMake 3.13 or later and a C++20 compiler; gettext; GoogleTest only with `-DENABLE_TEST=ON`" | config | verified | fcitx5-sekka/CMakeLists.txt:1,4,24,41-42 |
| "notifications addon (optional)" | integration | verified | fcitx5-sekka/src/sekka-addon.conf.in.in:13-14 |
| "`cargo cinstall …`; `cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | R4・R5・R6（sidecar prefix、sudo install は未実行）。README.en.md:95-109 で cwd は各リポジトリの根 |
| "only with `-DSEKKA_BUILD_DICT=ON` … installed with mode 0444" | config | verified | fcitx5-sekka/CMakeLists.txt:57,112 |
| "`-DSEKKA_DICT_TOOL`, `-DSEKKA_SKKJISYO_SOURCE`, SHA256 check" | config | verified | fcitx5-sekka/CMakeLists.txt:68-85; fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32,36-46 |
| "writable, broken or unreadable dictionaries are skipped with a notification" | feature | verified | fcitx5-sekka/src/sekkadictpath.cpp:95-100,199 |
| "notification lists the first three and the number of the rest" | feature | verified | fcitx5-sekka/src/sekkadictpath.h:158 |
| "v1.0 default path treated as empty; the config file is not rewritten" | config | verified | fcitx5-sekka/src/sekkaconfig.h:59,81 |
| "settings: dictionary path empty / user dictionary path empty / conversion key `Control+j`" | config | verified | fcitx5-sekka/src/sekkaconfig.h:34,44,52; fcitx5-sekka/src/sekkadictpath.h:38 |
| "a change to the dictionary path takes effect without restarting fcitx5" | feature | verified | fcitx5-sekka/src/sekka.cpp:495 |
| "GPL-3.0-or-later" | structure | verified | fcitx5-sekka/LICENSE |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`2023` → ２０２３ / 2023 / 二〇二三 / 二千二十三、`2023nen` → 二千二十三年" | feature | verified | libsekka/src/context.rs:3785,3840,3876 のテスト; R2 |
| "候補の検索は4段構造（完全一致 / JW 1.0 / SymSpell ≤1 / JW 0.94 以上）" | feature | verified | libsekka/src/fuzzy.rs:13,29 閾値 0.94; libsekka/src/symspell.rs; R2 |
| "不変マスター辞書フォーマット: 単一ファイル・読み取り専用 mmap（`FORMAT_VERSION = 2`）" | structure | verified | libsekka/src/dictionary/dict_format.rs:68; libsekka/src/dictionary/immutable_dict.rs:63 Mmap::map |
| "SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | status | verified | R7 フル辞書生成で `headwords: 175789`、master-dict.db 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド、最後に選んだ通し番号（MRU）" | integration | verified | libsekka/Cargo.toml:22 sled = "0.34"; libsekka/src/dictionary/user_dict.rs:41 last_selected |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | libsekka/Cargo.toml [dependencies] は sled・strsim・serde・serde_json・memmap2・encoding_rs のみ; R7 に e2e/test_no_network.py を含む |
| "`cargo build --release` / `cargo test`（libsekka の根で）" | command | verified | R2（`--offline` 付き） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | R4（prefix は sidecar） |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`、エンコーディング自動判別（UTF-8 → EUC-JP）、`dump`" | command | verified | libsekka/bin/sekka-dict-tool.rs:12,18,34-40 usage; R7 で convert を実行 |
| "生成物は 0444" | feature | verified | libsekka/bin/sekka-dict-tool.rs:340 set_permissions 0o444、:790 テスト; R7 生成物 `-r--r--r--` |
| "v1.3 以前のユーザー辞書は v1.4 の最初の起動で一度だけ自動で移行" | feature | verified | libsekka/src/dictionary/user_dict.rs:12,51-52 plan_migration |
| "移植したファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示" | structure | verified | libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs の先頭6行にそれぞれ 'Kiyoka' |
| "GPL-3.0-or-later" | config | verified | libsekka/Cargo.toml:6; libsekka/LICENSE |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`2023` → ２０２３ / 2023 / 二〇二三 / 二千二十三; `2023nen` → 二千二十三年" | feature | verified | libsekka/src/context.rs:3785,3840,3876; R2 |
| "four-stage search, Jaro-Winkler similarity of at least 0.94" | feature | verified | libsekka/src/fuzzy.rs:13,29; R2 |
| "immutable master dictionary, mmapped (`FORMAT_VERSION = 2`)" | structure | verified | libsekka/src/dictionary/dict_format.rs:68; immutable_dict.rs:63 |
| "The whole of SKK-JISYO.L is 175,789 keys / about 36.6 MB" | status | verified | R7 `headwords: 175789`、36,597,042 バイト |
| "User dictionary: backed by sled, sequence number of the last selection" | integration | verified | libsekka/Cargo.toml:22; libsekka/src/dictionary/user_dict.rs:41 |
| "no communication with an external server during conversion" | feature | verified | libsekka/Cargo.toml [dependencies]; R7（e2e/test_no_network.py） |
| "`cargo build --release` / `cargo test`" | command | verified | R2 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | R4 |
| "`sekka-dict-tool convert … --output …` (UTF-8, then EUC-JP); `dump`" | command | verified | libsekka/bin/sekka-dict-tool.rs:12,18,34-40; R7 |
| "The output is mode 0444" | feature | verified | libsekka/bin/sekka-dict-tool.rs:340,790; R7 |
| "migrated to the new format on the first start of v1.4, exactly once" | feature | verified | libsekka/src/dictionary/user_dict.rs:12,51-52 |
| "ported files carry Kiyoka Nishiyama's copyright in their SPDX headers" | structure | verified | libsekka/src/{kana_romaji,fuzzy,roman_index,symspell,candidate,conversion}.rs 先頭6行 |
| "GPL-3.0-or-later" | config | verified | libsekka/Cargo.toml:6; libsekka/LICENSE |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`sekka-workspace`（private）が canonical、公開は `YuSabo90002/libsekka`・`YuSabo90002/fcitx5-sekka`" | integration | verified | git remote -v → origin github.com/YuSabo90002/sekka-workspace、libsekka-public、fcitx5-sekka-public |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` は公開しない（`.project/` は公開ミラーに出ない）" | structure | verified | tools/mirror.sh:36,45 は `$c:$prefix` のサブツリーの tree だけを commit-tree する |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` とタグ `mirror/<name>`" | structure | verified | git show-ref → refs/heads/pub/libsekka 1f7f0c4、pub/fcitx5-sekka c7aca6e、refs/tags/mirror/{libsekka,fcitx5-sekka} 4dd6b58 |
| "`./tools/mirror.sh <name> [--push]`" | command | verified | tools/mirror.sh:4-5,17-24 usage（push・ブランチ更新を伴うため実行せず静的確認） |
| "スクリプトは … 1本ずつ再生する（メッセージ・author・author date はそのまま）" | integration | stale | tools/mirror.sh:47-51 は `%B`・`%aI` をそのまま使うが、現在の公開履歴 pub/libsekka 8930c24・f7f594b・1f7f0c4（author date 2026-11-26T00:31、英語件名）は対応するモノレポのコミット cf011e8・ac71859・c9cfe7a（2026-11-25、日本語件名 `T002:`・`T001:`・`T004:`）と一致せず、スクリプト以外の手順で作られている（PUBLISHING.md:42-43） |
| "コミットメッセージは英語で書く（公開履歴にそのまま出る）" | config | stale | PUBLISHING.md:56。CLAUDE.md:55 と .specify/memory/constitution.md:39 は「モノレポのコミットメッセージは日本語」と定め、M001 の公開サブツリーを触ったコミット cf011e8・ac71859・c9cfe7a は日本語（git log af0ddd7..HEAD -- libsekka fcitx5-sekka） |
| "`fcitx5-sekka` の CI は libsekka の `v<version>` タグを参照（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）" | integration | verified | fcitx5-sekka/CMakeLists.txt:28 =0.6.0; git ls-remote --tags libsekka-public → refs/tags/v0.6.0 |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "構成: `libsekka/`・`fcitx5-sekka/`・`e2e/`・`tools/`（`tools/mirror.sh`）・`.project/`・`.planning/`・`specs/`" | structure | verified | sidecar の ls → AGENTS.md CLAUDE.md PUBLISHING.md WORKFLOW.md e2e fcitx5-sekka flake.lock flake.nix libsekka specs tools、.project/、.planning/; tools/mirror.sh |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` は shellHook が設定する" | config | verified | flake.nix:60-63 |
| "libsekka: cargo build / cinstall / test / clippy --all-targets -- -D warnings / fmt --check" | command | verified | R1〜R4（`--offline` 付き、sidecar prefix） |
| "fcitx5-sekka: cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON … / build / install / ctest --test-dir" | command | verified | R5・R6 |
| "E2E: `(cd e2e && pytest)`" | command | verified | R7 241 passed, 1 xfailed |
| "全体の検証は `.project/plan/PLAN.md` の Project verify が正" | structure | stale | CLAUDE.md:43。HEAD 4dd6b58 に `.project/plan/` は無い（M001 の PLAN.md は .project/archive/001-double-caps-and-cleanup/plan/ へ移動、M002 は未計画） |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、DISPLAY・WAYLAND_DISPLAY は unset）" | integration | verified | e2e/conftest.py:40,43-48,80,100-139（D-46 の assert）; `dbus-run-session` は e2e/conftest.py:101・test_isolation_invariants.py:24・test_rss_budget.py:27 のコメントにだけ現れる |
| "公開サブツリー内のコードコメントは英語" | structure | verified | `grep -rnP` でコメント行に12文字以上連続する日本語を libsekka/{src,bin,tests}・fcitx5-sekka/{src,test} から探して0件（日本語は英文中の例示の かな だけ、例 libsekka/src/kana_romaji.rs:24,174） |
| "コミットは Conventional Commits（GSD Path が付ける `build:` などの接頭辞は英語のまま）" | config | stale | CLAUDE.md:56。M001 の task 着地コミットの件名は `T001:`〜`T005:`（git log af0ddd7..HEAD）で Conventional Commits の type ではない |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`cargo clippy` 警告ゼロ、`cargo fmt` チェック通過" | command | verified | R1・R3 |
| "`unsafe` は capi.rs に限定、例外は immutable_dict.rs の `Mmap::map`（直前に `// SAFETY:`）" | structure | verified | grep unsafe libsekka/src libsekka/bin → capi.rs 以外は libsekka/src/dictionary/immutable_dict.rs:63 だけ（他はコメント）; その直前 :49 に `// SAFETY:` |
| "C ABI関数は `c_tests/` ディレクトリにCまたはC++でテストを作成（プロジェクト構成の `libsekka/c_tests/`、品質ゲートの「C ABIテスト c_tests/ 全通過」）" | structure | aspirational | constitution.md:54,126-127,241; libsekka/c_tests は HEAD に無く、`git log -- libsekka/c_tests` も空（C ABI は Rust 側の capi.rs 内テストと fcitx5-sekka の GoogleTest で検証） |
| "GoogleTestフレームワークを使用し、`-DGOOGLETEST=on`でビルドする" | config | stale | constitution.md:131; 実際のオプションは fcitx5-sekka/CMakeLists.txt:41 `ENABLE_TEST`（R5 は `-DENABLE_TEST=ON`）。GOOGLETEST の名前は CMakeLists に無い |
| "clang-tidy/clang-format を通過、品質ゲートは CI で強制（フォーマット clang-format、静的解析 clang-tidy 警告ゼロ）" | integration | aspirational | constitution.md:102,237-238; fcitx5-sekka/.clang-format・.clang-tidy はあるが、.github/workflows/ci.yml・fcitx5-sekka/.github/workflows/ci.yml・libsekka/.github/workflows/ci.yml のどれにも clang の手順が無い（grep clang → 0件）。Rust 側の fmt/clippy/build/test は .github/workflows/ci.yml:22-28 で強制 |
| "コンパイラ警告は `-Wall -Wextra -Werror`、`Fcitx5CompilerSettings.cmake` を活用" | config | verified | fcitx5-sekka/CMakeLists.txt:31,33 |
| "fcitx5のテスト基盤を使用した統合テスト" | feature | verified | R6 ctest 85/85 |
| "エンドツーエンド遅延は100ms以下" | status | verified | R7（e2e/test_full_dict_latency.py:57 LATENCY_BUDGET_MS = 100.0 の2本を含む） |
| "メモリ増分45MB以下（指標 VmRSS の差、20語×3周後、`e2e/test_rss_budget.py` が `[RSS]` 行を出す、2026-11-25 実測 40.5〜40.8MB）" | status | verified | R7 `[RSS] 差 = 40772kB（40.8MB）`; e2e/test_rss_budget.py:56 BASELINE_ADDONS = ("keyboard","dbus","dbusfrontend")、:107,170 |
| "起動時間は200msを超えてはならない" | status | verified | R7 に e2e/test_startup_timing.py（Sekka 有無の中央値差 ≤ 10.0ms を assert、:170-171）を含む |
| "関数名 `sekka_` プレフィックス、不透明型 `SekkaXxxFfi`、cbindgen・cargo-c・pkg-config、`pkg_check_modules()`" | integration | verified | libsekka/src/capi.rs の extern "C" fn 30個はすべて `sekka_`; capi.rs:572 SekkaContextFfi、:584 SekkaDictionaryFfi; libsekka/cbindgen.toml; libsekka/Cargo.toml:41,45 [package.metadata.capi]; fcitx5-sekka/CMakeLists.txt:29 |
| "FFI関数は `catch_unwind` でパニックを捕捉" | integration | verified | grep -c catch_unwind libsekka/src/capi.rs → 33（extern "C" fn 30個） |
| "フィーチャーブランチは `###-feature-name`、mainブランチから。mainへの直接プッシュは禁止" | config | stale | constitution.md:217-218; 実際のブランチは gsd-path/M001・gsd-path/M002、既定ブランチは master（.project/STATE.md default_branch: master） |
| "コミットメッセージは Conventional Commits フォーマット（`type: description`）" | config | stale | constitution.md:225-226; M001 の task 着地コミット `T001:`〜`T005:`（git log af0ddd7..HEAD）は type でない |

## Doc: .planning/PROJECT.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "3層テストゲートは `cargo test` lib 452＋bin 21＋統合 35・`ctest` 85・`pytest` 230 passed + 1 xfailed" | status | stale | .planning/PROJECT.md:15; R2 lib 460・bin 21・統合 36（14+3+18+1）、R6 ctest 85、R7 241 passed + 1 xfailed（M001 で増えた） |
| "`libsekka`（Rust `src/` 19,548行）＋`fcitx5-sekka`（C++ `src/` 1,247行 / ヘッダ 806行）＋E2E（Python 11,155行）" | status | stale | .planning/PROJECT.md:15; git ls-files 'libsekka/src/*.rs' の14ファイル → 19,725行、fcitx5-sekka/src/*.cpp 1,247・*.h 806、e2e/*.py → 11,632行 |
| "`sekka_context_set_trigger_key` / `set_fuzzy_threshold` を削除（D-110/D-112）" | structure | verified | grep set_trigger_key\|fuzzy_threshold libsekka/src/capi.rs → 0件 |
| "fcitx5 の下限 5.1.13" | config | verified | fcitx5-sekka/CMakeLists.txt:17 |

## Doc: .planning/STATE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "v1.5 shipped、state_head 50b9c89" | status | verified | git cat-file -t 50b9c89 → commit; git tag -l 'v1*' → v1.0〜v1.5 |
| "次 milestone の計画待ち（/gsd-new-milestone）" | status | stale | .planning/STATE.md:27; GSD Path へ移行済みで M001 は出荷済み（tag milestone/001-double-caps-and-cleanup、.project/STATE.md phase: shipped） |

## Doc: .planning/ROADMAP.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "v1.0〜v1.5 出荷、`milestones/v1.x-ROADMAP.md` にアーカイブ" | status | verified | ls .planning/milestones → v1.0〜v1.5 の ROADMAP/REQUIREMENTS/MILESTONE-AUDIT と v1.x-phases; git tag -l 'v1*' → v1.0〜v1.5 |

## Doc: .planning/MILESTONES.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "各 milestone の Git range（`3d27f24`→`50b9c89` ほか）" | status | verified | 文中の7桁16進22個を git cat-file --batch-check → 21個 commit。残る `b111323` は :73 の VERIFICATION 指紋（`b111323e…`）でコミットではない |

## Doc: .planning/WINDOWS.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "window 2（e2e/test_fuzzy_search.py の Konnitiha xfail）status open" | status | stale | .planning/WINDOWS.md:19; R7 の xfail は `test_脱落_Henkaでは変換が上位5件に含まれる` の1件だけで Konnitiha は通過; 引き渡し todo は .planning/todos/done/symspell-second-layer-for-kunreisiki-fuzzy-match.md へ移動済み |

## Doc: .planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "files: `.planning/phases/09-backspace/09-D155-LOG.md`" | structure | stale | frontmatter files; そのパスは HEAD に無く、現在は .planning/milestones/v1.2-phases/09-backspace/09-D155-LOG.md |

## Doc: specs/001-fcitx5-sekka-impl/plan.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`file_dict.rs`（マスター辞書）・`dictionary_list.in`、ストレージは sled" | structure | stale | plan.md:17-18,76,101; libsekka/src/dictionary/file_dict.rs は HEAD に無い（マスター辞書は immutable_dict.rs の ImmutableFileDict）、fcitx5-sekka/data/ も無い |

## Doc: specs/001-fcitx5-sekka-impl/tasks.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "54/54 タスクが `[x]`" | status | verified | grep -c -- '- [x]' → 54、'- [ ]' → 0 |
| "[x] T042 C ABIに設定関数（sekka_context_set_trigger_key, sekka_context_set_fuzzy_threshold）を追加" | status | stale | tasks.md:124; 両関数は libsekka/src/capi.rs に無い（D-110/D-112 で削除） |

## Doc: specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "契約に挙げた C ABI 関数" | integration | verified | 契約中の `sekka_*` 名24個はすべて libsekka/src/capi.rs の extern "C" fn に存在（comm -23 の差は接頭辞だけの `sekka_` 1件） |

## Doc: specs/001-fcitx5-sekka-impl/data-model.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "マスター辞書=不変フォーマット（mmap、`ImmutableFileDict`）／ユーザー辞書=`sled::Db`" | structure | verified | data-model.md:120; libsekka/src/dictionary/immutable_dict.rs:63; libsekka/src/dictionary/user_dict.rs |

## Doc: specs/001-fcitx5-sekka-impl/quickstart.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`cargo run --bin sekka-dict-tool -- convert …`" | command | verified | quickstart.md:26; libsekka/bin/sekka-dict-tool.rs:34 usage |
| "`cargo test` / `ctest`" | command | verified | R2・R6 |
| "`fcitx5 -r` で再起動し `fcitx5-configtool` で Sekka を有効にする" | command | unverifiable | quickstart.md:83-86; 実デスクトップの fcitx5 を再起動・設定変更することになり、ユーザー制約で禁止。確かめるには利用者が手元で実行する必要がある |

## Descriptive docs

対象外の理由: `.planning/milestones/**`・`.planning/debug/resolved/**`・`.planning/todos/{completed,done}/**`・`.planning/research/**`・`.planning/intel/**`・`.planning/RETROSPECTIVE.md`・`.planning/INGEST-CONFLICTS.md`・`.planning/milestones/v1.2-phases/09-backspace/uat/README.md` は GSD Core 時代の計画・レビュー・実測の記録で、主張は当時の履歴であり現在の製品の主張ではない（ユーザー裁定で `.planning/` は凍結した履歴）。`AGENTS.md`・`WORKFLOW.md`・`.claude/CLAUDE.md` はインストールした GSD Path の契約で、本製品の主張ではない（依存の範囲）。`.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md` は未決の検討メモ、spec-kit の spec.md・research.md・checklists は当初の要求記録で、いずれも現状を主張しない。

- .claude/CLAUDE.md
- .planning/INGEST-CONFLICTS.md
- .planning/RETROSPECTIVE.md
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
- .planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md
- AGENTS.md
- WORKFLOW.md
- specs/001-fcitx5-sekka-impl/checklists/requirements.md
- specs/001-fcitx5-sekka-impl/research.md
- specs/001-fcitx5-sekka-impl/spec.md

## Alignment (alignment mode only)

- **INTENT success criteria**: n/a（Alignment mode no）
- **Done tasks**: n/a
- **SYNTHESIS decisions**: n/a
- **STATE vs frontmatter**: n/a

## User rulings

| Queue # | Ruling | User's words | Planned |
|---------|--------|--------------|---------|
| 1 | fix-code | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q3(a): mirror.sh にコミットごとの英語メッセージ指定を足し、指定の無い非 ASCII メッセージは再生を止める | T001 |
| 2 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q3(a): PUBLISHING.md を「モノレポは日本語、公開は指定した英語メッセージ」に直す | T001 |
| 3 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): CLAUDE.md の PLAN.md 参照を計画の無い期間でも辿れる書き方にする | T001 |
| 4 | fix-code | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q4(a): ルート CI の commitlint が GSD Path の件名を例外として通すようにし、CLAUDE.md に例外を書く | T001 |
| 5 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q5(a): 憲章の c_tests/ を、capi.rs の単体テストと GoogleTest で検証する実態に合わせる | T001 |
| 6 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): 憲章の -DGOOGLETEST=on を -DENABLE_TEST=ON に直す | T001 |
| 7 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q5(a): 憲章の clang-format・clang-tidy を CI ゲートから手元確認へ移す | T001 |
| 8 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q5(a): 憲章の開発ワークフローを gsd-path/M### から PR で master へ、に直す | T001 |
| 9 | fix-doc | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q4(a): 憲章の Conventional Commits に GSD Path の件名の例外を書く | T001 |
| 10 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 11 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 12 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 13 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 14 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 15 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 16 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |
| 17 | accept-drift | 「Q1-Q6: 全部 recommended」（2026-11-26） — Q6(a): `.planning/`・`specs/` は凍結した履歴 | n/a (accept-drift) |

## Remediation queue

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 1 | PUBLISHING.md | "スクリプトは … 1本ずつ再生する（メッセージ・author・author date はそのまま）" | stale | NEEDS-USER | 公開用の英語メッセージをどう作るか（mirror.sh に英語メッセージの指定を足す fix-code か、手作業の手順を文書に書く fix-doc か）を決める。現状のまま `tools/mirror.sh --push` を実行すると日本語のコミットが公開される |
| 2 | PUBLISHING.md | "コミットメッセージは英語で書く（公開履歴にそのまま出る）" | stale | NEEDS-USER | CLAUDE.md・憲章の「モノレポは日本語」と矛盾。#1 と同時に、公開サブツリーを触るコミットの言語規則をどちらに寄せるか決める |
| 3 | CLAUDE.md | "全体の検証は `.project/plan/PLAN.md` の Project verify が正" | stale | fix-doc | 「現在の milestone の `.project/plan/PLAN.md`（出荷後は archive）」のように、計画が無い期間でも辿れる書き方にする |
| 4 | CLAUDE.md | "コミットは Conventional Commits（GSD Path が付ける `build:` などの接頭辞は英語のまま）" | stale | NEEDS-USER | GSD Path の task 着地件名 `T###:` を Conventional Commits の例外として明記するか、件名の形を変えるかを決める |
| 5 | .specify/memory/constitution.md | "C ABI関数は `c_tests/` ディレクトリにCまたはC++でテストを作成（プロジェクト構成の `libsekka/c_tests/`、品質ゲートの「C ABIテスト c_tests/ 全通過」）" | aspirational | NEEDS-USER | `c_tests/` を作る（fix-code）か、C ABI の検証を capi.rs のテストと GoogleTest で行う現状に憲章を合わせる（fix-doc、改訂手続きが要る） |
| 6 | .specify/memory/constitution.md | "GoogleTestフレームワークを使用し、`-DGOOGLETEST=on`でビルドする" | stale | fix-doc | `-DENABLE_TEST=ON` に直す |
| 7 | .specify/memory/constitution.md | "clang-tidy/clang-format を通過、品質ゲートは CI で強制（フォーマット clang-format、静的解析 clang-tidy 警告ゼロ）" | aspirational | NEEDS-USER | CI に clang-format/clang-tidy の手順を足す（fix-code）か、ゲートから外す（fix-doc）かを決める |
| 8 | .specify/memory/constitution.md | "フィーチャーブランチは `###-feature-name`、mainブランチから。mainへの直接プッシュは禁止" | stale | NEEDS-USER | GSD Path の `gsd-path/M###` と既定ブランチ master に合わせて開発ワークフロー節を改訂するか決める |
| 9 | .specify/memory/constitution.md | "コミットメッセージは Conventional Commits フォーマット（`type: description`）" | stale | NEEDS-USER | #4 と同じ裁定で揃える |
| 10 | .planning/PROJECT.md | "3層テストゲートは `cargo test` lib 452＋bin 21＋統合 35・`ctest` 85・`pytest` 230 passed + 1 xfailed" | stale | fix-doc | `.planning/` は凍結した履歴（M001 で accept-drift 裁定済み）。v1.5 時点の値として据え置くのが既定 |
| 11 | .planning/PROJECT.md | "`libsekka`（Rust `src/` 19,548行）＋`fcitx5-sekka`（C++ `src/` 1,247行 / ヘッダ 806行）＋E2E（Python 11,155行）" | stale | fix-doc | 同上（凍結履歴、v1.5 時点の値） |
| 12 | .planning/STATE.md | "次 milestone の計画待ち（/gsd-new-milestone）" | stale | fix-doc | 同上（凍結履歴。M001 で accept-drift 裁定済み） |
| 13 | .planning/WINDOWS.md | "window 2（e2e/test_fuzzy_search.py の Konnitiha xfail）status open" | stale | fix-doc | 同上（凍結履歴。M001 で accept-drift 裁定済み） |
| 14 | .planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md | "files: `.planning/phases/09-backspace/09-D155-LOG.md`" | stale | fix-doc | 凍結履歴として据え置くか、移動後のパスに直す |
| 15 | specs/001-fcitx5-sekka-impl/plan.md | "`file_dict.rs`（マスター辞書）・`dictionary_list.in`、ストレージは sled" | stale | fix-doc | `specs/` は凍結した履歴（M001 で accept-drift 裁定済み） |
| 16 | specs/001-fcitx5-sekka-impl/tasks.md | "[x] T042 C ABIに設定関数（sekka_context_set_trigger_key, sekka_context_set_fuzzy_threshold）を追加" | stale | fix-doc | 同上（凍結履歴） |
| 17 | specs/001-fcitx5-sekka-impl/quickstart.md | "`fcitx5 -r` で再起動し `fcitx5-configtool` で Sekka を有効にする" | unverifiable | fix-doc | 同上（凍結履歴。M001 で accept-drift 裁定済み） |
