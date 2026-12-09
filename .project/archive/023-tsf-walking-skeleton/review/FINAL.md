# Final Review — sekka-fcitx5 M023（windows-sekka M001: tsf-walking-skeleton）

Reviewed HEAD: f082459489f57c645133055e62ca34b0779ef8cd
Overall verdict: pass

<!-- surface の基準（SC2〜SC6）は INTENT C2 により作者の手確認の記録で証明する。レビュアーは walkthrough を自分では行えず、PR #24 の作者のコメント（承認 7521401364、現行の記録 7549793450、前の記録 7521521714、gh api で読んだ）、オーケストレーターが中継した作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-3.md・author-evidence-2.md）、Reviewed HEAD の CI run 48270830711 のログ、project Verify の記録（verify-ledger.jsonl の f082459、exit 0）で判定した。SC2〜SC5 の行は c46e513 のバイナリで確かめたもので、c46e513..f082459 の製品の差分は `git diff --stat c46e513 f082459 -- ':!.project'` で windows-sekka/tip/src/start_policy.rs・windows-sekka/tip/src/launch.rs（doc コメントだけ）・windows-sekka/docs/manual-check.md（行 E7）の3ファイルだけで、登録・キーの収集・写像・サーバの経路に触れない（final-gap-2 も同じ結論）。SC6-1〜SC6-3 と E7 は f082459 のバイナリそのもので取り直した。evidence-manifest は T001〜T012 がすべて done で ledger か log-only（棄却・欠落なし）、project は ledger。gap 1〜4 はどれも pass。 -->

## Success criteria

### SC1 — 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。

- **Verdict**: met
- **Check**: `git log --reverse --format='%h %s' 95da0edee163d3b5587f75db851a2e44dec2bf76..HEAD -- .specify/memory/constitution.md windows-sekka`、`grep -nE 'Version..: 6|候補ウィンドウは自前|ゲート . libsekka . fcitx5' .specify/memory/constitution.md`、`grep -n T001 .project/research/DOCS-AUDIT.md`、`gh api repos/YuSabo90002/sekka-workspace/issues/comments/7521401364 --jq '.user.login,.created_at,.body'`、`gh pr view 24 --repo YuSabo90002/sekka-workspace --json headRefOid,baseRefName,state`
- **Observed**: コミットの順は e6cf4f8（T001: 憲章 6.2.0）が最初で、次が 36a3dfb（T004: windows-sekka の新設）。憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にある（E1 は criterion SC1）。憲章は `**Version**: 6.2.0`（constitution.md:359）、品質ゲートの表の見出しが `| ゲート | libsekka | fcitx5-sekka | windows-sekka |`（:327）、自前の候補ウィンドウの条件付きの許可（:225「候補ウィンドウは自前で描いてよい（MAY）。ただし、MicrosoftのIME要件に…」）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned は T001（DOCS-AUDIT.md:643,645,646）。PR #24（base master、state OPEN、headRefOid f082459489f57c645133055e62ca34b0779ef8cd、憲章のコミットを含む）に作者 YuSabo90002 のコメント 7521401364（2026-12-08T15:14:37Z）「憲章 6.2.0 の改訂（e6cf4f8、T007 の 9ee397c で例外の列挙を追記）を、唯一のメンテナとして承認する。」がある（INTENT C2、N4 は criterion SC1）。c46e513..f082459 で `.specify` の差分は無い。
- **Reference**: .specify/memory/constitution.md:225,327,359、.project/research/DOCS-AUDIT.md:643-646、https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521401364
- **Finding**: none
- **Fix direction**: none

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Windows の入力方式の一覧
- **Check**: Walkthrough（Windows の入力方式の一覧、準備 1〜5 と行 SC2-1・SC2-2・E2・N5・SC2-3）を作者が c46e513 の CI artifact（run 48082928891 の `windows-sekka-x64`）で行い、f082459 の artifact（run 48270830711）でも準備 4・5（置き換え・`Unblock-File`・`regsvr32`）をやり直した。記録は PR #24 のコメント 7549793450。レビュアーはそのコメントを `gh api repos/YuSabo90002/sekka-workspace/issues/comments/7549793450 --jq .body` で読み、N5 のコード側を `grep -nE 'ActivateProfile|SetDefault|EnableLanguageProfile|RegisterProfile|RegisterCategory|UnregisterProfile' windows-sekka/tip/src/register.rs` で確かめた
- **Observed**: 記録の欄: 日付 2026-12-08〜2026-12-09、ビルド番号 25H2（OS ビルド 26200.8037）、artifact の run 48270830711（commit f082459、SC2〜SC5 は run 48082928891 の c46e513）、VC++ 再頒布可能パッケージが入っていないことを設定のアプリの一覧で確認。行 SC2-1 合・SC2-2 合・SC2-3 合（設定と Win+Space の一覧に Sekka が出て選べ、`/u` で消えた。author-evidence-2.md）。E2（held-out、`windows-sekka/docs/manual-check.md::E2`）合: `regsvr32` 2回でも Sekka は1つ、未登録の `/u` は一覧と他の IME を変えない。N5（judgment）合: 登録の前後で既定の入力方式と Microsoft IME が変わらない。コードでも `DllRegisterServer` は `RegisterProfile`（register.rs:52）と `RegisterCategory`（:70）だけ、削除は `UnregisterProfile`（:92）で、`ActivateProfile`・既定の入力方式を設定する呼び出しは無い。N5 の Detail（既定や他のプロファイルに触れない）に照らして満たす。登録のコード（register.rs）は c46e513..f082459 で変わっていない。gap 3（pass）のとおり f082459 の artifact は C ランタイムを import せず、`DllRegisterServer` などを export する。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:100-105、windows-sekka/tip/src/register.rs:52,70,92、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md
- **Finding**: none
- **Fix direction**: none

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC3-1〜SC3-4）を作者が c46e513 の artifact で行い、PR #24 のコメント 7549793450 に記録した。held-out の E3・E4 は project Verify の記録（verify-ledger.jsonl の f082459 の stdout）と CI run 48270830711 のログ（`gh run view 48270830711 --repo YuSabo90002/sekka-workspace --log`）を読み、N1 は `grep -rnE 'println!|eprintln!|print!|dbg!|log::|tracing|std::fs|File::create|OpenOptions|TcpStream|UdpSocket|reqwest|OutputDebugString|create_dir_all|remove_dir' windows-sekka/tip/src windows-sekka/server/src windows-sekka/protocol/src` で確かめた
- **Observed**: 記録の行 SC3-1〜SC3-4 が合（作者の観察: メモ帳で `kanji`/`Kanji`/`kanJi`/`KAnji` + Ctrl-J、Enter → かんじ/漢字/感じ/漢字 が確定し改行1つ）。日付・ビルド番号は SC2 と同じ記録欄。f082459 の artifact でも SC6-3 で `Kanji` + Ctrl-J が 漢字 になった（author-evidence-3.md）。E3（held-out、`windows-sekka/tip/src/cursor.rs::e3_`）: project Verify（f082459）で `cursor::tests::e3_a_surrogate_pair_moves_the_cursor_two_units ... ok` ほか e3_ 5件 ok。E4（held-out、`windows-sekka/tip/tests/client.rs::e4_`）: project Verify で `e4_key_table_in_process ... ok`・`e4_empty_preedit_ctrl_j_and_enter_pass_in_process ... ok`、Windows の CI（run 48270830711）で `pipe::e4_key_table_over_the_pipe ... ok`・`pipe::e4_empty_preedit_ctrl_j_and_enter_pass_over_the_pipe ... ok`。N1（judgment）: 一致は server/main.rs:38 の Windows 以外での `eprintln!("sekka-server runs on Windows only")`（打鍵を含まない）と、server/owner.rs:289 のユーザー辞書のフォルダの `create_dir_all`（ユーザー辞書の書き込みの準備）と owner.rs:311-328 のテストのフォルダの片付けだけで、TIP（tip/src）には出力もファイル操作も無く、打鍵や文字列を書き出すログ・ファイル・ネットワークは無い。N1 の Detail（パイプとユーザー辞書の学習の書き込みだけ）を満たす。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md、windows-sekka/server/src/main.rs:38、windows-sekka/server/src/owner.rs:289
- **Finding**: none
- **Fix direction**: none

