---
id: T001
title: 登録ポップアップで打ちかけ・変換の表示・候補ウインドウがあるときのカーソルキーを、確定してから動くようにする
wave: 1
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - e2e/test_registration_cursor.py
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
