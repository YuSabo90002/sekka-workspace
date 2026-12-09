# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 4

Inspection mode: immutable patch（レビュー基点 3edfb0a3b218c8d1d8bc49d0694704a6ac5d6c2f の読み取り専用の結合 checkout。各 task は記録された base と landing commit の不変オブジェクトを `git show`／`git diff` で直接見た）。同一性の確認: T003 の `e26b379^` = `e6cf4f8`（記録 base と一致）、T004 の `36a3dfb^` = `e26b379`（一致）。T001 の `e6cf4f8^` は `eaa1546`（`.project/` だけのコミット）で、`git diff 4d2cfc8 eaa1546 -- .specify/memory/constitution.md CLAUDE.md` は空。T002 の `585dde3^` は `e6cf4f8` で、`git diff 4d2cfc8 e6cf4f8 --` T002 の宣言ファイル7つは空。よって各パッチを記録 base に当てた結果の blob は landing commit の blob に等しい。wave 1 の4つの task file は `git diff 36a3dfb 3edfb0a` で変化なし（契約本文は前回レビュー時と同じ）。Verify の証拠は各 task の Log の orchestrator Verify と `.git/gsd-path/dispatch/gsd-path-M023/T00N/manual-*/verify.json`（4件とも `exit_code` 0、base は記録 base と一致）。task Verify・project Verify は再実行していない。Windows の CI と仮想環境の証拠は PLAN.md 「証拠の出どころ」が PR の CI と作者の VM に割り当てており、未到来を失敗には数えない。再レビューの理由: build recovery で INTENT に訂正 C3（E11）・C4（E7）が入った。どちらも SC5・SC6 の Edge で、この wave が持つ SC1・SC7・SC8・SC9 の文と Edge／Prohibitions の行は変わっていない。C3・C4 は PLAN.md `## Wave 6` の T011・T012 が届ける。

## T001 — 憲章を 6.2.0 に改訂し（windows-sekka の規約・Windows のゲート・DOCS-AUDIT: pass

- ✅ T001/AC1 — verify.json（manual-2026-12-07T211938+0000、base 4d2cfc8）exit 0。`git show e6cf4f8 -- .specify/memory/constitution.md`: `**Version**: 6.2.0`、構成図の `└── windows-sekka/`、`tools/` 行に `bump_version.py`（#1）、品質ゲートの表の見出し `| ゲート | libsekka | fcitx5-sekka | windows-sekka |` と `windows-latest` の Windows 行、原則 III の Windows の節（`ITfCandidateListUIElement`・owned window・DPI・`EVENT_OBJECT_IME_*`・エラーのポップアップ）、原則 I の windows-sekka の `unsafe` の範囲と `// SAFETY:`、原則 IV の `WorkingSetSize`／`PrivateUsage` と 45MB・200ms・100ms、FFI 境界規約の「新しい関数として足すだけ」、開発ワークフローのブランチ保護の文（#3）。
- ✅ T001/AC2 — `CLAUDE.md` の差分に `| windows-sekka/ |` の行、`tools/` の行に `bump_version.py` と `commitlint.py`（#4）。1行目の `@.specify/memory/constitution.md` は不変。
- ✅ T001/AC3 — 5ms・1ms の文と fcitx5-sekka の既存の規定は不変（ゲートの表は列の追加で旧行を保持）。`git show --stat e6cf4f8` は `.specify/memory/constitution.md`・`CLAUDE.md`・T001 の task file だけで `windows-sekka/` に触れない。
- ✅ T001/AC4 — `.project/research/DOCS-AUDIT.md` の User rulings #1・#3・#4 の Planned は `T001`。PR の承認コメントは PLAN.md 「作者の操作でだけ満たせるもの」に割り当てられた作者の操作で、この時点では未到来（設計どおり）。
- ✅ T001/IF1 — 原則 III 「エラーの伝え方」の段落が Interface contract（接続の失敗・応答の時間切れ・切断・`Response::Hello` の `notice`、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE` の owned popup、日本語1行を約5秒、状態の変化ごとに1回、キーは素通し、黙った素通しの禁止、ファイル・ログ・ネットワークに出さない）を写している。

Warnings (non-blocking):
- task file の YAML の `title:` は ` #1` で注釈として切れ、パース後の値は `DOCS-AUDIT` で終わる。見出しはパース後の値を使った。` #` を含む title は引用符で囲むこと。
- orchestrator Verify の Log 行の日付（2026-12-07、UTC）と coder 行（2026-12-08、JST）が食い違う。表記だけ。

