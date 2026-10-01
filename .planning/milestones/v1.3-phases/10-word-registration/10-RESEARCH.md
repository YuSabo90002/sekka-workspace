# Phase 10: 単語登録 - Research

**Researched:** 2026-09-28
**Domain:** fcitx5 IME アドオン（C++20, fcitx5-sekka）＋ Rust 変換エンジン（C ABI, libsekka）への機能追加。単語登録モード（再帰対応・preedit/panel 分割表示）
**Confidence:** HIGH（本ドキュメントの記述はほぼ全て、このセッションで実ファイルを直接読んで得た。行番号付きで引用した箇所は `[VERIFIED: path:lines]`。10-CONTEXT.md の決定・milestone研究の結論をそのまま採用した箇所は `[CITED: ...]`）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions（D-167〜D-183、`.planning/phases/10-word-registration/10-CONTEXT.md` より逐語コピー）

- **D-167（Ctrl-R は確定表示中と候補ウインドウ中の両方で受ける）:** 1回目の C-j で第1候補が確定表示されている状態でも、候補ウインドウ（2回目以降の C-j、D-08改）を開いている状態でも、C-r で登録モードに入る。ローマ字入力中の C-r は、今までどおり D-03（ローマ字を確定して C-r をアプリへ送る）のまま変えない。
  - 代償: 確定表示中の C-r はアプリへ送られなくなる。
  - 分岐は `dispatch_input` の D-12 フラッシュ（`flush_last_commit`）**より前**に置く。フラッシュを先にすると `last_commit` が消え、読みを拾えない（D-160 の BS と同じ理由）。
- **D-168（読みは、打ったローマ字をかなにしたもの）:** 候補自身の読み（`Candidate.reading`、辞書の見出し）は使わない。あいまい一致で出た候補の上で C-r を押しても、読みは打ったとおりになる（例: `Seka` なら「せか」）。
  - `LastCommit` に `reading: String` を足し、`build_candidate_list` の送りなし分岐の `full_kana` をそこへ伝える。reselect や confirm をまたいでも、`raw_romaji` と同じ規律で引き継ぐ。
  - ユーザー辞書の見出しはかなの読み。あいまい一致用のローマ字索引は、`roman_index.insert` の中で読みから `kana_to_hepburn` によって作られる（D-73）。登録時のつづりは保存しない（本家も同じ）。
- **D-169（送り仮名つき・数字・記号の入力では、C-r は消費して何もしない）:** 本家と同じ扱い（`sekka.el:707-714`）。確定表示中でも候補ウインドウ中でも、表示・確定・アプリへの送出を一切変えない。「いつもの C-r として確定して送る」扱いにはしない。
  - 対象は `classify_input_shape` と送り仮名の分割の結果で判断する。受け付けるのは、送りなしの CaseBased（先頭だけ大文字など）と、すべて小文字の HiraganaConvertible。受け付けないのは、送り仮名つき（`KaKu` のように見出しが「かk」になるもの）、NumberOnly・NumberPrefixed、Symbol。
  - 送りなしで打ち直せば登録できる（`Kaku C-j C-r` → かく → 書く）。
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
- **D-172（Enter は、内側がどの状態でも「今の表示で登録する」。E1）:** 内側の状態ごとに次のとおり。
  - 候補ウインドウ中: 選んでいる候補で決定し、そのまま登録する。
  - 確定表示中: 表示中の語を単語欄に足して登録する。
  - ローマ字入力中: D-176 に従う。
  - 登録して、いちばん外側の段ならアプリへ確定する（REG-03）。内側の段なら D-171 に従う。
  - 本家の E2（1回目で決定、2回目で登録。`sekka.el:137`）は採らない。
- **D-173（誤登録への対策は先回りして入れない）:** 「途中で Enter を押すと未完成の単語が登録され、v1.3 には消す手段が無い」という弊害は、ユーザーが承知している。C-m を登録中だけ特別扱いする緩和策は入れない。内側の変換にそのまま任せるので、候補ウインドウ中の C-m は D-09 どおり「決定だけ」になる。不便が出てから対策を考える。
- **D-174（取消は段ごとに効く。X1）:** 内側の候補ウインドウ中の Esc・q・C-g は、ウインドウを閉じるだけ（D-09 のまま）。それ以外の状態（確定表示中・ローマ字入力中・単語欄が空）の Esc・C-g は、その段の登録を取り消す。q は、候補ウインドウの外ではただのローマ字として扱う。
- **D-175（内側を削り切ったあとの BS は、単語欄の末尾を1文字消す。B1）:** 内側の BS は D-160/161 のまま（確定表示中や候補ウインドウ中なら、元のローマ字に戻して1文字削る）。内側が空になったら、単語欄の末尾を1文字消す。単語欄は「アプリの代わり」として扱う（登録の外で、確定後の BS がアプリの文字を1文字消すのと同じ）。単語欄も空なら、BS は消費して何もしない（読みは削らない、登録を取り消さない、アプリへ送らない）。単語欄は、語ごとに元のローマ字を覚えない、ただの文字列でよい。
- **D-176（未変換のローマ字が残ったままの Enter は、ローマ字のまま単語に入れて登録する。M1）:** D-03 の「ローマ字のまま確定」と同じ扱い。ASCII の語を登録する経路になる（例: 読み りなっくす で `L i n u x Enter` → Linux）。C-j を押し忘れたときの誤登録は、D-173 と同じく承知の上で扱う。研究の PITFALLS.md（Pitfall 2 の「未確定ローマ字混じりのまま永続化」）は、この決定で上書きする。
- **D-177（登録の外ならアプリへ送るキーは、登録中は消費して何もしない。F1）:**
  - 対象: Tab・矢印・Home・End・Delete・F キー、上の表に無い Ctrl＋英字など。単語欄も内側の状態も変えない（内側の確定も起こさない）。アプリへは送らない。
  - 記号・スペースなど、印字できるがローマ字にならないキーは、D-158 と同じく今の確定に連結して単語欄に入れる。**内側が空のときも単語欄の末尾に足す**（登録の外なら未消費でアプリへ届く場面。例: `C++` の2つ目の `+`）。
  - Alt＋キーも、登録中は何もしない。→ **Phase 11 への申し送り:** ALT-01（Alt 素通し）は「登録中は素通ししない」ことを前提に設計する。
- **D-178 [informational]（登録中のキーの一覧）:** ローマ字と C-j は、内側でいつもどおり（入力・変換・選び直し）。候補ウインドウ中の Space・C-n・C-p・C-a・C-u・C-i・C-k・C-l・C-e・C-m は D-09 のまま。Enter は D-172/D-176。Esc・C-g・q は D-174。BS は D-175。C-r は D-171。その他は D-177。
- **D-179（取消の戻り先は、C-r を押す直前の状態そのもの）:** 確定表示中から入ったなら、同じ候補の確定表示に戻る。候補ウインドウ中から入ったなら、同じ候補を選んだウインドウに戻る。内側の段なら、一つ外側の段の、C-r を押す直前の状態に戻る（REG-04）。何も登録せず、何も確定しない。取り消した段で消費した `last_commit` は、学習にも記録しない。
- **D-180（フォーカス喪失では全段を捨てる）:** D-14 と同じく、何も確定せず、何も登録せず、全段を捨てる（REG-10）。
- **D-181（IM 切替・明示リセットでは、入力位置に見えている読みを確定する。G3）:** D-15 の原則「アプリの画面に見えているものを確定する」をそのまま当てはめる。いちばん外側の段の読み（ひらがな、例: `せっか`）を確定し、登録は全段を捨てる。組み立て途中の単語は出さない（REG-10）。C-r 前の候補（例: 赤化）も確定しない。明示リセットは、例えば gedit でマウスをクリックして同じ欄の中でカーソルを動かしたときに届く。
- **D-182（登録は「その読みの先頭へ移す」操作。K1）:**
  - 新規の登録でも、同じ（読み, 単語）の再登録でも、その語の頻度を「その読みのユーザー辞書エントリ内の最大の頻度＋1」にする。重複は作らない（REG-06）。
  - `record_selection`（＋1）とは別の、ユーザー辞書の独立した操作として切り出す。書き込みは CAS の中で行い、成功した後に D-73 のローマ字索引と D-95 の SymSpell 索引へ必ず反映する（`record_selection` と同じ規律）。失敗しても確定は止めない（D-35）。
  - 理由: 今の学習は頻度順（D-36/D-40）なので、＋1だけでは、その読みで以前に別の語を学習していると先頭にならない（REG-07 を満たさない）。ユーザーは将来、学習を MRU（本家どおり、確定した語を先頭へ移す）にする予定で、そのとき通常の学習をこの操作に置き換えれば済むように作る（todo `2026-09-28-switch-learning-to-mru.md`）。
  - — **Reversibility:** costly — 書き込まれた頻度はユーザー辞書（sled）に残る。操作の意味を変えると、既存データの解釈にも関わる。
- **D-183（REG-07 の「第1候補」の範囲）:** 大文字を含む入力（`Sekka C-j`）で第1候補になれば満たす。すべて小文字の入力（`sekka C-j`）は D-07 の群の順（ひらがな → カタカナ → 英字 → 辞書の語）が優先するので、辞書の語の群の先頭になれば満たす。D-07 は変えない（ユーザー確認済み）。

### Claude's Discretion（逐語コピー）

