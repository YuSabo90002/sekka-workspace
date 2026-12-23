# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

Inspection mode: immutable patch. The brief supplied one verify sidecar checked out at reviewed HEAD 8baabd725d09fdb51c9c6ddf422cc049c03e4571. I read each landing commit with `git show` and checked its identity:

- T006 lands as 81eb439. Its parent is faac103, which equals the task `base`.
- T007 lands as b1d15a7. Its parent is 6357386, which equals the task `base`.
- T005 lands as 6357386. Its parent is 0ed6b9f, not the recorded `base` faac103. The alternative identity holds: `git diff --stat faac103 0ed6b9f -- ibus-sekka/.github tools/tests/test_ibus_public_workflows.py` is empty, so T005's patch applied at `base` gives the same blobs as the landing commit.

Commits after b1d15a7 up to HEAD (6c0d4fe, 8baabd7) touch only `.project/build/verify-ledger.jsonl` and `.project/STATE.md`. No later commit changes any T005 or T006 file (`git diff --stat 6357386 b1d15a7` over those paths is empty).

Verify evidence is the orchestrator's isolated reruns, recorded in each task Log and in `.project/build/verify-ledger.jsonl`. The ledger has entries for 81eb439 (T006) and b1d15a7 (T007). T005 has a task Log entry from sidecar `task-t005-verify`. All three exited 0. I did not re-run any Verify command.

Each task file changes only `status`/`agent`/`base` plus appended Log entries. Each commit changes only paths in that task's `files`.

## T005 — 公開 ibus-sekka の ci・release・nix の workflow と release-notes を書き、版の照合・パッケージ・新しいコンテナでの入れた確かめ・SHA256SUMS・Cachix の形を検査で縛る: pass

- ✅ T005/AC1 — Release job order and E3 are in place:
  - `release.yml` has `check-version` with no `needs`. `packages` needs `check-version`, `install-check` needs `packages`, and `release` needs `[packages, install-check]`.
  - The `check-version` run compares `TAG` with the `[package]` version of `Cargo.toml` and with `<version>` in `data/sekka.xml.in`. It prints `::error::` and exits 1 before anything is built. The comment says only a new tag can fix a mismatch.
  - `tools/tests/test_ibus_public_workflows.py` checks this with `test_release_job_order` and `test_e3_check_version_gates_every_build`. It also runs the step in a temporary tree: `test_e3_check_version_passes_matching_tag`, `..._fails_other_tag`, `..._fails_component_mismatch` and `test_e3_concrete_example` (v0.1.0 passes, v0.1.1 fails).
  - T005 Log, orchestrator Verify: `test_ibus_public_workflows.py` 31 dots, `522 passed`, exit 0.
- ✅ T005/AC2 — E4: the `release` job uses `softprops/action-gh-release@v3` with `fail_on_unmatched_files: true`. It has `concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }`. It is the only job with `contents: write`; the workflow default is `contents: read`. `test_e4_rerun_updates_the_same_release` and `test_release_permissions` are in the passing set.
- ✅ T005/AC3 — E5 holds for both ci and release:
  - In `ci.yml`, `cargo update --workspace` is the first cargo step. Then `cargo metadata --locked` asserts that the `sekka` source starts with `git+https://github.com/YuSabo90002/libsekka?tag=v`, and fmt, clippy, build and test follow with `--locked`.
  - Release builds only through `packaging/build-packages.sh`, which runs `cargo update --workspace` (line 144) before `cargo build --release --locked` (line 147).
  - Neither workflow refers to `.cargo/config.toml` or `[patch]`.
  - `test_e5_*` (four tests) passed.
- ✅ T005/AC4 — The remaining release, ci and nix shape checks pass:
  - ci triggers are `push` to `[master]`, `tags: ["v*"]`, and `pull_request` to `[master]`.
  - The packages matrix has exactly `ubuntu:26.04`, `fedora:44` and `fedora:45`.
  - `install-check` runs in a fresh `container: ${{ matrix.image }}`. It downloads the artifacts, asserts exactly one matching glob, and runs `bash packaging/check-installed.sh`. It is in `release.needs`.
  - The release attaches `dist/*.deb`, `dist/*.rpm` and `dist/SHA256SUMS`, which comes from `sha256sum -- *.deb *.rpm`.
  - In `nix.yml`, `sh bin/check_libsekka_tag.sh` runs before the Nix install and build. It uses cachix `name: sekka` with `skipPush: ${{ github.event_name == 'pull_request' }}`, and the token appears only in `authToken`.
  - The covering tests are `test_ci_triggers`, `test_release_packages_matrix`, `test_release_install_check_in_fresh_container`, `test_release_attaches_packages_and_sums`, `test_nix_cachix_and_order`, `test_token_only_in_auth_token` and `test_release_notes_contents`. The whole `tools/tests` run reports `522 passed`.
