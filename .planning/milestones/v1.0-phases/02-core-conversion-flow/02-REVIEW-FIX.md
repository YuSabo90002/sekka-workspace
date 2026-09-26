---
phase: 02-core-conversion-flow
fixed_at: 2026-09-23T02:20:00Z
review_path: .planning/phases/02-core-conversion-flow/02-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 02: Code Review Fix Report

**Fixed at:** 2026-09-23T02:20:00Z
**Source review:** .planning/phases/02-core-conversion-flow/02-REVIEW.md
**Iteration:** 1

**Verification environment:** All edits were made and verified inside an isolated git
worktree (`.claude/worktrees/rf-02-820729-1790096442`, branch `gsd-reviewfix/02-820729`)
built fresh via `workflow.build_command`, then fast-forward-merged onto
`gsd/phase-02-core-conversion-flow` after all checks passed. Numbers below are reproducible
from the main checkout at `dc947e2`.

**Summary:**
- Findings in scope: 6 (1 critical, 4 warnings, 1 info — full scope per user approval)
- Fixed: 6
- Skipped: 0

## Fixed Issues

### CR-01: `isolated_fcitx5` の起動待ち失敗時、`TimeoutError` 以外の例外で fcitx5 プロセスが未終了のまま漏れる

**Files modified:** `e2e/conftest.py`
**Commit:** `5247b29`
**Applied fix:** 起動待ち(`_wait_for_fcitx5_name`)の呼び出しと `yield proc` を単一の
`try/finally` で包み直し、`_terminate_process` が例外の種類に関わらず必ず1回呼ばれるように
した（`except TimeoutError:` は内側の分岐として残し、pytest.fail 用のログ整形のみを担当）。
**検証:** 実際の `conftest.isolated_fcitx5.__wrapped__` フィクスチャ本体をfakeなプロセス/
`shutil.which`/`_write_profile`等をモンキーパッチしたうえで直接駆動し、`_wait_for_fcitx5_name`
を `ConnectionError`（非TimeoutError）で失敗させたところ、fakeプロセスの`terminate()`が
確実に呼ばれ、例外はその後も呼び出し元へ伝播することを確認した。

### WR-01: `flake.nix` の devShell が `dbus-daemon` を提供する `dbus` パッケージを宣言していない

**Files modified:** `flake.nix`
**Commit:** `8b08417`
**Applied fix:** `nativeBuildInputs` に `dbus` を追加（既存エントリの削除・並べ替えは行っていない、
02-02 の禁止事項どおり）。
**検証:** `nix flake check --no-build` が通過。修正前は `direnv exec . which dbus-daemon` が
`/run/current-system/sw/bin/dbus-daemon`（システムパス）を返していたが、修正後は
`/nix/store/.../dbus-1.16.2/bin/dbus-daemon` を返すことを確認した。

### WR-02: `drain_all` に絶対的な上限時間がなく、シグナルが連続到着し続けると無期限に停止し得る

**Files modified:** `e2e/dbus_helpers.py`
**Commit:** `464c54b`
**Applied fix:** `settle`（相対締切）とは独立に `hard_timeout`（デフォルト5.0秒）を導入し、
どちらか早い方で必ず打ち切るようにした。既存の全呼び出し元は `settle=0.1` のみを渡しており
後方互換（デフォルト値追加のみ）。
**検証:** 構文チェック通過、既存の全呼び出し箇所（44箇所）が `settle=` キーワード引数のみで
呼び出しており新しいデフォルト引数と衝突しないことを確認。66件のE2Eテスト全PASSで実挙動も確認。

### WR-03: 隔離 dbus-daemon の stdout パイプが起動直後の1行読み取り以降まったく消費されない

**Files modified:** `e2e/conftest.py`
**Commit:** `c616b0a`（初回実装 `2cd0024` はロールバック済み。下記「発見した回帰」参照）
**Applied fix:** レビューの2案のうち「`--print-address` の出力先を `subprocess.PIPE` ではなく
専用の一時ファイルに切り替える」方を採用した。`isolated_bus` で dbus-daemon の標準出力を
`iso_dir / "dbus-address.txt"` へ直接リダイレクトし（stderr の `log_fh` と同じ方式）、
新設の `_read_line_from_file_with_timeout` でファイルをポーリングしてアドレス行を読む。
通常ファイルへの書き込みにはOSパイプバッファの上限が無いため、unread PIPEデッドロックが
構造的に起こり得なくなった。
**検証:** 空のパイプに200KB（典型的な64KBパイプバッファ超）を書き込んでもブロックしない
ことを単体で確認した後、`e2e/test_key_operations.py`（37テスト）を実行し11.47秒で全PASS
（後述の回帰修正後の数値。修正前の実装では91.52秒＋17件エラーだった）。

