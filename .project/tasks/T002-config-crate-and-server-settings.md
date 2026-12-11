---
id: T002
title: 設定ファイル %APPDATA%\Sekka\config.json を読み・確かめ・書く crate sekka-config を作り、サーバが起動で設定を読んで全 context に当て（離しの時点の素通しを文字の確定に替える設定は必ず on）、設定の読み込みの単体テストと SandS・sticky・変換キーの打鍵列のサーバの統合テストを足す
wave: 1
deps: [T001, T003]
status: done
agent: build_T002
base: 1a25348bb92c080eede11fbbd64bb9ea7933f01d
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/config/Cargo.toml
  - windows-sekka/config/src/lib.rs
  - windows-sekka/config/tests/config.rs
  - windows-sekka/server/Cargo.toml
  - windows-sekka/server/src/lib.rs
  - windows-sekka/server/src/cli.rs
  - windows-sekka/server/src/main.rs
  - windows-sekka/server/src/owner.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/server/tests/settings.rs
  - windows-sekka/tip/tests/client.rs
---

# T002 — sekka-config とサーバの設定の読み込み・当て方

## Context

M025 までのサーバは設定ファイルを読まず、`Session::new`（`windows-sekka/server/src/session.rs`）はヒントのキー `;` の定数 `HINT_KEYSYM` を当てるだけで、変換キー・SandS・sticky・選択キーは libsekka の新しい context の既定のまま（evidence-codebase.md § サーバには設定の入口・読み直し・辞書の開き直しが無い）。SYNTHESIS「設定ファイルと設定のダイアログ」で、`%APPDATA%\Sekka\config.json`（UTF-8 の JSON、serde_json）に fcitx5-sekka の8項目を置き、既定値は fcitx5-sekka と同じ（`fcitx5-sekka/src/sekkaconfig.h`: DictionaryPath 空・UserDictionaryPath 空・TriggerKey `Control+j`・SandS false・StickyShiftKey 空・HintKey `semicolon`・SelectionKeys `asdfjkl`・CandidateLayout Vertical）、読むのはサーバだけ（TIP は読まない、N5）、と決めた。「不正な値の知らせ」で、不正な値は項目ごと（壊れた JSON は全項目）既定値に戻して知らせる（INTENT E13・E14、N3）。ダイアログは一時ファイルに書いてから置き換える（E15）。この task は wave 1 の前提（SandS の Space のタップを文字の確定で出す方式）を作者が仮想環境で確かめられるよう、起動で設定を読んで当てる経路までを作る。読み直し・プロトコルの版上げ・接続中の知らせは wave 2 の T006。設定ファイルの扱いは、サーバとダイアログ（T008）が同じものを使うよう crate `sekka-config` に1つだけ置く（PLAN「決めたこと」）。

## Approach

- crate `sekka-config`（`windows-sekka/config`）を Interface contract の形で作り、workspace の members に `"config"` を足す（T003 が足した `"settings"` は残す）。依存は `sekka`（`windows-sekka/server/Cargo.toml` と同じ `git = libsekka, tag = "v0.13.0"`。モノレポではルートの `[patch]` で手元の libsekka）・`serde`・`serde_json`（workspace の版）。全 OS でビルド・テストできる（`default_path` だけが `APPDATA` を読む）。
  - キーの文字列は libsekka の `sekka_key_from_string`（T001）で読む（`parse_key`）。sticky・ヒントのキーを libsekka が受け付けるかは、使い捨ての context（`sekka_context_new`）に `sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers` を当てた戻り値で決める（判断は libsekka、CHARTER veto 3）。空文字列は「無し」で正しい（E12）。sticky のキーとヒントのキーが同じでも不正ではない（libsekka で sticky が優先、E8）。`unsafe` は libsekka の C ABI の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 原則 I）。
  - JSON の読み方は Interface contract の「読み方」のとおり。UTF-8 の BOM を受ける（E14）。辞書のパスに日本語や空白を含んでもそのまま `String` に持つ（E14）。知らない項目名は無視して知らせない（E14）。
  - `save` は `path` のフォルダが無ければ作り、同じフォルダの一時ファイルに `to_json` の内容を書いて閉じ（flush）、`std::fs::rename` などで `path` に置き換える（Windows では既存のファイルを置き換える）。失敗したら一時ファイルを残さない。読む側は前か後の完全な内容だけを見る（E15）。
  - `Loaded::notice` の文言は日本語の1行で、`Sekka: ` で始め、`config.json` の名と、`unreadable` でないときは不正な項目の JSON の名前をすべて含め、既定値を使っていることを書く（例: 「Sekka: 設定（config.json）の TriggerKey・HintKey が正しくないので既定値を使っています」）。