Contract violations (blocking):
- none（task file の変更は `status`・`agent`・`base` と Log の追記だけ）

## T002 — libsekka を Windows に対応させる（Windows のターゲット、is_lock_contention の ERROR_LOCK_VIOLATION、ルート CI の libsekka-windows ジョブ）: pass

- ✅ T002/AC1 — `rust-toolchain.toml` の差分は `targets = ["x86_64-pc-windows-msvc"]` の1行だけで channel は `1.100.1` のまま。verify.json（base 4d2cfc8、exit 0）は sysroot の Windows の rustlib の存在と `cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings` を含む。
- ✅ T002/AC2 — `.github/workflows/ci.yml` に `libsekka-windows`（`windows-latest`、working-directory `libsekka`、fmt・`clippy --all-targets -- -D warnings`・`build --release`・`test --all`、`continue-on-error` なし）を追加。Verify の YAML の確認で `on:` と既存6ジョブは 205d4f2 と一致。Windows での緑は計画どおり PR の CI の証拠。
- ✅ T002/AC3 — `user_dict.rs` で `is_lock_contention_message` に分け、Linux の条件（接頭辞 + `WouldBlock`）は不変、`Os { code: 33,` は `#[cfg(windows)]` の中だけ（安全な std のみ）。既存の3つのロック待ちのテストは不変で cfg に入っていない。`is_lock_contention_accepts_the_windows_lock_violation` は `#[cfg(windows)]` で Windows ターゲットの clippy がコンパイルする。`sekka-dict-tool.rs` の `open_raw` も同じ規則。
- ✅ T002/AC4 — verify.json: `user_dict` 40 passed / 1 ignored、`sekka-dict-tool` 21 passed、fmt・clippy 緑、`git diff --quiet 205d4f2 -- fcitx5-sekka e2e`。`git show --stat 585dde3` に `libsekka/src/capi.rs` は無い。
- ✅ T002/IF1 — T002 後のジョブの並びは `libsekka, fcitx5-sekka, commitlint, tools-tests, e2e, nix, libsekka-windows` で、`test_root_ci_jobs` も同じ並びを期待する。

Warnings (non-blocking):
- `flake.nix` と `immutable_dict.rs` は宣言されたが変更なし（coder は静的に Windows 固有の修正は不要と記録）。実の証明は PR の CI の `libsekka-windows` ジョブ。

Contract violations (blocking):
- none

## T003 — libsekka の C ABI に変換キーの集合の設定・変換キーの判定込みの入口・状態を変えない問い合わせ・Windows のキーの写像を足す: pass

