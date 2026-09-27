# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- ✅ **v1.1 辞書パスの StandardPaths 探索化** — Phases 6-7（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.1-ROADMAP.md)
- 🚧 **v1.2 確定挙動と候補順位の不具合修正** — Phases 8-9（in progress）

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

### 🚧 v1.2 確定挙動と候補順位の不具合修正（In Progress）

**Milestone Goal:** 確定した文字列が後続キーの転送で消えないようにし、学習したあいまい候補が読みの完全一致の候補を追い越さないようにする。本家 Sekka の挙動は調べるが準拠目標にはせず、判断材料の一つとしてよりよい方法を選ぶ。新機能（単語登録など）は入れない。

- [x] **Phase 8: 候補順位の再設計（学習が完全一致を追い越さない）** - `candidate.rs` のソート順を直し、あいまい一致で学習した候補が完全一致の候補を追い越さないようにする (completed 2026-09-27)
- [x] **Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正** - `sekka.cpp` のcommit/forward経路を再構成し、確定と同時のキー転送で文字列が消えないようにし、Wayland実機で確認する (completed 2026-09-27)

## Phase Details

### Phase 8: 候補順位の再設計（学習が完全一致を追い越さない）

**Goal**: 学習の有無にかかわらず、読みが完全一致する候補が常にあいまい一致の候補より上に来て、完全一致の候補どうしの中ではこれまでどおり学習した候補が上に来る順序にする。
**Depends on**: Nothing（Phase 9 とは独立な不具合。`libsekka/src/candidate.rs` の `sort_candidates` 一関数に閉じたスコープ。research/SUMMARY.md の推奨順に従い、独立性が高く低リスクなこちらを先に倒す）
**Requirements**: RANK-01, RANK-02
**Success Criteria** (what must be TRUE):

  1. `Moto`→元 を学習した状態で `Ato` と入力しても、完全一致の候補（後）が先頭に表示され、あいまい一致で学習した「元」はそれより後に並ぶ（学習の有無に関わらず常にこの順）
  2. 完全一致の候補が複数ある場合は、これまでどおり学習して選んだ候補が先頭に表示される（退行なし）
  3. 本家Sekka（kiyoka/sekka）の学習単位・順位付けの調査結果と、選んだ比較順（tier と frequency の関係）およびその理由が Key Decisions に記録として残る
  4. 新しい順序を固定する回帰テスト（`Moto`→元→`Ato` の順序、`merge_candidate` のtier扱い）を含め、3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が全通過する

**Plans**: 3/3 plans executed

Plans:
**Wave 1**

- [x] 08-01-PLAN.md — トレーサー: `Moto`→元 を学習したあとの `Ato` の第1候補が 後 になる経路を context テストと隔離 fcitx5 の E2E で通し、`sort_candidates` に段（`match_stage`）を挟む（D-144）。比較規則（RANK-01/02・D-145・D-146）の単体テストとコメント（D-152）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 08-02-PLAN.md — `merge_candidate` が段を跨ぐ頻度を持ち越さず tier を最小値で畳む（D-147、`Kado`→角 のあとの `Kaku`）。アドオンを作り直して clippy と3層テストゲート（D-151）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 08-03-PLAN.md — Key Decisions に本家の調査結果・比較順・理由を記録（D-153）、RANK-F1 と todo の記述を D-144 のもとでの意味に訂正（D-154）

### Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正

**Goal**: 確定と同時に後続キーが転送されても確定文字列がアプリに届くようにし、候補ウインドウ表示中のBackSpaceがアプリへ漏れないようにし、その効果をWayland実機で確認する。
**Depends on**: Nothing（Phase 8 とは独立な不具合。ロードマップの並び順は低リスクな不具合Bを先に倒す方針による）
**Requirements**: COMMIT-01, COMMIT-02, COMMIT-03, COMMIT-04
**Success Criteria** (what must be TRUE):

  1. 未変換のローマ字の直後に記号キー（`+` など）を打っても、それまでの入力が消えずにアプリへ届く（例: `Ctrl` の後の `+` で「Ctrl+」相当がアプリに残る）
  2. 確定と同時にEnter・Esc・Tab・矢印・Ctrl系のキーを押しても、確定文字列とキーの効果の両方がアプリに届く
  3. 候補ウインドウ表示中にBackSpaceを押してもキーがアプリへ漏れず、その扱い（本家・ddskk・現行D-09/D-13を比較した上での選び直し方）が決め直されている
  4. Wayland（Hyprland）上の Alacritty または WezTerm 内の TUI を実際に操作し、上記1〜3の効果を目視で確認できる。手順は実デスクトップの fcitx5 設定を書き換えないものを Phase 9 で決める（既存の隔離環境は Wayland を無効化しているため、そのままでは使えない）。隔離 DBus E2E の緑だけを「直った」根拠にしない

**Plans**: 4/4 plans executed

Plans:
**Wave 1**

- [x] 09-01-PLAN.md — 隔離 fcitx5 を実 Hyprland に繋ぐ手順を `uat/` に残し（D-156 / COMMIT-04）、修正前のアドオンで Alacritty と gedit の48セルの実機ログを取って原因と COMMIT-02 の判定を `09-D155-LOG.md` に書く（D-155。ユーザーの実機操作を含む）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 09-02-PLAN.md — D-163 の判定（条件付き checkpoint）→ トレーサー `C t r l +` → 「Ctrl+」を1回で確定・転送なし → 印字キーの連結を全状態と境界に広げ、意味が変わるテストを書き換えて3層ゲート（D-158 / D-162 / D-164）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 09-03-PLAN.md — 確定表示中・選び直し中の BackSpace を「元のローマ字に戻して1文字削る」にする（`LastCommit.raw_romaji`、BackSpace を flush より前に判定、D-09 の表に BackSpace。D-160 / D-161）。隔離 DBus の E2E と3層ゲート

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 09-04-PLAN.md — `sekka.cpp` の順序保証コメントを実機ログで訂正し最終ゲート（D-166 / D-165）→ 修正後のアドオンを実 Hyprland の Alacritty で目視確認（D-156 / COMMIT-04。ユーザーの実機操作を含む）→ `09-D156-UAT.md` と Key Decisions の1行

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6-7 | v1.1 | 9/9 | Complete | 2026-09-27 |
| 8. 候補順位の再設計 | v1.2 | 3/3 | Complete    | 2026-09-27 |
| 9. 確定直後のキー転送とBackSpace修正 | v1.2 | 4/4 | Complete    | 2026-09-27 |
