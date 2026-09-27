---
created: 2026-09-27T01:48:24.503Z
title: Committed text lost when a commit is followed by a forwarded key (apps without surroundingText)
area: general
severity: major
resolves_phase: 9
files:
  - libsekka/src/capi.rs:55-84
  - libsekka/src/capi.rs:86-157
  - libsekka/src/capi.rs:183-218
  - libsekka/src/capi.rs:381-390
  - libsekka/src/context.rs:334-352
  - fcitx5-sekka/src/sekka.cpp:137-154
  - fcitx5-sekka/src/sekka.cpp:189-240
---

## Problem

surroundingText を持たないアプリで、「確定してから、押したキーをアプリへ転送する」経路を
通ると、確定文字列が消えてキーだけがアプリに届く。報告は2件で、同じ原因と見ている。

### 症状1: 候補ウインドウ表示中の BackSpace（2026-09-27, 原文）
「surroundingTextを持たないソフトで、候補ウインドウを出した状態でバックスペースを押すと、
preeditを全てキャンセルしてバックスペースが通ってしまう」

- 経路: 再選択（Selecting）中のキー表（D-09, `handle_selecting_key` `capi.rs:95`）に
  BackSpace (0xFF08) が無い → 「その他のキー」として `capi.rs:381-390` で `confirm()` →
  `dispatch_input` の BackSpace 分岐で `flush_last_commit()` が true → `forward_key = true`（D-13）。
- 仕様どおりなら「選択中の候補を確定 → BackSpace がアプリへ」で、確定語の末尾1文字が消える
  はず。報告では確定語ごと消えている。

### 症状2: `Ctrl+R` のような文字列の入力（2026-09-27, 原文）
「surroundingTextが無いアプリで、[Ctrl+R]とかを入力したい場合、+を押した時点で、
Ctrlが確定せず、キャンセルされて消える」

- 打鍵列: `C` `t` `r` `l` → preedit「Ctrl」（ローマ字バッファ）→ `+`（Shift+=）
- `+` (0x2B) は `is_romaji_char`（`capi.rs:67`）に含まれない。本家では送り仮名マーカーで、
  未実装のため受け付けていない。したがって `dispatch_input` の「その他のキー」分岐
  （`capi.rs:206-210`）で `commit_raw_romaji()` が「Ctrl」をそのまま確定し、`forward_key = true` になる。
- 仕様（D-03）どおりなら「Ctrl」が確定され、続けて `+` がアプリへ届く。報告では「Ctrl」が消えている。

### 共通点と見立て（未検証）
どちらも fcitx5-sekka 側で次の順に処理している（`sekka.cpp:143-153`）:
`event.filterAndAccept()` → `checkAndCommit()`（`ic_.commitString`）→ `updatePreedit()`
→ `ic_.forwardKey(event.rawKey(), false)`。
コメントは「fcitx5 は commitString が forward より先にクライアントへ届くことを保証する
（RESEARCH Pattern 2）」を前提にしている。この前提が一部のフロントエンドで崩れている疑いがある。
例えば X11/XIM クライアントや、surroundingText を持たない（＝古い／簡素な IM モジュールの）
アプリで、commitString が捨てられるか、preedit のクリアで上書きされる、など。

- libsekka / fcitx5-sekka のどちらにも surroundingText を参照するコードは無い（grep 済み）。
  「surroundingText の有無」はユーザーが観察した相関で、真の分岐条件は
  フロントエンド種別（XIM / Wayland text-input / GTK・Qt IM モジュール）や
  Preedit capability（`sekka.cpp:201` でクライアント preedit かどうかを分けている）の可能性がある。
- 確認: 同じアプリで、単に確定するだけ（Enter など、転送を伴わない確定）なら文字列が
  届くか。届くなら「確定＋転送の組み合わせ」が原因と確定できる。

### 別の論点（原因とは独立）
候補ウインドウ表示中の BackSpace をそもそも「確定＋転送」扱いにするかどうか。
D-09 は我々の決定で、本家の挙動は未確認。

## Solution

TBD。
1. 隔離環境（memory: isolated-fcitx5-run）で、surroundingText あり／なしのアプリ
   （フロントエンド種別も記録）それぞれについて、症状1・2の打鍵列を再現する。
   commit された文字列とアプリに届いたキーを記録する。
   fcitx5 のデバッグログで commitString と forwardKey の到着順も見る。
2. 原因が順序なら、修正候補:
   - (a) 確定と転送を同じイベント内で行わない。転送せずに、キーに相当する文字列を
     確定文字列に連結して commit する（`+` なら "Ctrl+" を一括 commit。BackSpace は連結できない）。
   - (b) forwardKey の前に、フロントエンドに確定を確実に流す手段を探す
     （fcitx5 API に flush 相当があるか調べる）。
   - (c) 転送するキーを filter せずに素通し（`filterAndAccept` しない）にし、commit だけ先に出す。
     fcitx5 でこれが順序保証になるかは要調査。
3. BackSpace の扱い（別の論点）: 本家 Sekka の Selecting 中の BackSpace を確認し、
   - D-09 に BackSpace を追加して `cancel()` と同じ扱い（転送しない）にするか、
   - 現行の確定＋転送を維持するか、を決める。
4. 決定を D-番号で記録し、capi のテスト（`backspace_in_the_commit_display_state_*` 付近）と
   E2E テストを追加する（可能なら、surroundingText を持たないクライアントでの E2E も）。
