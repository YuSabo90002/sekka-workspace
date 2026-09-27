---
created: 2026-09-27T08:30:00.000Z
title: Claude Code chat input loses committed text when a non-printable key is forwarded right after the commit
area: general
severity: minor
files:

  - .planning/phases/09-backspace/09-D155-LOG.md
  - fcitx5-sekka/src/sekka.cpp:137-154
  - libsekka/src/capi.rs

audit_acknowledged:
  milestone: v1.2
  at: 2026-09-27
---

## Problem

Phase 9 の実機確認（2026-09-27）で、確定と同時に印字できないキー（Esc / Enter / Tab / 矢印 / Ctrl 系）が
転送されると、Alacritty 上の **Claude Code のチャット入力欄でだけ** 確定文字列が消えることが分かった。
同じ Alacritty の `cat` / `nano`、gedit では消えない。fcitx5 の送出順序は commit_string → commit() → 転送キーで
一貫しており（09-D155-LOG.md）、確定文字列の到達から転送キーの到達までは約14〜30ms。
Claude Code の入力読み取りが「確定文字列＋直後の Esc などのバイト列」をどう解釈しているかが疑わしい。

Phase 9 では D-163 を `proceed` とし、Sekka 側の印字できないキーの扱い（D-162）は変えていない。
印字できるキー（D-158）と変換後の BackSpace（D-160/D-161）は転送しなくなったので、この2種は Claude Code でも消えない。

## Solution

TBD（要調査）。まず Claude Code 側の入力処理（Ink / stdin の読み取り単位、Esc の扱い）で再現条件を確かめる。
候補: (1) Claude Code へ上流報告、(2) Sekka 側で転送を遅らせる案(d)（タイミング依存なので要相談）、
(3) 何もしない（Claude Code 固有として記録のみ）。
