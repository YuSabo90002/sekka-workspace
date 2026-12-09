# Review — wave 5, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の形: reconstructed product。review の sidecar（HEAD 895711097e8ea485e1db51277bbc4fa8492f0bb9、clean）で、T009 の宣言ファイルは landing d3ad3d07dba93a3ed2b32ebec3590b98aa67c290 と、T010 の宣言ファイルは landing 64219126e99a96c512aace95835e3c0d718f527d と `git diff --stat` が空（同一の blob）。T009 の `d3ad3d07^` = 1d3f03ce9389d558e2ee56fbbc9f0d5b3bc62a8d、T010 の `6421912^` = 35b8f21aaa9bdf382a730566e93c72a7766404ad で、どちらも task file の `base` と一致。Verify は orchestrator の記録（各 task の Log、exit 0）を証拠とし、再実行していない。

## T009 — TIP の修飾の読み取りを GetKeyState に替え、Linux の回帰テストとテスト用ホストの SendInput の Ctrl+J と失敗の診断を足す: pass

- ✅ T009/AC1 — `windows-sekka/tip/src/tsf/keys.rs::collect` は `MODIFIER_KEYS`（Shift・Ctrl・Alt の左右と総称、左右の Win の11キー）を先に `GetKeyState(..) < 0` で読み、そのあと `GetKeyboardState` の配列を土台として `crate::modifiers::key_states(&base, ..)` に渡す。`KeyInput.modifiers` は `states.modifiers`、`ToUnicodeEx` には `states.state` と `states.plain` を渡す（diff の `@@ -30,24 +25,21 @@`・`@@ -56,19 +48,10 @@`）。`key_states`（`windows-sekka/tip/src/modifiers.rs`）は修飾の各バイトの down ビットを読み取り関数の結果で上書きし（トグルのビットは保つ）、CTRL などのマスクはその上書き後の配列から出すので、`GetKeyboardState` の配列が Ctrl を知らなくても `GetKeyState` で立てば CTRL（0x4）が入り、`ToUnicodeEx` 用の配列も同じ読みで揃う（P001 の「得た Ctrl/Alt の状態で `ToUnicodeEx` 用の配列を作り直す」を満たす）。`plain` は Ctrl・Alt の6バイトを 0。モジュールに `#[cfg(windows)]` は無く、`lib.rs` に `pub mod modifiers;`。回帰テスト `ctrl_from_key_state_when_the_array_does_not_know_it`（土台が全 0、読み取りだけが Ctrl → `modifiers == CTRL`・`state[VK_CONTROL] == 0x80`・`plain` の Ctrl 3バイト 0）と `_shift_alt_and_win`・`_overrides_a_stale_array`・`_keeps_the_other_keys_of_the_array`。修正前の `collect` は配列の down ビットだけからマスクを出していたので、土台が全 0 なら CTRL は 0 になり、このテストの入力の形（配列と別の読み取り）は旧実装では表せない（P001 (2) の求めどおり）。orchestrator Verify は `cargo test` の `--list` で `ctrl_from_key_state_` の存在を確かめて exit 0。メモ帳での SC3-1〜SC3-4・SC5-1〜SC5-4・E7 の取り直しは作者の手確認が証拠（AC1 の文言どおり、この review の範囲外）。
- ✅ T009/AC2 — `tsf-testhost/src/host/mod.rs` の `run_sendinput` → `type_script_sendinput` が `bring_to_front`（`ShowWindow`・`SetForegroundWindow`・`GetForegroundWindow` の確認・`SetFocus`）の後、`script()` の各打鍵を `send_input`（`SendInput` で修飾の押下 → キーの押下と離し → 修飾の離し、各段で `pump_for(100ms)`）で流し、Ctrl-J の後に `check_after_ctrl_j`（文書が `漢字` で composition が開いている）、最後に `check_after_enter`。この経路は `set_modifiers`/`SetKeyboardState` を呼ばない。結果は `sendinput_line` の `[TSF-HOST] sendinput <n>: ok|fail <理由>`、`summary_line(runs, sendinputs)` が両方を数え、`main` の終了コードも両方で決まる。Ctrl を押した段で `ctrl_state_diag` が `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の VK_CONTROL を `[TSF-HOST] diag when=ctrl-held ...` に出す。書式は `script.rs` の単体テスト `sendinput_lines_are_counted_in_the_summary`・`diag_line_of_the_ctrl_state` が縛る。前面にできない・`SendInput` の挿入数の不足は `environment:` で始まる理由の fail。
- ✅ T009/AC3 — run・sendinput の結果が `Err` のとき `diagnose` が `diagnosis(server, endpoint, &tsf.foreground_sink())` を出す: `server.wait_exit(Duration::ZERO).is_none()`（生死）、同じ `Endpoint` への `hello`、`ITfKeystrokeMgr::GetForeground` の CLSID と `CLSID_TEXT_SERVICE` の比較（`Sekka`/`Other`/`Nothing`）。TSF の起動失敗でも `foreground_sink=fail:TSF did not start` の行を出す。書式は `script.rs` の `failure_diag_line` で、テスト `diag_line_keeps_each_pair_one_word`・`diag_line_after_a_failure` が縛り、orchestrator Verify が `diag_line_` の存在を `--list` で確かめた。
- ✅ T009/AC4 — orchestrator Verify（sidecar task-t009-verify、exit 0）が `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `clippy -D warnings`、`cargo test --workspace` を通し、`windows-sekka/tip/src` に `OutputDebugString|println!|eprintln!|dbg!|std::fs` が無いこと、`GetKeyboardState`・`ToUnicodeEx` の名前が残ることを grep で確かめた。T005・T006・T008 の regression Verify も exit 0。
- ✅ T009/AC5 — landing の変更は `windows-sekka/tip/src/{lib.rs,modifiers.rs,tsf/keys.rs}`・`windows-sekka/tsf-testhost/src/{host/mod.rs,main.rs,script.rs}` と task file だけ（`git show --stat`）。`libsekka/`・`fcitx5-sekka/`・`e2e/`・`windows-sekka/server`・`protocol`・`docs`・`.github/`・`Cargo.lock` は無変更（Verify の `git diff --quiet 1917fe2 -- windows-sekka/Cargo.lock` も通過）。

