# Evidence — similar

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: similar
Questions assigned: リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い）

## Finding: IBus 本体の GTK のパネルは補助の文字（aux）を候補表の上に置き、候補表が無くても aux だけで窓を出す

- **Claim**: ibus の `ui/gtk3/candidatepanel.vala` は縦の箱に preedit のラベル → aux のラベル → 区切り線 → 候補の領域の順に詰め（`pack_all_widgets`）、`update_real` は「候補の領域・preedit・aux のどれかが見える」ときに窓を出す。aux だけが見えるときは区切り線を隠すだけで、窓は出る。Wayland では aux の更新を 100ms の `Timeout` で遅らせる。
- **Source**: https://raw.githubusercontent.com/ibus/ibus/main/ui/gtk3/candidatepanel.vala（`pack_all_widgets`・`update_real`・`set_auxiliary_text`）
- **Confidence**: high
- **Why it matters here**: ガイドは候補表の無い打鍵中に出るので、aux が候補表なしで見えることが写し先の前提になる。aux は候補の「上」なので fcitx5 の auxUp と同じ位置になる（Wayland の 100ms の遅れは SC2 の 0.4 秒の幅の中に収まるが、E2E は信号で観測するので影響しない）。

## Finding: GNOME Shell の候補ポップアップも preedit → aux → 候補の縦並びで、aux だけでも出る

- **Claim**: gnome-shell の `js/ui/ibusCandidatePopup.js` は `St.BoxLayout`（VERTICAL）に `_preeditText`・`_auxText`・`_candidateArea` をこの順に足し、`_updateVisibility` は画面のキーボード（OSK）が出ていない限り三つのどれかが見えれば出す。`update-auxiliary-text` の `visible` をそのまま `_auxText.visible` にする。
- **Source**: https://raw.githubusercontent.com/GNOME/gnome-shell/main/js/ui/ibusCandidatePopup.js（`_init` の box の組み立て、`update-auxiliary-text`・`_updateVisibility`）
- **Confidence**: high
- **Why it matters here**: SC3・SC4 の手確認の環境（GNOME の仮想環境）で、aux に送ったガイドとプロンプトが候補の上に見えることの直接の根拠。OSK が出ているときはポップアップ全体が隠れる点は手順書の前提に書く価値がある。

## Finding: ibus-rime は aux だけを時計つきで出す（候補表もプリエディットも無い状態で）

- **Claim**: ibus-rime の `status_hint.c` は合成の無いとき（`context.composition.length == 0`、プリエディットと候補表は隠す）に `ibus_engine_update_auxiliary_text(..., TRUE)` で入力モードの印を出し、`g_timeout_add` の時計で `ibus_engine_hide_auxiliary_text` する。合成が始まる・フォーカスを失う・無効になると時計を `g_clear_handle_id` で止めて隠す（`rime_engine.c` の focus-out・disable・合成中の分岐）。
- **Source**: https://raw.githubusercontent.com/rime/ibus-rime/master/status_hint.c 、https://raw.githubusercontent.com/rime/ibus-rime/master/rime_engine.c（`ibus_rime_update` の Case 1/Case 2、focus-out・disable の dismiss）
- **Confidence**: high
- **Why it matters here**: 「時計で aux だけを出し替える」既存の IBus エンジンの実例で、リアルタイムガイド（SC2）の形に最も近い。フォーカスの喪失などで時計を止めて古い表示を出さないのは E6 と同じ守り方。

## Finding: ibus-mozc は打鍵中のサジェストを候補表に、フッター（案内の文）を aux に出す

- **Claim**: mozc の `ibus_candidate_window_handler.cc` は、候補（サジェストを含む。`SUGGESTION` のときはページの大きさを候補の数に縮める）を `IbusLookupTable` に、候補窓の `footer` の label・sub_label と `n/m` を `UpdateAuxiliaryText` に送り、候補窓が無いときは aux も隠す。
- **Source**: https://raw.githubusercontent.com/google/mozc/master/src/unix/ibus/ibus_candidate_window_handler.cc（`GetFooterText`・`UpdateCandidateWindow`・`UpdateAuxiliaryText`）
- **Confidence**: high
- **Why it matters here**: 日本語エンジンで「候補とは別の案内の1行」を aux に置く先例。ただし mozc は打鍵中の予測を候補表に出す（選べる候補として）。Sekka のガイドは選べる候補ではなく「Ctrl-J で出る第1候補」の表示だけなので、候補表に入れるとラベルのキーで選べるように見え、N3・N5 と食い違う。

