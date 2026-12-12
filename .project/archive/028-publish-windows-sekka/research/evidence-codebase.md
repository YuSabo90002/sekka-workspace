# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-12（Audited HEAD 79c54f981b7b944c39fd604ec3f123fdf7a649ba、検証用の sidecar で実行）
Checks run:
- `python3 -m pytest tools/tests -q -p no:cacheprovider`（sidecar）→ 239 passed in 2.60s
- `git ls-remote --tags https://github.com/YuSabo90002/libsekka.git` → 最新の版タグは `v0.13.0`（`v0.14.0` は無い）
- `git ls-remote --tags https://github.com/YuSabo90002/fcitx5-sekka.git` → 最新の版タグは `v0.13.0`
- `git ls-remote https://github.com/YuSabo90002/windows-sekka.git` → `Repository not found`（公開リポジトリはまだ無い）
- `git show mirror/libsekka:libsekka/src/capi.rs` と HEAD の `libsekka/src/capi.rs` の `extern "C" fn sekka_*` の比較 → 33 → 51（18 関数が未公開）
- `git rev-list --count mirror/libsekka..HEAD -- libsekka` → 8、`mirror/fcitx5-sekka..HEAD -- fcitx5-sekka` → 2、`HEAD -- windows-sekka` → 49
- cargo の build・test・clippy は走らせていない（Windows のターゲットが要り、Linux の sidecar では合否が出ないため。公開タグでの単独ビルドはネットワーク取得込みの静的な根拠で判断した）

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、targets に `x86_64-pc-windows-msvc`・`i686-pc-windows-msvc`）。libsekka は crate `sekka` 0.14.0（`libsekka/Cargo.toml:2-3`、bin `sekka-dict-tool`）。fcitx5-sekka は C++/CMake 0.14.0（`fcitx5-sekka/CMakeLists.txt:2`、`GITHUB_ACTION_BUILD_SEKKA_VERSION=0.14.0`、`flake.nix` は `github:YuSabo90002/libsekka/v0.14.0`、`flake.lock` は無い）。windows-sekka は Cargo workspace 0.1.0（`windows-sekka/Cargo.toml` の `[workspace.package]`、GPL-3.0-or-later、`windows = "=0.62.2"`）で、メンバーは config・imm-probe・protocol・server・settings・testsupport・tip・tsf-testhost。インストーラは Inno Setup 6.5.4（`windows-sekka/installer/sekka.iss`、ルート CI で choco で固定）。ツールは Python 3（`tools/bump_version.py`・`tools/commitlint.py`・`tools/mirror.sh`（bash）・`tools/tests/` の pytest）。
- **Entry points**: 辞書サーバ `sekka-server.exe`（`windows-sekka/server`）、TIP `sekka_tip.dll`（`windows-sekka/tip`、x64 と x86）、設定 `sekka-settings.exe`（x64、`settings.rc` を embed-resource で埋める）、診断 `sekka-imm-probe.exe`、TSF のテスト用ホスト `sekka-tsf-testhost.exe`、AppContainer のプローブ `sekka-pipe-probe.exe`。setup.exe は `ISCC.exe /DAppVersion=<windows-sekka の版>` で `sekka-<版>-setup.exe`（`sekka.iss:50`）。公開の道具は `tools/mirror.sh <prefix> [--messages <dir>] [--push]` と `tools/bump_version.py {libsekka,fcitx5-sekka}`。
- **Architecture**: libsekka（判断）→ windows-sekka の辞書サーバが rlib でリンクし `sekka::capi::sekka_*` だけを呼ぶ → TIP は名前付きパイプ（`sekka-protocol`）でサーバとつながる薄いクライアント。windows-sekka の各 crate は `sekka` を `git = "https://github.com/YuSabo90002/libsekka", tag = "v0.13.0"` で依存し（server・config・settings・tip(dev)・tsf-testhost）、モノレポではルートの `.cargo/config.toml` の `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` で手元の libsekka に差し替える。公開は `pub/<prefix>` ブランチへの commit ごとの再生（英語メッセージ）と `mirror/<prefix>` タグで、各公開リポジトリの `.github/workflows/{ci,nix,release}.yml` が `v*` タグでリリースを作る。
- **Conventions**: モノレポのコミットは日本語の Conventional Commits と GSD Path の件名（`T###:`・`build:`・`plan:`・`ship:`・`integrate:`）で `tools/commitlint.py` が判定。公開サブツリーのコメントは英語、windows-sekka の Rust ファイル・シェルに SPDX ヘッダ（例 `installer/master-dict.sh:2-4`）。版上げは道具（`bump_version.py`）で書き換えだけを行い、コミット・タグ・push はしない。tools のテストは日本語の関数名の pytest で、一時リポジトリを組んで検査する（`tools/tests/test_mirror.py`）。ルート CI の Windows ジョブは `--locked` でビルドする。
- **Maturity**: windows-sekka は M023〜M027 で機能（TSF の TIP・サーバ・候補ウィンドウ・単語登録・x86・設定・SandS・インストーラ・マスター辞書）がそろい、ルート CI の `windows-sekka`・`windows-sekka-tsf`・`master-dict`・`libsekka-windows` ジョブで fmt・clippy・build・test と setup.exe の生成（artifact）まで回る。公開まわり（windows-sekka の公開ミラー、公開側 workflow、README、`.gitignore`、bump の枝）は一つも無い。tools のテスト 239 件は緑。
- **Recent activity**: 2026-11 以降の変更ファイルは `.project` 1405・`windows-sekka` 229・`libsekka` 106・`fcitx5-sekka` 106・`e2e` 44・`tools` 29・`.github` 24。直近 40 コミットは M026（設定・SandS）と M027（インストーラ・辞書、2026-12-12 ship、PR #33 → 79c54f9）。libsekka と fcitx5-sekka の 0.14.0 への版上げは M027 の前の T008（6c87ade、「タグ v0.13.0 は据え置き」）で、公開はまだ。

