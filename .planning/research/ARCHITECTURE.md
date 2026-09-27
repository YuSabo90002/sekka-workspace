# Architecture Research — v1.2 確定挙動と候補順位の不具合修正

**Domain:** 既存 IME（fcitx5 addon、Rust C ABI + C++20 フロントエンド）への統合修正
**Researched:** 2026-09-27
**Confidence:** MEDIUM（コードパスは HIGH、Bug A の真因と再現手段は未検証の仮説を含むため MEDIUM）

対象は新規アーキテクチャではなく、既存2層構成（`libsekka` の状態機械 + `fcitx5-sekka` のfcitx5アダプタ）への**局所的な統合点の変更**。以下、Bug A（確定＋転送で確定文字列が消える）と Bug B（学習したあいまい候補が完全一致候補を追い越す）それぞれについて、コードパスを file:line で特定し、設計選択肢とテスト影響・ビルド順を示す。

---

## Bug A: 確定＋キー転送が同一イベントで起きる

### システム概要（現行のイベントフロー）

```
┌────────────────────────────────────────────────────────────────────┐
│ fcitx5-sekka (C++)  SekkaState::keyEvent()                          │
│   sekka.cpp:74-155                                                  │
│                                                                      │
│   trigger key? ──yes──▶ sekka_context_trigger()        (capi.rs:999)│
│              └──no───▶ sekka_context_process_key_event() (capi.rs:354)│
│                                                                      │
│   consumed==1 の場合、単一の直列処理（sekka.cpp:142-154）:           │
│     event.filterAndAccept()   … fcitx5コアへ「消費した」と通知       │
│     checkAndCommit()          … poll_output() → ic_.commitString()  │
│     updatePreedit()           … プリエディット/候補窓の再描画        │
│     take_forward_key()==1 なら ic_.forwardKey(rawKey, false)         │
│                                … 同一イベント内で生キーを転送         │
└────────────────────────────────────────────────────────────────────┘
                          ▲
                          │ forward_key フラグは libsekka 側 (capi.rs)
                          │ が dispatch_input() 内で立て、
                          │ sekka_context_take_forward_key() で読み出し
                          │ かつ 0 にリセットされる（1回限りの通知）
┌────────────────────────────────────────────────────────────────────┐
│ libsekka (Rust)  capi.rs / context.rs                               │
│   dispatch_input()  capi.rs:183-219                                 │
│   handle_selecting_key()  capi.rs:95-156                            │
│   SekkaContext::flush_last_commit()  context.rs:392-411             │
│   SekkaContext::commit_raw_romaji()  context.rs:318-332             │
│   SekkaContext::backspace()  context.rs:345-353                     │
└────────────────────────────────────────────────────────────────────┘
```

**唯一の統合点**: `sekka.cpp:142-154` が commit と forward を同一イベント・同一関数内で直列に呼ぶ、ただ1箇所。libsekka 側のどの分岐を通っても、C++ 側のこのブロックだけが実際に `ic_.commitString()` と `ic_.forwardKey()` を呼ぶ。修正の介入点はここ一箇所に絞れる。

### commit + forward が同一イベントで起きる全パターン（file:line）

`forward_key` が立つのは `capi.rs` の3箇所のみ。それぞれがどのキー種別で発火するかを列挙する（todo記載のBackSpaceと`+`は氷山の一角で、実際にはもっと広い）。

