# Plan — sekka-fcitx5 M027（windows-sekka M005: installer-and-dictionary）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && bash -n windows-sekka/installer/master-dict.sh && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7 -- fcitx5-sekka e2e libsekka/src/capi.rs`
<!-- M026 の project Verify（archive/026-settings-and-sands/plan/PLAN.md）の形をそのまま使い、(1) tools/tests の後に、辞書を作るスクリプト windows-sekka/installer/master-dict.sh の構文の確かめ（bash -n）を足し、(2) 最後の確かめを「fcitx5-sekka/・e2e/・libsekka の C ABI（capi.rs）を milestone の base ed6ed2c から変えていない」（N7・CHARTER veto 1・2、Linux の挙動と E2E を壊さない）にした。libsekka は immutable_dict.rs の #[cfg(windows)] だけを変える（cargo test・GoogleTest・E2E が Linux の挙動を縛る）。setup.exe の記述（windows-sekka/installer/sekka.iss）の静的な検査とルート CI の定義の検査は tools/tests（test_windows_installer.py・test_windows_dictionary.py・test_public_workflows.py）が拾う。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。Windows でのビルド・テスト（libsekka の共有モードのテスト、Linux で作った辞書を開くテスト、実のパイプの停止、setup.exe の作成、性能の記録の行）はこの環境では走らず、Windows の CI の run が証拠（下の「証拠の出どころ」）。 -->

## Config

- max_review_cycles: 4
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（辞書の生成と受け渡し・インストーラの入れる道・性能の記録の行）と先行確認

Goal: SYNTHESIS「For the planner」の wave 1 の3つの前提を潰す。(1) T001 が、ルート CI の ubuntu のジョブ `master-dict` で固定の SKK-JISYO.L から `master-dict.db` を作って artifact `sekka-master-dict` で Windows のジョブに渡し、Windows の CI でその辞書を開いて変換するテスト（E12）、libsekka の `ImmutableFileDict::open` を Windows で `FILE_SHARE_READ` に絞るテスト（E13）、固定値の写しの一致の検査（E14）、`windows-sekka/LICENSE`・`DICTIONARY` を置く。(2) T002 が Inno Setup の記述 `windows-sekka/installer/sekka.iss` の入れる道（配置・regserver・HKLM の Run・スタートメニューの設定のショートカット・ライセンスの表示・利用者の権限での入力方式への追加とサーバの起動）と、それに要るサーバのコマンドライン `--add-profile`・`--remove-profile`（`InstallLayoutOrTip`）を作り、`windows-latest` で版を固定した Inno Setup で setup.exe を作って artifact `windows-sekka-setup` に上げる。(3) T003 が TSF のテスト用ホストにフル辞書の定常状態での性能の記録の行 `[PERF]`（E11）を足し、合否に入らない `windows-sekka-tsf` ジョブで出す。T004 が手順書に「M027 のインストーラの先行確認」（手で入れた版を外す → setup.exe で入れる → 入力方式の一覧・メモ帳の `Kanji` + Ctrl-J・Notepad++ の 32 ビット版・スタートメニュー・サインインし直し）を足し、作者がこの wave の Windows の CI の artifact で確かめた結果を T005 が書き写す。否なら T005 は否のまま書いて止まり（Verify が落ちる）、インストーラの決定（管理者のインストーラから利用者の権限で `InstallLayoutOrTip` を呼ぶ形、配置）を作り直す（NEEDS-USER）。層: T001 → T002 → T003・T004 → T010 → T005（作者の確認の後）・T011。T010 は build-repair（Windows の CI の run 48923743527 の2つの失敗。利用者の裁定「(1) build-repair で T010（Inno Setup の版の確かめ方と性能の計測の最初の打鍵）を wave 1 に足し、T005 を T010 の後にする」）: ルート CI の Inno Setup の版を ISCC.exe のファイルの版の情報（0.0.0.0）でなく実際に入った版で確かめて setup.exe を作れるようにし、性能の記録では、テスト用ホストが起こしたサーバがフル辞書で打鍵に答えられるようになるまで Activate の時計の前に待つ（憲章 IV「辞書サーバが動いている状態で」の前提。準備の時間は `[TSF-HOST]` の記録の行に別に出す）。T011 も build-repair（T010 の後の run 48927210386 と作者の仮想環境で、サーバの準備の後も `--perf` の最初の `Shift-K` が素通しされ、同じ仮想環境の spike では `ITfKeystrokeMgr` に直に渡す run が全部 fail、`SendInput` の run が全部 ok だった。利用者の裁定「(1) build-repair で T011（--perf の打鍵を SendInput に変える）を wave 1 に足す」）: `--perf` の打鍵を spike で通った `SendInput` の道で送る。測るもの・`[PERF]` の行の形・T010 のサーバの準備と時計は変えない。T011 に依る task は無く、wave review が land の後の run の `windows-sekka-tsf` ジョブのログで見る。CI の辞書の受け渡し・インストーラの登録の道・libsekka の辞書の開き方（複数のプロセスからの読み取り＝並行性）に触れ、wave 1 なので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 2 — 停止・削除・入れ直しと、入れた版での通しの手確認の表

