# Plan — fcitx5-sekka M005（affix-input）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- M004 の Project verify と同じコマンド（SYNTHESIS Settled、INTENT SC6）。worktree の根から
     dev shell の中で実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 接頭辞・接尾辞の入力と README

Goal: （build recovery、INTENT C1・C2 の後）`>` をローマ字のバッファにためて Ctrl-J のときだけ接頭辞・接尾辞の読みとして引けるようにし、接頭辞・接尾辞の項目が普通の変換に混ざる不具合を止める（T001）。README の日英に打ち方と登録中のカーソルキーを書く（T002、着地済み）。C1 で例の打鍵が `chou>` に直ったので、T002 の README の例の修正は T001 が受け持つ（T001 は README 4本を files に持ち、T002 に依存する）。C2 で E7・SC2（`Nihon`）・E8（BackSpace で `chou`）の例が直ったので、README の `nihon` の例の修正も T001 が受け持つ。
Review depth: full

## Surface contract

### Sekka の入力（fcitx5 の入力パネルとアプリへの確定） — T001

Criteria: SC1, SC2, SC3, SC4
Entry: Sekka を有効にした入力欄でローマ字を打ち、Ctrl-J で変換する。E2E では隔離 fcitx5 の preedit（client preedit / `UpdateClientSideUI`）と `CommitString` で観測する。
States: empty — 何も無いところで `>` を打つと `>` がバッファにたまる（アプリには渡らない）。loading — 該当なし（キーごとに同期）。error — 辞書に無い `>` を含む読みは D-05 の生成候補（ひらがな・カタカナ・ローマ字のまま）を出す。success — `chou>` Ctrl-J で「超」、変換した語の直後の `>teki` Ctrl-J で「的」。Ctrl-J を押さなければ今と同じ文字が確定する。
Walkthrough:
1. E2E（`e2e/test_affix_input.py`、フル辞書）で `chou>` Ctrl-J を打ち、候補が「超」になること、続けて次の語を打つと「超」が確定すること、Ctrl-J のくり返しで候補が替わること、BackSpace で D-160 のとおり `chou` になることを見る（SC1・E6・E8）。`kan>`・`>` だけ・`chou>kousoku` の Ctrl-J を見る（E1・E2）。
2. `Nihon` Ctrl-J の後に `>teki` Ctrl-J を打ち、「日本」が確定してから「的」が出ることを見る（SC2・E4）。何も無いところの `>` がたまることを見る（E3）。
3. Ctrl-J を押さない `a>b`＋空白、`>`＋空白が今と同じ文字で確定すること、`/` の区切りが変わらないことを見る（SC3・N1・N2）。
4. `muke`・`gumi`・`me` の変換で、`>` を含む読みにしか無い語（向け・組み・〉＞》≫）が候補に出ないこと、`ano` の 彼の・`me` の 牝 を選んで確定したときの学習の読みが `かの`・`めす` であること、ユーザー辞書に `>` を含む読みが入らないことを見る（SC4・E7、C2）。

### README（libsekka・fcitx5-sekka の日英） — T001

Criteria: SC5
Entry: 公開リポジトリの `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` を開く。
States: empty — 該当なし。loading — 該当なし。error — 該当なし。success — 接頭辞・接尾辞の打ち方の節と、単語登録の段落のカーソルキーの記述がある。
Walkthrough:
1. 4本の README を開き、接頭辞（`chou>` Ctrl-J）・接尾辞（`Nihon` Ctrl-J で出した語の直後の `>teki` Ctrl-J）・Ctrl-J を押さなければそのまま確定すること、が書いてあることを読む。
2. 単語登録の段落に、←/→/Home/End（テンキーを含む）と Delete の説明があることを読む。日本語版と英語版の内容がそろっていることを確かめる。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T001 | AC4 |
| SC5 | T002 | AC1 |
| SC5 | T001 | AC6 |
| SC6 | T001 | AC7 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E7 | T001 | e2e/test_affix_input.py |

## Dependency notes

- T001 → T002: files の重なり（README 4本）。T001 は着地済みの T002（`b5318b0`）の README の接頭辞の例 `cho>` を、INTENT の Corrections C1 に従って `chou>` に、接尾辞の例 `nihon` を C2 に従って `Nihon` に直す。レビューでは、T001 の base が T002 の landing を含み、T001 の README の差分が例の打鍵の修正（と実装との食い違いの修正）に限られることで見える。T002 の Verify は同じ wave なので T001 の着地のときに再実行されず、その `cho>` の確認は C1 により古くなっている。
