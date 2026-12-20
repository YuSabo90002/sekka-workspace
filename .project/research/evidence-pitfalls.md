# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: ibus-daemon は候補表（`UpdateLookupTable`）と補助の文字（`UpdateAuxiliaryText`）を、クライアントの capabilities に応じてどう転送するか。隔離したハーネスでそれを観測する方法

## Finding: ibus-daemon は候補表・補助の文字を、クライアントの capabilities のビットだけで「クライアントへ DBus のシグナル」か「パネルへ glib のシグナル」かに振り分ける

- **Claim**: `bus_input_context_update_auxiliary_text` は `context->capabilities & IBUS_CAP_AUXILIARY_TEXT`（1<<1）が立っていればクライアントへ `UpdateAuxiliaryText (vb)` を送り、立っていなければ glib のシグナル `update-auxiliary-text`（パネル行き）を出すだけでクライアントには何も送らない。`bus_input_context_update_lookup_table` も `IBUS_CAP_LOOKUP_TABLE`（1<<2）で同じに振り分け、`Show/HideAuxiliaryText`・`Show/HideLookupTable`・ページ送り・カーソルの上下も同じ条件で振り分ける。ただし `IBUS_CAP_FOCUS` を立てないクライアントには、daemon が `PREEDIT_TEXT | AUXILIARY_TEXT | LOOKUP_TABLE | PROPERTY` を勝手に足す。
- **Source**: ibus 1.5.35 `bus/inputcontext.c` 2209-2240（update_auxiliary_text）、2306-2349（update_lookup_table）、2250-2300・2360-2530（Show/Hide・ページ・カーソル）、3354-3364（set_capabilities）。https://raw.githubusercontent.com/ibus/ibus/1.5.35/bus/inputcontext.c 、ビットは同じ版の `src/ibustypes.h` 119-127
- **Confidence**: high
- **Why it matters here**: 今の `IBusSession` は `CAP_PREEDIT_TEXT | CAP_FOCUS` だけ（`e2e-ibus/ibus_helpers.py:36-37,130`）なので、SC1・SC2 の E2E は `CAP_AUXILIARY_TEXT | CAP_LOOKUP_TABLE` を足さない限り候補表もガイドも1つも観測できない。エンジン側は capabilities を見なくてよい（振り分けは daemon の仕事で、`ibus-sekka/src/engine.rs:253` の `set_capabilities` が何もしないのはこのままでよい）。

## Finding: ビットを立てないと、`--panel=disable` の隔離ハーネスでは候補表と補助の文字は黙って消える

- **Claim**: パネル行きの glib シグナルを受けるのは `bus_panel_proxy_focus_in` でつながる panel proxy だけで、`ibus->panel` が NULL（`--panel=disable` で panel の component を起こさない）なら受け手が無く、エラーもログも無く捨てられる。
- **Source**: ibus 1.5.35 `bus/main.c` 302-319（`panel` が `"disable"` なら exec しない）、`bus/ibusimpl.c` 975-986（`if (ibus->panel != NULL) bus_panel_proxy_focus_in`）、`bus/panelproxy.c` 1004-1008（context の `update-auxiliary-text`・`update-lookup-table` をつなぐ表）。https://raw.githubusercontent.com/ibus/ibus/1.5.35/bus/ 下の各ファイル。ハーネスの引数は `e2e-ibus/conftest.py:223-232`
- **Confidence**: high
- **Why it matters here**: 「候補表を隠す（E2）」のような「出ないこと」を確かめるテストは、ビットを立て忘れると必ず通ってしまう（偽の合格）。ハーネスの事前条件として、capabilities にその2ビットが入っていることをテストか fixture で固める必要がある。パネルを起こして観測する道は、実パネル（ibus-ui-gtk3）が `DISPLAY` を要し、隔離の規則（`DISPLAY`・`WAYLAND_DISPLAY` なし）と衝突する。

## Finding: `Show*`/`Hide*` は daemon の持つ見える状態で間引かれ、`Update*` は間引かれない

