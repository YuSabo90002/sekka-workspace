# Evidence — stack

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: stack
Questions assigned: zbus のエンジンで、メソッドの呼び出しの外から時計で信号を送る形（async のタイマー、Mutex の扱い）と、E6（古い表示を送らない）の守り方; IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値

前提（brownfield）: ibus-sekka は zbus 5（`default-features = false, features = ["async-io"]`）と async-io 2 を使い、`Cargo.lock` の版は zbus 5.19.0・zbus_macros 5.19.0・zvariant 5.15.1・async-io 2.7.0。`main.rs` は `async_io::block_on(serve(...))` で `connection.closed()` を待つだけで、エンジン（`engine.rs`）は `#[interface(name = "org.freedesktop.IBus.Engine", spawn = false)]`・`&mut self` のメソッド・`Mutex<Context>`・呼び出しの `SignalEmitter` からだけ信号を送る形。以下の zbus の事実は、ロックされた版そのもの（`~/.cargo/registry/src/*/zbus-5.19.0`・`zbus_macros-5.19.0`・`async-io-2.7.0`）を読んで確かめた。

## Finding: spawn = false のメソッドは、接続の1つのタスクの中で届いた順に await される

- **Claim**: zbus 5.19.0 の ObjectServer は、`spawn_tasks_for_methods()` が false のインターフェースの呼び出しを新しいタスクに出さず、`obj_server_task`（接続ごとに1つ）の中で `dispatch_call_to_iface(...).await` としてその場で待つ。true のときだけ `connection.executor().spawn(...)` に出す。async-io の構成では、このタスクは zbus が起こす「zbus::Connection executor」という名前のスレッド（`internal_executor` の既定 true）で回る。docs.rs も「false: Calls are handled in arrival order … must be taken to avoid making D-Bus method calls from within your interface methods」と書く。
- **Source**: `~/.cargo/registry/src/index.crates.io-*/zbus-5.19.0/src/object_server/mod.rs:409-450`（`with_spawn` の分岐）、`src/connection/mod.rs:925-970`（`obj_server_task` が `server.dispatch_call(&msg, &hdr).await`）、`src/connection/builder.rs:380-395, 780-800`（`internal_executor`・`start_internal_executor`）、`zbus_macros-5.19.0/src/iface.rs:336, 894-896`（`spawn` の既定 true）、https://docs.rs/zbus/5.19.0/zbus/attr.interface.html
- **Confidence**: high
- **Why it matters here**: 時計のタスクはメソッドの処理と別のスレッド（または別のタスク）で動くので、E6 は「時計のタスクとメソッドの処理のどちらが先に信号を出すか」の並行の問題になる。メソッドの側は届いた順に1つずつなので、打鍵の順は今のまま崩れない。

## Finding: `&mut self` のメソッドは、信号を送り終えるまでインターフェースの async の書き込みロックを持ったまま

- **Claim**: `dispatch_call_to_iface` は、まず読み込みロックで `call` を試し、`RequiresMut` なら `iface.write().await` で書き込みロック（`async_lock::RwLock`）を取って `call_mut(...)` の future を `f.await` する。ロックはその future が終わるまで（つまりメソッドの本体の `emit(...).await` による `CommitText`・`UpdatePreeditText` の送信が終わるまで）放されない。同じインターフェースのロックは `ObjectServer::interface::<_, I>(path)` が返す `InterfaceRef::get_mut()` で外から取れる（同じ `Arc<RwLock<dyn Interface>>`）。
- **Source**: `zbus-5.19.0/src/object_server/mod.rs:323-366`、`src/object_server/interface/interface_ref.rs:1-110`（`get`・`get_mut`・`signal_emitter`、「the ObjectServer will not be able to access the interface in question until the return value of this method is dropped」）
- **Confidence**: high
- **Why it matters here**: 時計のタスクが `get_mut()` を取ってから「まだ有効か」を確かめ、ロックを持ったまま `UpdateAuxiliaryText` を送れば、メソッドの送信と時計の送信は互いに割り込めない。確かめてから送るまでの間に打鍵の信号が先に出て、その後に古いガイドが届く（E6 の破れ）という競合を、新しい Mutex を足さずに閉じられる。逆に、メソッドの中から自分のインターフェースの `get_mut()` を待つとデッドロックになるので、時計のタスクは必ずメソッドの外のタスクで動かす。

