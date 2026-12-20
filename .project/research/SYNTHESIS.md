# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled.
     Milestone scope（M030 ibus-candidates-and-editing）。入力: .project/intent/INTENT.md、
     .project/research/RESEARCH.md と evidence-{domain,stack,pitfalls,similar,codebase}.md、
     .project/CHARTER.md、.project/ROADMAP.md の M030、.project/LESSONS.md、
     program の .project/SYNTHESIS.md（Windows 版の決定。IBus に当たる決定は無く、C ABI・言語・統合の Settled だけを引く）。 -->

## Settled

<!-- Choices closed by an intent constraint or the existing codebase.
     One line each, citing the settling source. No invented runner-ups. -->
- ヒントのキーと選択キー — ibus-sekka が context を作るときに、ヒント `;`（`sekka_context_set_hint_key_with_modifiers`）と選択キー `asdfjkl`（`sekka_context_set_selection_keys_v2`）を固定で設定する。設定で変えるのは M031（INTENT Constraints「ヒントのキーと選択キー」、evidence-codebase.md § Hints are OFF in ibus-sekka because libsekka's default hint key is 0）
- 候補表に送る範囲 — libsekka の今のページの候補とラベルだけ。ibus-sekka は並べ替え・絞り込み・作り変えをしない（INTENT Constraints「候補表」・E3・N2、憲章 III）
- ラベル・候補・プロンプト・ガイドの文 — libsekka の返す UTF-8 をそのまま IBusText にする。ラベルの `"a. "` も末尾の空白を含めて削らない（INTENT E4「libsekka の返す UTF-8 をそのまま IBusText にする」、E3、憲章 III。evidence-domain.md § ラベルの文は fcitx5 の形 `"a. "` で、IBus の既定の形とは違う の問いはこれで閉じる）
- E2E の辞書 — e2e-ibus でも SKK-JISYO.L 由来のフル辞書を使い、fcitx5 版と同じ SHA で固定し CI でキャッシュする（INTENT Constraints「E2E の辞書」）
- パネルのマウスの操作 — `CandidateClicked`・`PageUp`・`PageDown`・`CursorUp`・`CursorDown` は今のまま何もしない（INTENT Scope: out「パネルでのマウスの操作」）
- Ctrl-R — 単語登録のプロンプトは出さず、手順書に「Ctrl-R は M031 まで使わない」と書く（INTENT Scope: out「Ctrl-R の単語登録のプロンプトの表示」）
- C ABI — libsekka v0.19.0 の関数で足り、libsekka は変えない。足すなら足すだけ（INTENT Constraints「libsekka」、evidence-codebase.md § The C ABI M030 needs already exists and is consumed by two frontends、CHARTER vetoes）
- キーの判断 — M030 のキーはすでに `sekka_context_handle_key` に渡っている。ibus-sekka にキーの判断を足さず、表示を写すだけ（evidence-codebase.md § ibus-sekka already routes every M030 key into libsekka; only the display side is missing、憲章の責務分離）
- 表示の手段 — IBus の標準の DBus のシグナルで出し、自前で描かない（憲章 III の IBus の項）
- unsafe とログ — `unsafe` は `sekka_ffi.rs` の libsekka 呼び出しだけ、各ブロックに `// SAFETY:`。ログに候補・ガイド・プロンプト・プリエディット・確定の文を出さない（憲章 I、INTENT N1）
- E2E の隔離と並列 — テストごとに自前の dbus-daemon と ibus-daemon、`--panel=disable`、`DISPLAY`・`WAYLAND_DISPLAY` なし、`pytest-xdist` の並列のまま。`e2e/conftest.py` は変えない（INTENT Constraints「E2E の CI」「E2E の安全」・Scope: out「既存の `e2e/conftest.py` の変更」、`CLAUDE.md`「E2E の安全」）
- 手確認の環境 — M029 と同じ `nixosConfigurations.ibus-sekka-manual-check`（GNOME と IBus の NixOS の仮想環境）、手で打つコマンドは短く（INTENT Constraints「手確認の環境」、LESSONS 029）
- 文書の裁定 — DOCS-AUDIT の 1〜9・13〜16 は fix-doc で M030 の task に入れる、10〜12 は accept-drift で触らない（INTENT Current state「Doc-vs-code rulings」）
- 言語 — `ibus-sekka/` のコードコメントは英語、`e2e-ibus/`・文書・コミットは日本語（INTENT Constraints「言語」、憲章「基本方針」）
- 統合 — `gsd-path/M030` から `master` への PR（INTENT Constraints「統合」）
- IBus の版の差 — 手元の 1.5.33 と CI の Arch の 1.5.35 で、候補表と補助の文字の転送の関数に差は無い（evidence-pitfalls.md § IBus 1.5.33（dev shell）と 1.5.35（CI の Arch）で、候補表と補助の文字の転送は同じ）
- 候補表の直列化の形 — `UpdateLookupTable(v, b)` の v は `(sa{sv}uubbiavav)`（型名 `"IBusLookupTable"`・空の添付・page_size・cursor_pos・cursor_visible・round・orientation・候補の av・ラベルの av）、各要素は既存の `ibus_text()` の IBusText `(sa{sv}sv)`。IBus のソースが唯一の定め（evidence-domain.md § IBusLookupTable の直列化の形は `(sa{sv}uubbiavav)`、evidence-stack.md § IBusLookupTable は `(sa{sv}uubbiavav)` で、UpdateLookupTable は `(vb)`）

