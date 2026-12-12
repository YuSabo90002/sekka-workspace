---
id: T007
title: TIP に接続中の知らせ（版 4 の Output.notice をポップアップに1回）と横並びの候補ウィンドウ（描画・寸法・x 座標のクリックの当たり判定）を足し、SandS の Space のタップの確定が CUAS の文脈でもキーの返却に乗らないことを TIP のテストで縛る
wave: 2
deps: [T006]
status: done
agent: build_T007
base: 5dadb2cf828f30abaa6b3e0d57c106e56355f631
worktree: null
task_branch: null
files:
  - windows-sekka/tip/src/client.rs
  - windows-sekka/tip/src/lib.rs
  - windows-sekka/tip/src/candidate_layout.rs
  - windows-sekka/tip/src/tsf/popup.rs
  - windows-sekka/tip/src/tsf/mod.rs
  - windows-sekka/tip/src/tsf/candidate_ui.rs
  - windows-sekka/tip/tests/client.rs
---

# T007 — TIP の接続中の知らせと横並びの候補ウィンドウ

## Context

TIP は知らせを、つながらないとき（`SERVER_DOWN_NOTICE`）と接続の最初の `Hello` の `notice` が前回と違うときだけ出す（`windows-sekka/tip/src/client.rs` の `ensure_connected`・`mark_down`、`take_notice` → `windows-sekka/tip/src/tsf/mod.rs` の `show_notice` → `windows-sekka/tip/src/tsf/notice.rs` のポップアップ）。T006 で、サーバは読み直しで見つけた問題を各接続の次の `Output.notice` に1回載せるようになった（版 4）。SYNTHESIS「不正な値の知らせ」で、TIP は M023 の知らせのポップアップ（owned window、フォーカスを奪わない、日本語の1行、約5秒）に1回出す（INTENT 問い 2 (a)・SC5）。候補ウィンドウ（`windows-sekka/tip/src/tsf/popup.rs`）は縦の行並びが前提で、`rows()`・`candidate_rows()` で行を作り、`measure` で縦に積み、クリックは `candidate_at(y)` で y 座標から候補を引く（evidence-codebase.md § 候補ウィンドウは縦の行並びが前提で、横並びは描画とクリックの両方の作り足し）。T006 で `CandidatePage.layout` が運ばれるので、SYNTHESIS「候補ウィンドウの描き方」のとおり横並びの描画・寸法・クリックの当たり判定を作り、libsekka の候補・ページ・ラベルをそのまま写す（INTENT E11・N1）。SandS の Space のタップの離しは、T001・T002 でサーバの `Output` が `eaten: true`・`forward: false`・`commit: " "` になる。TIP は離しを押しと同じ経路（`process_key_in`）で処理するので振る舞いは変えずに確定を書くが、CUAS の文脈（M025 の案B）で、この確定がキーの返却（`transitory::real_answer` は押しだけを返す対象にする）に乗らないことをテストで縛る（INTENT E7）。

## Approach

