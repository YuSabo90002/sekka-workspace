# Phase 7: 検証とドキュメント更新 - Context

**Gathered:** 2026-09-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 6 で StandardPaths 化した辞書パス解決を、隔離 fcitx5 の E2E で固定する。あわせて README（日英）と spec 文書を、探索順・明示指定による上書き・0444 の条件に揃える。

前提: 既存 E2E は `e2e/conftest.py` の `_write_sekka_conf()` が `DictionaryPath` と `UserDictionaryPath` を常に明示値で書く。そのため Phase 6 の探索経路と既定パスの経路は、実 fcitx5 ではまだ一度も通っていない（06-01〜06-04 SUMMARY の申し送り）。本フェーズはこの穴を埋める。

アプリ側のコード（`fcitx5-sekka/src/`、`libsekka/src/`）の挙動は変えない。E2E で不具合が見つかった場合は gap として扱う。

</domain>

<decisions>
## Implementation Decisions

### TEST-01 のハーネス（一時 prefix）
- **D-129:** TEST-01 の一時 prefix は「パッケージ相当」にする。`<prefix>/share/fcitx5/addon/sekka.conf` と `<prefix>/share/fcitx5/inputmethod/sekka.conf`（`.sekka-prefix/share/fcitx5/` の実物をコピー）、および `<prefix>/share/fcitx5/sekka/master-dict.db`（ミニ辞書、0444）を置く。`XDG_DATA_DIRS` はこの prefix の `share` **だけ**にする。fcitx5 は自分のインストール先の pkgdatadir を組み込みの探索先として常に持つ（06-01 SUMMARY で実測した3スロット構造）。そのため `XDG_DATA_DIRS` を絞ってもコアのアドオンは読める。これで NixOS のパッケージ構成をそのまま再現する。`FCITX_ADDON_DIRS` と `LD_LIBRARY_PATH`（`.so` の場所）は検証対象ではないので今のまま使う
- **D-130:** 探索経路を通すテストでは、`sekka.conf` に `DictionaryPath` の行を**書かない**（新規インストール相当の「未指定」）。空文字列を渡す経路は D-134（SetConfig）が担う。ハーネスの拡張は既存の呼び出しの既定挙動（明示パスを書く）を変えない、足すだけの変更にする。既存 E2E は無改変で通ること（TEST-03）
- **D-131:** TEST-01 の合否は「ミニ辞書にしか無い語が変換できること」で判定する。辞書が一時 prefix の1か所にしか無いことを、前提としてテスト内で固める。具体的には、隔離 `XDG_DATA_HOME` 配下に `fcitx5/sekka/master-dict.db` が無く、`.sekka-prefix/share` は `XDG_DATA_DIRS` に入っていないこと。D-46 の隔離不変条件（`assert_isolation_invariants`）は緩めない

### E2E にする範囲（Phase 6 の申し送り4件をすべて E2E にする）
- **D-132:** （D-127 の到達）パッケージ相当の prefix に辞書を置かずに起動すると、探索で見つからない旨の通知が偽通知デーモンに届く。本文には探した場所が含まれる（少なくともユーザー側の置き場所）。入力は止まらない。既存の `test_dict_error_notification.py` の偽通知デーモンを流用する
- **D-133:** （PATH-05）`sekka.conf` に v1.0 の旧既定値 `DictionaryPath=/usr/share/fcitx5/sekka/master-dict.db` を書いて起動する。確かめるのは次の3点: 探索で prefix の辞書が読まれ変換できる、`GetConfig` の `DictionaryPath` が空を返す、`sekka.conf` は書き戻されない（D-122）
- **D-134:** （PATH-07）明示パス（辞書 A）で起動し、`SetConfig` で `DictionaryPath` を空にする。すると再起動なしで探索結果（prefix の辞書 B）へ切り替わり、B にしか無い語が候補に出る
- **D-135:** （PATH-03 と CR-01）次の2ケースを確かめる。(a) `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db` に 0444 で置いた辞書が prefix の辞書より優先される。(b) 同じ場所に 0644 で置くと CR-01 の拒否通知が出て、その候補は飛ばされ prefix の辞書で変換できる。2つの辞書は、それぞれにしか無い語で区別できるようにする

