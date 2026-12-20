---
id: T003
title: ibus-sekka を新設し、zbus で IBus の DBus を直接話すエンジン ibus-engine-sekka と component の雛形を作り、dev shell に ibus と pytest-xdist を足す
wave: 1
deps: [T001, T002]
status: done
agent: build_T003
base: dbbbdf6e42035499a75c40b029ae2d28c697547e
worktree: null
task_branch: null
files:
  - flake.nix
  - ibus-sekka/Cargo.toml
  - ibus-sekka/Cargo.lock
  - ibus-sekka/LICENSE
  - ibus-sekka/rustfmt.toml
  - ibus-sekka/src/main.rs
  - ibus-sekka/src/bus.rs
  - ibus-sekka/src/factory.rs
  - ibus-sekka/src/engine.rs
  - ibus-sekka/src/ibus_text.rs
  - ibus-sekka/src/sekka_ffi.rs
  - ibus-sekka/src/dict_path.rs
  - ibus-sekka/data/sekka.xml.in
---

# T003 — ibus-sekka を新設し、zbus で IBus の DBus を直接話すエンジン ibus-engine-sekka と component の雛形を作り、dev shell に ibus と pytest-xdist を足す

## Context

IBus 版は Rust で書き、zbus 5 で IBus の私設バスに DBus を直接話す（前例 librush・goibus の形。libibus・C の殻・GObject のサブクラスは使わない。既製の crate（librush・ibus-engine）には依存せず設計の参照に留める。SYNTHESIS 決定「IBus へのつなぎ方と実装の言語」、confidence medium）。実行ファイルは `--ibus` で起動されると IBus のバスにつなぎ、component の名前を取り、`/org/freedesktop/IBus/Factory` に `CreateEngine` を出し、作ったエンジンのオブジェクトに `org.freedesktop.IBus.Engine` のメソッドとシグナル（`CommitText`・`UpdatePreeditText`）を実装する。libsekka は windows-sekka と同じく公開タグへの git 依存を `[patch]` で手元に差し替えて rlib でリンクし、C ABI `sekka::capi::sekka_*` だけを呼ぶ（決定「libsekka の結び方と呼ぶ面」）。キーは T002 の `sekka_keysym_from_ibus_key` で直してから `sekka_context_handle_key` に渡し、プリエディットのカーソルはバイトから文字に直す（決定「プリエディットのカーソルの位置（E2）と表示の形」）。確定と素通し・フォーカスの喪失と reset の返し方は決定「確定と素通しの返し方（E1・SC5）」「フォーカスの喪失と reset（E6）」に従う。この task は wave 1 の歩く骨組みのエンジンで、T004 の E2E が実の ibus-daemon で確かめる。dev shell に `ibus`（nixpkgs 1.5.33）と `pytest-xdist` を足すのもこの task（T004 の E2E の前提）。

## Approach

