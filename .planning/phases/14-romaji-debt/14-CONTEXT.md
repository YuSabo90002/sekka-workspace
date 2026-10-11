# Phase 14: ローマ字の負債整理 - Context

**Gathered:** 2026-10-11
**Status:** Ready for planning

<domain>
## Phase Boundary

v1.4 監査が持ち越したローマ字の負債（`13-REVIEW.md` の IN-01〜03）を閉じる。

- ROMA-07: 逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we を「意図どおり（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿）」と決定して記録し、その到達（`yuwe` で読み「ゆゑ」の語があいまい候補に出る）をテストで固定する
- ROMA-08: `conversion.rs` のテストの写し `kana_of` を消し、本番の `romaji_to_kana` を使う
- ROMA-09: `xyi`／`lyi`／`vyi` の出力を決めた形で固定する

新しい入力機能は足さない。ROMA-09 で足す3規則以外、既存の入力の出力は変えない。

</domain>

<decisions>
## Implementation Decisions

ユーザーは3論点すべてについて「推奨で進める」と回答した（2026-10-11）。ROADMAP の Cross-cutting constraints（covered_files の境界、逆表の向きを変えない、FORMAT_VERSION・マスター辞書再生成・README・`spec.md` に触らない、3層ゲート緑）はそのまま有効で、ここでは繰り返さない。

### ROMA-09: `xyi`／`lyi`／`vyi`
- **D-213（直す。Mozc に寄せて3規則を足す）:** `xyi`→ぃ、`lyi`→ぃ、`vyi`→う゛ぃ（U+3046 U+309B U+3043。D-207 の字形で、U+3094・U+3099 は使わない）を `romaji.rs` の `rule!` に足す。現在の「字＋ゐ」（`x`/`l`/`v` が素通しされ、残りの `yi` が D-205 の `yi`→ゐ に当たる副作用）は、旧字体のかなが紛れる誤出力なので固定しない。
  - 根拠（実測 2026-10-11）: Mozc `src/data/preedit/romanji-hiragana.tsv` は `xyi`/`lyi`→ぃ、`vyi`→ゔぃ、`cyi`→ちぃ、`xye`/`lye`→ぇ、`vya/vyu/vye/vyo`→ゔゃ… を持つ。本家 kiyoka/sekka `emacs/sekka-roman-lib.el` にはこれらの規則が無い（`("ゐ" "yi")` のみ）。本家は判断材料であって準拠先ではない（v1.2 以降の方針）。
  - 足すのは要件が名指しした3本だけ。既存の規則の出力は変えない（D-210 のスナップショットは緑のまま）。規則入力の一意性（D-209）を守る。
- **D-214（名指し外の同類は現状を固定する）:** `fyi`→`fゐ`、`cyi`→`cゐ`、`qyi`→`qゐ` は今回直さず、`rules_left_out_keep_their_current_output` に現状の出力として期待値を足し、コメントに「ROMA-F 系の持ち越し。直すときに期待値を変える」と書く（IN-03 の Fix の趣旨。将来の変化を判別する足場）。
- **D-215（`vy` の前方一致の広がりを確かめる）:** `vyi` を足すと `vy` が前方一致の途中状態になる（`xy`/`ly` は `xya`/`lya` で既に途中状態）。`vya`・`vyu`・`vye`・`vyo`・`vy` 単独・`vy`＋子音など、`vy` で始まる入力の `convert()` が足す前と同じ出力になることを、v1.4 と同じ旧表／新表の差分走査（長さ1〜4）で実測し、変化があれば意図した変化として個別の期待値で固定する。差分が `xyi`/`lyi`/`vyi` とそれを部分文字列に含む入力以外に出たら、計画を止めて報告する。

### ROMA-08: 本番の `romaji_to_kana` の出し方
- **D-216（`romaji.rs` の自由関数へ移す）:** `SekkaContext::romaji_to_kana`（`context.rs:1682`、`self` を使っていない）を `romaji.rs` の公開自由関数（名前は planner の裁量。例 `romaji::to_kana(&str) -> String`）へ移し、`context.rs` の呼び出し4箇所（1281・1285・1391・1418 付近）をそれに置き換えて、メソッドは削除する。`conversion.rs` のテストは `kana_of` を消してこの関数を呼ぶ。可視性を上げる案と `SekkaContext` 経由のテスト案は採らない（前者は使わない `self` を残し、後者は語幹と送りを別々に検証できない）。
  - `context.rs` の変更はこの置き換えだけに限る（ROADMAP の covered_files 方針により Phase 14 の VERIFICATION には入れず、検証は `cargo test` の挙動で取る。入れない理由を VERIFICATION 本文に書く）。

