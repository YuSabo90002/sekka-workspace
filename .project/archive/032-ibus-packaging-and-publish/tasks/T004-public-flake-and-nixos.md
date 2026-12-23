---
id: T004
title: 公開 ibus-sekka の flake（公開 libsekka v0.19.1 の入力で単独に作る）を足し、ルートの flake と手確認の仮想環境をそのパッケージに替え、ルート CI の nix ジョブでサブツリーだけの木から flake と engines に足した NixOS の構成を作る
wave: 1
deps: [T001, T003]
status: done
agent: build_T004
base: 0b4a35a34d3032401f602868eae24a5ba10f212d
worktree: null
task_branch: null
files:
  - ibus-sekka/flake.nix
  - ibus-sekka/flake.lock
  - ibus-sekka/bin/check_libsekka_tag.sh
  - flake.nix
  - flake.lock
  - nix/ibus-sekka-dev.nix
  - nix/ibus-sekka-manual-check-vm.nix
  - nix/ibus-sekka-engines-check.nix
  - .github/workflows/ci.yml
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_flake.py
  - tools/tests/test_public_workflows.py
  - tools/tests/test_ibus_manual_check.py
---

# T004 — 公開 ibus-sekka の flake（公開 libsekka v0.19.1 の入力で単独に作る）を足し、ルートの flake と手確認の仮想環境をそのパッケージに替え、ルート CI の nix ジョブでサブツリーだけの木から flake と engines に足した NixOS の構成を作る

## Context

INTENT SC4: NixOS で ibus-sekka の flake のパッケージを `i18n.inputMethod.ibus.engines` に足すと Sekka を選べる。ルート CI の nix ジョブがサブツリーだけの木から flake を作り、それを engines に足した NixOS の構成を作る。手確認の仮想環境は公開 flake のパッケージで入れる形に変わる（E9: モノレポの path の libsekka に頼らない）。今は手確認用の `nix/ibus-sekka-dev.nix`（ルートの flake の `packages.ibus-sekka-dev`）が、ルートの `.cargo/config.toml` の `[patch]` と `ibus-sekka/Cargo.lock` の path の `sekka` の項で、モノレポの木から作っている（evidence-codebase.md）。公開 flake はミラーの木に `[patch]` が無いので、そのままでは作れない（SYNTHESIS wave-1 blocker (2)）。PLAN.md「決めたこと」の主案: 入力 `libsekka`（`github:YuSabo90002/libsekka/v0.19.1`、fcitx5-sekka の flake と同じ形）の源の木を、ビルドの中で書く `[patch]` で差し込み、`cargoLock.lockFile = ./Cargo.lock` の vendoring は path の項を取りに行かない。Cachix の push は公開の `nix.yml`（T005）が行い、ルート CI は push しない。この task は T001（タグ）・T003（component の雛形・アイコン・辞書の告知・SKK-JISYO.L の固定）の land と H1（公開 libsekka v0.19.1）の後に走る。

## Approach

