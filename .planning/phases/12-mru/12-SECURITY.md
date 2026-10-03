---
phase: "12"
slug: "mru"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-03"
---

# Phase 12 — Security

> フェーズごとのセキュリティの約束：脅威の登録簿、受容したリスク、監査の記録。
> 登録簿は 12-01〜12-06 の各 PLAN の `<threat_model>`（計画時に作成）を合わせたもの。ASVS L1、block_on: high。

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| ディスク上のユーザー辞書（v1.3 以前の JSON を含む）→ `UserDict::open_with` / `update_entries_atomically` | 値は信頼しない（壊れた JSON・範囲外の数値） | 入力履歴（読み・語・順位）、機微 |
| `open` の移行 → sled（`apply_batch` / `flush`） | 学習データの一度きりの書き換え（one-way） | 入力履歴、機微 |
| `sekka-dict-tool dump` → ユーザー辞書 | 閲覧が書き換えてはならない | 入力履歴（平文で出力） |
| ディスク上のマスター辞書の値ブロブ → `ImmutableFileDict` | 形が変わると全キーで辞書エラーになる | 公開辞書データ |
| 複数スレッド → `record_selection`（CAS） | 番号の発番と書き込みの競合 | 学習の順位 |
| 登録の UI（Ctrl-R … Enter）→ `finish_registration` → ユーザー辞書 | 登録語の書き込みと永続化 | 登録語、機微 |
| 候補の生成 → `merge_candidate` → `sort_candidates` | 学習の値が段を跨いで持ち越されない | 学習の順位 |
| fixture ビルダー → ファイルシステム | 指定パスに生の sled を書く | テスト用データ |
| README → 利用者の操作（更新・ロールバック・退避） | 文書の誤りが学習データの喪失につながる | 手順 |
| テスト／UAT → 隔離ハーネス → fcitx5（実デスクトップとの境界） | 隔離が崩れると実 fcitx5 の設定や実ユーザー辞書が書き換わる | 実環境の設定・辞書 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-12-01-01 | Denial of Service | `DictEntry` 改名で v1.3 製マスター辞書が読めない | high | mitigate | `mod.rs:36` `#[serde(default)]`、v1.3 値ブロブのテスト（`mod.rs:283`）、実バイナリ記録 `red-evidence/12-05-d204-master-compat.txt` | closed |
| T-12-01-02 | Tampering | CAS 再実行での番号消費・逆行・重複 | medium | mitigate | `user_dict.rs:456-474` 発番はクロージャ外で1回・中は `max`、並行テスト2本 | closed |
| T-12-01-03 | Tampering | クロージャが `None` を返して学習のキーを消す | high | mitigate | `user_dict.rs:348/360` 読めない値は元のバイト列を `Some` で返す、`record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value` | closed |
| T-12-01-04 | Denial of Service | 壊れた値で `open` が失敗する | medium | mitigate | `user_dict.rs:216` 読めない値は飛ばすだけ、`opening_skips_an_unparseable_value_when_rebuilding_the_sequence` | closed |
| T-12-01-05 | Tampering | 番号の切り詰め | low | mitigate | `u64`・`saturating_add`、`as u32` は 0 件 | closed |
| T-12-01-06 | Information Disclosure | 入力履歴がログ・エラーに出る | medium | mitigate | 非テスト部に出力・ログ無し、エラーは値を含まない `DictError` | closed |
| T-12-01-07 | Tampering | E2E が実デスクトップの fcitx5・実ユーザー辞書に触れる | high | mitigate | `test_mru_learning.py` は `sekka_restart_session_factory` と `isolated_home` のみ、`test_isolation_invariants.py` 通過 | closed |
| T-12-01-08 | Repudiation | テストが空振りで緑 | medium | mitigate | `red-evidence/12-01-task1-red.txt` に変更前 FAILED／変更後 PASSED | closed |
| T-12-01-09 | Tampering | 値の鍵の変更が移行より先のビルドに入る | high | mitigate | abf2846 に鍵の変更・移行・`open_for_dump` が揃う、本番の `open_with(…, false)` は `sekka-dict-tool.rs:80` のみ | closed |
| T-12-01-10 | Tampering | 移行で学習データを失う・順位を壊す | high | mitigate | `plan_migration`（`user_dict.rs:67-125`）の単体6本と統合テスト | closed |
| T-12-01-11 | Tampering | 移行途中の失敗で半端な辞書が残る | high | mitigate | `apply_batch(` は `user_dict.rs:234` の1箇所、`Ok(Self` より前、再 `open` で完了するテスト | closed |
| T-12-01-12 | Denial of Service | 旧形式が無いのに毎回書き込む | medium | mitigate | `plan_migration` が `None` なら何もしない、生バイト列比較のテスト | closed |
| T-12-01-13 | Tampering | `dump` が辞書を移行・書き換える | high | mitigate | `open_for_dump` = `open_with(path,false)`、WR-02（a4f0bb6）で読み取り専用ハンドルが書き込みを拒否 | closed |
| T-12-02-01 | Tampering | 再登録で重複エントリ | medium | mitigate | `record_selection` は既存語を更新、`record_selection_never_duplicates_a_reading_word_pair`、REG-06 の E2E | closed |
| T-12-02-02 | Denial of Service | 登録直後の `save()` が消え SIGKILL で登録語を失う | high | mitigate | `context.rs:773-776` に `save()` が残る（c11cf76 と機械比較）、`test_登録した語がSIGKILL後も残る` | closed |
| T-12-02-03 | Tampering | 索引フックを通らない登録専用経路が残る | medium | mitigate | `record_registration` は 0 件、記録呼び出しは `record_selection` の2つ | closed |
| T-12-02-04 | Elevation of Privilege | 読み取り専用マスター辞書へ書き込みが通る | low | mitigate | `mod.rs:180` 既定実装が `ReadOnlyViolation`、`read_only_dictionaries_refuse_record_selection` | closed |
| T-12-02-05 | Tampering | E2E が実環境に触れる | high | mitigate | `e2e/conftest.py`・`dbus_helpers.py` は c11cf76..HEAD で無変更、既存フィクスチャのみ | closed |
| T-12-03-01 | Tampering | 改名のついでに段の判定・比較順が変わる | medium | mitigate | `merge_candidate`・`sort_candidates` を c11cf76 とコメント除去後に diff、改名行のみ。D-147 の3テスト・`mru_*` 通過 | closed |
| T-12-03-02 | Repudiation | 読みをまたぐテストが空振り | medium | mitigate | `mru_fuzzy_stage_orders_other_readings_by_last_selection` が 角・鍵 と `tier >= 1` を assert | closed |
| T-12-03-03 | Tampering | E2E が実環境に触れる | high | mitigate | T-12-01-07 と同じ確認 | closed |
| T-12-04-01 | Tampering | 移行で学習データを失う・順位を壊す | high | mitigate | 12-04 で `user_dict.rs` 非テスト部は diff 0、混在の統合テストと移行 E2E | closed |
| T-12-04-02 | Tampering | 移行途中の失敗 | high | mitigate | T-12-01-11 と同じ、`open_with_migrate_false_never_writes_and_a_later_open_completes_the_migration` | closed |
| T-12-04-03 | Tampering | 読めない値を移行で消す・書き換える | medium | mitigate | `open_leaves_an_unparseable_value_untouched_while_migrating_the_rest` | closed |
| T-12-04-04 | Denial of Service | 旧形式が無いのに毎回書き込む | medium | mitigate | `open_writes_nothing_to_a_dictionary_without_legacy_entries` | closed |
| T-12-04-05 | Tampering | `dump` が辞書を書き換える | high | mitigate | 新旧形式で `dump(path)` 前後の生バイト列一致テスト、E2E で dump 2回が同一 | closed |
| T-12-04-06 | Tampering | fixture ビルダーが実ユーザー辞書に書き込む | high | mitigate | 既存パスは終了コード 2（実行して確認）、E2E は隔離 HOME の新規パスのみ | closed |
| T-12-04-07 | Information Disclosure | 移行・open・dump のログに入力履歴が出る | medium | mitigate | 出力経路の静的確認、E2E で fcitx5 ログに `migrat` が無いことを assert | closed |
| T-12-04-08 | Denial of Service | 起動時の走査と移行で起動が遅くなる | low | accept | 受容（AR-12-01） | closed |
| T-12-04-09 | Repudiation | 移行が無音で利用者が気づかない | low | accept | 受容（AR-12-02） | closed |
| T-12-05-01 | Denial of Service | README がダウングレード非対応を書かない | high | mitigate | `libsekka/README.md`「更新の注意（v1.4）」・`README.en.md`「Upgrading to v1.4」に片道の移行・ロールバックの影響・退避と戻し方 | closed |
| T-12-05-02 | Tampering | 起動中のコピーを勧めて壊れたコピーができる | medium | mitigate | 両 README に「fcitx5 を終了してから」 | closed |
| T-12-05-03 | Information Disclosure | 退避コピーや dump が平文の入力履歴を含むと知らずに共有 | low | mitigate | 両 README の2箇所に平文の注意 | closed |
| T-12-05-04 | Denial of Service | v1.4 で作り直したマスター辞書でロールバックする | medium | mitigate | 両 README に D-204 の注意、根拠は実バイナリ記録 | closed |
| T-12-05-05 | Tampering | v1.3 のツール作成で作業ツリー・履歴を書き換える | low | mitigate | 12-05 のコミットは specs と README のみ、`git archive` を `/tmp` に展開 | closed |
| T-12-06-01 | Tampering | 隔離していない fcitx5 が実デスクトップの設定・実ユーザー辞書を書き換える | high | mitigate | Phase 9 の `uat/` スクリプト（c11cf76 から無変更）：`/tmp` 強制、servicedir 無しの dbus、稼働中なら ABORT、`env -i` | closed |
| T-12-06-02 | Tampering | fixture ビルダーが実ユーザー辞書を指す | high | mitigate | パスは `/tmp/sekka-uat-p12` 下に固定、ビルダーは既存パスを拒否 | closed |
| T-12-06-03 | Tampering | 検証アプリが実 fcitx5 に繋がる | medium | mitigate | 実 fcitx5 停止 → `start.sh` → `app.sh` の順、pid と実体パスの一致を要求 | closed |
| T-12-06-04 | Information Disclosure | UAT 記録に私的な入力が入る | low | accept | 受容（AR-12-03） | closed |
| T-12-01-SC〜T-12-06-SC | Tampering | npm/pip/cargo installs | low | accept | 受容（AR-12-04） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-12-01 | T-12-04-08 | 実規模は千キー台。計測値（移行あり 1k=6ms・10k=49ms・100k=668ms、warm cache 1回、記録専用）は `12-04-SUMMARY.md` に記録済み。走査は O(n) のまま | 計画時（12-04-PLAN）、監査で再確認 | 2026-10-03 |
| AR-12-02 | T-12-04-09 | D-199（移行は何も出さない、ユーザーの選択）。README（日英）の更新の注意で告知している | 計画時（12-04-PLAN、D-199 はユーザー決定） | 2026-10-03 |
| AR-12-03 | T-12-06-04 | UAT の打鍵は確認表の固定の例と fixture の語だけで、記録は ok/ng と fixture の dump のみ | 計画時（12-06-PLAN）、監査で再確認 | 2026-10-03 |
| AR-12-04 | T-12-01-SC, T-12-02-SC, T-12-03-SC, T-12-04-SC, T-12-05-SC, T-12-06-SC | 新しいパッケージを入れていない（`libsekka/Cargo.toml`・`Cargo.lock`・`flake.nix`・`flake.lock`・`fcitx5-sekka/CMakeLists.txt` は c11cf76..HEAD で差分 0） | 計画時（各 PLAN）、監査で再確認 | 2026-10-03 |

*Accepted risks do not resurface in future audit runs.*

参考（非ブロッキング）：12-REVIEW の IN-01（`StoredEntry` で読めないが `DictEntry` で読める行は移行されず、後で選ぶと旧 frequency が失われる。v1.3 が書けない値でのみ起きる）と IN-05（T-12-04-07 の E2E ログ確認は `migrat` の有無だけ）は残余の端として認識している。どちらも宣言済みの緩和は存在する。

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-03 | 45 | 45 | 0 | gsd-security-auditor（/gsd-secure-phase 12、mitigate 36 件を実装・テスト・文書で確認、accept 9 件の根拠を再確認。`cargo test --lib` 438 通過、隔離 E2E 抜粋 15 通過、fixture ビルダーの拒否を実行で確認） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-03
