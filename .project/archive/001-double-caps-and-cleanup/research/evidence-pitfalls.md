# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: `e2e/` の pytest を Path の検証 sidecar で、隔離を保ったまま回す具体的な手順（ビルド・環境変数・所要時間）。

実行環境: 使い捨て worktree `/home/yuta/.gsd-path/projects/e02add6e…/verify/research-pitfalls`（`af0ddd7` のクリーンチェックアウト、パス長 184 文字）。親シェルは既に flake の dev shell（`IN_NIX_SHELL=impure`、cargo・cargo-cinstall・cmake・fcitx5 5.1.16・dbus-daemon 1.16.2・pytest・strace が PATH にある）。16 コア、load average 約 2.4。2026-11-25 実測。

## Finding: 新しい worktree の根から、5 つのゲートを含む project Verify はネットワーク無しで全部通る（合計約 4 分 40 秒）

- **Claim**: 次の手順を worktree の根で順に実行すると、すべて終了コード 0 で通る。cargo build＋cinstall 7 秒、cmake の configure＋build＋install 4 秒、`cargo test` 5.7 秒（452＋21＋14＋3＋18 passed、1 ignored）、`cargo clippy --all-targets -- -D warnings` 3.2 秒、`cargo fmt --check` 0.1 秒、ctest 0.2 秒（85/85）、`e2e/` の pytest 257.1 秒（`230 passed, 1 xfailed`、skip 0）。合計約 278 秒。
  ```sh
  export SEKKA_PREFIX="$(git rev-parse --show-toplevel)/.sekka-prefix"
  export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
  export CARGO_NET_OFFLINE=true
  (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib) \
  && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" \
  && cmake --build fcitx5-sekka/build -j"$(nproc)" && cmake --install fcitx5-sekka/build \
  && (cd libsekka && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) \
  && ctest --test-dir fcitx5-sekka/build --output-on-failure \
  && (cd e2e && pytest)
  ```
  （実測時は各段をログへ分けて走らせた。pytest は `pytest -s --durations=15` で実行。）
- **Source**: 実行ログ（scratchpad `b1.log` `b2.log` `t1.log`〜`t4.log` `e2e.log`）。手順の元は `.planning/config.json` の `workflow.build_command` と `test_command`、`flake.nix` の `shellHook`。`ldd .sekka-prefix/lib64/fcitx5/sekka.so` は `libsekka.so.0.6 => <worktree>/.sekka-prefix/lib/libsekka.so.0.6` を返し、RUNPATH も worktree の prefix を指した。
- **Confidence**: high
- **Why it matters here**: SC10 の project Verify と、E2E を持つ task の Verify が、Path の sidecar でそのまま回せる。ただし旧 `test_command` には clippy・fmt が無いので、上のように足す必要がある。

## Finding: 所要時間の大半は 30 秒タイマーの実時間待ちで、過去の「約 72 秒」はもう当たらない

- **Claim**: pytest 257 秒のうち約 100 秒は `test_realtime_guide.py` の2本（`test_Ctrl_Jのたびにタイマーが最後のCtrlJの30秒後へ組み直される` 70.05 秒、`test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える` 30.15 秒）が占める。次は `test_no_network.py` の strace 動的確認 10.5 秒、フル辞書遅延の3本 各 9.3〜9.6 秒。「約 72 秒」は v1.2 時点の値（`10-VALIDATION.md:26`）で、v1.5 の `15-RESEARCH.md:511` が既に pytest 148 秒を記録している。Phase 16 で 30 秒タイマーの E2E が加わり、今回 257 秒になった。
- **Source**: `e2e.log` の `slowest 15 durations`。`.planning/milestones/v1.3-phases/10-word-registration/10-VALIDATION.md:26`、`.planning/milestones/v1.5-phases/15-slash-separator/15-RESEARCH.md:511`。
- **Confidence**: high
- **Why it matters here**: task Verify の時間予算と sidecar のタイムアウトは 5 分以上に取る必要がある。E2E を持つ task が全 `e2e/` を回すと1回あたり4分以上かかる。task Verify では `pytest e2e/test_uppercase_patterns.py` のように対象ファイルに絞ると速く、AGENTS.md の「task Verify は task の files にあるパスを名指す」とも合う。pytest-xdist は flake に入っていない。

## Finding: `e2e/conftest.py` の隔離は禁止事項を構造的に守っており、実測でも実デスクトップに触れなかった

