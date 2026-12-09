# Plan — sekka-fcitx5 M025（windows-sekka M003: word-registration-everywhere）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet 1b25f3307bc63c315d7e5a6c95a96df44382f93e -- libsekka fcitx5-sekka e2e`
<!-- M024 の project Verify（archive/024-candidate-window/plan/PLAN.md）の形をそのまま使い、(1) 開発環境の Rust に i686-pc-windows-msvc の標準ライブラリがあること（T001 が rust-toolchain.toml と flake.nix の sha256 を合わせた結果）、(2) x86 の TIP の i686 の clippy（--lib だけ。dev-dependency の libsekka・サーバは i686 でビルドしない、INTENT 問い 4 (a)）を足し、最後の確かめを「libsekka/・fcitx5-sekka/・e2e/ を milestone の base 1b25f33 から変えていない」（N5・CHARTER veto 1・2、Linux の挙動と E2E を壊さない）に替えた。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。Windows でのビルド・テスト（i686 のビルドと C ランタイムの import の検査、実のパイプと AppContainer の統合テスト）はこの環境では走らず、Windows の CI の run が証拠（下の「証拠の出どころ」）。 -->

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

## Wave 3 — 作者の手確認の記録を手順書に書き写す

Goal: LESSONS 024（作者の記録が会話だけにあると final review が unverifiable にする）に従い、作者が仮想環境で wave 2 の CI の artifact を入れて手順書の M025 の確認の表を打ち、PR のコメントに貼った記録（日付・Windows のビルド番号・CI の run・各行の合否・選んだストアアプリの名前と Integrity 列・Notepad++ が 32 ビットであること）を、T005 が手順書の「M025 の記録」欄と M025 の表の「合否」列に書き写す。作者の記録（PR のコメント）が無いうちは T005 を dispatch しない（Dependency notes）。手順書（文書）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が全行の 合 と記録の事実を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- 4つの surface はどれも作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない（INTENT Users・Constraints）。証拠は作者が手順書 windows-sekka/docs/manual-check.md の M025 の確認の表と記録欄に残す結果（日付・Windows のビルド番号・各行の合否）で、PR のコメントにも貼る（INTENT の SC1〜SC5 の文、LESSONS 024）。final reviewer は walkthrough を自分では行えず、その記録（T005 が手順書に書き写したもの）と Windows の CI の run のログで判定する。各 criterion は1つの surface の block にだけ書く決まりなので、SC1 はメモ帳、SC2（メモ帳から他のアプリへの共有）は Edge、SC3（32 ビットのアプリの打鍵表とサーバの起こし）は Notepad++、SC4（サインインし直した直後の最初のストアアプリ）と SC5（選んだストアアプリの記録）はストアアプリの block に置いた。どの walkthrough も、手順書の表を上から順に、ほかのアプリの行も含めて歩く。手順書の期待は「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。 -->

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

### Notepad++ の 32 ビット版 — T004

Criteria: SC3
Entry: 仮想環境に入れた Notepad++ 8.9.9.1 の 32-bit x86 版（タスクマネージャで 32 ビットと出るもの）で新しいタブを開き、Win+Space で Sekka を選ぶ（x86 の TIP は `C:\Program Files (x86)\Sekka\sekka_tip.dll` を `%SystemRoot%\SysWOW64\regsvr32.exe` で登録したもの）
States: 空: プリエディットもポップアップも無い。読み込み中: サーバが居ないときの最初の打鍵は素通しされ、x86 の TIP が `%ProgramW6432%\Sekka\sekka-server.exe`（64 ビットのサーバ）を起こし、続く打鍵から変換できる（E9）。誤り: サーバに届かないときは英字がそのまま入り、M023 の知らせが1回出る。成功: M023 の成功基準 3 の打鍵表（`kanji`・`Kanji`・`kanJi`・`KAnji` + Ctrl-J、Enter で確定と改行。期待はその時の第1候補）がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（プリエディットがある状態の Tab、プリエディットが無い状態の Ctrl-S・Alt-F）が Notepad++ に届く
Walkthrough:
1. 行 `M025-SC3-1`: Notepad++ の 32 ビット版で M023 の打鍵表を打ち、メモ帳と同じ結果を見る。行 `M025-SC3-2`: 選んだストアアプリでも同じ打鍵表を打つ。
2. 行 `M025-SC3-3`: Notepad++ でプリエディットがある状態の Tab（確定してから Tab が入る）と、プリエディットが無い状態の Ctrl-S（保存のダイアログ）・Alt-F（ファイルのメニュー）が届くことを見る。
3. 行 `M025-E9`: タスクマネージャで `sekka-server.exe` を終了させ（HKCU の Run があってもサインインし直さない）、Notepad++ の 32 ビット版で最初に打つ。最初の打鍵が素通しされて知らせが出た後、`sekka-server.exe` が起き（タスクマネージャで 64 ビットのプロセス）、続く打鍵で変換できることを見る。
4. 各行の合否を記録欄に書き、PR のコメントに貼る。

