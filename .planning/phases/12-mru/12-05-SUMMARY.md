---
phase: 12-mru
plan: 05
subsystem: docs
tags: [mru, docs, readme, migration, downgrade, spec, data-model]

requires:
  - phase: 12-mru
    provides: "12-01..12-04 の実装の事実（last_selected、一度きりの移行、open_for_dump、移行の境界テスト、dump の3列目、open 走査の計測値）"
provides:
  - "spec.md の FR-012・学習の挙動・エンティティの説明が MRU（last_selected、D-190〜D-195）になった"
  - "data-model.md の Candidate / DictEntry の表・並び順・値の制約が last_selected になった"
  - "libsekka/README.md の `## 更新の注意（v1.4）` と README.en.md の `## Upgrading to v1.4`（移行・ダウングレード非対応・手動の退避と戻し方・マスター辞書の逆向きの非互換）"
  - "red-evidence/12-05-d204-master-compat.txt（v1.3 / v1.4 のツールで作ったマスター辞書を互いのバイナリで引いた実測）"
affects: [12-06]

plan_head_before: aa18ca17c1d0043824eb2d51dad3988c9d503c03

actuals:
  tokens: 5600
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "旧い回数に触れる行は同じ行に v1.3 を含める（grep で頻度/frequency の残りを v1.3 行だけに限定できる）"
    - "文書の主張は書く直前に取った実バイナリの記録（/tmp の v1.3 ビルド）で裏づける"

key-files:
  created:
    - .planning/phases/12-mru/red-evidence/12-05-d204-master-compat.txt
  modified:
    - specs/001-fcitx5-sekka-impl/spec.md
    - specs/001-fcitx5-sekka-impl/data-model.md
    - libsekka/README.md
    - libsekka/README.en.md

key-decisions:
  - "更新の注意の節は日英で同じ4項目（一度きりの自動移行・ダウングレード非対応・手動の退避と戻し方・マスター辞書の向きのある非互換）に揃え、ダウングレードで学習と登録した語が使えなくなることを NixOS の世代ロールバックの例つきでぼかさずに書いた"
  - "退避と戻しの手順は fcitx5 を終了してからのコピー・退避と書き、そのまま貼れる cp -a と、XDG_DATA_HOME・設定でパスを変えた場合の読み替えを添えた。自動の退避や移行の通知があるようには一切書いていない"

requirements-completed: [LEARN-07, LEARN-08]

coverage:
  - id: D1
    description: "spec.md と data-model.md の学習の説明が MRU（last_selected、並び順は段 → last_selected 降順 → tier → score）になり、頻度/frequency の語は v1.3 の経緯の行にしか残らない"
    requirement: "LEARN-08"
    verification:
      - kind: other
        ref: "Task 1 の verify（grep で頻度/frequency の行が全て v1.3 を含む、FR-012 に last_selected・最後に選んだ・D-194・D-195、data-model の last_selected 行が2つ、tasks.md 等が c11cf76 と同一）"
        status: pass
    human_judgment: false
  - id: D2
    description: "README（日英）が MRU を説明し、更新の注意の節が移行・ダウングレード非対応・手動の退避・マスター辞書・dump の3列目を書いている"
    requirement: "LEARN-07"
    verification:
      - kind: other
        ref: "Task 2 の verify（節の位置、必須語 v1.3/user-dict.db/master-dict.db/cp -a/NixOS/XDG_DATA_HOME/sekka-dict-tool、頻度/frequency は v1.3 行のみ、コード・テスト・fcitx5-sekka が 12-04 から不変）"
        status: pass
    human_judgment: true
    rationale: "文面が利用者に損失の危険を伝えるのに十分かどうか（特にダウングレード非対応の書き方）は文書の読みやすさの判断で、grep では確かめられない"
  - id: D3
    description: "v1.4 は v1.3 のマスター辞書を引け、v1.3 は v1.4 のマスター辞書を引けない（README の D-204 の主張の根拠）"
    requirement: "LEARN-07"
    verification:
      - kind: other
        ref: ".planning/phases/12-mru/red-evidence/12-05-d204-master-compat.txt"
        status: pass
    human_judgment: false
  - id: D4
    description: "3層ゲート（build → cargo test → ctest → pytest e2e）が全て緑"
    verification:
      - kind: other
        ref: "build_command; cd libsekka && cargo test; ctest --test-dir fcitx5-sekka/build; cd e2e && pytest -v"
        status: pass
    human_judgment: false

