# Intent — sekka-fcitx5 M030 ibus-candidates-and-editing

<!-- Written by /gsd-path-define (milestone + brownfield mode). Derived from
     .project/ROADMAP.md entry M030 and .project/CHARTER.md. Constraints and
     vetoes here override everything downstream. -->

Lane: milestone   <!-- ROADMAP の M030 から起こした。Open questions があるので research と decide を通る -->

Review panel: off

Finding skeptics: off

Surfaces: IBus が既定のデスクトップのテキストエディタ, IBus の候補ウィンドウ

## Summary

IBus 版（ibus-sekka）で、候補の選択と変換の直しに関わる操作を fcitx5 版と同じ打鍵で使えるようにする。M029 のエンジンは
M030 のキーをすでにすべて libsekka に渡していて、選び直し・文字種の切り替え・Ctrl-X などは libsekka の中では動いているが、
候補の一覧・ページ・ラベル・リアルタイムガイド・確認のプロンプトを IBus に何も送っていないので画面に出ない。M030 は
libsekka の状態を IBus の表示（候補表など）に忠実に写し、隔離した ibus-daemon の E2E で fcitx5 版と同じ期待を確かめ、
IBus が既定のデスクトップで候補ウィンドウを手で確かめる。

## Problem

IBus が既定のデスクトップ（GNOME など）の利用者は、IBus 版で `Kanji` + Ctrl-J → 漢字 と確定まではできる（M029）が、
第2候補以下を見て選ぶこと、選び直し、ヒントでの絞り込み、リアルタイムガイド、辞書の項目の削除ができない。キーは
libsekka に届いて状態が変わるのに何も見えないので、押したキーの結果が分からない。

## Users

IBus が既定のデスクトップで Sekka を使いたい日本語話者。fcitx5 版を使っている作者自身が、IBus だけの環境（GNOME の
仮想環境）で fcitx5 版と同じ打鍵で使えることを確かめる。

## Success criteria

1. 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・
   文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる（候補表の中身・ページ・ラベル、プリエディット、
   確定の文字、確認のプロンプトの文）。
2. 隔離した ibus-daemon の E2E で、リアルタイムガイドが打鍵のたびに Ctrl-J で出る第1候補を示し、子音の打ちかけでは前の
   ガイドを保ち、約 0.4 秒止まると切り替わる。
3. IBus が既定のデスクトップの候補ウィンドウに、libsekka の今のページの候補がラベル付きで出て、ページ送りで次のページに
   変わる。
4. IBus が既定のデスクトップのテキストエディタで、ラベルのキーで選んだ候補が確定し、リアルタイムガイドと Ctrl-X の確認の
   プロンプトが見える。
5. ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | held-out | 最初のページで前のページへ・最後のページで次のページへ送ったときの結果（ページ・候補・ラベル）が fcitx5 版の E2E と同じ。E2E のテストで縛る |
| E2 | SC1 | empty | held-out | 候補の無い状態（変換していない・確定した・取消した直後）では候補表を出さない（隠す）。候補が1つだけのときも候補表の形は fcitx5 版と同じ。E2E のテストで縛る |
| E3 | SC1 | ordering | held-out | 候補表に送るのは libsekka の今のページだけで、候補の順とラベルは libsekka の返す順のまま（ibus-sekka で並べ替え・絞り込みをしない）。E2E のテストで縛る（裁定「libsekka の今のページだけ」） |
| E4 | SC1 | encoding | held-out | 候補・ラベル・プロンプトの文は libsekka の返す UTF-8 をそのまま IBusText にする。送り仮名付きの Ctrl-X のプロンプト（`削除 感じ（かん*）を…`）が fcitx5 版と同じ文になる。E2E のテストで縛る |
| E5 | SC2 | boundary | held-out | 子音の打ちかけで止まったとき、約 0.4 秒より前には切り替えず、その後（目安 0.4〜1.0 秒の間）に切り替わる。時間の幅は E2E のテストに書く |
| E6 | SC2 | concurrency | held-out | 切り替えの時計が鳴る前に確定・取消・フォーカスの喪失・reset・次の打鍵があったときは、古いガイドを送らない（遅れて届いた古い表示で上書きしない）。E2E のテストで縛る |
| E7 | SC3 | boundary | held-out | 候補が複数ページになる語で、最初のページと、ページ送りで次のページへ変わった後の候補とラベルの見え方を確かめる。検証役は手で確かめる環境に届かないので、作者が手確認の手順書（GNOME と IBus の NixOS の仮想環境）の記録欄に書いた結果と PR のコメントを証拠にする（M029 の E9 と同じ形） |
| E8 | SC4 | boundary | held-out | 最初のラベル（`a`）と最後のラベル（`l`）のキーで選んだ候補がテキストエディタに確定し、ガイドと Ctrl-X のプロンプトが見えることを、E7 と同じく作者の手確認の記録で確かめる |
| E9 | SC5 | none | dismissed | CI の結論（緑か赤か）だけでデータの形が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 候補・ガイド・プロンプト・打鍵の中身をログに出すこと | judgment | ibus-sekka の `eprintln!` などのログの出力に、候補・ガイド・プロンプト・プリエディット・確定の文が入らない（憲章 I、fcitx5 版の FCITX_DEBUG と同じ方針）。レビューはログの出力の箇所を読む |
| N2 | SC1 | ibus-sekka が候補を並べ替え・絞り込み・作り変えること | judgment | 憲章 III「libsekka の結果を忠実に表示」。候補表・ラベル・ページは libsekka の返すものだけから作る |
| N3 | SC2 | ガイドの時計が文を確定したり、キーを食べたり、プリエディットを変えたりすること | judgment | ガイドは表示だけ。時計が起こす処理は表示の更新（ガイドを出す・切り替える）に限る |
| N4 | SC3 | 手確認の手順が作者の実デスクトップの入力メソッドの設定を書き換えること | judgment | M029 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ |
| N5 | SC4 | ガイドや確認のプロンプトの文がテキストエディタの文書に確定されること | judgment | ガイドとプロンプトは表示だけで、`CommitText` に入るのは libsekka が確定した文だけ |
| N6 | SC5 | none | dismissed | CI の結論だけで、人に直接触れる中身が無い |

