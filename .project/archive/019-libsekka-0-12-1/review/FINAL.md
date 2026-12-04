# Final Review — reused full wave

Reviewed HEAD: 6e1224140c6955c42a0bc90e4b5ad14212fc3a74
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: 3afe2c79c72bddc27747f6c78f3dd53bc1f0ea8c

## Success criteria

### SC1 — libsekka の版が 0.12.1 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.1"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.1"`。`Cargo.lock` の変化はこの1行だけ。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.1` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.1` があって、その SONAME が `libsekka.so.0.12` である（0.12.0 と同じ。0.13 ではない）。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.12.1` と `lib/libsekka.so.0.12` がある。

- **Verdict**: met
- **Check**: none
- **Observed**: T001/AC1 の証拠のとおり（`3afe2c7` の2行の差分、T001 の orchestrator Verify exit 0 が pkg-config `0.12.1`・SONAME `libsekka.so.0.12`・nix 出力の2つのファイルを確かめている）。E1・E2 は SC1 の本文どおり。N1（judgment）: task の Log・Verify・milestone の差分（`git diff 2cfa07c HEAD`）に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンの値は無い（差分中の該当語は `.project/research/` の過去の記録と INTENT の禁止事項の文だけ）。primary で `git tag -l '*0.12.1*'` は空、`refs/tags/mirror/libsekka`・`mirror/fcitx5-sekka` は `2cfa07c`（M018 のまま）、`libsekka-public/master` は `8546562`・`fcitx5-sekka-public/master` は `7e15d6e`（milestone 開始時のまま）。
- **Reference**: .project/review/wave-1.cycle1.md — SC1
- **Finding**: none
- **Fix direction**: none

### SC2 — fcitx5-sekka は変わらない: `git diff <M019 の base> <レビュー対象 HEAD> -- fcitx5-sekka` が空で、`fcitx5-sekka/CMakeLists.txt` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules(… sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `v0.12.0`、`fcitx5-sekka/flake.lock`（libsekka `v0.12.0`＝`e6c8133`）はそのまま。0.12.1 で cinstall した libsekka に対して fcitx5-sekka の cmake（`sekka>=0.12.0` を満たす）・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` と、lock のとおりの `nix build ./fcitx5-sekka --no-link` がどちらも成功する。

- **Verdict**: met
- **Check**: none
- **Observed**: sidecar で `git diff --quiet 2cfa07c 3afe2c7 -- fcitx5-sekka` が空。各行はそのまま（T001/AC2 の file:line）。cmake・ビルド・install・ctest・`NEEDED`・`check_libsekka_tag.sh`（Verify では `./bin/...` で呼ぶ。同じスクリプト）・2つの `nix build` は T001 の orchestrator Verify（exit 0）に含まれる。E3・E4・N2 は SC2 の本文どおり。
- **Reference**: .project/review/wave-1.cycle1.md — SC2
- **Finding**: none
- **Fix direction**: none

### SC3 — `PUBLISHING.md` の「### 公開の順序とタグ」より前に、PR の取り込みの節が1つ増え、次を書く: (i) ship が作った PR は、`gh pr checks <PR> --watch` などで checks の完了を待ち、すべて成功してから merge する。(ii) checks がまだ1つも出ていない（CI の実行が作られていない）ときも待つ。checks が無いことを「通過」とみなさない（PR #18 はこの状態で merge された）。(iii) 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件）。(iv) 例外は、PR に文書化されたメンテナの明示的な承認があるときだけ（憲章の文言）。`master` が保護されておらず必須チェックで強制できないことも1文で書く。`PUBLISHING.md` のほかの行は変わらない。

- **Verdict**: met
- **Check**: none
- **Observed**: `PUBLISHING.md:33-48` の新しい節（`:91` の「### 公開の順序とタグ」より前）。(i) 手順1、(ii) 手順2（PR #18 の経緯を含む）、(iii) 手順3、(iv) 「例外は、PR に文書化されたメンテナの明示的な承認があるときだけである」、保護の文「`master` は保護されておらず、private のままでは rulesets も使えないので、必須チェックで強制できない」。`763fe8b` は追加17・削除0で、ほかの行は不変（E5・E6）。N3（judgment）: 節は checks の完了と成功を待つ手順だけを書き、待たない merge や auto-merge（`--auto`）を勧めていない。T002 の Log・milestone の差分に `gh api` による保護・設定の変更は無い（差分中の `gh api` は `.project/research/` の読み取りの記録だけ）。
- **Reference**: .project/review/wave-1.cycle1.md — SC3
- **Finding**: none
- **Fix direction**: none

### SC4 — 差分は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md` と `.project/` だけ。`libsekka/src/` は変わらず、`libsekka/src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある（修正が 0.12.1 に入る）。C ABI・変換の挙動は変わらない。project Verify（M018 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: `git diff --stat 2cfa07c 3afe2c7` は `.project/` 以外で `PUBLISHING.md`・`libsekka/Cargo.lock`・`libsekka/Cargo.toml` だけ。`libsekka/src/` は差分なしなので C ABI・変換の挙動は不変、`libsekka/src/dictionary/user_dict.rs:157` に `LOCK_WAIT_LIMIT`。project Verify の節は ship の `prepare-final` が走らせる範囲で、このレビューでは実行していない（ship の記録で判定される）。N4（judgment）: この wave では E2E を走らせておらず（T001 の Log「E2E は走らせていない」、T001・T002 の Verify に `e2e/` の pytest は無い）、`dbus-run-session`・`~/.config/fcitx5` への書き込みは task の記録・差分に無い。PLAN.md の project Verify の E2E は `(cd e2e && pytest ...)` で `e2e/conftest.py` の隔離ハーネスだけを通る。
- **Reference**: .project/review/wave-1.cycle1.md — SC4
- **Finding**: none
- **Fix direction**: none
