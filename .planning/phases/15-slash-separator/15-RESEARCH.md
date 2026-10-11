# Phase 15: スラッシュ区切り - Research

**Researched:** 2026-10-11
**Domain:** Rust 製の入力状態機械（`libsekka/src/capi.rs` の `dispatch_input` と `libsekka/src/context.rs` の `SekkaContext`）に、`/`（keysym 0x2F）の新しい分岐と Ctrl-J での先頭 `/` の除去を足す小さな状態機械の変更。C++（`fcitx5-sekka`）は変えない。
**Confidence:** HIGH（現行ツリーの該当箇所はこのセッションで読んだ。変更後の挙動は、リポジトリ外の scratch に候補の変更（`capi.rs` 11 行・`context.rs` 約 40 行）を当てて実測した: `cargo test` 全件、`cargo fmt --check`、`cargo clippy --all-targets -- -D warnings`、C ABI 経由の D-224 全行と D-221a/D-222/D-222a/D-225/D-226/D-227、さらにリポジトリ全体の scratch コピーで `build_command` → 隔離 fcitx5 の E2E 13 本 → 3 層ゲート全通過。負例として変更前の `.so` で同じ E2E が 10/13 赤になることも実測した）

<user_constraints>
## User Constraints (from CONTEXT.md)

> `.planning/phases/15-slash-separator/15-CONTEXT.md` の Decisions / Claude's Discretion / Deferred Ideas を逐語コピー。

### Locked Decisions

ROADMAP の Cross-cutting constraints と「共有ファイルと covered_files の境界（v1.5 全体）」はそのまま有効で、ここでは繰り返さない。要点は次の3つ。

- `context.rs`・`capi.rs` は変えるが covered_files に入れない
- `conversion.rs`・`romaji.rs`・`kana_romaji.rs` は変えない
- E2E は新規 `e2e/test_slash_separator.py` に置き、`e2e/conftest.py` は触らない

議論は打鍵列の表で行い、全論点でユーザーが推奨案を選んだ（2026-10-11）。

#### 保留の表し方（設計の土台）
- **D-219（保留した `/` はローマ字バッファ先頭の `/`）:** 保留状態を、ローマ字バッファの先頭に置いた `/` として表す。preedit は `/nihongo` のようにそのまま見える（SLASH-01）。
  - こう表すと、次の挙動が既存の規則からそのまま出てくる。例外は D-221 の Ctrl-J だけになる。
    - SLASH-02: 空白・Enter・Esc・記号は既存の D-03／D-158／D-162 の経路で `/…` を文字として出す
    - D-222: BackSpace の戻し先（`raw_romaji`）に `/` が含まれる
    - D-225: フォーカス喪失・IM 切替では、ローマ字と同じ扱いになる
    - D-227: 単語登録の中でも同じ規則で動く
  - ユーザーが承認したのは、この表し方から出てくる挙動（D-220〜D-227）である。表し方そのものは planner が変えてよい。ただし、D-220〜D-227 の観測できる挙動はすべて保つこと。
  - `/`（keysym 0x2F）は `is_romaji_char` に入れない。かなへの変換規則（`romaji.rs`）に `/` は現れない。

#### `/` キーの分岐（SLASH-01・03・04）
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

#### Ctrl-J（SLASH-01・論点②）
- **D-221（先頭の `/` を1つ外して変換する）:** Input 状態でバッファの先頭が `/` のとき、Ctrl-J は `/` を外した残りを変換する。
  - `LastCommit.raw_romaji` には `/` を含めて残す（D-222 の戻し先にするため）。
  - 候補の生成・読み（`LastCommit.reading`、単語登録の読み）・学習には、`/` を外した残りだけを使う。
- **D-221a（後ろが空の保留への Ctrl-J は何もしない＝案P）:** バッファが `/` 1文字のときの Ctrl-J は、キーを消費して何も変えない（`/` は保留のまま）。
  - 本家と同じ挙動。本家は `/` が `sekka-skip-chars` に無いので変換範囲が0文字になり、何も起きない（`sekka.el:122`・`:889-890`）。
  - 退けた案:
    - 案Q（`/` を捨てる）: `/` が黙って消えるので SLASH-05 に反する
    - 案R（`/` を文字として確定する）: Ctrl-J が「区切りを捨てる」と「区切りを確定する」の両方の意味を持ってしまう

#### BackSpace（SLASH-05・論点①）
- **D-222（保留から変換した後の BS は `/` ごと戻す＝案1）:** D-160 の戻しは `raw_romaji`（`/` を含む）に戻して末尾を1字削る。
  - 例: `Linux/nihongi` Ctrl-J BS → preedit `/nihong`
  - 続けて `o` Ctrl-J → 「Linux日本語」（17打。案2でも打鍵数は同じ）
  - 退けた案2（`/` は戻さない）は、変換をやめて空白を打つと「Linuxnihong 」となり、`/` が黙って消える。
  - D-161 で再選択中から戻すときも同じ。
- **D-222a（保留の `/` だけが残るときの BS）:** `/` を消して preedit を空にし、キーは消費する。次の BS は従来どおりアプリへ届く（例: `Linux/` BS BS → アプリ「Linu」）。
  - 退けた案（`Linux` を preedit に戻す）は、確定済みの文字をアプリから取り返す必要がある。これは Phase 01.1 で撤回した旧 D-08 と同じ形なので採らない。
  - 保留の後にローマ字があるときの BS は、普通に末尾を削る（`/nih` → `/ni`）。

#### フォーカス喪失・IM 切替・Ctrl-R（SLASH-05・論点④）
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

#### テスト（TEST-07）
- **D-228:** D-220〜D-227 と D-224 の表の各行を、libsekka の単体テストと隔離 fcitx5 の E2E で固定する。
  - libsekka 側は、公開 API（`sekka_context_process_key_event` など C ABI、または `SekkaContext`）で書けるものを新規の `libsekka/tests/slash_separator.rs` に置くことを推奨する（ROADMAP の推奨。Phase 15 の covered_files に Phase 15 だけが変えるファイルを載せるため）。
  - E2E は新規の `e2e/test_slash_separator.py` に置く。
  - プランの終わりに3層ゲート（`cargo test` / `ctest` / `pytest`）が全て緑であること。

### Claude's Discretion
- D-219 の内部表現の細部（`romaji_buffer` 先頭の `/` か別のフラグか）。ただし D-220〜D-227 の挙動は不変であること
- `/` の分岐を `dispatch_input` のどこに置くか、ヘルパーの名前、`context.rs` と `capi.rs` の役割分担
- 単体テストを `libsekka/tests/` と `#[cfg(test)]` のどちらに置くか（推奨は前者）、プランの分け方

### Deferred Ideas (OUT OF SCOPE)
None — 議論はフェーズの範囲内に収まった。

