---
created: 2026-09-27T01:48:24.503Z
title: BackSpace with candidate window open discards preedit and leaks to app
area: general
severity: major
files:
  - libsekka/src/capi.rs:86-157
  - libsekka/src/capi.rs:176-199
  - libsekka/src/capi.rs:381-390
  - libsekka/src/context.rs:334-352
  - fcitx5-sekka/src/sekka.cpp:137-154
  - fcitx5-sekka/src/sekka.cpp:189-221
---

## Problem

ユーザー報告（2026-09-27, 原文）:
「surroundingTextを持たないソフトで、候補ウインドウを出した状態でバックスペースを押すと、
preeditを全てキャンセルしてバックスペースが通ってしまう」

期待される挙動（推定）: 候補ウインドウ表示中（再選択 = Selecting 状態, D-04/D-08）の
BackSpace は、アプリに届かず IME 側で処理される。例えば選択をキャンセルして元の
preedit／ローマ字に戻す、など。実際は preedit が消え、BackSpace がアプリに転送されて
手前の文字まで消える。

コード上の見立て（2026-09-27 時点, 未検証）:
- `handle_selecting_key`（`capi.rs:95`）の D-09 キー表に BackSpace (0xFF08) が無い。
  そのため「その他のキー」扱いになる。`capi.rs:381-390` で `confirm()` した後に
  `dispatch_input` に同じキーを流している。
- `dispatch_input`（`capi.rs:183`）の BackSpace 分岐は `flush_last_commit()` が true なら
  `forward_key = true` にする（D-13）。つまり「確定してから BackSpace をアプリへ転送」になる。
  confirm で確定した直後の flush なので、転送が起きる可能性が高い。
- ユーザーの目には「preedit が消えて BS が通った」と見える。確定文字列が commit されてから
  BS で1文字消えたのか、確定されずに消えたのかは要確認。

未解明点:
- libsekka / fcitx5-sekka のどちらにも surroundingText を参照するコードは無い（grep 済み）。
  surroundingText の有無で挙動が変わる理由はコードからは見えない。
  アプリ側の違いの可能性がある。例えば clientPreedit の Preedit capability の有無
  （`sekka.cpp:201`）や、forwardKey と commitString の到着順。
  あるいは surroundingText を持つアプリでも同じことが起きていて、見え方が違うだけかもしれない。
  両方のアプリで再現手順をそろえて確認する。
- 本家 kiyoka/sekka で候補選択中に BackSpace を押したときの挙動（キャンセル扱いか、確定＋転送か）。

## Solution

TBD。
1. 隔離環境（memory: isolated-fcitx5-run）で、surroundingText あり／なしのアプリそれぞれについて
   打鍵列と結果（commit された文字列、アプリに届いたキー）を記録する。
2. 本家 Sekka の Selecting 中の BackSpace の扱いを確認する。
3. 候補案:
   - (a) D-09 のキー表に BackSpace を追加し、`cancel()` と同じ扱い（Esc/q/Ctrl-G 相当）にする。
     転送しない。
   - (b) 確定はするが、BackSpace は転送せずに食う。
   決定を D-番号で記録する。capi のテスト（`backspace_in_the_commit_display_state_*` 付近）と
   E2E テストを追加する。
