# Architecture Research

**Domain:** IME（fcitx5アドオン）— libsekka（Rust状態機械 + C ABI）／fcitx5-sekka（C++20フロントエンド）
**Researched:** 2026-09-27
**Confidence:** HIGH（既存コード読解に基づく。太字で明示した箇所のみdiscuss-phase委任のMEDIUM）

## 対象

v1.3の2機能をどう既存アーキテクチャに接続するかの設計調査:
1. **ユーザー単語登録**（IME内の登録モード、本家Ctrl-R相当）
2. **Alt素通し**（常時ON）

読んだファイル: `libsekka/src/context.rs`（全4299行、本体コードは1-1245行、以降はテスト）、`libsekka/src/capi.rs`（全3637行、本体コードは1-1085行）、`libsekka/src/dictionary/mod.rs`、`libsekka/src/dictionary/user_dict.rs`、`libsekka/src/candidate.rs`（先頭200行）、`fcitx5-sekka/src/sekka.cpp`、`fcitx5-sekka/src/sekka.h`、`fcitx5-sekka/src/sekkacandidatelist.h/.cpp`（先頭）、fcitx-utils `key.h`。

## 現行アーキテクチャの要約

```
┌────────────────────────────────────────────────────────────────┐
│ fcitx5-sekka (C++20)                                            │
│  SekkaEngine ── factory ──> SekkaState (per InputContext)        │
│    keyEvent(): Key::checkKeyList でトリガーキー判定              │
│      → 一致: sekka_context_trigger()                            │
│      → 不一致: sekka_context_process_key_event(keysym,modifiers) │
│    updatePreedit(): get_preedit/get_candidate_count を毎回ポーリング│
│    checkAndCommit(): poll_output をポーリングして commitString   │
│    SekkaCandidateList: get_candidate_count/get_candidates/       │
│      select_candidate/confirm_candidate/get_candidate_index だけ │
│      を呼ぶ（SekkaContextFfi の内部状態は一切知らない）           │
└───────────────────────┬──────────────────────────────────────────┘
                         │ C ABI（sekka.h、手書き・cbindgen生成物とは別管理）
┌───────────────────────┴──────────────────────────────────────────┐
│ libsekka (Rust)                                                  │
│  capi.rs: SekkaContextFfi { ctx: SekkaContext, forward_key: bool }│
│    sekka_context_process_key_event()                             │
│      state()==Selecting → handle_selecting_key()（D-09の表）      │
│      それ以外        → dispatch_input()（D-03/D-12/D-158/D-160）  │
│  context.rs: SekkaContext（状態機械本体）                          │
│    ConversionState { Input, Converting(未観測), Selecting }        │
│    last_commit: Option<LastCommit>  ← 「確定済みだが未送出」の１本の在庫│
│    flush_last_commit() ← 学習記録＋送出の唯一の出口（D-34/D-37）    │
│    dictionaries: Vec<Arc<dyn Dictionary>>（ユーザー辞書が先頭）     │
│  dictionary/user_dict.rs: UserDict（sled）                        │
│    record_selection(reading, word) → 既存なら頻度+1、無ければ新規作成│
│      → roman_index/symspell_index にも同じフックで反映（D-73/D-95）│
└────────────────────────────────────────────────────────────────┘
```

**最重要の発見**: `UserDict::record_selection(reading, word)` は「既存の候補の頻度を上げる」用途に見えるが、実装上は**任意の (reading, word) ペアを新規キーとして書き込める**（sledの`fetch_and_update`が既存キーなしでも新規作成し、その直後に`roman_index`/`symspell_index`双方へ`insert`する、D-73/D-95）。`user_dict.rs`のコメント自身が「libsekkaに単語登録機能がないので現状は無効な仕込みだが、将来の単語登録機能の土台としてある」と明言している（139-141行, 219-223行）。**つまりユーザー辞書側のAPIは無改修で使える。** これがv1.3のユーザー単語登録における最大の設計上の追い風であり、以下の設計はすべてこの事実の上に立つ。

