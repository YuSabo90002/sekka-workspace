---
id: T002
title: 文書監査で fix-doc と裁定した憲章・PUBLISHING.md・公開 README の食い違いを直す
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - .specify/memory/constitution.md
  - PUBLISHING.md
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T002 — 文書監査で fix-doc と裁定した憲章・PUBLISHING.md・公開 README の食い違いを直す

## Context

M004 の inspect の文書監査（DOCS-AUDIT）で、ユーザーは「D1-D4: 全部 recommended   R1-R7: 全部 recommended」と裁定し、queue #1〜5・7・9・10・12・14・15 を fix-doc にした（User rulings 表、planned: T002）。直すのは次のとおり。憲章（`.specify/memory/constitution.md`）: #1 リポジトリ名を `sekka-workspace` に揃える、#2 「speckit 管理を一元化」を GSD Path（`.project/`）での管理に改める、#3 プロジェクト構成図を現状（`.specify/memory/` のみ、`.project/`・`e2e/`・`tools/` あり）に直す、#4 原則 II と品質ゲート表の「fcitx5 のテスト基盤による統合テスト」を、隔離した fcitx5 に DBus で接続する e2e（`e2e/`）で満たすと書き直す、#5 原則 III の独自キーの規定を「設定可能なのは変換キー、ほかの独自キー（Ctrl-R・Ctrl-G・選び直し）は文書化する」に書き直す、#7 公開サブツリーの英語版 README（`README.en.md`）を言語規定の例外として書き足す。PUBLISHING.md: #9 `pub/<name>` は公開リポジトリの現在の先頭を指すと書き直し、ルート commit の確かめ方を `git rev-list --max-parents=0 pub/<name>` にする。公開 README: #10・#12（libsekka の日英）と #14・#15（fcitx5-sekka の日英）の版表記を、モノレポのタグ `v1.x` ではなく公開の版（`0.x`）で書く。

## Approach

- 版の対応は推測せず git で決める。モノレポのタグ `v1.0`〜`v1.5` と公開の版のタグ `v0.1.0`〜`v0.6.0`（ローカル）の日付と祖先関係（`git log --no-walk --format='%h %ad %D' --date=short <tags>`、`git merge-base --is-ancestor`）から、各 README が述べる変更（学習の形式の変更、`wi`/`we` の変更、既定の辞書パス）が最初に入った公開の版を確かめ、その版で書く。参考（2026-11-28 の orchestrator の読み）: `v1.0`=c4e4518 と `v0.1.0`=e20bfa6 が同じ日、`v1.3`=2055432 は `v0.4.0`=7843b89 と同じ日、`v1.4`=7638df9 は `v0.5.0`=bd48c25 と同じ日、`v1.5`=69647cb は `v0.6.0`=2bf154c と同じ日。確かめた対応と根拠のコマンドを Log に書く。
- README の版表記だけを直し、README の挙動の説明は変えない（M004 のカーソル対応を README に書き足すことは T002 の範囲に入れない。PLAN.md Dependency notes）。日本語版と英語版は同じ内容にそろえる。`libsekka/README.md:79` の「v1.3 以前の形式」と `fcitx5-sekka/README.md:134` の「v1.0 の既定値」も同じ方針で直す。
- 憲章の改訂はガバナンスに従ってバージョンを上げ、`**Version**` 行と `Last Amended` を更新する。#4・#5 は原則の満たし方・義務の範囲の書き直しなので MINOR（`6.1.0`）にする。最終改訂日は作業日（2026-11-28）。原則の趣旨（FFI 境界を三層で守る、fcitx5 のグローバル既定と衝突しない、利用者は日本語話者）は変えない。
- PUBLISHING.md は #9 の一行の説明と確かめ方のコマンドだけを直し、M003 で足した `--no-tags` の一行とタグの規則は変えない。
- 文書は日本語（`README.en.md` は英語のまま）。`.planning/`・`specs/` は凍結した履歴なので触れない（INTENT Scope: out）。`CLAUDE.md` は files に無いので変えない。
- 公開ミラーへの push はしない（INTENT Scope: out、ship の後に 0.7.1 として別に出す）。

## Interface contract

- None

## Intent coverage

- None

## Acceptance criteria

1. #1〜#3・#7: 憲章が自分のリポジトリを `sekka-workspace` と呼び、「speckit 管理を一元化」の記述が GSD Path（`.project/`）の管理に改まり、構成図が現状（`.specify/memory/`、`.project/`・`e2e/`・`tools/`）を示し、公開サブツリーの `README.en.md` を言語規定の例外として書いている。
2. #4・#5: 憲章の原則 II と品質ゲート表の統合テストが、隔離した fcitx5 に DBus で接続する `e2e/` で満たすと書かれ、原則 III が「設定可能なのは変換キー、ほかの独自キーは文書化する」と書かれている。`**Version**` が `6.1.0` で、`Last Amended` が `2026-11-28`。
3. #9: PUBLISHING.md が `pub/<name>` を公開リポジトリの現在の先頭を指すと書き、ルート commit の確かめ方が `git rev-list --max-parents=0 pub/<name>` になっている。`--no-tags` の一行は残っている。
4. #10・#12・#14・#15: 公開 README 4本（libsekka・fcitx5-sekka の日英）に、モノレポのタグとしての版表記 `v1.0`〜`v1.5` が無く、公開の版（`0.x`）で書かれている。どの版に直したかと、その根拠の git のコマンドと出力が task の Log にある。

## Verify

```bash
f=.specify/memory/constitution.md && grep -qF 'sekka-workspace' "$f" && ! grep -qF '本リポジトリ（sekka-fcitx5）' "$f" && ! grep -qF 'speckit管理' "$f" && grep -qF 'README.en.md' "$f" && grep -qF 'e2e/' "$f" && grep -qE '\*\*Version\*\*: 6\.1\.0' "$f" && grep -qF 'Last Amended**: 2026-11-28' "$f" && grep -qF 'git rev-list --max-parents=0 pub/' PUBLISHING.md && grep -qF -- '--no-tags' PUBLISHING.md && ! grep -nE '\bv1\.[0-5]\b' libsekka/README.md libsekka/README.en.md fcitx5-sekka/README.md fcitx5-sekka/README.en.md && grep -qE '\b0\.[0-9]+(\.[0-9]+)?\b' libsekka/README.md && grep -qE '\b0\.[0-9]+(\.[0-9]+)?\b' fcitx5-sekka/README.md
```

Heavy: no

## Log

- 2026-11-28 — created by orchestrator (quick lane)