- **登録直後の永続化:** 登録が成功したら、そのユーザー辞書を明示的にディスクへ書く（`Dictionary::save` / `UserDict::save` = `db.flush()`、D-102）ことを推奨する。前提の出どころ: 今は sled crate の既定値（500ms ごとの書き出し）と、fcitx5 の AutoSavePeriod の既定値（30分）に任せている。どちらも我々が選んだ値ではない。REG-09 を強制終了に対しても確実にするため。失敗は確定を止めない（D-35）。
- **単語欄が空のままの Enter（REG-05）:** 登録しない。登録モードに留まって何もしないか、取消と同じ扱いにするかは Claude の裁量（推奨は「留まって何もしない」）。いずれにしても、アプリへは何も確定しない。
- **C ABI の形:** 読み・段の連なり・組み立て中の単語・登録中かどうかを、どの関数で取り出すか。
- **client preedit 非対応アプリでの、ポップアップの並べ方。**
- **`flush_last_commit` の防御ガード（登録中は学習を記録しない）と、`is_registering` の置き場所**（ARCHITECTURE.md の案に沿う）。
- **`capi.rs` の `dispatch_input` / `handle_selecting_key` を `&mut SekkaContext, &mut bool` に一般化して、内側の段に使い回すかどうか**（ARCHITECTURE.md の案。挙動は変えない）。

### Deferred Ideas（OUT OF SCOPE、逐語コピー）

- **送り仮名つき語の登録**（送りありの見出し「かk」に語幹だけを登録する形。D-169 で見送った）
- **学習の MRU 化** — todo `.planning/todos/pending/2026-09-28-switch-learning-to-mru.md` に記録済み。D-182 の操作を通常の学習に流用する想定。
- **誤登録への緩和策**（登録中の C-m を決定専用にする、など） — D-173。使ってみて不便が出たら検討する。
- **登録語の削除**（REG-F1） — 既に Future Requirements にある。D-173・D-176 で誤登録を許容しているので、優先度が上がる可能性がある。
- 採らなかった案（記録として）: SKK 式の「候補を送り切ると自動で登録モードに入る」（案4）。2枚目のポップアップ窓（fcitx5 の API では不可）。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| REG-01 | Ctrl-R で登録モードに入り、preedit に読みと組み立て中の単語が見える | D-167(入口), D-170(表示分割)。`capi.rs` の分岐位置とC ABI追加を「Architecture Patterns」節、E2Eの観測点を「Validation Architecture」節に整理 |
| REG-02 | 登録モード中もローマ字入力・Ctrl-J・選び直しがそのまま使え、確定文字列はアプリへ出ず単語欄末尾に足される | `RegistrationSession.inner: SekkaContext` の再利用設計（Pattern 1）。`inner` の `committed_output` が外へ漏れないことをコードで裏付け |
| REG-03 | Enter で（読み, 単語）がユーザー辞書に登録され、単語がアプリへ確定する | D-172, D-182。`finish_registration` の再帰的な形（Pattern 5）と D-182 の新規辞書操作（Pattern 4） |
| REG-04 | 取消キーで登録をやめると、何も登録・確定されず Ctrl-R 前の変換状態に戻る | D-179。`cancel_registration` の設計（Pattern 5） |
| REG-05 | 単語が空のまま Enter しても登録しない | Claude's Discretion。ガード条件を Pitfall 節と Code Examples に明示 |
| REG-06 | 同じ（読み, 単語）を再登録しても辞書に重複ができない | D-182。CAS 内で既存エントリを探して上書きする設計（Pattern 4、`record_selection` の重複排除ロジックを踏襲） |
| REG-07 | 登録した語が、同じ読みの次の変換で第1候補になる | D-182（頻度を最大+1にする） + D-183（群順序、`candidate.rs:group_rank` で検証済み）。Validation Architecture の REG-07 行 |
| REG-08 | 登録した語が、ローマ字の揺れ（あいまい一致）でも候補に出る | D-73/D-95 の既存索引フックを D-182 の新規操作からも呼ぶ（`record_selection` と同じ規律、Pitfall 4） |
| REG-09 | 登録した語が fcitx5 の再起動後も残る | Claude's Discretion（明示 save 推奨）。`sekka-dict-tool dump` による直接検証パターンが既存（`e2e/test_learning_persistence.py`） |
| REG-10 | 登録中にフォーカスが外れる／リセットされても、組み立て途中の文字列がアプリへ漏れず状態が壊れない | D-180（FocusOut）/D-181（Reset）。`SekkaState::reset(bool)` の登録対応（Pattern 5）。DBus `FocusOut`/`Reset` メソッドの直接呼び出しが可能（Validation Architecture） |
</phase_requirements>

## Summary

このフェーズは、既存の milestone 研究（`SUMMARY.md`/`ARCHITECTURE.md`/`PITFALLS.md`/`STACK.md`）が示した「登録モードは `SekkaContext` を自分自身にネストして持つ案C」を土台に、10-CONTEXT.md の D-167〜D-183 で確定した挙動を実コードへどう落とすかを具体化する。最大の変化点は、milestone研究が目指した「C++ 無改修」が D-170 で明確に覆り、**client preedit（アプリの入力位置）と panel preedit/auxUp（ポップアップ）を同時に、別々の内容で表示する**という、既存の `sekka.cpp::updatePreedit()` には無かった描画パターンが必要になったことである。このセッションで `fcitx::InputPanel` のヘッダ（`inputpanel.h`）と classicui の描画コード（`inputwindow.cpp`）、DBus フロントエンド（`dbusfrontend.cpp`）を直接確認した結果、`preedit()`/`auxUp()`/`auxDown()`/`clientPreedit()` は独立した4つのフィールドであり、`clientPreedit` を設定しても `preedit`/`auxUp` を同時に設定できることが確認できた（後述 Pattern 3）。既存コードの `if (capabilityFlags.test(Preedit)) setClientPreedit(...) else setPreedit(...)` という**排他的**な分岐（`sekka.cpp:211-214`）を、登録中は**両方同時に設定する**形へ変える必要がある。

もう一つの重要な発見は、D-171 の「再帰登録に段数制限なし」を素直に実装しようとすると、ARCHITECTURE.md が示した `finish_registration`/`cancel_registration` の2段構成のコード例（`self.registration` を直接 `take()` してアプリへ確定する形）は**そのままでは深さ2以上の再帰に対応できない**ことである。`RegistrationSession.inner: SekkaContext` 自身が「もう一段の `registration` フィールドを持てる」という構造的な入れ子はそのまま活きるが、Enter・Esc・C-r の処理関数は「自分が最も内側かどうか」を毎回判定し、内側でなければ「産んだ単語 (`Option<String>`) を返して親の `draft` に足す」経路と、最も内側であれば「親を持たないので確定・アプリへ出す」経路とを分ける必要がある（Pattern 5 で詳述）。この一点は、milestone研究のコード例をそのまま写すと過小実装になる箇所として、計画時に明示的に設計してもらう必要がある。

ユーザー辞書側は D-182 が「`record_selection` とは別の CAS 操作」を要求しており、これは `user_dict.rs` に新しい `Dictionary` トレイトメソッド（例: `record_registration`）を1本追加する形で、既存の `record_selection`（`user_dict.rs:160-232`、CAS→索引フックの規律）をそのまま踏襲すれば実装できる。索引フック（D-73/D-95 ローマ字索引・SymSpell索引）を経由しない近道を作らないことが Pitfall 1/4 の核心であり、CONTEXT.md の D-182 もこれを踏まえて「`record_selection` と同じ規律」と明記している。

**Primary recommendation:** ARCHITECTURE.md の案C（`RegistrationSession { reading, inner: SekkaContext, draft }` の再帰的ネスト）を土台にしつつ、(1) Enter/Esc/C-r のハンドラは「最も内側かどうか」で分岐する再帰関数として設計し直す、(2) `sekka.cpp::updatePreedit()` は登録中だけ client preedit と panel（auxUp+preedit）を**同時に**設定する新しい分岐を持つ、(3) ユーザー辞書には `record_selection` を手本にした新規 CAS 操作を1本足す、(4) D-179/D-180/D-181 の後始末は既存の `SekkaState::reset(bool commitPending)` / `SekkaContext::reset()` / `finalize_staged()` を登録対応に拡張することで実現する。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 登録モードの状態機械（読み保持・単語組み立て・再帰） | libsekka（Rust, `context.rs`） | — | 既存の変換状態機械そのものを再利用する設計（案C）。C++側は状態を一切持たない |
| ユーザー辞書への書き込み（D-182の新規CAS操作） | libsekka（Rust, `dictionary/user_dict.rs`） | — | sled・CAS・索引更新は既存のデータ層の責務のまま。C++側はopaqueポインタしか持たない |
| C-r/Enter/Esc/BSのキー判定（登録中） | libsekka（Rust, `capi.rs`） | — | D-09/D-110 が既に確立した「Sekka内部のアドホックなショートカット判定はRust側」の方針を継続。C++側のトリガーキー判定ロジックは無改修 |
| client preedit（アプリの入力位置、読みのみ） | フロントエンド層（fcitx5-sekka, `sekka.cpp`） | libsekka（値の提供元） | `InputContext::forwardKey`/`updatePreedit`同様、実際にAPIを呼ぶのはC++側。値の計算はRust側 |
| panel preedit/auxUp（ポップアップ、組み立て中の単語） | フロントエンド層（fcitx5-sekka, `sekka.cpp`） | libsekka（値の提供元） | 同上。`InputPanel::setAuxUp`/`setPreedit`はC++にしかAPIが無い |
| 候補ウインドウ（登録中の内側の段） | フロントエンド層（`sekkacandidatelist.{h,cpp}`） | libsekka | 既存の `get_candidate_*` 呼び出しが、委譲さえ正しければ無改修で動く（後述 Pattern 1） |
| フォーカス喪失・IM切替・明示リセットの後始末 | フロントエンド層（`sekka.cpp::SekkaState::reset`） | libsekka（`SekkaContext::reset`/`finalize_staged`の登録対応） | イベント種別の判定（`commitPendingOnDeactivate`）はC++、実際に何を確定するかはRust側 |
| 永続化（D-102のsave、Claude's Discretion） | フロントエンド層（`SekkaEngine::save`経路） | libsekka（`UserDict::save`＝`db.flush()`） | 既存の`sekka_dictionary_save`/`sekka_context_save_dictionaries`をそのまま使う |

