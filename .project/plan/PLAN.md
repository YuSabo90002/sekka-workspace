# Plan — sekka-fcitx5 M026（windows-sekka M004: settings-and-sands）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet 06c39c3e0ca17d9d744107247870c05b4a1c1427 -- fcitx5-sekka e2e`
<!-- M025 の project Verify（archive/025-word-registration-everywhere/plan/PLAN.md）の形をそのまま使い、(1) libsekka の cinstall の後に、入れたヘッダに対して libsekka/tests/c/header_check.c の構文の確かめ（ルート CI の fcitx5-sekka ジョブと同じ cc の引数）を足し（T001 が足す2つの関数の名前がヘッダに出ること）、(2) 最後の確かめを「fcitx5-sekka/・e2e/ を milestone の base 06c39c3 から変えていない」（N6・CHARTER veto 1・2、Linux の挙動と E2E を壊さない）に替えた。この milestone は libsekka/ に関数を足すので libsekka は比べない（libsekka の既存の挙動は cargo test・fcitx5-sekka の GoogleTest・E2E が縛る）。新しい crate（sekka-config・sekka-settings）は windows-sekka の workspace に入るので、既存の --workspace の fmt・clippy（ホストと x86_64-pc-windows-msvc）・test がそのまま拾う。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。Windows でのビルド・テスト（embed-resource の .rc の埋め込み、C ランタイムの import の検査、実のパイプの設定・読み直し・SandS・sticky の打鍵列、AppContainer）はこの環境では走らず、Windows の CI の run が証拠（下の「証拠の出どころ」）。 -->

## Config

- max_review_cycles: 4
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（SandS の Space のタップを文字の確定で出す・サーバが設定ファイルを読む・embed-resource のビルド）

Goal: SYNTHESIS「For the planner」の wave 1 の2つの前提を潰す。(1) Space の単独タップを、離しの時点の素通しの代わりに文字の確定で出す方式が、メモ帳と Edge で Linux と同じ結果になるか（program SYNTHESIS confidence medium）。T001 が libsekka の C ABI にキーの文字列の読み取り（E9）と、離しの時点の素通しを文字の確定に替える設定（E6、既定は off）を足して capi.rs の単体テストで縛り、T002 が設定ファイル `%APPDATA%\Sekka\config.json` を読む crate `sekka-config`（E13〜E15）と、サーバが起動で設定を読んで全 context に当て、その設定を必ず on にする経路を作り、サーバの統合テストで SandS・sticky・変換キーの打鍵列（E1・E2・E6・E8）を縛る。TIP は変えない（離しの処理は押しと同じ経路で、確定が composition の確定として書かれる）。T004 が手順書に「手で config.json に SandS を書いてメモ帳と Edge で Space をタップする」先行確認の表を足し、作者がこの wave の Windows の CI の artifact で確かめた結果を T005 が手順書に書き写す。最初の先行確認（CI run 48816601269 at 4bec83e）は否だった: TIP の `keys::collect` が離しの走査コードにキーが上がっているビットを立てて `ToUnicodeEx` に渡すので離しの文字が 0 になり、サーバが Space の離しを読めず（Test 段が素通し）、libsekka の SandS の押したままが解けない。利用者の判断（2026-12-12、"(1)"）で、T012 が TIP の集め方を直す（離しにも押しと同じ文字を載せる、走査コードの選び方を純粋な関数に出して単体テスト、TSF の集め方どおりの打鍵を SandS の実のサーバに流す回帰テスト。libsekka・fcitx5-sekka・サーバ・CUAS の返却は変えない）。作者は T012 の land の後の新しい CI の run の artifact で先行確認をやり直し、T005 がその結果を書き写す。否なら T005 は否をそのまま書いて止まり（Verify が落ちる）、キーの送り返しの決定を作り直す（NEEDS-USER）。(2) T003 が設定のダイアログの exe の土台（crate `sekka-settings`、`embed-resource` の `.rc` のダイアログリソースと `DialogBoxParamW`）を作り、Linux の `cargo test --workspace`・手元の x86_64-pc-windows-msvc の clippy と、Windows の CI のビルド・C ランタイムの import の検査・リソースの有無のテストの両方で通ることを確かめる。層: T001・T003 → T002 → T004・T012 → T005（作者のやり直しの確認の後）。サーバの owner スレッドの context の作り方とキーの経路（Test 段と本番段の答え）に触れ、wave 1 なので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 2 — walking skeleton から surface まで（読み直し・プロトコル版 4・TIP の知らせと横並び・設定のダイアログ・手順書・文書）

