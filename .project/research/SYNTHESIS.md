# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled. -->

## Settled

- 段と件数 — 完全一致 → JW=1.0 → SymSpell（tier1）→ JW<1.0（tier2）の段（D-96）、tier1 を tier2 の前（D-146）、件数無制限（D-97）、候補を消さない（INTENT SC3・N2、veto「候補を消す・SymSpell の段に件数の上限を設ける」）
- 完全一致が先・学習が段の先頭 — D-144・D-191 を保つ（INTENT SC4・E4・N7、veto「4. そのまま」）
- 完全一致の無い入力の第1候補の変化 — 既存の E2E が固定する第1候補以外は、新しい並べ方の結果として変わってよい。プリエディット・リアルタイムガイド・ヒントで絞った第1候補が同時に変わることも含む（INTENT E2。規模は evidence-stack.md § 完全一致の無い入力の約半分で第1候補が変わる、evidence-pitfalls.md § 完全一致の無い入力では、第1候補…が目に見えて変わる）
- 同点の最後の決め手 — かなキーの昇順（今と同じ最後の段）。同じ辞書・同じ入力で同じ並び（INTENT E1、`the_symspell_order_is_deterministic`）
- 語の名指しをしない — 5語やその読み、特定のかな（ん など）を名指しする規則を本番コードに置かない（INTENT N1）
- 並べ方は libsekka の中だけ — fcitx5-sekka は候補の順をそのまま写す（INTENT N5、憲章 III）
- 変えてよい既存テスト — `e2e/test_fuzzy_search.py` の `test_脱落_Henka…`（`xfail` の印と理由を外すだけ、関数本体は1文字も変えない）と `test_埋没_Henka…`（変換 が候補列から消えていないことを新しい位置で確かめる形への書き換え）の2か所だけ。Rust の単体テスト・ctest・ほかの E2E の期待値は変えない（INTENT SC1・SC6・N3）
- 版 — 上げない。両サブツリーの版・SONAME・`pkg_check_modules` の下限は 0.10.0 のまま（INTENT veto「版上げ」）
- README — `fcitx5-sekka/README.md` の `:37` 付近と `README.en.md` の `:40-41` 付近に「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」例外を足し、`:70-71`・`:79-80` と揃える。根拠は実装と `e2e/test_staged_kana_switch.py:207`（INTENT SC5・N8、DOCS-AUDIT.md User rulings #13・#14「2. #13 fix-doc, #14 fix-doc」、Remediation queue #13・#14）
- 検証の安全・言語・project Verify — E2E は `e2e/conftest.py` の隔離ハーネスだけ、`dbus-run-session` 不使用、`~/.config/fcitx5` に書かない。libsekka 内コメントは英語、`e2e/` と文書は日本語。project Verify は M013 と同じコマンド（INTENT Constraints・N4・SC6）
- 憲章 IV の 5ms・1ms の計測は足さない（INTENT Scope out「#9 accept-drift, #10 accept-drift」）
- フル辞書の由来 — E2E のフル辞書は SHA256 照合済みの SKK-JISYO.L から作る（`e2e/conftest.py:585-600` の `cmake_master_dict` の docstring (b)、D-78/D-79）。E2E での順位は辞書の版について決定的

## Decisions

### tier1（SymSpell の段）の中の並べ方の基準

