---
phase: 02-core-conversion-flow
plan: 02
subsystem: infra
tags: [nix, flake, devshell, python, jeepney, pytest, e2e]

# Dependency graph
requires:
  - phase: 02-core-conversion-flow (plan 01)
    provides: ROADMAP Phase 2 成功基準の改訂（D-50）
provides:
  - devShell の nativeBuildInputs に jeepney + pytest を束ねた Python 環境
  - e2e/pytest.ini（[pytest] セクション、e2e/slow マーカー宣言）
  - jeepney / pytest の Package Legitimacy Gate 承認記録
affects: [02-03, 02-04, 02-05以降のE2Eハーネス実装プラン全体]

# Actuals (#2632)
actuals:
  tokens: 190
  tasks: 2
  commits: 1

tech-stack:
  added: [jeepney 0.9, pytest 9.0.2, python3.withPackages]
  patterns: ["flake.nix nativeBuildInputs へのセクションコメント区切り1エントリ追加規約"]

key-files:
  created:
    - e2e/pytest.ini
  modified:
    - flake.nix

key-decisions:
  - "jeepney / pytest（ともに02-RESEARCH.md Package Legitimacy Auditで[SUS]、理由はunknown-downloadsのみ）の追加をユーザーが「承認する」と明示回答。gate=\"blocking-human\"のPackage Legitimacy Gateはこの回答をもって解消済みとして記録する"
  - "pytest.ini は e2e/ ディレクトリ直下に新設（pytest e2e/ 実行時の引数祖先がe2e/になるため設定が拾われる）"

requirements-completed: [FR-001]

coverage:
  - id: D1
    description: "devShell の中で jeepney と pytest が import・実行できる（Package Legitimacy Gate承認込み）"
    requirement: "FR-001"
    verification:
      - kind: integration
        ref: "direnv exec . python3 -c \"import jeepney, pytest\""
        status: pass
      - kind: integration
        ref: "direnv exec . pytest --version"
        status: pass
    human_judgment: true
    rationale: "Task 1 は checkpoint:human-verify (gate=blocking-human) のPackage Legitimacy Gate。人間の承認そのものが成果物の一部であり、実行結果のpass/failだけでは承認の事実を代替できないため、監査目的でhuman_judgment: trueとして残す（承認は本SUMMARY作成時点で既に得ている）"
  - id: D2
    description: "flake.nix の既存9エントリを保持したまま E2E用 Python 環境を1エントリとして追加"
    requirement: "FR-001"
    verification:
      - kind: unit
        ref: "grep -qF <entry> flake.nix (9エントリ全件ループ)"
        status: pass
    human_judgment: false
  - id: D3
    description: "e2e/pytest.ini が [pytest] セクションと e2e/slow マーカーを宣言し、watchモードのフラグを含まない"
    requirement: "FR-001"
    verification:
      - kind: unit
        ref: "grep -qF '[pytest]' e2e/pytest.ini && grep -q '^\\s*e2e:' e2e/pytest.ini && ! grep -qE '(--looponfail|(^|[[:space:]])-f([[:space:]]|$))' e2e/pytest.ini"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-09-22
status: complete
---

# Phase 2 Plan 2: E2Eハーネス用devShell環境の整備 Summary

**jeepney/pytestのPackage Legitimacy Gateをユーザー承認で通過し、flake.nixのnativeBuildInputsに`python3.withPackages`を1エントリ追加、`e2e/pytest.ini`を新設した**

## Performance

- **Duration:** 15 min（うちPackage Legitimacy Gateのチェックポイント待機を含む、継続実行分）
- **Started:** 前回セッションでTask 1のチェックポイント提示（承認待ち）
- **Completed:** 2026-09-22T15:20:58Z
- **Tasks:** 2 (Task 1: チェックポイント承認記録, Task 2: 実装)
- **Files modified:** 2 (flake.nix 改訂, e2e/pytest.ini 新規)

## Accomplishments
- jeepney / pytest（02-RESEARCH.md Package Legitimacy Audit の`[SUS]`判定2件）の正当性確認チェックポイントをユーザーが「承認する」と回答し通過
- `flake.nix` の `nativeBuildInputs` に `# E2Eテスト (Python)` セクションを立て、`(python3.withPackages (ps: with ps; [ jeepney pytest ]))` を1エントリとして追加。既存9エントリ（rustToolchain, cargo-c, rust-cbindgen, pkg-config, cmake, extra-cmake-modules, gcc, gtest, nkf）は無傷
- `e2e/pytest.ini` を新設。`[pytest]` セクション、`testpaths = .`、`python_files`/`python_functions`、`e2e`/`slow` マーカー、`addopts = -ra` を設定。watchモードのフラグ（`--looponfail`, `-f` 等）は含めていない
- `direnv exec . python3 -c "import jeepney, pytest"` と `direnv exec . pytest --version` がともに devShell 内で成功することを実機確認

## Task Commits

Task 1（チェックポイント）はコード変更を伴わないため単独コミットは無い。承認の事実は本SUMMARYと以下のコミットのコミットメッセージに記録した。

1. **Task 2: devShellにPython/E2E依存を追加し、pytest.iniを新設** - `e43e303` (feat)

**Plan metadata:** 本コミットで確定（`docs(02-02)`コミットは以降のステップで作成）

## Files Created/Modified
- `flake.nix` - `nativeBuildInputs` に `# E2Eテスト (Python)` セクションと `python3.withPackages (ps: with ps; [ jeepney pytest ])` を追加。既存9エントリは削除・並べ替えなし
- `e2e/pytest.ini` - 新規。pytest設定（`[pytest]`, testpaths, python_files/functions, markers: e2e/slow, addopts=-ra）

## Decisions Made
- Package Legitimacy Gate（Task 1, `gate="blocking-human"`）: ユーザーが「承認する」と明示回答したため、jeepney / pytest の devShell への追加を実行した。このゲートは `workflow.auto_advance` が有効でも自動承認されない設計どおり、人間の明示応答を待って解消した
- `e2e/pytest.ini` の配置先は `e2e/` ディレクトリ直下（`pyproject.toml` の `[tool.pytest.ini_options]` ではなく独立ファイル）。02-PATTERNS.md / 02-VALIDATION.md の両方が同じ位置を指定していたためそれに従った

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. Task 1 のチェックポイントは前回実行で提示され、本セッション冒頭でユーザーの承認（「承認する」）を受けて解消済みの状態から再開した。

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- devShell に jeepney / pytest が揃い、`direnv exec . pytest ...` が使える状態になった。02-03 以降のE2Eハーネス実装プラン（`e2e/conftest.py` 等）の verify コマンドが実行可能になる
- ブロッカーなし

---
*Phase: 02-core-conversion-flow*
*Completed: 2026-09-22*

## Self-Check: PASSED

- FOUND: flake.nix
- FOUND: e2e/pytest.ini
- FOUND: .planning/phases/02-core-conversion-flow/02-02-SUMMARY.md
- FOUND commit: e43e303
- Re-ran plan-level `<verification>`: import jeepney/pytest pass, `pytest --version` pass, 9 existing flake.nix entries intact, pytest.ini markers present with no watch-mode flags
