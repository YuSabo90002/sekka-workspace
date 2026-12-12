---
id: T010
title: 設定ファイルとダイアログの文書 windows-sekka/docs/settings.md を書き、DOCS-AUDIT の User rulings #1〜#4 を直す（憲章を 6.2.2 の PATCH 改訂で x64 と x86 の TIP に、CLAUDE.md の構成の表を x64 と x86 の TIP に）
wave: 2
deps: [T002, T008]
status: done
agent: build_T010
base: f4eeceeedbaa517e5942d2a42c6d87789ade5136
worktree: null
task_branch: null
files:
  - windows-sekka/docs/settings.md
  - .specify/memory/constitution.md
  - CLAUDE.md
---

# T010 — 設定の文書と憲章・CLAUDE.md の直し

## Context

Windows 版の設定ファイルと設定のダイアログの使い方を書いた文書はまだ無い。T002 が設定ファイル `%APPDATA%\Sekka\config.json` の場所・形・既定値・読み方を、T008 が設定のダイアログ `sekka-settings.exe` を作った。手順書（T009）の準備は詳しい説明をこの文書に任せる。README（windows-sekka）は M028 の範囲なので触らない（INTENT veto）。

DOCS-AUDIT.md の User rulings の #1〜#4 は fix-doc（2026-12-11 の define の確認で承認）:
- #1〜#3: 憲章 `.specify/memory/constitution.md` が M025 で足した x86 の TIP を反映していない。基本方針の「x64のTSFテキストサービス（TIP）と、」（36行目あたり）、テスト標準の「メモ帳・Edge・（後のmilestoneの）32ビットのアプリ・ストアアプリでの動作は」（173行目あたり）、品質ゲートの表の「`windows-latest` で x64 の辞書サーバと TIP をビルド」（321行目あたり）。PATCH 改訂（6.2.1 → 6.2.2）。憲章の改訂の承認は milestone の PR のコメントに残す（INTENT Constraints、task にしない）。
- #4: `CLAUDE.md` の構成の表の windows-sekka の行「Rust の Windows 版（x64 の TSF の TIP と辞書サーバ）」を「x64 と x86 の TSF の TIP と辞書サーバ」に直す。

## Approach

- `windows-sekka/docs/settings.md`（新しいファイル、日本語）。書くこと:
  - 設定のダイアログ `sekka-settings.exe`（artifact `windows-sekka-x64`）を直接起こすこと（スタートメニューの入口とインストーラは後の milestone）。8項目の意味と既定値（fcitx5-sekka と同じ）。「キーを押して設定」の捕捉、OS が先に取るキー（Win キーとの組み合わせ・Alt+Tab・Ctrl+Alt+Del など）は受け付けないこと。不正な値（変換キーが空など）は保存しないこと。保存すると次の打鍵から効くこと（開いたままのアプリでも）、辞書サーバが動いていないときは次に起きたときに読むこと。辞書のパスを変えて開けなければ前の辞書のまま続けて知らせが出ること。
  - 設定ファイル `%APPDATA%\Sekka\config.json`: 形（T002 の Interface contract の JSON の例と同じ8つの名前）、無ければ既定値、手で書くときの規則（UTF-8、BOM 可、知らない名前は無視、項目が無ければ既定値、不正な項目は既定値に戻して入力位置の近くに日本語の1行の知らせが1回出て直すまで繰り返さない、壊れた JSON は全項目が既定値）。キーの書き方（`Control+j`・`semicolon`・`Shift+space` のような fcitx5 の書き方、修飾は `Control`・`Alt`・`Shift`・`Super`）。PowerShell での書き方の例（`$env:APPDATA`）。
  - SandS・sticky shift・ヒントのキー・選択キー・候補の配置の振る舞いは fcitx5-sekka の README の該当の節と同じであること（リンク）。Windows では SandS の Space のタップの空白を確定の文字として入れること。
  - 設定を読むのは辞書サーバだけで、TIP は読まないこと。設定の値をログ・ネットワークに出さないこと。
