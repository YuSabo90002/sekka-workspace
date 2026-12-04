# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-04（Audited HEAD 367335dfd1f3f58070536f82555a7f0838bb41df、検証用サイドカーで実施）
Checks run:
- `cd libsekka && cargo test --locked --lib dictionary::user_dict` → 36 passed、0 failed、1 ignored（`open_scan_time_is_recorded_for_1k_10k_100k_keys`）
- 同じテストバイナリ（`target/debug/build/sekka/b7622779a23269cd/out/sekka-b7622779a23269cd`）を `taskset -c 0,1 … dictionary::user_dict --test-threads=4 -q` で 200 回 → 1 回失敗（`a_non_migrating_handle_refuses_to_record_and_leaves_legacy_rows_intact`、`src/dictionary/user_dict.rs:1258:35` で `could not acquire lock on "/tmp/.tmph4aTYj/test_user_dict/db": … WouldBlock`）
- 同じバイナリを `taskset -c 0 … --test-threads=8 -q` で 300 回 → 1 回失敗（`open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration`、同じく `user_dict.rs:1258:35`）
- `gh api repos/YuSabo90002/libsekka/releases/tags/v0.12.0 --jq '.assets[]|{name,label,updated_at}'` → deb の `name` は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`、`label` は `libsekka_0.12.0-1~ubuntu26.04_amd64.deb`、SHA256SUMS の updated_at は 23:44:13Z（他の添付は 23:38）
- `gh release download v0.12.0 --repo YuSabo90002/libsekka --pattern SHA256SUMS --output -` → 現在の SHA256SUMS は `.` の名前（`libsekka_0.12.0-1.ubuntu26.04_amd64.deb`）を載せている
- `gh api repos/YuSabo90002/libsekka/actions/runs/<id>` → v0.12.0 タグの Nix（47228898954）と master の Nix（47228889203）はどちらも `run_attempt: 2` で success、Release（47228899016）は attempt 1
- `gh api repos/YuSabo90002/libsekka/contents/flake.nix?ref=v0.12.0` → 存在する。`gh api repos/YuSabo90002/fcitx5-sekka/releases/tags/v0.12.0` → 404、`…/fcitx5-sekka/contents/flake.lock?ref=v0.12.0` → 404（公開 fcitx5-sekka に v0.12.0 タグはまだ無い）
- ソース `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sled-0.34.7/src/{config.rs,db.rs,flusher.rs,pagecache/iobuf.rs}` を読んだ（ロックの取得・解放の経路）

## Map

- **Stack**: Rust（libsekka、`libsekka/Cargo.toml` の version `0.12.0`、sled `0.34.7`（`Cargo.lock:735`）、serde、tempfile は dev）、ツールチェーンは Rust 1.100.1（`rust-toolchain.toml`、`libsekka/flake.nix` の fenix `channel = "1.100.1"`）。C++ の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt`、`project(fcitx5-sekka VERSION …)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=`）。E2E は pytest（`e2e/`）、`tools/tests` も pytest＋PyYAML。Nix flake は3つ: ルート（dev shell、nixpkgs-unstable、`flake.lock` あり）、`libsekka/flake.nix`（nixos-26.11＋fenix、`libsekka/flake.lock` あり）、`fcitx5-sekka/flake.nix`（入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.12.0"`、`nixpkgs.follows = "libsekka/nixpkgs"`、**`flake.lock` は無い**）。配布パッケージは nFPM 2.49.0（両サブツリーの `packaging/build-packages.sh`・`packaging/nfpm.yaml`）。
- **Entry points**: C ABI `libsekka/src/capi.rs`（`sekka_user_dict_new` は `capi.rs:1518`、中で `UserDict::open` を呼ぶ `capi.rs:1531`）、CLI `libsekka/bin/sekka-dict-tool.rs`（dump は `UserDict::open_with(path, false)`、`sekka-dict-tool.rs:80`）、アドオン `fcitx5-sekka/src/sekka.cpp`（`openDictionaries()` `sekka.cpp:695`、`closeDictionaries()` `sekka.cpp:840`）。公開 CI は各サブツリーの `.github/workflows/{ci,nix,release}.yml`、モノレポ CI は `.github/workflows/ci.yml`（`nix` ジョブで `nix build ./libsekka`、`fcitx5-sekka` は `--override-input libsekka ./libsekka --no-write-lock-file`）。
- **Architecture**: libsekka が状態機械・ローマ字・候補・辞書（`src/dictionary/{immutable_dict,user_dict,dict_format}.rs`）を持ち、C ABI で fcitx5-sekka に渡す。ユーザー辞書は sled の DB 1つを `UserDict` が `sled::Db` として保持する（`user_dict.rs:133-152`）。fcitx5-sekka は辞書ハンドルを開いて各 InputContext に `sekka_context_set_dictionaries` で配る。設定の再読み込み（`sekka.cpp:615-630`）は全コンテキストから辞書を外し、`closeDictionaries()` → `openDictionaries()` で同じパスを即座に開き直す。リリースは v タグで `release.yml` がコンテナ（ubuntu:26.04、fedora:44/45）で `packaging/build-packages.sh` を走らせ、`softprops/action-gh-release@v3` で添付する。
- **Conventions**: 公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・コミットは日本語（CLAUDE.md）。Rust のテスト名は英文の snake_case（例 `opening_skips_an_unparseable_value_when_rebuilding_the_sequence`）、各テストは `tempfile::tempdir()` に `test_user_dict` を作る。`tools/tests` は日本語のテスト名で文書・workflow を静的に検査する（例 `tools/tests/test_readme_install.py:154` が `-1~ubuntu26.04_amd64.deb` の文字列を固定）。コミットは Conventional Commits＋GSD Path の `T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`）。README の日英は同内容（憲章）。
- **Maturity**: libsekka の単体テストは 568 件前後（lib のフィルタで 532 filtered out＋36）、`capi.rs` に C ABI テスト、fcitx5-sekka に GoogleTest、`e2e/` に隔離 fcitx5 の E2E が 40 ファイル前後。配布は Nix（Cachix `sekka`）と GitHub Release の .deb/.rpm の2系統が M016 で入り、公開 libsekka v0.12.0 は Release 済み。公開 fcitx5-sekka は v0.12.0 未公開、`fcitx5-sekka/flake.lock` は未作成。
- **Recent activity**: 直近は M015〜M017（0.11.0・0.12.0 の版上げ、M016 の release-binaries: flake・nix.yml・release.yml・packaging・README のインストール節）。最近の変更は `libsekka/src`、`fcitx5-sekka/README*`、`tools/tests` に集中（`git log --since=2026-11-20 --name-only`）。HEAD は M017 の PR #17 のマージ。

