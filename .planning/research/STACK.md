# Stack Research — v1.2 確定挙動と候補順位の不具合修正

**Domain:** fcitx5 日本語IME（libsekka Rust + fcitx5-sekka C++20）の不具合修正 — 新規スタック導入ではない
**Researched:** 2026-09-27
**Confidence:** Bug A（確定＋キー転送）は HIGH（fcitx5本体・Hyprlandのソースを直接確認）。Bug Aの「なぜHyprland上のAlacritty/WezTermで起きるか」の最終原因はMEDIUM（複数のソース事実から一貫した仮説を構成したが、隔離環境での実機再現・ログ確認は未実施）。Bug Bは対象範囲外（Rust生態系の追加検討は不要）。

このドキュメントは新しいライブラリ選定ではなく、**fcitx5本体のどのAPI・どのプロトコル層がBug Aに関与するか**、**他のfcitx5エンジンがcommit+転送をどう扱っているか**を、fcitx5・Hyprland・winit・wezternの実ソースで裏付けた調査結果です。バージョンは `fcitx5-sekka` の既存下限（fcitx5 5.1.13+）を前提にしています。

## Recommended Stack

### Core Technologies（Bug A に関与する層）

| レイヤ / API | バージョン | 役割 | 本件との関係 |
|---|---|---|---|
| `fcitx::InputContext::commitString` / `forwardKey` / `updatePreedit` | fcitx5本体 全バージョン共通（`src/lib/fcitx/inputcontext.cpp:433-487`） | addonからクライアントへ文字列確定・キー転送・preedit更新を要求するC++ API | sekka.cppが直接呼んでいる3関数そのもの。**HIGH**: いずれも`InputContextPrivate::pushEvent<...Event>()`を呼ぶだけで、`blockEventToClient_`が立っていない限り即座に`deliverEvent()`→`commitStringImpl()`/`forwardKeyImpl()`/`updatePreeditImpl()`を**同一コールスタック内で同期呼び出し**する（`inputcontext_p.h:38-141`）。つまりsekka.cpp内でのC++呼び出し順（commit→updatePreedit→forwardKey）は、fcitx5本体のレベルでは確実に保たれる |
| `CapabilityFlag::KeyEventOrderFix` + `InputContextEventBlocker` | fcitx5 5.0系で導入（commit `b83372a`, 2022-02-04。5.1.13の957コミット前＝下限より十分古い） | commit文字列と（未filterのまま素通しされる）キーの到達順を、クライアント側の非同期処理から守るための**フレームワーク側の既存の解決策** | **HIGH**: `src/frontend/dbusfrontend/dbusfrontend.cpp:141`のみが使用。クライアントが`KeyEventOrderFix`を宣言すると、`ProcessKeyEvent`一回分の処理全体を`InputContextEventBlocker`で包み、その間に発生した全イベントを`blockedEvents_`に貯め、ブロッカ破棄時に**commit文字列をひとつにまとめて先に`commitStringImpl()`し、その後にforwardKey等を配達**する（`inputcontext_p.h:96-149`）。導入コミットメッセージ本文は「hangulの確定順で、GTK4がsync処理をまだ正しくできないため、commit文字列がキー処理の返信より先に届く必要がある」と明記しており、**「commitがforwardより先に届く」はfcitx5が無条件に保証する性質ではなく、フロントエンドごとに個別対応が要るバグだったことをfcitx5自身が認めている** |
| `waylandim`（`zwp_input_method_v2` + `zwp_virtual_keyboard_v1`） | fcitx5 5.1.13+（本プロジェクトの下限）に同梱、Wayland入力メソッドフロントエンド | Hyprland上のAlacritty/WezTermが実際に使うフロントエンド | **HIGH（構造）/MEDIUM（本件への帰結）**: `commitStringImpl`は`zwp_input_method_v2.commit_string`+`.commit(serial)`（`src/frontend/waylandim/waylandimserverv2.h:101-110`）、`forwardKeyImpl`は**別プロトコル**の`zwp_virtual_keyboard_v1.key()`（`waylandimserverv2.cpp:610-654`の`sendKeyToVK`/`forwardKeyDelegate`）。**`waylandim`には`KeyEventOrderFix`も`InputContextEventBlocker`も一切使われていない**（`waylandimserverv2.cpp`・`waylandim.cpp`をgrepして確認、ヒット0件）。つまりD-Bus/GTK4フロントエンドで必要だった「順序保証の後付け」が、Waylandフロントエンドには存在しない |
| Hyprlandの`CInputMethodRelay`（`src/managers/input/InputMethodRelay.cpp`） | Hyprland（wlrootsベース、text-input-v3/input-method-v2/virtual-keyboard-v1を自前実装） | fcitx5からのWayландリクエストを実際のフォーカスアプリへ中継するコンポジタ側コード | **HIGH（構造）**: `onCommit`ハンドラは`getFocusedTextInput()`が`nullptr`なら**警告もエラーも出さずデバッグログ一行で何もせず戻る**（`InputMethodRelay.cpp:28-34`: `if (!PTI) { LOG(DEBUG, "No focused TextInput on IME Commit"); return; }`）。`getFocusedTextInput()`はフォーカス中サーフェスに紐づく`zwp_text_input_v3`オブジェクトを`m_textInputs`から探すだけなので、**フォーカス先アプリがtext-input-v3をまったく実装していない（＝bindしていない）場合、`commitString()`はコンポジタの時点で無音に消える**。一方`zwp_virtual_keyboard_v1`はシート全体に対する仮想ハードウェアキーボードのエミュレーションで、対象アプリ側のプロトコル対応に一切依存せず常に届く |

