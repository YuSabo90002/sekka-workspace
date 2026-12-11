# Plan — sekka-fcitx5 M025（windows-sekka M003: word-registration-everywhere）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka fcitx5-sekka e2e`
<!-- M024 の project Verify（archive/024-candidate-window/plan/PLAN.md）の形をそのまま使い、(1) 開発環境の Rust に i686-pc-windows-msvc の標準ライブラリがあること（T001 が rust-toolchain.toml と flake.nix の sha256 を合わせた結果）、(2) x86 の TIP の i686 の clippy（--lib だけ。dev-dependency の libsekka・サーバは i686 でビルドしない、INTENT 問い 4 (a)）を足し、最後の確かめを「libsekka/・fcitx5-sekka/・e2e/ を milestone の base 1b25f33 から変えていない」（N5・CHARTER veto 1・2、Linux の挙動と E2E を壊さない）に替えた。build-repair（INTENT C2〜C5）で、(3) IMM32 の診断アプリ（T006 の `sekka-imm-probe`、x86 で CI の artifact に入れる）の i686 の clippy を足した。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。Windows でのビルド・テスト（i686 のビルドと C ランタイムの import の検査、実のパイプと AppContainer の統合テスト）はこの環境では走らず、Windows の CI の run が証拠（下の「証拠の出どころ」）。 -->

## Config

- max_review_cycles: 4
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（x86 の TIP のビルドの土台・プロトコル版 3 とサーバの単語登録）

Goal: SYNTHESIS「For the planner」の早い wave で CI に乗せる2つ — (1) TIP が `i686-pc-windows-msvc` で `+crt-static` のままビルド・clippy を通り、C ランタイムの DLL を import しないこと（E13）と、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe` を起こす純粋な関数（E9・N6）を T001 で固める。`rust-toolchain.toml` の targets を変えると開発環境（`flake.nix` の fenix の sha256）が変わるので、ここで開発環境ごと通す。(2) 登録の状態・読み・プロンプト・組み立て中の語とカーソルを、プロトコル版 3 の `Output` で運べることを、サーバの統合テスト（単語登録の打鍵列 E1〜E3、2つの接続〔1つは AppContainer の中〕の間の登録と学習の共有 E6、正しく止めて起こし直した後の永続 E10、前の版の拒否 E14）で T002 が固める。ここで libsekka の登録の状態機械が Windows のキーの写し方（Ctrl-R・←→・Home・End・Delete）で Linux と同じに動かないと分かれば、TIP の表示（wave 2）の前に止めて作り直す。T001 と T002 は files が重ならず、データも受け渡さないので並ぶ。サーバの owner スレッドとパイプ（並行性）に触れ、wave 1 なので full。
Review depth: full

## Wave 2 — walking skeleton から surface まで（TIP の登録中の表示・手確認の手順書）

Goal: SYNTHESIS「Walking skeleton」の一本道 — サーバが版 3 の `Output.registration` を返す（T002）→ TIP が composition に読みを書き（語が空でも composition を終えない、E1）、自前のポップアップにプロンプトの行・組み立て中の語とカーソルの行・（あれば）候補を出し、UI 要素の届け出を合わせ、登録中のフォーカスの移動では TIP が終える composition の読みを消す（T003）→ 手順書に x86 の TIP の置き方と 32 ビットの regsvr32、HKCU の Run への登録、ストアアプリの選び方と記録、単語登録・共有・32 ビット・ストアアプリ・永続の確認の表（4つの surface の walkthrough）を足し、`PUBLISHING.md:115` の注を直す（T004）。T003 → T004 は手順書の期待が T003 の表示と T002 のテストで確かめた値に依るので、この順の層で走る。TSF のフォーカスの移動と composition の終わらせ方（並行性）に触れるので full。
Review depth: full

## Wave 3 — IMM32 互換の文脈の Enter を直し、診断アプリと手順書の直しを足す（build-repair、INTENT C2〜C5）

Goal: 作者の1回目の手確認（PR #28、2026-12-10、Windows 26200.10248、CI の run 48404473586）で否だった2行と見分け方の誤りを、INTENT の Corrections どおりに直す。(1) T005: Notepad++ 8.9.9.1 の 32 ビット版（IMM32 互換の層 CUAS の文脈）で、`Kanji` + Ctrl-J の後の Enter が確定はするが改行が入らない（M025-SC3-1 否、C3）のを、SYNTHESIS の Settled「IMM32 互換の文脈の素通し」どおりに直す — `ITfContext::GetStatus` の `TF_SS_TRANSITORY` と CUAS の文書の見分けで、その文脈でだけ libsekka が「確定してから素通し」と判定したキーを Test 段で本番の処理にかけ、確定を同期の edit session で書いて FALSE を返す。ほかの文脈（メモ帳・Edge・ストアアプリ）は従来どおり。判断は純粋な関数で単体テストし、Test 段で処理した後の Test・本番の答えが素通しになることを実のサーバ（プロセス内と、Windows では実のパイプ）で確かめる。(2) T006: IMM32 で動き、届いたキーと IME のメッセージを自分の窓に出すだけの診断アプリ `sekka-imm-probe.exe` を足し、Windows の CI で x86 にもビルドして artifact に入れる（案 A で直らなかったときに案 B を相談する材料、SYNTHESIS の同じ Settled 行）。(3) T007: 手順書の PowerShell の書き方（32 ビットの regsvr32・HKCU の Run）、LPAC の見分け方（C4）、M025-SC4-2 の期待（Run の遅延、C2）を直し、IMM32 の確認の表（Notepad++ の改行の順・Tab が二重にならない・診断アプリでの Enter と Tab の届き方・メモ帳・Edge・付箋が変わらないこと）を足す。T005 と T006 は files が重ならずデータも受け渡さないので並び、T007 は両方の land の後の層。TIP のキーの経路（Test 段と本番段、同期の edit session）に触れるので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 4 — IMM32 互換の文脈のキーを案B（本番段で食べて確定の後に post で返す）に直し、手順書の IMM32 の表を合わせる（build-repair、利用者の裁定 2026-12-11）

Goal: 作者の2回目の手確認（wave 3 の land の後、CI の run 48564363146）で、案A（T005: CUAS の文脈で Test 段に確定してキーを素通し）では Notepad++ の 32 ビット版の Enter の改行が確定した語の前に入った（M025-IMM-1・M025-SC3-1 否）。診断アプリの記録で、CUAS は確定の結果（`WM_IME_COMPOSITION` GCS_RESULTSTR・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`）を、素通しした `WM_KEYDOWN` が配られた後に send で届けると分かった（`.project/plan/enter-imm32-investigation.md` の追記 2026-12-11）。利用者の裁定「(1) 案B を実装する」と SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」どおりに、(1) T008: CUAS の文脈に限り、Test 段 TRUE・本番段で確定を書いて素通しになる key down を、本番段で食べて確定を書き、TIP のメッセージ専用窓を経由させてから元のキーを同じスレッドのフォーカス窓へ `PostMessageW` で返す（確定の結果の後ろに並べる、down・up をちょうど1組、post したキーを二重に変換しない、SendInput は使わない）。案A の Test 段で処理する道を取り除き（`supersedes: [T005]`）、CUAS の見分けは残す。CUAS でない文脈は T005 以前のまま。判断とメッセージの組み立て（lParam のビット、返す VK）は純粋な関数で Linux の単体テスト、Client の扱いは実のサーバ（プロセス内と Windows の実のパイプ）、実のメッセージ専用窓の順序は Windows の CI のテストで確かめる。(2) T009: 手順書の「M025 の IMM32 の確認の表」の前書き・期待・注を案B に合わせ（押下は `VK_PROCESSKEY`、確定の結果の後に返したキーの down・up が1組）、案A の再確認が否だったことと、3回目の確認の記録の欄を足す。T009 → T008 は手順書の期待が T008 の land した振る舞いを書くのでこの順の層で走る。files は重ならない。TIP のキーの経路（本番段、同期の edit session、メッセージ専用窓の post の順序）に触れる並行性の変更なので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 5 — CUAS の文脈で確定の書き込みが失敗したときに、返すキーの記録が残る不具合を直す（build-repair、利用者の裁定 2026-12-11）