## Finding: ibus-skk（libskk）は辞書登録をプリエディットに、aux は候補の注釈だけに使い、削除の確認は出さない

- **Claim**: ibus-skk の `engine.vala` は aux を候補表が見えているときの候補の注釈（annotation）にだけ使い、候補表を隠すとき aux も隠す。辞書登録の促しは libskk の `context.vala` の `update_preedit` が `▼よみ【…` をプリエディットに組み立てる。候補の削除（`purge-candidate`）は `state.vala` で確認なしに即座に消して reset する。
- **Source**: https://raw.githubusercontent.com/ueno/ibus-skk/master/src/engine.vala（`set_lookup_table_cursor_pos`）、https://raw.githubusercontent.com/ueno/libskk/master/libskk/context.vala（`update_preedit`）、https://raw.githubusercontent.com/ueno/libskk/master/libskk/state.vala（`purge-candidate`）
- **Confidence**: high
- **Why it matters here**: 日本語の SKK 系で、プロンプトをプリエディットに入れる先例はあるが、それは単語登録（M031 の範囲）であり、Ctrl-X の確認の先例にはならない。Sekka の Ctrl-X は確認つき（fcitx5 版の挙動）なので、確認の文の置き場は他エンジンに先例が無く、fcitx5 版・Windows 版との一致で決めることになる。

## Finding: ibus-anthy・ibus-libpinyin・ibus-typing-booster も aux を候補表の付記（件数・読み・状態）に使う

- **Claim**: ibus-anthy の `engine.py` は変換中に `( n / m )` を aux に出し候補表と同じ可視性にする。ibus-libpinyin の `PYPFullPinyinEditor.cc` は従来・互換の表示ではピンインを aux に、compact の表示ではプリエディットに出す。ibus-typing-booster の `hunspell_table.py` の `_update_aux` は件数・状態の印を aux に出し、候補が0件なら隠す。typing-booster の inline completion は第1候補をプリエディットに入れて候補表と aux を隠す。
- **Source**: https://raw.githubusercontent.com/ibus/ibus-anthy/main/engine/python3/engine.py（`update_aux_string` の呼び出し 1262・1350 行付近）、https://raw.githubusercontent.com/libpinyin/ibus-libpinyin/master/src/PYPFullPinyinEditor.cc（`updateAuxiliaryText`）、https://raw.githubusercontent.com/mike-fabian/ibus-typing-booster/main/engine/hunspell_table.py（`_update_aux`・`_update_lookup_table`）
- **Confidence**: high
- **Why it matters here**: aux は「候補表の上に出る付記の1行」として広く使われ、パネルもそう描く。プリエディットに第1候補を入れる形（typing-booster）は、Sekka ではプリエディットが打鍵中のかなの正なので両立しない。

## Finding: プリエディットに入れた文は、フォーカスの喪失で確定されうる

- **Claim**: IBus の `ibus_engine_update_preedit_text_with_mode` は `IBUS_ENGINE_PREEDIT_COMMIT` のときフォーカスを失うとプリエディットの中身を確定し、`IBUS_ENGINE_PREEDIT_CLEAR` のときは消すだけと文書化されている。typing-booster は inline completion の後に COMMIT のモードで更新している。
- **Source**: https://ibus.github.io/docs/ibus-1.5/IBusEngine.html（`ibus_engine_update_preedit_text_with_mode`・`IBusPreeditFocusMode`）、https://raw.githubusercontent.com/mike-fabian/ibus-typing-booster/main/engine/hunspell_table.py
- **Confidence**: medium
- **Why it matters here**: ガイドやプロンプトをプリエディットに混ぜると、モードの選び方しだいで N5（ガイド・プロンプトが文書に確定されない）を破る道ができ、また M029 のプリエディットの E2E（下線・カーソル）の期待とも混ざる。aux はアプリに渡らないので N5 を構造で守れる。

