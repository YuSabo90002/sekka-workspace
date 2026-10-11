# Phase 16: リアルタイムガイド - Context

**Gathered:** 2026-10-11
**Status:** Ready for planning

<domain>
## Phase Boundary

最後の Ctrl-J から30秒の間、ローマ字バッファがあれば入力パネルの auxUp に第1候補を `[日本語]` の形で出す（GUIDE-01〜05、TEST-08）。

- 止めるのは30秒・Ctrl-G・フォーカス喪失。Ctrl-J を押すと30秒に戻る
- 第1候補の表示中・選び直し中は出さない。単語登録中は登録のプロンプトを優先する。`/` の保留中は `/` の後ろのローマ字だけについて出す
- 設定トグルは作らない（モードレス優先）

次のものは範囲外（REQUIREMENTS.md の Out of Scope、2026-10-03 のユーザー判断）。

- 本家の「2行離れたら止める」条件
- 入力中に常にガイドを出すこと
- ガイドを候補ウィンドウや preedit に出すこと

</domain>

<decisions>
## Implementation Decisions

ROADMAP の Cross-cutting constraints と「共有ファイルと covered_files の境界（v1.5 全体）」はそのまま有効で、ここでは繰り返さない。要点は次の4つ。

- Phase 16 は `context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h` を covered_files に**入れる**
- `romaji.rs`・`kana_romaji.rs`・`conversion.rs` は変えない
- `e2e/conftest.py` は触らない。E2E は新規の `e2e/test_realtime_guide.py` に置く
- 目視 UAT の記録は、先頭に `status:` を持つ形式で書く

議論は打鍵の表を使って行い、①〜④のすべてでユーザーが推奨案を選んだ（2026-10-11）。

### ① 30秒が過ぎたときの消え方（GUIDE-02）
- **D-229（30秒の時点で、打鍵が無くても fcitx5 のタイマーで消す＝案B）:**
  - 最後の Ctrl-J から30秒たったら、キーを打っていなくてもその時点で auxUp のガイドを消す。
  - 30秒を過ぎてから打ったキーでは、ガイドは出ない。
  - 例: 25秒目に `nih` を打つと `[…]` が出る。何も打たずにいると、30秒の時点で消える。35秒目に `o` を打っても出ない。
  - 本家と同じ挙動。本家は0.2秒ごとのタイマーで残り回数を数え、0になるとオーバーレイを消す（`sekka.el:863`・`:1085-1093`）。
  - 退けた案A（打鍵したときだけ判定する）は、30秒を過ぎても次のキーまでガイドが画面に残るので、GUIDE-02 の「30秒たった後は出ない」を文字どおりには満たさない。
  - 実装の形: Ctrl-J を押すたびに組み直す1回きりのタイマーを、IC ごとの `SekkaState` に1つ持たせる。`SekkaState` を破棄するときとリセットのときには必ず取り消す。期限の時刻を libsekka 側と C++ 側のどちらに持つかは planner の裁量（下の Claude's Discretion）。
  - 単語登録中にタイマーが切れたときは、登録パネル（D-170）の表示を壊さないこと。

### ② 30秒を戻す「Ctrl-J」（GUIDE-02）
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

### ③ 止める条件（GUIDE-03）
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

### 表示の条件（GUIDE-04。要件どおりで、新しい判断は無い）
- **D-232（ガイドを出す条件）:** ガイドを出すのは、30秒の期間内で、Input 状態で、ローマ字バッファが空でないときだけ。
  - 第1候補の表示中（変換直後でバッファが空）と、選び直し中には出さない。
  - 単語登録中は、外側・内側のどの段でも出さず、登録のプロンプト（D-170 の auxUp）を出す。
  - バッファの先頭に保留の `/` があるときは、それを外した残りについて出す。`/` だけのときは出さない。
  - 中身は、Ctrl-J を押したときに出る第1候補と同じものにする。英字を打っている間に `[あんd]` のようなガイドが出るのは、本家と同じ挙動として受け入れる。
  - BackSpace でバッファが変わったときも更新する（「打つたびに更新」）。

### 30秒のテスト（TEST-08）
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件と範囲
- `.planning/ROADMAP.md` §「Phase 16: リアルタイムガイド」と §「共有ファイルと covered_files の境界（v1.5 全体）」 — 成功基準、covered_files（4つの共有ファイルを入れる）、UAT の形式
- `.planning/REQUIREMENTS.md` — GUIDE-01〜05、TEST-08、Out of Scope（トグル・2行条件・常時表示・候補窓や preedit への表示）
- `.planning/PROJECT.md` §「Current Milestone: v1.5」と Key Decisions（リアルタイムガイドの行） — 本家の出典と auxUp を選んだ理由
- `.planning/phases/15-slash-separator/15-CONTEXT.md` — D-219〜D-228（`/` の保留の表し方。GUIDE-04 の前提）

