# Evidence — pitfalls

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: pitfalls
Questions assigned: 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。

調べ方: HEAD `950fadf` の作業ツリーを静的に読んだ（grep・sed。ビルドやテストは走らせていない）。キー数の見積もりは、scratchpad の Python（`python3 -I`）で SKK-JISYO.L（`/nix/store/0z0b15x7hbjhnc1d6pi7wk3173swmhas-skk-jisyo-l-0-unstable-2026-04-11/share/skk/SKK-JISYO.L`）を直接読み、かなの編集距離1のキーを総当たりで数えた。遅延の数値は、inspect の E2E ログ（`/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/0dc8bd3c-483a-4add-9f52-0a3aceb7f0fd/scratchpad/inspect-codebase-m014-e2e.log`、HEAD `950fadf`）からそのまま写した。外部の資料は SymSpell の README を1つだけ開いた。

## Finding: tier1 の並びは「キーを集める段の並べ替え」と「sort_candidates の安定ソート」の2か所で決まり、どちらで変えるかで壊れるテストが変わる

- **Claim**: tier1 の候補は、どれも score が `SYMSPELL_TIER_SCORE = 1.0`（`libsekka/src/context.rs:37`）、tier が 1 で作られる（`context.rs:2296-2306`）。`sort_candidates`（`libsekka/src/candidate.rs:154-167`）は `group_rank → match_stage → last_selected（降順）→ tier → score（降順）` の安定な `sort_by` なので、学習していない tier1 の候補どうしは同点になり、`symspell_hits` を並べ替えた結果（`context.rs:2280-2293`）がそのまま候補の順になる。並べ方を変える方法は3つある。(a) `symspell_hits` の比較を変える。(b) tier1 の score を候補ごとに変える。(c) `sort_candidates` に新しい比較を足すか、tier を足す。(a)・(b) なら candidate.rs の並べ替えのテスト（`candidate.rs:489-1029` の `sorting_*`・`a_lower_tier_wins_*`・`with_equal_tiers_descending_score_still_applies`・`a_learned_tier_2_candidate_outranks_an_unlearned_tier_1_candidate`・`unlearned_fuzzy_candidates_keep_tier_1_before_tier_2`・`a_learned_fuzzy_candidate_leads_the_fuzzy_stage_behind_every_exact_match`）には触れない。(c) で比較を `last_selected` より前に置くと、D-191・D-145 を固定しているこれらのテストと `e2e/test_mru_learning.py`・`e2e/test_candidate_ranking.py` が落ちる。
- **Source**: `libsekka/src/context.rs:37,2266-2306`、`libsekka/src/candidate.rs:119-167,489-1078`
- **Confidence**: high
- **Why it matters here**: SC4（D-144・D-191 を保つ）と N7 を守れるかは、どこを変えるかで決まる。キーの並べ替えか score だけで直すなら、学習と段の不変条件は構造上そのまま残る。

## Finding: tier1 の並べ替えを変えると、既存の単体テストのうち少なくとも2本が期待値ごと動きうる

- **Claim**: tier1 の中の並びを直接固定している Rust の単体テストは次のとおり。(1) `symspell_sorts_okuri_ari_keys_last_within_the_same_distance`（`context.rs:4118-4141`）。クエリ かんじ で `["缶","感"]`（かん → かんj の順）を固定する。送りありを後ろにする段を外すか、ローマ字の基準をその前に置くと落ちる。(2) `realistic_mock_dictionary` を使う候補の全列の比較（`context.rs:3881-3932` の `kanji` と `Kanji`）。tier1 の 缶・勘・間・感・観 は、キー かん の辞書順に固定されている。MockDictionary は `symspell_bucket` を実装していない（`context.rs:5334-5338` のコメント）ので、届く経路は経路2（削除バリアント かん）だけである。並べ方がキーの中の辞書順を保つ限りは動かない。候補ごとの基準（表示の文字列やその読みで比べる）にすると、ここが動く。(3) `the_symspell_order_is_deterministic`（`context.rs:4172-4198`）。2回引いて同じ並びになることだけを見るので、決定的な並べ方なら通る（INTENT E1）。(4) `no_cap_is_placed_on_the_symspell_count`（`context.rs:4144-4169`）は件数だけを見るので、並べ方に影響されない。(5) 経路2・3・4・距離2のテスト（`context.rs:4019-4115`）はキーが1つで、並べ方に影響されない。
- **Source**: `libsekka/src/context.rs:3451-3478,3860-3932,4118-4198`（確度の注: （テストの中身は読んだ。実際に落ちるかは走らせていない））
- **Confidence**: high
- **Why it matters here**: SC6 が期待値を変えてよいと定めるのは、E2E の2か所だけである。Rust の単体テスト（1）・（2）の期待値を変えるのも「既存テストの期待値の変更」になる。送りありを後ろにする段を残し、キーの中の辞書順を保つ並べ方でなければ、SC6 か N3 とぶつかる。

