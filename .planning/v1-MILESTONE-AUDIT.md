---
milestone: v1
audited: 2026-09-26T00:00:00Z
status: tech_debt
scores:
  requirements: 15/15   # 対象内。FR-016 は v2 へ正式移管（Deferred）
  phases: 10/10         # VERIFICATION.md を持つ全フェーズが passed。Phase 1 は 0 プランのベースライン
  integration: 9/9      # 統合シーム。BLOCKER 0 / WARNING 1
  flows: 6/6
gaps:
  requirements: []
  integration: []
  flows: []
nyquist:
  compliant_phases: ["01.4", "02", "02.1", "05"]
  partial_phases: []
  not_validated_phases: ["01.1", "01.2", "01.3", "03.1", "04"]
  missing_phases: ["03"]
  overall: partial_coverage
tech_debt:
  - phase: 03.1-symspell-2
    items:
      - "specs/001-fcitx5-sekka-impl/data-model.md:135 が `ヘッダ 40バイト固定` のまま。実装は `HEADER_LEN = 48`（libsekka/src/dictionary/dict_format.rs:58）。SymSpell ハッシュ表・ポスティング配列の節も未追加（03.1-REVIEW.md WR-01。フォローアップ todo なし）"
      - "D-97 Deferred: SymSpell 層に件数上限がなく、`かんじ` 等で候補が 564〜602 件に膨張する。遅延予算には余裕があるため急がないが、選び直しの打鍵数に効く UX 判断として人間に委ねられたまま"
  - phase: 04-user-dictionary-learning
    items:
      - "IN-01/IN-02（Info）: `libsekka/bin/sekka-dict-tool.rs:72-88` の `dump` が実際の `DictError` に関わらず固定のロック競合ヒント文を出す。診断ツール専用で入力経路外のため意図的に未修正"
      - "IN-01（Info）: `sekka_user_dict_new` のユーザー辞書オープン失敗がエラーコードを区別せず素の NULL に潰れる（既存の非対称性）"
  - phase: 05-fcitx5
    items:
      - "IN-01（Info、3レビュー連続で持ち越し）: `fcitx5-sekka/test/candidate_list_test.cpp:67-97` のクリック確定テストが、コールバック中に候補リストを破棄/差し替えるケース（`selectAt()` の安全性コメントが想定するまさにその状況）を一度も通していない。コードの正しさは読解で確認済みだが回帰テストで保護されていない。推奨フォローアップ: ASan/UBSan 下でコールバックがリストを破棄するテストを追加"
      - "05-VERIFICATION.md 本文の `## Gaps Summary` に『The phase is not marked passed …』という記述が残っており、frontmatter の `status: passed`（UAT 後に c1b33d3 で確定）と矛盾する。05-UAT.md で configtool GUI の項目は `result: pass` になっているため実体は解決済み。本文の更新漏れ"
      - "05-06 の実 Wayland UAT の honesty caveat が未解消: 候補ウィンドウのページング（>10 候補）は mini-dict が 7 候補しか出さないため未観測。辞書エラー通知の実デスクトップ描画は 05-05 の `Notify` 引数を replay して確認したもので、fcitx5 自身が実セッションバスへ発報するところは未観測"
  - phase: cross-phase
    items:
      - "specs/001-fcitx5-sekka-impl/tasks.md:124（T042）に、Phase 5 の D-110/D-112 で削除された `sekka_context_set_trigger_key` / `sekka_context_set_fuzzy_threshold` の名前が残る。歴史的タスクログでありライブな契約・実装ではないため非致命だが、後続フェーズが同ファイルを参照すると混乱しうる"
      - "Nyquist 検証カバレッジ: 01.1 / 01.2 / 01.3 / 03.1 / 04 の VALIDATION.md が plan-phase の `status: draft` のまま validate-phase に一度も突き合わされていない。03 は VALIDATION.md 自体が存在しない"
      - "セキュリティ検証カバレッジ: `secure-phase` ステップフックは有効だが、SECURITY.md があるのは 01.4 / 02 / 02.1 / 03.1 / 05 の 5 フェーズのみ。01.1 / 01.2 / 01.3 / 03 / 04 には無い"
      - "`phase.complete` による二相要件（FR-005 / FR-009 / FR-011 / FR-012 / FR-015）の誤った Complete 書き戻しが 4 回再発しており（REQUIREMENTS.md 再発記録）、恒久的な防御は無い。当面の唯一有効な策は『実行前に退避 → 実行後に diff → 差し戻し』という手運用"
