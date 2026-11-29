---
id: T002
title: fcitx5-sekka に設定 HintKey を足して libsekka に渡し、E2E と README でヒントの絞り込みを確かめ、版を 0.9.0 にする
wave: 1
deps: [T001]
status: done
agent: build_T002
base: f85eab17627864d609caeaf50bda6dd56177b2fa
worktree: null
task_branch: null
files:
  - fcitx5-sekka/src/sekkaconfig.h
  - fcitx5-sekka/src/sekka.h
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/test/CMakeLists.txt
  - fcitx5-sekka/test/hint_key_test.cpp
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - fcitx5-sekka/CMakeLists.txt
  - fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in
  - e2e/test_hint_narrowing.py
  - e2e/test_config_trigger_key.py
---

# T002 — fcitx5-sekka に設定 HintKey を足して libsekka に渡し、E2E と README でヒントの絞り込みを確かめ、版を 0.9.0 にする

## Context

M012 は SKK のヒントによる候補の絞り込みを Sekka に入れる（`.project/intent/INTENT.md`）。T001 が libsekka に絞り込みと C ABI 関数 `sekka_context_set_hint_key` を入れ、libsekka の版を 0.9.0 にする。T002 は fcitx5-sekka の設定（`fcitx5-sekka/src/sekkaconfig.h` の `FCITX_CONFIGURATION`、今は DictionaryPath・UserDictionaryPath・TriggerKey・SandS・StickyShiftKey）に `HintKey`（既定 `;`）を足し、`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine::applyKeyOptions`（`sekka_context_set_key_options` を呼んでいる所、M010）と同じ形で libsekka に渡す。E2E は `e2e/test_sands_sticky.py` と同じく `sekka_session_factory` と設定の `SetConfig` を使い、フル辞書は `e2e/conftest.py` の `fulldict_db`（SKK-JISYO.L 由来）。SKK-JISYO.L では かんどう /感動/勘当/完動/間道/官道/貫道/、あいだ /間/相田/愛田/藍田/会田/合田/英田/、わ /和/輪/環;≒輪/話/羽;…/、へいわ /平和/。版の書き換えは M011 の T001（`.project/archive/011-version-0-8-0/tasks/T001-version-0-8-0.md`）と同じ所。

## Approach

