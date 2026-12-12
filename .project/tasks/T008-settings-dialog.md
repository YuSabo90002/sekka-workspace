---
id: T008
title: 設定のダイアログで fcitx5-sekka の8項目を編集し（キーの欄は「キーを押して設定」の捕捉、OS が先に取るキーは受け付けない）、不正な値は保存せず、一時ファイルと置き換えで config.json に保存してパイプでサーバに読み直しを送る
wave: 2
deps: [T002, T003, T006]
status: done
agent: build_T008
base: 2de2c1805ee3f1a9733ed2817de202ed77a7e58f
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.lock
  - windows-sekka/settings/Cargo.toml
  - windows-sekka/settings/build.rs
  - windows-sekka/settings/settings.rc
  - windows-sekka/settings/sekka-settings.exe.manifest
  - windows-sekka/settings/src/main.rs
  - windows-sekka/settings/src/lib.rs
  - windows-sekka/settings/src/dialog.rs
  - windows-sekka/settings/src/capture.rs
  - windows-sekka/settings/src/keyname.rs
  - windows-sekka/settings/src/form.rs
  - windows-sekka/settings/src/reload.rs
  - windows-sekka/settings/tests/resource.rs
  - windows-sekka/settings/tests/keyname.rs
---

# T008 — 設定のダイアログ

## Context

T003 が設定のダイアログの exe の土台（crate `sekka-settings`、`embed-resource` の `settings.rc` の id 100 のダイアログリソース、`DialogBoxParamW`）を作り、T002 が設定ファイルを読み・確かめ・書く crate `sekka-config` を、T006 が読み直しの要求（プロトコル版 4 の `Request::ReloadSettings`）を作った。SYNTHESIS「設定ファイルと設定のダイアログ」で、ダイアログは Rust の別の exe で8項目を編集し、一時ファイルと置き換えで保存し、パイプでサーバに読み直しを送る、キーの欄は「キーを押して設定」の捕捉を自前で作る、スタートメニューの入口は M027（この milestone では exe を直接起こす）と決めた。「不正な値の知らせ」で、ダイアログは不正な値を保存しない（INTENT 問い 2 (a)・SC5）。項目と既定値は fcitx5-sekka の `fcitx5-sekka/src/sekkaconfig.h` と同じ（DictionaryPath・UserDictionaryPath・TriggerKey〔キーの並び〕・SandS・StickyShiftKey・HintKey・SelectionKeys〔asdfjkl / 1234567890〕・CandidateLayout〔縦 / 横〕）。キーの捕捉で押されたキーを fcitx5 の書き方の文字列にする名前の表はダイアログの crate に置き、libsekka の読み取りとずれないことをテストで縛る（PLAN「決めたこと」）。INTENT N7: OS が先に取るキーを変換キーとして黙って保存して、効かない変換キーにしない。

## Approach

- 項目（`settings.rc` のダイアログにコントロールを足す。見た目の配置は coder が決める。ラベルは日本語）:
  - 辞書のパス（`DictionaryPath`）とユーザー辞書のパス（`UserDictionaryPath`）: 1行の編集欄。空は既定の場所（ラベルか説明の静的テキストに書く）。開けるかはダイアログでは確かめない（サーバが読み直しで開き、開けなければ前の辞書のまま知らせる、SC1）。
  - 変換キー（`TriggerKey`）: キーの一覧と「キーを押して追加」「削除」のボタン。1つ以上・16個以下。
  - SandS（`SandS`）: チェックボックス。
  - sticky shift のキー（`StickyShiftKey`）とヒントのキー（`HintKey`）: 今のキーの表示と「キーを押して設定」「消す」のボタン（空は無し、E12）。
  - 選択キー（`SelectionKeys`）: `asdfjkl` と `1234567890` の選択肢。候補の配置（`CandidateLayout`）: 縦と横の選択肢。
  - `保存` と `閉じる` のボタンと、結果を出す1行の静的テキスト。
