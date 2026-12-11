# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

<!-- 再レビュー（plan だけの build recovery の後）。review HEAD 8095b564dafa9b7287ca26c57bcfa56f771a157d（sidecar wave-3-cycle-1、`git log` で確かめた）。検査方式: immutable patch（記録されたコミットを `git show`／`git diff` で直に見た）。
     前のレビュー（.project/plan/build-recovery-683807714e116607830122fd31efc2491ac80416/review/wave-3.cycle1.md、pass）は plan の書き換えだけで無効になった。その証拠を手がかりに、各主張を下のとおり自分で確かめ直した。
     58e6e82（前の wave 3 の review pass）から 8095b56 までの差分は .project/ だけ（STATE.md・PLAN.md・enter-imm32-investigation.md の追記・SYNTHESIS.md・T008〜T010 の task file・前の review の移動）。T005・T006・T007 の task file は変わっていない（`git diff --stat 58e6e82 HEAD` に出ない）。製品のコードは d3b5f24 から 8095b56 まで変わっていない（`git diff --stat d3b5f24 HEAD -- . ':!.project'` が空）ので、d3b5f24 の CI の run がそのまま今の製品の証拠になる。
     Windows の証拠: draft PR #28 の run 48564363146（`gh run view` を今回実行: headSha d3b5f248912c583ece8ecd02baac48a8f9507a5b、status completed、conclusion success）。job "windows-sekka (Rust, Windows)" 149214964524 = success、e2e 149214967773・fcitx5-sekka 149216413676・libsekka 149214963830・libsekka Windows 149214963628・nix 149214962971・tools 149214963634・commitlint 149214963812 = success。"windows-sekka TSF test host (spike, not a gate)" 149214963922 = failure（ゲートでない、INTENT Constraints）。
     保存した job 149214964524 のログ /tmp/claude-1000/s/222339128926/scratchpad/m025-w3-winlog.txt を今回 grep した: `test result: FAILED` は0件、`test result: ok` は15件、`cuas_` の15本はどれも ok（ok でない行は0件）、`describe_` の5本が ok、import の検査に `target/i686-pc-windows-msvc/release/sekka_tip.dll imports:` と `…/sekka-imm-probe.exe imports:` が出る。
     libsekka・fcitx5-sekka・e2e は 1b25f33 から 8095b56 まで変わっていない（`git diff --quiet 1b25f33 HEAD -- libsekka fcitx5-sekka e2e` が exit 0）。
     今の PLAN.md の wave 3 の持ち分: Intent coverage で SC3 = T005/AC1・T007/AC1、SC4 = T007/AC2、SC5 = T007/AC3、SC6 = T006/AC1（変わったのは SC3 に T008/T009/T010 の行が足されたことと、記録の書き写しが T008 から T010 に移ったこと）。Surface contract では Notepad++ の surface が T007 から T009 に移り、T007 にはストアアプリの surface（SC4・SC5、block の本文は変わっていない）が残る。Held-out checks の表に wave 3 の task の行は無い（変わっていない）。 -->

## T005 — IMM32 互換の層（CUAS）の文脈に限り、libsekka が「確定してから素通し」と判定したキーを Test 段で本番の処理にかけて確定を同期で書き、FALSE を返してキーをアプリへ届ける: pass

