# Project Research Summary（v1.4 MRU 学習とローマ字規則の補完）

**Project:** fcitx5-sekka
**Domain:** 日本語 IME（Rust libsekka + C++ fcitx5 アドオン）の学習方式とローマ字規則
**Researched:** 2026-10-02
**Confidence:** HIGH（`open` の走査時間のみ未計測で LOW）

## Executive Summary

v1.4 は二つの独立した変更である。(1) ユーザー辞書の学習を選択頻度から MRU（最後に選んだ語が先頭）へ替える。(2) ローマ字規則に本家 `0f73ee9` の非 AZIK 表との差分 32 本を足す。両者のファイルはほぼ重ならない（MRU は `dictionary/`・`candidate.rs`・`context.rs`・`sekka-dict-tool`・E2E、ローマ字は `romaji.rs`）。C ABI と C++ は `frequency` を一切扱わず**無変更**。新規 crate は不要で `Cargo.toml` も無変更。マスター辞書の `FORMAT_VERSION` 変更も再生成も不要（`kana_romaji.rs` の逆表に触らない）。

推奨方針:

- `UserDict` に `AtomicU64` を持たせ、`open` 時に全エントリの最大値から再構成する（永続カウンタは作らない）。
- 確定と登録は `record_selection` 1 本に統合する。
- 順位比較は `sort_candidates` の 1 行置換で済む。段（D-144）と同段マージ（D-147）は動かさない。
- 既存辞書は `open` 内の 1 回の `sled::Batch`（原子的）で移行する。新旧は値の形で判別する（外部マーカーなし、冪等）。
- ローマ字は `rule!` の追加のみ。`try_convert`/`is_strictly_convertible` の本体には触らない。

主要リスク:

- ダウングレードで学習が静かに死ぬ（NixOS のロールバックで旧バイナリが新形式を読めない）。
- `frequency` の名前・型のまま意味だけ替わり、doc・テスト・spec に「頻度」が残る。
- 本家と他 IME で割れる規則（`tyi`/`dyi`/`thu`/`dhu`、`wi`/`we`）を未決のまま写す。
- v 行を「う゛」にすると、カタカナ候補が「ウ゛ァ」になる。

## 研究間の食い違いと推奨

**(a) 移行後の値フォーマット。**

| 研究 | 主張 |
|---|---|
| STACK | `seq` を書き、`frequency` は書かない。ダウングレード非対応 |
| PITFALLS | `seq` を足し、`frequency` を残す。旧バイナリが読める |
| ARCH | `last_selected` を常に書く。旧形式は `frequency` だけで自己識別 |

3 者とも判別は「エントリ内のフィールド有無」で一致し、違いは旧 `frequency` を残すかだけ。推奨（要ユーザー確認）: NixOS のロールバックが日常的なら、`frequency` を移行時の値のまま素通しで残す案を第一候補にする（以後インクリメントする二重管理はしない）。片道移行でよければ STACK/ARCH 案で足りる。MRU フェーズの discuss で最初に決める。

**(b) カウンタ。** FEATURES は `generate_id` を挙げたが、STACK がソース確認付きで不採用にした。理由は、不連続で再起動ごとに約 +200 万飛ぶこと、初回が 0 で「未学習 = 0」の番兵と衝突すること、エントリとは別の真実の源になること。→ `AtomicU64` を `open` 時の最大値から再構成する。1 始まり（0 は未学習）、`u64`。

**(c) `fetch_add` の位置。** STACK はクロージャの内側、ARCH/PITFALLS は外側で 1 回。→ 外側で 1 回、クロージャ内は `max(旧, seq)` にする。内側の利点は同一キーの順序保証だけで、別キー間の逆転は内外とも起きる。外側ならクロージャを副作用なしとする既存規約と WR-01 の規律を保てる。fcitx5 は単一スレッドで sled はプロセス排他ロックなので、競合は理論上の話。

**(d) その他。**

