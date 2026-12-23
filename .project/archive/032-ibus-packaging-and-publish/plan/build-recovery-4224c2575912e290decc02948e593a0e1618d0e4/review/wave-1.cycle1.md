# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 4

Inspection mode: immutable patch. The brief supplied one checkout at reviewed HEAD cf62522bb370981dcd8ec8d2a4ca1ab47a4891af. Each landing commit was read with `git show`, and its parent equals the task file's `base`: 6ba4ae0^ = f848d46 (T001), d04fcef^ = 20a4289 (T002), 5d67405^ = 3f3d3ba (T003), b751454^ = 0b4a35a (T004). The later commits up to HEAD touch only `.project/`. Verify evidence is the orchestrator's isolated reruns recorded in each task Log and in `.project/build/verify-ledger.jsonl` (4 entries, all exit 0, with commits and bases that match). No Verify command was re-run.

## T001 — tools/mirror.sh と tools/bump_version.py を ibus-sekka に広げ、その道具で libsekka を 0.19.1 に、ibus-sekka の libsekka のタグを v0.19.1 にする: pass

- ✅ T001/AC1 — `tools/bump_version.py` gains `bump_ibus_sekka`, which rewrites the version in three places: the `[package]` of `ibus-sekka/Cargo.toml`, the `<version>` of `ibus-sekka/data/sekka.xml.in`, and the `ibus-sekka` entry of `ibus-sekka/Cargo.lock`. It stops when those three versions disagree. `--libsekka` rewrites the dependency tag and, when they exist, the `ibus-sekka/flake.nix` `libsekka.url` line and the `flake.lock` deletion. `parse_version`/`require_newer` raise before `Tree.commit`, so a bad or not-newer version changes nothing and exits 1. `test_e12_*` in `tools/tests/test_bump_version.py` covers each case. Ledger for 6ba4ae0: `81 passed` for test_bump_version.py and test_mirror.py.
- ✅ T001/AC2 — `bump_libsekka` now also rewrites the `sekka` entry of `ibus-sekka/Cargo.lock`; it raises when the entry is missing and skips when the file is absent. `tools/mirror.sh:57` adds `ibus-sekka) remote=ibus-sekka-public ;;`. Tests `test_e13_libsekka_bump_rewrites_ibus_sekka_lock`, `test_e13_..._fails_without_sekka_entry_in_ibus_lock` and the ibus-sekka prefix test in `test_mirror.py` are in the passing 81.
- ✅ T001/AC3 — Diff 6ba4ae0 changes exactly these:
  - `libsekka/Cargo.toml` goes from 0.19.0 to 0.19.1.
  - The `sekka` entry goes to 0.19.1 in `libsekka/Cargo.lock`, `windows-sekka/Cargo.lock` and `ibus-sekka/Cargo.lock`.
  - The `ibus-sekka/Cargo.toml` dependency tag becomes `v0.19.1`, and the file gains `repository`/`homepage` set to `https://github.com/YuSabo90002/ibus-sekka`.
  - The ibus-sekka version stays 0.1.0, and the windows-sekka Cargo.toml files are untouched.

  Whole `tools/tests` run: `463 passed`.
- ✅ T001/IF1 — `tools/mirror.sh` maps the `ibus-sekka` prefix to the `ibus-sekka-public` remote (line 57). The script's `pub/<prefix>` and `mirror/<prefix>` flow is unchanged and generic, and the ibus-sekka push test in `test_mirror.py` passed.
- ✅ T001/IF2 — The signature `ibus-sekka [X.Y.Z] [--libsekka X.Y.Z]` is in the argparse subparser. It rewrites the three own-version places and the tag, the `flake.nix` line and the `flake.lock` deletion. It prints the changed and deleted paths, one per line, through `tree.commit()` and exits 0. On error it prints to stderr and exits 1 with nothing written. The tests (`test_e12_*`) assert the stdout lines exactly.
- ✅ T001/IF3 — `bump_libsekka` rewrites the `sekka` entry of `ibus-sekka/Cargo.lock` (diff hunk `@@ -189,6 +205,16 @@`), covered by `test_e13_libsekka_bump_rewrites_ibus_sekka_lock`.
- ✅ T001/IF4 — The post-task tree matches: the dependency line is `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }`, `repository`/`homepage` are the public URL, and `libsekka/Cargo.toml` is `0.19.1`. The Verify `grep -qxF` checks passed (exit 0).

