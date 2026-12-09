# Plan — sekka-fcitx5 M023（windows-sekka M001: tsf-walking-skeleton）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- e2e fcitx5-sekka`
<!-- M022 の project Verify（archive/022-release-process-0-13-0/plan/PLAN.md）に、libsekka の Windows のターゲットの clippy と windows-sekka の手元の確かめ（fmt・ホストと x86_64-pc-windows-msvc の clippy・Linux の cargo test）を足し、e2e/・fcitx5-sekka/ を base から変えていないこと（SC9）を最後に見る。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。Windows でのビルド・テスト（SC7 の Windows 分・SC8）はこの環境では走らず、PR の CI が証拠（下の「証拠の出どころ」）。初回の nix develop は rust-toolchain.toml に足した Windows の rust-std を Nix の store に取り込み、windows-sekka の依存（windows 0.62・libsekka の git タグ）は coder の実行で cargo の cache に入っている前提で --offline にする。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（憲章 6.2.0・libsekka の Windows 対応・C ABI の追加・辞書サーバとパイプと AppContainer）

Goal: 後の全 task を縛る憲章 6.2.0 を最初に land し（T001）、libsekka が Windows のターゲットでビルドでき `is_lock_contention` が Windows のロックの失敗を競合と見て Windows の CI に載ること（T002）、Test 段の問い合わせが状態を変えずに本番と一致し VK からの写像が fcitx5-sekka と同じ keysym を出せること（T003）を確かめ、その上に辞書サーバ・プロトコル・利用者ごとの SDDL 付きパイプ・`[patch]`・AppContainer の中のクライアントからの接続を Windows の CI に載せる（T004）。program の wave-1 blocker (1)・(3)・(6) と windows crate 0.62 が Rust 1.100.1 で通るかをここで潰す。問い合わせを状態を変えずに作れない・`[patch]` が効かない・パイプが AppContainer からつながらないと分かったら、TIP（wave 2）の前に該当の決定を作り直す。T004 は T001・T002・T003 の land の後の層で走る。
Review depth: full

## Wave 2 — walking skeleton（TIP と手確認の手順書）

Goal: x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・100ms の時間切れと切断の素通しと知らせ）を T004 のサーバにつなぎ、仮想環境のメモ帳と Edge で `Kanji` + Ctrl-J → 漢字、Enter で確定までが通る形にする。surface（入力方式の一覧・メモ帳・Edge）の walkthrough になる手確認の手順書と記録欄を同じ task で書く（T005）。program の wave-1 blocker (2)・(4)・(5) は TIP が無いと確かめられないので、ここで作り、作者の仮想環境の手確認と Windows の CI で確かめる。あわせて、PR #24 の commitlint の失敗（`roadmap: program roadmap approved` を弾いた）を直すため、`tools/commitlint.py` が GSD Path の件名 `roadmap:`・`attest:` を通すようにし、憲章 6.2.0 と CLAUDE.md の例外の列挙とテストを揃える（T007、build-repair、利用者の裁定 "(a)"、SC9）。T007 は T005 と files を共有せず、同じ層で走れる。
Review depth: full

## Wave 3 — TSF のテスト用ホストの spike と前提の記録

Goal: `ITfKeystrokeMgr::KeyDown` で流す TSF のテスト用ホストを、ゲートに入れない CI ジョブ（`continue-on-error: true`）で回して安定性を見られるようにし（program の wave-1 blocker (7)、confidence low）、手順書に SC10 の前提の記録の節を作る（T006）。spike の失敗や不安定が walking skeleton の review を止めないよう wave を分けた。
Review depth: full

## Surface contract

<!-- 3つの surface はどれも作者の Windows 11 / x64 の仮想環境でしか見られない（INTENT Constraints・Users）。INTENT C2 により、証拠は作者が手順書 windows-sekka/docs/manual-check.md の記録欄に残す結果（日付・Windows のビルド番号・各行の合否）で、PR にも貼る。final reviewer は walkthrough を自分では行えず、その記録と PR の CI のログで判定する。 -->

### Windows の入力方式の一覧 — T005

