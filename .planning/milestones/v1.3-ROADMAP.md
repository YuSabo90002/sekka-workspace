# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- ✅ **v1.1 辞書パスの StandardPaths 探索化** — Phases 6-7（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 確定挙動と候補順位の不具合修正** — Phases 8-9（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.2-ROADMAP.md)
- 🚧 **v1.3 単語登録と Alt 素通し** — Phases 10-11（in progress）

## Phases

<details>
<summary>✅ v1.0 実機検証と本家Sekka準拠化 (Phases 1-5、全11フェーズ) — SHIPPED 2026-09-26</summary>

既存実装（`specs/001-fcitx5-sekka-impl` の全52タスク）を隔離fcitx5環境の実機で検証し、検証の前提として仕様の本家Sekka（kiyoka/sekka）乖離を潰すための挿入フェーズを5本立てたマイルストーン。新規機能の追加はゼロ。

- [x] Phase 1: 実装済みベースライン（001-fcitx5-sekka-impl） (0/0 plans) — completed 2026-09-19
- [x] Phase 1.1: 操作モデルを本家Sekka準拠に変更 (INSERTED) (5/5 plans) — completed 2026-09-20
- [x] Phase 1.2: 選び直しの実現方式を再設計 (INSERTED) (5/5 plans) — completed 2026-09-20
- [x] Phase 1.3: 句読点・ASCII記号の変換を本家Sekka準拠にする (INSERTED) (3/3 plans) — completed 2026-09-22
- [x] Phase 1.4: 候補選択の学習をユーザー辞書へ配線する (INSERTED) (4/4 plans) — completed 2026-09-22
- [x] Phase 2: コア変換フロー検証 (7/7 plans) — completed 2026-09-23
- [x] Phase 2.1: あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す (INSERTED) (6/6 plans) — completed 2026-09-23
- [x] Phase 3: 辞書・あいまい検索検証 (6/6 plans) — completed 2026-09-23
- [x] Phase 3.1: 訓令式ローマ字のあいまい検索をSymSpell第2層で本家準拠に戻す (INSERTED) (5/5 plans) — completed 2026-09-25
- [x] Phase 4: ユーザー辞書・学習機能検証 (5/5 plans) — completed 2026-09-26
- [x] Phase 5: fcitx5統合・設定検証 (6/6 plans) — completed 2026-09-26

**合計:** 11フェーズ / 52プラン / 122タスク（フェーズ成果物は `milestones/v1.0-phases/`、要件は `milestones/v1.0-REQUIREMENTS.md`、監査は `milestones/v1.0-MILESTONE-AUDIT.md`）

</details>

<details>
<summary>✅ v1.1 辞書パスの StandardPaths 探索化 (Phases 6-7) — SHIPPED 2026-09-27</summary>

辞書の位置を fcitx5 の StandardPaths で解決し、`/usr/share` を持たない環境（NixOS 等）でも設定なしで Sekka が動くようにしたマイルストーン。アプリ側の可搬性修正に限り、Nix パッケージは作っていない。

- [x] Phase 6: 辞書パスのStandardPaths探索化 (5/5 plans) — completed 2026-09-27
- [x] Phase 7: 検証とドキュメント更新 (4/4 plans) — completed 2026-09-27

**合計:** 2フェーズ / 9プラン / 19タスク（フェーズ成果物は `milestones/v1.1-phases/`、要件は `milestones/v1.1-REQUIREMENTS.md`、監査は `milestones/v1.1-MILESTONE-AUDIT.md`）

</details>

<details>
<summary>✅ v1.2 確定挙動と候補順位の不具合修正 (Phases 8-9) — SHIPPED 2026-09-27</summary>

学習したあいまい候補が読みの完全一致の候補を追い越さないように候補の比較順を直し、確定と同時のキー転送で確定文字列が消える不具合と候補ウインドウ表示中の BackSpace の漏れを直して、実 Hyprland 上で目視確認したマイルストーン。本家 Sekka は判断材料に留め、新機能は入れていない。

- [x] Phase 8: 候補順位の再設計（学習が完全一致を追い越さない） (3/3 plans) — completed 2026-09-27
- [x] Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正 (4/4 plans) — completed 2026-09-27

**合計:** 2フェーズ / 7プラン / 17タスク（フェーズ成果物は `milestones/v1.2-phases/`、要件は `milestones/v1.2-REQUIREMENTS.md`、監査は `milestones/v1.2-MILESTONE-AUDIT.md`）

</details>

### 🚧 v1.3 単語登録と Alt 素通し (In Progress)

**Milestone Goal:** 候補に出てこない語を、変換中のその場で登録できるようにする。Alt を押しながら打ったキーを素のキーとしてアプリへ送り、IME を切り替えずに Vim などを操作できるようにする。

- [x] **Phase 10: 単語登録** - 変換中に Ctrl-R で登録モードに入り、Sekka 自身の変換で組み立てた語をユーザー辞書へ登録できる (completed 2026-09-29)
- [x] **Phase 11: Alt 素通しと統合検証** - Alt+キーが素のキーとしてアプリへ届き、単語登録と合わせて隔離環境・実デスクトップの両方で確認済みになる (completed 2026-10-01)

## Phase Details

### Phase 10: 単語登録

