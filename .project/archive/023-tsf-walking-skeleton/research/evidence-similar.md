# Evidence — similar

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: similar
Questions assigned: Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。; TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。; 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。; ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。

<!-- 調査日 2026-12-08。各リポジトリは当日 shallow clone（mozc は sparse）して読んだ。前回（2026-12-03）の evidence-similar.md は手がかりとしてのみ使い、以下はすべて今回開いた資料で確かめ直した。前回との違いは各 Finding の Why に書く。 -->

## Finding: CorvusSKK は「各プロセスの TIP DLL＋ログオン時に起動する1つの辞書管理プロセス」で、ユーザー辞書を1プロセスに閉じ込めている

- **Claim**: CorvusSKK（C/C++、MIT、最新 3.3.6 が 2026-12-01）は TIP `imcrvtip.dll` が辞書管理プロセス `imcrvmgr.exe` に名前付きパイプで問い合わせ（`imcrvtip/KeyHandlerDictionary.cpp` の `WaitNamedPipeW`→`CreateFileW`、メッセージ型）、ユーザー辞書 `%APPDATA%\CorvusSKK\userdict.txt` は imcrvmgr の起動時にメモリへ読まれ、確定・登録・削除があったときに imcrvmgr が書き戻す（README「ユーザー辞書」）。imcrvmgr はインストーラが `HKLM\...\CurrentVersion\Run` に登録してログオン時に利用者の権限で起動し（`installer/installer.iss` の `[Registry]`）、居なければ TIP が mutex を見て `CreateProcessW` で起こす（`_StartManager`、`common/common.cpp` の `StartProcess`）。パイプ名と mutex 名は利用者ごと（`CreateIpcName` が user UUID を付ける）。
- **Source**: https://github.com/nathancorvussolis/corvusskk の `imcrvtip/KeyHandlerDictionary.cpp:4-35,286-296`・`imcrvmgr/ConfigMgr.cpp:184-211`・`imcrvmgr/Server.cpp:430-450`・`installer/installer.iss:106-112`・README（インストール、ユーザー辞書の節）・`LICENSE.TXT`；`gh api repos/nathancorvussolis/corvusskk/releases/latest`（3.3.6、2026-12-01）
- **Confidence**: high
- **Why it matters here**: libsekka の sled（`libsekka/src/dictionary/user_dict.rs:168` の排他ロック）を1プロセスで持つ形の、保守が続く日本語（SKK 系）の実例。学習・単語登録を全アプリで共有する基準 3 をこの形で満たしている。

## Finding: AppContainer（ストアアプリ・Edge）からの接続は、パイプの DACL に ALL APPLICATION PACKAGES（AC）と低い整合性ラベルを付けるのが各実装の共通形

- **Claim**: 名前付きパイプの SDDL は、CorvusSKK が `D:(A;;GA;;;AC)(A;;GA;;;RC)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;利用者SID)S:(ML;;NW;;;LW)`（`ConfigMgr.cpp:194-199`）、PIME の Rust 製 PIMELauncher が `D:(D;;GA;;;NU)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;AC)(A;;GA;;;利用者SID)S:(ML;;NWNR;;;LW)`（`PIMELauncher/src/acl.rs:89-101`）、mozc が OWNER RIGHTS 除去・SY・BA・`SDDL_ALL_APP_PACKAGES`・利用者 SID と `SDDL_NO_EXECUTE_UP`/`SDDL_ML_LOW` の SACL（`src/base/win32/win_sandbox.cc:207-220` の `kSharablePipe`）、windows-chewing-tsf が `O:利用者SID D:(A;;;;;OW)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;AC)(A;;GA;;;利用者SID)S:(ML;;NX;;;LW)`（`crates/chewing_tip_core/src/ipc/named_pipe.rs:51-72`）、azooKey-Windows が `D:(A;;GA;;;AC)(A;;GA;;;RC)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;BU)S:(ML;;NW;;;LW)`（`crates/server/src/lib.rs:80`）。Weasel も `WeaselIPCServer/SecurityAttribute.cpp` で `SDDL_ALL_APP_PACKAGES` と低整合性の SACL を組む。CorvusSKK は設定ファイル `config.xml` にも AC の読み取りを付け、README に「ストアアプリ・Edge で使うには config.xml にアクセス許可が要る」と書く。
- **Source**: https://github.com/nathancorvussolis/corvusskk `imcrvmgr/ConfigMgr.cpp`・`imcrvcnf/ConfigCnf.cpp:66-73`・README「Windows ストアアプリ、Microsoft Edge」；https://github.com/EasyIME/PIME `PIMELauncher/src/acl.rs`；https://github.com/google/mozc `src/base/win32/win_sandbox.cc`・`src/ipc/win32_ipc.cc:458-480`；https://github.com/chewing/windows-chewing-tsf `crates/chewing_tip_core/src/ipc/named_pipe.rs`；https://github.com/fkunn1326/azooKey-Windows `crates/server/src/lib.rs`；https://github.com/rime/weasel `WeaselIPCServer/SecurityAttribute.cpp`
- **Confidence**: high
- **Why it matters here**: 基準 3（ストアアプリで学習・単語登録も同じに動く）をサーバ方式で満たすための具体的な許可の形が、C++・Rust の両方で複数の現役実装にある。azooKey は BU（全利用者）を許しパイプ名も利用者ごとでない点が他と違い、真似るべきでない例。