### 本家 Sekka（判断材料）
- 本家 kiyoka/sekka master `0f73ee9` の `emacs/sekka.el`。GitHub https://github.com/kiyoka/sekka
  - `:64-74`: 30秒・2行・0.2秒
  - `:847-870`: C-j のたびにタイマーを開始・延長する
  - `:1085-1137`: `limit 1` で第1候補を `[ ]` で出す。期限で消す
  - `:1140-1142`・`:1215-1216`: C-g で止める

### 既存の決定とコード
- `libsekka/src/capi.rs`
  - `sekka_context_trigger`（:1490） — Ctrl-J の入口。登録中は内側の段へ回る
  - `dispatch_input`（:297） — Ctrl-G は「その他のキー」の D-03 経路を通る
  - `handle_registration_key`（:470付近） — D-174 の Esc／Ctrl-G
  - `sekka_context_reset`（:641）
- `libsekka/src/context.rs`
  - `convert_and_stage`（:1210） — 第1候補の作り方と、保留の `/` を外す処理（D-221）
  - `build_candidate_list`、`reset`（:644）、`is_registering`、`registration_prompt`
- `fcitx5-sekka/src/sekka.cpp`
  - `SekkaState::keyEvent`（トリガーキーの判定 :148付近）
  - `SekkaState::reset`（:186、D-14／D-15）
  - `updatePreedit`（:217）、`updateRegistrationPanel`（:272、auxUp と Capability の分岐の前例）
- `fcitx5-sekka/src/sekka.h` — 手書きの C ABI 前方宣言

### 既存テストのパターン
- `e2e/test_word_registration.py`、`e2e/test_alt_passthrough.py` — auxUp を `UpdateClientSideUI` の body[2] で読む E2E
- `e2e/dbus_helpers.py:326` — ClientSideUI の body の並び
- `e2e/test_full_dict_latency.py` — SC-001 の遅延予算の計測
- `e2e/test_slash_separator.py`、`libsekka/tests/slash_separator.rs` — Phase 15 の固定（退行の確認に使う）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `SekkaContext::build_candidate_list`: Ctrl-J と同じ第1候補を作る。ガイドの中身をこれと一致させる（D-232）
- `updateRegistrationPanel` の auxUp の組み方: `Text` に append して `setAuxUp` する。Capability の有無で分ける形もそのまま使える
- `SekkaState::reset`: D-14／D-15 がともに `sekka_context_reset` を通るので、ガイドを止める場所として1か所で足りる（D-231）

### Established Patterns
- C ABI の文字列は `sekka_free_string` で解放する。入力の内容をログに出さない（D-102／D-105）
- 登録中は `updatePreedit` が `updateRegistrationPanel` に全部任せる。ガイドを出す処理は登録中ではない側の分岐に置く
- E2E のヘルパーは各テストファイルの中に置き、`conftest.py` は触らない

### Integration Points
- libsekka: ガイドの文字列を取り出す関数と、トリガーキーの時刻・Ctrl-G・リセットでの停止（`context.rs`／`capi.rs`）
- C++: `updatePreedit` で auxUp を出す処理と、期限で消す1回きりのタイマー（fcitx5 の event loop の time event）を `SekkaState` に持たせる。`sekka.h` に前方宣言を足す

</code_context>

<specifics>
## Specific Ideas

- `Nihongo` → `[日本語]`、`nihongo` → `[にほんご]`（GUIDE-01 の例）
- 25秒目に打った `[…]` が、打鍵なしで30秒の時点で消えることを E2E で見る（D-229）
- 実デスクトップでの見え方は、隔離 fcitx5 を実 Hyprland にだけ繋いで目視 UAT で確かめる（v1.2〜v1.4 と同じ手順）

</specifics>

<deferred>
## Deferred Ideas

None — 議論はフェーズの範囲内に収まった。

### Reviewed Todos (not folded)
- `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` — 既存の D-03 経路の問題。ガイドとは関係が無い
- `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` — 学習の単位の話で、ガイドとは関係が無い（キーワードが一致しただけ）
- `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` — ツールの話で範囲外

</deferred>

---

*Phase: 16-realtime-guide*
*Context gathered: 2026-10-11*
