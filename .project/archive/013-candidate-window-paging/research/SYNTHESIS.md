# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- Enter — 選び直し中の Enter・Ctrl-M は選んでいる候補を確定してアプリへ転送する。第1候補の表示中の Enter と同じ経路（確定してから転送フラグ）。単語登録中の Enter は今と同じ（INTENT SC1、「1: a」、`libsekka/src/capi.rs` の `handle_selecting_key`・`handle_registration_key`）
- 選ぶキー — 設定 `SelectionKeys` で中段 `asdfjkl`（既定）か数字 `1234567890`。ラベルのキーで表示中のページのその位置の候補を確定（改行なし）。候補の無い位置は消費して何もしない。大文字・ラベルに使っていないキーは今と同じ（INTENT SC2・E2〜E4・E6、「2: a」、ddskk `skk-henkan-show-candidates-keys`）
- ページ送り — 1ページの件数は選ぶキーの数。変換キー（`TriggerKey`）と Ctrl-N は次のページ、Ctrl-P は前のページ、移った先の先頭を選び、端は反対の端へ。1つずつ動くキーは無くす（INTENT SC3・E1・E7・E8、「2: Ctrl-Pは前ページに戻す用に変更する。基本的にページ送りを使うUIとする。」「Ctrl-N: a」）
- 並び — 設定 `CandidateLayout` で縦（既定）か横。`SekkaCandidateList::layoutHint` で出す（INTENT SC4、「4: a」、`fcitx5-sekka/src/sekkacandidatelist.cpp`）
- 置き場所 — どの候補を選ぶか・ページの位置は libsekka（憲章 III、INTENT N2）。fcitx5-sekka は `sekka_context_get_candidate_index` の位置と選ぶキーの数からページの先頭を求めて写す（今の `pageStart_ = (cursorIndex_ / pageSize_) * pageSize_` と同じ形）
- 版 — 両サブツリー 0.10.0、SONAME `libsekka.so.0.10`、下限 `>=0.10.0`。書き換える所は M011・M012 と同じ（INTENT SC6、「5: a」）
- 検証の安全・言語・project Verify — M012 と同じ。`readelf` を grep するところは `LC_ALL=C`（INTENT Constraints・N5）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が libsekka に選び直し中の Enter の確定と転送・ページ送り・選ぶキーの C ABI とラベルのキーでの確定・版 0.10.0 を入れ、libsekka の既存テストを置き換えた動きに合わせる。T002 が fcitx5-sekka の設定2つ・ラベル・1ページの件数・並び・E2E・置き換えた動きを確かめていた既存テストの書き換え・README・版 0.10.0 を入れて SC1〜SC7 を確かめる（M012 と同じ形）。
- **Pitfalls → tasks**: 選び直し中の次候補は Ctrl-J そのものでなく `TriggerKey`（D-109）→ T001・T002 はページ送りもそのキーに付ける。既存テストの書き換えは置き換えた動きだけ（INTENT SC7・N4）→ T001・T002 の Approach。新しい設定キーは `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（LESSONS.md）→ T002。SONAME が変わるので fcitx5-sekka は cinstall の後に再ビルドが要る → project Verify の順。

## User rulings

- 「1.変換候補表示中にEnterを押したら改行とならず変換結果の決定になる。2.変換候補表示中をSKK同様その1.数字またはアルファベット(既定キーボード中段)で候補選択できるようにする。その2.Ctrl+Jは変換候補をページ送りする。その3.変換候補を横にもできるようにする。」（2026-11-29、define）
- 「1.変換候補表示中にEnterを押したら改行とならず変換結果の決定になってしまっているので改行を挿入すべきという意味」（2026-11-29、define）
- 「1: a 2: Ctrl-Pは前ページに戻す用に変更する。基本的にページ送りを使うUIとする。 3: a 4: a 5: a」（2026-11-29、define）
- 「2: a  Ctrl-N: a」（2026-11-29、define）
- 「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」（2026-11-29、define）
- 「approve」（2026-11-29、define の INTENT 承認）

## Still unknown

- なし
