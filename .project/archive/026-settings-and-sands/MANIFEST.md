# Archive — 026-settings-and-sands

Milestone: settings-and-sands
Shipped: 2026-12-12
Final verdict: all criteria met; project verify passed
Waves: 3  Tasks: 12 done / 12 total  Review cycles used: 1/1/1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| 設定のダイアログで変換キーを Ctrl-J から別のキー（例: Ctrl-O）に変えて保存すると、メモ帳を開き直さずに次の打鍵から `Kanji` + 新しいキー → 漢字 になり、Ctrl-J では変換されない。辞書のパスを変えて保存したときも次の打鍵から新しい辞書で変換し、開けないパスのときは前の辞書のまま変換を続けて利用者に知らせる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:628–634, 720–731; .project/build/verify-ledger.jsonl (commit 5dab87d); gh run 48906802794 job "windows-sekka (Rust, Windows)"; windows-sekka/settings/src/capture.rs:81,103–108 |
| 設定のダイアログで SandS を ON にすると、メモ帳と Edge で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → 漢字、スペースだけを押して離す → 空白が1つ入る（押しっぱなしのリピートでも1つ）、が fcitx5-sekka の README の SandS の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:589–595, 636–640, 708–731; .project/build/verify-ledger.jsonl (5dab87d); gh run 48906802794; libsekka/src/capi.rs (process_release, `release_forward_as_text`) |
| 設定のダイアログで sticky shift のキーを設定すると、メモ帳と Edge で、そのキー → `kanji` + Ctrl-J → 漢字、そのキーを2回 → そのキーの文字が1つ入る、が fcitx5-sekka の README の sticky shift の節と同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:641–643, 720–731; .project/build/verify-ledger.jsonl (5dab87d); gh run 48906802794 |
| 設定のダイアログで選択キーを数字に、候補の配置を横に変えると、次の候補ウィンドウから1ページ10件・数字のラベル・横並びになり、横並びでも候補をクリックで選べる。ヒントのキーを空にするとヒントの絞り込みが効かなくなる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:644–645; windows-sekka/tip/src/tsf/popup.rs:18,383–410; windows-sekka/tip/src/candidate_layout.rs; .project/build/verify-ledger.jsonl (5dab87d) |
| 設定ファイルが無い状態では fcitx5-sekka と同じ既定値で動き、ダイアログで保存すると `%APPDATA%\Sekka\config.json` ができる。ダイアログは不正な値を保存しない。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、その項目（壊れた JSON は全項目）が既定値に戻され、接続中の TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回知らせる（同じ知らせは直すまで繰り返さない）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。 | met | windows-sekka/docs/manual-check.md:626–627, 633, 635; windows-sekka/config/src/lib.rs:394–457; windows-sekka/config/tests/config.rs; .project/build/verify-ledger.jsonl (5dab87d) |
| `capi.rs` の単体テストがキーの文字列の読み取りと、離しの時点の転送を文字の確定に替える設定を確かめ、Windows の CI のジョブ（設定の読み込み・読み直し・不正な値・SandS・sticky shift の打鍵列を含むサーバの統合テスト）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。 | met | gh run 48906802794; .project/build/verify-ledger.jsonl (5dab87d); .project/review/final-gap-1.md; libsekka/src/capi.rs (`sekka_context_new`, `sekka_key_from_string`, `sekka_context_set_release_forward_as_text`) |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- review/wave-2.cycle1.md
- review/wave-3.cycle1.md
- tasks/T001-libsekka-key-string-and-release-forward.md
- tasks/T002-config-crate-and-server-settings.md
- tasks/T003-settings-exe-skeleton-embed-resource.md
- tasks/T004-manual-check-sands-early.md
- tasks/T005-manual-check-sands-early-record.md
- tasks/T006-protocol-v4-server-reload.md
- tasks/T007-tip-notice-and-horizontal-candidates.md
- tasks/T008-settings-dialog.md
- tasks/T009-manual-check-m026.md
- tasks/T010-settings-doc-and-constitution.md
- tasks/T011-manual-check-m026-record.md
- tasks/T012-tip-release-carries-character.md

## Notes

- none
