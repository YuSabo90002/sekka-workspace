---
id: T005
title: x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・時間切れと切断の素通しと知らせ）と仮想環境の手確認の手順書を作る
wave: 2
deps: [T004]
status: done
agent: build_T005
base: 24bde033e6bbf245041b6bbfc772780ad3d59453
worktree: null
task_branch: null
files:
  - windows-sekka/Cargo.toml
  - windows-sekka/Cargo.lock
  - windows-sekka/tip
  - windows-sekka/tip/src/cursor.rs
  - windows-sekka/tip/src/start_policy.rs
  - windows-sekka/tip/tests/client.rs
  - windows-sekka/docs/manual-check.md
---

# T005 — x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・時間切れと切断の素通しと知らせ）と仮想環境の手確認の手順書を作る

## Context

walking skeleton の残りの半分。T004 の辞書サーバとプロトコルに、各アプリのプロセスに入る薄い TIP（COM の in-proc DLL、`sekka_tip.dll`）をつなぎ、仮想環境のメモ帳と Edge で `Kanji` + Ctrl-J → 漢字、Enter で確定までを通す（program SYNTHESIS「For the planner」Walking skeleton）。TIP は libsekka をリンクせず、判断を持たず、ファイルもレジストリも（登録のとき以外）読み書きしない。TSF の最小構成は `ITfTextInputProcessorEx`・`ITfThreadMgrEventSink`／`ITfThreadFocusSink`・前面の `ITfKeyEventSink`（Test 段・本番段・KeyUp）・`ITfCompositionSink`・同期の edit session（program SYNTHESIS「TSF の最小構成と参照実装」）。Test 段は問い合わせ（`Request::TestKey`）の答えで「食べる」と「確定してから素通し」なら pfEaten=TRUE、本番段は `Request::ProcessKey` の結果の確定文字列を edit session で書いた後、転送を求められたキーは pfEaten=FALSE でアプリに渡す（決定「OnTestKeyDown への答え方」、confidence medium）。サーバが居なければ Medium の TIP だけが同じフォルダの `sekka-server.exe` を起こし、つながらない・応答が 100ms 以内に来ないときはキーを食べずに素通しして知らせる（決定「辞書サーバの起動」「プロセス構成」、INTENT E8・E9・E11・C1）。この milestone の surface（メモ帳・Edge・入力方式の一覧）は作者だけが Windows 11 の仮想環境で確かめられるので、手確認の手順書とその記録欄をこの task が書く（INTENT C2）。

## Approach

