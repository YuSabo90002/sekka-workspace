# Phase 7: 検証とドキュメント更新 - Research

**Researched:** 2026-09-27
**Domain:** fcitx5 隔離E2Eハーネス（`e2e/conftest.py`）の拡張、`fcitx::StandardPaths`の実機挙動（PkgData探索・built-inパス）、DBus `GetConfig`/`SetConfig`往復、README（日英）・spec文書の辞書パス記述整合
**Confidence:** HIGH — 主要主張はすべて (a) このセッションでの `fcitx5-sekka/src/*.h`・`.cpp`・`e2e/*.py` の直読（行番号付き引用）、(b) ローカルの fcitx5 5.1.16（`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`、`which fcitx5` が指す実体）に対して**このセッションで実際にコンパイル・実行した独立プローブ**（`fcitx::StandardPaths::global()` を `XDG_DATA_DIRS` を一時prefixだけに絞った環境で呼び、`directories()`/`locate()` の実測結果を得た）、(c) Phase 6 の4本のSUMMARY（06-01〜06-04）に記録済みの実測、で確認済み。ネットワーク経由のドキュメント検索は行っていない（本フェーズの技術的核心はこのリポジトリ内のコードと、ローカルにインストール済みのfcitx5そのものの実測で閉じているため）。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### TEST-01 のハーネス（一時 prefix）
- **D-129:** TEST-01 の一時 prefix は「パッケージ相当」にする。`<prefix>/share/fcitx5/addon/sekka.conf` と `<prefix>/share/fcitx5/inputmethod/sekka.conf`（`.sekka-prefix/share/fcitx5/` の実物をコピー）、および `<prefix>/share/fcitx5/sekka/master-dict.db`（ミニ辞書、0444）を置く。`XDG_DATA_DIRS` はこの prefix の `share` **だけ**にする。fcitx5 は自分のインストール先の pkgdatadir を組み込みの探索先として常に持つ（06-01 SUMMARY で実測した3スロット構造）。そのため `XDG_DATA_DIRS` を絞ってもコアのアドオンは読める。これで NixOS のパッケージ構成をそのまま再現する。`FCITX_ADDON_DIRS` と `LD_LIBRARY_PATH`（`.so` の場所）は検証対象ではないので今のまま使う
- **D-130:** 探索経路を通すテストでは、`sekka.conf` に `DictionaryPath` の行を**書かない**（新規インストール相当の「未指定」）。空文字列を渡す経路は D-134（SetConfig）が担う。ハーネスの拡張は既存の呼び出しの既定挙動（明示パスを書く）を変えない、足すだけの変更にする。既存 E2E は無改変で通ること（TEST-03）
- **D-131:** TEST-01 の合否は「ミニ辞書にしか無い語が変換できること」で判定する。辞書が一時 prefix の1か所にしか無いことを、前提としてテスト内で固める。具体的には、隔離 `XDG_DATA_HOME` 配下に `fcitx5/sekka/master-dict.db` が無く、`.sekka-prefix/share` は `XDG_DATA_DIRS` に入っていないこと。D-46 の隔離不変条件（`assert_isolation_invariants`）は緩めない

#### E2E にする範囲（Phase 6 の申し送り4件をすべて E2E にする）
- **D-132:** （D-127 の到達）パッケージ相当の prefix に辞書を置かずに起動すると、探索で見つからない旨の通知が偽通知デーモンに届く。本文には探した場所が含まれる（少なくともユーザー側の置き場所）。入力は止まらない。既存の `test_dict_error_notification.py` の偽通知デーモンを流用する
- **D-133:** （PATH-05）`sekka.conf` に v1.0 の旧既定値 `DictionaryPath=/usr/share/fcitx5/sekka/master-dict.db` を書いて起動する。確かめるのは次の3点: 探索で prefix の辞書が読まれ変換できる、`GetConfig` の `DictionaryPath` が空を返す、`sekka.conf` は書き戻されない（D-122）
- **D-134:** （PATH-07）明示パス（辞書 A）で起動し、`SetConfig` で `DictionaryPath` を空にする。すると再起動なしで探索結果（prefix の辞書 B）へ切り替わり、B にしか無い語が候補に出る
- **D-135:** （PATH-03 と CR-01）次の2ケースを確かめる。(a) `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db` に 0444 で置いた辞書が prefix の辞書より優先される。(b) 同じ場所に 0644 で置くと CR-01 の拒否通知が出て、その候補は飛ばされ prefix の辞書で変換できる。2つの辞書は、それぞれにしか無い語で区別できるようにする

#### TEST-02（ユーザー辞書の既定パスと学習の永続化）
- **D-136:** `XDG_DATA_HOME` は、既定の `~/.local/share` と区別できる隔離 HOME 配下の別名ディレクトリに向ける（D-46(2)「XDG_* は HOME 配下」を守るため）。`UserDictionaryPath` は書かない。確かめるのは次の2点。(1) `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db` が作られ、`~/.local/share/fcitx5/sekka/user-dict.db` は作られない。(2) 学習 → SIGTERM 再起動のあとも第1候補が入れ替わったまま（既存の `test_learning_persistence.py` と `learning-dict.skk` の型を流用する）
- **D-137 [informational]（USER-02 を E2E にしない）:** `XDG_DATA_HOME` 未設定のケース（USER-02）は E2E にしない。D-46(2) の隔離不変条件と衝突するため。既存 GTest（`SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset` / `GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset`）で担保済みとする

#### TEST-03
- **D-138:** 3層ゲート（`cargo test` / `ctest` / `pytest e2e`）が全て緑であること。新しい E2E は既存の自動ゲート（Phase 3 D-80 で3層化した test_command）にそのまま載る場所に置く

