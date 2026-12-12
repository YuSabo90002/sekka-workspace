# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-12（Audited HEAD ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7、検証用の sidecar で実行）
Checks run:
- `(cd windows-sekka && CARGO_TARGET_DIR=<scratch> cargo test --workspace --locked)`（Linux）→ 199 件 pass・0 fail（Windows 専用の統合テストは `#[cfg(windows)]` で Linux では 0 件になる）
- `(cd libsekka && CARGO_TARGET_DIR=<scratch> cargo test --all)`（Linux）→ 683 件 pass・0 fail
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 206 passed
- Windows の CI（`windows-latest`）・cargo clippy・fcitx5-sekka の ctest・E2E は実行していない（このホストは Linux。E2E は本調査の範囲外）

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、targets に `x86_64-pc-windows-msvc`・`i686-pc-windows-msvc`）。libsekka は crate `sekka` 0.14.0（sled 0.34・memmap2 0.9・strsim・encoding_rs、crate-type cdylib/staticlib/rlib、bin `sekka-dict-tool`）。fcitx5-sekka は C++/CMake（fcitx5 >= 5.1.13、GoogleTest）。windows-sekka は Cargo workspace 8 crate（config・imm-probe・protocol・server・settings・testsupport・tip・tsf-testhost）、`windows`/`windows-core` =0.62.2 固定、settings は embed-resource 3.0.12 で `.rc` を埋め込む。Windows のバイナリは `windows-sekka/.cargo/config.toml` で `+crt-static`。E2E と tools は Python（pytest、PyYAML）。開発環境は Nix flake。
- **Entry points**: `sekka-server.exe`（`windows-sekka/server/src/main.rs`、利用者ごとのパイプのエンドポイント、同じエンドポイントのサーバが居れば即 0 で終わる、引数 `--master-dict`・`--user-dict`・`--settings`・`--endpoint-suffix`・`--reply-delay-ms`）、`sekka_tip.dll`（`tip/src/dll.rs` の `DllGetClassObject`・`DllRegisterServer`・`DllUnregisterServer`）、`sekka-settings.exe`（設定のダイアログ、x64 のみ）、`sekka-imm-probe.exe`（IMM32 の診断、x64/x86）、`sekka-tsf-testhost.exe`・`sekka-pipe-probe.exe`（テスト用）。Linux 側は libsekka の C ABI（`capi.rs`、`sekka_` 関数 51 個）と fcitx5 アドオン `sekka.so`、`sekka-dict-tool`。
- **Architecture**: libsekka が判断（状態機械・ローマ字・候補・辞書・キーの写像）をすべて持ち、fcitx5-sekka と windows-sekka はその薄い写し。Windows では TIP（x64・x86、libsekka をリンクしない）が名前付きパイプ（JSON、`PROTOCOL_VERSION = 4`）で利用者ごとに1つの x64 辞書サーバに打鍵を送り、サーバが libsekka を rlib でリンクして `sekka::capi::sekka_*` だけを1本の所有スレッドから呼ぶ。サーバは既定で exe と同じフォルダの `master-dict.db`（`server/src/paths.rs`）と `%APPDATA%\Sekka\user-dict.db`・`config.json` を開く。x64 の TIP は自分の DLL と同じフォルダの `sekka-server.exe`、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こす（`tip/src/start_policy.rs`、AppContainer・Low のときは起こさない）。
- **Conventions**: 公開サブツリーのコメントは英語、文書・e2e・コミットは日本語。全ファイル先頭に SPDX（GPL-3.0-or-later）。`unsafe` の直前に `// SAFETY:`。COM のメソッドは `dll::guard` でパニックを HRESULT に変える。Windows 専用コードは `#[cfg(windows)]`、非 Windows では `main` がエラーを出して終わる形で Linux でもビルド・単体テストが通る。tools のテストは日本語の docstring で成功基準・タスク ID（例: T007、M024 SC8）を名指しする回帰テスト。コミット件名は Conventional Commits か GSD Path の `T###:`・`build:`・`plan:`・`ship:` 等（`tools/commitlint.py`）。
- **Maturity**: Linux 版は公開・出荷済み（v0.13.0 系）。Windows 版は M023〜M026 で TIP・サーバ・候補ウィンドウ・単語登録・x86 TIP・設定ダイアログ・SandS まで実装、CI の `windows-sekka` ジョブで x64/x86 のビルド・clippy・C ランタイム非依存の PE 検査・テスト・artifact の upload を行う。インストーラ・辞書の Windows 向け生成・性能計測・サーバの停止手段は無い（下の Finding）。TSF のテスト用ホストは `continue-on-error: true` の spike のまま。
- **Recent activity**: 直近 40 コミットは M026（settings-and-sands、PR #31 → ed6ed2c）。2026-10 以降の変更は `.project/`・`.planning/` を除けば `libsekka/src`（86）・`windows-sekka/tip`（79）・`windows-sekka/server`（37）・`fcitx5-sekka/src`（23）・`tools/tests`（18）に集中。