## Decisions

<!-- One block per genuinely open choice the evidence resolved. -->
### リアルタイムガイドと Ctrl-X のプロンプトの写し先

- **Decision**: どちらも auxiliary text（`UpdateAuxiliaryText(v IBusText, b visible)`）に写す。fcitx5 版の `updatePreedit` と同じ優先で、`sekka_context_get_purge_prompt` が空でなければそれを、空なら `sekka_context_get_live_guide` を出し、両方空なら `UpdateAuxiliaryText(空の IBusText, false)` で隠す。どちらを出すかの判断は libsekka の返り値だけで決め、ibus-sekka は空かどうかしか見ない。プリエディットと候補表には混ぜない。
- **Runner-up**: プリエディットに混ぜる形（libskk の単語登録・typing-booster の inline completion の先例）。プリエディットはアプリの文書に埋め込まれ、`IBUS_ENGINE_PREEDIT_COMMIT` ではフォーカスの喪失で確定されうるので N5 を構造で守れず、M029 のプリエディットの E2E（下線・カーソル）とも混ざるため負けた。候補表の行に入れる形（mozc のサジェスト）は選べる候補に見えて N3 と合わないため負けた。
- **Evidence**: evidence-similar.md § fcitx5 版はガイドも Ctrl-X のプロンプトも auxUp（候補の上）に出し、プロンプトがガイドに勝つ; evidence-similar.md § Windows 版も同じ優先で、プロンプトは候補ページの上、候補が無ければガイドの1行の窓に出す; evidence-similar.md § GNOME Shell の候補ポップアップも preedit → aux → 候補の縦並びで、aux だけでも出る; evidence-similar.md § ibus-rime は aux だけを時計つきで出す（候補表もプリエディットも無い状態で）; evidence-similar.md § プリエディットに入れた文は、フォーカスの喪失で確定されうる; evidence-domain.md § 補助の文字（aux）は両方のパネルで候補表と同じポップアップの、候補の上に出て、aux だけでもポップアップが開く
- **Confidence**: high

### 表示の送り方（Update 系か Show/Hide 系か）と送る時点

- **Decision**: 候補表と補助の文字は、毎回 `UpdateLookupTable(table, visible)`・`UpdateAuxiliaryText(text, visible)` を visible を明示して送り、`Show*`/`Hide*` の引数なしの信号は使わない。送る時点は、状態を変えうる全てのメソッド（`ProcessKeyEvent`（押し・離しとも、プリエディットを送るのと同じ所）・`Reset`・`FocusOut`・`Disable`）の終わりで、プリエディットと同じ1回の書き出しの中で今の libsekka の状態から組み立てる。候補が無い（`sekka_context_get_candidate_count` が 0、または `get_page_start` が -1）ときは `UpdateLookupTable(空の表, false)`（E2）。純粋な関数（`KeyOutcome` を広げた形）で表と文を作り、DBus の層は送るだけにして、単体テストを bus なしで書ける M029 の分け方を保つ。
- **Runner-up**: `HideLookupTable`・`ShowAuxiliaryText` などの Show/Hide 系。daemon が自分の持つ見える状態で間引くので、送り方の違いだけでクライアントに届いたり届かなかったりし、E2E の判定が実装の細部に縛られるため負けた。
- **Evidence**: evidence-pitfalls.md § `Show*`/`Hide*` は daemon の持つ見える状態で間引かれ、`Update*` は間引かれない; evidence-domain.md § エンジンの表示の信号は UpdatePreeditText(vubu)・UpdateAuxiliaryText(vb)・UpdateLookupTable(vb) と引数なしの Show/Hide 系; evidence-codebase.md § Map「Conventions」（純粋な関数と DBus の層の分離）
- **Confidence**: high

