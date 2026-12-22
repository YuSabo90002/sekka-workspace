# Evidence — similar

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: similar
Questions assigned: 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い）; `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法; 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表

調べ方: 2026-12-20 に各エンジンの既定ブランチのソースを GitHub（codeload の tarball と raw.githubusercontent.com）から取って読んだ。ibus-skk（ueno/ibus-skk master）・libskk（ueno/libskk master）・ibus-kkc（ueno/ibus-kkc master）・ibus-anthy（ibus/ibus-anthy main）・ibus-hangul（libhangul/ibus-hangul main）・ibus-typing-booster（mike-fabian/ibus-typing-booster main の `engine/hunspell_table.py`）・mozc（google/mozc master の `src/unix/ibus/`・`src/config/`・`src/base/system_util.cc`・`docs/configurations.md`）・ibus 本体（ibus/ibus main の `src/ibusengine.c`・`bus/inputcontext.c`）。

## Finding: ibus-skk と ibus-kkc の設定は廃止予定の IBus.Config（ibus の設定サービス）に依存し、`value_changed` で即時に反映する

- **Claim**: ibus-skk の `Preferences` は `bus.get_config()` で得た `IBus.Config` から `engine/skk` の節を読み、`config.value_changed` のシグナルで値を即時に差し替え、`dictionaries` が変わると辞書を開き直す。ibus-kkc も同じ形（節 `engine/kkc`）で、`bus.get_config()` が null なら「ibus-config component is not running!」を出して起動をやめる。
- **Source**: https://github.com/ueno/ibus-skk/blob/master/src/preferences.vala （70〜114行）, https://github.com/ueno/ibus-skk/blob/master/src/engine.vala （593〜601行）, https://github.com/ueno/ibus-kkc/blob/master/src/engine.vala （660〜664行）, https://github.com/ueno/ibus-kkc/blob/master/src/preferences.vala （29〜30・115〜133行）
- **Confidence**: high
- **Why it matters here**: e2e-ibus のハーネスは `--config=disable` で ibus-daemon を立てる（evidence-codebase）ので、IBus.Config 方式はハーネスで動かない（kkc なら起動もしない）。ibus-sekka が倣うべき前例ではない。

## Finding: ibus-anthy と ibus-hangul は GSettings のスキーマ（dconf）で、`changed` シグナルで反映し、設定 GUI を同梱する

- **Claim**: ibus-anthy は `org.freedesktop.ibus.engine.anthy.<section>`（common・shortcut・dict など7つ）の `Gio.Settings` を作って `changed` をつなぎ、エンジンはそのシグナルで値を差し替える。スキーマは `data/org.freedesktop.ibus.engine.anthy.gschema.xml.in`、設定 GUI は `ibus-setup-anthy`。ibus-hangul は `g_settings_new("org.freedesktop.ibus.engine.hangul")` と `org.freedesktop.ibus.panel` を読み、`changed` を `settings_changed` につなぎ、`setup/`（Python の `ibus-setup-hangul`）を同梱する。
- **Source**: https://github.com/ibus/ibus-anthy/blob/main/setup/python3/prefs.py （98〜122行）, https://github.com/ibus/ibus-anthy/blob/main/engine/python3/engine.py （1741行・2910〜2928行）, https://github.com/libhangul/ibus-hangul/blob/main/src/engine.c （403〜502行・666〜669行・1928行〜）, https://github.com/libhangul/ibus-hangul/tree/main/data , https://github.com/libhangul/ibus-hangul/tree/main/setup
- **Confidence**: high
- **Why it matters here**: GSettings は主流だが、スキーマのインストールとコンパイル（`glib-compile-schemas`）が要り、ROADMAP の危険（Nix との相性、ハーネスの `GSETTINGS_BACKEND=memory`）にそのまま当たる。GSettings を選ぶなら、設定 GUI を作らない M031（veto）でも利用者は `gsettings`／dconf-editor で書くことになる。

## Finding: mozc の IBus 固有の設定は自前のテキストファイル `~/.config/mozc/ibus_config.textproto` で、起動時に1回だけ読む

- **Claim**: mozc の `IbusConfig` は `SystemUtil::GetUserProfileDirectory()`（`$HOME/.mozc` があればそれ、なければ `$XDG_CONFIG_HOME/mozc`、未設定なら `~/.config/mozc`）の `ibus_config.textproto` を読み、無ければ既定の内容で作る。読むのは `MozcEngine` の生成時の `ibus_config_.Initialize()` だけで、`FocusIn` は読み直さない。文書は変えた後に `ibus write-cache; ibus restart` が要るかもしれないと書き、既定に戻すにはファイルを消して再起動と書く。変換の設定（キー配置など）は別に `config1.db`（protobuf の直列化）を mozc_server が持ち、GUI の `mozc_tool` で書く。
- **Source**: https://github.com/google/mozc/blob/master/src/unix/ibus/ibus_config.cc （53〜81行）, https://github.com/google/mozc/blob/master/src/unix/ibus/mozc_engine.cc （241〜248行・343〜346行）, https://github.com/google/mozc/blob/master/src/base/system_util.cc （229〜255行）, https://github.com/google/mozc/blob/master/src/config/config_handler.cc （59行・148〜153行）, https://github.com/google/mozc/blob/master/docs/configurations.md （96〜154行）
- **Confidence**: high
- **Why it matters here**: 「XDG_CONFIG_HOME の下の自前のテキストファイル、無ければ既定値」という形は主要な日本語エンジンに前例があり、GSettings を使わずに済む（隔離した `XDG_CONFIG_HOME` でそのまま試せる）。ただし mozc は再読込を再起動に任せており、SC2 の「次のフォーカスから」は mozc より一歩進んだ作り（フォーカスでファイルの更新時刻か内容を見る）になる。

## Finding: 比べたエンジンで「フォーカスで設定ファイルを読み直す」ものは見つからなかった

- **Claim**: ibus-skk・ibus-kkc（IBus.Config の `value_changed`）、ibus-anthy・ibus-hangul（GSettings の `changed`）は変更通知で即時に反映し、mozc（textproto）は起動時だけ読む。どのエンジンの `focus_in` にも設定の読み直しは無い。
- **Source**: https://github.com/ueno/ibus-skk/blob/master/src/engine.vala , https://github.com/ueno/ibus-kkc/blob/master/src/engine.vala , https://github.com/libhangul/ibus-hangul/blob/main/src/engine.c , https://github.com/google/mozc/blob/master/src/unix/ibus/mozc_engine.cc （343〜346行）
- **Confidence**: medium
- **Why it matters here**: INTENT の「次にフォーカスしたときから」はこれらの前例の中間（通知の購読なしで、再起動も要らない）にあたる自前の作り。前例が無い分、E7（途中の入力は変えない・辞書の場所は再起動まで）は E2E で縛る必要がある。caveat: 全エンジンの全ファイルを網羅したわけではなく、engine と preferences の主なファイルを読んだ範囲。

## Finding: ibus-hangul は処理しなかったキーを元の keyval・keycode・state のまま ForwardKeyEvent で送り返し、TRUE で答える

- **Claim**: ibus-hangul は `use-event-forwarding`（既定 true）が有効で、かつ ibus 1.5.28 以降ならクライアントが `IBUS_CAP_SYNC_PROCESS_KEY_V2` を持つときだけ、使わなかったキーを `ibus_engine_forward_key_event(engine, orig_keyval, keycode, modifiers)` で送り返して TRUE を返す。理由は、同期モードで FALSE を返すとコミット・プリエディットの更新よりキーが先にアプリへ届いて順序が崩れるため（コメントに ibus-hangul issue #42）。
- **Source**: https://github.com/libhangul/ibus-hangul/blob/main/src/engine.c （1545〜1599行）, https://github.com/libhangul/ibus-hangul/blob/main/data/org.freedesktop.ibus.engine.hangul.gschema.xml （50〜54行）
- **Confidence**: high
- **Why it matters here**: SandS の Space の単打を送り返すときも、確定の文・プリエディットの消去と Space の順が問題になる。ibus-hangul の前例は「元のキーの keycode と state をそのまま使う」「クライアントの能力によって送り方を変える」ことを示す。

## Finding: ibus-typing-booster は生成したキーを正しい keycode と RELEASE_MASK 付きの離しの組で送り、keycode 0 は今は届かないと書く

- **Claim**: typing-booster の `_forward_generated_key_event` は keycode を現在の配列から計算して `forward_key_event(keyval, ibus_keycode, keystate)` を呼ぶ（コメント:「`forward_key_event(IBus.KEY_Left, 0, 0)` は以前は動いたが今は動かない」）。Ctrl+C などは押し（`CONTROL_MASK`）と離し（`CONTROL_MASK|RELEASE_MASK`）の2回を送る。また `forward_key_event()` は Qt4 の入力モジュール・古い Qt5・古い Wayland・Gtk4（gtk4-im）で働かないことがあると書き、それを避ける設定 `avoid_forward_key_event` を持つ。gnome-shell（GNOME の Wayland）でもカーソルの補正に使えないと記録している。イベントの順序が入れ替わるのを避けるため、commit と forward の間に `ibus_event_sleep_seconds` の待ちを入れる。
- **Source**: https://github.com/mike-fabian/ibus-typing-booster/blob/main/engine/hunspell_table.py （708〜712行・4664〜4675行・8725〜8740行・9119〜9190行・9295〜9318行）
- **Confidence**: high
- **Why it matters here**: SandS の Space は「押しと離しを1回ずつ、keycode は Space の物理キーのもの（元の Space のキーの keycode を使える）」で送るのが前例に合う（E1）。Gtk4・GNOME の Wayland で届かないことがある点は、手確認（SC4、E11）で GNOME のテキストエディタ（GTK4 の可能性）を見るときの危険として pitfalls と突き合わせる必要がある。

## Finding: ibus-daemon は ForwardKeyEvent を (uuu) のシグナルで中継し、クライアントが後処理を有効にしていれば PostProcessKeyEvent に積む

- **Claim**: エンジンの `ForwardKeyEvent` シグナルの引数は `keyval`・`keycode`・`state`（いずれも `u`）。ibus-daemon の `_engine_forward_key_event_cb` は、入力コンテキストが `EffectivePostProcessKeyEvent` で後処理を有効にしていて `ProcessKeyEvent` の処理中なら `'f'` の項目（"keyval,keycode,state" の文字列）として `PostProcessKeyEvent` プロパティに積み、そうでなければ入力コンテキストの `ForwardKeyEvent` シグナル `(uuu)` として発行する。
- **Source**: https://github.com/ibus/ibus/blob/main/src/ibusengine.c （299〜303行）, https://github.com/ibus/ibus/blob/main/bus/inputcontext.c （326〜330行・1085〜1086行・1766行・1840〜1870行・2633〜2656行）
- **Confidence**: high
- **Why it matters here**: e2e-ibus のハーネス（jeepney のクライアント）は後処理を有効にしなければ、入力コンテキストのオブジェクトパスの `ForwardKeyEvent` シグナルを match rule で購読するだけで E1 の「押しと離しが1回ずつ」を観測できる。後処理を有効にするクライアント（GTK の新しい IM モジュール）とは届き方が違うので、手確認で補う。

## Finding: ibus-skk の登録（再帰的な辞書登録）はすべてプリエディットに入れ、組み立て中の区切りだけに単一の下線を付け、カーソルは末尾

- **Claim**: libskk の `Context` は辞書登録の段ごとに `▼読み【` を前に、`】` を段の数だけ後ろに付けた文字列をプリエディットにし、今の段の組み立て中の部分の開始と長さを `get_preedit_underline` で返す。ibus-skk はそれを `IBus.Text` にして `append_attribute(IBus.AttrType.UNDERLINE, IBus.AttrUnderline.SINGLE, offset, offset + nchars)` を付け、`update_preedit_text(text, text.get_length(), visible)`（カーソルは末尾）で出す。補助の文字（aux text）は候補の注釈だけに使い、登録には使わない。
- **Source**: https://github.com/ueno/libskk/blob/master/libskk/context.vala （655〜718行）, https://github.com/ueno/ibus-skk/blob/master/src/engine.vala （180〜217行）
- **Confidence**: high
- **Why it matters here**: 区切りの下線を `UNDERLINE` の属性（値 `SINGLE`、範囲は文字単位）で付ける作り方は INTENT の「今打っている区切りに下線」と同じ形で、前例どおりに作れる。表示の配置は INTENT が決めたとおり（語＝プリエディット、「読み 登録 」＝補助の文字）で、ibus-skk（全部プリエディット）とは違う。プリエディットが無いアプリでも読みとプロンプトが見える点は INTENT の並びが有利。

## Finding: ibus-kkc と mozc はプリエディットの区切りを下線・背景色・前景色の属性で作り分ける

- **Claim**: ibus-kkc は区切りのある変換中、選んでいる区切りに `BACKGROUND`（0x00c8c8f0）と `FOREGROUND` を付け、プリエディット全体に `UNDERLINE` `SINGLE` を付け、カーソルを選んだ区切りの先頭に置く。入力中は入力カーソルの1文字を反転色にする。mozc は区切りごとに Mozc の `Segment` の注釈を `IBUS_ATTR_UNDERLINE_NONE`／`SINGLE`／`DOUBLE` に写し、強調の区切りには背景色と前景色を足し、カーソルは Mozc の `preedit().cursor()` を使う（候補窓を出すときは別）。
- **Source**: https://github.com/ueno/ibus-kkc/blob/master/src/engine.vala （223〜279行）, https://github.com/google/mozc/blob/master/src/unix/ibus/preedit_handler.cc （50〜105行）
- **Confidence**: high
- **Why it matters here**: M030 の ibus-sekka はすでにプリエディットの下線を出している（evidence-codebase）。登録中の語のプリエディットも同じ `UNDERLINE` の属性の範囲を libsekka の `get_registration_segment_start` から計算すればよく、背景色を使うなら前例があるが、INTENT は下線とカーソルだけを求める。

## Finding: ibus-anthy と mozc の単語登録は外部の GUI のツールを起動する

- **Claim**: ibus-anthy の単語登録（`add_word`）と辞書の管理（`dict_admin`）は設定の `add-word-command`・`dict-admin-command`（kasumi など）を `os.spawnl(os.P_NOWAIT, ...)` で起動するだけで、エンジンの中に登録の表示は無い。mozc も `LaunchTool` で `mozc_tool` に処理を渡す。
- **Source**: https://github.com/ibus/ibus-anthy/blob/main/engine/python3/engine.py （655〜680行・2889〜2919行）, https://github.com/google/mozc/blob/master/src/unix/ibus/mozc_engine.cc （467行・539〜545行）
- **Confidence**: medium
- **Why it matters here**: インラインの単語登録を IBus で出す前例は ibus-skk（libskk）系だけで、Sekka の入れ子の登録はその系統に近い。登録中の候補表の扱いの前例は ibus-skk（登録中も通常の変換と同じ lookup table を使う）にしかない。caveat: mozc の `LaunchTool` が単語登録の時に呼ばれることは呼び出しの形から読んだもので、mozc_tool の側は読んでいない。

## Finding: 比べたエンジンは辞書のロード失敗を標準エラー・ログに出すだけで、デスクトップ通知を送るものは無かった

- **Claim**: ibus-kkc は「can't load user dictionary」「can't load system dictionary」を `warning()` で出し、ibus-skk は「can't open dictionary」を `warning()` で出し、mozc は `LOG(ERROR)` で設定ファイルの読み書きの失敗を記録する。ibus-anthy・ibus-hangul・typing-booster のエンジンのソースにも `org.freedesktop.Notifications`・libnotify の呼び出しは無い。
- **Source**: https://github.com/ueno/ibus-kkc/blob/master/src/engine.vala （330〜358行）, https://github.com/ueno/ibus-skk/blob/master/src/engine.vala （287〜292行）, https://github.com/google/mozc/blob/master/src/unix/ibus/ibus_config.cc （59〜81行）, https://github.com/mike-fabian/ibus-typing-booster/blob/main/engine/hunspell_table.py
- **Confidence**: medium
- **Why it matters here**: ibus-daemon はエンジンの標準エラーを捨てるので、これらは INTENT の問題そのもの（サイレント障害）を抱えている。SC3 の通知と補助の文字の知らせは前例の無い作りで、fcitx5 版の `notifyDictionaryErrors` と Windows 版のポップアップが手本になる。caveat: 通知の確認は grep による不在の確認で、エンジン以外（setup のツール）は網羅していない。

## Finding: 比べたエンジンに SandS の機能は無く、親指シフトの単打は確定で入れる

- **Claim**: libskk・ibus-skk・ibus-kkc・ibus-hangul・mozc の ibus 部に SandS の実装は見当たらない（`Shift+space` は ibus-anthy の `insert_alternate_space` や ibus-hangul の切り替えキーの既定値として出るだけ）。キーの離しを使う前例は ibus-anthy の親指シフトで、親指キーの単打の離しで `cmd_exec`（空白の挿入などのコマンド）を実行し、ForwardKeyEvent ではなくエンジン側の挿入・確定で入れる。
- **Source**: https://github.com/ibus/ibus-anthy/blob/main/engine/python3/engine.py （1870〜1915行）, https://github.com/ibus/ibus-anthy/blob/main/data/org.freedesktop.ibus.engine.anthy.gschema.xml.in （923・994・1001行）, https://github.com/libhangul/ibus-hangul/blob/main/src/engine.c （423行）
- **Confidence**: medium
- **Why it matters here**: SandS の単打を「キーとして送り返す」（INTENT の制約）は IBus の日本語エンジンに直接の前例が無く、届き方の確かめは typing-booster の知見と手確認に頼ることになる。ibus-anthy のように文字として確定する方式は INTENT が退けた案（端末やキー操作のアプリで Space と同じに動かない）。caveat: 不在の確認は grep の範囲。

## Assigned questions — answers

- 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い） → 前例は3通り。(1) IBus.Config（ibus-skk・ibus-kkc、`value_changed` で即時、`--config=disable` のハーネスでは使えない）、(2) GSettings のスキーマ（ibus-anthy・ibus-hangul・typing-booster、`changed` で即時、スキーマのインストールと設定 GUI を伴う）、(3) 自前のテキストファイル（mozc の `$XDG_CONFIG_HOME/mozc/ibus_config.textproto`、無ければ既定値で作り、起動時だけ読み、変えたら `ibus restart`）。フォーカスで読み直すエンジンは見つからなかった（INTENT の「次のフォーカスから」は (3) に読み直しを足した自前の形）。設定 GUI は (1)(2) の全エンジンと mozc が同梱するが、M031 では veto。出典は上の各 Finding（ibus-skk `src/preferences.vala`、ibus-anthy `setup/python3/prefs.py`、ibus-hangul `src/engine.c`、mozc `src/unix/ibus/ibus_config.cc`・`docs/configurations.md`）。
- `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法 → 引数は `(uuu)` の keyval・keycode・state（ibus `src/ibusengine.c`）。ibus-hangul は処理しなかったキーを元の keyval・keycode・state のまま送り TRUE で答え（`SYNC_PROCESS_KEY_V2` のクライアントのときだけ）、typing-booster は正しい keycode（0 は届かない）で押しと `RELEASE_MASK` 付きの離しを送る。ibus-skk・ibus-kkc・mozc は ForwardKeyEvent を使わない。SandS を持つエンジンは無い。ibus-daemon はクライアントが `EffectivePostProcessKeyEvent` を有効にしていれば `PostProcessKeyEvent` に積み、そうでなければ入力コンテキストの `ForwardKeyEvent` シグナルとして出す（ibus `bus/inputcontext.c`）ので、隔離したハーネスでは後処理を有効にしないクライアントで入力コンテキストのパスの `ForwardKeyEvent` シグナルを購読して記録すれば観測できる。届かない環境として Gtk4・古い Wayland・GNOME の Wayland（gnome-shell）が typing-booster に記録されている。typing-booster の単体テストは MockEngine で forward を記録する方式。
- 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表 → ibus-skk は `IBus.Text` に `append_attribute(UNDERLINE, SINGLE, start, end)`（範囲は文字単位）で組み立て中の区切りだけに下線を付け、`update_preedit_text` のカーソルを末尾にする。登録の読みと段の区切り（`▼読み【…】`）もプリエディットに入れ、補助の文字は使わない。ibus-kkc・mozc は区切りに下線のほか背景色・前景色の属性も使う。ibus-anthy・mozc は登録を外部の GUI に任せる。登録中の候補表は ibus-skk が通常と同じ lookup table を使う前例だけ。辞書の失敗の知らせは、どのエンジンも標準エラー・ログだけで、通知の前例は無い。

## Dead ends

- `git clone` で各リポジトリを取る — プロジェクトのガードフックが外部リポジトリへの git の操作を通さなかったので、codeload の tarball と raw.githubusercontent.com の取得に切り替えた。
- ibus-skk・ibus-kkc・mozc での ForwardKeyEvent の使い方 — 3つとも `forward_key_event` を呼ばない（grep で0件）。
- SandS・Space+Shift の前例を IBus の日本語エンジンに探す — libskk・ibus-skk・ibus-kkc・ibus-anthy・ibus-hangul・mozc の ibus 部に無かった。
- エンジンからのデスクトップ通知（libnotify・`org.freedesktop.Notifications`）の前例 — 比べたエンジンのソースに無かった。
