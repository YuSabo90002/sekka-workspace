# Phase 11: Alt 素通しと統合検証 - Context

**Gathered:** 2026-09-29
**Status:** Ready for planning

<domain>
## Phase Boundary

Sekka が有効な間、Alt を押しながら打った印字キーを、Alt を外した素の文字としてアプリへ届ける。これで Vim のノーマルモードを、IME を切り替えずに操作できるようにする（ALT-01〜03）。あわせて、Phase 10 の単語登録と Alt 素通しの主要な流れを隔離 fcitx5 の E2E で固め、3層テストゲートを全部通す（TEST-04）。最後に、実デスクトップの設定を書き換えずに Hyprland の実機で目視確認する（TEST-05）。

このフェーズで行うこと:
- Alt＋印字キー（Alt+Shift を含む）を Alt なしの文字として確定する。preedit の各状態での動作を含む。
- Alt＋文字でないキーや、Ctrl/Super が重なった Alt の扱いを固定する（今の D-162 のまま）。
- 単語登録と Alt 素通しの E2E、3層ゲートの全通過、実機 UAT。

このフェーズでは扱わないこと: Alt 素通しの設定トグル（Out of Scope。モードレス設計に反する）、fcitx5 のグローバルホットキーに取られる Alt 系キー（Sekka に届かない）、登録語の削除（REG-F1）、学習の MRU 化、Claude Code のチャット入力で確定が消える件。

</domain>

<decisions>
## Implementation Decisions

### 前提（fcitx5 の実装と既定値から導かれる制約。我々の選択ではない）
- **D-184 [informational]（Alt を外す手段は、テキストとしての確定だけ）:** fcitx5 の Wayland（input-method-v2）フロントエンドでは、`forwardKey` は仮想キーボードのキーとして送られ、修飾キーの状態は物理的に押されているものがそのまま付く（`/tmp/fcitx5-repo/src/frontend/waylandim/waylandimserverv2.cpp:630-651`、`sendKeyToVK`）。`PreferKeyEvent` は **fcitx5 の既定値**で `true` なので（`waylandim.h:37-40`）、Alt を外したキーを `forwardKey` しても、Alt を押している間は Alt+d としてアプリに届く。したがって Alt を外す手段は `commitString` で文字として確定することだけになる。文字にできないキー（Enter・Esc・BS・Tab・矢印）からは Alt を外せない。fcitx5 自身も `\n \b \r \t \033 \x7f` はテキストにしない（`waylandimserverbase.cpp:35-48`）。
  - 研究担当は、インストール済みの fcitx5（5.1.16 / 5.1.19）でもこの動作が同じか、DBus フロントエンド（GTK/Qt の im-module）では `commitString` がどう届くかを確かめること。

### Alt＋印字キー（ALT-01 / ALT-02）
- **D-185（Alt＋印字キーは、Alt を外した文字をテキストとして確定する）:** 対象は、Alt 以外に Shift しか付いていない印字キー。preedit の状態ごとの動作は次のとおり。

  | 状態 | 打鍵 | 今の動作 | 新しい動作 |
  |---|---|---|---|
  | 空 | `Alt+d` | 未消費で、アプリに Meta-d が届く（端末なら `ESC d`） | `d` を確定 |
  | ローマ字入力中 `Kanj` | `Alt+d` | `Kanj` を確定して Meta-d を転送 | `Kanjd` を1回で確定（D-03 どおりローマ字のまま） |
  | 確定表示中（漢字） | `Alt+d` | 漢字を確定・学習して Meta-d を転送 | `漢字d` を1回で確定（D-12 の学習はそのまま） |
  | 候補ウインドウ中 | `Alt+d` | 選んでいる候補で決めて Meta-d を転送 | `候補d` を1回で確定 |
  | 登録中 | `Alt+d` | 何もしない | 何もしない（D-177 のまま） |

  - 前の文字列と同じ確定にまとめるのは D-158 と同じ形。確定文字列と転送キーの競合（D-155）が起きない。
  - 空のときも消費して確定する（D-158 の「空なら未消費で素通し」とは違う）。未消費にすると、アプリに Alt 付きのまま届いてしまうため。
  - 候補ウインドウ中の D-09 の表のキー（`Alt+Space`・`Alt+n` など）も、Alt 付きなので表には当たらず、上の「候補ウインドウ中」の行に従う（今の `handle_selecting_key` が Alt 付きを「その他のキー」として扱うのと同じ）。
  - — **Reversibility:** reversible — libsekka の分岐と、C++ 側の確定経路に閉じている。公開 C ABI の意味を変える場合でも、戻り値の範囲の中で済む見込み。

