---
id: T002
title: README の日英に接頭辞・接尾辞の打ち方と単語登録中のカーソルキーを書く
wave: 1
deps: []
status: done
agent: build_T002
base: 1d3455d635591aae05e86009d7df83da961e8680
worktree: null
task_branch: null
files:
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T002 — README の日英に接頭辞・接尾辞の打ち方と単語登録中のカーソルキーを書く

## Context

M005 は SKK の `>` の書き方で接頭辞・接尾辞を入力できるようにする（INTENT SC1〜SC3）。`>` はローマ字のバッファにためて Ctrl-J のときだけ解釈し、`cho>` Ctrl-J で辞書の `ちょう>`（超）を、変換した語の直後の `>teki` Ctrl-J で `>てき`（的）を引く。Ctrl-J を押さなければ今と同じ文字のまま確定する。接頭辞と後ろの語は2回の変換に分け、送りありの接尾辞・Ctrl-R での登録は対象外。あわせて、文書監査の #1（fix-doc、「M1-M7: 全部 recommended   R1-R3: 全部 recommended」）で、M004 で足した単語登録の中のカーソルキー（←/→ で1文字ずつ、Home/End で先頭・末尾、テンキー版を含む、Delete でカーソルの後ろを消す、BackSpace でカーソルの前を消す、打ちかけ・変換中はカーソルキーは何もしない）を README に書く（憲章 原則 III「ほかの独自バインディングは文書化しなければならない」）。

## Approach

- 4本の README（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のうち、使い方・操作を説明している箇所に、接頭辞・接尾辞の打ち方を書く。今の README の構成（見出し・段落の書き方）にそろえ、新しい節を足すか既存の節に足すかは coder が決める。打鍵の例は INTENT のとおり（`cho>` Ctrl-J → 超、`nihon` Ctrl-J `>teki` Ctrl-J → 日本的、Ctrl-J を押さない `a>b` はそのまま確定）。変換キーは設定で変えられるので、既存の README の書き方（Ctrl-J を既定の変換キーとして書くなど）に合わせる。
- 単語登録を説明している段落に、カーソルキーの説明を足す。
- 日本語版と英語版の内容をそろえる（README.en は英語）。挙動は INTENT の文のとおりに書き、実装の細部（関数名など）は書かない。範囲外のこと（送りありの接尾辞、接頭辞と後ろの語の1回での変換、Ctrl-R での接頭辞・接尾辞の登録）は「できない」と書くか書かないかを coder が決める。書くなら事実どおりに。
- 版表記は M004 の方針（公開の版 0.x）に従う。新しい版番号は書かない（公開は ship の後の別作業）。
- `.planning/`・`specs/`・`CLAUDE.md`・憲章は変えない。

## Interface contract

- None

## Intent coverage

- SC5

## Acceptance criteria

1. SC5: 4本の README に、接頭辞（`cho>` を打って変換キー）・接尾辞（変換した語の直後に `>teki` を打って変換キー）・変換キーを押さなければ `>` を含む入力がそのまま確定すること、が書いてある。単語登録の段落に、←/→/Home/End（テンキーを含む）と Delete の説明がある。日本語版と英語版の内容がそろっている。

## Verify

```bash
grep -qF 'cho>' libsekka/README.md && grep -qF 'cho>' libsekka/README.en.md && grep -qF 'cho>' fcitx5-sekka/README.md && grep -qF 'cho>' fcitx5-sekka/README.en.md && grep -qF '>teki' fcitx5-sekka/README.md && grep -qF '>teki' fcitx5-sekka/README.en.md && grep -qF 'Home' fcitx5-sekka/README.md && grep -qF 'Home' fcitx5-sekka/README.en.md && grep -qF 'Delete' fcitx5-sekka/README.md && grep -qF 'Delete' fcitx5-sekka/README.en.md && grep -qF '接頭' libsekka/README.md && grep -qF '接尾' fcitx5-sekka/README.md && grep -qF '>teki' libsekka/README.md && grep -qF '>teki' libsekka/README.en.md && grep -qF '接尾' libsekka/README.md && grep -qF '接頭' fcitx5-sekka/README.md
```

Heavy: no

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — coder: 4本の README に接頭辞・接尾辞の打ち方（`cho>` Ctrl-J → 超、`nihon` Ctrl-J `>teki` Ctrl-J → 日本的、Ctrl-J を押さなければ `a>b` はそのまま確定、全角「＞」は印にならない、送りありの接尾辞と Ctrl-R での登録は非対応）と、単語登録中のカーソルキー（←/→/Home/End・テンキー・BackSpace・Delete、打ちかけ・変換中は何もしない）を日英でそろえて追記。fcitx5-sekka は「操作」の節（`/` の段落の後・単語登録の段落の後）、libsekka は「Sekka の変換モデル」の節の末尾。Verify: pass（exit 0）。
- 2026-11-28 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0