Goal: SYNTHESIS「サーバの停止」「更新の置き換え」と、7つの surface の能力をそろえる。T006 がプロトコルを版 5 にして停止の要求（`Request::Stop`・`Response::Stopping`）を足し、サーバが処理中の打鍵を終えて利用者辞書を書き出してから終わることと `sekka-server.exe --stop` を、サーバの統合テストで縛る（E6）。T007 がインストーラの削除と入れ直しの道（`--stop` → 時間切れの後の強制終了〔E4〕→ 入力方式からの削除 → `DllUnregisterServer`、使用中の DLL だけ再起動時の置き換え、`%APPDATA%\Sekka` を残す）を作り、tools の検査で順を縛る。T008 が手順書を setup.exe で入れる形に書き直し（手で入れた版を外す手順、HKCU の Run の暫定手順を外す）、「M027 の確認の表」（7つの surface の walkthrough）と記録欄・性能の記録の欄を足し、DOCS-AUDIT #2・#3（憲章 6.2.3）・#4（M023 の注記）と設定の文書の古い記述を直す。層: T006 → T007 → T008。サーバの owner スレッドの終わり方と利用者辞書の書き出し（並行性・データの保存）、プロトコルの版上げに触れるので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 3 — 作者の M027 の通しの手確認と性能の記録を手順書に書き写す

Goal: LESSONS 024（作者の記録が会話だけにあると final review が unverifiable にする）と INTENT Constraints（結果は作者の報告をもとに手順書の記録欄〔md〕に書く）に従い、作者が wave 2 の land の後の Windows の CI の artifact（`windows-sekka-setup`）で「M027 の確認の表」を打った結果と、同じ run（または同じコミットの再実行の run）の `windows-sekka-tsf` ジョブのログの `[PERF]` の3行を、T009 が手順書の合否・備考の列と「M027 の記録」「M027 の性能の記録」欄に書き写す。否の行、または性能の上限を超えた値があれば、そのまま書いて止まり（Verify が落ちる）、build-repair か作者への問い（E10、憲章 IV の見直し）に回す。手順書（文書）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が全行の合否と記録の値と性能の上限を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- 7つの surface はどれも作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない（INTENT Users・Constraints）。証拠は作者が手順書 windows-sekka/docs/manual-check.md の「M027 のインストーラの先行確認」（T005 が書き写す）と「M027 の確認の表」（T009 が書き写す）に残す結果（日付・Windows のビルド番号・CI の run の URL・各行の合否）。final reviewer は walkthrough を自分では行えず、その記録と Windows の CI の run のログで判定する。
     各 surface は、その surface で手で確かめる成功基準を1つ持つ（INTENT C3 で SC4 から Edge を SC9 に、SC5 からストアアプリを SC10 に分けた）。SC4 は「メモ帳での全項目」と「スタートメニューの設定のショートカット」の両方を書くが、check_handoffs は1つの成功基準を1つの surface の block にしか書かせないので、SC4 はそれを文に名指すスタートメニューの設定のショートカットの block に置き、メモ帳の全項目の行もその block の walkthrough に入れた。Win11 仮想環境のメモ帳の block は、メモ帳を開いたままの入れ直し（SC3）を持つ。
     setup.exe のインストーラは、能力（T002）と同じ wave 1 の先行確認の task T004 が届ける（作者の通しの確認では T008 の表でも同じ行を確かめ直す）。ほかの6つは、能力（T006・T007）と同じ wave 2 の手順書の task T008 が届ける。手順書の期待は「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。フォーカスが移る手順（スタートメニュー・設定のダイアログ・インストーラの画面）を含む行は TIP の OnSetFocus と OS の先取りを前提に期待を書く（LESSONS 026）。PowerShell の書き方で書く（LESSONS 025）。 -->

### setup.exe のインストーラ — T004

