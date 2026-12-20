# Archive — 029-ibus-walking-skeleton

Milestone: ibus-walking-skeleton
Shipped: 2026-12-20
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 7 done / 7 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、 続けて Enter を打つと 漢字 が確定し、Enter はアプリへ渡る（fcitx5 版と同じく改行が入る）。fcitx5-sekka の `docs/usage.md` の打鍵表の5行（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J）が fcitx5 版と同じ プリエディットになる。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（最新の行、commit 8230e7ae055c2702c8b9ee055639bd1b9caebfe6、exit_code 0）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md（pass、waves 1〜3）、.project/review/wave-2.cycle1.md（T006/AC1〜AC6、E2・E3・E4・E6・N2）、e2e-ibus/test_conversion_table.py、ibus-sekka/src/engine.rs、ibus-sekka/src/main.rs |
| IBus の E2E のジョブがルート CI で並列（`pytest-xdist`）に走って緑で、fcitx5 版・Windows 版・libsekka の 既存のジョブも緑のまま。IBus の E2E は各テストが自前の dbus-daemon と ibus-daemon を持ち、テスト同士で何も 共有しない。 | met | /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:513、.project/review/wave-1.cycle1.md（T004/AC1・AC4、SC2、N1）、e2e-ibus/conftest.py、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl |
| 憲章に ibus-sekka が加わり（構成・責務分離・原則 I〜III・品質ゲートの表）、`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` がある。 | met | .specify/memory/constitution.md:415、CLAUDE.md、.project/review/wave-1.cycle1.md（T001/AC1〜AC3） |
| IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。 | met | /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:521（2026-12-20 の作者の打ち直しの記録）、/home/yuta/Documents/sekka-fcitx5/.project/STATE.md:515（2026-12-19 の記録と下線の裁定）、ibus-sekka/docs/manual-check.md:82-97,99-115,132-140,142-161,165-193、ibus-sekka/src/ibus_text.rs（`underline_attribute`・`preedit_ibus_text`）、e2e-ibus/test_preedit_underline.py、tools/tests/test_ibus_manual_check.py、.project/research/SYNTHESIS.md:60,139（R2）、.project/review/wave-3.cycle1.md（T007/AC1〜AC5、SC4・E9・N4）、.project/review/PATCH-FINDINGS.md（P001）、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（8230e7a、tools/tests 426 passed、e2e-ibus 60 passed） |
| 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの Enter・BackSpace は、Sekka が何もせずアプリへ渡る。 | met | /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:521,515（作者の手確認の記録）、ibus-sekka/docs/manual-check.md:138-140、e2e-ibus/test_passthrough.py、.project/review/wave-2.cycle1.md（T006/AC7、SC5）、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl |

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
- review/PATCH-FINDINGS.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-constitution-ibus-sekka.md
- tasks/T002-libsekka-ibus-key-map.md
- tasks/T003-ibus-sekka-engine.md
- tasks/T004-e2e-ibus-harness-and-ci.md
- tasks/T005-nix-package-manual-check-vm.md
- tasks/T006-e2e-ibus-conversion-passthrough.md
- tasks/T007-preedit-underline-and-manual-check-record.md

## Notes

- none
