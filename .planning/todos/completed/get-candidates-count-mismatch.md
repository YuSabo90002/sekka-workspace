---
id: get-candidates-count-mismatch
created: 2026-09-20
source: code-review-01.2
severity: minor
status: resolved
suggested_phase: 02.1
origin: "01.2-REVIEW.md WR-01"
resolved_phase: 02.1
resolved: 2026-09-23
resolved_by: "02.1-04 (commits ca15a68 RED / 4817b9e GREEN)"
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

## 解決（2026-09-23、Phase 02.1 / プラン 02.1-04）

`suggested_phase: 02.1` のとおり本フェーズで塞いだ。`resolves_phase` フィールドを
持っていなかったため `phase.complete` の自動クローズが拾わず、オーケストレータが
手動でクローズした。

実際の欠陥は「count の数え方」ではなく**スロットが書かれないまま残ること**だった。
旧実装は `CString::new` が失敗した要素を書かずに素通りしていたため、
`sekka_free_candidate_list` が未初期化のポインタ位置を走査しうる状態だった。

修正後（`libsekka/src/capi.rs`）:
- 変換に失敗した要素にも `out[i] = ptr::null_mut()` を**必ず**書き、`count` に含める
- `count` = 書き込んだスロット数 = `sekka_free_candidate_list` の走査範囲で一致
- `free` 側は NULL スロットを読み飛ばす
- 契約を `sekka_context_get_candidates` と `sekka_free_candidate_list` 双方の
  doc コメントおよび `fcitx5-sekka/src/sekka.h` に明記

コードレビュー（`02.1-REVIEW.md`）が `max_count <= 0` / offset 範囲外 /
NUL バイト候補 / panic unwind の全ガード経路を追跡し、count と解放範囲の
不一致を構成できないことを確認している。ROADMAP Phase 02.1 SC7 として
`02.1-VERIFICATION.md` でも検証済み。