### TEST-02（ユーザー辞書の既定パスと学習の永続化）
- **D-136:** `XDG_DATA_HOME` は、既定の `~/.local/share` と区別できる隔離 HOME 配下の別名ディレクトリに向ける（D-46(2)「XDG_* は HOME 配下」を守るため）。`UserDictionaryPath` は書かない。確かめるのは次の2点。(1) `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db` が作られ、`~/.local/share/fcitx5/sekka/user-dict.db` は作られない。(2) 学習 → SIGTERM 再起動のあとも第1候補が入れ替わったまま（既存の `test_learning_persistence.py` と `learning-dict.skk` の型を流用する）
- **D-137 [informational]（USER-02 を E2E にしない）:** `XDG_DATA_HOME` 未設定のケース（USER-02）は E2E にしない。D-46(2) の隔離不変条件と衝突するため。既存 GTest（`SekkaUserDictPathTest.MatchesV1PathWhenXdgDataHomeIsUnset` / `GlobalInstanceMatchesV1PathWhenXdgDataHomeIsUnset`）で担保済みとする

### TEST-03
- **D-138:** 3層ゲート（`cargo test` / `ctest` / `pytest e2e`）が全て緑であること。新しい E2E は既存の自動ゲート（Phase 3 D-80 で3層化した test_command）にそのまま載る場所に置く

### 文書（DOC-01）: 辞書パスに触れている箇所はすべて直し、それ以外の v1.0 由来の文書ドリフトには手を出さない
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件・スコープ
- `.planning/REQUIREMENTS.md` — TEST-01〜03 / DOC-01 の本文と Out of Scope（Nix パッケージ・CR-01 緩和・自動移行はしない）
- `.planning/ROADMAP.md` § Phase 7 — Success Criteria 1〜4
- `.planning/phases/06-standardpaths/06-CONTEXT.md` — D-121〜D-128（旧既定値の読み替え、候補ウォーク、飛ばしと通知、ツールチップ）。E2E が確かめる挙動の定義

### Phase 6 からの申し送り（E2E 設計の前提）
- `.planning/phases/06-standardpaths/06-01-SUMMARY.md` § 申し送り — 探索場所の3スロット構造（ユーザー側／`XDG_DATA_DIRS` 側／組み込み側）、README の既定値のずれ
- `.planning/phases/06-standardpaths/06-02-SUMMARY.md` § 申し送り — D-127 の通知の E2E 化の手順
- `.planning/phases/06-standardpaths/06-03-SUMMARY.md` / `06-03-PLAN.md` — PATH-05 / PATH-07 の E2E 化の手順
- `.planning/phases/06-standardpaths/06-04-SUMMARY.md` § 申し送り — TEST-01/02 の全体像、相対 `XDG_DATA_HOME` の再アンカリング
- `.planning/phases/06-standardpaths/06-VALIDATION.md` — Manual-Only 表（Phase 7 に回した3項目）

### E2E ハーネス（拡張対象）
- `e2e/conftest.py` — `assert_isolation_invariants`（D-46）、`_write_sekka_conf`、`isolated_env`（`XDG_DATA_DIRS` / `XDG_DATA_HOME` の設定箇所）、`fcitx5_launcher`、`mini_dict_db` / `learning_dict_db`
- `e2e/test_dict_error_notification.py` — 偽通知デーモン（D-132 / D-135 で流用）
- `e2e/test_config_dictionary_path.py` — GetConfig/SetConfig による再起動なしの差し替え（D-133 / D-134 で流用）
- `e2e/test_learning_persistence.py` — 学習 → SIGTERM 再起動の型（D-136 で流用）
- `e2e/fixtures/learning-dict.skk`、`libsekka/tests/fixtures/mini-dict.skk` — 辞書フィクスチャ
- `.sekka-prefix/share/fcitx5/addon/sekka.conf`、`.sekka-prefix/share/fcitx5/inputmethod/sekka.conf` — D-129 でコピーするアドオン定義

