# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

<!-- review base d3b5f248912c583ece8ecd02baac48a8f9507a5b（sidecar wave-3-cycle-1、HEAD を `git rev-parse HEAD` で確かめた）。検査方式: immutable patch（記録されたコミットを `git show` で直に見た）。
     Windows の証拠: draft PR #28 の run 48564363146（`gh run view` を実行: headSha d3b5f248912c583ece8ecd02baac48a8f9507a5b、conclusion success）。job "windows-sekka (Rust, Windows)" 149214964524 = success、e2e 149214967773・fcitx5-sekka 149216413676・libsekka 149214963830・libsekka Windows 149214963628・nix 149214962971・tools 149214963634・commitlint 149214963812 = success。"windows-sekka TSF test host (spike, not a gate)" 149214963922 = failure（ゲートでない、INTENT Constraints）。
     保存したログ /tmp/claude-1000/s/222339128926/scratchpad/m025-w3-winlog.txt: `test result: FAILED` は0件、`test result: ok` は15件。`cuas_` は15本が ok（transitory.rs の単体6本、client.rs のプロセス内5本と `_over_the_pipe` 4本）。`describe_` 5本が ok。
     libsekka・fcitx5-sekka・e2e は 1b25f33 から d3b5f24 まで変わっていない（`git diff --quiet 1b25f33… d3b5f24… -- libsekka fcitx5-sekka e2e` が exit 0）。 -->

## T005 — IMM32 互換の層（CUAS）の文脈に限り、libsekka が「確定してから素通し」と判定したキーを Test 段で本番の処理にかけて確定を同期で書き、FALSE を返してキーをアプリへ届ける: pass

検査方式: immutable patch。landing 0081ba2264bf4b16fedd22cdca4a8283ad590e23 の親は 76534dd0f196613b79f238ef08ab690dcec5d4d9 で、記録された base 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2 ではない（T006 と同じ並列の round で、T006 と ledger のコミットの後に land した）。base と親の差分は T006 の files と ledger だけで、`git diff --quiet 9c51723 76534dd -- windows-sekka/tip` が exit 0。T005 の files の blob は base でも親でも同じなので、patch を base に当てた結果は landing の blob と一致する（同一性 (a) の代替条件）。判定に使ったファイルは landing のコミットの blob から直に読んだ（`git show 0081ba2:…`）。変えたパスは `windows-sekka/tip/src/{client,lib,transitory}.rs`・`tip/src/tsf/mod.rs`・`tip/tests/client.rs` と task file で、どれも `files` の中（`edit.rs`・`Cargo.toml` は変えていない）。task file の変更は frontmatter の `status`・`agent`・`base` と Log の追記だけ。Verify の証拠は orchestrator の isolated Verify（task Log と `.git/gsd-path/dispatch/gsd-path-M025/90769f…/T005/manual-2026-12-10T140409+0000/verify.json`: base 9c51723、location sidecar task-t005-verify、exit_code 0、regression（T003 の Verify）の exit_code 0。stdout に `cuas_` のプロセス内5本と既存の `e1_`・`registration_`・`view_`・`state_`・`guide_`・`click_` が ok）。

