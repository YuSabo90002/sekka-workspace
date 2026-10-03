# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- ✅ **v1.1 辞書パスの StandardPaths 探索化** — Phases 6-7（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 確定挙動と候補順位の不具合修正** — Phases 8-9（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.2-ROADMAP.md)
- ✅ **v1.3 単語登録と Alt 素通し** — Phases 10-11（shipped 2026-10-01） — [アーカイブ全文](milestones/v1.3-ROADMAP.md)
- 🚧 **v1.4 MRU 学習とローマ字規則の補完** — Phases 12-13（in progress）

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

### 🚧 v1.4 MRU 学習とローマ字規則の補完 (In Progress)

**Milestone Goal:** 候補の学習を頻度から MRU（最後に選んだ語が各段の先頭）へ切り替え、ローマ字→かなの規則表を本家 kiyoka/sekka の非 AZIK 表と揃える。二つの変更は触るファイルがほぼ重ならない独立したものなので、2フェーズに分ける。

- [x] **Phase 12: MRU 学習** - 確定した語が次の変換で各段の先頭になり、単語登録も同じ記録に統合され、既存のユーザー辞書が順位を保ったまま一度だけ移行される (completed 2026-10-03)
- [x] **Phase 13: ローマ字規則の補完** - -ye 拗音・v 行・w 系・-yi 系・t/d 系・`l` 小書きを、本家の非 AZIK 表と他 IME の多数派に合わせて打てるようにする (completed 2026-10-03)

## Phase Details

### Phase 12: MRU 学習

**Goal**: 候補を確定すると回数ではなく「最後に選んだ」で順位が決まり（完全一致の段が常にあいまい一致の段より上、各段の中は最後に選んだ語が先頭）、単語登録も同じ記録で行われ、v1.3 以前のユーザー辞書は各読みの順位を保ったまま一度だけ移行される
**Depends on**: Phase 11（v1.3 の最終フェーズ。v1.4 の最初のフェーズ）
**Requirements**: LEARN-01, LEARN-02, LEARN-03, LEARN-04, LEARN-05, LEARN-06, LEARN-07, LEARN-08, TEST-05
**Success Criteria** (what must be TRUE):

  1. 候補を確定すると、確定した回数に関係なく、その語が同じ読みの次の変換で第1候補になる（赤化を5回選んだあとに石火を1回選ぶと、次の `Sekka` で石火が先頭）。すでに第1候補の語をそのまま確定した場合も「最後に選んだ」として記録され、あとで別の語を選んでも段の中の順が選んだ順のまま保たれる
  2. 学習の有無にかかわらず完全一致の候補は常にあいまい一致の候補より上に並び、各段の中は最後に選んだ語ほど上になる。あいまい一致の段では、読みの違う語どうしも最後に選んだ順に並ぶ
  3. Ctrl-R で登録した語が通常の確定と同じ記録で書かれ、同じ（読み, 単語）を重ねても重複が出ず、次の変換で第1候補になり、あいまい一致でも候補に出て、fcitx5 の再起動後も残る
  4. v1.3 以前のユーザー辞書を持ったまま更新しても各読みの候補の順位が更新前と同じで、移行は1回だけ行われる（何度起動しても結果が変わらず、途中で落ちても次の起動で完了する）。`sekka-dict-tool dump` は辞書を書き換えず、新旧どちらの形式でも3列のタブ区切りで出力する。新形式が v1.3 以前のバイナリで読めない（ダウングレード非対応）ことは README に書かれている
  5. `spec.md` FR-012・`data-model.md`・README の学習の説明が「頻度」から MRU に更新され、MRU 学習の主要な流れ（LEARN-01〜06）が隔離 fcitx5 の E2E とユニットテストで固定されて、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する

**Plans:** 6/6 plans complete

Plans:

- [x] 12-01-PLAN.md — トレーサー: 最後に選んだ語が第1候補（LEARN-01）を DictEntry / UserDict の通し番号 / 並べ替え / E2E まで通し、値の鍵の変更と同じコミットで open の一度きりの移行（LEARN-05 の核）と移行しない dump の入口を入れる（D-195 の順序の不変条件）、既存 E2E を相対比較化
- [x] 12-02-PLAN.md — 単語登録を record_selection に統合し record_registration を削除（LEARN-04 / D-194）、登録のテストを相対比較化
- [x] 12-03-PLAN.md — 第1候補のままの確定の記録（LEARN-03）と読みをまたぐあいまい段の MRU（LEARN-02）、LEARN-01 の context テスト、merge_candidate と candidate.rs の doc とテスト名（D-191 / D-193）
- [x] 12-04-PLAN.md — 12-01 の移行の境界の統合テスト（LEARN-05。実装は変えない）と open の走査時間の記録、dump_lines と dump のテスト（LEARN-06）、旧形式 fixture ビルダーと E2E
- [x] 12-05-PLAN.md — D-204 のマスター辞書互換を実バイナリで記録し、spec.md / data-model.md / README（日英）を MRU に更新、v1.4 への更新の注意を新設（LEARN-07 / LEARN-08）
- [x] 12-06-PLAN.md — 隔離 fcitx5 での UAT（必須にしない。TEST-05 の見え方の確認）