Reviewed Todos (not folded): `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md`（Claude Code の入力欄で、確定直後に転送したキーの前の確定文字が失われる問題。`usr/bin` Enter も同じ経路に乗るが、既存の D-03 経路の問題で、このフェーズの範囲外）／ `2026-09-27-decide-learning-unit-for-retyped-misspelling.md`（学習の単位の話でスラッシュ区切りと無関係）／ `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md`（ツールの話で範囲外）
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SLASH-01 | `Linux` `/` `Nihongo` Ctrl-J で「Linux日本語」（14打）。`/` を押した時点で「Linux」が変換されずに確定し、preedit に `/` と後ろのローマ字が出る | `dispatch_input` の D-12 flush の直後に `/` の分岐を 1 つ足し、`SekkaContext` に `commit_and_hold_slash`（既存の `commit_raw_romaji` を呼んでバッファを `/` にする）を足す。Ctrl-J は `convert_and_stage` で先頭の `/` を 1 つ外してから既存の `build_candidate_list` に渡す。scratch で実測: `Linux` `/` → CommitString「Linux」・preedit `/`、`Nihongo` で preedit `/Nihongo`、Ctrl-J で preedit「日本語」、空白で「Linux日本語␣」。**注意: 小文字の `nihongo` は既存仕様でひらがな「にほんご」が第1候補になる（Pitfall 1）。テストは `Nihongo` で書く** |
| SLASH-02 | 保留した `/` の後を Ctrl-J 以外で確定すると `/` が文字として出る（`and/or`␣・`usr/bin`・`and/or/Z/c/` は 11 打） | **新しいコードは要らない。** 保留の `/` はバッファ先頭の文字なので、既存の D-158（空白・記号）・D-03/D-162（Enter・Esc）が `commit_raw_romaji` で `/…` をそのまま出す。実測: `and/or␣`→「and」「/or␣」、`usr/bin` Enter→「usr」「/bin」＋ForwardKey、`and/or/Z/c/` は 11 打で「and」「/or」「/Z」「/c」＋preedit `/` |
| SLASH-03 | 保留中・後ろが空のときの `/` は、保留の `/` を文字として確定して新しい `/` を保留する（`Z` `//` `nihongo` Ctrl-J、`https:` `//`） | D-220 の分岐が「バッファが `/` 1文字」でも同じに効く（`commit_raw_romaji` が `/` を出し、バッファを `/` に戻す）。実測: `Z//Nihongo` Ctrl-J→「Z」「/」＋preedit「日本語」、`https://example.com␣`（20 打）→「https:」「/」「/example.com␣」 |
| SLASH-04 | バッファが空の `/` は従来どおり（行頭、`nihongo` Ctrl-J `/`→「日本語/」） | 新しい分岐はバッファが空なら false を返して D-158 に落ちる。変更前の挙動と同じ（変更前の `.so` でもこの E2E は緑＝回帰ピン）。実測: 行頭 `//` は両方 未消費（handled=False）で CommitString も ForwardKey も出ない、変換直後の `/` は「日本語/」で保留にならない |
| SLASH-05 | 保留中／保留から変換した後の BackSpace・Ctrl-R・フォーカス喪失で、`/` が二重に出たり黙って消えたりしない | BackSpace は `raw_romaji` に `/` を残すだけで D-160/D-161 がそのまま成り立つ（`backspace` は無変更）。Ctrl-R の読みは `build_candidate_list` が `/` を外したバッファから作る。フォーカス喪失・IM 切替は `reset`／`finalize_for_reset` が無変更で D-225 の表どおり。全部 scratch で実測（下の「CONFIRMED 表」） |
| TEST-07 | SLASH-01〜05 が libsekka の単体テストと隔離 fcitx5 の E2E で固定され、3 層ゲートが全通過する | `libsekka/tests/slash_separator.rs`（C ABI 経由の統合テスト）と `e2e/test_slash_separator.py`（`sekka_session_factory` ＋ ファイル内の辞書フィクスチャ）。scratch で E2E 13 本が緑、3 層ゲート全通過（cargo: lib 441・bin 21・統合 3＋新規、ctest 76/76、pytest 209 passed＋1 xfailed） |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- `./CLAUDE.md` は自動生成の雛形で、実質の指示は「標準の慣習に従う」だけ（`Active Technologies` は空、`Commands` も空）`[VERIFIED: ./CLAUDE.md を読んだ]`。この phase に効く制約は無い。
- `.claude/skills/`・`.agents/skills/` は無い（Phase 14 の調査と同じ。このセッションでは再確認していないが、指示の「あれば読む」に該当するファイルが `git status` に出ていない）。
- プロジェクトのメモリ（`MEMORY.md`）から、このフェーズの計画に効くもの:
  - 計画文書は日本語（識別子・パス・コマンドはそのまま）。
  - 操作モデルは打鍵数の表で詰める（D-224 がそれ。打鍵数を変える変更は locked 決定に反する）。
  - モードレス優先: 設定項目・トグルは足さない。
  - 前提の出どころを示す: 数値・機構が「我々の決定」か「crate 既定値」か「本家」かを明示する。この文書では本家との比較は判断材料として扱う（v1.2 以降は準拠ではない）。
  - `git show --numstat` を `awk 'NF==3'` で絞る verify は、git の user.name が 1 語のため必ず落ちる。numstat を使う verify を書くなら `git show --numstat --format=` か `git diff --numstat` を使い、列数で絞らない。
  - `record-session` / `begin-phase` / `advance-plan` が実行中フェーズを `completed_phases+1` にする。executor プロンプトで 0 のままであることの確認を指示する。
  - VERIFICATION の `covered_files` に共有文書を入れると milestone close が必ず override になる。ROADMAP の境界（下記）を守る。
  - verify コマンドは過去のフェーズに倣い `cd "$(git rev-parse --show-toplevel)" && …` で始める（`verify-paths` プローブが全件 warning を出すのは既知で、絶対パス化は退行）。
  - E2E 安全: 実デスクトップの fcitx5 に触れない。`dbus-run-session` を使わない。fcitx5 を自分で起動しない。既存の `e2e/` の fixture が隔離環境を作る。

## Summary

Phase 15 の実装は小さい。`dispatch_input`（capi.rs:291-374）の D-12 の単一 flush 点（:320）の**直後**に「`!ctrl && !other && keysym == 0x2F` かつ `ctx.commit_and_hold_slash()` が true なら 1 を返す」分岐を 1 つ足し、`SekkaContext` に `commit_and_hold_slash`（`commit_raw_romaji` を呼んでバッファを `/` 1 文字にする）を足す。Ctrl-J 側は `convert_and_stage`（context.rs:1183-1234）の先頭で、バッファが `/` だけなら consume して何も変えず（D-221a）、先頭が `/` ならそれを 1 つ外して既存の `build_candidate_list` に渡し、`LastCommit.raw_romaji` にだけ `/` を戻す（D-221/D-222）。`backspace`・`finish_registration`・`reset`・`finalize_for_reset`・C++ 側は**無変更**で D-222・D-225・D-226・D-227 が成り立つ。これをリポジトリ外の scratch コピーに当て、`cargo test`（既存 441 件に退行なし）、`cargo fmt --check`（src に差分なし）、`cargo clippy --all-targets -- -D warnings`（警告 0）、C ABI 駆動の統合テストでの D-224 全行、`build_command` ＋ 隔離 fcitx5 の E2E 13 本、3 層ゲート全通過を実測した。変更前の `.so` に同じ E2E を当てると 13 本中 10 本が赤になる（残る 3 本は SLASH-04・D-225・D-226/D-227 の回帰ピン）。

計画に効く落とし穴が 1 つある。**ROADMAP の SC1 と REQUIREMENTS の SLASH-01/04、D-224 の表は小文字の `nihongo` を「日本語」に変換すると書いているが、現行の既存仕様では全小文字の入力はひらがなが第1候補で、Ctrl-J は「にほんご」を出す**（`context.rs:1983-1995` の既存テスト `all_lowercase_input_stages_hiragana_as_the_first_candidate`、`e2e/test_uppercase_patterns.py:31`）。実測でも `Linux` `/` `nihongo` Ctrl-J は preedit「にほんご」だった。「日本語」にするには `Nihongo`（先頭大文字。打鍵数は同じ。Shift は数えない）と打つ。これは Phase 15 の変更ではなく v1.0 からの仕様なので、テストは `Nihongo` で書き、VERIFICATION に注記する（Open Questions 1）。

もう 1 つ、E2E のフォーカス喪失テストは `ClientUnfocusCommit`（1<<5）の capability を追加で立てる必要がある。立てないと fcitx5 コアが Sekka の `reset()` より前に client preedit（`/nih`）をサーバー側で commit してしまい、実 Wayland では起きない挙動を再現してしまう（`e2e/test_word_registration.py:32-43` の前例）。

**Primary recommendation:** 2 プラン（または 1 プラン 3 タスク）で進める。(A) `context.rs` ＋ `capi.rs` の変更を、`libsekka/tests/slash_separator.rs`（C ABI 駆動、辞書は `write_dict` ＋ `sekka_file_dict_new`）を先に書いて赤→緑で入れる。(B) `e2e/test_slash_separator.py`（`sekka_session_factory` ＋ ファイル内の辞書フィクスチャ）を足し、`build_command` → 3 層ゲートを緑にする。`romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`sekka.cpp`・`sekka.h`・`e2e/conftest.py`・README は触らない。

## Architectural Responsibility Map

この phase はブラウザ／サーバー階層を持たない。層は「ライブラリ内の責務」で分ける。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| `/` キーを「保留」「D-158」「そのまま」のどれにするかの判定 | `libsekka/src/capi.rs`（`dispatch_input`） | — | キー列→動作の表（D-03/D-158/D-185）が全部ここにある。`/` は keysym の判定なので、keysym を知る capi.rs が持つ |
| バッファの確定＋`/` の保留、Ctrl-J での先頭 `/` の除去、`raw_romaji` への `/` の保持 | `libsekka/src/context.rs`（`SekkaContext`） | — | `romaji_buffer`・`last_commit`・`LastCommit` の不変条件を持つのはここ。capi.rs は状態に直接触らない |
| preedit への `/` の表示 | `libsekka/src/context.rs`（`preedit = romaji_buffer.clone()`） | C++ `updatePreedit()` | preedit はバッファの文字列そのもので、かな変換を通さない（context.rs:420, 532, 540）。C++ は文字列を表示するだけ |
| フォーカス喪失・IM 切替の扱い | `fcitx5-sekka/src/sekka.cpp`（`SekkaState::reset`） | `libsekka`（`reset`／`finalize_for_reset`） | D-14/D-15 は C++ の分岐が決め、libsekka のメソッドは無変更。**変更しない** |
| 単語登録の読みと語の組み立て | `libsekka/src/context.rs`（`begin_registration`／`finish_registration`） | — | 読みは `LastCommit.reading`（`/` を外したバッファから作る）、語は内側の `commit_raw_romaji` の出力。**変更しない** |
| 公開 API を通した振る舞いの固定 | `libsekka/tests/slash_separator.rs`（C ABI 駆動） | `e2e/test_slash_separator.py`（隔離 fcitx5） | C ABI は `pub` なので外から駆動できる。covered_files にこのフェーズ固有のファイルを載せる（ROADMAP 推奨） |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust（`libsekka` 自身の `capi` / `context` モジュール） | cargo 1.96.0-nightly `[VERIFIED: Phase 14 の調査で cargo --version を確認。toolchain はその後変わっていない（flake.nix 固定）が、このセッションでは再実行していない]` | `/` の分岐・Ctrl-J の除去・テスト | 既存コードの変更だけで、新しい依存は無い |
| `tempfile` | `3`（`libsekka/Cargo.toml` の `[dev-dependencies]`）`[VERIFIED: libsekka/Cargo.toml: tempfile = "3"]` | 統合テストで辞書ファイルを書く一時ディレクトリ | 既に dev-dependency（Phase 14 の `libsekka/tests/romaji_debt.rs` が使用） |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `sekka::capi::*`（`sekka_context_new`・`sekka_context_process_key_event`・`sekka_context_trigger`・`sekka_context_poll_output`・`sekka_context_take_forward_key`・`sekka_context_get_preedit`・`sekka_context_reset`・`sekka_context_finalize_for_reset`・`sekka_context_is_registering`・`sekka_context_get_registration_reading`・`sekka_file_dict_new`・`sekka_context_set_dictionaries`） | 同ツリー（`pub mod capi;`、lib.rs） | C++ 側（fcitx5-sekka）が打鍵ごとにやることをそのまま再現する | libsekka 側の統合テスト。`dispatch_input` の分岐は C ABI を通さないと届かない（`route_key`・`dispatch_input` は private） |
| `sekka::dictionary::dict_format::write_dict` ＋ `sekka_file_dict_new` | 同ツリー | 本番と同じ形式の小さな辞書を作る | 「日本語」「英語」を引くテスト。Phase 14 の `candidates_for` と同じ書き方 |
| `jeepney`・`pytest`・`e2e/dbus_helpers.py`・`e2e/conftest.py` の `sekka_session_factory`・`sekka_dict_tool`・`convert_skk_dictionary` | 既存 | 隔離 fcitx5 の E2E | `e2e/test_slash_separator.py`。**conftest は触らず、辞書フィクスチャはテストファイル内に置く**（`e2e/test_word_registration.py:55-61` の `registration_dict_db` が前例） |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `capi.rs` の `dispatch_input` に `/` 分岐を足す | `SekkaContext::process_key` の中で `/` を特別扱いする | `process_key(ch, false)` は `is_romaji_char` の判定を知らない（capi が事前に判定する）。`/` が D-158 に落ちるか否かは keysym の判定で、その表は capi.rs にある。context.rs に keysym の知識を持ち込まない |
| D-219 どおりバッファ先頭の `/`（採用） | 別フラグ `held_slash: bool` | フラグにすると `backspace`・`get_preedit`・`registration_word`・`commit_raw_romaji` の 4 か所に分岐が要り、D-222（BS）・D-227（登録）が「無変更で成り立つ」性質を失う。バッファ先頭の `/` ならこれらが全部無変更 |
| libsekka の統合テストを C ABI で書く | `context.rs` の `#[cfg(test)]` に `SekkaContext` で書く | `dispatch_input` の分岐（capi.rs）は `SekkaContext` 単体では通らない。C ABI なら capi と context の両方を通せ、covered_files にも載せられる（ROADMAP 推奨） |
| E2E の辞書をファイル内フィクスチャにする | 既存の `mini_dict_db` を使う | `mini-dict.skk` に「えいご→英語」は無い（`libsekka/tests/fixtures/mini-dict.skk` は にほんご／かんj／おこなu／.／,／#ねん の 6 件）。`日本語/英語` の行を E2E で固定するには辞書がもう 1 語要る。既存の `mini-dict.skk` は他のテストが使うので変えない |

