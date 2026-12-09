# Final Review — sekka-fcitx5 M023（windows-sekka M001: tsf-walking-skeleton）

Reviewed HEAD: c46e51396da34024643d86868ad792d98e0781b1
Overall verdict: blocked

<!-- surface の基準（SC2〜SC6）は INTENT C2 により作者の手確認の記録で証明する。レビュアーは walkthrough を自分では行えず、PR #24 の作者のコメント（承認 7521401364、記録 7521521714、gh pr view 24 --json comments で読んだ）、オーケストレーターが中継した作者の観察（/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md）、Reviewed HEAD の CI run 48082928891 のログ、project Verify の記録（verify-ledger.jsonl の c46e513）で判定した。gap 1・2・3 はどれも pass で、ここの blocked はそれらのリスクの外の SC5（E7 の期待の誤り）と SC6（SC6-3 否）による。 -->

## Success criteria

### SC1 — 改訂した憲章 6.2.0 が milestone の PR に入り、windows-sekka の列を持つ品質ゲートの表と自前の候補ウィンドウの条件付きの許可を含み、DOCS-AUDIT #1・#3・#4 が直っている。PR の履歴で憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にあり、改訂へのメンテナ全員の承認が PR に記録されている（メンテナは作者ひとりなので、作者が PR のコメントに承認を書く）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned が埋まる。