## Standard Stack

新しいコア技術・新規ライブラリは不要（milestone研究 `STACK.md` の結論を継承、このセッションでバージョンを再確認済み）。

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust 2021 (libsekka) | `version = "0.3.0"`, `edition = "2021"` [VERIFIED: libsekka/Cargo.toml:3-4] | 登録モードの状態遷移・辞書書き込み | 既存の変換ロジック（`SekkaContext`）を再帰的に再利用できる |
| fcitx5 core (`fcitx-utils`/`fcitx`) | `>= 5.1.13`（既存下限） [VERIFIED: fcitx5-sekka/CMakeLists.txt:17] | `InputPanel`（`preedit`/`auxUp`/`auxDown`/`clientPreedit`が独立フィールド）、`Key`/`KeyStates` | D-170のpreedit/panel分割表示に必要なAPIが既存下限バージョンに揃っている（後述 Pattern 3） |
| sled | `0.34.7`（固定） [VERIFIED: libsekka/Cargo.lock:735-736] | ユーザー辞書への書き込み | `UserDict::record_selection`と同じCASパターンをD-182の新規操作にも流用する |

### Supporting
| Library / API | Purpose | When to Use |
|---------|---------|-------------|
| `fcitx::Text` / `TextFormatFlag` | 登録中のpreedit（下線のみ、括弧なし、D-170）の見た目調整 | client preeditのTextに`TextFormatFlag::Underline`相当を使う場合（本家のカーソル下線表示に近づけたい場合。必須ではない） |
| `cbindgen` / `cargo-c`（既存ツールチェーン） | C ABI追加時のヘッダ生成 | `sekka.h`は手書き管理（cbindgen生成物とは別管理、[CITED: fcitx5-sekka/src/sekka.h:30-35（このセッションで読了）]）なので、新しい`#[no_mangle]`関数を足したら`sekka.h`側にも手で宣言を足す必要がある |

### Alternatives Considered

このフェーズでは新規ライブラリの検討は不要（既存milestone研究の`STACK.md`がすでに「新しいKVS/クレートは不要」「libxkbcommonの直接リンクは不要」と結論済み。10-CONTEXT.mdもこれを覆していない）。

**Installation:**
```bash
# 新規パッケージは無い。既存のビルドコマンドのまま。
export SEKKA_PREFIX="$(git rev-parse --show-toplevel)/.sekka-prefix"
export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
(cd libsekka && cargo build && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib)
cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"
cmake --build fcitx5-sekka/build && cmake --install fcitx5-sekka/build
```
（`.planning/config.json` の `workflow.build_command` と同一 [VERIFIED: .planning/config.json:4]）

## Package Legitimacy Audit

**このフェーズは外部パッケージを一切インストールしない。** libsekka/fcitx5-sekka双方とも既存の依存関係（Cargo.lock固定のsled 0.34.7ほか、fcitx5 >= 5.1.13）のみで実装できる（Standard Stack節参照）。Package Legitimacy Gate の対象外につき、監査テーブルは省略する。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
┌──────────────────────────── fcitx5-sekka (C++20) ────────────────────────────┐
│ SekkaState::keyEvent()                                                        │
│   Ctrl-J (トリガー) → sekka_context_trigger()                                 │
│   その他            → sekka_context_process_key_event(keysym, modifiers)      │
│                                                                                │
│ SekkaState::updatePreedit()  ── 登録中は2系統を同時に描画（D-170, Pattern 3）──┐│
│   client preedit（アプリ入力位置）  = sekka_context_get_client_preedit_text()  ││
│     未登録時: 通常のpreedit（従来どおり get_preedit）                         ││
│     登録中:   いちばん外側の読みのみ・下線のみ                                ││
│   panel auxUp（ポップアップ上段の左）= sekka_context_get_registration_chain()  ││
│     "とうき はかい とうこつ 登録 "（外側から内側へ、末尾は"登録 "ラベル）      ││
│   panel preedit（ポップアップ上段の右）= sekka_context_get_preedit()（既存関数を│
│     登録中だけ「最も内側のinnerの未確定romaji/確定語」に切り替える）           ││
│   panel candidates（ポップアップ下段） = 既存 get_candidate_* をそのまま       ││
│                                        （委譲チェーンの末端が答える、無改修）  │└┘
└───────────────────────────────┬──────────────────────────────────────────────┘
                                 │ C ABI（sekka.h、手書き管理・cbindgenとは別）
┌────────────────────────────── libsekka (Rust) ────────────────────────────────┐
│ capi.rs: sekka_context_process_key_event()                                    │
│   ctx.ctx.is_registering()==true → handle_registration_key()（新設・最内へ再帰）│
│   state()==Selecting             → handle_selecting_key()（既存、D-09）        │
│   それ以外                       → dispatch_input()（既存、D-03/D-12/D-158）   │
│                                                                                │
│ context.rs: SekkaContext { ..., registration: Option<Box<RegistrationSession>> }│
│   RegistrationSession { reading: String, inner: SekkaContext, draft: String }  │
│     inner はそれ自身が SekkaContext なので、inner.registration も Some になり │
│     得る＝構造そのものが再帰する（D-171の段数無制限はこれで自然に表現される） │
│   begin_registration(): last_commit を消費して最内へ1段追加                   │
│   finish_registration()/cancel_registration(): 最内かどうかで分岐（Pattern 5）│
│   dictionaries: Vec<Arc<dyn Dictionary>> は clone のみで inner と共有         │
│                                                                                │
│ dictionary/user_dict.rs: UserDict                                             │
│   record_selection(reading, word)     ← 既存、通常の学習用（+1）              │
│   record_registration(reading, word)  ← 新規、D-182用（そのreadingの最大値+1）│
│     どちらも: CAS書き込み → 成功後にroman_index/symspell_indexへinsert        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Recommended Project Structure

新規ファイルは不要。既存ファイルへの追記のみ（ARCHITECTURE.mdの結論を継承）。

```
libsekka/src/
├── context.rs         # RegistrationSession新設、LastCommit.reading追加、
│                       # SekkaContext::registration フィールド、begin/finish/cancel_registration
├── capi.rs             # dispatch_input/handle_selecting_keyの一般化、handle_registration_key新設、
│                       # C ABI getter を複数追加（登録中の読み連鎖・ラベル・is_registering等）
└── dictionary/
    ├── mod.rs          # Dictionary トレイトに record_registration の既定実装（Err）を追加
    └── user_dict.rs    # UserDict::record_registration 新設（record_selectionと並置）

fcitx5-sekka/src/
├── sekka.h              # 新規C ABI関数の手書き宣言を追加（手書き管理、cbindgen生成物とは別管理）
├── sekka.cpp            # updatePreedit()に登録中の分岐を追加。reset(bool)は登録対応に拡張
└── sekkacandidatelist.{h,cpp}  # 無改修の見込み（get_candidate_*が委譲チェーンの末端に届く限り）
```

### Pattern 1: `RegistrationSession` の再帰的ネスト（ARCHITECTURE.md 案C）

**What:** `SekkaContext` が `registration: Option<Box<RegistrationSession>>` を持ち、`RegistrationSession.inner` がそれ自身 `SekkaContext` の値であるため、`inner.registration` にも `Some` が入り得る。これにより「登録モード中にもう一度登録する」（D-171）が特別なコードを書かずに構造として表現できる。

**When to use:** 登録モードの状態を新規に設計するとき全般。`ConversionState` に4つ目のenum値を足す案（ARCHITECTURE.mdの案A）はPITFALLS.mdのTechnical Debt Patternsでも明示的に非推奨とされている（`Selecting`状態向けの既存分岐と混線するレビューコストの再発）。

**Example:**
```rust
// Source: .planning/research/ARCHITECTURE.md（10-CONTEXT.md D-170/D-171 が正式採用）
struct RegistrationSession {
    reading: String,          // D-168: 打ったローマ字をかなにしたもの（辞書キーではない）
    inner: SekkaContext,      // 登録モードの入力欄そのもの。再帰的に registration を持ちうる
    draft: String,            // inner が確定を出すたびに追記される「組み立て中の単語」
}

pub struct SekkaContext {
    // ...既存フィールドは無変更（romaji_buffer, preedit, state, candidates, candidate_index,
    //     dictionaries, committed_output, last_commit）[VERIFIED: libsekka/src/context.rs:272-289]...
    registration: Option<Box<RegistrationSession>>,
}
```

`get_preedit`/`get_candidates`/`get_candidate_index`/`next_candidate`/`prev_candidate` は `self.registration` が `Some` のとき**最も内側の `inner` まで委譲**する（既存のPattern参照実装は1段のみだが、実際は多段の入れ子を辿る必要がある）。これにより `sekkacandidatelist.{h,cpp}` は無改修のまま（`sekka_context_get_candidate_count` 等をそのまま呼ぶだけで、登録の何段目にいても正しい候補が出る）。

### Pattern 2: Ctrl-R の判定位置（D-12フラッシュより前、かつ委譲チェーンの入口）

**What:** `dispatch_input`（`libsekka/src/capi.rs:227-281` [VERIFIED]）は、非トリガーキーごとに「単一のD-12フラッシュ点」を持つ:

```rust
// [VERIFIED: libsekka/src/capi.rs:231-245]
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // D-160: BackSpace is judged before the single D-12 flush point below
    if !ctrl && !other && keysym == 0xFF08 {
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    // The single flush point of D-12, for every key other than BackSpace
    let flushed = ctx.ctx.flush_last_commit();
    // ...
```

