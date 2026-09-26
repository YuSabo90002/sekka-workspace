---
phase: 07-verification-docs
plan: 04
subsystem: documentation
tags: [readme, spec-kit, dictionary-path, standardpaths, xdg]

requires:
  - phase: 06-standardpaths
    provides: DictionaryPath / UserDictionaryPath の StandardPaths 探索実装（sekkadictpath.h/.cpp、sekkaconfig.h のツールチップ、D-121〜D-128）
provides:
  - fcitx5-sekka README（日英）の設定表の既定値訂正と「辞書の探索」節（探索順・明示指定・0444・通知・旧既定値・NixOS）
  - libsekka README（日英）の dump 例の正しいユーザー辞書パス
  - specs/001-fcitx5-sekka-impl/{spec.md,quickstart.md,research.md} の辞書パス記述の探索仕様への同期
affects: [07-verification-docs (E2E プラン07-01〜07-03とは独立。文書は Phase 6 実装済み仕様の記述)]

actuals:
  tokens: 3367
  tasks: 2
  commits: 2
  plan_head_before: 4c1981c93412cc28c10f96bc967bf0bff98ad445

tech-stack:
  added: []
  patterns: []

key-files:
  created: []
  modified:
    - fcitx5-sekka/README.md
    - fcitx5-sekka/README.en.md
    - libsekka/README.md
    - libsekka/README.en.md
    - specs/001-fcitx5-sekka-impl/spec.md
    - specs/001-fcitx5-sekka-impl/quickstart.md
    - specs/001-fcitx5-sekka-impl/research.md

key-decisions:
  - "「辞書の探索」節（日英）は `## マスター辞書` / `## The master dictionary` の直後、`## 設定` / `## Configuration` の直前に置いた（07-CONTEXT.md の Claude's Discretion に従い、置き場所は執筆時に決定）"
  - "NixOS への言及は各 README・spec 文書とも1文（`XDG_DATA_DIRS` に prefix の share が載っていれば設定不要）に限定し、Nix パッケージの導入手順（属性名・インストールコマンド）は一切書かなかった（D-140、Out of Scope）"
  - "quickstart.md の辞書配置例は `sudo cp` から `install -D -m 0444` へ全面置換し、システム全体用とユーザー専用（`${XDG_DATA_HOME:-$HOME/.local/share}` 使用、システム辞書より優先）の2通りを示した"

requirements-completed: [DOC-01]

coverage:
  - id: D1
    description: "fcitx5-sekka README（日英）の設定表の既定値が実態（辞書パス=空・自動探索、ユーザー辞書パス=$XDG_DATA_HOME/fcitx5/sekka/user-dict.db）に一致し、「辞書の探索」節が探索順・明示指定・0444・通知・旧既定値・NixOSを日英同一内容で説明する"
    requirement: "DOC-01"
    verification:
      - kind: other
        ref: "07-04-PLAN.md Task 1 <verify> (grep によるトークン/見出し/表/節順序チェック、2本とも通過)"
        status: pass
    human_judgment: true
    rationale: "grep によるトークン存在・節順序・行数の機械チェックは通したが、日英の言い回しが自然で意味的に対応しているかは人のレビューが必要（07-VALIDATION.md Manual-Only）"
  - id: D2
    description: "libsekka README（日英）の dump 例が正しいユーザー辞書パスを指し、spec.md/quickstart.md/research.md が探索仕様（探索順・明示指定・0444・CR-01）に揃い、辞書パスに関係しない文書（data-model.md/tasks.md/plan.md/checklists/contracts）には触れていない"
    requirement: "DOC-01"
    verification:
      - kind: other
        ref: "07-04-PLAN.md Task 2 <verify> (dump例の1行差分チェック、FR-004/005・quickstart・research.mdのトークン+diffハンク範囲チェック、無関係文書のdiff --quiet確認、全て通過)"
        status: pass
    human_judgment: true
    rationale: "diffの範囲・トークン存在は機械的に確認済みだが、FR-004/FR-005の規範文の文体・意味の妥当性は人のレビューが必要（07-VALIDATION.md Manual-Only）"

