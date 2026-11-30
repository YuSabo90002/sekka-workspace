# Review — wave 1, cycle 1

Reviewed HEAD: f4ba31b7150d889710a00382f8487a3d008df597

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の方式: reconstructed product（verify sidecar `gsd-path-verify/wave-1-cycle-1`、f4ba31b のクリーンなチェックアウト）。T001 は base `03de5064dc810d65a2877ccf2f172041b3ef42d0`、landing `55e8d8dee5f1af004db53b391a793308ddf8f04d`（親 = base）。T002 は base `b9211168be30418e6ec23e97db2aa73d8210ca5a`、landing `c9c16f429b3620ce53c58f6dc933eb9662b40b43`（親 = base）。f4ba31b と c9c16f4 の差は `.project/build/verify-ledger.jsonl` の1行だけで、製品のファイルは T002 の isolated product と同じ。Verify の証拠は各 task の Log の orchestrator Verify と `.project/build/verify-ledger.jsonl`（どちらも exit_code 0）。task の Verify と project Verify は再実行していない。

## T001 — libsekka の tier1（SymSpell の段）のキーの並べ方を「末尾足しを先 → Hepburn の距離」にし、新しい並びを単体テストで固定する: pass

- ✅ T001/AC1 — `libsekka/src/context.rs` の `symspell_hits.sort_by_cached_key` のタプルが (距離, `roman_index::ends_with_ascii_alpha(key)`, `!is_extension`（`key_len == stem_kana_len + 1 && key.starts_with(stem_kana)`）, `strsim::levenshtein(&stem_hepburn, &kana_to_hepburn(key))`, `key_len.abs_diff(stem_kana_len)`, `key.clone()`) で、Interface contract の順と一致。新しい `symspell_tier_1_full_order_on_a_mixed_dictionary` は読み かさ で `extension_i`（かさい）→ `extension_ne`（かさね）→ `substitution_su` → `substitution_shi` → `deletion` → `okuri_ari` を `assert_eq!` で固定。950fadf の並べ方（長さの差が先）ならかし・かす（長さの差0）が先に来るので落ちることを手で確かめた。ledger の名指し5本が `test result: ok. 5 passed`
- ✅ T001/AC2 — E1（held-out）: `symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key` が かさお・かさえ・かさい・かさあ（すべて末尾足し・Hepburn 距離1・長さの差1で同点）を かな昇順 `A_last_display, B, C, D` に固定し、2回引いて同じ並びを確かめる。`the_symspell_order_is_deterministic` は diff で変更なし、名指し5本の実行に含まれ ok
- ✅ T001/AC3 — T001 の diff の削除行は旧ソート本体とその上のコメントだけで、既存テストの期待値・`#[ignore]`・`#[allow]` の追加・変更は無い（`git diff 950fadf f4ba31b -- libsekka/src` で assert の削除行 0）。`candidate.rs`（`sort_candidates`）は未変更。ledger の T001 Verify で `cargo test` 全体が exit 0（lib は 5 passed/564 filtered out の内訳から 569 件中 ignored 1 の既存と整合）
- ✅ T001/AC4 — `symspell_order_handles_non_kana_keys_without_panicking` が かさ#・#さ・かa・かさb を含む辞書で2回引いて同じ並びと、`extension_i` の存在を確かめる。名指し5本に含まれ ok
- ✅ T001/AC5 — ソート上の英語コメントが6段の基準、本家からの離脱点（長さの差の前に2段を挿入）、送りあり後ろをローマ字の段より前に残す理由、first-wins の帰結（`merge_candidate` と `learn_pair`）を書いている。`stem_hepburn` はソート前に1回、キーの Hepburn は `sort_by_cached_key` でキーごとに1回。clippy・fmt は Verify の `&&` 連鎖の中で exit 0
- ✅ T001/IF1 — 候補列は `lookup_dictionary` の結果のまま C ABI を通る。`libsekka/src/capi.rs` は diff に無く、関数とシグネチャは未変更
- ✅ T001/IF2 — 段の順（tier0 → tier1 → tier2）と学習の先頭（D-144・D-191・D-146）は `candidate.rs` の `sort_candidates` が担い、未変更。その単体テストを含む `cargo test` が exit 0
- ✅ T001/IF3 — `sort_by_cached_key` のタプルが 距離 → 送りあり後ろ → 末尾足し先 → Hepburn の Levenshtein → 文字数の差 → かなキー の順。ソートはキー単位なので同じキー内の候補は辞書の順（`symspell_tier_1_full_order_on_a_mixed_dictionary` が全列で固定）
- ✅ T001/IF4 — 変更は `symspell_hits` の順列だけで、950fadf から独立に再生成した基準線と新しい E2E の多重集合が5語とも一致（下の SC3）。決定性は E1 の単体テストと `the_symspell_order_is_deterministic` が保つ
- ✅ N1（judgment）— 製品コードの変更は比較タプルだけで、語・読み・特定のかなのリテラルを含まない（測る5語は単体テストにも製品コードにも無い）
- ✅ N5（judgment）— T001 の変更は `libsekka/src/context.rs` と task ファイルだけ