**Goal**: 変換中に候補に出てこない語を、その場で読みと単語を組み立ててユーザー辞書に登録でき、以後の変換（完全一致・あいまい一致とも）でその語が使えるようになる
**Depends on**: Phase 9
**Requirements**: REG-01, REG-02, REG-03, REG-04, REG-05, REG-06, REG-07, REG-08, REG-09, REG-10
**Success Criteria** (what must be TRUE):

  1. 変換中に Ctrl-R を押すと登録モードに入り、読み（変換対象のひらがな）と組み立て中の単語が preedit に見える
  2. 登録モードの中でもローマ字入力・Ctrl-J 変換・選び直しがそのまま使え、確定した文字列はアプリへ出ずに組み立て中の単語の末尾に足される
  3. Enter で（読み, 単語）がユーザー辞書に登録されて単語がアプリへ確定し、その読みでの次回以降の変換で完全一致・あいまい一致のどちらでも候補に出る
  4. 単語が空のまま Enter しても登録されず、同じ（読み, 単語）を重ねて登録しても辞書に重複ができない
  5. 取消操作やフォーカス喪失で登録をやめても、組み立て途中の文字列がアプリへ漏れず Ctrl-R 前の変換状態に戻り、登録済みの語は fcitx5 の再起動後も残る

**Plans:** 6/6 plans complete

Plans:
**Wave 1**

- [x] 10-01-PLAN.md — トレーサー: `Sekka C-j C-r Seki C-j Ka C-j Enter` で石火を登録・確定（libsekka → C ABI → preedit/panel の振り分け → E2E）と、D-182 の登録操作（最大＋1・重複なし・索引反映）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 10-02-PLAN.md — 1段の入口と出口: 候補ウインドウ中の C-r、D-169 の受け付けない形、取消（D-174/D-179）、空の Enter、Enter の3状態、内側の候補ウインドウとクリック、ctest 新設

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 10-03-PLAN.md — 登録中のキーの表の残り（BackSpace・転送するはずのキー・記号・C-m）と、段数無制限の再帰登録（D-171）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 10-04-PLAN.md — フォーカス喪失（D-180）と明示リセット・IM 切替（D-181）の後始末、`sekka_context_finalize_for_reset` と `SekkaState::reset` の付け替え

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 10-05-PLAN.md — 辞書側の E2E: 重複なし（dump）・学習済みの読みでも第1候補・あいまい一致・SIGTERM / SIGKILL 後の永続化、フェーズ最後の3層ゲート

**Wave 6** *(blocked on Wave 5 completion)*

- [x] 10-06-PLAN.md — D-170 / D-171 の見た目の実機 UAT（gedit / Alacritty、隔離 fcitx5 を実 Hyprland に接続）

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲート（`cargo test` / ctest / `pytest e2e`）が全て緑

### Phase 11: Alt 素通しと統合検証

**Goal**: Sekka が有効な間 Alt を押しながら打ったキーが素のキーとしてアプリへ届くようになり、単語登録と合わせて隔離 fcitx5 の自動テストと実デスクトップの目視確認の両方を通す
**Depends on**: Phase 10
**Requirements**: ALT-01, ALT-02, ALT-03, TEST-04, TEST-05
**Success Criteria** (what must be TRUE):

  1. Sekka が有効な間、Alt+印字キーが Alt を外した素のキーとしてアプリへ届く。設定項目は無い
  2. preedit にローマ字や候補が残っている状態で Alt+キーを押すと、残っていた内容を確定してから Alt を外したキーが送られ、未確定の入力は失われない
  3. Alt+Shift+キー と Alt+非印字キー（Alt+Enter 等）の扱いが決まっており、そのとおりに動く
  4. 単語登録と Alt 素通しの両方の主要な流れが隔離 fcitx5 の E2E で固定され、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する
  5. 実デスクトップの設定を書き換えずに Wayland（Hyprland）上で、Alacritty の Vim（`Alt+d` `Alt+d` で `dd`）操作と gedit での登録→再変換を目視確認する

**Plans:** 5/5 plans complete

Plans:
**Wave 1**

- [x] 11-01-PLAN.md — トレーサー: 空の `Alt+d` → `d`（fcitx5 の正規化を避けて正規化前の keysym を渡す C++ の変更 → `dispatch_input` の Alt の分岐 → E2E）と、期待値が変わる既存テスト4本の置き換え

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 11-02-PLAN.md — D-185 の表の2〜4行目（ローマ字入力中・確定表示中・候補ウインドウ中と D-09 の表のキー）と D-12 の学習、ドキュメントコメント

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 11-03-PLAN.md — D-186（Shift）・範囲・キーリピート、D-187 / D-188（Alt を外さない側）・キーを離したイベント（ALT-03）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 11-04-PLAN.md — 登録と Alt 素通しをつなぐ E2E、`would_forward_outside_registration` のドキュメント、3層ゲートの全通過（TEST-04）

**Wave 5** *(blocked on Wave 4 completion)*

- [x] 11-05-PLAN.md — 実 Hyprland での D-189 の6項目の UAT（Alacritty の Vim と gedit、TEST-05。checkpoint）

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6-7 | v1.1 | 9/9 | Complete | 2026-09-27 |
| 8-9 | v1.2 | 7/7 | Complete | 2026-09-27 |
| 10. 単語登録 | v1.3 | 6/6 | Complete    | 2026-09-29 |
| 11. Alt 素通しと統合検証 | v1.3 | 5/5 | Complete    | 2026-10-01 |
