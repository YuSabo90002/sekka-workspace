# Final Review — sekka-fcitx5 M023（windows-sekka M001: tsf-walking-skeleton）

Reviewed HEAD: 1917fe22a881ab8565488a99227e99c5f8fca450
Overall verdict: blocked

<!-- surface の基準（SC2〜SC6）は INTENT C2 により作者の手確認の記録で証明する。レビュアーは walkthrough を自分では行えず、オーケストレーターが中継した作者の実環境の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md）と、Windows の CI のログで判定した。gap 1 pass・gap 2 blocked・gap 3 blocked と一致させた。 -->

## Success criteria

### SC1 — 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。

- **Verdict**: unverifiable
- **Check**: `git log --reverse --format='%h %s' 205d4f2..HEAD -- .specify/memory/constitution.md windows-sekka`、`grep -n "Version\*\*\|候補ウィンドウは自前" .specify/memory/constitution.md`、DOCS-AUDIT.md の User rulings の表の読み取り、`gh pr view 24 -R YuSabo90002/sekka-workspace --json comments,reviews`
- **Observed**: 最初のコミットは e6cf4f8（T001: 憲章 6.2.0）、次が 36a3dfb（T004: windows-sekka の新設）で、憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にある（E1 は criterion SC1）。憲章は `**Version**: 6.2.0`（constitution.md:359）で、品質ゲートの表に windows-sekka の列があり、候補ウィンドウの自前の描画を条件付きで許す文（constitution.md:225）がある。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned は T001。ただし PR #24 にはコメントもレビューも無く、作者の改訂への承認（N4 は criterion SC1）が PR に記録されていない。作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md の末尾）も「憲章 6.2.0 の承認の PR コメントは未」と書いている。PR #24 は CI のための draft で ship では使わない（PLAN.md の利用者の裁定）ので、milestone の PR そのものもまだ無い。
- **Reference**: .specify/memory/constitution.md:225,359、.project/research/DOCS-AUDIT.md:641-646、.project/plan/PLAN.md の「利用者の裁定」
- **Finding**: 憲章の中身・コミットの順・DOCS-AUDIT の Planned は満たされている。しかし改訂へのメンテナの承認が PR のコメントに無い（INTENT C2）。
- **Fix direction**: 作者が milestone の PR（ship で使う PR）に憲章 6.2.0 の承認のコメントを書く。agent の task にはしない。

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: not-met
- **Surface**: Windows の入力方式の一覧
- **Check**: Walkthrough（Windows の入力方式の一覧、準備 1〜5 と行 SC2-1〜SC2-3・E2・N5）は作者が行う。レビュアーは作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 1）と gap 3（.project/review/final-gap-3.md）の `objdump -p` の結果を読んだ
- **Observed**: 新しい Windows 11 x64 の VM で、手順書どおり `regsvr32 "C:\Program Files\Sekka\sekka_tip.dll"` を打つと「モジュール ... の読み込みに失敗しました ... 指定されたモジュールが見つかりません」で失敗した。sekka_tip.dll と sekka-server.exe は `VCRUNTIME140.dll` と `api-ms-win-crt-*.dll` を import している（MSVC の C ランタイムの動的なリンク）。VC++ 2015-2022 x64 の再頒布可能パッケージを入れると登録は通ったが、これは手順書に無い手順である。一覧の表示・選択（SC2-1・SC2-2）、`/u` の後に一覧から消えること（SC2-3）、E2（held-out：2回の登録・未登録での `/u`）、N5（judgment：既定の入力方式や他の IME を変えない）の記録欄はどれも空である（windows-sekka/docs/manual-check.md:117-126）。コード上の N5 は、`register.rs:52` の `RegisterProfile` とカテゴリの登録だけで、`ActivateProfile`・既定の入力方式を設定する呼び出しは無い（grep で確認）。ただし手確認の記録が無いので judgment は下せない。
- **Reference**: .project/review/final-gap-3.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 1、windows-sekka/docs/manual-check.md:11-75,117-126、windows-sekka/tip/src/register.rs:52
- **Finding**: 手順書どおりでは新しい Windows で登録が失敗する（gap 3 blocked）。E2・N5 の手確認の記録も無い。
- **Fix direction**: gap 3 のとおり、利用者の裁定（a）に従って `.cargo/config.toml` の `[target.x86_64-pc-windows-msvc]` に `rustflags = ["-C", "target-feature=+crt-static"]` を足す。CI では、artifact が `VCRUNTIME*`・`api-ms-win-crt-*` を import していたら落とす段を足す。手順書には `Unblock-File` の段を足す。そのうえで、再頒布可能パッケージを入れていない新しい VM で SC2-1〜SC2-3・E2・N5 を取り直し、記録欄に書いて PR に貼る。

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: not-met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC3-1〜SC3-4）は作者が行う。レビュアーは作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 4〜7）と gap 2（.project/review/final-gap-2.md）、`windows-sekka/tip/src/tsf/keys.rs` の読み取りを見た
- **Observed**: サーバが動いているメモ帳で、英字はプリエディットに入る。しかし Ctrl-J は変換にならず、小文字の `j` が文字として入る。`Kanji` + Ctrl-J → 漢字 にならない。スクリーンキーボード（osk）でも同じ。同じサーバに `sekka-pipe-probe.exe` で Ctrl 付きの打鍵を送ると `[PROBE] conversion ok` になる。原因は TIP の収集の段にある（gap 2）。`keys::collect` は修飾を `GetKeyboardState` の配列だけから読み（keys.rs:33-50）、Ctrl が載らない。E3（held-out、`cursor.rs::e3_`）と E4（held-out、`tests/client.rs::e4_`）の自動テストは project Verify（final-gap-1.md、exit 0）と Windows の CI（`e4_key_table_in_process ... ok`）で通っているが、surface の基準を満たす根拠にはならない。N1（judgment）は、tip・server・protocol の src を grep した結果、打鍵や文字を出す出力は無かった（ログ・ファイル・ネットワーク。一致したのは server/main.rs:38 の Windows 以外での `eprintln!` だけ）。
- **Reference**: .project/review/final-gap-2.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 4〜7、windows-sekka/tip/src/tsf/keys.rs:33-50、windows-sekka/tip/src/tsf/mod.rs:141-171
- **Finding**: メモ帳で Ctrl-J が `j` になり、4つの打鍵のどれも変換されない（gap 2 blocked）。記録欄の SC3-1〜SC3-4 も空。
- **Fix direction**: gap 2 の Fix direction のとおりにする。`keys::collect` では各修飾を `GetKeyState` で読み、その状態で `ToUnicodeEx` 用の配列を作る。読み取りを差し替えられる関数に分け、Linux で走る回帰テストを足す（Ctrl が立てば CTRL が入り、`ch=0x0A` になる）。テスト用ホストには `SendInput` で実の Ctrl+J を流す打鍵を足す。直した後に SC3-1〜SC3-4 を取り直し、記録欄に書いて PR に貼る。

