# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-06（Audited HEAD d183493f727b272691882cd4575551a8cc6feb29、検証用サイドカーで実施）
Checks run:
- `nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests`（サイドカー）→ 153 passed（`test_e4_check_passes_on_real_tree` を含み、現ツリーで `check_libsekka_tag.sh` は exit 0）
- 試し（スクラッチのコピー `/tmp/claude-1000/s/173899930439/scratchpad/relock/fcitx5-sekka`、サイドカーもプライマリも変えていない）: `flake.nix` のタグを `v0.12.1`、`CMakeLists.txt` の `project` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`sekka>=` を 0.12.1 に書き換え、`nix flake lock "path:…"` → 入力 `libsekka` だけが `e6c8133…`→`0fa5c3a…`（narHash `sha256-lMrj49BD…`）に更新。`diff` は libsekka の節の `lastModified`・`narHash`・`rev`・`ref` の4行だけ（fenix・nixpkgs・rust-analyzer-src は同じ）。`./bin/check_libsekka_tag.sh` → exit 0。`nix build "path:…" --no-link` → 成功（`/nix/store/1zbz908q…-fcitx5-sekka-0.12.1`）
- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・モノレポの `nix build` は実行していない（M019 の ship の project Verify が同じ HEAD の内容で通過済み、`.project/archive/019-libsekka-0-12-1/MANIFEST.md`「project verify passed」）
- 読み取りのみ: `git ls-remote https://github.com/YuSabo90002/libsekka.git` → HEAD・master・`v0.12.1` が `0fa5c3a`、`v0.12.0` が `e6c8133`
- 読み取りのみ: `git ls-remote https://github.com/YuSabo90002/fcitx5-sekka.git` → HEAD・master・`v0.12.0` が `7e15d6e`（`v0.12.1` は無い）
- 読み取りのみ: `gh release list --repo YuSabo90002/{libsekka,fcitx5-sekka}` → libsekka は `v0.12.1` が Latest（2026-12-06T11:56:57Z）、fcitx5-sekka は `v0.12.0` が Latest（2026-12-04T01:56:21Z）。`gh release view v0.12.1 --repo YuSabo90002/libsekka` の添付 → `libsekka-0.12.1-1.fc44.x86_64.rpm`・`libsekka-0.12.1-1.fc45.x86_64.rpm`・`libsekka_0.12.1-1.ubuntu26.04_amd64.deb`・`SHA256SUMS`
- 読み取りのみ: `gh run list --repo YuSabo90002/libsekka --limit 6` → `v0.12.1` の Nix・Release、master の Nix・CI がすべて success（2026-12-06T11:55Z）
- 読み取りのみ: `gh api …/libsekka/commits` → 公開 master は `0fa5c3a chore(libsekka): release 0.12.1` ← `8546562 fix(libsekka): wait for sled's file lock …` ← `7a52708` ← `e6c8133`（v0.12.0）
- 読み取りのみ: tree の照合 `gh api …/git/commits/<sha> -q .tree.sha` と `git rev-parse d183493:<subtree>` → 公開 libsekka `0fa5c3a` の tree＝`d183493:libsekka`＝`7bcdda19…`、公開 fcitx5-sekka `7e15d6e` の tree＝`d183493:fcitx5-sekka`＝`725dd774…`
- 読み取りのみ: `git ls-remote origin` → master＝`d183493`、`refs/tags/mirror/libsekka`＝`d183493`、`refs/tags/mirror/fcitx5-sekka`＝`2cfa07c`、`milestone/019-libsekka-0-12-1` の指す先＝`d183493`
- 読み取りのみ: `gh pr view 19`・`gh run list`（モノレポ）→ PR #19 の CI（pull_request）は 16:06:40Z 開始・16:18:07Z 完了・success、merge は 16:19:08Z（checks の完了の後）

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml:3` `version = "0.12.1"`、SONAME `libsekka.so.0.12`、依存は sled 0.34・strsim・serde/serde_json・memmap2・encoding_rs）。ツールチェーン Rust 1.100.1（`rust-toolchain.toml`）。C++ の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt:2` `project(fcitx5-sekka VERSION 0.12.0)`、`:28` `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`、`:29` `pkg_check_modules(SEKKA … sekka>=0.12.0)`、`find_package(Fcitx5Core 5.1.13)`）。E2E は pytest＋jeepney（`e2e/`）、`tools/tests` は pytest。Nix flake は3つ（ルートの dev shell、`libsekka/flake.nix`、`fcitx5-sekka/flake.nix`。後者の入力は `github:YuSabo90002/libsekka/v0.12.0`（`flake.nix:7`）、`flake.lock:35,40` は `e6c8133`・`v0.12.0`）。配布は nFPM（`fcitx5-sekka/packaging/nfpm.yaml:37,60` が libsekka に `>= ${SEKKA_LIB_VERSION}` で依存、その値は `bin/sekka_version.sh`＝`GITHUB_ACTION_BUILD_SEKKA_VERSION`）。
- **Entry points**: C ABI `libsekka/src/capi.rs`、CLI `libsekka/bin/sekka-dict-tool.rs`、アドオン `fcitx5-sekka/src/sekka.cpp`（`SekkaEngine`）。版に関わる入口: `fcitx5-sekka/bin/sekka_version.sh`（`GITHUB_ACTION_BUILD_SEKKA_VERSION` を出す）、`fcitx5-sekka/bin/check_libsekka_tag.sh`（その版と `flake.nix`・`flake.lock` の libsekka のタグの一致を検査）。公開 fcitx5-sekka の `.github/workflows/ci.yml:27-34`・`release.yml:49-56` は `v$(sekka_version.sh)` のタグの公開 libsekka をソースから入れてビルドし、`release.yml` の check-version はタグと `project()` の版の一致と `check_libsekka_tag.sh` を要求する。モノレポの `.github/workflows/ci.yml:114-140`（nix ジョブ）は fcitx5-sekka の flake を `--override-input libsekka ./libsekka` でだけビルドする（lock のとおりのビルドは CI に無い）。
- **Architecture**: libsekka が状態機械・ローマ字・候補・あいまい検索・ヒント・辞書（マスターは mmap、ユーザーは sled）を持ち、`capi.rs` の C ABI で公開する。fcitx5-sekka はキーイベントを C ABI に渡し、プリエディット・候補・ガイドを fcitx5 の UI に写す薄い層。公開は `tools/mirror.sh` による subtree の commit 単位の再生で、`PUBLISHING.md`「公開の順序とタグ」は libsekka→（`flake.lock` の作り直し）→fcitx5-sekka の順。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・モノレポのコミットは日本語。コミットは Conventional Commits＋`T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`）。公開ミラーのコミットは英語（例 `chore(libsekka): release 0.12.1`、`--messages`）。版上げで fcitx5-sekka を動かすときは `CMakeLists.txt` の `project` と `GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限、`org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<release>` 先頭行（日付つき、新しい順）、`flake.nix` のタグ、`flake.lock` をそろえる（M017 `b9fc664`・M018 `9098a99` の前例）。`flake.lock` は公開済みのタグでしか作れず、M018 では milestone の task（T002）の中で `nix flake lock` した。integration は pull-request（`STATE.md`）、PR は checks の完了後に merge（`PUBLISHING.md`、M019 で追加）。
- **Maturity**: M019 の ship で project Verify（flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/`）が通過済み。今回の `tools/tests` は 153 passed。fcitx5-sekka のコードは公開 `v0.12.0` から変わっていない（tree 一致）。公開 libsekka は `v0.12.1` の Release（.deb 1・.rpm 2・`SHA256SUMS`）と Nix・CI が success。
- **Recent activity**: M015〜M019 はすべて版上げ・配布・安定化（0.11.0・リリースバイナリ・0.12.0・ロック待ち・libsekka 0.12.1）。M019（`3afe2c7` T001 libsekka の版、`763fe8b` T002 `PUBLISHING.md` の PR の取り込みの節）の差分は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md` の3ファイル（`git diff --stat 2cfa07c d183493 -- . ':!.project'`）。M019 の build では T001 の Verify の末尾 `git diff --quiet` が未コミットの isolate で落ち、計画を直して再試行した（`497010c`・`798384b`）。

## Finding: fcitx5-sekka を 0.12.1 にするのに必要なものは公開側にすべてそろっており、lock の作り直しは libsekka の節の4行だけで済む

- **Claim**: 公開 libsekka の `v0.12.1`（`0fa5c3a`）は存在し、その tree はモノレポ `d183493:libsekka` と同一（ロック待ちの修正を含む）。スクラッチのコピーで版を 0.12.1 に書き換えて `nix flake lock` すると、`flake.lock` の変化は libsekka の節の `lastModified`・`narHash`・`rev`・`ref` の4行だけで、`check_libsekka_tag.sh` は exit 0、`nix build` も成功した。
- **Source**: Checks run の `git ls-remote`・tree の照合・relock の試し
- **Confidence**: high
- **Why it matters here**: M019 の INTENT が M020 の前提とした「libsekka `v0.12.1` の公開」は満たされている。M018 の T002 と同じく、`flake.lock` の作り直しを milestone の task の中で行える（ネットワークを要する）。lock の差分の期待値（4行だけ）を成功基準に書ける。

## Finding: fcitx5-sekka で版を持つ場所は5か所で、どれも 0.12.0 のまま

- **Claim**: `git grep -E "0\.12\.[01]"`（`.project`・`specs`・`.planning`・lock を除く）の当たりは、fcitx5-sekka では `CMakeLists.txt:2`（`project`）・`:28`（`GITHUB_ACTION_BUILD_SEKKA_VERSION`）・`:29`（`sekka>=0.12.0`）・`flake.nix:7`・`flake.lock:40`（と同じ節の rev 等）・`metainfo.xml.in:17`（`<release version="0.12.0" date="2026-12-04"/>`）だけ。README・`.github/release-notes.md`・`e2e/`・`tools/tests` に版の文字列は無い（`tools/tests/test_fcitx5_sekka_flake.py` は版を `CMakeLists.txt` から読む）。libsekka 側は `Cargo.toml:3` が 0.12.1 で、残りは SONAME の `.so.0.12` の記述のみ。
- **Source**: 上記の `git grep`、`tools/tests/test_fcitx5_sekka_flake.py:34-38`
- **Confidence**: high
- **Why it matters here**: 変更範囲の見積もり。`GITHUB_ACTION_BUILD_SEKKA_VERSION` を 0.12.1 にすると、nFPM の依存（`nfpm.yaml:37,60`）が自動的に `libsekka >= 0.12.1` になる。`pkg_check_modules` の下限は別の行で、上げるかは独立した判断。

## Finding: fcitx5-sekka のコードは公開 v0.12.0 から変わっておらず、M020 で出るのは版の文字列と lock だけ

- **Claim**: 公開 fcitx5-sekka の master＝`v0.12.0`＝`7e15d6e` の tree（`725dd774…`）は `d183493:fcitx5-sekka` と同一。origin の `mirror/fcitx5-sekka` は `2cfa07c`（M018 取り込み）、`mirror/libsekka` は `d183493`。
- **Source**: Checks run の tree の照合、`git ls-remote origin`
- **Confidence**: high
- **Why it matters here**: fcitx5-sekka の 0.12.1 は機能の変化が無い版上げで、利用者に届く差は「同梱ではなく依存する libsekka の最低版」と「Nix の flake が固定する libsekka」だけ。.deb・.rpm の利用者は既に libsekka 0.12.1 の Release だけで修正を受け取れる（fcitx5-sekka v0.12.0 の .deb は `>= 0.12.0` で依存）。版上げの価値は主に Nix の利用者と、公開 Release の組（`.github/release-notes.md` の「同じ release の libsekka のパッケージ」）をそろえることにある。

## Finding: モノレポの CI は lock のとおりの fcitx5-sekka の flake をビルドしない

- **Claim**: `.github/workflows/ci.yml:127-138` は fcitx5-sekka の flake を常に `--override-input libsekka ./libsekka`（または `path:` の libsekka）でビルドする。`flake.lock` が指す公開 libsekka でのビルドは、公開 fcitx5-sekka の `nix.yml` か、M019 SC2 のような手元の `nix build ./fcitx5-sekka --no-link` でしか確かめられない。M019 の project Verify も override の形だけ。
- **Source**: `.github/workflows/ci.yml:127-138`、`.project/archive/019-libsekka-0-12-1/plan/PLAN.md` の Project verify、同 INTENT SC2
- **Confidence**: high
- **Why it matters here**: lock を `v0.12.1` に作り直す milestone では、lock のとおりのビルドを成功基準に明示しないと、どの自動検査も新しい lock を通さない。

## Finding: 公開の手順書は「libsekka と fcitx5-sekka を同じ版で出す」流れで、fcitx5-sekka だけを出す場合の書き分けは無い

- **Claim**: `PUBLISHING.md`「### 公開の順序とタグ」の手順 1〜5 は libsekka の push とタグ→`flake.lock` の作成→fcitx5-sekka の push とタグ→`mirror/*` の更新を一続きで書く。M020 では libsekka のサブツリーに公開する差分が無い（`mirror/libsekka`＝`d183493`）ので手順 1・2 は空振りになり、`flake.lock` の作成も milestone の中で済む。この場合の扱いは書かれていない。
- **Source**: `PUBLISHING.md:91-137`、`git ls-remote origin` の `mirror/*`
- **Confidence**: medium（手順の解釈。空振りでも害は無い可能性がある）
- **Why it matters here**: merge 後の手作業の公開で迷いうる。文書を直すかは define の判断。

## Apparent intent

- M020 は fcitx5-sekka を 0.12.1 にして libsekka `v0.12.1` を固定し、M018 のロック待ちの修正を Nix の利用者にも届け、公開の両リポジトリの版をそろえる milestone — 推論。根拠は M019 INTENT の Scope out（「fcitx5-sekka の 0.12.1 … は … M020 で行う」）と、ユーザーの記録（M020 は fcitx5-sekka 0.12.1 予定）。
- 版上げ・配布の milestone が5回続き、入力機能の追加は M014 以降止まっている。fcitx5-sekka issue #4（変換した後のヒント）・issue #2（Windows 版）は M019 でも範囲外 — 推論、M019 INTENT の Scope out による。

## Open questions for define

- `pkg_check_modules(SEKKA … sekka>=…)` の下限を 0.12.1 に上げるか、0.12.0 のままにするか（`GITHUB_ACTION_BUILD_SEKKA_VERSION` を 0.12.1 にすれば nFPM の依存は自動で `>= 0.12.1` になる。M017 の前例では下限も版と同じにそろえた）。
- metainfo の `<release version="0.12.1" date="…"/>` の日付をいつにするか（これまでは公開日に近い日付。merge・公開の日は milestone の中では決まらない）。
- `flake.lock` の作り直しを M018 と同じく milestone の task の中で行うか（ネットワークが要る）。lock のとおりの `nix build ./fcitx5-sekka --no-link` を成功基準に入れるか。
- `PUBLISHING.md` に「fcitx5-sekka だけを出す版」の手順を書き足すか、今回は手順の空振りで済ませるか。
- 版上げ以外（issue #4 など）を同じ milestone に含めるか。

## Blocked areas

- cargo test・clippy・fmt・cmake・ctest・`e2e/` の pytest・モノレポのツリーでの `nix build` — 実行していない（M019 ship の project Verify の記録に依拠。HEAD は同じ `d183493`）。
- 公開 fcitx5-sekka の CI（Arch コンテナ）での libsekka `v0.12.1` に対するビルド — 公開リポジトリでは試せない。スクラッチの `nix build` で代わりに確かめた。
