# Pitfalls Research

**Domain:** fcitx5 IME エンジン — 確定＋キー転送の競合修正（不具合A）と、学習あいまい候補の順位修正（不具合B）
**Researched:** 2026-09-27
**Confidence:** MEDIUM（fcitx5 開発元ブログ・公式 GitHub issue・関連プロジェクトの PR で複数ソースを突き合わせた部分は MEDIUM。Wayland 側の具体的な競合機構についてはこのプロジェクトのコードから直接確認できないため、該当箇所は個別に LOW と明記する）

## Critical Pitfalls

### Pitfall 1: 「fcitx5 が commit を forward より先に届ける」という保証を額面通り信じる

**What goes wrong:**
`sekka.cpp:148-150` のコメントは「fcitx5 は commitString が forward より先にクライアントへ届くことを保証する」と書いているが、これは **fcitx5 コア側の frontend 実装が持つ保証**であり、「クライアント（アプリ）が実際にその順序で処理する」保証ではない。この差を無視して「fcitx5 側だけ直せば直る」と思い込むと、修正後も TUI アプリ側の受信順・適用順で再び同じ症状が出る。

**Why it happens:**
fcitx5 開発者自身のブログ（"Get event order right"）が説明する保証は、**DBus など同期的に処理できるフロントエンド**が「processKeyEvent の返信が返るまで、そのキーに関するクライアント向けリクエスト（commitString 等）をブロックする」ことで実現されている。ところが LotusInputMethod/fcitx5-lotus の PR #510 が示すように、GTK4 アプリを DBus フロントエンド経由で使う場合でも、**アプリ側（IM モジュール）が DBus の返信（キーが consumed かどうか）と commit-string シグナルを別々の非同期経路で受け取り、アプリの `filter_keypress` が先に consumed 済みキーを処理してしまう**ことで confirm/commit が失われるバグが実際に踏まれている（Vietnamese diacritics の最終文字が欠落）。Wayland 経路（waylandim / virtual keyboard）に至っては、commit は `zwp_text_input_v3` の `commit_string` + `done`（シリアル番号でゲートされる二重バッファプロトコル）で届き、forward（キー転送）は別の仕組みで注入されるため、**両者が同一のワイヤ順序で届く保証自体がそもそもない**。本プロジェクトの症状（候補ウインドウ表示中の BackSpace、`Ctrl` の後の `+`）は Wayland 上の Alacritty/WezTerm という組み合わせで報告されており、まさにこの経路にあたる。

**How to avoid:**
- 「commit → forwardKey」という**同一キーイベント内で2つの別々の宛先（commit 経路と forward 経路）に書く**設計そのものを見直す。todo に書かれている選択肢のうち、(a)「転送せず、キーに相当する文字列を確定文字列へ連結して一括 commit する」は、宛先を1つ（commit のみ）に減らせるため、フロントエンドごとの配送順序に依存しない。BackSpace のように連結できないキーは (a) が使えないため、そのキーだけ扱いを変える（Pitfall 5 参照）。
- (b)「forwardKey の前にフロントエンドへ確定を確実に流す手段を探す」を採用する場合は、fcitx5 の公開 API に实際に flush 相当があるかを **fcitx5 本体のソース（`src/lib/fcitx/inputcontext.cpp` 等）で確認**してから実装する。ブログの説明を根拠に「保証されているはず」で止めない。
- 修正の妥当性は、DBus 隔離環境の E2E だけでなく、実際に症状が出た Wayland 上の Alacritty/WezTerm で目視確認する（Pitfall 2 参照）。

**Warning signs:**
- 修正コミットが `libsekka`/`fcitx5-sekka` 側だけで完結していて、実機 Wayland 上の TUI アプリでの確認記録が無い。
- コメントや PR 説明が「fcitx5 のドキュメント/ブログに保証と書いてあるので直った」で終わっている。

**Phase to address:**
不具合A（確定＋キー転送）の原因究明フェーズ。本家 Sekka の挙動調査より前に、まずこの保証の射程（DBus は成立するが Wayland waylandim / virtual keyboard 経路は未確認）を切り分ける調査を置くべき。

---

### Pitfall 2: 隔離 E2E（DBus フロントエンド限定）だけで「直った」と判定する見せかけの緑