## Finding: 送りありキーにローマ字の類似度を当てると、送りあり後回しの意図が逆になる

- **Claim**: `kana_to_hepburn` は、ひらがな以外の文字をそのまま通す（`libsekka/src/kana_romaji.rs:199-207` の doc）。送りありの慣習キー かんj は `kanj` になり、クエリ `kanji` と比べると1文字の削除に見えて、JW も編集距離もとても近く出る。ローマ字索引が送りありキーを入口で除いているのは、この偽の近さを避けるためである（`libsekka/src/roman_index.rs:36-49,130-141`、D-94）。tier1 には送りありキーが混ざる。フル辞書での数: かんじ 111キー中6、へんか 79中7、じか 125中8、しんぶ 85中3、せつめ 33中5、か 281中63、わ 225中57（scratchpad の count.py の実測）。
- **Source**: `libsekka/src/kana_romaji.rs:199-207`、`libsekka/src/roman_index.rs:30-66,120-145`、`.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-CONTEXT.md:69-80`（D-94）、scratchpad の `pit/count.py` の出力
- **Confidence**: high
- **Why it matters here**: ローマ字の JW や編集距離で tier1 を並べる案では、送りありを後ろにする段をローマ字の基準より前に残さないと、かんj（感）のような送りありの候補が前に出る。単体テストの (1) も落ちる。

## Finding: tier2 の JW スコアは、tier1 と重なった表示では merge で消える。変換 の JW は並べ方に使えない形で捨てられている

- **Claim**: `merge_candidate`（`context.rs:146-186`）は表示の文字列で1つにまとめる。位置は最初に入った方のまま、tier は小さい方、score は大きい方を取る。`Henka` の 変換 は tier1（へんかん、経路3）で先に入り、あとから tier2 の JW（`henka` と `henkan` は 0.94 以上。`libsekka/src/fuzzy.rs:156` の `henka_vs_henkan_is_at_or_above_the_0_94_threshold`）でも届くが、score は max(1.0, JW) = 1.0 になる。SymSpell が入る前、変換 は JW<1.0 の4番目だった。それが SymSpell の tier1 に先に取られて270件の奥に沈んだ（「昇格が降格になる」、`03.1-04-SUMMARY.md:37,198`）。
- **Source**: `libsekka/src/context.rs:146-186,2296-2342`、`libsekka/src/fuzzy.rs:156-164`、`.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md:37,194-204`
- **Confidence**: high
- **Why it matters here**: 「tier2 の JW の強さを tier1 の並びに生かす」案を選ぶなら、merge の後に残る score からは取り出せない。キーごとにローマ字の類似度を計算し直すか、merge の前に持たせる必要がある。merge の畳み方を変えると、D-147 のテスト（`context.rs:3651,3700,3776`）に触れる。

## Finding: tier1 の押し込む順を変えると、同じ表示が複数のキーから来たときに、学習で記録する読み（learn_pair）と位置が変わる

