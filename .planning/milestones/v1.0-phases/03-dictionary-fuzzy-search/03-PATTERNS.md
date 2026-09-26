# Phase 3: 辞書・あいまい検索検証 - Pattern Map

**Mapped:** 2026-09-23
**Files analyzed:** 8（新規ファイル7、既存拡張1）
**Analogs found:** 8 / 8

このフェーズは検証フェーズであり、production コードの新規モジュールはほぼ無い。
新規ファイルの大半は `e2e/` 配下の pytest ファイルと `libsekka/src/*.rs` への
`#[cfg(test)] mod tests` 追記である。既存の `e2e/conftest.py` / `dbus_helpers.py` /
`test_latency.py` / `pytest.ini` がそのまま最良の analog になる。

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `e2e/conftest.py`（`fulldict_db` fixture 追加） | provider（pytest fixture） | file-I/O | `e2e/conftest.py` の `mini_dict_db`（244行付近） | exact（同一ファイル内の姉妹 fixture） |
| `e2e/test_dict_load.py`（新規、SC1: CMake生成物のロード） | test | request-response | `e2e/test_edge_cases.py` | role-match |
| `e2e/test_fuzzy_search.py`（新規、SC-007: 6類型のタイプミスベクタ） | test | request-response | `e2e/test_edge_cases.py`（構造）＋ `e2e/conftest.py` の `sekka_session` | exact |
| `e2e/test_full_dict_latency.py`（新規、SC-001: フル辞書のウォーム/コールド遅延） | test | streaming（遅延計測） | `e2e/test_latency.py` | exact |
| `e2e/test_dict_error_e2e.py`（新規、D-90: 辞書無し/壊れ2件） | test | request-response | `e2e/test_edge_cases.py`（エッジケース列挙の形） | role-match |
| `e2e/pytest.ini`（マーカー `fulldict` 追加） | config | - | `e2e/pytest.ini` | exact（同一ファイル） |
| `libsekka/src/kana_romaji.rs` または `libsekka/src/roman_index.rs`（D-82 修正に伴うテスト追加） | test | transform | `libsekka/src/fuzzy.rs` の `#[cfg(test)] mod tests`（106〜249行） | exact |
| `.planning/config.json`（`test_command` に `pytest e2e` を追加、D-80） | config | - | `.planning/config.json` 自身 | exact（同一ファイル） |

## Pattern Assignments

### `e2e/conftest.py` への `fulldict_db` fixture 追加（provider, file-I/O）

**Analog:** `e2e/conftest.py` の `mini_dict_db`（244〜267行）

**核となるパターン**（244〜267行、そのまま踏襲する）:
```python
@pytest.fixture(scope="session")
def mini_dict_db(tmp_path_factory) -> Path:
    subprocess.run(
        ["cargo", "build", "--release", "--bin", "sekka-dict-tool"],
        cwd=REPO_ROOT / "libsekka",
        check=True,
    )
    tool = REPO_ROOT / "libsekka" / "target" / "release" / "sekka-dict-tool"
    out_dir = tmp_path_factory.mktemp("mini-dict")
    db_path = out_dir / "mini-dict.db"
    subprocess.run(
        [str(tool), "convert", str(REPO_ROOT / "e2e" / "fixtures" / "mini-dict.skk"),
         "--output", str(db_path)],
        check=True,
    )
    return db_path
```

**フル辞書版で足すもの（D-78 / D-79）:**
- `mini_dict_db` の `cargo build --release --bin sekka-dict-tool` の呼び出しはそのまま流用。
- 入力ソースだけ SKK-JISYO.L の探索に差し替える。探索順は D-79 の既定候補（`/nix/store/*-skk-jisyo-l-*/share/skk/SKK-JISYO.L` → `$SEKKA_SKKJISYO_SOURCE` → `fcitx5-sekka/build/SKK-JISYO.L`）。見つけたファイルは `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256`（`c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40`）と `hashlib.sha256` で突合してから使う。一致しなければ次の候補へフォールバック、全滅なら `pytest.skip`（D-81。理由文字列に「フル辞書テストがN件skipされた」を残す）。
- `scope="session"`（Claude's Discretion 推奨どおり）。
- 出力パーミッションは `sekka-dict-tool` が既定で 0444 にするため、`_write_sekka_conf` へそのまま渡してよい（Claude's Discretion 欄が触れる CR-01 ガードと整合）。

**`_load_build_command` / `sekka_addon_fresh`（270〜308行）** も参照可能。フル辞書 fixture が「見つからない」場合のメッセージ整形パターンとして流用できる。

---

### `e2e/test_dict_load.py`（新規、SC1: CMake 生成物のロード検証）

**Analog:** `e2e/test_edge_cases.py`（テスト関数の書き方）＋ `e2e/conftest.py` の `isolated_fcitx5` / `sekka_session`

