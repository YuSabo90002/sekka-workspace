# Phase 15: スラッシュ区切り - Context

**Gathered:** 2026-10-11
**Status:** Ready for planning

<domain>
## Phase Boundary

英字と日本語を `/` で区切って1文節ずつ変換できるようにする（SLASH-01〜05、TEST-07）。

- ローマ字バッファがあるときの `/` は、左を変換せずにそのまま確定し、`/` を preedit に保留する
- 保留の後が Ctrl-J なら `/` を捨てて後ろだけを変換し、それ以外のキーなら `/` を文字として確定する
- 保留中の `/` の直後の `/` は、保留していた `/` を文字として確定し、自分が新しい保留になる
- バッファが空の `/` は従来どおりそのまま出る
- 打鍵数はどの場面でも本家と同じ（`Linux/nihongo` Ctrl-J → 「Linux日本語」、14打）

リアルタイムガイド（Phase 16）と、`/` 以外の区切り文字は扱わない。

</domain>

<decisions>
## Implementation Decisions

ROADMAP の Cross-cutting constraints と「共有ファイルと covered_files の境界（v1.5 全体）」はそのまま有効で、ここでは繰り返さない。要点は次の3つ。

- `context.rs`・`capi.rs` は変えるが covered_files に入れない
- `conversion.rs`・`romaji.rs`・`kana_romaji.rs` は変えない
- E2E は新規 `e2e/test_slash_separator.py` に置き、`e2e/conftest.py` は触らない

議論は打鍵列の表で行い、全論点でユーザーが推奨案を選んだ（2026-10-11）。

### 保留の表し方（設計の土台）
- **D-219（保留した `/` はローマ字バッファ先頭の `/`）:** 保留状態を、ローマ字バッファの先頭に置いた `/` として表す。preedit は `/nihongo` のようにそのまま見える（SLASH-01）。
  - こう表すと、次の挙動が既存の規則からそのまま出てくる。例外は D-221 の Ctrl-J だけになる。
    - SLASH-02: 空白・Enter・Esc・記号は既存の D-03／D-158／D-162 の経路で `/…` を文字として出す
    - D-222: BackSpace の戻し先（`raw_romaji`）に `/` が含まれる
    - D-225: フォーカス喪失・IM 切替では、ローマ字と同じ扱いになる
    - D-227: 単語登録の中でも同じ規則で動く
  - ユーザーが承認したのは、この表し方から出てくる挙動（D-220〜D-227）である。表し方そのものは planner が変えてよい。ただし、D-220〜D-227 の観測できる挙動はすべて保つこと。
  - `/`（keysym 0x2F）は `is_romaji_char` に入れない。かなへの変換規則（`romaji.rs`）に `/` は現れない。

### `/` キーの分岐（SLASH-01・03・04）
- **D-220（`/` の判定は新しい分岐、バッファの有無で分ける）:**
  - **Input 状態でローマ字バッファが空でないとき**（先頭が保留の `/` でもよい）: バッファをそのまま確定し（左は変換しない）、バッファを `/` 1文字にする。
    - `Linux` `/` → アプリ「Linux」、preedit `/`
    - `/or` `/` → アプリ「/or」、preedit `/`
    - `/` だけのとき `/` → アプリ「/」、preedit `/`（SLASH-03 の連鎖）
  - **バッファが空のとき**（変換結果が preedit にある直後を含む）: 従来の D-158 のまま。変換結果があればそれに `/` を連結して確定し、無ければキーを消費せずにアプリへ渡す（SLASH-04）。
  - **Selecting 状態（再選択中）の `/`:** D-09 の表に無いので「その他のキー」として確定する。その後バッファが空の Input として処理し、`/` は文字として出る。
  - この分岐は D-158 の例外である。D-12 の単一 flush 点との並べ方は planner の裁量。ただし、バッファが空でないならアプリへ送っていない変換結果は無い、という不変条件を崩さないこと。
- **D-224（境目の打鍵列。ユーザー承認済み）:**

  | 打鍵 | 打鍵数 | 結果 |
  |---|---|---|
  | `Linux` `/` `nihongo` Ctrl-J | 14 | Linux日本語 |
  | `Z` `/` `/` `nihongo` Ctrl-J | 11 | Z/日本語 |
  | `nihongo` Ctrl-J `/` `eigo` Ctrl-J | 14 | 日本語/英語（変換直後の `/` は素通しで、保留にならない） |
  | `https:` `/` `/` `example.com` 空白 | 20 | https://example.com␣ |
  | 行頭で `/` `/` | 2 | //（どちらもアプリへ素通し） |
  | `a` `/` `b` `/` `c` Ctrl-J | 6 | a/b＋「c」の変換結果（直前の `/` 1つだけを捨てる。本家と同じ） |
  | `and/or` 空白 | 7 | and/or␣ |
  | `usr/bin` Enter | 8 | usr/bin＋Enter |
  | `and/or/Z/c/` | 11 | and/or/Z/c ＋ preedit に保留の `/` |

