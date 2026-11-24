---
id: T004
title: 空候補の分岐で保留中の / が確定に入る挙動を単体テストで固定し、GUIDE-05 に最大値の assert を足して project Verify を通す
wave: 2
deps: [T001]
status: done
agent: build_T004
base: 93c5a47e5a5d54abc0a3aaefef6ad86f3270dca8
worktree: null
task_branch: null
files:
  - libsekka/src/context.rs
  - e2e/test_realtime_guide.py
---

# T004 — 空候補の分岐で保留中の / が確定に入る挙動を単体テストで固定し、GUIDE-05 に最大値の assert を足して project Verify を通す

## Context

IMPORT の B1・B3 にあたるテストの強化。B1（SC8）: `ac0d4a6`（Phase 15 WR-02 の修正）は `convert_and_stage`（`libsekka/src/context.rs:1286-`）の `held_slash` の復元を `candidates.is_empty()` の分岐の前へ移し、候補が空の防御分岐（:1333 付近、「D-05 が通常は防ぐ」）でも保留中の `/` を `committed_output` に入れるようにした。コミット本文は「公開 API から到達できない枝なのでテストは足さない」としており、テストが無い。SYNTHESIS Settled「B1（SC8）」: この現行挙動を `context.rs` の `#[cfg(test)]` 内の単体テストで固定する。挙動は変えない。B3（SC9）: `e2e/test_realtime_guide.py` の GUIDE-05 のテスト `test_フル辞書で打鍵ごとの応答の遅れをガイド無しと有りの対で記録する`（:733-812）は中央値だけを `LATENCY_BUDGET_MS`（100.0、:59）と比べ、最大値は記録だけにしている（:806-807 のコメント、docstring :741-742）。SYNTHESIS Settled「B3（SC9）」: ガイド無し・有りのそれぞれで `max_ms < LATENCY_BUDGET_MS` も assert し（ちょうど 100ms は不合格、E7）、最大値を合否から外すとしているコメントと docstring も直す。実測の最大値は 2.72ms で余裕は 37 倍ある（evidence-pitfalls.md）。この task はさらに SC10 を持つ: project Verify（cargo test・clippy -D warnings・fmt --check・ctest・`e2e/` の pytest、`SEKKA_E2E_REQUIRE_FULLDICT=1`）が、この task を載せた HEAD ですべて通ること。

## Approach

- B1: 空候補の分岐に届かせる方法は coder が決める。分岐の本体を private な関数（メソッド）へ切り出して、その関数を直接テストすることは許す。ただし挙動（`committed_output` に保留中の `/` を含めた `raw_romaji` をそのまま入れ、`last_commit = None`、preedit を空にする）を変えないこと。テストのための注入点を公開 API（`pub`、C ABI）に足すことは禁止。テストは「その挙動（`/` を戻す行）を消すと赤になる」ように、`committed_output` が `/` で始まる値であることを等値で assert する。テスト名は `empty_candidates_branch_keeps_the_held_slash_in_committed_output`（英語、`libsekka/` の規則）。
- B3: assert は既存のループ（`for label, median_ms, max_ms in …`）の中で `assert max_ms < LATENCY_BUDGET_MS, (…)` の形で書く（Verify がこの文字列を見る）。閾値（`LATENCY_BUDGET_MS = 100.0`）、標本数（`GUIDE05_ROUNDS`・`GUIDE05_WARMUP`）、計測の手順は変えない。比較は `<`（未満）。docstring と :806-807 のコメントを「中央値と最大値の両方で決める」趣旨に直す（日本語）。偽の赤になっても閾値を緩めず、再計測の値を Log に記録して NEEDS-ORCHESTRATOR で止める（SYNTHESIS Still unknown）。
- N3（judgment）— Must not: 期待値を緩めたり xfail・skip を足したりしてテストを通すこと。Detail: 既存テストの期待値・マーカーの差分を見て、弱める変更が無いか。SC9 の最大値 assert も同様。→ 既存の assert・マーカー（`e2e`・`slow`・`fulldict`）を外さない、緩めない。`test_fuzzy_search.py` の strict xfail 1件はそのまま（Scope: out B5）。
- N11（judgment）— Must not: 検証で `dbus-run-session` を使う、または `~/.config/fcitx5` に書き込むこと。Detail: E2E と RSS 計測が `e2e/conftest.py` の隔離（自前 dbus-daemon、専用 HOME/XDG）を通り、実デスクトップの fcitx5 設定に触れていないか。→ E2E は conftest の fixture 経由でだけ起動する。手元で回すときも同じ。
- Verify は project Verify と同じ形（SC10 がこのコマンドを名指すため）に、この task の2点を確かめる grep を前に付け、`--basetemp` を `/tmp/sekka-e2e-T004` にしたもの。所要は約5分。受け継いだ `SEKKA_PREFIX`・`PKG_CONFIG_PATH` は `$PWD` から決め直す（主作業ツリーへ cinstall しない）。
- `libsekka/` のコメントは英語、`e2e/` は日本語。

