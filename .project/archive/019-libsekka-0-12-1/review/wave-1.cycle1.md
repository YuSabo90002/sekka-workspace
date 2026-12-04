# Review — wave 1, cycle 1

Reviewed HEAD: 3afe2c79c72bddc27747f6c78f3dd53bc1f0ea8c
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の方式: reconstructed product（verify sidecar `gsd-path-verify/wave-1-cycle-1`、HEAD `3afe2c79c72bddc27747f6c78f3dd53bc1f0ea8c`）。各 task の landing commit を `git show --format=fuller --stat --patch` で確かめ、Verify の証拠は task の Log にある orchestrator の隔離 Verify の記録を使った（task Verify・project Verify は再実行していない）。

## T001 — libsekka の版を 0.12.1 に上げる（SONAME は libsekka.so.0.12 のまま、fcitx5-sekka は変えない）: pass

- ✅ T001/AC1 — landing `3afe2c7`（親 `798384b`＝task の `base`）の差分は `libsekka/Cargo.toml:3` `version = "0.12.0"`→`"0.12.1"` と `libsekka/Cargo.lock:667`（`name = "sekka"` の次の行）`"0.12.0"`→`"0.12.1"` の各1行だけ。Log の `orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0` は、Verify の連鎖（`Cargo.lock` の numstat `1	1`、`pkg-config --modversion sekka`＝`0.12.1`、`readelf -d .../libsekka.so.0.12.1` の `Library soname: [libsekka.so.0.12]`、`nix build ./libsekka` の `lib/` に `libsekka.so.0.12.1`・`libsekka.so.0.12`）がすべて通ったことを示す（E1・E2）。
- ✅ T001/AC2 — sidecar で `git diff --quiet 2cfa07c HEAD -- fcitx5-sekka libsekka/src` が差分なし。`fcitx5-sekka/CMakeLists.txt:2` `VERSION 0.12.0`・`:28` `GITHUB_ACTION_BUILD_SEKKA_VERSION=0.12.0`・`:29` `sekka>=0.12.0`、`fcitx5-sekka/flake.nix:7` `v0.12.0`、`fcitx5-sekka/flake.lock:35` `e6c8133798c71025a2e0ff1ea0a75669593b1a2d`（E3・E4・N2）。同じ exit 0 の Verify に `./bin/check_libsekka_tag.sh`、override と lock どおりの `nix build ./fcitx5-sekka`、`sekka.so` の `NEEDED` `libsekka.so.0.12`（nix 出力と install 先の両方）、cmake・ビルド・install・ctest が含まれる。
- ✅ T001/AC3 — `git diff --stat 2cfa07c HEAD` は `.project/` 以外で `PUBLISHING.md`・`libsekka/Cargo.lock`・`libsekka/Cargo.toml` だけ。`libsekka/src/` は差分なし、`libsekka/src/dictionary/user_dict.rs:157` `const LOCK_WAIT_LIMIT: Duration = Duration::from_secs(1);`。`cargo test`・`clippy -D warnings`・`fmt --check` は exit 0 の Verify に含まれる。project Verify は ship で走る。

Warnings (non-blocking):
- 記録された Verify の出力の末尾は clippy の行だけだが、`&&` の連鎖で終了コード 0 なので各段の通過を示す。1回目の試行（base `5f19082`）は Verify の書き方の欠陥で却下され、checkpoint `497010c`・`798384b` で Verify だけが直された（AC・files は不変）。

Contract violations (blocking):
- none（task commit の変更は `files` の2つと task file の orchestrator 所有の `status`・`agent`・`base` と Log の追記だけ）

## T002 — PUBLISHING.md に、checks の完了を待ってから merge する PR の取り込みの節を足す: pass

- ✅ T002/AC1 — landing `763fe8b`（親 `5f19082`＝task の `base`）は `PUBLISHING.md` に17行を足すだけ（削除0）。見出し `## PR の取り込み（merge）` は `PUBLISHING.md:33`、`### 公開の順序とタグ` は `:91` で前にある（E5）。本文に `gh pr checks <PR> --watch`、`merge commit か rebase merge`、`承認`、`保護` があり、「checks がまだ1つも出ていない（CI の実行がまだ作られていない）ときも待つ。checks が無いことを通過とみなさない」と書く（E6）。`--auto` は無い（N3）。Log の `orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0`。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（task commit の変更は `PUBLISHING.md` と task file の `status`・`agent`・`base` と Log の追記だけ）

## Intent coverage

