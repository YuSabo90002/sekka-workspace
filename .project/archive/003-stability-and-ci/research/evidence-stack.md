# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: E2E を GitHub Actions で回せるか（fcitx5・dbus の用意、隔離、所要時間、フル辞書の扱い）。結果をもとに decide でユーザーが載せるかを裁定する。

## Finding: 既存の archlinux コンテナのジョブで、E2E に要る fcitx5・dbus-daemon・jeepney がそろう

- **Claim**: ルート CI の `fcitx5-sekka` ジョブは `container: archlinux:latest` で `pacman -Syu ... fcitx5 ...` を入れている。Arch の `extra/fcitx5` は 5.1.23-1 で（Fcitx5Core ≥ 5.1.13 を満たす）、`usr/bin/fcitx5`・`usr/lib/fcitx5/libdbusfrontend.so`・`usr/lib/fcitx5/libdbus.so` を含む。`keyboard` は .so を持たない組み込みアドオン（手元の nix の fcitx5 5.1.16 でも `share/fcitx5/addon/keyboard.conf` だけ）。`core/dbus` は `usr/bin/dbus-daemon` を含み、`extra/python-jeepney` は 0.9.0-3。足りないのは `python-pytest`・`python-jeepney`・`dbus`（と `test_no_network.py` の `strace`）を pacman の行に足すことだけ。conftest が `fcitx5_prefix/lib/fcitx5` を `FCITX_ADDON_DIRS` に入れる組み立て（`realpath(which fcitx5)` の2つ上）は、Arch の `/usr/lib/fcitx5` と一致する。
- **Source**: /home/yuta/Documents/sekka-fcitx5/.github/workflows/ci.yml；https://archlinux.org/packages/extra/x86_64/fcitx5/；https://archlinux.org/packages/extra/x86_64/fcitx5/files/；https://archlinux.org/packages/core/x86_64/dbus/files/；https://archlinux.org/packages/extra/any/python-jeepney/；e2e/conftest.py:815-846；手元 `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/{lib/fcitx5,share/fcitx5/addon}` の一覧
- **Confidence**: high
- **Why it matters here**: INTENT の Risks「ランナーで fcitx5 と dbus を…動かせない」に対し、パッケージの用意は既存ジョブの延長で済むことを示す。

## Finding: ubuntu-latest は Ubuntu 26.04 に移り fcitx5 5.1.19 が入るが、アドオンの置き場所が conftest の組み立てと合わない

- **Claim**: runner-images の表では `ubuntu-latest` は Ubuntu 26.04（移行は1〜2か月かけて段階的）。Ubuntu の fcitx5 は noble（24.04）で 5.1.7、resolute（26.04）で 5.1.19。26.04 の `fcitx5-modules` はアドオンを `/usr/lib/x86_64-linux-gnu/fcitx5/libdbusfrontend.so` などの multiarch パスに置く。conftest は `FCITX_ADDON_DIRS` を `fcitx5_prefix/lib/fcitx5`（= `/usr/lib/fcitx5`）で組むので、そのままでは dbusfrontend などのコアのアドオンが探索先から外れる（`FCITX_ADDON_DIRS` が既定の探索先を置き換えるかは未確認）。CI のコメント「Ubuntu 24.04 ships 5.1.2」は実際の 5.1.7 と食い違うが、5.1.13 未満という結論は変わらない。
- **Source**: https://github.com/actions/runner-images；https://packages.ubuntu.com/search?keywords=fcitx5&searchon=names&exact=1&suite=all&section=all；https://packages.ubuntu.com/source/resolute/fcitx5；https://packages.ubuntu.com/resolute/amd64/fcitx5-modules/filelist；e2e/conftest.py:820-845
- **Confidence**: medium
- **Confidence note**: パッケージの版とパスは一次資料。`FCITX_ADDON_DIRS` の置き換えの挙動は fcitx5 のソースで確かめていない。
- **Why it matters here**: Ubuntu ネイティブ（コンテナ無し）も版の上では選べるようになったが、`e2e/conftest.py` の変更が前提になる。

## Finding: conftest が `.sekka-prefix/lib64/fcitx5/sekka.so` を固定で見ており、Arch・Debian 系の CMake では `lib` に入る

- **Claim**: fcitx5 の `Fcitx5UtilsConfig.cmake.in` は（システムパスを使わないとき）`FCITX_INSTALL_ADDONDIR` を `${CMAKE_INSTALL_FULL_LIBDIR}/fcitx5` とし、fcitx5-sekka は `install(TARGETS sekka-module DESTINATION "${FCITX_INSTALL_ADDONDIR}")` で入れる。CMake の `GNUInstallDirs` は `/etc/arch-release`・`/etc/alpine-release`・`/etc/debian_version` があると `lib64` を選ばず `lib`（Debian で prefix が `/usr` のときは `lib/<multiarch>`）にし、どれも無い 64bit のときだけ `lib64` にする。手元（NixOS）の `fcitx5-sekka/build/CMakeCache.txt` は `CMAKE_INSTALL_LIBDIR:PATH=lib64`。一方 `e2e/conftest.py` は `sekka_addon_fresh`（:668）と `FCITX_ADDON_DIRS`（:845）で `SEKKA_PREFIX / "lib64" / "fcitx5"` を固定で使う。Arch コンテナでも Ubuntu ランナーでも、`-DCMAKE_INSTALL_LIBDIR=lib64` を渡すか conftest を直さない限り `sekka.so` が見つからず全件 fail する。Ubuntu ランナー上の `nix develop` も `/etc/debian_version` があるため同じ判定になりうる（nixpkgs の cmake の patch の有無は未確認）。
- **Source**: https://raw.githubusercontent.com/fcitx/fcitx5/master/src/lib/fcitx-utils/Fcitx5UtilsConfig.cmake.in；https://raw.githubusercontent.com/Kitware/CMake/master/Modules/GNUInstallDirs.cmake；fcitx5-sekka/src/CMakeLists.txt:26-27；fcitx5-sekka/build/CMakeCache.txt:102；e2e/conftest.py:663-668,845
- **Confidence**: high
- **Why it matters here**: どの選択肢でも最初に当たる阻害要因。CI 側の1引数で回避できるが、conftest の固定パスを直すかは decide・plan の判断になる。

## Finding: コンテナのジョブは root で動き、E2E は一般ユーザーで回す必要がある

- **Claim**: ルート CI の ctest は「root では access(W_OK) が常に成功するので CR-01 が 0444 の辞書も拒む」ため `useradd -m tester` と `runuser -u tester` で回している。E2E の `fulldict_db`・`convert_skk_dictionary` も生成した辞書の書き込みビットが無いこと（CR-01）を前提にしており、fcitx5 を root で起こすと同じ拒否に当たる。さらに conftest のフィクスチャは実行中に `cargo build --release --bin sekka-dict-tool`（libsekka/target へ書く）と、一時ディレクトリでの `cmake` の構成・ビルド（`cmake_master_dict`）を走らせるので、tester にリポジトリ（`libsekka/target`・`.sekka-prefix`）の書き込み権と cargo・cmake・コンパイラが要る。Arch の `rust` パッケージはシステム全体に入るので tester からも使える。GitHub Actions のコンテナのジョブの既定の shell は `sh`。
- **Source**: /home/yuta/Documents/sekka-fcitx5/.github/workflows/ci.yml（Test ステップのコメント）；e2e/conftest.py:369-394,484-566,569-660；https://docs.github.com/en/actions/writing-workflows/choosing-where-your-workflow-runs/running-jobs-in-a-container
- **Confidence**: high
- **Why it matters here**: E2E のジョブは `chown -R tester` と `runuser` を ctest と同じ形で踏む必要があり、`SEKKA_PREFIX` は `/usr` ではなくリポジトリ直下の `.sekka-prefix` に入れる（conftest が `LD_LIBRARY_PATH`・`XDG_DATA_DIRS` をそこへ向けるため）。

