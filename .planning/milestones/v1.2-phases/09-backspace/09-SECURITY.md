---
phase: "09"
slug: "backspace"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-27"
---

# Phase 09 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| 隔離 fcitx5 → 実 Hyprland（実 Wayland コンポジタ） | 隔離 fcitx5 が実コンポジタの input-method-v2 を1クライアント占有で取る。実 fcitx5 と奪い合いになりうる | キーイベント・確定文字列（UAT の打鍵列のみ） |
| UAT スクリプト → 実 HOME / 実セッションバス | 環境変数の隔離が漏れると実デスクトップの fcitx5 設定や実セッションバスに触れる | fcitx5 設定ファイル |
| 実機ログ → リポジトリ | ログ抜粋を `.planning/` にコミットする | Wayland プロトコル行・key_trace 行（低感度） |
| キーイベント → `dispatch_input` / `handle_selecting_key` | keysym の分類と BackSpace の扱いで、アプリへ文字が届くか消えるか漏れるかが決まる | keysym・修飾・確定文字列 |
| libsekka の状態 → ユーザー辞書の学習 | BackSpace で戻した語を学習すると、選んでいない語が上に来る | 学習頻度（ローカル、低感度） |
| テスト → 隔離ハーネス → fcitx5 | E2E は `sekka_session` 経由でだけ fcitx5 を起こす（D-43 / D-46） | テスト用ミニ辞書・DBus（隔離バス） |
| 実機の観察 → COMMIT-04 判定 → Key Decisions | 観察の記録が要件の合否と後続が読む決定になる | 計画文書 |
| 公開ミラーに入るソース（`sekka.cpp`）→ 非公開文書 | コメントが `.planning/` を指すと公開側で辿れない | ソースコメント |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-09-01-01 | Tampering | UAT スクリプトが実デスクトップの fcitx5 設定を書き換える | high | mitigate | `uat/common.sh:14-16` ISO を `/tmp/*` に限定、`uat/start.sh:43-49` HOME / XDG_* を ISO へ、`start.sh:55-57` servicedir なしの専用 dbus-daemon。スクリプトに pkill / killall / systemctl stop|start|restart の実行なし（grep 0件）。09-01 Task 1 verify で `~/.config/fcitx5` 無変更を確認 | closed |
| T-09-01-02 | Denial of Service | executor が実 fcitx5 を止める／入力を奪う | high | mitigate | 実 fcitx5 の停止・start.sh / app.sh 実行は blocking-human の Task でユーザーのみ。`start.sh:5,24-37` 実 fcitx5 稼働中は中止 | closed |
| T-09-01-03 | Spoofing | 実 fcitx5 に繋がったまま隔離環境で確かめたと誤認 | medium | mitigate | `/proc/*/exe` 実体名判定（`common.sh:5`、`start.sh:91`、`app.sh:32`）、session-header に HEAD・sekka.so mtime（`start.sh:64,68`） | closed |
| T-09-01-04 | Information Disclosure | ログ抜粋に環境変数・実 HOME の内容が入る | low | mitigate | `d155-logs/` は Wayland プロトコル行と TSV のセル行列のみ | closed |
| T-09-01-05 | Repudiation | 推測を実機ログの結果として書く | medium | mitigate | `09-D155-LOG.md` に48セルの行列・判定行・原因節。09-01 Task 3 verify で判定行を固定 | closed |
| T-09-01-SC | Tampering | npm/pip/cargo installs | low | accept | 新規パッケージなし（AR-09-01） | closed |
| T-09-02-01 | Tampering | `is_printable_ascii` が制御キーを印字扱い | medium | mitigate | `libsekka/src/capi.rs:100-101` `(0x20..=0x7E)`、`capi.rs:1388` `is_printable_ascii_covers_exactly_0x20_to_0x7e` | closed |
| T-09-02-02 | Information Disclosure | 確定表示中の印字キーで語が上書きされ消える（二重 flush） | high | mitigate | `context.rs:403` `commit_with_trailing_char`（`committed_output` の有無で連結）、`context.rs:3142` テスト、`e2e/test_printable_key_commit.py` 5件 | closed |
| T-09-02-03 | Repudiation | テストが空振りで緑／隔離 DBus の緑を実機の根拠にする | medium | mitigate | `red-evidence/09-02-task2-{cargo,e2e}-red.txt`、実機確認は `09-D156-UAT.md` の D-157 節 | closed |
| T-09-02-04 | Tampering | E2E が実デスクトップの fcitx5／セッションバスに触れる | high | mitigate | 新規 E2E 2ファイルに Popen / dbus-run-session / subprocess なし（grep 0件）、`e2e/conftest.py`・`dbus_helpers.py` は 9e01163 から無変更 | closed |
| T-09-02-SC | Tampering | npm/pip/cargo installs | low | accept | 新規パッケージなし（AR-09-02） | closed |
| T-09-03-01 | Information Disclosure | 選び直し中の BackSpace が語を確定しアプリへ漏れる | high | mitigate | `capi.rs:123-134` `handle_selecting_key` の BackSpace 分岐が常に consumed、`capi::tests::backspace_in_selection_mode_closes_the_window_and_reverts_to_the_romaji`、`e2e/test_backspace_after_conversion.py` | closed |
| T-09-03-02 | Tampering | flush 後に BackSpace を判定し学習を誤記録 | high | mitigate | BackSpace を flush より前で判定、`context.rs:3407` `backspace_to_the_raw_romaji_records_no_learning` | closed |
| T-09-03-03 | Denial of Service | `last_commit` 不変条件を破り debug_assert で落ちる | medium | mitigate | 既存 `debug_assert!`（`context.rs:648,678,782`）を残したまま各経路の BackSpace テストが緑（cargo test 346 passed） | closed |
| T-09-03-04 | Repudiation | テストが空振りのまま緑 | medium | mitigate | `red-evidence/09-03-task1-cargo-red.txt`、学習テストは対照つき | closed |
| T-09-03-05 | Tampering | E2E が実デスクトップの fcitx5／セッションバスに触れる | high | mitigate | T-09-02-04 と同じ grep 0件、起動は `sekka_session` のみ | closed |
| T-09-03-SC | Tampering | npm/pip/cargo installs | low | accept | 新規パッケージなし（AR-09-03） | closed |
| T-09-04-01 | Denial of Service | executor が実 fcitx5 を止める／入力を奪う | high | mitigate | 実機操作は Task 2（blocking-human）でユーザーのみ、`start.sh` の稼働中中止 | closed |
| T-09-04-02 | Tampering | 修正前のアドオンで UAT が走る | medium | mitigate | 09-04 Task 1 verify で sekka.so がソースより新しいことを確認、session-header に HEAD と sekka.so mtime | closed |
| T-09-04-03 | Repudiation | 隔離 DBus の緑を実機の根拠にする／NG を PASS と記録 | high | mitigate | `09-D156-UAT.md:60-62` D-157 節、判定規則を 09-04 Task 3 verify で表と照合。09-UAT.md で人が最終受理 | closed |
| T-09-04-04 | Tampering | コメント訂正に紛れてコード行が変わる | medium | mitigate | `git diff -U0 9e01163 -- fcitx5-sekka/src` のコメント以外の差分行 0 | closed |
| T-09-04-05 | Information Disclosure | 公開ミラーの `sekka.cpp` コメントが `.planning/` を指す | low | mitigate | `git diff 9e01163 -- fcitx5-sekka/src` 中の `.planning` 0件 | closed |
| T-09-04-06 | Tampering | Key Decisions の既存行を書き換える／`REQUIREMENTS.md` を手で変える | medium | mitigate | Key Decisions は1行追加のみ（09-04 Task 3 verify）。`REQUIREMENTS.md` の差分は executor の手編集でなく、計画が委ねたフェーズ完了手順の docs コミット 35a816b（COMMIT-01〜04 を Complete 化）。09-UAT.md で COMMIT-02 / 04 も受理済みのため内容は正当 | closed |
| T-09-04-SC | Tampering | npm/pip/cargo installs | low | accept | `libsekka/Cargo.toml`・`Cargo.lock` は 9e01163 から無変更（AR-09-04） | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-09-01 | T-09-01-SC | 新規パッケージを導入しない（09-RESEARCH.md Package Legitimacy Audit: 対象なし） | plan（09-01） | 2026-09-27 |
| AR-09-02 | T-09-02-SC | 同上 | plan（09-02） | 2026-09-27 |
| AR-09-03 | T-09-03-SC | 同上 | plan（09-03） | 2026-09-27 |
| AR-09-04 | T-09-04-SC | 同上（Cargo.toml / Cargo.lock 無変更を確認） | plan（09-04） | 2026-09-27 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-27 | 24 | 24 | 0 | orchestrator（/gsd-secure-phase 09、ASVS L1 grep 深度、short-circuit） |

## Security Audit 2026-09-27

| Metric | Count |
|--------|-------|
| Threats found | 24 |
| Closed | 24 |
| Open | 0 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-27