| 論点 | 決定 |
|---|---|
| フィールド名（`recency`/`seq`/`last_selected`） | `last_selected` に統一。機械的改名は独立コミット。JSON キーを旧 `frequency` と衝突させない |
| `record_registration` | トレイトから削除する（STACK/ARCH）。別名を残す PITFALLS 案は採らない（A3 の目的は経路 1 本） |
| `dump` が移行するか | `open_with(migrate: false)`（ARCH）。根拠は既存の `dump_walks_every_entry_without_writing` と T-04-03-02。旧形式の `dump` は 3 列目が 0。`--help` に 1 行書く |
| 移行時の頻度 0 | 1 以上を割り当てる（PITFALLS）。オーバーレイにある以上は学習済みと見なす |
| 移行時の整列キー | 同じ読み・同じ頻度では保存位置の降順を守る。他は任意 |

**A4 は実質ノーオペ。PROJECT.md の「合算をやめる」は不正確。** `merge_candidate`（`context.rs:116-145`）は現行ですでに同段の最大値を採っており、合算は無い。合算（`+= 1`）は `record_selection` だけで、これは A1 で消える。ロジック変更のプランは立てない。やるのは改名・doc・テスト名の更新と、D-147 の 3 分岐と `learn_pair` が不変であることの確認だけ。

## Key Findings

### Recommended Stack

新規依存は 0。

- **sled 0.34.7**: 固定版のソースで `apply_batch`（復旧時 all-or-nothing）、`fetch_and_update`、`flush` を確認した。1.0.0-alpha はオンディスク互換が無いので不採用。
- **serde_json**: 私有の `StoredEntry`（旧 `Option<u32>` と新 `Option<u64>`）で新旧の混在を受ける。`serde(alias)` で意味の違う値を流用するのは禁止。
- **不採用**: `generate_id`、専用 key や別 tree、version key、時刻採番、bincode、移行用サブコマンド。

### Expected Features

**必須（table stakes）:**

- 確定のたびに通し番号を振る。第 1 候補の確定も毎回記録する。
- 各段の中は通し番号の降順で並べる。
- 単語登録を確定と統合する。REG-06/07/08/09 を維持し、登録時の明示 `save()` は残す。
- 一度きりの冪等な移行。
- `dump` の 3 列契約を維持する。
- ローマ字: -ye 拗音 15 本、v 行 5 本、`whi/whe/who`、`lya/lyu/lyo/lwa`、`yi`、`dyi/thu/dhu/tyi`。
- v 行のカタカナを「ヴ」にする（範囲外なので要確認）。

**差別化（should）:**

- あいまい段で読みをまたいで MRU を効かせる。
- 移行で読みをまたぐ順位も保つ。
- `rye`、`-yi` 系、`wyi/wye`。

**持ち越し（defer）:** RANK-F1、混合スコア、LRU 上限、学習のトグル、`wha/whu`、`ye`、逆表の 3 文字キー修正、`c` 行、AZIK キー、`ゔ`（U+3094）。

### Architecture Approach

- 通し番号は辞書の性質なので、`SekkaContext` ではなく `UserDict` が持つ。
- 移行は全体の順位が要るので、キーごとの lazy ではなく `open` 内で eager に行う。
- 学習の出口は `flush_last_commit` と `finish_registration` の 2 か所のまま。

### Critical Pitfalls