- サーバ（`windows-sekka/server`）:
  - `ServerConfig` に `settings: Option<PathBuf>` を足し（Interface contract）、コマンドライン（`cli.rs`）に `--settings PATH` を足す。`main.rs` の doc の使い方の行も直す。
  - owner スレッド（`owner.rs` の `Owner::open`）が起動で `sekka_config::load` し、辞書の場所は `ServerConfig.master_dict`・`user_dict`（コマンドライン）、無ければ空でない `DictionaryPath`・`UserDictionaryPath`、それも無ければ今の既定（`paths.rs`）。`Response::Hello` の `notice` は、今の辞書の知らせと `Loaded::notice` を1行につなげたもの（どちらか一方だけならそれ）。
  - `Session::new`（`session.rs`）は設定を受け取り、各 context に `sekka_context_set_trigger_keys`（`TriggerKey` を `parse_key` した組の並び）・`sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers`・`sekka_context_set_selection_keys` を当て、`sekka_context_set_release_forward_as_text(ctx, 1)` を必ず呼ぶ（Windows では離しの時点の素通しを文字の確定に替える、SYNTHESIS）。定数 `HINT_KEYSYM` と「M026 の設定で変える」の doc は消す。`CandidateLayout` はこの task では読むだけで使わない（候補の配置をプロトコルで運ぶのは T006）。サーバは判断・並べ替えをしない（`session.rs` 冒頭の doc のまま）。
  - TIP（`windows-sekka/tip/src`）は触らない。`windows-sekka/tip/tests/client.rs` は `ServerConfig` の構造体の書き方に新しい項目（`settings`。fixture のフォルダの中の、まだ無いファイルのパス）を足すだけ。期待は変えない。
