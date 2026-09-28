# Phase 10: 単語登録 - Context

**Gathered:** 2026-09-28
**Status:** Ready for planning

<domain>
## Phase Boundary

変換中に候補に出てこない語を、その場で登録できるようにする。読みは変換対象のひらがな、単語は登録モードの中で Sekka 自身の変換を使って組み立てる。Enter でユーザー辞書に登録し、同時にアプリへ確定する。登録した語は以後の変換（完全一致・あいまい一致）で候補に出て、fcitx5 を再起動しても残る（REG-01〜REG-10）。

このフェーズで行うこと:
- Ctrl-R で登録モードに入る入口と、読みの取り方。
- 登録モードの表示（読みは入力位置、単語はポップアップ）と、段数に制限の無い再帰登録。
- 登録モード中のキーの意味（Enter・Esc・BS・未変換ローマ字・その他のキー）。
- 取消・フォーカス喪失・IM 切替での後始末と、登録語の順位。

このフェーズでは扱わないこと: Alt 素通し（Phase 11）、E2E・実機での統合検証の仕上げ（Phase 11 の TEST-04/05）、登録語の削除（REG-F1）、送り仮名つき語の登録、学習の MRU 化。

</domain>

<decisions>
## Implementation Decisions

### 入口と読み
- **D-167（Ctrl-R は確定表示中と候補ウインドウ中の両方で受ける）:** 1回目の C-j で第1候補が確定表示されている状態でも、候補ウインドウ（2回目以降の C-j、D-08改）を開いている状態でも、C-r で登録モードに入る。ローマ字入力中の C-r は、今までどおり D-03（ローマ字を確定して C-r をアプリへ送る）のまま変えない。
  - 代償: 確定表示中の C-r はアプリへ送られなくなる（例: bash で `Nihongo C-j C-r` と打っても、確定してから履歴検索、にはならない）。ユーザーはこれを承知で採った。
  - 経緯: ユーザーは一度、本家と同じ「候補ウインドウ中だけ」（SKK と同じく、候補に無いのを確かめてから登録するのが通常の流れ、という理由）を選んだ。その後、「1回目の C-j の時点でも使えた方が良い」と改めた。
  - 分岐は `dispatch_input` の D-12 フラッシュ（`flush_last_commit`）**より前**に置く。フラッシュを先にすると `last_commit` が消え、読みを拾えない（D-160 の BS と同じ理由）。
- **D-168（読みは、打ったローマ字をかなにしたもの）:** 候補自身の読み（`Candidate.reading`、辞書の見出し）は使わない。あいまい一致で出た候補の上で C-r を押しても、読みは打ったとおりになる（例: `Seka` なら「せか」）。
  - 研究の「相違点3」は ARCHITECTURE.md 案に決まる: `LastCommit` に `reading: String` を足し、`build_candidate_list` の送りなし分岐の `full_kana` をそこへ伝える。reselect や confirm をまたいでも、`raw_romaji` と同じ規律で引き継ぐ。
  - ユーザー辞書の見出しはかなの読み。あいまい一致用のローマ字索引は、`roman_index.insert` の中で読みから `kana_to_hepburn` によって作られる（D-73）。登録時のつづりは保存しない（本家も同じ）。
- **D-169（送り仮名つき・数字・記号の入力では、C-r は消費して何もしない）:** 本家と同じ扱い（`sekka.el:707-714`）。確定表示中でも候補ウインドウ中でも、表示・確定・アプリへの送出を一切変えない。「いつもの C-r として確定して送る」扱いにはしない。
  - 対象は `classify_input_shape` と送り仮名の分割の結果で判断する。受け付けるのは、送りなしの CaseBased（先頭だけ大文字など）と、すべて小文字の HiraganaConvertible。受け付けないのは、送り仮名つき（`KaKu` のように見出しが「かk」になるもの）、NumberOnly・NumberPrefixed、Symbol。
  - 送りなしで打ち直せば登録できる（`Kaku C-j C-r` → かく → 書く）。

