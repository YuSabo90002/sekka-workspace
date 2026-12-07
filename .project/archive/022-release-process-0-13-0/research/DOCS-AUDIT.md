# Docs Audit

<!-- Written by the docs auditor (/gsd-path-inspect, inspect_docs)。M022 の点検。証拠は sidecar
     （Audited HEAD `f16c486` のクリーンなチェックアウト）で取った。プロジェクトのコマンドは sidecar の `nix build`・`nix develop --command …` でのみ実行した。
     brief は「前回の監査も changed set も無い」なので、引き継ぎ（`unchanged: `）は使わず、すべての主張を Audited HEAD で確かめ直した。
     前回の点検（M021、`.project/archive/021-post-conversion-hint/research/DOCS-AUDIT.md`、Audited HEAD `5b3afa7`）は主張の一覧の手がかりとして読んだ。
     5b3afa7..f16c486 で `.project/` 以外に変わったのは7ファイル（M021、変換した後のヒント、issue #4）: `libsekka/src/capi.rs`・`context.rs`・`hint.rs`、
     `e2e/test_hint_after_conversion.py`（新規）・`e2e/test_key_operations.py`、`fcitx5-sekka/README.md`・`README.en.md`（変換した後のヒントの説明を日英に追加）。
     これらのファイルを指す行番号は `git diff -U0 5b3afa7 f16c486` の hunk で写し替え、写した先の中身を確かめた。README の新しい記述には新しい行を立てた。
     版は 0.12.1 のまま（`libsekka/Cargo.toml:3`・`fcitx5-sekka/CMakeLists.txt:2`）で、M021 は未公開: 公開 libsekka の master とタグ `v0.12.1` は `0fa5c3a`、
     公開 fcitx5-sekka の master とタグ `v0.12.1` は `6d66f41` のまま。origin の `mirror/libsekka` は `d183493`、`mirror/fcitx5-sekka` は `5b3afa7`。
     公開 README（日英）にはまだ変換した後のヒントの記述が無いが、モノレポの README は公開済みの版を名指ししていないので、食い違いとはしなかった。
     push・tag・fetch・リモートへの書き込み・`cachix use`・`nix profile install`・workflow の再実行・PR の merge はしていない（GitHub・Cachix・公開 flake は読み取りだけ）。 -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Audited: 2026-12-07
Audited HEAD: f16c48654934f1514258aab4ae57966204fe9eff
Alignment mode: no

## Summary

| Verdict | Count |
|---------|-------|
| verified | 299 |
| stale | 0 |
| aspirational | 0 |
| unverifiable | 3 |
| descriptive docs (no testable claims) | 446 |

Worst drift: 新しい食い違いは無く、残るのは裁定済みの unverifiable 3件だけ。その中で最も確かめにくいのは `PUBLISHING.md:147-148` の「同じタグで workflow を再実行しても Release も添付も重複しない」（#39、accept-drift）で、両リポジトリとも `release.yml` の再実行の実績が無い。M021 で足した「変換した後のヒント」の README（日英）の記述は、E2E（`e2e/test_hint_after_conversion.py`）と C ABI のテストで全部確かめられた。

実行した検証（いずれも sidecar、Audited HEAD）:

- M021 の Project verify の連鎖（`.project/archive/021-post-conversion-hint/plan/PLAN.md:5`。`mktemp` の代わりに scratchpad の固定のディレクトリへ `git archive` し、basetemp は `/tmp/inspect-docs-m022-e2e` へ替え、E2E は `-s` を付け、`cargo build --release --offline`・`check_libsekka_tag.sh`・`sekka_version.sh`・`commitlint.py` と、lock をそのまま使う `nix build ./fcitx5-sekka --no-link` を足した）: `nix build ./libsekka` → `/nix/store/xq4xzbsi8kcdgz5gvzbs69fagj8gkd32-libsekka-0.12.1`、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` → `/nix/store/8rpvw7pmw5sprspp0x9xlr3y49pxm89b-fcitx5-sekka-0.12.1`、`git archive` のツリーの `path:` ビルド2つも成功（`ARCHIVE_BUILDS_OK`）、lock どおりの `nix build ./fcitx5-sekka` → `/nix/store/q6v5wwdi89f39mj1p56wh6a0f70hm2v6-fcitx5-sekka-0.12.1`。`nix develop --command rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`。`python3 -m pytest -p no:cacheprovider tools/tests` → 153 passed。`cd libsekka && cargo build --offline`・`cargo build --release --offline` → Finished、`cargo cinstall --offline --release …` → 成功、`cargo test --offline` → lib 586 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed。`cargo clippy --offline --all-targets -- -D warnings` → 警告なし。`cargo fmt --check` → exit 0。`cmake …` → `cmake --build` → `cmake --install` 成功、`ctest --test-dir fcitx5-sekka/build --output-on-failure` → 100% tests passed, 0 tests failed out of 120。`./bin/check_libsekka_tag.sh` → exit 0、`./bin/sekka_version.sh` → `0.12.1`。`python3 -B tools/commitlint.py 5b3afa7..6133445`（M021 の範囲）→ `16 commit subject(s) checked, all accepted`。`(cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/inspect-docs-m022-e2e)`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 398 passed in 605.10s (0:10:05)（xfail 0、M021 の新しいテストを含む）。全体 `EXIT=0`（ログは sidecar の外の scratchpad）。
- E2E の計測行（同じ実行の `-s` 出力）: `test_rss_budget.py` → 定常 VmRSS 差 61,620kB − 21,368kB = 40,252kB（40.3MB）、辞書の mmap 分 33,436kB。`test_startup_timing.py` → 差 0.095ms（なし 7.362ms・あり 7.457ms の中央値）。`test_latency.py` → Ctrl-J 中央値 0.501ms・最大 0.626ms、`test_full_dict_latency.py` → 中央値 0.579ms（Nihongo、最大 1.004ms）・1.841ms（Kanji、最大 5.424ms）、起動後初回 0.814ms。GUIDE-05（ガイド有りの1打鍵の往復）の最大 2.993ms（Kanji）。`[fulldict_db] 生成: 0.37秒 / 36597042バイト`。`[Henka] 変換 の位置 3、候補 270 件`。`test_nix_package.py` → 採用した辞書は `8rpvw7pm…-fcitx5-sekka-0.12.1` の `share/fcitx5/sekka/master-dict.db`（wrapper `lykq6mc1…-fcitx5-with-addons-5.1.23` の経路でも同じ）。
- 公開側（読み取りのみ）: `nix eval --raw github:YuSabo90002/fcitx5-sekka#packages.x86_64-linux.default.outPath` → `/nix/store/ljc21wggvy7zz34jprczkcrzgckcghv1-fcitx5-sekka-0.12.1`、`#…fcitx5-with-sekka.outPath` → `/nix/store/chpwjxrz2j4c87ckyjsklni5aqa4p78w-fcitx5-with-addons-5.1.23`、`github:YuSabo90002/libsekka#…` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`。Cachix: `nix-cache-info` → `StoreDir: /nix/store`、`ljc21wggvy…`・`05diamsll…` の narinfo → 200。`gh release download v0.12.1`（両リポジトリ、scratchpad）→ `sha256sum -c SHA256SUMS` が6つとも OK、fcitx5-sekka の .deb は `Version: 0.12.1-1~ubuntu26.04`・`Depends: libsekka (>= 0.12.1), libfcitx5core7`。
- GitHub（読み取りのみ）: `gh pr view 21` → `MERGED` 2026-12-07T13:23:54Z（作成 13:04:17Z）、merge commit `f16c486`（親 `5b3afa7`・`6133445`）、checks 6件はすべて SUCCESS（最後の完了 13:17:49Z）。PR の実行 47826564720 は success。merge 後の `master` の実行 47830114916 はこの点検の時点で未完了。
- E2E は `e2e/conftest.py` の隔離ハーネスだけを通した。`dbus-run-session` は使っていない。`~/.config/fcitx5` には触れていない。

## Doc: .claude/CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "@../AGENTS.md @../WORKFLOW.md"（読み込む2文書） | structure | verified | `.claude/CLAUDE.md:1-2`。参照先 `AGENTS.md`・`WORKFLOW.md` はリポジトリ直下に実在（sidecar の `ls -a`） |

## Doc: CLAUDE.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` Rust の変換ライブラリ（状態機械・ローマ字・候補・辞書）と C ABI" | structure | verified | `libsekka/Cargo.toml:3`（`version = "0.12.1"`）、`libsekka/src/context.rs`・`romaji.rs`・`candidate.rs`・`capi.rs`・`hint.rs`、`libsekka/src/dictionary/` が実在。sidecar の cargo build・test が通った |
| "`fcitx5-sekka/` C++ の fcitx5 アドオン" | structure | verified | `fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.12.1 LANGUAGES CXX)`）、`fcitx5-sekka/src/sekka.cpp`。ビルドと ctest 100% tests passed, 0 tests failed out of 120 が通った |
| "`e2e/` 隔離した fcitx5 に DBus で接続する pytest の E2E" | structure | verified | `e2e/conftest.py:1`（隔離 dbus-daemon）、`(cd e2e && pytest -s)` → 398 passed in 605.10s (0:10:05)（xfail 0） |
| "`tools/` 公開ミラー用のスクリプト（`tools/mirror.sh`、手順は `PUBLISHING.md`）" | structure | verified | `tools/mirror.sh`、`tools/commitlint.py`、`tools/tests/` が実在、`tools/tests` 153 passed |
| "`.project/` GSD Path のパイプラインの状態と成果物" | structure | verified | sidecar の `ls -a .project` → `LESSONS.md`・`STATE.md`・`archive`。`.project/archive/001〜021` が実在し、最新は `021-post-conversion-hint`（M021 の ship `6133445`、PR #21 の merge `f16c486` に入っている） |
| "`.planning/`・`specs/` GSD Core・spec-kit 時代の凍結した履歴（書き換えない）" | structure | verified | 両ディレクトリが実在。`git log -1 -- .planning specs` → `a85a0f7 2026-11-25` 以降の変更なし |
| "`SEKKA_PREFIX`（リポジトリ直下の `.sekka-prefix`）と `PKG_CONFIG_PATH` はその shellHook が設定する" | config | verified | `flake.nix:60-61`。sidecar の dev shell で `.sekka-prefix/lib/pkgconfig/sekka.pc` が生成され、fcitx5-sekka の cmake がそれを見つけた（`sekka>=0.12.1`） |
| "`(cd libsekka && cargo build)` / `cargo cinstall …` / `cargo test` / `cargo clippy --all-targets -- -D warnings` / `cargo fmt --check`" | command | verified | sidecar の dev shell（rustc 1.100.1 (20ddd0171 2026-11-25)）で実行: build Finished、cinstall 成功、test 全通過（lib 586 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed）、clippy 警告なし、fmt exit 0。PR #21 の `libsekka (Rust)` は SUCCESS |
| "`cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` / `cmake --build` / `cmake --install` / `ctest --test-dir fcitx5-sekka/build --output-on-failure`" | command | verified | sidecar で実行: すべて成功、ctest → 100% tests passed, 0 tests failed out of 120 |
| "`(cd e2e && pytest)`" | command | verified | sidecar で実行（`-s`・`-p no:cacheprovider`・`--basetemp=/tmp/inspect-docs-m022-e2e`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）→ 398 passed in 605.10s (0:10:05)（xfail 0） |
| "全体の検証は、現在の milestone の `.project/plan/PLAN.md` の Project verify が正…計画の無い期間は、直近に出荷した milestone の `.project/archive/<NNN>-<slug>/plan/PLAN.md` の Project verify を参照する" | status | verified | sidecar に `.project/plan/` が無い（`ls -a .project` → `LESSONS.md`・`STATE.md`・`archive`）。直近に出荷した `.project/archive/021-post-conversion-hint/plan/PLAN.md:5` に Project verify があり、同じ連鎖（下の「実行した検証」）を実行して全段 `EXIT=0` |
| "E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset）だけを通して行う" | integration | verified | `e2e/conftest.py:1`・`:786`（隔離 dbus-daemon）、`:101`（servicedir を書かない）、`:45`・`:128`・`:856-857`（HOME・XDG_CONFIG_HOME）、`:81`・`:139-140`・`:847`（DISPLAY 系を unset）。M021 で `e2e/conftest.py` は変わっていない（`git diff --stat 5b3afa7 f16c486 -- e2e/conftest.py` → 空）。新しい `e2e/test_hint_after_conversion.py` も `sekka_session_factory` などこのハーネスの fixture だけを使う |
| "判定は `tools/commitlint.py` の1か所にあり、ルート CI の commitlint ジョブが呼ぶ" | integration | verified | `.github/workflows/ci.yml:64-75`（`python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"`）。sidecar で `python3 -B tools/commitlint.py 5b3afa7..6133445`（M021 の範囲）→ `16 commit subject(s) checked, all accepted`、exit 0。PR #21 の `Commit Message Lint` は SUCCESS |
| "公開ミラーに出るメッセージは英語。`tools/mirror.sh --messages <dir>` で渡す" | integration | verified | `tools/mirror.sh:15-21`（非 ASCII の元メッセージで停止）、`:35-41`（`--messages`）、`tools/tests/test_mirror.py` を含む 153 passed。直近の公開の件名は英語（`pub/libsekka` の `0fa5c3a chore(libsekka): release 0.12.1`、`pub/fcitx5-sekka` の `6d66f41 chore(fcitx5-sekka): release 0.12.1`） |