D-167は「Ctrl-Rの分岐はこの`flush_last_commit()`より前に置く」ことを要求する（先にフラッシュすると`last_commit`が消え、読みを拾えなくなる。BackSpaceの判定と全く同じ理由）。したがって新しいCtrl-R分岐は、**BackSpaceの早期return（237-239行目）とD-12フラッシュ（245行目）の間**に挿入する:

```rust
// スケッチ（未実装）。ctrl_letter ヘルパーは既存（capi.rs:26-33 [VERIFIED]）。
if ctrl && !other && ctrl_letter(keysym, b'r') {
    return if ctx.ctx.begin_registration() { 1 } else { 0 };
    // begin_registration は last_commit が None なら false を返す想定
    // （D-169: 送り仮名つき・数字・記号入力では last_commit.reading の中身で判定して no-op）
}
```

同様に、候補ウインドウ中（`Selecting`状態）でもD-167は「両方で受ける」ことを要求するため、`handle_selecting_key`（`libsekka/src/capi.rs:116-191` [VERIFIED]）のctrlブロック（137-175行目、既存の`a`/`u`/`i`/`k`/`l`/`e`/`m`/`j`/`n`/`p`/`g`の分岐、`r`は未使用で衝突なし）にも同じCtrl-R処理を追加する必要がある。この場合は`ctx.ctx.confirm()`を呼ばずに（`last_commit`が候補選択情報ごと使われる）直接`begin_registration`系の処理を呼ぶ設計になる。

さらに重要な点: `sekka_context_process_key_event`（`capi.rs:416-464` [VERIFIED]）の既存ルーティングは

```rust
// [VERIFIED: libsekka/src/capi.rs:442-461]
use crate::context::ConversionState;
if ctx.ctx.state() == ConversionState::Selecting {
    if handle_selecting_key(ctx, keysym, modifiers) { return 1; }
    ctx.ctx.confirm();
    let result = dispatch_input(ctx, keysym, modifiers);
    // ...
}
dispatch_input(ctx, keysym, modifiers)
```

であり、**登録中かどうかの判定はこの`if state == Selecting`より前**に置く必要がある。外側の`SekkaContext`の`state`は登録開始時点の値のまま凍結され得るため、`is_registering()`を最初にチェックしないと、外側が偶然`Selecting`のまま登録に入った場合に誤って`handle_selecting_key`（外側向け）へ流れてしまう。

### Pattern 3: client preedit と panel（auxUp+preedit）を同時設定する（D-170、C++無改修の撤回）

**What:** `fcitx::InputPanel` は `preedit`/`auxUp`/`auxDown`/`clientPreedit` の4つを**独立したフィールド**として持つ:

```cpp
// Source: /nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Core/fcitx/inputpanel.h:54-65
// [VERIFIED: このセッションでファイルを直接読了]
const Text &preedit() const;
void setPreedit(const Text &text);

const Text &auxUp() const;
void setAuxUp(const Text &text);

const Text &auxDown() const;
void setAuxDown(const Text &text);

/// The preedit text embedded in client window.
const Text &clientPreedit() const;
void setClientPreedit(const Text &clientPreedit);
```

classicui（ローカルのポップアップUI）は `clientPreedit` を一切見ず、`preedit()`/`auxUp()`/`auxDown()`/`candidateList()` だけを描画する:

```cpp
// Source: /tmp/fcitx5-repo/src/ui/classic/inputwindow.cpp:364-385
// [VERIFIED: このセッションでファイルを直接読了。10-CONTEXT.md D-170 の引用箇所と一致]
Text preedit;
Text auxUp;
Text auxDown;
std::shared_ptr<CandidateList> candidateList;
if (!inputPanel.empty()) {
    preedit = instance->outputFilter(inputContext, inputPanel.preedit());
    auxUp = instance->outputFilter(inputContext, inputPanel.auxUp());
    auxDown = instance->outputFilter(inputContext, inputPanel.auxDown());
    candidateList = inputPanel.candidateList();
}
// ...
setTextToLayout(inputContext, upperLayout_.get(), nullptr, nullptr, {auxUp, preedit});
```

`InputPanel::empty()`も4フィールドすべてのORで判定される（`clientPreedit`だけ設定してもpanelが空になるわけではない）:

```cpp
// Source: /tmp/fcitx5-repo/src/lib/fcitx/inputpanel.cpp:134-139 [VERIFIED]
bool InputPanel::empty() const {
    return d->preedit_.empty() && d->clientPreedit_.empty() &&
           (!d->candidate_ || d->candidate_->size() == 0) &&
           d->auxUp_.empty() && d->auxDown_.empty();
}
```

DBusフロントエンド（隔離E2Eが見る経路）も `auxUp`/`auxDown` を `UpdateClientSideUI` シグナルの独立したフィールドとして送る:

```cpp
// Source: /tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp:230-273（抜粋）
// [VERIFIED: このセッションでファイルを直接読了。e2e/dbus_helpers.py:322-334 の型注釈と一致]
Text auxUp;
Text auxDown;
// ...
auxUp = instance->outputFilter(this, inputPanel().auxUp());
auxDown = instance->outputFilter(this, inputPanel().auxDown());
auxUpStrings = buildFormattedTextVector(auxUp);
// updateClientSideUITo(..., preeditStrings, ..., auxUpStrings, auxDownStrings, candidates, ...)
```

**したがって:** 既存の `sekka.cpp::updatePreedit()` の分岐

```cpp
// [VERIFIED: fcitx5-sekka/src/sekka.cpp:211-214]
if (ic_.capabilityFlags().test(CapabilityFlag::Preedit)) {
    ic_.inputPanel().setClientPreedit(preeditText);
} else {
    ic_.inputPanel().setPreedit(preeditText);
}
```

は現状**排他的**（clientPreeditを設定する経路ではpreedit/auxUpは一切設定しない）。D-170は登録中に限り、この排他性を崩して**両方同時に設定する**ことを要求する:

- client preedit対応アプリ（`CapabilityFlag::Preedit`あり）: `setClientPreedit(いちばん外側の読みのみ・下線)` **かつ** `setAuxUp(外側から2番目以降の読み連鎖＋"登録 "ラベル)` **かつ** `setPreedit(最も内側の組み立て中の単語/未確定ローマ字)`
- client preedit非対応アプリ: 読みと単語をまとめて `setPreedit`（並べ方はClaudeの裁量、CONTEXT.md記載どおり）

これは既存コードに対する**新しい描画パターン**であり、milestone研究のARCHITECTURE.mdが前提にしていた「C++無改修」を覆す最大の変更点である（10-CONTEXT.md D-170で明示的に確認済み）。`sekka.h`のC ABIに、少なくとも次の情報を独立して取り出す関数が要る（Claude's Discretion、名前・粒度は計画時に決める）:
- 登録中かどうか（`is_registering`）
- client preeditに出す文字列（いちばん外側の読みのみ）
- panel auxUpに出す文字列（外側から2番目以降の読み連鎖＋ラベル）
- panel preeditに出す文字列（最も内側の未確定/組み立て中の内容。既存`sekka_context_get_preedit`を登録中だけ切り替える案と、新規関数を足す案の両方が成立する）

### Pattern 4: D-182「読みの先頭へ移す」操作（`record_selection`と並置する新規CAS）

**What:** `UserDict::record_selection`（`libsekka/src/dictionary/user_dict.rs:160-232` [VERIFIED]）は次の規律を持つ:

```rust
// [VERIFIED: libsekka/src/dictionary/user_dict.rs:160-232、抜粋]
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let mut serialize_error: Option<DictError> = None;
    self.db
        .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
            serialize_error = None;
            let mut entries: Vec<DictEntry> = /* デシリアライズ、失敗時は old をそのまま返す */;
            let mut found = false;
            for entry in entries.iter_mut() {
                if entry.word == word {
                    entry.frequency += 1;
                    found = true;
                    break;
                }
            }
            if !found {
                entries.push(DictEntry::new(word).with_frequency(1));
            }
            /* シリアライズして Some(json) を返す。失敗時は old をそのまま返す */
        })
        .map_err(DictError::BackendError)?;
    if let Some(e) = serialize_error { return Err(e); }
    // D-73/D-95 のフック（成功後、CASの外で1回だけ）
    if let Ok(mut idx) = self.roman_index.write() { idx.insert(reading); }
    if let Ok(mut idx) = self.symspell_index.write() { idx.insert(reading); }
    Ok(())
}
```

D-182は「別のCAS操作」を要求しており、`record_selection`の`entry.frequency += 1`の代わりに「そのreading配下エントリの最大頻度+1」を使う。設計スケッチ（未実装、`record_selection`の規律をそのまま写す）:

```rust
// 提案スケッチ（未実装）。record_selectionのCAS→索引フックの構造をそのまま踏襲する。
fn record_registration(&self, reading: &str, word: &str) -> Result<(), DictError> {
    // ... fetch_and_update のクロージャ内:
    //   1. entries をデシリアライズ（失敗時は old のまま返す、record_selectionと同じ）
    //   2. max_freq = entries.iter().map(|e| e.frequency).max().unwrap_or(0)
    //   3. word に一致する既存エントリがあれば frequency = max_freq + 1 に上書き（REG-06: 重複を作らない）
    //      無ければ DictEntry::new(word).with_frequency(max_freq + 1) を push
    //   4. シリアライズして Some(json) を返す（失敗時は old のまま）
    // ... CAS成功後、record_selectionと同じ2つのインデックスフックを呼ぶ（D-73/D-95、REG-08）
}
```