### 登録モードの見え方
- **D-170（P3: 読みは入力位置、単語はポップアップで組み立てる）:** ユーザーの提案で、SKK日本語入力FEP を参考にした。
  - アプリの入力位置（client preedit）には、**いちばん外側の段の読みだけ**を、括弧を付けず**下線だけ**で出す（例: `せっか`）。
  - ポップアップの上段（aux 上段＋panel preedit）で単語を組み立てる。ラベルは `登録 `（例: `登録 石Ka▏`、カーソルは末尾）。内側の段で候補ウインドウを開いたときは、同じポップアップの下段に候補が並ぶ。
  - 根拠（ソースで確認済み）: fcitx5 は入力コンテキストごとに `InputPanel` を1つだけ持ち、classicui はその上段に `{auxUp, preedit}` をカーソルつきで描き、下に候補を並べる。候補が無くても上段に文字があれば表示される（fcitx5 `src/ui/classic/inputwindow.cpp:350-378, 458`）。client preedit と panel preedit は別々に設定できる。2枚目のポップアップを IME から出す API は無い。自前で窓を描くのは UI 層を自作することになるので範囲外（ユーザー確認済み）。
  - 研究の「相違点2」はどちらの案でもなく P3 に決まり、ARCHITECTURE.md が目指した「C++ 無改修」はなくなる。`sekka.cpp::updatePreedit`（`:199-`）に、登録中は client preedit と panel の表示を分ける処理を足す。読み・ラベル・組み立て中の単語などを別々に取り出すための C ABI も増やす（研究の「相違点1」も、C ABI を追加する方に決まる。形は Claude の裁量）。
  - アプリが client preedit に対応していない場合（`sekka.cpp:211-214` の分岐）は、読みと単語をまとめてポップアップに出す（並べ方は Claude の裁量）。
  - — **Reversibility:** costly — `sekka.h` の C ABI が増え、C++ 側の preedit の描き方が変わる。元に戻すと、公開ヘッダーと capi テスト・ctest をまとめて差し戻すことになる。
- **D-171（再帰登録は段数の制限なし。内側の段の読みはポップアップ上段に連ねる）:** SKK と同じく、登録中にもう一度登録できる（R3）。
  - 表示（D1、ユーザー提示のスクリーンショットどおり）: ポップアップ上段は、2段目以降の読みを外から順に空白で区切って並べ、その後に `登録 ` と、いちばん内側の段の組み立て中の単語を置く。例は、入力位置 `けんこう`、ポップアップ `とうき はかい とうこつ 登録 と▏`（読みの順は けんこう → とうき → はかい → とうこつ → ど）。外側の段の組み立て途中の単語は、内側の段を抜けるまで表示しない。
  - 段ごとの規則: 内側の段の Enter は「その段の（読み, 単語）を登録し、単語を一つ外側の段の単語欄の末尾に足す」。アプリへは出さない。Esc は「その段だけを取り消し、一つ外側の段の、C-r を押す直前の状態に戻る」。
  - 登録中の C-r（再帰の入口）も D-167/D-169 に従う: 内側が確定表示中か候補ウインドウ中なら入り、送り仮名などの入力なら何もしない。
  - ARCHITECTURE.md の案C（`RegistrationSession { reading, inner: SekkaContext, draft }` を入れ子に持つ）なら、再帰は自然に表せる。段数の上限は設けない。
  - 作り方の例（段が1つ増えるだけで単語欄は失わない）: `S e k k a C-j C-r S e k i C-j C-r I s h i C-j Enter K a C-j Enter`。せき → 石 を登録してから、せっか → 石火 を登録し、アプリに石火を確定する。