Criteria: SC1
Entry: 仮想環境で、手順書の「M027 のインストーラの先行確認」の準備（M023〜M026 で手で入れた版を外す: x64 と x86 の `regsvr32 /u`、HKCU の Run の値の `Remove-ItemProperty`、`C:\Program Files\Sekka`・`C:\Program Files (x86)\Sekka` のファイルの削除）をした後、同じ wave の Windows の CI の run の artifact `windows-sekka-setup` の `sekka-0.1.0-setup.exe` を `Unblock-File` してダブルクリックする
States: 空: 入れる前は入力方式の一覧に Sekka が無く、`C:\Program Files\Sekka` が無い。読み込み中: インストーラの画面が進み、ファイルの写しと登録の間は進み具合が出る（UAC が有効な環境では最初に管理者の確認が出る。作者の環境では出ない）。誤り: 未署名なので SmartScreen の警告が出うる（「詳細情報」→「実行」で進む、記録に書く）。手で入れた版が残っていると入力方式の一覧に Sekka が2つ出うる（準備で外す、E1）。成功: ライセンス（GPL-3.0-or-later）の画面が出て同意の後に入り、`C:\Program Files\Sekka` に `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`、`C:\Program Files (x86)\Sekka` に `sekka_tip.dll` が置かれ、終わりの画面の案内どおりにした後で入力方式の一覧に Sekka が1つ出て、メモ帳で `Kanji` + Ctrl-J がその時の第1候補（漢字）になる。サインインし直してもサーバ（`sekka-server.exe`）が動いている
Walkthrough:
1. 行 `M027-W1-1`: 手順書の準備のとおりに手で入れた版を外し、入力方式の一覧から Sekka が消え、HKCU の Run の値が無いことを見る。
2. 行 `M027-W1-2`・`M027-W1-3`: setup.exe を実行し、ライセンスの画面（GPL-3.0-or-later）が出て、入れ終わること、`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` に上のファイルがあることを見る。
3. 行 `M027-W1-4`・`M027-W1-5`: 入れた直後にタスク マネージャーの詳細に `sekka-server.exe` があること、終わりの画面の案内どおりにした後で設定のキーボードと `Win+Space` の一覧に Sekka が1つ出ることを見る。
4. 行 `M027-W1-6`・`M027-W1-7`: メモ帳で `Kanji` + Ctrl-J がその時の第1候補になり Enter で確定すること、Notepad++ の 32 ビット版で同じになることを見る（辞書を手で置く手順もサーバを手で起こす手順も無い）。
5. 行 `M027-W1-8`・`M027-W1-9`: スタートメニューの「Sekka の設定」から設定のダイアログが開くこと、サインインし直した後に `sekka-server.exe` が動いていて、メモ帳の最初の打鍵から変換できることを見る。各行の合否を「M027 の先行確認の記録」（日付・Windows のビルド番号・CI の run の URL・UAC の状態・SmartScreen と Defender の反応）に書く。

### Windows のインストールされているアプリの一覧 — T008

Criteria: SC2
Entry: 設定 → アプリ → インストールされているアプリ で「Sekka」を探し、「…」→「アンインストール」を選ぶ（サーバが動いていて、メモ帳を開いている状態）
States: 空: 入れていないときは一覧に Sekka が無い。読み込み中: アンインストーラの画面が進む。誤り: 使用中の DLL（メモ帳などが読み込んだ `sekka_tip.dll`）は消せず、再起動を求める案内が出る（再起動の後に消える）。版の違うサーバ（プロトコル版 4 の前の版）や応じないサーバは時間切れの後に強制終了される（E4）。成功: `sekka-server.exe` が止まり、入力方式の一覧から Sekka が消え、`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka`（`user-dict.db`・`config.json`）は残る
Walkthrough:
1. 行 `M027-SC2-1`: サーバが動いていること（タスク マネージャー）とメモ帳を開いていることを確かめてから、インストールされているアプリの一覧で Sekka をアンインストールし、`sekka-server.exe` がタスク マネージャーから消えることを見る。
2. 行 `M027-SC2-2`: 設定のキーボードと `Win+Space` の一覧から Sekka が消えることを見る。
3. 行 `M027-SC2-3`: 再起動を案内されたら再起動し、`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` に Sekka のファイルが無いこと、`%APPDATA%\Sekka` の `user-dict.db`（と `config.json`）が残っていることを PowerShell の `Get-ChildItem` で見る。各行の合否を「M027 の記録」に書く。

### スタートメニューの設定のショートカット — T008

Criteria: SC4
Entry: setup.exe で入れた環境で、スタートメニュー → すべてのアプリ → 「Sekka の設定」
States: 空: `%APPDATA%\Sekka\config.json` が無いとき、ダイアログは既定値（変換キー Ctrl+j など、fcitx5-sekka と同じ）を出す。読み込み中: 保存の後、サーバへの読み直しの間はダイアログが待つ。誤り: 不正な値は保存せず不正な項目を出す（M026 のまま）。ショートカットは管理者の権限を求めない（UAC の確認が出ない、N8）。成功: ダイアログが利用者の権限で開き、変換キーを Ctrl-O に変えて保存すると、開いたままのメモ帳で次の打鍵から `Kanji` + Ctrl-O がその時の第1候補になる。手順書の全項目（M023〜M026 の表）がメモ帳で fcitx5-sekka の README と同じ結果になる
Walkthrough:
1. 行 `M027-SC4-1`: スタートメニューの「Sekka の設定」を開き、ダイアログが出ること（管理者の確認が出ないこと）、変換キーを Ctrl-O に変えて保存すると開いたままのメモ帳で `Kanji` + Ctrl-O がその時の第1候補になり、Ctrl-J に戻して保存できることを見る。
2. 行 `M027-SC4-2`〜: 「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M026 の確認の表」のメモ帳の行を、setup.exe で入れた環境で上から打ち、すべての行が各表の期待どおり（選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift を含む）になることを見る（表ごとに1行で合否を書き、否の行の id を備考に書く）。

