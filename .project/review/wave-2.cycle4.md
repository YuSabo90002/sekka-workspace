# Review — wave 2, cycle 4

Wave verdict: pass
Cycle: 4
Depth: full
Tasks reviewed: 5

再レビューの経緯（cycle 4）: cycle 3（`wave-2.cycle3.md`、blocked）は T004/AC4 と SC7 を、Windows の CI の run 48333467781（head 0402c86）で `tip/tests/client.rs` の `e4_key_table_in_process` が落ちた（前の行の接続の `Command::Close` が owner スレッドで sled の flush を走らせ、次の接続の最初の打鍵が `KEY_BUDGET` を超えた）として落とした。cycle の上限は利用者の裁定（2026-12-10、STATE.md の log、逐語）「上限を4に上げ直す (recommended)」で 4 に上がり、永続化は利用者の裁定（同日、逐語）「sled の自動の書き出しに任せる (recommended)」（Close では flush しない。sled の背景の flush と Shutdown での flush）で決まった。T011 はこの裁定に照らして判定する（以前の「Close で保存する」振る舞いには照らさない）。

`review_findings.py repair-evidence` が receipt を拒んだ（"repair base contains unlinked changes to original product"）ので、本レビューは receipt 無しで、現在の HEAD（review base 32f4fec26997a550a9cdd42bcf4d4aba81cb4b43）での wave 2 の全体のレビューとして書く。

repair の fix task T011（wave 5、base 640842b66132b010b08d4f39419ce9420ddfad11、landing afec1063202658a2a14557d467ddf9d4957a1ed8）。`git log --no-walk --format='%h %p' afec106` で親 640842b = 記録の base。`git show --stat afec106` は `windows-sekka/server/src/owner.rs` と task file だけで、どちらも T011 の宣言の files の中。task file の diff は `status`・`agent`・`base` と Log の追記だけ（契約の本文は不変）。T011 の owner.rs の変更（`git show afec106 -- windows-sekka/server/src/owner.rs` で読んだ）:
- `Command::Close` は `self.sessions.remove(&conn)` だけになり、`save_user_dict` を呼ばない（doc コメントに「保存は flush で、ほかの接続の次の答えがその後ろで待つので、ここでは保存しない」）。
- 保存は `run` の末尾（`Shutdown` か送り手が尽きた後）の `self.save_user_dict()` だけ。`grep -rn "save_user_dict\|sekka_dictionary_save" windows-sekka/` は `owner.rs:209-212`（試験用の遅延を挟む薄い包み）・`owner.rs:246`（`run` の末尾）・`owner.rs:291-294`（`Dictionaries::save_user_dict` → `capi::sekka_dictionary_save`）だけ。owner の列に入るほかの仕事は `Open` の `Session::new` と `Call` の `respond` で、ディスクへの同期書き込みは無い。
- `Owner` の doc コメント（英語）に、学習は sled の背景の flush（libsekka は `sled::open(path)` の既定、`libsekka/src/dictionary/user_dict.rs:182`、`flush_every_ms` 500ms）でディスクに届き、強制終了・電源断で直前の約 500ms の学習が失われうるという引き換えを書いた。これは利用者の裁定どおり。
- T010 の `Connection.may_have_learned`・`may_change_user_dict`・`only_requests_that_may_learn_make_a_close_save` は消え（`grep` で残り無し）、`sessions` は `HashMap<u64, Session>` に戻った（憲章 I のデッドコードの禁止）。T010 の ready の合図（`sync_channel`、`Server::spawn` に共通化）と `start_returns_once_the_dictionaries_are_open` は残る。
- 回帰テスト `owner::tests::a_close_does_not_make_the_next_key_wait_for_a_save`: `#[cfg(test)]` の `Owner.save_delay` と `Server::start_with_save_delay`（`ServerConfig` は不変）で保存を 300ms 遅らせ、接続 A が `kanji` + Ctrl-J + Enter を扱って閉じた直後に、接続 B の `Hello` と最初の `K` が `KEY_BUDGET`（100ms）以内に答え、`Kanji` のプリエディットが `Kanji` になることを確かめる。T011 の Log に、Close での保存を一時的に戻すと `Hello within the key budget: Err(Timeout)` で決定的に落ちたとある（coder の記述、ここでは文脈）。

Verify の証拠: T011 の orchestrator の isolated Verify は `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M024/e22e39c4e145701f32e4523faa7c3381e1f4f0c7/T011/manual-2026-12-09T153451+0000/verify.json` で exit_code 0、base 640842b。その出力に `a_close_does_not_make_the_next_key_wait_for_a_save ... ok`・`start_returns_once_the_dictionaries_are_open ... ok`・`e4_key_table_in_process ... ok` があり、`FAILED` は 0 件。T003・T004・T007・T008 の regression Verify 4本もすべて exit_code 0。task と reviewer の Verify は再実行していない。

新しい証拠（Windows の CI、本レビューで `gh` で読んだ）: run 48338862272、headSha 32f4fec26997a550a9cdd42bcf4d4aba81cb4b43（T010 と T011 を含む = review base）。`windows-sekka (Rust, Windows)` が3回続けて success: attempt 1 job 148427389780、attempt 2 job 148437706822、attempt 3 job 148441074614（`gh api .../actions/jobs/<id>` の `head_sha` が3つとも 32f4fec、`run_attempt` 1・2・3）。3つのログのどれでも: サーバの lib が `11 passed`（`owner::tests::start_returns_once_the_dictionaries_are_open ... ok`・`owner::tests::a_close_does_not_make_the_next_key_wait_for_a_save ... ok`）、`tests\appcontainer.rs` `2 passed`、`tests\candidates.rs` `21 passed`、`tests\sessions.rs` `9 passed`、TIP の lib `25 passed`、`tests\client.rs` `21 passed; 0 failed`（`e4_key_table_in_process ... ok`・`pipe::e4_key_table_over_the_pipe ... ok`）、protocol `7 passed`、`cargo build ... --release` が「Finished `release` profile」。attempt 1・2 の他のゲートのジョブ（`libsekka (Rust, Windows)`・`libsekka (Rust)`・`fcitx5-sekka (C++)`・`e2e (isolated fcitx5)`・`nix (flakes and the packaged e2e)`・`tools tests (mirror.sh, commitlint)`・`Commit Message Lint`）はすべて success（`gh api .../runs/48338862272/attempts/<n>/jobs`）。failure は `windows-sekka TSF test host (spike, not a gate)` だけで、ゲート外。

検査方式: immutable patch。sidecar は review base 32f4fec（wave 2 の全 landing・wave 3・T010・T011 を含む合成の checkout）。T003〜T007 の landing と task file は cycle 2・3 から変わっていない。`git diff --stat a39cec2 32f4fec -- windows-sekka libsekka fcitx5-sekka e2e` は `windows-sekka/server/src/owner.rs` の1ファイルだけ（T011）で、T003〜T007 の同一性の確かめと各 task の Verify の証拠は `wave-2.cycle2.md`・`wave-2.cycle3.md` のまま再利用する。T011 が触れた `owner.rs` に掛かる T003 のサーバの基準は、上の CI の3回の run で再確認した。