検査方式: immutable patch。landing 0081ba2264bf4b16fedd22cdca4a8283ad590e23 の親は 76534dd0f196613b79f238ef08ab690dcec5d4d9 で、記録された base 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2 ではない（T006 と同じ並列の round で、T006 と ledger のコミットの後に land した）。`git diff --quiet 9c51723 76534dd -- windows-sekka/tip` が exit 0 なので、T005 の files の blob は base と親で同じで、patch を base に当てた結果は landing の blob と一致する（同一性 (a) の代替条件）。製品は d3b5f24・8095b56 でも同じ（上の差分）なので、判定に使った sidecar のファイルの blob は landing の blob と同じ（同一性 (b)）。変えたパスは `windows-sekka/tip/src/{client,lib,transitory}.rs`・`tip/src/tsf/mod.rs`・`tip/tests/client.rs` と task file で、どれも `files` の中（`git show --stat 0081ba2`）。Verify の証拠は orchestrator の isolated Verify（task Log と `.git/gsd-path/dispatch/gsd-path-M025/90769f17944579345c52dca5cd3c480fefb8051f/T005/manual-2026-12-10T140409+0000/verify.json` を今回読んだ: base 9c51723、location sidecar gsd-path-verify/task-t005-verify、exit_code 0、regressions[0] は T003 の Verify で exit_code 0）。

- ✅ T005/AC1 — `transitory.rs:60-95`: `is_transitory`・`is_cuas(static_flags, CompartmentValue)` は `TF_SS_TRANSITORY` が立ち、かつ compartment `{A94C5FD2-C471-4031-9546-709C17300CB9}` の値が `I4` でビット `EMULATED_DOCUMENT_BIT`（0x01）が立つときだけ真で、flags が読めない（`None`）ときは偽。`test_answer` が `ProcessNow` を返すのは `Verdict::CommitThenForward if cuas && !is_release` だけ（`transitory.rs:95`）。`cuas_` の単体テストは `transitory.rs:107-177` に6本（両方の条件、読めないとき、ProcessNow、Eat・Pass・key up、ほかの文脈、GUID）。`tsf/mod.rs:491-528` の `test_key` は key down のときだけ `is_cuas_context`（`tsf/mod.rs:637`）を読み、`Processed` なら `process_now` で `TF_ES_SYNC | TF_ES_READWRITE`（`tsf/mod.rs:199`）で書き、書き込みの失敗では `Client::defer` する。`tsf/mod.rs:238` で composition を終える前に `take_deferred` を書く。`tests/client.rs` の `cuas_` は、プロセス内5本（`tests/client.rs:1374-1408`: commit_then_forward・following・write_failure・other_contexts・server_lost）と `_over_the_pipe` 4本（`tests/client.rs:1570-1591`）で、どれも CI の run 48564363146 で ok（保存したログ）。手確認の結果は下の SC3 と Warnings に記録した（案A の否は、Approach の「危険 (1)」が実測で出たもので、この AC の判定〔実装と自動テストの形〕を変えない）。
- ✅ T005/AC2 — 8095b56 の `grep -rnE 'SendInput\(|PostMessage[AW]?\(|keybd_event\(|SendMessage[AW]?\(' windows-sekka` で当たるのは、既存の `tsf-testhost/src/host/mod.rs:618`（テスト用ホスト、この wave では触っていない）だけで、`tip/src` には無い（isolated Verify の否定の grep も通った）。足した `unsafe` は `is_cuas_context` などの `GetStatus`・`GetDocumentMgr`・`GetCompartment`・`GetValue`・VARIANT の読み・`VariantClear` で、どれも COM の FFI で、直前に `// SAFETY:` がある（前のレビューの確かめを landing の blob が同じことで引き継ぐ）。protocol・server・libsekka は変わっていない（`git show --stat 0081ba2` のパスと上の `git diff --quiet`）。COM のメソッドは今までどおり `guard` を通る。
- ✅ T005/AC3 — isolated Verify（fmt、ホスト・x86_64・i686 の clippy の `-D warnings`、`cargo test -p sekka-tip`、禁止の grep、既存のテストの名前の確かめ）が exit 0。T003 の Verify の regression が exit 0（verify.json）。CI の windows-sekka job 149214964524 が success（Windows の clippy・テストを含む）。
- T005/IF — Interface contract は `None`。

