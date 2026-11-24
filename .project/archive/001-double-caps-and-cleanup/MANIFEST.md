# Archive — 001-double-caps-and-cleanup

Milestone: double-caps-and-cleanup
Shipped: 2026-11-25
Final verdict: all criteria met; project verify passed
Waves: 2  Tasks: 5 done / 5 total  Review cycles used: 1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 先頭が大文字で、2つ目の大文字より前の部分（語幹）から完成したかなが1文字もできない入力（子音だけ。単独の `n` も未確定の子音として扱う）は、その2つ目の大文字を小文字にした入力と同じ変換結果になる。隔離 fcitx5 の E2E で、`KAnji`・`SHIneru`・`KYOu`・`NAka` を Ctrl-J で変換したときの第1候補が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を Ctrl-J で変換したときの第1候補と一致する。直すのは条件に当たった最初の1文字だけで、そのあと通常どおり判定し直す（`KAnJi` は `KanJi` と同じ）。 | met | e2e/test_uppercase_rescue.py:106-138; libsekka/src/conversion.rs:571-604; libsekka/tests/uppercase_rescue.rs; .project/build/verify-ledger.jsonl（commit 4e12fe15912c8b351dad00bdd5ef5af971eb82fa の stdout: lines "uppercase_rescue_* ... ok"、"rescued_input_shares_learning_with_the_lowered_input ... ok"、"test_uppercase_rescue.py .........", "241 passed, 1 xfailed"）; .project/tasks/T001-uppercase-rescue.md Log（変更前の赤） |
| 語幹から完成したかなが1文字以上できる入力の送りあり変換は変わらない。E2E で `AU`→合う、`OkonaU`→行う、`KanJi`→感じ（現行と同じ第1候補）が保たれ、既存のテスト（cargo・ctest・pytest）は期待値を変えずにすべて通る。 | met | e2e/test_uppercase_rescue.py:144-155; e2e/conftest.py（`_skip_or_fail_without_fulldict`）; .project/build/verify-ledger.jsonl（4e12fe1: "100% tests passed, 0 tests failed out of 85", "241 passed, 1 xfailed"）; .project/review/wave-1.cycle1.md, .project/review/wave-2.cycle1.md（N3 観察） |
| SC1 の救済はリアルタイムガイドと `/` 区切りでも同じに効く。隔離 fcitx5 の E2E で、Ctrl-J から30秒以内に `KAnji` を打つと auxUp に `Kanji` と同じ `[…]`（第1候補）が出て、`Linux/KAnji` を Ctrl-J で変換すると `Linux/Kanji` と同じ確定結果になる。 | met | e2e/test_uppercase_rescue.py:161-221; .project/build/verify-ledger.jsonl（4e12fe1: "test_uppercase_rescue.py ........."）; .project/tasks/T001-uppercase-rescue.md Log |
| SC1 の救済は打った文字そのものを書き換えない。隔離 fcitx5 の E2E で、`KAnji` を Ctrl-J のあと選び直しで Ctrl-L（半角英字）にすると `KAnji` が、Ctrl-G でローマ字のまま確定すると `KAnji` が出る。 | met | e2e/test_uppercase_rescue.py:227-259; .project/build/verify-ledger.jsonl（4e12fe1） |
| `fcitx5-sekka/README.md` と `README.en.md` の「操作」節に、`KAnji` + Ctrl-J → 漢字 の行と、Ctrl-R による単語登録・Alt 素通しの説明がある。どちらもその README を開いて読める。 | met | fcitx5-sekka/README.md:10-62; fcitx5-sekka/README.en.md:10-84; .project/build/verify-ledger.jsonl（commit cf011e869b04e34d0be45266d90a9768b0ad2b0a, exit 0） |
| 文書の修正（DOCS-AUDIT の fix-doc 裁定）が反映されている: README（日英、両サブツリー該当分）のビルド手順が開始ディレクトリを明示し cwd が一貫している／libsekka README（日英）の辞書規模がこの milestone で再生成して測った値になっている／`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いている／ルートの `CLAUDE.md` が実際の構成・コマンドと憲章の `@` import になっている／憲章（`.specify/memory/constitution.md`）が「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」、`immutable_dict.rs` の mmap を `unsafe` の例外（`// SAFETY:` コメント必須、その箇所に実在）、RSS の上限を隔離 fcitx5 での実測に基づく値（実測が 20MB 以下なら 20MB のまま）として記している。 | met | fcitx5-sekka/README.md:81-97; fcitx5-sekka/README.en.md:95-111; libsekka/README.md; libsekka/README.en.md; PUBLISHING.md:7-19; CLAUDE.md:1-56; .specify/memory/constitution.md:38-41,91-94,179-190; libsekka/src/dictionary/immutable_dict.rs:49,63; .project/build/verify-ledger.jsonl（cf011e8, 73c8844）; .project/tasks/T002-readme-update.md Log; .project/tasks/T005-rss-and-constitution.md Log |
| 古い成果物が無い。search space はレビュー対象 HEAD の `git ls-files`、check は `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md \| grep -E '^(\.planning/codebase/\|\.claude/commands/speckit\.\|\.specify/scripts/\|\.specify/templates/\|\.planning/todos/pending/2026-09-27-restore-worktree)'`、absent result は出力0行。`.specify/memory/constitution.md` は残っている。 | met | commit a85a0f7（T003、28 件削除）; .project/tasks/T003-dev-docs-cleanup.md |
| B1: 候補が空の防御分岐（`convert_and_stage`、`ac0d4a6`）でも保留中の `/` が確定文字列に入る現行挙動を、crate 内部の単体テストが固定している（その挙動を消すと赤になる）。 | met | libsekka/src/context.rs:1343,2272-2289; .project/build/verify-ledger.jsonl（4e12fe1 stdout）; .project/tasks/T004-test-hardening.md Log |
| B3: GUIDE-05 の E2E が、中央値に加えて最大値も 100ms 未満（ちょうど 100ms は不合格）であることを assert している。 | met | e2e/test_realtime_guide.py:738-815; .project/build/verify-ledger.jsonl（4e12fe1） |
| project Verify（`cargo test`、`cargo clippy --all-targets -- -D warnings`、`cargo fmt --check`、ctest、`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl（最終行）; e2e/conftest.py; e2e/test_rss_budget.py:27 |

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
- review/wave-2.cycle1.md
- tasks/T001-uppercase-rescue.md
- tasks/T002-readme-update.md
- tasks/T003-dev-docs-cleanup.md
- tasks/T004-test-hardening.md
- tasks/T005-rss-and-constitution.md

## Notes

- none
