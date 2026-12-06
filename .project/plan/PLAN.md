# Plan — fcitx5-sekka M021（post-conversion-hint）

<!-- Quick lane: orchestrator が直接書いた（planner なし）。Executed by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M020 と同じ（SYNTHESIS Settled、INTENT SC7）。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 変換した後のヒント

Goal: Ctrl-J の後（第1候補の表示・選び直し）でヒントのキーを押すと元のローマ字に戻ってヒントのキーを足し、`Kandou` Ctrl-J `;aida` Ctrl-J で間道になるようにする。Esc・Ctrl-G は `;` を押す前の表示に戻り、BackSpace は1文字ずつ消す。libsekka の振る舞いと単体テスト（T001）、隔離 fcitx5 での e2e と README 日英（T002）。版は上げない。
Review depth: full

## Surface contract

### キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド） — T002

Criteria: SC1, SC2, SC3, SC4, SC5
Entry: Sekka を有効にした入力コンテキストへのキーの押し（隔離 fcitx5 に DBus の `ProcessKeyEvent` で送る。実機ではアプリでのタイピング）、フル辞書（SKK-JISYO.L 由来）、`HintKey` 既定 `;`
States: 空 → ローマ字の入力中 → 第1候補の表示（Ctrl-J の後、プリエディット 感動）→ `;` でローマ字の入力中（`Kandou;`、ヒントを打っている途中）→ Ctrl-J で絞り込んだ第1候補（間道）→ 候補ウィンドウ（選び直し）→ 確定。取消は `;` を押す前の表示へ。0件のときは本体だけの候補（エラーは無い）
Walkthrough:
1. `Kandou` Ctrl-J（感動）→ `;` でプリエディット `Kandou;`・CommitString 無し → `aida` → Ctrl-J で第1候補 間道、もう一度 Ctrl-J の候補ウィンドウが `Kandou;aida` Ctrl-J Ctrl-J と同じことを見る。`Wa` Ctrl-J `;heiwa` Ctrl-J で 和、`;Aida` でも 間道 を見る（SC1）。
2. `Kandou` Ctrl-J Ctrl-J（候補ウィンドウ）→ `;` でウィンドウが閉じ `Kandou;`・CommitString 無し → `aida`（ラベルとして働かない）→ Ctrl-J で 間道。Ctrl-N の後・Ctrl-K の後の `;` も見る（SC2）。
3. `Kandou` Ctrl-J `;ai` → Esc で 感動・CommitString 無し・ForwardKey 無し。Ctrl-G も。選び直しからの `;ai` Esc で 感動。Ctrl-K の後の `;ai` Esc で カンドウ。BackSpace ×3 で `Kandou`、続く Esc で `Kandou` が文字のまま確定して Esc が渡ることを見る（SC3）。
4. `Kandou` Ctrl-J の後の `;heiwa`・`;xyzq`・`;`・`;aid`・`;ai;da` + Ctrl-J が `Kandou` + Ctrl-J と同じ候補であることを見る。`kandou`・`OkonaU`・`Nihon` Ctrl-J `>teki` の後の `;aida` Ctrl-J と、`StickyShiftKey` が `;` のときの出力を見る（SC4）。
5. `;aida` を打っている途中のプリエディットとガイド `[間道]`、確定した後の学習（あいだ・かんどうあいだで引いても学習されていない）、`Kandou;ai` での明示的なリセット（D-15）で 感動 が確定し、本当のフォーカスの移動（D-14）では何も確定しないことを見る（SC5、C1）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC2 | T002 | AC2 |
| SC3 | T002 | AC3 |
| SC4 | T002 | AC4 |
| SC5 | T002 | AC5 |
| SC6 | T002 | AC6 |
| SC7 | T001 | AC2 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|

## Dependency notes

- T002 → T001: T002 の e2e は、T001 が land した libsekka の振る舞い（Ctrl-J の後のヒントのキーが元のローマ字に戻り、Esc・Ctrl-G が `;` を押す前の表示に戻る）を cinstall して確かめる。T001 が land する前の libsekka では T002 の e2e が落ちる（レビューは T001 の landing の後の T002 の base で、`e2e/test_hint_after_conversion.py` が通ることで見る）。

## Wave 2 — README の既存の行を元に戻す（patch: P001）

Goal: project Verify の `tools/tests/test_readme_install.py::test_既存の文面は変わっていない` が落ちないよう、T002 が書き換えた `fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md` の baseline（`e186de3`）の行を一字一句元に戻し、変換した後のヒント（SC6）の説明は足した行だけで書く（T003）。日英は同じ内容（N6）。`tools/tests` は変えない（SC7・N7）。
Review depth: full