| # | 発火箇所 | 条件 | 対象キー種別 |
|---|----------|------|--------------|
| 1 | `capi.rs:192-198`（`dispatch_input`、BackSpace専用分岐） | `flush_last_commit()`（`capi.rs:190`）が `true`（＝確定表示状態、またはSelecting経由での再入で `confirm()` 済み）のときの BackSpace (0xFF08) | BackSpace のみ |
| 2 | `capi.rs:206-211`（`dispatch_input`、「その他のキー」分岐、`commit_raw_romaji()`経由） | ローマ字バッファが空でない状態で非文字キーが来た（D-03） | Enter/Return (0xFF0D/0xFF8D)、Escape (0xFF1B)、Space (0x20)、Tab、矢印・機能キー、`is_romaji_char`に無い記号（`+` `=` `` ` `` `~` `#` `$` `%` `^` `&` `*` `(` `)` `_` `\|` `{` `}` `<` `>` `/` `"` 等）、Ctrl/Alt/Super付きの任意キー（Ctrl+R、Ctrl+C等。`ctrl \|\| other` が真だと`is_romaji_char`分岐に入れず必ずここに落ちる） |
| 3 | `capi.rs:214-217`（`dispatch_input`、「その他のキー」分岐、`flushed`経由） | ローマ字バッファは空だが確定表示状態だった（`flush_last_commit()`が`true`）ときに#2と同じ非文字キー群が来た | 上記#2と同じキー種別の集合。**BackSpace以外の非文字キー全部**がこの経路 |
| 4 | `capi.rs:381-394`（`sekka_context_process_key_event`、Selecting状態の「その他のキー」再入） | `handle_selecting_key()`（`capi.rs:95-156`）のD-09キー表に無いキーが選択中に来た。`ctx.ctx.confirm()`（`context.rs:504-539`）で確定表示状態へ遷移させたのち、同じキーで`dispatch_input`を再呼び出し→結局#1か#3を通る | BackSpace（todo症状1そのもの）、Escape以外の未定義キー全て（Escapeと`q`はD-09表で`cancel()`扱い、Space/Ctrl-J/Ctrl-N/Ctrl-P/Ctrl-M/Ctrl-G/Ctrl-A/Ctrl-U/Ctrl-I/Ctrl-K/Ctrl-L/Ctrl-Eは表内で処理されforwardしない） |

**まとめ**: 「確定表示状態、またはSelecting中」で「D-09/D-12が定義する専用キー以外」を押すと、**ほぼ例外なく commit+forward が同一イベントで起きる**。BackSpaceと`+`はtodoが最初に踏んだ実例に過ぎず、Enter・Escape・Tab・矢印キー・Ctrl系ショートカット・多くの記号キーが同じ経路を通る。todo記載の「症状2」（`Ctrl` + `+`）は経路#2、「症状1」（Selecting中BackSpace）は経路#4→#1の合成。

これを裏付けるテスト（現在も緑）: `capi.rs:1108`（Enter）、`capi.rs:1146`（Space）、`capi.rs:1169`（Escape）、`capi.rs:2013`（Selecting中の非文字キー全般、0xFF53/0xFF09/0xFF08）、`capi.rs:2125`（`backspace_in_the_commit_display_state_commits_the_word_and_forwards`）。**これら全部が「forward_key==1」を正としてpinしている**ため、C ABI契約（`forward_key`フラグの意味）を変えずに解決範囲を広げると、この5系統のテストすべてに触る。

### 真因についての現在の仮説と検証状況

`sekka.cpp:148-150`のコメントは「fcitx5がcommitStringをforwardより先にクライアントへ届けることを保証する」ことを前提にしている。この前提は **`dbusfrontend` アドオンでは構造的に真になる**が、Wayland実クライアント（waylandim経由）で真かどうかは未検証。

`/tmp/dbusfrontend.cpp`（本セッションでfcitx5本体ソースから直接確認）を見ると:

- `commitStringImpl()`（178-186行付近）は`CommitString`というDBusシグナルを`FCITX_OBJECT_VTABLE_SIGNAL`（495行）で同期的に発火するだけ。
- `forwardKeyImpl()`（268-283行付近）は`ForwardKey`シグナル（511行）を同じ接続上で同期的に発火するだけ。