Goal: wave 4 のレビュー（`.project/plan/build-recovery-e43678223d74beb18f698e862cc3008039e1b0f4/review/wave-4.cycle1.md`）の T008 の警告1を、利用者の裁定「不具合の直し: (1) 3回目の手確認の後に直す」どおりに T011 が直す。`Client::process_key_in` は、返すと決めたキーを `tsf/mod.rs` が確定を `write(..)?` で書く前に `ReplayTracker` に記録するので、書き込みが失敗すると記録が残り、Deactivate まで同じ VK の key down が `Seen::Returning` で素通しになってサーバに届かない（Enter で確定しなくなる）。書き込みが失敗したら記録を残さない（取り消す、または成功の後にだけ記録する）ように直し、直す前は落ちる回帰テスト（`tip/tests/client.rs` の `cuas_write_failed…_in_process`）を足す（憲章 II、すべてのバグ修正に回帰テスト）。書き込みが成功する通常の経路は変えないので、作者の3回目の手確認（CI の run 48785436791、11行すべて合）はそのまま有効で、4回目の手確認はせず、Linux の isolated Verify と Windows の CI の run を証拠にする。警告2（3回の経由の間に同じキーを速く押し直す場合）は通常の経路の見分け方を変えることになるので直さない（T011 の Approach）。TIP のキーの経路（本番段、同期の edit session、メッセージ専用窓の post との関係）に触れる並行性の変更なので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 6 — 作者の手確認の記録（1回目・2回目〔案A〕・3回目〔案B〕）を手順書に書き写し、3回目で分かった手順書の誤りを直す

