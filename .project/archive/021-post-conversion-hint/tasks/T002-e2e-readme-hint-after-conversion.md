---
id: T002
title: 変換した後のヒントを隔離 fcitx5 の e2e で確かめ、README 日英に書く
wave: 1
deps: [T001]
status: done
agent: build_t002
base: 647b87179a1daf35a81fa9bfdf27a30c139ddbe1
worktree: null
task_branch: null
files:
  - e2e/test_hint_after_conversion.py
  - e2e/test_key_operations.py
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T002 — 変換した後のヒントを隔離 fcitx5 の e2e で確かめ、README 日英に書く

## Context

T001 が libsekka に、Ctrl-J の後（第1候補の表示・選び直し）のヒントのキーで元のローマ字に戻す振る舞いと、ヒントを打っている途中の取消を入れる（INTENT SC1〜SC5、ユーザーの裁定 論点1「案A」・論点2「2-ii, 2-a」・論点3「全部おすすめ」、2026-12-06）。この task は、それを隔離した fcitx5 でキー入力として確かめ（INTENT の Surfaces「キー入力」、PLAN の Surface contract の Walkthrough 1〜5）、README 日英に書く（SC6）。

今の e2e と README（`5b3afa7`）:

- 変換前のヒントの e2e は `e2e/test_hint_narrowing.py`（`fulldict_db`・`sekka_session_factory`、補助 `_session`・`_変換する`・`_ヒントの字`・`_絞る`）。フル辞書は `e2e/conftest.py` の `fulldict_db`（`SEKKA_E2E_REQUIRE_FULLDICT=1`）。
- `e2e/test_key_operations.py:342-356` の `CHAR_KEYS` の `pytest.param(";", id="記号セミコロン")` と `test_確定表示状態の文字キーは転送されず新しい入力の1文字目になる`（`Nihongo` Ctrl-J の後のキーが日本語を確定してそのキーから入力になる）は、`Nihongo` がヒントを付けられる本体なので、この milestone で `;` だけ動きが変わる（INTENT SC7 の例外）。
- README は `fcitx5-sekka/README.md:161-192`「### ヒントによる候補の絞り込み」、選び直しのキーの表 `:45-57`、表に無いキーの説明 `:58-65`。英語版 `fcitx5-sekka/README.en.md` に同じ節がある。

## Approach

- `e2e/test_hint_after_conversion.py` を新しく作り、PLAN の Surface contract の Walkthrough 1〜5 を `fulldict_db` で確かめる。テスト名は日本語で、SC・E の番号を付ける（`test_hint_narrowing.py` と同じ体裁）。補助は `test_hint_narrowing.py` から import せず、このファイルに置く（既存ファイルを触らない）。各テストでプリエディット・CommitString・ForwardKey・候補ウィンドウを見る。
  - SC1: `Kandou` Ctrl-J `;` で `Kandou;`・CommitString 無し、`aida` Ctrl-J で 間道、Ctrl-J の候補が `Kandou;aida` Ctrl-J Ctrl-J と同じ。`Wa` `;heiwa` → 和。`;Aida` → 間道（E1）。`Linux/Nihongo` Ctrl-J `;` で `Linux` は確定済み・入力が `/Nihongo;` 相当（E2）。
  - SC2: 選び直しからの `;`（そのまま・Ctrl-N の後・2つ目を選んだ後）・Ctrl-K の後の `;`、`aida` がラベルとして働かない（E3・E4）。
  - SC3: Esc・Ctrl-G の戻り先と CommitString・ForwardKey が無いこと、戻った後の Esc、BackSpace で `;` を消した後の Esc（E5・E6）。
  - SC4: 0件の5つ（E7・E8）。ヒントを付けられない本体（`kandou`・`OkonaU`・`Nihon` Ctrl-J `>teki` の後）と `StickyShiftKey` が `;` のときは、`;aida` Ctrl-J の出力が今と同じ（表示中の語が確定し、`;` から次の入力）。
  - SC5: 打っている途中のプリエディットとガイド `[間道]`、確定した後の学習（`Aida`・`Kandouaida` を変換しても間道が学習されていない）、ヒントを打っている途中の明示的なリセット（D-15、入力メソッドの切替を含む）で 感動 が確定し、本当のフォーカスの移動（D-14）では何も確定しない（E9、INTENT C1）。
- `e2e/test_key_operations.py`: `CHAR_KEYS` から `;` を外すか、`;` の場合だけこの milestone の動き（日本語を確定せず、プリエディットが `Nihongo;`）を確かめる形にする。ほかの12キーの期待値は変えない（N7）。
- README 日英: 「ヒントによる候補の絞り込み」に、変換した後のヒント（第1候補の表示・選び直しの両方、`Kandou` Ctrl-J `;aida` Ctrl-J → 間道 の例）、取消（Esc・Ctrl-G は `;` を押す前の表示、BackSpace は1文字ずつ）、働く範囲（ヒントを付けられない本体と sticky shift 優先は今と同じ）とフォーカスの扱いを足す。選び直しのキーの表か「表に無いキー」の説明に、ヒントのキーの例外を書いて食い違わないようにする。日英は同じ内容（N6）。
- E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まない（N7）。公開・push・タグはしない。
- 打鍵して振る舞いが T001 の契約と違うときは、e2e の期待値を合わせず、Log に `NEEDS-ORCHESTRATOR:` で止まる。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6

## Acceptance criteria