## 登録モードの状態設計

### 選択肢と却下理由

| 案 | 内容 | 判定 |
|----|------|------|
| A. `ConversionState`に`Registering`を追加 | 既存enumに4つ目の値を足す | **却下**。登録モード中は「読みを打ち、Sekka自身の変換でローマ字→候補→確定」という**もう1本のフル状態機械**が要る（romaji_buffer、candidates、last_commitの全部）。enumの値を1つ増やすだけでは表現できず、結局どこかにネストした状態を持つ羽目になる |
| B. 別建ての`RegistrationContext`（新しいC ABIオペークポインタ） | `sekka_registration_new()`のような新規型 | **却下**。C++側が2本のオペークポインタのライフサイクル（生成・破棄・フォーカス変更時のreset・辞書リロード時のset_dictionaries）を協調させる必要が生じ、`SekkaState`/`SekkaEngine`の変更面積が大きい |
| C. **`SekkaContext`が`Option<Box<RegistrationSession>>`として自分自身をネストして持つ**（`RegistrationSession { reading: String, inner: SekkaContext, draft: String }`） | 登録モードの「入力欄」は普通の変換と全く同じ機構（ローマ字→かな漢字変換）なので、既存の`SekkaContext`をそのまま再帰的に１個インスタンス化して使う | **採用** |

案Cを採用する理由:
- 「登録モードの中でSekka自身の変換を使う」という要件を、コードを複製せずそのまま満たす（`convert_and_stage`/`confirm`/`cancel`/`backspace`/候補ソートなど、既存のロジックを一切変更せず再利用できる）
- `inner: SekkaContext`は`committed_output: Option<String>`を自分専用に持つので、**登録モード中のCtrl-J確定・BackSpace・再変換はすべてinner自身の中で完結し、外側（アプリへの出力）に一切漏れない**。「確定は登録バッファに閉じ込める」という要件を、特別な分岐なしに型の分離だけで満たせる（後述）
- C ABI（`sekka.h`）のシグネチャを一切変えずに実装できる（後述）

### `SekkaContext`への追加フィールド

```rust
struct RegistrationSession {
    /// 登録モードに入った時点でキャプチャした「変換対象のひらがな」読み。
    reading: String,
    /// 登録モードの入力欄。dictionaries は外側と同じ Arc を共有する
    /// （clone は Arc の参照カウント増加のみで安価）。
    inner: SekkaContext,
    /// inner が確定を出すたび（Ctrl-J→他キーでの確定、Enterでの確定など）に
    /// ここへ追記していく「登録される単語」の途中経過。
    draft: String,
}

pub struct SekkaContext {
    // ...既存フィールドは無変更...
    registration: Option<Box<RegistrationSession>>,
}
```

### `reading`（変換対象のひらがな）の取り方 — 既存フィールドの再利用では不十分

`last_commit.candidates[last_commit.index].reading`（選択中候補の`Candidate.reading`）をそのまま使いたくなるが、これは**辞書検索キー**であって「ひらがな」そのものではない場合がある:
- 送り仮名ありの変換では`exact_key`は`stem_kana`＋送り仮名ローマ字の先頭1文字（例: `かんj`）で、末尾がASCII英字の「送り仮名あり慣例キー」（D-94のテストが明示的に区別している）
- 数字ブランチ（`build_number_candidates`）では`reading`はローマ字の数字そのもの
- 記号ブランチ・カナ/カタカナ/英字フォールバック候補では概ね素のひらがな読みだが、経路によって作られ方が違う