Goal: LESSONS 024（作者の記録が会話だけにあると final review が unverifiable にする）に従い、作者の3回目の記録（wave 4 の land の後の CI の run 48785436791 の artifact、2026-12-11、「M025 の IMM32 の確認の表」の7行と M025-SC3-1・M025-SC3-3・M025-SC4-2・M025-SC5-1 がすべて合、事実は T010 の Context に写した。作者は PR のコメントにも貼る）と、1回目の記録（PR #28 の issuecomment-7566249631）・2回目の記録（案A の否と診断アプリの記録）を、T010 が手順書の「M025 の確認の表」・「M025 の IMM32 の確認の表」の合否・備考の列と「M025 の記録」欄に書き写す。あわせて、利用者の裁定（2026-12-11）「(1) IMM-2 は合、手順書に入力補完を切るを足す」どおりに、準備 8 の Notepad++ に入力補完を切る手順と理由を足し、Process Explorer の列の名前を `Integrity Level` に揃える（準備 8・M025-SC5-1 の手順と期待・記録の項目の名前）。記録の「気づいたこと」には、3回目の後に wave 5 で直した不具合は通常の経路を変えないことも書く（T011 の land が前提）。手順書（文書）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が全行の 合、3つの記録の事実、手順書の直しを確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- 4つの surface はどれも作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない（INTENT Users・Constraints）。証拠は作者が手順書 windows-sekka/docs/manual-check.md の M025 の確認の表と記録欄に残す結果（日付・Windows のビルド番号・各行の合否）で、PR のコメントにも貼る（INTENT の SC1〜SC5 の文、LESSONS 024）。final reviewer は walkthrough を自分では行えず、その記録（T010 が手順書に書き写したもの。1回目の記録、wave 3 の案A の後の2回目の記録、wave 4 の案B の後の3回目の記録）と Windows の CI の run のログで判定する。各 criterion は1つの surface の block にだけ書く決まりなので、SC1 はメモ帳、SC2（メモ帳から他のアプリへの共有）は Edge、SC3（32 ビットのアプリの打鍵表とサーバの起こし）は Notepad++、SC4（サインインし直した直後の最初のストアアプリ）と SC5（選んだストアアプリの記録）はストアアプリの block に置いた。どの walkthrough も、手順書の表を上から順に、ほかのアプリの行も含めて歩く。手順書の期待は「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。メモ帳と Edge の block は T004 が届けたまま。ストアアプリの block は、INTENT C2・C4 で期待と確かめ方が変わり、wave 3 の手順書の行（T007）で届け直したので T007 のまま。Notepad++ の block は、INTENT C3 の直しが案A（T005・T007）から案B（利用者の裁定 2026-12-11）に変わり、wave 4 の TIP の直し（T008）とその手順書の行（T009）で届け直すので T009 に移した。 -->

### Win11 仮想環境のメモ帳 — T004

