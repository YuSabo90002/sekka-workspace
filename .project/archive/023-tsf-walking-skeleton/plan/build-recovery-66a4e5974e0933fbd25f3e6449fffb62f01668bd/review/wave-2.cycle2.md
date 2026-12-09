# Review — wave 2, cycle 2

Wave verdict: pass
Cycle: 2
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product（verify sidecar at review base a52dffc448315a32d5ac9246f48f537dffd2b53f、read-only）。Re-review after a proven repair: receipt `/tmp/claude-1000/s/222339128926/scratchpad/repair-T008.json`（`review_findings.py repair-evidence`、status ok、groups sc6・t005_ac5・t005_interface_contract、earlier/later repairs なし）。修理 T008 の landing 1c790a11bff44b69473de1b8ab926f23f6e2a3c9 の親は receipt と task file の base 747ff00d4ead6bccacd0196d2283eeff1a1ca7de と一致。`git diff 7cd09fb 747ff00 -- windows-sekka` は空なので、修理の base の製品は T005 の landing の製品と同じで、`747ff00..a52dffc` の `windows-sekka` の差分は修理の patch（`windows-sekka/tip/src/tsf/mod.rs`・`windows-sekka/tip/tests/client.rs`）だけ。Verify の証拠は T008 の `## Log` の orchestrator の記録と receipt の `verification`（verify-ledger、result pass、exit 0、evidence `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M023/29bb63b9fddd5577629be2cbb1d8aece4bbad02e/T008/manual-2026-12-07T224019+0000/verify.json`。T005 の Verify と同じコマンドで、stdout に `client.rs` の 9 本 pass、`a_down_server_is_told_at_the_first_passed_key ... ok` を含む）。T004 の regression Verify も pass（T008 Log）。再実行していない。T007 は修理の影響を受けないので cycle 1 の証拠をそのまま使う。

## T005 — x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・時間切れと切断の素通しと知らせ）と仮想環境の手確認の手順書を作る: pass

