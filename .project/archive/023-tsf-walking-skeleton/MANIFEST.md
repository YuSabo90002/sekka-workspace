# Archive — 023-tsf-walking-skeleton

Milestone: tsf-walking-skeleton
Shipped: 2026-12-09
Final verdict: all criteria met; project verify passed
Waves: 6  Tasks: 12 done / 12 total  Review cycles used: 1/1/1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。 | met | .specify/memory/constitution.md:225,327,359、.project/research/DOCS-AUDIT.md:643-646、https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521401364 |
| Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:100-105、windows-sekka/tip/src/register.rs:52,70,92、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md |
| 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md、windows-sekka/server/src/main.rs:38、windows-sekka/server/src/owner.rs:289 |
| 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:110-117、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md |
| メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:120-124、.project/intent/INTENT.md の Edge coverage E7、.project/tasks/T012-manual-check-e7-expectation.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-3.md |
| 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-3.md、windows-sekka/tip/src/start_policy.rs:32-34、windows-sekka/tip/src/launch.rs:39-41、windows-sekka/docs/manual-check.md:125-127、.project/intent/INTENT.md の Edge coverage E11、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711 |
| `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。 | met | /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711 |
| ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。 | met | https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711、windows-sekka/protocol/src/lib.rs:215、windows-sekka/server/src/pipe_server.rs:8,70 |
| Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。 | met | /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711 |
| この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。 | met | https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:154-164 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- plan/build-recovery-29bb63b9fddd5577629be2cbb1d8aece4bbad02e/review/wave-1.cycle1.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/FINAL.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/PATCH-FINDINGS.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/final-gap-1.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/final-gap-2.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/final-gap-3.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-1.cycle1.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-2.cycle1.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-2.cycle2.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-3.cycle1.md
- plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-5.cycle1.md
- research/DOCS-AUDIT.md
- research/RESEARCH.md
- research/SYNTHESIS.md
- research/evidence-capability-map.md
- research/evidence-codebase.md
- research/evidence-domain.md
- research/evidence-pitfalls.md
- research/evidence-similar.md
- research/evidence-stack.md
- review/FINAL.md
- review/final-gap-1.md
- review/final-gap-2.md
- review/final-gap-3.md
- review/final-gap-4.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- review/wave-5.cycle1.md
- review/wave-6.cycle1.md
- tasks/T001-constitution-6-2-0.md
- tasks/T002-libsekka-windows.md
- tasks/T003-libsekka-key-abi.md
- tasks/T004-windows-sekka-server.md
- tasks/T005-windows-sekka-tip.md
- tasks/T006-tsf-testhost-and-assumptions.md
- tasks/T007-commitlint-roadmap-attest.md
- tasks/T008-fix-wave-2-cycle-1.md
- tasks/T009-tip-modifiers-getkeystate.md
- tasks/T010-static-crt-and-unblock.md
- tasks/T011-tip-start-elevation-type.md
- tasks/T012-manual-check-e7-expectation.md

## Notes

- none