Criteria: SC1
Entry: 仮想環境で手順書の準備（同じ CI の run の artifact `windows-sekka-x64` の `sekka_tip.dll`・`sekka-server.exe` を `C:\Program Files\Sekka\` に、`windows-sekka-x86` の `sekka_tip.dll` を `C:\Program Files (x86)\Sekka\` に置き、64 ビットと 32 ビットの `regsvr32` で登録し、`sekka-server.exe` を HKCU の Run に登録）をした後、メモ帳を開き Win+Space で Sekka を選ぶ
States: 空: プリエディットもポップアップも無い。読み込み中: サーバが居ないときの最初の打鍵は M023 と同じく素通しされ、その間にサーバが起こされる（ポップアップは出ない）。誤り: サーバを止めた・TIP とサーバの版が違う（プロトコル版 2 と 3 の混在）ときは、英字がそのまま入り、M023 の知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る（E14）。成功: 辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、composition には読み（入力中の表示属性）が残り、プリエディットの近くのポップアップにプロンプトの行（`<読み>登録 ` の形、libsekka のまま）と、組み立て中の語とカーソルの行が出る（語が空でも出る、E1）。語を打って Enter で登録が終わってその語が確定し、同じ読みの Ctrl-J でその語が第1候補に出る。Esc・Ctrl-G で Ctrl-R を押す直前の表示に戻る。登録中に別のアプリへフォーカスを移すと何も登録・確定されず、TIP が終えた composition の読みは消える
Walkthrough:
1. 行 `M025-SC1-1`: メモ帳で辞書に無い読みを打って Ctrl-J、Ctrl-R を押し、composition の読み・ポップアップのプロンプトの行・空の語とカーソルの行が見分けられることを見る（`M025-E1`）。語を打って Enter で登録と確定を見て、同じ読みの Ctrl-J でその語がその時の第1候補に出ることを見る。
2. 行 `M025-SC1-2`・`M025-SC1-3`: 登録の途中の Esc・Ctrl-G で、Ctrl-R を押す直前の表示（その時の第1候補の表示）に戻ることを見る。行 `M025-E2`: 組み立てている途中の Ctrl-R（入れ子）で、いちばん内側の段のプロンプト・語が出て、Enter・Esc で1段ずつ外へ戻ることを見る。行 `M025-E3`: 語が空のままの Enter と、送り仮名付きの変換（`OkonaU` + Ctrl-J）での Ctrl-R が fcitx5-sekka の README と同じ結果になることを見る。
3. 行 `M025-SC1-4`: 登録中に Alt+Tab で別のアプリへ移り、メモ帳に戻って何も確定・登録されていないこと（読みが残っていないこと）と、その読みの Ctrl-J に組み立てていた語が出ないことを見る。
4. 各行の合否を記録欄（日付・Windows のビルド番号・CI の run の URL）に書き、PR のコメントに貼る。

### Win11 仮想環境の Edge — T004

Criteria: SC2
Entry: 仮想環境の Edge で、アドレスバーに `data:text/html,<textarea autofocus></textarea>` を開いたページのテキスト欄（ネットワーク不要）と、比べるためのメモ帳・Notepad++ の 32 ビット版・選んだストアアプリ
States: 空: プリエディットもポップアップも無い。読み込み中: メモ帳と同じ。誤り: メモ帳と同じ（英字がそのまま入り、知らせが1回）。成功: メモ帳で登録した語と、メモ帳で2番目の候補を確定して学習させた読みの候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に同じ順で出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳の同じ読みの Ctrl-J に出る
Walkthrough:
1. 行 `M025-SC2-1`: メモ帳で語を登録し、別の読みで2番目の候補を確定して学習させる。Edge のテキスト欄で同じ2つの読みを Ctrl-J し、登録した語がその時の第1候補に出ること、学習した候補がメモ帳と同じ順で先頭に出ることを見る。
2. 行 `M025-SC2-2`・`M025-SC2-3`: 同じことを Notepad++ の 32 ビット版と選んだストアアプリで見る。
3. 行 `M025-SC2-4`: ストアアプリと Notepad++ の 32 ビット版でそれぞれ別の語を登録し、メモ帳で同じ読みの Ctrl-J にその語が出ることを見る。
4. 各行の合否を記録欄に書き、PR のコメントに貼る。

### Notepad++ の 32 ビット版 — T009

Criteria: SC3
Entry: 仮想環境に入れた Notepad++ 8.9.9.1 の 32-bit x86 版（タスクマネージャで 32 ビットと出るもの）で新しいタブを開き、Win+Space で Sekka を選ぶ（x86 の TIP は `C:\Program Files (x86)\Sekka\sekka_tip.dll` を管理者の PowerShell の `& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"` で登録したもの）。比べるために、同じ run の artifact `windows-sekka-x86` の診断アプリ `sekka-imm-probe.exe`（IMM32 で動き、届いたキーと IME のメッセージを自分の窓に出す）
States: 空: プリエディットもポップアップも無い。読み込み中: サーバが居ないときの最初の打鍵は素通しされ、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe`（64 ビットのサーバ）を起こし、続く打鍵から変換できる（E9）。誤り: サーバに届かないときは英字がそのまま入り、M023 の知らせが1回出る。成功: M023 の成功基準 3 の打鍵表（`kanji`・`Kanji`・`kanJi`・`KAnji` + Ctrl-J、Enter で確定と改行。期待はその時の第1候補）がメモ帳と同じ結果になり、Enter では確定した語の後に改行が1つだけ入る（C3 の直し、案B: IMM32 互換の文脈で、確定してから素通しするキーを本番段で食べ、確定の後に元のキーを同じ窓へ post で返す）。Test 段 TRUE・本番段 FALSE のキー（プリエディットがある状態の Tab、プリエディットが無い状態の Ctrl-S・Alt-F）が Notepad++ に届き、Tab は二重にならない。診断アプリでは、Enter・Tab の押下が `VK_PROCESSKEY` で出て、確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`・`WM_IME_CHAR`）の後に、返した元のキー（`VK_RETURN`・`VK_TAB` の `WM_KEYDOWN`）とその `WM_KEYUP` が1組だけ出る
Walkthrough:
1. 行 `M025-SC3-1`: Notepad++ の 32 ビット版で M023 の打鍵表を打ち、メモ帳と同じ結果（Enter で確定の後に改行が1つ）を見る。行 `M025-SC3-2`: 選んだストアアプリでも同じ打鍵表を打つ。
2. 行 `M025-SC3-3`: Notepad++ でプリエディットがある状態の Tab（確定してから Tab が1つ入る）と、プリエディットが無い状態の Ctrl-S（保存のダイアログ）・Alt-F（ファイルのメニュー）が届くことを見る。
3. 行 `M025-E9`: タスクマネージャで `sekka-server.exe` を終了させ（HKCU の Run があってもサインインし直さない）、Notepad++ の 32 ビット版で最初に打つ。最初の打鍵が素通しされて知らせが出た後、`sekka-server.exe` が起き（タスクマネージャで 64 ビットのプロセス）、続く打鍵で変換できることを見る。
4. 「M025 の IMM32 の確認の表」の行 `M025-IMM-1`〜`M025-IMM-7`: Notepad++ で `kanji`・`Kanji` + Ctrl-J、Enter の改行の順と数、`Kanji` + Ctrl-J、Tab が二重にならないこと、診断アプリで同じ Enter と Tab のメッセージの並び（押下の `VK_PROCESSKEY`、確定の結果、返した元のキーの down・up が1組、その前後）を記録し、メモ帳・Edge・付箋の Enter と Tab が変わらないことを見る。
5. 各行の合否を記録欄に書き、PR のコメントに貼る（案B の直しの後の確認は「M025 の記録」の3回目の項目）。

### AppContainer のストアアプリ — T007