### Win11 仮想環境のメモ帳 — T008

Criteria: SC3
Entry: setup.exe で入れた環境でメモ帳を開いたまま（サーバが動いたまま）、同じ `sekka-0.1.0-setup.exe` をもう一度実行する
States: 空: プリエディットもポップアップも無い。読み込み中: インストーラがサーバを止めてからファイルを置き換え、その間のメモ帳の打鍵は素通しされて「つながりません」の知らせが1回出うる（M023 のまま）。誤り: 使用中の `sekka_tip.dll` は再起動時の置き換えと案内され、再起動を求められる。成功: 入れ直しが失敗せずに終わり、再起動の後もメモ帳で変換でき、入れ直す前に Ctrl-R で登録した語が変換の候補に残っている
Walkthrough:
1. 行 `M027-SC3-1`: メモ帳で Ctrl-R で語を1つ登録し（手順書の単語登録の行のとおり）、その語に変換できることを見る。
2. 行 `M027-SC3-2`: メモ帳を開いたまま同じ setup.exe を実行し、失敗せずに終わり、再起動を案内されることを見る。
3. 行 `M027-SC3-3`: 再起動の後、メモ帳で `Kanji` + Ctrl-J がその時の第1候補になり、登録した語に変換できることを見る。各行の合否を「M027 の記録」に書く。

### Win11 仮想環境の Edge — T008

Criteria: SC9
Entry: setup.exe で入れた環境の Edge で、アドレスバーに `data:text/html,<textarea autofocus></textarea>` を開いたページのテキスト欄（ネットワーク不要）と、M023 の表のアドレスバーの行ではアドレスバー
States: 空: プリエディットもポップアップも無い。読み込み中: メモ帳と同じ。誤り: サーバに届かないときは英字がそのまま入り、知らせが1回出る（M023 のまま）。成功: 手順書の全項目（SC4 と同じ M023〜M026 の表の Edge の行: 変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）が fcitx5-sekka の README と同じ結果になる（TIP の読み書きはパイプだけ、N11）
Walkthrough:
1. 行 `M027-SC9-1`: Edge のテキスト欄で `Kanji` + Ctrl-J、`kanJi` + Ctrl-J がその時の第1候補になり Enter で確定することを見る（辞書は setup.exe が置いたもの。手で置いていない）。
2. 行 `M027-SC9-2`〜: 「確認の表」（M023）・「M024 の確認の表」・「M025 の確認の表」・「M026 の確認の表」の Edge の行を、setup.exe で入れた環境で上から打ち、すべての行が各表の期待どおりになることを見る（表ごとに1行で合否を書き、否の行の id を備考に書く）。各行の合否を「M027 の記録」に書く。

### Notepad++ の 32 ビット版 — T008

Criteria: SC5
Entry: setup.exe で入れた環境で Notepad++ 8.9.9.1 の 32-bit x86 版（入力補完を切ったもの、LESSONS 025）を開き、`Win+Space` で Sekka を選ぶ
States: 空: プリエディットもポップアップも無い。読み込み中: メモ帳と同じ。誤り: x86 の TIP が読み込まれないときは Sekka が選べないか英字がそのまま入る（否として書く）。成功: setup.exe が `C:\Program Files (x86)\Sekka` に置いた x86 の TIP で、M025 の成功基準 2 の Notepad++ の行が M025 の表と同じ結果になり、M026 E7 の Space のタップ（SandS を ON にした CUAS の文脈）が空白1つになる
Walkthrough:
1. 行 `M027-SC5-1`: 「M025 の確認の表」と「M025 の IMM32 の確認の表」の Notepad++ の行を上から打ち、すべて表の期待どおりになることを見る（表ごとに1行で合否、否の行の id を備考に）。
2. 行 `M027-SC5-2`: 設定のダイアログで SandS を ON にして、Notepad++ で Space だけのタップが空白1つになること（M026 E7 の合否）を見て、SandS を OFF に戻す。各行の合否を「M027 の記録」に書く。

### AppContainer のストアアプリ — T008