### SC4 — 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境の Edge
- **Check**: Walkthrough（Win11 仮想環境の Edge、行 SC4-1〜SC4-8）を作者が c46e513 の artifact で行い、PR #24 のコメント 7549793450 に記録した。レビュアーはそのコメントを読んだ
- **Observed**: 行 SC4-1〜SC4-4（アドレスバー: 4つの打鍵 + Ctrl-J がかんじ・漢字・感じ・漢字になり、Enter で確定してから移動が起きる。E5 は criterion SC3 の順序を Edge に当てたもの）と SC4-5〜SC4-8（`data:text/html,<textarea autofocus></textarea>` のテキスト欄: 同じ4つが確定し改行1つ）がどれも合。日付・ビルド番号は同じ記録欄。この経路は c46e513..f082459 で変わっていない（final-gap-2）。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:110-117、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md
- **Finding**: none
- **Fix direction**: none

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC5-1・E7・SC5-3・SC5-4、Edge の分 SC5-2）を作者が行い（SC5-1〜SC5-4 は c46e513、E7 は f082459 の artifact で T012 が直した行に対して）、PR #24 のコメント 7549793450 に記録した。レビュアーはそのコメントと、手順書の行 E7（`sed -n 120,128p windows-sekka/docs/manual-check.md`）と INTENT.md の E7 の Detail（訂正 C4）を読み比べた
- **Observed**: SC5-1（メモ帳で `Kanji` + Ctrl-J の後の Tab: 漢字 が確定してから Tab）・SC5-2（Edge のテキスト欄で同じ）・SC5-3・SC5-4（プリエディットが無いときの Ctrl-S・Alt-F がメモ帳・Edge に Sekka を使わないときと同じに届く）がどれも合。E6 と N7 は criterion SC5 で、この観察で満たす。E7（held-out、`windows-sekka/docs/manual-check.md::E7`）: 手順書の行 E7（manual-check.md:124）は今「メモ帳で `aiu` に続けて間を置かずに Tab を押す…Ctrl-J は押さない（押さないので `aiu` はローマ字のまま確定する）」→ 期待「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」で、INTENT の E7 の Detail（C4）と一致する。記録の E7 は「合」、備考「aiu が確定してから Tab が入った（順序は正しい）。Ctrl-J を押さないのでローマ字のまま確定する。手順書の期待は T012 で直した」で、書かれた期待のとおりの観察。前回の final review の SC5 の unverifiable（期待の文の誤り）はこれで解消した。PLAN の Surface contract の walkthrough の行 E7 の文「あいう の後に Tab」は、PLAN の Wave 6 の Goal のとおり INTENT の E7（C4）と手順書の行 E7 に置き換わる。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:120-124、.project/intent/INTENT.md の Edge coverage E7、.project/tasks/T012-manual-check-e7-expectation.md、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-3.md
- **Finding**: none
- **Fix direction**: none

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC6-1〜SC6-3）を作者が f082459 の artifact（run 48270830711）で取り直し、PR #24 のコメント 7549793450 に記録した。レビュアーはそのコメント、author-evidence-3.md、`cat -n windows-sekka/tip/src/start_policy.rs`、`grep -n 'may_start_server\|elevat' windows-sekka/tip/src/launch.rs`、project Verify の記録（f082459）と CI run 48270830711 のログを読んだ
- **Observed**: SC6-1 合（`sekka-server.exe` を止めてメモ帳で `kanji` → 英字 `kanji` がそのまま入り固まらない）。SC6-2 合（「辞書サーバにつながりません」の知らせが約5秒、フォーカスはメモ帳のまま。N3 は criterion SC6、憲章 III の Windows のエラーの伝え方に合う）。SC6-3 合: 「UAC が切れて High で動くメモ帳から、サーバが自動で起きて変換できた。c46e513 では起きなかった…E11 を訂正し、T011 で直した」。作者のチャットの返答「手確認 合（SC6-1〜SC6-3・E7）」。起動判定は `may_start_server(integrity_rid, is_app_container) = !is_app_container && integrity_rid >= MEDIUM_RID`（start_policy.rs:32-34）で、INTENT の E11（C3: AppContainer でなく Medium 以上、昇格した High も含む）と一致する。held-out の自動テストはどれも緑: E8（`client.rs::e8_`）`e8_slow_server_key_passes_in_process ... ok`（project Verify・CI）・`pipe::e8_slow_server_key_passes_over_the_pipe ... ok`（CI）、E9（`client.rs::e9_`）`e9_server_lost_commits_the_preedit_in_process ... ok`・`pipe::e9_server_lost_commits_the_preedit_over_the_pipe ... ok`、E10（`client.rs::e10_`）`pipe::e10_two_tips_starting_the_server_at_once_share_one ... ok`（CI run 48270830711 の `windows-sekka (Rust, Windows)`）、E11（`start_policy.rs::e11_`）project Verify（f082459）で `e11_a_high_tip_starts_the_server`・`e11_a_medium_tip_starts_the_server`・`e11_an_app_container_tip_does_not_at_any_level`・`e11_low_and_untrusted_tips_do_not`・`e11_one_start_per_interval`・`e11_system_and_above_tips_start_the_server` の6件 ok。High が起こしたサーバに後の Medium・AppContainer の TIP が同じユーザー辞書でつながることは gap 4（pass）が確かめた。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-3.md、windows-sekka/tip/src/start_policy.rs:32-34、windows-sekka/tip/src/launch.rs:39-41、windows-sekka/docs/manual-check.md:125-127、.project/intent/INTENT.md の Edge coverage E11、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-4.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711
- **Finding**: none
- **Fix direction**: none

