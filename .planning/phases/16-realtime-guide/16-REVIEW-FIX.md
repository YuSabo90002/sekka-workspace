---
phase: 16-realtime-guide
fixed_at: 2026-10-12T00:00:00Z
review_path: /home/yuta/Documents/sekka-fcitx5/.planning/phases/16-realtime-guide/16-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 16: コードレビュー修正報告

**Fixed at:** 2026-10-12
**Source review:** /home/yuta/Documents/sekka-fcitx5/.planning/phases/16-realtime-guide/16-REVIEW.md
**Iteration:** 1

**Summary:**
- 対象の指摘（ユーザーが選んだ WR-01、WR-02、IN-01、IN-04）: 4
- 修正済み: 4
- スキップ: 0
- 対象外（ユーザーの選択範囲外）: IN-02、IN-03、IN-05（下の「対象外の指摘」を参照）

## 修正した指摘

### WR-01: タイマーの「組み直し」経路を固定する自動テストが無い

**変更したファイル:** `e2e/test_realtime_guide.py`
**コミット:** e6bb0a9
**適用した修正:** 隔離 fcitx5 の E2E に `test_Ctrl_Jのたびにタイマーが最後のCtrlJの30秒後へ組み直される`（`slow`）を1本足した。窓の長さを変える設定や C ABI は足していない（D-233 のまま）。

- 経路1: Ctrl-J の10秒後にもう一度 Ctrl-J（窓は開いたまま）、`Nihongo` で `[日本語]`。そのまま打たずに待ち、2回目の Ctrl-J から29.5〜31.0秒で auxUp が空の `UpdateClientSideUI` が届くことを見る（動かなければ最初の Ctrl-J の30秒後に鳴って使い切られ、届かない）。
- 経路2: 消えた後、バッファに残った `Nihongo` に対して Ctrl-J（変換）、`Eigo` で `[英語]`、再び29.5〜31.0秒で消えることを見る。「30秒待ってからもう一度 Ctrl-J」という通常の使い方である。
- 既存の31秒テストの docstring にあった「実時間で待つ唯一の1本」を、新テストへの参照に直した。
- 実時間は約70秒（実測 70.16秒）。

**変異テストで検出を確認した:**

- `syncGuideTimer` の再武装経路の `setOneShot()` を外すと、経路2で失敗する（71.7秒）。
- `setTime` を外した場合、IN-01 の組み直しがコールバックの中で補うため、単独では通る。これは挙動として正しい（ガイドは期限どおりに消える）。`setTime` と IN-01 の組み直しを両方外すと、経路1で失敗する（41.7秒）。

ステータス: fixed（タイマーの挙動のテストで、ロジック変更ではない）

### WR-02: 主張どおりの退行を検出できないアサーションが2つある

**変更したファイル:** `libsekka/src/context.rs`、`e2e/test_realtime_guide.py`
**コミット:** d55a5ee
**適用した修正:**

1. `guide_is_hidden_while_registering_at_every_step`: 内側の段への `guide_text_at` は、内側の `SekkaContext` が窓を持たないため登録のガードを消しても `None` になり、何も固定していなかった。`guide_remaining_at(..) == None`（「内側の段は窓を持たない」）に置き換え、コメントにその理由を書いた。登録のガードを実際に試すのは外側の段の2つのアサーションのまま。
2. `test_フォーカス喪失でガイドが止まる`: FocusOut の戻り（FocusIn の前）で `_aux(step) == ""` を確かめるようにした。ハーネス上で可能だった（`SekkaState::reset` が `inputPanel().reset()` と `updateUserInterface` を呼ぶので、FocusOut の直後に auxUp が空の `UpdateClientSideUI` が届く）。

**変異テストで検出を確認した:** `SekkaEngine::deactivate` の `state->reset(...)` を外して再ビルドすると、「FocusOut の直後にガイドが残っている: 実測 None」で失敗する（信号自体が来ない）。修正前は FocusIn の reset に隠れて通っていた。外した変更は元に戻し、再ビルド後に通ることを確認した。

ステータス: fixed

### IN-01: タイマーのコールバックが期限を再確認せず、早い発火で使い切られる

**変更したファイル:** `fcitx5-sekka/src/sekka.cpp`
**コミット:** e60117a
**適用した修正:** コールバックで `updatePreedit()` の後に `guideTimerDelayUsec(sekka_context_guide_remaining_ms(ctx_))` を見て、残りが正なら `setTime` ＋ `setOneShot()` で組み直す。0（窓が閉じている）なら何もしない。コールバックの中で呼ぶのは、自分を `reset()` しない `setTime`／`setOneShot()` だけ（既存コメントの方針と同じ）。