- ✅ T005/AC1 — `windows-sekka/tip/src/register.rs:42-73` の `register` は COM のクラスのキー（`HKLM\SOFTWARE\Classes\CLSID\{CLSID}`＋`InprocServer32`、ThreadingModel Apartment）と `RegisterProfile`（`LANGID_JAPANESE`=0x0411、`GUID_PROFILE`、icon file 空・index 0、enabled true）とカテゴリ3つだけ。`unregister`（:77-115）は同じものだけを消し、未登録の `/u` は `ERROR_FILE_NOT_FOUND` を失敗で返す（:134-142）。Verify の `grep -rnE 'ActivateProfile|SetDefaultLanguageProfile|InstallLayoutOrTip'` が空で exit 0。手順書 `windows-sekka/docs/manual-check.md` に `SC2-1`・`SC2-2`・`SC2-3`・`E2`・`N5` の行があり、`E2` の行の期待は AC の文言どおり。
- ✅ T005/AC2 — `tests/client.rs:215-246`（`key_table`、`e4_key_table_in_process` で実行）が4行の打鍵表で Ctrl-J のプリエディット かんじ・漢字・感じ・漢字、Enter で test 段 TRUE・本番段 eaten FALSE・`doc.text == "{語}⏎"` を確かめる。E3: `src/cursor.rs:29-69` の `e3_` 5本（`𠮟` で2単位）。E4: `tests/client.rs:250-286`（`e4_empty_preedit_ctrl_j_and_enter_pass_in_process`）が素のサーバの `Output::default()` と TIP の素通しを比べる。Verify の `cargo test -p sekka-tip -- --list` で `e3_`・`e4_` の存在確認と `cargo test --workspace` が exit 0。N1: Verify の `OutputDebugString|println!|eprintln!|dbg!|std::fs|TcpStream|UdpSocket` の grep が `tip/src` で空。手順書に `SC3-1`〜`SC3-4` の行。
- ✅ T005/AC3 — 手順書に `SC4-1`〜`SC4-4`（アドレスバー、確定の後に移動）と `SC4-5`〜`SC4-8`（`data:text/html,...` のテキスト欄、確定の後に改行）の行があり、打鍵は SC3 と同じ4つ。
- ✅ T005/AC4 — `src/client.rs:202-218` で test 段は `Verdict::Eat | Verdict::CommitThenForward` なら true、`:239-246` で本番段の eaten は `output.eaten && !output.forward`、`src/tsf/mod.rs:145-161` が edit（確定）を書いた後に eaten を返す。`commit_then_forward_tab_comes_after_the_word`（`tests/client.rs:389-405`）が `漢字⇥` の順を確かめる。手順書に `SC5-1`〜`SC5-4` と `E7` の行があり、`E7` の期待は AC の文言どおり。
- ✅ T005/AC5 — 修理後: `windows-sekka/tip/src/tsf/mod.rs` の test 段 `test_key`（`:136-153`）が `with_client(|c| c.test_key(key))` の借用を終えた後に `self.show_notice(context)` を呼び、`OnTestKeyDown`／`OnTestKeyUp`（`:330-346`）が `pic.as_ref()` を渡す（diff 1c790a1）。`Client::ensure_connected` の失敗の経路（`src/client.rs` の `mark_down`）が積んだ知らせは、test 段が false を返すプリエディットの無いキーでも同じ打鍵で1回ポップアップに出る。1回の判断は `Client::take_notice`（取り出すと消える）のままなので、本番段の `show_notice`（`:170`）と重ならない。回帰テスト `a_down_server_is_told_at_the_first_passed_key`（`tests/client.rs`）がサーバ無し・プリエディット無しの最初の打鍵で test 段 false・素通し `k`・知らせ1回、続く `anji` で増えないこと、サーバが戻った後に遅れた知らせが無く変換できることを確かめ、`tsf_key` の模型は test 段の後にも `take_notice` を取る TSF の配線に揃った。Verify の記録で pass。E8: `e8_slow_server_key_passes_in_process ... ok`（150ms のサーバで素通し、知らせは `doc.notices == [SERVER_DOWN_NOTICE]`）。E9: `e9_server_lost_commits_the_preedit_in_process ... ok`（`漢字a`、composition を閉じる、以後素通し、知らせ1回）。E10: `#[cfg(windows)]` で Windows ターゲットの clippy が exit 0（合否は PR の CI、PLAN の注記どおり）。E11: `start_policy::tests::e11_*` 5本 ok。手順書の `SC6-1`〜`SC6-3`（`docs/manual-check.md:113-115`）は変更なしで残り、`SC6-2` の期待（入力位置の近くに約5秒、打つたびには出ない）が修理後の配線と合う。
- ✅ T005/AC6 — Verify の `cargo tree --offline --locked -p sekka-tip -e normal --prefix none | grep -E "^sekka v"` が空、`cargo fmt --all --check`・`cargo clippy`（ホストと `--target x86_64-pc-windows-msvc`）・`cargo test --workspace` が exit 0、T004 の regression Verify も pass（T005 Log）。
- ✅ T005/IF1 — 修理後: プリエディットの無いときの接続の失敗・時間切れ・切断でも、test 段の `show_notice`（`src/tsf/mod.rs:151`）が「つながらないと分かった最初の打鍵」で owned window のポップアップ（`src/tsf/notice.rs`、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、5000ms）を出し、キーは test 段 false のまま素通し（知らせずに素通しだけ、にならない）。`Response::Hello` の `notice` も同じ `take_notice` を通る（`a_server_notice_is_shown_once` が `doc.notices` で1回を確かめ ok）。つながり直すまで繰り返さない（`a_down_server_is_told_at_the_first_passed_key` と `server_lost` の「told once per outage」）。修理は `OutputDebugString`・ファイル・ネットワークを足していない（Verify の grep 空）。
- ✅ T005/IF2 — `src/client.rs` は `sekka_protocol::{CallError, KeyInput, Output, Request, Response, Transport, Verdict, PROTOCOL_VERSION}` を契約の形のまま使い、`src/launch.rs` は `current_user_sid`・`Endpoint`・`PipeClient` を使う。workspace の build と clippy（Windows ターゲット含む）が exit 0。
- ✅ T005/IF3 — `tests/client.rs:68-75`・`:164-209` が `ServerConfig { master_dict, user_dict, reply_delay }`・`Server::start`・`connect_in_process`・`shutdown` を契約どおりに使い、Windows では `--endpoint-suffix`・`--master-dict`・`--user-dict`・`--reply-delay-ms` で exe を起こし、`target_dir`（`:475-484`）は祖先をたどって `sekka-server.exe` を探す。
- ✅ T005/IF4 — `src/lib.rs:46-54` に `#[cfg(windows)] pub const CLSID_TEXT_SERVICE` と `GUID_PROFILE`（`windows::core::GUID`）、`windows-sekka/tip/Cargo.toml` の `[lib] name = "sekka_tip"`・`crate-type = ["cdylib", "rlib"]`。手順書の表の各行は `| <id> |` の形で始まる（Verify の `grep -qE "^\| $id \|"` が全25行で通過）。

