# Review — wave 1, cycle 1

Reviewed HEAD: 1c97efeaabc6903324f32a66386530df42ec5df0
Review scope: final

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: immutable patch（`git show`・`git diff` を記録済みのコミットに当てて読んだ）。T001 の landing commit `271a0ef7f80912841b1298336ab780bda556ae5d` の親 `271a0ef^` は `c6aa482998bc8cbab8b0845cdef8a92c92b7fc91` で、task ファイルの `base` と一致する。Reviewed HEAD `1c97efe` と `271a0ef` の差は `.project/build/verify-ledger.jsonl` の1行だけで、製品ファイルの blob は landing commit と同じ。Verify の証拠は task Log の「orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0」と `.git/gsd-path/dispatch/gsd-path-M015/T001/manual-2026-12-03T125454+0000/verify.json`（`exit_code: 0`、`base` c6aa482、stdout に `60 passed`（tools/tests）と `364 passed in 524.84s`（E2E）、stderr の末尾に `Checking sekka v0.11.0`）。Verify はどの段も `&&` でつながるので、exit 0 は全段（静的 grep・rustc 版・tools/tests・cargo build/cinstall/test/clippy/fmt・cmake・ctest・E2E・`pkg-config --modversion sekka` = 0.11.0・SONAME・`sekka.so` の NEEDED・Cargo.lock の不変）の通過を意味する。再実行はしていない。

## T001 — 両サブツリーの版を 0.11.0 にそろえ、libsekka README の本家準拠の文を直す: pass

- ✅ T001/AC1 — `git diff c6aa482 271a0ef`: `libsekka/Cargo.toml` の `[package]` の `version = "0.10.0"` → `"0.11.0"`（3行目）、`libsekka/Cargo.lock` の `name = "sekka"` の次の行 `version = "0.10.0"` → `"0.11.0"`（667行目）。Verify の `test "$(pkg-config --modversion sekka)" = 0.11.0` と `readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.11.0" | grep -qF "Library soname: [libsekka.so.0.11]"` が exit 0 の連鎖の中で通った（E1: `grep -qxF 'version = "0.11.0"'` の完全一致）。
- ✅ T001/AC2 — `fcitx5-sekka/CMakeLists.txt` の差分は2・28・29行目の3か所だけで、`project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`（E2）。metainfo は `<releases>` の直後に `    <release version="0.11.0" date="2026-12-03"/>` が1行増えただけ（`1 +`、削除行なし）。日付 2026-12-03 は landing commit の CommitDate（Thu Dec 3 21:54:54 2026 +0900）と同じ日（E3）。0.10.0〜0.1.0 の行は差分に現れない。
- ✅ T001/AC3 — Verify の `readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.11]" && ! readelf -d "$SO" | grep -qF "libsekka.so.0.10"`（`SO` は install した `*/fcitx5/sekka.so`）が exit 0 の連鎖で通った（E4: prefix に古い `.so.0.x` が残る環境で 0.11 に結び付いた）。
- ✅ T001/AC4 — `libsekka/README.md` の140行目が Approach の日本語の1行に置き換わり（`-1 +1`）、`libsekka/README.en.md` の155行目が Approach の英語の1行に置き換わった（`-1 +1`）。日英とも例は「0.11.0 からの SymSpell の段の中の候補の並べ方」で同じ（E5）。Verify の `! grep -qF '本家に準拠させている'`・`! grep -qF "follow upstream's **behaviour** as well"`・行数比較が通った。
- ✅ T001/AC5 — `git diff --stat c6aa482 271a0ef` は `files` の6ファイルと task ファイルだけ。`Cargo.lock` は `sekka` の版の1行だけ（`2 +-`）。task Verify は project Verify の全段を含み exit 0。

Warnings (non-blocking):
- `1c97efe`（build: record T001 verify ledger）が `.project/build/verify-ledger.jsonl` に1行足しているが、orchestrator の記録であり製品の差分ではない。

Contract violations (blocking):
- none（task ファイルの変更は `status`・`agent`・`base` と Log の追記だけ。契約本文の変更なし）

## Intent coverage

### SC1 — libsekka の版が 0.11.0 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.11.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.11.0"`。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.11.0` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.11.0` があってその SONAME が `libsekka.so.0.11` である。: pass
- ✅ `libsekka/Cargo.toml:3`・`libsekka/Cargo.lock:667` が `version = "0.11.0"`（diff）。記録済み Verify（exit 0）で cinstall の後の `pkg-config --modversion sekka` = 0.11.0 と `libsekka.so.0.11.0` の SONAME `libsekka.so.0.11` が通った。E1（criterion SC1）: 版はちょうど `0.11.0`（`grep -qxF` の完全一致）、SONAME はちょうど `libsekka.so.0.11`。N5（judgment）: task の Log・Verify・コミットに `tools/mirror.sh --push`・公開リモートへの push・タグ・`mirror/*` の push は無い（`git log c6aa482..1c97efe` は T001 と ledger の2コミットだけ）。

