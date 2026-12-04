# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-04（Audited HEAD 2cfa07c80a9fc1f103e6a27c2896ac39b26893d3、検証用サイドカーで実施）
Checks run:
- `nix develop --command bash -c 'cd libsekka && CARGO_NET_OFFLINE=true cargo test --offline -q'`（サイドカー）→ lib 572 passed・0 failed・1 ignored、統合テスト等 21／14／3／18／1／0 passed、失敗 0
- `nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests`（サイドカー）→ 153 passed
- ctest・`e2e/` の pytest・clippy・fmt・nix build は実行していない（M018 の ship で project Verify が同じ HEAD 相当の内容で通過済み、`.project/archive/018-release-prep-0-12-0/MANIFEST.md`）
- 読み取りのみ: `gh release list --repo YuSabo90002/{libsekka,fcitx5-sekka}` → 両方 `v0.12.0` が Latest（libsekka 2026-12-03T23:38Z、fcitx5-sekka 2026-12-04T01:56Z）。`gh release view v0.12.0 … --json assets` → 添付は `.deb` が `…_0.12.0-1.ubuntu26.04_amd64.deb`、`.rpm` 2つ、`SHA256SUMS`
- 読み取りのみ: `gh run list --repo YuSabo90002/{libsekka,fcitx5-sekka} --limit 6` → 直近の Nix・CI・Release はすべて success（libsekka の v0.12.0 タグの Nix と 23:36 の master の Nix は attempt 2、01:54 の master の Nix は attempt 1）
- 読み取りのみ: `gh run view 47247430176 --repo YuSabo90002/fcitx5-sekka --log` → cachix-action が `Pushing /nix/store/…-SKK-JISYO.L` 等を出力（403 の行は見当たらない）
- 読み取りのみ: `gh api repos/YuSabo90002/libsekka/commits` → 公開 master の先頭は `8546562 fix(libsekka): wait for sled's file lock …`、その前が `7a52708`、`e6c8133 chore(libsekka): release 0.12.0`（= v0.12.0）。公開 master の `src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある
- `git ls-remote origin 'refs/heads/tags/*'` → 0 件、`git ls-remote --tags origin 'milestone/*'` → 36 行、`git ls-remote --heads origin` → 1 件（master のみ）

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml` version `0.12.0`、edition 2021、crate-type cdylib/staticlib/rlib、依存は sled 0.34・strsim・serde/serde_json・memmap2・encoding_rs、dev は criterion・tempfile）。ツールチェーン Rust 1.100.1（`rust-toolchain.toml`、CI の `dtolnay/rust-toolchain` も 1.100.1）。C++ の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.12.0)`、`find_package(Fcitx5Core 5.1.13)`、`pkg_check_modules(SEKKA … sekka>=0.12.0)`）。dev shell の fcitx5 は 5.1.16。E2E は pytest＋jeepney（`e2e/`）、`tools/tests` は pytest＋PyYAML。Nix flake は3つ: ルート（dev shell、nixpkgs-unstable＋fenix）、`libsekka/flake.nix`、`fcitx5-sekka/flake.nix`（入力 `github:YuSabo90002/libsekka/v0.12.0`、`flake.lock` あり、locked.rev `e6c8133…`）。配布は nFPM（両サブツリーの `packaging/`）。
- **Entry points**: C ABI `libsekka/src/capi.rs`（`extern "C"` 関数 33 個、`sekka_context_new` `capi.rs:820` 〜 `sekka_context_trigger` `capi.rs:2070`）。CLI `libsekka/bin/sekka-dict-tool.rs`。例 `libsekka/examples/{inspect-candidates,make-legacy-user-dict}.rs`、ベンチ `libsekka/benches/conversion_bench.rs`。アドオン `fcitx5-sekka/src/sekka.cpp`（`SekkaEngine`、設定は `sekkaconfig.h`: TriggerKey・SandS・StickyShiftKey・HintKey・SelectionKeys 等）。CI はモノレポ `.github/workflows/ci.yml`（libsekka・fcitx5-sekka（Arch コンテナ）・commitlint・tools-tests・e2e（`.github/ci/e2e.sh`）・nix）と、公開サブツリーの `{libsekka,fcitx5-sekka}/.github/workflows/{ci,nix,release}.yml`。
- **Architecture**: libsekka が状態機械（`context.rs`）・ローマ字（`romaji.rs`・`kana_romaji.rs`・`roman_index.rs`）・候補（`candidate.rs`・`conversion.rs`）・あいまい検索（`fuzzy.rs`・`symspell.rs`）・ヒント（`hint.rs`）・キー設定（`key_options.rs`）・辞書（`dictionary/{immutable_dict,user_dict,dict_format}.rs`、マスター辞書は mmap、ユーザー辞書は sled）を持ち、`capi.rs` の C ABI で公開する。fcitx5-sekka はキーイベントを `sekka_context_process_key_event` に渡し、プリエディット・候補・ガイドを C ABI から取り出して fcitx5 の UI（`sekkacandidatelist.cpp`）に写す。辞書のパス解決は `sekkadictpath.cpp`。設定保存時は全コンテキストから辞書を外し `closeDictionaries()`→`openDictionaries()`（`sekka.cpp:623-624`）。公開は `tools/mirror.sh` で subtree ミラーに出す。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・モノレポのコミットは日本語。コミットは Conventional Commits＋GSD Path の `T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`、CI の commitlint ジョブ）。公開ミラーのコミットは英語の Conventional Commits（例 `fix(libsekka): …`）。Rust のテスト名は英文の snake_case、`#[cfg(test)]` モジュール内、tempfile を使う。`unsafe` は `capi.rs` と `immutable_dict.rs` の `Mmap::map` のみ（憲章）。C++ は camelCase、`-Wall -Wextra -Werror`、GoogleTest（`fcitx5-sekka/test/`）。E2E は `e2e/conftest.py` の隔離ハーネスのみ。`tools/tests` は日本語のテスト名で README・workflow・flake を静的検査する。README の日英は同内容。版上げは libsekka・fcitx5-sekka の両方（Cargo.toml、CMakeLists.txt の `project` と `GITHUB_ACTION_BUILD_SEKKA_VERSION`、metainfo の `<release>`、`pkg_check_modules` の下限）をそろえる慣習。
- **Maturity**: libsekka の単体テスト 572（1 ignored は計測用 `user_dict.rs:1555`）＋統合テスト 4 ファイル（`libsekka/tests/`）、GoogleTest は `TEST`/`TEST_F` 120 個（13 ファイル）、E2E は 42 ファイル・テスト関数 約277、`tools/tests` 153。E2E に有効な xfail/skip マーカーは無い（`grep -rn xfail e2e/*.py` はコメント内の履歴のみ）。`libsekka/src`・`fcitx5-sekka/src` に TODO/FIXME/`todo!` は無い。公開は libsekka・fcitx5-sekka とも v0.12.0 の Release（.deb・.rpm・`SHA256SUMS`）があり、Nix flake と Cachix への push も動いている。
- **Recent activity**: 2026-11-28 以降 M007〜M018 を出荷（PR #7〜#18）。直近 M015〜M018 は版上げ（0.11.0・0.12.0）、M016 のリリースバイナリ（flake・nix.yml・release.yml・packaging・README のインストール節）、M018 のユーザー辞書のロック待ちと .deb 名の `~` 除去・`fcitx5-sekka/flake.lock`。`git log --since=2026-11-28 --no-merges --name-only`（`.project` 除く）の上位は `libsekka/src`（18）、`fcitx5-sekka/src`（11）、`fcitx5-sekka/test`・`fcitx5-sekka/README*`（各 8）、`tools/tests`（6）。最後の機能追加は M013（候補ウィンドウのページ送り）・M014（あいまい補完の順位）。

