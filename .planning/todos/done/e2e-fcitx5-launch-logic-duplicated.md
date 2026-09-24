---
id: e2e-fcitx5-launch-logic-duplicated
created: 2026-09-23
source: code-review-03
severity: warning
status: resolved
suggested_phase: 3.1
origin: "03-REVIEW.md WR-01 / IN-01（CR-01 の再発源）"
resolved: 2026-09-25
resolved_in: 03.1-symspell-2
---

# `isolated_fcitx5` と `sekka_session_factory` で fcitx5 起動ロジックが二重化している

## 問題

`e2e/conftest.py` の2つの fixture が、ヘッドレス fcitx5 の起動・待機・失敗処理を
ほぼ同一の形で持っている。

| fixture | 行 | 辞書 | 追加した時期 |
|---|---|---|---|
| `isolated_fcitx5` | 610 | `mini_dict_db` 固定 | Phase 2 |
| `sekka_session_factory` | 709 | `dict_path` 引数で差し替え可 | Phase 3 (03-01) |

03-01 は D-77 を尊重して `isolated_fcitx5` の本体に触れず、隣に似たものを新設した。
判断としては妥当だったが、結果として**片側だけ更新が漏れる構造**が残った。

## これが実際に事故を起こした

03-REVIEW.md の CR-01 がその実例である。`isolated_fcitx5` は
`sekka_addon_fresh`（`sekka.so` がソースより新しいかを検査する fixture）に依存して
いたが、`sekka_session_factory` は依存していなかった。Phase 3 が追加した E2E 18本は
全て `sekka_session_factory` 経由なので、**ソースより古い `sekka.so` に対して
あいまい検索・遅延・辞書障害の全テストが緑を返せる**状態だった。

commit `33e682c` で `sekka_addon_fresh` を依存に足して塞ぎ、`touch` で
`sekka.so` を古くすると ERROR になることを実証済み。ただし塞いだのは
**この1つの抜け**であって、二重化そのものは残っている。次に `isolated_fcitx5`
側へ何かガードが増えたとき、同じ漏れがまた起きる。

D-80 で pytest が `workflow.test_command` の自動ゲートに載ったため、この種の
漏れは「ゲートが黙って通す」形で現れる。気づきにくさが上がっている。

## 併せて処置したいもの（03-REVIEW.md IN-01）

`_terminate_process`（`e2e/conftest.py:144-153`）の finally 節にある
`proc.stdout / stderr / stdin` のクローズ処理とそのコメントが、
`subprocess.PIPE` を使わなくなった現状のコードと食い違っており実質デッドコード。
起動ロジックを共通化する際に一緒に整理するのが自然。

## 提案

起動・待機・teardown の共通部分を1つのヘルパーに寄せ、`isolated_fcitx5` は
「`mini_dict_db` を渡す薄いラッパ」にする。fixture の依存（`sekka_addon_fresh` など）
は共通ヘルパー側に1箇所だけ書く。

Phase 3.1 は `libsekka/` のあいまい検索に手を入れて E2E の期待値が動きうるフェーズ
なので、E2E ハーネスを触るついでに済ませるのが都合がよい。

## 決着（03.1-03、2026-09-25）

提案どおり、起動・待機・teardownを共通フィクスチャ`fcitx5_launcher`
（`isolated_env`, `isolated_home`, `sekka_addon_fresh`に依存）へ1箇所へ集約した。
`isolated_fcitx5`（`mini_dict_db`固定）と`sekka_session_factory`（`dict_path`引数）
はどちらも`fcitx5_launcher`へ依存する薄いラッパに縮小し、`sekka_addon_fresh`
（鮮度検査）とD-46隔離不変条件の検査は共通側の1箇所だけに宣言された。どちらの
入口から起動しても両方の検査を必ず通る構造になり、CR-01と同種の再発
（片方の入口だけ検査が漏れる）が構造的に起きなくなった。

`_terminate_process`については、grepで実際の呼び出し箇所を数えたところ
（`isolated_bus`の起動失敗時・teardown、`fcitx5_launcher`のteardown登録の
計3箇所）関数そのものは生きたコードであることが確認され、削除しなかった。
デッドだったのは`finally`節の実体のないストリームクローズループ
（`subprocess.PIPE`を使う呼び出し元が既に1つも無いため常に`None`を見ていた）
とその説明コメントのみで、そこだけを削除した。「関数がデッドコード」という
元の記述は不正確であり、実測（呼び出し箇所を数える）に基づいて訂正された。

ミニ辞書E2Eの件数・期待値（81件収集、`pytest -m "not fulldict"`で69 passed /
12 deselected）は無変更のまま。詳細は`03.1-03-SUMMARY.md`を参照。
