# Requirements: fcitx5-sekka

**Defined:** 2026-09-27
**Milestone:** v1.2 確定挙動と候補順位の不具合修正
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1.2 Requirements

確定した文字列が後続キーの転送で消えないようにし、学習したあいまい候補が読みの完全一致の候補を追い越さないようにする。

**前提:** 本家 Sekka（kiyoka/sekka）の挙動は調べるが準拠目標にはせず、判断材料の一つとしてよりよい方法を選ぶ（ユーザー指定、2026-09-27）。要件は「何ができればよいか」だけを定め、方式（連結 commit／キーの素通し／BackSpace の具体的な動き／比較順の入れ替え方）は各フェーズの discuss で決める。調査結果は `.planning/research/SUMMARY.md`。

### 確定の保持（COMMIT）

- [x] **COMMIT-01**: 未変換のローマ字の直後に記号キー（`+` など）を打っても、それまでの入力が消えずにアプリへ届く（例: `C` `t` `r` `l` `+` で「Ctrl+」相当がアプリに残る）
- [x] **COMMIT-02**: 確定と同時に Enter・Esc・Tab・矢印・Ctrl 系のキーを押しても、確定文字列とキーの効果の両方がアプリに届く
- [x] **COMMIT-03**: 候補ウインドウ表示中に BackSpace を押しても、キーがアプリへ漏れない（具体的な挙動は本家・ddskk・現行 D-09/D-13 を比較して discuss で決める）
- [x] **COMMIT-04**: COMMIT-01〜03 の修正効果を、Wayland（Hyprland）上の Alacritty または WezTerm 内の TUI で手動確認する。実デスクトップの fcitx5 設定を書き換えない手順で行う（隔離 DBus E2E の緑だけを根拠にしない）

### 候補の順位（RANK）

- [x] **RANK-01**: 学習の有無にかかわらず、読みが完全一致する候補があいまい一致の候補より常に上に来る（例: `Moto`→元 を学習した後でも `Ato` の先頭は 後）
- [x] **RANK-02**: 完全一致の候補の中では、これまでどおり学習した候補が上に来る

## Future Requirements

- **RANK-F1**: 打ち間違いの綴りを再入力したとき、前回あいまい一致で選んだ候補を先頭にする／しないの扱い（学習の単位を「読み」から「入力綴り」へ変えるかどうか）。v1.2 では学習の単位（読み → 単語）を変えない（ユーザー判断、2026-09-27）。Phase 8 の D-144（完全一致の候補を常にあいまい一致の候補より上に置く）のもとでは、前回あいまい一致で選んだ候補が第1候補になる挙動は、打ち間違いの綴りに完全一致の候補が無い場合に限り残る。完全一致の候補がある綴りでは、その候補は完全一致の候補の後ろ（あいまい一致の段の先頭、D-145）に並ぶ（D-154 で訂正）
- **COMMIT-F1**: ヘッドレス Wayland コンポジタ（sway headless 等）を入れ子で起動し、waylandim 経路の確定と転送を E2E で自動再現するハーネス。v1.2 は手動確認に留める（ユーザー判断、2026-09-27）

## Out of Scope

| Feature | Reason |
|---------|--------|
| ユーザー単語登録 | 新機能。v1.2 は不具合修正に限る（todo に残す） |
| `+` / `` ` `` / `=` の変換時の解釈（送り仮名マーカー等） | 新機能。COMMIT-01 は入力中に文字が消えないことだけを扱う |
| v1.0 / v1.1 から持ち越した tech debt（TOCTOU、CI の E2E、D-97 等） | ユーザー判断で v1.2 に入れない（PROJECT.md Backlog） |
| fcitx5 本体・Hyprland・端末エミュレータ側の修正 | 本プロジェクトの管理外。必要なら upstream 報告に留める |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| COMMIT-01 | Phase 9 | Complete |
| COMMIT-02 | Phase 9 | Complete |
| COMMIT-03 | Phase 9 | Complete |
| COMMIT-04 | Phase 9 | Complete |
| RANK-01 | Phase 8 | Complete |
| RANK-02 | Phase 8 | Complete |

**Coverage:**

- v1.2 requirements: 6 total
- Mapped to phases: 6
- Unmapped: 0

---
*Requirements defined: 2026-09-27*
*Last updated: 2026-09-27 after Phase 8 completion (RANK-01/02 Complete)*
