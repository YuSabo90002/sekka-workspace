---
status: complete
phase: 05-fcitx5
source: [05-VERIFICATION.md]
started: 2026-09-26T16:40:00Z
updated: 2026-09-26T17:15:00Z
---

## Current Test

[testing complete]

## Tests

### 1. 実 fcitx5-configtool（GUIツール）を起動し、入力メソッド選択画面にSekkaが一覧表示され、追加・切り替え操作ができることを目視する。
expected: Sekkaが一覧に現れ、歯車アイコン（Configurable）から設定画面を開け、追加した入力メソッドとして切り替えて日本語入力ができる。
result: pass

why_human: |
  本フェーズのどのプランも fcitx5-configtool 自体を起動していない。実測されたのは configtool が
  内部で叩く D-Bus 面（AvailableInputMethods の Configurable=True / GetAddonsV2 / 両URIの
  GetConfig）のみである。configtool はこの D-Bus インタフェース以外に入力メソッド一覧を取得する
  経路を持たないため、登録メカニズムの正しさとしては強い状況証拠だが、GUIの実際の描画・クリック
  操作・テーマ反映はコードからは見えない。

evidence: |
  隔離環境（隔離HOME + servicedir なしの専用 dbus-daemon + 実Waylandコンポジタにのみ接続）で
  devShell の fcitx5 5.1.16 を起動し、fcitx5-configtool 5.1.13 を同じ隔離環境変数で起動した。
  隔離の確認（オーケストレータが configtool 自身の /proc/<pid>/environ と隔離バスの name owner
  を読んで実測）:
    HOME=/tmp/sekka-uat/home, XDG_RUNTIME_DIR=/tmp/sekka-uat/run,
    DBUS_SESSION_BUS_ADDRESS=unix:abstract=sekka-uat-bus, DISPLAY/QT_IM_MODULE は未設定
    隔離バス上: org.fcitx.Fcitx5 (pid 603142) と org.fcitx.fcitx5-config-qt (pid 603245)
  configtool の「Current Input Method」に `Sekka` が Default グループの唯一のエントリとして
  表示された（追加済みIMは右の Available 側には出ない）。設定画面の表示・追加/切り替え操作は
  人間が目視して pass と報告した。
  実デスクトップの fcitx5（home-manager 管理 5.1.19）は検証中のみ停止し、検証後に復帰済み。
  実fcitx5のプロファイル・設定・実ユーザー辞書には一切触れていない。

## Summary

total: 1
passed: 1
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none]

## Notes

`uat.classify-coverage` を6つの SUMMARY に対して実行すると、人間判断が必要な checkpoint は
5件（05-03 D7 / 05-04 D3 / 05-05 D5 / 05-06 D4 / 05-06 D5）導出される。本セッションでは
オーケストレータが選択肢を提示し、人間が「既存セッションを再開」を選択した。その根拠:

- 05-03 D7 / 05-06 D4（候補ウィンドウのテーマ追従・空ラベル・選択ハイライト・操作感、および
  2番目の候補のマウスクリック確定）: 本セッション内で人間が実Waylandで目視し pass 済み。
  `05-06-SUMMARY.md` に記録。
- 05-06 D5（辞書エラー通知の描画と本文）: 本セッション内で人間が目視し pass 済み。ただし
  **再生方式**（05-05が偽デーモンで実測したNotify引数をバイト同一で実セッションバスへ送り、
  実デーモンの描画のみ確認）であり、fcitx5自身がその場で発火した証明ではない。
  `05-06-SUMMARY.md` と `05-VERIFICATION.md` に明記済み。
- 05-05 D5（同一(パス,失敗種別)の重複抑制）: コードレビューの CR-01 修正イテレーションで
  `test_無関係な設定変更を挟んでも同一失敗は再通知されない` として自動テスト化済み
  （commit 8b301b5）。修正前バイナリで落ちることを実測して識別力を確認している。
- 05-04 D3（初回アクティベート時間と RSS 内訳）: 記録専用テスト（assertなし、D-118②/D-120）。
  合否判定に使わない性質のため未消化のまま残る。

未観測のまま残る事項（`05-06-SUMMARY.md` / `05-VERIFICATION.md` と同じ記述を保持）:
候補ウィンドウのページング（10件超）はミニ辞書の候補が7件しかないため観測できていない。