- **Claim**: conftest は次のとおり隔離する。(1) `dbus-daemon --config-file=<tmp>/dbus.conf --print-address --nofork` を自分で起動し、設定に `<servicedir>` を書かない（`_DBUS_CONF_TEMPLATE`、:96-117）。`dbus-run-session` は使わない。(2) テストごとに `tmp_path_factory` の下に HOME と5つの XDG_* を作る（`isolated_home`・`isolated_env`、:723-826）。(3) `WAYLAND_DISPLAY`・`DISPLAY`・`GTK_IM_MODULE`・`QT_IM_MODULE`・`XMODIFIERS` はキーごと消す（:800-801）。(4) fcitx5 は `--enable=sekka,keyboard,dbus,dbusfrontend --disable=all -D` で起動するので、wayland・xcb のフロントエンドは読み込まれない（:930-938）。(5) 起動の直前に `assert_isolation_invariants` で、バス名の `sekka-e2e-`、HOME 配下の XDG、DISPLAY 系が無いことを検査する（:120-154、:910）。親シェルには `DISPLAY=:0`・`WAYLAND_DISPLAY=wayland-1`・`DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus` があったが、検査は通った。実行の後で、実 fcitx5 の PID は前と同じ 2224 のまま1本だけで、`sekka-e2e` の残りプロセスも無かった。`~/.config/fcitx5` の6ファイルの mtime はすべて pytest の開始（epoch 1795533058）より前で、最も新しいのは `notifications.conf` の 1795531843 だった（`config`・`profile` は mtime 1000000000 で、home-manager の nix store 由来）。
- **Source**: `e2e/conftest.py:96-154, 723-826, 829-969`。`pgrep -a fcitx5` の実行前後。Python で `~/.config/fcitx5` を走査した sha256＋mtime の一覧（`cfg_after.txt`）。実行前の一覧は取り方を誤り、1行しか取れなかったので、判定は mtime で行った。
- **Confidence**: high
- **Why it matters here**: INTENT の制約（`dbus-run-session` 禁止、`~/.config/fcitx5` に書かない）と N11 を、sidecar での E2E が満たすと確かめられた。N11 の judgment の根拠になる。

## Finding: 親シェルから受け継ぐ `SEKKA_PREFIX`・`PKG_CONFIG_PATH` が、主作業ツリーの `.sekka-prefix` を指している

- **Claim**: エージェントのシェルの環境は `SEKKA_PREFIX=/home/yuta/Documents/sekka-fcitx5/.sekka-prefix` で、`PKG_CONFIG_PATH` の先頭も主作業ツリーの `.sekka-prefix/lib/pkgconfig` だった。flake の `shellHook` は shell に入ったときに `git rev-parse --show-toplevel` で1度だけ決めるので、主ツリーで入った shell を sidecar で使うと値がずれる。上書きしないまま build_command の `cargo cinstall --prefix="$SEKKA_PREFIX"` を走らせると、主作業ツリーへインストールしてしまう。worktree の prefix を前に足しても、主ツリーの pkgconfig は後ろに残る。worktree 側に `.pc` が無ければ、cmake は黙って主ツリーの libsekka を見つける。今回は worktree 側が先に見つかった（`Found sekka, version 0.6.0`、RUNPATH も worktree）。conftest そのものは環境変数を使わず `REPO_ROOT / ".sekka-prefix"` を使う（:47）ので、E2E の読み込み先は worktree に固定される。
- **Source**: `env` の出力。`flake.nix` の `shellHook`。`e2e/conftest.py:46-47, 816-818`。`b2.log`。
- **Confidence**: high
- **Why it matters here**: 主作業ツリーへ書き込むと sidecar の隔離が崩れ、古いライブラリでビルドしても気づけなくなる。Verify の手順は `SEKKA_PREFIX` を worktree の根から必ず決め直す必要がある。`PKG_CONFIG_PATH` は、上書きするか、少なくとも前に足す必要がある。

## Finding: 鮮度チェック `sekka_addon_fresh` は sekka.so の mtime だけを見ていて、libsekka.so が古いままのことは検出しない

- **Claim**: `sekka_addon_fresh`（:634-672）が比べるのは、`.sekka-prefix/lib64/fcitx5/sekka.so` の mtime と、`libsekka/src/**/*.rs`・`fcitx5-sekka/src/**/*` の mtime だけである。実行時に読み込まれる `.sekka-prefix/lib/libsekka.so`（`LD_LIBRARY_PATH`、:818）、`libsekka/Cargo.toml`、`cbindgen.toml`、`libsekka/bin/` は見ない。たとえば Rust を編集したあと cinstall をせず、fcitx5-sekka 側だけを編集して再ビルドすると、sekka.so はソースより新しくなるので、古い libsekka.so のまま E2E が緑になる。過去の CR-01（`03-REVIEW.md:42`）は、鮮度チェックを片方の起動経路が通っていなかった問題だった。`fcitx5_launcher` にまとめて、その穴は塞がった（:829-841）。比べる対象の狭さはそのまま残っている。新しい worktree で毎回 cinstall から全部ビルドするなら、この穴には入らない。
- **Source**: `e2e/conftest.py:634-672, 816-818, 829-841`。`.planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-REVIEW.md:42-82`。
- **Confidence**: high
- **Why it matters here**: SC1〜SC4 の救済は `libsekka/src/conversion.rs` の変更なので、cinstall を抜かすと、古いコードに対して E2E が赤（または偶然の緑）になる。Verify はいつも cinstall から始める必要がある。

