---
phase: 16-realtime-guide
reviewed: 2026-10-12T00:00:00Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - e2e/test_realtime_guide.py
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/guide_test.cpp
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/tests/realtime_guide.rs
findings:
  critical: 0
  warning: 2
  info: 5
  total: 7
status: issues_found
---

# Phase 16: コードレビュー報告

**Reviewed:** 2026-10-12
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

リアルタイムガイドの実装（libsekka 側の期限管理と `guide_text_at`、C ABI 2関数、`SekkaState` の auxUp 表示と1回きりタイマー、README、Rust／ctest／E2E のテスト）を、`diff_base` からの差分と周辺コードを読んで確認した。

実装本体に、出荷を止めるべき誤動作（BLOCKER）は見つからなかった。確認した点は次のとおり。

- `guide_text_at` は `&self` で `build_candidate_list_for` を通すだけで、バッファ・状態・学習を変えない。保留 `/` を1回だけ外す処理も `convert_and_stage` と一致している。
- `sekka_context_trigger` の `extend_guide` は、登録中の分岐より前、`forward_key = false` の直後に置かれている。消費の有無に依らず窓が延びる（D-230）。
- Ctrl-G の停止は `is_registering` の分岐より前にあり、全状態で効く。修飾キーの条件は既存の取消（Alt／Super なし）と同じ。
- `sekka_context_reset` 経由で窓が閉じる。`SekkaState::reset` が最後にタイマーを同期する。
- `guide_remaining_ms` は上限を切ってから +1 するのでオーバーフローしない。タイマーの待ちは `uint64_t` で計算される。
- 期限直前の競合（RESEARCH Pitfall 10）は、`usec == 0 && guideShown_` の再描画で閉じている。
- ガイドの文字列はログに出ていない（D-102／D-105）。

残る指摘は、テストが退行を検出できない箇所（WARNING 2件）と、堅牢性・保守性の軽微な点（INFO 5件）である。

## Warnings

### WR-01: タイマーの「組み直し」経路を固定する自動テストが無い

**File:** `fcitx5-sekka/src/sekka.cpp:313-319`（`syncGuideTimer` の `guideTimer_` が既にある場合）、`e2e/test_realtime_guide.py:625-662`
**Issue:** コミットされた E2E でタイマーを通るのは `test_最後のCtrlJから30秒の時点で打鍵なしにガイドが消える` の1本だけで、これは「Ctrl-J を1回押し、新規作成したタイマーが30秒で鳴る」経路しか通らない。次の2つの経路は、実装としては存在するが（`setTime` ＋ `setOneShot()`）、どのテストにも通っていない。

1. 窓が開いている間の再度の Ctrl-J で、既存のタイマーを30秒後へ動かす経路。ここが壊れる（`setTime` を呼ばなくなる、または時刻の基準を誤る）と、タイマーは最初の Ctrl-J から30秒で鳴る。その時点では libsekka はまだガイドを返すので、コールバックはガイドを描き直すだけで、1回きりのタイマーは使い切られる。結果として、本当の期限が過ぎてもガイドが次の打鍵まで画面に残る（GUIDE-02 違反）。
2. 発火済み（無効状態）のタイマーを、次の Ctrl-J で再武装する経路。「30秒待ってからもう一度 Ctrl-J を押す」は窓を開き直す最も普通の使い方である。RESEARCH には scratch での実測（3秒窓）が書かれているが、その確認はリポジトリのテストに入っていない。

D-230 の時間側の延長は Rust の単体テスト（注入した時計）で固定されているが、C++ のタイマーが追従することは固定されていない。31秒の E2E は D-233 で「1本だけ」と決めた制約があるため、増やすなら別の手段が要る。
**Fix:** 実時間を使わずに固定する手段を足す。たとえば次のどちらか。

- `syncGuideTimer` の組み直しを、`guideTimerDelayUsec` と同様に純粋関数に切り出し（「既存のタイマーがあるか」「残りが0か」から、作る／動かす／捨てる／何もしないを返す）、ctest で表にして固定する。
- E2E に、31秒テストの前半を共用する形で「25秒の時点で Ctrl-J → 最初の Ctrl-J から30秒の時点では消えず、2回目から30秒の時点で消える」を足す（`@pytest.mark.slow` で、既存の31秒テストの待ち時間を共有できるなら増分は小さい）。

### WR-02: 分岐の見かけは違っても、主張どおりの退行を検出できないアサーションが2つある

**File:** `libsekka/src/context.rs:2242`、`e2e/test_realtime_guide.py:531-561`
**Issue:**

1. `guide_is_hidden_while_registering_at_every_step` の `ctx.active().guide_text_at(at)`（"inner step"、"innermost step"）は、内側の `SekkaContext` が `SekkaContext::new()` で作られて `guide_deadline` が常に `None` なので、`guide_remaining_at(..)?` で必ず `None` を返し、登録のガードを消しても通る。外側の `ctx.guide_text_at` の2つは `registration.is_some()` を実際に試しているので有効だが、「内側の段でも出さない」という主張を支えるアサーションにはなっていない（本番で内側に対して `guide_text_at` を呼ぶ箇所も無い）。
2. `test_フォーカス喪失でガイドが止まる` は `FocusOut` → `FocusIn` → `Eigo` の順で、`FocusIn` も `SekkaEngine::activate` から `state->reset(false)` を呼んで窓を閉じる（`sekka.cpp` の `activate`）。そのため `deactivate`（FocusOut）側の reset がガイドを閉じなくなっても、このテストは通る。GUIDE-03 の「フォーカス喪失で止める」を単独では固定していない。