Warnings (non-blocking):
- none

## T002 — エンジンが SIGTERM・SIGINT を受けたらユーザー辞書を1回だけ保存して閉じ 0 で終わるようにし、再起動で登録が残る E2E を足す: pass

- ✅ T002/AC1 — `e2e-ibus/test_sigterm_save.py` runs entirely in the isolated harness (`ibus_env_factory`, `dict_from_skk`, `restart_engine`):
  - It registers 石火 for せっか.
  - It calls `restart_engine()` (SIGTERM) right away, with no other key press, and checks that a new engine PID replaced the old one.
  - It asserts that the first candidate is `石火`.
  - It asserts that `received SIGTERM` is in the daemon log, and that no save failure and no typed content appear there.

  Ledger for d04fcef: `PASSED e2e-ibus/test_sigterm_save.py::test_語を登録した直後にSIGTERMで再起動しても登録した語が第1候補になる`, `1 passed`. The pre-change engine never logs `received SIGTERM` (the pre-change `main.rs` has no signal handling), so the test fails on the old tree.
- ✅ T002/AC2 — `ibus-sekka/src/shutdown.rs` adds `Shutdown`, which holds `Option<F: FnOnce>` and `take()`s it so the close can run only once. `exit_status` returns 0 for Terminated and Interrupted. The unit tests `signal_then_bus_closed_closes_once`, `bus_closed_then_signal_closes_once`, `two_signals_close_once`, `signals_exit_with_zero_even_after_a_bus_error` and `a_signal_ends_the_wait` all print `ok` in the ledger (`94 passed`). `main.rs` races `connection.closed()` against `shutdown::next_signal` with `futures_lite::future::or`, then calls `Dictionaries::close` once through `Shutdown`. Signals come from `async-signal` 0.2 through its safe `Signals::new`. No `unsafe` was added: `git diff d3b9f69 HEAD -- ibus-sekka/src | grep '^+.*unsafe'` printed nothing.
- ✅ T002/AC3 — Ledger for d04fcef: ibus-sekka `cargo fmt --check`, `clippy --locked -D warnings` and `build --release --locked` all ran in a `set -e` chain that exited 0. `cargo test --locked` reported `94 passed`, and the whole e2e-ibus suite with `-n auto` reported `329 passed`.

Warnings (non-blocking):
- Two e2e-ibus docstrings now contradict the product: `e2e-ibus/test_word_registration.py:20` says 「エンジンは SIGTERM を捕まえず…」 and `e2e-ibus/test_config.py:30` says 「エンジンは SIGTERM を捕まえないので…」. Both files are outside T002's `files`, and no acceptance criterion covers them, so this does not block. A later task touching e2e-ibus should correct them.
- The coder's log says the first-candidate assertion can pass before the change, because sled's background flush can write first. The fail-before property rests on the `received SIGTERM` log assertion. The E10 ruling (the registered word is first after a SIGTERM restart) is still asserted directly.

## T003 — ミラーの木を公開 libsekka v0.19.1 で単独にビルドし、deb（Ubuntu 26.04）・rpm（Fedora 44・45）を nFPM で作って新しいコンテナに入れて確かめる（アイコンと component の公開 URL を含む）: pass