- 規則は INTENT.md の SC1〜SC8 と Edge coverage の Detail が正。fcitx5-sekka は libsekka の候補をそのまま写し、候補を絞り・並べ替えない（N2、憲章 III）。
- 設定: `fcitx::Option<fcitx::Key> hintKey{this, "HintKey", _("Hint key"), fcitx::Key("semicolon")}` の形（表示名は既存の項目に合わせてよい）。`applyKeyOptions` で、修飾の無いキーならその keysym を、そうでなければ 0 を `sekka_context_set_hint_key` に渡す。受け付けるかは libsekka だけが決める（`StickyShiftKey` と同じ扱い）。設定を変えたとき（`reloadConfig`・`setConfig` の経路）と新しい入力コンテキストで呼ばれ、再起動なしで効く（SC5）。
- `fcitx5-sekka/src/sekka.h` に T001 の Interface contract のとおりの C の宣言を足す（手書きの宣言の並び）。GoogleTest `fcitx5-sekka/test/hint_key_test.cpp` で C ABI の返り値と、`;` での絞り込み・sticky shift 優先を確かめ、`fcitx5-sekka/test/CMakeLists.txt` に足す。
- E2E `e2e/test_hint_narrowing.py`（日本語のテスト名・コメント）: SC1〜SC5 と E1〜E14 を隔離 fcitx5 で確かめる。SC1 の候補の規則は、テストが SKK-JISYO.L の「あいだ」の候補の字の集合を使って、候補ウィンドウの各候補がその字を1文字以上含むことと、`Kandou` + Ctrl-J の候補の順の部分列であることを見る。SC3 は対象外の入力（`kandou;aida`・`OkonaU;aida`・`kanJi;aida`・`12;34`・`K;aida`）を `HintKey` を空にしたセッションの結果と比べる。SC4 の学習は、確定した後に同じセッションで `Aida` + Ctrl-J・`Kandouaida` + Ctrl-J の第1候補が変わっていないことなどで、ユーザー辞書に入っていないことを見る。
- `e2e/test_config_trigger_key.py`: value 辞書のキー集合の期待に `HintKey` を足すことだけを変える。それ以外の期待値を変えない（SC8 の唯一の例外、LESSONS.md）。
- README: `fcitx5-sekka/README.md` の「SandS と sticky shift」の節の近くに、ヒントの絞り込みの節（打ち方 `Kandou;aida` + Ctrl-J → 間道 の例・`Wa;heiwa` → 和・残る候補の規則・0件のとき・働く範囲・`HintKey` の既定と選べないキー・`StickyShiftKey` と同じキーなら sticky shift を優先）を足し、設定の表に `HintKey` の行を足す。`README.en.md` に同じ内容を英語で書く（N9: 実装に無い動きを書かない）。
- 版: `fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.9.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.9.0`（行の形は変えない、`fcitx5-sekka/bin/sekka_version.sh` が読む）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.9.0)`。metainfo は `<releases>` の直後に `<release version="0.9.0" date="<YYYY-MM-DD>"/>` を1行足す（既存の行と同じ字下げ、日付はこの task を land する日）。既存の `<release>` 行は1文字も変えない。リンクの仕方（`PkgConfig::SEKKA`）は変えない。
- 公開サブツリー内のコメントは英語。N4（judgment）: テストの期待値を緩めない・xfail・skip を足さない。N5（judgment）: E2E は `e2e/conftest.py` の隔離ハーネスだけで行い、`dbus-run-session` を使わず、`~/.config/fcitx5` に書き込まず、実デスクトップの fcitx5 に触れない。N6（judgment）: 公開リポジトリへの push・タグ、`mirror/*` の push、`tools/mirror.sh --push` をしない。
- Verify の `readelf` の出力は `LC_ALL=C` で読む（ホストが `LANG=ja_JP.UTF-8`、M011 の教訓）。

## Interface contract

- C ABI 関数 `sekka_context_set_hint_key`（Rust 側の定義は T001 の `libsekka/src/capi.rs`、C の宣言は T002 の `fcitx5-sekka/src/sekka.h`）:
  - Rust: `pub unsafe extern "C" fn sekka_context_set_hint_key(ctx: *mut SekkaContextFfi, hint_keysym: u32) -> c_int`
  - C: `int sekka_context_set_hint_key(SekkaContextFfi *ctx, uint32_t hint_keysym);`
  - `hint_keysym`: 0 でヒント OFF。それ以外はヒントのキーの keysym で、0x21〜0x7E のうち英数字（0-9・A-Z・a-z）と `-`（0x2D）・`/`（0x2F）・`>`（0x3E）を除いた値だけを受け付ける。
  - 返り値: 反映したら 1（0 で OFF にしたときも 1）。`ctx` が NULL かパニックを捕捉したら 0。受け付けない値なら、ヒントを OFF にして 0 を返す。
  - `sekka_context_new` の直後はヒント OFF（0 と同じ）。ほかの状態（ローマ字バッファ・候補・Space を押している状態・sticky の保留）は変えない。
  - ヒントのキーが `sekka_context_set_key_options` の `sticky_keysym` と同じ値のときは、sticky shift を優先し、ヒントは働かない。呼ぶ順に関わらない。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6
- SC7
- SC8

## Acceptance criteria

1. SC1: `e2e/test_hint_narrowing.py` が、フル辞書・`HintKey` 既定（`;`）・sticky shift OFF で、`Kandou;aida` + Ctrl-J の第1候補が「間道」、`Wa;heiwa` + Ctrl-J の第1候補が「和」であること、選び直しの候補が規則どおり（E5・E7）、`Kandou;Aida` が同じ（E4）、`Kandou;ai;da` が最初の区切りで分かれる（E3）、選び直しの Ctrl-J・Ctrl-P・Esc が絞り込んだ候補の中で動く（E10）ことを確かめる。
2. SC2: 同じファイルが、`Kandou;heiwa`（重なる字が無い）・`Kandou;xyz`（見出しが無い）・`Kandou;`・`Kandou;aid` の候補が `Kandou` + Ctrl-J と同じことを確かめる（E1・E6・E8・E9）。
3. SC3: 同じファイルが、`kandou;aida`・`OkonaU;aida`・`kanJi;aida`・`12;34`・`K;aida` の結果（プリエディット・第1候補・候補・確定する文字列）が `HintKey` を空にしたときと同じことを確かめる（E2）。
4. SC4: 同じファイルが、打っている途中のプリエディットが `Kandou;aida`、Ctrl-J を一度押した後のガイドが `[間道]`、絞り込んだ候補を確定してもヒントの読み・つながった読みがユーザー辞書に入らない（N3）、Ctrl-J 直後の Ctrl-U が「かんどう」・Ctrl-K が「カンドウ」、選び直し中の Ctrl-L が `Kandou;aida`、BackSpace がローマ字 `Kandou;aid` に戻す（E11）ことを確かめる。
5. SC5: 同じファイルが、`GetConfig` の desc に `HintKey` が出て既定が `;` であること、`SetConfig` で変えると再起動なしで効く（`colon` にすると `Kandou:aida` が絞り込まれ `Kandou;aida` は絞り込まれない）こと、空・`a`・`1`・`minus`・`slash`・`greater` では絞り込まない（E12）こと、`StickyShiftKey` を `semicolon` にすると `;kanji` + Ctrl-J が「漢字」で `Kandou;aida` は絞り込まない（E13・N8）こと、打っている途中で変えたら Ctrl-J のときの設定が効く（E14）ことを確かめる。`fcitx5-sekka/test/hint_key_test.cpp` が C ABI の返り値を確かめる。
6. SC6: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に Approach の内容が同じに書かれ、設定の表に `HintKey` の行がある。
7. SC7: CMakeLists の3か所が 0.9.0、metainfo の先頭が `<release version="0.9.0" date="YYYY-MM-DD"/>` で既存の行は不変。cinstall の後 `pkg-config --modversion sekka` が `0.9.0`、`libsekka.so.0.9.0` の SONAME が `libsekka.so.0.9`、install した `sekka.so` の `NEEDED` に `libsekka.so.0.9` があり `libsekka.so.0.8` が無い（E15）。
8. SC8: project Verify がすべて通る。`e2e/test_config_trigger_key.py` の変更は value 辞書のキー集合に `HintKey` を足すことだけ。

## Verify

```bash
grep -qF 'sekka_context_set_hint_key' fcitx5-sekka/src/sekka.h && grep -qF '"HintKey"' fcitx5-sekka/src/sekkaconfig.h && grep -qF 'HintKey' fcitx5-sekka/README.md && grep -qF 'HintKey' fcitx5-sekka/README.en.md && grep -qF '"HintKey"' e2e/test_config_trigger_key.py && test -f e2e/test_hint_narrowing.py && grep -qxF 'project(fcitx5-sekka VERSION 0.9.0 LANGUAGES CXX)' fcitx5-sekka/CMakeLists.txt && grep -qxF '# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.9.0' fcitx5-sekka/CMakeLists.txt && grep -qxF 'pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.9.0)' fcitx5-sekka/CMakeLists.txt && grep -A1 -F '<releases>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in | grep -qE '^    <release version="0\.9\.0" date="[0-9]{4}-[0-9]{2}-[0-9]{2}"/>$' && grep -qxF '    <release version="0.8.0" date="2026-11-29"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && grep -qxF '    <release version="0.1.0" date="2026-09-26"/>' fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && test "$(pkg-config --modversion sekka)" = 0.9.0 && LC_ALL=C readelf -d "$SEKKA_PREFIX/lib/libsekka.so.0.9.0" | grep -qF "Library soname: [libsekka.so.0.9]" && SO="$(find "$SEKKA_PREFIX" -path "*/fcitx5/sekka.so" | head -n1)" && test -n "$SO" && LC_ALL=C readelf -d "$SO" | grep -qF "Shared library: [libsekka.so.0.9]" && ! LC_ALL=C readelf -d "$SO" | grep -qF "libsekka.so.0.8"'
```
<!-- 前半の grep は T002 の4か所（宣言・設定・README 日英・設定キーの集合・E2E のファイル）と版の書き換えを確かめる。後半は project Verify と同じ順で全層を流し、版と SONAME と sekka.so の結び付きを LC_ALL=C で確かめる。 -->

Heavy: yes

## Log

- 2026-11-29 — created by orchestrator (quick lane)
- 2026-11-29 — build_T002（coder）: 実装。`sekkaconfig.h` に `hintKey`（`"HintKey"`、既定 `fcitx::Key("semicolon")`）。`sekka.h` に `sekka_context_set_hint_key` の手書きの宣言と `applyKeyOptions` の doc。`sekka.cpp` の `applyKeyOptions` で、修飾の無いキーなら keysym、それ以外は 0 を `sekka_context_set_hint_key` に渡す（新しい入力コンテキストと `reloadConfig`・`setConfig` の経路の両方から呼ばれる）。候補には手を加えない（N2）。GoogleTest `test/hint_key_test.cpp`（9件: NULL・返り値・新しい context は OFF・`;` での分割・`+` のバッファ・拒否で OFF・小文字は対象外・sticky 優先（呼ぶ順の両方）・Ctrl-J のときのキーが効く。辞書を読まないので、絞り込みの結果は本体の変換と同じであることで確かめる）を `test/CMakeLists.txt` に追加。E2E `e2e/test_hint_narrowing.py`（24件、フル辞書、SC1〜SC5・E1〜E14、候補の全体はページ単位で Ctrl-N を送って集め、あいだ・へいわ の字の集合は SKK-JISYO.L の元の行から作る。SC2 は「案2」どおり英字の候補も含めて `Kandou` と同じ）。`e2e/test_config_trigger_key.py` は value のキー集合に `"HintKey"` を足しただけ。README 日英にヒントの節と設定の表の行。版: CMakeLists の3か所を 0.9.0、metainfo の `<releases>` 直後に `<release version="0.9.0" date="2026-11-29"/>`（既存の行は不変）。
- 2026-11-29 — build_T002（coder）: E14 の記録: fcitx5 では `SetConfig` が既存の `reloadConfig` → `reloadDictionaries` の経路で打っている途中のローマ字を `reset(true)` で確定する（M010 までと同じ）。そのため E2E は「途中で変えても前の設定で変換しない・その後の Ctrl-J は新しい設定を使う」を確かめ、バッファを残したまま設定を変えて Ctrl-J のときの設定が効くことは C ABI の GoogleTest（`TheKeyInEffectAtTheTriggerDecides`）で確かめた。
- 2026-11-29 — build_T002（coder）: Verify 実行（リポジトリの根）: exit 0。tools/tests 60 passed、cargo test（lib 557 passed・1 ignored、ほか 21/14/3/18/1 passed）、clippy・fmt pass、ctest 110/110、E2E 337 passed + 1 xfailed（既存）、pkg-config 0.9.0・SONAME libsekka.so.0.9・sekka.so の NEEDED は libsekka.so.0.9 で 0.8 なし。
- 2026-11-29 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking parking_lot v0.11.2
      Checking regex-automata v0.4.14
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking regex v1.12.3
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking tinytemplate v1.2.1
      Checking sekka v0.9.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.74s
  ```
