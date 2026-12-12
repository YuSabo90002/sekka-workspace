# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

Inspection mode: verify-only (orchestrator-written, no reviewer spawned). Evidence: the task's isolated Verify recorded in `.project/build/verify-ledger.jsonl` for landing commit 7003923ef91c4785a32e6906b1acc22125d26155 (base 4fd6642eaa16780e37e251daf730f96b9fb0a1f1); `build_state.py verify-lookup` with that exact command and commit returns `reuse: true`, result `pass`, exit_code 0, stdout ending `ok`. The landing also reran the Verifies of the tasks that share `windows-sekka/docs/manual-check.md` (T004, T005, T009), each exit 0. Declared-files check: `git diff --stat 7003923^ 7003923` touches only `windows-sekka/docs/manual-check.md` (the task's single declared file) and the task file (status, agent, base, Log).

## T011 — 作者が wave 2 の Windows の CI の artifact で打った「M026 の確認の表」の結果を、手順書の合否・備考の列と「M026 の記録」欄に書き写す（否があれば否のまま書いて止まる）: pass

- ✅ T011/AC1 — In "## M026 の確認の表" every one of the 21 rows has its 合否 filled from the author's report of 2026-12-12: the 20 rows other than `M026-E7` are `合`, and `M026-E7` (record only) holds 「記録: 各テストの期待値の通り…」. "### M026 の記録" has the date 2026-12-12, build 26200.10248, the run URL https://github.com/YuSabo90002/sekka-workspace/actions/runs/48906802794 (the four files from that run), the replacement order (E16 合), the Notepad++ record, every row's result and 気づいたこと: なし. The recorded Verify (exit 0) checks these fields, that no row is 否, and that the M023–M025 sections, the prerequisite record and the early-check section with its record are unchanged.
  - `M026-E3` and `M026-N7`: the 備考 columns quote the author's observations and rulings of 2026-12-12 verbatim (E3 「(1)」; N7 「(1) 推奨どおり、一覧に足されず保存もされていなければ合、備考に起きたことと出た文を書き、期待は T011 で直す」), and the expectation text was corrected to the implementation as those rulings direct (E3: focus moving to the dialog commits `Kan` — TIP `OnSetFocus` → `finish_composition`; the in-preedit reload is held by `server/tests/reload.rs` `e3_`, which passed over the real pipe in Windows CI run 48906802794. N7: Windows may take the key first and the dialog shows 「キーの設定をやめました。」; the key is never added or saved). The task Log records this change to the expectation column.
  - SC1–SC5: the author's walkthrough records in the manual are complete and all 合 (SC1: SC1-1〜4 and E3; SC2: SC2-1〜3 and E6; SC3: SC3-1, SC3-2, E8; SC4: SC4-1, SC4-2; SC5: SC5-1〜4 and N7).
- ✅ T011/IF1 — The manual keeps the shape T009 defined and T011 fills: the heading `## M026 の確認の表` with columns `| id | 手順 | 期待 | 合否 | 備考 |`, the 21 `M026-` rows, and the "### M026 の記録" fields; T011 changed only the 合否/備考 cells, the E3/N7 expectation text named above, and the record values (`git diff 7003923^ 7003923 -- windows-sekka/docs/manual-check.md`; the recorded Verify, exit 0, parses the table by that heading and those columns).

Warnings (non-blocking):
- The author left two optional details blank (what Ctrl-J did in `M026-SC1-1`, the result-line text for `M026-N7`/Alt+Tab); they are recorded as 報告なし, not invented.

## Intent coverage

Scope note: wave 3 owns only the author-record clause of SC1–SC5 (T011); the other parts were judged in waves 1 and 2.

### SC1 — 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。辞書のパスを変えて保存したときも次の打鍵から新しい辞書で変換し、開けないパスのときは前の辞書のまま変換を続けて利用者に知らせる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ T011/AC1: the author walked rows `M026-SC1-1`–`4`, `M026-E3` and `M026-N7` on 2026-12-12 with Windows CI run 48906802794 and all are 合 (E3 and N7 by the rulings recorded in their 備考); "### M026 の記録" holds the date, build 26200.10248 and every row's result. Evidence: recorded T011 Verify (exit 0) and the diff of 7003923. This completes the author-record clause that wave 2 left to T011.

### SC2 — 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ T011/AC1: rows `M026-SC2-1`–`3` and `M026-E6` are 合 (Notepad and Edge), `M026-E7` is recorded (「各テストの期待値の通り」); recorded in "### M026 の記録". Evidence: recorded T011 Verify (exit 0).

### SC3 — 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ T011/AC1: rows `M026-SC3-1`, `M026-SC3-2` and `M026-E8` are 合; recorded in "### M026 の記録". Evidence: recorded T011 Verify (exit 0).

### SC4 — 設定のダイアログで選択キーを数字に、候補の配置を横に変えると、次の候補ウィンドウから1ページ10件・数字のラベル・横並びになり、横並びでも候補をクリックで選べる。ヒントのキーを空にするとヒントの絞り込みが効かなくなる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ T011/AC1: rows `M026-SC4-1` and `M026-SC4-2` are 合; recorded in "### M026 の記録". Evidence: recorded T011 Verify (exit 0).

### SC5 — 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。ダイアログは不正な値を保存しない。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、その項目（壊れた JSON は全項目）が既定値に戻され、接続中の TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回知らせる（同じ知らせは直すまで繰り返さない）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。: pass
- ✅ T011/AC1: rows `M026-SC5-1`–`4` and `M026-E16` are 合; recorded in "### M026 の記録". Evidence: recorded T011 Verify (exit 0).
