# Intent — fcitx5-sekka M012

Lane: quick   <!-- libsekka（ヒントの分割・ぴったり一致の引き・絞り込み・C ABI・版）と fcitx5-sekka（設定・E2E・README・版）の2つの task が1つの wave に収まる（M010 と同じ形）。RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: キー入力（fcitx5 の入力欄のプリエディット・候補ウィンドウ・ガイド）, fcitx5 の設定画面（`HintKey`）, README（日本語・英語）

## Summary

SKK（ddskk の skk-hint）にある「ヒントによる候補の絞り込み」を Sekka に入れる（fcitx5-sekka issue #3「検索候補絞り込み機能」）。変換したい読みのローマ字の後にヒントのキー（既定 `;`）と別の読みを打って Ctrl-J を押すと、本体の読みの候補のうち、ヒントの読みの候補に含まれる字を1文字でも持つものだけが残る（`Kandou;aida` → 間道、`Wa;heiwa` → 和）。ヒントのキーは新しい設定項目 `HintKey` で変えられ、sticky shift のキーと重なったときは sticky shift を優先する。新しい C ABI の関数が増えるので、両サブツリーの版を 0.9.0 にそろえる。

## Problem

- 候補が多い読み（「かんどう」= 感動・勘当・完動・間道・官道・貫道、単漢字の「わ」= 輪・環・話・和…）では、目当ての候補まで Ctrl-J を何度も押す必要がある。Sekka には候補を絞る手段が無い（evidence-codebase.md「絞り込みの機能はまだ無い」、issue #3 は本文が空）。
- SKK ではヒント変換（`skk-hint.el`、`skk-hint-start-char` の既定 `;`）で絞り込める。ddskk の文書は、sticky shift の既定も `;` なので「どちらかを別のキーに割り当てる必要があります」と書く（https://ddskk.readthedocs.io/ja/latest/06_apps.html）。本家 Sekka（kiyoka/sekka）にこの機能は無い（コード検索で見つからない）が、本家の sticky shift は `;`。
- 今の Sekka で設定できるキーは `TriggerKey` と `StickyShiftKey` だけで、汎用のキー割り当ての仕組みは無い（`fcitx5-sekka/src/sekkaconfig.h`）。sticky shift を `;` にすると `kandou;aida` は `kandouAida`（途中の大文字は送り仮名）になるので、同じキーでは両立しない。

## Users

開発者本人（yuta、単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者。SKK の操作に慣れた日本語話者。

## Success criteria