#### 文書（DOC-01）: 辞書パスに触れている箇所はすべて直し、それ以外の v1.0 由来の文書ドリフトには手を出さない
- **D-139:** `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` を直す。まず設定表の既定値を実態に合わせる。辞書パスは「空（自動で探す）」にする。ユーザー辞書パスは「空（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`、未設定なら `~/.local/share/fcitx5/sekka/user-dict.db`）」にする。v1.0 から誤っていた `sekka/user-dict.db` の表記もここで直る。次に「辞書の探索」の節を足し、以下を書く:
  - 探索順（`XDG_DATA_HOME` → `XDG_DATA_DIRS` → fcitx5 のインストール先）
  - 明示指定したときは探索せず、そのパスが失敗しても他へフォールバックしないこと
  - 0444 の条件と、書き込み可能・壊れている・読めない候補は通知して次の候補へ進むこと
  - 見つからないときの通知に探した場所が出ること
  - v1.0 の旧既定値は空と同じに扱うこと
- **D-140:** NixOS 向けの説明は1〜2文に留める。内容は「prefix の `share` が `XDG_DATA_DIRS` に載っていれば設定は要らない」だけ。Nix パッケージの作成は Out of Scope なので、導入手順は書かない
- **D-141:** `libsekka/README.md` / `libsekka/README.en.md` にある `dump` の例のパスを、`~/.local/share/fcitx5/sekka/user-dict.db` に直す
- **D-142:** spec 文書は `specs/001-fcitx5-sekka-impl/` の3つを直す。
  - `spec.md`: FR-004 と FR-005 に探索順・明示指定・0444 を反映する
  - `quickstart.md`: 辞書の配置手順（`sudo cp` で `/usr/share/fcitx5/sekka/` に置く例）とトラブルシュートを、探索仕様に合わせる
  - `research.md`: パス表を探索仕様に合わせる

  上記以外のドリフト（`data-model.md` のヘッダ長、SymSpell 節、`tasks.md` など）は Backlog のまま触らない
- **D-143:** 日本語版と英語版の README は同じ情報を持つ（片方にだけ書かない）

### Claude's Discretion

- ハーネスの拡張の形（`fcitx5_launcher` に引数を足すか、別フィクスチャにするか）、一時 prefix を作るフィクスチャの粒度、新しいテストファイルの分け方
- D-134 / D-135 で2つの辞書を区別する方法（既存の `mini-dict.skk` と `learning-dict.skk` を使い分けるか、小さなフィクスチャを足すか）
- D-133 で旧既定値の文字列をテストに直書きするか、`sekkaconfig.h` の `kLegacyDefaultDictionaryPath` から読むか（D-79 の「期待値を直書きしない」作法に倣うかどうか）
- TEST-02 のマスター辞書を明示パスにするか探索にするか（テストの主題をユーザー辞書1つに絞る観点で決めてよい）
- 相対な `XDG_DATA_HOME` のケースは E2E にしなくてよい。fcitx5 5.1.16 は相対値を `HOME` に再アンカリングする（06-04 SUMMARY）
- README の「辞書の探索」の節をどこに置くか、節の見出し、表にするか箇条書きにするか

### Deferred Ideas (OUT OF SCOPE)

- v1.0 から持ち越した文書ドリフトのうち、辞書パスに関係しないもの（`data-model.md` のヘッダ長、SymSpell 節、`tasks.md` の削除済みセッター）。引き続き Backlog（REQUIREMENTS.md § Future Requirements）
- NixOS での導入手順（`environment.systemPackages` や `i18n.inputMethod.fcitx5.addons` との関係）。Nix パッケージを作るマイルストーンで扱う
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TEST-01 | `DictionaryPath`未指定・`XDG_DATA_DIRS`を一時prefixだけに向けた隔離fcitx5が、その辞書で変換できることをE2Eで確かめる | 「D-129の実測確認」「共有フィクスチャ`package_prefix`」節。`XDG_DATA_DIRS`を1エントリに絞っても3スロット構造（ユーザー/prefix/built-in）が保たれることをこのセッションのプローブで確認済み |
| TEST-02 | `XDG_DATA_HOME`を一時ディレクトリに向けたとき、ユーザー辞書がそこに作られ学習が永続化されることをE2Eで確かめる | 「D-136のハーネス変更」節。`sekka_restart_session_factory`のkwargs拡張と`env_overrides`の追加だけで実現できる |
| TEST-03 | 既存の3層テストゲートが変更後も全て通る | 「Validation Architecture」節。`.planning/config.json`の`test_command`は変更不要、新規E2Eは`e2e/test_*.py`に置くだけで自動的に載る |
| DOC-01 | README（日英）とspec文書に、辞書の探索順・明示指定による上書き・0444の条件を書く | 「DOC-01の現状棚卸し」節に全該当箇所を行番号・現行文言つきで列挙した |
</phase_requirements>

## Summary

本フェーズはアプリ側のコード（`fcitx5-sekka/src/`・`libsekka/src/`）を1行も変えない。Phase 6 が実装した探索・既定値読み替え・ユーザー辞書既定パスの機構を、隔離 fcitx5 の E2E で初めて実際に通す（06-01〜06-04 の全SUMMARYが「単体テストとソースassertionのみで固定し、実fcitx5では未確認」と繰り返し申し送っている4項目そのもの）ことと、README・spec文書をその機構の実態に合わせることが本フェーズの全体である。

**D-129の核心前提はこのセッションで実測により肯定された。** `fcitx::StandardPaths`のヘッダ（`standardpaths.h:107-114`）は「Built-in path is usually configured at build time, hardcoded」と明記しており、このセッションで実際にコンパイル・実行した独立プローブ（`XDG_DATA_DIRS`を本リポジトリの`.sekka-prefix/share`だけに絞った環境で`StandardPaths::global()`を呼ぶ）は次を示した:

```
$ env -i HOME=$TMPHOME XDG_DATA_HOME=$TMPHOME/.local/share \
    XDG_DATA_DIRS=/home/yuta/Documents/sekka-fcitx5/.sekka-prefix/share  ./probe
PkgData directories:
  /tmp/tmp.4MHII0gMgT/.local/share/fcitx5
  /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/share/fcitx5
  /nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/share/fcitx5