Goal: SYNTHESIS「Walking skeleton」の一本道 — ダイアログで変えて保存すると読み直しがパイプでサーバに届き、メモ帳で次の打鍵から新しい変換キーで変換できる — を通し、4つの surface 向けの能力をそろえる。T006 がプロトコルを版 4 にして（読み直しの要求、候補の配置、接続中の知らせ）、サーバの読み直し（全 context に当て直す〔E3〕、辞書のパスが変われば owner スレッドの外で開いて差し替え、開けなければ前の辞書のまま知らせる〔E4〕、不正な値の知らせを接続ごとに1回）と前の版の拒否（E16）をサーバの統合テストで縛る。T007 が TIP に接続中の知らせ（ポップアップに1回）と横並びの候補ウィンドウ（描画・寸法・x 座標のクリックの当たり判定、E11）を足し、SandS のタップの確定が CUAS の文脈でもキーの返却に乗らないこと（E7）を TIP のテストで縛る。T008 が設定のダイアログ（8項目、「キーを押して設定」の捕捉、OS が先に取るキーを受け付けない〔N7〕、不正な値を保存しない、一時ファイルと置き換えで保存して読み直しを送る）を作る。T009 が手順書に M026 の確認の表（3つの surface の walkthrough、E7 の記録だけの行、TIP とサーバの入れ替えの順〔E16〕）と記録欄を足し、T010 が設定ファイルの文書（`windows-sekka/docs/settings.md`）と DOCS-AUDIT #1〜#4 の直し（憲章 6.2.2・CLAUDE.md）を書く。層: T006 → T007・T008 → T009・T010。サーバの owner スレッドと辞書の開き直し（並行性）、プロトコルの版上げ、TIP のキーの経路に触れるので full。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
Review depth: full

## Wave 3 — 作者の M026 の手確認の記録を手順書に書き写す

Goal: LESSONS 024（作者の記録が会話だけにあると final review が unverifiable にする）と INTENT Constraints（結果は作者の報告をもとに手順書の記録欄〔md〕に書く）に従い、作者が wave 2 の land の後の Windows の CI の artifact で「M026 の確認の表」を打った結果を、T011 が手順書の合否・備考の列と「M026 の記録」欄に書き写す。否の行があれば否のまま書いて止まり（Verify が落ちる）、build-repair で直す。手順書（文書）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が全行の合否と記録の値を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- 3つの surface はどれも作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない（INTENT Users・Constraints）。証拠は作者が手順書 windows-sekka/docs/manual-check.md の「M026 の確認の表」と「M026 の記録」欄に残す結果（日付・Windows のビルド番号・各行の合否）で、INTENT Constraints のとおり作者の報告をもとに md に書き写す（T011）。final reviewer は walkthrough を自分では行えず、その記録と Windows の CI の run のログで判定する。各 criterion は1つの surface の block にだけ書く決まりなので、SC1（ダイアログで変換キー・辞書のパスを変える）と SC5（既定値・保存・不正な値）は設定のダイアログ、SC2（SandS）と SC4（選択キー・横並び・ヒントのキー）はメモ帳、SC3（sticky shift）は Edge の block に置いた。どの walkthrough も手順書の表を上から順に、メモ帳と Edge の両方の行を含めて歩く。手順書の期待は「その時の第1候補」の相対の書き方で書き、表の前に学習の注を置く（LESSONS 024）。3つとも、能力（T006〜T008）と同じ wave 2 の手順書の task T009 が届ける。 -->

### 設定のダイアログ — T009

