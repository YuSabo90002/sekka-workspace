# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M018 の点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar の `nix build`・`nix develop --command …` でのみ実行した。
     brief の指定どおり前回の監査も changed set も無い扱いなので、引き継いだ行（`unchanged: `）は無く、すべての主張を確かめ直した。
     直近の出荷は M017（version-0-12-0、`.project/archive/017-version-0-12-0/`、PR #17 の merge `367335d`）。fb8e39b..367335d で
     `.project/` 以外に変わったのは9ファイル（12行の追加・11行の削除）: `libsekka/Cargo.toml`・`Cargo.lock`（版 0.12.0）、`fcitx5-sekka/CMakeLists.txt`
     （`:2`・`:28`・`:29` を 0.12.0）、`fcitx5-sekka/flake.nix:7`（`v0.12.0`）、`fcitx5-sekka/packaging/nfpm.yaml`、metainfo に 0.12.0 の release、
     `.github/ci/packages.sh`（`libsekka.so.0.12`）、`libsekka/README.md:66`・`README.en.md:77`（`lib/libsekka.so.0.12`）。README の他の行番号は変わっていない。
     `libsekka/src`・`libsekka/bin`・`fcitx5-sekka/src`・`fcitx5-sekka/test`・`e2e`・`tools` は変わっていない（`git diff --stat fb8e39b 367335d -- …` → 空）。
     公開の状態（orchestrator の文脈と `gh` の読み取りで確かめた）: 公開 libsekka は v0.12.0 を公開済み（master `e6c8133`、タグ `v0.12.0`、
     GitHub Release とパッケージ）。公開 fcitx5-sekka は v0.11.0（`4c84138`）のままで、モノレポに `fcitx5-sekka/flake.lock` はまだ無い。
     前回の裁定 #17〜#30（M017 の「3. (a)」、公開まで accept-drift）を、公開済みの libsekka に照らして確かめ直し、今の判定を記した。
     push・tag・fetch・リモートへの書き込み・`cachix use`・`nix profile install` はしていない。`fcitx5-sekka/flake.lock` はモノレポに作っていない
     （lock の可否は scratchpad に `git archive` で取り出した fcitx5-sekka のツリーでだけ確かめた）。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-04
