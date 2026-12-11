# Archive — 025-word-registration-everywhere

Milestone: word-registration-everywhere
Shipped: 2026-12-11
Final verdict: all criteria met; project verify passed
Waves: 6  Tasks: 11 done / 11 total  Review cycles used: 1/1/1/1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み（composition の中）・プロンプトと組み立て中の語（ポップアップ）が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。登録中にフォーカスを別のアプリへ移すと、何も登録・確定されずに登録が終わり、TIP が終えた composition の読みは消える（アプリが自分で composition を終えた場合に残るのは許す）。そのほかの結果は fcitx5-sekka の README の単語登録の手順と同じ。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:363-369, 472-481; windows-sekka/server/tests/registration.rs; windows-sekka/tip/tests/client.rs; windows-sekka/tip/src/cursor.rs; windows-sekka/server/src/session.rs:145-180; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:984-994; .project/review/wave-2.cycle1.md; .project/review/wave-6.cycle1.md:25 |
| メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:370-373, 472-481; windows-sekka/server/tests/registration.rs; windows-sekka/server/tests/appcontainer.rs; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:885-930, 989-994; windows-sekka/tip/src/register.rs; windows-sekka/tip/src/dll.rs:183-190; windows-sekka/tip/src/launch.rs:34-41; windows-sekka/server/src/owner.rs:334-338 |
| Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:374-377, 426-432, 484-496; windows-sekka/tip/src/start_policy.rs:49-79, 164-215; windows-sekka/tip/src/launch.rs:34-41, 157-180; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md |
| 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | windows-sekka/docs/manual-check.md:147-184, 378-380, 481; windows-sekka/server/tests/registration.rs; /tmp/claude-1000/s/222339128926/scratchpad/heldout.txt; /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:986; .project/intent/INTENT.md（Corrections C2） |
| 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。 | met | windows-sekka/docs/manual-check.md:381-382, 478-480, 482 |
| Windows の CI のジョブ（x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査と、単語登録と2つのクライアント〔1つは AppContainer の中〕の間の登録と学習の共有の打鍵列を含むサーバの統合テスト）と、Linux の既存の CI のジョブが緑のまま。 | met | /tmp/claude-1000/s/222339128926/scratchpad/m025-w5-winlog.txt:427-462, 629-765, 885-994; .github/workflows/ci.yml:180-291; /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit 6908bdbf917359674e77ff1fc8f7ce787a75663c）; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md; /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md; windows-sekka/server/tests/candidates.rs; windows-sekka/tip/tests/client.rs |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- plan/build-recovery-683807714e116607830122fd31efc2491ac80416/review/wave-1.cycle1.md
- plan/build-recovery-683807714e116607830122fd31efc2491ac80416/review/wave-2.cycle1.md
- plan/build-recovery-683807714e116607830122fd31efc2491ac80416/review/wave-3.cycle1.md
- plan/build-recovery-90769f17944579345c52dca5cd3c480fefb8051f/review/wave-1.cycle1.md
- plan/build-recovery-90769f17944579345c52dca5cd3c480fefb8051f/review/wave-2.cycle1.md
- plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-1.cycle1.md
- plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-2.cycle1.md
- plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-3.cycle1.md
- plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-4.cycle1.md
- plan/enter-imm32-investigation.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/final-gap-2.md
- review/final-gap-3.md
- review/final-gap-4.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- review/wave-4.cycle1.md
- review/wave-5.cycle1.md
- review/wave-6.cycle1.md
- tasks/T001-x86-tip-build.md
- tasks/T002-protocol-v3-registration-server.md
- tasks/T003-tip-registration-display.md
- tasks/T004-manual-check-m025-publishing.md
- tasks/T005-tip-imm32-commit-forward.md
- tasks/T006-imm32-diagnostic-app.md
- tasks/T007-manual-check-imm32-and-corrections.md
- tasks/T008-tip-imm32-eat-and-return.md
- tasks/T009-manual-check-imm32-option-b.md
- tasks/T010-manual-check-m025-record.md
- tasks/T011-tip-replay-write-failure.md

## Notes

- none