**Fix:**

1. 内側の段のアサーションを、意味のある形に置き換えるか、外側の段だけに絞って「内側の段は窓を持たない」ことを `guide_remaining_at(..) == None` で明示する。
2. FocusOut の直後（FocusIn の前）に、ガイドが消えたことを直接見る。たとえば FocusOut の戻りの `UpdateClientSideUI` の auxUp が `""` であることを `_aux(step) == ""` で確かめる（`SekkaState::reset` は `inputPanel().reset()` と `updateUserInterface` を呼ぶので信号が出る）。

## Info

### IN-01: タイマーのコールバックが期限を再確認せず、早い発火で使い切られる

**File:** `fcitx5-sekka/src/sekka.cpp:325-332`
**Issue:** コールバックは `guideShown_` のときに `updatePreedit()` を呼ぶだけで、窓が本当に閉じたかを見ない。libsekka の時計とタイマーの時計は同じ CLOCK_MONOTONIC で、残りは切り上げ＋1ms なので、通常は期限の後に鳴る。ただし何らかの理由で早く鳴った場合（残りが正のまま `updatePreedit()` が再びガイドを描く）、1回きりのタイマーは使い切られ、ガイドは次の打鍵まで残る。RESEARCH は「コールバックの中で自分を `reset()` しない」ことを理由に同期を避けているが、`reset()` を伴わない `setTime` ＋ `setOneShot()` だけならコールバックの中でも安全に呼べる。
**Fix:** `updatePreedit()` の直後に `sekka_context_guide_remaining_ms(ctx_)` を見て、正なら `guideTimer_->setTime(now(CLOCK_MONOTONIC) + guideTimerDelayUsec(rem))` と `setOneShot()` で組み直す。優先度は低い。

### IN-02: `guide_remaining_ms` の「切り上げ」が実際は常に +1ms で、ドキュメントと単体テストが合っていない

**File:** `libsekka/src/capi.rs:1467`（と、`1421-1424` の doc コメント）
**Issue:** `as_millis()` は切り捨てなので「切り上げ」のために +1 している。残りがちょうど整数ミリ秒のときは本来の値より1大きくなる。実害は無い（遅い側に最大1ms）が、doc は "Rounded up" としか書いていない。また、この丸めを直接固定するテストが無い（Rust の統合テストと ctest は `> 29_000 && <= 30_001` の範囲確認だけ）。
**Fix:** doc に「常に 1ms 余分に待つ（発火が期限より前にならないことを優先）」と書く。固定したいなら、`guide_remaining_at` の戻り値（`Duration`）から C ABI の値を作る部分を小さな関数に切り出して、`500µs → 1`、`30s → 30001` を単体テストにする。

### IN-03: 窓の注入口が `pub` で、「C ABI にも設定にも出さない」という doc と食い違う

**File:** `libsekka/src/context.rs:1020`（`extend_guide_at`）、`context.rs:337`（`GUIDE_WINDOW`）
**Issue:** doc には「テストのために時計を引数にしただけで、C ABI にも設定にも出さない（D-233）」とあるが、`extend_guide_at` はクレートの外から呼べる `pub` である。C ABI には出ていないので利用者向けの設定にはならないが、ライブラリの公開 API としては時計の差し替え口が見えている。
**Fix:** `pub(crate)` にする（テストはクレート内の `mod tests` からだけ使っている）。`GUIDE_WINDOW` も同様に `pub(crate)` で足りる。

### IN-04: GUIDE-05 の E2E が壁時計の最大値に固定の閾値をかけている

**File:** `e2e/test_realtime_guide.py:59, 733-737`
**Issue:** 最大値（`max_ms`）が 100ms 未満であることを、1語あたり 10×(7〜19) 回の標本に対して要求している。最大値は GC・他プロセス・CI の負荷で1回跳ねるだけで落ちるので、機能の退行ではない失敗を作りうる。`test_full_dict_latency.py` の SC-001 と予算をそろえた意図は分かるが、あちらの扱い（中央値か最大値か、`record_only` か）と同じかを確かめたい。
**Fix:** 合否に使うのは中央値に絞り、最大値は記録だけにするか、最大値には外れ値を許す余裕（たとえば上位1件を除く）を持たせる。

### IN-05: コード中に、プランの番号への参照が残っている

**File:** `fcitx5-sekka/test/guide_test.cpp:23`、`fcitx5-sekka/src/sekka.h:129`
**Issue:** "the 31-second test of plan 16-03"、"(Phase 16, plan 03) is its caller" は、計画の文書が移動・整理されると読み手が辿れなくなる参照で、コードの説明としても意味が薄い。後者は `syncGuideTimer()` を名指しすれば足りる。
**Fix:** 前者は `e2e/test_realtime_guide.py` のテスト名で参照し、後者は「呼び出し元は `SekkaState::syncGuideTimer()`」とだけ書く。

---

_Reviewed: 2026-10-12_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
