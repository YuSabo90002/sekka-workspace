# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-11（監査した HEAD 06c39c3e0ca17d9d744107247870c05b4a1c1427、M025 の取り込み PR #29 の merge）
Checks run: sidecar（同じ HEAD、clean）で、CARGO_TARGET_DIR を sidecar の外に置いて次を実行した。
- `(cd windows-sekka && cargo test --workspace --locked)`（Linux、ルートの `.cargo/config.toml` の `[patch]` で手元の libsekka 0.14.0 を使用）→ 全緑: imm-probe 5、protocol 7、server lib 11、server tests candidates 11・registration 10・sessions 5・appcontainer 0（Windows 専用で Linux では空）、tip lib 45、tip tests/client 24、tsf-testhost 7。失敗 0。
- `(cd libsekka && cargo test --all)` → 617 passed・1 ignored（lib）、ほか 21・14・3・18・1 passed。失敗 0。
- Windows の CI（`windows-latest`）・E2E・fcitx5-sekka の GoogleTest・clippy は走らせていない（Windows の合否は CI が正。E2E は隔離ハーネスでも今回の地図には不要と判断）。

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、targets に `x86_64-pc-windows-msvc`・`i686-pc-windows-msvc`）。libsekka 0.14.0（`libsekka/Cargo.toml`: sled 0.34・serde/serde_json 1・memmap2 0.9・strsim・encoding_rs、cdylib/staticlib/rlib、cargo-c）。windows-sekka は Cargo workspace（`windows-sekka/Cargo.toml`: members imm-probe・protocol・server・testsupport・tip・tsf-testhost、`windows = "=0.62.2"`・`windows-core = "=0.62.2"`・serde_json 1、GPL-3.0-or-later、`Cargo.lock` コミット済み）。server と tip(dev) は `sekka = { git = libsekka, tag = "v0.13.0" }` に依存し、ルート `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替え（Cargo.lock 上は sekka 0.14.0）。fcitx5-sekka は C++/CMake（fcitx5 の `FCITX_CONFIGURATION`）。E2E は pytest（`e2e/`）。`embed-resource`・`winres` は Cargo.lock に無い（0 件）。
- **Entry points**: `sekka-server.exe`（`windows-sekka/server/src/main.rs`、引数 `--master-dict`・`--user-dict`・`--endpoint-suffix`・`--reply-delay-ms` のみ、`cli.rs`）。TIP の DLL `sekka_tip`（`tip/src/dll.rs`・`register.rs`、COM の入口 `tip/src/tsf/mod.rs` の `ITfKeyEventSink` 実装 `OnTestKeyDown`/`OnTestKeyUp`/`OnKeyDown`/`OnKeyUp`）。GUI の exe は診断用の `sekka-imm-probe`（`imm-probe/src/main.rs`、`RegisterClassW`＋`CreateWindowExW`、ダイアログリソースは使っていない）だけで、設定の exe は無い。テスト用ホスト `sekka-tsf-testhost`、パイプの検査 `sekka-pipe-probe`（testsupport）。
- **Architecture**: TIP（各アプリのプロセス内、libsekka をリンクしない）→ 名前付きパイプ（`protocol/src/lib.rs`、JSON の1メッセージ1要求、`PROTOCOL_VERSION = 3`、`Request::{Hello, TestKey, ProcessKey, Reset, Click}`）→ 利用者ごとの辞書サーバ。サーバは1本の owner スレッド（`server/src/owner.rs`）が辞書と全 context（`HashMap<u64, Session>`、1接続＝1 context）を持ち、接続はチャネルで命令を送る。`Session`（`server/src/session.rs`）は `sekka::capi::sekka_*` だけを呼び、`map_key`（`sekka_keysym_from_windows_key`）→ `sekka_context_query_key`（Test 段）／`sekka_context_handle_key`（本番段）→ `Output`（commit・forward・preedit・cursor・state・candidates・guide・registration）。TIP の判断層は TSF から切り離した `tip/src/client.rs` の `Client<C: Connector>` で、Linux でも `InProcessConnection` 越しに実サーバでテストされる。
- **Conventions**: 公開サブツリーのコメントは英語、各ファイル先頭に SPDX ヘッダ。`unsafe` は FFI 呼び出しごとに直前の `// SAFETY:` 付き（session.rs 全域）。`#[allow(...)]` には理由コメント（protocol の `large_enum_variant`、capi の `too_many_arguments`）。TIP の COM メソッドは `guard(|| ...)` で包む。新しい C ABI は既存の関数を変えず「足すだけ」で、各関数に `# Arguments`・`# Returns`・`# Safety` の doc と `catch_unwind`。設定関数は「1 で適用、0 で不正値（既定・無効に戻す）」の戻り値の型（`sekka_context_set_sticky_key`・`set_hint_key_with_modifiers`・`set_selection_keys`・`set_trigger_keys`）。Windows の判断は Linux で走る単体テストで縛り（`client.rs` の tests、`server/tests/*.rs` は in-process）、Windows だけのもの（パイプ・AppContainer）は `#[cfg(windows)]`。コミットは GSD Path の `T###:`・`build:`・`plan:` と日本語の件名。
- **Maturity**: M023〜M025 で、Windows の変換・確定・候補ウィンドウ・選び直し・ヒント・単語登録・x86 TIP・CUAS（IMM32）での確定後のキーの返却まで実装と自動テストがある。設定まわりは未着手: サーバは設定ファイルを読まず、ヒントのキーは `session.rs:22` の定数 `HINT_KEYSYM = 0x3B` を全接続に当てるだけ、変換キー・SandS・sticky・選択キーは libsekka の新しい context の既定（Ctrl+j・off・off・`asdfjkl`）のまま。サーバの統合テストに SandS・sticky の打鍵列は無い。
- **Recent activity**: 直近150の非 merge コミットの非 `.project` の変更は `windows-sekka/tip` 68・`windows-sekka/server` 22・`windows-sekka/docs` 11・`tools/tests` 9・`libsekka/src` 8。M025（404c5d9 ship）は単語登録の表示・x86 TIP・CUAS でのキーの返却（T005 の案A を T008 の案B＝本番段で食べて PostMessageW で返す、に置き換え）・手順書の記録が中心。

