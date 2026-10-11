# Phase 16: リアルタイムガイド - Research

**Researched:** 2026-10-11
**Domain:** Rust 製の入力状態機械（`libsekka/src/context.rs`・`capi.rs`）に「最後のトリガーキーから30秒」の期限と第1候補の取り出し口を足し、C++（`fcitx5-sekka/src/sekka.cpp`・`sekka.h`）が auxUp に `[第1候補]` を出して、fcitx5 の1回きりの time event で30秒の時点に打鍵なしで消す。
**Confidence:** HIGH（現行ツリーの該当箇所はこのセッションで読んだ。変更後の挙動は、リポジトリ外の scratch コピーに候補の変更を当てて実測した: `libsekka` 約150行・`capi.rs` 約60行・`sekka.cpp` 約45行・`sekka.h` 約13行。`build_command` → 既存の3層ゲート全通過（cargo lib 441＋probe 3、ctest 76＋新規4、pytest 214 passed＋1 xfailed）、隔離 fcitx5 の probe E2E（基本動作・Ctrl-G・FocusOut・登録・`/`・Preedit 無し capability・実時間30.0秒の打鍵なし消去・3秒窓での再武装・IC 破棄時のタイマー・登録中の期限切れ）、フル辞書での1打鍵あたりの計測）

<user_constraints>
## User Constraints (from CONTEXT.md)

> `.planning/phases/16-realtime-guide/16-CONTEXT.md` の Decisions / Claude's Discretion / Deferred Ideas を逐語コピー。

### Locked Decisions

ROADMAP の Cross-cutting constraints と「共有ファイルと covered_files の境界（v1.5 全体）」はそのまま有効で、ここでは繰り返さない。要点は次の4つ。

- Phase 16 は `context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h` を covered_files に**入れる**
- `romaji.rs`・`kana_romaji.rs`・`conversion.rs` は変えない
- `e2e/conftest.py` は触らない。E2E は新規の `e2e/test_realtime_guide.py` に置く
- 目視 UAT の記録は、先頭に `status:` を持つ形式で書く

議論は打鍵の表を使って行い、①〜④のすべてでユーザーが推奨案を選んだ（2026-10-11）。

#### ① 30秒が過ぎたときの消え方（GUIDE-02）
- **D-229（30秒の時点で、打鍵が無くても fcitx5 のタイマーで消す＝案B）:**
  - 最後の Ctrl-J から30秒たったら、キーを打っていなくてもその時点で auxUp のガイドを消す。
  - 30秒を過ぎてから打ったキーでは、ガイドは出ない。
  - 例: 25秒目に `nih` を打つと `[…]` が出る。何も打たずにいると、30秒の時点で消える。35秒目に `o` を打っても出ない。
  - 本家と同じ挙動。本家は0.2秒ごとのタイマーで残り回数を数え、0になるとオーバーレイを消す（`sekka.el:863`・`:1085-1093`）。
  - 退けた案A（打鍵したときだけ判定する）は、30秒を過ぎても次のキーまでガイドが画面に残るので、GUIDE-02 の「30秒たった後は出ない」を文字どおりには満たさない。
  - 実装の形: Ctrl-J を押すたびに組み直す1回きりのタイマーを、IC ごとの `SekkaState` に1つ持たせる。`SekkaState` を破棄するときとリセットのときには必ず取り消す。期限の時刻を libsekka 側と C++ 側のどちらに持つかは planner の裁量（下の Claude's Discretion）。
  - 単語登録中にタイマーが切れたときは、登録パネル（D-170）の表示を壊さないこと。

#### ② 30秒を戻す「Ctrl-J」（GUIDE-02）
- **D-230（トリガーキーが届いたら、消費されたかどうかに関係なく30秒を戻す）:** 本家は C-j の処理（`sekka-rK-trans`）の先頭でタイマーを延ばす。変換が起きたかどうかは関係ない（`sekka.el:847-870`）。

  | 打鍵 | 既存の動き | 30秒 |
  |---|---|---|
  | `nihongo` Ctrl-J | 変換 | 戻す |
  | 変換直後の Ctrl-J（選び直しに入る）、候補ウィンドウでの Ctrl-J | 選び直し | 戻す |
  | バッファが空で、変換結果も無いときの Ctrl-J | アプリへ素通し（`sekka_context_trigger` が 0 を返す） | 戻す |
  | `/` だけを保留しているときの Ctrl-J（D-221a） | 何もしない | 戻す |
  | 単語登録の内側での Ctrl-J | 内側の段で変換 | 戻す |

  - ここでの「Ctrl-J」は、設定のトリガーキー（`triggerKey`）が `sekka_context_trigger` に届いたことを指す。
  - 起動後にまだ一度もトリガーキーを押していなければ、ガイドは出ない（GUIDE-02）。

#### ③ 止める条件（GUIDE-03）
- **D-231（止める条件と止めない条件）:**

  | 場面 | ガイド | 出どころ |
  |---|---|---|
  | Ctrl-G（状態を問わない） | 止める | 要件 GUIDE-03 |
  | フォーカス喪失（D-14） | 止める | 要件 GUIDE-03 |
  | IM の切替・明示リセット（D-15） | 止める | 今回の決定 |
  | 選び直しを Esc や `q` で取り消す | **止めない** | 今回の決定 |

  - **Ctrl-G:** Ctrl-G の既存の動きは変えない。止めるのは次の場面すべて。
    - バッファがあるとき（D-03: そのまま確定して Ctrl-G を転送する）
    - 選び直し中（D-09: 取り消す）
    - 単語登録中（D-174: 段を取り消す）
    - 何も無いとき（素通し）
  - **IM の切替・明示リセット:** フォーカス喪失と同じく `sekka_context_reset` を通るので素直に実装できる。同じ入力欄の中をクリックしたときなど、カーソルが離れたら止めるという本家の考え方（2行条件）にも近い。
  - **Esc や `q`:** 止めない。本家が止めるのは keyboard-quit（C-g）だけ（`sekka.el:1140-1142`・`:1215-1216`）。止めるキーを Ctrl-G の1つにそろえる。
  - **止めた後:** 次にトリガーキーを押すまでガイドは出ない（GUIDE-03）。

#### 表示の条件（GUIDE-04。要件どおりで、新しい判断は無い）
- **D-232（ガイドを出す条件）:** ガイドを出すのは、30秒の期間内で、Input 状態で、ローマ字バッファが空でないときだけ。
  - 第1候補の表示中（変換直後でバッファが空）と、選び直し中には出さない。
  - 単語登録中は、外側・内側のどの段でも出さず、登録のプロンプト（D-170 の auxUp）を出す。
  - バッファの先頭に保留の `/` があるときは、それを外した残りについて出す。`/` だけのときは出さない。
  - 中身は、Ctrl-J を押したときに出る第1候補と同じものにする。英字を打っている間に `[あんd]` のようなガイドが出るのは、本家と同じ挙動として受け入れる。
  - BackSpace でバッファが変わったときも更新する（「打つたびに更新」）。

#### 30秒のテスト（TEST-08）
- **D-233（libsekka は時刻を渡す口、E2E は実時間で31秒待つ＝案a）:**
  - libsekka の単体テスト: 現在時刻を差し替えられる内部の口を通して、30秒の境目（直前・直後）と Ctrl-J による延長を固定する。口の形は planner の裁量だが、利用者から見える設定にはしないこと。
  - E2E: 実時間で31秒待つテストを1本だけ置き、30秒の時点で auxUp が打鍵なしに消えること（D-229）を固定する。
  - 退けた案b（環境変数で秒数を短くする）は、利用者向けではないが隠し設定を1つ作ることになり、モードレス優先の方針に触れる。
  - そのほかの E2E（D-230〜D-232 の各行と、auxUp の内容）は、30秒の期間内で速く確かめる。auxUp は `UpdateClientSideUI` の body[2] で読む（`test_word_registration.py` の前例）。読むヘルパーは新規テストファイルの中に置く。
  - プランの終わりに3層ゲート（`cargo test` / `ctest` / `pytest`）がすべて緑であること。ctest には C++ のガイド表示のテストを含める。Phase 15 の単体テストと E2E が緑のままであることも確かめる。

### Claude's Discretion
- `[ ]` を libsekka と C++ のどちらで付けるか、ガイドを取り出す C ABI の名前と形（`sekka.h` は手書きなので手で直す）
- 期限の時刻を libsekka（top-level のコンテキスト。登録の内側の段ではない）と C++ のどちらに持つか、時計の差し替え口の形
- `CapabilityFlag::Preedit` が無いときの auxUp の組み方。単語登録の `updateRegistrationPanel` の分岐にそろえる
- 第1候補の計算を1件に絞るか、同じクエリの結果を使い回すか。本家は `sekka-henkan-request str 1` で、直前のクエリをキャッシュする（`sekka.el:1122-1127`）
- GUIDE-05 の計測方法: フル辞書での Ctrl-J の E2E 遅延と、打鍵ごとの応答の遅れの記録。既存の `e2e/test_full_dict_latency.py` を拡張するか新規にするか。触るなら covered_files に入れる
- README（日英）に書くかどうか。書く場合は Phase 16 で1回だけ書き、Phase 15 の `/` の挙動もまとめて書く
- プランの分け方

### Deferred Ideas (OUT OF SCOPE)
None — 議論はフェーズの範囲内に収まった。

Reviewed Todos (not folded): `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md`（既存の D-03 経路の問題。ガイドとは関係が無い）／ `2026-09-27-decide-learning-unit-for-retyped-misspelling.md`（学習の単位の話で、ガイドとは関係が無い。キーワードが一致しただけ）／ `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md`（ツールの話で範囲外）

