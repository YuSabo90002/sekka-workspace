---
id: T001
title: ibus-sekka のエンジンに、設定ファイル（8項目の JSON）の読み込みと FocusIn での読み直し・選択キーと候補の並びの引数化・SandS の Space の単打の ForwardKeyEvent での送り返しを足す
wave: 1
deps: []
status: done
agent: build_T001
base: 057fb12cd20b2f5fa6bd5e27059527965ae05612
worktree: null
task_branch: null
files:
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
  - ibus-sekka/src/config.rs
  - ibus-sekka/src/sekka_ffi.rs
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/ibus_text.rs
  - ibus-sekka/src/factory.rs
  - ibus-sekka/src/main.rs
  - ibus-sekka/src/bus.rs
  - ibus-sekka/src/dict_path.rs
---

# T001 — ibus-sekka のエンジンに、設定ファイル（8項目の JSON）の読み込みと FocusIn での読み直し・選択キーと候補の並びの引数化・SandS の Space の単打の ForwardKeyEvent での送り返しを足す

## Context

M030 までのエンジンは、ヒント `;` と選択キー `asdfjkl` を固定で当て、SandS・sticky key は off、変換キーは libsekka の既定の Ctrl+j のままで、設定の読み込み・`ForwardKeyEvent` のコードが無い（INTENT Current state、evidence-codebase.md）。SYNTHESIS の決定: (a)「設定ファイルの形式と置き場所」— `$XDG_CONFIG_HOME/ibus-sekka/config.json`（未設定・空・相対なら `$HOME/.config`）、Windows 版の `config.json` と同じ JSON の形と項目名・既定値、読み方は `windows-sekka/config/src/lib.rs` の `load`・`read_item`・`parse_key`・選択キーの検査を ibus-sekka の中に写す（`sekka-config` crate には依存しない）、キー・sticky・ヒント・選択キーの可否は捨てる用の libsekka の文脈で試す、`serde_json` を直の依存に足し `Cargo.lock` を同じ task で更新、ibus-sekka は設定ファイルを書かない。(b)「設定の読み直しの仕組み」— プロセスで1つの共有の入れ物（前回読んだバイト列・解析済みの設定・世代・誤り）、`main` は辞書を開く前に1回読み辞書の場所2つはこの1回の値だけ、`CreateEngine` と各エンジンの `FocusIn` でファイルを丸ごと読みバイト列が違うときだけ解析して世代を上げる（mtime は使わない）、各エンジンは当てた世代を持ち違えば FocusIn の中で context に当て直す、ProcessKeyEvent では読み直さない（E7）。(c)「選択キーと候補の並びの持ち方」— `PAGE_SIZE`・`SELECTION_KEYS`・`HINT_KEYSYM` の定数と縦の固定をやめ、page_size＝当てた選択キーの文字数・orientation＝Vertical なら 1・Horizontal なら 0 を引数で渡す。既定値は今の定数と同じなので M030 の E2E は変わらない。(d)「SandS の送り返しの細部」— 離しの ProcessKeyEvent で libsekka が食べて転送の要求を返したとき、CommitText とビューを送った後に `ForwardKeyEvent(0x20, k, IBUS_FORWARD_MASK)` と `ForwardKeyEvent(0x20, k, IBUS_FORWARD_MASK | IBUS_RELEASE_MASK)` を送り、元の離しには TRUE で答える（k は受け取った離しの keycode、0 にしない）。押しで来る転送は今の FALSE のまま。Settled: `sekka_context_set_release_forward_as_text` は 0（off）のまま、空の設定ファイル（0 バイトか空白だけ）は「無い」と同じ（Windows 版と違う、INTENT E5）、知らない項目の名前は無視、C ABI は libsekka v0.19.0 にそろい libsekka は変えない。手本: Windows 版の `windows-sekka/config/src/lib.rs` と `windows-sekka/server/src/session.rs`（`apply`、80〜116 行付近）、fcitx5 版の `fcitx5-sekka/src/sekka.cpp`（SandS の送り返し 160〜169 行、`reloadConfig`）と `fcitx5-sekka/src/sekkaconfig.h`（8項目）。

## Approach