## Finding: sled のユーザー辞書を drop 直後に同じパスで開き直すテストは、ロック競合で断続的に落ちる（ローカルでも再現）

- **Claim**: `UserDict`（または生の `sled::Db`）を drop した直後に同じパスで `sled::open` するテストは、まれに `could not acquire lock on ".../test_user_dict/db": … WouldBlock` で落ちる。CPU を絞ればローカルでも再現する（2コア 200 回で 1 回、1コア 300 回で 1 回）。落ちたのはどちらも `raw_snapshot` の `sled::open`（`user_dict.rs:1258`）。
- **Source**: Checks run の taskset ループ。`libsekka/src/dictionary/user_dict.rs:1243-1265`（`write_v13_dictionary` と `raw_snapshot`）。
- **Confidence**: high
- **Why it matters here**: 「ローカルでは一度も落ちない」は負荷の差であって原因の否定にはならない。修正の検証は、ユーザーが挙げた2件だけでなく同じ型のテスト全部に対し、CPU を絞った反復で行う必要がある。

## Finding: 開き直しを含むテストは user_dict.rs に 11 件、ほかに sekka-dict-tool と capi にもある

- **Claim**: 同じパスを drop 後に開き直すテストは次のとおり。`libsekka/src/dictionary/user_dict.rs`: `opening_a_dictionary_with_existing_keys_populates_the_index`（650）、`open_bulk_builds_the_symspell_index_from_existing_keys`（703）、`the_last_selected_sequence_continues_after_a_reopen`（899）、`opening_skips_an_unparseable_value_when_rebuilding_the_sequence`（930）、`open_migrates_a_v13_dictionary_once_preserving_each_readings_order`（1182）、`opening_a_migrated_dictionary_again_changes_nothing`（1280、drop→snapshot を3回）、`open_writes_nothing_to_a_dictionary_without_legacy_entries`（1301）、`open_leaves_an_unparseable_value_untouched_while_migrating_the_rest`（1325）、`open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration`（1363）、`a_non_migrating_handle_refuses_to_record_and_leaves_legacy_rows_intact`（1406）、`open_stacks_legacy_entries_above_the_numbers_already_in_use`（1450）、ignore 付きの `open_scan_time_is_recorded_for_1k_10k_100k_keys`（1495）。補助関数 `write_v13_dictionary`（1246）と `raw_snapshot`（1257）が開閉を隠している。`libsekka/bin/sekka-dict-tool.rs` のテスト `dump_walks_every_entry_without_writing`（848）、`dump_leaves_a_v13_dictionary_byte_for_byte_unchanged`（882、`write_v13_user_dict`→`raw_snapshot`→`open_for_dump`）、`dump_lines_print_last_selected_for_a_migrated_dictionary`（911、`drop(UserDict::open)` 直後に `open_for_dump`）。`libsekka/src/capi.rs` の `set_dictionaries_during_registration_drops_the_inner_steps`（6415 付近）は Arc を手放した直後に `sekka_user_dict_new` が非 NULL であることを assert する（6460-6464）。
- **Source**: `awk` による user_dict.rs の関数ごとの open 呼び出し数集計、`grep -n` で sekka-dict-tool.rs:809-918、capi.rs:6410-6470 を読んだ。
- **Confidence**: high
- **Why it matters here**: 公開 CI で落ちた2件だけ直すと、残りの同型テストが次の回に落ちる。capi のテストは「開き直せること」自体を assert しているので、同じ競合で偽の失敗になりうる。