- crate `sekka-tip`（`windows-sekka/tip`、`[lib] name = "sekka_tip"`、`crate-type = ["cdylib", "rlib"]`、出力は `sekka_tip.dll`）を workspace の members に足す。通常の依存は `sekka-protocol` と `windows`（workspace の 0.62）だけで、`sekka`（libsekka）に依存しない（Verify が `cargo tree -e normal` で見る）。テストだけ `sekka-server` を dev-dependency にしてよい。コメントは英語、SPDX の注記。
- 層を分ける: OS に依らない判断の層（Linux でもビルドとテストができる。カーソルの換算、起動の判定、接続と時間切れと切断の扱い、確定・プリエディット・素通し・知らせの決定）と、`#[cfg(windows)]` の薄い COM・Win32 の層（TSF の呼び返しを受け、判断の層の決定を TSF に写すだけ）。判断の層は `sekka_protocol::Transport` の上に書き、テストではプロセス内の接続（`sekka_server::Server::connect_in_process`）を差し込む。変換の判断を TIP に書かない（CHARTER veto 3）。
- COM（windows 0.62 の `#[implement]`）: TIP の状態は `RefCell`／`Cell` で持ち、TSF の呼び返し（同期の edit session の中）をまたいで借用を保たない（pitfall (l)）。COM のメソッドはすべてパニックを捕まえて失敗の HRESULT（`E_FAIL` など）に変え、ホストのアプリを落とさない。`unsafe` は COM・Win32 の呼び出しの境界だけで、各ブロックの直前に `// SAFETY:`（憲章 6.2.0 原則 I）。`DllGetClassObject`・`DllCanUnloadNow`・`DllRegisterServer`・`DllUnregisterServer` を出す。
- 登録（`register.rs`）: CLSID とプロファイルの GUID は新しく作った固定の値（コードの定数、`pub` で出す。T006 のテスト用ホストが使う）。`DllRegisterServer` は自分の CLSID の COM のクラスのキー（`HKLM\SOFTWARE\Classes\CLSID\{CLSID}\InprocServer32`、ThreadingModel Apartment。regsvr32 で in-proc COM を使うのに要る）と、`ITfInputProcessorProfileMgr::RegisterProfile`（LANGID 0x0411、表示名「Sekka」、モードのアイコンは出さない、既定で有効）と、カテゴリ（少なくとも `GUID_TFCAT_TIP_KEYBOARD`）だけ。`DllUnregisterServer` はそれらだけを消す。レジストリの API を呼ぶのは `register.rs` の中だけ（Verify が見る）。N5 judgment: `DllRegisterServer` が `RegisterProfile` とカテゴリの登録だけで、既定の入力方式や他のプロファイルに触れないことを最終レビューがコードと手確認の記録で確かめる（`ActivateProfile`・`SetDefaultLanguageProfile`・`InstallLayoutOrTip` を呼ばない。他の TIP・Microsoft IME のプロファイルを消さない・無効にしない）。
- キーの状態を集める（`#[cfg(windows)]`）: wParam（VK）・lParam（スキャンコード bit 16〜23・拡張 bit 24）、`GetKeyboardState`、`ToUnicodeEx` を wFlags の bit 2（キーボードの状態を変えない、pitfall (i)）を立てて2回（修飾そのままのキー状態と、Ctrl・Alt を落としたキー状態）、VK_PACKET はその文字。修飾は Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40。これを `KeyInput` にしてサーバへ送るだけで、写像はサーバ（libsekka の `sekka_keysym_from_windows_key`）に任せる。単独の修飾キーも送ってよい（libsekka が 0 を返す）。
- 2段のキー: `OnTestKeyDown`／`OnTestKeyUp` は `TestKey` の `Verdict` が `Eat` か `CommitThenForward` なら TRUE。`OnKeyDown`／`OnKeyUp` は `ProcessKey` の `Output` を受け、同期の edit session（`TF_ES_SYNC | TF_ES_READWRITE`）の中で `commit` を確定として書き（composition があれば確定させて閉じる）、`preedit` が空でなければ composition を開始・更新し、カーソルを置き、pfEaten は `eaten && !forward`（確定してから素通しのキーは確定を書いた後に FALSE、E5・E6 criterion: 確定した語が先に入り、その後にキーがアプリに届く）。Test 段の後に状態が変わっていても、本番段は本番の結果に従う。
- プリエディットのカーソル（`cursor.rs`）: `Output.cursor` は UTF-8 のバイト位置。UTF-16 の位置に換算する純粋な関数を置き、サロゲート対の後ろは2単位進める。範囲外のバイト位置は末尾に丸める。テストの名前の頭は `e3_`（E3 held-out: プリエディットのカーソルは UTF-8 のバイト位置から UTF-16 の位置に換算し、サロゲート対（例: `𠮟`）の後ろのカーソルは2単位進む。TIP の換算関数の単体テストで縛る）。
- `OnCompositionTerminated`（アプリが composition を打ち切った）では `Reset` を送ってサーバの状態を空にし、アプリが残した文字を二重に書かない。フォーカスが別の文書へ移ったとき（`OnSetFocus`）も `Reset` を送り、返った確定文字列は書かない（fcitx5-sekka の reset と同じく、残ったプリエディットはアプリ側の composition の終わりとして扱う）。表示属性・候補ウィンドウ・ガイドの表示は出さない（M002）。
- サーバの起動（`start_policy.rs` と接続の層）: 接続が無いとき、パイプに `PipeClient::connect` を試し（パイプが無ければすぐ失敗する）、つながらなければ起動の判定をする。判定は純粋な関数で、整合性の RID が Medium（`0x2000 <= rid < 0x3000`）で AppContainer でないときだけ起こす（Low・High（管理者として実行）・System・AppContainer は起こさない）。テストの名前の頭は `e11_`（E11 held-out: サーバを起こすのは Medium の整合性の TIP だけ。管理者として実行したアプリ（High）・AppContainer・Low の TIP は起こさない（High から起こすと管理者の権限のサーバがユーザー辞書を持つため）。TIP の起動判定の単体テストで縛る）。整合性と AppContainer はトークン（`GetTokenInformation` の `TokenIntegrityLevel`・`TokenIsAppContainer`）で読む。起こすのは DLL と同じフォルダの `sekka-server.exe` を `CreateProcessW` で、1つの TIP から5秒に1回まで。起こした直後のそのキーは待たずに素通しし、次の打鍵からつながる。AppContainer の中では名前付きの mutex の名前空間が別なので、居るかどうかはパイプで見る。
- 時間切れと切断: パイプの呼び出しは1打鍵 100ms で打ち切る（E8 held-out: TIP のパイプの応答待ちは1打鍵 100ms（憲章 IV のエンドツーエンドの上限）で打ち切り、そのキーは食べずに素通しする。わざと遅いテスト用サーバで 100ms を超えたときの素通しを統合テストで縛る）。時間切れ・切断のときにプリエディットがあれば、TIP が最後に受けたプリエディットの文字をそのまま確定して composition を閉じ、そのキーと以後のキーを素通しにして知らせる（E9 held-out: 変換の途中（プリエディットがある状態）でサーバが落ちたら、TIP はいまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）。統合テスト（サーバを途中で止める）で縛る）。以後の打鍵ごとに安くつなぎ直しを試み（1打鍵の予算は全体で 100ms 以内）、つながれば元どおり変換する（SC6）。
- 知らせ（T001 の Interface contract・憲章 6.2.0 原則 III）: 自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」を約5秒。`Hello` の `notice` を受けたときはその文言。状態が変わったときに1回で、つながり直すまで繰り返さない。素通しだけで黙ることはしない（N3 criterion SC6）。
- N1 judgment: TIP とサーバのコードに打鍵や文字列を書き出すログ・ファイル出力・ネットワーク接続が無いこと（パイプとユーザー辞書の学習の書き込みだけ）を最終レビューが確かめる。TIP の `src` に `OutputDebugString`・`println!`・`eprintln!`・`dbg!`・`std::fs`・`TcpStream`・`UdpSocket` を置かない（Verify が見る）。パッケージ化されたアプリでの振り替えに当たらないよう、TIP はファイルもレジストリも書かない・読まない（登録の関数を除く。pitfall (f)）。
- テスト `windows-sekka/tip/tests/client.rs`: 判断の層を、Linux ではプロセス内のサーバ（`Server::start` と `connect_in_process`、遅いサーバは `ServerConfig.reply_delay` を 150ms）で、`#[cfg(windows)]` では実の `sekka-server.exe`（`--endpoint-suffix` をテストごとに分け、`target/<profile>/` で探す。T004 の Interface contract）と `PipeClient` で回す。名前の頭: `e4_`（E4 held-out: プリエディットが無いときの Ctrl-J・Enter は Linux 版と同じ結果（libsekka の返す扱いのまま）。サーバの統合テストの打鍵表に入れる。あわせて `kanji`/`Kanji`/`kanJi`/`KAnji` + Ctrl-J のプリエディットと、Enter で確定文字列が先・`eaten && !forward` が FALSE になること）、`e8_`、`e9_`、`e10_`（`#[cfg(windows)]` だけ。E10 held-out: 2つのアプリが同時にサーバを起こしても動くサーバは利用者ごとに1つで、遅れたほうは終わり、両方の TIP がつながる。サーバの統合テストで縛る。同じ `--endpoint-suffix` で TIP の起動の関数を2つのスレッドから同時に呼び、片方の子がすぐ 0 で終わり、両方の接続が同じサーバにつながること）。
- 手確認の手順書 `windows-sekka/docs/manual-check.md`（日本語）: 準備（Windows 11 / x64 の仮想環境、`winver` のビルド番号、PR の CI の `windows-sekka` ジョブの artifact から `sekka_tip.dll`・`sekka-server.exe` を取る、Linux で `master-dict.db` を作る手順（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake`・`libsekka/bin/sekka-dict-tool.rs` の使い方を確かめて書く）、3つを `C:\Program Files\Sekka\` に置く、管理者のコマンドプロンプトで `regsvr32` と `regsvr32 /u`）、確認の表、記録欄（日付・Windows のビルド番号・CI の run の URL・各行の合否、作者が記入して PR にも貼る）。確認の表の各行の最初のセルは行の id で、`| <id> |` で始める。行（少なくとも）: `SC2-1`（登録すると設定の日本語のキーボードに Sekka が出る。出ないときはキーボードの追加で出るかを記録）、`SC2-2`（Win+Space に出て選べる）、`SC2-3`（`regsvr32 /u` で一覧から消える）、`E2`（`regsvr32` を2回続けても一覧の Sekka は1つ、登録していない状態の `regsvr32 /u` は失敗のダイアログを出しても一覧と他の IME を変えない）、`N5`（登録の前後で既定の入力方式と Microsoft IME が変わらない）、`SC3-1`〜`SC3-4`（メモ帳で `kanji`・`Kanji`・`kanJi`・`KAnji` + Ctrl-J → かんじ・漢字・感じ・漢字 がプリエディットに出て、Enter でその語が確定し、その後に改行が1つ入る）、`SC4-1`〜`SC4-4`（Edge のアドレスバーで同じ4つ。確定の後に移動が起きる）、`SC4-5`〜`SC4-8`（Edge のページの中のテキスト欄で同じ4つ。ネットワークの要らない `data:text/html,<textarea autofocus></textarea>` を Sekka を切った状態で開く）、`SC5-1`・`SC5-2`（メモ帳・Edge でプリエディットがある状態の Tab: プリエディットが確定してから Tab が届く）、`SC5-3`・`SC5-4`（プリエディットが無いときの Ctrl-S・Alt-F が Sekka を使わないときと同じに届く、メモ帳と Edge）、`E7`（`aiu` に続けて間を置かずに Tab を押しても、あいう の後に Tab が入り順序が入れ替わらない）、`SC6-1`（タスク マネージャーでサーバを止めた状態でメモ帳に打つと英字がそのまま入り、メモ帳が固まらない）、`SC6-2`（サーバにつながらないことがポップアップで見える）、`SC6-3`（打ち続けるとサーバが起こされ、変換できるようになる）。表示属性が無いので下線が出ないことがある旨を書く。
- libsekka・fcitx5-sekka・`e2e/`・ルート CI は触らない（CI のジョブは T004 のまま、`cargo test --workspace` がこの crate のテストも回し、artifact の glob が DLL も上げる）。インストーラ・HKLM の Run・x86・ストアアプリは範囲外。

## Interface contract

- Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。
- crate `sekka-protocol`（`windows-sekka/protocol`、lib `sekka_protocol`。T005 が使う）:
  ```rust
  pub const PROTOCOL_VERSION: u32 = 1;
  pub struct KeyInput { pub vk: u32, pub scan_code: u32, pub extended: bool, pub is_release: bool,
                        pub modifiers: u32, pub ch: u32, pub ch_plain: u32 }
  pub enum Request { Hello { version: u32 }, TestKey(KeyInput), ProcessKey(KeyInput), Reset }
  pub enum Verdict { Pass, Eat, CommitThenForward }
  pub struct Output { pub eaten: bool, pub forward: bool, pub commit: String,
                      pub preedit: String, pub cursor: u32 /* UTF-8 byte offset */ }
  pub enum Response { Hello { version: u32, notice: Option<String> }, Verdict(Verdict),
                      Output(Output), Error(String) }
  pub fn encode_request(r: &Request) -> Vec<u8>;   pub fn decode_request(b: &[u8]) -> Result<Request, String>;
  pub fn encode_response(r: &Response) -> Vec<u8>; pub fn decode_response(b: &[u8]) -> Result<Response, String>;
  pub enum CallError { Timeout, Disconnected, Protocol(String) }
  pub trait Transport { fn call(&mut self, request: &Request, timeout: std::time::Duration)
                            -> Result<Response, CallError>; }
  pub struct Endpoint { pub pipe_name: String, pub instance_name: String }
  impl Endpoint { pub fn for_user(user_sid: &str, suffix: Option<&str>) -> Endpoint; }
  pub fn pipe_sddl(user_sid: &str) -> String;
  #[cfg(windows)] pub fn current_user_sid() -> Result<String, CallError>;
  #[cfg(windows)] pub struct PipeClient;
  #[cfg(windows)] impl PipeClient { pub fn connect(endpoint: &Endpoint, timeout: std::time::Duration)
                                        -> Result<PipeClient, CallError>; }
  #[cfg(windows)] impl Transport for PipeClient {}
  ```
  `Verdict` は `SEKKA_KEY_*` と1対1（Pass=0・Eat=1・CommitThenForward=2）。1つの接続が libsekka の context 1つ。`PipeClient` は時間切れの後その接続を閉じ、以後は `Disconnected`。
- crate `sekka-server`（`windows-sekka/server`、lib `sekka_server`、bin `sekka-server`。T005 のテストが dev-dependency と exe で使う）:
  ```rust
  #[derive(Default)]
  pub struct ServerConfig { pub master_dict: Option<std::path::PathBuf>,
                            pub user_dict: Option<std::path::PathBuf>,
                            pub reply_delay: std::time::Duration /* tests only; zero in production */ }
  pub struct Server;
  impl Server { pub fn start(config: ServerConfig) -> Server;
                pub fn connect_in_process(&self) -> InProcessConnection;
                pub fn shutdown(self); }
  pub struct InProcessConnection; // impl sekka_protocol::Transport + Send; drop = close the connection
  ```
  bin の引数: `sekka-server.exe [--master-dict PATH] [--user-dict PATH] [--endpoint-suffix NAME] [--reply-delay-ms N]`。同じ `Endpoint` のサーバが居ればすぐ 0 で終わる。テストは `sekka-server.exe` を、テストの exe の `current_exe()` の祖先のフォルダを上へたどって `sekka-server.exe` のあるフォルダ（`target/<profile>/`）で探し、見つからなければ親の親にする（cargo 1.100.1 はテストの exe を `target/<profile>/build/<package>/<hash>/out/` に置くため。T004 の `windows-sekka/server/tests/common/mod.rs` の `target_dir` と同じ）。CI はテストの前に同じプロファイルで `cargo build --workspace` する。
- TIP の成果物と手順書の形（T005 が作り、T006 が使う）: `sekka_tip.dll`（workspace の target のプロファイルのフォルダに出る）、`#[cfg(windows)] pub const sekka_tip::CLSID_TEXT_SERVICE: windows::core::GUID` と `#[cfg(windows)] pub const sekka_tip::GUID_PROFILE: windows::core::GUID`（LANGID 0x0411）。手順書 `windows-sekka/docs/manual-check.md` の表の行は `| <id> |` で始まり、T006 が末尾に節「## 前提の記録」（行 `A1`〜`A8`）を足す。T005 の行（SC・E・N の id）は変えない。