Warnings (non-blocking):
- SendInput の打鍵と Ctrl-J の変換、`[TSF-HOST] diag when=ctrl-held` の3つの値は Windows でしか動かず、Linux の Verify は書式と cross-target の clippy までしか見ない。Windows CI の `windows-sekka-tsf` ジョブ（continue-on-error の spike）のログと、作者のメモ帳での取り直し（SC3-1〜SC3-4・SC5-1〜SC5-4・E7・A9）がまだ無い。PR の CI と作者の記録で確かめる必要がある。
- テスト用ホストの Shift-K 素通しの原因（P001 (3)）は、診断の行を足したところまで。同じ修正で直るかは Windows CI の結果待ち。

Contract violations (blocking):
- none。task file の変更は `status`・`agent`・`base` と追記の Log だけ（diff の `-`/`+` 行を確認）。

## T010 — windows-sekka の C ランタイムを静的にリンクし、CI で動的な CRT の import を落とし、手順書に Unblock-File と SmartScreen の注記を足す: pass

- ✅ T010/AC1 — `windows-sekka/.cargo/config.toml`（新規）は `[target.x86_64-pc-windows-msvc] rustflags = ["-C", "target-feature=+crt-static"]` だけで、`[build]` は無い。ルートの `.cargo/config.toml` は `[patch]` だけのまま（Verify の `git diff --quiet 1917fe2 -- .cargo/config.toml` 通過）。CI の `windows-sekka` ジョブは `defaults.run.working-directory: windows-sekka` なので（ci.yml 175 行目付近）、`cargo build --workspace --release --locked` はこのファイルとルートの `[patch]` を両方読み、ジョブに `RUSTFLAGS`・`CARGO_BUILD_*` の env は無い（grep で確認）。windows-latest の既定の target は x86_64-pc-windows-msvc なので target の表が効く。Linux のビルドには target で絞られて効かない。新しい段「Check that the release binaries do not import the C runtime DLLs」は `Build (release)` の直後・`Test` と `Upload the Windows binaries` の前にあり、`target/release/sekka_tip.dll` と `target/release/sekka-server.exe` の PE の import 表（directory 1、20 バイトの記述子・名前 RVA は +12）と delay-load 表（directory 13、32 バイト・名前 RVA は +4）を読む。section header の `<IIII` を +8 から読む位置（VirtualSize・VirtualAddress・SizeOfRawData・PointerToRawData）、PE32+ の data directory の位置（optional header +112）は PE の書式どおり。一覧をログに出し、`^(VCRUNTIME|api-ms-win-crt-)` を大文字小文字を無視して見つけたら `::error::` と exit 1。ファイルが無ければ `open` が例外で 0 以外になる。したがって動的な CRT の import は本当に落ちる。`tools/tests/test_public_workflows.py::test_root_ci_windows_sekka_rejects_dynamic_crt` が段の位置（release の後・upload の前、名前に `C runtime` の段がちょうど1つ）と run の語を縛り、orchestrator Verify の pytest が通った（exit 0）。手順書は準備 2 に「VC++ の再頒布可能パッケージは要らない…確かめは入れていない新しい仮想環境で」、準備 4 に `Get-ChildItem "C:\Program Files\Sekka" | Unblock-File` と SmartScreen（と Defender）の注記（署名は M006）、記録欄に `- VC++ 再頒布可能パッケージを入れていないこと（確かめた方法）:` を足した。新しい VM での SC2-1〜SC2-3・E2・N5 の取り直しと CI の段の実行結果は、作者の手確認と PR の Windows CI のログが証拠（この review の範囲外）。
- ✅ T010/AC2 — 前提の記録の表の末尾に `| A9 | TIP の修飾の読み取り（GetKeyState・GetKeyboardState・GetAsyncKeyState）がメモ帳の中で Ctrl を正しく返す | … |`（結果の欄は空）。manual-check.md の diff は追加だけ（14 行の `+`、`-` なし）なので既存の SC・E・N・A1〜A8 の行は残る。orchestrator Verify が SC2-1・SC2-2・SC2-3・E2・N5・SC3-1・SC3-4・SC5-3・E7・A1・A8・A9 の行頭を grep で確かめた。
- ✅ T010/AC3 — ci.yml の diff は `windows-sekka` ジョブの中の1段の追加だけ（hunk `@@ -198,6 +198,51 @@`、追加のみ）で、job の並び・`on:`・base の6 job・既存の段・`windows-sekka-tsf` は不変。orchestrator Verify で `pytest tools/tests/test_public_workflows.py` と新しい設定の下での `cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -D warnings` が通り、T002・T004・T005・T006・T008 の regression Verify も exit 0。

