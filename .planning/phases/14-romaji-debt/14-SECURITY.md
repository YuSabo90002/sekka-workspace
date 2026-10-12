---
phase: "14"
slug: "romaji-debt"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-12"
---

# Phase 14 — Security

> フェーズごとのセキュリティの約束：脅威の登録簿、受容したリスク、監査の記録。
> 登録簿は 14-01-PLAN の `<threat_model>`（計画時に作成）。ASVS L1、block_on: high。

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| fcitx5 → `SekkaContext::process_key` → `romaji_to_kana` → `RomajiConverter::feed` | 利用者の打鍵（1文字ずつ）。新しい入力経路は作らない | 打鍵、機微（入力内容） |
| 規則表 → `rule_map`（後勝ち）→ 読み → 辞書の完全一致・SymSpell・あいまい一致 | 規則の重複や字形の取り違えは、辞書を黙って引き違える | 読み |
| 統合テスト → 一時ディレクトリの辞書ファイル → mmap | テストが書いたファイルを `ImmutableFileDict` が mmap で開く | テスト用辞書 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-14-01-01 | Tampering（整合性） | 規則の追加で既存入力の出力が黙って変わる | medium | mitigate | `romaji.rs:944` `legacy_rules_keep_their_outputs_except_wi_and_we`、`romaji.rs:1183` `vy_becoming_a_prefix_does_not_change_the_other_vy_inputs`。14-VERIFICATION で追加の `rule!` が3本だけと確認 | closed |
| T-14-01-02 | Tampering（整合性） | `rule_map` の後勝ちで同綴りの規則が消える | medium | mitigate | `romaji.rs:972` `every_rule_input_is_unique_so_rule_map_never_drops_a_rule`（本数 200） | closed |
| T-14-01-03 | Tampering（整合性） | `vyi` の字形を U+3094／U+3099 と取り違える | medium | mitigate | `romaji.rs:511-516` の `\u{3046}\u{309B}` エスケープ、`romaji.rs:1202` `xyi_lyi_vyi_have_their_own_rules_…` が U+3094／U+3099 の不在を assert、`tests/romaji_debt.rs:22` `vyi_reaches_the_katakana_vi_candidate` | closed |
| T-14-01-04 | Tampering（整合性） | テスト側の変換手順の写しが本番から外れたまま緑 | low | mitigate | `conversion.rs:217` が本番の `romaji_to_kana` を use、`fn kana_of` は 0 件（2026-10-12 grep） | closed |
| T-14-01-05 | Tampering / DoS | 統合テストが固定パスに辞書を書く・mmap 中に書き換える | low | mitigate | `tests/romaji_debt.rs:44` `tempfile::tempdir()`、書き終えてから `open` | closed |
| T-14-01-06 | Denial of Service | `try_convert` のスライスが非 ASCII で境界を壊す | low | accept | 受容（AR-14-01） | closed |
| T-14-01-07 | Tampering | `context.rs` を置き換え以外で変える | low | mitigate | 14-VERIFICATION で `context.rs` の diff が use の差し替え・4か所の `self.` 外し・メソッド削除の3点だけと確認 | closed |
| T-14-01-SC | Tampering | npm/pip/cargo installs | low | accept | 受容（AR-14-02） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-14-01 | T-14-01-06 | `try_convert`（`romaji.rs:100`）・`is_strictly_convertible`（`:193`）の本体は `1dcbec1` から変わっていない。新しい規則の入力はすべて ASCII 小文字 | 計画時（14-01-PLAN）、監査で再確認 | 2026-10-12 |
| AR-14-02 | T-14-01-SC | `libsekka/Cargo.toml`・`Cargo.lock`・`flake.nix`・`flake.lock` は `1dcbec1` から差分 0（`tempfile` は既存の dev-dependency） | 計画時（14-01-PLAN）、監査で再確認 | 2026-10-12 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-12 | 8 | 8 | 0 | orchestrator（/gsd-secure-phase 14、L1 grep 深度。計画時の登録簿・ASVS L1・threats_open 0 のため auditor は短絡規則で省略。直前の3層ゲート（HEAD `a73af26`）は `cargo test` 452+21+14+3+18・`ctest` 85/85・`pytest` 230 passed + 1 xfailed、14-VERIFICATION は passed 4/4） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-12