duration: 約 7 min
completed: 2026-10-02
status: complete
---

# Phase 12 Plan 05: 仕様文書と libsekka README を MRU に直し v1.4 の更新の注意を書く Summary

**`spec.md` の FR-012 ほかと `data-model.md`、`libsekka` の README（日英）の学習の説明を「頻度」から MRU（`last_selected`）に直し、README に v1.4 への更新の注意（一度きりの自動移行・ダウングレード非対応・手動の退避と戻し方・マスター辞書の逆向きの非互換・dump の3列目）を、実バイナリで取った互換の記録に基づいて書いた。コードとテストは変えていない。**

## Performance

- **Duration:** 約 7 min
- **Started:** 2026-10-02T15:08Z（概算）
- **Completed:** 2026-10-02T15:15Z（概算）
- **Tasks:** 2
- **Files modified:** 5（作成 1、変更 4）

## Accomplishments

### 文書ごとの更新箇所（行は編集後）

- **`specs/001-fcitx5-sekka-impl/spec.md`**
  - 330 行: 学習は「最後に選んだ順。D-190〜D-191」で、同じグループ内の順序だけに効く。
  - 454-459 行（FR-012）: 最後に選んだ候補を各段（完全一致／あいまい一致、D-144）の先頭に提示する要求。`last_selected`（辞書全体で単調増加、0 は未学習、`open` で最大値から再構成、D-190）、第1候補のままの確定も記録（D-192）、単語登録も同じ記録（D-194）、`fetch_and_update` の CAS による取りこぼしなし（D-103。lost update の実測は「v1.3までの回数方式では」と経緯にした）、v1.3 以前の辞書は `open` の中で一度だけ移行（D-195、手動の退避は README、D-198）。
  - 「学習の挙動」: 導入文を「以下の点」にし、項目「最後に選んだ順（D-190〜D-192、D-145 の MRU 化）」を追加（501-504 行付近）。506 行は「最後に選んだ通し番号つきで持ち」。
  - 523 行: エンティティの辞書は「最後に選んだ順（MRU）に基づいてソートされる」。
- **`specs/001-fcitx5-sekka-impl/data-model.md`**
  - 85 行: Candidate の `last_selected | u64`。87 行: `learn_pair` の比較の括弧が `last_selected`。
  - 108 行: 並び順は段（D-144）→ last_selected 降順（D-191）→ tier 昇順 → score 降順 → 辞書の登録順（D-96 の頃は v1.3 までの回数を tier より先に比べていた、と経緯を残した）。
  - 176 行: DictEntry の `last_selected | u64`（JSON 省略時 0、D-204）と、v1.3 以前の値は `open` で一度だけ移行される旨の段落。
  - 241 行: 値の制約 `last_selected`（0 は未学習）。
- **`libsekka/README.md`**: 38 行の構成（MRU、単語登録も同じ記録）、dump の段落（3列、移行も書き換えもしない、v1.3 形式は 0、平文の入力履歴の注意）、新節 `## 更新の注意（v1.4）`（`## 辞書の生成` と `## ライセンス` の間）。
- **`libsekka/README.en.md`**: Structure の User dictionary、dump の段落、新節 `## Upgrading to v1.4`（`## Generating a dictionary` と `## License` の間）。日本語と同じ4項目。
- `specs/001-fcitx5-sekka-impl/tasks.md`・`plan.md`・`research.md`・`quickstart.md` は `c11cf76` と同一。

### README の新しい節の要点（LEARN-07 / D-196 / D-198 / D-199 / D-204）

