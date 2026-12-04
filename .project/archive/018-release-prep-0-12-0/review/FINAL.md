# Final Review — reused full wave

Reviewed HEAD: f7ebab50b5d59d199e1b4dd9bf6e2064395d62fd
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: d2598ef262424f3bb4e96db46e445ef8b6e7caf2

## Success criteria

### SC1 — libsekka がユーザー辞書を開くとき（`UserDict::open`・`UserDict::open_with`）、sled がファイルのロックを取れなかったとき（`could not acquire lock` の I/O エラー）に限り、短い間隔で開き直しを繰り返し、合計 1 秒以内にロックが外れれば開くのに成功する。1 秒を過ぎても取れなければ、今と同じ `DictError::BackendError` を返す（待ち続けない）。ほかのエラー（パスが無効・権限が無い・壊れたデータなど）は待たずに今と同じく返す。ロックがすぐ取れるとき（今の普通の起動）は待たない。回帰テストがこの3つ（別のハンドルが少し後にロックを放すと成功する／放さなければ上限の後に BackendError を返し、かかった時間が上限を大きく超えない／ロック以外のエラーは待たずに返る）を確かめ、待つ処理を外すと1つ目が失敗する。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC1 の証拠のとおり。`open_sled_waiting_for_lock`（`user_dict.rs:178-195`）は `is_lock_contention` のときだけ再試行し、合計 `LOCK_WAIT_LIMIT` = 1 秒で最後のエラーを返す（`open_with` の `?` で `DictError::BackendError`）。ほかのエラーは即返し、1回目で開ければ待たない。回帰テスト1〜3と見分けの単体テストが隔離 Verify で通り（lib 572 passed）、テスト1は保持ハンドルが生きた状態で始まり 150ms 以上待ったことを確かめるので、待ちを外すと失敗する。E1: 上限で打ち切り、テスト2が `>= LOCK_WAIT_LIMIT` かつ `< 3s`。E2: テスト3（通常のファイルの下のパス）が上限の半分未満で BackendError、見分けの単体テストが PermissionDenied・別の理由のロック失敗・Unsupported を偽と判定。E3: テスト1が同じプロセス内の別ハンドルの解放で成功し、開いている間の2つ目の生の open が拒まれる。N1: sled の open の仕方は変えておらず、排他ロックはそのまま（テスト1の後半）。N2: 待ちはロックの取り合いだけ・合計 1 秒まで。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — 閉じた直後に開き直すテスト（`libsekka/src/dictionary/user_dict.rs` の該当テストと補助 `write_v13_dictionary`・`raw_snapshot`、`libsekka/bin/sekka-dict-tool.rs` の 3 件、`libsekka/src/capi.rs` の `set_dictionaries_during_registration_drops_the_inner_steps`）が、ロックの残りで落ちない。テストの補助が生の `sled::open` を使う所も、SC1 と同じ待ち方を通る。CPU を1つに絞った（`taskset -c 0`）`user_dict` のテストの 300 回の繰り返しと、`sekka-dict-tool` のテスト・capi の該当テストの各 100 回の繰り返しで、失敗が 0 回である。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC2 の証拠のとおり。`write_v13_dictionary` は `open_with`、`raw_snapshot` は `open_sled_waiting_for_lock`、`sekka-dict-tool.rs` の補助は同じ規則の `open_raw`、capi は `UserDict::open` 経由。隔離 Verify の `repeat runs: user_dict 300, sekka-dict-tool 100, capi 100, failures 0`（E4）。N3（judgment）: diff にテストの `#[ignore]`・削除・期待値の緩めは無く、足した `thread::sleep` は待ちの仕組みの中と回帰テスト1の解放スレッドだけで、固定の sleep で通しているのではない。待ちは SC1 の仕組み（ライブラリ側）か、それと同じ規則のテスト補助（private 関数を呼べない別 crate のバイナリのため）を通る。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — .deb のファイル名から `~` を外す: `libsekka/packaging/build-packages.sh` と `fcitx5-sekka/packaging/build-packages.sh` が作る .deb のファイル名は `libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`。パッケージの中の版（`dpkg-deb -f … Version`）は今と同じ `<版>-1~ubuntu26.04` のまま。`.rpm` の名前と中身は変わらない。`.github/ci/packages.sh` の期待するファイル名も同じ名前になり、`release.yml` の添付の名前と `SHA256SUMS` の行がファイル名と一致する（`~` を含む名前が出ない）。