## Finding: 隔離ハーネスはヘッドレスのランナーでそのまま成り立つ

- **Claim**: ハーネスは自前の `dbus-daemon --config-file=... --print-address --nofork` を `unix:abstract=sekka-e2e-<pid>-<uuid>` で起こし、servicedir を書かず、`DISPLAY`・`WAYLAND_DISPLAY` を消し、fcitx5 を `--enable=sekka,keyboard,dbus,dbusfrontend --disable=all` で起こす。X や Wayland のサーバも systemd のユーザーセッションも要らない。GitHub ホストのランナーは passwordless sudo の VM で、コンテナのジョブは Docker コンテナ（`--network`・`--entrypoint` 以外の options を渡せる）。`test_no_network.py` の `strace -f` は自分の子プロセスの追跡で、Docker 19.03 以降の既定の seccomp は kernel 4.8 以上で ptrace を許し、同じ uid のプロセスの追跡に CAP_SYS_PTRACE は要らない。CI 上は実デスクトップの fcitx5 も `~/.config/fcitx5` も存在しないので、INTENT の N4（`dbus-run-session` 禁止）はハーネスを通すだけで守れる。
- **Source**: e2e/conftest.py:79-104,766-812,815-856,950-970；e2e/test_no_network.py:1-10；https://docs.github.com/en/actions/reference/runners/github-hosted-runners；https://docs.github.com/en/actions/writing-workflows/choosing-where-your-workflow-runs/running-jobs-in-a-container；https://jvns.ca/blog/2020/04/29/why-strace-doesnt-work-in-docker/
- **Confidence**: medium
- **Confidence note**: 起動の前提は conftest のコードで確か。ランナー上で実際に起こした実測は無い。strace の可否は二次資料（ブログ）による。
- **Why it matters here**: 隔離の制約（INTENT の Constraints）を CI のために緩める必要が無いことを示す。

## Finding: フル辞書は CI に無く、取得とキャッシュと `SEKKA_E2E_REQUIRE_FULLDICT=1` が要る

- **Claim**: conftest の `_skkjisyo_candidates` は (a) `SEKKA_SKKJISYO_SOURCE`、(b) `/nix/store/*-skk-jisyo-l-*/share/skk/SKK-JISYO.L`、(c) `fcitx5-sekka/build/SKK-JISYO.L` の順に探し、`FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256`（c791f578…7e40）と一致したものだけ使う。見つからなければ skip で、`SEKKA_E2E_REQUIRE_FULLDICT=1` のときだけ fail。CI にはどれも無いので、何もしないとフル辞書のテストは黙って skip する。取得元は固定コミット `14a1df7e…` の `https://raw.githubusercontent.com/skk-dev/dict/<commit>/SKK-JISYO.L`（代替は skk-dev.github.io の .gz）。ファイルは 4,489,815 バイトで、actions/cache はリポジトリごとに 10 GB まで無料。flake.nix には SKK 辞書が入っておらず、手元の nix store の `skk-jisyo-l-0-unstable-2026-04-11` は SHA が一致、`…-2024-08-28` は一致しない（nixpkgs の版で中身が変わる）。
- **Source**: e2e/conftest.py:304-363,522-566；fcitx5-sekka/cmake/FetchSkkJisyo.cmake:1-40；flake.nix；`sha256sum /nix/store/*-skk-jisyo-l-*/share/skk/SKK-JISYO.L` の出力；https://docs.github.com/en/billing/concepts/product-billing/github-actions
- **Confidence**: high
- **Why it matters here**: フル辞書のテスト（`test_full_dict_latency`・GUIDE-05・`cmake_master_dict` など）を CI で意味のある判定にするには、SHA を鍵にしたキャッシュ（または毎回の取得）と `SEKKA_SKKJISYO_SOURCE`・`SEKKA_E2E_REQUIRE_FULLDICT=1` の設定が要る。

