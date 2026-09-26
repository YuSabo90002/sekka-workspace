---
status: testing
phase: 05-fcitx5
source: [05-VERIFICATION.md]
started: 2026-09-26T16:40:00Z
updated: 2026-09-26T16:40:00Z
---

## Current Test

number: 1
name: 実 fcitx5-configtool（GUIツール）を起動し、入力メソッド選択画面にSekkaが一覧表示され、追加・切り替え操作ができることを目視する。
expected: |
  Sekkaが一覧に現れ、歯車アイコン（Configurable）から設定画面を開け、追加した入力メソッドとして
  切り替えて日本語入力ができる。
awaiting: user response

## Tests

### 1. 実 fcitx5-configtool（GUIツール）を起動し、入力メソッド選択画面にSekkaが一覧表示され、追加・切り替え操作ができることを目視する。
expected: Sekkaが一覧に現れ、歯車アイコン（Configurable）から設定画面を開け、追加した入力メソッドとして切り替えて日本語入力ができる。
result: [pending]

why_human: |
  本フェーズのどのプランも fcitx5-configtool 自体を起動していない。実測されたのは configtool が
  内部で叩く D-Bus 面（AvailableInputMethods の Configurable=True / GetAddonsV2 / 両URIの
  GetConfig）のみである。configtool はこの D-Bus インタフェース以外に入力メソッド一覧を取得する
  経路を持たないため、登録メカニズムの正しさとしては強い状況証拠だが、GUIの実際の描画・クリック
  操作・テーマ反映はコードからは見えない。前回検証（gaps_found, 5/6）から状況は変わっていない。

note: |
  隔離環境での実施手順（実デスクトップの fcitx5 設定を壊さないこと）:
    1. `/tmp/sekka-uat/start.sh` で隔離 fcitx5 を起動する（実 fcitx5 は
       `systemctl --user stop app-org.fcitx.Fcitx5@autostart.service` で先に停止。
       input-method-v2 は1クライアント占有）。
    2. `/tmp/sekka-uat/app.sh fcitx5-configtool` で configtool を隔離環境変数つきで起動する
       （必ず隔離 fcitx5 の起動後に立ち上げること）。
    3. 検証後は `/tmp/sekka-uat/stop.sh && systemctl --user start app-org.fcitx.Fcitx5@autostart.service`
       で実 fcitx5 を戻す。
  `dbus-run-session` は使わないこと（DBus のサービス自動起動で実デスクトップの fcitx5 設定を
  書き換えた実績がある）。

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps
