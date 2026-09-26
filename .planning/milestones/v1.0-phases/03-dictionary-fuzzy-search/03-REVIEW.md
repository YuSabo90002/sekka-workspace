---
phase: 03-dictionary-fuzzy-search
reviewed: 2026-09-23T14:09:35Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - e2e/conftest.py
  - e2e/pytest.ini
  - e2e/test_dict_error_e2e.py
  - e2e/test_dict_load.py
  - e2e/test_full_dict_latency.py
  - e2e/test_fuzzy_search.py
  - e2e/test_no_network.py
  - libsekka/bin/sekka-dict-tool.rs
  - libsekka/src/dictionary/dict_format.rs
  - libsekka/src/fuzzy.rs
findings:
  critical: 1
  warning: 1
  info: 1
  total: 3
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-09-23T14:09:35Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

指示どおり、本フェーズの実体は新規追加された5本のpytest E2Eファイルと`e2e/conftest.py`の拡張（`fulldict_db`/`cmake_master_dict`フィクスチャ、`sekka_session_factory`）に集中しており、`libsekka/src/dictionary/dict_format.rs`と`libsekka/bin/sekka-dict-tool.rs`は`git diff`で確認した限り完全にrustfmtの空白整形のみ（ロジック変更なし）、`libsekka/src/fuzzy.rs`はテストベクタの追加のみだった。