Warnings (non-blocking):
- 依存の逸脱: 通常の依存に `windows-core = "=0.62.2"` がある（Approach は「`sekka-protocol` と `windows` だけ」）。`#[implement]` が crate 名で参照するためで、`windows` 0.62.2 が既に依存する同じ版、libsekka ではない。AC6（`cargo tree -e normal` に `sekka v` が無い）は満たす。dev-dependency の `sekka`（テストのマスター辞書を書くため）も Approach の「`sekka-server` を dev-dependency にしてよい」の外だが、テストは `sekka-server` 経由で既に libsekka をリンクし、通常の依存には出ない。計画の文言の締め直しを勧める。
- カテゴリに `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`・`GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT` を足した（`register.rs:35-39`）。Approach は「少なくとも `GUID_TFCAT_TIP_KEYBOARD`」なので範囲内。N5 の判断（既定の入力方式・他のプロファイルに触れない）には影響しない。
- 「つながった」と見なすのは時間内のキーの応答の後だけ（`client.rs:300-311`）。契約の「つながり直すまで同じ知らせを繰り返さない」と整合する。
- `#[cfg(windows)]` の e4_/e8_/e9_（実のパイプ）と e10_ はまだ Windows のターゲットの clippy でコンパイルを見ただけ。合否の証拠は PR の CI の windows-sekka ジョブ（PLAN Held-out checks の注記どおり）。
- T008 Log の Verify の出力の末尾は cargo の stderr（Running 行）だけだが、receipt の `verification.execution.stdout` に各 test binary の `test result: ok` が残る（`client.rs` 9 passed、`sekka_tip` 10 passed）。
- `a_down_server_is_told_at_the_first_passed_key` は判断の層（`Client` と `tsf_key` の模型）のテストで、TSF の `OnTestKeyDown` の配線そのものは Windows の手確認（`SC6-2`）と Windows ターゲットの clippy のコンパイルで見る。配線は diff を読んで確認した。

Contract violations (blocking):
- none（変更は files の `windows-sekka/Cargo.toml`・`Cargo.lock`・`windows-sekka/tip` の下・`windows-sekka/docs/manual-check.md` と task 自身の frontmatter（status・agent・base）と追記の Log だけ） 修理 T008（1c790a1）の変更は `windows-sekka/tip/src/tsf/mod.rs`・`windows-sekka/tip/tests/client.rs`（T008 の files の `windows-sekka/tip` の下）と T008 自身の frontmatter（status・agent・base）と追記の Log だけで、contract の本文は変えていない。

## T007 — commitlint が GSD Path の件名 roadmap: と attest: を通すようにし、憲章と CLAUDE.md の例外の列挙を揃える: pass

