# Intent — fcitx5-sekka M009

Lane: quick   <!-- clippy の直しと Rust の版の固定を1つの task に収められ、RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- CI と開発環境の Rust の版、および挙動を変えない1行の書き換えだけで、人が開いて使う画面やコマンドの挙動は変わらない。 -->

## Summary

M008 の PR #8 で、CI の stable の clippy（rustc 1.100.1）が `libsekka/src/capi.rs:525-528` を `clippy::needless_bool` として止め、master の CI も赤になった。手元の Nix の nightly（1.96.0-nightly 2026-03-14）の clippy では見えなかった。M009 は、その4行を clippy の提案どおりに直し、手元と CI の Rust の版を、リポジトリの根の `rust-toolchain.toml` 1か所で同じ stable（1.100.1）にそろえる。公開 libsekka の CI も同じ版にする。0.7.2 の公開は ship と merge の後の手作業。

## Problem

- CI の `libsekka (Rust)` ジョブ（`.github/workflows/ci.yml:18`）と公開 libsekka の CI（`libsekka/.github/workflows/ci.yml:15`・`:32`）は `dtolnay/rust-toolchain@stable` で版を固定していない。stable が 1.100 になって `needless_bool` が `capi.rs:525` に当たり、PR #8 と master `893f742` で失敗している。`needs: libsekka` のため `fcitx5-sekka` のジョブも走らない（evidence-codebase.md）。
- 手元の開発環境は `flake.nix:18-24` の fenix `latest`（nightly、`flake.lock` で 1.96.0-nightly 2026-03-14 に固定）で、CI と版が違う。`rust-toolchain.toml` も `rust-version` も無い。このため project Verify（手元）が通っても CI が落ちる。
- 公開 libsekka の CI も `@stable` なので、直さずに 0.7.2 を出すと公開側でも落ちる。

## Users

開発者本人（yuta、単独）と、公開ミラーの CI。

## Success criteria

1. `libsekka/src/capi.rs` の `would_forward_outside_registration` の末尾（今の 525-528 行の `if keysym == 0xFF08 || is_printable_ascii(keysym) { return false; } true`）が、同じ真偽を返す1つの式（`!(keysym == 0xFF08 || is_printable_ascii(keysym))`）になる。`#[allow(...)]` で抑えない。既存の単体テスト・E2E の期待値は変わらない。
2. リポジトリの根に `rust-toolchain.toml` があり、`channel = "1.100.1"` と、clippy・rustfmt を含む components を持つ。`flake.nix` の開発環境の Rust はこのファイルから作られ（fenix の `fromToolchainFile` など）、`nix develop -c rustc --version` が `rustc 1.100.1` を、`nix develop -c cargo clippy --version` が同じ版の clippy を返す。`libsekka/` の中には `rust-toolchain.toml` を置かない。
3. ルートの CI の `libsekka (Rust)` ジョブと、公開 libsekka の CI（`libsekka/.github/workflows/ci.yml`）の Rust を入れる手順がどちらも 1.100.1 を使い（`@stable` でない）、clippy と rustfmt を入れる。Arch の pacman で `rust` を入れるジョブ（ルートの `fcitx5-sekka`、`.github/ci/e2e.sh`、`fcitx5-sekka/.github/workflows/ci.yml`）は変えない。
4. project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、1.100.1 の開発環境で、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC2 | boundary | criterion SC2 | 版はちょうど `1.100.1`。`rust-toolchain.toml`・開発環境・CI の2つのファイルで同じ文字列 |
| E2 | SC3 | boundary | criterion SC3 | CI の YAML の版は `rust-toolchain.toml` と同じ `1.100.1`（`stable` や `1.100` ではない） |
| E3 | SC1 | none | dismissed | 真偽を返す式の書き換えだけで、境界になる値が無い（期待値の変わらない既存テストが同じ入力を確かめる） |
| E4 | SC4 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 書き換えのついでに挙動を変えること、`#[allow(clippy::needless_bool)]` で抑えること | criterion SC1 | |
| N2 | SC3 | Arch の pacman のジョブ（ルートの `fcitx5-sekka`、`e2e.sh`、公開 fcitx5-sekka の CI）を変えること | criterion SC3 | |
| N3 | SC2 | `rust-toolchain.toml` を `libsekka/` に置いて、公開ミラーを rustup でビルドする人に版を押しつけること | criterion SC2 | |
| N4 | SC4 | テストの期待値を緩めたり xfail・skip・`#[allow]` を足したりして通すこと、1.100.1 で新しく出た警告を抑えて通すこと | judgment | 差分に期待値やマーカーを弱める変更、lint の抑えが無いか |
| N5 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

裁定（2026-11-28）: 挙動は「1-7: 全部 recommended」、端と禁止事項は「E1-E4, N1-N5: 全部 recommended   approve」。

## Scope: in

- `libsekka/src/capi.rs:525-528` の書き換え（SC1、DOCS-AUDIT #5 の fix-code）。
- リポジトリの根の `rust-toolchain.toml` の追加と、`flake.nix`（と `flake.lock`）をそのファイルから Rust を作る形にすること（SC2）。
- ルートの CI の `libsekka` ジョブと、公開 libsekka の CI の Rust の版を 1.100.1 にすること（SC3）。

## Scope: out (vetoes)

- `#[allow(clippy::needless_bool)]` で抑えること — 「1-7: 全部 recommended」の Q1 (a)。
- CI を手元の nightly に固定すること — Q2 (b) を選んでいない。
- 公開 libsekka の CI を `@stable` のまま残すこと — Q3 (a)。
- Arch の `rust` を固定すること — Q4 (a)。
- `clippy.toml` の `msrv`・`Cargo.toml` の `rust-version` の変更 — Q5 (a)。
- 公開ミラーへの push・`v0.7.2` タグ・origin の `mirror/*`・GitHub Release — Q6 (a): ship と merge の後の手作業。
- 版の文字列の変更（0.7.2 のまま）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 版の固定は、開発環境の Rust を新しく取ってくる必要がある（fenix の `fromToolchainFile` は sha256 を求める）。取れないときは task が止めて理由を書く。
- 公開（ship 後の手作業）: M006 と同じ手順で 0.7.2 を出す。M007（`0c05aea`）・M008（`4e799ac`・`ef5ec33`）・M009 の subtree のコミットが載る。
- Project verify は M008 と同じコマンド（`.project/archive/008-staged-kana-switch-and-space/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: `893f742`（M008 取り込み後）。版は 0.7.2（未公開）。手元の nightly で project verify が通る（tools/tests 60、cargo test lib 500、ctest 86/86、E2E 293 passed + 1 xfailed、RSS の差 39.3MB）。CI の `libsekka (Rust)` は stable 1.100.1 の clippy で `capi.rs:525` の1件だけが落ちる（ほかの target と fmt は 1.100 で通ることを確かめた）。
- **Must not break**: 変換・確定・登録の挙動（M001〜M008）、C ABI、Arch のジョブ、公開ミラーの手順。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#5（clippy のゲート）は fix-code（M009 T001）。#6（PR #8 の承認の記録が無い）は、ユーザーが PR #8 に例外を認めたコメントを後から残す（accept-drift として記録）。#1・#2・#4 は accept-drift。#3 は M008 T001 で解消済み。原文: 「1-7: 全部 recommended」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 1.100.1 の開発環境に替えると、nightly では出なかった警告やビルドの違いが出るかもしれない。1.100 の clippy で全 target を確かめたのは `capi.rs:525` を除いた状態なので、SC4 の Verify で確かめる。抑えて通さない（N4）。

## Open questions

- none

## Corrections