## T003 — パイプのプロトコルを版 2 にして候補のページ・ガイド・プリエディットの状態・候補のクリックを運び、サーバがヒントのキー `;` を接続ごとに渡し、選び直し・文字種・ヒント・ページの打鍵列をサーバの統合テストに足す: pass

- ✅ T003/AC1 — verify.json（T003）に `page_labels_in_process`・`reselect_in_process`・`hint_in_process`・`e5_one_candidate_in_process`・`e6_cancel_twice_in_process`・`e7_unmatched_hint_in_process`・`e9_guide_time_in_process`・`guide_and_candidates_never_together_in_process`・`click_commits_in_process`・`e14_version_one_is_refused_in_process` がすべて ok。`candidates.rs:505-565` に `#[cfg(windows)] mod pipe` で同じ10本の実のパイプの版がある。`protocol/src/lib.rs` の `PROTOCOL_VERSION: u32 = 2`。E14（held-out）: `e14_version_one_is_refused`（`candidates.rs:432-446`）が版 1 の `Hello` に `Response::Error` を確かめ ok。Windows の CI（cycle 2 で着いた）: run 48321535242 の `windows-sekka (Rust, Windows)` の `Running tests\candidates.rs` が attempt 1・2 とも `test result: ok. 21 passed; 0 failed`（10本のプロセス内の版と、`pipe::` の実のパイプの版、それに共通の確認）で、T003 のテストは Windows でも緑。（そのときジョブが赤だった `tip/tests/client.rs` の M023 のテストは、cycle 4 の run 48338862272 で3回とも緑。T004/AC4 と SC7 の行）。
- ✅ T003/AC1・T003/AC5（cycle 4 の回帰の確かめ、T011 が `server/src/owner.rs` を変えたため） — run 48338862272（head 32f4fec、T010・T011 を含む）の `windows-sekka (Rust, Windows)` の attempt 1・2・3（job 148427389780・148437706822・148441074614）のどれでも、サーバの `tests/candidates.rs` が `21 passed`（10本のプロセス内の版と `pipe::` の実のパイプの版）、`tests/sessions.rs` が `9 passed`（`e4_key_table_in_process`・`e14_connections_stay_apart_in_process` を含む）、`tests/appcontainer.rs` が `2 passed`、サーバの lib が `11 passed`。T011 の verify.json（exit 0）でもホストのサーバのテストが通った。T011 の owner.rs の変更は Close の保存を外すだけで、`Call` の `respond` の経路（応答の中身）は変わらない（diff の `Some(session) => session.respond(...)`）。
- ✅ T003/AC2 — `reselect`（`candidates.rs:146-245`）が Ctrl-J・Ctrl-N でページ 1→2→0（最後の次は最初）、Ctrl-P で 2→1（最初の前は最後）、どのページでも先頭を選ぶこと、Enter が `eaten && forward` で確定、Esc・Ctrl-G が Ctrl-J 直後の第1候補に戻り窓を閉じ `Converted`、BackSpace が `Kanj`・`Input`、Ctrl-A/U/I/K/L/E が 漢字・かんじ・カンジ・カンジ・Kanji・Ｋａｎｊｉ、第1候補の表示中の Ctrl-K → カンジ（窓は開かない）を確かめて ok。`fcitx5-sekka/README.md:46-50` の操作表と一致。E5（held-out）: `e5_one_candidate_in_process` ok（1件の語で Ctrl-N・Ctrl-P・Ctrl-J が同じページ・同じプリエディット）。E6（held-out）: `e6_cancel_twice_in_process` ok（戻った後の2度目の Esc・Ctrl-G は第1候補を確定して素通し、README:211 の「戻った後の Esc は第1候補の表示の Esc と同じ」）。
- ✅ T003/AC3 — `session.rs` の `Session::new` が `sekka_context_set_hint_key_with_modifiers(ctx, HINT_KEYSYM, 0)`（`HINT_KEYSYM = 0x3B`、定数は1か所、doc に M026 まで）。`hint`（`candidates.rs:247-278`）が `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J → 感動 の後の `;aida` + Ctrl-J → 間道、途中の Esc で 感動（`Converted`）を確かめ ok。E7（held-out）: `e7_unmatched_hint_in_process` ok。N7: libsekka は T003 の diff に無い（`git show --name-only c5239a7` は windows-sekka と task file だけ）。
- ✅ T003/AC4 — `page_labels`（`candidates.rs:75-143`）がラベル `a. `〜`l. `・先頭の選択・`first_index` 0・`s` での確定（`forward: false`）・最後のページはある候補の数だけラベル（`labels(n)`）を確かめ ok。`e9_guide_time`・`guide_and_candidates_never_together`・`click_commits` も ok。
- ✅ T003/AC5 — verify.json の `sessions.rs` の `e4_key_table_in_process`・`e14_connections_stay_apart_in_process` などが ok、`sessions.rs` の diff は `..Output::default()` の1行だけで期待は不変。Verify の `cargo fmt --all --check`・ホストと `x86_64-pc-windows-msvc` の clippy・`cargo test --workspace` が exit 0。Verify の grep で `server/src` に `sekka::capi` 以外の libsekka の経路が無く、`session.rs`・プロトコルに出力・ファイル・ネットワークの処理が無い（N2）。追加の `unsafe` はすべて直前に `// SAFETY:`（`session.rs` の diff）。
- ✅ T003/IF1 — サーバが呼ぶ `sekka_context_get_preedit_state`・`get_page_start`・`get_page_candidate_count`・`get_page_count`・`get_current_page`・`get_page_label`・`set_hint_key_with_modifiers` と `SEKKA_PREEDIT_INPUT`・`SEKKA_PREEDIT_CONVERTED` の使い方（`session.rs` の diff の `preedit_state`・`candidate_page`）が T002 の `capi.rs` の形（`*mut SekkaContextFfi`・`c_int`・`*mut c_char`）と一致し、ホストと Windows ターゲットでコンパイルが通る。12関数と3定数は review base の `capi.rs` にある（wave 2 は `libsekka/src` を変えていない: 前のレビューの `git log c7bb533..fa81a2d -- libsekka/src` は wave 1 の 67582fc だけで、fa81a2d..8bb10e5 も `libsekka/src` に触れない）。
- ✅ T003/IF2 — 意味の総則（n・k・i、開いている = n > 0）に沿って使っている: 窓の開閉は `get_page_start` の -1 を `u32::try_from(start).ok()?` で `None` にして判断し、サーバ自身はページの算術を持たない（N1）。
- ✅ T003/IF3 — `get_page_start` の値をそのまま `first_index` と `get_candidates` の offset に使う（`candidate_page`）。`page_labels_in_process` で 2ページ目の `first_index` 7・3ページ目の 14 を確認、ok。
- ✅ T003/IF4 — `get_page_candidate_count` の値をそのまま候補の取得数と `slots` の長さに使う。最後のページが 7 件未満になることを `page_labels_in_process` が確かめ ok。
- ✅ T003/IF5 — `get_page_count` を `CandidatePage.page_count` にそのまま写す。`page_labels_in_process` が 15 件の読みで 3 を確かめ ok。
- ✅ T003/IF6 — `get_current_page` を `CandidatePage.page` にそのまま写す。`reselect_in_process` がページ 1→2→0→2→1 を確かめ ok。
- ✅ T003/IF7 — `get_page_label(ctx, position)` を position 0..written で呼び `take_string`（`sekka_free_string`）で解く。`page_labels_in_process` が `a. `〜`l. ` と最後のページの短いラベル列を確かめ ok。
- ✅ T003/IF8 — サーバは UI のページ送り（`next_page`・`prev_page`・`select_page`）を呼ばない（ページの移動は Ctrl-J/N/P のキーで libsekka が行う）。関数は T002 が足し wave 1 の `e13_` で確認済み。T003 の契約の上では使う側の義務は無い。
- ✅ T003/IF9 — `get_preedit_state` の 0/1/2 を `PreeditState::{Empty, Input, Converted}` に写す（`preedit_state`、既知でない値は `Empty`）。`page_labels_in_process` の `Converted`/`Empty`、`reselect_in_process` の BackSpace 後の `Input` が ok。
- ✅ T003/IF10 — サーバは `set_sands` を呼ばない（Windows の SandS は M026 の設定まで無し）。関数は wave 1 で確認済み。
- ✅ T003/IF11 — サーバは `set_sticky_key` を呼ばない。関数は wave 1 で確認済み。
- ✅ T003/IF12 — `Session::new` が `sekka_context_set_hint_key_with_modifiers(ctx, 0x3B, 0)`（修飾無し）で呼び、`hint_in_process` で絞り込みが効く（ok）。
- ✅ T003/IF13 — `protocol/src/lib.rs` の diff が契約どおり: `PROTOCOL_VERSION = 2`、`Request::Click { index: u32 }`、`PreeditState { Empty(default), Input, Converted }`、`CandidatePage` の6項目、`Guide { text, remaining_ms }`、`Output` に `state`・`candidates`・`guide`。`Click` の応答は `eaten: false`・`forward: false` の `Response::Output`（`session.rs` の `click`）。`frame_` の往復テストに新しい項目を足して ok。`guide_and_candidates_never_together_in_process` が両方 `Some` にならないことを確かめ ok。

