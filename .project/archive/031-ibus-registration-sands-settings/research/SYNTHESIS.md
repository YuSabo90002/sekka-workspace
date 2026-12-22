# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled.
     Milestone scope（M031 ibus-registration-sands-settings）。入力: .project/intent/INTENT.md（利用者の8つの裁定を含む）、
     .project/research/RESEARCH.md と evidence-{domain,stack,pitfalls,similar,codebase}.md、.project/CHARTER.md（vetoes）、
     program の .project/SYNTHESIS.md（IBus に当たる決定は無く、C ABI・言語・統合の Settled だけを引く）、
     憲章 6.5.0（責務分離・原則 I・III）、M030 の SYNTHESIS（書き方と M030 の決定）。 -->

## Settled

<!-- Choices closed by an intent constraint or the existing codebase.
     One line each, citing the settling source. No invented runner-ups. -->
- SandS の単打の届け方 — `ForwardKeyEvent` で Space の押しと離しを送り返す。`sekka_context_set_release_forward_as_text` は ibus-sekka では 0（off）のまま（INTENT Constraints「SandS の単打」）
- 登録中の表示の配置 — プリエディット＝組み立て中の語（今打っている区切りだけに下線、カーソル付き）、候補の上の1行（補助の文字）＝読みとプロンプト。fcitx5 版のクライアントにプリエディットが無いときの並びと同じ（INTENT Constraints「登録の表示」）
- 設定の範囲・名前・既定値 — fcitx5 版の8項目（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）。既定値は `Control+j`・off・なし・`semicolon`・`asdfjkl`・`Vertical`、辞書の場所2つは空＝今の既定の場所（INTENT Constraints「設定の範囲」、`windows-sekka/config/src/lib.rs` の `Settings::default`）
- 設定の効く時期 — キーの設定は次の FocusIn から、辞書の場所2つはエンジンの再起動から（INTENT Constraints「設定の効く時期」「辞書の場所の効く時期」、E7）
- 知らせる範囲と代わり — マスター辞書が無い・開けない、ユーザー辞書を開けない（fcitx5 版と同時を含む）、設定の誤り。通知に加えて最初の打鍵で候補の上の1行にも出す。同じ知らせは状態が変わるまで1回（INTENT Constraints「知らせる範囲」「通知の代わり」、E8）
- 憲章の改訂 — 憲章 III の IBus の節にエラーの伝え方を書き、6.5.0 → 6.6.0（MINOR）。承認は milestone の PR のマージ。IBus の節と版・日付だけを変える（INTENT Constraints「憲章の改訂」、SC6、N7）
- 設定ファイルが無い・空 — どちらも既定値で知らせなし。Windows 版は空のファイルを `unreadable` として知らせるが、IBus 版は INTENT E5 に従い空（0 バイトか空白だけ）を「無い」と同じに扱う（INTENT E5）
- 設定の誤りの扱い — 受け付けない項目だけ既定値に戻して動き続け、知らせを出す。知らない項目の名前は無視する（INTENT E6、`windows-sekka/config/src/lib.rs` の `load` の doc）
- キーの文字列の読み方 — fcitx5 の書き方（`Control+j`・`semicolon`）を libsekka の `sekka_key_from_string` で読む。sticky・ヒント・選択キーの可否は libsekka が決める（evidence-stack.md § キーの文字列は fcitx5 の書き方のまま libsekka が読める、憲章の責務分離）
- C ABI — libsekka v0.19.0 に M031 の要る関数（`set_sands`・`set_sticky_key`・`set_trigger_keys`・`key_from_string`・`is_registering`・`get_registration_reading`・`get_registration_prompt`・`get_registration_segment_start`）がそろう。libsekka は変えず、版も上げない（evidence-codebase.md § libsekka already has every C ABI function M031 needs、INTENT Constraints「libsekka」）
- SandS の単打の意味 — 「食べた離し＋転送の要求」は libsekka の定義で「Space の押しと離しを届けよ」（`sekka_context_handle_key` の doc、`libsekka/src/capi.rs:2712-2715`）。ibus-sekka は判断せずに写すだけ（憲章の責務分離、N2）
- 押しで来る転送（Tab・Enter など） — 今の `handled = false`（元のキーをアプリへ）のまま変えない。M029・M030 の E2E を壊さない（INTENT Scope: out「M029・M030 の E2E を壊すこと」、evidence-codebase.md § releases already reach libsekka）
- 表示の手段 — IBus の標準のシグナル（`UpdatePreeditText`・`UpdateAuxiliaryText`・`UpdateLookupTable`・`ForwardKeyEvent`・`CommitText`）だけ。補助の文字は属性なしの文字で送る（憲章 III の IBus の節、evidence-domain.md § 候補の上の1行（補助の文字）は、GNOME Shell のパネルでは属性なしの素の文字として出る）
- IBus 内の `SendMessage` — 使わない。GNOME Shell が扱わない（evidence-domain.md § IBus のエンジンの API に通知の手段は無い）
- unsafe とログ — `unsafe` は `sekka_ffi.rs` の libsekka 呼び出しだけで各ブロックに `// SAFETY:`。ログに打鍵・プリエディット・登録の読みと語・確定・知らせの中の辞書の中身を出さない（憲章 I、INTENT N1・N4）
- パニック — 通知の送りのタスクも `CatchPanic` で包み、DBus のメソッドは今のとおりパニックを捕捉する（憲章 I、evidence-stack.md § 送りは既存の `Arc` で包んだ `Executor` に spawn でき）
- E2E の隔離と並列 — テストごとに自前の dbus-daemon と ibus-daemon、`--config=disable`・`GSETTINGS_BACKEND=memory`、`pytest-xdist` のまま。`_ALLOWED_ENV` に変数を足さない。`e2e/` から import せず、偽の通知のサーバーは写す。`e2e/conftest.py` は変えない（INTENT Constraints「E2E の安全」「E2E の CI」・Scope: out、evidence-pitfalls.md § 隔離したハーネスで通知を観測する形は e2e の偽サーバーを写せば足り）
- E2E の辞書 — e2e-ibus はフル辞書（SKK-JISYO.L、SHA 固定、CI でキャッシュ）のまま（INTENT Constraints「E2E の CI」）
- 手確認の環境 — `nixosConfigurations.ibus-sekka-manual-check`（GNOME と IBus の NixOS の仮想環境）。コマンドは短く、記録の形（外す手順の3項・入れる前の2項を別の欄）を先に渡す（INTENT Constraints「手確認の環境」、LESSONS 029・030）
- 言語 — `ibus-sekka/` のコードコメントは英語、`e2e-ibus/`・文書・コミットは日本語（INTENT Constraints「言語」）
- build の作法 — コーダーにコミットさせず、試しのファイルを作業ツリーに残させない（INTENT Constraints「build」、LESSONS 030）
- 統合 — `gsd-path/M031` から `master` への PR（INTENT Constraints「統合」）
- 候補表の page_size — 選択キーの文字数 k（M030 の決定「IBusLookupTable に入れる値」。k が設定で変わるだけ）