- 置き場所と形: `ibus-sekka/` は単独の Cargo パッケージ（workspace にしない）。edition 2021、`license = "GPL-3.0-or-later"`、各ソースの先頭に SPDX `GPL-3.0-or-later`、`LICENSE` は GPL-3.0 の全文（`fcitx5-sekka/LICENSE` と同じもの）、`rustfmt.toml` は `libsekka/rustfmt.toml` に合わせる。コメントと doc コメントは英語、すべての公開の型と関数に doc コメント（憲章原則 I）。`Cargo.lock` をコミットし、`--locked` で通す。
- 依存: `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.0" }`（`windows-sekka/server/Cargo.toml` と同じ書き方。新しい関数は公開 v0.19.0 に無いが、モノレポではルートの `.cargo/config.toml` の `[patch]` で手元の `libsekka/` になる。公開ミラーでの単独ビルドは libsekka の版上げと公開の後で M032 が扱う）。zbus 5（非同期の実行器は coder が選ぶ。librush は tokio）。依存は最小にする。
- バスの番地探し（`bus.rs`）: Interface contract の順。`DISPLAY`・`WAYLAND_DISPLAY` が無いときは `unix-0` に落とす（librush の写しは `DISPLAY` が無いと失敗する。evidence-stack.md）。machine-id は `/etc/machine-id`、無ければ `/var/lib/dbus/machine-id`（コンテナに無いことがある。E2E は `IBUS_ADDRESS_FILE` で固定するので読まずに済む）。環境を読む部分は引数で渡せる純関数にして単体テストで縛る。
- バスとの接続が切れたら必ずプロセスを終える（ibus-daemon を止めるとエンジンも消える前提。evidence-pitfalls.md）。終える前に辞書を閉じる（`sekka_dictionary_save` → `sekka_free_dictionary` など、fcitx5-sekka の後始末と同じ順）。
- Factory（`factory.rs`）: `CreateEngine(name)` は `sekka` のときだけエンジンのオブジェクト（例 `/org/freedesktop/IBus/Engine/1`、呼ばれるたびに新しい番号）を作ってそのパスを返し、それ以外は DBus のエラーで答える。エンジンのオブジェクトの `org.freedesktop.IBus.Service.Destroy` で後始末する。
- Engine（`engine.rs`）: `ProcessKeyEvent(keyval, keycode, state) -> b` は `sekka_keysym_from_ibus_key` が 0 なら FALSE。1 なら `sekka_context_handle_key(ctx, keysym, modifiers, is_release)` を呼び、(1) 0（消費しない）なら FALSE を返してアプリへ渡す（離しを含む）、(2) 消費して `sekka_context_take_forward_key` が転送を求めないなら、確定（`sekka_context_poll_output` が空でなければ）を `CommitText` で、プリエディットを `UpdatePreeditText` で出してから TRUE、(3) 消費して転送を求めるなら、`CommitText` と `UpdatePreeditText` を出してから FALSE を返す（キーそのものはアプリが受ける。Windows 版の「確定を書いた後に pfEaten=FALSE」と同じ形）。シグナルは返答より先に出す（evidence-pitfalls.md § 確定とプリエディットのシグナルは `ProcessKeyEvent` の返答より先に届く）。M029 では `ForwardKeyEvent` を使わない（離しの転送は M031）。
- プリエディット: `sekka_context_get_preedit` と `sekka_context_get_preedit_cursor_pos` を読み、`UpdatePreeditText(text: v, cursor_pos: u, visible: b, mode: u)` を CLEAR のモード（`IBUS_ENGINE_PREEDIT_CLEAR` = 0）で出す。プリエディットが空なら空の IBusText と visible FALSE。カーソルは「プリエディットの先頭からそのバイトまでの文字（コードポイント）の数」に直す純関数で、範囲外・文字の途中のバイトは末尾に丸める（`漢字` でバイト 6 → 2、`かんj` でバイト 7 → 3、`kanj` でバイト 4 → 4）。E2（INTENT Edge coverage）を単体テストで縛る（E2E は T006）。
- IBusText（`ibus_text.rs`）: `(sa{sv}sv)` = (`"IBusText"`, 空の `a{sv}`, 本文, `v` に IBusAttrList `(sa{sv}av)` = (`"IBusAttrList"`, 空の `a{sv}`, 空の `av`))。属性（下線など）は M029 では付けない。DBus の型の文字列を単体テストで縛る（版の変化の見張り）。
- FocusOut・Reset・Disable（E6）: `FocusOut` は何も確定せず `sekka_context_reset` で状態を捨て、空のプリエディットを出す（fcitx5-sekka の `reset(false)`）。`Reset` は `sekka_context_finalize_for_reset` → `CommitText`（確定があれば）→ `sekka_context_reset` → 空のプリエディット の順（`reset(true)`）。`Disable` は daemon が先に `FocusOut` を呼ぶので `FocusOut` と同じ扱い。`FocusIn`・`Enable`・`SetCapabilities`・`SetCursorLocation`・`SetSurroundingText`・`SetContentType`・`PageUp`・`PageDown`・`CursorUp`・`CursorDown`・`CandidateClicked`・`PropertyActivate`・`PropertyShow`・`PropertyHide`・`ProcessHandWritingEvent`・`CancelHandWriting` は受けて何もしない（未実装のメソッドの呼び出しでエンジンが落ちないこと。版の差は T004 の E2E を 1.5.33 と CI の 1.5.35 で回して拾う）。`FocusId` のプロパティと `FocusInId`・`FocusOutId` は出さない（daemon に従来の `FocusIn`・`FocusOut` を使わせる）。
- libsekka のハンドル（`sekka_ffi.rs`）: SekkaContext はエンジンのオブジェクトごとに1つ（`sekka_context_new`）。辞書はプロセスで1度だけ開き（ユーザー辞書の sled のロックは1プロセス1回）、すべてのコンテキストに `sekka_context_set_dictionaries` で共有する（fcitx5-sekka の `sekka.cpp` と同じ並び）。zbus のインタフェースが Send・Sync を要するので、生ポインタは `windows-sekka/server/src/owner.rs` の `unsafe impl Send for DictHandle` と同じ型の包みに入れ、SekkaContext は同時に1か所からしか触らない（Mutex の中）。`unsafe` はこの包みと `sekka_*` の呼び出しだけで、各ブロックの直前に安全である条件の `// SAFETY:` を付ける（改訂した憲章 6.5.0 の原則 I、T001）。DBus のメソッドの処理はパニックを捕捉し、`ProcessKeyEvent` は FALSE で答えてエンジンを落とさない。
- 既定の設定: `sekka_context_new` の既定の変換キーは Ctrl+j で、fcitx5-sekka の既定（`fcitx5-sekka/src/sekkaconfig.h` の `TriggerKey` = `Control+j`）と同じなので、M029 では設定の関数を呼ばない（設定は M031、ヒント・選択キーは M030）。
- 辞書の置き場所（`dict_path.rs`）: Interface contract のとおり。ユーザー辞書の親ディレクトリが無ければ作る。開けないときは無しで続け、打鍵の中身を含まない警告を標準エラーに出す（知らせは M031、SYNTHESIS User rulings R1）。マスター辞書を開いたときは採用したパスを1行出してよい（E2E と手確認の手がかり）。環境は引数で渡せる純関数にして単体テストで縛る。
- 判断を IBus 側に書かない（CHARTER veto）: キーの写像の規則・変換・確定の判断は libsekka（`sekka_keysym_from_ibus_key`・`sekka_context_handle_key`）に任せ、ibus-sekka は値を集めて渡し、結果を IBus の形に写すだけ。
- 判断の禁止 N2（INTENT Prohibitions、criterion SC1）: Must not「打った文字・変換した語をログやファイルに出す」。Detail「エンジンのログ（デバッグ出力を含む）に打鍵・プリエディット・確定の中身を出さない（fcitx5 版の FCITX_DEBUG と同じ方針）」。ログの呼び出しに keyval・プリエディット・確定の文字列を渡さない。
- ライセンス: ibus-tmpl（GPL-2.0）のコードは写さない。librush のコードを写すなら GPL-3.0-or-later を選び、写した箇所に帰属を残す（evidence-stack.md § ライセンス）。
- 単体テスト（Linux で `cargo test`、DBus 無し）: バスの番地探しの順、辞書の探し方の順、カーソルの換算、IBusText と IBusAttrList の DBus の型と値、キーの結果から「出すシグナルと返答」を決める部分（辞書なしの SekkaContext に C ABI で打鍵を流し、`aiu` の押しと離しで プリエディット `aiu`・返答 TRUE、`kanji` + Ctrl-J でプリエディット かんじ、続く Enter で確定 かんじ・返答 FALSE（転送）、何も打っていないときの Ctrl-A・Enter・BackSpace は返答 FALSE でシグナル無し、離しは FALSE）。DBus の部分と分けて、純粋な部分を関数にする。
- `flake.nix` の devShell: `nativeBuildInputs` に `ibus`（ibus-daemon）を足し、`python3.withPackages` に `pytest-xdist` を足す。PyGObject は足さない（E2E のクライアントは既存の jeepney）。qemu は足さない（手確認の仮想環境は T005 が Nix で用意する）。既存の道具と shellHook は変えない。`packages`・`nixosConfigurations` は足さない（T005）。