Warnings (non-blocking):
- 「`session.rs` が毎応答でガイド（`sekka_context_get_guide`）と候補のページを作るので TIP の 100ms を超えた」という見立ては、Windows の CI で落ちた打鍵については当たらない（冒頭の原因の調べ: 落ちたのはガイドの窓も候補の窓も閉じた新しいセッションの最初の打鍵で、`guide_text_at` は `guide_remaining_at(now)?` で、`candidate_page` は `get_page_start` の -1 ですぐ返る）。ただしガイドの窓が開いている間（変換キーの後の 30 秒）は、`ProcessKey`・`Click` のたびに `build_conversion` が1回走る。本番の辞書（SKK-JISYO.L 由来）での1打鍵あたりの時間は計っていないので、M005 相当の計測（憲章 IV の Ctrl-J から composition の更新まで 100ms 以下）のときに、ガイドの窓の中の打鍵も見ること。

Contract violations (blocking):
- none

## T004 — TIP に自前の候補ウィンドウ（owned window・GDI・GetTextExt の近くに置く純粋関数・EVENT_OBJECT_IME_*・ITfCandidateListUIElement）とクリックでの確定を足し、プロトコル版 2 の表示のスナップショットを写す: pass

- ✅ T004/AC1 — verify.json（T004）に `view_candidates_are_the_servers_page_in_process`・`view_edit_carries_the_preedit_state_in_process`・`click_commits_the_clicked_candidate_in_process`・`click_without_the_server_keeps_the_preedit_in_process` が ok。`client.rs` の diff の `View` はサーバの `Output.candidates`・`guide` をそのまま入れ（`action`）、`Client::click` は `Request::Click` を1つ送る。TSF の層は `popup.rs` の `rows` が候補をサーバの順に `label + candidate` で縦に並べ、`candidate_ui.rs` の `present` → `redraw` → `popup::show`。E2（held-out）: `placement::tests::e2_*` 8本（右端・下端・右下・上下どちらにも入らない・幅超え・左と上のモニタの負の座標）が ok。メモ帳での見え方は手確認（`M024-SC1-1`）で未着（pending）。
- ✅ T004/AC2 — `candidate_ui.rs` に `ITfCandidateListUIElement_Impl`・`ITfCandidateListUIElementBehavior_Impl`、`present` で `BeginUIElement`（借用を外して呼ぶ）・`UpdateUIElement`、`close` で `EndUIElement`。`Show(FALSE)`・`pbShow` FALSE は `state.shown = false` になり `redraw` が `popup::hide()`（N4）。`popup.rs` の `show`・`hide`・`destroy` が `EVENT_OBJECT_IME_SHOW`・`CHANGE`・`HIDE` を `NotifyWinEvent` で出す。Verify の grep で DPI の API 無し。`register.rs` に `GUID_TFCAT_TIPCAP_UIELEMENTENABLED`（既存の3つは不変）。`mod.rs` の diff でフォーカス移動・`OnKillThreadFocus`・`OnCompositionTerminated`・`finish_composition`・`Deactivate` が `close_views`/`close_candidates` を呼ぶ。
- ✅ T004/AC3 — `popup.rs` の `create` が `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE` と owner 付きの `WS_POPUP`、`SetWindowPos(..., SWP_NOACTIVATE)`・`ShowWindow(SW_SHOWNOACTIVATE)`、`window_proc` が `WM_MOUSEACTIVATE` に `MA_NOACTIVATE`、`WM_LBUTTONDOWN` を食べて `WM_LBUTTONUP` でクリックを処理（N3）。Edge でのフォーカスの保持は手確認（`M024-SC5-1`）で未着（pending）。
- ✅ T004/AC4（前半、E14 の TIP の側） — `e14_version_error_passes_keys_and_tells_once` が Linux の verify.json と Windows の CI の両 attempt で ok（版 1 しか話さない偽のサーバで素通しと `SERVER_DOWN_NOTICE` 1回）。`tip/tests/client.rs` の diff は既存の期待を変えていない（追加だけ）。
- ✅ T004/AC4（後半、M023 の `tip/tests/client.rs` の既存のテストが期待を変えずに通る） — Windows の CI の run 48338862272（head 32f4fec、T010・T011 を含む）の `windows-sekka (Rust, Windows)` が3回続けて success（attempt 1 job 148427389780・attempt 2 job 148437706822・attempt 3 job 148441074614）で、3回とも `tests\client.rs` が `21 passed; 0 failed`（cycle 3 で落ちた `e4_key_table_in_process`、`pipe::e4_key_table_over_the_pipe`、cycle 2 で落ちた `a_server_notice_is_shown_once`・`a_down_server_is_told_at_the_first_passed_key`・`pipe::e10_` を含む全部）、TIP の lib `25 passed`。`tip/tests/client.rs` と `KEY_BUDGET`（`tip/src/client.rs:29`）は T010・T011 で変わっていない（T011 の diff は `owner.rs` だけ、`git diff --stat a39cec2 32f4fec` で確認）。原因の修正: T011 で `Command::Close` が `save_user_dict` を呼ばなくなり（利用者の裁定「sled の自動の書き出しに任せる (recommended)」どおり、保存は `run` の末尾の Shutdown だけ）、回帰テスト `a_close_does_not_make_the_next_key_wait_for_a_save` が 3回の CI と T011 の verify.json で ok。E14（TIP の側）の `e14_version_error_passes_keys_and_tells_once` も3回とも ok（21 本の中）。
- ✅ T004/AC5 — `client.rs`・`popup.rs`・`candidate_ui.rs` に並べ替え・絞り込みが無い（`sort`・`retain`・`filter` の grep で候補に掛かるものが無い、N1）。Verify の grep で `tip/src` に `println!`・`std::fs`・`OutputDebugString` が無い（N2）。Verify の fmt・ホストと `x86_64-pc-windows-msvc` の clippy・test が exit 0。`unsafe` はすべて直前8行以内に `// SAFETY:`（`tip/src` 全体を走査）、COM のメソッドは `guard` で包むか、包まないもの（`SetPageIndex`・`SetSelection`・`Abort` の `E_NOTIMPL`）はパニックしうる処理を持たない。`window_proc` は `catch_unwind`。`sekka_tip.dll` の Windows でのビルド: run 48321535242 の両 attempt で `cargo build --workspace --release --locked` が 「Finished `release` profile」、続く C ランタイムの import の検査（`target/release/sekka_tip.dll`・`sekka-server.exe`）も通った（ログの `sekka_tip.dll imports:`）。
- ✅ T004/IF1 — TIP が使うプロトコルの型（`CandidatePage`・`Guide`・`PreeditState`・`Request::Click`・`Output` の新しい項目）は T003 が定義した形そのままで（`client.rs` の import と `action`）、ホストと Windows ターゲットでコンパイルが通る。
- ✅ T004/IF2 — `client.rs` に `Edit.state: PreeditState`、`#[derive(Debug, Clone, Default, PartialEq, Eq)] pub struct View { candidates, guide }`、`KeyAction.view`、`pub fn click(&mut self, index: u32) -> KeyAction`。`placement.rs` に `Rect` と `pub fn popup_position(anchor, width, height, work_area) -> (i32, i32)`。`popup.rs` に `Content { Candidates, Text }`・`show(&Content, Rect, HWND)`・`hide()`（`show` は同じ窓の中身を入れ替え SHOW/CHANGE、`hide` は HIDE）。`Edit` は状態の変化でも出す（`apply` の条件に `output.state == self.state`）。