- `ibus-sekka/flake.nix`（コメントは英語）: 入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";`（この1行の形は T001 の `bump_version.py` が書き換える）と `nixpkgs.follows = "libsekka/nixpkgs";`。出力は `packages.x86_64-linux.default` と `packages.x86_64-linux.ibus-sekka`（同じもの）だけ。nixosModules・overlay・ほかのモジュールの有効化・IBus の設定の書き換えなど、利用者が engines に足す以外の副作用を持たせない（N8）。版は `Cargo.toml` から読む（二重に書かない）。`rustPlatform.buildRustPackage` で、ソースは `lib.cleanSource ./.` など公開の木だけ。`sekka` の git 依存は、入力 `libsekka` の源の木への `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "…" }` をビルドの中（`postPatch` や cargo の設定）で書いて差し込む（`Cargo.lock` の `sekka` の項は path の項のままで合う。版は入力のタグの `Cargo.toml` の 0.19.1）。`outputHashes` は path の項に使えないので頼らない。辞書は入力の `packages.x86_64-linux.default` の `bin/sekka-dict-tool` で、T003 の `ibus-sekka/packaging/build-packages.sh` と同じ commit・SHA256 の SKK-JISYO.L（fixed-output fetch）から作る。出力の置き場所は T003 の Interface contract（`/usr` を `$out` に読み替え）、component は `@ENGINE_EXEC@` と `@ENGINE_ICON@` を `$out` の絶対パスに置き換えたもの、`env.IBUS_SEKKA_DATADIR = "$out/share"`、`meta.isIbusEngine = true`、`meta.homepage` は公開 URL、license は gpl3Plus と gpl2Plus。`DICTIONARY` と `LICENSE` を `$out/share/doc/ibus-sekka/` に入れる。単体テストは CI が持つので `doCheck = false` でよい。
- `ibus-sekka/flake.lock`: `nix flake lock ./ibus-sekka` で作ってコミットの対象にする（H1 で公開 libsekka v0.19.1 が在る）。
- `ibus-sekka/bin/check_libsekka_tag.sh`（fcitx5-sekka の同名のスクリプトと同じ役目、POSIX sh、ibus-sekka の根から走る）: `Cargo.toml` の依存の行のタグ、`flake.nix` の入力のタグ、`flake.lock` の `nodes.libsekka.original.ref` の3つが同じなら 0、違えば理由を出して 0 以外（lock が無いときも 0 以外）。公開の `nix.yml`（T005）がビルドの前に呼ぶ。
- ルートの `flake.nix`: 入力 `ibus-sekka.url = "path:./ibus-sekka";` を足し、`nixosConfigurations.ibus-sekka-manual-check` の engines をその入力の `packages.x86_64-linux.default` にする（`specialArgs` で渡す）。CI 用の小さな構成 `nixosConfigurations.ibus-sekka-engines-check`（`nix/ibus-sekka-engines-check.nix`: `boot.isContainer = true`、`i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ <公開 flake のパッケージ> ]; }`、`system.stateVersion`）を足す。`packages.ibus-sekka-dev` と `nix/ibus-sekka-dev.nix` は使われなくなるので消す（憲章「デッドコード」）。devShell は変えない。`flake.lock` は新しい入力の分だけ変わる。相対の `path:` の入力が評価できない・lock が木の変更のたびに変わるなど主案が通らないときは、NEEDS-ORCHESTRATOR で止まり、替えの組み方を諮る（黙ってモノレポの libsekka に戻さない）。
- ルート CI（`.github/workflows/ci.yml`）の nix ジョブ: 既存のサブツリーだけの木の段（`git archive HEAD libsekka fcitx5-sekka`）は変えず、ibus-sekka の段を足す: `git archive HEAD ibus-sekka` の木で `nix build "path:$tree/ibus-sekka"`（公開 libsekka を入力で取る、モノレポの `libsekka/` の path に頼らない）と、`nix build .#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel --override-input ibus-sekka "path:$tree/ibus-sekka" --no-write-lock-file`、作った toplevel の閉包に ibus-sekka のパッケージが入っていることの確かめ、手確認の仮想環境の drvPath の評価。Cachix へは push しない。ジョブの名前の集合は変えない（E14、`tools/tests/test_public_workflows.py` の `test_root_ci_jobs` は変えずに通る）。`test_root_ci_nix_job` に ibus-sekka の段の検査を足す。コメントは英語。
- `ibus-sekka/docs/manual-check.md` の「準備 1」の package の説明（`ibus-sekka-dev`・`nix/ibus-sekka-dev.nix` の行）と準備 5 の `/nix/store/...-ibus-sekka-dev-0.1.0/...` の例を、公開 flake のパッケージ（`ibus-sekka-0.1.0`）に合わせて直す。記録欄の過去の記録（M029〜M031 の実の値）は変えない。M032 の節は T007 が足す。
- `tools/tests/test_ibus_manual_check.py`: `nix/ibus-sekka-dev.nix`・`packages.ibus-sekka-dev` を前提にする検査（`test_skkjisyo_pins_match_cmake`・`test_package_is_ibus_engine`・`test_root_flake_outputs` など）を、公開 flake（`ibus-sekka/flake.nix` の SKK-JISYO.L の固定が FetchSkkJisyo.cmake と同じ、`meta.isIbusEngine`、ルートの flake の入力 `ibus-sekka` と2つの nixosConfigurations）に合わせて直す。手順書の M029〜M031 の検査は変えない。
- `tools/tests/test_ibus_flake.py`（静的、ルート CI の tools-tests で走る）: E9 を縛る — 公開 flake の入力が `github:YuSabo90002/libsekka/v<Cargo.toml のタグの版>`、出力が packages だけ、`meta.isIbusEngine`、モノレポの外を参照しない（`../` や `.cargo/config.toml` を読まない）、SKK-JISYO.L の固定が `ibus-sekka/packaging/build-packages.sh` と同じ、ルート CI の nix ジョブが `git archive HEAD ibus-sekka` の木で flake と `ibus-sekka-engines-check` の toplevel を `--override-input ibus-sekka "path:$tree/ibus-sekka"` で作る、`nix/ibus-sekka-engines-check.nix` が engines に入力のパッケージを足す。
- flake の評価は Git に追跡されたファイルしか見ない。Verify はルートの flake を `.#` で評価するので、land の後の commit（追跡されたファイル）で通る。コーダーが land の前に確かめるときは、新しいファイルを `git add --intent-to-add` せず、サブツリーの写しを `path:` の URI で作る（`path:$PWD` でルートを丸ごと写すと `target/` まで写るので避ける）。コミットしない。試しのファイルと `result` の out-link を作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- C1: 公開の道具（T001 が定める。T004・T007 が使う） -->