- **Claim**: `bus_input_context_show_lookup_table` は `context->lookup_table_visible` がすでに TRUE なら何も送らずに戻り、hide も FALSE なら戻る（補助の文字も同じ）。一方 `Update*` は `(vb)` の visible をそのまま context の状態に入れて毎回送る。
- **Source**: ibus 1.5.35 `bus/inputcontext.c` 2250-2300、2360-2420（`if (context->lookup_table_visible) return;` など）
- **Confidence**: high
- **Why it matters here**: エンジンが `UpdateLookupTable(table, true)` の後に `ShowLookupTable` を送っても、クライアントには `ShowLookupTable` が届かない。E2E は「`Show` が届くこと」でなく「最後に届いた `Update*` の visible と、その後の `Show/Hide`」で見える状態を組み立てて判定すべきで、そうしないと実装の送り方の違いだけでテストが落ちる（または素通りする）。

## Finding: FocusOut では daemon 自身が空の補助の文字と空の候補表をクライアントに送る

- **Claim**: `bus_input_context_focus_out` と `bus_input_context_unset_engine` は、エンジンに関係なく `update_auxiliary_text (text_empty, FALSE)` と `update_lookup_table (lookup_table_empty, FALSE, FALSE)` を呼ぶので、ビットを立てたクライアントには daemon 発の `UpdateAuxiliaryText("", false)`・`UpdateLookupTable(空, false)` が届く。
- **Source**: ibus 1.5.35 `bus/inputcontext.c` 2021-2050（focus_out）、3041-3069（unset_engine）
- **Confidence**: high
- **Why it matters here**: 「FocusOut でエンジンが候補表・ガイドを隠したこと」をクライアント側で見ると、エンジンが何も送らなくても daemon の空の更新で通ってしまう。フォーカスの喪失（E6）や Ctrl-X のプロンプトの後始末をテストするときは、この空の更新をエンジン由来と区別しない判定にする（または FocusIn 後の状態で判定する）。

## Finding: 大域のエンジンでは、FocusOut の後にエンジンが送った表示は接続の無い fake context に行き、黙って捨てられる

- **Claim**: `use_global_engine` では `bus_ibus_impl_set_focused_context` がフォーカスを失った context からエンジンを外し（`bus_input_context_set_engine (…, NULL)`）、context が無くなると `fake_context` に付け替える。`bus_input_context_emit_signal` は `context->connection == NULL`（fake context）なら何も送らずに TRUE を返す。
- **Source**: ibus 1.5.35 `bus/ibusimpl.c` 916-960、`bus/inputcontext.c` 902-919。ハーネスは `SetGlobalEngine` を使う（`e2e-ibus/ibus_helpers.py:131-133`）
- **Confidence**: high
- **Why it matters here**: E6 の「フォーカスの喪失の後に古いガイドを送らない」は、FocusOut の直後に待つだけでは、エンジンが古いガイドを送っても daemon が捨てるので必ず通る（偽の合格）。違反を観測するには FocusOut → FocusIn の後、時計が鳴りうる時間（1 秒超）を待って、古いガイドが届かないことを見る形にする必要がある。

## Finding: 形の崩れた候補表は daemon が `g_return_if_fail` で黙って捨てる

- **Claim**: `bus/engineproxy.c` の `UpdateLookupTable` の受け取りは `g_variant_get (parameters, "(vb)", …)` の後、`ibus_serializable_deserialize` が NULL なら `g_return_if_fail` で戻り、クライアントにもパネルにも何も出さない。直列化の形は `(sa{sv}uubbiavav)`（page_size・cursor_pos・cursor_visible・round・orientation・候補の `av`・ラベルの `av`）。
- **Source**: ibus 1.5.35 `bus/engineproxy.c` 702-721、`src/ibuslookuptable.c` 84-173。https://raw.githubusercontent.com/ibus/ibus/1.5.35/src/ibuslookuptable.c
- **Confidence**: high
- **Why it matters here**: zbus で手で組む直列化を間違えると、エラーの返答は無く「候補表が出ない」だけになる（憲章 III のサイレント障害に当たる見え方）。エンジンの単体テストで直列化の型の文字列を固め、E2E で daemon を通った後の中身を確かめる二重の守りが要る。daemon の CRITICAL はハーネスの `ibus-daemon.log` に出るので、失敗時の報告（`conftest.py` の `pytest_runtest_makereport`）で読める。

## Finding: IBus 1.5.33（dev shell）と 1.5.35（CI の Arch）で、候補表と補助の文字の転送は同じ

