# Review — wave 2, cycle 1

Wave verdict: blocked
Cycle: 1
Depth: full
Tasks reviewed: 2

Inspection mode: reconstructed product（verify sidecar at review base 7cd09fb7975c2f5aedb96b9ca1c0fa743cf65c2a、read-only）。T007 landing 9ee397c の親は記録の base 24bde03 と一致。T005 landing 7cd09fb の親は 9ee397c（T007）で、記録の base 24bde03 ではないが、T007 の files（`tools/`・憲章・`CLAUDE.md`）と T005 の files（`windows-sekka/` の下だけ）は交わらないので、T005 の `commit^..commit` の patch を 24bde03 に当てた結果の blob は landing の blob と同じ。Verify の証拠は各 task の `## Log` の orchestrator の記録（再実行していない）。

## T005 — x64 の TIP（登録・2段のキー・composition・確定してから素通し・サーバの起動・時間切れと切断の素通しと知らせ）と仮想環境の手確認の手順書を作る: fail

- ✅ T005/AC1 — `windows-sekka/tip/src/register.rs:42-73` の `register` は COM のクラスのキー（`HKLM\SOFTWARE\Classes\CLSID\{CLSID}`＋`InprocServer32`、ThreadingModel Apartment）と `RegisterProfile`（`LANGID_JAPANESE`=0x0411、`GUID_PROFILE`、icon file 空・index 0、enabled true）とカテゴリ3つだけ。`unregister`（:77-115）は同じものだけを消し、未登録の `/u` は `ERROR_FILE_NOT_FOUND` を失敗で返す（:134-142）。Verify の `grep -rnE 'ActivateProfile|SetDefaultLanguageProfile|InstallLayoutOrTip'` が空で exit 0。手順書 `windows-sekka/docs/manual-check.md` に `SC2-1`・`SC2-2`・`SC2-3`・`E2`・`N5` の行があり、`E2` の行の期待は AC の文言どおり。
- ✅ T005/AC2 — `tests/client.rs:215-246`（`key_table`、`e4_key_table_in_process` で実行）が4行の打鍵表で Ctrl-J のプリエディット かんじ・漢字・感じ・漢字、Enter で test 段 TRUE・本番段 eaten FALSE・`doc.text == "{語}⏎"` を確かめる。E3: `src/cursor.rs:29-69` の `e3_` 5本（`𠮟` で2単位）。E4: `tests/client.rs:250-286`（`e4_empty_preedit_ctrl_j_and_enter_pass_in_process`）が素のサーバの `Output::default()` と TIP の素通しを比べる。Verify の `cargo test -p sekka-tip -- --list` で `e3_`・`e4_` の存在確認と `cargo test --workspace` が exit 0。N1: Verify の `OutputDebugString|println!|eprintln!|dbg!|std::fs|TcpStream|UdpSocket` の grep が `tip/src` で空。手順書に `SC3-1`〜`SC3-4` の行。
- ✅ T005/AC3 — 手順書に `SC4-1`〜`SC4-4`（アドレスバー、確定の後に移動）と `SC4-5`〜`SC4-8`（`data:text/html,...` のテキスト欄、確定の後に改行）の行があり、打鍵は SC3 と同じ4つ。
- ✅ T005/AC4 — `src/client.rs:202-218` で test 段は `Verdict::Eat | Verdict::CommitThenForward` なら true、`:239-246` で本番段の eaten は `output.eaten && !output.forward`、`src/tsf/mod.rs:145-161` が edit（確定）を書いた後に eaten を返す。`commit_then_forward_tab_comes_after_the_word`（`tests/client.rs:389-405`）が `漢字⇥` の順を確かめる。手順書に `SC5-1`〜`SC5-4` と `E7` の行があり、`E7` の期待は AC の文言どおり。
- ❌ SC6: E8（held-out）: `client.rs` の `e8_` のテストが、応答待ちを1打鍵 100ms で打ち切り、そのキーは食べずに素通しすることを、わざと遅いサーバ（150ms）で確かめる。E9（held-out）: `e9_` のテストが、プリエディットがある状態でサーバが止まったら、いまのプリエディットの文字をそのまま確定して composition を閉じ、以後のキーを素通しにして知らせる（打った文字を失わない）ことを確かめる。E10（held-out）: `#[cfg(windows)]` の `e10_` のテストが、2つが同時にサーバを起こしても動くサーバは1つで、遅れたほうは終わり、両方がつながることを確かめる（Windows の CI でだけ走る。手元では windows のターゲットの clippy でコンパイルだけ見る）。E11（held-out）: `start_policy.rs` の `e11_` のテストが、Medium（0x2000〜0x2FFF）で AppContainer でないときだけ起こし、Low・High（管理者として実行）・System・AppContainer では起こさないことを確かめる。知らせはポップアップで、状態が変わったときに1回。手順書に `SC6-1`〜`SC6-3` の行がある。 — found: e8_/e9_/e10_/e11_ のテストと `SC6-1`〜`SC6-3` の行はある（Verify の `--list` 確認と exit 0）が、「知らせはポップアップで、状態が変わったときに1回」が TSF の層で満たされない。ポップアップを出す `show_notice` を呼ぶのは本番段の `process_key`（`windows-sekka/tip/src/tsf/mod.rs:159`）だけで、test 段の `test_key`（`src/tsf/mod.rs:137-142`）は知らせを取り出さない。プリエディットが無いときにサーバにつながらない・時間切れ・切断だと `Client::test_key` は false を返す（`src/client.rs:205-206`・`:213-215`）ので、TSF は `OnKeyDown` を呼ばずキーをアプリに渡し、`mark_down` が積んだ知らせ（`src/client.rs:337-342`）は出ない。以後も test 段が false のままなので出ず、サーバが起こされてつながった後の最初の食べるキーの `OnKeyDown` で、もう当てはまらない「つながりません」が遅れて出る。これは手順書の `SC6-1`→`SC6-2`（サーバを止めてプリエディットの無いメモ帳で `kanji` と打つ）の筋そのもので、素通しだけで知らせない形になる。client の層のテスト（`a_missing_server_is_started_at_most_once_per_interval`・`slow_server`）は `Client::take_notice` を直接見るので、この配線の欠けを捕まえない。
  fix: `src/tsf/mod.rs` の `OnTestKeyDown`／`OnTestKeyUp` で、`test_key` の後に `self.show_notice(pic.as_ref())` を呼ぶ（借用は `with_client` の中で終わっているので TSF をまたがない）。あわせて、test 段で知らせが出ることを判断の層か TSF 層の形で縛れるなら、test 段が false を返したキーでも知らせが取り出されることを確かめるテストを足す（例: `tsf_key` の模型で test 段の直後に `take_notice` を見る扱いを TSF の配線と揃える）。
