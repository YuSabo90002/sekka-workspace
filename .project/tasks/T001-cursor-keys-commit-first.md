---
id: T001
title: 登録ポップアップで打ちかけ・変換の表示・候補ウインドウがあるときのカーソルキーを、確定してから動くようにする
wave: 1
deps: []
status: done
agent: build_T001
base: ad2e751e3064046926bd971b2ff01c88c03968ec
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - e2e/test_registration_cursor.py
  - e2e/test_word_registration.py
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T001 — 登録ポップアップで打ちかけ・変換の表示・候補ウインドウがあるときのカーソルキーを、確定してから動くようにする

## Context

M004 で単語登録のポップアップにカーソルを入れたが、ローマ字の打ちかけ・変換の表示（Ctrl-J の後）・候補ウインドウのどれかがあるときは ←/→/Home/End/Delete が何もしない（M004 の D3）。`move_registration_cursor`・`delete_registration_draft_forward`（`libsekka/src/context.rs:1032-1080`）が内側の段の `inner_is_idle()` でないとき何もせず false を返し、`handle_registration_key` の手順4（`libsekka/src/capi.rs:615-628`）がそれを呼ぶ。次の字を打つと手順6で `route_key` が内側の段に渡し、D-12 のフラッシュ（変換の表示を確定・学習）や候補ウインドウの確定を経て、`absorb_registration_output` がその結果を単語のカーソルの位置に入れる。登録の外では同じキーは確定してからアプリへ渡る（D-03・D-12、候補ウインドウでは表に無いキーはまず確定する、`capi.rs:113-127`・`:242-275`）。ユーザーの裁定「1-4: 全部 recommended」と「E1-E7, N1-N6, R1-R2: 全部 recommended   approve」（INTENT）で、ポップアップの中では「次の字を打ったときと同じ確定をしてから、何も表示していないときと同じ動きをする」に変える。README 4本と `e2e/test_registration_cursor.py` の `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない`（267 行）は今の「何もしない」を書き、固定している。

## Approach

- 確定は、今の「次の字を打ったとき」の経路をそのまま使う（新しい確定の道を作らない）。学習・候補ウインドウで選んでいる候補・`>`（M005）の扱いが、次の字を打ったときと同じになること。打ちかけの確定も、ポップアップの中で次の非ローマ字のキーを打ったときに単語へ入るものと同じにする。実装の場所（`capi.rs` の手順4で内側の段を確定させてから動かす、`context.rs` に確定用の小さなメソッドを足す等）は coder が決める。C ABI は変えない（N3、`fcitx5-sekka/src/sekka.h` は files に無い）。
- 確定した後は、何も表示していないときと同じ動き: ← と → は1文字、Home と End は先頭と末尾、Delete はカーソルの後ろの1文字を消す。確定の後の ← は確定した語の後ろから1文字だけ戻る（E1）。末尾での →/End/Delete は確定のほか何も変えない（E2）。確定してから動く（E3）。入れ子ではいちばん内側の段だけ（E4）。何も表示していないときは M004 のまま（E5）。
- 登録していないときのキー（N1）、ポップアップの中の BackSpace（D-160）・Enter・Esc・Ctrl-G・Ctrl-R（N2）の扱いは変えない。
- 単体テスト（`capi.rs`・`context.rs` の `#[cfg(test)]`）で、3つの状態それぞれでの確定と移動・削除、E1〜E5 を確かめる。M004 の「何もしない」を固定していた単体テストがあれば、新しい挙動を確かめる形に置き換える（N5。期待値を緩めるだけにしない）。
- E2E: `e2e/test_registration_cursor.py` の `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` を、新しい挙動を確かめるテストに置き換える。加えて、フル辞書（`fulldict_db` 系のフィクスチャ、`SEKKA_E2E_REQUIRE_FULLDICT=1` で skip しない）で、登録中に `Go` Ctrl-J ← `Nihon` Ctrl-J Enter を打ち、← の後の単語が「語」・カーソル 0、登録された語が「日本語」で、その読みの第1候補になることを確かめるテストを足す（INTENT SC1 の例。第1候補 `Go` → 語・`Nihon` → 日本 は 2026-11-28 に `inspect-candidates` で確かめた）。テスト名・コメントは日本語。
- README（SC2）: 4本の単語登録の段落の「ローマ字の打ちかけや変換中は、これらのキーは何もしない」（日英）を、新しい挙動（先に確定してから動く、Delete は後ろを消す）に直す。日英をそろえる。ほかの記述は変えない。
- `capi.rs:638-639` と `context.rs:1089-1091` の "append" のコメントは、コードがカーソル位置への挿入なので、この task が近くを触るなら挙動に合わせて直す（英語）。
- 検証の安全（N4）: E2E は `e2e/conftest.py` の隔離ハーネスだけ。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3

