# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: immutable patch（review base 3edfb0a3b218c8d1d8bc49d0694704a6ac5d6c2f の read-only の sidecar。記録の commit を `git show`／`git diff` で直に見た）。build recovery（INTENT の訂正 C3・C4、2026-12-09）の後の再レビューで、以前の wave 2 の review（`.project/plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/wave-2.cycle1.md`・`wave-2.cycle2.md`）は参照だけで承認には使わない。同一性: T007 の landing 9ee397c の親は記録の base 24bde03 と一致。T005 の landing 7cd09fb の親は 9ee397c（T007）で記録の base 24bde03 ではないが、T007 の files（`tools/`・憲章・`CLAUDE.md`）と T005 の files（`windows-sekka/` の下だけ）は交わらないので、T005 の patch を 24bde03 に当てた blob は landing の blob と同じ。修理 T008 の landing 1c790a1 の親は記録の base 747ff00 と一致し、`git diff 7cd09fb 747ff00 -- windows-sekka` は空（修理の base の製品は T005 の landing と同じ）。T005 の files の出荷の状態は T008 の後で判断し、`git diff 1c790a1 3edfb0a -- windows-sekka/tip/src/tsf/mod.rs` は空、`start_policy.rs`・手順書の行 `E7` も 1c790a1 と review base で同じ（判断した blob が review base の blob と一致）。Verify の証拠は各 task の `## Log` の orchestrator の記録と `.project/build/verify-ledger.jsonl`（9ee397c・1c790a1 の行は result pass）で、再実行していない。

## T005 — x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・時間切れと切断の素通しと知らせ）と仮想環境の手確認の手順書を作る: pass

- ✅ T005/AC1 — `windows-sekka/tip/src/register.rs:42-73` の `register` は自分の COM のクラスのキー（`HKLM\SOFTWARE\Classes\CLSID\{CLSID}`＋`InprocServer32`、ThreadingModel Apartment）と `RegisterProfile`（`LANGID_JAPANESE`=0x0411、`GUID_PROFILE`、icon file 空・index 0、enabled true）とカテゴリ3つだけ。`unregister`（:77-115）は同じものだけを消し、未登録の `/u` は `ERROR_FILE_NOT_FOUND` を失敗で返す（:134-142）。Verify の `grep -rnE 'ActivateProfile|SetDefaultLanguageProfile|InstallLayoutOrTip'` が空で exit 0（T005 Log の orchestrator Verify、pass exit 0）。手順書 `windows-sekka/docs/manual-check.md` に `SC2-1`・`SC2-2`・`SC2-3`・`E2`・`N5` の行があり、`E2` の行の期待は AC の文言どおり。
- ✅ T005/AC2 — `tests/client.rs` の `key_table`（`e4_key_table_in_process`:357 で実行）が4行の打鍵表で Ctrl-J のプリエディット かんじ・漢字・感じ・漢字、Enter で test 段 TRUE・本番段 eaten FALSE・確定文字列が先を確かめる。E3: `src/cursor.rs` の `e3_` 5本（`𠮟` で2単位）。E4: `e4_empty_preedit_ctrl_j_and_enter_pass_in_process`（:365）が素のサーバの結果と TIP の素通しを比べる。Verify の `cargo test -p sekka-tip -- --list` で `e3_`・`e4_` の存在と `cargo test --workspace` が exit 0。N1: Verify の `OutputDebugString|println!|eprintln!|dbg!|std::fs|TcpStream|UdpSocket` の grep が `tip/src` で空。手順書に `SC3-1`〜`SC3-4` の行。
- ✅ T005/AC3 — 手順書に `SC4-1`〜`SC4-4`（アドレスバー、確定の後に移動）と `SC4-5`〜`SC4-8`（`data:text/html,...` のテキスト欄、確定の後に改行）の行があり、打鍵は SC3 と同じ4つ。
- ✅ T005/AC4 — `src/client.rs` の test 段は `Verdict::Eat | Verdict::CommitThenForward` なら true、本番段の eaten は `output.eaten && !output.forward`、`src/tsf/mod.rs` の本番段が edit（確定）を書いた後に eaten を返す。`commit_then_forward_tab_comes_after_the_word`（`tests/client.rs:402`）が `漢字⇥` の順を確かめる（Verify exit 0）。手順書に `SC5-1`〜`SC5-4` と `E7` の行（`manual-check.md:124`）があり、`E7` の期待「あいう の後に Tab が入り、順序が入れ替わらない」は T005/AC4 の文言どおり（C4 で改めた期待との差は Warnings に記す）。
- ✅ T005/AC5 — 修理 T008（1c790a1）の後の状態で判断した。E8: `e8_slow_server_key_passes_in_process`（:374）が 150ms のサーバでキーを食べず素通し。E9: `e9_server_lost_commits_the_preedit_in_process`（:385）が `漢字a` の確定・composition を閉じる・以後の素通し・知らせ1回。E10: `#[cfg(windows)]` の `e10_two_tips_starting_the_server_at_once_share_one`（:651）は Windows ターゲットの clippy でコンパイルのみ（AC の文言どおり、合否は Windows の CI）。E11: `start_policy.rs` の `e11_` のテストが Medium（`MEDIUM_RID..HIGH_RID`）で AppContainer でないときだけ起こすことを確かめる（`may_start_server`:27-28、AC の文言どおり。C3 との差は Warnings）。知らせ: test 段の `test_key`（`src/tsf/mod.rs:136-153`）が `with_client` の借用を終えた後に `self.show_notice(context)` を呼び、`OnTestKeyDown`／`OnTestKeyUp`（:330-346）が `pic.as_ref()` を渡すので、プリエディットが無く test 段が false のキーでも状態が変わった最初の打鍵で1回ポップアップが出る。1回の判断は `Client::take_notice`（取り出すと消える）なので本番段の `show_notice` と重ならない。回帰テスト `a_down_server_is_told_at_the_first_passed_key`（:489）がサーバ無し・プリエディット無しの最初の打鍵で test 段 false・素通し・知らせ1回、以後増えず、サーバが戻った後に遅れた知らせが無く変換できることを確かめる（T008 Log の orchestrator Verify pass exit 0、verify-ledger の 1c790a1 の行 result pass）。手順書に `SC6-1`〜`SC6-3`（:125-127）。
- ✅ T005/AC6 — Verify の `cargo tree --offline --locked -p sekka-tip -e normal --prefix none | grep -E "^sekka v"` が空、`cargo fmt --all --check`・`cargo clippy`（ホストと `--target x86_64-pc-windows-msvc`）・`cargo test --workspace` が exit 0、T004 の regression Verify も pass（T005 Log・T008 Log）。
- ✅ T005/IF1 — 修理後: 接続の失敗・時間切れ・切断ではプリエディットの有無によらず、つながらないと分かった最初の打鍵で test 段（`src/tsf/mod.rs:151`）または本番段の `show_notice` が owned window のポップアップ（`src/tsf/notice.rs`、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、5000ms）を出し、キーは素通し（知らせずに素通しだけ、にならない）。`Response::Hello` の `notice` も同じ `take_notice` を通る（`a_server_notice_is_shown_once` ok）。つながり直すまで繰り返さない（`a_down_server_is_told_at_the_first_passed_key` と `server_lost` の1回）。ファイル・ログ・ネットワークへの出力は無い（Verify の grep 空）。
- ✅ T005/IF2 — `src/client.rs` は `sekka_protocol::{CallError, KeyInput, Output, Request, Response, Transport, Verdict, PROTOCOL_VERSION}` を契約の形のまま使い、`src/launch.rs` は `current_user_sid`・`Endpoint`・`PipeClient` を使う。workspace の build と clippy（Windows ターゲット含む）が exit 0。
- ✅ T005/IF3 — `tests/client.rs` が `ServerConfig { master_dict, user_dict, reply_delay }`・`Server::start`・`connect_in_process`・`shutdown` を契約どおりに使い、Windows では `--endpoint-suffix`・`--master-dict`・`--user-dict`・`--reply-delay-ms` で exe を起こし、祖先をたどって `sekka-server.exe` を探す。
- ✅ T005/IF4 — `src/lib.rs` に `#[cfg(windows)] pub const CLSID_TEXT_SERVICE` と `GUID_PROFILE`（`windows::core::GUID`）、`windows-sekka/tip/Cargo.toml` の `[lib] name = "sekka_tip"`・`crate-type = ["cdylib", "rlib"]`。手順書の表の各行は `| <id> |` の形で始まる（Verify の `grep -qE "^\| $id \|"` が全25行で通過）。

