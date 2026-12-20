# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い）; IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値

## Finding: エンジンの表示の信号は UpdatePreeditText(vubu)・UpdateAuxiliaryText(vb)・UpdateLookupTable(vb) と引数なしの Show/Hide 系

- **Claim**: IBus の `org.freedesktop.IBus.Engine` の内省 XML は `UpdatePreeditText(v text, u cursor_pos, b visible, u mode)`・`UpdateAuxiliaryText(v text, b visible)`・`UpdateLookupTable(v table, b visible)` を信号として持ち、libibus の `ibus_engine_show/hide_{preedit_text,auxiliary_text,lookup_table}` は引数なしの信号 `ShowLookupTable`・`HideLookupTable`・`ShowAuxiliaryText`・`HideAuxiliaryText` などを出すだけ。ibus-daemon の `bus/engineproxy.c` はこれらの名前をすべて受け付ける。隠すには `visible=false` の Update 系か Hide 系のどちらでもよい。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/src/ibusengine.c （内省 XML の 276〜308 行、`ibus_engine_update_lookup_table` 2048 行、`DEFINE_FUNC` 2264〜2278 行）; https://raw.githubusercontent.com/ibus/ibus/main/bus/engineproxy.c （600〜702 行の信号名の表）
- **Confidence**: high
- **Why it matters here**: ibus-sekka は libibus を使わず zbus で信号を直接出すので、M029 の `UpdatePreeditText` と同じく `#[zbus(signal)]` で `UpdateAuxiliaryText`・`UpdateLookupTable` を足せば足り、E2 の「候補の無い状態では隠す」は `UpdateLookupTable(…, false)` か `HideLookupTable` で表せる。

## Finding: IBusLookupTable の直列化の形は `(sa{sv}uubbiavav)`

- **Claim**: `ibus_serializable_serialize_object` は型名の `s`（`"IBusLookupTable"`）と親の `a{sv}`（添付、通常は空）を先に置き、`ibus_lookup_table_serialize` がその後に `u page_size`・`u cursor_pos`・`b cursor_visible`・`b round`・`i orientation`・`av candidates`・`av labels` を順に足す。candidates と labels の各要素は IBusText の直列化 `(sa{sv}sv)`（型名 `"IBusText"`・添付・文字列・`IBusAttrList` の variant）を variant に包んだもの。`ibus_lookup_table_new` は `page_size` が 1〜16 であることを assert し、向きの既定は `IBUS_ORIENTATION_SYSTEM`。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/src/ibuslookuptable.c （`ibus_lookup_table_serialize`・`ibus_lookup_table_deserialize`・`ibus_lookup_table_new`）; https://raw.githubusercontent.com/ibus/ibus/main/src/ibusserializable.c （`ibus_serializable_serialize_object`・`ibus_serializable_real_serialize`）; https://raw.githubusercontent.com/ibus/ibus/main/src/ibustext.c （`ibus_text_serialize`）
- **Confidence**: high
- **Why it matters here**: ibus-sekka は libibus なしでこの形を zbus の `Value`（構造体）として手で組む。候補・ラベルは M029 のプリエディットと同じ IBusText の形を再利用できる。libsekka の選択キーは最大 10 個（`libsekka/src/key_options.rs:58` の `MAX_SELECTION_KEYS`）なので page_size の上限 16 に収まる。

## Finding: 向きの値は HORIZONTAL=0・VERTICAL=1・SYSTEM=2、パネルの扱いが違う

- **Claim**: `IBusOrientation` は `IBUS_ORIENTATION_HORIZONTAL = 0`・`VERTICAL = 1`・`SYSTEM = 2`。GNOME Shell の `ibusCandidatePopup.js` は HORIZONTAL 以外（VERTICAL と SYSTEM）を縦に並べ、ibus-ui-gtk3 の `candidatepanel.vala` は SYSTEM のときだけ ibus の設定 `lookup-table-orientation` に従う。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/src/ibustypes.h （144〜153 行）; https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js （`setOrientation`）; https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatepanel.vala （`set_orientation`）
- **Confidence**: high
- **Why it matters here**: fcitx5 版の既定は縦（`fcitx5-sekka/src/sekkaconfig.h:96-97` の `CandidateLayoutChoice::Vertical`）、Windows 版も縦（`windows-sekka/config/src/lib.rs:103`）。設定は M031 なので、M030 は VERTICAL=1 を固定で送れば GNOME Shell でも ibus-ui-gtk3 でも fcitx5 版と同じ縦並びになる（SYSTEM だと gtk3 では利用者の ibus の設定に左右される）。

## Finding: GNOME Shell は送られた表の全候補数と cursor_pos からページと矢印を計算し、ラベルはページ内の位置で引く

