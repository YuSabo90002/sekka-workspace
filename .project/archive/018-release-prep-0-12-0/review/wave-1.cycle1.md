# Review — wave 1, cycle 1

Reviewed HEAD: d2598ef262424f3bb4e96db46e445ef8b6e7caf2
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の方式: immutable patch（sidecar は Reviewed HEAD `d2598ef` の combined checkout。報告の書き込みだけ）。同一性の確認:
- T002: landing `9098a99` の親 = `476d10e`（task の base）。T002 の宣言ファイル11件の blob は `9098a99` と `d2598ef` で同一（`git diff --quiet 9098a99 d2598ef -- <files>` が 0）。
- T001: landing `d2598ef` の親は `28961d9`（T002 の land と ledger の後）で base `476d10e` と異なるが、T001 の宣言ファイル3件の blob は `476d10e` と `28961d9` で同一（`git diff --quiet 476d10e 28961d9 -- <files>` が 0）なので、`git diff 28961d9 d2598ef` は base＋T001 の patch と同じ。sidecar HEAD = landing なので (b) も成り立つ。
- Verify の証拠は orchestrator の隔離の再実行（`.git/gsd-path/dispatch/gsd-path-M018/T001/manual-2026-12-04T004705+0000/verify.json`・`.../T002/manual-2026-12-04T002659+0000/verify.json`、どちらも `exit_code: 0`、`regressions: []`、base `476d10e`）。コマンドは再実行していない。

## T001 — ユーザー辞書を開くときに sled のロックが外れるのを上限つきで待ち、開き直すテストの断続的な失敗を直す: pass