## Decisions

<!-- One block per genuinely open choice the evidence resolved. -->
### 設定ファイルの形式と置き場所

- **Decision**: `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`XDG_CONFIG_HOME` が未設定・空・相対なら `$HOME/.config`、`bus.rs` の既存の純関数の規則を使う）。中身は Windows 版の `config.json` と同じ JSON の形（同じ項目名・同じ値の型: `TriggerKey` は文字列の配列、`SandS` は真偽、`CandidateLayout` は `"Vertical"`／`"Horizontal"`、ほかは文字列）。UTF-8 の BOM は捨てる。読み方は `windows-sekka/config` の `load`・`read_item`・`parse_key`・選択キーの検査の形を ibus-sekka の中に写す（`sekka-config` crate には依存しない）。キー・sticky・ヒント・選択キーの可否は、捨てる用の libsekka の文脈で試して決める（`unsafe` は `sekka_ffi.rs`）。`serde_json`（すでに lock にある）を直の依存に足し、`Cargo.lock` を同じ task で更新する。JSON として読めない・読み込みが NotFound 以外で失敗したときは8項目すべて既定値で、設定の誤りの知らせを出す。ibus-sekka は設定ファイルを書かない（GUI は veto）。
- **Runner-up**: (a) 同じ場所の TOML。手で書きやすいが `toml`・`serde_spanned`・`toml_writer` が新しく入り、Windows 版と形がそろわないので負けた。(b) GSettings。`gio`（C の GLib の束縛）が要り、スキーマが無いとエラー、NixOS では `wrapGAppsHook` が要り、ハーネスは memory backend で値を差し込めず、憲章 I の「GObject・C の殻のための unsafe を認めない」の趣旨にも当たるので負けた。(c) IBus.Config。ハーネスの `--config=disable` で動かず廃止予定なので負けた。(d) fcitx5 の `sekka.conf` を読む案は INTENT N3 で落ちる。
- **Evidence**: evidence-stack.md § serde と serde_json はすでに ibus-sekka の依存の木にあり; evidence-stack.md § TOML を選ぶと `toml` crate と `serde_spanned`・`toml_writer` などが新しく入る; evidence-stack.md § Windows 版に、8項目を JSON で読み libsekka の `sekka_key_from_string` で確かめる実装がすでにある; evidence-stack.md § 置き場所は `$XDG_CONFIG_HOME/ibus-sekka/` が XDG の規則に沿い; evidence-stack.md § GSettings は Rust からは `gio` を要し; evidence-stack.md § fcitx5 版の設定ファイルを読む案は、INTENT の N3 と「自前のファイル」に反する; evidence-similar.md § mozc の IBus 固有の設定は自前のテキストファイル; evidence-similar.md § ibus-skk と ibus-kkc の設定は廃止予定の IBus.Config; evidence-similar.md § ibus-anthy と ibus-hangul は GSettings のスキーマ; evidence-codebase.md § settings precedent — Windows mirrors fcitx5's eight settings in a JSON file
- **Confidence**: high

### 設定の読み直しの仕組み（FocusIn での変化の検出と当て方）

- **Decision**: 設定はプロセスで1つの共有の入れ物（`Arc` と `Mutex` で包んだ共有の設定（`ConfigState`）（型の名前は実装で決める）、factory から各エンジンへ渡す）に持つ: 前回読んだファイルの中身のバイト列（無いときは「無い」）、解析済みの設定、世代の番号、設定の誤りの一覧。`main` は辞書を開く前に1回読み、`DictionaryPath`・`UserDictionaryPath` はこの1回の値だけを使う（以後の読み直しで辞書は開き直さない、E7）。`CreateEngine` と各エンジンの `FocusIn` で、ファイルを丸ごと読み、前回のバイト列と違うときだけ解析して世代を上げる（mtime は使わない）。各エンジンは「当てた世代」を持ち、共有の世代と違えば、FocusIn の中で自分の libsekka の文脈に `set_trigger_keys`・`set_sands`・`set_sticky_key`・`set_hint_key_with_modifiers`・`set_selection_keys_v2` を当て直し、候補表の page_size と向きの値を自分の表示の設定に写す。打鍵の処理（ProcessKeyEvent）では読み直さない（打っている途中は変わらない、E7）。読み直しの中で通知を await しない（下の通知の決定）。
- **Runner-up**: (a) `(mtime, len)` を見て変わったときだけ読む形。同じ秒の書き換え・同じ長さの書き換えで取りこぼしうるので、読むのがマイクロ秒の桁なら中身の比較のほうが単純で確実なので負けた。(b) inotify などでファイルを見張って即時に当てる形。INTENT は「次のフォーカスから」と裁定しており、打っている途中に変わる危険と仕組みの重さが増えるので負けた。(c) エンジンごとに設定を読む（共有しない）形。設定の誤りの知らせの「1回」をプロセスでそろえられないので負けた。
- **Evidence**: evidence-stack.md § FocusIn ごとに小さな設定ファイルを読み直す費用はマイクロ秒の桁; evidence-pitfalls.md § 大域のエンジンでは1つのエンジンのオブジェクトがコンテキストの間を移り、付くたびに FocusIn が来る; evidence-similar.md § 比べたエンジンで「フォーカスで設定ファイルを読み直す」ものは見つからなかった; evidence-codebase.md § trigger key is libsekka's default only; no reload path exists
- **Confidence**: medium — 計測は Python で、Rust の実測ではない。FocusIn が付け直しのたびに来ることは medium（wave 1 の E2E で確かめる）

### 選択キーと候補の並びの持ち方

- **Decision**: `engine.rs` の `PAGE_SIZE`・`SELECTION_KEYS`・`HINT_KEYSYM` の定数と縦の固定をやめ、エンジンごとの表示の設定（page_size＝当てた選択キーの文字数、orientation＝`Vertical` なら 1・`Horizontal` なら 0）を `current_view`・`Lookup::from_page` に引数で渡す。既定値は今の定数と同じ（`asdfjkl`・7・縦）なので、M030 の E2E は既定の設定のまま変わらない。`PAGE_SIZE == 7` の単体テストは「既定の設定の page_size が 7」に書き換える。選択キーの可否は libsekka（`set_selection_keys_v2` の戻り値、捨てる用の文脈で試す）。
- **Runner-up**: 定数を残して設定を無視する形。INTENT Scope: in の「選択キーと候補の並び（今は定数）を設定から変えられるようにする」に反するので負けた。page_size をそのページの候補数にする形は M030 の決定で退けたまま。
- **Evidence**: evidence-codebase.md § page size and candidate layout are compile-time constants; evidence-codebase.md § settings precedent — Windows mirrors fcitx5's eight settings in a JSON file; evidence-stack.md § Windows 版に、8項目を JSON で読み libsekka の `sekka_key_from_string` で確かめる実装がすでにある
- **Confidence**: high

### 通知の送り方（接続・待たない仕組み・送るタスク）

- **Decision**: IBus のバスとは別に、zbus 5 の `connection::Builder::session()`（受け継いだ `DBUS_SESSION_BUS_ADDRESS`）でセッションバスへの2つ目の接続を、最初に通知が要るときに1回だけ作り、以後は clone して使う（今の zbus の機能 `async-io` のまま、新しい crate なし）。送りは既存の `Arc` で包んだ `Executor` に spawn したタスクで行い、`CatchPanic` で包む。DBus のメソッド（`spawn = false` の ProcessKeyEvent・FocusIn・CreateEngine）の中でも、`main` の IBus 接続・名前の取得の前でも、通知を await しない。`Notify(susssasa{sv}i)` は `message::Builder` に `Flags::NoReplyExpected` を付けて `Connection::send` で送り、返事を待たない（`NoAutoStart` は付けない＝D-Bus の起動で立つ通知のデーモンにも届く）。接続の確立そのものも `async_io::Timer` との race で数秒（例 5 秒）で打ち切る。接続に失敗したら通知はあきらめ（その知らせについて再試行しない）、候補の上の1行の知らせだけにする。引数は app_name `"Sekka"`、replaces_id 0、app_icon 空、summary は短い日本語の1文、body は種類と対処（辞書の知らせはパスを含めてよい。打鍵・辞書の中身は入れない、N4）、actions 空、hints は `"urgency"` を BYTE の 1（Normal）、expire_timeout -1。知らせの文は日本語の固定の文（ibus-sekka に gettext は無く、利用者は日本語話者）。
- **Runner-up**: (a) `call_method` に `method_timeout` を付けて返事を待つ形。返事の id を得られるが M031 は置き換えを使わず、時間切れの値を選ぶ問題と、待つ間のタスクが残るだけなので負けた。(b) Critical（2）の urgency。自動で消えずに残り続けるので、入力の知らせとして重すぎるため負けた。(c) `NoAutoStart` を付ける形。起動で立つ通知のデーモンの環境で届かなくなるので負けた（待たない保証は NoReplyExpected と spawn で足りる）。
- **Evidence**: evidence-domain.md § Notify の形は `susssasa{sv}i`; evidence-domain.md § クライアントは通知のサーバーがあると思ってはならない; evidence-domain.md § urgency は hints の `"urgency"`; evidence-domain.md § ibus-daemon はエンジンを自分の環境のまま起こし; evidence-stack.md § zbus 5 はセッションバスへの2つ目の接続を `Connection::session()` か `connection::Builder::session()` で作れ; evidence-stack.md § `Notify` は `NoReplyExpected` の旗を付けて `Connection::send` で送れば、返事を待たずに済む; evidence-stack.md § 送りは既存の `Arc` で包んだ `Executor` に spawn でき; evidence-pitfalls.md § zbus 5.19 は method_timeout の既定が無く、応えない相手への呼び出しは永久に待つ; evidence-pitfalls.md § 起動できるサーバー（.service）があるときの待ちは既定25秒; evidence-pitfalls.md § エンジンのメソッドは1本ずつ処理され、ibus-daemon は ProcessKeyEvent の返答を既定25秒・エンジンの起動を15秒待つ; evidence-pitfalls.md § zbus のセッションバスの探し方
- **Confidence**: high

### 知らせの「1回」の状態の置き場所と、送る時点

- **Decision**: 知らせの状態はプロセスで1つ（エンジンのオブジェクトには持たない）。種類ごと（マスター辞書・ユーザー辞書・設定）に「最後に知らせた中身の鍵」を持ち、同じ鍵なら送らない。条件が消えたら（設定の誤りが直った）鍵を消し、再び誤れば知らせる（fcitx5 の `lastNotified*` の形）。辞書の失敗は `main` で IBus につなぐ前に `DictOpen` で分かるので、その結果を状態に入れ、`serve` で factory の名前を取った後に通知のタスクを spawn して送る。辞書の状態はエンジンの再起動まで変わらない（libsekka は開き直さない）。設定の誤りは `main` の読み込みと、FocusIn・CreateEngine の読み直しで鍵が変わったときに通知のタスクを spawn する。通知は種類ごとに1つ。候補の上の1行の知らせ（下の決定）も同じプロセスの状態で「見せた」印を持つ。
- **Runner-up**: エンジンごとに持つ形。ファクトリーは CreateEngine のたびに新しいオブジェクトを作るので、エンジンを選び直すたびに同じ知らせが出て E8 に反するので負けた。打鍵のたびに判定して送る形は N4 に反する。
- **Evidence**: evidence-pitfalls.md § 大域のエンジンでは1つのエンジンのオブジェクトがコンテキストの間を移り; evidence-pitfalls.md § 辞書の失敗は IBus に接続する前に分かり; evidence-pitfalls.md § ユーザー辞書のロックは sled の flock で、libsekka は最大1秒待って失敗し、その後は開き直さない; evidence-stack.md § 送りは既存の `Arc` で包んだ `Executor` に spawn でき; evidence-codebase.md § dictionary failure is silent to the user today
- **Confidence**: high

### 候補の上の1行の知らせの出し方と、補助の文字の優先

- **Decision**: 補助の文字の優先は上から: (1) 登録中（`sekka_context_is_registering`）は読みとプロンプト、(2) Ctrl-X のプロンプト、(3) 未表示の失敗の知らせ、(4) リアルタイムガイド。知らせは、知らせの状態があって「まだ見せていない」とき、次の押しの ProcessKeyEvent の書き出しで (3) として出す（キーそのものは今までどおり libsekka で処理し、食べる・素通しの答えは変えない）。上位の (1)(2) が出ている間は見せずに保留する。一度出したら、そのプリエディットが空に戻るまで（確定・取消・reset・フォーカスの移動で表示が空になるまで）その1行に残し、その後は出さない（状態が変わるまで、E8）。知らせが出ている間はガイドの時計を出さない（M030 の「プロンプトが出ていなければ」の条件に知らせを加える）。文は短い日本語の1行（例「Sekka: マスター辞書を開けません」）で、複数あれば種類の順（マスター・ユーザー・設定）に「 / 」でつなぐ。パスは入れない。
- **Runner-up**: (a) Windows 版のように約5秒の時計で消す形。時計が2つになり M030 のガイドの時計の世代の判定と取り合い、E8 の E2E が5秒以上の待ちを要するので負けた。(b) 最初の打鍵の応答の1回だけで、次の打鍵で消す形。速く打つと見えないので負けた。(c) 知らせを登録のプロンプトより上にする形。最初の打鍵が Ctrl-R のときに登録の状態が見えなくなるので負けた（保留で後に出る）。
- **Evidence**: evidence-domain.md § 候補の上の1行（補助の文字）は、GNOME Shell のパネルでは属性なしの素の文字として出る; evidence-domain.md § IBus のエンジンの API に通知の手段は無い; evidence-codebase.md § word registration partly runs in IBus already but its reading and prompt are never shown; evidence-pitfalls.md § 大域のエンジンでは1つのエンジンのオブジェクトがコンテキストの間を移り
- **Confidence**: medium — 優先と残す長さは証拠からの設計の選択で、前例（fcitx5 は補助の文字に知らせを出さない）が無い。手確認（E11）で見え方を確かめる

### SandS の送り返しの細部

- **Decision**: 離しの ProcessKeyEvent で libsekka が食べて転送の要求を返したとき（`take_forward_key` が真、かつ離し）、CommitText とビュー（プリエディット・候補表・補助の文字）を今までどおり送った後に、`ForwardKeyEvent(0x20, k, IBUS_FORWARD_MASK)` と `ForwardKeyEvent(0x20, k, IBUS_FORWARD_MASK | IBUS_RELEASE_MASK)` の2つを送り、元の離しには TRUE で答える。k は受け取った離しの keycode（0 にしない）。押しで来る転送は今の FALSE のまま（Settled）。どの場合に送るかの判断は libsekka の返り値だけで決め、keyval 0x20 は libsekka の定義（「Space の押しと離し」）を写す定数とする。
- **Runner-up**: (a) state に FORWARD を立てない形（libibus の `ibus_engine_forward_key_event` と同じ）。libibus のクライアントは受け取り側で FORWARD を足すので多くは同じだが、libibus を使わないクライアントで送り返した Space が再び ProcessKeyEvent に来て SandS が往復しうるので負けた。XIM は state を使わず、GNOME Shell は `MODIFIER_MASK` で絞るので立てても害が無い。(b) 元の離しを FALSE で素通しにする形。アプリに押し1つと離し2つが届くので負けた。(c) keycode 0。XIM と Wayland（gnome-shell・mutter）で届かないので負けた。
- **Evidence**: evidence-domain.md § `ForwardKeyEvent` は Engine のシグナル `(uuu)`; evidence-domain.md § クライアントの側（libibus・GTK・Qt・GNOME Shell）は届いた `ForwardKeyEvent` をキーのイベントとしてアプリに渡し; evidence-pitfalls.md § 送り返したキーに IBUS_FORWARD_MASK が無いと GTK はそれをもう一度エンジンへ渡し; evidence-pitfalls.md § keycode を 0 で送り返すと XIM と Wayland のアプリにはキーが届かない; evidence-pitfalls.md § 送り返しの押しと離しの後、元の離しを素通しにすると離しがもう1つアプリへ届く; evidence-pitfalls.md § 確定と送り返したキーの順は、同期モードや X11 で入れ替わった前例がある; evidence-similar.md § ibus-typing-booster は生成したキーを正しい keycode と RELEASE_MASK 付きの離しの組で送り; evidence-similar.md § ibus-hangul は処理しなかったキーを元の keyval・keycode・state のまま ForwardKeyEvent で送り返し、TRUE で答える
- **Confidence**: high — 送り方は high。GNOME の GTK4・Wayland のアプリで Space が実際に空白になるかは medium で手確認 E11

### FORWARD・HANDLED の付いたキーを素通しにする判断の置き場所

- **Decision**: M031 では入ってくるキーの FORWARD・HANDLED のビットで絞る処理を足さない。往復は、送り返すキーに `IBUS_FORWARD_MASK` を立てること（上の決定）と、libibus のクライアント（GTK・GNOME Shell）が FORWARD・IGNORED の付いたキーを IBus へ戻さないことで防ぐ。手確認（E11）で往復（Space の単打で空白が2つ以上・止まらない）が見つかったときは、ibus-sekka で絞らず、libsekka に新しい C ABI の関数（例: IBus の state から「素通しにすべきか」を返す関数）を足す task を patch で起こす。既存の `sekka_keysym_from_ibus_key` の意味（HANDLED・FORWARD を捨てる、単体テストで縛っている）は変えない。
- **Runner-up**: (a) ibus-sekka の `key_from_ibus` の前でビットを見て素通しにする形。憲章の責務分離（IBus のキーの写像の規則は libsekka）に反するので負けた。(b) いま libsekka に新しい C ABI を足す形。足すことは許されるが、往復の実害の証拠が無いまま libsekka の版と C ABI を増やし、公開ミラー（M032）の libsekka の tag の移動も要るので、実害を見てからにした。
- **Evidence**: evidence-pitfalls.md § 送り返したキーに IBUS_FORWARD_MASK が無いと GTK はそれをもう一度エンジンへ渡し、SandS では止まらない往復になりうる; evidence-domain.md § クライアントの側（libibus・GTK・Qt・GNOME Shell）は届いた `ForwardKeyEvent` をキーのイベントとしてアプリに渡し、IBus へは戻さない; evidence-codebase.md § ibus-sekka depends on libsekka by git tag, overridden locally by a root cargo patch; `libsekka/src/key_map.rs:149`・`libsekka/src/capi.rs:2855`（HANDLED・FORWARD を捨てる doc）
- **Confidence**: medium — 手確認で往復が無いことを確かめる

### 登録中の表示の作り方

- **Decision**: 登録中（`sekka_context_is_registering`）のビュー: プリエディット＝`sekka_context_get_preedit`（組み立て中の語）、cursor_pos＝`get_preedit_cursor_pos` を今の `cursor_chars` で文字数に直した値、下線＝`[segment_start, cursor)`（`get_registration_segment_start` のバイトのオフセットを同じ関数で文字数に直す）だけに `underline_attribute`（type 1・SINGLE）。segment_start が -1 か cursor より後、または区間が空なら下線なし。語のほかの部分には属性を付けない（fcitx5 版の `wordText` と同じ）。mode は CLEAR（0）のまま（フォーカスの移動で何も出さずに終わる、E4）。補助の文字＝`get_registration_reading` + `" "` + `get_registration_prompt`（fcitx5 版のクライアントにプリエディットが無いときの組み立てと同じ。libsekka のプロンプトはトップの段で「登録 」、入れ子で内側の段の読みを含む「せき 登録 」の形なので、トップの段は「読み 登録 」になる。入れ子のときに `get_registration_reading` がどの段の読みを返し、全体が INTENT E3 の期待どおりになるかは wave 1 で確かめ、E3 と食い違えば E3 を正として組み立てを合わせる）を属性なしで。候補表は登録中も今の `current_page` のまま同時に送る。
- **Runner-up**: (a) HINT（type 4）の WHOLE と SELECTION を重ねる形。ibus 1.5.33 より前で受け付けず、効くかがアプリ次第なので負けた。(b) 語全体に下線、区切りを背景色で示す形。GNOME Shell が背景色を捨てて区切りが見えなくなるので負けた。(c) ibus-skk のように読みとプロンプトもプリエディットに入れる形。INTENT の裁定に反する。
- **Evidence**: evidence-domain.md § `UpdatePreeditText` は `(vubu)`＝IBusText・cursor_pos・visible・mode で、cursor_pos と属性の範囲は文字（コードポイント）単位; evidence-domain.md § IBusAttribute は `(sa{sv}uuuu)`; evidence-domain.md § 表示の形式はクライアントが選び、ibus は属性を変換する; evidence-domain.md § 候補の上の1行（補助の文字）は、GNOME Shell のパネルでは属性なしの素の文字として出る; evidence-similar.md § ibus-skk の登録（再帰的な辞書登録）はすべてプリエディットに入れ、組み立て中の区切りだけに単一の下線を付け; evidence-codebase.md § word registration partly runs in IBus already but its reading and prompt are never shown; `fcitx5-sekka/src/sekka.cpp:395-427`（`wordText` と no-client-preedit の `reading + " " + prompt`）; `libsekka/src/capi.rs:1639-1648, 2246-2249`（segment_start はバイト、プロンプトは入れ子の段の読み＋「登録 」）
- **Confidence**: high — 作り方は high。入れ子のときの補助の文字の正確な文は medium で、fcitx5 の `e2e/test_registration_cursor.py`・`e2e/test_word_registration.py` の期待と wave 1 で突き合わせる

### E2E での ForwardKeyEvent と通知の観測

- **Decision**: (1) `e2e-ibus/ibus_helpers.py` の `_move_signals` に InputContext の `ForwardKeyEvent (uuu)` を足し、`("forward", keyval, keycode, state)` として既存の `events` に入れる（今のエンジンは ForwardKeyEvent を出さず、SandS を on にしたテストでしか出ないので、既存の `events` の判定は変わらない。CommitText との順も同じ列で見られる）。ハーネスは `EffectivePostProcessKeyEvent` を設定しない。E1 は forward の数（押し1・離し1）、keyval 0x20、keycode が送った Space の keycode（57）、state の RELEASE と FORWARD のビット、その離しの ProcessKeyEvent の答えが TRUE であることまで縛る。(2) fcitx5 版の `FakeNotificationDaemon` を e2e-ibus に写し（import しない）、テストの自前のバス（`IsolatedIBus.bus_address`）で `org.freedesktop.Notifications` を取る。`start_isolated_ibus` か `IBusSession.start` に、dbus-daemon を立てた後・`SetGlobalEngine` の前に呼ぶ口（fixture の引数）を足す。「応える」偽サーバーと「名前を取って黙る」偽サーバーの2つの形を持ち、E9 は黙る方と「誰も名前を持たない」方の両方で、打鍵の返答がすぐ来て補助の文字の知らせが出ることを縛る。(3) マスター辞書を置かない・壊すために、`start_isolated_ibus` の `master_dict` に存在しないパス・壊れたファイルを渡せる口を使う／足す。(4) 設定は各テストの隔離した `XDG_CONFIG_HOME/ibus-sekka/config.json` に書くだけ（`_ALLOWED_ENV` は変えない）。「セッションバスが無い」は作らない（`DBUS_SESSION_BUS_ADDRESS` を外すと実のバスに落ちうる）。
- **Runner-up**: (a) ForwardKeyEvent を別の記録の列にする形（M030 の新しい事象の扱い）。CommitText との順を縛れなくなり、既存の判定に混ざる心配も無いので負けた。(b) 偽サーバーを ibus-daemon の後に立てる形。起動直後の Notify を取り逃すので負けた。(c) servicedir で起動の遅いサーバーを作る形。憲章とハーネスの門番で禁止。
- **Evidence**: evidence-domain.md § ibus-daemon は Engine の `ForwardKeyEvent` を InputContext の同名のシグナルとしてクライアントへ出す; evidence-pitfalls.md § ibus-daemon は ForwardKeyEvent をフォーカスや能力で絞らずにクライアントへ送るが、同期モードのクライアントには返答の後の取り出しに回す; evidence-pitfalls.md § 隔離したハーネスで通知を観測する形は e2e の偽サーバーを写せば足り; evidence-pitfalls.md § 通知のサーバーが無いバスでは、dbus-daemon はすぐにエラーを返し、待たない; evidence-pitfalls.md § 辞書の失敗は IBus に接続する前に分かり; evidence-pitfalls.md § zbus のセッションバスの探し方; evidence-stack.md § 隔離したハーネスでは通知のサーバーがいなければ送りはすぐ失敗し; evidence-codebase.md § the isolated E2E harness gives the engine a private session bus and isolated XDG dirs
- **Confidence**: high

### E10（ユーザー辞書がほかのプロセスに握られている）の再現

- **Decision**: テストの pytest のプロセスが、隔離した `XDG_DATA_HOME` の下のユーザー辞書（`fcitx5/sekka/user-dict.db`）の sled の `db` ファイルに `fcntl.flock(LOCK_EX)` を持った状態でエンジンを起こし、知らせ（通知1回と補助の文字）と、マスター辞書での変換が続くこと（登録・学習が残らないこと）を確かめる。sled が先に置いた空の `db` で失敗の道だけを通るかは未検証なので、wave 1 でまず確かめる。通らなければ、1回目の隔離したセッションでエンジンに実の sled の DB を作らせて止め、その `db` を flock してから2回目を起こす形に替える。
- **Runner-up**: ユーザー辞書の場所を開けないパス（ファイルや権限の無いディレクトリ）にする形。「開けない」は作れるがロックの競合（E10 の concurrency）を通らず、libsekka の1秒の待ちの道を確かめられないので、補助のテストに留める。
- **Evidence**: evidence-pitfalls.md § ユーザー辞書のロックは sled の flock で、libsekka は最大1秒待って失敗し、その後は開き直さない; evidence-codebase.md § user dictionary path is shared with fcitx5-sekka
- **Confidence**: low — wave 1 で確かめる

## For the planner

<!-- The shape of the build. -->
- **Wave-1 blockers**: (1) E10 の flock の再現が sled の失敗の道を通るか（low）。(2) 隔離したハーネスで、エンジンの `ForwardKeyEvent` が InputContext のシグナルとして返答より前に届き、`events` に記録できること。(3) 偽の通知のサーバーを `SetGlobalEngine` より前に立てる口と、起動直後の Notify（NoReplyExpected）が記録されること、黙るサーバー・持ち主なしで打鍵の返答が待たないこと。(4) FocusIn が付け直しのたびに来て、設定の読み直しが次のフォーカスで効くこと（E7）。(5) 登録の補助の文字（入れ子を含む）の正確な文を fcitx5 版の E2E の期待と突き合わせること。これらは wave 1 の task の E2E として先に通す。
- **Walking skeleton**: 設定ファイル（`$XDG_CONFIG_HOME/ibus-sekka/config.json` の `SandS: true`）を読んで context に当て、SandS の Space の単打で ForwardKeyEvent が押しと離しの1回ずつ出て離しに TRUE で答えることを、ハーネスの forward の記録で確かめる1本。設定・SandS・ハーネスの3つを最初に貫く。その後に登録の表示、通知と補助の文字の知らせ、選択キーと候補の並び、手確認の手順書・usage・憲章の改訂を足す。
- **Pitfalls → tasks**: 通知を DBus のメソッドや `main` の IBus 接続の前で await して打鍵・起動が止まる → 通知の task（spawn と NoReplyExpected、接続の時間切れ、E9 の黙るサーバーのテスト）／ keycode 0 で送り返して Wayland・XIM で届かない → SandS の task（受けた keycode を使う、E2E で keycode を縛る）／ 元の離しを FALSE で答えて離しが2つ届く → SandS の task（TRUE を E2E で縛る）／ FORWARD のビットが無く GTK で往復 → SandS の task（state に FORWARD を立てる）と手確認の task（往復が無いことの行）／ 知らせをエンジンのオブジェクトに持たせてエンジンの選び直しで繰り返す → 通知の task（プロセスで1つの状態、E8 をエンジンの選び直しを挟んで縛る）／ 偽サーバーを ibus-daemon の後に立てて起動時の Notify を取り逃す → ハーネスの task／ `DBUS_SESSION_BUS_ADDRESS` を外して実のバスに落ちる → ハーネスの task（外さない）／ ガイドの時計が知らせや登録のプロンプトを上書きする → 登録の表示と通知の task（時計を出す条件に登録中と知らせを加える）／ 打っている途中に設定が変わる → 設定の task（読み直しは FocusIn と CreateEngine だけ）／ `PAGE_SIZE` の定数の単体テストが壊れる → 選択キーの task（既定の設定の値として書き換え）／ serde_json を足して `--locked` で落ちる → 設定の task（同じ task で Cargo.lock を更新）／ 空の設定ファイルを Windows 版の写しで `unreadable` 扱いにする → 設定の task（E5 を E2E で縛る）／ ログに入力の中身 → 全 task のレビュー（N1）／ 憲章の改訂が IBus の節の外に及ぶ → 憲章の task（N7、差分は III の IBus の節と版・日付だけ）

## User rulings

<!-- NEEDS-USER items answered at the synthesis checkpoint. Verbatim-ish. -->
- なし（NEEDS-USER の項目は無い。値の選択は INTENT の8つの裁定で閉じている）

## Still unknown

<!-- Carried-forward gaps. Never let a question vanish between phases. -->
- E10 の flock で sled の失敗の道を通るか — wave-1 spike（通らなければ2回起こす形に替える）
- GNOME の GTK4・Wayland のテキストエディタで、送り返した Space が空白になり往復しないか — accept risk、手確認（E11）で確かめ、往復があれば libsekka に C ABI を足す patch
- GNOME の仮想環境で ibus-daemon（systemd のユーザーのサービス）が受け継ぐ `DBUS_SESSION_BUS_ADDRESS` で通知が届くか — accept risk、手確認（E11、SC4 の通知の行）で確かめる
- 実デスクトップで起動の遅い通知のデーモン（.service の起動の25秒）の道 — accept risk、隔離したハーネスでは作れない。NoReplyExpected と spawn で待たない作りを構造で保証し、黙るサーバーの E2E で代える
- 古い Qt5・XIM のアプリで ForwardKeyEvent が届かない・離しが届かない — accept risk、使い方の文書の既知の制限か手順書の注記に書く
- 補助の文字の知らせの残し方（プリエディットが空に戻るまで）の見え方 — accept risk、手確認（E11）で見て、見えにくければ patch
- 入れ子の登録の補助の文字の正確な文 — wave-1 で fcitx5 版の E2E の期待と突き合わせる
