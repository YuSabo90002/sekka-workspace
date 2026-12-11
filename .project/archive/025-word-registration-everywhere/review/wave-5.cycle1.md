# Review — wave 5, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の方式: Immutable patch。reviewed HEAD 9e45d01c712301a962099a74c78cd120b1ed1e23 の review sidecar で、landing 0594e0849f222a8fe075f15685b1394c0275c60f を `git show` で見た。同一性: (a) `0594e08^` = 48f156020014a7dc5a82d1afafa8abe249bb3cac = task file の `base`。(b) `git diff --stat 0594e08 9e45d01 -- windows-sekka` は空（9e45d01 は `.project/build/verify-ledger.jsonl` の1行だけ）なので、sidecar の windows-sekka の blob は landing の blob と同じ。task Verify は再実行していない。証拠は task Log の orchestrator Verify（sidecar gsd-path-verify/task-t011-verify、pass、exit 0）、`.project/build/verify-ledger.jsonl` の T011 の行（commit 0594e08、base 48f1560、result pass、exit_code 0、`cuas_write_failed_leaves_nothing_given_back_in_process ... ok`・`replay_a_key_withdrawn_is_forgotten_with_its_key_up ... ok`、sekka-tip の lib 45 passed・tests/client 24 passed）、Windows の CI の run 48793659462（#84、PR #28、head 9e45d01、ゲートのジョブはすべて成功。失敗した「TSF test host (spike, not a gate)」はゲートでない）の windows-sekka のジョブ 150013013415 のログ（0 failed）。

## T011 — CUAS の文脈で本番段の確定の書き込みが失敗したとき、返すと決めたキーの記録を残さず、同じキーが続けてサーバに届くようにする（wave 4 のレビューの警告1の直しと回帰テスト）: pass