範囲外（REQUIREMENTS.md の Out of Scope、2026-10-03 のユーザー判断）: 本家の「2行離れたら止める」条件／入力中に常にガイドを出すこと／ガイドを候補ウィンドウや preedit に出すこと／設定トグル。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GUIDE-01 | Ctrl-J で変換してから30秒の間にローマ字を打つと、auxUp に第1候補が `[日本語]` の形で出て、打つたびに更新される（`Nihongo` → [日本語]、`nihongo` → [にほんご]） | `SekkaContext::guide_text_at(now)` が `build_candidate_list_for(&romaji)`（既存の `build_candidate_list` を引数化したもの）の先頭を `[ ]` で包む。`sekka_context_get_guide` で C++ へ渡し、`updatePreedit()` の登録中でない側の分岐で `inputPanel().reset()` の**後**に `setAuxUp`。scratch 実測: `Nihongo` → `[日本語]`、`nihongo` → `[にほんご]`、BackSpace でも更新、14種の入力で Ctrl-J の第1候補と一致 |
| GUIDE-02 | 起動後まだ一度も Ctrl-J を押していないとき、および最後の Ctrl-J から30秒たった後はガイドが出ない。Ctrl-J を押すたびに30秒に戻る | 期限 `guide_deadline: Option<Instant>` を top-level の `SekkaContext` に持つ。`sekka_context_trigger` の先頭で `extend_guide()`（消費の有無・登録中かどうかに依らない）。30秒の判定は libsekka が持ち、C++ は `sekka_context_guide_remaining_ms` を読んで1回きりのタイマーを武装する。時計の口は `*_at(now: Instant)` |
| GUIDE-03 | Ctrl-G またはフォーカス喪失でガイドが消え、次に Ctrl-J を押すまで出ない（Ctrl-G の既存の挙動は変えない） | Ctrl-G は `sekka_context_process_key_event` の修飾キー判定の直後に1か所で `stop_guide()`（全状態・素通しの場合も libsekka に届く）。フォーカス喪失・IM 切替・明示リセットは既存の `sekka_context_reset` → `SekkaContext::reset()` が `guide_deadline = None` にする。Esc・`q` には足さない |
| GUIDE-04 | 第1候補の表示中・選び直し中はガイドを出さない。単語登録中は登録のプロンプトを優先する。`/` の保留中は `/` の後ろのローマ字だけについて出す | `guide_text_at` の条件: Input 状態・`last_commit` が None・top-level の登録が None・バッファ（先頭の `/` を1つ外した残り）が空でない。登録中は `updatePreedit()` が `updateRegistrationPanel()` へ全部任せるので auxUp は登録のプロンプトのまま（実測: 登録中の打鍵でも `登録 `） |
| GUIDE-05 | ガイドの計算を足しても、フル辞書での Ctrl-J の E2E 遅延が予算（中央値・最大値とも 100ms 未満、SC-001）に収まり、打鍵ごとの応答の遅れが計測で記録されている | 既存の `e2e/test_full_dict_latency.py` は無変更で緑（実測 `Nihongo` 中央値 0.617ms・最大 0.884ms、`Kanji` 中央値 1.963ms・最大 2.179ms、初回 1.003ms）。打鍵ごとの遅れは新規 `test_realtime_guide.py` に「ガイド無し／有り」の対で測るテストを置く（実測: 有り 中央値 0.53〜2.00ms・最大 3.53ms、無し 0.14〜0.19ms）。ライブラリ内のガイド計算は最大 1.96ms（440打鍵） |
| TEST-08 | リアルタイムガイド（GUIDE-01〜04）が libsekka・ctest・隔離 fcitx5 の E2E（auxUp の内容と30秒の打ち切りを含む）で固定され、実デスクトップでの見え方を目視 UAT で確認し、3層テストゲートが全通過する | 下の `## Validation Architecture`。libsekka は `context.rs` の `#[cfg(test)]`（時計の口）と新規 `libsekka/tests/realtime_guide.rs`（C ABI）、ctest は新規 `fcitx5-sekka/test/guide_test.cpp`、E2E は新規 `e2e/test_realtime_guide.py`（31秒の1本を含む） |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- `./CLAUDE.md` は自動生成の雛形で、実質の指示は「標準の慣習に従う」だけ（`Active Technologies` は空、`Commands` も空）`[VERIFIED: ./CLAUDE.md を読んだ]`。この phase に効く制約は無い。`.claude/skills/`・`.agents/skills/` は無い `[ASSUMED]`（依頼文が「無い」と明言）。
- プロジェクトのメモリ（`MEMORY.md`）から、この phase の計画に効くもの:
  - 計画文書は日本語（識別子・パス・コマンドはそのまま）。
  - モードレス優先: 設定項目・トグルを足さない。時計の差し替え口も環境変数・設定にしない（D-233）。
  - 操作モデルは打鍵の表で詰める。今回の決定（D-229〜D-233）は表で承認済み。
  - 前提の出どころを示す: 「30秒」「0.2秒」「`[ ]`」は本家 kiyoka/sekka の値。v1.2 以降は準拠でなく判断材料。
  - `git show --numstat` を `awk 'NF==3'` で絞る verify は、git の user.name が1語のため必ず落ちる。numstat を使う verify を書くなら `git show --numstat --format=` か `git diff --numstat` を使い、列数で絞らない。
  - `record-session` / `begin-phase` / `advance-plan` が実行中フェーズを `completed_phases+1` にする。executor プロンプトで0のままであることの確認を指示する。
  - `covered_files` に共有文書を入れると milestone close が必ず override になる。ROADMAP の境界を守る。
  - verify コマンドは過去のフェーズに倣い `cd "$(git rev-parse --show-toplevel)" && …` で始める（`verify-paths` プローブが全件 warning を出すのは既知で、絶対パス化は退行）。
  - E2E 安全: 実デスクトップの fcitx5 に触れない。`dbus-run-session` を使わない。fcitx5 を自分で起動しない。既存 `e2e/` の fixture が隔離環境を作る。
  - 入力内容（ローマ字・候補・確定文字列）をログに出さない（D-102/D-105）。ガイドの文字列も同じ扱い。

## Summary

実装は「libsekka が期限と第1候補を持ち、C++ は薄い殻」の形で小さく収まる。libsekka では、top-level の `SekkaContext` に `guide_deadline: Option<Instant>` を1つ足し、`extend_guide[_at]`・`stop_guide`・`guide_remaining_at`・`guide_text_at` を足す。第1候補の計算は、既存の `build_candidate_list(&self)` を `build_candidate_list_for(&self, romaji: &str)` に引数化して（旧関数は `&self.romaji_buffer` を渡す薄い包みにして残す）、ガイドは先頭の `/` を1つ外した文字列をそれに渡す。こうすると Ctrl-J（`convert_and_stage`）とガイドが**同じ関数**を通るので D-232 の「Ctrl-J と同じ第1候補」が構造で成り立ち、ガイドはバッファも状態も書き換えない（`&self` のまま）。C ABI は `sekka_context_get_guide`（`[日本語]` の形を libsekka が組んで返す。空文字列は「出さない」）と `sekka_context_guide_remaining_ms`（残りミリ秒を切り上げて返す、0 は窓なし）の2本。トリガーキーは `sekka_context_trigger` の先頭（`ctx.forward_key = false;` の直後、登録中の分岐より前）で `extend_guide()`、Ctrl-G は `sekka_context_process_key_event` の修飾キー判定の直後で `stop_guide()`、フォーカス喪失・IM 切替・明示リセットは既存の `SekkaContext::reset()` が期限を消す。

C++ は `SekkaState` に `std::unique_ptr<EventSourceTime> guideTimer_` と `bool guideShown_` を足す。`syncGuideTimer()` が `sekka_context_guide_remaining_ms` を読み、0 以下ならタイマーを破棄、正なら `engine_->instance()->eventLoop().addTimeEvent(CLOCK_MONOTONIC, now(CLOCK_MONOTONIC) + usec, 1, cb)`（作成済みなら `setTime` ＋ `setOneShot` で組み直し）。`keyEvent()` の最後（消費の有無に依らない）と `reset()` から呼ぶ。コールバックは `guideShown_` のときだけ `updatePreedit()` を呼び、libsekka が空文字列を返すので auxUp が消える。`updateUserInterface(UserInterfaceComponent::InputPanel)` はキーイベントの外でも DBus フロントエンドに `UpdateFormattedPreedit` ＋ `UpdateClientSideUI` を出すことを、隔離 fcitx5 で**実時間30.0秒の打鍵なしの消去**として実測した。単語登録中は `guideShown_ == false` なのでタイマーが切れても何も出ず、登録パネル（`登録 `）はそのまま（実測）。期限の「真実」は libsekka の1か所なので、タイマーの発火が数 ms ずれても、期限後のガイドは `guide_text_at` が空にする。

計画に効く落とし穴は5つ。(1) 30秒の窓は**フォーカス喪失・IM 切替・明示リセット・`sekka_context_set_dictionaries`（設定保存）・Ctrl-G**で消える一方、`finalize_for_reset` 単独では消えない（C++ は必ず `sekka_context_reset` を後ろで呼ぶ）。(2) `updatePreedit()` は先頭で `inputPanel.reset()` するので、ガイドは**その後**に `setAuxUp` する。(3) タイマーの `accuracy` に 0 を渡すと sd-event の既定 250ms になる。1µs を渡す。(4) コールバックは `true` を返す（`false` は sd-event に負値として渡り、ソースが無効化される）。(5) 小文字 `nihongo` は仕様どおりひらがな `[にほんご]`、`Nihongo` が `[日本語]`（Phase 15 から続く表記のずれ。GUIDE-01 の例はこの2つを別々に挙げているので一致している）。

**Primary recommendation:** 期限と第1候補は libsekka の top-level `SekkaContext` に置き（`*_at(now)` の口で時計を差し替える）、`[ ]` も libsekka で付ける。C++ は `sekka_context_get_guide` を `updatePreedit()` の登録中でない側で `setAuxUp` に渡し、`sekka_context_guide_remaining_ms` で1回きりタイマーを `keyEvent` 末尾と `reset` で組み直す。キャッシュ・1件への絞り込みは不要（実測で1打鍵 最大1.96ms）。

## Architectural Responsibility Map

この phase はブラウザ／サーバー階層を持たない。層は「ライブラリ内の責務」で分ける。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 30秒の期限（延長・停止・残り時間）と時計の差し替え口 | `libsekka/src/context.rs`（`SekkaContext`） | — | D-233 の単体テストが境目を固定するには時計が libsekka に無ければならない。期限の「真実」を1か所に置けば、C++ のタイマーが多少ずれても期限後のガイドは出ない |
| 第1候補の計算（Ctrl-J と同一・非破壊） | `context.rs`（`build_candidate_list_for`） | — | Ctrl-J（`convert_and_stage`）と同じ関数を通すことで D-232 が構造的に成り立つ。`&self` なのでバッファ・状態は動かない |
| `[ ]` の整形 | `context.rs`（`guide_text_at`） | — | 登録のプロンプト `登録 ` を libsekka が組んで C++ がそのまま `append` する前例（`context.rs:328` `REGISTRATION_LABEL`、`sekka.cpp:289-293`）に揃える。整形が libsekka にあれば単体テスト・ctest が `[日本語]` の形を直接固定できる |
| トリガーキー・Ctrl-G の検知とリセットでの停止 | `libsekka/src/capi.rs`（`sekka_context_trigger`／`sekka_context_process_key_event`／既存の `sekka_context_reset`） | `fcitx5-sekka/src/sekka.cpp`（キー判定は C++ が決め、既存の経路） | トリガーキーかどうかは C++ が決めて `sekka_context_trigger` へ回す（D-108/D-110）。Ctrl-G は全状態で libsekka に届くので capi の入口の1か所で足りる |
| auxUp への表示 | `fcitx5-sekka/src/sekka.cpp`（`updatePreedit`） | — | 画面への出力は C++ の責務。登録中は `updateRegistrationPanel()` が全部持つので、ガイドは登録中でない側の分岐に置く |
| 30秒の時点で打鍵なしに消す | `sekka.cpp`（`SekkaState` の1回きりタイマー） | `libsekka`（`guide_remaining_ms`） | IME ライブラリにはタイマーが無く、fcitx5 の event loop が持つ。何ミリ秒後に鳴らすかは libsekka に聞く |
| 公開 API を通した振る舞いの固定 | `libsekka/tests/realtime_guide.rs`（C ABI） | `context.rs` の `#[cfg(test)]`、`fcitx5-sekka/test/guide_test.cpp`、`e2e/test_realtime_guide.py` | 時計を差し替える境目は `SekkaContext` の単体テスト、C ABI の契約は統合テストと ctest、C++ の配線（タイマーと auxUp）は隔離 fcitx5 の E2E でしか見えない |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust（`std::time::{Duration, Instant}`） | cargo 1.96.0-nightly 系（`/nix/store/…-rust-mixed/bin/cargo`。このセッションで `cargo build/test/clippy/fmt` を実行） | 期限・時計の口 | 新しい依存は無い。`Instant` は Linux で `CLOCK_MONOTONIC`、fcitx5 の `now(CLOCK_MONOTONIC)` と同じ時計 `[ASSUMED: 標準ライブラリの実装知識。タイマーの発火が期限より早くならない設計（残りミリ秒の切り上げ）にしているので、時計が食い違っても期限後に出ることはない]` |
| fcitx5 EventLoop（`fcitx-utils/event.h`・`eventloopinterface.h`） | 5.1.16（`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`。`pkg-config --modversion Fcitx5Core` = 5.1.16、`CMakeCache.txt` の `Fcitx5Core_DIR`） | 1回きりの time event | 既に `Fcitx5::Core` にリンクしている。新しいパッケージは無い |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| GoogleTest | 既存（`fcitx5-sekka/test/CMakeLists.txt:1` `find_package(GTest REQUIRED)`） | ctest の C ABI 契約テスト | `fcitx5-sekka/test/guide_test.cpp`。`sekka.h` を直接 include して手書きヘッダのずれをビルドエラーで拾う（`registration_test.cpp` の前例） |
| `tempfile`・`sekka::dictionary::dict_format::write_dict` | `tempfile = "3"`（dev-dependency） | `libsekka/tests/realtime_guide.rs` の小さな辞書 | `slash_separator.rs` の `Session::new()` と同じ書き方 |
| `jeepney`・`pytest`・`e2e/dbus_helpers.py`・`conftest.py` の `sekka_session_factory`／`sekka_dict_tool`／`convert_skk_dictionary`／`fulldict_db` | 既存 | 隔離 fcitx5 の E2E | `e2e/test_realtime_guide.py`。conftest は触らず、ヘルパーと辞書フィクスチャはファイル内に置く |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| 期限を libsekka に持つ（採用） | C++ の `SekkaState` に `uint64_t deadline_` を持つ | C++ に持つと D-233 の「30秒の境目を単体テストで固定」が C++ の E2E でしかできず、31秒待つテストしか境目を触れない。libsekka なら `extend_guide_at(t0)` / `guide_text_at(t0 + 30s)` で境目の直前・直後を即座に固定できる |
| 時計の口は `*_at(now: Instant)`（採用） | `SekkaContext` に `clock: Box<dyn Fn() -> Instant>` や環境変数 | `_at` は状態を持たず、利用者から見える設定にならない（D-233）。環境変数は隠し設定になる（退けた案b）。`Instant` は `t0 + Duration` で任意の時刻が作れるので、`sleep` 無しに境目を固定できる |
| `[ ]` を libsekka で付ける（採用） | C++ で `"[" + guide + "]"` | 整形が C++ にあると、`[日本語]` の形を固定できるのは E2E だけになる。libsekka の `registration_prompt` が `登録 ` を組む前例と同じ形にそろえる |
| `build_candidate_list_for(&str)`（採用） | `std::mem::replace` で `romaji_buffer` を一時的に差し替える | 差し替えは `&mut self` が要り、例外経路でバッファを壊す余地がある。引数化は `build_candidate_list`／`build_symbol_candidates` の2か所の変更で済み、`&self` のまま |
| 毎回計算（採用） | 本家のように直前のクエリをキャッシュ（`sekka.el:1122-1127`） | 実測で1打鍵の計算は最大1.96ms（フル辞書・440打鍵、最悪は `ka`／`kan` のようなあいまい候補の多い短い入力）、E2E 往復でも最大3.53ms。キャッシュを入れると無効化の規則（辞書の変更・学習）が増えるだけで、予算 100ms に対して不要 |
| `accuracy = 1`（µs） | `accuracy = 0` | 0 は sd-event の既定 250ms（man `sd_event_add_time(3)`: "Use 0 to select the default accuracy (250ms). Use 1μs for maximum accuracy."）。30秒の窓では 250ms 遅れても害は無い（期限後の描画は libsekka が空にする）が、E2E の「30.0秒」を素直に測るために 1µs にする |