Criteria: SC2
Entry: 仮想環境の管理者のコマンドプロンプトで `regsvr32 "C:\Program Files\Sekka\sekka_tip.dll"`（削除は `regsvr32 /u ...`）、確かめるのは 設定 > 時刻と言語 > 言語と地域 > 日本語 > 言語のオプション > キーボード と、Win+Space の一覧
States: 空（未登録）: 日本語の下に Sekka が無く、Microsoft IME など既存の入力方式だけ。読み込み中: regsvr32 の完了のダイアログが出るまで（登録は即時で、一覧は設定を開き直すと反映）。誤り: regsvr32 の失敗のダイアログ（例: 未登録の状態の `/u`）で、一覧と他の IME は変わらない（E2）。成功: 日本語の下に Sekka が1つ出て選べ、`/u` の後は消え、既定の入力方式と Microsoft IME は変わらない（N5）
Walkthrough:
1. 手順書の準備のとおり、PR の CI の `windows-sekka` ジョブの artifact の `sekka_tip.dll`・`sekka-server.exe` と、Linux で作った `master-dict.db` を `C:\Program Files\Sekka\` に置き、`winver` のビルド番号と日付を記録欄に書く。
2. 行 `SC2-1`: `regsvr32` で登録し、設定の日本語のキーボードに Sekka が出るかを見る（出なければキーボードの追加で出るかを記録）。行 `SC2-2`: Win+Space の一覧に出て選べるかを見る。
3. 行 `E2`: もう一度 `regsvr32` を打ち、一覧の Sekka が1つのままかを見る。行 `N5`: 登録の前後で既定の入力方式と Microsoft IME が変わらないかを見る。
4. 行 `SC2-3`: `regsvr32 /u` で一覧から消えるかを見て、続けてもう一度 `/u` を打ち、失敗のダイアログが出ても一覧と他の IME が変わらないか（`E2`）を見る。各行の合否を記録欄に書き、PR に貼る。

### Win11 仮想環境のメモ帳 — T005

Criteria: SC3, SC5, SC6
Entry: 仮想環境で Sekka を登録した後、メモ帳を開き Win+Space で Sekka を選ぶ
States: 空: プリエディットが無く、Ctrl-S・Alt-F は Sekka を使わないときと同じにアプリに届く（SC5）。ローマ字を打つとプリエディットにかなが出る（表示属性は M002 なので下線が出ないことがある）。読み込み中: サーバが居ないときの最初の打鍵は待たずに素通しし、その間にサーバが起こされる（SC6）。誤り: サーバを止めた状態では英字がそのまま入り、メモ帳は固まらず、ポップアップ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る（SC6・N3）。成功: `kanji`・`Kanji`・`kanJi`・`KAnji` + Ctrl-J がかんじ・漢字・感じ・漢字としてプリエディットに出て、Enter で確定し、その後に改行が1つ入る（SC3）。プリエディットがある状態の Tab は確定してから Tab が入る（SC5・E7）
Walkthrough:
1. 行 `SC3-1`〜`SC3-4`: 4つの打鍵 + Ctrl-J のプリエディットと、Enter の確定と改行1つを見る。
2. 行 `SC5-1`: プリエディットがある状態で Tab を押し、確定の後に Tab が入るかを見る。行 `E7`: `aiu` に続けて間を置かずに Tab を押し、あいう の後に Tab が入るかを見る。行 `SC5-3`・`SC5-4`: プリエディットが無いときの Ctrl-S（保存のダイアログ）・Alt-F（ファイルのメニュー）を見る。
3. 行 `SC6-1`・`SC6-2`: タスク マネージャーで `sekka-server.exe` を止めてから打ち、英字がそのまま入り、固まらず、ポップアップが出るかを見る。行 `SC6-3`: 打ち続け、サーバが起こされて変換できるようになるかを見る。各行の合否を記録欄に書き、PR に貼る。

### Win11 仮想環境の Edge — T005

Criteria: SC4
Entry: 仮想環境の Edge のアドレスバーと、Sekka を切った状態でアドレスバーに `data:text/html,<textarea autofocus></textarea>` を開いたページのテキスト欄（ネットワーク不要）
States: 空: プリエディットが無い。読み込み中: メモ帳と同じ（サーバが居なければ最初の打鍵は素通しし、起こされる）。誤り: メモ帳と同じ（英字がそのまま入り、ポップアップ）。成功: SC3 と同じ4つの打鍵が同じプリエディットになり、Enter で確定してから Enter がアプリに届く（アドレスバーでは確定の後に移動が起きる、E5）
Walkthrough:
1. 行 `SC4-1`〜`SC4-4`: アドレスバーで4つの打鍵 + Ctrl-J と Enter を見る。
2. 行 `SC4-5`〜`SC4-8`: ページのテキスト欄で同じ4つを見る。行 `SC5-2`・`SC5-3`・`SC5-4` の Edge の分（Tab・Ctrl-S・Alt-F）もここで見る。各行の合否を記録欄に書き、PR に貼る。

## Wave 4 — fix wave 2 cycle 1 review findings

Goal: Repair the blocking findings of the wave 2 cycle 1 review without changing source task contracts.
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T008 | Fix wave 2 cycle 1 review findings in T005 | T005 | windows-sekka/Cargo.lock, windows-sekka/Cargo.toml, windows-sekka/docs/manual-check.md, windows-sekka/tip, windows-sekka/tip/src/cursor.rs, windows-sekka/tip/src/start_policy.rs, windows-sekka/tip/tests/client.rs |

## Wave 5 — final review の patch（TIP の修飾の読み取り・C ランタイムの静的リンク）

Goal: final review（Reviewed HEAD 1917fe2）の `.project/review/PATCH-FINDINGS.md` の P001〜P005 を直す。P001・P004・P005（メモ帳で Ctrl が TIP に載らず Ctrl-J が `j`、Ctrl-S が横取りされる）は TIP の `keys::collect` の修飾の読み取りという1つの原因と同じファイルに帰着するので T009 にまとめ、P002・P003（動的な C ランタイムのため新しい Windows で `regsvr32` が失敗する。`Unblock-File` の段が無い）は cargo の設定・CI・手順書という同じファイルに帰着するので T010 にまとめた。利用者の裁定「最終レビューを始めて。crt-static は (a)」のとおり C ランタイムは静的にリンクする。署名は範囲外のまま（program SYNTHESIS 決定「署名」）。2つの task は files が重ならず、データも受け渡さないので並ぶ。
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T009 | TIP の修飾の読み取りを GetKeyState に替え、Linux の回帰テストとテスト用ホストの SendInput の Ctrl+J と失敗の診断を足す（P001・P004・P005） | T005, T006, T008 | windows-sekka/tip/Cargo.toml, windows-sekka/tip/src/lib.rs, windows-sekka/tip/src/modifiers.rs, windows-sekka/tip/src/tsf/keys.rs, windows-sekka/tsf-testhost/Cargo.toml, windows-sekka/tsf-testhost/src/main.rs, windows-sekka/tsf-testhost/src/script.rs, windows-sekka/tsf-testhost/src/host/mod.rs |
| T010 | windows-sekka の C ランタイムを静的にリンクし、CI で動的な CRT の import を落とし、手順書に Unblock-File と SmartScreen の注記を足す（P002・P003） | T004, T005, T006, T008 | windows-sekka/.cargo/config.toml, .github/workflows/ci.yml, tools/tests/test_public_workflows.py, windows-sekka/docs/manual-check.md |

## Wave 6 — final review の patch（TIP の起動判定を Medium 以上に・手順書の E7 の期待）

Goal: final review（Reviewed HEAD c46e513）の `.project/review/PATCH-FINDINGS.md` の P001・P002 を直す。P002（FINAL.md SC6: UAC が切れた環境では普通に開いたアプリの TIP も High で動き、E11 の起動判定がサーバを起こさず SC6-3 が否）は T011 が、TIP の起動判定 `may_start_server` を「AppContainer でなく整合性が Medium 以上」（`integrity_rid >= MEDIUM_RID`）に改めて直す（High は昇格したアプリも含めて起こし、AppContainer・Low と整合性を読めないときは起こさない。トークンの昇格の種類は読まない）。この規則は INTENT の訂正 C3 による: いったん決めた裁定「(b)」（昇格の種類が既定の High だけ起こす）は、利用者の裁定「1」（2026-12-09）「AppContainer と Low だけ起こさない」で置き換わった。P001（FINAL.md SC5: 手順書の行 E7 の期待「あいう の後に Tab」が libsekka の動き（Ctrl-J 無しでは `aiu` を確定してから Tab）と食い違う）は T012 が手順書の行 E7 を INTENT の訂正 C4 のとおりに直す。C3・C4 は build recovery の define で INTENT に入り承認済みで、この wave はその build-repair の再承認の後に build する。Surface contract の「Win11 仮想環境のメモ帳」の walkthrough の行 `E7` の文「あいう の後に Tab」は INTENT の E7（C4）と T012 が直す手順書の行 E7 に置き換わる（wave 1〜5 のレビューの証拠を保つため Surface contract の本文は直さない）。2つの task は files が重ならず、データも受け渡さないので並ぶ。
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T011 | TIP のサーバの起動判定を「AppContainer でなく整合性が Medium 以上」に改め、High（昇格したアプリを含む）の TIP からもサーバを起こす（P002、C3） | T005, T008 | windows-sekka/tip/src/start_policy.rs, windows-sekka/tip/src/launch.rs |
| T012 | 手順書の行 E7 の期待を「aiu が確定してから Tab」に直し、手順に Ctrl-J を押さないことを添える（P001） | T005, T010 | windows-sekka/docs/manual-check.md |

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC2 | T005 | AC1 |
| SC3 | T005 | AC2 |
| SC4 | T005 | AC3 |
| SC5 | T005 | AC4 |
| SC6 | T005 | AC5 |
| SC7 | T003 | AC1 |
| SC8 | T002 | AC2 |
| SC8 | T004 | AC1 |
| SC9 | T003 | AC5 |
| SC10 | T006 | AC1 |
| SC2 | T010 | AC1 |
| SC3 | T009 | AC1 |
| SC5 | T009 | AC1 |
| SC5 | T012 | AC1 |
| SC6 | T011 | AC1 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E2 | T005 | windows-sekka/docs/manual-check.md::E2 |
| E3 | T005 | windows-sekka/tip/src/cursor.rs::e3_ |
| E4 | T005 | windows-sekka/tip/tests/client.rs::e4_ |
| E7 | T005 | windows-sekka/docs/manual-check.md::E7 |
| E8 | T005 | windows-sekka/tip/tests/client.rs::e8_ |
| E9 | T005 | windows-sekka/tip/tests/client.rs::e9_ |
| E10 | T005 | windows-sekka/tip/tests/client.rs::e10_ |
| E11 | T005 | windows-sekka/tip/src/start_policy.rs::e11_ |
| E14 | T004 | windows-sekka/server/tests/sessions.rs::e14_ |

<!-- E2・E7 は手確認の行（手順書の id）で、Verify は行があることを見る。合否の証拠は作者の記録。E4・E8・E9・E14 は Linux ではプロセス内の接続で走り（task の Verify と project Verify）、Windows の CI では実のパイプでも走る。E10 は `#[cfg(windows)]` だけで、Linux の Verify はコンパイル（windows のターゲットの clippy）と名前の有無だけを見る。E10 の合否の証拠は PR の CI の windows-sekka ジョブのログ。 -->

