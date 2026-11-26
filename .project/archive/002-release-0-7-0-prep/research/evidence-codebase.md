# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-26（Audited HEAD 4dd6b58db41b54b3706fd081910153c07cabd7b7、sidecar `verify/inspect-codebase`）
Checks run:
- sidecar の `libsekka/` で `cargo test --offline` → 全スイート合格（460 + 21 + 14 + 3 + 18 + 1 + 0 = 517 passed、0 failed、1 ignored）
- `git ls-remote --tags https://github.com/YuSabo90002/libsekka.git` → `v0.1.0`〜`v0.6.0`（v0.6.0 = 6a572c9）
- `git ls-remote --tags https://github.com/YuSabo90002/fcitx5-sekka.git` → `v0.1.0`〜`v0.6.0`（v0.6.0 = 882dd55）
- `git ls-remote --tags https://github.com/YuSabo90002/sekka-workspace.git` → `milestone/001-double-caps-and-cleanup`、`mirror/{libsekka,fcitx5-sekka}`（どちらも 4dd6b58）、`v1.0`〜`v1.5`
- `gh run list -R YuSabo90002/sekka-workspace -L 6` → PR #1 の pull_request 実行（45439031645）が failure、master への push 実行（45439342647）は success
- `gh pr checks 1 -R YuSabo90002/sekka-workspace` → `Commit Message Lint` fail、`libsekka (Rust)`・`fcitx5-sekka (C++)` pass
- `gh run list -R YuSabo90002/{libsekka,fcitx5-sekka} -L 3` → 両公開リポジトリとも 2026-11-25 15:31Z の push CI が success
- `gh release list -R YuSabo90002/{libsekka,fcitx5-sekka}` → 出力なし（GitHub Release は0件）
- `git for-each-ref refs/tags refs/heads/pub refs/remotes`、`git rev-parse pub/<name>^{tree}` と `4dd6b58:<name>` の比較、`git diff --stat` 各種（下の Finding に結果）
- ctest・e2e pytest・cmake ビルドは実行していない（M001 の ship で同じ HEAD 4dd6b58 の project Verify が記録済み: archive MANIFEST の SC「project Verify」行）

## Map

