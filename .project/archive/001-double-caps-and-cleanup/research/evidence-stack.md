# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: SKK-JISYO.L からの辞書再生成と RSS 計測が、このマシンでオフラインで行えるか。

計測はすべて使い捨て worktree（`af0ddd7` のクリーンチェックアウト、`verify/research-stack`）の中で行った。fcitx5 は `e2e/conftest.py` の `sekka_session_factory` → `fcitx5_launcher` 経由でのみ起動した（`assert_isolation_invariants` を通過、自前 dbus-daemon・servicedir なし、専用 HOME/XDG、DISPLAY・WAYLAND_DISPLAY unset、`--disable=all`）。`dbus-run-session`・systemctl・pkill は使っていない。実デスクトップの fcitx5（pid 2224、`fcitx5-with-addons-5.1.19`）には触れていない。`~/.config/fcitx5` の全ファイルの mtime・サイズ・パスの一覧の sha256 は計測の前後とも `641f4cd726fd17a1af101090a98a76f9389fb01bf1f05df4742719b610af0ae0` で同じだった。ネットワークは使っていない。

## Finding: 固定コミットの SKK-JISYO.L がローカルの nix store にあり、ハッシュも一致する

- **Claim**: `/nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`（ほか同じ版が `4f2hd789…`・`ifvyabvs…` にもある）は 4,489,815 バイトで、sha256 は `c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40`。`FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256` と一致する。`0zaq058k…-2024-08-28` の版はサイズは同じでもハッシュが違い（`e896fc45…`）、使えない。`nix-store -q --roots` によると、この store path の GC root はシステム世代（`/nix/var/nix/profiles/system-44x-link`）である。`~/.local/share/skk`・`/run/current-system/sw/share/skk` には無い。
- **Source**: `find /nix/store -maxdepth 1 -name '*skk-jisyo*'` と、各ファイルへの `stat -c %s` / `sha256sum`。`fcitx5-sekka/cmake/FetchSkkJisyo.cmake:31-32`。`nix-store -q --roots /nix/store/0z0b15x7…`
- **Confidence**: high
- **Why it matters here**: SC6 が求める辞書の再生成を、ダウンロード無しで固定コミットの原本から行える。システム世代が GC されると消えうる点だけは環境依存。

## Finding: 開発環境・cargo・CMake のビルドはすべてオフラインで通る

- **Claim**: `nix develop <worktree> --offline -c …` は起動する。`bash-interactive` の再ビルドに失敗したという `error (ignored)` が大量に出るが、シェルは立ち上がる（rustc 1.96.0-nightly、CMake 4.1.2、fcitx5 5.1.16）。`CARGO_NET_OFFLINE=true` の下で `.planning/config.json` の `workflow.build_command` を丸ごと実行すると、exit 0、実時間 29.5 秒で終わった（cargo build、cinstall、cmake configure・build・install）。`cargo build --release --offline --bin sekka-dict-tool` も通る（4.1 秒）。
- **Source**: `nix develop . --offline -c bash -c "$BC"` の実行ログ（`real 0m29.493s`、`exit=0`。`.sekka-prefix/lib64/fcitx5/sekka.so` が生成された）
- **Confidence**: high
- **Why it matters here**: SC6 の計測と、SC10 の E2E の前提になるビルドを、ネットワーク無しで使い捨て worktree の中で行える。`error (ignored)` の行はノイズなので、ログを grep するときは除外が要る。

## Finding: 再生成した辞書は 175,789 キー・36,597,042 バイトで、README の「約 21.7 MB」は古い