- ✅ T005/AC6 — Verify の `cargo tree --offline --locked -p sekka-tip -e normal --prefix none | grep -E "^sekka v"` が空、`cargo fmt --all --check`・`cargo clippy`（ホストと `--target x86_64-pc-windows-msvc`）・`cargo test --workspace` が exit 0、T004 の regression Verify も pass（T005 Log）。
- ❌ Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。 — found: ポップアップ自体（`src/tsf/notice.rs`、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、5000ms）と「1回」の判断（`src/client.rs:337-342`）はあるが、プリエディットが無いときの「つながらないと分かった最初の打鍵」では test 段が false で `OnKeyDown` が呼ばれず、`show_notice`（`src/tsf/mod.rs:129-134`、呼び出しは `:159` だけ）が走らない。知らせずに素通しだけする状態になる。
  fix: 上の AC5 と同じ（`OnTestKeyDown`／`OnTestKeyUp` でも `show_notice` を呼ぶ）。
- ✅ T005/IF2 — `src/client.rs` は `sekka_protocol::{CallError, KeyInput, Output, Request, Response, Transport, Verdict, PROTOCOL_VERSION}` を契約の形のまま使い、`src/launch.rs` は `current_user_sid`・`Endpoint`・`PipeClient` を使う。workspace の build と clippy（Windows ターゲット含む）が exit 0。
- ✅ T005/IF3 — `tests/client.rs:68-75`・`:164-209` が `ServerConfig { master_dict, user_dict, reply_delay }`・`Server::start`・`connect_in_process`・`shutdown` を契約どおりに使い、Windows では `--endpoint-suffix`・`--master-dict`・`--user-dict`・`--reply-delay-ms` で exe を起こし、`target_dir`（`:475-484`）は祖先をたどって `sekka-server.exe` を探す。
- ✅ T005/IF4 — `src/lib.rs:46-54` に `#[cfg(windows)] pub const CLSID_TEXT_SERVICE` と `GUID_PROFILE`（`windows::core::GUID`）、`windows-sekka/tip/Cargo.toml` の `[lib] name = "sekka_tip"`・`crate-type = ["cdylib", "rlib"]`。手順書の表の各行は `| <id> |` の形で始まる（Verify の `grep -qE "^\| $id \|"` が全25行で通過）。

