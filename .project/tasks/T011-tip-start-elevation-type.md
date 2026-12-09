---
id: T011
title: TIP のサーバの起動判定にトークンの昇格の種類を足し、UAC が切れた環境の High の TIP からもサーバを起こす（P002）
wave: 6
deps: [T005, T008]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/start_policy.rs
  - windows-sekka/tip/src/launch.rs
---

# T011 — TIP のサーバの起動判定にトークンの昇格の種類を足し、UAC が切れた環境の High の TIP からもサーバを起こす（P002）

## Context

final review（Reviewed HEAD c46e51396da34024643d86868ad792d98e0781b1）の patch。この task は PATCH-FINDINGS.md の **P002**（`.project/review/FINAL.md` SC6）を直す。今の起動判定 `may_start_server`（`windows-sekka/tip/src/start_policy.rs`）は INTENT の E11（C1「サーバを起こすのは Medium の TIP だけ」）どおりに High の TIP を一律に起こさないため、UAC が切れた（`EnableLUA=0`）作者の VM では普通に開いたメモ帳の TIP も High で動き、SC6-3 が否になった。

**この task は INTENT の訂正 C3 が承認されるまで dispatch してはならない。** 利用者の裁定（verbatim、2026-12-09）は E11 について「(b)」— 昇格の種類が既定（`TokenElevationTypeDefault`）の High の TIP からはサーバを起こし、`TokenElevationTypeFull`（管理者として実行）・Low・AppContainer からは引き続き起こさない — と、進め方について「(1)」— この patch の計画をまず承認し、build を始めてすぐ block し、build recovery で define に戻って INTENT に訂正 C3（E11 を (b) のとおりに）と C4（E7 の Detail）を入れ、plan の build-repair の再承認を経て build する。今の INTENT の E11 の Detail（「管理者として実行したアプリ（High）… の TIP は起こさない」）のままではこの task は E11 に反するので、C3 が INTENT.md の `## Corrections` に載り define が承認された後にだけ走らせる。

P002 の Evidence（verbatim）: SC6-3 否。UAC が切れた（昇格の種類が既定の）環境では、利用者が普通に開いたアプリの TIP も High で動き、E11 の起動判定がサーバを起こさないため、メモ帳から打ち始めてもサーバが起こされず変換できるようにならない。

P002 の Fix direction（verbatim）: 利用者の裁定「(b)」を define の訂正で INTENT の E11 に入れたうえで（このレビューでは適用しない）、TIP の起動判定をトークンの昇格の種類も見る形に直す: `launch.rs` で `GetTokenInformation(TokenElevationType)` を読み、`may_start_server` を「AppContainer でなく、Medium、または High でも昇格の種類が `TokenElevationTypeDefault`」なら起こし、`TokenElevationTypeFull`（管理者として実行）・Low・AppContainer は起こさない形にする。`start_policy.rs` の `e11_` テストに High + Default は起こす・High + Full は起こさないの行を足す。直した artifact で作者が UAC の切れた VM で SC6-1〜SC6-3 を取り直し、記録欄に書いて PR に貼る。

## Approach

- 判定は `windows-sekka/tip/src/start_policy.rs` の純粋な関数のまま（`#[cfg(windows)]` を付けない。Linux でビルドとテストが走る）。昇格の種類を表す OS に依らない型（例: `pub enum Elevation { Default, Full, Limited, Unknown }`、Windows の `TOKEN_ELEVATION_TYPE` には依存しない）を足し、`may_start_server` がそれを受け取る形にする（例: `pub fn may_start_server(integrity_rid: u32, elevation: Elevation, is_app_container: bool) -> bool`）。規則: AppContainer でなく、かつ（整合性が Medium（`MEDIUM_RID..HIGH_RID`）、または整合性が High の段（`HIGH_RID <= rid < 0x4000`、System より下）で昇格の種類が Default）なら `true`。`Full`（管理者として実行）・`Limited` の High、Low・Untrusted・System 以上、AppContainer はどの段でも `false`。Medium は昇格の種類に依らず今どおり起こす（UAC が有効な普通のアプリは Medium + Limited）。`Unknown`（読めない・未知の値）は Default と見なさない（High なら起こさない）。
- `windows-sekka/tip/src/launch.rs` の `token_level` で、既存の `TokenIsAppContainer`・`TokenIntegrityLevel` に加えて `GetTokenInformation(token, TokenElevationType, …)` で `TOKEN_ELEVATION_TYPE`（`windows::Win32::Security`、feature `Win32_Security` は workspace にすでにある）を読み、`TokenElevationTypeDefault`／`TokenElevationTypeFull`／`TokenElevationTypeLimited` を `start_policy` の型に写す（他の値と読み取りの失敗は `Unknown`。昇格の種類が読めないだけで Medium の TIP が起こさなくならないようにする）。`this_process_may_start_server` は新しい判定を呼ぶ。`unsafe` は `GetTokenInformation` の FFI の呼び出しだけで、ブロックの直前に安全である条件の `// SAFETY:` を付ける（憲章 原則 I）。
- 両ファイルのモジュールの doc コメント（今は「Only a medium-integrity TIP outside any AppContainer starts it」「reading this process's integrity level」）と `may_start_server`・`this_process_may_start_server` の doc コメントを新しい規則に合わせる（英語。理由: UAC が切れた環境では普通のアプリも High + Default で動き、管理者として実行したアプリだけが Full）。
- `e11_` のテスト（`start_policy.rs` の `#[cfg(test)]`）: High + Default は起こす（名前に `default` を含める）、High + Full は起こさない（名前に `full` を含める）、Medium + Limited は起こす（名前に `limited` を含める）、Low・AppContainer はどの昇格の種類でも起こさない、High + Limited・High + Unknown・System + Default は起こさない。既存の `e11_a_high_tip_run_as_administrator_does_not` は High + Full で起こさないことを確かめる形に直して残す（意味を保つ）。`e11_one_start_per_interval`（`StartThrottle`）は変えない。
- `windows-sekka/tip/src/client.rs`（`ClientConfig.may_start_server: bool`）・`windows-sekka/tip/src/tsf/mod.rs`・`windows-sekka/tip/tests/client.rs` は触らない（bool を受け渡す形は変わらない）。`windows-sekka/tip/Cargo.toml`・`windows-sekka/Cargo.lock` も変えない。`windows-sekka/tip/src` に `println!`・`eprintln!`・`dbg!`・`OutputDebugString`・`std::fs` を足さない（T005 の Verify）。コメントは英語。
- この task は T005・T008 が持つ `windows-sekka/tip/src/start_policy.rs`・`windows-sekka/tip/src/launch.rs` を変えるので、land の前に T005・T008 の Verify も通る（`fn e11_` があること、`cargo test --workspace`、`--list` の `e11_` など）。