- **Claim**: `sekka-dict-tool convert <上記 SKK-JISYO.L> --output …` の出力は、総行数 175,844、スキップ 53、エラー 0、見出し語 175,789、候補総数 240,299、ローマ字索引 133,292、ファイルサイズ 36,597,042 バイト（約 36.6 MB、34.9 MiB）、モード 0444、所要 0.37 秒（最大 RSS 206,748 kB）。2回生成すると sha256 は 2回とも `52d2e4397d9c982495a0123bdd729a579aa7cf4151f3587d25b5464815137584` になり、出力は決定的である。CMake 経路（`-DSEKKA_BUILD_DICT=ON -DSEKKA_SKKJISYO_SOURCE=<store path> -DSEKKA_DICT_TOOL=<path>`、`--target sekka-dict`）でも同じバイト列ができる。README（日英）の「175,789 キー / 約 21.7 MB」の 21.7 MB は Phase 3 の 21,741,302 バイトで、SymSpell 索引を足す前の値である。03.1 で 35,635,846 バイトになったと記録されている。その後 36,597,042 バイトまで増えた理由は調べていない。
- **Source**: 上記コマンドの標準出力。`stat -c '%s %A'`、`sha256sum`。`libsekka/README.md:37`、`libsekka/README.en.md:41`。`.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md:177`
- **Confidence**: high
- **Why it matters here**: SC6 の「辞書規模がこの milestone で再生成して測った値になっている」の差し替え値になる。キー数は今と同じで、サイズは約 1.7 倍になる。キー数は `headwords:` の行、サイズは `dictionary file size:` の行（`stat -c %s` でも同じ値）から取れる。

## Finding: CMake のオフライン経路は SHA256 を照合しない。E2E の fixture は照合する

- **Claim**: `SEKKA_SKKJISYO_SOURCE` を指定すると、`FetchSkkJisyo.cmake` は存在だけを確かめ、ファイルをそのまま使う（`EXPECTED_HASH` を通るのはダウンロード経路だけ）。一方、`e2e/conftest.py` の `_find_skkjisyo` は、`SEKKA_SKKJISYO_SOURCE`、nix store の glob `*-skk-jisyo-l-*/share/skk/SKK-JISYO.L`、`fcitx5-sekka/build/SKK-JISYO.L` の順に探し、CMake 側の期待値と sha256 が一致する最初の候補だけを使う。見つからなければ `pytest.skip` し、ネットワークには出ない。今回の実行では `fulldict_db` が自動で `0z0b15x7…` を選んだ。
- **Source**: `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:39-47`、`e2e/conftest.py:304-353,480-524`。pytest ログの `[fulldict_db] 生成: 0.37秒 / 36597042バイト（source=/nix/store/0z0b15x7…）`
- **Confidence**: high
- **Why it matters here**: CMake 経路で再生成するときは、原本の sha256 を別に確かめて記録しないと出所を示せない。fixture 経路なら照合は自動で行われる。

## Finding: 隔離 fcitx5 の RSS は、fcitx5 本体だけで 20MB を超える。フル辞書では使ううちに約 62MB まで増える

- **Claim**: `/proc/<pid>/status` と `/proc/<pid>/smaps` から測った値（kB）。2回計測して再現した（2回目の値を示す。1回目との差は ±100 kB 以内）。
  - Sekka 無し（`enable_addons=("keyboard","dbus","dbusfrontend")`、FocusIn 後）: VmRSS 21,368、RssAnon 11,892、RssFile 9,476
  - Sekka＋ミニ辞書（FocusIn 後〜60回変換後）: VmRSS 26,452〜26,524。うち libsekka.so 1,528、sekka.so 124、辞書 4、RssAnon 15,384〜15,456
  - Sekka＋フル辞書: FocusIn 後 26,564（辞書 64）→ 最初の Ctrl-J 後 31,300（辞書 4,800）→ 2語目（`Kanji`）後 46,996（辞書 19,292）→ 20語後 61,648（辞書 33,436）→ 60回変換後 61,788（辞書 33,436、RssAnon 17,248、RssFile 44,540、VmHWM 61,788）
  - 辞書の mmap はファイル 35,739 kB のうち 33,436 kB（約 94%）が、20語の変換で常駐する。
- **Source**: 使い捨て worktree に置いた一時プローブ `e2e/test_zz_rss_probe_tmp.py`（`sekka_session_factory`＋`mini_dict_db`／`fulldict_db` を使い、各段で `/proc/<pid>/status`・`smaps_rollup`・`smaps` を読む）を `CARGO_NET_OFFLINE=true nix develop . --offline -c bash -c "cd e2e && pytest -s -p no:cacheprovider test_zz_rss_probe_tmp.py"` で実行した。2回とも `3 passed`（31.3 秒／27.0 秒）
- **Confidence**: medium
- **Confidence note**: （数値そのもの）／medium（「通常運用」の代表値として。入力語は20語を3周した合成負荷で、並行して別の researcher が隔離 E2E を回していた）
- **Why it matters here**: SC6 は「実測が 20MB 以下なら 20MB のまま」と定める。fcitx5 プロセス全体の RSS を数えるなら、Sekka 無しでも 20MB を超え、フル辞書では約 62MB になる。どの解釈を採るかで、憲章に書く値が変わる。

