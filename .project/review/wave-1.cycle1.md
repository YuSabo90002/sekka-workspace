# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 4

Inspection mode: immutable patch, in the combined checkout at b82ae94087efa4b3f0f029e7b6175f5397c70dbe. Each landing commit's parent equals the task's recorded `base` (T001 f848d46, T002 20a4289, T003 3f3d3ba, T004 0b4a35a), checked with `git rev-parse`. Product files equal the landing blobs at HEAD, except `ibus-sekka/Cargo.toml` and `Cargo.lock` after T001 (one line each, added by T002) and `ibus-sekka/docs/manual-check.md` and `tools/tests/test_ibus_manual_check.py` after T004 (extended by wave 2). Those four were judged from the landing commits. `git diff 6c0d4fe HEAD` outside `.project` is empty, so CI run 51090780275 covers the reviewed product.

## T001 — tools/mirror.sh と tools/bump_version.py を ibus-sekka に広げ、その道具で libsekka を 0.19.1 に、ibus-sekka の libsekka のタグを v0.19.1 にする: pass

- ✅ T001/AC1, T001/IF2 — `bump_ibus_sekka` in 6ba4ae0 `tools/bump_version.py` rewrites Cargo.toml, `sekka.xml.in` and the ibus-sekka entry of Cargo.lock, stops when the three current versions disagree, and with `--libsekka` rewrites the tag and the flake.nix line and deletes flake.lock (skipped when absent). E12: the `test_e12_*` tests cover each of these and assert an unchanged tree with non-zero exit for malformed, equal and older versions. Recorded Verify: exit 0, 463 passed.
- ✅ T001/AC2, T001/IF1, T001/IF3 — `tools/mirror.sh` maps `ibus-sekka` to `ibus-sekka-public`; `bump_libsekka` also rewrites the `sekka` entry of `ibus-sekka/Cargo.lock`. E13: `test_e13_libsekka_bump_rewrites_ibus_sekka_lock` checks the changed-file set, and the ibus-sekka test in `test_mirror.py` checks the push to the bare remote, `pub/ibus-sekka` and `mirror/ibus-sekka`.
- ✅ T001/AC3, T001/IF4 — diff of 6ba4ae0: `libsekka/Cargo.toml` and the `sekka` entry of all three locks go to 0.19.1; `ibus-sekka/Cargo.toml` has tag `v0.19.1` and the public `repository` and `homepage`, and keeps version 0.1.0. No windows-sekka Cargo.toml changed. The whole of `tools/tests` passed in the recorded Verify.

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (changed paths are the nine declared files plus the task file; the task file changes only owned fields and Log)

## T002 — エンジンが SIGTERM・SIGINT を受けたらユーザー辞書を1回だけ保存して閉じ 0 で終わるようにし、再起動で登録が残る E2E を足す: pass

- ✅ T002/AC1 — E10: `e2e-ibus/test_sigterm_save.py` registers 石火, calls `restart_engine()` (SIGTERM, `e2e-ibus/conftest.py:330`) with no key in between, requires a new engine pid, then asserts the first candidate is 石火. The isolated Verify exited 0; CI job 157759936478 shows the test PASSED and 329 passed. On the engine before the change the test fails on the `received SIGTERM` log assertion (coder record in the Log, consistent with the diff: the old engine never prints that line).
- ✅ T002/AC2 — E11: `ibus-sekka/src/shutdown.rs` holds the closing as an `Option` taken on the first stop. Its unit tests cover signal then bus, bus then signal, and two signals (count is 1 each time), and status 0 for SIGTERM and SIGINT. CI job 157759936618 shows them ok, 94 passed. `main.rs` calls `Shutdown::stop` once, and the later `Drop` finds nulled handles (`sekka_ffi.rs` `close`). N5: grep for `unsafe` in `main.rs` and `shutdown.rs` returns nothing.
- ✅ T002/AC3 — the recorded isolated Verify chains fmt, clippy, release build, tests and the whole e2e-ibus under `set -e` and exited 0; root CI repeats the tests green (94 and 329 passed).
- ✅ T002/IF1 — the contract is None. The only new interface is internal to the crate.

Warnings (non-blocking):
- `e2e-ibus/test_sigterm_save.py:5` says that without SIGTERM handling the first candidate stays the master-dictionary word. The Log records that the candidate check also passed on the old engine, because sled flushes in the background; only the log-line assertion separates old from new deterministically. T008 does not list this docstring.
- `e2e-ibus/test_word_registration.py:20` and `e2e-ibus/test_config.py:30` still say the engine does not catch SIGTERM. Pending T008 (AC4) owns the fix.
- The `! grep` for `unsafe` in the T002 Verify cannot fail under `set -e`. The property was checked directly in this review.

