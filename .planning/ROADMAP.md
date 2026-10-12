# Roadmap: fcitx5-sekka

## Milestones

- ✅ **v1.0 実機検証と本家Sekka準拠化** — Phases 1-5（全11フェーズ、shipped 2026-09-26） — [アーカイブ全文](milestones/v1.0-ROADMAP.md)
- ✅ **v1.1 辞書パスの StandardPaths 探索化** — Phases 6-7（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.1-ROADMAP.md)
- ✅ **v1.2 確定挙動と候補順位の不具合修正** — Phases 8-9（shipped 2026-09-27） — [アーカイブ全文](milestones/v1.2-ROADMAP.md)
- ✅ **v1.3 単語登録と Alt 素通し** — Phases 10-11（shipped 2026-10-01） — [アーカイブ全文](milestones/v1.3-ROADMAP.md)
- ✅ **v1.4 MRU 学習とローマ字規則の補完** — Phases 12-13（shipped 2026-10-03） — [アーカイブ全文](milestones/v1.4-ROADMAP.md)
- 🚧 **v1.5 スラッシュ区切りとリアルタイムガイド** — Phases 14-16（in progress）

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

### 🚧 v1.5 スラッシュ区切りとリアルタイムガイド (In Progress)

**Milestone Goal:** 英字と日本語を `/` で区切って1文節ずつ変換でき、変換を使っている間は打っているローマ字の第1候補が見える。あわせて v1.4 監査が持ち越したローマ字の負債（13-REVIEW IN-01〜03）を閉じる。三つの変更は触るファイルの重なり方が違う。ローマ字の負債は `romaji.rs`・`kana_romaji.rs`・`conversion.rs` に閉じ、`/` 区切りは `context.rs`・`capi.rs` の状態機械を、リアルタイムガイドは同じ二つに加えて C++ の auxUp 表示（`sekka.cpp`・`sekka.h`）を変える。そこで3フェーズに分け、順序は VERIFICATION の covered_files が後続フェーズで stale にならないように決める。

- [x] **Phase 14: ローマ字の負債整理** - 逆表の ゐ→wi／ゑ→we を意図どおりとして閉じて到達をテストで固定し、`conversion.rs` のテストを本番の `romaji_to_kana` に載せ替え、`xyi`／`lyi`／`vyi` の出力を固定する (completed 2026-10-11)
- [x] **Phase 15: スラッシュ区切り** - `/` で左を変換せず確定して `/` を保留し、次が Ctrl-J なら `/` を捨てて後ろだけを変換、それ以外なら `/` を文字として確定する（`Linux/nihongo` Ctrl-J → 「Linux日本語」、14打） (completed 2026-10-11)
- [x] **Phase 16: リアルタイムガイド** - 最後の Ctrl-J から30秒の間、ローマ字バッファがあれば入力パネルの auxUp に第1候補を `[日本語]` の形で出す（Ctrl-G・フォーカス喪失・30秒で止まる） (completed 2026-10-12)

**フェーズの順序（理由）:**

- **Phase 14 を最初に置く**: ROMA-08 は `conversion.rs` のテストから本番の `romaji_to_kana` を呼べるようにする要件で、その本番関数は `context.rs` の private メソッド（`SekkaContext::romaji_to_kana`）なので、`context.rs` への最小の変更（可視性を上げるか、`romaji.rs` の関数へ移して `context.rs` から呼ぶ）が避けられない見込み。ROMA を最後に回すと、この1行が Phase 15・16 の後に `context.rs` を変えることになり、最も論理の厚い Phase 16 が `context.rs` を covered_files に入れられなくなる（入れれば Phase 16 の VERIFICATION が stale になる）。先頭に置けば、後続の機能フェーズが `context.rs` の変更を終えるまで手が入らない。ROMA は他の二つと機能上も独立で小さい
- **Phase 15 → Phase 16**: GUIDE-04 は「`/` の保留中は `/` の後ろのローマ字だけについてガイドを出す」ので、Phase 15 の保留状態を前提にする。`context.rs`・`capi.rs` を変えるフェーズが2つ続くので、書く順序も固定される

**共有ファイルと covered_files の境界（v1.5 全体）**