## Finding: sled 0.34 のファイルロックは Db の drop と同期して外れない

- **Claim**: sled 0.34.7 は DB ファイルを開くと `fs2::try_lock_exclusive`（flock、非ブロッキング）を取り、`testing` feature のときだけ blocking の `lock_exclusive` にする（`config.rs:579-606`）。ロックは `RunningConfig.file: Arc<File>`（`config.rs:787`）の最後の参照が落ちたときに外れる。`Db::drop` は flusher スレッドを join する（`flusher.rs:162-180`）が、iobuf の書き込みは sled の共有スレッドプール（`sled-io-N`）に `iobufs.clone()` を持たせて投げる（`pagecache/iobuf.rs:1182-1183`）ほか、epoch の遅延解放（`pin().defer`、`iobuf.rs:1164`）もあるため、`drop` から戻った時点で `Arc<File>` がまだ別スレッドに残っていることがある。sled にはロック解放を待つ公開 API は無い。
- **Source**: `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sled-0.34.7/src/config.rs:570-606,787`、`db.rs:85-93`、`flusher.rs:26-180`、`pagecache/iobuf.rs:1160-1200`
- **Confidence**: medium（どの参照が残るかは静的に読んだ推論。ロックが flock で非ブロッキングなことは high）
- **Why it matters here**: 修正の方向（再試行で待つ、開き直しを避ける、同じ `Db` を使い回す、別プロセスにする等）の選択に直結する。`Db` を明示的に `flush` しても参照は残りうる。

## Finding: 製品コードも同じパスを閉じた直後に開き直す（設定の再読み込み）