- 公開リモートは `ibus-sekka-public`（`https://github.com/YuSabo90002/ibus-sekka.git`）、グラフト点のブランチは `pub/ibus-sekka`、公開した位置のタグは `mirror/ibus-sekka`。`tools/mirror.sh ibus-sekka [--messages <dir>] [--push]` で2回目以降を出す。
- `python3 tools/bump_version.py ibus-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]`: 自分の版は `ibus-sekka/Cargo.toml` の `[package]` の `version`・`ibus-sekka/data/sekka.xml.in` の `<version>X.Y.Z</version>` の1行・`ibus-sekka/Cargo.lock` の `name = "ibus-sekka"` の項の `version` を書き換える。`--libsekka` は `ibus-sekka/Cargo.toml` の1行 `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "vX.Y.Z" }` のタグと、ibus-sekka の公開 flake（flake.nix） があればその1行 `    libsekka.url = "github:YuSabo90002/libsekka/vX.Y.Z";` を書き換え、同じ所の flake.lock があれば消す。書き換えた・消したファイルを1行に1つ出して 0。誤りは何も書き換えずに 0 以外。
- `python3 tools/bump_version.py libsekka <X.Y.Z>` は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`windows-sekka/Cargo.lock` に加えて `ibus-sekka/Cargo.lock` の `name = "sekka"` の項の `version` を書き換える。
- この task の後の木: `ibus-sekka/Cargo.toml` の依存の行は `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }`、`[package]` に `repository`・`homepage` が `https://github.com/YuSabo90002/ibus-sekka`。`libsekka/Cargo.toml` の版は `0.19.1`。

<!-- C2: パッケージ・component・アイコン・辞書の告知（T003 が定める。T004・T005・T006・T007・T008 が使う） -->

