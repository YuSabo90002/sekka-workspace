# Intent — fcitx5-sekka M013

Lane: quick   <!-- libsekka（Enter・ページ送り・ラベルでの確定・C ABI・版）と fcitx5-sekka（設定2つ・ラベルの表示・並び・E2E・README・版）の2つの task が1つの wave に収まる（M010・M012 と同じ形）。RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: キー入力（fcitx5 の候補ウィンドウ・プリエディット・アプリに確定する文字列）, fcitx5 の設定画面（`SelectionKeys`・`CandidateLayout`）, README（日本語・英語）

## Summary

候補ウィンドウ（選び直し）を SKK に近い操作にする。選び直し中の Enter は候補を確定して改行する（今は決めて閉じるだけで改行しない）。候補にラベルを付け、中段（既定 `a s d f j k l`）か数字（`1 2 … 9 0`）のキーでその候補を確定できるようにする。変換キー（既定 Ctrl-J）と Ctrl-N は次のページ、Ctrl-P は前のページへ送る「ページ送りの UI」にし、1ページの件数は選ぶキーの数にする。候補の並びを縦（既定）と横から選べるようにする。両サブツリーの版を 0.10.0 にそろえる。

## Problem

- 選び直し中（`Kanji` Ctrl-J Ctrl-J で候補ウィンドウを開いた後）の Enter・Ctrl-M は、選んでいる候補に決めてウィンドウを閉じるだけで、改行が入らない（`libsekka/src/capi.rs` の `handle_selecting_key` が `confirm` を呼ぶ）。第1候補の表示中の Enter は確定して改行する（`e2e/test_key_operations.py` の `test_確定表示状態の非文字キーはコミットに続けて転送される`）ので、状態によって Enter の意味が違う。ユーザーの言葉: 「変換候補表示中にEnterを押したら改行とならず変換結果の決定になってしまっているので改行を挿入すべき」。
- 候補ウィンドウの候補は、変換キー・Ctrl-N・Ctrl-P で1つずつしか動けず、ラベルも無い（README「数字キーによる番号選択は本家に無いため実装していない」、`fcitx5-sekka/src/sekkacandidatelist.cpp` は1ページ10件・縦固定）。ユーザーの言葉: 「変換候補表示中をSKK同様その1.数字またはアルファベット(既定キーボード中段)で候補選択できるようにする。その2.Ctrl+Jは変換候補をページ送りする。その3.変換候補を横にもできるようにする。」
- ddskk は候補を7つずつ出し、`skk-henkan-show-candidates-keys`（既定 `a s d f j k l`）で選び、SPC で次・`x`（と `C-p`）で前の候補群へ移る（https://ddskk.readthedocs.io/ja/latest/06_apps.html、05_basic.html）。本家 Sekka には番号選択が無いが、v1.2 以降は本家準拠でなく良い方を選ぶ方針。

## Users

開発者本人（yuta、単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者。SKK の操作に慣れた日本語話者。

## Success criteria