**研究からの引き継ぎ**（`research/SUMMARY.md`。plan-phase が確定する前提で、拘束ではない）:

- A4（重複マージは大きいほうの通し番号）は実質ノーオペ。`merge_candidate` は現行ですでに同段の最大値を採っており、合算は `record_selection` の +1 だけ（A1 で消える）。ロジック変更のプランは立てず、改名・doc・テスト名の更新と、D-147 の段の制限が不変であることの確認に留める
- C ABI（`capi.rs`）と C++（`fcitx5-sekka/src`）は `frequency` を扱わないので無変更の見込み。マスター辞書の `FORMAT_VERSION` と再生成も不要
- 通し番号は `UserDict` が持ち、`open` 時に全エントリの最大値から再構成する（永続カウンタなし、1 始まり、`u64`）。新旧の判別は値の形で行い、移行は `open` 内の1回の `sled::Batch`。`dump` は `migrate: false` で開く。`open` の走査時間は 1k/10k/100k キーで記録専用に計測する
- プラン案: 12-01 機械的改名（意味は変えない）／12-02 カウンタと `record_selection`、`record_registration` の統合・削除／12-03 移行（冪等・混在・壊れた値のテスト）／12-04 候補順位のテストと文書／12-05 E2E の相対比較化と隔離 fcitx5 での UAT
- 旧形式辞書の fixture が無いため、単体テストは旧 JSON を `dict.db.insert` で直接書き、E2E の煙テストには fixture を作る。「8 スレッド × 100 回で 800」のテストは MRU では意味を失うので書き直す

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲート（`cargo test` / `ctest` / `pytest e2e`）が全て緑
- **covered_files の境界**（5 milestone 連続で `override_closeout` になった原因への対策）: Phase 12 の VERIFICATION の `covered_files` に、Phase 13 が触るファイル（`libsekka/src/romaji.rs`、`libsekka/src/candidate.rs`、Phase 13 の E2E 煙テスト）を入れない。Phase 12 は `candidate.rs` の `frequency` 改名と `sort_candidates` を変えるが、その検証は context テストと E2E の挙動で取り、`candidate.rs` は covered_files に載せない
- 文書（README 日英・`spec.md`・`data-model.md`）は Phase 12 だけが書く。Phase 13 は文書を触らない
- `REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` / `STATE.md` は covered_files に入れない。VERIFICATION は `code-review --fix` の後に回す

### Phase 13: ローマ字規則の補完

**Goal**: 本家 kiyoka/sekka の非 AZIK 表にある -ye 拗音・v 行・w 系・-yi 系・t/d 系・`l` 小書きを打てるようになり、本家と他 IME で割れる規則は他3 IME（ddskk・libskk・Mozc）に寄せる。既存の規則の出力は `wi`/`we` 以外変わらない
**Depends on**: Phase 12（順序上の依存のみ。機能上は独立で、`candidate.rs` を Phase 12 の後に触るため後ろに置く）
**Requirements**: ROMA-01, ROMA-02, ROMA-03, ROMA-04, ROMA-05, ROMA-06, TEST-06
**Success Criteria** (what must be TRUE):

  1. -ye 拗音を打てる: `che`/`tye`→ちぇ、`she`/`sye`→しぇ、`je`/`jye`/`zye`→じぇ、`dye`→ぢぇ、`kye`→きぇ、`gye`→ぎぇ、`nye`→にぇ、`hye`→ひぇ、`bye`→びぇ、`pye`→ぴぇ、`mye`→みぇ、`rye`→りぇ
  2. v 行を打てる: `vu`/`va`/`vi`/`ve`/`vo` がひらがなでは「う゛」「う゛ぁ」「う゛ぃ」「う゛ぇ」「う゛ぉ」（「う゛」は2文字）になり、カタカナ候補では 1文字の「ヴ」になる（`Vaiorin` のカタカナ候補が「ヴァイオリン」）
  3. w 系・-yi 系・t/d 系・`l` 小書きを打てる: `whi`/`wi`→うぃ、`whe`/`we`→うぇ、`who`→うぉ（`wi`/`we` は ゐ／ゑ から変わり、ゐ／ゑ は `yi`/`wyi`→ゐ、`wye`→ゑ で打てる）、`kyi`〜`ryi` の13本が -ぃ の拗音（`tyi`→ちぃ、`dyi`→ぢぃ を含む）、`thu`→てゅ、`dhu`→でゅ、`lya`/`lyu`/`lyo`/`lwa`→ゃ／ゅ／ょ／ゎ
  4. `wi`/`we` 以外の既存規則の出力が変わらず（`dyu`→ぢゅ のまま、`c` 行は追加しないので `ca` 等は従来どおり）、同じ綴りの規則が2本あって片方が黙って消えることがない
  5. 追加した規則が `convert()` の単体テストと E2E の煙テスト（`tye` の変換、`Vaiorin` のカタカナ候補）で固定され、3層テストゲートが全通過する

