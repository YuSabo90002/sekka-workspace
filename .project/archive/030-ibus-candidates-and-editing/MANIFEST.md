# Archive — 030-ibus-candidates-and-editing

Milestone: ibus-candidates-and-editing
Shipped: 2026-12-20
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 8 done / 8 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・ 文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる（候補表の中身・ページ・ラベル、プリエディット、 確定の文字、確認のプロンプトの文）。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit b0060bd の行）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、e2e-ibus/test_candidate_paging.py:416-530、e2e-ibus/test_purge_candidate.py:18-55、ibus-sekka/src/engine.rs:231-247、.project/review/wave-2.cycle1.md |
| 隔離した ibus-daemon の E2E で、リアルタイムガイドが打鍵のたびに Ctrl-J で出る第1候補を示し、子音の打ちかけでは前の ガイドを保ち、約 0.4 秒止まると切り替わる。 | met | e2e-ibus/test_realtime_guide.py:1-60,243-290,378-480、ibus-sekka/src/engine.rs:411-470、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-1.cycle1.md |
| IBus が既定のデスクトップの候補ウィンドウに、libsekka の今のページの候補がラベル付きで出て、ページ送りで次のページに 変わる。 | met | ibus-sekka/docs/manual-check.md:157-158,218-235、https://github.com/YuSabo90002/sekka-workspace/pull/63#issuecomment-7886785440、.project/review/wave-3.cycle1.md |
| IBus が既定のデスクトップのテキストエディタで、ラベルのキーで選んだ候補が確定し、リアルタイムガイドと Ctrl-X の確認の プロンプトが見える。 | met | ibus-sekka/docs/manual-check.md:159-163,218-235、https://github.com/YuSabo90002/sekka-workspace/pull/63#issuecomment-7886785440、ibus-sekka/src/engine.rs:360-417 |
| ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/63、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、.project/plan/PLAN.md の Dependency notes「CI の証拠」 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/RESEARCH.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- research/evidence-domain.md
- research/evidence-pitfalls.md
- research/evidence-similar.md
- research/evidence-stack.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-engine-lookup-table-and-aux.md
- tasks/T002-e2e-ibus-harness-fulldict-ci.md
- tasks/T003-live-guide-timer.md
- tasks/T004-manual-check-m030-rows.md
- tasks/T005-e2e-ibus-candidates-reselect-kana.md
- tasks/T006-e2e-ibus-hint-and-purge.md
- tasks/T007-docs-audit-fix-doc.md
- tasks/T008-manual-check-m030-record.md

## Notes

- none