`Dictionary`トレイト（`libsekka/src/dictionary/mod.rs:142-207` [VERIFIED]）には`record_selection`と同じ形で既定実装 `Err(DictError::ReadOnlyViolation)` を持つ新規メソッドを追加する（読み取り専用辞書＝マスター辞書は登録先になりえない、というPITFALLS.mdのSecurity Mistakesの原則をトレイトレベルで担保する）。

**呼び出し元:** `finish_registration`（最も外側のEnterが最終的に呼ぶ経路、Pattern 5）が、`self.dictionaries`の中から`mode() == ReadWrite`の最初の辞書を`find`して呼ぶ。この`find`パターンは既存の`flush_last_commit`（`context.rs:498-517` [VERIFIED]）と全く同じ書き方で書ける。

### Pattern 5: D-179/D-180/D-181 の後始末（`reset`系の登録対応、再帰の正しい終端）

**What:** 既存の後始末経路は2つある:

1. `SekkaContext::reset()`（`libsekka/src/context.rs:519-529` [VERIFIED]）: フォーカス喪失（D-14/D-180）で呼ばれる。何もコミットせず全状態を破棄する。**登録対応の変更点:** `self.registration = None;` を追加するだけで、入れ子になった`RegistrationSession`ごと`Box`のドロップで再帰的に解放される（Rustの`Drop`が自動で内側まで辿るため、多段でも1行で足りる）。

2. `SekkaContext::finalize_staged()`（`libsekka/src/context.rs:690-693` [VERIFIED]、`confirm()`→`flush_last_commit()`）: IM切替・明示リセット（D-15/D-181）で呼ばれる。**登録対応が非自明な点:** D-181は「いちばん外側の段の読み（ひらがな）を確定し、登録は全段を捨てる。組み立て途中の単語は出さない」ことを要求する。これは`self.registration`が`Some`のとき、通常の`confirm()`/`flush_last_commit()`（現在の`self.candidates`/`self.last_commit`を対象にする）を呼ぶのではなく、**`RegistrationSession.reading`（Ctrl-R時点で確定したいちばん外側の読み）をそのまま`committed_output`へ出し、`self.registration`を破棄する**という、既存の`confirm`/`flush_last_commit`とは別の分岐が必要になる。ARCHITECTURE.mdのコード例（`finish_registration`が`session.draft`を確定する形）とは**逆の**経路であることに注意 — D-181は「組み立て中の単語」ではなく「読みそのもの」を確定する。

   ```rust
   // スケッチ（未実装）。finalize_staged の登録対応版。
   pub fn finalize_staged(&mut self) {
       if let Some(session) = self.registration.take() {
           // D-181: 読み（いちばん外側）をそのまま確定する。組み立て中の単語は出さない。
           self.committed_output = Some(session.reading);
           self.preedit.clear();
           return; // 通常の confirm()/flush_last_commit() は呼ばない
       }
       self.confirm();
       self.flush_last_commit();
   }
   ```

   `SekkaState::reset(bool commitPending)`（`fcitx5-sekka/src/sekka.cpp:167-192` [VERIFIED]）の呼び出し構造自体（`commitPending`のとき`sekka_context_confirm_candidate`→`checkAndCommit`、常に`sekka_context_reset`）はC++側の変更なしで動く。

3. **再帰の終端（多段の場合）:** D-171は「内側の段のEnterは、その段を登録し、単語を一つ外側の段の単語欄の末尾に足す」ことを要求する。ARCHITECTURE.mdの`finish_registration`のコード例は`self.registration`（1段のみ）を前提にしており、`session.draft`を直接`self.committed_output`へ出している。多段に一般化するには、**「自分が最も内側かどうか」で分岐する再帰**が必要になる:

   ```rust
   // スケッチ（未実装）。深さに関わらず正しく動く再帰形の方針。
   // 「登録を完了し、産んだ語を返す」形にし、最も外側だけがアプリへ確定する。
   fn finish_registration_recursive(&mut self) -> Option<String> {
       let mut session = self.registration.take()?;
       if session.inner.registration.is_some() {
           // まだ内側がある: 内側だけを完了させ、その結果をこの段のdraftへ足して
           // 「この段自身はまだ完了していない」ので registration を戻す。
           if let Some(word) = session.inner.finish_registration_recursive() {
               session.draft.push_str(&word);
           }
           self.registration = Some(session);
           return None; // この段はまだ確定していない
       }
       // 最も内側: inner 自身の未確定ステージを確定して draft へ合流させ、
       // record_registration を呼んでから、産んだ語を返す（この段は完了）。
       session.inner.finalize_staged();
       if let Some(tail) = session.inner.poll_output() { session.draft.push_str(&tail); }
       if session.draft.is_empty() { self.registration = Some(session); return None; } // REG-05
       let word = session.draft.clone();
       if let Some(dict) = self.dictionaries.iter().find(|d| d.mode() == DictionaryMode::ReadWrite) {
           let _ = dict.record_registration(&session.reading, &word); // D-35: 失敗は確定を止めない
       }
       Some(word)
   }
   ```

   最も外側の呼び出し（`self.registration.is_none()`になった時点）だけが`committed_output`へ出す。この「最内かどうかで分岐する再帰」という形は、**ARCHITECTURE.mdの2段構成のコード例には明示的に書かれていない**（milestone研究は「段数の上限は設けない」と結論だけ述べ、コード例は1段の入れ子までしか示していない）。計画時にはこの再帰構造を明示的に設計してもらう必要がある。

### Anti-Patterns to Avoid

- **登録確定を`record_selection`/`record_registration`以外の新しい辞書書き込み経路にする（Pitfall 1/4）:** 索引フック（D-73/D-95）を素通りし、あいまい検索（REG-08）が同一プロセス内で効かなくなる。
- **`ConversionState`に`Registering`という4つ目のenum値を足す（ARCHITECTURE.mdの案Aとして却下済み）:** 既存の`Selecting`向け分岐と混線し、D-09のキー判定テーブルの見通しを崩す。
- **`finish_registration`をARCHITECTURE.mdのコード例のまま1段だけ実装する:** D-171の「段数制限なし」を満たせない（Pattern 5参照）。
- **`sekka.cpp::updatePreedit()`のclient preedit/panel preeditの排他分岐をそのまま残す:** D-170の「同時表示」要件を満たせない（Pattern 3参照）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 登録モード中のローマ字→かな漢字変換・候補生成 | 登録専用の簡易変換ロジック | 既存の`SekkaContext`（`convert_and_stage`/`build_candidate_list`/`lookup_dictionary`等）をそのまま再帰的に再利用 | D-07/D-144〜D-147で作り込んだ群順序・学習優先度を、登録の内側でも完全に再現するため。作り直すと候補順が本編と食い違う不具合を生む |
| ユーザー辞書へのCAS書き込み・索引同期 | 登録専用の`sled::Tree::insert`直呼び出し | `record_selection`と同じCASパターンを踏襲した`record_registration`（Pattern 4） | `fetch_and_update`のCAS規律（8スレッド×100回で正確に800、`user_dict.rs:602-630`のテストパターン）を再現しないと、並行アクセス下でロストアップデートが起きる |
| ポップアップの2枚目のウインドウ | 自前のUI描画レイヤー | 既存の`InputPanel`の4フィールド（`preedit`/`auxUp`/`auxDown`/`clientPreedit`）の組み合わせ（Pattern 3） | fcitx5には2枚目のポップアップを出すAPIが無く、自前実装はUI層の自作になり10-CONTEXT.mdで明示的に却下されている |
| フォーカス喪失時の状態破棄 | 登録モード専用の`InputContextFocusOut`購読（milestone研究PITFALLS.mdのquickphraseパターン） | 既存の`SekkaState::deactivate`→`reset(commitPendingOnDeactivate(event.type()))`経路（Pattern 5） | Sekkaは既にD-14/D-15でこの経路を持っており、登録対応は`SekkaContext::reset()`/`finalize_staged()`の中身を変えるだけで済む。新しいイベント購読を足す必要はない（PITFALLS.mdのPitfall 3が提案するquickphrase方式は、Sekka自身がすでに同種の仕組みを持っているため不要） |

**Key insight:** このフェーズで「作るべき新しいもの」は非常に少ない — ユーザー辞書の新規CAS操作1本（D-182）と、preedit/panelの表示ロジックの拡張のみ。それ以外はすべて既存コンポーネントの委譲・再帰的再利用で表現できる設計になっている。新しいコードを書きたくなった箇所があれば、まず「これは既存の`SekkaContext`/`record_selection`/`InputPanel`のどれかに委譲できないか」を疑うこと。

## Common Pitfalls

### Pitfall 1: `finish_registration`をARCHITECTURE.mdのコード例のまま1段実装してしまう
**What goes wrong:** D-171（段数制限なし）のE2Eテストで、2段以上の登録（`.planning/phases/10-word-registration/10-CONTEXT.md`の「作り方の例」`S e k k a C-j C-r S e k i C-j C-r I s h i C-j Enter K a C-j Enter`）が壊れる — 内側のEnterがいきなりアプリへ確定してしまう、または外側のdraftに正しく合流しない。
**Why it happens:** milestone研究のARCHITECTURE.mdが示したコード例は`self.registration`を直接`take()`して`committed_output`へ出す形で、2段目のネストを考慮していない（Summary/Pattern 5で詳述）。
**How to avoid:** 「自分が最も内側かどうか」で分岐する再帰関数として設計する（Pattern 5のスケッチ参照）。
**Warning signs:** `finish_registration`/`cancel_registration`の実装に`self.registration.take()`は現れるが`session.inner.registration.is_some()`のチェックが無い。