Criteria: SC4, SC5
Entry: milestone の最初に手順書の手順で選んだストアアプリ（付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄の順に試し、Process Explorer の Integrity 列が `AppContainer` で、そのアプリで Sekka の変換ができる最初のもの。1回目の手確認では付箋 `Microsoft.Notes.exe`）の文字の欄
States: 空: プリエディットもポップアップも無い。読み込み中: AppContainer の TIP はサーバを起こさない（M023 のまま）ので、サーバが居なければ打鍵は素通しされ知らせが1回出る。HKCU の Run に登録した環境では、サインインの後に Run でサーバが起きていれば最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は英字のまま入り、知らせが1回出る（C2）。誤り: サーバが居ない・版が違うときは英字がそのまま入り、知らせが1回出る。成功: 打鍵表・単語登録・学習がメモ帳と同じに動き、サーバを止めて起こし直した後とサインインし直した後も、登録した語と学習した候補の順が残る。LPAC でないことは、サーバのパイプが AppContainer に ALL APPLICATION PACKAGES（AC）だけを許すので、そのアプリで変換できることで分かる（C4）
Walkthrough:
1. 行 `M025-SC5-1`: 手順書の選び方でストアアプリを選び、名前・Process Explorer の Integrity 列（`AppContainer`）と、そのアプリで変換できたこと（LPAC でない確かめ）を記録欄に書く。行 `M025-SC5-2`: Notepad++ 8.9.9.1 の 32-bit x86 版がタスクマネージャで 32 ビットと出ることを記録欄に書く。
2. 行 `M025-SC4-1`: 語を登録し候補を学習させ、確定から1秒以上待ってから、タスクマネージャで `sekka-server.exe` を終了させ、メモ帳から打ち始めてサーバを起こし直し、登録した語と学習した順が残っていることを見る。
3. 行 `M025-SC4-2`・`M025-SC4-3`: サインアウトしてサインインし直し、タスクマネージャで `sekka-server.exe` が起きたのを見てから最初にストアアプリで打って変換できること（知らせが出ない）、起きる前に打った打鍵は英字のまま入り知らせが1回出ること、登録した語と学習した順が残っていることを見る。
4. 各行の合否と選んだアプリの記録を記録欄に書き、PR のコメントに貼る。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC1 | T003 | AC1 |
| SC1 | T004 | AC1 |
| SC1 | T010 | AC1 |
| SC2 | T002 | AC2 |
| SC2 | T004 | AC2 |
| SC2 | T010 | AC1 |
| SC3 | T001 | AC2 |
| SC3 | T004 | AC3 |
| SC3 | T005 | AC1 |
| SC3 | T007 | AC1 |
| SC3 | T008 | AC1 |
| SC3 | T009 | AC1 |
| SC3 | T010 | AC1 |
| SC4 | T002 | AC3 |
| SC4 | T004 | AC4 |
| SC4 | T007 | AC2 |
| SC4 | T010 | AC1 |
| SC5 | T004 | AC5 |
| SC5 | T007 | AC3 |
| SC5 | T010 | AC2 |
| SC6 | T001 | AC1 |
| SC6 | T002 | AC1 |
| SC6 | T006 | AC1 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T003 | windows-sekka/tip/tests/client.rs::e1_ |
| E2 | T002 | windows-sekka/server/tests/registration.rs::e2_ |
| E3 | T002 | windows-sekka/server/tests/registration.rs::e3_ |
| E4 | T003 | windows-sekka/tip/src/cursor.rs::e4_ |
| E6 | T002 | windows-sekka/server/tests/registration.rs::e6_ |
| E9 | T001 | windows-sekka/tip/src/start_policy.rs::e9_ |
| E10 | T002 | windows-sekka/server/tests/registration.rs::e10_ |
| E13 | T001 | .github/workflows/ci.yml |
| E14 | T002 | windows-sekka/server/tests/candidates.rs::e14_ |

<!-- E1 は INTENT の Detail のとおり2つで縛る: サーバの統合テスト（T002 の registration.rs::e1_、登録中の Output の読み・プロンプト・語・カーソル）と、TIP の edit の単体テスト（T003 の tip/tests/client.rs::e1_、実のサーバに対して Ctrl-R の直後の Edit の preedit が読みで空でない＝composition を終えない）。表の行は両方を通る T003 の側に置いた。E6 は registration.rs の e6_（プロセス内の2接続と、Windows では実のパイプの2接続）と、Windows の CI でだけ走る server/tests/appcontainer.rs の AppContainer のプローブとの共有のテスト（T002）の2つで縛る。E9 は純粋な関数の単体テスト（Linux でも走る）と手順書の行 M025-E9（T004）。E10 はプロセス内のサーバを Server::shutdown で止めて同じユーザー辞書で起こし直す（Windows の CI でも走る）。E13 は CI の import の検査のステップ（.github/workflows/ci.yml）で、Verify はそのステップが i686 の DLL を調べることを静的に確かめ、合否の証拠は Windows の CI の run。E14 の TIP の側（版の違いを M023 の知らせとして見せる）は既存の tip/tests/client.rs::e14_version_error_passes_keys_and_tells_once が版 3 でもそのまま確かめる。 -->

## Dependency notes