Warnings (non-blocking):
- `GetCurrentPage` は常に 0、`GetPageIndex` は1ページとして答える（Approach が許す「1つの `CandidatePage` を1ページとして」の読み）。UILess のアプリが手元に無く、実機では未確認。

Contract violations (blocking):
- none

## T005 — fcitx5-sekka を libsekka の入口（sekka_context_handle_key・set_trigger_keys）と新しいページ・ラベル・キーの設定の関数に乗り換え、fcitx5-sekka/src/ から判断を除く（E2E は変えずに通す）: pass

- ✅ T005/AC1 — `sekka.cpp` の diff: `keyEvent` は `sekka_context_handle_key(ctx_, keysym, modifiers, isRelease ? 1 : 0)` を1回呼ぶだけ、`applyKeyOptions` は `set_trigger_keys`（`sym`・`states` を平らに）→ `set_sands` → `set_sticky_key` → `set_hint_key_with_modifiers` → `set_selection_keys` に値を写すだけ。Verify の grep で `checkKeyList`・`normalizedTriggerKeys`・`spaceIsTrigger`・`KeyStates()`・`sekka_context_trigger(`・`process_key_event(`・`set_key_options(` が `sekka.cpp` に無く、`pageSize_`・`pageStart_`・`selectionKeys_`・`". "`・`kDefaultSelectionKeys` が `sekkacandidatelist.*` に無い。`SekkaCandidateList` はページの先頭・件数・総ページ・現在ページ・ラベルを libsekka から読み、`next`・`prev`・`setPage` は `next_page`・`prev_page`・`select_page`。Verify の `git diff --quiet c7bb533 -- e2e` が通り、verify.json に `398 passed`（E2E 全部、期待値不変、N5）。
- ✅ T005/AC2 — `frontend_abi_test.cpp`（7本、`CMakeLists.txt` に追加）が verify.json で `FrontendAbiTest.*` 全部 Passed、`100% tests passed, 0 tests failed out of 127`。既存の GoogleTest の diff は `selection_keys_test.cpp` のコンストラクタの引数だけ（期待値の行は不変）、`candidate_list_test.cpp` は無変更。
- ✅ T005/AC3 — `sekka.h` の diff は追加だけ（T002 の12関数・`SekkaPreeditState` の3定数・M023 の4関数）で、既存の宣言で消えたのは `SekkaEngine::normalizedTriggerKeys`（C ABI ではないメンバ）だけ。Verify の grep で `set_key_options`・`process_key_event`・`trigger` の宣言が残る。`fcitx5-sekka/CMakeLists.txt:33` の `-Wall -Wextra -Werror` でビルドが通った（ctest まで到達）。
- ✅ T005/IF1 — `sekka.h` の12関数の宣言が契約の C の宣言と同じ形（`int ...(SekkaContextFfi *ctx)`・`char *sekka_context_get_page_label(SekkaContextFfi *ctx, int position)`・`uint32_t keysym, uint32_t modifiers`）と3定数（`enum SekkaPreeditState` の 0/1/2）で、`cargo cinstall` した libsekka にリンクして ctest が通った。
- ✅ T005/IF2 — 意味の総則に沿って使う: 窓が閉じているとき `get_page_start` の -1・件数 0 で一覧を空にする（`loadCandidates`）。
- ✅ T005/IF3 — `get_page_start` を `pageHead_` にそのまま入れ、`cursorIndex()` は `selectedIndex_ - pageHead_`。`FrontendAbiTest.PageAndLabelsWithTheDefaultKeys`・`PagesWhileTheWindowIsClosed` が Passed。
- ✅ T005/IF4 — `get_page_candidate_count` を一覧の件数にそのまま使う（`loadCandidates`）。同じテストが Passed、E2E の `test_candidate_paging.py` 21 件 pass。
- ✅ T005/IF5 — `get_page_count` を `totalPages()` にそのまま返す。`hasNext` は「現在ページ + 1 < 総ページ」。
- ✅ T005/IF6 — `get_current_page` を `currentPage()` にそのまま返す。`hasPrev` は「現在ページ > 0」。`selection_keys_test.cpp` の `TheListShowsThePageOfTheSelectedCandidate`（期待値不変）が通る。
- ✅ T005/IF7 — `get_page_label(ctx_, i)` をラベルにし、`sekka_free_string` で解く（NULL なら空）。`". "` の連結は無い（Verify の否定の grep）。`LabelsAndPageSizeFollowTheKeys`（`1. `・`2. `、期待値不変）が通る。
- ✅ T005/IF8 — `next()`・`prev()`・`setPage()` が `sekka_context_next_page`・`prev_page`・`select_page` を呼び、戻り値 0 なら何もしない（`afterMove(false)`）、1 なら作り直して呼び返す。`FrontendAbiTest.UiPageMovesStopAtTheEnds`・`SelectionKeysTest.UiPageMoveMovesLibsekkaSelection` が Passed。
- ✅ T005/IF9 — `sekka_context_get_preedit_state` は fcitx5-sekka の本体では使わず（fcitx5 の表示に状態は要らない）、`FrontendAbiTest.PreeditState` が手書きの宣言から呼んで 0/1/2 を確かめ Passed。
- ✅ T005/IF10 — `applyKeyOptions` が `sekka_context_set_sands(ctx, sands ? 1 : 0)`。`FrontendAbiTest.SandsAndTriggerKeysInEitherOrder` が Passed、E2E の SandS のテストが期待値不変で pass（398 passed）。
- ✅ T005/IF11 — `sekka_context_set_sticky_key(ctx, sym, states)`（修飾を落とさず渡す）。`FrontendAbiTest.StickyAndHintKeysWithModifiersAreOff` が Passed。
- ✅ T005/IF12 — `sekka_context_set_hint_key_with_modifiers(ctx, sym, states)`。同じテストと E2E の `test_hint_narrowing.py`・`test_hint_after_conversion.py` が pass。
- ✅ T005/IF13 — M023 の4関数の宣言（`set_trigger_keys(..., const uint32_t *keys, uintptr_t count)`・`handle_key`・`query_key(const SekkaContextFfi *...)`・`sekka_keysym_from_windows_key` の8引数）が `capi.rs` の実物に合い、`set_trigger_keys` は組の数（`triggerKeys.size()`）を渡す。`FrontendAbiTest.TriggerKeysOfTheEntryPoint` が Passed。
- ✅ 判断（2）の確認: `nextCandidate`・`prevCandidate` は libsekka の選択を `sekka_context_select_candidate(今の index ± 1)` で動かし、動いたら作り直して `onSelect_`（`checkAndCommit` と `updatePreedit`）を呼ぶ。これは T005 Approach の文言（「libsekka の選択を1つ動かす既存の関数（`sekka_context_select_candidate` に libsekka の今の index ± 1 を渡す）」）どおりで、前の「ハイライトだけ動かして libsekka の選択と表示がずれる」形より、libsekka の状態をそのまま写す（憲章 III）に近い。並べ替え・絞り込みは無い。`e2e/` は不変で 398 passed、`candidate_list_test.cpp` の `nextCandidate` → `cursorIndex() == 1` も不変で通る。

