# Intent — sekka-fcitx5 M031 ibus-registration-sands-settings

<!-- Written by /gsd-path-define (milestone + brownfield mode). Derived from
     .project/ROADMAP.md entry M031 and .project/CHARTER.md. Constraints and
     vetoes here override everything downstream. -->

Lane: milestone   <!-- ROADMAP の M031 から起こした。Open questions があるので research と decide を通る -->

Review panel: off

Finding skeptics: off

Surfaces: IBus が既定のデスクトップのテキストエディタ, IBus 版の設定, デスクトップの通知

## Summary

IBus 版（ibus-sekka）で、単語登録・SandS・sticky shift を fcitx5 版と同じ打鍵で使えるようにし、fcitx5 版と同じ8項目の
設定と、失敗を黙らずに知らせる通知を用意する。M030 までのエンジンは Ctrl-R とキーの離しを libsekka に渡しているが、
登録の読み・プロンプトを出さず、SandS と sticky shift を有効にする手段が無く、SandS の Space の単打を送り返す手段
（`ForwardKeyEvent`）も無い。辞書を開けなくても標準エラーに出すだけで、ibus-daemon がそれを捨てるので誰にも見えない。
M031 は libsekka にすでにある C ABI を ibus-sekka から呼び、設定ファイルを読み、通知を送り、隔離した ibus-daemon の E2E で
fcitx5 版と同じ期待を確かめ、IBus が既定のデスクトップの仮想環境で手で確かめる。憲章 III の IBus の節にエラーの伝え方を
足す改訂も含む。

## Problem

IBus が既定のデスクトップの利用者は、IBus 版で変換・候補・ガイド・Ctrl-X まで使える（M030）が、辞書に無い語を Ctrl-R で
登録できない（押しても読みもプロンプトも見えない）、SandS と sticky shift が使えない、変換キーなどの設定を変えられない。
辞書を開けないときに知らせが無く、漢字にならない理由が分からない（憲章 III のサイレント障害の禁止に反する）。

## Users

IBus が既定のデスクトップで Sekka を使いたい日本語話者。fcitx5 版を使っている作者自身が、IBus だけの環境（GNOME の
仮想環境）で fcitx5 版と同じ打鍵・同じ設定で使えることを確かめる。

## Success criteria

1. 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の単語登録（Ctrl-R、送り仮名付き、入れ子、登録中の
   カーソルと下線、Enter・Esc・Ctrl-G・フォーカスの移動）・SandS・sticky shift の行が、fcitx5 版の E2E と同じ結果になる
   （確定の文、登録した語が次の変換の第1候補になること、SandS の Space の単打で Space のキーが1回だけアプリへ送り返される
   こと、Shift の効いた文字）。登録中の表示は、プリエディットが組み立て中の語（今打っている区切りに下線、カーソル付き）、
   候補の上の1行（補助の文字）が「読み 登録 」（入れ子では libsekka のプロンプトのとおり）。