- ✅ T005/AC1 — `transitory.rs:423-461`: `is_cuas` は `TF_SS_TRANSITORY`（0x4）が立っていて、かつ compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}` の値が `CompartmentValue::I4` でビット 0x01 が立っているときだけ真。読めないときは偽になる。`test_answer` が `ProcessNow` を返すのは `CommitThenForward && cuas && !is_release` のときだけ。`cuas_` の単体テストは6本（両方の条件、読めないとき、ProcessNow、Eat・Pass・key up、ほかの文脈、GUID）。`tsf/mod.rs` の `test_key` は key down のときだけ `is_cuas_context` を読む（`GetStatus` → `GetDocumentMgr` → `ITfCompartmentMgr::GetCompartment` → `GetValue`、`VariantClear`）。`Processed` のときの `process_now` は `write` で書く。`write` は `TF_ES_SYNC | TF_ES_READWRITE` で、`edit` が `RequestEditSession` の `Err` と返った HRESULT の失敗（`result.ok()`）を `Err` にする。成功なら `present` して `action.eaten`（false）を返し、失敗なら `Client::defer` して TRUE を返す。`client.rs` の `process_key` は、預かった同じキーの action をサーバに問い合わせずに返す。`with_deferred` は、次のキー・クリックの edit の commit の前に預かった commit を付ける。`eat_if_pending` は、預かりがある間は素通しのキーを TRUE にする。`finish_composition` は `take_deferred` を先に書く。`tests/client.rs` の `cuas_` は、プロセス内に `commit_then_forward`・`following`・`write_failure`・`other_contexts`・`server_lost` の5本、`_over_the_pipe` に前の4種の4本がある。どれも CI の run 48564363146 で ok（保存したログ）。期待は、文書が `漢字⏎`／`漢字⇥` の順になること、2回目の Test 段が素通しで本番段が書かないこと（確定は1回）、書き込みが失敗したときの3つの道（本番段が来る・次のキー・composition の終わり）で確定を失わないこと、CUAS でない文脈と Eat のキーは今のままであること。
- ✅ T005/AC2 — d3b5f24 の `git grep -nE 'SendInput\(|PostMessage[AW]?\(|keybd_event\(|SendMessage[AW]?\(' -- windows-sekka` で当たるのは、既存の `tsf-testhost/src/host/mod.rs:618`（テスト用ホスト、この wave では触っていない）だけ。`tip/src` には無い（isolated Verify の否定の grep も通った）。足した `unsafe` は `is_cuas_context`・`emulated_document` の `GetStatus`・`GetDocumentMgr`・`GetCompartment`・`GetValue`・VARIANT の読み・`VariantClear` で、どれも COM の FFI で、直前に `// SAFETY:` がある。`tests/client.rs` の追加には `unsafe` が無い。protocol・server・libsekka は変わっていない（diff のパスと上の `git diff --quiet`）。COM のメソッドは今までどおり `guard` を通る（`OnTestKeyDown` の `guard(|| Ok(self.test_key(…)))`）。
- ✅ T005/AC3 — isolated Verify（fmt、ホスト・x86_64・i686 の clippy の `-D warnings`、`cargo test -p sekka-tip`、禁止の grep、既存のテストの名前の確かめ）が exit 0。T003 の Verify の regression が exit 0。CI の windows-sekka job 149214964524 が success（Windows の clippy・テストを含む）。
- T005/IF — Interface contract は `None`。

Warnings (non-blocking):
- `.project/build/verify-ledger.jsonl` には T005（0081ba2）の行が無い。0081ba2 は T007 の行の base として出るだけ。T005 の isolated Verify の証拠は、task Log の orchestrator の記録と、dispatch の `verify.json`（exit 0、base 9c51723）による。
- `OnCompositionTerminated`（アプリが自分で composition を終えた）の `Client::reset` は、預かった確定を捨てる。doc comment のとおり、アプリは終えた composition の文字（同じ確定の語）を残す。Approach は「捨てずに文書へ書く」と言うが、そこで挙げているのは本番段が来ないまま別のキー・`reset`・フォーカスの移動が来た場合で、TIP 側の `finish_composition` はそれを満たす。読み方に少し幅がある。
- CUAS の実の経路（`ImmProcessKey`・msctfime、確定のメッセージとキーの前後、Test 段の中の `TF_ES_SYNC` が通るか）は CI では確かめられない。効いたかは作者の再確認（T007 の `M025-IMM-*`、T008 の記録）だけが証拠になる。

Contract violations (blocking):
- none

## T006 — IMM32 で動き、届いたキーと IME のメッセージ（WM_KEYDOWN・WM_KEYUP・WM_CHAR・WM_IME_*）を VK と文字のコードとともに自分の窓に出すだけの診断アプリ sekka-imm-probe を足し、Windows の CI で x64 と x86 にビルドして artifact に入れる: pass

検査方式: immutable patch。landing 79cb9d5f89e639a0c4dee8944a7901c50700a956 の親は、記録された base 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2 と一致する（`git rev-parse 79cb9d5^`）。変えたパスは `.github/workflows/ci.yml`・`windows-sekka/{Cargo.toml,Cargo.lock}`・`windows-sekka/imm-probe/{Cargo.toml,src/main.rs,src/describe.rs}` と task file で、どれも `files` の中。task file の変更は frontmatter と Log の追記だけ。Verify の証拠は `verify-ledger.jsonl` の commit 79cb9d5（result pass、execution base 9c51723、sidecar task-t006-verify）と、task Log の orchestrator Verify（exit 0）・T001 の regression（exit 0）。