## Finding: メソッドの外から信号を送る公開の API は3つあり、どれも zbus 5.19.0 の公開面にある

- **Claim**: (a) `connection.object_server().interface::<_, SekkaEngine>(path).await?` で `InterfaceRef` を取り、`iface_ref.get_mut().await` で状態を見て、`SekkaEngine::update_auxiliary_text(iface_ref.signal_emitter(), ...)` のように `#[zbus(signal)]` の関数を呼ぶ（docs の例そのもの）。対象が無いときは `Error::InterfaceNotFound` を返す。(b) `SignalEmitter::new(&conn, path)?` で作った `SignalEmitter<'static>` を持ち回る。(c) 最も低い層の `Connection::emit_signal(destination, path, interface, name, &body)`。メソッドの引数には `#[zbus(connection)]`・`#[zbus(object_server)]`・`#[zbus(signal_emitter)]`・`#[zbus(header)]` が使える（factory はすでに `#[zbus(object_server)]` を使う）。
- **Source**: `zbus-5.19.0/src/object_server/mod.rs:270-310`（`ObjectServer::interface` と例）、`src/object_server/signal_emitter.rs:1-80`（`SignalEmitter::new`・`from_parts`・`emit`・`connection`）、`src/connection/mod.rs:344`（`emit_signal`）、`zbus_macros-5.19.0/src/iface.rs:1241-1245`、https://docs.rs/zbus/5.19.0/zbus/attr.interface.html、`ibus-sekka/src/factory.rs:47-80`
- **Confidence**: high
- **Why it matters here**: (a) を選ぶと E6 のロック（前の Finding）と、`Destroy` の後に鳴った時計の扱い（`InterfaceNotFound` なら何もしない）が同じ1つの呼び出しで手に入る。(b)・(c) は送るだけで、ロックは自前で用意することになる。

## Finding: zbus の executor にタスクを出す `Executor::spawn` は `#[doc(hidden)]` で、公開の約束ではない

- **Claim**: `zbus::Executor::spawn` には `#[doc(hidden)]` が付いていて、doc は「You can (and should) completely ignore this type when the `tokio` backend is in use」と書く。公開されているのは `tick`・`is_empty` と、`internal_executor(false)` にして自分で `tick` を回す使い方だけ。ロックファイルにはすでに async-executor 1.14.1・async-task 4.8.0・async-channel 2.5.0・async-lock 3.5.0・event-listener 5.4.2・futures-lite 2.7.0 が（zbus の推移的な依存として）入っている。
- **Source**: `zbus-5.19.0/src/abstractions/executor.rs:20-80`、`src/connection/mod.rs:808-860`（`executor()` の doc）、`ibus-sekka/Cargo.lock`
- **Confidence**: high
- **Why it matters here**: 時計のタスクの置き場所は次のどれか: ①`main.rs` に `async_executor::Executor` を1つ持ち、`async_io::block_on(ex.run(serve(...)))` にして、factory 経由でエンジンに渡す（直接の依存に async-executor を足すだけで、版は Cargo.lock に既にある）、②`serve` の中で `futures_lite::future::race(connection.closed(), guide_scheduler)` のように、全エンジンの締め切りを1つのタスクで待つ、③`connection.executor().spawn(...)`（動くが doc(hidden) の API に頼る）、④時計ごとに `std::thread` と `async_io::block_on`。移行のコストは①②が小さく、③は zbus の版上げで壊れうる。

## Finding: async-io 2.7.0 の Timer は一回きりにも締め切りの付け直しにも使え、drop で取り消せる