- N2（judgment、SC5）: Must not「設定の値・不正な値の知らせ・打鍵をファイル・ログ・ネットワークに出す」。Detail「ダイアログ・サーバ・TIP に、`config.json` の保存とパイプとポップアップ以外の出力（ログ・別のファイル・ネットワーク）が無いことを最終レビューがコードで確かめる（憲章 III の Windows の知らせの規定、M023〜M025 の N2 を引き継ぐ）」。sekka-config が書くのは `save` の一時ファイルと `config.json` だけで、ログ・標準出力・ネットワークに出さない。
- N4（judgment、SC2）: Must not「SendInput などでキーを注入する」。Detail「windows-sekka に `SendInput`・`keybd_event` の呼び出しが無いことを最終レビューが確かめる（ROADMAP の Scope: in「SendInput の注入は使わない」）」。空白は libsekka の確定の出力として運ぶ。
- テスト:
  - `windows-sekka/config/tests/config.rs`（全 OS）。名前の頭で Verify が探す。一時フォルダに書いたファイルで:
    - `e13_`: ファイルが無い → 既定値・`invalid` 空・`unreadable` false・`notice` が None。0 バイトと壊れた JSON（`{`・`[]`・`"x"`）→ 全項目が既定値・`unreadable` true・`notice` が Some。項目が欠けている → その項目だけ既定値で `notice` が None。項目ごとの不正（`TriggerKey` が `[]`・`["Control+"]`・17個、`HintKey` が `"Ctrl+;"`、`StickyShiftKey` が `"a"`〔libsekka が受け付けない英字〕、`SelectionKeys` が `"qwerty"`、`CandidateLayout` が `"Diagonal"`、`SandS` が `"yes"`）→ その項目だけ既定値で `invalid` に入り、`notice` がその JSON の名前を含む。
    - `e14_`: UTF-8 の BOM 付きのファイルが読める。`DictionaryPath` に日本語と空白を含むパスがそのまま入る。知らない項目名があっても `invalid` は空で `notice` は None。
    - `e15_`: `save` の後に同じフォルダに一時ファイルが残らず、`load` が同じ `Settings` を返す。フォルダが無くても作る。2回続けて保存すると後の内容が読まれる（後の保存が勝つ）。別のスレッドが保存を繰り返す間に `load` を繰り返しても、毎回 前か後の完全な内容（`unreadable` にならない）。
    - `check_` などの名前で、`check` が `load` と同じ判定をすることと、`to_json` の出力が Interface contract の JSON の形（8つの名前）であること。
  - `windows-sekka/server/tests/settings.rs`（新しいファイル。`candidates.rs` と同じくプロセス内の接続で全 OS、`#[cfg(windows)]` の実のパイプの版も持つ。実のパイプの版はサーバの exe を `--settings` 付きで起こす）。設定ファイルは fixture のフォルダに書き、`ServerConfig.settings` で渡す。期待は fcitx5-sekka の README の SandS と sticky shift の節（`fcitx5-sekka/README.md` の「SandS と sticky shift」）・ヒントの節と、同じ打鍵の E2E（`e2e/` の SandS・sticky・変換キーのテスト）から写す。
    - `trigger_`: `"TriggerKey": ["Control+o"]` で `Kanji` + Ctrl-O が変換され、Ctrl-J では変換されない。
    - `e1_`: `"TriggerKey": []` と、全部読めない並び（`["Control+"]`）で、Ctrl-J（既定）で変換でき、`Hello` の `notice` が `TriggerKey` を含む。
    - `e2_`: `["Control+j", "Control+o"]` でどちらでも変換できる。sticky のキーとヒントのキーを同じ（`;`）にすると sticky が優先（ヒントにならない）。変換キー・選択キーが重なる場合の優先は libsekka のまま（期待は libsekka を一度呼んで確かめてから書く）。
    - `e6_`: `"SandS": true` で、Space の押し → `k` → Space の離し → `anji` → Ctrl-J がその時の第1候補、Space のタップの離しは `TestKey` が `Eat`・`ProcessKey` の `Output` が `eaten: true`・`forward: false`・`commit: " "`、押しっぱなし（Space の押しを3回）の後の離しでも `" "` は1つ、Space を押したまま Return・数字・記号を押した後の離しは空白を出さない（Linux と同じ）、プリエディットがあるときのタップは libsekka の結果（確定の後に `" "`）、押しの時点の素通し（プリエディットがある状態の Tab・Enter の `CommitThenForward`）は変わらない。
    - `e8_`: `"StickyShiftKey": ";"` で、`;` → `kanji` → Ctrl-J がその時の第1候補、`;` を2回押すと2回目の押しは素通し（`TestKey` が `Pass`、または `ProcessKey` が `eaten: false`。そのキーの文字がアプリに1つ入る、N8）、`;` の直後の BackSpace は sticky の取り消しだけ（食べて何も消さない）。ヒントのキーも `;` のとき sticky が優先。
    - `selection_`・`hint_`: `"SelectionKeys": "1234567890"` で1ページ10件・ラベルが数字、`"HintKey": ""` で `Kandou;aida` の絞り込みが効かない（`;` は普通の文字の扱い、libsekka のまま）。
    - `start_`: 設定ファイルを書いた後に起こしたサーバがその設定で動く（サーバが居ない間に保存された設定は次に起きたときに読む、E15 のサーバの分）。`"DictionaryPath"` に fixture のマスター辞書を書き、`ServerConfig.master_dict` を `None` にすると、そのパスの辞書で変換できる。
  - `windows-sekka/server/tests/common/mod.rs` に、設定ファイルを書く小道具、Space の押しと離し（`is_release`）・Ctrl-O などのキーの小道具を足す。既存の小道具と既存のテストの期待は変えない。fixture の `config()` は `settings` に fixture のフォルダの中のまだ無いパスを入れる（開発者の `%APPDATA%` の設定にテストが左右されない）。