- 入る先（deb・rpm 共通、Nix では `/usr` を `$out` に読み替える）: 実行ファイル `/usr/libexec/ibus-engine-sekka`、component `/usr/share/ibus/component/sekka.xml`、マスター辞書 `/usr/share/ibus-sekka/master-dict.db`（0444）、アイコン `/usr/share/ibus-sekka/icons/ibus-sekka.svg`、`/usr/share/doc/ibus-sekka/LICENSE`、`/usr/share/doc/ibus-sekka/DICTIONARY`。依存は `ibus` だけ。
- component の雛形 `ibus-sekka/data/sekka.xml.in`: `<exec>@ENGINE_EXEC@ --ibus</exec>`、`<engine>` の中の `<icon>@ENGINE_ICON@</icon>`、`<version>X.Y.Z</version>`（Cargo.toml の版）、`<homepage>https://github.com/YuSabo90002/ibus-sekka</homepage>`。作る側は `@ENGINE_EXEC@` を実行ファイルの絶対パス、`@ENGINE_ICON@` をアイコンの絶対パスに置き換える。アイコンの元は `ibus-sekka/data/icons/ibus-sekka.svg`、辞書の告知の元は `ibus-sekka/DICTIONARY`。
- SKK-JISYO.L の固定: `ibus-sekka/packaging/build-packages.sh` の行 `SKKJISYO_COMMIT="<40桁の16進>"` と `SKKJISYO_SHA256="<64桁の16進>"`（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` と同じ値）。
- `bash packaging/build-packages.sh <out-dir>`: ibus-sekka の根から、`ubuntu:26.04`・`fedora:44`・`fedora:45` の使い捨てのコンテナの中で root として走り、`<out-dir>` にちょうど1つ `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`（中の release は `1~ubuntu26.04`）か `ibus-sekka-<版>-1.fc<NN>.x86_64.rpm` を書く。`<版>` は Cargo.toml の `[package]` の `version`。
- `bash packaging/check-installed.sh <package-file>`: ibus-sekka の根から、同じイメージの新しいコンテナの中で root として走り、入れて確かめ、すべて合えば 0。
- `bash tools/ibus_packages.sh`: モノレポの根で、`SEKKA_CONTAINER_ENGINE`（docker か podman）で上の2つを3つのイメージで回す。

<!-- C3: 公開 flake とルートの NixOS の構成（T004 が定める。T005・T006・T007 が使う） -->

- `ibus-sekka/flake.nix`: 入力 `libsekka.url = "github:YuSabo90002/libsekka/v0.19.1";`・`nixpkgs.follows = "libsekka/nixpkgs";`。出力は `packages.x86_64-linux.default` と `packages.x86_64-linux.ibus-sekka`（同じ derivation、pname `ibus-sekka`、版は Cargo.toml、ストアのパスの名前は `ibus-sekka-<版>`）だけ。中身は `$out/libexec/ibus-engine-sekka`・`$out/share/ibus/component/sekka.xml`（`<exec>`・`<icon>` は `$out` の絶対パス）・`$out/share/ibus-sekka/master-dict.db`（0444）・`$out/share/ibus-sekka/icons/ibus-sekka.svg`・`$out/share/doc/ibus-sekka/LICENSE`・`$out/share/doc/ibus-sekka/DICTIONARY`、`meta.isIbusEngine = true`。`ibus-sekka/flake.lock` はコミットする。
- `ibus-sekka/bin/check_libsekka_tag.sh`: ibus-sekka の根から `sh bin/check_libsekka_tag.sh`。Cargo.toml の依存のタグ・flake.nix の入力のタグ・flake.lock の `nodes.libsekka.original.ref` が同じなら 0。
- NixOS の利用者の書き方: flake の入力 `ibus-sekka.url = "github:YuSabo90002/ibus-sekka";` と `i18n.inputMethod = { enable = true; type = "ibus"; ibus.engines = [ inputs.ibus-sekka.packages.x86_64-linux.default ]; };`。ビルドせずに入れるときの Cachix は `https://sekka.cachix.org`（公開鍵の値は書かず、Cachix のページの鍵を写すよう案内する、fcitx5-sekka と同じ）。
- ルートの flake: 入力 `ibus-sekka.url = "path:./ibus-sekka";`、`nixosConfigurations.ibus-sekka-manual-check`（手確認の仮想環境）と `nixosConfigurations.ibus-sekka-engines-check`（CI 用、`boot.isContainer = true`）の engines はその入力の `packages.x86_64-linux.default`。サブツリーだけの木は `--override-input ibus-sekka "path:$tree/ibus-sekka"` で差す。

