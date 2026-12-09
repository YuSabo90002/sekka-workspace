---
id: T009
title: cbindgen の設定を直し、インストールされるヘッダの不透明型を SekkaContextFfi・SekkaDictionaryFfi、公開の定数を SEKKA_ で始まる名前で出し、C でコンパイルできることを CI で確かめる
wave: 3
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - libsekka/cbindgen.toml
  - libsekka/tests/c/header_check.c
  - .github/workflows/ci.yml
---

# T009 — cbindgen の設定を直し、インストールされるヘッダの不透明型を SekkaContextFfi・SekkaDictionaryFfi、公開の定数を SEKKA_ で始まる名前で出し、C でコンパイルできることを CI で確かめる

## Context

- 作者の裁定（2026-12-09、build の途中、wave 2 のレビューの警告から）: 「1（cbindgen の設定でヘッダの型名を SekkaContextFfi に直す task を M024 に足す）」。
- 見つかったこと（wave 2 のレビュー `.project/review/wave-2.cycle1.md` の T006 の警告）: `cargo cinstall` が置くヘッダ（インストール先の include の sekka の sekka.h）は、`libsekka/cbindgen.toml` の `[export] prefix = "Sekka"` のため、不透明型を `SekkaSekkaContextFfi`・`SekkaSekkaDictionaryFfi` と出す（手元のインストール先のヘッダの95・103行目）。公開の定数も `SekkaSEKKA_DICT_OK` のように前置され、内部の定数（`FORMAT_VERSION`・`HEADER_LEN`・`KEY_RECORD_LEN`・`ROMAN_RECORD_LEN`・`SYMSPELL_ROW_LEN`・`MOD_SHIFT`・`MAX_SELECTION_KEYS`・`MIN_INDEX_ROMAN_LEN`）まで `Sekka` を前置して出ている。
- libsekka の README の C ABI の節（T006）・fcitx5-sekka の手書きの宣言 `fcitx5-sekka/src/sekka.h`・憲章の FFI 境界規約（不透明型は `SekkaXxxFfi`、例 `SekkaContextFfi`・`SekkaDictionaryFfi`）は `SekkaContextFfi` と書いている。ヘッダだけが規約から外れていて、README のとおりに C で書くとコンパイルできない。
- リポジトリの中で前置された名前（`SekkaSekka`・`SekkaSEKKA_`・`SekkaMOD_` など）を使う所は無い（fcitx5-sekka は手書きの宣言を使い、windows-sekka は rlib でリンクする）。
- CI のヘッダの使い手: `.github/workflows/ci.yml` の fcitx5-sekka（C++）のジョブが `libsekka` で `cargo cinstall --release --prefix=/usr --libdir=lib` を走らせている（47〜49行目）。

## Approach

- `libsekka/cbindgen.toml` の `[export] prefix = "Sekka"` を外す。Rust の型はすでに `SekkaContextFfi`・`SekkaDictionaryFfi`、C ABI の定数はすでに `SEKKA_*` という名前なので、前置は要らない。
- 前置を外すと、内部の定数（上の Context の8つと、`pub` の `&str`・`&[..]`・`Duration` の定数のうち cbindgen が出すもの）が前置無しの一般的な名前（`FORMAT_VERSION`・`MOD_SHIFT` など）で C の名前空間に出る。`[export] exclude` に並べて出さない。ヘッダに残る `#define` は `SEKKA_` で始まるもの（C ABI の定数と include_version の `SEKKA_MAJOR` など）だけにする。C ABI の定数（`SEKKA_DICT_*`・T002 の `SEKKA_PREEDIT_*` など、`capi.rs` が `pub const SEKKA_*` で出すもの）は除かない。
- `cbindgen.toml` の `[fn]` の注記の `SekkaSekkaContextFfi` の例は、前置を外したことと合うように英語で書き直す（コメントは英語、憲章）。
- `libsekka/tests/c/header_check.c` を足す: `#include <sekka/sekka.h>` し、README の宣言どおりの型名で `SekkaContextFfi *ctx = sekka_context_new();`・`SekkaDictionaryFfi *` を受ける1行・`SEKKA_PREEDIT_EMPTY`・`SEKKA_DICT_OK` を使い、`sekka_context_free(ctx)` で終える、リンクしなくてよい（構文と型の検査だけの）最小の C ファイル。コメントは英語。
- `.github/workflows/ci.yml` の fcitx5-sekka（C++）のジョブの「Build and install libsekka」の後に、`cc -std=c11 -Wall -Wextra -Werror -fsyntax-only` で `libsekka/tests/c/header_check.c` をインストール済みのヘッダに対して検査し、`grep` で `SekkaSekka` と、前置の残り（`Sekka` の直後に大文字の定数名が続く `#define`）がヘッダに無いことを確かめる段を足す（回帰テスト、憲章 II）。他のジョブ・段は変えない。
- C ABI の関数の名前・引数・戻り値・意味は変えない（N6、憲章 FFI 境界規約）。型名は C の宣言の名前だけで、ABI（記号名・呼び出し規約・レイアウト）は変わらない。
- 版は上げ直さない（T008 の 0.14.0 のまま）。

