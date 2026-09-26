# Phase 2: コア変換フロー検証 - Pattern Map

**Mapped:** 2026-09-22
**Files analyzed:** 9（新規7、既存改訂2）
**Analogs found:** 3 / 9（残り6はリポジトリ内に直接の analog なし。規約のみ適用）

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|-----------------|---------------|
| `e2e/conftest.py` | test-fixture（pytest） | event-driven（プロセス起動・DBusシグナル） | なし（`libsekka/src/dictionary/user_dict.rs` のtempdirフィクスチャ規約のみ流用可） | no-analog |
| `e2e/dbus_helpers.py` | utility | request-response / event-driven | なし | no-analog |
| `e2e/fixtures/mini-dict.skk` | fixture data | file-I/O | なし | no-analog |
| `e2e/test_uppercase_patterns.py` | test | request-response | `libsekka/src/context.rs` の `#[cfg(test)] mod tests`（状態遷移の統合テスト） | role-match（言語・フレームワークは異なるが命名規約とAAA構造は流用） |
| `e2e/test_key_operations.py` | test | request-response | 同上 ＋ `fcitx5-sekka/test/focus_policy_test.cpp`（GoogleTestの1アサーション1意図コメント規約） | role-match |
| `e2e/test_symbol_number.py` | test | request-response | 同上 | role-match |
| `e2e/test_edge_cases.py` | test | request-response | 同上 | role-match |
| `flake.nix`（改訂） | config | — | 同ファイル内の既存 `nativeBuildInputs` リスト（自分自身が analog） | exact |
| `.planning/ROADMAP.md`（改訂） | config/doc | — | 同ファイル内の Phase 1.3 の成功基準改訂ブロック（D-30 と同型） | exact |

不具合修正が必要になった場合の対象（未定・発生したら）:

| File | Role | Data Flow | Closest Analog | Match Quality |
|------|------|-----------|-----------------|---------------|
| `libsekka/src/context.rs` / `conversion.rs` | state-machine | transform | 同ファイル自身の既存関数（`analyze_input`, `okuri_key_suffix` 等） | exact（修正は既存コードの隣に追加） |
| `fcitx5-sekka/src/sekka.cpp` | controller（fcitx5 addon） | event-driven | 同ファイル自身の `SekkaState::updatePreedit()` | exact |

## Pattern Assignments

### `e2e/conftest.py`（test-fixture, event-driven）

**Analog:** なし（`e2e/` ディレクトリ自体が未作成）。次点で規約として参照するのは
`libsekka/src/dictionary/user_dict.rs` の `テスト用辞書を作成()` と
`libsekka/src/dictionary/file_dict.rs` の `create_test_db()`。

**流用すべき規約**（コードそのものではなく設計思想）:

- テストごとに使い捨てのtempdir/tempdb を作り、関数の戻り値としてハンドルを返す
  （`(dict, tmp)` のタプル形。`TempDir` が drop 時に自動片付け）という「テスト間の状態共有をしない」
  思想を、E2E の HOME 使い捨て（D-53）にも踏襲する。
- ただし実装コードは `02-RESEARCH.md` の `## Code Examples`（`start_isolated_bus` /
  `write_profile` / `write_sekka_conf` / `wait_for_fcitx5_name`）を実機検証済みのベースとしてそのまま使う。
  これはこのセッションで実際に動かして確認したコードであり、リポジトリ内に対応する Python 資産が
  存在しない以上、RESEARCH.md が事実上の一次ソースになる。

**Teardown 規約**（`libsekka/src/dictionary/user_dict.rs` 由来、Rustでは自動drop）:

Python では自動GCに頼らず、pytest fixture の `yield` 後に明示 `finally` で
`terminate()` → `wait(timeout)` → `kill()` の順を踏むこと（RESEARCH.md Pitfall 5 が示す理由）。
Rust側の「暗黙のteardownに頼る」設計とは異なり、プロセスのteardownは明示的に書く。

---

### `e2e/dbus_helpers.py`（utility, request-response/event-driven）

**Analog:** なし。DBusアドレス定義・MatchRule構築・シグナル待受DSLはこのプロジェクトに前例がない。

**採用する規約:** `02-RESEARCH.md` の `drain_until()` ヘルパーをそのまま土台にする。ただし
`libsekka` 側のヘルパー命名規約（`テスト用辞書を作成()` のように**目的を表す日本語関数名**も
許容されている、`.planning/codebase/TESTING.md` L58-60）に倣い、E2E 専用ヘルパーは英語のAPI名
（jeepney/DBusの語彙に合わせる）と日本語のdocstring/コメントを併用してよい。

---

### `e2e/fixtures/mini-dict.skk`（fixture data, file-I/O）

