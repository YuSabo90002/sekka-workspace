---
id: T004
title: flake のパッケージだけを読み込む隔離 fcitx5 で Kanji を漢字に変換して確定する E2E を足す
wave: 2
deps: [T001, T002]
status: done
agent: build_t004
base: 743d7622c42a58c8dec85d6463a8e9a14c70c3fb
worktree: null
task_branch: null
files:
  - e2e/conftest.py
  - e2e/test_nix_package.py
  - e2e/pytest.ini
  - .github/ci/e2e.sh
---

# T004 — flake のパッケージだけを読み込む隔離 fcitx5 で Kanji を漢字に変換して確定する E2E を足す

## Context

walking skeleton の終点。T001・T002 の flake でビルドしたパッケージだけを使った隔離 fcitx5（`e2e/conftest.py` の隔離ハーネス）で、Sekka を選んで `Kanji` + Ctrl-J を打つと 漢字 がプリエディットに出て、Enter で確定し、辞書はパッケージに入っているものが使われることを確かめる（INTENT SC3）。今のハーネスは `.sekka-prefix` 前提で、`isolated_env` が `XDG_DATA_DIRS=.sekka-prefix/share:…`・`FCITX_ADDON_DIRS=.sekka-prefix/lib64/fcitx5:…`・`LD_LIBRARY_PATH=.sekka-prefix/lib` を必ず設定し、`fcitx5_launcher` は `sekka_addon_fresh`（.sekka-prefix/lib64/fcitx5/sekka.so の mtime の鮮度検査）に無条件に依存し、`env_overrides` は `_OVERRIDABLE_ENV_VARS = ("XDG_DATA_DIRS", "XDG_DATA_HOME")` だけを許す（evidence-pitfalls）。`LD_LIBRARY_PATH` は RUNPATH より先に探されるので、`.sekka-prefix/lib` を残すと store の libsekka が黙って隠される（E5 の最も気づきにくい破り方）。SYNTHESIS の決定「flake のパッケージを使う E2E」は、既存の既定値（364 件が使う経路）を変えずに別のフィクスチャを足す形。この task は M015 の Project verify が通り既存の期待値が変わらないこと（SC8）も持つ。

## Approach