duration: 単一セッション
completed: 2026-09-27
status: complete
---

# Phase 7 Plan 4: fcitx5-sekka/libsekka README と spec 文書を辞書探索仕様に同期 Summary

**README（日英）の設定表の既定値を実態（辞書パスは空で自動探索、ユーザー辞書パスは `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）に訂正し、探索順・明示指定による上書き・0444の条件を説明する「辞書の探索」節を新設。libsekka の `dump` 例と spec 文書3本（spec.md/quickstart.md/research.md）も同じ仕様に揃えた。**

## Performance

- **Duration:** 単一セッション
- **Started:** 2026-09-27
- **Completed:** 2026-09-27
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments

- `fcitx5-sekka/README.md` / `README.en.md`: 設定表の辞書パス行を「空（自動で探す）」、ユーザー辞書パス行を `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（未設定時 `~/.local/share/fcitx5/sekka/user-dict.db`）に訂正し、`fcitx5/` の段が抜けていた v1.0 以来の誤記を解消。`## マスター辞書` の直後・`## 設定` の直前に「辞書の探索」/「Dictionary search」節を新設し、探索順3段・ユーザー側の優先配置・0444と拒否時の次候補進行・見つからないときの通知・明示指定の非フォールバック・v1.0旧既定値の空扱い・NixOSの1文を日英同一内容で記述
- `libsekka/README.md` / `README.en.md`: `dump` の例のパスを `~/.local/share/fcitx5/sekka/user-dict.db` に修正（各ファイル1行のみの差分）
- `specs/001-fcitx5-sekka-impl/spec.md`: FR-004 に探索順・明示指定時の非フォールバック・v1.0旧既定値の扱い・ユーザー辞書既定パスを追記、FR-005 に0444要件・NixOS等での配置先・CR-01（書き込み可能な候補のロード拒否）を追記
- `specs/001-fcitx5-sekka-impl/quickstart.md`: §3「辞書の配置」の `sudo cp` 例を `install -D -m 0444` によるシステム全体用／ユーザー専用の2例に置換。トラブルシューティングを「探した場所の通知を確認」に更新し、「辞書を拒否したという通知が出る」（`chmod 444` での対処）を新設
- `specs/001-fcitx5-sekka-impl/research.md`: §8 のパス表をStandardPaths探索の記述に更新し、`**決定**` 直後にv1.1での変更点を1文追加

## Task Commits

Each task was committed atomically:

1. **Task 1: fcitx5-sekka の README（日英）の設定表と「辞書の探索」節** - `706a8bd` (docs)
2. **Task 2: libsekka README の dump 例と spec 文書3つ** - `0617322` (docs)

## Files Created/Modified

- `fcitx5-sekka/README.md` - 設定表2行の訂正、「辞書の探索」節の新設
- `fcitx5-sekka/README.en.md` - 同上（英語版）
- `libsekka/README.md` - `dump` 例のパス修正（1行）
- `libsekka/README.en.md` - 同上（英語版）
- `specs/001-fcitx5-sekka-impl/spec.md` - FR-004/FR-005 を探索仕様に更新
- `specs/001-fcitx5-sekka-impl/quickstart.md` - §3 の配置手順とトラブルシューティングを更新
- `specs/001-fcitx5-sekka-impl/research.md` - §8 のパス表を更新

## Decisions Made

