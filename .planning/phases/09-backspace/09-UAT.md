---
status: testing
phase: 09-backspace
source: [09-VERIFICATION.md]
started: 2026-09-27T10:59:24Z
updated: 2026-09-27T10:59:24Z
---

## Current Test

number: 1
name: COMMIT-02 を「Claude Code のチャット入力欄を適用範囲外とする例外つき」で受理するか
expected: |
  cat / nano / gedit では確定と同時の Enter / Esc / Tab / 右矢印 / Ctrl+B で確定文字列とキーの効果の両方が届く（D156-05〜10 は Alacritty(cat) と gedit で全て ok）。
  Alacritty 上の Claude Code のチャット入力欄でだけ確定文字列が消える件は todo（.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md）へ切り出した。
  成功基準2の文言は無条件なので、この例外を適用範囲外として受理するか、文言を訂正するかを決める。
awaiting: user response

## Tests

### 1. COMMIT-02 を「Claude Code のチャット入力欄を適用範囲外とする例外つき」で受理するか
expected: cat / nano / gedit では COMMIT-02 が成立（D156-05〜10 全て ok）。Claude Code のチャット入力欄の消失は todo に切り出し済み。例外として受理するか、成功基準2の文言を訂正するかを決める
result: [pending]

### 2. 成功基準4「Alacritty または WezTerm 内の TUI を実際に操作し目視で確認」が、Alacritty 上の cat と gedit での確認で満たされたとみなせるか
expected: 実機確認（09-D156-UAT.md）は Alacritty 上の cat と gedit で行った。nano の結果は表に無い。受理する／nano など raw mode の TUI で追加確認する／成功基準の文言を訂正する、のどれかを選ぶ
result: [pending]

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
