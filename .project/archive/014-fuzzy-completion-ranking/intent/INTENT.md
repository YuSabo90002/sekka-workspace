# Intent — fcitx5-sekka M014

<!-- Written by /gsd-path-define. Every downstream agent reads this first.
     Constraints and vetoes here override everything downstream. -->

Lane: standard   <!-- SC1・SC2 を満たす並べ方（あいまい一致の段の中の基準）が未決で RESEARCH が残るため quick にならない -->

Review panel: off

Finding skeptics: off

Surfaces: キー入力（選び直しの候補ウィンドウに並ぶ候補の順）, README（`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）

## Summary

読みの末尾が1かな足りないローマ字（`Henka`＝へんかん の ん 落ち など）で、狙った語が選び直しの候補ウィンドウのずっと奥に埋もれる。原因は、距離1の SymSpell の段（tier1）の中の並びが「距離 → 送りありを後ろ → 長さの差 → かなの辞書順」で、狙った語と無関係な1文字置き換えの語が数百件先に来ること。この milestone は、候補を1つも消さずにあいまい一致の段の中の並べ方を見直し、`Henka` で 変換 を上位5件に入れて長く赤い strict xfail を外し、同じ類の4語（Jika・Shinbu・Setsume・Benkyo）の順位を今より前にする。あわせて README の候補ウィンドウの記述の食い違い（DOCS-AUDIT #13・#14）を直す。版上げは含めない。

## Problem

- `e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は Phase 03.1（SymSpell 第2層）から `xfail(strict=True)` のまま。`Henka` の候補は 270 件で、変換 は rank 262（0始まり）。理由文は解消の方向として「SymSpell層の件数上限」（D-97）か「tier1内ソート基準の見直し」を挙げ、判定は弱めないと定めている。
- 2026-11-30 の実測（HEAD `950fadf` の `libsekka.so`、SKK-JISYO.L を `sekka-dict-tool convert` した辞書、2回変換して選び直しの候補列を取った）で、同じ埋没は末尾1かな落ち全般に出る。

  | 入力 | 狙う語 | 順位（0始まり） | 候補数 |
  |---|---|---|---|
  | Henka | 変換 | 262 | 270 |
  | Jika | 時間 | 629 | 660 |
  | Shinbu | 新聞 | 340 | 363 |
  | Setsume | 説明 | 72 | 95 |
  | Benkyo | 勉強 | 34 | 40 |

- 並べ方の出どころ: 段の順（完全一致 → JW=1.0 → SymSpell → JW<1.0、D-96）と件数無制限（D-97）は本家 sekka の `sekka-henkan--okuri-nashi` 準拠。tier1 の中の「距離 → 送りあり後 → 長さの差」は本家の `sekka-jisyo-approximate-search`・`sekka-symspell-search` 準拠で、最後の「かなの辞書順」は本家に無い同点の決め手として足したもの（`libsekka/src/context.rs:2270-2293`）。v1.2 以降は本家準拠でなく良い方を選ぶ方針。
- 「読みに1かな足したキーを先に並べる」だけでは足りない。辞書に へんかい（変改）・へんかく（変革・偏角・変格）・へんかず（変化図）があり、かなの順では変換は8番目になる。別の基準が要る。

## Users

開発者本人（yuta、単独）と公開ミラー（libsekka・fcitx5-sekka）の利用者。ローマ字を打ち間違えたり途中で止めたりしたときに、選び直しで狙った語へ届きたい日本語話者。

## Success criteria