PROJECT.mdが明記する「読みは変換対象のひらがな」を、辞書キーの内部表現に依存せず一貫して満たすには、**`LastCommit`に`reading: String`フィールドを新設**し、`build_candidate_list`が返す値に含めて`convert_and_stage`/`confirm`で伝播させるのが最も素直である。具体的には`build_candidate_list`の戻り値を`Vec<Candidate>`から`(Vec<Candidate>, String)`に変え、4つの分岐（CaseBased/HiraganaConvertible、NumberOnly、NumberPrefixed、Symbol）それぞれが今すでに内部で計算している素のひらがな文字列（`full_kana`、`digits`、`reading`変数など）をそのまま返すだけで済む。`confirm()`は既に`raw_romaji`をreselect跨ぎで引き継いでいる（`last_commit.take().map(|last| last.raw_romaji)`）のと全く同じ書き方で`reading`も引き継げる。

**この設計により`Candidate`構造体・`learn_pair`の意味は一切変更しない**（`learn_pair`は「通常の確定で学習する対象」のままで、登録モードの`reading`とは別物として扱う）。

### 登録モードの開始・終了

```rust
impl SekkaContext {
    /// Ctrl-R。last_commit があるとき（コミット表示中）だけ真になる。
    /// last_commit を「フラッシュ」ではなく「消費」する点が
    /// flush_last_commit と根本的に違う（学習は記録しない・出力もしない）。
    fn begin_registration(&mut self) -> bool {
        let Some(last) = self.last_commit.take() else { return false };
        let mut inner = SekkaContext::new();
        inner.set_dictionaries(self.dictionaries.clone()); // Arc clone
        self.registration = Some(Box::new(RegistrationSession {
            reading: last.reading,
            inner,
            draft: String::new(),
        }));
        true
    }

    /// Enter。inner の未送出ステージを確定してから draft と合成し、
    /// 最初の ReadWrite 辞書に record_selection、そのまま外側の
    /// committed_output に載せてアプリへ確定する。
    fn finish_registration(&mut self) -> bool {
        let Some(mut session) = self.registration.take() else { return false };
        session.inner.finalize_staged(); // 未確定候補があれば inner 内で確定
        if let Some(tail) = session.inner.poll_output() {
            session.draft.push_str(&tail);
        }
        if !session.draft.is_empty() {
            if let Some(dict) = self.dictionaries.iter()
                .find(|d| d.mode() == DictionaryMode::ReadWrite) {
                let _ = dict.record_selection(&session.reading, &session.draft); // D-35: 失敗はブロックしない
            }
            self.committed_output = Some(session.draft);
        }
        self.preedit.clear();
        true
    }

    /// Esc / Ctrl-G 相当。登録内容を破棄する。
    /// last_commit を復元するかどうかは discuss-phase 判断（後述）。
    fn cancel_registration(&mut self) -> bool { ... }

    pub(crate) fn is_registering(&self) -> bool { self.registration.is_some() }
}
```

`flush_last_commit`には防御的なガードを1行追加する: `if self.registration.is_some() { return false; }`。capi.rs側の分岐が正しく書かれていれば到達しないはずだが、「学習の記録点を1箇所に保つ」というD-34/D-37の設計思想を壊さないための多重防御であり、コストはほぼゼロ。

### 委譲（delegation）で済ませる部分 — C ABI無改修の理由

`get_preedit()`・`get_candidates()`・`get_candidate_index()`・`next_candidate()`/`prev_candidate()`（`select_candidate`のループが使う）は、`self.registration`が`Some`のとき**素通しでinnerに委譲**する:

```rust
pub fn get_preedit(&self) -> String {
    match &self.registration {
        Some(session) => format!("{}{}{}", REGISTRATION_PROMPT, session.reading, ...),
        None => self.preedit.clone(),
    }
}
```

これにより`fcitx5-sekka/src/sekkacandidatelist.cpp`は**1行も変更不要**（`sekka_context_get_candidate_count`等をそのまま呼ぶだけで、登録モード中の再変換の候補ウィンドウがそのまま出る）。`sekka.cpp`の`updatePreedit()`/`checkAndCommit()`も無改修で動く（プリエディット文字列・確定文字列を無条件にポーリングしているだけなので、中身が登録モード合成文字列でも普通の文字列でも区別する必要がない）。

## プリエディットの合成（プロンプト＋読み＋登録中の単語＋ネストしたローマ字）