Warnings (non-blocking):
- crt-static での実の Windows のビルド・リンク（cdylib の `sekka_tip.dll` を含む）と import の段の合否は、Linux の Verify では見られない（clippy は check までで link しない）。PR の Windows CI の `windows-sekka` ジョブのログと、再頒布可能パッケージの無い新しい VM での `regsvr32` の作者の記録で確かめる必要がある。

Contract violations (blocking):
- none。変更は `windows-sekka/.cargo/config.toml`・`.github/workflows/ci.yml`・`tools/tests/test_public_workflows.py`・`windows-sekka/docs/manual-check.md`（すべて `files`）と task file（`status`・`agent`・`base` と追記の Log だけ）。

## Intent coverage

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ final-gap-3・FINAL の SC2 の失敗の原因（動的な C ランタイムのため新しい Windows で `regsvr32` が「モジュールが見つかりません」）は T010/AC1 のとおりコードで除かれた: `windows-sekka/.cargo/config.toml` の crt-static が CI の release ビルドの作業ディレクトリで効き、CI の段が `VCRUNTIME*`・`api-ms-win-crt-*` の import を落とし、手順書の準備に `Unblock-File`・SmartScreen の注記・再頒布可能パッケージ不要と、記録欄の欄が入った。E2（held-out）: 手順書の `E2` の行は残る（T010 Verify の行頭 grep、diff は追加のみ）。N5（judgment）: この wave は `DllRegisterServer` などの登録のコードに触れていない（T009 の変更は `tip/src/{lib.rs,modifiers.rs,tsf/keys.rs}` だけ、T010 は Rust のソースに触れない）ので、wave-2 で確かめた「`RegisterProfile` とカテゴリの登録だけ」は変わらない。`N5` の手確認の行も残る。
- Excluded by C2: 仮想環境での合否そのもの（再頒布可能パッケージの無い新しい VM での SC2-1〜SC2-3・E2・N5 の取り直しは作者の記録欄と PR への貼り付けが証拠。PR の Windows CI の import の段のログもまだ無い）

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ final-gap-2・FINAL の SC3 の失敗の原因（`keys::collect` が修飾を `GetKeyboardState` の配列だけから読み、メモ帳の中で Ctrl が載らず Ctrl-J が `j`）は T009/AC1 のとおり除かれた: CTRL は配列に関係なく `GetKeyState` の読みから入り、`ToUnicodeEx` には同じ読みで揃えた配列が渡る（`ch` は Ctrl 付き、`ch_plain` は Ctrl・Alt を外した配列）。回帰テスト `ctrl_from_key_state_*` 4本が Linux で縛り、テスト用ホストの SendInput の実の Ctrl+J の run（T009/AC2）が Windows CI での確かめを足した。E3（held-out）: `cursor.rs` の `e3_` は無変更で、T009 の Verify の `cargo test --workspace` が exit 0。E4（held-out）: サーバの打鍵表のテストは無変更（`windows-sekka/server` は diff に無い）で、T005・T008 の regression Verify が exit 0。N1（judgment）: `windows-sekka/tip/src` に `OutputDebugString|println!|eprintln!|dbg!|std::fs` が無いことを T009 の Verify が grep で確かめ、新しい `modifiers.rs` は純粋な関数だけでファイル・ログ・ネットワークの出力を持たない。テスト用ホストの `[TSF-HOST] diag` は VK_CONTROL の状態の値と接続の状態だけで、打った文字列を出さない。
- Excluded by C2: 仮想環境のメモ帳での合否そのもの（SC3-1〜SC3-4 の取り直しと A9 の3つの値の比較は作者の記録が証拠。Windows CI の `windows-sekka-tsf` の sendinput の行もまだ無い）

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ FINAL の SC5 の失敗（Ctrl-S が `s` として入る、N7 の横取り）は SC3 と同じ原因で、T009/AC1 の修正で `KeyInput.modifiers` に CTRL が載るので、プリエディットが無いときの Ctrl 付きのキーは libsekka の判断（wave-2 で確かめた素通し）に届く。Alt も同じ `GetKeyState` の読み（`VK_MENU`/`VK_LMENU`/`VK_RMENU`）で、テスト `ctrl_from_key_state_shift_alt_and_win` が ALT を縛る。Tab の確定してから転送は無変更（`tsf/mod.rs` は diff に無い）。E6（criterion SC5）・N7（criterion SC5）: 上の修正で SC5 の「Sekka を使わないときと同じようにアプリに届く」の前提（修飾が載ること）が戻った。E7（held-out）: 手順書の `E7` の行は残る（T010 Verify の行頭 grep）。
- Excluded by C2: 仮想環境での合否そのもの（メモ帳と Edge での SC5-1〜SC5-4・E7 の取り直しは作者の記録が証拠）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none（SC2・SC3・SC5 は final review で失敗したが、この wave は patch で、同じ基準の再失敗ではない）
- warnings worth a human eye: P001〜P005 の実環境での確かめ（Windows CI の `windows-sekka` ジョブの CRT の import の段と crt-static のリンク、`windows-sekka-tsf` の `[TSF-HOST] sendinput`・`diag` の行、新しい VM での `regsvr32`、メモ帳での Ctrl-J・Ctrl-S、A9 の記録）はまだ無く、コードと Linux の Verify だけで判定した。ship の前に PR の CI と作者の手確認の記録で確かめること。