### 挙動の実装（読むだけ、変えない）
- `fcitx5-sekka/src/sekka.cpp` — `openDictionaries()`、`resolveMasterDictionaryCandidates()`、`walkDictionaryCandidates()`、`buildMasterDictionaryNotices()`、`readSekkaConfig()`
- `fcitx5-sekka/src/sekkaconfig.h` — `kLegacyDefaultDictionaryPath`、`DictionaryPath` / `UserDictionaryPath` の既定値とツールチップ
- `fcitx5-sekka/test/sekkadictpath_test.cpp`、`fcitx5-sekka/test/config_test.cpp` — 単体で固定済みの挙動（E2E との二重化の範囲を見極めるため）

### 更新する文書
- `fcitx5-sekka/README.md`、`fcitx5-sekka/README.en.md` — 「マスター辞書」節と「設定」表
- `libsekka/README.md`、`libsekka/README.en.md` — `dump` の例
- `specs/001-fcitx5-sekka-impl/spec.md`（FR-004 / FR-005）、`specs/001-fcitx5-sekka-impl/quickstart.md`（辞書配置・トラブルシュート）、`specs/001-fcitx5-sekka-impl/research.md`（パス表）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `fcitx5_launcher`: 隔離不変条件の検査・ビルド鮮度検査・teardown を1か所に集約した起動フィクスチャ。`log_name` で複数回起動に対応済み（再起動系テストで使える）
- 偽通知デーモン（`test_dict_error_notification.py`）: `Notify` の引数を記録し、N件目の到達を待てる
- `mini_dict_db` / `learning_dict_db`: `sekka-dict-tool convert` の出力は 0444（CR-01 を満たす）。0644 のケースはテスト側で chmod して作る

### Established Patterns
- E2E はロケールを C に固定し、英語 msgid で通知本文を照合する
- テスト名は日本語、docstring に決定 ID を書く
- 期待値をテストに直書きせず、ソース側の定数から読む作法（D-79）

### Integration Points
- `isolated_env` が `XDG_DATA_DIRS = {.sekka-prefix}/share:{fcitx5}/share` と `XDG_DATA_HOME = HOME/.local/share` を固定で設定している。D-129 / D-136 はここを上書きできるようにする必要がある
- `_write_sekka_conf` は `DictionaryPath` と `UserDictionaryPath` を常に書く。行を省略する経路と、任意の文字列（旧既定値）を書く経路を足す

</code_context>

<specifics>
## Specific Ideas

- `.sekka-prefix/share/sekka/` には v1.0 以前の sled 形式の `master-dict.db` / `user-dict.db`（ディレクトリ）が残っている。ただし PkgData の探索先（`share/fcitx5/sekka/`）ではなく、D-129 では `XDG_DATA_DIRS` からも外れるので、探索には混入しない。D-131 の前提確認で、この場所が探索されていないことも示せるとよい
- 公開リポジトリには subtree ミラーで出す（PUBLISHING.md）。README の変更は次回の subtree push で公開側へ反映される

</specifics>

<deferred>
## Deferred Ideas

- v1.0 から持ち越した文書ドリフトのうち、辞書パスに関係しないもの（`data-model.md` のヘッダ長、SymSpell 節、`tasks.md` の削除済みセッター）。引き続き Backlog（REQUIREMENTS.md § Future Requirements）
- NixOS での導入手順（`environment.systemPackages` や `i18n.inputMethod.fcitx5.addons` との関係）。Nix パッケージを作るマイルストーンで扱う

</deferred>

---

*Phase: 07-verification-docs*
*Context gathered: 2026-09-27*