Criteria: SC10
Entry: setup.exe で入れた環境で、M025 で選んだストアアプリ（付箋 `Microsoft.Notes.exe`、Process Explorer の `Integrity Level` が AppContainer）を開き、`Win+Space` で Sekka を選ぶ
States: 空: プリエディットもポップアップも無い。読み込み中: ストアアプリの TIP はサーバを起こさない（HKLM の Run でサインインのときに起きているサーバにつながる）。誤り: サーバが居ないときは英字がそのまま入り、知らせが1回出る。成功: M025 の成功基準 3 のストアアプリの行が M025 の表と同じ結果になる（TIP の読み書きはパイプだけで、設定と辞書を読むのはサーバだけ、N9・N12）
Walkthrough:
1. 行 `M027-SC10-1`: サインインし直した直後に、ストアアプリで `Kanji` + Ctrl-J がその時の第1候補になることを見る（サーバは HKLM の Run で起きている）。
2. 行 `M027-SC10-2`: 「M025 の確認の表」のストアアプリの行を上から打ち、すべて表の期待どおりになることを見る（否の行の id を備考に）。各行の合否を「M027 の記録」に書く。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC4 |
| SC1 | T002 | AC1 |
| SC1 | T002 | AC4 |
| SC1 | T004 | AC1 |
| SC1 | T005 | AC1 |
| SC1 | T008 | AC1 |
| SC1 | T009 | AC1 |
| SC2 | T007 | AC1 |
| SC2 | T008 | AC2 |
| SC2 | T009 | AC1 |
| SC3 | T006 | AC1 |
| SC3 | T007 | AC2 |
| SC3 | T008 | AC3 |
| SC3 | T009 | AC1 |
| SC4 | T002 | AC2 |
| SC4 | T008 | AC4 |
| SC4 | T009 | AC1 |
| SC5 | T008 | AC5 |
| SC5 | T009 | AC1 |
| SC6 | T003 | AC1 |
| SC6 | T003 | AC2 |
| SC6 | T009 | AC2 |
| SC6 | T010 | AC2 |
| SC6 | T011 | AC1 |
| SC7 | T001 | AC1 |
| SC7 | T001 | AC2 |
| SC7 | T001 | AC3 |
| SC7 | T006 | AC2 |
| SC8 | T001 | AC5 |
| SC8 | T002 | AC3 |
| SC8 | T010 | AC1 |
| SC9 | T008 | AC6 |
| SC9 | T009 | AC1 |
| SC10 | T008 | AC7 |
| SC10 | T009 | AC1 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E4 | T007 | tools/tests/test_windows_installer.py::test_e4_ |
| E6 | T006 | windows-sekka/server/tests/stop.rs::e6_ |
| E11 | T003 | windows-sekka/tsf-testhost/src/perf.rs::e11_ |
| E13 | T001 | libsekka/src/dictionary/immutable_dict.rs::e13_ |
| E14 | T001 | tools/tests/test_windows_dictionary.py::test_e14_ |

<!-- E4 は INTENT の Detail のとおり2つで縛る: setup の記述の順（`--stop` → 強制終了、削除と入れ直しの両方）を tools の検査（T007 の test_e4_）で、`--stop` の振る舞い（版の違うサーバに通じないときの終了コード、時間切れ）をサーバのテスト（T006 の cli と stop.rs）で。E13 の libsekka のテストは `#[cfg(windows)]` なので、手元（Linux）では x86_64-pc-windows-msvc の clippy（--tests）でコンパイルを確かめ、走るのは Windows の CI の `libsekka-windows` ジョブ（その run のログが証拠）。E6 はプロセス内の版（Linux でも走る）と、実の exe に `--stop` を送る Windows の版（CI）の2つ。E11 は記録の行の形と、23 回のうち先頭 3 回だけを捨てた中央値と最大値（N6）を純粋な関数の単体テスト（Linux でも走る）で縛る。記録の行が出なかった run は同じコミットで再実行し、行が出た run で判定し、3 回続けて出なければ止めて作者に聞く（T009 の Approach、wave review）。 -->

## Dependency notes