## Acceptance criteria

1. SC1（E1〜E5、N1・N2）: 隔離 fcitx5 の E2E（`e2e/test_registration_cursor.py`）で、登録中に打ちかけ・変換の表示・候補ウインドウのどれかがあるときの ←/→/Home/End/Delete が、次の字を打ったときと同じものをカーソルの位置に確定してから、何も表示していないときと同じ動きをする。フル辞書で `Go` Ctrl-J ← `Nihon` Ctrl-J Enter と打つと、← の後の単語が「語」でカーソルが 0、登録された語が「日本語」になる。登録外のカーソルキーと、ポップアップの中の BackSpace・Enter・Esc・Ctrl-G の既存の E2E と単体テストの期待値は変わらない。
2. SC2: 4本の README の単語登録の段落が新しい挙動を書き、「これらのキーは何もしない」「these keys do nothing」「these cursor keys do nothing」「これらのカーソルキーは何もしない」の記述が無い。日本語版と英語版がそろっている。
3. SC3: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。

## Verify

```bash
! tr -d '\n' < libsekka/README.md | grep -qF 'これらのキーは何もしない' && ! tr -d '\n' < fcitx5-sekka/README.md | grep -qF 'これらのカーソルキーは何もしない' && ! tr -d '\n' < libsekka/README.en.md | grep -qF 'these keys do nothing' && ! tr -d '\n' < fcitx5-sekka/README.en.md | grep -qF 'these cursor keys do nothing' && grep -qF 'Nihon' e2e/test_registration_cursor.py && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_registration_cursor.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider -rs --basetemp=/tmp/sekka-e2e-T001-regcur test_registration_cursor.py) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-full)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — build_T001 実装: `libsekka/src/capi.rs` の `handle_registration_key` 手順4で、カーソルキー（テンキー含む）を先に `route_key(ctx.active_mut(), …, false)` に通して（登録外と同じ経路: 候補ウインドウは `confirm`、D-12 の `flush_last_commit` で確定・学習、打ちかけは `commit_raw_romaji`。forward 要求は捨てる）`absorb_registration_output` でカーソルの位置に入れ、その後に移動・前方削除する。`context.rs` は doc の更新（"append" → カーソル位置への挿入）と、文脈レベルの前提を固めるテストの改名（`registration_cursor_methods_need_an_idle_inner_step`）。capi の単体テストを6本追加（`registration_cursor_keys_commit_first_*`: 打ちかけ・変換の表示・候補ウインドウ×10キー、末尾と空（E2/E5）、学習、入れ子（E4））。M004 の「何もしない」を固定していた箇所（`registration_cursor_keys_move_insert_and_report_byte_positions` の打ちかけ中ループ、`keys_forwarded_outside_registration_do_nothing_during_registration` の Right/Home/End/Delete の4行）を外した。E2E: `test_登録中の打ちかけや変換中はカーソルキーが何もせず何も確定しない` を `test_登録中の打ちかけや変換中のカーソルキーは先に確定してから動く`（10キーの parametrize、3状態）に置き換え、フル辞書の `test_フル辞書で語を変換してから左で手前に戻り日本を入れると日本語が登録される` を追加（2026-11-28 に inspect-candidates でフル辞書の第1候補 Go→語・Nihon→日本・Sekka→石化 を確認）。README 4本を日英そろえて直した。D-89 の候補リストの変更なし。C ABI・`sekka.h` は不変。
- 2026-11-28 — build_T001 Verify: exit 1。README の grep・tools/tests 60 passed・cargo build/cinstall・cargo test（lib 487 passed）・clippy・fmt・cmake・ctest 86/86・`test_registration_cursor.py` 23 passed（フル辞書を含む）まで通過。最後の E2E 全体が 1 failed, 278 passed, 1 xfailed: `e2e/test_word_registration.py::test_登録中にアプリへ送られるはずのキーは何もしない`（983行 "候補列が空です"）。このテストは確定表示「石」の間の `Right`（0xFF53、956行）を「何もしない・内側を確定しない」と固定しており、M007 の新しい挙動（Right で「石」を確定してから動く）とぶつかる。直すにはこのテストのキー列から Right を外す（Tab・Ctrl-B・Alt-a は D-177 のまま）必要があるが、`e2e/test_word_registration.py` は task の files に無い。
- 2026-11-28 — build_T001 blocked: 完了には宣言外のパス `e2e/test_word_registration.py`（956行の `(0xFF53, 0),  # Right` を外し、docstring の打鍵列と「矢印」の記述を合わせる）の変更が要る。計画の欠陥として差し戻す。他の変更はそのまま作業ツリーに残してある。
- 2026-11-28 — orchestrator（計画の欠陥の修理）: files に `e2e/test_word_registration.py` を足した。`test_登録中にアプリへ送られるはずのキーは何もしない` が確定表示「石」の間の `Right` を「何もしない・確定しない」と固定しており、INTENT SC1（ユーザーの裁定「1-4: 全部 recommended」）の新しい挙動と両立しない。INTENT N5 が期待値の変更を許す「打ちかけ・変換中のカーソルキーは何もしない」を固定していたテストに当たる。直してよいのは、そのテストのカーソルキー（←/→/Home/End/Delete とテンキー版）の行と、それに合わせた docstring だけ。Tab・Ctrl-B・Alt-a など D-177 のほかのキーの期待値は変えない。Orchestrator answer: 上の範囲で `e2e/test_word_registration.py` を直し、Verify をもう一度流す — INTENT SC1・N5、PLAN Wave 1。
- 2026-11-28 — orchestrator（serial の停止、files の修理）: 却下した差分のパスは libsekka/src/capi.rs・libsekka/src/context.rs・e2e/test_registration_cursor.py・README 4本（7 files, 434+/78-）。控え: /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/M007-T001-wip.patch（sha256 51ff8a4855171757d2c33999b88974d76f059614a04d07f29ade8d7219156524、`git apply --check` 通過）と `git stash`「M007 T001 WIP (files repair)」。差分の中身は契約どおりで、欠けていたのは files だけなので、次の dispatch で coder はこの差分を新しい base に当て、`e2e/test_word_registration.py` を上の範囲で直して Verify を流す。task は pending に戻した。
- 2026-11-28 — build_T001（再開）: 控えの差分 M007-T001-wip.patch（sha256 51ff8a48…）を base ad2e751 に `git apply` で当てた（7 files）。`e2e/test_word_registration.py::test_登録中にアプリへ送られるはずのキーは何もしない` から `(0xFF53, 0),  # Right` の1行だけを外し、docstring の打鍵列から Right、「矢印」の記述を外して、カーソルキーは先に確定してから動くので `test_registration_cursor.py` で扱うと書き足した。Tab・Ctrl-B・Alt-a の期待値と、続く C-j で「石」が候補の先頭になる確認は変えていない。files の外で「登録中のカーソルキーは何もしない」を固定するテストは無い（e2e の Right は `test_key_operations.py`・`test_alt_passthrough.py` の登録外の転送、`registration_test.cpp` の Left は打ちかけ無しの M004 の移動で、どれも通過）。
- 2026-11-28 — build_T001 Verify（リポジトリの根で書かれたとおり）: exit 0。tools/tests 60 passed、cargo test lib 487 passed（1 ignored）ほか全通過、clippy・fmt 通過、ctest 86/86、`test_registration_cursor.py` 23 passed（SEKKA_E2E_REQUIRE_FULLDICT=1、skip なし）、E2E 全体 279 passed + 1 xfailed。
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking regex-automata v0.4.14
      Checking rayon v1.11.0
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 3.70s
  ```