**Installation:** 追加なし。

**Version verification:** 新しい外部パッケージは無い。

## Package Legitimacy Audit

この phase は外部パッケージを新たに入れない（`tempfile = "3"` は既存の dev-dependency）。`package-legitimacy` の対象は無い。

**Packages removed due to [SLOP] verdict:** なし
**Packages flagged as suspicious [SUS]:** なし

## Architecture Patterns

### System Architecture Diagram

```
打鍵 (keysym, modifiers)
   │  C++ SekkaState::keyEvent  [sekka.cpp:74]
   │    ・修飾キー単独は libsekka へ渡さない [:88]
   │    ・Ctrl-J(TriggerKey) は sekka_context_trigger [:148-149]
   │    ・`/` は何も特別扱いされず sekka_context_process_key_event へ [:151-152]
   ▼
sekka_context_process_key_event [capi.rs:684]
   ├─ 登録中? ─ yes ─► handle_registration_key [:492] ─► route_key(内側の step) ─► (下と同じ)
   ▼ no
route_key [:386]
   ├─ Selecting かつ handle_selecting_key が false(`/` は D-09 の表に無い) ─► confirm() ─► dispatch_input
   ▼
dispatch_input [:291-374]
   1. Ctrl-R && 変換結果あり ─► begin_registration           [:301-304]
   2. BackSpace ─► ctx.backspace()   (flush より前, D-160)    [:312-314]
   3. flushed = ctx.flush_last_commit()   (D-12 単一 flush)    [:320]
   4. ★新規: `/`(0x2F) && !ctrl && !other && ctx.commit_and_hold_slash()  ─► return 1
        ・バッファ非空: commit_raw_romaji で左を確定 → バッファ="/" → preedit="/"
        ・バッファ空 : false → 下へ落ちる(SLASH-04)
   5. is_romaji_char ─► process_key で バッファに積む(`/` の後ろのローマ字もここ)   [:322-325]
   6. 印字可能 ASCII ─► commit_with_trailing_char (D-158: 空白・記号・`/`(バッファ空))   [:333-339]
   7. Alt+印字可能 ─► commit_alt_passthrough_char (D-185)       [:350-353]
   8. それ以外(Enter/Esc/Ctrl+…) ─► commit_raw_romaji + 転送 (D-03/D-162)  [:363-372]

Ctrl-J(trigger) [capi.rs:1474] ─► SekkaContext::process_key('\0', true) [context.rs:393]
   Input かつバッファ非空 ─► convert_and_stage [context.rs:1183]
        ★新規: バッファ=="/"        ─► true を返して何も変えない (D-221a)
        ★新規: 先頭が "/"          ─► 1文字だけ外して build_candidate_list へ (D-221)
        build_candidate_list は 外したバッファ だけを見る → 候補・reading・学習に "/" は入らない
        ★新規: LastCommit.raw_romaji は "/" を先頭に戻して保存 (D-222)

BackSpace(確定表示/再選択) ─► backspace() [context.rs:515]: raw_romaji("/Nihongi") を戻して末尾1字削る → "/Nihong"  (無変更)
```

### Recommended Project Structure
```
libsekka/
├── src/
│   ├── capi.rs      # dispatch_input に D-220 の分岐を 1 つ(11行)、doc コメントの更新
│   └── context.rs   # commit_and_hold_slash を足し、convert_and_stage に D-221/D-221a を足す
└── tests/
    └── slash_separator.rs   # 新規。C ABI 駆動の統合テスト(covered_files に入れる)
e2e/
└── test_slash_separator.py  # 新規。conftest.py は触らない(covered_files に入れる)
```
`romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`sekka.cpp`・`sekka.h`・`e2e/conftest.py`・README は触らない。

### Pattern 1: D-220 の分岐は D-12 の flush の「後」、`is_romaji_char` の「前」に置く
**What:** 次の実測済みの差分（scratch で `cargo test` 全件・`cargo fmt --check`・`cargo clippy --all-targets -- -D warnings` を通した）。
**When to use:** `capi.rs` の変更。
**Example:**
```rust
// Source: scratch 実測済みの差分。capi.rs:320 の `let flushed = ctx.flush_last_commit();` の直後。
    // D-220 (Phase 15): `/` with something in the romaji buffer commits the buffer
    // as it is (the left side is not converted) and holds the `/` at the head of
    // the buffer. With an empty buffer it is not handled here and falls through to
    // D-158 below, as before (SLASH-04). Placed after the flush so the invariant
    // "a true `flushed` means the romaji buffer is empty" decides the order: the
    // buffer is non-empty only when nothing was flushed.
    if !ctrl && !other && keysym == 0x2F && ctx.commit_and_hold_slash() {
        debug_assert!(!flushed);
        return 1;
    }
```
**なぜ flush の後か:** `last_commit` が Some ならバッファは空（不変条件）なので、`commit_and_hold_slash` が true を返す（バッファ非空）のは flush が何も出さなかったときだけ。flush の前に置いても結果は同じだが、「キーイベントごとに flush は 1 回、dispatch_input の 1 か所」という D-12 の読み方（capi.rs:316-320 のコメント）を崩さないために後ろに置く。`!other`（Alt/Super なし）なので Alt+`/` は従来どおり D-185（`commit_alt_passthrough_char`）に落ちる（実測: `Linux/nih` の後の Alt+`/` →「/nih/」）。Ctrl+`/` は `!ctrl` で除外され D-03/D-162。

```rust
// Source: scratch 実測済み。context.rs の commit_raw_romaji(:433-447) の直後に置く。
    /// Commits the romaji buffer as it is and holds a `/` at the head of the buffer
    /// (D-219/D-220, Phase 15)
    pub fn commit_and_hold_slash(&mut self) -> bool {
        if self.state != ConversionState::Input || self.romaji_buffer.is_empty() {
            return false;
        }
        debug_assert!(
            self.last_commit.is_none(),
            "the romaji buffer is empty in the commit display state (revised D-08)"
        );
        self.commit_raw_romaji();
        self.romaji_buffer.push('/');
        self.preedit = self.romaji_buffer.clone();
        true
    }
```

### Pattern 2: Ctrl-J は `convert_and_stage` の先頭で `/` を 1 つだけ外し、`raw_romaji` にだけ戻す
**What:** 実測済みの差分（context.rs:1183 の `convert_and_stage`）。
**Example:**
```rust
// Source: scratch 実測済み。`if self.romaji_buffer.is_empty() { return false; }` の直後に足す。
        // D-221a: a held `/` with nothing after it has nothing to convert. The key is
        // consumed and nothing changes (the `/` stays held).
        if self.romaji_buffer == "/" {
            return true;
        }
        // D-221: drop exactly one held `/` from the head; the rest is what gets
        // converted. The `/` is put back into `raw_romaji` below so BackSpace (D-222)
        // restores it.
        let held_slash = self.romaji_buffer.starts_with('/');
        if held_slash {
            self.romaji_buffer.remove(0);
        }
        // …(既存: state = Converting, build_candidate_list, …)

        let mut raw_romaji = std::mem::take(&mut self.romaji_buffer);   // `let` → `let mut`
        // …(既存: candidates.is_empty() の枝は raw_romaji(= "/" なし) をそのまま committed_output にする)
        // else 枝の LastCommit 作成の直前:
            if held_slash {
                raw_romaji.insert(0, '/');
            }