Warnings (non-blocking):
- 取って代わられた文言（PLAN.md `## Wave 6`）: T005/AC5 と `start_policy.rs:27-28` の起動判定は「Medium だけ」（C1 の E11）を実装しており、INTENT の訂正 C3（2026-12-09）の E11「AppContainer でなく整合性が Medium 以上（High も含む）」とは違う。これは wave 6 の T011（files `start_policy.rs`・`launch.rs`）が直す。この task の契約に照らしては pass。
- 取って代わられた文言（PLAN.md `## Wave 6`）: 手順書の行 `E7`（`windows-sekka/docs/manual-check.md:124`）の期待「あいう の後に Tab」は INTENT の訂正 C4 の E7「`aiu` が確定してから Tab が入る」と違う。これは wave 6 の T012 が直す。この task の契約（T005/AC4 の文言）に照らしては pass。
- 依存の逸脱: 通常の依存に `windows-core = "=0.62.2"` がある（Approach は「`sekka-protocol` と `windows` だけ」）。`#[implement]` が crate 名で参照するためで、`windows` 0.62.2 が既に依存する同じ版、libsekka ではない（AC6 は満たす）。dev-dependency の `sekka` も Approach の文言の外だが通常の依存には出ない。
- カテゴリに `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`・`GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT` を足した（`register.rs:35-39`）。Approach は「少なくとも `GUID_TFCAT_TIP_KEYBOARD`」なので範囲内で、N5 に影響しない。
- `#[cfg(windows)]` の e4_/e8_/e9_（実のパイプ）と e10_ は Linux では Windows ターゲットの clippy でコンパイルを見ただけ。合否の証拠は PR の CI の windows-sekka ジョブ（PLAN Held-out checks の注記どおり）。TSF の test 段の配線そのものも Windows の手確認（`SC6-2`）で見る。
- T005 の landing 7cd09fb の Verify の記録は task Log にあるが verify-ledger.jsonl には行が無い（ledger は 9ee397c・1c790a1 などのみ）。T005 の files の出荷の状態は T008 の Verify（同じコマンド、ledger に pass）が覆う。Log の出力の末尾は cargo の Running 行だけで、合否は `set -euo pipefail` の下の exit 0 に依る。

Contract violations (blocking):
- none（T005 の変更は files の `windows-sekka/Cargo.toml`・`Cargo.lock`・`windows-sekka/tip` の下・`windows-sekka/docs/manual-check.md` と task 自身の frontmatter と追記の Log だけ。修理 T008 の変更は T008 の files の `windows-sekka/tip/src/tsf/mod.rs`・`windows-sekka/tip/tests/client.rs` と T008 自身の frontmatter と追記の Log だけで、契約の本文は変えていない）

## T007 — commitlint が GSD Path の件名 roadmap: と attest: を通すようにし、憲章と CLAUDE.md の例外の列挙を揃える: pass