---

# Milestone v1 — 監査レポート

**判定: `tech_debt`** — 未充足の要件なし、クロスフェーズのブロッカーなし。ただし検証カバレッジと文書ドリフトの負債が積み上がっており、milestone を閉じる前に一度見ておく価値がある。

## 1. スコープ

`state.json` の `milestone` は `null`（無版運用）だが、`REQUIREMENTS.md` が `## v1 Requirements` として本スコープを定義しているため **v1** として監査した。

全 11 フェーズ・52 プランが Complete（`ROADMAP.md` Progress 表、2026-09-26 時点）。

| Phase | ディレクトリ | プラン | VERIFICATION |
|-------|-------------|-------|--------------|
| 1 | （なし。specs/001-fcitx5-sekka-impl のベースライン） | 0/0 | — |
| 1.1 | `01.1-original-sekka-operation-model` | 5/5 | passed |
| 1.2 | `01.2-reselection-redesign` | 5/5 | passed |
| 1.3 | `01.3-ascii-punctuation-conversion` | 3/3 | passed |
| 1.4 | `01.4-learning-wiring` | 4/4 | passed |
| 2 | `02-core-conversion-flow` | 7/7 | passed |
| 2.1 | `02.1-fuzzy-search-dictionary-format` | 6/6 | passed |
| 3 | `03-dictionary-fuzzy-search` | 6/6 | passed |
| 3.1 | `03.1-symspell-2` | 5/5 | passed |
| 4 | `04-user-dictionary-learning` | 5/5 | passed |
| 5 | `05-fcitx5` | 6/6 | passed |

> **Phase 1 に VERIFICATION.md が無い件（informational、ブロッカー扱いにしない）**
> Phase 1 は本ロードマップ作成前に spec-kit `001-fcitx5-sekka-impl` として完了済みの実装ベースラインであり、ROADMAP 上も明示的に「0 plans（計画不要）」と定義されている。その成功基準（ビルドが通る／`cargo test` と `ctest` がパスする／二重解放と Ctrl-J 不動作が修正済み）は `.planning/config.json` の 3 層 `test_command` によって以降の全フェーズで継続的に強制されており、FR-001〜FR-016 の実機検証は Phase 2〜5 が引き受けて完了している。

## 2. 要件カバレッジ（3ソース相互参照）

VERIFICATION.md の要件表 ＋ SUMMARY.md frontmatter の `requirements-completed` ＋ REQUIREMENTS.md トレーサビリティ表の 3 つを突き合わせた。