- T002 → T001（data と files の重なり）: T002 のインストーラが T001 の Interface contract の artifact `sekka-master-dict`（`master-dict.db`）・`windows-sekka/LICENSE`（ライセンスの画面と同梱）・`windows-sekka/DICTIONARY` を同梱し、windows-sekka ジョブで T001 が足した辞書のダウンロードの段の後に setup.exe を作る。両方が `.github/workflows/ci.yml` を書く。reviewer は `sekka.iss` の `[Files]`・`LicenseFile` と ci.yml の iscc の段がそのパスと artifact を指すことで見る。T002 の land には T001 の Verify も走る。
- T003 → T001（data）: tsf ジョブが T001 の Interface contract の `needs: master-dict` と artifact `sekka-master-dict` を取り、フル辞書でテスト用ホストを走らせる。
- T003 → T002（files の重なり）: 両方が `.github/workflows/ci.yml` を書く（T002 は windows-sekka ジョブ、T003 は windows-sekka-tsf ジョブ）。T003 は T002 のデータを使わない。T003 の land には T001・T002 の Verify も走る。
- T004 → T002（data と前提の効果）: 先行確認の手順が T002 の Interface contract の artifact `windows-sekka-setup`・`sekka-0.1.0-setup.exe`・配置（`C:\Program Files\Sekka`・`C:\Program Files (x86)\Sekka`）・スタートメニューの「Sekka の設定」・HKLM の Run を書く。reviewer は手順書の名前と `sekka.iss` が合うことで見る。
- T005 → T004（files の重なりと前提の効果）: T005 は T004 が形を決めた「M027 のインストーラの先行確認」の合否・備考の列と「M027 の先行確認の記録」欄を埋める。加えて、wave 1 の T001〜T004 と T010 の land の後の Windows の CI の run の artifact `windows-sekka-setup` を作者が仮想環境で入れて表を打ち、結果を報告したこと（前提の効果）が要る。orchestrator はその報告（日付・Windows のビルド番号・CI の run の URL・UAC の状態・SmartScreen と Defender の反応・各行の合否と備考・気づいたこと）を T005 の brief に渡し、無いうちは T005 を dispatch せず作者に頼む。否があれば T005 は否のまま書き写して止まり、orchestrator は NEEDS-USER として作者に返す（インストーラの決定の作り直し）。
- T010 → T002（files の重なりと data）: T010 は T002 が書いた ci.yml の `windows-sekka` ジョブの段 `Install Inno Setup` と `tools/tests/test_windows_installer.py` の `test_ci_installs_pinned_inno_setup` を直す。setup.exe（T002 の Interface contract）はこの段が通って初めて作られる。T010 の land には T001・T002 の Verify も走る（T002 の Verify は版の読み方を縛らない）。
- T010 → T003（files の重なりと data）: T010 は T003 が書いた `windows-sekka/tsf-testhost/src/host/mod.rs` の `first_key` と `windows-sekka/tsf-testhost/src/perf.rs` を直し、T003 の Interface contract の `[PERF]` の3行の形を変えずに出す。T010 の land には T003 の Verify も走る（`e11_` のテストと行の形はそのまま）。
- T005 → T010（前提の効果）: 作者の先行確認は artifact `windows-sekka-setup` の setup.exe を使い、それは T010 が Inno Setup の版の確かめを直した後の Windows の CI の run で初めてできる（run 48923743527 では作られなかった）。orchestrator は T010 の land の後の run の artifact で作者に頼み、その run の URL を T005 の brief に渡す。
- T011 → T010（files の重なりと前提の効果）: T011 は T010 が直した `windows-sekka/tsf-testhost/src/host/mod.rs` の `measure`・`first_key` と `windows-sekka/tsf-testhost/src/perf.rs` を直し、T010 のサーバの準備の待ち（`ServerReady`）と `ActivateClock::start` をそのまま使う。T011 の land には T003・T010 の Verify も走る（`e11_` のテスト・`[PERF]` の行の形・時計の順は変えない）。T011 に依る task は無い（T005 は land 済み）。
- T006 → T002（files の重なり、wave をまたぐ）: T006 は T002 が `Action` を足した `server/src/cli.rs`・`server/src/main.rs`・`server/src/lib.rs`・`protocol/src/lib.rs` に `Action::Stop` と版 5 を足す。T006 の land には T002 の Verify も走る。
- T007 → T006（data）: インストーラの削除と入れ直しが T006 の Interface contract の `sekka-server.exe --stop` と終了コード（0・3・4）と時間切れ 5 秒を使う。
- T007 → T002（files の重なり）: T007 は T002 が作った `windows-sekka/installer/sekka.iss` と `tools/tests/test_windows_installer.py` を広げる。T007 の land には T001・T002 の Verify も走る（T002 の Verify は入れる道の検査だけで、削除の道を足しても落ちない）。
- T008 → T007（前提の効果）: 手順書の削除・入れ直しの行の期待（`--stop` の後に強制終了、使用中の DLL だけ再起動時、`%APPDATA%\Sekka` を残す、入れ直しで登録した語が残る）は T006・T007 が land した振る舞いを書く。reviewer は手順書の行と `sekka.iss`・stop.rs が合うことで見る。
- T008 → T005（files の重なり）: T008 は `windows-sekka/docs/manual-check.md` を T004・T005 の後に書き直す。T004・T005 が書いた先行確認の節と記録は変えない。T008 の land には T004・T005 の Verify も走る（両者の Verify は M024〜M026 の節と自分の節だけを見るので、T008 が準備と M023 の節を直しても落ちない）。
- T008 → T003（data）: 「M027 の性能の記録」の欄の項目が T003 の Interface contract の `[PERF]` の3行の形を書く。
- T009 → T008（files の重なりと前提の効果）: T009 は T008 が形を決めた「M027 の確認の表」の合否・備考の列と「M027 の記録」「M027 の性能の記録」欄を埋める。加えて、wave 2 の land の後の Windows の CI の run の artifact を作者が仮想環境で入れて表を打ち、結果を報告したこと（前提の効果）が要る。orchestrator はその報告と、同じコミットの `windows-sekka-tsf` ジョブのログの `[PERF]` の3行を T009 の brief に渡し、無いうちは T009 を dispatch しない。T009 の land には T004・T005・T008 の Verify も走る。
- T009 → T003（data）: T009 は T003 の Interface contract の `[PERF]` の行の形で値を読み、上限（45000 KiB 以下・200ms 以下・100ms 未満）と比べる。
- files を後の task と共有する task（T004 → T005 → T008 → T009、T002 → T007、T002 → T006、T001 → T002 → T003、T002・T003 → T010 → T011）の Verify は、自分が足した・直した行・節・名前の有無と、前の milestone の部分が base ed6ed2c のままであることだけを見て、後の task が合否の列と記録欄を埋めても、型に項目を足しても、節を足しても落ちないようにした（LESSONS 022）。ファイル全体の `cmp` は後で誰も触らない新しいファイル（`windows-sekka/LICENSE`）だけに使い、HEAD との `git diff` は置かない（比べるのは固定の base ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7）。