1. **移行を外部マーカーに頼らない。** 値の形で判別し、1 Batch で、`Self` を返す前に実行し、`insert` のみ使う。壊れた値は触らない。旧エントリが 0 件なら何も書かない。
2. **改名しないと意味の変化に気づけない。** FR-012（MUST）の「頻度」の文言も直す。
3. **カウンタ設計。** 1 始まり、クロージャの外で発番、`as u32` 禁止、`saturating_add`、永続カウンタを持たない。
4. **同頻度は保存位置の降順で採番する。** 逆にすると旧 `lookup` と並びが逆転する。テストでは、移行前に実際に呼んだ `lookup` の並びと比べる。
5. **テストの棚卸し。** 「8 スレッド × 100 回で 800」は、別語 × 8 スレッドで「ちょうど 8 件で `seq` が一意」へ替える（実測 204/800 の lost update が実在した）。E2E の「幹事/3」「石火/2」は MRU でも偶然通るので、相対比較の assert に書き直す。
6. **ローマ字は入力→出力の 1 表を共有する。** `rule_map` の一意性テストを足す。`rule_map` は後勝ちで本家は先勝ちなので、`dyu` は現行の `ぢゅ` のままにする。
7. **規則の追加で既存の入力が変わる。** `yi` を足すと `kyi` が `kゐ` になる。`she` などは `Symbol` から `HiraganaConvertible` へ移る。現行 151 規則の出力が変わらないことを、旧表のスナップショットとの全件比較で確かめる。
8. **covered_files の stale**（過去 5 milestone 連続）。後続フェーズが触るファイルを先行フェーズの covered_files に入れない。

## Implications for Roadmap

前の milestone は Phase 11 まで進んだので、v1.4 は **Phase 12 から**。

### Phase 12: MRU 学習

- **Rationale:** 不可逆な移行と挙動の変更を含み、実機で長く試したいので先に置く。
- **Delivers:** 通し番号の学習、確定と登録の統合、一度きりの移行、`dump` の無移行化、E2E と文書。
- **Addresses:** A1〜A5（A4 は改名と doc だけ）。
- **Avoids:** Pitfall 1〜5。
- **プラン案:**
  - 12-01: 機械的改名（意味は変えない）。
  - 12-02: カウンタと `record_selection`、`record_registration` の削除、テストの書き換え。
  - 12-03: 移行（`open`/`apply_batch`/`open_with`、冪等・混在・壊れた値のテスト、`open` 時間の記録専用計測）。
  - 12-04: 候補順位のテストと文書（赤化×5→石火×1、あいまい段の読み横断、先頭の再選択、再登録）。
  - 12-05: E2E の相対比較化とゾンビ assert の書き直し、隔離 fcitx5 での UAT。

### Phase 13: ローマ字規則の補完

- **Rationale:** 小さく独立しており、単体テストが主体。
- **Delivers:** 規則 32 本（`rye` を含めれば 33 本）、ヴ合成（採用する場合）、E2E 煙テスト。
- **Avoids:** Pitfall 6・7。`kana_romaji.rs` と `FORMAT_VERSION` には触らない。
- **プラン案:**
  - 13-01: 規則の追加と単体テスト。
  - 13-02: E2E 煙テスト（`tye`、`Vaiorin` の Ctrl-K、小文字 ASCII 語の挙動を 1 件固定）。

### Phase Ordering Rationale

- **covered_files を両フェーズで交差させない。** `candidate.rs` だけが交差しうる（MRU の改名・`sort_candidates` と、ヴ合成の `hiragana_to_katakana`）。ヴ合成を採るなら、(i) ヴ合成を MRU の前に入れるか、(ii) Phase 13 に置いて Phase 12 の covered_files から `candidate.rs` を外す。(ii) を推奨。
- README・data-model・spec・REQUIREMENTS/ROADMAP/PROJECT は、Phase 12 の文書プランだけに含める。
- **プロセスの注意:**
  - 要件はフェーズ単位に閉じて切る。
  - `phase.complete` の前後で REQUIREMENTS.md の diff が正しいか判定する。
  - executor に `completed_phases` の誤加算がないか確認させる。
  - 検証は `code-review --fix` の後に回す。

### Research Flags

- 両フェーズとも `--research-phase` は不要。外部調査ではなく、設計判断を確定する段階である。
- Phase 12 の discuss では、打鍵列の表を先に示す。
- `open` の走査時間は、1k/10k/100k キーで記録専用に計測する。
- Phase 13 の discuss では、規則の出力表を確定する。

## ユーザー判断が要る未決事項