## Finding: マスター辞書を開くのは std の `File::open` で、Windows の既定の共有モードのまま

- **Claim**: `ImmutableFileDict::open` は `File::open(&path)` で開き `Mmap::map` する。`#[cfg(windows)]` の分岐は無く、Windows の Rust std の既定の共有モード（READ・WRITE・DELETE をすべて許す）になる。`OpenOptionsExt::share_mode` を使えば `unsafe` 無しで共有を絞れる。サーバは C ABI の `sekka_file_dict_new_with_error` 経由でこれに入る。
- **Source**: libsekka/src/dictionary/immutable_dict.rs:39-68、windows-sekka/server/src/owner.rs:711-718
- **Confidence**: high
- **Why it matters here**: M027 の共有モードの変更はこの1か所で足りる。ただし `Mmap::map` の `// SAFETY:` コメントは「fcitx5-sekka の `access(W_OK)` が防御」とだけ書いており、Windows での前提（共有モード）を書き足す必要がある（憲章 I がこの `unsafe` を唯一の例外として `// SAFETY:` を条件にしている）。

## Finding: `sekka-dict-tool` の出力の読み取り専用化は `#[cfg(unix)]` だけ

- **Claim**: `convert` は出力に Unix で 0444 を付ける（`#[cfg(unix)]`）。テスト `the_convert_output_is_read_only` も `#[cfg(unix)]`。Windows でのビルドは CI の `libsekka-windows` ジョブで通っているが、Windows で辞書を生成する経路は使われていない。
- **Source**: libsekka/bin/sekka-dict-tool.rs:337-340, 770-786、.github/workflows/ci.yml の `libsekka-windows` ジョブ
- **Confidence**: high
- **Why it matters here**: ROADMAP の「`#[cfg(unix)]` は残す」と一致。辞書は ubuntu のジョブで作って Windows のジョブへ渡す設計で、Windows で生成しない前提を崩さない。

## Finding: 辞書の形式はリトルエンディアン固定で、Linux で作った辞書が Windows で読める根拠がある

- **Claim**: `dict_format.rs` は `*_le_bytes` を 37 か所で使い、`be_bytes`・`ne_bytes` は無い。手順書の準備 3 は Linux で作った `master-dict.db` を手で置いて Windows で使う運用を M023〜M026 で続けている。ただし「Linux で作った辞書を Windows の CI で開く」自動テストはまだ無い（Windows のテストはテスト内で `write_dict` した小さな辞書を使う）。
- **Source**: libsekka/src/dictionary/dict_format.rs（grep `le_bytes` → 37）、windows-sekka/docs/manual-check.md:61-85、windows-sekka/tsf-testhost/src/host/mod.rs:112（`write_master_dict`）
- **Confidence**: high（形式）、medium（実ファイルでの互換は手確認の実績のみ）
- **Why it matters here**: M027 SC7 の「Linux で生成した辞書が Windows で読める」は新しい CI のテスト（ubuntu → windows の artifact 受け渡し）として作る必要がある。