- **Verdict**: met
- **Check**: none
- **Observed**: T002/AC1 の証拠のとおり。隔離 Verify の packages.sh が exit 0、一覧の .deb は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_0.12.0-1.ubuntu26.04_amd64.deb`、`~` を含む名前なし。中の版は `dpkg-query` の check で `0.12.0-1~ubuntu26.04`（release の値は両スクリプトで不変）。.rpm は名前・`release`・nFPM への渡し方とも不変で、Fedora 側も rpm の版の check が通った。両 `release.yml`（差分なし）は `dist/*.deb` を添付し `sha256sum -- *.deb *.rpm > SHA256SUMS` で書くので、添付名と `SHA256SUMS` の行は作ったファイル名に一致する。E5: ファイル名だけ `.`、中の版の `~` は不変。N4: release の値は変えていない。公開 CI で実際に Release を作ることはこの milestone では確かめられない（INTENT Risks のとおり）。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — 文書とテストが SC3 の名前に合う: `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` の .deb のファイル名（表と `sudo apt install` の例）が `…-1.ubuntu26.04_amd64.deb` になり、これらのファイルに `-1~ubuntu26.04_amd64.deb` が残らない。`tools/tests/test_readme_install.py` の期待も同じ名前になる。README 日英は同じ内容を保つ。`nfpm.yaml` の `SEKKA_RELEASE` の説明（パッケージの release の値 `1~ubuntu26.04`）は事実のまま残す。

- **Verdict**: met
- **Check**: none
- **Observed**: T002/AC2 の証拠のとおり。6ファイルの差分は .deb の名前の文字だけ（各2行）、`d2598ef` で `-1~ubuntu26.04_amd64.deb` の grep は該当なし、tools/tests 153 passed（新テスト `test_deb_のファイル名にチルダが無い` を含む）。E6: 両 `nfpm.yaml` は差分なしで `"1~ubuntu26.04"` の説明が残る。N8（judgment）: README・release-notes の差分は .deb の名前の外の行・文字を変えておらず、日英（`<版>`／`<version>` の差だけ）で同じ名前になっている。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none

### SC5 — `fcitx5-sekka/flake.lock` ができ、入力 `libsekka` の `original.ref` が `v0.12.0`、`locked.rev` が公開 libsekka の `v0.12.0` のコミット `e6c8133`（完全な SHA）を指す。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --no-link`（`--override-input` なし、lock のとおり公開 libsekka v0.12.0 を取る）が成功する。`libsekka/flake.lock` は変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: T002/AC3 の証拠のとおり。`d2598ef` の lock で `original.ref` = `v0.12.0`、`locked.rev` = `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`（E7: `master` や別のタグではない）。隔離 Verify の連鎖で `check_libsekka_tag.sh` と override なしの `nix build ./fcitx5-sekka --no-link` が通った（exit 0）。`libsekka/flake.lock` は変更なし。N6（judgment）: commit・diff に公開リモートへの push・タグ・`gh release`・`mirror/*` の操作・Cachix のトークンの値は無い（diff の `cachix` の一致は README の既存の文脈行と task Log の「触れていない」の記述だけ）。task の Verify と Log の記録にも `--push` などの公開操作は無い。
- **Reference**: .project/review/wave-1.cycle1.md — SC5
- **Finding**: none
- **Fix direction**: none

### SC6 — 版は変わらない（libsekka・fcitx5-sekka とも 0.12.0、SONAME `libsekka.so.0.12`）。C ABI・変換の挙動・`fcitx5-sekka/src/` は変わらない。project Verify（M017 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: 版・ABI・src: `git diff 476d10e d2598ef` で `libsekka/Cargo.toml`・`fcitx5-sekka/CMakeLists.txt`・`fcitx5-sekka/src/`・`libsekka/src/capi.rs`・`libsekka/include` は変更なし。T001 の隔離 Verify の版の grep が通り、T002 の packages.sh で `libsekka.so.0.12` の解決の check が ok。製品のコードの変更は `user_dict.rs` の開き方だけ（変換の挙動は不変、ロック以外の経路は従来どおり）。N5 に反する変更なし。 project Verify の記録された範囲: T001 の隔離 Verify（base＋T001）が開発環境の全段（tools/tests 147 passed・cargo build/cinstall/test・clippy・fmt・cmake・ctest 120/120・E2E 366 passed）を通り、T002 の隔離 Verify（base＋T002）が tools/tests 153 passed と override なしの `nix build ./fcitx5-sekka` を通った。2つの patch はファイルが重ならない。レビュー対象 HEAD `d2598ef` での project Verify の全体（flake のビルド4つ、特に `git archive` したサブツリーだけのツリーの `path:` の flake のビルドと、両 patch を合わせた tools/tests・E2E）はこのレビューでは走らせておらず、AGENTS.md のとおり ship の `workflow_run.py prepare-final` が1回走らせ、その記録が SC6 のこの部分の証拠になる（失敗すれば ship が止まる）。N7（judgment）: E2E は `cd e2e && pytest`（`e2e/conftest.py` の隔離ハーネス）だけで走り、diff は `e2e/` を変えず、`dbus-run-session`・`~/.config/fcitx5` への書き込みを足していない。
- **Reference**: .project/review/wave-1.cycle1.md — SC6
- **Finding**: none
- **Fix direction**: none
