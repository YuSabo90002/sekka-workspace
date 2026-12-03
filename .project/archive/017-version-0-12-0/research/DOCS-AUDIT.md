# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M017 の点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar の `nix build`・`nix develop --command …` でのみ実行した。
     brief の指定どおり、前回の監査も changed set も無い扱いなので、引き継いだ行（`unchanged: `）は無く、
     すべての主張を確かめ直した。直近の出荷は M016（release-binaries、`.project/archive/016-release-binaries/`、
     PR #16 の merge `fb8e39b`）。e186de3..fb8e39b で `.project/` 以外に変わったのは 33 ファイル（3729 行の追加、59 行の削除）:
     公開2サブツリーの `flake.nix`（libsekka は `flake.lock` も）・`.github/workflows/nix.yml`・`release.yml`・`.github/release-notes.md`・`packaging/`、
     `fcitx5-sekka/bin/check_libsekka_tag.sh`、README 日英のインストールの節（`libsekka/README.md:56-157`・`README.en.md:67-171`・
     `fcitx5-sekka/README.md:194-322`・`README.en.md:231-366`）とライセンスの節の追記（`fcitx5-sekka/README.md:412-417`・`README.en.md:463-470`）、
     `PUBLISHING.md` のリリースの手順（`:78-88`・`:94-115`・`:122-133`・`:153-156`）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32`（`CACHE STRING`、T007）、
     `e2e/conftest.py`・`e2e/test_nix_package.py`・`e2e/pytest.ini`、`.github/workflows/ci.yml`（`nix` ジョブ）・`.github/ci/e2e.sh`・`.github/ci/packages.sh`、
     ルートの `flake.nix`（pyyaml）、`tools/tests/` の5ファイル。`libsekka/src`・`fcitx5-sekka/src`・`fcitx5-sekka/test`・`CMakeLists.txt`・`Cargo.toml` は変わっていない
     （版は 0.11.0 のまま）。README の行番号は挿入した節の分だけずれたので、前回の監査の行番号を付け直した。
     M016 は未公開: `mirror/*` は `e186de3`（0.11.0）のままで、`git log mirror/libsekka..fb8e39b -- libsekka` → 4件、`mirror/fcitx5-sekka..fb8e39b -- fcitx5-sekka` → 5件。
     CI と可視性・公開の状態・Cachix は `gh`・`curl` の読み取りだけで確かめた。push・tag・fetch・リモートへの書き込み・`cachix use` はしていない。
     M017（版上げ 0.12.0）に向けた注: `libsekka/README.md:66`・`README.en.md:77` の `lib/libsekka.so.0.11` は今は真だが、SONAME は
     `Cargo.toml` の版に従う（`libsekka/.github/workflows/nix.yml:40-46`）ので 0.12.0 で `.so.0.12` になる。`fcitx5-sekka/flake.nix:7` の
     `v0.11.0` と `CMakeLists.txt:28` も一緒に上げないと `bin/check_libsekka_tag.sh` が落ちる（`PUBLISHING.md:153-156`）。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-04
Audited HEAD: fb8e39b8855db53e256b0ce5b0f45c0bc36bbe3a
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 263 |
| stale | 0 |
| aspirational | 14 |
| unverifiable | 2 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 公開2リポジトリの README 日英の新しいインストールの節が、まだ無いものを在るとして書いている。`nix profile install github:YuSabo90002/libsekka`・`…/fcitx5-sekka` と NixOS の設定例は公開側に `flake.nix` が無いので評価できず（`gh api …/contents/flake.nix` → 404、モノレポにも `fcitx5-sekka/flake.lock` が無い）、「CI が Cachix の `sekka` に載せている」は公開側に `nix.yml` が無くキャッシュも空（narinfo → 404）、「`v*` のタグで Release を作り .deb・.rpm を添付する」は公開側に `release.yml` も Release も無い（`gh release list` → 空）。どれもモノレポの中では作ってあり（flake のビルド・E2E・workflow の静的検査は通る）、M016 INTENT が「最初の実際のリリース（版上げと `v0.12.0` の push）は ship と merge の後の手作業」と決めた公開で真になる。ほかの非 verified は憲章 IV の 5ms・1ms の2件だけ（M011 で accept-drift の裁定済み、#9・#10）。

実行した検証（いずれも sidecar、Audited HEAD）:

- M016 の Project verify の連鎖（`.project/archive/016-release-binaries/plan/PLAN.md:5`。サブツリーだけのツリーは `mktemp` の代わりに scratchpad の固定の場所へ `git archive` し、basetemp は `/tmp/inspect-docs-m017-e2e` へ替え、E2E は `-s` を付け、`cargo build --release --offline` を足した）: `nix build ./libsekka --no-link` → `/nix/store/fan8llchsb2gbzp3k572awijhhvgvy29-libsekka-0.11.0`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` → `/nix/store/8zjqcziw1hyknfs68fhg9hbl6vqnr14m-fcitx5-sekka-0.11.0`、`git archive HEAD libsekka fcitx5-sekka` で取り出したツリーの `path:` ビルド2つも成功。`nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 147 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → 警告なし。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`（`sekka>=0.11.0` を満たした）→ `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 120。`(cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/inspect-docs-m017-e2e)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 524.63s（xfail 0）（`test_nix_package.py` の `nixpkg` を含む）。全体 `EXIT=0`（ログは sidecar の外の scratchpad）。
- flake の出力（上の store path を `ls`）: libsekka → `lib/libsekka.so`・`libsekka.so.0.11`・`libsekka.so.0.11.0`・`libsekka.a`・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` → `0.11.0`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool`。fcitx5-sekka → `lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・`share/doc/fcitx5-sekka/DICTIONARY`・`share/metainfo/…`・`share/locale/ja/…`。`./bin/check_libsekka_tag.sh`（`fcitx5-sekka/` で）→ exit 0、`./bin/sekka_version.sh` → `0.11.0`。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,608kB − 21,380kB = 40,228kB（40.2MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 起動時間差 0.212ms（なし 7.463ms・あり 7.675ms の中央値）、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.533ms・最大 0.722ms、`test_full_dict_latency.py` → 中央値 0.605ms（Nihongo、最大 1.181ms）・2.175ms（Kanji、最大 2.559ms）、起動後初回 0.843ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 2.988ms（Kanji）。`[fulldict_db] 生成: 0.36秒 / 36597042バイト`。`test_fuzzy_reselect_order.py` → Henka 変換 位置 3・Jika 時間 19・Shinbu 新聞 2・Setsume 説明 0・Benkyo 勉強 0、候補数は基準線と同じ（270・660・363・95・40）。`test_nix_package.py` → `[nixpkg] 採用した辞書` は flake のパッケージの `share/fcitx5/sekka/master-dict.db`（wrapper の経路でも同じ store path）
- `python3 -B tools/commitlint.py e186de3..97adbee`（M016 の範囲）→ `23 commit subject(s) checked, all accepted`、exit 0。
- GitHub の読み取り（`gh`、読み取りのみ）: `gh pr view 16 --repo YuSabo90002/sekka-workspace --json state,mergedAt,mergeCommit,baseRefName,headRefName,statusCheckRollup` → `MERGED` 2026-12-03T21:53:09Z、merge commit `fb8e39b`、`gsd-path/M016` → `master`、checks 6 件すべて SUCCESS（`Commit Message Lint` 21:36:27Z、`tools tests (mirror.sh, commitlint)` 21:36:39Z、`libsekka (Rust)` 21:37:55Z、`fcitx5-sekka (C++)` 21:40:00Z、`nix (flakes and the packaged e2e)` 21:42:52Z、`e2e (isolated fcitx5)` 21:47:53Z。すべて merge より前）。`gh repo view YuSabo90002/<name> --json visibility` → `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`。公開2リポジトリの先頭は `842cca7`・`4c84138`（`gh api …/commits/master`）、Release は無い（`gh release list` → 空）、`flake.nix` は無い（`gh api …/contents/flake.nix` → 404）、workflow は `.github/workflows/ci.yml` だけ（`gh api …/actions/workflows`）、最新の実行は `CI` success（`gh run list -L 3`）、secret `CACHIX_AUTH_TOKEN` は両方に登録済み（`gh secret list` → 2026-12-03T22:05:56Z・22:06:10Z。値は読めない）。
- Cachix の読み取り（`curl`）: `https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、`https://app.cachix.org/api/v1/cache/sekka` → `isPublic: true`、`uri: https://sekka.cachix.org`、`publicSigningKeys` 1件。sidecar でビルドした2つの store path の narinfo → どちらも 404（まだ何も載っていない）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。
- 公開ミラーの状態: 0.11.0 は公開済み、M016 は未公開。`pub/libsekka` → `842cca7`、`pub/fcitx5-sekka` → `4c84138`、`mirror/*` → `e186de3`（M015 の merge）。`git log mirror/libsekka..fb8e39b -- libsekka` → `f7c42c1`・`176af8b`・`a4fa5f9`・`cfbce84`、`mirror/fcitx5-sekka..fb8e39b -- fcitx5-sekka` → `5e7ecb0`・`176af8b`・`02e126f`・`a4fa5f9`・`cfbce84`。版は `libsekka/Cargo.toml:3`・`fcitx5-sekka/CMakeLists.txt:2`・`:28`・`:29`・`fcitx5-sekka/flake.nix:7` がすべて 0.11.0。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（sidecar の `ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3`（`version = "0.11.0"`）、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`・`hint.rs`、`libsekka/src/dictionary/` が実在。cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 120/120 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 366 passed in 524.63s（xfail 0） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 147 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`・`.project/LESSONS.md`、`.project/archive/001〜016`（`ls .project/archive` → 16 件、最新は `016-release-binaries`）が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた（`sekka>=0.11.0`） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1 (20ddd0171 2026-11-25)）で実行: build Finished、cinstall 成功、test 全通過（lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed）、clippy 警告なし、fmt exit 0。PR #16 の `libsekka (Rust)` は SUCCESS |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 120 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行（`-s`・`-p no:cacheprovider`・`--basetemp=/tmp/inspect-docs-m017-e2e`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 524.63s（xfail 0） |
| "全体の検証は、現在の milestone の `.project/plan/PLAN.md` の Project verify が正…計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（Audited HEAD の STATE は M016 の出荷後、`ls .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/016-release-binaries/plan/PLAN.md:5` に Project verify があり、同じ連鎖（flake のビルド4つ＋M015 の連鎖）を実行して全段 exit 0 |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`・`:786`（隔離 dbus-daemon）、`:101`（servicedir を書かない）、`:45`・`:128`・`:856-857`（HOME・XDG_CONFIG_HOME）、`:81`・`:139-140`・`:847`（DISPLAY 系を unset）。M016 の `e2e/test_nix_package.py` も同じハーネス（`isolated_env`）を通る |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py e186de3..97adbee`（M016 の範囲）→ `23 commit subject(s) checked, all accepted`、exit 0。PR #16 の `Commit Message Lint` は SUCCESS |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 147 passed。0.11.0 の公開の件名は英語（`pub/libsekka` の `842cca7 chore(libsekka): release 0.11.0`、`pub/fcitx5-sekka` の `4c84138 chore(fcitx5-sekka): release 0.11.0`）。モノレポの M016 のコミットは日本語の件名（`f7c42c1`・`cfbce84` ほか） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜016`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | sidecar の `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:2104`（`mod tests {`。M016 で `libsekka/src` は変わっていない） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:`。M016 で足した `libsekka/flake.nix` は Nix で、Rust のコードは足していない |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:914`（直前 `:907-913` に理由）、`:2376`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar で `cargo clippy --offline --all-targets -- -D warnings` → 警告なし。PR #16 の `libsekka (Rust)` は SUCCESS |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も PR #16 で SUCCESS |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:2104` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/selection_keys_test.cpp`・`hint_key_test.cpp`・`basic_test.cpp` ほか、ctest 120/120 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33`・`e2e/test_candidate_paging.py`・`e2e/test_fuzzy_reselect_order.py`・`e2e/test_nix_package.py` 等が通過（366 passed in 524.63s（xfail 0））、CI は `.github/workflows/ci.yml:95-112`（e2e ジョブ。`nixpkg` は `.github/ci/e2e.sh` が除き、`:114-140` の nix ジョブが走らせる）、PR #16 の `e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)` は SUCCESS |
| "本モジュールは、libsekkaから受け取った変換結果を忠実に表示…候補の並び替えやフィルタリング等…をfcitx5-sekka側で行ってはならない" | feature | verified | M016 で `fcitx5-sekka/src` は変わっていない（`git diff --stat e186de3 fb8e39b -- fcitx5-sekka/src` → 空）。fcitx5-sekka は libsekka の選択に従う: `fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:47`・`:172` 以降。候補の順を変える処理は無い。`fcitx5-sekka/test/selection_keys_test.cpp:111`・`:145` 通過 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.h`（`label()`・`layoutHint()` は fcitx5 の CandidateList の override、`:69`・`:73`）。`e2e/test_candidate_ui.py:33`・`:81`・`:110` 通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:663-692`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:40`（`FCITX_CONFIGURATION(`）。`SelectionKeys`・`CandidateLayout`（`:85-95`、`FCITX_CONFIG_ENUM_NAME` `:27`・`FCITX_CONFIG_ENUM_NAME_WITH_I18N` `:37`）も同じ枠組み |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:67-69`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`:140` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:41-52`・`README.en.md:46-57`（選び直しのキーの表）、`README.md:54-67`・`README.en.md:59-76`、Ctrl-J 直後の Ctrl-U・I・K `README.md:68-74`・`README.en.md:78-85`、SandS と sticky shift `README.md:129-159`・`README.en.md:155-188`、ヒントのキー `README.md:161-192`・`README.en.md:190-229`（M016 の挿入はこれより後ろなので行番号は変わらない）。表は実装 `libsekka/src/capi.rs:148-245`（`handle_selecting_key`）と `is_selecting_table_key`（`:262-284`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）は今回すべての標本で 5ms 未満（Ctrl-J 中央値 0.533〜2.175ms・最大 2.559ms、起動後初回 0.843ms、ガイド有りの1打鍵の往復の最大 2.988ms）（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行）。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無い。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体の値（上の行）からは libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 で accept-drift（同 Queue #10） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過。実測の最大は 2.988ms（ガイド有りの1打鍵の往復、`Kanji`） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,608kB − 21,380kB = 40,228kB（40.2MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.212ms（なし 7.463ms・あり 7.675ms の中央値）。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 33 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:767`）・`SekkaDictionaryFfi`（`:800`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:3`（`0.11.0`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`）を cmake が満たした。M016 の flake も cargo-c で `sekka.pc` を出す（`libsekka/flake.nix:51-62`、出力に `lib/pkgconfig/sekka.pc`） |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 33 個に対し `catch_unwind` 36 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `fb8e39b` は「Merge pull request #16 from YuSabo90002/gsd-path/M016」。`gh pr view 16` → `MERGED`、base `master`、head `gsd-path/M016`、merge commit `fb8e39b` |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | verified | `gh pr view 16 --repo YuSabo90002/sekka-workspace --json statusCheckRollup,mergedAt` → 6 件すべて SUCCESS（最後の完了は `e2e (isolated fcitx5)` 21:47:53Z）、mergedAt 2026-12-03T21:53:09Z（すべて merge より前）。Queue #11 は M012 で accept-drift だが、今回も読み取りのみの `gh` で確かめられた |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:10-29`（Rust の4ゲート）、`:31-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:95-112`（e2e）。M016 が足した `:114-140`（nix ジョブ）は表に無い追加のゲートで、表と矛盾しない。同じゲートを sidecar で実行して全通過（release build・fmt・clippy・test・ctest・E2E・commitlint） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | M016 で足した公開サブツリーの文書・設定のコメントは英語: `libsekka/flake.nix:18-19`・`:32-33`、`fcitx5-sekka/flake.nix:5-10`、`libsekka/.github/workflows/nix.yml:3-4`・`:25-27`、`fcitx5-sekka/bin/check_libsekka_tag.sh:2-6`。英語の文書は `README.en.md` 2つのほかに、Release の本文 `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語だけ）がある。憲章が例外として名指しするのは `README.en.md` だけで、Release の本文は憲章に書かれていないが、公開ミラーの利用者に向けた英語の文書という同じ趣旨に当たる |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 12/12・fcitx5-sekka 15/15）、コードフェンス行（22/22・22/22）、表の行（`^\|`: 14/14・44/44）、箇条書きの行（20/20・27/27）が一致。M016 のインストールの節も日英で同じ構成（`tools/tests/test_readme_install.py` が両方を検査、147 passed に含まれる） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | verified | `PUBLISHING.md:3`・`:8-9`。`gh repo view YuSabo90002/<name> --json visibility` → `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`（Queue #12 は M012 で accept-drift だが、読み取りのみの `gh` で確かめられた） |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git diff --quiet e186de3:libsekka pub/libsekka`・`e186de3:fcitx5-sekka pub/fcitx5-sekka` → 差なしで、公開ツリーはサブディレクトリの中身だけ（`e2e`・`.project`・`.planning`・ルートの `flake.nix` を含まない）。M016 で足した `libsekka/flake.nix`・`fcitx5-sekka/flake.nix` はサブツリーの中で、公開する側（ルートの開発用 `flake.nix` とは別） |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | `git show --name-only 43c0c47 ff39480 c1fd4b0 ed78eaf 764f257 2aba5a1 743d762 cc0d463 ad58795 454de72 97adbee`（plan 2件、build 8件、ship 1件）は `.project/` だけ（`.project/` 以外のパスの行 → 0）。`.project/` 以外の 33 ファイルは `T001`〜`T007` のコミットのもの |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `pub/libsekka` → `842cca7`、`pub/fcitx5-sekka` → `4c84138`。公開リポジトリの先頭（`gh api repos/YuSabo90002/<name>/commits/master`）も `842cca76…`・`4c84138b…` で一致。`git rev-list --max-parents=0 pub/libsekka pub/fcitx5-sekka` → `ae9257e`・`e20bfa6` |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | `git rev-parse mirror/libsekka`・`mirror/fcitx5-sekka` → どちらも `e186de3`（M015 の merge。公開中の 0.11.0 の元）。M016 はまだ公開していないので、Audited HEAD `fb8e39b` より前を指すのは正しい |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 147 passed（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過 |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`（`--push` のときだけ push、それ以外は `not pushed`） |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `repository: YuSabo90002/libsekka`、`ref: v${{ steps.sekka.outputs.version }}`）。M016 の `fcitx5-sekka/.github/workflows/release.yml:47-57` も同じタグの libsekka をビルドする。公開 `fcitx5-sekka` の `4c84138` の CI は success（`gh run list --repo YuSabo90002/fcitx5-sekka -L 3`） |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.11.0`）、`fcitx5-sekka/bin/sekka_version.sh` がその行を読む（`./bin/sekka_version.sh` → `0.11.0`）。`:29` の `sekka>=0.11.0`、`libsekka/Cargo.toml:3` の `0.11.0` と一致。公開 `libsekka` の `v0.11.0` タグは `842cca7` |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | 実行 → `mirror/libsekka..fb8e39b -- libsekka` は4件（`f7c42c1`・`176af8b`・`a4fa5f9`・`cfbce84`）、`mirror/fcitx5-sekka..fb8e39b -- fcitx5-sekka` は5件（`5e7ecb0`・`176af8b`・`02e126f`・`a4fa5f9`・`cfbce84`）。M016 の未公開のコミットを正しく挙げる |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v0.*'` → `v0.1.0`〜`v0.6.0` だけで、公開版の `v0.7.0`〜`v0.11.0` はローカルに無い。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける" | config | verified | `PUBLISHING.md:135`。`git tag -l 'v0.*'` に `v0.7`〜`v0.11` は無い（作り直されていない）。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:89-120`。0.11.0 の公開の跡はこの順と合う: `pub/libsekka` の `842cca7` の committer date 2026-12-03T22:26:08+09:00、`pub/fcitx5-sekka` の `4c84138` が 22:26:11、公開側の `v0.11.0` タグは両方にあり、origin の `mirror/*` タグは `e186de3` |
| "最初のリリースの前に、作者が手で次を済ませておく…Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る…auth token を…Actions の secret `CACHIX_AUTH_TOKEN` に登録する" | status | verified | `PUBLISHING.md:78-87`。`https://app.cachix.org/api/v1/cache/sekka` → `isPublic: true`、`githubUsername` は作者のアカウント。`gh secret list --repo YuSabo90002/libsekka`・`…/fcitx5-sekka` → どちらも `CACHIX_AUTH_TOKEN`（2026-12-03T22:05:56Z・22:06:10Z に登録）。token の値はリポジトリに無い（`tools/tests/test_public_workflows.py` の `test_token_only_in_auth_token`・`test_token_not_in_env_or_run` 通過） |
| "secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる" | feature | verified | `PUBLISHING.md:87`。`libsekka/.github/workflows/nix.yml:28-32`・`fcitx5-sekka/.github/workflows/nix.yml:34-38`（`authToken` だけに渡し、`skipPush` は PR のとき）。`cachix/cachix-action` は `authToken` が空なら push を行わない（`nix.yml:25-27` のコメント）。公開側ではまだ走っていない（未公開）ので本番の確認は無い |
| "`fcitx5-sekka/flake.nix` の入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>` で、その版の公開 libsekka に `flake.nix` があってはじめて lock できる（`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る）" | status | verified | `PUBLISHING.md:94-96`。`fcitx5-sekka/flake.nix:7`（`github:YuSabo90002/libsekka/v0.11.0`）、モノレポに `fcitx5-sekka/flake.lock` が無い（`ls` → 無し）、公開 `libsekka` の `v0.11.0`（= master の `842cca7`）に `flake.nix` が無い（`gh api …/contents/flake.nix` → 404） |
| "`nix flake lock ./fcitx5-sekka` / `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` / `git add fcitx5-sekka/flake.lock` / `git commit …`" と "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の `nodes.libsekka.original.ref` が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる" | command | verified | `PUBLISHING.md:104-112`。`fcitx5-sekka/bin/check_libsekka_tag.sh:17-38`（flake.nix のタグ、flake.lock があれば `nodes.<root の libsekka>.original.ref` を比べる）。sidecar で `./bin/check_libsekka_tag.sh` → exit 0（flake.lock が無いので flake.nix だけを比べた）、`tools/tests/test_fcitx5_sekka_flake.py` 通過。`nix flake lock` は公開 libsekka の flake が要るので実行していない（上の行のとおり今は lock できない。手順どおりの順で初めて通る） |
| "`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く…`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | `PUBLISHING.md:122-125`。`libsekka/.github/workflows/nix.yml:5-9`（`master` と `v*`）・`:28-35`、`fcitx5-sekka/.github/workflows/nix.yml:7-9`・`:25`・`:34-41`。`tools/tests/test_public_workflows.py` の `test_nix_triggers`・`test_nix_cachix_push` 通過。手順の記述として workflow と一致する（公開側では未実行） |
| "`release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、`bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…GitHub Release を作って .deb・.rpm と `SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | `PUBLISHING.md:126-129`。`libsekka/.github/workflows/release.yml:14-26`・`:39`・`:71-86`、`fcitx5-sekka/.github/workflows/release.yml:13-30`・`:41`・`:84-100`（`body_path: .github/release-notes.md`）。`tools/tests/test_public_workflows.py` の `test_release_checks_tag_against_version`・`test_release_matrix_images`・`test_release_attaches_packages_and_sums` 通過 |
| "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | feature | verified | `PUBLISHING.md:130-131`。`fcitx5-sekka/.github/workflows/release.yml:73-76`（同じタグの実行を直列化）・`:89-92`（`softprops/action-gh-release@v3` は既存の Release を更新、`overwrite_files` 既定 true）、libsekka も同じ。静的確認（公開側の再実行の実績は無い） |
| "再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの再実行では直らない" | feature | verified | `PUBLISHING.md:132-133`。`fcitx5-sekka/.github/workflows/release.yml:18-19` のコメントと同じ趣旨（GitHub Actions の再実行は元のコミットの workflow を使う） |
| "版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは、`fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ…も同じ版に上げる。一致しないと `fcitx5-sekka/bin/check_libsekka_tag.sh` が落ち、公開側の `nix.yml`・`release.yml` が止まる" | config | verified | `PUBLISHING.md:153-156`。`fcitx5-sekka/bin/check_libsekka_tag.sh:25-26`（不一致で exit 1）、`fcitx5-sekka/.github/workflows/nix.yml:25`・`release.yml:29-30` がそれを呼ぶ。今は `flake.nix:7` の `v0.11.0` と `CMakeLists.txt:28` の `0.11.0` が一致（exit 0） |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL、`gh repo view` で PUBLIC |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造で、本家に準拠する…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/README.md:24-29`。段の構造（完全一致 → JW=1.0 → SymSpell 距離1 → JW≥0.94）は今も本家どおり: `libsekka/src/candidate.rs:60-63`（tier の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs`。M014 が変えたのは SymSpell の段の中のキーの並べ方だけで、段の構造・件数無制限（D-97）は変えていない（その逸脱は `:140` が書いている） |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py` 通過（`[Henka] 変換 の位置 3、候補 270 件`） |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>`…（超）…`>teki`…（的）…`>` を打った時点で、表示中の語は確定する…（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:47`（`AFFIX_MARKER = '>'`）・`:1912`。`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "`>` を含む読みは完全一致と生成候補…だけで引き、あいまい検索はかけない…送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:2058`（`build_affix_candidates`）、`:2218`・`:2239`・`:2259`・`:2339`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と →…Home と End…（テンキーの同じキーも含む）…BackSpace…Delete…ローマ字の打ちかけや変換中にこれらのキーを押すと、次の字を打ったときと同じもの…をまずカーソルの位置に確定し、それから動く" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:586-595`（`registration_cursor_key`: Left/Right/Home/End/Delete と KP_ 版）、`:710-720`（まず `route_key` で外と同じ確定をしてから動く）。`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` は 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml`（sled 依存）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過（lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`（auto: UTF-8 → EUC-JP）、`:381`（convert）。E2E のフル辞書生成が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、E2E が生成した `/tmp/inspect-docs-m017-e2e/full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`（`{}\t{}\t{}`）、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった" | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039`（release 0.5.0）は `last_selected: u64` |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`pub/libsekka` の `8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い（`src/dictionary/mod.rs:29`）。`FORMAT_VERSION = 2` は両版で同じ。旧版バイナリは動かしていない |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama`（`grep -n Kiyoka`） |
| "上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）" | feature | verified | `libsekka/README.md:242`（Queue #15 の fix-doc。M015 T001 `271a0ef` で直した）。移植した6ファイル以外に Kiyoka の SPDX は無い（`grep -rln Kiyoka libsekka/src` → 上の6ファイルだけ）。意図した逸脱: `libsekka/src/context.rs:2272`（「This departs from upstream sekka」）、`libsekka/src/capi.rs:135`（「This differs from upstream Sekka on purpose」）。「0.11.0 から」: その並べ方は公開 0.10.0 の `e2f1545:src/context.rs` に無く（`departs from upstream` → 0 件）、公開 0.11.0 の `pub/libsekka`（`842cca7`）にある（1 件）。`e2e/test_fuzzy_search.py` の `[Henka] 変換 の位置 3、候補 270 件` |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる" | feature | verified | `libsekka/README.md:58-59`。`libsekka/flake.nix:14`・`:69`・`:74-77`（`system = "x86_64-linux"` だけ）、`libsekka/.github/workflows/release.yml:39`（`ubuntu:26.04`・`fedora:44`・`fedora:45`）、`libsekka/packaging/nfpm.yaml:32-53`（x86_64 のパスだけ） |
| "このリポジトリの flake の `packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.11`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`bin/sekka-dict-tool`）。x86_64-linux 以外のシステムには出力が無い" | structure | verified | `libsekka/README.md:65-67`。`libsekka/flake.nix:74-77`。sidecar で `nix build ./libsekka --no-link --print-out-paths` → `/nix/store/fan8llch…-libsekka-0.11.0`、`lib/libsekka.so.0.11`・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` → `0.11.0`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool` が実在。`git archive` で取り出したサブツリーだけの `path:` ビルドも通った。SONAME の `0.11` は `Cargo.toml:3` の版に従うので、版上げで変わる（下の注） |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | aspirational | `libsekka/README.md:69-78`。公開 `libsekka` の `master`（`842cca7` = 0.11.0）に `flake.nix` が無い（`gh api repos/YuSabo90002/libsekka/contents/flake.nix` → 404）。flake は M016 で足したが未公開（`git log mirror/libsekka..fb8e39b -- libsekka` → `f7c42c1`・`176af8b`・`a4fa5f9`・`cfbce84` の4件）。モノレポの中のツリーでは同じビルドが通る（上の行）。公開して初めて真になる（M016 INTENT の Scope out「最初の実際のリリースは ship と merge の後の手作業」） |
| "新しい Nix では `nix profile install` の代わりに `nix profile add` でもよい" | command | verified | `libsekka/README.md:73`。手元の `nix --version` → `nix (Nix) 2.35.6`、`nix profile add --help` が使える |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | integration | aspirational | `libsekka/README.md:85-86`。workflow は `libsekka/.github/workflows/nix.yml:5-9`・`:28-32`（`master` と `v*` の push で `cachix/cachix-action`、`name: sekka`）にあるが未公開: 公開 `libsekka` の workflow は `.github/workflows/ci.yml` だけ（`gh api repos/YuSabo90002/libsekka/actions/workflows`）、実行も `CI` だけ（`gh run list -L 3`）。キャッシュ `sekka` は作られている（`https://app.cachix.org/api/v1/cache/sekka` → `isPublic: true`）が、sidecar でビルドした store path は載っていない（`https://sekka.cachix.org/fan8llchsb2gbzp3k572awijhhvgvy29.narinfo` → 404） |
| "`cachix use sekka`" / "`nix.settings.substituters = [ \"https://sekka.cachix.org\" ];` …公開鍵の値は <https://sekka.cachix.org> のページに出ているものをそのまま写す" | config | verified | `libsekka/README.md:88-100`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、`https://app.cachix.org/api/v1/cache/sekka` → `uri: https://sekka.cachix.org`、`publicSigningKeys` が1つある。`cachix use` は実行していない（手元の Nix の設定を書き換えるため） |
| "自分を Nix の `trusted-users` に足すことや `accept-flake-config` を有効にすることは勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `libsekka/README.md:102-110`。`grep -n nixConfig libsekka/flake.nix` → 0 件。`libsekka/flake.nix:5`（`nixpkgs` は `nixos-26.11`、`libsekka/flake.lock` が固定） |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する…（[Releases](https://github.com/YuSabo90002/libsekka/releases)）" と表（Ubuntu 26.04 LTS `libsekka_<版>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）、"各 Release には…`SHA256SUMS` も付いている" | integration | aspirational | `libsekka/README.md:114-129`。仕組みは在る: `libsekka/.github/workflows/release.yml:5-7`（`v*` のタグだけ）・`:24-26`（`Cargo.toml` の版と照合）・`:39`（3つのコンテナ）・`:71-86`（`SHA256SUMS` と `softprops/action-gh-release@v3`、本文 `.github/release-notes.md`）、`libsekka/packaging/build-packages.sh`（名前の形）。しかし未公開で、公開 `libsekka` に Release は1つも無い（`gh release list --repo YuSabo90002/libsekka` → 空）。最初の Release は `v0.12.0` の公開で作られる予定（M016 INTENT Scope out） |
| "パッケージは共有ライブラリ・`sekka.pc`・C ヘッダ・`sekka-dict-tool` を入れる。マスター辞書は含まない" | structure | verified | `libsekka/README.md:141-142`。`libsekka/packaging/nfpm.yaml:32-53`（`libsekka.so*`・`sekka.pc`・`sekka.h`・`sekka-dict-tool`・`LICENSE`。辞書は無い） |
| "次の版にはパッケージを作らない…Debian 13・12…Ubuntu 24.04・22.04…fcitx5 が 5.1.13 より古い…RHEL 8・9・10…fcitx5 のパッケージが無い…x86_64 以外" | status | verified | `libsekka/README.md:146-156`。`libsekka/.github/workflows/release.yml:39` の matrix はこの3つだけ。範囲は M016 INTENT の裁定 C7（`.project/archive/016-release-binaries/intent/INTENT.md:127`、Ubuntu 26.04 と Fedora 44・45）と一致。`fcitx5-sekka/CMakeLists.txt:17`（`Fcitx5Core 5.1.13`） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The fcitx5 addon lives in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.en.md:7-8`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages, following upstream…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/README.en.md:27-32`。段の構造は本家どおり: `libsekka/src/candidate.rs:60-63`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs`。M014 が変えたのは SymSpell の段の中の並べ方だけ（`:155` が書いている） |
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
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、E2E が生成した `/tmp/inspect-docs-m017-e2e/full-dict0/master-dict.db` は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order" | status | verified | `pub/libsekka` の `8c86faf`（release 0.4.0）`src/dictionary/mod.rs:29` は `frequency`、`8b37039`（release 0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認: 0.5.0 `last_selected` は `#[serde(default)]`、0.4.0 `frequency` は default なし（`pub/libsekka` の `8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目 |
| "No code was ported into the other files. Their conversion behaviour takes upstream as a model, but some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0)." | feature | verified | `libsekka/README.en.md:260`（Queue #16 の fix-doc。M015 T001 `271a0ef` で直した。日本語版 `README.md:242` と同じ内容）。`libsekka/src/context.rs:2272`、`libsekka/src/capi.rs:135`、公開 0.10.0 の `e2f1545` には無く公開 0.11.0 の `842cca7` にある並べ方 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only, through Nix (the flake) or as .deb and .rpm packages on GitHub Releases" | feature | verified | `libsekka/README.en.md:69-70`。`libsekka/flake.nix:14`・`:69`、`libsekka/.github/workflows/release.yml:39` |
| "`packages.x86_64-linux.default` of the flake in this repository provides libsekka (`lib/libsekka.so.0.11`, `lib/pkgconfig/sekka.pc`…`bin/sekka-dict-tool`). There are no outputs for systems other than x86_64-linux." | structure | verified | `libsekka/README.en.md:76-78`。日本語版と同じ確認（sidecar の `nix build ./libsekka` の出力に4つが実在、`pkg-config --modversion sekka` → `0.11.0`） |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | aspirational | `libsekka/README.en.md:80-89`。公開 `libsekka` の `master`（`842cca7`）に `flake.nix` が無い（`gh api …/contents/flake.nix` → 404）。日本語版の行と同じ |
| "On newer Nix, `nix profile add` can be used instead of `nix profile install`" | command | verified | `libsekka/README.en.md:84`。`nix (Nix) 2.35.6` で `nix profile add --help` が使える |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | aspirational | `libsekka/README.en.md:96-97`。`libsekka/.github/workflows/nix.yml:5-9`・`:28-32` は未公開。公開 `libsekka` の workflow は `ci.yml` だけ、`https://sekka.cachix.org/fan8llchsb2gbzp3k572awijhhvgvy29.narinfo` → 404。日本語版の行と同じ |
| "`cachix use sekka`" / "`nix.settings.substituters`…Copy the public key exactly as shown on the <https://sekka.cachix.org> page." | config | verified | `libsekka/README.en.md:98-111`。`https://sekka.cachix.org/nix-cache-info` が応答し、`app.cachix.org/api/v1/cache/sekka` に公開鍵がある |
| "Adding yourself to Nix's `trusted-users` or enabling `accept-flake-config` is not recommended…This flake has no `nixConfig`, so neither is needed." / "The cache only works when the package is built with the nixpkgs pinned by this flake's `flake.lock`" | config | verified | `libsekka/README.en.md:115-122`。`libsekka/flake.nix` に `nixConfig` が無い、`:5` と `libsekka/flake.lock` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | integration | aspirational | `libsekka/README.en.md:126-141`。`libsekka/.github/workflows/release.yml` は未公開、`gh release list --repo YuSabo90002/libsekka` → 空。日本語版の行と同じ |
| "The package installs the shared library, `sekka.pc`, the C header and `sekka-dict-tool`. It does not include the master dictionary" | structure | verified | `libsekka/README.en.md:154-155`。`libsekka/packaging/nfpm.yaml:32-53` |
| "No package is provided for these releases…Debian 13 (trixie) and Debian 12 (bookworm)…Ubuntu 24.04 LTS and Ubuntu 22.04 LTS…RHEL 8, 9 and 10 (including EPEL)…Any architecture other than x86_64." | status | verified | `libsekka/README.en.md:160-168`。`libsekka/.github/workflows/release.yml:39`、`fcitx5-sekka/CMakeLists.txt:17` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 12/12、コードフェンス行 22/22、表の行 14/14、箇条書きの行 20/20 が一致（`grep -c`）。`tools/tests/test_readme_install.py` が日英の両方を検査し、`tools/tests` 147 passed に含まれる |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29` |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `fcitx5-sekka/README.md:14-19`。`e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py` 通過、`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／選び直し中は次のページへ進む） | feature | verified | `fcitx5-sekka/README.md:29-33`。`libsekka/src/capi.rs:175-177`（選び直し中の Ctrl-J・Ctrl-N は `next_page`）。`e2e/test_candidate_ui.py:33`、`e2e/test_candidate_paging.py:451`（SC3）、`e2e/test_config_trigger_key.py:140` 通過 |
| "候補ウィンドウの各候補には、候補を選ぶキー（設定の `SelectionKeys`）のラベルが付く。既定は…`a s d f j k l` で、1ページに7件ずつ…数字（`1 2 3 4 5 6 7 8 9 0`）にすると1ページに10件ずつ" | feature | verified | `fcitx5-sekka/README.md:35-37`。`fcitx5-sekka/src/sekkaconfig.h:26-27`（`"asdfjkl"`・`"1234567890"`）・`:89-90`（既定 `HomeRow`）、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`（ページの件数はキーの数）・`:68-72`（ラベル `a. ` など）、`libsekka/src/context.rs:511-513`（`page_size`）。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`（SC2 既定）・`:390`（SC2 数字で10件）通過 |
| "候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる。ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは（後述）、替えた候補を選び、その候補のあるページを開く" | feature | verified | `fcitx5-sekka/README.md:37-39`（Queue #13 の fix-doc。M014 T002 `c9c16f4` で例外を足した）。普通の Ctrl-J Ctrl-J は先頭（`e2e/test_candidate_paging.py:266` の `page.cursor == 0`）。例外は実装どおり: `libsekka/src/context.rs:1810-1822`（`begin_reselect` は `last.index` を選ぶ）、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`（選んでいる候補のページを出す）、`e2e/test_staged_kana_switch.py:207`（`Kanji` C-j C-k C-j で「カンジ」を選んで開く）通過。同じ README の `:72-73`（「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」）と食い違わない |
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
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/README.md:325`。`fcitx5-sekka/CMakeLists.txt:17`（`find_package(Fcitx5Core 5.1.13 REQUIRED)`） |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | 実行時は任意: `fcitx5-sekka/src/sekka.cpp:663-692`（`notifications()` が null なら何もしない）、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED にしている |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`。E2E の `/tmp/inspect-docs-m017-e2e/cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/README.md:360`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/README.md:363`。`fcitx5-sekka/src/sekkadictpath.cpp:99`（`access(W_OK)`）、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/README.md:366-380`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/README.md:381-382`。`fcitx5-sekka/src/sekkadictpath.h:158`（`kMaxShownSearchLocations = 3`）、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/README.md:383-384`。`fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/README.md:385-388`。`fcitx5-sekka/src/sekkaconfig.h:102`（`kLegacyDefaultDictionaryPath`）・`:124-130`。`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）の `src/sekkaconfig.h:24` が既定値。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空 / 変換キー `Control+j` / SandS OFF / sticky shift のキー 空 / ヒントのキー `semicolon` / 候補を選ぶキー（`SelectionKeys`）`asdfjkl`（1ページ7件）、`1234567890`（1ページ10件）も選べる / 候補の並び（`CandidateLayout`）`Vertical`、`Horizontal` も選べる" | config | verified | `fcitx5-sekka/README.md:394-403`。`fcitx5-sekka/src/sekkaconfig.h:40-96`（`:69` `Control+j`・`:72` `false`・`:77` `fcitx::Key()`・`:84` `semicolon`・`:27`・`:90` `asdfjkl`／`1234567890` 既定 `HomeRow`・`:37`・`:95` `Vertical`／`Horizontal` 既定 `Vertical`）。`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:533`（SC4）通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される…SandS と sticky shift のキー、ヒントのキーの変更も、再起動せずにすぐ効く。候補を選ぶキーと候補の並びの変更は、再起動せずに次に開く候補ウィンドウから効く" | feature | verified | `fcitx5-sekka/README.md:405-407`。`fcitx5-sekka/src/sekka.cpp:540-549`（`reloadConfig` で各文脈に `applyKeyOptions`）・`:314-330`（候補ウィンドウを作るたびに選ぶキーと並びを読み直す）。`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`（SC5）・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:548`（SC4・E9）通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.md:411`、`fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3`（SPDX） |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる。どちらもマスター辞書（`master-dict.db`）を含む" | feature | verified | `fcitx5-sekka/README.md:196-198`。`fcitx5-sekka/flake.nix:15`・`:79-80`（`SEKKA_BUILD_DICT` を on、SKK-JISYO.L は固定ハッシュの取得）・`:103`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:69-70`（`/usr/share/fcitx5/sekka/master-dict.db`） |
| "flake の `packages.x86_64-linux.default` がアドオンと辞書を出す（`lib/fcitx5/sekka.so`、`share/fcitx5/` の `sekka.conf`、`share/fcitx5/sekka/master-dict.db`）。`packages.x86_64-linux.fcitx5-with-sekka` は Sekka を組み込んだ fcitx5" | structure | verified | `fcitx5-sekka/README.md:202-205`。`fcitx5-sekka/flake.nix:108-115`。sidecar で `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` → `/nix/store/8zjqczi…-fcitx5-sekka-0.11.0`、`lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・`share/doc/fcitx5-sekka/DICTIONARY` が実在。`e2e/test_nix_package.py`（パッケージだけを読み込む隔離 fcitx5 で `Kanji` → 漢字、wrapper の経路も）が通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | aspirational | `fcitx5-sekka/README.md:207-218`。公開 `fcitx5-sekka` の `master`（`4c84138` = 0.11.0）に `flake.nix` が無い（`gh api repos/YuSabo90002/fcitx5-sekka/contents/flake.nix` → 404）。さらにモノレポにも `fcitx5-sekka/flake.lock` が無い（`ls` → 無し）。入力 `libsekka` は `github:YuSabo90002/libsekka/v0.11.0`（`fcitx5-sekka/flake.nix:7`）だが公開 `v0.11.0` に flake が無いので、lock は公開の手作業で作る（`PUBLISHING.md:93-115`、M016 INTENT C5） |
| NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | config | aspirational | `fcitx5-sekka/README.md:220-244`。`nixos-26.11` のブランチは在る（`gh api repos/NixOS/nixpkgs/branches/nixos-26.11` → 200）、出力名は `fcitx5-sekka/flake.nix:110` と一致、辞書が `XDG_DATA_DIRS` から見つかることは `e2e/test_nix_package.py` の wrapper の経路で通過。ただし `github:YuSabo90002/fcitx5-sekka` に flake が無いので、この設定は今は評価できない（上の行と同じ理由） |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | integration | aspirational | `fcitx5-sekka/README.md:248-249`。`fcitx5-sekka/.github/workflows/nix.yml:7-9`・`:25`（`check_libsekka_tag.sh`）・`:34-38` は未公開。公開 `fcitx5-sekka` の workflow は `ci.yml` だけ、`https://sekka.cachix.org/8zjqcziw1hyknfs68fhg9hbl6vqnr14m.narinfo` → 404 |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.md:251-263`。`https://sekka.cachix.org/nix-cache-info` が応答、`app.cachix.org/api/v1/cache/sekka` に公開鍵がある |
| "`trusted-users`…`accept-flake-config`…は勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `fcitx5-sekka/README.md:265-273`。`grep -n nixConfig fcitx5-sekka/flake.nix` → 0 件、`fcitx5-sekka/flake.nix:10`（`nixpkgs.follows = "libsekka/nixpkgs"`） |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | integration | aspirational | `fcitx5-sekka/README.md:277-293`。仕組み: `fcitx5-sekka/.github/workflows/release.yml:5-7`・`:20-30`（版と `check_libsekka_tag.sh`）・`:41`・`:84-100`、名前の形は `fcitx5-sekka/packaging/build-packages.sh:21-22`・`:72-78`・`:198-200`。未公開で、公開 `fcitx5-sekka` にも `libsekka` にも Release は無い（`gh release list` → 空） |
| "fcitx5-sekka のパッケージは同じ版の libsekka のパッケージに依存する" | config | verified | `fcitx5-sekka/README.md:286`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`（deb: `libsekka (>= ${SEKKA_LIB_VERSION})`）・`:59-61`（rpm）。`SEKKA_LIB_VERSION` は `bin/sekka_version.sh`（`CMakeLists.txt:28` の `0.11.0`） |
| "辞書は `/usr/share/fcitx5/sekka/master-dict.db` に入り、その出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` に入る" | structure | verified | `fcitx5-sekka/README.md:306-308`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57`・`:69-70`・`:79-80`、`fcitx5-sekka/packaging/LICENSE.dictionary` が実在 |
| "次の版にはパッケージを作らない（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外）" | status | verified | `fcitx5-sekka/README.md:311-319`。`fcitx5-sekka/.github/workflows/release.yml:41`、`fcitx5-sekka/CMakeLists.txt:17` |
| "パッケージ…が含むマスター辞書…は、辞書データ SKK-JISYO.L…から生成した派生物で…GPL-2.0 以降で配る…Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`、.deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | config | verified | `fcitx5-sekka/README.md:413-417`。`fcitx5-sekka/flake.nix:39-58`・`:85`（`DICTIONARY` を 0444 で入れる）・`:99-102`（gpl3Plus と gpl2Plus）、`fcitx5-sekka/packaging/nfpm.yaml:31`（`GPL-3.0-or-later AND GPL-2.0-or-later`）・`:56-57`。sidecar の出力に `share/doc/fcitx5-sekka/DICTIONARY` が実在 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-30`。`e2e/test_uppercase_rescue.py` 通過 |
| "Ctrl-J means three different things depending on the state…during reselection: advance to the next page" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`libsekka/src/capi.rs:175-177`、`e2e/test_candidate_paging.py:451`、`e2e/test_candidate_ui.py:33` 通過 |
| "Each candidate in the candidate window is labeled with a candidate selection key (the `SelectionKeys` setting)…`a s d f j k l`, with 7 candidates per page. With the digits…10 candidates" | feature | verified | `fcitx5-sekka/README.en.md:38-40`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "When the candidate window opens, the first candidate of the first page is selected. The exception is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K right after Ctrl-J placed the first candidate (see below): then the switched candidate is selected and the window opens on the page that holds it." | feature | verified | `fcitx5-sekka/README.en.md:40-44`（Queue #14 の fix-doc。M014 T002 `c9c16f4` で例外を足した。日本語版 `README.md:37-39` と同じ内容）。`libsekka/src/context.rs:1810-1822`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_candidate_paging.py:266`（普通は先頭）・`e2e/test_staged_kana_switch.py:207`（C-k の後の C-j は「カンジ」を選んで開く）通過。同じ README の `:82-83` と食い違わない |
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
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/README.en.md:369`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過（ビルド時はヘッダパッケージが `fcitx5-sekka/CMakeLists.txt:22` で REQUIRED） |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…pinned to a fixed commit and verified by SHA256…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`、E2E の `/tmp/inspect-docs-m017-e2e/cmake-install0/share/fcitx5/sekka/master-dict.db` が `-r--r--r--`（36,597,042 バイト） |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/README.en.md:405`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/README.en.md:408`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/README.en.md:413-426`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/README.en.md:427`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/README.en.md:433`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`、`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）`src/sekkaconfig.h:24`、`e2e/test_dictionary_search.py:294` 通過 |
| "Dictionary path empty / User dictionary path empty / Conversion key `Control+j` / SandS off / Sticky shift key empty / Hint key `semicolon` / Candidate selection keys (`SelectionKeys`) `asdfjkl` (7 per page), `1234567890` (10 per page) / Candidate layout (`CandidateLayout`) `Vertical`, `Horizontal`" | config | verified | `fcitx5-sekka/README.en.md:444-453`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:37`・`:40-96`、`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`（SC5）・`e2e/test_candidate_paging.py:533`（SC4）通過 |
| "A change to the dictionary path takes effect without restarting fcitx5…Changes to SandS, the sticky shift key and the hint key also take effect at once…Changes to the candidate selection keys and the candidate layout take effect from the next candidate window, without a restart." | feature | verified | `fcitx5-sekka/README.en.md:455-458`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`、`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`・`e2e/test_candidate_paging.py:548`（SC4・E9）通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.en.md:462`、`fcitx5-sekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only…Both include the master dictionary (`master-dict.db`)" | feature | verified | `fcitx5-sekka/README.en.md:233-235`。`fcitx5-sekka/flake.nix:79-80`、`fcitx5-sekka/packaging/nfpm.yaml:46-47` |
| "`packages.x86_64-linux.default` of the flake in this repository provides the addon and the dictionary…`packages.x86_64-linux.fcitx5-with-sekka` is fcitx5 with Sekka built in" | structure | verified | `fcitx5-sekka/README.en.md:239-243`。`fcitx5-sekka/flake.nix:108-115`、sidecar の `nix build` の出力（日本語版の行と同じ）、`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | aspirational | `fcitx5-sekka/README.en.md:245-256`。公開 `fcitx5-sekka` に `flake.nix` が無い（404）、モノレポに `fcitx5-sekka/flake.lock` が無い。日本語版の行と同じ |
| NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | config | aspirational | `fcitx5-sekka/README.en.md:258-284`。日本語版の行と同じ（`nixos-26.11` は在るが、公開 flake が無いので今は評価できない） |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | aspirational | `fcitx5-sekka/README.en.md:288-289`。`fcitx5-sekka/.github/workflows/nix.yml` は未公開、narinfo → 404。日本語版の行と同じ |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.en.md:291-303`。キャッシュ `sekka` と公開鍵が在る |
| "Adding yourself to Nix's `trusted-users` or enabling `accept-flake-config` is not recommended…This flake has no `nixConfig`" / "The cache only works when the package is built with the nixpkgs pinned by this flake's `flake.lock`" | config | verified | `fcitx5-sekka/README.en.md:307-314`。`fcitx5-sekka/flake.nix` に `nixConfig` が無い、`:10` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | integration | aspirational | `fcitx5-sekka/README.en.md:318-333`。`fcitx5-sekka/.github/workflows/release.yml` は未公開、Release は無い。日本語版の行と同じ |
| "The fcitx5-sekka package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/README.en.md:328`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The dictionary is installed at `/usr/share/fcitx5/sekka/master-dict.db`, and its source and license at `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | `fcitx5-sekka/README.en.md:349-351`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57` |
| "No package is provided for these releases"（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外） | status | verified | `fcitx5-sekka/README.en.md:355-362`。`fcitx5-sekka/.github/workflows/release.yml:41` |
| "The master dictionary `master-dict.db` included in the packages…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…`share/doc/fcitx5-sekka/DICTIONARY`…`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | config | verified | `fcitx5-sekka/README.en.md:464-470`。`fcitx5-sekka/flake.nix:39-58`・`:85`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 15/15、コードフェンス行 22/22、表の行 44/44、箇条書きの行 27/27 が一致（`grep -c`）。`tools/tests/test_readme_install.py` が日英の両方を検査（147 passed に含まれる） |

## Doc: libsekka/.github/release-notes.md

<!-- 公開 libsekka の GitHub Release の本文（`libsekka/.github/workflows/release.yml:82` の `body_path`）。Release はまだ1つも無いので、
     本文の主張は「この本文が付く Release」についてのものとして、workflow とパッケージの作り方に照らして確かめた。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka is the Sekka kana-kanji conversion library (shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command). It is licensed under GPL-3.0-or-later." | structure | verified | `libsekka/.github/release-notes.md:1`。`libsekka/packaging/nfpm.yaml:27`（`license: GPL-3.0-or-later`）・`:32-53`（`libsekka.so*`・`sekka.pc`・`sekka.h`・`sekka-dict-tool`） |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own libraries." | feature | verified | `libsekka/.github/release-notes.md:5`。`libsekka/.github/workflows/release.yml:31-39`（`container: ${{ matrix.image }}`、`ubuntu:26.04`・`fedora:44`・`fedora:45`）、`libsekka/packaging/build-packages.sh:146-148`（`_amd64.deb`・`.x86_64.rpm`） |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install`・`sudo dnf install` の例 | structure | verified | `libsekka/.github/release-notes.md:7-18`。`libsekka/packaging/build-packages.sh:14-15`・`:59`・`:64`・`:146-148` が同じ名前を作る（M016 T003 がコンテナで作った） |
| "The packages are not signed and are not served from a package repository…Check the downloads against the attached `SHA256SUMS`" | feature | verified | `libsekka/.github/release-notes.md:20-24`。`libsekka/packaging/` に署名の設定が無い（`grep -rni sign` → 0 件）、`libsekka/.github/workflows/release.yml:71-86`（`SHA256SUMS` を作って添付） |
| "install the fcitx5-sekka package of the same release from the fcitx5-sekka Releases as well; it depends on this package" | config | verified | `libsekka/.github/release-notes.md:26`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`（`libsekka (>= ${SEKKA_LIB_VERSION})`） |
| "No package is provided for these releases…Debian 13 (trixie) and Debian 12 (bookworm)…Ubuntu 24.04 LTS and Ubuntu 22.04 LTS…RHEL 8, 9 and 10 (including EPEL)…Any architecture other than x86_64." / "On Nix and NixOS, use the flake in this repository" | status | verified | `libsekka/.github/release-notes.md:28-37`。matrix は3つだけ（`release.yml:39`）、`fcitx5-sekka/CMakeLists.txt:17`（5.1.13）。flake は `libsekka/flake.nix`（Release を作るタグのツリーに入る） |

## Doc: fcitx5-sekka/.github/release-notes.md

<!-- 公開 fcitx5-sekka の GitHub Release の本文（`fcitx5-sekka/.github/workflows/release.yml:95`）。上と同じ扱い。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The packages contain the addon and the master dictionary generated from SKK-JISYO.L." | structure | verified | `fcitx5-sekka/.github/release-notes.md:1`。`fcitx5-sekka/packaging/nfpm.yaml:40-57`（`sekka.so`・2つの `sekka.conf`・`master-dict.db`・`LICENSE.dictionary`） |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own fcitx5 (5.1.13 or later is required)." | feature | verified | `fcitx5-sekka/.github/release-notes.md:5`。`fcitx5-sekka/.github/workflows/release.yml:32-41`、`fcitx5-sekka/CMakeLists.txt:17` |
| 表（`fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb`／`fcitx5-sekka-<version>-1.fc44・fc45.x86_64.rpm`）と、libsekka と一緒に入れる例 | structure | verified | `fcitx5-sekka/.github/release-notes.md:7-18`。`fcitx5-sekka/packaging/build-packages.sh:21-22`・`:72-78`・`:198-200` |
| "Each package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/.github/release-notes.md:13`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The packages are not signed and are not served from a package repository…`SHA256SUMS`" | feature | verified | `fcitx5-sekka/.github/release-notes.md:22-26`。`fcitx5-sekka/packaging/` に署名の設定が無い、`fcitx5-sekka/.github/workflows/release.yml:84-99` |
| "No package is provided for these releases"（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外）/ "On Nix and NixOS, use the flake in this repository" | status | verified | `fcitx5-sekka/.github/release-notes.md:28-37`。`release.yml:41`、`fcitx5-sekka/flake.nix` |
| "The fcitx5 addon is licensed under GPL-3.0-or-later." / "The master dictionary (`/usr/share/fcitx5/sekka/master-dict.db`)…is a derived work of SKK-JISYO.L…GPL-2.0-or-later. The packages install the source and license of the dictionary as `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`." | config | verified | `fcitx5-sekka/.github/release-notes.md:39-43`。`fcitx5-sekka/packaging/nfpm.yaml:31`（`GPL-3.0-or-later AND GPL-2.0-or-later`）・`:46-47`・`:56-57`、`fcitx5-sekka/packaging/LICENSE.dictionary` が実在、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30`（固定コミット）。`tools/tests/test_public_workflows.py` の `test_fcitx5_sekka_release_notes_dictionary_license` 通過 |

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
     下の8行は、直前の監査（`.project/archive/016-release-binaries/research/DOCS-AUDIT.md` の User rulings、Queue # 9〜16）を
     そのまま写した履歴。同じ主張が再び現れたら同じ番号と同じ裁定を保つ。
     #9・#10 の主張（憲章 IV の 5ms・1ms）は今回も unverifiable なので、accept-drift の裁定のまま Remediation queue に残した。
     #11・#12 の主張は今回も読み取りのみの `gh` で verified。#13〜#16 は直っていて verified なので Remediation queue には出していない。
     新しい食い違い（M016 のインストールの節の、公開前の主張）は #17 以降。 -->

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
| 17 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 18 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 19 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 20 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 21 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 22 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 23 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 24 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 25 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 26 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 27 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 28 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 29 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 30 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |

## Remediation queue

<!-- #17〜#30 は M016 で足したインストールの節のうち、公開してはじめて真になる主張（公開側の flake・Cachix・Release）。
     M016 INTENT は最初の実際のリリース（版上げと `v0.12.0` の push）を ship と merge の後の手作業と決めているので、
     文書の誤りではなく公開の順序の問題。どちらを正とするか（M017 で公開まで行う／公開まで accept-drift）はユーザーが決める。 -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。主張は変わらず再び現れたので同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 17 | libsekka/README.md | "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | aspirational | NEEDS-USER | 公開（`PUBLISHING.md:89-120`。libsekka の `v0.12.0` の後に `fcitx5-sekka/flake.lock` を作る手作業を含む）で公開側に flake が載ると真になる。M017（版上げ）でその公開まで行うか、公開までの間 accept-drift にするかを決める |
| 18 | libsekka/README.md | "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | aspirational | NEEDS-USER | 公開後の最初の `master`・`v*` の push で `nix.yml` が走り、キャッシュ `sekka` に載ると真になる（secret は登録済み）。公開まで accept-drift にするか、公開を M017 に入れるかを決める |
| 19 | libsekka/README.md | "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する…（[Releases](https://github.com/YuSabo90002/libsekka/releases)）" と表（Ubuntu 26.04 LTS `libsekka_<版>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）、"各 Release には…`SHA256SUMS` も付いている" | aspirational | NEEDS-USER | 公開 libsekka・fcitx5-sekka に `v0.12.0` を push すると `release.yml` が Release を作り添付すると真になる。公開を M017 に入れるか、公開まで accept-drift にするかを決める |
| 20 | libsekka/README.en.md | "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | aspirational | NEEDS-USER | 公開（`PUBLISHING.md:89-120`。libsekka の `v0.12.0` の後に `fcitx5-sekka/flake.lock` を作る手作業を含む）で公開側に flake が載ると真になる。M017（版上げ）でその公開まで行うか、公開までの間 accept-drift にするかを決める |
| 21 | libsekka/README.en.md | "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | aspirational | NEEDS-USER | 公開後の最初の `master`・`v*` の push で `nix.yml` が走り、キャッシュ `sekka` に載ると真になる（secret は登録済み）。公開まで accept-drift にするか、公開を M017 に入れるかを決める |
| 22 | libsekka/README.en.md | "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | aspirational | NEEDS-USER | 公開 libsekka・fcitx5-sekka に `v0.12.0` を push すると `release.yml` が Release を作り添付すると真になる。公開を M017 に入れるか、公開まで accept-drift にするかを決める |
| 23 | fcitx5-sekka/README.md | "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | aspirational | NEEDS-USER | 公開（`PUBLISHING.md:89-120`。libsekka の `v0.12.0` の後に `fcitx5-sekka/flake.lock` を作る手作業を含む）で公開側に flake が載ると真になる。M017（版上げ）でその公開まで行うか、公開までの間 accept-drift にするかを決める |
| 24 | fcitx5-sekka/README.md | NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | aspirational | NEEDS-USER | 上の行と同じ。公開 fcitx5-sekka に flake と flake.lock が載ると評価できるようになる |
| 25 | fcitx5-sekka/README.md | "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | aspirational | NEEDS-USER | 公開後の最初の `master`・`v*` の push で `nix.yml` が走り、キャッシュ `sekka` に載ると真になる（secret は登録済み）。公開まで accept-drift にするか、公開を M017 に入れるかを決める |
| 26 | fcitx5-sekka/README.md | "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | aspirational | NEEDS-USER | 公開 libsekka・fcitx5-sekka に `v0.12.0` を push すると `release.yml` が Release を作り添付すると真になる。公開を M017 に入れるか、公開まで accept-drift にするかを決める |
| 27 | fcitx5-sekka/README.en.md | "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | aspirational | NEEDS-USER | 公開（`PUBLISHING.md:89-120`。libsekka の `v0.12.0` の後に `fcitx5-sekka/flake.lock` を作る手作業を含む）で公開側に flake が載ると真になる。M017（版上げ）でその公開まで行うか、公開までの間 accept-drift にするかを決める |
| 28 | fcitx5-sekka/README.en.md | NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | aspirational | NEEDS-USER | 上の行と同じ。公開 fcitx5-sekka に flake と flake.lock が載ると評価できるようになる |
| 29 | fcitx5-sekka/README.en.md | "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | aspirational | NEEDS-USER | 公開後の最初の `master`・`v*` の push で `nix.yml` が走り、キャッシュ `sekka` に載ると真になる（secret は登録済み）。公開まで accept-drift にするか、公開を M017 に入れるかを決める |
| 30 | fcitx5-sekka/README.en.md | "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | aspirational | NEEDS-USER | 公開 libsekka・fcitx5-sekka に `v0.12.0` を push すると `release.yml` が Release を作り添付すると真になる。公開を M017 に入れるか、公開まで accept-drift にするかを決める |
