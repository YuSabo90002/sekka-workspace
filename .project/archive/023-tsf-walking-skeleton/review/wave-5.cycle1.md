# Review — wave 5, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の形: immutable patch。review の sidecar（review base 3edfb0a3b218c8d1d8bc49d0694704a6ac5d6c2f、clean）で、記録したコミットを `git show`・`git diff` で直接見た。同一性: (a) T009 の landing d3ad3d07dba93a3ed2b32ebec3590b98aa67c290 の親は 1d3f03ce9389d558e2ee56fbbc9f0d5b3bc62a8d、T010 の landing 64219126e99a96c512aace95835e3c0d718f527d の親は 35b8f21aaa9bdf382a730566e93c72a7766404ad で、どちらも task file の `base` と一致。(b) `git diff --stat <landing> HEAD` が T009 の宣言ファイル（`windows-sekka/tip`・`windows-sekka/tsf-testhost`）でも T010 の宣言ファイル（`windows-sekka/.cargo`・`.github/workflows/ci.yml`・`tools/tests/test_public_workflows.py`・`windows-sekka/docs/manual-check.md`）でも空で、review base の blob は landing の blob と同じ。Verify は orchestrator の記録（各 task の Log と `.project/build/verify-ledger.jsonl` の両 commit の `result: pass`）を証拠とし、再実行していない。この review は build recovery（INTENT の訂正 C3・C4、2026-12-09）の後の cycle 1 の取り直しで、先の review（`.project/plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-5.cycle1.md`）は参照だけで承認の根拠にしていない。

## T009 — TIP の修飾の読み取りを GetKeyState に替え、Linux の回帰テストとテスト用ホストの SendInput の Ctrl+J と失敗の診断を足す: pass

- ✅ T009/AC1 — `windows-sekka/tip/src/tsf/keys.rs::collect` は `MODIFIER_KEYS`（Shift・Ctrl・Alt の総称と左右、左右の Win の11キー）を先に `GetKeyState(i32::from(key)) < 0` で読み、その後 `GetKeyboardState` の配列を土台として `key_states(&base, ..)` に渡す（diff `@@ -30,24 +25,21 @@`）。`KeyInput.modifiers` は `states.modifiers`、`ToUnicodeEx` には `states.state` と `states.plain`（`@@ -56,19 +48,10 @@`）。`windows-sekka/tip/src/modifiers.rs:79-112` の `key_states` は修飾の各バイトの down ビットを読み取り関数の結果で上書きし（トグルのビットは保つ）、マスクは上書き後の配列から出すので、配列が Ctrl を知らなくても読み取りで立てば CTRL（0x4）が入る。`plain` は Ctrl・Alt の6バイトを 0（`modifiers.rs:103-106`）。モジュールに `#[cfg(windows)]` は無く `lib.rs` に `pub mod modifiers;`。形は task の Interface 節（`SHIFT/CTRL/ALT/SUPER` の値、`KeyStates`、`key_states`）のとおり。回帰テスト `ctrl_from_key_state_when_the_array_does_not_know_it`（`modifiers.rs:125`、土台全 0・読み取りだけ Ctrl → `modifiers == CTRL`・`state[VK_CONTROL] == 0x80`・`plain` の Ctrl 3バイト 0）、`_shift_alt_and_win`（Shift・Alt・LWin・RWin）、`_overrides_a_stale_array`、`_keeps_the_other_keys_of_the_array`。orchestrator Verify（exit 0、ledger `result: pass`）が `--list` で `ctrl_from_key_state_` の存在を確かめた。メモ帳での SC3-1〜SC3-4・SC5-1〜SC5-4・E7 の取り直しは AC1 の文言どおり作者の手確認が証拠で、この review の範囲外。
- ✅ T009/AC2 — `tsf-testhost/src/host/mod.rs` の `run_sendinput` → `type_script_sendinput` が `bring_to_front` の後に各打鍵を `send_input`（`SendInput`、`inject` は挿入数の不足を `environment: SendInput inserted ...` の fail にする）で流し、Ctrl-J の後に `check_after_ctrl_j`、最後に `check_after_enter`。この経路は `set_modifiers`/`SetKeyboardState` を呼ばない（`SetKeyboardState` は既存の `ITfKeystrokeMgr` の run の `set_modifiers` だけ）。Ctrl を押した段で `ctrl_state_diag` が `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の VK_CONTROL を `[TSF-HOST] diag when=ctrl-held ...` に出す。書式は `script.rs` の `sendinput_line`・`summary_line(runs, sendinputs)` とテスト `sendinput_lines_are_counted_in_the_summary`（`script.rs:222`）・`diag_line_of_the_ctrl_state`（`script.rs:280`）が縛る。
- ✅ T009/AC3 — run・sendinput の失敗で `diagnose` が `failure_diag_line` で `server_alive`（`server.wait_exit(Duration::ZERO).is_none()`、`host/mod.rs:229`）・`hello`（同じ Endpoint への Hello）・`foreground_sink`（`ITfKeystrokeMgr::GetForeground` の CLSID と `CLSID_TEXT_SERVICE` の比較、`host/mod.rs:358`）を出す。書式はテスト `diag_line_keeps_each_pair_one_word`・`diag_line_after_a_failure`（`script.rs:243,252`）が縛り、Verify が `diag_line_` の存在を `--list` で確かめた。
- ✅ T009/AC4 — orchestrator Verify（sidecar task-t009-verify、exit 0）が `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `clippy -D warnings`、`cargo test --workspace`、`windows-sekka/tip/src` の出力・`std::fs` の不在、`GetKeyboardState`・`ToUnicodeEx` の残存を確かめた。T005・T006・T008 の regression Verify も exit 0。
- ✅ T009/AC5 — `git show --stat d3ad3d0` の変更は `windows-sekka/tip/src/{lib.rs,modifiers.rs,tsf/keys.rs}`・`windows-sekka/tsf-testhost/src/{host/mod.rs,main.rs,script.rs}` と task file だけ。`libsekka/`・`fcitx5-sekka/`・`e2e/`・`windows-sekka/server`・`protocol`・`docs`・`.github/`・`Cargo.lock` は無変更（Verify の `git diff --quiet 1917fe2 -- windows-sekka/Cargo.lock` も通過）。
- ✅ T009/IF1 — Interface contract は `None`。task の中だけの形（`sekka_tip::modifiers`）は上の AC1 のとおり。