## Interface contract

- `e2e/conftest.py` の `fulldict_db` fixture（と `cmake_master_dict` fixture）: 環境変数 `SEKKA_E2E_REQUIRE_FULLDICT` が `1` のとき、SHA256 の一致する SKK-JISYO.L が見つからなければ `pytest.skip` ではなく `pytest.fail` する。未設定（または `1` 以外）のときは現行どおり `pytest.skip`（D-81）。fixture の名前・scope・戻り値（生成した辞書の `Path`）は変えない。

## Intent coverage

- SC8
- SC9
- SC10

## Acceptance criteria

1. SC8: `libsekka/src/context.rs` の `#[cfg(test)]` 内に `empty_candidates_branch_keeps_the_held_slash_in_committed_output` があり、候補が空の防御分岐で保留中の `/` が `committed_output` に入る現行挙動を固定している。`/` を戻す処理を消すとこのテストが赤になる（その確認を Log に記録する）。`convert_and_stage` の挙動と公開 API に差分が無い。
2. SC9: GUIDE-05 のテストが、ガイド無し・有りのそれぞれで、中央値に加えて最大値も `LATENCY_BUDGET_MS`（100ms）未満であることを assert している（E7: ちょうど 100ms は不合格）。最大値を合否から外すとしていたコメントと docstring が直っている。閾値・標本数・マーカーは変わっていない。
3. SC10: project Verify と同じ一連（`SEKKA_E2E_REQUIRE_FULLDICT=1`、cinstall、`cargo test`・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`、cmake install と ctest、`e2e/` の pytest 全体）が、この task を載せた HEAD で通る。pytest の要約に SKIPPED が無く、xfailed は strict xfail の1件だけ。
4. 既存のテストの期待値・マーカーに、弱める方向の差分が無い（N3）。

## Verify

```bash
grep -qF 'fn empty_candidates_branch_keeps_the_held_slash_in_committed_output' libsekka/src/context.rs && grep -qF 'max_ms < LATENCY_BUDGET_MS' e2e/test_realtime_guide.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T004)
```

Heavy: yes

## Log

- 2026-11-25 — created by planner
- 2026-11-25 — build_T004 (coder): B1: `convert_and_stage` の後半（バッファの取り出し・保留中の `/` の復元・空候補／非空の分岐・後始末）を private メソッド `stage_built_candidates(&mut self, held_slash: bool, reading: String)` へそのまま切り出した（挙動・公開 API・C ABI に差分なし）。`#[cfg(test)]` に `empty_candidates_branch_keeps_the_held_slash_in_committed_output` を追加: romaji_buffer="kanji"、候補空、held_slash=true で呼び、`poll_output() == Some("/kanji")`、`last_commit` None、preedit 空、バッファ空、candidate_index -1、state Input を assert。変異確認: `raw_romaji.insert(0, '/')` を一時的に消すと `left: Some("kanji") right: Some("/kanji")` で FAILED、戻して ok。B3: GUIDE-05 のループ内に `assert max_ms < LATENCY_BUDGET_MS, (…)` を追加し、docstring と「合否は中央値だけ」のコメントを「中央値と最大値の両方」に直した。閾値・標本数・マーカー・計測手順は不変。Verify（task の全コマンド、SEKKA_E2E_REQUIRE_FULLDICT=1）: exit 0。cargo test lib 460 passed / 1 ignored（他の test target 21・14・3・18・1 passed）、clippy -D warnings・fmt --check 通過、ctest 85/85、pytest 239 passed, 1 xfailed（strict xfail の test_脱落_Henkaでは変換が上位5件に含まれる のみ）、SKIPPED 0。
- 2026-11-24 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking regex-automata v0.4.14
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.6.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 3.10s
  ```