### Pitfall 2: client preeditとpanel preedit/auxUpの排他分岐をそのまま残す
**What goes wrong:** D-170のREG-01（読みと単語が両方見える）が満たせない — client preedit対応アプリで登録モードに入ると、アプリの入力位置にもポップアップにも同じ内容しか出ない、あるいはポップアップに何も出ない。
**Why it happens:** 既存の`sekka.cpp:211-214`は`if/else`で二者択一（Pattern 3参照）。この構造を維持したまま新しい文字列だけ差し替えても、片方しか表示されない。
**How to avoid:** 登録中は`setClientPreedit`と`setPreedit`/`setAuxUp`を**両方**呼ぶ分岐を追加する。`InputPanel::empty()`は4フィールドのORなので、両方設定しても矛盾は起きない（Pattern 3で検証済み）。
**Warning signs:** E2Eで`UpdateFormattedPreedit`（client preedit相当、`test_backspace_after_conversion.py`等で使用実績あり）と`UpdateClientSideUI`のauxUp/preedit（`body[2]`/`body[0]`）を両方観測するテストが無い。

### Pitfall 3: `record_registration`を`record_selection`と混同・共有してしまう
**What goes wrong:** D-182の「その読みの先頭へ移す」意味が、通常の確定（`flush_last_commit`が呼ぶ`record_selection`の+1）と混ざり、登録した語が最初の変換では先頭に来ない（REG-07を満たさない）。
**Why it happens:** 両者は「reading, wordのペアをユーザー辞書に書く」という見た目が似ているため、1つの関数に統合したくなる。しかしD-182は明示的に「`record_selection`（＋1）とは別の、ユーザー辞書の独立した操作として切り出す」ことを要求している。
**How to avoid:** `Dictionary`トレイトに新しいメソッド（`record_registration`）を追加し、実装（CASのクロージャ内部）だけを`record_selection`から借用する。呼び出し元（`finish_registration`）も`flush_last_commit`（`record_selection`を呼ぶ）とは別の関数から呼ぶ。
**Warning signs:** `flush_last_commit`の中から`record_registration`が呼ばれている、あるいは`record_selection`の中に「登録用の分岐」が追加されている。

### Pitfall 4: D-176（未変換ローマ字混じりのEnter）を先回りしてガードしてしまう
**What goes wrong:** D-173/D-176が明示的に許容している「未完成のまま登録される」挙動を、Enter確定の入口でバリデーションして防いでしまう実装になる。milestone研究のPITFALLS.md（Pitfall 2）はこの検証を推奨していたが、10-CONTEXT.mdはこれを明示的に上書きしている。
**Why it happens:** milestone研究のPITFALLS.mdを読んで「空語・未確定ローマ字混じりを防ぐべき」という一般論を適用してしまう。
**How to avoid:** ガードするのは**REG-05（単語欄が完全に空）だけ**。未変換ローマ字が残っていても、`commit_raw_romaji`と同じ規律（D-03のまま確定）でそのまま単語に合流させる（D-176）。
**Warning signs:** Enter確定の入口に「ローマ字バッファが空であること」を要求するアサーション/早期returnがある。

### Pitfall 5: sledのflushタイミングを既存の30分タイマー任せのままにする
**What goes wrong:** REG-09（再起動後も残る）は満たせるが、fcitx5が強制終了された場合（Claude's Discretionが「REG-09を強制終了に対しても確実にするため」と明記している対象）は消える。
**Why it happens:** 既存の`UserDict::save()`（`db.flush()`）は`SekkaEngine::save()`経由でしか呼ばれず、これはシャットダウン・30分タイマー・D-Bus経由の明示要求でしか発火しない（`sekka.cpp:350-355`のコメントに明記、[VERIFIED]）。
**How to avoid:** Claude's Discretionの推奨どおり、登録成功直後に`sekka_context_save_dictionaries`（既存API、`capi.rs:1019` [VERIFIED]）相当の明示的saveを追加で呼ぶ。失敗は確定を止めない（D-35）。
**Warning signs:** 登録直後の明示的flush呼び出しが無く、登録成功のE2E/UATがプロセスをkillしてから確認していない。

## Code Examples

### C ABI追加のパターン（既存の型・エラーハンドリング規律を踏襲）

```rust
// Source: 既存の sekka_context_is_registering 相当の新規関数のスケッチ
// （capi.rs の catch_unwind / NULLチェック規律は sekka_context_get_candidate_index
//   [VERIFIED: libsekka/src/capi.rs:962-978] と同じ形にする）
#[no_mangle]
pub unsafe extern "C" fn sekka_context_is_registering(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 0;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        if ctx.ctx.is_registering() { 1 } else { 0 }
    }))
    .unwrap_or(0)
}
```

`sekka.h`側には既存の並びに合わせて手書きで宣言を追加する（`sekka_context_take_forward_key`等と同じ並び、[VERIFIED: fcitx5-sekka/src/sekka.h:52-70]）。

### 登録中のキー判定の入口（`sekka_context_process_key_event`への1段挿入）

```rust
// Source: libsekka/src/capi.rs:442-461 の既存ルーティングに1段追加するスケッチ
// [VERIFIED: 変更前の既存コードは capi.rs:442-461]
use crate::context::ConversionState;
if ctx.ctx.is_registering() {
    return handle_registration_key(ctx, keysym, modifiers);
}
if ctx.ctx.state() == ConversionState::Selecting {
    if handle_selecting_key(ctx, keysym, modifiers) {
        return 1;
    }
    ctx.ctx.confirm();
    let result = dispatch_input(ctx, keysym, modifiers);
    if result == 0 {
        ctx.forward_key = true;
        return 1;
    }
    return result;
}
dispatch_input(ctx, keysym, modifiers)
```

### E2Eで登録モードのpreedit/panel分割を観測する（実際に使えるフィクスチャ・ヘルパー）

```python
# Source: e2e/dbus_helpers.py の既存関数を組み合わせたスケッチ
# process_key/CONTROL は dbus_helpers.py:86,119-134 [VERIFIED]
# candidates_from_client_side_ui は body[4]/body[5] を返す（labelは空文字列, D-115継承）
# body[0]=preedit, body[2]=auxUp は同じ関数が使う sig.body から直接取れる
# [VERIFIED: e2e/dbus_helpers.py:322-334]
assert all(send_text(conn, addr, "Sekka"))
assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True   # 確定表示（せっか→赤化等）
step = drain_all(conn, queue, settle=0.1)
queue.clear()

assert process_key(conn, addr, KEYSYM["r"], state=CONTROL) is True   # 登録モードへ（D-167）
step = drain_all(conn, queue, settle=0.1)
ui_sig = step["UpdateClientSideUI"][-1]
preedit_body, aux_up_body = ui_sig.body[0], ui_sig.body[2]
# D-170: panel preedit に "登録 " ラベル（最内の単語欄）、auxUp は外側読み連鎖（1段目は空）
preedit_body_client = step["UpdateFormattedPreedit"][-1].body[0]
# D-170: client preedit はいちばん外側の読みのみ・下線のみ（下線=TextFormatFlagはこの型からは直接見えない）
```

### D-182の直接検証（既存の`sekka-dict-tool dump`パターンを流用）

```python
# Source: e2e/test_learning_persistence.py の _ダンプする() ヘルパーと同型
# [VERIFIED: e2e/test_learning_persistence.py:148-172]
# 登録後、fcitx5を完全終了させてから dump し、(reading, word, frequency) を直接確認する。
# REG-06（重複なし）: 同じ (reading, word) で2回登録しても行数が変わらないことを確認する。
# REG-07/REG-08: dump した frequency がその reading 内で最大であることを確認する。
```

## State of the Art

このフェーズは外部エコシステムのライブラリ選定ではなく自プロジェクト内の設計であるため、「旧いアプローチ→新しいアプローチ」の対比は該当しない。強いて言えば、milestone研究時点（2026-09-27）の設計方針からこのフェーズ（2026-09-28、discuss-phase後）への変化が唯一の該当項目:

| Old Approach（milestone研究時点） | Current Approach（10-CONTEXT.md確定後） | When Changed | Impact |
|--------------|------------------|---------------|--------|
| C++側（`sekka.h`/`sekka.cpp`）無改修（ARCHITECTURE.md） | C ABI追加＋`updatePreedit`の分岐追加が必須（D-170） | 2026-09-28（discuss-phase） | `sekka.h`の公開ヘッダーが変わるため Reversibility: costly。ctest・capiテストの改修範囲が広がる |
| Ctrl-Rは候補ウインドウ中のみ受ける（本家準拠の初期案） | 確定表示中も候補ウインドウ中も受ける（D-167） | 2026-09-28 | 確定表示中のCtrl-Rがアプリへ送られなくなるトレードオフをユーザーが承知の上で採用 |
| 未確定ローマ字混じりのEnterはガードする（PITFALLS.md Pitfall 2） | ガードしない、D-03と同じ規律でそのまま登録（D-176） | 2026-09-28 | Enter確定の入口バリデーションを実装しないこと自体が正しい実装になる |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `TextFormatFlag`（下線表示）が client preedit の `Text` に使え、D-170の「下線だけで出す」見た目をfcitx5側のAPIだけで表現できる | Pattern 3, Standard Stack | 低リスク。下線が付かなくても機能面（REG-01〜10）には影響しない。見た目の微調整のみで、代替として括弧なしの単純なTextでも要件は満たせる |
| A2 | client preedit非対応アプリ向けの「読みと単語をまとめてポップアップに出す」並べ方は、既存の`sekka.cpp:213`（`setPreedit`のみの経路）にD-170のauxUp連結ロジックをそのまま流用すれば十分で、新しい分岐ロジックは不要 | Pattern 3 | 中リスク。Claude's Discretion対象なので実装時に自由に決めてよいが、想定より複雑な表示要求が出た場合は追加のC ABIが要る |
| A3 | `finalize_staged`のD-181対応（読みそのものを確定し、組み立て中の単語は出さない）は、多段登録中でも「いちばん外側のRegistrationSession.reading」を1回取り出すだけで実装でき、内側の段を辿る必要は無い | Pattern 5 | 中リスク。D-181の文言は「いちばん外側の段の読み」と明記しているため、内側を辿らず`self.registration.as_ref().map(|s| s.reading.clone())`で足りるはずだが、計画時に多段ケースのテストで確認すべき |

