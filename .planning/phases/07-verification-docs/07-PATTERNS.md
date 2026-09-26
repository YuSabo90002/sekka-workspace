# Phase 7: 検証とドキュメント更新 - Pattern Map

**Mapped:** 2026-09-27
**Files analyzed:** 8（新規2 + 変更6）
**Analogs found:** 8 / 8（すべて同一リポジトリ内に強い自己参照アナログあり）

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `e2e/conftest.py`（変更: `_write_sekka_conf`のOptional化、`fcitx5_launcher._launch`/`sekka_restart_session_factory`への`env_overrides`追加、`package_prefix`フィクスチャ新設） | utility（pytestフィクスチャ基盤） | file-I/O + event-driven（隔離プロセス起動・環境変数配線） | 変更対象自身（既存の`_write_sekka_conf`/`_launch`/`mini_dict_db`） | exact（同ファイル内の既存フィクスチャの記法をそのまま延長） |
| `e2e/test_dictionary_search.py`（新規: D-129/D-131/D-132/D-133/D-134/D-135） | test | event-driven（プロセス起動→DBus往受信→通知待受） | `e2e/test_dict_error_notification.py` + `e2e/test_config_dictionary_path.py` | exact（通知受信は前者、GetConfig/SetConfig往復は後者をそのまま合成） |
| `e2e/test_user_dict_default_path.py`（新規: D-136） | test | event-driven（再起動をまたぐ永続化検証） | `e2e/test_learning_persistence.py` | exact（`sekka_restart_session_factory` + `_terminate_process`の型をそのまま使う） |
| `fcitx5-sekka/README.md` / `README.en.md`（変更: 設定表・辞書の探索節） | config（ドキュメント） | transform（実装 → 説明） | 変更対象自身（既存の設定表・NixOS節） | exact |
| `libsekka/README.md` / `README.en.md`（変更: `dump`例のパス） | config（ドキュメント） | transform | 変更対象自身（既存の`dump`コマンド例） | exact |
| `specs/001-fcitx5-sekka-impl/spec.md`（変更: FR-004/FR-005） | config（ドキュメント） | transform | 変更対象自身（既存FR文言） | exact |
| `specs/001-fcitx5-sekka-impl/quickstart.md`（変更: 辞書配置手順・トラブルシュート） | config（ドキュメント） | transform | 変更対象自身（既存の`sudo cp`手順） | exact |
| `specs/001-fcitx5-sekka-impl/research.md`（変更: パス表） | config（ドキュメント） | transform | 変更対象自身（既存パス表） | exact |

## Pattern Assignments

### `e2e/conftest.py`（変更, utility, file-I/O + event-driven）

**Analog:** 変更対象自身（`_write_sekka_conf`・`fcitx5_launcher._launch`・`assert_isolation_invariants`・`isolated_env`）

**現状の`_write_sekka_conf`**（`e2e/conftest.py:203`、シグネチャのみ確認済み）:
```python
def _write_sekka_conf(config_dir: Path, *, dict_db: Path, user_dict_db: Path) -> None:
```
この関数を「`dict_db`/`user_dict_db`が`None`なら該当行を書かない」に変える（D-130）。既存の全呼び出し元は`Path`を明示的に渡しているため、この変更は既存呼び出しの挙動を変えない。RESEARCH.mdのPattern 1に完全な新シグネチャ案あり（`Optional[Union[Path, str]] = None`、`str`は D-133 の旧既定値リテラルを直接書けるようにするため）。

**`_launch`の配線点**（`e2e/conftest.py:721`〜`761`、行番号は既存コードの実測位置）:
```
721:    def _launch(
734:        assert_isolation_invariants(isolated_env)
736:        xdg_config_home = Path(isolated_env["XDG_CONFIG_HOME"])
741:        _write_sekka_conf(
761:                env=isolated_env,
```
`env_overrides: Optional[Dict[str, str]] = None`を`_launch`引数へ追加し、`734`行目の`assert_isolation_invariants(isolated_env)`と`761`行目の`env=isolated_env`を、`env = dict(isolated_env); env.update(env_overrides or {})`で作った**同じローカル変数`env`**に向け直す（RESEARCH.md Pitfall 1）。`assert_isolation_invariants`本体（`conftest.py:79`）は変更不要——検査対象の5変数（`XDG_CONFIG_HOME`/`XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_STATE_HOME`/`XDG_RUNTIME_DIR`）に`XDG_DATA_DIRS`は含まれないため、`env`を渡す先を変えるだけで足りる。