## Dependency notes

- T004 → T001（landed effect）: 憲章 6.2.0 が `windows-sekka/` に触れる最初のコミットより前に land していること（INTENT SC1・E1、CHARTER Constraints「憲章」）。`windows-sekka/` を作るのは T004 が最初で、T005・T006 は T004 を経て推移的に T001 の後になる。reviewer は `git log --reverse --format='%h %s' -- .specify/memory/constitution.md windows-sekka` で T001 のコミットが先に来ることで見る。T004 の `unsafe` の範囲（Win32 と `sekka::capi` の境界）も 6.2.0 の原則 I に従う。
- T004 → T002（landed effect と files の重なり）: `rust-toolchain.toml` の `targets = ["x86_64-pc-windows-msvc"]` が land していないと、T004 の Verify の `--target x86_64-pc-windows-msvc` の clippy が走らない。また `.github/workflows/ci.yml` と `tools/tests/test_public_workflows.py` を共有し、job の並び（T002 の Interface contract）の `libsekka-windows` の後に `windows-sekka` を足す。
- T004 → T003（data）: 辞書サーバが T003 の Interface contract の `sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`・`SEKKA_KEY_*` を `sekka::capi` として呼ぶ。
- T005 → T004（data と files の重なり）: TIP が T004 の Interface contract の `sekka-protocol`（`KeyInput`・`Request`・`Response`・`Transport`・`PipeClient`・`Endpoint`）と、テストで `sekka-server`（`Server`・`ServerConfig.reply_delay`・`sekka-server.exe` の引数）を使う。`windows-sekka/Cargo.toml`・`Cargo.lock` を共有する（members に `tip` を足す）。T001 のエラーの伝え方（Interface contract）も使うが、T001 は T004 を経て先に land している。
- T006 → T005（data と files の重なり）: テスト用ホストが T005 の `sekka_tip.dll`・`sekka_tip::CLSID_TEXT_SERVICE`・`GUID_PROFILE` を使い、手順書 `windows-sekka/docs/manual-check.md` に節を足す。`windows-sekka/Cargo.toml`・`Cargo.lock`、`ci.yml`・`test_public_workflows.py`（T002・T004 とも共有）を共有する。
- T001・T002・T003 は互いに files が重ならず、データも受け渡さないので wave 1 の最初の層で並ぶ。
- files を後の task と共有する task の Verify（T002・T004・T005）は、base の6つの job と `on:` の不変・自分の job の中身・手順書の行の id だけを見て、後の task が足すもの（job・members・節）では落ちないようにした（LESSONS 022）。`test_root_ci_jobs` の期待の並びは job を足す task がそのたびに足す。
- T009 → T005・T008（data と files の重なり）: T005 が作り T008 が直した TIP の `tsf/keys.rs::collect`・`KeyInput` の組み立てと `lib.rs` のモジュールの並びを直す。T005 の Verify（`GetKeyboardState`・`ToUnicodeEx` の名前、`tip/src` に出力と `std::fs` が無いこと）を壊さない。
- T009 → T006（data）: T006 のテスト用ホスト（`tsf-testhost` の `script.rs` の `[TSF-HOST]` の行・`host/mod.rs` の run）に SendInput の打鍵と `[TSF-HOST] diag` の行を足す。
- T010 → T004・T006（data と files の重なり）: T004 が作った `windows-sekka` ジョブ（`Build (release)`・`Upload the Windows binaries`）の間に CRT の import の段を足し、T004・T006 の `ci.yml`・`test_public_workflows.py` の不変（base の6つの job・`on:`・job の並び・既存の段）を守る。
- T010 → T005・T006・T008（files の重なり）: 手順書 `windows-sekka/docs/manual-check.md` の準備・記録欄・前提の記録の表（A1〜A8）に `Unblock-File`・再頒布可能パッケージの欄・行 `A9` を足す。手順書はこの wave では T010 だけが変える（T009 の修飾の比較の記録欄も T010 の A9）。
- T009 と T010 は files が重ならず、データも受け渡さないので wave 5 で並ぶ。`windows-sekka/.cargo/config.toml`（T010）の crt-static は T009 の Windows のターゲットの clippy にも効くが、target で絞った rustflags でコードの形は変わらない。
- T011 → T005・T008（data と files の重なり）: T005 が作り T008 が直した `windows-sekka/tip/src/start_policy.rs` の `may_start_server` の判定・doc コメントと `e11_` のテストを INTENT の訂正 C3 の規則（AppContainer でなく整合性が Medium 以上）に直し、`windows-sekka/tip/src/launch.rs` の `this_process_may_start_server` の doc コメントを合わせる（`token_level` は変えず、昇格の種類は読まない）。T005・T008 の Verify（`fn e11_` があること、`cargo test --workspace`、`--list` の `e11_`、`tip/src` に出力と `std::fs` が無いこと）を壊さない。
- T012 → T005・T010（files の重なり）: T005 が作り T010 が準備と A9 を足した手順書 `windows-sekka/docs/manual-check.md` の行 `E7` だけを直す。T005・T006・T008・T010 の Verify が見る行の id と語（`aiu`・`Tab` など）は残す。
- T011 と T012 は files が重ならず、データも受け渡さないので wave 6 で並ぶ。どちらも INTENT の訂正（T011 は C3、T012 は C4）の承認という前提の効果を要るが、それは task ではなく define の gate で、build recovery が満たした（利用者の裁定「(1)」。E11 の新しい裁定は C3 の「1」で、先の「(b)」を置き換えた）。