```
**ポイント:**
- `build_candidate_list`（context.rs:1274-1314）はすべて `self.romaji_buffer` を読む。外した後のバッファを渡せば `classify_input_shape`・`analyze_input`・`split_okuri`・`romaji_to_kana`・`alphabet_*_candidate`・`build_number_*`・`build_symbol_candidates` は無変更で、`reading`（`LastCommit.reading`）・候補・`learn_pair` に `/` が入らない（実測: `/Foo` の候補は「ふぉお／フォオ／Ｆｏｏ／Foo」）。
- 外すのは**ちょうど 1 文字**。`a/b/c` Ctrl-J は `c` だけを変換し、`a/b` は確定済みのまま（D-224 の 6 行目と、本家 `sekka.el:894-897` の「直前の `/` を 1 つ消す」と同じ）。
- 候補が空の防御枝（`D-05` が普通は防ぐ）は `raw_romaji`（`/` なし）をそのまま出す。D-221 は「`/` を捨てる」なので、この枝でも `/` は出ない（Open Questions 2）。

### Pattern 3: libsekka の統合テストは C ABI で C++ 側の振る舞いを再現する
**What:** `fcitx5-sekka` の `keyEvent` が打鍵ごとにやること（`process_key_event` → consumed なら `poll_output` を空になるまで取り → `take_forward_key`）を再現し、アプリが受け取る文字列を `String` で積む。未消費のキーはアプリへ素通しになるので、そのキー自身（印字可能 ASCII なら文字、BackSpace なら末尾 1 字削除）を足す。
**Example（scratch で動いた骨格。`libsekka/tests/slash_separator.rs` の土台にしてよい）:**
```rust
// Source: scratch で cargo test / clippy --all-targets -D warnings 緑
use std::collections::BTreeMap;
use std::ffi::{CStr, CString};
use sekka::capi::*;
use sekka::dictionary::dict_format;
use sekka::dictionary::DictEntry;

struct Session {
    ctx: *mut SekkaContextFfi,
    dict: *mut SekkaDictionaryFfi,
    _dir: tempfile::TempDir,   // フィールドは Drop::drop の後に落ちる → dict を free した後に消える
    app: String,               // アプリが受け取った文字列
}
// new(): write_dict で一時ファイルに辞書を書き、sekka_file_dict_new → sekka_context_set_dictionaries
// key(keysym) / ctrl(keysym) / cj() / typ("…") / preedit() / reset(commit: bool)
//   after(): consumed なら poll_output を空になるまで app に足し、take_forward_key が 1 なら "<Enter>" 等の印を足す。
//            未消費なら素通し(印字可能 ASCII → そのまま足す、BackSpace → app.pop())。
// reset(true)  = sekka_context_finalize_for_reset → poll_output → sekka_context_reset   (D-15)
// reset(false) = sekka_context_reset だけ                                            (D-14)
// impl Drop: sekka_context_free → sekka_free_dictionary
```
`ctx` を先に free してから `dict` を free する（ctx は `Arc` で辞書を共有しているので逆でも安全だが、意図が読みやすい）。`#![allow(clippy::missing_safety_doc)]` は不要（`unsafe` ブロックの中で呼ぶだけで、`pub unsafe fn` を自分では定義しない）。scratch で `allow` を外して `cargo clippy --all-targets -- -D warnings` を通し、警告 0 を実測した。

### Pattern 4: E2E は `sekka_session_factory` ＋ ファイル内の辞書フィクスチャ
**What:** `e2e/test_word_registration.py:47-61` の `registration_dict_db` と同じ形。`sekka_dict_tool`・`convert_skk_dictionary` は conftest からの import（`from conftest import convert_skk_dictionary`、`:20` の前例）。
**Example:**
```python
# Source: scratch で 13 本緑(隔離 fcitx5、23 秒)
_DICT_SKK = """;; Phase 15 の E2E 専用。
にほんご /日本語/
えいご /英語/
"""

@pytest.fixture(scope="module")
def slash_dict_db(sekka_dict_tool, tmp_path_factory):
    out_dir = tmp_path_factory.mktemp("slash-dict")
    src = out_dir / "slash-dict.skk"
    src.write_text(_DICT_SKK, encoding="utf-8")
    return convert_skk_dictionary(sekka_dict_tool, src, out_dir / "slash-dict.db")

KEY_SLASH = 0x2F   # dbus_helpers.KEYSYM に `/` は無いが send_text は KEYSYM.get(ch, ord(ch)) で引くので `/` も打てる
```
観測点は `drain_all` の `CommitString`（commit の列）、`UpdateFormattedPreedit` の最後の `body[0]`（`[("/Nihongo", 0)]`）、`ForwardKey` の有無、`process_key` の戻り値（handled）。

### Anti-Patterns to Avoid
- **`/` を `is_romaji_char` に入れる:** `is_romaji_char` は「バッファに積む文字」の表で、積むと `Linux/` が最初の `/` でバッファに入り、D-220 の「左を変換せず確定」が起きない。D-219 が明示的に禁じている。
- **`/` の分岐を `flush_last_commit` の前に置く:** 結果は同じだが、BackSpace を flush の前に置く D-160 の理由（flush が `last_commit` を消す）と混同される。flush の後に置く。
- **`held_slash` をフラグで持つ:** `backspace`・`get_preedit`・`registration_word`・`commit_raw_romaji` の 4 か所に分岐が要り、D-222・D-227 が「無変更で成り立つ」性質を失う（Standard Stack の Alternatives）。
- **`build_candidate_list` に `/` 付きのバッファを渡す:** `classify_input_shape("/Nihongo")` は `Symbol` になり（`/` は規則表で変換できない）、記号の候補列が出る。必ず外してから渡す。
- **`raw_romaji` から `/` を落とす:** D-222（BS で `/` ごと戻す）が壊れる。変更前の `.so` ではなく、`raw_romaji.insert(0, '/')` を忘れたときに `Linux/Nihongi` Ctrl-J BS が「Nihong」になって赤くなる（テストで拾える）。
- **未消費の `/` を E2E で `handled=True` と期待する:** バッファが空の `/`（SLASH-04）は consumed=0 で、アプリへ素通しになる。ProcessKeyEvent は False を返す。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 左側（`/` の手前）の確定 | `/` 専用の確定コード | `SekkaContext::commit_raw_romaji`（context.rs:433-447） | すでに「バッファをそのまま出して preedit を消す」を持ち、D-12 の flush 戻り値の契約も守っている |
| 保留した `/` の表示 | 別の preedit 組み立て | バッファ先頭の `/`（`preedit = romaji_buffer.clone()`） | preedit は生のバッファで、かな変換を通さない（context.rs:420, 532, 540）。表示コードの変更が要らない |
| BackSpace で `/` を戻す | `/` 専用の復元処理 | `LastCommit.raw_romaji` に `/` を含める（`backspace` は無変更、context.rs:529-534） | D-160/D-161 が `raw_romaji` を戻して末尾を 1 字削るだけの作りなので、`/` を含めれば成り立つ |
| 単語登録の読みから `/` を除く | 登録時に `/` を取る処理 | `convert_and_stage` で外したバッファから読みを作る（`build_candidate_list` 無変更） | 読みは `build_candidate_list` が返す `full_kana`。外したバッファなら `/` が入らない。仮に外さないと `romaji_to_kana("/Nihongo")`＝「/にほんご」になり、`is_registrable_reading`（context.rs:320-322、ASCII を含む読みを拒否）で**登録が黙って拒否される** |
| 単語登録中の `TCP/IP` | 登録用の `/` 処理 | 内側の `SekkaContext` に同じ `dispatch_input` を通す（`handle_registration_key` の 5 番、capi.rs:536-544） | 内側のコンテキストも同じ分岐で動く。Enter 時の `finish_registration` が `commit_raw_romaji` で残りの `/IP` を語に足す（context.rs:752-756） |
| E2E の隔離環境 | 自前の fcitx5 起動 | `sekka_session_factory`（conftest.py:1045） | 隔離 HOME・隔離 DBus・鮮度検査（`sekka_addon_fresh`）が入っている。自前で起動すると実デスクトップの fcitx5 に触れる危険がある |

**Key insight:** D-219（保留＝バッファ先頭の `/`）を採ると、変更は「`/` を押したときの 1 分岐」と「Ctrl-J のとき 1 文字外す」の 2 点に閉じる。SLASH-02・D-222・D-225・D-226・D-227 は新しいコードを要さず、既存の経路が正しく動くことを**テストで固定する**のが仕事になる。

## Runtime State Inventory

