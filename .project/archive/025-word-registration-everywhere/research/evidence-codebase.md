# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-10（Audited HEAD 1b25f3307bc63c315d7e5a6c95a96df44382f93e、M025 word-registration-everywhere の inspect。sidecar で読んだ）
Checks run: `(cd windows-sekka && CARGO_TARGET_DIR=<scratchpad> cargo test --workspace --locked --offline)`（Linux ホスト）→ 全通過（protocol 7、server 単体 11、server tests/candidates 11・sessions 5、tip 単体 24、tip tests/client 16、tsf-testhost 7。tests/appcontainer.rs とパイプ越しの統合テストは `#[cfg(windows)]` で Linux では 0 件）。`rustc --print sysroot` の `lib/rustlib/` は `x86_64-unknown-linux-gnu` だけで、Windows のターゲット（x86_64・i686 とも）が手元に無く、Windows 向けのビルド・clippy は実行していない（unverifiable、CI が正）。libsekka・fcitx5-sekka・e2e のテストは実行していない（M025 の範囲は windows-sekka が中心のため。libsekka は上の cargo test で `[patch]` 越しにビルドだけされた）

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、targets は `x86_64-pc-windows-msvc` だけ）。libsekka 0.14.0（`libsekka/Cargo.toml:3`、sled 0.34・memmap2 0.9、C ABI は cbindgen + cargo-c、`pub extern "C"` の関数 49 個）。fcitx5-sekka 0.14.0（C++、CMake、`pkg_check_modules(... sekka>=0.14.0)`、GoogleTest）。e2e は pytest（隔離 fcitx5 + 自前 dbus-daemon）。windows-sekka 0.1.0 は Cargo workspace（protocol・server・testsupport・tip・tsf-testhost）、`windows`/`windows-core` =0.62.2 に固定、`Cargo.lock` をコミット、`windows-sekka/.cargo/config.toml` で `x86_64-pc-windows-msvc` にだけ `+crt-static`。windows-sekka は libsekka を git タグ `v0.13.0` で依存し、ルートの `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替える。開発環境は Nix flake（`flake.nix` は `x86_64-linux`）。
- **Entry points**: `windows-sekka/server/src/main.rs`（`sekka-server.exe`、release は windows subsystem、利用者ごとの mutex で1つだけ）、`windows-sekka/tip/src/lib.rs`（`sekka_tip.dll`、cdylib。`dll.rs` の `DllRegisterServer` 等、`tsf/mod.rs` の `TextService`）、`windows-sekka/testsupport`（`sekka-pipe-probe.exe`、AppContainer の中から Hello と `Kanji`+Ctrl-J を流すプローブ）、`windows-sekka/tsf-testhost`（TSF を通すテスト用ホスト、CI では continue-on-error）。Linux 側は `fcitx5-sekka/src/sekka.cpp`（fcitx5 アドオン）と `libsekka/src/capi.rs`。
- **Architecture**: TIP（各アプリのプロセス内）はキーごとに `ToUnicodeEx` 等で集めた `KeyInput` を名前付きパイプで辞書サーバへ送り、`Request::TestKey`（Test 段、状態を変えない `sekka_context_query_key`）と `Request::ProcessKey`（本番段、`sekka_context_handle_key`）の答えを TSF の composition・表示属性・候補ウィンドウ・ガイドに写す。サーバは利用者ごとに1プロセスで、1本の owner スレッドがマスター辞書とユーザー辞書（`%APPDATA%\Sekka\user-dict.db`）のハンドルと全接続の libsekka context を持ち、パイプの接続ごとのスレッドはチャネルでコマンドを送るだけ（`server/src/owner.rs`）。応答の `Output` は差分でなく「その時点の表示の全体」（commit・preedit・cursor・state・候補ページ・ガイド）で、プロトコルは JSON・`PROTOCOL_VERSION = 2`（`protocol/src/lib.rs:33`）。判断はすべて libsekka の C ABI に置き、サーバは `sekka::capi::sekka_*` だけを呼ぶ（`server/src/session.rs` の冒頭）。
- **Conventions**: 公開サブツリーのコメントは英語、`// SPDX-...` ヘッダ、`unsafe` の直前に必ず `// SAFETY:`、TIP の COM メソッドは `guard(|| ...)` でパニックを HRESULT に変える（`tip/src/tsf/mod.rs` の各 `_Impl`）。テスト名は成功基準や表の番号を接頭辞に持つ（`e11_...`、`e14_...`）。サーバの統合テストは同じ本体を in-process と over-the-pipe（`#[cfg(windows)]`）の2通りで回す形（`server/tests/sessions.rs:124-190`）。コミットは `T###:` の日本語の件名と GSD Path の `build:`/`plan:`/`ship:`。手確認は `windows-sekka/docs/manual-check.md` の打鍵と期待結果の表（ID・期待・合否・備考）に milestone ごとの節（「M024 の確認の表」「M024 の記録」）を足す形。
- **Maturity**: windows-sekka は M023（一本道）と M024（表示属性・候補ウィンドウ・ガイド・選び直し・ヒント）まで出荷・取り込み済み。Linux の cargo test は全通過（上記）。Windows の CI（`.github/workflows/ci.yml` の `libsekka-windows`・`windows-sekka`・`windows-sekka-tsf`）は x64 だけ。単語登録・x86・32 ビットのアプリに関わるコードとテストは windows-sekka に1行も無い（`grep -rn "is_registering\|registration" windows-sekka` は `tip/src/lib.rs:25` の COM 登録の文言だけ）。
- **Recent activity**: 直近 30 コミットは M024 の build・ship（2026-12-09〜10、PR #27 → 1b25f33）。2026-11-01 以降の変更ファイル数は `.project` 1113、fcitx5-sekka 106、libsekka 100、windows-sekka 90、e2e 44。M024 の最後は手確認の記録（T012・T013、`docs/manual-check.md`）と cbindgen の設定直し（T009）。

