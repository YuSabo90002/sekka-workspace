# Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正 - Context

**Gathered:** 2026-09-27
**Status:** Ready for planning

<domain>
## Phase Boundary

「確定と同時に押したキーをアプリへ転送する」経路（`fcitx5-sekka/src/sekka.cpp:143-153` の commit → updatePreedit → forwardKey）で確定文字列が消える不具合（Wayland/Hyprland 上の Alacritty で観測）を直す。

このフェーズで行うこと:
- 実機ログで原因を特定する。
- 印字できるキーは、キーを転送せず確定文字列に連結して確定する。
- 変換後の BackSpace は、確定表示中でも候補ウインドウ表示中でも「元のローマ字に戻して1文字削る」にする（D-13 と D-09 の BS 扱いを置き換える）。
- Enter・Esc・Tab・矢印・Ctrl 系は、ログの結果を見てから直し方を相談する。
- 効果を実 Hyprland 上で目視確認する（COMMIT-01〜04）。

新しい機能（preedit 内のカーソル編集、`+` / `` ` `` / `=` の変換時の解釈、Wayland の自動 E2E）は入れない。

</domain>

<decisions>
## Implementation Decisions

### 原因の確かめ方と順番（COMMIT-04）
- **D-155（実機ログを先に取り、修正はその後）:** 最初のプランで、実機のログを取って原因を特定する。取るログは fcitx5 の waylandim デバッグログとクライアント側の `WAYLAND_DEBUG=1`。どちらでも、commitString・preedit・仮想キーボードのキーの順序を記録する。
  - 確認する行列: アプリ（Alacritty と gedit）× 状態（ローマ字入力中 / 確定表示中 / 候補ウインドウ表示中）× キー（`+`、スペース、Enter、Esc、Tab、矢印、Ctrl+英字、BackSpace）。
  - 修正（D-158 以降）は、このログを取ってから入れる。D-158 は原因に関係なく入れると決めたが、ログは修正前の症状の証拠として先に要る。
  - **前提（ソースで確認済みの事実、2026-09-27）:** fcitx5 5.1.16 の waylandim v2 では、エンジンが処理しなかったキー（`waylandimserverv2.cpp:539`）も `forwardKey`（`:630` の `forwardKeyDelegate`）も、同じ `sendKeyToVK` を通って仮想キーボードから送られる。したがって research の案(c)（`filterAndAccept` しないで素通し）は、Wayland では経路が変わらず修正にならない。`PreferKeyEvent` は fcitx5 の既定値 true のまま（ユーザー環境に `waylandim.conf` は無い）で、転送したキーはテキストではなくキーイベントとして送られる。
  - **ユーザーの観察:** gedit では、現行 D-13（確定表示中の BS で確定してから BS を転送）でも末尾1文字だけが消える正しい結果になる。壊れるのは Alacritty 側。ログでもこの差を確かめる。
- **D-156（実機確認の環境は実 Hyprland に隔離 fcitx5 を繋ぐ）:** これまでの目視 UAT と同じ手順を使う。
  - 自前の dbus-daemon を使い、HOME / XDG_* / XDG_RUNTIME_DIR は専用のものにする。`WAYLAND_DISPLAY` は実ソケットの**絶対パス**で渡す。起動オプションは `--enable=wayland,waylandim,classicui`（`--ui=classicui`）。
  - 実 fcitx5 は `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service` で止め、終わったら `start` で戻す。止まったかどうかは `pgrep -x` ではなく `/proc/*/exe` の実体名（`fcitx5` / `.fcitx5-wrapped`）で確かめる。
  - 検証するアプリは、隔離 fcitx5 を起動した**後に** `env -i` で起動する。先に起動したウインドウは text-input-v3 の状態が壊れ、commit だけ落ちる。
  - `dbus-run-session` は使用禁止。`~/.config/fcitx5` には一切書き込まない。
  - この手順を、COMMIT-04 の「実デスクトップの fcitx5 設定を書き換えない手順」としてフェーズ内に書き残す。ヘッドレス sway は作らない。
- **D-157（Wayland 経由の確認は手動のみ）:** 自動テストでは、隔離 DBus の E2E で sekka 側の出力（何を commitString し、何を転送したか・しなかったか）だけを固定する。Wayland 経由の自動 E2E（4層目）は作らない（Deferred）。隔離 DBus の E2E が緑であることを「直った」根拠にはしない（成功基準4）。

### 印字できるキーの送り方（COMMIT-01）
- **D-158（印字できるキーは確定文字列に連結し、キーは転送しない）:** 対象は、確定と同時に転送されていたキーのうち、Ctrl・Alt・Super を押しておらず、印字可能な文字になるもの全部。記号全般とスペースを含む。こうしたキーを押したら、その文字を確定文字列の末尾に連結して1回の commitString で出し、`forwardKey` は呼ばない。
  - 例: `C t r l +` → 「Ctrl+」を1回で確定。`k a n j i C-j (` → 「漢字(」を1回で確定。ローマ字入力中のスペース → 「hello␣」を1回で確定。
  - 状態によらず適用する（ローマ字入力中、確定表示中、選び直し中に D-09 の表に無いキーを押したとき）。確定するものが何も無いとき（バッファが空で確定表示でもない）は、これまでどおり未消費として返し、キーは普通にアプリへ届く。
  - 打鍵数は変わらない（ユーザーは打鍵列を見て採用）。
  - `+` / `` ` `` / `=` を `is_romaji_char` に足してバッファに溜める案（本家で入力中に起きる挙動）は**採らない**。溜めた状態で C-j を押したときの挙動が未定義のまま残るうえ、`(` などほかの記号は救えないため。
  - — **Reversibility:** costly — 印字キーの ForwardKey を期待している E2E と capi テストの期待値が一斉に変わる。
- **D-159（D-158 は実機ログの結果に関係なく入れる）:** 確定の直後にキーを送らない形にすること自体を正しいとみなす。ログは、この変更で症状2（`Ctrl` + `+`）が消えることの裏付けにも使う。

### BackSpace（COMMIT-03）
- **D-160（確定表示中の BS は、元のローマ字に戻して1文字削る。D-13 を置き換える）:**
  - 確定表示中（候補ウインドウは出ていない。preedit に変換後の語が未確定で出ている）に BS を押すと、その語を変換する前のローマ字を preedit（ローマ字バッファ）に戻し、末尾1文字を削る。
  - 確定しない。アプリへ何も送らない。学習にも記録しない（何も確定していないため）。
  - そのあとの C-j は普通の変換になる。
  - BS を押し続けると、ローマ字を削り切ったあとの BS はバッファが空なので未消費になり、普通の BS としてアプリへ届く。
  - 例: `K a n j o C-j`（勘定）`BS`（Kanj）`i C-j`（漢字）。読みの打ち間違いを直すのが3打鍵で済む。
  - 実装には、`LastCommit`（`libsekka/src/context.rs:250`）が元のローマ字を持つ必要がある。`convert_and_stage`（`context.rs:670-`）の `raw_romaji` をそこへ保存する。選び直しで Enter / C-m を押して確定表示にした語も、同じ元のローマ字に戻る。
  - 比較した案: A「preedit の中で1文字削る（未確定のまま）」、C「ローマ字に戻すだけ」、D「1文字削って確定」、E「現行 D-13」。ユーザーは一度 A を選んだあと、場面ごとの打鍵列の比較を見て「直感に近いのは B」とした。
  - — **Reversibility:** costly — D-13 を固定している capi テスト（`backspace_in_the_commit_display_state_commits_the_word_and_forwards` など）と E2E の期待値が変わり、`LastCommit` の構造も変わる（C ABI は変わらない）。
- **D-161（候補ウインドウ表示中の BS も D-160 に揃える。D-09 の表に BS を足す）:**
  - 選び直し中に BS を押すと、ウインドウを閉じ、元のローマ字に戻して末尾1文字を削る。
  - 選び直しの取り消し（元の語の確定表示へ戻る）は、これまでどおり Esc・q・C-g で行う。
  - 変換後の BS は、状態によらず「ローマ字に戻って1文字削る」の1通りになる。
  - 例: `K a n j o C-j C-j`（選び直し中）`BS`（Kanj）`i C-j`。
  - 途中の経緯: ユーザーは最初「選び直しを取り消す」を選んだが、D-160 を採ったあと、打鍵数（4→3）を見て揃えることにした。
  - 本家に BS の割り当ては無く（Emacs のバッファで1文字消えるだけ）、ddskk の既定は「1文字削って確定」。どちらもキーをアプリへ漏らさない点は共通する。

### 印字できないキー（COMMIT-02）
- **D-162（Enter・Esc・Tab・矢印・Ctrl 系のキーの意味は変えない）:** 確定してから、そのキーをアプリへ転送する（例: `Ctrl` と打って Enter を押すと、「Ctrl」を確定して改行）。本家でも変換後の語はバッファ上の普通の文字なので、Enter は普通の改行になる。矢印キーは preedit の中のカーソルを動かさない（preedit 内のカーソル編集は Deferred）。
- **D-163（止まる条件: Alacritty でこれらのキーでも文字が消えると分かったら、止めて相談する）:**
  - D-155 のログで、Enter などの印字できないキーでも確定文字列が消えると分かった場合、直し方を決める前に手を止め、ユーザーと相談する（checkpoint:decision）。相談の中身は、ログを見て Sekka 側で回避するか、fcitx5・Hyprland・Alacritty に報告するか。
  - 消えないと確認できた場合は、それを COMMIT-02 の確認結果として記録し、コードは変えない。
  - 転送を遅らせる案(d)はタイミングに依存するので、相談なしには入れない。案(c) は D-155 の前提により Wayland では効かない。

### テストと記録
- **D-164（書き換えてよいテスト）:**
  - 書き換えてよいのは、D-158 / D-160 / D-161 で意味が変わるテストと、そのコメントだけ。印字キーを転送していたもの、D-13 の BS、選び直し中の BS が対象。
    - capi 側の候補: `other_keys_in_the_commit_display_state_commit_and_forward`、`other_non_character_keys_in_selection_mode_commit_and_forward` の BS 部分、`a_non_character_key_in_the_commit_display_state_commits_and_forwards`、`backspace_in_the_commit_display_state_commits_the_word_and_forwards`、`non_character_keys_during_input_commit_the_romaji_and_forward` のうちスペース・記号の部分。
    - E2E 側: `e2e/test_key_operations.py` / `test_edge_cases.py` / `test_candidate_ui.py` の該当するアサーション。
  - 書き換えたものは全件、理由を付けて SUMMARY に列挙する。
  - Enter・Esc・Tab・矢印・Ctrl 系の転送テストは、D-163 で変更が決まらない限り触らない。
  - 新しい挙動（連結して確定、BS でローマ字に戻る、BS の長押しでアプリの文字まで消える）は、capi テストと隔離 DBus の E2E で固定する。
- **D-165:** 3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が全て通ること。
- **D-166（決定の記録）:**
  - `PROJECT.md` の Key Decisions に1行足す。中身は、D-13 と D-09 の BS 扱いの置き換え（D-160 / D-161）、印字キーの連結確定（D-158）、実機ログで分かった原因。
  - コード中の D-13 / D-09 / D-03 のコメントは、消さずに「D-16x で置き換えた」と履歴が追える形に書き換える。`sekka.cpp:148-150` の「commit が forward より先に届くことを fcitx5 が保証する」という前提のコメントも、ログの結果に合わせて訂正する。
  - `REQUIREMENTS.md` / `PROJECT.md` は検証時の `covered_files` に入れない。

### Claude's Discretion
- D-158 の連結をどちらの層で実装するか。C++ 側で `Key::keySymToUnicode` を使うか、libsekka 側に持たせるか。C ABI はできれば変えない。変える場合は理由を SUMMARY に書く。
- 実機ログを取るスクリプトの形と置き場所。scratchpad か、リポジトリの手順書か。
- `is_romaji_char` のドキュメントコメント（`capi.rs:57-63`）で、「`+` / `` ` `` は未実装の送り仮名マーカーなので受け付けない」という理由付けを、本家の入力中の挙動に合わせて訂正するかどうか。
- 新しいテストの名前と、置くファイル。

### Folded Todos
- **Committed text lost when a commit is followed by a forwarded key (apps without surroundingText)**（`.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`、resolves_phase: 9）— このフェーズの本体。
  - todo の Solution 1（再現とログ）は D-155 / D-156 で扱う。
  - Solution 2 の修正候補のうち、(a) は D-158 で採用。(b) は調査しない。(c) は Wayland では経路が変わらないため不採用（D-155 の前提）。
  - Solution 3（BackSpace）は D-160 / D-161 で決めた。
  - Solution 4（テスト）は D-164 で扱う。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件とロードマップ
- `.planning/ROADMAP.md` §Phase 9 — ゴールと成功基準4つ
- `.planning/REQUIREMENTS.md` — COMMIT-01〜04、Out of Scope（`+` / `` ` `` / `=` の変換時解釈、単語登録）
- `.planning/PROJECT.md` — v1.2 の前提（本家は判断材料）、検証環境の制約、Key Decisions 表（D-166 の追記先）

### 調査
- `.planning/research/SUMMARY.md` — 不具合A の位置づけ
- `.planning/research/ARCHITECTURE.md` §Bug A — commit と forward が同じイベントで起きる全パターン（file:line つき）、E2E が観測できない理由、案(a)〜(d)
- `.planning/research/FEATURES.md` §Topic 1 / §Topic 2 — 本家・ddskk の BS、本家の `sekka-skip-chars`
- `.planning/research/PITFALLS.md` Pitfall 1〜5 — 見かけだけの緑、BS の正常系とバグの混同、キーリピート
- `.planning/research/STACK.md` — fcitx5 / Hyprland の関係する層
- fcitx5 本体 `src/frontend/waylandim/waylandimserverv2.cpp`（`keyCallback` 539行付近、`sendKeyToVK` 610行付近、`forwardKeyDelegate` 630行付近）と `waylandimserverbase.cpp` の `mayCommitAsText`、`waylandim.h` の `PreferKeyEvent`（既定 true）— D-155 の前提の出典（GitHub の fcitx/fcitx5 master、2026-09-27 に確認）

### 過去の決定（置き換える・継承するもの）
- `.planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md` — D-03（非文字キーはローマ字を確定して転送）、D-09（選び直し中のキー表。D-161 で BS を足す）
- `.planning/milestones/v1.0-phases/01.2-reselection-redesign/01.2-CONTEXT.md` — D-08改（遅延コミット・確定表示）、D-12（トリガー以外のキーは確定して転送）、D-13（確定表示中の BS。D-160 で置き換える）
- `.planning/milestones/v1.0-phases/01.3-ascii-punctuation-conversion/01.3-CONTEXT.md` — D-28（確定表示中の記号キーは転送せず新しいバッファの1文字目になる）。D-158 の対象外であることを確かめる
- `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md` — 取り込んだ todo

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- 実機の目視 UAT の手順（memory `isolated-fcitx5-run`。`/tmp/sekka-uat/start.sh` / `stop.sh` が残っていれば流用する。無ければ作り直す）: D-156 の土台
- `e2e/dbus_helpers.py` の CommitString / ForwardKey の待ち受けと、`e2e/conftest.py` の `fcitx5_launcher`: D-157 の DBus E2E で、sekka 側の出力を固定するのに使う

### Established Patterns
- `fcitx5-sekka/src/sekka.cpp:142-154`: `consumed` のとき `filterAndAccept` → `checkAndCommit` → `updatePreedit` → `take_forward_key` なら `forwardKey`。commit と forward を実際に呼ぶのはここ1か所だけ
- `libsekka/src/capi.rs:183-219` `dispatch_input`: 確定表示の flush は `flush_last_commit` の1か所（D-12）。BS 分岐（192-198）、`is_romaji_char` 分岐、「その他のキー」分岐（`commit_raw_romaji` か `flushed` で `forward_key = true`）
- `libsekka/src/capi.rs:95-156` `handle_selecting_key`（D-09 の表）と、`capi.rs:381-394` の「その他のキー」: `confirm()` してから `dispatch_input` に同じキーを入れ直す
- `libsekka/src/context.rs:250` `LastCommit { text, candidates, index }`、`context.rs:670-` `convert_and_stage`（`raw_romaji` をここで取り出して捨てている）、`context.rs:546` `confirm`、`context.rs:590` `cancel`、`context.rs:387` `backspace`、`context.rs:434` `flush_last_commit`（学習の記録点。D-34 / D-37）
- 不変条件「`last_commit` が Some ならローマ字バッファは空」（`debug_assert`）。D-160 でローマ字に戻すときは、`last_commit` を消してからバッファへ戻す順にする

### Integration Points
- 候補ウインドウのクリックで確定する経路（`sekka.cpp` の `SekkaCandidateList` のコールバック、D-116）も `checkAndCommit` → `updatePreedit` を通る。D-158 の連結とは関係しないことを確かめる
- `reset()`（D-14 / D-15、フォーカスの変化と入力メソッドの切り替え）は `sekka_context_confirm_candidate` → `checkAndCommit` を通る。D-160 の `LastCommit` の変更で壊れないことを確かめる

</code_context>

<specifics>
## Specific Ideas

- 選択肢は打鍵列を全部並べて比べる。最終的な判断はユーザーの直感（「直感に近いのは B」）で決まった。場面ごとの打鍵数（読みの打ち間違いを直す、語をまるごと消す、末尾を消す）の表が根拠。
- gedit では現行 D-13 の BS が正しく動くという観察。実機ログで Alacritty との差として確かめる。
- preedit 内のカーソル移動: Sekka は1語ずつ変換するのでローマ字が短く、途中を直す場合もカーソル移動と打ち直しで打鍵数が変わらない（`Kenji`→`Kanji` でどちらも9打鍵）。本家の「バッファ上で自由に動かせる」挙動を、ある程度無視したほうが使いやすいという判断。

</specifics>

<deferred>
## Deferred Ideas

- preedit の中でのカーソル移動と編集（矢印キーで preedit の途中を直す）— 新しい機能。長いローマ字を扱うようになったら検討する
- Wayland 経由の自動 E2E（ヘッドレス sway などを使う4層目のテスト）— v1.2 の範囲外
- `+` / `` ` `` / `=` の変換時の解釈（送り仮名マーカー、フレーズ検索）— REQUIREMENTS の Out of Scope のまま
- 原因が上流（fcitx5 / Hyprland / Alacritty）にあった場合の報告 — D-163 の相談で決める

### Reviewed Todos (not folded)
- `2026-09-27-add-user-word-registration.md` — 新しい機能。v1.2 の範囲外
- `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` — ツールの問題で、このフェーズとは無関係
- `2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md` — Phase 8 で扱った

</deferred>

---

*Phase: 09-backspace*
*Context gathered: 2026-09-27*