## Finding: SandS の Space の単独タップは今の Windows では空白にならない（転送は離しの時点で起きる）

- **Claim**: libsekka の `process_release`（`libsekka/src/capi.rs:1267-1296`）は、SandS で単独に押して離した Space を、変換キーでなければ `process_press(ctx, 0x20, 0)` にかけ、消費されなければ `forward_key = true` を立てて 1 を返す（doc では「消費された離しの forward は Space の押しと離しを届けよという意味」、`capi.rs` の `sekka_context_handle_key` の doc）。TIP は本番段で `output.eaten && !output.forward` を pfEaten にする（`tip/src/client.rs` の `process`）ので、この離しは FALSE で返り、アプリには KeyUp だけが届く。Space の押しは `KeyState::press` で既に `Consume` 済み（`libsekka/src/key_options.rs` の `press`）。結果として今のままでは空白が入らない。
- **Source**: `libsekka/src/capi.rs:1267-1296`、`libsekka/src/key_options.rs`（`press`・`release`・`ReleaseAction::SpaceTap`）、`windows-sekka/tip/src/client.rs`（`process` の `self.action(output, |output| output.eaten && !output.forward)`）
- **Confidence**: high（コードの読み）。実機でアプリに KeyUp だけが届いたときの挙動は未確認。
- **Why it matters here**: ROADMAP の「転送を文字の確定に替える設定」がこれを埋める。前例は同じファイルの `type_sticky_key`（`capi.rs:1218-1226`）が使う `ctx.ctx.commit_alt_passthrough_char(...)` で、転送の代わりに文字を確定キューに出す仕組みが既にある。設定の on/off は `SekkaContextFfi` の新しいフィールドになり、`query_key_event` の fork（`capi.rs` の `SekkaContextFfi { ctx, forward_key, keys, hint_keysym, trigger_keys }` の初期化）にも写さないと Test 段と本番段の答えがずれる（Test 段は今 `CommitThenForward`、設定 on では `Eat` になるべき）。

## Finding: 後から起きる転送は SandS の離しだけでなく sticky の経路にもある

- **Claim**: `forward_key = true` を立てる箇所は `capi.rs` に 8 か所（186・226・502・508・554・1184・1290・2168 行）。押しの時点のもの（sticky の後の未消費のキー 1184・2168 など）は TSF の本番段 pfEaten=FALSE で届くが、離しの時点のものは 1290（SpaceTap）だけ。sticky キーの2回押し（「そのキーの文字が1つ」）は2回目の押しが通常の `Process` として扱われ、プリエディットが空なら未消費で押しのまま素通しされる（`key_options.rs` の `press` の「Pressed twice」分岐）。
- **Source**: `grep -n "forward_key = true" libsekka/src/capi.rs`、`libsekka/src/key_options.rs` の `press`
- **Confidence**: medium（押しの時点の転送が全部 TSF で届くかは CUAS の文脈で `transitory::real_answer` の扱いにも依る）
- **Why it matters here**: 「後から起きる転送」を libsekka でどう定義するか（離しだけか、どの転送を文字に替えるか）を plan で決める必要がある。範囲を広く取ると押しの時点の素通し（Tab・Enter など）まで文字にして Linux と違う結果になる。

