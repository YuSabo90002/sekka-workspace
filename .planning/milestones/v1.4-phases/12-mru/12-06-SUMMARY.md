---
phase: 12-mru
plan: 06
subsystem: testing
tags: [mru, uat, isolated-fcitx5, user-dict, dump, migration]

requires:
  - phase: 12-mru
    provides: "12-01..12-05 の MRU 学習（last_selected、一度きりの移行、登録、dump の3列目、make-legacy-user-dict、文書）"
provides:
  - ".planning/phases/12-mru/12-UAT.md（隔離 fcitx5 での MRU UAT の手順・確認表 M1〜M6・事前と事後のダンプ・判定 PASS・環境）"
affects: [phase-12-verification]

plan_head_before: 47f3786c7e9273920754944ecff31a75665f854b

actuals:
  tokens: 4200
  tasks: 3
  commits: 2

tech-stack:
  added: []
  patterns:
    - "v1.3 形式の fixture を make-legacy-user-dict で隔離ディレクトリに作り、起動の前後に dump を2回ずつ取って移行と永続化を数値で裏づける"

key-files:
  created:
    - .planning/phases/12-mru/12-UAT.md
  modified: []

key-decisions:
  - "ユーザーの返答「ok」のみから M1〜M5 を ok とし、観察メモは補って書かずに「個別の観察メモなし」と残した"
  - "M4 は目視の ok に加え、隔離 fcitx5 のログの migrat が 0 件であることを executor が確かめて裏づけた"

requirements-completed: [TEST-05]

coverage:
  - id: D1
    description: "隔離 fcitx5 の候補ウインドウで、v1.3 形式の辞書の順位が移行後も残り（M1）、1回の選択で先頭が替わり（M2）、登録した語が第1候補になる（M3）"
    requirement: "TEST-05"
    verification: []
    human_judgment: true
    rationale: "classicui の候補ウインドウでの並びの見え方は DBus の E2E では見えず、利用者の目視でしか確かめられない"
  - id: D2
    description: "起動時に移行や辞書のエラーの通知が出ず（M4）、再起動しても順位が変わらない（M5）"
    requirement: "TEST-05"
    verification:
      - kind: manual_procedural
        ref: "grep -ci migrat /tmp/sekka-uat-p12/log/fcitx5.txt = 0"
        status: pass
    human_judgment: true
    rationale: "ポップアップや通知の有無は利用者の目視でしか確かめられない（ログの 0 件は補助の根拠）"
  - id: D3
    description: "最後の stop.sh のあとの dump が2回同一で、3列目が全行 1 以上、漢字 > 幹事、（にほんご, 漢字）の行がある（M6）"
    requirement: "TEST-05"
    verification:
      - kind: other
        ref: "libsekka/target/release/sekka-dict-tool dump /tmp/sekka-uat-p12/home/.local/share/fcitx5/sekka/user-dict.db（2回、cmp で同一）"
        status: pass
    human_judgment: false

duration: 約 25min（Task 1 は 00:15〜00:22、Task 3 は 16:50 台。間はユーザーの UAT 待ち）
completed: 2026-10-03
status: complete
---

# Phase 12 Plan 06: MRU 学習の隔離 fcitx5 での UAT Summary

**v1.3 形式の fixture のユーザー辞書で隔離 fcitx5 を2回起動し、M1〜M6 が全て ok、判定 PASS（移行後も順位が残り、1回の選択で先頭が替わり、登録した語が第1候補になり、再起動で変わらず、移行の通知もログも無い）**

## Performance

- **Duration:** 約 25min（ユーザーの UAT 待ちを除く）
- **Tasks:** 3（Task 1 auto、Task 2 checkpoint:human-verify、Task 3 auto）
- **Files created:** 1（`12-UAT.md`）。コードは変えていない

## 判定

`12 MRU UAT 判定: PASS`。ng は無く、計画し直す項目（`/gsd-plan-phase 12 --gaps`）は無い。

