---
gsd_state_version: "1.0"
current_phase: "01.2"
current_phase_name: 選び直しの実現方式を再設計
status: planning
stopped_at: Phase 01.1 complete, ready to plan Phase 01.2
last_updated: "2026-09-20T11:11:26.996Z"
last_activity: 2026-09-20
last_activity_desc: Phase 01.1 complete, transitioned to Phase 01.2
state_head: 24fb19f3c55d3bf193ed7ab37305dfcac5f0a8a9
progress:
  total_phases: 7
  completed_phases: 3
  total_plans: 10
  completed_plans: 10
  percent: 43
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-09-19)

**Core value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。
**Current focus:** Phase 01.2 — 選び直しの実現方式を再設計 (INSERTED)

## Current Position

Phase: 01.2 — 選び直しの実現方式を再設計
Plan: Not started
Status: Ready to plan
Last activity: 2026-09-20 — Phase 01.1 complete, transitioned to Phase 01.2

Progress: [████░░░░░░] 43% (2/7 phases complete; Phase 1.2 以降のplan数は未確定)

Phase 01.1 は 5/5 plans 完了。実機 UAT（3 passed / 3 issues）のうち候補まわりの 2 件は
01.1-05 で修正・実機確認済み。残る G-01.1-2 / G-01.1-4 は D-08 の設計そのものに
帰着するため Phase 1.2 へ移管した（01.1-VERIFICATION.md の Acknowledged Gaps）。

## Performance Metrics

**Velocity:**

- Total plans completed: 10
- Average duration: N/A (本ロードマップ配下ではまだplan実行なし)
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1. 実装済みベースライン | 0 (pre-existing) | - | - |
| 01.2 | 5 | - | - |
| 01.1 | 5 | - | - |

**Recent Trend:**

- Last 5 plans: N/A
- Trend: N/A (未開始)

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01.1 P01 | N/A (continuation) | 2 tasks | 8 files |
| Phase 01.1 P04 | 6 min | 2 tasks | 2 files |
| Phase 01.1 P02 | 15min | 3 tasks | 3 files |
| Phase 01.1 P03 | 5min | 3 tasks | 6 files |
| Phase 01.1 P05 | 55min | 2 tasks | 1 files |
| Phase 01.2 P01 | N/A(2 sessions) | 2 tasks | 4 files |
| Phase 01.2 P05 | 2min | 2 tasks | 5 files |
| Phase 01.2 P02 | N/A | 2 tasks | 5 files |
| Phase 01.2 P03 | N/A | 2 tasks | 2 files |
| Phase 01.2 P04 | single-session | 3 tasks | 6 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Ingest]: 本milestoneでは新規機能を追加せず、既存実装（001-fcitx5-sekka-impl、全52タスク完了）の実機検証と不具合修正に専念する（ユーザー指定）
- [Ingest]: sled（辞書KVS）/strsim（Jaro-Winkler）/cbindgen+cargo-c（C ABI）/C++20の技術選定はすでに確定済み。実機検証待ち（Pending）
- [Phase 01.1]: ConversionStateは3値のまま変更せず、last_commit: Option<LastCommit>フィールドで「確定直後」の一時的な条件を表現した — 4値化は状態遷移表が複雑化するため、3値+キャッシュの方がresetで一箇所クリアするだけで無効化ロジックが単純になる（RESEARCH.md推奨設計）
- [Phase 01.1]: reset()はsekka_context_resetの前にsekka_context_confirm_candidateとcheckAndCommitを呼び、選び直し中の選択候補を確定してから状態を消す — 選び直し中は確定語をアプリから削除済みなので、フォーカス移動・IME切替で黙って状態を消すと語が失われる（D-08）
- [Phase 01.1]: spec.mdの「候補の構成と並び」小節はFR-002直後に新設した（PLAN.mdの指定どおり）
- [Phase 01.1]: REQUIREMENTS.mdはshared-idゲートに従い、両方の宣言元プラン（01.1-01/01.1-04）が完了したFR-001のみをこのプランでcomplete化した。FR-002/003/014は01.1-02・01.1-03の完了待ち
- [Phase 01.1]: 候補の並びはモード別group_rankを最優先キーにし、頻度・スコアはグループ内でのみ比較する（学習頻度がグループを越えて候補を繰り上げない、D-07）
- [Phase 01.1]: TDDのRED-evidenceチェッカーがNode/TAP形式専用のため、cargo test出力をTAP互換形式へ変換するスクリプトで検証した（分類ロジック自体はランタイム非依存）
- [Phase 01.1]: [Phase 01.1-03]: commit_raw_romaji/backspaceはどちらも、確定・削除が成立しない場合でも先にlast_commitをNoneにしてからfalseを返す設計にした — バッファが空の非文字キー（右矢印など）でもD-06どおり直前確定が無効化されるようにするため
- [Phase 01.1]: [Phase 01.1-03]: 選び直し中の「その他のキー」処理はhandle_selecting_keyの外（process_key_event側）に置き、confirm()してから同じキーをdispatch_inputへ再ディスパッチする単一ロジックにした — RESEARCH.md Open Question 1 / A2の推奨に沿い、handle_selecting_keyはD-09の明示的キー表の判定だけに専念させるため
- [Phase 01.1]: Split G-01.1-6a (dedup) and G-01.1-6b (okuri-ari key construction) fixes into two atomic commits in the same function, verifying RED independently for each before implementing
- [Phase 01.1]: Verified C++/ctest leg against this worktree's own .sekka-prefix, overriding ambient PKG_CONFIG_PATH which pointed at the main worktree's process-locked prefix
- [Phase 01.2]: Ctrl-Jはcommitted_outputを出さずpreeditに第1候補を置くだけにし、実コミットは次のキーのflush_last_commit()が1回だけ行う（D-08改/D-10/D-12）
- [Phase 01.2]: 旧削除経路の不活性化を生成点（begin_reselect）と呼び出し点（keyEvent）の両方で行い、記号の完全撤去は01.2-05に委譲する2段階アプローチを採用（D-18第1段）
- [Phase 01.2]: 実機観察でSekkaEngine::reset()は0/33回しか呼ばれないことが判明。D-14/D-15の分岐はreset()ではなくdeactivate()のevent.type()（4100=FocusOut/4106=SwitchInputMethod）一本に置くべきと01.2-02へ申し送り
- [Phase 01.2]: SC3（フォーカス移動時の文字混入防止）は現時点でNG。原因はG-01.1-4（fcitx5 waylandim-v2の上流バグ）でありD-14未実装の中間状態として想定内。機能縮退案への退避は行わず01.2-02で解消する方針
- [Phase 01.2]: D-18の記号完全撤去をC++→Rustの2段撤去順序で実施し、各段でcargo cinstall→cmake --build→ctestのフルパイプライン検証を必須にしてリンク破壊を機械的に防いだ（01.2-05）
- [Phase 01.2]: D-14/D-15の分岐先をSekkaEngine::deactivate()一本に置き、実機で死にコードになると判明したreset()には置かなかった
- [Phase 01.2]: commitPendingOnDeactivateを否定リストでなく許可リストで実装し、未知のEventTypeが自動的に安全側（コミットしない）へ落ちるようにした
- [Phase 01.2]: SekkaState::reset()の引数なしオーバーロードを残さず、シグネチャ変更で全呼び出し元にcommitPendingの明示を強制した
- [Phase 01.2]: [Phase 01.2]: convert_and_stageの不変条件debug_assert!をRED評価で検証したところ、last_commit代入がromaji_buffer.clear()より前に行われる順序バグ（Pitfall 2）を実際に検出し、mem::takeによる早期クリアへ修正した
- [Phase 01.2]: [Phase 01.2]: capi.rsの確定表示状態キー種別テスト8件はRED評価で実装変更なしに全件成功した。01.2-01のdispatch_input単一フラッシュ点設計がPitfall1をすでに解消済みであることをUnexpected Green調査で確認した
- [Phase 01.2]: data-model.md/contracts/libsekka-capi.md/spec.mdを遅延コミット(D-08改)の状態機械に一致させ、確定表示状態を明示した
- [Phase 01.2]: 01.1-CONTEXT.mdにD-08→D-08改の改訂結末を追記し、REQUIREMENTS.mdのFR-001/FR-003説明文をspec.mdと同期した（SC5）
- [Phase 01.2]: cbindgen.tomlの[fn]prefix誤設定による生成ヘッダ非コンパイル問題を発見し、設定修正はfiles_modified外のため契約書と.planning/WINDOWS.mdへの記録に留めた