- **Claim**: `learn_pair` は同じ段の中で最初に入った方が勝つ（`context.rs:126-145,159-163`）。tier1 でキーの順を入れ替えると、同じ表示が複数の距離1のキーにある場合に、(i) 候補の位置は先に来たキーの位置になり、(ii) 確定したとき、ユーザー辞書に記録する読みも先に来たキーの読みになる。これは D-32・D-33 の「最初にヒットした読みを記録する」の帰結で、並びを変えると学習の記録先も黙って変わる。多重集合は変わらない（SC3・E3 は保たれる）。この記録先の変化を見張る既存テストは、`e2e/test_affix_input.py:459-500`（E7: `ano`→彼の・`me`→牝 を確定し、ダンプに `>` を含む読みが無いことだけを見る）だけである。affix キーは集める段で除かれる（`context.rs:2214-2259`）ので、このテストは並べ方に影響されない。
- **Source**: `libsekka/src/context.rs:100-186,2214-2259`、`e2e/test_affix_input.py:459-500`（確度の注: （記録先が変わる語の数は数えていない））
- **Confidence**: medium
- **Why it matters here**: SC3 は多重集合だけを見るので、この変化は合否に出ない。decide は、記録先の変化を許すかどうか、許すなら記録に残すかを決める必要がある。

## Finding: E2E が固定している「あいまい一致から来る第1候補」は、tier1 の並べ替えの影響をほとんど受けない

- **Claim**: フル辞書の E2E が等値で固定する第1候補と、その出どころは次のとおり。`Kanzi` → かんじ は完全一致（`e2e/test_fuzzy_search.py:106-114`。zi→じ）。`Nihonngo` → にほんご も完全一致（`:117-123`）。`Konnitiha` → こんいちは には完全一致が無く、tier1 のキーは1つ（こんにちは）だけ（03.1-04 の実測「+1」。count.py でも keys 1）。`Nihogno` → にほgの には tier1 のキーが0で、第1候補は tier2 の JW から来る（03.1-04 の「+0」。count.py でも keys 0）。`Shizengengos` も tier1 が「+0」で tier2 だけである（`:294-306`）。tier1 の中だけを並べ替えるなら、5つとも第1候補は構造上変わらない。tier2 の並べ方や tier1・tier2 の上下まで変えると、`Nihogno`（日本語）と `Shizengengos`（自然言語処理が上位5件）が影響を受けうる。ほかのフル辞書の E2E（`test_candidate_paging.py`・`test_hint_narrowing.py`・`test_staged_kana_switch.py`・`test_affix_input.py`・`test_alt_passthrough.py`・`test_registration_cursor.py`・`test_dict_load.py`）は、第1候補を完全一致のある入力（Kanji・Kandou・Wa・Kou・chou>・kan>・Go・Nihon・Seki・Nihongo）で固定している。あいまい一致の候補は、相対の位置（`page.candidates[i]`・`expected = 絞る(body)`）でしか見ていない。
- **Source**: `e2e/test_fuzzy_search.py:95-143,294-306`、`.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md:144-152,186`、`e2e/test_candidate_paging.py:209-525`、`e2e/test_hint_narrowing.py:246-345`、`e2e/test_affix_input.py:239-250`、scratchpad の count.py（確度の注: （tier1 のキー数は2つの方法で一致した））
- **Confidence**: high
- **Why it matters here**: SC4 の「既存の E2E が固定する第1候補」は、tier1 の中だけの変更なら安全と言える。tier2 にも手を入れる案では、`Nihogno` と `Shizengengos` を実測で確かめ直す必要がある。

## Finding: 完全一致の無い入力では、第1候補（Ctrl-J のプリエディットとリアルタイムガイド）が目に見えて変わる。測る5語のうち2語がこれに当たる