- **Decision**: 案 d を採る。tier1 のキーの比較を「距離昇順 → 送りありキーを後ろ（今の `roman_index::ends_with_ascii_alpha` の段をそのまま、ローマ字の基準より前に残す）→ 末尾足しのキーを先（キーが読み `stem_kana` で始まり、ちょうど1かな長い）→ `levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))` の昇順 → |長さの差| 昇順 → かなキー昇順」にする。比べるローマ字は打った生のローマ字ではなく、読みとキーの両方を `kana_to_hepburn` で正規化したもの（stack が実測したのはこの形。訓令式などの綴りの違いが距離に入らない）。実測（C ABI 経路、フル辞書）は Henka 変換 262→3、Jika 時間 629→19、Shinbu 新聞 340→2、Setsume 説明 72→0、Benkyo 勉強 34→0 で SC1・SC2 を満たし、末尾1かな落ち一般 385 入力でも上位5件 12%→73%・中央値 74→1。
- **Runner-up**: (1) 案 c・f（編集の種類・末尾からの位置で並べる）— 5語でも 385 入力でも d と同じ結果だが、編集の種類と位置の分類を新たに書く分だけ規則が複雑で、d の「末尾足しを先」の方が一般的な性質として説明しやすい。(2) 案 a2（ローマ字の Jaro-Winkler 降順）— 旧本家 sekka の先例があり SC1・SC2 も満たす（3・20・6・0・0）が、一般の 385 入力で上位5件 58%（d は 73%）、Shigo 34・Tomoda 23 と末尾足しを取りこぼす。(3) 案 e（tier1・tier2 を score で混ぜる）— D-146 の単体テスト `unlearned_fuzzy_candidates_keep_tier_1_before_tier_2` が落ち、SC4・SC6 とぶつかる。(4) 案 g（足したかなが ん のキーを先）— Henka の余裕が1枠増える（2）が、特定のかな1字を名指しする規則で N1 に近く、Setsume 0→2・Sense 0→9 と一般では d と同等以下。(5) 案 a（ローマ字の Levenshtein だけ）・案 b（末尾足しを先だけ）— Henka 97・7 で SC1 に届かない。
- **Evidence**: evidence-stack.md § 7つの並べ方の試作で、5語の順位はこう変わる（SC1・SC2）、§ 末尾1かな落ちの一般の入力でも、末尾足しを先にする案が最も効く、§ libsekka の単体テストは、tier をまたいで混ぜる案（e）だけが落ちる、§ 埋没の主因は tier1 の「長さの差の昇順」；evidence-domain.md § SKK-JISYO.L から計算した試算では…、§ 効く理由は「足りないかなのローマ字の長さ」、§ Jaro-Winkler の前方一致の加点は…、§ 編集の位置（語頭・語中・語末）で誤りの確率を変えると…；evidence-pitfalls.md § 送りありキーにローマ字の類似度を当てると、送りあり後回しの意図が逆になる
- **Confidence**: high

### 並べ方を変える場所

- **Decision**: `libsekka/src/context.rs` の `lookup_dictionary` の中の `symspell_hits` のソート（キー単位、`context.rs:2270-2293`）だけを変える。キー単位の並べ替えなので、同じキーの中の候補の辞書順（`realistic_mock_dictionary` の 缶・勘・間・感・観、Ato の 元・基）はそのまま残る。tier1 の score（`SYMSPELL_TIER_SCORE = 1.0`）、`sort_candidates`（`candidate.rs:154-167`）、`merge_candidate`、tier2 には触れない。上の英語のコメント（本家準拠の説明）は新しい基準と理由（本家から離れた点を含む）に書き直す。
- **Runner-up**: (1) `sort_candidates` に比較を足す — `last_selected` より前に置くと D-191・D-145 の単体テストと `e2e/test_mru_learning.py`・`e2e/test_candidate_ranking.py` が落ち、後ろでも候補単位の基準はキーの中の辞書順を崩しうる（`context.rs:3881-3932`）。(2) tier1 の score を候補ごとに変える — D-96 で退けた擬似スコア（層の区別がマジックナンバーに隠れる）の蒸し返しになり、merge の score=max の畳み方とも絡む。
- **Evidence**: evidence-pitfalls.md § tier1 の並びは「キーを集める段の並べ替え」と「sort_candidates の安定ソート」の2か所で決まり…、§ tier1 の並べ替えを変えると、既存の単体テストのうち少なくとも2本が期待値ごと動きうる、§ 学習（D-191・D-145・D-146）と段（D-144）は…構造上守られる、§ 並べ方の今の4段は、本家の2段に我々が2段を足したもの；evidence-stack.md § libsekka の単体テストは、tier をまたいで混ぜる案（e）だけが落ちる（d で lib 565 passed）
- **Confidence**: high

### 同じ表示が複数のキーから来るときの位置と学習の記録先（merge_candidate の first-wins）

- **Decision**: 受け入れる。`merge_candidate`（D-147）と `learn_pair` の「同じ段の中で最初に入った方が勝つ」（D-32・D-33）の仕組みは変えない。キーを引く順が変わるので、重複する表示の位置と、確定したときにユーザー辞書へ記録する読みは新しい順で先に来たキーになるが、これは変えない仕組みの帰結で、INTENT E3 の「1つにまとめる動きは今と同じ」に合う。多重集合は変わらない（SC3）。T001 は `lookup_dictionary` の新しい doc/コメントにこの帰結を英語で1文書き、wave review はこれを既知の挙動として読む。
- **Runner-up**: merge の畳み方を変えて記録先を今と同じに保つ — D-147 のテスト（`context.rs:3651,3700,3776`）に触れ、SC6・N3 とぶつかる。また「今と同じ記録先」は今のかな昇順の偶然に依存しており、守る価値の根拠が無い。
- **Evidence**: evidence-pitfalls.md § tier1 の押し込む順を変えると、同じ表示が複数のキーから来たときに、学習で記録する読み（learn_pair）と位置が変わる、§ tier2 の JW スコアは、tier1 と重なった表示では merge で消える；evidence-stack.md § どの案も候補の多重集合と件数を変えない（SC3）
- **Confidence**: medium

