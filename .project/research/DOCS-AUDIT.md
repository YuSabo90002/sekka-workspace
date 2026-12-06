# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M020 の点検。証拠は sidecar
     （Audited HEAD のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar の `nix build`・`nix develop --command …` でのみ実行した。
     brief は「前回の監査も changed set も無い」なので、引き継ぎ（`unchanged: `）は使わず、すべての主張を Audited HEAD で確かめ直した。
     前回の点検（M019、`.project/archive/019-libsekka-0-12-1/research/DOCS-AUDIT.md`、Audited HEAD `2cfa07c`）は主張の一覧の手がかりとして読んだ。
     2cfa07c..d183493 で `.project/` 以外に変わったのは3ファイルだけ: `PUBLISHING.md`（33〜49行目に「PR の取り込み（merge）」の節、17行を足した。
     それより後ろの行番号は 17 ずつずれた）、`libsekka/Cargo.toml`・`libsekka/Cargo.lock`（版を 0.12.1 に）。ほかの文書・コードの行番号は動いていない（`git diff --stat 2cfa07c d183493`）。
     公開の状態（`gh` と `git ls-remote` の読み取りだけで確かめた）: 公開 libsekka は master とタグ `v0.12.1` が `0fa5c3a`（`v0.12.0` は `e6c8133` のまま）、
     Release `libsekka v0.12.1`（Latest、添付4つ）。公開 fcitx5-sekka は master とタグ `v0.12.0` が `7e15d6e` のままで、`v0.12.1` は無い（`fcitx5-sekka/flake.lock` は libsekka `v0.12.0` を固定）。
     どちらもモノレポ HEAD のサブツリーと同じツリー（`git diff --quiet d183493:libsekka pub/libsekka`・`d183493:fcitx5-sekka pub/fcitx5-sekka` → 差なし）。
     origin の `refs/tags/mirror/libsekka` は `d183493`、`mirror/fcitx5-sekka` は `2cfa07c`（fcitx5-sekka はその後変わっていない）。
     前回の #41（PR #18 が CI の完了の前に merge された）は M019 の T002 で `PUBLISHING.md` に手順が書かれ、PR #19 はその手順どおり checks の完了の後に merge されたので verified になった。
     新しい食い違いは #42〜#44（libsekka 0.12.1 だけが公開され、文書の言う「同じ版の fcitx5-sekka」が無い）。
     push・tag・fetch・リモートへの書き込み・`cachix use`・`nix profile install`・workflow の再実行・PR の merge はしていない。
     `nix flake lock` は scratchpad に `git archive` で取り出したツリーでだけ実行した（lock は変わらなかった）。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-06
Audited HEAD: d183493f727b272691882cd4575551a8cc6feb29
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 286 |
| stale | 3 |
| aspirational | 0 |
| unverifiable | 3 |
| descriptive docs (no testable claims) | 446 |

Worst drift: libsekka の README（日英）と、公開中の Release `libsekka v0.12.1` の本文（`libsekka/.github/release-notes.md:26`）は「fcitx5 で使うときは同じ版の fcitx5-sekka のパッケージも入れる」と案内するが、fcitx5-sekka の Release は `v0.12.0` が最新で `v0.12.1` は無い（依存は `libsekka (>= 0.12.0)` なので 0.12.0 の fcitx5-sekka と組み合わせては入れられる）。M020 で fcitx5-sekka 0.12.1 を出せば解消する見込み。次点は無く、前回の #41（CI の通過の前の merge）は PR #19 で守られた。

実行した検証（いずれも sidecar、Audited HEAD）:

- M019 の Project verify の連鎖（`.project/archive/019-libsekka-0-12-1/plan/PLAN.md:5`。`mktemp` の代わりに scratchpad の固定のディレクトリへ `git archive` し、basetemp は `/tmp/inspect-docs-m020-e2e` へ替え、E2E は `-s` を付け、`cargo build --release --offline`・`check_libsekka_tag.sh`・`sekka_version.sh` と、lock をそのまま使う `nix build ./fcitx5-sekka --no-link` を足した）: `nix build ./libsekka --no-link` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` → `/nix/store/bvpfafkj6rds61pf3iik4swfv9rac9mh-fcitx5-sekka-0.12.0`、`nix build ./fcitx5-sekka --no-link`（lock の libsekka `v0.12.0` = `e6c8133`）→ `/nix/store/q4sz389nqvyxrv01d9rx3p2pnmajy6j2-fcitx5-sekka-0.12.0`、`git archive HEAD libsekka fcitx5-sekka` のツリーの `path:` ビルド2つも成功（`ARCHIVE_BUILDS_OK`）。`nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 153 passed。`cd libsekka && cargo build --offline` → Finished、`cargo build --release --offline` → Finished、`cargo cinstall --offline --release --prefix=… --libdir=lib` → 成功、`cargo test --offline` → lib 572 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → 警告なし。`cargo fmt --check` → exit 0。`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …`（`sekka>=0.12.0` を 0.12.1 で満たした）→ `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 120。`./bin/check_libsekka_tag.sh`（`fcitx5-sekka/` で）→ exit 0、`./bin/sekka_version.sh` → `0.12.0`。`(cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/inspect-docs-m020-e2e)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 525.43s (0:08:45)（xfail 0）。全体 `EXIT=0`（ログは sidecar の外の scratchpad）。
- flake の出力（上の store path を `ls`・`find`・`readelf -d`）: libsekka → `lib/libsekka.so`・`libsekka.so.0.12`・`libsekka.so.0.12.1`（SONAME `libsekka.so.0.12`）・`libsekka.a`・`lib/pkgconfig/sekka.pc`（`Version: 0.12.1`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool`。fcitx5-sekka（`bvpfafkj…`）→ `lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・`share/doc/fcitx5-sekka/DICTIONARY`。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,604kB − 21,380kB = 40,224kB（40.2MB）、辞書の mmap 分 33,428kB。`test_startup_timing.py` → 起動時間差 0.091ms（なし 8.877ms・あり 8.969ms の中央値）、maps 直後は sekka.so・辞書とも未ロード。`test_latency.py` → Ctrl-J 遅延 中央値 0.495ms・最大 0.684ms、`test_full_dict_latency.py` → 中央値 0.612ms（Nihongo、最大 0.870ms）・1.742ms（Kanji、最大 2.228ms）、起動後初回 0.930ms。`test_realtime_guide.py` の GUIDE-05（ガイド有りの1打鍵の往復）は最大 3.243ms（Kanji）。`[fulldict_db] 生成: 0.37秒 / 36597042バイト`。`test_fuzzy_reselect_order.py` → Henka 変換 位置 3・Jika 時間 19・Shinbu 新聞 2・Setsume 説明 0・Benkyo 勉強 0、候補数は基準線と同じ（270・660・363・95・40）。`test_nix_package.py` → `[nixpkg] 採用した辞書` は `bvpfafkj…-fcitx5-sekka-0.12.0` の `share/fcitx5/sekka/master-dict.db`（wrapper の `fcitx5-with-addons` の経路でも同じ store path）。
- 公開 flake（読み取りのみ）: `nix eval --raw github:YuSabo90002/libsekka#packages.x86_64-linux.default.outPath`（master `0fa5c3a`）と `…/libsekka/v0.12.1#…` → どちらも `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`（sidecar の `nix build ./libsekka` と同じ）。`nix eval --raw github:YuSabo90002/fcitx5-sekka#packages.x86_64-linux.default.outPath` → `/nix/store/q4sz389nqvyxrv01d9rx3p2pnmajy6j2-fcitx5-sekka-0.12.0`（sidecar の lock どおりのビルドと同じ）。fcitx5-sekka の lock: scratchpad の `git archive` のツリーで `nix flake lock "path:…/fcitx5-sekka"` → 既存の `flake.lock` とバイト単位で同じ（`cmp`）。
- `python3 -B tools/commitlint.py 2cfa07c..f5f68fb`（M019 の範囲）→ `9 commit subject(s) checked, all accepted`、exit 0。
- GitHub の読み取り（`gh`、読み取りのみ）: `gh pr view 19 --repo YuSabo90002/sekka-workspace` → `MERGED` 2026-12-04T16:19:08Z（作成 16:06:36Z）、merge commit `d183493`（親 `2cfa07c`・`f5f68fb`）、`gsd-path/M019` → `master`、head `f5f68fb`、レビュー 0 件、コメント 0 件。checks 6 件はすべて SUCCESS で、`startedAt` 16:06:43Z〜16:08:17Z、最後の完了は `e2e (isolated fcitx5)` 16:18:06Z（merge の前）。`gh run list` → PR の実行 47372266172（16:06:40Z 作成）・merge 後の `master` の実行 47374580999（`d183493`）は success。公開 libsekka: `CI`・`Nix` master `0fa5c3a`（47646370241・47646370339）、`Nix`・`Release` v0.12.1（47646385130・47646385035）がすべて success（1回目）。Release `libsekka v0.12.1`（Latest、2026-12-06T11:56:57Z）の添付は `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm`・`SHA256SUMS`、`gh release download` → `sha256sum -c SHA256SUMS` が3つとも OK、本文は `libsekka/.github/release-notes.md` と同じ（末尾の改行だけ違う）。公開 fcitx5-sekka: Release は `fcitx5-sekka v0.12.0`（Latest）が最新、実行の最新は 2026-12-04 の v0.12.0・master のもの（すべて success）。`gh secret list` → 両リポジトリに `CACHIX_AUTH_TOKEN`（2026-12-04T00:05:59Z・00:06:15Z）。`gh repo view` → `sekka-workspace` PRIVATE、`libsekka`・`fcitx5-sekka` PUBLIC。`gh api …/branches/master --jq .protected` → `false`、`gh api …/rulesets` → HTTP 403。
- Cachix の読み取り（`curl`・`gh run view --log`）: `https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`。narinfo → `05diamsllbpl3rq474hwiqpzczcd0lfs`（libsekka 0.12.1）200、`jk7ixjiclhvgac8393afcdmvlq0k9h14`（前の libsekka master）200、`q4sz389nqvyxrv01d9rx3p2pnmajy6j2`（fcitx5-sekka v0.12.0 = master）200。公開 libsekka の `Nix` 実行 47646370339（master）のログは `Pushing` 3行、v0.12.1 の 47646385130 は `Pushing` 0行（同じ store path が先に載った）、どちらも `Forbidden` 0行。
- 公開ミラーの状態: `pub/libsekka` → `0fa5c3a`（author・author date は元の `3afe2c7` と同じ）、`pub/fcitx5-sekka` → `7e15d6e`（公開の master と一致）。ローカルと origin の `mirror/libsekka` → `d183493`、`mirror/fcitx5-sekka` → `2cfa07c`。`git log mirror/libsekka..d183493 -- libsekka`・`git log mirror/fcitx5-sekka..d183493 -- fcitx5-sekka` → どちらも0件。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（sidecar の `ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3`（`version = "0.12.1"`）、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`・`hint.rs`、`libsekka/src/dictionary/` が実在。cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.12.0 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 120/120 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 366 passed in 525.43s (0:08:45)（xfail 0） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 153 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | sidecar の `ls -a .project` → `LESSONS.md`・`STATE.md`・`archive`。`.project/archive/001〜019` が実在し、最新は `019-libsekka-0-12-1`（M019 の ship `f5f68fb`、PR #19 の merge `d183493` に入っている） |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた（`sekka>=0.12.0`） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1）で実行: build Finished、cinstall 成功、test 全通過（lib 572 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed）、clippy 警告なし、fmt exit 0。PR #19 の `libsekka (Rust)` は SUCCESS |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 120 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行（`-s`・`-p no:cacheprovider`・`--basetemp=/tmp/inspect-docs-m020-e2e`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 366 passed in 525.43s (0:08:45)（xfail 0） |
| "全体の検証は、現在の milestone の `.project/plan/PLAN.md` の Project verify が正…計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（`ls -a .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/019-libsekka-0-12-1/plan/PLAN.md:5` に Project verify があり、同じ連鎖（`cargo build --release --offline`・`check_libsekka_tag.sh`・`sekka_version.sh`・lock どおりの `nix build ./fcitx5-sekka` を足し、E2E は `-s`）を実行して全段 `EXIT=0` |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`・`:786`（隔離 dbus-daemon）、`:101`（servicedir を書かない）、`:45`・`:128`・`:856-857`（HOME・XDG_CONFIG_HOME）、`:81`・`:139-140`・`:847`（DISPLAY 系を unset）。M018・M019 で `e2e` は変わっていない（`git diff --stat 367335d d183493 -- e2e` → 空） |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py 2cfa07c..f5f68fb`（M019 の範囲）→ `9 commit subject(s) checked, all accepted`、exit 0。PR #19 の `Commit Message Lint` は SUCCESS |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 153 passed。0.12.1 の公開の件名は英語（`pub/libsekka` の `0fa5c3a chore(libsekka): release 0.12.1`）。モノレポの対応するコミットは日本語の件名（`3afe2c7 T001: libsekka の版を 0.12.1 に上げる…`） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜019`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | sidecar の `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:2104`（`mod tests {`。M018・M019 で `capi.rs` は変わっていない） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:`。M018 で足した `user_dict.rs` のロック待ちと `sekka-dict-tool.rs` のテスト補助に `unsafe` は無い |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:914`（直前 `:907-913` に理由）、`:2376`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar で `cargo clippy --offline --all-targets -- -D warnings` → 警告なし。PR #19 の `libsekka (Rust)` は SUCCESS |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も PR #19 で SUCCESS |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:2104` の test モジュール（`cargo test` 通過）、`fcitx5-sekka/test/selection_keys_test.cpp`・`hint_key_test.cpp`・`basic_test.cpp` ほか、ctest 120/120 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33`・`e2e/test_candidate_paging.py`・`e2e/test_fuzzy_reselect_order.py`・`e2e/test_nix_package.py` 等が通過（366 passed in 525.43s (0:08:45)（xfail 0））、CI は `.github/workflows/ci.yml:95-112`（e2e ジョブ）と `:114-140`（nix ジョブ）、PR #19 の `e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)` は SUCCESS（merge の前に完了） |
| "既定ブランチ（`master`）での不安定なテストは許容されない（MUST NOT）。断続的に失敗するテストは隔離し、1開発サイクル以内に修正する" | status | verified | 前回までの #40（sled のロックで断続的に失敗したテスト）は M018 の T001（`d2598ef`）で直った: `libsekka/src/dictionary/user_dict.rs:157`（`LOCK_WAIT_LIMIT`）、`:178`（`open_sled_waiting_for_lock`）、`:205`、`:261`。M019 で `libsekka/src` は変わっていない（`git diff --stat 2cfa07c d183493` は `PUBLISHING.md`・`libsekka/Cargo.toml`・`libsekka/Cargo.lock` だけ）。sidecar の `cargo test` 通過。PR #19 の CI（実行 47372266172）・merge 後の `master` の CI（47374580999）・公開 libsekka の `CI`・`Nix`（master `0fa5c3a`、47646370241・47646370339）と `Nix`・`Release`（v0.12.1、47646385130・47646385035）はすべて success（1回目）。断続的な失敗は今回の範囲では見つからなかった |
| "本モジュールは、libsekkaから受け取った変換結果を忠実に表示…候補の並び替えやフィルタリング等…をfcitx5-sekka側で行ってはならない" | feature | verified | M018・M019 で `fcitx5-sekka/src` は変わっていない。fcitx5-sekka は libsekka の選択に従う: `fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:47`・`:172` 以降。候補の順を変える処理は無い。`fcitx5-sekka/test/selection_keys_test.cpp:111`・`:145` 通過 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.h`（`label()`・`layoutHint()` は fcitx5 の CandidateList の override、`:69`・`:73`）。`e2e/test_candidate_ui.py:33`・`:81`・`:110` 通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:663-692`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:40`（`FCITX_CONFIGURATION(`）。`SelectionKeys`・`CandidateLayout`（`:85-95`、`FCITX_CONFIG_ENUM_NAME` `:27`・`FCITX_CONFIG_ENUM_NAME_WITH_I18N` `:37`）も同じ枠組み |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:67-69`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`:140` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:41-52`・`README.en.md:46-57`（選び直しのキーの表）、`README.md:54-74`・`README.en.md:59-85`、SandS と sticky shift `README.md:129-159`・`README.en.md:155-188`、ヒントのキー `README.md:161-192`・`README.en.md:190-229`（M018 の README の変更は .deb の名前の2行ずつで、これらの行は動いていない）。表は実装 `libsekka/src/capi.rs:148-245`（`handle_selecting_key`）と `is_selecting_table_key`（`:262-284`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）は今回の標本で 5ms 未満（Ctrl-J 中央値 0.495〜1.742ms・最大 2.228ms、起動後初回 0.930ms、ガイド有りの1打鍵の往復の最大 3.243ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行））。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無い。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体の値（上の行）からは libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 で accept-drift（同 Queue #10） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過。実測は Ctrl-J 中央値 0.495〜1.742ms・最大 2.228ms、起動後初回 0.930ms、ガイド有りの1打鍵の往復の最大 3.243ms（`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行） |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,604kB − 21,380kB = 40,224kB（40.2MB）< 45MB、辞書の mmap 分 33,428kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.091ms（なし 8.877ms・あり 8.969ms の中央値）。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 33 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:767`）・`SekkaDictionaryFfi`（`:800`） |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:3`（`0.12.1`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.0)`）を cmake が満たした。flake も cargo-c で `lib/pkgconfig/` を出す |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 33 個に対し `catch_unwind` 36 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `d183493` は「Merge pull request #19 from YuSabo90002/gsd-path/M019」（親 `2cfa07c`・`f5f68fb`）。`gh pr view 19` → `MERGED`、base `master`、head `gsd-path/M019`、merge commit `d183493` |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | verified | `gh pr view 19 --json mergedAt,statusCheckRollup` → mergedAt 2026-12-04T16:19:08Z、6 件のチェックはすべて SUCCESS で、最後の完了は `e2e (isolated fcitx5)` 16:18:06Z（merge の約1分前）。PR の実行 47372266172 は 16:06:40Z 作成。前回の #41（PR #18 が CI の実行の作られる前に merge された）は M019 の T002（`763fe8b`）で `PUBLISHING.md:33-48` に「PR の取り込み（merge）」の手順として書かれ、その後の PR #19 はこの手順どおり。PR #18 の違反は過去の事実として残る（`gh pr view 18` → mergedAt 01:07:17Z、実行 47241970145 の作成 01:16:23Z）。`gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false`（強制の仕組みは無く、手順だけで守る） |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:10-29`（Rust の4ゲート）、`:31-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:95-112`（e2e）。`:114-140`（nix ジョブ）は表に無い追加のゲートで、表と矛盾しない。同じゲートを sidecar で実行して全通過（`.github/workflows` は M018・M019 で変わっていない） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | M018 で足した公開サブツリーのコメントは英語（`libsekka/src/dictionary/user_dict.rs:155-212`、`libsekka/bin/sekka-dict-tool.rs:815-821`、`libsekka/packaging/build-packages.sh:17-19`・`fcitx5-sekka/packaging/build-packages.sh:24-26`）。英語の文書は `README.en.md` 2つのほかに Release の本文 `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語だけ）がある。憲章が例外として名指しするのは `README.en.md` だけだが、Release の本文も公開ミラーの利用者に向けた英語の文書という同じ趣旨に当たる |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 12/12・fcitx5-sekka 15/15）、コードフェンス行（22/22・22/22）、表の行（`^\|`: 14/14・44/44）、箇条書きの行（20/20・27/27）が一致。M018 の変更は日英の同じ箇所（.deb の名前、libsekka `README.md:119`・`:134` ↔ `README.en.md:132`・`:147`、fcitx5-sekka `README.md:282`・`:299` ↔ `README.en.md:324`・`:342`）。`tools/tests/test_readme_install.py` が日英の両方を検査（153 passed に含まれる） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | verified | `PUBLISHING.md:3`・`:8-9`。`gh repo view` で `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC`（Queue #12 は M012 で accept-drift だが、読み取りのみの `gh` で確かめられる） |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | `git diff --quiet d183493:libsekka pub/libsekka` → 差なし（exit 0）、`git diff --quiet d183493:fcitx5-sekka pub/fcitx5-sekka` → 差なしで、公開ツリーはサブディレクトリの中身だけ（`e2e`・`.project`・`.planning`・ルートの `flake.nix` を含まない）。公開側の `flake.nix` はサブツリーの `libsekka/flake.nix`・`fcitx5-sekka/flake.nix` |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | M019 の `git show --name-only 3342d69 5f19082 497010c 798384b 3a9dd05 6e12241 f5f68fb`（plan 1件、build 5件、ship 1件）は `.project/` だけ（`.project/` 以外のパスの行 → 0）。`.project/` 以外の変更は `T002`（`763fe8b`、`PUBLISHING.md`）と `T001`（`3afe2c7`、`libsekka/Cargo.toml`・`Cargo.lock`）のもの |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `pub/libsekka` → `0fa5c3a`、`pub/fcitx5-sekka` → `7e15d6e`。`git ls-remote` の公開 master も `0fa5c3a…`・`7e15d6e…` で一致。`git rev-list --max-parents=0 pub/libsekka` → `ae9257e`（親の無い1つ） |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | ローカルの `mirror/libsekka` → `d183493`、`mirror/fcitx5-sekka` → `2cfa07c`。origin の `refs/tags/mirror/libsekka` → `d183493`、`refs/tags/mirror/fcitx5-sekka` → `2cfa07c`（`git ls-remote origin`）。fcitx5-sekka は 2cfa07c 以降に変わっていない（`git log mirror/fcitx5-sekka..d183493 -- fcitx5-sekka` → 0件）ので、どちらも公開した先頭の元と一致 |
| "公開は `master` に取り込んだ後に行う。GSD Path の ship は `gsd-path/M###` から `master` への PR を作り（またはすでにある PR を使い）、人が merge するまで待つ" | integration | verified | `PUBLISHING.md:35-36`。`.project/STATE.md` の `integration: pull-request`。PR #19（`gsd-path/M019` → `master`）は 2026-12-04T16:06:36Z に作られ、16:19:08Z に merge。公開（`0fa5c3a`、2026-12-06 の CI）は merge の後 |
| "PR の checks の完了を待つ。`gh pr checks <PR> --watch` などで、すべての checks が終わり、すべて成功したことを確かめてから merge する" / "checks がまだ1つも出ていない…ときも待つ" | command | verified | `PUBLISHING.md:38-42`。`gh pr checks --help` に `--watch`（"Watch checks until they finish"）がある。PR #19 は6件の checks がすべて SUCCESS で完了した後（最後 16:18:06Z）に merge（16:19:08Z）。`gh pr checks` は読み取りだけで、merge はしていない |
| "PR #18 は CI の実行が作られる約9分前、この状態で merge された" | status | verified | `PUBLISHING.md:41`。`gh pr view 18` → mergedAt 2026-12-04T01:07:17Z、`gh run list` → PR の実行 47241970145 の `createdAt` 01:16:23Z（約9分後） |
| "取り込みは merge commit か rebase merge で行う…squash merge はしない" | status | verified | `PUBLISHING.md:43-44`。PR #19 の取り込み `d183493` は親2つ（`2cfa07c`・`f5f68fb`）の merge commit |
| "`master` は保護されておらず、private のままでは rulesets も使えないので、必須チェックで強制できない" | config | verified | `PUBLISHING.md:47-48`。`gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false`、`gh api repos/YuSabo90002/sekka-workspace/rulesets` → HTTP 403 "Upgrade to GitHub Pro or make this repository public to enable this feature."、`gh repo view` → `PRIVATE` |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 153 passed（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過。公開 `0fa5c3a` の author と author date（`yuta`、2026-12-05T00:51:33+09:00）は元の `3afe2c7` と同じ |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`。`mirror/libsekka` が `d183493` に進み、公開 libsekka の先頭 `0fa5c3a` がそのツリーと一致するのは `--push` した跡と合う |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `ref: v…`）、`fcitx5-sekka/.github/workflows/release.yml:47-57` も同じ。`./bin/sekka_version.sh` → `0.12.0`、公開 libsekka に `v0.12.0`（`e6c8133`）があり、公開 fcitx5-sekka の `CI` master・`Release` v0.12.0 は success |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.12.0`）、`fcitx5-sekka/bin/sekka_version.sh` がその行を読む（→ `0.12.0`）。`:29` は `sekka>=0.12.0` で、sidecar の 0.12.1 の libsekka（`libsekka/Cargo.toml:3`）でも満たした。fcitx5-sekka はまだ libsekka 0.12.0 を参照する（M019 は fcitx5-sekka を変えない、`.project/archive/019-libsekka-0-12-1/plan/PLAN.md` の Wave 1） |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | 実行 → `mirror/libsekka..d183493 -- libsekka`・`mirror/fcitx5-sekka..d183493 -- fcitx5-sekka` はどちらも0件（公開済み、または変更なし） |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v0.*'` → `v0.1.0`〜`v0.6.0` だけで、公開版の `v0.7.0`〜`v0.12.1` はローカルに無い。公開 libsekka には `v0.12.0`・`v0.12.1`、公開 fcitx5-sekka には `v0.12.0` がある（`git ls-remote`）。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける" | config | verified | `PUBLISHING.md:152`。`git tag -l 'v0.*'` に `v0.7`〜`v0.12` は無い。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:106-137`。0.12.0 は両方をこの順で公開した（libsekka `v0.12.0` `e6c8133` → fcitx5-sekka `v0.12.0` `7e15d6e` → origin の `mirror/*`）。libsekka 0.12.1 は libsekka だけの公開で、1・2・5 に当たる: 公開 master `0fa5c3a`、タグ `v0.12.1` → `0fa5c3a`、Release 2026-12-06T11:56:57Z、origin の `mirror/libsekka` → `d183493`。fcitx5-sekka は変わっていないので 3・4 は無い |
| "最初のリリースの前に、作者が手で次を済ませておく…Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る" | status | verified | `PUBLISHING.md:98-99`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、narinfo が 200 を返す（下の行） |
| "キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ…の Actions の secret `CACHIX_AUTH_TOKEN` に登録する" | status | verified | `PUBLISHING.md:100-103`。`gh secret list` → 両リポジトリに `CACHIX_AUTH_TOKEN`（2026-12-04T00:05:59Z・00:06:15Z）。その後の公開 libsekka の `Nix`（47646370339、master `0fa5c3a`）のログに `Pushing` 3行、`Forbidden` は0行。narinfo `05diamsllbpl3rq474hwiqpzczcd0lfs`（libsekka 0.12.1）・`q4sz389nqvyxrv01d9rx3p2pnmajy6j2`（fcitx5-sekka v0.12.0）→ どれも 200 |
| "secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる" | feature | verified | `PUBLISHING.md:104`。`libsekka/.github/workflows/nix.yml:28-32`・`fcitx5-sekka/.github/workflows/nix.yml:34-38`（`authToken` だけに渡す）。前回の点検で、push が全件 403 でも `Nix` の実行が success で終わったことを確かめた（公開 libsekka の実行 47228898954・47228889203） |
| "`fcitx5-sekka/flake.nix` の入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>` で、その版の公開 libsekka に `flake.nix` があってはじめて lock できる（`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る）" | status | verified | `PUBLISHING.md:111-113`。`fcitx5-sekka/flake.nix:7`（`github:YuSabo90002/libsekka/v0.12.0`）。モノレポに `fcitx5-sekka/flake.lock` が `9098a99`（M018 の T002）で入った。`nodes.libsekka.original` は `{owner: YuSabo90002, repo: libsekka, ref: v0.12.0, type: github}`、locked rev `e6c8133` |
| "`nix flake lock ./fcitx5-sekka` / `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` / `git add fcitx5-sekka/flake.lock` / `git commit …`" と "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の `nodes.libsekka.original.ref` が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる" | command | verified | `PUBLISHING.md:121-129`。scratchpad に `git archive HEAD libsekka fcitx5-sekka` で取り出したツリーで `nix flake lock "path:…/fcitx5-sekka"` → 既存の `flake.lock` と同じ（`cmp` → 一致）。sidecar で `./bin/check_libsekka_tag.sh` → exit 0（lock の `original.ref` `v0.12.0` = `v` + `0.12.0`）。`git add`・`git commit` は実行していない |
| "`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く…`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | `PUBLISHING.md:139-142`。公開 libsekka の `Nix` master（47646370339）・v0.12.1（47646385130）が success。master の実行のログに `Pushing` 3行・`Forbidden` 0行（v0.12.1 の実行は同じ store path が載った後で `Pushing` 0行）。`nix eval --raw github:YuSabo90002/libsekka/v0.12.1#packages.x86_64-linux.default.outPath` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`（sidecar の `nix build ./libsekka` と同じ）、narinfo → 200。fcitx5-sekka の v0.12.0 の出力 `q4sz389nq…` の narinfo も 200 |
| "`release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、`bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…GitHub Release を作って .deb・.rpm と `SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | `PUBLISHING.md:143-146`。公開 libsekka の `Release` v0.12.1（47646385035）が success（1回目）で、Release `libsekka v0.12.1`（Latest）に `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm`・`SHA256SUMS`。`gh release download v0.12.1` → `sha256sum -c SHA256SUMS` が3つとも OK、本文は `libsekka/.github/release-notes.md` と同じ（末尾の改行だけ違う）。fcitx5-sekka は v0.12.0 の Release（47247430186）のまま |
| "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | feature | unverifiable | `PUBLISHING.md:147-148`。同じタグで `release.yml` を再実行した実績は両リポジトリとも無い（`gh run list` の `Release` はタグごとに1件、v0.12.1 も attempt 1）。`softprops/action-gh-release` が既存の添付を置き換え、重複しないことは再実行しないと確かめられない（外部の状態を変えるので実行していない） |
| "再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの再実行では直らない" | feature | verified | `PUBLISHING.md:149-150`。`fcitx5-sekka/.github/workflows/release.yml:18-19` のコメントと同じ趣旨。libsekka v0.12.0 の `~` の名前の食い違いは、同じタグの再実行ではなく M018 の修正（`9098a99`）と手での差し替えで直した |
| "版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは、`fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ…も同じ版に上げる。一致しないと `fcitx5-sekka/bin/check_libsekka_tag.sh` が落ち、公開側の `nix.yml`・`release.yml` が止まる" | config | verified | `PUBLISHING.md:170-173`。`fcitx5-sekka/flake.nix:7`（`v0.12.0`）・`CMakeLists.txt:28`（`0.12.0`）・`flake.lock` の `original.ref`（`v0.12.0`）が一致し、`./bin/check_libsekka_tag.sh` → exit 0。不一致で exit 1 は `fcitx5-sekka/bin/check_libsekka_tag.sh:25-26`。公開側の `nix.yml:24-25` が最初にこれを実行する |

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
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:55`（M018 の変更で `:54` から1行ずれた）、`e2e/test_mru_learning.py:180` 通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い。`FORMAT_VERSION = 2` は両版で同じ |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama` |
| "上記以外のファイルはコードを移植していない…意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）" | feature | verified | `libsekka/README.md:242`。Kiyoka の SPDX は上の6ファイルだけ。逸脱: `libsekka/src/context.rs:2272`、`libsekka/src/capi.rs:135`。その並べ方は公開 0.10.0（`e2f1545`）に無く公開 0.11.0（`842cca7`）にある |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる" | feature | verified | `libsekka/README.md:58-59`。`libsekka/flake.nix:14`・`:69`・`:74-77`（`x86_64-linux` だけ）、公開 Release v0.12.1 の添付は x86_64 の .deb・.rpm だけ |
| "このリポジトリの flake の `packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.12`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`bin/sekka-dict-tool`）。x86_64-linux 以外のシステムには出力が無い" | structure | verified | `libsekka/README.md:65-67`。`libsekka/flake.nix:74-77`。sidecar の `nix build ./libsekka` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1` に `lib/libsekka.so.0.12`（SONAME `libsekka.so.0.12`、`readelf -d`）・`lib/pkgconfig/sekka.pc`（`Version: 0.12.1`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool` が実在 |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.md:69-78`。公開 libsekka の master `0fa5c3a` に `flake.nix`・`flake.lock` がある。`nix eval --raw github:YuSabo90002/libsekka#packages.x86_64-linux.default.outPath` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1` で、sidecar で実際にビルドした store path と同じ。`nix profile install` は手元のプロファイルを変えるので実行していない（同じ flake の出力を入れる） |
| "新しい Nix では `nix profile install` の代わりに `nix profile add` でもよい" | command | verified | `libsekka/README.md:73`。`nix (Nix) 2.35.6`、`nix profile add --help` が使える |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | integration | verified | `libsekka/README.md:85-86`。公開 libsekka の master `0fa5c3a` の `Nix`（47646370339）がビルドして push し（`Pushing` 3行、`Forbidden` 0行）、`https://sekka.cachix.org/05diamsllbpl3rq474hwiqpzczcd0lfs.narinfo` → 200（sidecar の `nix build ./libsekka` と同じ store path）。前の master の出力 `jk7ixjiclhvgac8393afcdmvlq0k9h14` の narinfo も 200 |
| "`cachix use sekka`" / "`nix.settings.substituters = [ \"https://sekka.cachix.org\" ];` …公開鍵の値は <https://sekka.cachix.org> のページに出ているものをそのまま写す" | config | verified | `libsekka/README.md:88-100`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、narinfo が 200 を返す（上の行）。`cachix use` は実行していない |
| "自分を Nix の `trusted-users` に足すことや `accept-flake-config` を有効にすることは勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `libsekka/README.md:102-110`。`grep -n nixConfig libsekka/flake.nix` → 0 件。`libsekka/flake.nix:5`、`libsekka/flake.lock` |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する…（[Releases](https://github.com/YuSabo90002/libsekka/releases)）"、"各 Release には…`SHA256SUMS` も付いている" | integration | verified | `libsekka/README.md:114-117`・`:129-131`。`v0.12.1` の push で `Release`（47646385035）が success、Release `libsekka v0.12.1` に .deb・.rpm 2つ・`SHA256SUMS`。`gh release download` → `sha256sum -c SHA256SUMS` が3つとも OK |
| 表（Ubuntu 26.04 LTS `libsekka_<版>-1.ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<版>-1.ubuntu26.04_amd64.deb` | structure | verified | `libsekka/README.md:119`・`:134`。Release v0.12.1 の添付は `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm` で表と一致。パッケージを作るスクリプトも同じ名前で書く（`libsekka/packaging/build-packages.sh:14-15`・`:145`）。`tools/tests/test_readme_install.py` の `test_deb_のファイル名にチルダが無い` 通過 |
| "パッケージは共有ライブラリ・`sekka.pc`・C ヘッダ・`sekka-dict-tool` を入れる。マスター辞書は含まない" | structure | verified | `libsekka/README.md:141-142`。`libsekka/packaging/nfpm.yaml:32-53` |
| "fcitx5 で使うときは、同じ版の fcitx5-sekka のパッケージも一緒に入れる" | integration | stale | `libsekka/README.md:142-143`。libsekka の最新の Release は `libsekka v0.12.1`（2026-12-06）だが、fcitx5-sekka の Release は `v0.12.0` が最新で `v0.12.1` は無い（`gh release list --repo YuSabo90002/fcitx5-sekka`）。0.12.0 までは両方に同じ版があった。fcitx5-sekka 0.12.0 の .deb は `Depends: libsekka (>= 0.12.0)` なので libsekka 0.12.1 と組み合わせて入れられるが、文書の言う「同じ版」は今は存在しない |
| "次の版にはパッケージを作らない…Debian 13・12…Ubuntu 24.04・22.04…RHEL 8・9・10…x86_64 以外" | status | verified | `libsekka/README.md:146-156`。`libsekka/.github/workflows/release.yml:39` の matrix はこの3つだけで、Release v0.12.1 の添付も Ubuntu 26.04・Fedora 44・45 の3つだけ。`fcitx5-sekka/CMakeLists.txt:17`（`Fcitx5Core 5.1.13`） |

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
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:55`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認（`8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | 上の6ファイルの2行目 |
| "No code was ported into the other files…some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0)." | feature | verified | `libsekka/README.en.md:260`。`libsekka/src/context.rs:2272`、`libsekka/src/capi.rs:135`、公開 0.10.0 の `e2f1545` には無く公開 0.11.0 の `842cca7` にある並べ方 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only, through Nix (the flake) or as .deb and .rpm packages on GitHub Releases" | feature | verified | `libsekka/README.en.md:69-70`。`libsekka/flake.nix:14`・`:69`、公開 Release v0.12.1 の添付 |
| "`packages.x86_64-linux.default` of the flake in this repository provides libsekka (`lib/libsekka.so.0.12`, `lib/pkgconfig/sekka.pc`…`bin/sekka-dict-tool`). There are no outputs for systems other than x86_64-linux." | structure | verified | `libsekka/README.en.md:76-78`。日本語版と同じ確認（sidecar の `nix build ./libsekka` の出力、`sekka.pc` の `Version: 0.12.1`） |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.en.md:80-89`。日本語版の行と同じ（公開 flake の outPath `05diamsll…-libsekka-0.12.1` が sidecar でビルドした store path と同じ） |
| "On newer Nix, `nix profile add` can be used instead of `nix profile install`" | command | verified | `libsekka/README.en.md:84`。`nix profile add --help` が使える |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | verified | `libsekka/README.en.md:96-97`。日本語版の行と同じ（narinfo `05diamsll…` → 200、`Forbidden` 0行） |
| "`cachix use sekka`" / "`nix.settings.substituters`…Copy the public key exactly as shown on the <https://sekka.cachix.org> page." | config | verified | `libsekka/README.en.md:98-111`。`https://sekka.cachix.org/nix-cache-info` が応答し、narinfo が 200 を返す |
| "Adding yourself to Nix's `trusted-users` or enabling `accept-flake-config` is not recommended…This flake has no `nixConfig`" / "The cache only works when the package is built with the nixpkgs pinned by this flake's `flake.lock`" | config | verified | `libsekka/README.en.md:115-122`。`libsekka/flake.nix` に `nixConfig` が無い、`:5` と `libsekka/flake.lock` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages"、"Each Release also has `SHA256SUMS`" | integration | verified | `libsekka/README.en.md:126-129`・`:142-144`。日本語版の行と同じ（Release v0.12.1 と添付、`sha256sum -c` OK） |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1.ubuntu26.04_amd64.deb`…）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `libsekka/README.en.md:132`・`:147`（前回の Queue #32。解消）。日本語版の行と同じ（添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`） |
| "The package installs the shared library, `sekka.pc`, the C header and `sekka-dict-tool`. It does not include the master dictionary" | structure | verified | `libsekka/README.en.md:154-155`。`libsekka/packaging/nfpm.yaml:32-53` |
| "To use it with fcitx5, install the fcitx5-sekka package of the same release as well." | integration | stale | `libsekka/README.en.md:156`。日本語版の行と同じ（libsekka v0.12.1 に対する fcitx5-sekka v0.12.1 の Release が無い） |
| "No package is provided for these releases…Debian 13…Debian 12…Ubuntu 24.04 LTS and Ubuntu 22.04 LTS…RHEL 8, 9 and 10 (including EPEL)…Any architecture other than x86_64." | status | verified | `libsekka/README.en.md:160-168`。`libsekka/.github/workflows/release.yml:39`、`fcitx5-sekka/CMakeLists.txt:17` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 12/12、コードフェンス行 22/22、表の行 14/14、箇条書きの行 20/20 が一致（`grep -c`）。M018 の変更は日英の同じ2行ずつ（`README.md:119`・`:134` ↔ `README.en.md:132`・`:147`）。`tools/tests/test_readme_install.py` が日英の両方を検査し、153 passed に含まれる |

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
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる。どちらもマスター辞書（`master-dict.db`）を含む" | feature | verified | `fcitx5-sekka/README.md:196-198`。`fcitx5-sekka/flake.nix:15`・`:79-80`・`:103`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:69-70`。公開 Release v0.12.0 の添付は x86_64 の .deb・.rpm だけで、.deb の中に `./usr/share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト） |
| "flake の `packages.x86_64-linux.default` がアドオンと辞書を出す（`lib/fcitx5/sekka.so`、`share/fcitx5/` の `sekka.conf`、`share/fcitx5/sekka/master-dict.db`）。`packages.x86_64-linux.fcitx5-with-sekka` は Sekka を組み込んだ fcitx5" | structure | verified | `fcitx5-sekka/README.md:202-205`。`fcitx5-sekka/flake.nix:108-115`。sidecar の `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` → `/nix/store/bvpfafkj6rds61pf3iik4swfv9rac9mh-fcitx5-sekka-0.12.0`、`lib/fcitx5/sekka.so`・2つの `sekka.conf`・`master-dict.db`（`-r--r--r--`）・`share/doc/fcitx5-sekka/DICTIONARY` が実在。lock どおりの `nix build ./fcitx5-sekka` → `q4sz389nq…`。`fcitx5-with-sekka` は公開 flake で評価できる（`0ykn5dcl…-fcitx5-with-addons-5.1.23`）。`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | verified | `fcitx5-sekka/README.md:207-218`（前回の Queue #23。解消）。公開 fcitx5-sekka の master `7e15d6e` に `flake.nix`・`flake.lock` がある。`nix eval --raw github:YuSabo90002/fcitx5-sekka/v0.12.0#packages.x86_64-linux.default.outPath` → `/nix/store/q4sz389nqvyxrv01d9rx3p2pnmajy6j2-fcitx5-sekka-0.12.0`（sidecar で lock どおりにビルドした store path と同じ）、`github:YuSabo90002/fcitx5-sekka#packages.x86_64-linux.fcitx5-with-sekka.outPath` も評価できる。`nix profile install` は実行していない |
| NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | config | verified | `fcitx5-sekka/README.md:220-244`（前回の Queue #24。解消）。`git ls-remote https://github.com/NixOS/nixpkgs refs/heads/nixos-26.11` → ブランチが在る。`sekka.packages.x86_64-linux.default` は公開 flake で評価できる（上の行）。出力名は `fcitx5-sekka/flake.nix:110` と一致、辞書が `XDG_DATA_DIRS` から見つかることは `e2e/test_nix_package.py` の wrapper の経路で通過。NixOS のシステム全体のビルドはしていない |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | integration | verified | `fcitx5-sekka/README.md:248-249`（前回の Queue #25。解消）。公開 fcitx5-sekka の `nix.yml`（`fcitx5-sekka/.github/workflows/nix.yml:7-9`・`:34-41`）が v0.12.0（47247430176）と master（47247422515）で success、ログは `Pushing /nix/store/…` で `Forbidden` は0行。出力 `q4sz389nqvyxrv01d9rx3p2pnmajy6j2-fcitx5-sekka-0.12.0`（`nix eval github:YuSabo90002/fcitx5-sekka/v0.12.0#…default.outPath`）の narinfo → 200。workflow がビルドするのは `.#default` だけで、`fcitx5-with-sekka`（`0ykn5dcl…`）の narinfo は 404（README は「ビルド結果」と書くだけで、どの出力かは言っていない） |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.md:251-263`。`https://sekka.cachix.org/nix-cache-info` が応答し、narinfo が 200 を返す（上の行） |
| "`trusted-users`…`accept-flake-config`…は勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `fcitx5-sekka/README.md:265-273`。`grep -n nixConfig fcitx5-sekka/flake.nix` → 0 件、`fcitx5-sekka/flake.nix:10`（`nixpkgs.follows = "libsekka/nixpkgs"`） |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | integration | verified | `fcitx5-sekka/README.md:277-293`（前回の Queue #26。解消）。公開 fcitx5-sekka の `v0.12.0` の push で `Release`（47247430186）が success、Release `fcitx5-sekka v0.12.0` に `fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-0.12.0-1.fc44.x86_64.rpm`・`fcitx5-sekka-0.12.0-1.fc45.x86_64.rpm`・`SHA256SUMS`（`sha256sum -c` → 3つとも OK）。libsekka 側も同じ（Release v0.12.0） |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<版>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/README.md:282`・`:299`（前回の Queue #34。M018 の `9098a99` で直った）。両 Release の添付は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb` で一致。作る名前も同じ（`fcitx5-sekka/packaging/build-packages.sh:21`・`:197`）。`tools/tests/test_readme_install.py` 通過 |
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
| "Prebuilt binaries are provided for Linux on x86_64 only…Both include the master dictionary (`master-dict.db`)" | feature | verified | `fcitx5-sekka/README.en.md:233-235`。`fcitx5-sekka/flake.nix:79-80`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`。日本語版と同じ（Release v0.12.0 の .deb に辞書） |
| "`packages.x86_64-linux.default` of the flake in this repository provides the addon and the dictionary…`packages.x86_64-linux.fcitx5-with-sekka`…" | structure | verified | `fcitx5-sekka/README.en.md:239-243`。`fcitx5-sekka/flake.nix:108-115`、sidecar の `nix build` の出力（`bvpfafkj…`・`q4sz389nq…`）、`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | verified | `fcitx5-sekka/README.en.md:245-256`（前回の Queue #27。解消）。日本語版の行と同じ（公開 flake の outPath `q4sz389nq…` が sidecar のビルドと同じ） |
| NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | config | verified | `fcitx5-sekka/README.en.md:258-284`（前回の Queue #28。解消）。日本語版の行と同じ |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | verified | `fcitx5-sekka/README.en.md:288-289`（前回の Queue #29。解消）。日本語版の行と同じ（`q4sz389nq…` の narinfo → 200） |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.en.md:291-303`。キャッシュ `sekka` が応答し、narinfo が 200 を返す |
| "Adding yourself to Nix's `trusted-users`…not recommended…This flake has no `nixConfig`" / "The cache only works when…`flake.lock`" | config | verified | `fcitx5-sekka/README.en.md:307-314`。`fcitx5-sekka/flake.nix` に `nixConfig` が無い、`:10` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | integration | verified | `fcitx5-sekka/README.en.md:318-333`（前回の Queue #30。解消）。日本語版の行と同じ（Release `fcitx5-sekka v0.12.0`） |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<version>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/README.en.md:324`・`:342`（前回の Queue #35。解消）。日本語版の行と同じ |
| "The fcitx5-sekka package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/README.en.md:328`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The dictionary is installed at `/usr/share/fcitx5/sekka/master-dict.db`, and its source and license at `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | `fcitx5-sekka/README.en.md:349-351`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57` |
| "No package is provided for these releases"（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外） | status | verified | `fcitx5-sekka/README.en.md:355-362`。`fcitx5-sekka/.github/workflows/release.yml:41` |
| "The master dictionary `master-dict.db` included in the packages…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…" | config | verified | `fcitx5-sekka/README.en.md:464-470`。`fcitx5-sekka/flake.nix:39-58`・`:85`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 15/15、コードフェンス行 22/22、表の行 44/44、箇条書きの行 27/27 が一致（`grep -c`）。M018 の変更は日英の同じ2行ずつ（`README.md:282`・`:299` ↔ `README.en.md:324`・`:342`）。`tools/tests/test_readme_install.py` 通過 |