- **Claim**: count.py の実測では、せつめ（`Setsume`）と べんきょ（`Benkyo`）は完全一致の無い入力で、tier1 のキーはそれぞれ33・24ある。第1候補は tier1 の先頭なので、並べ方を変えると Ctrl-J の第1候補が変わる（INTENT E2 が許す範囲）。リアルタイムガイドは、Ctrl-J と同じ `build_conversion` の第1候補を `[…]` で出す（`context.rs:1319-1336`）。そのため、ガイドの表示も打鍵ごとに変わる。例えば `Benkyou` を打つ途中の `Benkyo` でもガイドが出る。ガイドの E2E はミニ辞書（`guide_dict_db`）の完全一致の語だけで固定している（`e2e/test_realtime_guide.py:190-372`）ので、合否には出ない。ヒントで絞り込んだ候補も、順はそのままで残すだけ（`libsekka/src/hint.rs:53-61`）。完全一致にヒントの字を持つ候補が無ければ、絞り込んだ第1候補もあいまい一致の先頭から来て変わる。
- **Source**: `libsekka/src/context.rs:1319-1336`、`libsekka/src/hint.rs:53-61`、`e2e/test_realtime_guide.py:190-372`、scratchpad の count.py（せつめ no-exact 33キー、べんきょ no-exact 24キー）
- **Confidence**: high
- **Why it matters here**: E2 の「ほかの完全一致の無い入力の第1候補は変わってよい」は、プリエディット・ガイド・ヒントの絞り込みの3か所に同時に出る。decide と plan は、変化をどう記録するかを決めておく必要がある（`libsekka/examples/inspect-candidates.rs` は、D-89 (2)・(3) のために候補の全列を tier・score・last_selected つきで出す既存の道具）。

## Finding: 学習（D-191・D-145・D-146）と段（D-144）は、tier1 の押し込む順や score で並べ方を変える限り構造上守られる

- **Claim**: `last_selected` は tier・score より先に比べる（`candidate.rs:159`）。学習した あいまい候補は、tier1・tier2 を問わず、あいまい一致の段の先頭に来る。`e2e/test_candidate_ranking.py:120-170`（Ato の先頭4件が `[後,跡,元,基]`）、`context.rs:5332-5400`、`context.rs:6957-7025`（`mru_fuzzy_stage_orders_other_readings_by_last_selection`）、`e2e/test_mru_learning.py:40-93` が固定している。学習していない候補どうしの並びには触れないので、tier1 の並べ方を変えても動かない。ただし、Ato の 基 は、元 と同じキー もと の辞書順で2番目にある。並べ方がキーの中の辞書順を崩すと、Ato の 基 の位置が動きうる。完全一致はいつもあいまい一致より前にある（`match_stage`、`candidate.rs:127-133`）。
- **Source**: `libsekka/src/candidate.rs:127-167,880-1078`、`libsekka/src/context.rs:5332-5400,6957-7025`、`e2e/test_candidate_ranking.py:120-170`、`e2e/test_mru_learning.py:40-93`
- **Confidence**: high
- **Why it matters here**: SC4・E4・N7 は、比較を `last_selected` の後ろ（キーの並べ替えか score）に置けば、新しいテストを足さなくても今のテストで守られる。

## Finding: ユーザー辞書の SymSpell（D-95）と単語登録の候補は、学習の記録（last_selected）があるので並べ方の影響を受けにくい。ただし、読みが仮名でないキーが混ざる

- **Claim**: tier1 は `self.dictionaries` を順に引き、`set_dictionaries` は書き込める辞書（ユーザー辞書）を先頭に置く（`context.rs:1352-1355`）。単語登録は学習の記録に統合されている（D-190〜D-204）。登録した語は last_selected を持つので、tier1 の並べ方にかかわらずあいまい一致の段の先頭に来る（`e2e/test_word_registration.py:1393-1434` の `Rinakusu` → Linux は「候補に在る」だけを見る。`context.rs:6133-6153`）。一方で、数字で始まる入力は `#` に置き換えた読み（`#ねん`）であいまい検索も通る（`context.rs:4386-4410`）。かなに直すと ASCII が残る入力（`Kanj` → かんj）もある（`context.rs:6157-6165`）。ローマ字の基準を使う場合、`kana_to_hepburn` が `#` や ASCII をそのまま通すことを前提にしなければならない。
- **Source**: `libsekka/src/context.rs:1342-1355,4386-4410,6133-6165`、`.planning/PROJECT.md:251`（D-190〜D-204）、`e2e/test_word_registration.py:1393-1434`（確度の注: （ユーザー辞書の読みにひらがな以外が入る経路は、登録の受け付け条件 D-169 の範囲でしか確かめていない））
- **Confidence**: medium
- **Why it matters here**: 候補ごとにローマ字を作る基準は、かなでない読みでパニックせず、決定的な順を返さなければならない。FFI はパニックを禁じている（憲章）。