- 憲章（#1〜#3）: 36行目あたりを「x64とx86のTSFテキストサービス（TIP）と、」に、173行目あたりの「（後のmilestoneの）32ビットのアプリ」を32ビットのアプリが M025 で x86 の TIP として対象になった書き方（例「32ビットのアプリ（x86のTIP）」）に、321行目あたりを「`windows-latest` で x64 の辞書サーバと x64・x86 の TIP をビルド」に直す。末尾の版の行を `**Version**: 6.2.2 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-12` にする（PATCH: 明確化）。ほかの文は変えない。
- `CLAUDE.md`（#4）: 構成の表の windows-sekka の行の「x64 の TSF の TIP と辞書サーバ」を「x64 と x86 の TSF の TIP と辞書サーバ」に直す。ほかの行は変えない。
- windows-sekka の README・fcitx5-sekka・libsekka の文書は触らない。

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
- ダイアログの外から見える形（T008 が定義し、T009・T010 の文書が書く）: exe は `sekka-settings.exe`（artifact `windows-sekka-x64`）で、直接起こす。保存で `%APPDATA%\Sekka\config.json` を書き（無ければ作る）、サーバに読み直しを送る。届けば次の打鍵から効き、サーバが居なければ次にサーバが起きたときに読む。不正な値（変換キーが空など）は保存しない。OS が先に取るキーは捕捉で受け付けない。

## Intent coverage

- None

## Acceptance criteria

1. `windows-sekka/docs/settings.md` が、ダイアログ `sekka-settings.exe` の起こし方・8項目と既定値・捕捉と OS が先に取るキー・不正な値を保存しないこと・保存で次の打鍵から効くこと・サーバが居ないときの扱い・辞書のパスの失敗の知らせ、設定ファイル `%APPDATA%\Sekka\config.json` の形（8つの名前）・手で書く規則（BOM・知らない名前・不正な値と壊れた JSON の扱いと1回の知らせ）・キーの書き方を、T002・T008 の Interface contract のとおりに日本語で書く。
2. DOCS-AUDIT #1〜#3（fix-doc）: 憲章が x64 と x86 の TIP を基本方針・テスト標準・品質ゲートに書き、「x64のTSFテキストサービス（TIP）と、」「（後のmilestoneの）32ビット」「x64 の辞書サーバと TIP をビルド」の古い字面が無く、版が 6.2.2（PATCH、Last Amended 2026-12-12）。#4（fix-doc）: `CLAUDE.md` の構成の表が「x64 と x86 の TSF の TIP と辞書サーバ」で、古い字面が無い。

## Verify

```bash
set -e; export LC_ALL=C; D=windows-sekka/docs/settings.md ; test -f "$D"; for k in sekka-settings.exe 'config.json' APPDATA DictionaryPath UserDictionaryPath TriggerKey SandS StickyShiftKey HintKey SelectionKeys CandidateLayout 'Control+j' semicolon asdfjkl 1234567890 Vertical Horizontal BOM 'Alt+Tab' '次の打鍵'; do grep -qF -- "$k" "$D" || { echo "settings.md lacks: $k"; exit 1; }; done; C=.specify/memory/constitution.md ; ! grep -nF 'x64のTSFテキストサービス（TIP）と、' "$C"; ! grep -nF '（後のmilestoneの）32ビット' "$C"; ! grep -nF 'x64 の辞書サーバと TIP をビルド' "$C"; grep -qF 'x86' "$C"; [ "$(grep -cF 'x86' "$C")" -ge 3 ] || { echo "constitution mentions x86 fewer than 3 times"; exit 1; }; grep -qF '**Version**: 6.2.2 |' "$C"; grep -qF '**Last Amended**: 2026-12-12' "$C"; ! grep -nF 'Rust の Windows 版（x64 の TSF の TIP と辞書サーバ）' CLAUDE.md ; grep -qF 'x64 と x86 の TSF の TIP と辞書サーバ' CLAUDE.md ; echo ok
```
<!-- DOCS-AUDIT #1〜#4 の主張の確かめ（古い字面が無く、x86 が書かれ、憲章の版が 6.2.2）と、設定の文書の字面を見る。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T010: windows-sekka/docs/settings.md を新規に書いた（8項目と既定値〔既定の辞書の場所は server/src/paths.rs のとおり〕、ダイアログの起こし方・編集・捕捉〔settings/src/capture.rs の is_reserved の OS が先に取るキー、Shift の扱いは keyname.rs〕・保存と結果の行〔form.rs・reload.rs の文言〕・辞書のパスの失敗の知らせ〔owner.rs〕、config.json の形・手で書く規則・知らせの文言〔sekka-config の notice〕・キーの書き方〔capi.rs の sekka_key_from_string〕・PowerShell の例、fcitx5-sekka README の節へのリンク）。憲章の 36・173・321 行を x64 と x86 の TIP に直し、版を 6.2.2・Last Amended 2026-12-12 に（ほかの文は変えていない）。CLAUDE.md の構成の表の windows-sekka を「x64 と x86 の TSF の TIP と辞書サーバ」に。Verify（dispatch_driver verify）: pass（stdout `ok`）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t010-verify): pass, exit 0; output tail:
  ```
  ok
  ```