### 他のfcitx5エンジンが「確定＋同一イベントでのキー転送」をどう扱っているか

`InputContext::forwardKey()`の呼び出し箇所を5エンジンの現行masterで直接grepした結果（すべてHIGH、ソース直読）:

| エンジン | `forwardKey`呼び出し | 実際のパターン |
|---|---|---|
| fcitx5-skk（`src/skk.cpp`） | **0件** | `skk_context_process_key_event()`がfalseを返す＝未消費のキーは、そもそも`keyEvent.filterAndAccept()`を呼ばない。fcitx5本体の「未filterのキーはそのままクライアントへ通る」という既定動作に委ねている（`skk.cpp:642-672`） |
| fcitx5-cskk（`src/cskk.cpp`） | **0件** | 同上。`keyEvent.filterAndAccept()`を呼ぶのは消費した時だけ |
| fcitx5-anthy（`src/engine.cpp`） | **0件** | `filterAndAccept()`は1箇所のみ、確定文字列とともに消費した場合に限る |
| fcitx5-rime（`src/rimeengine.cpp`） | **0件** | 同上（2箇所とも消費時のみ） |
| fcitx5-mozc（`fcitx-contrib/fcitx5-mozc`, `src/unix/fcitx5/mozc_engine.cc`） | **0件** | 同上（1箇所のみ） |

**含意（HIGH、直接観測に基づく）**: 調査した5エンジンはいずれも「確定してから、同じキーを改めて転送する」という二段階操作を一度も使っていない。「このキーはIMEが処理しない」という結論に達したら**`filterAndAccept()`自体を呼ばずにイベントを未消費のまま返し**、fcitx5本体の通常配送（このキーは元々コンポジタ/クライアントに向かうはずだったものなので、フロントエンドが未消費キーの配送を担う。waylandim単体で言えば`keyCallback`/`repeat()`内の`if (!ic->keyEvent(event)) sendKeyToVK(...)`— `waylandimserverv2.cpp:301-303,540`）に任せている。**`ic_.forwardKey()`をIME側から明示的に呼ぶのは、fcitx5生態系全体で見ても標準的な「確定＋通過」の手段ではない**。Sekka（`sekka.cpp:151-153`）と、fcitx5本体・DBusフロントエンドの内部実装（`instance.cpp:1706-1710`、`waylandimserverv2.cpp`のグラブキー再送）以外に、これを使う実例が見つからなかった。

## Bug A: 確定＋キー転送で確定文字列が消える — 3層の事実