locate(PkgData, addon/dbus.conf)      = /nix/store/.../fcitx5-5.1.16/share/fcitx5/addon/dbus.conf
locate(PkgData, addon/sekka.conf)     = /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/share/fcitx5/addon/sekka.conf
locate(PkgData, inputmethod/sekka.conf) = /home/yuta/Documents/sekka-fcitx5/.sekka-prefix/share/fcitx5/inputmethod/sekka.conf
locate(PkgData, sekka/master-dict.db) = (空)
```

つまり `XDG_DATA_DIRS` を一時prefixの`share`だけに絞っても、fcitx5コアの`dbus.conf`は自分のコンパイル時pkgdatadir（built-in path、`XDG_DATA_DIRS`と無関係）から見つかり、Sekkaの`addon/sekka.conf`・`inputmethod/sekka.conf`は唯一のprefixエントリから正しく見つかる。`sekka/master-dict.db`が見つからないのは、`.sekka-prefix/share/fcitx5/`配下にまだそのファイルを置いていないため（想定通り。`.sekka-prefix/share/sekka/master-dict.db`という別系統のディレクトリ＝v1.0時代の旧sled形式が存在するが、探索対象の`share/fcitx5/sekka/`とはパスが異なるため混入しない）。D-129の設計はそのまま実装してよい。

**ハーネス拡張は既存コードへの追加2箇所で足りる。** `e2e/conftest.py`の`_write_sekka_conf()`（`:203-235`）を「`dict_db`/`user_dict_db`が`None`なら行を書かない」に変え、`fcitx5_launcher`の`_launch()`（`:721-786`）に`env_overrides: Optional[Dict[str,str]] = None`を足して`isolated_env`をシャローコピーした上書き済み辞書を使うだけで、TEST-01/TEST-02が要求する全ケース（未指定・旧既定値・`XDG_DATA_DIRS`/`XDG_DATA_HOME`の上書き）を既存呼び出し元の挙動を変えずに実現できる。D-46の`assert_isolation_invariants()`が検査する5変数（`:43-49`）に`XDG_DATA_DIRS`は含まれないため、これを上書きしても隔離不変条件には抵触しない。

**D-132/D-133/D-134/D-135の通知本文・DBus往復は、既存の3ファイルにある型をそのまま流用できる。** `test_dict_error_notification.py`の`FakeNotificationDaemon`、`test_config_dictionary_path.py`の`get_config`/`set_config`往復、`test_learning_persistence.py`の`sekka_restart_session_factory`＋`_terminate_process`の型は、いずれもこのフェーズが要求する新規シナリオに追加のDBus機構なしで適用できる。通知本文の英語msgid（`sekka.cpp:504-528`）はこのセッションで直読済みであり、下記Code Examples節に逐語で引用した。

**D-133の「書き戻されない」はソースの唯一の保存経路で裏付けられる。** `sekka.cpp`内で`fcitx::safeSaveAsIni`を呼ぶのは`SekkaEngine::setConfig()`内の1箇所（`sekka.cpp:331`）だけであり、コンストラクタ・`reloadConfig()`はいずれも読み込み専用の`readSekkaConfig()`を通るだけで保存を一切呼ばない。テストが`SetConfig`を一度も呼ばなければ`sekka.conf`のバイト列は起動前後で不変であるはずで、これはmtimeまたは内容の完全一致で機械的に確認できる。

**DOC-01は9箇所（README日英4節・libsekka README2行・spec文書3ファイル）に絞られる。** 全て行番号と現行文言を「DOC-01の現状棚卸し」節に列挙した。それ以外の既知の文書ドリフト（`data-model.md`のヘッダ長など）は対象外であり、触らないことを明示する。

**Primary recommendation:** `e2e/conftest.py`の`_write_sekka_conf`と`fcitx5_launcher`/`sekka_restart_session_factory`に上記2種類の追加パラメータ（オプション化・`env_overrides`）だけを加え、新しい共有フィクスチャ`package_prefix`（`<tmp>/share/fcitx5/{addon,inputmethod}/sekka.conf`をコピーし、指定した`.skk`ソースを`sekka-dict-tool convert`で`<tmp>/share/fcitx5/sekka/master-dict.db`（0444）に変換して置く）を新設し、TEST-01（D-129/D-131/D-132/D-133/D-134/D-135）を1つの新規`e2e/test_dictionary_search.py`に、TEST-02（D-136）を既存`test_learning_persistence.py`の隣に`e2e/test_user_dict_default_path.py`として追加する。README・spec文書の修正はコード変更を必要とせず、DOC-01の現状棚卸し節がそのままタスク分解の元になる。

## Architectural Responsibility Map

本プロジェクトはWebアプリではなくデスクトップIMEアドオン＋そのE2Eハーネスであるため、実際のレイヤーに対応づける。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| `XDG_DATA_HOME`/`XDG_DATA_DIRS`/built-inパスの解決 | fcitx5コア（`StandardPaths`、`libFcitx5Utils.so`） | — | Phase 6で確立済み。本フェーズは読むだけで変更しない |
| 探索・CR-01判定・通知組み立て | fcitx5-sekkaアドオン（`sekka.cpp`/`sekkadictpath.cpp`） | — | Phase 6で確立済み。本フェーズは読むだけで変更しない |
| 隔離dbus-daemon起動・fcitx5起動・teardown・隔離不変条件の検査 | E2Eハーネス（`e2e/conftest.py`） | — | 本フェーズが唯一変更する実行系。既存フィクスチャへの追加のみ（D-130） |
| 辞書ロード失敗の通知受信・DBus `GetConfig`/`SetConfig`往復の検証 | E2Eテスト（`e2e/test_*.py`） | E2Eハーネス | 既存の`FakeNotificationDaemon`・`dbus_helpers.get_config/set_config`を再利用するだけで新規DBus機構は不要 |
| 辞書パスの探索順・明示指定・0444条件の説明 | ドキュメント（README日英・spec文書） | — | コードの挙動を後追いで説明するだけで、挙動そのものは変えない（DOC-01はPhase 6の実装結果の記述） |

## Standard Stack

本フェーズは新しい外部パッケージを導入しない。既存のテスト・ドキュメント生成スタックをそのまま使う。

### Core（既存・確認済み。このマシンで実際に動作するバージョンを実測した）
| Tool | Version（実測） | Purpose | Why Standard |
|------|-----------------|---------|--------------|
| pytest | 9.0.2 | E2Eテストランナー（`e2e/pytest.ini`） | 既存3層ゲートの第3層。変更不要 |
| jeepney | 0.9.0 | 純Python DBusクライアント（`e2e/dbus_helpers.py`が依存） | 既存の全E2Eが依存。新規テストも同じAPIを使う |
| GoogleTest / CTest | CMake 4.1.2 / CTest 4.1.2 | C++単体テスト（`fcitx5-sekka/test/`） | 本フェーズでは新規GTestを追加しない（既存の06-01〜06-04の単体テストがそのまま残る） |
| cargo | 1.96.0-nightly | Rust側テスト（`libsekka`） | 3層ゲートの第1層。本フェーズは`libsekka`を変更しないので影響なし |
| dbus-daemon | 1.16.2 | 隔離セッションバス | 既存ハーネスがそのまま使う。`dbus-run-session`は使用禁止（D-46） |
| fcitx5 | 5.1.16 | 実IME本体（このセッションで実測: `which fcitx5`が指す`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/bin/fcitx5`） | BUILD-02の下限5.1.13を満たす |
| gettext（msgfmt/xgettext） | 0.26 | `po/ja.po`検査（既存E2Eが依存する場合の環境確認のみ、本フェーズはpo変更なし） | Phase 6が既に整備済み |

### Alternatives Considered
本フェーズで新規に検討すべき代替ライブラリは無い（既存スタックの再利用のみ）。

**Installation:** 不要（全て既にこの開発環境にインストール済み。上記バージョンは`command -v`＋`--version`でこのセッション中に実測した）。

## Package Legitimacy Audit

本フェーズは新しい外部パッケージを一切導入しない（`libsekka/Cargo.toml`・`fcitx5-sekka/CMakeLists.txt`・`e2e/`のPython依存はいずれも変更しない）。したがってPackage Legitimacy Gateの対象パッケージは無し。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

TEST-01/TEST-02のE2Eが辞書検索を通す経路（本フェーズはこの図の左側=テストコードだけを新設し、右側=製品コードは一切変更しない）:

```
[pytest テスト関数]
   │ 1. package_prefix フィクスチャ呼び出し（新設）
   ▼
[package_prefix: <tmp>/share/fcitx5/{addon,inputmethod}/sekka.conf をコピー
                  + sekka-dict-tool convert で <tmp>/share/fcitx5/sekka/master-dict.db を配置]
   │ 2. fcitx5_launcher(dict_path=None, env_overrides={"XDG_DATA_DIRS": tmp/"share"}) 呼び出し（拡張）
   ▼
