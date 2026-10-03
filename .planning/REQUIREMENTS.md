# Requirements: fcitx5-sekka

**Defined:** 2026-10-02
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1.4 Requirements

milestone v1.4「MRU 学習とローマ字規則の補完」の要件。決定 A1〜A5（PROJECT.md の Current Milestone）と R1〜R7（2026-10-02、`research/SUMMARY.md` の未決事項に対する回答）を前提にする。要件はフェーズ単位に閉じる（1つの要件を2フェーズにまたがせない）。

### MRU 学習（LEARN）

- [x] **LEARN-01**: 候補を確定すると、確定した回数に関係なく、その語が同じ読みの次の変換で第1候補になる（例: 赤化を5回選んだあと石火を1回選ぶと、次の `Sekka` で石火が先頭）
- [x] **LEARN-02**: 学習の有無にかかわらず、完全一致の候補は常にあいまい一致の候補より上に並ぶ（D-144 を維持）。各段の中では、最後に選んだ語ほど上に並ぶ。あいまい一致の段では、読みの違う語どうしも最後に選んだ順に並ぶ（D-145 を MRU で表す）
- [x] **LEARN-03**: すでに第1候補の語をそのまま確定した場合も「最後に選んだ」として記録される（あとで別の語を選んでも、段の中の順が選んだ順のまま保たれる）
- [x] **LEARN-04**: 単語登録（Ctrl-R）は通常の確定と同じ記録で行われ、REG-06〜REG-09（重複なし・次の変換で第1候補・あいまい一致でも出る・再起動後も残る）がそのまま成り立つ
- [x] **LEARN-05**: v1.3 以前のユーザー辞書を持ったまま v1.4 に更新しても、各読みの候補の順位が更新前と同じになる（R7: 全キーを frequency の昇順でまとめて採番し、同じ頻度では保存位置の降順を守る）。移行は1回だけ行われ、何度起動しても結果が変わらず、途中で落ちても次の起動で完了する
- [x] **LEARN-06**: `sekka-dict-tool dump` は辞書を書き換えず（移行もしない）、新形式・旧形式のどちらの辞書でも3列のタブ区切りで出力する
- [x] **LEARN-07**: 新形式のユーザー辞書は v1.3 以前のバイナリでは読めない（R6 (a): 古い `frequency` は残さず、ダウングレードは非対応）。このことが README に書かれている
- [x] **LEARN-08**: 仕様文書（`spec.md` FR-012、`data-model.md`）と README の学習の説明が「頻度」から MRU に更新されている

### ローマ字規則（ROMA）

比較の基準は本家 kiyoka/sekka `0f73ee9` の `emacs/sekka-roman-lib.el`（AZIK 専用キーを除く）と ddskk・libskk・Mozc の規則表。

- [x] **ROMA-01**: -ye 拗音を打てる: `che`/`tye`→ちぇ、`she`/`sye`→しぇ、`je`/`jye`/`zye`→じぇ、`dye`→ぢぇ、`kye`→きぇ、`gye`→ぎぇ、`nye`→にぇ、`hye`→ひぇ、`bye`→びぇ、`pye`→ぴぇ、`mye`→みぇ、`rye`→りぇ（R3）
- [x] **ROMA-02**: v 行を打てる: `vu`/`va`/`vi`/`ve`/`vo`→う゛／う゛ぁ／う゛ぃ／う゛ぇ／う゛ぉ（ひらがなは「う゛」の2文字）。カタカナ候補では「ヴ」「ヴァ」等の1文字の ヴ になる（R5 (b)）
- [x] **ROMA-03**: w 系を打てる: `whi`/`wi`→うぃ、`whe`/`we`→うぇ、`who`→うぉ（R2 (b): `wi`/`we` は ゐ／ゑ から変わる）。ゐ／ゑ は `yi`/`wyi`→ゐ、`wye`→ゑ で打てる
- [x] **ROMA-04**: -yi 系と t/d 系を打てる: `kyi`/`gyi`/`syi`/`zyi`/`jyi`/`tyi`/`dyi`/`nyi`/`hyi`/`byi`/`pyi`/`myi`/`ryi`→きぃ／ぎぃ／しぃ／じぃ／じぃ／ちぃ／ぢぃ／にぃ／ひぃ／びぃ／ぴぃ／みぃ／りぃ、`thu`→てゅ、`dhu`→でゅ（R1 (b)）
- [x] **ROMA-05**: 小書きを `l` でも打てる: `lya`/`lyu`/`lyo`/`lwa`→ゃ／ゅ／ょ／ゎ
- [x] **ROMA-06**: ROMA-03 の `wi`/`we` 以外の既存規則の出力は変わらない（`dyu`→ぢゅ のまま。`c` 行（`ca` 等）は追加しない（R4））。同じ綴りの規則が2本あって片方が黙って消えることがない