## Finding: libsekka にキーの文字列（`Control+j`）を読む仕組みもキーシンボル名の表も無い

- **Claim**: `libsekka/src` に `Control+`・キー名（`semicolon` など）を読むコードは無い（grep 0 件）。`key_map.rs` は `normalize_key`（fcitx の `Key::normalize()` 相当）と `keysym_from_windows_key`（VK → keysym の固定表）だけを持つ。fcitx5-sekka の既定値は `fcitx::Key("Control+j")`・`fcitx::Key("semicolon")`（`fcitx5-sekka/src/sekkaconfig.h`）で、fcitx-utils の名前表（xkbcommon のキー名）に依存している。
- **Source**: `grep -rn "Control+\|parse_key\|from_string" libsekka/src` → 0 件、`libsekka/src/key_map.rs`、`fcitx5-sekka/src/sekkaconfig.h`
- **Confidence**: high
- **Why it matters here**: 新しい関数はキー名の表と修飾の書き方（`Control`/`Ctrl`・`Shift`・`Alt`・`Super`、大小、`+` 区切り）を一から書くことになる。ROADMAP の Risk「fcitx5 の書き方と少しでも違うと Linux と Windows で同じ設定が別のキー」に直結し、どの名前の集合までを受けるか（全 xkb 名か、設定で現れうる名前だけか）が範囲を決める。

## Finding: サーバには設定の入口・読み直し・辞書の開き直しが無い

- **Claim**: サーバの設定は `ServerConfig { master_dict, user_dict, reply_delay }`（`server/src/lib.rs`）とコマンドラインだけで、辞書は `Owner::open` で起動時に1回開く（`server/src/owner.rs:197-280`）。`Command` は `Open`・`Call`・`Close`・`Shutdown` だけで、読み直しの命令は無い。`Session::new` は `sekka_context_set_dictionaries` と `sekka_context_set_hint_key_with_modifiers(ctx, 0x3B, 0)` しか呼ばない（`session.rs:30-47`）。
- **Source**: `windows-sekka/server/src/{lib.rs,owner.rs,session.rs,cli.rs,paths.rs}`
- **Confidence**: high
- **Why it matters here**: DictionaryPath・UserDictionaryPath の変更をすぐ効かせるには、owner スレッドで辞書を開き直して全 context に `sekka_context_set_dictionaries` し直す必要がある（fcitx5-sekka の `reloadConfig` → `reloadDictionaries`、`fcitx5-sekka/src/sekka.cpp:502-515`）。LESSONS（024）は owner の列に辞書の open や同期の flush を積むと次の接続の最初の打鍵が KEY_BUDGET（100ms）を超えたと記録しており、読み直しの重さがそのまま打鍵の遅れになる。

## Finding: プロトコルに設定の読み直し・候補の配置・接続中の知らせを運ぶ場所が無い

- **Claim**: `Request` は `Hello`・`TestKey`・`ProcessKey`・`Reset`・`Click` だけ、`CandidatePage` は candidates・labels・selected・page・page_count・first_index だけで配置（縦／横）のフィールドは無い。利用者への知らせは `Response::Hello { notice }` だけで、接続の最初にしか届かない（`protocol/src/lib.rs`）。TIP は Hello の notice が前回と違うときだけ出す（`client.rs` の `ensure_connected`）。サーバは版の違う Hello を `Response::Error` で断る（`session.rs` の `respond`）。
- **Source**: `windows-sekka/protocol/src/lib.rs`、`windows-sekka/server/src/session.rs`、`windows-sekka/tip/src/client.rs`
- **Confidence**: high
- **Why it matters here**: M026 は `PROTOCOL_VERSION` を 4 に上げる変更になる見込み（読み直しの要求、配置、接続中の notice）。版を上げると既に動いている古い TIP・サーバの組み合わせは Hello で断られ「つながりません」の知らせになる（x64 と x86 の TIP、HKCU の Run で起きたサーバの入れ替え順）。不正な設定値を「利用者に知らせる」の経路（どのプロセスが・いつ出すか）も今の形では、接続済みの TIP には届かない。

## Finding: 候補ウィンドウは縦の行並びが前提で、横並びは描画とクリックの両方の作り足し

