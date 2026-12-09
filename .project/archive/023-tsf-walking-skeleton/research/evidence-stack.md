# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。; インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。; Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。; 設定のダイアログの作り方と、設定ファイルの形式・置き場所。; 公開ミラーとリリースの仕組み（`tools/mirror.sh`・`tools/bump_version.py`・リリースの CI）を3つ目のサブツリーにどう広げるか。

比べる案（本書での呼び名。旧 round〔2026-12-03、M014 時点〕と同じ枠で、今日の出典で確かめ直した）:
- (A) Rust: `windows` / `windows-core` crate の `#[implement]` で TSF の COM クラスを書き、libsekka を Rust のクレート（rlib）として TIP の DLL に静的にリンクする。
- (B) C++: 素の COM（か ATL）で TSF を書き、libsekka の C ABI を staticlib（`sekka.lib`）か cargo-c の DLL で結ぶ。
- (C) 既存の枠組み（PIME）に載せる。

旧 round との違い（今日確かめた分）: windows-rs が 0.62 から 0.101 に版を飛ばし、COM 実装に `'static + Send + Sync` を要求するようになった。`windows-latest` は 2026-06 に VS 2026 の像へ移った。windows-chewing-tsf は `interprocess` と named pipe の IPC（`chewing_tip_core/src/ipc`）を持つようになった。Inno Setup のライセンス本文は「商用利用者に購入を要請」であって義務ではない（旧 round はトップページの文だけを引いていた）。cargo-c の `.dll.lib` 破損の issue は閉じられている。

## Finding: Rust だけで書いた実働の TSF IME（windows-chewing-tsf）が今も活発で、TIP は cdylib＋エンジンのクレート直結

- **Claim**: windows-chewing-tsf（GPL-3.0、最終 push 2026-12-06）の `tip/Cargo.toml` は `crate-type = ["cdylib"]`、依存に `windows = 0.62.2`（features `Win32_UI_TextServices`・`Win32_System_Com`・`Win32_UI_Input_KeyboardAndMouse`・Direct2D/DirectWrite など）・`windows-core = 0.62.2`・`windows-registry`・`interprocess`、build 依存に `embed-resource`・`cc` を持ち、変換エンジン `chewing` を workspace のクレートとして直接リンクする。ほかに登録用 exe のクレート `crates/tsfreg` と、設定・IPC・サンドボックスの共通クレート `crates/chewing_tip_core`（`config.rs`・`ipc.rs`・`sandbox.rs`）がある。
- **Source**: `gh api repos/chewing/windows-chewing-tsf/contents/tip/Cargo.toml`、`gh api 'repos/chewing/windows-chewing-tsf/git/trees/HEAD?recursive=1'`、`gh api repos/chewing/windows-chewing-tsf`（pushed_at・license）
- **Confidence**: high
- **Why it matters here**: (A) は机上の案でなく、同じ GPL の実働 IME で「TIP の DLL＋登録 exe＋共通クレート」の分け方まで前例がある。libsekka も GPL-3.0-or-later（`libsekka/Cargo.toml`）でライセンスが合う。

## Finding: windows crate の最新は 0.101.0 で、COM 実装に `'static + Send + Sync` を要求する（旧 round の 0.62 から破壊的変更）

- **Claim**: crates.io の `windows`・`windows-core` は 0.101.0（2026-11-30）。windows-rs のリリース 101 は「All crates now share the same version」「Both umbrella crates now require Rust 1.85」とし、`windows-implement` について「COM implementations now require `'static + Send + Sync`」と書く。docs.rs の 0.101.0 の features に `Win32_UI_TextServices`・`Win32_System_Com`・`Win32_UI_Input_KeyboardAndMouse` がある。
- **Source**: https://crates.io/api/v1/crates/windows 、`gh api repos/microsoft/windows-rs/releases`（先頭のリリースの本文）、https://docs.rs/crate/windows/latest/features
- **Confidence**: high
- **Why it matters here**: (A) で最新版を使うと、TIP の COM オブジェクトが持つ libsekka の状態（`SekkaContextFfi` の生ポインタ、`Send`/`Sync` 境界の無い `Dictionary`〔evidence-codebase の Finding〕）を `Mutex` で包むか `unsafe impl Send/Sync` で主張する必要が出る。chewing は 0.62.2 に留まっている。0.62 系に固定するか 0.101 に合わせるかは版選びの論点で、憲章の「`unsafe` は `capi.rs` に限る」規約にも触れる（新サブツリーの規約は憲章改訂で決める）。`rust-toolchain.toml` の 1.100.1 は 1.85 の要件を満たす。

## Finding: libsekka は crates.io に無く rlib を出しているので、(A) は path か git の依存で結ぶ。キー判断は `capi.rs` にあり、入口は `sekka::capi::sekka_*`