現行の`fcitx5-sekka`は単一セグメントのプリエディット表示（`preeditText.append(preedit)`、候補ラベルなしのD-115方針）しか持たない。この最小主義を崩さないため、**登録モード用の複数セグメント描画をC++側に新設しない**ことを推奨する。代わりに、Rust側の`get_preedit()`が「プロンプト＋読み＋確定済み下書き＋inner未確定プリエディット」を**1本の文字列に合成**して返す（例: `【よみ】draft + innerのpreedit`）。これにより:
- `sekka.h`のシグネチャ（`sekka_context_get_preedit`）は無改修
- `sekka.cpp::updatePreedit()`も無改修
- カーソル位置は現行同様「常に末尾」（`get_preedit().len()`）のままで矛盾しない

将来、読み部分と入力中の単語部分を視覚的に区別したくなった場合（下線やハイライトを変える等）は、`sekka_context_get_registration_reading()`のような新規C ABIを追加して`sekka.cpp`側で`Text::append(str, format)`を複数回呼ぶ拡張が可能。**ただしv1.3のスコープでは不要**と判断する（既存UIの情報量に対して不釣り合いに複雑）。

## トリガーキー判定との関係

**Ctrl-Rはトリガーキー判定を一切通らない。** `sekka.cpp::keyEvent()`の`Key::checkKeyList(normalizedTriggerKeys)`は既定でCtrl-Jのみを見ており、Ctrl-Rは無条件で`sekka_context_process_key_event()`に渡る一非トリガーキーである。これはCtrl-A/U/I/K/L/E（D-09、選び直し中の直接候補種別選択）と全く同じ立ち位置 — **設定不可能なSekka内部のショートカット**であり、D-110が言う「トリガーキーの判定はC++側の責務」という境界の外にある。したがって`sekka.cpp`のキー判定ロジックには一切手を入れず、Rust側の`dispatch_input`/`handle_selecting_key`にCtrl-Rの分岐を足すだけで完結する。

分岐を入れる位置が重要: `dispatch_input`は非トリガーキー処理の先頭でD-12の単一フラッシュ点（`flush_last_commit()`)を呼ぶが、**Ctrl-Rの判定はこのフラッシュより前**に置く必要がある（BackSpace/D-160と全く同じ理由 — 先にフラッシュしてしまうと`last_commit`が消え、登録の読みを拾えなくなる）。

## capi.rsの構造変更（新規関数・シグネチャ変更）

現在`dispatch_input`/`handle_selecting_key`は`&mut SekkaContextFfi`（`forward_key`フィールドを直接読み書き）を受け取る作りになっている。登録モード中のキーは**inner（`SekkaContext`のプレーンな値、`SekkaContextFfi`でラップされていない）に同じロジックを適用する必要がある**ため、この2関数のシグネチャを次のように一般化するリファクタが必要:

```rust
// Before: fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int
// After:
fn dispatch_input(ctx: &mut SekkaContext, forward_key: &mut bool, keysym: u32, modifiers: u32) -> c_int
fn handle_selecting_key(ctx: &mut SekkaContext, forward_key: &mut bool, keysym: u32, modifiers: u32) -> bool
```

呼び出し側は`&mut ffi.ctx, &mut ffi.forward_key`を渡すだけで既存の2箇所の呼び出しは動作不変。これにより新設する`handle_registration_key`が、`registration.inner`に対して**全く同じ関数を再利用**できる:

```rust
fn handle_registration_key(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    // Enter → finish_registration、Esc/Ctrl-G → cancel_registration はここで先取り
    // それ以外は session.inner に対して既存の handle_selecting_key / dispatch_input を
    // 委譲呼び出しし、inner の poll_output() を毎回 session.draft へ吸い上げる。
    // 登録モード中は forward_key を立てない（アプリへの転送はしない=モーダル、要discuss-phase確認）。
}
```

`sekka_context_process_key_event`の分岐を1段追加するだけで済む:

