---
id: T002
title: 両サブツリーの README（日英）に救済・Ctrl-R・Alt の説明を足し、ビルド手順の cwd と辞書規模の実測値を直す
wave: 1
deps: []
status: done
agent: build_T002
base: c6f0b1f1c8872219c05e6ca0ae5291c2ba13dcdf
worktree: null
task_branch: null
files:
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
  - libsekka/README.md
  - libsekka/README.en.md
---

# T002 — 両サブツリーの README（日英）に救済・Ctrl-R・Alt の説明を足し、ビルド手順の cwd と辞書規模の実測値を直す

## Context

利用者向け README は四つの点で実態とずれている。(1) SC5・B7: `fcitx5-sekka/README.md` の「## 操作」節（:10-49）と `README.en.md` の「## Usage」節（:10-57）に、T001 が入れる救済の行（`KAnji` + Ctrl-J → 漢字）と、Ctrl-R による単語登録、Alt 素通しの説明が無い（2026-11-25 に確認）。挙動の事実は `.planning/PROJECT.md:35` と `:249-250` にある: 変換中（確定表示状態・選び直し中）に Ctrl-R で IME 内の登録モードに入り、Sekka 自身の変換で単語を組み立てて（読み, 単語）をユーザー辞書へ登録する。読みは打ったローマ字をかなにしたもの（D-168）、読みはアプリの入力位置、単語はポップアップの auxUp に出る（D-170）、内側の段がまた登録できる（D-171）、登録語は次の変換の第1候補になる（D-182）、取消は Ctrl-R の直前へ戻り、フォーカス喪失は何も出さない（D-174/D-180/D-181）。Sekka が有効な間、`Alt+印字キー` は Alt を外した文字として確定し、preedit・確定表示・候補が残っていればその末尾に連結する（D-184〜D-188）。Enter・Esc・BS・Tab・矢印など文字にできないキーと、Ctrl/Super が重なった Alt はこれまでどおり転送される（D-187/D-188）。(2) DOCS-AUDIT 行1・2（fix-doc、「P1-P2, E1-E8, N1-N4: 全部 recommended」— P2(a): ビルド手順の cwd を一貫させる）: `fcitx5-sekka/README.md:64-76`・`README.en.md:72-84` のビルド手順は、`cd libsekka` のあとに `cmake -S .` を続け（fcitx5-sekka の根に戻らない）、`cd build && ctest` のあとの `sudo cmake --install build` が `build/build` を指す（DOCS-AUDIT: stale）。(3) DOCS-AUDIT 行3・4（fix-doc、「R1-R7: 全部 recommended」— R2(a): build 時に辞書を再生成して実測し数値を更新）: `libsekka/README.md:37`・`README.en.md:40` の「175,789 キー / 約 21.7 MB」の 21.7 MB は Phase 3 の 21,741,302 バイトで、SymSpell 索引を足す前の値（DOCS-AUDIT: unverifiable）。研究で再生成した値は 175,789 キー・36,597,042 バイト（約 36.6 MB）で、出力は決定的（sha256 `52d2e4397d9c982495a0123bdd729a579aa7cf4151f3587d25b5464815137584`）。(4) SC6「両サブツリー該当分」: libsekka README の「ビルド」「辞書の生成」節（`./target/release/sekka-dict-tool`）も開始ディレクトリを書いていない。

## Approach

