---
phase: "08"
slug: "candidate-ranking"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-27"
---

# Phase 08 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| ユーザー辞書（学習頻度）→ 候補の並び | ある読みで記録した学習頻度が、別の読みの変換結果の並びに影響する（RANK-01 の不具合そのもの） | 学習頻度（ローカルのユーザー辞書、低感度） |
| ユーザー辞書（ある読みの学習頻度）→ 別の読みの完全一致候補 | 重複マージで頻度が読みを越えて持ち越されると、その読みで選んでいない語が第1候補になる | 学習頻度・`learn_pair`（読みと語の組） |
| テスト → 隔離ハーネス → fcitx5 | E2E は `sekka_session_factory` 経由でだけ fcitx5 を起こす（D-43/D-46）。実デスクトップの fcitx5 やセッションバスに触れない | テスト用ミニ辞書・DBus（隔離バス） |
| 計画文書 → 後続フェーズ・マイルストーン監査 | Key Decisions・要件・todo の記述が実装と食い違うと、後の判断が誤った前提に立つ | 計画文書（リポジトリ内） |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-08-01 | Information Disclosure | `sort_candidates` の比較順 | medium | mitigate | `libsekka/src/candidate.rs:150-164` で `match_stage` を frequency の前に比較（D-144）。`context::tests::a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches` と `e2e/test_candidate_ranking.py` が緑、変更前の赤は `red-evidence/08-01-task1-{cargo,e2e}-red.txt` | closed |
| T-08-02 | Tampering | E2E が実デスクトップの fcitx5 / セッションバスに触れる | high | mitigate | `e2e/test_candidate_ranking.py:154` は `sekka_session_factory` だけで起動。同ファイルに `subprocess`/`Popen`/`dbus-*`/`os.system` なし。追加 fixture `ranking_dict_db`（`e2e/conftest.py`）の `subprocess` は `cargo build` と `sekka-dict-tool convert` のみ | closed |
| T-08-03 | Repudiation | テスト・3層ゲートの空振り（08-01 / 08-02 共通） | medium | mitigate | 対象テストを名指しで `... ok` を確認（2026-09-27 再実行: `cargo test --lib` 330 passed / 0 failed）。赤の証跡3件が `red-evidence/` にあり、各々対象テスト名の `FAILED` 行を含む。08-02-SUMMARY に ctest 70/70・pytest 126 passed + 1 xfailed を記録 | closed |
| T-08-04 | Information Disclosure | `merge_candidate` の frequency の max 畳み | medium | mitigate | `libsekka/src/context.rs:116-155` で段が同じときだけ max で畳み、段を跨ぐときは持ち越さない（D-147）。`merge_candidate_*` 単体3本と `learning_a_word_under_a_neighbouring_reading_does_not_lift_it_among_exact_matches` が緑、変更前の赤は `red-evidence/08-02-task1-cargo-red.txt` | closed |
| T-08-05 | Tampering | `learn_pair` の書き換えで確定語が別の読みに記録される | medium | mitigate | 実経路（完全一致→曖昧の順）では `learn_pair` は first-wins のまま（`merge_candidate_does_not_carry_a_fuzzy_frequency_into_an_exact_match` が完全一致側 `かく` の残存を assert）。注記: レビュー修正 WR-02（`aff1e34`）が現行では到達しない「曖昧→完全一致」分岐で完全一致側の `learn_pair` に置き換えるよう変更した。これは「確定語を別の読みに記録しない」という本脅威の目的に沿う強化で、`merge_candidate_takes_the_exact_match_frequency_and_tier_when_an_exact_match_arrives_after_a_fuzzy_one` が `かく` を assert | closed |
| T-08-06 | Repudiation | Key Decisions の記録漏れ | low | mitigate | `6282c1f` で PROJECT.md の Key Decisions に D-144〜D-147 の行を追加（本家 `emacs/sekka-henkan.el:137`・`sekka-jisyo.el:479-509` の引用、D-96 置き換えの理由を含む） | closed |
| T-08-07 | Tampering | 文書更新が既存行や RANK-01/02 を巻き込む | low | mitigate | `6282c1f` の PROJECT.md は +1 / -0。`git diff 6edc623 HEAD -- .planning/REQUIREMENTS.md` に RANK-01/02 行の変更なし | closed |
| T-08-SC | Tampering | npm/pip/cargo installs | low | accept | 新しいパッケージを入れていない（08-RESEARCH.md `## Package Legitimacy Audit`: 対象なし） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-08-01 | T-08-SC | 本フェーズは依存を追加していない（08-01/02/03 すべてで新規パッケージなし）。サプライチェーンの新たな露出が無いため受容 | plan-time (08-01〜03 PLAN threat_model) | 2026-09-27 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-27 | 8 | 8 | 0 | /gsd-secure-phase（orchestrator、ASVS L1 grep 深度。register は plan 時作成・open 0 のため auditor は省略） |

## Security Audit 2026-09-27
| Metric | Count |
|--------|-------|
| Threats found | 8 |
| Closed | 8 |
| Open | 0 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-27
