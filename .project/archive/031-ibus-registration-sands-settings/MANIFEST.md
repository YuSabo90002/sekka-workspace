# Archive — 031-ibus-registration-sands-settings

Milestone: ibus-registration-sands-settings
Shipped: 2026-12-22
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 9 done / 9 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の単語登録（Ctrl-R、送り仮名付き、入れ子、登録中の カーソルと下線、Enter・Esc・Ctrl-G・フォーカスの移動）・SandS・sticky shift の行が、fcitx5 版の E2E と同じ結果になる （確定の文、登録した語が次の変換の第1候補になること、SandS の Space の単打で Space のキーが1回だけアプリへ送り返される こと、Shift の効いた文字）。登録中の表示は、プリエディットが組み立て中の語（今打っている区切りに下線、カーソル付き）、 候補の上の1行（補助の文字）が「読み 登録 」（入れ子では libsekka のプロンプトのとおり）。 | met | /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit 4903a85 の行）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、e2e-ibus/test_word_registration.py:152,205,231,256,315,349,363,405、e2e-ibus/test_sands_sticky.py:135,176,209、ibus-sekka/src/engine.rs:505-520,586-595、.project/review/wave-1.cycle1.md、.project/review/wave-2.cycle1.md |
| 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・ `UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と 既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、 辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。 | met | ibus-sekka/docs/manual-check.md:192,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、e2e-ibus/test_config.py:84,468,515,528,546,561,575,591,624,645、ibus-sekka/src/config.rs:62-72、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-2.cycle1.md |
| 隔離した ibus-daemon の E2E で、マスター辞書が無い・開けない、ユーザー辞書を開けない、設定に受け付けない値がある とき、打鍵が黙って素通しにならず、`org.freedesktop.Notifications` の通知が1回送られ、最初の打鍵で候補の上の1行に 短い知らせが出る。同じ知らせは状態が変わるまで繰り返さない。 | met | ibus-sekka/docs/manual-check.md:195,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、e2e-ibus/test_dict_error_notification.py:152,194,245,288、ibus-sekka/src/notify.rs:67-200,387-475、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-1.cycle1.md |
| IBus が既定のデスクトップの仮想環境で、作者がテキストエディタで単語登録（Ctrl-R で語を組み立てて Enter、登録中の 下線が見える）と SandS（Space を押しながらの大文字、Space の単打で空白）を確かめ、設定ファイルで変えた変換キーが 効くこと（IBus 版の設定）と、マスター辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）を 確かめる。 | met | ibus-sekka/docs/manual-check.md:190-195,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、tools/tests/test_ibus_manual_check.py:385-510、.project/review/wave-3.cycle1.md |
| ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。 | met | https://github.com/YuSabo90002/sekka-workspace/actions/runs/50639361175、https://github.com/YuSabo90002/sekka-workspace/actions/runs/50644445740、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-2.cycle1.md |
| 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）が書かれ、憲章の版が MINOR で上がる。 | met | .specify/memory/constitution.md:1-25,274-292,421、.project/review/wave-2.cycle1.md |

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
- tasks/T001-engine-config-and-sands-forward.md
- tasks/T002-e2e-ibus-harness-forward-config-notify.md
- tasks/T003-engine-error-notices.md
- tasks/T004-engine-registration-display.md
- tasks/T005-e2e-ibus-sands-sticky.md
- tasks/T006-e2e-ibus-config.md
- tasks/T007-manual-check-m031-rows-and-usage.md
- tasks/T008-constitution-iii-ibus-errors.md
- tasks/T009-manual-check-m031-record.md

## Notes

- none