### 検証（TEST）

- [x] **TEST-05**: MRU 学習の主要な流れ（LEARN-01〜LEARN-06）が隔離 fcitx5 の E2E とユニットテストで固定され、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する
- [x] **TEST-06**: 追加したローマ字規則が `convert()` の単体テストと E2E の煙テスト（`tye` の変換、`Vaiorin` のカタカナ候補）で固定され、3層テストゲートが全通過する

## Future Requirements

次以降の milestone に持ち越す。

- **RANK-F1**: 打ち間違いの綴りを打ち直したとき、前回選んだあいまい候補を先に出す（学習の単位を「読み → 語」から「入力綴り → 語」へ変える）
- **ROMA-F1**: `wha`/`whu`、`ye`（いぇ）
- **ROMA-F2**: 逆表 `kana_romaji.rs` の非対称の解消（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い、3文字キー `う゛ぁ` 等が到達不能）。マスター辞書の再生成と同時に行う
- **LEARN-F1**: 学習エントリ数の上限（LRU）、学習のオン／オフ

## Out of Scope

| Feature | Reason |
|---------|--------|
| `c` 行（`ca`→ちゃ 等） | 本家は `ca`→ちゃ、Mozc は `ca`→か で意味が逆。どちらにも寄せない（R4） |
| AZIK 専用キー | 本家でも除外リストで制御される拡張。Sekka の入力方式の外 |
| 「ゔ」（U+3094）でひらがなを出す | SKK-JISYO.L（EUC-JP）の見出しは「う゛」。本家表・逆表とも「う゛」 |
| 新形式から旧形式へのダウングレード対応 | R6 (a)。古い `frequency` の二重管理を避ける |
| 頻度と新しさの混合スコア | A1 で純粋な MRU に決めた |
| Claude Code チャット欄の確定消失（COMMIT-02 の例外） | 今回の対象外。todo のまま |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| LEARN-01 | Phase 12 | Complete |
| LEARN-02 | Phase 12 | Complete |
| LEARN-03 | Phase 12 | Complete |
| LEARN-04 | Phase 12 | Complete |
| LEARN-05 | Phase 12 | Complete |
| LEARN-06 | Phase 12 | Complete |
| LEARN-07 | Phase 12 | Complete |
| LEARN-08 | Phase 12 | Complete |
| TEST-05 | Phase 12 | Complete |
| ROMA-01 | Phase 13 | Complete |
| ROMA-02 | Phase 13 | Complete |
| ROMA-03 | Phase 13 | Complete |
| ROMA-04 | Phase 13 | Complete |
| ROMA-05 | Phase 13 | Complete |
| ROMA-06 | Phase 13 | Complete |
| TEST-06 | Phase 13 | Complete |

**Coverage:**

- v1.4 requirements: 16 total
- Mapped to phases: 16（Phase 12: 9 / Phase 13: 7）
- Unmapped: 0 ✓

---
*Requirements defined: 2026-10-02*
*Last updated: 2026-10-02 after roadmap creation（Phase 12-13 へ 16/16 を割り当て）*