**`isolated_env`本体**（`e2e/conftest.py:634`、フィクスチャ本体）は変更しない（RESEARCH.md Anti-Pattern：既存20ファイル超が現在値に暗黙依存）。上書きは`_launch`内のローカルコピーだけで行う。

**`sekka_restart_session_factory`**（`e2e/conftest.py:936`）にも同じ`env_overrides`引数を追加し、内部で`fcitx5_launcher`（`e2e/conftest.py:677`〜881, 936経由）へそのまま転送する。新しい起動ロジックの複製は禁止（03-REVIEW.md CR-01）。

**新設フィクスチャ`package_prefix`**（既存`mini_dict_db`/`learning_dict_db`と同じビルド呼び出しパターンに揃える）: RESEARCH.md「Pattern 3」の実装案をそのまま使う。`.sekka-prefix/share/fcitx5/{addon,inputmethod}/sekka.conf`を`shutil.copy`し、`sekka_dict_tool convert`で`<tmp>/share/fcitx5/sekka/master-dict.db`（0444）を生成する。

---

### `e2e/test_dictionary_search.py`（新規, test, event-driven）

**Analog1（通知受信）:** `e2e/test_dict_error_notification.py`

冒頭のdocstring形式（`e2e/test_dict_error_notification.py:1-16`、逐語）:
```python
"""辞書ロード失敗時に notifications アドオン経由で通知が飛ぶことを実機で
確認するE2E（D-105、FR-009の提示側）。
...
**Pitfall 5への対策:** 素朴な単発 `conn.receive()` は `Notify` より先に
`NameAcquired` 等の別メッセージを拾いうる。`FakeNotificationDaemon` は
`receive()` を締切付きループで回し、`MessageType.method_call` と
`HeaderFields.member` で自分が応答すべきメソッドだけを見分ける。到着待ちは
固定スリープによるポーリングではなく `threading.Event` で行う。
"""
```
`FakeNotificationDaemon`をこのファイルからそのまま`import`して再利用する（RESEARCH.md「Don't Hand-Roll」）。D-132（探索で見つからない）・D-135(b)（書込可能拒否）の通知本文照合に使う。通知の英語msgid（`fcitx5-sekka/src/sekka.cpp:504-528`、逐語、07-RESEARCH.md Code Examplesに引用済み）:
```cpp
notifyTexts.notFoundInSearchLocations =
    _("master dictionary not found in the search locations: ");
notifyTexts.writableRefused =
    _("refused to load the master dictionary for safety because its path is writable "
      "(deploying it root-owned with mode 644 is recommended): ");
```

**Analog2（GetConfig/SetConfig往復）:** `e2e/test_config_dictionary_path.py`

冒頭docstringとimport形式（`e2e/test_config_dictionary_path.py:1-27`、逐語）:
```python
"""FR-004（fcitx5設定フレームワークを通じて辞書ファイルパスの設定を提供する）の
E2E。D-106の核心（辞書パスの差し替えが、ファイル書き込みや`reloadConfig()`の
発火だけでなく、実際に新しい辞書だけが持つ語として候補列に現れるまで）を通す。

すべてのテストに`@pytest.mark.e2e`と`@pytest.mark.slow`を付け、
`sekka_session_factory`は1テスト1回だけ呼ぶ（D-Bus接続・fcitx5起動コストの
共有はしない。03-01のパターンに合わせる）。D-Busは`e2e/dbus_helpers.py`の
ヘルパーだけで叩き、新しい待受ループは自作しない。
"""

from __future__ import annotations

import pytest

from dbus_helpers import (
    CONTROL,
    KEYSYM,
    SEKKA_ADDON_URI,
    assert_no_signal,
    candidates_from_client_side_ui,
    config_option_types,
    drain_all,
    drain_until,
    get_config,
    process_key,
    send_text,
    set_config,
)
```
D-133（`GetConfig`が空を返す・conf書き戻し無し）・D-134（`SetConfig`での即時切替）は`get_config`/`set_config`（`e2e/dbus_helpers.py:151-186`）をそのまま使う。D-133の骨格は07-RESEARCH.md「Code Examples」節に既に書き下ろし済み（`_expected_legacy_dictionary_path()`ヘルパーを含む、D-79作法）。

