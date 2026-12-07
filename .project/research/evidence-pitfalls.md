# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。; 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。; インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。; Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。; Windows でのメモリと起動時間の測り方と上限。

## Finding: libsekka のロック待ちの判定は Windows では効かず、既存の2つの回帰テストは Windows の CI で落ちる

- **Claim**: `is_lock_contention`（`libsekka/src/dictionary/user_dict.rs:205-213`）は sled のエラー文が `could not acquire lock on` で始まり、かつ `WouldBlock` を含むときだけ真になる。sled 0.34.7 の `try_lock`（`config.rs:579-607`）は fs2 のエラーを `{:?}` で文に埋める。fs2 0.4.3 の Windows 実装（`src/windows.rs`）は `LockFileEx(LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY)` の失敗を `Error::last_os_error()`（ERROR_LOCK_VIOLATION = 33）で返す。Rust 1.100.1 の std の `decode_error_kind`（`std/src/sys/io/error/windows.rs`）には 33 の対応が無く、`Uncategorized` になる。したがって Windows では Debug 表現に `WouldBlock` が出ず、`open_sled_waiting_for_lock` は待たずに即座に失敗を返す。同じ判定に頼る単体テスト `open_waits_for_a_lock_that_another_handle_releases_soon` と `open_gives_up_after_the_wait_limit_when_the_lock_is_kept`（`user_dict.rs:1594-1660`、`cfg` による除外なし）は Windows では失敗する。前回の調査（M014 時点）は「効かない可能性がある（未検証）」としていたが、今回はソースの読み合わせで確かめた（実行はしていない）。
- **Source**: `libsekka/src/dictionary/user_dict.rs:157-213,1594-1660`（HEAD 95da0ed）; `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sled-0.34.7/src/config.rs:579-607`; 同 `fs2-0.4.3/src/windows.rs`（`try_lock_exclusive`・`lock_file`・`lock_error`）; `/nix/store/lhg83b3a9qcnygvv0v2qd5w6yilcqwa4-rust-1.100.1/lib/rustlib/src/rust/library/std/src/sys/io/error/windows.rs:16-70`
- **Confidence**: high
- **Why it matters here**: CHARTER の「ルート CI に Windows のジョブ」（基準 6）で libsekka の `cargo test` を Windows で回すと最初に赤になる箇所。判定の修正（`raw_os_error() == Some(33)` も競合と見るなど）を、libsekka の Windows 対応の milestone に入れる必要がある。

## Finding: TIP の DLL ごとにユーザー辞書を開くと、2つ目以降のアプリのプロセスでは学習と単語登録が黙って効かなくなる

- **Claim**: TSF は「When an app starts, TSF loads the IME DLL ... into the app process」と書き、IME はアプリごとのプロセスに読み込まれる。libsekka のユーザー辞書は sled の排他ファイルロック（上の Finding）なので、メモ帳と Edge を同時に開くと後のプロセスの `sekka_user_dict_new` は失敗する。さらに 64 ビット Windows では 32 ビット版と 64 ビット版のテキストサービスが同時に動きうり、MS は「coordination for access shared objects should be designed into the text service」と、共有物の調停をテキストサービスの責任としている。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements（2026-10-02 更新、「IME must be compatible with Windows apps」）; https://learn.microsoft.com/en-us/windows/win32/tsf/64-bit-platform-considerations（「Side-by-Side Installation of 64-Bit and 32-Bit Text Services」）; `libsekka/src/dictionary/user_dict.rs:166-196`
- **Confidence**: high
- **Why it matters here**: 基準 3「単語登録・学習した語が他のアプリと共有される」を、DLL の中で sled を直接開く構成では満たせない。ユーザー辞書を1つのプロセスに集める（辞書管理プロセス）か、保存方式を変えるかの判断が program の最初の方で要る。

## Finding: ストアアプリ（AppContainer）の中の IME は %APPDATA% のユーザー辞書を既定では読み書きできず、MS はプロセス間の共有に「web service」を勧め、回避は malware 扱いと書く