## Finding: Microsoft の IME 要件は AppContainer 間のデータ共有に「web サービス」を勧め、回避は malware 扱いされうると書くが、主要 IME はローカルのパイプと ACL で共有している

- **Claim**: 「Input Method Editor (IME) requirements」（updated_at 2026-10-02）は、IME は読み込まれたアプリと同じ app container の制約を受け、読み取り専用の辞書は Program Files か Windows の下に置くか ACL を明示的に操作して許可すること、プロセス間の共有は「Use a web service to share data between apps」、そして「If you try to circumvent app container security rules, your IME may be treated as malware and blocked」と書く。一方 CorvusSKK・mozc・PIME・Weasel・chewing は上のとおり AC を許したローカルの名前付きパイプや ACL 付きのファイルで共有している。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements（「IME must work in app container」の節）
- **Confidence**: medium
- **Why it matters here**: 公式文書と実装の慣行が食い違う点を decide に渡す。AC への ACL 付与は Google（mozc）・Microsoft 以外の大手実装が長年使っており実害の報告は見つけていないが、規約上の位置づけは「明示的な ACL 操作」として許される範囲か「回避」かが文書からは確定しない（confidence を medium にした理由）。

## Finding: mozc は TIP を4種（32・64・ARM64・ARM64X）作り、変換サーバと候補ウィンドウの描画プロセスを別にし、サーバ自体を低整合性で動かす

- **Claim**: mozc（C++、BSD-3-Clause 相当の `LICENSE`、2026-12-01 更新）は `docs/design_doc/mozc_ipc.md` で「converter」プロセスと「renderer」プロセスから成り、IPC は「EVERY key events」で一発呼び出し（接続を保たない）、IPC 名は利用者専用で乗っ取りに強くすると定める。インストーラ（WiX、`src/win32/installer/installer_oss_64bit.wxs`）は `mozc_tip32.dll`・`mozc_tip64.dll`・`mozc_tip64arm.dll`・`mozc_tip64x.dll` と 64 ビットの `mozc_server.exe`・`mozc_renderer.exe`・`mozc_broker.exe` を入れ、HKLM の Run に `mozc_broker.exe --mode=prelaunch_processes` を書いてログオン時にサーバとレンダラを先に起こす。TIP 側からサーバを起こすときは `INTEGRITY_LEVEL_LOW`・制限トークン・ロックダウンしたジョブで起動し（`src/client/server_launcher.cc:129-146`）、利用者プロファイルは `LocalLow` に置く（`src/base/win32/win_util.cc:104-132`）。CI は `windows-2025` と `windows-11-arm` で bazelisk build、x64 で `bazelisk test ...`。
- **Source**: https://github.com/google/mozc `docs/design_doc/mozc_ipc.md`・`src/win32/installer/installer_oss_64bit.wxs:246-291,368-382`・`src/client/server_launcher.cc`・`src/base/win32/win_util.cc`・`src/renderer/win32/`（`candidate_window.cc` ほか）・`.github/workflows/windows.yaml`
- **Confidence**: high
- **Why it matters here**: 32 ビットのアプリは 32 ビットの TIP が 64 ビットのサーバとパイプで話すだけでよく、エンジン（libsekka）を 32 ビットでビルドしなくて済む可能性を示す。サーバを低整合性で動かしてストアアプリと同じ側に置く、という別解もある（ただしデータは LocalLow に限られる）。