**What goes wrong:**
本プロジェクトの実機検証は、安全上の制約（実デスクトップの fcitx5 設定を壊さないため）により、`fcitx5 --disable=wayland,waylandim,xcb,xim,...` で起動し `InputContext1` を DBus 経由で操作する隔離環境で行っている。ところが症状が実際に報告されたのは **Wayland 上の Alacritty/WezTerm という、まさに `--disable` で無効化した waylandim フロントエンド**の経路である。DBus の `ProcessKeyEvent` は同期的にブロックする（Pitfall 1 参照）ため、そもそも commit/forward の順序問題が起きにくい。したがって、この隔離 E2E に回帰テストを追加して緑になっても、**Wayland waylandim 経路のバグが直った証拠にはならない**（false green のリスク）。

**Why it happens:**
安全制約（`dbus-run-session` 禁止、実デスクトップに触れない）は正当だが、その結果 E2E のカバレッジと実際の不具合の発生経路が一致しなくなっている。これは新しい問題ではなく、`.planning/PROJECT.md` の Context 節にも明記されている既知の制約であり、今回の2つの不具合はどちらもこの制約の外側（waylandim / 実アプリのキー処理）で起きている点が v1.0/v1.1 の不具合と異なる。

**How to avoid:**
- 回帰テストは「隔離 DBus E2E で緑」と「実機 Wayland（隔離 dbus-daemon、専用 HOME/XDG、実デスクトップは触らない）の Alacritty/WezTerm での目視再現テスト」の**両方**をセットで扱い、後者を UAT のチェック項目として明示する。
- 隔離 DBus E2E に追加するテストは「確定文字列とキーの両方が正しい順序で"ic_.commitString"/"ic_.forwardKey"を呼ばれたこと」という**呼び出し順の単体テスト**（capi.rs / sekka.cpp レベル）として位置づけ、「Wayland のクライアント側受信順の証明」だと過大に扱わない。
- 可能なら、libsekka 側の対策（Pitfall 1 の (a) 案：転送せず連結 commit）を選ぶことで、そもそも Wayland 側の配送順序に依存しない実装にし、E2E のカバレッジギャップ自体の影響を減らす。

**Warning signs:**
- UAT / VERIFICATION.md に「隔離 fcitx5 (DBus) で確認」としか書かれておらず、Wayland 上の実アプリでの確認記録が無い。
- 症状の再現条件（Alacritty/WezTerm、surroundingText 非対応）を満たすテストクライアントが E2E ハーネスに存在しない。

**Phase to address:**
不具合A の検証フェーズ（実装フェーズと同一でも可）。回帰テストを書く時点で、この E2E の限界を明記した上で実施する。

---

### Pitfall 3: 「確定＋転送を1イベント内で行う」設計自体を疑わずに対症療法で終わる

**What goes wrong:**
2つの症状（候補ウインドウ表示中の BackSpace、`Ctrl` の後の `+`）はどちらも「その他のキー」分岐で `confirm()`/`commit_raw_romaji()` の後に `forward_key = true` になるという**同じコードパス**（`capi.rs:381-390` と `capi.rs:206-210`）を通っている。ここだけをキーごとに個別修正すると、同じパターンを通る別のキー（今後 `+` 以外の未実装記号が増えたときなど）で同種の不具合が再発する。

**Why it happens:**
「症状1を直す」「症状2を直す」という単位で作業を分けると、根本原因（確定と転送を同一イベント内で別々の宛先に書くという設計）ではなく、症状ごとのパッチ（例: BackSpace だけ特別扱いする、`+` だけ特別扱いする）に落ち着きやすい。todo 自身も「どちらも同じ原因と見ている」と明記している。

**How to avoid:**
- 修正は「その他のキー」分岐全体（`dispatch_input` の confirm→forward 経路）に対して一箇所で適用する。キーごとの特例を増やさない。
- 打鍵列（キー入力の系列）を並べて、修正前後で同じ打鍵数・同じ最終結果になることを示す（ユーザーの既存の指摘スタイルに合わせる）。個別キーごとに打鍵列を確認するのではなく、代表的な打鍵列（BackSpace 系、記号系、それ以外の未実装キー系）を横断して確認する。