## Scope: in

- 候補: `IBusLookupTable` に libsekka の今のページの候補・ラベルを写し、ページ送りとラベルのキーで選ぶ（ページの正は libsekka）
- 選び直し（Ctrl-U・Ctrl-I・Ctrl-K の段を含む）・文字種の切り替え（Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）・取消（Ctrl-G・Esc）の表示
- ヒントによる候補の絞り込み（変換した後のヒントを含む）。ヒントのキー `;` と選択キー `asdfjkl` は fcitx5 版の既定に固定する（設定は M031）
- リアルタイムガイド（常に出す。子音の打ちかけで保ち、約 0.4 秒止まると切り替える）を IBus の表示に写す。時間で切り替えるための時計をエンジンに持つ
- 辞書の項目の削除（Ctrl-X とラベルのキー、確認つき）のプロンプトの表示
- E2E: 上の操作を fcitx5 版の E2E と同じ期待で足す（並列のまま）。e2e-ibus で SKK-JISYO.L 由来のフル辞書を使う（SHA 固定、CI でキャッシュ）
- 手確認の手順書（`ibus-sekka/docs/manual-check.md`）に候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X の行を足す。Ctrl-R は M031 まで使わないと書く
- 文書の監査の fix-doc（Current state の Doc-vs-code rulings の 13 件）

## Scope: out (vetoes)

- 単語登録・SandS・sticky shift・設定・エラーの通知（M031）
- 配布と公開（M032）
- パネルでのマウスの操作（候補のクリック・ページ送りのボタン・カーソルの上下） — 「入れない (Recommended) — M030 の目標は「fcitx5 版と同じ打鍵」。キー操作の一致に絞り、クリックは今のまま何も起きない」（2026-12-20）
- Ctrl-R の単語登録のプロンプトの表示 — 「M031 まで既知の制限として記す (Recommended) — M031 がすぐ後で、公開（M032）もその後。手順書に「Ctrl-R は M031 まで使わない」と書くだけで、範囲は変えない」（2026-12-20）
- fcitx5 版の E2E の並列化と、既存の `e2e/conftest.py` の変更（「fcitxのE2Eの修正は別の機会に」、2026-12-19）
- Linux の fcitx5 版と Windows 版の挙動・E2E を壊すこと — CHARTER の veto
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — CHARTER の veto
- 変換の処理を IBus 側に複製すること（要る判断は libsekka へ移す） — CHARTER の veto
- E2E や試作で実デスクトップの IBus・fcitx5 の設定に触れること — CHARTER の veto

## Constraints