**旧既定値をソースから読む**（D-79作法、`e2e/conftest.py`の`_expected_skkjisyo_sha256`と同型の新規ヘルパー案。ソース定数）:
```cpp
// Source: fcitx5-sekka/src/sekkaconfig.h:59
inline constexpr std::string_view kLegacyDefaultDictionaryPath = "/usr/share/fcitx5/sekka/master-dict.db";
```

**すべてのケース共通の骨格:** `@pytest.mark.e2e` + `@pytest.mark.slow`（`test_config_dictionary_path.py`の全テストに付与済みの規約）をそのまま踏襲する。

---

### `e2e/test_user_dict_default_path.py`（新規, test, event-driven）

**Analog:** `e2e/test_learning_persistence.py`

再起動＋ログ命名規約（`e2e/test_learning_persistence.py:336-358`、逐語）:
```python
def test_学習がSIGTERM再起動後も保持される(...):
    """SC3の合否E2E（SIGTERM経路）。`SekkaEngine::save()`（D-98②）実装後、
    SIGTERMで終了させて同じユーザー辞書パスで再起動したあとも、第1候補が
    ...
    """
    ...
        log_name="fcitx5-sc3-term-1.log",
    ...
    _terminate_process(session1.proc, name="fcitx5-sc3-term-1", log_path=session1.log_path)
    ...
        log_name="fcitx5-sc3-term-2.log",
```
D-136のテストも同じ命名規則（`log_name="fcitx5-<テスト固有名>-1.log"` / `"-2.log"`、RESEARCH.md Pitfall 5）を踏襲し、`_terminate_process`（`from conftest import _terminate_process`、`e2e/test_learning_persistence.py:61`）で完全終了させてから2回目を起動する。

`sekka_restart_session_factory`の使用箇所（`e2e/test_learning_persistence.py`全体で反復されるパターン）をそのまま流用し、1回目は`user_dict_path=None`かつ`env_overrides={"XDG_DATA_HOME": str(alt_xdg_data_home)}`で起動、2回目は同じ`env_overrides`で再起動して候補順の保持を確認する（RESEARCH.md Pattern 2・Pitfall 3）。

ファイル内容の直接検証が必要な場合は`sekka-dict-tool dump`を使うが、必ず`_terminate_process`後に呼ぶこと（RESEARCH.md Pitfall 4、`e2e/test_learning_persistence.py:155,181,204`のロック競合コメントを参照）。

---

### `fcitx5-sekka/README.md` / `README.en.md`（変更, config, transform）

**Analog:** 変更対象自身