### SC1 の余裕が1枠であることの扱い

- **Decision**: 語を名指しして余裕を足すことはしない（N1、案 g を退けた理由と同じ）。SC1 の E2E は SHA256 照合済みの SKK-JISYO.L 由来のフル辞書と、空の隔離 HOME（ユーザー辞書なし）で走るので決定的であり、今の辞書で 変換 は 3（へんか の完全一致2件と、同点をかな昇順で割った へんかい（変改）の後）。辞書の更新やユーザー辞書の語で順位が動きうることは既知のリスクとして Still unknown に残す。T001 の単体テストは、末尾足しのキー・置き換えのキー・ローマ字で2文字差の末尾足し（例: 足したかなのローマ字が2文字）・送りありキーを混ぜたモック辞書で新しい並びを全列で固定する（E1 の held-out の補強）。単体テストの中で使う語・読みは自由だが、本番コードには入れない。
- **Runner-up**: 案 g（ん 優先）で余裕を2枠にする — N1 に触れうる judgment を増やし、一般の入力では良くならない。
- **Evidence**: evidence-stack.md § SC1 は語の名指しなしで満たせるが、余裕は1枠で、辞書の中身とかなの並びに頼る；`e2e/conftest.py:585-600`（SHA256 照合）
- **Confidence**: medium

### 新しい E2E（SC2・SC3）の形と、多重集合の基準線

- **Decision**: 新しいフル辞書の E2E ファイル（`fulldict` マーカー、`e2e/test_fuzzy_search.py` とは別のファイル）で、5語それぞれを隔離 fcitx5 にキーで打ち、2回目の Ctrl-J で開いた候補ウィンドウを全ページ送って候補列を集め（1ページごとに `drain_until` でフィルタキューを消費する、`e2e/test_affix_input.py:459-500` の `_候補をすべて集める` と同じ手順）、(i) SC2 の4語の位置が 629・340・72・34 より小さいこと、(ii) 5語の表示文字列の多重集合が基準線と等しいこと（件数 270・660・363・95・40 を含む）、(iii) 同じ入力を2回変換して同じ並びになること、を確かめる。多重集合の基準線は HEAD `950fadf` の libsekka で作った固定ファイル（`e2e/fixtures/` 下、5語の表示文字列のソート済みリスト、生成した SHA と手順をファイルの先頭に記録）とし、新しいビルドの出力から作ってはならない（自己参照で SC3 が空になる）。生成は disposable worktree で `950fadf` をビルドした libsekka か、T001 を cinstall する前の `.sekka-prefix` の `libsekka.so` を使う。
- **Runner-up**: 件数だけを固定する — SC3 は多重集合を要求しており、件数が同じで中身が入れ替わる退行を見逃す。内部 API（ctypes）で測る — N6 に反する。
- **Evidence**: evidence-pitfalls.md § SC2・SC6 のテストを書くときの落とし穴（ページ単位の読み取り・書き換えてよい箇所の範囲）；evidence-stack.md § どの案も候補の多重集合と件数を変えない（SC3）；INTENT SC2・SC3・N6
- **Confidence**: high

### 遅延の確かめ方と計算の置き場所

- **Decision**: 新しい合否付きの遅延テストは足さない。project Verify の `e2e/test_full_dict_latency.py`（Kanji は tier1 が 111 キー・565 語の重い入力で、新しい比較を通る）と `e2e/test_realtime_guide.py` の GUIDE-05（打鍵ごとの再計算、`Ka`・`Kan` の最悪の大きさを含む）で十分とする。stack の実測で増分は中央値 0.05ms 以下（揺れ約 0.3ms の中）、最大 2.6ms 以下、閾値は 100ms。実装は比較関数の中で毎回 `kana_to_hepburn` を呼ばず、読みのローマ字は1回、キーのローマ字はキーごとに1回だけ作る（`sort_by_cached_key` かキーと一緒に前計算）。表や索引は足さない（RSS の余裕 約4.8MB に当たらない）。新しい SC2 の E2E が Ctrl-J の時間を記録専用の行で出すのは任意。
- **Runner-up**: Henka・Jika を遅延テストに足す — 合否に入れると既存テストの変更・追加の判断が SC6 の範囲と紛れ、実測の増分は揺れの中で情報が無い。
- **Evidence**: evidence-stack.md § 遅延の増分は 0.05ms 以下で、測りの揺れ（約 0.3ms）より小さい；evidence-pitfalls.md § 遅延のテストが測るのは完全一致のある Nihongo・Kanji だけで…、§ 並べ方の費用は「キーの数」で数えれば最悪でも約300で…
- **Confidence**: medium

## For the planner