- T003 → T002（data）: TIP が T002 の Interface contract の `sekka_protocol::{PROTOCOL_VERSION = 3, Registration, Output.registration}` を読み、`tip/tests/client.rs` の実のサーバ（`sekka-server` の版 3）で E1・登録の表示を確かめる。reviewer は T003 の `client.rs` が `output.registration` を読むことと、T002 の `protocol/src/lib.rs` の型が一致することで見る。
- T004 → T001（data）: 手順書の x86 の TIP の置き方が T001 の Interface contract の artifact 名 `windows-sekka-x86`・置き場所 `C:\Program Files (x86)\Sekka\sekka_tip.dll`・`%SystemRoot%\SysWOW64\regsvr32.exe`・x86 の TIP が起こす `%ProgramW6432%\Sekka\sekka-server.exe` を書く。
- T004 → T002（前提の効果）: 手順書の単語登録・共有・永続の行の打鍵と期待は、T002 の `server/tests/registration.rs` が libsekka の実の結果で確かめた打鍵列（辞書に無い読みで Ctrl-R に入れる打ち方、入れ子、空の語の Enter、送り仮名付きの Ctrl-R）から写す（LESSONS 023）。reviewer は手順書の行の打鍵が registration.rs の打鍵列と合うことで見る。
- T004 → T003（前提の効果）: 手順書の期待（composition に読み、ポップアップにプロンプト・語とカーソル・候補、フォーカスの移動で読みが消える）は T003 が land した TIP の表示を書く。T003 は T004 と files を共有しない。
- T001 と T002 は files を共有せず、データも受け渡さない（T001 は TIP の起こし方とビルドの土台、T002 はプロトコルとサーバ）。T002 の workspace の clippy は T001 の land の前後どちらでも通る。
- T005 は dep を持たない: 触る `tip/src/client.rs`・`tip/src/tsf/mod.rs`・`tip/src/lib.rs`・`tip/tests/client.rs` は wave 2 の T003（done）の files で、T003 の Verify も通して land する（その Verify が見る登録の表示・禁止の grep を壊さない）。T006 とは files もデータも共有しない（診断アプリは TIP も sekka-protocol も使わない）。
- T006 は dep を持たない: 触る `.github/workflows/ci.yml` は wave 1 の T001（done）の files で、T001 の Verify（i686 のビルド・clippy・C ランタイムの import の検査・`windows-sekka-x86` の artifact の形、i686 でテストを回さない）も通して land する。
- T007 → T006（data）: 手順書の準備と IMM32 の確認の表が、T006 の Interface contract の exe 名 `sekka-imm-probe.exe`・artifact `windows-sekka-x86`（と `windows-sekka-x64`）・窓のタイトル・行の書き方（`WM_KEYDOWN vk=0x0D VK_RETURN`・`VK_PROCESSKEY`・`WM_CHAR ch=U+000D` など）・`text:` の行を書く。reviewer は手順書の字面と T006 の `imm-probe/src` の書式が一致することで見る。
- T007 → T005（前提の効果）: IMM32 の確認の表の期待（Notepad++ で確定の後に改行が1つ、Tab が1つ、診断アプリで確定の文字が元のキーより先、メモ帳・Edge・付箋は変わらない）は、T005 が land した TIP の振る舞い（IMM32 互換の文脈に限り Test 段で確定して FALSE）を書く。reviewer は T005 の `tip/src/transitory.rs` の判断と表の期待が合うことで見る。
- T007 は wave 2 の T004（done）と `windows-sekka/docs/manual-check.md` を共有するので、T004 の Verify（M023・M024 の節と前提の記録が base 1b25f33 のまま、「## M025 の確認の表」がちょうど20行、HKCU の Run だけ、`SysWOW64\regsvr32`・`HKCU\Software\Microsoft\Windows\CurrentVersion\Run` などの字面）も通して land する。そのため IMM32 の行は M025 の表に足さず、別の節「## M025 の IMM32 の確認の表」に置き、前提 A8 の記録は「前提の記録」でなく「M025 の記録」に置く。
- T008 は dep を持たない: 触る `tip/src/transitory.rs`・`tip/src/lib.rs`・`tip/src/client.rs`・`tip/src/tsf/mod.rs`・`tip/src/tsf/edit.rs`・`tip/Cargo.toml`・`tip/tests/client.rs` は wave 3 の T005（done）と wave 2 の T003（done）の files。T005 の案A の道を取り除いて案B に置き換えるので `supersedes: [T005]`（T005 の Verify は `PostMessage` を禁じ案A の `cuas_` のテストを求めるので、置き換えの後は通らない。利用者の裁定 2026-12-11 と SYNTHESIS の Settled「IMM32 互換の文脈のキーの返し方（案B）」が案A を置き換えた）。T005 の Verify は退き、T008 の Verify が T005 の files の置き換えの振る舞いを見る。T003 の Verify（登録の表示・禁止の grep・既存の TIP のテスト）は files の重なりで T008 の land にも走る。
- T009 → T008（前提の効果）: 手順書の IMM32 の確認の表の期待（押下の `VK_PROCESSKEY`、確定の結果の後に返した元のキーの `WM_KEYDOWN`・`WM_KEYUP` が1組、Notepad++ で語の後に改行・タブが1つ、メモ帳・Edge・付箋は変わらない）は、T008 が land した TIP の振る舞いを書く。reviewer は T008 の `tip/src/replay.rs`・`tip/src/transitory.rs` の判断と表の期待が合うことで見る。T008 と T009 は files を共有しない。
- T009 → T006（data）: 手順書の診断アプリの行の期待が、T006 の Interface contract の行の書き方（`WM_KEYDOWN vk=0x0D VK_RETURN`・`VK_PROCESSKEY`・`WM_IME_COMPOSITION … GCS_RESULTSTR`・`WM_CHAR ch=U+000D` など）を書く。T006 は wave 3 で done。
- T009 は wave 2 の T004（done）と wave 3 の T007（done）と `windows-sekka/docs/manual-check.md` を共有するので、T004 の Verify と T007 の Verify（IMM32 の表がちょうど7行で `VK_PROCESSKEY`・`GCS_RESULTSTR`・`<CR>`・`<TAB>` などの字面、PowerShell の書き方、記録欄の `再確認`・`診断アプリ` の字面）も通して land する。そのため IMM32 の表の行の数と id は変えず、2回目（案A）の記録の項目の字面を残して3回目の項目を足す。
- T010 → T009（files の重なりと前提の効果）: T010 は T009 が形を決めた `windows-sekka/docs/manual-check.md` の「M025 の確認の表」・「M025 の IMM32 の確認の表」の合否・備考の列と「M025 の記録」欄（2回目・3回目の項目を含む）を埋める。加えて、作者が wave 4 の land の後の Windows の CI の run の artifact を仮想環境に入れて再確認の行を打ち、3回目の記録を PR のコメントに貼ったこと（前提の効果）が要る。orchestrator はその PR のコメントの URL と本文を T010 の brief に渡し、無いうちは T010 を dispatch せず作者に頼む。1回目と2回目の記録の事実は T010 の Context に写してある。T010 の land には T004・T007・T009 の Verify も走る。
- files を後の task と共有する task（T004 → T007 → T009 → T010）の Verify は、自分が足した・直した行・節・語の有無と、M023・M024 の部分が base 1b25f33 のままであることだけを見て、後の task が合否の列と記録欄を埋めても落ちないようにした（LESSONS 022）。ファイル全体の `cmp` や「base からの変更を自分の files に限る」確かめは置かない。
- 旧 T008（記録の書き写し、未着手・dispatch の記録なし）は build-repair（2026-12-11）で T010 に番号を改め、wave 5 に移した。
- build-repair（2026-12-11、3回目の手確認の後）: 作者の3回目の確認（CI の run 48785436791、head af18308）は11行すべて合だった。wave 4 のレビューの警告1の直しを T011（wave 5、full）として足し、記録の書き写しの T010 を wave 6（verify-only）に移した。T010 の番号は変えない（PLAN.md の Intent coverage・証拠の出どころなど wave の外の節が T010 を記録の task として引くので、番号を改めると wave 1〜4 のレビューの証拠が失われる）。そのため wave 5 の T011 が wave 6 の T010 より大きい番号になる。
- T011 は dep を持たない: 触る `tip/src/client.rs`・`tip/src/replay.rs`・`tip/src/tsf/mod.rs`・`tip/tests/client.rs` は wave 4 の T008（done）と wave 2 の T003（done）の files で、T008 の Verify（案B の判断・`replay_`・`cuas_` のテスト、`SendInput` などの禁止）と T003 の Verify（登録の表示・`client.rs` の並べ替えの禁止・既存の TIP のテスト）も通して land する。T005 の Verify は T008 の supersedes で退いたまま。T011 は通常の経路を変えないので、どちらの Verify もそのまま通る。T011 は wave 6 の T010 と files を共有しない。
- T010 → T011（前提の効果）: T010 は手順書の「### M025 の記録」の3回目の「気づいたこと」に、3回目の確認の後に確定の書き込みが失敗したときの不具合を直し、書き込みが成功する通常の経路は変わらない（だから3回目の記録はそのまま有効）と書く。これは T011 が land し、その AC3（通常の経路のテストが名前も表明も変えずに通る）を wave 5 の review が pass にしていることに依る。reviewer は T011 の landing と wave 5 のレビューの verdict で見る。
- T010 → T009（files の重なりと前提の効果）は上のとおり。3回目の記録はそろった（T010 の Context に写した）ので、T010 は T011 と wave 5 のレビューの後に dispatch できる。orchestrator は作者が PR #28 に貼った3回目のコメントの URL があれば T010 の brief に渡す。T010 の land には T004・T007・T009 の Verify も走る（T010 の手順書の直しは、それらの Verify が見る字面〔`Integrity`・`Notepad++ 8.9.9.1`・`Process Explorer` など〕を消さない）。