| REQ-ID | 担当フェーズ | VERIFICATION | SUMMARY frontmatter | REQUIREMENTS.md | 最終判定 |
|--------|-------------|--------------|---------------------|-----------------|---------|
| FR-001 | 2 / 01.1 / 01.2 / 01.3 | passed | 01.1-01/04/05, 01.2-01/03/04/05, 01.3-01/02/03, 02-02/06/07 | `[x]` Complete | **satisfied** |
| FR-002 | 2 | passed | 01.1-02/04/05, 01.2-01/02/04, 02-04/07 | `[x]` Complete | **satisfied** |
| FR-003 | 2 / 01.1 / 01.2 / 01.3 | passed | 01.1-01/02/03/04, 01.2-01〜05, 01.3-01/02/03, 02-01/06/07 | `[x]` Complete | **satisfied** |
| FR-014 | 2 | passed | 01.1-03/04, 02-01/04/07 | `[x]` Complete | **satisfied** |
| FR-005 | 02.1 / 3 | passed | 02.1-01/03/04/06, 03-06 | `[x]` Complete | **satisfied** |
| FR-009 | 02.1 / 3 / 5 | passed | 05-06 | `[x]` Complete | **satisfied** |
| FR-010 | 3 | passed | 03-06 | `[x]` Complete | **satisfied** |
| FR-011 | 02.1 / 3 / 03.1 | passed | 02.1-01/02/06, 03-06, 03.1-01〜05 | `[x]` Complete | **satisfied** |
| FR-015 | 02.1 / 3 | passed | 02.1-03/05/06, 03-06 | `[x]` Complete | **satisfied** |
| FR-016 | — | — | — | `[ ]` Deferred → v2 | **対象外（正式移管）** |
| FR-012 | 01.4 / 4 | passed | 04-02, 04-05 | `[x]` Complete | **satisfied** |
| FR-013 | 4 | passed | 04-01/02/04/05 | `[x]` Complete | **satisfied** |
| FR-004 | 5 | passed | 05-02, 05-06 | `[x]` Complete | **satisfied** |
| FR-006 | 5 | passed | 05-03, 05-06 | `[x]` Complete | **satisfied** |
| FR-007 | 5 | passed | 05-01, 05-06 | `[x]` Complete | **satisfied** |
| FR-008 | 5 | passed | 05-02, 05-06 | `[x]` Complete | **satisfied** |

**孤児要件（orphan）: 0 件。** トレーサビリティ表に載っていてどの VERIFICATION.md にも現れない REQ-ID は存在しない。

**unsatisfied: 0 件** → FAIL ゲートは発火しない。

**FR-016 について。** これは未達ではなく決定による移管である。`PROJECT.md` の Out of Scope が当初から「初期リリースは SKK-JISYO.L 変換を優先、将来フェーズに繰越（v2）」と定めており、Phase 3 の discuss（D-72、2026-09-23）で v2 の DICT-V2-01 / DICT-V2-02 へ正式に引き継がれた。Phase 3 の Requirements に残っていたのが矛盾だった、という整理になっている。

## 3. クロスフェーズ統合

`gsd-integration-checker` による検査結果。**BLOCKER 0 件 / WARNING 1 件。**

この milestone は Web アプリではないため API ルートではなく、Rust ↔ C++ の層間シームを検査した。

| シーム | 判定 | 根拠 |
|--------|------|------|
| C ABI: `capi.rs` export ↔ `sekka.h` 宣言 ↔ `sekka.cpp` 呼出 ↔ 契約 doc | PASS | 23 関数すべて 3 者で一致。export-but-unused / called-but-not-exported / documented-but-nonexistent いずれも 0 件 |
| 削除済みシンボルの残存（D-110 / D-112） | **WARNING** | コード・ヘッダ・テスト・契約 doc・`data-model.md` には残存なし。唯一 `specs/001-fcitx5-sekka-impl/tasks.md:124`（T042）に名前が残る（歴史的タスクログ） |
| 遅延コミット（D-08改）の reclaim パス除去 | PASS | `deleteSurroundingText` の grep ヒット 0 件。両側から完全除去 |
| 学習チェーン `record_selection` → `flush_last_commit` → `save_dictionaries` → `SekkaEngine::save()` | PASS | `libsekka/src/context.rs:378`、`fcitx5-sekka/src/sekka.cpp:320` |
| 辞書ビルド `FetchSkkJisyo.cmake` → `sekka-dict-tool` → `ImmutableDict` | PASS | `FORMAT_VERSION=2` / `HEADER_LEN=48` が `dict_format.rs:56,58` で producer/consumer 双方に一致 |
| 設定プラミング `SetConfig` → `setConfig` → `reloadConfig` → `reloadDictionaries` | PASS | `fcitx5-sekka/src/sekka.cpp:293-301`。fcitx5 再起動不要（D-104） |
| トリガーキー可変化 | PASS | `processKeyEvent` が毎回 `config().triggerKey.value()` を読み `Key::checkKeyList` で判定。libsekka 側はキーをハードコードしない |
| 辞書ロードエラー → notifications | PASS | `sekka.cpp:389-396`。任意依存の null チェックあり |
| IM 登録メタデータ | PASS | `sekka-addon.conf.in.in`（`Type=SharedLibrary` / `Category=InputMethod`）、`sekka.conf.in`（`[InputMethod] Addon=sekka`） |
| E2E 3 層テストゲート | PASS | `.planning/config.json` の `test_command` が `cargo test && ctest && pytest` を維持。SUMMARY が参照するテストファイルはすべて実在 |

