---
phase: "11"
slug: "alt"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-10-01"
---

# Phase 11 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| 物理キー → fcitx5 KeyEvent（正規化）→ `SekkaState::keyEvent` → libsekka | どの keysym を渡すかで確定する文字が変わる（`d` と `D` は Vim で別コマンド） | keysym・修飾キーのビット |
| libsekka の確定・転送 → アプリ（commitString / forwardKey） | 確定と転送が二重に出る、Alt が外れる／吸われるとアプリの操作が壊れる | 確定文字列・転送キー |
| 確定 → ユーザー辞書（D-12 の学習） | Alt 経路の確定で学習が抜けると候補順が変わらない | 確定語 |
| 登録中のキー → 単語欄（`draft`）/ アプリ | 登録中の Alt＋キーが漏れると組み立て途中の語が壊れる・確定する（D-177） | 組み立て途中の語 |
| テスト → 隔離ハーネス → fcitx5 | E2E は `sekka_session` / `sekka_session_factory` 経由でだけ fcitx5 を起こす（D-43 / D-46） | D-Bus 接続 |
| UAT スクリプト → 実デスクトップ（Hyprland・実 fcitx5・`~/.config/fcitx5`） | 隔離が崩れると実 fcitx5 の設定が書き換わる | 設定ファイル |
| UAT の記録 → リポジトリ | 個人の入力や環境の情報が入りうる | ok / ng と表示のメモ |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-11-01-01 | Tampering | `SekkaState::keyEvent` が正規化後の keysym を渡し `Alt+d` が `D` になる | high | mitigate | `fcitx5-sekka/src/sekka.cpp:115-117`（Alt のみのとき `event.rawKey().sym()`）。赤の証拠 `red-evidence/11-01-task1-e2e-red.txt` run 1 / run 2（libsekka だけの段階） | closed |
| T-11-01-02 | Tampering | 確定した `d` と Alt+d の転送が二重に届く | high | mitigate | `libsekka/src/capi.rs:350-353` は `commit_alt_passthrough_char` を呼んで 1 を返すだけ（`forward_key` に触れない）。E2E `e2e/test_alt_passthrough.py` が ForwardKey 無しを assert | closed |
| T-11-01-03 | Information Disclosure | 登録中の組み立て途中の語が Alt 経路で確定される | medium | mitigate | 分岐は `dispatch_input` のみ。`would_forward_outside_registration` / `handle_registration_key` / `handle_selecting_key` の本体が `439ec88` と同一（md5 一致）。capi `keys_forwarded_outside_registration_do_nothing_during_registration`（`capi.rs:5075`） | closed |
| T-11-01-04 | Tampering | Ctrl+Alt・Super+Alt のショートカットが吸われる | medium | mitigate | `alt_only` 判定と `sekka.cpp:115`（Ctrl・Super を除外）。capi `a_printable_symbol_with_ctrl_or_super_commits_and_forwards_even_with_alt`（`capi.rs:1868`）、ctest `CtrlAltKeyIsNonCharKey`（`basic_test.cpp:349`） | closed |
| T-11-01-05 | Information Disclosure | 打った文字がログに出る | low | mitigate | `439ec88..HEAD` の libsekka / fcitx5-sekka 差分にログ出力の追加なし | closed |
| T-11-01-06 | Tampering | E2E が実デスクトップの fcitx5 / セッションバスに触れる | high | mitigate | `test_alt_passthrough.py` はプロセス起動の語（subprocess / Popen / dbus-daemon 等）を含まず、`sekka_session` / `sekka_session_factory` のみ使用。`e2e/conftest.py` / `e2e/dbus_helpers.py` は `439ec88` 以降無改変 | closed |
| T-11-01-07 | Repudiation | テストが空振りのまま緑に見える | medium | mitigate | `red-evidence/11-01-task1-e2e-red.txt`（run 1: 変更前、run 2: libsekka のみ）にノード ID 付き FAILED が残る | closed |
| T-11-01-08 | Denial of Service | Sekka 有効中は Alt を Meta として使えない | low | accept | AR-11-01 参照 | closed |
| T-11-01-SC | Tampering | npm/pip/cargo installs | low | accept | AR-11-02 参照 | closed |
| T-11-02-01 | Tampering | 確定表示中・候補ウインドウ中に確定語と Alt 付きキーが二重に届く | high | mitigate | 11-01 の分岐のまま（転送フラグ不変）。capi `alt_printable_keys_in_selection_mode_confirm_the_selected_candidate_and_are_appended`（`capi.rs:3120`）、E2E の確定表示中・候補ウインドウ中テストが ForwardKey 無しを assert | closed |
| T-11-02-02 | Tampering | Alt 経路の確定で学習が抜ける（D-12） | medium | mitigate | `context.rs:486` は `flush_last_commit` 後に追記のみ。context `commit_alt_passthrough_char_keeps_d12_learning_for_the_flushed_candidate`（`context.rs:3943`）、E2E `test_Alt印字キーで確定した候補は学習される` | closed |
| T-11-02-03 | Information Disclosure | 候補ウインドウ経由で登録中の語が出る（D-177） | medium | mitigate | 4関数の本体が `439ec88` と同一（md5 一致）。Phase 10 E2E（`test_word_registration.py:933` 登録中の Alt-a）が残存 | closed |
| T-11-02-04 | Tampering | E2E が実デスクトップに触れる | high | mitigate | T-11-01-06 と同じ証拠 | closed |
| T-11-02-05 | Repudiation | skip・未収集で緑に見える | medium | mitigate | 候補ウインドウ中の parametrize id を含むノード ID 指名（11-02-SUMMARY の verify） | closed |
| T-11-02-SC | Tampering | npm/pip/cargo installs | low | accept | AR-11-02 参照 | closed |
| T-11-03-01 | Tampering | Alt＋文字でないキーが捨てられる／制御文字で確定される | medium | mitigate | `capi.rs:355-` の D-03/D-162 経路。capi `alt_with_a_non_printable_key_commits_and_forwards_as_before` / `..._and_nothing_to_commit_is_not_consumed`、E2E `test_Altと文字でないキーは確定してからAlt付きのまま転送する`（states の Alt ビットまで assert）・`test_空のときのAltと文字でないキーは消費されない` | closed |
| T-11-03-02 | Tampering | Ctrl+Alt・Super+Alt から Alt が外れる／吸われる（D-188） | medium | mitigate | E2E `test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する`・`test_空のときのCtrlやSuperが重なったAlt印字キーは消費されない` | closed |
| T-11-03-03 | Information Disclosure | 登録中の Alt＋キーで組み立て途中の語が出る（D-177） | high | mitigate | `would_forward_outside_registration`・`handle_registration_key` の本体が `439ec88` と同一（md5 一致）。Phase 10 E2E が残存 | closed |
| T-11-03-04 | Tampering | release を消費してキー状態が崩れる | low | mitigate | E2E `test_消費したAlt印字キーを離したイベントは消費しない`（`test_alt_passthrough.py:458`）。実機は 11-D189-UAT で ok | closed |
| T-11-03-05 | Tampering | E2E が実デスクトップに触れる | high | mitigate | T-11-01-06 と同じ証拠 | closed |
| T-11-03-06 | Repudiation | 3層ゲートの一部が skip・未収集で緑に見える | medium | mitigate | ノード ID 指名 grep と pytest 要約行の確認（11-03-SUMMARY の verify） | closed |
| T-11-03-SC | Tampering | npm/pip/cargo installs | low | accept | AR-11-02 参照 | closed |
| T-11-04-01 | Information Disclosure | 登録中の Alt＋キーで組み立て途中の語が出る（D-177） | high | mitigate | 本体同一（md5 一致）に加え、E2E `test_登録中のAlt印字キーは何もせず登録した語の確定表示ではAltを外して連結する`（`test_alt_passthrough.py:487`、Alt の4キー後に CommitString / ForwardKey 無し・候補先頭不変） | closed |
| T-11-04-02 | Tampering | E2E が実デスクトップに触れる | high | mitigate | 上記テストは `sekka_session_factory` のみで起動。共通ヘルパー無改変 | closed |
| T-11-04-03 | Repudiation | skip・未収集で緑に見える | medium | mitigate | 31ケースのノード ID 指名と PASSED 数・FAILED/ERROR 無しの確認（11-04-SUMMARY の verify） | closed |
| T-11-04-SC | Tampering | npm/pip/cargo installs | low | accept | AR-11-02 参照 | closed |
| T-11-05-01 | Tampering | 隔離していない fcitx5 が `~/.config/fcitx5` を書き換える | high | mitigate | Phase 9 の `uat/` スクリプトのみ使用（`start.sh:19` 実 fcitx5 稼働で ABORT、`start.sh:43-47` HOME/XDG を隔離、`start.sh:55` servicedir 無しの dbus-daemon、`SEKKA_UAT_DIR=/tmp/sekka-uat-p11`）。executor は setup.sh のみ実行（`11-D189-UAT.md:24`） | closed |
| T-11-05-02 | Tampering | 検証アプリが実 fcitx5 側に繋がる | medium | mitigate | `app.sh:32` が隔離 fcitx5 の `/proc/<pid>/exe` を確認し `env -i` で隔離環境のみ渡す（`app.sh:39-58`）。手順は実 fcitx5 停止 → start.sh → app.sh | closed |
| T-11-05-03 | Information Disclosure | UAT 記録に私的な入力が入る | low | accept | AR-11-03 参照 | closed |
| T-11-05-04 | Tampering | 事前確認で Hyprland の設定を書き換える | low | mitigate | 事前確認は `hyprctl binds` の読み取りのみ（`11-D189-UAT.md:32-35`、「Hyprland の設定は変えない」） | closed |
| T-11-05-SC | Tampering | npm/pip/cargo installs | low | accept | AR-11-02 参照 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-11-01 | T-11-01-08 | Alt 素通しは常時有効（案X）。設定トグルはモードを一つ作ることになるため設けない。Sekka 有効中は Alt を Meta として使えない代償を承知で採る（`.planning/PROJECT.md:51`）。Ctrl / Super が重なるショートカットと文字でないキーは従来どおり届く（D-187 / D-188） | user（PROJECT.md の決定） | 2026-10-01 |
| AR-11-02 | T-11-01-SC, T-11-02-SC, T-11-03-SC, T-11-04-SC, T-11-05-SC | 新しいパッケージを入れない（11-RESEARCH.md `## Package Legitimacy Audit`: 対象なし） | plan（11-01〜11-05） | 2026-10-01 |
| AR-11-03 | T-11-05-03 | 打鍵は確認表の固定の例（`line 001` のファイル、かんじ・にほんご）のみで、記録は ok / ng と見えた表示だけ | plan（11-05） | 2026-10-01 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-10-01 | 31 | 31 | 0 | /gsd-secure-phase（orchestrator、ASVS L1 grep 検証。register_authored_at_plan_time かつ threats_open 0 のため auditor は短絡） |

## Security Audit 2026-10-01
| Metric | Count |
|--------|-------|
| Threats found | 31 |
| Closed | 31 |
| Open | 0 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-10-01
