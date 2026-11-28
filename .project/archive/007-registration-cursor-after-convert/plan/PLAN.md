# Plan — fcitx5-sekka M007（registration-cursor-after-convert）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- M006 の Project verify と同じコマンド（SYNTHESIS Settled、INTENT SC3）。worktree の根から
     dev shell の中で実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 登録ポップアップで変換の直後もカーソルキーを効かせる

Goal: 登録ポップアップで、打ちかけ・変換の表示・候補ウインドウがあるときの ←/→/Home/End/Delete を「次の字を打ったときと同じ確定をしてから動く」にし、隔離 fcitx5 の E2E で確かめ、README 4本の説明を直す（T001）。
Review depth: full

## Surface contract

### 単語登録のポップアップ（fcitx5 の入力パネル） — T001

Criteria: SC1
Entry: Sekka を有効にした入力欄で読みを打って Ctrl-J、Ctrl-R で単語登録に入る。E2E では隔離 fcitx5 の入力パネル（`UpdateClientSideUI` の preedit・cursor）と `CommitString` で観測する。
States: empty — 単語も打ちかけも無いときのカーソルキーは何も変えない（M004）。loading — 該当なし（キーごとに同期）。error — 該当なし。success — 打ちかけ・変換の表示・候補ウインドウのどれかがあるときにカーソルキーを押すと、その内容がカーソルの位置に確定してから、カーソルが動く（Delete は後ろの1文字を消す）。
Walkthrough:
1. E2E（`e2e/test_registration_cursor.py`、フル辞書）で、登録中に `Go` Ctrl-J（「語」）← を打ち、単語が「語」でカーソルが「語」の手前（0）になることを見る。続けて `Nihon` Ctrl-J Enter で「日本語」が登録され、その読みの第1候補になることを見る（SC1）。
2. 打ちかけ（例: ローマ字を途中まで）・変換の表示・候補ウインドウ（2つ目の候補を選んだ状態）のそれぞれで ←/→/Home/End/Delete を押し、確定した内容と位置、その後のカーソルを見る。末尾での →/End/Delete、2文字以上の語の確定後の ←（後ろから1文字）、入れ子のいちばん内側だけが動くことを見る（E1〜E5）。
3. 登録していないときのカーソルキー、ポップアップの中の BackSpace・Enter・Esc・Ctrl-G が今までどおりであることを、既存の E2E が通ることで見る（N1・N2）。

### README（libsekka・fcitx5-sekka の日英） — T001

Criteria: SC2
Entry: 公開リポジトリの `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` を開く。
States: empty — 該当なし。loading — 該当なし。error — 該当なし。success — 単語登録の段落に、打ちかけ・変換の表示・選び直しの間のカーソルキーは先に確定してから動くこと（Delete は後ろを消す）が書いてあり、「何もしない」の記述が無い。
Walkthrough:
1. 4本の README の単語登録の段落を読み、新しい挙動が書いてあり、日本語版と英語版の内容がそろっていることを確かめる。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |

## Dependency notes

- なし（1 task）