- **Claim**: fcitx5-sekka の設定保存時の再読み込みは、全 InputContext の辞書を外し（`sekka_context_set_dictionaries(…, nullptr, 0)`）、`closeDictionaries()`（`sekka_free_dictionary`）→ `openDictionaries()`（`sekka_user_dict_new` で同じパス）を間を置かずに行う（`fcitx5-sekka/src/sekka.cpp:615-624`、`:815`、`:845-847`）。失敗すると null ハンドルになり、ユーザー辞書の読み込み失敗通知が出て学習が無効になる（`sekka.cpp:816-826`）。libsekka 側に再試行は無い（`grep -rn 'WouldBlock\|retry' libsekka/src` で該当なし）。
- **Source**: 上記の行、`libsekka/src/capi.rs:1518-1540`
- **Confidence**: medium（コードの経路は high。実機でこの競合が起きるかは未検証）
- **Why it matters here**: テストだけの問題として直すか、`UserDict::open` に待ち・再試行を入れて製品の再読み込みも守るかで、変更範囲（capi・C++・E2E）が変わる。define で範囲を決める必要がある。

## Finding: 公開 CI の flaky は Nix の checkPhase と、モノレポ CI の cargo test の両方に効く

- **Claim**: `libsekka/flake.nix` は `rustPlatform.buildRustPackage` で、`doCheck` 等の指定が無く既定の checkPhase（`cargo test`）が走る。公開 libsekka の v0.12.0 タグの Nix と master の Nix はどちらも attempt 2 で成功しており、1回目が落ちている。モノレポの `.github/workflows/ci.yml` も `cargo test --all` と `nix build ./libsekka`、サブツリーだけの `nix build "path:$tree/libsekka"` を走らせる。
- **Source**: `libsekka/flake.nix:43-69`、`gh api …/actions/runs/47228898954`・`47228889203`（run_attempt 2）、`.github/workflows/ci.yml:29,126,135`
- **Confidence**: high
- **Why it matters here**: flaky を直さないと、タグ push のたびに Nix/Cachix の push が手動の再実行を要する。`doCheck = false` で逃げる案は品質ゲートを外すことになり、憲章の「不安定なテストは隔離し1開発サイクル以内に修正」と関わる。

## Finding: fcitx5-sekka/flake.lock は未作成で、検査も CI も「無くても通る」形になっている

- **Claim**: `fcitx5-sekka/flake.lock` はリポジトリに無い。`fcitx5-sekka/bin/check_libsekka_tag.sh:28-38` は lock が「あれば」`nodes.<root.inputs.libsekka>.original.ref` を `v`＋版と照らす。公開 `nix.yml` は lock 無しで `nix build .#default` するので毎回その場で lock を解決する。モノレポ CI は `--override-input libsekka ./libsekka --no-write-lock-file` で lock を使わない。手順は `PUBLISHING.md:94-112`（公開の2と3の間に `nix flake lock ./fcitx5-sekka` → `check_libsekka_tag.sh` → `git add fcitx5-sekka/flake.lock` → `build:` コミット、英語メッセージを `--messages` に用意）。`tools/tests/test_fcitx5_sekka_flake.py` の tmp コピー（`_COPIED`）は flake.lock を写さず、実ツリーの検査（lock があれば読む）だけが新しい lock に触れる。公開 libsekka v0.12.0 には flake.nix があり、公開 fcitx5-sekka の v0.12.0 タグはまだ無い。
- **Source**: `ls fcitx5-sekka`、`fcitx5-sekka/bin/check_libsekka_tag.sh`、`fcitx5-sekka/.github/workflows/nix.yml`、`.github/workflows/ci.yml:127-138`、`PUBLISHING.md:94-112,151-156`、`gh api` の結果（Checks run）
- **Confidence**: high
- **Why it matters here**: lock は `nixpkgs.follows = "libsekka/nixpkgs"` なので、libsekka v0.12.0 の flake.lock が固定した nixos-26.11 と fenix がそのまま入る（fcitx5-sekka 独自の nixpkgs ノードは増えない想定）。lock の作成はネットワーク（GitHub）を要し、ローカルで `nix flake lock` を走らせるタスクになる。