## Doc: libsekka/.github/release-notes.md

<!-- 公開 libsekka の GitHub Release の本文（`libsekka/.github/workflows/release.yml:82` の `body_path`）。v0.12.0 の Release の本文は
     M018 の後のこの文書と同じ（表と例が `.` の名前）。主張はその Release と添付に照らして確かめた。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka is the Sekka kana-kanji conversion library (shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command). It is licensed under GPL-3.0-or-later." | structure | verified | `libsekka/.github/release-notes.md:1`。`libsekka/packaging/nfpm.yaml:27`・`:32-53` |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own libraries." | feature | verified | `libsekka/.github/release-notes.md:5`。`libsekka/.github/workflows/release.yml:31-39`、Release v0.12.1 の添付は `amd64`・`x86_64` だけ |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1.ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb`・`sudo dnf install` の例 | structure | verified | `libsekka/.github/release-notes.md:9`・`:16`。Release v0.12.1 の添付 `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm` と一致。公開中の Release の本文（`gh release view v0.12.1 --json body`）はこのファイルと同じ表と例（末尾の改行だけ違う）。作る名前も同じ（`libsekka/packaging/build-packages.sh:145`） |
| "The packages are not signed and are not served from a package repository…Check the downloads against the attached `SHA256SUMS`" | feature | verified | `libsekka/.github/release-notes.md:20-24`。`libsekka/packaging/` に署名の設定が無い。Release v0.12.1 の `SHA256SUMS` は3つの添付と同じ名前で、`sha256sum -c SHA256SUMS` → 3つとも OK。workflow は添付するファイルの名前で `SHA256SUMS` を書く（`libsekka/.github/workflows/release.yml:71-75`） |
| "install the fcitx5-sekka package of the same release from the fcitx5-sekka Releases as well; it depends on this package" | config | stale | `libsekka/.github/release-notes.md:26`。この本文は公開中の Release `libsekka v0.12.1` の本文でもあるが、fcitx5-sekka の Release は `v0.12.0` が最新で、同じ版 `v0.12.1` は無い（`gh release list --repo YuSabo90002/fcitx5-sekka`）。依存（`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`、fcitx5-sekka v0.12.0 の .deb の `Depends: libsekka (>= 0.12.0), libfcitx5core7`）は今も成り立ち、0.12.0 の Release では同じ版がそろっていた |
| "No package is provided for these releases…" / "On Nix and NixOS, use the flake in this repository" | status | verified | `libsekka/.github/release-notes.md:28-37`。matrix は3つだけ（`release.yml:39`）、公開 libsekka に `flake.nix` がある |

## Doc: fcitx5-sekka/.github/release-notes.md

<!-- 公開 fcitx5-sekka の GitHub Release の本文（`fcitx5-sekka/.github/workflows/release.yml:95`）。fcitx5-sekka の Release v0.12.0 が
     できたので、主張はその Release・添付・本文に照らして確かめた。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The packages contain the addon and the master dictionary generated from SKK-JISYO.L." | structure | verified | `fcitx5-sekka/.github/release-notes.md:1`。`fcitx5-sekka/packaging/nfpm.yaml:40-57`。Release v0.12.0 の .deb の中に `./usr/lib/x86_64-linux-gnu/fcitx5/sekka.so` と `./usr/share/fcitx5/sekka/master-dict.db` |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own fcitx5 (5.1.13 or later is required)." | feature | verified | `fcitx5-sekka/.github/release-notes.md:5`。`fcitx5-sekka/.github/workflows/release.yml:32-41`、`fcitx5-sekka/CMakeLists.txt:17`。Release v0.12.0 の添付は `amd64`・`x86_64` だけ |
| 表（`fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb`／`fcitx5-sekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/.github/release-notes.md:9`・`:16`（前回の Queue #36。M018 の `9098a99` で直った）。Release v0.12.0 の添付 `fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-0.12.0-1.fc44.x86_64.rpm`・`fcitx5-sekka-0.12.0-1.fc45.x86_64.rpm` と、libsekka の添付 `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` に一致。公開中の本文はこのファイルと同じ |
| "Each package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/.github/release-notes.md:13`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`。Release v0.12.0 の .deb の control は `Depends: libsekka (>= 0.12.0), libfcitx5core7` |
| "The packages are not signed and are not served from a package repository…`SHA256SUMS`" | feature | verified | `fcitx5-sekka/.github/release-notes.md:22-26`。`fcitx5-sekka/packaging/` に署名の設定が無い、`fcitx5-sekka/.github/workflows/release.yml:84-99`。Release v0.12.0 の `sha256sum -c SHA256SUMS` → 3つとも OK |
| "No package is provided for these releases" / "On Nix and NixOS, use the flake in this repository" | status | verified | `fcitx5-sekka/.github/release-notes.md:28-37`。`release.yml:41`、公開 fcitx5-sekka に `flake.nix`・`flake.lock` がある |
| "The fcitx5 addon is licensed under GPL-3.0-or-later." / "The master dictionary…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`." | config | verified | `fcitx5-sekka/.github/release-notes.md:39-43`。`fcitx5-sekka/packaging/nfpm.yaml:31`・`:46-47`・`:56-57`、`fcitx5-sekka/packaging/LICENSE.dictionary`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30`。Release v0.12.0 の .deb に `./usr/share/doc/fcitx5-sekka/LICENSE.dictionary`。`tools/tests/test_public_workflows.py` の `test_fcitx5_sekka_release_notes_dictionary_license` 通過 |