- ✅ T003/AC1 — verify.json（manual-2026-12-07T213125+0000、base e6cf4f8、exit 0）: lib のテスト 607 passed / 1 ignored。`query_matches_production_for_every_key_in_every_state`（D-12 の flush の前後を含む11状態 × 約120キー、押下と離し、3つの判定すべてに到達することを assert）、`query_matches_production_before_and_after_the_d12_flush`、`windows_key_map_vk_0x21_to_0x2e_never_become_symbols` ほか `windows_key_map_*`、`trigger_keys_*`、`handle_key_*` を含む。
- ✅ T003/AC2 — `query_leaves_state_unchanged_in_every_state`・`query_leaves_state_unchanged_and_learns_nothing`（問い合わせ前後の候補順が同じで、本番の Enter では 感じ を学習する）・`query_leaves_state_unchanged_for_registration_enter` が通過。実装は `SekkaContext::fork_without_learning` と `Dictionary` の書き込みメソッドをすべて無効にする `NoLearningDictionary` で、元の `ctx` は `&` で借りるだけ。
- ✅ T003/AC3 — `SEKKA_KEY_PASS/EAT/COMMIT_AND_FORWARD` = 0/1/2 と4つの `#[no_mangle] pub unsafe extern "C"` 関数が契約のシグネチャどおり。Verify の正規表現の確認で既存33関数のシグネチャは不変、`cargo cinstall` のヘッダに7つの名前（Log の出力末尾に cbindgen のヘッダ生成）。
- ✅ T003/AC4 — `handle_key_event` の順: 単独の修飾 → 0、離し → `process_key_event(…, true)`、SandS の無修飾 Space → 押下の経路、正規化した変換キーの一致 → `trigger_key_event`、それ以外は押下の経路。既存の `sekka_context_process_key_event`／`sekka_context_trigger` の本体は同じ論理のまま内部関数に抜き出しただけ。`handle_key_follows_the_fcitx5_order_for_every_key_in_every_state` が通過。
- ✅ T003/AC5 — verify.json: `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo test` 緑、`git diff --quiet 205d4f2 -- fcitx5-sekka e2e`。`capi.rs` のテストの差分は `mod tests` の末尾への追加だけで既存のテストを変えていない。
- ✅ T003/IF1 — `libsekka/src/capi.rs` のシグネチャが修復後の契約と一致（`*mut`／`*const SekkaContextFfi`、`u32` の keysym・modifiers、`c_int` の is_release、変換キーは `*const u32` + `usize` の平坦な組、Windows の写像は8引数）。
- ✅ T003/IF2 — 「意味」の節は下の4関数（IF3〜IF6）で実装され、それぞれ英語の doc コメントと `# Safety` を持つ。
- ✅ T003/IF3 — `sekka_context_set_trigger_keys` は NULL の ctx・`count > 16`・`count > 0` で NULL の keys に 0 を返し集合を変えない（`trigger_keys_rejects_bad_arguments_and_keeps_the_set`）。既定は `(0x6A, 0x4)`（`trigger_keys_default_is_ctrl_j_in_either_case`）。無修飾 Space の有無は `KeyState::set_space_is_trigger` に伝わる（`trigger_keys_with_space_make_a_sands_tap_convert`）。
- ✅ T003/IF4 — `sekka_context_handle_key` は `handle_key_event` の 1/0 を返し、NULL・パニックは 0（`handle_key_ignores_lone_modifiers_and_null`）。出力・forward・プリエディットは既存の getter のまま。
- ✅ T003/IF5 — `sekka_context_query_key` は 0／1+forward なし／1+forward を PASS／EAT／COMMIT_AND_FORWARD に写し、NULL は PASS（`query_matches_production_on_a_null_context`）、状態は不変（T003/AC2）。
- ✅ T003/IF6 — `sekka_keysym_from_windows_key` は OS の API を使わない純関数 `key_map::keysym_from_windows_key` を包み、成功時だけ `out_*` に書き、NULL の出力先や keysym が無いときは 0（`windows_key_map_keys_without_a_keysym_and_null_outputs`）。

Warnings (non-blocking):
- Verify の `printf "%s\n" "$L" | grep -qE …` は `set -o pipefail` の下で SIGPIPE（141）により偽の失敗を起こしうる（coder の1回目がこれで落ちた）。安全側に倒れる（偽の通過は起きない）ので criterion は損なわれない。後の Verify では `grep -qE … <<<"$L"` を使うこと。
- `fork_without_learning` の `#[allow(clippy::arc_with_non_send_sync)]` には憲章どおりインラインの理由がある。

Contract violations (blocking):
- none

## T004 — windows-sekka を新設し、x64 の辞書サーバ（libsekka を rlib でリンク・所有スレッド・利用者ごとの SDDL 付きパイプ）とプロトコル、[patch]、ルート CI の windows-sekka ジョブ（打鍵表と AppContainer の接続）を作る: pass