[fcitx5_launcher._launch(): isolated_env をコピー→env_overrides適用→assert_isolation_invariants(env)
                            → _write_sekka_conf(dict_db=None なら行省略) → fcitx5 起動]
   │ 3. fcitx5プロセスが org.fcitx.Fcitx5 を名乗る
   ▼
[SekkaEngine コンストラクタ: readSekkaConfig() → openDictionaries()
   → resolveMasterDictionaryCandidates("", &StandardPaths::global)
   → walkDictionaryCandidates(候補列, loader)]  ← 製品コード。本フェーズは変更しない
   │ 4a. 見つかった場合                              │ 4b. 見つからない場合
   ▼                                                  ▼
[buildMasterDictionaryNotices() → 変換可能]   [notifyDictionaryErrors() → FakeNotificationDaemon.Notify]
   │                                                  │
   ▼                                                  ▼
[テスト: send_text/process_key でミニ辞書の語を確認]  [テスト: wait_for_notify() で本文を確認]
```

### Recommended Project Structure
```
e2e/
├── conftest.py                        # 拡張: _write_sekka_conf をOptional化、fcitx5_launcher/
│                                       #        sekka_restart_session_factory に env_overrides を追加、
│                                       #        package_prefix フィクスチャを新設
├── test_dictionary_search.py          # 新規: TEST-01（D-129/D-131/D-132/D-133/D-134/D-135）
├── test_user_dict_default_path.py     # 新規: TEST-02（D-136）
├── test_dict_error_notification.py    # 無改変（既存、流用元）
├── test_config_dictionary_path.py     # 無改変（既存、流用元）
└── test_learning_persistence.py       # 無改変（既存、流用元）
```
新規ファイルを2分けにする理由: TEST-01系は「一時prefix＋`XDG_DATA_DIRS`絞り込み」という共通セットアップを6ケース（D-129/131/132/133/134/135a/135b）共有するのに対し、TEST-02（D-136）は`XDG_DATA_HOME`だけを操作するテストであり前提条件が異なる（Claude's Discretion、ファイル分割は既存の`test_dict_error_notification.py`/`test_config_dictionary_path.py`/`test_learning_persistence.py`の1テーマ1ファイルという既存の粒度に合わせた）。

### Pattern 1: `_write_sekka_conf` のOptional化（D-130）
**What:** `dict_db`/`user_dict_db`を`Optional[Union[Path, str]]`にし、`None`のときはその行を書かない。文字列（実在しないパス文字列を含む）も受け付ける（D-133の旧既定値リテラルはファイルとして存在しない）。
**When to use:** 「未指定」（探索させる）ケースと「旧既定値の文字列をそのまま書く」ケースの両方。
**Example:**
```python
# Source: e2e/conftest.py:203-235 の既存実装をこう変える（新規シグネチャ案）
def _write_sekka_conf(
    config_dir: Path,
    *,
    dict_db: Optional[Union[Path, str]] = None,
    user_dict_db: Optional[Union[Path, str]] = None,
) -> None:
    lines = []
    if dict_db is not None:
        lines.append(f"DictionaryPath={dict_db}\n")
    if user_dict_db is not None:
        user_dict_db_path = Path(user_dict_db)
        user_dict_db_path.parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"UserDictionaryPath={user_dict_db}\n")
    conf_dir = config_dir / "fcitx5" / "conf"
    conf_dir.mkdir(parents=True, exist_ok=True)
    (conf_dir / "sekka.conf").write_text(
        "".join(lines) + "\n[TriggerKey]\n0=Control+j\n", encoding="utf-8"
    )
```
既存の全呼び出し元（`fcitx5_launcher._launch`)は`dict_path`/`user_dict_path`を常に具体的な`Path`で渡しているため、この変更は既存呼び出しの挙動を1バイトも変えない（D-130の「足すだけ」要件）。

### Pattern 2: `env_overrides` による `isolated_env` の局所的上書き（D-129/D-136）
**What:** `fcitx5_launcher`（および`sekka_restart_session_factory`）の`_launch`/`_factory`に`env_overrides: Optional[Dict[str, str]] = None`を追加し、`isolated_env`をコピーしてから上書きする。
**When to use:** `XDG_DATA_DIRS`を一時prefixだけに絞る（D-129）、`XDG_DATA_HOME`を隔離HOME配下の別名ディレクトリに向ける（D-136）。
**Example:**
```python
# Source: e2e/conftest.py:721-736 の既存実装への最小差分
def _launch(
    *,
    dict_path: Optional[Path] = None,      # 既存は Path 必須 → Optional化（D-130）
    user_dict_path: Optional[Path] = None,
    env_overrides: Optional[Dict[str, str]] = None,   # 新設
    ...
):
    env = dict(isolated_env)
    if env_overrides:
        env.update(env_overrides)
    assert_isolation_invariants(env)   # 既存はisolated_envそのものを渡していた点に注意

    xdg_config_home = Path(env["XDG_CONFIG_HOME"])
    _write_profile(xdg_config_home)
    _write_sekka_conf(xdg_config_home, dict_db=dict_path, user_dict_db=user_dict_path)
    ...
    proc = subprocess.Popen([...], env=env, ...)   # isolated_env ではなく env を使う
```
`assert_isolation_invariants`が検査する5変数（`XDG_CONFIG_HOME`/`XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_STATE_HOME`/`XDG_RUNTIME_DIR`、`conftest.py:43-49`）に`XDG_DATA_DIRS`は含まれないため、D-129の上書きはD-46(2)に抵触しない。D-136の`XDG_DATA_HOME`上書きは、隔離`isolated_home`配下の別名ディレクトリ（例: `isolated_home / "xdg-data-home-alt"`）を指す限り`is_relative_to(home_path)`を満たし続ける。

### Pattern 3: 共有フィクスチャ `package_prefix`（D-129/D-131/D-133/D-134向け）
**What:** `.sekka-prefix/share/fcitx5/{addon,inputmethod}/sekka.conf`をコピーし、指定した`.skk`ソースを`sekka-dict-tool convert`で`<tmp>/share/fcitx5/sekka/master-dict.db`（0444）に変換して配置する、パラメータ化フィクスチャ。
**When to use:** TEST-01の全ケース（D-129〜D-135）とTEST-02のマスター辞書（Claude's Discretionで明示パスを選ぶ場合は不要）。
**Example:**
```python
# 新設フィクスチャ案（既存の mini_dict_db / learning_dict_db と同じビルド呼び出しパターンに揃える）
@pytest.fixture()
def package_prefix(tmp_path_factory, sekka_dict_tool):
    def _make(skk_source: Path) -> Path:
        prefix = tmp_path_factory.mktemp("package-prefix")
        fcitx5_share = prefix / "share" / "fcitx5"
        for sub in ("addon", "inputmethod"):
            dst = fcitx5_share / sub
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy(
                SEKKA_PREFIX / "share" / "fcitx5" / sub / "sekka.conf",
                dst / "sekka.conf",
            )
        dict_dir = fcitx5_share / "sekka"
        dict_dir.mkdir(parents=True, exist_ok=True)
        db_path = dict_dir / "master-dict.db"
        subprocess.run(
            [str(sekka_dict_tool), "convert", str(skk_source), "--output", str(db_path)],
            check=True,
        )
        return prefix  # 呼び出し側が env_overrides={"XDG_DATA_DIRS": str(prefix / "share")} を組む
    return _make
