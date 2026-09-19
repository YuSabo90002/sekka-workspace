# Ingest Synthesis Summary

MODE: new
CLASSIFICATIONS_DIR: .planning/intel/classifications/
Source: all 8 docs come from `specs/001-fcitx5-sekka-impl/` (a single spec-kit feature directory).

## Doc counts by type

- ADR: 0
- SPEC: 6 (spec.md, plan.md, research.md, data-model.md, contracts/libsekka-capi.md, tasks.md)
- PRD: 0
- DOC: 2 (quickstart.md, checklists/requirements.md)

## Decisions locked

- Count: 0
- No ADR-classified documents in this batch. See `decisions.md` for detail and pointer to where architectural-choice content actually lives (constraints.md, unlocked).

## Requirements extracted

- Count: 0 REQ-* entries
- No PRD-classified documents in this batch. See `requirements.md` for detail; functional requirements FR-001..FR-016 and success criteria SC-001..SC-007 exist in spec.md but were classified SPEC (not PRD) by gsd-doc-classifier, so they were extracted into `constraints.md` instead, per this synthesizer's rule of applying the classifier's assigned type as-is.

## Constraints (from SPECs)

- Count: 34 entries across 6 source SPEC documents
- Breakdown by type:
  - schema: 10 (data-model.md entities x7, research.md KVS format + XDG paths x2, spec.md entity overview x1)
  - api-contract: 11 (libsekka-capi.md sections x9, research.md C-ABI approach + fcitx5-frontend pattern x2)
  - protocol: 5 (research.md dict-pipeline + romaji conversion x2, spec.md FR block + edge cases x2, tasks.md phase dependencies x1)
  - nfr: 8 (research.md fuzzy-search + test-strategy x2, plan.md tech-context + constitution-check + project-structure x3, spec.md success-criteria + assumptions + dependencies x3)
- See `constraints.md`.

## Context topics (from DOCs)

- Count: 5 topics (前提条件/ビルド環境, ビルド手順, 使い方, テスト実行, トラブルシューティング — all from quickstart.md; plus 仕様書品質チェックリスト結果 from checklists/requirements.md)
- See `context.md`.

## Conflicts

- Blockers: 0
- Competing variants: 0
- Auto-resolved: 0
- Cycle detection: no cycles found in cross_ref graph (8 nodes, all forward edges)
- Full detail: `.planning/INGEST-CONFLICTS.md`

## Notes for downstream consumer (gsd-roadmapper)

- This ingest set has no ADRs and no PRDs — only implementation-level SPEC and supporting DOC content from one already-completed spec-kit feature (`001-fcitx5-sekka-impl`). tasks.md indicates all 52 tasks (T001-T052) are marked `[x]` complete in the source repo.
- Treat `constraints.md` as the primary source of both functional requirements (FR-001..FR-016, type: protocol) and non-functional constraints (SC-001..SC-007, performance/resource limits, type: nfr) for this feature, since no PRD/ADR layer exists to separate them out.
- No LOCKED decisions exist anywhere in this intel set — any future ADR introduced for this project will not conflict with a LOCKED decision from this ingest.

## Per-type intel files

- .planning/intel/decisions.md
- .planning/intel/requirements.md
- .planning/intel/constraints.md
- .planning/intel/context.md
