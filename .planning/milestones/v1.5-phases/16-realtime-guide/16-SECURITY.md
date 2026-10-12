---
phase: "16"
slug: "realtime-guide"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-12"
---

# Phase 16 — Security

> フェーズごとのセキュリティの約束：脅威の登録簿、受容したリスク、監査の記録。
> 登録簿は 16-01〜16-04 の各 PLAN の `<threat_model>`（計画時に作成）を合わせたもの。ASVS L1、block_on: high。

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| fcitx5 → `sekka_context_trigger`／`process_key_event`（Ctrl-G）／`reset` → `SekkaContext` | 既存の入口に期限を書く・消す行を足すだけ | 打鍵・フォーカスの変化 |
| `SekkaContext` → `sekka_context_get_guide` → C++ `std::string` → auxUp | 入力の中身を含む文字列が C ABI を越えて画面へ出る | 機微（入力内容） |
| `sekka_context_guide_remaining_ms` → C++ のタイマー | 整数1つが C ABI を越える。溢れ・負値がタイマーを壊しうる | 待ち時間 |
| fcitx5 の event loop → `SekkaState` のタイマーのコールバック | IC の寿命の外から呼ばれうる | `this` |
| README → 利用者 | 書いた挙動が実装と違うと誤った操作をする | 手順 |
| E2E・UAT → 隔離 fcitx5（UAT は実 Hyprland にだけ接続） | 実デスクトップの fcitx5・設定からの隔離 | 実環境の設定・辞書 |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-16-01-01 | Information Disclosure | ガイド（入力の中身）がログに出る | medium | mitigate | `git diff db987d8..HEAD -- libsekka/src fcitx5-sekka/src` の追加行に `println`・`eprintln`・`FCITX_*` ログ・`std::cout/cerr` は 0 件（2026-10-12） | closed |
| T-16-01-02 | Denial of Service | `sekka_context_get_guide` の panic が FFI を越える | low | mitigate | `capi.rs:1433` で NULL ctx を先に返し、`:1437` `catch_unwind(AssertUnwindSafe(..))` | closed |
| T-16-01-03 | Tampering / DoS | C++ の二重解放・解放漏れ・NULL の `std::string` 化 | low | mitigate | 受け取りは `sekka.h:113` `guideAuxUpText` の1か所、NULL は空の `Text`、`sekka_free_string` は1回（`:119`）。ctest `AuxUpTextIsEmptyForNull…` | closed |
| T-16-01-04 | Tampering（整合性） | `guide_text_at` が状態を書き換える | medium | mitigate | `context.rs:1051` は `&self`、`guide_leaves_the_buffer_and_the_next_conversion_unchanged`（`:2324`）と `guide_matches_the_ctrl_j_first_candidate_for_every_input_shape`（`:2292`） | closed |
| T-16-01-05 | Denial of Service | `strip_prefix('/')` が UTF-8 の途中を割る | low | accept | 受容（AR-16-01） | closed |
| T-16-01-06, T-16-02-06, T-16-03-07 | Tampering（環境） | E2E が実デスクトップの fcitx5 に触れる | medium | mitigate | `e2e/test_realtime_guide.py` は `sekka_session_factory(dict_path=guide_dict_db)` のみ（15行）、`e2e/conftest.py`・`dbus_helpers.py` は `db987d8` から無変更 | closed |
| T-16-02-01 | Tampering（整合性） | Ctrl-G のフックで既存の確定・転送・取消が変わる | medium | mitigate | `capi.rs:737` `stop_guide()` を呼ぶだけで return しない。E2E `test_バッファがあるときのCtrlGは確定と転送を変えずにガイドを止める` ほか3本 | closed |
| T-16-02-02 | Denial of Service | 残り時間の溢れ・panic、C++ の µs 換算の溢れ | low | mitigate | `capi.rs:1457` NULL→0、`catch_unwind`、`:1466` `c_int::MAX - 1` で頭打ち。`sekka.h:130` `guideTimerDelayUsec` は `uint64_t` で掛ける。ctest `TimerDelayIsZeroWhenClosed…` | closed |
| T-16-02-03 | Information Disclosure | フォーカス喪失時に別ウインドウへ確定される | medium | mitigate | `ClientUnfocusCommit` を立てた E2E `test_フォーカス喪失でガイドが止まる`（`test_realtime_guide.py:531`） | closed |
| T-16-02-04 | Tampering | 窓や時計を変える隠し設定が攻撃面になる | low | mitigate | 追加行に `env::var`・`getenv` は 0 件。窓は `context.rs` の定数 `GUIDE_WINDOW` のみ（設定・C ABI に出ない） | closed |
| T-16-02-05 | Tampering / DoS | 統合テストの `unsafe` の二重解放 | low | mitigate | `tests/realtime_guide.rs:192-193` の `Drop` が `sekka_context_free` → `sekka_free_dictionary` を1回ずつ | closed |
| T-16-03-01 | DoS / EoP | IC 破棄後にタイマーのコールバックが `this` に触れる | medium | mitigate | `sekka.cpp:67-70` `~SekkaState()` の最初の文で `guideTimer_.reset()` | closed |
| T-16-03-02 | Denial of Service | コールバックが `false` を返す・自分を破棄する・250ms 遅れる | low | mitigate | `sekka.cpp:320-341` accuracy 1µs、コールバックは常に `return true`、破棄は次の `syncGuideTimer()` | closed |
| T-16-03-03 | Tampering（整合性） | 登録中の期限切れで登録パネルが描き直される | medium | mitigate | `sekka.cpp:237-238` 登録中は `guideShown_ = false;` の後に `updateRegistrationPanel()`。UAT M8 ok | closed |
| T-16-03-04 | Tampering（整合性） | C++ に30秒や独自の時刻比較を書き期限が2か所になる | low | mitigate | `fcitx5-sekka/src` の追加行に30秒の定数は無い（30秒は `context.rs` の `GUIDE_WINDOW` だけ）。待ち時間は `sekka_context_guide_remaining_ms` から | closed |
| T-16-03-05 | Information Disclosure | ガイドやタイマー発火がログに出る | low | mitigate | T-16-01-01 と同じ確認 | closed |
| T-16-03-06 | Repudiation（文書の誤り） | README が実装と違う挙動を書く | low | mitigate | `fcitx5-sekka/README.md`（英語版も）の `/` 区切り・ガイドの段落は 16-VERIFICATION で実装と照合済み | closed |
| T-16-04-01 | Tampering（環境） | UAT が実 fcitx5 の設定に触れる | medium | mitigate | `16-UAT.md:30-34`: `/proc/*/exe` で判定、`env -i` で隔離環境変数だけ、executor は `setup.sh --reset` のみ、`systemctl` は利用者が実行 | closed |
| T-16-04-02 | Repudiation | 確認表の結果がユーザーの返答と違う | low | mitigate | `16-UAT.md` は `status: complete`、M1〜M8 ok・判定 PASS をユーザーの返答のまま記録（16-04-SUMMARY） | closed |
| T-16-04-03 | Denial of Service | 実 fcitx5 を止めたまま戻し忘れる | low | mitigate | 手順の最後に `systemctl --user start …`、16-04 Task 3 で `/proc/*/exe` により稼働を確認（16-04-SUMMARY） | closed |
| T-16-01-SC, T-16-02-SC, T-16-03-SC, T-16-04-SC | Tampering | npm/pip/cargo installs | low | accept | 受容（AR-16-02） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-16-01 | T-16-01-05 | `strip_prefix` は文字境界でしか外さず panic しない。`/` は ASCII 1バイト | 計画時（16-01-PLAN）、監査で再確認 | 2026-10-12 |
| AR-16-02 | T-16-01-SC 〜 T-16-04-SC | 新しいパッケージを入れていない（`libsekka/Cargo.toml`・`Cargo.lock`・`flake.nix`・`flake.lock` は `db987d8` から差分 0、ctest は既存の GoogleTest、E2E は既存の `jeepney`・`pytest`） | 計画時（各 PLAN）、監査で再確認 | 2026-10-12 |

*Accepted risks do not resurface in future audit runs.*

参考（非ブロッキング、16-REVIEW の INFO）：IN-03（`extend_guide_at`・`GUIDE_WINDOW` が `pub`）はクレート外から窓を注入する口が Rust の API として見えるだけで、C ABI・設定には出ない。研究 A2（Ctrl+Alt+G で窓が閉じない）は機能の扱いで、攻撃面ではない。

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-12 | 29 | 29 | 0 | orchestrator（/gsd-secure-phase 16、L1 grep 深度。計画時の登録簿・ASVS L1・threats_open 0 のため auditor は短絡規則で省略。直前の3層ゲート（HEAD `a73af26`）は `cargo test` 452+21+14+3+18・`ctest` 85/85・`pytest` 230 passed + 1 xfailed、16-VERIFICATION は passed 5/5、16-UAT は PASS） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-12