## Finding: windows-chewing-tsf は「Rust の DLL だけ」に戻し、別プロセスの UI を撤回、ユーザー辞書は各プロセスが持って原子的な rename で書き戻す

- **Claim**: windows-chewing-tsf（Rust、GPL-3.0、26.12.764 が 2026-12-04、最終コミット 2026-12-06）は TIP `tip/`（`crate-type = ["cdylib"]`、`windows` 0.62.2）が libchewing（`chewing = "0.14.0-rc.3"`、Codeberg の git にパッチ）をクレートとして直接リンクする。CHANGELOG 26.11.724 に「revert the change to use separate process (chewing_tip_host.exe) for UI rendering due to various UI layering priviledge issues」とあり、名前付きパイプの IPC コード（`crates/chewing_tip_core/src/ipc/`、varlink 風の `im.chewing.ui.ShowCandidateList`・`im.chewing.tip.OnKeydown` など）は残るが `tip/` からは使われていない（`chewing_tip_core::` の参照は config・shell・update だけ）。libchewing の `Editor::flush` は各プロセスの `user_dict.csv`・`history_dict.bin` を一時ファイルに書いて `fs::rename` で置き換え、ロックもマージもしない（`src/editor/mod.rs:731-792`）。AppContainer のため、TIP は利用者のデータディレクトリに `ALL APPLICATION PACKAGES` の読み書き・削除を、`HKCU\Software\ChewingTextService` に読み取りを付け（`config.rs:190-212`）、MSIX のコンテナ内ではレジストリに書かない（書くと HKCU の私的なコピーができて設定が古くなる、`config.rs:41-55`）。
- **Source**: https://github.com/chewing/windows-chewing-tsf `Cargo.toml`・`tip/Cargo.toml`・`CHANGELOG.md`（26.12.764・26.11.724）・`crates/chewing_tip_core/src/config.rs`・`crates/chewing_tip_core/src/ipc/messages.rs`；https://codeberg.org/chewing/libchewing `src/editor/mod.rs`（eb570c4）
- **Confidence**: high
- **Why it matters here**: 前回の調査（12-03）から変わった点。「DLL だけ」でもストアアプリで動かす実例だが、学習の共有は最後に書いたプロセスが勝つ方式で、基準 3 の「学習した語が他のアプリと共有される」を厳密には満たさない。sled は排他ロックなので、この方式をそのまま使うことはできない。別プロセスの候補 UI を撤回した経験は、候補ウィンドウを TIP 内で描く根拠になる。

## Finding: 候補ウィンドウは全実装が自前の Win32 ポップアップで描き、多くは ITfCandidateListUIElement も実装する