**Warning signs:**
- 修正の diff が `is_romaji_char` や BackSpace 判定など特定キーの分岐だけに閉じていて、`confirm()`/`commit_raw_romaji()` と `forward_key` の関係そのものを変えていない。

**Phase to address:**
不具合A の実装フェーズ。原因究明フェーズの結論（Pitfall 1 の (a)/(b)/(c) のどれを選ぶか）を、キー個別ではなく分岐全体に適用する設計として反映する。

---

### Pitfall 4: BackSpace の扱いを再決定する際、「末尾1文字だけ消える」正常系と「全部消える」バグを混同する

**What goes wrong:**
todo に明記されている通り、仕様（D-09/D-13）どおりなら「選択中の候補を確定 → BackSpace がアプリへ転送」で確定語の**末尾1文字だけ**が消えるはずだが、報告された症状は確定語**ごと**消えている。この2つは別の問題（「BackSpace を転送する設計」自体の是非、と「転送の実装が壊れていて全消えする」という実装バグ）であり、D-09 を「BackSpace は転送しない（cancel 扱い）」に変更しただけでは、末尾1文字消しという**意図した動作**まで失われる、あるいは逆に転送の実装バグ自体は直っていない、という取り違えが起きうる。

**Why it happens:**
「候補ウインドウ表示中の BackSpace の扱いを本家を調べた上で決め直す」という milestone の目標と、「確定文字列が消える」というバグ修正が同じ todo・同じ症状記述の中に混在しているため、実装時に両者を1つの決定（例: 単に転送をやめる）で片付けたくなる。

**How to avoid:**
- まず「転送の実装バグ」（Pitfall 1〜3 の対応）を直し、その上で「末尾1文字が正しく消えるか」を確認する回帰テストを追加する。
- その後で D-09 の**設計判断**（BackSpace を転送する/しない）を本家調査と選択肢比較で決め直す。実装バグの修正と設計判断の変更を同じコミットに混ぜない。
- 決定した設計（転送する場合・しない場合）双方について、打鍵列と最終的な表示結果を明示して比較する。

**Warning signs:**
- 「BackSpace は転送しない」に変更した結果、既存の `candidate_list_test.cpp` や capi.rs の BackSpace 系テスト（`backspace_in_the_commit_display_state_*` 等）が意味を失う、または削除されている。
- 変更後の打鍵列で、末尾1文字だけを消したいユーザー操作の打鍵数が増えている。

**Phase to address:**
不具合A の中でも「BackSpace の扱いの再決定」は独立した検討事項として milestone に明記されている。原因究明→実装バグ修正→設計判断（本家調査込み）→回帰テストの順で、実装バグ修正フェーズと設計判断フェーズを分けて計画するとよい。

---

### Pitfall 5: BackSpace の転送方式を変えると、アプリ側のキーリピートと衝突する

**What goes wrong:**
fcitx5 開発者のブログ（"Key repetition and key event handling issue with Wayland input method protocols"）によれば、Wayland では**アプリがクライアント側でキーリピートのタイマーを持つ**ため、IME が最初の BackSpace を横取りしてバッファを消費している間、アプリはリピートタイマーを開始できない。IME 側がバッファを使い切って初めて BackSpace をアプリへ転送すると、そこでようやくアプリのリピートタイマーが始動し、体感で最大 600ms 程度の遅延が生じる。さらに、IME が「見えているテキスト」を編集可能な preedit に変換するタイプの実装では、**アプリ側で自動生成された2回目以降の BackSpace リピートが IME を経由せず直接アプリに届く**ため、想定外の削除が起きるケースもあると説明されている。

**Why it happens:**
X11 はサーバー側でキーリピートを生成するため IME にも複数回イベントが届くが、Wayland はクライアント側リピートが基本であり、IME が最初の1回を握ってしまうと後続のリピートの扱いに構造的なズレが生じる。

**How to avoid:**
- BackSpace の再決定（D-09）を行う際、単発の BackSpace だけでなく「長押しでのリピート」も打鍵列の確認対象に含める。
- 転送方式を変える場合は、リピート中の体感遅延・二重削除が悪化していないかを実機（Alacritty/WezTerm、隔離環境）で確認する。