- **Claim**: `libsekka/Cargo.toml` は `crate-type = ["cdylib", "staticlib", "rlib"]`、`src/lib.rs` は `pub mod capi;` を含む 12 モジュールを公開する。`capi.rs` は 8805 行・`pub (unsafe) extern "C" fn` が 33 個。crates.io の API は「crate `sekka` does not exist」を返す。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/libsekka/Cargo.toml:14-15`、`/home/yuta/Documents/sekka-fcitx5/libsekka/src/lib.rs:10-21`、`wc -l`・`grep -c` on `libsekka/src/capi.rs`（HEAD 95da0ed）、https://crates.io/api/v1/crates/sekka
- **Confidence**: high
- **Why it matters here**: veto「変換の処理を Windows 側に複製すること」の下で Linux と同じ挙動を得るには、(A) でも (B) でも結び目を C ABI（`sekka_*`）か、そこから移した公開関数に置く必要がある。(A) なら Rust から `sekka::capi::sekka_*` を直接呼べ、`catch_unwind` もそのまま効く。crates.io に無いので公開ミラーの `windows-sekka` からは git 依存（タグ指定）で引くことになる（次の Finding）。

## Finding: Cargo の `[patch]` は `.cargo/config.toml` にも書け、モノレポの根に置けば公開ミラーには出ない

- **Claim**: Cargo の config の文書は「`[patch]` in config files … The format is identical to the one used in `Cargo.toml`」「If a given dependency is patched both in a cargo configuration file and a `Cargo.toml` file, the patch in the configuration file is used」「Relative `path` dependencies in such a `[patch]` section are resolved relative to the configuration file」とし、config は現在のディレクトリから親へ順に探される。
- **Source**: https://doc.rust-lang.org/cargo/reference/config.html
- **Confidence**: medium
- **Why it matters here**: `windows-sekka/Cargo.toml` を `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "vX.Y.Z" }` とし、モノレポ根の `.cargo/config.toml`（どのサブツリーにも入らない）で `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = "libsekka" }` とすれば、モノレポでは手元の libsekka、公開ミラーではタグの libsekka を使える。これは fcitx5-sekka が「モノレポでは pkg-config、公開では `flake.nix` のタグ」で分けている形（`tools/bump_version.py` の `FLAKE_URL_RE`）と同じ考え方。config 側の `[patch]` の安定化の版は文書に無く、実際の Windows ジョブで確かめる必要がある（confidence を medium にした理由）。

## Finding: TIP が別の DLL（`sekka.dll`）に依存すると、アプリのフォルダ・System32・PATH などしか探されない

- **Claim**: Microsoft の DLL 探索順の文書は「If a DLL has dependencies, then the system searches for the dependent DLLs as if they were loaded by using only their module names. That's true even if the first DLL was loaded by specifying a full path.」とし、非パッケージアプリの標準の順は「The folder from which the application loaded → The system folder → … → PATH」、パッケージアプリは「package dependency graph → executable's folder → system32」。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-search-order
- **Confidence**: high
- **Why it matters here**: TIP は任意のアプリ（ストアアプリを含む）のプロセスに読み込まれるので、TIP の横の `sekka.dll` は既定では見つからない。(B) で cargo-c の DLL を使うと遅延読み込み・`LoadLibraryEx` の工夫か System32 への配置が要る。(A) の rlib か (B) の staticlib で TIP の DLL を1つにまとめれば、この問題自体が無い。

## Finding: cargo-c の Windows の import library 破損の報告は閉じられている

- **Claim**: cargo-c の issue #426「cargo-c produces a corrupt dll.lib on Windows?」は closed（最終更新 2024-11-29）で、議論では implib の生成物と `LINK.EXE` の生成物の違いが調べられていた。
- **Source**: `gh issue view 426 --repo lu-zero/cargo-c --comments`、https://github.com/cpu/example-ffi
- **Confidence**: medium
- **Why it matters here**: 旧 round はこの報告を (B) の DLL 経路の懸念に挙げていたが、今は閉じている（修正の版は未確認）。いずれにせよ前の Finding のとおり TIP は静的リンクが素直なので、cargo-c は Windows の TIP には要らない見込み（Linux の配布では引き続き使う）。

## Finding: Rust の Windows ターゲット — x64 MSVC は Tier 1（host あり）、i686 MSVC は Tier 1（host なし、4 バイト整列の注記）、gnullvm は Tier 2

- **Claim**: rustc の platform support は `x86_64-pc-windows-msvc`（Tier 1、host tools あり、Windows 10+）、`i686-pc-windows-msvc`（Tier 1、host tools なし、脚注「native C code on this target can cause types with an alignment of more than 4 bytes to be incorrectly aligned to only 4 bytes (this affects, e.g., `u64` and `i64`)」）、`x86_64-pc-windows-gnullvm`（Tier 2、host あり）、`i686-pc-windows-gnullvm`（Tier 2、host なし、std あり）とする。
- **Source**: https://doc.rust-lang.org/nightly/rustc/platform-support.html
- **Confidence**: high
- **Why it matters here**: 成功基準 3（32 ビットのアプリ）には 32 ビットの TIP DLL が要る。windows ランナーで MSVC を使えば x64・x86 とも Tier 1 で、`rust-toolchain.toml` に `targets = ["x86_64-pc-windows-msvc", "i686-pc-windows-msvc"]` を足す形になる。i686 の脚注は C との間で `u64` を値渡しする構造体に効くので、C ABI の構造体（あれば）の整列を (B) で使う場合は注意が要る。

## Finding: `windows-latest` は VS 2026・Rust 1.100.1・Inno Setup 6.7.1・WiX 3.14 を載せた Windows Server 2025 の像

- **Claim**: actions/runner-images の README は `windows-latest`・`windows-2025`・`windows-2025-vs2026` を同じ像（Windows Server 2025、x64）に結ぶ。その readme（Image Version 20261129.326.1）は Rust・Cargo 1.100.1、Rustup 1.29.3、Visual Studio Enterprise 2026（18.12）と `Microsoft.VisualStudio.Component.VC.Tools.x86.x64`、CMake 4.5.0、LLVM 20.1.8、Python 3.12.10、InnoSetup 6.7.1、WiX Toolset 3.14.1.8722 を挙げる。GitHub の changelog は「The `windows-latest` and `windows-2025` labels … will be migrated to use Visual Studio 2026 by default」（2026-06-08〜15）とし、VS 2022 に留まるには `windows-2022` を指す。
- **Source**: `gh api repos/actions/runner-images/contents/README.md`、`gh api repos/actions/runner-images/contents/images/windows/Windows2025-VS2026-Readme.md`、https://blog.github.com/changelog/2026-05-14-github-actions-upcoming-image-migrations/
- **Confidence**: high
- **Why it matters here**: ルート CI の Windows ジョブ（成功基準 6）は、libsekka のジョブ（`dtolnay/rust-toolchain@master` で 1.100.1）を `runs-on: windows-latest` に写し、i686 の target を足すだけで (A)(B) とも組める。Rust 1.100.1 が像に既にあり、`rust-toolchain.toml` と一致する。Inno Setup は 6.7.1（最新の 7.1.1 ではない）、WiX は v3 しか入っていないので、v7 を使うなら chewing のように `winget install WiXToolset.WiXCLI` で入れる。

## Finding: Linux（Nix）から gnullvm で TIP をクロスビルドし、MSI だけ windows-latest で作る前例がある

- **Claim**: windows-chewing-tsf の `ci.yml` は `runs-on: ubuntu-latest`・`container: fedora:44` で `nix-build -A staging` を回し、`default.nix` は `x86 = "i686-pc-windows-gnullvm"`・`x64 = "x86_64-pc-windows-gnullvm"`・`arm64 = "aarch64-pc-windows-gnullvm"` で crane により TIP を作る。`msi-build.yml` は `runs-on: windows-latest` で `winget install … WiXToolset.WiXCLI` の後 `wix build -acceptEula wix7 -arch x64 …` を打つ。`release.yml` は SignPath の `code-signing.yml` でバイナリと MSI を署名し、`softprops/action-gh-release` で draft の Release に MSI と `.sha256` を付ける。別案として cargo-xwin（0.24.2、2026-11-26）は Linux から MSVC ターゲットへクロスビルドする道具。
- **Source**: `gh api repos/chewing/windows-chewing-tsf/contents/.github/workflows/{ci,msi-build,release}.yml`、`gh api repos/chewing/windows-chewing-tsf/contents/default.nix`、https://crates.io/api/v1/crates/cargo-xwin
- **Confidence**: high
- **Why it matters here**: 開発機は NixOS だけ（CHARTER Constraints）なので、(A) なら `flake.nix` の fenix に Windows ターゲットを足して手元で `cargo build`/`clippy` の確認ができる。ただし libsekka の依存（sled など）が gnullvm で通るかは未確認で、MSVC と gnullvm の二系統を持つ手間もある。(B) の C++ は Linux から MSVC 相当で組む前例が見当たらず、Windows ランナー頼みになる。リリースの形（windows ランナーでパッケージ→ubuntu で Release）は既存の `release.yml`（`softprops/action-gh-release@v3`）と同じ部品で組める。

## Finding: C++ の日本語 IME の前例（CorvusSKK）は VS 2022・ATL・Inno Setup で、DLL を System32\IME と SysWOW64\IME に置く

- **Claim**: CorvusSKK の README はビルド環境を「Visual Studio Community 2022 17.14.45」「MSVC v143 - VS 2022 C++ x64/x86 build tools」「C++ ATL for latest v143 build tools (x86 & x64)」「Inno Setup 7.1.1」とし、設定ダイアログを `%SystemRoot%\System32\IME\IMCRVSKK\imcrvcnf.exe` または `%SystemRoot%\SysWOW64\IME\IMCRVSKK\imcrvcnf.exe` とする。`installer/` に `installer.iss`・`_sign.cmd`・`_build.cmd` などがある。
- **Source**: `gh api repos/nathancorvussolis/corvusskk/contents/README.md`（894-923 行・269 行）、`gh api repos/nathancorvussolis/corvusskk/contents/installer`
- **Confidence**: high
- **Why it matters here**: (B) は成熟した前例があるが、TSF の COM を手で書く量は (A) と同程度で、加えて CMake/MSBuild の Windows ビルド、libsekka の staticlib のリンク、`fcitx5-sekka/src/sekka.h` の手書き宣言の三重管理（evidence-codebase）が増える。Windows ディレクトリ配下は app container から読めるので（次の Finding）、配置先は Program Files か Windows\System32\IME のどちらでもよい。

## Finding: Microsoft は IME の登録を `RegisterProfile` で行い、レジストリを直接書かないよう求める。辞書は Program Files か Windows 配下なら app container から読める

- **Claim**: Microsoft の IME requirements（2026-10-02 更新）は「call ITfInputProcessorProfileMgr::RegisterProfile method to register the IME during installation. Don't write registry entries directly.」「If the IME must be usable immediately after installation, call InstallLayoutOrTip」、辞書は「must place them under the Program Files or Windows directories … If your IME must store the dictionary file somewhere else, it must explicitly manipulate the Access Control Lists」と書く。インストーラの例は InstallShield の Self-registration。署名の要件の記述は無い。互換の宣言は `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` の登録。
- **Source**: https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements
- **Confidence**: high
- **Why it matters here**: どのインストーラでも、登録は DLL の `DllRegisterServer`（regsvr32）か専用 exe（chewing の `tsfreg -r/-u/-i/-d`）から `RegisterProfile` を呼ぶ形になり、インストーラの選択はファイル配置と登録・削除の呼び出しだけを担う。マスター辞書は Program Files に同梱すれば ACL を足さずに済む（成功基準 3 のストアアプリ）。

## Finding: chewing は WiX の MSI で、x64 と x86 の DLL を両方入れ、登録 exe を deferred の CustomAction で呼ぶ

- **Claim**: `installer/windows-chewing-tsf.wxs` は `ProgramFiles64Folder` と、`Bitness="always32"` の Component を持つ `ProgramFilesFolder` の両方に置き、`<CustomAction Id="RegisterTSF" FileRef="tsfreg.exe" ExeCommand="-r …" Impersonate="no" Execute="deferred" …/>`・`UnregisterTSF`（`-u`）・`EnableTIP`（`-i`、`Impersonate="yes"`）・`DisableTIP`（`-d`）を定義する。設定の GUI `ChewingPreferences.exe` と `WebView2Loader.dll` も同梱する。
- **Source**: `gh api repos/chewing/windows-chewing-tsf/contents/installer/windows-chewing-tsf.wxs`（6・15・25・53・114-127 行）
- **Confidence**: high
- **Why it matters here**: 成功基準 1（入れて、削除もできる）と基準 3（32 ビットのアプリ）を1つのインストーラで満たす具体的な形。登録（管理者権限、`Impersonate="no"`）と、そのユーザーの入力方式に加える処理（`InstallLayoutOrTip` 相当、`Impersonate="yes"`）を分けている点が要る。

## Finding: WiX v7 は EULA の受け入れを全コマンドで強制し、年収 1 万ドル超の組織にスポンサーを求める。Inno Setup は無料で、商用利用者への購入は「要請」

- **Claim**: FireGiant の OSMF の頁は、WiX v7 の EULA ID を `wix7`（v6 は「N/A」）とし「EULA acceptance enforcement was implemented」in v7、CI では `AcceptEula` を付けるとし、「organizations that generate more than $10,000 in annual revenue」に `wixtoolset` の GitHub スポンサーを求める。Inno Setup の公式頁は最新を 7.1.1（2026-10-28）とし「The x64 and Arm64 architectures are both supported」「register DLL/OCX's」「Silent install and silent uninstall」「All commercial users of Inno Setup are requested to purchase a commercial license」と書き、`license.txt` は「Permission is granted to anyone to use this software for any purpose, including commercial applications」とする。
- **Source**: https://docs.firegiant.com/wix/osmf/ 、https://jrsoftware.org/isinfo.php 、https://raw.githubusercontent.com/jrsoftware/issrc/main/license.txt
- **Confidence**: high
- **Why it matters here**: 個人の OSS である Sekka はどちらも費用なしで使える。MSI（WiX）は Windows 標準のアンインストール・アップグレード（`UpgradeStrategy="majorUpgrade"`）に乗り、Inno Setup は前例が日本語 IME（CorvusSKK）で、ランナーに既に入っている。どちらも Windows 上で動く道具で、Nix の Linux ではインストーラを作れない（パッケージの工程だけ windows ランナーになる）。旧 round の「Inno Setup は商用利用者に有償ライセンスを要請」は正しいが、ライセンス本文上は義務でないことを今回確かめた。

## Finding: MSIX で TSF の TIP を配る公式の道は見つからない

- **Claim**: 「MSIX」と「TSF text input processor」の組み合わせの公式の文書は検索で見つからず、見つかったのは MSIX の COM 登録（`windows.comServer`・`com4:InProcessServer`）が効かない・パッケージごとのレジストリに書かれるという Tech Community の書き込みだけだった。TSF の登録（`RegisterProfile`）は HKLM に書く。chewing の `config.rs` には `in_msix()`（MSIX のコンテナ内ではレジストリの私有の写しができるので書き込みを避ける）がある。
- **Source**: WebSearch「MSIX package Text Services Framework IME TSF …」の結果（https://learn.microsoft.com/en-gb/windows/win32/tsf/text-service-registration 、https://techcommunity.microsoft.com/discussions/msix-discussions/how-does-com4managedinprocessserver-work-under-a-msix-packaging-scenario/3991394 ）、`gh api repos/chewing/windows-chewing-tsf/contents/crates/chewing_tip_core/src/config.rs`（44 行）
- **Confidence**: low
- **Why it matters here**: MSIX は IME の配布形として裏付けが無く、前例（chewing・CorvusSKK・PIME）もすべて MSI か exe のインストーラ。候補から外してよい根拠は「前例と公式の道が無いこと」で、「できないこと」の証明ではない。

## Finding: 設定の前例 — CorvusSKK は %APPDATA% の XML＋別 exe の Win32 ダイアログで IME の OFF→ON で反映、chewing は HKCU のレジストリ＋別 exe で、読み直しと AppContainer 用の ACL 付与を共通クレートに持つ

- **Claim**: CorvusSKK の README は「設定ダイアログで OK ボタンまたは適用ボタンを押すと config.xml ファイルが保存されます」「変更した後は、IME OFF → ON で新しい設定が反映されます」「Windows ストアアプリ、Microsoft Edge 等で使用するには、設定ファイル (config.xml) にアクセス許可を付加させる必要があります」とする。chewing の `chewing_tip_core/src/config.rs` は `from_reg`（`Software\ChewingTextService`）・`save_reg`・`reload_if_needed`・`grant_sandbox_access`→`grant_app_container_access`（`SECURITY_APP_PACKAGE_AUTHORITY`・`SECURITY_BUILTIN_PACKAGE_ANY_PACKAGE`・`SECURITY_MANDATORY_LOW_RID` を使う）を持つ。
- **Source**: `gh api repos/nathancorvussolis/corvusskk/contents/README.md`（57・89-91・272 行）、`gh api repos/chewing/windows-chewing-tsf/contents/crates/chewing_tip_core/src/config.rs`（189-229・405-418・603-726 行）
- **Confidence**: high
- **Why it matters here**: 成功基準 4「設定のダイアログで変えた変換キーが、すぐに効く」には CorvusSKK の OFF→ON では足りず、chewing のように TIP が（フォーカス時かキー処理の前に）変更を確かめて読み直す形が合う。libsekka 側は実行中に `sekka_context_set_key_options`・`sekka_context_set_hint_key`・`sekka_context_set_selection_keys` で変えられる（evidence-codebase）。ファイルでもレジストリでも、Edge・ストアアプリから読むには ACL（ALL APPLICATION PACKAGES と low の整合性ラベル）を付ける処理が要る。

## Finding: 設定の項目は fcitx5-sekka で 8 つで、Win32 のダイアログリソースで足りる規模。Rust の GUI の選択肢は限られる

- **Claim**: `fcitx5-sekka/src/sekkaconfig.h` の項目は DictionaryPath・UserDictionaryPath・TriggerKey（KeyList）・SandS（bool）・StickyShiftKey（Key）・HintKey（Key）・SelectionKeys（選択）・候補の配置（選択）の 8 つ。Rust の GUI クレートは native-windows-gui 1.0.13（最終更新 2022-09-05）、winsafe 0.0.29（2026-09-01）、slint 1.19.1（2026-11-24）。chewing は TIP に `embed-resource` でリソースを埋め込み、設定の GUI は別リポジトリの Tauri＋WebView2。CorvusSKK は C++ の Win32 ダイアログ（`imcrvcnf.exe`）。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekkaconfig.h:50-93`、https://crates.io/api/v1/crates/native-windows-gui 、https://crates.io/api/v1/crates/winsafe 、https://crates.io/api/v1/crates/slint 、https://crates.io/api/v1/crates/embed-resource 、上の chewing の `tip/Cargo.toml` と `.wxs`
- **Confidence**: medium
- **Why it matters here**: 8 項目（キーの入力欄が 3〜4 つ、チェック 1、選択 2、パス 2）なら、`.rc` のダイアログリソース＋`windows` crate の `DialogBoxParamW` で Rust でも C++ でも同じ作りにでき、WebView2 や Node.js のビルドを増やさずに済む。native-windows-gui は 4 年更新が無く、新規に頼るには弱い。キーの捕捉（「キーを押して設定」）は自前の処理が要る点はどの道具でも同じ（推論）。

