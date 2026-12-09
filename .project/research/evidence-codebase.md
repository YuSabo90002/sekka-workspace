# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-09（Audited HEAD c7bb533020cae5bea93c90f9da203b9482d66161、M023 の取り込みのマージ。M024 の候補ウィンドウの milestone に向けた棚卸し）
Checks run:
- `cd windows-sekka && cargo test --workspace`（Linux、検証用サイドカー）→ 全通過: protocol 7、server 単体 9、`server/tests/sessions.rs` 5、`server/tests/appcontainer.rs` 0（Windows 専用で Linux では 0 件）、tip 単体 15、`tip/tests/client.rs` 9、tsf-testhost 7。失敗 0。
- `cd libsekka && cargo test`（Linux、検証用サイドカー）→ 全通過: lib 607 passed / 1 ignored、sekka-dict-tool 21、`tests/realtime_guide.rs` 14、`tests/romaji_debt.rs` 3、`tests/slash_separator.rs` 18、`tests/uppercase_rescue.rs` 1。失敗 0。
- fcitx5-sekka の CMake ビルドと ctest、`e2e/` の pytest、Windows のターゲットのビルド・clippy は走らせていない（fcitx5 の開発ヘッダと libsekka の cinstall、Windows のランナーが要る）。これらは unverifiable。M023 の ship の記録では CI run 48270830711 で緑。

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`・nix の dev shell）。libsekka 0.13.0（`libsekka/Cargo.toml:3`、cbindgen＋cargo-c、sled・memmap2）。fcitx5-sekka 0.13.0（`fcitx5-sekka/CMakeLists.txt:2`、C++、`pkg_check_modules(SEKKA ... sekka>=0.13.0)` は 29 行目、GoogleTest）。windows-sekka 0.1.0（workspace: protocol・server・tip・testsupport・tsf-testhost、`windows`/`windows-core` =0.62.2 固定、serde_json でパイプのメッセージ）。E2E は pytest（`e2e/`、47 のテストファイル）。CI は `.github/workflows/ci.yml` の libsekka・fcitx5 系（ubuntu）・commitlint・tools-tests・e2e・nix・libsekka-windows・windows-sekka（windows-latest、ゲート）・windows-sekka-tsf（`continue-on-error: true`、ゲートでない spike）。
- **Entry points**: libsekka の C ABI（`libsekka/src/capi.rs` の `#[no_mangle]` 37 関数、858〜2402 行）。fcitx5-sekka は `SekkaState::keyEvent`（`fcitx5-sekka/src/sekka.cpp:78`）。windows-sekka は `sekka-server.exe`（`server/src/main.rs`）と `sekka_tip.dll`（`tip/src/dll.rs` の COM、`tip/src/tsf/mod.rs` の `TextService`）。
- **Architecture**: 判断は libsekka にある。fcitx5-sekka は libsekka の結果を fcitx5 の入力パネル（client preedit・`SekkaCandidateList`・auxUp）に写す層だが、変換キーの判定・SandS の Space の先回し・`space_is_trigger` の算出・sticky とヒントのキーの keysym への落とし方・ページとラベルの組み立てがまだ C++ 側にある。Windows は TIP（各アプリのプロセス、libsekka をリンクしない）→ 名前付きパイプ（JSON 1 メッセージ 1 要求）→ 利用者ごとの辞書サーバ（所有スレッドで libsekka の C ABI だけを呼ぶ、1 接続 = 1 コンテキスト）。TIP は `OnTestKeyDown` で `TestKey`（`sekka_context_query_key`）、`OnKeyDown` で `ProcessKey`（`sekka_context_handle_key`）を送り、返った commit・preedit・cursor を同期の edit session で composition に書く。
- **Conventions**: 公開サブツリーのコメントは英語、文書・e2e・コミットは日本語。Rust の `unsafe` は FFI 境界に限り各ブロックに `// SAFETY:`（windows-sekka は全箇所で守られている。例 `server/src/session.rs:31-36`）。TIP の COM メソッドは `guard(...)` でパニックを HRESULT に変える（`tip/src/tsf/mod.rs:228` ほか）。TIP の状態は `RefCell` で、TSF への呼び出しをまたいで借用しない（`tip/src/tsf/mod.rs:6-9`）。判断は OS 非依存の層（`tip/src/client.rs`・`cursor.rs`・`modifiers.rs`・`start_policy.rs`）に置き Linux で単体テストし、TSF の層は写すだけ。C ABI は「既存の関数の形と意味を変えない、足すだけ」で、新しい関数は NULL・パニックで 0／既定値を返す形（`capi.rs` 全体）。fcitx5-sekka は libsekka のヘッダを使わず手書きの `extern "C"` 宣言（`fcitx5-sekka/src/sekka.h:40-117`）。コミットは Conventional Commits と GSD Path の件名（`T###:`・`build:` など）で、`tools/commitlint.py` が判定。
- **Maturity**: libsekka は成熟（Linux で 664 件のテスト、Windows の CI ジョブあり）。fcitx5-sekka は v0.13.0 公開済みで GoogleTest 12 ファイルと E2E 47 ファイル。windows-sekka は M023 の walking skeleton: 登録・キーの2段・composition・確定してから素通し・サーバの起動・切断の知らせまで。表示属性・候補ウィンドウ・ガイド・UIElement・設定は無い。手確認の手順書 `windows-sekka/docs/manual-check.md` は表の合否欄がリポジトリ内では空で、結果は PR #24 のコメントにある（MANIFEST の証拠の列）。
- **Recent activity**: 2026-11-01 以降のコミットで触れたファイル数は `.project` 962、fcitx5-sekka 94、libsekka 90、windows-sekka 58、e2e 44。直近は M023（T001〜T012）: 憲章 6.2.0、libsekka の Windows 対応とキーの C ABI（T003、`capi.rs` +1380 行）、windows-sekka の新設（T004・T005）と patch wave 5・6（GetKeyState・静的 CRT・サーバの起動判定・手順書）。HEAD は PR #25 のマージ c7bb533。