## 版上げ

- 版上げはしない。CLAUDE.md の「版上げは機能の milestone の最後の task」は libsekka と fcitx5-sekka の版（`tools/bump_version.py`）の話で、この milestone は libsekka/・fcitx5-sekka/ を1行も変えない（INTENT Current state の「libsekka に足す関数は要らない見込み」、N5、project Verify の `git diff --quiet 1b25f33 -- libsekka fcitx5-sekka e2e` が縛る）。windows-sekka は 0.1.0 のまま未公開で、版の運用は公開ミラーを立ち上げる M028 で決める（ROADMAP M028）。windows-sekka の libsekka への git 依存のタグ `v0.13.0` も据え置く（`[patch]` で手元の libsekka を使う、M024 の Q3 と同じ）。

## DOCS-AUDIT の吸収

- User rulings の #1（`PUBLISHING.md:115` の版上げの注、fix-doc）は T004 が吸収する。T004 の Verify が主張の確かめ（`python3 tools/bump_version.py libsekka` の直前の注の行が `windows-sekka/Cargo.lock` を書き、`tools/bump_version.py` の docstring がその書き換えをすること）を走らせる。
- #2〜#6 は accept-drift で計画しない。
- orchestrator は `.project/research/DOCS-AUDIT.md` の User rulings の #1 の Planned を `T004` にする（planner は DOCS-AUDIT.md を書かない）。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（windows-sekka の Linux の単体テストとプロセス内のサーバの統合テスト〔E1〜E3・E6・E10・E14 のプロセス内の版〕、x86_64 と i686 の Windows のターゲットの clippy、libsekka・fcitx5-sekka・E2E は不変の確かめ）。
- Windows の CI（`windows-latest`）でだけ確かめられるもの: SC6 の Windows の分（i686 の `sekka_tip.dll` のビルドと C ランタイムの import の検査 E13、x86 の artifact、実のパイプの単語登録と共有の打鍵列、AppContainer のプローブとの登録と学習の共有 E6、wave 4 の IMM32 互換の文脈の打鍵列〔案B〕の実のパイプの版とメッセージ専用窓の返す順序のテスト、x86 の診断アプリ `sekka-imm-probe.exe` のビルドと import の検査と artifact）。証拠は下の使い捨てのブランチの draft PR の CI の run と、ship の milestone の PR の CI の run のログ。wave review はその run が結論を出してから、その conclusion とジョブの id を引いて判定する（LESSONS 024）。
- 作者の仮想環境でだけ確かめられるもの: SC1〜SC5（4つの surface）と E9・E1 の手確認の分。証拠は手順書の M025 の確認の表・M025 の IMM32 の確認の表と記録欄（T010 が書き写す）と PR のコメント。CUAS（IMM32 互換の層）のキーの経路はハードウェアの入力が `ImmProcessKey` を通る必要があり、CI では確かめられない。T008 の案B の直しが効いたか（改行・タブが語の後に1つ、返したキーが確定の結果の後に1組だけ）は作者の3回目の確認と診断アプリの記録が唯一の証拠（案A〔T005〕は2回目の確認で否）。手順書の期待値は T002 のサーバの統合テストで確かめた打鍵列から書く（LESSONS 023）。final review の前に作者の記録を揃える（LESSONS 023・024）。
- ストアアプリが見つからないとき（付箋・フィードバック Hub・Microsoft Store のどれも AppContainer でないか LPAC、SYNTHESIS Still unknown）は、作者の記録で分かった時点で NEEDS-USER として止める（SC2〜SC5 の書き直しは define の仕事）。

