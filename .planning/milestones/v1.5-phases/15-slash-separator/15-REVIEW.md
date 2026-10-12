---
phase: 15-slash-separator
reviewed: 2026-10-11T00:00:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - e2e/test_slash_separator.py
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/tests/slash_separator.rs
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
status: issues_found
---

# Phase 15: コードレビュー報告

**Reviewed:** 2026-10-11
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

Phase 15 の差分（`80c0ccd^..HEAD`）を、決定 D-219〜D-228 と `15-CONTEXT.md` に照らして読んだ。対象は `capi.rs` の `/` 分岐、`context.rs` の `commit_and_hold_slash` と `convert_and_stage` の変更、Rust の統合テスト、E2E の3ファイルである。`cargo test --test slash_separator` は18本すべて通った。E2E は実行していない。

本体の実装は意図どおりに動く。次の経路を一つずつ追って確かめた。

- **D-220 の順序:** `/` の分岐は D-12 の単一 flush の後ろにある。flush が true を返すとローマ字バッファは空なので、`commit_and_hold_slash` が false を返して D-158 に落ちる。保留と flush の二重出力は起きない。
- **D-221 / D-221a / D-222:** 先頭の `/` は `build_candidate_list` の前に外す。`reading`・候補・学習には `/` が入らない。`raw_romaji` にだけ `/` を戻すので、`backspace`（D-160/D-161）は変更なしで `/` ごと戻る。バッファが `/` 1文字のときの Ctrl-J は consume して何も変えない。
- **D-227:** 登録中は `handle_registration_key` の分岐 5 から内側の `route_key` に入るので、同じ規則が効く。
- **D-225:** `finalize_for_reset` と `reset` はローマ字バッファを出さない。

BLOCKER（Critical）はない。見つかったのは、テストが保証する範囲の弱さ（WR-01）、防御的な枝での `/` の消失（WR-02）、ドキュメントの古さとテストの網羅の穴（Info）である。

## Warnings

### WR-01: E2E の「打鍵数」検証が自明な式になっている

**File:** `e2e/test_slash_separator.py:129-158, 219-231, 247-251, 269-290, 322-331, 455-475`（`handled_count` を使う全テスト）
**Issue:** 多くのテストが、打鍵数を `handled_count += 5` のように文字列長の定数で加算し、最後に `assert handled_count == 14` と比べている。たとえば `test_二つ目のスラッシュ…` は `+= 10` のあとに `+= 1` して `== 11` を確かめる。`test_httpsの後…` は `handled_count = 19` と代入してから `+= 1` し、`== 20` を確かめる。どちらも定数同士の足し算なので、実装がどうであっても真になる。

D-224 の表の核心は「打鍵数が本家と同じ」であり、各打鍵が消費されることがその根拠になる。その確認は `_文字列を打つ` の `assert all(results)` が担っているが、`/` だけは行頭で未消費になる設計なので、この assert が `handled` の値を保証する対象は「全部 True」に限られる。数を数えているように見えて数えていない状態は、後から読む人に「打鍵数を検証済み」という誤った安心を与える。Rust 側の `https_double_slash_example_com_takes_20_keystrokes` は実際の `consumed` を合算していて正しい。

**Fix:** `send_text` の戻り値の `True` の個数を実測して加算するか、定数の足し算をやめて、コメントに「打鍵数は D-224 の表のとおり」と書くだけにする。

```python
results = send_text(session.conn, session.addr, "Z//Nihongo")
handled_count = sum(1 for r in results if r)   # 実測
...
assert handled_count == 11
```

### WR-02: Ctrl-J の「候補が空」の枝で、保留の `/` が黙って消える

**File:** `libsekka/src/context.rs:1250-1255`（保留の `/` を外す処理は `:1223-1229`）
**Issue:** `convert_and_stage` は、先頭の `/` を外した後に `candidates.is_empty()` の枝で `committed_output = Some(raw_romaji)` を出す。この時点の `raw_romaji` には `/` が入っていない。`/` を `raw_romaji` に戻す処理（`:1262-1264`）は `else` 枝の中にあるからだ。そのため、この枝に入ると `/` は確定されず、`LastCommit` にも残らずに消える。

SLASH-05 は「`/` が黙って消えることが無い」ことを要件にしている。コメントでは D-05 によって空になることはないとされているので、今のところ到達しない。ただし、到達しない枝を「防御的」に残しておいて、そこで保留の `/` を失うのは筋が通らない。この枝を直すテストもない。

**Fix:** `/` を外した後に、この枝で `/` を戻して出す。到達しないことを `debug_assert!` で表明してもよい。