**現状の設定表**（`fcitx5-sekka/README.md:85-86`、逐語）:
```
| 辞書パス | `/usr/share/fcitx5/sekka/master-dict.db` |
| ユーザー辞書パス | 空（`$HOME/.local/share/sekka/user-dict.db`） |
```
英語版（`fcitx5-sekka/README.en.md:89-90`、逐語）:
```
| Dictionary path | `/usr/share/fcitx5/sekka/master-dict.db` |
| User dictionary path | empty (`$HOME/.local/share/sekka/user-dict.db`) |
```
**変更方針（D-139）:** 両方とも「辞書パス」の既定値表記を「空（自動で探す）」に、「ユーザー辞書パス」を「空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`、未設定なら`~/.local/share/fcitx5/sekka/user-dict.db`）」に直す。現行の`sekka/user-dict.db`（`fcitx5`サブディレクトリ欠落）という誤記もここで正す。表の直後（または新設の節）に「辞書の探索」節を追加し、探索順（`XDG_DATA_HOME`→`XDG_DATA_DIRS`→fcitx5のインストール先）・明示指定時は探索しない・0444条件・見つからない場合の通知・v1.0旧既定値の扱いを書く（D-139の5項目）。NixOS向け説明は1〜2文に留める（D-140）。日英で同じ情報を持たせる（D-143）。表の書式（`|`区切りMarkdownテーブル）は既存構造をそのまま継続する。

---

### `libsekka/README.md` / `README.en.md`（変更, config, transform）

**Analog:** 変更対象自身

**現状の`dump`例**（`libsekka/README.md:68-72`、`libsekka/README.en.md:74-78`、逐語）:
```
ユーザー辞書の中身を確認するには `dump` を使う（fcitx5 が同じ辞書を開いている間は
...
./target/release/sekka-dict-tool dump ~/.local/share/sekka/user-dict.db
```
```
Use `dump` to inspect the contents of a user dictionary (it cannot run while fcitx5 has the
...
./target/release/sekka-dict-tool dump ~/.local/share/sekka/user-dict.db
```
**変更方針（D-141）:** パスを`~/.local/share/fcitx5/sekka/user-dict.db`に直す（`fcitx5`サブディレクトリの欠落を修正）。説明文の周辺は変更しない。

---

### `specs/001-fcitx5-sekka-impl/spec.md`（変更, config, transform）

**Analog:** 変更対象自身（FR-004/FR-005、`spec.md:368-370`にヒットあり。実際の記述本文は該当セクション参照）

**変更方針（D-142）:** FR-004（設定フレームワークを通じた辞書パス設定）とFR-005（KVS形式辞書の読み込み）の本文に、探索順・明示指定時の非フォールバック・0444条件を反映する。既存FRの文体（「システムは〜する」という規範文）をそのまま踏襲する。

---

### `specs/001-fcitx5-sekka-impl/quickstart.md`（変更, config, transform）

**Analog:** 変更対象自身

**変更方針（D-142）:** 辞書の配置手順（`sudo cp`で`/usr/share/fcitx5/sekka/`に置く例）とトラブルシュートを、探索仕様（Phase 6実装・本README節と同じ内容）に合わせる。既存の手順の書式（番号付き手順・コードブロック）は変更しない。

---

### `specs/001-fcitx5-sekka-impl/research.md`（変更, config, transform）

**Analog:** 変更対象自身

**変更方針（D-142）:** パス表を探索仕様に合わせる（README.mdの設定表修正と同じ内容・書式を踏襲）。

---

## Shared Patterns

### 隔離環境の起動配線（`env_overrides`）
**Source:** `e2e/conftest.py:721`（`_launch`）、`e2e/conftest.py:936`（`sekka_restart_session_factory`）
**Apply to:** `e2e/test_dictionary_search.py`、`e2e/test_user_dict_default_path.py`
**Rule:** `assert_isolation_invariants()`には必ず`env_overrides`適用後のローカル`env`を渡す（Pitfall 1）。`isolated_env`フィクスチャ本体は変更しない。

### `DictionaryPath`/`UserDictionaryPath`省略時の「未指定」表現
**Source:** `e2e/conftest.py:203`（`_write_sekka_conf`）
**Apply to:** D-130（探索経路）・D-136（ユーザー辞書既定パス）の全テストケース
**Rule:** `None`を渡して行自体を省略する。既存呼び出し元（`Path`を明示的に渡す）の挙動は変えない。

### 期待値をソース定数から読む（D-79）
**Source:** `fcitx5-sekka/src/sekkaconfig.h:59`（`kLegacyDefaultDictionaryPath`）、`e2e/conftest.py`の`_expected_skkjisyo_sha256`と同型
**Apply to:** D-133（旧既定値の直書き回避）

### 通知本文の英語msgid照合（LC_ALL=C）
**Source:** `fcitx5-sekka/src/sekka.cpp:504-528`
**Apply to:** D-132・D-135(b)

### 再起動をまたぐセッション管理とログ命名
**Source:** `e2e/conftest.py:936`（`sekka_restart_session_factory`）、`e2e/test_learning_persistence.py:336-358`
**Apply to:** D-136（TEST-02）

## No Analog Found

なし。全対象ファイルに同一リポジトリ内の強い自己参照アナログが存在する（本フェーズはE2Eハーネスの既存3ファイルの型を組み合わせるだけで新規パターンを持ち込まない。ドキュメント6ファイルも既存の表・節構造を変更するだけ）。

## Metadata

**Analog search scope:** `e2e/`, `fcitx5-sekka/README*.md`, `libsekka/README*.md`, `specs/001-fcitx5-sekka-impl/`
**Files scanned:** `e2e/conftest.py`, `e2e/test_dict_error_notification.py`, `e2e/test_config_dictionary_path.py`, `e2e/test_learning_persistence.py`, `e2e/dbus_helpers.py`, `fcitx5-sekka/src/sekka.cpp`, `fcitx5-sekka/src/sekkaconfig.h`, `fcitx5-sekka/README.md`, `fcitx5-sekka/README.en.md`, `libsekka/README.md`, `libsekka/README.en.md`, `specs/001-fcitx5-sekka-impl/spec.md`, `specs/001-fcitx5-sekka-impl/quickstart.md`, `specs/001-fcitx5-sekka-impl/research.md`
**Pattern extraction date:** 2026-09-27