v1.0〜v1.3 は毎回 covered_files の stale で `override_closeout` になり、v1.4 は境界を ROADMAP の段階で決めて `verified_closeout` に届いた（原因は常に「後続フェーズが先行フェーズの covered_files のファイルを変える」こと）。v1.5 は次の4ファイルを複数フェーズが変えるので、ここで境界を決める。

| ファイル | Phase 14 | Phase 15 | Phase 16 |
|----------|----------|----------|----------|
| `libsekka/src/context.rs` | 変更（ROMA-08 の最小変更）。**入れない** | 変更（`/` の保留状態）。**入れない** | 変更（ガイドの時刻・第1候補）。**入れる** |
| `libsekka/src/capi.rs` | 変更しない | 変更（`dispatch_input` の `/` 分岐）。**入れない** | 変更（ガイドの取得関数、Ctrl-G・リセットでの停止）。**入れる** |
| `fcitx5-sekka/src/sekka.cpp` / `sekka.h` | 変更しない | 変更しない見込み（保留した `/` は既存の preedit・commit 経路に乗る）。変える場合も**入れない** | 変更（auxUp の表示と C ABI の前方宣言。`sekka.h` は手書きなので C ABI を足すと手で直す）。**入れる** |
| `romaji.rs` / `kana_romaji.rs` / `conversion.rs` | 変更。**入れる** | 変更しない | 変更しない |

- **方針は「共有ファイルは最後に触るフェーズだけが covered_files に入れる」**: `context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h` は Phase 16 が最後に触るので、Phase 16 だけが入れる。Phase 14・15 は触っても入れず、その検証は挙動（単体テスト・E2E の実行結果）で取り、VERIFICATION 本文に「入れていない理由」を書く（v1.4 の Phase 12 が `candidate.rs` を変えて入れなかった前例）
- **各フェーズの固有ファイルは新規ファイルに置く**: Phase 15 の E2E は新規 `e2e/test_slash_separator.py`、Phase 16 は新規 `e2e/test_realtime_guide.py`。どちらも `e2e/conftest.py` を触らない。`context` と `capi` の C ABI（`sekka_context_process_key_event` など）は `pub` なので、libsekka 側のテストも公開 API だけで書けるものは `libsekka/tests/` の新規ファイル（例: `slash_separator.rs`）に置けば、Phase 15 の covered_files に「Phase 15 だけが変えるファイル」を載せられる。これは推奨で、既存の慣行（`context.rs`・`capi.rs` の `#[cfg(test)]`）に置くかは plan-phase が決める
- **受け入れる代償**: Phase 15 の `/` 区切りの挙動は、`context.rs`・`capi.rs` の指紋では守られない。Phase 16 の VERIFICATION が現行ツリーの `context.rs`・`capi.rs` を covered_files に含み、3層テストゲートで Phase 15 の単体テストと E2E を再実行するので、判定は Phase 16 の検証が引き継ぐ
- **境界を破った場合**: 後続フェーズが入れてあるファイルを変えて stale になったら、原因がその変更だけであることを旧版での再計算で確かめたうえで、ユーザー承認で restamp する（v1.4 の `d282613` の前例）。再検証を伴わない restamp はしない
- 共通: `REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` / `STATE.md` とフェーズ自身の `NN-VALIDATION.md` は covered_files に入れない。VERIFICATION は `code-review --fix` の後に回す

## Phase Details

### Phase 14: ローマ字の負債整理

**Goal**: v1.4 監査が持ち越したローマ字の負債（13-REVIEW IN-01〜03）が閉じる。逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we は意図どおりと決定されて到達がテストで固定され、`conversion.rs` のテストは本番の `romaji_to_kana` を使い、`xyi`／`lyi`／`vyi` の出力は決めた形で固定される
**Depends on**: Phase 13（v1.4 の最終フェーズ。v1.5 の最初のフェーズ。機能上は独立で、`context.rs` への最小変更を feature フェーズの前に済ませるために先頭に置く）
**Requirements**: ROMA-07, ROMA-08, ROMA-09
**Success Criteria** (what must be TRUE):

  1. 逆表の ゐ→wi／ゑ→we が「意図どおり（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿）」として決定に記録され、その到達が固定されている: `yuwe` と打つとあいまい一致の候補に読みが「ゆゑ」の語が出る（ROMA-07）
  2. `conversion.rs` のテストに写しの `kana_of` が無く、okurigana 分割のテストは本番の `romaji_to_kana` の出力を検証している（ROMA-08）
  3. `xyi`／`lyi`／`vyi` と打ったときの出力が、discuss-phase で決めた形（現在の「字＋ゐ」を固定するか、直して別の出力にするか）で単体テストにより固定されている（ROMA-09）
  4. v1.4 で固めた規則表のスナップショットと一意性のガード（D-209／D-210）が緑のままで、ROMA-09 で直す `xyi`／`lyi`／`vyi` を除いて既存の入力の出力が変わらず、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する