- ✅ T007/AC1 — `tools/commitlint.py:36` が `PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")`、`SUBJECT_RE` の形は不変（diff は docstring とこの1行だけ）。`tools/tests/test_commitlint.py` は `ACCEPTED` に `roadmap: program roadmap approved`・`roadmap(scope): x`・`attest: T004 — x`、`REJECTED` に `Roadmap: x`・`attest x` を足しただけで既存の項目は消えていない（diff は追加5行のみ。`update stuff`・`inspect: x` は残る）。Verify の pytest が `49 passed`、`is_valid_subject` の ok/ng の assert が exit 0（T007 Log）。
- ✅ T007/AC2 — `.specify/memory/constitution.md:317-318` と `CLAUDE.md:74-75` の例外の列挙が `T###:`・`plan:`・`ship:`・`integrate:`・`roadmap:`・`attest:` を挙げる（diff と Verify の `tr -d '\n'` の grep）。
- ✅ T007/AC3 — `.specify/memory/constitution.md:359` は `**Version**: 6.2.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-08` のままで、diff に Version の行の変更は無い。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none

## Intent coverage

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 手順書 `windows-sekka/docs/manual-check.md` の準備 1〜5（`winver` のビルド番号、CI の artifact `windows-sekka-x64` からの DLL と exe、`sekka-dict-tool convert` での `master-dict.db`、`C:\Program Files\Sekka\` への配置、管理者の `regsvr32`／`regsvr32 /u`）と行 `SC2-1`〜`SC2-3`・`E2`・`N5`、記録欄（日付・ビルド番号・run の URL・各行の合否、PR に貼る）で PLAN の Surface contract「Windows の入力方式の一覧」の walkthrough 1〜4 が実行できる。登録のコードは T005/AC1 の証拠のとおり。E2（held-out）: 手順書の `E2` の行が2回の登録で Sekka が1つ・未登録の `/u` が一覧と他の IME を変えないことを確かめる形で存在し、未登録の `/u` はコードで失敗を返す（`register.rs:134-142`）。N5（judgment）: `register.rs` は `RegisterProfile` と `RegisterCategory` と自分の CLSID のキーだけで、`ActivateProfile`・`SetDefaultLanguageProfile`・`InstallLayoutOrTip` も他のプロファイルの変更も無い（Verify の grep 空、コードを読んで確認）。手順書の `N5` の行が前後の比較を求める。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録欄と PR への貼り付けが証拠で、記録はまだ空のまま設計どおり）

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 判断の層で `e4_key_table_in_process` が4行のプリエディットと Enter の確定が先・pfEaten=FALSE を確かめ（Verify exit 0）、手順書の `SC3-1`〜`SC3-4` が walkthrough 1 を実行可能にする。E3（held-out）: `cursor.rs` の `e3_` 5本が `𠮟` の2単位を含めて通る（Verify の `--list` で存在、`cargo test` exit 0）。E4（held-out）: `e4_empty_preedit_ctrl_j_and_enter_pass_in_process` が素のサーバの `Output::default()` と TIP の素通しの一致を確かめる（Verify exit 0。実のパイプ版は Windows CI）。N1（judgment）: `windows-sekka/tip/src` に `OutputDebugString`・`println!`・`eprintln!`・`dbg!`・`std::fs`・`TcpStream`・`UdpSocket` が無い（Verify の grep 空）。レジストリの API は `register.rs` だけ。打鍵や文字列はパイプとドキュメント（edit session）にしか行かない（`client.rs`・`tsf/edit.rs` を読んで確認）。
- Excluded by C2: 仮想環境のメモ帳での合否そのもの（作者の記録が証拠）

### SC4 — 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 手順書の `SC4-1`〜`SC4-4`（アドレスバー、確定の後に移動）と `SC4-5`〜`SC4-8`（Sekka を切って開く `data:text/html,...` のテキスト欄）が Surface contract「Win11 仮想環境の Edge」の walkthrough を実行可能にし、確定してから Enter の順は判断の層の `key_table` が縛る（E5 は criterion SC3 の扱い）。
- Excluded by C2: 仮想環境の Edge での合否そのもの（作者の記録が証拠）

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ `commit_then_forward_tab_comes_after_the_word` が test 段 TRUE・本番段 FALSE・`漢字⇥` の順を確かめ（Verify exit 0）、`tsf/mod.rs:145-161` が確定を書いてから eaten を返す。手順書の `SC5-1`〜`SC5-4` が Tab・Ctrl-S・Alt-F の walkthrough を実行可能にする。E7（held-out）: 手順書の `E7` の行が「`aiu` に続けて間を置かずに Tab を押しても、あいう の後に Tab が入り順序が入れ替わらない」を確かめる形で存在する。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録が証拠）

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 修理後（T008、1c790a1）: 英字の素通しと固まらないこと（1打鍵 100ms）、サーバの起動（Medium だけ、5秒に1回）に加え、プリエディットの無い状態（手順書 `SC6-1`→`SC6-2` の筋）でも、test 段 `test_key`（`windows-sekka/tip/src/tsf/mod.rs:136-153`）が `show_notice` を呼ぶので、つながらないと分かった最初の打鍵で知らせのポップアップが1回出る（憲章 III のサイレント障害の禁止）。回帰テスト `a_down_server_is_told_at_the_first_passed_key` が test 段 false・素通し・知らせ1回・サーバが戻った後に遅れた知らせが無く変換できることを確かめる（Verify の記録 ok）。E8（held-out）: `e8_slow_server_key_passes_in_process ... ok`（150ms のサーバでキーが食べられず 150ms 未満で戻り、知らせ1回）。E9（held-out）: `e9_server_lost_commits_the_preedit_in_process ... ok`（`漢字a`・composition を閉じる・以後の素通し・知らせ1回・再起動後の変換）。E10（held-out）: `e10_two_tips_starting_the_server_at_once_share_one` は `#[cfg(windows)]` で Windows ターゲットの clippy でコンパイルのみ（合否は PR の CI、PLAN の注記どおり）。E11（held-out）: `start_policy::tests::e11_` 5本 ok。N3（criterion SC6）: 素通しだけで知らせない経路は、test 段・本番段の両方で `show_notice` を呼ぶ配線で閉じた（diff を読んで確認）。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録欄と PR への貼り付けが証拠）