- **Claim**: GNOME Shell の `update-lookup-table` の処理は `nPages = ceil(候補数 / page_size)`・`page = floor(cursor_pos / page_size)` で表示するページと候補を切り出し、ラベルは `get_label(i)` を i=0 から（ページ内の位置で）読み、無ければ `DEFAULT_INDEX_LABELS`（`1`〜`0`・`a`〜`f`）を使う。カーソルの強調は `cursor_pos % page_size` で `cursor_visible` のときだけ。`nPages < 2` なら前後のページのボタンを隠し、ボタンの有効は `round || page > 0` などで決める。libibus の `ibus_engine_update_lookup_table_fast` にも「gnome shell は矢印を出すのに前後のページが要る」というコメントがある。
- **Source**: https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js （`update-lookup-table` の処理・`setCandidates`・`updateButtons`・10〜15 行）; https://raw.githubusercontent.com/ibus/ibus/main/src/ibusengine.c （`ibus_engine_update_lookup_table_fast` 2065〜2095 行）
- **Confidence**: high
- **Why it matters here**: INTENT の裁定「libsekka の今のページだけ」（E3）で今のページの候補だけを送ると、GNOME Shell では候補数＝そのページの数で `nPages` が 1 になり、ページの矢印が出ない（ページの見え方は候補とラベルが変わることだけになる）。全候補を送って cursor_pos を libsekka の選択の位置にすれば矢印は出るが、裁定と違う形になる。パネルでのマウス操作は veto なので矢印は見た目だけの差。SC3・E7 の「ページ送りで次のページに変わる」は候補とラベルの入れ替わりで確かめることになる、と decide に渡す要点。

## Finding: ibus-ui-gtk3 もページの切り出しは cursor_pos / page_size で、ラベルは page_size 個まで読む

- **Claim**: ibus-ui-gtk3 の `set_lookup_table_real` は `page_start = cursor / page_size * page_size` から `min(page_start + page_size, 候補数)` までを候補として出し、ラベルは i=0〜page_size-1 の `get_label(i)` を集め、16 個に足りない分は既定の `1.`〜`f.` で埋める。カーソルは `get_cursor_in_page()`。前後のボタンは候補数によらず置かれる。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatepanel.vala （`set_lookup_table_real`）; https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatearea.vala （`LABELS`・`set_labels`・ボタンの配置）
- **Confidence**: high
- **Why it matters here**: 今のページだけを送る形でも、page_size を libsekka のページの候補数以上（選択キーの数 k）にし、cursor_pos をページ内の位置にすれば、gtk3 でも GNOME Shell でもページの全候補とラベルが libsekka の順のまま出る（E3）。ラベルの数はそのページの候補数と同じにする（`sekka_context_get_page_label` は位置がページの候補数以上で NULL を返す）。

## Finding: 補助の文字（aux）は両方のパネルで候補表と同じポップアップの、候補の上に出て、aux だけでもポップアップが開く

- **Claim**: GNOME Shell の候補ポップアップは縦の箱に preedit のラベル・aux のラベル・候補の領域の順で入れ、どれか一つが見えればポップアップを入力位置に開く。ibus-ui-gtk3 も `m_preedit_label`・`m_aux_label`・候補の領域を持ち、どれかが見えれば出して、aux と候補の両方があると区切り線を入れる。
- **Source**: https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js （コンストラクタの箱の組み立て・`update-auxiliary-text`・`_updateVisibility`）; https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatepanel.vala （`update_real`・`create_ui`）
- **Confidence**: high
- **Why it matters here**: fcitx5 版はガイドと Ctrl-X のプロンプトを auxUp（候補の上）に出す（`fcitx5-sekka/src/sekka.cpp:248-267`）。IBus の auxiliary text はパネルで同じく候補の上に出て、候補が無いとき（ガイドは打鍵中に出る）も単独で入力位置に出るので、fcitx5 版と同じ位置関係になる。

## Finding: 補助の文字と候補表は、クライアントがその capability を申告しないときにパネルへ回る

- **Claim**: ibus-daemon の `bus/inputcontext.c` は、エンジンからの `UpdateAuxiliaryText` をクライアントの capabilities に `IBUS_CAP_AUXILIARY_TEXT` があればクライアントへ、無ければパネルへ（inputcontext の GObject 信号）送る。`UpdateLookupTable` も `IBUS_CAP_LOOKUP_TABLE` で同じく分ける。プリエディットは `IBUS_CAP_PREEDIT_TEXT` と embed の設定で分ける。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/bus/inputcontext.c （375〜378 行の `PREEDIT_CONDITION`、2220〜2230・2254〜2296・2334〜2341 行）
- **Confidence**: high
- **Why it matters here**: ふつうのアプリ（GTK・Qt の IM モジュール）は aux と候補表を自分で描かないのでパネルが描く。ガイドを aux に写すと、アプリの文書には入らずパネルにだけ出る（N5）。一方プリエディットに入れるとアプリに埋め込まれて文書の中に見えてしまう。観測方法は pitfalls の担当なので、ここでは転送の分かれ目だけを記す。

## Finding: libsekka の C ABI がページの写しに要る値をすべて返す