### 登録モード中のキー
- **D-172（Enter は、内側がどの状態でも「今の表示で登録する」。E1）:** 内側の状態ごとに次のとおり。
  - 候補ウインドウ中: 選んでいる候補で決定し、そのまま登録する。
  - 確定表示中: 表示中の語を単語欄に足して登録する。
  - ローマ字入力中: D-176 に従う。
  - 登録して、いちばん外側の段ならアプリへ確定する（REG-03）。内側の段なら D-171 に従う。
  - 本家の E2（1回目で決定、2回目で登録。`sekka.el:137`）は採らない。
- **D-173（誤登録への対策は先回りして入れない）:** 「途中で Enter を押すと未完成の単語が登録され、v1.3 には消す手段が無い」という弊害は、ユーザーが承知している。C-m を登録中だけ特別扱いする緩和策は入れない。内側の変換にそのまま任せるので、候補ウインドウ中の C-m は D-09 どおり「決定だけ」になる。不便が出てから対策を考える。
- **D-174（取消は段ごとに効く。X1）:** 内側の候補ウインドウ中の Esc・q・C-g は、ウインドウを閉じるだけ（D-09 のまま）。それ以外の状態（確定表示中・ローマ字入力中・単語欄が空）の Esc・C-g は、その段の登録を取り消す。q は、候補ウインドウの外ではただのローマ字として扱う。本家も、候補選択中の C-g は選択の取消で、ミニバッファでもう一度 C-g を押すと登録から抜ける。
- **D-175（内側を削り切ったあとの BS は、単語欄の末尾を1文字消す。B1）:** 内側の BS は D-160/161 のまま（確定表示中や候補ウインドウ中なら、元のローマ字に戻して1文字削る）。内側が空になったら、単語欄の末尾を1文字消す。単語欄は「アプリの代わり」として扱う（登録の外で、確定後の BS がアプリの文字を1文字消すのと同じ）。単語欄も空なら、BS は消費して何もしない（読みは削らない、登録を取り消さない、アプリへ送らない）。単語欄は、語ごとに元のローマ字を覚えない、ただの文字列でよい。
- **D-176（未変換のローマ字が残ったままの Enter は、ローマ字のまま単語に入れて登録する。M1）:** D-03 の「ローマ字のまま確定」と同じ扱い。ASCII の語を登録する経路になる（例: 読み りなっくす で `L i n u x Enter` → Linux）。C-j を押し忘れたときの誤登録は、D-173 と同じく承知の上で扱う。研究の PITFALLS.md（Pitfall 2 の「未確定ローマ字混じりのまま永続化」）は、この決定で上書きする。
- **D-177（登録の外ならアプリへ送るキーは、登録中は消費して何もしない。F1）:**
  - 対象: Tab・矢印・Home・End・Delete・F キー、上の表に無い Ctrl＋英字など。単語欄も内側の状態も変えない（内側の確定も起こさない）。アプリへは送らない。
  - 記号・スペースなど、印字できるがローマ字にならないキーは、D-158 と同じく今の確定に連結して単語欄に入れる。**内側が空のときも単語欄の末尾に足す**（登録の外なら未消費でアプリへ届く場面。例: `C++` の2つ目の `+`）。
  - Alt＋キーも、登録中は何もしない。→ **Phase 11 への申し送り:** ALT-01（Alt 素通し）は「登録中は素通ししない」ことを前提に設計する。
- **D-178 [informational]（登録中のキーの一覧）:** ローマ字と C-j は、内側でいつもどおり（入力・変換・選び直し）。候補ウインドウ中の Space・C-n・C-p・C-a・C-u・C-i・C-k・C-l・C-e・C-m は D-09 のまま。Enter は D-172/D-176。Esc・C-g・q は D-174。BS は D-175。C-r は D-171。その他は D-177。