- ✅ T001/AC1 — `libsekka/src/dictionary/user_dict.rs:178-195` `open_sled_waiting_for_lock` は `is_lock_contention` が真のときだけ再試行し（5ms から倍々、最大 50ms）、経過が `LOCK_WAIT_LIMIT`（`:157`、1 秒）以上なら最後のエラーを返す。sleep は `interval.min(LOCK_WAIT_LIMIT - elapsed)` で上限を越えない。ほかのエラーは `Err(err) => return Err(err)` で即返し、1回目で開ければ待たない。`:261` `open_with` がこれを呼ぶ（`open` は `open_with` 経由）。`?` で `DictError::BackendError` に変わるのは従来どおり。`is_lock_contention`（`:205-213`）は `Error::Io` で文言が `could not acquire lock on` で始まり `WouldBlock` を含むときだけ真。回帰テスト `open_waits_for_a_lock_that_another_handle_releases_soon`（1、`:1595`）・`open_gives_up_after_the_wait_limit_when_the_lock_is_kept`（2、上限以上・3 秒未満で BackendError）・`open_returns_a_non_lock_error_without_waiting`（3、上限の半分未満）・`is_lock_contention_recognises_only_a_held_lock`。隔離 Verify の出力で lib `572 passed; 0 failed`、`open_returns_a_non_lock_error_without_waiting ... ok`。テスト1は保持ハンドルが生きている間に `UserDict::open` を始め、`waited >= 150ms` を確かめるので、待ちを外すと1回目の `WouldBlock` で失敗する（diff の構造から明らか。coder の Log にも一時的に戻して `FAILED` の記録）。sled の排他ロックは不変で、テスト1が開いている間の2つ目の生の open がロックの取り合いで失敗することを確かめる（E1・E2・E3、N1・N2）。
- ✅ T001/AC2 — 閉じた直後に開き直す経路はすべて待ちを通る: `user_dict.rs` の `write_v13_dictionary` は `open_with`、`raw_snapshot`（`:1319`）は `open_sled_waiting_for_lock`。`sekka-dict-tool.rs:822-840` のテスト用 `open_raw`（同じ規則: その文言のときだけ、合計 1 秒まで再試行）を `raw_snapshot`・`write_v13_user_dict` が使う。`capi.rs` は `sekka_user_dict_new` → `UserDict::open` を通るので変更なし。`d2598ef` での残りの生の `sled::open` は `user_dict.rs` の新しい回帰テストの保持ハンドル・排他確認と待ち関数の中、`sekka-dict-tool.rs:826`（`open_raw` の中）だけ。隔離 Verify の出力 `repeat runs: user_dict 300, sekka-dict-tool 100, capi 100, failures 0`（`taskset -c 0`）。diff に `#[ignore]`・テストの削除・期待値の緩めは無く、追加の `thread::sleep` は待ちの仕組みの中（`user_dict.rs:189`・`sekka-dict-tool.rs` の `open_raw`）と回帰テスト1の解放スレッドだけ（E4、N3）。
- ✅ T001/AC3 — `libsekka/Cargo.toml`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/src/`・`libsekka/src/capi.rs`・`libsekka/include` は `git diff 476d10e d2598ef` で変更なし。隔離 Verify の版の grep（`version = "0.12.0"`・`project(fcitx5-sekka VERSION 0.12.0 …)`）が通り、同じ実行で tools/tests `147 passed`、cargo build/cinstall/test（lib 572 passed、bin 21、統合 14・3・18・1）・clippy・fmt、ctest `100% tests passed, 0 tests failed out of 120`、E2E `366 passed in 519.96s`（`cd e2e && pytest`、`e2e/conftest.py` の隔離ハーネス）。

Warnings (non-blocking):
- `libsekka/src/capi.rs` は `files` にあるが変更なし（Approach のとおり不要だった）。
- 回帰テスト2は実時間で 1 秒以上かかる（上限を確かめるため。不安定さの原因ではない）。

Contract violations (blocking):
- none（変更は `files` の2つと task ファイルの orchestrator 欄・Log の追記だけ）

## T002 — .deb のファイル名から ~ を外して文書・テストを合わせ、公開 libsekka v0.12.0 で fcitx5-sekka/flake.lock を作る: pass

- ✅ T002/AC1 — 両 `build-packages.sh` の `release="1~ubuntu${VERSION_ID}"` は不変（libsekka `:63`、fcitx5-sekka `:77`）。.deb のときだけ `package="$out_dir/<name>_${version}-${release/\~/.}_amd64.deb"` を nFPM の `--target` に渡す（libsekka `:143-150`、fcitx5-sekka `:195-202`）、.rpm はディレクトリのまま。`.github/ci/packages.sh` は期待名を `…-1.ubuntu26.04_amd64.deb` に替え、`dpkg-query -W -f="\${Version}"` が `<版>-1~ubuntu$VERSION_ID`・rpm が `<版>-1.fc$VERSION_ID` であることを `check` で確かめ（失敗は `rc=1` → コンテナが非0 → `fail` → 最後に `exit 1`）、`~` を含むパッケージ名があれば `fail`。隔離 Verify の出力: packages.sh `all packages built and checked`（exit 0 なので版の check もすべて ok）、一覧 `ubuntu-26.04/libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`ubuntu-26.04/fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fedora-4{4,5}/…-0.12.0-1.fc4{4,5}.x86_64.rpm`（.rpm の名前は従来どおり）（E5、N4）。
- ✅ T002/AC2 — README 4つ・release-notes 2つの差分は .deb の名前の `-1~ubuntu26.04_amd64.deb` → `-1.ubuntu26.04_amd64.deb` だけ（表の行と `sudo apt install` の行、各ファイル2行）。日英で同じ名前。`d2598ef` でこれらと `test_readme_install.py`・`packages.sh` に `-1~ubuntu26.04_amd64.deb` は無い（grep の終了コード 1）。`test_readme_install.py` の期待を新しい名前にし、`test_deb_のファイル名にチルダが無い` を足した。隔離 Verify で tools/tests `153 passed`。両 `nfpm.yaml` は差分なし（`SEKKA_RELEASE` の説明 `"1~ubuntu26.04"` が残る）（E6、N8）。
- ✅ T002/AC3 — `fcitx5-sekka/flake.lock` の `nodes.libsekka.original.ref` = `v0.12.0`、`locked.rev` = `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`（`owner` `YuSabo90002`、`repo` `libsekka`）、root の `nixpkgs` は `["libsekka","nixpkgs"]`。隔離 Verify の連鎖（python の lock 確認 → `./bin/check_libsekka_tag.sh` → `git diff --quiet HEAD -- libsekka/flake.lock` → `nix build ./fcitx5-sekka --no-link` → tools/tests → packages.sh）が exit 0 で、`&&` で繋がるので各段が通った。`libsekka/flake.lock` は `git diff 476d10e d2598ef` でも変更なし（E7）。

Warnings (non-blocking):
- 隔離 Verify は orchestrator のシェルに export されていた `out` を `env -u out` で外して走らせた（Verify の `out="$(…)"` が子の環境に入り E2BIG になるため）。Verify の文面は不変。Verify は `out` が環境に export されている環境では誤って失敗しうる（判定を弱める問題ではない）。
- Verify の出力は packages.sh の末尾 30 行だけなので、Ubuntu の `dpkg-query` の `check ok` 行そのものは記録に無い。合否は packages.sh の終了コード（check の失敗が `exit 1` になる流れ）で判断した。
- `nix build ./fcitx5-sekka` は作業ツリーが dirty（patch を未コミットで当てた状態）の warning 付きで走った。lock と flake は patch のとおり。

Contract violations (blocking):
- none（変更は `files` の11件と task ファイルの orchestrator 欄・Log の追記だけ。`28961d9` の `.project/build/verify-ledger.jsonl` は orchestrator の記録で task の commit ではない）