同一DBus接続上のシグナルは送信順序が保存されるため、**dbusfrontendでは`CommitString`が`ForwardKey`より先に届く順序保証がプロトコルレベルで自動的に成立する**。E2Eが使っているのはまさにこの`dbusfrontend`（`e2e/conftest.py`の`fcitx5_launcher`既定`enable_addons=("sekka", "keyboard", "dbus", "dbusfrontend")`、`e2e/dbus_helpers.py`のCommitString/ForwardKey待受）。つまり **E2Eが検証しているのはsekka.cpp側の呼び出し順序が正しいことだけであり、dbusfrontend以外のフロントエンド実装（waylandim、xim等）が同じ順序保証を持つかどうかは一切検証していない**。

fcitx5の`waylandim`アドオンは`input-method-unstable-v2`（および一部v1/v3）プロトコルを実装しており（fcitx5本体 `src/frontend/waylandim/waylandimserverv2.cpp`）、`forwardKeyImpl`はDBusシグナルではなくコンポジタへのキー再送（合成キーイベント）という別の経路を通る。この経路がtext-input側の`commit_string`イベントと同じトランザクション内で順序保証されるかはコンポジタ実装依存であり、**「surroundingTextを持たないアプリ」という報告者の観察は、実際には『waylandim経由でキー再送されるアプリ全般』を指している可能性が高い**（真の分岐条件は本文推定どおりフロントエンド種別）。この仮説はコード読解のみに基づく MEDIUM confidence。

### 現行の隔離E2Eハーネスはこのバグを観測できるか

**観測できない。** 理由:

1. `e2e/conftest.py`の`assert_isolation_invariants()`（`e2e/conftest.py:106-140`）が D-46(3) として `WAYLAND_DISPLAY` と `DISPLAY` を**キー自体の非存在**として強制している（`e2e/conftest.py:138-140`）。
2. `fcitx5_launcher`（`e2e/conftest.py`内）は`--disable=all`固定＋`--enable=sekka,keyboard,dbus,dbusfrontend`が既定で、`waylandim`/`xcb`/`xim`のいずれも有効化しない。
3. PROJECT.mdの手動隔離手順（`isolated-fcitx5-run`メモリが指す手順、PROJECT.md §Context）も`fcitx5 --disable=wayland,waylandim,xcb,xim,...`で起動しており、**手動検証もwaylandim経路を通らない**。

つまり、自動E2Eだけでなく、既存の「実機検証」文化そのものがこのクラスのバグに構造的に盲目である。todoの症状は「ユーザーの実デスクトップ（実Hyprland/Wayland、実Alacritty/WezTerm）」で見つかったもので、隔離環境の外で発見された。

### 再現ハーネスに何が要るか

隔離不変条件（実デスクトップのfcitx5・DBusセッションバス・HOMEに絶対に触れない）を**維持したまま**waylandim経路を検証するには、次の要素が要る。

1. **ネストされたヘッドレスWaylandコンポジタ**: `sway`（wlroots系）を`WLR_BACKENDS=headless`で起動する案が最有力（`input-method-unstable-v2`と`text-input-v3`の両方をwlrootsがサポート済みであることをweb調査で確認、MEDIUM confidence — 実機での動作は未検証）。`cage`は単一ウィンドウkiosk用途でIM系プロトコルの対応状況が薄く非推奨。`weston --backend=headless-backend.so`は代替候補だが、fcitx5の`waylandim`が要求する`input-method-unstable-v2`のweston側対応バージョンを個別に確認する必要がある。
2. **自前の`WAYLAND_DISPLAY`ソケット**: ネストコンポジタが払い出す一意なソケット名（例: `wayland-sekka-e2e-<uuid>`）を、隔離`XDG_RUNTIME_DIR`配下に作らせ、`WAYLAND_DISPLAY`にその名前だけを設定する。**実デスクトップのHyprlandが払い出したソケット名を絶対に継承しないこと**が唯一の安全条件であり、「`WAYLAND_DISPLAY`というキー自体が存在してはいけない」というD-46(3)の**文言**は緩和が必要だが、**意図**（実デスクトップに触れない）は保てる。
3. **text-input-v3を実装するクライアント**: 実際のTUIアプリ（Alacritty/WezTermのようなsurroundingText非対応クライアント相当）をこのネストコンポジタ内で動かし、キー入力と確定文字列の受信順序を観測する。フットプリントの軽い代替として、最小限のtext-input-v3クライアント（Rust/C、`wayland-client`crateや`libwayland`直叩き）を自作し、受信した`commit_string`イベントと`key`イベントの到着順を記録する方法もある（実アプリより検証コストは低いが、実アプリで見えた挙動を正確に再現できるかは要検証）。
4. **fcitx5の起動オプション変更**: `--enable=sekka,keyboard,waylandim`（`dbus`/`dbusfrontend`は不要）、`WAYLAND_DISPLAY`をネストコンポジタのソケットに向ける以外は既存の隔離手順（独自HOME/XDG_*/独自dbus-daemon、servicedir無し）をそのまま流用する。