## 利用者の判断が要る点

- Windows の CI をいつ・どこで回すか（LESSONS 023）。ルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らず、GSD Path のガードは出荷前の `gsd-path/M025` の push を止める。
  1. （推奨）M023・M024 と同じく、各 wave が land したら同じコミットを使い捨てのブランチ `wip/m025-ci` に push し、`YuSabo90002/sekka-workspace` の `master` への draft PR で Windows の CI を回す（M024 の裁定「承認（Windows CI は wave ごとに wip/m024-ci で回す）」と同じ形で、2つの milestone で実際に通った手順。この PR は CI のためだけで、ship では使わず後で閉じる）。
  2. ship で milestone の PR を作るまで回さない — wave 1 の i686 のビルドとプロトコル版 3 のパイプのテストの崩れが final review で初めて見つかり、patch の wave で直すことになる。
- 作者の手確認の1回目（wave 2 の land の後）は済んでいる（PR #28 のコメント、2026-12-10）。18行が 合、M025-SC3-1 と M025-SC4-2 が 否で、INTENT の C2〜C5 と SYNTHESIS の User rulings で裁定した。
- 作者の2回目の確認（wave 3 の land の後、案A、CI の run 48564363146、2026-12-11）は済んでいる。M025-IMM-1・M025-SC3-1 が否（Notepad++ で改行が確定した語の前に入る）で、ほかの行は報告が無い。診断アプリの記録とともに `.project/plan/enter-imm32-investigation.md` の追記 2026-12-11 にあり、SYNTHESIS の User rulings で案B に裁定した。
- 作者の3回目の確認（wave 4 の land の後）: wave 4 の Windows の CI の run の artifact（`windows-sekka-x64`・`windows-sekka-x86`、x86 には `sekka-imm-probe.exe` が入る）を仮想環境に入れ直し、手順書の再確認の行（「M025 の IMM32 の確認の表」の全行と、M025-SC3-1・M025-SC3-3・M025-SC4-2・M025-SC5-1）を打って、記録を PR のコメントに貼ってほしい。T010 は1回目・2回目・3回目の記録を手順書に書き写す（作者のアカウントでの PR のコメントは task にしない）。
- 案B（T008）でも Notepad++ の改行・タブが語の前に入る、返したキーが二重になる・届かないと3回目の確認で分かったときは、T010 は否をそのまま書き写して止まる。そのときは診断アプリの記録をもとに、経由の回数・時点の見直しか、調べの案D（CUAS のアプリでは Enter を確定だけにし、手順書に既知の制限として書く。SC3 の判断が要る）を作者と相談する。