1. キー入力: `HintKey` が `;`（既定）で sticky shift が無効のとき、隔離した fcitx5 でフル辞書を使い、`Kandou;aida` + Ctrl-J の第1候補は「間道」、`Wa;heiwa` + Ctrl-J の第1候補は「和」になる。選び直しで出る候補は、本体の読み（`Kandou` → かんどう）の候補のうち、ヒントの読み（`aida` → あいだ）の、読みがぴったり一致する見出しの候補（マスター辞書とユーザー辞書。あいまい検索は使わない）のどれかに含まれる字（かなを含むすべての字）を1文字でも持つものだけで、並びは `Kandou` + Ctrl-J の候補の順のまま、新しい候補は加わらない。区切りは最初の `HintKey` で分け、ヒントのローマ字は大文字と小文字を区別しない（`Kandou;Aida` は `Kandou;aida` と同じ）。選び直しの中の Ctrl-J・Ctrl-N・Ctrl-P は絞り込んだ候補の中で動き、Esc・Ctrl-G は絞り込んだ第1候補に戻る。
2. 絞り込みの結果が0件のとき（ヒントの候補はあるが重なる字が無い、ヒントの読みの見出しが辞書に無い、ヒントが空、ヒントのローマ字が打ちかけ、ヒントにもう1つ区切りがある、のどれでも）、`Kandou;…` + Ctrl-J の候補は `Kandou` + Ctrl-J の候補と同じになる（`Kandou;` + Ctrl-J、`Kandou;aid` + Ctrl-J、`Kandou;ai;da` + Ctrl-J を含む）。
3. 絞り込みは、先頭が大文字で送り仮名の無い変換で、本体の読みにかなが1文字以上あるときだけ働く。先頭が小文字（`kandou;aida` + Ctrl-J）、送り仮名あり（`OkonaU;aida`・`kanJi;aida` + Ctrl-J）、数字で始まる（`12;34` + Ctrl-J）、本体の読みにかなが無い（`K;aida` + Ctrl-J）入力の結果（プリエディット・第1候補・候補・確定する文字列）は、`HintKey` を空にしたときの結果と同じである（`;` はこれまでどおりの文字）。
4. 表示と読み: 打っている途中のプリエディットには打ったとおり `Kandou;aida` が出る。Ctrl-J を押した後30秒のガイドには絞り込んだ後の第1候補が `[間道]` の形で出る。絞り込んだ候補を確定したときの学習、選び直し中の Ctrl-R の単語登録の読み、Ctrl-J 直後の Ctrl-U・Ctrl-I・Ctrl-K の切り替えは本体の読み「かんどう」だけを使い、ヒントの読み（「あいだ」）や、つながった読み（「かんどうあいだ」）はユーザー辞書に入らない。選び直し中の Ctrl-L（半角英字）は `Kandou;aida` を出し、選び直し中の BackSpace は候補ウィンドウを閉じてローマ字 `Kandou;aid` に戻す（今の規則どおり最後の1文字を消す）。
5. 設定: fcitx5 の設定画面（`fcitx5-configtool`、設定ファイルでは `HintKey`）に「ヒントのキー」が増え、既定は `;`。変えると fcitx5 を再起動せずに次の Ctrl-J から効く（打っている途中で変えたときは、Ctrl-J を押したときの設定を使う）。空、または選べないキー（英字・数字・空白・`-`・`/`・`>`、0x21〜0x7E の外）のときは絞り込みは働かず、SC3 の「`HintKey` を空にしたときの結果」と同じになる。`HintKey` が `StickyShiftKey` と同じキーのときは sticky shift を優先し、絞り込みは働かない（`;kanji` + Ctrl-J は `Kanji` + Ctrl-J と同じ「漢字」）。libsekka の C ABI にヒントのキーを渡す新しい関数（`sekka_` 接頭辞）が増え、`sekka_context_set_key_options` の引数と動きは変わらない。
6. README: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に、ヒントの打ち方（`Kandou;aida` + Ctrl-J → 間道 の例）、残る候補の規則、0件のときの扱い、働く範囲（SC3）、設定の `HintKey`（既定 `;`、選べないキー）、`StickyShiftKey` と同じキーのときは sticky shift を優先することが書かれ、設定項目の表に `HintKey` の行がある。日英は同じ内容（憲章）。
7. 版: libsekka は `libsekka/Cargo.toml` の `[package]` が `version = "0.9.0"`、`libsekka/Cargo.lock` の `name = "sekka"` の項が `version = "0.9.0"`（lock の変化は `sekka` の版の1行だけ）。cinstall の後 `pkg-config --modversion sekka` が `0.9.0`、`$SEKKA_PREFIX/lib/libsekka.so.0.9.0` の SONAME が `libsekka.so.0.9`。fcitx5-sekka は `project(fcitx5-sekka VERSION 0.9.0 LANGUAGES CXX)`・`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.9.0`（行の形は変えない）・`pkg_check_modules(SEKKA REQUIRED IMPORTED_TARGET sekka>=0.9.0)`、metainfo の `<releases>` の先頭に `<release version="0.9.0" date="<land した日>"/>` が1行増え、既存の `<release>` 行は1文字も変わらない。install した `sekka.so` の `NEEDED` に `libsekka.so.0.9` があり、`libsekka.so.0.8` は無い。
8. project Verify（M011 と同じコマンド: tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。既存のテストの期待値は変えない。唯一の例外は `e2e/test_config_trigger_key.py` の設定キーの期待の集合に `HintKey` を足すこと（`.project/LESSONS.md` の M010 の教訓）。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC2 | empty | criterion SC2 | ヒントが空（`Kandou;` + Ctrl-J）は `Kandou` と同じ候補 |
| E2 | SC3 | empty | criterion SC3 | 本体の読みにかなが無い（`K;aida`）は絞り込まず、`HintKey` が空のときと同じ |
| E3 | SC1 | adjacency | criterion SC1 | 区切りが2つ以上（`Kandou;ai;da`）は最初の区切りで分ける。ヒント `ai;da` は見出しが無いので SC2 |
| E4 | SC1 | encoding | criterion SC1 | ヒントのローマ字は大文字と小文字を区別しない（`Kandou;Aida` = `Kandou;aida`） |
| E5 | SC1 | ordering | criterion SC1 | 絞り込んだ候補は `Kandou` + Ctrl-J の候補の順のまま。新しい候補を足さない |
| E6 | SC2 | boundary | criterion SC2 | ヒントのローマ字の打ちかけ（`Kandou;aid`）は見出しが無いので SC2 |
| E7 | SC1 | encoding | criterion SC1 | ヒントの候補は何文字でもすべての字を見る（平和 → 平・和）。かなの字も含む（ddskk の `skk-hint-limit` と同じ） |
| E8 | SC2 | empty | criterion SC2 | ヒントの候補はあるが重なる字が無いときは SC2 |
| E9 | SC2 | empty | criterion SC2 | ヒントの読みの見出しが辞書に無いときは SC2 |
| E10 | SC1 | idempotency | criterion SC1 | 選び直しの Ctrl-J・Ctrl-N・Ctrl-P は絞り込んだ候補の中で動き、Esc・Ctrl-G は絞り込んだ第1候補に戻る |
| E11 | SC4 | boundary | criterion SC4 | 選び直し中の BackSpace はローマ字 `Kandou;aid` に戻す（最後の1文字を消す今の規則） |
| E12 | SC5 | boundary | criterion SC5 | 空・英字・数字・空白・`-`・`/`・`>`・0x21〜0x7E の外は絞り込みが働かない |
| E13 | SC5 | adjacency | criterion SC5 | `HintKey` と `StickyShiftKey` が同じなら sticky shift を優先 |
| E14 | SC5 | concurrency | criterion SC5 | 打っている途中で `HintKey` を変えたら、Ctrl-J を押したときの設定を使う |
| E15 | SC7 | boundary | criterion SC7 | 版はちょうど `0.9.0`、SONAME はちょうど `libsekka.so.0.9`、下限は `>=0.9.0` |
| E16 | SC6 | none | dismissed | 文書の記述の有無だけで、境界になる値が無い |
| E17 | SC8 | none | dismissed | コマンドの合否と期待値の差分だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC3 | ヒントのキーが働かない入力や、sticky shift を `;` にしている利用者の動きを変えること | criterion SC3 | SC5 の sticky shift 優先も同じ禁止を受ける |
| N2 | SC1 | fcitx5-sekka 側で候補を絞ったり並べ替えたりすること（憲章 III「ライブラリ結果を改変する処理をfcitx5-sekka側で行ってはならない」） | judgment | 絞り込みが libsekka の中だけにあり、fcitx5-sekka は libsekka の候補をそのまま写しているか |
| N3 | SC4 | ヒントの読みや、つながった読み（「かんどうあいだ」）を学習・登録でユーザー辞書に入れること | criterion SC4 | |
| N4 | SC8 | テストの期待値を緩める・xfail・skip・`#[allow]` を足して通すこと | judgment | 差分に期待値やマーカーを弱める変更が無いか（SC8 の `HintKey` の例外を除く） |
| N5 | SC8 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N6 | SC7 | milestone の中で公開リポジトリへ push・タグを付けること、origin の `mirror/*` を動かすこと | judgment | task の記録・コマンドに `--push`・公開リモートへの push・`mirror/*` の push が無いか |
| N7 | SC2 | 0件のときに、打った読みを黙って捨てたり、本体の読みと関係の無い候補を出したりすること | criterion SC2 | SC2 は `Kandou` + Ctrl-J と同じ候補を出すと定める |
| N8 | SC5 | `StickyShiftKey` を `;` にしている利用者の sticky shift を、既定の `HintKey` が奪うこと | criterion SC5 | SC5 の「sticky shift を優先」（`;kanji` + Ctrl-J は「漢字」） |
| N9 | SC6 | README が実装に無い動き（送り仮名のヒント・あいまい検索のヒント・区切りキーを隠す表示など）を書くこと | judgment | README の記述が SC1〜SC5 と E2E で確かめた動きだけか、日英が同じか |