## Finding: 設定ファイルの形式を IME の文脈で比べた一次情報は無い。libsekka の既存依存は serde/serde_json、toml crate は 1.x

- **Claim**: libsekka の依存は `serde`（derive）・`serde_json` で、TOML の依存は無い。crates.io の `toml` は 1.2.3（2026-11-25）、`windows-registry` は 0.101.0。前例は CorvusSKK が UTF-8 の XML ファイル、chewing が HKCU のレジストリ。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/libsekka/Cargo.toml`（`[dependencies]`）、https://crates.io/api/v1/crates/toml 、https://crates.io/api/v1/crates/windows-registry 、上の CorvusSKK README と chewing の `config.rs`
- **Confidence**: medium
- **Why it matters here**: 選択肢は「%APPDATA%\Sekka\ のファイル（JSON か TOML）」と「HKCU のレジストリ」。ファイルなら Full scope の「ユーザー辞書などの置き場所を `%APPDATA%`」と同じフォルダにまとまり、ACL もフォルダ単位で一度付ければ済む（推論）。レジストリは MSIX 内での私有の写しの問題（chewing の `in_msix`）があるが、MSI/Inno の配布なら当たらない。形式の選定は decide の仕事。

## Finding: TSF を通すテストは、自前のテストホストが `ITfKeystrokeMgr::KeyDown` でキーを渡せば前面ウィンドウに頼らずに組める見込み。実キー入力の E2E はホスト型ランナーで可否が不明

- **Claim**: `ITfKeystrokeMgr::KeyDown(wParam, lParam, pfEaten)` は「Passes a key down event to the keystroke manager」で、「If the keystroke manager does not handle the key event, it passes the key event to TSF text services by calling … ITfKeyEventSink::OnKeyDown」、例はアプリのメッセージループから `TestKeyDown`→`KeyDown` を呼ぶ形。winapp CLI の UI automation の文書は `send-keys --via send-input` などの入力合成に「an unlocked, interactive desktop with the target window in the foreground」を求める。GitHub のホスト型 `windows-latest` が対話デスクトップを持つかの公式の記述は見つからない。
- **Source**: https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-keydown 、https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/ui-automation （検索結果の要約）、https://sep.com/blog/executing-windows-desktop-app-system-tests-in-ci/ （検索結果の要約）
- **Confidence**: low
- **Why it matters here**: CI で確実なのは windows ランナーでの `cargo test`（libsekka と TIP の単体、x64 と i686）。e2e/ の DBus 方式に相当する層は、`ITextStoreACP` を持つテストホスト exe が TIP を有効にして `KeyDown` を送る形が候補だが、TIP の登録（管理者）と Windows Server の像での TSF の動作は実際に試すまで分からない。メモ帳・Edge・32 ビット・ストアアプリでの確認（成功基準 2・3）は作者の仮想環境での手の確認が主になる。詳細は pitfalls の担当。

## Finding: 公開ミラーとリリースの仕組みは 2 サブツリーに固定されており、3 つ目には決まった箇所の書き足しで広がる

- **Claim**: `tools/mirror.sh` は `case "$prefix" in libsekka) remote=libsekka-public ;; fcitx5-sekka) remote=fcitx5-sekka-public ;; *) … exit 1` で公開先を決め、それ以外（`pub/<prefix>` ブランチ・`mirror/<prefix>` タグ・英語メッセージの検査・1 コミットずつの再生）は prefix に依存しない。初回公開は `PUBLISHING.md` の「`git commit-tree HEAD:<prefix>` で親なしの英語 initial commit を作り」の手順で、表は 2 行。`tools/bump_version.py` は subparser が `libsekka`・`fcitx5-sekka` の 2 つで、書き換え先の定数（`CARGO_TOML`・`SONAME_FILES`・`CMAKELISTS`・`FLAKE_URL_RE` など）が各サブツリー専用。`tools/tests/test_public_workflows.py` は `SUBTREES = ["libsekka", "fcitx5-sekka"]` で各サブツリーの `ci.yml`・`nix.yml`・`release.yml` を検査する。各サブツリーの `release.yml` は `v*` タグで `check-version`（タグと版の一致）→ `packages`（ubuntu のコンテナの行列）→ `release`（`softprops/action-gh-release@v3`、`SHA256SUMS`）。fcitx5-sekka の `release.yml` は libsekka をタグ `v$(sekka_version.sh)` から `actions/checkout` で取る。ルート CI の `nix` ジョブは `git archive HEAD libsekka fcitx5-sekka` でサブツリー単独のビルドを確かめる。
- **Source**: `/home/yuta/Documents/sekka-fcitx5/tools/mirror.sh:55-58`、`/home/yuta/Documents/sekka-fcitx5/PUBLISHING.md:1-30`、`/home/yuta/Documents/sekka-fcitx5/tools/bump_version.py:37-55,226-240`、`/home/yuta/Documents/sekka-fcitx5/tools/tests/test_public_workflows.py:25`、`/home/yuta/Documents/sekka-fcitx5/libsekka/.github/workflows/release.yml`、`/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/.github/workflows/release.yml`、`/home/yuta/Documents/sekka-fcitx5/.github/workflows/ci.yml`（`nix` ジョブ）
- **Confidence**: high
- **Why it matters here**: 3 つ目は (1) `mirror.sh` の `case` に `windows-sekka) remote=windows-sekka-public ;;` を 1 行、(2) `PUBLISHING.md` の表と初回公開（英語の root commit・`pub/windows-sekka`・`mirror/windows-sekka`）、(3) `bump_version.py` に `windows-sekka` の subparser（自分の版＝`windows-sekka/Cargo.toml`〔(A) の場合〕と、依存する libsekka のタグ＝git 依存の `tag`）、(4) `test_public_workflows.py` の `SUBTREES` と windows の `release.yml` の検査、(5) `windows-sekka/.github/workflows/release.yml`（`check-version` → `windows-latest` で x64/x86 のビルドとインストーラ → ubuntu で Release）、(6) ルート CI の Windows ジョブと「サブツリー単独でのビルド」の確認、で広がる。libsekka の SONAME の運用（`SONAME_FILES`）は Windows の静的リンクには関係しない。`tools/` は公開しない（`CLAUDE.md`）ので、どれも公開ミラーに出ない。

## Finding: PIME は C++ の TSF DLL＋Python/Node.js のバックエンドで、層が増える

- **Claim**: PIME の README は PIMETextService（C++ の TSF DLL）と PIMELauncher、`python/`・`node/` の入力方式からなり、NSIS でインストーラを作るとし、「All parts are licensed under GNU LGPL v2.1 license」と書く（旧 round の確認。今回は (A)(B) に比べて扱いが小さいため README の再確認のみ）。
- **Source**: https://github.com/EasyIME/PIME
- **Confidence**: medium
- **Why it matters here**: (C) では libsekka を Python/Node.js から呼ぶ層か PIME のプロトコルを話す別プロセスが要り、Vision の「Windows 側は TSF の薄い層」に対して層が増え、ランタイムの同梱で憲章 IV のメモリにも響く。

## Assigned questions — answers

- Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。 → 証拠は (A) Rust に傾く。Rust だけの実働 TSF IME（windows-chewing-tsf、GPL、2026-12 も活発、エンジンをクレートで直結、x86/x64/arm64）があり、Linux（Nix、gnullvm）からのクロスビルドと windows-latest の MSI 作りの両方の前例がある。windows ランナーは Rust 1.100.1 と VS 2026 の MSVC（x86/x64）を既に持ち、`rust-toolchain.toml` に `i686-pc-windows-msvc`・`x86_64-pc-windows-msvc` を足せば済む（https://github.com/chewing/windows-chewing-tsf 、runner-images の Windows2025-VS2026 readme、https://doc.rust-lang.org/nightly/rustc/platform-support.html ）。結び方は、libsekka の rlib を依存に取り `sekka::capi::sekka_*`（キー判断が `capi.rs` にあるため）を呼んで TIP の DLL 1つに静的にリンクする形が、veto（複製禁止・C ABI は足すだけ）に合う。依存は公開ミラーのため git＋タグにし、モノレポ根の `.cargo/config.toml` の `[patch]` で手元の `libsekka/` に向ける（https://doc.rust-lang.org/cargo/reference/config.html ）。C ABI の別 DLL は、TIP が任意のプロセスに読み込まれるため依存 DLL がアプリのフォルダ・System32 などでしか探されず、配置に手間が増える（https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-search-order ）。注意点は windows 0.101 が COM 実装に `'static + Send + Sync` を求めること（0.62 に固定するか、状態を `Mutex` 等で包むか。https://github.com/microsoft/windows-rs/releases ）。(B) C++ を選ぶなら staticlib で静的リンクが素直で、CorvusSKK（VS 2022・ATL・Inno Setup）が前例。ただし Windows 専用のビルド系と手書きの C ABI 宣言が増える。(C) PIME は層が増える。選定は decide の仕事。
- インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。 → 候補は WiX の MSI（chewing。v7 は `-acceptEula wix7` が必須、年収 1 万ドル超の組織にスポンサーを要求、ランナーには v3.14 しか無く winget で v7 を入れる。https://docs.firegiant.com/wix/osmf/ ）と Inno Setup（CorvusSKK。無料、商用利用者への購入は要請で義務ではない、ランナーに 6.7.1 がある。https://jrsoftware.org/isinfo.php 、https://raw.githubusercontent.com/jrsoftware/issrc/main/license.txt ）。MSIX で TIP を配る公式の道・前例は見つからない（low）。どちらでも x64 と x86 の DLL を両方入れ、登録は `RegisterProfile` を呼ぶ処理（`DllRegisterServer` か専用 exe）で行い、レジストリを直接書かない（https://learn.microsoft.com/en-us/windows/apps/develop/input/input-method-editor-requirements ）。chewing は登録（`Impersonate="no"`）と有効化（`Impersonate="yes"`）を別の CustomAction にしている。署名は IME requirements に要件の記述が無い。署名する場合の前例は chewing（SignPath Foundation、CI で署名）と CorvusSKK（自前の証明書）。Smart App Control など一般の Windows 11 で未署名がどう扱われるかは pitfalls の担当。
- Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。 → CI で確実なのは windows-latest での `cargo fmt`/`clippy`/`test`（libsekka と TIP の単体、x64 と i686）。TSF を通すテストは、自前のテストホストが `ITfKeystrokeMgr::KeyDown` でキーを渡す形なら前面ウィンドウに頼らずに組める見込みだが、実例は見つからず low（https://learn.microsoft.com/en-us/windows/win32/api/msctf/nf-msctf-itfkeystrokemgr-keydown ）。メモ帳・Edge に SendInput で打つ E2E はロックされていない対話デスクトップが要り（winapp CLI の UI automation の文書）、ホスト型ランナーでの可否は公式の記述が無い（no reliable source found）。成功基準 2・3 の確認は作者の仮想環境での手の確認が主になる。
- 設定のダイアログの作り方と、設定ファイルの形式・置き場所。 → 前例は CorvusSKK（`%APPDATA%\CorvusSKK\config.xml`＋C++ の Win32 ダイアログの別 exe、反映は IME の OFF→ON）と chewing（HKCU のレジストリ＋Tauri の別 exe、`reload_if_needed` で読み直し、`grant_app_container_access` で ACL を付与）。成功基準 4「すぐに効く」には、TIP がフォーカス時かキー処理の前に変更を確かめて `sekka_context_set_key_options` 等で適用する形が合う。項目は 8 つなので `.rc` の Win32 ダイアログリソース（Rust なら `embed-resource`＋`windows` crate）で足り、WebView2 等を増やさずに済む。置き場所はファイルなら `%APPDATA%\Sekka\`（ユーザー辞書と同じフォルダ）、レジストリなら HKCU。どちらも Edge・ストアアプリから読むには ACL（ALL APPLICATION PACKAGES と low の整合性ラベル）の付与が要る（IME requirements、CorvusSKK README、chewing `config.rs`）。ファイル形式（JSON／TOML／INI）を IME の文脈で比べた一次情報は無い。libsekka は既に serde_json を持つ。
- 公開ミラーとリリースの仕組み（`tools/mirror.sh`・`tools/bump_version.py`・リリースの CI）を3つ目のサブツリーにどう広げるか。 → `mirror.sh` は prefix→remote の `case` に 1 行足すだけで、ほかは prefix に依存しない。初回は `PUBLISHING.md` の手順（`git commit-tree HEAD:windows-sekka` で英語の root、`pub/windows-sekka`・`mirror/windows-sekka`）を踏み、表に行を足す。`bump_version.py` は `windows-sekka` の subparser（自分の版と、依存する libsekka のタグ）を足す。`tools/tests/test_public_workflows.py` の `SUBTREES` に足し、windows の `release.yml` の検査を加える。`windows-sekka/.github/workflows/release.yml` は既存と同じ `check-version`→パッケージ（`windows-latest` で x64/x86 のビルドとインストーラ）→`softprops/action-gh-release@v3` の形で組め、chewing の `release.yml`（windows でパッケージ→ubuntu で Release）が前例。ルート CI には Windows のジョブを足し、`nix` ジョブと同じく「サブツリー単独で（git 依存のタグの libsekka で）ビルドできる」確認を Windows 側にも置くかを決める（いずれも `tools/mirror.sh:55-58`、`tools/bump_version.py`、`tools/tests/test_public_workflows.py:25`、各 `release.yml`、`.github/workflows/ci.yml`）。

## Dead ends

- docs.firegiant.com の OSMF の頁 — 先頭 100000 文字はナビゲーションだけで、本文は offset 100000 以降にあった（2 回目で読めた）。
- runner-images の `Windows2025-Readme.md` — `windows-latest` の像ではない（VS 2022 の像）。`windows-latest` は `Windows2025-VS2026-Readme.md` が正しい。最初の取得で VS 2022 と読み違えかけた。
- ランナーから Inno Setup が外されるという話 — 第三者の action のコミット（gitea.am-wd.de）と 2025 年の issue #11644 しか出ず、公式の告知は見つからない。2026-11-29 の像には 6.7.1 が入っている。
- MSIX で TSF の TIP を配る公式の文書 — 見つからない（no reliable source found）。Tech Community の COM 登録の書き込みだけ。
- Cargo の config ファイルの `[patch]` の安定化の版 — 文書に記載が無い。
- GitHub のホスト型 windows ランナーが対話デスクトップを持つかの公式の記述 — 見つからない（no reliable source found）。
- 設定ファイルの形式（TOML・JSON・INI）を IME の文脈で比べた一次情報 — 見つからない。
- sled 0.34 が gnullvm／MSVC の Windows ターゲットで通るか — 今回は確かめていない（この環境に Windows のターゲットが無い。evidence-codebase の Blocked areas）。pitfalls か最初の Windows ジョブで確かめる必要がある。