## Interface contract

- C ABI `sekka_keysym_from_ibus_key`（T002 が足し、T003 が呼ぶ。既存の関数は変えない）:
  - Rust（`libsekka/src/capi.rs`）: `#[no_mangle] pub unsafe extern "C" fn sekka_keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32, out_keysym: *mut u32, out_modifiers: *mut u32, out_is_release: *mut c_int) -> c_int`。本体は純粋な Rust 関数 `pub fn keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32) -> Option<(u32, u32, bool)>`（`libsekka/src/key_map.rs`、戻り値は (keysym, 修飾, 離し)）を `catch_unwind` で包んだもの
  - C の宣言（`fcitx5-sekka/src/sekka.h` と `libsekka/docs/c-abi.md`、cbindgen の生成ヘッダも同じ形）: `int sekka_keysym_from_ibus_key(uint32_t keyval, uint32_t keycode, uint32_t state, uint32_t *out_keysym, uint32_t *out_modifiers, int *out_is_release);`
  - 戻り値: 3つの出力に書いたら 1。出力のどれかが NULL・`keyval` が 0・パニックのときは 0 で、何も書かない
  - `out_is_release`: `state` に `1 << 30`（IBUS_RELEASE_MASK）があれば 1、無ければ 0
  - `out_modifiers`: Shift `0x1`（state の bit 0）・Ctrl `0x4`（bit 2）・Alt `0x8`（bit 3、MOD1）・Super `0x40`（bit 6 の MOD4 と bit 26 の SUPER のどちらか）の4つのビットだけ。ほかのビット（LOCK・MOD2・MOD3・MOD5・ボタン・HANDLED・FORWARD・RELEASE など）は落とす
  - `out_keysym`: `out_modifiers` に Ctrl か Super があり、keyval が英小文字（0x61〜0x7A）なら大文字（keyval − 0x20）。keyval が ISO_Left_Tab（0xFE20）なら Tab（0xFF09）。それ以外（Alt だけ・Shift だけ・修飾なしを含む）は keyval のまま
  - `keycode` は今は結果に効かない（受け取るだけ）