**Analog:** なし。フォーマットは `libsekka/bin/sekka-dict-tool.rs` が読む SKK 形式に厳密に従う
（`読み /候補1/候補2;注釈/` 記法）。CONTEXT.md D-52 の必須エントリと `02-RESEARCH.md` の
「ミニ辞書生成コマンド」節に実例あり。

---

### `e2e/test_uppercase_patterns.py`, `e2e/test_key_operations.py`, `e2e/test_symbol_number.py`, `e2e/test_edge_cases.py`（test, request-response）

**Analog:** `libsekka/src/context.rs` の `#[cfg(test)] mod tests { ... }` ブロック（統合テスト部分）、
補助として `fcitx5-sekka/test/focus_policy_test.cpp`。

**命名パターン**（`.planning/codebase/TESTING.md` L56-60 で明文化済み、コピー元は
`libsekka/src/romaji.rs` / `libsekka/src/capi.rs` / `fcitx5-sekka/test/focus_policy_test.cpp`）:

```python
# テスト関数名は日本語可。「何を検証するか」を関数名自体で言い切る。
# 例（focus_policy_test.cpp の TEST(SekkaFocusPolicyTest, FocusOutDoesNotCommitPending) や
#     libsekka/src/capi.rs の nullポインタの解放は安全() に倣う）
def test_先頭大文字は漢字候補で確定表示される():
    ...

def test_ctrl_jの直後にcommitstringは出ない():
    ...
```

**AAA構造パターン**（`libsekka/src/context.rs`・`libsekka/src/candidate.rs` の統合テストに倣う。
`.planning/codebase/TESTING.md` L84-117 の Suite Organization がそのまま出典）:

```python
def test_送りあり大文字規則で感じに変換される(sekka_ic):
    # Arrange: セッションを確定表示状態の直前まで進める
    for ch in "kanJi":
        assert process_key(sekka_ic.conn, sekka_ic.addr, KEYSYM[ch]) is True

    # Act: Ctrl-J で変換をトリガーする
    assert process_key(sekka_ic.conn, sekka_ic.addr, KEYSYM["j"], state=CONTROL) is True

    # Assert: UpdateFormattedPreedit の中身をD-47どおり検証する
    preedit_sig = drain_until(sekka_ic.queue, "UpdateFormattedPreedit")
    assert preedit_sig.body[0] == [("感じ", 0)]
```

**「1アサーション1意図コメント」規約**（`fcitx5-sekka/test/focus_policy_test.cpp` L9-13 由来）:

```cpp
// D-14の核心。実フォーカス喪失（別アプリへ移りうる）では未コミットの文字列を
// コミットしない。
TEST(SekkaFocusPolicyTest, FocusOutDoesNotCommitPending) {
    EXPECT_FALSE(
        fcitx::commitPendingOnDeactivate(fcitx::EventType::InputContextFocusOut));
}
```

この「なぜその挙動を固定するのか（Dxx番号への参照）をコメントで先に書く」規約を、E2Eの各テスト
関数のdocstring/直前コメントにもそのまま適用する。テストコードは仕様の参照実装として読めることを
優先する（`.planning/codebase/TESTING.md` L423-425「Tests serve as documentation」）。

**具体的な打鍵列・アサーションの中身**は `02-RESEARCH.md` `## Code Examples` の
`test_nihongo_uppercase_to_kanji` を土台にする（このセッションで実機検証済み）。

---

### `flake.nix`（改訂, config）

**Analog:** 自分自身の既存 `nativeBuildInputs` リスト（`with pkgs; [...]` の平坦なリスト形式）。

**Core パターン**（`flake.nix` L30-43。既存の追記位置と粒度に倣う）:

```nix
nativeBuildInputs = with pkgs; [
  # Rust (fenix nightly)
  rustToolchain
  cargo-c
  rust-cbindgen
  pkg-config

  # C++
  cmake
  extra-cmake-modules
  gcc

  # テスト
  gtest

  # ユーティリティ
  nkf
];
```

既存はセクションコメント（`# Rust (fenix nightly)` 等）区切りでツールをグルーピングしている。
Python/E2E追加時もこの規約に従い、新しいコメント区切り（例: `# E2Eテスト (Python)`）を立てて
1エントリとして追加する。`02-RESEARCH.md` の Installation 節が示す形をそのまま使う:

```nix
# E2Eテスト (Python)
(python3.withPackages (ps: with ps; [ jeepney pytest ]))
```

`nix build`/`nix eval` での検証はWave 0で `checkpoint:human-verify` を1つ通すこと
（RESEARCH.md Package Legitimacy Audit）。

---

### `.planning/ROADMAP.md`（改訂, config/doc）