## DOCS-AUDIT の吸収

- User rulings の #1（憲章の `tools/` の説明に `bump_version.py`）・#3（ブランチ保護が無い間は CI を手順で守る旨）・#4（`CLAUDE.md` の `tools/` 行に `bump_version.py` と `commitlint.py`）は T001 が吸収する。orchestrator は `.project/research/DOCS-AUDIT.md` の User rulings の #1・#3・#4 の Planned を `T001` にする。T001 の Verify が各主張の確かめ（憲章の構成図の `tools/` 行の `bump_version.py`、開発ワークフローのブランチ保護、`CLAUDE.md` の `tools/` 行の2つのファイル名）を走らせる。
- #2（憲章 IV の 5ms・1ms）は accept-drift で計画しない。T001 は該当の文を変えない。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（libsekka の Linux のテスト、`capi.rs` の単体テスト、Windows のターゲットの clippy、windows-sekka の Linux の単体テストとプロセス内の統合テスト、ルート CI の YAML の静的な確かめ、fcitx5-sekka の GoogleTest、E2E）。
- PR の CI（`windows-latest`）でだけ確かめられるもの: SC7 の Windows の `cargo test`（`libsekka-windows` ジョブ）、SC8 の全体（`libsekka-windows`・`windows-sekka` ジョブの緑、実のパイプの打鍵表、AppContainer のクライアント、`[patch]` の確かめ）、E4・E8・E9・E14 の実のパイプの版と E10、SC10 の材料（`[SPIKE] child-token`、`windows-sekka-tsf` の `[TSF-HOST] summary`）。証拠は milestone の PR の CI の run のログ。SC9 の Linux の CI のジョブの緑も PR の CI と project Verify。
- 作者の仮想環境でだけ確かめられるもの: SC2〜SC6（surface）、E2・E7、N5 の手確認の分、SC10 の A2・A5・A6・A8。証拠は手順書の記録欄（日付・Windows のビルド番号・各行の合否）を PR に貼ったもの（INTENT C2）。
- 作者の操作でだけ満たせるもの: SC1 の PR のコメントでの承認、SC10 の結果の記入。agent の task にしない（milestone SYNTHESIS「人の操作」）。