- crate の形: `sekka-settings` に lib（`windows-sekka/settings/src/lib.rs`、lib の名前 `sekka_settings`）を足し、全 OS でビルド・テストできる純粋な部分（`keyname`・`capture` の判定・`form`・`reload` の結果の文言）を lib に、Win32 の部分（`dialog`、Windows の `main`）を `#[cfg(windows)]` に置く（`windows-sekka/settings/tests/keyname.rs` が lib の名前の表を使えるように）。bin の名前と exe は変えない。
- 捕捉（`windows-sekka/settings/src/capture.rs`、純粋な判断は全 OS でテストできる形に）: 「キーを押して…」を押すと次の1打鍵（`WM_KEYDOWN`・`WM_SYSKEYDOWN`。捕捉の間は `WM_GETDLGCODE` で全キーを受けるなど、ダイアログの既定の Tab・Enter・Esc の扱いに取られない形）を取り、修飾キーだけの打鍵は待ち続ける。仮想キー・スキャンコード・拡張の印・`ToUnicodeEx` の文字（修飾そのまま・Ctrl と Alt を離したもの）・修飾の状態を、libsekka の `sekka_keysym_from_windows_key`（既存の C ABI。TIP と同じ読み替え）で keysym と修飾にし、`windows-sekka/settings/src/keyname.rs` の表で fcitx5 の書き方の文字列（`Control+o`・`semicolon`・`Shift+space` など。修飾は `Control`・`Alt`・`Shift`・`Super` の順で `+` でつなぐ）にする。読み替えられないキーは受け付けず、その旨を出す。
- N7（judgment、SC1）: Must not「OS が先に取るキー（Win キーとの組み合わせ・Alt+Tab・Ctrl+Alt+Del など）を変換キーとして黙って保存し、効かない変換キーにする」。Detail「ダイアログのキーの捕捉が、OS が先に取るキーを受け付けないか、受け付けたときに効かないことを表示することを最終レビューがコードと手順書で確かめる」。`capture.rs` に、Super（Win キー）を含む組み合わせ、Alt+Tab・Alt+Shift+Tab・Alt+Esc・Ctrl+Esc・Ctrl+Shift+Esc・Ctrl+Alt+Delete、Win キー・修飾キーだけ、を受け付けない純粋な判定を置き、捕捉したキーがそれに当たれば受け付けずに「このキーは Windows が先に使うので設定できません」の旨を出す（届かないキーはそもそも捕捉されない）。
- 名前の表（`windows-sekka/settings/src/keyname.rs`）: libsekka の `sekka_key_from_string`（T001、`sekka_config::parse_key`）が読める名前だけを出す。印字できる ASCII は xkb の名前（`space`・`exclam`・…・`semicolon`・…・`asciitilde`、英字・数字はそのまま）、固定の表のキー（`BackSpace`・`Tab`・`Return`・`Escape`・`Prior`・`Next`・`End`・`Home`・`Left`・`Up`・`Right`・`Down`・`Insert`・`Delete`・`F1`〜`F24` など）、Latin-1 は xkb の名前、ほかは `U3042` の形。
- 読み込みと保存（`windows-sekka/settings/src/form.rs` は全 OS でテストできる純粋な部分、`windows-sekka/settings/src/dialog.rs` は Win32 の部分）: 開くときに `sekka_config::load(default_path)` の `settings` を欄に出す（不正だった項目は既定値で出し、どの項目を既定値に戻したかを結果の行に出す）。`保存` で欄から `Settings` を作り、`sekka_config::check` が不正な項目を返したら保存せず、その項目の名前を結果の行に出す（SC5「ダイアログは不正な値を保存しない」。例: 変換キーが空）。正しければ `sekka_config::save(default_path, ..)` で保存し、`windows-sekka/settings/src/reload.rs` がサーバのパイプ（`sekka_protocol::Endpoint::for_user(&current_user_sid()?, None)` と `PipeClient::connect`）に `Request::Hello { version: PROTOCOL_VERSION }` と `Request::ReloadSettings` を送る（読み直しの応答は辞書の開き直しを待つので、待ち時間は数秒〜10秒ほどにし、その間ダイアログは待つ）。結果の行: 届いたら「保存しました。次の打鍵から効きます。」（`Reloaded.notice` があればそれも）、サーバにつながらなければ「保存しました。辞書サーバが動いていないので、次に起きたときに読みます。」、保存に失敗したらその旨（黙って失敗しない）。`APPDATA` が無いときは保存できない旨を出す。
- この exe が書くのは `config.json`（`sekka_config::save` の一時ファイルを含む）だけで、ログ・別のファイル・ネットワークに出さない（N2）。サーバの exe を起こさない（起こすのは TIP、M023）。
- `unsafe` は Win32 と libsekka の C ABI の FFI の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 原則 I）。ダイアログの手続きのパニックは外へ出さない。依存に `sekka`（server と同じ git のタグ、`[patch]` で手元の libsekka）・`sekka-config`・`sekka-protocol` を足し、`windows-sekka/Cargo.lock` を合わせる（`--locked` で通ること）。
- T003 の土台（id 100 のダイアログリソース、`IDD_SETTINGS`、`DialogBoxParamW`、非 Windows の `main`、`windows-sekka/settings/tests/resource.rs`、build script の Windows のターゲットだけの埋め込み）は保つ（T003 の Verify も走る）。
- テスト（全 OS。名前の頭で Verify が探す）:
  - `windows-sekka/settings/tests/keyname.rs`: `round_trip_`— 名前の表が出しうる全キー（固定の表の VK すべて、印字できる ASCII の文字すべて、修飾の組み合わせ）について、`sekka_keysym_from_windows_key` の結果を表で名前にし、`sekka_config::parse_key` で読み戻すと、`normalize` の意味で同じキー（keysym と修飾）になる（libsekka の読み取りとずれない）。`Control+o`・`semicolon`・`Shift+space` の例。
  - `windows-sekka/settings/src/capture.rs` の単体テスト `n7_`: Win+J・Alt+Tab・Ctrl+Esc・Ctrl+Shift+Esc・Alt+Esc・Ctrl+Alt+Delete・Win キーだけ・修飾キーだけを受け付けず、Ctrl+O・`;`・F1 を受け付ける。
  - `windows-sekka/settings/src/form.rs` の単体テスト `form_`: 既定の `Settings` の欄の値が fcitx5-sekka と同じ、変換キーが空・16個を超えるときは保存しない（不正の項目が `TriggerKey`）、正しい欄の値からの `Settings` の組み立て、読み直しの結果（届いた・届かない・知らせ付き）ごとの結果の行の文言。