**Installation:** 追加なし。

**Version verification:** 新しい外部パッケージは無い。fcitx5 5.1.16 は `pkg-config` と `CMakeCache.txt` で確認した（上表）。

## Package Legitimacy Audit

この phase は外部パッケージを新たに入れない（Rust は標準ライブラリの `std::time`、C++ は既にリンク済みの `Fcitx5::Core`、テストは既存の GoogleTest・`tempfile`・`jeepney`・`pytest`）。`package-legitimacy` の対象は無い。

**Packages removed due to [SLOP] verdict:** なし
**Packages flagged as suspicious [SUS]:** なし

## Architecture Patterns

### System Architecture Diagram

```
打鍵 (keysym, modifiers)
   │  C++ SekkaState::keyEvent  [sekka.cpp:74]
   │    ・release／修飾キー単独は libsekka へ渡さない [:80, :88]
   │    ・TriggerKey は sekka_context_trigger  [:148-149]   ←──┐ ★ D-230: 先頭で extend_guide()
   │    ・それ以外は sekka_context_process_key_event [:151-152]  │
   │                                                              │
   ▼                                                              │
sekka_context_trigger [capi.rs:1490]  ───────────────────────────┘
   ★ ctx.ctx.extend_guide()   (forward_key = false の直後。登録中でも素通し(0)でも必ず通る)
   ├ 登録中 → active_mut().process_key('\0', true) → return 1
   └ ctx.ctx.process_key('\0', true)  (変換／選び直し／次候補／素通し0)

sekka_context_process_key_event [capi.rs:700]
   ・is_modifier_keysym → return 0 [:722-724]
   ★ Ctrl(+Alt/Super なし)+G なら ctx.ctx.stop_guide()   (登録中・選び直し中・素通しの全部がこの下を通る)
   ├ 登録中 → handle_registration_key → return 1
   └ route_key → handle_selecting_key / dispatch_input

keyEvent の末尾（消費の有無に依らず） → ★ syncGuideTimer()
   sekka_context_guide_remaining_ms(ctx) → 0 以下: guideTimer_.reset()
                                          → 正:   addTimeEvent(CLOCK_MONOTONIC, now+usec, accuracy=1µs, cb) か setTime+setOneShot
   consumed の分岐内: checkAndCommit(); updatePreedit();
      updatePreedit [sekka.cpp:217]
         登録中 → guideShown_=false; updateRegistrationPanel()   (auxUp = 登録のプロンプト。ガイドは出さない)
         それ以外 → inputPanel.reset(); preedit; attachCandidateList();
                    ★ guide = sekka_context_get_guide(ctx)  →  非空なら setAuxUp(guide); guideShown_ = !empty
                    ic_.updatePreedit(); ic_.updateUserInterface(InputPanel)

SekkaContext::guide_text_at(now)   [★新規, &self]
   guide_remaining_at(now) が None → None      (一度も Ctrl-J していない／30秒経過／Ctrl-G 後)
   registration あり／state≠Input／last_commit あり → None   (登録中・選び直し中・第1候補の表示中)
   typed = romaji_buffer の先頭の '/' を高々1つ外す;  typed が空 → None    (バッファ空・保留の '/' だけ)
   build_candidate_list_for(typed).first() → format!("[{}]", display)    (Ctrl-J と同じ関数・同じ先頭)

30秒の時点（打鍵なし）
   event loop のタイマー発火 → cb: guideShown_ なら updatePreedit()
      → sekka_context_get_guide が空文字列 → auxUp 無し → UpdateFormattedPreedit + UpdateClientSideUI(auxUp='') を DBus へ [実測 30.0秒]

リセット（フォーカス喪失 D-14／IM 切替・明示リセット D-15）
   SekkaState::reset(commitPending) [sekka.cpp:186] → (finalize_for_reset) → sekka_context_reset → SekkaContext::reset() ★ guide_deadline = None
   → guideShown_ = false; syncGuideTimer()（= 破棄）; inputPanel.reset(); …
```

### Recommended Project Structure
```
libsekka/
├── src/
│   ├── context.rs   # guide_deadline・extend/stop/remaining/guide_text(_at)・build_candidate_list_for・reset で期限を消す・#[cfg(test)] の単体テスト
│   └── capi.rs      # sekka_context_get_guide・sekka_context_guide_remaining_ms・trigger の先頭と process_key_event の入口のフック
└── tests/
    └── realtime_guide.rs        # 新規。C ABI 駆動の統合テスト
fcitx5-sekka/
├── src/
│   ├── sekka.h      # 手書きの C ABI 前方宣言に2関数、SekkaState に guideShown_・guideTimer_・syncGuideTimer、#include <fcitx-utils/event.h>・<memory>
│   └── sekka.cpp    # updatePreedit・syncGuideTimer・keyEvent の末尾・reset・~SekkaState
└── test/
    ├── CMakeLists.txt   # guide_test.cpp を sekka_test の source に足す
    └── guide_test.cpp   # 新規。C ABI の契約（sekka.h 経由）
e2e/
└── test_realtime_guide.py  # 新規。conftest.py・dbus_helpers.py は触らない
```
`romaji.rs`・`kana_romaji.rs`・`conversion.rs`・`e2e/conftest.py`・`e2e/test_full_dict_latency.py` は変えない（遅延の既存テストは回帰ガードとして走らせるだけ）。

### Pattern 1: 期限と時計の口（libsekka）
**What:** `SekkaContext` に `guide_deadline: Option<Instant>` を1つ。時計は引数 `now` で受ける `_at` 版が本体で、`Instant::now()` を渡す薄い版は C ABI からだけ呼ぶ。`reset()` が期限を消す。
**When to use:** `context.rs` の変更。登録の内側の段（`RegistrationSession.inner`）は `SekkaContext::new()` で作られ、期限は常に `None` のまま（期限を持つのは top-level だけ）。
**Example:**
```rust
// Source: scratch 実測済み（cargo test／clippy --all-targets -D warnings 緑。cargo fmt は整形差分のみ、実装時に cargo fmt を通す）
use std::time::{Duration, Instant};

/// How long the real-time guide stays on after the last trigger key (GUIDE-02)
pub const GUIDE_WINDOW: Duration = Duration::from_secs(30);

// struct SekkaContext { …, registration: Option<Box<RegistrationSession>>,
//     guide_deadline: Option<Instant> }   // new() は None

pub fn extend_guide(&mut self) { self.extend_guide_at(Instant::now()); }
/// `extend_guide` with an injected clock (D-233: a seam for unit tests only)
pub fn extend_guide_at(&mut self, now: Instant) { self.guide_deadline = Some(now + GUIDE_WINDOW); }
pub fn stop_guide(&mut self) { self.guide_deadline = None; }

/// Time left of the guide window, `None` when it is off or has run out
pub fn guide_remaining_at(&self, now: Instant) -> Option<Duration> {
    self.guide_deadline
        .and_then(|deadline| deadline.checked_duration_since(now))
        .filter(|left| !left.is_zero())
}

pub fn guide_text_at(&self, now: Instant) -> Option<String> {
    self.guide_remaining_at(now)?;
    if self.registration.is_some()
        || self.state != ConversionState::Input
        || self.last_commit.is_some()
    {
        return None;
    }
    let typed = self.romaji_buffer.strip_prefix('/').unwrap_or(&self.romaji_buffer);
    if typed.is_empty() {
        return None;
    }
    let (candidates, _reading) = self.build_candidate_list_for(typed);
    candidates.first().map(|c| format!("[{}]", c.display))
}
// reset() の末尾（self.registration = None; の次）に: self.guide_deadline = None;
```
`checked_duration_since` が期限ちょうど（`now == deadline`）で `Some(0)` を返すので `.filter(!is_zero)` で「ちょうど30.000秒は出ない」に固定している。実測した境目: 29.999秒で `Some("[日本語]")`、30.000秒と30.001秒で `None`、20秒で Ctrl-J を足すと49秒で `Some`・50秒で `None`、`stop_guide()` 後は `None`、`reset()` 後は `None`。

### Pattern 2: 第1候補の計算を Ctrl-J と同じ関数に通す（非破壊）
**What:** `build_candidate_list` を引数化する。呼び出し側（`convert_and_stage`）は無変更。
**Example:**
```rust
// Source: scratch 実測済み。context.rs:1326 の build_candidate_list を次の2つに分ける。
fn build_candidate_list(&self) -> (Vec<Candidate>, String) {
    self.build_candidate_list_for(&self.romaji_buffer)
}

/// `build_candidate_list` for an explicit romaji string (the real-time guide builds
/// the same list as Ctrl-J without touching the buffer)
fn build_candidate_list_for(&self, romaji: &str) -> (Vec<Candidate>, String) {
    match classify_input_shape(romaji) {
        // …本体の `&self.romaji_buffer` を全部 `romaji` に置き換える:
        //   analyze_input(romaji)／split_okuri(romaji, …)／alphabet_zenkaku_candidate(romaji)／
        //   alphabet_hankaku_candidate(romaji)／self.build_number_candidates(romaji)／
        //   self.build_number_prefixed_candidates(romaji)／self.build_symbol_candidates(romaji)
    }
}
// context.rs:1469 の build_symbol_candidates(&self) も build_symbol_candidates(&self, romaji: &str) にする
// （中の self.romaji_buffer を romaji に置き換える。呼び出しはここ1か所。コメント以外にテストからの呼び出しは無い）。
```
**ポイント:**
- `lookup_dictionary`・`build_number_*`・`hiragana_candidate`・`sort_candidates` は元から引数で受けるので変更不要。
- ガイドが渡す文字列は「保留の `/` を**高々1つ**外した残り」。`convert_and_stage` の D-221 と同じ（`a/b/c` で `c` だけ）。`analyze_input` は先頭文字の大文字判定とバイトオフセットを使うので、`/` を外さずに渡すと `classify_input_shape("/Nihongo")` が `Symbol` になって記号の候補列が出る（Phase 15 の調査の Anti-Pattern）。外す場所は `guide_text_at` の1か所。
- 実測した等価性: `Nihongo`・`nihongo`・`Kanji`・`kaNji`・`and`・`123`・`1ji`・`.`・`yuwe`・`Kanj`・`nihogno`・`c`・`-`・`?!` の14入力で、`guide_text_at` の結果が同じ入力を別の `SekkaContext` に打って Ctrl-J した直後の `get_preedit()` を `[ ]` で包んだものと一致し、ガイド後にそのまま Ctrl-J しても同じ preedit（バッファを動かしていない）。

