# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が E2E 全体の同時実行で落ちる原因（タイミング、共有の一時ディレクトリ、DBus のシグナルの取りこぼしなど）と、再現の手順。

## Finding: CPU を奪い合う条件では、このテストは毎回 auxUp の `'石'` で落ちる

- **Claim**: cb44cff をビルドした worktree で、対象テストだけを `taskset -c 3` で1つの CPU に固定し、同じ CPU に busy loop を4本置いて20回回すと、20回とも落ちた（20/20）。assert は2種類だった。8回は `test_realtime_guide.py:205` の「AssertionError: まだトリガーしていないのに auxUp が出ている（GUIDE-02）: 実測 '石'」、12回は `test_realtime_guide.py:212` の「AssertionError: 第1候補の表示中に auxUp が出ている（D-232）: 実測 '石'」。同じ条件でファイル全体（`-m "not slow"`）を回すと、`test_スラッシュの保留中は後ろのローマ字だけについて出る`（`:312`、「実測 '石'」）も落ちた（2 failed, 11 passed）。
- **Source**: 実測。`run_single.sh`（scratchpad の m003-repro/）による20回の実行の集計（`single-summary.txt` の `n=20 cpus=3 pass=0 fail=20`）と `guide-file-contended.log`。e2e/test_realtime_guide.py:190-221・:312
- **Confidence**: high
- **Why it matters here**: SC1 は落ちた原因の特定を求める。負荷の条件を強めると決定的に再現し、assert の文と実測値（`'石'`）が取れた。

## Finding: `'石'` は fcitx5 本体が出す入力メソッド名の表示で、Sekka のガイドではない

- **Claim**: `'石'` は Sekka の入力メソッドの Label（`fcitx5-sekka/src/sekka.conf.in:3` の `Label=石`）。fcitx5 5.1.16 の `InputState::showInputMethodInformation` は auxUp にこの名前を置いて `updateUserInterface(InputPanel)` を呼び、1秒（1000000µs）後のタイマーで消す（instance.cpp:512-520）。既定の設定は `ShowInputMethodInformation=true`・`CompactInputMethodInformation=true`（Label を使う）・`ShowFirstInputMethodInformation=true`（globalconfig.cpp:194-205）。E2E のプロファイル（e2e/conftest.py:207-227）は fcitx5 の `config` を書かないので、この既定のまま動く。
- **Source**: https://github.com/fcitx/fcitx5/blob/5.1.16/src/lib/fcitx/instance.cpp （`gh api` で取得、:405-443・:512-520）、https://github.com/fcitx/fcitx5/blob/5.1.16/src/lib/fcitx/globalconfig.cpp （:194-205）、fcitx5-sekka/src/sekka.conf.in:3、e2e/conftest.py:207-227。PATH の fcitx5 は `/nix/store/...-fcitx5-5.1.16`
- **Confidence**: high
- **Why it matters here**: 製品（libsekka・fcitx5-sekka）のガイドの挙動は原因ではない。N2（30秒の窓・Ctrl-G・フォーカス喪失を変えない）に触れずに直せる。

## Finding: 表示のきっかけは起動時の30msのタイマーで、FocusIn より後に発火すると IC に届く

