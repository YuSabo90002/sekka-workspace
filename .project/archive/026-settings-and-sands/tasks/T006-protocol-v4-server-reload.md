---
id: T006
title: パイプのプロトコルを版 4 にして設定の読み直しの要求・候補の配置・接続中の知らせを運び、サーバの読み直し（全 context に当て直す・辞書のパスが変われば owner スレッドの外で開いて差し替える・開けなければ前の辞書のまま知らせる・不正な値を接続ごとに1回知らせる）と前の版の拒否をサーバの統合テストで縛る
wave: 2
deps: [T002]
status: done
agent: build_T006
base: 13783604782d307649d4c8c3282e4f57f69e2017
worktree: null
task_branch: null
files:
  - windows-sekka/protocol/src/lib.rs
  - windows-sekka/server/src/lib.rs
  - windows-sekka/server/src/owner.rs
  - windows-sekka/server/src/cli.rs
  - windows-sekka/server/src/session.rs
  - windows-sekka/server/tests/common/mod.rs
  - windows-sekka/server/tests/reload.rs
  - windows-sekka/server/tests/candidates.rs
  - windows-sekka/server/tests/sessions.rs
  - windows-sekka/server/tests/registration.rs
  - windows-sekka/server/tests/settings.rs
  - windows-sekka/testsupport/src/main.rs
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/tests/client.rs
---

# T006 — プロトコル版 4 とサーバの設定の読み直し

## Context

T002 でサーバは起動で設定ファイルを読んで全 context に当てるようになったが、読み直しの入口は無く、`Command` は `Open`・`Call`・`Close`・`Shutdown` だけ、辞書は `Owner::open` で起動時に1回開くだけ（`windows-sekka/server/src/owner.rs`）。プロトコル版 3 の `Request` は `Hello`・`TestKey`・`ProcessKey`・`Reset`・`Click`、`CandidatePage` に配置の項目は無く、利用者への知らせは接続の最初の `Response::Hello { notice }` だけ（evidence-codebase.md § プロトコルに設定の読み直し・候補の配置・接続中の知らせを運ぶ場所が無い）。SYNTHESIS「プロトコル」で版を 4 に上げて読み直しの要求・候補の配置・接続中の知らせを運び、版の不一致は `Response::Error`（TIP は M023 の知らせ）、と決めた（INTENT 問い 3 (a)・E16）。「サーバの読み直し」は fcitx5-sekka の `reloadConfig`（`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine::reloadConfig`: 設定を読み、辞書を読み直し、全 context に `applyKeyOptions`）と同じ型（INTENT Scope: in）。「辞書のパスの変更」は読み直しで開き直し、開けなければ前の辞書のまま続けて知らせる。開き直しを owner スレッドの列に積むと打鍵の上限 100ms を超えうる（LESSONS 024）ので打鍵を待たせない形を選ぶ（INTENT 問い 5 (a)・E4、PLAN「決めたこと」）。「不正な値の知らせ」はサーバが接続中の TIP にプロトコルで送り、TIP はポップアップに1回出し、直すまで同じ知らせを繰り返さない（INTENT 問い 2 (a)・SC5、N3）。

## Approach