## Intent coverage

### SC1 — libsekka がユーザー辞書を開くとき（`UserDict::open`・`UserDict::open_with`）、sled がファイルのロックを取れなかったとき（`could not acquire lock` の I/O エラー）に限り、短い間隔で開き直しを繰り返し、合計 1 秒以内にロックが外れれば開くのに成功する。1 秒を過ぎても取れなければ、今と同じ `DictError::BackendError` を返す（待ち続けない）。ほかのエラー（パスが無効・権限が無い・壊れたデータなど）は待たずに今と同じく返す。ロックがすぐ取れるとき（今の普通の起動）は待たない。回帰テストがこの3つ（別のハンドルが少し後にロックを放すと成功する／放さなければ上限の後に BackendError を返し、かかった時間が上限を大きく超えない／ロック以外のエラーは待たずに返る）を確かめ、待つ処理を外すと1つ目が失敗する。: pass
- ✅ T001/AC1 の証拠のとおり。`open_sled_waiting_for_lock`（`user_dict.rs:178-195`）は `is_lock_contention` のときだけ再試行し、合計 `LOCK_WAIT_LIMIT` = 1 秒で最後のエラーを返す（`open_with` の `?` で `DictError::BackendError`）。ほかのエラーは即返し、1回目で開ければ待たない。回帰テスト1〜3と見分けの単体テストが隔離 Verify で通り（lib 572 passed）、テスト1は保持ハンドルが生きた状態で始まり 150ms 以上待ったことを確かめるので、待ちを外すと失敗する。E1: 上限で打ち切り、テスト2が `>= LOCK_WAIT_LIMIT` かつ `< 3s`。E2: テスト3（通常のファイルの下のパス）が上限の半分未満で BackendError、見分けの単体テストが PermissionDenied・別の理由のロック失敗・Unsupported を偽と判定。E3: テスト1が同じプロセス内の別ハンドルの解放で成功し、開いている間の2つ目の生の open が拒まれる。N1: sled の open の仕方は変えておらず、排他ロックはそのまま（テスト1の後半）。N2: 待ちはロックの取り合いだけ・合計 1 秒まで。

### SC2 — 閉じた直後に開き直すテスト（`libsekka/src/dictionary/user_dict.rs` の該当テストと補助 `write_v13_dictionary`・`raw_snapshot`、`libsekka/bin/sekka-dict-tool.rs` の 3 件、`libsekka/src/capi.rs` の `set_dictionaries_during_registration_drops_the_inner_steps`）が、ロックの残りで落ちない。テストの補助が生の `sled::open` を使う所も、SC1 と同じ待ち方を通る。CPU を1つに絞った（`taskset -c 0`）`user_dict` のテストの 300 回の繰り返しと、`sekka-dict-tool` のテスト・capi の該当テストの各 100 回の繰り返しで、失敗が 0 回である。: pass
- ✅ T001/AC2 の証拠のとおり。`write_v13_dictionary` は `open_with`、`raw_snapshot` は `open_sled_waiting_for_lock`、`sekka-dict-tool.rs` の補助は同じ規則の `open_raw`、capi は `UserDict::open` 経由。隔離 Verify の `repeat runs: user_dict 300, sekka-dict-tool 100, capi 100, failures 0`（E4）。N3（judgment）: diff にテストの `#[ignore]`・削除・期待値の緩めは無く、足した `thread::sleep` は待ちの仕組みの中と回帰テスト1の解放スレッドだけで、固定の sleep で通しているのではない。待ちは SC1 の仕組み（ライブラリ側）か、それと同じ規則のテスト補助（private 関数を呼べない別 crate のバイナリのため）を通る。