Warnings (non-blocking):
- 作者の2回目の手確認（run 48564363146 の artifact、2026-12-11、`.project/plan/enter-imm32-investigation.md` の追記）で、案A では Notepad++ の 32 ビット版の Enter の改行が確定した語の前に入った（M025-IMM-1・M025-SC3-1 否）。診断アプリの記録（106〜116）では、Tab も `WM_KEYDOWN vk=0x09 VK_TAB`（106）が確定の結果の `WM_IME_COMPOSITION … GCS_RESULTSTR`（107）より先に配られ、`WM_CHAR ch=U+0009`（113）が語の `WM_CHAR`（114・115）より前に並ぶ。Test 段の `TF_ES_SYNC | TF_ES_READWRITE` の書き込みは通った（未解決の 3 は解けた）。これは T005 の Approach が名指しした「危険 (1)（順序）」で、Approach は「崩れたら案 B を相談する。この task で案 B の仕組みを先回りして足さない」と定めている。利用者の裁定（2026-12-11「(1) 案B を実装する」）と SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」で、今の PLAN.md は wave 4 の T008（`supersedes: [T005]`）が案A の道を取り除いて置き換えると決めている。wave 3 の中で直すものではない。
- `.project/build/verify-ledger.jsonl` には T005（0081ba2）の行が無い（今回読んだ: 行は T001・T003・T004・T006・T007 の5つ）。T005 の isolated Verify の証拠は task Log と dispatch の `verify.json`（exit 0、base 9c51723）による。
- `OnCompositionTerminated`（アプリが自分で composition を終えた）の `Client::reset` は預かった確定を捨てる。アプリは終えた composition の文字を残すので確定は失われないが、Approach の「捨てずに文書へ書く」の読み方に少し幅がある。T008 が案A の預かりの道ごと置き換えるので、ここでは追わない。

Contract violations (blocking):
- none

## T006 — IMM32 で動き、届いたキーと IME のメッセージ（WM_KEYDOWN・WM_KEYUP・WM_CHAR・WM_IME_*）を VK と文字のコードとともに自分の窓に出すだけの診断アプリ sekka-imm-probe を足し、Windows の CI で x64 と x86 にビルドして artifact に入れる: pass

検査方式: immutable patch。landing 79cb9d5f89e639a0c4dee8944a7901c50700a956 の親は、記録された base 9c517236ecfb718b5cc7ccf3ac6c595d0db1c8f2 と一致する（`git rev-parse 79cb9d5^`）。変えたパスは `.github/workflows/ci.yml`・`windows-sekka/{Cargo.toml,Cargo.lock}`・`windows-sekka/imm-probe/{Cargo.toml,src/main.rs,src/describe.rs}` と task file で、どれも `files` の中（`git show --stat 79cb9d5`）。製品は 8095b56 まで変わっていない。Verify の証拠は `verify-ledger.jsonl` の commit 79cb9d5 の行（exit_code 0、execution base 9c51723、sidecar gsd-path-verify/task-t006-verify）と dispatch の `verify.json`（exit_code 0、regressions[0] は T001 の Verify で exit_code 0）。