- **Verdict**: met
- **Check**: `git log --reverse --format='%h %s' 95da0edee163d3b5587f75db851a2e44dec2bf76..HEAD -- .specify/memory/constitution.md windows-sekka`、`grep -nE 'Version..: 6|候補ウィンドウは自前|ゲート . libsekka . fcitx5' .specify/memory/constitution.md`、`grep -n T001 .project/research/DOCS-AUDIT.md`、`gh pr view 24 --repo YuSabo90002/sekka-workspace --json comments,headRefOid,baseRefName`
- **Observed**: コミットの順は e6cf4f8（T001: 憲章 6.2.0）が最初で、次が 36a3dfb（T004: windows-sekka の新設）。憲章のコミットが `windows-sekka/` に触れる最初のコミットより前にある（E1 は criterion SC1）。憲章は `**Version**: 6.2.0`（constitution.md:359）、品質ゲートの表の見出しが `| ゲート | libsekka | fcitx5-sekka | windows-sekka |`（:327）、自前の候補ウィンドウの条件付きの許可（:225「候補ウィンドウは自前で描いてよい（MAY）。ただし…」）。DOCS-AUDIT の User rulings の #1・#3・#4 の Planned は T001（DOCS-AUDIT.md:643,645,646）。PR #24（base master、headRefOid c46e51396da34024643d86868ad792d98e0781b1、憲章のコミットを含む）に作者 YuSabo90002 のコメント 7521401364（2026-12-08T15:14:37Z）「憲章 6.2.0 の改訂（e6cf4f8、T007 の 9ee397c で例外の列挙を追記）を、唯一のメンテナとして承認する。」がある（INTENT C2、N4 は criterion SC1）。
- **Reference**: .specify/memory/constitution.md:225,327,359、.project/research/DOCS-AUDIT.md:643-646、https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521401364
- **Finding**: none
- **Fix direction**: none

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Windows の入力方式の一覧
- **Check**: Walkthrough（Windows の入力方式の一覧、準備 1〜5 と行 SC2-1・SC2-2・E2・N5・SC2-3）を作者が Reviewed HEAD の CI artifact（run 48082928891 の `windows-sekka-x64`）で行い、記録を PR #24 のコメント 7521521714 に貼った。レビュアーはそのコメントを `gh pr view 24 --json comments` で読み、N5 のコード側を `grep -nE 'ActivateProfile|SetDefault|EnableLanguageProfile|RegisterProfile|RegisterCategory|UnregisterProfile' windows-sekka/tip/src/register.rs` で確かめた
- **Observed**: 記録の欄: 日付 2026-12-08〜2026-12-09、ビルド番号 25H2（OS ビルド 26200.8037）、artifact の run 48082928891（commit c46e513）、VC++ 再頒布可能パッケージが入っていないことを設定のアプリの一覧で確認。行 SC2-1 合・SC2-2 合・SC2-3 合（設定と Win+Space の一覧に Sekka が出て選べ、`/u` で消えた）。E2（held-out、`windows-sekka/docs/manual-check.md::E2`）合: `regsvr32` 2回でも Sekka は1つ、未登録の `/u` は一覧と他の IME を変えない。N5（judgment）合: 登録の前後で既定の入力方式と Microsoft IME が変わらない。コードでも `DllRegisterServer` は `RegisterProfile`（register.rs:52）と `RegisterCategory`（:70）だけ、削除は `UnregisterProfile`（:92）で、`ActivateProfile`・既定の入力方式を設定する呼び出しは無い。N5 の Detail（既定や他のプロファイルに触れない）に照らして満たす。gap 3（pass）のとおり artifact は C ランタイムを import しない。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、windows-sekka/docs/manual-check.md:100-105、windows-sekka/tip/src/register.rs:52,70,92、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-3.md
- **Finding**: none
- **Fix direction**: none

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC3-1〜SC3-4）を作者が c46e513 の artifact で行い、PR #24 のコメント 7521521714 に記録した。held-out の E3・E4 は project Verify の記録（verify-ledger.jsonl の c46e513）と CI run 48082928891 のログを読み、N1 は `grep -rnE 'println!|eprintln!|print!|dbg!|log::|tracing|std::fs|File::create|OpenOptions|TcpStream|UdpSocket|reqwest|OutputDebugString' windows-sekka/tip/src windows-sekka/server/src windows-sekka/protocol/src` で確かめた
- **Observed**: 記録の行 SC3-1〜SC3-4 が合（作者の観察: メモ帳で `kanji`/`Kanji`/`kanJi`/`KAnji` + Ctrl-J、Enter → かんじ/漢字/感じ/漢字 が確定し改行1つ）。日付・ビルド番号は SC2 と同じ記録欄。E3（held-out、`windows-sekka/tip/src/cursor.rs::e3_`）: project Verify で `cursor::tests::e3_a_surrogate_pair_moves_the_cursor_two_units ... ok` ほか e3_ 5件 ok。E4（held-out、`windows-sekka/tip/tests/client.rs::e4_`）: project Verify で `e4_key_table_in_process ... ok`・`e4_empty_preedit_ctrl_j_and_enter_pass_in_process ... ok`、Windows の CI で `pipe::e4_key_table_over_the_pipe ... ok`・`pipe::e4_empty_preedit_ctrl_j_and_enter_pass_over_the_pipe ... ok`。N1（judgment）: 一致は server/main.rs:38 の Windows 以外での `eprintln!("sekka-server runs on Windows only")`（打鍵を含まない）と、server/owner.rs:289 のユーザー辞書のフォルダの `create_dir_all`（ユーザー辞書の書き込みの準備）と owner.rs:311-328 のテストのフォルダの片付けだけで、TIP（tip/src）には出力もファイル操作も無く、打鍵や文字列を書き出すログ・ファイル・ネットワークは無い。N1 の Detail（パイプとユーザー辞書の学習の書き込みだけ）を満たす。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（c46e513）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48082928891、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-2.md、windows-sekka/server/src/main.rs:38、windows-sekka/server/src/owner.rs:289
- **Finding**: none
- **Fix direction**: none

