# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

Evidence: the orchestrator's isolated Verify of T006 in its Log (sidecar `gsd-path-verify/task-t006-verify`, second attempt, pass, exit 0; regression Verifies of T004 and T005 in the same sidecar, pass) and the declared-files diff of the landing commit f085e3453db23b7b51260140b0f14f81afd5e09c, whose parent 8b9b231b6a240bdc6889b69d6162a56819b99b7f equals the recorded base. The first attempt was blocked by the T005 regression Verify (`test_e14_manual_check_matches_fetch_skk_jisyo` read the lowercase setup.exe SHA-256 on a line containing `SHA256` as a dictionary pin); the coder rewrote those two lines to keep only the author's uppercase `Get-FileHash` value, and the second sidecar run passed every Verify. The T006 Verify reads the live public repository through `gh`: README.md / README.en.md byte-equal to the monorepo, LICENSE and DICTIONARY at the root, every commit message printable ASCII, a successful `ci.yml` run on the head of `master`, the `v0.1.0` assets exactly `SHA256SUMS,sekka-0.1.0-setup.exe`, the latest `release.yml` run on `v0.1.0` success, `sha256sum -c SHA256SUMS` OK on the downloaded assets, every `M028-SC2-*` row `合`, and the date, build and release URL in 「### M028 の記録」; it also checks PUBLISHING.md 「## 初回公開（済み）」 names `pub/windows-sekka` and `mirror/windows-sekka`.

## T006 — windows-sekka の初回公開とリリース v0.1.0 を記録し、作者の仮想環境での確かめを手順書に書き写す: pass

- ✅ T006/AC1 — The Verify confirmed (exit 0) that the public `master` README.md and README.en.md equal `windows-sekka/README.md` and `README.en.md` byte for byte, LICENSE and DICTIONARY are at the root, and every public commit message is ASCII (the history is the single initial commit cb94d8e8ed5eac9aad4b7417bad480c093f21ebc, `Initial commit: windows-sekka 0.1.0`, no parent, tree = `HEAD:windows-sekka` of 8b9b231). PUBLISHING.md 「## 初回公開（済み）」 now lists windows-sekka with `pub/windows-sekka` and `mirror/windows-sekka` (diff of f085e34).
- ✅ T006/AC2 — Release `v0.1.0` has exactly `sekka-0.1.0-setup.exe` (13487224 bytes) and `SHA256SUMS`; `sha256sum -c` passed; Release run 48953516353 success. All five `M028-SC2-*` rows are `合`, matching the author's report of 2026-12-12 relayed verbatim (SC2-1 合; SC2-2 合, kept from the 「詳細情報」 window per the author's 「詳細情報の窓から保持」; SC2-3 合 with `F2D202A0…76FF94`; SC2-4 合, SmartScreen 出なかった; SC2-5 合, no re-sign-in). 「### M028 の記録」 has date 2026-12-12, build 26200.10248, the release URL, UAC 「無効状態」, the SHA-256 match, and the Edge download warning text from the author's screenshot.
- ✅ T006/AC3 — Public CI run 48953215983 on the `master` head cb94d8e is success (and run 48953516324 on the tag); the job builds without the monorepo `[patch]`, runs `cargo update --workspace`, then the `--locked` steps (T002 / E7 / C3).
- ✅ T006/IF1 — The release contract (tag `v0.1.0`, Release name, the two assets, the `sha256sum` line form, root `.github/workflows/ci.yml` and `release.yml`) holds on the public repository.
- ✅ T006/IF2 — Only the 合否・備考 cells and the `### M028 の記録` field values were filled; the table ids, columns, steps and expectations written by T005 are unchanged, and M023〜M027 sections are untouched.
- ✅ T006/IF3 — `## windows-sekka の初回公開` (T004) is unchanged; the record was added under `## 初回公開（済み）`.

Warnings (non-blocking):
- The README download steps (「…」→「保存」→「詳細表示」→「保持する」) do not name the 「詳細情報」 link the Edge warning dialog shows; the author kept the file from that dialog. Recorded as an observation in 「気づいたこと」; README unchanged.
- The `Test-Path` output text for `M028-SC2-1` was not reported (the row is 合 per the author); the record says 報告なし.
- T006's Verify uses `cd "$D"` with `D=$(mktemp -d)`, which the gsd-path guard rejects in an interactive shell; the orchestrator sidecar ran it unchanged and passed.

Contract violations (blocking):
- none. The landing commit changes only `PUBLISHING.md`, `windows-sekka/docs/manual-check.md` (declared) and the task file (orchestrator fields and appended Log).

## Intent coverage

### SC1 — 公開リポジトリ `windows-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ節の並びと同じ表）で、入れ方（リリースのページから setup.exe を取り `SHA256SUMS` で確かめる手順を含む）・消し方・打鍵表と操作表・設定・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意が書かれている。: pass
- ✅ Public `master` README.md / README.en.md are byte-equal to the monorepo files whose content and E1 parity T003 proved (wave 2 review pass); LICENSE and DICTIONARY at the root (T006 Verify pass).

### SC2 — 公開 `windows-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った setup.exe と `SHA256SUMS` があり、作者が Win11 x64 の仮想環境で（M027 で入れた版をインストールされているアプリの一覧から削除した後に）リリースのページから setup.exe を取り、`SHA256SUMS` の値と一致することを確かめ、SmartScreen の警告が出たら README の手順で越えて入れると、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。警告が出なかったときは「出なかった」と記録する。作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否・リリースの URL）を残す。: pass
- ✅ Release `v0.1.0` built by public Release run 48953516353 carries the two assets; `M028-SC2-1`〜`M028-SC2-5` are `合` with date, build, release URL and SmartScreen reactions in 「### M028 の記録」 (T006 Verify pass).

### SC3 — 公開 `windows-sekka` の CI（`master` への push とタグの push で動く）が、モノレポの `[patch]` なしで公開 libsekka の `v0.14.0` への git 依存だけで、`sekka` の lock の項だけを解き直した（`cargo update --workspace`。C3）後に `--locked` で fmt・clippy・build（x64 のサーバ・TIP・設定 exe、x86 の TIP）・test を通して緑。: pass
- ✅ Public CI runs 48953215983 (`master`) and 48953516324 (tag `v0.1.0`) are success (T006 Verify checks the `master` head run).

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: README download steps omit the 「詳細情報」 entry point of the Edge warning (observation only)