## Finding: 公開 libsekka v0.13.0 には windows-sekka が呼ぶ C ABI の関数が無く、今の git 依存のままでは公開ミラーが単独でビルドできない

- **Claim**: windows-sekka は `tag = "v0.13.0"` に依存するが、公開 libsekka の `v0.13.0`（`mirror/libsekka` = 95da0ed、M022 の取り込み）の `capi.rs` は 33 関数で、HEAD は 51 関数。足された 18 関数のうち 15（`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`・`sekka_key_from_string`・`sekka_context_set_trigger_keys`・`sekka_context_set_sands`・`sekka_context_set_release_forward_as_text`・ページとラベルの関数など）を windows-sekka の `.rs` が使う。公開 libsekka の最新タグは `v0.13.0`。
- **Source**: `windows-sekka/server/Cargo.toml:18`・`config/Cargo.toml:14`・`settings/Cargo.toml:20`・`tip/Cargo.toml:36`・`tsf-testhost/Cargo.toml:16`。`git show mirror/libsekka:libsekka/src/capi.rs` と HEAD の比較、`grep -rl <関数名> windows-sekka`、`git ls-remote --tags` の結果。
- **Confidence**: high
- **Why it matters here**: 成功基準 3・4 の前提。libsekka の新しい版（0.14.0 以上）の公開とタグが先に要り、`windows-sekka/*/Cargo.toml` の5か所の `tag` をその版に書き換える必要がある（roadmap の「版のずれ」の危険が現に起きている状態）。

## Finding: windows-sekka/Cargo.lock の `sekka` の項は `[patch]` の path を指しており、単独の `--locked` ビルドでは lock の作り直しが要る