### 抜け方と登録語の順位
- **D-179（取消の戻り先は、C-r を押す直前の状態そのもの）:** 確定表示中から入ったなら、同じ候補の確定表示に戻る。候補ウインドウ中から入ったなら、同じ候補を選んだウインドウに戻る。内側の段なら、一つ外側の段の、C-r を押す直前の状態に戻る（REG-04）。何も登録せず、何も確定しない。取り消した段で消費した `last_commit` は、学習にも記録しない。
- **D-180（フォーカス喪失では全段を捨てる）:** D-14 と同じく、何も確定せず、何も登録せず、全段を捨てる（REG-10）。
- **D-181（IM 切替・明示リセットでは、入力位置に見えている読みを確定する。G3）:** D-15 の原則「アプリの画面に見えているものを確定する」をそのまま当てはめる。いちばん外側の段の読み（ひらがな、例: `せっか`）を確定し、登録は全段を捨てる。組み立て途中の単語は出さない（REG-10）。C-r 前の候補（例: 赤化）も確定しない。明示リセットは、例えば gedit でマウスをクリックして同じ欄の中でカーソルを動かしたときに届く。
- **D-182（登録は「その読みの先頭へ移す」操作。K1）:**
  - 新規の登録でも、同じ（読み, 単語）の再登録でも、その語の頻度を「その読みのユーザー辞書エントリ内の最大の頻度＋1」にする。重複は作らない（REG-06）。
  - `record_selection`（＋1）とは別の、ユーザー辞書の独立した操作として切り出す。書き込みは CAS の中で行い、成功した後に D-73 のローマ字索引と D-95 の SymSpell 索引へ必ず反映する（`record_selection` と同じ規律）。失敗しても確定は止めない（D-35）。
  - 理由: 今の学習は頻度順（D-36/D-40）なので、＋1だけでは、その読みで以前に別の語を学習していると先頭にならない（REG-07 を満たさない）。ユーザーは将来、学習を MRU（本家どおり、確定した語を先頭へ移す）にする予定で、そのとき通常の学習をこの操作に置き換えれば済むように作る（todo `2026-09-28-switch-learning-to-mru.md`）。
  - — **Reversibility:** costly — 書き込まれた頻度はユーザー辞書（sled）に残る。操作の意味を変えると、既存データの解釈にも関わる。
- **D-183（REG-07 の「第1候補」の範囲）:** 大文字を含む入力（`Sekka C-j`）で第1候補になれば満たす。すべて小文字の入力（`sekka C-j`）は D-07 の群の順（ひらがな → カタカナ → 英字 → 辞書の語）が優先するので、辞書の語の群の先頭になれば満たす。D-07 は変えない（ユーザー確認済み）。

### Claude's Discretion
- **登録直後の永続化:** 登録が成功したら、そのユーザー辞書を明示的にディスクへ書く（`Dictionary::save` / `UserDict::save` = `db.flush()`、D-102）ことを推奨する。前提の出どころ: 今は sled crate の既定値（500ms ごとの書き出し）と、fcitx5 の AutoSavePeriod の既定値（30分）に任せている。どちらも我々が選んだ値ではない。REG-09 を強制終了に対しても確実にするため。失敗は確定を止めない（D-35）。
- **単語欄が空のままの Enter（REG-05）:** 登録しない。登録モードに留まって何もしないか、取消と同じ扱いにするかは Claude の裁量（推奨は「留まって何もしない」）。いずれにしても、アプリへは何も確定しない。
- **C ABI の形:** 読み・段の連なり・組み立て中の単語・登録中かどうかを、どの関数で取り出すか。
- **client preedit 非対応アプリでの、ポップアップの並べ方。**
- **`flush_last_commit` の防御ガード（登録中は学習を記録しない）と、`is_registering` の置き場所**（ARCHITECTURE.md の案に沿う）。
- **`capi.rs` の `dispatch_input` / `handle_selecting_key` を `&mut SekkaContext, &mut bool` に一般化して、内側の段に使い回すかどうか**（ARCHITECTURE.md の案。挙動は変えない）。