## Finding: 「libsekka + fcitx5-sekka の RSS」は、差分と内訳に分けてでなければ定義できない

- **Claim**: libsekka は `libsekka.so.0.6.0` として（ldd で確認）、fcitx5-sekka は `lib64/fcitx5/sekka.so` として fcitx5 のプロセスに読み込まれる。そのため、プロセスの RSS から両者の分だけを切り出す方法は、次のどれかになる。いずれも上の計測から計算できる（kB）。
  - (a) プロセス全体の VmRSS: 61,788（フル辞書の定常）。fcitx5 本体だけで 21,368 なので、この解釈では上限を満たせない。
  - (b) Sekka 有りと無しの VmRSS の差: フル辞書の定常で +40,420、最初の Ctrl-J 後で +9,932、ミニ辞書で +5,084〜5,156。
  - (c) (b) から回収可能な file-backed の辞書 mmap を除いた分（anon の差＋libsekka.so＋sekka.so のコード）: フル辞書の定常で +5,356＋1,528＋124 ≈ 7,008。
  - (d) プロセス全体の anonymous: 17,248（旧 todo の解釈 (b)。Phase 3 の 15,704 に相当する）。
  辞書は memmap2 の `Mmap::map`（読み取り専用の file-backed mapping）なので、その分はメモリが逼迫すれば OS が回収できる。過去の計測（Phase 3: 合計 28,628 kB）は「最初の Ctrl-J 直後」の1点だけで、今回の 31,300 に当たる。定常状態（辞書の 94% が常駐）は見ていなかった。
- **Source**: `ldd .sekka-prefix/lib64/fcitx5/sekka.so`（`libsekka.so.0.6 => …/.sekka-prefix/lib/libsekka.so.0.6`）。`libsekka/src/dictionary/immutable_dict.rs:15,49-63`。`.planning/todos/completed/rss-20mb-constraint-interpretation-for-full-dictionary.md`。`.planning/PROJECT.md:214,240`（D-120 で RSS の上限を取り下げた経緯）。`e2e/test_full_dict_latency.py:122-160`（既存の `_rss_breakdown` は `smaps_rollup` の Rss と Anonymous だけを読む）
- **Confidence**: high
- **Why it matters here**: 憲章の RSS を書き直すとき（SC6）、何を数えたか（全体／差分／anon のみ）と、いつ測ったか（起動直後／最初の変換後／定常）を一緒に書かないと、数値が解釈で反転する。これは D-120 が取り下げに至った原因そのものである。どれを採るかは decide が決める（researcher は決めない）。

## Finding: 生成した直後の辞書は、smaps で Private_Dirty に見える

- **Claim**: フル辞書の定常では、`smaps_rollup` の Private_Dirty が 15,452 から 50,816 kB に跳ね、増えた分は辞書の常駐量とほぼ同じだった。/tmp は btrfs で tmpfs ではない（`findmnt -T /tmp`）。`fulldict_db` は計測の直前（約 0.4 秒前）に書いたばかりのファイルなので、ページキャッシュがまだ writeback されていない dirty ページを数えたものと推測する（未検証）。RSS の合計と file-backed の値には影響しない。
- **Source**: プローブの出力 `rollup={'Rss': 61880, …, 'Private_Dirty': 50816, …}`。`df -T /tmp`、`findmnt -T /tmp`
- **Confidence**: low
- **Confidence note**: （原因は推測）
- **Why it matters here**: RSS の内訳を Private_Dirty や「回収不能分」として憲章に書くなら、生成直後の辞書で測った値は誤解を招く。Rss と Anonymous を使えばこの影響は受けない。

## Assigned questions — answers