### SC4 — 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: unverifiable
- **Surface**: Win11 仮想環境の Edge
- **Check**: Walkthrough（Win11 仮想環境の Edge、行 SC4-1〜SC4-8）は作者が行う。レビュアーは手順書の記録欄と作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md）を読んだ
- **Observed**: Edge のアドレスバーとページの中のテキスト欄での確認の記録は無い。作者の観察は「Edge の確認は未」と書いている。記録欄（windows-sekka/docs/manual-check.md:117-126）も空である。なお、メモ帳で見えた Ctrl の取りこぼし（gap 2）は TIP の共通の経路にあるので、Edge でも同じく失敗する見込みが高い（推測で、観察ではない）。
- **Reference**: /tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md（末尾「Not yet done」）、windows-sekka/docs/manual-check.md:117-126、.project/review/final-gap-2.md
- **Finding**: surface の walkthrough の記録が無い。
- **Fix direction**: gap 2 の修正の後、作者が Edge で SC4-1〜SC4-8 を確かめ、記録欄に書いて PR に貼る。

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: not-met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC5-1・E7・SC5-3・SC5-4）は作者が行う。レビュアーは作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 6）と gap 2 を読んだ
- **Observed**: Sekka を選び何も打っていないメモ帳で Ctrl-S を押すと `s` が入り、保存のダイアログは出なかった。Microsoft IME を選んだときは保存のダイアログが出た。プリエディットが無いときの Ctrl 付きのキーが「Sekka を使わないときと同じように」アプリに届いておらず、TIP に食べられている（N7 は criterion SC5）。Alt-F（SC5-4）、プリエディットがある状態の Tab（SC5-1）、E7（held-out：`aiu` の直後の Tab の順序）の手確認の記録は無い（記録欄が空）。E6 は criterion SC5。Edge の分（SC5-2 ほか）も記録が無い。
- **Reference**: /tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 6、.project/review/final-gap-2.md、windows-sekka/tip/src/tsf/keys.rs:33-50、windows-sekka/docs/manual-check.md:117-126
- **Finding**: Ctrl-S がメモ帳に届かず `s` として入る。アプリのショートカットが横取りされている（N7）。E7 の記録も無い。
- **Fix direction**: gap 2 の修正（修飾を `GetKeyState` で読む）の後、メモ帳と Edge で SC5-1〜SC5-4・E7 を取り直し、記録欄に書いて PR に貼る。

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: unverifiable
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC6-1〜SC6-3）は作者が行う。レビュアーは作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 2・3）、Windows の CI のログ（PR #24 の CI run 47939244866（headSha 1917fe22a881ab8565488a99227e99c5f8fca450）、`windows-sekka (Rust, Windows)` ジョブ）、project Verify の記録（final-gap-1.md）を読んだ
- **Observed**: 作者の観察（項目 2）では、サーバが動いていないメモ帳の最初の打鍵で「辞書サーバにつながらない」のポップアップが出た（N3 は criterion SC6 の「利用者に見える」の一部が観察された）。英字がそのまま入るか・固まらないか・サーバが起こされて変換できるようになるか（SC6-1〜SC6-3）の記録は無く、記録欄も空。サーバは手で起こした（項目 3、SmartScreen と `Unblock-File`）ので、TIP がサーバを起こしたことは観察されていない。また Ctrl-J が変換にならない（gap 2）ので、「変換できるようになる」は今の実装では確かめられない。held-out の E8・E9・E10・E11 は、自動テストの記録がある。Windows の CI では `pipe::e4/e8/e9/e10` と `a_down_server_is_told_at_the_first_passed_key` が通り、E11（`start_policy.rs::e11_`）は project Verify の `cargo test --workspace`（exit 0）に含まれる。ただし surface の基準を満たす根拠にはならない。
- **Reference**: /tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 2・3・8、.project/review/final-gap-1.md、windows-sekka/docs/manual-check.md:117-126
- **Finding**: SC6-1〜SC6-3 の手確認の記録が無い。サーバを TIP が起こす経路も、起きた後に変換できることも観察されていない。
- **Fix direction**: gap 2・gap 3 の修正の後、作者がサーバを止めた状態でメモ帳の SC6-1〜SC6-3 を確かめ、記録欄に書いて PR に貼る（サーバが起こされること、Ctrl-J で変換できることを含む）。