## Finding: libsekka には単語登録の C ABI が既にあり、M025 で libsekka に足す関数は要らない見込み

- **Claim**: `sekka_context_is_registering`・`sekka_context_get_registration_reading`・`sekka_context_get_registration_prompt` が既にあり、登録中は `sekka_context_get_preedit` が組み立て中の語を返し、`sekka_context_get_preedit_cursor_pos` がその語の中のカーソル、`sekka_context_get_preedit_state` が一番内側の段の状態を返す。fcitx5-sekka はこの3つ＋preedit で3つの表示（クライアントの preedit に下線付きの読み、auxUp にプロンプト、パネルの preedit に語とカーソル）を作っている。
- **Source**: `libsekka/src/capi.rs:1323-1338`・`1931`・`1957`・`1984`・`2515-2536`、`fcitx5-sekka/src/sekka.cpp:218-225`・`344-410`
- **Confidence**: high
- **Why it matters here**: M025 の「3つの表示」は libsekka の変更ではなく、サーバ→プロトコル→TIP の写しの仕事になる。CHARTER veto 1（Linux の挙動）にも触れずに済む。

## Finding: 単語登録はプロトコルにもサーバにも TIP にも通っていない

- **Claim**: `Output` に登録中かどうか・読み・プロンプトのフィールドが無く（`commit`・`preedit`・`cursor`・`state`・`candidates`・`guide` だけ）、サーバの `Session::output` は登録中でも `sekka_context_get_preedit`（＝組み立て中の語）をそのまま `preedit` に入れる。したがって今の TIP は登録中、アプリの composition に「読み」ではなく「組み立て中の語」を書き、読みとプロンプトはどこにも出ない。足すにはプロトコルの版上げ（2→3、`Request::Hello` で不一致は `Response::Error`）が要る。
- **Source**: `windows-sekka/protocol/src/lib.rs:28-33`・`133-158`、`windows-sekka/server/src/session.rs:135-155`
- **Confidence**: high
- **Why it matters here**: Ctrl-R キー自体は libsekka の `query_key`/`handle_key` が判断するので今でも登録の状態機械には入るはず（未確認）だが、表示は fcitx5 と違うものになる。版上げすると M024-E14 と同じ「版の違う組」の知らせの経路を通る。

## Finding: Ctrl-R 直後（語が空）に TIP は composition を終わらせる