**Plans:** 1/1 plans complete

Plans:

- [x] 14-01-PLAN.md — トレーサー: D-215 のガードを現行表で緑にしてから、`Vyi` → Ctrl-J → Ctrl-J のカタカナ候補「ヴィ」を `context.rs` → 自由関数 `romaji_to_kana`（D-216）→ 規則 `vyi`（D-213）→ 新規統合テスト `libsekka/tests/romaji_debt.rs` まで通し、`xyi`/`lyi` と ROMA-09 の単体テスト・D-214 の現状固定・実装後の表での D-215 差分走査・`conversion.rs` の `kana_of` 削除（ROMA-08）、逆表 ゐ/ゑ の決定の記録と `yuwe` のあいまい到達の統合テスト（D-217/D-218、ROMA-07）、3層ゲートと PROJECT.md

**discuss-phase で決める点**:

- ROMA-09: `xyi`／`lyi`／`vyi` の「字＋ゐ」（`yi` が ゐ になる副作用）を固定するか、直すか。直す場合は規則表か `yi` の適用条件を変えることになり、v1.4 の規則スナップショット（D-209）を更新する範囲が増える
- ROMA-08: 本番の `romaji_to_kana` を `conversion.rs` のテストから見える形にする方法（`SekkaContext` のメソッドの可視性を上げる／`romaji.rs` の自由関数へ移して `context.rs` から呼ぶ）。後者は `self` を使わない関数なので素直だが、`context.rs` の呼び出し4箇所が変わる
- ROMA-07: 到達テストの置き場所。`libsekka/tests/` の新規統合テスト（`context` と辞書は公開 API）か、`kana_romaji.rs` のテスト。`context.rs` の `#[cfg(test)]` には置かない（下記の境界のため）

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲートが全て緑
- **covered_files の境界**: Phase 14 の VERIFICATION の `covered_files` は `libsekka/src/romaji.rs`・`libsekka/src/kana_romaji.rs`・`libsekka/src/conversion.rs` と、Phase 14 が新規に作るテストファイル（置くなら）に限る。ROMA-08 で変える `context.rs` は Phase 15・16 が後で変えるので入れず、ROMA-08 の検証は `conversion.rs` のテストの挙動で取る
- **Phase 15・16 は上記のファイルを変更しない**: ガイドの第1候補の計算は `context.rs`（候補生成の既存の場所）側に置き、`conversion.rs`・`romaji.rs`・`kana_romaji.rs` に手を入れない
- 逆表の向きは変えない（ROMA-07 は「意図どおり」で閉じる）。`kana_romaji.rs` の非対称の残り（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い、3文字キー `う゛ぁ` 等が到達不能）はマスター辞書の再生成と同時の ROMA-F2 として持ち越し、マスター辞書の `FORMAT_VERSION` と再生成には触らない
- 決定（ゐ/ゑ の逆表が意図どおり）は PROJECT.md の Key Decisions と `kana_romaji.rs` のコメントに残す。文書（README 日英・`spec.md`）は触らない

### Phase 15: スラッシュ区切り