### Pattern 3: C ABI（命名・所有権は `registration_prompt` の前例に揃える）
**What:** 2関数。文字列は `CString::into_raw`、解放は `sekka_free_string`。空は「NULL でなく空文字列」。
**Example:**
```rust
// Source: scratch 実測済み。capi.rs の sekka_context_get_registration_prompt（:1390 付近）の隣に置く。
#[no_mangle]
pub unsafe extern "C" fn sekka_context_get_guide(ctx: *mut SekkaContextFfi) -> *mut c_char {
    if ctx.is_null() { return ptr::null_mut(); }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        let guide = ctx.ctx.guide_text_at(Instant::now()).unwrap_or_default();
        match CString::new(guide) { Ok(c) => c.into_raw(), Err(_) => ptr::null_mut() }
    })).unwrap_or(ptr::null_mut())
}

/// Milliseconds left of the guide window, rounded up; 0 when it is off (D-229)
#[no_mangle]
pub unsafe extern "C" fn sekka_context_guide_remaining_ms(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() { return 0; }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        match ctx.ctx.guide_remaining_at(Instant::now()) {
            Some(left) => left.as_millis().min(c_int::MAX as u128) as c_int + 1,   // 切り上げ: 発火が期限より早くならない
            None => 0,
        }
    })).unwrap_or(0)
}
```
フック（実測済み）:
```rust
// sekka_context_trigger の `ctx.forward_key = false;`（capi.rs:1500）の直後、`if ctx.ctx.is_registering()` より前:
ctx.ctx.extend_guide();            // D-230

// sekka_context_process_key_event の `if is_modifier_keysym(keysym) { return 0; }`（capi.rs:722-724）の直後、
// `if ctx.ctx.is_registering()` より前:
if (modifiers & MOD_CTRL) != 0
    && (modifiers & (MOD_ALT | MOD_SUPER)) == 0
    && ctrl_letter(keysym, b'g')
{
    ctx.ctx.stop_guide();          // D-231: Ctrl-G は全状態で止める。キー自体の扱い（確定・取消・素通し）は変えない
}
```
`use std::time::Instant;` を `capi.rs` に足す。cbindgen の生成ヘッダ（`.sekka-prefix/include/sekka/sekka.h`、git 管理外）には2関数が自動で出る（実測）が、C++ は参照しない。手書きの `fcitx5-sekka/src/sekka.h` に手で宣言を足す。

### Pattern 4: C++ の薄い殻（auxUp とタイマー）
**What:** `updatePreedit()` の登録中でない側で、`inputPanel.reset()` の後に auxUp を足す。タイマーは `syncGuideTimer()` の1か所で武装／破棄する。
**Example:**
```cpp
// Source: scratch 実測済み（隔離 fcitx5 で 30.0秒の打鍵なし消去・再武装・IC 破棄・登録中の期限切れ・Preedit 無し capability を確認）。
// sekka.h（SekkaState の private）
//   void syncGuideTimer();
//   bool guideShown_ = false;
//   std::unique_ptr<EventSourceTime> guideTimer_;
// 先頭の include に <fcitx-utils/event.h> と <memory>（sekka.h:9-10 の <string>/<vector> の並び）。

// ~SekkaState(): 先頭で guideTimer_.reset();   （sekka.cpp:67）

// updatePreedit():
//   登録中の分岐（sekka.cpp:224）:  guideShown_ = false;  を updateRegistrationPanel() の前に足す。
//   登録中でない側、attachCandidateList() の後・ic_.updatePreedit() の前:
char *guideStr = sekka_context_get_guide(ctx_);
std::string guide(guideStr ? guideStr : "");
if (guideStr) { sekka_free_string(guideStr); }
guideShown_ = !guide.empty();
if (guideShown_) {
    Text auxUpText;
    auxUpText.append(guide);
    ic_.inputPanel().setAuxUp(auxUpText);   // Preedit capability の有無で分けない（下の Pitfall 6）
}

void SekkaState::syncGuideTimer() {
    int remainingMs = ctx_ ? sekka_context_guide_remaining_ms(ctx_) : 0;
    if (remainingMs <= 0) { guideTimer_.reset(); return; }
    const uint64_t usec = static_cast<uint64_t>(remainingMs) * 1000;
    if (guideTimer_) {
        guideTimer_->setTime(now(CLOCK_MONOTONIC) + usec);   // setNextInterval は 5.1.16 で確認、下限 5.1.13 では未確認 → setTime
        guideTimer_->setOneShot();
        return;
    }
    guideTimer_ = engine_->instance()->eventLoop().addTimeEvent(
        CLOCK_MONOTONIC, now(CLOCK_MONOTONIC) + usec, /*accuracy=*/1,
        [this](EventSourceTime *, uint64_t) {
            if (guideShown_) { updatePreedit(); }   // 登録中・選び直し中などガイドが出ていないときは何もしない
            return true;                            // false は sd-event に -1 として渡り、ソースが無効化される
        });
    guideTimer_->setOneShot();                      // sd-event の既定は ONESHOT だが、libuv 実装でも同じとは限らないので明示
}
// keyEvent(): 関数の最後（`if (consumed) { … }` の外、sekka.cpp:183 の閉じ括弧の後）に syncGuideTimer();
// reset():    sekka_context_reset の後（sekka.cpp:211 の `}` の後）に  guideShown_ = false;  syncGuideTimer();
```
**ポイント:** `keyEvent()` の末尾の `syncGuideTimer()` は未消費のキー（バッファが空のときの Ctrl-G、素通しの Ctrl-J）でも走る。D-230（素通しの Ctrl-J も窓を開く）と D-231（素通しの Ctrl-G も止める）はどちらも `consumed == 0` のキーが対象なので、`if (consumed)` の外に置くのが必須。

### Anti-Patterns to Avoid
- **期限の定数 30 を C++ にも書く:** 真実が2か所になり、境目がずれる。C++ は `sekka_context_guide_remaining_ms` が返した時間だけ待つ。
- **ガイドの有無を C++ で判定する（`preedit` が空かどうか等）:** 条件（Input・`last_commit` 無し・登録無し・`/` だけなら出さない）は libsekka の `guide_text_at` に1か所。C++ は非空なら出すだけ。
- **`std::mem::replace` で `romaji_buffer` を一時的に差し替える:** `&mut self` になり、途中で戻し忘れるとバッファが壊れる。引数化（Pattern 2）。
- **Esc／`q` で `stop_guide()` を呼ぶ:** D-231 が止めるキーを Ctrl-G に絞っている。`dispatch_input`／`handle_selecting_key` 側に足さず、capi の入口の1か所だけにする。
- **タイマーのコールバックの中で自分のタイマーを `reset()`（破棄）する:** fcitx5 の `TimeEventCallback` は `callback_` を `shared_ptr` ごとコピーしてから呼ぶが、sd-event のソースを自分のコールバックの中で unref する形は避ける。破棄は次の `syncGuideTimer()`（`remaining == 0`）に任せる。実測では発火後も `guideTimer_` は無効状態で残り、次の Ctrl-J で `setTime`＋`setOneShot` により再武装できた。
- **登録パネルを触る:** `updateRegistrationPanel()` は無変更。`guideShown_ = false` を足すのは `updatePreedit()` の分岐側だけ。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| ガイドの中身（第1候補） | 別の候補計算・簡易辞書引き | 既存の `build_candidate_list`（引数化した `build_candidate_list_for`） | 学習順位・あいまい・数字・記号・大文字小文字の分岐が全部入っている。別実装は Ctrl-J と食い違う（D-232 違反） |
| 30秒後に消す | 別スレッド・`sleep`・独自の poll ループ | fcitx5 の `EventLoop::addTimeEvent`（`Instance::eventLoop()`） | event loop の上で IC と同じスレッドで動き、`SekkaState` の寿命に結びつけられる |
| 残り時間の計算 | C++ で `clock_gettime` を直接引いて期限と比べる | libsekka の `sekka_context_guide_remaining_ms` | 期限の真実を1か所にし、単体テストで時計を差し替えられる |
| 登録中のガイド抑止 | C++ 側の `if (registering)` を増やす | `updatePreedit()` が登録中は `updateRegistrationPanel()` へ全部任せる既存の分岐 | 既に D-170 の auxUp を完全に持っている。ガイドの追加は登録中でない側だけ |
| 隔離 fcitx5 の起動 | 自前の `fcitx5` 起動 | `sekka_session_factory`（conftest.py:1045） | 隔離 HOME・隔離 DBus・鮮度検査（`sekka_addon_fresh`）が入っている。実デスクトップの fcitx5 に触れない |
| auxUp を読む | 新しい DBus ヘルパーを `dbus_helpers.py` に足す | `UpdateClientSideUI` の `sig.body[2]`（`a(si)`）を `"".join(text for text, _flag in …)` で連結 | `test_word_registration.py:84-93` の前例。`candidates_from_client_side_ui`（dbus_helpers.py:322-334）が body の並びを文書化している。ヘルパーは新規テストファイルの中に置く（conftest・dbus_helpers は変えない） |

**Key insight:** ガイドは新しい変換機能ではなく、既存の Ctrl-J の第1候補を「期限つきで」覗き見る機能。計算は既存関数、時間は libsekka の `Instant`、画面は auxUp（登録のプロンプトと同じ位置）、消す役は fcitx5 の time event と、それぞれ既にあるものを使う。

## Runtime State Inventory

> rename／migration ではないが、状態を足すフェーズなので5分類を明示する。

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — 期限は `SekkaContext` のメモリ上の `Option<Instant>` だけ。ユーザー辞書・学習・設定ファイルには何も書かない（ガイドの計算は `&self` の読み取りだけで、`flush_last_commit` の学習記録を呼ばない）。`GUIDE_WINDOW` は定数で `sekka.conf` に項目を足さない | なし |
| Live service config | None — 設定項目・トグルを足さない（モードレス優先、Out of Scope）。fcitx5 の addon 設定・inputmethod 設定は無変更 | なし |
| OS-registered state | None — タイマーは fcitx5 プロセスの event loop 内の time event で、OS への登録（systemd timer 等）は無い | なし |
| Secrets/env vars | None — 時計の差し替え口を環境変数にしない（D-233 の退けた案b） | なし |
| Build artifacts / installed packages | `.sekka-prefix` の `libsekka.so`／`sekka.so` は `libsekka/src`・`fcitx5-sekka/src` の編集後に古くなる。E2E の `sekka_addon_fresh` がこれを弾く（`e2e/conftest.py` が `libsekka/src` の `**/*.rs` と `fcitx5-sekka/src` の全ファイルの mtime を監視）。`fcitx5-sekka/build` の ctest は `sekka.h` と `libsekka.so`（pkg-config `sekka`）にリンクする | ゲートは必ず `workflow.build_command` を先に走らせる。cbindgen の生成ヘッダは git 管理外 |

## Common Pitfalls