## Finding: fcitx5 版はガイドも Ctrl-X のプロンプトも auxUp（候補の上）に出し、プロンプトがガイドに勝つ

- **Claim**: `fcitx5-sekka/src/sekka.cpp` の `updatePreedit` は `sekka_context_get_purge_prompt` を `purgeAuxUpText` で、無いときだけ `sekka_context_get_live_guide` を `guideAuxUpText` で `inputPanel().setAuxUp` に置き、候補表は `setCandidateList` で別に付ける。単語登録中はガイドを出さない。ガイドの時計は `syncGuideTimer`（303〜349 行）。
- **Source**: /home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp（213〜349 行）
- **Confidence**: high
- **Why it matters here**: IBus の aux は fcitx5 の auxUp と同じ「候補の上の1行」なので、aux に写すと fcitx5 版と同じ位置・同じ優先（プロンプト > ガイド）を保てる（SC1・SC4、憲章 III の忠実な表示）。

## Finding: Windows 版も同じ優先で、プロンプトは候補ページの上、候補が無ければガイドの1行の窓に出す

- **Claim**: `windows-sekka/tip/src/tsf/mod.rs` の `present` は、候補があるとき Ctrl-X の行を `Above::Purge` として候補ページの上に描き、候補が無いときはガイドの1行の窓にプロンプトを（settle なしで）出し、ガイドは候補窓と同時には出さない。
- **Source**: /home/yuta/Documents/sekka-fcitx5/windows-sekka/tip/src/tsf/mod.rs（`present`、260〜310 行付近）、/home/yuta/Documents/sekka-fcitx5/windows-sekka/tip/src/tsf/candidate_ui.rs（`enum Above`）
- **Confidence**: high
- **Why it matters here**: 「候補の上の1行、候補が無ければその1行だけ」は IBus の aux（候補表あり・なしの両方で見える）にそのまま写る。三つの実装で置き場がそろう。

## Assigned questions — answers

- リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い） → 既存のエンジンとパネルの証拠は auxiliary text を指す。IBus の GTK のパネル（candidatepanel.vala）と GNOME Shell のポップアップ（ibusCandidatePopup.js）は、どちらも aux を候補表の上に描き、候補表が無くても aux だけで窓を出す。ibus-rime は候補表もプリエディットも無い状態で aux だけを時計で出し替えて隠す実例で、ガイドの形に最も近い。mozc・anthy・libpinyin・typing-booster も aux を候補の付記の1行に使う。プリエディットに入れる先例（libskk の単語登録、typing-booster の inline completion）はあるが、Sekka ではプリエディットが打鍵中のかなの正で、COMMIT のモードでは確定されうるので N5 と M029 のプリエディットの E2E に触れる。候補表に入れる形（mozc のサジェスト）は選べる候補に見え N3 と合わない。fcitx5 版（auxUp、プロンプトがガイドに勝つ）と Windows 版（候補の上の行、候補が無ければ1行の窓）とも位置と優先がそろう。Ctrl-X のような確認のプロンプトを出す IBus の日本語エンジンの先例は見つからなかった（libskk は確認なしで消す）ので、その置き場は fcitx5 版・Windows 版との一致が根拠になる。

## Dead ends

- ibus-libpinyin の `PYPinyinEditor.cc` の `updateAuxiliaryText` — `#if 0` で無効になっており、実際の使い方は `PYPFullPinyinEditor.cc` にあった。
- ibus-skk・libskk で削除の確認のプロンプトを探した — `purge-candidate` は確認なしで即座に消すので、Ctrl-X の確認の先例にならない。
- ibus-anthy の単語登録 — 外部の辞書ツールを起動する形で、エンジンの表示（aux・プリエディット）の先例にならないので深追いしなかった。