**Warning signs:**
- BackSpace 長押しのテストケースが無いまま「単発 BackSpace で直った」とだけ確認して完了扱いにする。

**Phase to address:**
不具合A の BackSpace 再決定フェーズ。設計判断の比較表に「長押し時の挙動」を明記する。

---

### Pitfall 6: tier とfrequency の優先順位を単純に入れ替えると、既存の学習挙動テストを壊す

**What goes wrong:**
`sort_candidates`（`candidate.rs:116-127`）は現在 `group_rank → frequency(降順) → tier(昇順) → score` の順。todo の案(a)「tier を frequency より先にする」を機械的に適用すると、`candidate.rs:722`「D-96: tier is compared after frequency and before score」や `candidate.rs:753`「confirming D-96 did not change existing behaviour」とコメントされている既存テスト（`sorting_with_combined_conditions` を含む）が、コメントの前提ごと変わることになる。これは意図した変更だが、**テストの assertion もコメントも書き換えないまま実装だけ変えると、テストが「古い意味のまま」偶然通ってしまう**、あるいは逆に無関係な既存ケースまで一緒に壊れて原因の切り分けが難しくなる。

**Why it happens:**
D-07/D-96 は「学習済み候補がグループ内で勝つ既存挙動を維持するため」という明確な意図を持って frequency を先に置いた決定であり、これを覆すのは軽微な並べ替えではなく**設計判断の変更**である。実装者がテスト修正をコード変更の付随作業として扱うと、意図の記録（D-番号によるコメント更新）が漏れる。

**How to avoid:**
- 案(a)/(b)/(c) のどれを選ぶにせよ、新しい D-番号を発行し、`sort_candidates` のドキュメントコメントと `candidate.rs:722`/`:753` 付近のコメントを新しい優先順位に書き換える。
- 既存テスト `sorting_with_combined_conditions` を「新しい優先順位のもとで何が保証されるか」を表すテストに書き換え、旧 D-96 の意図（tier 0 内での学習優先）が新設計でも成立することを別テストで確認する。
- tier 0（完全一致）内での頻度優先は今回の不具合と無関係なので、これを壊していないことを回帰テストで明示する。

**Warning signs:**
- `candidate.rs` の diff にテストコードの変更が無い、またはコメントだけ古い D-96 の説明が残っている。
- tier 0 内の複数候補（学習頻度違い）の順序を検証するテストが無くなっている。

**Phase to address:**
不具合B（候補順位）の実装フェーズ。本家調査（学習が読み単位かtier単位か）の結論を D-番号として記録してから着手する。

---

### Pitfall 7: 重複候補マージ（`merge_candidate`）が tier を更新しないため、フルクリーンな tier 逆転が起きない

**What goes wrong:**
`context.rs:96-113` の `merge_candidate` は同じ表記の候補が複数経路（完全一致・SymSpell・JW）から来たとき、`frequency` と `score` は最大値で更新するが、**`tier` は最初に挿入された候補の値のまま**である（更新コードが無い）。案(a)（tier を frequency より先に比較する）を実装しても、もし実装順序や呼び出し順序の都合で「fuzzy 経路の候補が先に `all` へ挿入され、後から来た完全一致の同一表記候補がマージされて tier だけ古い（tier 1 のまま）」という経路があると、tier 優先の並べ替えを入れても効果が出ない、または逆に完全一致の候補が誤って tier 1 として扱われる。

**Why it happens:**
`merge_candidate` の設計意図（`learn_pair` は first-wins、`frequency`/`score` は max、`tier` は無言及＝実質 first-wins）は元々「学習の来歴を守る」ためのものであり、tier の優先順位変更を見越して設計されていない。呼び出し順序（完全一致 lookup が SymSpell より必ず先に呼ばれるか）は `context.rs` の呼び出し箇所を実際に確認しないと保証できない。

**How to avoid:**
- 案(a)/(b) を実装する前に、`merge_candidate` 呼び出し元で完全一致（tier 0）が常に SymSpell/JW より先に `build_candidates`/`merge_candidate` へ渡されることをコードで確認する。保証がなければ `merge_candidate` 自体に「tier は最小値を採用する」ロジックを追加する。
- `merge_candidate` の単体テストに「tier の異なる同一表記候補をマージした場合の tier」を明示的に確認するケースを追加する（現状無い場合は追加）。