- **Claim**: 1.5.33 と 1.5.35 の `bus/inputcontext.c` の差は、プリエディットの `IBUS_INPUT_HINT_HIDDEN_TEXT` の扱い（`_` に置き換える）とプリエディットの visible の保持だけで、補助の文字・候補表の振り分けの関数に差は無い。`bus/ibusimpl.c` の差は終了時の fake context の後始末だけ。Arch の `extra/ibus` は今 1.5.35-1。
- **Source**: 両版の `bus/inputcontext.c`・`bus/ibusimpl.c` を https://raw.githubusercontent.com/ibus/ibus/1.5.33/… と …/1.5.35/… から取り、`diff` で比べた。Arch の版は https://archlinux.org/packages/search/json/?name=ibus （last_update 2026-11-21）
- **Confidence**: high
- **Why it matters here**: 手元（nixpkgs 1.5.33）と CI（Arch 1.5.35）で E2E の観測の前提は変わらない。ただし CI は `archlinux:latest` に `pacman -Syu` で入れる（`.github/ci/e2e-ibus.sh`）ので、今後の IBus の更新で振る舞いが変わりうる点は残る。プリエディットの hidden text の差は、テストが content type の hints を送らない限り効かない。

## Finding: 今のハーネスは新しいシグナルを読み捨て、0.2 秒の静けさで抜ける待ち方は時計の表示を取り違えうる

- **Claim**: `IBusSession._move_signals` は `CommitText` と `UpdatePreeditText[WithMode]` 以外のメンバーを捨てる。`_drain_quiet` は 0.2 秒何も来なければ抜けるので、0.4 秒の時計の表示は FocusOut・FocusIn・Reset の後の drain の外に落ち、次の操作の事象として `events` に入りうる。一方、シグナルのフィルタは接続の直後に張られ（`bufsize=10000`）、IC のシグナルは daemon がクライアントの接続あてに送るので、AddMatch を足さなくても届いてはいる。
- **Source**: `e2e-ibus/ibus_helpers.py` 1-10、114-116、197-243。fcitx5 版の待ち方は `e2e/test_realtime_guide.py` 140-163（`_変わるまで待つ` は締切まで `recv_messages` を回す）
- **Confidence**: high
- **Why it matters here**: SC1・SC2 のために、ハーネスに (1) 2つのビット、(2) `UpdateLookupTable`・`Show/HideLookupTable`・`UpdateAuxiliaryText`・`Show/HideAuxiliaryText` の記録と `(sa{sv}uubbiavav)` の読み解き、(3) 締切まで受け取り続ける「この事象が来るまで待つ」補助、が要る。既存の 60 件は events の形（`("commit", …)` など）に頼るので、新しい事象の種類を `events` に混ぜると既存の判定が崩れうる。別の記録の列にするか、既存の判定が種類で絞っていることを確かめる必要がある。

## Finding: 0.4 秒のガイドの時間の判定は、t0 を打鍵の送信の前に取れば下限は崩れず、xdist の負荷で崩れうるのは上限の側

- **Claim**: fcitx5 版は `t0 = time.monotonic()` を `process_key` の送信の前に取り、`0.35 <= elapsed <= 1.0` で判定する。エンジンの時計はエンジンが打鍵を受けた後に始まるので、クライアントで測る経過は「0.4 秒 + 送り遅れ + 届き遅れ」以上になり下限は破れない。t0 を返答の受信の後に取ると、返答の遅れの分だけ短く測れて 0.35 を割りうる。上限 1.0 は、`-n auto`（テストごとに dbus-daemon・ibus-daemon・エンジンを起こす）で CPU が混むと届き遅れで超えうる。
- **Source**: `e2e/test_realtime_guide.py` 343-389、`.github/ci/e2e-ibus.sh`（`python3 -m pytest … -n auto`）、`e2e-ibus/conftest.py`（テストごとの隔離）
- **Confidence**: medium
- **Why it matters here**: E5 の時間の幅（目安 0.4〜1.0 秒）を e2e-ibus に移すとき、t0 の取り方を fcitx5 版に合わせないと下限で、CI の並列の負荷で上限で、不安定なテストになりうる（憲章 II は master での不安定なテストを許さない）。xdist 下での実測の分布は確かめていない（確かめた CI の記録は無い）ので、上限は実測を見て決める余地を残すべき。

## Finding: フル辞書の変換は軽いが、CI の Arch のコンテナには SKK-JISYO.L が無く、黙って skip しない形が要る