## Finding: 遅延のテストが測るのは完全一致のある Nihongo・Kanji だけで、閾値（100ms）までの余裕は大きい。測る5語は遅延のテストに入っていない

- **Claim**: `e2e/test_full_dict_latency.py:55-119` は `Nihongo`・`Kanji` を23回（先頭3回を捨てる）測り、中央値と最大値がともに 100ms 未満であることを見る。HEAD `950fadf` の実測は Nihongo 中央値 0.503ms・最大 0.628ms、Kanji 中央値 1.752ms・最大 2.500ms、起動後の最初の Ctrl-J は 0.677ms。`e2e/test_realtime_guide.py:741-824`（GUIDE-05）は、`Nihongo`・`Kanji`・`kyouhaiitenkidesune` の1打鍵ごとの往復を測り、ガイド有りで Kanji 中央値 1.609ms・最大 2.833ms（閾値は同じ 100ms）。`e2e/test_latency.py` はミニ辞書の Nihongo（100ms）。`e2e/test_rss_budget.py:45-49` の20語（Henkan・Benkyou・Jikan・Shinbun を含み、Henka・Jika は含まない）は記録だけで合否に入らない。差は 40204kB で、上限 45MB までの余裕は約 4.8MB。`test_startup_timing.py:170` は起動時間の差が 10ms 以下であることを見る。
- **Source**: `e2e/test_full_dict_latency.py:55-200`、`e2e/test_realtime_guide.py:54-59,741-824`、`e2e/test_rss_budget.py:45-49,100-170`、`e2e/test_startup_timing.py:151-170`、inspect の E2E ログの `[SC5]`・`[SC5-cold]`・`[GUIDE-05]`・`[RSS]` の行
- **Confidence**: high
- **Why it matters here**: かんじ（Kanji）は完全一致12件に tier1 の111キー・565語が乗る重い入力（count.py。03.1 の予測では 112キー/590）。今の遅延テストでも tier1 の並べ方の費用は測れる。Jika（じか 125キー・647語）や1かなの読みは、遅延のテストで測っていない。

## Finding: 並べ方の費用は「キーの数」で数えれば最悪でも約300で、毎打鍵のガイドの再計算でも 100ms からは遠い。ただし候補ごとに計算すると約2,600になる

- **Claim**: count.py の実測で、距離1のキーの数（affix を除く）と、そのキーの語の異なり数は次のとおり。か 281キー/2574語、かん 264/2266、わ 225/1975、こう 220/1783、に 237/1923、じか 125/647、かんじ 111/565、へんか 79/264、しんぶ 85/341、せつめ 33/82、べんきょ 24/35。リアルタイムガイドは、窓が開いている間、打鍵ごとに `build_conversion` を全部やり直す（`context.rs:1319-1336`、`fcitx5-sekka/src/sekka.cpp:294`）。`Kanji` を打つ途中の `Ka`（か）・`Kan`（かん）が毎回最悪の大きさになる。今の GUIDE-05 の Kanji の最大 2.833ms は、この再計算を含んだ値である。キーごとに1回（`kana_to_hepburn` と JW、または編集距離）を足すなら、追加は1打鍵あたり数百回。候補（表示）ごとに足すなら、約2,600回になる。
- **Source**: scratchpad の `pit/count.py` の出力、`libsekka/src/context.rs:1319-1336,2266-2306`、`fcitx5-sekka/src/sekka.cpp:286-298`、inspect の E2E ログの `[GUIDE-05]` の行（確度の注: （キーの数は実測だが、1回あたりの費用は測っていない。数値は stack の試作の実測で置き換えるべき））
- **Confidence**: medium
- **Why it matters here**: INTENT の Risk「候補ごとにローマ字や距離を計算し直すと遅延が増える」を見積もる単位は、キー（数百）にすべきである。表や索引を新たに持たない限り、RSS（余裕 4.8MB）には当たらない。