2. 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・
   `UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と
   既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、
   辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。
3. 隔離した ibus-daemon の E2E で、マスター辞書が無い・開けない、ユーザー辞書を開けない、設定に受け付けない値がある
   とき、打鍵が黙って素通しにならず、`org.freedesktop.Notifications` の通知が1回送られ、最初の打鍵で候補の上の1行に
   短い知らせが出る。同じ知らせは状態が変わるまで繰り返さない。
4. IBus が既定のデスクトップの仮想環境で、作者がテキストエディタで単語登録（Ctrl-R で語を組み立てて Enter、登録中の
   下線が見える）と SandS（Space を押しながらの大文字、Space の単打で空白）を確かめ、設定ファイルで変えた変換キーが
   効くこと（IBus 版の設定）と、マスター辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）を
   確かめる。
5. ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。
6. 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）が書かれ、憲章の版が
   MINOR で上がる。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | held-out | SandS の Space を単打（ほかのキーを挟まずに押して離す）すると、`ForwardKeyEvent` で Space の押しと離しがちょうど1回ずつ送られ、確定の文は無い。Space を押したまま英字を打つと大文字になり、離しても Space は送られない。fcitx5 版の `e2e/test_sands_sticky.py` と同じ期待を E2E のテストで縛る |
| E2 | SC1 | ordering | held-out | キーの離しの順が押しの順と違う（Space より先に英字を離す・英字より先に Space を離す）ときの結果が fcitx5 版の E2E と同じ。E2E のテストで縛る |
| E3 | SC1 | adjacency | held-out | 入れ子の登録（登録中にまた Ctrl-R）で、候補の上の1行が libsekka のプロンプト（例 `せき 登録 `）のとおりになり、内側の Enter・Esc で外側の段に戻る。送り仮名付きの登録（`ShiraBeru`・`kanJi`）の読みが `*` 付きで fcitx5 版と同じ。E2E のテストで縛る |
| E4 | SC1 | empty | held-out | 語を組み立てずに Enter、または Esc・Ctrl-G・フォーカスの移動で登録をやめると、何も登録されず、プリエディットと候補の上の1行が登録の前の状態に戻る（フォーカスの移動では何も出さずに終わる）。E2E のテストで縛る |
| E5 | SC2 | empty | held-out | 設定ファイルが無い・空のとき、8項目すべてが fcitx5 版と同じ既定値で動き、知らせは出ない。E2E のテストで縛る |
| E6 | SC2 | encoding | held-out | 設定に受け付けない値（キーの書き方の誤り・選択キーにできない文字・知らない項目の値）があるとき、その項目だけ既定値に戻して動き続け、SC3 の知らせを出す。E2E のテストで縛る |
| E7 | SC2 | boundary | held-out | キーの設定は、ファイルを変えた後の次のフォーカスから効き、打っている途中の入力は変わらない。辞書の場所2つは、エンジンの再起動まで前の辞書のまま。E2E のテストで縛る |
| E8 | SC3 | idempotency | held-out | 同じ失敗の知らせ（通知と候補の上の1行）は状態が変わるまで1回だけで、打鍵やフォーカスのたびに繰り返さない。E2E のテストで縛る |
| E9 | SC3 | empty | held-out | セッションバスに通知のサーバーが無い・応えないときも、エンジンは打鍵を止めず（通知の送りで待たない）、候補の上の1行の知らせは出る。E2E のテストで縛る |
| E10 | SC3 | concurrency | held-out | ユーザー辞書をほかのプロセス（fcitx5 版を同時に動かしたとき）が開いていて開けないとき、知らせが出て、変換はマスター辞書で続く（学習・登録はしない）。E2E のテストで縛る |
| E11 | SC4 | boundary | held-out | 作者が手確認の手順書（GNOME と IBus の NixOS の仮想環境）に足す M031 の行（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知）を打ち、記録欄に書いた結果と PR のコメントを証拠にする。検証役は手で確かめる環境に届かない（M029・M030 と同じ形） |
| E12 | SC5 | none | dismissed | CI の結論（緑か赤か）だけでデータの形が無い |
| E13 | SC6 | none | dismissed | 憲章の文の有無と版の数で、境目の場合が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 打鍵・プリエディット・登録の読みと語・確定の文をログに出すこと | judgment | ibus-sekka のログ（`eprintln!` など）に入力の中身が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む |
| N2 | SC1 | ibus-sekka が SandS・sticky shift・登録の判断を自前で持つこと | judgment | 判断は libsekka（CHARTER の veto、憲章の責務分離）。ibus-sekka は libsekka の C ABI を呼んで結果を写すだけ |
| N3 | SC2 | 設定の読み書きや E2E が実デスクトップの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れること | judgment | IBus 版の設定は自前のファイルで、E2E は隔離した `XDG_CONFIG_HOME` の下だけを使う。fcitx5 版の設定ファイルを書き換えない |
| N4 | SC3 | 知らせに打鍵・辞書の中身を入れること、知らせを打鍵のたびに出すこと | judgment | 知らせの文は失敗の種類と対処だけ。同じ知らせは状態が変わるまで1回（E8） |
| N5 | SC4 | 手確認の手順が作者の実デスクトップの入力メソッドの設定を書き換えること | judgment | M029・M030 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ |
| N6 | SC5 | none | dismissed | CI の結論だけで、人に直接触れる中身が無い |
| N7 | SC6 | 改訂が fcitx5-sekka・windows-sekka の規定や、ほかの原則を変えること | judgment | 改訂は憲章 III の IBus の節（とそれに伴う版・日付）だけ |

## Scope: in

- 単語登録（Ctrl-R、送り仮名付き、入れ子、登録中のカーソルと下線）の表示: プリエディット＝組み立て中の語（今打っている区切りに下線、カーソル付き）、候補の上の1行＝「読み 登録 」
- SandS と sticky shift: libsekka の `sekka_context_set_sands`・`sekka_context_set_sticky_key` を設定から当て、SandS の Space の単打は `ForwardKeyEvent` で Space の押しと離しを送り返す
- 設定: fcitx5 版の8項目（名前と既定値は fcitx5 版・Windows 版と同じ）を IBus 版の設定ファイルから読む。キーの設定は次のフォーカスから、辞書の場所2つはエンジンの再起動から効く。置き場所と形式は research で決める
- 選択キーと候補の並び（今は定数）を設定から変えられるようにする
- エラーの通知: マスター辞書が無い・開けない、ユーザー辞書を開けない、設定の誤りを、`org.freedesktop.Notifications` の通知と、最初の打鍵での候補の上の1行で知らせる。同じ知らせは状態が変わるまで1回
- 憲章 III の IBus の節の改訂（エラーの伝え方）と版の MINOR の上げ
- E2E: 上の操作を fcitx5 版の E2E と同じ期待で足す（並列のまま）。ハーネスに `ForwardKeyEvent` と通知（偽の通知のサーバー）の観測を足す
- 手確認の手順書（`ibus-sekka/docs/manual-check.md`）に M031 の行を足す。「Ctrl-R は M031 まで使わない」の行を改める
- IBus 版の使い方の文書に設定の項目と効く時期を書く

## Scope: out (vetoes)

- 配布と公開（M032）
- 設定の GUI のツール（ROADMAP。research で要ると決まった場合は別に扱う）
- fcitx5 版の E2E の並列化と、既存の `e2e/conftest.py` の変更（「fcitxのE2Eの修正は別の機会に」、2026-12-19）
- パネルでのマウスの操作（M030 の裁定のまま）
- Linux の fcitx5 版と Windows 版の挙動・E2E を壊すこと — CHARTER の veto
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — CHARTER の veto
- 変換の処理を IBus 側に複製すること（要る判断は libsekka へ移す） — CHARTER の veto
- E2E や試作で実デスクトップの IBus・fcitx5 の設定に触れること — CHARTER の veto
- M029・M030 の E2E（変換・候補・ページ・ラベル・ガイド・Ctrl-X・下線）を壊すこと

## Constraints

- 置き場所: `ibus-sekka/`（エンジン）・`e2e-ibus/`（E2E）・`.specify/memory/constitution.md`（改訂）。公開ミラーは M032。
- 言語: `ibus-sekka/` のコードコメントは英語、`e2e-ibus/`・文書・モノレポのコミットは日本語。
- SandS の単打: 「キーとして送り返す (Recommended) — IBus の ForwardKeyEvent で Space の押しと離しを送る。fcitx5 版と同じく『キー』としてアプリに届くので、端末やキー操作のアプリでも Space と同じに動く。E2E のハーネスに ForwardKeyEvent の記録を足す」（2026-12-20）
- 登録の表示: 「語をプリエディット、読みとプロンプトを上の1行 (Recommended) — プリエディット＝組み立て中の語（今打っている区切りに下線、カーソル付き）、候補の上の1行＝「読み 登録 」。fcitx5 版がアプリにプリエディットが無いときに使う並びと同じ。登録中の下線とカーソルがアプリの中で見える」（2026-12-20）
- 設定の範囲: 「fcitx5 版の8項目すべて (Recommended) — 辞書の場所2つ・変換キー・SandS・sticky shift のキー・ヒントキー・選択キー・候補の並び。名前と既定値は fcitx5 版・Windows 版と同じ。Windows 版も8項目すべてを持つ前例がある」（2026-12-20）
- 設定の効く時期: 「次にフォーカスしたときから (Recommended) — エンジンがフォーカスを得るたびに設定ファイルが変わっていれば読み直す。再起動は要らず、作りも軽い。打っている途中の窓は、次に切り替えたときから」（2026-12-20）
- 辞書の場所の効く時期: 「エンジンの再起動から (Recommended) — 辞書の場所2つだけは ibus restart の後に効く。キーの設定は次のフォーカスから。辞書の場所を変えるのはまれで、開き直しの並行の危険を避けられる。手順書と usage に書く」（2026-12-20）
- 知らせる範囲: 「fcitx5 版と同じ範囲 (Recommended) — マスター辞書が無い・開けない、ユーザー辞書を開けない（fcitx5 と同時に動かしたときを含む）、設定の誤り（受け付けない選択キー・キーの書き方など）。同じ知らせは状態が変わるまで1回」（2026-12-20）
- 通知の代わり: 「候補の上の1行にも出す (Recommended) — 通知に加えて、最初の打鍵のときに候補の上の1行（補助の文字）に短い知らせを出す。通知が届かなくてもサイレントにならない。表示は IBus の標準のシグナルなので憲章 III に沿う」（2026-12-20）
- 憲章の改訂: 「M031 に入れる (Recommended) — 上で決めた通知の手段・範囲・代わりを憲章 III の IBus の節に書き、版を MINOR で上げる。承認は milestone の PR のマージで取る（これまでの改訂と同じ）」（2026-12-20）
- E2E の CI: ゲートから外さず、`pytest-xdist` で並列にする（2026-12-19、M029 から続く）。e2e-ibus はフル辞書（SKK-JISYO.L、SHA 固定、CI でキャッシュ）を使う（M030）。
- E2E の安全: `CLAUDE.md` の「E2E の安全」と同じ（テストごとに自前の dbus-daemon と ibus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし、`dbus-run-session` と `ibus-daemon --replace` は使わない）。通知の観測は隔離したバスの上の偽のサーバーで行う。
- 手確認の環境: M029・M030 と同じ GNOME と IBus の NixOS の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）。手で打つコマンドは短くし、作者に返してもらう記録の形（外す手順の3項・入れる前の2項を別の欄）を先に渡す（LESSONS 029・030）。
- libsekka: 要る C ABI は v0.19.0 にそろっている（inspect）。足すときは足すだけ（既存の関数の形は変えない）。
- build: コーダーにはコミットさせず、試しのファイルを作業ツリーに残させない（LESSONS 030）。
- 統合: `gsd-path/M031` から `master` への PR（integration: pull-request）。

## Current state (brownfield only)

- **What exists**: ibus-sekka 0.1.0（zbus 5 で IBus の DBus を直接話す Rust のエンジン、libsekka v0.19.0 を rlib でリンク）は M030 までで変換・候補表・ページ・ラベル・リアルタイムガイド・Ctrl-X・プリエディットの下線まで。キーの押しと離しはどちらも libsekka に渡している。`engine::configure` はヒント `;` と選択キー `asdfjkl` だけを固定で当て、SandS と sticky key は off、変換キーは libsekka の既定の Ctrl+j。`PAGE_SIZE` と候補の向きは定数。設定の読み込み・`ForwardKeyEvent`・通知のコードは無い。Ctrl-R で libsekka の登録は始まるが、読み・プロンプト・区切りは読まれず表示されない。辞書を開けないときは標準エラーに出すだけ。M031 に要る C ABI（`sekka_context_set_sands`・`set_sticky_key`・`set_trigger_keys`・`sekka_key_from_string`・`set_release_forward_as_text`・`is_registering`・`get_registration_reading`・`get_registration_prompt`・`get_registration_segment_start`）はすべてあるが、ibus-sekka は1つも包んでいない。ユーザー辞書は fcitx5 版と同じ `fcitx5/sekka/user-dict.db`。手本: fcitx5 版の `fcitx5-sekka/src/sekka.cpp`（登録の表示・SandS の送り返し・`notifyDictionaryErrors`・`reloadConfig`）、Windows 版の `windows-sekka/config`（8項目の JSON、`sekka_key_from_string` での検証）。e2e-ibus のハーネスは隔離した `XDG_CONFIG_HOME`・セッションバス・`--config=disable`・`GSETTINGS_BACKEND=memory` で、`ForwardKeyEvent` と通知は記録しない。fcitx5 版の E2E の偽の通知のサーバー（`e2e/test_dict_error_notification.py`）は写して使う（e2e-ibus は e2e/ から import しない）。
- **Must not break**: M029・M030 の打鍵・変換・確定・候補・ページ・ラベル・ガイド・Ctrl-X・素通し・フォーカス・reset・下線の E2E、fcitx5 版と Windows 版と libsekka の既存のジョブ。
- **Doc-vs-code rulings**: inspect の文書の監査は 157 件すべて verified で、stale・NEEDS-USER は無い（新しい裁定なし）。M030 の accept-drift 10〜12 はそのまま。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- アプリによっては IBus がキーの離しを渡さず、SandS が働かない（ROADMAP）
- 設定に GSettings を選ぶと、スキーマのインストールが Nix と相性が悪い（ROADMAP。隔離したハーネスは `GSETTINGS_BACKEND=memory`・`--config=disable`）
- `ForwardKeyEvent` がアプリやデスクトップによって届き方が違う（GNOME の Wayland・X11・端末）
- エンジンは IBus のバスにつながっていて、通知はセッションバスに送る。2つ目の接続と、通知のサーバーが無いときに打鍵を止めない仕組みが要る
- 選択キーと候補の並びを設定にすると、M030 の定数（`PAGE_SIZE`・向き）とその単体テストを作り変える

## Open questions

- [RESEARCH] 設定の置き場所と形式（設定ファイルか GSettings か、パス、書式）と、次のフォーカスでの読み直しの仕方（ROADMAP の問い）
- [RESEARCH] エラーの通知の手段（`org.freedesktop.Notifications` をエンジンからどう送るか、セッションバスへの接続、サーバーが無いときの時間切れ）（ROADMAP の問い）
- [RESEARCH] `ForwardKeyEvent` の引数（keyval・keycode・state）と、ibus-daemon・クライアントでの届き方。隔離したハーネスでそれを観測する方法
- [RESEARCH] 登録中の表示（語のプリエディットの区切りの下線とカーソル、候補の上の1行）を IBusText の属性でどう作るか。登録中の候補表

## Corrections

<!-- Verbatim user corrections from playback and later phases. Append-only. -->