- ✅ T006/AC1 — workspace の members に `imm-probe` があり、`imm-probe/Cargo.toml` の依存は `[target.'cfg(windows)']` の `windows` だけ（`sekka*` に依らない）。isolated Verify（Linux・x86_64・i686 の clippy の `-D warnings`、ci.yml の YAML の確かめ）が pass。ci.yml の差分は `Clippy (x86 IMM32 probe)`・`Build the x86 IMM32 probe (release)`・import の検査の引数と `windows-sekka-x86` の path への `target/i686-pc-windows-msvc/release/sekka-imm-probe.exe` の追加。CI のログ（保存したもの）で import の検査が `target/i686-pc-windows-msvc/release/sekka-imm-probe.exe imports:` を出し、job 149214964524 が success。T001 の Verify の regression が exit 0。
- ✅ T006/AC2 — `main.rs`: Win32 のトップレベルの窓1つで、ループは `GetMessageW` → `TranslateMessage` → `DispatchMessageW`。`window_proc` は `catch_unwind` で包み、`WM_PAINT` のほかはどれも `DefWindowProcW` に渡す。TSF・`ImmDisableIME`・`ImmAssociateContext`・ファイル・レジストリ・ネットワーク・`OutputDebugString`・DPI の宣言は無い（isolated Verify の否定の grep）。`describe_` のテスト5本（`keydown_return`・`processkey`・`char_cr_and_text_line`・`ime_composition_gcs_resultstr`・`keeps_the_latest_lines`）が CI で ok（保存したログを今回 grep）。作者の2回目の手確認で、x86 の診断アプリはタイトル `Sekka IMM probe (x86)` で動き、`WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F`・`WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE|GCS_RESULTSTR|GCS_RESULTCLAUSE`・`WM_IME_CHAR ch=U+6F22 漢`・`WM_IME_NOTIFY wparam=0xF lparam=0x1404F7`・`WM_KEYUP … up` の形の行を出した（investigation の追記）。案B を決める材料という目的を実際に果たした。
- ✅ T006/IF1 — 診断アプリは T006 が作った（`windows-sekka/imm-probe`）。T007 の手順書の準備 9 がそれを書く（`manual-check.md:212`）。
- ✅ T006/IF2 — exe 名は `sekka-imm-probe`（bin 名）。x86 は i686 の release（`+crt-static`、import の検査で C ランタイムが無い）で `windows-sekka-x86` に `sekka_tip.dll` と並べて上げ、x64 は workspace の release build で `windows-sekka-x64` に入る。引数は読まない。
- ✅ T006/IF3 — `main.rs` の `TITLE` が `cfg(target_arch = "x86")` で `Sekka IMM probe (x86)`、それ以外で `Sekka IMM probe (x64)`。手確認の記録でも x86 のタイトルが出た。
- ✅ T006/IF4 — `WM_CHAR` の文字だけを `text` に積み、`\r` → `<CR>`、`\t` → `<TAB>`、ほかの制御文字 → `<U+XXXX>`（どれも `describe.rs` の `text_token`）。1行目に `text:` の行、その下にメッセージの行を古い順に描き新しい行が下。行の形は `describe` の `{seq} {name} {body}`（手確認の記録の行の形と一致）。
- ✅ T006/IF5 — `key_body` は `vk=0x{:02X}`、VK の名前、`scan=0x{:02X}` の順で、key up に ` up`、繰り返しに ` repeat`。`vk_name` は `VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY`・`VK_CONTROL`・`VK_SHIFT`・`VK_MENU`・`VK_ESCAPE`・`VK_BACK` と `VK_A`〜`VK_Z`（テスト `describe_keydown_return`・`describe_processkey`）。
- ✅ T006/IF6 — `char_body` は `ch=U+{:04X}` で、制御文字でなければその文字を付ける（記録の `WM_IME_CHAR ch=U+6F22 漢`）。
- ✅ T006/IF7 — `WM_IME_COMPOSITION` の行は `lparam=0x{:X} ` の後に立っている `GCS_*` を `|` でつないだもの（`GCS_RESULTSTR`・`GCS_COMPSTR` を含む。テスト `describe_ime_composition_gcs_resultstr`、記録の 107 行）。
- ✅ T006/IF8 — そのほかの `WM_IME_*` は `wparam=0x{:X} lparam=0x{:X}`（記録の 110〜112 行）。
- ✅ T006/IF9 — `message_name` は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION` など）。

Warnings (non-blocking):
- x86 の probe は `oleaut32.dll` を import する（`windows` crate の error の文字列のため）。C ランタイムではなく、検査の対象外。

Contract violations (blocking):
- none

## T007 — 手順書の32ビットの regsvr32・HKCU の Run を PowerShell の書き方に直し、LPAC の見分け方（C4）と M025-SC4-2 の期待（C2）を直し、診断アプリの準備と「M025 の IMM32 の確認の表」・再確認の記録の欄を足す: pass

検査方式: immutable patch。landing 39d8be8ae4eee40412ca52c30a608983976ce015 の親は、記録された base 0081ba2264bf4b16fedd22cdca4a8283ad590e23 と一致する（`git rev-parse 39d8be8^`）。変えたパスは `windows-sekka/docs/manual-check.md` と task file だけ（`files` の中）。`git diff --quiet 39d8be8 HEAD -- windows-sekka/docs/manual-check.md` が exit 0 なので、sidecar の手順書は landing の blob と同じ。Verify の証拠は `verify-ledger.jsonl` の commit 39d8be8 の行（exit_code 0、base 0081ba2、sidecar gsd-path-verify/task-t007-verify、stdout `ok`）と dispatch の `verify.json`（exit_code 0、regressions[0] は T004 の Verify で exit_code 0・stdout `ok`）。

- ✅ T007/AC1 — 準備 5 は x86 の登録と削除を `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"`（`/u`）の形で書き、コマンドプロンプトの書き方は残っていない（Verify）。準備 9（`manual-check.md:212`）に診断アプリの artifact・タイトル・`text:` の行・`VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY`・`GCS_RESULTSTR` の読み方がある。「## M025 の IMM32 の確認の表」（`manual-check.md:390`）は「## M025 の確認の表」（`:315`）の後・「## 記録欄」（`:426`）の前にあり、`^\| M025-IMM-[1-7] ` の行を今回数えて7。合否と備考は空（例 `M025-IMM-1` は `:410`）。否のときの書き写しの注と再確認の範囲がある。表の期待は land した T005（案A）の振る舞いを書いている（PLAN の T007 → T005 の前提の効果どおり）。今の PLAN.md では、この表の前書き・期待・注を案B に合わせるのは wave 4 の T009 の持ち分で、Notepad++ の surface も T009 に移った（Dependency notes の T009 の行が「IMM32 の表の行の数と id は変えず」と T007 の形を引き継ぐ）。
- ✅ T007/AC2 — 準備 7 は `Set-ItemProperty`・`Get-ItemProperty … | Select-Object -ExpandProperty Sekka`・`Remove-ItemProperty` を `'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'` に使う。`reg add`・`reg query`・`reg delete` の行は0件（今回 grep）。N7: `HKLM:`・`schtasks`・`Register-ScheduledTask`・`New-Service` は手順書に0件（今回 grep）。`M025-SC4-2` の期待は、Run でサーバが起きていれば最初の打鍵から変換でき知らせが出ないこと、遅延の間の打鍵は英字のまま入り知らせが1回出ること（C2）。
- ✅ T007/AC3 — 準備 8 と `M025-SC5-1` の LPAC の確かめは Integrity 列が `AppContainer` でそのアプリで変換できること（パイプは AC だけ）で、「Security のタブ」の字面は0件（今回 grep）。「### M025 の記録」（`:452`）に前提 A8 と再確認の項目がある。M023・M024 の表と記録・前提の記録が base 1b25f33 のままで「## M025 の確認の表」が20行であることは、isolated Verify と T004 の regression（どちらも exit 0）で確かめた。
- ✅ T007/IF1 — 準備 9 が、T006 の作った診断アプリを書く。
- ✅ T007/IF2 — 準備 2・9 が、`sekka-imm-probe.exe` は `windows-sekka-x86` に `sekka_tip.dll` と並んで入り、x64 版は `windows-sekka-x64` にあり、登録・インストールは要らず、ダブルクリックで起こすと書く。
- ✅ T007/IF3 — 準備 9 がタイトル `Sekka IMM probe (x86)`・`Sekka IMM probe (x64)` を書く（T006 の `TITLE` と一致）。
- ✅ T007/IF4 — 準備 9 が、1行目の `text: ` は `WM_CHAR` の文字の並び（`<CR>`・`<TAB>`・`<U+XXXX>`）で、2行目から下はメッセージの行で新しいものが下、形は `<通し番号> <メッセージ名> <中身>` と書く。
- ✅ T007/IF5 — 準備 9 がキーの行を `vk=0xHH <VK の名前> scan=0xHH`、` up`・` repeat` と書き、`VK_RETURN`・`VK_TAB`・`VK_PROCESSKEY` の読み方を示す（`key_body` と一致）。
- ✅ T007/IF6 — 準備 9 が文字のメッセージを `ch=U+XXXX` と、表示できればその文字と書く（`char_body` と一致）。
- ✅ T007/IF7 — 準備 9 が `WM_IME_COMPOSITION lparam=0x… GCS_RESULTSTR|…` を確定の結果、`GCS_COMPSTR` を未確定と書く。
- ✅ T007/IF8 — 準備 9 が、そのほかの `WM_IME_*` は `wparam=0x… lparam=0x…` と書く。
- ✅ T007/IF9 — 手順書と表は Win32 の名前のまま（`WM_KEYDOWN`・`WM_IME_COMPOSITION`・`WM_IME_CHAR`・`WM_CHAR`）を使う。
- ✅ T007/IF10 — 手順書の形が合う: 見出しの位置（`:315`・`:390`・`:426`・`:452`）、列 `| id | 手順 | 期待 | 合否 | 備考 |`、`M025-IMM-1`〜`-7` の7行で合否と備考は空、「### M025 の記録」の再確認の項目、M025 の表は20行（isolated Verify と T004 の regression）。

