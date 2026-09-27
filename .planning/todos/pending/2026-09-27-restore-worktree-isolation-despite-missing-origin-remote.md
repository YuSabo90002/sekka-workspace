---
created: 2026-09-27T00:37:20.356Z
title: Restore worktree isolation despite missing origin remote
area: tooling
severity: minor
files:
  - .claude/gsd-core/bin/lib/worktree-base-ref.cjs:410-446
  - .claude/settings.local.json:209
  - tools/mirror.sh:21-22
---

## Problem

This repo has remotes `workspace` (canonical private monorepo), `fcitx5-sekka-public`
and `libsekka-public`, but none named `origin`. `evaluateWorktreeBaseDegrade`
(worktree-base-ref.cjs) resolves the harness fork base only via `origin/HEAD`
(direct rev-parse, then `symbolic-ref refs/remotes/origin/HEAD`). Both fail, so
`worktree.base-check` always returns `shouldDegrade: true / reason: fork-ref-unknown`
(#683) and every execute-phase falls back to `ISOLATION=none` — sequential
execution on the main working tree. `parallelization: true` in config never takes effect.

Side effects observed across v1.0/v1.1:
- The run-scoped isolation sentinel flips back to `harness-worktree` between
  queries (`init.execute-phase`, even a read-only `dispatch-isolation --json`),
  so the Agent() PreToolUse hook blocks gsd-executor dispatch for missing
  `isolation="worktree"`. Current workaround: run
  `query dispatch-isolation --raw --phase <N> --plan <id> --force-isolation none`
  right before every dispatch and never call `--json` afterwards.
- Executor prompts need a hand-written `<project_root_pin>` guard and an
  "isolation disabled is expected" note so the executor does not treat it as an anomaly.

`settings.local.json` already sets `worktree.baseRef: "head"`, but in
harness-worktree mode that value is ignored (#3659, upstream claude-code#44965);
it only short-circuits the check in `orchestrator-worktree` mode.

## Solution

Candidates (evaluate in this order):

1. **Switch isolation mode to `orchestrator-worktree`.** With `baseRef: "head"`
   already set, `evaluateWorktreeBaseDegrade` returns `baseref-head` (no degrade)
   and GSD runs `git worktree add <path> <HEAD>` itself — no remote needed.
   Check how the mode is configured (see worktree-safety.cjs /
   capability-registry.cjs) and whether the PreToolUse hook accepts it.
2. **Add an `origin` remote** (e.g. same URL as `workspace`, or rename
   `workspace` → `origin`) and `git remote set-head origin master`. Caveat: the
   fork base is then `origin/HEAD`, so HEAD must equal it or the check degrades
   again with `head-diverged-from-fork` — i.e. push to the remote before every
   execute-phase. `tools/mirror.sh` only uses the `*-public` remotes, so a
   rename of `workspace` should not affect publishing, but verify CI/docs.
3. Upstream: propose making the fork-base remote configurable in gsd-core
   instead of hard-coding `origin`.

Done when `gsd_run query worktree.base-check` returns `shouldDegrade: false`
and a parallel wave dispatches without `--force-isolation none`. Then update
memory `gsd-sequential-no-remote` accordingly.
