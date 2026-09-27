---
created: 2026-09-27T01:52:10.818Z
title: Add user word registration (original Sekka key possibly Ctrl-R)
area: general
severity: minor
resolves_phase: 10
files:

  - libsekka/src/dictionary/user_dict.rs
  - libsekka/src/capi.rs:86-157
  - libsekka/src/capi.rs:183-230
  - fcitx5-sekka/src/sekka.cpp
  - .planning/milestones/v1.0-phases/02.1-fuzzy-search-dictionary-format/02.1-CONTEXT.md:73-76,315

audit_acknowledged:
  milestone: v1.2
  at: 2026-09-27
---

## Problem

ユーザー要望（2026-09-27, 原文）: 「辞書登録機能を追加する。本家はCtrl+Rだった気がする。」

現状、libsekka には単語登録機能が無い。辞書に無い語は変換で出せない。
ユーザー辞書に語が増えるのは、候補を選択したときの `record_selection` だけで、
選べるのはマスター辞書にある語に限られる。

既存の経緯:

- v1.0 Phase 02.1 で「単語登録機能」は milestone スコープ外として明示的に保留された
  （02.1-CONTEXT.md:315, 02.1-RESEARCH.md:96）。
- ただし D-73 で、ユーザー辞書に正準ヘボン化したローマ字索引をすでに持たせてある。
  これは本家に `sekka-jisyo-register-word`（単語登録）があることを踏まえ、
  将来の単語登録の土台として本家と同じ構造を置いたもの（02.1-CONTEXT.md:73-76）。
  登録した語は、この索引経由で曖昧検索にも乗る想定。

未確認の前提:

- 本家のキー割り当てが Ctrl-R かどうか（ユーザーの記憶。「だった気がする」）。
  本家 kiyoka/sekka の emacs クライアント（sekka.el）で確認する。
- 本家の登録 UI の流れ。読みと単語をどう入力させるか（ミニバッファで読み→単語の順か、
  直前の確定語から読みを推定するか）、登録先（ユーザー辞書）、削除機能の有無。

## Solution

TBD（新機能なので discuss/plan フェーズ相当の設計が要る）。

1. 本家 sekka.el の単語登録の流れとキー割り当てを調べる。
2. fcitx5 上の UI を決める。IME 内でミニバッファ的に「読み入力 → 単語入力 → 確定」の
   モードを作るか、外部ツールに逃がすか。外部ツールは既存の `libsekka/bin/sekka-dict-tool.rs`
   を拡張する形でもよい。
3. libsekka 側: `UserDict` に登録 API を追加する（登録時に D-73 のローマ字索引も更新）。
   C API（capi.rs）を公開する。キーを割り当てるなら Ctrl-R が現在どこでも使われていないか
   確認する。Input 状態の Ctrl+文字キーは D-03 で「ローマ字を確定して転送」扱いになっており、
   これとの衝突も確認する。
4. 規模次第で、todo ではなくフェーズ（/gsd-phase add）に昇格させる。