Contract violations (blocking):
- none (changed paths are the five declared files plus the task file)

## T003 — ミラーの木を公開 libsekka v0.19.1 で単独にビルドし、deb（Ubuntu 26.04）・rpm（Fedora 44・45）を nFPM で作って新しいコンテナに入れて確かめる（アイコンと component の公開 URL を含む）: pass

- ✅ T003/AC1, T003/IF1, T003/IF4, T003/IF5, T003/IF6 — E7: `ibus-sekka/packaging/nfpm.yaml` lists the six files at the contract paths, the dictionary 0444, and depends only on `ibus`. `build-packages.sh` writes one package with the contract file name and compares its contents with the stage. `check-installed.sh` checks paths, mode, exec, icon path, homepage, version and the `ibus read-cache` output. The final recorded Verify, including `tools/ibus_packages.sh` on the three images, exited 0. Further evidence from the same tree (the public tree of 0fc52ef equals `HEAD:ibus-sekka`): public Release run 51097983600 logs `depends: ibus` and "installs and ibus reads its component" for ubuntu:26.04, fedora:44 and fedora:45.
- ✅ T003/AC2, T003/IF2 — E8: `ibus-sekka/data/sekka.xml.in` has version 0.1.0, the public homepage, `@ENGINE_EXEC@ --ibus`, `@ENGINE_ICON@`, and no monorepo URL; `test_E8_componentの版と公開URL` binds this. `cmp` finds `ibus-sekka/data/icons/ibus-sekka.svg` identical to the fcitx5-sekka SVG, and `test_icon.py` binds it.
- ✅ T003/AC3 — the recorded Verify runs `cargo update --workspace` in the mirror tree without `.cargo`, greps the lock for the `v0.19.1` git source, then runs fmt, clippy and test with `--locked`, and the walking-skeleton E2E; exit 0.
- ✅ T003/IF3 — `SKKJISYO_COMMIT` and `SKKJISYO_SHA256` in `build-packages.sh` are bound to `FetchSkkJisyo.cmake` by `test_E7_SKKJISYOの固定はFetchSkkJisyoと同じ`.