Warnings (non-blocking):
- task Log の orchestrator Verify の tail は clippy の出力だけだが、ledger の exit_code 0 と `&&` 連鎖、ledger 内の `5 passed` の行で全段の通過を確かめた。

Contract violations (blocking):
- なし（変更パスは `libsekka/src/context.rs` と task ファイル。task ファイルの変更は `status`・`agent`・`base` と Log の追記だけ）

## T002 — 候補ウィンドウで5語の順位と候補の多重集合を確かめる E2E を足し、Henka の xfail を外して埋没のテストを書き換え、README 日英の: pass

- ✅ T002/AC1 — `e2e/test_fuzzy_search.py` から `@pytest.mark.xfail(strict=True, reason=…)` だけが消え、`def test_脱落_Henka` から次の2空行までの本体は `git show 950fadf:e2e/test_fuzzy_search.py` と一致（Verify と同じ比較を sidecar で再実行して True）。ledger の T002 Verify は `SEKKA_E2E_REQUIRE_FULLDICT=1` の下で `test_fuzzy_search.py .......` と `364 passed`（xfailed 0）
- ✅ T002/AC2 — `e2e/test_fuzzy_reselect_order.py` が `sekka_session_factory(dict_path=fulldict_db)` で隔離 fcitx5 を起動し、Ctrl-J を2回押して `UpdateClientSideUI` を Ctrl-N で全ページ集め（`hasPrev` 偽で1周の終わり）、`位置 < 前の位置`（629・340・72・34、同じ位置は不合格）を Jika・Shinbu・Setsume・Benkyo で判定。ledger で `test_fuzzy_reselect_order.py .....`（5件 pass）
- ✅ T002/AC3 — 同じテストが `sorted(first) == baseline["candidates"][romaji]` と `source_commit.startswith("950fadf")` を判定。基準線は `source_commit` 950fadf67de578df4ed6fd5cdf5aef4390938872、件数 270・660・363・95・40。自己参照でないことを独立に確かめた: `git archive 950fadf libsekka` をスクラッチで `nix develop` の中でビルドし、SHA256 c791f578…7e40 の SKK-JISYO.L を `sekka-dict-tool convert` した辞書で `inspect-candidates Henka Jika Shinbu Setsume Benkyo` を流すと、狙う語の位置が 262・629・340・72・34（旧並び）で、5語ともソート列が fixture と完全一致
- ✅ T002/AC4 — 同じテストが2回集めて `first == second` を判定（BackSpace で捨てて学習を足さない）。`test_fuzzy_search.py` の他のテスト（`Nihogno`・`Nihonngo`・`Kanzi`・`Konnitiha`・`test_途中停止_Shizengengos…`）は diff で未変更で、ledger で同ファイル7件 pass。書き換えた `test_埋没_Henkaでは変換が候補列から消えていない` は第1候補 変化 のプリエディット確認を残し、全ページを集めて `collected[0] == "変化"` と `"変換" in collected` を判定
- ✅ T002/AC5 — `fcitx5-sekka/README.md:38-39` に「Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは（後述）、替えた候補を選び、その候補のあるページを開く」が加わり、`:72-73`「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」と整合。`README.en.md:41-44` に同じ例外（switched candidate is selected and the window opens on the page that holds it）が加わり `:82-83` と整合。日英の内容は同じ。DOCS-AUDIT の User rulings 表 #13・#14 の Planned は T002
- ✅ T002/AC6 — T002 Verify の後半は PLAN.md の Project verify と同一の連鎖で、ledger の exit_code 0（tools/tests 通過、cargo test・clippy・fmt 通過、`100% tests passed, 0 tests failed out of 120`、`364 passed`）。期待値の変更は2か所だけ（下の N3）で、Log に記録あり
- ✅ T002/IF1 — E2E は C ABI を経て fcitx5-sekka の候補ウィンドウに写った順をそのまま読む。fcitx5-sekka のソースと C ABI は未変更
- ✅ T002/IF2 — 段と学習の決まりは未変更の `sort_candidates` が担い、既存 E2E（第1候補の固定を含む）が期待値そのままで `364 passed`
- ✅ T002/IF3 — tier1 のキー順は T001 が実装し、その効果を候補ウィンドウで Henka 変換・4語の位置として確かめた（ledger で `test_fuzzy_reselect_order.py .....`、`test_fuzzy_search.py .......`）
- ✅ T002/IF4 — 多重集合と件数の一致（基準線）と2回変換して同じ並び（`first == second`）を新しい E2E が判定し pass
- ✅ N3（judgment）— `git diff 950fadf f4ba31b` の変更範囲は `libsekka/src/context.rs`・`e2e/test_fuzzy_search.py`・新規3ファイル・README 日英だけ。`libsekka/tests`・`fcitx5-sekka/test`・ほかの `e2e/` は未変更。`test_fuzzy_search.py` の期待値の変更は `test_脱落_Henka…` の xfail 印の削除と `test_埋没_Henka…` の書き換えだけ（ほかはモジュール docstring と節コメント）。`xfail`・`skip`・`#[ignore]`・`#[allow]` の追加は無い
- ✅ N4（judgment）— 新しい E2E は `sekka_session_factory`（`e2e/conftest.py` の隔離ハーネス）だけを使い、`dbus-run-session`・`~/.config/fcitx5` への言及は無い
- ✅ N5（judgment）— T002 の変更に `fcitx5-sekka/src/` は無い（README 2つだけ）
- ✅ N6（judgment）— SC2 の位置は隔離 fcitx5 の `UpdateClientSideUI` から読む。`inspect-candidates` は基準線の多重集合の作成にだけ使う
- ✅ N8（judgment）— 足した例外は `e2e/test_staged_kana_switch.py` の Ctrl-J 後の切り替えの挙動と README 既存の `:72-73` の記述の範囲内で、日英が同じ

