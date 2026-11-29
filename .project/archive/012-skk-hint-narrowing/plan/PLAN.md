# Plan — fcitx5-sekka M012（skk-hint-narrowing）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M011 と同じ（SYNTHESIS Settled、INTENT SC8）。worktree の根から実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — ヒントによる候補の絞り込み

Goal: libsekka にヒントの分割・ぴったり一致の引き・絞り込み・C ABI 関数 `sekka_context_set_hint_key`・版 0.9.0 を入れ（T001）、fcitx5-sekka に設定 `HintKey`（既定 `;`）と呼び出し・版 0.9.0 を入れて、GoogleTest・E2E・README で SC1〜SC8 を確かめる（T002）。対象でない入力と sticky shift を `;` にしている人の動きは変えない。
Review depth: full

## Surface contract

### キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド） — T002

Criteria: SC1, SC2, SC3, SC4
Entry: Sekka を有効にした入力コンテキストへのキーの押し（隔離 fcitx5 に DBus の `ProcessKeyEvent` で送る。実機ではアプリでのタイピング）、フル辞書（SKK-JISYO.L 由来）
States: 空 → ローマ字の入力中（プリエディットに `Kandou;aida`、ガイドに `[間道]`）→ 第1候補の表示（Ctrl-J の後）→ 候補ウィンドウ（選び直し）→ 確定。絞り込みが0件のときは絞り込まない候補（エラーは無い）
Walkthrough:
1. `HintKey` 既定で `Kandou;aida` を打ってプリエディットを見て、Ctrl-J で第1候補「間道」、もう一度 Ctrl-J で候補ウィンドウの候補がすべて「あいだ」の候補の字を含むことを見る。`Wa;heiwa` + Ctrl-J で「和」を見る（SC1）。
2. `Kandou;heiwa`・`Kandou;` + Ctrl-J の候補が `Kandou` + Ctrl-J と同じことを見る（SC2）。
3. `kandou;aida`・`OkonaU;aida`・`12;34` + Ctrl-J が `HintKey` を空にしたときと同じことを見る（SC3）。
4. Ctrl-J を一度押した後に `Kandou;aida` を打ってガイド `[間道]` を見る。Ctrl-J 直後の Ctrl-U・Ctrl-K、選び直し中の Ctrl-L・BackSpace の結果を見る（SC4）。

### fcitx5 の設定画面（`HintKey`） — T002

Criteria: SC5
Entry: `org.fcitx.Fcitx.Controller1` の `GetConfig`・`SetConfig`（`fcitx://config/addon/sekka`、fcitx5-configtool が使うのと同じ口）
States: 既定（`HintKey` は `;`）→ 変更後（再起動なしで効く）。選べないキー・空は絞り込みなし。`StickyShiftKey` と同じキーなら sticky shift を優先
Walkthrough:
1. `GetConfig` の desc に `HintKey` が出て既定が `;` であることを見る。
2. `SetConfig` で `HintKey` を `colon` にし、`Kandou:aida` が絞り込まれ `Kandou;aida` は絞り込まれないことを見る。`a`・`minus`・空にして絞り込まないことを見る。
3. `HintKey` を `semicolon`、`StickyShiftKey` を `semicolon` にし、`;kanji` + Ctrl-J が「漢字」で `Kandou;aida` が絞り込まれないことを見る。

### README（日本語・英語） — T002

Criteria: SC6
Entry: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`
States: 両方に同じ内容の節と設定の表の行がある
Walkthrough:
1. 両方の README を開き、ヒントの打ち方（`Kandou;aida` → 間道）・残る候補の規則・0件のとき・働く範囲・`HintKey` の既定と選べないキー・sticky shift 優先が同じ内容で書かれ、設定の表に `HintKey` の行があるのを見る。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC2 | T002 | AC2 |
| SC3 | T002 | AC3 |
| SC4 | T002 | AC4 |
| SC5 | T002 | AC5 |
| SC6 | T002 | AC6 |
| SC7 | T002 | AC7 |
| SC8 | T002 | AC8 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- T002 → T001: T002 は T001 が `libsekka/src/capi.rs` に定義する `sekka_context_set_hint_key` を `fcitx5-sekka/src/sekka.h` で宣言して呼び、T001 の絞り込みと libsekka 0.9.0（`pkg_check_modules(... sekka>=0.9.0)`）に頼る（Interface contract）。T001 が無いと T002 の configure・リンク・E2E が通らない。