1. Enter: 選び直し中（候補ウィンドウの表示中）の Enter・Ctrl-M は、選んでいる候補を確定し（学習は今の確定と同じ）、Enter をアプリに渡す（改行が入る）。`Kanji` Ctrl-J Ctrl-J Enter は第1候補の確定と改行になる。第1候補の表示中の Enter（確定と改行）、ローマ字の入力中の Enter、単語登録中の Enter（登録を終える）は今と同じ。
2. 選ぶキー: 設定「候補を選ぶキー」（`SelectionKeys`）で中段（`a s d f j k l`、既定）と数字（`1 2 3 4 5 6 7 8 9 0`）を選べる。候補ウィンドウの各候補にそのキーのラベルが付き、修飾の無いそのキー（小文字の英字・数字）を押すと、表示中のページのその位置の候補を確定する（改行は入らない、学習は今の確定と同じ）。候補の無い位置のラベルのキーは消費して何もしない。候補ウィンドウの外（ローマ字の入力中・第1候補の表示中）と、ラベルに使っていないキー（中段のときの数字やほかの英字、数字のときの英字、大文字）の動きは今と同じ（選んでいる候補を確定して次のローマ字にする、など）。
3. ページ送り: 1ページの件数は選ぶキーの数（中段 7、数字 10）。候補ウィンドウを開いたときは1ページ目の先頭を選ぶ。変換キー（`TriggerKey`、既定 Ctrl-J）と Ctrl-N は次のページへ、Ctrl-P は前のページへ移り、移った先のページの先頭を選ぶ。最後のページの次は最初のページ、最初のページの前は最後のページ。1ページしかないときは同じページの先頭を選ぶ。Esc・Ctrl-G（選び直しを始める前の候補に戻る）、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R、Space、`q` の動きは今と同じ。ヒントで絞り込んだ候補（M012）は絞り込んだ候補をページに分ける。
4. 並び: 設定「候補の並び」（`CandidateLayout`）で縦（既定、今と同じ）と横を選べ、候補ウィンドウがその並びで出る（fcitx5 の標準の候補リストの `layoutHint`）。`SelectionKeys` と `CandidateLayout` は fcitx5 を再起動せずに、次に開く候補ウィンドウから効く。
5. README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` の選び直しのキーの表と本文が SC1〜SC3 の動きに合い（数字キーの番号選択が無いという記述、Ctrl-J で次候補・Ctrl-N/Ctrl-P で1つずつという記述を直す）、設定の表に `SelectionKeys`・`CandidateLayout` の行がある。日英は同じ内容。
6. 版: libsekka は `libsekka/Cargo.toml` の `[package]` が `version = "0.10.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項が `version = "0.10.0"`（lock の変化は `sekka` の版の1行だけ）。cinstall の後 `pkg-config --modversion sekka` が `0.10.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.10.0` の SONAME が `libsekka.so.0.10`。fcitx5-sekka は `project(fcitx5-sekka VERSION 0.10.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.10.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.10.0)`、metainfo の `<releases>` の先頭に `<release version="0.10.0" date="<land した日>"/>` が1行増え、既存の `<release>` 行は1文字も変わらない。install した `sekka.so` の `NEEDED` に `libsekka.so.0.10` があり、`libsekka.so.0.9` は無い。
7. project Verify（M012 と同じコマンド）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、置き換えた動き（選び直し中の変換キー・Ctrl-N・Ctrl-P の1つずつの移動、選び直し中の Enter・Ctrl-M が決めて閉じるだけであること、ラベルの無い1ページ10件の候補ウィンドウ）を確かめている所と、`e2e/test_config_trigger_key.py` の設定キーの期待の集合に `SelectionKeys`・`CandidateLayout` を足す所だけ。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC3 | boundary | criterion SC3 | 1ページしかないときの次・前のページは同じページの先頭を選ぶ。最後の次は最初、最初の前は最後 |
| E2 | SC2 | empty | criterion SC2 | 最後のページで候補の無い位置のラベルのキーは消費して何もしない |
| E3 | SC2 | encoding | criterion SC2 | 大文字（Shift・SandS・sticky shift で大文字になった `A`）はラベルとして扱わず今と同じ |
| E4 | SC2 | adjacency | criterion SC2 | 中段のときの数字・数字のときの英字は今と同じ（選んでいる候補を確定して次のローマ字） |
| E5 | SC1 | idempotency | criterion SC1 | ラベルや Enter で確定した語はすぐアプリへ送るので、その後の Ctrl-J で選び直せない（今の「決めて閉じる」とは違う）。SC1・SC2 の「確定」がこれを指す |
| E6 | SC2 | adjacency | criterion SC2 | 単語登録の中の候補ウィンドウでもラベルのキーが使え、選んだ候補が登録する単語に入る。単語登録中の Enter は今と同じで登録を終える（SC1） |
| E7 | SC3 | ordering | criterion SC3 | ページを移った後の Esc・Ctrl-G は選び直しを始める前の候補に戻る（今と同じ） |
| E8 | SC3 | adjacency | criterion SC3 | ヒントで絞り込んだ候補は絞り込んだ候補をページに分ける |
| E9 | SC4 | concurrency | criterion SC4 | 候補ウィンドウを開いている間に設定を変えたら、次に開く候補ウィンドウから効く |
| E10 | SC6 | boundary | criterion SC6 | 版はちょうど `0.10.0`、SONAME はちょうど `libsekka.so.0.10`、下限は `>=0.10.0` |
| E11 | SC5 | none | dismissed | 文書の記述の有無だけで、境界になる値が無い |
| E12 | SC7 | none | dismissed | コマンドの合否と期待値の差分だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC2 | 候補ウィンドウの外の英字・数字・Ctrl-N・Ctrl-P・Enter の動きを変えること | criterion SC2 | SC1〜SC3 の「今と同じ」も同じ禁止を受ける |
| N2 | SC2 | fcitx5-sekka 側で候補を並べ替えたり、どの候補を選ぶかを決めたりすること（憲章 III） | judgment | ラベルのキーから候補を決める処理とページの位置が libsekka にあり、fcitx5-sekka は libsekka の候補・選択位置をそのまま写しているか |
| N3 | SC4 | fcitx5 の標準の候補リストを迂回して独自に描くこと（憲章 III「テーマ機構を迂回する独自描画を行ってはならない」） | judgment | 並びとラベルが `CandidateList` の `layoutHint`・ラベルで出ているか |
| N4 | SC7 | 置き換えた動き以外のテストの期待値を緩める・xfail・skip・`#[allow]` を足して通すこと | judgment | 変えたテストの期待値がどれも SC7 の置き換えた動きか設定キーの集合の追加だけか |
| N5 | SC7 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N6 | SC6 | milestone の中で公開リポジトリへ push・タグを付けること、origin の `mirror/*` を動かすこと | judgment | task の記録・コマンドに `--push`・公開リモートへの push・`mirror/*` の push が無いか |
| N8 | SC1 | 選び直し中の Enter で、確定する前に改行だけを送って選んでいた候補を黙って捨てること | criterion SC1 | SC1 は候補を確定してから Enter を渡すと定める |
| N9 | SC3 | ページを移る操作で、候補を黙って確定したりアプリへ送ったりすること | criterion SC3 | SC3 のページ送りは選ぶ位置を動かすだけで、確定は SC1・SC2 のキーだけ |
| N7 | SC5 | README が実装に無い動き（前のページ専用の別キー、両方のキーの同時使用など）を書くこと | judgment | README の記述が SC1〜SC4 と E2E で確かめた動きだけか、日英が同じか |

