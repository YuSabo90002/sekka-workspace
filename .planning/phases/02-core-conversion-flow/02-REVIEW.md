---
phase: 02-core-conversion-flow
reviewed: 2026-09-22T16:50:06Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - .gitignore
  - e2e/conftest.py
  - e2e/dbus_helpers.py
  - e2e/fixtures/mini-dict.skk
  - e2e/pytest.ini
  - e2e/test_edge_cases.py
  - e2e/test_isolation_invariants.py
  - e2e/test_key_operations.py
  - e2e/test_latency.py
  - e2e/test_smoke.py
  - e2e/test_symbol_number.py
  - e2e/test_uppercase_patterns.py
  - flake.nix
  - libsekka/src/capi.rs
  - libsekka/src/conversion.rs
  - libsekka/src/romaji.rs
findings:
  critical: 1
  warning: 4
  info: 1
  total: 6
status: issues_found
---

# Phase 02: Code Review Report

**Reviewed:** 2026-09-22T16:50:06Z
**Depth:** standard
**Files Reviewed:** 15
**Status:** issues_found

## Summary

Phase 02 で新規に追加されたのは、隔離 dbus-daemon + ヘッドレス fcitx5 を起動する pytest ハーネス（`e2e/conftest.py` / `e2e/dbus_helpers.py`）と、その上に乗る7本のテストファイル、`flake.nix` の devShell 拡張、および `libsekka/src/*.rs` への `#[cfg(test)]` 内の回帰テスト追加（本番コードは無変更）である。

`libsekka/src/capi.rs` / `conversion.rs` / `romaji.rs` の3ファイルは純粋なテスト関数の追加のみで、既存実装のふるまいをそのまま固定しており、バグ・品質上の懸念は見当たらなかった。

一方で `e2e/` ハーネス側は、スコープノートが名指しした「実デスクトップへの接続」「隔離バス/HOME/XDG_* からの逸脱」という観点では概ね堅牢に作られている（`assert_isolation_invariants` の3条件チェック、abstract socket の一意化、`DISPLAY`/`WAYLAND_DISPLAY` の明示的な unset、`<servicedir>` を書かないことによるサービス自動起動の構造的回避、など）。

しかし「失敗経路でプロセス・一時ディレクトリを残さない」という観点では、**fcitx5 起動待ちの例外処理が `TimeoutError` しか捕捉していない**という致命的な抜けがあり、これは起動待ち中に他の例外（DBus接続エラー等）が起きると `fcitx5` プロセスを一切終了させずにテストを異常終了させる（BLOCKER）。加えて、シグナル受信ループの無制限待機・devShell の `dbus-daemon` 未宣言・隔離バスのポリシーの緩さなど、堅牢性上の懸念を複数検出した。

## Critical Issues

### CR-01: `isolated_fcitx5` の起動待ち失敗時、`TimeoutError` 以外の例外で fcitx5 プロセスが未終了のまま漏れる

**File:** `e2e/conftest.py:427-439`

**Issue:**
```python
try:
    _wait_for_fcitx5_name(isolated_env["DBUS_SESSION_BUS_ADDRESS"], timeout=10.0)
except TimeoutError:
    _terminate_process(proc, name="fcitx5", log_path=log_path)
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    pytest.fail(
        "org.fcitx.Fcitx5 が制限時間内に名乗らなかった。fcitx5ログ:\n" + log_text
    )

try:
    yield proc
finally:
    _terminate_process(proc, name="fcitx5", log_path=log_path)
```
`_wait_for_fcitx5_name` の中身は `open_dbus_connection(bus=bus_address)` と `proxy.NameHasOwner(...)` の呼び出しであり、隔離バス側の dbus-daemon がこの直前のタイミングで落ちている・接続を拒否する等の理由で `ConnectionError` / `OSError` / jeepney 側の独自例外を送出する可能性がある。この経路は `except TimeoutError:` にマッチしないため、そのまま関数外へ伝播し、後続の `try: yield proc / finally: _terminate_process(...)` ブロックに一切到達しない。