- **Claim**: `async_io::Timer::after(Duration)`・`Timer::at(Instant)` は一度だけ鳴る future（兼 Stream）で、`set_after`・`set_at` で付け直せ、`Timer::never()` もある。タスクを `async_task::Task`（async-executor の `spawn` の戻り値）で持てば、その `Task` を drop するだけで待っている時計ごと取り消せる。async-io の時計は呼んだスレッドの `async_io::block_on` か、async-io の自前の駆動スレッドが回すので、zbus の executor のスレッドの外でも動く。
- **Source**: `~/.cargo/registry/src/index.crates.io-*/async-io-2.7.0/src/lib.rs:194-240, 340`（`never`・`after`・`at`・`set_after`）
- **Confidence**: high
- **Why it matters here**: エンジンに `Option<Task<()>>` を持たせ、打鍵・確定・取消・FocusOut・Reset・Disable のたびに入れ替える（古いものは drop で取り消す）と、E6 の「時計が鳴る前に次の打鍵があった」を取り消しで閉じられる。ただし drop は、すでに `get_mut()` を待っている途中のタスクでは「次に poll されたときに止まる」なので、世代の照合（下の Finding）と併せて使う。

## Finding: E6 は「世代の番号を、インターフェースのロックの中で照合して送る」形で閉じられる

- **Claim**: 次の形なら、古いガイドが新しい表示の後に届くことはない。(1) `SekkaEngine` に `guide_gen: u64` を持ち、状態を変える全てのメソッド（`ProcessKeyEvent`・`FocusOut`・`Disable`・`Reset`、M030 で足すなら `PageUp`・`PageDown`・`CandidateClicked`）の中で、信号を送る前に増やす。(2) そのメソッドの終わりで `sekka_context_live_guide_change_ms` を読み、0 より大きければ、その世代 `g` と待ち時間を持つ時計のタスクを出す（前のタスクは drop）。(3) 時計のタスクは `Timer::after(ms).await` の後 `interface::<_, SekkaEngine>(path)` → `get_mut().await` を取り、`guide_gen == g` のときだけ、ロックを持ったまま `UpdateAuxiliaryText` を送る。`InterfaceNotFound`（`Destroy` の後）なら何もしない。(1)〜(3) のどれもメソッドの送信と同じ書き込みロックの下なので、確かめてから送るまでに割り込みは無い。時計のタスクは `Mutex<Context>` を（後述の②の形なら）一瞬だけ取り、`await` をまたいで持たない。
- **Source**: 上の Finding の zbus のソース（`object_server/mod.rs:323-366`・`interface_ref.rs`）から導いた設計。前例として `windows-sekka/server/src/session.rs:369-386`（キーの時点で `GuideSettle { after_ms, text }` を作る）と `fcitx5-sekka/src/sekka.cpp:303-349`（単発の時計、早く鳴ったら残りで付け直す、0 なら即座に描き直す）
- **Confidence**: medium
- **Why it matters here**: E6（確定・取消・フォーカスの喪失・reset・次の打鍵の後に古いガイドを送らない）と N3（時計は表示だけ）を同時に満たす。時計が出すのを「キーの時点で計算した文（`sekka_context_get_settled_guide`、Windows の形）」にすれば、時計は Context に触れず N3 が構造で守られる。「鳴ったときに `get_live_guide` を聞き直す（fcitx5 の形）」にすれば、鳴った時点の libsekka の答えを出せるが、時計が `Mutex<Context>` を取る。どちらにするかは decider の判断（裁定はしない）。設計として未実装・未試験なので medium。

## Finding: libsekka のガイドの時計の API は、ibus-sekka が自前の時間の判断を持たずに済む形になっている

- **Claim**: `sekka_context_live_guide_change_ms` は「打鍵が無いままガイドが変わりうるまでのミリ秒」で、「Rounded up so that a timer armed with it never fires early. 0 when the guide will not change without a key」。`sekka_context_get_settled_guide` は「`sekka_context_live_guide_change_ms` が過ぎた後の `get_live_guide` と同じ（聞き直せないフロントエンドのため）」。待ちの基準の `last_key_at` は C ABI が「every key press and every trigger」で記録し（`note_key_at`）、離しでは進まない。`GUIDE_SETTLE` は 400ms。
- **Source**: `libsekka/src/capi.rs:2295-2310`（`get_live_guide` の doc）、`:2332-2341`（`get_settled_guide`）、`:2358-2369`（`live_guide_change_ms`）、`libsekka/src/context.rs:580, 1725-1735, 1811-1815`
- **Confidence**: high
- **Why it matters here**: キーを離したとき（`ProcessKeyEvent` は離しでも呼ばれる）に時計を付け直しても、libsekka の返す残り時間は押した時刻からなので締め切りはずれない。E5 の「0.4 秒より前には切り替えない」は、切り上げた値で `Timer::after` すれば守られ（async-io の時計は締め切りより前には鳴らない）、ibus-sekka に時間の定数を持つ必要は無い（憲章：判断は libsekka）。