### SC4 — 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: met
- **Surface**: Win11 仮想環境の Edge
- **Check**: Walkthrough（Win11 仮想環境の Edge、行 SC4-1〜SC4-8）を作者が c46e513 の artifact で行い、PR #24 のコメント 7521521714 に記録した。レビュアーはそのコメントを読んだ
- **Observed**: 行 SC4-1〜SC4-4（アドレスバー: 4つの打鍵 + Ctrl-J がかんじ・漢字・感じ・漢字になり、Enter で確定してから移動が起きる。E5 は criterion SC3 の順序を Edge に当てたもの）と SC4-5〜SC4-8（`data:text/html,<textarea autofocus></textarea>` のテキスト欄: 同じ4つが確定し改行1つ）がどれも合。日付・ビルド番号は同じ記録欄。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、windows-sekka/docs/manual-check.md:110-117
- **Finding**: none
- **Fix direction**: none

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: unverifiable
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC5-1・E7・SC5-3・SC5-4、Edge の分 SC5-2）を作者が c46e513 の artifact で行い、PR #24 のコメント 7521521714 に記録した。レビュアーはそのコメントと、手順書の行 E7 の期待（`sed -n 100,135p windows-sekka/docs/manual-check.md`）と INTENT.md の E7 の Detail を読み比べた
- **Observed**: SC5-1（メモ帳で `Kanji` + Ctrl-J の後の Tab: 漢字 が確定してから Tab）・SC5-2（Edge のテキスト欄で同じ）・SC5-3・SC5-4（プリエディットが無いときの Ctrl-S・Alt-F がメモ帳・Edge に Sekka を使わないときと同じに届く。前回 1917fe2 では Ctrl-S が `s` になった）がどれも合。E6 と N7 は criterion SC5 で、この観察で満たす。E7（held-out、`windows-sekka/docs/manual-check.md::E7`）は記録上「合」だが、備考は「aiu が確定してから Tab が入った（順序は正しい）。手順書の期待「あいう」は誤り」。手順書の行 E7 の期待（manual-check.md:124）は「あいう の後に Tab が入り、順序が入れ替わらない（Tab が あいう より前に入らない）」、INTENT の E7 の Detail も「あいう の後に Tab が入り順序が入れ替わらない」で、観察された `aiu` と食い違う。libsekka は Ctrl-J を押さない限りローマ字のまま確定する（オーケストレーターが C ABI で a,i,u → preedit "aiu"、Tab → handled=1, forward=1, commit "aiu" を確認、author-evidence-2.md 項目 5）ので、誤っているのは期待の文で、順序が入れ替わらないという E7 の本体は観察されている。しかし E7 の held-out の確かめは書かれた期待に対して合否をつけるもので、今の記録の「合」は作者が期待を読み替えたうえの判定であり、書かれた E7 の check に対しては判定できない。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、windows-sekka/docs/manual-check.md:120-124、.project/intent/INTENT.md の Edge coverage E7、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md 項目 4・5
- **Finding**: insufficient spec evidence: E7 手順書の行 E7 の期待（と INTENT の E7 の Detail）が「あいう の後に Tab」で、libsekka の実際の動き（Ctrl-J 無しでは `aiu` を確定してから Tab を転送）と食い違うため、作者の観察（`aiu` の後に Tab、順序は正しい）を書かれた E7 の check の合とは判定できない。SC5 のほかの行（SC5-1〜SC5-4、E6、N7）は合。
- **Fix direction**: `windows-sekka/docs/manual-check.md` の行 E7 の期待を「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」に直す（手順の文も「Ctrl-J を押さないので aiu はローマ字のまま確定する」旨を添える）。INTENT の E7 の Detail も、E11 の訂正と同じ define の訂正で同じ意味に直す。直した期待に対して作者が行 E7 の合否を記録欄に書き直し PR に貼る（コメント 7521521714 の観察は直した期待と一致するので、同じ観察の再確認でよい）。

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。