**この投資は本milestoneのスコープと衝突しうる**（PROJECT.md: 「新機能は入れない」「v1.0/v1.1のtech debtも入れない」）。恒久的なE2E基盤としてではなく、Bug A修正の**検証専用スパイク**（1回限りの手動確認、自動化はBacklog行き）として位置づけることを推奨する。恒久自動化する場合は新しいテスト層（現行の3層 cargo test/ctest/pytest e2eに次ぐ第4層）としてロードマップに明示すべきで、既存`workflow.test_command`に無条件で組み込むとCI時間・環境依存性が跳ね上がる。

### 設計選択肢と C ABI 契約・既存テストへの影響

| 選択肢 | 概要 | 介入点 | C ABI契約への影響 | 既存テストへの影響 |
|---|---|---|---|---|
| **(a) 転送キーを確定文字列へ連結してcommit** | `forward_key`が立つキーのうち印字可能なもの（`+`等）は、生キーをフォワードせず、その文字を確定文字列に連結して**1回のcommitStringで送る**。BackSpaceのような非挿入キーには適用不可（後述） | `sekka.cpp:142-154`を、`take_forward_key()`を`ic_.forwardKey()`より前に読み、印字可能キーならpoll_outputの文字列に連結してから1回commitするよう再構成。libsekka側はキーのUnicode表現を持たない（`Key::toString()`はC++側にしかない）ため、**連結の判断と実装はC++側だけで完結できる**（ABI変更不要） | 変更不要（`forward_key`フラグの意味は変えず、C++側が「forwardする代わりに連結する」と決めるだけ）。ただしBackSpace等の非挿入キーには適用できないため**単独では不完全な解**（(c)との併用が前提） | `capi.rs`側のテスト（Rustのforward_keyの値そのもの）は無傷。**`e2e/test_key_operations.py`・`e2e/test_edge_cases.py`のCommitString/ForwardKeyアサーション（`+`相当のテストは現状無いが、Space・Escape等は該当）を書き換える**必要がある（「ForwardKeyが来る」→「CommitStringの中身に生キー文字が連結されている」に変わるため） |
| **(b) forwardKeyの前にflushを保証する手段を探す** | fcitx5 APIに「flush相当」（クライアントへの到達を同期的に保証する呼び出し）があるか調査し、あれば`ic_.forwardKey()`の前に呼ぶ | `sekka.cpp:151-153` | 変更不要 | 影響なし（内部実装の変更のみ） | 現時点でfcitx5本体に汎用flush APIがある確証は無い（未調査、LOW confidence）。**調査だけでコストがかかる割に確証が薄く、優先度は低い** |
| **(c) 転送するキーをfilterせず素通しにする** | `event.filterAndAccept()`を「forwardする予定のキー」については**呼ばない**。commitとpreedit更新だけ行い、キーイベントを未処理のまま返す。fcitx5コアの「未処理キーは通常どおりクライアントへ配送する」という、あらゆる非変換時キー入力で常時使われている経路にそのまま乗せる（`ic_.forwardKey()`という合成再送の特別扱いをやめる） | `sekka.cpp:128-154`。`take_forward_key()`の呼び出し位置を`event.filterAndAccept()`より**前**に動かし、`forward_key==1`なら`filterAndAccept()`も`forwardKey()`も呼ばずに`checkAndCommit()`＋`updatePreedit()`だけ行って戻る | 変更不要（`sekka_context_take_forward_key`の意味を「forwardKeyを呼べ」から「filterAndAcceptを呼ぶな（＝キーを未消費のまま返せ）」に**解釈だけ**変える。関数シグネチャそのものは不変） | BackSpace・Escape・Space等の全forward系テストで**「ForwardKeyシグナルが来る」という現在のアサーションが成立しなくなる**（dbusfrontendの`ForwardKey`シグナルは、fcitx5コアが明示的に`forwardKeyImpl`を呼んだ場合にのみ発火するため、「未処理として返す」経路が同じシグナルを出すかは要確認。**出ない可能性が高く、その場合はE2E側のアサーションを『ForwardKeyの代わりに、DBusのProcessKeyEventの戻り値がfalse=未消費になる』に全面的に書き換える必要がある**——これはE2Eの検証プロトコル自体の変更なので影響が最も大きい） |
| **(d) 転送を次のイベントループへ遅延** | `instance_->eventLoop()`に0ms遅延のタイマーを積んで`forwardKey()`を1ティック後に呼ぶ | `sekka.cpp:151-153` | 変更不要 | 影響は小さいが、**非決定的なタイミング依存を新たに持ち込む**ため根本解決にならず、レースを減らすだけの緩和策に留まる。単独では非推奨、応急処置としてのみ検討 |