Warnings (non-blocking):
- SendInput の Ctrl+J、`[TSF-HOST] diag when=ctrl-held` の3つの値、Shift-K 素通しの原因の切り分けは Windows でしか動かず、Linux の Verify は書式と cross-target の clippy まで。PR の Windows CI の `windows-sekka-tsf` ジョブ（continue-on-error の spike）のログと作者のメモ帳での取り直し（SC3・SC5・A9）で確かめる必要がある。
- この task は訂正 C3・C4 で置き換わった E11・E7 の文言を実装していない（`start_policy.rs`・手順書に触れない）。該当の変更は PLAN.md の Wave 6（T011・T012）が持つ。

Contract violations (blocking):
- none。task file の変更は `status`・`agent`・`base`（`-` 行はこの3つだけ）と追記の Log。

## T010 — windows-sekka の C ランタイムを静的にリンクし、CI で動的な CRT の import を落とし、手順書に Unblock-File と SmartScreen の注記を足す: pass

- ✅ T010/AC1 — `windows-sekka/.cargo/config.toml`（新規）は英語のコメントと `[target.x86_64-pc-windows-msvc] rustflags = ["-C", "target-feature=+crt-static"]` だけで `[build]` は無い。ルートの `.cargo/config.toml` は無変更（Verify の `git diff --quiet 1917fe2 -- .cargo/config.toml` 通過）。CI の `windows-sekka` ジョブは `runs-on: windows-latest`・`working-directory: windows-sekka` で `RUSTFLAGS` の env は無く、release ビルドでこの target の表が効く。新しい段「Check that the release binaries do not import the C runtime DLLs」は `Build (release)` の直後・`Test` と upload の前で、`target/release/sekka_tip.dll` と `target/release/sekka-server.exe` の PE の import 表（directory 1、20 バイト、名前 RVA +12）と delay-load 表（directory 13、32 バイト、名前 RVA +4）を読み、一覧をログに出し、`^(VCRUNTIME|api-ms-win-crt-)` を大文字小文字を無視して見つけたら `::error::` と exit 1、ファイルが無ければ `open` の例外で 0 以外。テスト `test_root_ci_windows_sekka_rejects_dynamic_crt` が段の位置と run の語を縛り、orchestrator Verify の pytest が通った。手順書は準備 2 に再頒布可能パッケージ不要と新しい仮想環境での確かめ、準備 4 に `Get-ChildItem "C:\Program Files\Sekka" | Unblock-File` と SmartScreen（と Defender）の注記（署名は M006）、記録欄に `- VC++ 再頒布可能パッケージを入れていないこと（確かめた方法）:`。新しい VM での SC2-1〜SC2-3・E2・N5 の取り直しと CI の段の実行結果は作者の記録と PR の Windows CI のログが証拠（範囲外）。
- ✅ T010/AC2 — 前提の記録の表の末尾に `| A9 | TIP の修飾の読み取り（GetKeyState・GetKeyboardState・GetAsyncKeyState）がメモ帳の中で Ctrl を正しく返す | … |`（結果の欄は空）。manual-check.md の diff は追加だけ（`-` 行なし）で既存の行は残る。Verify が SC2-1・SC2-2・SC2-3・E2・N5・SC3-1・SC3-4・SC5-3・E7・A1・A8・A9 の行頭を確かめた。
- ✅ T010/AC3 — ci.yml の diff は `windows-sekka` ジョブへの1段の追加だけ（hunk `@@ -198,6 +198,51 @@`、追加のみ）で、job の並び・`on:`・base の6 job・既存の段・`windows-sekka-tsf` は不変。orchestrator Verify で `pytest tools/tests/test_public_workflows.py` と新しい設定の下の `cargo clippy --target x86_64-pc-windows-msvc -D warnings` が通り、T002・T004・T005・T006・T008 の regression Verify も exit 0。
- ✅ T010/IF1 — Interface contract は `None`。