結果として、**起動済みの実プロセスである fcitx5（sekka.so をロード済み、隔離バスに接続済み）が `_terminate_process` を一度も呼ばれずに残る**。このプロセスは pytest プロセスの子として動作を続け、テストセッションが正常終了しても回収されない可能性がある。スコープノートが名指しする「失敗経路で dbus-daemon/fcitx5 プロセスが孤児化する」ケースにそのまま該当する。

**Fix:** 起動待ちの例外種別を限定せず、`yield` を含む一連の処理全体を単一の `try/finally` で包み、どの例外が起きても必ず `_terminate_process` が1回呼ばれるようにする。
```python
try:
    try:
        _wait_for_fcitx5_name(isolated_env["DBUS_SESSION_BUS_ADDRESS"], timeout=10.0)
    except TimeoutError:
        log_text = (
            log_path.read_text(encoding="utf-8", errors="replace")
            if log_path.exists()
            else ""
        )
        pytest.fail(
            "org.fcitx.Fcitx5 が制限時間内に名乗らなかった。fcitx5ログ:\n" + log_text
        )
    yield proc
finally:
    _terminate_process(proc, name="fcitx5", log_path=log_path)
```

## Warnings

### WR-01: `flake.nix` の devShell が `dbus-daemon` を提供する `dbus` パッケージを宣言していない

**File:** `flake.nix:30-50`

**Issue:** `e2e/conftest.py` の `isolated_bus` フィクスチャは `shutil.which("dbus-daemon")` が見つからない場合 `pytest.fail("dbus-daemon が PATH に見つからない")` で即失敗する（conftest.py:333-335）。今回の差分で devShell に追加されたのは `python3.withPackages (ps: [jeepney pytest])` のみで（flake.nix:45-46）、`dbus`（`dbus-daemon` バイナリの提供元）は `nativeBuildInputs` にも `buildInputs` にも入っていない。`buildInputs` にある `fcitx5` の実行時依存として dbus ライブラリはリンクされるが、`mkShell` は明示的に列挙した派生物の `bin` しか PATH に足さないため、`fcitx5` パッケージが `dbus` を伝播ビルド入力として公開していない限り `dbus-daemon` は devShell の PATH には現れない。現状この開発機で E2E が通っているのは、システム側（home-manager 由来など）に既に `dbus-daemon` が入っているためであり、`nix develop` だけで完結する自己完結的な環境にはなっていない。

**Fix:**
```nix
nativeBuildInputs = with pkgs; [
  ...
  # E2Eテスト (Python)
  (python3.withPackages (ps: with ps; [ jeepney pytest ]))
  dbus  # dbus-daemon（隔離バス起動に必須）

  # ユーティリティ
  nkf
];
```

### WR-02: `drain_all` に絶対的な上限時間がなく、シグナルが連続到着し続けると無期限に停止し得る

**File:** `e2e/dbus_helpers.py:146-164`

**Issue:**
```python
def drain_all(conn, queue, settle: float = 0.1) -> Dict[Optional[str], list]:
    deadline = time.monotonic() + settle
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            conn.recv_messages(timeout=remaining)
            deadline = time.monotonic() + settle
        except TimeoutError:
            break
    ...
```
メッセージを1件受信するたびに `deadline` が `settle` 秒ぶん先送りされる設計のため、「静かになるまで」を待つ意図は理解できるが、何らかの理由でシグナルが途切れず届き続けた場合（例えば異常動作した fcitx5 が同じシグナルを連投する、あるいはバスに想定外のトラフィックがある場合）、このループは絶対的な打ち切り時間を持たないため無期限にブロックし得る。`pytest.ini` にも `pytest-timeout` 等の全体タイムアウト設定が無いため、この関数がハングすると pytest プロセスごと停止し、Ctrl-Cやジョブタイムアウトによる強制終了（SIGKILL 等）が発生した場合は `conftest.py` 側の `finally: _terminate_process(...)` が実行されず、隔離 dbus-daemon / fcitx5 が孤児プロセスとして残る。

**Fix:** `settle` による相対締切とは別に、絶対的な `hard_timeout` を導入する。
```python
def drain_all(conn, queue, settle: float = 0.1, hard_timeout: float = 5.0) -> Dict[Optional[str], list]:
    start = time.monotonic()
    deadline = start + settle
    while True:
        remaining = min(deadline, start + hard_timeout) - time.monotonic()
        if remaining <= 0:
            break
        try:
            conn.recv_messages(timeout=remaining)
            deadline = min(time.monotonic() + settle, start + hard_timeout)
        except TimeoutError:
            break
    ...
```