- **Claim**: `tip/src/tsf/popup.rs` は `rows()`・`candidate_rows()` で行を作り、`measure` で縦に積み、クリックは `candidate_at(y: i32)` で y 座標から候補を引く。layout・horizontal の語は TIP のコードに無い（grep は placement の位置寄せの説明だけ）。
- **Source**: `windows-sekka/tip/src/tsf/popup.rs`（`fn candidate_rows`・`fn measure`・`fn candidate_at`）、`grep -rni "horizontal\|layout" windows-sekka/tip/src`
- **Confidence**: high
- **Why it matters here**: 成功基準 4（横並び）は TIP の描画・寸法・ヒットテストの変更を要し、`ITfCandidateListUIElement` の届け出（`candidate_ui.rs`）は配置に依らない。fcitx5 では配置は fcitx5 の候補リストへの layout hint で、判断ではない（`sekkaconfig.h` の `CandidateLayoutChoice`）。

## Finding: 設定のダイアログの土台は無く、`embed-resource` も未導入

- **Claim**: workspace に設定の exe のクレートは無く、`embed-resource` は Cargo.lock に無い。既存の GUI の exe（imm-probe）はウィンドウクラスを自前で登録する形で、ダイアログリソース（`.rc`）・`DialogBoxParamW` の前例は無い。Windows の CI は i686 の TIP と imm-probe を別にビルド・clippy し、C ランタイムの import の検査（`.github/workflows/ci.yml:208-` の `cargo metadata` を python で読む段と、`+crt-static` の検査）がある。
- **Source**: `windows-sekka/Cargo.toml`、`grep -c "embed-resource\|winres" windows-sekka/Cargo.lock` → 0、`windows-sekka/imm-probe/src/main.rs`、`.github/workflows/ci.yml`、`windows-sekka/.cargo/config.toml`
- **Confidence**: high
- **Why it matters here**: 新しいビルド依存（embed-resource は MSVC の `rc.exe` を build script で呼ぶ）を入れると、Linux での `cargo test --workspace`・`cargo clippy --target x86_64-pc-windows-msvc`（CLAUDE.md の手元の確かめ）で build script が通るかを確かめる必要がある。imm-probe は `[target.'cfg(windows)'.dependencies]` と非 Windows の `main` の分岐で Linux でもビルドを通しており、同じ型に倣える。

## Finding: windows-sekka は公開タグ v0.13.0 に依存し、M026 で足す C ABI は公開版に無い

- **Claim**: `windows-sekka/server/Cargo.toml` と `tip/Cargo.toml`（dev）は `tag = "v0.13.0"` に依存し、モノレポでは `[patch]` で手元の libsekka 0.14.0（M024・M025 で関数を足した版）が使われている。
- **Source**: `windows-sekka/server/Cargo.toml`、`.cargo/config.toml`、`windows-sekka/Cargo.lock:208-209`
- **Confidence**: high
- **Why it matters here**: M026 で足す関数はモノレポでは使えるが、ミラーした木の単独ビルドは公開 libsekka が追いつくまで通らない（ROADMAP では M028 の範囲）。M026 でタグの版を上げるかどうか、`bump_version.py` を使うかを plan で決める必要がある（CLAUDE.md「版上げは機能の milestone の最後の task」）。

## Finding: CUAS の文脈ではキーを PostMessageW で返す仕組みが既にある（SendInput は無い）

- **Claim**: M025 で、CUAS（IMM32 互換の層）の文脈に限り、本番段で食べて確定を書いた後に元のキー（押しと、その離し）を同じスレッドのメッセージ専用窓経由で `PostMessageW` で返す仕組みが入った（`tip/src/replay.rs`・`tip/src/transitory.rs` の `real_answer`・`tip/src/tsf/replay_window.rs`）。`real_answer` は `!key.is_release` のキーだけを返す対象にする。SendInput の注入はどこにも無い。
- **Source**: `windows-sekka/tip/src/transitory.rs`（`real_answer`）、`windows-sekka/tip/src/replay.rs`、コミット cb95e7c（T008）
- **Confidence**: high
- **Why it matters here**: SandS の離しを文字の確定に替えると、CUAS の文脈でも確定は通常の composition の確定として書かれ、返却の仕組みに乗らない（離しは対象外）。Notepad++ などで Space タップの結果が Linux と同じになるかは、ROADMAP が要求する「milestone の最初の実物の確認」（メモ帳と Edge）とは別に未確認。

## Finding: Space タップと SandS の auto-repeat の扱いは libsekka 側に既にある