> 文字列の rename／migration ではないが、状態機械の変更なので 5 分類を明示する。

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — `/` を含む読みはユーザー辞書に入らない。単語登録の読みは `/` を外したバッファから作られ（D-221）、`/` や ASCII を含む読みは `is_registrable_reading`（context.rs:320-322）が拒否する。学習（`learn_pair`）も外したバッファから作った候補の読みを使う | なし（データ移行不要） |
| Live service config | None — 外部サービス・UI 設定にこの挙動は無い。設定項目・トグルは足さない（モードレス優先） | なし |
| OS-registered state | None | なし |
| Secrets/env vars | None | なし |
| Build artifacts / installed packages | `.sekka-prefix` の `libsekka.so`／`sekka.so` は `libsekka/src` の編集後に古くなる。E2E の `sekka_addon_fresh` がこれを弾く（e2e/conftest.py:620-658 が `libsekka/src` の `**/*.rs` と `fcitx5-sekka/src` の全ファイルの mtime を監視）。新規の `libsekka/tests/*.rs` は監視対象外 | ゲートは必ず `workflow.build_command` を先に走らせる |

## Common Pitfalls

### Pitfall 1: 小文字の `nihongo` はひらがな「にほんご」になる（ROADMAP／REQUIREMENTS／D-224 の表記とずれる）
**What goes wrong:** SC1 の `Linux` `/` `nihongo` Ctrl-J →「Linux日本語」をそのままテストにすると、期待値が「日本語」でも実際は preedit「にほんご」で赤くなる。SLASH-04 の `nihongo` Ctrl-J `/` →「日本語/」、D-224 の `Z//nihongo`・`nihongo Ctrl-J / eigo Ctrl-J` も同じ。
**Why it happens:** 全小文字の入力は `ConversionMode::HiraganaOnly`（conversion.rs 冒頭の enum、「All lowercase: "kanji" -> "かんじ" (committed as hiragana)」）で、第1候補がひらがなになる。context.rs:1983-1995 の既存テスト `all_lowercase_input_stages_hiragana_as_the_first_candidate`（`kanji` → preedit「かんじ」）と `e2e/test_uppercase_patterns.py:31` の `pytest.param("nihongo", "にほんご", "にほんご", id="全小文字_ひらがな")` がこの仕様を固定している。**Phase 15 の変更ではない**。
**実測:** C ABI 駆動で `Linux` `/` `nihongo` Ctrl-J → app「Linux」、preedit「にほんご」。`Nihongo` に替えると preedit「日本語」。
**How to avoid:** 日本語に変換する行は `Nihongo`（先頭大文字）で打つ。打鍵数は同じ（Shift は数えない）。ひらがなのまま確かめたい行（BS の `nihongi` など）は小文字でよい。VERIFICATION の本文に「ROADMAP の SC1／D-224 は `nihongo` と書くが、本リポジトリの仕様（全小文字はひらがな）では `Nihongo` と打つ」と書く（Open Questions 1）。
**Warning signs:** 期待値が「日本語」なのに preedit が「にほんご」。

### Pitfall 2: FocusOut の E2E は `ClientUnfocusCommit` を立てないと実機と違う結果になる
**What goes wrong:** `FocusOut` を送ると、fcitx5 コアが Sekka の `reset()` より前に client preedit（`/nih`）をサーバー側で commit してしまい、D-225 の「フォーカス喪失では何も確定しない」が E2E で赤くなる（実 Wayland では起きない）。
**How to avoid:** `SetCapability` に `CAPS_FOR_E2E | (1 << 5)` を渡す。`e2e/test_word_registration.py:32-43, 1094-1102` の前例どおり。`1 << 5` の定数は新規ファイルに自前で定義する（`test_word_registration.py` からの import は避ける）。実測: この bit を立てた E2E で `Linux/nih` FocusOut → CommitString なし・ForwardKey なし。

### Pitfall 3: IM 切替・明示リセットで保留の `/` と `/nih` は出ない（D-225 の仕様どおり）
**What goes wrong:** 「`/` が黙って消える」と取り違えてテストに「`/` が出る」を期待する。
**Why it happens:** `finalize_for_reset` → `finalize_staged` は `confirm()` ＋ `flush_last_commit()` で、**ローマ字バッファは出さない**（context.rs:844-852, 1127-1130）。今の `nih` と同じ扱い。D-225 の表がこれを locked にしている。
**How to avoid:** E2E／統合テストでは「`Linux/nih` ＋ Reset → アプリ『Linux』のみ」「`Linux/Nihongo` Ctrl-J ＋ Reset → 『日本語』が出る」を期待する（実測済み）。

### Pitfall 4: 変換結果の無い Ctrl-J の戻り値と D-221a
**What goes wrong:** バッファが `/` だけのときの Ctrl-J が false を返すと、C++ 側は未消費としてキーを fcitx5 に返し、アプリに Ctrl-J が届いてしまう。
**How to avoid:** `convert_and_stage` は D-221a で `true` を返す（キーを消費して何も変えない）。`process_key`（context.rs:400）は `Input if !self.romaji_buffer.is_empty() => self.convert_and_stage()` なので、その戻り値がそのまま `sekka_context_trigger` の 1／0 になる。E2E では handled=True・CommitString なし・ForwardKey なしを確認する（実測済み）。登録中の `sekka_context_trigger` は常に 1（capi.rs:1489-1493）。

### Pitfall 5: `a/b/c` Ctrl-J の「c」の変換結果は辞書の語ではなく記号の分岐に行く
**What goes wrong:** D-224 の 6 行目「a/b＋『c』の変換結果」をそのまま期待値にすると、`c` 単独は変換できない綴り（`is_strictly_convertible` が false）なので `Symbol` の分岐に入り、第1候補は全角の「ｃ」になる（実測: preedit「ｃ」）。
**How to avoid:** 期待値は「`a/b` が確定済み、直前の `/` は 1 つだけ消えて preedit は `c` 単独で Ctrl-J したときと同じ」とする。作りやすいのは、同じセッション内でなく別セッションで `c` Ctrl-J の preedit を測り、比較すること。あるいは最後の語を `Nihongo` に替えて `a/b/Nihongo`（「a/b」＋「日本語」）で固定し、`c` の行は「`/` が 1 つだけ消える」ことだけ確かめる。
（`c` 単独と同じ結果になることの確認は、`a/b/c` の preedit が「ｃ」だったという実測と、記号分岐の既存仕様から推定しただけで、別セッションの `c` Ctrl-J は測っていない。`[ASSUMED]` A1）

### Pitfall 6: 保留の `/` の後ろに積む文字は `is_romaji_char` のまま（`/` も数字も `.` も `-` も入る）
**What goes wrong:** 「`/` の後ろだけを変換するので、後ろに数字や記号を打つとどうなるか」を見落とす。
**実測（`Linux/` ＋ …、Ctrl-J、BS）:** `/123` →「１２３」（NumberOnly 分岐）、BS で「/12」。`/.` →「．」（記号の分岐）。`/-` →「ー」。`/kaNji` →「かんじ」。`/Kanj` →「かんj」。`/yuwe` →「ゆうぇ」。どれも先頭の `/` を外した残りで既存の分岐に入り、BS で `/` つきのバッファに戻る。新しい場合分けは要らない。

### Pitfall 7: 登録中の `/`
**What goes wrong:** 登録中（`handle_registration_key`）の `/` が D-177 の「空の内側でも単語欄に足す」と食い違う。
**実測:** 登録中にバッファが空の `/` は、内側の `dispatch_input` が 0 を返し、`push_registration_draft('/')` で語に足される（既存の経路）。バッファがある `/` は新しい分岐で内側のバッファを確定して語に足し、`/` を内側のバッファに保留する。`Nihongo` Ctrl-J Ctrl-R `TCP/IP` Enter →「TCP/IP」が確定（実測）。登録中の `//` Enter →「//」、`a/` ＋ Ctrl-J は consumed で何も変えない。

### Pitfall 8: 実機の `.so` が古い
**What goes wrong:** `libsekka/src` を編集したあと `build_command` を走らせずに `pytest` を流すと、`sekka_addon_fresh` が「ビルド成果物が古い可能性があります」で失敗する。
**How to avoid:** ゲートは `build_command` → `cargo test` → `ctest` → `pytest` の順にする（Phase 14 と同じ）。

### Pitfall 9: ProcessKeyEvent の戻り値と信号の有無に頼りすぎない
**What goes wrong:** D-221a の Ctrl-J のように何も変わらないキーでは `UpdateFormattedPreedit` が出ないことがある。出ると思って `step["UpdateFormattedPreedit"][-1]` を読むと KeyError。
**How to avoid:** `step.get("UpdateFormattedPreedit")` で取り、`None` を許す（`test_backspace_after_conversion.py:217-218` の前例）。

## Code Examples

### CONFIRMED 表: CONTEXT.md `<code_context>` の主張を実コードと実測で確かめた結果

読んだ箇所は `[VERIFIED: ファイル:行]`、scratch で実行して確かめたものは「実測」と書く。