### Pitfall 1: `inputPanel.reset()` が auxUp を消す（ガイドを reset の前に置くと出ない）
**What goes wrong:** `updatePreedit()` は先頭で `inputPanel.reset()` を呼ぶ（sekka.cpp:232）。ガイドをその前に `setAuxUp` すると消える。
**How to avoid:** `reset()` の後、`ic_.updatePreedit()` の前（`attachCandidateList()` の直後）に置く。`SekkaState::reset()` も `inputPanel().reset()` を呼ぶので、`guideShown_ = false` を同時に落とす。
**Warning signs:** 打鍵しても auxUp が空のまま（`UpdateClientSideUI` の body[2] が空）。

### Pitfall 2: 素通しのキーは `if (consumed)` の中に入らない
**What goes wrong:** D-230 の「バッファも変換結果も無いときの Ctrl-J（`sekka_context_trigger` が 0）」と D-231 の「何も無いときの Ctrl-G（素通し）」は `consumed == 0`。`syncGuideTimer()` を `if (consumed)` の中に置くと、素通しの Ctrl-J ではタイマーが武装されず（30秒で消えない）、素通しの Ctrl-G ではタイマーが残る。
**Why it happens:** `keyEvent` は `consumed` のときだけ `checkAndCommit()`／`updatePreedit()` を呼ぶ（sekka.cpp:155-183）。
**How to avoid:** `syncGuideTimer()` を関数の最後に置く。libsekka 側は `sekka_context_trigger` の先頭（消費前）と `sekka_context_process_key_event` の入口（修飾キー判定の直後）にフックするので、素通しでも期限は更新される（C ABI 統合テストで実測: 素通しの `sekka_context_trigger` は 0 を返しつつ `guide_remaining_ms` が約30000、素通しの Ctrl-G は 0 を返しつつ `guide_remaining_ms` が 0 になる）。
**Warning signs:** 最初の Ctrl-J（バッファ空）の後に打っても `[…]` が出ない／Ctrl-G 後も30秒に消える信号が来る。

### Pitfall 3: 期限の更新が登録中の分岐の後ろにあると、登録内側の Ctrl-J が窓を延ばさない
**What goes wrong:** `sekka_context_trigger` は登録中なら早期 return する（capi.rs:1504-1508）。`extend_guide()` をその後に置くと D-230 の「単語登録の内側での Ctrl-J」の行が欠ける。
**How to avoid:** `ctx.forward_key = false;`（:1500）の直後に置く。
**確認:** 統合テストで、登録に入った後に `sekka_context_trigger` を呼び、`guide_remaining_ms` が直前より大きくなる（`sleep` を数十 ms 挟む）ことで見る。

### Pitfall 4: `finalize_for_reset` だけでは窓は閉じない
**What goes wrong:** D-15（IM 切替・明示リセット）は C++ で `sekka_context_finalize_for_reset` → `checkAndCommit` → `sekka_context_reset` の順（sekka.cpp:206-210）。libsekka の `finalize_for_reset` は期限に触らない（実測: 呼んだ直後も `guide_remaining_ms > 0`）。窓を閉じるのは直後の `sekka_context_reset` → `SekkaContext::reset()`。
**How to avoid:** `reset()` の末尾に `guide_deadline = None` を足す1か所だけで足りる。`finalize_for_reset` や `confirm()` に足さない。`sekka_context_set_dictionaries`（capi.rs:1115 `ctx.ctx.reset();`）も `reset()` を通るので、設定保存による辞書の再読み込み（`reloadDictionaries`）でも窓は閉じる（D-231 の「明示リセット」と同じ扱いで問題ない）。`SekkaContext::reset()` の本番の呼び出しは capi.rs:647（`sekka_context_reset`）と :1115（`sekka_context_set_dictionaries`）の2か所だけ（grep で確認）。
**Warning signs:** IM 切替の直後に打つとガイドが出る。

### Pitfall 5: タイマーの `accuracy` と戻り値
**What goes wrong:** `addTimeEvent(clock, usec, accuracy, cb)` の `accuracy` に 0 を渡すと sd-event の既定 250ms まで遅れうる。コールバックが `false` を返すと fcitx5 の sd-event ラッパーが `-1` を返す（ソースが無効化される）。
**How to avoid:** `accuracy = 1`（µs）、コールバックは常に `return true`。`usec` は**絶対時刻**（`now(CLOCK_MONOTONIC) + 相対`）。
**根拠:** `[CITED: man sd_event_add_time(3)（ローカルの man）]` "Use 0 to select the default accuracy (250ms). Use 1μs for maximum accuracy."／"By default, the timer will elapse once (SD_EVENT_ONESHOT)"／"If the handler function returns a negative error code, it will either be disabled after the invocation, … or it will cause the loop to terminate". fcitx5 の `TimeEventCallback` が `result ? 0 : -1` を返すことは `[CITED: fcitx5 5.1.16 src/lib/fcitx-utils/event_sdevent.cpp]`（WebFetch で確認）。

### Pitfall 6: `CapabilityFlag::Preedit` の有無で auxUp の組み方を変える必要は無い
**What goes wrong:** CONTEXT の Claude's Discretion は「Preedit が無いときの auxUp の組み方を `updateRegistrationPanel` の分岐にそろえる」とするが、登録パネルが分岐する理由は「client preedit に読みを置けない」からで、ガイドの auxUp は preedit と独立。
**実測:** `SetCapability` を `CAP_CLIENT_SIDE_INPUT_PANEL` だけ（Preedit 無し）にしても、`Nihongo` を打つと `UpdateClientSideUI` の body[0]（panel の preedit）が `Nihongo`、body[2]（auxUp）が `[日本語]` で、`UpdateFormattedPreedit` は出ない。分岐は不要。
**How to avoid:** `setAuxUp` を capability の分岐の外で1回だけ呼ぶ。

### Pitfall 7: `drain_all` の `hard_timeout`（5秒）と31秒の待ち
**What goes wrong:** 31秒のテストで `drain_all(...)` に長い待ちを任せると、`hard_timeout` や `settle` の枠に当たる。
**How to avoid:** 長い待ちは自前のループ（`conn.recv_messages(timeout=0.2)` を締切まで回し、`queue` から `UpdateClientSideUI` の `body[2]` が空のものを探す）で行い、基準時刻は Ctrl-J を送った直後の `time.monotonic()` にする。下の Code Examples に実測済みの骨格を載せる。実測では発火は Ctrl-J の30.0秒後で、同じ瞬間に `UpdateFormattedPreedit` と `UpdateClientSideUI`（body[2] = ''）の両方が届いた。

### Pitfall 8: 小文字 `nihongo`／大文字 `Nihongo` の表記（Phase 15 から続く）
GUIDE-01 の例（`Nihongo` → [日本語]、`nihongo` → [にほんご]）は現行仕様のとおりで、そのままテストにできる（scratch で両方確認）。Phase 15 の `Linux/nihongo` のような曖昧な書き方を持ち込まない。

### Pitfall 9: 「Ctrl-G」の修飾キーの条件
`handle_registration_key` と `handle_selecting_key` は `!other`（Alt／Super 無し）を見て Ctrl-G を取消にする（capi.rs:519-522 `let ctrl_g = ctrl && ctrl_letter(keysym, b'g'); if !other && (esc || ctrl_g)`）。ガイドの停止も同じ条件（Ctrl あり・Alt／Super なし）に揃えた。Ctrl+Alt+G は既存でも取消にならず「その他のキー」として転送されるので、ガイドも止めない。これは判断であって要件の文面には無い（`[ASSUMED]` A2）。

### Pitfall 10: 発火と描画の競合（期限直前に計算したガイドが残る）
期限の数百 µs 前に `updatePreedit()` が非空のガイドを出し、直後の `syncGuideTimer()` で残りが 0 になっていると、タイマーが武装されずにガイドが次の打鍵まで残る。ごく狭い窓だが、`syncGuideTimer()` の「残り 0 以下」の枝で `if (guideShown_) { updatePreedit(); }` を足すと閉じる（Ctrl-G・リセットの経路ではその時点で `guideShown_` は既に false なので害は無い）。scratch では未実装・未測定の設計上の推論（`[ASSUMED]` A3）。足すなら E2E で退行が無いことを確かめる。

## Code Examples

### CONFIRMED 表: CONTEXT.md／依頼文の主張を実コードと実測で確かめた結果

読んだ箇所は `[VERIFIED: ファイル:行]`（引用付き）、scratch で実行して確かめたものは「実測」と書く。

| 主張 | 結果 | 根拠 |
|---|---|---|
| C++ は Ctrl-G を含め、リリースと修飾キー単独以外を全部 libsekka に渡す（素通しの Ctrl-G も libsekka に届く） | **CONFIRMED** | `[VERIFIED: fcitx5-sekka/src/sekka.cpp:80, 88, 148-153]` 早期 return は `if (event.isRelease()) { return; }` と `if (key.isModifier()) { return; }` だけ。トリガーでなければ `consumed = sekka_context_process_key_event(ctx_, keysym, modifiers, 0);`。実測: バッファ空の Ctrl-G は `sekka_context_process_key_event` が 0 を返しつつ窓を閉じる |
| トリガーキーは消費の有無に関係なく `sekka_context_trigger` に届く | **CONFIRMED** | `[VERIFIED: fcitx5-sekka/src/sekka.cpp:148-149]` `if (key.normalize().checkKeyList(normalizedTriggerKeys)) { consumed = sekka_context_trigger(ctx_);`。素通しのとき `sekka_context_trigger` は 0 を返す（実測: バッファ空の Ctrl-J は handled=False でも窓が開く） |
| `SekkaContext::reset()` は focus out／IM 切替／明示リセットの全部が通る | **CONFIRMED** | `[VERIFIED: fcitx5-sekka/src/sekka.cpp:205-211]` `if (commitPending) { sekka_context_finalize_for_reset(ctx_); checkAndCommit(); } sekka_context_reset(ctx_);`。`[VERIFIED: libsekka/src/capi.rs:647, 1115]` `ctx.ctx.reset();`（`sekka_context_reset`・`sekka_context_set_dictionaries`）。`engine` 側は `activate`（:375 `state->reset(false)`）・`deactivate`（:391 `state->reset(commitPendingOnDeactivate(event.type()))`）・`reset`（:417 `state->reset(true)`）・`reloadDictionaries`（:489 `state->reset(true)`）。実測（E2E）: FocusOut → FocusIn 後の打鍵でガイド無し |
| 登録中は `updatePreedit()` が全部 `updateRegistrationPanel()` に任せる | **CONFIRMED** | `[VERIFIED: fcitx5-sekka/src/sekka.cpp:224-227]` `if (sekka_context_is_registering(ctx_)) { updateRegistrationPanel(); return; }`。実測: 登録中の打鍵（`Seki`）でも auxUp は `登録 `、期限が切れる瞬間にも信号は出ず、その後の打鍵でも `登録 ` |
| 登録中は top-level の `last_commit`／`state` が凍結されていて、そこから出るガイドは無い | **CONFIRMED** | `[VERIFIED: libsekka/src/context.rs:302-310 のコメント]` "while Some, this context's own `last_commit`, `state`, … are frozen at the moment Ctrl-R was pressed"。ガイドは top-level の `romaji_buffer` しか見ず、内側の段のバッファは見ない。`registration.is_some()` の判定は二重の安全策 |
| `build_candidate_list` は副作用が無い | **CONFIRMED** | `[VERIFIED: libsekka/src/context.rs:1326]` `fn build_candidate_list(&self) -> (Vec<Candidate>, String)`。学習の記録は `flush_last_commit`（:619）にしか無い。実測: ガイドを出した後に Ctrl-J しても結果が変わらない |
| 期限を top-level の `SekkaContext` に持てば、内側の段（`RegistrationSession.inner`）は影響を受けない | **CONFIRMED** | `[VERIFIED: libsekka/src/context.rs:339-353]` 内側は `SekkaContext` だが `begin_registration` が `SekkaContext::new()` で作る（`guide_deadline` は `None`）。Ctrl-J の延長は `sekka_context_trigger` が top-level の `ctx.ctx` に対して呼ぶ |
| 「E2E 全体を30秒の窓の中で速く回せる」 | **CONFIRMED** | `sekka_session_factory` は1テストにつき1回だけ起動する（conftest.py:1075-1086）ので、窓は各テスト内の最初の Ctrl-J から始まる。通常の1テストは数秒（実測: 基本動作と登録・`/` の probe 2本の合計が 6.5秒、Preedit 無し capability の probe 1本は 0.42秒）で30秒に届かない |
| 実デスクトップと同じ描画経路で、キーイベント外の `updateUserInterface` も届く | **CONFIRMED（DBus フロントエンド）／UAT 待ち（classicui）** | 実測: タイマーから `updatePreedit()` を呼んだだけで `UpdateFormattedPreedit` と `UpdateClientSideUI` の両方が DBus に出た。`inputcontext.h:212-213` `void updateUserInterface(UserInterfaceComponent component, bool immediate = false);` は非即時（`UserInterfaceManager::update` が貯めて `flush()` で配る）だが、event loop 上で flush された（`[CITED: fcitx5 5.1.16 src/lib/fcitx/userinterfacemanager.cpp]`）。classicui の見え方は UAT |