- ✅ T007/AC1 — `tools/commitlint.py:36` が `PIPELINE_TYPES = ("plan", "ship", "integrate", "roadmap", "attest")`、`SUBJECT_RE` の形は不変（diff は docstring とこの1行だけ）。`tools/tests/test_commitlint.py` は `ACCEPTED` に `roadmap: program roadmap approved`・`roadmap(scope): x`・`attest: T004 — x`、`REJECTED` に `Roadmap: x`・`attest x` を足しただけで既存の項目は消えていない（diff は追加5行のみ。`update stuff`・`inspect: x` は残る）。Verify の pytest が全件 pass、`is_valid_subject` の ok/ng の assert が exit 0（T007 Log の orchestrator Verify pass exit 0、verify-ledger の 9ee397c の行 result pass）。
- ✅ T007/AC2 — `.specify/memory/constitution.md` の開発ワークフローの例外の文と `CLAUDE.md` の言語の例外の文が `T###:`・`plan:`・`ship:`・`integrate:`・`roadmap:`・`attest:` を挙げる（diff と Verify の `tr -d '\n'` の grep）。
- ✅ T007/AC3 — `.specify/memory/constitution.md` の `**Version**: 6.2.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-08` は変わらず、diff に Version の行の変更は無い。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（変更は files の `tools/commitlint.py`・`tools/tests/test_commitlint.py`・憲章・`CLAUDE.md` と task 自身の frontmatter と追記の Log だけ）

## Intent coverage

### SC2 — Windows 11 / x64 の仮想環境で、手順書どおり `regsvr32` で TIP を登録すると、Windows の入力方式の一覧（設定と Win+Space）の日本語の下に Sekka が出て選べ、`regsvr32 /u` で削除すると一覧から消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 手順書 `windows-sekka/docs/manual-check.md` の準備（`winver` のビルド番号、CI の artifact からの DLL と exe、`sekka-dict-tool convert` での `master-dict.db`、`C:\Program Files\Sekka\` への配置、管理者の `regsvr32`／`regsvr32 /u`）と行 `SC2-1`〜`SC2-3`・`E2`・`N5`、記録欄（日付・ビルド番号・run の URL・各行の合否、PR に貼る）で Surface contract「Windows の入力方式の一覧」の walkthrough が実行できる。登録のコードは T005/AC1 の証拠のとおり。E2（held-out）: 手順書の `E2` の行が2回の登録で Sekka が1つ・未登録の `/u` が一覧と他の IME を変えないことを確かめる形で存在し、未登録の `/u` はコードで失敗を返す（`register.rs:134-142`）。N5（judgment）: `register.rs` は `RegisterProfile` と `RegisterCategory` と自分の CLSID のキーだけで、`ActivateProfile`・`SetDefaultLanguageProfile`・`InstallLayoutOrTip` も他のプロファイルの変更も無い（Verify の grep 空、コードを読んで確認）。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録欄と PR への貼り付けが証拠）

### SC3 — 仮想環境のメモ帳で Sekka を選び、`kanji` + Ctrl-J → かんじ、`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ、`KAnji` + Ctrl-J → 漢字 がプリエディットに出て、続けて Enter を押すとその語が確定し、その後に改行が1つ入る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 判断の層で `e4_key_table_in_process` が4行のプリエディットと Enter の確定が先・pfEaten=FALSE を確かめ（Verify exit 0）、手順書の `SC3-1`〜`SC3-4` が walkthrough を実行可能にする。E3（held-out）: `cursor.rs` の `e3_` 5本が `𠮟` の2単位を含めて通る（Verify の `--list` で存在、`cargo test` exit 0）。E4（held-out）: `e4_empty_preedit_ctrl_j_and_enter_pass_in_process` が素のサーバの結果と TIP の素通しの一致を確かめる（Verify exit 0。実のパイプ版は Windows CI）。N1（judgment）: `windows-sekka/tip/src` に `OutputDebugString`・`println!`・`eprintln!`・`dbg!`・`std::fs`・`TcpStream`・`UdpSocket` が無い（Verify の grep 空）。レジストリの API は `register.rs` だけ（Verify の grep）。打鍵や文字列はパイプとドキュメント（edit session）にしか行かない。
- Excluded by C2: 仮想環境のメモ帳での合否そのもの（作者の記録が証拠）