## Finding: IBusLookupTable は `(sa{sv}uubbiavav)` で、UpdateLookupTable は `(vb)`

- **Claim**: IBus 1.5.33 の `ibus_lookup_table_serialize` は、親の IBusSerializable（型名 `s` と添付 `a{sv}`）の後に、`u page_size`・`u cursor_pos`・`b cursor_visible`・`b round`・`i orientation`・`av` 候補（各要素は IBusText の variant）・`av` ラベル（各要素は IBusText の variant）の順で書く。エンジンの信号は `UpdateLookupTable(v table, b visible)`・`UpdateAuxiliaryText(v text, b visible)`（ほかに `ShowLookupTable`・`HideLookupTable` などがある）。向きは `IBUS_ORIENTATION_HORIZONTAL = 0`・`VERTICAL = 1`・`SYSTEM = 2`。`ibus_lookup_table_new` は `page_size` を 1〜16 に限り（`g_assert`）、向きの既定は SYSTEM。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/1.5.33/src/ibuslookuptable.c（`:83-136` serialize、`:138-170` deserialize、`:218-237` new）、https://raw.githubusercontent.com/ibus/ibus/1.5.33/src/ibusengine.c（`:276-292` 信号の introspection、`:2048-2061` `ibus_engine_update_lookup_table` が `g_variant_new ("(vb)", variant, visible)`）、https://raw.githubusercontent.com/ibus/ibus/1.5.33/src/ibustypes.h（`:144-153`）、https://raw.githubusercontent.com/ibus/ibus/1.5.33/src/ibusserializable.c（`:147-161, 275-277` 型名と `a{sv}`）
- **Confidence**: high
- **Why it matters here**: `ibus-sekka/src/ibus_text.rs` はすでに `Structure::from((型名, HashMap<String, Value>, ...))` で `(sa{sv}sv)` の IBusText を作っているので、候補表は同じ作り方で `("IBusLookupTable", {}, page_size, cursor_pos, cursor_visible, round, orientation, [Value(IBusText)...], [Value(IBusText)...])` を足すだけ（移行のコストは小さい）。E4（UTF-8 をそのまま IBusText に）は既存の `ibus_text()` をそのまま候補とラベルに使えば満たせる。署名は既存のテストと同じく `value_signature()` で `(sa{sv}uubbiavav)` を単体テストで縛れる。

## Finding: GNOME Shell の候補ウィンドウは、cursor_pos と page_size からページを計算し、ページの数が2未満ならページ送りのボタンを出さない

- **Claim**: GNOME Shell の `ibusCandidatePopup.js` は `update-lookup-table` で `nPages = ceil(nCandidates / pageSize)`、`page = floor(cursorPos / pageSize)` を計算し、その範囲の候補だけを出し、ラベルは `get_label(i)` の文をそのまま使う（無ければ既定の数字）。カーソルは `cursorPos % pageSize` の位置に `cursor_visible` のときだけ付く。`updateButtons(is_round, page, nPages)` は `nPages < 2` ならボタンを隠す。向きは HORIZONTAL のときだけ横で、VERTICAL と SYSTEM は縦。1ページに出せるのは 16 まで。IBus 自身も `ibus_engine_update_lookup_table_fast` に「gnome shell needs the previous page and next page to correctly show the page up/down arrows」と書いている。
- **Source**: https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js（`:10`、`:100-117`、`:119-146`、`:275-311`）、https://raw.githubusercontent.com/ibus/ibus/1.5.33/src/ibusengine.c（`:2064-2110`）
- **Confidence**: high
- **Why it matters here**: 裁定「libsekka の今のページだけ」を送ると、GNOME Shell ではページ送りのボタン（矢印）が出ない（nPages が 1）。ページが変わったことは候補とラベルが入れ替わることで見え、SC3 の「ページ送りで次のページに変わる」は満たせるが、「何ページ中の何ページ」の手がかりは出ない。パネルのクリックは範囲外（veto）なので、ボタンが出ないこと自体は範囲の内側の結果。SC3・E7 の手確認の手順書の期待にこの見え方を書いておく必要がある。main ブランチの GNOME Shell を読んだので、仮想環境の GNOME の版とずれる可能性は手確認で確かめる。