- C ABI の安全な包み（`ibus-sekka/src/sekka_ffi.rs`）: `sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_set_trigger_keys`・`sekka_key_from_string` を `Context` のメソッドか関数として包む（既存の `set_hint_key`・`set_selection_keys` も使う）。引数と戻り値の意味は `libsekka/src/capi.rs` の doc（2202・2229・2256・1653・2661 行付近）を読む。`unsafe` はこのファイルの libsekka の呼び出しだけで、各ブロックの直前に `// SAFETY:`（憲章 I）。既存の包みの形は変えない。
- 設定（新しい `ibus-sekka/src/config.rs`）: Interface contract の「設定ファイル」の規則で読む純粋な関数（パスの解決は環境を注入する形、`bus.rs` の XDG_CONFIG_HOME の規則を使うか共有の関数に括り出す）と、Interface contract の「設定の共有の入れ物」を置く。受け付けの規則は `windows-sekka/config/src/lib.rs` の `load` の doc と検査を写し、Windows との違いは空のファイルの扱いだけ。キー・sticky・ヒント・選択キーの可否は捨てる用の `Context::new()` に当てて戻り値で決める（判断は libsekka、INTENT N2）。単体テストで、8項目の既定値、ファイルが無い・空・空白だけ（既定値・問題なし）、JSON でない（Unreadable）、型の誤り・libsekka が受け付けないキー・選択キー（その項目だけ既定値、Rejected に名前）、知らない項目の無視、BOM の除去、`refresh` がバイト列の変化でだけ世代を上げることを縛る。
- 当て方（`ibus-sekka/src/engine.rs`・`factory.rs`）: 今の `configure` を設定を受ける形にし、`set_trigger_keys`・`set_sands`・`set_sticky_key`（空なら sticky なし）・`set_hint_key_with_modifiers`・`set_selection_keys_v2` を当てる。`CreateEngine` で `refresh` してから当て、エンジンは当てた世代を持つ。`FocusIn`（今は何もしない）で `refresh` し、世代が違えば自分の context に当て直し、page_size と orientation の値を自分の表示の設定に写す。`ProcessKeyEvent` では読み直さない（E7、SYNTHESIS Pitfalls「打っている途中に設定が変わる」）。FocusIn の中で何も await しない。
- 表示の引数化（`engine.rs`・`ibus_text.rs`）: `PAGE_SIZE`・`SELECTION_KEYS`・`HINT_KEYSYM` の定数を除き、`current_view`・`Lookup::from_page` に page_size と orientation を引数で渡す。`ibus_text.rs` に横（0）の定数を足す。`PAGE_SIZE == 7` の単体テストは「既定の設定の page_size が 7、縦」に書き換え、横・5文字の選択キーで page_size と orientation が変わる単体テストを足す（SYNTHESIS Pitfalls「`PAGE_SIZE` の定数の単体テストが壊れる」）。
- 辞書の場所（`main.rs`・必要なら `dict_path.rs`）: `main` は辞書を開く前に設定を1回読み、`DictionaryPath`・`UserDictionaryPath` が空でなければそのパスを使い、空なら今の探し方（`dict_path::find_master_dict`・`user_dict_path`）のまま。以後の読み直しで辞書は開き直さない（E7）。設定の共有の入れ物を factory に渡す。
- SandS の送り返し（`engine.rs`）: Interface contract の「SandS の送り返し」のとおり。`#[zbus(signal)] forward_key_event(keyval: u32, keycode: u32, state: u32)` を足す。送るかどうかは libsekka の返り値（離しで `handle_key` が真、かつ `take_forward_key` が真）だけで決め、keyval 0x20 は libsekka の定義（「Space の押しと離し」、`libsekka/src/capi.rs:2712-2715`）を写す定数とする（INTENT N2）。純粋な `process_key` の結果に「Space を送り返す」を表す値を足し、単体テストで（SandS を on にした context で Space の押し・離し → 送り返しあり・離しは handled、Space を押したまま `k` → 大文字・離しで送り返しなし、SandS off では今のまま）縛る。押しで来る転送は今の `handled = false` のまま（SYNTHESIS Settled）。入ってくるキーの FORWARD・HANDLED のビットで絞る処理は足さない（決定「FORWARD・HANDLED の付いたキーを素通しにする判断の置き場所」）。
- 依存: `ibus-sekka/Cargo.toml` に `serde_json`（必要なら `serde`）を足し、`ibus-sekka/Cargo.lock` を同じ task で更新する（すでに lock の木にある版を使う。`--locked` で通ること、SYNTHESIS Pitfalls）。新しい crate を lock に増やさない。
- ログ（INTENT N1、judgment: 「ibus-sekka のログ（`eprintln!` など）に入力の中身が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む」）: 設定の誤りのログは項目の名前と種類だけで、打鍵・プリエディット・確定の文を出さない。
- 判断を持たない（INTENT N2、judgment: 「判断は libsekka（CHARTER の veto、憲章の責務分離）。ibus-sekka は libsekka の C ABI を呼んで結果を写すだけ」）: SandS・sticky のキーの判断、キーの文字列の読み方、選択キーの可否はすべて libsekka。
- 設定の場所（INTENT N3、judgment: 「IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない」）: `~/.config/ibus`・`~/.config/fcitx5`・dconf を読まない・書かない。ibus-sekka は設定ファイルを書かない。
- コードコメントは英語。パニックは今の `with_ctx` の `catch_unwind` の中に収め、`ProcessKeyEvent` でパニックを捕捉したら FALSE で答える（憲章 I）。既存の単体テストと e2e-ibus の全件（M029・M030）は既定の設定（ファイルなし）で緑のまま。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 設定ファイル（T001 が定める。T002・T005・T006・T007 が使う） -->