- エンジンの成果物（T003 が作り、T004 と T005 が使う）:
  - crate: `ibus-sekka/Cargo.toml` の package `ibus-sekka`、実行ファイル `ibus-engine-sekka`。`ibus-sekka/` で `cargo build --release --locked` すると `ibus-sekka/target/release/ibus-engine-sekka` ができる。`sekka` への依存は `{ git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.0" }` で、モノレポではルートの `.cargo/config.toml` の `[patch]` で `libsekka/` になる
  - 起動: `ibus-engine-sekka --ibus`。IBus のバスを、環境変数 `IBUS_ADDRESS` → `IBUS_ADDRESS_FILE` が指すファイルの `IBUS_ADDRESS=` の行 → `$XDG_CONFIG_HOME/ibus/bus/` の下の machine-id とホストと表示番号の名前のファイル（`XDG_CONFIG_HOME` が無ければ `$HOME/.config`、`DISPLAY`・`WAYLAND_DISPLAY` が無ければ `unix-0`）の `IBUS_ADDRESS=` の行、の順で探してつなぎ、名前 `org.freedesktop.IBus.Sekka` を取り、`/org/freedesktop/IBus/Factory` に `org.freedesktop.IBus.Factory.CreateEngine` を出す。エンジンの名前は `sekka`。バスとの接続が切れたら終わる
  - component の雛形: `ibus-sekka/data/sekka.xml.in`。根の要素が `component` で、その `name` が `org.freedesktop.IBus.Sekka`、`exec` の要素は1行で中身がちょうど `@ENGINE_EXEC@ --ibus`、`engines` の下に `engine` が1つで、その `name` が `sekka`・`language` が `ja`・`layout` が `default`・`longname` が `Sekka`。使う側は文字列 `@ENGINE_EXEC@` を実行ファイルの絶対パスに置き換え、`sekka.xml` という名前で component のディレクトリに置く
  - 辞書: ユーザー辞書は `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（`XDG_DATA_HOME` が無いか空なら `$HOME/.local/share`）。マスター辞書は相対パス（ディレクトリ `ibus-sekka` の下のファイル `master-dict.db`）を、`$XDG_DATA_HOME`、`$XDG_DATA_DIRS` の各要素（無いか空なら `/usr/local/share:/usr/share`）、ビルド時の環境変数 `IBUS_SEKKA_DATADIR`（`option_env!`、ビルドのときに与えられたときだけ）の順に探し、最初に見つかったものを開く。開けなければ無しで続ける
  - ログ: 標準エラーだけに出し、打鍵・プリエディット・確定の中身を含めない（パス・件数・失敗の種類は出してよい）

## Intent coverage

- None

## Acceptance criteria

1. `ibus-sekka/` で `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked`・`cargo build --release --locked` が通り、`ibus-sekka/target/release/ibus-engine-sekka` ができる。`cargo metadata` で `sekka` は手元の `libsekka/Cargo.toml` から来る（source が無い）。
2. 単体テストが、バスの番地探しの順（`DISPLAY`・`WAYLAND_DISPLAY` が無いときの `unix-0` を含む）、辞書の探し方の順、カーソルの換算（E2 の `漢字` バイト 6 → 2、`kanj` 4 → 4、範囲外と文字の途中の丸め）、IBusText と IBusAttrList の DBus の型 `(sa{sv}sv)`・`(sa{sv}av)` と型名、キーの結果からシグナルと返答を決める部分（Approach の打鍵）を縛り、緑。
3. `ibus-sekka/data/sekka.xml.in` が Interface contract どおりの XML として読め、`exec` が `@ENGINE_EXEC@ --ibus`、engine がちょうど1つで `sekka`・`ja`・`default`・`Sekka`。
4. エンジンが Factory の `CreateEngine("sekka")` と Engine の各メソッド（Approach の一覧）を持ち、`ProcessKeyEvent` の3通りの返し方・CLEAR のモードのプリエディット・`FocusOut` と `Reset` の扱い（E6）・`FocusId` を出さないこと・接続が切れたら終わることが、決定どおりにコードにある。`unsafe` は `sekka_*` の呼び出しと Send の包みだけで各ブロックの直前に `// SAFETY:` があり、DBus のメソッドの処理がパニックを捕捉する。ログの呼び出しに打鍵・プリエディット・確定の中身を渡していない（N2）。SPDX `GPL-3.0-or-later` と英語のコメント。
5. `nix develop` の中で `ibus-daemon --version` と `python3 -c "import xdist, jeepney"` が通る。dev shell の既存の道具は残り、qemu・PyGObject は入っていない。