## Finding: IBus の GTK3 パネルも、ラベルの文をそのまま使い、向きの SYSTEM はパネルの設定に従う

- **Claim**: IBus 1.5.33 の `ui/gtk3/candidatepanel.vala` は `cursor / page_size * page_size` から始まる1ページを出し、`i < page_size` の範囲で `table.get_label(i)` を集めて `candidatearea.vala` の `set_labels` に渡す。ラベルは16個まで文をそのまま表示し、足りない分は既定の `"1."`〜`"f."`。向きは VERTICAL・HORIZONTAL ならその通り、SYSTEM ならパネルの設定（`m_vertical_panel_system`）。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/1.5.33/ui/gtk3/candidatepanel.vala（`:150-165`、`:286-363`）、https://raw.githubusercontent.com/ibus/ibus/1.5.33/ui/gtk3/candidatearea.vala（`:38-41`、`:112-118`）
- **Confidence**: high
- **Why it matters here**: libsekka のラベル `"a. "`（fcitx5 の形、末尾に空白）は、どちらのパネルでもそのまま出る（パネルは句点を足さない）。ラベルは `page_size` 個まで読まれるので、`page_size` を今のページの候補の数より小さくしてはいけない。fcitx5 の既定の縦並びと同じにするなら、SYSTEM でなく VERTICAL（1）を明示すると、パネルの設定に左右されない。

## Finding: libsekka のページの関数は、IBusLookupTable の各値にそのまま写せる

- **Claim**: libsekka は、今のページを選択キーの数 `k`（既定 `asdfjkl` で 7、1〜10 文字）で切る: `get_page_start` は `(index / k) * k`（窓が閉じていれば -1）、`get_page_candidate_count` は `min(k, n - page_start)`、`get_page_count` は `(n + k - 1) / k`、`get_current_page` は `page_start / k`、`get_page_label(pos)` は `"a. "` のような選択キー＋`". "`、`next_page`・`prev_page` は最後・最初のページで 0 を返し何も変えない（回り込まない）。fcitx5 版は今のページの候補とラベルだけを持ち、カーソルを `selectedIndex - pageHead` にする。Windows 版も `selected: index - start` を送る。fcitx5 版の候補の並びの既定は Vertical。
- **Source**: `libsekka/src/capi.rs:2990-3150`（page 系の doc）、`:3153-3200`（`next_page`・`prev_page`）、`:1100-1131`（選択キーは 1〜10 文字、既定 `asdfjkl`）、`fcitx5-sekka/src/sekkacandidatelist.cpp:35-75, 130-141, 184-202`、`windows-sekka/server/src/session.rs:355-366`、`fcitx5-sekka/src/sekkaconfig.h:95-97`
- **Confidence**: high
- **Why it matters here**: 「今のページだけ」を写すときの値は次で一意に決まる（ibus-sekka は並べ替えも絞り込みもしない、N2・E3）: 候補 = `get_candidates` の `[page_start, page_start + page_candidate_count)`、ラベル = `get_page_label(0..page_candidate_count)`、`page_size` = `k`（または `page_candidate_count`。どちらでも nPages は 1 で、パネルがラベルを全部読める。`k ≤ 10` なので 16 の上限に入る）、`cursor_pos` = `get_candidate_index - page_start`、`cursor_visible` = true（fcitx5 版はカーソルを出す）、`round` = false（libsekka は回り込まない）、`orientation` = 1（VERTICAL、fcitx5 版の既定）。`get_candidate_count == 0` なら `HideLookupTable`（または visible=false の Update）で隠す（E2）。

## Finding: e2e-ibus は今、候補表を受け取らない