- プロトコル（`PROTOCOL_VERSION = 3`）・TIP のコード・`owner.rs` の命令の種類（`Open`・`Call`・`Close`・`Shutdown`）は変えない。owner スレッドの列に同期の保存や辞書を開く待ちを足さない（LESSONS 024。設定ファイルを読むのは起動の1回だけ）。

## Interface contract

- libsekka の C ABI に足す2つの関数（T001 が定義し、T002 の sekka-config とサーバが使う。既存の関数は変えない）:
  ```rust
  /// Reads a key written the way fcitx5 writes it ("Control+j", "semicolon",
  /// "Shift+space") as a keysym and modifiers
  #[no_mangle]
  pub unsafe extern "C" fn sekka_key_from_string(
      text: *const c_char,
      out_keysym: *mut u32,
      out_modifiers: *mut u32,
  ) -> c_int;

  /// Turns a forward that a key release asks for into a commit of that key's
  /// character (off for a new context)
  #[no_mangle]
  pub unsafe extern "C" fn sekka_context_set_release_forward_as_text(
      ctx: *mut SekkaContextFfi,
      enabled: c_int,
  ) -> c_int;
  ```
  意味: `sekka_key_from_string` は NUL 終端の UTF-8 の `text` を読み、読めたら `*out_keysym` と `*out_modifiers`（Shift `0x1`・Ctrl `0x4`・Alt `0x8`・Super `0x40`。書かれたとおりで正規化しない）に書いて 1 を返す。空文字列は「キー無し」で (0, 0) を書いて 1。読めない文字列・`text` か出力が NULL・UTF-8 でない・パニックは 0 で何も書かない。書き方は、修飾 `Control`・`Alt`・`Shift`・`Super`（大小はこのとおり）を `+` でつないだ後にキー名を1つ。キー名は大小を区別する xkb の名前（`a`・`J`・`semicolon`・`space`・`Return`・`BackSpace`・`F1`・`Prior` など）、印字できる1文字（`;` は `semicolon` と同じ）、または `U3042` の形。受ける範囲は `sekka_keysym_from_windows_key` が返しうる keysym 全部。
  `sekka_context_set_release_forward_as_text` は `enabled != 0` で on。on のとき、キーの離しの処理が素通しを求める場合（今は SandS の Space の単独タップだけ）、素通しを求める代わりにそのキーの文字（Space なら `" "`）を確定の出力（`sekka_context_poll_output`）の末尾に足し、`sekka_context_take_forward_key` は 0 を返す。戻り値（食べたか）は off のときと同じ。押しの時点の素通し（Tab・Enter・sticky の後の未消費のキーなど）は on でも変わらない。`sekka_context_query_key` は同じ設定で答える（on の SandS のタップの離しは `SEKKA_KEY_EAT`）。新しい context は off。押されている Space・保留の sticky・プリエディットは変えない。適用したら 1、NULL・パニックは 0。fcitx5-sekka は呼ばない。
- windows-sekka の workspace（T003 が "settings" を、T002 が "config" を members に足す。ほかの members と依存は変えない）:
  - crate `sekka-settings`（`windows-sekka/settings`、bin `sekka-settings`、`sekka-settings.exe`）。build script は `embed-resource` で `settings.rc` を埋め込み、ダイアログのリソースの id は `100`（Rust の定数 `IDD_SETTINGS: u16 = 100`）。Windows 以外では `main` は Windows でだけ動くと出して失敗で終わる。
  - crate `sekka-config`（`windows-sekka/config`、lib `sekka_config`）。
  - CI の `windows-sekka` ジョブの C ランタイムの import の検査が `sekka-settings.exe`（release のビルドの出力） も調べ、artifact `windows-sekka-x64` の `target/release/*.exe` に入る。