**フェーズ境界を跨ぐリグレッション: 検出なし。** Phase 5 のシンボル削除（D-110 / D-112）と Phase 4 の `save()` 実効化（D-102）は、いずれも先行フェーズが検証済みの契約と矛盾しない。

## 4. E2E フロー

| # | フロー | REQ | 判定 |
|---|--------|-----|------|
| 1 | ローマ字 → Ctrl-J → 確定表示 → 次キーで実コミット | FR-001 / FR-003 | COMPLETE |
| 2 | 確定表示直後の再 Ctrl-J → 候補ウィンドウ → Ctrl-N/P → Enter | FR-001 / FR-003 / FR-006 | COMPLETE |
| 3 | タイプミス（`Konnitiha`）→ SymSpell 第2層 → `今日は` | FR-011 | COMPLETE（`e2e/test_fuzzy_search.py`） |
| 4 | 候補選択 → 記録 → 保存 → fcitx5 再起動後も優先提示 | FR-012 / FR-013 | COMPLETE（`e2e/test_learning_persistence.py`） |
| 5 | 設定で辞書パス／トリガーキー変更 → 再起動なしで反映 | FR-004 / FR-007 | COMPLETE（`e2e/test_config_dictionary_path.py`, `test_config_trigger_key.py`） |
| 6 | 辞書ロード失敗 → notifications 通知 | FR-009 | COMPLETE（`e2e/test_dict_error_notification.py`） |

## 5. Nyquist 検証カバレッジ

`validate-phase` ステップフックは有効（`verify:post` の `capId: nyquist`）。

| Phase | VALIDATION.md | status | nyquist_compliant | 分類 | アクション |
|-------|---------------|--------|-------------------|------|-----------|
| 01.1 | あり | draft | false | NOT-VALIDATED | `/gsd-validate-phase 01.1` |
| 01.2 | あり | draft | false | NOT-VALIDATED | `/gsd-validate-phase 01.2` |
| 01.3 | あり | draft | false | NOT-VALIDATED | `/gsd-validate-phase 01.3` |
| 01.4 | あり | validated | true | COMPLIANT | — |
| 02 | あり | validated | true | COMPLIANT | — |
| 02.1 | あり | validated | true | COMPLIANT | — |
| 03 | **なし** | — | — | MISSING | `/gsd-validate-phase 03` |
| 03.1 | あり | draft | false | NOT-VALIDATED | `/gsd-validate-phase 03.1` |
| 04 | あり | draft | false | NOT-VALIDATED | `/gsd-validate-phase 04` |
| 05 | あり | validated | true | COMPLIANT | — |

**COMPLIANT 4 / NOT-VALIDATED 5 / MISSING 1 → overall: partial_coverage。**

NOT-VALIDATED の 5 件はいずれも plan-phase が置いた雛形のまま（Per-Task Verification Map が未記入、`Estimated runtime` が「未計測」のまま等）であり、`nyquist_compliant: false` は「検証して落ちた」ではなく「validate-phase をまだ通していない」を意味する（#2117）。**コンプライアンス違反ではなくカバレッジ TODO。**

## 6. 技術的負債

### Phase 03.1

- `specs/001-fcitx5-sekka-impl/data-model.md:135` が `ヘッダ 40バイト固定` のまま。実装は `HEADER_LEN = 48`（`libsekka/src/dictionary/dict_format.rs:58`、`FORMAT_VERSION = 2`）。SymSpell ハッシュ表・ポスティング配列の節も未追加。03.1-REVIEW.md WR-01 が指摘したがフォローアップ todo が無く、本監査時点でも未修正であることを実測確認した
- D-97 Deferred Idea: SymSpell 層に件数上限が無く、`かんじ` 等で候補が 564〜602 件規模に膨張する。遅延予算（SC5）には余裕があり急ぎではないが、選び直しの打鍵数に直結する UX 判断として人間に委ねられたまま