## Finding: 公開 libsekka の v0.12.0 タグにはロック待ちの修正が入っておらず、fcitx5-sekka の flake.lock はその v0.12.0 を固定している

- **Claim**: M018 のロック待ち（`LOCK_WAIT_LIMIT`、`libsekka/src/dictionary/user_dict.rs:157-209`）は公開 libsekka の master（`8546562`）には出ているが、v0.12.0 タグ（`e6c8133`）の後のコミットである。`fcitx5-sekka/flake.lock` は libsekka を `v0.12.0`＝`e6c8133` に固定しているので、公開 fcitx5-sekka の Nix パッケージと、v0.12.0 の Release の libsekka .deb/.rpm には、ロック待ちが入っていない。モノレポの HEAD（2cfa07c）の libsekka は版 0.12.0 のまま修正を含む。
- **Source**: `gh api repos/YuSabo90002/libsekka/commits`（上記）、`fcitx5-sekka/flake.lock:35,40`、`libsekka/Cargo.toml` の version `0.12.0`、M018 INTENT SC6（版は上げない）
- **Confidence**: high
- **Why it matters here**: 「0.12.0」という同じ版に、修正あり（モノレポ・公開 master）と修正なし（公開タグ・Release・fcitx5-sekka の lock）の2つの中身がある。修正を利用者へ届けるには版上げ（0.12.1 等）と lock の更新が要る。次の milestone の範囲を決める前提になる。

## Finding: 引き継いだ DOCS-AUDIT の #31〜#36・#40 は、M018 で対処済みなのに Planned が `no` のまま

- **Claim**: 有効な `.project/research/DOCS-AUDIT.md`（M018 の ship で引き継いだもの）の User rulings で、#31〜#36（fix-doc、.deb 名）と #40（fix-code、断続的なテスト）の Planned が `no`。M018 の `PLAN.md:17` は T001 が #40、T002 が #31〜#36 を扱うと書き、MANIFEST は全基準 met。現行コードでも `LOCK_WAIT_LIMIT` があり、`cargo test` は失敗 0。
- **Source**: `.project/research/DOCS-AUDIT.md:854-891`、`.project/archive/018-release-prep-0-12-0/plan/PLAN.md:17`、同 `MANIFEST.md`（「Carried forward: 7 DOCS-AUDIT ruling(s)」）
- **Confidence**: high
- **Why it matters here**: plan フェーズがこの7件を「未計画の裁定」として再び提案しうる。docs auditor の再検証で verified になるかを確かめ、行の扱いを決める必要がある。