- **Claim**: 手元で `sekka-dict-tool convert` に nixpkgs の SKK-JISYO.L（4,489,815 バイト）を通すと 0.386 秒、出力 36,597,042 バイト（175,789 見出し）だった。e2e-ibus の辞書の fixture は `scope="session"` で、xdist の worker ごとに1回作る。fcitx5 の `e2e` ジョブは `.github/ci/e2e.sh` が `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の commit と SHA256 で取り、`actions/cache` で `.e2e-ci/SKK-JISYO.L` を持つが、`e2e-ibus` ジョブ（`container: archlinux:latest`）は取らない。`e2e/conftest.py` の探索の候補（nix store・`fcitx5-sekka/build/SKK-JISYO.L`）は Arch のコンテナに無く、`SEKKA_E2E_REQUIRE_FULLDICT=1` でないと skip になる。`actions/cache` をコンテナの中で使うには POSIX の `tar` が PATH に要る。
- **Source**: 手元での実行（`libsekka/target/release/sekka-dict-tool convert /nix/store/0z0b…-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`）、`e2e-ibus/conftest.py` 416-424、`.github/workflows/ci.yml` 110-120・503-513、`.github/ci/e2e.sh` 25-33・76-84、`e2e/conftest.py` 339-365・542-585、https://raw.githubusercontent.com/actions/cache/main/README.md 84 行
- **Confidence**: high
- **Why it matters here**: CI の時間の増分は変換でなく取得（またはキャッシュの復元）と worker 数ぶんの変換（0.4 秒×worker）で小さい。落とし穴は、辞書が見つからないとき黙って skip して SC1 の判定が抜けること。e2e-ibus は「無ければ skip でなく失敗」（`CLAUDE.md`）の方針なので、フル辞書も同じく失敗にし、SHA256 の確認を e2e.sh と同じ pin から読むのが既存の形に合う。キャッシュの key を fcitx5 の `e2e` ジョブと同じにしても、path と圧縮の違いで cache の version が変わると共有されない（README 295 行）。

## Assigned questions — answers

- ibus-daemon は候補表（`UpdateLookupTable`）と補助の文字（`UpdateAuxiliaryText`）を、クライアントの capabilities に応じてどう転送するか。隔離したハーネスでそれを観測する方法 → InputContext の capabilities に `IBUS_CAP_LOOKUP_TABLE`（1<<2）・`IBUS_CAP_AUXILIARY_TEXT`（1<<1）が立っていれば、daemon はエンジンの `Update*`/`Show*`/`Hide*` をクライアントあての `org.freedesktop.IBus.InputContext` のシグナルとして送り、立っていなければパネルあての glib のシグナルにするだけで、`--panel=disable` の隔離ハーネスでは黙って消える（ibus 1.5.33・1.5.35 の `bus/inputcontext.c` で同じ。`IBUS_CAP_FOCUS` 無しなら daemon が全ビットを足す）。観測するには、ハーネスの `SetCapabilities` を `PREEDIT_TEXT | AUXILIARY_TEXT | LOOKUP_TABLE | FOCUS` にし（パネルは起こさない、`--panel=disable` のまま）、jeepney の既存のフィルタに届く `UpdateLookupTable`（`(sa{sv}uubbiavav)` を読み解く）・`Show/HideLookupTable`・`UpdateAuxiliaryText`・`Show/HideAuxiliaryText` を記録し、時計の表示は締切まで受け取り続けて待つ。そのとき、(a) `Show/Hide` は daemon が見える状態で間引く、(b) FocusOut で daemon 自身が空の `Update*` を送る、(c) FocusOut の後のエンジンの表示は fake context に行って捨てられる、の3点を判定に織り込む。

## Dead ends

- パネル（ibus-ui-gtk3）を隔離ハーネスで起こして glib のシグナルを観測する道 — 実パネルは表示（`DISPLAY`）を要し、E2E の安全の規則（`DISPLAY`・`WAYLAND_DISPLAY` なし）と衝突する。ビットを立ててクライアントで受ければ足りるので要らない。
- 隔離ハーネスを実際に走らせての確かめ — 今のエンジンは候補表・補助の文字を1つも送らない（`ibus-sekka/src/engine.rs` に該当のシグナルが無い）ので、走らせても転送の規則は観測できない。daemon のソースを読む方で決めた。
- xdist 下での 0.4 秒の時計の届き遅れの実測 — ibus-sekka にまだ時計が無く測れない。fcitx5 版の E2E は並列でない（`e2e/` は xdist を使わない）ので比べる実測も無い。
- 1.5.34（nix store にある）の確かめ — 1.5.33 と 1.5.35 の差が転送の関数に無いので、間の版は確かめなかった。
