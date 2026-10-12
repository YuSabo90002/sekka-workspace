# Requirements: fcitx5-sekka

**Defined:** 2026-10-03
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1.5 Requirements

milestone v1.5「スラッシュ区切りとリアルタイムガイド」の要件。PROJECT.md の Current Milestone と Key Decisions（`/` 区切りの案 B、リアルタイムガイドの停止条件と auxUp 表示、2026-10-03 のユーザー判断）を前提にする。出典は本家 kiyoka/sekka master `0f73ee9` の `emacs/sekka.el`。要件はフェーズ単位に閉じる（1つの要件を2フェーズにまたがせない）。

### スラッシュ区切り（SLASH）

案 B: ローマ字バッファがあるときの `/` は、左を変換せずに確定して `/` を preedit に保留する。次が Ctrl-J なら `/` を捨て、それ以外なら `/` を文字として確定する。

- [x] **SLASH-01**: `Linux` `/` `nihongo` Ctrl-J と打つと「Linux日本語」になる（14打、本家と同じ）。`/` を押した時点で「Linux」が変換されずに確定し、preedit には `/` と後ろのローマ字（[/nihongo]）が出る
- [x] **SLASH-02**: 保留した `/` の後を Ctrl-J 以外のキー（空白・Enter・記号・Esc 等）で確定すると、`/` が文字として出る（`and/or` 空白 → 「and/or 」、`usr/bin` → 「usr/bin」、`and/or/Z/c/` は11打）
- [x] **SLASH-03**: `/` を保留していて後ろにまだ何も打っていないときの `/` は、保留していた `/` を文字として確定し、新しく押した `/` を保留する（`Z` `//` `nihongo` Ctrl-J → 「Z/日本語」、`https:` `//` → 「https://」）
- [x] **SLASH-04**: ローマ字バッファが空のときの `/` は従来どおりそのまま出る（行頭の `/`、`nihongo` Ctrl-J `/` → 「日本語/」）
- [x] **SLASH-05**: `/` の保留中または保留から変換した後の BackSpace（D-160）・Ctrl-R（単語登録の読みに `/` を含めない）・フォーカス喪失で、`/` が二重に出たり黙って消えたりしない（各キーの扱いは discuss-phase で決め、テストで固定する）

### リアルタイムガイド（GUIDE）

本家 `sekka-realtime-guide`（`sekka.el:1085-1142`）に準じる。表示場所は入力パネルの auxUp。設定トグルは作らない。

- [x] **GUIDE-01**: Ctrl-J で変換してから30秒の間にローマ字を打つと、auxUp に第1候補が `[日本語]` の形で出て、打つたびに更新される（`Nihongo` → [日本語]、`nihongo` → [にほんご]）
- [x] **GUIDE-02**: 起動後まだ一度も Ctrl-J を押していないとき、および最後の Ctrl-J から30秒たった後はガイドが出ない。Ctrl-J を押すたびに30秒に戻る
- [x] **GUIDE-03**: Ctrl-G またはフォーカス喪失でガイドが消え、次に Ctrl-J を押すまで出ない（Ctrl-G の既存の挙動は変えない）
- [x] **GUIDE-04**: 第1候補の表示中・選び直し中はガイドを出さない。単語登録中は登録のプロンプトを優先する。`/` の保留中は `/` の後ろのローマ字だけについて出す
- [x] **GUIDE-05**: ガイドの計算を足しても、フル辞書での Ctrl-J の E2E 遅延が予算（中央値・最大値とも 100ms 未満、SC-001）に収まり、打鍵ごとの応答の遅れが計測で記録されている

### ローマ字の負債整理（ROMA）

v1.4 監査の `tech_debt`（13-REVIEW IN-01〜IN-03）を閉じる。

- [x] **ROMA-07**: 逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we を「意図どおり（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿）」と決定として記録し、その到達（例: `yuwe` で「ゆゑ」の語があいまい候補に出る）がテストで固定されている
- [x] **ROMA-08**: `conversion.rs` のテストが本番の `romaji_to_kana` を使い、写しの `kana_of` が無くなっている
- [x] **ROMA-09**: `xyi`／`lyi`／`vyi` の出力がテストで固定されている（現在の「字＋ゐ」を固定するか直すかは discuss-phase で決める）