### SC7 — `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。

- **Verdict**: met
- **Check**: project Verify の記録（/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl の f082459、final-gap-1.md、exit 0）と `gh run view 48270830711 --repo YuSabo90002/sekka-workspace --log` の `libsekka (Rust, Windows)` ジョブ
- **Observed**: Linux（project Verify、f082459）: `capi::tests::query_matches_production_for_every_key_in_every_state ... ok`、`query_matches_production_before_and_after_the_d12_flush ... ok`、`windows_key_map_vk_0x21_to_0x2e_never_become_symbols ... ok`、`test result: ok. 607 passed; 0 failed; 1 ignored`。Windows（run 48270830711、headSha f082459489f57c645133055e62ca34b0779ef8cd、`libsekka (Rust, Windows)`: success）: 同じテストが ok、`test result: ok. 608 passed; 0 failed; 1 ignored`。E12（VK 0x21〜0x2E）・E13（全キーと全状態、D-12 の flush の前後）・N8（問い合わせが状態を変えない）はどれも criterion SC7 で、上のテストが縛る。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711
- **Finding**: none
- **Fix direction**: none

### SC8 — ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。

- **Verdict**: met
- **Check**: `gh run view 48270830711 --repo YuSabo90002/sekka-workspace --json headSha,conclusion,jobs` と `--log`、`grep -n 'D:P' windows-sekka/protocol/src/lib.rs`、`grep -n pipe_sddl windows-sekka/server/src/pipe_server.rs`
- **Observed**: run 48270830711（headSha f082459489f57c645133055e62ca34b0779ef8cd、conclusion success）で `libsekka (Rust, Windows)`: success、`windows-sekka (Rust, Windows)`: success（`windows-sekka TSF test host (spike, not a gate)` の failure は `continue-on-error` の記録専用で、run 全体は success、A7）。打鍵表: `pipe::keystroke_table_over_the_pipe ... ok`。AppContainer: `appcontainer_client_reaches_the_server ... ok`（`[SPIKE] child-token appcontainer=true integrity=0x1000`）。`[patch]`: `sekka comes from D:\a\sekka-workspace\sekka-workspace\libsekka\Cargo.toml`。windows-sekka のテストの `test result` はどれも `0 failed`。E14（held-out、`windows-sekka/server/tests/sessions.rs::e14_`）: `e14_connections_stay_apart_in_process ... ok`・`pipe::e14_connections_stay_apart_over_the_pipe ... ok`（project Verify でも in_process が ok）。N2（judgment）: `pipe_sddl` は `D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;{user_sid})(A;;GRGW;;;AC)S:(ML;;NW;;;LW)`（protocol/src/lib.rs:215）で SY・BA・利用者 SID・AC と Low の必須ラベルだけ、BU・WD・AU を含まない。サーバはこの SDDL でパイプを作る（server/src/pipe_server.rs:70）。N2 の Detail を満たす。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711、windows-sekka/protocol/src/lib.rs:215、windows-sekka/server/src/pipe_server.rs:8,70
- **Finding**: none
- **Fix direction**: none