- ✅ T003/AC1 — `tools/tests/test_ibus_packaging.py` (the `test_E7_*` set) plus `test_icon.py` report `23 passed`. The final orchestrator Verify (ledger 5d67405, base 3f3d3ba, exit 0) ran `tools/ibus_packages.sh` and shows:
  - Ubuntu: `wrote /out/ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb`, then `check-installed.sh: depends: ibus` and `... installs and ibus reads its component`.
  - Fedora 44 and Fedora 45: the same three lines for the fc44 and fc45 `.rpm`.
  - Each package was installed in a fresh container, and the run ended with three SHA-256 lines.

  `check-installed.sh` checks the installed paths, the dictionary's `stat %a` = 444, `<exec>` = `/usr/libexec/ibus-engine-sekka --ibus`, that `<icon>` is an existing absolute path, that the package depends on neither libsekka nor fcitx5, and that `ibus write-cache` followed by `read-cache` lists `<name>sekka</name>` with the icon and exec. The orchestrator added `rm -f /etc/dpkg/dpkg.cfg.d/excludes` (`check-installed.sh` ubuntu branch) inside the task's files. It has an English comment and matches `.github/ci/packages.sh:131-135` of fcitx5-sekka. It restores the files a regular, non-minimized Ubuntu install keeps, so it does not weaken any check.
- ✅ T003/AC2 — `test_E8_componentの版と公開URL` passed. Diff 5d67405 of `ibus-sekka/data/sekka.xml.in`: `<homepage>` now points at `https://github.com/YuSabo90002/ibus-sekka`, `<icon>@ENGINE_ICON@</icon>` was added, and `<version>0.1.0</version>` matches Cargo.toml. `test_ibus_sekkaのSVGも同じ` passed, and `cmp ibus-sekka/data/icons/ibus-sekka.svg fcitx5-sekka/data/icons/fcitx-sekka.svg` reports identical files.
- ✅ T003/AC3 — The ledger's Verify for 5d67405 rebuilt the mirror tree from `git ls-files ibus-sekka` (with `test ! -e "$M/.cargo"`). After `cargo update --workspace` it grepped `git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1`, then `fmt`/`clippy --locked` passed and `cargo test --locked` reported 94 passed. `e2e-ibus/test_walking_skeleton.py` reported `2 passed` with the new template, which `conftest.py` now fills with `@ENGINE_ICON@`. Whole `tools/tests` run: `474 passed`.
- ✅ T003/IF1 — `nfpm.yaml` installs `/usr/libexec/ibus-engine-sekka`, `/usr/share/ibus/component/sekka.xml`, `/usr/share/ibus-sekka/master-dict.db` (0444), `/usr/share/ibus-sekka/icons/ibus-sekka.svg` and `/usr/share/doc/ibus-sekka/{LICENSE,DICTIONARY}`, and depends only on `ibus`. The container checks printed `depends: ibus` for all three images.
- ✅ T003/IF2 — The `sekka.xml.in` template has `<exec>@ENGINE_EXEC@ --ibus</exec>`, `<icon>@ENGINE_ICON@</icon>` inside `<engine>`, `<version>0.1.0</version>` and the public `<homepage>`. The icon source `data/icons/ibus-sekka.svg` and the notice `DICTIONARY` exist in the tree.
- ✅ T003/IF3 — `build-packages.sh` has `SKKJISYO_COMMIT="14a1df7ec8f84410f5fb006978cf00878768150a"` and `SKKJISYO_SHA256="c791f578…7e40"`, equal to FetchSkkJisyo.cmake (`test_E7_SKKJISYOの固定はFetchSkkJisyoと同じ` passed).
- ✅ T003/IF4 — `bash packaging/build-packages.sh <out-dir>` wrote exactly `ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb` (`Setting up ibus-sekka (0.1.0-1~ubuntu26.04)`), `ibus-sekka-0.1.0-1.fc44.x86_64.rpm` and `ibus-sekka-0.1.0-1.fc45.x86_64.rpm` (ledger 5d67405).
- ✅ T003/IF5 — `bash packaging/check-installed.sh <package-file>` exited 0 in a fresh container for each of the three packages (the "installs and ibus reads its component" lines).
- ✅ T003/IF6 — `bash tools/ibus_packages.sh` with `SEKKA_CONTAINER_ENGINE=docker` ran both scripts over the three images and ended with `すべてのパッケージを作り、入れて確かめた` (exit 0).

Warnings (non-blocking):
- none

## T004 — 公開 ibus-sekka の flake（公開 libsekka v0.19.1 の入力で単独に作る）を足し、ルートの flake と手確認の仮想環境をそのパッケージに替え、ルート CI の nix ジョブでサブツリーだけの木から flake と engines に足した NixOS の構成を作る: pass