- ✅ T011/AC1 — `windows-sekka/tip/tests/client.rs` の `cuas_write_failed_leaves_nothing_given_back_in_process`（0594e08 で追加、+1379〜+1428）は、CUAS で 漢字 をプリエディットにして Enter を本番段まで通し（`action.returned == Some(enter())`・`action.edit.is_some()`）、`tsf/mod.rs` の失敗の枝と同じ `client.withdraw(enter())` を呼んだ後、(1) Enter の key up が `!eaten`・`returned == None`、(2) 再び 漢字 をプリエディットにした後の Enter で `keys.get() > asked`（`Counted` の数が増える）・`tested`・`eaten`・`returned == Some(enter())`・`doc.text == "漢字"`、その後の返却と key up の1組まで確かめる。結果: ledger の T011 の行と Windows の CI のログでともに `... ok`。直す前に落ちること: base 48f1560 には `Client::withdraw` が無いのでコンパイルが通らない（AC1 が認める落ち方）。加えて task Log（build_T011）に、`withdraw` を何もしない stub（base と同じ振る舞い）で「the key-up is not taken to be given back」で落ち、実装後に緑になったことが記録されている。diff からも、stub では `give_back` で `held` に残った Enter の key up が `Seen::HeldRelease` で `eaten`・`returned == Some(..)` になり (1) で落ちることが確かめられる（`replay.rs` の `seen`、`client.rs` の `process_key_in` の `Seen::HeldRelease if cuas` の枝）。
- ✅ T011/AC2 — `windows-sekka/tip/src/tsf/mod.rs:518-528`: `self.write(context, edit, locate)?` を `match` に変え、`Err(error)` の枝で `action.returned` が `Some` なら `self.with_client(|c| c.withdraw(returned))` を呼んでから `return Err(error)`。`replay_window::give_back` と `present` には届かないので、キーはアプリへ返らず、失敗は従来どおり callback の `Err` で返る（サイレント障害にならない）。`Client::withdraw`（`client.rs:318-324`）は `ReplayTracker::withdraw`（`replay.rs:169-179`）を呼び、in flight の最後の一致（`rposition`）を外し、key down なら `release(vk)` で held も外す。したがって失敗の後は `seen` が `Seen::New` で held にも残らない（in flight と held の両方を外す、Approach の (a)）。key up の `Seen::HeldRelease` の枝は `edit` を持たないので書き込みに入らず、失敗の枝の対象は key down に限られる。`with_client` の借用は `process_key_in` の呼び出しで終わっており、`write` の後に借り直しても二重借用にならない。
- ✅ T011/AC3 — 成功の経路: `Ok(written) => measured = Some(written)` は旧 `measured = Some(self.write(..)?)` と同じで、その後の `present`・`replay_window::give_back(target, returned)`・`show_notice`・`Ok(action.eaten.into())` は変わらない。`process_key_in`・`test_key`・`ReplayTracker::give_back/seen/release/delivered` は diff に無く、追加は `withdraw` だけ（成功の経路からは呼ばれない）。よって作者の3回目の手確認（run #83、通常の経路の11行が合）の結果はこの diff で変わらず、4回目の手確認は要らないという判断は妥当。既存のテスト: ledger の行で `cuas_eat_and_return_*`・`cuas_following_*`・`cuas_other_contexts_*`・`cuas_server_lost_*` の `_in_process`、`transitory::tests::cuas_*` 7本、`replay::tests::replay_*` が ok。Windows の CI のログで `pipe::cuas_eat_and_return_*`・`pipe::cuas_following_*`・`pipe::cuas_other_contexts_*` の `_over_the_pipe` 3本と `tsf::replay_window::tests::replay_keys_given_back_arrive_once_after_a_message_posted_later` が ok、0 failed。`0594e08` の diff に `windows-sekka/tip/src/transitory.rs`・`windows-sekka/tip/src/tsf/replay_window.rs`・protocol・server・libsekka は無い（Verify の `git diff --quiet e436782 ..`・`git diff --quiet 1b25f33 -- libsekka` も pass）。
- ✅ T011/AC4 — ledger の Verify（exit 0）が `cargo fmt --all --check`、clippy（host の workspace all-targets・`x86_64-pc-windows-msvc` の workspace all-targets・`i686-pc-windows-msvc` の sekka-tip lib、`-D warnings`）、`SendInput(`・`keybd_event(`・`SendMessage`・`PostThreadMessage` の不在、`client.rs` の `.sort`・`.retain`・`.dedup`・`.reverse` 等の不在を確かめた。diff を見ても `client.rs` の追加は委譲1行だけで、`retain` は `replay.rs` の既存の `release` の中にある（task の Approach どおり）。`unsafe` の追加は無い。追加したコメントと doc コメントは英語で、`pub fn withdraw` の2つに doc コメントがある。パニックの道: `withdraw` の `remove(i)` は `rposition` が返した有効な添字だけ。Windows の CI のゲートのジョブ（fmt・clippy・build・test）は run 48793659462 で成功。

Contract violations (blocking):
- none。0594e08 が変えたのは task の files の4つ（`windows-sekka/tip/src/client.rs`・`windows-sekka/tip/src/replay.rs`・`windows-sekka/tip/src/tsf/mod.rs`・`windows-sekka/tip/tests/client.rs`）と task file だけ。task file の変更は orchestrator の欄（`status`・`agent`・`base`）と Log の追記だけで、契約の本文は変わっていない。`git diff --stat 1b25f33 9e45d01 -- libsekka fcitx5-sekka e2e` は空。

Warnings (non-blocking):
- 赤の証拠のうち stub での失敗は coder の Log の記録で、orchestrator の isolated な実行ではない。ただし base では `withdraw` が無くてコンパイルが通らないことは diff から確かで、AC1 はそれも落ち方として認めている。
- `ReplayTracker::withdraw` は key down のとき `release(vk)` で同じ VK の held を無条件に外す。同じ VK の前の key down を返して key up を待っている間に、同じ VK の key down が再び EatAndReturn になり、かつその書き込みが失敗した場合だけ、前の key down の key up も普通の道（サーバに聞く）を通ることになる。キーの自動反復でプリエディットがある場合などに限られ、書き込みの失敗と重なることは実機でまず起きず、結果も物理の key up がそのままアプリへ届くだけで害は小さい。直す必要は無い。
- wave 4 のレビューの警告2（3回の経由の間に同じキーを押し直すと `Returning` で素通しになる）は T011 の Approach どおり直していない（意図どおり）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 上の Warnings の2つ目（同じ VK の held を withdraw が無条件に外す端のケース、害は小さく直す必要なし）