```rust
if self.candidates.is_empty() {
    if held_slash {
        raw_romaji.insert(0, '/');
    }
    self.committed_output = Some(raw_romaji);
    ...
```

`insert(0, '/')` を `if` の外に出して、両方の枝で共通にする形が最も簡潔である。

## Info

### IN-01: `is_romaji_char` のドキュメントが `/` の扱いと食い違っている

**File:** `libsekka/src/capi.rs:60-70`（`is_romaji_char` の doc）、`:266-270` 付近（`dispatch_input` の doc）
**Issue:** `is_romaji_char` の doc は「`is_romaji_char` でない印字可能キーはすべて D-158 で確定文字列に連結される」と読める書き方のままである。実際には `/` はバッファが空でないとき D-220 の保留になる。D-219 の「`/` は `is_romaji_char` に入れない」という理由も、そこには書かれていない。`dispatch_input` の先頭の説明は D-220 を足してあるが、`is_printable_ascii` と D-158 のコメント（`:343-348`）は `/` の例外を書いていない。
**Fix:** `is_romaji_char` の doc に「`/` は含めない。バッファが空でないときは `dispatch_input` の D-220 が先に処理する」と一文足す。D-158 のコメントにも「ただし `/` は D-220 が先」と書く。

### IN-02: `convert_and_stage` の doc が新しい分岐を説明していない

**File:** `libsekka/src/context.rs:1201-1210` 付近（`convert_and_stage` の doc）、`process_key` の doc（`:380-390`）
**Issue:** `convert_and_stage` の doc は「Ctrl-J with a non-empty romaji buffer」とだけ書いている。バッファが `/` 1文字のときは何もせずに true を返す（D-221a）、先頭の `/` は外して `raw_romaji` にだけ戻す（D-221/D-222）、という挙動は本文のコメントにだけある。`process_key` の Ctrl-J の箇条書きにも「保留の `/` だけのときは consume して何もしない」が無い。公開 API のドキュメントとしては、呼び出し側が戻り値 true の意味を読み違える。
**Fix:** 両方の doc に、D-221/D-221a の2行を足す。

### IN-03: テストに入っていない経路がある

**File:** `libsekka/tests/slash_separator.rs`、`e2e/test_slash_separator.py`
**Issue:** 次の経路はどのテストにも出てこない。
- 登録中の Ctrl-J（`sekka_context_trigger` の登録中の枝）で、保留の `/` があるとき（`TCP/` Ctrl-J、`/` だけで Ctrl-J）。
- `TCP/` のように保留の `/` だけが残った状態で Enter したとき（`finish_registration` で語が「TCP/」になる）。D-227 の例は `/IP` が残る場合しか固定していない。
- 登録中の BackSpace で、保留の `/` を消すとき。
- WR-02 の「候補が空」の枝。
- D-225 の E2E は FocusOut の後に変換結果がリセットされていること自体を確かめていない（FocusOut で commit が出ないことしか見ていない）。変換結果が残っていても通る。

D-228 は「D-220〜D-227 の各行を固定する」と言っている。上の経路は D-227 の「同じ規則」の範囲にあるのに、固定されていない。
**Fix:** Rust 側に `TCP/` Enter と `TCP/` BS のケースを足す。E2E の FocusOut の後に、空白が未消費（`handled is False`）になることを、変換後の状態でも確かめる。

### IN-04: 緩い assert が回帰を見逃す

**File:** `e2e/test_slash_separator.py:198`、`:166-170`（`_preedit_は空`）、`libsekka/tests/slash_separator.rs:290-311`
**Issue:**
- `test_後ろが空の保留へのCtrlJ…` は `preedit is None or preedit == [("/", 0)]` を許している。信号が出ない場合を許容するための条件だが、preedit が出ないバグと「何も変わらない」が区別できない。
- `_preedit_は空` は、信号が無いか空文字なら真になる。保留になっていないことの確認に使われているが、`UpdateFormattedPreedit` が出ない故障でも通る。
- Rust の `ctrl_j_drops_only_the_slash_right_before_the_converted_part` は、`c` だけの別セッションと preedit を比べるだけで、期待値の文字列を持たない。辞書に `c` の項目が無いので、`c` と何も変換されない状態の区別もつかない。

いずれも現状の実装では通るが、将来の変更を検出する力が弱い。
**Fix:** 期待値が決まる箇所は定数で比べる（Rust では `assert_eq!(s.preedit(), "c")` のように）。E2E の「信号なし」を許す箇所は、直前の状態をテスト内で保持して「前と同じ」を確かめる形にする。

---

_Reviewed: 2026-10-11_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