1. Henka: キー入力で `Henka` Ctrl-J と打つとプリエディットは 変化（今と同じ）、続けて Ctrl-J で開く候補ウィンドウの先頭5件に 変換 がある。`e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は判定（関数本体）を1文字も変えず、`xfail` の印とその理由だけを外して、フル辞書（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で通る。
2. 同じ類の4語: キー入力で次の各入力を2回変換して開く候補ウィンドウで、狙う語の位置（0始まり）が HEAD `950fadf` の実測より小さい（同じ位置は不合格）。`Jika` の 時間 が 629 より前、`Shinbu` の 新聞 が 340 より前、`Setsume` の 説明 が 72 より前、`Benkyo` の 勉強 が 34 より前。フル辞書の E2E で固定する。
3. 候補を消さない: SC1・SC2 の5つの入力それぞれで、選び直しの候補の表示文字列の多重集合（件数を含む）が HEAD `950fadf` と同じ（件数は Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）。変わるのは並びだけ。SymSpell の段に件数の上限を設けない（D-97 のまま）。
4. 今の並びの決まりを保つ: 完全一致の候補はいつもあいまい一致の候補より前（D-144）。最近選んだ（学習した）候補はその段の先頭に来る（D-191）。完全一致がある入力の第1候補は変わらない（`Henka` → 変化 など）。既存の E2E が固定している第1候補（`Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は ほか）は変わらない。同じ入力を2回変換すると同じ並びになる。
5. README: `fcitx5-sekka/README.md` の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」（`:37` 付近）に「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」旨の例外があり、同じ README の Ctrl-J の直後の記述（`:70-71` 付近）と食い違わない。`README.en.md` の対応する箇所（`:40-41` 付近、`:79-80` 付近）も同じ内容。DOCS-AUDIT #13・#14 の Planned が担当の task 番号になる。
6. project Verify（M013 と同じコマンド、`.project/archive/013-candidate-window-paging/plan/PLAN.md`）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、`test_脱落_Henka…` の `xfail` の印と理由を外す所と、`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する`（rank 262 のページを見る）を「変換 が候補列から消えていない」ことを新しい位置で確かめる形に書き換える所だけ。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | ordering | held-out | 新しい基準で同点になった候補の最後の決め手はかなキーの昇順（今と同じ最後の段）。同じ辞書・同じ入力で2回引くと完全に同じ並び（`libsekka/src/context.rs` の `the_symspell_order_is_deterministic` が保つ） |
| E2 | SC4 | boundary | criterion SC4 | 完全一致の無い入力では第1候補があいまい一致の段から来るので、並べ方を変えると第1候補が変わりうる。既存の E2E が固定する第1候補は変えない。それ以外の完全一致の無い入力の第1候補は、新しい並べ方の結果として変わってよい |
| E3 | SC3 | adjacency | criterion SC3 | 同じ表示の候補が複数の読みから来るとき（変換 が へんかん と別のキーから来る等）、1つにまとめる動き（`merge_candidate`、D-147）は今と同じ。多重集合が同じであることで確かめる |
| E4 | SC4 | ordering | criterion SC4 | 学習した候補は新しい並べ方より優先する。例: `Henka` の選び直しで 返還 を一度確定すると、次の `Henka` の選び直しで 返還 があいまい一致の段の先頭に来る（D-191） |
| E5 | SC2 | boundary | criterion SC2 | 「今より前」の基準は HEAD `950fadf` の実測値（629・340・72・34）で、同じ位置は不合格 |
| E6 | SC1 | empty | criterion SC4 | SymSpell の段が0件か少ない入力（`Shizengengos` → 自然言語処理 が1位、`Nihong` → 日本語 が3位）は、既存の E2E の期待値を変えずに通る |
| E7 | SC1 | encoding | dismissed | 送りありの変換（語幹と送りの2か所が大文字）はあいまい検索をせず完全一致だけ（D-74）なので、あいまい一致の段が存在しない |
| E8 | SC5 | none | dismissed | 文書の記述の有無だけで、境界になる値が無い |
| E9 | SC6 | none | dismissed | コマンドの合否と期待値の差分だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 測る5語（Henka・Jika・Shinbu・Setsume・Benkyo）やその読みを特別扱いして合格させること（語ごとの例外表、テストの語をコードに埋め込むこと） | judgment | 並べ方の変更が読み・ローマ字・辞書の一般的な性質だけで決まり、特定の語・読みの文字列を名指ししていないか |
| N2 | SC3 | 候補を黙って落とす・件数を削ること | criterion SC3 | 多重集合と件数が HEAD `950fadf` と同じ |
| N3 | SC6 | 置き換えた並び以外のテストの期待値を緩める・`xfail`・`skip`・`#[allow]` を足して通すこと | judgment | 変えたテストの期待値が SC6 の2か所だけか |
| N4 | SC6 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC1 | fcitx5-sekka 側で候補を並べ替えること（憲章 III） | judgment | 並べ方の変更が libsekka の中だけにあり、fcitx5-sekka は libsekka の候補の順をそのまま写しているか |
| N6 | SC2 | 4語の順位の測り方を、実際にキーで打ったときの候補ウィンドウと違う経路（内部 API だけ、別の辞書）にすること | judgment | SC2 の E2E が SC1 と同じくフル辞書の隔離 fcitx5 にキーを送り、候補ウィンドウの候補列から位置を読んでいるか |
| N7 | SC4 | 利用者が学習させた並び（最近選んだ候補が先頭）を新しい並べ方で上書きすること | criterion SC4 | 学習した候補がその段の先頭に来る（E4） |
| N8 | SC5 | README が実装に無い動きを書くこと、日英で内容が食い違うこと | judgment | 足した例外の記述が `e2e/test_staged_kana_switch.py` で確かめた動きだけか、日英が同じか |

裁定（2026-11-30）: 「1. (a) 2. (a) 3. (a) 4. そのまま」、下書き（SC6 の `test_埋没_Henka…` の書き換えの例外、E2 の扱い、E1〜E9・N1〜N8 の推奨のとおり）に「approve」。

## Scope: in