### fcitx5 5.1.16 の time event API（ヘッダを読んだ）

`[VERIFIED: /nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/event.h:50-52]`
```
    FCITX_NODISCARD std::unique_ptr<EventSourceTime>
    addTimeEvent(clockid_t clock, uint64_t usec, uint64_t accuracy,
                 TimeCallback callback);
```
`[VERIFIED: …/eventloopinterface.h:56-63, 82, 85]`
```
struct FCITXUTILS_EXPORT EventSourceTime : public EventSource {
    virtual void setNextInterval(uint64_t time);
    FCITX_NODISCARD virtual uint64_t time() const = 0;
    virtual void setTime(uint64_t time) = 0;
    …
using TimeCallback = std::function<bool(EventSourceTime *, uint64_t usec)>;
FCITXUTILS_EXPORT uint64_t now(clockid_t clock);
```
`[VERIFIED: …/Core/fcitx/instance.h:157]` `EventLoop &eventLoop();`（`SekkaEngine::instance()` は `fcitx5-sekka/src/sekka.h:185` `Instance *instance() { return instance_; }`）。この環境の fcitx5 は sd-event バックエンド（`ldd lib/libFcitx5Utils.so` に `libsystemd.so.0`）。`EventSource` の `setEnabled`／`setOneShot`／`isOneShot` は `eventloopinterface.h` にある。

- **再武装:** 発火した1回きりのソースは無効状態で残る。`setTime(now(CLOCK_MONOTONIC) + usec)` ＋ `setOneShot()` で再武装できる（実測: 3秒窓の scratch ビルドで、1.5秒後の Ctrl-J で期限が延び（最初のトリガーから4.6秒後に消去）、発火後の次の Ctrl-J でも再び鳴った）。
- **取り消し:** `std::unique_ptr<EventSourceTime>` を `reset()` するだけ（sd-event のラッパーのデストラクタが `SD_EVENT_OFF` にして userdata を消す、`[CITED: event_sdevent.cpp]`）。`~SekkaState` で先頭に `guideTimer_.reset()`。実測: タイマー武装中の IC を `DestroyIC` で破棄して窓の時間を超えて待っても fcitx5 は落ちず、ログに ERROR 行も無い。
- **コールバックの IC 触り:** `SekkaState` は IC の `InputContextProperty` で、タイマーは `SekkaState` のメンバ。`~SekkaState` が先にタイマーを破棄するので、コールバックが破棄後の IC に届くことは無い。コールバックは focus を持たない IC では武装されない（focus out → `reset(false)` → 窓が閉じてタイマー破棄）。

### E2E: auxUp を読む・31秒待つ（scratch で実測した骨格）

```python
# Source: scratch 実測（隔離 fcitx5）。ヘルパーは新規 e2e/test_realtime_guide.py の中に置く。
import time
from jeepney import HeaderFields
from dbus_helpers import CONTROL, KEYSYM, drain_all, process_key, send_text

def _テキスト(segments):            # a(si) のテキスト部分の連結（test_word_registration.py:84-93 と同じ）
    return "".join(text for text, _flag in segments)

def _aux(step):                     # 最後の UpdateClientSideUI の auxUp(body[2])、無ければ None
    sigs = step.get("UpdateClientSideUI")
    return _テキスト(sigs[-1].body[2]) if sigs else None

CJ = (KEYSYM["j"], CONTROL)         # Ctrl-J。Ctrl-G は (KEYSYM["g"], CONTROL)

def _待って消えるのを見る(session, 基準時刻, 上限):
    """打鍵なしで UpdateClientSideUI(auxUp='') が届くまでの秒数。届かなければ None。"""
    end = time.monotonic() + 上限
    while time.monotonic() < end:
        try:
            session.conn.recv_messages(timeout=0.2)
        except TimeoutError:
            continue
        for sig in list(session.queue):
            if sig.header.fields.get(HeaderFields.member) == "UpdateClientSideUI" and _テキスト(sig.body[2]) == "":
                session.queue.clear()
                return time.monotonic() - 基準時刻
        session.queue.clear()
    return None

# 31秒の1本（D-229/D-233）: 最初の Ctrl-J は素通し(handled=False)で窓を開く。
#   handled = process_key(conn, addr, *CJ[:1], state=CONTROL); t0 = time.monotonic()
#   send_text(…, "Nihongo") → drain_all → _aux(step) == "[日本語]"
#   elapsed = _待って消えるのを見る(session, t0, 上限=31.5)   # 実測 30.0 秒
#   assert 29.5 <= elapsed <= 31.0
#   send_text(…, "o") → drain_all → _aux(step) == ""   # 窓が終わった後はガイドが出ない
```
`FocusOut` の E2E は `ClientUnfocusCommit`（1<<5）を `SetCapability` に足す（`test_word_registration.py:32-43` の前例）。ガイドの消去そのものを FocusOut の信号で見るのではなく、`FocusIn` 後に打鍵して auxUp が空であることを見る（実測で確認）。

### 打鍵ごとの遅れの計測（GUIDE-05。実測した形）

```python
# Source: scratch 実測（フル辞書 36.6MB、隔離 fcitx5）。
def _key_latency(conn, addr, queue, ch):
    queue.clear()
    t0 = time.perf_counter()
    process_key(conn, addr, KEYSYM.get(ch, ord(ch)))
    drain_until(conn, queue, "UpdateClientSideUI", timeout=2.0)   # UpdateFormattedPreedit ではなく、auxUp を載せる側の信号
    return (time.perf_counter() - t0) * 1000.0
# ガイド無し（Ctrl-J 前）と有り（Ctrl-J で窓を開いた後）で同じ語を12回ずつ打ち、先頭2回を捨てて中央値・最大を print する。
```
実測（`Nihongo`／`Kanji`／`kyouhaiitenkidesune`、1打鍵ごと）:

| 語 | ガイド無し 中央値 / 最大 | ガイド有り 中央値 / 最大 | n |
|---|---|---|---|
| Nihongo | 0.16ms / 0.44ms | 0.69ms / 2.57ms | 70 |
| Kanji | 0.19ms / 0.45ms | 2.00ms / 3.53ms | 50 |
| kyouhaiitenkidesune | 0.14ms / 0.45ms | 0.53ms / 1.81ms | 190 |

ライブラリ内のガイド計算（`sekka_context_get_guide` のみ、release、フル辞書、440打鍵。`Nihongo`・`Kanji`・`kaNji`・`kyouhaiitenkidesune`・70文字の長い入力・40桁の数字・記号の連続・`xqzj…` を含む）は 中央値 53µs・p90 423µs・p99 1787µs・最大 1957µs。最悪は `ka`／`Ka`／`kan`／`ko`／`n` のようなあいまい候補の多い短い入力で、Ctrl-J の同じ入力と同じコスト。Ctrl-J そのものの計測は既存の `test_full_dict_latency.py` が担当（実測は上の GUIDE-05 の行）。

### C ABI 統合テストの骨格（`libsekka/tests/realtime_guide.rs`）