### Folded Todos
- **Add user word registration (original Sekka key possibly Ctrl-R)**（`.planning/todos/pending/2026-09-27-add-user-word-registration.md`）: このフェーズそのもの。本家のキーは Ctrl-R で確定（`sekka.el:150`）。登録 UI は IME 内の登録モード。`UserDict::record_selection` の土台（D-73/D-95 の索引フック）を使う。Input 状態の Ctrl＋英字（D-03）との衝突は、D-167 でローマ字入力中を対象から外して避けた。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### フェーズの範囲と要件
- `.planning/ROADMAP.md` §Phase 10 — Goal と成功基準1〜5
- `.planning/REQUIREMENTS.md` — REG-01〜REG-10、Out of Scope（外部ツールでの登録、まとめて登録、Alt トグル）
- `.planning/PROJECT.md` §Current Milestone v1.3 / Key context — 案A（IME 内の登録モード）の確定、本家は判断材料

### v1.3 の研究（相違点1〜3はこの CONTEXT で決着済み。D-168・D-170 を参照）
- `.planning/research/SUMMARY.md` — 研究の要約と相違点1〜4
- `.planning/research/ARCHITECTURE.md` — 案C（`RegistrationSession` の入れ子）、`LastCommit.reading`、Ctrl-R を D-12 フラッシュより前に置くこと、`capi.rs` の一般化
- `.planning/research/PITFALLS.md` — 学習の出口を1本に保つ、索引の更新漏れ、フォーカスアウト（Pitfall 2 の一部は D-176 で上書き）
- `.planning/research/FEATURES.md` — 本家・SKK・Mozc の比較
- `.planning/research/STACK.md` — `setAuxUp` などの fcitx5 API

### 既存の操作モデルの決定（登録モードの内側で、そのまま効く）
- `.planning/milestones/v1.2-phases/09-backspace/09-CONTEXT.md` — D-158（印字キーを確定に連結）、D-160/D-161（BS は元のローマ字に戻す）、D-162
- `.planning/milestones/v1.2-phases/08-candidate-ranking/08-CONTEXT.md` — D-144〜D-147（段 → 頻度の比較順）
- `.planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-CONTEXT.md` — D-34/D-37（学習の出口は1本）、D-35（記録の失敗は確定を止めない）、D-36（`record_selection`）、D-40（疎オーバーレイ）
- `.planning/milestones/v1.0-phases/04-user-dictionary-learning/04-CONTEXT.md` — D-98/D-102（save の経路）
- D-03・D-08改・D-09・D-12・D-14・D-15・D-73・D-95・D-110 は、`.planning/PROJECT.md` の Key Decisions 表と、`libsekka/src/capi.rs` / `context.rs` のコメントにある

### 本家と外部ソース（リポジトリ外）
- kiyoka/sekka `emacs/sekka.el:135-150`（候補選択モードのキーマップ、`C-r` → `sekka-add-new-word`）、`:668-745`（登録の流れ、送りなしの形だけ受け付ける）
- kiyoka/sekka `emacs/sekka-jisyo.el:479-509`（MRU 学習）、`:590-612`（`sekka-jisyo-register-word`、重複は何もしない、新しいキーは索引に足す）
- fcitx5 `src/ui/classic/inputwindow.cpp:350-378, 458`（ポップアップ上段は auxUp＋preedit、下段は候補、表示の条件）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `UserDict::record_selection`（`libsekka/src/dictionary/user_dict.rs:160-230`）: CAS による書き込みと、D-73/D-95 の索引フックの手本。D-182 の「先頭へ移す」操作は、この構造（CAS の中で書き、成功後に索引へ入れる）を写して作る。
- `SekkaContext`（`libsekka/src/context.rs`）: 登録の内側の段として丸ごと再利用する（ARCHITECTURE 案C）。`backspace`（:432）、`confirm`（:610）、`cancel`（:666）、`finalize_staged`（:690）、`begin_reselect`（:803）、`next_candidate`（:576）。
- `build_candidate_list`（`context.rs:824-`）: 送りなしの分岐で `full_kana` を計算しており、D-168 の読みの出どころになる。
- `SekkaEngine::save` / `sekka_dictionary_save`（`fcitx5-sekka/src/sekka.cpp:350-370`）: 明示的な save の既存経路。

