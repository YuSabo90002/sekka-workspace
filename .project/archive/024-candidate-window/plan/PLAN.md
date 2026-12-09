# Plan — sekka-fcitx5 M024（windows-sekka M002: candidate-window）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet c7bb533020cae5bea93c90f9da203b9482d66161 -- e2e`
<!-- M023 の project Verify（archive/023-tsf-walking-skeleton/plan/PLAN.md）の形をそのまま使い、最後の確かめだけを「e2e/ を milestone の base c7bb533 から変えていない」（SC6・N5、CHARTER veto 1）に替えた（M023 は fcitx5-sekka/ も見たが、この milestone は fcitx5-sekka を乗り換える）。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。版上げ（T008）の後は fcitx5-sekka/flake.lock が無いので、fcitx5-sekka の nix build は M022 と同じく --override-input と --no-write-lock-file で通す。windows-sekka の --locked は T008 が合わせた windows-sekka/Cargo.lock で通る（SC8）。Windows でのビルド・テスト（SC7 の Windows 分・SC8 の Windows の CI）はこの環境では走らず、Windows の CI の run が証拠（下の「証拠の出どころ」）。 -->

## Config

- max_review_cycles: 4
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（libsekka の C ABI の追加・憲章 6.2.1）

Goal: 後の全 task が乗る libsekka の新しい関数（ページの先頭・件数・総ページ・現在ページ・i 番目のラベル、UI からの次ページ・前ページ・ページ指定、SandS だけの設定、sticky・ヒントのキーの (keysym, modifiers) の設定、プリエディットの状態の問い合わせ）を `capi.rs` に足し、`capi.rs` の単体テストで fcitx5-sekka の今の C++ の結果（`sekkacandidatelist.cpp`・`applyKeyOptions`）と同じ値になることを先に固める（T002）。SYNTHESIS「For the planner」の wave-1 blocker (1) ページとラベルの境目（候補 0・1・7・8・14・15 件と最後のページ、E1・E13）、(2) SandS と変換キーの Space の後勝ち（`sekka_context_set_sands` が `space_is_trigger` を変えないことで構造的に解き、テストで確かめる）、(4) プリエディットの状態の境目（第1候補の表示中に打ち足した直後・ヒントの入力中）をここで潰す。ずれが見つかったら fcitx5-sekka の乗り換え（T005）とサーバ（T003）の前に libsekka 側で合わせる。並べて、DOCS-AUDIT の User rulings #1〜#4 の fix-doc を憲章 PATCH 6.2.1 と CLAUDE.md の直しとして land する（T001）。blocker (3)（Windows の CI の回し方）は下の「証拠の出どころ」と「利用者の判断が要る点」で plan の承認と同時に決める。T001 と T002 は files が重ならず、データも受け渡さないので並ぶ。
Review depth: full

## Wave 2 — walking skeleton から surface まで（プロトコル版 2・サーバ・TIP・fcitx5-sekka の乗り換え・README）

Goal: SYNTHESIS「Walking skeleton」の一本道 — libsekka のページ・ラベル・状態の関数 → サーバがプロトコル版 2 の `Output` に候補のページ・ガイド・状態を詰める（T003）→ サーバの統合テストで `Kanji` Ctrl-J Ctrl-J がラベル `a. `〜`l. ` の1ページ7件を返す → TIP が同期の edit session の中で `GetTextExt` を取り、GDI のポップアップに候補を写して `ITfCandidateListUIElement` を届け出、ラベルのキーとクリックで確定する（T004）→ 表示属性・リアルタイムのガイド・手確認の手順書（surface の walkthrough）を足す（T007）。T003 → T004 → T007 は files（`windows-sekka/Cargo.lock`・`windows-sekka/tip/...`）とデータ（プロトコルの型、TIP の `client::View`・ポップアップ）を受け渡すので、この順の層で走る。surface（メモ帳・Edge）はその capability と同じこの wave に置いた（T007 が両方の surface の walkthrough を持つ）。並べて、fcitx5-sekka を新しい入口とページ・ラベル・キーの関数に乗り換え（T005、守りは既存の E2E を期待値を変えずに通すこと）、libsekka の日英の README に C ABI の節を作る（T006）。T005・T006 は T002 だけに依り、T003・T004・T007 と files が重ならない。TIP に初めてタイマーと UI の呼び返し（クリック・UIElement）を入れる（並行性の危険）ので full。
Review depth: full