- プロトコル（`windows-sekka/protocol/src/lib.rs`）を Interface contract の形にする。`PROTOCOL_VERSION` の doc に版 4 で足したものを書く。`frame_` の往復の単体テストに `ReloadSettings`・`Reloaded`・`layout` が `Horizontal` の `CandidatePage`・`notice` が `Some` の `Output` を足す。
- サーバ（`windows-sekka/server`）:
  - `Request::ReloadSettings` を受けたら、owner スレッドで設定ファイル（起動のときと同じパス）を `sekka_config::load` し、全 context に T002 と同じ当て方（変換キー・SandS・sticky・ヒント・選択キー、離しの時点の素通しを文字の確定に替える設定は on のまま）で当て直し、以後の候補のページに `layout` を載せる。キーの設定を当て直してもプリエディットは残り、押されている Space と保留の sticky は捨てられる（libsekka の設定関数の doc のまま、fcitx5-sekka の `reloadConfig` と同じ、E3）。
  - 辞書の場所（`ServerConfig` のコマンドラインの指定が無いときの `DictionaryPath`・`UserDictionaryPath`、空なら既定）が今と変わったときだけ、変わった辞書を owner スレッドの外（別のスレッド）で開く。開けたら owner スレッドで全 context に `sekka_context_set_dictionaries` で差し替える（libsekka がその context を reset する）。開けなければ前の辞書のまま続け、知らせを出す（SC1・E4）。前の辞書のハンドルの最後の参照を落とす（ユーザー辞書の sled の flush を伴いうる）のは owner スレッドの打鍵の列でしない（LESSONS 024: Close の flush で次の接続の最初の打鍵が上限を超えた）。同じユーザー辞書を2回開かない（変わっていなければ開き直さない）。開き直しの間に来た他の接続の打鍵は今の辞書で答え、`client::KEY_BUDGET`（100ms）を超えて待たせない。
  - `Response::Reloaded { notice }` は、設定を当て終え、辞書の差し替え（または失敗）が終わった後に、要求した接続に返す（ダイアログが「保存しました」と出した後の打鍵は新しい設定と辞書で処理される）。
  - 知らせ: 読み直しで `Loaded::notice` か辞書の失敗の知らせができたら、それが最後に知らせた内容と違うときだけ、全接続に「次の `Output` に1回載せる」印を付け、各接続の次の `Output`（`ProcessKey`・`Reset`・`Click`）の `notice` に1回載せて消す。同じ内容のままの読み直しでは載せない（直すまで繰り返さない）。問題が無くなったら最後の知らせを消す（次にまた壊れたら知らせる）。新しい接続の `Hello` の `notice` は今の知らせ（起動の知らせを読み直しが置き換えたもの）。
  - テスト用に `ServerConfig` に `dictionary_open_delay`（Interface contract。本番は 0）を足し、辞書を開くのにその分だけ余計にかかるようにする（`reply_delay` と同じく公開の項目で、テストだけが使う）。
  - 版の違う `Hello`（4 以外）は今と同じく `Response::Error`。
  - サーバは判断・並べ替えをしない（`session.rs` 冒頭の doc のまま）。`unsafe` は libsekka の C ABI の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`。辞書のハンドル（生ポインタ）をスレッドの間で渡すなら、その安全である条件を `// SAFETY:` に書く。