1. **fcitx5本体レベル（HIGH）**: `sekka.cpp:143-153`のコメント「fcitx5はcommitStringがforwardより先にクライアントへ届くことを保証する」は、**C++呼び出し順としては正しい**（`inputcontext_p.h`の同期dispatch）。ただし「クライアントに届く」という結果まで保証しているわけではない。fcitx5自身がこの一段深いところに`KeyEventOrderFix`という別の仕組みを用意しているのは、C++呼び出し順の保証だけでは不十分な実例（GTK4/D-Bus）が実在するからである。
2. **Waylandプロトコルレベル（HIGH構造／MEDIUM帰結）**: `waylandim`はcommitStringとforwardKeyを**別プロトコル**（`zwp_input_method_v2` vs `zwp_virtual_keyboard_v1`）で送る。fcitx5→Hyprland間は同一Wayland接続なので書き込み順は保たれ、Hyprlandの中継コード（`InputMethodRelay.cpp`／`TextInput.cpp`）もシングルスレッドで同期的だが、**この「別プロトコル間の順序保存」はWayland仕様が定めるものではなく、コンポジタ実装の詳細に過ぎない**。fcitx5がD-Bxフロントエンドで専用の順序保証機構を後付けした前例があることを踏まえると、`waylandim`側にその機構が一切無いこと自体がリスクである。
3. **アプリ側の対応状況（MEDIUM、issue tracker由来）**: Hyprlandの`CInputMethodRelay::onCommit`は、フォーカス中サーフェスに有効な`zwp_text_input_v3`が無ければ**確定文字列を無言で捨てる**（`InputMethodRelay.cpp:28-34`）。Alacritzyはwinit経由でtext-input-v3を実装している（`winit-wayland/src/seat/text_input/mod.rs`、`window/state/ime.rs`）が、KWin向けの`enable()`タイミング問題など実装上の不具合が最近まで報告されていた。WezTermのtext-input-v3対応は2022年のissue（[wezterm/wezterm#1772](https://github.com/wezterm/wezterm/issues/1772)、2022-03成立・2022-08クローズ、当時は「nightlyで修正」）から入った比較的新しい機能で、ビルドやバージョンによっては効いていない可能性がある。**「surroundingTextを持たないアプリで起きる」というユーザーの相関観察は、実際には「text-input-v3のenable/preedit状態がフォーカス変化やcommit直後の`updatePreedit`呼び出しと絡んで不安定な実装のアプリ」を指している可能性が高い** — `zwp_virtual_keyboard_v1`はプロトコル対応に関係なく常に届くのに対し、`zwp_input_method_v2`経由のcommitはコンポジタ・アプリ双方の状態に依存するため、非対称に見える。

**この仮説はまだ未検証**（todoの`Solution`セクションが要求する「隔離環境での再現とfcitx5デバッグログ確認」は本調査のスコープ外）。実機検証フェーズでは`WAYLANDIM_DEBUG`ログ（`fcitx5 -d`または`FCITX_LOG_LEVEL=debug`）でcommit_stringとvirtual-keyboard keyの実際の送出順・Hyprland側`InputMethodRelay`のログ（`LOG(Log::DEBUG, "No focused TextInput on IME Commit")`が出るかどうか）を確認することを推奨する。

### 副次的に見つけた注意点（MEDIUM、根本原因の断定はしない）

`WaylandIMInputContextV2::updatePreeditDelegate`（`waylandimserverv2.cpp:660-705`）は、preeditが空になったとき`ic_->setPreeditString(...)`を**呼ばない**が、`ic_->commit(serial_)`は無条件に呼ぶ。したがってsekka.cppの`checkAndCommit()`（1回目の`commit_string`+`commit()`）→`updatePreedit()`（2回目の空の`commit()`）→`forwardKey()`という流れは、`zwp_input_method_v2.commit()`を2回連続で送っている。プロトコル上は空コミットは無害のはずだが、Hyprlandの`onCommit`リスナーが呼ばれる回数が2倍になる点は実機ログで確認しておく価値がある。

## Alternatives Considered（修正方針の選択肢。決定はしない — discuss/plan-phaseの役割）

| 方針 | 内容 | 根拠となった事実 |
|---|---|---|
| (a) キーをcommit文字列へ畳み込む | `+`のような印字可能キーは`forwardKey`を使わず、`commit_raw_romaji()`が生成する文字列に連結して一括`commitString()`する | 5エンジンいずれも「確定＋転送」の二段階を使わない。1回の`commitString()`にまとめればWaylandの別プロトコル間順序問題そのものが発生しない |
| (b) 未消費キーは`filterAndAccept()`ごと呼ばない | BackSpaceのような非文字キーは、confirmだけ行い、`event.filterAndAccept()`を呼ばずに返す。fcitx5本体の「未filterキーは通常配送される」経路に委ねる | skk/cskk/anthy/rime/mozc全てがこの型。ただしlibsekka側の`consumed`の意味（「フィルタする／しない」と「確定する／しない」を独立させる必要がある）をC ABI設計から見直す必要があり、影響範囲は(a)より大きい |
| (c) 転送キーをfilterせず素通し（todo記載） | `filterAndAccept()`しない代わりに、確定だけ先に出す | (b)とほぼ同じ発想。fcitx5には「未消費キーの配送」を明示的に`forwardKey()`で行うAPIしか無く、"filterせず持ち越す"という中間状態は無い（`filterAndAccept()`を呼んだ時点でこのイベントの配送責任はaddon側に移る、`inputcontext.h`のコメントに準ずる） |
| (現状維持) `forwardKey()`のまま | 何もしない | 他エンジンに前例が無い設計であり、`waylandim`に順序保証機構が無いことがBug Aの構造的原因である以上、現状維持では再発を防げない |

## What NOT to Use / Add

| 避けるべきもの | 理由 | 代わりに |
|---|---|---|
| `CapabilityFlag::KeyEventOrderFix`を`waylandim`向けに実装する | フロントエンド（fcitx5本体）側の変更が必要で、fcitx5-sekka単体では実現できない。上流にパッチを送る規模の話で、v1.2「不具合修正のみ」のスコープを超える | (a)(b)いずれかでaddon側だけで完結する設計に寄せる |
| `wl_display_flush()`を明示的に呼ぶような独自Wayland直叩き | fcitx5-sekkaはfcitx5のInputContext APIより下のレイヤ（wayland-client）に一切触れていない。触れ始めると`fcitx5-cskk`のC++20パターン踏襲という既存方針からも外れ、フロントエンド差し替え時に壊れる密結合を生む | fcitx5の`InputContext`公開APIの範囲で解決する |
| SurroundingText capabilityの有無で分岐する実装 | `libsekka`/`fcitx5-sekka`のどちらにもsurroundingText参照コードは無く、ユーザーの「surroundingTextが無いアプリ」という表現は相関であって直接の分岐条件ではない（todo本文にも明記）。SurroundingTextとtext-input-v3のcommit到達可否は別物 | `CapabilityFlag::Preedit`や実際のcommit到達有無を実機ログで確認してから分岐条件を選ぶ |
| Bug B側でのRustクレート追加検討 | 質問で明示された通り、Bug B（`candidate.rs:107-127`のソート順）はタプル比較の並べ替えのみで完結する既存ロジックの修正であり、strsim/SymSpell/sledなど既存依存に変更は要らない。新規crateの出番はない | `sort_candidates`のタプル比較キーの並べ替えのみで対応 |

## Version Compatibility

| 項目 | バージョン | 備考 |
|---|---|---|
| fcitx5 下限 | 5.1.13（既存のBUILD-01/02、v1.1で確定） | `KeyEventOrderFix`はこれより957コミット前に導入済みなので、fcitx5側APIとしては利用可能。ただし`waylandim`では未使用 |
| `InputContext::updatePreedit(bool forceUpdate)` | fcitx5 5.1.23〜 | sekka.cppは無引数版のみ使用しており影響なし。参考情報として記録 |
| Hyprland | wlrootsベースの自前実装（バージョン非依存の構造的事実として引用） | `InputMethodRelay.cpp`のAPIはHyprlandのリリースにより変わりうるため、実機検証時は使用中のHyprlandバージョンでの挙動確認を推奨 |
| Alacritty / winit | winit-wayland (`winit-wayland/src/seat/text_input`) がtext-input-v3を実装 | バージョンごとのenable()タイミング差異が報告されているため、再現時にAlacritty/winitのバージョンを記録すること |
| WezTerm | text-input-v3対応は2022年のissue（#1772）以降 | 古いビルドではtext-input-v3が無い可能性がある。再現時にWezTermのバージョンを記録すること |

## Sources

- `fcitx/fcitx5` — `src/lib/fcitx/inputcontext.cpp:433-487`, `inputcontext.h:182-215`, `inputcontext_p.h:38-149`（commitString/forwardKey/updatePreeditの同期dispatchとイベントブロッカ）— HIGH（ソース直読）
- `fcitx/fcitx5` — `src/lib/fcitx/instance.cpp:1683-1712`（`KeyEventOrderFix`によるforwardKey再送ロジック）— HIGH（ソース直読）
- `fcitx/fcitx5` — `src/frontend/dbusfrontend/dbusfrontend.cpp:139-144`（`InputContextEventBlocker`の使用箇所）— HIGH（ソース直読）
- `fcitx/fcitx5` — commit `b83372a6589566e37cef93a7e889dd9ed639e7b3`（2022-02-04, wengxt, "Add a new variant of ProcessKeyEvent to allow piggy back event..."）— HIGH（GitHub commit APIで本文確認）。https://github.com/fcitx/fcitx5/commit/b83372a6589566e37cef93a7e889dd9ed639e7b3
- `fcitx/fcitx5` — `src/frontend/waylandim/waylandimserverv2.h:87-116`, `waylandimserverv2.cpp:220-340,500-660`（commitStringDelegate/forwardKeyDelegate/updatePreeditDelegateの実装、`KeyEventOrderFix`不使用の確認）— HIGH（ソース直読・grep 0件確認）
- `fcitx/fcitx5` — `src/frontend/virtualinputcontext/virtualinputcontext.h`（`VirtualInputContextGlue`の`commitStringImpl`→`commitStringDelegate`委譲構造）— HIGH（ソース直読）
- `hyprwm/Hyprland` — `src/managers/input/InputMethodRelay.cpp:1-179`（`onCommit`のtext-input未検出時の無音破棄、`onKeyboardFocus`のtext-input-v3限定の`enter()`）— HIGH（ソース直読）
- `fcitx/fcitx5-skk`（`src/skk.cpp:642-729`）, `fcitx/fcitx5-cskk`（`src/cskk.cpp`）, `fcitx/fcitx5-anthy`（`src/engine.cpp`）, `fcitx/fcitx5-rime`（`src/rimeengine.cpp`）, `fcitx-contrib/fcitx5-mozc`（`src/unix/fcitx5/mozc_engine.cc`）— `forwardKey`呼び出し0件をgrepで確認 — HIGH（ソース直読）
- [wezterm/wezterm#1772 "wayland: support text-input-v3 for IME"](https://github.com/wezterm/wezterm/issues/1772)（2022-03作成、2022-08クローズ）— MEDIUM（issue tracker、現行stable版での対応状況までは未確認）
- `rust-windowing/winit` — `winit-wayland/src/seat/text_input/mod.rs`, `window/state/ime.rs`（Alacrittyが依存するtext-input-v3実装の所在）— HIGH（ファイル所在確認）／実装詳細の細部はMEDIUM（コード内容までは未読了）
- WebSearch各種（Alacritty issue #6644 "IME purpose should be set to terminal"、#6313 preeditクリア不具合、#5065 "IME not working on Wayland"、"only GNOME Shell and KWin have full text-input-v3 support"という記述）— MEDIUM〜LOW（検索結果要約であり一次ソース全文は未読了。傾向の裏付けとして採用し、断定には使っていない）

---
*Stack research for: fcitx5-sekka v1.2 バグ修正（確定＋キー転送 / 候補順位）*
*Researched: 2026-09-27*
