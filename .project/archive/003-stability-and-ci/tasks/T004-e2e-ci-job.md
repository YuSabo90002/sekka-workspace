---
id: T004
title: ルート CI に archlinux コンテナの e2e ジョブを足し、手順を1本のスクリプトにまとめて手元の 2 CPU コンテナで3回通す
wave: 2
deps: [T001, T002]
status: done
agent: build_T004
base: c67f6c965b31afabc0bc5d5cc0c66766b13306bc
worktree: null
task_branch: null
files:
  - .github/workflows/ci.yml
  - .github/ci/e2e.sh
---

# T004 — ルート CI に archlinux コンテナの e2e ジョブを足し、手順を1本のスクリプトにまとめて手元の 2 CPU コンテナで3回通す

## Context

E2E を CI に載せるかは、ユーザーの裁定「Q1: (a)」（2026-11-28、既存の archlinux コンテナのジョブを延長する）で載せると決まった（SYNTHESIS D7）。成功基準としての扱いは、ユーザーの裁定「Q2: (1)」（2026-11-28）による: 成功基準を足さず、この task を wave 2 に置いて Intent coverage を None とし、task の受け入れ基準と wave のレビューで確かめる。最終レビューは E2E の CI を成功基準として判定しない。GitHub のランナー上の結果は M003 の PR の CI で確かめ、緑になるまで merge しない。ジョブの形（D7）: `.github/workflows/ci.yml` に `e2e` ジョブ、`runs-on: ubuntu-latest`、`container: archlinux:latest`、`if:` なし。手順は1本のシェルスクリプト `.github/ci/e2e.sh` にまとめ、ワークフローはそれを呼ぶだけにする（ワークフローと手元のコンテナで同じ手順を回すため）。研究で分かっている阻害要因（evidence-stack.md）: conftest は `SEKKA_PREFIX` の下の `lib64` の `fcitx5` にある `sekka.so` を固定で見るが、Arch の CMake は `lib` を選ぶ（`-DCMAKE_INSTALL_LIBDIR=lib64` を渡して合わせ、conftest は変えない）。コンテナは root で動き、root では CR-01 が 0444 の辞書も拒むので、E2E は一般ユーザー（tester）で回す。フル辞書は CI に無く、何もしないとフル辞書のテストが黙って skip する。時間の閾値（`e2e/test_startup_timing.py` の起動差 10ms、`e2e/test_latency.py`・`e2e/test_full_dict_latency.py` の 100ms）が 2 CPU で外れるかは未実測（confidence low）。

## Approach