### AppContainer のストアアプリ — T004

Criteria: SC4, SC5
Entry: milestone の最初に手順書の手順で選んだストアアプリ（付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄の順に試し、Process Explorer の Integrity 列が `AppContainer` で LPAC でなく、文字を自由に打てる最初のもの）の文字の欄
States: 空: プリエディットもポップアップも無い。読み込み中: AppContainer の TIP はサーバを起こさない（M023 のまま）ので、サーバが居なければ打鍵は素通しされ知らせが1回出る。HKCU の Run に登録した環境では、サインインの後にサーバが起きているので最初の打鍵から変換できる。誤り: サーバが居ない・版が違うときは英字がそのまま入り、知らせが1回出る。成功: 打鍵表・単語登録・学習がメモ帳と同じに動き、サーバを止めて起こし直した後とサインインし直した後も、登録した語と学習した候補の順が残る
Walkthrough:
1. 行 `M025-SC5-1`: 手順書の選び方でストアアプリを選び、名前・Process Explorer の Integrity 列（`AppContainer`、LPAC でない）を記録欄に書く。行 `M025-SC5-2`: Notepad++ 8.9.9.1 の 32-bit x86 版がタスクマネージャで 32 ビットと出ることを記録欄に書く。
2. 行 `M025-SC4-1`: 語を登録し候補を学習させ、確定から1秒以上待ってから、タスクマネージャで `sekka-server.exe` を終了させ、メモ帳から打ち始めてサーバを起こし直し、登録した語と学習した順が残っていることを見る。
3. 行 `M025-SC4-2`・`M025-SC4-3`: サインアウトしてサインインし直し、最初にストアアプリで打って変換できること（HKCU の Run で起きたサーバ）と、登録した語と学習した順が残っていることを見る。
4. 各行の合否と選んだアプリの記録を記録欄に書き、PR のコメントに貼る。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC1 | T003 | AC1 |
| SC1 | T004 | AC1 |
| SC1 | T005 | AC1 |
| SC2 | T002 | AC2 |
| SC2 | T004 | AC2 |
| SC2 | T005 | AC1 |
| SC3 | T001 | AC2 |
| SC3 | T004 | AC3 |
| SC3 | T005 | AC1 |
| SC4 | T002 | AC3 |
| SC4 | T004 | AC4 |
| SC4 | T005 | AC1 |
| SC5 | T004 | AC5 |
| SC5 | T005 | AC2 |
| SC6 | T001 | AC1 |
| SC6 | T002 | AC1 |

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
- T005 → T004（files の重なりと前提の効果）: T005 は T004 が足した `windows-sekka/docs/manual-check.md` の「M025 の確認の表」の合否の列と「M025 の記録」欄を埋める。加えて、作者が wave 2 の land の後の Windows の CI の run の artifact を仮想環境に入れて表を打ち、記録を PR のコメントに貼ったこと（前提の効果）が要る。orchestrator はその PR のコメントの URL と本文を T005 の brief に渡し、無いうちは T005 を dispatch せず作者に頼む。
- T001 と T002 は files を共有せず、データも受け渡さない（T001 は TIP の起こし方とビルドの土台、T002 はプロトコルとサーバ）。T002 の workspace の clippy は T001 の land の前後どちらでも通る。
- files を後の task と共有する task（T004 → T005）の Verify は、自分が足した行・節・語の有無と、M023・M024 の部分が base 1b25f33 のままであることだけを見て、T005 が合否の列と記録欄を埋めても落ちないようにした（LESSONS 022）。ファイル全体の `cmp` や「base からの変更を自分の files に限る」確かめは置かない。