`libsekka/tests/slash_separator.rs` の `Session`（C ABI 駆動。`press`／`typ`／`trigger`／`reset`／`preedit`）をそのまま流用し、`guide()` と `remaining_ms()` を足す。実測した断言の例:
```rust
// Source: scratch で緑
assert_eq!(unsafe { sekka_context_trigger(ctx) }, 0);                   // バッファ空: 素通し(0)でも窓が開く
let ms = unsafe { sekka_context_guide_remaining_ms(ctx) };
assert!(ms > 29_000 && ms <= 30_001);
key(ctx, 'k' as u32, 0); key(ctx, 'a' as u32, 0);
assert_eq!(guide(ctx), "[か]");
assert_eq!(key(ctx, 'G' as u32, 4), 1);                                 // Ctrl-G(バッファあり): 確定＋転送。窓は閉じる
assert_eq!(unsafe { sekka_context_guide_remaining_ms(ctx) }, 0);
assert_eq!(key(ctx, 'G' as u32, 4), 0);                                 // バッファ空の Ctrl-G は未消費。それでも窓は閉じる
// Esc(0xFF1B)／q は窓を閉じない。選び直し中の Ctrl-G は閉じる。sekka_context_reset は閉じ、finalize_for_reset だけでは閉じない。
assert!(unsafe { sekka_context_get_guide(std::ptr::null_mut()) }.is_null());   // NULL 安全
assert_eq!(unsafe { sekka_context_guide_remaining_ms(std::ptr::null_mut()) }, 0);
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| ガイドは無い。第1候補は Ctrl-J を押して初めて見える | 最後の Ctrl-J から30秒、打つたびに auxUp に `[第1候補]` | Phase 16（GUIDE-01〜05） | 入力パネルの1行目に、本家の Emacs オーバーレイ相当を出す |
| 本家は0.2秒ごとのタイマーで残り回数を数える（`sekka.el:863`・`:1085-1093`） | 1回きりのタイマーを30秒後に1回だけ鳴らす | Phase 16（D-229） | ポーリングが無いので静止中は CPU を使わない |

**Deprecated/outdated:** なし。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | 5.1.13（`CMakeLists.txt` の `find_package(Fcitx5Core 5.1.13 REQUIRED)`）に `EventSourceTime::setNextInterval` が有るかは未確認（5.1.16 のヘッダでは確認）。`setTime` を使えば古い版でも通る前提で `setTime(now(CLOCK_MONOTONIC) + usec)` を推奨した | Standard Stack／Pattern 4 | 下限版で `setNextInterval` が無いと、ビルドが通らない。`setTime` なら影響なし |
| A2 | Ctrl-G の停止条件を「Ctrl あり・Alt／Super なし」にした（既存の取消の条件 `!other` に揃えた）。Ctrl+Alt+G は止めない | Pitfall 9 | 利用者が Ctrl+Alt+G を押しても窓は閉じない。要件の文面（"Ctrl-G"）の範囲内のはずだが、ユーザー確認は取っていない |
| A3 | 期限直前の競合（Pitfall 10）の閉じ方 `if (guideShown_) updatePreedit();` は設計上の推論で、scratch では未実装・未測定 | Pitfall 10 | 足さなければ数百 µs の窓でガイドが次の打鍵まで残りうる（害は小）。足す場合は E2E で退行が無いことを確かめる |
| A4 | `Instant`（Rust）と `now(CLOCK_MONOTONIC)`（fcitx5）が同じ時計で、サスペンド等でも食い違わない | Standard Stack | 食い違っても「期限後は libsekka が空にする」「残りミリ秒は切り上げ」なので、ガイドが期限後に出ることは無い。ずれは消去の描画が少し遅れるだけ |
| A5 | libuv バックエンドの fcitx5 では time event が既定で1回きりとは限らない（sd-event では man で確認済み）。`setOneShot()` を作成直後にも呼ぶ形を推奨した | Pattern 4 | 呼ばなくても sd-event（この環境）では動く（実測）。libuv ビルドの利用者向けの安全策 |
| A6 | `.claude/skills/`・`.agents/skills/` は無い | Project Constraints | 依頼文の明言に従った。あれば skill のパターンに従う |
| A7 | 実 classicui が auxUp だけのポップアップ（候補無し・panel の preedit 無し）を正しく描くか | Open Questions／UAT | 登録のプロンプト（auxUp ＋ preedit ＋ 候補）は実機 UAT 済み（`10-D170-UAT.md` U1 等）だが、auxUp だけの描画は未確認。UAT の M1 で見る |

## Open Questions

1. **実 classicui（Hyprland）で、client preedit ＋ auxUp だけのとき、ポップアップがどう見えるか**
   - What we know: DBus フロントエンドでは `UpdateClientSideUI` の body[2] に `[日本語]` が載る（実測）。登録のプロンプトの auxUp は D-170 の UAT で classicui に描かれることを確認済み（`.planning/milestones/v1.3-phases/10-word-registration/10-D170-UAT.md` U1）。
   - What's unclear: 候補も panel preedit も無く auxUp だけのときに classicui が窓を出すか、位置・見た目。
   - Recommendation: 目視 UAT で確かめる（TEST-08）。UAT の確認表の最初の行に置く。出ない場合は設計の見直し（Out of Scope の「候補窓や preedit に出す」には戻れないので、その場合はユーザー判断）。

2. **README（日英）に書くか**
   - What we know: `fcitx5-sekka/README.md`／`README.en.md` の「操作」節は v1.3 の単語登録・Alt 素通しにも触れていない。`/` 区切り（Phase 15）も書かれていない。要件に DOC は無い。
   - Recommendation: 書くなら Phase 16 だけが1回、`/` 区切りとリアルタイムガイドをまとめて「操作」節に短く足す（日英同時）。書かない場合は VERIFICATION 本文にその理由を書く。どちらでもゲートには影響しない。ユーザーの裁量なので plan-phase で決める。

3. **GUIDE-05 の「記録」の形**
   - What we know: 既存の `test_full_dict_latency.py` は `print` で標準出力に出し、SUMMARY に転記する形（SC5 の前例）。
   - Recommendation: 新規テストで中央値・最大値を `print`（`[GUIDE-05] …`）し、assert は予算 100ms（`LATENCY_BUDGET_MS`）だけ。SUMMARY／VERIFICATION に実測値を転記する。ファイルへの出力・record_only マーカーは使わない（`record_only` は「合否に含めない」テスト用で、ここは合否に含める）。

4. **`finalize_for_reset` 後・`reset` 前の中間状態**
   - What we know: C++ は必ず続けて `sekka_context_reset` を呼ぶ（sekka.cpp:206-211）ので、窓は閉じる。
   - Recommendation: 対応不要。`finalize_for_reset` 単独で窓が閉じないことを統合テストで固定しておくと、将来 `finalize_for_reset` だけ呼ぶ経路が増えたときに気づける（任意）。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo / rustc | 単体・統合テスト、ビルド | ✓ | 1.96.0-nightly 系（`/nix/store/…-rust-mixed/bin/cargo`。scratch で `build/test/clippy/fmt` を実行） | — |
| cargo-c（`cargo cinstall`） | `workflow.build_command` | ✓ | scratch コピーの `build_command` が exit=0 | — |
| cmake / ctest / g++ | C++ のビルドと ctest | ✓ | cmake 4.1.2、g++ 15.2.0（scratch で 80/80 緑） | — |
| pytest ＋ jeepney | E2E | ✓ | python3.13 環境の pytest（scratch で全件実行） | — |
| fcitx5（隔離 E2E 用バイナリ） | E2E | ✓ | 5.1.16（`pkg-config --modversion Fcitx5Core`）。起動は `sekka_session_factory` 任せ | — |
| SKK-JISYO.L（フル辞書のソース） | GUIDE-05 の遅延計測 | ✓ | `/nix/store/4f2hd789gdqxgalc897xppj7fy0anj9n-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`（sha256 `c791f578…2967e40` が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake:32` の期待値と一致）。`fulldict_db` が自動で探す | 見つからなければ `fulldict` マーカーのテストは skip（D-81） |
| 実 Hyprland ＋ 隔離 fcitx5（目視 UAT） | TEST-08 の目視 | ✓（ユーザー環境） | `.planning/milestones/v1.2-phases/09-backspace/uat/{setup,start,app,stop,common}.sh`、実 fcitx5 は `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service` でユーザーが止める | UAT を行わないときは判定を `SKIPPED` にして理由を書く（Phase 12 の UAT の前例。ただし TEST-08 は目視 UAT を要件に含むので、SKIPPED は要件を満たさない扱いになる点をユーザーに確認） |

**Missing dependencies with no fallback:** なし
**Missing dependencies with fallback:** なし

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3層: `cargo test`（Rust 単体＋統合）／ `ctest`（GoogleTest、C++ 側の C ABI 契約）／ `pytest`（隔離 DBus E2E） |
| Config file | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）＋ `fcitx5-sekka/test/CMakeLists.txt`、`e2e/pytest.ini`（マーカー `e2e`・`slow`・`fulldict`） |
| Quick run command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test guide)`（単体）／`(cd libsekka && cargo test --test realtime_guide)`（統合） |
| ctest quick | `cd "$(git rev-parse --show-toplevel)" && ctest --test-dir fcitx5-sekka/build -R SekkaGuide --output-on-failure` |
| E2E quick | `cd "$(git rev-parse --show-toplevel)" && (cd e2e && pytest test_realtime_guide.py -q -m "not slow")`（先に `workflow.build_command`。31秒の1本と遅延計測は `slow`） |
| Full suite command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一）`[VERIFIED: .planning/config.json workflow.test_command を読んだ]` |
| E2E の前提 | 先に `workflow.build_command` を実行（`.sekka-prefix` を更新。`sekka_addon_fresh` が古い `.so` を弾く）。scratch コピーで約30〜60秒 |
| 基線（Phase 15 完了時点） | cargo: lib 441・bin 21・統合 `romaji_debt` 3・`slash_separator` 18。ctest 76/76。pytest 214 passed＋1 xfailed（`15-VERIFICATION.md` の記載）。scratch の実測: 候補の変更（probe テスト除く）を当てて cargo lib 444（441＋probe 3）・bin 21・既存統合 3＋18、ctest 76/76（＋新規 4 で 80/80）、pytest 214 passed＋1 xfailed（137.5秒）＝**既存テストに退行無し**（Phase 15 の `/` 区切りと既存の遅延テストを含む） |

### Phase Requirements → Test Map
`context.rs`（以下「単体」。時計の口と private なフィールドに触れる）／`libsekka/tests/realtime_guide.rs`（「統合」。C ABI）／`fcitx5-sekka/test/guide_test.cpp`（「ctest」）／`e2e/test_realtime_guide.py`（「E2E」）。「RED」は実装前に赤くなる（TDD の赤→緑）、「PIN」は意図の固定。

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GUIDE-01 | `Nihongo` → `[日本語]`、`nihongo` → `[にほんご]`、打つたび・BackSpace で更新。14種の入力でガイド＝Ctrl-J 直後の preedit を `[ ]` で包んだもの、ガイド後の Ctrl-J が不変 | 単体 RED ＋ E2E RED | `(cd libsekka && cargo test guide)`／`(cd e2e && pytest test_realtime_guide.py -k 日本語)` | ❌ Wave 0 |
| GUIDE-02 | 一度も Ctrl-J していなければ空。注入時計で 29.999秒は出る・30.000秒と30.001秒は出ない・20秒の Ctrl-J で期限が50秒に延びる。`remaining_ms` は ≤30001 | 単体 RED（境目）＋ 統合 RED（C ABI の範囲）＋ ctest | `(cd libsekka && cargo test guide_window)`／`(cd libsekka && cargo test --test realtime_guide)`／`ctest -R SekkaGuide` | ❌ Wave 0 |
| GUIDE-02（D-230 の各行） | 素通しの Ctrl-J・`/` だけの保留への Ctrl-J・選び直しの Ctrl-J・登録内側の Ctrl-J のそれぞれで `remaining_ms` が直前より大きくなる（`sleep` を数十 ms 挟む） | 統合 RED ＋ E2E（素通し→打鍵でガイドが出る） | 同上 | ❌ Wave 0 |
| GUIDE-02（D-229） | 実時間31秒: 25秒時点でガイド、30.0秒前後に打鍵なしで `UpdateClientSideUI` の body[2] が空、その後の打鍵でガイド無し | E2E RED（`slow`、1本だけ） | `(cd e2e && pytest test_realtime_guide.py -k 30秒 -m slow)` | ❌ Wave 0 |
| GUIDE-03 | Ctrl-G（バッファあり・選び直し中・登録中・何も無いとき）で窓が閉じ、次のトリガーまで出ない。Esc・`q` では閉じない。`reset` で閉じ、`finalize_for_reset` 単独では閉じない。FocusOut→FocusIn・Reset（IM 切替）の後はガイド無し | 統合 RED ＋ E2E RED | `(cd libsekka && cargo test --test realtime_guide)`／`pytest test_realtime_guide.py -k "Ctrl_G or フォーカス or リセット"` | ❌ Wave 0 |
| GUIDE-04 | 第1候補の表示中・選び直し中は空。登録中は auxUp が `登録 `（外側・内側とも）。`/` だけは空、`Linux` `/` `Nihongo` は `[日本語]`、`Z` `/` `/` では空 | 単体 RED ＋ E2E RED（`/` の行は Phase 15 の保留の上） | `(cd libsekka && cargo test guide)`／`pytest test_realtime_guide.py -k "候補表示 or 選び直し or 登録 or スラッシュ"` | ❌ Wave 0 |
| GUIDE-05 | 既存の Ctrl-J の遅延（予算100ms未満）が緑のまま。打鍵ごとの遅れをガイド無し／有りの対で計測して `print` し、assert は予算 | E2E（`slow`＋`fulldict`） | `(cd e2e && pytest test_full_dict_latency.py test_realtime_guide.py -m "slow and fulldict" -s)` | `test_full_dict_latency.py` ✅（変更しない）／`test_realtime_guide.py` ❌ Wave 0 |
| TEST-08 | 上の全部が3層で固定され、目視 UAT（`16-UAT.md`、先頭に `status:`）が記録され、Phase 15 の `slash_separator.rs`・`test_slash_separator.py` が緑のまま | gate ＋ 目視 | Full suite command（`build_command` を先に）＋ UAT | ✅（ゲート）／UAT は ❌ Wave 0 |

**変異に対するテストの強さ（実装時に一度ずつ入れて赤くなることを確かめる観点。scratch では「実装しない状態」＝変更前のコードでの赤は未測定）:** (a) `sekka_context_trigger` の `extend_guide()` を登録中の分岐の後ろに動かす → 登録内側の Ctrl-J の行（統合）が赤。(b) `guide_text_at` の `strip_prefix('/')` を外す → `Linux` `/` `Nihongo` のガイドが `[日本語]` にならず赤（Symbol 分岐の記号候補になる）。(c) `reset()` の `guide_deadline = None` を外す → FocusOut／Reset の行が赤。(d) Ctrl-G のフックを外す → Ctrl-G の各行（特に素通しの行）が赤。(e) `syncGuideTimer()` を `if (consumed)` の中に入れる → 素通しの Ctrl-J の後の31秒テストが赤（打鍵なしに消えない）。(f) `build_candidate_list_for` でなく別関数を呼ぶ → 14種の等価性テストが赤。

### Sampling Rate
- **Per task commit:** `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test guide)`（約5〜30秒）。C++ を触るタスクは `build_command` ＋ `ctest -R SekkaGuide`
- **Per wave merge:** `build_command` → Full suite command（D-165 相当。pytest は scratch で約140秒＋31秒のテスト）
- **Phase gate:** Full suite green before `/gsd-verify-work`（VERIFICATION は `code-review --fix` の後）

### Wave 0 Gaps
- [ ] `libsekka/tests/realtime_guide.rs` — C ABI 駆動（GUIDE-02／03 の C ABI の契約と D-230／D-231 の各行）。`Cargo.toml` の変更は不要
- [ ] `libsekka/src/context.rs` の `#[cfg(test)]` — 注入時計の境目・D-232 の条件・14種の等価性（`MockDictionary` ＋ private フィールドが要るのでここ）
- [ ] `fcitx5-sekka/test/guide_test.cpp` ＋ `fcitx5-sekka/test/CMakeLists.txt` の `add_executable(sekka_test …)` に追加 — `sekka.h` 経由の C ABI 契約（NULL 安全・窓が開く前は空・`[…]` の形・Ctrl-G／reset で `remaining_ms == 0`）。注意: `sekka.cpp` は `sekka_test` にリンクされない（`candidate_list_test.cpp` と同じ事情で `Instance` が要る）ので、タイマーと auxUp の C++ の配線そのものは ctest では見えず E2E が固定する
- [ ] `e2e/test_realtime_guide.py` — GUIDE-01〜05 の E2E（辞書フィクスチャはファイル内、`conftest.py`・`dbus_helpers.py` は変更しない）
- [ ] `.planning/phases/16-realtime-guide/16-UAT.md`（名前は planner が決める） — 先頭に `status:` を持つ形式（Phase 12 の `12-UAT.md` の前例: frontmatter に `status`・`phase`・`source`・`started`・`updated`）
- Framework install: 不要

