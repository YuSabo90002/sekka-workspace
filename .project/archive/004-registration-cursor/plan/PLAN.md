# Plan — fcitx5-sekka M004（registration-cursor）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- M003 の Project verify と同じコマンド（SYNTHESIS Settled「project Verify」、INTENT SC4）。
     worktree の根から、sidecar が受け継ぐ flake の dev shell の中で実行する。受け継いだ
     SEKKA_PREFIX・PKG_CONFIG_PATH は主作業ツリーを指すので $PWD から決め直す。所要は約6分。
     E2E は e2e/conftest.py の隔離だけを通る。dbus-run-session は使わない。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 登録のポップアップのカーソルと文書の直し

Goal: 単語登録のポップアップでカーソルを動かせるようにする（T001: libsekka の単語にカーソルを持たせ、C ABI でカーソルのバイト位置を渡し、fcitx5-sekka がその位置にカーソルを表示し、隔離 fcitx5 の E2E で確かめる）。あわせて、DOCS-AUDIT で fix-doc と裁定した文書の食い違いを直す（T002）。2つの files は互いに素で、deps も無い。
Review depth: full

## Surface contract

### 単語登録のポップアップ（fcitx5 の入力パネル） — T001

Criteria: SC1, SC2, SC3
Entry: Sekka を有効にした入力欄で、読みを打って変換・確定した直後に Ctrl-R を押すと、登録のポップアップ（入力パネル）が開く。auxUp に「登録 」、preedit に組み立て中の単語が出る。E2E では隔離 fcitx5 の `UpdateClientSideUI` の body[0]（preedit の文字列）と preedit のカーソル位置で観測する。
States: empty — 単語が空（「登録 」だけ）。カーソルは位置 0 で、←/→/Home/End/BackSpace/Delete は何も変えない。loading — 該当なし（キー1つごとに同期して描き直す）。error — 打ちかけ・変換中に ←/→/Home/End/Delete を押したときは何も起きない（SC2）。登録できない読みで Ctrl-R を押したときの既存の挙動は変えない。success — カーソルが動き、入力・変換の結果がカーソルの位置に入り、Enter でその単語が登録される（次の変換で第1候補）。
Walkthrough:
1. E2E（`e2e/test_registration_cursor.py`）で、Ctrl-R で登録を始め、単語「日語」を作り、← でカーソルが「日|語」に動くことを preedit の文字列とカーソル位置（バイト）で見る。
2. 続けて `hon` と Ctrl-J を打ち、「日本|語」になること、打ちかけの間に ← を押しても何も変わらないこと（SC2）を見る。
3. Home・End・BackSpace・Delete・先頭/末尾での端の操作・空の単語での操作を見る（E1・E2・E6）。
4. Enter で「日本語」が登録され、同じ読みの次の変換で第1候補になることを見る（SC3・E5）。入れ子の登録で、内側の語が外側のカーソルの位置に入ることを見る（E4）。
5. 登録していないときに ←/→/Home/End/Delete がアプリに渡ることを見る（N1）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T001 | AC6 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E3 | T001 | e2e/test_registration_cursor.py |

## Dependency notes

- T001 と T002 は data も files も受け渡さない。T002 の文書の直しは T001 のカーソル対応を前提にしない（README に新しい挙動を書き足すことは T002 の範囲に入れない）。