**推奨**: (a)+(c)の併用。印字可能キー（`+`等の記号、将来的にはOkurigana用の`` ` ``/`+`実装時にも同じ経路になりうる）は(a)で連結commit、BackSpace・Escape・Enter・Tab・矢印・Ctrl系ショートカットのような非挿入キーは(c)で素通し。(b)は調査コストに見合わないため見送り、(d)は保険的な緩和策として温存する（(c)が実機で効かなかった場合のフォールバック候補）。

いずれの案も**Bug Aの「別の論点」であるBackSpaceの扱い（D-09/D-13の見直し）とは独立**に評価できる。BackSpaceを「confirmしてforward」ではなく「cancelして転送しない」（本家準拠なら）に変える場合、変更点は`capi.rs:95-156`の`handle_selecting_key`にBackSpace分岐を追加するだけで、(a)(c)の修正とは別レイヤーの変更として並行実装できる。

---

## Bug B: 学習したあいまい候補が完全一致候補を追い越す

### ランキング決定箇所

```
context.rs: build_candidate_list()  (context.rs:705-736)
  └─▶ lookup_dictionary()  (context.rs:930-1097)
        ├─ 完全一致 (tier 0)        … merge_candidate() (context.rs:96-113) で重複統合
        ├─ SymSpell (tier 1)        … 同上
        └─ Jaro-Winkler<1.0 (tier 2) … 同上
  └─▶ sort_candidates()  (candidate.rs:116-128) ★ここが並べ替えの単一の場所