- 型の変更で壊れる構造体の書き方（`CandidatePage { .. }`・`Output { .. }`・`ServerConfig { .. }` のリテラル）は、`windows-sekka/server/tests/*.rs`・`windows-sekka/testsupport/src/main.rs`・`windows-sekka/tip/src/client.rs`（の tests）・`windows-sekka/tip/tests/client.rs` で新しい項目を足すか `..Default::default()` にするだけ直す。期待と TIP の振る舞いは変えない（TIP が `notice`・`layout` を使うのは T007）。`windows-sekka/tip/src/client.rs` の `Response` の `match` が新しい変種で崩れるなら、今の「それ以外は接続の失敗」の扱いのまま通るようにするだけ。
- N2（judgment、SC5）: Must not「設定の値・不正な値の知らせ・打鍵をファイル・ログ・ネットワークに出す」。Detail「ダイアログ・サーバ・TIP に、`config.json` の保存とパイプとポップアップ以外の出力（ログ・別のファイル・ネットワーク）が無いことを最終レビューがコードで確かめる」。知らせはパイプの `Output.notice`・`Reloaded.notice`・`Hello.notice` だけで運ぶ。
- テスト:
  - `windows-sekka/server/tests/reload.rs`（新しいファイル。プロセス内の接続で全 OS、`#[cfg(windows)]` の実のパイプの版も持つ）。設定ファイルは fixture のフォルダに書き、`ServerConfig.settings` で渡し、書き換えてから同じサーバに `Request::ReloadSettings` を送る。名前の頭で Verify が探す:
    - `reload_`: 開いたままの接続で、変換キーを `["Control+o"]` に書き換えて読み直すと、次の打鍵から `Kanji` + Ctrl-O で変換され Ctrl-J では変換されない。`"SandS": true` に書き換えると次の打鍵から Space のタップが `commit: " "`。`"SelectionKeys": "1234567890"` で次の候補ウィンドウから1ページ10件・数字のラベル、`"CandidateLayout": "Horizontal"` で `CandidatePage.layout` が `Horizontal`、`"HintKey": ""` で絞り込みが効かない。
    - `e3_`: プリエディット（`kanji`）がある・Space を押している（SandS）・sticky の待ちの、それぞれの途中で読み直したとき、プリエディットは残り、押している Space と sticky の待ちは捨てられる（libsekka の設定関数のまま）。
    - `e4_`: `DictionaryPath` を別のマスター辞書（fixture に作った、変換の結果が違うもの）に書き換えて読み直すと、`Reloaded` の後の次の打鍵からその辞書で変換する。開けないパスに書き換えると前の辞書のまま変換が続き、`Reloaded` の `notice` と各接続の次の `Output` の `notice` に1回知らせが載り（その次の `Output` には載らない）、同じ内容のまま読み直しても載らない。`dictionary_open_delay` を 300ms にしたサーバで読み直しの間に別の接続が打った打鍵が `client::KEY_BUDGET` の中で答えられる。
    - `notice_`: 手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）で読み直すと、その項目（壊れた JSON は全項目）が既定値で動き、各接続の次の `Output` に `notice` が1回だけ載る。直してから読み直すと載らず、もう一度壊すとまた1回載る。新しい接続の `Hello` の `notice` は今の知らせ。
  - `windows-sekka/server/tests/candidates.rs` の `e14_`（版 3 のサーバが前の版の `Hello` を断る）を、版 4 のサーバが版 3 の `Hello` に `Response::Error` を返し、同じ接続で版 4 で話し直せることを確かめる `e16_` に直す。ほかの candidates.rs のテストの期待は変えない。
  - `sessions.rs`・`registration.rs`・`settings.rs` の期待は変えない。
- TIP（`windows-sekka/tip/src`）の振る舞いは変えない（T007）。`Cargo.toml`・`Cargo.lock`・ルート CI は変えない。