### Ctrl-J（SLASH-01・論点②）
- **D-221（先頭の `/` を1つ外して変換する）:** Input 状態でバッファの先頭が `/` のとき、Ctrl-J は `/` を外した残りを変換する。
  - `LastCommit.raw_romaji` には `/` を含めて残す（D-222 の戻し先にするため）。
  - 候補の生成・読み（`LastCommit.reading`、単語登録の読み）・学習には、`/` を外した残りだけを使う。
- **D-221a（後ろが空の保留への Ctrl-J は何もしない＝案P）:** バッファが `/` 1文字のときの Ctrl-J は、キーを消費して何も変えない（`/` は保留のまま）。
  - 本家と同じ挙動。本家は `/` が `sekka-skip-chars` に無いので変換範囲が0文字になり、何も起きない（`sekka.el:122`・`:889-890`）。
  - 退けた案:
    - 案Q（`/` を捨てる）: `/` が黙って消えるので SLASH-05 に反する
    - 案R（`/` を文字として確定する）: Ctrl-J が「区切りを捨てる」と「区切りを確定する」の両方の意味を持ってしまう

### BackSpace（SLASH-05・論点①）
- **D-222（保留から変換した後の BS は `/` ごと戻す＝案1）:** D-160 の戻しは `raw_romaji`（`/` を含む）に戻して末尾を1字削る。
  - 例: `Linux/nihongi` Ctrl-J BS → preedit `/nihong`
  - 続けて `o` Ctrl-J → 「Linux日本語」（17打。案2でも打鍵数は同じ）
  - 退けた案2（`/` は戻さない）は、変換をやめて空白を打つと「Linuxnihong 」となり、`/` が黙って消える。
  - D-161 で再選択中から戻すときも同じ。
- **D-222a（保留の `/` だけが残るときの BS）:** `/` を消して preedit を空にし、キーは消費する。次の BS は従来どおりアプリへ届く（例: `Linux/` BS BS → アプリ「Linu」）。
  - 退けた案（`Linux` を preedit に戻す）は、確定済みの文字をアプリから取り返す必要がある。これは Phase 01.1 で撤回した旧 D-08 と同じ形なので採らない。
  - 保留の後にローマ字があるときの BS は、普通に末尾を削る（`/nih` → `/ni`）。

### フォーカス喪失・IM 切替・Ctrl-R（SLASH-05・論点④）
- **D-225（フォーカス喪失・IM 切替はローマ字と同じ）:**

  | 場面 | フォーカス喪失（D-14） | IM 切替・明示リセット（D-15） |
  |---|---|---|
  | `Linux/nih` まで打った後 | アプリ「Linux」、`/nih` は捨てる | 同左（`finalize_staged` はローマ字を出さない、今と同じ） |
  | `Linux/nihongo` Ctrl-J（日本語が preedit にある）の後 | アプリ「Linux」、日本語は捨てる | アプリ「Linux日本語」 |

  - フォーカス喪失のときに `/` だけを出す案は取れない。D-14 はフォーカス喪失時に何も確定しない決定で、fcitx5 本体の不具合 G-01.1-4 を避けるためのもの。
- **D-226（Ctrl-R）:**
  - 保留から変換した後の Ctrl-R: 登録の読みに `/` を含めない（`Linux/nihongo` Ctrl-J Ctrl-R → 読み「にほんご」）。
  - 変換前の保留中の Ctrl-R: 既存の Ctrl キーの経路（D-03／D-162）に乗る。`/nih` をそのまま確定し、Ctrl-R はアプリへ送る。今の `nih` Ctrl-R と同じ。
- **D-227（単語登録の中も同じ規則）:** 登録中の内側のコンテキストでも D-220〜D-222 が同じに効く。
  - 例: 登録中に `T` `C` `P` `/` `I` `P` Enter → 登録する語は「TCP/IP」
  - Enter で登録を終えるとき、残りの `/IP` は `finish_registration` → `commit_raw_romaji` で語に足される。

### テスト（TEST-07）
- **D-228:** D-220〜D-227 と D-224 の表の各行を、libsekka の単体テストと隔離 fcitx5 の E2E で固定する。
  - libsekka 側は、公開 API（`sekka_context_process_key_event` など C ABI、または `SekkaContext`）で書けるものを新規の `libsekka/tests/slash_separator.rs` に置くことを推奨する（ROADMAP の推奨。Phase 15 の covered_files に Phase 15 だけが変えるファイルを載せるため）。
  - E2E は新規の `e2e/test_slash_separator.py` に置く。
  - プランの終わりに3層ゲート（`cargo test` / `ctest` / `pytest`）が全て緑であること。