**Plans:** 2/2 plans complete

Plans:

- [x] 13-01-PLAN.md — トレーサー: 規則表のガード（151件のスナップショットと一意性）を現行表で緑にしてから、v 行 → ヴ合成 → 隔離 fcitx5 の `Vaiorin` → Ctrl-K を通し、残りの41規則と `wi`/`we` の変更、規則グループ別の単体テスト、D-212 の分類と語中大文字の3形目のテスト、3層ゲート（ROMA-01〜06・TEST-06）
- [x] 13-02-PLAN.md — E2E 煙テスト（`tye`、小文字の `java` の Ctrl-J / Ctrl-L、`vim` は Symbol のまま）、`fcitx5-sekka` の README（日英）に `wi`/`we` の変更を記載（D-211）、フェーズの境界の確認と3層ゲート（ROMA-01・ROMA-03・TEST-06）

**研究からの引き継ぎ**（`research/SUMMARY.md`。plan-phase が確定する前提で、拘束ではない）:

- 変更は `libsekka/src/romaji.rs` の `rule!` 追加と、`libsekka/src/candidate.rs` の `hiragana_to_katakana` の「う゛」→「ヴ」合成に限る。`try_convert`/`is_strictly_convertible` の本体、逆表 `kana_romaji.rs`、マスター辞書の `FORMAT_VERSION` と再生成には触らない（逆表の非対称の解消は ROMA-F2 として持ち越し）
- `rule_map` は後勝ち（本家は先勝ち）なので、`dyu` は現行の `ぢゅ` のまま。`rule_map` の一意性テストを足す。`yi` を足すと `kyi` が `kゐ` になり、`she` などが `Symbol` から `HiraganaConvertible` へ移るので、現行の規則全件を旧表のスナップショットと比べて出力が変わらないこと（`wi`/`we` を除く）を確かめる
- 逆表が `ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` を持たないため、これらはあいまい一致で拾いにくい（完全一致には影響しない。D-82 と同じ性質）。あいまい一致で当たることを期待するテストは書かない
- プラン案: 13-01 規則の追加と単体テスト（ヴ合成を含む）／13-02 E2E 煙テスト（`tye`、`Vaiorin`、小文字 ASCII 語の挙動を 1 件固定）

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲートが全て緑
- **covered_files の境界**: Phase 13 の VERIFICATION の `covered_files` は `libsekka/src/romaji.rs`・`libsekka/src/candidate.rs`・Phase 13 の E2E 煙テスト（新規ファイル）に限る。Phase 12 の成果物（`user_dict.rs`・`dictionary/mod.rs`・`context.rs`・`sekka-dict-tool.rs`・README・`spec.md`・`data-model.md`・MRU の E2E・`e2e/conftest.py`）を Phase 13 は変更しない。E2E 煙テストは新規ファイルに置き、`conftest.py` を触らない
- Phase 12 の covered_files に Phase 13 が触るファイルを入れず、Phase 13 も Phase 12 の covered_files のファイルを触らないことで、どちらの VERIFICATION も後続フェーズで stale にならない

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6-7 | v1.1 | 9/9 | Complete | 2026-09-27 |
| 8-9 | v1.2 | 7/7 | Complete | 2026-09-27 |
| 10-11 | v1.3 | 11/11 | Complete | 2026-10-01 |
| 12. MRU 学習 | v1.4 | 6/6 | Complete    | 2026-10-03 |
| 13. ローマ字規則の補完 | v1.4 | 2/2 | Complete    | 2026-10-03 |