## 決めたこと（planner）

- 辞書の固定値の写しは `windows-sekka/installer/master-dict.sh`（CI の ubuntu のジョブが呼ぶ、取得・SHA256 の確かめ・変換の手順を1か所に置くスクリプト。`.github/ci/e2e.sh` と同じ形）の `SKKJISYO_COMMIT`・`SKKJISYO_SHA256` に置く。正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` で、写し（このスクリプト・`windows-sekka/DICTIONARY`・手順書）の一致を `tools/tests/test_windows_dictionary.py` が縛る（E14）。windows-sekka の公開ミラー（M028）は fcitx5-sekka を持たないので、スクリプトは windows-sekka の中の写しを読む。
- 利用者の入力方式への追加と削除（`InstallLayoutOrTip`）は、サーバの exe のコマンドライン `--add-profile`・`--remove-profile` で行う。インストーラは `[Run]` の `runasoriginaluser` でそれを呼ぶ（管理者のインストーラのプロセスから呼ぶと管理者の利用者だけに足される、SYNTHESIS Pitfalls）。サーバの exe は x64 だけで利用者ごとに動くものなので、インストーラが利用者の権限で呼ぶ道具を1つにまとめる（TIP の DLL に rundll32 の入口を足すと、アプリに読み込まれる DLL の外から見える面が増える）。プロファイルの文字列は `sekka_protocol::INPUT_PROFILE` に1つだけ置き、TIP の GUID と同じことを TIP のテストで縛る。
- 停止の時間切れは 5 秒（E4 の「数秒、plan で決める」）。`sekka-server.exe --stop` は停止の要求を送ってからサーバのプロセスが終わるのを最大 5 秒待ち、インストーラは `--stop` の後に必ず `taskkill /F /IM sekka-server.exe` を呼ぶ（居なければ何もしない）。版の違うサーバ（M026 までの版 4）は `--stop` の Hello を拒むので `--stop` は 3 で終わり、すぐ強制終了に落ちる。
- setup.exe の名前は `sekka-<windows-sekka の版>-setup.exe`（いまは `sekka-0.1.0-setup.exe`、INTENT Q4）、artifact は `windows-sekka-setup`。版は CI が `windows-sekka/Cargo.toml` の `[workspace.package] version` を読んで iscc に `/DAppVersion=` で渡し、`sekka.iss` に版を直に書かない。
- インストールの先は `{commonpf64}\Sekka`（`C:\Program Files\Sekka`）に固定し、フォルダを選ぶ画面を出さない（x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe` を起こすので、別の場所に入れると 32 ビットのアプリでサーバが起きない）。x86 の TIP は `{commonpf32}\Sekka`。
- Inno Setup の `CloseApplications=no`: メモ帳などの TIP を読み込んだアプリを閉じさせず、使用中の DLL だけ `restartreplace` で再起動時に置き換える（SC3・E7、Q5 (a)）。辞書とサーバの exe はサーバを止めてから置き換える。
- 性能の記録の行の単位は KiB で、MB は Linux の `e2e/test_rss_budget.py` と同じく 1000 KiB と数える（45MB = 45000 KiB）。Activate と遅延は ms（小数3桁）。
- 版上げはしない（INTENT Q4 (a)、Scope: out）。libsekka は 0.14.0（未公開）のまま、windows-sekka は 0.1.0 のまま。`tools/bump_version.py` は使わない。