- crate `sekka-config`（T002 が定義し、サーバ〔T002・T006〕と設定のダイアログ〔T008〕が使い、T010 の文書が書く。TIP は使わない）:
  ```rust
  pub const FILE_NAME: &str = "config.json";
  /// %APPDATA%\Sekka\config.json; None when APPDATA is not set
  pub fn default_path() -> Option<PathBuf>;

  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
  pub enum SelectionKeys { #[default] HomeRow, Digits }        // JSON "asdfjkl" / "1234567890"
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
  pub enum CandidateLayout { #[default] Vertical, Horizontal } // JSON "Vertical" / "Horizontal"

  #[derive(Debug, Clone, PartialEq, Eq)]
  pub struct Settings {
      pub dictionary_path: String,           // "DictionaryPath", default ""
      pub user_dictionary_path: String,      // "UserDictionaryPath", default ""
      pub trigger_keys: Vec<String>,         // "TriggerKey", default ["Control+j"]
      pub sands: bool,                       // "SandS", default false
      pub sticky_shift_key: String,          // "StickyShiftKey", default ""
      pub hint_key: String,                  // "HintKey", default "semicolon"
      pub selection_keys: SelectionKeys,     // "SelectionKeys", default "asdfjkl"
      pub candidate_layout: CandidateLayout, // "CandidateLayout", default "Vertical"
  }
  impl Default for Settings { /* the defaults above: fcitx5-sekka's */ }

  #[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
  pub enum Item {
      DictionaryPath, UserDictionaryPath, TriggerKey, SandS,
      StickyShiftKey, HintKey, SelectionKeys, CandidateLayout,
  }
  impl Item { pub fn json_name(self) -> &'static str; } // "DictionaryPath", ...

  #[derive(Debug, Clone, PartialEq, Eq)]
  pub struct Loaded {
      /// Every invalid item already back at its default
      pub settings: Settings,
      /// The items that were present but not valid, in `Item` order
      pub invalid: Vec<Item>,
      /// The file exists but is empty or not a JSON object: every item is the default
      pub unreadable: bool,
  }
  impl Loaded {
      /// None when there is nothing to tell; otherwise one Japanese line that starts
      /// with "Sekka: " and names config.json and, unless unreadable, the json_name
      /// of every invalid item
      pub fn notice(&self) -> Option<String>;
  }

  pub fn load(path: &Path) -> Loaded;
  /// sekka_key_from_string: (keysym, modifiers); (0, 0) for ""; None when unreadable
  pub fn parse_key(text: &str) -> Option<(u32, u32)>;
  /// The items libsekka does not accept, in `Item` order (the same rules as `load`)
  pub fn check(settings: &Settings) -> Vec<Item>;
  pub fn to_json(settings: &Settings) -> String;
  /// Creates the folder, writes a temporary file in it, then replaces `path`
  pub fn save(path: &Path, settings: &Settings) -> std::io::Result<()>;
  ```
  ファイルの形（UTF-8 の JSON のオブジェクト。BOM があってもよい。名前は fcitx5-sekka の設定のキーと同じ）:
  ```json
  {
    "DictionaryPath": "",
    "UserDictionaryPath": "",
    "TriggerKey": ["Control+j"],
    "SandS": false,
    "StickyShiftKey": "",
    "HintKey": "semicolon",
    "SelectionKeys": "asdfjkl",
    "CandidateLayout": "Vertical"
  }
  ```
  読み方（`load`）: ファイルが無い → 全項目が既定値、`invalid` は空、`unreadable` は false（知らせない）。0 バイト・JSON として読めない・オブジェクトでない → 全項目が既定値で `unreadable` が true。項目が無い → その項目は既定値で知らせない。知らない名前は無視する。項目が不正（型が違う、`TriggerKey` が空・17個以上・読めない文字列や空文字列を含む、`StickyShiftKey`・`HintKey` が読めない・libsekka が受け付けない〔空は「無し」で正しい〕、`SelectionKeys`・`CandidateLayout` が上の2つの値のどれでもない）→ その項目だけ既定値にして `invalid` に入れる。パスは開けるかを見ない（開けないことは辞書を開くときに分かる）。`check` は `load` と同じ判定を `Settings` に行う（ダイアログが保存の前に呼ぶ）。`save` の後、読む側は前か後の完全な内容だけを見る（後の保存が勝つ）。