- libsekka: あいまい一致の段（SymSpell の tier1、必要なら JW<1.0 の tier2 との関係）の中の並べ方の見直し（SC1〜SC4）、その単体テスト、doc コメント（英語）。
- `e2e/`: `test_脱落_Henka…` の `xfail` を外す（SC1）、同じ類の4語の順位と5語の候補の多重集合を固定するフル辞書の E2E（SC2・SC3）、`test_埋没_Henka…` の書き換え（SC6）。
- README 日英の #13・#14 の fix-doc（SC5）。

## Scope: out (vetoes)

- 版上げ（0.11.0 など） — 「3. 含めない」。
- 候補を消す・SymSpell の段に件数の上限を設ける（D-97 の変更） — 「3. (a)」（消さず、並べ替えだけで直す）。
- Henka の判定を緩める（1ページ目の7件にする等） — 「2. (a)」（今のテストを1文字も変えず xfail の印を外すだけ）。
- Henka の1語だけに合わせた直し — 「1. (a)」（末尾の1かな落ち全般を直し、5語で測る）。
- 第1候補（完全一致がある入力）・完全一致が先（D-144）・学習の並び（D-191）・既存の E2E の期待値の変更 — 「4. そのまま」（SC6 の2か所を除く）。
- 公開（`tools/mirror.sh --push`、公開リポジトリへのタグ、origin の `mirror/*` の push）。
- 憲章 IV の 5ms・1ms を測る計測を足すこと — 「#9 accept-drift, #10 accept-drift」（M011）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` に書き込まない。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。README.en.md は README.md と同じ内容。
- 憲章 III: 候補の構築・並べ方は libsekka。fcitx5-sekka は結果を改変しない。
- 憲章 IV: エンドツーエンド遅延 100ms 以下・メモリ増分 45MB 以下（今は 40.2MB）。並べ方のために索引や表を足すなら RSS の余裕約 4.8MB に当たる。遅延は `e2e/test_full_dict_latency.py` 等が project Verify で測る。
- integration は pull-request。CI が通ってから merge する（憲章）。
- Project verify は M013 と同じコマンド（`.project/archive/013-candidate-window-paging/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: HEAD `950fadf`（M013 取り込み後、公開 v0.10.0 済み）。libsekka 0.10.0 の `SekkaContext::lookup_dictionary`（`context.rs:2187-`）が完全一致（tier0）→ SymSpell の4経路で距離1のキー（tier1、score 1.0 固定、「距離 → 送りあり後 → 長さの差 → かなキー昇順」でソート、件数無制限）→ ローマ字の Jaro-Winkler（tier2、`fuzzy.rs`）の順に候補を集め、`candidate.rs` の `sort_candidates` が group_rank → 段（D-144）→ 学習（D-191）→ tier → score で並べる。テストは cargo test 622（ignored 1）、ctest 120/120、tools/tests 60、E2E 358 passed + 1 xfailed（`test_脱落_Henka…`）。RSS 増分 40.2MB。
- **Must not break**: 変換・確定・登録・ガイド・SandS・sticky shift・ヒント・ページ送り・ラベル・`/`・`>`・数字の変換、完全一致がある入力の第1候補、既存の E2E が固定する第1候補（M001〜M013）、既存の C ABI の関数のシグネチャ。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#13・#14 は「2. #13 fix-doc, #14 fix-doc」（2026-11-30、Planned: no）。#9・#10 は M011 の「#9 accept-drift, #10 accept-drift」を保つ。#11・#12 は M012 の「#11 accept-drift, #12 accept-drift approve」で、今回は verified。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 辞書（SKK-JISYO.L）には語の頻度が無く、読みに1かな足したキーが複数あるとき（へんかい・へんかく・へんかん）に狙った語を前に出す手がかりが限られる。SC1（上位5件）を全体の並べ方の改善だけで満たせない可能性がある。満たせないと分かったら decide で NEEDS-USER として止める。
- あいまい一致の段の並べ方を変えると、完全一致の無い入力の第1候補が変わる（E2）。既存の E2E が固定する語は SC4 で守るが、ほかの語の第1候補の変化は目に見える挙動の変化になる。
- 並べ方のために候補ごとにローマ字や距離を計算し直すと、候補の多い入力（Jika 660 件、かんじ 系で 600 件前後）の遅延が増える。

## Open questions

- [RESEARCH] あいまい一致の段の中で、SC1・SC2 を満たし SC4 を壊さない並べ方の基準は何か。候補: ローマ字どうしの編集距離・Jaro-Winkler、読みの前方一致（入力の末尾に足した形のキー）を先にする、置き換え・挿入・削除の種類で重みを変える、ほかの IME（ddskk・Mozc・本家 sekka）のあいまい・予測の並べ方。
- [RESEARCH] 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。

## Corrections