## Intent coverage

- SC2
- SC3
- SC4
- SC5
- SC6

## Acceptance criteria

1. SC2: `DllRegisterServer`／`DllUnregisterServer` が自分の CLSID の COM のキーと `RegisterProfile`（LANGID 0x0411、モードのアイコンなし）とカテゴリだけを登録・削除し、`ActivateProfile`・`SetDefaultLanguageProfile`・`InstallLayoutOrTip` を呼ばない（N5）。手順書に `SC2-1`〜`SC2-3`・`E2`・`N5` の行がある。E2（held-out）: 手順書の `E2` の行が「`regsvr32` を2回続けても一覧の Sekka は1つ、登録していない状態の `regsvr32 /u` は失敗のダイアログを出しても一覧と他の IME を変えない」を確かめる。仮想環境での合否は作者の記録（日付・ビルド番号・各行の合否）が証拠。
2. SC3: 判断の層のテスト（`client.rs`）で、`kanji`/`Kanji`/`kanJi`/`KAnji` + Ctrl-J のプリエディットがかんじ・漢字・感じ・漢字で、続く Enter で確定文字列が先に返り、Enter は素通し（pfEaten=FALSE）になる。E3（held-out）: `cursor.rs` の `e3_` のテストが、UTF-8 のバイト位置から UTF-16 の位置への換算と、サロゲート対（`𠮟`）の後ろのカーソルが2単位進むことを確かめる。E4（held-out）: `client.rs` の `e4_` のテストが、プリエディットが無いときの Ctrl-J・Enter が Linux 版と同じ結果（libsekka の返す扱いのまま。素通し）になることを打鍵表で確かめる。手順書に `SC3-1`〜`SC3-4` の行がある。N1: TIP の `src` に打鍵や文字列を出すログ・ファイル出力・ネットワークが無い。
3. SC4: 手順書に Edge のアドレスバー（`SC4-1`〜`SC4-4`）とページの中のテキスト欄（`SC4-5`〜`SC4-8`）の行があり、SC3 と同じ打鍵と期待（確定の後に Enter、アドレスバーでは移動）を書く。
4. SC5: 本番段で `forward` のキーは確定を書いた後に pfEaten=FALSE で返し、Test 段は `CommitThenForward` で TRUE を返す。手順書に `SC5-1`〜`SC5-4` と `E7` の行がある。E7（held-out）: 手順書の `E7` の行が「`aiu` に続けて間を置かずに Tab を押しても、あいう の後に Tab が入り順序が入れ替わらない」を確かめる。
5. SC6: E8（held-out）: `client.rs` の `e8_` のテストが、応答待ちを1打鍵 100ms で打ち切り、そのキーは食べずに素通しすることを、わざと遅いサーバ（150ms）で確かめる。E9（held-out）: `e9_` のテストが、プリエディットがある状態でサーバが止まったら、いまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）ことを確かめる。E10（held-out）: `#[cfg(windows)]` の `e10_` のテストが、2つが同時にサーバを起こしても動くサーバは1つで、遅れたほうは終わり、両方がつながることを確かめる（Windows の CI でだけ走る。手元では windows のターゲットの clippy でコンパイルだけ見る）。E11（held-out）: `start_policy.rs` の `e11_` のテストが、Medium（0x2000〜0x2FFF）で AppContainer でないときだけ起こし、Low・High（管理者として実行）・System・AppContainer では起こさないことを確かめる。知らせはポップアップで、状態が変わったときに1回。手順書に `SC6-1`〜`SC6-3` の行がある。
6. TIP は libsekka をリンクしない（`cargo tree -e normal` に `sekka v` が無い）。Linux で `cargo fmt --all --check`・`cargo clippy --workspace --all-targets -- -D warnings`（ホストと `--target x86_64-pc-windows-msvc`）・`cargo test --workspace` が緑で、T004 の Verify も通る。