- ✅ T004/AC1 — `ci.yml` に `libsekka-windows` の後ろへ `windows-sekka` を追加: `windows-latest`、working-directory `windows-sekka`、fmt、`clippy --workspace --all-targets --locked -- -D warnings`、`cargo metadata --locked` で `sekka` の source が null・manifest が `../libsekka/Cargo.toml` であることを確かめる手順、debug と release の `build --workspace --locked` の後に `test --workspace --locked -- --show-output`、`upload-artifact@v4`、`continue-on-error` なし。テストに `keystroke_table_over_the_pipe`／`e14_connections_stay_apart_over_the_pipe`（`#[cfg(windows)]`、sessions.rs）と `appcontainer_client_reaches_the_server`（appcontainer.rs）を含む。verify.json（base e26b379、exit 0）は `on:` と既存ジョブの不変と、手元の `cargo metadata --offline --locked` での `[patch]` の効きを確かめた。Windows での緑は計画どおり PR の CI の証拠。
- ✅ T004/AC2 — `e14_connections_stay_apart_in_process` が Verify で通過（交互に打つ2接続が単独のときと同じ、プリエディット 漢字・行う）。パイプ版は `#[cfg(windows)]` で Windows ターゲットの clippy がコンパイル。
- ✅ T004/AC3 — `keystroke_table_in_process` が通過: kanji/Kanji/kanJi/OkonaU/KAnji が Ctrl-J の後に かんじ/漢字/感じ/行う/漢字、カーソルは末尾、Enter で `Output { eaten: true, forward: true, commit: <word>, preedit: "" }`。
- ✅ T004/AC4 — `windows-sekka/protocol/src/lib.rs:214` の `pipe_sddl` は `D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;<user>)(A;;GRGW;;;AC)S:(ML;;NW;;;LW)`。`sddl_*` の3テストが通過（protocol 7 passed）。
- ✅ T004/AC5 — `[workspace.dependencies]` に `windows = "=0.62.2"`、`windows-sekka/Cargo.lock` をコミット、license `GPL-3.0-or-later` を各 member が継承。Verify の grep で `server/src` に `capi` 以外の `sekka::` の使用も `TcpStream|TcpListener|UdpSocket` も無い。
- ✅ T004/AC6 — verify.json: `cargo fmt --all --check`、host と `--target x86_64-pc-windows-msvc` の clippy、`cargo test --workspace`（protocol 7、server lib 9、sessions 5 passed）、ルートの `.cargo/config.toml` の下での libsekka の build と `test --no-run`、tools の pytest。
- ✅ T004/AC7 — `windows-sekka/testsupport/src/main.rs:157` が `[SPIKE] child-token appcontainer={…} integrity=0x{…}` を出す（失敗版は :159）。CI は `--show-output` でテストを走らせるのでログに残る（記録だけ）。
- ✅ T004/IF1 — ジョブの並びは `…, nix, libsekka-windows, windows-sekka` になり、`test_root_ci_jobs` と一致。
- ✅ T004/IF2, T004/IF3, T004/IF4, T004/IF5, T004/IF6, T004/IF7 — サーバは T003 の capi を契約どおりに使う（`session.rs` が `SEKKA_KEY_EAT`／`SEKKA_KEY_COMMIT_AND_FORWARD`／それ以外→`Verdict::Pass` に写し、`sekka_keysym_from_windows_key`・`sekka_context_query_key`・`sekka_context_handle_key` を呼ぶ）。シグネチャと意味は T003/IF1〜IF6 で確認済み。
- ✅ T004/IF8 — `sekka-protocol` は `PROTOCOL_VERSION = 1`、`KeyInput`（公開フィールド7つ）、`Request {Hello, TestKey, ProcessKey, Reset}`、`Verdict {Pass, Eat, CommitThenForward}`、`Output`（eaten・forward・commit・preedit・cursor）、`Response {Hello{version, notice}, Verdict, Output, Error}`、encode/decode、`CallError {Timeout, Disconnected, Protocol}`、`Transport`、`Endpoint {pipe_name, instance_name}` と `for_user`、`pipe_sddl`、`#[cfg(windows)]` の `current_user_sid`／`PipeClient::connect`／`impl Transport for PipeClient` を公開する。
- ✅ T004/IF9 — `ServerConfig` は `Default` を derive し `master_dict`・`user_dict`・`reply_delay` を持つ。`Server::start`／`connect_in_process`／`shutdown`、`InProcessConnection: Transport` で Drop が閉じる。テストの exe の探し方: 契約は `current_exe()` の親の親（`target/<profile>/`）。cargo 1.100.1 はテストの exe を `target/<profile>/build/<pkg>/<hash>/out/` に置くので、`windows-sekka/server/tests/common/mod.rs:191` の `target_dir()` は `current_exe()` の祖先から `sekka-server.exe` のあるフォルダを探し、無ければ親の親に戻る。結果は契約の意図する `target/<profile>/` で、`target_dir_holds_the_server_exe` が Linux で通過。契約を満たすと判断。