**Goal**: 英字と日本語を `/` で区切って1文節ずつ変換できる。ローマ字バッファがあるときの `/` は左を変換せずに確定して `/` を preedit に保留し、次が Ctrl-J なら `/` を捨てて後ろだけを変換し、それ以外のキーなら `/` を文字として確定する。バッファが空の `/` は従来どおり。打鍵数はどの場面でも本家と同じ
**Depends on**: Phase 14（順序上の依存のみ。`context.rs` の ROMA-08 の変更を先に済ませる。機能上は独立）
**Requirements**: SLASH-01, SLASH-02, SLASH-03, SLASH-04, SLASH-05, TEST-07
**Success Criteria** (what must be TRUE):

  1. `Linux` `/` `nihongo` Ctrl-J と打つと「Linux日本語」になる（14打、本家と同じ）。`/` を押した時点で「Linux」は変換されずにそのまま確定して出て、preedit には `/` と後ろのローマ字（`/nihongo`）が出ている（SLASH-01）
  2. 保留した `/` の後を Ctrl-J 以外のキー（空白・Enter・記号・Esc 等）で確定すると、`/` が文字として出る: `and/or` 空白 → 「and/or 」、`usr/bin` → 「usr/bin」。`and/or/Z/c/` は11打で打てる（SLASH-02）
  3. `/` を保留していて後ろにまだ何も打っていないときの `/` は、保留していた `/` を文字として確定し、新しく押した `/` を保留する（`Z` `//` `nihongo` Ctrl-J → 「Z/日本語」、`https:` `//` → 「https://」）。ローマ字バッファが空のときの `/` は従来どおりそのまま出る（行頭の `/`、`nihongo` Ctrl-J `/` → 「日本語/」）（SLASH-03・SLASH-04）
  4. `/` の保留中、または保留から変換した後に BackSpace・Ctrl-R（単語登録の読みに `/` を含めない）・フォーカス喪失を押しても、`/` が二重に出たり黙って消えたりしない。各キーの扱いは discuss-phase で決まり、その通りにテストで固定されている（SLASH-05）
  5. スラッシュ区切り（SLASH-01〜05）が libsekka の単体テストと隔離 fcitx5 の E2E で固定され、3層テストゲートが全通過する（TEST-07）

**Plans:** 2/2 plans complete

Plans:

- [x] 15-01-PLAN.md — Wave 1。トレーサー: `Linux` `/` `Nihongo` Ctrl-J → 「Linux日本語」を `capi.rs` の D-220 の分岐 → `context.rs` の `commit_and_hold_slash` と `convert_and_stage` の D-221a・D-221 → 新規統合テスト `libsekka/tests/slash_separator.rs` → 隔離 fcitx5 の E2E `e2e/test_slash_separator.py` まで通し、`raw_romaji` に `/` を戻す D-222 を赤→緑で入れ、D-224 の9行と D-220〜D-227 の各場面を統合テスト18本で固定（変異で空振りしないことを確認）
- [x] 15-02-PLAN.md — Wave 2（15-01 の後）。ソースを変えずに、D-224 の2〜9行・D-221a・SLASH-02・SLASH-04・再選択中の `/` の E2E 9本と、SLASH-05（D-222・D-161・D-222a・D-225・D-226・D-227）の E2E 8本を `e2e/test_slash_separator.py` に足し、3層ゲートを全て緑にして VERIFICATION への申し送り（`Nihongo` 表記、covered_files）を書く

**discuss-phase で決める点**（打鍵列の表で詰める。打鍵数が本家と変わらないことを先に示す）:

- SLASH-03: 遷移は「2つ目の `/` は保留していた `/` を文字として確定し、自分が新しい保留になる」で確定済み（2026-10-03、`Z//nihongo` C-j → 「Z/日本語」と `https://` → 「https://」が両方成り立つ）。discuss では、この規則でバッファが空でも保留が連鎖する点と SLASH-04（空のときはそのまま出す）の境目を打鍵列の表で確かめる
- SLASH-05: 保留中の BackSpace（`/` だけを消すのか、保留ごと戻るのか）、保留中・保留から変換した後の Ctrl-R、フォーカス喪失（D-180 と同じく何も出さないのか、保留した `/` は文字として出すのか）
- D-158（印字できるキーは確定文字列に連結して転送しない）に `/` だけ例外を作る。`/` の分岐を D-12 の単一 flush 点とどう並べるか、`is_romaji_char` に入れず新しい分岐にするか

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲートが全て緑
- **covered_files の境界**: Phase 15 の VERIFICATION の `covered_files` は、Phase 15 だけが変える新規ファイル（`e2e/test_slash_separator.py`、置くなら `libsekka/tests/` の新規テスト）と PLAN/SUMMARY に限る。`libsekka/src/context.rs`・`libsekka/src/capi.rs` は Phase 16 が後で変えるので入れず、検証は単体テスト・E2E の挙動で取り、VERIFICATION 本文に入れていない理由を書く。`fcitx5-sekka/src/sekka.cpp`・`sekka.h` は変更しない見込みで、変える場合も入れない
- Phase 14 の covered_files（`romaji.rs`・`kana_romaji.rs`・`conversion.rs` と Phase 14 の新規テスト）を変更しない。`e2e/conftest.py` を触らず、E2E は新規ファイルに置く
- 設定項目・トグルは足さない（モードレス優先）。文書（README 日英）に `/` の挙動を書く場合は、最後に触る Phase 16 が1回だけ書く（要件に DOC は無く、書かなくてよい）