## Descriptive docs

<!-- 下の文書は凍結した履歴（.planning/・specs/）や GSD Path の配布側の説明で、この製品について確かめられる主張を持たないか、主張が依存先（GSD Path）の内部の説明にとどまる。 -->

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

<!-- この監査ではまだ裁定の聞き取りをしていない。下の表は前回の監査（M019、Audited HEAD `2cfa07c`）の User rulings をそのまま写した（順も Planned の値も変えていない）。
     #9・#10（憲章 IV の 5ms・1ms）は今回も unverifiable なので、accept-drift の裁定のまま Remediation queue に残した。
     #39（同じタグでの release.yml の再実行）は libsekka v0.12.1 でも再実行の実績が無く unverifiable のまま。裁定（accept-drift、次の公開で確かめるまで）を保つ。
     #41（PR #18 が CI の完了の前に merge された）は M019 の T002（`763fe8b`）で `PUBLISHING.md:33-48` に手順が書かれ、PR #19 はその手順どおりに merge されたので verified になり、queue から外した。
     ほかの行（#11〜#38・#40）は前回までに verified になっている。表の値は監査では書き換えない。
     新しい食い違いは #42〜#44（libsekka 0.12.1 に対する「同じ版の fcitx5-sekka」が無い）。 -->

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
| 31 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 32 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 33 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 34 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 35 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 36 | fix-doc | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define） | T002 |
| 39 | accept-drift | 「1. (a) 2. (a) 3. (b) 4. (a)」の「2. (a)」（2026-12-04、M018 define。次の公開で確かめるまで） | n/a (accept-drift) |
| 40 | fix-code | 「1. (a) 2. (a) 3. (b) 4. (a)」の「1. (a)」（2026-12-04、M018 define） | T001 |
| 41 | fix-doc | 「1. (a) 2. (a)」の「2. (a)」（2026-12-04、M019 define）。書く場所は「1. (a) 2. (a)」の「2. (a)」（2026-12-05、M019 define: `PUBLISHING.md`） | T002 |
| 42 | fix-code | 「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」の「2. (a)」（2026-12-06、M020 define。fcitx5-sekka 0.12.1 を出して記述を真にする） | T001 |
| 43 | fix-code | 「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」の「2. (a)」（2026-12-06、M020 define。fcitx5-sekka 0.12.1 を出して記述を真にする） | T001 |
| 44 | fix-code | 「1. (a) 2. (a) 3. (a) 4. (a) 5. (a) 6. (a)」の「2. (a)」（2026-12-06、M020 define。fcitx5-sekka 0.12.1 を出して記述を真にする） | T001 |