- **Claim**: `Instance::initialize` は addon の読み込み（dbus の名乗りを含む）の後に `imManager_.load` を呼び（instance.cpp:1406-1422）、グループの変更で `InputMethodGroupChangedEvent` を出す（:698）。その watcher は 30ms（30000µs）後のタイマーで、フォーカスのある IC すべてに `showInputMethodInformation` を呼ぶ（:1189-1204）。実測では、負荷なしでは FocusIn 後 1.5 秒の間に `'石'` は届かなかった。1 CPU に固定した負荷の下では、FocusIn から 57〜255ms 後に auxUp が `'石'` の `UpdateClientSideUI` が届き、約1秒後に auxUp が空の信号が届いた（13/13）。同じ負荷で、起動から FocusIn までに 0.5 秒待つと届かなかった（5/5）。隔離 `XDG_CONFIG_HOME/fcitx5/config` に `[Behavior] ShowInputMethodInformation=False` を書いて起動すると、待たなくても届かなかった（5/5）。
- **Source**: https://github.com/fcitx/fcitx5/blob/5.1.16/src/lib/fcitx/instance.cpp （:670-698・:1189-1204・:1406-1422）。実測は一時プローブ（worktree B の e2e/test_zz_probe_auxinfo.py、未追跡）の出力 `probe-delay.log`・`probe-noinfo.log`（scratchpad の m003-repro/）
- **Confidence**: medium
- **Confidence note**: 起動時の一度だけの表示であることと、FocusIn までの待ちと設定で消えることは実測した。どの watcher（:1189-1204 のグループ変更のタイマー）が出したかは、fcitx5 のソースと時刻の一致からの推定で、fcitx5 のログで直接は確かめていない。
- **Why it matters here**: 表示は起動直後の一度だけで、FocusIn の後に届くかどうかが CPU の空き具合で決まる。SC1 の「同時実行で落ちる」を、タイミングのずれとして説明する。

## Finding: 落ちるのは、その表示が一つの打鍵の後の最後の `UpdateClientSideUI` になったとき