### IBusLookupTable に入れる値

- **Decision**: page_size = 選択キーの数 k（固定の `asdfjkl` で 7。libsekka のページの定義そのもの、1〜16 に入る）。candidates = `sekka_context_get_candidates` の `[page_start, page_start + page_candidate_count)`。labels = `sekka_context_get_page_label(0 .. page_candidate_count)` をそのまま（候補と同じ数）。cursor_pos = `get_candidate_index - get_page_start`（ページの中の位置）。cursor_visible = true（fcitx5 版はカーソルを出す）。round = false（libsekka の `next_page`・`prev_page` は回り込まない）。orientation = 1（VERTICAL。fcitx5 版・Windows 版の既定の縦）。
- **Runner-up**: (a) page_size = そのページの候補数（`page_candidate_count`）。どちらでもパネルの nPages は 1 で見え方は同じだが、最後のページで値が変わり、E2E の期待と単体テストが「libsekka のページの大きさ」でなく候補数に縛られるので負けた。(b) orientation = 2（SYSTEM）。ibus-ui-gtk3 では利用者の ibus の設定に左右され、fcitx5 版と同じ縦にならないことがあるので負けた。
- **Evidence**: evidence-domain.md § libsekka の C ABI がページの写しに要る値をすべて返す; evidence-domain.md § 向きの値は HORIZONTAL=0・VERTICAL=1・SYSTEM=2、パネルの扱いが違う; evidence-domain.md § ibus-ui-gtk3 もページの切り出しは cursor_pos / page_size で、ラベルは page_size 個まで読む; evidence-stack.md § libsekka のページの関数は、IBusLookupTable の各値にそのまま写せる; evidence-stack.md § IBus の GTK3 パネルも、ラベルの文をそのまま使い、向きの SYSTEM はパネルの設定に従う
- **Confidence**: high

### ガイドの時計のタスクの置き場所

- **Decision**: `main.rs` で `async_executor::Executor`（`Arc` で共有、`'static`）を1つ作り、`async_io::block_on(executor.run(serve(...)))` で回す。factory がエンジンを作るときに、その executor・`Connection`・エンジンのオブジェクトのパスを渡す。エンジンは今の時計を「Task の Option」として1つ持ち、入れ替えるときに古い Task を drop して取り消す。`async-executor` を `ibus-sekka/Cargo.toml` の直接の依存に足す（版 1.14.1 は Cargo.lock にすでにある。Cargo.lock も同じ task で更新して `--locked` を通す）。時計は `async_io::Timer::after(ms)`。
- **Runner-up**: (a) `serve` の中で `connection.closed()` と1つのスケジューラを race させる形。依存は増えないが、全エンジンの締め切りを自前で管理する仕組みが要り、drop による取り消しが使えないので負けた。(b) `connection.executor().spawn`。動くが `#[doc(hidden)]` で zbus の版上げで壊れうるので負けた。(c) 時計ごとの `std::thread`。取り消しが無くスレッドが増えるので負けた。
- **Evidence**: evidence-stack.md § zbus の executor にタスクを出す `Executor::spawn` は `#[doc(hidden)]` で、公開の約束ではない; evidence-stack.md § async-io 2.7.0 の Timer は一回きりにも締め切りの付け直しにも使え、drop で取り消せる; evidence-stack.md § spawn = false のメソッドは、接続の1つのタスクの中で届いた順に await される
- **Confidence**: medium

### E6（古いガイドを送らない）の守り方と、時計が出す文

- **Decision**: (1) エンジンに世代の番号（u64）を持ち、状態を変える全てのメソッド（`ProcessKeyEvent`・`Reset`・`FocusOut`・`Disable`。ほかに表示を送るメソッドを足すならそれも）の中で、信号を送る前に増やし、古い時計の Task を drop する。(2) そのメソッドの終わりで `sekka_context_live_guide_change_ms` が 0 より大きく、プロンプトが出ていなければ、その時点で `sekka_context_get_settled_guide` を読み（Windows 版の形）、世代 g・待ちのミリ秒・その文を持つ時計を出す。(3) 時計は `Timer::after(ms)` の後、`connection.object_server().interface::(SekkaEngine)(path)` で InterfaceRef を取り（`Destroy` の後の `InterfaceNotFound` なら何もしない）、`get_mut().await` でメソッドと同じ書き込みロックを取って、世代が g のときだけロックを持ったまま `UpdateAuxiliaryText(文, 文が空でないか)` を送る。時計は `Mutex` の Context に触れず、確定・キーの消費・プリエディットの変更をしない（N3 を構造で守る）。メソッドの中から自分の InterfaceRef の `get_mut()` を待たない（デッドロック）。待ちの長さは libsekka の返す値だけで、ibus-sekka に 400ms の定数を持たない。
- **Runner-up**: 鳴ったときに `get_live_guide` を聞き直す fcitx5 の形。鳴った時点の libsekka の答えを出せるが、時計が Context のロックを取り、早く鳴ったときの付け直しも要る。async-io の時計は締め切りより前に鳴らず、libsekka の値は切り上げ済みなので聞き直す利点が無く、N3 を構造で守れる方を選んだ。世代なしで Task の drop だけに頼る形は、すでにロックを待っている時計を止められないので負けた。
- **Evidence**: evidence-stack.md § E6 は「世代の番号を、インターフェースのロックの中で照合して送る」形で閉じられる; evidence-stack.md § `&mut self` のメソッドは、信号を送り終えるまでインターフェースの async の書き込みロックを持ったまま; evidence-stack.md § メソッドの外から信号を送る公開の API は3つあり、どれも zbus 5.19.0 の公開面にある; evidence-stack.md § libsekka のガイドの時計の API は、ibus-sekka が自前の時間の判断を持たずに済む形になっている; evidence-similar.md § ibus-rime は aux だけを時計つきで出す（候補表もプリエディットも無い状態で）
- **Confidence**: medium

### E2E のハーネスの作り替え

- **Decision**: `e2e-ibus/ibus_helpers.py` の `IBusSession` で、(1) `SetCapabilities` を `PREEDIT_TEXT | AUXILIARY_TEXT | LOOKUP_TABLE | FOCUS` にする（パネルは起こさず `--panel=disable` のまま）。(2) `UpdateLookupTable`（`(sa{sv}uubbiavav)` を読み解く）・`Show/HideLookupTable`・`UpdateAuxiliaryText`・`Show/HideAuxiliaryText` を、既存の `events`（commit・preedit）とは別の記録の列に入れ、「最後の Update の visible とその後の Show/Hide」から今の見える状態（候補表の中身・ページの値・ラベル・aux の文）を組み立てる補助を持つ。既存の 60 件の `events` の形は変えない。(3) 締切まで受け取り続けて「この状態になるまで待つ」補助（fcitx5 の `_変わるまで待つ` と同じ形）を足す。(4) capabilities に2つのビットが入っていることを fixture で確かめ、「出ないこと」（E2）のテストが偽の合格にならないようにする。(5) FocusOut で daemon 自身が送る空の `Update*` をエンジン由来と区別しない判定にする。
- **Runner-up**: パネル（ibus-ui-gtk3）を隔離して起こし glib のシグナルを観測する形。`DISPLAY` が要り E2E の安全の規則と衝突するので負けた。新しい事象を既存の `events` に混ぜる形は、既存の判定を崩しうるので負けた。
- **Evidence**: evidence-pitfalls.md § ibus-daemon は候補表・補助の文字を、クライアントの capabilities のビットだけで「クライアントへ DBus のシグナル」か「パネルへ glib のシグナル」かに振り分ける; evidence-pitfalls.md § ビットを立てないと、`--panel=disable` の隔離ハーネスでは候補表と補助の文字は黙って消える; evidence-pitfalls.md § 今のハーネスは新しいシグナルを読み捨て、0.2 秒の静けさで抜ける待ち方は時計の表示を取り違えうる; evidence-pitfalls.md § FocusOut では daemon 自身が空の補助の文字と空の候補表をクライアントに送る
- **Confidence**: high

### E6 の E2E の形