### SC2 — fcitx5-sekka の版の3か所が 0.11.0 になる: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.11.0 LANGUAGES CXX)`、`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.11.0`（行の形は変えない）、`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.11.0)`。`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in` の `<releases>` の先頭に `<release version="0.11.0" date="YYYY-MM-DD"/>` が1行増え、日付は版上げの task が bound branch に land した日。既存の `<release>` 行（0.10.0〜0.1.0）は1文字も変わらない。: pass
- ✅ `fcitx5-sekka/CMakeLists.txt:2,28,29` の3か所が `0.11.0`・`>=0.11.0`（diff、E2: criterion SC2）。`# GITHUB_ACTION_BUILD_SEKKA_VERSION=` の行は数字だけ変わり形は同じ（N2: criterion SC2）。metainfo は `<releases>` の直後（0.10.0 の行の前）に `    <release version="0.11.0" date="2026-12-03"/>` を1行追加、削除行なし（E3: criterion SC2、日付は landing commit の 2026-12-03）。既存の `<release>` 行は差分に無い（N2）。

### SC3 — 0.11.0 で cinstall した libsekka に対して fcitx5-sekka をビルド・install すると、install した `sekka.so` の `NEEDED` に `libsekka.so.0.11` があり、`libsekka.so.0.10` は無い。: pass
- ✅ 記録済み Verify（exit 0）の `readelf -d "$SO"` の2つの検査（`Shared library: [libsekka.so.0.11]` あり、`libsekka.so.0.10` なし）が通った。E4（criterion SC3）: 古い `libsekka.so.0.x` の残る `.sekka-prefix` でも 0.11 に結び付いた。N6（judgment）: `fcitx5-sekka/CMakeLists.txt` の差分は版の3行だけで、`PkgConfig::SEKKA` によるリンク・rpath・静的リンクに変更は無い。

### SC4 — `libsekka/README.md` の `:140` の文が「上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの SymSpell の段の中の候補の並べ方）」の趣旨になり、「本家に準拠させている」という断定が無くなる。`libsekka/README.en.md` の `:155` も同じ内容の英文になる（日英の同じ内容を保つ）。README のほかの行は変わらない。: pass
- ✅ diff は `libsekka/README.md` の140行目と `libsekka/README.en.md` の155行目の1行ずつの置き換えだけ。新しい日本語文は「上記以外のファイルはコードを移植していない。変換の挙動は本家を手本にしているが、意図して本家から変えた所がある（例: 0.11.0 からの、SymSpell の段の中の候補の並べ方）。」、英文は同じ内容。E5（criterion SC4）: 日英で例の変更点（SymSpell の段の中の候補の並べ方）と版（0.11.0）が同じ。N7（judgment）: 差分は該当1文だけで、直前の移植元の対応表（`src/candidate.rs`・`src/conversion.rs` の行）と後続の辞書データ・ライセンスの節は差分に現れず、帰属・ライセンスの記述は変わっていない。

### SC5 — 差分は SC1・SC2・SC4 の6ファイル（`libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`・metainfo・`libsekka/README.md`・`libsekka/README.en.md`）と task ファイルだけで、`Cargo.lock` の変化は `sekka` の版の1行だけ。project Verify（M014 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。: pass
- ✅ `git diff --stat c6aa482 271a0ef` は6ファイルと task ファイルだけ、`Cargo.lock` は1行。記録済み Verify は project Verify の全段を含み exit 0（tools/tests 60 passed、E2E 364 passed）で、末尾の `git diff --quiet -- libsekka/Cargo.lock` も通った。Reviewed HEAD `1c97efe` は `271a0ef` と `.project/build/verify-ledger.jsonl` だけが違い、製品は同一。E6: dismissed。N1（criterion SC5）: コード・C ABI・依存の版の変更なし（Cargo.lock は `sekka` の1行だけ）。N3（judgment）: 差分にテストファイル・期待値・xfail・skip・`#[allow]` の変更は無い。N4（judgment）: `e2e/` は無変更で、E2E は `e2e/conftest.py` の隔離ハーネスを通る既存の pytest のまま実行され、Verify に `dbus-run-session` や `~/.config/fcitx5` への書き込みは無い。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: none（ledger の1行は orchestrator の記録で製品外）