### ROMA-07: ゐ/ゑ の逆表と到達テスト
- **D-217（決定の記録）:** 逆表の ゐ→wi／ゑ→we は意図どおり。`kana_romaji.rs` の該当行にコメント（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿。入力側は v1.4 から `yi`/`wyi`/`wye`。向きを直す話は ROMA-F2 とマスター辞書の再生成で扱う）を書き、PROJECT.md の Key Decisions に1行足す。
- **D-218（到達テストは `libsekka/tests/` の新規統合テスト）:** 読み「ゆゑ」の語を含む小さな辞書を読み込み、`Yuwe` から変換して、あいまい一致の候補に その語が出ることを確かめる（成功基準1をそのまま検証）。`context.rs` の `#[cfg(test)]` には置かない。辞書は既存の `libsekka/tests/fixtures/mini-dict.skk` を変えず、新規フィクスチャかテスト内の一時ファイルで用意する（どちらにするかは planner の裁量）。補助として `kana_romaji.rs` の単体テストで `kana_to_hepburn("ゆゑ")`=`yuwe` を固定してよい。

### Claude's Discretion
- D-216 の関数名・置き場所（`romaji.rs` 内の位置）
- D-218 の辞書の用意の仕方、テストファイル名、候補の確かめ方（候補一覧の中に含まれる、で足りる。順位は問わない）
- プランの分け方（1プランで足りる見込み）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件とフェーズ境界
- `.planning/ROADMAP.md` §Phase 14 — Goal・成功基準・covered_files の境界・Phase 15/16 との分担
- `.planning/REQUIREMENTS.md` — ROMA-07/08/09、持ち越しの ROMA-F1・ROMA-F2

### 負債の出どころ
- `.planning/milestones/v1.4-phases/13-romaji/13-REVIEW.md` — IN-01（逆表の ゐ/ゑ）、IN-02（`kana_of` の写し）、IN-03（`xyi`/`lyi`/`vyi` の副作用）
- `.planning/milestones/v1.4-phases/13-romaji/13-CONTEXT.md` — D-205〜D-212（規則追加、`wi`/`we` の変更、D-207 の う゛ 字形、D-209 一意性、D-210 スナップショット）
- `.planning/milestones/v1.4-phases/13-romaji/13-RESEARCH.md` — Pitfall 4 と Open Question 1（`yi` の副作用の実測）、旧表／新表の差分走査の方法

### 比較対象（外部）
- Mozc `src/data/preedit/romanji-hiragana.tsv`（https://github.com/google/mozc）— `xyi`/`lyi`/`vyi` の出力の根拠
- 本家 kiyoka/sekka `emacs/sekka-roman-lib.el` — これらの規則が無いことの確認

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `libsekka/src/romaji.rs` の `rule!` マクロと規則表（W row extensions の節に `yi`/`wyi`/`wye`、V row の節に `vu`〜`vo`、小書きの節に `xya`/`lya` 等）
- `romaji.rs` テストの `convert()` ヘルパー、`rules_left_out_keep_their_current_output`（1103行付近）、`every_rule_input_is_unique_so_rule_map_never_drops_a_rule`（956行付近）、D-210 スナップショット（569・929行付近）、`v_row_outputs_use_u3046_u309b_and_never_u3094_or_u3099`
- `candidate.rs` の `vaiorin_typed_through_the_context_reaches_the_katakana_candidate` — `SekkaContext` を打鍵で駆動するテストの前例

### Established Patterns
- 規則の追加は「旧表と新表の `convert()` 差分走査で、変わるのが名指しした綴りだけ」を実測してから固定する（v1.4 Phase 13）
- あいまい検索は打った生のローマ字と索引側の正準ヘボン式（`kana_to_hepburn`）を JW で比べる（`fuzzy.rs` 183行付近）。`yuwe` は かな完全一致（ゆうぇ）では当たらず、索引の `yuwe`（ゆゑ）に JW=1.0 で当たる

### Integration Points
- `context.rs` の `romaji_to_kana` 呼び出し4箇所（送り仮名分割の語幹・送り、置換後の読み、バッファの読み）
- `conversion.rs` テストの `kana_of`（417行付近、485・486・500行で使用）

</code_context>

<specifics>
## Specific Ideas

- `vyi` の出力は D-207 の2文字形「う゛」＋「ぃ」で、カタカナ候補では既存の `hiragana_to_katakana` により「ヴィ」になる（新たな処理は不要の見込み。テストで確かめる）

</specifics>

<deferred>
## Deferred Ideas

- `cyi`→ちぃ、`fyi`、`qyi` の修正、`xye`/`lye`→ぇ、`vya`/`vyu`/`vye`/`vyo`（Mozc にある）— ROMA-F 系の持ち越し（今回は D-214 で現状を固定）
- 逆表の ゐ/ゑ の向き・欠落エントリ — ROMA-F2（マスター辞書の再生成と同時）
- `wha`/`whu`、`ye` — ROMA-F1

### Reviewed Todos (not folded)
- 「Claude Code chat input loses committed text when a non-printable key is forwarded right after the commit」— キーワードの偶然一致。ローマ字と無関係
- 「Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first」— 学習単位の話で範囲外
- 「Decide phase branch model and restore worktree isolation without origin」— 開発運用の話で範囲外

</deferred>

---

*Phase: 14-ローマ字の負債整理*
*Context gathered: 2026-10-11*