**Warning signs:**
- `merge_candidate` の diff が `frequency`/`score` のみで `tier` に触れていないのに、案(a)/(b) の効果検証が「候補全体の最終順序」だけで行われていて、マージ後の個別フィールドを確認していない。

**Phase to address:**
不具合B の実装フェーズ、tier 優先順位変更と同じコミット内で確認する。

---

### Pitfall 8: あいまい候補が「一度も学習されない」設計にすると、別の期待を裏切る

**What goes wrong:**
todo の案(b)「頻度が効くのは tier 0 のみにし、fuzzy 経由の候補は頻度を無視する」を選ぶと、症状2（`Moto`→元 の学習後に `Ato` で 元 が優先される）は解消するが、**あいまい検索で毎回同じ入力ミスを繰り返し選び直すユーザーにとって、その候補が永久に upranked されない**という新しい制約が生まれる。これは症状ではなく設計判断だが、「不具合を直したつもりが、別の期待されていた挙動（学習による打鍵数削減）を静かに失っている」ことに気づかれにくい。

**Why it happens:**
案(b)は実装が単純（tier 0 以外は frequency 比較をスキップするだけ）で、症状2 を確実に消すため選ばれやすいが、「あいまい候補が学習されなくなる」というトレードオフが todo 内には書かれているものの、実装時に決定の記録（D-番号・理由）が抜け落ちやすい。

**How to avoid:**
- 案(a)/(b)/(c) の比較表に「あいまい候補が学習可能かどうか」を明示的な列として残し、選んだ案がどちらを選択したかを D-番号のコメントに明記する。
- 本家 kiyoka/sekka が曖昧一致の候補にも学習による昇格を効かせているかを確認し（todo の調査項目2）、本家と異なる挙動を選ぶ場合はその理由を記録する。

**Warning signs:**
- 決定の記録（Key Decisions 相当）に「症状2が消えた」としか書かれておらず、「あいまい候補の学習」への影響が触れられていない。

**Phase to address:**
不具合B の設計判断フェーズ（本家調査を含む）。

---

### Pitfall 9: `phase.complete` が二相にまたがる要件を早期に Complete 化する（本プロジェクト既知の自動化バグ）

**What goes wrong:**
本プロジェクトでは `phase.complete`/`requirements.mark-complete` が、複数フェーズにまたがる要件（例: 「原因究明フェーズ」と「実装・回帰テストフェーズ」に分かれる要件）を、片方のフェーズ完了時点で誤って Complete と書き戻す事象が**過去に4回再発**している（`.planning/PROJECT.md` Key Decisions、FR-005/FR-009/FR-011/FR-012/FR-015 で発生）。恒久的な自動防御は無い。

**Why it happens:**
自動化が「フェーズが閉じた」ことと「要件が満たされた」ことを混同しやすい構造上の問題で、根本修正はまだない。

**How to avoid:**
- 不具合A・不具合Bのどちらも、原因究明と実装・回帰テストを別フェーズに分ける計画になった場合、`04-REQUIREMENTS-GUARD.md` と同様の手運用（要件セクションを実行前に退避 → 実行後に diff → 誤書き戻しがあれば差し戻す）を各フェーズの `phase.complete` 実行前後で行う。
- Active 要件3件（確定+転送、BackSpace再決定、候補順位）が、原因究明フェーズだけで Complete 表示になっていないか、フェーズ遷移のたびに目視確認する。

**Warning signs:**
- `REQUIREMENTS.md`（または `PROJECT.md` の Active 節）が、実装・回帰テストがまだのフェーズ完了時点で該当項目にチェックが入っている。