## Verify

```bash
nix develop --command bash -c 'set -e
command -v ibus-daemon
ibus-daemon --version
python3 -c "import xdist, jeepney"
grep -qE "pytest-xdist" flake.nix
test -f ibus-sekka/Cargo.lock && test -f ibus-sekka/LICENSE && test -f ibus-sekka/data/sekka.xml.in
cd ibus-sekka
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
cargo build --release --locked
test -x target/release/ibus-engine-sekka
cargo metadata --locked --format-version 1 | python3 -c "import json, os, sys; p = [x for x in json.load(sys.stdin)[\"packages\"] if x[\"name\"] == \"sekka\"]; assert len(p) == 1 and p[0][\"source\"] is None, p; assert os.path.realpath(p[0][\"manifest_path\"]) == os.path.realpath(\"../libsekka/Cargo.toml\"), p"
python3 -c "import xml.etree.ElementTree as E; r = E.parse(\"data/sekka.xml.in\").getroot(); assert r.tag == \"component\" and r.findtext(\"name\") == \"org.freedesktop.IBus.Sekka\"; assert r.findtext(\"exec\").strip() == \"@ENGINE_EXEC@ --ibus\"; es = r.findall(\"engines/engine\"); assert len(es) == 1; e = es[0]; assert [e.findtext(k) for k in (\"name\", \"language\", \"layout\", \"longname\")] == [\"sekka\", \"ja\", \"default\", \"Sekka\"]"'
```