裁定（2026-11-29）: 「1: a 2: a 3: a 4: a 5: a」「6: a 7: a 8: a 9: a 10: a 11: a」「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」。N7〜N9 は gate のために足した行で、提示のうえ「#11 accept-drift, #12 accept-drift approve」で承認。

## Scope: in

- libsekka: ヒントの区切りでのローマ字の分割、ヒントの読みのぴったり一致の引き（マスター辞書・ユーザー辞書）、候補の絞り込みと0件のときの扱い、ガイド・学習・登録・切り替え・Ctrl-L・BackSpace の扱い（SC1〜SC4）、ヒントのキーを渡す新しい C ABI 関数と、選べるキーの判定・sticky shift 優先（SC5）、単体テスト。
- fcitx5-sekka: 設定項目 `HintKey`（既定 `;`）を libsekka へ渡す（SC5）、GoogleTest、`e2e/` の E2E（SC1〜SC5）、README 日英（SC6）。
- 両サブツリーの版を 0.9.0 にする（SC7）。

## Scope: out (vetoes)

- キーを自由に割り当て直す汎用の仕組み — 「1: a」（`HintKey` を1つ足す）。後で作るときは `TriggerKey`・`StickyShiftKey`・`HintKey` を取り込む。
- 区切りキーをプリエディットで隠すこと — 「6: a」。
- 送り仮名のある変換でのヒント（ddskk の送り仮名ヒント） — 「5: a」。
- ヒントの読みにあいまい検索を使うこと — 「3: a」。
- 0件のときに単語登録へ入ること、何もしないこと — 「4: a」。
- `sekka_context_set_key_options` の引数を変えること — 「11: a」。
- 版上げを別の milestone にすること — 「10: a」。
- 公開（`tools/mirror.sh --push`、公開リポジトリへの `v0.9.0` タグ、origin の `mirror/*` の push） — M011 と同じく ship と merge の後の手作業。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」（M011）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。README.en.md は README.md と同じ内容。
- 憲章 III: 候補の構築は libsekka。fcitx5-sekka は結果を改変しない。設定は fcitx5 の設定フレームワーク。FFI 規約: 関数名は `sekka_` 接頭辞、パニックは捕捉してエラーコード。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- 公開（ship 後の手作業）: `PUBLISHING.md` のとおり libsekka を先に出す。日本語の件名のコミットには `tools/mirror.sh --messages` の英語メッセージが要る（両サブツリーにまたがるコミットはディレクトリを分ける）。
- Project verify は M011 と同じコマンド（`.project/archive/011-version-0-8-0/plan/PLAN.md`）。`readelf` を grep するところは `LC_ALL=C` を付ける（M011 の review の警告、ホストが `LANG=ja_JP.UTF-8`）。
- ddskk の規則の出典: `skk-hint-limit`（「変換候補 KOUHO を、文字列のリスト HINT の中のどれかの文字が含まれているものに制限する」、https://github.com/skk-dev/ddskk/blob/master/skk-hint.el）。