- **Claim**: `sekka_context_get_page_start`（ページの先頭の絶対の位置、閉じていると -1）・`sekka_context_get_page_candidate_count`（`min(k, n - start)`）・`sekka_context_get_page_count`（`ceil(n / k)`）・`sekka_context_get_current_page`（`start / k`）・`sekka_context_get_page_label`（位置 0 は既定のキーで `"a. "`、範囲外は NULL）・`sekka_context_get_candidate_index`（選択中の絶対の位置）・`sekka_context_get_candidates`（指定の先頭から）がある。ページは選択中の候補を含む `(index / k) * k` で、k は選択キーの数。fcitx5 版はこれらからページの候補とラベルを作り、カーソルを `選択の位置 - ページの先頭` にしている。
- **Source**: /home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs （2995〜3140 行の doc コメントと実装）; /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekkacandidatelist.cpp （40〜95 行の読み込み、135〜142 行の `cursorIndex`）
- **Confidence**: high
- **Why it matters here**: IBus に写すときの値は libsekka の返り値だけで決まり、ibus-sekka が並べ替えや計算をしなくてよい（N2）。今のページだけを送るなら、page_size = k（選択キーの数、既定 `asdfjkl` で 7）、candidates = ページの候補（`get_candidates(…, page_candidate_count, page_start)`）、labels = `get_page_label(0..count)`、cursor_pos = `get_candidate_index - get_page_start`、cursor_visible = true、round = false、orientation = 1（VERTICAL）。

## Finding: ラベルの文は fcitx5 の形 `"a. "` で、IBus の既定の形とは違う

- **Claim**: `sekka_context_get_page_label` は選択キーの後に `". "` を付けた文（fcitx5 の `CommonCandidateList::setSelectionKey` の形）を返す。GNOME Shell の既定のラベルは `1` のようにドットなし、ibus-ui-gtk3 の既定は `1.` で、どちらも送られたラベルの文をそのまま出す。
- **Source**: /home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs （`sekka_context_get_page_label` の doc コメント 3097〜3112 行）; https://gitlab.gnome.org/GNOME/gnome-shell/-/raw/main/js/ui/ibusCandidatePopup.js （`DEFAULT_INDEX_LABELS`・`box._indexLabel.text = indexes[i]`）; https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatearea.vala （`LABELS`・`set_labels`）
- **Confidence**: high
- **Why it matters here**: 返り値をそのまま IBusText にすれば E3・E4（libsekka の文のまま）を満たすが、パネルでは `a. ` の後ろの空白とパネル自身の余白が重なる。手を加えるなら憲章 III の「結果の改変」に当たらないかを decide が決める（候補ではなく表示の飾りなので、E2E の期待をどちらで書くかに効く）。

## Assigned questions — answers

- リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い） → auxiliary text（`UpdateAuxiliaryText(v, b)`）に写すのが IBus の意味に合う。GNOME Shell と ibus-ui-gtk3 のどちらのパネルでも aux は候補表と同じポップアップの候補の上に出て、候補が無くても単独で入力位置に開く（ibusCandidatePopup.js・candidatepanel.vala）。これは fcitx5 版の auxUp（`fcitx5-sekka/src/sekka.cpp:248-267`、Ctrl-X のプロンプトがあればガイドの代わりに出す）と同じ位置関係。プリエディットに入れるとアプリの文書の中に埋め込まれて見え（inputcontext.c の `PREEDIT_CONDITION`）、N5 の趣旨に反する。「候補表の上」は IBus では aux そのもので、別の表示は無い。
- IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値 → 形は `(s "IBusLookupTable", a{sv} 空, u page_size, u cursor_pos, b cursor_visible, b round, i orientation, av candidates, av labels)`、各要素は IBusText `(s "IBusText", a{sv}, s 文, v IBusAttrList)` を variant に包んだもの（ibuslookuptable.c・ibustext.c・ibusserializable.c）。page_size は 1〜16。今のページだけを送る裁定（E3）での値は page_size = 選択キーの数 k（既定 7）、candidates = `sekka_context_get_candidates(ctx, …, page_candidate_count, page_start)`、labels = `sekka_context_get_page_label(ctx, 0..page_candidate_count)`、cursor_pos = `get_candidate_index - get_page_start`、cursor_visible = true、round = false、orientation = 1（VERTICAL、fcitx5 版・Windows 版の既定の縦に合わせる）。候補が無い（`get_page_start` が -1）ときは `UpdateLookupTable(空の表, false)` か `HideLookupTable`。注意: この形だと GNOME Shell は `nPages` を 1 と計算してページの矢印を出さない（全候補を送れば出るが裁定と違う）。

## Dead ends

- IBus の公式 API 文書（ibus.github.io の docs）で直列化の形を確かめること — 文書には GVariant の形が書かれておらず、ソースの `ibus_lookup_table_serialize` が唯一の一次の情報源だった
- ibus-ui-gtk3 のページのボタンの有効・無効の判定 — candidatearea.vala はボタンを常に置き、ページ数で無効にする処理が見当たらなかった（GNOME Shell の `updateButtons` だけが判定する）