### Established Patterns
- 学習の記録点は `flush_last_commit` の1か所（D-34/D-37）。登録は別の書き込みの操作（D-182）を持つが、通常の確定で学習を二重に記録しないこと。
- 非トリガーキーの分岐は Rust 側（`capi.rs` の `handle_selecting_key`（:116）と `dispatch_input`（:227））。C-r は、C-a などと同じく設定できない内部ショートカット（D-110 の境界の外）。
- `sekka_context_process_key_event`（`capi.rs:416-464`）は、「Selecting なら handle_selecting_key、それ以外は dispatch_input」という分岐を持つ。登録中かどうかを判定する分岐をこの前に1段足す。
- `SekkaState::reset(commitPending)`（`sekka.cpp:167-192`）: D-14（false）と D-15（true: `confirm_candidate` の後に `checkAndCommit`）の分岐。D-180/D-181 はここを通る。
- テストは3層（`cargo test` / `ctest` / `pytest`、`.planning/config.json` の test_command）。

### Integration Points
- `fcitx5-sekka/src/sekka.cpp::updatePreedit`（:195-）: D-170 の client preedit と panel（auxUp＋preedit＋候補）の振り分けを足す。
- `fcitx5-sekka/src/sekka.h` と `libsekka` の C ABI: 登録の表示用の getter を追加する。
- `fcitx5-sekka/src/sekkacandidatelist.{h,cpp}`: 登録中の内側の段の候補を出す（getter が内側へ委譲するなら、変更は小さい）。

</code_context>

<specifics>
## Specific Ideas

- 見た目の手本は **SKK日本語入力FEP**（Windows）の再帰登録。ユーザーが示したスクリーンショットでは、入力欄に下線つきの `けんこう`、ポップアップの1行に `とうき はかい とうこつ 登録 と▏` と候補（`A:努;努力 S:弩;石弓 …`）が並んでいる。fcitx5 では、候補はポップアップの下段に並ぶ。
- 打鍵列の例（D-167）: `S e k k a C-j C-r S e k i C-j K a C-j Enter` で「せっか → 石火」を登録してアプリへ確定する（16打鍵）。
- 読みの登録はかなが単位。つづり（`Sekka` と `Seltuka`）の違いは登録結果に影響しない。

</specifics>

<deferred>
## Deferred Ideas

- **送り仮名つき語の登録**（送りありの見出し「かk」に語幹だけを登録する形。D-169 で見送った）
- **学習の MRU 化** — todo `.planning/todos/pending/2026-09-28-switch-learning-to-mru.md` に記録済み。D-182 の操作を通常の学習に流用する想定。
- **誤登録への緩和策**（登録中の C-m を決定専用にする、など） — D-173。使ってみて不便が出たら検討する。
- **登録語の削除**（REG-F1） — 既に Future Requirements にある。D-173・D-176 で誤登録を許容しているので、優先度が上がる可能性がある。
- 採らなかった案（記録として）: SKK 式の「候補を送り切ると自動で登録モードに入る」（案4）。2枚目のポップアップ窓（fcitx5 の API では不可）。

### Reviewed Todos (not folded)
- Pass through Alt-modified keys as plain keys for Vim — Phase 11 の範囲。登録中の Alt の扱いは D-177 で申し送った。
- Decide phase branch model and restore worktree isolation without origin — ツールの問題で、このフェーズの範囲外。
- Claude Code chat input loses committed text… — 別の不具合で、範囲外。
- Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first — 学習の単位の問題。MRU 化の todo と関連するので、そちらで扱う。

</deferred>

---

*Phase: 10-word-registration*
*Context gathered: 2026-09-28*