```
このセッションで確認した通り（Summary節のプローブ結果）、`.sekka-prefix/share/fcitx5/addon/sekka.conf`は`Library=sekka`という相対名しか持たず絶対パスを含まないため、単純コピーでよい（`fcitx5-sekka/src/sekka.h` / `.sekka-prefix/share/fcitx5/addon/sekka.conf`をこのセッションで直読して確認済み）。

### Anti-Patterns to Avoid
- **`isolated_env`フィクスチャ自体を書き換える:** 既存の全E2E（20ファイル超）が現在の`isolated_env`の値（`XDG_DATA_DIRS = .sekka-prefix/share:fcitx5_prefix/share`）に暗黙に依存している。フィクスチャ本体を変えず、`_launch`内で局所的に上書きするPattern 2の形を必ず取ること（D-130の「既存呼び出しの既定挙動を変えない」の直接的な帰結）。
- **`fcitx5_launcher`の鮮度検査・隔離不変条件検査を新規フィクスチャ側に複製する:** 03-REVIEW.md CR-01が既に「起動ロジックの二重化」を禁止している。新規テストは必ず`fcitx5_launcher`（または`sekka_restart_session_factory`）を経由し、直接`subprocess.Popen`しない。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 通知の受信・記録 | 新しい偽DBusサービス | `test_dict_error_notification.py`の`FakeNotificationDaemon`をそのままimportして再利用 | 既にD-127スタイルの束通知・`wait_for_notify_count`まで実装済み。重複実装は保守コスト増 |
| `GetConfig`/`SetConfig`往復 | 新しいDBusヘルパー | `e2e/dbus_helpers.py`の`get_config`/`set_config`（`:151-186`） | 既存の型シグネチャ（`("a{sv}", {...})`）を再利用しないと既存テストとの一貫性が崩れる |
| 再起動をまたぐセッション管理 | 新しい起動・teardownループ | `sekka_restart_session_factory`（`conftest.py:935-990`） | `log_name`のログ切り詰め回避・`wait_for_exit`によるプロセス完全終了待ちなど、Pitfallが既に埋め込まれている |
| 旧既定値の期待値文字列 | テストへの直書き | `fcitx5-sekka/src/sekkaconfig.h`から正規表現で読む（D-79の作法、下記Code Examples） | ソース側が将来変わってもテストが黙って古い文字列を使い続ける事故を防ぐ（`_expected_skkjisyo_sha256`と同型） |
| 辞書変換 | 新しい辞書生成コード | `sekka_dict_tool`フィクスチャ＋`sekka-dict-tool convert`（既存） | Phase 6以前から確立済み。0444出力もツール側の既定 |

**Key insight:** 本フェーズはE2Eハーネスの「配線」フェーズであり、通知・DBus往復・再起動管理のいずれも既に3つの既存テストファイルで実装済みの型がある。新規に書くべきはフィクスチャの小さな拡張（Optional化・`env_overrides`・`package_prefix`）と、それらを組み合わせるテスト関数の本体だけである。

## Common Pitfalls

### Pitfall 1: `isolated_env`をそのまま`assert_isolation_invariants`に渡すと上書きが検査されない
**What goes wrong:** `env_overrides`を適用した後のコピー`env`ではなく、元の`isolated_env`を`assert_isolation_invariants()`に渡してしまうと、上書き後の実際の起動環境が検査されない。
**Why it happens:** 既存の`_launch`実装（`conftest.py:733`）は`assert_isolation_invariants(isolated_env)`という素の変数名を渡している。Pattern 2の変更では、この呼び出しを新しいローカル変数`env`に向け直す必要がある。
**How to avoid:** `env = dict(isolated_env); env.update(env_overrides or {})`の**あと**に`assert_isolation_invariants(env)`を呼ぶ。`subprocess.Popen(..., env=env)`も同じ`env`を使う。
**Warning signs:** テストが「隔離のはずなのに実際は`XDG_DATA_DIRS`が上書きされていない」ように見える（元の`isolated_env`の値のまま起動している）。

### Pitfall 2: `dict_path=None`のデフォルトフォールバックが「探索」ではなく「エラー」になる既存コード
**What goes wrong:** `fcitx5_launcher._launch`の現在の実装は`dict_path: Path`（必須）であり、呼び出し時に`None`を渡すと`_write_sekka_conf`が`f"DictionaryPath={None}\n"`のような壊れた行を書いてしまう。
**Why it happens:** 現在のコード（`conftest.py:721-724`, `741-743`）は`dict_path`が常に具体的なパスであることを前提にしている。
**How to avoid:** `_launch`のシグネチャを`dict_path: Optional[Path] = None`に変え、`_write_sekka_conf`呼び出し側で`dict_db=dict_path`（`None`ならOptional化された`_write_sekka_conf`が行自体を省略する）とする。Pattern 1とPattern 2は必ずセットで変更すること。
**Warning signs:** `sekka.conf`に`DictionaryPath=None`という文字列がそのまま書かれる（`readAsIni`はこれを非空の明示パスとして読み、「探索」ではなく「`None`という名前のファイルが見つからない」エラーになる）。

### Pitfall 3: `user_dict_path`省略時の既存フォールバックパスが実際のv1.1既定パスと食い違う
**What goes wrong:** `fcitx5_launcher._launch`の既存フォールバック（`conftest.py:738-740`）は`user_dict_path`省略時に`isolated_home / ".local" / "share" / "sekka" / "user-dict.db"`を明示的に書く。これは`fcitx5`サブディレクトリを含まず、Phase 6が実装した実際の既定パス（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）とは異なる文字列である。
**Why it happens:** このフォールバックはPhase 2〜3時点のもので、v1.0の（誤った）README表記に近い形のまま残っている。既存テストのほとんどは`user_dict_path`を明示的に渡すため、このフォールバックの不整合は実害としては表面化していない。
**How to avoid:** D-136のテスト（TEST-02）は必ず`user_dict_path`を明示的に`None`にして`UserDictionaryPath`の行自体を省略させ（Pattern 1）、この既存フォールバック文字列に依存しないこと。このフォールバック自体を「正しいパスに直す」修正は本フェーズのスコープ外（D-130「既存呼び出しの既定挙動を変えない」、かつこの値は実際には使われても捨て置かれるだけの経路であり挙動上の実害はない）。
**Warning signs:** `UserDictionaryPath`を省略したはずのテストで、なぜか`.local/share/sekka/user-dict.db`（`fcitx5`を含まない）というファイルが作られている。

### Pitfall 4: `sekka-dict-tool dump`はfcitx5が辞書を開いている間はロック競合で失敗する
**What goes wrong:** D-136のTEST-02で「ユーザー辞書ファイルの中身」を確認したくなった場合、fcitx5が起動中のままダンプすると必ず失敗する。
**Why it happens:** sledの単一プロセス排他ロック（非ブロッキング）（既存の`test_learning_persistence.py:148-160`のdocstringに記録済み）。
**How to avoid:** D-136の合否は「候補順（第1候補）」または「ファイルの存在有無」で判定し、`dump`によるファイル内容検証が必要な場合は`_terminate_process`で完全終了させたあとに呼ぶ（既存の`test_学習した頻度がユーザー辞書ファイルの中身として残る`と同じ順序）。
**Warning signs:** `sekka-dict-tool dump`が非0終了で失敗し、標準エラーに"fcitx5"を示唆する文言が出る。

### Pitfall 5: `log_name`を複数起動で使い回すとログが切り詰められる
**What goes wrong:** D-136で「学習→SIGTERM再起動」の2回起動を行う際、`log_name`を省略（既定`"fcitx5.log"`）したまま2回呼ぶと、2回目の起動が1回目のログを`open(..., "wb")`で切り詰める。
**Why it happens:** `fcitx5_launcher`のdocstring（`conftest.py:697-700`）に明記済みの既知の挙動。
**How to avoid:** 既存の`test_学習がSIGTERM再起動後も保持される`と同じ命名規則（`log_name="fcitx5-<テスト固有名>-1.log"` / `"-2.log"`）を新規テストでも踏襲する。

### Pitfall 6: 一時prefixの`addon/sekka.conf`をコピーし忘れて`OnDemand`アドオンが登録されない
**What goes wrong:** `package_prefix`フィクスチャが`inputmethod/sekka.conf`だけをコピーし`addon/sekka.conf`を忘れると、Sekkaが入力メソッドとして登録されず`DefaultIM=sekka`の解決に失敗する（既存の`_write_profile`のPitfall 2と同型の失敗）。
**Why it happens:** 2つのconfファイルは別ディレクトリ（`addon/`と`inputmethod/`）にあり、どちらか片方だけコピーしても起動自体はエラーにならず、症状が「ProcessKeyEventが常にfalseを返す」という間接的な形で出る。
**How to avoid:** Pattern 3の`package_prefix`実装は両方を必ずコピーする（このセッションで両ファイルの内容を直読済み、上記Summary節のプローブでも両方の`locate()`成功を確認済み）。

## Code Examples

### 通知本文の英語msgid（LC_ALL=C、D-132/D-135(b)がこのまま照合できる）
```cpp
// Source: fcitx5-sekka/src/sekka.cpp:504-528（このセッションでReadして確認済み、逐語引用）
notifyTexts.writableRefused =
    _("refused to load the master dictionary for safety because its path is writable "
      "(deploying it root-owned with mode 644 is recommended): ");