- SKK-JISYO.L からの辞書再生成と RSS 計測が、このマシンでオフラインで行えるか。 → **行える（両方とも実測した）。** ／ 辞書: 原本は nix store にある `0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L` で、sha256 は固定値と一致する。システム世代が GC root になっている。 ／ 再生成の手順: `cargo build --release --offline --bin sekka-dict-tool` のあと `sekka-dict-tool convert <src> --output <out>` を実行する。CMake なら `-DSEKKA_BUILD_DICT=ON -DSEKKA_SKKJISYO_SOURCE=<src> -DSEKKA_DICT_TOOL=<tool>` で `--target sekka-dict` をビルドする。 ／ キー数は出力の `headwords:` の行、サイズは `dictionary file size:` の行（または `stat -c %s`）から取れる。 ／ 実測値: 175,789 キー、36,597,042 バイト（約 36.6 MB）。出力は決定的（sha256 `52d2e439…`）。 ／ CMake のオフライン経路は SHA を照合しないので、原本の `sha256sum` は別に記録する必要がある。 ／ RSS: `e2e/conftest.py` の `sekka_session_factory` で隔離した fcitx5 を起動し、`/proc/<pid>/status`（VmRSS・VmHWM・RssAnon・RssFile）と `/proc/<pid>/smaps` を、mapping ごとに libsekka.so・sekka.so・master-dict.db へ振り分けて読む。これで再現性のある計測ができた。Sekka 無しの基準は `enable_addons=("keyboard","dbus","dbusfrontend")` で取れる。既存の `test_startup_timing.py` と同じ対照の作り方である。 ／ 実測値（kB）: 基準 21,368。フル辞書で最初の Ctrl-J 後 31,300、20語後〜60回後 61,648〜61,788（辞書 33,436、anon 17,248）。ミニ辞書 26,452〜26,524。 ／ fcitx5 本体だけで 20MB を超える。したがって「20MB 以下か」の答えは解釈で決まる。全体なら超過、Sekka の増分なら超過（+40.4MB）、回収可能な辞書 mmap を除いた増分なら以内（約 7.0MB）、全体の anon なら以内（17.2MB）。 ／ 既存の `_rss_breakdown` は Rss と Anonymous しか出さず、基準（Sekka 無し）も mapping ごとの内訳も取らない。同じ数値を出すには計測コードを足す必要がある。

## Dead ends

- `~/.local/share/skk`・`/run/current-system/sw/share/skk`・`~/.local/share/fcitx5/skk` — SKK-JISYO.L は無い（`fcitx5/skk` にあるのは fcitx5-skk の `user.dict` だけ）
- `/home/yuta/Documents/sekka-fcitx5/.sekka-prefix/share/sekka/master-dict.db` — v1.0 以前の sled 形式のディレクトリで、今の不変形式の辞書ではない（`package_prefix` の docstring にも、探索先と違うと書かれている）。サイズの根拠には使えない
- `/nix/store/0zaq058k…-skk-jisyo-l-0-unstable-2024-08-28` — サイズは同じだが sha256 が固定値と違う（`e896fc45…`）ので、使えない
- flake の inputs — SKK-JISYO.L を入力に持っていない（`flake.nix` は nixpkgs と fenix だけ）。store にあるのは、システム／home-manager 側が持つ `skk-jisyo-l` パッケージの出力である
- 既存の記録専用テスト（`test_full_dict_latency.py` のコールド初回、`test_startup_timing.py` の RSS 記録）をそのまま使う案 — 1点しか測らず（最初の Ctrl-J 直後、またはミニ辞書）、基準も mapping ごとの内訳も無い。定常の約 62MB は見えない
- 後片付け — 一時プローブ `e2e/test_zz_rss_probe_tmp.py` は、この worktree に未追跡ファイルとして残っている。gsd-path guard（「destructive target is pipeline state」）に `rm` を止められて消せなかった。orchestrator が worktree を片づけるときに一緒に消す必要がある。ビルドの成果物（`.sekka-prefix/`、`fcitx5-sekka/build/`、`libsekka/target/`）も worktree の中にある。scratchpad には生成した辞書（`…/scratchpad/dict/`、`…/scratchpad/cmake-dict/`）とログ（`rssprobe1.log`・`rssprobe2.log`・`build.log`）がある