1. SC1: `e2e/test_hint_after_conversion.py` が Walkthrough 1（第1候補の表示からのヒント、和、`;Aida`、`/` の保持）を隔離 fcitx5 で確かめ、通る（E1・E2、N1）。
2. SC2: 同じファイルが Walkthrough 2（選び直しからの `;`、ページを移った後・2つ目を選んだ後・Ctrl-K の後、ラベルとして働かない）を確かめ、通る（E3・E4、N2）。
3. SC3: 同じファイルが Walkthrough 3（Esc・Ctrl-G の戻り先、何も確定せず Esc を渡さない、戻った後の Esc、BackSpace の後の Esc）を確かめ、通る（E5・E6、N3）。
4. SC4: 同じファイルが Walkthrough 4（0件の5つ、ヒントを付けられない本体と sticky shift 優先は今と同じ）を確かめ、通る（E7・E8、N4）。
5. SC5: 同じファイルが Walkthrough 5（表示・ガイド・学習・フォーカス）を確かめ、通る（E9、N5）。
6. SC6: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に変換した後のヒントの例（`Kandou` Ctrl-J `;aida` Ctrl-J）・取消・働く範囲・フォーカスの扱いがあり、選び直しのキーの説明と食い違わず、日英が同じ内容（N6）。`e2e/test_key_operations.py` の変更は `;` の扱いだけ（N7）。

## Verify

```bash
export LC_ALL=C && B=5b3afa77aa41d76a5bf362f53abe60ce4567d257 && test "$(grep -c '^def test_' e2e/test_hint_after_conversion.py)" -ge 12 && grep -qE 'Kandou.*Ctrl-J.*;aida.*Ctrl-J' fcitx5-sekka/README.md && grep -qE 'Kandou.*Ctrl-J.*;aida.*Ctrl-J' fcitx5-sekka/README.en.md && git diff --quiet "$B" -- e2e/test_hint_narrowing.py e2e/conftest.py && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && (cd libsekka && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-t002 test_hint_after_conversion.py test_key_operations.py test_hint_narrowing.py test_sands_sticky.py)'
```
<!-- `git diff <base> -- …` は base と作業ツリーを比べる（HEAD との比較は使わない）。T001 が land した後の base で走るので、cinstall する libsekka は T001 の振る舞いを含む。変換前のヒント（test_hint_narrowing.py）と sticky shift（test_sands_sticky.py）の既存 e2e が変わらず通ることも見る。全体の e2e は project Verify が走らせる。 -->

Heavy: yes

## Log

- 2026-12-06 — created by orchestrator (quick lane)
- 2026-12-06 — build_t002: `e2e/test_hint_after_conversion.py` を新規作成（`def test_` 16本、parametrize 込みで 32 件。Walkthrough 1〜5 / SC1〜SC5 / E1〜E9）。セッションはすべて `ClientUnfocusCommit` を立て、候補の見比べは FocusOut で何も確定せず捨てて学習の影響を避ける。フォーカス（E9）は fcitx5-sekka の既存の D-14/D-15 に従い、`Reset`（確定を伴うリセット＝libsekka の `sekka_context_finalize_for_reset`）で `;` を押す前の 感動 が確定し、本当の FocusOut では何も確定しない（`Kandou;ai` も出ない）ことを確かめた（T001 の `hint_after_conversion_commits_the_display_before_the_hint_key_on_focus` と同じ区別）。`e2e/test_key_operations.py` は `CHAR_KEYS` から `;` を外し（13→12キー、ほかの期待値は不変）、`;` は `Nihongo` Ctrl-J の後に確定せずプリエディット `Nihongo;` になる専用テストを足した。README 日英: 選び直しの「表に無いキー」にヒントのキーの例外、「ヒントによる候補の絞り込み」に表の行（`Kandou` Ctrl-J `;aida` Ctrl-J）と、変換した後のヒント・取消・働く範囲とフォーカスの3項目を同じ内容で追加。Verify（base を固定 SHA 5b3afa7 で直書きして実行）: exit 0、pytest 110 passed（test_hint_after_conversion・test_key_operations・test_hint_narrowing・test_sands_sticky）。
- 2026-12-06 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.59s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
- 2026-12-06 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.71s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
- 2026-12-06 — orchestrator: 未 land のまま pending に戻した。build_t002 の Verify は通った（110 passed）が、SC5・E9（フォーカスが移ると 感動 を確定）が既存の D-14/D-15（本当の FocusOut は何も確定しない）と食い違うことが分かり、ユーザーの裁定「フォーカス: (a)」で INTENT を訂正する（build recovery → define）。実装は (a) どおりなので、作業（`e2e/test_hint_after_conversion.py`・`e2e/test_key_operations.py`・README 日英の差分）は orchestrator が退避した（tar の sha256 5ac9a6f41f509cd5e133060b5e19ef8849fd94a30b290209b2f38d2f01894419）。訂正の承認の後、同じ内容で再 dispatch する（この redispatch は実装の失敗によるものではない）。
- 2026-12-06 — build_t002（INTENT C1 の後の再 dispatch）: 退避した4ファイル（`e2e/test_hint_after_conversion.py`・`e2e/test_key_operations.py`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）を同じパスへ戻し、訂正後の契約と照合した。E9 は C1 どおり（`Reset`＝明示的なリセット・入力メソッドの切替（D-15）で `;` を押す前の 感動 を確定し `Kandou;ai` は出ない、本当の FocusOut（D-14）では何も確定しない）、README 日英のフォーカスの項も同じ区別で、変更は不要だった。Verify（base を固定 SHA 5b3afa7 で直書きして実行）: exit 0、pytest 110 passed（test_hint_after_conversion・test_key_operations・test_hint_narrowing・test_sands_sticky）。
- 2026-12-06 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.12.1 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
  note: link against the following native artifacts when linking against this static library. The order and any duplication can be significant on some platforms
  
      Finished `release` profile [optimized] target(s) in 3.60s
      Building pkg-config files
      Building header file using cbindgen
    Populating uninstalled header directory
    Installing pkg-config file
    Installing header file
    Installing static library
    Installing shared library
  ```