- **Stack**: Rust（edition 2021、crate `sekka` 0.6.0、依存 sled 0.34・strsim 0.11・serde・memmap2 0.9・encoding_rs 0.8、crate-type cdylib/staticlib/rlib、cargo-c と cbindgen で C ABI 配布）＋ C++20（CMake ≥3.13、`project(fcitx5-sekka VERSION 0.6.0)`、Fcitx5Core ≥5.1.13、Fcitx5ModuleNotifications、gettext、GoogleTest）＋ Python pytest/jeepney の E2E。開発環境は Nix flake（fenix latest の Rust、x86_64-linux のみ）。CI はモノレポ `.github/workflows/ci.yml`（ubuntu の Rust ジョブ、archlinux コンテナの C++ ジョブ、PR 限定の commitlint）と、各公開サブツリー内の `.github/workflows/ci.yml`。
- **Entry points**: fcitx5 アドオン `fcitx5-sekka/src/sekka.cpp`（`FCITX_ADDON_FACTORY_V2`）。libsekka の C ABI は `libsekka/src/capi.rs`。補助バイナリ `libsekka/bin/sekka-dict-tool.rs`。CI 用ヘルパ `fcitx5-sekka/bin/sekka_version.sh`（CMakeLists.txt の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` 行を sed で読む）。公開ミラー用 `tools/mirror.sh`。
- **Architecture**: fcitx5 のキーイベントを fcitx5-sekka が C ABI 経由で libsekka の状態機械（`context.rs`・`conversion.rs`・`romaji.rs` ほか、辞書は `dictionary/` の mmap マスター辞書＋sled のユーザー辞書）へ渡し、返った preedit・候補・ガイドを fcitx5 の標準 UI に写す。libsekka は pkg-config `sekka` で検出される（`pkg_check_modules(SEKKA ... sekka>=0.1)`）。E2E は隔離 dbus-daemon 上の fcitx5 に DBus で接続する。
- **Conventions**: 公開サブツリー内コメントは英語、それ以外の文書・e2e・モノレポのコミットは日本語（CLAUDE.md・憲章）。モノレポの GSD Path コミット件名は `T00N:`・`plan:`・`build:`・`ship:`（日本語本文）。公開ミラーの履歴は英語の Conventional Commits（`feat(libsekka): …` 等）。リリースは公開側で `chore(<name>): release X.Y.Z` コミットに `vX.Y.Z` タグ（libsekka は Cargo.toml＋Cargo.lock の2行、fcitx5-sekka は `project(VERSION)`・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・metainfo の `<release>` 追加の3箇所: 2bf154c・dbff5fa）。
- **Maturity**: libsekka の cargo test は 517 合格（本スキャンで実行）。fcitx5-sekka の GoogleTest は `test/` に10ファイル、e2e は `e2e/` に test_*.py 37ファイル。M001 の ship 記録では ctest 85/85、pytest 241 passed・1 xfailed。両公開リポジトリの CI は最新 push で success。
- **Recent activity**: 直近は M001（2026-11-25、T001〜T005: KAnji 救済、README、開発文書整理、テスト補強、RSS 計測と憲章改訂）と、その公開ミラーへの反映（2026-11-26 00:31 JST、libsekka 3コミット・fcitx5-sekka 1コミット）。その前は 2026-10-12 の v1.5（スラッシュ区切り・リアルタイムガイド）と 0.6.0 リリース、2026-11-11 の GSD Core → GSD Path 移行。

## Finding: 公開ミラーは M001 まで反映済みだが、どちらも 0.6.0 のまま未リリース

- **Claim**: `pub/libsekka`（1f7f0c4）と `pub/fcitx5-sekka`（c7aca6e）の tree はそれぞれ `4dd6b58:libsekka`・`4dd6b58:fcitx5-sekka` と一致し、公開 master と同じ commit。公開 `v0.6.0` タグ以降に libsekka は3コミット（docs・feat・test）、fcitx5-sekka は1コミット（docs）が載っている。バージョン表記は Cargo.toml:3・Cargo.lock:667・CMakeLists.txt:2・CMakeLists.txt:28・metainfo.xml.in:17 のすべてで 0.6.0 のまま。GitHub Release は両リポジトリとも0件（タグのみ）。
- **Source**: `git rev-parse pub/libsekka^{tree}` = `4dd6b58:libsekka` = 63d910b…、fcitx5 側 bb453d9…；`git log 6a572c9..pub/libsekka`（3件）・`git log 882dd55..pub/fcitx5-sekka`（1件）；`grep -rn 0.6.0`；`gh release list`（空）
- **Confidence**: high
- **Why it matters here**: リリースで必要なのはコードの公開ではなく、バージョン上げのコミットとタグ付けだけである。M002 の差分は小さく、ミラーの前提（`mirror/*` タグ = 4dd6b58）もそろっている。

## Finding: 0.6.0 以降の libsekka の変更は内部挙動のみで C ABI は不変、fcitx5-sekka はドキュメントのみ

- **Claim**: `git diff --stat 6a572c9 pub/libsekka` は README 2本・`src/context.rs`・`src/conversion.rs`・`tests/uppercase_rescue.rs` のみで `src/capi.rs`・`cbindgen.toml` に変更なし。`git diff --stat 882dd55 pub/fcitx5-sekka` は README.md・README.en.md のみ。
- **Source**: 上記コマンドの出力（libsekka 5 files +345/-7、fcitx5-sekka 2 files +54/-8）
- **Confidence**: high
- **Why it matters here**: 次の番号（0.6.1 / 0.7.0 など）を決める材料。libsekka は `feat(libsekka)` を含む挙動変更、fcitx5-sekka はコード変更なしという非対称がある。番号の選び方は利用者が決める。

## Finding: fcitx5-sekka の公開 CI は libsekka の `v<GITHUB_ACTION_BUILD_SEKKA_VERSION>` タグを checkout する

- **Claim**: `fcitx5-sekka/.github/workflows/ci.yml:25-34` は `bin/sekka_version.sh` で `CMakeLists.txt:28` の値を読み、`YuSabo90002/libsekka` を `ref: v<version>` で checkout してビルドする。値を上げたコミットを fcitx5-sekka 公開リポジトリに push した時点で、libsekka 側に同じタグが無ければ CI は checkout で落ちる。PUBLISHING.md:57-59 にも同趣旨の注意がある。
- **Source**: fcitx5-sekka/.github/workflows/ci.yml:25-34、fcitx5-sekka/bin/sekka_version.sh:5、fcitx5-sekka/CMakeLists.txt:26-28、PUBLISHING.md:57-59
- **Confidence**: high
- **Why it matters here**: 公開側の順序が決まる（libsekka のバージョン上げ → libsekka の push とタグ → fcitx5-sekka の push とタグ）。モノレポの CI（ci.yml:43-48）は同じツリーの libsekka を cinstall するので、この順序の誤りはモノレポの CI では検出されない。

## Finding: `tools/mirror.sh` はモノレポのコミットメッセージをそのまま再生するが、M001 の公開コミットは英語に書き直されている

- **Claim**: `tools/mirror.sh:47-52`（`GIT_AUTHOR_DATE=… git log -1 --format=%B "$c" | git commit-tree …`）は元のメッセージと author date を保つ。モノレポの M001 コミットの件名は日本語の `T001:`・`T002:`・`T004:`（author date 2026-11-25 00:49〜01:15）である。しかし公開側の対応コミット（8930c24・f7f594b・1f7f0c4・c7aca6e）は英語の Conventional Commits で、author date は 2026-11-26 00:31:07〜17（5秒刻み）。mirror.sh の出力とは一致しない。M001 のミラー反映は、スクリプトとは別の手作業（英語に書き直した再生）で行われたと推定される。
- **Source**: tools/mirror.sh；`git log -4 --format='%h a=%aI …' pub/libsekka`；`git log -1 --format='%h a=%aI %s' c9cfe7a / ac71859 / cf011e8`；PUBLISHING.md:56「コミットメッセージは英語で書く（公開履歴にそのまま出る）」と CLAUDE.md「モノレポのコミットメッセージは日本語」
- **Confidence**: high（手作業だったことは推定であり、medium）
- **Why it matters here**: M002 のバージョン上げも GSD Path の `T00N:`（日本語）コミットになる。`./tools/mirror.sh <name> --push` を素のまま使うと、日本語の件名が公開履歴に出る。前回のやり方（英語 `chore(<name>): release X.Y.Z` への書き換え）を手順として持つのか、スクリプトを直すのかが未決。

## Finding: ルート CI の commitlint は GSD Path の件名をすべて弾き、M001 の PR #1 は赤のまま merge された

- **Claim**: `.github/workflows/ci.yml:63-78` は PR の全コミット件名を `^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?: .+` で検査し、1件でも外れれば失敗する。GSD Path が作る `T001:`・`plan:`・`ship:` は外れる（`build:` だけは通る）。PR #1 の `Commit Message Lint` は fail で、それでも merge 済み（master の push CI は success）。STATE.md は `integration: pull-request`。
- **Source**: .github/workflows/ci.yml:63-78；`gh pr checks 1 -R YuSabo90002/sekka-workspace`；`gh run list`（run 45439031645 failure）；.project/STATE.md:13-14
- **Confidence**: high
- **Why it matters here**: pull-request 統合の milestone では、毎回この検査が構造的に赤になる。CLAUDE.md は「コミットは Conventional Commits（GSD Path が付ける `build:` などの接頭辞は英語のまま）」としており、正規表現と運用の食い違いをどちらに寄せるかは利用者の判断。

## Finding: モノレポのローカルタグに、公開リポジトリと食い違う `v0.x` が残っている

- **Claim**: モノレポのローカルタグ `v0.4.0`（7843b89）・`v0.5.0`（bd48c25）・`v0.6.0`（2bf154c）は、公開 libsekka の同名タグ（8c86faf・dd08a20・6a572c9）と別の commit を指す。2bf154c はモノレポ側の `chore(libsekka): release 0.6.0` で、`pub/libsekka` の祖先ではない。`v0.1.0` は fcitx5-sekka の初回、`v0.2.0`・`v0.3.0` は libsekka の commit を指しており、接頭辞なしの `v0.x` が2リポジトリ分混在している。別に `libsekka-v0.1.0〜v0.3.0`・`fcitx5-sekka-v0.1.0〜v0.3.0` があるが、0.4.0 以降は無い。origin（sekka-workspace）には `v0.x` は push されておらず、`v1.0〜v1.5`（GSD Core のマイルストーン）と `milestone/001-…` がある。ほかに `remotes/origin/tags/milestone/001-double-caps-and-cleanup` という、名前が `tags/` で始まるリモート追跡ブランチがある。
- **Source**: `git for-each-ref refs/tags refs/heads/pub refs/remotes`；`git merge-base --is-ancestor 2bf154c pub/libsekka`（not ancestor）；`git ls-remote --tags` ×3
- **Confidence**: high
- **Why it matters here**: リリースタグを打つ場所（公開リポジトリのどの commit か）と命名（`v0.7.0` か接頭辞付きか）を決める際、ローカルのタグは参照元にならない。`git push --tags` 系の操作は、食い違ったタグを公開リポジトリやモノレポに出す危険がある。

## Finding: 前回のリリースはモノレポで2コミット（各サブツリー1つ）として作られている

- **Claim**: 0.6.0 はモノレポで `2bf154c chore(libsekka): release 0.6.0`（Cargo.toml・Cargo.lock 各1行）と `dbff5fa chore(fcitx5-sekka): release 0.6.0`（CMakeLists.txt 2行・metainfo に `<release version="0.6.0" date="2026-10-12"/>` を1行追加）の2コミット。公開側の 6a572c9・882dd55 は、それぞれの英語再生である。
- **Source**: `git show --stat 2bf154c`・`git show --stat dbff5fa`・`git show dbff5fa -- fcitx5-sekka/CMakeLists.txt`；fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:16-23
- **Confidence**: high
- **Why it matters here**: バージョン上げの対象は5箇所（Cargo.toml:3、Cargo.lock:667、CMakeLists.txt:2、CMakeLists.txt:28、metainfo の `<releases>` 先頭への追記と日付）。ミラーがサブツリー単位でコミットを再生するので、サブツリーごとに分けたほうが前回と同じ公開履歴の形になる。ただし GSD Path のタスク分割（ファイル範囲）とどう対応させるかは planner の判断。

## Finding: 憲章の `c_tests/` は存在しない

- **Claim**: 憲章（「C ABI 関数は `c_tests/` ディレクトリに C または C++ でテストを作成」・プロジェクト構成図）にある `libsekka/c_tests/` は存在しない。C ABI の検査は `libsekka/src/capi.rs` 内の Rust テスト（例 `capi::tests::a_null_out_error_does_not_crash`）と、fcitx5-sekka 側の GoogleTest が担っている。
- **Source**: `ls libsekka`（c_tests なし）；`cargo test --offline` の出力
- **Confidence**: high
- **Why it matters here**: リリースの品質ゲートを憲章の表どおりに読むと「`c_tests/` 全通過」が満たせない。M001 の DOCS-AUDIT で既に扱われたかどうかは本スキャンでは確認していない（docs auditor の範囲）。

## Apparent intent

- 推論: M002 は機能追加ではなく、M001 までの成果を公開ミラーの正式リリース（両リポジトリ同じ番号のタグ）にする milestone。根拠は、公開 master が 4dd6b58 と tree 一致で、差分がバージョン表記とタグだけであること、および brief の文脈。
- 推論: 公開履歴は「英語の Conventional Commits のみ」を保とうとしている。根拠は PUBLISHING.md:17-19,56 と、M001 の反映時に日本語の `T00N:` を英語へ書き直した実績。
- 推論: 将来 fcitx5-sekka は fcitx org へ移管される前提で、リリース手順は fcitx5-cskk に倣う。根拠は sekka_version.sh・CMakeLists.txt:26-27 のコメントと PUBLISHING.md:60-61。

## Open questions for define

- 次の番号: 両サブツリーとも同じ番号にするか（前回まで 0.1〜0.6 は同番号）。libsekka は挙動の feat、fcitx5-sekka は docs のみという差をどう扱うか（0.7.0 / 0.6.1 など）。
- 公開ミラーへのバージョン上げコミットの件名: 前回と同じ `chore(<name>): release X.Y.Z` の英語にするか。そのために `tools/mirror.sh` へメッセージ書き換え（または英語メッセージの指定）を足すのか、手作業の手順を PUBLISHING.md に書くのか。
- タグを打つ場所と範囲: 公開2リポジトリの `vX.Y.Z` だけか、GitHub Release（現在0件）も作るか、モノレポにも何か付けるか。ローカルの食い違った `v0.4.0〜v0.6.0` タグを整理するか。
- metainfo の `<release date>` に入れる日付（タグを打つ日か、コミットの日か）。
- ルート CI の commitlint: GSD Path の件名（`T00N:`・`plan:`・`ship:`）を許すよう正規表現を広げるか、PR では外すか、赤のまま merge する運用を続けるか。M002 の PR でも同じ失敗が起きる。
- 公開への push・タグ付け（外部への publish 操作）を pipeline の task として行うのか、ship 後に利用者が手で行うのか。

## Blocked areas

- `.project/archive/` 配下は guard により grep/sed で読めず、Read ツールで MANIFEST.md のみ確認した（M001 の DOCS-AUDIT・FINAL の詳細は未確認）。
- ctest と e2e pytest は本スキャンでは実行していない（M001 ship 時の同 HEAD の記録に依拠）。
- 公開リポジトリ側のブランチ保護・リリース設定（GitHub の設定画面）は確認していない。