- 知らせ: `Client` が `Output.notice`（ProcessKey・Reset・Click の答え）を受けたら、`take_notice` で1回出す知らせにする（サーバが同じ内容を繰り返さないので、TIP は受けた分を出すだけ）。`Hello` の `notice` の今の扱い（前回と違うときだけ）と `SERVER_DOWN_NOTICE` の扱いは変えない。表示は今の `windows-sekka/tip/src/tsf/notice.rs` のポップアップ（`windows-sekka/tip/src/tsf/mod.rs` の `show_notice`）をそのまま使い、新しい窓を作らない。知らせをファイル・ログ・ネットワークに出さない（N2）。
- 横並び: 候補のセルの並べ方とクリックの当たり判定を、全 OS でテストが走る純粋なモジュール `windows-sekka/tip/src/candidate_layout.rs`（`lib.rs` で `pub mod`、`lib.rs` の doc の決定の一覧にも足す）に置く。入力は各セルの幅と高さ（ラベル＋候補の文字列を GDI で測った値、ページの表示の幅）・余白・セルの間の隙間、出力は各セルの矩形と、点（x, y）から候補の絶対の index（`first_index + 位置`）を引く関数。横並びでは x 座標で候補を引き、候補と候補の間の隙間・ページの表示（`1/3` の形）の上・余白では何も選ばない（E11）。縦並びでは今の y 座標の引き方と同じ結果になる（縦の振る舞いを変えない）。
- `windows-sekka/tip/src/tsf/popup.rs`: `Content::Candidates(page)` と、登録中の候補のページ（`Content::Registration` の中の page）で、`page.layout` が `Horizontal` のときは候補を1行に横に並べ（各候補の前にラベル、選んでいる候補の強調は今と同じ）、ページの表示を行の末尾に置き、寸法とクリック（`click`・`candidate_at` を x, y で引く形に）を `candidate_layout` で決める。`Vertical` のときは今と同じ見た目と同じクリック。画面の端での位置寄せ（`placement.rs`）は幅が増えても今の規則のまま。DPI は宣言しない（MS の IME 要件、憲章 III）。`EVENT_OBJECT_IME_*`・`ITfCandidateListUIElement` の届け出（`windows-sekka/tip/src/tsf/candidate_ui.rs`）は配置に依らず、そのまま（変える要があれば届け出の中身は変えずに直すだけ）。
- N1（judgment、SC4）: Must not「横並びの候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する）」。Detail「TIP が横並びでも libsekka の候補・ページ・ラベルをそのまま写し、並べ替え・絞り込みのコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3）」。`sort`・`filter`・`dedup`・`retain`・`reverse` を候補の並びに使わない。
- N5（judgment、SC5）: Must not「TIP（ストアアプリの中を含む）が設定ファイルやレジストリを読み書きする」。Detail「設定ファイルを読むのはサーバだけで、TIP は候補の配置などをサーバの応答で受け取ることを最終レビューがコードで確かめる（ROADMAP、M025 の N4 を引き継ぐ）」。TIP は `config.json` も `sekka-config` も使わず、配置は `CandidatePage.layout` だけから知る。`register.rs` の登録の処理の外でレジストリに触れない。
- N4（judgment、SC2）: Must not「SendInput などでキーを注入する」。Detail「windows-sekka に `SendInput`・`keybd_event` の呼び出しが無いことを最終レビューが確かめる」。SandS の空白は確定として書くだけ。
- `unsafe` は COM・Win32 の FFI の境界だけで、各ブロックの直前に `// SAFETY:`。COM のメソッドは今のとおり `guard` で包む。i686 の clippy（`-p sekka-tip --lib --target i686-pc-windows-msvc`）も通す。
- テスト:
  - `windows-sekka/tip/src/candidate_layout.rs` の単体テスト。名前の頭で Verify が探す: `e11_`（3つ以上）— 横並びで各候補の中の点がその候補の絶対の index を返す、候補と候補の間の隙間・ページの表示の上・余白・窓の外は `None`、`first_index` が 0 でないページでも絶対の index、縦並びで今の y の引き方と同じ。
  - `windows-sekka/tip/tests/client.rs`（実のサーバ、プロセス内。設定ファイルは fixture に書き `ServerConfig.settings` で渡す）。名前の頭で Verify が探す:
    - `e7_`: `"SandS": true` のサーバで、Space の押し・離し（タップ）を `test_key` と `process_key_in(key, cuas)` に通すと、`cuas` が true でも false でも、離しの `test_key` が true、`process_key_in` の答えが `eaten: true`・`returned: None`・`edit` の `commit` が `" "` で、押しも返却されない。続けて打つ英字はいつもどおり処理される（返却の記録が残らない）。
    - `notice_`: サーバの設定ファイルを壊して `ReloadSettings`（テストからサーバへの別の接続で送る）した後、TIP の次の打鍵の後に `take_notice` が知らせを1回返し、その次の打鍵の後は `None`。
    - `layout_`: `"CandidateLayout": "Horizontal"` のサーバで、`Kanji` + Ctrl-J、Ctrl-J の後の `View.candidates` の `layout` が `Horizontal` で、候補・ラベルがサーバの結果のまま。
  - 既存の `e14_version_error_passes_keys_and_tells_once`（版の違うサーバの知らせ）・登録・CUAS（`cuas_`・`replay_`）のテストは期待を変えずに通る。
- サーバ・プロトコル・ダイアログは触らない。

## Interface contract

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

- SC2
- SC4
- SC5

## Acceptance criteria