## Finding: 並べ方の今の4段は、本家の2段に我々が2段を足したもの。過去に退けた案と残した案がある

- **Claim**: 本家 `sekka-jisyo-approximate-search` の比較は「距離 → 送りあり後」の2キーで、あとは elisp の `sort` の安定性で列挙順を保つ。我々は決定性のために「長さの差 → かなキー昇順」を足した（`03.1-04-SUMMARY.md:200`、`context.rs:2270-2279`）。すでに決まって退けた・保留した案は次のとおり。(1) 擬似スコア（0.9999 等）で層を表す案は、D-96 で「層の区別がマジックナンバーに隠れる」として不採用（`03.1-CONTEXT.md:92-108`）。(2) SymSpell 層の件数の上限は、D-97 の Deferred Idea（`03.1-CONTEXT.md:110-128,306-311`）。今回 INTENT で veto された。(3) D-96 の「frequency を tier より先」は、D-144 で「段 → 学習 → tier」に置き換えた（`.planning/PROJECT.md:247`）。学習の単位を「入力の綴り → 語」に変える案は保留（`.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md`）。(4) D-89 の止まる条件③は「並びの変更が打鍵数を増やす方向なら止まって相談する」（`03-CONTEXT.md:287-299`）。(5) D-96 の Reversibility は「Candidate は C ABI に露出」としていた。今の `capi.rs` に tier・score を出す箇所は無い（`grep -n "tier\|score" libsekka/src/capi.rs` が0件）ので、tier を動かしても C ABI のシグネチャは変わらない。動くのはテストの期待値である。
- **Source**: `.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-CONTEXT.md:69-128,300-312`、`.planning/milestones/v1.0-phases/03.1-symspell-2/03.1-04-SUMMARY.md:194-235`、`.planning/milestones/v1.0-phases/03-dictionary-fuzzy-search/03-CONTEXT.md:287-299`、`.planning/PROJECT.md:247,251`、`libsekka/src/capi.rs`（grep）
- **Confidence**: high
- **Why it matters here**: decide が擬似スコアや件数の上限を蒸し返さずに済む。止まる条件③は、完全一致の無い入力で並びを変えると、ほかの語の打鍵数が増えうることを指している。

## Finding: 頻度の無い辞書で編集距離だけで並べると、同じ距離の中に決め手が残らない（SymSpell の作者の記述）

- **Claim**: SymSpell の README は、候補の順を「編集距離、次に語の頻度」と定めている（Verbosity.All: "ordered by edit distance, then by term frequency"）。頻度の無い語彙リスト（SCOWL）は "contained no word frequencies required for ranking of suggestions within the same edit distance" として、Google Books Ngram の頻度と組み合わせた、と書いている。
- **Source**: https://github.com/wolfgarbe/SymSpell （README の Verbosity と Frequency dictionary の節）（確度の注: （一次資料））
- **Confidence**: high
- **Why it matters here**: SKK-JISYO.L には頻度が無く（INTENT Risks）、tier1 は全件が距離1で同点である。今の「長さの差 → かなの辞書順」が、頻度の代わりの弱い決め手になっている。新しい基準も頻度の代わりにすぎず、5語以外で順位を悪くしうる（止まる条件③）。

## Finding: SC2・SC6 のテストを書くときの落とし穴（ページ単位の読み取り・書き換えてよい箇所の範囲）