**発見した回帰（この場で修正済み）:** 当初、レビューの「バックグラウンドスレッドで読み捨てる」
案を先に実装したところ（コミット`2cd0024`）、`e2e/test_key_operations.py`が91.52秒で
20 passed, 17 errorsという退行を起こした。原因を切り分けたところ、バックグラウンドスレッドが
`os.read()`に渡す生のfd番号(`proc.stdout.fileno()`)は、`_terminate_process`が`stream.close()`
した後にOSに回収され、後続テストの新しいdbus-daemonのstdoutパイプへ再利用され得る。テスト間の
切り替えが速いと、古いスレッドが新しいテストの「アドレス行」を横取りしてしまい、本来の
`_read_line_from_file_with_timeout`（当時は`_read_line_with_timeout`）が5秒タイムアウトで
失敗する、という競合を実際に再現した（`166bf77`のベースラインコードでは
`e2e/test_key_operations.py`が11.46秒で37/37 PASSすることを別ワークツリーで確認し比較）。
このため、レビューが提示したもう一方の代替案（一時ファイルへの切り替え）に設計を変更し、
バックグラウンドスレッド方式は採用しなかった。この回帰はコミット履歴に残さず
（`git reset --hard`でreviewfixブランチ内のみで巻き戻した)、最終的なコミット`c616b0a`は
ファイルリダイレクト方式のみを含む。

### WR-04: 隔離バスの DBus ポリシーが abstract socket に対して過度に緩い

**Files modified:** `e2e/conftest.py`
**Commit:** `d9fe988`
**Applied fix:** `<policy context="default">`（誰でもeavesdrop/own="*"を許可）を廃し、
`<policy user="{uid}">`（このプロセスを起動したuidに限定）に変更した。`context="default"`の
ブロックを持たないため、他uidからの接続は暗黙denyになる。
**検証:** レンダリングしたXMLでdbus-daemonが実際に起動することを単体で確認し、さらに
`e2e/test_smoke.py`・`e2e/test_isolation_invariants.py`（11テスト、実際のfcitx5起動と
DBus通信を伴う）が全PASSすることを確認した。

### IN-01: `test_edge_cases.py` のモジュール docstring が実在しない「ファイル下部の verify コマンド」を参照している

**Files modified:** `e2e/test_edge_cases.py`
**Commit:** `dc947e2`
**Applied fix:** docstringの参照先を、実際にnegative assertion（`git grep`相当）が存在する
`.planning/phases/02-core-conversion-flow/02-06-PLAN.md` のTask検証コマンドに書き換えた
（実コマンド文字列も引用し、将来の保守者が誤解しないようにした）。

## Skipped Issues

None — all 6 findings in scope were fixed.

## Final Verification (full suite, after all 6 fixes, in the fast-forwarded branch state)

| Check | Command | Result |
|---|---|---|
| Rust単体テスト | `(cd libsekka && cargo test)` | 218 + 9 = 227 passed, 0 failed（ベースラインと同一） |
| C++単体テスト | `ctest --test-dir fcitx5-sekka/build --output-on-failure` | 18/18 passed（ベースラインと同一） |
| E2E | `direnv exec . pytest e2e/ -q` | 66 passed in 25.68s（ベースラインの25.71秒とほぼ同一） |
| プロセス漏れ確認 | `/proc/*/exe` を`fcitx5`/`.fcitx5-wrapped`/`dbus-daemon`で照合（`pgrep -x`は使用せず） | 実行前後とも実デスクトップの本物のfcitx5（PID 635796、home-manager由来）のみが残存。隔離テスト用のfcitx5/dbus-daemonの孤児プロセスは0件 |

---

_Fixed: 2026-09-23T02:20:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