Warnings (non-blocking):
- `test_脱落_Henka…` の docstring に「xfailマーカーと理由のみを足してある」が残るが、SC1 が関数本体の1文字不変を要求するための帰結で、モジュール docstring 側で事実を更新している。

Contract violations (blocking):
- なし（変更パスは files の6つと task ファイル。task ファイルの変更は `status`・`agent`・`base` と Log の追記だけ）

## Intent coverage

### SC1 — Henka: キー入力で `Henka` Ctrl-J と打つとプリエディットは 変化（今と同じ）、続けて Ctrl-J で開く候補ウィンドウの先頭5件に 変換 がある。`e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は判定（関数本体）を1文字も変えず、`xfail` の印とその理由だけを外して、フル辞書（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で通る。: pass
- ✅ xfail 印の削除のみで本体は 950fadf と一致（sidecar で比較 True）。ledger の T002 Verify（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で `test_fuzzy_search.py` 7件 pass・`364 passed`・xfailed 0。第1候補 変化 は書き換えた `test_埋没_Henka…` が同じ実行で確かめる。E1（held-out）: `the_symspell_order_is_deterministic` と `symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key` が T001 Verify の名指し実行 `5 passed` に含まれる。N1: 製品コードに語・読みのリテラル無し。N5: `fcitx5-sekka/src/` 未変更