## Finding: Cachix への push は現在動いている（#18・#21・#25・#29・#37・#38 の前提が変わった可能性）

- **Claim**: 公開 fcitx5-sekka の最新 nix.yml 実行（47247430176、2026-12-04T01:54Z、success）のログに cachix-action の `Pushing /nix/store/…` が出ており、403 の行は見当たらない。`https://sekka.cachix.org/nix-cache-info` は 200。DOCS-AUDIT は #18・#21・#37・#38 を「push が 403」の前提で accept-drift にしている。
- **Source**: Checks run の `gh run view … --log`、`curl https://sekka.cachix.org/nix-cache-info`、`.project/research/DOCS-AUDIT.md` の Remediation queue #18・#37・#38
- **Confidence**: medium（ログの一部を grep しただけで、push の完了や narinfo の存在は確かめていない）
- **Why it matters here**: 裁定の前提（token の作り直し待ち）が解消していれば、README・PUBLISHING.md の Cachix の記述は verified に変わりうる。docs auditor の確認対象。

## Finding: 製品コードの設定再読み込みは閉じた直後に同じユーザー辞書を開き直し、その守りは libsekka 側の 1 秒の待ちだけ

- **Claim**: `sekka.cpp:623-624` は `closeDictionaries()` の直後に `openDictionaries()` を呼ぶ。`UserDict::open`（`user_dict.rs:219`）・`open_with`（`:259`）は sled の `could not acquire lock … WouldBlock` に限り最大 1 秒、5ms〜50ms の間隔で開き直す（`:157-209`）。fcitx5-sekka 側に待ちや再試行は無い。この経路の E2E（設定保存→即再読み込みでユーザー辞書が開けること）があるかは確かめていない。
- **Source**: 上記の行
- **Confidence**: medium（コードの経路は high、E2E の有無は未確認）
- **Why it matters here**: 修正が届いていない公開 v0.12.0 の利用者では、設定保存でユーザー辞書の読み込み失敗通知が出うる（実機での発生は未確認）。

## Finding: プライマリのリポジトリに、origin に無い `remotes/origin/tags/milestone/*` の追跡ブランチが 18 本残っている

- **Claim**: `git branch -a` に `remotes/origin/tags/milestone/001-…`〜`018-…` が出るが、`git ls-remote origin 'refs/heads/tags/*'` は 0 件。origin の heads は master の1本、milestone タグ（`refs/tags/milestone/*`）は存在する。ほかにローカルブランチ `windows-sekka-plan`・`001-fcitx5-sekka-impl`・`pub/libsekka`・`pub/fcitx5-sekka` がある。
- **Source**: Checks run の `git ls-remote`、`git branch -a`
- **Confidence**: high
- **Why it matters here**: 製品には影響しない。ブランチ名・タグ名を検査するツール（GSD Path の validate-integrated・mirror.sh）が `origin/tags/...` を誤って拾わないかは確かめていない。

## Apparent intent

- 配布の整備（Nix・.deb・.rpm・Cachix・Release）が一巡し、次はロック待ちなど M018 の修正を含む版（0.12.1 か 0.13.0）の公開か、入力機能の追加に戻る段階にある — 推論。根拠は M015〜M018 がすべて版上げ・配布・安定化で、最後の機能追加が M013・M014 であること。
- Windows 版の program は取りやめ、成果物はローカルブランチ `windows-sekka-plan` に残っている — `git branch -a` と自動メモリ（ユーザーの記録）による。CHARTER.md・ROADMAP.md は無く、単一 milestone のフローで進んでいる。
- 憲章 IV の 5ms・1ms（DOCS-AUDIT #9・#10）は計測が無いまま accept-drift が続いている — `.project/research/DOCS-AUDIT.md` の User rulings。

## Open questions for define

- M019 の目的は何か（公開 v0.12.0 に入っていない M018 の修正を出す版上げ＝0.12.1 等／入力機能の追加／その他）。
- 修正を公開する場合、版は 0.12.1（パッチ）か 0.13.0 か。fcitx5-sekka の flake.lock・`pkg_check_modules` の下限・SONAME（`libsekka.so.0.12`）をどう扱うか。
- DOCS-AUDIT の #31〜#36・#40（M018 で対処済みに見える）と、Cachix 関連の #18・#21・#25・#29・#37・#38（push が動いているように見える）の裁定を、docs auditor の再検証の結果でどう更新するか。
- 設定保存時の辞書の開き直しについて、E2E での確認を範囲に入れるか。

## Blocked areas

- ctest・`e2e/` の pytest・clippy・fmt・nix build — 実行していない（時間の都合。M018 ship の project Verify の記録に依拠）。
- Cachix 上のパッケージの存在（narinfo）— 出力パスを特定しておらず未確認。