```

**唯一の比較関数**: `candidate.rs:117-127`の`sort_by`クロージャ。優先順位は
`group_rank`（昇順）→ `frequency`（降順）→ `tier`（昇順）→ `score`（降順）。
**frequencyがtierより先**（`candidate.rs:120`が`121`より前）というこの1行の順序が、Bug Bの直接の原因。tier1（SymSpellであいまい一致した「元」、頻度1）がtier0（完全一致の「後」、頻度0）を`frequency.cmp`の段階で追い越す。

**dedupの副作用**: `merge_candidate()`（context.rs:96-113）は同一`display`文字列が複数経路（辞書間、または同一辞書内の複数キー）から来たとき`frequency`を最大値で畳む（`context.rs:103-105`）。tierやscoreも同様に最大化されるが、`tier`は畳まれた後の値がそのまま使われるため、**tier自体を書き換えることはない**（tierは辞書由来の値をそのまま持ち回るだけで、mergeで「昇格」はしない）。Bug Bの本質は`sort_candidates`の比較順であり、mergeはそれを増幅する副次要因ではあるが単独の原因ではない。

### 現在の順序をpinしているテスト

| テスト | 場所 | pinしている内容 | 変更案(a)(b)への影響 |
|---|---|---|---|
| `a_lower_tier_wins_and_is_compared_between_frequency_and_score` | `candidate.rs:721-748` | **同一frequency**（両方0）でtier0がtier1に勝つ | 影響なし（frequencyが同値なので順序を入れ替えても結果は同じ） |
| `with_equal_tiers_descending_score_still_applies` | `candidate.rs:750-777` | 同一tierでのscore降順 | 影響なし |
| `sorting_by_frequency` / `sorting_with_combined_conditions` | `candidate.rs:444-480`, `779-817` | **全候補が同一tier(0)**の中でのfrequency降順 | 影響なし（同一tier内なので比較順を変えても不変） |
| `branches_2_and_5_let_learning_lead_within_a_group_through_sort_candidates_without_crossing_groups` | `context.rs:3163-3222` | 全候補がマスター辞書の完全一致（tier0）で、学習頻度がグループ内順位を変えること | 影響なし（全部tier0なので(a)(b)いずれでも成立） |
| `branch_6_lets_learning_lead_through_the_dictionary_list_order_without_changing_the_candidate_set` | `context.rs:3225-3278` | 記号分岐（`sort_candidates`を通らない別経路）での学習順位 | 無関係（この分岐は`sort_candidates`自体を呼ばない、`context.rs:839-845`） |
| `deduplication_keeps_the_higher_frequency_and_score` | `context.rs:2086-2106` | mergeがfrequency/scoreを最大化すること自体 | (b)案（tier0限定でfrequencyを効かせる）でも、この테스트はtier0候補同士のmergeなので無傷 |

**重要な発見**: **異なるtier間でfrequencyの大小がsort_candidatesの結果を左右することを明示的にpinしたテストは現状ゼロ**。つまり「tierをfrequencyより先にする」変更(選択肢a)は、既存のユニットテストを一切壊さずに実装できる可能性が高い（未実行のため断定はできないが、静的な読解ではそう判断できる。HIGH confidence for the静的分析、実行確認は実装フェーズで必須）。

### 選択肢ごとの最小変更点

| 選択肢 | 概要 | 変更点 | 症状1（同じ綴りの再入力）| 症状2（別綴りでの優先）|
|---|---|---|---|---|
| **(a) tierをfrequencyより先に** | 比較順を `group_rank → tier → frequency → score` に変更 | `candidate.rs:117-127`の`then_with`の順序を2行入れ替えるだけ（1行変更） | 解消しない（同一readingでの再入力は同一tier0内の比較になるため、学習頻度が引き続き効く——症状1は「別tierの候補が完全一致を追い越す」問題ではなく「同一tier内の頻度勝ち」自体なので、本家仕様次第で残すか判断） | **解消する**（tier1の「元」はtier0の「後」に構造的に勝てなくなる） |
| **(b) frequencyはtier0限定** | tier0の候補にのみ`frequency`を効かせ、tier1/tier2では`frequency`比較を`0`扱いにする（比較関数内で`if a.tier==0 { a.frequency } else { 0 }`のように読み替える） | `candidate.rs:117-127`の比較クロージャ内、`frequency`の参照箇所を条件付きに変更（1関数内で完結） | 症状1は残る（tier0同士の比較は従来どおり） | 解消する |
| **(c) 学習キーを「入力綴り→単語」に** | `record_selection`（`user_dict.rs:160`）の呼び出し元（`context.rs:392-411`の`flush_last_commit`内、`context.rs:401`）が渡す`reading`を、辞書由来の読みではなく**入力されたローマ字そのもの**に変える | `context.rs`の`learn_pair`の生成箇所（`candidate.rs:139-160`の`build_candidates`が`Some((reading, entry.word))`を設定する部分、および`context.rs`各所で`reading`として何を渡しているかの見直し）と、`user_dict.rs`の`lookup`/`roman_bucket`/`symspell_bucket`のキー空間の再設計を伴う、**3案の中で最も大掛かり**。あいまい検索がユーザー辞書を引く経路（`context.rs:990`, `1010`の`symspell_bucket`呼び出し）にも影響する | 症状1は解消する（入力ごとに別キーで記録されるため） | 症状2も解消する（`Ato`と`Moto`は別キーになる） |

**本家Sekka（kiyoka/sekka）の学習・順位付け仕様の確認が必須**という点はtodo記載どおりで、この文書だけでは(a)(b)(c)のどれを採るべきかは決め切れない。ただし**症状2（milestoneのActive requirementそのもの）は(a)か(b)のどちらでも解消し、どちらも1関数内の変更で完結する**ため、本家調査の結果次第で(a)/(b)のいずれかを選べば実装コストは小さい。(c)は本家が「読み単位で学習する」ことが判明した場合にのみ必要になる、より大きな変更であり、必要性が確認されるまで着手すべきではない。

### E2Eでの固定状況

現行E2E（`e2e/test_fuzzy_search.py`, `e2e/test_learning_persistence.py`）にBug Bのシナリオ（`Moto`→元学習後に`Ato`を入力）を直接pinしたテストは無い（grep未検出）。したがって(a)/(b)どちらを選んでも**新規E2E追加のみ**で、既存E2Eの書き換えは発生しない見込み（要:実装時の再確認）。

---

## 新規 vs 既存コンポーネント

| コンポーネント | 種別 | 変更内容 |
|---|---|---|
| `fcitx5-sekka/src/sekka.cpp` `SekkaState::keyEvent()` | **既存・変更** | Bug A: commit/forward/filterAndAcceptの呼び出し順序を再構成（(a)+(c)案）。BackSpaceのD-09見直しを実装する場合もここが二次的な確認点（libsekka側の変更が主） |
| `libsekka/src/capi.rs` `handle_selecting_key()` | **既存・変更（BackSpace再決定時のみ）** | Selecting状態でのBackSpaceの扱いを本家調査結果に応じて追加分岐 |
| `libsekka/src/candidate.rs` `sort_candidates()` | **既存・変更** | Bug B: 比較クロージャの順序変更（(a)）または条件分岐追加（(b)） |
| `libsekka/src/context.rs` `record_selection`呼び出し周り | **既存・変更（(c)採用時のみ）** | 学習キーの単位変更。今回は不要になる可能性が高い |
| ネストWaylandコンポジタ再現ハーネス（sway headless等） | **新規（任意・spike）** | Bug Aの実フロントエンド経路の検証専用。恒久E2E化はBacklog候補、本milestoneのコア納品物ではない |
| `e2e/test_key_operations.py` 等の既存forward系アサーション | **既存・変更** | (c)採用時、「ForwardKeyシグナル待受」から「ProcessKeyEventの戻り値/未消費」ベースの検証への書き換えが必要になる可能性 |
| Bug A/B双方の新規回帰テスト（`capi.rs`, `context.rs`, `candidate.rs`のユニットテスト） | **新規** | todo記載の「backspace_in_the_commit_display_state_*」付近への追加、Moto→元→Ato順序固定テストの追加 |

---

## 提案するビルド順

1. **本家Sekka調査（両バグ共通の前提）**: (i) Selecting中のBackSpaceの扱い（D-09/D-13再決定の材料）、(ii) 学習の記録単位（読み単位か入力綴り単位か）と、あいまい一致候補への学習適用可否。この2点は両方ともBug A/Bの設計選択肢を絞り込む前提情報であり、コード変更より先に必要（PROJECT.mdの milestone Goal 自体が「本家の挙動は調べる」ことを明記）。
2. **Bug B修正（先行推奨、理由: 影響範囲が`candidate.rs`一関数に閉じており、Bug Aのような複数レイヤー・複数フロントエンドの調査を要さないため、独立して早く倒せる）**: 選択肢(a)または(b)を本家調査結果に基づき決定 → `sort_candidates`変更 → 既存ユニットテスト全緑確認 → 新規回帰テスト（Moto→元→Ato）追加 → 新規E2E追加。
3. **Bug A修正 本体（(a)連結commit + (c)filterAndAccept見送り）**: `sekka.cpp:keyEvent()`の再構成 → 既存`capi.rs`側ユニットテストは無傷であることを確認（forward_keyフラグの意味自体は変えないため）→ `sekka.cpp`側で新しく要る単体テスト（`fcitx5-sekka/test/`、GoogleTest）を追加 → 既存E2Eのforward系アサーション（`e2e/test_key_operations.py`, `e2e/test_edge_cases.py`, `e2e/test_candidate_ui.py`）を新しい観測方法に書き換え。
4. **BackSpace（D-09/D-13）の再決定実装**: 手順1の調査結果に基づき`handle_selecting_key()`にBackSpace分岐を追加（cancelにする場合）または現状維持を明文化。手順3と同じ`sekka.cpp`修正のすぐ後に来るのが自然（同じ関数群を触るため、コンフリクトを避ける目的でも直列にする）。
5. **（任意・spike、milestone納品物か要判断）Bug Aの実Wayland経路での再現確認**: ネストヘッドレスコンポジタでの手動検証。手順3実装後の受け入れ確認として位置づけ、恒久自動化するかはロードマップ時点で明示的に決める（費用対効果次第でBacklog送りも可）。

---

## Sources

- `libsekka/src/capi.rs`（`dispatch_input`, `handle_selecting_key`, `sekka_context_process_key_event`, forward_keyフラグのテスト群）
- `libsekka/src/context.rs`（`SekkaContext::flush_last_commit`/`commit_raw_romaji`/`backspace`/`confirm`、学習・重複統合まわりのテスト群）
- `libsekka/src/candidate.rs`（`sort_candidates`, `group_rank`, `merge_candidate`呼び出し元、ソートのユニットテスト）
- `fcitx5-sekka/src/sekka.cpp`（`SekkaState::keyEvent`, `checkAndCommit`, `updatePreedit`）
- `e2e/conftest.py`（`assert_isolation_invariants`, `fcitx5_launcher`の`enable_addons`既定値）
- `e2e/dbus_helpers.py`（`ForwardKey`/`CommitString`シグナルの型・待受ヘルパー）
- `/tmp/dbusfrontend.cpp`（fcitx5本体、本セッションで直接確認: `commitStringImpl`/`forwardKeyImpl`がいずれも同一DBus接続上の同期シグナル発火であること）
- 本家fcitx5リポジトリ（GitHub, `fcitx/fcitx5`）の`src/frontend/waylandim/waylandimserverv2.cpp`（web検索経由、`input-method-unstable-v2`実装の存在確認、未直接読了 — MEDIUM confidence）
- sway/wlrootsの`WLR_BACKENDS=headless`とinput-method-v2/text-input-v3対応（web検索経由、実機未検証 — MEDIUM confidence）
- `.planning/todos/pending/2026-09-27-backspace-during-candidate-window-discards-preedit-and-leaks.md`
- `.planning/todos/pending/2026-09-27-check-fuzzy-learned-candidate-outranking-exact-reading.md`
- `.planning/PROJECT.md`（隔離検証環境の制約、milestone v1.2のスコープ定義）

---
*Architecture research for: fcitx5-sekka v1.2（確定挙動と候補順位の不具合修正）*
*Researched: 2026-09-27*