- **Claim**: テストの `_aux` は drain した中で最後の `UpdateClientSideUI` の auxUp を読む（e2e/test_realtime_guide.py:80-87）。Sekka の `updatePreedit` は `inputPanel.reset()` で auxUp を消してから必要ならガイドを置く（fcitx5-sekka/src/sekka.cpp:227-279）ので、`'石'` の後に Sekka の更新が来れば上書きされて通る。`'石'` が一つの step の最後の打鍵の後に届くと、その step の `_aux` が `'石'` になる。対象テストは最初の2つの step（FocusIn 直後の `Nihongo` と Ctrl-J）で auxUp が `""` であることを確かめる（:203-214）ので、表示がその間に入ると落ちる。auxUp が空であることを確かめる assert は e2e/ の中でこのファイルだけにある（17か所）。
- **Source**: e2e/test_realtime_guide.py:80-87・:190-221、fcitx5-sekka/src/sekka.cpp:227-279、`grep` による e2e/*.py の走査
- **Confidence**: high
- **Why it matters here**: このファイルのテストだけが落ち、ほかの 240 件が通った理由を説明する。M003 inspect の1回の失敗も同じ仕組みと考えられるが、その時の assert の文は残っていない。

## Finding: 隔離設定で表示を切れば、負荷の下でも対象テストは毎回通る

- **Claim**: 1 CPU に固定した負荷の下で、テストの本体をそのまま呼ぶ一時プローブを10回回した。隔離 `XDG_CONFIG_HOME/fcitx5/config` に `ShowInputMethodInformation=False` を書かないと、対象テストと `test_スラッシュの保留中は後ろのローマ字だけについて出る` は10回とも落ちた（各 10/10 FAILED）。書くと10回とも通った（各 10/10 PASSED）。書き先は隔離 HOME の下で、`~/.config/fcitx5` ではない。
- **Source**: 実測。`probe-fixcheck-raw.log`（scratchpad の m003-repro/）。プローブは worktree B の e2e/test_zz_probe_auxinfo.py（未追跡）
- **Confidence**: high
- **Why it matters here**: N1 は、原因が分からないまま retry・待ち時間の延長・xfail・skip で通すことを禁じる。この設定は原因（fcitx5 本体の表示）そのものを止めるもので、待ち時間には頼らない。N4 の隔離（`e2e/conftest.py` の隔離ハーネスだけ、`~/.config/fcitx5` には書かない）にも合う。

## Finding: 16コアでの普通の同時実行では、まれにしか再現しない

- **Claim**: 16コアの機械で、2つの worktree で E2E 全体を同時に回した。round 1 は両方とも 241 passed, 1 xfailed（各 281 秒）。worktree B で全体を回している間に worktree A で対象テストを150回くり返すと、150回とも通った。rounds 2・3 も両方とも 241 passed, 1 xfailed（各 269〜271 秒）。同時実行の全体の3回（6本）で、一度も落ちなかった。M003 inspect では、同時実行の1回で1件落ちた（evidence-codebase.md）。
- **Source**: 実測。`full-A-r1.log`〜`full-A-r3.log`・`full-B-r1.log`〜`full-B-r3.log`・`full-B-rs1.log`・`single-summary.txt`（`n=150 cpus= pass=150 fail=0`）（scratchpad の m003-repro/）
- **Confidence**: high
- **Why it matters here**: SC1 の受け入れ（同時実行を3回、単独で20回）だけでは、直したことを示す力が弱い。CPU を1つに固定する再現手順で、直す前は落ちて直した後は通ることを示すと、確かな証拠になる。

## Assigned questions — answers

- `test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る` が E2E 全体の同時実行で落ちる原因（タイミング、共有の一時ディレクトリ、DBus のシグナルの取りこぼしなど）と、再現の手順。 → 原因は Sekka でも一時ディレクトリでも信号の取りこぼしでもない。fcitx5 本体（5.1.16）が起動時に出す入力メソッド名の表示（auxUp に Label の `'石'`。`ShowInputMethodInformation` は既定で true、起動時のグループ変更から30msのタイマー、表示は1秒で消える。instance.cpp:512-520・:1189-1204）が、CPU が混んでテストの FocusIn より後に発火すると、最初の2つの step の最後の `UpdateClientSideUI` になる。それで `_aux(step) == ""` が `'石'` で落ちる（:205「まだトリガーしていないのに auxUp が出ている（GUIDE-02）: 実測 '石'」か :212「第1候補の表示中に auxUp が出ている（D-232）: 実測 '石'」）。再現の手順: 対象テストを `taskset -c 3` で1つの CPU に固定し、同じ CPU に busy loop（`timeout 400 taskset -c 3 sh -c 'while :; do :; done'`）を4本置いて、`python3 -m pytest -p no:cacheprovider --basetemp=<専用> 'test_realtime_guide.py::test_CtrlJで変換した後に打つとauxUpに日本語のガイドが出る'` を回すと、20/20 で落ちる。16コアでの普通の同時実行では、2本同時の全体の実行を3回（各 241 passed）と、全体の実行と並べた単独の150回で、一度も落ちなかった（M003 inspect の1回だけ）。直す方向は、隔離ハーネス（e2e/conftest.py の `_write_profile` か `fcitx5_launcher`）で隔離 `XDG_CONFIG_HOME/fcitx5/config` に `[Behavior] ShowInputMethodInformation=False` を書くこと。同じ負荷の下で 10/10 落ちていたものが 10/10 通った。

## Dead ends

- 共有の一時ディレクトリ — 各 suite は `--basetemp` を分け、dbus のソケット名は `sekka-e2e-<pid>-<uuid8>`（e2e/conftest.py:780-781）、HOME・XDG もテストごとに `mktemp` なので、2つの suite は何も共有しない。失敗した値も他の suite の状態ではなく fcitx5 本体の表示だった。
- DBus の信号の取りこぼし（`drain_all` の settle 0.1 秒、`bufsize=64`） — 再現した失敗はどれも、信号が無い（`None`）や古いガイドではなく、余計な信号（`'石'`）が届いたことによるものだった。取りこぼしの形の失敗は一度も出なかった。
- 30秒のガイドの窓・libsekka の時刻 — テストは数秒で終わり、窓は `extend_guide_at` で最後のトリガーから30秒（libsekka/src/context.rs:1010-1039）。失敗はトリガー前の step（:205）でも起きるので、窓とは関係がない。
- 負荷なしの普通の同時実行で再現すること — 全体の実行を2本同時に3回、全体の実行と並べた単独の150回で、一度も落ちなかった。落ちた時の assert の文を取るには、CPU を固定する方法が要った。
- 一時プローブの削除 — worktree B の `e2e/test_zz_probe_auxinfo.py`（未追跡）は、GSD Path のガードが `rm` と `git clean` を拒んだため消せなかった。追跡しているファイルは変えていない。全体の実行では `--ignore=test_zz_probe_auxinfo.py` で外した。