**Phase to address:**
すべてのフェーズ共通（フェーズ境界のたびに確認）。

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|-----------------|------------------|
| BackSpace や `+` など症状ごとに個別分岐を追加して直す（Pitfall 3） | 該当キーの症状はすぐ消える | 未実装の記号キーが増えるたびに同種の不具合が再発する。分岐が増えるほど D-09/D-13 の見通しが悪くなる | 一時的な hotfix として使い、後続フェーズで「その他のキー」分岐全体の設計修正に必ず戻すことが決まっている場合のみ |
| CR-01 の TOCTOU（Backlog 記載の v1.1 tech debt）を「ついでに」直す | コード近傍を触るついでで効率的に見える | v1.2 の目的（不具合A・Bの修正）に無関係な変更が混ざり、レビュー・切り戻しが困難になる。milestone のスコープ外条項に反する | 常に不可（今回の milestone では明示的にスコープ外） |
| tier 優先順位の変更を `merge_candidate` の tier 未更新のまま入れる（Pitfall 7） | 実装が最小限で済む | マージ経路によって効果が出たり出なかったりする不安定な挙動が残る | 不可。tier の扱いを確認せずに出荷しない |
| E2E 隔離環境（DBus）だけで確認して実機 Wayland 確認を省略する（Pitfall 2） | 検証コストが低い | Wayland waylandim 経路のバグが直っていない可能性を見逃す | 不可（今回の不具合の再現条件そのものが Wayland 上の TUI アプリのため） |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|-------------------|
| fcitx5 コアの commit/forward 順序保証（DBus フロントエンド） | 「fcitx5 が保証しているから直る」と信じて Wayland 側の検証を省く | DBus は同期実装で保証が成立しやすいことを理解した上で、Wayland 側は別途実機確認する（Pitfall 1・2） |
| Wayland waylandim / `zwp_text_input_v3` | commit と forward が同じワイヤ順序で届く前提でコードを書く | `zwp_text_input_v3` は `commit_string`/`preedit_string` が pending 状態で `done` のシリアル番号がゲートする二重バッファプロトコルであることを踏まえ、順序に依存しない設計（転送しない/連結 commit）を優先する（Pitfall 1） |
| GTK4 アプリ + DBus フロントエンド（他プロジェクト事例） | アプリ側の IM モジュールが DBus 返信と commit シグナルを別経路で受け取ることを見落とす | 同種の構成（DBus 経由で commit + forward を両方使う）を採用する場合、LotusInputMethod/fcitx5-lotus PR #510 のように「commit をキーイベント処理から外に出す（0ms タイマー等）」設計を検討する |
| 隔離 E2E（DBus, waylandim 無効化） | 隔離 E2E の緑を Wayland 実機での修正確認の代わりにする | 隔離 E2E は「呼び出し順の単体検証」、実機 Wayland（Alacritty/WezTerm、隔離 dbus-daemon）は「配送順の確認」として役割を分けて両方実施する（Pitfall 2） |
| アプリ側キーリピート（Wayland クライアント側リピート） | BackSpace 転送方式の変更をリピートなしの単発キー入力だけで確認する | 長押しリピート時の体感遅延・二重削除も確認する（Pitfall 5） |

## Performance Traps

本 milestone は不具合修正のみでスケール要件の変更は無く、深刻な性能トラップは想定しにくい。関連する既知事項のみ記載する。

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|-----------------|
| `sort_candidates` の比較キーを1段増やしても、既知の D-97（SymSpell 層の件数上限なし、`かんじ` 等で564〜602候補）と組み合わさると目視での順位検証が煩雑になる | 手動テストで「上から数えて何番目が正しいか」の確認に時間がかかる | 候補数が少ない mini-dict や `inspect-candidates` の出力で tier/frequency を明示表示して検証する。D-97 自体の解消は本 milestone のスコープ外 | 候補数がさらに増える辞書拡張（DICT-V2-01/02、対象外）を行うとき |

## Security Mistakes

本 milestone はネットワーク非依存・ローカル変換のみで、セキュリティ上の新規リスクは薄い。強いて挙げるなら以下。