- **Claim**: CorvusSKK は `CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE, …)`（`imcrvtip/CandidateWindow.cpp:19`）を Direct2D の DC レンダーターゲットか GDI で描き（`CandidatePaint.cpp:28-75`）、`ITfUIElementMgr::BeginUIElement` を呼ぶ（`CandidateWindow.cpp:245-261`）。MS の SampleIME は `WS_EX_TOPMOST | WS_EX_TOOLWINDOW` のウィンドウを `ExtTextOut` で描く（`CandidateWindow.cpp:99,637-655`）。libIME2（PIME の TSF 側、LGPL-2.1）は `CandidateWindow` が `ITfCandidateListUIElement` を兼ね、`ExtTextOut` で描く（`src/CandidateWindow.h:37`・`.cpp:58,387-396`）。akaza-ime は `WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE` を `TextOutW` で描く（`src/candidate_window.rs:193-201,284`）。mozc は別プロセス `mozc_renderer.exe`（`src/renderer/win32/candidate_window.cc`）、azooKey-Windows は別プロセスの tao＋wry（WebView）（`crates/ui/Cargo.toml`、`uiaccess.rs`）で描く。Microsoft の IME 要件は候補ウィンドウを `ITfContextView::GetWnd`（失敗時は `GetFocus`）の owned window にすること、`EVENT_OBJECT_IME_SHOW/HIDE/CHANGE` を出すこと、UIA の `AutomationId` を `IME_Candidate_Window` にすることを求める。
- **Source**: 上記各リポジトリの該当ファイル；https://github.com/microsoft/Windows-classic-samples `Samples/IME/cpp/SampleIME/CandidateWindow.cpp`（GitHub API で取得）；https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements（Owned window・light dismiss・accessibility の節）
- **Confidence**: high
- **Why it matters here**: 「自前描画か TSF の UI か」は二択でなく、TSF には候補を描く部品が無いので自前で描き、UILess に備えて UIElement を届け出るのが共通形。憲章 III の「fcitx5 のテーマ機構を迂回する独自描画を行ってはならない」は Windows には当てはまらず、CHARTER のとおり憲章で扱いを定める必要がある。別プロセス描画は mozc のように成り立つ例と chewing のように撤回した例が両方ある。

## Finding: TSF の最小構成は ITfTextInputProcessorEx・ITfKeyEventSink・ITfCompositionSink と編集セッションで、表示属性・言語バーなどは足し物

- **Claim**: akaza-ime は `#[implement(ITfTextInputProcessorEx, ITfKeyEventSink)]` と `#[implement(ITfCompositionSink)]` だけで日本語の変換・確定を行う（`src/text_service.rs:52,454`、src は9ファイル）。windows-chewing-tsf は `tip/src/text_service/` に `key_event.rs`・`edit_session.rs`・`display_attribute.rs`・`lang_bar.rs`・`ui_elements/` を持つ。mozc の `src/win32/tip/` は `tip_keyevent_handler`・`tip_edit_session`・`tip_display_attributes`・`tip_lang_bar`・`tip_ui_element_manager`・`tip_reconvert_function`・`tip_surrounding_text` などに分かれ、それぞれに `_test.cc` がある。SampleIME は KeyEventSink・Composition・DisplayAttribute・LanguageBar・Compartment・CandidateListUIPresenter・SearchCandidateProvider をそろえる（ファイル一覧）。Microsoft の要件は Windows アプリ互換の宣言に `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` の登録を、登録には `ITfInputProcessorProfileMgr::RegisterProfile` を（レジストリへの直接書き込みでなく）求める。
- **Source**: https://github.com/akaza-im/akaza-ime `src/text_service.rs`；https://github.com/chewing/windows-chewing-tsf `tip/src/text_service/`；https://github.com/google/mozc `src/win32/tip/`；https://github.com/microsoft/Windows-classic-samples `Samples/IME/cpp/SampleIME/`；https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements
- **Confidence**: high
- **Why it matters here**: 最初の milestone（歩く骨格：Ctrl-J の変換と確定）で作る範囲の目安。表示属性・言語バー・UIElement は後の milestone に回せる。

## Finding: Rust の TSF 実装は windows crate の `#[implement]` が定型で、エンジンが Rust ならクレートを直接リンクしている

- **Claim**: windows-chewing-tsf（`windows` 0.62.2）、akaza-ime（`windows` 0.61、`libakaza` を git 依存で直接、MIT）、azooKey-Windows の TIP `crates/client`（`windows-core` 0.58、cdylib、エンジンは Swift のサーバへ gRPC）、PIME の PIMELauncher（`windows` 0.52、exe）と、Rust 製はいずれも windows crate を使い版は揃っていない。エンジンが Rust の chewing・akaza は C ABI を経ずクレートとして依存する。C++ 側は CorvusSKK（VS 2022・ATL）・mozc（bazel）・PIME の PIMETextService・Weasel（GPL-3.0）。
- **Source**: 各リポジトリの `Cargo.toml`（https://github.com/chewing/windows-chewing-tsf、https://github.com/akaza-im/akaza-ime、https://github.com/fkunn1326/azooKey-Windows `crates/client/Cargo.toml`、https://github.com/EasyIME/PIME `PIMELauncher/Cargo.toml`）；https://github.com/nathancorvussolis/corvusskk README「開発環境」；`gh api repos/rime/weasel`（GPL-3.0）
- **Confidence**: high
- **Why it matters here**: libsekka は `crate-type = ["cdylib","staticlib","rlib"]`（`libsekka/Cargo.toml:15`）なので、Rust で書けば rlib を直接、C++ なら既存の C ABI を使える。CHARTER の「C ABI は足すだけ」「判断を libsekka へ移す」はどちらの言語でも守れるが、Rust なら libsekka のコードと同じツールチェーン（`rust-toolchain.toml`）で済む。windows crate の版は固定して上げ時を決める必要がある。