- **Claim**: `windows-sekka/Cargo.lock:268-278` の `name = "sekka"`・`version = "0.14.0"` の項に `source` の行が無い（path の依存として記録されている）。公開ミラーでは `[patch]` が無いので、この lock のままでは git 依存の `source = "git+https://github.com/YuSabo90002/libsekka?tag=...#<sha>"` と合わず、`--locked` は lock の更新を求めて失敗する見込み。
- **Source**: `windows-sekka/Cargo.lock:268-278`、`.cargo/config.toml`（ルート、公開に出ない）、ルート CI の Windows ジョブの `--locked`（`.github/workflows/ci.yml:250-271`）。
- **Confidence**: medium（lock の差は静的に確かめた。実際の `cargo build --locked` の失敗は走らせていない）
- **Why it matters here**: 公開側の ci・release を `--locked` で書くなら、モノレポの lock（patch 付き）と公開ミラーの lock（git の source 付き）を一つのファイルで両立できない。lock をどう扱うか（公開側で `--locked` を外す、公開用の lock を作る、patch を使わない形に変える）を plan で決める必要がある。`bump_version.py libsekka` は今この lock の `sekka` の版だけを書き換えている（`tools/bump_version.py:10-13,162`）。

## Finding: libsekka と fcitx5-sekka は 0.14.0 に上げ済みだが未公開で、libsekka のマイナー版を出すと fcitx5-sekka も出す規則に当たる

- **Claim**: `libsekka/Cargo.toml` は 0.14.0、`fcitx5-sekka/CMakeLists.txt:28` は `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.14.0`、`fcitx5-sekka/flake.nix:7` は `v0.14.0`、`fcitx5-sekka/flake.lock` は無い。公開タグは両方 `v0.13.0`。`mirror/libsekka..HEAD` に libsekka のコミット 8、`mirror/fcitx5-sekka..HEAD` に fcitx5-sekka のコミット 2。PUBLISHING.md「版の運用」は、libsekka のマイナー版を上げると SONAME が変わり fcitx5-sekka も新しい版で出す（両方を出す）と定める。
- **Source**: 上記ファイル行、`git log 6c87ade`（T008: 「タグ v0.13.0 は据え置き」）、PUBLISHING.md の「版の運用」「公開の順序とタグ」。
- **Confidence**: high
- **Why it matters here**: ROADMAP の M028 は「fcitx5-sekka の公開ミラーとリリースの更新」を Scope: out とするが、libsekka 0.14.0（以上）を出すと PUBLISHING.md の規則では fcitx5-sekka の公開と `flake.lock` の PR（手順 2 と 3 の間）が必要になる。M028 の中で行うか、別の流れで行うかの切り分けが要る。また M028 の終わりに libsekka をさらに上げるのか（0.14.0 のまま出すのか 0.15.0 にするのか）も決まっていない。

## Finding: 公開の道具は2つのサブツリーに固定されており、windows-sekka の枝が一つも無い

- **Claim**: `tools/mirror.sh` の case は `libsekka` と `fcitx5-sekka` だけ（他は `unknown prefix`）。ローカルの `pub/*` ブランチは `pub/libsekka`・`pub/fcitx5-sekka`、`mirror/*` タグも2つだけで、`windows-sekka-public` リモートも無い。`tools/bump_version.py` のサブコマンドは `{libsekka,fcitx5-sekka}` だけ。`tools/tests/test_public_workflows.py:25` と `test_readme_install.py:37` の `SUBTREES` は Linux の2つ。`test_mirror.py` に prefix ごとの検査は無い（一時リポジトリでの再生の検査だけ）。PUBLISHING.md の表と手順も2サブツリーだけ。
- **Source**: `tools/mirror.sh`（case 文）、`tools/bump_version.py:237-256`、`git branch --list 'pub/*'`、`git tag -l`、`git remote -v`、`tools/tests/*`、`PUBLISHING.md`。
- **Confidence**: high
- **Why it matters here**: SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」の (1)〜(5) はすべて新規の書き足し。`mirror.sh` は `pub/<prefix>` と `mirror/<prefix>` が既にあることを前提にしており（`git rev-parse "pub/$prefix"`）、初回公開（`git commit-tree HEAD:windows-sekka` の英語 initial commit、ブランチとタグの作成）はスクリプトの外の手作業になる。