- サーバの `ServerConfig`（T002 が `settings` を足し、T006 が `dictionary_open_delay` を足して読み直しに広げ、T007 のテストが使う）:
  ```rust
  pub struct ServerConfig {
      /// Some wins over DictionaryPath
      pub master_dict: Option<PathBuf>,
      /// Some wins over UserDictionaryPath
      pub user_dict: Option<PathBuf>,
      /// The settings file; None takes sekka_config::default_path() (added by T002)
      pub settings: Option<PathBuf>,
      pub reply_delay: Duration,
      /// For tests only (zero in production): how much longer opening a
      /// dictionary takes, to play a slow disk (added by T006)
      pub dictionary_open_delay: Duration,
  }
  ```
  コマンドライン `--settings PATH` が `settings` になる（T002）。サーバは起動で設定ファイルを `load` し、空でない `DictionaryPath`・`UserDictionaryPath` を辞書の場所に使い（`master_dict`・`user_dict` が Some ならそれが勝ち、どちらも無ければこれまでの既定の場所）、各 context に `sekka_context_set_trigger_keys`・`sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_set_hint_key_with_modifiers`・`sekka_context_set_selection_keys` で当て、`sekka_context_set_release_forward_as_text(ctx, 1)` を必ず呼ぶ。`Loaded::notice` と辞書の知らせを `Response::Hello` の `notice` で送る（T002）。`Request::ReloadSettings` で同じ設定ファイルを読み直して当て直す（T006）。テストは設定ファイルを fixture のフォルダに書いて `settings` で渡す（`{"SandS": true}` のような UTF-8 の JSON のオブジェクト）。

## Intent coverage

- SC1
- SC2
- SC3
- SC5
- SC6

## Acceptance criteria