Heavy: yes

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — coder (build_T003): `ibus-sekka/` を新設（単独の Cargo パッケージ `ibus-sekka`、実行ファイル `ibus-engine-sekka`、zbus 5.19（`async-io` の実行器、`default-features = false`）と、zbus が既に引く `async-io` を `block_on` 用に直接の依存へ。`sekka` は v0.19.0 の git 依存で、ルートの `[patch]` により手元の `libsekka/`）。`bus.rs`（IBUS_ADDRESS → IBUS_ADDRESS_FILE → `$XDG_CONFIG_HOME`/`$HOME/.config` の `ibus/bus/<machine-id>-<host>-<display>`、表示が無ければ `unix-0`、machine-id は `/etc` → `/var/lib/dbus` → `machine-id`）、`dict_path.rs`（Interface contract の順）、`ibus_text.rs`（`(sa{sv}sv)`・空の `(sa{sv}av)`）、`sekka_ffi.rs`（`unsafe` はここだけ。`sekka_*` の呼び出し・返された文字列の読み取りと解放・`Context` と `Dictionaries` の `unsafe impl Send`、各ブロックの直前に `// SAFETY:`）、`engine.rs`（純粋な `process_key`・`focus_out`・`reset` と `org.freedesktop.IBus.Engine`／`org.freedesktop.IBus.Service.Destroy`。`spawn = false` で呼び出しを届いた順に1つずつ処理、libsekka の呼び出しは `catch_unwind` で包み、パニック時の `ProcessKeyEvent` は FALSE。シグナルは返答より先。CLEAR のモード。`FocusId`・`FocusInId`・`FocusOutId` は出さない。`ContentType` は daemon が `Properties.Set` で書くプロパティとして持ち、同名のメソッド `SetContentType` も何もしないで受ける）、`factory.rs`（`CreateEngine("sekka")` だけ、呼ぶたびに `/org/freedesktop/IBus/Engine/N`、作る処理も `catch_unwind`）、`main.rs`（`--ibus` 必須、辞書を開いてからバスにつなぎ、`Connection::closed()` で切断を待ち、`sekka_dictionary_save` → `sekka_free_dictionary` の後に終わる）、`data/sekka.xml.in`。`flake.nix` の devShell に `ibus` と `pytest-xdist` を足した（qemu・PyGObject は足していない）。ログは標準エラーだけで、パス・失敗の種類・コードしか出さない（N2）。
  - 単体テスト 29 件緑（バスの番地探し、辞書の探し方、カーソルの換算 E2、IBusText と IBusAttrList の型、Approach の打鍵: `aiu` で TRUE とプリエディット、`kanji`+Ctrl-J で かんじ、Enter で確定 かんじ・FALSE、空のときの Ctrl-A・Enter・BackSpace・Ctrl-J は FALSE でシグナル無し、離しは FALSE、FocusOut は確定なし、Reset は確定してから消す）。
  - 歩く骨組みの確かめ（エビデンスではない、リポジトリの外の使い捨て、後で削除）: 空から組んだ環境の自前の dbus-daemon（servicedir なし）と ibus-daemon 1.5.33（`--panel=disable --emoji-extension=disable --config=disable --cache=none`、`IBUS_ADDRESS_FILE` と `--address=unix:tmpdir=<短いパス>`、`--replace` なし）に component を置き、jeepney で `SetGlobalEngine("sekka")` → `Kanji`+Ctrl-J でプリエディット 漢字・cursor 2、Enter で `CommitText` 漢字 → 空のプリエディット → 返答 FALSE、空のときの Ctrl-A・Enter は FALSE でシグナル無し。daemon を SIGKILL すると、エンジンは「connection closed; exiting」を出して自分で終わった。実デスクトップの IBus・fcitx5・dconf・`~/.config` には触れていない。zbus の案は通った（blocked ではない）。
  - Verify（`dispatch_driver.py verify --task-id T003`）: status pass、exit 0（このコマンドの出力はエビデンスではない）。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling async-trait v0.1.92
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling enumflags2 v0.7.12
     Compiling zcheapstr v1.4.0
     Compiling zvariant_derive v5.15.1
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/libsekka)
     Compiling zvariant v5.15.1
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t003-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 10.23s
  ```