## Finding: windows-sekka には README・`.github/`・`.gitignore` が無い

- **Claim**: `windows-sekka/` の直下にあるのは `.cargo/config.toml`（crt-static だけ）・`Cargo.lock`・`Cargo.toml`・`DICTIONARY`・`LICENSE`（GPL-3.0 本文）・`clippy.toml`・`rustfmt.toml`・`config`・`docs`・`imm-probe`・`installer`・`protocol`・`server`・`settings`・`testsupport`・`tip`・`tsf-testhost`。`README.md`・`README.en.md`・`.github/`・`.gitignore` は無い。libsekka と fcitx5-sekka はどちらも `.github/`（ci・nix・release と `release-notes.md`）と `.gitignore` を持つ。
- **Source**: `ls -a windows-sekka`、`ls -a libsekka fcitx5-sekka`。
- **Confidence**: high
- **Why it matters here**: README（日英）・公開側の ci と release・`release-notes.md` 相当・`.gitignore`（`target/` が公開ミラーで無視されない）を新しく作る必要がある。LICENSE と DICTIONARY（辞書の GPL-2.0-or-later の告知）は既にあり、README のライセンス節はそれを指せる。

## Finding: setup.exe の生成と辞書の生成はルート CI にあり、公開側の release に移す材料がそろっている

- **Claim**: ルート CI の `master-dict` ジョブ（ubuntu）が `libsekka` の `sekka-dict-tool` を build して `windows-sekka/installer/master-dict.sh` で `master-dict.db` を作り artifact `sekka-master-dict` に出し、`windows-sekka` ジョブ（windows-latest、`needs: master-dict`、`INNO_SETUP_VERSION: 6.5.4`）が x64・x86 の release ビルドの後に Inno Setup を choco で入れ版を確かめて `sekka-<版>-setup.exe` を作り artifact `windows-sekka-setup` に出す。`master-dict.sh` は SKK-JISYO.L のコミットと SHA256 を自前で固定している（`master-dict.sh:26-27`）。
- **Source**: `.github/workflows/ci.yml:150-184`（master-dict）、`:209-399`（windows-sekka）、`windows-sekka/installer/master-dict.sh`、`sekka.iss:13-50`。
- **Confidence**: high
- **Why it matters here**: 公開側 release.yml はこれを公開タグの libsekka の `sekka-dict-tool`（ubuntu）＋ windows-latest のビルドと ISCC に組み替える形になる。`master-dict.sh:20-22` のコメントは「pins は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じで、モノレポの tools/tests が確かめる」と公開ミラーに無いものを指す（動作には影響しない）。

## Finding: 署名の仕組みはまだ何も無い

- **Claim**: `sekka.iss` に `SignTool` の設定は無く、ルート CI にも署名の段は無い（`sign` の出現は「サインイン」のコメントだけ）。SignPath・証明書の secret・設定ファイルは見当たらない。
- **Source**: `grep -n "sign\|署名" windows-sekka/installer/sekka.iss .github/workflows/ci.yml`。
- **Confidence**: high
- **Why it matters here**: SYNTHESIS の決定どおり最初の公開リリースは未署名で出す前提と矛盾しない。README（日英）に SmartScreen の回避と Smart App Control の注意を書くのが成功基準 1 の範囲になる。

## Finding: windows-sekka の docs はモノレポの CI と milestone の記録に結び付いた日本語の手順書で、そのまま公開ミラーに出る