- **Claim**: `KeyState::press` は SandS で最初の Space の押しで `space_held` を立て、auto-repeat の押しは `Consume` で飲む（「押しっぱなしのリピートでも1つ」の土台）。sticky の pending 中の BackSpace は取消として飲む。`sekka_context_set_sands`・`sekka_context_set_sticky_key`・`sekka_context_set_trigger_keys`・`sekka_context_set_hint_key_with_modifiers`・`sekka_context_set_selection_keys` は M023・M024 で足されており、サーバはまだどれも（ヒント以外）呼んでいない。
- **Source**: `libsekka/src/key_options.rs` の `press`・`release`、`libsekka/src/capi.rs:2274`（set_trigger_keys）・`2803`（set_sands）・`2842`（set_sticky_key）・`2882`（set_hint_key_with_modifiers）・`1047`（set_selection_keys）
- **Confidence**: high
- **Why it matters here**: 8項目のうちキーと SandS・選択キーは既存の設定関数で当てられ、足す C ABI はキーの文字列の読み取りと転送の設定の2つで済む見込み（ROADMAP どおり）。設定関数の多くは呼ぶたびに held Space と pending sticky を捨てる（doc 記載）ので、読み直しの瞬間の打鍵中の状態は fcitx5-sekka と同じく捨てられる。

## Finding: windows-sekka には README が無く、文書は手順書1つ

- **Claim**: `windows-sekka/` の追跡ファイルの文書は `docs/manual-check.md` だけで、`README.md`・`README.en.md` は無い。手順書には「設定は M026、インストーラは M027 で足す」とある（15 行）。
- **Source**: `git ls-files windows-sekka`、`windows-sekka/docs/manual-check.md:15`
- **Confidence**: high
- **Why it matters here**: ROADMAP の「設定ファイルの書き方と8項目を windows-sekka の文書に書く」の置き場所が決まっていない。憲章は公開サブツリーの `README.md` と `README.en.md` を同じ内容に保つことを MUST としているので、README を新設すると英語版も要る。

## Apparent intent

- Windows 版を「Linux 版と同じ設定・同じ打鍵の結果」に揃え、判断はすべて libsekka に置き、windows-sekka は OS の状態の収集と表示だけにする方向 — `client.rs`・`session.rs` の doc が「判断しない」を繰り返し、M023〜M025 で判断を libsekka の新関数へ移してきた履歴に基づく（推測）。
- M026 は M027（インストーラ・スタートメニュー）・M028（公開）の前の、機能面の最後の milestone — ROADMAP の割り当てに基づく（推測）。

## Open questions for define

- 「後から起きる転送を文字の確定に替える」の対象は SandS の Space の単独タップ（離しの時点）だけか。押しの時点の転送（sticky の後の未消費のキーなど）は従来どおり pfEaten=FALSE でよいか。
- 不正な設定値を「利用者に知らせる」のは誰か（設定のダイアログが保存時に出す／サーバが接続中の TIP にプロトコルで送り TIP のポップアップに出す／両方）。手で書いた config.json の不正値は、ダイアログを開かない限り接続済みの TIP にしか伝えられない。
- プロトコルの版を 4 に上げてよいか。古い TIP（x86 と x64 の両方）と新しいサーバの組み合わせは入れ替えまで「つながりません」になる（手順書で入れ替え順を書くか）。
- キーの文字列の読み取りが受ける名前の範囲（fcitx5 の xkb 名の全部か、設定で現れうる名前と1文字だけか）と、読めない文字列の扱い（その項目を既定値に戻すか、空＝無効にするか。fcitx5 は読めないキーを空の Key にする）。
- 辞書のパスの変更も「次の打鍵から」効かせるか、変換キー・SandS などのキーの設定だけでよいか（辞書の開き直しは owner スレッドの列で打鍵を待たせうる）。
- 設定の文書の置き場所: windows-sekka に README（日英）を新設するか、`docs/` に置くか。
- M026 の終わりに libsekka（と windows-sekka の依存タグ）の版を上げるか。

## Blocked areas

- Windows での実行（TSF・パイプ・AppContainer・CUAS・ダイアログ）— 手元は Linux で、Windows の CI と仮想環境の手確認は走らせていない。Windows 専用のテスト（`server/tests/appcontainer.rs` など）は Linux では 0 件として走る。
- fcitx5-sekka の GoogleTest・E2E・clippy・fmt — 今回は走らせていない（M026 の範囲で Linux 側を変えない前提のため、地図には静的な読みで足りると判断）。