scope_noteが名指しした懸念点は個別に検証した。`test_no_network.py`の`strace`ログ解析は「socket(行が1件も無ければfail」という観測成立ガードが実際に機能しており、PIDプレフィックス除去の失敗パターンでも正しく検出できる形になっている。`test_dict_error_e2e.py`の`_assert_blocks_nothing`は`send_text`の`all()`判定・`UpdateFormattedPreedit`/`CommitString`のキー存在・`session.proc.poll()`の4点で多重に検出できており、辞書ロード失敗がfcitx5をクラッシュさせても入力をブロックさせても黙って緑にはならない。`test_fuzzy_search.py`の`Konnitiha`ケースは`xfail(strict=True)`のまま維持されている（`skip`への格下げなし）。`test_full_dict_latency.py`のコールド計測（D-85）は`sekka_session_factory`が1テスト1回制約でテストごとに新規fcitx5プロセスを起動するため、プロセス単位では構造的にコールドである。

一方で、`e2e/conftest.py`の新設フィクスチャ`sekka_session_factory`が、既存`isolated_fcitx5`が必須としている「ビルド成果物の鮮度チェック」（`sekka_addon_fresh`）を引き継いでいないことを見つけた。これは本フェーズの主要な検証対象（SC1・SC5・SC-007・D-88）を測る全E2Eテストが、`sekka.so`が最新のソースより古くても検出せずに実行されうることを意味し、検証フェーズの成果物としての証拠能力を損なうため、BLOCKERとして報告する。

## Critical Issues

### CR-01: `sekka_session_factory`がビルド成果物の鮮度チェックを引き継いでいない

**File:** `e2e/conftest.py:610` (対比対象の`isolated_fcitx5`) / `e2e/conftest.py:709`（欠落している`sekka_session_factory`）

**Issue:**
`isolated_fcitx5`フィクスチャは
```python
def isolated_fcitx5(isolated_env, isolated_home, mini_dict_db, sekka_addon_fresh):
```
のように`sekka_addon_fresh`フィクスチャに依存しており、これが`.sekka-prefix/lib64/fcitx5/sekka.so`のmtimeが`libsekka/src/**/*.rs`および`fcitx5-sekka/src/**/*`のどのソースファイルよりも新しいかを起動前に検査し、古ければ`pytest.fail`でビルドコマンドを提示して止める（`sekka_addon_fresh`のdocstring、`mini_dict_db`のdocstringにある「stale build で古い辞書を引く事故を防ぐ」という設計意図そのもの）。

しかし本フェーズで新設された`sekka_session_factory`（`e2e/conftest.py:709`）は
```python
def sekka_session_factory(isolated_env, isolated_home):
```
と、`sekka_addon_fresh`を依存に含めていない。`e2e/test_dict_load.py`、`e2e/test_full_dict_latency.py`、`e2e/test_fuzzy_search.py`、`e2e/test_dict_error_e2e.py`、`e2e/test_no_network.py`の全テスト関数を確認したが、いずれのテスト関数の引数リストにも`sekka_addon_fresh`は現れない（`grep`で確認済み）。

`sekka_session_factory`のdocstringは「内部の手順は既存の`isolated_fcitx5`＋`sekka_session`の本体をそのまま踏襲する」と明言しているが、実際にはこの鮮度チェックだけが欠落しており、記述と実装が食い違っている。

この結果、本フェーズが検証すべきSC1（フル辞書ロード、`test_dict_load.py`）・SC5/SC-001（Ctrl-J遅延、`test_full_dict_latency.py`）・SC-007（あいまい検索、`test_fuzzy_search.py`）・D-88（ネットワーク非通信、`test_no_network.py`）・D-90（辞書障害時の非ブロック、`test_dict_error_e2e.py`）のE2Eが、`libsekka`や`fcitx5-sekka`のソースを変更した直後にリビルドを忘れた状態でも、警告や失敗なしにそのまま実行され、古い`sekka.so`の挙動を「新しいコードの検証結果」として報告しうる。本フェーズはまさにあいまい検索（`fuzzy.rs`）やフル辞書パスの新規/変更ロジックを実機で検証するために作られており、この鮮度保証の欠落は検証フェーズの証拠価値そのものを損なう。

**Fix:**
```python
@pytest.fixture()
def sekka_session_factory(isolated_env, isolated_home, sekka_addon_fresh):
    """..."""
    ...
```
`sekka_addon_fresh`を依存に追加するだけでよい（返り値は使わないため、引数リストに加えるだけで既存の起動前チェックとしての効果が得られる）。

## Warnings

### WR-01: fcitx5起動・待機・後始末ロジックが`isolated_fcitx5`と`sekka_session_factory`の2箇所に重複している

**File:** `e2e/conftest.py:610-663`（`isolated_fcitx5`）および `e2e/conftest.py:709-807`（`sekka_session_factory`内`_factory`）

**Issue:**
プロファイル/`sekka.conf`の書き込み、`fcitx5`バイナリの探索、`Popen`の起動引数（`--enable=sekka,keyboard,dbus,dbusfrontend --disable=all -D`）、ログファイルのopen/close、`_wait_for_fcitx5_name`呼び出しとタイムアウト時の`pytest.fail`メッセージ組み立てが、`isolated_fcitx5`と`sekka_session_factory`の`_factory`関数にほぼ同一の形でそのまま複製されている。`sekka_session_factory`のdocstring自身が「既存の`isolated_fcitx5`の本体をそのまま踏襲する」と述べており、意図的な複製であることは分かるが、共通化されていないためCR-01のような「片方だけ更新され、もう片方は取り残される」種類のドリフトが今後も起こりやすい構造になっている。

**Fix:**
起動引数リストと待機・失敗処理を共通のプライベート関数（例: `_launch_fcitx5(env, home, *, launch_prefix=()) -> tuple[subprocess.Popen, Path]`）に切り出し、両フィクスチャから呼び出す形にすると、今回のような依存漏れを構造的に防げる。

## Info

### IN-01: `_terminate_process`のストリームクローズ処理とコメントが実体のないPIPE運用を前提にしたまま残っている

**File:** `e2e/conftest.py:144-153`

**Issue:**
```python
for stream in (proc.stdout, proc.stderr, proc.stdin):
    if stream is not None:
        try:
            stream.close()
        except Exception:  # noqa: BLE001
            pass
```
の直前のコメントは「subprocess.PIPE で開いたパイプ（isolated_busのproc.stdout）を明示的に閉じる」と説明しているが、`e2e/conftest.py`内で`_terminate_process`を呼ぶ3箇所（`isolated_bus`・`isolated_fcitx5`・`sekka_session_factory`）はいずれも`subprocess.PIPE`を使っていない（`isolated_bus`はWR-03の修正により`stdout=address_fh`というファイルへの直接リダイレクトに変更済み、他の2箇所も`stdout=log_fh`のファイルオブジェクト）。そのため`proc.stdout`等は常に`None`となり、このループは事実上のデッドコードになっている。動作上の実害はない（`None`チェックで安全にスキップされる）が、コメントが指す「isolated_busのproc.stdout」という根拠が現在のコードと一致しておらず、将来の読者を誤誘導しうる。

**Fix:** コメントを現状（PIPEを使っていない）に合わせて更新するか、実際に効果のないループとコメントごと削除する。

---

_Reviewed: 2026-09-23T14:09:35Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