Warnings (non-blocking):
- `keyEvent` から `key.isModifier()` の早期 return も除かれ、修飾キーだけの打鍵も `sekka_context_handle_key` に渡る（libsekka は `is_lone_modifier_key` で 0 を返し何も変えない、`capi.rs:2208-2216`）。押下では未消費の後段（候補一覧の付け直しなど）が修飾キーでも走るようになった。E2E 398 passed で観測できる違いは無いが、Approach に明記の無い変更。
- `nextCandidate`/`prevCandidate` がプリエディットも更新するようになった点は、fcitx5 の CursorMovable を呼ぶ UI（矢印キーを UI に回すフロントエンドなど）での見え方の変化で、E2E はこの経路を打鍵しない。
- clang-format は環境に無く未実行（Log）。憲章 原則 I はマージ前に手元で通すことを求める。

Contract violations (blocking):
- none

## T006 — libsekka の日英の README に C ABI の節を作り、この milestone で足した関数と M023 の4関数を書く: pass

- ✅ T006/AC1 — `libsekka/README.md` と `README.en.md` に `## C ABI` の節があり（「構成」と「インストール」の間）、12関数と M023 の4関数が両方にある。Verify（exit 0）の python が節の中の `sekka_` の関数名の集合に16関数が含まれることを確かめた。
- ✅ T006/AC2 — 同じ Verify が日英の見出しの階層の並びの一致と、節の `sekka_` の関数名の集合の一致を確かめて通った。
- ✅ T006/AC3 — 読み合わせ: ページの式（`(i / k) * k`・`min(k, n - start)`・`(n + k - 1) / k`・`start / k`）、ラベル `"a. "`〜`"l. "`、UI のページ送りが何も確定せず動けなければ 0、`set_sands` が `space_is_trigger` を変えない、修飾付きの sticky・ヒントのキーは無効で 0、プリエディットの状態 0・1・2 と単語登録中の扱い、M023 の4関数（`handle_key` の振り分けの順、`query_key` の3値、`sekka_keysym_from_windows_key` の8引数と 1/0）が T002 の Interface contract と `capi.rs` の doc と食い違わない。`git show --numstat ff5c4bf` で README は追加だけ（削除 0）、SONAME の行は不変。
- ✅ T006/IF1 — README の12関数と3定数の C の宣言が契約の C の宣言の文字列と同じ（`int sekka_context_get_page_start(SekkaContextFfi *ctx);` など、`SEKKA_PREEDIT_EMPTY`（0）・`INPUT`（1）・`CONVERTED`（2））。型名とヘッダの食い違いは下の Warnings。
- ✅ T006/IF2 — 「候補のページとラベル」の冒頭が n・k・i の定義と「単語登録の中では一番内側の段に従う」「開いているのは n > 0」を書く。
- ✅ T006/IF3 — `get_page_start`: `(i / k) * k`、何も選んでいなければ 0、閉じている・NULL・パニックは -1（README と契約が一致）。
- ✅ T006/IF4 — `get_page_candidate_count`: `min(k, n - start)`、失敗は 0。
- ✅ T006/IF5 — `get_page_count`: `(n + k - 1) / k`、失敗は 0。
- ✅ T006/IF6 — `get_current_page`: `start / k`（0 始まり）、失敗は -1。
- ✅ T006/IF7 — `get_page_label`: 選択キーの position 番目の1文字 + `". "`、既定 `"a. "`〜`"l. "`、範囲外・失敗は NULL、`sekka_free_string` で解く。
- ✅ T006/IF8 — `next_page`・`prev_page`・`select_page` の条件（`start + k < n`・`start > 0`・`0 <= page * k < n`）、何も確定しないこと、動けないときと失敗で何も変えず 0。
- ✅ T006/IF9 — `get_preedit_state` の 0/1/2 の条件（空・入力中・第1候補を置いているか選び直し中）と単語登録中の扱い、NULL・パニックは `SEKKA_PREEDIT_EMPTY`。
- ✅ T006/IF10 — `set_sands`: SandS だけを変え、sticky・ヒント・`space_is_trigger` を変えない、押されたままの Space と保留の sticky を捨てる、新しいコンテキストは無効、1/0。
- ✅ T006/IF11 — `set_sticky_key`: 修飾付きは無効にして 0、`keysym` 0 は無効にして 1、ほかは `set_key_options` の `sticky_keysym` と同じ受け付け、ヒントと同じキーなら sticky が勝つ。
- ✅ T006/IF12 — `set_hint_key_with_modifiers`: 修飾無しは `set_hint_key` と同じ（戻り値も）、修飾付きは無効にして 0。
- ✅ T006/IF13 — M023 の4関数の宣言が契約の形（`uintptr_t count`、`const SekkaContextFfi *`、8引数）と意味（0〜16 の組、`handle_key` の振り分けの順、`query_key` の3値、`keysym_from_windows_key` の 1/0）で書かれている。