## Finding: SKK-JISYO.L の固定値は既に4か所に写しがあり、写しの一致検査の前例が2つある

- **Claim**: 正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`（commit `14a1df7e…`、SHA256 `c791f578…`）。写しは `fcitx5-sekka/flake.nix`・`fcitx5-sekka/packaging/LICENSE.dictionary`・`windows-sekka/docs/manual-check.md`・`tools/tests/test_fetch_skkjisyo.py`。`tools/tests/test_fcitx5_sekka_flake.py:131-139` が flake.nix と cmake の一致を検査し、`.github/ci/e2e.sh:17-26` は cmake から sed で直接読む。windows-sekka のコード・設定には固定値がまだ無い。
- **Source**: `grep -rln 14a1df7ec8f8` の結果、上記の各行
- **Confidence**: high
- **Why it matters here**: M027 の「windows-sekka に写しを置き tools/tests で一致を縛る」は test_fcitx5_sekka_flake.py と同じ形で書ける。manual-check.md の写しは検査されていない（M027 で手順書を書き換える際に古くなりうる）。

## Finding: Linux の辞書の告知 `LICENSE.dictionary` はあるが、windows-sekka には LICENSE・README・DICTIONARY のどれも無い

- **Claim**: `fcitx5-sekka/packaging/LICENSE.dictionary` が GPL-2.0-or-later の派生物としての告知（取得元・commit・SHA256・SKK-JISYO.L の著作権表示）を持ち、nfpm・build-packages.sh・tools/tests の2つが参照する。`windows-sekka/` の直下は Cargo.toml・Cargo.lock・clippy.toml・rustfmt.toml と crate のディレクトリ・`docs/` だけで、LICENSE も README も無い。
- **Source**: `ls windows-sekka/`、fcitx5-sekka/packaging/LICENSE.dictionary:1-30、`grep -ln LICENSE.dictionary`（tools/tests/test_public_workflows.py・test_readme_install.py・.github/ci/packages.sh・packaging/*）
- **Confidence**: high
- **Why it matters here**: M027 の `DICTIONARY` の告知は LICENSE.dictionary を下敷きにできる。インストーラは本体の GPL-3.0 の LICENSE も同梱するのが普通だが、windows-sekka にはまだ無い（M028 の公開ミラーの範囲か M027 かは未決）。

## Finding: インストーラ・HKLM の Run・`InstallLayoutOrTip` の実装は何も無い

- **Claim**: リポジトリに `.iss`・Inno Setup・`iscc`・`InstallLayoutOrTip`・HKLM の Run を扱うコードや CI のステップは無い。登録は `DllRegisterServer` の `RegisterProfile`（LANGID 0x0411）とカテゴリ、COM のクラスのキー（HKLM\SOFTWARE\Classes\CLSID\{E33736E7-1F00-45E5-A275-BA13BCDBD607}）だけ。ログオン時の起動は手順書で HKCU の Run に手で登録する暫定手順。
- **Source**: `grep -rn "InstallLayoutOrTip\|Inno\|iscc\|\.iss\|HKLM"`（windows-sekka・.github）→ manual-check.md の説明文のみ、windows-sekka/tip/src/register.rs:48-145、windows-sekka/docs/manual-check.md:155-191
- **Confidence**: high
- **Why it matters here**: インストーラは新規に全部作る。手順書の HKCU の Run の暫定手順は「M027 のインストーラで外す」と書かれており、手順書の書き換えも M027 の範囲。

## Finding: サーバを止める手段がプロトコルにもコマンドラインにも無い

- **Claim**: `Request` は Hello・TestKey・ProcessKey・Reset・Click・ReloadSettings 等で、停止の要求は無い。`sekka-server.exe` の引数にも停止は無く、release ビルドはコンソールを持たない（`windows_subsystem = "windows"`）。サーバは利用者ごとに1つ（同じエンドポイントなら即終了）。
- **Source**: windows-sekka/protocol/src/lib.rs:40, 66-90、windows-sekka/server/src/main.rs:1-37、windows-sekka/server/src/cli.rs:12-27
- **Confidence**: high
- **Why it matters here**: M027 の「削除と更新でサーバを止める」は、インストーラから `taskkill /IM sekka-server.exe /F` 相当で強制終了するか、新しい停止の要求（プロトコルの版上げ、TIP とサーバの同時入れ替えを伴う）を足すかの選択になる。複数の利用者がサインインしているとサーバは利用者ごとに居る。

## Finding: x86 の TIP と Program Files の配置はすでにコードに焼き込まれている

- **Claim**: x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし、x64 の TIP は自分の DLL のフォルダの exe を起こす。サーバは exe のフォルダの `master-dict.db` を開く。よって配置は「Program Files\Sekka に x64 TIP・サーバ・辞書、Program Files (x86)\Sekka に x86 TIP」で決まっている。
- **Source**: windows-sekka/tip/src/launch.rs:30-40、windows-sekka/tip/src/start_policy.rs:21-60、windows-sekka/server/src/paths.rs:9-19
- **Confidence**: high
- **Why it matters here**: インストーラの配置先はこのコードと一致させる必要があり、別の場所（例: `Sekka\bin`）に置くと TIP がサーバを起こせない。

## Finding: 性能の計測コードは windows-sekka に無く、TSF のテスト用ホストは非ゲートで安定性の記録も空

- **Claim**: windows-sekka に `GetProcessMemoryInfo`・`WorkingSetSize`・`PrivateUsage`・Activate からの時間の計測は無い（`Instant::now` はタイムアウト用のみ）。`windows-sekka-tsf` ジョブは `continue-on-error: true` の spike で、手順書の前提 A7（安定するか・ゲートに入れたか）の結果欄は空のまま。Linux の前例は `e2e/test_rss_budget.py`（`[RSS]` 行、記録専用）。
- **Source**: `grep -rn "WorkingSet\|PrivateUsage\|GetProcessMemoryInfo"` → 0 件、.github/workflows/ci.yml の `windows-sekka-tsf` ジョブ、windows-sekka/docs/manual-check.md:754
- **Confidence**: high
- **Why it matters here**: M027 SC6 は「テスト用ホストの Sekka 有り無しの差」と「Activate から入力できるまで」「Ctrl-J の KeyDown から composition 更新まで」を CI に出すことを求める。これは tsf-testhost（TIP を登録して TSF で打鍵を流す唯一の道具）に依存し、そのジョブは今は不安定でも落ちない設定。計測を載せる場所（非ゲートの tsf ジョブに記録行を出すのか、ゲートに上げるのか）を決める必要がある。

## Finding: CI の Windows ジョブは artifact を上げるが、辞書の生成・受け渡しのジョブは無い

- **Claim**: `windows-sekka` ジョブは `windows-sekka-x64`（release の *.exe・*.dll）と `windows-sekka-x86` を upload する。ubuntu 側で `sekka-dict-tool convert` を走らせるジョブは無い。E2E ジョブは SKK-JISYO.L を `actions/cache` で SHA256 をキーにキャッシュする前例がある。辞書の生成は「数分」、出力は約 62MB（fcitx5-sekka/CMakeLists.txt:48 のコメント）。
- **Source**: .github/workflows/ci.yml（`windows-sekka`・`e2e` ジョブ）、fcitx5-sekka/CMakeLists.txt:48-110、windows-sekka/docs/manual-check.md:71-80
- **Confidence**: high
- **Why it matters here**: ubuntu → windows の `needs:` と artifact 受け渡しの新しいジョブ構成が要る。`tools/tests/test_public_workflows.py:317-320` がルート ci.yml のジョブ名の集合を固定しているので、ジョブを足すとそのテストの更新も要る。

## Finding: windows-sekka は公開 libsekka の v0.13.0 タグに依存し、[patch] で手元の 0.14.0 に差し替わる

- **Claim**: config・server・settings・tip（dev）・tsf-testhost が `sekka = { git = ".../libsekka", tag = "v0.13.0" }`。ルートの `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替わり、`windows-sekka/Cargo.lock` の sekka は 0.14.0。CI に差し替わりの検査がある。`tools/bump_version.py` は libsekka の版上げで windows-sekka/Cargo.lock の sekka の版も書き換える。
- **Source**: windows-sekka/*/Cargo.toml、.cargo/config.toml、windows-sekka/Cargo.lock:269-270、tools/bump_version.py:10-11, 41, 162
- **Confidence**: high
- **Why it matters here**: 共有モードの変更は手元の libsekka に入れればモノレポの CI でそのまま効く。ミラー単独のビルドで v0.13.0 のままになる点は M028 の範囲。

## Finding: Linux でのテストは全部緑

- **Claim**: sidecar で windows-sekka 199 件・libsekka 683 件・tools/tests 206 件がすべて通った。windows-sekka の Windows 専用の統合テスト（server/tests、tip/tests の多く）は Linux では 0 件で、Windows では CI のみ。
- **Source**: Checks run の3コマンド
- **Confidence**: high
- **Why it matters here**: ベースラインは緑。M027 の Windows 側の確かめは CI の run と手確認に依る。

## Apparent intent

- Windows 版を「手で置いて regsvr32」の開発者向けの段階から、一般の利用者が setup.exe で入れられる段階へ上げ、M028 の公開ミラー・署名・リリースの前段にしようとしている — ROADMAP M027・M028、manual-check.md の「インストーラは M027 で足す」の記述に基づく（推測）
- 辞書の出どころ（commit・SHA256）を全配布物で一つに保つことを重視している — 固定値の写しごとに一致検査がある前例（test_fcitx5_sekka_flake.py、e2e.sh）に基づく（推測）
- tsf-testhost を将来ゲートに上げ、TSF を通す自動テストの層にしたい — ci.yml のコメント「until its [TSF-HOST] summary lines show it is stable」に基づく（推測）

## Open questions for define

- 削除・更新でサーバを止める方法は、インストーラからの強制終了（taskkill 相当）でよいか、プロトコルに停止の要求を足すか。
- 性能の記録（SC6）は非ゲートの `windows-sekka-tsf` ジョブに出すのでよいか、tsf-testhost をこの milestone でゲートに上げるか。A7 の安定性の記録は誰がいつ埋めるか。
- 本体の LICENSE（GPL-3.0-or-later）を setup.exe に同梱し、windows-sekka に LICENSE ファイルを置くのは M027 か M028 か。
- インストーラの版（setup.exe に付ける版番号）を workspace の 0.1.0 と libsekka の 0.14.0 のどちらに揃えるか、`tools/bump_version.py` に windows-sekka を足すか（ROADMAP は版上げを M028 としている）。
- 共有モードを絞った後、サーバが辞書をマップしている間の更新は「再起動時の置き換え」に頼る前提でよいか（同じ版の入れ直し SC3 の挙動）。

## Blocked areas

- `.project/archive/` — 除外指定どおり読んでいない（読み取りの grep もガードで拒まれた）。M023〜M026 の記録にある tsf-testhost の実測（A7 相当）がそこにあるかは確かめていない。
- Windows でのビルド・テスト・clippy、fcitx5-sekka の ctest、E2E — このホストが Linux で、E2E は範囲外のため未実行（Windows 側は CI の run が正）。