## Finding: Windows のサーバはヒントのキーを設定しておらず、いまの Windows では `;` で絞り込めない

- **Claim**: `windows-sekka/server/src/session.rs` が呼ぶ設定の関数は `sekka_context_set_dictionaries` だけで、`sekka_context_set_hint_key`・`set_key_options`・`set_selection_keys`・`set_trigger_keys` を呼ばない。libsekka の新しいコンテキストはヒントのキーが 0（無効）で始まる（`capi.rs:977-978` の doc「A new context starts as if called with 0」）。fcitx5 の既定 `;` は fcitx5-sekka の設定（`fcitx5-sekka/src/sekkaconfig.h` の `hintKey` 既定 `semicolon`）から `applyKeyOptions`（`sekka.cpp:882-885`）で渡されている。選択キーは libsekka の既定 `asdfjkl`、変換キーは既定 Ctrl+j なので、そちらは何もしなくても fcitx5 の既定と一致する。
- **Source**: `windows-sekka/server/src/session.rs:23-38`、`grep -rn "sekka_context_set_" windows-sekka` → session.rs:35 の 1 件のみ、`libsekka/src/capi.rs:960-1006`
- **Confidence**: high
- **Why it matters here**: M024 の成功基準 3（`Kandou;aida` + Ctrl-J → 間道）は、サーバが接続ごとにヒントのキー `;` を設定しないと満たせない。M026 の設定より前に、既定の値をどこで持つか（サーバの定数か、libsekka 側の既定を変えるか。後者は既存の関数の意味を変えるので FFI 規約に触れる）を決める必要がある。

## Finding: パイプのプロトコルは commit・preedit・cursor しか運ばず、候補・ページ・ラベル・ガイド・状態の項目が無い

- **Claim**: `Output` は `eaten`・`forward`・`commit`・`preedit`・`cursor` だけ（`protocol/src/lib.rs` の `struct Output`）。`Request` は `Hello`・`TestKey`・`ProcessKey`・`Reset` だけで、候補のクリック（index で選んで確定）、UI からのページ送り、時間切れ後のガイドの取り直しに当たる要求が無い。`PROTOCOL_VERSION = 1` で、サーバは版が違う `Hello` を `Response::Error` で拒む（`server/src/session.rs:47-53`）。
- **Source**: `windows-sekka/protocol/src/lib.rs:31,57-118`、`windows-sekka/server/src/session.rs:44-56`
- **Confidence**: high
- **Why it matters here**: 候補ウィンドウ・ガイド・表示属性・クリックでの確定はすべてプロトコルの拡張を要する。版の厳密一致なので、TIP の DLL とサーバの exe を別々に入れ替えた手確認の途中では Error になる（手順書で両方を置き直す前提を書く必要）。TIP 側に時間で動く要求（ガイドの残り時間のタイマー → サーバへ問い直し → 非同期の edit session）を足すのは M024 が初めて。