- 置き場所: `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`XDG_CONFIG_HOME` が未設定・空・相対なら `$HOME/.config/ibus-sekka/config.json`）。ibus-sekka は読むだけで書かない。
- 形: UTF-8 の JSON のオブジェクト（先頭の BOM は捨てる）。項目と型と既定値: `"DictionaryPath"`: 文字列（`""`＝今の探し方）、`"UserDictionaryPath"`: 文字列（`""`＝今の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）、`"TriggerKey"`: 文字列の配列（`["Control+j"]`）、`"SandS"`: 真偽（`false`）、`"StickyShiftKey"`: 文字列（`""`＝なし）、`"HintKey"`: 文字列（`"semicolon"`）、`"SelectionKeys"`: 文字列（`"asdfjkl"`）、`"CandidateLayout"`: `"Vertical"` か `"Horizontal"`（`"Vertical"`）。`DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは「見つからない」と同じ扱い（マスター辞書なら `DictOpen::NoPath` の知らせ）。キーの文字列は fcitx5 の書き方（`Control+j`・`semicolon`・`Control+space`）で、libsekka の `sekka_key_from_string` が読む。無い項目は既定値、知らない項目の名前は無視する。
- ファイルが無い（NotFound）・0 バイト・空白だけ: 8項目すべて既定値、問題なし。JSON として読めない・オブジェクトでない・NotFound 以外の読み込みの失敗: 8項目すべて既定値、問題は Unreadable。項目の型の誤り・libsekka が受け付けない値: その項目だけ既定値、問題は Rejected にその項目の名前（上の項目の順）。受け付けの規則はほかは `windows-sekka/config/src/lib.rs` の `load` と同じ。
- 効く時期: キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）は、`CreateEngine` と各エンジンの `FocusIn` でファイルのバイト列が前回と違うときに読み直して当てる。`ProcessKeyEvent` の間は変わらない。辞書の場所2つはプロセスの起動のときの1回だけ（エンジンの再起動まで前の辞書のまま）。

<!-- 設定の共有の入れ物（T001 が定める。T003 が使う） -->

