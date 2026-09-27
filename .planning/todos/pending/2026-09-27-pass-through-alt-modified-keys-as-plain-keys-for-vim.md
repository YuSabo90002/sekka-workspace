---
created: 2026-09-27T11:58:47.077Z
title: Pass through Alt-modified keys as plain keys for Vim
area: general
severity: minor
resolves_phase: 11
files:
  - fcitx5-sekka/src/sekka.cpp:95-145
  - libsekka/src/capi.rs:117-121
  - libsekka/src/capi.rs:222-230
---

## Problem

ユーザーの言葉（原文）: 「vimの時とかにモード切り替えボタンが現状仕様だと入力が困るので、素通し入力補助作る。具体的には、Altキーと同時に押すことで素通しする」

Sekka が有効な間は、Vim のノーマルモードで打つコマンド（`j` `k` `dd` `:w` など）が
ローマ字バッファに入ってしまう。今は Vim を操作するたびに IME のオン/オフ
（モード切り替え）を往復するしかなく、それが煩わしい。

現状の Alt 付きキーの扱い（2026-09-27 時点のコード）:
- `fcitx5-sekka/src/sekka.cpp:99-101` は Alt を modifiers の 0x8 ビットとして libsekka に渡す。
- libsekka は Alt/Super 付きを「その他のキー」とみなす（`capi.rs:118` の reselect 判定、
  `capi.rs:229` の `dispatch_input`）。ローマ字/候補を確定したうえで、そのキーを
  **Alt 付きのまま** アプリへ forward する（D-03/D-162）。
- つまり今の Alt+j は、アプリには Meta-j（端末なら `ESC j`）として届く。

## Solution

TBD（操作モデルの設計が要る）。ユーザー案: Alt を押しながら打ったキーを、
Alt を外した素のキーとしてアプリへ素通しする（Alt+j → `j`）。

設計で詰めるべき点:
- **Alt=Meta 用途との衝突**: 今の Alt+key は Meta として届いている。Emacs の M-x、
  端末アプリの Alt バインド、Vim の `<M-…>` マップは、素通しにすると使えなくなる。
  対策案: 設定で on/off できるようにする／対象を印字可能 ASCII に限る／
  Alt 以外の修飾キー（トリガーキー方式の設定）で選べるようにする。
- **バッファ中の扱い**: ローマ字や候補が残っているときに Alt+key を押したら、先に確定
  するのか（今の D-162 と同じ）、破棄するのか、そのまま保持するのか。
- **Shift との組み合わせ**: Alt+Shift+j → `J` として送るか。
- **実装箇所**: fcitx5 側で Alt を剥がして `forwardKey` するか、
  libsekka に新しい戻り値/API を足すか。トリガーキーの判定
  （`sekka.cpp:131-138`）と同じ層で扱うのが自然そう。
- 本家 kiyoka/sekka（Emacs）に同じ機構があるかを先に調べて、比較材料として出す。
- 別案との比較: fcitx5 標準の per-app 状態／Vim 側の InsertLeave で IME を
  オフにする連携、など。