### SC7 — `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。

- **Verdict**: met
- **Check**: project Verify の記録（.project/build/verify-ledger.jsonl の 1917fe2、final-gap-1.md、exit 0）と `gh run view 47939244866 -R YuSabo90002/sekka-workspace --log` の `libsekka (Rust, Windows)` ジョブ
- **Observed**: Linux では project Verify の `cargo test --offline` が exit 0。Windows の CI では `capi::tests::query_matches_production_for_every_key_in_every_state ... ok`、`query_matches_production_before_and_after_the_d12_flush ... ok`、`windows_key_map_vk_0x21_to_0x2e_never_become_symbols ... ok` とほかの `windows_key_map_*` 6件が ok で、`test result: ok. 608 passed; 0 failed; 1 ignored`。wave-1.cycle1.md の T003/AC1 では、全状態（D-12 の flush の前後を含む）と約120キー・押下と離しの一致を確かめている（E12・E13・N8 はどれも criterion SC7）。
- **Reference**: .project/review/final-gap-1.md、.project/review/wave-1.cycle1.md:41、PR #24 の CI run 47939244866（headSha 1917fe22a881ab8565488a99227e99c5f8fca450）
- **Finding**: none
- **Fix direction**: none

### SC8 — ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。

- **Verdict**: met
- **Check**: `gh run view 47939244866 -R YuSabo90002/sekka-workspace --json jobs` と `--log`（`windows-sekka (Rust, Windows)` の Test と「Check that [patch] uses the local libsekka」の段）、`grep -n "fn pipe_sddl" -A3 windows-sekka/protocol/src/lib.rs`
- **Observed**: ジョブ `libsekka (Rust, Windows)`: success、`windows-sekka (Rust, Windows)`: success。打鍵表は `pipe::keystroke_table_over_the_pipe ... ok`、AppContainer は `appcontainer_client_reaches_the_server ... ok`（`[SPIKE] child-token appcontainer=true integrity=0x1000`）。`[patch]` の段は `sekka comes from D:\a\sekka-workspace\sekka-workspace\libsekka\Cargo.toml` と出た。E14（held-out、`windows-sekka/server/tests/sessions.rs::e14_`）: `e14_connections_stay_apart_in_process ... ok` と `pipe::e14_connections_stay_apart_over_the_pipe ... ok`。N2（judgment）: `pipe_sddl` は `D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;{user_sid})(A;;GRGW;;;AC)S:(ML;;NW;;;LW)` で、SY・BA・利用者 SID・AC と Low の必須ラベルだけである。BU・WD・AU は含まない。サーバのパイプはこの SDDL を使う（server/src/pipe_server.rs:8）。
- **Reference**: PR #24 の CI run 47939244866（headSha 1917fe22a881ab8565488a99227e99c5f8fca450）、windows-sekka/protocol/src/lib.rs:214-216、windows-sekka/server/src/pipe_server.rs:8
- **Finding**: none
- **Fix direction**: none