- **D-186（Alt+Shift＋キーは、Shift を効かせた文字にする。S1）:** `Alt+Shift+d` → `D`、`Alt+Shift+;` → `:`。keysym がすでに Shift を効かせた値（`D`、`colon`）で届くので、それを文字にする。Vim の `D` `G` `A` `:` を使うための前提。
  - 採らなかった案: S2（Shift も外して `d`）、S3（今までどおり Alt 付きで届ける）。

### Alt＋文字でないキーと、修飾キーの重なり（ALT-03）
- **D-187（Alt＋文字でないキーは今までどおり。N1）:** Enter・Esc・BS・Tab・矢印・F キーなどに Alt が付いていたら、D-162 のまま扱う。preedit があれば確定してから Alt 付きのまま転送し、空なら未消費でアプリがそのまま受け取る。
  - 代償（承知済み）: Vim で `:wq` を打ったあと Alt を押したまま Enter を押すと、Alacritty は `ESC CR` を送るので、コマンドが取り消される。Enter の前に Alt を離す必要がある。
  - 採らなかった案: N2（消費して捨てる）、N3（`\r` などの制御文字をテキストとして確定する。アプリによって結果が違い、fcitx5 自身も避けている形）。
- **D-188（Ctrl+Alt・Super+Alt は今までどおり）:** Alt に Ctrl か Super が重なっていたら、D-185 の対象にしない。D-03/D-162 のまま、確定してから Alt 付きのまま転送するか、空なら未消費にする。D-184 により、Alt だけを外して Ctrl+d として届けることはできない。

### 検証（TEST-04 / TEST-05）
- **D-189（TEST-05 の目視確認の項目）:** ROADMAP の2点に4点を足して、合わせて6点を確認する。
  1. Alacritty 上の Vim で `Alt+d` `Alt+d` → `dd`（ROADMAP の項目）
  2. Alacritty 上の Vim で `Alt+3` `Alt+d` `Alt+d` → `3dd`
  3. Alacritty 上の Vim で `Alt+Shift+;` `Alt+w` `Enter`（Alt を離して）→ `:w`
  4. Alacritty 上の Vim で `Alt+j` を押しっぱなしにする → キーリピートで `j` が続く
  5. 確定表示中の `Alt+d` → `漢字d`（Alacritty と gedit の両方）
  6. gedit で単語を登録し、登録した語をもう一度変換する（ROADMAP の項目）
  - 隔離 fcitx5 の実機接続の手順は、既存の UAT（`09-D156-UAT.md`・`10-D170-UAT.md`）と同じ。実 fcitx5 の停止と再開、アプリを隔離 fcitx5 の起動後に立ち上げること、`/proc/*/exe` による判定。

### Claude's Discretion
- **「印字キー」の範囲:** D-158 と同じ ASCII 0x20–0x7E に限るか、`Key::keySymToUnicode` で文字になる keysym（Latin-1 や、JIS 配列の `¥` など）まで広げるか。推奨は D-158 と揃えること。
- **C ABI の形:** 今の `sekka_context_process_key_event` と `committed_output` の経路の中で、Alt を外した文字を確定するか。それとも C++ 側で Alt を判定して、専用の関数を呼ぶか。トリガーキーの判定（`sekka.cpp:131-138`）と同じ層に置くかどうかも含む。空のときに確定するため、`commit_with_trailing_char`（空なら false）とは別の経路が要る。
- **キーを離したときのイベントの扱い:** 消費した Alt+d を離したイベントがアプリへどう届くか。研究で確かめ、問題があれば直す。
- **E2E の置き場所と分け方:** 既存の `e2e/test_printable_key_commit.py`・`e2e/test_key_operations.py` に足すか、`e2e/test_alt_passthrough.py` を新しく作るか。単語登録の E2E を Phase 10 のものからどこまで広げるか。

### Folded Todos
- **Pass through Alt-modified keys as plain keys for Vim**（`.planning/todos/pending/2026-09-27-pass-through-alt-modified-keys-as-plain-keys-for-vim.md`）: このフェーズそのもの。todo に挙がっていた論点は、次のように決着した。
  - Meta 用途との衝突: 設定トグルは作らず、代償を承知で常に有効（PROJECT.md）。
  - バッファ中の扱い: D-185。
  - Shift との組み合わせ: D-186。
  - 実装箇所: Claude の裁量。D-184 の制約の範囲で決める。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### フェーズの範囲と要件
- `.planning/ROADMAP.md` §Phase 11 — Goal と成功基準1〜5
- `.planning/REQUIREMENTS.md` — ALT-01〜03・TEST-04/05。Out of Scope（Alt 素通しの設定トグル、fcitx5 のグローバルホットキー）
- `.planning/PROJECT.md` §Current Milestone v1.3 — 常に有効（案X）を採った理由、本家に相当する機構が無いこと