D-78 により、この1本だけは `-DSEKKA_BUILD_DICT=ON` の CMake install 成果物
（`fcitx5-sekka/CMakeLists.txt` 26〜87行、`install(FILES "${CMAKE_CURRENT_BINARY_DIR}/master-dict.db" ...)`）
を使う。ビルド生成物のパスをテスト側で解決し、`_write_sekka_conf` 相当の設定に渡す必要があるため、
`isolated_fcitx5` fixture をそのまま使わず、`DictionaryPath` だけ差し替えた変種 fixture を作るか、
`sekka.conf` を直接上書きする。

**テスト関数の型**（`e2e/test_edge_cases.py` 34〜60行の形をそのまま踏襲）:
```python
@pytest.mark.e2e
@pytest.mark.fulldict
def test_CMakeで生成したマスター辞書がロードされ変換に使われる(sekka_session):
    conn = sekka_session.conn
    addr = sekka_session.addr
    queue = sekka_session.queue

    assert all(send_text(conn, addr, "Nihongo"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)]
```

---

### `e2e/test_fuzzy_search.py`（新規、SC-007: D-83 の6類型）

**Analog:** `e2e/test_edge_cases.py`（テスト関数構造）＋ `e2e/dbus_helpers.py` の `candidates_from_client_side_ui`

D-84 のとおり、ベクタごとに合否粒度を変える。「第1候補で固める」4件は
`step["UpdateFormattedPreedit"][-1].body[0] == [(期待語, 0)]` の形（`test_edge_cases.py` 48行と同型）。
「上位5件」2件は `UpdateClientSideUI` を使う必要があるため `candidates_from_client_side_ui`
（`dbus_helpers.py` 195〜207行）で候補列を取り出し、`期待語 in texts[:5]` を assert する。

```python
@pytest.mark.e2e
@pytest.mark.fulldict
def test_転置_Nihognoは日本語が第1候補になる(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "Nihogno"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert step["UpdateFormattedPreedit"][-1].body[0] == [("日本語", 0)]

@pytest.mark.e2e
@pytest.mark.fulldict
def test_脱落_Henkaは変化が上位5件に入る(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "Henka"))
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    # 再Ctrl-Jで選び直しの候補列（UpdateClientSideUI）を出させる
    assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True
    step2 = drain_all(conn, queue, settle=0.1)
    texts, _cursor = candidates_from_client_side_ui(step2["UpdateClientSideUI"][-1])
    assert "変換" in texts[:5]
```

`Konnitiha`→今日は のベクタ（D-82 の赤いベクタ）は同じ形式で「第1候補固め」に入れ、修正前は
`xfail`（`strict=True`、修正後に外す）とするか、コメントで赤スタートである旨を明記する。

---

### `e2e/test_full_dict_latency.py`（新規、SC-001: D-85 / D-86）

**Analog:** `e2e/test_latency.py`（全体、1〜79行）

**ウォーム定常側**: `test_latency.py` の `TOTAL_ROUNDS=23` / `WARMUP_ROUNDS=3` /
`measure_ctrl_j_latency`（`dbus_helpers.py` 210〜221行）をそのまま流用し、
辞書 fixture だけ `fulldict_db` に差し替える。D-86 に従い `Nihongo` に加えて `Kanji` でも
同型のテスト関数をもう1本作る（パラメトライズしてもよい）。

```python
@pytest.mark.e2e
@pytest.mark.slow
@pytest.mark.fulldict
@pytest.mark.parametrize("word", ["Nihongo", "Kanji"])
def test_フル辞書でCtrl_JのE2E遅延が中央値と最大値ともに100ms未満である(sekka_session, word):
    # test_latency.py と同型のループ。send_text(conn, addr, word) に差し替え
    ...
```

**コールド初回側（D-85 新規）**: 既存の23回ループ構造とは別に、fcitx5 起動直後の
最初の1回だけを測る独立テストを作る。`isolated_fcitx5` fixture が返す `proc` の起動完了
（`_wait_for_fcitx5_name`）直後に `sekka_session` を張り、1回だけ `measure_ctrl_j_latency` を呼ぶ形。
`sekka_session` fixture 自体が `FocusIn` まで済ませてしまうため、コールド計測に使うには
`sekka_session` の中身（`e2e/conftest.py` 477〜499行）を参考にしつつ、計測直前まで
mmap page-fault を誘発する操作をしない専用 fixture を新設する必要がある。

---

### `e2e/test_dict_error_e2e.py`（新規、D-90: 辞書無し/壊れの2件）

**Analog:** `e2e/test_edge_cases.py` の構造 ＋ `fcitx5-sekka/test/dict_error_test.cpp`（境界値の作り方）

3種別の識別自体は `dict_error_test.cpp`（NotFoundPath / UnreadableFile / CorruptHeader、42〜111行）
が ctest で担保済みなので重複させない。E2E は「辞書が無い」「壊れている」の2件のみ、
`isolated_fcitx5` を使わず `DictionaryPath` に不正なパスを与えた変種 fixture で起動し、
SC3 前半（ローマ字入力と確定が平常どおり動く）を `test_edge_cases.py` の形式で確認する。

`CorruptHeader` の壊れたファイルの作り方は `dict_error_test.cpp` 91〜98行のとおり
「マジックバイトと一致しない64バイト」を書く（`\xAA` 64バイト）。Python 側では
`Path.write_bytes(b"\xaa" * 64)` で同じ入力を再現できる。