## Remediation queue

<!-- #9・#10 は M011 の accept-drift を保つ。#39 は M018 の accept-drift（次の公開で確かめるまで）を保つ。
     前回の #41 は verified になったので外した。#42〜#44 は新規（同じ根の食い違いが3つの文書にある）。 -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 39 | PUBLISHING.md | "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | unverifiable | NEEDS-USER | M018 で accept-drift（User rulings #39、次の公開で確かめるまで）。libsekka v0.12.1 でも再実行は無かった。確かめるなら次の版で `release.yml` を同じタグで再実行し、添付が4つのままかを見る |
| 42 | libsekka/README.md | "fcitx5 で使うときは、同じ版の fcitx5-sekka のパッケージも一緒に入れる" | stale | NEEDS-USER | libsekka v0.12.1 に対する fcitx5-sekka v0.12.1 の Release が無い。M020 で fcitx5-sekka 0.12.1 を公開して「同じ版」をそろえる（fix-code）か、「同じ版か、それと組める版（依存は `>=`）」と書き直す（fix-doc）か、次の fcitx5-sekka の公開まで accept-drift にするかを決める |
| 43 | libsekka/README.en.md | "To use it with fcitx5, install the fcitx5-sekka package of the same release as well." | stale | NEEDS-USER | #42 と同じ。日英を同じ内容に保つ |
| 44 | libsekka/.github/release-notes.md | "install the fcitx5-sekka package of the same release from the fcitx5-sekka Releases as well; it depends on this package" | stale | NEEDS-USER | #42 と同じ根。公開済みの Release `libsekka v0.12.1` の本文でもあるので、文書を直すなら公開中の本文をどうするか（そのままにするか、次の版から直すか）も決める |