## Interface contract

- None
<!-- ヘッダの名前だけを規約に合わせる。他の task とシンボル・形式を受け渡さない（README・手書きの宣言はすでに SekkaContextFfi） -->

## Intent coverage

- SC8

## Acceptance criteria

1. SC8（README と同じ内容の分）: `cargo cinstall` で入れたヘッダ（include の sekka の sekka.h）に `typedef struct SekkaContextFfi SekkaContextFfi;` と `typedef struct SekkaDictionaryFfi SekkaDictionaryFfi;` があり、`SekkaSekka` が無い。`#define` の名前はすべて `SEKKA_` で始まり、`SEKKA_PREEDIT_EMPTY` と `SEKKA_DICT_OK` がある。
2. `libsekka/tests/c/header_check.c` が、インストールされたヘッダに対して `cc -std=c11 -Wall -Wextra -Werror -fsyntax-only` で通る。
3. `.github/workflows/ci.yml` の fcitx5-sekka（C++）のジョブに、2 と 1 の `SekkaSekka` の不在を確かめる段がある。
4. libsekka の `cargo test`・`cargo clippy --all-targets -- -D warnings` が通り、fcitx5-sekka が新しいヘッダの libsekka に対してビルドされ GoogleTest が通る（ABI は変わらない）。

## Verify

```bash
set -e
export LC_ALL=C && test -z "$(grep -nE '^prefix *= *"Sekka"' libsekka/cbindgen.toml)" && grep -qF 'libsekka/tests/c/header_check.c' .github/workflows/ci.yml && grep -qF 'SekkaContextFfi' libsekka/tests/c/header_check.c && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; P="$(mktemp -d)"; (cd libsekka && cargo cinstall --offline --release --prefix="$P" --libdir=lib >/dev/null); H="$P/include/sekka/sekka.h"; grep -qxF "typedef struct SekkaContextFfi SekkaContextFfi;" "$H"; grep -qxF "typedef struct SekkaDictionaryFfi SekkaDictionaryFfi;" "$H"; test -z "$(grep -nF SekkaSekka "$H")"; test -z "$(grep -E "^#define " "$H" | grep -vE "^#define SEKKA_")"; grep -qE "^#define SEKKA_PREEDIT_EMPTY " "$H"; grep -qE "^#define SEKKA_DICT_OK " "$H"; cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$P/include" libsekka/tests/c/header_check.c; (cd libsekka && cargo test --offline -q >/dev/null && cargo clippy --offline --all-targets -q -- -D warnings); B="$(mktemp -d)"; PKG_CONFIG_PATH="$P/lib/pkgconfig:${PKG_CONFIG_PATH:-}" cmake -S fcitx5-sekka -B "$B" -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$P" >/dev/null; cmake --build "$B" --parallel >/dev/null; LD_LIBRARY_PATH="$P/lib" ctest --test-dir "$B" --output-on-failure >/dev/null; rm -rf "$P" "$B"'
```

Heavy: yes

## Log

- 2026-12-09 — created by orchestrator in plan build-repair (user ruling 「1（cbindgen の設定でヘッダの型名を SekkaContextFfi に直す task を M024 に足す）」)
