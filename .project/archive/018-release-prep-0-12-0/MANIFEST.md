# Archive — 018-release-prep-0-12-0

Milestone: release-prep-0-12-0
Shipped: 2026-12-04
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: 7 DOCS-AUDIT ruling(s)

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| libsekka がユーザー辞書を開くとき（`UserDict::open`・`UserDict::open_with`）、sled がファイルのロックを取れなかったとき（`could not acquire lock` の I/O エラー）に限り、短い間隔で開き直しを繰り返し、合計 1 秒以内にロックが外れれば開くのに成功する。1 秒を過ぎても取れなければ、今と同じ `DictError::BackendError` を返す（待ち続けない）。ほかのエラー（パスが無効・権限が無い・壊れたデータなど）は待たずに今と同じく返す。ロックがすぐ取れるとき（今の普通の起動）は待たない。回帰テストがこの3つ（別のハンドルが少し後にロックを放すと成功する／放さなければ上限の後に BackendError を返し、かかった時間が上限を大きく超えない／ロック以外のエラーは待たずに返る）を確かめ、待つ処理を外すと1つ目が失敗する。 | met | .project/review/wave-1.cycle1.md — SC1 |
| 閉じた直後に開き直すテスト（`libsekka/src/dictionary/user_dict.rs` の該当テストと補助 `write_v13_dictionary`・`raw_snapshot`、`libsekka/bin/sekka-dict-tool.rs` の 3 件、`libsekka/src/capi.rs` の `set_dictionaries_during_registration_drops_the_inner_steps`）が、ロックの残りで落ちない。テストの補助が生の `sled::open` を使う所も、SC1 と同じ待ち方を通る。CPU を1つに絞った（`taskset -c 0`）`user_dict` のテストの 300 回の繰り返しと、`sekka-dict-tool` のテスト・capi の該当テストの各 100 回の繰り返しで、失敗が 0 回である。 | met | .project/review/wave-1.cycle1.md — SC2 |
| .deb のファイル名から `~` を外す: `libsekka/packaging/build-packages.sh` と `fcitx5-sekka/packaging/build-packages.sh` が作る .deb のファイル名は `libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`。パッケージの中の版（`dpkg-deb -f … Version`）は今と同じ `<版>-1~ubuntu26.04` のまま。`.rpm` の名前と中身は変わらない。`.github/ci/packages.sh` の期待するファイル名も同じ名前になり、`release.yml` の添付の名前と `SHA256SUMS` の行がファイル名と一致する（`~` を含む名前が出ない）。 | met | .project/review/wave-1.cycle1.md — SC3 |
| 文書とテストが SC3 の名前に合う: `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` の .deb のファイル名（表と `sudo apt install` の例）が `…-1.ubuntu26.04_amd64.deb` になり、これらのファイルに `-1~ubuntu26.04_amd64.deb` が残らない。`tools/tests/test_readme_install.py` の期待も同じ名前になる。README 日英は同じ内容を保つ。`nfpm.yaml` の `SEKKA_RELEASE` の説明（パッケージの release の値 `1~ubuntu26.04`）は事実のまま残す。 | met | .project/review/wave-1.cycle1.md — SC4 |
| `fcitx5-sekka/flake.lock` ができ、入力 `libsekka` の `original.ref` が `v0.12.0`、`locked.rev` が公開 libsekka の `v0.12.0` のコミット `e6c8133`（完全な SHA）を指す。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --no-link`（`--override-input` なし、lock のとおり公開 libsekka v0.12.0 を取る）が成功する。`libsekka/flake.lock` は変わらない。 | met | .project/review/wave-1.cycle1.md — SC5 |
| 版は変わらない（libsekka・fcitx5-sekka とも 0.12.0、SONAME `libsekka.so.0.12`）。C ABI・変換の挙動・`fcitx5-sekka/src/` は変わらない。project Verify（M017 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC6 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-user-dict-lock-wait.md
- tasks/T002-deb-name-and-flake-lock.md

## Notes

- none