```rust
if ctx.ctx.is_registering() {
    return handle_registration_key(ctx, keysym, modifiers);
}
if ctx.ctx.state() == ConversionState::Selecting { ... } else { dispatch_input(...) }
```

**`sekka.h`のC ABI関数シグネチャは1つも変わらない。** 新規`#[no_mangle]`エクスポートは不要という結論になる（登録モードの開始・終了・状態はすべて`sekka_context_process_key_event`/`get_preedit`/`get_candidates`という既存関数の内部で完結する）。これはD-09/D-110が確立した「Sekka内部のアドホックなキー割り当てはRust側に閉じる」という既存方針の自然な延長であり、C++側（`sekka.h`、`sekka.cpp`のキー判定部、`sekkacandidatelist.{h,cpp}`）を無改修に保てる最大の理由になっている。

## Alt素通しのレイヤリング

**libsekkaを一切変更しない。C++側（`fcitx5-sekka/src/sekka.cpp`）だけで完結する。** 理由:

1. Alt付きキーは現行でも`is_romaji_char`/`is_printable_ascii`のガード（`!ctrl && !other`、`other = Alt|Super`）に阻まれて「romaji文字」にも「印字キー追記」（D-158）にもならず、無条件で`dispatch_input`最後の「anything else」分岐（コミット＋転送、D-03）に落ちる。`handle_selecting_key`側も`other`が立っていれば即`false`を返し、`sekka_context_process_key_event`が`confirm()`してから同じ`dispatch_input`に渡す。**つまりAlt付きキーの「未確定ローマ字を確定してから転送する」という状態遷移ロジックは今のままで正しく、変える必要がない。**
2. 変えるべきは「何を転送するか」だけ = **転送する`Key`からAltビットを外す**という、Rustの状態機械には何の関係もない純粋な出力整形。fcitx-utilsの`Key`は`Key(KeySym sym, KeyStates states, int code = 0)`というコンストラクタを持ち（`fcitx-utils/key.h`）、`KeyStates`は`Flags<KeyState>`で減算（`- KeyState::Alt`）が可能。したがって`sekka.cpp::keyEvent()`の`ic_.forwardKey(event.rawKey(), false)`の直前で

```cpp
if (sekka_context_take_forward_key(ctx_)) {
    auto raw = event.rawKey();
    Key toForward(raw.sym(), raw.states() - KeyState::Alt, raw.code());
    ic_.forwardKey(toForward, false);
}
```

のように書き換えるだけで完結する。常時ON（設定トグルなし、PROJECT.md確定事項）なので条件分岐も不要 — Altビットは無条件に外す。
3. libsekka側でAlt判定をやり直す（例えば新しいC ABI「このキーはAlt素通しの対象か」を追加する）案は**却下**。理由は、この機能が扱う情報（「フォワードするキーのraw表現をどう作るか」）はfcitx5の`Key`/`KeyEvent`型に完全に閉じており、libsekkaはそもそも転送するキーの生データ（`event.rawKey()`）を持っていない（Rust側にはX11 keysymとビットマスク化したmodifiersしか渡っていない）。libsekkaを経由させるとC ABIに新しい「転送用のkeysym/modifiersを返す」概念を追加することになり、現行の「forward_keyはbool 1つ」という単純な契約を壊す。C++側で完結させれば契約変更ゼロ。

この設計は「Alt+j」のような文字キーだけでなく、Alt+矢印キーやAlt+Enterなど、D-03の「anything else」分岐に落ちる**あらゆる**Alt付きキーに一律で効く（`is_modifier_keysym`で弾かれる単独Altキー自体は元々何もしないので対象外）。Alt+Shiftの扱い（Shiftは残すかどうか）は明記のとおりdiscuss-phase判断だが、アーキテクチャ上はどちらでも上記の1行の`states() - KeyState::Alt`（Shiftは触らない）で足りる。

### 登録モードとAlt素通しの独立性

