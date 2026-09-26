# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- 🚧 **v1.1 辞書パスの StandardPaths 探索化** — Phase 6-7（in progress）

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

### 🚧 v1.1 辞書パスの StandardPaths 探索化 (In Progress)

**Milestone Goal:** 辞書の位置を fcitx5 の StandardPaths で解決し、`/usr/share` を持たない環境（NixOS 等）でも設定なしで Sekka が動くようにする。

- [x] **Phase 6: 辞書パスのStandardPaths探索化** - マスター辞書はStandardPathsで探索し、ユーザー辞書は既定パスをStandardPathsのユーザーディレクトリへ揃える (completed 2026-09-27)
- [x] **Phase 7: 検証とドキュメント更新** - E2Eで新しいパス解決を固定し、README/spec文書に探索仕様を反映する (completed 2026-09-27)

## Phase Details

### Phase 6: 辞書パスのStandardPaths探索化

**Goal**: マスター辞書とユーザー辞書の既定パスがStandardPaths経由で解決され、`/usr/share`を持たない環境（NixOS等）でも設定なしでSekkaが変換できる。明示指定・旧設定値との互換、CR-01の書き込み可能パス拒否ガードは維持される。
**Depends on**: Phase 5（v1.0。既存の `sekka.cpp` `openDictionaries()` を拡張する）
**Requirements**: PATH-01, PATH-02, PATH-03, PATH-04, PATH-05, PATH-06, PATH-07, USER-01, USER-02, USER-03, BUILD-01, BUILD-02
**Success Criteria** (what must be TRUE):

  1. `DictionaryPath` を指定せず、`/usr/share` を持たない環境（`XDG_DATA_DIRS` 上の別 prefix にだけ辞書がある NixOS 相当）でも、設定なしでマスター辞書が見つかり変換できる
  2. `$XDG_DATA_HOME/fcitx5/sekka/master-dict.db`（書き込み不可 0444）に置いた辞書が、システムの辞書より優先してロードされる。書き込み可能パスを拒否する CR-01 ガードは維持される
  3. `DictionaryPath` を明示指定した場合は探索を行わずそのパスだけを使い、`sekka.conf` に v1.0 の旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` が残っている環境でも（そのパスに辞書が無い NixOS 相当を含む）マスター辞書を読み込める（方式は discuss で決める）
  4. マスター辞書が探索でも見つからないとき、探した場所を含む辞書エラー通知が出て、設定UIでパスを変更・消去すると fcitx5 を再起動せずに探索結果または指定パスへ切り替わる
  5. ユーザー辞書は `UserDictionaryPath` 未指定時に `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` に作られ（`XDG_DATA_HOME` 未設定なら v1.0 と同じパスで学習データを引き継ぐ）、明示指定時はそのパスが使われる。ビルドは新 `StandardPaths` API のみを使い、fcitx5 5.1.13 未満は configure 時にエラーで止まる

**Plans**: 5/5 plans executed

Plans:
**Wave 1**

- [x] 06-01-PLAN.md — トレーサー: 空の DictionaryPath から StandardPaths::locateAll で探したマスター辞書を CR-01 + D-64 の候補ウォークで読む一本道、fcitx5 下限 5.1.13（README・CI 含む）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 06-02-PLAN.md — 候補の順序・飛ばし・非フォールバックのテスト固定、探索で見つからないときの探索場所つき通知（D-127）と通知の束による重複抑止

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 06-03-PLAN.md — DictionaryPath の既定値を空に、v1.0 旧既定値の完全一致読み替え（書き戻さない、全読込経路）、2つのパス項目のツールチップと訳

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 06-04-PLAN.md — ユーザー辞書の既定パスを StandardPaths::userDirectory(PkgData) へ（v1.0 と同一パス、例外・相対パス・作成失敗で落ちない）

**Wave 5** *(gap closure — blocked on Wave 4 completion)*

- [x] 06-05-PLAN.md — G-06-1（06-REVIEW CR-01）: 探索場所の列挙が失敗しても見つかった候補を捨てない（locate と列挙の例外境界を分離）、回帰テスト

### Phase 7: 検証とドキュメント更新

**Goal**: StandardPaths化された辞書パス解決がE2Eで固定され、README（日英）とspec文書が新しい探索順・優先順位・0444の条件を正しく説明している。
**Depends on**: Phase 6
**Requirements**: TEST-01, TEST-02, TEST-03, DOC-01
**Success Criteria** (what must be TRUE):

  1. 隔離fcitx5で `XDG_DATA_DIRS` を一時 prefix だけに向けたE2Eが、その prefix の辞書で変換できることを確かめる
  2. 隔離fcitx5で `XDG_DATA_HOME` を一時ディレクトリに向けたE2Eが、ユーザー辞書がそこに作られ学習が永続化されることを確かめる
  3. 既存の3層テストゲート（`cargo test` / `ctest` / `pytest e2e`）が変更後も全て通る
  4. README（日英）とspec文書が、辞書の探索順・明示指定による上書き・0444の条件を説明している

**Plans**: 4/4 plans executed

Plans:
**Wave 1**

- [x] 07-01-PLAN.md — トレーサー: DictionaryPath を書かず XDG_DATA_DIRS をパッケージ相当の一時 prefix だけに向けた隔離 fcitx5 がその辞書で変換できる（ハーネスの行の省略・環境変数の上書き・package_prefix）、上書きの門番テスト、探索で見つからない通知（D-132）
- [x] 07-04-PLAN.md — DOC-01: README（日英）の設定表と「辞書の探索」の節、libsekka README の dump の例、spec.md FR-004/FR-005・quickstart.md・research.md を探索仕様に合わせる

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 07-02-PLAN.md — 旧既定値の読み替え（D-133）・SetConfig で空にしたときの切り替え（D-134）・XDG_DATA_HOME の辞書の優先と CR-01（D-135）の E2E、3層ゲート
- [x] 07-03-PLAN.md — TEST-02: XDG_DATA_HOME の既定パスにユーザー辞書が作られ学習が再起動後も残る E2E（D-136）、USER-02 を GTest で担保する記録（D-137）、3層ゲート

## Progress

**Execution Order:**
Phases execute in numeric order: 6 → 7

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6. 辞書パスのStandardPaths探索化 | v1.1 | 5/5 | Complete    | 2026-09-27 |
| 7. 検証とドキュメント更新 | v1.1 | 4/4 | Complete    | 2026-09-27 |
