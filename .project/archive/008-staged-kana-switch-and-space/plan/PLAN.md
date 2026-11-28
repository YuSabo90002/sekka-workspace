# Plan — fcitx5-sekka M008（staged-kana-switch-and-space）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- M007 の Project verify と同じコマンド（SYNTHESIS Settled、INTENT SC5）。worktree の根から
     dev shell の中で実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 確定表示の切り替え・選び直しのスペースと q・0.7.2

Goal: Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K でひらがな・カタカナへ直接切り替え、選び直しの間のスペースと `q` を外し、README に選び直しのキーを一覧で書く（T001）。両サブツリーの版を 0.7.2 にする（T002）。公開ミラーへの push は ship と merge の後の手作業。
Review depth: full

## Surface contract

### Sekka の入力（fcitx5 の入力パネルとアプリへの確定） — T001

Criteria: SC1, SC2
Entry: Sekka を有効にした入力欄でローマ字を打ち、Ctrl-J で変換する。E2E では隔離 fcitx5 の preedit（`UpdateFormattedPreedit`／client preedit）・候補パネル（`UpdateClientSideUI`）・`CommitString` で観測する。
States: empty — 何も無いところの Ctrl-U・Ctrl-K・スペース・`q` は今と同じ（アプリへ渡る、または D-158）。loading — 該当なし（キーごとに同期）。error — 目当ての種類の候補が無いときの Ctrl-U・Ctrl-K は何も変えない（E4）。success — Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K で表示がひらがな・カタカナに替わり（ウインドウは出ない）、次のキーで確定する。選び直しの間のスペース・`q` は選んだ候補を確定してから入る。
Walkthrough:
1. E2E（フル辞書）で `Kanji` Ctrl-J（「漢字」）Ctrl-U と打ち、preedit が「かんじ」で候補ウインドウが出ず、何も確定しないことを見る。続けて Ctrl-K で「カンジ」、スペースで「カンジ 」が確定することを見る（SC1・E3）。
2. 切り替えた後の Ctrl-J で選び直しが切り替えた候補から始まること、BackSpace が元のローマ字に戻して1文字消すこと、Ctrl-A・Ctrl-E は今までどおり確定してアプリへ渡ることを見る（E1・E2・N1）。
3. `Kanji` Ctrl-J Ctrl-J（ウインドウ）スペースで「漢字 」が確定すること、`q` で「漢字」が確定して `q` が次のローマ字になること、Ctrl-J・Ctrl-N・Esc・Ctrl-G が今までどおりであることを見る（SC2・N2）。

### 単語登録のポップアップ（fcitx5 の入力パネル） — T001

Criteria: SC6
Entry: 読みを打って Ctrl-J、Ctrl-R で単語登録に入る。E2E では隔離 fcitx5 の入力パネルで観測する。
States: empty — 内側に何も表示していないときの Ctrl-U・Ctrl-K は今と同じ。loading — 該当なし。error — 該当なし。success — 内側の段で Ctrl-J の後に Ctrl-U・Ctrl-K を押すと、その段の表示がひらがな・カタカナに替わり、次のキーで単語のカーソルの位置に入る。
Walkthrough:
1. 登録中に内側で変換し、Ctrl-K で表示がカタカナに替わってウインドウが出ず単語が変わらないこと、続く入力で単語のカーソルの位置にカタカナが入ることを E2E で見る（SC6）。入れ子ではいちばん内側だけが替わること、ポップアップのほかのキーが今までどおりであることを見る（E9・N9）。

### README（libsekka・fcitx5-sekka の日英） — T001

Criteria: SC3
Entry: 公開リポジトリの `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` を開く。
States: empty — 該当なし。loading — 該当なし。error — 該当なし。success — 選び直しのキーの一覧、確定表示の Ctrl-U・Ctrl-I・Ctrl-K、スペースと `q` の新しい扱いが書いてあり、「本家に準拠する」が無い。
Walkthrough:
1. 4本の README のキーの説明を読み、一覧と新しい挙動があり、日本語版と英語版がそろっていることを確かめる。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T002 | AC1 |
| SC5 | T001 | AC4 |
| SC6 | T001 | AC5 |

## Dependency notes

- なし（T001 と T002 の files は互いに素）