両機能は完全に独立したレイヤーで実装される: 登録モードはlibsekka（`context.rs`/`capi.rs`）のみ、Alt素通しは`fcitx5-sekka/sekka.cpp`のみ。ファイルレベルで重ならないため、並行実装・並行レビューが可能。強いて依存を挙げるなら、登録モード中にAlt付きキーが来た場合の扱い（モーダルとして飲み込むか、Alt素通しを登録モード中も効かせるか）は、`handle_registration_key`の「それ以外は委譲」ルールに素直に従えば、登録モードのinner側で`other`判定に落ちて確定＋（forward_keyを登録モードでは無効化する設計なら）転送されない、という一貫した挙動になる。この一点だけがdiscuss-phase確認事項として残る。

## 新規 vs 変更コンポーネント（一覧）

| コンポーネント | 種別 | 変更内容 |
|---|---|---|
| `libsekka/src/context.rs` `LastCommit` | 変更 | `reading: String`フィールド追加。`raw_romaji`と同じ規律でreselect/confirm間を引き継ぐ |
| `libsekka/src/context.rs` `build_candidate_list` | 変更 | 戻り値を`(Vec<Candidate>, String)`にし、4分岐それぞれが素のひらがな読みを返す |
| `libsekka/src/context.rs` `SekkaContext` | 変更 | `registration: Option<Box<RegistrationSession>>`フィールド追加。`get_preedit`/`get_candidates`/`get_candidate_index`/`next_candidate`/`prev_candidate`を登録モード委譲対応に。`flush_last_commit`に防御ガード追加 |
| `RegistrationSession`（`context.rs`内） | **新規** | `{ reading: String, inner: SekkaContext, draft: String }` |
| `SekkaContext::begin_registration/finish_registration/cancel_registration/is_registering` | **新規メソッド** | 登録モードの開始・終了。`record_selection`は既存APIをそのまま呼ぶだけ |
| `libsekka/src/capi.rs` `dispatch_input`/`handle_selecting_key` | 変更（シグネチャ） | `&mut SekkaContextFfi` → `&mut SekkaContext, &mut bool`に一般化（挙動不変） |
| `handle_registration_key`（`capi.rs`内） | **新規関数** | Enter/Esc/Ctrl-Gを先取りし、それ以外は既存関数へinner委譲 |
| `sekka_context_process_key_event` | 変更 | 登録モード判定の分岐を1段追加、Ctrl-R判定を`dispatch_input`のD-12フラッシュより前に追加 |
| `libsekka/src/dictionary/user_dict.rs` `record_selection` | **無変更** | 既存実装がそのまま新規単語登録に使える（本文参照） |
| `libsekka/src/candidate.rs`（`Candidate`/`learn_pair`） | **無変更** | 登録モードの`reading`は`learn_pair`と独立した概念として扱う |
| `fcitx5-sekka/src/sekka.h` | **無変更** | C ABIシグネチャに変更なし |
| `fcitx5-sekka/src/sekkacandidatelist.{h,cpp}` | **無変更** | 既存の`get_candidate_*`呼び出しがそのまま登録モードでも動く |
| `fcitx5-sekka/src/sekka.cpp` `SekkaState::keyEvent` | 変更 | `ic_.forwardKey`直前でAltビットを外した`Key`を構築（Alt素通し）。登録モードに関する変更は不要（C ABI経由で透過的に動く） |

## ビルド順序