| # | 論点 | 推奨 |
|---|---|---|
| 1 | `tyi`/`dyi`/`thu`/`dhu` の出力。(a) 本家: ち/でぃ/てぅ/でぅ、(b) ddskk・libskk・Mozc: ちぃ/ぢぃ/てゅ/でゅ | **(b)**。本家だけが外れ値で、`-yi` 系とも一貫する |
| 2 | `wi`/`we`（現行は ゐ/ゑ）を うぃ/うぇ に変えるか。todo の外にある既存挙動の変更 | **変える**。4 表すべてが うぃ/うぇ。ゐ/ゑ は `yi`/`wyi`/`wye` へ移す |
| 3 | `rye`→りぇ を足すか | **足す**（規則は 33 本） |
| 4 | `c` 行（`ca`→ちゃ 等） | **入れない**。Mozc は `ca`→か で意味が逆 |
| 5 | v 行のカタカナを「ヴ」にするか（範囲外） | **含める**。`candidate.rs` の covered_files を調整する |
| 6 | 旧 `frequency` を素通しで残すか（ロールバック対策） | 素通しで残す案を第一候補にする |
| 7 | `dump` で移行しないか | `migrate: false`（ARCH 案） |
| 8 | 移行で読みをまたぐ順位をどう決めるか（A5 の字面より 1 段広い。Claude の裁量で選んだもの） | 全キーまとめて整列する。要確認 |
| 9 | `dyu` | **現行の `ぢゅ` のまま**（本家は先勝ち、我々は後勝ち） |
| 10 | 任意の規則 | D-R1（`-yi` 系）と D-R3（`wyi/wye`）は #1・#2 に連動して入れる。`wha/whu` と `ye` は持ち越す |
| 11 | 取り違えて選んだときの UX（誤選択 1 回で先頭が入れ替わる） | A1 の帰結として受け入れ済み。記録だけ残す |

## Confidence Assessment

| Area | Confidence | Notes |
|---|---|---|
| Stack | HIGH | 使用版のソースを直接読んだ。移行の順位などの判断は推論（MEDIUM）で、ユーザー確認事項として分けてある |
| Features | HIGH | 本家・ddskk・libskk・Mozc の一次資料と SKK-JISYO.L の実測。Mozc のスコア式は未精読 |
| Architecture | HIGH（設計）/ LOW（`open` 時間） | `frequency` の全参照を洗い出した。C ABI/C++ からの参照が 0 件であることを確認 |
| Pitfalls | HIGH | コードの直読、現行挙動の実測、sled ソースで裏を取った。新規則を足した後の出力は Python 再実装による予測で MEDIUM |

**Overall confidence:** HIGH

### Gaps to Address

- `open` の時間（SC-006）は未計測。
- 新規則を足した後の実際の出力は予測のまま。13-01 の単体テストで固定する。
- 旧形式辞書の fixture が無い。単体テストは `dict.db.insert` で旧 JSON を直接書けるが、E2E の煙テストには fixture を作る必要がある。
- ヴ合成の挙動はコードを読んで推定しただけ（MEDIUM）。
- 逆表は非対称で、`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` を持たない。そのため `tye`/`jye`/`whe` などはあいまい一致で拾いにくいが、完全一致には影響しない。D-82 と同じ性質で、新たな後退ではない。あいまい一致で当たることを期待するテストは書かない。
- sled の 500ms 自動 flush は crate の既定値。SIGKILL の E2E は従来どおり記録専用にする。

## Sources

### Primary (HIGH confidence)

- sled 0.34.7 のソース
- 本リポジトリの該当ソース・E2E・PROJECT.md・todo 2 本
- kiyoka/sekka `0f73ee9`
- ddskk、libskk、Mozc
- SKK-JISYO.L の実測
- crates.io API（2026-10-02）

### Secondary (MEDIUM confidence)

- 設計判断（読みをまたぐ移行の順位、改名、ダウングレード非対応）
- 新規則を足した後の出力の予測

### Tertiary (LOW confidence)

- Web 検索による裏取り
- `open` 時間の見積もり

---
*Research completed: 2026-10-02*
*Ready for roadmap: yes（未決 #1・#2・#5・#6・#8 は各フェーズの discuss で最初に決める）*