- **Claim**: e2e-ibus の `IBusSession` は capabilities に `CAP_PREEDIT_TEXT | CAP_FOCUS` だけを申告し、`CommitText` と `UpdatePreeditText` だけを記録する。`IBUS_CAP_AUXILIARY_TEXT` は 1<<1、`IBUS_CAP_LOOKUP_TABLE` は 1<<2。
- **Source**: `.project/research/evidence-codebase.md`（`e2e-ibus/ibus_helpers.py:36-37, 130, 229-243` と ibustypes.h `:119-121` の引用）
- **Confidence**: high
- **Why it matters here**: 直列化の形（`(sa{sv}uubbiavav)`）を E2E で縛るには、ハーネスに2つの cap を足し、jeepney で `UpdateLookupTable` の `v` を上の順にほどく小さな関数が要る。ibus-daemon が cap に応じてどう転送するかは pitfalls の担当（ここでは確かめていない）。

## Assigned questions — answers

- zbus のエンジンで、メソッドの呼び出しの外から時計で信号を送る形（async のタイマー、Mutex の扱い）と、E6（古い表示を送らない）の守り方 → 形: メソッドの終わりで `sekka_context_live_guide_change_ms` が 0 より大きければ、`async_io::Timer::after(ms)` を待つタスクを出す（置き場所は `main.rs` に足す `async_executor::Executor` か、`serve` の中で `connection.closed()` と race させる1つのスケジューラ。`zbus::Executor::spawn` は doc(hidden) なので頼らない）。鳴ったら `connection.object_server().interface::<_, SekkaEngine>(path)` → `get_mut().await` で、メソッドと同じ async の書き込みロックを取り、`iface_ref.signal_emitter()` で `UpdateAuxiliaryText` を送る。Mutex: `Mutex<Context>` は await をまたいで持たない。キーの時点で `get_settled_guide` を計算しておけば（Windows の形）、時計は Context に触れない。E6: 状態を変える全てのメソッドで世代の番号を増やし（前の時計の Task も drop）、時計はロックを持ったまま世代が同じときだけ送る。`&mut self` のメソッドは送信が終わるまで同じロックを持つので（zbus 5.19.0 `object_server/mod.rs:323-366`）、確かめてから送るまでに割り込みは無い。`Destroy` の後は `InterfaceNotFound` で何もしない。設計は zbus のソースから導いたもので未実装・未試験（confidence medium）。
- IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値 → 形: `("IBusLookupTable", a{sv}, u page_size, u cursor_pos, b cursor_visible, b round, i orientation, av candidates, av labels)` = `(sa{sv}uubbiavav)`、候補とラベルは各々 IBusText `(sa{sv}sv)` の variant、信号は `UpdateLookupTable(v, b)`（IBus 1.5.33 `ibuslookuptable.c:83-136`・`ibusengine.c:2048-2061`）。向きは 0=横・1=縦・2=SYSTEM。値: 候補 = libsekka の今のページの `page_candidate_count` 個、ラベル = `get_page_label(i)`（`"a. "` をそのまま）、`page_size` = 選択キーの数 `k`（7）、`cursor_pos` = `get_candidate_index - get_page_start`、`cursor_visible` = true、`round` = false、`orientation` = 1（VERTICAL）、候補が0なら隠す。今のページだけなので GNOME Shell と GTK3 パネルはページ送りのボタンを出さない（nPages = 1）が、候補とラベルの入れ替わりでページが変わったことは見える。

## Dead ends

- `zbus::Connection::executor().spawn` を時計のタスクの置き場所にする案 — 動くが `#[doc(hidden)]`（`abstractions/executor.rs:36`）で、tokio の構成では別の振る舞いになると doc が書くので、公開の約束として頼れない。
- 時計のタスクが `Arc<Mutex<Context>>` と `SignalEmitter` だけを持って送る案 — std の Mutex は await をまたいで持てないので、「確かめる」と「送る」の間にメソッドの送信が割り込みうる。E6 を閉じるには別の async のロックが要り、それはインターフェースの RwLock と二重になる。
- GNOME Shell の版をそろえての確認 — main ブランチのファイルしか読んでいない。手確認の仮想環境（NixOS の GNOME）の版の `ibusCandidatePopup.js` は読んでいない。