- **Wave-1 blockers**: (1) C ABI 経路で測った順位（Henka 3・Jika 19・Shinbu 2・Setsume 0・Benkyo 0）が、隔離 fcitx5 経由の候補ウィンドウでも同じになるか — 未確認なので wave 1 で E2E を通して確かめる。(2) 多重集合の基準線は T001 の cinstall より前に HEAD `950fadf` の libsekka から採る（後からでは採れない／自己参照になる）。(3) 既存の単体テスト `symspell_sorts_okuri_ari_keys_last_within_the_same_distance`（`context.rs:4118-4141`）と `realistic_mock_dictionary` の全列比較（`context.rs:3881-3932`）が期待値を変えずに通ること — stack の試作では d で通ったが、本実装で崩れたら SC6・N3 に当たるので並べ方を直す（期待値を直さない）。
- **Walking skeleton**: 1つの wave に2つの task。T001（libsekka）が `lookup_dictionary` の tier1 のキーの比較を Decision のとおりに変え、新しい並びを固定する単体テスト（末尾足し・置き換え・2文字差の末尾足し・送りあり・`#` や ASCII を含むキーでパニックしない・決定性）と英語の doc/コメントを足す。T002（`e2e/`・README、T001 に依存、files は重ならない）が多重集合の基準線の固定ファイルを作り、`test_脱落_Henka…` の `xfail` の印と理由だけを外し、`test_埋没_Henka…` を新しい位置で確かめる形に書き換え、SC2・SC3 の新しいフル辞書 E2E を足し、README 日英の #13・#14 を直し、DOCS-AUDIT.md の #13・#14 の Planned を T002 にする（Planned の書き込みは plan の担当）。版は上げない。
- **Pitfalls → tasks**: 送りありキー（かんj → `kanj`）がローマ字の距離で偽に近く出る → T001 は送りあり後ろの段をローマ字の基準より前に残す。`kana_to_hepburn` はひらがな以外（`#`・ASCII）をそのまま通す → T001 はパニックしない・決定的であることを単体テストで確かめる（FFI のパニック禁止）。比較関数の中でローマ字を作り直すと O(n log n) 回になる → T001 はキーごとに1回だけ作る。候補単位の比較や `sort_candidates` の変更は学習・キー内の辞書順のテストを壊す → T001 はキー単位の `symspell_hits` のソートだけを変える。重複表示の位置と学習の記録先が新しい順に従って変わる → T001 のコメントに書き、wave review は既知として読む。`candidates_from_client_side_ui` は表示中の1ページ（7件）しか返さず、フィルタキューは bufsize=64 → T002 は全ページを1ページずつ `drain_until` で集める。多重集合の基準線を新しいビルドから作ると SC3 が空になる → T002 は `950fadf` の libsekka で作る。SC6 の範囲外の既存テストの期待値を変えない（N3）→ T001・T002。task の files は M013 の教訓（`.project/LESSONS.md`）どおり、打鍵する箇所・候補の位置を見る E2E から洗い出す（`test_fuzzy_search.py`・`test_candidate_paging.py`・`test_hint_narrowing.py`・`test_candidate_ranking.py`・`test_mru_learning.py` は相対位置か完全一致の語で固定していて変わらない見込み — stack・pitfalls の確認）。

## User rulings

- 「1. (a) 2. (a) 3. (a) 4. そのまま」、下書き（SC6 の `test_埋没_Henka…` の書き換えの例外、E2 の扱い、E1〜E9・N1〜N8 の推奨のとおり）に「approve」（2026-11-30、define、INTENT.md）
- 「2. #13 fix-doc, #14 fix-doc」（2026-11-30、define、DOCS-AUDIT.md User rulings）
- 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ、INTENT Scope out）
- 本 synthesis での新しい NEEDS-USER は無い

## Still unknown

- 辞書の更新やユーザー辞書の語（へんかい の語が増える、へんか の完全一致が増える）で Henka の 変換 が上位5件を外れうる — accept risk（今の固定辞書の E2E では決定的。外れたら新しい milestone で扱う）
- 末尾足しのキー自体が数十〜数百ある短い読み（`Sou`・`Kan`・`Ken`）と、末尾の子音止め（`Kaish`・`Denw`）は d でも埋没が残る — accept risk（INTENT の範囲は末尾1かな落ちの5語。頻度の無い辞書では割れない）
- 確定で記録される読みが変わる語の数 — accept risk（合否に出ない。上の Decision）
- 完全一致の無い入力の約半分で第1候補が変わることを、利用者向けに README へ書くか — 不要とする（INTENT Scope の README は #13・#14 だけ、N8。`libsekka/README.md` の「4段構造で本家に準拠」は段の説明として今も正しい）。wave review で記述との食い違いが見つかれば plan の patch で扱う
- fcitx5 経由の E2E での5語の順位 — wave-1 で確かめる（T002）
