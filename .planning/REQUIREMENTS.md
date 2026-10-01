# Requirements: fcitx5-sekka

**Defined:** 2026-09-27
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1.3 Requirements

milestone v1.3「単語登録と Alt 素通し」の要件。各要件はロードマップのフェーズに1対1で対応する。細部の操作（キー割り当て・打鍵列）は discuss-phase で打鍵列表を示して決める。

### 単語登録（REG）

- [x] **REG-01**: 変換中に Ctrl-R を押すと登録モードに入り、preedit に読み（変換対象のひらがな）と組み立て中の単語が見える
- [x] **REG-02**: 登録モードの中でもローマ字入力・Ctrl-J 変換・選び直しがそのまま使え、確定した文字列はアプリへ出ずに組み立て中の単語の後ろに足される
- [x] **REG-03**: Enter で（読み, 単語）がユーザー辞書に登録され、単語がアプリへ確定する
- [x] **REG-04**: 取消キー（Esc 等。キーは discuss-phase で決める）で登録をやめると、何も登録・確定されず Ctrl-R 前の変換状態に戻る
- [x] **REG-05**: 単語が空のまま Enter しても登録しない
- [x] **REG-06**: 同じ（読み, 単語）を再登録しても辞書に重複ができない
- [x] **REG-07**: 登録した語が、同じ読みの次の変換で第1候補になる
- [x] **REG-08**: 登録した語が、ローマ字の揺れ（あいまい一致）でも候補に出る
- [x] **REG-09**: 登録した語が fcitx5 の再起動後も残る
- [x] **REG-10**: 登録中にフォーカスが外れる／リセットされても、組み立て途中の文字列がアプリへ漏れず、状態が壊れない

### Alt 素通し（ALT）

- [x] **ALT-01**: Sekka が有効な間、Sekka に届いた `Alt+印字キー` が Alt を外した素のキーとしてアプリへ届く（`Alt+d` → `d`）。設定項目は設けない
- [x] **ALT-02**: preedit にローマ字や候補が残っているときに `Alt+キー` を押すと、残っていた文字列を確定してから Alt を外したキーを送る（未確定の入力は失われない）
- [x] **ALT-03**: `Alt+Shift+キー` と `Alt+非印字キー`（`Alt+Enter` 等）の扱いが決まっており、そのとおりに動く

### 検証（TEST）

- [x] **TEST-04**: 両機能の主要な流れが隔離 fcitx5 の E2E で固定され、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する
- [x] **TEST-05**: 実デスクトップの設定を書き換えずに Wayland（Hyprland）で目視確認する — Alacritty 上の Vim（`Alt+d` `Alt+d` で `dd`）と、gedit での登録→再変換

## Future Requirements

次 milestone 以降。現行ロードマップには含めない。

### 単語登録

- **REG-F1**: 登録した語を削除できる（IME 内・外部ツールとも。本家にも削除操作は無い）

## Out of Scope

| Feature | Reason |
|---------|--------|
| 外部ツールでの単語登録 | 登録を思い立つのは変換中に「候補に出てこない」と気づいたときで、読みが preedit にある。登録 UI は IME 内の登録モードに絞った（2026-09-27、ユーザー判断） |
| 直前の確定をまとめて登録する方式 | 同上。あらかじめ区切って確定しておく前提が、登録を思い立つ流れに合わない |
| Alt 素通しの設定トグル | モードを一つ増やすことになり、Sekka のモードレス設計に反する。代償（Sekka 有効中は Alt を Meta として使えない）は承知で採る（2026-09-27、ユーザー判断） |
| fcitx5 のグローバルホットキーに取られる Alt 系キーの素通し | fcitx5 本体が IME より先に消費するので Sekka に届かない。ALT-01 の保証は「Sekka に届いたキー」に限る |

## Traceability

どのフェーズがどの要件を担うか。

| Requirement | Phase | Status |
|-------------|-------|--------|
| REG-01 | Phase 10 | Complete |
| REG-02 | Phase 10 | Complete |
| REG-03 | Phase 10 | Complete |
| REG-04 | Phase 10 | Complete |
| REG-05 | Phase 10 | Complete |
| REG-06 | Phase 10 | Complete |
| REG-07 | Phase 10 | Complete |
| REG-08 | Phase 10 | Complete |
| REG-09 | Phase 10 | Complete |
| REG-10 | Phase 10 | Complete |
| ALT-01 | Phase 11 | Complete |
| ALT-02 | Phase 11 | Complete |
| ALT-03 | Phase 11 | Complete |
| TEST-04 | Phase 11 | Complete |
| TEST-05 | Phase 11 | Complete |

**Coverage:**

- v1.3 requirements: 15 total
- Mapped to phases: 15
- Unmapped: 0 ✓

---
*Requirements defined: 2026-09-27*
*Last updated: 2026-09-27 after ROADMAP.md creation (Phase 10-11 traceability)*