Warnings (non-blocking):
- 判断（3）: README は型を `SekkaContextFfi *` と書くが、README 自身が案内する `cargo cinstall` のヘッダ `include/sekka/sekka.h` は cbindgen の `[export] prefix = "Sekka"` により `SekkaSekkaContextFfi` を宣言している（review base の `libsekka/cbindgen.toml` は不変）。これは契約文（「cbindgen のヘッダと `fcitx5-sekka/src/sekka.h` に同じ形で出る」）自体の誤りで、T006 は契約どおりに書いたので fail にはしない。作者の裁定「1（cbindgen の設定でヘッダの型名を SekkaContextFfi に直す task を M024 に足す）」（2026-12-09、plan build-repair）で、ヘッダの側を直す T009（wave 3、`libsekka/cbindgen.toml`・`libsekka/tests/c/header_check.c`・`.github/workflows/ci.yml`、PLAN の `| SC8 | T009 | AC1 |`）が追う。README の側は変えない。

Contract violations (blocking):
- none

## T007 — TIP に表示属性（入力中と変換対象）とリアルタイムのガイド（同じポップアップ・窓のタイマー・ITfToolTipUIElement）を足し、手順書に M024 の確認の表を書く（DOCS-AUDIT: pass

- ✅ T007/AC1 — `windows-sekka/docs/manual-check.md` の `## M024 の確認の表` に `M024-SC1-1`（候補ウィンドウの位置・ラベル・1ページ7件・先頭の選択・`s` で確定・改行無し）と `M024-SC1-2`（クリックで確定）がある（Verify の行の grep が通る）。作者の記録と Windows の CI の run は未着（pending）。
- ✅ T007/AC2 — `M024-SC2-1`〜`M024-SC2-9` がメモ帳と Edge での Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter・Esc・Ctrl-G・BackSpace・Ctrl-A/U/I/K/L/E と第1候補の表示中の Ctrl-K → カンジ を、T003 の `reselect` で確かめた値（ページ先頭の選択、Esc・Ctrl-G で Ctrl-J 直後の候補、BackSpace で `Kanj`）と同じ期待で持つ。
- ✅ T007/AC3 — `M024-SC3-1`〜`M024-SC3-3` が `Kandou;aida` + Ctrl-J → 間道、`Kandou` Ctrl-J の後の `;aida` + Ctrl-J → 間道、途中の Esc で 感動 を持つ（T003 の `hint` と同じ）。
- ✅ T007/AC4 — `display_attr.rs` に `ITfDisplayAttributeProvider`（`TextService` が実装）と2つの `ITfDisplayAttributeInfo`（`TF_ATTR_INPUT` 点線・`TF_ATTR_TARGET_CONVERTED` 太い実線、`TF_CT_NONE`）、`Atoms::for_state` が `Edit.state` だけで属性を選び `Empty` は付けない。`edit.rs` の `set_attribute` が `GUID_PROP_ATTRIBUTE` を `SetValue`/`Clear`。`register.rs` に `GUID_TFCAT_DISPLAYATTRIBUTEPROVIDER`。ガイドは `guide_ui.rs` の `ITfToolTipUIElement`（Begin/Update/End、`Show(FALSE)` なら描かない）と `popup::hide_after`（HWND に `SetTimer`、`WM_TIMER` で `expire` → `hide`（`KillTimer`）→ 期限の通知で `EndUIElement` だけ）。verify.json（T007）で `state_follows_input_conversion_and_commit_in_process`・`guide_is_the_servers_and_gives_way_to_the_candidates_in_process` が ok。E8（held-out）: タイマーの経路（`popup.rs` の `expire`、`mod.rs` の `guide_expired`、`guide_ui.rs` の `expired`）に `RequestEditSession` も文書の書き込みも無く、フォーカス移動では `close_guide` が隠すだけ（C2）。手順書に `M024-E8` の行があり、作者の記録は未着（pending）。E9（held-out）: T003 の `e9_guide_time_in_process` が ok（残り時間 0 < ms ≤ 30000、次の打鍵で置き換わる）、`hide_after` は同じ id で張り直す。手順書に `M024-E9` の行があり、作者の記録は未着（pending）。
- ✅ T007/AC5 — `M024-SC5-1` が Edge のテキスト欄でラベルのキー・Ctrl-N・Ctrl-P の後のラベルのキー・クリックの間のフォーカスの保持と候補ウィンドウが前面に出ないことを持つ。作者の記録は未着（pending）。
- ✅ T007/AC6 — Verify の `! grep -nE 'M00[256]'` と `M027`・`M028`・`同じ artifact`・`SC3-1` の grep が通った。diff で冒頭の文が「M024 で足した」に、辞書の行が M027、署名の行が M028 に直り、`### M024 の記録` の欄があり、M023 の表と `### M023 の記録` は残る。
- ✅ T007/AC7 — Verify の grep で `tip/src` に出力・ファイル・DPI の API が無い（N2）。候補もガイドも `shown` が偽なら描かない（`candidate_ui.rs` の `redraw`、`guide_ui.rs` の `redraw` と `Show`、N4）。fmt・ホストと `x86_64-pc-windows-msvc` の clippy・test が exit 0。追加の `unsafe` は直前に `// SAFETY:`、COM のメソッドは `guard`（包まない `SetAttributeInfo` の `E_NOTIMPL` と `Reset` はパニックしうる処理を持たない）。`RefCell` の借用は `BeginUIElement`・`popup::show`・クリックと期限のハンドラの前に外している（`candidate_ui.rs:115-122` の scope、`redraw` は値を写してから呼ぶ、`popup.rs:453`・`:466` は handler を取り出してから呼ぶ）。
- ✅ T007/IF1 — TIP はプロトコルの `Guide`・`PreeditState`・`CandidatePage` を T003 の形のまま使い（`mod.rs` の `present` が `View` の `candidates` を優先、`guide` を次、両方 `None` で隠す）、コンパイルが通る。
- ✅ T007/IF2 — T004 の `client::View`・`Edit.state`・`placement::Rect`・`popup::Content::Text` を使う（`guide_ui.rs` の `popup::show(&Content::Text(text), anchor, owner)`、`edit.rs` の `Edit.state`）。T004 の `Content::Text` の `#[allow(dead_code)]` は外された。

