---
phase: "13"
slug: "romaji"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-03"
---

# Phase 13 — Security

> フェーズごとのセキュリティの約束：脅威の登録簿、受容したリスク、監査の記録。
> 登録簿は 13-01・13-02 の各 PLAN の `<threat_model>`（計画時に作成）を合わせたもの。ASVS L1、block_on: high。

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| fcitx5 → `SekkaContext::process_key` → `RomajiConverter::feed` | 利用者の打鍵（1文字ずつ）。`feed` は ASCII を小文字化して規則表で照合する | 打鍵、機微（入力内容） |
| 規則表 → `rule_map`（後勝ち）→ 読み → 辞書の完全一致 | 同綴りの重複や字形の取り違えは、辞書を黙って引き違える | 読み |
| テスト → 隔離ハーネス → fcitx5（実デスクトップとの境界） | E2E は `sekka_session` 経由でだけ fcitx5 を起こす | 実環境の設定・辞書 |
| README → 利用者 | `wi`/`we` の打鍵の結果が変わることを利用者が知る唯一の経路 | 手順 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-13-01-01 | Tampering（整合性） | `rule_map` の後勝ちで同綴りの規則が黙って消える | medium | mitigate | `romaji.rs:956` `every_rule_input_is_unique_so_rule_map_never_drops_a_rule`（`:966` で本数 197）、`romaji.rs:1103` `rules_left_out_keep_their_current_output`（`dyu`→ぢゅ） | closed |
| T-13-01-02 | Tampering（整合性） | 既存151規則の出力が黙って変わる | medium | mitigate | `romaji.rs:570` `LEGACY_RULES: [_; 151]`（`087c7a0` から機械生成、13-01 verify で照合）、例外は `romaji.rs:727` `CHANGED_RULES: [_; 2]`（`wi`/`we`） | closed |
| T-13-01-03 | Tampering（整合性） | v 行の字形を U+3094 / U+3099 と取り違える | medium | mitigate | `romaji.rs:970` `v_row_outputs_use_u3046_u309b_and_never_u3094_or_u3099`、`git diff fe19415 -- libsekka/src` と `e2e/test_romaji_rules.py` に U+3094 / U+3099 は無い（2026-10-03 確認）。E2E の字形定数は WR-01（891a955）で `\u` エスケープ化 | closed |
| T-13-01-04 | Denial of Service | `try_convert` のスライスが非 ASCII でバイト境界を壊す | low | accept | 受容（AR-13-01） | closed |
| T-13-01-05 | Tampering | E2E が実デスクトップの fcitx5・実ユーザー辞書に触れる | high | mitigate | `e2e/test_romaji_rules.py` は `sekka_session` のみ（17箇所）、`Popen`・`dbus-run-session`・`dbus-daemon`・`.local/share/fcitx5`・`expanduser`・`Path.home` は 0 件、`e2e/conftest.py` は `fe19415` から無変更 | closed |
| T-13-02-01 | Tampering | E2E が実環境に触れる | high | mitigate | T-13-01-05 と同じ確認、`e2e/dbus_helpers.py` も無変更、`fe19415` からの変更は計画の6ファイルだけ | closed |
| T-13-02-02 | Repudiation | 期待値を実測に合わせて書き換え E2E が空振りで緑 | medium | mitigate | `test_romaji_rules.py` はプリエディットの等値（`:57`・`:100`・`:150`）、合成漏れ候補が空（`:95`）、先頭が U+30F4（`:101`）、Symbol にひらがな候補が無い（`:170`）を具体値で assert。13-02-SUMMARY に期待値の書き換えなしと記録 | closed |
| T-13-02-03 | Information Disclosure | README の文面が実装と食い違う | low | mitigate | `fcitx5-sekka/README.md:36`（英語版も同じ段落）に `yi`／`wyi`／`wye`、`romaji.rs:1027` `w_series_rules_and_the_new_spellings_of_wi_and_we` が同じ規則を固定 | closed |
| T-13-01-SC, T-13-02-SC | Tampering | npm/pip/cargo installs | low | accept | 受容（AR-13-02） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-13-01 | T-13-01-04 | 規則の追加は表だけで、`try_convert`・`is_strictly_convertible`・`RomajiConverter::new`・`feed` の本体は `fe19415` と（コメント行を除き）同一（2026-10-03 再確認）。新しい規則の入力はすべて ASCII 小文字 | 計画時（13-01-PLAN）、監査で再確認 | 2026-10-03 |
| AR-13-02 | T-13-01-SC, T-13-02-SC | 新しいパッケージを入れていない（`libsekka/Cargo.toml`・`Cargo.lock`・`flake.nix`・`flake.lock` は `fe19415` から差分 0） | 計画時（各 PLAN）、監査で再確認 | 2026-10-03 |

*Accepted risks do not resurface in future audit runs.*

参考（非ブロッキング、13-REVIEW の INFO）：IN-03（`yi` 追加で規則の無い `xyi`/`lyi`/`vyi` が「字＋ゐ」になる副作用がテストで未固定）は入力の整合性の残余の端として認識している。セキュリティ上の攻撃面は増えない。

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-03 | 10 | 10 | 0 | orchestrator（/gsd-secure-phase 13、L1 grep 深度。計画時の登録簿・ASVS L1・threats_open 0 のため auditor は短絡規則で省略。mitigate 7 件を実装・テスト・文書で確認、accept 3 件の根拠を再確認。直前の 3層ゲートは `cargo test` 438+21・`ctest` 76・`pytest` 196 passed + 1 xfailed、13-VERIFICATION は passed 5/5） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-03