## Doc: .specify/memory/constitution.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "本リポジトリ（sekka-workspace）は開発用メタリポジトリ" | structure | verified | `git remote -v` の origin は `YuSabo90002/sekka-workspace`、`CLAUDE.md:3`・`PUBLISHING.md:3` と一致 |
| "開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタリポジトリの`.project/`に一元化…`specs/`と`.planning/`は凍結した履歴として残す" | structure | verified | `.project/STATE.md`・`.project/archive/001〜021`（各 intent・plan・tasks・review）が実在。`git log -1 -- .planning specs` → `a85a0f7`（2026-11-25）以降の変更なし |
| プロジェクト構成図（`.specify/memory/`・`.project/`・`.planning/`・`specs/`・`e2e/`・`tools/`・`libsekka/`・`fcitx5-sekka/`） | structure | verified | sidecar の `ls -a` で全ディレクトリが実在。`.specify/` の中は `memory/constitution.md` だけ |
| "libsekka/src/lib.rs・capi.rs（C ABI の単体テストを含む）・Cargo.toml、fcitx5-sekka/src/sekka.h・sekka.cpp・test/・CMakeLists.txt" | structure | verified | すべて実在。`libsekka/src/capi.rs:2138`（`mod tests {`） |
| "`unsafe`ブロックはC ABI境界（`capi.rs`）に限定…唯一の例外は…`immutable_dict.rs`の`Mmap::map`であり、その直前に…`// SAFETY:`コメント" | structure | verified | `grep -rn unsafe libsekka/src libsekka/bin` で capi.rs 以外のコードは `libsekka/src/dictionary/immutable_dict.rs:63` だけ（`dict_format.rs:51`・`:53`・`:507` はコメント）。直前の `:49-62` に `// SAFETY:`。M021 で足した `context.rs`・`hint.rs` のコードに `unsafe` は無い |
| "`#[allow(...)]`による抑制にはインラインで理由コメントを付記する" | structure | verified | `grep -rn '#\[allow' libsekka/src libsekka/bin` の該当は2件: `libsekka/src/context.rs:1015`（直前 `:1008-1014` に理由）、`:2488`（行内に理由） |
| "`cargo clippy`を警告ゼロで通過しなければならない（MUST）" | command | verified | sidecar で `cargo clippy --offline --all-targets -- -D warnings` → 警告なし。PR #21 の `libsekka (Rust)` は SUCCESS |
| "`cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）" | command | verified | sidecar: `cargo fmt --check` → exit 0。CI の libsekka ジョブ（`.github/workflows/ci.yml:22-23`）も PR #21 で SUCCESS |
| "コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う" | config | verified | `fcitx5-sekka/CMakeLists.txt:33` |
| "fcitx5のCMakeモジュール（`Fcitx5CompilerSettings.cmake`等）を活用しなければならない" | config | verified | `fcitx5-sekka/CMakeLists.txt:31` |
| "C ABI関数は、`capi.rs`の単体テストと fcitx5-sekkaのGoogleTestで…検証" | feature | verified | `libsekka/src/capi.rs:2138` の test モジュール（M021 で変換した後のヒントの C ABI テストを `:8426` の後に足した。`cargo test` 通過）、`fcitx5-sekka/test/selection_keys_test.cpp`・`hint_key_test.cpp`・`basic_test.cpp` ほか、ctest 100% tests passed, 0 tests failed out of 120 |
| "統合テストで、入力シーケンスから候補表示までの一連のフローを検証…統合テストは、隔離した fcitx5 に DBus で接続する `e2e/` の pytest で満たす"（品質ゲート表の統合テストの行も同じ） | feature | verified | `e2e/test_candidate_ui.py:33`・`e2e/test_candidate_paging.py`・`e2e/test_hint_after_conversion.py`・`e2e/test_nix_package.py` 等が通過（398 passed in 605.10s (0:10:05)（xfail 0））、CI は `.github/workflows/ci.yml:95-112`（e2e ジョブ）と `:114-140`（nix ジョブ）、PR #21 の `e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)` は SUCCESS（merge の前に完了） |
| "既定ブランチ（`master`）での不安定なテストは許容されない（MUST NOT）。断続的に失敗するテストは隔離し、1開発サイクル以内に修正する" | status | verified | sidecar の `cargo test`・ctest・E2E は1回目で全通過。PR #21 の CI（実行 47826564720）は success（1回目）。merge 後の `master` の実行 47830114916（`f16c486`）はこの点検の時点でまだ完了していない（`gh run list` の conclusion が空）。断続的な失敗は今回の範囲では見つからなかった |
| "本モジュールは、libsekkaから受け取った変換結果を忠実に表示…候補の並び替えやフィルタリング等…をfcitx5-sekka側で行ってはならない" | feature | verified | M021 で `fcitx5-sekka/src` は変わっていない（`git diff --stat 5b3afa7 f16c486 -- fcitx5-sekka/src` → 空。変換した後のヒントは `libsekka/src/context.rs`・`capi.rs` だけで実装）。fcitx5-sekka は libsekka の選択に従う: `fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:47`・`:172` 以降。`fcitx5-sekka/test/selection_keys_test.cpp:111`・`:145` 通過 |
| "UI要素…はfcitx5の標準API…を通じて表示しなければならない" | feature | verified | `fcitx5-sekka/src/sekkacandidatelist.h`（`label()`・`layoutHint()` は fcitx5 の CandidateList の override、`:69`・`:73`）。`e2e/test_candidate_ui.py:33`・`:81`・`:110` 通過 |
| "エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じてユーザーに伝達" | feature | verified | `fcitx5-sekka/src/sekka.cpp:663-692`（notifications アドオン経由、`notifyDictionaryErrors`）、`e2e/test_dict_error_notification.py:196`・`:245` 通過 |
| "設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を使用" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:40`（`FCITX_CONFIGURATION(`）。`SelectionKeys`・`CandidateLayout`（`:85-95`）も同じ枠組み |
| "変換キーはユーザーが設定可能でなければならない（MUST）" | config | verified | `fcitx5-sekka/src/sekkaconfig.h:67-69`（`triggerKey`）、`e2e/test_config_trigger_key.py:43`・`:140` 通過 |
| "ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は文書化しなければならない（MUST）" | feature | verified | `fcitx5-sekka/README.md:41-52`・`fcitx5-sekka/README.en.md:46-57`（選び直しのキーの表）、SandS と sticky shift `fcitx5-sekka/README.md:133-163`・`fcitx5-sekka/README.en.md:160-193`、ヒントのキー `fcitx5-sekka/README.md:165-219`・`fcitx5-sekka/README.en.md:195-266`。M021 で足した、変換した後のヒントのキー（第1候補の表示中・選び直し中の `;`）と取消の Esc・Ctrl-G も日英に書いてある（下の README の節）。表は実装 `libsekka/src/capi.rs:148-245`（`handle_selecting_key`）と `is_selecting_table_key`（`:262-284`）に一致 |
| "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | feature | unverifiable | E2E のキー送信から候補反映までの全体（fcitx5-sekka・libsekka・DBus を含む）の中央値は今回の標本で 5ms 未満だが、最大値はフル辞書 Kanji の Ctrl-J で 5.424ms（全体の値で、fcitx5-sekka 分ではない）（Ctrl-J 中央値 0.501〜1.841ms、最大 5.424ms（フル辞書 Kanji）、起動後初回 0.814ms、ガイド有りの1打鍵の往復の最大 2.993ms。`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行）。ただし fcitx5-sekka 分だけを切り出して合否で測る計測が無い。確かめるには fcitx5-sekka 側の区間（キー受信→libsekka 呼び出し、応答→候補反映）を計る計測が要る。M011 で accept-drift（ユーザーの裁定「#9 accept-drift, #10 accept-drift」） |
| "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | feature | unverifiable | libsekka 単体の処理時間を合否で測るテストが無い。E2E 全体の値（上の行）からは libsekka 分だけを切り出せない。`libsekka/benches/conversion_bench`（criterion）を実行して読む必要がある。M011 で accept-drift（同 Queue #10） |
| "エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下" | feature | verified | `e2e/test_latency.py:24`・`e2e/test_full_dict_latency.py:57`（100ms で assert）通過。実測は Ctrl-J 中央値 0.501〜1.841ms、最大 5.424ms（フル辞書 Kanji）、起動後初回 0.814ms、ガイド有りの1打鍵の往復の最大 2.993ms。`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` を `-s` で実行 |
| "メモリ使用量は…増分で45MBを超えてはならない…計測するテスト: `e2e/test_rss_budget.py`（…記録専用で合否には含めない）" | feature | verified | `e2e/test_rss_budget.py:16-22`（記録専用）。`-s` で実行 → 定常の差 61,620kB − 21,368kB = 40,252kB（40.3MB）< 45MB、辞書の mmap 分 33,436kB |
| "起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを超えてはならない…辞書の遅延ロードを許容" | feature | verified | `e2e/test_startup_timing.py:170`（差 ≤10ms で assert）。実測 差 0.095ms（なし 7.362ms・あり 7.457ms の中央値）。maps 直後は sekka.so・辞書とも未ロード（`[SC-006] maps直後: sekka.so=False 辞書=False`） |
| "関数名は`sekka_`プレフィックス…不透明型は`SekkaXxxFfi`" | structure | verified | `libsekka/src/capi.rs` の `extern "C" fn` 33 個がすべて `sekka_` 始まり（`grep -n 'extern "C" fn' \| grep -vc 'fn sekka_'` → 0）、不透明型は `SekkaContextFfi`（`:801`）・`SekkaDictionaryFfi`（`:834`）。M021 で C ABI の関数は増えていない |
| "C ABIヘッダーの生成にはcbindgen…配布にはcargo-c…pkg-configファイルを提供し…`pkg_check_modules()`で検出" | integration | verified | `libsekka/cbindgen.toml`、`libsekka/Cargo.toml:3`（`0.12.1`）、cinstall で `.sekka-prefix/lib/pkgconfig/sekka.pc` 生成、`fcitx5-sekka/CMakeLists.txt:29`（`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.12.1)`）を cmake が満たした |
| "FFI関数でのパニックは禁止する…`catch_unwind`等でパニックを捕捉" | feature | verified | `libsekka/src/capi.rs`: `extern "C" fn` 33 個に対し `catch_unwind` 36 箇所（`grep -c`） |
| "開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る`gsd-path/M###`ブランチ…プルリクエストで`master`に取り込まなければならない" | status | verified | HEAD `f16c486` は「Merge pull request #21 from YuSabo90002/gsd-path/M021」（親 `5b3afa7`・`6133445`）。`gh pr view 21` → `MERGED`、base `master`、head `gsd-path/M021`、merge commit `f16c486` |
| "CIパイプラインはマージ前に通過しなければならない（MUST）。PRに文書化されたメンテナの明示的な承認なしに例外は認めない" | status | verified | `gh pr view 21 --json createdAt,mergedAt,statusCheckRollup` → 作成 2026-12-07T13:04:17Z、mergedAt 13:23:54Z、6 件のチェックはすべて SUCCESS で、最後の完了は `e2e (isolated fcitx5)` 13:17:49Z（merge の約6分前）。`gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false`（強制の仕組みは無く、手順だけで守る） |
| 品質ゲート表（`cargo fmt --check`・`cargo clippy`・`cargo build --release`・`cargo test`・`-Wall -Wextra -Werror`・GoogleTest・`e2e/`・`tools/commitlint.py`） | integration | verified | 表の各ゲートは CI に設定されている: `.github/workflows/ci.yml:10-29`（Rust の4ゲート）、`:31-62`（C++ のビルドと ctest）、`:64-75`（commitlint）、`:95-112`（e2e）。`:114-140`（nix ジョブ）は表に無い追加のゲートで、表と矛盾しない。同じゲートを sidecar で実行して全通過（`.github/workflows` は M021 で変わっていない） |
| "すべてのドキュメント…は日本語…公開サブツリー…内のコメントは…英語…公開サブツリーの英語版README（`README.en.md`）は…例外とし" | structure | verified | M021 で足した公開サブツリーのコメントは英語（`libsekka/src/context.rs:313-328` の `HintReturn`、`:574-641` の `begin_hint_after_conversion`・`cancel_hint`、`libsekka/src/hint.rs:40-51`、`libsekka/src/capi.rs:407-425`）。モノレポのコミットの件名は日本語（`0052a4a T001: libsekka で、Ctrl-J の後の…`）。英語の文書は `README.en.md` 2つのほかに Release の本文 `libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md`（英語だけ）がある。憲章が例外として名指しするのは `README.en.md` だけだが、Release の本文も公開ミラーの利用者に向けた英語の文書という同じ趣旨に当たる |
| "英語版READMEは…同じディレクトリの日本語版`README.md`と同じ内容に保たなければならない（MUST）" | structure | verified | 2組とも見出し（`^#`: libsekka 12/12・fcitx5-sekka 15/15）、コードフェンス行（22/22・22/22）、表の行（`^\|`: 14/14・45/45）、箇条書きの行（20/20・30/30）が一致。M021 の追加は日英の同じ箇所に同じ内容（「表に無いキー」の例外の段落 `README.md:59-61` ↔ `README.en.md:65-68`、ヒントの節の1文と表の1行、箇条書き3つ `README.md:199-219` ↔ `README.en.md:238-266`）。`tools/tests/test_readme_install.py` が日英の両方を検査（153 passed に含まれる） |

## Doc: PUBLISHING.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "`libsekka/` → `YuSabo90002/libsekka`、`fcitx5-sekka/` → `YuSabo90002/fcitx5-sekka`"（このリポジトリは `sekka-workspace`） | integration | verified | `git remote -v` → `libsekka-public`・`fcitx5-sekka-public`・origin `YuSabo90002/sekka-workspace`。`tools/mirror.sh:55-56` |
| "`sekka-workspace`、private" / 公開2リポジトリは "public" | integration | verified | `PUBLISHING.md:3`・`:8-9`。`gh repo view` で `sekka-workspace PRIVATE`・`libsekka PUBLIC`・`fcitx5-sekka PUBLIC` |
| "`e2e/`、`.project/`、`.planning/`、`flake.nix` 公開しない" | structure | verified | 公開の先頭 `pub/libsekka`（`0fa5c3a`）・`pub/fcitx5-sekka`（`6d66f41`）のツリーはサブディレクトリの中身だけで、`e2e`・`.project`・`.planning`・ルートの `flake.nix` を含まない（`git ls-tree --name-only pub/libsekka`・`pub/fcitx5-sekka`）。公開側の `flake.nix` はサブツリーの `libsekka/flake.nix`・`fcitx5-sekka/flake.nix` |
| "plan・build の区切りや ship は `.project/` だけのコミットを作る" | structure | verified | M021 の `git show --name-only` で、`plan:`・`build:`・`ship:` の件名のコミット（`7eb81fc`・`8b6a502`・`671533b`・`7e31959`・`b34887e`・`263c199`・`647b871`・`6263fb4`・`a3b1dec`・`47fc1bc`・`e58af35`・`8546bd0`・`6133445`）は `.project/` だけ（`.project/` 以外のパスの行 → 0）。`.project/` 以外の変更は `T001`（`0052a4a`）・`T002`（`8741a1a`）・`T003`（`4a8a07d`）のもの |
| "ローカルブランチ `pub/libsekka`、`pub/fcitx5-sekka` は公開リポジトリの現在の先頭を指す…`git rev-list --max-parents=0 pub/libsekka # 公開リポジトリのルート commit`" | status | verified | `pub/libsekka` → `0fa5c3a`、`pub/fcitx5-sekka` → `6d66f41`。`git ls-remote` の公開 master も `0fa5c3a…`・`6d66f41…` で一致。`git rev-list --max-parents=0 pub/libsekka` → `ae9257e`（親の無い1つ） |
| "`git rev-parse mirror/libsekka # 現在の先頭に対応するモノレポ側の commit（タグ）`" | status | verified | ローカルの `mirror/libsekka` → `d183493`、`mirror/fcitx5-sekka` → `5b3afa7`。origin の `refs/tags/mirror/libsekka` → `d183493`、`refs/tags/mirror/fcitx5-sekka` → `5b3afa7`（`git ls-remote origin`）。どちらも公開した先頭（`0fa5c3a`・`6d66f41`）の元。M021 は未公開なので、mirror タグは動いていない |
| "公開は `master` に取り込んだ後に行う。GSD Path の ship は `gsd-path/M###` から `master` への PR を作り（またはすでにある PR を使い）、人が merge するまで待つ" | integration | verified | `PUBLISHING.md:35-36`。PR #21（`gsd-path/M021` → `master`）は 2026-12-07T13:04:17Z に作られ、13:23:54Z に merge（merge commit `f16c486`、origin の `milestone/021-post-conversion-hint` が `f16c486` を指す）。M021 の変更はまだ公開されていない（公開 master は `0fa5c3a`・`6d66f41` のまま）ので、「取り込んだ後に公開」の順序に反するものは無い |
| "PR の checks の完了を待つ。`gh pr checks <PR> --watch` などで、すべての checks が終わり、すべて成功したことを確かめてから merge する" / "checks がまだ1つも出ていない…ときも待つ" | command | verified | `PUBLISHING.md:38-42`。`gh pr checks --help` に `--watch`（"Watch checks until they finish"）がある。PR #21 は6件の checks がすべて SUCCESS で完了した後（最後 13:17:49Z）に merge（13:23:54Z）。`gh pr checks` は読み取りだけで、merge はしていない |
| "PR #18 は CI の実行が作られる約9分前、この状態で merge された" | status | verified | `PUBLISHING.md:41`。`gh pr view 18` → mergedAt 2026-12-04T01:07:17Z、PR の実行 47241970145 の `createdAt` 01:16:23Z（約9分後、前回の点検で確認。過去の事実で変わらない） |
| "取り込みは merge commit か rebase merge で行う…squash merge はしない" | status | verified | `PUBLISHING.md:43-44`。PR #21 の取り込み `f16c486` は親2つ（`5b3afa7`・`6133445`）の merge commit |
| "`master` は保護されておらず、private のままでは rulesets も使えないので、必須チェックで強制できない" | config | verified | `PUBLISHING.md:47-48`。`gh api repos/YuSabo90002/sekka-workspace/branches/master --jq .protected` → `false`、`gh repo view` → `PRIVATE` |
| "`tools/mirror.sh <name> [--messages <dir>] [--push]`（引数の順は問わない）" | command | verified | `tools/mirror.sh:4`・`:29`・`:35-41`。`tools/tests/test_mirror.py` を含む 153 passed（sidecar）。`--push` は実行していない |
| "author 名・メール・author date は元のコミットのまま写す" | feature | verified | `tools/mirror.sh:124-126`（`GIT_AUTHOR_NAME/EMAIL/DATE`）、`tools/tests` 通過。公開 `6d66f41` の author と author date は元の `ac0cd30` と同じ（`git log -1 --format='%an %aI'`） |
| "元のメッセージに ASCII 以外の文字が1つでもあれば、またはファイルが空なら、1本目を再生する前に…SHA をすべて表示して 0 以外で終わる" | feature | verified | `tools/mirror.sh:15-21`・`:93-99`、`tools/tests/test_mirror.py` 通過 |
| "再生するものが無ければ `nothing new to replay` と出る" | feature | verified | `tools/mirror.sh:134` |
| "`--push` を付けたときだけ公開リポジトリへ push し、`mirror/<name>` タグを進める" | feature | verified | `tools/mirror.sh:142-147`。`tools/tests/test_mirror.py` 通過 |
| "`fcitx5-sekka` の公開 CI は公開 `libsekka` の `v<版>` タグでビルドする"（注意の「`v<version>` タグを参照する」も同じ） | integration | verified | `fcitx5-sekka/.github/workflows/ci.yml:25-34`（`bin/sekka_version.sh` の値で `ref: v…`）、`fcitx5-sekka/.github/workflows/release.yml:47-57` も同じ。`./bin/sekka_version.sh` → `0.12.1`、公開 libsekka に `v0.12.1`（`0fa5c3a`）がある |
| "`fcitx5-sekka/CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`"（CI が参照する libsekka の版） | config | verified | `fcitx5-sekka/CMakeLists.txt:28`（`=0.12.1`）、`fcitx5-sekka/bin/sekka_version.sh` がその行を読む（→ `0.12.1`）。`:29` は `sekka>=0.12.1` で、sidecar の 0.12.1 の libsekka（`libsekka/Cargo.toml:3`）で満たした |
| "`git log --format='%H %s' --reverse mirror/libsekka..HEAD -- libsekka`"（再生されるコミットの確認、次回の差分確認） | command | verified | 実行 → `mirror/libsekka..f16c486 -- libsekka` は1件（`0052a4a` T001）、`mirror/fcitx5-sekka..f16c486 -- fcitx5-sekka` は2件（`8741a1a` T002・`4a8a07d` T003）。M021 の未公開の変更がそのまま次の再生の対象として出る |
| "モノレポのローカルタグと名前が重ならないよう、ローカルにタグを作らず refspec で直接押す（例: `git push libsekka-public pub/libsekka:refs/tags/v0.7.0`）" | config | verified | `git tag -l 'v0.*'` → `v0.1.0`〜`v0.6.0` だけで、公開版の `v0.7.0`〜`v0.12.1` はローカルに無い。公開 libsekka・公開 fcitx5-sekka のどちらにも `v0.12.0`・`v0.12.1` がある（`git ls-remote`）。push は実行していない |
| "公開リモート…を fetch するときは `--no-tags` を付ける" | config | verified | `PUBLISHING.md:152`。`git tag -l 'v0.*'` に `v0.7`〜`v0.12` は無い。fetch は実行していない |
| "公開の順序とタグ"（libsekka を先に push・タグ、次に fcitx5-sekka、最後に `git push -f origin mirror/libsekka mirror/fcitx5-sekka`） | integration | verified | `PUBLISHING.md:106-137`。直近の 0.12.1 は libsekka を先に公開し（Release 2026-12-06T11:56:57Z、origin の `mirror/libsekka` → `d183493`）、その後に fcitx5-sekka を公開した（Release 12:53:59Z、origin の `mirror/fcitx5-sekka` → `5b3afa7`）（`gh release list`・`git ls-remote origin`） |
| "最初のリリースの前に、作者が手で次を済ませておく…Cachix に公開キャッシュ `sekka`（<https://sekka.cachix.org>）を作る" | status | verified | `PUBLISHING.md:98-99`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`、narinfo が 200 を返す（下の行） |
| "キャッシュ `sekka` へ push できる auth token を Cachix で作り、公開2リポジトリ…の Actions の secret `CACHIX_AUTH_TOKEN` に登録する" | status | verified | `PUBLISHING.md:100-103`。`gh secret list` → 両リポジトリに `CACHIX_AUTH_TOKEN`（2026-12-04T00:05:59Z・00:06:15Z）。narinfo `ljc21wggvy7zz34jprczkcrzgckcghv1`（fcitx5-sekka 0.12.1）・`05diamsllbpl3rq474hwiqpzczcd0lfs`（libsekka 0.12.1）→ どちらも 200（CI が push した store path） |
| "secret が無くても `nix.yml` は失敗せず、Cachix へ push しないだけになる" | feature | verified | `PUBLISHING.md:104`。`libsekka/.github/workflows/nix.yml:28-32`・`fcitx5-sekka/.github/workflows/nix.yml:34-38`（`authToken` だけに渡す）。M017 の後の点検で、push が全件 403 でも `Nix` の実行が success で終わったことを確かめた（公開 libsekka の実行 47228898954・47228889203） |
| "`fcitx5-sekka/flake.nix` の入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>` で、その版の公開 libsekka に `flake.nix` があってはじめて lock できる（`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る）" | status | verified | `PUBLISHING.md:111-113`。`fcitx5-sekka/flake.nix:7`（`github:YuSabo90002/libsekka/v0.12.1`）。`fcitx5-sekka/flake.lock` の `nodes.libsekka.original` は `ref: v0.12.1`、locked rev `0fa5c3a`（公開 libsekka の `v0.12.1`、`flake.nix` を持つ） |
| "`nix flake lock ./fcitx5-sekka` / `(cd fcitx5-sekka && sh bin/check_libsekka_tag.sh)` / `git add fcitx5-sekka/flake.lock` / `git commit …`" と "`bin/check_libsekka_tag.sh` は `flake.nix` のタグと `flake.lock` の `nodes.libsekka.original.ref` が `v` + `bin/sekka_version.sh` の版と一致すれば 0 で終わる" | command | verified | `PUBLISHING.md:121-129`。sidecar で `./bin/check_libsekka_tag.sh` → exit 0（lock の `original.ref` `v0.12.1` = `v` + `0.12.1`）。lock どおりの `nix build ./fcitx5-sekka` も成功（下の「実行した検証」）。`nix flake lock`・`git add`・`git commit` は実行していない（M021 で `fcitx5-sekka/flake.nix`・`flake.lock` は変わっていない） |
| "`v*` のタグの push（2 と 4）で、そのリポジトリの公開 CI が動く…`nix.yml` がタグのツリーを `nix build` し、結果を Cachix の `sekka` へ push する（`master` への push でも動く）" | integration | verified | `PUBLISHING.md:139-142`。`nix eval --raw github:YuSabo90002/fcitx5-sekka#packages.x86_64-linux.default.outPath` → `/nix/store/ljc21wggvy7zz34jprczkcrzgckcghv1-fcitx5-sekka-0.12.1`、`github:YuSabo90002/libsekka#…` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`、どちらの narinfo も 200。前回の点検で v0.12.1 の `Nix` 実行が success だったことを確かめた |
| "`release.yml` がタグの版を `Cargo.toml`（libsekka）・`CMakeLists.txt`（fcitx5-sekka、`bin/check_libsekka_tag.sh` も）と照らし、一致すれば Ubuntu 26.04・Fedora 44・Fedora 45 のコンテナでパッケージを作り…GitHub Release を作って .deb・.rpm と `SHA256SUMS` を添付する。本文は各サブツリーの `.github/release-notes.md`" | integration | verified | `PUBLISHING.md:143-146`。`gh run list --workflow release.yml` → 両リポジトリの v0.12.1 が success（47646385035・47651676224）。Release `fcitx5-sekka v0.12.1` の添付は `fcitx5-sekka_0.12.1-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-0.12.1-1.fc44.x86_64.rpm`・`fcitx5-sekka-0.12.1-1.fc45.x86_64.rpm`・`SHA256SUMS`、libsekka も同じ形（4つ）（`gh release view v0.12.1 --json assets`） |
| "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | feature | unverifiable | `PUBLISHING.md:147-148`。同じタグで `release.yml` を再実行した実績は両リポジトリとも無い（`gh run list --workflow release.yml` → v0.12.0・v0.12.1 とも attempt 1）。`softprops/action-gh-release` が既存の添付を置き換え、重複しないことは再実行しないと確かめられない（外部の状態を変えるので実行していない） |
| "再実行はタグの付いた同じコミットの workflow で走るので、workflow や版の誤りは同じタグの再実行では直らない" | feature | verified | `PUBLISHING.md:149-150`。`fcitx5-sekka/.github/workflows/release.yml:18-19` のコメントと同じ趣旨。GitHub Actions の re-run は元の実行のコミットの workflow を使う |
| "版上げで `GITHUB_ACTION_BUILD_SEKKA_VERSION` を上げるときは、`fcitx5-sekka/flake.nix` の入力 `libsekka` のタグ…も同じ版に上げる。一致しないと `fcitx5-sekka/bin/check_libsekka_tag.sh` が落ち、公開側の `nix.yml`・`release.yml` が止まる" | config | verified | `PUBLISHING.md:170-173`。`fcitx5-sekka/flake.nix:7`（`v0.12.1`）・`CMakeLists.txt:28`（`0.12.1`）・`flake.lock` の `original.ref`（`v0.12.1`）が一致し、`./bin/check_libsekka_tag.sh` → exit 0。不一致で exit 1 は `fcitx5-sekka/bin/check_libsekka_tag.sh:25-26`。公開側の `nix.yml:24-25` が最初にこれを実行する |

## Doc: libsekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "fcitx5 用のアドオンは [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.md:6`。`git remote -v` の `fcitx5-sekka-public` が同じ URL、PUBLIC |
| "`kanji` → かんじ / `Kanji` → 漢字 / `kanJi` → 感じ / `OkonaU` → 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` 数字のみ → 4候補固定 / `2023nen` → 二千二十三年 / `.` → 辞書の記号候補" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "候補の検索は4段構造で、本家に準拠する…完全一致 / JW 1.0 / SymSpell（編集距離 ≤ 1）/ JW 0.94 以上" | feature | verified | `libsekka/README.md:24-29`。`libsekka/src/candidate.rs:60-63`（tier の定義）、`libsekka/src/fuzzy.rs:31`（閾値 0.94）、`libsekka/src/symspell.rs`。SymSpell の段の中の並べ方の逸脱は `:242` が書いている |
| "`Nihogno`（タイプミス）や `Konnitiha`（訓令式）からも意図した語に到達する" | feature | verified | `e2e/test_fuzzy_search.py` 通過（`[Henka] 変換 の位置 3、候補 270 件`） |
| "接頭辞・接尾辞は…`>` 付きの読みで引く…`chou>`…（超）…`>teki`…（的）…`>` を打った時点で、表示中の語は確定する…（`a>b` → a>b）" | feature | verified | `libsekka/README.md:33-38`。`libsekka/src/context.rs:47`（`AFFIX_MARKER = '>'`）・`:2024`。`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "`>` を含む読みは完全一致と生成候補…だけで引き、あいまい検索はかけない…送り仮名付きの接尾辞には対応していない" | feature | verified | `libsekka/README.md:38-41`。`libsekka/src/context.rs:2170`、`:2330`・`:2351`・`:2371`・`:2451`（あいまい検索の各段で `is_affix_key` を除く）。`e2e/test_affix_input.py:452` 通過 |
| "単語登録の中では、登録する単語がカーソルを持つ。← と →…Home と End…BackSpace…Delete…まずカーソルの位置に確定し、それから動く" | feature | verified | `libsekka/README.md:42-46`。`libsekka/src/capi.rs:614-623`・`:744-754`。`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…SKK-JISYO.L 全体で 175,789 キー / 約 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`。E2E が生成した `master-dict.db` と flake の辞書は 36,597,042 バイト |
| "ユーザー辞書: sled バックエンド…最後に選んだ語を先頭に並べる（MRU）。単語登録も同じ記録を使う" | feature | verified | `libsekka/Cargo.toml`（sled 依存）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "変換処理中に外部サーバーへ通信しない" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過（lib 586 passed / 1 ignored、ほか 21・14・3・18・1・0 passed、すべて 0 failed） |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`"（C ABI 共有ライブラリと `sekka.pc`） | command | verified | 同じコマンドを sidecar の `.sekka-prefix` を prefix にして実行 → 成功、`lib/pkgconfig/sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…入力のエンコーディングは自動判別（UTF-8 → EUC-JP）" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`。E2E のフル辞書生成が通過（`[fulldict_db] 生成: 0.37秒 / 36597042バイト`） |
| "生成物は 0444（読み取り専用）になる" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`（`from_mode(0o444)`）、flake の辞書は `-r--r--r--` |
| "`dump`…出力は「読み」「語」「最後に選んだ通し番号」のタブ区切り3列。`dump` は辞書を移行も書き換えもしない" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`、`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "0.5.0 で学習が「選んだ回数」（0.4.0 まで）から「最後に選んだ順」に変わった" | status | verified | 公開履歴 `pub/libsekka`: `8c86faf`（release 0.4.0）の `src/dictionary/mod.rs:28-29` は `frequency: u32`、`8b37039`（release 0.5.0）は `last_selected: u64` |
| "移行は一度だけ、自動で行われる…各読みの候補の順位は保たれる" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:55`、`e2e/test_mru_learning.py:180` 通過 |
| "0.4.0 の `sekka-dict-tool` で作った `master-dict.db` は 0.5.0 でそのまま読める…0.5.0 で作り直したものは 0.4.0 以前のバイナリでは読めない" | feature | verified | 静的に確認: 0.5.0（`8b37039`）の `DictEntry.last_selected` は `#[serde(default)]`、0.4.0（`8c86faf`）の `frequency: u32` には default が無い。`FORMAT_VERSION = 2` は両版で同じ |
| "該当ファイルには SPDX ヘッダで Kiyoka Nishiyama の著作権表示と移植元を明記"（6ファイル） | structure | verified | `libsekka/src/kana_romaji.rs`・`fuzzy.rs`・`roman_index.rs`・`symspell.rs`・`candidate.rs`・`conversion.rs` の2行目に `SPDX-FileCopyrightText: 2010-2026 Kiyoka Nishiyama`（`grep -l Kiyoka libsekka/src -r` → この6つだけ） |
| "上記以外のファイルはコードを移植していない…意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）" | feature | verified | `libsekka/README.md:242`。逸脱: `libsekka/src/context.rs:2384`、`libsekka/src/capi.rs:135`。その並べ方は公開 0.10.0（`e2f1545`）に無く公開 0.11.0（`842cca7`）にある |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる" | feature | verified | `libsekka/README.md:58-59`。`libsekka/flake.nix:14`・`:69`・`:74-77`（`x86_64-linux` だけ）、公開 Release v0.12.1 の添付は x86_64 の .deb・.rpm だけ |
| "このリポジトリの flake の `packages.x86_64-linux.default` が libsekka を出す（`lib/libsekka.so.0.12`、`lib/pkgconfig/sekka.pc`、`include/sekka/sekka.h`、`bin/sekka-dict-tool`）。x86_64-linux 以外のシステムには出力が無い" | structure | verified | `libsekka/README.md:65-67`。`libsekka/flake.nix:74-77`。sidecar の `nix build ./libsekka` → `/nix/store/xq4xzbsi8kcdgz5gvzbs69fagj8gkd32-libsekka-0.12.1` に `lib/libsekka.so.0.12`（SONAME `libsekka.so.0.12`、`readelf -d`）・`lib/pkgconfig/sekka.pc`（`Version: 0.12.1`）・`include/sekka/sekka.h`・`bin/sekka-dict-tool` が実在 |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.md:69-78`。`nix eval --raw github:YuSabo90002/libsekka#packages.x86_64-linux.default.outPath` → `/nix/store/05diamsllbpl3rq474hwiqpzczcd0lfs-libsekka-0.12.1`（narinfo 200）。`nix profile install` は手元のプロファイルを変えるので実行していない |
| "新しい Nix では `nix profile install` の代わりに `nix profile add` でもよい" | command | verified | `libsekka/README.md:73`。`nix (Nix) 2.35.6`、`nix profile add --help` が使える |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`（<https://sekka.cachix.org>）に載せている" | integration | verified | `libsekka/README.md:85-86`。公開 master `0fa5c3a` の出力 `05diamsllbpl3rq474hwiqpzczcd0lfs` の narinfo → 200 |
| "`cachix use sekka`" / "`nix.settings.substituters = [ \"https://sekka.cachix.org\" ];` …公開鍵の値は <https://sekka.cachix.org> のページに出ているものをそのまま写す" | config | verified | `libsekka/README.md:88-100`。`https://sekka.cachix.org/nix-cache-info` → `StoreDir: /nix/store`。`cachix use` は実行していない |
| "自分を Nix の `trusted-users` に足すことや `accept-flake-config` を有効にすることは勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `libsekka/README.md:102-110`。`grep -n nixConfig libsekka/flake.nix` → 0 件。`libsekka/flake.nix:5`、`libsekka/flake.lock` |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する…（[Releases](https://github.com/YuSabo90002/libsekka/releases)）"、"各 Release には…`SHA256SUMS` も付いている" | integration | verified | `libsekka/README.md:114-117`・`:129-131`。`v0.12.1` の `Release`（47646385035）が success、Release `libsekka v0.12.1` に .deb・.rpm 2つ・`SHA256SUMS`（`gh release view v0.12.1 --json assets`） |
| 表（Ubuntu 26.04 LTS `libsekka_<版>-1.ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<版>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<版>-1.ubuntu26.04_amd64.deb` | structure | verified | `libsekka/README.md:119`・`:134`。Release v0.12.1 の添付は `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm` で表と一致。`libsekka/packaging/build-packages.sh:14-15`・`:145`。`tools/tests/test_readme_install.py` 通過 |
| "パッケージは共有ライブラリ・`sekka.pc`・C ヘッダ・`sekka-dict-tool` を入れる。マスター辞書は含まない" | structure | verified | `libsekka/README.md:141-142`。`libsekka/packaging/nfpm.yaml:32-53` |
| "fcitx5 で使うときは、同じ版の fcitx5-sekka のパッケージも一緒に入れる" | integration | verified | `libsekka/README.md:142-143`。libsekka の最新の Release `libsekka v0.12.1` に対し、fcitx5-sekka にも同じ版の Release `fcitx5-sekka v0.12.1`（Latest）がある（`gh release list`） |
| "次の版にはパッケージを作らない…Debian 13・12…Ubuntu 24.04・22.04…RHEL 8・9・10…x86_64 以外" | status | verified | `libsekka/README.md:146-156`。`libsekka/.github/workflows/release.yml:39` の matrix はこの3つだけで、Release v0.12.1 の添付も Ubuntu 26.04・Fedora 44・45 の3つだけ。`fcitx5-sekka/CMakeLists.txt:17`（`Fcitx5Core 5.1.13`） |

## Doc: libsekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The fcitx5 addon lives in [fcitx5-sekka](https://github.com/YuSabo90002/fcitx5-sekka)" | integration | verified | `libsekka/README.en.md:7-8`。`git remote -v` の `fcitx5-sekka-public` が同じ URL |
| "`kanji` -> かんじ / `Kanji` -> 漢字 / `kanJi` -> 感じ / `OkonaU` -> 行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`2023` digits only -> exactly 4 candidates / `2023nen` -> 二千二十三年 / `.` -> symbol candidates" | feature | verified | `e2e/test_symbol_number.py:76`・`:111`・`:135` 通過 |
| "Candidate search has four stages, following upstream…exact / JW 1.0 / SymSpell (edit distance <= 1) / JW >= 0.94" | feature | verified | `libsekka/README.en.md:27-32`。`libsekka/src/candidate.rs:60-63`、`libsekka/src/fuzzy.rs:31`、`libsekka/src/symspell.rs` |
| "a typo like `Nihogno` or a Kunrei-shiki spelling like `Konnitiha` still reach the intended word" | feature | verified | `e2e/test_fuzzy_search.py` 通過 |
| "Prefixes and suffixes are looked up under readings marked with `>`…Typing the `>` commits the word that is displayed…(`a>b` → a>b)" | feature | verified | `libsekka/README.en.md:37-43`。`libsekka/src/context.rs:47`・`:2024`、`e2e/test_affix_input.py:168`・`:312`・`:380` 通過 |
| "Readings containing `>` are looked up by exact match and the generated candidates…without fuzzy search…Suffixes with okurigana are not supported." | feature | verified | `libsekka/README.en.md:43-46`。`libsekka/src/context.rs:2170`・`:2330`・`:2351`・`:2371`・`:2451`、`e2e/test_affix_input.py:452` 通過 |
| "During word registration, the word being registered has a cursor…these keys first commit at the cursor what typing the next character would commit…and then move" | feature | verified | `libsekka/README.en.md:48-54`。`libsekka/src/capi.rs:614-623`・`:744-754`、`e2e/test_registration_cursor.py:173`・`:229`・`:296` 通過 |
| "`FORMAT_VERSION = 2`…175,789 keys / about 36.6 MB" | structure | verified | `libsekka/src/dictionary/dict_format.rs:68`、生成した `master-dict.db` は 36,597,042 バイト |
| "User dictionary: backed by sled…MRU. Word registration uses the same record." | feature | verified | `libsekka/Cargo.toml`（sled）、`e2e/test_mru_learning.py:43`・`e2e/test_word_registration.py:193` 通過 |
| "No external server is contacted during conversion" | feature | verified | `e2e/test_no_network.py:106`・`:170` 通過 |
| "`cargo build --release` / `cargo test`" | command | verified | sidecar で実行: release build Finished、`cargo test` 全通過 |
| "`cargo cinstall --release --prefix=/usr --libdir=lib`" | command | verified | sidecar の prefix で実行 → 成功、`sekka.pc` 生成 |
| "`sekka-dict-tool convert SKK-JISYO.L --output master-dict.db`…auto-detected (UTF-8, then EUC-JP)" | command | verified | `libsekka/bin/sekka-dict-tool.rs:201-226`・`:381`、E2E のフル辞書生成が通過 |
| "The output is mode 0444 (read-only)" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:340`、flake の辞書は `-r--r--r--` |
| "`dump`…three tab-separated columns…neither migrates nor rewrites the dictionary" | feature | verified | `libsekka/bin/sekka-dict-tool.rs:69`・`:449`、`e2e/test_mru_learning.py:180` 通過 |
| "In 0.5.0 learning changed from a selection count (up to 0.4.0) to most-recently-selected order" | status | verified | `pub/libsekka` の `8c86faf`（0.4.0）は `frequency`、`8b37039`（0.5.0）は `last_selected` |
| "The migration happens once, automatically…the order of the candidates for each reading is preserved" | feature | verified | `libsekka/src/dictionary/user_dict.rs:12`・`:55`、`e2e/test_mru_learning.py:180` 通過 |
| "A `master-dict.db` built with the 0.4.0 `sekka-dict-tool` is read by 0.5.0 as it is…rebuilt with 0.5.0 cannot be read by a 0.4.0 (or earlier) binary" | feature | verified | 日本語版と同じ静的確認（`8b37039`・`8c86faf` の `src/dictionary/mod.rs`） |
| "Those files carry Kiyoka Nishiyama's copyright and the upstream source in their SPDX headers"（6 files） | structure | verified | 上の6ファイルの2行目 |
| "No code was ported into the other files…some parts deliberately differ from upstream (for example, the order of candidates within the SymSpell stage since 0.11.0)." | feature | verified | `libsekka/README.en.md:260`。`libsekka/src/context.rs:2384`、`libsekka/src/capi.rs:135`、公開 0.10.0 の `e2f1545` には無く公開 0.11.0 の `842cca7` にある並べ方 |
| "GPL-3.0-or-later" | config | verified | `libsekka/Cargo.toml:6`、`libsekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only, through Nix (the flake) or as .deb and .rpm packages on GitHub Releases" | feature | verified | `libsekka/README.en.md:69-70`。`libsekka/flake.nix:14`・`:69`、公開 Release v0.12.1 の添付 |
| "`packages.x86_64-linux.default` of the flake in this repository provides libsekka (`lib/libsekka.so.0.12`, `lib/pkgconfig/sekka.pc`…`bin/sekka-dict-tool`). There are no outputs for systems other than x86_64-linux." | structure | verified | `libsekka/README.en.md:76-78`。日本語版と同じ確認（sidecar の `nix build ./libsekka` の出力） |
| "`nix profile install github:YuSabo90002/libsekka`" / "`nix build github:YuSabo90002/libsekka`" | command | verified | `libsekka/README.en.md:80-89`。日本語版の行と同じ（公開 flake の outPath `05diamsll…-libsekka-0.12.1`、narinfo 200） |
| "On newer Nix, `nix profile add` can be used instead of `nix profile install`" | command | verified | `libsekka/README.en.md:84`。`nix profile add --help` が使える |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | verified | `libsekka/README.en.md:96-97`。日本語版の行と同じ（narinfo `05diamsll…` → 200） |
| "`cachix use sekka`" / "`nix.settings.substituters`…Copy the public key exactly as shown on the <https://sekka.cachix.org> page." | config | verified | `libsekka/README.en.md:98-111`。`https://sekka.cachix.org/nix-cache-info` が応答する |
| "Adding yourself to Nix's `trusted-users` or enabling `accept-flake-config` is not recommended…This flake has no `nixConfig`" / "The cache only works when the package is built with the nixpkgs pinned by this flake's `flake.lock`" | config | verified | `libsekka/README.en.md:115-122`。`libsekka/flake.nix` に `nixConfig` が無い、`:5` と `libsekka/flake.lock` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages"、"Each Release also has `SHA256SUMS`" | integration | verified | `libsekka/README.en.md:126-129`・`:142-144`。日本語版の行と同じ（Release v0.12.1 と添付） |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1.ubuntu26.04_amd64.deb`…）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `libsekka/README.en.md:132`・`:147`。日本語版の行と同じ（Release v0.12.1 の添付は `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`） |
| "The package installs the shared library, `sekka.pc`, the C header and `sekka-dict-tool`. It does not include the master dictionary" | structure | verified | `libsekka/README.en.md:154-155`。`libsekka/packaging/nfpm.yaml:32-53` |
| "To use it with fcitx5, install the fcitx5-sekka package of the same release as well." | integration | verified | `libsekka/README.en.md:156`。日本語版の行と同じ（Release `fcitx5-sekka v0.12.1` がある） |
| "No package is provided for these releases…Debian 13…Debian 12…Ubuntu 24.04 LTS and Ubuntu 22.04 LTS…RHEL 8, 9 and 10 (including EPEL)…Any architecture other than x86_64." | status | verified | `libsekka/README.en.md:160-168`。`libsekka/.github/workflows/release.yml:39`、`fcitx5-sekka/CMakeLists.txt:17` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 12/12、コードフェンス行 22/22、表の行 14/14、箇条書きの行 20/20 が一致（`grep -c`）。M021 で libsekka の README は変わっていない。`tools/tests/test_readme_install.py` が日英の両方を検査 |

## Doc: fcitx5-sekka/README.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "変換エンジンは [libsekka](https://github.com/YuSabo90002/libsekka) を用いる" | integration | verified | `fcitx5-sekka/README.md:6`。`git remote -v` の `libsekka-public` が同じ URL、`fcitx5-sekka/CMakeLists.txt:29` |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `fcitx5-sekka/README.md:14-19`。`e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字…その2つ目の大文字は小文字として扱う…`KAnji` が出る" | feature | verified | `fcitx5-sekka/README.md:20-27`。`e2e/test_uppercase_rescue.py`・`libsekka/tests/uppercase_rescue.rs` 通過 |
| "Ctrl-J は状態によって3つの意味を持つ"（変換／選び直し開始で候補ウィンドウ／選び直し中は次のページへ進む） | feature | verified | `fcitx5-sekka/README.md:29-33`。`libsekka/src/capi.rs:175-177`。`e2e/test_candidate_ui.py:33`、`e2e/test_candidate_paging.py:451`、`e2e/test_config_trigger_key.py:140` 通過 |
| "候補ウィンドウの各候補には、候補を選ぶキー（設定の `SelectionKeys`）のラベルが付く。既定は…`a s d f j k l` で、1ページに7件ずつ…数字…にすると1ページに10件ずつ" | feature | verified | `fcitx5-sekka/README.md:35-37`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`、`libsekka/src/context.rs:532-534`。`fcitx5-sekka/test/selection_keys_test.cpp:98`、`e2e/test_candidate_ui.py:81`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる。ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは…替えた候補を選び、その候補のあるページを開く" | feature | verified | `fcitx5-sekka/README.md:37-39`。`e2e/test_candidate_paging.py:266`（先頭）、`libsekka/src/context.rs:1922-1934`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_staged_kana_switch.py:207` 通過 |
| 選び直し中のキーの表（ラベルのキー／Ctrl-J・Ctrl-N 次のページ／Ctrl-P 前のページ／Enter・Ctrl-M／Esc・Ctrl-G／BackSpace／Ctrl-A・U・I・K・L・E／Ctrl-R） | feature | verified | `fcitx5-sekka/README.md:41-52`。`libsekka/src/capi.rs:148-245`、`libsekka/src/context.rs:1533-1565`・`:1574-1587`。`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`・`:313`・`:329`・`:451`、`e2e/test_key_operations.py:149`・`:183`・`:225`、`e2e/test_backspace_after_conversion.py`、`e2e/test_word_registration.py` 通過 |
| "表に無いキーは、選んでいる候補を確定してから入る。スペースと `q` も特別なキーではない…候補のクリックでも確定できる" | feature | verified | `fcitx5-sekka/README.md:54-57`。`libsekka/src/capi.rs:523`、`fcitx5-sekka/src/sekkacandidatelist.cpp:22-25`。`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過。ヒントのキーの例外は次の行 |
| "ラベルのキーは修飾キーの無い小文字の英字・数字だけで、大文字…とラベルに使っていないキー…は表に無いキーとして…確定してから入る" | feature | verified | `fcitx5-sekka/README.md:63-66`。`libsekka/src/key_options.rs:65-71`、`libsekka/src/capi.rs:154-158`・`:174-219`・`:248-250`。`e2e/test_candidate_paging.py:365` 通過 |
| "最後のページで候補の無い位置のラベルのキーは何もしない…ページを移っても何も確定しない…Esc・Ctrl-G も、選び直しを始める前の候補に戻る" | feature | verified | `fcitx5-sekka/README.md:66-68`。`libsekka/src/context.rs:1574-1587`・`:1533-1565`。`e2e/test_candidate_paging.py:342`・`:481`・`:495`、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "ラベルのキーや Enter で確定した語はすぐアプリへ送られるので、続けて Ctrl-J を押しても選び直しにはならない" | feature | verified | `fcitx5-sekka/README.md:68-69`。`libsekka/src/context.rs:1685-1688`。`e2e/test_candidate_paging.py:248` 通過 |
| "候補ウィンドウの外…の英字・数字・Ctrl-N・Ctrl-P・Enter の働きは変わらない" | feature | verified | `fcitx5-sekka/README.md:69-70`。`libsekka/src/capi.rs:367`。`e2e/test_candidate_paging.py:235`・`:411`、`e2e/test_key_operations.py:315` 通過 |
| "候補は縦（既定）か横に並べられる（設定の `CandidateLayout`）" | config | verified | `fcitx5-sekka/README.md:71`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`、`fcitx5-sekka/src/sekka.cpp:319-322`、`fcitx5-sekka/src/sekkacandidatelist.cpp:143`。`fcitx5-sekka/test/selection_keys_test.cpp:204`・`:213`、`e2e/test_candidate_ui.py:110`、`e2e/test_candidate_paging.py:533` 通過 |
| "Ctrl-J で第1候補を置いた直後…Ctrl-U でひらがなの候補に、Ctrl-I・Ctrl-K でカタカナの候補に…続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる" | feature | verified | `fcitx5-sekka/README.md:72-78`。`libsekka/src/capi.rs:386-392`、`libsekka/src/context.rs:1765`・`:1798-1807`。`e2e/test_staged_kana_switch.py:138`・`:160`・`:182`・`:207`・`:251`・`:272` 通過 |
| "第1候補の確定はトリガー以外の次のキーまで遅延する" | feature | verified | `fcitx5-sekka/README.md:80-81`。`e2e/test_key_operations.py:315`・`:362`・`:416` 通過 |
| "ローマ字の `wi` / `we` は…「うぃ」「うぇ」…「ゐ」「ゑ」は `yi`（または `wyi`）／`wye` で打つ" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "`wi` / `we` は 0.5.0 から…（0.4.0 までは「ゐ」「ゑ」）" | status | verified | `pub/libsekka`: `8c86faf`（0.4.0）の `src/romaji.rs:338-339` は ゐ／ゑ、`8b37039`（0.5.0）の `:340-341` は うぃ／うぇ |
| "ローマ字を打っている途中で `/` を打つと…（`Linux/Nihongo` + Ctrl-J → Linux日本語）…（`and/or` + 空白 → and/or）" | feature | verified | `fcitx5-sekka/README.md:87-91`。`e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "接頭辞・接尾辞は SKK と同じく `>` を付けて打つ…「超」…（日本的）" | feature | verified | `fcitx5-sekka/README.md:93-98`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "もう一度 Ctrl-J を押すと、接頭辞・接尾辞の候補の候補ウィンドウが開く…全角の「＞」は印にならない…対応していない" | feature | verified | `fcitx5-sekka/README.md:98-100`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "Ctrl-J を押してから30秒の間は…`[日本語]` の形で出る…Ctrl-G を押すか、フォーカスが移ると消え" | feature | verified | `fcitx5-sekka/README.md:102-106`。`libsekka/src/context.rs:406`、`e2e/test_realtime_guide.py` 通過 |
| "変換中…に Ctrl-R を押すと、単語登録に入る…段数に制限は無い…送り仮名付きの変換では Ctrl-R は何もしない" | feature | verified | `fcitx5-sekka/README.md:108-114`。`e2e/test_word_registration.py:193`・`:309`・`:534`・`:728` 通過 |
| "登録する単語を組み立てる段でも、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K は同じに働き…" | feature | verified | `fcitx5-sekka/README.md:114-116`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "単語を組み立てる段の候補ウィンドウでもラベルのキーが使え…Enter は…登録を終える" | feature | verified | `fcitx5-sekka/README.md:116-118`。`libsekka/src/capi.rs:687-695`、`libsekka/src/context.rs:516-524`。`e2e/test_candidate_paging.py:266` 通過 |
| "登録する単語の中では、← と → でカーソルを1文字ずつ、Home と End で…登録していないときのこれらのキーは、これまでどおりアプリへ渡る" | feature | verified | `fcitx5-sekka/README.md:120-126`。`libsekka/src/capi.rs:614-623`・`:744-754`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "Alt を押したまま印字できるキーを打つと、Alt を外した文字として確定する…Ctrl や Super が重なった Alt は…アプリへ転送する" | feature | verified | `fcitx5-sekka/README.md:128-131`。`e2e/test_alt_passthrough.py:88`・`:115`・`:345`・`:405` 通過 |
| "SandS…スペースを押している間はスペースが Shift になる…スペースだけを押して離す → スペースが1つ入る" | feature | verified | `fcitx5-sekka/README.md:133-145`。`libsekka/src/key_options.rs`、`fcitx5-sekka/src/sekka.cpp`。`e2e/test_sands_sticky.py:131`・`:156` 通過 |
| "Shift を掛けるのは英字 a〜z だけで、数字・記号には掛けない。押している時間（タイムアウト）は見ない" | feature | verified | `fcitx5-sekka/README.md:136-137`。`libsekka/src/key_options.rs`（`grep -n 'Instant\|Duration'` → 0 件）。`e2e/test_sands_sticky.py:318`・`:369` 通過 |
| "Sekka の機能なので、IM を無効にすれば（ゲームなど）どちらも効かなくなる" | feature | verified | 状態は `libsekka/src/capi.rs:808` の `keys: KeyState`、届くのは `SekkaEngine::keyEvent`（`fcitx5-sekka/src/sekka.cpp`）経由だけ（静的確認） |
| "スペースを押している間に英字以外…を打つと…Shift なしでいつもどおり働き…本物の Shift・Ctrl・Alt・Super と一緒に押したスペースは SandS にならない" | feature | verified | `fcitx5-sekka/README.md:146-150`。`fcitx5-sekka/src/sekka.cpp:862`。`e2e/test_sands_sticky.py:318`・`:419`・`:487` 通過 |
| "sticky shift…設定したキーの次の英字1文字が大文字になる…`;` `kanji` + Ctrl-J → 漢字 / `;` `;` → `;` が1つ入る" | feature | verified | `fcitx5-sekka/README.md:152-158`。`libsekka/src/key_options.rs:40-42`。`e2e/test_sands_sticky.py:203`・`:303` 通過 |
| "`;` を押して次を打つ前は、プリエディットに `;` が仮に出る…BackSpace は sticky を取り消すだけ…フォーカスが移ると…消える" | feature | verified | `fcitx5-sekka/README.md:159-163`。`e2e/test_sands_sticky.py:508`・`:522`・`:539`・`:568`・`:583` 通過 |
| "SKK のヒント変換（ddskk の skk-hint）と同じく…ヒントのキー（設定の `HintKey`、既定は `;`）と別の読みを打って Ctrl-J を押す"（`Kandou;aida` → 間道、`Wa;heiwa` → 和） | feature | verified | `fcitx5-sekka/README.md:167-176`。`libsekka/src/context.rs:1952-1980`、`libsekka/src/hint.rs:23-73`。`e2e/test_hint_narrowing.py`（SC1）通過 |
| "残る候補…並びは本体だけを変換したとき…の順のまま…大文字と小文字は区別しない…Esc・Ctrl-G は絞り込んだ第1候補に戻る" | feature | verified | `fcitx5-sekka/README.md:177-182`。`libsekka/src/hint.rs:23-27`・`:54`・`:67-73`。`e2e/test_hint_narrowing.py`、`e2e/test_candidate_paging.py:510` 通過 |
| "0件のとき…本体だけを変換したとき…と同じ候補になる" | feature | verified | `fcitx5-sekka/README.md:183-185`。`libsekka/src/context.rs:1952-1983`。`e2e/test_hint_narrowing.py`（SC2・E3）通過 |
| "働く範囲: 先頭が大文字で送り仮名が無く、本体の読みにかなが1文字以上あるときだけ働く" | feature | verified | `fcitx5-sekka/README.md:186-189`。`libsekka/src/hint.rs:34-38`・`:102-111`。`e2e/test_hint_narrowing.py`（SC3）通過 |
| "表示と読み: 打っている途中のプリエディットには打ったとおり（`Kandou;aida`）が出る…Ctrl-L…BackSpace はローマ字 `Kandou;aid` に戻す" | feature | verified | `fcitx5-sekka/README.md:190-194`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "設定の `HintKey`: 既定は `semicolon`（`;`）。印字できる記号だけを受け付け…`StickyShiftKey` と同じキーにしたときは sticky shift を優先し" | config | verified | `fcitx5-sekka/README.md:195-198`。`fcitx5-sekka/src/sekkaconfig.h:83-84`、`libsekka/src/key_options.rs:49-51`、`libsekka/src/capi.rs:984`。`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py` 通過 |
| "ただし、ヒントのキー（設定の `HintKey`、既定は `;`）は表に無いキーの例外で、ヒントを付けられる本体のときは確定せず、候補ウィンドウを閉じて元のローマ字にヒントのキーを足す" | feature | verified | `fcitx5-sekka/README.md:59-61`（M021 で追加）。`libsekka/src/capi.rs:534-542`（選び直し中のヒントのキー）、`libsekka/src/context.rs:588-613`（`begin_hint_after_conversion`）。`e2e/test_hint_after_conversion.py:379`（SC2）通過、`libsekka/src/capi.rs:8543`（`hint_after_conversion_from_the_reselection_closes_the_window`）通過 |
| "Ctrl-J で変換した後（第1候補の表示中・選び直し中）にヒントのキーを押しても絞り込める" と表の行 "`Kandou` Ctrl-J `;aida` Ctrl-J → 間道（感動を見てから絞り込む。`Kandou;aida` + Ctrl-J と同じ候補）" | feature | verified | `fcitx5-sekka/README.md:169`・`:175`（M021 で追加）。`libsekka/src/capi.rs:407-417`（第1候補の表示中のヒントのキー）、`libsekka/src/context.rs:574-613`。`e2e/test_hint_after_conversion.py:286`（SC1: 候補の並びとページが `Kandou;aida` + Ctrl-J と同じ）・`:318`（`Wa` Ctrl-J `;heiwa` Ctrl-J → 和）通過、`libsekka/src/capi.rs:8470` 通過 |
| "変換した後のヒント: …表示中の語（選んでいる候補）を確定せずに候補ウィンドウを閉じ、元のローマ字にヒントのキーを足した入力（`Kandou;`）に戻る…ページを移った後、2つ目以降の候補…Ctrl-U・Ctrl-I・Ctrl-K で表示を替えた後も同じで、ヒントのキーの後の英字はラベルとして働かずローマ字になる。`/` で区切った後の本体（`Linux/Nihongo` Ctrl-J）では、確定済みの `Linux` は戻さず、残っていた `/Nihongo` にヒントのキーを足す。0件のときと、表示・ガイド・学習・Ctrl-R の読みは、変換する前に打ったときと同じ" | feature | verified | `fcitx5-sekka/README.md:199-207`（M021 で追加）。`libsekka/src/context.rs:588-613`（`last_commit` を確定も学習もせずに外し、`raw_romaji` に `ch` を足して入力に戻す）、`libsekka/src/hint.rs:40-51`（`/` を外した本体で判定）。`e2e/test_hint_after_conversion.py:286`・`:329`（E1）・`:342`（E2: `/Nihongo`）・`:379`（SC2: 次のページの先頭・カタカナを選んでいても確定せず、`aida` はラベルでなくローマ字）・`:408`（E3: Ctrl-U・I・K の後）・`:496`（0件）・`:558`（表示とガイド）・`:570`（学習は本体の読みだけ）・`:591`（Ctrl-R の読み）通過。`e2e/test_key_operations.py:388`（確定表示状態の `;` は確定しない）通過 |
| "変換した後のヒントの取消: ヒントのキーの後を打っている途中（`Kandou;ai`）の Esc・Ctrl-G は、ヒントのキーを押す前の表示に戻る…何も確定せず、Esc はアプリへ渡らない。戻った後の Esc は、第1候補の表示の Esc と同じに働く。BackSpace は1文字ずつ消し…ヒントのキーを消した後は戻り先を覚えておらず、Esc は…`Kandou` を文字のまま確定して Esc をアプリへ渡す" | feature | verified | `fcitx5-sekka/README.md:208-213`（M021 で追加）。`libsekka/src/capi.rs:419-425`（Esc・Ctrl-G で `cancel_hint`、1 を返して渡さない）、`:702-707`（単語登録の中も同じ）、`libsekka/src/context.rs:621-641`（`cancel_hint`）、`:835-843`（ヒントのキーまで消すと `hint_return` を捨てる）。`e2e/test_hint_after_conversion.py:434`（SC3）・`:465`（E6）通過、`libsekka/src/capi.rs:8598`・`:8636` 通過 |
| "変換した後のヒントの働く範囲とフォーカス: ヒントを付けられる本体…を変換したときだけ働く。先頭が小文字・送り仮名あり・接尾辞…と、`StickyShiftKey` と同じキーにしたときは…これまでどおり表示中の語を確定してから入る…入力メソッドの切り替えやアプリからのリセットがあると、ヒントのキーを押す前の表示（感動）が確定する…別のアプリへフォーカスが移ったときは…何も確定しない" | feature | verified | `fcitx5-sekka/README.md:214-219`（M021 で追加）。`libsekka/src/context.rs:588-597`（ヒントのキーでないか本体が取れないときは false で、キーは今までどおり）、`:1157-1170`（`finalize_for_reset` が `cancel_hint` の後に確定）、`:929`（`reset` は `hint_return` を捨てる）。`e2e/test_hint_after_conversion.py:520`・`:539`（SC4: 出力は `HintKey` を空にしたときと同じ）・`:611`・`:631`（E9）通過、`libsekka/src/capi.rs:8681`・`:8708` 通過 |
| "fcitx5 5.1.13 以降" | config | verified | `fcitx5-sekka/README.md:352`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka（pkg-config の `sekka`）、CMake 3.13 以降、C++20、gettext、GoogleTest（`-DENABLE_TEST=ON` のときのみ）" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "通知（任意）: fcitx5 の notifications アドオン" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過。ビルド時は `fcitx5-sekka/CMakeLists.txt:22` がヘッダパッケージを REQUIRED |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから `-S fcitx5-sekka -B fcitx5-sekka/build`・prefix 指定・sudo なしで実行 → 成功、ctest 100% tests passed, 0 tests failed out of 120 |
| "既定では辞書を生成しない。`-DSEKKA_BUILD_DICT=ON`…SKK-JISYO.L（固定コミット＋SHA256 で検証）…0444 でインストール" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`（既定 OFF）、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`。flake のビルド（`SEKKA_BUILD_DICT` on）の辞書が `-r--r--r--`（36,597,042 バイト） |
| "オフライン環境では `-DSEKKA_SKKJISYO_SOURCE=<…>` を指定する" | config | verified | `fcitx5-sekka/README.md:387`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "書き込み可能なパスに置かれているとアドオンがロードを拒否する" | feature | verified | `fcitx5-sekka/README.md:390`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "辞書パスが空のとき…`$XDG_DATA_HOME/fcitx5/` → `$XDG_DATA_DIRS` の各 `fcitx5/` → fcitx5 自身のデータディレクトリの順に探し…" | feature | verified | `fcitx5-sekka/README.md:393-407`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421`・`:465` 通過 |
| "どこにも見つからないときは、探した場所を並べた通知が出る（多いときは先頭3件と残りの件数）。辞書が無くても入力は止まらず" | feature | verified | `fcitx5-sekka/README.md:408-409`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "「辞書パス」にパスを書くと、探索せずにそのパスだけを使う…フォールバックしない" | feature | verified | `fcitx5-sekka/README.md:410-411`。`fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "0.1.0 の既定値 `/usr/share/fcitx5/sekka/master-dict.db` が設定に残っている場合は、空と同じに扱って探索する。設定ファイルは書き換えない" | feature | verified | `fcitx5-sekka/README.md:412-415`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`。`pub/fcitx5-sekka` の `e20bfa6`（0.1.0）の `src/sekkaconfig.h:24`。`e2e/test_dictionary_search.py:294` 通過 |
| "設定: 辞書パス 空 / ユーザー辞書パス 空 / 変換キー `Control+j` / SandS OFF / sticky shift のキー 空 / ヒントのキー `semicolon` / 候補を選ぶキー `asdfjkl`…`1234567890`… / 候補の並び `Vertical`、`Horizontal`" | config | verified | `fcitx5-sekka/README.md:421-430`。`fcitx5-sekka/src/sekkaconfig.h:40-96`。`fcitx5-sekka/test/selection_keys_test.cpp:213`、`e2e/test_user_dict_default_path.py:48`・`e2e/test_config_trigger_key.py:43`・`e2e/test_sands_sticky.py:227`・`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:533` 通過 |
| "辞書パスの変更は fcitx5 を再起動せずに反映される…候補を選ぶキーと候補の並びの変更は、再起動せずに次に開く候補ウィンドウから効く" | feature | verified | `fcitx5-sekka/README.md:432-434`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`。`e2e/test_config_dictionary_path.py:81`・`e2e/test_dictionary_search.py:369`・`e2e/test_sands_sticky.py:259`・`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:548` 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.md:438`、`fcitx5-sekka/LICENSE`、`fcitx5-sekka/src/sekka.cpp:3` |
| "ビルド済みのものは Linux の x86_64 向けだけで、Nix（flake）か、GitHub Release の .deb・.rpm で入れる。どちらもマスター辞書（`master-dict.db`）を含む" | feature | verified | `fcitx5-sekka/README.md:223-225`。`fcitx5-sekka/flake.nix:15`・`:79-80`・`:103`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:69-70`。公開 Release v0.12.1 の添付は x86_64 の .deb・.rpm だけ |
| "flake の `packages.x86_64-linux.default` がアドオンと辞書を出す（`lib/fcitx5/sekka.so`、`share/fcitx5/` の `sekka.conf`、`share/fcitx5/sekka/master-dict.db`）。`packages.x86_64-linux.fcitx5-with-sekka` は Sekka を組み込んだ fcitx5" | structure | verified | `fcitx5-sekka/README.md:229-232`。`fcitx5-sekka/flake.nix:108-115`。sidecar の `nix build ./fcitx5-sekka`（lock どおり・`--override-input libsekka ./libsekka` の両方）→ lock どおりは `/nix/store/q6v5wwdi89f39mj1p56wh6a0f70hm2v6-fcitx5-sekka-0.12.1`、モノレポの libsekka を使うと `/nix/store/8rpvw7pmw5sprspp0x9xlr3y49pxm89b-fcitx5-sekka-0.12.1`（M021 で `fcitx5-sekka/README*.md`・`libsekka/src` が変わったので、公開 v0.12.1 の `ljc21wggvy…` とは別の store path）、`lib/fcitx5/sekka.so`・`share/fcitx5/addon/sekka.conf`・`share/fcitx5/inputmethod/sekka.conf`・`share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト）・`share/doc/fcitx5-sekka/DICTIONARY` が実在。`fcitx5-with-sekka` は公開 flake で評価できる（`nix eval` → `chpwjxrz…-fcitx5-with-addons-5.1.23`）。`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | verified | `fcitx5-sekka/README.md:234-245`。`nix eval --raw github:YuSabo90002/fcitx5-sekka#packages.x86_64-linux.default.outPath` → `/nix/store/ljc21wggvy7zz34jprczkcrzgckcghv1-fcitx5-sekka-0.12.1`（narinfo 200）。`nix profile install` は実行していない |
| NixOS の設定例（`inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11"`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons = [ sekka.packages.x86_64-linux.default ]`）…"辞書は `XDG_DATA_DIRS` から見つかるので、辞書パスの設定は要らない" | config | verified | `fcitx5-sekka/README.md:247-271`。`git ls-remote https://github.com/NixOS/nixpkgs refs/heads/nixos-26.11` → ブランチが在る（`dd3cfca`）。`sekka.packages.x86_64-linux.default` は公開 flake で評価できる（上の行）。辞書が `XDG_DATA_DIRS` から見つかることは `e2e/test_nix_package.py` の wrapper の経路で通過。NixOS のシステム全体のビルドはしていない |
| "公開リポジトリの CI は、`master` と `v*` のタグのビルド結果を Cachix の公開キャッシュ `sekka`…に載せている" | integration | verified | `fcitx5-sekka/README.md:275-276`。`fcitx5-sekka/.github/workflows/nix.yml:7-9`・`:34-41`。公開 master `6d66f41`・v0.12.1 の出力 `ljc21wggvy7zz34jprczkcrzgckcghv1-fcitx5-sekka-0.12.1` の narinfo → 200 |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.md:278-290`。`https://sekka.cachix.org/nix-cache-info` が応答し、narinfo が 200 を返す |
| "`trusted-users`…`accept-flake-config`…は勧めない…この flake は `nixConfig` を持たない" / "キャッシュが効くのは、この flake の `flake.lock` が固定した nixpkgs でビルドするときだけ" | config | verified | `fcitx5-sekka/README.md:292-300`。`grep -n nixConfig fcitx5-sekka/flake.nix` → 0 件、`fcitx5-sekka/flake.nix:10`（`nixpkgs.follows = "libsekka/nixpkgs"`） |
| "公開リポジトリに `v*` のタグを付けると、CI がその版の GitHub Release を作り、パッケージを添付する" と表（libsekka と fcitx5-sekka の .deb・.rpm の名前）、"各 Release には…`SHA256SUMS`" | integration | verified | `fcitx5-sekka/README.md:304-320`。Release `fcitx5-sekka v0.12.1` に `fcitx5-sekka_0.12.1-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-0.12.1-1.fc44.x86_64.rpm`・`fcitx5-sekka-0.12.1-1.fc45.x86_64.rpm`・`SHA256SUMS`。libsekka 側も同じ（Release v0.12.1） |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<版>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/README.md:309`・`:326`。両 Release の添付は `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_0.12.1-1.ubuntu26.04_amd64.deb` で一致。作る名前も同じ（`fcitx5-sekka/packaging/build-packages.sh:21`・`:197`）。`tools/tests/test_readme_install.py` 通過 |
| "fcitx5-sekka のパッケージは同じ版の libsekka のパッケージに依存する" | config | verified | `fcitx5-sekka/README.md:313`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`。`SEKKA_LIB_VERSION` は `bin/sekka_version.sh`（`0.12.1`） |
| "辞書は `/usr/share/fcitx5/sekka/master-dict.db` に入り、その出典とライセンスは `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary` に入る" | structure | verified | `fcitx5-sekka/README.md:333-335`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57`・`:69-70`・`:79-80`、`fcitx5-sekka/packaging/LICENSE.dictionary` が実在 |
| "次の版にはパッケージを作らない（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外）" | status | verified | `fcitx5-sekka/README.md:338-346`。`fcitx5-sekka/.github/workflows/release.yml:41`、`fcitx5-sekka/CMakeLists.txt:17` |
| "パッケージ…が含むマスター辞書…は、辞書データ SKK-JISYO.L…から生成した派生物で…GPL-2.0 以降で配る…Nix のパッケージでは `share/doc/fcitx5-sekka/DICTIONARY`、.deb・.rpm では `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | config | verified | `fcitx5-sekka/README.md:440-444`。`fcitx5-sekka/flake.nix:39-58`・`:85`・`:99-102`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57`。sidecar の出力に `share/doc/fcitx5-sekka/DICTIONARY` が実在 |

## Doc: fcitx5-sekka/README.en.md

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The conversion engine is [libsekka](https://github.com/YuSabo90002/libsekka)" | integration | verified | `fcitx5-sekka/README.en.md:6`。`git remote -v` の `libsekka-public` が同じ URL |
| "`kanji`/`Kanji`/`kanJi`/`OkonaU` + Ctrl-J → かんじ／漢字／感じ／行う" | feature | verified | `e2e/test_uppercase_patterns.py:40` 通過 |
| "`KAnji` + Ctrl-J → 漢字 (rescues a Shift held too long)…treated as lowercase…Ctrl-L…gives `KAnji`" | feature | verified | `fcitx5-sekka/README.en.md:21-30`。`e2e/test_uppercase_rescue.py` 通過 |
| "Ctrl-J means three different things depending on the state…during reselection: advance to the next page" | feature | verified | `fcitx5-sekka/README.en.md:32-36`。`libsekka/src/capi.rs:175-177`、`e2e/test_candidate_paging.py:451`、`e2e/test_candidate_ui.py:33` 通過 |
| "Each candidate in the candidate window is labeled with a candidate selection key (the `SelectionKeys` setting)…7 candidates per page…10 candidates" | feature | verified | `fcitx5-sekka/README.en.md:38-40`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:89-90`、`fcitx5-sekka/src/sekkacandidatelist.cpp:38`・`:68-72`、`e2e/test_candidate_paging.py:313`・`:390` 通過 |
| "When the candidate window opens, the first candidate of the first page is selected. The exception is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K…" | feature | verified | `fcitx5-sekka/README.en.md:40-44`。`libsekka/src/context.rs:1922-1934`、`fcitx5-sekka/src/sekkacandidatelist.cpp:47`、`e2e/test_candidate_paging.py:266`・`e2e/test_staged_kana_switch.py:207` 通過 |
| The table of keys during reselection | feature | verified | `fcitx5-sekka/README.en.md:46-57`。`libsekka/src/capi.rs:148-245`、`libsekka/src/context.rs:1533-1587`、`fcitx5-sekka/test/selection_keys_test.cpp:169`・`:191`、`e2e/test_candidate_paging.py:209`・`:313`・`:329`・`:451`、`e2e/test_key_operations.py:149`・`:183`・`:225` 通過 |
| "Any key not in the table commits the selected candidate first and is then handled…A candidate can also be committed by clicking it." | feature | verified | `fcitx5-sekka/README.en.md:59-63`。`libsekka/src/capi.rs:523`、`e2e/test_staged_kana_switch.py:307`・`:328`、`e2e/test_key_operations.py:249` 通過。ヒントのキーの例外は次の行 |
| "The label keys are only unmodified lowercase letters and digits…" | feature | verified | `fcitx5-sekka/README.en.md:70-73`。`libsekka/src/key_options.rs:65-71`、`libsekka/src/capi.rs:154-158`・`:248-250`、`e2e/test_candidate_paging.py:365` 通過 |
| "On the last page, the label key of a position with no candidate does nothing…Esc and Ctrl-G after moving between pages still go back…" | feature | verified | `fcitx5-sekka/README.en.md:73-76`。`libsekka/src/context.rs:1533-1587`、`e2e/test_candidate_paging.py:342`・`:481`・`:495`、`e2e/test_key_operations.py:97`・`:120` 通過 |
| "A word committed with a label key or Enter is sent to the application at once…" | feature | verified | `fcitx5-sekka/README.en.md:76-78`。`libsekka/src/context.rs:1685-1688`、`e2e/test_candidate_paging.py:248` 通過 |
| "Outside the candidate window…letters, digits, Ctrl-N, Ctrl-P and Enter work as before" | feature | verified | `fcitx5-sekka/README.en.md:78-80`。`e2e/test_candidate_paging.py:235`・`:411`、`e2e/test_key_operations.py:315` 通過 |
| "The candidates can be laid out vertically (the default) or horizontally (the `CandidateLayout` setting)." | config | verified | `fcitx5-sekka/README.en.md:80-81`。`fcitx5-sekka/src/sekkaconfig.h:36-37`・`:93-95`、`fcitx5-sekka/src/sekka.cpp:319-322`、`e2e/test_candidate_ui.py:110` 通過 |
| "Right after Ctrl-J places the first candidate…Ctrl-U…Ctrl-I or Ctrl-K…pressing Ctrl-J next starts reselection with the switched candidate selected" | feature | verified | `fcitx5-sekka/README.en.md:83-90`。`libsekka/src/capi.rs:386-392`、`libsekka/src/context.rs:1798-1807`、`e2e/test_staged_kana_switch.py` 通過 |
| "The commit of the first candidate is deferred until the next key that is not the trigger" | feature | verified | `fcitx5-sekka/README.en.md:92-94`。`e2e/test_key_operations.py:315`・`:362`・`:416` 通過 |
| "`wi` / `we` produce うぃ / うぇ…Type ゐ / ゑ with `yi` (or `wyi`) / `wye`" | feature | verified | `libsekka/src/romaji.rs:359-360`・`:507-509` |
| "As of 0.5.0, `wi` / `we` produce うぃ / うぇ (they produced ゐ / ゑ up to 0.4.0)" | status | verified | `pub/libsekka` の `8c86faf`・`8b37039` の `src/romaji.rs` |
| "Typing `/` in the middle of romaji commits the romaji typed so far…" | feature | verified | `fcitx5-sekka/README.en.md:100-106`。`e2e/test_slash_separator.py:128`・`:363`・`:398` 通過 |
| "Prefixes and suffixes are typed with `>`, as in SKK…" | feature | verified | `fcitx5-sekka/README.en.md:108-114`。`e2e/test_affix_input.py:168`・`:312` 通過 |
| "Pressing Ctrl-J once more opens the candidate window for the prefix or suffix candidates…not supported." | feature | verified | `fcitx5-sekka/README.en.md:114-118`。`e2e/test_affix_input.py:214`・`:380`・`:430` 通過 |
| "For 30 seconds after Ctrl-J…`[日本語]`" | feature | verified | `fcitx5-sekka/README.en.md:120-126`。`libsekka/src/context.rs:406`、`e2e/test_realtime_guide.py` 通過 |
| "Pressing Ctrl-R during a conversion…starts word registration…" | feature | verified | `fcitx5-sekka/README.en.md:128-137`。`e2e/test_word_registration.py:193`・`:534`・`:728` 通過 |
| "While building the word to register, Ctrl-U, Ctrl-I and Ctrl-K right after Ctrl-J work the same way…" | feature | verified | `fcitx5-sekka/README.en.md:137-139`。`e2e/test_staged_kana_switch.py:474`・`:520`・`:561` 通過 |
| "The label keys also work in the candidate window while building the word…Enter…finishes the registration." | feature | verified | `fcitx5-sekka/README.en.md:139-142`。`libsekka/src/capi.rs:687-695`、`e2e/test_candidate_paging.py:266` 通過 |
| "Inside the word being registered, ← and → move the cursor…" | feature | verified | `fcitx5-sekka/README.en.md:144-152`。`libsekka/src/capi.rs:614-623`・`:744-754`、`e2e/test_registration_cursor.py:296`・`:358`・`:587` 通過 |
| "a printable key typed with Alt held down is committed as the character without Alt…" | feature | verified | `fcitx5-sekka/README.en.md:154-158`。`e2e/test_alt_passthrough.py:88`・`:115`・`:405` 通過 |
| "SandS (the `SandS` option): while Space is held, it acts as Shift…" | feature | verified | `fcitx5-sekka/README.en.md:160-172`。`e2e/test_sands_sticky.py:131`・`:156` 通過 |
| "Only the letters a-z get Shift…How long a key is held (a timeout) is never looked at." | feature | verified | `fcitx5-sekka/README.en.md:164-165`。`libsekka/src/key_options.rs`、`e2e/test_sands_sticky.py:318`・`:369` 通過 |
| "They are features of Sekka, so disabling the input method…disables them too." | feature | verified | `fcitx5-sekka/README.en.md:163-164`。`libsekka/src/capi.rs:808`、`SekkaEngine::keyEvent` 経由だけ（静的確認） |
| "A key other than a letter…typed while Space is held works as usual without Shift…" | feature | verified | `fcitx5-sekka/README.en.md:174-178`。`fcitx5-sekka/src/sekka.cpp:862`、`e2e/test_sands_sticky.py:318`・`:419`・`:487` 通過 |
| "Sticky shift (the `StickyShiftKey` option)…" | feature | verified | `fcitx5-sekka/README.en.md:180-187`。`libsekka/src/key_options.rs:40-42`、`e2e/test_sands_sticky.py:203`・`:303` 通過 |
| "After `;`…a provisional `;` is shown in the preedit…" | feature | verified | `fcitx5-sekka/README.en.md:188-193`。`e2e/test_sands_sticky.py:508`・`:522`・`:539`・`:568`・`:583` 通過 |
| "As with SKK's hint conversion (ddskk's skk-hint)…" | feature | verified | `fcitx5-sekka/README.en.md:195-208`。`libsekka/src/context.rs:1952-1980`、`libsekka/src/hint.rs:23-73`、`e2e/test_hint_narrowing.py` 通過 |
| "The candidates that stay…keep the order of the body converted alone…" | feature | verified | `fcitx5-sekka/README.en.md:209-216`。`libsekka/src/hint.rs:23-27`・`:54`・`:67-73`、`e2e/test_hint_narrowing.py`・`e2e/test_candidate_paging.py:510` 通過 |
| "When none stays…the candidates are the same as for the body converted alone" | feature | verified | `fcitx5-sekka/README.en.md:217-220`。`libsekka/src/context.rs:1952-1983`、`e2e/test_hint_narrowing.py` 通過 |
| "Where it works: only when the input starts with an uppercase letter…" | feature | verified | `fcitx5-sekka/README.en.md:221-225`。`libsekka/src/hint.rs:34-38`・`:102-111`、`e2e/test_hint_narrowing.py` 通過 |
| "Display and readings: while typing, the preedit shows what was typed…" | feature | verified | `fcitx5-sekka/README.en.md:226-231`。`e2e/test_hint_narrowing.py`（SC4・E11）通過 |
| "The `HintKey` option: `semicolon` (`;`) by default…" | config | verified | `fcitx5-sekka/README.en.md:232-237`。`fcitx5-sekka/src/sekkaconfig.h:83-84`、`libsekka/src/key_options.rs:49-51`、`fcitx5-sekka/test/hint_key_test.cpp`、`e2e/test_hint_narrowing.py` 通過 |
| "The exception to keys not in the table is the hint key (the `HintKey` option, `;` by default): when the body can take a hint, it commits nothing, closes the candidate window and adds the hint key to the original romaji" | feature | verified | `fcitx5-sekka/README.en.md:65-68`（M021 で追加）。`libsekka/src/capi.rs:534-542`、`libsekka/src/context.rs:588-613`。`e2e/test_hint_after_conversion.py:379` 通過 |
| "The hint key also narrows after Ctrl-J has converted (while the first candidate is shown and during reselection)" と表の行 "`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 (narrowed after seeing 感動; the same candidates as `Kandou;aida` + Ctrl-J)" | feature | verified | `fcitx5-sekka/README.en.md:200-201`・`:207`（M021 で追加）。`libsekka/src/capi.rs:407-417`、`e2e/test_hint_after_conversion.py:286`・`:318` 通過 |
| "A hint after conversion: …the shown word (the selected candidate) is not committed; the candidate window closes and the input goes back to the original romaji with the hint key added (`Kandou;`)…letters after the hint key do not act as labels but are romaji. For a body after a `/` separator…the hint key is added to the remaining `/Nihongo`…" | feature | verified | `fcitx5-sekka/README.en.md:238-250`（M021 で追加）。日本語版の行と同じ（`libsekka/src/context.rs:588-613`、`libsekka/src/hint.rs:40-51`、`e2e/test_hint_after_conversion.py:286`・`:342`・`:379`・`:408`・`:496`・`:558`・`:570`・`:591` 通過） |
| "Canceling a hint after conversion: while typing after the hint key (`Kandou;ai`), Esc and Ctrl-G go back to the display before the hint key was pressed…Nothing is committed and Esc is not passed to the application…once the hint key is deleted, the way back is forgotten…" | feature | verified | `fcitx5-sekka/README.en.md:251-258`（M021 で追加）。`libsekka/src/capi.rs:419-425`、`libsekka/src/context.rs:621-641`・`:835-843`、`e2e/test_hint_after_conversion.py:434`・`:465` 通過 |
| "Where a hint after conversion works, and focus: only after converting a body that can take a hint…If the input method is switched or the application resets the input…the display before the hint key was pressed (感動) is committed…When focus moves to another application, nothing is committed" | feature | verified | `fcitx5-sekka/README.en.md:259-266`（M021 で追加）。`libsekka/src/context.rs:588-597`・`:1157-1170`・`:929`、`e2e/test_hint_after_conversion.py:520`・`:539`・`:611`・`:631` 通過 |
| "fcitx5 5.1.13 or later" | config | verified | `fcitx5-sekka/README.en.md:406`。`fcitx5-sekka/CMakeLists.txt:17` |
| "libsekka (the `sekka` pkg-config module), CMake 3.13 or later and a C++20 compiler, gettext, GoogleTest (only with `-DENABLE_TEST=ON`)" | config | verified | `fcitx5-sekka/CMakeLists.txt:1`・`:4`・`:24`・`:29`・`:39-43`、`fcitx5-sekka/test/CMakeLists.txt:1` |
| "Notifications (optional): fcitx5's notifications addon" | integration | verified | `fcitx5-sekka/src/sekka.cpp:663-692`、`e2e/test_dict_error_notification.py:337` 通過 |
| "`cmake -S . -B build -DENABLE_TEST=ON` / `cmake --build build` / `(cd build && ctest)` / `sudo cmake --install build`" | command | verified | 同じ手順をモノレポから prefix 指定・sudo なしで実行 → 成功、ctest 100% tests passed, 0 tests failed out of 120 |
| "No dictionary is generated by default…`-DSEKKA_BUILD_DICT=ON`…mode 0444" | config | verified | `fcitx5-sekka/CMakeLists.txt:57`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:8-12`・`:30-33`、flake の辞書が `-r--r--r--`（36,597,042 バイト） |
| "In an offline environment, pass `-DSEKKA_SKKJISYO_SOURCE=<…>`" | config | verified | `fcitx5-sekka/README.en.md:442`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:27-28` |
| "the addon refuses to load it from a path writable by the running user" | feature | verified | `fcitx5-sekka/README.en.md:445`。`fcitx5-sekka/src/sekkadictpath.cpp:99`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "Sekka looks for `sekka/master-dict.db` in the fcitx5 data directories in the following order" | feature | verified | `fcitx5-sekka/README.en.md:450-463`。`fcitx5-sekka/src/sekkadictpath.cpp:35-50`、`e2e/test_dictionary_search.py:130`・`:421` 通過 |
| "When no dictionary is found anywhere, a notification lists the searched locations (the first three and the number of the rest)" | feature | verified | `fcitx5-sekka/README.en.md:464`。`fcitx5-sekka/src/sekkadictpath.h:158`、`e2e/test_dictionary_search.py:216` 通過 |
| "A path entered in Dictionary path is used as it is…does not fall back" | feature | verified | `fcitx5-sekka/src/sekkaconfig.h:41-55`、`e2e/test_config_dictionary_path.py:156` 通過 |
| "If the 0.1.0 default `/usr/share/fcitx5/sekka/master-dict.db` is still in the configuration, it is treated the same as empty…not rewritten" | feature | verified | `fcitx5-sekka/README.en.md:470`。`fcitx5-sekka/src/sekkaconfig.h:102`・`:124-130`、`e2e/test_dictionary_search.py:294` 通過 |
| 設定の既定値の表（Dictionary path / User dictionary path / Conversion key `Control+j` / SandS / Sticky shift key / Hint key `semicolon` / `SelectionKeys` / `CandidateLayout`） | config | verified | `fcitx5-sekka/README.en.md:481-490`。`fcitx5-sekka/src/sekkaconfig.h:26-27`・`:37`・`:40-96`、`fcitx5-sekka/test/selection_keys_test.cpp:213`、関連 E2E 通過 |
| "A change to the dictionary path takes effect without restarting fcitx5…from the next candidate window, without a restart." | feature | verified | `fcitx5-sekka/README.en.md:492-495`。`fcitx5-sekka/src/sekka.cpp:540-549`・`:314-330`、関連 E2E 通過 |
| "GPL-3.0-or-later" | config | verified | `fcitx5-sekka/README.en.md:499`、`fcitx5-sekka/LICENSE` |
| "Prebuilt binaries are provided for Linux on x86_64 only…Both include the master dictionary (`master-dict.db`)" | feature | verified | `fcitx5-sekka/README.en.md:270-272`。`fcitx5-sekka/flake.nix:79-80`、`fcitx5-sekka/packaging/nfpm.yaml:46-47`。日本語版と同じ |
| "`packages.x86_64-linux.default` of the flake in this repository provides the addon and the dictionary…`packages.x86_64-linux.fcitx5-with-sekka`…" | structure | verified | `fcitx5-sekka/README.en.md:276-280`。`fcitx5-sekka/flake.nix:108-115`、sidecar の `nix build` の出力（日本語版の行）、`e2e/test_nix_package.py` 通過 |
| "`nix profile install github:YuSabo90002/fcitx5-sekka`" / "`…#fcitx5-with-sekka`" / "`nix build github:YuSabo90002/fcitx5-sekka`" | command | verified | `fcitx5-sekka/README.en.md:282-293`。日本語版の行と同じ（公開 flake の outPath `ljc21wggvy…`、narinfo 200） |
| NixOS の設定例（`nixos-26.11`、`inputs.sekka.url = "github:YuSabo90002/fcitx5-sekka"`、`i18n.inputMethod.fcitx5.addons`）…"The dictionary is found through `XDG_DATA_DIRS`, so the dictionary path setting is not needed" | config | verified | `fcitx5-sekka/README.en.md:295-321`。日本語版の行と同じ |
| "The CI of the public repositories pushes the build results of `master` and of `v*` tags to the public Cachix cache `sekka`" | integration | verified | `fcitx5-sekka/README.en.md:325-326`。日本語版の行と同じ（`ljc21wggvy…` の narinfo → 200） |
| "`cachix use sekka`" / substituters と trusted-public-keys の設定例 | config | verified | `fcitx5-sekka/README.en.md:328-340`。キャッシュ `sekka` が応答する |
| "Adding yourself to Nix's `trusted-users`…not recommended…This flake has no `nixConfig`" / "The cache only works when…`flake.lock`" | config | verified | `fcitx5-sekka/README.en.md:344-351`。`fcitx5-sekka/flake.nix` に `nixConfig` が無い、`:10` |
| "When a `v*` tag is pushed to a public repository, its CI creates the GitHub Release of that version and attaches the packages" と表、"Each Release also has `SHA256SUMS`" | integration | verified | `fcitx5-sekka/README.en.md:355-370`。日本語版の行と同じ（Release `fcitx5-sekka v0.12.1`） |
| 表の Ubuntu 26.04 LTS の行（`libsekka_<version>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/README.en.md:361`・`:379`。日本語版の行と同じ |
| "The fcitx5-sekka package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/README.en.md:365`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61` |
| "The dictionary is installed at `/usr/share/fcitx5/sekka/master-dict.db`, and its source and license at `/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`" | structure | verified | `fcitx5-sekka/README.en.md:386-388`。`fcitx5-sekka/packaging/nfpm.yaml:46-47`・`:56-57` |
| "No package is provided for these releases"（Debian 13・12、Ubuntu 24.04・22.04、RHEL 8・9・10、x86_64 以外） | status | verified | `fcitx5-sekka/README.en.md:392-399`。`fcitx5-sekka/.github/workflows/release.yml:41` |
| "The master dictionary `master-dict.db` included in the packages…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…" | config | verified | `fcitx5-sekka/README.en.md:501-507`。`fcitx5-sekka/flake.nix:39-58`・`:85`、`fcitx5-sekka/packaging/nfpm.yaml:31`・`:56-57` |
| 日英の対応（インストールの節を含む） | structure | verified | 見出し 15/15、コードフェンス行 22/22、表の行 45/45、箇条書きの行 30/30 が一致（`grep -c`）。M021 の追加は日英の同じ箇所（日本語版の新しい行と同じ位置）。`tools/tests/test_readme_install.py` 通過 |

## Doc: libsekka/.github/release-notes.md

<!-- 公開 libsekka の GitHub Release の本文（`libsekka/.github/workflows/release.yml:82` の `body_path`）。M021 で変わっていない。
     主張は公開中の Release `libsekka v0.12.1` と添付に照らして確かめた（添付は scratchpad に `gh release download`）。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "libsekka is the Sekka kana-kanji conversion library (shared library, C header, pkg-config file `sekka.pc` and the `sekka-dict-tool` command). It is licensed under GPL-3.0-or-later." | structure | verified | `libsekka/.github/release-notes.md:1`。`libsekka/packaging/nfpm.yaml:27`・`:32-53` |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own libraries." | feature | verified | `libsekka/.github/release-notes.md:5`。`libsekka/.github/workflows/release.yml:31-39`、Release v0.12.1 の添付は `amd64`・`x86_64` だけ |
| 表（Ubuntu 26.04 LTS `libsekka_<version>-1.ubuntu26.04_amd64.deb`／Fedora 44・45 `libsekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb`・`sudo dnf install` の例 | structure | verified | `libsekka/.github/release-notes.md:9`・`:16`。Release v0.12.1 の添付 `libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm` と一致。公開中の Release の本文（`gh release view v0.12.1 --json body`）はこのファイルと同じ（`diff` の差は末尾の空行1つだけ）。作る名前も同じ（`libsekka/packaging/build-packages.sh:145`） |
| "The packages are not signed and are not served from a package repository…Check the downloads against the attached `SHA256SUMS`" | feature | verified | `libsekka/.github/release-notes.md:20-24`。`libsekka/packaging/` に署名の設定が無い。`gh release download v0.12.1`（scratchpad）→ `sha256sum -c SHA256SUMS` が3つとも OK。`libsekka/.github/workflows/release.yml:71-75` |
| "install the fcitx5-sekka package of the same release from the fcitx5-sekka Releases as well; it depends on this package" | config | verified | `libsekka/.github/release-notes.md:26`。fcitx5-sekka の Releases に同じ版の `fcitx5-sekka v0.12.1`（Latest）がある（`gh release list --repo YuSabo90002/fcitx5-sekka`）。その .deb は `Depends: libsekka (>= 0.12.1), libfcitx5core7`（`dpkg-deb -f`、`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`） |
| "No package is provided for these releases…" / "On Nix and NixOS, use the flake in this repository" | status | verified | `libsekka/.github/release-notes.md:28-37`。matrix は3つだけ（`libsekka/.github/workflows/release.yml:39`）、公開 libsekka の `pub/libsekka` に `flake.nix` がある（`git ls-tree --name-only pub/libsekka`） |

## Doc: fcitx5-sekka/.github/release-notes.md

<!-- 公開 fcitx5-sekka の GitHub Release の本文（`fcitx5-sekka/.github/workflows/release.yml:95`）。M021 で変わっていない。
     主張は公開中の Release `fcitx5-sekka v0.12.1`・添付・本文に照らして確かめた。 -->

| Claim | Type | Verdict | Evidence |
|-------|------|---------|----------|
| "The packages contain the addon and the master dictionary generated from SKK-JISYO.L." | structure | verified | `fcitx5-sekka/.github/release-notes.md:1`。`fcitx5-sekka/packaging/nfpm.yaml:40-57`。Release v0.12.1 の .deb の中に `./usr/lib/x86_64-linux-gnu/fcitx5/sekka.so` と `./usr/share/fcitx5/sekka/master-dict.db`（`-r--r--r--`、36,597,042 バイト） |
| "The attached packages are built for x86_64 only, each inside the official container of its release, against that release's own fcitx5 (5.1.13 or later is required)." | feature | verified | `fcitx5-sekka/.github/release-notes.md:5`。`fcitx5-sekka/.github/workflows/release.yml:32-41`、`fcitx5-sekka/CMakeLists.txt:17`。Release v0.12.1 の添付は `amd64`・`x86_64` だけ |
| 表（`fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb`／`fcitx5-sekka-<version>-1.fc44・fc45.x86_64.rpm`）と `sudo apt install ./libsekka_<version>-1.ubuntu26.04_amd64.deb ./fcitx5-sekka_<version>-1.ubuntu26.04_amd64.deb` | structure | verified | `fcitx5-sekka/.github/release-notes.md:9`・`:16`。Release v0.12.1 の添付 `fcitx5-sekka_0.12.1-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka-0.12.1-1.fc44.x86_64.rpm`・`fcitx5-sekka-0.12.1-1.fc45.x86_64.rpm` と libsekka の `libsekka_0.12.1-1.ubuntu26.04_amd64.deb` に一致。公開中の本文はこのファイルと同じ（`diff` の差は末尾の空行1つだけ） |
| "Each package depends on the libsekka package of the same release" | config | verified | `fcitx5-sekka/.github/release-notes.md:13`。`fcitx5-sekka/packaging/nfpm.yaml:36-38`・`:59-61`。Release v0.12.1 の .deb の control は `Version: 0.12.1-1~ubuntu26.04`・`Depends: libsekka (>= 0.12.1), libfcitx5core7` |
| "The packages are not signed and are not served from a package repository…`SHA256SUMS`" | feature | verified | `fcitx5-sekka/.github/release-notes.md:22-26`。`fcitx5-sekka/packaging/` に署名の設定が無い、`fcitx5-sekka/.github/workflows/release.yml:84-99`。Release v0.12.1 の `sha256sum -c SHA256SUMS` → 3つとも OK |
| "No package is provided for these releases" / "On Nix and NixOS, use the flake in this repository" | status | verified | `fcitx5-sekka/.github/release-notes.md:28-37`。`fcitx5-sekka/.github/workflows/release.yml:41`、`pub/fcitx5-sekka` に `flake.nix`・`flake.lock` がある |
| "The fcitx5 addon is licensed under GPL-3.0-or-later." / "The master dictionary…is a derived work of SKK-JISYO.L…GPL-2.0-or-later…`/usr/share/doc/fcitx5-sekka/LICENSE.dictionary`." | config | verified | `fcitx5-sekka/.github/release-notes.md:39-43`。`fcitx5-sekka/packaging/nfpm.yaml:31`・`:46-47`・`:56-57`、`fcitx5-sekka/packaging/LICENSE.dictionary`、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30`。Release v0.12.1 の .deb に `./usr/share/doc/fcitx5-sekka/LICENSE.dictionary`。`tools/tests/test_public_workflows.py` の `test_fcitx5_sekka_release_notes_dictionary_license` 通過 |


## Descriptive docs

<!-- 下の文書は凍結した履歴（.planning/・specs/）や GSD Path の配布側の説明（AGENTS.md・WORKFLOW.md）で、この製品について確かめられる主張を持たないか、主張が依存先（GSD Path）の内部の説明にとどまる。 -->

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

<!-- この監査ではまだ裁定の聞き取りをしていない。下の表は前回の監査（M021、Audited HEAD `5b3afa7`、`.project/archive/021-post-conversion-hint/research/DOCS-AUDIT.md`）の User rulings をそのまま写した（順も Planned の値も変えていない）。
     #9・#10（憲章 IV の 5ms・1ms）は今回も unverifiable なので、accept-drift の裁定のまま Remediation queue に残した。
     #39（同じタグでの release.yml の再実行）は再実行の実績が無く unverifiable のまま。裁定（accept-drift、次の公開で確かめるまで）を保つ。
     ほかの行は前回までに verified になっている。表の値は監査では書き換えない。新しい食い違いは無い。 -->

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

<!-- #9・#10 は M011 の accept-drift を保つ。#39 は M018 の accept-drift（次の公開で確かめるまで）を保つ。新規の行は無い。 -->

| # | Doc | Claim | Verdict | Class | Suggested action |
|---|-----|-------|---------|-------|------------------|
| 9 | .specify/memory/constitution.md | "fcitx5-sekka側のオーバーヘッド…は合計5ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #9）。同じ裁定を保つ。測るなら fcitx5-sekka 側の区間の計測を足す（今回 E2E 全体の最大値がフル辞書 Kanji で 5.424ms になった） |
| 10 | .specify/memory/constitution.md | "libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は1ms以下" | unverifiable | NEEDS-USER | M011 で accept-drift と裁定済み（User rulings #10）。同じ裁定を保つ。測るなら `cargo bench` か合否付きのテストを足す |
| 39 | PUBLISHING.md | "同じタグで workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない" | unverifiable | NEEDS-USER | M018 で accept-drift（User rulings #39、次の公開で確かめるまで）。v0.12.0・v0.12.1 とも再実行は無い。確かめるなら次の版で `release.yml` を同じタグで再実行し、添付が4つのままかを見る |