- `ibus-sekka/src/config.rs` の `pub struct SharedConfig`（`Clone`、中は `Arc<Mutex<…>>`）: `pub fn load(path: Option<PathBuf>) -> SharedConfig`（1回読む）、`pub fn refresh(&self)`（丸ごと読み、バイト列が前回と違えば解析して世代を上げる）、`pub fn snapshot(&self) -> ConfigSnapshot`。
- `pub struct ConfigSnapshot { pub generation: u64, pub settings: Settings, pub problem: ConfigProblem }`、`#[derive(Clone, Debug, PartialEq, Eq)] pub enum ConfigProblem { None, Unreadable, Rejected(Vec<&'static str>) }`（`Rejected` の名前は Interface contract「設定ファイル」の項目の順）。`Settings` は8項目を持つ（フィールドの名前と型はコーダーが決める）。
- `main` が `SharedConfig` を1つ作り、`SekkaFactory::new` に渡し、factory が各エンジンへ clone して渡す。エンジンの `FocusIn` は `refresh` の後に `snapshot` を取り、世代が当てた世代と違えば当て直す（T003 はこの `refresh` の後に設定の誤りの知らせの更新を足す）。

<!-- SandS の送り返し（T001 が定める。T002・T005 が使う） -->

- 離しの `ProcessKeyEvent(keyval, keycode, state | 1<<30)` で、libsekka がキーを食べて転送を求めたとき（`sekka_context_handle_key` が真、かつ `sekka_context_take_forward_key` が真）: `CommitText`（0 個以上）→ `UpdatePreeditText` → `UpdateLookupTable` → `UpdateAuxiliaryText` の後に、Engine のシグナル `ForwardKeyEvent(u keyval=0x20, u keycode=<その離しの keycode>, u state=1<<25)` と `ForwardKeyEvent(0x20, <同じ keycode>, (1<<25)|(1<<30))` をこの順に1回ずつ送り、その離しの返答は TRUE。押しで転送を求められたときは今のまま FALSE（ForwardKeyEvent は送らない）。

<!-- 候補表の値の変更（T001 が定める。T006 が使う） -->

- `UpdateLookupTable` の page_size は当てた `SelectionKeys` の文字数（既定 7）、orientation は `CandidateLayout` が `Vertical` なら 1、`Horizontal` なら 0。ほかの値と送り方は M030 のまま（ラベルは `sekka_context_get_page_label` の文そのまま）。

## Intent coverage

- SC2

## Acceptance criteria