## Current state (brownfield only)

- **What exists**: `1920540`（M011 取り込み後、公開 v0.8.0 済み）。Rust 1.100.1 の libsekka 0.8.0 が変換の状態機械・ローマ字・候補構築・辞書（mmap のマスター辞書、sled のユーザー辞書、どちらも `lookup(reading)` を持つ）・キー設定（`key_options.rs`、SandS・sticky shift）を持ち、C ABI 31 関数を出す。fcitx5-sekka 0.8.0 は薄い層で、設定は `TriggerKey`・`SandS`・`StickyShiftKey` など5項目。`;` は今、先頭が数字の入力の `NumberPrefixed` の文字の1つ（`conversion.rs` の `classify_input_shape`）で、それ以外ではただの文字。`-` は長音「ー」、`/` はローマ字の区切り、`>` は接頭辞・接尾辞の印。テストは cargo test 599、ctest 101/101、tools/tests 60、E2E 313 passed + 1 xfailed（evidence-codebase.md、DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・選び直し・ガイド・SandS・sticky shift・`/`・`>`・数字の変換の挙動（M001〜M011）、既存の C ABI、公開ミラーの手順。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#9・#10（憲章 IV の 5ms・1ms が測れない）は M011 の裁定「#9 accept-drift, #10 accept-drift」を保つ。#11（PR の CI）・#12（リポジトリの可視性）は accept-drift。原文: 「#11 accept-drift, #12 accept-drift approve」（文書の誤りではなく、監査がリモートを読まなかったための unverifiable。orchestrator が読み取りのみの `gh` で確かめた: PR #11 の5ジョブすべて pass、sekka-workspace は PRIVATE、libsekka・fcitx5-sekka は PUBLIC）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- フル辞書（SKK-JISYO.L 由来）で「かんどう」「あいだ」「わ」「へいわ」の見出しと候補が ddskk の例と同じとは限らない。SC1 の例が成り立たないときは、plan で辞書の実際の候補を確かめ、同じ規則が成り立つ例に置き換える（規則は変えない）。
- Sekka の変換は SymSpell・あいまい検索の層を持つので、本体の読みの候補（`Kandou` + Ctrl-J の候補）にはあいまい検索の候補も含まれる。絞り込みはそれも含めた候補に対して働く（SC1「`Kandou` + Ctrl-J の候補」）。
- 新しい設定キーは `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（LESSONS.md）。SC8 で例外として先に書いた。

## Open questions

- none

## Corrections