### Claude's Discretion
- D-219 の内部表現の細部（`romaji_buffer` 先頭の `/` か別のフラグか）。ただし D-220〜D-227 の挙動は不変であること
- `/` の分岐を `dispatch_input` のどこに置くか、ヘルパーの名前、`context.rs` と `capi.rs` の役割分担
- 単体テストを `libsekka/tests/` と `#[cfg(test)]` のどちらに置くか（推奨は前者）、プランの分け方

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件と範囲
- `.planning/ROADMAP.md` §「Phase 15: スラッシュ区切り」と §「共有ファイルと covered_files の境界（v1.5 全体）」 — 成功基準と covered_files の方針
- `.planning/REQUIREMENTS.md` — SLASH-01〜05、TEST-07
- `.planning/PROJECT.md` §「Current Milestone: v1.5」 — 案 B の定義と本家の出典

### 本家 Sekka（判断材料）
- 本家 kiyoka/sekka master `0f73ee9` の `emacs/sekka.el:122`（`sekka-skip-chars` に `/` が無い）と `:886-897`（変換範囲の直前の `/` を1つ消す）。GitHub https://github.com/kiyoka/sekka

### 既存の決定とコード
- `libsekka/src/capi.rs` の `dispatch_input`（:291付近） — D-160 の BS、D-12 の単一 flush 点、D-158、D-185、D-03 の分岐の並び
- `libsekka/src/capi.rs` の `is_romaji_char`（:71） — `/` は入れない
- `libsekka/src/context.rs` の `process_key`、`commit_raw_romaji`、`commit_with_trailing_char`、`backspace`（D-160）、`convert_and_stage`、`LastCommit`（`raw_romaji`／`reading`）、`finish_registration`、`finalize_for_reset`、`reset`
- `fcitx5-sekka/src/sekka.cpp` の `SekkaState::reset`（:185付近） — D-14／D-15 の分岐。変更しない見込み

### 既存テストのパターン
- `e2e/test_backspace_after_conversion.py`、`e2e/test_printable_key_commit.py`、`e2e/test_word_registration.py` — BS・D-158・登録の E2E の書き方
- `libsekka/tests/romaji_debt.rs` — `libsekka/tests/` の統合テストの前例（Phase 14）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `SekkaContext::commit_raw_romaji`: バッファをそのまま確定する。D-220 の「左を変換せず確定」と SLASH-02 にそのまま使える
- `SekkaContext::backspace`（D-160）: `raw_romaji` に戻して末尾を削る。`raw_romaji` に `/` が入っていれば D-222 は変更なしで成り立つ
- `finish_registration`: 内側の `commit_raw_romaji` を draft に足すので、D-227 は新しいコード無しで成り立つ見込み

### Established Patterns
- D-12: アプリへ送っていない変換結果は、キーイベントごとに1回だけ flush する。不変条件は「`last_commit` が Some ならローマ字バッファは空」（`debug_assert!` あり）
- D-158: 印字できるキーで `is_romaji_char` でないものは、確定文字列に連結して1回の CommitString で出し、キーは転送しない
- 現状の `/` は D-158 に落ちる（`Linux/` → 「Linux/」と確定）。Phase 15 はこの経路のうち、バッファが空でない場合だけを変える

### Integration Points
- `capi.rs` の `dispatch_input`（新しい `/` 分岐）と `context.rs`（Ctrl-J で先頭の `/` を外す処理、`/` を確定して保留する処理）
- C++ 側（`sekka.cpp`／`sekka.h`）は変えない見込み。保留した `/` は既存の preedit・commit の経路に乗る

</code_context>

<specifics>
## Specific Ideas

- 打鍵数はどの場面でも本家と同じに保つ（D-224 の表）
- 「`/` が二重に出る」「黙って消える」が無いことを、各キーの場面で確かめる（SLASH-05）

</specifics>

<deferred>
## Deferred Ideas

None — 議論はフェーズの範囲内に収まった。

### Reviewed Todos (not folded)
- `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` — Claude Code の入力欄で、確定直後に転送したキーの前の確定文字が失われる問題。`usr/bin` Enter（確定＋Enter 転送）も同じ経路に乗るが、既存の D-03 経路の問題で、このフェーズの範囲外
- `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` — 学習の単位の話でスラッシュ区切りと無関係（キーワードの一致のみ）
- `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` — ツールの話で範囲外

</deferred>

---

*Phase: 15-slash-separator*