### Phase 16: リアルタイムガイド

**Goal**: 最後の Ctrl-J から30秒の間、ローマ字バッファがあれば入力パネルの auxUp に第1候補が `[日本語]` の形で出る。Ctrl-G・フォーカス喪失・30秒で止まり、Ctrl-J で30秒に戻る。設定トグルは作らない
**Depends on**: Phase 15（GUIDE-04 の「`/` の保留中は `/` の後ろのローマ字だけについて出す」が Phase 15 の保留状態を前提にする。`context.rs`・`capi.rs` を変える順序も固定される）
**Requirements**: GUIDE-01, GUIDE-02, GUIDE-03, GUIDE-04, GUIDE-05, TEST-08
**Success Criteria** (what must be TRUE):

  1. Ctrl-J で変換してから30秒の間にローマ字を打つと、入力パネルの auxUp に第1候補が `[日本語]` の形で出て、打つたびに更新される（`Nihongo` → [日本語]、`nihongo` → [にほんご]）（GUIDE-01）
  2. 起動後まだ一度も Ctrl-J を押していないとき、および最後の Ctrl-J から30秒たった後はガイドが出ず、Ctrl-J を押すたびに30秒に戻る。Ctrl-G またはフォーカス喪失でガイドが消え、次に Ctrl-J を押すまで出ない（Ctrl-G の既存の挙動は変わらない）（GUIDE-02・GUIDE-03）
  3. 第1候補の表示中・選び直し中はガイドが出ない。単語登録中は登録のプロンプトが優先される。`/` の保留中は `/` の後ろのローマ字だけについて出る（GUIDE-04）
  4. ガイドの計算を足しても、フル辞書での Ctrl-J の E2E 遅延が予算（中央値・最大値とも 100ms 未満、SC-001）に収まり、打鍵ごとの応答の遅れが計測で記録されている（GUIDE-05）
  5. リアルタイムガイド（GUIDE-01〜04）が libsekka・ctest・隔離 fcitx5 の E2E（auxUp の内容と30秒の打ち切りを含む）で固定され、実デスクトップでの見え方を目視 UAT で確認し、3層テストゲートが全通過する（TEST-08）

**Plans:** 4/4 plans complete

Plans:

- [x] 16-01-PLAN.md — Wave 1。トレーサー: Ctrl-J の後に `Nihongo` と打つと auxUp に `[日本語]` を、`context.rs`（期限 `guide_deadline`・`guide_text_at`・Ctrl-J と同じ `build_candidate_list_for`）→ `capi.rs`（`sekka_context_get_guide` とトリガーの `extend_guide`）→ `sekka.h` → `sekka.cpp`（`updatePreedit` の auxUp）→ 新規 `e2e/test_realtime_guide.py` まで通し、出さない条件（第1候補の表示中・選び直し中・単語登録中・保留の `/`）・30秒の境目（注入時計）・14種の等価性を単体テストと E2E で固定
- [x] 16-02-PLAN.md — Wave 2。止める: Ctrl-G（全状態、既存の挙動は不変）とリセット（フォーカス喪失・IM 切替）で窓を閉じ、Esc・`q` では閉じない。`sekka_context_guide_remaining_ms`、新規 `libsekka/tests/realtime_guide.rs`（D-230 の5行・D-231 の各行）、新規 ctest `guide_test.cpp`、E2E 7本
- [x] 16-03-PLAN.md — Wave 3。30秒の時点で打鍵なしに消す C++ の1回きりのタイマー（`syncGuideTimer`）を実時間31秒の E2E 1本の赤→緑で入れ、README（日英）に `/` 区切りとガイドを1回だけ書き、GUIDE-05 の計測（ガイド無し／有りの対）とフェーズの3層ゲート
- [x] 16-04-PLAN.md — Wave 4（checkpoint）。実 Hyprland に繋いだ隔離 fcitx5 の gedit で確認表 M1〜M8 を目視で確かめ、先頭に `status:` を持つ `16-UAT.md` に記録して、VERIFICATION への申し送りを書く