## DOCS-AUDIT の吸収

- User rulings の #2・#3（憲章の「後のmilestoneで設定exeとインストーラを加える」「設定は設定ファイルと設定のダイアログで行う（後のmilestone）」、fix-doc、PATCH 改訂 6.2.3）と #4（手順書の M023 の表・記録欄・前提の記録への「M023 の結果は PR #24 のコメントに記録した」の注記、fix-doc）は T008 が吸収する。T008 の Verify が主張の確かめ（古い字面が無く、憲章の版が 6.2.3、M023 の3つの節に注記があり、注記の行のほかは base のまま）を走らせる。憲章の改訂の承認は M024・M026 と同じく milestone の PR のコメントに残す（INTENT Constraints。task にしない）。
- #1 は accept-drift で計画しない。
- planner は出力のファイルが PLAN.md と tasks/ に限られるので DOCS-AUDIT.md を書き換えていない。orchestrator は plan の承認のときに User rulings の #2〜#4 の Planned を `T008` にする。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（libsekka の Linux のテストと x86_64-pc-windows-msvc の clippy〔E13 のテストのコンパイル〕、tools/tests の静的な検査〔E4・E14、setup の記述と CI の定義、N2・N4・N5・N8 の検査〕、windows-sekka の Linux の単体テストとプロセス内のサーバの統合テスト〔E6 のプロセス内の版〕、性能の行の形の単体テスト〔E11〕、x86_64 と i686 の Windows のターゲットの clippy、fcitx5-sekka と E2E は不変の確かめ）。
- Windows の CI（`windows-latest`）でだけ確かめられるもの: SC7 の Windows の分（`libsekka-windows` ジョブの E13 のテスト、`windows-sekka` ジョブの E12 のフル辞書のテストと実の exe への `--stop`）、SC8（`master-dict` ジョブ、setup.exe の作成〔Inno Setup の版をログに出す〕、既存のジョブが緑のまま）、SC6（`windows-sekka-tsf` ジョブのログの `[PERF]` の3行）。証拠は下の使い捨てのブランチの draft PR の CI の run と、ship の milestone の PR の CI の run のログ。wave review はその run が結論を出してから、その conclusion とジョブの id を引いて判定する（LESSONS 024）。
- 作者の仮想環境でだけ確かめられるもの: SC1〜SC5・SC9・SC10（7つの surface）。証拠は手順書の「M027 のインストーラの先行確認」（T005 が書き写す）・「M027 の確認の表」と記録欄（T009 が書き写す）。作者の記録は INTENT Constraints のとおり作者の報告をもとに md に書く。final review の前に記録を揃える（LESSONS 023・024）。UAC が有効な環境での管理者の確認と `runasoriginaluser` の違いは作者の環境では見えない（SYNTHESIS Still unknown、accept risk）。

## Windows の CI の回し方

- INTENT Constraints（LESSONS 023）のとおり、各 wave の task が land したら同じコミットを使い捨てのブランチ（`wip/m027-ci`）に push し、`YuSabo90002/sekka-workspace` の `master` への draft PR で Windows の CI を回す（M023〜M026 で通った手順。この PR は CI のためだけで、ship では使わず後で閉じる）。ルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らず、GSD Path のガードは出荷前の `gsd-path/M027` の push を止める。

## 利用者の判断が要る点

1. 作者の先行確認（wave 1 の T001〜T004 と T010 の land の後）: その Windows の CI の run の artifact `windows-sekka-setup` の `sekka-0.1.0-setup.exe` を仮想環境に入れ、手順書の「M027 のインストーラの先行確認」の行を打って結果（日付・Windows のビルド番号・CI の run の URL・UAC の状態・SmartScreen と Defender の反応・各行の合否と備考）を報告してほしい。T005 が手順書に書き写す。否があれば NEEDS-USER（インストーラの決定の作り直し）。
2. 作者の M027 の通しの手確認（wave 2 の land の後）: その run の artifact `windows-sekka-setup` で、手順書の「M027 の確認の表」を上から打って結果を報告してほしい（前の版は表の最初の行のとおりに外す）。T009 が手順書に書き写す。性能の記録は同じコミットの `windows-sekka-tsf` ジョブのログの `[PERF]` の行を使う（出ていなければ同じコミットで再実行、3 回続けて出なければ止めて作者に聞く、E11）。上限を超えたら止めて作者に聞く（E10、憲章 IV の見直しは作者の判断）。