### SC1 — libsekka の版が 0.12.1 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.1"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.1"`。`Cargo.lock` の変化はこの1行だけ。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.1` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.1` があって、その SONAME が `libsekka.so.0.12` である（0.12.0 と同じ。0.13 ではない）。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.12.1` と `lib/libsekka.so.0.12` がある。: pass
- ✅ T001/AC1 の証拠のとおり（`3afe2c7` の2行の差分、T001 の orchestrator Verify exit 0 が pkg-config `0.12.1`・SONAME `libsekka.so.0.12`・nix 出力の2つのファイルを確かめている）。E1・E2 は SC1 の本文どおり。N1（judgment）: task の Log・Verify・milestone の差分（`git diff 2cfa07c HEAD`）に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンの値は無い（差分中の該当語は `.project/research/` の過去の記録と INTENT の禁止事項の文だけ）。primary で `git tag -l '*0.12.1*'` は空、`refs/tags/mirror/libsekka`・`mirror/fcitx5-sekka` は `2cfa07c`（M018 のまま）、`libsekka-public/master` は `8546562`・`fcitx5-sekka-public/master` は `7e15d6e`（milestone 開始時のまま）。

### SC2 — fcitx5-sekka は変わらない: `git diff <M019 の base> <レビュー対象 HEAD> -- fcitx5-sekka` が空で、`fcitx5-sekka/CMakeLists.txt` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules(… sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `v0.12.0`、`fcitx5-sekka/flake.lock`（libsekka `v0.12.0`＝`e6c8133`）はそのまま。0.12.1 で cinstall した libsekka に対して fcitx5-sekka の cmake（`sekka>=0.12.0` を満たす）・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` と、lock のとおりの `nix build ./fcitx5-sekka --no-link` がどちらも成功する。: pass
- ✅ sidecar で `git diff --quiet 2cfa07c 3afe2c7 -- fcitx5-sekka` が空。各行はそのまま（T001/AC2 の file:line）。cmake・ビルド・install・ctest・`NEEDED`・`check_libsekka_tag.sh`（Verify では `./bin/...` で呼ぶ。同じスクリプト）・2つの `nix build` は T001 の orchestrator Verify（exit 0）に含まれる。E3・E4・N2 は SC2 の本文どおり。

### SC3 — `PUBLISHING.md` の「### 公開の順序とタグ」より前に、PR の取り込みの節が1つ増え、次を書く: (i) ship が作った PR は、`gh pr checks <PR> --watch` などで checks の完了を待ち、すべて成功してから merge する。(ii) checks がまだ1つも出ていない（CI の実行が作られていない）ときも待つ。checks が無いことを「通過」とみなさない（PR #18 はこの状態で merge された）。(iii) 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件）。(iv) 例外は、PR に文書化されたメンテナの明示的な承認があるときだけ（憲章の文言）。`master` が保護されておらず必須チェックで強制できないことも1文で書く。`PUBLISHING.md` のほかの行は変わらない。: pass
- ✅ `PUBLISHING.md:33-48` の新しい節（`:91` の「### 公開の順序とタグ」より前）。(i) 手順1、(ii) 手順2（PR #18 の経緯を含む）、(iii) 手順3、(iv) 「例外は、PR に文書化されたメンテナの明示的な承認があるときだけである」、保護の文「`master` は保護されておらず、private のままでは rulesets も使えないので、必須チェックで強制できない」。`763fe8b` は追加17・削除0で、ほかの行は不変（E5・E6）。N3（judgment）: 節は checks の完了と成功を待つ手順だけを書き、待たない merge や auto-merge（`--auto`）を勧めていない。T002 の Log・milestone の差分に `gh api` による保護・設定の変更は無い（差分中の `gh api` は `.project/research/` の読み取りの記録だけ）。

### SC4 — 差分は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md` と `.project/` だけ。`libsekka/src/` は変わらず、`libsekka/src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある（修正が 0.12.1 に入る）。C ABI・変換の挙動は変わらない。project Verify（M018 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ `git diff --stat 2cfa07c 3afe2c7` は `.project/` 以外で `PUBLISHING.md`・`libsekka/Cargo.lock`・`libsekka/Cargo.toml` だけ。`libsekka/src/` は差分なしなので C ABI・変換の挙動は不変、`libsekka/src/dictionary/user_dict.rs:157` に `LOCK_WAIT_LIMIT`。project Verify の節は ship の `prepare-final` が走らせる範囲で、このレビューでは実行していない（ship の記録で判定される）。N4（judgment）: この wave では E2E を走らせておらず（T001 の Log「E2E は走らせていない」、T001・T002 の Verify に `e2e/` の pytest は無い）、`dbus-run-session`・`~/.config/fcitx5` への書き込みは task の記録・差分に無い。PLAN.md の project Verify の E2E は `(cd e2e && pytest ...)` で `e2e/conftest.py` の隔離ハーネスだけを通る。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: SC4 の project Verify は ship で走らせる（このレビューは未実行）。