## Verify

```bash
set -e
export LC_ALL=C && G=windows-sekka/docs/manual-check.md && test -f "$G" && for id in SC2-1 SC2-2 SC2-3 E2 N5 SC3-1 SC3-2 SC3-3 SC3-4 SC4-1 SC4-2 SC4-3 SC4-4 SC4-5 SC4-6 SC4-7 SC4-8 SC5-1 SC5-2 SC5-3 SC5-4 E7 SC6-1 SC6-2 SC6-3; do grep -qE "^\| $id \|" "$G" || { echo "manual-check lacks row $id"; exit 1; }; done && for k in 'regsvr32 /u' 'Win+Space' 'kanji' 'Kanji' 'kanJi' 'KAnji' 'Ctrl-S' 'Alt-F' 'Tab' 'aiu' 'master-dict.db' 'アドレスバー' 'ビルド番号' '日付' '合否' 'artifact'; do grep -qF "$k" "$G" || { echo "manual-check lacks $k"; exit 1; }; done && for f in DllRegisterServer DllUnregisterServer DllGetClassObject DllCanUnloadNow ITfTextInputProcessorEx ITfKeyEventSink ITfCompositionSink RegisterProfile ToUnicodeEx GetKeyboardState WS_EX_NOACTIVATE CLSID_TEXT_SERVICE GUID_PROFILE; do grep -rqF "$f" windows-sekka/tip/src || { echo "tip lacks $f"; exit 1; }; done && for p in e4_ e8_ e9_ e10_; do grep -qE "fn ${p}[A-Za-z0-9_]*" windows-sekka/tip/tests/client.rs || { echo "client.rs lacks $p"; exit 1; }; done && grep -qE 'fn e3_[A-Za-z0-9_]*' windows-sekka/tip/src/cursor.rs && grep -qF '𠮟' windows-sekka/tip/src/cursor.rs && grep -qE 'fn e11_[A-Za-z0-9_]*' windows-sekka/tip/src/start_policy.rs && test -z "$(grep -rnE 'ActivateProfile|SetDefaultLanguageProfile|InstallLayoutOrTip' windows-sekka/tip/src)" && test -z "$(grep -rnE 'OutputDebugString|println!|eprintln!|dbg!|std::fs|TcpStream|UdpSocket' windows-sekka/tip/src)" && test -z "$(grep -rlE 'Reg(Create|Set|Delete|Open)Key|RegSetValue|RegDeleteTree' windows-sekka/tip/src | grep -v '/register\.rs$')" && nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-tip -- --list 2>/dev/null)"; for p in e3_ e4_ e8_ e9_ e11_; do grep -qE "(^|::)${p}[A-Za-z0-9_]*: test$" <<<"$L" || { echo "missing test $p"; exit 1; }; done; test -z "$(cargo tree --offline --locked -p sekka-tip -e normal --prefix none | grep -E "^sekka v")"; python3 -c "import tomllib; m = tomllib.load(open(\"Cargo.toml\", \"rb\"))[\"workspace\"][\"members\"]; assert \"tip\" in m, m"'
```
<!-- 手順書の行の有無は id で見る（作者が後で合否を書き込んでも落ちない）。E2・E7 は手確認の行で、仮想環境の合否は作者の記録が証拠。E10・実のパイプの e4_/e8_/e9_ は Windows の CI（windows-sekka ジョブの cargo test --workspace）でだけ走る。 -->