1. SC2: `ibus-sekka` の単体テストが、設定ファイルの8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）の名前と既定値が Interface contract のとおりで、ファイルが無い・0 バイト・空白だけで既定値・問題なし、JSON でないと Unreadable、型の誤りや libsekka が受け付けないキー・選択キーでその項目だけ既定値になり Rejected に名前が入る、知らない項目は無視、BOM を捨てる、`refresh` がバイト列の変化でだけ世代を上げる、ことを確かめて緑。
2. SC2: エンジンが `CreateEngine` と `FocusIn` で設定を読み直して変換キー・SandS・sticky・ヒント・選択キー・候補の並びを当て、`ProcessKeyEvent` では読み直さない。辞書の場所2つは `main` の1回だけ。単体テストで、設定を当てた context で変えた変換キーで変換できる・古い Ctrl+j で変換しない、既定の設定の page_size 7 と縦、`SelectionKeys` 5文字と `Horizontal` で page_size 5 と横（0）、を確かめる。
3. SandS: 単体テストで、SandS を on にした context で Space の押し（食べる）と離し（Space を送り返す値と handled が真）、Space を押したままの `k` が大文字になり離しで送り返しが無いこと、SandS off では今のまま（Space の押しは素通し）を確かめる。エンジンは送り返すとき Interface contract のとおり `ForwardKeyEvent` を2つ送り、離しに TRUE で答える。押しの転送は FALSE のまま。
4. 追加した `unsafe` は `ibus-sekka/src/sekka_ffi.rs` の libsekka の呼び出しだけで、各ブロックの直前に `// SAFETY:` がある。ログに打鍵・プリエディット・確定の文が入らない（N1）。`ibus-sekka/Cargo.toml` に `serde_json` があり、`Cargo.lock` が更新され `--locked` で通る。`~/.config/ibus`・`~/.config/fcitx5` を読み書きするコードが無い（N3）。
5. `ibus-sekka` の `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked`・`cargo build --release --locked` が緑で、`(cd e2e-ibus && python3 -m pytest -n auto)` の既存の全件（M029・M030）が設定ファイルなしで緑のまま。`libsekka/src` と `e2e/` に変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
(cd libsekka && cargo build --release --bin sekka-dict-tool)
grep -q "serde_json" ibus-sekka/Cargo.toml
grep -q "fn forward_key_event" ibus-sekka/src/engine.rs
grep -q "sekka_context_set_sands" ibus-sekka/src/sekka_ffi.rs
grep -q "sekka_context_set_trigger_keys" ibus-sekka/src/sekka_ffi.rs
grep -q "sekka_key_from_string" ibus-sekka/src/sekka_ffi.rs
grep -q "pub enum ConfigProblem" ibus-sekka/src/config.rs
grep -q "pub struct SharedConfig" ibus-sekka/src/config.rs
if grep -q "pub const PAGE_SIZE" ibus-sekka/src/engine.rs; then exit 1; fi
git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- libsekka/src e2e
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T001（実装）: `ibus-sekka/src/config.rs` を新設（`config_path`（XDG_CONFIG_HOME が未設定・空・相対なら `$HOME/.config`）、8項目の `Settings`・`CandidateLayout`、`parse`（BOM 除去、空・空白だけは既定値で問題なし、JSON のオブジェクトでなければ Unreadable、型の誤り・libsekka が受け付けない値はその項目だけ既定値で Rejected に名前、知らない項目は無視）、`SharedConfig`（`load`・`refresh`・`snapshot`、バイト列（無い・読めないを含む）が変わったときだけ世代を上げる）、`ConfigSnapshot`・`ConfigProblem`）。可否は捨てる用の `Context` で libsekka が決める。`sekka_ffi.rs` に `key_from_string`・`Context::set_trigger_keys`・`set_sands`・`set_sticky_key` を足した（unsafe はこの3つ＋1つの libsekka 呼び出しだけで、各ブロックに `// SAFETY:`）。`engine.rs`: `PAGE_SIZE`・`SELECTION_KEYS`・`HINT_KEYSYM` を除き `TableLayout`（page_size＝選択キーの文字数、orientation 縦 1・横 0）を `current_view`・`Lookup::from_page`・`process_key`・`focus_out`・`reset` に引数で渡す。`configure(ctx, &Settings) -> TableLayout` が5つの設定を当てる（拒否のログは項目名だけ）。`FocusIn` で `refresh`→`snapshot`→世代が違えば当て直す（何も await しない）、`ProcessKeyEvent` では読まない。`KeyOutcome.forward_space` を足し、離しで食べて転送の要求があったときは handled=TRUE とし、ビューの後に `ForwardKeyEvent(0x20, 受けた keycode, 1<<25)`・`(0x20, 同, (1<<25)|(1<<30))` を送る。押しの転送は今のまま FALSE。`factory.rs`: `SharedConfig` を受け、`CreateEngine` で `refresh` して当て、世代と layout をエンジンへ。`main.rs`: 辞書を開く前に1回読み、`DictionaryPath` が空でなければそのパス（ファイルが無ければ NoPath）、`UserDictionaryPath` が空でなければそのパス、設定の問題は項目名だけをログに出す。`ibus_text.rs` に `IBUS_ORIENTATION_HORIZONTAL`。`Cargo.toml` に `serde_json = "1"`、`Cargo.lock` は ibus-sekka の依存に `serde_json` の1行だけ（既存の 1.0.157、新しい crate なし）。`bus.rs`・`dict_path.rs` は変更なし。
- 2026-12-20 — build_T001（解釈の注記）: Interface contract の「`DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは『見つからない』と同じ扱い」は、マスター辞書は NoPath とし、ユーザー辞書は既定の場所と同じく（「見つからない」＝まだ無いので作る、fcitx5 版の `UserDictionaryPath` と同じ）その場所に作る、と読んだ。
- 2026-12-20 — build_T001（Verify）: `dispatch_driver.py verify --task-id T001` は pass（exit 0。cargo fmt --check・clippy -D warnings・cargo test 69 件・release build・sekka-dict-tool・grep 群・libsekka/src と e2e の差分なし・e2e-ibus 221 passed）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
     Compiling core_detect v1.0.0
     Compiling log v0.4.29
     Compiling multiversion_no_op v1.0.0
     Compiling simdutf8 v0.1.5
     Compiling fxhash v0.2.1
     Compiling itoa v1.0.17
     Compiling strsim v0.11.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 4.21s
  ```