| 主張（CONTEXT.md） | 結果 | 根拠（実コード・引用・実測） |
|---|---|---|
| `commit_raw_romaji` が D-220 の「左を変換せず確定」に再利用できる | **CONFIRMED** | context.rs:433-447。`let text = std::mem::take(&mut self.romaji_buffer); self.committed_output = Some(text); self.preedit.clear(); true`。先頭で `self.flush_last_commit()` を呼ぶが、バッファ非空なら `last_commit` は None なので no-op。`/` だけのバッファでも同じ。実測: `Linux` `/` → app「Linux」・preedit「/」、`/` が 2 連続でも「/」が出て新しい `/` が保留 |
| `backspace`（D-160）が `raw_romaji` に `/` が入っていれば変更なしで D-222 を満たす | **CONFIRMED** | context.rs:529-534: `if let Some(last) = self.last_commit.take() { self.romaji_buffer = last.raw_romaji; self.romaji_buffer.pop(); self.preedit = self.romaji_buffer.clone(); return true; }`。Selecting なら先に Input に戻して同じ経路（:519-523）。実測: `Linux/Nihongi` Ctrl-J BS → preedit「/Nihong」、続けて `o` Ctrl-J →「日本語」。再選択中（Ctrl-J ×2）の BS も「/Nihong」。`Linux/N` Ctrl-J BS → 「/」、BS →「」で app は「Linux」のまま |
| `finish_registration` が D-227 を新コード無しで満たす | **CONFIRMED** | context.rs:752-756: `session.inner.confirm(); session.inner.commit_raw_romaji(); if let Some(text) = session.inner.poll_output() { session.draft.push_str(&text); }`。内側の `/IP` は `commit_raw_romaji` で語に足される。実測: `Nihongo` Ctrl-J Ctrl-R `TCP/IP` Enter → CommitString「TCP/IP」（C ABI でも E2E でも）。登録中の panel preedit は「TCP/IP」 |
| バッファ先頭の `/` は D-03／D-158／D-162 を通り、SLASH-02 と D-225 に新コードは要らない | **CONFIRMED**（ただし D-225 の根拠は `reset` 側） | 先頭の `/` は `is_romaji_char` に無い（capi.rs:71-88 の match は `0x30..=0x39 \| 0x41..=0x5A \| 0x61..=0x7A \| 0x2E \| 0x2C \| 0x40 \| 0x3A \| 0x21 \| 0x5B \| 0x5D \| 0x3F \| 0x3B \| 0x27` ＋ `keysym == b'-' as u32`。`0x2F` は無い）。空白・記号は D-158（`commit_with_trailing_char`、:333-339）、Enter・Esc は :363-372。実測: `and/or␣`→「and」「/or␣」、`usr/bin` Enter →「usr」「/bin」＋ForwardKey、`Linux/nih` Esc → app「Linux/nih」＋Esc 転送、`Linux/` Esc →「Linux/」＋Esc |
| preedit 表示にかな変換は通らない | **CONFIRMED** | context.rs:420 `self.preedit = self.romaji_buffer.clone();`、:532, :540 も同じ。ローマ字バッファをかなに変えるのは `build_candidate_list` と `build_number_prefixed_candidates`／`build_symbol_candidates`（Ctrl-J のとき）だけ（`grep -n "romaji_to_kana" context.rs`）で、いずれも `convert_and_stage` の中から呼ばれる。つまり**`/` を外す場所は `convert_and_stage` の 1 か所で足りる** |
| `is_romaji_char` のバッファ内容チェックが `/` を弾く場所が他にある | **無い** | `is_romaji_char` を呼ぶのは dispatch_input の :322 だけ（`grep -n "is_romaji_char" capi.rs`＋テスト）。バッファの中身に対しては呼ばれない。`classify_input_shape`／`is_strictly_convertible` は `build_candidate_list` の中で、外した後のバッファにだけ使われる |
| 大文字・送り仮名の扱いは先頭 `/` で壊れない | **CONFIRMED（外す位置が肝）** | `analyze_input`（conversion.rs）は先頭文字の大文字判定と 2 文字目以降の大文字の位置（バイトオフセット）を使う。`/` を外す前に呼ぶと「先頭が `/`＝小文字」と誤判定され、`okuri_position` も 1 バイトずれる。**外してから呼ぶ**（実装は `convert_and_stage` の先頭なので自然にそうなる）。実測: `Linux/Nihongo`→「日本語」（KanjiConvert）、`Linux/kaNji`→「かんじ」（KanjiWithOkuri）、`Linux/Kanj`→「かんj」 |
| 学習・`LastCommit.reading` に `/` が入らない | **CONFIRMED** | `reading` は `build_candidate_list` が返す `full_kana`（context.rs:1287-1292）、`learn_pair` は候補の生成時に決まる。どちらも外したバッファから作られる。実測: `Linux/Nihongo` Ctrl-J Ctrl-R → 登録中で、読み（`sekka_context_get_registration_reading`）は「にほんご」。E2E の client preedit も「にほんご」 |
| `SekkaState::reset`（D-14/D-15）が変更不要 | **CONFIRMED** | sekka.cpp:186-214。`commitPending` が true なら `sekka_context_finalize_for_reset` ＋ `checkAndCommit`、いずれも `sekka_context_reset`。`focuspolicy.h:33-35` で `commitPendingOnDeactivate(type) == (type == EventType::InputContextSwitchInputMethod)`。実測（C ABI で `reset(false)`／`reset(true)` を再現、E2E で FocusOut／Reset を送信）が D-225 の表と一致（下の表） |
| C++ 側に `/` を libsekka に届けないフィルタがある | **無い** | sekka.cpp:74-153。早期 return は `isRelease()`（:80）と `key.isModifier()`（:88）だけ。`/`（`FcitxKey_slash` = 0x2F）は TriggerKey でなければ `sekka_context_process_key_event` へそのまま渡る（:151-152）。E2E で 0x2F を送って期待どおり届くことを実測。KP_Divide（0xFF AF）は印字可能 ASCII でない（`is_printable_ascii` は 0x20..=0x7E）ので従来どおり D-03 の枝（範囲外） |

### D-224・D-221a・D-222・D-222a・D-225・D-226・D-227 の全行の追跡（C ABI 駆動で実測。`app` はアプリが受け取った文字列）

「新コード」は、変更前の `.so`／ライブラリで同じ打鍵列を打ったときに結果が変わるか（変更前の `.so` に E2E を当てた実測と、コードを読んだ判断）。

| 行 | 打鍵（`Nihongo` 表記） | 打鍵数 | 実測結果 | 新コード？ |
|---|---|---|---|---|
| D-224-1 | `Linux` `/` `Nihongo` Ctrl-J | 14 | `/` 直後 app「Linux」・preedit「/」。Ctrl-J 後 preedit「日本語」。空白で app「Linux日本語␣」 | 要（D-220 ＋ D-221） |
| D-224-2 | `Z` `/` `/` `Nihongo` Ctrl-J | 11 | app「Z/」・preedit「日本語」。CommitString は「Z」「/」の 2 回 | 要（D-220 が `/` だけのバッファにも効く） |
| D-224-3 | `Nihongo` Ctrl-J `/` `Eigo` Ctrl-J | 14 | 変換直後の `/` で app「日本語/」（1 回の CommitString）、preedit は空（保留にならない）。`Eigo` Ctrl-J で preedit「英語」 | 不要（D-158、変更前と同じ） |
| D-224-4 | `https:` `/` `/` `example.com` 空白 | 20 | CommitString は「https:」「/」「/example.com␣」。handled 20 件すべて True | 要 |
| D-224-5 | 行頭で `/` `/` | 2 | 両方 handled=False、CommitString も ForwardKey も出ない（アプリへ素通し） | 不要（D-158 の未消費、変更前と同じ） |
| D-224-6 | `a` `/` `b` `/` `c` Ctrl-J | 6 | app「a/b」、preedit「ｃ」（Pitfall 5） | 要 |
| D-224-7 | `and/or` 空白 | 7 | CommitString「and」「/or␣」 | 要（`/` で分けること自体が新しい。`/or␣` を出す部分は既存の D-158） |
| D-224-8 | `usr/bin` Enter | 8 | CommitString「usr」「/bin」、Enter は転送 | 要（Enter 側は既存の D-03） |
| D-224-9 | `and/or/Z/c/` | 11 | CommitString「and」「/or」「/Z」「/c」、preedit「/」。handled 11 件 | 要 |
| D-221a | `Linux` `/` Ctrl-J | — | consumed=True、CommitString なし、ForwardKey なし、preedit「/」のまま | 要 |
| D-222 | `Linux/Nihongi` Ctrl-J BS | — | preedit「/Nihong」、CommitString なし、ForwardKey なし。`o` Ctrl-J で「日本語」 | 要（`raw_romaji` に `/` を戻す 3 行） |
| D-161 | 同 Ctrl-J ×2（再選択）BS | — | preedit「/Nihong」（ウインドウは閉じる） | 同上 |
| D-222a | `Linux` `/` BS BS | — | 1 回目: consumed=True・preedit 空・CommitString／ForwardKey なし。2 回目: consumed=False（アプリが「Linu」になる） | 不要（`backspace` 無変更。ただし変更前は `/` が確定済みなので挙動が違う＝テストは新コード入りでしか赤→緑にならない） |
| D-225 | `Linux/nih` ＋ フォーカス喪失 | — | app「Linux」、`/nih` は捨てられる | 不要（`reset` 無変更） |
| D-225 | `Linux/nih` ＋ IM 切替・Reset | — | app「Linux」（`/nih` は出ない） | 不要 |
| D-225 | `Linux/Nihongo` Ctrl-J ＋ フォーカス喪失 | — | app「Linux」 | 不要 |
| D-225 | `Linux/Nihongo` Ctrl-J ＋ IM 切替・Reset | — | app「Linux日本語」 | 不要 |
| D-226 | `Linux/Nihongo` Ctrl-J Ctrl-R | — | 登録に入る。読み「にほんご」（`/` なし） | 要（`/` を外してから読みを作る） |
| D-226 | `Linux/nih` Ctrl-R | — | app「Linux/nih」＋Ctrl-R 転送、preedit 空 | 不要（`nih` Ctrl-R と同じ既存の経路。E2E: CommitString「/nih」＋ForwardKey） |
| D-227 | 登録中 `TCP/IP` Enter | — | 登録する語・確定「TCP/IP」 | 要（内側の `/` 分岐） |