Heavy: yes

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — orchestrator: 計画の欠けを直した（wave 1 cycle 1 の review の warning）。Verify のテスト名の確かめを `printf | grep -q`（pipefail の下で SIGPIPE により誤って落ちうる、T003 で発生）から `grep -qE ... <<<"$L"` に替え、Interface contract の `sekka-server.exe` の探し方を T004 の実装（祖先をたどる）に揃えた。確かめる中身は変えていない。
- 2026-12-08 — coder: crate `sekka-tip`（`windows-sekka/tip`、cdylib+rlib、`sekka_tip.dll`）を workspace に足した。判断の層（`client.rs`・`cursor.rs`・`start_policy.rs`、OS に依らない）と `#[cfg(windows)]` の層（`dll.rs` の4つの export と class factory、`register.rs`、`launch.rs` のトークン・`CreateProcessW`・`PipeConnector`、`tsf/` の text service・edit session・キーの収集・知らせのポップアップ）。通常の依存は `sekka-protocol`・`windows`・`windows-core`（`#[implement]` が crate 名で参照するため。windows 0.62.2 と同じ版で Cargo.lock に既にあった）。dev-dependency は `sekka-server` と、テストのマスター辞書を書くための `sekka`（server のテストと同じ git の依存。`cargo tree -e normal` には出ない）。CLSID `E33736E7-1F00-45E5-A275-BA13BCDBD607`、プロファイル `CEF5A5CD-D367-46D4-B5DD-B2ECD7FD715F`。カテゴリは TIP_KEYBOARD に IMMERSIVESUPPORT・SYSTRAYSUPPORT を足した。知らせは「つながらない」が分かった最初の打鍵で1回、リンクが上がったと見なすのはキーの応答が時間内に来たときだけ（遅いサーバで毎打鍵出ないように）。`OnCompositionTerminated`・文書のフォーカス移動では Reset を送り確定は書かない。手順書 `windows-sekka/docs/manual-check.md` を書いた（辞書は `sekka-dict-tool convert` と FetchSkkJisyo.cmake の固定コミット・SHA256）。Linux で fmt・clippy（ホストと x86_64-pc-windows-msvc）・`cargo test --workspace` 緑。Windows でだけ走る `#[cfg(windows)]` のテスト（実のパイプの e4_/e8_/e9_ と e10_）はコンパイルだけ確かめた（Windows の CI で走る）。Verify（dispatch_driver verify）: pass（evidence ではない）。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_json v1.0.157
     Compiling serde v1.0.229
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.36s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/3a3715935d2ba2fe/out/sekka_server-3a3715935d2ba2fe)
       Running unittests src/main.rs (target/debug/build/sekka-server/384169c0fb2d6c40/out/sekka_server-384169c0fb2d6c40)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/bc7dc806f100f416/out/appcontainer-bc7dc806f100f416)
       Running tests/sessions.rs (target/debug/build/sekka-server/a9a0f3df81e8ef5a/out/sessions-a9a0f3df81e8ef5a)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/8b6ffe174939661c/out/sekka_tip-8b6ffe174939661c)
       Running tests/client.rs (target/debug/build/sekka-tip/dfc625b2f48435b9/out/client-dfc625b2f48435b9)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-07 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling criterion-plot v0.5.0
     Compiling clap v4.6.0
     Compiling tempfile v3.27.0
     Compiling serde_json v1.0.149
     Compiling regex v1.12.3
     Compiling serde_derive v1.0.228
     Compiling zerocopy-derive v0.8.42
     Compiling tinytemplate v1.2.1
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
     Compiling half v2.7.1
     Compiling ciborium-ll v0.2.2
     Compiling ciborium v0.2.2
     Compiling criterion v0.5.1
      Finished `test` profile [unoptimized + debuginfo] target(s) in 5.69s
    Executable unittests src/lib.rs (target/debug/build/sekka/527ee6841fd4ebc9/out/sekka-527ee6841fd4ebc9)
    Executable unittests bin/sekka-dict-tool.rs (target/debug/build/sekka/8f1a9af0e269fbf7/out/sekka_dict_tool-8f1a9af0e269fbf7)
    Executable tests/realtime_guide.rs (target/debug/build/sekka/74d59772dfec7c22/out/realtime_guide-74d59772dfec7c22)
    Executable tests/romaji_debt.rs (target/debug/build/sekka/ca6bada1239c5c12/out/romaji_debt-ca6bada1239c5c12)
    Executable tests/slash_separator.rs (target/debug/build/sekka/0b33801f2fbc85c1/out/slash_separator-0b33801f2fbc85c1)
    Executable tests/uppercase_rescue.rs (target/debug/build/sekka/e4228529aa108e47/out/uppercase_rescue-e4228529aa108e47)
  ```