### 検証（TEST）

- [x] **TEST-07**: スラッシュ区切り（SLASH-01〜05）が libsekka の単体テストと隔離 fcitx5 の E2E で固定され、3層テストゲート（`cargo test` / `ctest` / `pytest`）が全通過する
- [x] **TEST-08**: リアルタイムガイド（GUIDE-01〜04）が libsekka・ctest・隔離 fcitx5 の E2E（auxUp の内容と30秒の打ち切りを含む）で固定され、実デスクトップでの見え方を目視 UAT で確認し、3層テストゲートが全通過する

## Future Requirements

次以降の milestone に持ち越す。

- **RANK-F1**: 打ち間違いの綴りを打ち直したとき、前回選んだあいまい候補を先に出す（学習の単位を「入力綴り → 語」へ変える）
- **ROMA-F1**: `wha`/`whu`、`ye`（いぇ）
- **ROMA-F2**（ゐ/ゑ の向き以外の残り）: 逆表 `kana_romaji.rs` の非対称の解消（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い、3文字キー `う゛ぁ` 等が到達不能）。マスター辞書の再生成と同時に行う
- **LEARN-F1**: 学習エントリ数の上限（LRU）、学習のオン／オフ
- **CI-F1**: GitHub Actions に pytest E2E ジョブを載せ、公開ミラーの PR で回帰を検出する
- **CAND-F1**（D-97）: SymSpell 層の候補件数に上限を設ける

## Out of Scope

| Feature | Reason |
|---------|--------|
| `/` を常に区切りにし文字の `/` を2回打たせる（案 C） | `/` を含む文字列で本家より打鍵が増える（`and/or/Z/c/` 11打 → 15打）。案 B を採用 |
| 確定済みの `/` を surrounding text で後から消す（案 D） | 端末では surrounding text が効かず、環境で挙動が割れる |
| `/` を含めてまとめて Ctrl-J し最後の `/` で分ける（案 A） | 2文節を一度に変換する体験になり、区切りをユーザーが指定して1文節ずつ変換する考え方に反する |
| リアルタイムガイドの設定トグル | モードを一つ増やすことになる（モードレス優先） |
| リアルタイムガイドの「2行離れたら止める」条件 | IME からアプリの行番号が見えない。Enter 回数での代替も状態を増やすので入れない |
| 入力中常時のガイド表示 | 英文を打つ間もガイドが出続ける。本家どおり変換後30秒に限る |
| ガイドを候補ウィンドウや preedit 自体に出す | 候補ウィンドウは選び直しと見分けがつかず、preedit の置き換えはライブ変換という別物になる |
| Ctrl-A／U／I・K／L／E の実装 | 実装済み（`capi.rs:160-180`、E2E `test_key_operations.py:221-246`）。本家同様、選び直し中だけ効く |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| SLASH-01 | Phase 15 | Complete |
| SLASH-02 | Phase 15 | Complete |
| SLASH-03 | Phase 15 | Complete |
| SLASH-04 | Phase 15 | Complete |
| SLASH-05 | Phase 15 | Complete |
| GUIDE-01 | Phase 16 | Complete |
| GUIDE-02 | Phase 16 | Complete |
| GUIDE-03 | Phase 16 | Complete |
| GUIDE-04 | Phase 16 | Complete |
| GUIDE-05 | Phase 16 | Complete |
| ROMA-07 | Phase 14 | Complete |
| ROMA-08 | Phase 14 | Complete |
| ROMA-09 | Phase 14 | Complete |
| TEST-07 | Phase 15 | Complete |
| TEST-08 | Phase 16 | Complete |

**Coverage:**

- v1.5 requirements: 15 total
- Mapped to phases: 15（Phase 14: 3 / Phase 15: 6 / Phase 16: 6）
- Unmapped: 0 ✓

---
*Requirements defined: 2026-10-03*
*Last updated: 2026-10-03 after roadmap creation（Phase 14-16 へ 15/15 を割り当て）*