### SC4 — 仮想環境の Edge のアドレスバーとページの中のテキスト欄で、成功基準 3 と同じ打鍵が同じ結果になる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 手順書の `SC4-1`〜`SC4-4`（アドレスバー、確定の後に移動）と `SC4-5`〜`SC4-8`（Sekka を切って開く `data:text/html,...` のテキスト欄）が Surface contract「Win11 仮想環境の Edge」の walkthrough を実行可能にし、確定してから Enter の順は判断の層の `key_table` が縛る（E5 は criterion SC3 の扱い）。
- Excluded by C2: 仮想環境の Edge での合否そのもの（作者の記録が証拠）

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ `commit_then_forward_tab_comes_after_the_word` が test 段 TRUE・本番段 FALSE・`漢字⇥` の順を確かめ（Verify exit 0）、`tsf/mod.rs` の本番段が確定を書いてから eaten を返す。手順書の `SC5-1`〜`SC5-4` が Tab・Ctrl-S・Alt-F の walkthrough を実行可能にする。E6（criterion SC5）: 確定が先に入る順は上のテストが縛る。E7（held-out）: 手順書の `E7` の行（`manual-check.md:124`）が「間を置かずに Tab を押しても順序が入れ替わらない（Tab が先に入らない）」を確かめる形で存在する。行の期待の文字列「あいう」は C4 で「`aiu` が確定してから Tab」に改められ、PLAN.md `## Wave 6` の T012 が手順書を直す（判定の中心である順序の確かめは現行の行でも成り立つ。T005 の Warnings 参照）。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録が証拠）

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ 修理 T008（1c790a1）の後の状態: 英字の素通しと固まらないこと（1打鍵 100ms）、プリエディットの無い状態（手順書 `SC6-1`→`SC6-2` の筋）でも test 段 `test_key`（`windows-sekka/tip/src/tsf/mod.rs:136-153`）が `show_notice` を呼ぶので、つながらないと分かった最初の打鍵で知らせのポップアップが1回出る（憲章 III のサイレント障害の禁止。N3 criterion SC6 の経路は test 段・本番段の両方で閉じた、diff を読んで確認）。回帰テスト `a_down_server_is_told_at_the_first_passed_key` が test 段 false・素通し・知らせ1回・サーバが戻った後に遅れた知らせが無く変換できることを確かめる（T008 Verify pass）。E8（held-out）: `e8_slow_server_key_passes_in_process`（150ms のサーバでキーを食べず素通し、知らせ1回、Verify ok）。E9（held-out）: `e9_server_lost_commits_the_preedit_in_process`（`漢字a`・composition を閉じる・以後の素通し・知らせ1回・再起動後の変換、Verify ok）。E10（held-out）: `e10_two_tips_starting_the_server_at_once_share_one` は `#[cfg(windows)]` で Windows ターゲットの clippy でコンパイルのみ（合否は PR の CI、PLAN の注記どおり）。E11（held-out）: `start_policy.rs` の `e11_` のテストが Verify の `--list` で存在し ok。サーバの起動は Medium の TIP から5秒に1回まで。E11 の規則は C3 で「Medium 以上（High を含む）」に改められ、PLAN.md `## Wave 6` の T011 が直す（T005 の Warnings 参照。この wave の task 契約に照らしては現行の Medium だけの判定で pass）。
- Excluded by C2: 仮想環境での合否そのもの（作者の記録欄と PR への貼り付けが証拠）

## Summary for orchestrator

- blocked findings: none（T005 は T008 の修理を含めた出荷の状態で全 AC・IF が pass、T007 は pass）
- repeat offenders: none
- warnings worth a human eye: T005 の起動判定（Medium だけ）と手順書の行 `E7` の期待（あいう）は C3・C4 で取って代わられ、PLAN.md `## Wave 6` の T011・T012 が直す。`windows-core` の通常の依存は Approach の文言の外（AC6 は満たす）。Windows でだけ走るテストと TSF の test 段の配線は PR の CI と作者の手確認で確かめる。