notifyTexts.notFound = _("master dictionary not found: ");
notifyTexts.unreadable = _("cannot open the master dictionary (check the permissions): ");
notifyTexts.corrupt =
    _("the master dictionary is corrupt (invalid format or version): ");
notifyTexts.other = _("failed to load the master dictionary: ");
notifyTexts.notFoundInSearchLocations =
    _("master dictionary not found in the search locations: ");
```
D-132（探索で見つからない）のテストは`fake_notification_daemon.notifications[0][4]`（body）に`"master dictionary not found in the search locations: "`という接頭辞と、その後に続く探索場所の要約（`summarizeSearchLocations`、先頭3件＋"+N"畳み）が含まれることを確認する。D-135(b)（書き込み可能拒否）は`"refused to load the master dictionary for safety because its path is writable"`を確認する（既存`test_書き込み可能なマスター辞書パスを拒否したとき通知が飛ぶ`が`"writable"`という部分文字列で確認している手法をそのまま使える）。

### 旧既定値をソースから読む（D-79作法、D-133向け）
```python
# 既存の _expected_skkjisyo_sha256（conftest.py:263-275）と同型のヘルパーを新設する案
def _expected_legacy_dictionary_path() -> str:
    """fcitx5-sekka/src/sekkaconfig.h の kLegacyDefaultDictionaryPath を読む
    （D-79: 期待値をテスト側へ直書きしない）。"""
    header_path = REPO_ROOT / "fcitx5-sekka" / "src" / "sekkaconfig.h"
    text = header_path.read_text(encoding="utf-8")
    match = re.search(
        r'kLegacyDefaultDictionaryPath\s*=\s*"([^"]+)"', text
    )
    if not match:
        pytest.fail(f"{header_path} から kLegacyDefaultDictionaryPath を取り出せませんでした")
    return match.group(1)
```
参照元の定数定義（このセッションでReadして確認済み、逐語引用）:
```cpp
// Source: fcitx5-sekka/src/sekkaconfig.h:59
inline constexpr std::string_view kLegacyDefaultDictionaryPath = "/usr/share/fcitx5/sekka/master-dict.db";
```

### D-133テストの骨格（GetConfigが空を返し、confが書き戻されないことの確認）
```python
def test_旧既定値のDictionaryPathで起動すると探索に切り替わりconfは書き戻されない(
    package_prefix, sekka_dict_tool, fcitx5_launcher, isolated_env,
):
    prefix = package_prefix(_MINI_DICT_SKK)  # D-129と同じ共有フィクスチャ
    legacy_path = _expected_legacy_dictionary_path()

    # _write_sekka_conf 呼び出しを差し替えるため、dict_path に文字列そのものを渡す
    # （Pattern 1: dict_db は Union[Path, str] を受け付ける）。
    proc, log_path = fcitx5_launcher(
        dict_path=legacy_path,
        env_overrides={"XDG_DATA_DIRS": str(prefix / "share")},
    )
    conf_path = Path(isolated_env["XDG_CONFIG_HOME"]) / "fcitx5" / "conf" / "sekka.conf"
    before = conf_path.read_bytes()

    # ... 変換確認（ミニ辞書の語がprefixから読み込まれていること）...

    value, _desc = get_config(session.conn, SEKKA_ADDON_URI)
    assert value[1]["DictionaryPath"] == ("s", ""), (
        f"旧既定値が読み替えられずGetConfigに残っている: {value[1]['DictionaryPath']}"
    )

    after = conf_path.read_bytes()
    assert before == after, "sekka.confが起動だけで書き戻されている（D-122違反）"