- ✅ T004/AC1 — `tools/tests/test_ibus_flake.py` (input tag equals Cargo.toml, lock ref, packages-only outputs, package shape, `[patch]` to the input, no reads outside the subtree, dictionary pin, check-script negative cases, `test_e9_root_ci_builds_from_subtree_alone`, `test_e9_root_ci_does_not_use_monorepo_libsekka_for_ibus`) is inside the ledger's `491 passed` for b751454. The `.github/workflows/ci.yml` nix job gains a step that runs `git archive HEAD ibus-sekka`, `check_libsekka_tag.sh` and `nix build "path:$tree/ibus-sekka"`, then builds `ibus-sekka-engines-check` toplevel with `--override-input ibus-sekka "path:$tree/ibus-sekka"`.
- ✅ T004/AC2 — The ledger's Verify for b751454 (exit 0, `&&` chain):
  - It built `path:$T/ibus-sekka`.
  - It checked: `test -x libexec/ibus-engine-sekka`, the dictionary's mode is 444, `<exec>` is the output path plus `--ibus`, and the `<icon>` file exists.
  - It built the engines-check toplevel, with `nix-store -qR | grep -- -ibus-sekka-0.1.0$`.
  - `check_libsekka_tag.sh` exited 0.

  `ibus-sekka/flake.nix` adds `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "${libsekka}" }` in `postPatch` and takes no input from the monorepo's `libsekka/`.
- ✅ T004/AC3 — In root `flake.nix`, `nixosConfigurations.ibus-sekka-manual-check` passes `ibusSekka = ibus-sekka.packages.${system}.default` (input `path:./ibus-sekka`), and `nix/ibus-sekka-manual-check-vm.nix` uses `ibus.engines = [ ibusSekka ]`. `nix/ibus-sekka-dev.nix` and `packages.ibus-sekka-dev` are deleted, and the Verify ran `test ! -e nix/ibus-sekka-dev.nix`. The vm drvPath evaluated (`/nix/store/lpry8ay…-nixos-vm.drv` in the output tail). `test_ibus_manual_check.py` passed.
- ✅ T004/AC4 — The root CI job names are unchanged. `test_public_workflows.py` passed (in the 491), and the new step has no Cachix push. Root CI run 51084826027 on draft PR #67 (`wip/m032-ci`, head 24993fe, which contains b751454) concluded `success`, with all 12 jobs successful. I re-read it with `gh run view`. Nix job 157739147319 shows the step "Build the ibus-sekka flake and a NixOS system with it from the subtree alone" as success.
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4 — These copy T001's interface (C1). T004 consumes it: the `flake.nix` line `    libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";` matches `FLAKE_URL_RE`, as asserted by the real-tree pattern test in `test_bump_version.py` (in the 491 passed). The tag `v0.19.1` equals the Cargo.toml dependency, and `check_libsekka_tag.sh` exited 0.
- ✅ T004/IF5, T004/IF6, T004/IF7, T004/IF8, T004/IF9, T004/IF10 — These copy T003's interface (C2). T004 consumes it: the flake puts the files at the C2 paths under `$out`, fills `@ENGINE_EXEC@`/`@ENGINE_ICON@` with `--replace-fail`, uses the same SKK-JISYO.L commit and SHA-256 (`test_dictionary_pin_matches_build_packages` passed), and installs `DICTIONARY`/`LICENSE`. The Verify's checks on `$T/pkg` passed.
- ✅ T004/IF11 — `ibus-sekka/flake.nix` has inputs `libsekka.url = "github:YuSabo90002/libsekka/v0.19.1"` and `nixpkgs.follows = "libsekka/nixpkgs"`. It outputs only `packages.x86_64-linux.{default,ibus-sekka}`: one derivation, pname `ibus-sekka`, version from `importTOML ./Cargo.toml`. It provides libexec, component, 0444 dictionary, icon and doc files, and `meta.isIbusEngine = true`. `ibus-sekka/flake.lock` is committed in b751454, and the closure grep matched `-ibus-sekka-0.1.0`.
- ✅ T004/IF12 — `ibus-sekka/bin/check_libsekka_tag.sh` compares the tags in Cargo.toml and flake.nix and `nodes.libsekka.original.ref` in flake.lock. It exits 0 on the real tree (Verify), and the `test_check_fails_*` negative cases (including a missing lock) passed.
- ✅ T004/IF13 — This bullet is the NixOS user form. `nix/ibus-sekka-engines-check.nix` and the VM use `i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ <package> ]; }` with the flake's `packages.x86_64-linux.default`, and both evaluate and build. The README/Cachix text that uses this form belongs to T006.
- ✅ T004/IF14 — Root `flake.nix` has input `ibus-sekka.url = "path:./ibus-sekka"`. `ibus-sekka-manual-check` and `ibus-sekka-engines-check` (`boot.isContainer = true`) take `ibus-sekka.packages.${system}.default`, and the CI step and the Verify substitute the subtree with `--override-input ibus-sekka "path:$tree/ibus-sekka"`.

