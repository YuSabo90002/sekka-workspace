---
created: 2026-09-27T00:37:20.356Z
title: Decide phase branch model and restore worktree isolation without origin
area: tooling
severity: minor
files:

  - .claude/gsd-core/bin/lib/worktree-base-ref.cjs:410-446
  - .claude/gsd-core/workflows/execute-phase.md:268-303
  - .claude/gsd-core/bin/lib/commands.cjs:1786-1925
  - .claude/gsd-core/bin/lib/host-integration.cjs:50-65
  - .claude/gsd-core/workflows/complete-milestone.md:620-630
  - .claude/settings.local.json:209
  - .planning/config.json
  - tools/mirror.sh:21-22

audit_acknowledged:
  milestone: v1.2
  at: 2026-09-27
---

## Problem

Worktree isolation and phase-branch creation cannot be fixed separately: both
depend on *where a branch is forked from*, and gsd-core answers that with
`origin/<default>` in every place. This repo has remotes `workspace` (canonical
private monorepo), `fcitx5-sekka-public`, `libsekka-public` — but no `origin`.

### 1. Worktree isolation (the original symptom)

`evaluateWorktreeBaseDegrade` (worktree-base-ref.cjs) resolves the harness fork
base only via `origin/HEAD`. It fails → `worktree.base-check` always returns
`shouldDegrade: true / reason: fork-ref-unknown` (#683) → every execute-phase
runs `ISOLATION=none` (sequential on the main tree). Side effects: the isolation
sentinel flips back to `harness-worktree` between queries and the Agent()
PreToolUse hook blocks dispatch; workaround is `query dispatch-isolation --raw
--phase <N> --plan <id> --force-isolation none` right before every dispatch.
`worktree.baseRef: "head"` (settings.local.json) is ignored in harness mode (#3659).

Even with `origin` present, harness mode needs **HEAD == origin/HEAD**,
otherwise it degrades with `head-diverged-from-fork`. During a phase HEAD is the
phase branch carrying unpushed discuss/plan commits, so harness worktrees would
fork from a base that lacks the PLAN files. Adding `origin` alone does not fix it.

### 2. Phase branch base (branching_strategy: "phase")

Past history (reflog) shows phase branches were **stacked**: 01.1 → 01.2 → …
→ 05, merged to master only at milestone end; v1.1 likewise 06 → 07. The
current gsd-core no longer supports that shape:

- `commit` (discuss/plan artifacts, commands.cjs #1278/#4055): creates the phase
  branch at HEAD **only when the current branch is the resolved base
  (`master`)**. If you are still on the previous phase branch, it does not
  create a branch and commits the new phase's artifacts onto the previous
  phase's branch (warning only) → phases get mixed.
- `execute-phase` handle_branching (#2916): forks a new phase branch from
  `origin/<default>`; with no `origin` it **errors out** ("Refusing to create
  '$BRANCH_NAME' off current HEAD"). It only works today because the branch
  already exists from the commit-time creation.
- If you switch back to `master` before the next phase while the previous phase
  is not merged, the new branch lacks the previous phase's code.
- `complete-milestone` handle_branches merges all phase branches into the base
  at the end — this assumes independent branches off base, not a stack.

So gsd-core's model is: **phase branch off the default branch → merge (and
push) into it at phase end → next phase starts from the updated default
branch.** The project currently merges only at milestone end.

## Solution

Decide the branch model first, then isolation follows from it:

1. **Branch model.** Adopt "merge each phase into `master` at phase completion
   (before the next discuss-phase)" so every phase branch forks from an
   up-to-date `master` — matches commit-time and execute-phase creation and
   removes the stacking/mixing risk. Alternative: `branching_strategy: "none"`
   (commit straight to master) or `"milestone"` (one branch per milestone,
   which reproduces the old stacking without per-phase branches). Weigh
   against the subtree mirror flow ([[publish-via-subtree-mirror]]).
2. **Fork base / remote.** execute-phase needs `origin/<default>`: add an
   `origin` remote (same URL as `workspace`, or rename `workspace` → `origin`;
   `tools/mirror.sh` only uses `*-public`) and `git remote set-head origin
   master`, and push `master` after each phase merge so `origin/master ==
   master`. Or patch/configure gsd-core to resolve the base from a configurable
   remote / local `master`.
3. **Isolation.** Harness mode is structurally incompatible with committing
   plans on a phase branch (fork base must equal HEAD). The consistent option
   is `orchestrator-worktree` (GSD runs `git worktree add <path> <HEAD>`,
   `baseRef: "head"` honored → `baseref-head`, no degrade). Verify whether the
   Claude host can use it — isolation is host-declared in host-integration.cjs,
   not a plain config key. If not available, accept `none` and fix only the
   sentinel flip-back.

Done when: a new phase's discuss → plan → execute creates its branch from an
up-to-date `master` without errors, `worktree.base-check` returns
`shouldDegrade: false` (or `none` is chosen deliberately and dispatch no longer
needs `--force-isolation none`), and memory `gsd-sequential-no-remote` is updated.
