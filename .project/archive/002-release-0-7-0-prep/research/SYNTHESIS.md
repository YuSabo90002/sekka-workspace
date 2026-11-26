# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled. -->
<!-- Quick lane (INTENT.md `Lane: quick`): research and decide were skipped; this file holds Settled lines only. -->

## Settled

- 版の番号 — libsekka・fcitx5-sekka とも 0.7.0（INTENT.md Scope: out「Q1: (a) 両方とも 0.7.0」、SC3）
- 公開の push とタグ — ship 後の手作業、軽量タグ `v0.7.0`、GitHub Release は作らない（INTENT.md Constraints「公開」、Scope: out Q2）
- 公開用メッセージ — `tools/mirror.sh` に `--messages <dir>` を足し、指定の無い非 ASCII メッセージは再生前に止める（INTENT.md SC1、E1〜E5、DOCS-AUDIT #1 fix-code）
- commitlint — Conventional の11種類に加えて `plan`・`ship`・`integrate` と `T` + 数字3桁を通す（INTENT.md SC2、E6、DOCS-AUDIT #4 fix-code）
- 文書 — PUBLISHING.md・CLAUDE.md・憲章を DOCS-AUDIT #2・#3・#5〜#9 の裁定どおり直す（INTENT.md SC4）
- 検証の環境 — Verify は使い捨て worktree で、`SEKKA_PREFIX="$PWD/.sekka-prefix"` に設定し直し `PKG_CONFIG_PATH` の前に足して cinstall からビルドする（M001 の archive `001-double-caps-and-cleanup` の project Verify と evidence-pitfalls、evidence-codebase.md）
- E2E の安全 — `e2e/conftest.py` の隔離だけを使う（INTENT.md Constraints）

## For the planner

- **Wave-1 blockers**: `tools/mirror.sh` のテストを pytest から subprocess で一時リポジトリに対して実行できること（INTENT.md Risks: guard は Verify の外の subprocess を見ない）
- **Walking skeleton**: T001 が mirror.sh・commitlint・文書を直してテストを足し、T002 が版を 0.7.0 にして project Verify を通す
- **Pitfalls → tasks**: commitlint の判定を ci.yml のシェルとテストに二重に書くとずれる → T001 は判定を1か所（スクリプト）に置き、ci.yml とテストの両方がそれを使う。Cargo.lock は手で書き換えず `cargo` に更新させる → T002。metainfo の新しい release 行は先頭（0.6.0 の上）に足す → T002

## User rulings

- 版の番号 → 「Q1-Q6: 全部 recommended」（Q1 (a) 両方 0.7.0）
- 境界と禁止 → 「E1-E7, N1-N4: 全部 recommended」

## Still unknown

- なし