Warnings (non-blocking):
- 準備 4 に、`Unblock-File` には管理者の PowerShell が要るという注を足した（Approach の挙げた項目の外だが、M025 の準備の範囲で、凍結した節ではない）。
- T007 の Interface contract の「T008 が埋める」は、今の PLAN.md では T010（旧 T008 の番号を改めたもの）が埋める。task file は byte 同一のまま残すと brief にあり、PLAN.md の Dependency notes が改番を記録しているので、判定は変えない。
- 「M025 の IMM32 の確認の表」の期待（診断アプリで `VK_PROCESSKEY` が出ない、確定の結果が元のキーの `WM_KEYDOWN` より先）は案A の振る舞いで、案B（押下は `VK_PROCESSKEY`、確定の結果の後に返したキーの down・up が1組）とは合わない。T009 が land するまで、手順書の期待は今の製品の先の振る舞いと食い違う。作者の3回目の確認は T009 の land の後の手順書で行うこと。

Contract violations (blocking):
- none

## Intent coverage

### SC3 — Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 3 の持ち分（今の PLAN.md の Intent coverage で T005/AC1・T007/AC1）は両方 pass（上の task の節）。SC3 の成り立ちは今の PLAN.md で T001/AC2・T004/AC3・T005/AC1・T007/AC1・T008/AC1・T009/AC1・T010/AC1 の共同の持ち分で、作者の記録の書き写し（T010）が揃ってから final review が判定する。
- ✅ 手確認の証拠（2回目、案A、run 48564363146 の artifact、2026-12-11）: Notepad++ の 32 ビット版の Enter の改行は確定した語の前に入った（M025-IMM-1・M025-SC3-1 否）。診断アプリの記録で、Tab の `WM_KEYDOWN` が確定の結果より先に配られることも分かった（`.project/plan/enter-imm32-investigation.md` の追記 2026-12-11）。つまり wave 3 の製品（案A）は SC3 の「打鍵表がメモ帳と同じ結果」を Notepad++ で満たさない。これは T005 の Approach が名指しした危険 (1) が出たもので、利用者の裁定（2026-12-11「(1) 案B を実装する」）と SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」により、今の PLAN.md は wave 4 の T008（`supersedes: [T005]`）・T009 と wave 5 の T010 にこの部分を割り当てている。wave 3 の task の contract（実装・自動テスト・手順書の形）は満たされているので、この wave を止めて同じ直しの fix task を作ることはしない。SC3 の最終の合否は T008 の後の3回目の記録で決まる。
- ✅ E8（criterion SC3）: 素通しのキー（Tab、Ctrl-S・Alt-F）の行 `M025-SC3-3` と `M025-IMM-2`・`-4` が手順書にある。E9（held-out）は wave 1 の `start_policy.rs::e9_` と手確認の `M025-E9`（1回目で合）。N6（judgment）: この wave は exe を起こすコードを変えていない（0081ba2 の diff に `launch`・`start_policy` は無い）。