## 版上げ

- 版上げはしない。CLAUDE.md の「版上げは機能の milestone の最後の task」は libsekka と fcitx5-sekka の版（`tools/bump_version.py`）の話で、この milestone は libsekka/・fcitx5-sekka/ を1行も変えない（INTENT Current state の「libsekka に足す関数は要らない見込み」、N5、project Verify の `git diff --quiet 1b25f33 -- libsekka fcitx5-sekka e2e` が縛る）。windows-sekka は 0.1.0 のまま未公開で、版の運用は公開ミラーを立ち上げる M028 で決める（ROADMAP M028）。windows-sekka の libsekka への git 依存のタグ `v0.13.0` も据え置く（`[patch]` で手元の libsekka を使う、M024 の Q3 と同じ）。

## DOCS-AUDIT の吸収

- User rulings の #1（`PUBLISHING.md:115` の版上げの注、fix-doc）は T004 が吸収する。T004 の Verify が主張の確かめ（`python3 tools/bump_version.py libsekka` の直前の注の行が `windows-sekka/Cargo.lock` を書き、`tools/bump_version.py` の docstring がその書き換えをすること）を走らせる。
- #2〜#6 は accept-drift で計画しない。
- orchestrator は `.project/research/DOCS-AUDIT.md` の User rulings の #1 の Planned を `T004` にする（planner は DOCS-AUDIT.md を書かない）。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（windows-sekka の Linux の単体テストとプロセス内のサーバの統合テスト〔E1〜E3・E6・E10・E14 のプロセス内の版〕、x86_64 と i686 の Windows のターゲットの clippy、libsekka・fcitx5-sekka・E2E は不変の確かめ）。
- Windows の CI（`windows-latest`）でだけ確かめられるもの: SC6 の Windows の分（i686 の `sekka_tip.dll` のビルドと C ランタイムの import の検査 E13、x86 の artifact、実のパイプの単語登録と共有の打鍵列、AppContainer のプローブとの登録と学習の共有 E6）。証拠は下の使い捨てのブランチの draft PR の CI の run と、ship の milestone の PR の CI の run のログ。wave review はその run が結論を出してから、その conclusion とジョブの id を引いて判定する（LESSONS 024）。
- 作者の仮想環境でだけ確かめられるもの: SC1〜SC5（4つの surface）と E9・E1 の手確認の分。証拠は手順書の M025 の確認の表と記録欄（T005 が書き写す）と PR のコメント。手順書の期待値は T002 のサーバの統合テストで確かめた打鍵列から書く（LESSONS 023）。final review の前に作者の記録を揃える（LESSONS 023・024）。
- ストアアプリが見つからないとき（付箋・フィードバック Hub・Microsoft Store のどれも AppContainer でないか LPAC、SYNTHESIS Still unknown）は、作者の記録で分かった時点で NEEDS-USER として止める（SC2〜SC5 の書き直しは define の仕事）。

## 利用者の判断が要る点

- Windows の CI をいつ・どこで回すか（LESSONS 023）。ルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らず、GSD Path のガードは出荷前の `gsd-path/M025` の push を止める。
  1. （推奨）M023・M024 と同じく、各 wave が land したら同じコミットを使い捨てのブランチ `wip/m025-ci` に push し、`YuSabo90002/sekka-workspace` の `master` への draft PR で Windows の CI を回す（M024 の裁定「承認（Windows CI は wave ごとに wip/m024-ci で回す）」と同じ形で、2つの milestone で実際に通った手順。この PR は CI のためだけで、ship では使わず後で閉じる）。
  2. ship で milestone の PR を作るまで回さない — wave 1 の i686 のビルドとプロトコル版 3 のパイプのテストの崩れが final review で初めて見つかり、patch の wave で直すことになる。
- 作者の手確認（wave 2 の land の後）: wave 2 の Windows の CI の run の artifact（`windows-sekka-x64`・`windows-sekka-x86`）を仮想環境に入れ、手順書の M025 の確認の表を打って、記録を PR のコメントに貼ってほしい。T005 はその記録を手順書に書き写す（作者のアカウントでの PR のコメントは task にしない）。