- **Claim**: MS の IME 要件は、AppContainer に読み込まれた IME は「subject to the same app container restrictions as the app」とし、読み取り専用の辞書は Program Files か Windows の下に置くか、それ以外なら ACL で AppContainer からの読み取りを明示的に許すよう書く。「Sharing information between processes」については「Use a web service to share data between apps」と書き、「If you try to circumvent app container security rules, your IME may be treated as malware and blocked」と警告する。MS の AppContainer の文書は、AppContainer は Low 整合性で動き、アクセスはユーザー SID 側と AppContainer SID 側の DACL の両方で許されたものの積集合になると書く。前回の調査と同じ内容が、2026-10 更新の現行の文書でも変わっていない。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements（「IME must work in app container」）; https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer（「AppContainer overview」）
- **Confidence**: high
- **Why it matters here**: CHARTER の「ユーザー辞書などの置き場所を `%APPDATA%` にする」は、ストアアプリから使う基準 3 と、そのままでは両立しない。MS の推奨（web service）は Sekka の「すべての処理はローカルで完結する」（憲章 IV）と合わないため、次の Finding の先例（辞書管理プロセス＋ACL 付きの名前付きパイプ）と、MS の警告との兼ね合いを decide で量る必要がある（両資料は矛盾として併記する）。

## Finding: CorvusSKK はユーザー辞書を辞書管理プロセスに持たせ、AppContainer と Low 整合性から接続できる名前付きパイプと、DLL・設定ファイルへの ACL で動かしている