- **Decision**: 打鍵・確定・取消・reset・次の打鍵の後の E6 は、その操作の後 1 秒を超えて待ち、古い settled のガイドが届かないこと（最後の aux が操作の後の状態のまま）で判定する。フォーカスの喪失の E6 は、FocusOut → FocusIn の後に 1 秒を超えて待ち、古いガイドが届かないことで判定する（FocusOut の直後だけを見ると、大域のエンジンでは fake context に捨てられて必ず通るため）。
- **Runner-up**: FocusOut の直後に待つだけの形。エンジンが違反しても daemon が捨てるので偽の合格になり負けた。
- **Evidence**: evidence-pitfalls.md § 大域のエンジンでは、FocusOut の後にエンジンが送った表示は接続の無い fake context に行き、黙って捨てられる; evidence-pitfalls.md § FocusOut では daemon 自身が空の補助の文字と空の候補表をクライアントに送る
- **Confidence**: high

### ガイドの時間の判定の幅（E5）

- **Decision**: fcitx5 版の `e2e/test_realtime_guide.py` と同じく、t0 を打鍵の送信の前に取り、`0.35 ≤ 経過 ≤ 1.0` 秒で判定する（INTENT E5 の目安 0.4〜1.0）。下限は構造で破れない。上限は `-n auto` の負荷で破れうるので、wave 1 で CI の `-n auto` で繰り返し走らせて分布を task の Log に残す。上限を黙って広げない。破れたら INTENT の E5 の幅についての裁定を求める。
- **Runner-up**: 初めから上限を広げる（例 1.5 秒）。実測が無いままの値で、E5 の目安から外れるので負けた。
- **Evidence**: evidence-pitfalls.md § 0.4 秒のガイドの時間の判定は、t0 を打鍵の送信の前に取れば下限は崩れず、xdist の負荷で崩れうるのは上限の側
- **Confidence**: medium

### e2e-ibus のフル辞書の取り方