打鍵数は handled の件数で確かめた（14／11／20／2／6／11）。ただし実際に 14 打を 14 回 `process_key_event` で送って全部 consumed にしたのは `Linux/nihongo` Ctrl-J（C ABI 駆動、小文字版）と `https://…`・`and/or/Z/c/` の E2E で、他の行も同じ手順で数えられる。

### 本家 Sekka（判断材料）
`emacs/sekka.el`（kiyoka/sekka master `0f73ee9`、curl で取得して行番号を確認）`[VERIFIED: raw.githubusercontent.com/kiyoka/sekka/0f73ee9/emacs/sekka.el]`:
```elisp
122: (defvar sekka-skip-chars "=a-zA-Z0-9.,@:`\\-+!\\[\\]?;'")
889:	    (gap (sekka-skip-chars-backward)))
896:	      (if (eq (char-before b) ?/)
897:		  (setq b (- b 1)))
```
`/` が `sekka-skip-chars` に無いので変換範囲の手前で止まり（:889）、変換が成功したあとに、範囲のすぐ前が `/` なら削除範囲を 1 文字広げて消す（:896-897）。これが D-221（1 文字だけ外す）の出どころ。`(when (/= gap 0)`（:891）なので範囲が 0 文字のとき（`/` だけが残るとき）は何も起きない＝D-221a の「何もしない」。**本家は判断材料であって準拠先ではない**（v1.2 以降）。

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `/` は印字可能な非ローマ字として D-158 に落ち、`Linux/` と打つと「Linux/」と確定する | バッファがあるときの `/` は左を確定して `/` を保留する | Phase 15（D-220） | `Linux/Nihongo` Ctrl-J で「Linux日本語」。バッファが空のときの `/` は従来どおり |
| Ctrl-J は `romaji_buffer` 全体を変換する | 先頭の `/` を 1 つ外した残りを変換する | Phase 15（D-221） | `Z//Nihongo` で「Z/日本語」。`raw_romaji` にだけ `/` が残る |

**Deprecated/outdated:** なし。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `a/b/c` Ctrl-J の「c」の変換結果は、単独で `c` Ctrl-J したときと同じ（全角「ｃ」） | Pitfall 5 | 期待値の比較方法を誤るとテストが赤くなる。別セッションの `c` Ctrl-J の preedit と比べる書き方なら、同じでなくても（片方が変わっても）安全 |
| A2 | `.claude/skills/`・`.agents/skills/` は無い | Project Constraints | 無いと仮定した。指示は「あれば読む」。`git status` の先頭に出ているのは `.claude/agents/` と commands で、skills ディレクトリは出ていない |
| A3 | 全 3 層ゲートの所要は約 150 秒（scratch コピー、本セッションの実測は pytest 148 s）。Phase 14 のメモの「約 72 秒」より長い | Validation Architecture | 時間は検証の合否に影響しない。マシン負荷による差の可能性 |

**If this table is empty:** 該当なし（上記 4 件はいずれも実装の正否に直結しない）。

## Open Questions

1. **ROADMAP SC1／SLASH-01／SLASH-04／D-224 の「`nihongo` → 日本語」は、全小文字では成り立たない**
   - What we know: 現行の既存仕様では全小文字はひらがなが第1候補（Pitfall 1）。`Nihongo`（先頭大文字）なら「日本語」。打鍵数は同じ。
   - What's unclear: 要件の文面を直すか（ユーザー判断）。この phase の locked 決定（D-219〜D-228）は挙動の表で、`nihongo` の大文字小文字は決めていない。
   - Recommendation: テストは `Nihongo` で書き、VERIFICATION 本文に「要件の表記 `nihongo` は仕様上 `Nihongo`（Phase 15 の変更ではない）」と注記する。文面の修正が要るかはオーケストレーターからユーザーへ。plan-phase で止める必要は無い。

2. **候補が空の防御枝（`D-05` が普通は防ぐ）で `/` を出すか**
   - What we know: `convert_and_stage` の `self.candidates.is_empty()` の枝は `raw_romaji` をそのまま `committed_output` にする（context.rs:1206-1212）。`/` を外した後のバッファなので `/` は出ない。D-221 は「Ctrl-J は `/` を捨てる」なので一貫している。この枝に入るのはフォールバック候補が必ず 4 つ以上ある通常の経路では起こらない。
   - Recommendation: 今のまま（`/` を出さない）。変えるなら D-221 の意味が変わるので、plan-phase で触らない。

3. **KP_Divide（テンキーの `/`、keysym 0xFFAF）**
   - What we know: `is_printable_ascii` の範囲外（0x20..=0x7E のみ）なので従来どおり D-03 の枝（`commit_raw_romaji` ＋転送）。区切りにならない。
   - Recommendation: 範囲外（D-220 は keysym 0x2F だけ）。要件に無い。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo / rustc | 単体・統合テスト、ビルド | ✓ | 1.96.0-nightly 系（`/nix/store/…-rust-mixed/bin/cargo`。このセッションで `cargo build/test/fmt/clippy` を実行） | — |
| cargo-c（`cargo cinstall`） | `workflow.build_command` | ✓ | このセッションで scratch コピーの `build_command` が exit=0 で通った | — |
| cmake / ctest | `ctest` の層 | ✓ | cmake 4.1.2（scratch コピーで `ctest` 76/76 を実行） | — |
| pytest | E2E の層 | ✓ | python3.13 環境の pytest（scratch コピーで全件実行） | — |
| fcitx5（隔離 E2E 用バイナリ） | E2E | ✓ | fcitx5 5.1.16（`command -v fcitx5` が nix store を指す。**起動は `sekka_session_factory` の fixture 任せで、このセッションでも自分では起動していない**） | — |
| crates.io オフライン | `cargo test --offline` | ✓ | `~/.cargo/registry` にキャッシュあり（scratch で `--offline` ビルドが通った） | — |

**Missing dependencies with no fallback:** なし
**Missing dependencies with fallback:** なし

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3 層: `cargo test`（Rust 単体＋統合）／ `ctest`（GTest、C++ 側。この phase では変更なし）／ `pytest`（隔離 DBus E2E） |
| Config file | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini`（マーカー `e2e` など） |
| Quick run command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test --test slash_separator)` |
| E2E quick command | `cd "$(git rev-parse --show-toplevel)" && (cd e2e && pytest test_slash_separator.py)`（先に `workflow.build_command`。scratch 実測 13 本・約 23 秒） |
| Full suite command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一）`[VERIFIED: .planning/config.json workflow.test_command を読んだ]` |
| E2E の前提 | 先に `workflow.build_command` を実行（`.sekka-prefix` を更新。`sekka_addon_fresh` が古い `.so` を弾く）。`build_command` は scratch コピーで約 25 秒 |
| 基線（Phase 14 完了時点） | cargo: lib 441 passed・1 ignored、bin 21、統合 `romaji_debt` 3、doc 0。ctest 76/76。pytest 196 passed + 1 xfailed（`.planning/phases/14-romaji-debt/14-VERIFICATION.md` の記載と、scratch での実測 209 = 196 + 新規 13 が一致） |

### Phase Requirements → Test Map
`libsekka/tests/slash_separator.rs`（以下「統合」）と `e2e/test_slash_separator.py`（以下「E2E」）。コマンドの `<name>` は planner がテスト名を決めたとき置き換える。「RED」はコード変更前に赤くなる（TDD の赤→緑を取れる）、「PIN」は変更前も緑（回帰ピン）。

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SLASH-01 | `Linux` `/` → CommitString「Linux」・preedit `/`・転送なし。`Nihongo` で preedit `/Nihongo`、Ctrl-J で「日本語」（14 打）、空白で「日本語␣」 | 統合 RED ＋ E2E RED | `(cd libsekka && cargo test --test slash_separator linux_slash)` ／ `(cd e2e && pytest test_slash_separator.py -k Linux)` | ❌ Wave 0 |
| SLASH-01（D-221a） | `Linux` `/` Ctrl-J → consumed、何も変わらない（`/` は保留のまま） | 統合 RED ＋ E2E RED | 同上（`-k lone_slash` 等） | ❌ Wave 0 |
| SLASH-02 | `and/or`␣・`usr/bin` Enter・`Linux/nih` Esc・`and/or/Z/c/`（11 打）で `/` が文字として出る | 統合 RED ＋ E2E RED | 同上 | ❌ Wave 0 |
| SLASH-03 | `Z//Nihongo` Ctrl-J →「Z」「/」＋「日本語」、`https://example.com␣`（20 打） | 統合 RED ＋ E2E RED | 同上 | ❌ Wave 0 |
| SLASH-04 | 行頭 `//` は未消費（handled=False）、`Nihongo` Ctrl-J `/` →「日本語/」、続けて `Eigo` Ctrl-J →「英語」 | 統合 PIN ＋ E2E PIN | 同上 | ❌ Wave 0（変更前も緑。退行ガード） |
| SLASH-05（BS） | `Linux/Nihongi` Ctrl-J BS → preedit `/Nihong`、`o` Ctrl-J →「日本語」。再選択中の BS も同じ。`Linux/` BS → consumed・preedit 空、BS → handled=False | 統合 RED ＋ E2E RED | 同上 | ❌ Wave 0 |
| SLASH-05（Ctrl-R） | `Linux/Nihongo` Ctrl-J Ctrl-R → 読み「にほんご」。`Linux/nih` Ctrl-R → CommitString「/nih」＋ForwardKey。登録中 `TCP/IP` Enter →「TCP/IP」 | 統合 PIN ＋ E2E PIN（読みに `/` が入る変異では赤くなる＝変異に強い。変更前の `.so` でも緑） | 同上 | ❌ Wave 0 |
| SLASH-05（フォーカス喪失・IM 切替） | `Linux/nih` ＋ FocusOut → CommitString なし。`Linux/Nihongo` Ctrl-J ＋ Reset → 「日本語」 | 統合 PIN（`reset(false)`／`reset(true)` を再現）＋ E2E PIN（`_CAP_CLIENT_UNFOCUS_COMMIT` を立てる） | 同上 | ❌ Wave 0 |
| TEST-07 | 3 層ゲートが全通過 | gate | Full suite command（`build_command` を先に） | ✅ |

**変異に対するテストの強さ（scratch で確認済みの観点）:** (a) `raw_romaji.insert(0, '/')` を落とす → `Linux/Nihongi` Ctrl-J BS が「/Nihong」でなく「Nihong」になり赤（D-222）。(b) 読みを `/` つきのバッファから作る（外す位置を間違える）→ `romaji_to_kana("/Nihongo")` が ASCII の `/` を含み `is_registrable_reading` が拒否 → Ctrl-R が登録に入れず赤（D-226）。(c) `/` の分岐を落とす → 変更前と同じで 10/13 の E2E が赤。(d) 分岐を `is_romaji_char` に入れる → `Linux` `/` で CommitString が出ず赤。実際に変異を入れて測ったのは (c) だけ（変更前の `.so`＝コード変更なしでの実行）で、(a)(b)(d) はコードを読んだ上での判断（`[ASSUMED]`、実装時に一度ずつ入れて確かめるとよい。Phase 14 の「空振りしない確認」と同じ手順）。

### Sampling Rate
- **Per task commit:** `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`（約 10〜30 秒）
- **Per wave merge:** `build_command` → Full suite command（D-165 相当）
- **Phase gate:** Full suite green before `/gsd-verify-work`（VERIFICATION は `code-review --fix` の後）

### Wave 0 Gaps
- [ ] `libsekka/tests/slash_separator.rs` — SLASH-01〜05 の統合テスト（C ABI 駆動）。`Cargo.toml` の変更は不要（`tests/*.rs` は自動検出、`tempfile` は既に dev-dependency）
- [ ] `e2e/test_slash_separator.py` — SLASH-01〜05 の E2E。`conftest.py` は触らない。辞書フィクスチャと `ClientUnfocusCommit` の定数はファイル内に置く
- Framework install: 不要

### covered_files（ROADMAP の境界。VERIFICATION 用の注意）
`libsekka/src/context.rs`・`libsekka/src/capi.rs` は **入れない**（Phase 16 が最後に触る）。入れていない理由を VERIFICATION 本文に書き、検証は単体テスト・E2E の実行結果で取る。入れるのは `libsekka/tests/slash_separator.rs`・`e2e/test_slash_separator.py` と PLAN／SUMMARY だけ。`sekka.cpp`・`sekka.h` は変更しない（scratch の実測でも変更不要だった）。`REQUIREMENTS.md`・`ROADMAP.md`・`PROJECT.md`・`STATE.md`・`15-VALIDATION.md` は入れない。

## Security Domain

> `security_enforcement` は `.planning/config.json` に無い（既定で有効）ので節を置く。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes（既存の範囲） | 入力は keysym（`u32`）で、`keysym as u8 as char` は `is_printable_ascii`／`== 0x2F` の判定を通った後だけ（capi.rs 既存の作り）。新しい分岐は `keysym == 0x2F` の等値比較だけで、範囲外のメモリ参照・バイト境界を割る文字列操作は生じない（`self.romaji_buffer.remove(0)` は先頭が ASCII の `/` であることを `starts_with('/')` で確認した後なので 1 バイト。`insert(0, '/')` も同じ） |
| V6 Cryptography | no | — |

### Known Threat Patterns for Rust ライブラリ（ローカル IME）

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| `String::remove(0)` が UTF-8 の途中で分割してパニックする | DoS（C ABI の `catch_unwind` が受けるが、キーが消費されなくなる） | `starts_with('/')` で ASCII の `/` を確認した後にだけ `remove(0)` する。バッファにはローマ字の ASCII しか積まれない（`is_romaji_char`）が、念のため同じ形にしておく |
| 統合テストが C ABI の生ポインタを二重解放・解放後参照する | 内部のメモリ安全性（テストコードの `unsafe`） | `Session` の `Drop` で `sekka_context_free` → `sekka_free_dictionary` の順に 1 回ずつ解放し、`TempDir` はフィールドとして `Drop::drop` の後に落とす。`sekka_free_string` で `get_preedit`／`poll_output` の返り値を解放する |
| E2E が実デスクトップの fcitx5 に触れる | 環境の改ざん | `sekka_session_factory`（隔離 HOME・隔離 DBus）だけを使う。fcitx5 を自分で起動しない。`dbus-run-session` を使わない |

この phase は新しい信頼境界を作らない。

## Sources

### Primary (HIGH confidence)
- `libsekka/src/capi.rs`（:30-106 `ctrl_letter`・`is_romaji_char`・`is_printable_ascii`、:123-235 `handle_selecting_key`、:291-374 `dispatch_input`、:386-408 `route_key`、:432-448 `would_forward_outside_registration`、:492-545 `handle_registration_key`、:684-724 `sekka_context_process_key_event`、:888-1102 辞書 FFI、:1304-1312 `sekka_context_finalize_for_reset`、:1474-1502 `sekka_context_trigger`。すべて Read）
- `libsekka/src/context.rs`（:36-56 `ConversionState`、:253-278 `LastCommit`、:285-311 `SekkaContext`、:320-322 `is_registrable_reading`、:393-422 `process_key`、:433-477 `commit_raw_romaji`／`commit_with_trailing_char`、:515-542 `backspace`、:592-630 `flush_last_commit`／`reset`、:663-681 `begin_registration`、:743-782 `finish_registration`、:844-852 `finalize_for_reset`、:1041-1130 `confirm`／`cancel`／`finalize_staged`、:1183-1314 `convert_and_stage`／`begin_reselect`／`build_candidate_list`。すべて Read）
- `libsekka/src/lib.rs`（`pub mod capi;` を含む全モジュールが `pub`）
- `fcitx5-sekka/src/sekka.cpp`（:60-153 `keyEvent`、:186-214 `reset`、:220-257 `updatePreedit`、:333-348 `checkAndCommit`、:366-418 `activate`／`deactivate`／`reset`）、`fcitx5-sekka/src/focuspolicy.h`（:33-35）
- `e2e/test_backspace_after_conversion.py`・`e2e/test_printable_key_commit.py`・`e2e/test_word_registration.py`（:1-165, :985-1195）・`e2e/dbus_helpers.py`・`e2e/conftest.py`（:355-379, :620-658, :958-1105）
- `libsekka/tests/romaji_debt.rs`（Phase 14 の統合テストの前例）、`libsekka/tests/fixtures/mini-dict.skk`
- `.planning/config.json`（`workflow.test_command`／`build_command`）、`.planning/phases/14-romaji-debt/14-RESEARCH.md`・`14-VERIFICATION.md`（基線の件数）、`.planning/ROADMAP.md`（Phase 15 節と covered_files の境界）、`.planning/REQUIREMENTS.md`（SLASH-01〜05・TEST-07）
- scratch での実測（リポジトリ外 `…/scratchpad/research-15/`）: 候補の変更を当てた `libsekka/` コピーで `cargo test --offline`（lib 441・bin 21・統合 3＋新規）、`cargo fmt --check`（src に差分なし）、`cargo clippy --offline --all-targets -- -D warnings`（警告 0）、C ABI 駆動の統合テスト（D-224 全行ほか）。リポジトリ全体コピー（`repo-copy/`）で `build_command`（exit=0、約 25 秒）→ 新規 E2E 13 本（23 秒、全緑）→ 3 層ゲート（cargo 全緑、ctest 76/76、pytest 209 passed＋1 xfailed、148 秒）。負例: 変更前の `capi.rs`／`context.rs` に戻して再ビルドすると E2E は 13 本中 10 本が赤（3 本は回帰ピンとして緑）、統合の `explore_d224` が赤

### Secondary (MEDIUM confidence)
- 本家 `emacs/sekka.el`（kiyoka/sekka `0f73ee9`、`curl` で raw を取得して行番号を確認: :122 `sekka-skip-chars`、:889 `sekka-skip-chars-backward`、:891 `(when (/= gap 0)`、:896-897 `(if (eq (char-before b) ?/) (setq b (- b 1)))`）。判断材料であって準拠先ではない

### Tertiary (LOW confidence)
- なし

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新しい依存は無く、既存コードと既存の dev-dependency だけを使う
- Architecture: HIGH — 変更箇所（capi.rs 11 行・context.rs 約 40 行）と影響範囲を実測（C ABI 駆動の全行、隔離 E2E、3 層ゲート、負例）
- Pitfalls: HIGH — 小文字 `nihongo` のずれ、`ClientUnfocusCommit`、IM 切替でローマ字が出ない仕様は実測または実コードで確認
- 変異に対するテストの強さ: MEDIUM — 負例は「変更なしの `.so`」だけを実測し、個別の変異は読みによる判断

**Research date:** 2026-10-11
**Valid until:** 2026-11-10（コードベース内の変更で、Phase 16 が `context.rs`・`capi.rs` を変えるまで有効。行番号は Phase 15 の実装前の値で、実装後・Phase 16 の後にずれる。scratch の出力は `…/scratchpad/research-15/` に残っているが、リポジトリには入れない）