裁定（2026-11-29）: 「1: a 2: Ctrl-Pは前ページに戻す用に変更する。基本的にページ送りを使うUIとする。 3: a 4: a 5: a」「2: a  Ctrl-N: a」「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」。1 は訂正後の「1.変換候補表示中にEnterを押したら改行とならず変換結果の決定になってしまっているので改行を挿入すべきという意味」に対する a。N7〜N9 は gate のために足した行（提示のうえ承認で確定）。

## Scope: in

- libsekka: 選び直し中の Enter・Ctrl-M の確定と転送（SC1）、選ぶキーの設定とラベルのキーでの確定（SC2）、ページ単位の次・前（SC3）、それを渡す C ABI、単体テスト、版 0.10.0（SC6）。
- fcitx5-sekka: 設定 `SelectionKeys`・`CandidateLayout`（SC2・SC4）、候補ウィンドウのラベル・1ページの件数・並び（SC2〜SC4）、GoogleTest、`e2e/` の E2E、置き換えた動きを確かめていた既存テストの書き換え（SC7）、README 日英（SC5）、版 0.10.0（SC6）。

## Scope: out (vetoes)

- 前のページへ戻る専用の別キー（ddskk の `x` など） — 「2: Ctrl-Pは前ページに戻す用に変更する」。
- 選び直し中に1つずつ動くキー — 「Ctrl-N: a」「基本的にページ送りを使うUIとする」。
- 中段と数字の両方を同時に使えるようにすること — 「2: a」（設定でどちらか）。
- fcitx5 全体の「縦の候補リスト」の設定に並びを任せること — 「4: a」。
- 第1候補の表示中・ローマ字の入力中の Enter の変更 — 「1: a」（選び直し中だけを第1候補の表示中と同じにする）。
- 版上げを別の milestone にすること — 「5: a」。
- 公開（`tools/mirror.sh --push`、公開リポジトリへの `v0.10.0` タグ、origin の `mirror/*` の push） — ship と merge の後の手作業。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」（M011）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。README.en.md は README.md と同じ内容。
- 憲章 III: 候補の構築・管理は libsekka。fcitx5-sekka は結果を改変しない。UI は fcitx5 の標準 API（`CandidateList` 等）で出し、テーマ機構を迂回しない。設定は fcitx5 の設定フレームワーク。独自のキー割り当ては文書化する。FFI 規約: 関数名は `sekka_` 接頭辞、パニックは捕捉してエラーコード。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 公開（ship 後の手作業）: `PUBLISHING.md` のとおり libsekka を先に出す。日本語の件名のコミットには `tools/mirror.sh --messages` の英語メッセージが要る。
- Project verify は M012 と同じコマンド（`.project/archive/012-skk-hint-narrowing/plan/PLAN.md`）。`readelf` を grep するところは `LC_ALL=C` を付ける。
- 新しい設定キーは `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（`.project/LESSONS.md`）。SC7 で例外として先に書いた。

## Current state (brownfield only)

- **What exists**: `830e9d6`（M012 取り込み後、公開 v0.9.0 済み）。libsekka 0.9.0 が状態機械・候補構築・選び直し（`context.rs` の `next_candidate`・`prev_candidate`・`confirm`・`cancel`、`capi.rs` の `handle_selecting_key`）を持ち、C ABI 32 関数を出す。fcitx5-sekka 0.9.0 の `SekkaCandidateList`（`sekkacandidatelist.cpp`）は1ページ10件・縦固定・ラベルなし。選び直し中の次候補は `TriggerKey`（既定 Ctrl-J）と Ctrl-N、前候補は Ctrl-P、Enter・Ctrl-M は決めて閉じる（確定は次のキーまで遅延）。第1候補の表示中の Enter は確定してアプリへ転送。テストは cargo test 614、ctest 110/110、tools/tests 60、E2E 337 passed + 1 xfailed（evidence-codebase.md、DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・ガイド・SandS・sticky shift・ヒント・`/`・`>`・数字の変換、候補ウィンドウの外のキーの挙動（M001〜M012）、既存の C ABI の関数のシグネチャ、公開ミラーの手順。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#9・#10（憲章 IV の 5ms・1ms）は M011 の裁定「#9 accept-drift, #10 accept-drift」を保つ。#11・#12 は M012 の裁定「#11 accept-drift, #12 accept-drift approve」で、今回の監査では読み取りのみの `gh` で verified。新しい食い違いは無い。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 置き換えた動きを確かめていた既存テスト（`e2e/test_key_operations.py`・`test_affix_input.py`・`test_hint_narrowing.py`・`test_word_registration.py`・`test_staged_kana_switch.py`・`test_fuzzy_search.py`・`test_backspace_after_conversion.py`・`test_alt_passthrough.py`・`test_config_trigger_key.py` と GoogleTest の `candidate_list_test.cpp` など）が多い。書き換えが置き換えた動きに限られることをレビューで見る（N4）。
- 選び直し中の Enter が転送になると、fcitx5 の `ForwardKey` と確定の順が状態によって違わないかを E2E で確かめる必要がある（第1候補の表示中の既存の経路と同じにする）。

## Open questions

- none

## Corrections
