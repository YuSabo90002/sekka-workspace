---
phase: "15"
slug: "slash-separator"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-12"
---

# Phase 15 — Security

> フェーズごとのセキュリティの約束：脅威の登録簿、受容したリスク、監査の記録。
> 登録簿は 15-01・15-02 の各 PLAN の `<threat_model>`（計画時に作成）を合わせたもの。ASVS L1、block_on: high。

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| fcitx5 → `sekka_context_process_key_event` → `dispatch_input` → `SekkaContext` | 既存の経路に keysym 0x2F の等値比較の分岐を1つ足す | 打鍵、機微（入力内容） |
| `SekkaContext` → `CommitString` → フォーカスのあるアプリ | `/` の二重・欠落、フォーカス喪失時の誤った確定はアプリの文面を壊す | 確定文字列 |
| `convert_and_stage` → 候補・読み → ユーザー辞書 | `/` を含む読みが入るとユーザー辞書が汚れる | 読み・学習 |
| 統合テスト → C ABI／E2E → 隔離 DBus の fcitx5 | テストの `unsafe` と実デスクトップからの隔離 | 実環境の設定・辞書 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-15-01-01 | Tampering（整合性） | `/` がアプリへ二重に出る・消える | medium | mitigate | `tests/slash_separator.rs:313` `space_symbol_enter_and_esc_…`、`:357` `backspace_after_converting_…` ほか18本、変異 M2・M3 で赤（15-01-SUMMARY） | closed |
| T-15-01-02 | Denial of Service | `remove(0)`／`insert(0,'/')` が UTF-8 の途中を割る | low | mitigate | `context.rs:1302` `starts_with('/')` を確かめてから `:1304` `remove(0)`、`:1331` は先頭への ASCII 挿入 | closed |
| T-15-01-03 | Tampering（整合性） | `last_commit` と保留が同時に残る | medium | mitigate | `capi.rs:335` `debug_assert!(!flushed)`、`commit_and_hold_slash`（`context.rs:472`）に `debug_assert!` | closed |
| T-15-01-04 | Information Disclosure | フォーカス喪失時に保留が別ウインドウへ確定される | medium | mitigate | `tests/slash_separator.rs:412` `focus_out_and_im_switch_treat_the_held_slash_like_romaji`、`reset` は無変更（15-VERIFICATION） | closed |
| T-15-01-05 | Tampering | `/` を含む読みで学習・登録 | low | mitigate | `/` の除去（`context.rs:1304`）が `build_candidate_list`（`:1314`）より前、`tests/slash_separator.rs:444` `ctrl_r_after_converting_from_a_held_slash_reads_without_the_slash` | closed |
| T-15-01-06 | Tampering / DoS | 統合テストの `unsafe` の二重解放・mmap 書き換え | low | mitigate | `tests/slash_separator.rs:182-183` の `Drop` が `sekka_context_free` → `sekka_free_dictionary` を1回ずつ | closed |
| T-15-01-07 | Tampering（環境） | E2E が実デスクトップの fcitx5 に触れる | medium | mitigate | `e2e/test_slash_separator.py` は `sekka_session_factory(dict_path=slash_dict_db)` のみ（18行）、`e2e/conftest.py`・`dbus_helpers.py` は `187db30` から無変更 | closed |
| T-15-02-01 | Tampering（整合性） | `/` の二重・欠落を DBus 層で見逃す | medium | mitigate | E2E 18本が CommitString の列を等値で比較（2026-10-12 のゲートで 18 passed） | closed |
| T-15-02-02 | Information Disclosure | フォーカス喪失時の誤確定 | medium | mitigate | `_CAP_CLIENT_UNFOCUS_COMMIT` を立てたセッション（`test_slash_separator.py` で2か所）で FocusOut 後の CommitString なしを固定 | closed |
| T-15-02-03 | Tampering（環境） | E2E が実環境に触れる | medium | mitigate | T-15-01-07 と同じ確認 | closed |
| T-15-02-04 | Tampering（検証の空振り） | 期待値を実測に合わせて書き換える | medium | mitigate | 15-02-SUMMARY: 期待値は 15-01 の統合テストと同じ導出値で、18本とも初回 PASSED。WR-01 修正（`3ad66a1`）で打鍵数は `send_text` の実測 | closed |
| T-15-01-SC, T-15-02-SC | Tampering | npm/pip/cargo installs | low | accept | 受容（AR-15-01） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-15-01 | T-15-01-SC, T-15-02-SC | 新しいパッケージを入れていない（`libsekka/Cargo.toml`・`Cargo.lock` は `187db30` から差分 0、E2E は既存の `jeepney`・`pytest`） | 計画時（各 PLAN）、監査で再確認 | 2026-10-12 |

*Accepted risks do not resurface in future audit runs.*

参考（非ブロッキング、15-REVIEW の INFO）：IN-03（登録中の Ctrl-J と `TCP/` Enter、登録中の保留 `/` の BackSpace、FocusOut 後の状態が未固定）は整合性の残余の端として認識している。攻撃面は増えない。

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-12 | 13 | 13 | 0 | orchestrator（/gsd-secure-phase 15、L1 grep 深度。計画時の登録簿・ASVS L1・threats_open 0 のため auditor は短絡規則で省略。直前の3層ゲート（HEAD `a73af26`）は `cargo test` 452+21+14+3+18・`ctest` 85/85・`pytest` 230 passed + 1 xfailed、15-VERIFICATION は passed 5/5） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-12