- **Verdict**: not-met
- **Surface**: Win11 仮想環境のメモ帳
- **Check**: Walkthrough（Win11 仮想環境のメモ帳、行 SC6-1〜SC6-3）を作者が c46e513 の artifact で行い、PR #24 のコメント 7521521714 に記録した。レビュアーはそのコメント、author-evidence-2.md 項目 6・7、`cat -n windows-sekka/tip/src/start_policy.rs`、`grep -rn may_start_server windows-sekka/tip/src`、project Verify の記録と CI run 48082928891 のログを読んだ
- **Observed**: SC6-1 合（`sekka-server.exe` を止めてメモ帳で `kanji` → 英字 `kanji` がそのまま入り固まらない）。SC6-2 合（「辞書サーバにつながりません」の知らせが約5秒、フォーカスはメモ帳のまま、打つたびには出ない。N3 は criterion SC6、憲章 III の Windows のエラーの伝え方に合う）。SC6-3 否: 打ち続けても `sekka-server.exe` が起こされず、変換できるようにならない。メモ帳・文字コード表・Edge のどれでも同じ。作者の VM は UAC が切れており（`EnableLUA=0`、普通に開いたアプリも `High Mandatory Level S-1-16-12288`）、TIP の起動判定 `may_start_server`（start_policy.rs:27-29）は `!is_app_container && (MEDIUM_RID..HIGH_RID).contains(&integrity_rid)` で High の TIP には起こさせない（launch.rs:38-40 → tsf/mod.rs:241 → client.rs:236）。これは今の INTENT の E11（起こすのは Medium の TIP だけ）どおりの動きだが、SC6 の「メモ帳から打ち始めるとサーバが起こされ、変換できるようになる」は作者の環境で起きていない。held-out の自動テストはどれも緑: E8（`client.rs::e8_`）`e8_slow_server_key_passes_in_process ... ok`・`pipe::e8_slow_server_key_passes_over_the_pipe ... ok`、E9（`client.rs::e9_`）`e9_server_lost_commits_the_preedit_in_process ... ok`・`pipe::e9_server_lost_commits_the_preedit_over_the_pipe ... ok`、E10（`client.rs::e10_`）`pipe::e10_two_tips_starting_the_server_at_once_share_one ... ok`（CI run 48082928891）、E11（`start_policy.rs::e11_`）`e11_a_medium_tip_starts_the_server`・`e11_a_high_tip_run_as_administrator_does_not` ほか5件 ok（project Verify）。ただし surface の行 SC6-3 が否なので基準は満たさない。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、/tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md 項目 6・7、windows-sekka/tip/src/start_policy.rs:27-29、windows-sekka/tip/src/launch.rs:38-40、windows-sekka/tip/src/client.rs:236、windows-sekka/docs/manual-check.md:126、.project/intent/INTENT.md の Edge coverage E11
- **Finding**: SC6-3 否。UAC が切れた（昇格の種類が既定の）環境では、利用者が普通に開いたアプリの TIP も High で動き、E11 の起動判定がサーバを起こさないため、メモ帳から打ち始めてもサーバが起こされず変換できるようにならない。
- **Fix direction**: 利用者の裁定「(b)」を define の訂正で INTENT の E11 に入れたうえで（このレビューでは適用しない）、TIP の起動判定をトークンの昇格の種類も見る形に直す: `launch.rs` で `GetTokenInformation(TokenElevationType)` を読み、`may_start_server` を「AppContainer でなく、Medium、または High でも昇格の種類が `TokenElevationTypeDefault`」なら起こし、`TokenElevationTypeFull`（管理者として実行）・Low・AppContainer は起こさない形にする。`start_policy.rs` の `e11_` テストに High + Default は起こす・High + Full は起こさないの行を足す。直した artifact で作者が UAC の切れた VM で SC6-1〜SC6-3 を取り直し、記録欄に書いて PR に貼る。

### SC7 — `capi.rs` の単体テストが、問い合わせ関数と本番の結果の一致と、キーの写像の表を確かめ、Linux と Windows の `cargo test` で緑。

- **Verdict**: met
- **Check**: project Verify の記録（/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl の c46e513、final-gap-1.md、exit 0）と `gh run view 48082928891 --repo YuSabo90002/sekka-workspace --log` の `libsekka (Rust, Windows)` ジョブ
- **Observed**: Linux（project Verify）: `capi::tests::query_matches_production_for_every_key_in_every_state ... ok`、`query_matches_production_before_and_after_the_d12_flush ... ok`、`windows_key_map_vk_0x21_to_0x2e_never_become_symbols ... ok`、`test result: ok. 607 passed; 0 failed; 1 ignored`。Windows（run 48082928891、headSha c46e51396da34024643d86868ad792d98e0781b1、`libsekka (Rust, Windows)`: success）: 同じ3件が ok、`test result: ok. 608 passed; 0 failed; 1 ignored`。E12（VK 0x21〜0x2E）・E13（全キーと全状態、D-12 の flush の前後）・N8（問い合わせが状態を変えない）はどれも criterion SC7 で、上のテストが縛る。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（c46e513）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48082928891
- **Finding**: none
- **Fix direction**: none

### SC8 — ルート CI に libsekka の Windows のジョブと windows-sekka の Windows のジョブ（打鍵表を流すサーバの統合テストと、AppContainer の中のクライアントからの接続を含む）が加わって緑で、windows-sekka が `[patch]` で手元の libsekka を使ってビルドされている。