## 利用者の判断が要る点

- Windows の CI をいつ回すか。今のルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らないので、何もしなければ Windows の結果（wave-1 の spike の答え）は ship で PR を作るまで出ない。
  1. （推奨）wave 1 が land したら作者が `gsd-path/M023` を push し、`master` への draft の PR を開く — `pull_request` の trigger で CI が走り、ワークフローを変えずに libsekka の Windows・サーバ・AppContainer の答えを wave 2 の前に得られる。ship は既存の PR を使い回せる（WORKFLOW「creates or reuses the one eligible PR」）。push した後のコミットは undo の対象外になる。
  2. T002 でルート CI の `on.push.branches` に `gsd-path/**` を足す — PR なしで push ごとに走るが、既存の `on:` を変えることになり（T002・T004・T006 の Verify は `on:` の不変を見ているので、選ぶなら計画を直す）、Linux の全ジョブも毎回走る。
  3. 何もせず ship で初めて回す — spike の崩れが ship の final review で見つかり、patch の wave で直すことになる。
- 憲章 6.2.0 の Windows でのエラーの伝え方は、program SYNTHESIS が「憲章改訂の task で方針を決める」とした項目で、この計画はポップアップ（owned window、約5秒、状態が変わったときに1回）を T001 の Interface contract に置いた。憲章の改訂は作者の承認が要るので、PR で承認するときにこの方針も確かめてほしい（崩れたら INTENT Risks のとおり憲章の該当の文を直し直す）。