1. SC2（TIP の SandS の分）: `"SandS": true` のサーバにつないだ TIP で、Space のタップの離しが Test 段で取られ、本番段で `" "` の確定を書いて食べる（TIP の振る舞いは押しと同じ経路のまま）。E7（held-out）: CUAS の文脈（Notepad++ の 32 ビット版）での Space のタップは、文字の確定が composition の確定として書かれ、M025 の案B のキーの返却には乗らない（手順書の記録だけの行は T009）ことを `windows-sekka/tip/tests/client.rs` の `e7_` が縛る（`cuas` が true でも `returned: None`）。製品のコード（`tip/src`）に `SendInput`・`keybd_event` の呼び出しは無い（N4）。
2. SC4（TIP の横並びの分）: `CandidatePage.layout` が `Horizontal` のとき候補ウィンドウが候補を1行に横に並べ（ラベル・選んでいる候補の強調・ページの表示はサーバの結果のまま）、`Vertical` のときは今と同じ。横並びでもクリックで候補を選べる。E11（held-out）: 横並びのクリックの当たり判定は x 座標で候補を引き、候補と候補の間・ページの表示の上では何も選ばないことを、ポップアップのヒットテストの単体テスト（`windows-sekka/tip/src/candidate_layout.rs` の `e11_`、3つ以上）が縛る。TIP は候補を並べ替え・絞り込み・省かない（N1）。
3. SC5（TIP の知らせの分）: 読み直しで見つかった問題（`Output.notice`）を、TIP が次の打鍵で入力位置の近くのポップアップに日本語の1行で1回出し、同じ知らせを繰り返さない（`notice_`）。TIP は設定ファイルとレジストリを読み書きせず、配置は `CandidatePage.layout` だけから知る（N5）。知らせをファイル・ログ・ネットワークに出さない（N2）。既存の TIP のテスト（`e14_version_error_passes_keys_and_tells_once`・登録・CUAS）が期待を変えずに通り、windows-sekka の fmt・ホストと `x86_64-pc-windows-msvc` と i686 の TIP の clippy・`cargo test --workspace` が緑。

## Verify