- **Claim**: `candidates_from_client_side_ui` は表示中のページ（既定7件）しか返さない。`test_埋没_Henka…` が `262 // 7` ページ送りしているのはそのためである（`e2e/test_fuzzy_search.py:271-290`）。`texts[:5]` は1ページ目の先頭5件である（`:210-212`）。SC2 の順位（Jika 629 なら90ページ）を読むには、`e2e/test_affix_input.py:459-500` の `_候補をすべて集める` や `test_hint_narrowing.py` の `_全候補_から` のように全ページを集める手順が要る。フィルタキューは bufsize=64 なので、1ページごとに `drain_until` で消費する必要がある（`test_fuzzy_search.py:274-275`）。SC6 が変えてよいのは `test_fuzzy_search.py` の2つのテストだけである。前の Finding の Rust の単体テスト（`context.rs:3881-3932,4118-4141`）が動く並べ方なら、SC6・N3 に当たる。M013 の教訓（`.project/LESSONS.md`）どおり、task の files は打鍵する箇所から洗い出す。
- **Source**: `e2e/test_fuzzy_search.py:145-170,249-290`、`e2e/test_affix_input.py:459-500`、`e2e/test_hint_narrowing.py:203-215`、`.project/LESSONS.md`
- **Confidence**: high
- **Why it matters here**: N6（実際のキーと候補ウィンドウで測る）と SC6 の範囲を守るために、テストの書き方を plan が先に決めておく必要がある。

## Assigned questions — answers

- 選んだ基準で、5語の順位、既存の E2E が固定する第1候補、フル辞書の遅延（`test_full_dict_latency.py`）がどうなるか。 → 部分的な回答（落とし穴の側から）。**5語の順位**: 基準が決まっていないので順位そのものは測っていない（stack の試作の実測が担当）。並べ方を変える範囲は、5語とも tier1 の中である。かなの距離1のキーの数は、へんか 79、じか 125、しんぶ 85、せつめ 33、べんきょ 24（count.py）。せつめ・べんきょは完全一致が無いので、第1候補も変わる（E2）。**既存の E2E が固定する第1候補**: tier1 の中だけを並べ替えるなら変わらない。`Konnitiha` は tier1 が1キー、`Nihogno`・`Shizengengos` は tier1 が0キー、`Kanzi`・`Nihonngo` と他のフル辞書の E2E の語は完全一致がある（03.1-04-SUMMARY:144-152,186、count.py）。tier2 や tier1・tier2 の上下まで変えると、`Nihogno`・`Shizengengos` は確かめ直しが要る。単体テストでは `symspell_sorts_okuri_ari_keys_last_within_the_same_distance` と `realistic_mock_dictionary` の全列の比較（`context.rs:3881-3932`）が、送りありを後ろにする段とキーの中の辞書順を崩すと落ちる。**遅延**: 今は Kanji 中央値 1.752ms・最大 2.500ms、ガイド有りの打鍵の最大 2.833ms で、閾値は 100ms。並べ方の費用はキーの数（最悪の1かなの読みで約280）に比例し、候補ごとに計算するなら約2,600回になる。遅延のテストは Henka・Jika を測っていない。数値は stack の実測で確定させる。

## Dead ends

- `.project/archive/` を grep して過去の GUIDE-05・SC5 の数値を集めようとしたが、gsd-path のガードがコマンドを止めた（archive は読み取り専用で、パスを含むシェルのコマンドも拒まれた）。代わりに inspect の E2E ログ（HEAD `950fadf`）の値を使った。
- fcitx5-sekka の GoogleTest（`fcitx5-sekka/test/*.cpp`）: 候補の並びを見るテストは無い。辞書を開くのは `dict_error_test.cpp`・`save_test.cpp`・`sekkadictpath_test.cpp` だけで、どれも候補の並びを見ない。並べ方の変更の影響は無い。
- ミニ辞書の E2E（`libsekka/tests/fixtures/mini-dict.skk` の6見出し、`e2e/fixtures/*.skk`）: 距離1のキーが2つ以上ある入力を固定しているものは見当たらなかった（`ranking-dict` の あと・もと は、キーが1つずつ）。
- 接辞の分岐（`chou>`・`kan>`・`>teki`）: `build_affix_candidates`（`context.rs:1912,2057`）を通り、あいまい検索をしない。affix キーは tier1・tier2 の集める段でも除かれる（`context.rs:2214-2259,2321`）ので、並べ方の影響は無い。
- 1回あたりの `kana_to_hepburn`＋JW の費用を測ること: リポジトリでビルドやベンチを走らせない制約があるので、測っていない（stack の試作が担当）。
