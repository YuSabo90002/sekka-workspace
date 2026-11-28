# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 置き場所 — SandS と sticky shift の判断は libsekka のキーの解釈の層に置き、fcitx5-sekka は押し・離しと設定を渡すだけにする（INTENT Scope: in・Scope: out、ユーザーの裁定「Q1: A（libsekka）」、憲章の責務表）
- 判断の材料 — 押しと離しの順だけで決め、タイムアウトも時計も使わない。Shift を掛けるのは英字 a–z だけ（INTENT Scope: out・E2・Constraints、「Q2: おすすめ案のとおり（タイムアウト無し、英字のみ Shift）」）
- sticky shift のキー — 既定の候補は `;`（本家 `emacs/sekka.el:228`）。設定で変えられ、空なら OFF。印字できる記号だけを受け付ける（INTENT SC3・SC5・E13、「Q3: A（; ・設定で変更可）」）
- 既定 — 両方 OFF。OFF のときは今と同じ挙動（INTENT SC4・N5、「Q4: A（両方とも設定で ON/OFF、既定 OFF）」）
- 端の挙動 — E1〜E15 は INTENT の Edge coverage の Detail のとおり（「端のケース: 全部おすすめ」）
- 既存の C ABI — `sekka_context_process_key_event` には既に `is_release` 引数があり（`libsekka/src/capi.rs:839-851`）、今は無視している。fcitx5-sekka は離しを捨て（`fcitx5-sekka/src/sekka.cpp:82`）、Shift の修飾ビットを渡していない（`sekka.cpp:98-107`）。libsekka の修飾キーの判定はすべて Ctrl・Alt・Super のビット演算で、Shift のビットは見ていない（`capi.rs` の `MOD_CTRL`・`MOD_ALT`・`MOD_SUPER`）。設定を libsekka に渡す関数は無い。fcitx5-sekka は libsekka の C ABI を `fcitx5-sekka/src/sekka.h:34` 以降に手で宣言している（evidence-codebase.md）
- 変換キー — `TriggerKey` の判定は fcitx5-sekka が libsekka に渡す前に行い、一致すれば `sekka_context_trigger` を呼ぶ（`sekka.cpp:145-156`、D-108/D-111）。Space も変換キーにできる
- E2E — 隔離ハーネスの `process_key` は離しを送れる（`e2e/dbus_helpers.py:119-131` の `is_release`）。設定は `get_config`・`set_config`（`dbus_helpers.py:151-194`、`e2e/test_config_trigger_key.py` と同じ方法）
- 検証の安全・言語・project Verify — M009 と同じ（INTENT Constraints・N2）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が libsekka の状態と C ABI（`sekka_context_set_key_options` と `is_release` の解釈）を Rust の単体テスト付きで入れ、T002 が fcitx5-sekka から離し・Shift のビット・設定を渡し、E2E と README で SC1〜SC7 を確かめる。
- **Pitfalls → tasks**: 変換キーに Space を設定しているときに fcitx5-sekka が Space を `sekka_context_trigger` に先に回してしまい SandS が効かない → T002（SandS が ON の間は修飾なしの Space を変換キーの判定より前に libsekka へ回す）と T001（離したときの変換を libsekka が行う）。離しを渡すようになって OFF のときの挙動が変わる → T001（OFF のときの離しは常に 0 を返し状態を変えない）・T002（既存の E2E を全部通す）。デバッグ用のログがキーロガーになる → T001・T002（N1・N3・N4）。

## User rulings

- 「Q1: A（libsekka）／Q2: おすすめ案のとおり（タイムアウト無し、英字のみ Shift）／Q3: A（; ・設定で変更可）／Q4: A（両方とも設定で ON/OFF、既定 OFF）／#7 accept-drift, #8 accept-drift」（2026-11-28、define）
- 「端のケース: 全部おすすめ、N1: judgment、前提: むしろ、ゲームで遊ぶ時など無効化しないといけないシチュエーションが容易に想像できるので、IMを無効にすることによってSandSなどを無効化できた方が取り回しが良いだろう」（2026-11-28、define）
- 「approve」（2026-11-28、define の INTENT 承認）

## Still unknown

- なし