### SC3 — .deb のファイル名から `~` を外す: `libsekka/packaging/build-packages.sh` と `fcitx5-sekka/packaging/build-packages.sh` が作る .deb のファイル名は `libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`。パッケージの中の版（`dpkg-deb -f … Version`）は今と同じ `<版>-1~ubuntu26.04` のまま。`.rpm` の名前と中身は変わらない。`.github/ci/packages.sh` の期待するファイル名も同じ名前になり、`release.yml` の添付の名前と `SHA256SUMS` の行がファイル名と一致する（`~` を含む名前が出ない）。: pass
- ✅ T002/AC1 の証拠のとおり。隔離 Verify の packages.sh が exit 0、一覧の .deb は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`、`~` を含む名前なし。中の版は `dpkg-query` の check で `0.12.0-1~ubuntu26.04`（release の値は両スクリプトで不変）。.rpm は名前・`release`・nFPM への渡し方とも不変で、Fedora 側も rpm の版の check が通った。両 `release.yml`（差分なし）は `dist/*.deb` を添付し `sha256sum -- *.deb *.rpm > SHA256SUMS` で書くので、添付名と `SHA256SUMS` の行は作ったファイル名に一致する。E5: ファイル名だけ `.`、中の版の `~` は不変。N4: release の値は変えていない。公開 CI で実際に Release を作ることはこの milestone では確かめられない（INTENT Risks のとおり）。

### SC4 — 文書とテストが SC3 の名前に合う: `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` の .deb のファイル名（表と `sudo apt install` の例）が `…-1.ubuntu26.04_amd64.deb` になり、これらのファイルに `-1~ubuntu26.04_amd64.deb` が残らない。`tools/tests/test_readme_install.py` の期待も同じ名前になる。README 日英は同じ内容を保つ。`nfpm.yaml` の `SEKKA_RELEASE` の説明（パッケージの release の値 `1~ubuntu26.04`）は事実のまま残す。: pass
- ✅ T002/AC2 の証拠のとおり。6ファイルの差分は .deb の名前の文字だけ（各2行）、`d2598ef` で `-1~ubuntu26.04_amd64.deb` の grep は該当なし、tools/tests 153 passed（新テスト `test_deb_のファイル名にチルダが無い` を含む）。E6: 両 `nfpm.yaml` は差分なしで `"1~ubuntu26.04"` の説明が残る。N8（judgment）: README・release-notes の差分は .deb の名前の外の行・文字を変えておらず、日英（`<版>`／`<version>` の差だけ）で同じ名前になっている。

### SC5 — `fcitx5-sekka/flake.lock` ができ、入力 `libsekka` の `original.ref` が `v0.12.0`、`locked.rev` が公開 libsekka の `v0.12.0` のコミット `e6c8133`（完全な SHA）を指す。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --no-link`（`--override-input` なし、lock のとおり公開 libsekka v0.12.0 を取る）が成功する。`libsekka/flake.lock` は変わらない。: pass
- ✅ T002/AC3 の証拠のとおり。`d2598ef` の lock で `original.ref` = `v0.12.0`、`locked.rev` = `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`（E7: `master` や別のタグではない）。隔離 Verify の連鎖で `check_libsekka_tag.sh` と override なしの `nix build ./fcitx5-sekka --no-link` が通った（exit 0）。`libsekka/flake.lock` は変更なし。N6（judgment）: commit・diff に公開リモートへの push・タグ・`gh release`・`mirror/*` の操作・Cachix のトークンの値は無い（diff の `cachix` の一致は README の既存の文脈行と task Log の「触れていない」の記述だけ）。task の Verify と Log の記録にも `--push` などの公開操作は無い。

### SC6 — 版は変わらない（libsekka・fcitx5-sekka とも 0.12.0、SONAME `libsekka.so.0.12`）。C ABI・変換の挙動・`fcitx5-sekka/src/` は変わらない。project Verify（M017 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ 版・ABI・src: `git diff 476d10e d2598ef` で `libsekka/Cargo.toml`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/src/`・`libsekka/src/capi.rs`・`libsekka/include` は変更なし。T001 の隔離 Verify の版の grep が通り、T002 の packages.sh で `libsekka.so.0.12` の解決の check が ok。製品のコードの変更は `user_dict.rs` の開き方だけ（変換の挙動は不変、ロック以外の経路は従来どおり）。N5 に反する変更なし。
- ✅ project Verify の記録された範囲: T001 の隔離 Verify（base＋T001）が開発環境の全段（tools/tests 147 passed・cargo build/cinstall/test・clippy・fmt・cmake・ctest 120/120・E2E 366 passed）を通り、T002 の隔離 Verify（base＋T002）が tools/tests 153 passed と override なしの `nix build ./fcitx5-sekka` を通った。2つの patch はファイルが重ならない。レビュー対象 HEAD `d2598ef` での project Verify の全体（flake のビルド4つ、特に `git archive` したサブツリーだけのツリーの `path:` の flake のビルドと、両 patch を合わせた tools/tests・E2E）はこのレビューでは走らせておらず、AGENTS.md のとおり ship の `workflow_run.py prepare-final` が1回走らせ、その記録が SC6 のこの部分の証拠になる（失敗すれば ship が止まる）。N7（judgment）: E2E は `cd e2e && pytest`（`e2e/conftest.py` の隔離ハーネス）だけで走り、diff は `e2e/` を変えず、`dbus-run-session`・`~/.config/fcitx5` への書き込みを足していない。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SC6 のうち Reviewed HEAD での project Verify 全体（サブツリーだけのツリーの flake のビルド4つ・両 patch を合わせた tools/tests と E2E）は ship の prepare-final の記録で確かめること。T002 の Verify は `out` が export された環境では E2BIG で誤って失敗しうる（隔離の再実行は `env -u out`）。