## Finding: Nix の dev shell をそのまま CI で使う道もあり、手元と同じ fcitx5 5.1.16 で回せる

- **Claim**: `cachix/install-nix-action` は Linux で約4秒で入り、flakes と nix-command が既定で有効、ステップの `shell: nix develop -c bash -e {0}` で dev shell の中で実行できる。`DeterminateSystems/magic-nix-cache-action` は GitHub Actions のキャッシュでビルド結果を共有する（廃止の告知はページに無い）。flake.nix の dev shell は fenix の nightly Rust・cargo-c・cmake・gtest・python3（jeepney・pytest）・dbus・fcitx5 を含み、flake.lock で版が固定される。dev shell の closure の取得時間は測っていない。SKK 辞書は flake に無いので、足すか別途取得する。
- **Source**: https://github.com/cachix/install-nix-action；https://github.com/DeterminateSystems/magic-nix-cache-action；/home/yuta/Documents/sekka-fcitx5/flake.nix
- **Confidence**: medium
- **Confidence note**: action の機能は一次資料。closure の大きさ・初回と2回目の所要時間は未計測。
- **Why it matters here**: 手元の project Verify と同じ環境（fcitx5 の版も同じ）で回せるので、「手元で通るが CI で落ちる」差分が最も小さい。代わりに初回の取得時間とキャッシュの運用が増える。

## Finding: archlinux:latest はローリングで、fcitx5 の版が手元（5.1.16）と離れて動く

- **Claim**: Arch の fcitx5 は 5.1.23、手元の nix の fcitx5 は 5.1.16。`archlinux:latest` と `pacman -Syu` は毎回その時点の最新を入れるので、コードを変えていない PR でも fcitx5 側の変更で E2E の結果が変わりうる。ubuntu-latest も 24.04 から 26.04 へ段階的に移る途中で、runner-images は版の固定（`ubuntu-26.04` など）を勧めている。
- **Source**: https://archlinux.org/packages/extra/x86_64/fcitx5/；/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16；https://github.com/actions/runner-images
- **Confidence**: high
- **Why it matters here**: 憲章は master の不安定なテストを許さない。CI の E2E の失敗が製品の退行か外部の版の変化かを切り分ける手間が、Arch・Ubuntu の選択肢には残る。

## Finding: 所要時間と分の消費は小さく、ガイドの30秒の待ちは問題にならない

- **Claim**: 直近の CI（run 45844595648）で `libsekka` ジョブは 1分49秒、archlinux コンテナの `fcitx5-sekka` ジョブ（pacman・libsekka の cinstall・ビルド・ctest）は 1分29秒。手元の E2E 全体は 277.67 秒（別の同時実行と重なった条件）。ガイドのテストは実時間で待つ（`test_realtime_guide.py:651` が `t0+25` 秒まで、`:693` が `t0+10` 秒まで sleep し、その後30秒の時点の UpdateClientSideUI を待つ）が、合わせて1分強で、ジョブの時間に占める割合は小さい。E2E のジョブは pacman・ビルド・フル辞書の変換・`cmake_master_dict` の再ビルドを足して、推定で 6〜10 分。モノレポ（YuSabo90002/sekka-workspace）は PRIVATE で、private の標準ランナーは 2 CPU・8 GB、Linux 2-core は $0.006/分、GitHub Free の含まれる額は月 $12（約2,000分）。push と pull_request の両方で走らせると PR 1本で E2E が2回走る。
- **Source**: `gh run view 45844595648 --json jobs`；`gh repo view --json visibility`；.project/research/evidence-codebase.md（277.67s）；e2e/test_realtime_guide.py:631-700；https://docs.github.com/en/actions/reference/runners/github-hosted-runners；https://docs.github.com/en/billing/concepts/product-billing/github-actions
- **Confidence**: medium
- **Confidence note**: 既存ジョブの時間と料金は実データ。E2E のジョブの 6〜10 分は、手元の 277 秒（手元は 2 CPU より速い可能性がある）と既存ジョブの時間からの推定で、未計測。
- **Why it matters here**: 分の上限や時間は、載せるかどうかの阻害要因にならない（1回あたり数十セント未満）。