- ✅ T005/IF1, T005/IF2, T005/IF3, T005/IF4, T005/IF5, T005/IF6 — These are consumed from T003 (C2):
  - `packages` runs `bash packaging/build-packages.sh dist` in the three images.
  - `install-check` runs `bash packaging/check-installed.sh <one file>` in a fresh container of the same image, using the per-image globs `*.ubuntu26.04_amd64.deb`, `*.fc44.x86_64.rpm` and `*.fc45.x86_64.rpm`.
  - `release-notes.md` lists the C2 install paths and file names.
  - IF3 (the SKK-JISYO pin) and IF6 (`tools/ibus_packages.sh`) are unchanged and not used by the workflows.
- ✅ T005/IF7, T005/IF8, T005/IF9, T005/IF10 — These are consumed from T004 (C3):
  - `nix.yml` builds `.#default` and checks `libexec/ibus-engine-sekka`, the component, the icon, `LICENSE`, `DICTIONARY` and the dictionary mode 444. It also checks that `<exec>` and `<icon>` are the store's absolute paths, and it runs `sh bin/check_libsekka_tag.sh` first.
  - IF9 (the NixOS user form) and IF10 (the root flake) are not touched by T005.
- ✅ T005/IF11 — The workflow names and triggers match C4:
  - `ci.yml` is `name: CI`, with master push, `v*` push and a PR to master, and uses update-then-`--locked`.
  - `release.yml` is `name: Release`, runs on `v*` tags only, and has the job order `check-version` → `packages` → `install-check` → `release`.
  - `nix.yml` is `name: Nix`, with master push, `v*` push and `pull_request`. It pushes to Cachix `sekka`, except on PRs, using `secrets.CACHIX_AUTH_TOKEN`.
- ✅ T005/IF12 — The release matches C4:
  - The release name is `ibus-sekka ${{ github.ref_name }}`, which gives `ibus-sekka v<版>`.
  - The body comes from `body_path: .github/release-notes.md`.
  - The attachments are exactly the deb, the two rpm files and `SHA256SUMS`.
  - A re-run updates the existing release and replaces attachments with the same name. The comment cites `overwrite_files` defaulting to true.

Warnings (non-blocking):
- `.project/build/verify-ledger.jsonl` has no entry for commit 6357386. Commit 6c0d4fe's message says "Tasks: T005, T007", but it adds only the b1d15a7 (T007) line. T005's Verify evidence is its task Log entry (sidecar `task-t005-verify`, exit 0, `522 passed`). That entry is valid wave evidence, but the ledger record is incomplete.
- The public workflows have not yet run on GitHub. Their actual green results are T008's evidence (H3). This review judges shape and static tests only, which is what T005's criteria ask for.

## T006 — ibus-sekka の日英の README と docs/usage の日英（fcitx5 版への参照を公開 URL に）を書き、日英の組と README の中身を検査で縛る: pass