### SC4 — 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 3 の持ち分（T007/AC2）: 準備 7 が PowerShell の HKCU の Run だけで打てる形になり、`M025-SC4-2` の手順と期待が C2 の文に合う。T007 が届けるストアアプリの surface（今の PLAN.md の Surface contract、block の本文は変わっていない）の walkthrough 3 の手順（`sekka-server.exe` が起きたのを見てから打つ、起きる前の打鍵は英字のまま入り知らせが1回）と手順書が一致する。E11（criterion SC4）: 期待の文と準備 7・表の後の注にある。N7（judgment）: HKLM・サービス・タスクスケジューラの字面が手順書に0件（今回 grep）。E10（held-out）は wave 1 の `registration.rs::e10_`。作者の記録の書き写しは T010 の持ち分。

### SC5 — 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。: pass
- ✅ wave 3 の持ち分（T007/AC3）: 準備 8 と `M025-SC5-1` の確かめ方が、C4 の後の SC5 の文（Integrity 列が AppContainer、そのアプリで変換できる、パイプは AC だけ）と同じで、「Security のタブ」の字面は0件。ストアアプリの surface の walkthrough 1 と一致する。E12・N8 は dismissed。記録欄への値の書き写しは T010/AC2 の持ち分。

### SC6 — Windows の CI のジョブ（x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査と、単語登録と2つのクライアント〔1つは AppContainer の中〕の間の登録と学習の共有の打鍵列を含むサーバの統合テスト）と、Linux の既存の CI のジョブが緑のまま。: pass
- ✅ wave 3 の持ち分（T006/AC1）: run 48564363146（headSha d3b5f24、製品は 8095b56 と同じ）の windows-sekka job 149214964524 が success。i686 の TIP と診断アプリのビルド・clippy・import の検査が通り、`windows-sekka-x86` に2つを上げた。保存したログで `test result: FAILED` は0件。Linux の既存のジョブ（e2e・fcitx5-sekka・libsekka・libsekka Windows・nix・tools・commitlint）も success。E13（held-out、`.github/workflows/ci.yml`）: import の検査がログに `target/i686-pc-windows-msvc/release/sekka_tip.dll imports:` を出す。E14（held-out）は wave 1 の `candidates.rs::e14_`。N5（judgment）: libsekka は 1b25f33 から変わっていない（`git diff --quiet` が exit 0）。TSF test host の spike の失敗（149214963922）はゲートでない。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - 案A（T005）は作者の2回目の手確認で否（Notepad++ で改行が確定した語の前に入る、Tab も同じ順序）。今の PLAN.md の T008（`supersedes: [T005]`）・T009・T010 がこれを引き受ける。wave 3 は task の contract では pass で、SC3 の最終の合否は T008 の後の3回目の記録で決まる。
  - 手順書の「M025 の IMM32 の確認の表」の期待は案A のまま。T009 が land するまで、作者に3回目の確認を頼まないこと。
  - `verify-ledger.jsonl` に T005（0081ba2）の行が無い。証拠は task Log と dispatch の `verify.json`（exit 0）にある。T005 の landing の親（76534dd）は記録された base（9c51723）と違うが、T005 の files は base と親で同一。