1. SC5（設定ファイル）: `sekka-config` が Interface contract の形で、`load`・`check`・`save`・`to_json`・`Loaded::notice` が「読み方」のとおりに動き、既定値が fcitx5-sekka と同じ。E13（held-out）: 設定ファイルが無い・0 バイト・JSON として壊れている — 無いときは既定値で知らせない、0 バイトと壊れた JSON は全項目を既定値にして知らせる、項目が欠けているときはその項目だけ既定値で知らせない — ことを `windows-sekka/config/tests/config.rs` の `e13_` が縛る（項目ごとの不正がその項目だけ既定値で知らせることも）。E14（held-out）: UTF-8 の BOM 付きのファイルも読める、辞書のパスに日本語や空白を含んでもそのまま使う、知らない項目名は無視する（知らせない）ことを `e14_` が縛る。E15（held-out）: ダイアログは同じフォルダの一時ファイルに書いてから置き換えるので、サーバが読むのは前か後の完全な内容だけ、ダイアログを2つ開いて保存したときは後の保存が勝つ、保存の知らせがサーバに届かなかった（サーバが居ない）ときは次にサーバが起きたときに読む、ことを `e15_`（と `windows-sekka/server/tests/settings.rs` の `start_`）が縛る。sekka-config は `config.json` と一時ファイルのほかに何も書かず、ログ・ネットワークに出さない（N2）。
2. SC1（サーバの変換キーの分）: サーバが起動で設定ファイルを読み、`TriggerKey` を各 context の変換キーにする（`trigger_`）。E1（held-out）: 変換キーの集合が空（全部消した、または全部読めない）は不正として既定（Ctrl+j）に戻し、SC5 の知らせを出す（`Hello` の `notice` が `TriggerKey` を含む）ことを `windows-sekka/server/tests/settings.rs` の `e1_` が縛る。E2（held-out）: 変換キーの集合に2つ以上のキーを入れるとどれでも変換でき、変換キー・ヒントのキー・sticky のキー・選択キーが重なったときの優先は libsekka のまま（sticky がヒントより優先）であることを `e2_` が縛る。
3. SC2（サーバの SandS の分）: サーバが全 context に `sekka_context_set_release_forward_as_text(ctx, 1)` を当て、`"SandS": true` で Space のタップの離しが `Eat` の答えと `commit: " "`・`forward: false` の `Output` になる。E6（held-out）: Space を押したまま英字以外のキー（Enter・数字・記号）を押したとき、Space の単独タップの判定、プリエディットがあるときの Space のタップは Linux と同じ（libsekka のまま）で、文字の確定に替えるのは離しの時点の転送だけ、押しの時点の転送（sticky の後の未消費のキー・Tab・Enter など）は従来どおり素通し、を `windows-sekka/server/tests/settings.rs` の `e6_` の打鍵列が縛る（libsekka の分は T001 の capi.rs の `e6_`）。押しっぱなしのリピートでも空白は1つ（E5）。製品のコード（`windows-sekka/tip/src`・`windows-sekka/server/src`・`config/src`・`protocol/src`）に `SendInput`・`keybd_event` の呼び出しは無い（N4。テスト用ホスト `tsf-testhost` は除く）。
4. SC3（サーバの sticky shift の分）: `"StickyShiftKey": ";"` で `;` → `kanji` → Ctrl-J がその時の第1候補、`;` を2回で2回目の押しが素通し（そのキーの文字が1つ入る、N8）。E8（held-out）: sticky のキーの直後の BackSpace は sticky の取り消しだけ、sticky のキーをヒントのキーと同じにしたときは sticky が優先（README の sticky shift の節のまま、libsekka）であることを `windows-sekka/server/tests/settings.rs` の `e8_` が縛る。
5. SC6（サーバの統合テストの分）: `windows-sekka/server/tests/settings.rs` が `#[cfg(windows)]` の実のパイプの版（`--settings` で起こしたサーバ）を持ち、Windows の CI の `cargo test --workspace --locked` で走る（緑はその run が証拠）。選択キー（数字で1ページ10件・数字のラベル）とヒントのキー（空で絞り込みが効かない）のテストがある。既存の `sessions.rs`・`candidates.rs`・`registration.rs`・`windows-sekka/tip/tests/client.rs` のテストが期待を変えずに通る（既定値は M025 までの振る舞いと同じ）。windows-sekka の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の clippy・i686 の TIP の clippy・`cargo test --workspace` が緑。`fcitx5-sekka/` と `e2e/` は base 06c39c3 から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; for t in windows-sekka/server/tests/settings.rs windows-sekka/config/tests/config.rs ; do test -f "$t" || { echo "missing $t"; exit 1; }; done; B=06c39c3e0ca17d9d744107247870c05b4a1c1427; S=windows-sekka/server/src/session.rs ; for f in sekka_context_set_release_forward_as_text sekka_context_set_trigger_keys sekka_context_set_sands sekka_context_set_sticky_key sekka_context_set_hint_key_with_modifiers sekka_context_set_selection_keys; do grep -qF "$f" "$S" || { echo "session.rs does not call $f"; exit 1; }; done; ! grep -nF 'HINT_KEYSYM' "$S"; grep -qF 'sekka_key_from_string' windows-sekka/config/src/lib.rs ; grep -qF 'config.json' windows-sekka/config/src/lib.rs || exit 1; grep -qF -- '--settings' windows-sekka/server/src/cli.rs ; test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|TcpStream|TcpListener|UdpSocket' windows-sekka/config/src "$S")"; test -z "$(grep -rnE '(SendInput|keybd_event)[[:space:]]*\(' windows-sekka/tip/src windows-sekka/server/src windows-sekka/config/src windows-sekka/protocol/src)"; git diff --quiet "$B" -- fcitx5-sekka e2e || { echo "fcitx5-sekka/ or e2e/ changed"; exit 1; }; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 - <<"PY"
import tomllib
ws = tomllib.load(open("windows-sekka/Cargo.toml", "rb"))["workspace"]["members"]
assert "config" in ws and "settings" in ws, ws
print("members ok")
PY
(cd libsekka && L="$(cargo test --offline --lib -- --list 2>/dev/null)" && printf "%s\n" "$L" | grep -qE "^capi::tests::e6_[A-Za-z0-9_]*: test$" && cargo test --offline --lib capi::tests::e6_); cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; C="$(cargo test --offline --locked -p sekka-config --test config -- --list 2>/dev/null)"; for p in e13_ e14_ e15_ check_; do printf "%s\n" "$C" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing config test $p"; exit 1; }; done; T="$(cargo test --offline --locked -p sekka-server --test settings -- --list 2>/dev/null)"; for p in trigger_ e1_ e2_ e6_ e8_ selection_ hint_ start_; do printf "%s\n" "$T" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing settings test $p"; exit 1; }; done; grep -qF "cfg(windows)" server/tests/settings.rs; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in keystroke_table_ e14_connections_ page_labels_ reselect_ hint_ frame_ registration_ e9_; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "existing test $p lost"; exit 1; }; done; echo ok'
```
<!-- 実のパイプの版（--settings で起こしたサーバ）の合否は Windows の CI でだけ出る。手元ではプロセス内の版と sekka-config の単体テスト、libsekka の e6_、禁止の grep（N2・N4）を確かめる。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T002（coder）: 実装した。crate `sekka-config`（`windows-sekka/config`）を Interface contract の形で作り（`load`・`check`・`parse_key`・`to_json`・`save`・`Loaded::notice`・`default_path`。キーは `sekka_key_from_string`、sticky・ヒントのキーの受け付けは使い捨ての context に当てた戻り値で判定、`save` は同じフォルダの一時ファイル＋`fs::rename`、Windows の一時的な PermissionDenied は短く再試行）、workspace の members に `"config"`・workspace の依存に `sekka-config` を足した。サーバは `ServerConfig.settings`・`--settings PATH` を足し、owner が起動で `load` して辞書の場所（コマンドライン > 空でない DictionaryPath/UserDictionaryPath > 既定）を決め、`Hello` の notice は辞書の知らせと設定の知らせを1行につなぐ（2つ目の `Sekka: ` は外す）。`Session::new` は設定を受け取り、trigger・SandS・sticky・ヒント・選択キーを当て、`sekka_context_set_release_forward_as_text(ctx, 1)` を必ず呼ぶ。`HINT_KEYSYM` は消した。テスト: `config/tests/config.rs`（e13_・e14_・e15_・check_）、`server/tests/settings.rs`（trigger_・e1_・e2_・e6_・e8_・selection_・hint_・start_、`#[cfg(windows)]` の実のパイプの版は `--settings` で起こす）、owner の単体テスト2つ。common の fixture は `settings` に fixture のフォルダの中のまだ無いパスを入れ、`RunningServer` は常に `--settings` を渡す（`start_without_master_dict` を足した）。`tip/tests/client.rs` は `settings` の項目を足しただけ。libsekka を呼んで確かめた挙動: 変換キーと選択キーが重なる（TriggerKey に `f`）と、候補ウィンドウ中の `f` は変換キー（次のページ）で選ばない。`;` `;`（sticky が `;`）は2回目の押しが食べられてプリエディットが `;` になり Enter で `;` が1つ確定する（E2E の test_SC3 と同じ。task の「2回目の押しは素通し」の書き方とは形が違うが、そのキーの文字が1つ入る N8 は満たす）。Verify（dispatch_driver verify）: pass。手元で x86_64・i686 の windows-msvc の clippy も緑。実のパイプの版の合否は Windows の CI でだけ出る。
- 2026-12-11 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
       Running tests/config.rs (target/debug/build/sekka-config/aceeaf7f166f04e1/out/config-aceeaf7f166f04e1)
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/2f8f150cf793d0cd/out/sekka_server-2f8f150cf793d0cd)
       Running unittests src/main.rs (target/debug/build/sekka-server/befaaabe77605408/out/sekka_server-befaaabe77605408)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/5c734594173b809f/out/appcontainer-5c734594173b809f)
       Running tests/candidates.rs (target/debug/build/sekka-server/7b942871cc3afea4/out/candidates-7b942871cc3afea4)
       Running tests/registration.rs (target/debug/build/sekka-server/af57a615184daa9e/out/registration-af57a615184daa9e)
       Running tests/sessions.rs (target/debug/build/sekka-server/e4e6830b0aab78b2/out/sessions-e4e6830b0aab78b2)
       Running tests/settings.rs (target/debug/build/sekka-server/409d40db5a08894b/out/settings-409d40db5a08894b)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/de32d73f468a06f5/out/sekka_tip-de32d73f468a06f5)
       Running tests/client.rs (target/debug/build/sekka-tip/093a47ea26947208/out/client-093a47ea26947208)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