Warnings (non-blocking):
- crt-static での実のリンク（cdylib の `sekka_tip.dll` を含む）と import の段の合否は Linux では見られない（clippy は link しない）。PR の Windows CI の `windows-sekka` ジョブのログと、再頒布可能パッケージの無い VM での `regsvr32` の作者の記録で確かめる必要がある。
- 手順書の行 `E7`（`manual-check.md:124`）の期待は今も「あいう の後に Tab が入り…」で、INTENT の訂正 C4（「`aiu` が確定してから Tab が入る」）に合わない。T010 はこの行に触れておらず（追加だけ）、直しは PLAN.md の Wave 6 の T012 が持つ。

Contract violations (blocking):
- none。変更は `files` の4つと task file（`status`・`agent`・`base` と追記の Log だけ）。

## Intent coverage

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ final-gap-3・FINAL の SC2 の失敗の原因（動的な C ランタイムで新しい Windows の `regsvr32` が失敗）は T010/AC1 のとおりコードで除かれた: crt-static の target の表、CI の import の段、手順書の `Unblock-File`・SmartScreen の注記・再頒布可能パッケージ不要と記録欄。E2（held-out、`manual-check.md::E2`）: 行は残る（T010 Verify の行頭 grep、diff は追加のみ）。N5（judgment）: この wave は登録のコード（`DllRegisterServer` など）に触れず（T009 の Rust の変更は `modifiers.rs`・`tsf/keys.rs`・`lib.rs` だけ、T010 は Rust のソースに触れない）、`RegisterProfile` とカテゴリの登録だけという状態は変わらない。
- Excluded by C2: 仮想環境での合否そのもの（再頒布可能パッケージの無い新しい VM での SC2-1〜SC2-3・E2・N5 の取り直しは作者の記録欄と PR への貼り付けが証拠）

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ final-gap-2・FINAL の SC3 の失敗の原因（`keys::collect` が修飾を `GetKeyboardState` の配列だけから読み、メモ帳で Ctrl-J が `j`）は T009/AC1 のとおり除かれた: CTRL は `GetKeyState` の読みから入り、`ToUnicodeEx` には同じ読みで揃えた配列が渡る。回帰テスト `ctrl_from_key_state_*` 4本が Linux で縛り、SendInput の実の Ctrl+J の run が Windows CI の確かめを足した。E3（held-out、`cursor.rs::e3_`）: `cursor.rs` は無変更で T009 Verify の `cargo test --workspace` が exit 0。E4（held-out、`client.rs::e4_`）: `tip/tests/client.rs` とサーバは無変更で、T009 Verify と T005・T008 の regression Verify が exit 0。N1（judgment）: `windows-sekka/tip/src` に `OutputDebugString|println!|eprintln!|dbg!|std::fs` が無いことを T009 Verify が確かめ、`modifiers.rs` は純粋な関数だけ。テスト用ホストの `[TSF-HOST] diag` は VK_CONTROL の値と接続の状態だけで、打った文字列を出さない。
- Excluded by C2: 仮想環境のメモ帳での合否そのもの（SC3-1〜SC3-4 の取り直しと A9 の3つの値の比較は作者の記録が証拠）

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ FINAL の SC5 の失敗（Ctrl-S が `s` として入る、N7 の横取り）は SC3 と同じ原因で、T009/AC1 の修正で `KeyInput.modifiers` に CTRL・ALT が載り、プリエディットが無いときの Ctrl 付き・Alt だけのキーは libsekka の素通しの判断に届く。テスト `ctrl_from_key_state_shift_alt_and_win` が ALT を縛る。Tab の確定してから転送の経路（`tsf/mod.rs`）は無変更。E6（criterion SC5）・N7（criterion SC5）: 上の修正で修飾が載る前提が戻った。E7（held-out、`manual-check.md::E7`）: 行は残る（T010 Verify の行頭 grep）。行の期待の文言は C4 より前のもので、直しは PLAN.md Wave 6 の T012（上の T010 の Warning）。
- Excluded by C2: 仮想環境での合否そのもの（メモ帳と Edge での SC5-1〜SC5-4・E7 の取り直しは作者の記録が証拠）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: Windows でしか見られない確かめ（CI の `windows-sekka` ジョブの CRT の import の段と crt-static のリンク、`windows-sekka-tsf` の `[TSF-HOST] sendinput`・`diag` の行、新しい VM での `regsvr32`、メモ帳での Ctrl-J・Ctrl-S、A9）はまだ無い。手順書の行 E7 の期待は C4 より前の文言のままで、PLAN.md Wave 6 の T012 が直す。