## Intent coverage

- SC4
- SC7

## Acceptance criteria

1. SC4・E9（held-out、裁定は「ルート CI の nix ジョブは `git archive` などでサブツリーだけの木を作り、そこで ibus-sekka の flake のパッケージを作り、`i18n.inputMethod.ibus.engines` に足した NixOS の構成（`system.build.toplevel` など）を作る。モノレポの木の path の libsekka には頼らない。`tools/tests/` の CI と flake の形の検査で縛る」）: `tools/tests/test_ibus_flake.py` がルート CI の nix ジョブの ibus-sekka の段（`git archive HEAD ibus-sekka`・`nix build "path:$tree/ibus-sekka"`・`ibus-sekka-engines-check` の toplevel を `--override-input ibus-sekka "path:$tree/ibus-sekka"` で作る）と公開 flake の形（入力のタグが Cargo.toml と同じ、出力は packages だけ、`meta.isIbusEngine`、モノレポの外を読まない）を確かめて緑。
2. SC4: サブツリーだけの木（`ibus-sekka/` の中身だけ）で `nix build "path:<木>/ibus-sekka"` が通り、出力に `libexec/ibus-engine-sekka`（実行できる）・`share/ibus/component/sekka.xml`（`<exec>` が出力の `libexec/ibus-engine-sekka --ibus`、`<icon>` が出力の在るアイコン）・0444 の `share/ibus-sekka/master-dict.db` がある。その木を差した `nixosConfigurations.ibus-sekka-engines-check` の toplevel が作れ、閉包に `ibus-sekka-0.1.0` が入る。`sh bin/check_libsekka_tag.sh` が 0。
3. SC4: 手確認の仮想環境 `nixosConfigurations.ibus-sekka-manual-check` の engines が公開 flake のパッケージになり（vm の drvPath が評価でき）、`nix/ibus-sekka-dev.nix` と `packages.ibus-sekka-dev` が無い。`tools/tests/test_ibus_manual_check.py` が公開 flake と2つの構成に合わせた形で緑。
4. SC7: ルート CI のジョブの名前の集合は変わらず（`tools/tests/test_public_workflows.py` の `test_root_ci_jobs` が変更なしで緑）、`test_root_ci_nix_job` が既存の libsekka・fcitx5-sekka の段と新しい ibus-sekka の段を確かめて緑。Cachix へ push する段が無い。`tools/tests` の全体が緑。ルート CI の run の緑は `wip/m032-ci` の draft PR の run が証拠（PLAN.md Dependency notes「CI の証拠」）。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_flake.py tools/tests/test_public_workflows.py tools/tests/test_ibus_manual_check.py
(cd ibus-sekka && sh bin/check_libsekka_tag.sh)
test ! -e nix/ibus-sekka-dev.nix
python3 -m pytest -p no:cacheprovider tools/tests' && T="$(mktemp -d)" && git ls-files -co --exclude-standard ibus-sekka | tar -cf - -T - | tar -x -C "$T" && nix build "path:$T/ibus-sekka" --out-link "$T/pkg" && test -x "$T/pkg/libexec/ibus-engine-sekka" && test "$(stat -c %a "$T/pkg/share/ibus-sekka/master-dict.db")" = 444 && grep -qF "<exec>$(readlink -f "$T/pkg")/libexec/ibus-engine-sekka --ibus</exec>" "$T/pkg/share/ibus/component/sekka.xml" && test -f "$(sed -n "s|.*<icon>\(.*\)</icon>.*|\1|p" "$T/pkg/share/ibus/component/sekka.xml")" && nix build ".#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel" --override-input ibus-sekka "path:$T/ibus-sekka" --no-write-lock-file --out-link "$T/sys" && nix-store -qR "$T/sys" | grep -qE -- "-ibus-sekka-0\.1\.0$" && nix eval --raw ".#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath" --override-input ibus-sekka "path:$T/ibus-sekka" --no-write-lock-file && rm -rf "$T"
```

Heavy: yes

## Log

- 2026-12-22 — created by planner
- 2026-12-22 — build_T004: 公開 flake `ibus-sekka/flake.nix`（入力 libsekka v0.19.1・nixpkgs は libsekka/nixpkgs に follows、出力は packages の default と ibus-sekka だけ、postPatch で Cargo.toml に入力 libsekka の源の木への `[patch]` を足して offline で作る、SKK-JISYO.L は build-packages.sh と同じ固定、component は `<exec>`・`<icon>` の要素だけを `$out` の絶対パスに置換、meta.isIbusEngine）と `flake.lock`（サブツリーの写しで `nix flake lock`）、`bin/check_libsekka_tag.sh`（Cargo.toml・flake.nix・flake.lock の3つのタグ）を足した。ルートの flake に入力 `ibus-sekka.url = "path:./ibus-sekka"` を足し（lock は `path:./ibus-sekka` で narHash 無し、木の変更で lock は変わらない。主案は通った）、`ibus-sekka-manual-check` の engines を公開 flake のパッケージに、`ibus-sekka-engines-check`（nix/ibus-sekka-engines-check.nix、boot.isContainer）を足し、`packages.ibus-sekka-dev` と `nix/ibus-sekka-dev.nix` を消した。ルート CI の nix ジョブに ibus-sekka の段（git archive HEAD ibus-sekka → check_libsekka_tag → nix build path: → 中身の確かめ → engines-check の toplevel を --override-input で作り閉包にパッケージがあることの確かめ → manual-check の vm の drvPath の評価）を足した（ジョブ名は不変、Cachix なし）。tools/tests: test_ibus_flake.py を新設、test_public_workflows.py の test_root_ci_nix_job と test_ibus_manual_check.py を公開 flake に合わせた。手順書の準備 1・準備 5 を公開 flake のパッケージ（ibus-sekka-0.1.0）に直した（過去の記録は不変）。Verify（dispatch_driver verify、証拠ではない）: pass、exit 0（tools/tests 491 passed、toplevel の閉包に ibus-sekka-0.1.0、vm drvPath 評価）。注: 新しいファイルが Git に追跡されるまで、手元のルートでの `nix develop` は ibus-sekka/flake.nix が見えずに失敗する（land の後は解消）。
- 2026-12-22 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  .....                                                                    [ 80%]
  tools/tests/test_windows_dictionary.py ........                          [ 81%]
  tools/tests/test_windows_installer.py .........................          [ 86%]
  tools/tests/test_windows_public_workflows.py .....................       [ 91%]
  tools/tests/test_windows_publish.py ....                                 [ 91%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 491 passed in 3.94s ==============================
  /nix/store/lpry8ayxwj55llf6yqin8dx9vs72xli0-nixos-vm.drvwarning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.b8vZoz31w3/ibus-sekka?lastModified=1797950238&narHash=sha256-EwM67qbHqrVq/wfX0r3DH%2Bo2luUzWW9ItAeqxDqYQNY%3D' (2026-12-22)
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.b8vZoz31w3/ibus-sekka?lastModified=1797950238&narHash=sha256-EwM67qbHqrVq/wfX0r3DH%2Bo2luUzWW9ItAeqxDqYQNY%3D' (2026-12-22)
  ```
