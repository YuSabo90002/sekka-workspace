# Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正 - Research

**Researched:** 2026-09-27
**Domain:** `libsekka`（Rust、`capi.rs`/`context.rs`）の状態機械と `fcitx5-sekka`（C++、`sekka.cpp`）のcommit/forward呼び出し1箇所。新規外部ライブラリ・新規アーキテクチャの導入は無い、既存2ファイルに閉じた統合修正
**Confidence:** HIGH（変更対象の関数・既存テストは全てこのセッションで直読・行番号付きで確認。fcitx5本体5.1.16のwaylandim経路の前提はWebFetch経由のソース確認でLOW〜MEDIUM——後述のAssumptions Log参照）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### 原因の確かめ方と順番（COMMIT-04）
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

#### 印字できるキーの送り方（COMMIT-01）
- **D-158（印字できるキーは確定文字列に連結し、キーは転送しない）:** 対象は、確定と同時に転送されていたキーのうち、Ctrl・Alt・Super を押しておらず、印字可能な文字になるもの全部。記号全般とスペースを含む。こうしたキーを押したら、その文字を確定文字列の末尾に連結して1回の commitString で出し、`forwardKey` は呼ばない。
  - 例: `C t r l +` → 「Ctrl+」を1回で確定。`k a n j i C-j (` → 「漢字(」を1回で確定。ローマ字入力中のスペース → 「hello␣」を1回で確定。
  - 状態によらず適用する（ローマ字入力中、確定表示中、選び直し中に D-09 の表に無いキーを押したとき）。確定するものが何も無いとき（バッファが空で確定表示でもない）は、これまでどおり未消費として返し、キーは普通にアプリへ届く。
  - 打鍵数は変わらない（ユーザーは打鍵列を見て採用）。
  - `+` / `` ` `` / `=` を `is_romaji_char` に足してバッファに溜める案（本家で入力中に起きる挙動）は**採らない**。溜めた状態で C-j を押したときの挙動が未定義のまま残るうえ、`(` などほかの記号は救えないため。
  - — **Reversibility:** costly — 印字キーの ForwardKey を期待している E2E と capi テストの期待値が一斉に変わる。
- **D-159（D-158 は実機ログの結果に関係なく入れる）:** 確定の直後にキーを送らない形にすること自体を正しいとみなす。ログは、この変更で症状2（`Ctrl` + `+`）が消えることの裏付けにも使う。

#### BackSpace（COMMIT-03）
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

#### 印字できないキー（COMMIT-02）
- **D-162（Enter・Esc・Tab・矢印・Ctrl 系のキーの意味は変えない）:** 確定してから、そのキーをアプリへ転送する（例: `Ctrl` と打って Enter を押すと、「Ctrl」を確定して改行）。本家でも変換後の語はバッファ上の普通の文字なので、Enter は普通の改行になる。矢印キーは preedit の中のカーソルを動かさない（preedit 内のカーソル編集は Deferred）。
- **D-163（止まる条件: Alacritty でこれらのキーでも文字が消えると分かったら、止めて相談する）:**
  - D-155 のログで、Enter などの印字できないキーでも確定文字列が消えると分かった場合、直し方を決める前に手を止め、ユーザーと相談する（checkpoint:decision）。相談の中身は、ログを見て Sekka 側で回避するか、fcitx5・Hyprland・Alacritty に報告するか。
  - 消えないと確認できた場合は、それを COMMIT-02 の確認結果として記録し、コードは変えない。
  - 転送を遅らせる案(d)はタイミングに依存するので、相談なしには入れない。案(c) は D-155 の前提により Wayland では効かない。

#### テストと記録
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

### Deferred Ideas (OUT OF SCOPE)

- preedit の中でのカーソル移動と編集（矢印キーで preedit の途中を直す）— 新しい機能。長いローマ字を扱うようになったら検討する
- Wayland 経由の自動 E2E（ヘッドレス sway などを使う4層目のテスト）— v1.2 の範囲外
- `+` / `` ` `` / `=` の変換時の解釈（送り仮名マーカー、フレーズ検索）— REQUIREMENTS の Out of Scope のまま
- 原因が上流（fcitx5 / Hyprland / Alacritty）にあった場合の報告 — D-163 の相談で決める

### Folded Todos（研究時点での対応状況）
- `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`（resolves_phase: 9）— このフェーズの本体。Solution 1（再現とログ）は D-155/D-156、Solution 2 は (a)=D-158採用/(b)=未調査/(c)=不採用、Solution 3 は D-160/D-161、Solution 4 は D-164。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| COMMIT-01 | 未変換のローマ字直後の記号キーで、それまでの入力が消えずアプリへ届く | 「Architecture Patterns > Pattern 1」節でD-158の実装方式（X11 keysym値がASCII印字域でUnicodeコードポイントと一致するという事実を利用した、libsekka単独での実装案）を示した。「Code Examples」節にRust側の連結ロジックのスケッチを付けた |
| COMMIT-02 | 確定と同時にEnter/Esc/Tab/矢印/Ctrl系を押しても両方届く | 現状既に成立している経路（`capi.rs:206-217`の「その他のキー」分岐、D-03/D-12）をこのセッションで直読・確認した。D-163の止まる条件（実機ログで崩れていた場合）に該当するチェックポイントタスクの構造を「Validation Architecture」節に示した |
| COMMIT-03 | 候補ウインドウ表示中のBackSpaceがアプリへ漏れない | 「Architecture Patterns > Pattern 2/3」節でD-160/D-161実装の中心的な障害（`dispatch_input`の「単一flush点」がBackSpaceでは適用できないこと）とその解決パターンを示した。既存の関連テスト全件をこのセッションで洗い出した（「Test Inventory」節） |
| COMMIT-04 | 効果をWayland実機で目視確認する。実デスクトップの設定を書き換えない手順 | D-156の手順が既に`/tmp/sekka-uat/{start,stop,app}.sh`として存在することをこのセッションで確認済み（読むだけで実行はしていない、安全プロトコル遵守）。「Validation Architecture」節と「Environment Availability」節に、ログ取得コマンド（`--verbose waylandim=5,key_trace=5`、`WAYLAND_DEBUG=1`）を含めた具体的な手順を示した |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

`./CLAUDE.md` はSpec Kit系の自動生成テンプレートで、「Active Technologies: (001-fcitx5-sekka-impl)」「Project Structure: src/, tests/」「Code Style: 標準的な規約に従う」という汎用的な記述のみであり、本フェーズの実装方針に抵触する具体的な禁止事項・必須ツールの指定は無い（Phase 8 RESEARCH.md と同一の状況、このセッションで再確認）。`.claude/skills/`・`.agents/skills/` は本リポジトリに存在しない。実質的な制約は `.planning/config.json`（`workflow.test_command`/`workflow.build_command`、下記 Validation Architecture 節）と CONTEXT.md のロックされた決定（上記）、および安全プロトコル（実デスクトップの fcitx5・DBus セッションバスに触れない、`dbus-run-session` 禁止 — `.planning/PROJECT.md` Blockers/Concerns、ユーザーメモリ `isolated-fcitx5-run`）である。

## Summary

本フェーズの変更は2つの独立した問題に分かれる。**COMMIT-01/02（印字できるキーの連結確定）** は `libsekka/src/capi.rs` の `dispatch_input` 関数（`capi.rs:183-219`）1箇所に閉じており、**COMMIT-03（BackSpace の再決定）** は同じ `dispatch_input` の BackSpace 専用分岐（`capi.rs:192-199`）と `handle_selecting_key`（`capi.rs:95-156`）、および `libsekka/src/context.rs` の `LastCommit` 構造体（`context.rs:250-257`）に閉じる。**COMMIT-04（実機確認）** は新規コードを持たず、既存の手動UAT手順（`/tmp/sekka-uat/*.sh`、ユーザーメモリ `isolated-fcitx5-run`）にログ取得ステップを足すだけで足りる。`fcitx5-sekka/src/sekka.cpp` の `keyEvent()` は、D-158 をlibsekka側だけで実装する場合（後述 Pattern 1 で推奨）は**一切変更不要**——これは着手前に確認しておくべき重要な事実である。

**D-155 の前提（fcitx5 5.1.16 waylandim の経路）は、このセッションで実際に fcitx5 5.1.16 タグのソース（GitHub、`raw.githubusercontent.com`経由のWebFetch）を読み、大筋で確認できた。** `keyCallback`（エンジンが処理しなかったキー）は `sendKeyToVK` へ、`forwardKeyDelegate`（`ic_.forwardKey()`が呼ばれたキー）も同じ `sendKeyToVK` へ合流する。`mayCommitAsText`（`waylandimserverbase.cpp:27-38`）は `PreferKeyEvent`（既定 `true`、`waylandim.h:34-36`）が真である限り常に `std::nullopt` を返すため、転送されたキーは常にテキストではなく合成キーイベントとして送られる——CONTEXT.mdのD-155前提と一致する。ただしこの確認はWebFetchによる要約読み取りであり、`Read`ツールでの直接確認ではないため、行番号は master 由来のCONTEXT.md記載（539/610/630行）とタグ由来の値（keyCallback ~484-530行、sendKeyToVK ~596-611行、forwardKeyDelegate ~613-640行）で食い違う（後述 Pitfall 1・Assumptions Log A1参照、confidence LOW〜MEDIUM）。ロジック自体は両者で一致している。

**バージョン食い違い（隔離UATの fcitx5 5.1.16 vs 実デスクトップの fcitx5 5.1.19）は、このセッションでGitHub比較パッチを取得し、`src/frontend/waylandim/` 配下のファイルが両タグ間の56コミットに一切含まれないことを確認した。** つまり waylandim フロントエンドのロジックは 5.1.16 と 5.1.19 で同一と推定でき、隔離UAT（5.1.16）で観測した経路は実デスクトップ（5.1.19）にもそのまま当てはまる可能性が高い（LOW〜MEDIUM、パッチはWebFetch要約経由の確認であり `git diff` を実行しての確認ではない）。

**D-158 の実装は C++ 側を一切変更せず libsekka 単独で完結できる、というのがこのセッションの最大の発見である。** X11 keysym は ASCII 印字可能域（0x20〜0x7E）で Unicode コードポイントと数値が一致する（`XK_plus=0x2B='+'`、`XK_space=0x20`等）。これは `is_romaji_char`（`capi.rs:67-84`）が既に `keysym as u8 as char` という同じ前提でローマ字文字を処理していることと整合する（`capi.rs:202`で確認済み）。したがって「Ctrl/Alt/Super が押されておらず、キーシムが0x20〜0x7Eの範囲にある」という条件だけで印字可能キーを判定でき、Enter(0xFF0D)・Esc(0xFF1B)・Tab(0xFF09)・矢印(0xFF51-54)・BackSpace(0xFF08)は全てこの範囲外にあるため自然に除外される（このセッションで各keysym値を確認済み）。C++側の`sekka.cpp:142-154`は「`take_forward_key()`が1なら`forwardKey()`を呼ぶ」という既存の構造のまま、libsekka側がこれらのキーで`forward_key`を立てなければ、C++側のコード変更は不要になる。

**D-160/D-161（BackSpaceの再設計）の最大の障害は、`dispatch_input`が「D-12の単一flush点」として冒頭で無条件に`flush_last_commit()`を呼んでいることである（`capi.rs:190`のコメント自体がそう明記している）。** この呼び出しは、確定表示中の BackSpace が来たときに**BackSpace固有の分岐に到達する前に**未送信の staged candidate を消費・確定してしまう。D-160は「BackSpaceは確定せずローマ字に戻す」ことを要求するため、BackSpaceのチェックはこの無条件flushより**前**に移動する必要がある——これは`dispatch_input`の構造そのものを変える設計変更であり、単なる分岐の追加では実現できない（詳細はPattern 2）。

**このセッションで、D-164が挙げた5件のcapiテスト候補のうち1件（`other_keys_in_the_commit_display_state_commit_and_forward`）は実際には変更不要であることが判明した。** このテストは矢印キー（0xFF53、Right）のみをテストしており、矢印キーはD-162で変更対象外（印字できないキー）である。他の4件（`other_non_character_keys_in_selection_mode_commit_and_forward`のBS部分、`a_non_character_key_in_the_commit_display_state_commits_and_forwards`のSpace部分、`backspace_in_the_commit_display_state_commits_the_word_and_forwards`全体、`non_character_keys_during_input_commit_the_romaji_and_forward`全体〈このテストはSpaceのみをテストしているため実質「スペース・記号の部分」がテスト全体と一致する〉）は実際に変更が要る（詳細はTest Inventory節）。また、D-164の候補リストに**含まれていない**2件（`e2e/test_latency.py:57`、`e2e/test_full_dict_latency.py:97`のBackSpace呼び出し）は、確定表示状態ではなく単純なローマ字バッファ編集中のBackSpaceであることを確認し、変更不要と判定した（意図的な除外ではなく、対象外であることを裏付けた）。

**Primary recommendation:** D-158はlibsekka単独（`capi.rs`の`dispatch_input`最終分岐、新規context関数1つ）で実装し、`sekka.cpp`は変更しない。D-160/D-161は`LastCommit`に`raw_romaji: String`フィールドを追加し、`dispatch_input`のBackSpace分岐を無条件flushより前に移動し、`handle_selecting_key`にBackSpace用の新分岐を追加する。D-162（Enter/Esc/Tab/矢印/Ctrl系）は現状維持でコード変更なし——D-163の止まる条件はD-155の実機ログ取得タスクの直後に`checkpoint:decision`として配置する。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 印字可能キーの確定文字列への連結判定・実行（COMMIT-01） | `libsekka`（Rust、`capi.rs::dispatch_input`） | — | keysym→印字可能判定はASCII範囲チェックのみで完結し、C++側のfcitx5 API（`Key::keySymToUnicode`）を必要としない。C ABI・`sekka.cpp`は無変更 |
| BackSpaceの再決定（元のローマ字への復元、COMMIT-03） | `libsekka`（`context.rs::SekkaContext`、`LastCommit`構造体） | `libsekka`（`capi.rs::dispatch_input`/`handle_selecting_key`、呼び出し順序の再構成） | 状態遷移とデータ保持（元のローマ字）はcontext.rsの責務。capi.rsは「いつBackSpace分岐を評価するか」という呼び出し順序だけを変える |
| 印字できないキーの転送（COMMIT-02、現状維持） | `libsekka`（`context.rs::commit_raw_romaji`/`flush_last_commit`） | `fcitx5-sekka`（`sekka.cpp::keyEvent`、`forwardKey`の実行） | 変更なし。D-163で崩れていると判明した場合のみ設計が動く |
| fcitx5コアへのcommit/forward呼び出しの実行 | `fcitx5-sekka`（`sekka.cpp::SekkaState::keyEvent`） | — | D-158実装後も、この関数の構造（`filterAndAccept`→`checkAndCommit`→`updatePreedit`→条件付き`forwardKey`）自体は変わらない。libsekka側が`forward_key`を立てるキーの集合が狭まるだけ |
| Wayland実機での確定・転送順序の最終的な検証（COMMIT-04） | 手動UAT（隔離fcitx5 + 実Hyprlandコンポジタ、`/tmp/sekka-uat/*.sh`） | — | 隔離DBus E2Eは構造的にwaylandim経路を通らないため観測できない（D-157、後述Pitfall参照）。この検証は自動化されたテスト層に属さない |

## Standard Stack

本フェーズは新しい外部パッケージを導入しない。既存の `libsekka`（Rust）・`fcitx5-sekka`（C++20/CMake）・`e2e`（Python, pytest）のスタックをそのまま使う。

### Core（既存・このセッションで実測）
| Tool | Version（実測） | Purpose | Why Standard |
|------|-----------------|---------|--------------|
| cargo/rustc | 1.96.0-nightly | `libsekka`単体テスト | 3層ゲート第1層 |
| cmake/ctest | 4.1.2 | `fcitx5-sekka`のC++単体テスト（本フェーズはD-158実装をlibsekka側に置く場合、新規GoogleTestは不要と見込まれる） | 3層ゲート第2層 |
| pytest | 9.0.2 | 隔離DBus E2E | 3層ゲート第3層 |
| fcitx5 | 5.1.16（隔離UAT用、`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`）/ 5.1.19（実デスクトップ常駐） | Wayland実機確認（COMMIT-04） | waylandimソースは両バージョン間で無変更と推定（Summary参照、LOW〜MEDIUM） |

### Alternatives Considered
本フェーズで新規に検討すべき代替ライブラリは無い。唯一の設計上の分岐点は「D-158の連結ロジックをどこに置くか」（Claude's Discretion）であり、これはライブラリ選定ではなく実装層の選択である（下記Pattern 1で判断材料を示した）。

**Installation:** 不要（全て既にこの開発環境にインストール済み）。

## Package Legitimacy Audit

本フェーズは新しい外部パッケージを一切導入しない。Package Legitimacy Gateの対象パッケージは無し。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

現行のキー処理フロー（`consumed`になった場合の1イベント分。D-158/D-160/D-161が変更する箇所を★で示す）:

```
[ユーザーのキー入力]
   │
   ▼
SekkaState::keyEvent()  (sekka.cpp:74-155、無変更)
   │  トリガーキー判定 → sekka_context_trigger() / sekka_context_process_key_event()
   │
   ▼
sekka_context_process_key_event()  (capi.rs:354-400)
   │  ├─ lone modifier? → 0（無変更）
   │  ├─ state == Selecting?
   │  │     └─▶ handle_selecting_key()  (capi.rs:95-156)
   │  │           ★D-161: BackSpace(0xFF08)専用分岐を新設
   │  │           │  該当キーなし → confirm() → dispatch_input() 再入
   │  │           │  （BackSpaceはD-161の新分岐が先に拾うため、この再入経路には来なくなる）
   │  │
   │  └─▶ dispatch_input()  (capi.rs:183-219)
   │        ★D-160: BackSpace(0xFF08)チェックを「単一flush点」より前に移動
   │        │  last_commitがSome（確定表示中）→ ローマ字へ復元、確定しない
   │        │  それ以外 → 現行のbackspace()（バッファ編集 or 未消費）
   │        │
   │        現行の「単一flush点」flush_last_commit()  ※BackSpace以外のキーで実行
   │        │
   │        ★D-158: !ctrl && !other && keysym∈[0x20,0x7E] の新分岐
   │        │  commit_raw_romaji()/flush済みの文字列に印字文字を連結して1回のcommit
   │        │  forward_keyは立てない
   │        │
   │        従来の「その他のキー」分岐（D-03、印字できないキー・Ctrl/Alt/Super付き）
   │        │  commit_raw_romaji() → forward_key = true
   │
   ▼
consumed==1 の場合、sekka.cpp:142-154（無変更）
   checkAndCommit()（poll_output→commitString、1回のみ）
   updatePreedit()
   take_forward_key()==1 なら forwardKey()   ← D-158対象キーではここが呼ばれなくなる
```

**唯一の統合点は変わらず `sekka.cpp:142-154`。** D-158/D-160/D-161はいずれも「libsekka側がいつ`forward_key`を立てるか・いつ確定するか」を変えるだけで、C++側の呼び出し構造自体（`filterAndAccept`→`checkAndCommit`→`updatePreedit`→条件付き`forwardKey`）には触れない。

### 現状コードの逐語引用（変更対象の全体像）

`dispatch_input`全体（変更前）:
```rust
// Source: libsekka/src/capi.rs:183-219（このセッションでRead）
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // The single flush point of D-12: commit any unsent staged candidate exactly
    // once, here (following the Anti-Patterns entry "flushing in several places"
    // in RESEARCH.md, this happens once per key event and only here).
    let flushed = ctx.ctx.flush_last_commit();

    if !ctrl && !other && keysym == 0xFF08 {
        if flushed {
            // D-13: commit the word and then forward the BackSpace to the application.
            ctx.forward_key = true;
            return 1;
        }
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    if !ctrl && !other && is_romaji_char(keysym) {
        ctx.ctx.process_key(keysym as u8 as char, false);
        return 1;
    }

    // Anything else (non-character keys, including keys with Ctrl/Alt/Super):
    // commit the romaji as it is and forward the key too (D-03).
    if ctx.ctx.commit_raw_romaji() {
        ctx.forward_key = true;
        return 1;
    }
    // The invariant (a true `flushed` means the romaji buffer is empty) makes it
    // impossible for commit_raw_romaji above and this branch to both apply.
    if flushed {
        ctx.forward_key = true;
        return 1;
    }
    0
}
```

`LastCommit`構造体（D-160が`raw_romaji`を追加する対象）:
```rust
// Source: libsekka/src/context.rs:244-257（このセッションでRead）
/// The unsent committed candidate placed in the preedit in the commit display state
/// (revised D-08)
///
/// Updated on every staging by Ctrl-J (`convert_and_stage`) and on every confirmation
/// during reselection (`confirm`). It has not been sent to the application yet and
/// only reaches `committed_output` once `flush_last_commit` is called (D-10/D-12).
struct LastCommit {
    /// The string placed in the preedit in the commit display state.
    text: String,
    /// The candidate list as of staging (restored on reselection).
    candidates: Vec<Candidate>,
    /// The index that was selected at staging time.
    index: usize,
}
```

`convert_and_stage`が現在`raw_romaji`を捨てている箇所（D-160が保存先を作る対象）:
```rust
// Source: libsekka/src/context.rs:688（このセッションでRead）
let raw_romaji = std::mem::take(&mut self.romaji_buffer);
// ↓ この後、raw_romajiはcommitted_outputの空リスト時フォールバック(694行)にしか
//   使われず、last_commitには保存されずに関数を抜けたところで破棄される
```

`confirm()`（Enter/C-mでの確定表示遷移。D-160では、直前の`last_commit`が持つ`raw_romaji`を引き継ぐ必要がある）:
```rust
// Source: libsekka/src/context.rs:546-581（このセッションでRead）
pub fn confirm(&mut self) {
    if self.state != ConversionState::Selecting {
        return;
    }
    let index = /* ... */;
    let output = /* ... */;
    self.preedit = output.clone();
    self.last_commit = Some(LastCommit {
        text: output,
        candidates: std::mem::take(&mut self.candidates),
        index,
    });
    // ↑ ここで self.last_commit を上書きする直前まで、begin_reselect() 経由で
    //   Selecting状態に入る前の last_commit（convert_and_staged由来のraw_romajiを持つ）
    //   はまだ Some のまま残っている（begin_reselectはcloneするだけでtakeしない、
    //   context.rs:731 で確認）。D-160の実装では、この古い last_commit から
    //   raw_romaji を取り出してから上書きする必要がある。
    self.romaji_buffer.clear();
    self.state = ConversionState::Input;
    self.candidates.clear();
    self.candidate_index = -1;
}
```

`begin_reselect()`（Selecting状態への遷移。`last_commit`を`take`せず`clone`するだけであることがD-160実装の前提）:
```rust
// Source: libsekka/src/context.rs:726-737（このセッションでRead）
fn begin_reselect(&mut self) -> bool {
    let Some(last) = self.last_commit.as_ref() else {
        return false;
    };
    self.candidates = last.candidates.clone();
    self.candidate_index = last.index as i32;
    self.state = ConversionState::Selecting;
    self.update_preedit_from_candidate();
    true
}
```

### Pattern 1: D-158の連結実装をlibsekka単独で完結させる（Claude's Discretionへの回答材料）

**What:** X11 keysymはASCII印字可能域（0x20〜0x7E）でUnicodeコードポイントと数値が一致するため、`Key::keySymToUnicode`のようなC++側APIを使わずに、libsekka側だけで「印字可能キーか」を判定できる。

**Why this matters for the Discretion choice:** CONTEXT.mdは「C++側で`Key::keySymToUnicode`を使うか、libsekka側に持たせるか」を選択肢として提示しているが、このセッションの確認により**後者（libsekka単独）が明確に優位**と言える。理由:
1. `is_romaji_char`（`capi.rs:67-84`）が既に同じ前提（`keysym as u8 as char`）でローマ字文字を扱っており、一貫性がある。
2. C++側（`sekka.cpp`）を一切変更しなくて済む——`sekka.cpp:142-154`の構造（`take_forward_key()`が1なら`forwardKey()`）は無変更のまま、libsekka側が該当キーで`forward_key`を立てなくなるだけで実現できる。
3. C ABIも変わらない（Discretionの「できれば変えない」を満たす）。
4. GoogleTestを新設する必要がない（変更が全てRust側テストで検証できる）。

**When to use:** `dispatch_input`の最終分岐（「その他のキー」の直前）。

**Example（実装のスケッチ。最終的な関数名・構造は実装時に決定）:**
```rust
// Sketch（このセッションで新規に考案。既存コードではない）
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // D-160/D-161: BackSpace は単一flush点より前に判定する（Pattern 2参照）。
    // ここでは略。

    let flushed = ctx.ctx.flush_last_commit();

    if !ctrl && !other && is_romaji_char(keysym) {
        ctx.ctx.process_key(keysym as u8 as char, false);
        return 1;
    }

    // D-158: printable, no Ctrl/Alt/Super. is_romaji_char already consumed the
    // subset it accepts (letters/digits/`.,@:![]?;'-`), so only the remaining
    // printable ASCII symbols (space, `+`, `` ` ``, `=`, ... ) reach here.
    if !ctrl && !other && (0x20..=0x7E).contains(&keysym) {
        let ch = keysym as u8 as char;
        return if ctx.ctx.commit_with_trailing_char(ch) { 1 } else { 0 };
    }

    // Anything else (non-printable keys, or any key with Ctrl/Alt/Super): D-03/D-162,
    // unchanged.
    if ctx.ctx.commit_raw_romaji() {
        ctx.forward_key = true;
        return 1;
    }
    if flushed {
        ctx.forward_key = true;
        return 1;
    }
    0
}
```

`commit_with_trailing_char`（context.rs、新規メソッドのスケッチ）が満たすべき契約:
- 引数`ch`は既に確定した内容の末尾に連結される。
- 「確定するものが何も無い」（バッファが空かつ`last_commit`もNone）ときは何もせず`false`を返し、呼び出し側はこのキーを未消費として返す（D-158「確定するものが何も無いとき...未消費として返し」）。
- **重要な既存の罠**: `dispatch_input`は既に冒頭で`flush_last_commit()`を1回呼んでいる（上のスケッチでは`flushed`変数）。もし`commit_with_trailing_char`が内部でもう一度`flush_last_commit()`を呼ぶ設計にすると、2回目の呼び出しは`last_commit`が既に`None`のため常に`false`を返し、何も問題なく見えるが、**「1回目のflushで確定した文字列（`committed_output`）に対して`ch`を連結する」というロジックを見失いやすい**。`commit_raw_romaji()`が「内部でもう一度`flush_last_commit()`を呼んでも安全」なのは、両分岐とも最終的に`self.committed_output`へ書き込む一本道だからである（`context.rs:360-374`参照——`flush_last_commit()`が真なら`committed_output`は既にSome、偽ならその後の分岐で新たにSomeにする）。同じ設計に倣い、`commit_with_trailing_char`は「`commit_raw_romaji()`を呼んで`true`が返ってきたら、`self.committed_output`は必ずSomeなので、それに`ch`を`push`する」という順序にすれば、二重flushの罠を踏まずに実装できる（Pitfall 2参照）。

### Pattern 2: D-160/D-161実装のためのdispatch_input構造再編（単一flush点の罠）

**What:** `dispatch_input`の冒頭にある無条件の`flush_last_commit()`呼び出し（`capi.rs:190`）を、BackSpace固有の判定より**後**に残したままでは、D-160が要求する「BackSpaceは確定しない」という挙動が実現できない。BackSpaceのチェックを関数の最初（`ctrl`/`other`判定の直後、無条件flushより前）に移動する必要がある。

**When to use:** `dispatch_input`のBackSpace分岐（現行`capi.rs:192-199`）の再配置時。

**Example（スケッチ）:**
```rust
// Sketch（このセッションで新規に考案）
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    if !ctrl && !other && keysym == 0xFF08 {
        // D-160: BackSpace never flushes an unsent staged candidate. When there is
        // one, revert to its original romaji (minus the last character) instead of
        // committing (replaces D-13). Nothing is committed, nothing is learned.
        if let Some(mut romaji) = ctx.ctx.take_staged_romaji_for_backspace() {
            romaji.pop();
            ctx.ctx.restore_romaji_buffer(romaji);
            return 1;
        }
        // No staged candidate: ordinary buffer-edit BackSpace, unchanged from today.
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    // The single flush point of D-12, for every other key.
    let flushed = ctx.ctx.flush_last_commit();
    // ... 以下 Pattern 1 のとおり
}
```

`take_staged_romaji_for_backspace`（context.rsの新規メソッドのスケッチ）:
- `state == Input && last_commit.is_some()`（確定表示中）のときだけ`Some(raw_romaji)`を返し、`last_commit`を`take`する。
- `state == Input && last_commit.is_none()`（ただのバッファ編集中）なら`None`を返す——既存の`backspace()`にそのまま処理を委ねる。
- Selecting状態でこの関数を直接呼ぶ設計にはしない（D-161はウインドウを閉じる副作用も要るため、`handle_selecting_key`側に別の窓口を作るのがPattern 3）。

**既存の不変条件との整合:** `context.rs:572-575`と`:602-605`の`debug_assert!(self.last_commit.is_none() || self.romaji_buffer.is_empty(), ...)`は「`last_commit`がSomeならromaji_bufferは空」という不変条件を守っている。D-160の新メソッドは`last_commit`を`take`した直後に`romaji_buffer`へ値を設定するため、この不変条件（「Someの間はバッファは空」）に違反しない——`take`した時点で`last_commit`は既に`None`になっている。

### Pattern 3: D-161（選び直し中のBackSpace）を`handle_selecting_key`のD-09テーブルに追加する

**What:** 現状`handle_selecting_key`（`capi.rs:95-156`）のD-09キー表にBackSpaceは無く、「その他のキー」としてフォールバック（`capi.rs:381-394`、`confirm()`してから`dispatch_input`に再投入）される。D-161はここに専用分岐を追加し、`confirm()`を経由せずに直接「候補ウインドウを閉じて元のローマ字へ戻る」処理を行う。

**When to use:** `handle_selecting_key`のCtrl分岐が終わった直後、Space/Enter/Escの判定と並ぶ位置（`capi.rs:142-153`付近）。

**Example（スケッチ）:**
```rust
// Sketch（このセッションで新規に考案）。挿入位置は capi.rs:142 の if keysym == 0x20 の前後。
if !ctrl && !other && keysym == 0xFF08 {
    // D-161: closes the candidate window and reverts to the original romaji (minus
    // its last character), matching D-160. Nothing is committed, nothing is forwarded.
    ctx.ctx.cancel_reselection_to_romaji_backspace();
    return true;
}
```

`cancel_reselection_to_romaji_backspace`（context.rsの新規メソッドのスケッチ）は、`begin_reselect()`が`last_commit`を`clone`するだけで`take`していない（Pattern本文の逐語引用参照）ことを利用し、Selecting状態のときも`self.last_commit`が依然としてSomeであることを前提に、Pattern 2の`take_staged_romaji_for_backspace`相当のロジックを呼んだ上で`state`をInputに戻し`candidates`をクリアする。**Pattern 2のメソッドと処理の大部分が重複するため、実装時は共通のprivateヘルパーへ切り出すことを推奨する**（`fn revert_last_commit_to_romaji(&mut self) -> Option<String>`のような形。命名はClaude's Discretion）。

### Recommended Project Structure
```
libsekka/
├── src/
│   ├── capi.rs      # dispatch_input（D-158/D-160の再構成）、handle_selecting_key（D-161追加）
│   │                 # 新規テスト: 印字キー連結（D-158）、BS再設計（D-160/D-161）
│   └── context.rs   # LastCommit.raw_romaji（D-160）、confirm/convert_and_stageの保存経路、
│                     # 新規メソッド（commit_with_trailing_char等、命名はDiscretion）
fcitx5-sekka/
└── src/sekka.cpp    # D-158をlibsekka単独で実装する場合は無変更（Pattern 1採用時）。
                      # sekka.cpp:148-150 のコメントのみD-166で訂正
e2e/
├── test_key_operations.py   # D-158/D-160のアサーション変更（Test Inventory節）
├── test_edge_cases.py       # D-158のアサーション変更（Test Inventory節）
└── (新規 or 既存への追記)   # D-161のE2E（候補ウインドウ表示中BS）
```

### Anti-Patterns to Avoid
- **BackSpaceの新分岐を、既存の無条件`flush_last_commit()`呼び出しの**後**に置く:** D-160が要求する「確定しない」が実現できず、単に「確定してからロールバックする」という別の（学習を誤って記録しうる）挙動になる。BackSpace判定は必ず`dispatch_input`の冒頭、無条件flushより前に置く（Pattern 2）。
- **D-158の連結ロジックがC++側の`Key::keySymToUnicode`に依存する設計にする:** libsekka単独で完結できる（Pattern 1）にもかかわらずC++側を変更すると、C ABIまたは`sekka.cpp`の構造変更が必要になり、Discretionの「できれば変えない」に反する。
- **`commit_with_trailing_char`のようなD-158新規メソッドが内部で`flush_last_commit()`を独自に呼び、`dispatch_input`冒頭の`flushed`変数と結果が食い違う設計にする:** 二重flushの罠（Pattern 1本文、Pitfall 2）を参照。`commit_raw_romaji()`の既存パターン（内部で再度flushを試みても`committed_output`が上書きされない設計）に倣うこと。
- **`other_keys_in_the_commit_display_state_commit_and_forward`（capi.rs:1358）を「D-158/D-160関連だから」という理由だけで機械的に書き換える:** このテストは矢印キー（0xFF53）のみを対象とし、D-158/D-160のどちらにも影響を受けない（Summary参照）。無関係なテストまで手を広げると、実際に変更が必要な箇所との差分が見えにくくなる。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| keysym→印字可能文字の判定 | X11 keysymの完全なテーブルや`Key::keySymToUnicode`相当の新規実装 | ASCII印字可能域（`0x20..=0x7E`）の範囲チェックのみ（`is_romaji_char`と同じ前提） | D-158の対象はASCII記号とスペースに限られる（本家の`sekka-skip-chars`同様、非ASCIIの印字可能keysymは対象外——Open Questions参照）。範囲チェックで必要十分 |
| 実機UAT用の隔離fcitx5起動スクリプト | 新しいシェルスクリプトをゼロから書く | `/tmp/sekka-uat/start.sh`/`stop.sh`/`app.sh`（既存、このセッションで読んで動作原理を確認済み。安全ガード〈`/proc/*/exe`実体名判定、起動順序の注意〉も既に実装済み） | D-156が要求する手順そのものが既に存在する。フェーズ内では「ログ取得オプションの追加」と「リポジトリ内への恒久化（Claude's Discretion）」だけが新規作業 |
| Wayland実機でのcommit/forward順序ログ取得 | 独自のパケットキャプチャや合成イベント監視ツール | fcitx5本体の`--verbose waylandim=5,key_trace=5`（ログカテゴリ`waylandim`はこのセッションでWebFetch確認済み）＋クライアント側`WAYLAND_DEBUG=1`（libwayland-client組み込み） | fcitx5自身が`--help`で案内する標準の診断手段（このセッションで`fcitx5 --help`を実行し確認済み）。独自ツールは過剰 |
| E2Eでのキー送信・シグナル待受 | 新しいDBusヘルパー | `e2e/dbus_helpers.py`の`process_key`/`drain_all`/`send_text`（既存） | D-158/D-160/D-161のいずれの新規E2Eも、既存のテストファイル（`test_key_operations.py`等）が使っているのと同じヘルパーで書ける |

**Key insight:** 本フェーズは新規サブシステムの追加ではなく、既存の1関数（`dispatch_input`）とその周辺データ構造（`LastCommit`）の再編である。判定ロジック（keysym範囲チェック）もログ取得手段（fcitx5組み込みの`--verbose`）も、既存の仕組みをそのまま使えば十分で、新しく作るべきものは「D-158/D-160/D-161それぞれの新規contextメソッド」と「実機ログ取得のための起動スクリプトへの1行追加」だけである。

## Test Inventory（D-164の候補精査、このセッションで全件直読）

### capi.rs（Rust単体テスト）

| テスト | 場所 | 現在の内容 | D-158/D-160/D-161適用後 |
|---|---|---|---|
| `non_character_keys_during_input_commit_the_romaji_and_forward` | `capi.rs:1146-1166` | keysym`0x20`(Space)のみをテスト。バッファ"hi"→Space→CommitString="hi"、forward=1 | **全面変更**（D-158）: CommitStringは"hi "（末尾に半角スペース連結）、forwardは0になるべき |
| `other_keys_in_the_commit_display_state_commit_and_forward` | `capi.rs:1358-1382` | keysym`0xFF53`(Right矢印)のみをテスト | **変更不要**（矢印はD-162対象外、印字不可）。このセッションで確認した訂正点（Summary参照） |
| `other_non_character_keys_in_selection_mode_commit_and_forward` | `capi.rs:2014-2039` | `[0xFF53(Right), 0xFF09(Tab), 0xFF08(BackSpace)]`をループでテスト。全てCommitString+forward=1を期待 | **BS部分のみ変更**（D-161）: `0xFF08`をループから外し、専用テストへ分離。Right/Tabは変更不要 |
| `a_non_character_key_in_the_commit_display_state_commits_and_forwards` | `capi.rs:2083-2122` | `[Enter, Space(0x20), Escape, Tab, Right, Ctrl+a]`をループでテスト。全てCommitString+forward=1を期待 | **Space部分のみ変更**（D-158）: `0x20`をループから外し、専用テストへ分離。他5件は変更不要 |
| `backspace_in_the_commit_display_state_commits_the_word_and_forwards` | `capi.rs:2125-2145` | 確定表示状態でBS→CommitString="か"、forward=1（D-13） | **全面変更**（D-160）: CommitStringは出ない（`poll_output`はNull）、forwardは0、preeditは元のローマ字（"Ka"）から1文字削った"K"になるべき |

**新規に追加が必要（既存テストのバリエーションでは覆えないケース）:**
- D-158: Ctrl/Alt/Superが**押されていない**印字記号（`+`、`` ` ``、`=`等）が、ローマ字バッファ非空の状態で単独commitされ、forwardされないこと（todo症状2そのもの。既存テストには`+`単体を使うものが無いことをこのセッションで`grep`確認済み）。
- D-158: 確定表示中に印字記号を押した場合の連結（例: 「か」+`(`→「か(」）。
- D-160: 確定表示中のBSでpreeditが元のローマ字に戻り、末尾1文字が消えること。さらにBSを押し続けてローマ字を消し切った後のBSが未消費になり、その後の文字キー入力が正常な新規入力として扱われること。
- D-160: 選び直しでEnter/C-mを押して確定表示にした語も、同じ元のローマ字に戻ること（`confirm()`が古い`last_commit`の`raw_romaji`を引き継ぐことの回帰テスト、Pattern本文の逐語引用参照）。
- D-161: 候補ウインドウ表示中のBSでウインドウが閉じ、preeditが元のローマ字から1文字削られた状態に戻ること。

### e2e（隔離DBus、D-158/D-160の対象になるアサーション）

| テスト | 場所 | 対象キー | 変更内容 |
|---|---|---|---|
| `test_確定表示状態の非文字キーはコミットに続けて転送される`（`NON_CHAR_KEYS`パラメトライズ） | `e2e/test_key_operations.py:317-336` | `[Enter, Space, Esc, Tab, RightArrow]` | Spaceのみパラメトライズから除外し、専用テストへ（D-158） |
| `test_ローマ字入力中の非文字キーはローマ字のまま確定して転送する` | `e2e/test_key_operations.py:439-452` | Space | **全面変更**（D-158）: "nihongo "が1回で確定、forwardなし |
| `test_記号のみのバッファがSpaceでraw確定される` | `e2e/test_edge_cases.py:120-145` | Space | **全面変更**（D-158）: "." + " " = ". "が1回で確定、forwardなし |
| （BS関連の既存E2E） | — | — | このセッションで`grep`した結果、`e2e/*.py`にBackSpaceを使うテストは`test_latency.py:57`/`test_full_dict_latency.py:97`の2件のみで、いずれも**確定表示状態ではない単純なバッファ編集**（`d`で新規入力を開始した直後のBS）であり、D-160/D-161の対象外と確認した。候補ウインドウ表示中のBSを検証するE2Eは現状**存在しない**——D-161用に新規作成が必要 |

**確認済み（変更不要と判定）:** `test_確定表示状態の文字キーは転送されず新しい入力の1文字目になる`（`e2e/test_key_operations.py:349-370`、`CHAR_KEYS`）はD-158と無関係——これは「確定直後の空バッファへの新規文字入力」であり、「未送信の確定文字列への連結」ではない。`未変換ローマ字がEscで非文字キー転送されそのまま確定する`（`e2e/test_edge_cases.py:95-115`）はEscのみでD-162（変更なし）の対象。`test_候補のラベルがすべて空文字列である`（`e2e/test_candidate_ui.py`）にBS固有のアサーションは無い（`grep`で確認済み）。

## Common Pitfalls

### Pitfall 1: WebFetch経由のfcitx5ソース確認を「直読」と同列に扱う

**What goes wrong:** このセッションで`waylandimserverv2.cpp`/`waylandim.h`/`waylandimserverbase.cpp`をWebFetch経由（要約する小型モデル）で確認したが、これは`Read`ツールでの逐語確認ではない。実際、CONTEXT.mdが引用する行番号（master由来、`keyCallback`は539行）と、このセッションでWebFetchが報告した5.1.16タグの行番号（`keyCallback`は484-530行）が食い違う——ロジックは一致しているが、行番号をそのまま次のフェーズや実装コメントに転記すると誤りになる。

**Why it happens:** WebFetchは取得したHTMLページ全体を小型モデルが要約する仕組みであり、正確な行番号の逐語抽出よりも内容の要約に強い。ソースコードのように「1行のズレが致命的」な情報には本質的に不向き。

**How to avoid:** 実装時にfcitx5本体のソースの正確な行番号が必要な場合は、`nix-store`や`fetchFromGitHub`等でソースtarballを実際に取得して`Read`ツールで確認するか、D-155の実機ログ自体（`--verbose waylandim=5`の出力）で挙動を直接観測する。本RESEARCH.mdのfcitx5本体ソースに関する記述は全て「ロジックの存在確認」の水準であり、行番号は目安として扱うこと。

**Warning signs:** 実装コメントやコミットメッセージに、このセッションでWebFetch経由で確認した行番号（484-530、596-611、613-640等）がそのまま転記されている。

### Pitfall 2: `commit_with_trailing_char`のようなD-158新規メソッドで二重flushの罠を踏む

**What goes wrong:** `dispatch_input`は既に冒頭で`flush_last_commit()`を1回呼んでいる（`capi.rs:190`）。D-158の新規メソッドがこの呼び出し結果を再利用せず、独自にもう一度`flush_last_commit()`ないし`commit_raw_romaji()`を呼ぶ設計にすると、「1回目のflushで確定した文字列」と「2回目の呼び出しが返す文字列」がズレる可能性がある。

**Why it happens:** 既存の`commit_raw_romaji()`（`context.rs:360-374`）自体が内部で`flush_last_commit()`を呼んでおり、これが「二重に呼んでも安全」なパターンとして既に存在するため、新規メソッドも同じパターンを踏襲すればよいと誤解しやすい。しかし`commit_raw_romaji()`が安全なのは「最終的に`self.committed_output`に書き込むのが常に同じフィールドである」という設計のおかげであり、D-158のように「連結する文字を追加で持つ」新しい責務が加わると、この前提を保ったまま実装する意識的な設計が必要になる。

**How to avoid:** Pattern 1本文で示したとおり、新規メソッドは`commit_raw_romaji()`を1回呼び、その戻り値（bool）だけを使って「確定済みの`self.committed_output`に`ch`を`push`する」という順序に統一する。独自に`flush_last_commit()`を再度呼ばない。

**Warning signs:** 新規メソッドの実装に`flush_last_commit()`や`commit_raw_romaji()`の呼び出しが2回以上登場する、または`dispatch_input`側で計算済みの`flushed`変数を使わずに再計算している。

### Pitfall 3: BackSpace分岐の移動で、既存の「ただのバッファ編集」BackSpaceまで壊す

**What goes wrong:** D-160/D-161の実装でBackSpace判定を`dispatch_input`の冒頭に移動する際、「`last_commit`がNoneのときは既存の`backspace()`にそのまま委ねる」という分岐を忘れると、ローマ字バッファの通常編集（例: "kan"と入力中にBSで"ka"に戻す、`backspace_deletes_one_romaji_character`テスト、`capi.rs:1384-1409`）まで壊れる。

**Why it happens:** D-160/D-161はどちらも「確定表示中・選び直し中」というSome(last_commit)の場合のみを変更対象にしているが、実装時に「BackSpaceは全部新ロジックに置き換える」と誤解すると、Noneの場合の既存の正しい挙動まで巻き込んでしまう。

**How to avoid:** Pattern 2のスケッチのとおり、新しいBackSpace分岐は必ず「`last_commit`がSomeか」で最初に分岐し、Noneの場合は既存の`ctx.ctx.backspace()`をそのまま呼ぶ。`backspace_deletes_one_romaji_character`（`capi.rs:1384-1409`）が引き続き緑であることを確認する。

**Warning signs:** `backspace_deletes_one_romaji_character`が赤くなる、またはローマ字バッファ編集中のBS長押しで挙動が変わる。

### Pitfall 4: `other_keys_in_the_commit_display_state_commit_and_forward`を誤って書き換える

**What goes wrong:** D-164の候補リストにこのテスト名が挙がっているため、機械的にアサーションを変更してしまうと、実際には無関係な矢印キー（0xFF53）のテストを壊すか、あるいは意味のない変更（差分だけ増えてレビューが困難になる）を生む。

**Why it happens:** テスト名だけを見て「commit_display_state関連＝D-158/D-160の対象」と早合点しやすい。

**How to avoid:** 実装前に、変更対象の5件それぞれが実際にどのkeysymをテストしているかを確認する（Test Inventory節を参照）。このテストは変更不要と確認済み。

**Warning signs:** `git diff`にこのテストの変更が含まれているが、変更理由がSUMMARYに書かれていない、または矢印キー以外のkeysymが新たに追加されている。

### Pitfall 5: `sekka.cpp:148-150`のコメント訂正を、D-155の実機ログを取る前に確定的な表現で書いてしまう

**What goes wrong:** D-166は「commit が forward より先に届くことを fcitx5 が保証する」というコメントを「ログの結果に合わせて訂正する」ことを要求している。しかしこのセッションの調査（STACK.mdの既存研究＋今回のWebFetch確認）はあくまで**構造的な仮説**（waylandimには`KeyEventOrderFix`のような順序保証機構が無い、commitとforwardは別プロトコル）であり、D-155の実機ログで実際に順序が崩れることを見ていない段階で断定的なコメントを書くと、後で実機ログが「実は順序は保たれていた」と示した場合に再度訂正が必要になる。

**Why it happens:** 既存研究（STACK.md/ARCHITECTURE.md/PITFALLS.md）の記述が詳細で説得力があるため、実機ログを取る前に「もう答えは分かっている」と錯覚しやすい。

**How to avoid:** D-166のコメント訂正タスクは、D-155の実機ログ取得タスクの**後**に置く。コメントには「実機ログ（日付）で確認: waylandim経由では...」のように、いつ・どう確認したかを明記する。

**Warning signs:** コメント訂正のコミットが実機ログ取得のコミットより先に作られている。

## Code Examples

上記Architecture Patternsの3つのスケッチ（Pattern 1〜3）が、D-158/D-160/D-161それぞれの実装方針の中心である。ここでは実機ログ取得コマンドの具体例を示す。

### 実機ログ取得（D-155）: fcitx5側

```bash
# Source: このセッションで `fcitx5 --help` を実行して確認したオプション仕様、
# および waylandim.h:88 (`FCITX_DECLARE_LOG_CATEGORY(waylandim)`) の
# カテゴリ名（このセッションでWebFetch経由、LOW〜MEDIUM confidence）。
# /tmp/sekka-uat/start.sh の nohup 起動行に `--verbose` を追加する形を想定。
"$FCITX/bin/fcitx5" \
  --ui=classicui \
  --enable=sekka,keyboard,classicui,waylandim,wayland,dbusfrontend,dbus,notifications \
  --disable=spell,kimpanel,xim,xcb,quickphrase,fcitx4frontend,virtualkeyboard,notificationitem,clipboard,ibusfrontend,imselector,unicode,emoji \
  --verbose waylandim=5,key_trace=5 \
  -d >>"$ISO/log/fcitx5.log" 2>&1 &
```

`key_trace`はfcitx5組み込みの標準カテゴリ（`fcitx5 --help`の出力に明記、このセッションで確認済み）で「fcitxが受け取ったキーイベントを表示する」。`waylandim`カテゴリは`WAYLANDIM_DEBUG()`マクロ経由のログを出すが、このセッションのWebFetch確認では**`sendKeyToVK`/`forwardKeyDelegate`自体の内部にログ呼び出しは無い**（キー受信時のログ`event.key().toString()`はあるが、仮想キーボードへの実際の送出タイミングは別途`WAYLAND_DEBUG=1`のワイヤレベルログで補う必要がある）。

### 実機ログ取得（D-155）: クライアント側

```bash
# Source: libwayland-client組み込みの標準デバッグ環境変数（一般知識、CITED不要の
# 公知情報。/tmp/sekka-uat/app.sh の実行時に追加する）。
WAYLAND_DEBUG=1 env -i HOME=... /tmp/sekka-uat/app.sh alacritty 2>alacritty-wayland-debug.log
```

`WAYLAND_DEBUG=1`はWaylandクライアントライブラリのワイヤプロトコルダンプを標準エラーに出す。`zwp_text_input_v3.commit_string`/`.done`と`zwp_virtual_keyboard_v1.key`の実際の到着順序をここで確認する（D-155が要求する「commitString・preedit・仮想キーボードのキーの順序」の記録そのもの）。

## State of the Art

本フェーズは外部技術の変遷とは無関係な内部リファクタリングである。参考として、fcitx5生態系の他エンジンの慣行との比較を記す（`.planning/research/STACK.md`の既存調査、このセッションで再確認はしていないがMEDIUM confidenceとして引用）。

| Old Approach | Current/Recommended Approach | When Changed | Impact |
|--------------|------------------------------|---------------|--------|
| Sekka独自の「確定してから同じキーを`forwardKey()`で再送する」パターン（D-03由来） | 印字可能キーは確定文字列へ連結し`forwardKey()`を呼ばない（D-158）。印字不可キーは現状維持 | 本フェーズ | fcitx5-skk/cskk/anthy/rime/mozcの5エンジンはいずれも`forwardKey()`を一度も呼ばず、未消費キーは`filterAndAccept()`を呼ばないことでfcitx5コアの標準配送に委ねている（STACK.md、このセッション未再検証・MEDIUM）。D-158はSekkaの印字可能キー経路をこの標準パターンに近づける（ただし完全な出力保存経路〈素通し〉ではなく連結commitを選んでいる点で独自） |

**Deprecated/outdated:** D-13（確定表示中のBSはconfirmしてforward）はD-160に置き換わる。旧D-13のコメントはコードから削除せず「D-160で置き換えた」と履歴が追える形にする（D-166）。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | fcitx5 5.1.16タグの`keyCallback`/`sendKeyToVK`/`forwardKeyDelegate`/`mayCommitAsText`/`PreferKeyEvent`の行番号・ロジックは、このセッションでWebFetch（`raw.githubusercontent.com`経由、要約する小型モデル）を使って確認したものであり、`Read`ツールでの逐語確認ではない（classify-confidence seamでも`webfetch`はLOW）。ロジックの存在自体（キーが最終的に`sendKeyToVK`に合流すること、`PreferKeyEvent`の既定値がtrueであること）はCONTEXT.mdのD-155前提と整合しているが、行番号はCONTEXT.md記載（master由来）と食い違う | Summary、Pitfall 1 | 実装コメントに誤った行番号を書いてしまう程度で、修正の方向性自体への影響は無い（Pitfall 1で対処法を明記） |
| A2 | fcitx5 5.1.16と5.1.19の間で`src/frontend/waylandim/`配下のファイルが一切変更されていない、という判断は、GitHubの比較パッチ（`compare/5.1.16...5.1.19.patch`）をWebFetch経由で「'waylandim'という文字列を含む`diff --git`行が無い」と要約させた結果に基づく。パッチ自体を`grep`で確認したわけではない | Summary | 実際には5.1.16と5.1.19でwaylandimの挙動が異なっている可能性が残り、その場合は隔離UAT（5.1.16）での確認結果が実デスクトップ（5.1.19）にそのまま当てはまらない。D-156の実機確認は5.1.19相当の実コンポジタ（Hyprland）に接続するが、fcitx5バイナリ自体は隔離環境の5.1.16を使うため、この食い違いが残る限りD-156の結果は「5.1.16のwaylandim実装がHyprland実機でどう振る舞うか」の確認に留まり、「5.1.19が同じか」は未確認のまま。実装自体への影響は無いが、COMMIT-04の検証範囲の注記としてSUMMARYに残すべき |
| A3 | D-158のPattern 1（keysym値がASCII印字可能域でUnicodeコードポイントと一致するため、C++側の`Key::keySymToUnicode`が不要）という判断は、`is_romaji_char`の既存実装が同じ前提（`keysym as u8 as char`）を使っていることの類推であり、X11 keysym仕様書を直接確認したものではない | Architecture Patterns > Pattern 1 | 万一この前提が崩れる非ASCIIキーボードレイアウト等のエッジケースがあった場合、D-158の対象キーの一部で誤った文字が連結される可能性がある。ただし対象範囲はASCII記号に限定されており、is_romaji_charが既に同じ前提で正しく動いている実績（既存テスト全緑）があるため、リスクは低いと判断する |

**残りの主張について:** `capi.rs`/`context.rs`の全ての引用・行番号・既存テストの内容は、このセッションで`Read`ツールを使い直読して確認した`[VERIFIED]`である。`e2e/*.py`のテスト内容・行番号も同様に直読確認済み。`/tmp/sekka-uat/*.sh`の内容も直読確認済み（実行はしていない）。fcitx5組み込みの`--verbose`/`key_trace`オプション仕様は`fcitx5 --help`の実行結果から直接確認した`[VERIFIED]`である。

## Open Questions

1. **D-158の対象は非ASCIIの印字可能keysym（Latin-1拡張やIME特有の記号）まで含むべきか**
   - What we know: `is_romaji_char`も本家の`sekka-skip-chars`もASCII範囲に限定されている。CONTEXT.mdのD-158の例（`+`、`(`、スペース）も全てASCII。
   - What's unclear: 実際のキーボードレイアウトで、ASCII範囲外の印字可能keysymがCtrl/Alt/Superなしで単独入力される頻度がどの程度あるか。
   - Recommendation: 本フェーズはASCII範囲（`0x20..=0x7E`）に限定して実装し、対象外のケースはこれまでどおり印字できないキーと同じ経路（forward）にフォールバックさせる。範囲を広げる場合は新しいtodoとして記録する。

2. **fcitx5 5.1.16と5.1.19のwaylandim実装差異（Assumptions Log A2）を、D-155/D-156の実機ログ取得タスクの一部として明示的に確認するべきか**
   - What we know: GitHub比較パッチのWebFetch要約では差分なしと出た。
   - What's unclear: 要約の正確性（Pitfall 1と同種の限界）。
   - Recommendation: D-155の実機ログ取得タスクの記録に「使用したfcitx5バイナリのバージョン（隔離UAT=5.1.16）」を明記し、COMMIT-04のUAT結果に「5.1.19相当の検証ではない」旨の注記を残す（プランナー判断）。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo/rustc | `libsekka`単体テスト | ✓ | 1.96.0-nightly（このセッションで実測） | — |
| cmake/ctest | `fcitx5-sekka`単体テスト | ✓ | 4.1.2（このセッションで実測） | — |
| pytest | 隔離DBus E2E | ✓ | 9.0.2（このセッションで実測） | — |
| fcitx5（隔離UAT用バイナリ） | COMMIT-04 | ✓ | 5.1.16、`/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`（このセッションで`fcitx5 --version`実測） | — |
| 実Hyprlandコンポジタ（`WAYLAND_DISPLAY=/run/user/1000/wayland-1`） | COMMIT-04 | ✓（ユーザーの実デスクトップ、常駐） | — | このフェーズの検証では実コンポジタへの接続が必須（D-156）。ヘッドレスsway等の代替は明示的にDeferred |
| `/tmp/sekka-uat/{start,stop,app}.sh` | D-156の手順の土台 | ✓（このセッションで内容を確認、実行はしていない） | 前回セッション（2026-09-22頃）の状態のまま | `/tmp`配下のため再起動で消える可能性あり。Claude's Discretionにより、リポジトリ内への恒久化（例: `docs/`や`scripts/`配下）を検討する余地がある（D-156「この手順をフェーズ内に書き残す」の一部） |
| 実デスクトップfcitx5（5.1.19、systemdユーザーサービス） | COMMIT-04（検証中は一時停止が必要） | ✓（稼働中） | 5.1.19（`/nix/store/kvq6545qxn3brc4r19hn06n99bllkf3a-fcitx5-5.1.19/bin/fcitx5`、`which fcitx5`は5.1.16の開発シェルを指すため別) | 安全プロトコルにより、このセッションでは停止・起動のいずれも実行していない。D-156の手順（`systemctl --user stop/start`）は既存スクリプトに実装済み |

**Missing dependencies with no fallback:** なし。全依存関係がこのセッションで確認済み（fcitx5の起動・停止自体は安全プロトコルにより未実行だが、手順とスクリプトは確認済み）。
**Missing dependencies with fallback:** `/tmp/sekka-uat/*.sh`のみ（`/tmp`配下の永続性への懸念。リポジトリ内への恒久化はClaude's Discretion）。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | cargo test（Rust、`libsekka`）。CTest/GoogleTest（C++、`fcitx5-sekka`、D-158をlibsekka単独実装とする場合は本フェーズでの変更なし）。pytest（E2E、`e2e/pytest.ini`）。手動UAT（Wayland実機、自動テストフレームワークの対象外） |
| Config file | `libsekka/Cargo.toml`（変更不要）。`e2e/pytest.ini`（変更不要）。手動UAT: `/tmp/sekka-uat/*.sh`（Claude's Discretionによりリポジトリへ恒久化する場合は新規パスを決定） |
| Quick run command | `(cd libsekka && cargo test capi::)`（D-158/D-160/D-161関連のみ）、または `(cd e2e && pytest -k "backspace or forward or non_character")`（新規E2Eのファイル名確定後に置換） |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json` `workflow.test_command`、このセッションで直読・確認。変更不要） |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COMMIT-01 | 印字記号（`+`等）がCtrl/Alt/Superなしで単独commitされ、forwardされない（D-158） | unit | `(cd libsekka && cargo test capi::tests::)`（新規テスト名、Test Inventory節） | ❌ Wave 0（新規） |
| COMMIT-01 | ローマ字入力中のスペースが1回のcommitで連結される（D-158、`非_character_keys_during_input...`の全面書き換え） | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest test_key_operations.py)` | ⚠️ 既存テストの書き換え |
| COMMIT-02 | Enter/Esc/Tab/矢印/Ctrl系は現状の確定+転送のまま（D-162、変更なし） | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest test_key_operations.py test_edge_cases.py)` | ✅（既存、無変更で緑を維持することを確認） |
| COMMIT-02 | D-163の止まる条件: 実機ログでこれらのキーでも文字が消えると分かった場合 | manual | D-155のログ取得結果を目視確認。該当すれば`checkpoint:decision`で停止 | 🔲 手動判定タスク（Wave 0でチェックポイントとして計画） |
| COMMIT-03 | 確定表示中のBSが元のローマ字へ戻り1文字削る。確定しない・転送しない・学習しない（D-160） | unit | `(cd libsekka && cargo test capi::tests:: context::tests::)`（新規テスト名） | ❌ Wave 0（新規、既存`backspace_in_the_commit_display_state_commits_the_word_and_forwards`を全面書き換え） |
| COMMIT-03 | 候補ウインドウ表示中のBSがウインドウを閉じ元のローマ字へ戻る（D-161） | unit + e2e | `(cd libsekka && cargo test)` / `(cd e2e && pytest <新規ファイル>)` | ❌ Wave 0（capi新規テスト、E2E新規ファイル——既存E2Eにこのシナリオは無いことを確認済み） |
| COMMIT-03 | 選び直しでEnter/C-mを押して確定表示にした語も同じ元のローマ字に戻る（`confirm()`の`raw_romaji`引き継ぎ回帰） | unit | `(cd libsekka && cargo test context::tests::)`（新規テスト名） | ❌ Wave 0（新規） |
| COMMIT-04 | Wayland実機（隔離fcitx5、実Hyprland）でCOMMIT-01〜03の効果を目視確認 | manual | `/tmp/sekka-uat/start.sh`実行 → `--verbose waylandim=5,key_trace=5`付きログ確認 → `/tmp/sekka-uat/app.sh alacritty`（`WAYLAND_DEBUG=1`付き）で打鍵列を再現 → `/tmp/sekka-uat/stop.sh` | 🔲 手動UAT（D-156の手順は既存、ログオプション追加が必要） |
| — | 3層ゲート全緑（成功基準4の前提） | other | `.planning/config.json` `workflow.test_command`をそのまま実行 | ✅（既存） |

**D-157の明記:** 上表の「e2e」列（隔離DBus）はいずれも「sekka側が正しいcommitString/ForwardKeyの呼び出しパターンを生成すること」の検証であり、Wayland実機（waylandim経由）でその呼び出しが実際にアプリへ正しい順序で届くことの証拠にはならない（隔離E2Eはwaylandimアドオンを有効化しない設計、`.planning/research/ARCHITECTURE.md`「現行の隔離E2Eハーネスはこのバグを観測できるか」節、このセッション未再検証だがMEDIUM confidenceで踏襲）。COMMIT-04の「manual」行が唯一のWayland経由の確認であり、隔離E2Eの全緑は必要条件だが十分条件ではない。

### Sampling Rate
- **Per task commit:** `(cd libsekka && cargo test)`（`capi.rs`/`context.rs`変更のたびに毎回）
- **Per wave merge:** `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`
- **Phase gate:** Full suite green **かつ** COMMIT-04の手動UAT実施記録（D-157: 隔離E2Eの緑だけでは成功基準4を満たさない）

### Wave 0 Gaps
- [ ] `libsekka/src/capi.rs`に新規回帰テスト（D-158: 印字記号の単独commit、既存Space系テスト2件〈`non_character_keys_during_input_commit_the_romaji_and_forward`全面書き換え、`a_non_character_key_in_the_commit_display_state_commits_and_forwards`のSpace部分分離〉）
- [ ] `libsekka/src/capi.rs`/`context.rs`に新規回帰テスト（D-160: 確定表示中BSのローマ字復元、既存`backspace_in_the_commit_display_state_commits_the_word_and_forwards`全面書き換え。D-161: 選び直し中BSのローマ字復元、既存`other_non_character_keys_in_selection_mode_commit_and_forward`のBS部分分離）
- [ ] `libsekka/src/context.rs`に新規回帰テスト（`confirm()`が古い`last_commit`の`raw_romaji`を引き継ぐことの確認）
- [ ] `e2e/test_key_operations.py`/`test_edge_cases.py`の該当アサーション書き換え（D-158、Test Inventory節）
- [ ] `e2e/`に新規テスト（D-161: 候補ウインドウ表示中BSのE2E。既存に同シナリオ無し）
- [ ] `/tmp/sekka-uat/start.sh`相当のログ取得オプション追加（`--verbose waylandim=5,key_trace=5`）。恒久化の要否とパスはClaude's Discretion
- [ ] D-155実機ログ取得タスク（checkpoint、ユーザー実施）
- [ ] D-163止まる条件の判定タスク（checkpoint:decision、D-155のログ結果次第）
- [ ] D-156実機Wayland目視確認タスク（checkpoint、ユーザー実施、COMMIT-04成功基準4の直接的な充足）

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | デスクトップIME、認証機構なし |
| V3 Session Management | no | 該当なし |
| V4 Access Control | no | 該当なし |
| V5 Input Validation | no（既存のkeysym分類ロジックの拡張であり、外部入力の検証境界を新設しない） | 該当なし |
| V6 Cryptography | no | 該当なし |

### Known Threat Patterns for this stack

本フェーズはネットワーク非依存・ローカルのキー処理ロジックの変更であり、新たな脅威面は生じない。`.planning/research/PITFALLS.md`のSecurity Mistakes節（このセッション未再検証、既存研究の引用）が指摘するとおり、唯一注意すべき点は以下。

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| D-158の連結ロジックが、BackSpace等の制御キーまで誤って印字文字として扱ってしまう | Tampering相当ではないが、制御キーの意味（削除操作）が文字として誤ってcommitされる論理エラー | Pattern 1のkeysym範囲チェック（`0x20..=0x7E`）は、BackSpace(0xFF08)・Enter(0xFF0D)・Tab(0xFF09)・Esc(0xFF1B)・矢印(0xFF51-54)を全て自然に除外する（このセッションで各keysym値を確認済み）。D-158の実装が誤って範囲を広げないよう、新規テストで境界値（0x1F/0x20、0x7E/0x7F）を確認することを推奨 |

## Sources

### Primary (HIGH confidence — このセッションで直接`Read`ツールにより確認)
- `libsekka/src/capi.rs`（全体。特に`dispatch_input`〈183-219〉、`handle_selecting_key`〈95-156〉、`is_romaji_char`〈67-84〉、`sekka_context_process_key_event`〈354-400〉、`non_character_keys_during_input_commit_the_romaji_and_forward`〈1146〉、`other_keys_in_the_commit_display_state_commit_and_forward`〈1358〉、`other_non_character_keys_in_selection_mode_commit_and_forward`〈2014〉、`a_non_character_key_in_the_commit_display_state_commits_and_forwards`〈2083〉、`backspace_in_the_commit_display_state_commits_the_word_and_forwards`〈2125〉、`backspace_deletes_one_romaji_character`〈1384〉） — このセッションでRead
- `libsekka/src/context.rs`（`LastCommit`〈244-257〉、`SekkaContext`本体〈259-465〉、`confirm`〈546-581〉、`cancel`〈590-606〉、`convert_and_stage`〈670-716〉、`begin_reselect`〈726-737〉） — このセッションでRead
- `fcitx5-sekka/src/sekka.cpp`（全体、特に`SekkaState::keyEvent`〈74-155〉、`checkAndCommit`〈228-244〉、`updatePreedit`〈184-226〉） — このセッションでRead
- `e2e/test_key_operations.py`（`NON_CHAR_KEYS`/`CHAR_KEYS`パラメトライズ〈303-370〉、`test_ローマ字入力中の非文字キーはローマ字のまま確定して転送する`〈425-452〉） — このセッションでRead
- `e2e/test_edge_cases.py`（`未変換ローマ字がEscで非文字キー転送されそのまま確定する`〈93-115〉、`記号のみのバッファがSpaceでraw確定される`〈120-145〉） — このセッションでRead
- `e2e/test_candidate_ui.py`（BS関連アサーションの不在を`grep`で確認） — このセッションでRead
- `e2e/test_latency.py:51-60`、`e2e/test_full_dict_latency.py:91-97`（BS呼び出しが単純バッファ編集であることの確認） — このセッションでRead
- `.planning/phases/09-backspace/09-CONTEXT.md`（全体） — このセッションでRead
- `.planning/REQUIREMENTS.md`・`.planning/STATE.md`（全体） — このセッションでRead
- `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`（全体） — このセッションでRead
- `/home/yuta/.claude/projects/-home-yuta-Documents-sekka-fcitx5/memory/isolated-fcitx5-run.md`（全体、4日前のメモリと明記されているが、`/tmp/sekka-uat/*.sh`の現物をこのセッションで直接読んで内容が一致することを確認済み） — このセッションでRead
- `/tmp/sekka-uat/start.sh`・`stop.sh`・`app.sh`・`dbus.conf`（全体、読むのみで実行はしていない） — このセッションでRead
- `.planning/config.json`（`workflow.test_command`/`workflow.build_command`） — このセッションでRead
- `fcitx5 --version`（5.1.16）・`fcitx5 --help`（`--verbose`オプション仕様、`key_trace`カテゴリ）・`cargo --version`（1.96.0-nightly）・`ctest --version`/`cmake --version`（4.1.2）・`pytest --version`（9.0.2） — このセッションで実行

### Secondary (MEDIUM confidence — 既存研究文書からの引用、このセッションでは再検証していない)
- `.planning/research/ARCHITECTURE.md`「Bug A」節（`sekka.cpp:142-154`が唯一の統合点であること、forward_keyが立つ3箇所の分類、隔離E2Eがwaylandim経路を観測できない理由） — このセッションで再読・既存の分析と整合を確認
- `.planning/research/STACK.md`（`KeyEventOrderFix`/`InputContextEventBlocker`がdbusfrontendにしか使われていないこと、5エンジンが`forwardKey()`を使わない慣行、Hyprlandの`InputMethodRelay::onCommit`の無言破棄） — このセッションで再読・今回のWebFetch確認と整合を確認
- `.planning/research/FEATURES.md`「Topic 1」（本家・ddskkのBS挙動比較） — CONTEXT.mdのD-160/D-161が既にこの調査結果を反映済み
- `.planning/research/PITFALLS.md`（Pitfall 1〜5、Wayland順序保証・隔離E2Eの限界・BSの正常系とバグの混同・キーリピート） — このセッションで再読

### Tertiary (LOW confidence — WebFetch要約経由、今回新規に取得)
- `raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/frontend/waylandim/waylandimserverv2.cpp`（`keyCallback`/`sendKeyToVK`/`forwardKeyDelegate`の存在とロジック） — このセッションでWebFetch、classify-confidence(webfetch)=LOW、Assumptions Log A1
- `raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/frontend/waylandim/waylandim.h`（`PreferKeyEvent`オプション宣言、`WAYLANDIM_DEBUG`マクロ定義） — 同上
- `raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/frontend/waylandim/waylandimserverbase.cpp`（`mayCommitAsText`関数） — 同上
- `github.com/fcitx/fcitx5/compare/5.1.16...5.1.19.patch`（waylandim関連ファイルの変更なし） — このセッションでWebFetch、Assumptions Log A2

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規パッケージ無し、既存ツールのバージョンは全てこのセッションで実測
- Architecture: HIGH（libsekka/fcitx5-sekka側の変更対象）/ MEDIUM〜LOW（fcitx5本体waylandim経路の詳細、WebFetch経由のため） — 変更対象2ファイル・既存テスト全件はこのセッションで直読して確認済み。fcitx5本体のソース確認はWebFetch要約に依存しており、Pitfall 1で明記したとおり行番号の正確性には留保が要る
- Pitfalls: HIGH — 既存テスト構造を全件精査し、D-164候補のうち実際に変更が要るもの/不要なものを具体的に切り分けた（Test Inventory節）。単一flush点の構造的な罠（Pattern 2/Pitfall 2/3）はこのセッションのコード直読から直接導出した新規の発見

**Research date:** 2026-09-27
**Valid until:** 30日（本フェーズはリポジトリ内部の既存実装の再構成が中心。fcitx5本体のバージョンアップ〈5.1.16→5.1.19やそれ以降〉でwaylandim実装が変わった場合はA2の前提から見直しが必要）
</content>