```

## State of the Art

本フェーズはこのリポジトリの過去実装（Phase 6）を検証するだけであり、外部の「業界標準」の変遷は関係しない。唯一関連する事実は、fcitx5の`StandardPaths`クラス自体が5.1.13で追加された比較的新しいAPIであり（Phase 6 RESEARCH.mdが確認済み）、その`directories()`/`locate()`が返す3スロット構造（ユーザー・システム・built-in）は本フェーズのE2E設計の前提としてこのセッションで再確認済みという点のみである。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `sekka-dict-tool convert`の既定出力モードが常に0444であることは、Phase 3〜6のSUMMARY記載を前提にしており、本セッションでは`sekka-dict-tool`を実行して直接確認していない（既存`fulldict_db`/`cmake_master_dict`フィクスチャのassertでは確認されているが、本セッションではそのコードを読んだのみ） | 「共有フィクスチャ`package_prefix`」節 | 0444でなければD-135(b)（書き込み可能拒否）の対照実験の前提が崩れる。planner はテスト内で`db_path.stat().st_mode & 0o222 == 0`を明示的にassertし、既存の`fulldict_db`フィクスチャと同じ確認を新規フィクスチャにも入れることでこのリスクを消せる |
| A2 | `.sekka-prefix/share/fcitx5/addon/sekka.conf`と`inputmethod/sekka.conf`は絶対パスを含まず単純コピーで動作する、という結論は本セッションで両ファイルを読んで確認したが、実際にコピー先prefixから起動して確認したわけではない（このセッションのプローブは`locate()`の解決確認のみで、fcitx5プロセス自体は起動していない） | 「Pattern 3: 共有フィクスチャ`package_prefix`」節 | もし何らかの理由で起動が失敗する場合、planner は最初の`package_prefix`利用タスクをTDDのREDフェーズとして実行すれば早期に検出できる（既存のTDDタスク運用と同じ） |

## Open Questions (RESOLVED)

1. **`FakeNotificationDaemon`は`notifications`アドオンが有効な状態でのみ機能する — D-132のテストは`enable_addons`に`"notifications"`を含める必要がある**
   - What we know: `test_dict_error_notification.py`の全テストは`_ENABLE_ADDONS = ("sekka", "keyboard", "dbus", "dbusfrontend", "notifications")`を明示的に渡している
   - What's unclear: D-129のTEST-01系テスト（変換確認が主目的）でも同様に`notifications`を含めるか、通知を確認しないテスト（例: D-131の変換確認だけ）は既定の4アドオンのままでよいか
   - Recommendation: 通知本文を確認するテスト（D-132/D-133のGetConfig確認は通知不要だが「見つからない」ケースは必要、D-135(b)）だけ`_ENABLE_ADDONS`を拡張し、それ以外（D-129/D-131/D-134/D-135(a)の変換確認のみ）は既定のままでよい
   - RESOLVED: 推奨どおり、通知本文を確かめる2テストだけが`enable_addons=_ENABLE_ADDONS`（`test_dict_error_notification`から import した5アドオン、`notifications`を含む）を渡し、偽通知デーモンはローカルフィクスチャ`fake_notification_daemon`を引数の先頭に置いて fcitx5 より先に立てる。該当は 07-01 Task 2 の D-132「探索で辞書が見つからないとき探した場所を含む通知が届き入力は止まらない」と、07-02 Task 2 の D-135(b)「XDG_DATA_HOMEの辞書が書き込み可能なら拒否通知が出てprefixの辞書で変換できる」。それ以外は`enable_addons`を渡さず`fcitx5_launcher`の既定の4アドオン（`notifications`なし）のまま起動する。該当は 07-01 Task 1 のトレーサー（D-129/D-131）、07-01 Task 2 の`env_overrides`門番の確認（fcitx5 を起動しない）、07-02 Task 1 の D-133・D-134、07-02 Task 2 の D-135(a)、07-03 Task 1 の D-136。上の推奨文の「D-133」は通知を使わない（07-02 Task 1 は既定のまま）

2. **`package_prefix`フィクスチャのスコープ（function vs session）**
   - What we know: `mini_dict_db`/`learning_dict_db`は`scope="session"`（1回だけ変換）だが、`package_prefix`は複数のテストがそれぞれ異なる`.skk`ソースを渡す可能性がある
   - What's unclear: session scopeでパラメータ化する（`.skk`パスをキーにキャッシュ）か、function scopeで毎回変換する（テストごとに約1秒未満のコスト）か
   - Recommendation: function scopeを既定にする（`sekka_dict_tool`自体は既にsession scopeでビルド済みなので、変換コストは小さい）。テスト数が増え実行時間が問題になった場合にのみsession scope化を検討する
   - RESOLVED: 推奨どおり function scope。07-01 Task 1 の action 4 で`package_prefix`を`@pytest.fixture()`（`tmp_path_factory`と`sekka_dict_tool`に依存）として定義し、内側の関数`_make(skk_source: Optional[Path]) -> Path`を返す。呼ぶたびに`tmp_path_factory.mktemp("package-prefix")`で新しい prefix を作り、`addon/sekka.conf`と`inputmethod/sekka.conf`をコピーし、`skk_source`が`None`でなければ`convert_skk_dictionary()`でその場で 0444 の`master-dict.db`へ変換する（`None`なら辞書を置かない。D-132 の「見つからない」ケースが使う）。`.skk`パスをキーにした session scope のキャッシュは採らない。07-02 の4テスト（D-133 / D-134 / D-135(a) / D-135(b)）もこの同じフィクスチャを呼ぶ（07-03 の D-136 は`package_prefix`を使わない）

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| dbus-daemon | 隔離セッションバス（全E2E） | ✓ | 1.16.2 | — |
| fcitx5 | E2E本体 | ✓ | 5.1.16（`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`） | — |
| cargo/rustc | `libsekka`ビルド・`sekka-dict-tool` | ✓ | 1.96.0-nightly | — |
| cmake/ctest | `fcitx5-sekka`ビルド・C++単体テスト | ✓ | 4.1.2 | — |
| jeepney (python) | `e2e/dbus_helpers.py` | ✓ | 0.9.0 | — |
| pytest | E2Eランナー | ✓ | 9.0.2 | — |
| msgfmt/xgettext | `po/ja.po`検査（本フェーズはpo変更なしのため未使用の可能性） | ✓ | 0.26 | — |

**Missing dependencies with no fallback:** なし。全依存関係がこのセッションで実行確認済み。
**Missing dependencies with fallback:** なし。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest（E2E、`e2e/pytest.ini`）。GoogleTest/CTest（C++、変更なし）。cargo test（Rust、変更なし） |
| Config file | `e2e/pytest.ini`（`testpaths = .`、`python_files = test_*.py`、`python_functions = test_*` — 新規`test_*.py`は自動的に発見される。設定変更不要） |
| Quick run command | `(cd e2e && pytest -k <テスト名の一部>)` |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json` `workflow.test_command`、変更不要） |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TEST-01 (D-129/D-131) | `XDG_DATA_DIRS`を一時prefixだけに絞った隔離fcitx5がprefixの辞書で変換できる | e2e | `(cd e2e && pytest -k test_prefixだけの辞書で変換できる)` | ❌ Wave 0（`test_dictionary_search.py`を新規作成） |
| TEST-01 (D-132) | 辞書が見つからない通知が飛ぶ（探索モード） | e2e | `(cd e2e && pytest -k 見つからない)` | ❌ Wave 0（同上） |
| TEST-01 (D-133) | 旧既定値での起動→探索切替→GetConfig空→conf書き戻し無し | e2e | `(cd e2e && pytest -k 旧既定値)` | ❌ Wave 0（同上） |
| TEST-01 (D-134) | SetConfigでDictionaryPathを空にすると再起動なしで探索に切り替わる | e2e | `(cd e2e && pytest -k SetConfig.*空)` | ❌ Wave 0（同上） |
| TEST-01 (D-135a/b) | `XDG_DATA_HOME`の0444辞書がprefixより優先／0644は拒否されprefixにフォールバック | e2e | `(cd e2e && pytest -k 優先|拒否)` | ❌ Wave 0（同上） |
| TEST-02 (D-136) | `XDG_DATA_HOME`のユーザー辞書が作られ学習が永続化される | e2e | `(cd e2e && pytest -k ユーザー辞書.*既定パス)` | ❌ Wave 0（`test_user_dict_default_path.py`を新規作成） |
| TEST-03 | 3層ゲート全緑 | other | `.planning/config.json` `workflow.test_command`をそのまま実行 | ✅（既存） |
| DOC-01 | README・spec文書の該当箇所を目視レビュー | manual | 該当ファイルのdiffを人間がレビュー | ✅（既存ファイル） |