- 救済の行は、既存の表（`| 打鍵 | 結果 |`／`| Keystrokes | Result |`）に `| \`KAnji\` + Ctrl-J | 漢字（…） |` の形で足す。括弧書きの説明（Shift を押しすぎたときの救済で `Kanji` と同じになる、など）は任意。救済の規則の言い方は INTENT SC1（語幹から完成したかなが1文字もできないときの2つ目の大文字は小文字として扱う）に合わせ、先頭が小文字の `kAnji` は変わらないこと（E4）を書いてもよい。設定項目は無い（N2）。
- Ctrl-R と Alt の説明は「操作」節（英語版は「Usage」節）の中に段落で足す。上の Context の事実（`.planning/PROJECT.md:35,249-250`、`e2e/test_word_registration.py`、`e2e/test_alt_passthrough.py`、`libsekka/src/capi.rs:120-190`、`fcitx5-sekka/src/sekka.cpp:98-120,160-180`）から書き、ここに無い挙動を作らない。既存の段落の文体（日本語は「である」調で短い文、英語版は既存の英文に揃える）に合わせる。
- ビルド手順は、各コードブロックの前の文で開始ディレクトリを明示する（日本語は「…の根で」、英語は「from the root of …」という語を含める）。ブロックの中で cwd が一貫するようにする（`cd libsekka` を単独の行で残さない。`cd build && ctest` を単独の行で残さない。CMake 3.13 以降を依存に掲げているので `ctest --test-dir`〈3.20 以降〉に頼らず、サブシェル `(cd build && ctest)` などで書く）。これは公開ミラー（各サブツリーがリポジトリの根になる）の利用者が読む文書なので、モノレポの構成を前提にしない。
- 辞書規模は SYNTHESIS「辞書規模の再生成元と記録」に従う。原本は `/nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`（sha256 が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256`＝`c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40` と一致）。`cargo build --release --offline --bin sekka-dict-tool` のあと `sekka-dict-tool convert {原本} --output {scratch}` で再生成し、`headwords:` と `dictionary file size:` の行から値を取る。単位は README の既存の書き方に合わせて10進の MB（「約 36.6 MB」／「about 36.6 MB」）。キー数の書き方は既存の「175,789 キー」／「175,789 keys」のまま。
- Log に、原本のパスとその `sha256sum`、`headwords:` の行、`dictionary file size:` の行、出力の sha256 を残す。値が研究の値（175,789・36,597,042）と違ったら、README を書き換える前に NEEDS-ORCHESTRATOR で止める（Verify はこの値で固定している）。
- 公開ミラーへの push、バージョン番号の更新はしない（Scope: out）。英語版は英語、日本語版は日本語。README の他の節は変えない。
- この task は E2E を走らせず、fcitx5 も起動しない。

## Interface contract

- None

## Intent coverage

- SC5
- SC6

## Acceptance criteria

1. SC5: `fcitx5-sekka/README.md` の「## 操作」節に `KAnji` + Ctrl-J → 漢字 の表の行、Ctrl-R による単語登録の説明（「単語登録」の語を含む）、Alt を押したままの印字キーの扱い（Alt 素通し）の説明がある。`fcitx5-sekka/README.en.md` の「## Usage」節に、同じ3点が英語である（`KAnji` + Ctrl-J → 漢字 の行、Ctrl-R、Alt）。どちらも README を開いて読める（表の Markdown が崩れていない）。
2. DOCS-AUDIT 行1・2: `fcitx5-sekka/README.md`・`README.en.md` の「ビルド」／「Building」節で、各コードブロックの開始ディレクトリが文で明示され（「の根で」／「root of」）、`cd libsekka` と `cd build && ctest` が単独の行として残っていない。書かれた順に打てば cwd が一貫する。
3. SC6（README 分）・DOCS-AUDIT 行3・4: `libsekka/README.md` の「構成」節が「175,789 キー / 約 36.6 MB」、`libsekka/README.en.md` の「Structure」節が「175,789 keys / about 36.6 MB」になり、「21.7 MB」はどちらにも残っていない。値はこの task で再生成して測ったもので、Log に原本のパス・sha256、`headwords:` と `dictionary file size:` の行、出力の sha256 がある。AC2 のとおり fcitx5-sekka の README のビルド手順も直っている。
4. `libsekka/README.md`・`README.en.md` の「ビルド」「辞書の生成」（英語版 Building・Generating a dictionary）節が、libsekka のリポジトリ（チェックアウト）の根から打つことを明示している（「の根で」／「root of」）。
5. README の他の節、バージョン番号、ライセンスの記述に差分が無い。

## Verify

```bash
echo 'c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40  /nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L' | sha256sum -c && (cd libsekka && cargo build --release --offline --bin sekka-dict-tool && ./target/release/sekka-dict-tool convert /nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L --output /tmp/sekka-dict-T002.db > /tmp/sekka-dict-T002.log) && grep -Eq '^headwords: +175789$' /tmp/sekka-dict-T002.log && grep -qx 'dictionary file size: 36597042 bytes' /tmp/sekka-dict-T002.log && grep -qF '175,789 キー / 約 36.6 MB' libsekka/README.md && grep -qF '175,789 keys / about 36.6 MB' libsekka/README.en.md && ! grep -qF '21.7 MB' libsekka/README.md && ! grep -qF '21.7 MB' libsekka/README.en.md && grep -qF 'の根で' libsekka/README.md && grep -qF 'root of' libsekka/README.en.md && sed -n '/^## 操作/,/^## 依存/p' fcitx5-sekka/README.md | grep -qF '`KAnji` + Ctrl-J | 漢字' && sed -n '/^## 操作/,/^## 依存/p' fcitx5-sekka/README.md | grep -qF 'Ctrl-R' && sed -n '/^## 操作/,/^## 依存/p' fcitx5-sekka/README.md | grep -qF '単語登録' && sed -n '/^## 操作/,/^## 依存/p' fcitx5-sekka/README.md | grep -qF 'Alt' && sed -n '/^## Usage/,/^## Dependencies/p' fcitx5-sekka/README.en.md | grep -qF '`KAnji` + Ctrl-J | 漢字' && sed -n '/^## Usage/,/^## Dependencies/p' fcitx5-sekka/README.en.md | grep -qF 'Ctrl-R' && sed -n '/^## Usage/,/^## Dependencies/p' fcitx5-sekka/README.en.md | grep -qF 'Alt' && ! grep -qx 'cd build && ctest' fcitx5-sekka/README.md && ! grep -qx 'cd build && ctest' fcitx5-sekka/README.en.md && ! grep -qx 'cd libsekka' fcitx5-sekka/README.md && ! grep -qx 'cd libsekka' fcitx5-sekka/README.en.md && sed -n '/^## ビルド/,/^## マスター辞書/p' fcitx5-sekka/README.md | grep -qF 'の根で' && sed -n '/^## Building/,/^## The master dictionary/p' fcitx5-sekka/README.en.md | grep -qF 'root of'
```

Heavy: no

## Log

- 2026-11-25 — created by planner
- 2026-11-25 — build_T002: 辞書を再生成して実測。原本 `/nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`、sha256 `c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40`。`headwords:            175789`、`dictionary file size: 36597042 bytes`、出力 sha256 `52d2e4397d9c982495a0123bdd729a579aa7cf4151f3587d25b5464815137584`（研究の値と一致）。libsekka README（日英）の辞書規模を「175,789 キー / 約 36.6 MB」「175,789 keys / about 36.6 MB」に直し、「ビルド」「辞書の生成」節に libsekka のリポジトリの根から打つ旨を足した。fcitx5-sekka README（日英）の「操作」／「Usage」節に `KAnji` + Ctrl-J → 漢字 の行と救済規則の段落、Ctrl-R の単語登録の段落、Alt 素通しの段落を足し、「ビルド」／「Building」節で各ブロックの開始ディレクトリを明示、`cd libsekka` を削除、`cd build && ctest` を `(cd build && ctest)` にした。
- 2026-11-25 — build_T002: Verify 実行 exit 0（pass）。
- 2026-11-24 — orchestrator Verify (isolate gsd-path-task/T002): pass, exit 0; output tail:
  ```
  /nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L: OK
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