- 既存の `isolated_env`・`fcitx5_launcher`・`sekka_addon_fresh`・`_OVERRIDABLE_ENV_VARS`・`assert_isolation_invariants` の既定の挙動は変えない（`e2e/test_launcher_env_overrides.py`・`e2e/test_isolation_invariants.py` を含む既存の 364 件の期待値を変えない: SC8）。共通の起動処理を関数に切り出すのは可だが、既存のフィクスチャの引数・既定値・検査の順は保つ。
- 新しいフィクスチャ（名前は coder の判断）は SYNTHESIS の (1)〜(6) に従う: (1) テストの中で、リポジトリの根を cwd にして `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link --print-out-paths` を走らせて store path を得る（鮮度は mtime でなく store path の同一性で担保し、`sekka_addon_fresh` を使わない。store の mtime は常に 1 なので mtime の検査は必ず落ちる）。(2) 起動する fcitx5 本体はパッケージと同じ nixpkgs のもの（`nix build --inputs-from ./libsekka nixpkgs#fcitx5 --no-link --print-out-paths` の `bin/fcitx5`）で、dev shell の fcitx5 5.1.16 は使わない。(3) `FCITX_ADDON_DIRS` はパッケージの `lib/fcitx5` とその fcitx5 の `lib/fcitx5` だけ、`XDG_DATA_DIRS` はパッケージの `share` とその fcitx5 の `share` だけにし、`LD_LIBRARY_PATH` はキーごと消す。(4) `sekka.conf` の `DictionaryPath` 行を `OMIT_LINE` で省いて探索に任せ、fcitx5 のログの `loaded the master dictionary: <path>`（`fcitx5-sekka/src/sekka.cpp` の `FCITX_INFO`）の `<path>` が、そのパッケージの `$out/share/fcitx5/sekka/master-dict.db`（realpath で同じ）であることを確かめる。(5) 一般ユーザーで走らせる（`os.geteuid() == 0` なら `pytest.fail`。root では `access(W_OK)` が通り store の辞書を拒否しうる）。(6) 起動前の環境が `assert_isolation_invariants` を通り、さらに `FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` のどこにも `.sekka-prefix` と実 HOME の `~/.local/share` が無く、`LD_LIBRARY_PATH` が無いことを assert する（E5）。
- NixOS の経路のテストを1つ足す: T002 の `packages.x86_64-linux.fcitx5-with-sekka`（`nix build ./fcitx5-sekka#fcitx5-with-sekka --override-input libsekka ./libsekka --no-write-lock-file`）の wrapper の `bin/fcitx5` を、パッケージを環境変数で渡さずに起動しても（wrapper の `FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` だけで）Sekka が読み込まれ、`Kanji` + Ctrl-J → 漢字 → Enter で確定し、採用した辞書の realpath がパッケージの `master-dict.db` であること。wrapper は `FCITX_ADDON_DIRS` を前に、`XDG_DATA_DIRS` を後ろに足すので、ハーネスの値に `.sekka-prefix` を入れない（E5 と同じ制約）。
- `nix` が無い・ビルドに失敗した・`--print-out-paths` が空のときは skip でなく失敗にする（`pytest.fail`。N5）。`nix build` には時間がかかるので session スコープで1回だけ走らせ、タイムアウトで落とさない。
- テストは `e2e/test_nix_package.py`、マーカー `nixpkg`（`e2e/pytest.ini` に登録）と `e2e` を付ける。打鍵と観測は既存の `dbus_helpers`（`send_text`・`process_key`・`drain_all`・`KEYSYM`・`CONTROL`）を使う。日本語で書く。
- ルート CI の `e2e` ジョブ（archlinux コンテナ、Nix が無い）が走らせる `.github/ci/e2e.sh` の pytest に `-m "not nixpkg"` を足す（このジョブの環境には Nix が無いので、`nixpkg` のテストは T005 が足すルート CI の Nix のジョブと、Project verify で走る）。ほかの手順・既存のテストの選び方は変えない。
- N4（judgment）: `dbus-run-session` を使わない、`~/.config/fcitx5` に書き込まない、実デスクトップの fcitx5 に触れない。起動は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、servicedir なし、隔離 HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` は unset、`--disable=all`）だけを通る。
- N5（judgment）: テストの期待値を緩めない。xfail・skip・`#[allow]` を足して通さない。既存の `e2e/test_*.py` は1文字も変えない。
- `libsekka/src/`・`fcitx5-sekka/src/`・C ABI・版（0.11.0）・公開2つの `.github/workflows/ci.yml` は変えない（SC8）。

## Interface contract

- `libsekka/flake.nix`: inputs `nixpkgs`（`github:NixOS/nixpkgs/nixos-26.11`）と `fenix`（`inputs.nixpkgs.follows = "nixpkgs"`）。出力 `packages.x86_64-linux.default` は libsekka の derivation で、`$out/lib/libsekka.so.0.11`（SONAME `libsekka.so.0.11`）・`$out/lib/pkgconfig/sekka.pc`（Version 0.11.0）・`$out/include/sekka/sekka.h`・`$out/bin/sekka-dict-tool` を持ち、`$out/lib64` を持たない。`libsekka/flake.lock` はコミットする。
- `fcitx5-sekka/flake.nix`: input `libsekka.url = "github:YuSabo90002/libsekka/v<版>"`（`<版>` は `fcitx5-sekka/bin/sekka_version.sh` の出力、今は `0.11.0`）、`inputs.nixpkgs.follows = "libsekka/nixpkgs"`。出力 `packages.x86_64-linux.default` は `$out/lib/fcitx5/sekka.so`・`$out/share/fcitx5/addon/sekka.conf`・`$out/share/fcitx5/inputmethod/sekka.conf`・`$out/share/fcitx5/sekka/master-dict.db`（0444）を持ち、`$out/lib64` を持たない。`packages.x86_64-linux.fcitx5-with-sekka` は同じ nixpkgs の `qt6Packages.fcitx5-with-addons.override { addons = [ default ]; }`。モノレポでのビルドは根から `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file`。fcitx5-sekka の flake.lock は milestone の中では作らない。
- flake のパッケージの E2E: テストは `e2e/test_nix_package.py`、pytest のマーカーは `nixpkg`（`e2e/pytest.ini` に登録）。ルート CI の archlinux の `e2e` ジョブ（`.github/ci/e2e.sh`）は `-m "not nixpkg"` で除き、Nix のある環境ではリポジトリの根から `nix develop --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -m nixpkg'` を一般ユーザーで走らせる。