- **Claim**: CorvusSKK の README は、ユーザー辞書を「ログオンユーザー権限で動作している辞書管理プロセス (imcrvmgr.exe)」が起動時にメモリに読み、`%APPDATA%\CorvusSKK` に保存すると書く。`imcrvmgr/ConfigMgr.cpp:194-199` はカーネルオブジェクト（パイプ・ミューテックス）の SDDL を `D:(A;;GA;;;AC)(A;;GA;;;RC)(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;<User SID>)S:(ML;;NW;;;LW)` と組む（AC = ALL APPLICATION PACKAGES、`ML;;NW;;;LW` = Low の必須ラベル）。パイプ名は `\\.\pipe\` ＋ユーザーごとの UUID（`common/common.h`、`imcrvtip/ConfigTip.cpp`）。TIP 側は `WaitNamedPipeW`／`CreateFileW` で接続し（`imcrvtip/KeyHandlerDictionary.cpp:5-35`）、ミューテックスが無ければ TIP の DLL と同じフォルダの `imcrvmgr.exe` を `CreateProcessW` で起こす（同 `:286-296`、`common/common.cpp:335-375`）。ビルド後に TIP の DLL へ `icacls ... /grant *S-1-15-2-1:RX`（`imcrvtip/imcrvtip.vcxproj`）、設定ファイルへ `*S-1-15-2-1:R`（`installer/installer.vcxproj`）を付け、README は「Windows ストアアプリ、Microsoft Edge 等で使用するには、設定ファイル (config.xml) にアクセス許可を付加させる必要があります」と書く。
- **Source**: `gh api repos/nathancorvussolis/corvusskk/contents/README.md`（155〜195行、57〜59行）; 同 `imcrvmgr/ConfigMgr.cpp`; 同 `imcrvtip/KeyHandlerDictionary.cpp`; 同 `common/common.cpp`; `gh search code --repo nathancorvussolis/corvusskk "S-1-15-2-1"`
- **Confidence**: high
- **Why it matters here**: 32 ビット・64 ビット・ストアアプリの3者でユーザー辞書を共有する（基準 3）方法の、同じ日本語 IME での実例。sled はこの形なら辞書管理プロセスの1プロセスだけが開くので、ロックの問題も消える。ただし辞書管理プロセスを最初にストアアプリの中の TIP が起こした場合、子プロセスは親のトークン（AppContainer）を受け継ぐ見込みで `%APPDATA%` に書けない（下の Dead ends のとおり一次資料では確かめられなかった、推論）。起動の経路（ログオン時の起動・設定ツールからの起動など）を設計で決める必要がある。

## Finding: AppContainer からの接続を許すには ALL APPLICATION PACKAGES を DACL に入れる。LPAC はそれでも足りない

- **Claim**: MS は「To allow all AppContainers to access a resource, add the ALL APPLICATION PACKAGES SID to the ACL for that resource」と書く。MS の AppContainer の文書は、LPAC（Less Privileged AppContainer）は ALL APPLICATION PACKAGES から外れ（`PROCESS_CREATION_ALL_APPLICATION_PACKAGES_OPT_OUT`）、通常の AppContainer が使える資源にも個別の capability が要ると書く。パッケージアプリが自分で作る名前付きパイプは `\\.\pipe\LOCAL\` 付きの名前にするという記述もある（MS の sharing named objects、検索の要約で確認）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer（「Launching the AppContainer (or LPAC)」）; https://learn.microsoft.com/en-us/WINDOWS/APPS/develop/communication/sharing-named-objects（検索結果の要約のみ、本文は未読）
- **Confidence**: medium
- **Why it matters here**: 辞書管理プロセス方式でも、パイプ・マスター辞書・設定ファイル・DLL の ACL に S-1-15-2-1 を入れる作業が要る。LPAC で動くアプリ（あれば）では動かない可能性があり、基準 3 のアプリ選定では通常の AppContainer のアプリを選ぶのが安全。

## Finding: 32 ビットのアプリには、同じファイル名・同じ CLSID の 32 ビット版 DLL を Program Files (x86) に置いて別に登録する必要があり、無いと黙って失敗する

- **Claim**: MS は「a DLL built for use in 32-bit environments cannot be used by 64-bit applications, and vice versa」「WOW64 does not mitigate this」とし、32 ビット版と 64 ビット版のテキストサービスは同じ CLSID で各々登録（32 ビット版は `HKEY_CLASS_ROOT\Wow6432Node\CLSID` へリダイレクト）、同じファイル名、32 ビット版は Program Files (x86)、64 ビット版は Program Files の下に置くと書く。片方だけのときは「the load fails silently」「No warning dialog or message displays」。MSI でないなら 64 ビットのインストーラを強く推し、`%WINDIR%\IME` には置かないよう書く。sled 0.34.7 は `target_pointer_width = "32"` 用の定数（`pagecache/constants.rs:40`、`MAX_PID_BITS = 32`）を持ち、32 ビットの経路はソース上ある。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/tsf/64-bit-platform-considerations; `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sled-0.34.7/src/pagecache/constants.rs:33-41`
- **Confidence**: high
- **Why it matters here**: 基準 3 の 32 ビットのアプリのために、libsekka と Windows 側の層を i686-pc-windows-msvc でもビルド・テスト・同梱する必要があり、CI のジョブとインストーラの作業が倍になる。sled・memmap2 を i686 で実際にビルドして試した記録は無い（未検証）。

## Finding: 基準 3 の 32 ビットのアプリとして SysWOW64 のメモ帳は使えず、Notepad++ の 32 ビット版が公式に配られている

- **Claim**: Windows 11 24H2 では `C:\Windows\SysWOW64\notepad.exe`（32 ビット）がファイルとしては残るが、明示的なパスで起動しても Store 版のメモ帳に置き換わるという報告がある（oofhours.com、非公式）。Wine の開発者も同じ理由で 32 ビットのテストを `msinfo32.exe` に切り替えたと報告されている（検索の要約のみ、原文は 404 で読めず）。一方 Notepad++ は最新版 8.9.9.1 で「Download 32-bit x86」の節に `npp.8.9.9.1.Installer.exe` と `npp.8.9.9.1.portable.zip` を公式に配っており、Office の無いクリーンな Windows 11 x64 の VM に入れられる。
- **Source**: https://oofhours.com/?p=6560; https://notepad-plus-plus.org/downloads/v8.9.9.1/
- **Confidence**: medium
- **Why it matters here**: 基準 3 の「32 ビットのアプリ1つ」の候補。Notepad++（Scintilla）は IME を IMM32 経由で扱うので、TSF の IME が IMM32 互換の層を通して動くことも併せて確かめることになる（推論）。もう一つの道は、自前の 32 ビットのテスト用ホスト（標準の EDIT／RichEdit を持つ小さな Win32 アプリ）を CI と VM の両方で使うこと。確かめるときはタスクマネージャの「プラットフォーム」列か Process Explorer で 32 ビットであることを記録する。

## Finding: 基準 3 のストアアプリ（AppContainer）は、電卓は AppContainer だが文字入力の場が乏しく、Store 版のメモ帳と Edge は AppContainer ではない見込み

- **Claim**: microsoft/calculator の `src/Calculator/Package.appxmanifest` は `TargetDeviceFamily Name="Windows.Universal"`・`EntryPoint="Calculator.App"` の UWP で、capability は `internetClient` と `appLicensing` だけ（`runFullTrust` が無い）なので AppContainer で動く。MS は「UWP applications run in app containers」と書く。一方 Store 版のメモ帳は `runFullTrust` を持つ full trust の MSIX という第三者の記述があり（Delinea、非公式）、AppContainer ではない見込み。Edge（Chromium）は TSF を browser プロセス側で扱う設計（MS Edge の TSF1 explainer）で、browser プロセスは AppContainer ではない。MS の事前インストールの Store アプリの一覧（ポリシーで消せる対象）には MicrosoftStickyNotes・WindowsFeedbackHub・Todo・WindowsCalculator・WindowsNotepad などがある。
- **Source**: `gh api repos/microsoft/calculator/contents/src/Calculator/Package.appxmanifest`; https://learn.microsoft.com/windows/security/book/application-security-application-isolation（検索の要約）; https://support.microsoft.com/en-us/servicing/os/windows/docs/2025/08/policy-based-removal-of-pre-installed-microsoft-store-apps; https://microsoftedge.github.io/MSEdgeExplainers/TSF1/explainer.html（検索の要約）
- **Confidence**: medium
- **Why it matters here**: メモ帳と Edge では AppContainer の条件（ACL・パイプ）を一度も踏まずに基準 2 が通ってしまうので、基準 3 は AppContainer のアプリを別に選ぶ必要がある。文字を自由に打てる事前インストールの UWP（付箋＝Sticky Notes、フィードバック Hub の検索欄、Microsoft Store の検索欄など）が候補だが、どれが VM で AppContainer かは確かめていない。VM で Process Explorer の Integrity 列が「AppContainer」であること、または `Get-AppxPackage` の manifest に `runFullTrust` が無いことを記録して選ぶのが確実。

## Finding: 自前のテスト用ホストを AppContainer の中で起動でき、ストアアプリの条件を CI でも試せる

- **Claim**: MS は `CreateAppContainerProfile` で AppContainer を作り、`STARTUPINFOEX` の属性に `PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES` を入れて `CreateProcess` すれば、任意の実行ファイルを AppContainer（LPAC も可）で起動できると、コード例つきで書く。プロファイルの `LOCALAPPDATA`・`TEMP` は `...\Packages\<名前>\AC` に振り替わる。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer
- **Confidence**: high
- **Why it matters here**: 基準 3 のストアアプリの条件（TIP の DLL・マスター辞書・設定・パイプの ACL）を、手確認の VM だけでなく、自前のテスト用ホストを AppContainer で起動する形で GitHub Actions の Windows ランナーでも回帰テストにできる。TSF がその AppContainer のプロセスに TIP を読み込むかはランナーで試すまで分からない（未検証）。

## Finding: IME は署名が求められ、未署名だと SmartScreen の警告が出る。日本の個人は MS の Artifact Signing を使えず、無料の SignPath Foundation には「既に公開済み」の条件がある

- **Claim**: MS の第三者 IME の文書は「Third-party IMEs must be digitally signed」「All third-party IMEs must be digitally signed in order to be installed onto the Windows 8 system as an IME」とし、未署名ならダウンロード時に SmartScreen の警告が出るが「users can choose whether to delete the file or ignore the warning and run the downloaded program」、悪質な IME は Windows Defender が取り除くと書く。署名が無いと登録自体を拒むという技術的な強制の記述は見つからなかった。MS の Artifact Signing（旧 Trusted Signing）の現行のクイックスタート（2026-11-20 更新）は「Public Trust certificates are available to organizations in ... Japan ...」「Individual developers must be located in the United States or Canada」と書く（前回は非公式の Q&A だけだったが、今回は公式の文書で確かめた。組織なら日本も対象に加わっている）。SignPath Foundation の無料の OSS 向け署名は、OSI 承認ライセンスで商用の二重ライセンスが無いこと、検証可能なビルド、全員の MFA、リリースごとの手動承認に加え「The project must already be released in the form that should be signed」を条件にする。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/w8cookbook/third-party-input-method-editors（「IME digital signature」）; https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart（Prerequisites の Note）; https://signpath.org/terms
- **Confidence**: high
- **Why it matters here**: 基準 1（インストーラから入れて削除できる）は未署名でも警告を越えれば満たせる見込みだが、公開リリース（基準 5）の利用者体験に効く。SignPath は「既に公開済み」が条件なので、最初のリリースは未署名で出し、後から申し込む順になる可能性が高い。署名の有無は decide とユーザーの判断。

## Finding: Chromium（Edge）は Microsoft・Google の署名の無いモジュールを第三者とみなすが、登録済みの IME は今のところ読み込みを許している

- **Claim**: Chromium の第三者開発者向けの方針は「Any module that is not signed by Microsoft or Google is considered to be third party software」とし、原則として第三者のコードを Chrome のアドレス空間から締め出すが、「Currenty Chrome will allow registered IME modules to inject」と IME を例外にし、「Eventually IMM32 will be deprecated, and these modules will no longer be allowed to inject」と書く（TSF へ移る方向）。
- **Source**: https://chromium.org/Home/third-party-developers
- **Confidence**: medium
- **Why it matters here**: 基準 2 の Edge で、正しく TSF の TIP として登録した DLL は読み込まれる見込み。Edge 固有の方針の文書は見つけておらず、VM での手確認が前提になる。

## Finding: GitHub のホスト型 windows-latest のランナーは対話デスクトップを持ち、TSF のキー入力は SendInput を使わずテスト用ホストから流し込める

- **Claim**: actions/runner-images の issue #14049 は、WinForms のフォームが前面になるかを見るスクリプトが「This *does* work on `windows-latest`; it doesn't work on `windows-11-arm`」と報告し、保守者は両方とも「`UserInteractive=True`, it's on the interactive window station (`WinSta0`)」で、違いは前面（`SetForegroundWindow`）だけだと答えた（2026-08-07 close）。#14069 は windows-11-arm で初回のプライバシー設定の画面が前面を奪い GUI テストが落ちると報告する。別に、TSF の `ITfKeystrokeMgr::KeyDown`／`TestKeyDown` はアプリ側が VK と lParam を渡してテキストサービスの `ITfKeyEventSink::OnKeyDown` を呼ばせる API で、`ITfInputProcessorProfileMgr::ActivateProfile` の `TF_IPPMF_FORPROCESS` はプロセス内の全スレッドでプロファイルを有効にできる。PIME・CorvusSKK に TSF を通した CI の E2E は前回同様見つかっていない（今回は再検索していない）。
- **Source**: https://github.com/actions/runner-images/issues/14049; https://github.com/actions/runner-images/issues/14069; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-keydown; https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfinputprocessorprofilemgr-activateprofile; https://learn.microsoft.com/en-us/WINDOWS/APPS/dev-tools/winapp-cli/ui-automation（SendInput 系は「unlocked, interactive desktop」と前面のウィンドウが要る）
- **Confidence**: medium
- **Why it matters here**: 基準 6（Windows の CI ジョブ）で、(a) libsekka の `cargo test`、(b) Windows 側の層の単体テスト、(c) 自前のテスト用ホストが TIP を `ActivateProfile(TF_IPPMF_FORPROCESS)` で有効にして `ITfKeystrokeMgr::KeyDown` で打鍵表を流し、composition と確定文字列を検証する E2E、の3段が現実的。(c) は x64 のランナーで、32 ビット版と AppContainer 版のホストも同じ形で回せる見込み。修飾キーの状態を `GetKeyState` で読む実装だと KeyDown の流し込みには反映されない可能性がある（推論）。実行して確かめたものはまだ無い。

## Finding: libsekka の C ABI は全関数がパニックを捕まえているが、SEH 例外・別の std の混在・背景スレッドはホストのアプリごと落としうる

- **Claim**: `libsekka/src/capi.rs`（8805 行）の `extern "C" fn` を一つずつ走査すると、`catch_unwind` を持たないのは `sekka_get_version`（静的文字列を返すだけ）と `sekka_file_dict_new`（`sekka_file_dict_new_with_error` に委ねる）の2つだけで、他は全部 `catch_unwind` で包む。Rust の言語仕様は、外部の例外（C++ 例外など）を `catch_unwind` で受けたときは中止か `Err` かが未規定で、「Rust code compiled or linked with a different instance of the Rust standard library counts as a "foreign exception"」と書く。Cargo.toml に `[profile]` の `panic` 設定は無い（既定の unwind）。
- **Source**: `libsekka/src/capi.rs`（awk で `extern "C" fn` ごとに `catch_unwind` の有無を確認、HEAD 95da0ed）; `libsekka/Cargo.toml`; https://doc.rust-lang.org/reference/panic.html（「Unwinding across FFI boundaries」）
- **Confidence**: high
- **Why it matters here**: Windows では IME の失敗がメモ帳・Edge・ストアアプリそのものを落とす（Linux では fcitx5 だけ）。Windows 側の層を Rust で書いて libsekka を別の cdylib（別の std）として読む構成にすると、パニックの受け渡しが「foreign exception」になる。libsekka を rlib／staticlib として TIP の DLL に一体でリンクするか、C ABI の境界で必ず止めるかを決める材料になる。

## Finding: sled は利用者のプロセスに背景スレッドを立てるので、TIP の DLL の中で開くと DLL の解放とプロセス終了で壊れうる

- **Claim**: sled 0.34.7 は I/O のスレッドプールを持ち（`threadpool.rs:18-22`、Windows では `MAX_THREADS = 16`）、libsekka の `user_dict.rs` のコメントも「sled's I/O thread pool can keep one [reference] for a short while after `Db` is dropped」と書く。MS の DLL の指針は、DllMain でスレッドの同期・生成をしないこと、DLL の解放時にスレッドが残っていると「the threads may crash」、プロセス終了時は「all the process's threads have been forcibly cleaned up」なので「Persistent state that needs to be saved must be flushed to permanent storage」と書く。
- **Source**: `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sled-0.34.7/src/threadpool.rs:10-30`; `libsekka/src/dictionary/user_dict.rs:166-176`; https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-best-practices
- **Confidence**: medium
- **Why it matters here**: ユーザー辞書を TIP の DLL の中で開く構成では、`DllCanUnloadNow` での解放やアプリ終了の瞬間に、他人のアプリを落とす・最後の学習を失う危険がある。辞書管理プロセスに sled を閉じ込めれば、この危険も上の排他ロックと一緒に避けられる（推論）。

## Finding: 使用中の IME の DLL とマスター辞書はその場で上書きできず、更新・削除は再起動前提になりやすい

- **Claim**: `MoveFileEx` の `MOVEFILE_DELAY_UNTIL_REBOOT` は「can be used only if the process is in the context of a user who belongs to the administrators group or the LocalSystem account」で、`HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\PendingFileRenameOperations` に記録され再起動時に実行される。CorvusSKK の README は「インストールやアップデートの後はOSを再起動する必要があります」「アンインストールの後はOSを再起動する必要があります」と書き、インストーラは Inno Setup 7.1.1、署名は `installer_sign.cmd <SHA-1> <URL>`（RFC-3161 のタイムスタンプ）と VirusTotal の検査を手順に持つ。libsekka のマスター辞書は辞書の寿命いっぱい mmap される（`immutable_dict.rs`、前回の調査で確認、今回は再読していない）。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw; `gh api repos/nathancorvussolis/corvusskk/contents/README.md`（24・52・906・919〜931行）
- **Confidence**: high
- **Why it matters here**: 基準 1（入れて、削除もできる）の確かめ方に「再起動を挟んでファイルが消える」ことを含める必要がある。インストーラ方式（MSI・WiX・Inno Setup）の比較そのものは stack の担当。MS は登録に `ITfInputProcessorProfileMgr::RegisterProfile` を使い「Don't write registry entries directly」、すぐ使うなら `InstallLayoutOrTip` と書く（IME 要件の「IME installation」）。

## Finding: Windows のメモリは Working Set と Private Bytes を分けて測り、辞書の mmap はプロセスごとの Working Set に数えられるが物理ページは共有される

- **Claim**: MS は Working Set を「the set of pages in the virtual address space of the process that are currently resident in physical memory」とし、`GetProcessMemoryInfo` の `PROCESS_MEMORY_COUNTERS_EX.WorkingSetSize`（タスクマネージャの Working Set）、`PrivateUsage`（性能カウンタ Private Bytes、タスクマネージャの Commit Size）、性能カウンタ「Working Set - Private」（Private Working Set）を対応づける。ソフトページフォールトは「The page is in the working set of some other process」でも起き、共有ページは一方の Working Set から外しても他方に影響しない。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/memory/working-set; https://learn.microsoft.com/en-us/windows/win32/memory/memory-performance-information; `.specify/memory/constitution.md`（原則 IV の 45MB の内訳）; `e2e/test_rss_budget.py`（記録専用）
- **Confidence**: high
- **Why it matters here**: 憲章 IV の「VmRSS の差」に最も近い Windows の指標は、同じテスト用ホストで Sekka 有り／無しの `WorkingSetSize` の差で、anonymous 分は `PrivateUsage` の差で別に見られる。Linux（fcitx5 デーモン1つ）と違い、TIP はアプリごとに読み込まれるので、libsekka の anonymous 分（ユーザー辞書の索引など）はアプリの数だけ重なる。辞書管理プロセス方式ならユーザー辞書の分はそのプロセス1つに集まる（推論）。

## Finding: Windows の起動時間は「各アプリで TIP が有効になるまで」になり、Linux の E2E の差分方式がそのまま参考になる

- **Claim**: Linux の `e2e/test_startup_timing.py` は、(1) `OnDemand=True` で辞書の mmap が fcitx5 の起動経路に乗らないことを `/proc/<pid>/maps` で構造として固定し、(2) 初回アクティベートの時間は記録だけ、(3) 合否は絶対値でなく Sekka 有り無しの差（D-119、マシン性能に依存する絶対閾値を置かない）で取る。`e2e/test_latency.py` は Ctrl-J から preedit 更新までを 23 回測り、先頭 3 回を捨てて中央値と最大値が 100ms 未満かで判定する。Windows では TIP がアプリごとに読み込まれ（上の Finding）、`ITfTextInputProcessor::Activate` がアプリごとの「起動」に当たる。Windows 向けの公式の上限の数値は見つからなかった。
- **Source**: `e2e/test_startup_timing.py:1-20`; `e2e/test_latency.py:1-30`; https://learn.microsoft.com/en-us/windows/apps/design/input/input-method-editor-requirements
- **Confidence**: medium
- **Why it matters here**: 憲章 IV の 200ms（起動）と 100ms（エンドツーエンド）を Windows に当てはめるなら、自前のテスト用ホストで「Activate の所要時間（辞書の遅延ロードの有無を含む）」と「KeyDown(Ctrl-J) から composition 更新まで」を QueryPerformanceCounter で測る形が、Linux の測り方（差分・ウォームアップを捨てる）と揃う。上限の数値は decide とユーザーの判断。

## Assigned questions — answers

- ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。 → TIP の DLL ごとに sled を開く構成は成り立たない。2つ目のプロセスでロックが取れず、Windows では libsekka のロック待ちの判定も効かない（ERROR_LOCK_VIOLATION = 33 が `Uncategorized` になる。`user_dict.rs:205`・fs2 `windows.rs`・std `error/windows.rs`）。32/64 ビットの同時利用の調停はテキストサービスの責任（64-bit considerations）。ストアアプリからは `%APPDATA%` を既定では使えない（IME 要件）。先例は CorvusSKK で、ログオンユーザー権限の辞書管理プロセスがユーザー辞書を持ち、`D:(A;;GA;;;AC)...S:(ML;;NW;;;LW)` の名前付きパイプで 32/64 ビット・AppContainer の TIP から受ける（`imcrvmgr/ConfigMgr.cpp:194-199`）。MS は「Use a web service」と勧め、AppContainer の規則の回避は malware 扱いと警告しており、先例と矛盾する（両方を decide に渡す）。辞書管理プロセスをストアアプリの中から起こすと AppContainer を受け継ぐ見込みで、起動の経路を設計で決める必要がある（未検証）。
- 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。 → 32 ビット: 同じファイル名・同じ CLSID の 32 ビット版 DLL を Program Files (x86) に置いて別に登録。無いと黙って失敗する（64-bit considerations）。ストアアプリ: TSF の実装、`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` の登録、読むファイルは Program Files／Windows の下に置くか ACL で AppContainer に許可（IME 要件）。CorvusSKK は DLL に `*S-1-15-2-1:RX`、設定に `*S-1-15-2-1:R` を付ける。LPAC は ALL APPLICATION PACKAGES では足りない（Launch an AppContainer）。アプリの選定: 32 ビットは Notepad++ 8.9.9.1 の 32-bit x86 版（公式配布）。SysWOW64 のメモ帳は Store 版に置き換わるため不可（oofhours、非公式）。ストアアプリは、AppContainer であることを VM の Process Explorer で確かめた事前インストールの UWP（付箋・フィードバック Hub・Microsoft Store の検索欄などが候補）。電卓は AppContainer（manifest に runFullTrust が無い）だが文字入力の場が乏しい。Store 版のメモ帳と Edge は AppContainer ではない見込みで、基準 3 の代わりにならない。CI では自前のテスト用ホストを AppContainer で起動して補える（`CreateAppContainerProfile`）。
- インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。 → 方式: MS は InstallShield の例と、`RegisterProfile` での登録（レジストリ直書き禁止）、すぐ使うなら `InstallLayoutOrTip` を示す（IME 要件）。MSI なら `ProgramFilesFolder`／`ProgramFiles64Folder`、MSI でないなら 64 ビットのインストーラを推す（64-bit considerations）。CorvusSKK は Inno Setup 7.1.1 で、インストール・更新・削除のたびに再起動を求める。使用中のファイルの置き換えは `MOVEFILE_DELAY_UNTIL_REBOOT`（管理者のみ）。MSI・WiX と Inno Setup の比較は stack の担当。署名: MS は「must be digitally signed」とし、未署名は SmartScreen の警告になるが、警告を越えて実行できると書き、登録を技術的に拒む記述は見つからなかった。Artifact Signing は日本の個人が対象外（組織なら日本も対象、公式クイックスタート）。SignPath Foundation は無料だが「既に公開済み」などが条件。
- Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。 → windows-latest（x64）は対話デスクトップ（WinSta0、UserInteractive=True）を持ち、フォームが前面になることが報告されている（runner-images #14049）。windows-11-arm は初回設定の画面が前面を奪う（#14069）。SendInput を使わず、テスト用ホストが `ActivateProfile(TF_IPPMF_FORPROCESS)` で TIP を有効にし、`ITfKeystrokeMgr::KeyDown` で打鍵を流して composition と確定を確かめる形が API 上できる。同じホストの 32 ビット版と AppContainer 版で基準 3 の条件も CI で回せる見込み。実際にランナーで動かした例は見つからず、未検証。メモ帳・Edge・Notepad++・ストアアプリは VM の手確認になる。
- Windows でのメモリと起動時間の測り方と上限。 → メモリ: テスト用ホストで Sekka 有り／無しの `GetProcessMemoryInfo` の `WorkingSetSize` の差（VmRSS に相当、共有の file-backed を含む）と `PrivateUsage` の差（anonymous に近い）。辞書の mmap は物理ページを共有するが、アプリごとの Working Set に数えられ、anonymous 分はアプリの数だけ重なる（working-set、memory-performance-information）。起動時間と遅延: Linux の `test_startup_timing.py`（差分で判定・絶対閾値なし）と `test_latency.py`（ウォームアップを捨てて中央値と最大値）に揃え、テスト用ホストで Activate と Ctrl-J→composition 更新を測る。上限: Windows 向けの公式の数値は no reliable source found。憲章 IV の 45MB・200ms・100ms を同じ対応で当てはめるかは decide とユーザーの判断。

## Dead ends

- AppContainer のプロセスが `CreateProcess` で起こした子プロセスが AppContainer のトークンを受け継ぐことを明記した MS の一次資料 — 検索で見つからず（継承の文書はトークンを挙げていない）。推論のまま。
- Wine の開発者が SysWOW64 のメモ帳をやめて `msinfo32.exe` に替えたという投稿の原文 — list.winehq.org の URL が 404 で読めず、検索の要約だけ。
- Store 版のメモ帳の AppxManifest（runFullTrust の有無）の MS の一次資料 — 見つからず。第三者（Delinea）の記述のみ。VM で `Get-AppxPackage Microsoft.WindowsNotepad` の manifest を見るのが確かめ方。
- 付箋・フィードバック Hub・Microsoft Store が AppContainer で動くことの一次資料 — 見つからず。VM での確認が要る。
- COM が `InprocServer32` の DLL を `LOAD_WITH_ALTERED_SEARCH_PATH` で読むか（TIP の DLL の隣の `sekka.dll` が見つかるか）— 一次資料が見つからず。libsekka は `staticlib` も出すので、TIP の DLL に静的にリンクすれば依存 DLL の探索の問題は起きない（推論）。
- actions/runner-images の公式文書で Windows のランナーの対話セッションを保証する記述 — 見つからず、issue での保守者の回答のみ。
- sled・memmap2・libsekka を i686-pc-windows-msvc で実際にビルドした記録 — 確かめていない（ビルドの実行は禁止、この環境に Windows のターゲットが無い）。
- Edge（Chromium）独自の第三者 DLL の方針の文書 — 見つからず、Chromium の方針で代えた。