## Interface contract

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
- crate `sekka-protocol` の版 4（T006 が定義し、T007 の TIP と T008 の設定のダイアログが使い、T009 の手順書が入れ替えの順を書く。版 3 からの変更点だけを示し、他は M025 のまま）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 4;

  pub enum Request {
      Hello { version: u32 },
      TestKey(KeyInput),
      ProcessKey(KeyInput),
      Reset,
      Click { index: u32 },
      /// new in version 4: read the settings file again and apply it to
      /// every connection
      ReloadSettings,
  }

  /// new in version 4: how the candidate window lays out its candidates
  #[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
  pub enum CandidateLayout {
      #[default]
      Vertical,
      Horizontal,
  }

  pub struct CandidatePage {
      pub candidates: Vec<String>,
      pub labels: Vec<String>,
      pub selected: u32,
      pub page: u32,
      pub page_count: u32,
      pub first_index: u32,
      /// new in version 4: the CandidateLayout of the settings
      pub layout: CandidateLayout,
  }

  pub struct Output {
      pub eaten: bool,
      pub forward: bool,
      pub commit: String,
      pub preedit: String,
      pub cursor: u32,
      pub state: PreeditState,
      pub candidates: Option<CandidatePage>,
      pub guide: Option<Guide>,
      pub registration: Option<Registration>,
      /// new in version 4: one line for the user, Some once per connection
      /// after a reload found a problem with the settings or the dictionaries
      pub notice: Option<String>,
  }

  pub enum Response {
      Hello { version: u32, notice: Option<String> },
      Verdict(Verdict),
      Output(Output),
      /// new in version 4: the answer to ReloadSettings, sent once the
      /// settings are applied and any dictionary change is done or has failed
      Reloaded { notice: Option<String> },
      Error(String),
  }
  ```
  意味: `ReloadSettings` を受けたサーバは、起動のときと同じ設定ファイルを読み直し、全接続の context に当て直す（プリエディットは残り、押されている Space と保留の sticky は捨てる）。辞書の場所が変わっていれば owner スレッドの外で開き、開けたら全 context で差し替え、開けなければ前の辞書のまま。`Reloaded.notice` と各接続の次の `Output.notice` は、読み直しで見つけた問題の1行（`Loaded::notice` と辞書の失敗）で、最後に知らせた内容と違うときだけ各接続に1回載る。版 4 以外の `Hello` には `Response::Error`。`Verdict`・`KeyInput`・`PreeditState`・`Guide`・`Registration`・`Transport`・`CallError`・`Endpoint`・`PipeClient` は M025 のまま。

## Intent coverage

- SC1
- SC4
- SC5
- SC6

## Acceptance criteria

1. SC1（読み直しの分）: 開いたままの接続で、設定ファイルを書き換えて `ReloadSettings` を送ると、次の打鍵から新しい変換キー・SandS で動く（`reload_`）。E3（held-out）: 打鍵の途中（プリエディットがある・Space を押している・sticky の待ち）に保存したとき、プリエディットは残り、押している Space と sticky の待ちは捨てられる（既存の設定関数の doc のまま、fcitx5-sekka の `reloadConfig` と同じ）ことを `windows-sekka/server/tests/reload.rs` の `e3_` が縛る。E4（held-out）: 辞書のパスを変えて保存したとき、新しいパスで開ければ次の打鍵からその辞書で変換し、開けなければ前の辞書のまま続け SC5 と同じ経路で1回知らせる。辞書の開き直しは owner スレッドの外で行い、その間に来た打鍵は今の辞書で上限 100ms の中で答える、ことを `reload.rs` の `e4_` が縛る。
2. SC4（読み直しの分）: `"SelectionKeys": "1234567890"` で次の候補ウィンドウから1ページ10件・数字のラベル、`"CandidateLayout": "Horizontal"` で `CandidatePage.layout` が `Horizontal`、`"HintKey": ""` で絞り込みが効かない、を `reload_` が確かめる。候補・ラベル・ページは libsekka の結果のまま（サーバは並べ替えない）。
3. SC5（読み直しの分）: 手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）で読み直すと、その項目（壊れた JSON は全項目）が既定値で動き、各接続の次の `Output` に日本語の1行の `notice` が1回だけ載り、同じ知らせは直すまで繰り返さない（`notice_`）。知らせはパイプでだけ運び、ログ・ファイル・ネットワークに出さない（N2）。
4. SC6（プロトコル版 4 と統合テストの分）: `PROTOCOL_VERSION` が 4 で、プロトコルが Interface contract の形。E16（held-out）: プロトコルの版を上げたとき（3→4）、サーバは前の版のクライアントにエラーの応答を返すことを `windows-sekka/server/tests/candidates.rs` の `e16_` が縛る（TIP が版の違いを M023 の知らせとして見せる側は既存の `windows-sekka/tip/tests/client.rs` の `e14_version_error_passes_keys_and_tells_once`）。`reload.rs` が `#[cfg(windows)]` の実のパイプの版を持ち、Windows の CI の `cargo test --workspace --locked` で走る（緑はその run が証拠）。既存の `sessions.rs`・`registration.rs`・`settings.rs`・`candidates.rs`（`e14_` 以外）・TIP のテストが期待を変えずに通る。windows-sekka の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の clippy・i686 の TIP の clippy・`cargo test --workspace` が緑。

## Verify