```bash
set -e; export LC_ALL=C; for t in windows-sekka/tip/tests/client.rs windows-sekka/tip/src/candidate_layout.rs ; do test -f "$t" || { echo "missing $t"; exit 1; }; done; test -f windows-sekka/tip/src/candidate_layout.rs ; grep -qE 'pub mod candidate_layout;' windows-sekka/tip/src/lib.rs ; grep -qF 'candidate_layout' windows-sekka/tip/src/tsf/popup.rs ; grep -qF 'Horizontal' windows-sekka/tip/src/tsf/popup.rs ; grep -qF '.notice' windows-sekka/tip/src/client.rs ; test -z "$(grep -rnE '(SendInput|keybd_event)[[:space:]]*\(' windows-sekka/tip/src)"; test -z "$(grep -rnE 'config\.json|sekka_config|RegOpenKey|RegSetValue|RegCreateKey|RegQueryValue|std::fs::|File::(open|create)' windows-sekka/tip/src --include=*.rs | grep -v '^windows-sekka/tip/src/register.rs:')"; test -z "$(grep -nE '\.(sort|sort_by|sort_by_key|sort_unstable|dedup|retain|reverse)\(' windows-sekka/tip/src/client.rs windows-sekka/tip/src/candidate_layout.rs windows-sekka/tip/src/tsf/popup.rs)"; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; U="$(cargo test --offline --locked -p sekka-tip --lib -- --list 2>/dev/null)"; n="$(printf "%s\n" "$U" | grep -cE "^candidate_layout::tests::e11_[A-Za-z0-9_]*: test$" || true)"; [ "$n" -ge 3 ] || { echo "expected at least 3 e11_ tests in candidate_layout.rs, got $n"; exit 1; }; printf "%s\n" "$U" | grep -qE "^replay::tests::replay_[A-Za-z0-9_]*: test$" || { echo "replay tests lost"; exit 1; }; C="$(cargo test --offline --locked -p sekka-tip --test client -- --list 2>/dev/null)"; for p in e7_ notice_ layout_ e14_version_error_passes_keys_and_tells_once cuas_ e1_; do printf "%s\n" "$C" | grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" || { echo "missing TIP test $p"; exit 1; }; done; echo ok'
```
<!-- 横並びの実の描画とクリックは作者の手確認（T009 の M026-SC4-1）で、当たり判定は純粋なモジュールの単体テスト（E11）で縛る。禁止の grep: N4（SendInput）、N5（TIP が設定ファイル・レジストリ・ファイルを読み書きしない。register.rs の regsvr32 の登録は除く）、N1（候補の並べ替え・絞り込み）。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T007: 実装。`client.rs` は ProcessKey・Click・Reset の答えの `Output.notice` を `take_notice` で1回出す知らせにする（`take_server_notice`。Hello の notice と SERVER_DOWN_NOTICE の扱いは変えない。`tsf/mod.rs` の `show_notice` は打鍵・クリックの後に既に呼んでいるので変更なし）。純粋なモジュール `candidate_layout.rs`（`page_lines`・`arrange`・`Arrangement::candidate_at(x, y)`）を足し `lib.rs` で `pub mod`・doc の一覧に追加。1セルの行は全幅で y だけで引き（縦の従来どおり）、複数セルの行（横並び）は x で引き、隙間・ページの表示・余白・窓の外は None。`tsf/popup.rs` は `page.layout` が Horizontal のとき候補（ラベル付き）とページの表示を1行に並べ、寸法・描画の矩形・クリック（WM_LBUTTONUP の x, y）を `candidate_layout` で決める。Vertical の見た目とクリックは従来と同じ。`candidate_ui.rs`・`tsf/mod.rs` は変更不要で触っていない。テスト: `candidate_layout.rs` に `e11_` 5件、`tests/client.rs` に `e7_sands_tap_commits_without_giving_back_in_cuas`・`notice_of_a_reload_is_shown_once_at_the_next_key_in_process`・`layout_horizontal_page_is_the_servers_in_process`・`layout_vertical_by_default_in_process`。Verify（dispatch_driver verify）: pass（fmt・ホスト/x64/i686 の clippy・`cargo test --workspace` 緑、既存の e14・cuas_・sands_release_・replay_ も通過）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/54dcfa1a7ad5b4af/out/sekka_server-54dcfa1a7ad5b4af)
       Running unittests src/main.rs (target/debug/build/sekka-server/afe653c2949585fd/out/sekka_server-afe653c2949585fd)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/f22772136855e80e/out/appcontainer-f22772136855e80e)
       Running tests/candidates.rs (target/debug/build/sekka-server/614c7211992c97a7/out/candidates-614c7211992c97a7)
       Running tests/registration.rs (target/debug/build/sekka-server/1bdba344a035936b/out/registration-1bdba344a035936b)
       Running tests/reload.rs (target/debug/build/sekka-server/97364c35970576fd/out/reload-97364c35970576fd)
       Running tests/sessions.rs (target/debug/build/sekka-server/30d38b874959ba87/out/sessions-30d38b874959ba87)
       Running tests/settings.rs (target/debug/build/sekka-server/6e1f654a5aa5c1b2/out/settings-6e1f654a5aa5c1b2)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/9e4bb4480cd807aa/out/sekka_tip-9e4bb4480cd807aa)
       Running tests/client.rs (target/debug/build/sekka-tip/d610aac7a56aea7b/out/client-d610aac7a56aea7b)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T002 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
       Running unittests src/main.rs (target/debug/build/sekka-imm-probe/522908e9cb110b15/out/sekka_imm_probe-522908e9cb110b15)
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/54dcfa1a7ad5b4af/out/sekka_server-54dcfa1a7ad5b4af)
       Running unittests src/main.rs (target/debug/build/sekka-server/afe653c2949585fd/out/sekka_server-afe653c2949585fd)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/f22772136855e80e/out/appcontainer-f22772136855e80e)
       Running tests/candidates.rs (target/debug/build/sekka-server/614c7211992c97a7/out/candidates-614c7211992c97a7)
       Running tests/registration.rs (target/debug/build/sekka-server/1bdba344a035936b/out/registration-1bdba344a035936b)
       Running tests/reload.rs (target/debug/build/sekka-server/97364c35970576fd/out/reload-97364c35970576fd)
       Running tests/sessions.rs (target/debug/build/sekka-server/30d38b874959ba87/out/sessions-30d38b874959ba87)
       Running tests/settings.rs (target/debug/build/sekka-server/6e1f654a5aa5c1b2/out/settings-6e1f654a5aa5c1b2)
       Running unittests src/main.rs (target/debug/build/sekka-settings/ebef264f51f9674c/out/sekka_settings-ebef264f51f9674c)
       Running tests/resource.rs (target/debug/build/sekka-settings/f134cf19f9e1f18e/out/resource-f134cf19f9e1f18e)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/9e4bb4480cd807aa/out/sekka_tip-9e4bb4480cd807aa)
       Running tests/client.rs (target/debug/build/sekka-tip/d610aac7a56aea7b/out/client-d610aac7a56aea7b)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-12 — orchestrator regression Verify of T012 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  
  running 1 test
  test e6_sands_in_process ... ok
  
  test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 12 filtered out; finished in 0.02s
  
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.01s
       Running unittests src/lib.rs (target/debug/build/sekka-tip/9e4bb4480cd807aa/out/sekka_tip-9e4bb4480cd807aa)
       Running tests/client.rs (target/debug/build/sekka-tip/d610aac7a56aea7b/out/client-d610aac7a56aea7b)
     Doc-tests sekka_tip
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.01s
       Running tests/settings.rs (target/debug/build/sekka-server/6e1f654a5aa5c1b2/out/settings-6e1f654a5aa5c1b2)
  ```