早い発火そのものは再現できない（libsekka と同じ CLOCK_MONOTONIC で、残りは +1ms なので通常は起きない）。そのため専用のテストは足していない。ただし WR-01 の変異テストで、この組み直しが `setTime` の欠落を補うことを副次的に確かめている（上記）。ctest の85件と、31秒の既存 E2E は通る。

ステータス: fixed

### IN-04: GUIDE-05 の E2E が壁時計の最大値に固定の閾値をかけている

**変更したファイル:** `e2e/test_realtime_guide.py`
**コミット:** 55f3026
**適用した修正:** 合否は中央値が `LATENCY_BUDGET_MS`（100ms）未満であることだけにした。最大値は `[GUIDE-05]` の行への記録（中央値・最大値・標本数）をそのまま残し、assert のメッセージにも載せる。docstring と、assert の直前のコメントに理由を書いた。`test_full_dict_latency.py` の SC-001 側（中央値と最大値の両方で判定）には触れていない。

ステータス: fixed

## 対象外の指摘（スキップ）

ユーザーが選んだ範囲（WR-01、WR-02、IN-01、IN-04）の外なので、修正していない。

### IN-02: `guide_remaining_ms` の「切り上げ」が実際は常に +1ms

**File:** `libsekka/src/capi.rs:1467`
**Reason:** skipped: ユーザーが選んだ修正範囲の外
**Original issue:** `as_millis()` は切り捨てなので +1 しており、doc の "Rounded up" と合わない。丸めを直接固定するテストも無い。

### IN-03: 窓の注入口が `pub` で、「C ABI にも設定にも出さない」という doc と食い違う

**File:** `libsekka/src/context.rs:1020`、`libsekka/src/context.rs:337`
**Reason:** skipped: ユーザーが選んだ修正範囲の外
**Original issue:** `extend_guide_at` と `GUIDE_WINDOW` がクレート外から見える `pub` になっている。

### IN-05: コード中に、プランの番号への参照が残っている

**File:** `fcitx5-sekka/test/guide_test.cpp:23`、`fcitx5-sekka/src/sekka.h:129`
**Reason:** skipped: ユーザーが選んだ修正範囲の外
**Original issue:** "plan 16-03"、"(Phase 16, plan 03)" という計画文書への参照がコード中に残っている。

## 検証

**実行場所:** 隔離 worktree ではなく**メインのチェックアウト**（`/home/yuta/Documents/sekka-fcitx5`）で編集・コミット・検証した。このプロジェクトのビルド成果物（`libsekka/target`、`fcitx5-sekka/build`、`.sekka-prefix`）はメインのチェックアウトにしか無く、worktree では E2E の「ビルド成果物が古い」ガードと設定済みのビルドを再現できないため。`workflow.use_worktrees` は config に無いので既定値は true だが、依頼側の検証手順（`.sekka-prefix` への cinstall と cmake）に合わせてこうした。追跡対象に未コミットの変更は残っていない。実機の fcitx5 と systemctl には触れていない（E2E は隔離 DBus・隔離 HOME の fcitx5）。

**ビルド:** プロジェクトの build_command（cargo build、cargo cinstall --release、cmake の構成・ビルド・install）を実行し、成功した。

**3層のゲート（最終コミット e6bb0a9 の上で実行）:**

| 層 | コマンド | 結果 |
|----|----------|------|
| Rust | `(cd libsekka && cargo test)` | 全て成功（lib 452件、ほか 21／14／3／18 件。失敗 0） |
| ctest | `ctest --test-dir fcitx5-sekka/build --output-on-failure` | 85件中 85件成功 |
| E2E | `(cd e2e && pytest)` | 230 passed、1 xfailed（4分15秒） |

xfailed の1件は `test_fuzzy_search.py::test_脱落_Henkaでは変換が上位5件に含まれる` で、Phase 03.1 から strict=True の既知の xfail。今回の変更とは無関係。

## 注意点

- ステータス表記: 4件とも構文・構造の確認に加えて、変異テストで検出力を確かめている。IN-01 は早い発火を直接再現できないため、実装の正しさは読解と WR-01 の変異テストの副次的な確認による。必要なら人の目で、コールバックの組み直しが意図どおりかを確認してほしい。
- 新しい E2E は実時間で約70秒かかり、E2E 全体の時間が増える（今回は全体で 255秒）。

---

_Fixed: 2026-10-12_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