| ID | 決定 | 結果 | 根拠 |
|----|------|------|------|
| M1 | LEARN-05 / D-195 | ok | ユーザーの返答「ok」 |
| M2 | LEARN-01 / D-190 | ok | ユーザーの返答「ok」 |
| M3 | LEARN-04 / D-194 | ok | ユーザーの返答「ok」 |
| M4 | D-199 | ok | ユーザーの返答「ok」、ログの `migrat` は 0 件（executor） |
| M5 | D-195 の一度きり・永続化 | ok | ユーザーの返答「ok」 |
| M6 | LEARN-06 / D-197 | ok | 事後のダンプ（executor） |

ユーザーの返答は「ok」のみで、候補ウインドウの並びや起動の遅れについての個別の観察メモは無い（`12-UAT.md` の観察メモにもそのまま残した）。

## Accomplishments

### 事前と事後のダンプ（要点）

事前（起動前、`dump` を2回、同一、3行、3列目は全行 0）:

```
かんj	感	0
かんじ	漢字	0
かんじ	幹事	0
```

事後（最後の `stop.sh` のあと、2回、同一、4行、3列目は全行 1 以上）:

```
かんj	感	2
かんじ	漢字	9
かんじ	幹事	3
にほんご	漢字	10
```

- 起動時の一度きりの移行で、v1.3 の回数の昇順（漢字 1 → 感 2 → 幹事 5）に通し番号 1〜3 が付いた。事後の「感 2」「幹事 3」はそのままで、2回目の起動（M5）で移行が繰り返されていない
- M2 の選択で（かんじ, 漢字）が 9 になり、幹事 3 を追い越した。M3 の登録で（にほんご, 漢字）が 10 になった（全行で最大）
- `dump` は移行も書き換えもしない入口（D-197）。事前のダンプの 0 と、事後の移行後の値との差が、起動で移行が起きたことを示す

### 環境（`12-UAT.md` の環境の記録）

- 取得日時 2026-10-03 16:52:13、HEAD ae84ed5、`sekka.so` 更新 2026-10-03 00:18:50、隔離側 fcitx5 5.1.16、gedit 50.0
- 実デスクトップの fcitx5 は 5.1.19（HOME=/home/yuta）で、UAT のあと稼働に戻っていることを `/proc/*/exe` で確認した

### 安全規則

- executor は `setup.sh --reset`、fixture の作成、`dump` だけを実行した。`start.sh` / `app.sh` / `stop.sh` と `systemctl` は実行していない（ユーザーが行った）
- 利用者の実ユーザー辞書（`~/.local/share/fcitx5/sekka/user-dict.db`）と `~/.config/fcitx5` には触れていない

## 申し送り

- **VERIFICATION の covered_files に入れないもの（D-203）:** `12-UAT.md`・`12-VALIDATION.md`・共有プランニング文書・`libsekka/src/candidate.rs`・`libsekka/src/romaji.rs`
- **VERIFICATION は `code-review --fix` の後に回す。**
- **`phase.complete` の前後で REQUIREMENTS.md の diff を取り、LEARN-01〜08・TEST-05 だけが Complete になっているかを確かめる**（STATE の Blockers/Concerns）。このプランでは `requirements.mark-complete` を実行していない
- STATE の `completed_phases` はフェーズ完了前なので 0 のまま（state 系コマンドが加算した分は 0 に戻した）
- **利用者向け README からの参照は足さない（ユーザー判断、2026-10-03）:** 12-05 の executor が `fcitx5-sekka/README*.md` から `libsekka` の「更新の注意（v1.4）」への参照を足すか確認を求めたが、ユーザーは「足さない」と回答した。D-200 の範囲（`libsekka` の README のみ）のまま

## Deviations from Plan

None - plan executed exactly as written.

（Task 2 の checkpoint は、ユーザーの返答「ok」を M1〜M5 の ok として扱った。個別の ID ごとの返答や、`stop.sh` と実 fcitx5 の復帰の一言は無かったが、オーケストレーターが隔離 fcitx5 の停止と実 fcitx5 の復帰を確認した。）

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None - 新しいネットワーク・認証・ファイルアクセスの面は無い（記録だけの変更）。

## Self-Check: PASSED

- `.planning/phases/12-mru/12-UAT.md`: FOUND（判定行 `12 MRU UAT 判定: PASS` が1行）
- コミット ae84ed5（Task 1）・99d8c9c（Task 3）: FOUND、`git rev-list --count 47f3786..HEAD` = 2