- ✅ T006/AC1 — E1: `tools/tests/test_docs_pairs.py:22` reads `SUBTREES = ["libsekka", "fcitx5-sekka", "windows-sekka", "ibus-sekka"]`. Line 24 adds `"ibus-sekka/docs/manual-check.md"` to `JA_ONLY`, and the rules themselves are unchanged. The ledger for 81eb439 shows `test_docs_pairs.py` passing in the targeted run and in the whole run (`515 passed`, exit 0). The Verify also ran `grep -q "\"ibus-sekka\""` on the test file.
- ✅ T006/AC2 — E2: `ibus-sekka/docs/usage.md` now links `https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`. The second link has `#sands-と-sticky-shift`, and `fcitx5-sekka/docs/usage.md:225` is `### SandS と sticky shift`. `usage.en.md` links the public `usage.en.md` with `#sands-and-sticky-shift`, which matches `fcitx5-sekka/docs/usage.en.md:267`. `grep -rn '\.\./\.\./'` over both READMEs and both usage docs returns nothing. The Verify's negative grep and its `grep -qF` of the public URL passed, and `test_ibus_usage.py` reports 7 passed.
- ✅ T006/AC3 — Both READMEs (`ibus-sekka/README.md` and `README.en.md`) carry the full set, and the tests are green:
  - They have the release page URL, the deb and rpm table with the three file-name forms, `sha256sum -c --ignore-missing SHA256SUMS`, and `apt install`/`dnf install`.
  - The NixOS flake input `github:YuSabo90002/ibus-sekka` is shown with `i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ … ]; }`.
  - The Cachix section points to the page's key rather than printing it.
  - "Adding the input source" uses GNOME Settings or `ibus-setup`. "Uninstalling" removes the source, then runs `apt remove`/`dnf remove` or removes it from the NixOS engines, and notes that the user dictionary and config stay.
  - Both link the matching usage doc, and only the JA README links `docs/manual-check.md`.
  - The license section has GPL-3.0-or-later with `LICENSE`, GPL-2.0-or-later with `DICTIONARY`, and `/usr/share/doc/ibus-sekka/`. `ibus-sekka/LICENSE` and `ibus-sekka/DICTIONARY` exist.
  - A grep for `ibus-daemon --replace|dconf|gsettings` over both READMEs and both usage docs returns nothing.
  - `test_ibus_readme.py` reports 14 passed, and the whole run reports `515 passed`.
- ✅ T006/IF1, T006/IF2, T006/IF3, T006/IF4, T006/IF5, T006/IF6 — These are consumed from C2. The README install paths are `/usr/libexec/ibus-engine-sekka`, `/usr/share/ibus/component/sekka.xml`, `/usr/share/ibus-sekka/master-dict.db` and `/usr/share/ibus-sekka/icons/ibus-sekka.svg`, with docs in `/usr/share/doc/ibus-sekka/`. The file names are `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb` and `ibus-sekka-<版>-1.fc4{4,5}.x86_64.rpm`. The SKK-JISYO pin is cited as `packaging/build-packages.sh` and `flake.nix`. The build and check scripts are not used here.
- ✅ T006/IF7, T006/IF8, T006/IF9, T006/IF10 — These are consumed from C3. The README describes `packages.x86_64-linux.default` with `meta.isIbusEngine`. Its NixOS form matches IF9 (`ibus-sekka.packages.x86_64-linux.default` in `ibus.engines`), and Cachix is `https://sekka.cachix.org` with no key value. IF8 and IF10 are not touched.

Warnings (non-blocking):
- none

## T007 — PUBLISHING.md に ibus-sekka の公開（初回公開・secret・タグ・2回目以降・版の運用）を足し、手順書に Ubuntu 26.04 の仮想環境でリリースの deb を入れて全行を打つ M032 の節と記録欄・作者の返答の形を足す: pass