**残りの記述は原則`[VERIFIED]`（このセッションでファイルを直接読了）または`[CITED]`（10-CONTEXT.md/milestone研究の逐語引用）。**

## Open Questions

1. **client preedit の下線表示をどのTextFormatFlagで表現するか**
   - What we know: `fcitx::Text`/`TextFormatFlag`は既存API（milestone研究STACK.mdがHIGH確信度で確認済み）。
   - What's unclear: 具体的なフラグ名・既存コードでの使用実績が無い（`sekka.cpp`は現状フォーマットフラグを一切使っていない、[VERIFIED: sekka.cpp全文にTextFormatFlag出現なし]）。
   - Recommendation: 計画時に`fcitx-utils/textformatflags.h`を直接確認し、`Underline`相当のフラグ名を1回だけ特定する。見た目の微調整であり、無くてもREG-01は機能的に満たせる（Assumptions Log A1）。

2. **`begin_registration`をhandle_selecting_key経由で呼ぶときの`last_commit`の扱い**
   - What we know: `Selecting`状態では`last_commit`は必ず`Some`（`begin_reselect`がそれ無しには`Selecting`へ遷移しない、[VERIFIED: context.rs:803-814]）。D-167は候補ウインドウ中のCtrl-Rも受ける。
   - What's unclear: 候補ウインドウ中のCtrl-Rは「今選んでいる候補」の読みを使うのか、それとも`last_commit`の元の読み（reselect開始時点のもの）を使うのか。D-168は「打ったローマ字をかなにしたもの」であり候補ごとには変わらないため、実質的にはどちらでも同じ値になるはずだが、`LastCommit.reading`をどのタイミングで設定するか（`convert_and_stage`時点のみか、`confirm`でも引き継ぐか）は計画時に確認する。
   - Recommendation: D-168の記述（「reselectやconfirmをまたいでも、raw_romajiと同じ規律で引き継ぐ」）に従い、`raw_romaji`の伝播パターン（`context.rs:635-639`の`confirm`実装 [VERIFIED]）をそのまま`reading`にも適用する。