Criteria: SC1, SC5
Entry: 仮想環境で手順書の準備（同じ CI の run の artifact `windows-sekka-x64` の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe` と `windows-sekka-x86` の `sekka_tip.dll` を、手順書の入れ替えの順で置き換え登録する。プロトコル版 4）をした後、エクスプローラで `C:\Program Files\Sekka\sekka-settings.exe` を直接起こす（スタートメニューの入口は M027）
States: 空: `%APPDATA%\Sekka\config.json` が無いとき、ダイアログは fcitx5-sekka と同じ既定値（変換キー Ctrl+j、SandS OFF、sticky のキー無し、ヒントのキー `;`、選択キー asdfjkl、縦、辞書のパス空〔既定の場所〕）を出す。読み込み中: 保存の後、サーバへの読み直しの間（辞書の開き直しを含む）はダイアログが待ち、ほかのアプリの打鍵は待たされない。誤り: 不正な値（変換キーが空など）では保存せず、どの項目が不正かを出す。OS が先に取るキー（Win キーとの組み合わせ・Alt+Tab など）は捕捉で受け付けず、その旨を出す（N7）。サーバが居ないときは保存だけして、次にサーバが起きたときに読むと出す。開けない辞書のパスでは保存と読み直しはでき、変換は前の辞書のまま続き、メモ帳で次の打鍵のときに入力位置の近くのポップアップに日本語の1行が1回出る。手で書いた不正な値（読めないキーの文字列・範囲外の選択肢・壊れた JSON）は、サーバが次に読んだとき（起こし直し）にその項目（壊れた JSON は全項目）が既定値に戻り、メモ帳の次の打鍵でポップアップに1回出る（同じ知らせは直すまで繰り返さない）。成功: 保存すると `%APPDATA%\Sekka\config.json` ができ（書き換わり）、メモ帳を開き直さずに次の打鍵から新しい設定で動く
Walkthrough:
1. 行 `M026-SC5-1`: `config.json` が無い状態でダイアログを開き、既定値が出ることと、メモ帳で `Kanji` + Ctrl-J → その時の第1候補になることを見る。行 `M026-SC5-2`: そのまま保存して `%APPDATA%\Sekka\config.json` ができることを見る。
2. 行 `M026-SC1-1`: 変換キーを Ctrl-J から Ctrl-O に変えて保存し、開いたままのメモ帳で `Kanji` + Ctrl-O → その時の第1候補、`Kanji` + Ctrl-J では変換されないことを見る。行 `M026-SC1-2`: 変換キーを2つ（Ctrl-J と Ctrl-O）にして、どちらでも変換できることを見る（E2）。行 `M026-E3`: メモ帳で `kanji` をプリエディットに残したまま保存し、プリエディットが残ることを見る。
3. 行 `M026-SC1-3`・`M026-SC1-4`: 辞書のパスを、マスター辞書を別のフォルダに写したものに変えて保存し、次の打鍵から変換が続き、元のファイルをサーバが手放した（名前を変えられる）ことを見る。開けないパスに変えて保存し、変換が前の辞書のまま続き、次の打鍵でポップアップに1回知らせが出ることを見る。
4. 行 `M026-SC5-3`・`M026-N7`: 変換キーを全部消して保存しようとすると保存されず不正と出ること、Win+J・Alt+Tab を捕捉させると受け付けないことを見る。行 `M026-SC5-4`: `config.json` に読めないキーの文字列と範囲外の選択肢を手で書き、サーバを起こし直してメモ帳で打つと、その項目が既定値で動き、ポップアップに1回知らせが出て、続く打鍵では繰り返さないことを見る。壊れた JSON でも全項目が既定値になり知らせが出ることを見る。
5. 行 `M026-E16`: 手順書の入れ替えの順のとおりに TIP（x64・x86）・サーバ・ダイアログを入れ替えたこと、版の違う組み合わせ（入れ替えの途中）では英字がそのまま入り「つながりません」の知らせが1回出ることを記録する。各行の合否を記録欄（日付・Windows のビルド番号・CI の run の URL）に書く。

### Win11 仮想環境のメモ帳 — T009

Criteria: SC2, SC4
Entry: 仮想環境でメモ帳を開き Win+Space で Sekka を選び、設定のダイアログで SandS を ON・選択キーを数字・候補の配置を横・ヒントのキーを空にして保存したもの（行ごとに手順書の設定に戻す）
States: 空: プリエディットもポップアップも無い。読み込み中: サーバが居ないときの最初の打鍵は素通しされ、その間にサーバが起こされる（M023 のまま）。誤り: サーバに届かない・版が違うときは英字がそのまま入り、M023 の知らせが1回出る。成功: SandS で、スペースを押したまま `k` → スペースを離す → `anji` + Ctrl-J → その時の第1候補（漢字）、スペースだけを押して離す → 空白が1つ（押しっぱなしのリピートでも1つ）入る。選択キーが数字で横並びのとき、候補ウィンドウが1ページ10件・数字のラベル・横並びで出て、ラベルのキーとクリックで候補を選べ、候補と候補の間・ページの表示のクリックでは何も選ばない。ヒントのキーが空のとき `Kandou;aida` + Ctrl-J で絞り込みが効かない
Walkthrough:
1. 行 `M026-SC2-1`・`M026-SC2-2`: ダイアログで SandS を ON にして保存し、メモ帳で Space を押したまま `k`、Space を離して `anji` + Ctrl-J がその時の第1候補になること、Space だけのタップで空白が1つ、Space の押しっぱなし（リピート）の後の離しでも空白が1つ入ることを見る。行 `M026-E6`: Space を押したまま Enter、プリエディットがある状態の Space のタップが fcitx5-sekka の README の SandS の節と同じ結果になることを見る。行 `M026-E7`: Notepad++ の 32 ビット版で Space のタップの結果を記録する（合否は M027 で問う）。
2. 行 `M026-SC4-1`: 選択キーを数字、候補の配置を横にして保存し、`Kanji` + Ctrl-J、Ctrl-J で候補ウィンドウが横並び・数字のラベル・1ページ10件で出ること、数字のキーとクリックで選べること、候補の間とページの表示のクリックでは何も起きないことを見る。行 `M026-SC4-2`: ヒントのキーを空にして保存し、`Kandou;aida` + Ctrl-J で絞り込みが効かないことを見る。
3. 各行の合否を記録欄に書く。

### Win11 仮想環境の Edge — T009

Criteria: SC3
Entry: 仮想環境の Edge で、アドレスバーに `data:text/html,<textarea autofocus></textarea>` を開いたページのテキスト欄（ネットワーク不要）と、比べるためのメモ帳。設定のダイアログで sticky shift のキー（`;`）と SandS（ON）を設定して保存したもの
States: 空: プリエディットもポップアップも無い。読み込み中: メモ帳と同じ。誤り: メモ帳と同じ（英字がそのまま入り、知らせが1回）。成功: sticky のキー → `kanji` + Ctrl-J → その時の第1候補（漢字）、sticky のキーを2回 → そのキーの文字が1つ入る、sticky のキーの直後の BackSpace は sticky の取り消しだけ、sticky のキーとヒントのキーが同じなら sticky が優先、が fcitx5-sekka の README の sticky shift の節と同じ。SandS の行（Space を押したまま `k`、Space のタップで空白が1つ）もメモ帳と同じ結果
Walkthrough:
1. 行 `M026-SC2-3`: Edge のテキスト欄で SandS の行（押したまま `k` → `anji` + Ctrl-J、タップで空白1つ、リピートでも1つ）を打ち、メモ帳と同じ結果を見る。
2. 行 `M026-SC3-1`・`M026-SC3-2`: ダイアログで sticky のキーを `;` にして保存し、メモ帳と Edge で `;` → `kanji` + Ctrl-J がその時の第1候補、`;` を2回で `;` が1つ入ることを見る。行 `M026-E8`: `;` の直後の BackSpace が sticky の取り消しだけになること、ヒントのキーも `;` のとき sticky が優先することを見る。
3. 各行の合否を記録欄に書く。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC2 |
| SC1 | T006 | AC1 |
| SC1 | T008 | AC1 |
| SC1 | T009 | AC1 |
| SC1 | T011 | AC1 |
| SC2 | T001 | AC2 |
| SC2 | T002 | AC3 |
| SC2 | T004 | AC1 |
| SC2 | T005 | AC1 |
| SC2 | T012 | AC1 |
| SC2 | T007 | AC1 |
| SC2 | T009 | AC2 |
| SC2 | T011 | AC1 |
| SC3 | T001 | AC1 |
| SC3 | T002 | AC4 |
| SC3 | T009 | AC3 |
| SC3 | T011 | AC1 |
| SC4 | T006 | AC2 |
| SC4 | T007 | AC2 |
| SC4 | T008 | AC3 |
| SC4 | T009 | AC4 |
| SC4 | T011 | AC1 |
| SC5 | T002 | AC1 |
| SC5 | T006 | AC3 |
| SC5 | T007 | AC3 |
| SC5 | T008 | AC2 |
| SC5 | T009 | AC5 |
| SC5 | T011 | AC1 |
| SC6 | T001 | AC3 |
| SC6 | T002 | AC5 |
| SC6 | T003 | AC1 |
| SC6 | T006 | AC4 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T002 | windows-sekka/server/tests/settings.rs::e1_ |
| E2 | T002 | windows-sekka/server/tests/settings.rs::e2_ |
| E3 | T006 | windows-sekka/server/tests/reload.rs::e3_ |
| E4 | T006 | windows-sekka/server/tests/reload.rs::e4_ |
| E6 | T002 | windows-sekka/server/tests/settings.rs::e6_ |
| E7 | T007 | windows-sekka/tip/tests/client.rs::e7_ |
| E8 | T002 | windows-sekka/server/tests/settings.rs::e8_ |
| E9 | T001 | libsekka/src/capi.rs::e9_ |
| E11 | T007 | windows-sekka/tip/src/candidate_layout.rs::e11_ |
| E13 | T002 | windows-sekka/config/tests/config.rs::e13_ |
| E14 | T002 | windows-sekka/config/tests/config.rs::e14_ |
| E15 | T002 | windows-sekka/config/tests/config.rs::e15_ |
| E16 | T006 | windows-sekka/server/tests/candidates.rs::e16_ |

<!-- E6 は INTENT の Detail のとおり2つで縛る: libsekka の capi.rs の単体テスト（T001 の e6_、離しの時点の素通しだけを文字の確定に替え、押しの時点の素通しは変えない、Test 段の答えも揃う）と、サーバの統合テストの打鍵列（T002 の settings.rs::e6_、設定ファイルで SandS を on にしたサーバでの Verdict と Output）。表の行はサーバの側に置き、T002 の Verify は libsekka の e6_ も走らせる。E7 は記録だけの手順書の行 M026-E7（T009）と、TIP のテスト（T007 の tip/tests/client.rs::e7_、CUAS の文脈でも SandS のタップの確定は通常の確定として書かれ、キーの返却に乗らない）。E15 の「サーバが居ないときは次に起きたときに読む」は、サーバが起動で設定ファイルを読むこと（T002 の settings.rs のテスト）でも縛る。E16 の TIP の側（版の違いを M023 の知らせとして見せる）は既存の tip/tests/client.rs::e14_version_error_passes_keys_and_tells_once が版 4 でもそのまま確かめ、手順書の入れ替えの順は T009 の行 M026-E16。 -->

## Dependency notes

- T002 → T001（data）: `sekka-config` の `parse_key`・`check` が T001 の Interface contract の `sekka_key_from_string` を、サーバの `Session` が `sekka_context_set_release_forward_as_text` を呼ぶ。reviewer は T002 の `config/src/lib.rs`・`server/src/session.rs` がその2つの名前を呼ぶことと、T001 の `capi.rs` の形が一致することで見る。
- T002 → T003（files の重なり）: 両方が `windows-sekka/Cargo.toml`（members）と `windows-sekka/Cargo.lock` を書く。T003（"settings" と embed-resource）が先に land し、T002 が "config" を足す。T002 は T003 のダイアログの crate のデータを使わない。T002 の land には T003 の Verify も走る。
- T004 → T002（data と前提の効果）: 手順書の先行確認の準備が T002 の Interface contract の設定ファイルの場所 `%APPDATA%\Sekka\config.json` と形（`"SandS": true`）・サーバが起動で読むことを書き、行の期待を T002 の `server/tests/settings.rs` の e6_ が libsekka の実の結果で確かめた打鍵列から写す（LESSONS 023）。reviewer は手順書の行の打鍵と期待が settings.rs の打鍵列と合うことで見る。
- T012 → T002（data と files の重なり）: T012 の回帰テストが T002 の Interface contract の設定ファイルの形（`{"SandS": true}`）と `ServerConfig.settings` で SandS を on にした実のサーバ（T001・T002 の離しの時点の素通しを文字の確定に替える経路）を使い、`windows-sekka/tip/tests/client.rs`（T002 が `ServerConfig` の項目で触った）を共有する。reviewer は T012 のテストがそのサーバで Space の離しの確定を確かめることで見る。
- T005 → T012（前提の効果）: 最初の先行確認（CI run 48816601269）は否で、T012 が TIP の離しの文字を直した。作者は T012 の land の後の Windows の CI の新しい run の artifact（`windows-sekka-x64` の `sekka_tip.dll`・`sekka-server.exe`、`windows-sekka-x86` の `sekka_tip.dll`）で先行確認をやり直す。reviewer は T005 の記録の CI の run の URL が T012 の land を含む新しい run（48816601269 ではない）であることで見る（T005 の Verify が最初の run の URL を拒む）。
- T006・T007 と T012（files の重なり、wave をまたぐ）: T006 は `windows-sekka/tip/tests/client.rs`、T007 は `windows-sekka/tip/tests/client.rs`・`windows-sekka/tip/src/lib.rs` を T012 と共有する。T012 は wave 1 で先に land し、T006・T007 の land には T012 の Verify も走る（T012 の Verify はテストの名前の有無と変えないファイルだけを見るので、版 4 の型の変更や `pub mod` の追加で落ちない）。
- T005 → T004（files の重なりと前提の効果）: T005 は T004 が形を決めた「M026 の SandS の先行確認」の合否の列と記録欄を埋める。加えて、wave 1 の T001〜T004 の land の後の Windows の CI の run の artifact を作者が仮想環境に入れて先行確認の行を打ち、結果を報告したこと（前提の効果）が要る。orchestrator はその報告（日付・Windows のビルド番号・CI の run の URL・各行の合否と備考）を T005 の brief に渡し、無いうちは T005 を dispatch せず作者に頼む。報告に否があれば T005 は否をそのまま書き写して止まり、orchestrator は NEEDS-USER として作者に返す（キーの送り返しの決定の作り直し、SYNTHESIS Still unknown）。
- T006 → T002（data と files の重なり）: T006 は T002 の Interface contract の `sekka_config::{load, Loaded, Settings, Item}`・`ServerConfig.settings`・`Session` への設定の当て方を読み直しに広げ、`server/src/{lib.rs,owner.rs,session.rs}`・`server/tests/common/mod.rs`・`server/tests/settings.rs` を共有する。T002 の Verify も通して land する。
- T007 → T006（data と files の重なり）: TIP が T006 の Interface contract の `Output.notice`・`CandidatePage.layout`・`CandidateLayout`・`PROTOCOL_VERSION = 4` を読み、`tip/tests/client.rs` の実のサーバ（版 4、`ServerConfig.settings` で SandS を on にしたもの）で E7・知らせを確かめる。T006 は版 4 の型の変更で壊れる `tip/src/client.rs`・`tip/tests/client.rs` の構造体の書き方だけを直すので、両者は files を共有し T006 が先。T002 も `tip/tests/client.rs`（`ServerConfig` の新しい項目）を触るので、T007 の land には T002・T006 の Verify も走る。
- T008 → T003（files の重なり）: T008 は T003 が作った `windows-sekka/settings/` の `Cargo.toml`・`build.rs`・`settings.rc`・`src/main.rs`・`tests/resource.rs` を広げる。T003 の Verify も通して land する。
- T008 → T002（data）: ダイアログが T002 の Interface contract の `sekka_config::{default_path, load, check, save, Settings, Item, SelectionKeys, CandidateLayout, parse_key}` で読み・確かめ・保存する。
- T008 → T006（data）: ダイアログが保存の後に T006 の Interface contract の `Request::Hello { version: 4 }`・`Request::ReloadSettings`・`Response::Reloaded { notice }` で読み直しを送る。
- T009 → T005（files の重なり）: 両方が `windows-sekka/docs/manual-check.md` を書く。T009 は T005 が埋めた「M026 の SandS の先行確認」と記録を変えず、新しい節を足す。T004 と T005 の Verify も通して land する。
- T009 → T006・T007・T008（前提の効果）: 手順書の期待（読み直しで次の打鍵から効く・プリエディットが残る・開けない辞書で前の辞書のまま知らせが1回・版 4 の入れ替えの順〔T006〕、知らせのポップアップと横並びとクリック〔T007〕、ダイアログの項目・捕捉・不正な値の扱い・exe の名前〔T008〕）は land した振る舞いを書く。打鍵と期待は T002・T006 のサーバの統合テストが確かめた打鍵列から写す（LESSONS 023）。reviewer は手順書の行とそれらのテスト・ダイアログのラベルが合うことで見る。
- T010 → T002（data）: 設定ファイルの文書が T002 の Interface contract の場所・形・既定値・読み方（不正な値・壊れた JSON・BOM・知らない名前）を書く。
- T010 → T008（data）: 文書がダイアログの exe の名前 `sekka-settings.exe` と、保存で次の打鍵から効くこと・サーバが居ないときの扱い（T008 の Interface contract）を書く。T009 と T010 は files を共有しない。
- T011 → T009（files の重なりと前提の効果）: T011 は T009 が形を決めた「M026 の確認の表」の合否・備考の列と「M026 の記録」欄を埋める。加えて、wave 2 の land の後の Windows の CI の run の artifact を作者が仮想環境に入れて表を打ち、結果を報告したこと（前提の効果）が要る。orchestrator はその報告を T011 の brief に渡し、無いうちは T011 を dispatch せず作者に頼む。T011 の land には T004・T005・T009 の Verify も走る。
- files を後の task と共有する task（T004 → T005 → T009 → T011、T002 → T006 → T007、T012 → T006・T007、T003 → T008）の Verify は、自分が足した・直した行・節・名前の有無と、前の milestone の部分が base 06c39c3 のままであることだけを見て、後の task が合否の列と記録欄を埋めても、型に項目を足しても落ちないようにした（LESSONS 022）。ファイル全体の `cmp` や「base からの変更を自分の files に限る」確かめ、HEAD との `git diff` は置かない（比べるのは固定の base 06c39c3e0ca17d9d744107247870c05b4a1c1427）。

## 決めたこと（planner）

- 離しの時点の素通しを文字の確定に替える設定は、サーバが全 context に必ず on で当てる（設定ファイルの項目にはしない。fcitx5-sekka の8項目より増やさない、INTENT Scope: out）。TIP は変えない（離しは押しと同じ経路で処理され、確定は composition の確定として書かれる）。
- 設定ファイルを読み・確かめ・書く処理は新しい crate `sekka-config` に1つだけ置き、サーバとダイアログが使う（不正な値の判定が2か所に分かれない）。キーの文字列の読み取りと、sticky・ヒントのキーを受け付けるかの判定は libsekka（`sekka_key_from_string` と既存の設定関数を使い捨ての context に当てた結果）に任せる（判断は libsekka、CHARTER veto 3）。
- 手で書いた不正な値は、サーバが設定ファイルを読む2つの時点（起動と、ダイアログからの読み直し）で見つけて知らせる。ファイルの監視はしない（読み直しの要求はダイアログの保存だけ）。起動の知らせは今の `Response::Hello` の `notice`、読み直しの知らせは版 4 の `Output.notice` で、接続ごとに次の `Output`（その接続でサーバが処理する次の打鍵）に1回載る。
- 辞書の開き直しは owner スレッドの外で行い、開けた辞書だけを owner スレッドで差し替える（LESSONS 024、E4）。読み直しの応答（`Response::Reloaded`）は差し替え（または失敗）の後に返すので、ダイアログが「保存しました」と出した後の打鍵は新しい設定と辞書で処理される。
- 「キーを押して設定」の捕捉で押されたキーを fcitx5 の書き方の文字列にする名前の表はダイアログの crate に置く（INTENT の C ABI に足す関数は2つだけ）。その表が libsekka の読み取りとずれないことは、ダイアログの単体テストが、表のすべての名前を `sekka_config::parse_key`（libsekka）で読み戻して、libsekka の `sekka_keysym_from_windows_key` の結果と同じキーになることで縛る。

## 版上げ

- 版上げはしない（INTENT 問い 7 (a)、Scope: out）。libsekka 0.14.0 は未公開なので、T001 が足す関数はそのまま 0.14.0 に入る。windows-sekka の libsekka への git 依存のタグ `v0.13.0` は据え置き（`[patch]` で手元の libsekka を使う）、版の運用と依存タグの更新は M028。`tools/bump_version.py` は使わない。

## DOCS-AUDIT の吸収

- User rulings の #1〜#3（憲章の「x64 の TIP」「（後のmilestoneの）32ビット」、fix-doc、PATCH 改訂 6.2.2）と #4（`CLAUDE.md` の構成の表、fix-doc）は T010 が吸収する。T010 の Verify が主張の確かめ（憲章と CLAUDE.md に x86 の TIP が書かれ、古い字面が無く、憲章の版が 6.2.2）を走らせる。憲章の改訂の承認は M024 と同じく milestone の PR のコメントに残す（INTENT Constraints。task にしない）。
- #5・#6 は accept-drift で計画しない。
- DOCS-AUDIT.md の User rulings の #1〜#4 の Planned は `T010`（planner が書いた）。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（libsekka の capi.rs の単体テスト〔E6・E9〕、sekka-config の単体テスト〔E13〜E15〕、windows-sekka の Linux の単体テストとプロセス内のサーバの統合テスト〔E1〜E4・E6・E8・E16 のプロセス内の版〕、TIP のテスト〔E7・E11・知らせ〕、ダイアログの純粋な部分のテスト、x86_64 と i686 の Windows のターゲットの clippy、fcitx5-sekka と E2E は不変の確かめ）。
- Windows の CI（`windows-latest`）でだけ確かめられるもの: SC6 の Windows の分（`embed-resource` での `settings.rc` の埋め込みとリソースの有無のテスト、`sekka-settings.exe` の C ランタイムの import の検査と artifact、実のパイプの設定・読み直し・SandS・sticky の打鍵列、AppContainer のテスト、libsekka の Windows のジョブ）。証拠は下の使い捨てのブランチの draft PR の CI の run と、ship の milestone の PR の CI の run のログ。wave review はその run が結論を出してから、その conclusion とジョブの id を引いて判定する（LESSONS 024）。
- 作者の仮想環境でだけ確かめられるもの: SC1〜SC5（3つの surface）と E7・E16 の手確認の分。証拠は手順書の「M026 の SandS の先行確認」（T005 が書き写す）・「M026 の確認の表」と記録欄（T011 が書き写す）。作者の記録は INTENT Constraints のとおり作者の報告をもとに md に書く。final review の前に記録を揃える（LESSONS 023・024）。

## 利用者の判断が要る点

- Windows の CI をいつ・どこで回すか（LESSONS 023）。ルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らず、GSD Path のガードは出荷前の `gsd-path/M026` の push を止める。
  1. （推奨）M023〜M025 と同じく、各 wave の task が land したら同じコミットを使い捨てのブランチ `wip/m026-ci` に push し、`YuSabo90002/sekka-workspace` の `master` への draft PR で Windows の CI を回す（3つの milestone で実際に通った手順。この PR は CI のためだけで、ship では使わず後で閉じる）。
  2. ship で milestone の PR を作るまで回さない — wave 1 の embed-resource のビルドと SandS のタップの確かめの artifact が final review まで出ず、先行確認ができない。
- 作者の先行確認（wave 1 の T001〜T004 の land の後。最初の run 48816601269 は否で、T012 の land の後にやり直す）: その Windows の CI の run の artifact（`windows-sekka-x64` の `sekka_tip.dll`・`sekka-server.exe`、`windows-sekka-x86` の `sekka_tip.dll`。プロトコルは版 3 のまま）を仮想環境に入れ、手順書の「M026 の SandS の先行確認」の行を打って結果（日付・Windows のビルド番号・CI の run の URL・各行の合否と備考）を報告してほしい。T005 が手順書に書き写す。否があれば NEEDS-USER（キーの送り返しの決定の作り直し）。
- 作者の M026 の手確認（wave 2 の land の後）: その run の artifact を手順書の入れ替えの順で入れ、「M026 の確認の表」を上から打って結果を報告してほしい。T011 が手順書に書き写す。