- **Claim**: 登録に入った直後は語が空なので `preedit` が空・`state` が Empty になり、TIP の edit session は「preedit が空なら composition のテキストを消して `EndComposition`」する。composition が無いと候補ウィンドウ・ガイドの置き場所は `locate` できず、最後の位置かキャレット・オーナー窓の近くへ落ちる。composition に読みを残す（fcitx5 の client preedit 相当）には、edit の側で「書く文字列」と「ポップアップに出す語」を分ける必要がある。
- **Source**: `windows-sekka/tip/src/tsf/edit.rs:107-117`、`windows-sekka/tip/src/tsf/mod.rs:216-292`、`libsekka/src/capi.rs:2524-2528`（登録中で語が空なら EMPTY）
- **Confidence**: high
- **Why it matters here**: ロードマップの「M024 で決めた置き場所と表示属性で出す」は、今のコードのままでは成り立たない。どの文字列を composition に書き、どれをポップアップに出すかが planner の最初の決定になる。

## Finding: ポップアップは候補かテキスト1行のどちらか一方しか描けない

- **Claim**: 候補ウィンドウとガイドは同じポップアップを使い、`popup::Content` は `Candidates(CandidatePage)` か `Text(String)` のどちらか。`present` も候補とガイドを排他にしている。登録中の単語を組み立てる段では、fcitx5 はプロンプト（auxUp）・語（preedit とカーソル）・候補リストを同時に出す。
- **Source**: `windows-sekka/tip/src/tsf/popup.rs:68-73`、`windows-sekka/tip/src/tsf/mod.rs:216-245`、`windows-sekka/tip/src/tsf/guide_ui.rs:1-21`、`fcitx5-sekka/src/sekka.cpp:383-405`
- **Confidence**: high
- **Why it matters here**: 「読み・プロンプト・組み立て中の語が見分けられる形」（SC1）と、登録中の候補ウィンドウ（README: 単語を組み立てる段でもラベルのキーが使える）を両立するには、ポップアップの内容の型か描き方を広げる必要がある。UI 要素（`ITfCandidateListUIElement`・`ITfToolTipUIElement`）の届け出をどう対応させるかも決まっていない。

## Finding: フォーカスの喪失で TIP は composition のテキストを残し、fcitx5 の「何も出さずに終わる」と違う

- **Claim**: TIP は `OnSetFocus`（文書の切り替え）と `ITfKeyEventSink::OnSetFocus(FALSE)` で `finish_composition` を呼び、composition を `Op::End`（テキストを残す）で終えてからサーバに `Reset`（`sekka_context_finalize_for_reset` → `reset`）を送り、サーバの commit は捨てる。fcitx5 は本当のフォーカス喪失では登録を何も確定せずに捨て（D-180）、明示の reset・入力方式の切り替えでは一番外側の読みだけを確定する（D-181）。今の TIP の経路では、登録中にフォーカスが移ると composition に書いてあるもの（今は組み立て中の語、変えれば読み）がアプリに残る。
- **Source**: `windows-sekka/tip/src/tsf/mod.rs:195-208`・`573-583`・`611-618`・`666-679`、`windows-sekka/tip/src/client.rs:247-265`、`fcitx5-sekka/src/sekka.cpp:180-211`、`fcitx5-sekka/README.md:113`
- **Confidence**: high（コードの読み）／挙動は手確認していない
- **Why it matters here**: SC1 は「結果は fcitx5-sekka の README の単語登録の手順と同じ」で、README は「フォーカスが移ると何も出さずに終わる」と書く。TSF ではアプリが composition を終えたとき（`OnCompositionTerminated`）にテキストを消せないので、どこまで合わせるかは define で決める必要がある。

## Finding: ストアアプリ向けのカテゴリと Program Files への配置は既にある

