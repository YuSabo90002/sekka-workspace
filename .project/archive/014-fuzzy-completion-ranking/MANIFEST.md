# Archive — 014-fuzzy-completion-ranking

Milestone: fuzzy-completion-ranking
Shipped: 2026-11-30
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| Henka: キー入力で `Henka` Ctrl-J と打つとプリエディットは 変化（今と同じ）、続けて Ctrl-J で開く候補ウィンドウの先頭5件に 変換 がある。`e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は判定（関数本体）を1文字も変えず、`xfail` の印とその理由だけを外して、フル辞書（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で通る。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行、98d3149）、`e2e/test_fuzzy_search.py`（`test_脱落_Henka…`・`test_埋没_Henka…`）、`libsekka/src/context.rs`（`sort_by_cached_key` のタプル、`the_symspell_order_is_deterministic`）、PLAN.md `## Held-out checks` E1 |
| 同じ類の4語: キー入力で次の各入力を2回変換して開く候補ウィンドウで、狙う語の位置（0始まり）が HEAD `950fadf` の実測より小さい（同じ位置は不合格）。`Jika` の 時間 が 629 より前、`Shinbu` の 新聞 が 340 より前、`Setsume` の 説明 が 72 より前、`Benkyo` の 勉強 が 34 より前。フル辞書の E2E で固定する。 | met | e2e/test_fuzzy_reselect_order.py:89-169`、`/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行） |
| 候補を消さない: SC1・SC2 の5つの入力それぞれで、選び直しの候補の表示文字列の多重集合（件数を含む）が HEAD `950fadf` と同じ（件数は Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）。変わるのは並びだけ。SymSpell の段に件数の上限を設けない（D-97 のまま）。 | met | e2e/fixtures/fuzzy-reselect-baseline.json`、`e2e/test_fuzzy_reselect_order.py:144-163`、`.project/review/wave-1.cycle1.md`（T002/AC3） |
| 今の並びの決まりを保つ: 完全一致の候補はいつもあいまい一致の候補より前（D-144）。最近選んだ（学習した）候補はその段の先頭に来る（D-191）。完全一致がある入力の第1候補は変わらない（`Henka` → 変化 など）。既存の E2E が固定している第1候補（`Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は ほか）は変わらない。同じ入力を2回変換すると同じ並びになる。 | met | libsekka/src/candidate.rs`（未変更）、`e2e/test_fuzzy_search.py`、`e2e/test_fuzzy_reselect_order.py:159`、ledger の最後の行 |
| README: `fcitx5-sekka/README.md` の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」（`:37` 付近）に「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」旨の例外があり、同じ README の Ctrl-J の直後の記述（`:70-71` 付近）と食い違わない。`README.en.md` の対応する箇所（`:40-41` 付近、`:79-80` 付近）も同じ内容。DOCS-AUDIT #13・#14 の Planned が担当の task 番号になる。 | met | fcitx5-sekka/README.md:37-39,72-73`、`fcitx5-sekka/README.en.md:41-44,82-83`、`.project/research/DOCS-AUDIT.md:758-759`、`e2e/test_staged_kana_switch.py:205-226 |
| project Verify（M013 と同じコマンド、`.project/archive/013-candidate-window-paging/plan/PLAN.md`）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、`test_脱落_Henka…` の `xfail` の印と理由を外す所と、`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する`（rank 262 のページを見る）を「変換 が候補列から消えていない」ことを新しい位置で確かめる形に書き換える所だけ。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行）、`/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md`、PLAN.md `Project verify |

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
- research/evidence-stack.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-tier1-key-order.md
- tasks/T002-fuzzy-order-e2e-readme.md

## Notes

- none