**Analog:** 同ファイル内、Phase 01.3 の成功基準改訂の扱い（L141「Background」節形式）。

D-50・D-30 と同じ「物差しを先に正してから測る」パターンで、Phase 2 の Success Criteria 節を
改訂する際は、Phase 01.3 の背景説明ブロックと同じ文体（「現在の文言の問題」→「改訂の方向」の
対比表形式、CONTEXT.md の D-50 に既に表がある）を流用する。新規の文章を書き下ろすのではなく、
D-50 の表をそのまま Success Criteria 節に転記する形で改訂すること。

---

### （発生時のみ）`libsekka/src/context.rs` / `conversion.rs` の不具合修正

**Analog:** 修正対象ファイル自身の既存関数群。`.planning/codebase/TESTING.md` の Error Testing
パターン（L363-400、エラーバリアントのmatch確認・`?`演算子伝播確認・panicケース確認の3パターン）
に従い、修正と同じPRで対応する `#[cfg(test)] mod tests` に回帰テストを1本追加する。

### （発生時のみ）`fcitx5-sekka/src/sekka.cpp` の不具合修正

**Analog:** `fcitx5-sekka/src/sekka.cpp` の `SekkaState::updatePreedit()` 自身
（`02-RESEARCH.md` Pitfall 1 で読了済みの capability 分岐、L114-146）。修正時は
`fcitx5-sekka/test/focus_policy_test.cpp` と同じ「モックなしで判定関数を直接検証する」設計
（`focuspolicy.h` のように、DBus/InputContextへの依存を切り離した純粋関数へロジックを抽出できるなら
そうする）を優先する。

## Shared Patterns

### テスト関数名は日本語可（プロジェクト全体規約）

**Source:** `.planning/codebase/TESTING.md` L56-60、実例は `libsekka/src/romaji.rs`
（`test_shi_chi_tsu`）、`libsekka/src/capi.rs`（`nullポインタの解放は安全`）、
`fcitx5-sekka/test/focus_policy_test.cpp`（`SekkaFocusPolicyTest.FocusOutDoesNotCommitPending`）
**Apply to:** `e2e/test_*.py` のすべてのテスト関数

### 「なぜ」をコメントで先に書く（Dxx参照）

**Source:** `fcitx5-sekka/test/focus_policy_test.cpp` の各 `TEST()` 直前コメント
**Apply to:** `e2e/test_*.py` の全テスト関数、`e2e/conftest.py` の不変条件assertブロック
（D-46の3条件チェック）

### tempdir/tempdb は明示ハンドルとして返し、使い捨てる

**Source:** `libsekka/src/dictionary/user_dict.rs` の `テスト用辞書を作成()`、
`libsekka/src/dictionary/file_dict.rs` の `create_test_db()`
**Apply to:** `e2e/conftest.py` の HOME/ユーザー辞書fixture（D-53の「テストごとに使い捨て」の
実装思想として流用。ただしPythonでは自動dropに頼らず明示teardownを書くこと）

### 観測用ヘルパーとシグナル捕捉ロジック

**Source:** `02-RESEARCH.md` `## Code Examples`（このセッションで実機検証済み。リポジトリ内に
対応する既存資産がないため、事実上この節が一次ソース）
**Apply to:** `e2e/conftest.py`, `e2e/dbus_helpers.py`, 全 `e2e/test_*.py`

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `e2e/conftest.py` | test-fixture | event-driven | `e2e/` ディレクトリ自体が未作成。プロセス起動・隔離DBus接続はリポジトリ内に前例なし。RESEARCH.mdのCode Examplesを一次ソースとする |
| `e2e/dbus_helpers.py` | utility | request-response/event-driven | DBus通信ヘルパーの前例なし |
| `e2e/fixtures/mini-dict.skk` | fixture data | file-I/O | SKKソースのコミット前例なし（`.sekka-prefix/share/sekka/` はビルド成果物でgit管理外） |
| `e2e/test_*.py`（4ファイル） | test | request-response | Python/pytestのテストファイルは初出。ただし命名規約・AAA構造・コメント規約はRustおよびGoogleTestの既存テストから流用可能（上記Pattern Assignments参照） |

## Metadata

**Analog search scope:** `libsekka/src/`（`context.rs`, `candidate.rs`, `romaji.rs`, `capi.rs`,
`conversion.rs`, `dictionary/*.rs`）、`fcitx5-sekka/test/`（`focus_policy_test.cpp`）、
`fcitx5-sekka/src/sekka.cpp`、`flake.nix`、`.planning/ROADMAP.md`、`.planning/codebase/TESTING.md`
**Files scanned:** 約10ファイル（うち analog として採用: 3、規約参照のみ: 2）
**Pattern extraction date:** 2026-09-22
</content>