Warnings (non-blocking):
- SC1〜SC5・E8・E9 の合否は、作者の仮想環境での記録（手順書の M024 の記録欄）が要る。記録は未着（pending）。Windows の CI は run 48338862272（head 32f4fec）の3回の attempt で `windows-sekka (Rust, Windows)` が緑で、T007 が足した `guide_is_the_servers_and_gives_way_to_the_candidates_in_process`・`state_follows_input_conversion_and_commit_in_process` も `tests\client.rs` の `21 passed` の中で ok。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC1・T007/AC1）: サーバのページをそのまま持つ `View` と GDI の owned window への写し（`view_candidates_are_the_servers_page_in_process` ok）、手順書の `M024-SC1-1`・`M024-SC1-2`。E1（held-out）: wave 1 の `capi.rs` の `e1_` に加え、T003 の `page_labels_in_process` が最後のページのラベル数を確かめ ok。E2（held-out）: `placement::tests::e2_*` 8本 ok。N1（judgment）: サーバ（`session.rs` の `candidate_page`）と TIP（`client.rs` の `action`、`popup.rs` の `rows`）は libsekka の順・ラベルのまま写し、並べ替え・絞り込み・省略のコードが無い。N4（judgment）: `Show(FALSE)`/`pbShow` FALSE で `shown` が偽になり自前の窓は描かない（`candidate_ui.rs` の `present`・`redraw`）。メモ帳での見え方とクリックの実機の確かめ（作者の記録）は未着（pending）で、ここでは met としない。

### SC2 — メモ帳と Edge で、候補ウィンドウの表示中に Ctrl-J・Ctrl-N（最後の次は最初）・Ctrl-P（最初の前は最後）・Enter（確定して改行）・Esc と Ctrl-G（選び直しを始める前の候補に戻る）・BackSpace（候補ウィンドウを閉じてローマ字の最後の1文字を消す）・Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E（漢字・ひらがな・カタカナ・カタカナ・半角英字・全角英字の候補）が、fcitx5-sekka の README の選び直しの操作表と同じ結果になる。第1候補の表示中の `Kanji` Ctrl-J Ctrl-K → カンジ も同じになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T003/AC2・T007/AC2）: サーバの `reselect_in_process` が README の操作表どおりの全キーを確かめ ok、手順書に `M024-SC2-1`〜`M024-SC2-9`。E5（held-out）: `e5_one_candidate_in_process` ok。E6（held-out）: `e6_cancel_twice_in_process` ok。実のパイプの版の Windows の CI は run 48338862272 の3回で `tests\candidates.rs` `21 passed`。メモ帳と Edge の実機の結果（作者の記録）は未着（pending）。

### SC3 — メモ帳と Edge で、`Kandou;aida` + Ctrl-J → 間道 と、`Kandou` Ctrl-J の後に `;aida` + Ctrl-J → 間道、その途中の Esc で 感動 に戻ることが、fcitx5-sekka の README と同じ結果になる（Windows のヒントのキーは、M026 の設定までサーバの定数 `;` を接続ごとに libsekka に渡す）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T003/AC3・T007/AC3）: サーバが接続ごとに `;` を `sekka_context_set_hint_key_with_modifiers` で渡し、`hint_in_process` が3つの打鍵列を確かめ ok、手順書に `M024-SC3-1`〜`M024-SC3-3`。E7（held-out）: `e7_unmatched_hint_in_process` ok。N7（judgment）: libsekka のコンテキストの既定は wave 2 のどの commit も触れていない（T003〜T007 の `git show --name-only` に `libsekka/src` が無い。T006 は README だけ）。実機の結果は未着（pending）。

### SC4 — メモ帳と Edge で、入力中のプリエディットと変換対象のプリエディットの見た目（表示属性）が違い、リアルタイムのガイドが出て時間で消える。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T007/AC4）: 表示属性（`TF_ATTR_INPUT` 点線・`TF_ATTR_TARGET_CONVERTED` 太線、`Edit.state` だけで選ぶ）、ガイドのポップアップと窓のタイマー（`SetTimer`/`WM_TIMER`/`KillTimer`、非同期の edit session 無し、C2）、`state_` と `guide_` のテスト ok、手順書に `M024-SC4-1`・`M024-SC4-2`。E8（held-out）: タイマーとフォーカス移動の経路が文書に書かず隠すだけであることをコードで確認、`M024-E8` の作者の記録は未着（pending）。E9（held-out）: `e9_guide_time_in_process` ok、`M024-E9` の作者の記録は未着（pending）。N2（judgment）: `tip/src`・`server/src/session.rs`・プロトコルに出力・ファイル・ネットワークの処理が無い（Verify の grep と本レビューの grep）。

### SC5 — Edge で候補ウィンドウがフォーカスを奪わず、候補を選ぶ間（ラベルのキー・Ctrl-N・Ctrl-P・クリック）も入力欄のフォーカスが保たれる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 2 の持ち分（T004/AC3・T007/AC5）: owned window、`WS_EX_NOACTIVATE`・`WS_EX_TOOLWINDOW`・`WS_EX_TOPMOST`、`MA_NOACTIVATE`、`SWP_NOACTIVATE`・`SW_SHOWNOACTIVATE`、クリックは `WM_LBUTTONUP` で処理（`popup.rs`）。手順書に `M024-SC5-1`。Edge での実機の確かめ（作者の記録）は未着（pending）。

