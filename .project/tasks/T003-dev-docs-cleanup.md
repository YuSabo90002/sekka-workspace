---
id: T003
title: ルートの CLAUDE.md と PUBLISHING.md を GSD Path の実態に直し、GSD Core・spec-kit の古い成果物を削除する
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - CLAUDE.md
  - PUBLISHING.md
  - .planning/codebase
  - .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md
  - .claude/commands
  - .specify/scripts
  - .specify/templates
---

# T003 — ルートの CLAUDE.md と PUBLISHING.md を GSD Path の実態に直し、GSD Core・spec-kit の古い成果物を削除する

## Context

GSD Core から GSD Path へ移った直後のリポジトリには、agent を誤らせる古い文書と成果物が残っている。DOCS-AUDIT の User rulings（すべて fix-doc、「R1-R7: 全部 recommended」2026-11-24）を反映する。行6（R1(a)）: ルートの `CLAUDE.md` は spec-kit が自動生成したスタブで、「Project Structure: src/ tests/」（`CLAUDE.md:11-14`）と `# Add commands for` のままだが、実際の最上位は `libsekka/`・`fcitx5-sekka/`・`e2e/`・`tools/` で `src/`・`tests/` は無い（DOCS-AUDIT: stale）。→ 実構成・コマンド・憲章の `@` import に書き換える。行5（R3(a)）: `PUBLISHING.md:14-17` の理由「GSD はコードと `.planning/` を1コミットで進める前提」は、HEAD `af0ddd7` で GSD Path（`.project/`）に切り替わったので stale。→ 理由を `.project/`（GSD Path）に書き換え、`.project/` が公開ミラーに出ないことを書く。行11〜16（R1(a)）: `.planning/codebase/` の7ファイル（2026-09-19 の GSD Core の地図）は、2026-09-23 に `5715e5f` で消えた sled の `file_dict.rs` と、存在しない fcitx5-sekka の data ディレクトリの dictionary_list.in を説明している。→ 削除（inspect の codebase evidence が置き換える）。行17（R1(a)）: `.planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` は、origin が無い・`.claude/gsd-core/` がある前提だが、どちらも今は当たらない。→ todo を閉じる（削除）。あわせて INTENT SC7 が spec-kit のコマンド（`.claude/commands/speckit.*` の9ファイル）・スクリプト（`.specify/scripts/`）・テンプレート（`.specify/templates/`）の削除を求める。`.specify/memory/constitution.md` は残す（T005 が直す）。

## Approach

- 削除は `git rm` で行う（SYNTHESIS Settled「削除（SC7）」）。対象は files にある5つの path だけ。`.planning/` と `specs/` のそれ以外（凍結した履歴、DOCS-AUDIT 行7〜10・18〜20 は accept-drift）は書き換えない（Scope: out「`.planning/` と `specs/` の残り（凍結した履歴）を書き換えること」）。`.planning/config.json` は `e2e/conftest.py:143-151` がメッセージ用に読むので残す。ほかの `.planning/todos/pending/` の2件も残す。
- `.claude/commands/` の中身は `speckit.*` の9ファイルだけ（`git ls-files .claude/commands`）。`.claude/CLAUDE.md`・`.claude/settings.json`・`.claude/skills/`（GSD Path のインストーラが再生成する、ignore 済み）は触らない。
- ルートの `CLAUDE.md`（日本語）には、少なくとも次を書く: 構成（`libsekka/` Rust の変換ライブラリ・C ABI、`fcitx5-sekka/` C++ の fcitx5 アドオン、`e2e/` 隔離 fcitx5 の pytest、`tools/` ミラー用スクリプト、`.project/` GSD Path の状態）、コマンド（flake の dev shell、`libsekka` の `cargo build`・`cargo cinstall --prefix="$SEKKA_PREFIX" --libdir=lib`・`cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`、`fcitx5-sekka` の cmake configure/build/install と `ctest`、`e2e` の `pytest`。PLAN.md の Project verify と矛盾しない形で）、E2E の安全（`e2e/conftest.py` の隔離だけを使う、`dbus-run-session` は使わない、`~/.config/fcitx5` に書かない）、言語の規則（公開サブツリー内のコメントは英語、それ以外の文書・`e2e/`・コミットメッセージは日本語）、そして行頭の `@.specify/memory/constitution.md`。`.claude/CLAUDE.md` が `@../AGENTS.md`・`@../WORKFLOW.md` を読み込むので、それらの内容は写さない。spec-kit の「Auto-generated」「Active Technologies」などの雛形の見出しは残さない。
- `PUBLISHING.md`（日本語）: 「なぜミラーなのか」の理由を、GSD Path がパイプラインの状態と成果物を `.project/` に置き、コードと一緒にモノレポへコミットする（ship が `.project/` だけのコミットを作る）ので、それを公開から外すためにモノレポを canonical に保つ、という趣旨に書き換える。冒頭の表の「公開しない」行に `.project/` を足す。`.planning/` は移行前の凍結した履歴として公開しない、と書いてよい。ミラーの手順・`tools/mirror.sh` の説明は変えない。
- 公開ミラーへの push、公開タグ、バージョン更新はしない（Scope: out）。`tools/mirror.sh` も実行しない。
- コードは変えない。この task は E2E を走らせない。

## Interface contract

- None

## Intent coverage

- SC6
- SC7

## Acceptance criteria

1. SC7: レビュー対象 HEAD で `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)'` の出力が0行で、`.specify/memory/constitution.md` は残っている（DOCS-AUDIT 行11〜17）。
2. SC6（CLAUDE.md・PUBLISHING.md 分）: ルートの `CLAUDE.md` が実際の構成（`libsekka/`・`fcitx5-sekka/`・`e2e/`・`tools/`）とコマンドを書き、`@.specify/memory/constitution.md` の import を持ち、spec-kit の雛形（`# Add commands for`、`src/`・`tests/` の構成）が残っていない（DOCS-AUDIT 行6）。`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いていて、「GSD はコードと `.planning/` を1コミットで進める前提」の文が残っていない（DOCS-AUDIT 行5）。
3. files に無い `.planning/`・`specs/`・`.claude/` の path に差分が無い。

## Verify

```bash
! git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)' && test -f .specify/memory/constitution.md && grep -qx '@.specify/memory/constitution.md' CLAUDE.md && ! grep -qF 'Add commands for' CLAUDE.md && grep -qF 'libsekka/' CLAUDE.md && grep -qF 'fcitx5-sekka/' CLAUDE.md && grep -qF 'e2e/' CLAUDE.md && grep -qF 'tools/' CLAUDE.md && grep -qF 'dbus-run-session' CLAUDE.md && grep -qF '.project/' PUBLISHING.md && grep -qF 'GSD Path' PUBLISHING.md && ! grep -qF 'GSD はコードと `.planning/` を1コミットで進める前提' PUBLISHING.md
```

Heavy: no

## Log

- 2026-11-25 — created by planner