Warnings (non-blocking):
- none

## Intent coverage

### SC3 — IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka がアイコン付きで出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。: pass
- ✅ Wave-1 portion only (T003/AC1–AC3). The packages and the install check that the SC relies on now exist. For the fc44 and fc45 `.rpm` and the Ubuntu `.deb`, fresh containers installed them through dnf or apt, and `check-installed.sh` confirmed: the engine, component, 0444 dictionary, icon and doc files are in place; `<exec>`/`<icon>` are existing absolute paths; ibus reads the component (ledger 5d67405, three "installs and ibus reads its component" lines).

  Not judged here: the release-page deb, the author's Ubuntu 26.04 walkthrough, the record, and the run in the public CI's Fedora container. T005, T007 and T008 own those in waves 2–3.
- ✅ E7 (held-out, `tools/tests/test_ibus_packaging.py`): the `test_E7_*` tests passed (`23 passed`, then `474 passed`), and the container install checks confirmed it at runtime: depends `ibus` only, `/usr/libexec/ibus-engine-sekka`, doc files under `/usr/share/doc/ibus-sekka/`.
- ✅ E8 (held-out, `tools/tests/test_ibus_packaging.py`): `test_E8_componentの版と公開URL` passed. The installed component's `<homepage>`/`<version>` and the absence of `sekka-workspace` were checked by `check-installed.sh` in all three images.
- ✅ E6 (held-out, T008 `tools/tests/test_ibus_manual_check.py`) and N4 (judgment, manual check only in a VM) belong to the T007/T008 manual check (waves 2–3). This wave adds nothing that touches them, and no host desktop setting was changed (packages were installed only in containers).

### SC4 — NixOS で ibus-sekka の flake のパッケージを `i18n.inputMethod.ibus.engines` に足すと、Sekka を選べる: ルート CI の nix ジョブが、サブツリーだけの木から ibus-sekka の flake を作り、それを `i18n.inputMethod.ibus.engines` に足した NixOS の構成を作る。手確認の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）は公開の flake のパッケージで 入れる形に変わる。: pass
- ✅ T004/AC1–AC4. The root CI nix job (run 51084826027, job 157739147319, step success) builds the flake from a `git archive HEAD ibus-sekka` tree, then builds `ibus-sekka-engines-check` (`i18n.inputMethod = { enable; type = "ibus"; ibus.engines = [ ibusSekka ]; }`) toplevel with that tree, and greps the package in its closure. The manual-check VM now gets the public flake package, and its drvPath evaluates.
- ✅ E9 (held-out, `tools/tests/test_ibus_flake.py`): `test_e9_root_ci_builds_from_subtree_alone` and `test_e9_root_ci_does_not_use_monorepo_libsekka_for_ibus` passed (491 passed). The isolated Verify built the subtree copy with no monorepo `libsekka/` path, and its toplevel closure contains `ibus-sekka-0.1.0`.
- ✅ N8 (judgment): `ibus-sekka/flake.nix` outputs only `packages.x86_64-linux.{default,ibus-sekka}`. There are no nixosModules or overlays, and nothing enables other modules or writes IBus settings (read in diff b751454; `test_flake_outputs_are_packages_only` passed).