- ✅ T006/AC1 — workspace の members に `imm-probe` がある。`imm-probe/Cargo.toml` の依存は `[target.'cfg(windows)']` の `windows` だけ（`sekka*` に依らない）。isolated Verify（Linux・x86_64・i686 の clippy の `-D warnings`、ci.yml の YAML の確かめ `ci ok`）が pass。ci.yml の差分は次の4つ: `Clippy (x86 IMM32 probe)`（`-p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -D warnings`）、`Build the x86 IMM32 probe (release)`、import の検査の引数への `target/i686-pc-windows-msvc/release/sekka-imm-probe.exe` の追加、`windows-sekka-x86` の path への同じ exe の追加。CI のログでは、`Clippy (x86 IMM32 probe)`・`Build the x86 IMM32 probe (release)` がその probe を `Checking`／`Compiling` し、import の検査が `target/i686-pc-windows-msvc/release/sekka-imm-probe.exe imports:` に kernel32・user32・gdi32・oleaut32・ntdll だけを並べる（VCRUNTIME・api-ms-win-crt は無い）。`Upload the x86 TIP and IMM32 probe` がその exe を上げた。T001 の Verify の regression が exit 0 で、i686 でテストを回さないことも YAML の確かめに入っている。
- ✅ T006/AC2 — `main.rs`: Win32 のトップレベルの窓1つで、ループは `GetMessageW` → `TranslateMessage` → `DispatchMessageW`。`window_proc` は `catch_unwind` で包む。`handle` は `WM_PAINT`（描画）のほかはどれも `None` を返し、`DefWindowProcW` に渡す（記録するキーと IME のメッセージは全部これに当たる）。TSF・`ImmDisableIME`・`ImmAssociateContext`・ファイル・レジストリ・ネットワーク・`OutputDebugString`・クリップボード・DPI の宣言は無い（isolated Verify の否定の grep）。stderr に出すのは Windows でないときの `main` だけ。`unsafe` はどれも Win32 の FFI で、直前に `// SAFETY:` がある。窓のタイトルは x86 が `Sekka IMM probe (x86)`、x64 が `Sekka IMM probe (x64)`（`cfg(target_arch)`）。`describe.rs` の行の形は Interface contract どおり: `<seq> <名前> vk=0xHH <VK 名> scan=0xHH`（`up`／`repeat`）、`ch=U+XXXX`、`WM_IME_COMPOSITION` は `lparam=0x… GCS_…|…`、ほかの `WM_IME_*` は `wparam=… lparam=…`、`text:` は `<CR>`・`<TAB>`・`<U+XXXX>`、`MAX_LINES` 40。`describe_` のテストは5本（`keydown_return`・`processkey`・`char_cr_and_text_line`・`ime_composition_gcs_resultstr`・`keeps_the_latest_lines`）で、CI でも ok。
- ✅ T006/IF1 — 診断アプリは T006 が作った（`windows-sekka/imm-probe`）。T007 の手順書の準備 9 がそれを書く。
- ✅ T006/IF2 — exe 名は `sekka-imm-probe`（bin 名）。x86 は `cargo build -p sekka-imm-probe --release --target i686-pc-windows-msvc` で作り（i686 も `.cargo/config.toml` の `+crt-static`、import の検査で C ランタイムが無いことを確かめた）、`windows-sekka-x86` に `sekka_tip.dll` と並べて上げる。x64 は workspace の release build で作り、`windows-sekka-x64` の `target/release/*.exe` に入る。引数は読まない（`main` は `window::main()` だけ）。
- ✅ T006/IF3 — `main.rs` の `TITLE` が `cfg(target_arch = "x86")` で `Sekka IMM probe (x86)`、それ以外で `Sekka IMM probe (x64)`。
- ✅ T006/IF4 — `Probe::record` は `WM_CHAR` の文字だけを `text` に積む（サロゲート対はつなぐ）。`text_token` は `\r` → `<CR>`、`\t` → `<TAB>`、ほかの制御文字 → `<U+XXXX>`。`paint` は1行目に `text_line`、その下にメッセージの行を古い順に描くので、新しい行が下になる。行の形は `describe` の `{seq} {name} {body}`。
- ✅ T006/IF5 — `key_body` は `vk=0x{:02X}`、VK の名前、`scan=0x{:02X}` の順で、key up に ` up`、繰り返しに ` repeat` を付ける。`vk_name` は `VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY`・`VK_CONTROL`・`VK_SHIFT`・`VK_MENU`・`VK_ESCAPE`・`VK_BACK` と、英字の `VK_A`〜`VK_Z` を持つ（テスト `describe_keydown_return`・`describe_processkey`）。
- ✅ T006/IF6 — `char_body` は `ch=U+{:04X}` で、制御文字でなければその文字を付ける（`WM_CHAR`・`WM_SYSCHAR`・`WM_IME_CHAR`）。
- ✅ T006/IF7 — `WM_IME_COMPOSITION` の行は `lparam=0x{:X} ` の後に、`gcs_names` で立っている `GCS_*` を `|` でつないだもの（`GCS_RESULTSTR` 0x800・`GCS_COMPSTR` 0x8 を含む。テスト `describe_ime_composition_gcs_resultstr`）。
- ✅ T006/IF8 — そのほかの記録する `WM_IME_*` は `wparam=0x{:X} lparam=0x{:X}`。
- ✅ T006/IF9 — `message_name` は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION` など15個）。

Warnings (non-blocking):
- x86 の probe は `oleaut32.dll` を import する（`windows` crate の error の文字列のため）。C ランタイムではなく、検査の対象外。

Contract violations (blocking):
- none

## T007 — 手順書の32ビットの regsvr32・HKCU の Run を PowerShell の書き方に直し、LPAC の見分け方（C4）と M025-SC4-2 の期待（C2）を直し、診断アプリの準備と「M025 の IMM32 の確認の表」・再確認の記録の欄を足す: pass

検査方式: immutable patch。landing 39d8be8ae4eee40412ca52c30a608983976ce015 の親は、記録された base 0081ba2264bf4b16fedd22cdca4a8283ad590e23 と一致する（`git rev-parse 39d8be8^`）。変えたパスは `windows-sekka/docs/manual-check.md` と task file だけ（files の中）。39d8be8..d3b5f24 の差分は `.project/build/verify-ledger.jsonl` の1行だけなので、d3b5f24 の手順書は landing の blob と同じ。Verify の証拠は `verify-ledger.jsonl` の commit 39d8be8（result pass、base 0081ba2、sidecar task-t007-verify）と、task Log の orchestrator Verify（exit 0、`ok`）・T004 の regression（exit 0、`ok`）。

- ✅ T007/AC1 — 準備 5: x86 の登録と削除は `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"`（`/u`）の形で、```powershell``` のブロックに入っている。`%SystemRoot%\SysWOW64\regsvr32.exe` で始まる行は消えた。準備 2 に `sekka-imm-probe.exe` の取り出しがある。準備 9 には次がある: artifact `windows-sekka-x86`、`Unblock-File`、タイトル `Sekka IMM probe (x86)`／`(x64)`、`text:` と `<CR>`・`<TAB>`、`WM_KEYDOWN vk=0x0D VK_RETURN`・`vk=0x09 VK_TAB`・`vk=0xE5 VK_PROCESSKEY`、`GCS_RESULTSTR`。字面は T006 の `describe.rs` の書式と合う。「## M025 の IMM32 の確認の表」は「## M025 の確認の表」の後、「## 記録欄」の前にあり、`M025-IMM-1`〜`-7` のちょうど7行（自分で数え直して7）で、合否と備考は空。期待は Notepad++ の改行の順と数、Tab が二重にならないこと、診断アプリで確定の結果が `VK_RETURN`／`VK_TAB` の `WM_KEYDOWN` より先に出て `VK_PROCESSKEY` が出ないこと、メモ帳・Edge・付箋は変わらないこと。否のときに書き写す注と、再確認の範囲（7行と `M025-SC3-1`・`-3`・`SC4-2`・`SC5-1`）がある。表の期待は T005 の振る舞い（CUAS でだけ Test 段で確定して FALSE、ほかの文脈は今のまま）と合う。
- ✅ T007/AC2 — 準備 7 は一般ユーザーの PowerShell で、`Set-ItemProperty`・`Get-ItemProperty … | Select-Object -ExpandProperty Sekka`・`Remove-ItemProperty` を `'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'` に使う。`reg add`・`reg query`・`reg delete` の行は残っていない（Verify の否定の grep）。N7（judgment）: d3b5f24 の手順書に `HKLM:`・`schtasks`・`Register-ScheduledTask`・`New-Service` は無い（自分で grep して0件）。ログオン時の起動は HKCU の Run の値1つだけ。HKLM の Run は M027 に回すと書いてある。`M025-SC4-2` の手順は「`sekka-server.exe` が出たのを見てから打つ」になった。期待は、最初の打鍵から変換でき知らせが出ないこと、Run の起動の遅延の間の打鍵は英字のまま入り知らせが1回出ること（C2）。準備 7 と表の後の注に、遅延と M027 のことがある。
- ✅ T007/AC3 — 準備 8 の LPAC の確かめは「Integrity 列が `AppContainer` で、そのアプリで変換できる（パイプは AC だけを許す）」になった。「Security のタブ」の字面は無い（Verify）。`M025-SC5-1` の手順と期待も C4 のとおり。「### M025 の記録」に、前提 A8、再確認の日付・CI の run の URL・Windows のビルド番号・行と合否・診断アプリの記録の項目があり、`reg query` の項目は `Get-ItemProperty` に直った。d3b5f24 の手順書で「## 確認の表」「## M024 の確認の表」「### M023 の記録」「### M024 の記録」「## 前提の記録」が 1b25f33 と同じであることを、節を切り出して比べて確かめた（5つとも same）。「## M025 の確認の表」の `M025-` の行は20。
- ✅ T007/IF1 — 準備 9 が、T006 の作った診断アプリを書く。
- ✅ T007/IF2 — 準備 2・9 が、`sekka-imm-probe.exe` は `windows-sekka-x86` に `sekka_tip.dll` と並んで入り、x64 版は `windows-sekka-x64` にあり、登録・インストールは要らず、好きなフォルダに置いてダブルクリックで起こすと書く。
- ✅ T007/IF3 — 準備 9 がタイトル `Sekka IMM probe (x86)`・`Sekka IMM probe (x64)` を書く（T006 の `TITLE` と一致）。
- ✅ T007/IF4 — 準備 9 が、1行目の `text: ` は `WM_CHAR` の文字の並び（`<CR>`・`<TAB>`・`<U+XXXX>`）で、2行目から下はメッセージの行で新しいものが下（最後の40行）、形は `<通し番号> <メッセージ名> <中身>` と書く（`describe.rs` の `MAX_LINES` 40 と一致）。
- ✅ T007/IF5 — 準備 9 がキーの行を `vk=0xHH <VK の名前> scan=0xHH`、` up`・` repeat` と書き、`VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY` の読み方を示す（`key_body` と一致）。
- ✅ T007/IF6 — 準備 9 が文字のメッセージを `ch=U+XXXX` と、表示できればその文字と書く（`char_body` と一致）。
- ✅ T007/IF7 — 準備 9 が `WM_IME_COMPOSITION lparam=0x… GCS_RESULTSTR|…` を確定の結果、`GCS_COMPSTR` を未確定と書く。
- ✅ T007/IF8 — 準備 9 が、そのほかの `WM_IME_*` は `wparam=0x… lparam=0x…` と書く。
- ✅ T007/IF9 — 手順書と表は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION`・`WM_IME_CHAR`・`WM_CHAR`）を使う。
- ✅ T007/IF10 — 手順書の形が合う: 見出しの位置、列 `| id | 手順 | 期待 | 合否 | 備考 |`、`M025-IMM-1`〜`-7`、合否と備考は空、「### M025 の記録」の6項目、M025 の表は20行で id は不変。上の確かめと isolated Verify と T004 の regression で確かめた。

Warnings (non-blocking):
- 準備 4 に、`Unblock-File` には管理者の PowerShell が要るという注を足した（Approach の挙げた項目の外だが、M025 の準備の範囲で、凍結した節ではない）。

Contract violations (blocking):
- none

## Intent coverage

### SC3 — Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 3 の持ち分（T005/AC1、T007/AC1）。1回目の手確認の `M025-SC3-1` の否（Notepad++ で Enter の改行が入らない）について、T005 は CUAS の文脈でだけ「確定してから素通し」のキーを Test 段で確定して FALSE を返す（C3、SYNTHESIS の Settled「IMM32 互換の文脈の素通し」どおり）。`cuas_` の15本が CI で ok。T007 は Notepad++ の surface の walkthrough（PowerShell の x86 の登録、準備 9 の診断アプリ、`M025-IMM-1`〜`-7`、再確認の範囲）を届けた。E8（criterion SC3）: 素通しのキー（Tab、Ctrl-S・Alt-F）の行 `M025-SC3-3` と `M025-IMM-2`・`-4` がある。E9（held-out）は wave 1 の `start_policy.rs::e9_` と手確認の `M025-E9`（1回目で合）。N6（judgment）: この wave は exe を起こすコードを変えていない（T005 の diff に `launch`・`start_policy` は無い）。実の CUAS で改行が確定の後に1つだけ入るか（同期の書き込みが通るか、メッセージの順）は CI では確かめられない。それは wave 4 の T008（作者の2回目の記録の書き写し）の持ち分で、この SC の最終の判定は作者の記録が揃ってからになる（LESSONS 023・024）。

### SC4 — 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 3 の持ち分（T007/AC2）: 準備 7 が PowerShell の HKCU の Run だけで打てる形になり、`M025-SC4-2` の手順と期待が C2 の文（Run で起きていれば知らせなし、遅延の間は英字のまま入り知らせが1回）に合う。E11（criterion SC4）: 期待の文と準備 7・表の後の注にある。N7（judgment）: HKLM・サービス・タスクスケジューラ・管理者の権限を使わない（手順書の grep が0件、本文の「書くのは自分の利用者の HKCU の Run の値1つだけ」）。E10（held-out）は wave 1 の `registration.rs::e10_`。作者の再確認の `M025-SC4-2` の記録は T008 の持ち分。

### SC5 — 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。: pass
- ✅ wave 3 の持ち分（T007/AC3）: 準備 8 と `M025-SC5-1` の確かめ方が、C4 の後の SC5 の文（Integrity 列が AppContainer、そのアプリで変換できる、パイプは AC だけ）と同じになった。「Security のタブ」の誤った見分け方は消えた。「### M025 の記録」の選んだストアアプリの項目は「そのアプリで変換できたこと」を求める。E12・N8 は dismissed。手順書の記録欄への値の書き写しは T008/AC2 の持ち分。

### SC6 — Windows の CI のジョブ（x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査と、単語登録と2つのクライアント〔1つは AppContainer の中〕の間の登録と学習の共有の打鍵列を含むサーバの統合テスト）と、Linux の既存の CI のジョブが緑のまま。: pass
- ✅ wave 3 の持ち分（T006/AC1）: run 48564363146（head d3b5f24）の windows-sekka job 149214964524 が success。i686 の TIP と診断アプリのビルド・clippy・import の検査（x86 の `sekka_tip.dll` と `sekka-imm-probe.exe` に VCRUNTIME・api-ms-win-crt が無い）が通り、`windows-sekka-x86` に2つを上げた。`test result: FAILED` は0件。Linux の既存のジョブ（e2e・fcitx5-sekka・libsekka・libsekka Windows・nix・tools・commitlint）も success。E13（held-out、`.github/workflows/ci.yml`）: import の検査のステップが i686 の DLL（と今回の i686 の probe）を調べ、ログに `target/i686-pc-windows-msvc/release/sekka_tip.dll imports:` が出る。E14（held-out）は wave 1 の `candidates.rs::e14_` と、TIP の `e14_version_` が今回も ok。N5（judgment）: libsekka は 1b25f33 から変わっていない（`git diff --quiet` が exit 0）。TSF test host の spike の失敗はゲートでない。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - SC3 の本当の合否（CUAS で Enter の改行が確定の後に1つだけ入るか、Tab が二重にならないか、Test 段の中の `TF_ES_SYNC` が通るか）は、作者の2回目の手確認（`M025-IMM-1`〜`-7` と `M025-SC3-1`・`-3`・`SC4-2`・`SC5-1`）でしか分からない。wave 4 の T008 の前に、作者が run 48564363146 の artifact（`windows-sekka-x64`・`windows-sekka-x86`）で打って PR に貼る必要がある。否のときは案 B の相談になる（PLAN の利用者の判断）。
  - `verify-ledger.jsonl` に T005（0081ba2）の行が無い。証拠は task Log と dispatch の `verify.json`（exit 0）にある。
  - T005 の landing の親（76534dd）は記録された base（9c51723）と違う。並列の round の後の順の land で、T005 の files は base と親で同一なので、reconstructed の結果は同じ。