### 既存の操作モデルの決定（このフェーズで延長・維持するもの）
- `.planning/phases/10-word-registration/10-CONTEXT.md` — D-177（登録中の Alt＋キーは何もしない。Phase 11 への申し送り）、D-178
- `.planning/milestones/v1.2-phases/09-backspace/09-CONTEXT.md` — D-158（印字キーを確定に連結）、D-162（文字でないキー・修飾キー付きは確定してから転送）、D-155/D-163（転送キーの競合）
- `.planning/milestones/v1.2-phases/09-backspace/09-D155-LOG.md` — 確定文字列と転送キーの競合の実機ログ
- D-03・D-09・D-12 は `.planning/PROJECT.md` の Key Decisions 表と、`libsekka/src/capi.rs` のコメントにある

### 実機検証の手順
- `.planning/milestones/v1.2-phases/09-backspace/09-D156-UAT.md` — 実 Hyprland での目視確認の記録の形
- `.planning/phases/10-word-registration/10-D170-UAT.md` — Phase 10 の実機 UAT

### 外部ソース（リポジトリ外）
- fcitx5 `src/frontend/waylandim/waylandimserverv2.cpp:610-651`（`sendKeyToVK` / `forwardKeyDelegate`：仮想キーボード経由で送り、修飾キーは物理的な状態のまま）
- fcitx5 `src/frontend/waylandim/waylandimserverbase.cpp:35-48`（`mayCommitAsText`：制御文字はテキストにしない）
- fcitx5 `src/frontend/waylandim/waylandim.h:37-40`（`PreferKeyEvent` の既定値は true）
- ローカルの写し: `/tmp/fcitx5-repo`（2026-09-25 の master）。インストール済みは `/nix/store/*-fcitx5-5.1.16` と `5.1.19`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `SekkaContext::commit_with_trailing_char`（`libsekka/src/context.rs:465`）: 確定する文字列の末尾に1文字足す。D-185 の「preedit あり」の3行は、この形で済む。空のとき（false を返す）は別に扱う必要がある。
- `SekkaContext::commit_raw_romaji`（`context.rs:430`）と `flush_last_commit`（`:571`）: D-03 と D-12 の確定の経路。
- `would_forward_outside_registration` / `handle_registration_key`（`libsekka/src/capi.rs:391-`）: 登録中に Alt＋キーを消費する経路（D-177）。変えずに残す。

### Established Patterns
- 修飾キーのビット: C++ 側で Ctrl=0x4、Alt=0x8、Super=0x40 に変換して libsekka へ渡す（`fcitx5-sekka/src/sekka.cpp:95-104`、`capi.rs:36-40`）。Shift は渡しておらず、keysym 側で表される。
- Alt/Super 付きは `other` として、`handle_selecting_key`（`capi.rs:118-124`）と `dispatch_input`（`capi.rs:283-340`）の「その他のキー」の経路に落ちる。D-185 はここを分けることになる。
- 転送は `sekka_context_take_forward_key` → `ic_.forwardKey(event.rawKey(), false)`（`sekka.cpp:161-163`）。Alt を外す目的には使えない（D-184）。
- テストは3層（`.planning/config.json` の `test_command`: `cargo test` → `ctest` → `e2e` の `pytest`）。

### Integration Points
- `fcitx5-sekka/src/sekka.cpp::keyEvent`（`:80-165`）: トリガーキーの判定と、libsekka の呼び出し。
- `libsekka/src/capi.rs::dispatch_input` / `handle_selecting_key` / `route_key`: Alt の分岐を足す場所の候補。
- `e2e/`（`test_printable_key_commit.py`・`test_key_operations.py` など）: 隔離 fcitx5 と DBus の E2E。

</code_context>

<specifics>
## Specific Ideas

- 使う場面は、Alacritty 上の Vim のノーマルモード。例: `dd`・`3dd`・`:w`・`j` の押しっぱなし。
- 打鍵の比較: 今は `切替 d d 切替` の4打鍵で、新しい操作は `Alt+d Alt+d` の2打鍵（Alt は押したまま）。
- `:wq` は `Alt+Shift+;` `Alt+w` `Alt+q` のあと、Alt を離して `Enter`。

</specifics>

<deferred>
## Deferred Ideas

- Alt＋文字でないキーから Alt を外すこと（D-184 により、fcitx5 の IME の API ではできない）。必要になれば、`PreferKeyEvent` や仮想キーボードの修飾キーを扱う別の手段を調べる。
- 採らなかった案（記録として）: Alt 素通しの設定トグル（Out of Scope）、N2・N3（D-187）、S2・S3（D-186）。

### Reviewed Todos (not folded)
- **Claude Code chat input loses committed text…**（`2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md`）: 別の不具合で、範囲外。なお、D-185 は確定をまとめて1回にするので、Alt＋印字キーではこの競合は起きない。
- **Decide phase branch model and restore worktree isolation without origin**: ツールの問題で、範囲外。

</deferred>

---

*Phase: 11-alt*
*Context gathered: 2026-09-29*