## Finding: 表示属性の「入力中」と「変換対象」を分ける状態を C ABI から読む関数が無い

- **Claim**: libsekka の Rust 側には `ConversionState`（Input／Converting／Selecting、`context.rs:64-73`）と `has_staged_candidate()`（`context.rs:1004`）があるが、C ABI には `sekka_context_get_candidate_count`（Selecting のときだけ > 0）と `sekka_context_is_registering` しかなく、「第1候補をプリエディットに置いた状態」（コミット表示状態）を外から判別する関数が無い。fcitx5-sekka はプリエディットを書式なしの 1 区間で出しており（`sekka.cpp:272-282`、`Text::append` に書式フラグなし）、Linux 版も入力中と変換対象の見た目を分けていない。
- **Source**: `libsekka/src/context.rs:64-73,989,1004`、`libsekka/src/capi.rs:1705-1716`、`fcitx5-sekka/src/sekka.cpp:266-283`
- **Confidence**: high
- **Why it matters here**: ROADMAP の M024 の C ABI の追加の列挙（ページ・ラベル・ページ送り・sticky とヒントのキー）に状態の問い合わせは入っていないが、成功基準 4（入力中と変換対象のプリエディットの見た目が違う）はサーバがその状態を知らないと満たせない。サーバ側で判定すると「サーバは変換の判断をしない」（`server/src/session.rs:5-9` の doc）と憲章の責務分離に反するので、libsekka に問い合わせの関数を足すことになる見込み。scope に足すかを define で決める必要がある。

## Finding: ページとラベルの組み立ては fcitx5-sekka の `SekkaCandidateList` にあり、libsekka は「ページの先頭は `(index / len) * len`」を doc で求めるだけ

- **Claim**: ページの大きさ（選択キーの文字数）・ページの先頭・総ページ・現在ページ・ラベル（`"a. "`）・UI からのページ送り（`moveToPage` が `sekka_context_select_candidate` で先頭を選ぶ）は `fcitx5-sekka/src/sekkacandidatelist.cpp:33-216` にある。選択キーの文字列は fcitx5-sekka が設定から2か所で読む（`applyKeyOptions` で libsekka に渡し、`attachCandidateList` で `SekkaCandidateList` に渡す。`sekka.cpp:315-330,886-890`）。libsekka の `sekka_context_set_selection_keys` の doc がフロントエンドに `(index / len) * len` の計算を求めている（`capi.rs:1013-1020`）。GoogleTest の `candidate_list_test.cpp`（5件）と `selection_keys_test.cpp`（ページ・ラベル・UI のページ送りを含む）がこの C++ の組み立てを確かめている。
- **Source**: `fcitx5-sekka/src/sekkacandidatelist.cpp`、`fcitx5-sekka/src/sekka.cpp:304-331,862-891`、`fcitx5-sekka/test/candidate_list_test.cpp:43-108`、`fcitx5-sekka/test/selection_keys_test.cpp:98-169`
- **Confidence**: high
- **Why it matters here**: B5・B6 の関数を足して乗り換えると、これらの GoogleTest は C++ の組み立てを直接打鍵していて書き換え・置き換えの対象になる（LESSONS 013: 置き換える動きを打鍵する箇所から files を決める）。E2E の `test_candidate_paging.py`・`test_candidate_ui.py` が「期待値を変えずに通る」守りになる。

## Finding: sticky・ヒントのキーの既存の設定関数は keysym だけを受け、修飾付きを 0 に落とす判断は fcitx5-sekka にある