Warnings (non-blocking):
- 依存の逸脱: 通常の依存に `windows-core = "=0.62.2"` がある（Approach は「`sekka-protocol` と `windows` だけ」）。`#[implement]` が crate 名で参照するためで、`windows` 0.62.2 が既に依存する同じ版、libsekka ではない。AC6（`cargo tree -e normal` に `sekka v` が無い）は満たす。dev-dependency の `sekka`（テストのマスター辞書を書くため）も Approach の「`sekka-server` を dev-dependency にしてよい」の外だが、テストは `sekka-server` 経由で既に libsekka をリンクし、通常の依存には出ない。計画の文言の締め直しを勧める。
- カテゴリに `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT`・`GUID_TFCAT_TIPCAP_SYSTRAYSUPPORT` を足した（`register.rs:35-39`）。Approach は「少なくとも `GUID_TFCAT_TIP_KEYBOARD`」なので範囲内。N5 の判断（既定の入力方式・他のプロファイルに触れない）には影響しない。
- 「つながった」と見なすのは時間内のキーの応答の後だけ（`client.rs:300-311`）。契約の「つながり直すまで同じ知らせを繰り返さない」と整合する。
- `#[cfg(windows)]` の e4_/e8_/e9_（実のパイプ）と e10_ はまだ Windows のターゲットの clippy でコンパイルを見ただけ。合否の証拠は PR の CI の windows-sekka ジョブ（PLAN Held-out checks の注記どおり）。
- orchestrator の Verify の出力の末尾は cargo の stderr（Running 行）だけで、`test result:` の行は無い。合否は `set -euo pipefail` の下の exit 0 に依る。

Contract violations (blocking):
- none（変更は files の `windows-sekka/Cargo.toml`・`Cargo.lock`・`windows-sekka/tip` の下・`windows-sekka/docs/manual-check.md` と task 自身の frontmatter（status・agent・base）と追記の Log だけ）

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

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: fail
- 満たしている部分: 英字の素通しと固まらないこと（1打鍵 100ms）、サーバの起動（Medium だけ、5秒に1回）は満たす。E8（held-out）: `e8_slow_server_key_passes_in_process` が 150ms の遅いサーバでキーが食べられず 150ms 未満で戻ることを確かめる（Verify exit 0）。E9（held-out）: `e9_server_lost_commits_the_preedit_in_process` が `漢字a`・composition を閉じる・以後の素通し・知らせ1回・再起動後の変換を確かめる（Verify exit 0）。E10（held-out）: `e10_two_tips_starting_the_server_at_once_share_one` は `#[cfg(windows)]` で Windows ターゲットの clippy でコンパイルのみ（合否は PR の CI、PLAN の注記どおり）。E11（held-out）: `start_policy.rs` の `e11_` 5本（Verify の `--list` と exit 0）。
- ❌ 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。 — found: プリエディットの無い状態（手順書 `SC6-1`→`SC6-2` の筋）では、`Client::test_key` が false を返し（`windows-sekka/tip/src/client.rs:205-206`・`:213-215`）TSF は `OnKeyDown` を呼ばないため、ポップアップを出す `show_notice`（`windows-sekka/tip/src/tsf/mod.rs:129-134`、呼び出しは本番段の `:159` だけ）が走らない。「利用者に見える」（N3 criterion SC6、憲章 III のサイレント障害の禁止）を満たさず、知らせはつながり直した後の最初の食べるキーで遅れて出る。手順書の walkthrough を実行すれば `SC6-2` は否になる。
  fix: `windows-sekka/tip/src/tsf/mod.rs` の `OnTestKeyDown`／`OnTestKeyUp` でも `test_key` の後に `self.show_notice(pic.as_ref())` を呼び、test 段で false を返したキーでも状態が変わった最初の打鍵で1回ポップアップが出るようにする。

## Summary for orchestrator

- blocked findings: T005（`windows-sekka/tip/src/tsf/mod.rs`）— AC5・IF1・SC6: サーバにつながらない知らせのポップアップが test 段の経路で出ない（プリエディットが無いときの外れ・時間切れ・切断で `show_notice` が呼ばれない）。修理は1か所（`OnTestKeyDown`／`OnTestKeyUp` で `show_notice`）。T007 は pass。
- repeat offenders: none
- warnings worth a human eye: T005 の `windows-core` の通常の依存と `sekka` の dev-dependency は Approach の文言の外（AC6 は満たす）。Windows でだけ走るテスト（実のパイプの e4_/e8_/e9_、e10_）は PR の CI で合否を確かめる。
