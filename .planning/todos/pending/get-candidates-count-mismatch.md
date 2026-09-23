---
id: get-candidates-count-mismatch
created: 2026-09-20
source: code-review-01.2
severity: minor
status: pending
suggested_phase: 02.1
origin: "01.2-REVIEW.md WR-01"
---

# `sekka_context_get_candidates` の count と実書き込み数がずれうる

## 問題

`libsekka/src/capi.rs:637-668` / `:736-750`。
候補を `CString::new` で変換する際、**NUL バイトを含む候補があると変換に失敗**する。
その場合に戻り値の `count` と実際に配列へ書き込んだインデックスがずれ、
`sekka_free_candidate_list` が範囲外の確保済みポインタを解放し損ねて**リーク**する。

## 踏む条件

辞書エントリに NUL バイトが混入している場合。通常の SKK-JISYO 由来の
`master-dict.db` では起きないが、ユーザー辞書や細工された辞書ファイルでは起こりうる。
Phase 02.1「あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す」が辞書フォーマットと
候補生成経路を触るので、そこで併せて塞ぐ（2026-09-23 に Phase 3 から移管。`03-CONTEXT.md` D-56）。

## 直し方の方針

変換に成功した件数を数えて返すか、失敗した候補をプレースホルダで埋めて
count と書き込み数を常に一致させる。どちらでも `sekka_free_candidate_list` の
契約（count 個を解放する）が守られる。