- サーバ・TIP・プロトコル・`sekka-config` のコードは触らない（足りないものがあれば NEEDS-ORCHESTRATOR で止める）。

## Interface contract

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
- ダイアログの外から見える形（T008 が定義し、T009・T010 の文書が書く）: exe は `sekka-settings.exe`（artifact `windows-sekka-x64`）で、直接起こす。保存で `%APPDATA%\Sekka\config.json` を書き（無ければ作る）、サーバに読み直しを送る。届けば次の打鍵から効き、サーバが居なければ次にサーバが起きたときに読む。不正な値（変換キーが空など）は保存しない。OS が先に取るキーは捕捉で受け付けない。

## Intent coverage

- SC1
- SC4
- SC5

## Acceptance criteria

1. SC1（ダイアログの変換キー・辞書のパスの分）: ダイアログが8項目を編集でき、変換キーを「キーを押して追加」の捕捉で足し・削除でき（2つ以上も）、辞書のパスを書け、`保存` で `config.json` を書いてサーバに `ReloadSettings` を送り、結果（届いた・サーバが居ない・知らせ）を1行で出す。捕捉したキーの文字列は libsekka の読み取りと同じキーになる（`windows-sekka/settings/tests/keyname.rs` の `round_trip_`）。N7: OS が先に取るキー（Win キーとの組み合わせ・Alt+Tab・Ctrl+Alt+Del など）は捕捉で受け付けず、その旨を出す（`capture.rs` の `n7_`）。
2. SC5（ダイアログの分）: 開くときに `config.json` が無ければ fcitx5-sekka と同じ既定値を出し、`保存` で `%APPDATA%\Sekka\config.json` ができる。不正な値（`sekka_config::check` が返す項目。変換キーが空など）は保存せず、どの項目かを出す（`form.rs` の `form_`）。保存は `sekka_config::save`（一時ファイルと置き換え）だけで、この exe はほかにファイル・ログ・ネットワークに出さない（N2）。
3. SC4（ダイアログの分）: 選択キー（`asdfjkl` / `1234567890`）・候補の配置（縦 / 横）・ヒントのキー（捕捉と「消す」で空にできる）・sticky shift のキー・SandS を編集して保存できる。
4. T003 の土台（id 100 のダイアログリソースの埋め込み、`windows-sekka/settings/tests/resource.rs`、非 Windows の `main`）を保ち、windows-sekka の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の clippy・i686 の TIP の clippy・`cargo test --workspace` が緑。Windows の CI でダイアログの exe がビルドされ、リソースのテストと C ランタイムの import の検査が通る（緑はその run が証拠）。

## Verify