---

### `e2e/pytest.ini`（マーカー追加、D-81 / D-83）

**Analog:** `e2e/pytest.ini`（自身）

```ini
[pytest]
testpaths = .
python_files = test_*.py
python_functions = test_*
markers =
    e2e: 隔離fcitx5を実際に起動するテスト（D-43/D-45: ヘッドレスDBus経由の実プロセス起動）
    slow: テストごとのfcitx5起動待ちが支配的なテスト
    fulldict: フル辞書（SKK-JISYO.L由来）を使うテスト。ソースが見つからない環境ではskipする（D-81）
addopts = -ra
```

`-ra` は既にある（D-81 が要求する「skip 理由を沈黙させない」の実体）。追加するのは
`fulldict` マーカーの定義行のみ。

---

### `libsekka/src/*.rs` への D-82 修正に伴うテスト追加（test, transform）

**Analog:** `libsekka/src/fuzzy.rs` の `#[cfg(test)] mod tests`（106〜249行）

本家 `sekka-tests.el` 移植の作法（D-68 継承）をそのまま踏襲する: 関数名は日本語可、
`本家の値を実測してから期待値を固定する`。`Konnitiha`（訓令式）→`今日は` のベクタは
D-82 の①②③のどれを採るかで修正対象ファイルが変わる:
- ①なら `libsekka/src/roman_index.rs`（`length_ok` / 索引構築、45〜60行台）にテストを足す。
- ②なら `libsekka/src/kana_romaji.rs` の正準ヘボン表と `libsekka/src/romaji.rs` の入力表を
  接続する変更になるため、両ファイルにテストを足す。

いずれも `fuzzy.rs` の `mod tests` と同じ書式（`fn 名前_日本語() { ... assert!(...) }`、
コメントで本家参照元を明記）を踏襲する。

---

### `.planning/config.json`（D-80: `test_command` 拡張）

**Analog:** `.planning/config.json` 自身（4〜5行）

```json
"test_command": "(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)"
```

`build_command`（4行目）は変更不要（D-80 は `test_command` のみを対象とする）。
E2E がフル辞書を使うテストを含む以上、実行時間の増加（fcitx5起動待ちが支配的、D-80 の代償記載）
を承知の上で追加する。

## Shared Patterns

### 隔離環境フィクスチャ
**Source:** `e2e/conftest.py`（`isolated_home` / `isolated_bus` / `isolated_env` / `isolated_fcitx5` / `sekka_session`、311〜499行）
**Apply to:** すべての新規 `e2e/test_*.py`
新規テストは基本的に `sekka_session` fixture を受け取るだけでよい。フル辞書パスを使う
テストのみ `mini_dict_db` の代わりに新設する `fulldict_db` を経由した専用 fixture が要る
（`isolated_fcitx5` は `mini_dict_db` に固定依存しているため、フル辞書版には別名の
fixture 連鎖（例: `isolated_fcitx5_fulldict`）を新設するのが安全。既存のミニ辞書 E2E の
期待値・fixture 解決に影響を与えないため。D-77 の「ミニ辞書 E2E の期待値は動かさない」を守る）。

### DBus シグナル観測
**Source:** `e2e/dbus_helpers.py`（`drain_all` / `drain_until` / `candidates_from_client_side_ui` / `measure_ctrl_j_latency`）
**Apply to:** すべての新規 `e2e/test_*.py`
新規ヘルパー関数は原則追加不要（既存の関数群で D-78〜D-90 の全観測点をカバーできる）。

### 辞書ファイルのパーミッション制約（CR-01）
**Source:** `fcitx5-sekka/src/sekka.cpp:272` の `access(dictPath, W_OK)` ガード
**Apply to:** `fulldict_db` fixture、`e2e/test_dict_error_e2e.py` の「壊れている」ケース
`sekka-dict-tool convert` の出力は 0444。フル辞書 fixture が別の方法（例: 手書きでコピー）で
辞書ファイルを用意する場合、書き込み可能な状態で置くと CR-01 のガードに弾かれてロード自体が
失敗する（Phase 2.1 で実際に 31/66 fail を出した回帰、commit `c9bfcda`）。

### 本家参照の規律
**Source:** `libsekka/src/fuzzy.rs` のコメント規約（D-57/D-68 由来のコメント）
**Apply to:** `libsekka/src/roman_index.rs` または `kana_romaji.rs`/`romaji.rs` への D-82 修正
本家 URL・決定番号（D-XX）をコメントに明記し、実測値をそのままテストベクタに固定する。

## No Analog Found

なし。CONTEXT.md から抽出した全ファイルに既存 analog が見つかった（検証フェーズという性質上、
新規モジュールが無いため）。

## Metadata

**Analog search scope:** `e2e/`、`libsekka/src/`、`libsekka/bin/`、`fcitx5-sekka/test/`、
`fcitx5-sekka/CMakeLists.txt`、`fcitx5-sekka/cmake/`、`.planning/config.json`
**Files scanned:** 13（すべて `git ls-files` でトラック確認済み）
**Pattern extraction date:** 2026-09-23
