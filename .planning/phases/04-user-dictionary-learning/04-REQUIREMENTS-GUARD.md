# `phase.complete` 誤書き戻しガード（04-05 Task 3）

`.planning/REQUIREMENTS.md` の「当面の唯一有効な防御は検出と差し戻しである」（同ファイル108行）を
実行可能な手順に落としたもの。`phase.complete` を呼ぶたび——初回完了、再検証、再開、やり直しの
すべてを含む——に**毎回**この手順を実行すること。1回だけ実行して以後省略してよい種類の対策ではない。

## §退避前の状態（逐語）

`.planning/REQUIREMENTS.md` §Traceability（60-79行）から、二相要件10件の行をそのまま転記する。
退避時点: `.planning/phases/04-user-dictionary-learning/04-REQUIREMENTS-BEFORE-COMPLETE.md`
（このプランのTask 3で作成、`.planning/REQUIREMENTS.md`と内容一致、SHA256は本ファイル末尾に記録）。

| Requirement | Phase | Status |
|-------------|-------|--------|
| FR-004 | Phase 5 | Pending |
| FR-005 | Phase 02.1（不変フォーマットへの移行）/ Phase 3（実機検証） | Complete |
| FR-006 | Phase 5 | Pending |
| FR-007 | Phase 5 | Pending |
| FR-008 | Phase 5 | Pending |
| FR-009 | Phase 02.1（3種別の検知）/ Phase 3（検知の実機検証）/ Phase 5（ユーザーへの提示） | Pending |
| FR-011 | Phase 02.1（ローマ字同士のJWへ作り直し）/ Phase 3（実機検証）/ Phase 03.1（SymSpell第2層） | Complete |
| FR-012 | Phase 01.4（学習の記録配線）/ Phase 4（永続化検証） | Pending |
| FR-013 | Phase 4 | Pending |
| FR-015 | Phase 02.1（CMakeへのビルド統合）/ Phase 3（実機検証） | Complete |

## §Phase 4 完了時に正しい状態

- **FR-012 / FR-013** は、`.planning/ROADMAP.md` §Phase 4 の SC1〜SC4 が**すべて**満たされている
  場合に限り `Complete` が正しい:
  - SC1（実機目視: 繰り返し選択した候補が第1候補になる）— pass
  - SC2（`sekka-dict-tool dump` によるファイル中身の検証）— 緑
  - SC3（実機目視 + 自動E2E: `fcitx5 -r` / SIGTERM 前後で第1候補が変わらない）— pass
  - SC4（発見した不具合はすべて修正され再検証済み）— 該当なし、または処理済み
  - 上記が満たされていなければ `Pending` が正しい。**04-05-SUMMARY.md の Task 2 の記録
    （実機UAT結果）を先に確認すること。**
- **FR-004 / FR-006 / FR-007 / FR-008 / FR-009** は Phase 5 の担当であり、
  **Phase 4 完了後も `Pending` のままでなければならない**。とくに FR-009 は
  どの PLAN の frontmatter にも `requirements: [FR-009]` の宣言が無いにもかかわらず
  3度目・4度目と書き換わっている（REQUIREMENTS.md 100-106行）。宣言の有無は防御にならない。
- **FR-005 / FR-011 / FR-015** は既に `Complete` であり、この操作で変化してはならない。

## §手順

`phase.complete` を呼ぶ側（オーケストレータ、または人間）が**毎回**行う3ステップ:

1. **実行前:**
   ```bash
   cp .planning/REQUIREMENTS.md /tmp/REQUIREMENTS.before.md
   ```
2. **`phase.complete` を実行する。**
   ```bash
   gsd_run query phase.complete 04
   ```
3. **実行後:**
   ```bash
   diff /tmp/REQUIREMENTS.before.md .planning/REQUIREMENTS.md
   ```
   差分が §Phase 4 完了時に正しい状態 の規則に反していたら
   （例: FR-004/006/007/008/009 のいずれかが `Pending` から動いた、
   または FR-012/013 が SC1〜SC4 未達のまま `Complete` になった）、
   **その行だけ**を `/tmp/REQUIREMENTS.before.md` の該当行で置き換えて戻す
   （`sed` などで対象行のみを差し戻す。ファイル全体を `cp` で戻すと、
   Phase 4 で正しく `Complete` になった行——FR-012/FR-013 が SC1〜SC4 達成時——
   まで巻き戻してしまうため、行単位の差し戻しを行うこと）。

## §過去の観測（REQUIREMENTS.md 97-112行の要約）

1. **2度目:** PLAN frontmatter から `requirements` 宣言を外す対策（D-GC-04）は、
   同フェーズ内の他PLANの宣言経由で同じ書き換えが再発するため効かない。
2. **3度目:** 宣言が一切無い FR-009 も、フェーズ完了時の集約処理で書き換わった。
   発火源は PLAN frontmatter の集約だけではない。
3. **4度目:** `phase.complete` は、直前に人間が明示的に `Pending` へ戻した値
   （FR-011）も無視して再び `Complete` に書き換える。かつ `roadmap_updated: false`
   の実質やることが無い再実行でも同じ書き戻しが発火する——1回きりの現象ではない。

---

**退避ファイルのSHA256（作成直後の値。`.planning/REQUIREMENTS.md`と一致していることの記録）:**
`d50743dcb2b1d5163acf6fed4b28c95171360c797fb166b60311c20ae6cd228e`