- 置き場所: `ibus-sekka/`（エンジン）・`e2e-ibus/`（E2E）。公開ミラーは M032。
- 言語: `ibus-sekka/` のコードコメントは英語、`e2e-ibus/`・文書・モノレポのコミットは日本語。
- ヒントのキーと選択キー: 「fcitx5 版の既定に固定 (Recommended) — ヒント `;`、選択キー `asdfjkl` を ibus-sekka が起動時に設定。M030 の「fcitx5 版と同じ打鍵」がそのまま成り立ち、M031 の設定で変えられるようになる」（2026-12-20）
- E2E の辞書: 「フル辞書を入れる (Recommended) — fcitx5 版と同じ SKK-JISYO.L（SHA 固定、CI でキャッシュ）を e2e-ibus にも使う。「fcitx5 版と同じ期待」をそのまま持ち込める。CI が少し遅くなる」（2026-12-20）
- 候補表: 「libsekka の今のページだけ (Recommended) — ページとラベルの正は libsekka（憲章 III：結果を忠実に表示）。fcitx5 版・Windows 版と同じ形で、ラベルも必ず一致する」（2026-12-20）
- E2E の CI: ゲートから外さず、`pytest-xdist` で並列にする（2026-12-19、M029 から続く）。
- E2E の安全: `CLAUDE.md` の「E2E の安全」と同じ（テストごとに自前の dbus-daemon と ibus-daemon、servicedir なし、専用の HOME/XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし、`dbus-run-session` と `ibus-daemon --replace` は使わない）。
- 手確認の環境: M029 と同じ GNOME と IBus の NixOS の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）。仮想環境はホストのクリップボードが届かないので、手で打つコマンドは短くする（LESSONS 029）。
- libsekka: 要る C ABI は v0.19.0 にそろっている（inspect）。足すときは足すだけ（既存の関数の形は変えない）。
- 統合: `gsd-path/M030` から `master` への PR（integration: pull-request）。

## Current state (brownfield only)

- **What exists**: ibus-sekka 0.1.0（zbus 5 で IBus の DBus を直接話す Rust のエンジン、libsekka を rlib でリンク）は M029 の歩く骨組みで、打鍵・Ctrl-J の変換・確定・素通し・フォーカス・reset・プリエディットの下線まで。M030 のキー（Ctrl-U/I/K/L/E、Esc、Ctrl-G、ラベル、Ctrl-N/P、Ctrl-X、`;`）はすでに libsekka に渡している（`ibus-sekka/src/engine.rs:115-128`）が、候補表・補助の文字・時計は無く、`CandidateClicked`・ページ・カーソルのメソッドは空。ヒントのキーは libsekka の既定の 0（off）。e2e-ibus（60 件）は候補表と補助の文字を観測できず、ibus-daemon は `--panel=disable`。CI の e2e-ibus は Arch の rust を使う（固定の 1.100.1 ではない）。M030 に要る C ABI は揃っていて、`windows-sekka/server/src/session.rs` が最も近い Rust の手本、ガイドの時計は `fcitx5-sekka/src/sekka.cpp:303-349` が手本。
- **Must not break**: M029 の打鍵・変換・確定・素通し・フォーカス・reset・下線の E2E（60 件）、fcitx5 版と Windows 版と libsekka の既存のジョブ。
- **Doc-vs-code rulings**: 文書の監査の stale と NEEDS-USER への裁定（DOCS-AUDIT の User rulings と同じ）:
  - 1〜9・13〜16（`CLAUDE.md` の英語コメントの規則に ibus-sekka、release-notes の README 参照×2、usage の Ctrl-X の送り仮名の例×4、IBus の手順書の 2026-12-20 の記録と PR #62×4、Windows の settings.md の CI artifact×2）: fix-doc — 「すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む）」
  - 10〜12（Windows の手順書の SEL-1〜5・ICON-1〜4・前提の記録 A1〜A6・A8・A9 の空欄）: accept-drift — 「accept-drift — その版の確認は済んでいる（または記録しないことにした）ので、空欄のままでよい。今後の監査でも出さない」
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- IBus の候補ウィンドウ（パネル）がデスクトップごとに違い、ラベルやガイドの見え方が揃わない
- リアルタイムガイドの時間で切り替える表示を、IBus のエンジンから時計で起こす仕組みが要る（今のエンジンはメソッドの呼び出しの中でしか信号を送らない）
- ibus-daemon が候補表・補助の文字を、それを受けると申告した（capabilities）クライアントにしか送らないなら、E2E のハーネスの作り直しが要る
- フル辞書を e2e-ibus の CI に入れると、CI の時間が延びる

## Open questions

- [RESEARCH] リアルタイムガイドと Ctrl-X のプロンプトを、IBus のどの表示（auxiliary text・プリエディット・候補表の上）に写すか（ROADMAP の問い）
- [RESEARCH] ibus-daemon は候補表（`UpdateLookupTable`）と補助の文字（`UpdateAuxiliaryText`）を、クライアントの capabilities に応じてどう転送するか。隔離したハーネスでそれを観測する方法
- [RESEARCH] zbus のエンジンで、メソッドの呼び出しの外から時計で信号を送る形（async のタイマー、Mutex の扱い）と、E6（古い表示を送らない）の守り方
- [RESEARCH] IBusLookupTable の直列化の形（ページの大きさ・カーソル・ラベル・向き）と、libsekka のページを写すときの値

## Corrections

<!-- Verbatim user corrections from playback and later phases. Append-only. -->