## Finding: deb のファイル名の `~` は Debian の版（release 欄）そのものから来る

- **Claim**: deb の名前は nFPM が `--target "$out_dir/"`（ディレクトリ指定）から既定の規則 `<name>_<version>-<release>_<arch>.deb` で付ける。release は `build-packages.sh` が `release="1~ubuntu${VERSION_ID}"` と決め（`libsekka/packaging/build-packages.sh:59`、`fcitx5-sekka/packaging/build-packages.sh:73`）、`nfpm.yaml` の `release: ${SEKKA_RELEASE}` に渡る。存在確認の期待名も同じ式（`libsekka/…/build-packages.sh:145-153`、`fcitx5-sekka/…/build-packages.sh:197-200`）。`release.yml` は名前を作らず `dist/*.deb` を添付し、`sha256sum -- *.deb *.rpm > SHA256SUMS` はローカルの `~` 付きの名前を書く（両 `release.yml:71-75`／`84-88`）。GitHub は添付名の `~` を `.` に変え、元の名前は `label` に残る（v0.12.0 で確認）。
- **Source**: 上記の行、`gh api …/releases/tags/v0.12.0`
- **Confidence**: high
- **Why it matters here**: 直し方は2通りあり意味が違う。(a) release 自体を `~` 無し（例 `1ubuntu26.04` や `1.ubuntu26.04`）にすると、パッケージの Version も変わる（dpkg の比較で `~` は「より前」に並ぶ。Ubuntu 公式の `1` より下に並ぶ性質が消える）。(b) Version は `1~ubuntu26.04` のまま、nFPM の `--target` にファイル名を渡して `~` の無い名前で出す。どちらを選ぶかは define の判断事項。

## Finding: deb の名前を書いている場所の一覧

- **Claim**: `~` 付きの deb 名は次に現れる。コード: `libsekka/packaging/build-packages.sh:14,59,146`、`fcitx5-sekka/packaging/build-packages.sh:21,73,198`、`libsekka/packaging/nfpm.yaml:10`（コメント）、`fcitx5-sekka/packaging/nfpm.yaml:11`（コメント）、`.github/ci/packages.sh:164-165`（期待名。133 行は `libsekka_*.deb` のグロブ）。文書: `libsekka/.github/release-notes.md:9,16`、`fcitx5-sekka/.github/release-notes.md:9,16`、`libsekka/README.md:119,134`、`libsekka/README.en.md:132,147`、`fcitx5-sekka/README.md:282,299`、`fcitx5-sekka/README.en.md:324,342`。テスト: `tools/tests/test_readme_install.py:154`（fcitx5-sekka の README 日英のコードブロックに `sudo apt install ./libsekka_<>-1~ubuntu26.04_amd64.deb ./fcitx5-sekka_<>-1~ubuntu26.04_amd64.deb` を要求）。`tools/tests/test_public_workflows.py:240-256` は `dist/*.deb` のグロブだけを見る。`PUBLISHING.md:128` は「.deb・.rpm」とだけ書き名前は無い。
- **Source**: `grep -rIn '~ubuntu\|ubuntu26\.04_amd64\|_amd64\.deb\|\.deb'`（.git・specs・.planning・.project・.claude・.gsd-path を除外）
- **Confidence**: high
- **Why it matters here**: 名前を変えると、README 日英の同内容（憲章）と `test_readme_install.py:154` の期待文字列を同時に直さないと tools-tests が落ちる。rpm の名前（`-1.fc44.x86_64.rpm`）には `~` が無く影響しない。

## Finding: 公開済み v0.12.0 の SHA256SUMS は手で直された形跡がある