### SC9 — Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。

- **Verdict**: met
- **Check**: `gh run view 47939244866 -R YuSabo90002/sekka-workspace --json jobs` と project Verify の記録（final-gap-1.md、末尾の `git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- e2e fcitx5-sekka` を含む）
- **Observed**: 同じ run で `libsekka (Rust)`・`fcitx5-sekka (C++)`・`e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)`・`tools tests (mirror.sh, commitlint)`・`Commit Message Lint` がどれも success。project Verify は exit 0 で、base 205d4f2 から `e2e/`・`fcitx5-sekka/` に差分が無いことも確かめている（N9 は criterion SC9）。
- **Reference**: .project/review/final-gap-1.md、.project/build/verify-ledger.jsonl（1917fe2）、PR #24 の CI run 47939244866（headSha 1917fe22a881ab8565488a99227e99c5f8fca450）
- **Finding**: none
- **Fix direction**: none

### SC10 — この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。

- **Verdict**: unverifiable
- **Check**: `sed -n 117,152p windows-sekka/docs/manual-check.md`（前提の記録の表）、`gh pr view 24 -R YuSabo90002/sekka-workspace --json comments,reviews`、作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md）
- **Observed**: 手順書の「前提の記録」の表（A1〜A8）の「結果」と「作り直した決定と理由」の欄はどれも空である（A1 の根拠の欄に CI の観測の転記があるだけ）。PR #24 にコメントは無い。作者の観察では、崩れた・一部の前提が見えている。A6（Ctrl のキーがアプリに届かない、gap 2）、A7（TSF のテスト用ホストが 0/5 で、ゲートに入れていない）、A8（SmartScreen が出て `Unblock-File` が要った）、それに C ランタイムの前提（gap 3）である。しかし記録と、決定を作り直す理由（N10 は criterion SC10）はまだ milestone の記録に残っていない。
- **Reference**: windows-sekka/docs/manual-check.md:117-152、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence.md 項目 1〜8
- **Finding**: A1〜A8 の結果と、作り直した決定の理由が記録に無い。
- **Fix direction**: 作者が A1〜A8 の結果を手順書の表に書き、同じ表を PR に貼る。A6（修飾の読み方）・A7（テスト用ホストはゲート外）・A8（`Unblock-File`）・C ランタイムの静的なリンクについては、作り直した決定とその理由を書く。