- **Claim**: `sekka_context_set_key_options(ctx, sands, sticky_keysym, space_is_trigger)` と `sekka_context_set_hint_key(ctx, hint_keysym)` は修飾を受けない。修飾付きのキーを 0（無効）にする判断と `space_is_trigger` の算出は `SekkaEngine::applyKeyOptions`（`sekka.cpp:866-885`）にある。M023 の `sekka_context_set_trigger_keys` は `space_is_trigger` を自分で算出して `keys.set_space_is_trigger` に渡すので（`capi.rs:2271-2273`）、`set_key_options` と最後に呼んだ方が勝つ（`capi.rs:2234-2236` の doc）。fcitx5-sekka はまだ `set_trigger_keys`・`handle_key` を呼ばず、`sekka_context_trigger`・`process_key_event` を自分で振り分けている（`sekka.cpp:157-171`、`normalizedTriggerKeys` は 852 行）。
- **Source**: `libsekka/src/capi.rs:911-1006,2216-2276`、`fcitx5-sekka/src/sekka.cpp:157-171,852-891`、`fcitx5-sekka/src/sekka.h:56-117`（手書きの宣言に M023 の4関数が無い）
- **Confidence**: high
- **Why it matters here**: fcitx5-sekka の乗り換えでは、`set_key_options` と `set_trigger_keys` の呼ぶ順で `space_is_trigger` がどちらの値になるかを揃える必要がある（SandS＋Space が変換キーの組み合わせ）。`e2e/test_sands_sticky.py`・`test_config_trigger_key.py`・`test_hint_narrowing.py` が守りの候補。

## Finding: 版上げのコマンドは windows-sekka の Cargo.lock を書き換えず、windows-sekka の CI は `--locked` で走る