- **Decision**: CI の `e2e-ibus` ジョブ（`archlinux:latest` のコンテナ）で、fcitx5 の `e2e` ジョブと同じ pin（`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の commit と SHA256）で SKK-JISYO.L を取り、`actions/cache` で持つ。`actions/cache` より前のステップで `tar`（と zstd）をコンテナに入れる。pin は1か所から読み、値を写さない。e2e-ibus の conftest に、環境変数で渡すパス → 手元の候補（nix store・`fcitx5-sekka/build/SKK-JISYO.L`）の順で探し SHA256 を確かめる、無いか合わなければ skip でなく失敗にする fixture を足す（`e2e/conftest.py` は変えず、要る探し方は e2e-ibus 側に持つ）。変換は `scope="session"`（worker ごとに1回）。fcitx5 版が小さな辞書を作るテスト（Ctrl-X の `purge_dict_db`・ガイドの `guide_dict_db` など）は、e2e-ibus でも同じ小さな辞書で書く。
- **Runner-up**: e2e-ibus のキャッシュの key を fcitx5 の `e2e` ジョブと共有する形。path と圧縮が違うと cache の version が変わって共有されず、得が無いので、ジョブごとの key にした。辞書が無いとき skip する fcitx5 の既定（`SEKKA_E2E_REQUIRE_FULLDICT` 無し）は、SC1 の判定が黙って抜けるので負けた。
- **Evidence**: evidence-pitfalls.md § フル辞書の変換は軽いが、CI の Arch のコンテナには SKK-JISYO.L が無く、黙って skip しない形が要る; evidence-codebase.md § fcitx5's E2E for these rows mostly uses the full SKK-JISYO.L, which e2e-ibus CI does not have
- **Confidence**: medium

### 手確認の手順書の期待

- **Decision**: `ibus-sekka/docs/manual-check.md` に、候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X の行を、この SYNTHESIS の表示の決定から書く: 候補ウィンドウは縦で、今のページの候補だけが `a. ` などのラベル（libsekka の文のまま）付きで出る。今のページだけを送るので GNOME Shell のポップアップにはページ送りの矢印が出ず、ページ送りは候補とラベルが入れ替わることで確かめる（E7）。ガイドとプロンプトは候補の上の1行（aux）に出て、候補が無いときはその1行だけのポップアップになる。最初のラベル `a` と最後のラベル `l` で確定する（E8）。期待の文は「その時の第1候補」の相対の書き方にし、学習の注を前に置く。Ctrl-R は M031 まで使わないと書く。画面のキーボード（OSK）が出ているとポップアップが隠れることを前提に書く。入れる前の設定と外す手順を持つ（N4）。
- **Runner-up**: 全候補を送ってページの矢印を出す形に合わせた期待。INTENT の裁定（今のページだけ）と食い違うので負けた。
- **Evidence**: evidence-domain.md § GNOME Shell は送られた表の全候補数と cursor_pos からページと矢印を計算し、ラベルはページ内の位置で引く; evidence-stack.md § GNOME Shell の候補ウィンドウは、cursor_pos と page_size からページを計算し、ページの数が2未満ならページ送りのボタンを出さない; evidence-similar.md § GNOME Shell の候補ポップアップも preedit → aux → 候補の縦並びで、aux だけでも出る; LESSONS 029（手順書の期待と SYNTHESIS の表示の決定の突き合わせ）・LESSONS 024（相対の期待と学習の注）
- **Confidence**: medium

### 手確認の記録の時期

- **Decision**: 手確認の手順書の task は記録欄を用意して landing し、作者の手確認（SC3・SC4、E7・E8）は全ての product の task の landing の後、final review の前に行う。記録は手順書の記録欄と PR のコメントの両方に置く。手順書への記録の書き込みは build の間（ship/active になる前）に済ませる。patch の後に打ち直しが要るときは、patch の task の land の前に作者に打ってもらうか、記録欄への書き込みを取り込みの後の PR に回すかを、patch の計画で先に決める。
- **Runner-up**: final review の後に記録する形。final で SC3・SC4 が unverifiable になり、ship/active の間は product のコミットができないので負けた。
- **Evidence**: LESSONS 029（ship/active の間の記録欄）・LESSONS 024（記録は手順書と PR のコメントの両方）・LESSONS 023（final の前に記録を揃える）; INTENT E7・E8
- **Confidence**: high

## For the planner

<!-- The shape of the build. -->
- **Wave-1 blockers**: (1) 時計の仕組み（決定「ガイドの時計のタスクの置き場所」「E6 の守り方」、medium）を実物で通す: `async_executor` の executor から出した時計が、メソッドと同じ書き込みロックの下で世代を照合して `UpdateAuxiliaryText` を送れること、`Destroy` の後に鳴っても落ちないこと、デッドロックしないこと。(2) ハーネスの2つのビットと別の記録の列で、隔離した ibus-daemon を通った `UpdateLookupTable`・`UpdateAuxiliaryText` が読み解けること（直列化を間違えると daemon が黙って捨てる）。(3) E5 の時間の幅が CI の `-n auto` で保てるかの実測（繰り返して task の Log に残す、破れたら E5 の裁定を求める）。(4) `archlinux:latest` のコンテナで `actions/cache` とフル辞書の取得・SHA の照合が通ること（ルート CI のジョブで確かめる）。
- **Walking skeleton**: 1本の打鍵列 `Kanji` + Ctrl-J → 候補表（今のページ、ラベル `a. `〜、縦、cursor）→ Ctrl-N/ページ送り → ラベルのキーで確定 → 候補表が隠れる、を、エンジン（`sekka_ffi.rs` に候補・ページ・ラベル・ガイド・プロンプトの安全な包みを足し、純粋な関数で表と aux を組み立て、`#[zbus(signal)]` で `UpdateLookupTable`・`UpdateAuxiliaryText` を送る、ヒント `;` と選択キーを起動時に設定）と、ハーネス（ビット・記録の列・待つ補助・ビットの事前条件）と、フル辞書の fixture とで、隔離した ibus-daemon の E2E で通す。同じ wave でガイドの時計（E5・E6 の E2E を含む）を入れる。その後の wave で、fcitx5 版の E2E の行（ページ送り・選び直しの段・文字種・取消・ヒント・変換した後のヒント・Ctrl-X）を同じ期待で写し、手順書と fix-doc を入れる。
- **Pitfalls → tasks**: (a) 直列化の誤りは daemon が黙って捨てる → エンジンの task で `value_signature()` が `(sa{sv}uubbiavav)` であることを単体テストで縛り、E2E で daemon を通った中身を確かめる。(b) ビットの立て忘れで「出ないこと」のテストが偽の合格 → ハーネスの task でビットを fixture の事前条件にする。(c) FocusOut の後の表示は fake context に捨てられる・daemon が空の Update を送る → E6 の E2E は FocusOut → FocusIn の後で判定（ガイドの時計の task）。(d) Show/Hide は daemon が間引く → エンジンは Update 系だけを送り、E2E は Update と Show/Hide から見える状態を組み立てる（エンジンとハーネスの task）。(e) 新しい事象を `events` に混ぜると既存の 60 件が崩れる → ハーネスの task で別の列にし、既存の 60 件をその task の Verify で走らせる。(f) メソッドの中から自分の InterfaceRef の `get_mut()` を待つとデッドロック → 時計の task の受け入れ条件に書く。(g) `async-executor` を直接の依存に足すと `--locked` が Cargo.lock で落ちる → 時計の task の files に `ibus-sekka/Cargo.lock` を入れる。CI の e2e-ibus は Arch の rolling の rust でビルドするので、1.100.1 より新しい機能に頼らない。(h) フル辞書が無いとき黙って skip → 辞書の fixture と CI の task で失敗にし、pin は1か所から読む（`.github/ci/e2e-ibus.sh`・`.github/workflows/ci.yml` を files に入れる）。(i) 手順書の期待が SYNTHESIS の表示の決定と食い違う（LESSONS 029）→ 手順書の task の受け入れ条件に「この SYNTHESIS の決定（aux・今のページだけ・矢印なし・ラベルの文のまま・縦）と突き合わせた」ことを入れる。(j) ibus-daemon はエンジンの stderr を捨てる（LESSONS 029）→ 手順書で状態を見る手段は外から見えるもの（`/proc/PID/maps` など）にし、エンジンのログに頼らない。ログに打鍵・候補・ガイド・プロンプトの文を出さない（N1、全てのエンジンの task のレビュー項目）。(k) 手確認の記録の時期（LESSONS 029・024・023）→ 最後の wave に手順書の記録を置き、final の前に作者の記録を手順書と PR のコメントに揃える。(l) DOCS-AUDIT の fix-doc のうち IBus の手順書の 2026-12-20 の記録と PR #62 の4件は `ibus-sekka/docs/manual-check.md` に当たるので、手順書の task と同じ task に入れて files の重なりを避ける。ほかの fix-doc（`CLAUDE.md`・release-notes・usage の Ctrl-X の送り仮名の例・Windows の settings.md）は1つの文書の task にまとめる。(m) 打鍵の表を上から順に打つと学習で第1候補が変わる（LESSONS 024）→ E2E は テストごとの隔離した HOME で独立、手順書は相対の期待。(n) 書き換えてよい既存のテストは打鍵の箇所から探して files に並べる（LESSONS 013）→ ハーネスの task で既存の e2e-ibus のテストのうち capabilities や待ち方に触れるものを洗う。