- **Claim**: `windows-sekka/docs/manual-check.md`（1037 行）はルート CI の `windows-sekka (Rust, Windows)` ジョブの run と artifact（`windows-sekka-setup`・`windows-sekka-x86`・`sekka-master-dict`）から取る手順と、M023〜M027 の確認の表・記録欄（CI の run 番号を含む）を持つ。`docs/settings.md`（197 行）も日本語。コードのテストの期待値は fcitx5-sekka の README をコメントで引くが、テストの表は windows-sekka 内に写してあり、サブツリーの外のファイルを読む箇所は無い。
- **Source**: `windows-sekka/docs/manual-check.md:45-75,454,538-547`、`grep -rn 'fcitx5-sekka\|\.\./\.\.' windows-sekka`（コメントだけ）。
- **Confidence**: high
- **Why it matters here**: 単独ビルドの面では外部参照は無い。ただ公開ミラーの読者には、モノレポのジョブ名・artifact・milestone ID が出る。手順書をそのまま出すか、公開向けに分けるかは define で決める事柄。

## Finding: tools のテストは緑で、Windows のインストーラと辞書の検査は既に tools/tests にある

- **Claim**: `tools/tests` は 239 件すべて通る。`test_windows_installer.py`（523 行）・`test_windows_dictionary.py`（215 行）が windows-sekka のインストーラと辞書の固定を検査し、`test_public_workflows.py:317-357` はルート CI のジョブの集合（`master-dict`・`libsekka-windows`・`windows-sekka`・`windows-sekka-tsf` を含む）と動的 CRT の検査を縛る。
- **Source**: `python3 -m pytest tools/tests -q`（sidecar）→ 239 passed。
- **Confidence**: high
- **Why it matters here**: windows-sekka の公開側 workflow と README の検査は、SYNTHESIS どおり Linux の `SUBTREES` に混ぜずに別の検査として足す土台がある。ルート CI のジョブ集合を縛る検査があるので、ルート CI を変えるとそのテストも直す必要がある。

## Apparent intent

- 公開の流れを3つ目のサブツリーに広げ、公開 libsekka の新しい版タグ → windows-sekka の git 依存のタグの書き換え → 公開ミラーの初回公開 → 公開側の release で setup.exe を出す、という順に進めようとしている — ROADMAP M028、SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」「libsekka への依存の張り方」、`.cargo/config.toml` のコメント（推定）
- libsekka 0.14.0 は M028 で公開する版として据え置かれている — T008 の件名「タグ v0.13.0 は据え置き」と未公開の 0.14.0（推定）

## Open questions for define

- windows-sekka の初版の版番号（今の `Cargo.toml` は 0.1.0）。SYNTHESIS で「公開の milestone の define で作者に確かめる」とされている。
- 公開する libsekka の版は既に上げてある 0.14.0 のままか、M028 の終わりにさらに上げるか。windows-sekka の5か所の `tag = "v0.13.0"` をどの版にするか。
- libsekka のマイナー版を出すと PUBLISHING.md の規則で fcitx5-sekka（0.14.0、`flake.lock` の作り直しの PR を含む）も出すことになる。ROADMAP の Scope: out「fcitx5-sekka の公開ミラーとリリースの更新」との関係をどう扱うか（M028 の walkthrough に含めるか、別の流れで先に済ませるか）。
- `windows-sekka/Cargo.lock` は patch の path を記録しており、公開ミラーの `--locked` と両立しない。公開側の lock の扱い（`--locked` を使わない、公開用に lock を作り直す、など）をどう決めるか。
- `windows-sekka/docs/manual-check.md`（モノレポの CI の artifact・milestone の記録を含む日本語の手順書）と `docs/settings.md` を公開ミラーにそのまま出してよいか。
- 公開リポジトリ `YuSabo90002/windows-sekka` の作成・`windows-sekka-public` リモートの追加・英語の initial commit・公開側 Actions の設定（secret の要否）を、どの時点で作者が行うか。

## Blocked areas

- 公開タグでの単独ビルドの実行 — Windows のターゲットと libsekka の git の取得が要るため Linux の sidecar では cargo を走らせず、静的な根拠（C ABI の差・lock の項）で判断した。
- `.project/archive/` — brief の除外の対象で、grep もガードに止められた。過去の milestone の task Log（M023 wave 1 の「単独ビルド」の spike の結果）は読んでいない。