### SC5 — エンジンが SIGTERM を受けて終わるとき、ユーザー辞書を保存する: 隔離した ibus-daemon の E2E で、語を登録した後に エンジンを SIGTERM で止めて起動し直すと、登録した語が次の変換の第1候補になる。: pass
- ✅ T002/AC1–AC3. An isolated-harness E2E registers 石火, sends SIGTERM through `restart_engine()`, and the new engine's first candidate is 石火 (ledger d04fcef, `1 passed`). The whole e2e-ibus suite passed (`329 passed`), and the root CI e2e-ibus job 157739147264 was a success.
- ✅ E10 (held-out, `e2e-ibus/test_sigterm_save.py`): the restart comes right after Enter with no other key press. PASSED.
- ✅ E11 (held-out, `ibus-sekka/src/shutdown.rs`): `signal_then_bus_closed_closes_once`, `bus_closed_then_signal_closes_once`, `two_signals_close_once` and `signals_exit_with_zero_even_after_a_bus_error` all print `ok` (94 passed).
- ✅ N5 (judgment): the new log lines are fixed text (`received SIGTERM`/`received SIGINT`/`cannot listen … ({e.kind()})`/`failed to save the user dictionary`). The E2E asserts that no typed, reading or word strings appear in the daemon log. The signals use `async-signal`'s safe API, and no `unsafe` was added to `ibus-sekka/src`.

### SC6 — `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを 書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。: pass
- ✅ Wave-1 portion only (T001/AC1–AC3, plus T003's package-content checks). The `tools/mirror.sh` prefix, the `bump_version.py` ibus-sekka branch, the libsekka branch rewriting `ibus-sekka/Cargo.lock`, and the mirror-prefix and package-content tests are present and green (ledger 6ba4ae0 `81 passed`/`463 passed`; 5d67405 `474 passed`; root CI tools job 157739147224 success). Not judged here: `PUBLISHING.md` (T007), the public ci/nix/release shape tests (T005), and the ja/en pair tests (T006).
- ✅ E12 (held-out, `tools/tests/test_bump_version.py`): the `test_e12_*` tests passed: own-version-only, libsekka with and without the flake, both, rejects without changes, mismatched own versions, and real-tree patterns matching once.
- ✅ E13 (held-out, `tools/tests/test_bump_version.py`; mirror part in `tools/tests/test_mirror.py`): the `test_e13_*` tests and the ibus-sekka prefix push test passed.
- ✅ N6 (judgment): `git diff --stat d3b9f69 HEAD -- libsekka/src e2e fcitx5-sekka windows-sekka .github/ci/e2e.sh` shows only the 1-line `windows-sekka/Cargo.lock` version change, which C1 allows.

### SC7 — ルート CI のジョブ（ibus-sekka・e2e-ibus・nix を含む）がすべて緑のまま。: pass
- ✅ Root CI run 51084826027 on draft PR #67 (`wip/m032-ci`, head 24993fe0dc7e08cf140e8cdb16bc53b02e73540d, which contains all four wave-1 landings) concluded `success`, with all 12 jobs successful. I re-read the jobs with `gh run view`:
  - ibus-sekka 157739146590
  - e2e-ibus 157739147264
  - nix 157739147319
  - tools 157739147224
  - libsekka 157739147310
  - libsekka-windows 157739147307
  - master-dict-windows 157739146997
  - e2e 157739147321
  - commitlint 157739147332
  - tsf-host 157739832897
  - windows-sekka 157739832898
  - fcitx5-sekka 157739981316

  E14 and N7 are dismissed.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - `e2e-ibus/test_word_registration.py:20` and `e2e-ibus/test_config.py:30` still say the engine does not catch SIGTERM, which is now false. They are outside the wave-1 file scopes; fix them in a later task that touches e2e-ibus.
  - T002's fail-before property rests on the log assertion, because sled's background flush can make the candidate check pass on the old engine.