3. **`InputContextSwitchInputMethod`（D-181のもう一方のトリガー）のE2E到達手段**
   - What we know: DBusで直接`Reset`メソッドを呼べば`InputContextReset`は再現できる（Validation Architecture節で確認済み）。
   - What's unclear: 同じ入力コンテキスト内でのIM切替（`InputContextSwitchInputMethod`）をDBus経由で再現する具体的な手順は、このセッションでは未確認（`Controller1`にIM切替用のメソッドはあるが、同一ICでの切替を明示的に起こす手順は未調査）。
   - Recommendation: `InputContextReset`経由のE2E（`Reset`メソッド呼び出し）でD-181のロジックの大半は検証できる。IM切替固有の経路は既存の`focus_policy_test.cpp`（ctestレベルのユニットテスト、`commitPendingOnDeactivate`の分岐）で担保する方針とし、フェーズ計画時にE2E化するかどうかを判断する。

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework (libsekka) | Rust組み込み`#[test]`（cargo test）。既存パターン: `libsekka/src/dictionary/user_dict.rs:270-654`の`#[cfg(test)] mod tests`、`libsekka/src/context.rs`末尾（Rustテストは本体コード後に続く） |
| Framework (fcitx5-sekka) | GoogleTest（ctest経由）。既存パターン: `fcitx5-sekka/test/{basic,candidate_list,config,dict_error,focus_policy,save,sekkadictpath}_test.cpp`。ctestは`sekka.h`を直接includeして`capi.rs`とヘッダーのドリフトを型不一致でコンパイルエラーにする規律（`save_test.cpp:16-19` [VERIFIED]）を踏襲する |
| Framework (e2e) | pytest + jeepney（隔離DBus）。`e2e/conftest.py`のフィクスチャ（`sekka_session`: 単発、`sekka_restart_session_factory`: 再起動をまたぐ）と`e2e/dbus_helpers.py`のヘルパー（`process_key`/`send_text`/`drain_all`/`candidates_from_client_side_ui`）を再利用する |
| Config file | `.planning/config.json`（`workflow.test_command`/`workflow.build_command`） [VERIFIED] |
| Quick run command | `(cd libsekka && cargo test <new_test_name>)` / `ctest --test-dir fcitx5-sekka/build -R <TestSuite>` |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` [VERIFIED: .planning/config.json:5] |

### DBusで直接シミュレートできるイベント（このセッションで確認）

fcitx5の`InputContext1`インタフェースは次のメソッドを持ち、隔離E2E上で直接叩ける:

```cpp
// Source: /tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp:473-475,486
// [VERIFIED: このセッションでファイルを直接読了]
FCITX_OBJECT_VTABLE_METHOD(focusInDBus, "FocusIn", "", "");
FCITX_OBJECT_VTABLE_METHOD(focusOutDBus, "FocusOut", "", "");
FCITX_OBJECT_VTABLE_METHOD(resetDBus, "Reset", "", "");
FCITX_OBJECT_VTABLE_METHOD(destroyDBus, "DestroyIC", "", "");
```

`FocusOut`は`EventType::InputContextFocusOut`（D-14/D-180: `commitPending=false`）を、`Reset`は`EventType::InputContextReset`（D-15/D-181: 常に`commitPending=true`、`SekkaEngine::reset`が無条件で`state->reset(true)`を呼ぶ、[VERIFIED: fcitx5-sekka/src/sekka.cpp:308-323]）を発火させる。既存のe2eテスト群はどちらも呼んでいない（`grep -rn "FocusOut\|\"Reset\""`が`e2e/*.py`にヒットしない、確認済み）ため、**このフェーズが最初にこの経路をE2Eで使う**ことになる。呼び方は既存の`FocusIn`呼び出し（`e2e/conftest.py:1006`）と同じ形:

```python
conn.send_and_get_reply(new_method_call(addr, "FocusOut", "", ()))
conn.send_and_get_reply(new_method_call(addr, "Reset", "", ()))
```

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| REG-01 | Ctrl-Rで登録モードに入り、client preeditに読み・panelに単語欄が見える | e2e | `pytest e2e/test_word_registration.py -k entry` | ❌ Wave 0 |
| REG-01 | `is_registering`/読み抽出のC ABI境界値（NULL・非登録中） | unit (rust) | `cargo test -p libsekka registration_entry` | ❌ Wave 0 |
| REG-02 | 登録モード中のローマ字入力・Ctrl-J・選び直しが機能し、確定文字列がアプリへ出ない | e2e | `pytest e2e/test_word_registration.py -k inner_conversion` | ❌ Wave 0 |
| REG-02 | `RegistrationSession.inner`のconfirm/backspaceが外側へ漏れないこと | unit (rust) | `cargo test -p libsekka registration_inner_isolation` | ❌ Wave 0 |
| REG-03 | Enterで（読み, 単語）が辞書登録され、単語がアプリへ確定する | e2e | `pytest e2e/test_word_registration.py -k commit` | ❌ Wave 0 |
| REG-03 | `finish_registration`の最外/最内分岐（Pattern 5） | unit (rust) | `cargo test -p libsekka finish_registration` | ❌ Wave 0 |
| REG-04 | 取消キーでCtrl-R前の状態に戻り、何も確定・登録されない | e2e | `pytest e2e/test_word_registration.py -k cancel` | ❌ Wave 0 |
| REG-04 | `cancel_registration`が`last_commit`を復元すること（D-179） | unit (rust) | `cargo test -p libsekka cancel_registration` | ❌ Wave 0 |
| REG-05 | 単語欄が空のままEnterしても登録しない | unit (rust) + e2e | `cargo test -p libsekka empty_draft_enter` / `pytest e2e/test_word_registration.py -k empty` | ❌ Wave 0 |
| REG-06 | 同じ（読み, 単語）の再登録で重複が作られない | unit (rust) | `cargo test -p libsekka record_registration_dedup`（`record_selection_lands_on_exactly_800...`と同型の並行性テストも追加） | ❌ Wave 0 |
| REG-06 | ファイルレベルでの重複なし確認 | e2e | `pytest e2e/test_word_registration.py -k duplicate`（`sekka-dict-tool dump`で直接確認、`test_learning_persistence.py`と同型） | ❌ Wave 0 |
| REG-07 | 登録語が同じ読みの次回変換で第1候補になる | e2e | `pytest e2e/test_word_registration.py -k first_candidate` | ❌ Wave 0 |
| REG-07 | D-183の大文字/小文字ケースの群順序（`group_rank`） | unit (rust) | 既存`candidate.rs`のgroup_rankテストが担保（新規追加は登録語がその群の先頭になることの確認のみ） | ✅ 既存 |
| REG-08 | 登録語がローマ字の揺れ（あいまい一致）でも候補に出る | unit (rust) | `cargo test -p libsekka registration_fuzzy_search`（`record_selection_incrementally_adds_a_new_reading_to_the_symspell_index`と同型） | ❌ Wave 0 |
| REG-08 | 同一プロセス内でのあいまい検索到達（プロセス再起動なし） | e2e | `pytest e2e/test_word_registration.py -k fuzzy` | ❌ Wave 0 |
| REG-09 | 登録語がfcitx5再起動後も残る | e2e | `pytest e2e/test_word_registration.py -k persistence`（`sekka_restart_session_factory`使用、`test_学習がSIGTERM再起動後も保持される`と同型） | ❌ Wave 0 |
| REG-09 | ファイルレベルでの永続化確認（dump） | e2e | `pytest e2e/test_word_registration.py -k dump` | ❌ Wave 0 |
| REG-10 | フォーカス喪失で組み立て途中の文字列が漏れず状態が壊れない | e2e | `pytest e2e/test_word_registration.py -k focus_out`（DBus `FocusOut`直接呼び出し） | ❌ Wave 0 |
| REG-10 | 明示リセットで読みのみ確定、単語欄は出ない | e2e | `pytest e2e/test_word_registration.py -k explicit_reset`（DBus `Reset`直接呼び出し） | ❌ Wave 0 |
| REG-10 | `SekkaContext::reset()`が多段の`registration`を再帰的に解放する | unit (rust) | `cargo test -p libsekka reset_clears_nested_registration` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `(cd libsekka && cargo test <モジュール名>)`（Rust側の変更ごと）／ `ctest --test-dir fcitx5-sekka/build -R Sekka`（C++側の変更ごと）
- **Per wave merge:** `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure`
- **Phase gate:** フルスイート（`(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`）が緑であることを`/gsd-verify-work`前に確認

### Wave 0 Gaps

- [ ] `libsekka/src/context.rs` 内のテストモジュールへ `RegistrationSession`/`begin_registration`/`finish_registration`/`cancel_registration` の単体テストを追加（既存の`#[cfg(test)] mod tests`末尾に追記する形。専用ファイルは不要 — 既存パターンに合わせる）
- [ ] `libsekka/src/dictionary/user_dict.rs` へ `record_registration` の単体テスト追加（既存の`record_selection`テスト群と並置、`create_test_dict()`ヘルパーを再利用）
- [ ] `fcitx5-sekka/test/` に登録モード用の新規ctestファイル（例: `registration_test.cpp`。`sekkacandidatelist.h`のみをテストする`candidate_list_test.cpp`と同じ軽量パターンで、Instance無しに新規C ABI関数を直接呼ぶ形を想定）
- [ ] `e2e/test_word_registration.py` の新設（本フェーズの主戦場。`e2e/dbus_helpers.py`/`e2e/conftest.py`は既存のものをそのまま使い、新規ヘルパー追加は最小限に留める）
- [ ] フレームワークのインストールは不要（cargo/ctest/pytestとも既存で全通過実績あり）

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | ローカル単一ユーザーのIME、認証境界なし |
| V3 Session Management | no | 同上 |
| V4 Access Control | no | 同上（ユーザー辞書への書き込みはfcitx5プロセス自身の権限内） |
| V5 Input Validation | yes（部分的） | REG-05のみ明示的にガード（空語）。D-173/D-176がそれ以外のバリデーション追加を明示的に禁止しているため、「バリデーションしない」こと自体がこのフェーズの意図した設計（Pitfall 4参照） |
| V6 Cryptography | no | ユーザー辞書（sled）は既存から暗号化されておらず、このフェーズで変更しない |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 登録処理がマスター辞書（読み取り専用・mmap前提）へ誤って書き込む | Tampering | `Dictionary`トレイトの`record_registration`は既定実装で`Err(ReadOnlyViolation)`を返し、`ImmutableFileDict`（マスター辞書）がこれをオーバーライドしないことで構造的に防ぐ（`record_selection`と同じ既存規律、milestone研究PITFALLS.mdのSecurity Mistakes継承） |
| 登録語・読みがログ／通知に漏れる | Information Disclosure | 既存のD-102/D-105の規律（`FCITX_WARN`はパスとエラーコードのみ、読み・語は出さない、[VERIFIED: fcitx5-sekka/src/sekka.cpp:368-372]）をD-182の失敗ログにも適用する |
| 制御文字・極端に長い文字列を含む語の登録 | Denial of Service（表示崩れ・シリアライズ異常） | 構造的に到達不能: `is_romaji_char`/`is_printable_ascii`（`capi.rs:71-102` [VERIFIED]）が受け付けるキーはNULバイトを含まない。D-176がASCII混じりの語を許容するが、これも既存の`commit_raw_romaji`と同じ入力ソースであり新しい攻撃面ではない。極端に長い語（SymSpell層の候補数上限なし、D-97の既存の性能上の既知課題）は本フェーズのスコープ外の既存課題として記録するに留める |
| 登録モード中の並行アクセス（複数スレッドからの同時登録） | Tampering（ロストアップデート） | `record_registration`は`record_selection`と同じ`fetch_and_update`（sledのCAS）を使うため、既存の並行性保証（`record_selection_lands_on_exactly_800_with_8_threads_of_100`と同型のテスト）がそのまま適用できる |

## Sources

### Primary (HIGH confidence, このセッションで直接読了)
- `.planning/phases/10-word-registration/10-CONTEXT.md` — D-167〜D-183、Claude's Discretion、Deferred Ideas（全文）
- `.planning/REQUIREMENTS.md` — REG-01〜REG-10、Traceability
- `.planning/STATE.md` — Pending Todos、Blockers/Concerns（Phase 10関連）
- `.planning/config.json` — test_command/build_command
- `libsekka/src/context.rs`（全1245行の本体コード） — `SekkaContext`, `ConversionState`, `LastCommit`, `flush_last_commit`, `confirm`, `cancel`, `finalize_staged`, `backspace`, `begin_reselect`, `build_candidate_list`
- `libsekka/src/capi.rs`（本体コード1-1085行） — `dispatch_input`, `handle_selecting_key`, `sekka_context_process_key_event`, `ctrl_letter`, `is_romaji_char`, `is_printable_ascii`, 全C ABI関数
- `libsekka/src/dictionary/user_dict.rs`（全文） — `UserDict::record_selection`のCAS実装、既存テスト群
- `libsekka/src/dictionary/mod.rs`（先頭230行） — `Dictionary`トレイト、`DictEntry`、`DictError`
- `libsekka/src/conversion.rs`（先頭220行） — `InputShape`、`classify_input_shape`、`split_okuri`、`ConversionMode`
- `libsekka/src/candidate.rs`（先頭120行） — `Candidate`、`CandidateKind`、`group_rank`
- `fcitx5-sekka/src/sekka.cpp`（全文） — `SekkaState::keyEvent/reset/updatePreedit/checkAndCommit`、`SekkaEngine`全体
- `fcitx5-sekka/src/sekka.h`（全文） — C ABI宣言、`SekkaState`/`SekkaEngine`クラス定義
- `fcitx5-sekka/src/sekkacandidatelist.h/.cpp`（全文） — 既存の委譲構造
- `fcitx5-sekka/src/focuspolicy.h`（全文） — `commitPendingOnDeactivate`
- `fcitx5-sekka/test/{save_test,candidate_list_test}.cpp`（先頭部分） — ctestのパターン（`sekka.h`直接include、Instance無しのテスト）
- `e2e/conftest.py`（fixture定義部分） — `sekka_session`, `sekka_restart_session_factory`, `isolated_home`, `learning_dict_db`
- `e2e/dbus_helpers.py`（全文） — `KEYSYM`, `process_key`, `drain_all`, `candidates_from_client_side_ui`, `UpdateClientSideUI`のボディ型
- `e2e/test_learning_persistence.py`（全文） — `sekka-dict-tool dump`によるファイルレベル検証パターン
- `e2e/test_backspace_after_conversion.py`（全文） — E2Eテストの打鍵列パターン
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Core/fcitx/inputpanel.h`（全文） — `InputPanel`の4独立フィールド
- `/tmp/fcitx5-repo/src/ui/classic/inputwindow.cpp:340-465` — classicuiの`{auxUp, preedit}`描画、`empty()`判定
- `/tmp/fcitx5-repo/src/lib/fcitx/inputpanel.cpp:134-139` — `InputPanel::empty()`の実装
- `/tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp:200-280,470-490` — `UpdateClientSideUI`のボディ構成、`FocusIn/FocusOut/Reset`のDBusメソッド
- `libsekka/Cargo.toml`/`Cargo.lock`、`fcitx5-sekka/CMakeLists.txt` — バージョン固定の再確認

### Secondary (MEDIUM confidence)
- `.planning/research/{SUMMARY,ARCHITECTURE,PITFALLS,STACK}.md` — milestone研究（v1.3）。このフェーズはこれらの結論を土台にしつつ、10-CONTEXT.mdで上書き・具体化された箇所を明示した（D-170によるC++無改修の撤回、D-176によるPitfall 2の部分上書き、D-182によるrecord_selectionとの分離）

### Tertiary (LOW confidence)
- 該当なし（本フェーズはmilestone研究のTertiary項目〈本家Sekka・他IME比較・sledのdurability一般論〉に新規で依拠していない。既存のTertiary評価はmilestone研究のまま引き継ぐ）

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規依存なし。既存のバージョン固定をこのセッションで再確認した
- Architecture: HIGH（ただし一部MEDIUM） — `context.rs`/`capi.rs`/`sekka.cpp`/`sekka.h`/`inputpanel.h`/`inputwindow.cpp`/`dbusfrontend.cpp`を直接読了した設計。多段再帰の正確な実装形（Pattern 5）はスケッチ止まりでMEDIUM
- Pitfalls: HIGH — milestone研究のPITFALLS.mdをベースに、10-CONTEXT.mdの上書き箇所（D-176等）を明示的に反映した
- Validation Architecture: HIGH — 既存のE2E/ctest/cargo testパターンを直接読み、`FocusOut`/`Reset`のDBusメソッドが未使用のまま存在することをこのセッションで発見・検証した

**Research date:** 2026-09-28
**Valid until:** 30日（安定した自プロジェクトのコードベース調査が中心。fcitx5本体のバージョンが上がらない限り有効）