## Finding: フル辞書の SKK-JISYO.L は nix store にあり、fulldict のテストは skip せずに走った

- **Claim**: `_skkjisyo_candidates` は `/nix/store/*-skk-jisyo-l-*/share/skk/SKK-JISYO.L` を探し、`FetchSkkJisyo.cmake` の SHA256（`c791f578…`）が一致する最初のものを使う。このマシンでは `0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11` など3つが一致した（2024-08-28 版は不一致）。`fulldict_db` の生成は 0.37 秒・36,597,042 バイトで、`230 passed, 1 xfailed` のうち skip は0本だった。見つからなければ `pytest.skip`（D-81）になり、`-ra` の出力に SKIPPED が出るだけで終了コードは 0 のまま。つまり辞書の無い環境では、GUIDE-05 とフル辞書の遅延の判定が黙って抜ける。nix store の候補は GC で消えうる（store 内の候補は GC root で守られていない可能性がある。これは未確認）。
- **Source**: `e2e/conftest.py:318-363, 494-537`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32`。`ls /nix/store | grep skk-jisyo` と sha256sum。`e2e.log` の `[fulldict_db] 生成` の行。
- **Confidence**: low
- **Confidence note**: （skip の挙動とこの環境での有無）／ low（GC で消えるかどうか）
- **Why it matters here**: SC9（GUIDE-05 の最大値）はフル辞書が無いと判定されない。ship の Verify で SKIPPED を不合格として扱うか、`SEKKA_SKKJISYO_SOURCE` を固定するかは、計画者の判断になる。

## Finding: GUIDE-05 の最大値は予算 100ms に対して 37 倍以上の余裕があり、最大値の中央値に対する倍率は 1.0〜4.1 倍

- **Claim**: 既存の標本数（1語あたり 12 回打ち、うち先頭 2 回を捨てる。n は Nihongo 70、Kanji 50、kyouhaiitenkidesune 190）で、今回は次の値が出た。ガイド無しは中央値 0.140／0.141／0.144ms、最大値 0.215／0.144／0.170ms（1.0〜1.5 倍）。ガイド有りは中央値 0.636／1.660／0.516ms、最大値 2.631／2.720／1.723ms（4.1／1.6／3.3 倍）。全体の最大値は 2.72ms。過去の記録も同じ程度で、16-03 は最大 2.932ms、16-VERIFICATION は「再測定を含め 3.2ms 以下」。この1回の実行の中で、別のテストの Ctrl-J の遅延の最大値も 2.213ms（SC5 Kanji）だった。
- **Source**: `e2e.log` の `[GUIDE-05]`・`[SC5]` の行。`e2e/test_realtime_guide.py:55-59, 733-812`。`.planning/milestones/v1.5-phases/16-realtime-guide/16-03-SUMMARY.md:152-154`、`16-VERIFICATION.md:49, 113`。
- **Confidence**: medium
- **Confidence note**: （今回1回と過去の記録2回で、強い負荷をかけた条件では測っていない）
- **Why it matters here**: SC9 で最大値の assert を足しても、普段の負荷なら偽の赤になる見込みは小さい。ただし、もともと最大値を外した理由（IN-04、:806-807 のコメント「GC・他プロセス・CI の負荷で1回跳ねるだけで超える」）は、負荷の重いときだけ現れる。100ms を超えるには今の約 37 倍に跳ねる必要がある。

## Finding: 2 つの worktree が同時に E2E を回しても、バス名はぶつからない。pytest の一時ディレクトリは共有される

- **Claim**: 隔離バスは `unix:abstract=sekka-e2e-{pid}-{uuid4 の先頭 8 桁}`（:753）で、抽象名前空間のソケットはファイルシステムのパスを持たない。だから worktree のパスの長さ（184 文字）にも AF_UNIX の上限（108 バイト）にも当たらず、同時に実行しても名前は一意になる。policy は uid に限られる（:107）。一方 `tmp_path_factory` の既定の基点は `/tmp/pytest-of-yuta/pytest-N` で、ユーザーごとに共有され、直近3つだけを残す（今回 `pytest-11`〜`13` があった）。pytest の文書は、同時に実行するなら基点を実行ごとに一意にすることを求めている。`--basetemp` は実行前に中を消し、残す数の管理もしない。worktree の下を `--basetemp` にすると、隔離 HOME・XDG_RUNTIME_DIR のパスが 184 文字より長くなる。fcitx5 がそこにファイルシステムのソケットを作るかどうかは確かめていない。
- **Source**: `e2e/conftest.py:96-113, 737-783`。https://docs.pytest.org/en/stable/how-to/tmp_path.html（「configuring the base temporary directory to be unique for each concurrent run」「The directory given to --basetemp will be cleared blindly before each test run」）。`ls /tmp/pytest-of-yuta/`。
- **Confidence**: medium
- **Confidence note**: （バス名）／ medium（同時実行のときの一時ディレクトリの扱い）
- **Why it matters here**: Path が task Verify を並列の worktree で同時に回すと、一時ディレクトリの片づけが互いにぶつかる恐れがある。並列にするなら、`--basetemp=/tmp/sekka-e2e-<task>` のような短くて一意なパスを渡すのが安全。worktree の下の長いパスは避ける。

## Finding: strict xfail は1本だけで、SC1 の変更とは入力の形が重ならない

- **Claim**: `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる` が `XFAIL` と報告された（strict=True。XPASS になると失敗する）。入力の `Henka` は大文字が先頭の1つだけなので、SC1 の規則（2つ目の大文字の扱い）に当たらない。
- **Source**: `e2e.log` の short test summary。`e2e/test_fuzzy_search.py:180-198`（evidence-codebase.md より）。
- **Confidence**: medium
- **Confidence note**: （入力の形からの推論。変更後の実測ではない）
- **Why it matters here**: N3（xfail・skip を足さない）と INTENT の「strict xfail 1件は現状維持」を、Verify の出力の `1 xfailed` で確かめられる。

## Assigned questions — answers

- `e2e/` の pytest を Path の検証 sidecar で、隔離を保ったまま回す具体的な手順（ビルド・環境変数・所要時間）。 → 回せる。worktree の根で、(1) `SEKKA_PREFIX` を `$(git rev-parse --show-toplevel)/.sekka-prefix` に決め直し、`PKG_CONFIG_PATH` の前に足す。`CARGO_NET_OFFLINE=true` も設定する。(2) `cargo build --offline && cargo cinstall --offline --release --prefix=$SEKKA_PREFIX --libdir=lib` を libsekka で実行する。(3) `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX=$SEKKA_PREFIX`、build、install を実行する。これで `.sekka-prefix/lib64/fcitx5/sekka.so` ができ、鮮度チェックを通る。(4) cargo test・clippy・fmt と ctest を実行する。(5) `cd e2e && pytest` を実行する。dev shell（flake.nix）の中で実行すること。ネットワークは要らなかった（cargo は `--offline`、gtest と SKK-JISYO.L は nix store から）。実測ではすべて緑で、合計約 278 秒、うち pytest が 257 秒（`230 passed, 1 xfailed`）、ビルドは 11 秒。conftest が自前の dbus-daemon（servicedir なし）、専用の HOME/XDG、DISPLAY/WAYLAND_DISPLAY の削除、`--disable=all` での起動を行い、実 fcitx5（PID 2224）と `~/.config/fcitx5` には触れなかった。注意点は4つ。主作業ツリーを指す環境変数を受け継ぐこと、鮮度チェックが libsekka.so を見ないこと、フル辞書が無ければ黙って skip になること、並列実行のとき pytest の一時ディレクトリが共有されること（上の Finding を参照）。

## Dead ends

- `bash <script>` でまとめて実行しようとした — GSD Path の pre-tool guard が「ファイルや stdin から読むコマンドは検査できない」として拒否した。`$(date +%s)-t0` の算術、`find -exec sha256sum`、`xargs sha256sum` も拒否された。sidecar の Verify コマンドも、guard が展開できる平叙な形で書く必要がある可能性がある（guard が sidecar の実行まで覆うかどうかは確かめていない）。
- `~/.config/fcitx5` の実行前のハッシュ一覧 — 取り方を誤り、1行しか取れなかった。書き込みが無いことは mtime（すべて pytest の開始より前）で判定した。
- pytest-xdist で並列化して時間を縮める案 — flake の Python 環境に入っていない（`python3.withPackages` が jeepney と pytest だけ）。30 秒タイマーの2本は直列でも並列でも実時間がかかるので、縮むのは残りの約 150 秒の部分だけ。試していない。
- worktree のパスの長さによる AF_UNIX の上限 — バスは抽象ソケットで、fcitx5 の一時ファイルは `/tmp/pytest-of-yuta/...` の下にできるので、既定の設定では当たらない。`--basetemp` を worktree の下にしたときは確かめていない。