### SC2 — 同じ類の4語: キー入力で次の各入力を2回変換して開く候補ウィンドウで、狙う語の位置（0始まり）が HEAD `950fadf` の実測より小さい（同じ位置は不合格）。`Jika` の 時間 が 629 より前、`Shinbu` の 新聞 が 340 より前、`Setsume` の 説明 が 72 より前、`Benkyo` の 勉強 が 34 より前。フル辞書の E2E で固定する。: pass
- ✅ `e2e/test_fuzzy_reselect_order.py` の `assert 位置 < 前の位置`（厳密な小なり、E5）が4語で判定され、ledger で5件 pass。950fadf の値 629・340・72・34 は独立に再ビルドした 950fadf の `inspect-candidates` で再現した。N6: 位置は候補ウィンドウ（`UpdateClientSideUI`）から読む

### SC3 — 候補を消さない: SC1・SC2 の5つの入力それぞれで、選び直しの候補の表示文字列の多重集合（件数を含む）が HEAD `950fadf` と同じ（件数は Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）。変わるのは並びだけ。SymSpell の段に件数の上限を設けない（D-97 のまま）。: pass
- ✅ fixture は 950fadf から独立に再生成したソート列と5語とも完全一致（件数 270・660・363・95・40）。E2E が候補ウィンドウ全ページのソート列と fixture の一致を判定し pass。T001 の変更は `symspell_hits` の並べ替えだけで、直後の「D-97: no cap on the count」の経路は未変更

### SC4 — 今の並びの決まりを保つ: 完全一致の候補はいつもあいまい一致の候補より前（D-144）。最近選んだ（学習した）候補はその段の先頭に来る（D-191）。完全一致がある入力の第1候補は変わらない（`Henka` → 変化 など）。既存の E2E が固定している第1候補（`Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は ほか）は変わらない。同じ入力を2回変換すると同じ並びになる。: pass
- ✅ `candidate.rs`（`sort_candidates`、D-144・D-191・D-146）は未変更で、その単体テストを含む `cargo test` が T001・T002 の Verify で exit 0。既存 E2E の期待値は未変更のまま ctest 120/120・E2E 364 passed（第1候補を固定する `test_fuzzy_search.py` の各テストを含む）。2回変換して同じ並びは新しい E2E の `first == second` と E1 の単体テストで確かめた

### SC5 — README: `fcitx5-sekka/README.md` の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」（`:37` 付近）に「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」旨の例外があり、同じ README の Ctrl-J の直後の記述（`:70-71` 付近）と食い違わない。`README.en.md` の対応する箇所（`:40-41` 付近、`:79-80` 付近）も同じ内容。DOCS-AUDIT #13・#14 の Planned が担当の task 番号になる。: pass
- ✅ `README.md:38-39` と `README.en.md:41-44` に同じ例外があり、それぞれ `:72-73`・`:82-83` と整合。DOCS-AUDIT.md の User rulings 表 #13・#14 の Planned は `T002`。N8: 実装（`test_staged_kana_switch.py` が確かめる挙動）に無い動きは書いていない

### SC6 — project Verify（M013 と同じコマンド、`.project/archive/013-candidate-window-paging/plan/PLAN.md`）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、`test_脱落_Henka…` の `xfail` の印と理由を外す所と、`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する`（rank 262 のページを見る）を「変換 が候補列から消えていない」ことを新しい位置で確かめる形に書き換える所だけ。: pass
- ✅ T002 Verify の後半は PLAN.md の Project verify と同一で、T002 の isolated product（レビュー対象 HEAD f4ba31b と製品ファイルが同じ）で exit 0。期待値の変更は2か所だけ（T002 の N3 の行）。N3・N4 は上記のとおり。ship 時の project Verify の正式な実行は `prepare-final` が行う

## Summary for orchestrator

- blocked findings: なし
- repeat offenders: なし
- warnings worth a human eye: `test_脱落_Henka…` の docstring に旧い xfail の記述が残る（SC1 の本体不変の要求による。非ブロック）。T002 の `title:` は YAML の ` #` 以降がコメント扱いになり「README 日英の」で切れて読まれる（見出しはゲートに合わせてその値にした。非ブロック）
