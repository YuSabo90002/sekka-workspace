# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- ✅ **v1.1 辞書パスの StandardPaths 探索化** — Phases 6-7（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 確定挙動と候補順位の不具合修正** — Phases 8-9（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.2-ROADMAP.md)
- ✅ **v1.3 単語登録と Alt 素通し** — Phases 10-11（shipped 2026-10-01） — [アーカイブ全文](milestones/v1.3-ROADMAP.md)
- ✅ **v1.4 MRU 学習とローマ字規則の補完** — Phases 12-13（shipped 2026-10-03） — [アーカイブ全文](milestones/v1.4-ROADMAP.md)
- ✅ **v1.5 スラッシュ区切りとリアルタイムガイド** — Phases 14-16（shipped 2026-10-12） — [アーカイブ全文](milestones/v1.5-ROADMAP.md)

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

<details>
<summary>✅ v1.3 単語登録と Alt 素通し (Phases 10-11) — SHIPPED 2026-10-01</summary>

候補に出てこない語を変換中のその場で Ctrl-R から登録できるようにし（Sekka 自身の変換で単語を組み立て、段数無制限の再帰登録・取消・フォーカス喪失の巻き戻し・再起動後の永続化まで）、Alt を押しながら打った印字キーを Alt を外した文字として確定して IME を切り替えずに Vim などを操作できるようにしたマイルストーン。両機能は隔離 fcitx5 の E2E と実 Hyprland 上の Alacritty（nvim）・gedit の目視 UAT で確認した。

- [x] Phase 10: 単語登録 (6/6 plans) — completed 2026-09-29
- [x] Phase 11: Alt 素通しと統合検証 (5/5 plans) — completed 2026-10-01

**合計:** 2フェーズ / 11プラン / 23タスク（フェーズ成果物は `milestones/v1.3-phases/`、要件は `milestones/v1.3-REQUIREMENTS.md`、監査は `milestones/v1.3-MILESTONE-AUDIT.md`）

</details>

<details>
<summary>✅ v1.4 MRU 学習とローマ字規則の補完 (Phases 12-13) — SHIPPED 2026-10-03</summary>

候補の学習を頻度から MRU（最後に選んだ語が各段の先頭）へ切り替えて単語登録も同じ記録に統合し、v1.3 以前のユーザー辞書を順位を保ったまま起動時に一度だけ移行するようにした。あわせてローマ字→かなの規則表に本家 kiyoka/sekka の非 AZIK 表の46規則（-ye 拗音・v 行・w 系・-yi 系・thu/dhu・`l` 小書き）を足し、`wi`/`we` を他3 IME に合わせて うぃ/うぇ にした。MRU は隔離 fcitx5 の E2E と実機 UAT（M1〜M6 PASS）で確認した。

- [x] Phase 12: MRU 学習 (6/6 plans) — completed 2026-10-03
- [x] Phase 13: ローマ字規則の補完 (2/2 plans) — completed 2026-10-03

**合計:** 2フェーズ / 8プラン / 18タスク（フェーズ成果物は `milestones/v1.4-phases/`、要件は `milestones/v1.4-REQUIREMENTS.md`、監査は `milestones/v1.4-MILESTONE-AUDIT.md`）

</details>

<details>
<summary>✅ v1.5 スラッシュ区切りとリアルタイムガイド (Phases 14-16) — SHIPPED 2026-10-12</summary>

英字と日本語を `/` で区切って1文節ずつ変換できるようにし（案 B、`Linux/nihongo` Ctrl-J → 「Linux日本語」の14打）、最後の Ctrl-J から30秒の間は打っているローマ字の第1候補を auxUp に `[日本語]` で出すリアルタイムガイドを入れたマイルストーン（Ctrl-G・フォーカス喪失・30秒で止まる、設定トグルなし）。v1.4 監査が持ち越したローマ字の負債（13-REVIEW IN-01〜03）も閉じた。共有ファイルは最後に触る Phase 16 だけが covered_files に入れる境界で、2回目の `verified_closeout`。

- [x] Phase 14: ローマ字の負債整理 (1/1 plans) — completed 2026-10-11
- [x] Phase 15: スラッシュ区切り (2/2 plans) — completed 2026-10-11
- [x] Phase 16: リアルタイムガイド (4/4 plans) — completed 2026-10-12

**合計:** 3フェーズ / 7プラン / 17タスク（フェーズ成果物は `milestones/v1.5-phases/`、要件は `milestones/v1.5-REQUIREMENTS.md`、監査は `milestones/v1.5-MILESTONE-AUDIT.md`）

</details>

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6-7 | v1.1 | 9/9 | Complete | 2026-09-27 |
| 8-9 | v1.2 | 7/7 | Complete | 2026-09-27 |
| 10-11 | v1.3 | 11/11 | Complete | 2026-10-01 |
| 12-13 | v1.4 | 8/8 | Complete | 2026-10-03 |
| 14-16 | v1.5 | 7/7 | Complete | 2026-10-12 |