Warnings (non-blocking):
- The shipped SVG has `<svg` at byte 259 (confirmed with `grep -bo`), and the author found it is not recognised on Ubuntu 26.04. The task requires the same bytes, an installed file and an absolute path, all met; INTENT C3 removes display from SC3 and defers the fix to issue #68. `check-installed.sh` checks existence only, so it would not catch a recurrence.
- The first two orchestrator Verify runs failed (rootless podman state, then dpkg's doc excludes). The added `rm -f /etc/dpkg/dpkg.cfg.d/excludes` runs only in the disposable Ubuntu container, is logged, lies in a declared file, and does not weaken a check: it lets the LICENSE and DICTIONARY checks see what a regular Ubuntu installs.

Contract violations (blocking):
- none (changed paths are the twelve declared files plus the task file)

## T004 — 公開 ibus-sekka の flake（公開 libsekka v0.19.1 の入力で単独に作る）を足し、ルートの flake と手確認の仮想環境をそのパッケージに替え、ルート CI の nix ジョブでサブツリーだけの木から flake と engines に足した NixOS の構成を作る: pass

- ✅ T004/AC1 — E9: the ibus-sekka step of the nix job in `.github/workflows/ci.yml` archives only `ibus-sekka`, builds `path:$tree/ibus-sekka`, and builds the `ibus-sekka-engines-check` toplevel with that tree as the override. No monorepo libsekka is passed. `tools/tests/test_ibus_flake.py` binds the job and the flake shape; the recorded Verify had 491 passed.
- ✅ T004/AC2, T004/IF11, T004/IF12 — the recorded Verify built the subtree flake, checked the executable, mode 444, exec and icon paths, built the toplevel, found `ibus-sekka-0.1.0` in its closure and ran `check_libsekka_tag.sh`; exit 0. CI job 157759936945 repeated it and passed. The script compares the Cargo.toml, flake.nix and flake.lock tags.
- ✅ T004/AC3, T004/IF14 — root `flake.nix` takes `path:./ibus-sekka` and passes its default package to both NixOS configurations. `nix/ibus-sekka-dev.nix` and `packages.ibus-sekka-dev` are gone. The VM drvPath evaluated in the Verify and in CI.
- ✅ T004/AC4 — the diff of `test_public_workflows.py` touches only `test_root_ci_nix_job`, not `test_root_ci_jobs`. The ibus-sekka step has no Cachix push. Root CI runs 51084826027 (24993fe) and 51090780275 (6c0d4fe) each have 12 jobs, all success, re-read with `gh run view`.
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4 — the copied T001 contract is kept: the flake input line has the exact form `bump_version.py` rewrites, and `test_e12_real_tree_lines_match_the_patterns_once` checks it on the real tree.
- ✅ T004/IF5, T004/IF6, T004/IF7, T004/IF8, T004/IF9, T004/IF10 — the copied T003 contract is kept: `ibus-sekka/flake.nix` installs the same six files under `$out`, replaces both placeholders with `$out` paths, and uses the same SKK-JISYO.L commit and SHA256; b751454 does not touch the packaging scripts.
- ✅ T004/IF13 — `nix/ibus-sekka-engines-check.nix` uses the user-facing form, the package in `i18n.inputMethod.ibus.engines`, and builds.

Warnings (non-blocking):
- none

Contract violations (blocking):
- none (changed paths are the thirteen declared files plus the task file)

## Intent coverage

### SC3 — IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka が出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。: pass

- ✅ Wave 1 portion (T003): E7 and E8 hold as recorded above. The public Release run 51097983600 installed both rpms in fresh Fedora containers and checked the engine, component, dictionary, icon and the exec and icon paths. For the desktop part (E6), the author's record in PR #67 comment 7997986780 lists all 23 rows as 合 on Ubuntu 26.04.1 with `sha256sum -c` OK (written from memory, as the record itself says). T008/AC3 still has to copy that record into the 記録欄; it is pending in wave 3 and is not claimed here. N4: the record names a virtual machine and its removal.
- Excluded by C3: アイコンが入力ソースの一覧や `ibus-setup` に表示されること

### SC4 — NixOS で ibus-sekka の flake のパッケージを `i18n.inputMethod.ibus.engines` に足すと、Sekka を選べる: ルート CI の nix ジョブが、サブツリーだけの木から ibus-sekka の flake を作り、それを `i18n.inputMethod.ibus.engines` に足した NixOS の構成を作る。手確認の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）は公開の flake のパッケージで 入れる形に変わる。: pass

- ✅ E9: the nix job builds the flake from the subtree alone and the NixOS system with it in `i18n.inputMethod.ibus.engines`, with the package in the closure (CI job 157759936945 success; recorded T004 Verify). The manual-check VM takes the public flake package. N8: `ibus-sekka/flake.nix` outputs only `packages`, with no module, overlay or IBus setting.

### SC5 — エンジンが SIGTERM を受けて終わるとき、ユーザー辞書を保存する: 隔離した ibus-daemon の E2E で、語を登録した後に エンジンを SIGTERM で止めて起動し直すと、登録した語が次の変換の第1候補になる。: pass

- ✅ E10: `test_sigterm_save.py` PASSED in CI job 157759936478 and in the recorded Verify. E11: the `shutdown.rs` unit tests for both orders and for two signals are ok in CI job 157759936618. N5: the new log lines name only the kind of stop, the E2E asserts that no typed text, reading or word reaches the log, and no `unsafe` was added.

### SC6 — `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを 書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。: pass

- ✅ E12 and E13 are bound by `test_bump_version.py` and `test_mirror.py` (T001 above). At the reviewed HEAD `PUBLISHING.md:121` has the ibus-sekka first-publication section, and the ibus-sekka checks in `tools/tests` pass (CI job 157759936612, 563 passed). N6: `git diff d3b9f69 HEAD` over `libsekka/`, `fcitx5-sekka/`, `windows-sekka/` and `e2e/` shows only the 0.19.1 version lines in `libsekka/Cargo.toml`, `libsekka/Cargo.lock` and `windows-sekka/Cargo.lock`, which C1 authorises.

### SC7 — ルート CI のジョブ（ibus-sekka・e2e-ibus・nix を含む）がすべて緑のまま。: pass

- ✅ Root CI run 51090780275 at 6c0d4fe: 12 of 12 jobs success, including ibus-sekka, e2e-ibus and nix. The product is unchanged from there to the reviewed HEAD. The milestone PR run remains the final evidence.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: the docstring at `e2e-ibus/test_sigterm_save.py:5` overstates what the candidate check proves and is not in T008's list; the two stale SIGTERM docstrings are owned by T008; the SVG recognition defect ships in v0.1.0 under C3 and issue #68; the T002 Verify `! grep` is inert under `set -e`