## Intent coverage

- SC3
- SC8

## Acceptance criteria

1. SC3: `e2e/test_nix_package.py` のテストが、`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` の結果と同じ nixpkgs の fcitx5 だけで起動した隔離 fcitx5 で、Sekka を選んで `Kanji` + Ctrl-J を打つと プリエディットが 漢字 になり、続けて Enter で 漢字 が確定する（CommitString）ことを確かめて通る。fcitx5 のログで採用した辞書の realpath がそのパッケージの `share/fcitx5/sekka/master-dict.db` である。
2. E5（criterion SC3）: そのテストの起動前の環境で、`FCITX_ADDON_DIRS`・`XDG_DATA_DIRS` はパッケージと同じ nixpkgs の fcitx5 のパスだけを持ち、`.sekka-prefix` も実 HOME の `~/.local/share` も含まず、`LD_LIBRARY_PATH` は無い。`sekka.conf` に `DictionaryPath` の行は無い。
3. NixOS の経路: `packages.x86_64-linux.fcitx5-with-sekka` の wrapper の `bin/fcitx5` を、パッケージのパスを環境変数で渡さずに隔離ハーネスで起動しても、同じ `Kanji` + Ctrl-J → 漢字 → Enter の確定が通り、採用した辞書の realpath がパッケージの `master-dict.db` である。
4. `nix` が無い・ビルドに失敗したときはテストが skip でなく fail になり、root で走らせたときも fail になる（N5）。`-m nixpkg` の実行で 2 件以上が PASSED、SKIPPED・XFAIL は 0。
5. `.github/ci/e2e.sh` は `-m "not nixpkg"` を渡し、ほかの手順は変わらない。
6. SC8: 版は 0.11.0 のまま、`libsekka/src/`・`fcitx5-sekka/src/`・公開2つの `.github/workflows/ci.yml`・既存の `e2e/test_*.py` は e186de3 から変わらない。モノレポの開発環境（`nix develop`、rustc 1.100.1）と M015 の Project verify（tools/tests・cargo build/cinstall/test/clippy/fmt・cmake・ctest・E2E 全体）が通り、既存の E2E の件数は減らない。

## Verify

```bash
test -f e2e/test_nix_package.py && grep -qE '^ +nixpkg:' e2e/pytest.ini && grep -qF 'not nixpkg' .github/ci/e2e.sh && test "$(id -u)" != 0 && git diff --quiet e186de3 -- libsekka/src fcitx5-sekka/src libsekka/.github/workflows/ci.yml fcitx5-sekka/.github/workflows/ci.yml $(git ls-tree -r --name-only e186de3 -- e2e | grep -E '^e2e/test_[^/]*\.py$') && grep -qxF 'version = "0.11.0"' libsekka/Cargo.toml && grep -qxF 'project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && nix develop --command bash -c 'set -o pipefail; L=$(mktemp); (cd e2e && python3 -m pytest -p no:cacheprovider -rA -m nixpkg test_nix_package.py) 2>&1 | tee "$L" && test "$(grep -cE "^PASSED " "$L")" -ge 2 && ! grep -qE "^(SKIPPED|XFAIL|XPASS) " "$L"' && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-t004)'
```
<!-- 後半は M015 の Project verify と同じ（SC8 が名指しするコマンド）。E2E 全体には nixpkg のテストも入る。隔離の再実行（base＋この task の patch をコミットした状態）で走り、テストの中の nix build はコミット済みの flake を git+file で読む。 -->