**discuss-phase で決める点**:

- 30秒の打ち切りのテスト方法: 単体テストは時計の差し替え口が要る。E2E は実時間で30秒を超えて待つか、テスト用の差し替え口を足すか。どちらでも利用者向けの設定項目・トグルは増やさない（Out of Scope）
- 30秒を過ぎたとき、打鍵が無いまま auxUp が残るか（IME にはタイマーが無く、次の打鍵で消える）、タイマーで消すか。GUIDE-02 の「30秒たった後は出ない」をどの時点で満たすか
- 括弧 `[ ]` を libsekka 側で付けるか C++ 側で付けるか、`CapabilityFlag::Preedit` の有無による auxUp の組み方（単語登録の `updateRegistrationPanel` の分岐と同じ形にそろえる）、第1候補の計算を `limit 1` 相当に絞る必要の有無（v1.0 の実測で Ctrl-J の E2E 遅延は中央値 0.64〜1.70ms、予算 100ms に対し余裕は大きい）

**Cross-cutting constraints:**

- D-165 相当: プランの終わりに3層ゲートが全て緑（ctest に C++ のガイド表示のテストを含む）
- **covered_files の境界**: Phase 16 は v1.5 で共有ファイルを最後に触るフェーズなので、`libsekka/src/context.rs`・`libsekka/src/capi.rs`・`fcitx5-sekka/src/sekka.cpp`・`fcitx5-sekka/src/sekka.h` を covered_files に**入れる**。あわせて `fcitx5-sekka/test/` の追加分・新規 `e2e/test_realtime_guide.py`・目視 UAT の記録を入れる。既存の遅延テスト（`e2e/test_full_dict_latency.py`）を触るならそれも入れる。VERIFICATION は Phase 15 の単体テストと E2E が緑のままであること（`/` 区切りの退行が無いこと）を本文で確かめる
- Phase 14 の covered_files（`romaji.rs`・`kana_romaji.rs`・`conversion.rs` と Phase 14 の新規テスト）を変更しない。`e2e/conftest.py` を触らない（auxUp を読むヘルパーは新規テストファイル内に置く。auxUp は `UpdateClientSideUI` の body[2] で読める、`test_word_registration.py` の前例）
- 目視 UAT は v1.2〜v1.4 と同じ手順（隔離 fcitx5 を実 Hyprland にだけ繋ぎ、実デスクトップの fcitx5 設定を書き換えない）。UAT の記録ファイルは先頭に `status:` を持つ形式で書く（v1.2 の `09-D156-UAT.md`・v1.3 の `10-D170-UAT.md` / `11-D189-UAT.md`・v1.4 の `12-UAT.md` が `status:` 無しで audit-open に `unknown` と読まれた）
- 設定トグルは作らない（Out of Scope）。README（日英）への追記が必要と判断した場合は Phase 16 だけが1回書く（要件に DOC は無い）

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|-----------------|--------|-----------|
| 1-5（全11フェーズ） | v1.0 | 52/52 | Complete | 2026-09-26 |
| 6-7 | v1.1 | 9/9 | Complete | 2026-09-27 |
| 8-9 | v1.2 | 7/7 | Complete | 2026-09-27 |
| 10-11 | v1.3 | 11/11 | Complete | 2026-10-01 |
| 12-13 | v1.4 | 8/8 | Complete | 2026-10-03 |
| 14. ローマ字の負債整理 | v1.5 | 1/1 | Complete    | 2026-10-11 |
| 15. スラッシュ区切り | v1.5 | 2/2 | Complete    | 2026-10-11 |
| 16. リアルタイムガイド | v1.5 | 4/4 | Complete    | 2026-10-12 |