1. **`LastCommit.reading`の追加と`build_candidate_list`の戻り値変更**（依存なし）。既存の`cargo test`が壊れないことを確認する土台作業。単体で先に着手できる。
2. **`RegistrationSession`と`SekkaContext`の登録系メソッド**（1に依存）。`flush_last_commit`ガード、委譲対応の各種getterを含む。この時点でRustユニットテストだけで「読みの捕捉→内部変換→record_selection呼び出し→索引反映」までを検証できる（fcitx5側は未着手でよい）。
3. **`capi.rs`のリファクタと`handle_registration_key`新設**（2に依存）。既存2関数のシグネチャ変更は挙動不変であることをctest/既存cargo testの全緑で確認してから、Ctrl-R/Enter/Esc分岐を追加する。
4. **libsekka側のユニットテスト拡充**（3まで完了後）: 状態遷移（開始・確定・キャンセル）、学習伝播（登録直後に同じ読みで変換すると候補先頭に出る）、あいまい検索への即時反映（`roman_bucket`/`symspell_bucket`）。ここまでで機能1（単語登録）はfcitx5-sekka側の変更なしに動作するはずである（C ABI無改修のため）。
5. **Alt素通し（`sekka.cpp`のみ）**は1〜4と完全に独立なので、**並行して着手可能**。`ctest`で「Alt+文字キーがAlt無しで転送されること」を固定する。
6. **実機UAT（隔離fcitx5、v1.2の手順を踏襲）**: 単語登録（Ctrl-R→変換→Enter→再変換で候補に出る）とAlt素通し（Vimのノーマルモード操作、Alacritty/gedit相当の実アプリでの確認）。両機能は独立レイヤーなので同一UATセッション内で別項目として検証できる。

順序の根拠: 2は1のデータモデルに依存し、3は2が公開するメソッドに依存するため直列。5は1〜4のどの成果物にも依存しないため、実装リソースが複数あるなら4と5は並行可能（ファイルが重ならないため衝突リスクもない）。6はすべてに依存する最終工程。

## discuss-phaseに委ねる論点（このアーキテクチャが決めないこと）

PROJECT.mdが既に明示している3点に加え、本調査で新たに浮かんだ論点を含む:

- Ctrl-Rを「コミット表示状態（Input状態でlast_commitあり)」だけで受けるか、`Selecting`状態でも受けるか（`begin_registration`の呼び出し箇所が`dispatch_input`だけか`handle_selecting_key`にも要るかを左右する）
- 登録モード中のBackSpace: innerの`backspace()`にそのまま委譲するか、inner側のromaji_buffer/last_commitが尽きたときに登録モード自体を抜けるか
- 登録モード中に「forwardすべき」とinner側が判定したキー（非印字キーなど）を実際にアプリへ転送するか、モーダルとして握りつぶすか（本文で「握りつぶす」を仮の既定として書いたが要確認）
- `cancel_registration`（Esc/Ctrl-G）が外側の`last_commit`（登録開始時に消費した候補）を復元するか、単に破棄するか
- Alt+Shiftのときシフトも含めて素通しするか、Altだけ外すか

## Sources

- `libsekka/src/context.rs`（`SekkaContext`, `ConversionState`, `LastCommit`, `flush_last_commit`, `convert_and_stage`, `confirm`, `begin_reselect`）
- `libsekka/src/capi.rs`（`dispatch_input`, `handle_selecting_key`, `sekka_context_process_key_event`, `SekkaContextFfi`）
- `libsekka/src/dictionary/mod.rs`（`Dictionary`トレイト, `record_selection`のデフォルト実装）
- `libsekka/src/dictionary/user_dict.rs`（`UserDict::record_selection`, D-73/D-95のインデックス反映フック）
- `libsekka/src/candidate.rs`（`Candidate`, `learn_pair`, `build_candidates`, `sort_candidates`）
- `fcitx5-sekka/src/sekka.cpp`（`SekkaState::keyEvent`, トリガーキー判定, `updatePreedit`, `checkAndCommit`）
- `fcitx5-sekka/src/sekka.h`（C ABI宣言, `SekkaState`/`SekkaEngine`）
- `fcitx5-sekka/src/sekkacandidatelist.h/.cpp`（候補リストがC ABIをどう呼ぶか）
- `/nix/store/.../fcitx5-5.1.19/include/Fcitx5/Utils/fcitx-utils/key.h`（`Key`コンストラクタ, `KeyStates`）
- `.planning/PROJECT.md`（v1.3のGoal/Key context/Out of Scope）

---
*Architecture research for: IME milestone v1.3（単語登録・Alt素通し）*
*Researched: 2026-09-27*