### SC6 — fcitx5-sekka が新しい入口とページ・ラベル・sticky とヒントのキーの関数に乗り換えた後で、`fcitx5-sekka/src/` に次の判断が残っていない: 変換キーの集合との比較（変換キーの判定）、`space_is_trigger`、SandS の Space の先回し、sticky・ヒントのキーの修飾付きを 0 に落とす判断、候補のページの先頭・件数の計算とラベルの組み立て（最終レビューがこの5つを `fcitx5-sekka/src/` で探し、該当する処理が libsekka の関数の呼び出ししか無いことを確かめる）。そのうえで `e2e/` の既存のテストが期待値を変えずに全部通り、Linux の既存の CI のジョブが緑のまま。: pass
- ✅ T005/AC1: `fcitx5-sekka/src/` の5つの判断（変換キーの集合との比較、`space_is_trigger`、SandS の Space の先回し、修飾付きの sticky・ヒントのキーを 0 に落とす判断、ページの先頭・件数の計算とラベルの組み立て）が libsekka の関数の呼び出しに置き換わった（Verify の否定の grep と diff）。`e2e/` は base c7bb533 から不変で 398 passed、ctest 127 passed（N5）。Linux の CI のジョブの緑は PR の CI で final に見る。

### SC7 — `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。: pass
- ✅ wave 2 の持ち分（T003/AC1）: サーバの統合テスト（ページ・ラベル・選び直し・文字種・ヒント・E5・E6・E7・E9・クリック・E14）は Linux のプロセス内の接続で全部 ok、Windows の CI の run 48321535242 でも `tests\candidates.rs` が両 attempt で `21 passed`（実のパイプの版を含む）。E12・E13（held-out）は wave 1 の `capi.rs` の `e12_`・`e13_` で ok。E14（held-out）: `e14_version_one_is_refused`（サーバの側、Windows でも ok）と `e14_version_error_passes_keys_and_tells_once`（TIP の側、Windows でも ok）。N6（judgment）: wave 2 は `libsekka/src/capi.rs` を変えていない（`git diff --stat 8cd034f 09b33e2 -- libsekka/src` は空）。
- ✅ Windows の CI のジョブが緑: run 48338862272（head 32f4fec = review base、T010・T011 を含む）の `windows-sekka (Rust, Windows)` が attempt 1・2・3（job 148427389780・148437706822・148441074614）で3回続けて success。3回ともサーバの統合テスト（`tests\candidates.rs` `21 passed`：ページ・ラベル・選び直し・文字種・ヒント・E5・E6・E7・E9・クリック・E14 の打鍵列と実のパイプの版、`tests\sessions.rs` `9 passed`、`tests\appcontainer.rs` `2 passed`）、サーバの lib `11 passed`、TIP の `tests\client.rs` `21 passed; 0 failed`、TIP の lib `25 passed`。attempt 1・2 の `libsekka (Rust, Windows)`（`capi.rs` の単体テストを Windows で含む）も success。失敗は `windows-sekka TSF test host (spike, not a gate)` だけでゲート外。E12・E13（held-out）は wave 1 の `capi.rs` の `e12_`・`e13_` で ok（`libsekka (Rust)`・`libsekka (Rust, Windows)` が同じ run で success）。

### SC8 — libsekka と fcitx5-sekka の版が上がり、fcitx5-sekka の libsekka の要求版がそれに合い、`windows-sekka/Cargo.lock` の sekka の版も同じ版に合って Windows の CI が `--locked` で通る（`tools/bump_version.py` がこれを書き換える。windows-sekka の git 依存のタグ `v0.13.0` は M028 の公開まで据え置く）。libsekka の日英の README に C ABI の節があり、この milestone で足した関数と M023 で足した4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）が同じ内容で書かれている。: pass
- ✅ wave 2 の持ち分（T006/AC1）: libsekka の日英の README に `## C ABI` があり、12関数と M023 の4関数が同じ内容で書かれている（Verify の集合比較 exit 0）。N9（judgment）: windows-sekka の git 依存のタグは `v0.13.0` のまま（`server/Cargo.toml:18`・`tip/Cargo.toml:36`・`tsf-testhost/Cargo.toml:16`）。版上げと `--locked` は wave 3（T008）、README の C ABI の節のとおりの型名でヘッダが C でコンパイルできることは wave 3（T009、build-repair で PLAN に足した `| SC8 | T009 | AC1 |`）の持ち分。review base 8bb10e5 で T008 が README に入れたのは Nix の節の `libsekka.so.0.14` の1行だけで、C ABI の節（日英の見出しと関数名の集合）は T006 の landing ff5c4bf のまま。

## Fixed since last cycle

- 版 1 しか話さないサーバにつなぐと、キーは素通しされ M023 の知らせ（`SERVER_DOWN_NOTICE`）が1回だけ出る（`e14_version_error_`、E14 の TIP の側）。M023 の `tip/tests/client.rs` の既存のテストは期待を変えずに通る。 — confirmed fixed: T011（afec106）で `Command::Close` の `save_user_dict` を外し（利用者の裁定「sled の自動の書き出しに任せる (recommended)」どおり、保存は Shutdown の後の `run` の末尾だけ）、run 48338862272（head 32f4fec）の `windows-sekka (Rust, Windows)` が3回続けて success、3回とも `tests\client.rs` `21 passed; 0 failed`（cycle 3 で落ちた `e4_key_table_in_process` が ok）。回帰テスト `owner::tests::a_close_does_not_make_the_next_key_wait_for_a_save` が T011 の verify.json と CI の3回で ok。
- `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。 — confirmed fixed: 同じ run 48338862272 の3回の attempt で `windows-sekka (Rust, Windows)` が緑、他のゲートのジョブも attempt 1・2 で success（cycle 2・3 が求めた「3回続けての緑」を満たす）。
- 回帰: T011 が持ち込んだ失敗は無い。T011 の verify.json の regression Verify（T003・T004・T007・T008）がすべて exit 0、CI の3回でサーバ・TIP・protocol の全テストが ok。T010 の ready の合図と `start_returns_once_the_dictionaries_are_open` は残っていて3回とも ok。T010 が足した `may_have_learned` などは T011 で消え、使われないコードは残っていない（`grep` で確認）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: T004/AC4 と SC7 が cycle 2・3 で fail し、cycle 4 で pass（原因はどちらも owner スレッドの1本の列に打鍵より遅い仕事が入る形: cycle 2 が起動直後の辞書を開く待ち、cycle 3 が Close の flush）。T011 の後、owner の列でディスクに同期で書くのは Shutdown の後の `run` の末尾だけ（`grep` で確認）。LESSONS の候補: 「打鍵の上限のある1本の列には、ディスクへの同期書き込みを積まない」。
- warnings worth a human eye:
  - 利用者の裁定どおりの耐久性の引き換え: サーバのプロセスの強制終了・電源断で、直前の約 500ms の学習が失われうる（`owner.rs` の `Owner` の doc コメントに記載）。
  - SC1〜SC5・E8・E9 の手確認（手順書の M024 の表と記録欄）は作者の作業で未着。final review の前に揃える必要がある。
  - master の c7bb533 の CI が `windows-sekka (Rust, Windows)` で赤のまま（run 48300892682）。この milestone の取り込みで直る。
  - cycle 2 の T003・T005・T006 の warnings はそのまま。