Audited HEAD: 367335dfd1f3f58070536f82555a7f0838bb41df
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 263 |
| stale | 8 |
| aspirational | 11 |
| unverifiable | 3 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 公開 libsekka の README 日英は「公開リポジトリの CI は `master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka` に載せている」と書くが、v0.12.0 の公開で走った `nix.yml`（`v0.12.0` と `master` の両方、どちらも再実行の attempt 2 が success）は Cachix への push が1件残らず `403 Forbidden`（"You're not authorized to access binary cache sekka."）で拒まれ、ジョブは緑のまま終わっている。キャッシュは空（公開 flake の出力 `6zfy9qi35kmkh6rcl09fbd9yd4yzijyk-libsekka-0.12.0` の narinfo → 404）。`CACHIX_AUTH_TOKEN` は「push できる token」（`PUBLISHING.md:82`）になっていない。次点は、Release の .deb の名前: 文書は `libsekka_<版>-1~ubuntu26.04_amd64.deb` と書くが、GitHub は添付の `~` を `.` に替え、実物は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`。workflow が作る `SHA256SUMS` と Release の本文は `~` の名前のままなので、orchestrator が v0.12.0 の Release の `SHA256SUMS` と本文を手で差し替えた。モノレポの `libsekka/.github/release-notes.md` は `~` のままで、同じタグの再実行や次の版で同じ食い違いが再び出る。

実行した検証（いずれも sidecar、Audited HEAD）:

- M017 の Project verify の連鎖（`.project/archive/017-version-0-12-0/plan/PLAN.md:5`。サブツリーだけのツリーは `mktemp` の代わりに scratchpad の固定の場所へ `git archive` し、basetemp は `/tmp/inspect-docs-m018-e2e` へ替え、E2E は `-s` を付け、`cargo build --release --offline` と `check_libsekka_tag.sh`・`sekka_version.sh` を足した）: `nix build ./libsekka --no-link` → `/nix/store/6zfy9qi35kmkh6rcl09fbd9yd4yzijyk-libsekka-0.12.0`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` → `/nix/store/zsfsq1lj396jj53rdrpm6z7pz5dz8ggj-fcitx5-sekka-0.12.0`、`git archive HEAD libsekka fcitx5-sekka` で取り出したツリーの `path:` ビルド2つも成功。`nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 147 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → 警告なし。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`（`sekka>=0.12.0` を満たした）→ `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 120。`./bin/check_libsekka_tag.sh`（`fcitx5-sekka/` で）→ exit 0、`./bin/sekka_version.sh` → `0.12.0`。`(cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/inspect-docs-m018-e2e)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 524.79s (0:08:44)（xfail 0）。全体 `EXIT=0`（ログは sidecar の外の scratchpad）。
- flake の出力（上の store path を `ls`）: libsekka → `lib/libsekka.so`・`libsekka.so.0.12`・`libsekka.so.0.12.0`・`libsekka.a`・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` → `0.12.0`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool`。fcitx5-sekka → `lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・`share/doc/fcitx5-sekka/DICTIONARY`。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,600kB − 21,380kB = 40,220kB（40.2MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 起動時間差 0.147ms（なし 7.279ms・あり 7.426ms の中央値）、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.563ms・最大 0.737ms、`test_full_dict_latency.py` → 中央値 0.695ms（Nihongo、最大 1.013ms）・1.955ms（Kanji、最大 2.319ms）、起動後初回 0.773ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 2.928ms（Kanji）。`[fulldict_db] 生成: 0.36秒 / 36597042バイト`。`test_fuzzy_reselect_order.py` → Henka 変換 位置 3・Jika 時間 19・Shinbu 新聞 2・Setsume 説明 0・Benkyo 勉強 0、候補数は基準線と同じ（270・660・363・95・40）。`test_nix_package.py` → `[nixpkg] 採用した辞書` は flake のパッケージ `zsfsq1lj…-fcitx5-sekka-0.12.0` の `share/fcitx5/sekka/master-dict.db`（wrapper の経路でも同じ store path）
- 公開 flake: `nix eval --raw github:YuSabo90002/libsekka/v0.12.0#packages.x86_64-linux.default.outPath` と `github:YuSabo90002/libsekka#…`（master）→ どちらも `/nix/store/6zfy9qi35kmkh6rcl09fbd9yd4yzijyk-libsekka-0.12.0`（sidecar の `nix build ./libsekka` と同じ store path、つまり同じ derivation をビルドした）。`nix flake metadata github:YuSabo90002/libsekka/v0.12.0` → Revision `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`。fcitx5-sekka の lock: scratchpad に `git archive HEAD fcitx5-sekka` で取り出したツリーで `nix flake lock "path:…"` → 入力 `libsekka` は `{'ref': 'v0.12.0', …}`、locked rev `e6c8133…`、`./bin/check_libsekka_tag.sh` → exit 0、出力の outPath は `/nix/store/d48frzn8xmrmxlrxb8p40vh9ja9gbj22-fcitx5-sekka-0.12.0`（ビルドはしていない）。モノレポの `fcitx5-sekka/flake.lock` は作っていない。
- `python3 -B tools/commitlint.py fb8e39b..f6cdcb2`（M017 の範囲）→ `7 commit subject(s) checked, all accepted`、exit 0。
- GitHub の読み取り（`gh`、読み取りのみ）: `gh pr view 17 --repo YuSabo90002/sekka-workspace` → `MERGED` 2026-12-03T23:30:29Z、merge commit `367335d`、`gsd-path/M017` → `master`、checks 6 件すべて SUCCESS（最後の完了は `e2e (isolated fcitx5)` 23:28:59Z。すべて merge より前）。公開 libsekka: 先頭 `e6c8133 chore(libsekka): release 0.12.0`、`flake.nix`・`flake.lock` あり、workflow は `ci.yml`・`nix.yml`・`release.yml`、タグ `v0.12.0` → `e6c8133`、Release `libsekka v0.12.0`（Latest、2026-12-03T23:38:06Z）の添付は `libsekka-0.12.0-1.fc44.x86_64.rpm`・`libsekka-0.12.0-1.fc45.x86_64.rpm`・`libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`SHA256SUMS`。実行: `Release` v0.12.0 success（attempt 1）、`Nix` v0.12.0 と master は success（どちらも attempt 2）、`CI` master success。`Nix` v0.12.0 の attempt 1 は failure で、`libsekka> test dictionary::user_dict::tests::opening_skips_an_unparseable_value_when_rebuilding_the_sequence ... FAILED`（`src/dictionary/user_dict.rs:942:51`、`could not acquire lock on "/build/.tmp…/test_user_dict/db": … WouldBlock`）。公開 fcitx5-sekka: 先頭 `4c84138 chore(fcitx5-sekka): release 0.11.0`、`flake.nix`・`flake.lock` → 404、workflow は `ci.yml` だけ、Release は無い、最新のタグ `v0.11.0`。
- Cachix の読み取り（`curl`・`gh run view --log`）: `https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、`https://app.cachix.org/api/v1/cache/sekka` → `isPublic: true`、`publicSigningKeys` 1件。公開 libsekka の `Nix` の実行 47228898954（v0.12.0、attempt 2）のログ: `Post Run cachix/cachix-action@v17` の `Pushing /nix/store/…` 31 件すべてに `FailureResponse … Status {statusCode = 403, statusMessage = "Forbidden"} … "You're not authorized to access binary cache sekka."`（`6zfy9qi35…-libsekka-0.12.0` の push も同じ）、実行 47228889203（master、attempt 2）も 403 が 34 行。narinfo: `6zfy9qi35kmkh6rcl09fbd9yd4yzijyk` → 404、`zsfsq1lj396jj53rdrpm6z7pz5dz8ggj` → 404。
- Release の添付の検証: `gh release download v0.12.0 --repo YuSabo90002/libsekka` → `sha256sum -c SHA256SUMS` が3つとも OK（orchestrator が差し替えた `.` の名前の `SHA256SUMS`）。.deb の control は `Package: libsekka`・`Version: 0.12.0-1~ubuntu26.04`（パッケージの版は `~` のまま、添付のファイル名だけが `.`）。Release の本文の表と `apt install` の例は `libsekka_<version>-1.ubuntu26.04_amd64.deb`（モノレポの `libsekka/.github/release-notes.md:9`・`:16` は `~`）。
- 公開ミラーの状態: `pub/libsekka` → `e6c8133`（公開 master と一致）、`pub/fcitx5-sekka` → `4c84138`。ローカルの `mirror/libsekka` → `367335d`、`mirror/fcitx5-sekka` → `e186de3`、origin の `refs/tags/mirror/*` は2つとも `e186de3`（`git ls-remote`）。`git diff --quiet 367335d:libsekka pub/libsekka` → 差なし。`git log mirror/fcitx5-sekka..367335d -- fcitx5-sekka` → `b9fc664`・`cfbce84`・`a4fa5f9`・`02e126f`・`176af8b`・`5e7ecb0` の6件（未公開）。PUBLISHING の手順では libsekka の 2（タグ）まで済み、2 と 3 の間の lock、3〜5 が残る。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（sidecar の `ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3`（`version = "0.12.0"`）、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`・`hint.rs`、`libsekka/src/dictionary/` が実在。cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 120/120 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 366 passed in 524.79s (0:08:44)（xfail 0） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 147 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | `.project/STATE.md`・`.project/LESSONS.md`、`.project/archive/001〜017`（`ls .project/archive \| wc -l` → 17、最新は `017-version-0-12-0`）が実在 |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた（`sekka>=0.12.0`） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1）で実行: build Finished、cinstall 成功、test 全通過（lib 568 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed）、clippy 警告なし、fmt exit 0。PR #17 の `libsekka (Rust)` は SUCCESS |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 120 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行（`-s`・`-p no:cacheprovider`・`--basetemp=/tmp/inspect-docs-m018-e2e`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 524.79s (0:08:44)（xfail 0） |
| "全体の検証は、現在の milestone の `.project/plan/PLAN.md` の Project verify が正…計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（`ls .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/017-version-0-12-0/plan/PLAN.md:5` に Project verify があり、同じ連鎖を実行して全段 `EXIT=0` |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`・`:786`（隔離 dbus-daemon）、`:101`（servicedir を書かない）、`:45`・`:128`・`:856-857`（HOME・XDG_CONFIG_HOME）、`:81`・`:139-140`・`:847`（DISPLAY 系を unset）。M017 で `e2e` は変わっていない |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py fb8e39b..f6cdcb2` → `7 commit subject(s) checked, all accepted`、exit 0。PR #17 の `Commit Message Lint` は SUCCESS |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 147 passed。0.12.0 の公開の件名は英語（`pub/libsekka` の `e6c8133 chore(libsekka): release 0.12.0`、`01f8f09 docs(libsekka): describe how to install with Nix and from the release packages`）。モノレポの対応するコミットは日本語の件名（`b9fc664`・`cfbce84` ほか） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜017`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | sidecar の `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:2104`（`mod tests {`。M017 で `libsekka/src` は変わっていない） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:` |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:914`（直前 `:907-913` に理由）、`:2376`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar で `cargo clippy --offline --all-targets -- -D warnings` → 警告なし。PR #17 の `libsekka (Rust)` は SUCCESS |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も PR #17 で SUCCESS |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:2104` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/selection_keys_test.cpp`・`hint_key_test.cpp`・`basic_test.cpp` ほか、ctest 120/120 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33`・`e2e/test_candidate_paging.py`・`e2e/test_fuzzy_reselect_order.py`・`e2e/test_nix_package.py` 等が通過（366 passed in 524.79s (0:08:44)（xfail 0））、CI は `.github/workflows/ci.yml:95-112`（e2e ジョブ）と `:114-140`（nix ジョブ）、PR #17 の `e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)` は SUCCESS |
| "既定ブランチ（`master`）での不安定なテストは許容されない（MUST NOT）。断続的に失敗するテストは隔離し、1開発サイクル以内に修正する" | status | stale | `.specify/memory/constitution.md:146-147`。`master` と同じ `libsekka/src` を持つ公開 libsekka の `v0.12.0`（`e6c8133`。`git diff --quiet 367335d:libsekka pub/libsekka` → 差なし）の `Nix` 実行 47228898954 の attempt 1 が、`libsekka/src/dictionary/user_dict.rs:930` の `opening_skips_an_unparseable_value_when_rebuilding_the_sequence` で失敗した（`:942` の再 open が `could not acquire lock … WouldBlock`。直前のブロックで閉じた sled の lock がまだ外れていない）。attempt 2 は success で、sidecar の `cargo test` は通った。断続的に失敗するテストが既定ブランチにあり、隔離も修正もされていない。テストは `abf2846`（2026-10-02）から在る |
| "本モジュールは、libsekkaから受け取った変換結果を忠実に表示…候補の並び替えやフィルタリング等…をfcitx5-sekka側で行ってはならない" | feature | verified | M017 で `fcitx5-sekka/src` は変わっていない。fcitx5-sekka は libsekka の選択に従う: `fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:47`・`:172` 以降。候補の順を変える処理は無い。`fcitx5-sekka/test/selection_keys_test.cpp:111`・`:145` 通過 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.h`（`label()`・`layoutHint()` は fcitx5 の CandidateList の override、`:69`・`:73`）。`e2e/test_candidate_ui.py:33`・`:81`・`:110` 通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:663-692`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:40`（`FCITX_CONFIGURATION(`）。`SelectionKeys`・`CandidateLayout`（`:85-95`、`FCITX_CONFIG_ENUM_NAME` `:27`・`FCITX_CONFIG_ENUM_NAME_WITH_I18N` `:37`）も同じ枠組み |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:67-69`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`:140` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:41-52`・`README.en.md:46-57`（選び直しのキーの表）、`README.md:54-74`・`README.en.md:59-85`、SandS と sticky shift `README.md:129-159`・`README.en.md:155-188`、ヒントのキー `README.md:161-192`・`README.en.md:190-229`。表は実装 `libsekka/src/capi.rs:148-245`（`handle_selecting_key`）と `is_selecting_table_key`（`:262-284`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）は今回の標本で 5ms 未満（Ctrl-J 中央値 0.563〜1.955ms・最大 2.319ms、起動後初回 0.773ms、ガイド有りの1打鍵の往復の最大 2.928ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行））。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無い。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体の値（上の行）からは libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 で accept-drift（同 Queue #10） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過。実測は Ctrl-J 中央値 0.563〜1.955ms・最大 2.319ms、起動後初回 0.773ms、ガイド有りの1打鍵の往復の最大 2.928ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,600kB − 21,380kB = 40,220kB（40.2MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.147ms（なし 7.279ms・あり 7.426ms の中央値）。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 33 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:767`）・`SekkaDictionaryFfi`（`:800`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:3`（`0.12.0`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`）を cmake が満たした。flake も cargo-c で `sekka.pc` を出す（出力に `lib/pkgconfig/sekka.pc`、modversion `0.12.0`） |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 33 個に対し `catch_unwind` 36 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `367335d` は「Merge pull request #17 from YuSabo90002/gsd-path/M017」。`gh pr view 17` → `MERGED`、base `master`、head `gsd-path/M017`、merge commit `367335d` |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | verified | `gh pr view 17 --json statusCheckRollup,mergedAt` → 6 件すべて SUCCESS（最後の完了は `e2e (isolated fcitx5)` 23:28:59Z）、mergedAt 2026-12-03T23:30:29Z（すべて merge より前）。Queue #11 は M012 で accept-drift だが、今回も読み取りのみの `gh` で確かめられた |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:10-29`（Rust の4ゲート）、`:31-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:95-112`（e2e）。`:114-140`（nix ジョブ）は表に無い追加のゲートで、表と矛盾しない。同じゲートを sidecar で実行して全通過 |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | M017 で変わった公開サブツリーのコメントは英語（`fcitx5-sekka/CMakeLists.txt:26-27`）。英語の文書は `README.en.md` 2つのほかに Release の本文 `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語だけ）がある。憲章が例外として名指しするのは `README.en.md` だけだが、Release の本文も公開ミラーの利用者に向けた英語の文書という同じ趣旨に当たる |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 12/12・fcitx5-sekka 15/15）、コードフェンス行（22/22・22/22）、表の行（`^\|`: 14/14・44/44）、箇条書きの行（20/20・27/27）が一致。M017 の変更は `libsekka/README.md:66` と `README.en.md:77` の同じ箇所（`lib/libsekka.so.0.12`）。`tools/tests/test_readme_install.py` が日英の両方を検査（147 passed に含まれる） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | verified | `PUBLISHING.md:3`・`:8-9`。M017 と同じく `gh repo view` で `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`（Queue #12 は M012 で accept-drift だが、読み取りのみの `gh` で確かめられる） |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git diff --quiet 367335d:libsekka pub/libsekka` → 差なしで、公開ツリーはサブディレクトリの中身だけ（`e2e`・`.project`・`.planning`・ルートの `flake.nix` を含まない）。公開 libsekka の `flake.nix` はサブツリーの `libsekka/flake.nix`（ルートの開発用 `flake.nix` とは別） |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | `git show --name-only e3fbb57 ff18c8d 9d5b3bf 86c7ad1 a5e5a9b f6cdcb2`（plan 1件、build 4件、ship 1件）は `.project/` だけ（`.project/` 以外のパスの行 → 0）。`.project/` 以外の9ファイルは `T001`（`b9fc664`）のもの |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `pub/libsekka` → `e6c8133`、`pub/fcitx5-sekka` → `4c84138`。公開リポジトリの先頭（`gh api repos/YuSabo90002/<name>/commits/master`）も `e6c8133…`・`4c84138…` で一致 |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | ローカルの `mirror/libsekka` → `367335d`（公開した 0.12.0 の元、`pub/libsekka` と同じツリー）、`mirror/fcitx5-sekka` → `e186de3`（公開中の 0.11.0 の元）。origin の `mirror/*` はまだ `e186de3`（手順 5 は未実施、公開の途中） |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 147 passed（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過 |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`。ローカルの `mirror/libsekka` が `367335d` に進んでいるのは libsekka を `--push` した跡と合う |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `ref: v…`）、`fcitx5-sekka/.github/workflows/release.yml:47-57` も同じ。`./bin/sekka_version.sh` → `0.12.0`、公開 libsekka に `v0.12.0`（`e6c8133`）がある |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.12.0`）、`fcitx5-sekka/bin/sekka_version.sh` がその行を読む（→ `0.12.0`）。`:29` の `sekka>=0.12.0`、`libsekka/Cargo.toml:3` の `0.12.0` と一致 |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | 実行 → `mirror/libsekka..367335d -- libsekka` は0件（公開済み）、`mirror/fcitx5-sekka..367335d -- fcitx5-sekka` は6件（`b9fc664`・`cfbce84`・`a4fa5f9`・`02e126f`・`176af8b`・`5e7ecb0`、未公開） |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v0.*'` → `v0.1.0`〜`v0.6.0` だけで、公開版の `v0.7.0`〜`v0.12.0` はローカルに無い。公開 libsekka には `v0.12.0` がある。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける" | config | verified | `PUBLISHING.md:135`。`git tag -l 'v0.*'` に `v0.7`〜`v0.12` は無い。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:89-120`。0.12.0 の公開はこの順で途中: libsekka の push とタグ `v0.12.0`（`e6c8133`）は済み、fcitx5-sekka は `4c84138`（0.11.0）のまま、origin の `mirror/*` は `e186de3` のまま |
| "最初のリリースの前に、作者が手で次を済ませておく…Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る" | status | verified | `PUBLISHING.md:80-81`。`https://app.cachix.org/api/v1/cache/sekka` → `isPublic: true`、`githubUsername` は作者のアカウント |
| "キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ…の Actions の secret `CACHIX_AUTH_TOKEN` に登録する" | status | stale | `PUBLISHING.md:82-86`。secret は登録されている（M017 の点検で `gh secret list` → 両方に `CACHIX_AUTH_TOKEN`）が、その token では push できない: 公開 libsekka の `Nix` 実行 47228898954（v0.12.0）・47228889203（master）の `cachix-action` の push が全件 `403 Forbidden`（"You're not authorized to access binary cache sekka."）。token の権限かキャッシュの指定が誤っている。直すには Cachix で `sekka` への書き込み権限のある token を作り直して secret を置き換える |
| "secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる" | feature | verified | `PUBLISHING.md:87`。`libsekka/.github/workflows/nix.yml:28-32`（`authToken` だけに渡す）。実際に push が全件 403 で拒まれても、`Nix` の実行は success で終わった（上の行）。push の失敗でジョブが落ちないことは実行で確かめられた |
| "`fcitx5-sekka/flake.nix` の入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>` で、その版の公開 libsekka に `flake.nix` があってはじめて lock できる（`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る）" | status | verified | `PUBLISHING.md:94-96`。`fcitx5-sekka/flake.nix:7`（`github:YuSabo90002/libsekka/v0.12.0`）、モノレポに `fcitx5-sekka/flake.lock` が無い（`ls` → 無し）。公開 `v0.12.0` に `flake.nix` があり、scratchpad のツリーで `nix flake lock` が通った（入力 `libsekka` の ref `v0.12.0`、rev `e6c8133`） |
| "`nix flake lock ./fcitx5-sekka` / `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` / `git add fcitx5-sekka/flake.lock` / `git commit …`" と "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の `nodes.libsekka.original.ref` が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる" | command | verified | `PUBLISHING.md:104-112`。scratchpad に `git archive HEAD fcitx5-sekka` で取り出したツリーで `nix flake lock` → `flake.lock` ができ、`./bin/check_libsekka_tag.sh` → exit 0（lock の `original.ref` `v0.12.0` = `v` + `0.12.0`）。sidecar の lock の無いツリーでも exit 0。`git add`・`git commit` は実行していない（モノレポに lock を作らない指示） |
| "`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く…`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | aspirational | `PUBLISHING.md:122-125`。公開 libsekka で `v0.12.0` と `master` の push により `Nix` が動き、`nix build` は通った（attempt 2 が success）。しかし Cachix への push は全件 `403 Forbidden` で、キャッシュには何も載っていない（`https://sekka.cachix.org/6zfy9qi35kmkh6rcl09fbd9yd4yzijyk.narinfo` → 404）。「結果を Cachix へ push する」は一度も起きていない |
| "`release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、`bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…GitHub Release を作って .deb・.rpm と `SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | `PUBLISHING.md:126-129`。公開 libsekka の `Release` v0.12.0 が success（attempt 1）で、Release `libsekka v0.12.0` に .deb 1つ・.rpm 2つ・`SHA256SUMS` が付いた。workflow は `libsekka/.github/workflows/release.yml:24-26`・`:39`・`:71-86`。ただし今の Release の本文と `SHA256SUMS` は orchestrator が手で差し替えたもので、`release-notes.md` とは違う（Queue #33・#39） |
| "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | feature | unverifiable | `PUBLISHING.md:130-131`。workflow が上げる .deb の名前は `libsekka_0.12.0-1~ubuntu26.04_amd64.deb`（`libsekka/packaging/build-packages.sh:146-148`）だが、GitHub に載った添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`。再実行で `softprops/action-gh-release@v3` が既存の `.` の添付を「同じ名前」と見なして置き換えるか、重複や名前の衝突で失敗するかは、実行しないと分からない。さらに再実行は `SHA256SUMS`（`~` の名前）と本文（`release-notes.md`）を workflow の作るもので上書きするので、手で差し替えた分が戻る（`release.yml:71-86`、`overwrite_files` 既定 true）。確かめるには同じタグで `release.yml` を再実行する必要がある（外部の状態を変えるので実行していない） |
| "再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの再実行では直らない" | feature | verified | `PUBLISHING.md:132-133`。`fcitx5-sekka/.github/workflows/release.yml:18-19` のコメントと同じ趣旨。v0.12.0 の `~` の名前の食い違いも、同じタグの再実行では直らず手で差し替えた（上の行） |
| "版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは、`fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ…も同じ版に上げる。一致しないと `fcitx5-sekka/bin/check_libsekka_tag.sh` が落ち、公開側の `nix.yml`・`release.yml` が止まる" | config | verified | `PUBLISHING.md:153-156`。M017 で両方を上げた: `fcitx5-sekka/flake.nix:7`（`v0.12.0`）と `CMakeLists.txt:28`（`0.12.0`）が一致し、`./bin/check_libsekka_tag.sh` → exit 0。不一致で exit 1 は `fcitx5-sekka/bin/check_libsekka_tag.sh:25-26` |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL、PUBLIC |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造で、本家に準拠する…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/README.md:24-29`。`libsekka/src/candidate.rs:60-63`（tier の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs`。SymSpell の段の中の並べ方の逸脱は `:242` が書いている |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py` 通過（`[Henka] 変換 の位置 3、候補 270 件`） |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>`…（超）…`>teki`…（的）…`>` を打った時点で、表示中の語は確定する…（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:47`（`AFFIX_MARKER = '>'`）・`:1912`。`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "`>` を含む読みは完全一致と生成候補…だけで引き、あいまい検索はかけない…送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:2058`、`:2218`・`:2239`・`:2259`・`:2339`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と →…Home と End…BackSpace…Delete…まずカーソルの位置に確定し、それから動く" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:586-595`・`:710-720`。`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` と flake の辞書は 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml`（sled 依存）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`。E2E のフル辞書生成が通過 |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、E2E が生成した辞書は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった" | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039`（release 0.5.0）は `last_selected: u64` |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い。`FORMAT_VERSION = 2` は両版で同じ |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama` |
| "上記以外のファイルはコードを移植していない…意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）" | feature | verified | `libsekka/README.md:242`。Kiyoka の SPDX は上の6ファイルだけ。逸脱: `libsekka/src/context.rs:2272`、`libsekka/src/capi.rs:135`。その並べ方は公開 0.10.0（`e2f1545`）に無く公開 0.11.0（`842cca7`）にある |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる" | feature | verified | `libsekka/README.md:58-59`。`libsekka/flake.nix:14`・`:69`・`:74-77`（`x86_64-linux` だけ）、公開 Release v0.12.0 の添付は x86_64 の .deb・.rpm だけ |
| "このリポジトリの flake の `packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.12`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`bin/sekka-dict-tool`）。x86_64-linux 以外のシステムには出力が無い" | structure | verified | `libsekka/README.md:65-67`（M017 で `.so.0.12` に直った）。`libsekka/flake.nix:74-77`。sidecar の `nix build ./libsekka` → `/nix/store/6zfy9qi3…-libsekka-0.12.0` に `lib/libsekka.so.0.12`・`lib/pkgconfig/sekka.pc`（modversion `0.12.0`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool` が実在 |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.md:69-78`（前回の Queue #17。公開で真になった）。公開 libsekka の master `e6c8133` に `flake.nix`・`flake.lock` がある。`nix eval --raw github:YuSabo90002/libsekka#packages.x86_64-linux.default.outPath` → `/nix/store/6zfy9qi35kmkh6rcl09fbd9yd4yzijyk-libsekka-0.12.0` で、sidecar で実際にビルドした store path と同じ。`nix profile install` は手元のプロファイルを変えるので実行していない（同じ flake の出力を入れる） |
| "新しい Nix では `nix profile install` の代わりに `nix profile add` でもよい" | command | verified | `libsekka/README.md:73`。`nix (Nix) 2.35.6`、`nix profile add --help` が使える |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | integration | aspirational | `libsekka/README.md:85-86`（前回の Queue #18）。公開 libsekka に `nix.yml` が載り、`master`・`v0.12.0` で動いた。しかし `cachix-action` の push は全件 `403 Forbidden`（"You're not authorized to access binary cache sekka."、実行 47228898954・47228889203 のログ）で、公開 flake の出力 `6zfy9qi35kmkh6rcl09fbd9yd4yzijyk` の narinfo → 404。公開した今もキャッシュには何も載っていない |
| "`cachix use sekka`" / "`nix.settings.substituters = [ \"https://sekka.cachix.org\" ];` …公開鍵の値は <https://sekka.cachix.org> のページに出ているものをそのまま写す" | config | verified | `libsekka/README.md:88-100`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、`app.cachix.org/api/v1/cache/sekka` に `publicSigningKeys` が1つ。`cachix use` は実行していない。キャッシュが空なので、設定しても今は何も取れない（上の行） |
| "自分を Nix の `trusted-users` に足すことや `accept-flake-config` を有効にすることは勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `libsekka/README.md:102-110`。`grep -n nixConfig libsekka/flake.nix` → 0 件。`libsekka/flake.nix:5`、`libsekka/flake.lock` |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する…（[Releases](https://github.com/YuSabo90002/libsekka/releases)）"、"各 Release には…`SHA256SUMS` も付いている" | integration | verified | `libsekka/README.md:114-117`・`:129-131`（前回の Queue #19 の前半。公開で真になった）。`v0.12.0` の push で `Release` が success、Release `libsekka v0.12.0` に .deb・.rpm 2つ・`SHA256SUMS`。`sha256sum -c SHA256SUMS` → 3つとも OK（今の `SHA256SUMS` は手で差し替えたもの。Queue #31） |
| 表（Ubuntu 26.04 LTS `libsekka_<版>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<版>-1~ubuntu26.04_amd64.deb` | structure | stale | `libsekka/README.md:119`・`:134`。rpm の名前は合う。.deb は、パッケージを作るスクリプトは `~` の名前で書く（`libsekka/packaging/build-packages.sh:14`・`:146-148`、パッケージの版も `0.12.0-1~ubuntu26.04`）が、GitHub の添付は `~` を `.` に替えた `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`（`gh release view v0.12.0`）。README の名前でダウンロードしたものを探すと見つからず、`apt install` の例もそのままでは通らない。workflow の `SHA256SUMS` も `~` の名前で書くので `sha256sum -c` が落ち、orchestrator が手で `.` の名前に差し替えた |
| "パッケージは共有ライブラリ・`sekka.pc`・C ヘッダ・`sekka-dict-tool` を入れる。マスター辞書は含まない" | structure | verified | `libsekka/README.md:141-142`。`libsekka/packaging/nfpm.yaml:32-53` |
| "次の版にはパッケージを作らない…Debian 13・12…Ubuntu 24.04・22.04…RHEL 8・9・10…x86_64 以外" | status | verified | `libsekka/README.md:146-156`。`libsekka/.github/workflows/release.yml:39` の matrix はこの3つだけで、Release v0.12.0 の添付も Ubuntu 26.04・Fedora 44・45 の3つだけ。`fcitx5-sekka/CMakeLists.txt:17`（`Fcitx5Core 5.1.13`） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The fcitx5 addon lives in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.en.md:7-8`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages, following upstream…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/README.en.md:27-32`。`libsekka/src/candidate.rs:60-63`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs` |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py` 通過 |
| "Prefixes and suffixes are looked up under readings marked with `>`…Typing the `>` commits the word that is displayed…(`a>b` → a>b)" | feature | verified | `libsekka/README.en.md:37-43`。`libsekka/src/context.rs:47`・`:1912`、`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "Readings containing `>` are looked up by exact match and the generated candidates…without fuzzy search…Suffixes with okurigana are not supported." | feature | verified | `libsekka/README.en.md:43-46`。`libsekka/src/context.rs:2058`・`:2218`・`:2239`・`:2259`・`:2339`、`e2e/test_affix_input.py:452` 通過 |
| "During word registration, the word being registered has a cursor…these keys first commit at the cursor what typing the next character would commit…and then move" | feature | verified | `libsekka/README.en.md:48-54`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、生成した `master-dict.db` は 36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、生成した辞書は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order" | status | verified | `pub/libsekka` の `8c86faf`（0.4.0）は `frequency`、`8b37039`（0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:54`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認（`8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | 上の6ファイルの2行目 |
| "No code was ported into the other files…some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0)." | feature | verified | `libsekka/README.en.md:260`。`libsekka/src/context.rs:2272`、`libsekka/src/capi.rs:135`、公開 0.10.0 の `e2f1545` には無く公開 0.11.0 の `842cca7` にある並べ方 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only, through Nix (the flake) or as .deb and .rpm packages on GitHub Releases" | feature | verified | `libsekka/README.en.md:69-70`。`libsekka/flake.nix:14`・`:69`、公開 Release v0.12.0 の添付 |
| "`packages.x86_64-linux.default` of the flake in this repository provides libsekka (`lib/libsekka.so.0.12`, `lib/pkgconfig/sekka.pc`…`bin/sekka-dict-tool`). There are no outputs for systems other than x86_64-linux." | structure | verified | `libsekka/README.en.md:76-78`。日本語版と同じ確認（sidecar の `nix build ./libsekka` の出力、modversion `0.12.0`） |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.en.md:80-89`（前回の Queue #20）。日本語版の行と同じ（公開 flake の outPath が sidecar でビルドした store path と同じ） |
| "On newer Nix, `nix profile add` can be used instead of `nix profile install`" | command | verified | `libsekka/README.en.md:84`。`nix profile add --help` が使える |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | aspirational | `libsekka/README.en.md:96-97`（前回の Queue #21）。日本語版の行と同じ（push が全件 403、narinfo → 404） |
| "`cachix use sekka`" / "`nix.settings.substituters`…Copy the public key exactly as shown on the <https://sekka.cachix.org> page." | config | verified | `libsekka/README.en.md:98-111`。`https://sekka.cachix.org/nix-cache-info` が応答し、`app.cachix.org/api/v1/cache/sekka` に公開鍵がある |
| "Adding yourself to Nix's `trusted-users` or enabling `accept-flake-config` is not recommended…This flake has no `nixConfig`" / "The cache only works when the package is built with the nixpkgs pinned by this flake's `flake.lock`" | config | verified | `libsekka/README.en.md:115-122`。`libsekka/flake.nix` に `nixConfig` が無い、`:5` と `libsekka/flake.lock` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages"、"Each Release also has `SHA256SUMS`" | integration | verified | `libsekka/README.en.md:126-129`・`:142-144`（前回の Queue #22 の前半）。日本語版の行と同じ（Release v0.12.0 と添付、`sha256sum -c` OK） |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1~ubuntu26.04_amd64.deb`…）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb` | structure | stale | `libsekka/README.en.md:132`・`:147`。日本語版の行と同じ（GitHub の添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`） |
| "The package installs the shared library, `sekka.pc`, the C header and `sekka-dict-tool`. It does not include the master dictionary" | structure | verified | `libsekka/README.en.md:154-155`。`libsekka/packaging/nfpm.yaml:32-53` |
| "No package is provided for these releases…Debian 13…Debian 12…Ubuntu 24.04 LTS and Ubuntu 22.04 LTS…RHEL 8, 9 and 10 (including EPEL)…Any architecture other than x86_64." | status | verified | `libsekka/README.en.md:160-168`。`libsekka/.github/workflows/release.yml:39`、`fcitx5-sekka/CMakeLists.txt:17` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 12/12、コードフェンス行 22/22、表の行 14/14、箇条書きの行 20/20 が一致（`grep -c`）。`tools/tests/test_readme_install.py` が日英の両方を検査し、147 passed に含まれる |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29` |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `fcitx5-sekka/README.md:14-19`。`e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py`・`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／選び直し中は次のページへ進む） | feature | verified | `fcitx5-sekka/README.md:29-33`。`libsekka/src/capi.rs:175-177`。`e2e/test_candidate_ui.py:33`、`e2e/test_candidate_paging.py:451`、`e2e/test_config_trigger_key.py:140` 通過 |
| "候補ウィンドウの各候補には、候補を選ぶキー（設定の `SelectionKeys`）のラベルが付く。既定は…`a s d f j k l` で、1ページに7件ずつ…数字…にすると1ページに10件ずつ" | feature | verified | `fcitx5-sekka/README.md:35-37`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`、`libsekka/src/context.rs:511-513`。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる。ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは…替えた候補を選び、その候補のあるページを開く" | feature | verified | `fcitx5-sekka/README.md:37-39`。`e2e/test_candidate_paging.py:266`（先頭）、`libsekka/src/context.rs:1810-1822`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_staged_kana_switch.py:207` 通過 |
| 選び直し中のキーの表（ラベルのキー／Ctrl-J・Ctrl-N 次のページ／Ctrl-P 前のページ／Enter・Ctrl-M／Esc・Ctrl-G／BackSpace／Ctrl-A・U・I・K・L・E／Ctrl-R） | feature | verified | `fcitx5-sekka/README.md:41-52`。`libsekka/src/capi.rs:148-245`、`libsekka/src/context.rs:1425-1457`・`:1466-1479`。`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`・`:313`・`:329`・`:451`、`e2e/test_key_operations.py:149`・`:183`・`:225`、`e2e/test_backspace_after_conversion.py`、`e2e/test_word_registration.py` 通過 |
| "表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない…候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/README.md:54-57`。`libsekka/src/capi.rs:504`、`fcitx5-sekka/src/sekkacandidatelist.cpp:22-25`。`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過 |
| "ラベルのキーは修飾キーの無い小文字の英字・数字だけで、大文字…とラベルに使っていないキー…は表に無いキーとして…確定してから入る" | feature | verified | `fcitx5-sekka/README.md:59-62`。`libsekka/src/key_options.rs:65-71`、`libsekka/src/capi.rs:154-158`・`:174-219`・`:248-250`。`e2e/test_candidate_paging.py:365` 通過 |
| "最後のページで候補の無い位置のラベルのキーは何もしない…ページを移っても何も確定しない…Esc・Ctrl-G も、選び直しを始める前の候補に戻る" | feature | verified | `fcitx5-sekka/README.md:62-64`。`libsekka/src/context.rs:1466-1479`・`:1425-1457`。`e2e/test_candidate_paging.py:342`・`:481`・`:495`、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "ラベルのキーや Enter で確定した語はすぐアプリへ送られるので、続けて Ctrl-J を押しても選び直しにはならない" | feature | verified | `fcitx5-sekka/README.md:64-65`。`libsekka/src/context.rs:1577-1580`。`e2e/test_candidate_paging.py:248` 通過 |
| "候補ウィンドウの外…の英字・数字・Ctrl-N・Ctrl-P・Enter の働きは変わらない" | feature | verified | `fcitx5-sekka/README.md:65-66`。`libsekka/src/capi.rs:367`。`e2e/test_candidate_paging.py:235`・`:411`、`e2e/test_key_operations.py:315` 通過 |
| "候補は縦（既定）か横に並べられる（設定の `CandidateLayout`）" | config | verified | `fcitx5-sekka/README.md:67`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`、`fcitx5-sekka/src/sekka.cpp:319-322`、`fcitx5-sekka/src/sekkacandidatelist.cpp:143`。`fcitx5-sekka/test/selection_keys_test.cpp:204`・`:213`、`e2e/test_candidate_ui.py:110`、`e2e/test_candidate_paging.py:533` 通過 |
| "Ctrl-J で第1候補を置いた直後…Ctrl-U でひらがなの候補に、Ctrl-I・Ctrl-K でカタカナの候補に…続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる" | feature | verified | `fcitx5-sekka/README.md:68-74`。`libsekka/src/capi.rs:386-392`、`libsekka/src/context.rs:1657`・`:1690-1699`。`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "第1候補の確定はトリガー以外の次のキーまで遅延する" | feature | verified | `fcitx5-sekka/README.md:76-77`。`e2e/test_key_operations.py:315`・`:361`・`:389` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）" | status | verified | `pub/libsekka`: `8c86faf`（0.4.0）の `src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（0.5.0）の `:340-341` は うぃ／うぇ |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `fcitx5-sekka/README.md:83-87`。`e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ…「超」…（日本的）" | feature | verified | `fcitx5-sekka/README.md:89-94`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "もう一度 Ctrl-J を押すと、接頭辞・接尾辞の候補の候補ウィンドウが開く…全角の「＞」は印にならない…対応していない" | feature | verified | `fcitx5-sekka/README.md:94-96`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "Ctrl-J を押してから30秒の間は…`[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `fcitx5-sekka/README.md:98-102`。`libsekka/src/context.rs:386`、`e2e/test_realtime_guide.py` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `fcitx5-sekka/README.md:104-110`。`e2e/test_word_registration.py:193`・`:309`・`:534`・`:728` 通過 |
| "登録する単語を組み立てる段でも、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は同じに働き…" | feature | verified | `fcitx5-sekka/README.md:110-112`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "単語を組み立てる段の候補ウィンドウでもラベルのキーが使え…Enter は…登録を終える" | feature | verified | `fcitx5-sekka/README.md:112-114`。`libsekka/src/capi.rs:657-665`、`libsekka/src/context.rs:495-503`。`e2e/test_candidate_paging.py:266` 通過 |
| "登録する単語の中では、← と → でカーソルを1文字ずつ、Home と End で…登録していないときのこれらのキーは、これまでどおりアプリへ渡る" | feature | verified | `fcitx5-sekka/README.md:116-122`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `fcitx5-sekka/README.md:124-127`。`e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "SandS…スペースを押している間はスペースが Shift になる…スペースだけを押して離す → スペースが1つ入る" | feature | verified | `fcitx5-sekka/README.md:129-141`。`libsekka/src/key_options.rs`、`fcitx5-sekka/src/sekka.cpp`。`e2e/test_sands_sticky.py:131`・`:156` 通過 |
| "Shift を掛けるのは英字 a〜z だけで、数字・記号には掛けない。押している時間（タイムアウト）は見ない" | feature | verified | `fcitx5-sekka/README.md:132-133`。`libsekka/src/key_options.rs`（`grep -n 'Instant\|Duration'` → 0 件）。`e2e/test_sands_sticky.py:318`・`:369` 通過 |
| "Sekka の機能なので、IM を無効にすれば（ゲームなど）どちらも効かなくなる" | feature | verified | 状態は `libsekka/src/capi.rs:774` の `keys: KeyState`、届くのは `SekkaEngine::keyEvent`（`fcitx5-sekka/src/sekka.cpp`）経由だけ（静的確認） |
| "スペースを押している間に英字以外…を打つと…Shift なしでいつもどおり働き…本物の Shift・Ctrl・Alt・Super と一緒に押したスペースは SandS にならない" | feature | verified | `fcitx5-sekka/README.md:142-146`。`fcitx5-sekka/src/sekka.cpp:862`。`e2e/test_sands_sticky.py:318`・`:419`・`:487` 通過 |
| "sticky shift…設定したキーの次の英字1文字が大文字になる…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → `;` が1つ入る" | feature | verified | `fcitx5-sekka/README.md:148-154`。`libsekka/src/key_options.rs:40-42`。`e2e/test_sands_sticky.py:203`・`:303` 通過 |
| "`;` を押して次を打つ前は、プリエディットに `;` が仮に出る…BackSpace は sticky を取り消すだけ…フォーカスが移ると…消える" | feature | verified | `fcitx5-sekka/README.md:155-159`。`e2e/test_sands_sticky.py:508`・`:522`・`:539`・`:568`・`:583` 通過 |
| "SKK のヒント変換（ddskk の skk-hint）と同じく…ヒントのキー（設定の `HintKey`、既定は `;`）と別の読みを打って Ctrl-J を押す"（`Kandou;aida` → 間道、`Wa;heiwa` → 和） | feature | verified | `fcitx5-sekka/README.md:163-170`。`libsekka/src/context.rs:1840-1868`、`libsekka/src/hint.rs:23-61`。`e2e/test_hint_narrowing.py`（SC1）通過 |
| "残る候補…並びは本体だけを変換したとき…の順のまま…大文字と小文字は区別しない…Esc・Ctrl-G は絞り込んだ第1候補に戻る" | feature | verified | `fcitx5-sekka/README.md:171-176`。`libsekka/src/hint.rs:23-27`・`:42`・`:55-61`。`e2e/test_hint_narrowing.py`、`e2e/test_candidate_paging.py:510` 通過 |
| "0件のとき…本体だけを変換したとき…と同じ候補になる" | feature | verified | `fcitx5-sekka/README.md:177-179`。`libsekka/src/context.rs:1840-1871`。`e2e/test_hint_narrowing.py`（SC2・E3）通過 |
| "働く範囲: 先頭が大文字で送り仮名が無く、本体の読みにかなが1文字以上あるときだけ働く" | feature | verified | `fcitx5-sekka/README.md:180-183`。`libsekka/src/hint.rs:34-38`・`:90-99`。`e2e/test_hint_narrowing.py`（SC3）通過 |
| "表示と読み: 打っている途中のプリエディットには打ったとおり（`Kandou;aida`）が出る…Ctrl-L…BackSpace はローマ字 `Kandou;aid` に戻す" | feature | verified | `fcitx5-sekka/README.md:184-188`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "設定の `HintKey`: 既定は `semicolon`（`;`）。印字できる記号だけを受け付け…`StickyShiftKey` と同じキーにしたときは sticky shift を優先し" | config | verified | `fcitx5-sekka/README.md:189-192`。`fcitx5-sekka/src/sekkaconfig.h:83-84`、`libsekka/src/key_options.rs:49-51`、`libsekka/src/capi.rs:950`。`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py` 通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/README.md:325`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`。flake のビルド（`SEKKA_BUILD_DICT` on）の辞書が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/README.md:360`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/README.md:363`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/README.md:366-380`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/README.md:381-382`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/README.md:383-384`。`fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/README.md:385-388`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`。`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）の `src/sekkaconfig.h:24`。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空 / 変換キー `Control+j` / SandS OFF / sticky shift のキー 空 / ヒントのキー `semicolon` / 候補を選ぶキー `asdfjkl`…`1234567890`… / 候補の並び `Vertical`、`Horizontal`" | config | verified | `fcitx5-sekka/README.md:394-403`。`fcitx5-sekka/src/sekkaconfig.h:40-96`。`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:533` 通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される…候補を選ぶキーと候補の並びの変更は、再起動せずに次に開く候補ウィンドウから効く" | feature | verified | `fcitx5-sekka/README.md:405-407`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`。`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`・`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:548` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.md:411`、`fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる。どちらもマスター辞書（`master-dict.db`）を含む" | feature | verified | `fcitx5-sekka/README.md:196-198`。`fcitx5-sekka/flake.nix:15`・`:79-80`・`:103`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:69-70`。仕組みの記述として正しい（公開側の配布の有無は下の aspirational の行） |
| "flake の `packages.x86_64-linux.default` がアドオンと辞書を出す（`lib/fcitx5/sekka.so`、`share/fcitx5/` の `sekka.conf`、`share/fcitx5/sekka/master-dict.db`）。`packages.x86_64-linux.fcitx5-with-sekka` は Sekka を組み込んだ fcitx5" | structure | verified | `fcitx5-sekka/README.md:202-205`。`fcitx5-sekka/flake.nix:108-115`。sidecar の `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` → `/nix/store/zsfsq1lj…-fcitx5-sekka-0.12.0`、`lib/fcitx5/sekka.so`・2つの `sekka.conf`・`master-dict.db`（`-r--r--r--`）・`share/doc/fcitx5-sekka/DICTIONARY` が実在。`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | aspirational | `fcitx5-sekka/README.md:207-218`（Queue #23）。公開 fcitx5-sekka の master（`4c84138` = 0.11.0）に `flake.nix` が無い（`gh api …/contents/flake.nix` → 404）、モノレポにも `fcitx5-sekka/flake.lock` が無い。lock を作る前提（公開 libsekka `v0.12.0` に flake）は満たされた: scratchpad のツリーで `nix flake lock` が通り、`check_libsekka_tag.sh` → exit 0 |
| NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | config | aspirational | `fcitx5-sekka/README.md:220-244`（Queue #24）。出力名は `fcitx5-sekka/flake.nix:110` と一致、辞書が `XDG_DATA_DIRS` から見つかることは `e2e/test_nix_package.py` の wrapper の経路で通過。ただし `github:YuSabo90002/fcitx5-sekka` に flake が無いので、この設定は今は評価できない |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | integration | aspirational | `fcitx5-sekka/README.md:248-249`（Queue #25）。公開 fcitx5-sekka に `nix.yml` が無い（workflow は `ci.yml` だけ）、`https://sekka.cachix.org/zsfsq1lj396jj53rdrpm6z7pz5dz8ggj.narinfo` → 404。公開しても、libsekka と同じ token（公開2リポジトリに同じ secret 名）なら同じ 403 で載らない見込み |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.md:251-263`。`https://sekka.cachix.org/nix-cache-info` が応答、`app.cachix.org/api/v1/cache/sekka` に公開鍵がある |
| "`trusted-users`…`accept-flake-config`…は勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `fcitx5-sekka/README.md:265-273`。`grep -n nixConfig fcitx5-sekka/flake.nix` → 0 件、`fcitx5-sekka/flake.nix:10`（`nixpkgs.follows = "libsekka/nixpkgs"`） |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | integration | aspirational | `fcitx5-sekka/README.md:277-293`（Queue #26）。libsekka の Release v0.12.0 はできたが、公開 fcitx5-sekka には `release.yml` も Release も無い（`gh release list --repo YuSabo90002/fcitx5-sekka` → 空）。表の .deb の名前（`:282`・`:299` の `~`）は別に Queue #34 |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<版>-1~ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<版>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb` | structure | stale | `fcitx5-sekka/README.md:282`・`:299`。libsekka の方は公開 Release の添付 `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` と食い違う（`~` → `.`）。fcitx5-sekka の方も同じ作り方（`fcitx5-sekka/packaging/build-packages.sh:21`）で、GitHub に載れば同じく `.` に替わる |
| "fcitx5-sekka のパッケージは同じ版の libsekka のパッケージに依存する" | config | verified | `fcitx5-sekka/README.md:286`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`。`SEKKA_LIB_VERSION` は `bin/sekka_version.sh`（`0.12.0`） |
| "辞書は `/usr/share/fcitx5/sekka/master-dict.db` に入り、その出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` に入る" | structure | verified | `fcitx5-sekka/README.md:306-308`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57`・`:69-70`・`:79-80`、`fcitx5-sekka/packaging/LICENSE.dictionary` が実在 |
| "次の版にはパッケージを作らない（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外）" | status | verified | `fcitx5-sekka/README.md:311-319`。`fcitx5-sekka/.github/workflows/release.yml:41`、`fcitx5-sekka/CMakeLists.txt:17` |
| "パッケージ…が含むマスター辞書…は、辞書データ SKK-JISYO.L…から生成した派生物で…GPL-2.0 以降で配る…Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`、.deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | config | verified | `fcitx5-sekka/README.md:413-417`。`fcitx5-sekka/flake.nix:39-58`・`:85`・`:99-102`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57`。sidecar の出力に `share/doc/fcitx5-sekka/DICTIONARY` が実在 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-30`。`e2e/test_uppercase_rescue.py` 通過 |
| "Ctrl-J means three different things depending on the state…during reselection: advance to the next page" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`libsekka/src/capi.rs:175-177`、`e2e/test_candidate_paging.py:451`、`e2e/test_candidate_ui.py:33` 通過 |
| "Each candidate in the candidate window is labeled with a candidate selection key (the `SelectionKeys` setting)…7 candidates per page…10 candidates" | feature | verified | `fcitx5-sekka/README.en.md:38-40`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "When the candidate window opens, the first candidate of the first page is selected. The exception is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K…" | feature | verified | `fcitx5-sekka/README.en.md:40-44`。`libsekka/src/context.rs:1810-1822`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_candidate_paging.py:266`・`e2e/test_staged_kana_switch.py:207` 通過 |
| The table of keys during reselection | feature | verified | `fcitx5-sekka/README.en.md:46-57`。`libsekka/src/capi.rs:148-245`、`libsekka/src/context.rs:1425-1479`、`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`・`:313`・`:329`・`:451`、`e2e/test_key_operations.py:149`・`:183`・`:225` 通過 |
| "Any key not in the table commits the selected candidate first and is then handled…A candidate can also be committed by clicking it." | feature | verified | `fcitx5-sekka/README.en.md:59-63`。`libsekka/src/capi.rs:504`、`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過 |
| "The label keys are only unmodified lowercase letters and digits…" | feature | verified | `fcitx5-sekka/README.en.md:65-68`。`libsekka/src/key_options.rs:65-71`、`libsekka/src/capi.rs:154-158`・`:248-250`、`e2e/test_candidate_paging.py:365` 通過 |
| "On the last page, the label key of a position with no candidate does nothing…Esc and Ctrl-G after moving between pages still go back…" | feature | verified | `fcitx5-sekka/README.en.md:68-71`。`libsekka/src/context.rs:1425-1479`、`e2e/test_candidate_paging.py:342`・`:481`・`:495`、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "A word committed with a label key or Enter is sent to the application at once…" | feature | verified | `fcitx5-sekka/README.en.md:71-73`。`libsekka/src/context.rs:1577-1580`、`e2e/test_candidate_paging.py:248` 通過 |
| "Outside the candidate window…letters, digits, Ctrl-N, Ctrl-P and Enter work as before" | feature | verified | `fcitx5-sekka/README.en.md:73-75`。`e2e/test_candidate_paging.py:235`・`:411`、`e2e/test_key_operations.py:315` 通過 |
| "The candidates can be laid out vertically (the default) or horizontally (the `CandidateLayout` setting)." | config | verified | `fcitx5-sekka/README.en.md:75-76`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`、`fcitx5-sekka/src/sekka.cpp:319-322`、`e2e/test_candidate_ui.py:110` 通過 |
| "Right after Ctrl-J places the first candidate…Ctrl-U…Ctrl-I or Ctrl-K…pressing Ctrl-J next starts reselection with the switched candidate selected" | feature | verified | `fcitx5-sekka/README.en.md:78-85`。`libsekka/src/capi.rs:386-392`、`libsekka/src/context.rs:1690-1699`、`e2e/test_staged_kana_switch.py` 通過 |
| "The commit of the first candidate is deferred until the next key that is not the trigger" | feature | verified | `fcitx5-sekka/README.en.md:87-89`。`e2e/test_key_operations.py:315`・`:361`・`:389` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)" | status | verified | `pub/libsekka` の `8c86faf`・`8b37039` の `src/romaji.rs` |
| "Typing `/` in the middle of romaji commits the romaji typed so far…" | feature | verified | `fcitx5-sekka/README.en.md:95-101`。`e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "Prefixes and suffixes are typed with `>`, as in SKK…" | feature | verified | `fcitx5-sekka/README.en.md:103-109`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Pressing Ctrl-J once more opens the candidate window for the prefix or suffix candidates…not supported." | feature | verified | `fcitx5-sekka/README.en.md:109-113`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "For 30 seconds after Ctrl-J…`[日本語]`" | feature | verified | `fcitx5-sekka/README.en.md:115-121`。`libsekka/src/context.rs:386`、`e2e/test_realtime_guide.py` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…" | feature | verified | `fcitx5-sekka/README.en.md:123-132`。`e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "While building the word to register, Ctrl-U, Ctrl-I and Ctrl-K right after Ctrl-J work the same way…" | feature | verified | `fcitx5-sekka/README.en.md:132-134`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "The label keys also work in the candidate window while building the word…Enter…finishes the registration." | feature | verified | `fcitx5-sekka/README.en.md:134-137`。`libsekka/src/capi.rs:657-665`、`e2e/test_candidate_paging.py:266` 通過 |
| "Inside the word being registered, ← and → move the cursor…" | feature | verified | `fcitx5-sekka/README.en.md:139-147`。`libsekka/src/capi.rs:586-595`・`:710-720`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…" | feature | verified | `fcitx5-sekka/README.en.md:149-153`。`e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "SandS (the `SandS` option): while Space is held, it acts as Shift…" | feature | verified | `fcitx5-sekka/README.en.md:155-167`。`e2e/test_sands_sticky.py:131`・`:156` 通過 |
| "Only the letters a-z get Shift…How long a key is held (a timeout) is never looked at." | feature | verified | `fcitx5-sekka/README.en.md:159-160`。`libsekka/src/key_options.rs`、`e2e/test_sands_sticky.py:318`・`:369` 通過 |
| "They are features of Sekka, so disabling the input method…disables them too." | feature | verified | `fcitx5-sekka/README.en.md:158-159`。`libsekka/src/capi.rs:774`、`SekkaEngine::keyEvent` 経由だけ（静的確認） |
| "A key other than a letter…typed while Space is held works as usual without Shift…" | feature | verified | `fcitx5-sekka/README.en.md:169-173`。`fcitx5-sekka/src/sekka.cpp:862`、`e2e/test_sands_sticky.py:318`・`:419`・`:487` 通過 |
| "Sticky shift (the `StickyShiftKey` option)…" | feature | verified | `fcitx5-sekka/README.en.md:175-182`。`libsekka/src/key_options.rs:40-42`、`e2e/test_sands_sticky.py:203`・`:303` 通過 |
| "After `;`…a provisional `;` is shown in the preedit…" | feature | verified | `fcitx5-sekka/README.en.md:183-188`。`e2e/test_sands_sticky.py:508`・`:522`・`:539`・`:568`・`:583` 通過 |
| "As with SKK's hint conversion (ddskk's skk-hint)…" | feature | verified | `fcitx5-sekka/README.en.md:190-200`。`libsekka/src/context.rs:1840-1868`、`libsekka/src/hint.rs:23-61`、`e2e/test_hint_narrowing.py` 通過 |
| "The candidates that stay…keep the order of the body converted alone…" | feature | verified | `fcitx5-sekka/README.en.md:201-208`。`libsekka/src/hint.rs:23-27`・`:42`・`:55-61`、`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:510` 通過 |
| "When none stays…the candidates are the same as for the body converted alone" | feature | verified | `fcitx5-sekka/README.en.md:209-212`。`libsekka/src/context.rs:1840-1871`、`e2e/test_hint_narrowing.py` 通過 |
| "Where it works: only when the input starts with an uppercase letter…" | feature | verified | `fcitx5-sekka/README.en.md:213-217`。`libsekka/src/hint.rs:34-38`・`:90-99`、`e2e/test_hint_narrowing.py` 通過 |
| "Display and readings: while typing, the preedit shows what was typed…" | feature | verified | `fcitx5-sekka/README.en.md:218-223`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "The `HintKey` option: `semicolon` (`;`) by default…" | config | verified | `fcitx5-sekka/README.en.md:224-229`。`fcitx5-sekka/src/sekkaconfig.h:83-84`、`libsekka/src/key_options.rs:49-51`、`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py` 通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/README.en.md:369`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過 |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 120/120 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`、flake の辞書が `-r--r--r--` |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/README.en.md:405`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/README.en.md:408`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/README.en.md:413-426`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/README.en.md:427`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/README.en.md:433`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`、`e2e/test_dictionary_search.py:294` 通過 |
| 設定の既定値の表（Dictionary path / User dictionary path / Conversion key `Control+j` / SandS / Sticky shift key / Hint key `semicolon` / `SelectionKeys` / `CandidateLayout`） | config | verified | `fcitx5-sekka/README.en.md:444-453`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:37`・`:40-96`、`fcitx5-sekka/test/selection_keys_test.cpp:213`、関連 E2E 通過 |
| "A change to the dictionary path takes effect without restarting fcitx5…from the next candidate window, without a restart." | feature | verified | `fcitx5-sekka/README.en.md:455-458`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`、関連 E2E 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.en.md:462`、`fcitx5-sekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only…Both include the master dictionary (`master-dict.db`)" | feature | verified | `fcitx5-sekka/README.en.md:233-235`。`fcitx5-sekka/flake.nix:79-80`、`fcitx5-sekka/packaging/nfpm.yaml:46-47` |
| "`packages.x86_64-linux.default` of the flake in this repository provides the addon and the dictionary…`packages.x86_64-linux.fcitx5-with-sekka`…" | structure | verified | `fcitx5-sekka/README.en.md:239-243`。`fcitx5-sekka/flake.nix:108-115`、sidecar の `nix build` の出力、`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | aspirational | `fcitx5-sekka/README.en.md:245-256`（Queue #27）。日本語版の行と同じ（公開 fcitx5-sekka に flake が無い、モノレポに lock が無い） |
| NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | config | aspirational | `fcitx5-sekka/README.en.md:258-284`（Queue #28）。日本語版の行と同じ |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | aspirational | `fcitx5-sekka/README.en.md:288-289`（Queue #29）。日本語版の行と同じ（公開側に `nix.yml` が無い、narinfo → 404、libsekka 側の push は 403） |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.en.md:291-303`。キャッシュ `sekka` と公開鍵が在る |
| "Adding yourself to Nix's `trusted-users`…not recommended…This flake has no `nixConfig`" / "The cache only works when…`flake.lock`" | config | verified | `fcitx5-sekka/README.en.md:307-314`。`fcitx5-sekka/flake.nix` に `nixConfig` が無い、`:10` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | integration | aspirational | `fcitx5-sekka/README.en.md:318-333`（Queue #30）。日本語版の行と同じ（公開 fcitx5-sekka に `release.yml` も Release も無い） |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<version>-1~ubuntu26.04_amd64.deb`・`fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb` | structure | stale | `fcitx5-sekka/README.en.md:324`・`:342`。日本語版の行と同じ（libsekka の添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`） |
| "The fcitx5-sekka package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/README.en.md:328`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The dictionary is installed at `/usr/share/fcitx5/sekka/master-dict.db`, and its source and license at `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | `fcitx5-sekka/README.en.md:349-351`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57` |
| "No package is provided for these releases"（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外） | status | verified | `fcitx5-sekka/README.en.md:355-362`。`fcitx5-sekka/.github/workflows/release.yml:41` |
| "The master dictionary `master-dict.db` included in the packages…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…" | config | verified | `fcitx5-sekka/README.en.md:464-470`。`fcitx5-sekka/flake.nix:39-58`・`:85`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 15/15、コードフェンス行 22/22、表の行 44/44、箇条書きの行 27/27 が一致（`grep -c`）。`tools/tests/test_readme_install.py` 通過 |

## Doc: libsekka/.github/release-notes.md

<!-- 公開 libsekka の GitHub Release の本文（`libsekka/.github/workflows/release.yml:82` の `body_path`）。v0.12.0 の Release が
     できたので、主張はその Release と添付に照らして確かめた。今の Release の本文は orchestrator が `.` の名前に手で替えたもので、この文書とは表と例の2行が違う。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka is the Sekka kana-kanji conversion library (shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command). It is licensed under GPL-3.0-or-later." | structure | verified | `libsekka/.github/release-notes.md:1`。`libsekka/packaging/nfpm.yaml:27`・`:32-53` |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own libraries." | feature | verified | `libsekka/.github/release-notes.md:5`。`libsekka/.github/workflows/release.yml:31-39`、Release v0.12.0 の添付は `amd64`・`x86_64` だけ |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb`・`sudo dnf install` の例 | structure | stale | `libsekka/.github/release-notes.md:9`・`:16`。rpm の名前は Release v0.12.0 の添付と合う。.deb は添付が `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`（GitHub が `~` を `.` に替えた）で、この本文の `~` の名前と合わない。公開中の Release の本文は手で `.` に直してあり（`gh release view v0.12.0` の表と例）、モノレポのこのファイルとは違う。同じタグの再実行（`release.yml:82` の `body_path`）や次の版では `~` の本文に戻る |
| "The packages are not signed and are not served from a package repository…Check the downloads against the attached `SHA256SUMS`" | feature | verified | `libsekka/.github/release-notes.md:20-24`。`libsekka/packaging/` に署名の設定が無い、Release v0.12.0 に `SHA256SUMS` が付き `sha256sum -c` → 3つとも OK（ただし今の `SHA256SUMS` は手で差し替えたもの。workflow の作るものは `~` の名前で、そのままだと `--ignore-missing` を付けても .deb を確かめられない。Queue #31） |
| "install the fcitx5-sekka package of the same release from the fcitx5-sekka Releases as well; it depends on this package" | config | verified | `libsekka/.github/release-notes.md:26`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`。fcitx5-sekka の 0.12.0 の Release はまだ無い（公開の手順 4 の後にできる） |
| "No package is provided for these releases…" / "On Nix and NixOS, use the flake in this repository" | status | verified | `libsekka/.github/release-notes.md:28-37`。matrix は3つだけ（`release.yml:39`）、公開 libsekka に `flake.nix` がある |

## Doc: fcitx5-sekka/.github/release-notes.md

<!-- 公開 fcitx5-sekka の GitHub Release の本文（`fcitx5-sekka/.github/workflows/release.yml:95`）。fcitx5-sekka の Release はまだ無いので、
     workflow とパッケージの作り方、および libsekka v0.12.0 の Release の実績に照らして確かめた。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The packages contain the addon and the master dictionary generated from SKK-JISYO.L." | structure | verified | `fcitx5-sekka/.github/release-notes.md:1`。`fcitx5-sekka/packaging/nfpm.yaml:40-57` |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own fcitx5 (5.1.13 or later is required)." | feature | verified | `fcitx5-sekka/.github/release-notes.md:5`。`fcitx5-sekka/.github/workflows/release.yml:32-41`、`fcitx5-sekka/CMakeLists.txt:17` |
| 表（`fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb`／`fcitx5-sekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb` | structure | stale | `fcitx5-sekka/.github/release-notes.md:9`・`:16`。libsekka の .deb は公開 Release で `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` になっており、例の1つ目の名前と合わない。fcitx5-sekka の .deb も同じ作り方（`fcitx5-sekka/packaging/build-packages.sh:21`）で、GitHub に添付すれば `.` に替わる |
| "Each package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/.github/release-notes.md:13`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The packages are not signed and are not served from a package repository…`SHA256SUMS`" | feature | verified | `fcitx5-sekka/.github/release-notes.md:22-26`。`fcitx5-sekka/packaging/` に署名の設定が無い、`fcitx5-sekka/.github/workflows/release.yml:84-99` |
| "No package is provided for these releases" / "On Nix and NixOS, use the flake in this repository" | status | verified | `fcitx5-sekka/.github/release-notes.md:28-37`。`release.yml:41`、`fcitx5-sekka/flake.nix`（公開時にタグのツリーに入る） |
| "The fcitx5 addon is licensed under GPL-3.0-or-later." / "The master dictionary…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`." | config | verified | `fcitx5-sekka/.github/release-notes.md:39-43`。`fcitx5-sekka/packaging/nfpm.yaml:31`・`:46-47`・`:56-57`、`fcitx5-sekka/packaging/LICENSE.dictionary`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30`。`tools/tests/test_public_workflows.py` の `test_fcitx5_sekka_release_notes_dictionary_license` 通過 |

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

<!-- この監査ではまだ裁定の聞き取りをしていない。brief の指定どおり前回の監査は無い扱いで、active な `.project/research/` も無かった。
     下の行は、直前の監査（`.project/archive/017-version-0-12-0/research/DOCS-AUDIT.md` の User rulings、Queue # 9〜30）をそのまま写した履歴。
     #9・#10（憲章 IV の 5ms・1ms）は今回も unverifiable なので、accept-drift の裁定のまま Remediation queue に残した。
     #11・#12 は今回も読み取りのみの `gh` で verified。#13〜#16 は直っていて verified。
     #17〜#30 の裁定は「公開まで accept-drift」。libsekka は公開されたので、libsekka の主張は確かめ直した:
     #17・#20（`nix build github:YuSabo90002/libsekka`）は verified、#19・#22 の前半（Release と添付・`SHA256SUMS`）は verified で、Remediation queue から外した。
     #19・#22 の後半（.deb の名前）は公開で新しく分かった食い違いなので、別の番号（#31・#32）にした。
     #18・#21（libsekka の Cachix）は公開しても真にならず（push が 403）、裁定の前提（公開すれば真になる）が崩れたので Remediation queue に残し、裁定をし直す対象にした。
     #23〜#30（fcitx5-sekka）は fcitx5-sekka が未公開なので、裁定の前提どおり accept-drift のまま Remediation queue に残した。
     新しい食い違いは #31 以降。 -->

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
| 18 | accept-drift | 「3. (a)」（2026-12-04、M017 define）→「1. (a) 2. (a) 3. (b) 4. (a)」の「3. (b)」（2026-12-04、M018 define。公開後も Cachix への push が 403 のため、作者が token を作り直して登録し直すまで） | n/a (accept-drift) |
| 19 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 20 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 21 | accept-drift | 「3. (a)」（2026-12-04、M017 define）→「1. (a) 2. (a) 3. (b) 4. (a)」の「3. (b)」（2026-12-04、M018 define。公開後も Cachix への push が 403 のため、作者が token を作り直して登録し直すまで） | n/a (accept-drift) |
| 22 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 23 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 24 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 25 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 26 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 27 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 28 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 29 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 30 | accept-drift | 「3. (a)」（2026-12-04、M017 define。公開は ship と merge の後の手作業で、公開まで accept-drift） | n/a (accept-drift) |
| 37 | accept-drift | 「1. (a) 2. (a) 3. (b) 4. (a)」の「3. (b)」（2026-12-04、M018 define。作者が Cachix の token を作り直して登録し直すまで） | n/a (accept-drift) |
| 38 | accept-drift | 「1. (a) 2. (a) 3. (b) 4. (a)」の「3. (b)」（2026-12-04、M018 define。作者が Cachix の token を作り直して登録し直すまで） | n/a (accept-drift) |
| 31 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 32 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 33 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 34 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 35 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 36 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | no |
| 39 | accept-drift | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define。次の公開で確かめるまで） | n/a (accept-drift) |
| 40 | fix-code | 「1. (a) 2. (a) 3. (b) 4. (a)」の「1. (a)」（2026-12-04、M018 define） | no |

## Remediation queue

<!-- #9・#10 は M011 の accept-drift を保つ。#18・#21 は公開まで accept-drift の裁定だったが、公開後も真にならないので裁定をし直す。
     #23〜#30 は fcitx5-sekka の公開待ちで、裁定（公開まで accept-drift）の前提はまだ生きている。fcitx5-sekka を公開した後に確かめ直す。
     #31〜#36 は .deb の添付の名前（GitHub が `~` を `.` に替える）。文書を `.` に直す（fix-doc）か、パッケージの release の文字列から `~` を外す
     （fix-code。`build-packages.sh`・`nfpm.yaml` の `SEKKA_RELEASE`、`release.yml` の `SHA256SUMS` も一緒）かはユーザーが決める。
     どちらにしても、workflow の作る `SHA256SUMS`・本文と GitHub 上の添付の名前を一致させないと、毎回の手での差し替えが要る。 -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 18 | libsekka/README.md | "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | aspirational | NEEDS-USER | 公開後も Cachix への push が全件 403 で、キャッシュは空。`sekka` に書き込める token を作り直して両リポジトリの `CACHIX_AUTH_TOKEN` を置き換え、`master` か `v0.12.0` の `nix.yml` を再実行して narinfo が 200 になることを確かめる（#37・#38 と同じ原因）。それまでの間を accept-drift にし直すかも決める |
| 21 | libsekka/README.en.md | "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | aspirational | NEEDS-USER | #18 と同じ |
| 23 | fcitx5-sekka/README.md | "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | aspirational | NEEDS-USER | 裁定（公開まで accept-drift）のまま。公開の手順の残り（2 と 3 の間の `fcitx5-sekka/flake.lock`、3〜5）で真になる。lock は今は作れる（scratchpad で確かめた） |
| 24 | fcitx5-sekka/README.md | NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | aspirational | NEEDS-USER | #23 と同じ。公開 fcitx5-sekka に flake と flake.lock が載ると評価できる |
| 25 | fcitx5-sekka/README.md | "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | aspirational | NEEDS-USER | 裁定（公開まで accept-drift）のままだが、公開しても token を直さなければ libsekka と同じく 403 で真にならない。#18 の対処と一緒に決める |
| 26 | fcitx5-sekka/README.md | "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | aspirational | NEEDS-USER | 裁定（公開まで accept-drift）のまま。fcitx5-sekka の `v0.12.0` の公開で Release ができると真になる（表の名前は #34） |
| 27 | fcitx5-sekka/README.en.md | "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | aspirational | NEEDS-USER | #23 と同じ |
| 28 | fcitx5-sekka/README.en.md | NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | aspirational | NEEDS-USER | #24 と同じ |
| 29 | fcitx5-sekka/README.en.md | "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | aspirational | NEEDS-USER | #25 と同じ |
| 30 | fcitx5-sekka/README.en.md | "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | aspirational | NEEDS-USER | #26 と同じ |
| 31 | libsekka/README.md | 表（Ubuntu 26.04 LTS `libsekka_<版>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<版>-1~ubuntu26.04_amd64.deb` | stale | NEEDS-USER | GitHub の添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`。README を `.` に直す（fix-doc）か、release の文字列から `~` を外して作る名前と添付の名前を一致させる（fix-code。`SHA256SUMS` と本文の手での差し替えも要らなくなる）かを決める |
| 32 | libsekka/README.en.md | 表（Ubuntu 26.04 LTS `libsekka_<version>-1~ubuntu26.04_amd64.deb`…）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb` | stale | NEEDS-USER | #31 と同じ |
| 33 | libsekka/.github/release-notes.md | 表（Ubuntu 26.04 LTS `libsekka_<version>-1~ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb`・`sudo dnf install` の例 | stale | NEEDS-USER | #31 と同じ。公開中の v0.12.0 の本文は手で `.` に直してあり、このファイルと違う。どちらの方針でも、このファイル（`body_path`）を公開中の本文と一致させる |
| 34 | fcitx5-sekka/README.md | 表の Ubuntu 26.04 LTS の行（`libsekka_<版>-1~ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<版>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<版>-1~ubuntu26.04_amd64.deb` | stale | NEEDS-USER | #31 と同じ。fcitx5-sekka の公開の前に決めないと、fcitx5-sekka の Release でも `SHA256SUMS` と本文の手での差し替えが要る |
| 35 | fcitx5-sekka/README.en.md | 表の Ubuntu 26.04 LTS の行（`libsekka_<version>-1~ubuntu26.04_amd64.deb`・`fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb` | stale | NEEDS-USER | #34 と同じ |
| 36 | fcitx5-sekka/.github/release-notes.md | 表（`fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb`／`fcitx5-sekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1~ubuntu26.04_amd64.deb` | stale | NEEDS-USER | #34 と同じ |
| 37 | PUBLISHING.md | "キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ…の Actions の secret `CACHIX_AUTH_TOKEN` に登録する" | stale | NEEDS-USER | 登録済みの token では push が 403。作者が Cachix で `sekka` に書き込める token を作り直し、`gh secret set CACHIX_AUTH_TOKEN` で両リポジトリを置き換える（外部の作業で、milestone の中では行わない手順） |
| 38 | PUBLISHING.md | "`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く…`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | aspirational | NEEDS-USER | #37 を直せば真になる。push の失敗でジョブが緑のまま終わるので、`nix.yml` で push の成否（narinfo の存在など）を確かめて落とすか（fix-code）、今のまま手で確かめる手順を `PUBLISHING.md` の「1. …通ったことを確かめる」に足すか（fix-doc）も決める |
| 39 | PUBLISHING.md | "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | unverifiable | NEEDS-USER | .deb の名前が GitHub で替わるので、再実行で置き換わるか重複・失敗するかは実行しないと分からない。再実行すると手で直した `SHA256SUMS` と本文が `~` の版に戻る。#31 の方針（`~` を外す）なら名前が一致して元の主張どおりになる |
| 40 | .specify/memory/constitution.md | "既定ブランチ（`master`）での不安定なテストは許容されない（MUST NOT）。断続的に失敗するテストは隔離し、1開発サイクル以内に修正する" | stale | fix-code | `libsekka/src/dictionary/user_dict.rs:930` の `opening_skips_an_unparseable_value_when_rebuilding_the_sequence` が公開 libsekka v0.12.0 の `Nix` で断続的に失敗した（sled の lock の解放待ち、`:942`）。憲章どおり隔離し、再 open の前に lock の解放を待つなどで直し、回帰テストにする |