### Phase 04

- IN-01 / IN-02（Info）: `libsekka/bin/sekka-dict-tool.rs:72-88` の `dump` が実際の `DictError` に関わらず固定のロック競合ヒント文を出す。診断ツール専用で入力経路外のため意図的に未修正
- IN-01（Info）: `sekka_user_dict_new` のオープン失敗がエラーコードを区別せず素の NULL に潰れる（既存の非対称性）

### Phase 05

- IN-01（Info、3 レビュー連続で持ち越し）: `fcitx5-sekka/test/candidate_list_test.cpp:67-97` のクリック確定テストが、コールバック中に候補リストを破棄／差し替えるケース（`selectAt()` の安全性コメントが想定するまさにその状況）を通していない。コードの健全性は読解で確認済みだが回帰テストで保護されていない。推奨: ASan/UBSan 下でコールバックがリストを破棄するテストを追加
- `05-VERIFICATION.md` 本文の `## Gaps Summary` に「The phase is not marked `passed` for two reasons…」という記述が残り、frontmatter の `status: passed`（UAT 後に commit `c1b33d3` で確定）と矛盾する。`05-UAT.md` では configtool GUI の項目が `result: pass` になっているため実体は解決済み。**本文の更新漏れ**
- 05-06 の実 Wayland UAT が明示的に残した caveat 2 件が未解消: (a) 候補ウィンドウのページング（>10 候補）は mini-dict が 7 候補しか出さないため未観測、(b) 辞書エラー通知の実デスクトップ描画は 05-05 の `Notify` 引数を replay して確認したもので、fcitx5 自身が実セッションバスへ発報するところは未観測

### クロスフェーズ / プロセス

- `specs/001-fcitx5-sekka-impl/tasks.md:124`（T042）に削除済みシンボル `sekka_context_set_trigger_key` / `sekka_context_set_fuzzy_threshold` の名前が残る（統合チェッカーの唯一の WARNING）
- Nyquist カバレッジ: 5 フェーズが draft、1 フェーズが VALIDATION.md 不在（§5 参照）
- セキュリティ検証カバレッジ: `secure-phase` フックは有効だが SECURITY.md があるのは 01.4 / 02 / 02.1 / 03.1 / 05 の 5 フェーズのみ。01.1 / 01.2 / 01.3 / 03 / 04 には無い
- `phase.complete` による二相要件の誤った Complete 書き戻しが 4 回再発している（`REQUIREMENTS.md` の再発記録。PLAN frontmatter から宣言を外す対策も、人間が直前に明示設定した値も守られない）。恒久策は無く、当面の唯一有効な防御は「実行前に退避 → 実行後に diff → 差し戻し」という手運用

### 合計: 11 項目 / 5 グループ

## 7. 監査中に確認して「解決済み」と判定したもの

- **02-VERIFICATION.md が指摘していた「02-REVIEW.md の Critical/Warning に対するフォローアップ todo 未作成」** — todo は今も存在しないが、指摘そのものは現在のツリーで全件解消していることを実測確認した: CR-01（fcitx5 プロセス漏れ）は `e2e/conftest.py:769` の `stack.callback(_terminate_process, …)` で例外種別に依らず回収される形に、WR-01 は `flake.nix:47` の `dbus`（コメントに `WR-01` と明記）に、WR-02 は `e2e/dbus_helpers.py:274` の `hard_timeout` 導入に、WR-03 は stdout をファイルへ直結する形に、WR-04 は `<policy user="{uid}">` による uid 限定に、IN-01 は `e2e/test_edge_cases.py` の docstring 書き換えに、それぞれ対応済み
- `.planning/todos/pending/` は空。過去の pending 3 件（`symspell-second-layer-for-kunreisiki-fuzzy-match` / `e2e-fcitx5-launch-logic-duplicated` / `rss-20mb-constraint-interpretation-for-full-dictionary`）はすべて完了側へ移動済み

---

*Audited: 2026-09-26 — `/gsd-audit-milestone`*