- ✅ T007/AC1 — `ibus-sekka/docs/manual-check.md` adds `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` between `## 外す手順` and `## 記録欄`. It has six subsections:
  - The VM setup keeps everything under `~/.cache/sekka-ubuntu-vm/`, outside the repo. It downloads the ISO and `SHA256SUMS` from releases.ubuntu.com with a `sha256sum -c` gate, and gives the `qemu-img` and `qemu-system-x86_64` commands.
  - Host exchange uses a 9p shared folder.
  - The pre-install settings record the input sources, `pgrep` for ibus and fcitx5, and the versions.
  - The deb install step does the release download, `sha256sum -c` and `apt install`, then the dictionary check through `/proc/…/maps`.
  - The table has 5 columns. It starts with `M032-PK-1`, `M032-PK-2` and `M032-IC-1`, followed by `M032-` plus all 20 ids of the base `## 確認の表` in the same order (`E9-1` … `M031-NT-1`, confirmed by extracting the base table's ids).
  - The removal step has 4 items.

  `### M032 の記録` and `#### 作者の返答の形` follow. The ledger for b1d15a7 shows `test_ibus_manual_check.py` passing, the `## M032…` and `### M032 の記録` greps passing, and `563 passed`. The N4 check (`dconf`, `gsettings`, `--replace`, `.config/ibus(?!-sekka)`) is in that file at lines 198–207.
- ✅ T007/AC2 — `PUBLISHING.md` adds the table row `ibus-sekka/` → `YuSabo90002/ibus-sekka` and the count "4つ". It adds `## ibus-sekka の初回公開` with these points:
  - Create an empty repo.
  - Register `gh secret set CACHIX_AUTH_TOKEN` through stdin.
  - Add the `ibus-sekka-public` remote and fetch with `git fetch --no-tags`.
  - Make the root commit with `git commit-tree HEAD:ibus-sekka`, then use `pub/ibus-sekka` and `mirror/ibus-sekka`.
  - Push `pub/ibus-sekka:refs/tags/v<版>` only after CI and Nix are green.
  - A note covers the local-tag collision, and the text says `git subtree split --onto` is not used.

  The diff also adds the ibus-sekka entries for 2回目以降 (`tools/mirror.sh ibus-sekka --push`), 版の運用, the version-bump example and bullet, steps 9–11 of 公開の順序, and the three-workflow description. `test_ibus_publishing.py` reports 7 passed, the Verify greps passed, and the whole run reports `563 passed`.
- ✅ T007/AC3 — C2 is applied:
  - `CLAUDE.md` changes 1 line: the table row now ends in 「公開ミラーあり」.
  - The constitution changes 4 lines: the 基本方針 parenthetical, the ibus-sekka bullet (now naming `YuSabo90002/ibus-sekka`), the tree comment, and the version line, which becomes `**Version**: 6.6.1 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-22`.

  The Verify's negative grep for 「M032 で立ち上げる予定|公開ミラーは M032」 and its two `numstat` equality checks against d3b9f69 (1/1 and 4/4) passed. The text changes are clarifications, so PATCH matches C2.
- ✅ T007/IF1, T007/IF2, T007/IF3, T007/IF4 — These are consumed from C1. PUBLISHING.md names the `ibus-sekka-public` remote, `pub/ibus-sekka`, `mirror/ibus-sekka` and `tools/mirror.sh ibus-sekka --push`. It describes `bump_version.py ibus-sekka [X.Y.Z] [--libsekka X.Y.Z]`, which rewrites the three own-version places, the Cargo tag and the flake.nix input, and deletes flake.lock. It notes that `bump_version.py libsekka` also rewrites `ibus-sekka/Cargo.lock`. The v0.19.1 tag premise is stated.
- ✅ T007/IF5, T007/IF6, T007/IF7, T007/IF8, T007/IF9, T007/IF10 — These are consumed from C2:
  - The manual-check row `M032-PK-2` lists the six C2 paths and expects `-r--r--r--` for the dictionary.
  - It expects `<exec>` to be `/usr/libexec/ibus-engine-sekka --ibus` and `<icon>` to be `/usr/share/ibus-sekka/icons/ibus-sekka.svg`, with `ibus` as the only dependency.
  - The deb name is `ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb`.
  - The pin and the scripts are unchanged.
- ✅ T007/IF11, T007/IF12, T007/IF13, T007/IF14 — These are consumed from C3. PUBLISHING.md covers rebuilding `ibus-sekka/flake.lock` with `nix flake lock ./ibus-sekka` and `sh bin/check_libsekka_tag.sh`. The flake and root-flake shapes are unchanged.
- ✅ T007/IF15, T007/IF16 — These are consumed from C4. PUBLISHING.md describes `CI`, `Release` (`check-version` → `packages` → `install-check` → `release`) and `Nix`. It lists the four attachments with their exact names, the release name `ibus-sekka v<版>`, the page URL and re-run idempotency. All of this matches T005's files.
- ✅ T007/IF17 — The M032 table header is `| id | 手順 | 期待 | 合否 | 備考 |`. Its rows are `M032-PK-1`, `M032-PK-2`, `M032-IC-1`, then `M032-E9-1` … `M032-M031-NT-1` in base order, with the 合否 and 備考 cells empty.
- ✅ T007/IF18 — `### M032 の記録` has the 16 listed fields, one per line and in the listed order, with empty values.
- ✅ T007/IF19 — `#### 作者の返答の形` is a fenced `text` block. It has one `<id>: 合否= / 備考=` line for each of the 23 M032 ids, followed by the 16 record fields.

Warnings (non-blocking):
- The QEMU commands in the M032 section (the `qemu-img create`, the install boot with `-virtfs … mount_tag=sekka-shared` and the 9p mount) have not been run. The author's H4 walkthrough is their first real test, and a broken step there will show up as a 否 row or a note that T008 copies.
- `### M032 の記録` tells the author to paste into 「milestone の PR のコメント」. PLAN H4 and the Surface contract say to paste into the `wip/m032-ci` draft PR. T008's brief should name whichever PR the comment actually lands on.
- `CLAUDE.md` and the constitution now say the ibus-sekka mirror is published, but the first publication happens at H3, after this review. INTENT C2 accepts this. If H3 slips past the milestone PR, the text would be early.

## Intent coverage

### SC1 — 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ 節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の 入れ方）・入力ソースへの足し方・消し方・使い方の文書（`docs/usage.md` と `docs/usage.en.md`）への案内・ライセンス （GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。: pass
- ✅ This covers only the wave-2 portion (T006/AC1–AC3). Both READMEs exist in the subtree with identical structure: E1 pair checks pass (`test_docs_pairs.py`, ledger 81eb439 `515 passed`). They carry the release and `SHA256SUMS` steps, NixOS flake, add, remove, usage links and both license notices (`test_ibus_readme.py` 14 passed). What remains is the public GitHub page (publication H3 and T008/AC1), which this review does not judge.
- ✅ E1 (held-out, `tools/tests/test_docs_pairs.py`): `ibus-sekka` is in `SUBTREES` and `ibus-sekka/docs/manual-check.md` is in `JA_ONLY`. The README and usage pairs pass the heading, table, code-block, switch-link and relative-link checks (ledger 81eb439, exit 0).
- ✅ E2 (held-out, `tools/tests/test_ibus_usage.py`): usage.md links the public fcitx5-sekka URL, and no `../../fcitx5-sekka/` remains anywhere in the README or docs pairs. Verify's negative grep passed, and `test_ibus_usage.py` reports 7 passed.
- ✅ N1 (judgment): both license sections name GPL-3.0-or-later (`LICENSE`) and GPL-2.0-or-later (`DICTIONARY`). Install and removal use only the input-source settings UI (GNOME Settings or `ibus-setup`) and the package manager or NixOS engines. Neither README nor either usage doc mentions `ibus-daemon --replace`, `dconf` or `gsettings`, which I checked by grep.

### SC2 — 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・ 45）と `SHA256SUMS` がある。公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで 公開 libsekka のタグへの git 依存だけで、fmt・clippy・build・test とパッケージの作成を通して緑。: pass
- ✅ This covers only the wave-2 portion (T005/AC1–AC4). The public `CI`, `Release` and `Nix` workflows exist with the required triggers, job order, version gate, three-image packaging, fresh-container install check, `SHA256SUMS` and Cachix shape, and they do not use the monorepo `[patch]`. `test_ibus_public_workflows.py` is green (T005 Log `522 passed`). What remains is the real Release `v0.1.0` and the green public runs (H3 and T008/AC2), which this review does not judge.
- ✅ E3 (held-out, `tools/tests/test_ibus_public_workflows.py`): `check-version` comes first and has no `needs`. Running it in a temporary tree gives v0.1.0 → 0, v0.1.1 → non-zero, and a component-only mismatch → non-zero.
- ✅ E4 (held-out, same file): `softprops/action-gh-release@v3`, `fail_on_unmatched_files: true`, and concurrency group `release-${{ github.ref }}` with `cancel-in-progress: false` are all asserted.
- ✅ E5 (held-out, same file): `cargo update --workspace` comes before every `--locked` step in ci and inside `build-packages.sh`, and there is no `.cargo/config.toml` or `[patch]` reference. The monorepo `ibus-sekka/Cargo.lock` is untouched by T005.
- ✅ N2 (judgment): the packages ship `LICENSE` and `DICTIONARY` under `/usr/share/doc/ibus-sekka/` (C2, verified at wave 1). `ibus-sekka/LICENSE` and `ibus-sekka/DICTIONARY` exist at the subtree root, which becomes the public repo root. `release-notes.md` states both licenses.
- ✅ N3 (judgment): this is the wave-2 part only. PUBLISHING.md publishes only `git commit-tree HEAD:ibus-sekka`, checks `git ls-tree` for the absence of `.project/`, `tools/` and `nix/`, and forbids `git subtree split --onto`. The public history itself is checked after H3.

### SC3 — IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka がアイコン付きで出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。: pass
- ✅ This covers only the wave-2 portion (T007/AC1). The Ubuntu 26.04 procedure now exists:
  - The deb comes from the release page and is checked with `sha256sum -c`.
  - `M032-IC-1` checks that Sekka is listed with its icon.
  - The table re-runs all M029–M031 rows under `M032-` ids, followed by the record fields and the reply form.

  `release.yml`'s `install-check` covers the rpm part (fresh fedora:44 and fedora:45 containers running `check-installed.sh`, T005/AC4). What remains is the author's walkthrough and record (H4 and T008/AC3) and the public Fedora run (H3), which this review does not judge.
- ✅ E6 (held-out, owned by T008, `tools/tests/test_ibus_manual_check.py`): T007 added the 16 record fields, the separate pre-install and removal items, and the reply form that E6 needs. The current tests check their presence (ledger b1d15a7). The filled record is T008's.
- ✅ E7 (held-out, `tools/tests/test_ibus_packaging.py`): unchanged since wave 1, and still green in `563 passed`. Row `M032-PK-2` re-checks the same paths, mode and `<exec>`/`<icon>` on the real Ubuntu install.
- ✅ E8 (held-out, `tools/tests/test_ibus_packaging.py`): unchanged since wave 1 and green. `check-version` additionally ties the component `<version>` to the tag.
- ✅ N4 (judgment): the manual check runs only inside a QEMU VM whose image, ISO and shared folder are under `~/.cache/sekka-ubuntu-vm/`. The host only builds, starts and deletes them. The procedure records the pre-install input sources and framework and has a 4-item removal that deletes the whole directory. `test_ibus_manual_check.py` forbids `dconf`, `gsettings`, `--replace` and `.config/ibus` (other than `ibus-sekka`), and it passed.

### SC6 — `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを 書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。: pass
- ✅ PUBLISHING.md now has the ibus-sekka branch (T007/AC2, `test_ibus_publishing.py` 7 passed). This completes the SC6 parts left open at wave 1:
  - the public ci, nix and release shape tests (`test_ibus_public_workflows.py`, T005);
  - the ja/en pair checks (`test_docs_pairs.py` with `ibus-sekka`, T006).

  The `mirror.sh`, `bump_version.py`, mirror-prefix and package-content tests from wave 1 are unchanged. The whole `tools/tests` run reports `563 passed` (ledger b1d15a7), and root CI's tools job 157759936612 succeeded in run 51090780275.
- ✅ E12 and E13 (held-out, `tools/tests/test_bump_version.py`; mirror part in `tools/tests/test_mirror.py`): this wave does not change them, and they are green in the `563 passed` run.
- ✅ N6 (judgment): `git diff --stat d3b9f69 HEAD -- libsekka/src e2e fcitx5-sekka windows-sekka .github/ci/e2e.sh` shows only the 1-line `windows-sekka/Cargo.lock` change allowed by C1. Wave 2 touches none of those paths.
- ✅ CI context, though SC7 is not owned by a wave-2 task: root CI run 51090780275 on draft PR #67 at head 6c0d4fe, which contains all three wave-2 landings, concluded `success`, and all 12 jobs succeeded. I re-read it with `gh run view`.

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - The ledger has no entry for T005 (6357386), although 6c0d4fe's message names T005. The T005 task Log entry carries the isolated Verify (exit 0, 522 passed).
  - `ibus-sekka/docs/manual-check.md` `### M032 の記録` says to paste into the milestone PR, but PLAN H4 says the `wip/m032-ci` draft PR. T008's brief should name the PR that actually gets the comment.
  - Public workflows (H3) and the QEMU steps (H4) are unexercised until the author runs them. Their first runs are the evidence for SC2 and SC3.
  - These wave-1 warnings are still open: the stale SIGTERM docstrings at `e2e-ibus/test_word_registration.py:20` and `e2e-ibus/test_config.py:30`.