- 「辞書の探索」節の置き場所は `## マスター辞書` の直後・`## 設定` の直前とした（Claude's Discretion。既存の節の流れ「操作→依存→ビルド→マスター辞書→設定」に自然につながる位置）
- NixOS への言及は各文書1文に限定し、Nix の導入手順（`environment.systemPackages` 等の属性名やインストールコマンド）は一切書かなかった（D-140、Out of Scope）
- quickstart.md の配置例は `install -D -m 0444` の1コマンドに統一し、mkdir+cp の2段階だった旧例より権限設定の失念を防げる形にした

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 7 の DOC-01 要件は本プランで満たされた。E2E プラン（07-01〜07-03）とは独立して完了しており、依存関係はない
- README の変更は次回の subtree push（PUBLISHING.md）で公開リポジトリ（fcitx5-sekka / libsekka、English-facing ミラー）に反映される。公開側の読者に届くのは次回の push 後
- 人のレビュー（07-VALIDATION.md Manual-Only）で見てほしい点:
  - 「辞書の探索」節（日英）の言い回しが自然で、D-139〜D-140の各項目を過不足なく説明しているか
  - 日英の対応（D-143）: 情報量は完全一致させたが、英語表現が技術文書として自然か（とくに「候補を飛ばして次を試す」のニュアンスの訳）
  - FR-004/FR-005 の新しい規範文（MUST/MUST NOT）が既存の spec.md の文体と違和感なく続いているか
  - quickstart.md の `install -D -m 0444` 例のクォート（`"${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5/sekka/master-dict.db"`）が読み手にとって分かりやすいか

### FR-004 / FR-005 の新しい本文（申し送り）

FR-004（辞書ファイルパス）: 既存の1文（設定フレームワーク経由の提供）に続けて、(a) 空のときの3段探索順（`$XDG_DATA_HOME/fcitx5` → `$XDG_DATA_DIRS` の各 `fcitx5` → fcitx5 インストール先）、(b) 明示指定は探索せず非フォールバック、(c) v1.0旧既定値は空と同じ扱い・設定ファイル不変、(d) 見つからないときの探した場所つき通知、(e) ユーザー辞書既定パス、(f) 再起動なし反映、を追記。末尾に「（v1.1: PATH-01〜07 / USER-01〜03）」を付記。

FR-005（辞書フォーマット）: 既存の前半（KVS形式・不変フォーマットの説明）と末尾のD-61（ユーザー辞書はsledのまま）は残し、「root所有・読み取り専用のシステム領域（例: /usr/share）に置けなければならない」を、(a) 0444で置けること、(b) 置き場所はFR-004の探索順のどこでもよく`/usr/share`を持たない環境（NixOS等）は`XDG_DATA_DIRS`上のprefixに置けること、(c) 実行ユーザーから書き込み可能なマスター辞書はSIGBUS回避のためロード拒否（MUST・CR-01）、探索中は拒否・破損・読めない候補を通知して次候補へ進むこと、に置き換え。

### 「辞書の探索」/「Dictionary search」節の最終本文の要約（D-143 確認結果）

日英とも同じ7要素を同じ順序で記述した: (1) 導入（設定が空のとき探索する旨）、(2) 探索順3段、(3) ユーザー側配置と優先、(4) 0444要件と拒否時の次候補進行、(5) 見つからないときの探した場所つき通知、(6) 明示指定は探索せず非フォールバック、(7) v1.0旧既定値は空扱い、(8) NixOSの1文。日本語版は「探索せず」「フォールバックしない」「次の候補」「探した場所」「空と同じ」の語句をそのまま使用、英語版は「without searching」「does not fall back」「next candidate」「searched locations」「same as empty」に対応させた。情報量・順序は完全一致（D-143満たす）。

## Self-Check: PASSED

- `fcitx5-sekka/README.md` — FOUND
- `fcitx5-sekka/README.en.md` — FOUND
- `libsekka/README.md` — FOUND
- `libsekka/README.en.md` — FOUND
- `specs/001-fcitx5-sekka-impl/spec.md` — FOUND
- `specs/001-fcitx5-sekka-impl/quickstart.md` — FOUND
- `specs/001-fcitx5-sekka-impl/research.md` — FOUND
- commit `706a8bd` (docs) — FOUND in `git log --oneline --all`
- commit `0617322` (docs) — FOUND in `git log --oneline --all`
- Task 1 `<verify>` (2 automated checks) — both passed
- Task 2 `<verify>` (2 automated checks) — both passed

---
*Phase: 07-verification-docs*
*Completed: 2026-09-27*