### Sampling Rate
- **Per task commit:** `(cd e2e && pytest -k <該当テスト>)`
- **Per wave merge:** `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `e2e/test_dictionary_search.py` — D-129/D-131/D-132/D-133/D-134/D-135を集約する新規テストファイル
- [ ] `e2e/test_user_dict_default_path.py` — D-136の新規テストファイル
- [ ] `e2e/conftest.py`の`_write_sekka_conf`/`fcitx5_launcher`/`sekka_restart_session_factory`拡張（Pattern 1・2）— 上記2ファイルの前提
- [ ] `package_prefix`フィクスチャ（Pattern 3）— TEST-01系の共通セットアップ

*(既存の3層テストゲート自体はWave 0で新設不要。新規E2EファイルはPattern適用後、既存の`test_command`にそのまま載る)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | デスクトップIME、認証機構なし |
| V3 Session Management | no | 該当なし |
| V4 Access Control | no | 該当なし |
| V5 Input Validation | yes（既存機構の検証のみ、本フェーズでの新規実装なし） | CR-01の`access(W_OK)`チェック（`sekkadictpath.cpp`、Phase 6実装済み）。本フェーズはこのガードをE2Eで実際に発火させて確認するだけで、ガード自体は変更しない |
| V6 Cryptography | no | 該当なし |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 書き込み可能な辞書ファイルのmmap中書き換えによるSIGBUS（既存の脆弱性、Phase 6で緩和済み） | Tampering | CR-01ガード（`access(W_OK)`で拒否、Phase 6実装済み・本フェーズは変更しない）。D-135(b)のE2Eはこのガードが探索経路でも発火することを実機で確認する（検証のみ、実装なし） |
| E2Eハーネスが実デスクトップのfcitx5/DBusセッションに誤接続する（このリポジトリの既知の実害、D-46） | Tampering / Elevation of Privilege | `assert_isolation_invariants()`（既存、変更なし）。本フェーズの新規`env_overrides`はD-46が検査する5変数を上書きしない（`XDG_DATA_DIRS`はD-46の検査対象外だが、`XDG_DATA_HOME`を上書きする場合も隔離HOME配下に留める、Pattern 2で確認済み） |

本フェーズはアプリ側コードを変更しないため、新たな脆弱性面は生じない。唯一の注意点は、E2Eハーネスの拡張自体が誤って隔離を破らないこと（上記2つ目の行）であり、Pattern 2の実装がこれを構造的に防ぐ。

## Sources

### Primary (HIGH confidence — このセッションで直接確認)
- `fcitx5-sekka/src/sekka.cpp:380-608`（`openDictionaries()`、`notifyDictionaryErrors()`/`notifyDictionaryError()`、通知本文の全msgid、`safeSaveAsIni`唯一の呼び出し箇所） — このセッションでRead
- `fcitx5-sekka/src/sekkadictpath.h`（全体）、`fcitx5-sekka/src/sekkaconfig.h`（全体） — このセッションでRead
- `e2e/conftest.py`（全体993行） — このセッションでRead
- `e2e/test_dict_error_notification.py`・`e2e/test_config_dictionary_path.py`・`e2e/test_learning_persistence.py`（全体） — このセッションでRead
- `e2e/dbus_helpers.py:1-240`・`e2e/pytest.ini`（全体） — このセッションでRead
- `libsekka/tests/fixtures/mini-dict.skk`・`e2e/fixtures/learning-dict.skk`（全体） — このセッションでRead
- `.sekka-prefix/share/fcitx5/addon/sekka.conf`・`inputmethod/sekka.conf`（全体） — このセッションでRead
- `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/standardpaths.h`（全体） — このセッションでRead
- 独立プローブ（このセッションでコンパイル・実行）: `fcitx::StandardPaths::global()`を`XDG_DATA_DIRS`を`.sekka-prefix/share`だけに絞った環境で呼び、`directories(PkgData)`・`locate(PkgData, "addon/dbus.conf")`・`locate(PkgData, "addon/sekka.conf")`・`locate(PkgData, "inputmethod/sekka.conf")`・`locate(PkgData, "sekka/master-dict.db")`の実測値を得た（Summary節に逐語引用）
- `fcitx5-sekka/README.md:55-94`・`README.en.md:60-98`・`libsekka/README.md:55-78`・`libsekka/README.en.md:60-99` — このセッションでRead
- `specs/001-fcitx5-sekka-impl/spec.md:360-389`・`quickstart.md:1-119`・`research.md:100-126` — このセッションでRead
- `.planning/phases/06-standardpaths/06-01-SUMMARY.md`〜`06-04-SUMMARY.md`・`06-VALIDATION.md`（全体） — このセッションでRead

### Secondary (MEDIUM confidence)
なし（本フェーズの調査はすべて一次資料の直読とこのセッションでの実機プローブで閉じている）

### Tertiary (LOW confidence)
なし

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規パッケージ無し、既存ツールのバージョンは全てこのセッションで実測
- Architecture: HIGH — ハーネス拡張パターンは既存コードの直読と実測プローブに基づく。実際にpytestで新規テストを実行して確認したわけではない点（A2）のみASSUMEDに近いが、実装後のTDD RED/GREENサイクルで即座に検出できる
- Pitfalls: HIGH — Pitfall 1・2・3・5は既存コードの行番号を伴う直接引用に基づく。Pitfall 4は既存テストのdocstringに基づく

**Research date:** 2026-09-27
**Valid until:** 30日（本フェーズはリポジトリ内部の既存実装の検証であり、外部ライブラリの更新頻度に依存しない）