## User rulings

<!-- NEEDS-USER items answered at the synthesis checkpoint. Verbatim-ish. -->
- この checkpoint で裁定を要する NEEDS-USER は無い → define の裁定（ヒントと選択キー・E2E の辞書・候補表・マウスの操作・Ctrl-R）は INTENT の Constraints と Scope: out にあり、Settled に引いた

## Still unknown

<!-- Carried-forward gaps. Never let a question vanish between phases. -->
- zbus 5.19.0 での時計の仕組み（executor・InterfaceRef の `get_mut` の下での世代の照合）が、設計どおりデッドロックせず E6 を守るか（未実装） — wave-1 spike（時計の task の E2E で確かめる）
- CI の `-n auto` の下で、ガイドの切り替えの届き遅れが 1.0 秒の上限に収まるか（実測なし） — wave-1 spike（破れたら E5 の幅について NEEDS-USER）
- `archlinux:latest` のコンテナでの `actions/cache` の動作（tar・zstd の用意）とキャッシュの効き — wave-1 spike（ルート CI で確かめる）
- 手確認の仮想環境の GNOME Shell の版で、候補ポップアップの見え方（矢印なし・ラベル `a. ` の空白・aux の位置）が main のソースどおりか — accept risk、手確認（SC3・SC4、E7・E8）で確かめて記録
- IBus のパネルがデスクトップごとに違い、見え方が揃わない（INTENT Risks） — accept risk、M030 は GNOME の仮想環境だけで確かめる
- Arch の `extra/ibus` が今後 1.5.35 から上がったときの転送の振る舞い — accept risk（CI が赤になれば分かる）