### 目視 UAT の確認表（案。実 Hyprland ＋ 隔離 fcitx5）
v1.2〜v1.4 と同じ手順（`.planning/milestones/v1.2-phases/09-backspace/uat/` の `setup.sh`／`start.sh`／`app.sh`／`stop.sh`。実デスクトップの fcitx5 設定を書き換えない）。確かめる点:

| ID | 操作 | 期待（classicui での見え方） |
|----|------|------|
| M1 | 起動直後に `Nihongo`（Ctrl-J を押す前） | auxUp に何も出ない |
| M2 | Ctrl-J のあと `Nihongo` | 入力位置は `Nihongo`（下線）、ポップアップの1行目に `[日本語]`。打つたびに更新 |
| M3 | 続けて Ctrl-J（変換）／もう一度 Ctrl-J（選び直し） | 変換中・候補窓の間は `[…]` が出ない |
| M4 | 30秒たつまで何も打たずに待つ | ちょうど30秒の時点で、キーを打たなくても `[…]` が消える |
| M5 | `nih` を打って Ctrl-G | `[…]` が消え、以後 Ctrl-J を押すまで出ない |
| M6 | Ctrl-J ののち、フォーカスを別アプリに移して戻る | ガイドが出ない |
| M7 | `Linux` `/` `Nihongo`／Ctrl-R で登録に入って打つ | `/` の後ろだけが `[日本語]`／登録中は `登録 ` が出て、ガイドは出ない |

### covered_files（ROADMAP の境界。VERIFICATION 用の注意）
入れる: `libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.cpp`・`fcitx5-sekka/src/sekka.h`、新規 `libsekka/tests/realtime_guide.rs`・`fcitx5-sekka/test/guide_test.cpp`（`fcitx5-sekka/test/CMakeLists.txt` の変更を含む）・`e2e/test_realtime_guide.py`、UAT の記録、PLAN／SUMMARY。入れない: `romaji.rs`・`kana_romaji.rs`・`conversion.rs`（Phase 14 の covered_files）、`e2e/conftest.py`・`e2e/dbus_helpers.py`、`e2e/test_full_dict_latency.py`（無変更。触るなら入れる）、`REQUIREMENTS.md`・`ROADMAP.md`・`PROJECT.md`・`STATE.md`・`16-VALIDATION.md`。VERIFICATION の本文で、Phase 15 の `libsekka/tests/slash_separator.rs` と `e2e/test_slash_separator.py` が緑のままであることを確かめる（`/` 区切りの退行が無いこと）。

## Security Domain

> `security_enforcement` は `.planning/config.json` に無い（既定で有効）ので節を置く。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes（既存の範囲） | 入力は keysym（`u32`）。新しい分岐は `ctrl_letter(keysym, b'g')` と修飾キーのビット判定だけ。ガイドの文字列は `CString::new` で NUL を含む場合 `NULL` を返す（既存の `get_preedit`／`get_registration_prompt` と同じ作りで、C++ 側は `guideStr ? guideStr : ""` で受ける）。`strip_prefix('/')` は ASCII の1バイト |
| V6 Cryptography | no | — |

### Known Threat Patterns for Rust ライブラリ＋C++ アドオン（ローカル IME）

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 入力内容（ローマ字・候補・確定文字列）がログに出る | Information Disclosure | ガイドの文字列を `FCITX_DEBUG`／`FCITX_INFO`／`FCITX_WARN` に出さない。`Text`／`std::string` に渡すだけにする（D-102／D-105。`sekka.cpp:278-282` のコメント "The user's input history never reaches a log (D-102/D-105)" と同じ扱い） |
| タイマーのコールバックが破棄済みの `SekkaState`／`InputContext` に触れる（use-after-free） | Denial of Service／Elevation | タイマーは `SekkaState` のメンバ（`std::unique_ptr<EventSourceTime>`）。`~SekkaState` の先頭で `guideTimer_.reset()`（sd-event のラッパーのデストラクタがソースを無効化し userdata を消す）。実測: 武装中の IC を `DestroyIC` しても fcitx5 は落ちない |
| C ABI の panic が FFI を越える | Denial of Service | 新しい2関数とも `catch_unwind(AssertUnwindSafe(…))` で包み、`NULL`／0 を返す（既存の全 `extern "C"` と同じ） |
| 統合テストが C ABI の生ポインタを二重解放・解放後参照する | 内部のメモリ安全性（テストコードの `unsafe`） | `slash_separator.rs` の `Session`（`Drop` で `sekka_context_free` → `sekka_free_dictionary`、`sekka_free_string` で返値を解放）をそのまま流用 |
| E2E が実デスクトップの fcitx5 に触れる | 環境の改ざん | `sekka_session_factory`（隔離 HOME・隔離 DBus）だけを使う。fcitx5 を自分で起動しない。`dbus-run-session` を使わない。目視 UAT は隔離 fcitx5 を実 Hyprland にだけ繋ぎ、実 fcitx5 の設定を書き換えない |
| 窓の時間・時計を差し替える隠し設定（環境変数等）が攻撃面になる | Tampering | 作らない（D-233）。`*_at(now)` は Rust の公開メソッドとしてあるが、C ABI・設定・環境変数には出さない |

この phase は新しい信頼境界を作らない（ネットワーク・ファイル・外部入力の追加が無い）。

## Sources

### Primary (HIGH confidence)
- `libsekka/src/capi.rs`（:14-19 use、:104-122 `is_printable_ascii` 付近、:123-212 `handle_selecting_key`、:297-390 `dispatch_input`、:402-424 `route_key`、:466-561 `handle_registration_key`、:641-649 `sekka_context_reset`、:700-740 `sekka_context_process_key_event`、:1090-1120 `sekka_context_set_dictionaries`、:1337-1415 登録の getter、:1490-1520 `sekka_context_trigger`。すべて Read）
- `libsekka/src/context.rs`（:245-361 `LastCommit`／`SekkaContext`／`RegistrationSession`、:393-475 `process_key`／`commit_raw_romaji`／`commit_and_hold_slash`、:542-572 `backspace`、:619-660 `flush_last_commit`／`reset`、:690-760 登録、:968-996 `registration_prompt`／`registration_word`、:1210-1286 `convert_and_stage`、:1326-1366 `build_candidate_list`、:1469-1480 `build_symbol_candidates`。すべて Read）
- `fcitx5-sekka/src/sekka.cpp`（全文 Read）、`fcitx5-sekka/src/sekka.h`（全文 Read）、`fcitx5-sekka/test/CMakeLists.txt`・`registration_test.cpp`・`basic_test.cpp`・`focus_policy_test.cpp`・`../src/focuspolicy.h`
- fcitx5 5.1.16 のヘッダ: `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/{Utils/fcitx-utils/event.h, Utils/fcitx-utils/eventloopinterface.h, Core/fcitx/instance.h, Core/fcitx/inputcontext.h, Core/fcitx/inputpanel.h, Core/fcitx/userinterfacemanager.h}`
- ローカルの man `sd_event_add_time(3)`（accuracy・ONESHOT・戻り値）
- `e2e/dbus_helpers.py`（全文）、`e2e/conftest.py`（:300-345 SKK-JISYO.L の探索、:458-530 `convert_skk_dictionary`／`fulldict_db`、:969-1105 `SekkaSession`／`_attach_sekka_session`／`sekka_session_factory`）、`e2e/test_full_dict_latency.py`（全文）、`e2e/test_word_registration.py`（:1-165）、`e2e/test_slash_separator.py`（:1-120）、`libsekka/tests/slash_separator.rs`（:1-200）
- `.planning/config.json`、`.planning/ROADMAP.md`（Phase 16 節と covered_files の境界）、`.planning/REQUIREMENTS.md`（GUIDE-01〜05・TEST-08）、`.planning/PROJECT.md`、`.planning/STATE.md`、`.planning/phases/15-slash-separator/15-RESEARCH.md`・`15-VERIFICATION.md`（基線の件数）、`.planning/milestones/v1.4-phases/12-mru/12-UAT.md`・`v1.3-phases/10-word-registration/10-D170-UAT.md`（UAT の形式）
- scratch での実測（リポジトリ外 `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/0b7e7a8d-38a1-432d-9680-6caa6607ab10/scratchpad/research-16/`）: 候補の変更を当てた `repo-copy/` で `build_command`（exit=0）→ 既存の3層ゲート（cargo 全緑、ctest 76/76（新規 4 を足して 80/80）、pytest 214 passed＋1 xfailed）、`cargo clippy --all-targets -D warnings`（警告 0）、probe E2E（`probes/`）、フル辞書のライブラリ内計測（`SEKKA_FULLDICT`）

### Secondary (MEDIUM confidence)
- fcitx5 5.1.16 のソース（`raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx-utils/event_sdevent.cpp`・`eventloopinterface.cpp`・`src/lib/fcitx/userinterfacemanager.cpp`・`inputcontext.cpp` を WebFetch で要約確認）。`TimeEventCallback` が `result ? 0 : -1` を返すこと、`setOneShot`／`setEnabled`／`setTime` の実装、デストラクタの挙動、`EventSourceTime::setNextInterval` が `setTime(now(clock()) + time)` であること
- 本家 `emacs/sekka.el`（kiyoka/sekka master `0f73ee9`）の引用行は CONTEXT.md の転記（`:847-870`・`:863`・`:1085-1137`・`:1122-1127`・`:1140-1142`・`:1215-1216`）。このセッションでは本家のソースを再取得していない。判断材料であって準拠先ではない

### Tertiary (LOW confidence)
- なし

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新しい依存は無く、fcitx5 5.1.16 のヘッダとローカルの man を読んだ
- Architecture: HIGH — 変更箇所（context.rs 約150行・capi.rs 約60行・sekka.cpp 約45行・sekka.h 約13行）と影響範囲を実測（既存3層ゲート全通過、隔離 fcitx5 での実時間30.0秒の打鍵なし消去・再武装・IC 破棄・登録中の期限切れ・Preedit 無し capability）
- Pitfalls: HIGH — 全て scratch で再現または実コードで確認。例外は Pitfall 10（設計上の推論、A3）と Ctrl+Alt+G（判断、A2）
- 実 classicui での見え方: LOW〜MEDIUM — DBus の `UpdateClientSideUI` までは実測、classicui の描画は UAT 待ち（A7）

**Research date:** 2026-10-11
**Valid until:** 2026-11-10（コードベース内の変更で、Phase 16 が `context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h` を変えるまで有効。行番号は Phase 16 の実装前の値で、実装後にずれる。fcitx5 のバージョンを上げた場合は time event の挙動を再確認する。scratch の出力は上記ディレクトリに残っているが、リポジトリには入れない）