## Interface contract

- None

## Intent coverage

- SC6

## Acceptance criteria

1. （SC6、P002、E11 held-out、INTENT の訂正 C3 による E11 の裁定「(b)」: サーバを起こすのは AppContainer でない Medium の TIP と、昇格の種類が既定（`TokenElevationTypeDefault`）の High の TIP。管理者として実行したアプリ（High + `TokenElevationTypeFull`）・AppContainer・Low の TIP は起こさない）`windows-sekka/tip/src/start_policy.rs` の `may_start_server` が昇格の種類を受け取り、上の規則で判定する。`windows-sekka/tip/src/launch.rs` が `GetTokenInformation` の `TokenElevationType` を読んで渡し、その `unsafe` の直前に `// SAFETY:` がある。Linux で走る `e11_` の単体テストが、High + Default は起こす・High + Full は起こさない・Medium + Limited は起こす・Low と AppContainer は起こさない、を確かめ、`e11_a_high_tip_run_as_administrator_does_not` が High + Full で残る。UAC が切れた VM での SC6-1〜SC6-3 の取り直しは、PR の CI の後に作者が直した artifact で行い、手順書の記録欄に書いて PR に貼る作者の記録が証拠（INTENT C2）。この AC の reviewer はコードとテストと Windows の CI のログで判定する。
2. `windows-sekka` の `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、Linux の `cargo test --workspace` が通る。`windows-sekka/tip/src/client.rs`・`windows-sekka/tip/tests/`・`windows-sekka/Cargo.lock` は変わらない。

## Verify

```bash
set -e
export LC_ALL=C && P=windows-sekka/tip/src/start_policy.rs && L=windows-sekka/tip/src/launch.rs && grep -qF 'TokenElevationType' "$L" && grep -qF 'TokenElevationTypeDefault' "$L" && test -z "$(grep -nE '^#\[cfg\(windows\)\]' "$P")" && grep -qE 'fn e11_[A-Za-z0-9_]*default[A-Za-z0-9_]*' "$P" && grep -qE 'fn e11_[A-Za-z0-9_]*full[A-Za-z0-9_]*' "$P" && grep -qE 'fn e11_[A-Za-z0-9_]*limited[A-Za-z0-9_]*' "$P" && grep -qF 'fn e11_a_high_tip_run_as_administrator_does_not' "$P" && test -z "$(grep -rnE 'OutputDebugString|println!|eprintln!|dbg!|std::fs' windows-sekka/tip/src)" && git diff --quiet c46e51396da34024643d86868ad792d98e0781b1 -- windows-sekka/Cargo.lock windows-sekka/tip/Cargo.toml windows-sekka/tip/src/client.rs windows-sekka/tip/tests && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked -p sekka-tip e11_; L="$(cargo test --offline --locked -p sekka-tip -- --list 2>/dev/null)"; for p in "e11_[A-Za-z0-9_]*default" "e11_[A-Za-z0-9_]*full" "e11_[A-Za-z0-9_]*limited"; do grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" <<<"$L" || { echo "missing test $p"; exit 1; }; done'
```
<!-- 修正を飛ばすと launch.rs の TokenElevationType・default/full/limited の e11_ テストのどれかが無く落ちる。High + Default の TIP が実際にサーバを起こすかは Windows でしか見られず、UAC の切れた VM での作者の SC6-1〜SC6-3 の記録と PR の CI の windows-sekka ジョブのログが証拠。 -->

Heavy: yes

## Log

- 2026-12-09 — created by planner (final-review patch mode, finding P002)