Heavy: yes

## Log

- 2026-12-03 — created by planner
- 2026-12-04 — build_t004: 実装。`e2e/conftest.py` は `fcitx5_launcher` の起動処理（プロファイル・sekka.conf を書く〜Popen〜名乗り待ち）を `_spawn_fcitx5` に切り出しただけで、既存フィクスチャの引数・既定値・検査の順（env_overrides の許可リスト → assert_isolation_invariants → 書き込み → PATH の fcitx5）は変えていない。新設は `NixPackages`・`_nix_build`・`nix_packages`（session、root なら fail、nix 無し・失敗・出力が1つでなければ fail、`--no-link --print-out-paths`、git+file の `./fcitx5-sekka` と `--override-input libsekka ./libsekka --no-write-lock-file`、同じ nixpkgs の fcitx5 は `--inputs-from ./libsekka nixpkgs#fcitx5`、wrapper は `./fcitx5-sekka#fcitx5-with-sekka`）・`assert_nix_package_env`（D-46 ＋ E5: LD_LIBRARY_PATH 無し、FCITX_ADDON_DIRS・XDG_DATA_DIRS は期待値ちょうど、.sekka-prefix と実 HOME の ~/.local/share 無し）・`nix_package_launcher`（via="package" は2変数をパッケージと fcitx5 だけに、via="wrapper" は2変数をキーごと消して wrapper の値だけ。どちらも DictionaryPath を OMIT_LINE で省き、行が無いことを assert）。`e2e/test_nix_package.py`（マーカー e2e・nixpkg）に2件: パッケージ経路と wrapper 経路で `Kanji`→Ctrl-J→「漢字」（CommitString 無し）→Enter→CommitString「漢字」、ログの `loaded the master dictionary:` の realpath がパッケージの master-dict.db。`e2e/pytest.ini` に nixpkg を登録、`.github/ci/e2e.sh` の pytest に `-m "not nixpkg"`。
- 2026-12-04 — build_t004: wave 2 の前提。(a) 同じ nixpkgs の fcitx5（/nix/store/q0ns3rpc9ap584la6bqaww868p05jqdq-fcitx5-5.1.23）で隔離ハーネスを起動できた。wrapper（/nix/store/czm43hbk3fd5hbf76zkx9dqn6kv3zjz3-fcitx5-with-addons-5.1.23）の `.fcitx5-wrapped` も同じ fcitx5 を指す。(b) パッケージの辞書が使われた: 採用した辞書は package 経路で /nix/store/f042avgdsri216f9d8611saj31gi9gs0-fcitx5-sekka-0.11.0/share/fcitx5/sekka/master-dict.db、wrapper 経路で wrapper の share/fcitx5/sekka/master-dict.db（realpath は同じパッケージの辞書）。(c) E5: 起動前の環境で LD_LIBRARY_PATH 無し、FCITX_ADDON_DIRS・XDG_DATA_DIRS はパッケージと同じ nixpkgs の fcitx5 だけ（wrapper 経路では未設定）を assert して通った。
- 2026-12-04 — build_t004: Verify を作業ツリーの根で実行 → VERIFY_EXIT=0（ログ /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/09655e16-d4fa-47f6-a564-c16233ecf773/scratchpad/m016/t004-verify.log）。nixpkg 2 passed（SKIPPED・XFAIL 0）、tools/tests 72 passed、cargo test 568+21+14+3+18+1 passed、clippy・fmt 通過、ctest 120/120、E2E 全体 366 passed（既存 364 ＋ nixpkg 2）。差異: 記録のため最初の nixpkg の pytest に `-s` を足して走らせた（採用した辞書のパスを出すため。合否の判定は同じ）。新しいファイル e2e/test_nix_package.py は `git add` 済み。
- 2026-12-03 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking regex-automata v0.4.14
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.11.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.88s
  ```