- **Verdict**: met
- **Check**: `gh run view 48082928891 --repo YuSabo90002/sekka-workspace --json headSha,conclusion,jobs` と `--log`、`grep -n 'D:P' windows-sekka/protocol/src/lib.rs`、`grep -n pipe_sddl windows-sekka/server/src/pipe_server.rs`
- **Observed**: run 48082928891（headSha c46e51396da34024643d86868ad792d98e0781b1）で `libsekka (Rust, Windows)`: success、`windows-sekka (Rust, Windows)`: success（`windows-sekka TSF test host (spike, not a gate)` の failure は `continue-on-error` の記録専用で、run 全体は success）。打鍵表: `pipe::keystroke_table_over_the_pipe ... ok`。AppContainer: `appcontainer_client_reaches_the_server ... ok`（`[SPIKE] child-token appcontainer=true integrity=0x1000`）。`[patch]`: `sekka comes from D:\a\sekka-workspace\sekka-workspace\libsekka\Cargo.toml`。E14（held-out、`windows-sekka/server/tests/sessions.rs::e14_`）: `e14_connections_stay_apart_in_process ... ok`・`pipe::e14_connections_stay_apart_over_the_pipe ... ok`（project Verify でも in_process が ok）。N2（judgment）: `pipe_sddl` は `D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;{user_sid})(A;;GRGW;;;AC)S:(ML;;NW;;;LW)`（protocol/src/lib.rs:215）で SY・BA・利用者 SID・AC と Low の必須ラベルだけ、BU・WD・AU を含まない。サーバはこの SDDL でパイプを作る（server/src/pipe_server.rs:70）。N2 の Detail を満たす。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48082928891、windows-sekka/protocol/src/lib.rs:215、windows-sekka/server/src/pipe_server.rs:8,70
- **Finding**: none
- **Fix direction**: none

### SC9 — Linux の既存の CI のジョブ（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）が緑のままで、`e2e/` と fcitx5-sekka のテストの期待値を書き換えていない。

- **Verdict**: met
- **Check**: `gh run view 48082928891 --repo YuSabo90002/sekka-workspace --json headSha,conclusion,jobs` と project Verify の記録（final-gap-1.md、末尾の `git diff --quiet 205d4f2132ba1142179e1cbd3caf41fa39fad7ad -- e2e fcitx5-sekka` を含む）
- **Observed**: run 48082928891 で `libsekka (Rust)`・`fcitx5-sekka (C++)`・`e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)`・`tools tests (mirror.sh, commitlint)`・`Commit Message Lint` がどれも success。project Verify は c46e513 で pass（exit 0）で、`e2e/`・`fcitx5-sekka/` に base からの差分が無いことも確かめている（N9 は criterion SC9）。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（c46e513）、https://github.com/YuSabo90002/sekka-workspace/actions/runs/48082928891
- **Finding**: none
- **Fix direction**: none

### SC10 — この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。

- **Verdict**: met
- **Check**: `gh pr view 24 --repo YuSabo90002/sekka-workspace --json comments`（コメント 7521521714 の「前提の記録」の表）と、手順書の前提の表の行の定義（`sed -n 150,170p windows-sekka/docs/manual-check.md`）を読み比べた
- **Observed**: PR #24 のコメント 7521521714 に A1〜A9 の結果・根拠・作り直した決定と理由がある。A1 libsekka の Windows のテスト: 成り立つ（run 47928555286・48082928891）。A2 メモ帳と Edge での読み込み: 成り立つ。A3 パイプと AppContainer・`[patch]`: 成り立つ。A4 子のトークン: `[SPIKE] child-token appcontainer=true integrity=0x1000`。A5 素通しと順序: 成り立つ。A6 Ctrl・Alt のキー: 一部、作り直し「キーの状態の集め方を `GetKeyState` に替えた（T009）。`GetKeyboardState` はキーシンクの中で Ctrl を反映していなかったため」。A7 TSF のテスト用ホスト: 崩れた・ゲートに入れない（`summary ok=0 fail=5`、`ActivateProfile 0x80004005` で 0/8）、決定はもとから `continue-on-error` の記録だけ。A8 Defender・SmartScreen: 共有フォルダからの exe は SmartScreen に止められ `Unblock-File` で解消、`regsvr32` には警告なし、作り直し「C ランタイムを静的にリンクした（T010）。新しい Windows に再頒布パッケージが無いため」。A9 修飾の読み取り: 一部、T009 で `GetKeyState` に替えた。SC10 の列挙の8項目すべてと、作り直した決定（T009・T010）の理由が PR の記録に残っている（N10 は criterion SC10）。SC6-3 で見つかった E11 の前提も同じコメントの SC6-3 の備考に理由とともに残っている。
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714、windows-sekka/docs/manual-check.md:154-164
- **Finding**: none
- **Fix direction**: none