```bash
set -e; export LC_ALL=C; D=windows-sekka/settings; test -f windows-sekka/settings/src/main.rs ; for f in "$D/src/capture.rs" "$D/src/keyname.rs" "$D/src/form.rs" "$D/src/reload.rs" "$D/src/dialog.rs" "$D/tests/keyname.rs"; do test -f "$f" || { echo "missing $f"; exit 1; }; done; grep -rqF 'ReloadSettings' "$D/src"; grep -rqF 'sekka_config::save' "$D/src"; grep -rqF 'sekka_config::check' "$D/src"; grep -rqF 'sekka_keysym_from_windows_key' "$D/src"; grep -rqF 'DialogBoxParamW' "$D/src"; test -z "$(grep -rnE 'println!|print!|dbg!|TcpStream|TcpListener|UdpSocket|(SendInput|keybd_event)[[:space:]]*\(' "$D/src" | grep -v 'Windows only')"; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; cargo build --offline --locked -p sekka-settings; K="$(cargo test --offline --locked -p sekka-settings --test keyname -- --list 2>/dev/null)"; printf "%s\n" "$K" | grep -qE "(^|::)round_trip_[A-Za-z0-9_]*: test$" || { echo "missing round_trip_ test"; exit 1; }; B="$(cargo test --offline --locked -p sekka-settings --lib -- --list 2>/dev/null)"; for p in n7_ form_; do printf "%s\n" "$B" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing settings unit test $p"; exit 1; }; done; echo ok'
```
<!-- ダイアログの実の表示・捕捉・保存・読み直しは作者の手確認（T009 の M026-SC1-*・M026-SC5-*・M026-N7）で、純粋な部分（名前の表と libsekka の読み取りの一致、N7 の判定、欄の値と保存の可否と結果の行）は Linux の単体テストで縛る。リソースの埋め込みと import の検査は Windows の CI。非 Windows の main の「runs on Windows only」の出力は N2 の grep から除く。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T008: `sekka-settings` に lib（`sekka_settings`）を足し、純粋な部分を `keyname.rs`（fcitx5 の書き方の名前の表。修飾は Control・Alt・Shift・Super の順、文字に含まれる Shift は落とし、Ctrl/Alt/Super の英字は小文字）・`capture.rs`（`sekka_keysym_from_windows_key` で読み、N7 の判定: Super を含む組み合わせ・Win キー・Alt+Tab・Alt+Esc・Ctrl+Esc・Ctrl+Shift+Esc・Ctrl+Alt+Delete を受け付けず、修飾キーだけは待ち続ける）・`form.rs`（`sekka_config::check` が返す項目があれば保存せず項目名を出す、`sekka_config::save` で保存、開くときの既定値に戻した項目の行、変換キーの追加の重複・16個の上限、sticky/ヒントのキーの可否）・`reload.rs`（Hello → `ReloadSettings`、待ち 2 秒・10 秒、届いた・サーバが居ない・失敗の結果の行）に置き、Win32 の部分を `#[cfg(windows)]` の `dialog.rs`（`DialogBoxParamW`、8項目のコントロール、「キーを押して…」のボタンを `SetWindowSubclass` で捕捉し `WM_GETDLGCODE` で全キーを受ける、手続きのパニックは `catch_unwind`）に置いた。`settings.rc` に8項目のコントロールを足し、`IDD_SETTINGS` は lib に移した。依存に `sekka`・`sekka-config`・`sekka-protocol` と windows の feature（Controls・Input_KeyboardAndMouse・Shell）を足し、`Cargo.lock` を合わせた。テスト: `tests/keyname.rs` の `round_trip_`（固定の表の VK・印字できる ASCII・Latin-1 ほかの全修飾の組み合わせで libsekka の読み取りと一致）、`capture.rs` の `n7_`、`form.rs` の `form_`、`reload.rs` の `reload_`。Verify（dispatch_driver verify、--with-regressions を含む）: pass（exit 0、T003 等の回帰も 0）。ダイアログの実の表示・捕捉・保存・読み直しは Windows の CI のビルドと作者の手確認（T009）で確かめる。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
       Running tests/appcontainer.rs (target/debug/build/sekka-server/b45507d11fc712fc/out/appcontainer-b45507d11fc712fc)
       Running tests/candidates.rs (target/debug/build/sekka-server/5ac12e7470fec740/out/candidates-5ac12e7470fec740)
       Running tests/registration.rs (target/debug/build/sekka-server/0697fdfdb5884a0f/out/registration-0697fdfdb5884a0f)
       Running tests/reload.rs (target/debug/build/sekka-server/cbd93395bba92e2e/out/reload-cbd93395bba92e2e)
       Running tests/sessions.rs (target/debug/build/sekka-server/cec08654efeaaccb/out/sessions-cec08654efeaaccb)
       Running tests/settings.rs (target/debug/build/sekka-server/fac3a66be8b51330/out/settings-fac3a66be8b51330)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/505b11f7463dc08a/out/sekka_settings-505b11f7463dc08a)
       Running unittests src/main.rs (target/debug/build/sekka-settings/c91e41c612c45d91/out/sekka_settings-c91e41c612c45d91)
       Running tests/keyname.rs (target/debug/build/sekka-settings/8ae20bffde6906c7/out/keyname-8ae20bffde6906c7)
       Running tests/resource.rs (target/debug/build/sekka-settings/23d4d267704fea6f/out/resource-23d4d267704fea6f)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/f78b6031a269a3a6/out/sekka_tip-f78b6031a269a3a6)
       Running tests/client.rs (target/debug/build/sekka-tip/583b16add9002eb0/out/client-583b16add9002eb0)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
  ```
- 2026-12-12 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
       Running unittests src/main.rs (target/debug/build/sekka-server/b761ef13f81b8a80/out/sekka_server-b761ef13f81b8a80)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/b45507d11fc712fc/out/appcontainer-b45507d11fc712fc)
       Running tests/candidates.rs (target/debug/build/sekka-server/5ac12e7470fec740/out/candidates-5ac12e7470fec740)
       Running tests/registration.rs (target/debug/build/sekka-server/0697fdfdb5884a0f/out/registration-0697fdfdb5884a0f)
       Running tests/reload.rs (target/debug/build/sekka-server/cbd93395bba92e2e/out/reload-cbd93395bba92e2e)
       Running tests/sessions.rs (target/debug/build/sekka-server/cec08654efeaaccb/out/sessions-cec08654efeaaccb)
       Running tests/settings.rs (target/debug/build/sekka-server/fac3a66be8b51330/out/settings-fac3a66be8b51330)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/505b11f7463dc08a/out/sekka_settings-505b11f7463dc08a)
       Running unittests src/main.rs (target/debug/build/sekka-settings/c91e41c612c45d91/out/sekka_settings-c91e41c612c45d91)
       Running tests/keyname.rs (target/debug/build/sekka-settings/8ae20bffde6906c7/out/keyname-8ae20bffde6906c7)
       Running tests/resource.rs (target/debug/build/sekka-settings/23d4d267704fea6f/out/resource-23d4d267704fea6f)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/f78b6031a269a3a6/out/sekka_tip-f78b6031a269a3a6)
       Running tests/client.rs (target/debug/build/sekka-tip/583b16add9002eb0/out/client-583b16add9002eb0)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
       Running tests/appcontainer.rs (target/debug/build/sekka-server/b45507d11fc712fc/out/appcontainer-b45507d11fc712fc)
       Running tests/candidates.rs (target/debug/build/sekka-server/5ac12e7470fec740/out/candidates-5ac12e7470fec740)
       Running tests/registration.rs (target/debug/build/sekka-server/0697fdfdb5884a0f/out/registration-0697fdfdb5884a0f)
       Running tests/reload.rs (target/debug/build/sekka-server/cbd93395bba92e2e/out/reload-cbd93395bba92e2e)
       Running tests/sessions.rs (target/debug/build/sekka-server/cec08654efeaaccb/out/sessions-cec08654efeaaccb)
       Running tests/settings.rs (target/debug/build/sekka-server/fac3a66be8b51330/out/settings-fac3a66be8b51330)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/505b11f7463dc08a/out/sekka_settings-505b11f7463dc08a)
       Running unittests src/main.rs (target/debug/build/sekka-settings/c91e41c612c45d91/out/sekka_settings-c91e41c612c45d91)
       Running tests/keyname.rs (target/debug/build/sekka-settings/8ae20bffde6906c7/out/keyname-8ae20bffde6906c7)
       Running tests/resource.rs (target/debug/build/sekka-settings/23d4d267704fea6f/out/resource-23d4d267704fea6f)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/f78b6031a269a3a6/out/sekka_tip-f78b6031a269a3a6)
       Running tests/client.rs (target/debug/build/sekka-tip/583b16add9002eb0/out/client-583b16add9002eb0)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.01s
  ```
