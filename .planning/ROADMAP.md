# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)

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

## Next Milestone

未設定。`/gsd-new-milestone` で questioning → research → requirements → roadmap を回す。v1.0 が tech debt として持ち越した項目は `PROJECT.md` の「Next Milestone Goals」に一覧がある。