- **Claim**: 登録するカテゴリは既に `GUID_TFCAT_TIP_KEYBOARD`・`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`・`GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT`・`GUID_TFCAT_TIPCAP_UIELEMENTENABLED`・`GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER` の5つで、手順書は3つのファイルを `C:\Program Files\Sekka\` に置いて登録させている。
- **Source**: `windows-sekka/tip/src/register.rs:29-45`、`windows-sekka/docs/manual-check.md:65-91`
- **Confidence**: high（コードと手順書）。SampleIME・CorvusSKK と同じ集合かは外部資料で確かめていない
- **Why it matters here**: ロードマップの「`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` を含むカテゴリを登録する」「Program Files の下に置く」は M023 で既に済んでいる。M025 で残るのは、ストアアプリでの実際の動作の確認（と、足りないカテゴリがあればその差分）。

## Finding: x86 の TIP はサーバを起こせない（同じフォルダの exe を探す）

- **Claim**: TIP は「自分の DLL と同じフォルダの `sekka-server.exe`」を起こす。x86 の TIP を `Program Files (x86)` に置き、x64 のサーバを `Program Files\Sekka\` に置くと、x86 の TIP はサーバの exe を見つけられない。サーバが既に動いていればパイプ（名前は利用者 SID から決まり、ビット数に依らない）でつながる。
- **Source**: `windows-sekka/tip/src/launch.rs:28-35`、`windows-sekka/protocol/src/lib.rs:285-300`
- **Confidence**: high
- **Why it matters here**: Notepad++ の 32 ビット版で最初に打ったときにサーバが居なければ、つながらない知らせが出て変換できない。手順書の順（メモ帳が先）なら隠れるが、x86 の TIP からの起こし方（x64 のフォルダを指す・レジストリで探す・起こさない）は決める必要がある。AppContainer・Low の TIP は元から起こさない（`tip/src/start_policy.rs:30-35`）。

## Finding: x86 のビルドの土台が無い

- **Claim**: `rust-toolchain.toml` の targets は `x86_64-pc-windows-msvc` だけ、`windows-sekka/.cargo/config.toml` の `+crt-static` は `[target.x86_64-pc-windows-msvc]` だけ、CI の windows-sekka のジョブは x64 の release を作って `sekka_tip.dll`・`sekka-server.exe` の C ランタイムの import を調べ、artifact 名は `windows-sekka-x64`。i686 の target・crt-static の表・CI のステップ・artifact はどれも無い。TIP のコードにはポインタ幅に依る書き方は見当たらない（`isize` は `LRESULT(MA_NOACTIVATE as isize)` の2か所だけ）。
- **Source**: `rust-toolchain.toml`、`windows-sekka/.cargo/config.toml:1-10`、`.github/workflows/ci.yml:172-264`、`grep -rn "LongPtr\|isize\|target_pointer_width" windows-sekka/tip/src`
- **Confidence**: high（構成）／i686 で実際にビルドが通るかは unverifiable（手元に Windows のターゲットが無い）
- **Why it matters here**: `+crt-static` を i686 にも付け忘れると、新しい Windows で 32 ビットの TIP が読み込めない（M023 の教訓、`.cargo/config.toml` のコメント）。C ランタイムの import の検査も i686 の DLL に広げる必要がある。dev-dependency でサーバ（libsekka）を引くので、i686 で `cargo test` まで回すかどうかも決める必要がある（libsekka は 64 ビットだけの方針）。

## Finding: 登録と学習の共有は構造上1つのユーザー辞書で済むが、サーバの止め方が無い

- **Claim**: サーバは利用者ごとに1プロセスで、全接続の context が同じユーザー辞書のハンドルを共有する（`in_priority_order` でユーザー辞書が先）。保存はサーバが止まるとき（`Command::Shutdown`、Drop）だけで、学習は sled の既定の背景 flush（500ms）でディスクに届く。`pipe_server::run` は終わらないループで、止める方法はプロセスを殺すことだけ（その場合 Drop は走らない）。
- **Source**: `windows-sekka/server/src/owner.rs:177-197`・`213-247`・`258-306`、`windows-sekka/server/src/pipe_server.rs:49-106`
- **Confidence**: high（コード）／サインアウト・強制終了の後に何が残るかは Windows で確かめていない
- **Why it matters here**: SC4（止めて起こし直した後も残る）は、sled の背景 flush に依る。「止める」をどうするか（タスクマネージャで終了・サインアウト）と、最後の約 500ms が失われうることを、手順書と統合テストでどう扱うかを決める必要がある。サインインし直した直後はサーバが居ないので、最初に AppContainer のアプリで打つと起こせない（HKLM の Run は M027）。

## Finding: windows-sekka には単語登録・共有・永続のテストが無い

- **Claim**: サーバの統合テストは打鍵表・接続の分離（e14）・reset・写せないキー（`server/tests/sessions.rs`）と候補・ヒント（`server/tests/candidates.rs`）で、単語登録の打鍵列、2つの接続の間での登録・学習の共有、サーバを起こし直した後の永続のテストは無い。AppContainer のテストは `sekka-pipe-probe.exe` で Hello と `Kanji`+Ctrl-J だけを流す。TIP の `tests/client.rs` には `restart` の補助（サーバを起こし直す）がある。
- **Source**: `windows-sekka/server/tests/sessions.rs:17-190`、`windows-sekka/server/tests/appcontainer.rs:49`、`windows-sekka/testsupport/src/main.rs:8`・`77`、`windows-sekka/tip/tests/client.rs:207`
- **Confidence**: high
- **Why it matters here**: ロードマップの「2つのクライアント（1つは AppContainer の中）の間での登録と学習の共有」をパイプ越しに確かめるには、プローブ（testsupport）に打鍵列を渡せるようにするか、別のプローブが要る。

## Finding: windows-sekka の依存タグ v0.13.0 には M024 で足した関数が無い

- **Claim**: windows-sekka の `Cargo.toml` は libsekka をタグ `v0.13.0` で依存するが、サーバは M024 で足した `sekka_context_get_page_label`・`sekka_context_get_page_start` 等を呼び、手元の libsekka は 0.14.0。モノレポの中では `[patch]` で手元の libsekka に差し替わるのでビルドできる。
- **Source**: `windows-sekka/server/Cargo.toml:21`、`windows-sekka/tip/Cargo.toml:36`、`windows-sekka/server/src/session.rs:166-205`、`libsekka/Cargo.toml:3`、`.cargo/config.toml`
- **Confidence**: medium（v0.13.0 のタグの中身は見ていない。関数が M024 で足されたことはロードマップの M024 の Scope と一致）
- **Why it matters here**: M025 では影響しない（CI は `[patch]` が効いていることを確かめている）。ミラーした木の単独ビルドは M028 の範囲。

## Apparent intent

- windows-sekka は「判断は libsekka、Windows 側は写すだけ」を保ったまま、Linux 版の機能を milestone ごとに Windows へ写している（推測）— 根拠: `server/src/session.rs` の冒頭のコメント、CHARTER veto 3 に当たるロードマップの文言、M024 で fcitx5 側の判断を libsekka に移した経緯
- M025 の実装の中心は、プロトコル v3（登録の状態・読み・プロンプト）、TIP の composition とポップアップの分け方、x86 のビルドと CI、サーバの統合テストの打鍵列、手順書になる（推測）— 根拠: 上の各 finding。libsekka の変更は要らない見込み

## Open questions for define

- 登録中にアプリの composition に書くのは「読み」（fcitx5 の client preedit と同じ）か。語・プロンプトはポップアップに出すとして、候補ウィンドウとの同時表示をどう描くか（1つのポップアップに行を足す／別のポップアップ）。
- 登録中にフォーカスが移ったとき、composition のテキスト（読み）をアプリに残すのか消すのか。README の「何も出さずに終わる」にどこまで合わせるか（TSF ではアプリが composition を終えた場合には消せない）。
- x86 の TIP はサーバを起こすか。起こすなら x64 のサーバの exe をどう見つけるか（固定パス・レジストリ・同じフォルダに置く）。起こさないなら手順書の前提（先に x64 のアプリで打つ）とする。
- i686 の CI で何まで回すか（build・clippy・TIP の単体テスト・C ランタイムの import 検査）。dev-dependency のサーバ（libsekka）を i686 でビルドしない形にするか。
- SC4 の「止める」の操作（タスクマネージャでの終了・サインアウト）と、sled の背景 flush（約 500ms）で最後の学習が失われうることを受け入れるか、登録の確定時などに保存を足すか（足すなら M024 の「close で保存しない」回帰テストとの兼ね合い）。
- ストアアプリの候補（付箋・フィードバック Hub・Microsoft Store）はロードマップのとおり milestone の最初に手で選んで記録する、でよいか（コードからは決められない）。

## Blocked areas

- Windows 向けのビルド・clippy・テスト（x86_64・i686 とも）— 手元の Rust（Nix）に Windows のターゲットが無く、Windows の CI でしか確かめられない
- `.project/archive/**` — brief で除外（M024 の置き場所の決定の詳細は archive の中にあり読んでいない。コードの `present_guide` と `guide_ui.rs` から読み取った）
- TIP の実際の挙動（Ctrl-R が今どう写るか、32 ビットのアプリ・ストアアプリでの読み込み）— 仮想環境での手確認が要る