## Fixed since last cycle

- T005/AC5（SC6: E8…手順書に `SC6-1`〜`SC6-3` の行がある。）— confirmed fixed: 「知らせはポップアップで、状態が変わったときに1回」が test 段でも満たされる（`src/tsf/mod.rs:136-153`・`:330-346`、回帰テスト `a_down_server_is_told_at_the_first_passed_key` ok）。
- T005/IF1（Windows でのエラーの伝え方）— confirmed fixed: 同じ修理で、プリエディットの無いときの外れ・時間切れ・切断でも最初の打鍵で知らせる。
- SC6 — confirmed fixed: 同上。手順書 `SC6-2` の筋が否にならない配線になった。
- 回帰: なし。修理の diff は `tsf/mod.rs` の test 段の配線と `tests/client.rs` の模型・確かめの書き換えと回帰テストの追加だけ。既存のテストの確かめは `client.take_notice()` から `doc.notices` に移っただけで弱まっていない（`key_table` の空、`slow_server`・`server_lost` の1回、`a_server_notice_is_shown_once` の1回、`a_missing_server_is_started_at_most_once_per_interval` の各 client で1回）。AC1〜AC4・AC6・IF2〜IF4・SC2〜SC5 は修理の diff に触れられておらず、cycle 1 の証拠を再利用（Verify の記録で `e4_`・`commit_then_forward_tab_comes_after_the_word`・`e3_` も ok）。

## Summary for orchestrator

- blocked findings: none（T005 は T008 の修理で AC5・IF1・SC6 が pass、T007 は cycle 1 の pass を維持）
- repeat offenders: none
- warnings worth a human eye: T005 の `windows-core` の通常の依存と `sekka` の dev-dependency は Approach の文言の外（AC6 は満たす）。Windows でだけ走るテスト（実のパイプの e4_/e8_/e9_、e10_）と TSF の test 段の配線そのものは PR の CI と作者の手確認（`SC6-2`）で確かめる。