### WR-03: 隔離 dbus-daemon の stdout パイプが起動直後の1行読み取り以降まったく消費されない

**File:** `e2e/conftest.py:337-345`

**Issue:**
```python
log_fh = open(log_path, "wb")
proc = subprocess.Popen(
    [dbus_daemon_bin, f"--config-file={conf_path}", "--print-address", "--nofork"],
    stdout=subprocess.PIPE,
    stderr=log_fh,
)
log_fh.close()

address = _read_line_with_timeout(proc.stdout.fileno(), timeout=5.0)
```
`_read_line_with_timeout` はアドレス行（1行分）を読み終えた時点で戻り、以降このプロセスの生存期間中（`yield address` でテスト本体に制御が渡ってから `_terminate_process` されるまで）誰も `proc.stdout` を読み続けない。`dbus-daemon` が今後 stdout に追加出力を行うことは通常想定されていないが、OS のパイプバッファ（典型的に64KB）を超える書き込みが発生した場合、書き込み側の `dbus-daemon` が `write()` でブロックし、実質的にハングする典型的な「unread PIPE デッドロック」のリスクを構造的に抱えている。

**Fix:** アドレス取得後に stdout をバックグラウンドで読み捨てるドレインスレッド（もしくは `os.devnull` へリダイレクトし直す）を用意するか、最初から `--print-address` の出力先を専用の一時ファイルに切り替えて `subprocess.PIPE` を使わない設計にする。

### WR-04: 隔離バスの DBus ポリシーが abstract socket に対して過度に緩い

**File:** `e2e/conftest.py:52-64`

**Issue:**
```xml
<policy context="default">
  <allow send_destination="*" eavesdrop="true"/>
  <allow eavesdrop="true"/>
  <allow own="*"/>
</policy>
```
このポリシーは接続してきた全クライアントに対して無制限の `eavesdrop` と `own="*"` を許可する。バスは `unix:abstract=` で listen しており、abstract UNIX domain socket はファイルシステムのパーミッションビットによる保護を受けない（Linux のネットワーク名前空間全体で共有される名前空間であり、`/proc/net/unix` から名前を知ることができれば同じホスト上の別ユーザー・別プロセスからも接続できる）。一意なバス名（`sekka-e2e-{pid}-{uuid}`）が推測困難であることが唯一の防御線になっており、同一マシン上の他プロセスがこの名前を知り得た場合、実行中の使い捨て fcitx5 インスタンスに対して任意のメッセージ送受信・キーイベント注入が可能になる。実デスクトップへの越境ではないため影響は限定的だが、隔離用途のバスとしては不必要に広いポリシーである。

**Fix:** テストで実際に必要な権限（`send_destination`/`own` を特定の bus name か uid に絞る、`eavesdrop` を落とす）まで絞り込むか、少なくともコメントでこの trade-off を明示する。

## Info

### IN-01: `test_edge_cases.py` のモジュール docstring が実在しない「ファイル下部の verify コマンド」を参照している

**File:** `e2e/test_edge_cases.py:1-11`

**Issue:** モジュール docstring は「この読み（`wakarimasen` / `わかりません`）がミニ辞書に無いことは...`git grep` の negative assertion（本ファイル下部のverifyコマンド）で機械的に確認する」と述べているが、ファイル末尾（177行目）まで読んでも該当する `git grep` コマンドやそれに類するアサーションはこのファイル内に存在しない。おそらく別の場所（PLAN/VERIFICATION 等）で実施される想定のコマンドを指しているが、この docstring だけを読んだ将来の保守者は「このファイル自体に自動チェックがある」と誤解しかねない。

**Fix:** docstring の参照先を実際の検証コマンドが存在する場所（例: `.planning/phases/.../02-VERIFICATION.md` の該当コマンド）に明示するか、実際に `git grep` を用いた negative assertion をこのファイル内のテストとして追加する。

---

_Reviewed: 2026-09-22T16:50:06Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