1. v1.3 以前のユーザー辞書は v1.4 の最初の起動で一度だけ新形式へ移行され、各読みの順位は保たれる。何も表示しない。
2. 新形式は v1.3 以前のバイナリで読めない。NixOS の世代ロールバックなどで戻すと、辞書は Nix store の外にあって新形式のまま残るため、学習と登録した語が使えなくなる。
3. 退避のコピーは自動では作られない。v1.4 へ更新する前に fcitx5 を終了して `cp -a` でコピーする（既定のパス、`XDG_DATA_HOME`、設定でパスを変えた場合の読み替え）。戻すときも fcitx5 を終了し、新形式を別名へ退けてコピーを元の名前に戻す。コピーが無いまま戻すと使えない。コピーにも入力の履歴が平文で入る。
4. v1.3 のツールで作った `master-dict.db` は v1.4 でそのまま読める。v1.4 の `sekka-dict-tool convert` で作り直したものは v1.3 以前で読めない（生成候補だけになる）。戻すときは v1.3 のツールで作ったものを使う。

### D-204 の互換の記録（`red-evidence/12-05-d204-master-compat.txt`）

`git archive c11cf76` を `/tmp/sekka-p12-v13` に展開して v1.3 の `sekka-dict-tool` / `inspect-candidates` を作り（`CARGO_TARGET_DIR` も `/tmp`）、`e2e/fixtures/learning-dict.skk` から v1.3 製（523 バイト）と v1.4 製（539 バイト）のマスター辞書を作って互いに `Kanji` で引いた。

| 引き方 | 結果 |
| ------ | ---- |
| v1.4 が v1.3 製を引く | 7 件。漢字・幹事・感のあとに生成候補。終了コード 0 |
| v1.3 が v1.4 製を引く | 4 件（かんじ・カンジ・Ｋａｎｊｉ・Kanji の生成候補だけ）。幹事 を引けない。終了コード 0 |

値ブロブの鍵（`grep -ac`）: v1.3 製の `"frequency"` = 1、v1.4 製の `"last_selected"` = 1、v1.4 製の `"frequency"` = 0。README の主張どおりで、止める条件には当たらなかった。なお v1.3 が v1.4 製を読むと、エラーではなく「辞書に無い」のと同じに振る舞って生成候補だけになる（README にはそのとおり書いた）。

### 3層ゲート（D-202）

`workflow.build_command`（`cargo build` → `cargo cinstall` → cmake 設定・ビルド・インストール）、`cargo test`（422 passed / 21 passed、1 ignored は 12-04 の走査時間の計測）、`ctest`（100% tests passed, 0 tests failed out of 76）、`pytest -v` in `e2e`（192 passed, 1 xfailed。xfail は Phase 03.1 以来の既知の strict xfail）が全て緑。

## 申し送り

- **`fcitx5-sekka/README*.md`（利用者向け）は D-200 の対象外で変えていない。** 利用者向けの README から `libsekka/README.md` の `## 更新の注意（v1.4）` へ参照を足すかは、ユーザーに確かめたい点（利用者が v1.4 へ更新する入口は fcitx5-sekka の README なので、ダウングレード非対応の注意が届く場所として足すほうが安全に思える）。
- **12-04 の計測値（1k キー約 6 ms、10k キー約 49 ms、100k キー約 668 ms。warm、1回、記録のみ）** は 12-04 の SUMMARY の表のとおり。実規模では起動への影響は数 ms で、更新の注意の節には載せなかった（利用者の判断に要る数字ではないため）。12-06 以降で必要なら同じ表を引ける。
- `completed_phases` は 0 のまま（フェーズ 12 は 6 プラン中 5 つ目まで完了）。

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None（文書だけの変更。新しい攻撃面は無い）。T-12-05-01〜05 の緩和は README の節と記録、verify で確かめた。

## Self-Check: PASSED

- 作成物: `.planning/phases/12-mru/red-evidence/12-05-d204-master-compat.txt` は存在し、3つの見出しを持つ。
- コミット: 43aaf34（Task 1）、86322e9（Task 2）が存在する。`git rev-list --count aa18ca1..HEAD` = 2。
- Task 1 / Task 2 の verify（文書の grep）を再実行して通り、コード・テスト・`fcitx5-sekka` は 12-04 のコミットから不変。