## Finding: 時間の閾値を持つ E2E が、2 CPU の共有ランナーで不安定になるおそれがある

- **Claim**: `test_startup_timing.py:170` は sekka あり・なしの起動時間の中央値の差が 10.0ms 以下であることを assert し、コメントで「閾値を広げてはならない」とする（手元の実測のばらつきは 6.8〜9.4ms）。`test_latency.py:76`・`test_full_dict_latency.py:116,202`・GUIDE-05 は中央値と最大値が 100ms 未満であることを assert する。private の標準ランナーは 2 CPU で、他の仕事と共有の VM。ランナー上での実測は無い。
- **Source**: e2e/test_startup_timing.py:106-175；e2e/test_latency.py:24,76；e2e/test_full_dict_latency.py:57,116,202；e2e/test_realtime_guide.py:59,736-815；https://docs.github.com/en/actions/reference/runners/github-hosted-runners
- **Confidence**: low
- **Confidence note**: 閾値はコードで確か。ランナー上で外れるかは推測で、実測が要る。
- **Why it matters here**: CI で時間の閾値が揺れると、憲章の「不安定なテストの禁止」と INTENT の N1（待ち時間の延長や skip で通すことの禁止）にぶつかる。載せるなら初回の数回で実測し、外れるテストの扱いを裁定する必要がある。

## Assigned questions — answers

- E2E を GitHub Actions で回せるか（fcitx5・dbus の用意、隔離、所要時間、フル辞書の扱い）。結果をもとに decide でユーザーが載せるかを裁定する。 → 回せる見込みが高い（未実測）。選択肢は (A) 既存の archlinux コンテナのジョブを延長（fcitx5 5.1.23・dbus-daemon・python-jeepney/pytest・strace を pacman で入れ、libsekka を `.sekka-prefix` に cinstall、`-DCMAKE_INSTALL_LIBDIR=lib64` か conftest の修正、tester で pytest、SKK-JISYO.L を固定コミットから取得して SHA を鍵に actions/cache、`SEKKA_SKKJISYO_SOURCE` と `SEKKA_E2E_REQUIRE_FULLDICT=1`）、(B) ubuntu-26.04 ネイティブ（fcitx5 5.1.19、sudo apt。ただしアドオンが `/usr/lib/x86_64-linux-gnu/fcitx5` にあり conftest の `FCITX_ADDON_DIRS` の組み立ての修正が要る）、(C) Nix（install-nix-action と `nix develop -c`、手元と同じ fcitx5 5.1.16、closure の取得時間は未計測、辞書は flake に足すか別途取得）。隔離は自前 dbus-daemon と DISPLAY 無しでランナー上でもそのまま成り立ち、所要は推定 6〜10 分・1回 $0.06 前後で、ガイドの30秒の待ち（合計1分強）は問題にならない。共通の阻害要因は conftest の `lib64` の固定パス、root で動くコンテナでの CR-01、時間の閾値（起動差 10ms・往復 100ms）が 2 CPU の共有ランナーで揺れるおそれ（未実測）。根拠は本ファイルの各 Finding のソース。

## Dead ends

- Ubuntu 24.04（`ubuntu-24.04`）の apt の fcitx5 — 5.1.7 で Fcitx5Core ≥ 5.1.13 を満たさない。
- Arch の fcitx5 のファイル一覧で `libkeyboard.so` を探した — keyboard は組み込みで .so を持たない（`keyboard.conf` だけ）。欠落ではない。
- GitHub Docs のコンテナのジョブのページで、既定のユーザーやプロセスの制限を探した — 記載が無い（root で動くことは既存の ci.yml の ctest の回避策から分かる）。
- CMake の GNUInstallDirs の公式ページの文章 — lib と lib64 の規則が書かれておらず、モジュールのソースで確かめた。