| Mistake | Risk | Prevention |
|---------|------|------------|
| 不具合Aの修正で「転送せず確定文字列に連結する」方式を選ぶ際、BackSpace のように連結不能なキーまで無理に文字列化する | 制御キーの意味（削除操作）が文字として commit されてしまい、アプリ側の解釈が崩れる | BackSpace 等の非文字キーは引き続き転送し、連結方式は文字キー（`+` のような印字可能キー）に限定する（todo の案(a)自身がこの限定を明記している） |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|--------------|-------------------|
| BackSpace の扱い（転送する/しない）をどちらに倒しても、既存ユーザーの「候補ウインドウ表示中に BackSpace で1文字消す」操作感が変わる | 慣れた打鍵列が通用しなくなる、または逆に期待していた「選択中候補をキャンセルして再入力」ができなくなる | 変更前後の打鍵列と結果を並べて提示し、ユーザー（本人）に選ばせる（既存メモリの「打鍵列を並べて示す」を踏襲） |
| BackSpace の転送方式変更が長押しリピート時の遅延を悪化させる（Pitfall 5） | Alacritty/WezTerm で BackSpace を押しっぱなしにしたときの削除が一瞬止まって見える | 長押しケースを打鍵列テストに含め、体感遅延が悪化していないか確認する |
| tier 優先順位の変更で「あいまい入力からの学習」が事実上効かなくなる（案(b)選択時） | 誤入力を繰り返すたびに毎回候補を選び直す必要が生じ、学習によるショートカットが失われたとユーザーが感じる | 決定内容（あいまい候補が学習可能かどうか）を明示し、必要なら本家 Sekka の挙動を判断材料として提示する |

## "Looks Done But Isn't" Checklist

- [ ] **不具合Aの修正:** 隔離 DBus E2E が緑なだけで、Wayland 上の Alacritty/WezTerm（surroundingText 非対応アプリ）での実機確認記録が無い場合、直った根拠として不十分 — 実機（隔離 dbus-daemon、実デスクトップ非接触）での目視確認を確認する
- [ ] **不具合Aの修正:** BackSpace の「末尾1文字だけ消える」正常系の回帰テストと「確定語ごと消える」バグの再現テストが分離されているか確認する（Pitfall 4）
- [ ] **不具合Aの修正:** BackSpace 長押し（リピート）時の挙動を確認したか（Pitfall 5）
- [ ] **不具合Bの修正:** `merge_candidate` の tier フィールドが優先順位変更後も意図通りに動くことを、マージを経由する候補で個別に確認したか（Pitfall 7）
- [ ] **不具合Bの修正:** 既存テスト `sorting_with_combined_conditions` 等が、新しい優先順位のもとで何を保証するテストに書き換わっているか（コメントの D-96 参照が更新されているか）（Pitfall 6）
- [ ] **不具合Bの修正:** あいまい候補の学習可否について、選んだ案(a)/(b)/(c) のトレードオフが D-番号として記録されているか（Pitfall 8）
- [ ] **両方の修正共通:** 本家 kiyoka/sekka の該当挙動（学習単位、BackSpace の扱い）を調べた記録が、実装より前に残っているか
- [ ] **両方の修正共通:** `phase.complete` によるフェーズ遷移で、まだ実装・回帰テストが済んでいない要件が誤って Complete 表示になっていないか（Pitfall 9）
- [ ] **両方の修正共通:** 単語登録や CR-01 TOCTOU など、milestone のスコープ外項目に手を広げていないか

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|----------------|------------------|
| Pitfall 1/2: Wayland 実機で修正が効いていなかった | MEDIUM | 隔離 DBus E2E の緑を根拠にせず、転送を伴わない代替方式（案(a): 連結 commit）に切り替える。切り替え自体は `dispatch_input` の1箇所に閉じているため影響範囲は限定的 |
| Pitfall 4: BackSpace の再決定で「末尾1文字消し」が壊れた | LOW | D-09/D-13 の変更点を独立コミットに分離しているため、当該コミットのみ revert し、実装バグ修正コミットは残す |
| Pitfall 6/7: tier 優先順位の変更で既存の学習テストが赤くなった | LOW〜MEDIUM | `sort_candidates` と `merge_candidate` の変更点を切り分け、どちらが原因かを既存テストの失敗箇所で特定してから修正し直す。テストで検知できるため深刻化しにくい |
| Pitfall 8: あいまい候補が学習されなくなり、別のユーザー不満が出た | LOW | 案(b)から案(a)（tier優先だが頻度比較は全tierで維持）へ切り替える。D-番号の記録があれば判断の再検討が速い |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|-------------------|----------------|
| 1. commit/forward 順序保証を過信する | 不具合A: 原因究明フェーズ | fcitx5 本体ソース・実機ログで DBus と Wayland waylandim の経路差を確認した記録が残っているか |
| 2. 隔離 E2E の false green | 不具合A: 検証フェーズ（実装フェーズと併走可） | 隔離 DBus E2E の緑に加え、Wayland 実機（隔離 dbus-daemon）での目視確認記録があるか |
| 3. 症状ごとの個別分岐で対症療法にする | 不具合A: 実装フェーズ | diff が「その他のキー」分岐全体に対する設計変更になっているか（キーごとの特例が増えていないか） |
| 4. BackSpace の正常系とバグの混同 | 不具合A: BackSpace再決定フェーズ | 「末尾1文字消し」と「全消えバグ」を分けた回帰テストが両方あるか |
| 5. BackSpace 転送方式変更とキーリピートの衝突 | 不具合A: BackSpace再決定フェーズ | 長押しリピートのテスト・確認記録があるか |
| 6. tier/frequency 入れ替えで既存テストの意味が崩れる | 不具合B: 実装フェーズ | `candidate.rs` のコメント・テストが新しい D-番号と優先順位を反映しているか |
| 7. `merge_candidate` の tier 未更新 | 不具合B: 実装フェーズ | マージを経由する候補の tier を個別に確認するテストがあるか |
| 8. あいまい候補が学習不能になる設計変更の見落とし | 不具合B: 設計判断フェーズ（本家調査込み） | 選んだ案のトレードオフが D-番号として記録されているか |
| 9. `phase.complete` の要件誤 Complete 化 | 全フェーズ共通（フェーズ境界ごと） | フェーズ遷移前後で Active 要件のチェック状態を手動 diff しているか |