## Wave 3 — 版上げ

Goal: CLAUDE.md の「版上げは機能の milestone の最後の task」に従い、`tools/bump_version.py` に `windows-sekka/Cargo.lock` の `sekka` の版を合わせる処理を足したうえで、そのコマンドで libsekka と fcitx5-sekka を 0.14.0（C ABI に関数を足したのでマイナー）に上げ、fcitx5-sekka の libsekka の要求版を 0.14.0 に合わせる（T008、SC8・N9）。windows-sekka の git 依存のタグ `v0.13.0` は据え置く（Q3）。書き換えは決まった行の数字だけで、Verify が版・SONAME・`--locked`・ビルドを確かめるので verify-only。 build の途中の作者の裁定「1（cbindgen の設定でヘッダの型名を SekkaContextFfi に直す task を M024 に足す）」（2026-12-09、plan build-repair）で、`libsekka/cbindgen.toml` の前置を外してインストールされるヘッダの型名と定数名を憲章の FFI 境界規約・README の C ABI の節に合わせ、C でコンパイルできることを CI で確かめる T009 を足した（files は T008 と重ならない。ABI は変わらず、Verify がヘッダの名前・C の構文検査・ビルドとテストを確かめるので verify-only のまま）。
Review depth: verify-only

## Surface contract

<!-- 2つの surface はどちらも作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）でしか見られない（INTENT Users・Constraints）。証拠は作者が手順書 windows-sekka/docs/manual-check.md の M024 の確認の表と記録欄に残す結果（日付・Windows のビルド番号・各行の合否）で、PR にも貼る（INTENT の SC1〜SC5 の文）。final reviewer は walkthrough を自分では行えず、その記録と Windows の CI の run のログで判定する。各 criterion は1つの surface の block にだけ書く決まりなので、「メモ帳と Edge で」の SC2・SC3 はメモ帳の block、SC4 は Edge の block に置き、どちらの walkthrough も両方のアプリの行を歩く。 -->

### Win11 仮想環境のメモ帳 — T007