## Finding: 32 ビット・ARM64 の扱いは「各アーキテクチャの TIP DLL を作り、サーバは 64 ビット1つ」か「全部を各アーキテクチャで作る」かに分かれる

- **Claim**: CorvusSKK は Win32・x64 の imcrvtip/imcrvmgr を両方同梱し、ARM64 では TIP を ARM64EC で作る（`installer.iss:68-99`）。Run に登録する imcrvmgr はネイティブ側1つで、32 ビットの TIP もそれにパイプでつなぐ。mozc は TIP を4種、サーバとレンダラは 64 ビットだけ（WiX）。PIME は x86・x64・ARM64 の TIP と ARM64X の転送 DLL を NSIS で入れる（`installer/installer.nsi:458-476`）。windows-chewing-tsf は Nix で `i686`・`x86_64`・`aarch64-pc-windows-gnullvm` の DLL を作り（`default.nix:31-33`）、`platform/arm64x/` の転送 DLL を使い、「arm64x forwarding DLL を sandboxed applications で動かすには System64Folder/SystemFolder に入れる」と CHANGELOG 26.11.724 に書く。azooKey-Windows は x86 の DLL を `azookey32.dll` として `regserver 32bit` で入れる（`installer/Installer.iss:44`）。akaza-ime は x86_64 だけ。
- **Source**: 上記各リポジトリの installer と CHANGELOG（https://github.com/nathancorvussolis/corvusskk、https://github.com/google/mozc、https://github.com/EasyIME/PIME、https://github.com/chewing/windows-chewing-tsf、https://github.com/fkunn1326/azooKey-Windows、https://github.com/akaza-im/akaza-ime README）
- **Confidence**: high
- **Why it matters here**: 基準 3 の 32 ビットのアプリには 32 ビットの TIP が必須。サーバ方式なら libsekka は 64 ビットだけで済み、DLL だけの方式なら libsekka 自体を i686 でもビルドしテストする必要がある。ARM64 は CHARTER の範囲（Windows 11 / x64）外。

## Finding: インストーラは Inno Setup・NSIS・WiX に分かれ、登録は regsvr32 か専用の登録 exe

- **Claim**: Inno Setup は CorvusSKK（`[Run]` で 32/64 の `regsvr32 /s`、`[UninstallRun]` で `/u`、`AlwaysRestart=yes`、旧 DLL は改名して再起動後に削除）と azooKey-Windows。NSIS は PIME（`build-and-sign.yaml` で makensis、SignPath で署名）。WiX は mozc（MSI）と windows-chewing-tsf（`msi-build.yml` が `windows-latest` で `wix build`、DLL は Linux の Nix で作る）。CorvusSKK はインストールと削除の後に OS の再起動を求める（README）。
- **Source**: https://github.com/nathancorvussolis/corvusskk `installer/installer.iss:50,113-138`・README；https://github.com/EasyIME/PIME `.github/workflows/build-and-sign.yaml`；https://github.com/google/mozc `src/win32/installer/`；https://github.com/chewing/windows-chewing-tsf `.github/workflows/msi-build.yml:23-46`・`ci.yml:42-76`
- **Confidence**: high
- **Why it matters here**: 基準 1（インストーラで入れて削除）と、開発機が NixOS だけという制約に対し、chewing の「DLL は Linux の Nix、MSI は Windows ランナー」という分け方が既にある（stack・pitfalls の判断材料）。