- **Claim**: `tools/bump_version.py` が書き換えるのは `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・SONAME の箇所・fcitx5-sekka の版と要求版だけで（`tools/bump_version.py:2-16,36-41`）、`windows-sekka/Cargo.lock` の `sekka` の `version = "0.13.0"`（208-209 行、`[patch]` で `libsekka/` の path に差し替わったもの）は対象外。CI の windows-sekka ジョブは `cargo clippy ... --locked`・`cargo build ... --locked`・`cargo test ... --locked`（`ci.yml:185,198,200,248`）。windows-sekka の3つの Cargo.toml は `sekka = { git = ".../libsekka", tag = "v0.13.0" }`（server・tip の dev-dependencies・tsf-testhost）。
- **Source**: `tools/bump_version.py:1-60`、`windows-sekka/Cargo.lock:208-211`、`.github/workflows/ci.yml:185-248`、`windows-sekka/server/Cargo.toml`・`tip/Cargo.toml`・`tsf-testhost/Cargo.toml`、`.cargo/config.toml`
- **Confidence**: medium（版が変わった path の依存で `--locked` が落ちるのは Cargo の通常の振る舞いだが、ここでは走らせて確かめていない）
- **Why it matters here**: M024 の最後の版上げ（成功基準 8）で libsekka を 0.14.0 などにすると、`windows-sekka/Cargo.lock` を合わせないと Windows の CI（成功基準 7）が落ちうる。版上げの task の files に `windows-sekka/Cargo.lock` を入れるか、`bump_version.py` を直すかを plan で決める。

## Finding: M023 で足した C ABI の4関数は libsekka の README にも fcitx5-sekka の手書き宣言にも無く、公開済みの v0.13.0 タグにも無い

- **Claim**: `libsekka/README.md`・`README.en.md` には C ABI の関数の節が無い（`sekka_` の出現は deb のファイル名の2件だけ）。`sekka_context_set_trigger_keys`・`handle_key`・`query_key`・`sekka_keysym_from_windows_key` は T003（e26b379）で 0.13.0 の版上げ（2159d6b、M022）の後に足された。windows-sekka は公開タグ `v0.13.0` を git 依存に持ち、モノレポの中だけ `[patch]` で手元の libsekka を使う（`.cargo/config.toml`）。
- **Source**: `grep -n "sekka_" libsekka/README.md`、`git log --oneline -- libsekka/Cargo.toml`、`.cargo/config.toml`
- **Confidence**: high
- **Why it matters here**: 成功基準 8 の「足した関数を日英の README に同じ内容で書く」は README に C ABI の節を初めて作ることになる。M023 の4関数も同じ節に入れるかは define で決めること。windows-sekka の公開ミラーの単独ビルドは、新しい関数を含む libsekka のタグが出るまで通らない（M028 の範囲だが、M024 の版上げが前提になる）。

## Finding: TIP には表示属性・UIElement・候補ウィンドウの土台が無く、知らせのポップアップの位置は `GetTextExt` でなくキャレットから取る

- **Claim**: 登録するカテゴリは `GUID_TFCAT_TIP_KEYBOARD`・`TIPCAP_IMMERSIVESUPPORT`・`TIPCAP_SYSTRAYSUPPORT` の3つだけ（`tip/src/register.rs:29-38`）。`GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER`・`GUID_TFCAT_TIPCAP_UIELEMENTENABLED` の登録、`ITfDisplayAttributeProvider`、`ITfUIElementMgr` の呼び出しは無い。`TextService` が実装するのは `ITfTextInputProcessorEx`・`ITfThreadMgrEventSink`・`ITfThreadFocusSink`・`ITfKeyEventSink`・`ITfCompositionSink`（`tsf/mod.rs:45-52`）。edit session は `Write`（確定と preedit）と `End` だけで、範囲に属性を付けない（`tsf/edit.rs:23-29`）。知らせのポップアップ（`tsf/notice.rs`）は owned window・`WS_EX_TOOLWINDOW|TOPMOST|NOACTIVATE`・`WM_MOUSEACTIVATE` で `MA_NOACTIVATE`・GDI・thread_local の HWND という候補ウィンドウと同じ条件で作られていて、位置は `GetGUIThreadInfo` のキャレット → 所有ウィンドウの左上 → マウスの位置の順（`notice.rs:199-228`）。`ITfContextView::GetTextExt` はどこでも使っていない。
- **Source**: `windows-sekka/tip/src/register.rs:29-70`、`windows-sekka/tip/src/tsf/mod.rs:45-52`、`windows-sekka/tip/src/tsf/edit.rs`、`windows-sekka/tip/src/tsf/notice.rs:1-60,199-237`
- **Confidence**: high
- **Why it matters here**: 候補ウィンドウはポップアップの作り方を流用できるが、位置は composition の範囲から `GetTextExt` で取る新しい経路が要る（ROADMAP の Risks の Edge とメモ帳の差）。表示属性は provider の COM クラスとカテゴリ登録が増えるので、登録・削除（`regsvr32`）の手確認の行も増える。

## Finding: TIP のキーの経路は完全に同期で、TIP にはタイマーも非同期の edit session の発行元も無い

- **Claim**: `process_key` は `Client::process_key` の結果を `TF_ES_SYNC` の edit session で書く（`tsf/mod.rs:107-112,148-165`）。非同期（`TF_ES_ASYNCDONTCARE`）は composition を終えるときだけ（`tsf/mod.rs:120-130`）。`SetTimer` を使うのは知らせのポップアップを閉じる WM_TIMER だけ（`notice.rs:82,122,237`）。1 キーの予算は全部の呼び出しで 100ms（`client.rs:24`）。
- **Source**: `windows-sekka/tip/src/tsf/mod.rs:95-165`、`windows-sekka/tip/src/client.rs:22-25`、`windows-sekka/tip/src/tsf/notice.rs`
- **Confidence**: high
- **Why it matters here**: ガイドを時間で消すには、キーの無いときにタイマーから文書へ書く（または候補ウィンドウと同じポップアップを消す）経路を新しく作る。ガイドの置き場所（ROADMAP の Open question）でこの経路の形が変わる: composition の中に出すなら非同期の edit session が要り、ポップアップに出すなら edit session は要らない。

## Finding: Windows のサーバの統合テストは KEYSTROKE_TABLE の5行と接続の分離だけで、選び直し・候補・ヒントの打鍵は無い

- **Claim**: `server/tests/common/mod.rs:27-33` の表は `kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` の5行。`sessions.rs` は Ctrl-J → Enter とつなぎの分離だけ。テスト用のマスター辞書は `Fixture::new` が小さな辞書を書く（`common/mod.rs:35-60`）。`tip/tests/client.rs` も Ctrl-J・Enter・Tab と時間切れ・切断の9件。
- **Source**: `windows-sekka/server/tests/common/mod.rs:27-60`、`windows-sekka/server/tests/sessions.rs`、`windows-sekka/tip/tests/client.rs`
- **Confidence**: high
- **Why it matters here**: 成功基準 7 の打鍵列（ページ・ラベル・選び直し・文字種・ヒント）を足すには、テスト用の小さな辞書に7件を超える候補を持つ読み（ページ送りの確認）と `かんどう`・`あいだ`（間道の絞り込み）の見出しを足す必要がある。

## Finding: 第1候補の表示とその Ctrl-U・Ctrl-I・Ctrl-K は候補ウィンドウを開かずに preedit が替わるだけで、Windows でも今の経路で写る見込み

- **Claim**: README の操作表のキー（Ctrl-N・Ctrl-P・Esc・Ctrl-G・BackSpace・Ctrl-A など）の判断はすべて libsekka の `process_key_event` の中にあり、サーバは `sekka_context_handle_key` に渡すだけ。TIP の `Client` は Ctrl 付きのキーも `TestKey` で問い合わせ、`SEKKA_KEY_EAT` なら食べる。したがって preedit で写る分（第1候補の表示中の Ctrl-K → カンジ など）は M023 の経路で既に動く見込みで、足りないのは候補ウィンドウの表示とヒントのキーの設定。
- **Source**: `libsekka/src/capi.rs:2276-2313`（`handle_key_event`）、`windows-sekka/server/src/session.rs:58-89`、`windows-sekka/tip/src/client.rs`
- **Confidence**: medium（Linux の単体・結合テストからの推論。Windows の実機での Ctrl-U など個別のキーは確かめていない）
- **Why it matters here**: M024 の Windows の作業の多くは「判断を足す」ではなく「表示を写す」になる（program SYNTHESIS の For the planner と一致）。サーバの統合テストで先に打鍵列を通しておけば、表示の作業と切り分けられる。

## Apparent intent

- libsekka を唯一の判断の場にし、fcitx5-sekka と windows-sekka をどちらも「キーを渡して結果を写すだけ」の薄い層にそろえようとしている — 根拠: program SYNTHESIS の B1〜B6、M023 の `handle_key`／`query_key` の doc（「a frontend that keeps no decisions of its own」、`capi.rs:2278-2280`）、`server/src/session.rs:5-9`。
- Windows の候補ウィンドウは M023 の知らせのポップアップと同じ自前の Win32 ポップアップの系統で作り、後の単語登録（M025）の表示にも同じ置き場所を流用するつもりである — 根拠: `tsf/notice.rs` の作り、ROADMAP M024 の Scope out と Risks。
- 版の運用は libsekka と fcitx5-sekka を同じ版でそろえ、windows-sekka は公開タグへの git 依存＋モノレポ内の `[patch]` で、公開の順を libsekka → windows-sekka にする形 — 根拠: `.cargo/config.toml`、`windows-sekka/*/Cargo.toml`、`tools/bump_version.py`。

## Open questions for define

- 表示属性の「変換対象」を判別するための libsekka の状態の問い合わせ関数（第1候補の表示中・選び直し中か）を M024 の C ABI の追加に入れてよいか。ROADMAP の M024 の列挙には無い。
- Windows のヒントのキー `;` の既定を、M026 の設定まではサーバの定数で接続ごとに `sekka_context_set_hint_key` に渡す形でよいか（libsekka の新しいコンテキストの既定 0 は変えない）。
- 版上げの task で `windows-sekka/Cargo.lock` を合わせることと、windows-sekka の git 依存のタグ（`v0.13.0`）を新しい版に書き換えるかどうか（書き換えると公開前のタグを指す）。
- libsekka の README に新しく作る C ABI の節に、M024 で足す関数だけを書くか、M023 で足した4関数（`set_trigger_keys`・`handle_key`・`query_key`・`keysym_from_windows_key`）も入れるか。
- プロトコルの版を 2 に上げたとき、手確認で古い TIP と新しいサーバが混ざった場合の扱い（いまは Error の応答で、TIP は知らせを出すか）を成功基準や手順書で触れるか。

## Blocked areas

- fcitx5-sekka のビルド・ctest と `e2e/` — 検証用サイドカーに libsekka の cinstall と fcitx5 の開発環境を用意しておらず、走らせていない（静的な読みだけ）。
- Windows のターゲット（TIP・サーバのビルド、clippy、AppContainer のテスト、tsf-testhost）— Linux では走らない。M023 の CI run 48270830711 の緑は ship の記録からの引用で、この棚卸しでは再現していない。
- `windows-sekka/docs/manual-check.md` の手確認の結果 — リポジトリ内の表は空で、結果は PR #24 のコメント（ネットワーク先）にあり、読んでいない。