## Sources

- [The Road to Fcitx 5: 7 Get event order right — CS Slayer（fcitx5 開発者ブログ、commit/forwardKey の順序保証の設計意図）](https://www.csslayer.info/wordpress/fcitx-dev/the-road-to-fcitx-5-7-get-event-order-right/)
- [Key repetition and key event handling issue with Wayland input method protocols — CS Slayer（Wayland のクライアント側キーリピートと IME の構造的な衝突）](https://www.csslayer.info/wordpress/linux/key-repetition-and-key-event-handling-issue-with-wayland-input-method-protocols/)
- [fix: defer commit out of key event on dbus frontend for GTK4 apps — PR #510, LotusInputMethod/fcitx5-lotus（DBus フロントエンドでも commit と forward の非同期経路差でコミットが失われた実例）](https://github.com/LotusInputMethod/fcitx5-lotus/pull/510)
- [fix(text): the zwp_text_input_v3 done serial gates what is applied — Issue #371, react-native-linux/react-native-linux（text-input-v3 のシリアル番号ゲートで preedit/commit が破棄される機構）](https://github.com/react-native-linux/react-native-linux/issues/371)
- [Can't clear preedit text when using inline IME — Issue #6313, alacritty/alacritty（BackSpace と IME preedit クリアの相互作用の実例）](https://github.com/alacritty/alacritty/issues/6313)
- [wayland: support text-input-v3 for IME — Issue #1772, wezterm/wezterm（WezTerm の text-input-v3 対応状況）](https://github.com/wezterm/wezterm/issues/1772)
- [Using Fcitx 5 on Wayland — fcitx-im.org wiki（waylandim フロントエンドの protocol 構成の概要）](https://fcitx-im.org/wiki/Using_Fcitx_5_on_Wayland)
- 未確認（LOW、要フェーズ内での裏取り）: fcitx5 の forwardKey が Wayland 上で具体的にどのプロトコル経路（virtual-keyboard か waylandim 自身の input-method 経由か）を使って注入されるかは、公開ソースの直接確認ができておらず、本ドキュメントの記述は community 上の間接情報からの推測を含む
- プロジェクト内部ソース: `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`、`.planning/todos/pending/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md`、`.planning/PROJECT.md`、`libsekka/src/capi.rs`、`libsekka/src/context.rs`、`libsekka/src/candidate.rs`、`libsekka/src/dictionary/user_dict.rs`、`fcitx5-sekka/src/sekka.cpp`

---
*Pitfalls research for: fcitx5-sekka v1.2（確定挙動と候補順位の不具合修正）*
*Researched: 2026-09-27*