Warnings (non-blocking):
- C3 で置き換わった文言: `windows-sekka/server/src/lib.rs:7` の doc コメント「One server runs per user, at medium integrity.」は旧 E11（Medium の TIP だけがサーバを起こす）を前提にしている。C3 以後は昇格したアプリ（High）の TIP もサーバを起こし、そのサーバは High で動きうる。T004 の契約・AC はサーバの整合性を規定しておらず、E11 の起動判定は PLAN.md `## Wave 6` の T011（`windows-sekka/tip/src/start_policy.rs`・`launch.rs`）が直す。この doc コメントは T011 の files に無いので、wave 6 か後の task で「通常は medium、昇格した TIP から起こされたときは high」のように直すとよい。阻害ではない。
- テストの exe の探し方を共有する T005 の契約文は「exe のある `target/<profile>/` のフォルダ」と書くか、同じ package のテストなら `env!("CARGO_BIN_EXE_sekka-server")` を使うとよい。
- Verify のテスト名のループは T003 と同じ `printf | grep -q` を pipefail の下で使う（安全側に倒れる）。
- `windows-sekka` の `unsafe` はすべて直前に `// SAFETY:` があり、`unsafe impl` は無い。各ブロックが FFI 境界に限られるか（N1・N2 の judgment）は final review に任せる。

Contract violations (blocking):
- none（変更したパスはすべて宣言した `files` の内側。task file の変更は orchestrator のフィールドと Log の追記だけ）

## Intent coverage

### SC1 — 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。: pass
- ✅ 憲章 6.2.0 の内容、windows-sekka の列を持つゲートの表、自前の候補ウィンドウの条件付きの許可、#1・#3・#4 の修正は T001/AC1〜AC3 のとおり。E1（criterion SC1）: `git log --oneline 4d2cfc8..36a3dfb` で e6cf4f8（T001）が 36a3dfb（T004、`windows-sekka/` に触れる最初のコミット）より前。DOCS-AUDIT の #1・#3・#4 の Planned は `T001`。N4（criterion SC1）: PR のコメントでの承認は PLAN.md が PR に割り当てた作者の操作で、final review の対象。wave 1 の失敗ではない。

### SC7 — `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。: pass
- ✅ Linux: T003 の verify.json で `cargo test` 607 passed、`query_matches_production_*` と `windows_key_map_*` を含む。E12（criterion SC7）: `windows_key_map_vk_0x21_to_0x2e_never_become_symbols` 通過。E13（criterion SC7）: 全キー × 全状態のテストが D-12 の flush の前後の状態を含み、専用の D-12 のテストもある。N8（criterion SC7）: `query_leaves_state_unchanged_*` 通過。Windows の `cargo test` は T002 が足した PR の CI の `libsekka-windows` ジョブに割り当てられ、設計どおり未到来。

### SC8 — ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。: pass
- ✅ `libsekka-windows`（T002/AC2）と `windows-sekka`（T004/AC1）のジョブがあり `continue-on-error` なし。windows-sekka のテストにパイプの打鍵表のテストと AppContainer のテストがある。`[patch]` は手元の `cargo metadata` で source null・manifest `libsekka/Cargo.toml` と確かめられ、CI のジョブも同じことを assert する。E14（held-out）: `e14_connections_stay_apart_in_process` が T004 の verify.json で通過、実のパイプ版は Windows ターゲットでコンパイル。N2: `sddl_*` のテスト通過。`windows-latest` での「緑」は PLAN.md 「証拠の出どころ」により PR の CI の証拠で、設計どおり未到来。

### SC9 — Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。: pass
- ✅ T003 の verify.json で `git diff --quiet 205d4f2 -- fcitx5-sekka e2e` が通り、libsekka の fmt・clippy・test が緑。wave 1 の4コミット（e6cf4f8・585dde3・e26b379・36a3dfb）の `--stat` に `e2e/`・`fcitx5-sekka/` は無い。N9（criterion SC9）: 既存のテストの期待値は変えていない（capi.rs のテストは追加だけ、T002 は3つのロックのテストを不変に保った）。既存6ジョブと `on:` は 205d4f2 とバイト一致（T002・T004 の Verify の YAML の確認）。Linux の CI 全体の緑は project Verify と PR の CI の証拠。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - `windows-sekka/server/src/lib.rs:7` の「at medium integrity」は C3 で置き換わった旧 E11 の前提。T011 の files に無いので、wave 6 の範囲で直すか後の task に回すか判断が要る（阻害ではない）。
  - T003・T004 の Verify の `printf | grep -q`（pipefail 下の SIGPIPE、安全側）は LESSONS の候補。
  - 設計どおり未到来: PR の CI の `libsekka-windows`・`windows-sekka` の緑（SC7 の Windows 分・SC8）と、作者の PR コメントでの憲章の承認（SC1・N4）。