- **Claim**: 現在の公開 libsekka v0.12.0 の SHA256SUMS は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` と `.` の名前を載せており、SHA256SUMS の添付の updated_at（23:44:13Z）は他の添付（23:38）より後。Release workflow は attempt 1 のみ。workflow が書く SHA256SUMS は `~` の名前になるはずなので、後から差し替えられたと読める（推論）。
- **Source**: `gh release download … --pattern SHA256SUMS --output -`、`gh api …/releases/tags/v0.12.0`、`gh api …/actions/runs/47228899016`
- **Confidence**: medium（差し替えた主体は推論）
- **Why it matters here**: ユーザーの説明（SHA256SUMS は `~`）と現物が食い違う。v0.12.0 の公開済み Release を今回直すのか（公開タグは付け替えない方針、`PUBLISHING.md`）、次の版から直すのかを define で確かめる。

## Finding: release.yml の再実行で同名添付を置き換える前提が `~` で崩れる可能性

- **Claim**: `release.yml` のコメントと `tools/tests/test_public_workflows.py:251` は「同名の添付は置き換えられる（overwrite_files）」ことを前提にしているが、ローカル名（`~`）と GitHub 上の名前（`.`）が違うため、再実行時に同名一致で置き換わるかは名前の正規化に依存する。
- **Source**: `libsekka/.github/workflows/release.yml:76-87`、GitHub 上の asset `name`/`label` の差（Checks run）
- **Confidence**: low（softprops/action-gh-release@v3 の照合方法は未確認）
- **Why it matters here**: `~` を名前から無くせばこの懸念も消える。research で確かめる価値は低いが、受け入れ基準に「再実行で添付が重複しない」が残っているなら関係する。

## Apparent intent

- 公開2リポジトリを「タグを押せば Nix（Cachix）と .deb/.rpm が揃い、README どおりに入る」状態に仕上げようとしている — M016（release-binaries）と M017（0.12.0）の成果物、`PUBLISHING.md` の手順、`tools/tests/test_readme_install.py`・`test_public_workflows.py` の静的検査より（推論）。
- M018 はその初回リリースで露見した3つの綻び（fcitx5-sekka の lock 未作成、公開 CI の flaky、Release の添付名）を塞ぐ保守の milestone — ユーザーの指示と上記の証拠より（推論）。

## Open questions for define

- flaky の修正範囲: テストだけ（drop 後の開き直しを待つ・避ける）か、`UserDict::open`（`sekka_user_dict_new`）にロック待ちの再試行を入れて fcitx5-sekka の設定再読み込み（`sekka.cpp:615-624`）も守るか。
- deb の名前: Version は `1~ubuntu26.04` のままファイル名だけ `~` を外すか、release 自体を `~` 無しに変えるか（dpkg の版の並びが変わる）。外した後の名前の形（`1.ubuntu26.04` か `1ubuntu26.04` か等）。
- 公開済み libsekka v0.12.0 の Release（SHA256SUMS は既に `.` の名前、release-notes 本文は `~`）をどう扱うか。次の版で直すのか、版上げ（0.12.1 等）を M018 に含めるのか。
- `fcitx5-sekka/flake.lock` の作成と、公開 fcitx5-sekka v0.12.0 の公開（PUBLISHING の 3・4）の順序。lock は M018 のブランチで作り、公開は ship 後の手作業でよいか。
- 修正の検証で flaky の再現を何で示すか（CPU を絞った反復回数など）。

## Blocked areas

- 公開 CI の失敗した attempt 1 のログ本体は読んでいない（ユーザーの報告と run_attempt のみ）。
- `nix flake lock ./fcitx5-sekka` と `nix build` は実行していない（lock の作成は禁止、ネットワークを伴う）。
- `.github/ci/packages.sh`（podman でのパッケージ作成）と `e2e/` は実行していない（コンテナ・隔離 fcitx5 を要し、本調査の結論に不要）。
- softprops/action-gh-release@v3 の添付名の照合方法は未確認。