## 利用者の裁定

- 2026-12-08「承認 / 1. (a) / 2. このまま」— 計画を承認。Windows の CI は上の 1.（wave 1 が land したら `gsd-path/M023` を push し、`master` への draft の PR を開く）。Windows でのエラーの伝え方は T001 の Interface contract のポップアップの方針のまま。
- 2026-12-08「1. (a)」— 上の裁定の 1.（`gsd-path/M023` を push）は GSD Path のガード（出荷前の milestone のブランチはリモートに出さない）に止められたため選び直し。別名の一時ブランチ `wip/m023-ci` に同じコミットを push し、`YuSabo90002/sekka-workspace` の `master` への draft の PR で Windows の CI を回す。この PR は CI のためだけで、ship では使わず後で閉じる。ガードが止めたら「ship まで回さない」に替える。
- 2026-12-09「(b)」— final review の SC6（PATCH-FINDINGS.md P002）について、E11 を直す案 (b) を選択: 昇格の種類が既定（`TokenElevationTypeDefault`）の High の TIP からはサーバを起こし、`TokenElevationTypeFull`（管理者として実行）・Low・AppContainer の TIP からは引き続き起こさない。define の訂正 C3 として INTENT の E11 に入れる（T011）。
- 2026-12-09「(1)」— 進め方: この patch の計画（wave 6）をまず承認し、build を始めてすぐ block し、build recovery で define に戻って INTENT に訂正 C3（E11 を上の「(b)」のとおりに）と C4（E7 の Detail を「`aiu` が確定してから Tab が入り、順序が入れ替わらない」に）を入れ、plan の build-repair の再承認を経て build する。T011・T012 はそれぞれ C3・C4 の承認の前には dispatch しない。