Criteria: SC1, SC2, SC3
Entry: 仮想環境で手順書の準備（同じ CI の run の artifact から `sekka_tip.dll` と `sekka-server.exe` を両方入れ替え、`regsvr32` で登録）をした後、メモ帳を開き Win+Space で Sekka を選ぶ
States: 空: プリエディットも候補ウィンドウも無い。読み込み中: サーバが居ないときの最初の打鍵は M023 と同じく素通しされ、その間にサーバが起こされる（候補ウィンドウは出ない）。誤り: サーバを止めた・TIP とサーバの版が違う（プロトコル版 1 と 2 の混在）ときは、英字がそのまま入り、M023 の知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る（E14）。成功: `Kanji` + Ctrl-J + Ctrl-J でプリエディットの近くに候補ウィンドウが出て、`a. `〜`l. ` のラベルの付いた7件が縦に並び先頭を選んでいる。ラベルのキー・クリックでその候補が確定し改行は入らない。Ctrl-N・Ctrl-P・Enter・Esc・Ctrl-G・BackSpace・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E とヒント（`Kandou;aida`）が fcitx5-sekka の README と同じ結果になる
Walkthrough:
1. 行 `M024-SC1-1`: メモ帳で `Kanji` + Ctrl-J + Ctrl-J を打ち、候補ウィンドウの位置（プリエディットの近く）・ラベル `a. `〜`l. `・1ページ7件・先頭の選択を見て、ラベルのキーで確定し改行が入らないことを見る。行 `M024-SC1-2`: 同じ状態で候補をマウスでクリックし、その候補が確定することを見る。
2. 行 `M024-SC2-*`: メモ帳と Edge のページの中のテキスト欄で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter・Esc・Ctrl-G・BackSpace・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E を押し、手順書の期待（fcitx5-sekka の README の選び直しの操作表と、T003 のサーバの統合テストで確かめた値）と比べる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も見る。
3. 行 `M024-SC3-*`: メモ帳と Edge で `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることを見る。
4. 各行の合否を記録欄（日付・Windows のビルド番号・CI の run の URL）に書き、PR に貼る。

### Win11 仮想環境の Edge — T007

Criteria: SC4, SC5
Entry: 仮想環境の Edge で、Sekka を切った状態でアドレスバーに `data:text/html,<textarea autofocus></textarea>` を開いたページのテキスト欄（ネットワーク不要）と、比べるためのメモ帳
States: 空: プリエディットもガイドも候補ウィンドウも無い。読み込み中: メモ帳と同じ（サーバが居なければ最初の打鍵は素通しし、起こされる）。誤り: メモ帳と同じ（英字がそのまま入り、知らせが1回）。成功: 入力中のプリエディットと変換対象（第1候補の表示中・選び直し中）のプリエディットの見た目が違い、Ctrl-J の後にリアルタイムのガイドが候補ウィンドウと同じ作りの小窓に出て、時間（libsekka の残り時間）で消える。候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれ、候補ウィンドウが前面に出ない
Walkthrough:
1. 行 `M024-SC4-1`: メモ帳と Edge のテキスト欄で `kanji` を打った入力中のプリエディットと、`Kanji` + Ctrl-J の第1候補の表示中・続く Ctrl-J の選び直し中のプリエディットの見た目（下線の種類など）が違うことを見る。
2. 行 `M024-SC4-2`: `Kanji` + Ctrl-J の後に `nihongo` と打ち、ガイド（`[日本語]` の形）が小窓に出て、打鍵をやめると時間で消えることを見る。行 `M024-E9`: ガイドの表示中に打鍵すると新しいガイド（または無し）に置き換わることを見る。行 `M024-E8`: ガイドの表示中に別のアプリ（メモ帳 ↔ Edge）へ切り替え、ガイドが消え、どちらのアプリの文字も消えたり書き換わったりしないことを見る。
3. 行 `M024-SC5-1`: Edge のテキスト欄で候補ウィンドウを出し、ラベルのキー・Ctrl-N・Ctrl-P・クリックで選ぶ間、入力欄のフォーカス（キャレット）が保たれ、Edge のウィンドウが非アクティブにならないことを見る。
4. 各行の合否を記録欄に書き、PR に貼る。

## Wave 4 — fix wave 2 cycle 2 review findings

Goal: Repair the blocking findings of the wave 2 cycle 2 review without changing source task contracts.
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T010 | Fix wave 2 cycle 2 review findings in T003, T004 | T003, T004 | windows-sekka/Cargo.lock, windows-sekka/Cargo.toml, windows-sekka/protocol/src/lib.rs, windows-sekka/server/src/owner.rs, windows-sekka/server/src/session.rs, windows-sekka/server/tests/candidates.rs, windows-sekka/server/tests/common/mod.rs, windows-sekka/server/tests/sessions.rs, windows-sekka/tip/Cargo.toml, windows-sekka/tip/src/client.rs, windows-sekka/tip/src/lib.rs, windows-sekka/tip/src/placement.rs, windows-sekka/tip/src/register.rs, windows-sekka/tip/src/tsf/candidate_ui.rs, windows-sekka/tip/src/tsf/edit.rs, windows-sekka/tip/src/tsf/mod.rs, windows-sekka/tip/src/tsf/notice.rs, windows-sekka/tip/src/tsf/popup.rs, windows-sekka/tip/tests/client.rs |

## Wave 5 — fix wave 2 cycle 3 review findings

Goal: Repair the blocking findings of the wave 2 cycle 3 review without changing source task contracts.
Review depth: full

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T011 | Fix wave 2 cycle 3 review findings in T003, T004 | T003, T004, T010 | windows-sekka/Cargo.lock, windows-sekka/Cargo.toml, windows-sekka/protocol/src/lib.rs, windows-sekka/server/src/owner.rs, windows-sekka/server/src/session.rs, windows-sekka/server/tests/candidates.rs, windows-sekka/server/tests/common/mod.rs, windows-sekka/server/tests/sessions.rs, windows-sekka/tip/Cargo.toml, windows-sekka/tip/src/client.rs, windows-sekka/tip/src/lib.rs, windows-sekka/tip/src/placement.rs, windows-sekka/tip/src/register.rs, windows-sekka/tip/src/tsf/candidate_ui.rs, windows-sekka/tip/src/tsf/edit.rs, windows-sekka/tip/src/tsf/mod.rs, windows-sekka/tip/src/tsf/notice.rs, windows-sekka/tip/src/tsf/popup.rs, windows-sekka/tip/tests/client.rs |

## Wave 6 — 手順書の M024 の期待を学習に合わせる（DOCS-AUDIT #9、patch）

Goal: docs-audit の patch mode で DOCS-AUDIT の Remediation queue #9（User rulings #9 の裁定「1」= 手順書を直す）を吸収する。手順書 `windows-sekka/docs/manual-check.md` の M024 の確認の表は、学習の無いユーザー辞書を前提に特定の語（感動・漢字）を第1候補として期待に書いているが、確定は学習して第1候補を変える（libsekka/src/context.rs:956 `record_selection`、libsekka/src/candidate.rs:159）ので、表を上から順に打つと M024-SC3-3 の「Esc で 感動 に戻る」などが外れる。T012 が M024 の表の前に学習の注を足し、期待を「その時の第1候補」「ヒントのキーを打つ前の表示」で書き直す。M023 の行と記録欄は変えない。手順書（文書）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が主張の確かめ（注の有無・固定の語の期待が無いこと・M023 の部分と記録欄が HEAD のまま）を走らせるので verify-only。INTENT の success criterion の修理ではないので Intent coverage の行は足さない（T012 は `- None`）。T012 は T007 と files（手順書）を共有するので T007 に依る（T007 は done）。
Review depth: verify-only

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T012 | 手順書の M024 の確認の表に学習の注を足し、期待を学習で変わらない書き方に直す（DOCS-AUDIT #9） | T007 | windows-sekka/docs/manual-check.md |

## Wave 7 — 手順書に作者の M024 の手確認の記録を書き写す（final review P001〜P005、patch）

Goal: final review の patch mode で `.project/review/PATCH-FINDINGS.md` の P001〜P005（Locator SC1〜SC5「作者の記録が手順書と PR に無い」）を直す。利用者の裁定（2026-12-10、そのまま）「手順書と PR の両方 (recommended)」に従い、T013 が手順書 `windows-sekka/docs/manual-check.md` の「### M024 の記録」欄と M024 の確認の表の「合否」列に、作者の記録（2026-12-10・25H2 の OS ビルド 26200.8037・run 48338862272（head 32f4fec、M024-E14 のサーバだけ run 47939244866 の版 1）・表の版 c907897・20行すべて 合・確かめた PR #26）を書き写す。PR のコメントへの貼り付けは作者が自分のアカウントで行い、task にしない。5件の finding は1件ごとに1 task が原則だが、5件とも同じ1つの file の同じ2か所（記録欄と合否の列）を同じ1つの記録で埋める fix なので、5つの task に分けると同じ file を共有する task が5つ直列に並び、それぞれが同じ記録の一部を書くことになる（file scope が重なり並べられない）。そのため1つの task T013 にまとめ、P001〜P005 をそのまま Review findings に持たせ、SC1〜SC5 を Intent coverage に持たせた。文書（手順書の空欄を埋める）だけの変更で、認証・支払い・移行・並行性に触れず、Verify が20行の 合・記録の事実・欄の外のバイト単位の不変を確かめるので verify-only。T013 は T007・T012 と files（手順書）を共有するので T012 に依る（T007 は T012 の前で done）。T012 の Verify は記録欄が e96f261 のままであることを見るので、記録欄を埋めると通らない。INTENT の SC1〜SC5 が記録欄への記録を求めるので T013 は `supersedes: [T012]` とし、T013 の Verify が欄の外を T012 の land した c907897 と比べて T012 の確かめ（学習の注・相対の期待）を代わりに満たす。
Review depth: verify-only

| Task | Title | Deps | Files |
|------|-------|------|-------|
| T013 | 手順書の「M024 の記録」欄と M024 の確認の表の「合否」列に作者の手確認の記録を書き写す（final review P001〜P005） | T012 | windows-sekka/docs/manual-check.md |

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T002 | AC1 |
| SC1 | T004 | AC1 |
| SC1 | T007 | AC1 |
| SC2 | T003 | AC2 |
| SC2 | T007 | AC2 |
| SC3 | T003 | AC3 |
| SC3 | T007 | AC3 |
| SC4 | T007 | AC4 |
| SC5 | T004 | AC3 |
| SC5 | T007 | AC5 |
| SC6 | T005 | AC1 |
| SC7 | T002 | AC2 |
| SC7 | T003 | AC1 |
| SC8 | T006 | AC1 |
| SC8 | T008 | AC1 |
| SC8 | T009 | AC1 |
| SC1 | T013 | AC1 |
| SC2 | T013 | AC1 |
| SC3 | T013 | AC1 |
| SC4 | T013 | AC2 |
| SC5 | T013 | AC1 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T002 | libsekka/src/capi.rs::e1_ |
| E2 | T004 | windows-sekka/tip/src/placement.rs::e2_ |
| E5 | T003 | windows-sekka/server/tests/candidates.rs::e5_ |
| E6 | T003 | windows-sekka/server/tests/candidates.rs::e6_ |
| E7 | T003 | windows-sekka/server/tests/candidates.rs::e7_ |
| E8 | T007 | windows-sekka/docs/manual-check.md::M024-E8 |
| E9 | T007 | windows-sekka/docs/manual-check.md::M024-E9 |
| E12 | T002 | libsekka/src/capi.rs::e12_ |
| E13 | T002 | libsekka/src/capi.rs::e13_ |
| E14 | T003 | windows-sekka/server/tests/candidates.rs::e14_ |

<!-- E1 は INTENT の Detail のとおり capi.rs の単体テスト（候補 0・1・7・8・14・15 件、最後のページ）が主で、サーバの統合テスト（T003 の page_labels_）でも打鍵列で縛る。E8・E9 は M023 の E2・E7 と同じく手確認の行（手順書の id）で、Verify は行があることを見る。合否の証拠は作者の記録。E9 の残り時間の受け渡しはサーバの統合テスト（T003 の e9_）でも確かめる。E5・E6・E7・E14 は Linux ではプロセス内の接続で走り（task の Verify と project Verify）、Windows の CI では実のパイプでも走る。E14 の TIP の側（版の違いを知らせとして見せる）は T004 の tip/tests/client.rs の e14_ でも確かめる。 -->

## Dependency notes

- T003 → T002（data）: サーバが T002 の Interface contract の `sekka_context_get_page_start`・`sekka_context_get_page_candidate_count`・`sekka_context_get_page_count`・`sekka_context_get_current_page`・`sekka_context_get_page_label`・`sekka_context_get_preedit_state`・`sekka_context_set_hint_key_with_modifiers` を `sekka::capi` として呼ぶ。reviewer は `windows-sekka/server/src/session.rs` の呼び出しが T002 の `capi.rs` のシグネチャと一致することで見る。
- T004 → T003（data と files の重なり）: TIP が T003 の Interface contract の `sekka_protocol::{PROTOCOL_VERSION=2, Request::Click, Output.state, Output.candidates, Output.guide, PreeditState, CandidatePage, Guide}` を使い、テストで `sekka-server` の版 2 を使う。`windows-sekka/Cargo.lock` を共有する。
- T007 → T004（data と files の重なり）: T004 の Interface contract の `client::View`・`client::Edit.state`・`placement::{Rect, popup_position}`・`tsf/popup.rs` の `Content::Text` を使い、`windows-sekka/tip/src/tsf/{mod,edit,popup}.rs`・`register.rs`・`lib.rs`・`client.rs`・`tip/tests/client.rs`・`tip/Cargo.toml`・`windows-sekka/Cargo.toml`・`Cargo.lock` を共有する。手順書の期待値は T003 のサーバの統合テストで確かめた値を写す（LESSONS 023）。
- T005 → T002（data）: fcitx5-sekka が T002 の Interface contract の関数を手書きの宣言（`fcitx5-sekka/src/sekka.h`）で呼ぶ。`cargo cinstall` した libsekka にその記号が無いとリンクできない。
- T006 → T002（data）: README の C ABI の節が T002 の Interface contract の関数名・引数・戻り値・意味を書く（M023 の4関数は既存のコードから）。
- T008 → T005・T006・T007（files の重なりと前提の効果）: T006 と `libsekka/README.md`・`README.en.md`（SONAME の行）、T007（と T003・T004）と `windows-sekka/Cargo.lock` を共有する。加えて、版上げは milestone の最後の task（CLAUDE.md）で、fcitx5-sekka の要求版を 0.14.0 に上げる根拠は T005 が land した `sekka.cpp`・`sekkacandidatelist.cpp` が 0.14.0 で足した関数を呼ぶこと（reviewer は T008 の base でそれらの呼び出しがあることで見る）。T002・T003・T004 は推移的に先に land している。
- T001 は他の task と files を共有せず、データも受け渡さない（憲章 PATCH は文言の直しで、他の task の規約を変えない）。
- files を後の task と共有する task の Verify（T002 は無し、T003・T004・T006・T007）は、自分が足した名前・行・テストの有無と workspace のビルドとテストだけを見て、後の task が足すもの（TIP のモジュール・手順書の行・版上げの数字）では落ちないようにした（LESSONS 022）。ファイル全体の `cmp` や「base からの変更を自分の files に限る」確かめは置かない。T008 だけは最後の task なので、版の行を数字で確かめる。

## DOCS-AUDIT の吸収

- User rulings の #1（CLAUDE.md の windows-sekka「公開ミラーあり」）・#2（CLAUDE.md の英語のコメントの対象に windows-sekka）・#3（憲章の構成図の「公開ミラーあり」、6.2.1）・#4（憲章の「計測は M005」を M027 に、6.2.1）は T001 が吸収する。T001 の Verify が各主張の確かめ（CLAUDE.md の windows-sekka の行と「言語」の節、憲章の HTML コメントの外に「公開ミラーあり」が無く構成図の行が M028 を書くこと、原則 IV が M027 を書き M005 を書かないこと）を走らせる。
- #6（手順書の「（M002）」）・#7（「M005 の範囲」）・#8（「M006」）は T007 が吸収する。T007 は手順書に M024 の確認の表を足す task で、#6 の行（表示属性・候補ウィンドウ・ガイドはまだ無い）はこの milestone で事実でなくなるので書き直す。T007 の Verify が手順書に `M002`・`M005`・`M006` が無く `M027`・`M028` があることを確かめる。
- #5 は accept-drift で計画しない。
- #9（手順書の M024 の期待が学習の無いユーザー辞書を前提にする、2026-12-10 の docs-audit で追加）は patch mode の wave 6 の T012 が吸収する。T012 の Verify が主張の確かめ（学習の注があり、M024-SC3-3・SC3-2 に 感動、SC1-1・SC2-7・SC2-9・SC4-1・SC4-2 に固定の 漢字 の期待が無く、M023 の部分と記録欄が e96f261 と同じ）を走らせる。DOCS-AUDIT.md の User rulings #9 の Planned は `T012`。
- orchestrator は `.project/research/DOCS-AUDIT.md` の User rulings の Planned を #1・#2・#3・#4 → `T001`、#6・#7・#8 → `T007` にする（planner は DOCS-AUDIT.md を書かない）。

## 証拠の出どころ（Windows の CI と仮想環境）

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（libsekka の Linux のテストと `capi.rs` の単体テスト、libsekka と windows-sekka の Windows のターゲットの clippy、windows-sekka の Linux の単体テストとプロセス内のサーバの統合テスト、fcitx5-sekka の GoogleTest、E2E、`tools/tests`）。
- Windows の CI（`windows-latest`）でだけ確かめられるもの: SC7 の Windows の分（`windows-sekka` ジョブの `cargo test --workspace --locked` の実のパイプでの候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列と E5・E6・E7・E14、`libsekka-windows` ジョブ）、SC8 の `--locked` での緑（T008 の後）、TIP の Windows のコードのビルド（`sekka_tip.dll`）。証拠は下の使い捨てのブランチの draft PR の CI の run と、ship の milestone の PR の CI の run のログ。wave 2・3 の review はその run を証拠にする（LESSONS 023）。
- 作者の仮想環境でだけ確かめられるもの: SC1〜SC5（surface）、E8・E9、E14 の手確認の分。証拠は手順書の M024 の確認の表の記録欄（日付・Windows のビルド番号・各行の合否）を PR に貼ったもの。手順書の期待値は T003 のサーバの統合テストで確かめた値から書く。final review の前に作者の記録を揃える（LESSONS 023）。
- 作者の操作でだけ満たせるもの: T001 の憲章 PATCH 6.2.1 の、唯一のメンテナによる milestone の PR のコメントでの承認（憲章「ガバナンス」の全員一致）。agent の task にしない。

## 利用者の判断が要る点

- Windows の CI をいつ・どこで回すか（SYNTHESIS wave-1 blocker (3)、LESSONS 023）。ルート CI は `master`・`main`・`0*` への push と `master`・`main` への pull_request でしか走らず、GSD Path のガードは出荷前の `gsd-path/M024` の push を止める。
  1. （推奨）M023 と同じく、各 wave が land したら同じコミットを使い捨てのブランチ `wip/m024-ci` に push し、`YuSabo90002/sekka-workspace` の `master` への draft PR で Windows の CI を回す（M023 の裁定「1. (a)」と同じ形で、M023 で実際に通った手順。この PR は CI のためだけで、ship では使わず後で閉じる）。commitlint は pipeline の件名（`T###:`・`build:`・`plan:`）を通す（M023 で `roadmap:`・`attest:` まで足し済み）。
  2. ship で milestone の PR を作るまで回さない — wave 2 の TIP の Windows のビルドとサーバの実のパイプのテストの崩れが final review で初めて見つかり、patch の wave で直すことになる。
  - 裁定（2026-12-09）: 「承認（Windows CI は wave ごとに wip/m024-ci で回す）」— 1 に決めた。
- 憲章 PATCH 6.2.1（T001）は作者の承認が要る。milestone の PR で、T001 の差分（構成図の windows-sekka の行・基本方針の「公開ミラーあり」の直し、原則 IV の計測の milestone を M027 に）を確かめて承認のコメントを書いてほしい。