## Finding: CI と自動テストは、どの実装も TSF を通した E2E を持たず、エンジンや部品の単体テストにとどまる

- **Claim**: mozc は `windows-2025` で `bazelisk test ...`（TIP の `tip_candidate_list_test.cc`・`tip_surrounding_text_test.cc` など部品の単体テスト）。PIME は `windows-2025` で `cargo test`（PIMELauncher）と go-backend の `go test`、`tests/` に Python のバックエンドと C++ の小さな単体テスト。windows-chewing-tsf の CI は `ubuntu-latest` の `nix-build` と MSI 作成だけで、Rust の `#[test]` は17件。CorvusSKK は GitHub Actions を持たず、`test/imcrvmgr_test` は辞書管理の負荷テストの exe。azooKey-Windows の CI は `windows-latest` で `cargo make build --release` のみ。
- **Source**: https://github.com/google/mozc `.github/workflows/windows.yaml:193-237`・`src/win32/tip/`；https://github.com/EasyIME/PIME `.github/workflows/ci.yaml`・`build-and-sign.yaml:47`・`tests/`；https://github.com/chewing/windows-chewing-tsf `.github/workflows/`；https://github.com/nathancorvussolis/corvusskk `test/imcrvmgr_test/imcrvmgr_test.cpp`；https://github.com/fkunn1326/azooKey-Windows `.github/workflows/actions.yml`
- **Confidence**: high
- **Why it matters here**: 基準 6（ルート CI の Windows のジョブ）の現実的な上限の参考。TSF の E2E を CI で回す前例は見つからず、判断を libsekka に寄せて Linux と同じテストで守る方針（CHARTER の「判断の libsekka への移設」）の価値が上がる。

## Finding: 取り込みに使えるライセンスは MIT（CorvusSKK・SampleIME・akaza-ime・azooKey-Windows）と BSD（mozc）で、GPL・LGPL のものは考え方の参考にとどめる

- **Claim**: CorvusSKK は MIT（`LICENSE.TXT`）、Windows-classic-samples は MIT（`LICENSE`）、akaza-ime は Cargo の `license = "MIT"`、azooKey-Windows は MIT（`LICENSE`）、mozc は Google の BSD 形式（`LICENSE`「Copyright 2010-2018, Google Inc.」）。windows-chewing-tsf は GPL-3.0（`COPYING.txt`）、Weasel は GPL-3.0、PIME は部分ごとに LGPL 2.0 ほか（`LICENSE.txt`）、libIME2 は LGPL-2.1。
- **Source**: 各リポジトリのライセンスファイル（clone して確認）、`gh api repos/rime/weasel`（GPL-3.0）、`gh api repos/microsoft/Windows-classic-samples/contents/LICENSE`
- **Confidence**: high
- **Why it matters here**: `windows-sekka` は公開ミラーになるので、コードを持ち込むなら MIT/BSD のものに限り、GPL の chewing・Weasel は設計の参考だけにするのが安全（libsekka・fcitx5-sekka のライセンスとの整合は stack/capability-map 側で確認が要る）。

## Assigned questions — answers

- Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。 → 既存例はどちらもある。C++ は CorvusSKK・mozc・PIME（TSF 側）・Weasel・SampleIME、Rust は windows-chewing-tsf・akaza-ime・azooKey-Windows（TIP）・PIMELauncher で、いずれも windows crate の `#[implement]`（版は 0.52〜0.62.2 とばらばら）。エンジンが Rust の chewing・akaza はクレートを直接リンクし C ABI を通さない（https://github.com/chewing/windows-chewing-tsf `Cargo.toml`、https://github.com/akaza-im/akaza-ime `Cargo.toml`）。言語より先に「DLL だけか、DLL＋サーバか」がユーザー辞書の共有を左右し、サーバ方式なら libsekka はサーバ（64 ビット1つ）に入り、TIP はキーと結果を運ぶだけになる（CorvusSKK・mozc）。選択は decide に委ねる。
- TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。 → 最小は `ITfTextInputProcessorEx`＋`ITfKeyEventSink`＋`ITfCompositionSink`＋編集セッション（akaza-ime `src/text_service.rs`）。表示属性・言語バー・Compartment・UIElement・再変換は足し物（mozc `src/win32/tip/`、SampleIME、chewing）。Windows アプリ互換には `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` の登録、登録は `RegisterProfile`（https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements）。参考の優先度: 日本語で構成が近く MIT の CorvusSKK（2026-12-01 リリース、パイプ＋辞書管理プロセス、AC の ACL）、TIP の部品分けとテストが整い BSD の mozc、Rust の書き方は akaza-ime（MIT、最小）と windows-chewing-tsf（GPL、設計の参考のみ）。SampleIME（MIT）は全部品がそろうが 2016-06-23 以降更新が無い（`gh api .../commits?path=Samples/IME`）。PIME は Python/Node のバックエンド向けの枠組みで、Sekka には中間層が余計。
- 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。 → 二択ではない。TSF に候補を描く部品は無く、調べた全実装が自前で描く（TIP 内の `WS_EX_TOOLWINDOW|WS_EX_TOPMOST|WS_EX_NOACTIVATE` のポップアップを GDI か Direct2D で：CorvusSKK・SampleIME・libIME2・akaza-ime・chewing／別プロセス：mozc の `mozc_renderer.exe`、azooKey の WebView）。そのうえで `ITfCandidateListUIElement` を実装して `BeginUIElement` で届け出る（CorvusSKK・libIME2・chewing・SampleIME）。chewing は別プロセス描画を「UI layering priviledge issues」で撤回した（CHANGELOG 26.11.724）。owned window・`EVENT_OBJECT_IME_*`・UIA の `IME_Candidate_Window` は Microsoft の要件。
- ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。 → 既存実装は2系統。(1) 1つのサーバプロセスが辞書を持ち、TIP は名前付きパイプで問い合わせる：CorvusSKK（imcrvmgr、HKLM Run でログオン時に起動＋TIP が mutex を見て起動、利用者ごとのパイプ名）、mozc（converter、broker が先に起動、TIP 起動時は低整合性・制限トークン、データは LocalLow）、PIME（PIMELauncher、HKLM Run）、Weasel、azooKey。パイプの DACL に AC（ALL APPLICATION PACKAGES）と利用者 SID、SACL に低整合性ラベルを付けてストアアプリから接続させ、32 ビットの TIP も同じ 64 ビットのサーバにつなぐ。(2) 各プロセスが自分の複製を持ちファイルで書き戻す：chewing（原子的な rename、ロック・マージなし、データディレクトリに AC の読み書きを付与）、akaza-ime（保存スレッド）。(2) は sled の排他ロックとそのままでは両立せず、学習の共有も最後に書いた側が勝つ。sled を変えない前提なら (1) が既存の作法に合う。なお Microsoft の要件は AppContainer 間の共有に web サービスを勧め、規則の回避は malware 扱いされうると書いており（https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements）、AC への ACL 付与との関係は文書からは確定しない。

## Dead ends

- `git clone` に変数の URL を渡すとガードに止められる — リテラルの URL で個別に clone した。
- mozc の全体 clone — 大きいので `--sparse` で `src/win32`・`src/ipc`・`src/base`・`src/client`・`src/renderer`・`docs` だけ取った。`mozc_renderer.exe.manifest` に `uiAccess` は無かった（別プロセス描画の特権の扱いは未確認）。
- windows-chewing-tsf の `chewing_tip_core::ipc` — 前回は無かった名前付きパイプの IPC があるが、`tip/` からは参照されておらず、現行の構成の根拠にはならない（撤回した別プロセス UI の名残とみられる、推論）。
- azooKey-Windows の学習・辞書登録 — README で未実装（「学習機能」「辞書登録機能」が未チェック）のため、ユーザー辞書共有の参考にならない。
- CorvusSKK の CI — `.github/` が無く、Visual Studio と `installer\_*.cmd` の手作業ビルドだけ。
- fcitx5-windows・vnkey・ajemi・khiin-rs — 前回の調査で見たが今回は開き直していないので、ここでは結論に使わない。