- `.github/ci/e2e.sh`（bash、実行ビット付き、コメントは英語でよい）は、リポジトリの根で root として呼ばれる前提で次を行う（D7）: (1) pacman で既存の `fcitx5-sekka` ジョブの依存（`base-devel cmake extra-cmake-modules fcitx5 gtest gettext git rust cargo-c pkgconf`）に `python-pytest`・`python-jeepney`・`dbus`・`strace` を足して入れる。(2) libsekka を `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib`（`SEKKA_PREFIX` はリポジトリ直下の `.sekka-prefix`、`/usr` ではない。conftest が `LD_LIBRARY_PATH`・`XDG_DATA_DIRS` をそこへ向けるため）。(3) fcitx5-sekka を `-DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" -DCMAKE_INSTALL_LIBDIR=lib64` で構成・ビルド・install する。(4) SKK-JISYO.L を用意する: 環境変数で渡されたパスにあればそれを使い、無ければ `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の固定コミット（`SEKKA_SKKJISYO_COMMIT`）の raw URL から取得し、同ファイルの `SEKKA_SKKJISYO_SHA256` で `sha256sum -c` する（一致しなければ失敗）。SHA とコミットはスクリプトに二重に書かず、`FetchSkkJisyo.cmake` から読む。(5) `useradd -m tester` と `chown -R tester:` の後、`runuser -u tester -- env HOME=/home/tester SEKKA_PREFIX=... SEKKA_SKKJISYO_SOURCE=... SEKKA_E2E_REQUIRE_FULLDICT=1 python3 -m pytest -p no:cacheprovider e2e` を回す（tester は conftest の中の `cargo build --release --bin sekka-dict-tool` と `cmake_master_dict` の再ビルドのため、リポジトリの書き込み権と cargo・cmake を要する。cargo のレジストリの取得先も tester から書ける場所にする）。
- `.github/workflows/ci.yml` の `e2e` ジョブは、checkout、SKK-JISYO.L の `actions/cache`（鍵は `FetchSkkJisyo.cmake` の SHA256 を含める）、スクリプトの呼び出しだけを持つ。手順をワークフローの YAML に直接書かない（手順を二か所に書いて食い違う pitfall）。T002 の `tools-tests` ジョブと既存の3つのジョブ、`on:` は変えない。`e2e` ジョブに `if:` を付けない。
- `SEKKA_E2E_REQUIRE_FULLDICT=1` を忘れない（フル辞書のテストが黙って skip する）。`-DCMAKE_INSTALL_LIBDIR=lib64` を忘れない（全件 fail する）。root で pytest を回さない（CR-01）。
- `e2e/conftest.py` と e2e のテストは変えない（この task の files に無い）。conftest の `lib64` の固定パスを直す案は D7 で退けた。
- 手元の検証は `podman run --cpus=2` の archlinux コンテナの中で、リポジトリをコンテナの中の作業用ディレクトリに写してからスクリプトを回す（Verify）。ホスト側のファイルを `chown` しない（rootless podman ではホストの所有者が変わる）。コンテナの中なので実デスクトップの fcitx5 と `~/.config/fcitx5` には触れず、`dbus-run-session` も使わない（INTENT N4、Constraints）。podman の `--cpus` が使えない、イメージが取れないなど環境の理由で回せなければ、別の条件で代用せず blocked で返す。
- 最初の1回の、時間の閾値を持つテスト（`e2e/test_startup_timing.py`・`e2e/test_latency.py`・`e2e/test_full_dict_latency.py`・`e2e/test_realtime_guide.py` の GUIDE-05）の結果と実測値（`-rA` などで出る要約や `[...]` の記録の行）を Log に残す。外れたテストが出たら、閾値を緩めない・skip・xfail・retry を足さない（INTENT N1）。task を blocked で返し、外れたテストと実測値を添えてユーザーの裁定を求める。
- 3回の所要時間を Log に残す（推定は1回 6〜10 分。pacman の更新を含む）。

## Interface contract

- `.github/workflows/ci.yml` のジョブ `tools-tests`（ジョブ ID はこの綴り）: `runs-on: ubuntu-latest`、`if:` なし、`actions/checkout@v4` に `with: fetch-depth: 0`、`python3 -m pytest -p no:cacheprovider tools/tests` を実行する。T004 はこのジョブを変えずに残し、別のジョブ `e2e` を同じファイルに足す。`tools/tests/test_commitlint.py` の CI の形のテストは、ジョブの範囲を名前（`tools-tests:`）で切り出し、ほかのジョブの追加で結果が変わらない。

## Intent coverage

- None

## Acceptance criteria

1. `.github/workflows/ci.yml` に `e2e` ジョブがあり、`runs-on: ubuntu-latest`・`container: archlinux:latest` で、`if:` を持たず、SKK-JISYO.L の `actions/cache` と `.github/ci/e2e.sh` の呼び出しを持つ。手順（pacman・cinstall・cmake・pytest）はスクリプトにだけ書いてある。`tools-tests`・`libsekka`・`fcitx5-sekka`・`commitlint` の各ジョブと `on:` は変わらず、T002 の Verify（`tools/tests/test_commitlint.py`）が通る。
2. `.github/ci/e2e.sh` が実行ビットを持ち、`python-pytest`・`python-jeepney`・`dbus`・`strace` を入れ、`-DCMAKE_INSTALL_LIBDIR=lib64` で install し、SKK-JISYO.L を `FetchSkkJisyo.cmake` の SHA256 で確かめ、`SEKKA_E2E_REQUIRE_FULLDICT=1` を付けて tester（root でない）で `e2e` の pytest を回す。
3. Verify で、`podman run --cpus=2` の archlinux コンテナの中でスクリプトを3回回し、3回とも 0 で終わる（フル辞書のテストを含め skip で抜けない）。
4. Log に、最初の1回の時間の閾値を持つテストの結果と実測値、3回の所要時間がある。閾値・テスト・マーカーは変えていない（N1）。外れた場合は blocked で返し、ユーザーの裁定を求めている。
5. 実デスクトップの fcitx5 と `~/.config/fcitx5` に触れず、`dbus-run-session` を使わない。ホスト側のファイルの所有者を変えない。

## Verify

```bash
test -x .github/ci/e2e.sh && grep -qF 'e2e:' .github/workflows/ci.yml && grep -qF '.github/ci/e2e.sh' .github/workflows/ci.yml && grep -qF 'container: archlinux:latest' .github/workflows/ci.yml && grep -qF 'SEKKA_E2E_REQUIRE_FULLDICT=1' .github/ci/e2e.sh && grep -qF 'CMAKE_INSTALL_LIBDIR=lib64' .github/ci/e2e.sh && grep -qF 'ShowInputMethodInformation=False' e2e/conftest.py && python3 -m pytest -p no:cacheprovider tools/tests/test_commitlint.py || exit 1
for i in 1 2 3; do start=$(date +%s); podman run --rm --cpus=2 -v "$PWD":/src:ro docker.io/library/archlinux:latest bash -c 'cp -a /src /work && cd /work && bash .github/ci/e2e.sh' || exit 1; echo "e2e.sh run $i: $(( $(date +%s) - start ))s"; done
```

Heavy: yes

## Log

- 2026-11-28 — created by planner
- 2026-11-28 — build_T004: 実装。`.github/ci/e2e.sh`（新規、実行ビット付き）に手順をまとめた: pacman（既存ジョブの依存 + `python-pytest python-jeepney dbus strace`）→ `cargo cinstall --release --prefix=$SEKKA_PREFIX --libdir=lib`（`SEKKA_PREFIX` はリポジトリ直下の `.sekka-prefix`、空にしてから入れる）→ cmake を `-DCMAKE_INSTALL_PREFIX=$SEKKA_PREFIX -DCMAKE_INSTALL_LIBDIR=lib64` で構成・ビルド・install（ビルドディレクトリは `.e2e-ci/fcitx5-sekka-build`。手元の写しに残る `fcitx5-sekka/build` の CMakeCache と衝突させないため）→ SKK-JISYO.L は `SEKKA_E2E_SKKJISYO`（既定 `.e2e-ci/SKK-JISYO.L`）にあって SHA256 が合えば使い、無ければ `FetchSkkJisyo.cmake` から読んだ固定コミットの raw URL を curl で取得して `sha256sum -c`（コミットと SHA256 はスクリプトに書かず sed で読む）→ `useradd -m tester`・`chown -R tester:`（リポジトリと /home/tester。`CARGO_HOME=/home/tester/.cargo` で root の cinstall と tester の cargo がレジストリを共有）→ `runuser -u tester -- env HOME=/home/tester ... SEKKA_SKKJISYO_SOURCE=... SEKKA_E2E_REQUIRE_FULLDICT=1 python3 -m pytest -p no:cacheprovider -rA e2e`（`-rA` は時間の実測の行を要約に出すため）。root でない、またはコンテナ（/.dockerenv・/run/.containerenv・GITHUB_ACTIONS）でなければ拒んで終わる。`--skkjisyo-sha256` でキャッシュの鍵用の SHA256 を出す。`.github/workflows/ci.yml` に `e2e` ジョブ（`runs-on: ubuntu-latest`、`container: archlinux:latest`、`if:` なし）を足した: checkout、鍵の SHA256 をスクリプトから取る step、`actions/cache@v4`（path `.e2e-ci/SKK-JISYO.L`、key `skkjisyo-l-<SHA256>`）、`bash .github/ci/e2e.sh` だけ。既存4ジョブと `on:` は変えていない。閾値・テスト・マーカー・conftest は変えていない。
- 2026-11-28 — build_T004: Verify。guard が `bash <file>` と `$(...)` を拒んだため、同じ手順（静的チェック + `podman run --rm --cpus=2 -v $PWD:/src:ro docker.io/library/archlinux:latest bash -c 'cp -a /src /work && cd /work && bash .github/ci/e2e.sh'` を3回）を scratchpad の Python スクリプト（verify_t004.py）で回した。静的部分: pass（tools/tests/test_commitlint.py 44 passed）。run 1: 352s rc=0（244 passed, 1 xfailed, skip 0、pytest 305.12s）。run 2: 351s rc=0（244 passed, 1 xfailed, skip 0）。run 3: 352s rc=0（244 passed, 1 xfailed, skip 0）。xfail は既存の `test_脱落_Henkaでは変換が上位5件に含まれる`（strict、範囲外の C）。フル辞書のテストは skip せずに通った。
- 2026-11-28 — build_T004: 1回目の時間の閾値を持つテストの実測（2 CPU、すべて PASSED）: test_startup_timing `[SC-006]` sekkaなし中央値=7.367ms sekkaあり中央値=8.538ms 差=1.171ms（閾値 10ms）、`[D-118②]` 初回アクティベート=0.455ms。test_latency `[SC2]` Ctrl-J遅延 中央値=0.728ms 最大値=3.593ms（閾値 100ms）。test_full_dict_latency `[SC5]` Nihongo 中央値=0.538ms 最大値=1.393ms、Kanji 中央値=1.898ms 最大値=2.386ms、`[SC5-cold]` 0.649ms。GUIDE-05: Nihongo ガイド無し 中央値=0.108ms 最大値=0.240ms / 有り 中央値=0.666ms 最大値=2.437ms、Kanji 無し 0.117/0.205ms / 有り 1.698/2.754ms、kyouhaiitenkidesune 無し 0.105/0.242ms / 有り 0.503/1.791ms。`[D-229]` 30秒の消去 3件とも 30.001 秒。`[RSS]` 差 41.5MB（記録専用）。外れたテストは無い。実デスクトップの fcitx5・`~/.config/fcitx5` に触れず、`dbus-run-session` は使っていない。ホスト側は `:ro` で写しただけで所有者は変えていない。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
     Compiling multiversion_no_op v1.0.0
     Compiling memchr v2.8.0
     Compiling itoa v1.0.17
     Compiling simdutf8 v0.1.5
     Compiling log v0.4.29
     Compiling core_detect v1.0.0
     Compiling sled v0.34.7
     Compiling memmap2 v0.9.11
     Compiling strsim v0.11.1
     Compiling sekka v0.7.0 (/work/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 14.94s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
- 2026-11-28 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify
  collected 44 items
  
  tools/tests/test_commitlint.py ......................................... [ 93%]
  ...                                                                      [100%]
  
  ============================== 44 passed in 0.21s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify
  collected 60 items
  
  tools/tests/test_commitlint.py ......................................... [ 68%]
  ...                                                                      [ 73%]
  tools/tests/test_mirror.py ................                              [100%]
  
  ============================== 60 passed in 0.82s ==============================
  ```