### SC9 — Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。

- **Verdict**: met
- **Check**: `gh run view 48270830711 --repo YuSabo90002/sekka-workspace --json headSha,conclusion,jobs` と project Verify の記録（final-gap-1.md、末尾の `git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- e2e fcitx5-sekka` を含む）
- **Observed**: run 48270830711 で `libsekka (Rust)`・`fcitx5-sekka (C++)`・`e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)`・`tools tests (mirror.sh, commitlint)`・`Commit Message Lint` がどれも success。project Verify は f082459 で pass（exit 0）で、`e2e/`・`fcitx5-sekka/` に base からの差分が無いことも確かめている（N9 は criterion SC9）。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（f082459）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48270830711
- **Finding**: none
- **Fix direction**: none

### SC10 — この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。

- **Verdict**: met
- **Check**: `gh api repos/YuSabo90002/sekka-workspace/issues/comments/7549793450 --jq .body`（「前提の記録」の表）と、手順書の前提の表の行の定義（`sed -n 150,170p windows-sekka/docs/manual-check.md`）を読み比べた
- **Observed**: PR #24 のコメント 7549793450 に A1〜A9 の結果・根拠・作り直した決定と理由がある。A1 libsekka の Windows のテスト: 成り立つ（run 47928555286・48082928891）。A2 メモ帳と Edge での読み込み: 成り立つ。A3 パイプと AppContainer・`[patch]`: 成り立つ。A4 子のトークン: `[SPIKE] child-token appcontainer=true integrity=0x1000`。A5 素通しと順序: 成り立つ（SC3・SC5-1・SC5-2・E7）。A6 Ctrl・Alt のキー: 一部、作り直し「キーの状態の集め方を `GetKeyState` に替えた（T009）。`GetKeyboardState` はキーシンクの中で Ctrl を反映していなかったため」。A7 TSF のテスト用ホスト: 崩れた・ゲートに入れない（`summary ok=0 fail=5`、`ActivateProfile 0x80004005` で 0/8）、決定はもとから `continue-on-error` の記録だけ。A8 Defender・SmartScreen: 共有フォルダからの exe は SmartScreen に止められ `Unblock-File` で解消、`regsvr32` には警告なし、作り直し「C ランタイムを静的にリンクした（T010）。新しい Windows に再頒布パッケージが無いため」。A9 修飾の読み取り: 一部、T009 で `GetKeyState` に替えた。SC10 の列挙の8項目すべてと、作り直した決定（T009・T010）の理由が PR の記録に残っている（N10 は criterion SC10）。E11 を作り直した理由（UAC の切れた環境で High の TIP がサーバを起こさなかった、作者の決定「1」、T011）も同じコメントの SC6-3 の備考に残っている。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7549793450、windows-sekka/docs/manual-check.md:154-164
- **Finding**: none
- **Fix direction**: none