### Pending Todos

None yet.

### Blockers/Concerns

- [CONCERNS.md]: `sekka_context_save_dictionaries()`が未実装のno-opスタブ（常に0を返すのみ、実際にはディスクへ保存しない）— Phase 4で要修正
- [CONCERNS.md]: `sekka_context_set_trigger_key()` / `sekka_context_set_fuzzy_threshold()`が未実装スタブ — Phase 5で要修正
- [CONCERNS.md]: 選び直しが「確定済み文字列をアプリから取り返す」ことに依存しており（D-08）、fcitx5 移植ではその手段が確実でない — Phase 1.2 で再設計
- [Context]: 実機検証はユーザーの実デスクトップfcitx5（Hyprland/Wayland常駐）に影響を与えないよう、隔離dbus-daemon＋専用HOME/XDG_*環境で実施すること。`dbus-run-session`はDBusサービス自動起動により実デスクトップのfcitx5設定を書き換えた実績があるため使用禁止

### Roadmap Evolution

- Phase 1.1 inserted after Phase 1: 操作モデルを本家Sekka準拠に変更（Phase 2 discuss で spec.md と本家の乖離が判明） (URGENT)
- Phase 1.2 inserted after Phase 1.1 (2026-09-20): 選び直しの実現方式を再設計。実機 UAT の 4 gap のうち 2 件が決定 D-08（確定済みをアプリから取り返して選び直す）に帰着し、対症療法では同じ種類の不具合が出続けると判断したため (URGENT)

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| Gap | G-01.1-2 — SurroundingText 非対応アプリで BackSpace フォールバックが効かず確定語が消えない | Phase 1.2 へ移管 | 2026-09-20 | 現行 |
| Gap | G-01.1-4 — 選び直し中のフォーカス移動で候補がフォーカス先ウィンドウへ着弾 | Phase 1.2 へ移管 | 2026-09-20 | 現行 |
| Plan | 01.1-06-PLAN.md — BackSpace フォールバックの対症療法 | 破棄（Phase 1.2 に置き換え） | 2026-09-20 | 現行 |
| Upstream | fcitx5 の `WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を破棄する件の報告 | 未着手 | 2026-09-20 | 現行 |

## Session Continuity

Last session: 2026-09-20T07:48:21.289Z
Stopped at: Phase 01.1 complete, ready to plan Phase 01.2
Resume file: None
