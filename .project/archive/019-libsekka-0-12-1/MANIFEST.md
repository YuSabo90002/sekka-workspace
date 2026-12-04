# Archive — 019-libsekka-0-12-1

Milestone: libsekka-0-12-1
Shipped: 2026-12-05
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: none

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| libsekka の版が 0.12.1 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.1"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.1"`。`Cargo.lock` の変化はこの1行だけ。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.1` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.1` があって、その SONAME が `libsekka.so.0.12` である（0.12.0 と同じ。0.13 ではない）。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.12.1` と `lib/libsekka.so.0.12` がある。 | met | .project/review/wave-1.cycle1.md — SC1 |
| fcitx5-sekka は変わらない: `git diff <M019 の base> <レビュー対象 HEAD> -- fcitx5-sekka` が空で、`fcitx5-sekka/CMakeLists.txt` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules(… sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `v0.12.0`、`fcitx5-sekka/flake.lock`（libsekka `v0.12.0`＝`e6c8133`）はそのまま。0.12.1 で cinstall した libsekka に対して fcitx5-sekka の cmake（`sekka>=0.12.0` を満たす）・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` と、lock のとおりの `nix build ./fcitx5-sekka --no-link` がどちらも成功する。 | met | .project/review/wave-1.cycle1.md — SC2 |
| `PUBLISHING.md` の「### 公開の順序とタグ」より前に、PR の取り込みの節が1つ増え、次を書く: (i) ship が作った PR は、`gh pr checks <PR> --watch` などで checks の完了を待ち、すべて成功してから merge する。(ii) checks がまだ1つも出ていない（CI の実行が作られていない）ときも待つ。checks が無いことを「通過」とみなさない（PR #18 はこの状態で merge された）。(iii) 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件）。(iv) 例外は、PR に文書化されたメンテナの明示的な承認があるときだけ（憲章の文言）。`master` が保護されておらず必須チェックで強制できないことも1文で書く。`PUBLISHING.md` のほかの行は変わらない。 | met | .project/review/wave-1.cycle1.md — SC3 |
| 差分は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md` と `.project/` だけ。`libsekka/src/` は変わらず、`libsekka/src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある（修正が 0.12.1 に入る）。C ABI・変換の挙動は変わらない。project Verify（M018 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC4 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-libsekka-0-12-1.md
- tasks/T002-publishing-pr-merge.md

## Notes

- none