```bash
set -e; export LC_ALL=C; for t in windows-sekka/server/tests/reload.rs windows-sekka/server/tests/candidates.rs ; do test -f "$t" || { echo "missing $t"; exit 1; }; done; P=windows-sekka/protocol/src/lib.rs ; grep -qF 'pub const PROTOCOL_VERSION: u32 = 4;' "$P"; grep -qE '^[[:space:]]*ReloadSettings,' "$P"; grep -qE 'pub layout: CandidateLayout' "$P"; grep -qE 'pub notice: Option<String>' "$P"; grep -qE 'Reloaded \{' "$P"; grep -qF 'ReloadSettings' windows-sekka/server/src/session.rs windows-sekka/server/src/owner.rs ; grep -qF 'dictionary_open_delay' windows-sekka/server/src/lib.rs ; ! grep -nF 'assert_eq!(PROTOCOL_VERSION, 3)' windows-sekka/server/tests/candidates.rs ; grep -qF 'cfg(windows)' windows-sekka/server/tests/reload.rs ; test -z "$(grep -rnE 'println!|eprintln!|print!|dbg!|TcpStream|TcpListener|UdpSocket' windows-sekka/server/src/session.rs windows-sekka/server/src/owner.rs windows-sekka/protocol/src/lib.rs)"; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; R="$(cargo test --offline --locked -p sekka-server --test reload -- --list 2>/dev/null)"; for p in reload_ e3_ e4_ notice_; do printf "%s\n" "$R" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing reload test $p"; exit 1; }; done; C="$(cargo test --offline --locked -p sekka-server --test candidates -- --list 2>/dev/null)"; printf "%s\n" "$C" | grep -qE "(^|::)e16_[A-Za-z0-9_]*: test$" || { echo "missing e16_ in candidates.rs"; exit 1; }; L="$(cargo test --offline --locked --workspace -- --list 2>/dev/null)"; for p in keystroke_table_ e14_connections_ page_labels_ reselect_ registration_ frame_ trigger_ e1_ e6_ e8_ e14_version_error_passes_keys_and_tells_once; do printf "%s\n" "$L" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "existing test $p lost"; exit 1; }; done; echo ok'
```
<!-- 実のパイプの読み直しの版の合否は Windows の CI でだけ出る。手元ではプロセス内の版（E3・E4・知らせ・E16）と型の形、禁止の grep（N2）を確かめる。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T006: blocked（preflight、製品コードは未変更）。Interface contract の `ServerConfig` に `pub dictionary_open_delay: Duration` を足すと、宣言外の `windows-sekka/server/src/cli.rs` の `CommandLine::server_config`（73行目）が `ServerConfig { master_dict, user_dict, settings, reply_delay }` を全項目の構造体リテラルで作っているため、フィールド不足でコンパイルが通らない（`..Default::default()` も無い）。直すには `cli.rs` に `dictionary_open_delay: Duration::ZERO`（または `..ServerConfig::default()`）の1行を足す必要があり、`cli.rs` が task の `files` に無い。ほかの構造体リテラル・`Response` の網羅的な `match` は宣言内（server/src/owner.rs の tests・server/tests・testsupport・tip）か `Ok(other)` の受けがある（tsf-testhost/src/host/mod.rs）ので問題なし。対処案: `windows-sekka/server/src/cli.rs` を `files` に足す（期待と CLI の引数は変えず、リテラルに新しい項目を足すだけ）。
- 2026-12-12 orchestrator: 計画の欠陥の直し（build-native の documented plan defect、`files` だけ）。Interface contract が `ServerConfig` に `dictionary_open_delay` を足すが、`windows-sekka/server/src/cli.rs` の `CommandLine::server_config` が全項目を名指しで組み立てるので、cli.rs を `files` に足した（直すのはその構造体リテラルに `dictionary_open_delay: Duration::ZERO` の1行を足すことだけで、コマンドラインの指定と期待は変えない）。cli.rs は段 1 の T002（done）だけが持ち、段 2 の他の task と重ならない。status を pending に戻して出し直す。
- 2026-12-12 — build_T006: ready。プロトコルを版 4 にした（`Request::ReloadSettings`・`Response::Reloaded { notice }`・`CandidateLayout` と `CandidatePage.layout`・`Output.notice`、`frame_` の往復テストに追加）。サーバ: `ServerConfig.dictionary_open_delay` を足し（cli.rs はリテラルに `Duration::ZERO` を足しただけ）、owner スレッドが `ReloadSettings` で設定ファイルを読み直して全 session に `apply` し直す。辞書の場所が変わったものだけを別スレッド（`sekka-dictionaries` の worker、仕事は順に処理）で開き、開けたら全 context に `set_dictionaries` で差し替え、外した古いハンドルの save と free も worker で行う（owner の打鍵の列で flush しない）。開けなければ前の辞書のまま知らせを作る。開いている間に来た `ReloadSettings` は終わってからもう1回読み直して答える。知らせは最後に知らせた内容と違うときだけ全 session に印を付け、次の `Output`（ProcessKey・Reset・Click）の `notice` に1回載せる。問題が無くなれば最後の知らせと未配の印を消す。`Hello` は今の知らせを運び、その接続の未配の印を消す。辞書のハンドルを渡す `DictHandle` に `unsafe impl Send` と `// SAFETY:` を付けた。テスト: `server/tests/reload.rs` を新規（`reload_`・`e3_`・`e4_`〔300ms の開き直しの間の打鍵が 100ms 以内〕・`notice_`、プロセス内と `#[cfg(windows)]` の実のパイプ）、candidates.rs の `e14_` を `e16_`（版 3・2・1 の Hello に Error、同じ接続で版 4 で話し直す）に、common と tip/tests/client.rs の `ServerConfig` に新しい項目を足した。Verify（dispatch_driver verify）: pass（exit 0、ホストと x86_64・i686 の clippy、`cargo test --workspace`、名前の確認まで ok）。実のパイプの版は Windows の CI でだけ走る。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/d50fcec23aef2601/out/sekka_server-d50fcec23aef2601)
       Running unittests src/main.rs (target/debug/build/sekka-server/e24b4d2f4572e295/out/sekka_server-e24b4d2f4572e295)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/e39fa5cb017669ec/out/appcontainer-e39fa5cb017669ec)
       Running tests/candidates.rs (target/debug/build/sekka-server/762fef2dab2f8895/out/candidates-762fef2dab2f8895)
       Running tests/registration.rs (target/debug/build/sekka-server/f22cc0c5edb8cc93/out/registration-f22cc0c5edb8cc93)
       Running tests/reload.rs (target/debug/build/sekka-server/87bc7741c6b7e220/out/reload-87bc7741c6b7e220)
       Running tests/sessions.rs (target/debug/build/sekka-server/02b0e4947f5b0d9d/out/sessions-02b0e4947f5b0d9d)
       Running tests/settings.rs (target/debug/build/sekka-server/0a924aa31664954e/out/settings-0a924aa31664954e)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/6d3473e72456ff75/out/sekka_tip-6d3473e72456ff75)
       Running tests/client.rs (target/debug/build/sekka-tip/f91992a7e6ba3bef/out/client-f91992a7e6ba3bef)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/d50fcec23aef2601/out/sekka_server-d50fcec23aef2601)
       Running unittests src/main.rs (target/debug/build/sekka-server/e24b4d2f4572e295/out/sekka_server-e24b4d2f4572e295)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/e39fa5cb017669ec/out/appcontainer-e39fa5cb017669ec)
       Running tests/candidates.rs (target/debug/build/sekka-server/762fef2dab2f8895/out/candidates-762fef2dab2f8895)
       Running tests/registration.rs (target/debug/build/sekka-server/f22cc0c5edb8cc93/out/registration-f22cc0c5edb8cc93)
       Running tests/reload.rs (target/debug/build/sekka-server/87bc7741c6b7e220/out/reload-87bc7741c6b7e220)
       Running tests/sessions.rs (target/debug/build/sekka-server/02b0e4947f5b0d9d/out/sessions-02b0e4947f5b0d9d)
       Running tests/settings.rs (target/debug/build/sekka-server/0a924aa31664954e/out/settings-0a924aa31664954e)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/6d3473e72456ff75/out/sekka_tip-6d3473e72456ff75)
       Running tests/client.rs (target/debug/build/sekka-tip/f91992a7e6ba3bef/out/client-f91992a7e6ba3bef)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T012 (sidecar gsd-path-verify/task-t006-verify): pass, exit 0; output tail:
  ```
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  
  running 1 test
  test e6_sands_in_process ... ok
  
  test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 12 filtered out; finished in 0.03s
  
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t006-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.04s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/6d3473e72456ff75/out/sekka_tip-6d3473e72456ff75)
       Running tests/client.rs (target/debug/build/sekka-tip/f91992a7e6ba3bef/out/client-f91992a7e6ba3bef)
     Doc-tests sekka_tip
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running tests/settings.rs (target/debug/build/sekka-server/0a924aa31664954e/out/settings-0a924aa31664954e)
  ```
