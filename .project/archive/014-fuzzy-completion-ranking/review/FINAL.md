# Final Review — fcitx5-sekka M014（fuzzy-tier1-order）

Reviewed HEAD: 98d3149c6439d36f1ce257422f094242d016d4b0
Overall verdict: pass

検査の方式: verify sidecar `gsd-path-verify/review-final`（98d3149 のクリーンなチェックアウト）で、`git diff 950fadf 98d3149` と製品ファイル・テスト・README を読んだ。project Verify は再実行していない。その証拠は orchestrator の記録 `.project/build/verify-ledger.jsonl` の最後の行（commit 98d3149c6439d36f1ce257422f094242d016d4b0、exit_code 0、result pass）と `.project/review/final-gap-1.md`（pass）。キー入力の面の Walkthrough は、その記録の E2E（`SEKKA_E2E_REQUIRE_FULLDICT=1` の下で隔離 fcitx5 に DBus でキーを送り、候補ウィンドウの `UpdateClientSideUI` を読むテスト）が各手順をそのまま行っているので、そのテスト名と出力で代える。不足する手順は無かったので E2E は追加で走らせていない。

## Success criteria

### SC1 — Henka: キー入力で `Henka` Ctrl-J と打つとプリエディットは 変化（今と同じ）、続けて Ctrl-J で開く候補ウィンドウの先頭5件に 変換 がある。`e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は判定（関数本体）を1文字も変えず、`xfail` の印とその理由だけを外して、フル辞書（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で通る。

- **Verdict**: met
- **Surface**: キー入力（選び直しの候補ウィンドウに並ぶ候補の順）
- **Check**: Walkthrough 1（`Henka` → Ctrl-J でプリエディット 変化 → Ctrl-J で候補ウィンドウの先頭5件に 変換）を、記録済みのフル辞書 E2E `test_脱落_Henkaでは変換が上位5件に含まれる`（`_reselect_candidates` が隔離 fcitx5 に `Henka` と Ctrl-J 2回を送り、候補ウィンドウの1ページ目を `texts[:5]` で判定）と `test_埋没_Henkaでは変換が候補列から消えていない`（1回目の Ctrl-J の `UpdateFormattedPreedit` が `[("変化", 0)]`）で確認。`git diff 950fadf 98d3149 -- e2e/test_fuzzy_search.py` を読んだ。E1: `cargo test` の記録出力。N1: `git diff 950fadf 98d3149 -- libsekka/src | grep '^+' | grep -E 'へん|じか|しんぶ|せつめ|べんきょ|Henka|Jika|Shinbu|Setsume|Benkyo|変換|時間|新聞|説明|勉強'`。N5: `git diff --stat 950fadf 98d3149 -- fcitx5-sekka/src`
- **Observed**: ledger（98d3149、exit 0）に `SEKKA_E2E_REQUIRE_FULLDICT=1` の下で `test_fuzzy_search.py .......`（7件 pass、xfail 無し）と `364 passed in 526.97s`。候補ウィンドウ（Ctrl-J 2回目の `UpdateClientSideUI`）の先頭5件に 変換 があり、1回目の Ctrl-J のプリエディットは 変化。diff は `@pytest.mark.xfail(strict=True, reason=(...))` の削除だけで、`def test_脱落_Henka…` の本体（`_reselect_candidates(session, "Henka")`、`assert "変換" in texts[:5]`）は変更無し。E1（held-out）: ledger の `cargo test` に `test context::tests::the_symspell_order_is_deterministic ... ok` と `test context::tests::symspell_ties_under_the_new_order_fall_back_to_ascending_kana_key ... ok`、全体 `test result: ok. 568 passed; 0 failed; 1 ignored`。新しいソートの最後の段は `key.clone()`（かなキー昇順）。N1（judgment）: 製品コードの変更は `symspell_hits.sort_by_cached_key` の比較タプル（距離 → 送りあり後 → 末尾に1かな足したキーを先 → `strsim::levenshtein(stem_hepburn, kana_to_hepburn(key))` → 長さの差 → かなキー）だけで、grep は0件。語・読みの名指しも例外表も無く、読みとローマ字の一般的な性質だけで決まる。N5（judgment）: `fcitx5-sekka/src` の diff は空。並べ方の変更は `libsekka/src/context.rs` の中だけで、fcitx5-sekka は libsekka の順をそのまま写す
- **Reference**: `/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行、98d3149）、`e2e/test_fuzzy_search.py`（`test_脱落_Henka…`・`test_埋没_Henka…`）、`libsekka/src/context.rs`（`sort_by_cached_key` のタプル、`the_symspell_order_is_deterministic`）、PLAN.md `## Held-out checks` E1
- **Finding**: none
- **Fix direction**: none

### SC2 — 同じ類の4語: キー入力で次の各入力を2回変換して開く候補ウィンドウで、狙う語の位置（0始まり）が HEAD `950fadf` の実測より小さい（同じ位置は不合格）。`Jika` の 時間 が 629 より前、`Shinbu` の 新聞 が 340 より前、`Setsume` の 説明 が 72 より前、`Benkyo` の 勉強 が 34 より前。フル辞書の E2E で固定する。

- **Verdict**: met
- **Surface**: キー入力（選び直しの候補ウィンドウに並ぶ候補の順）
- **Check**: Walkthrough 2（4語で Ctrl-J 2回 → Ctrl-N で最後のページまで送り、狙う語の位置を 629・340・72・34 と比べる）を、記録済みのフル辞書 E2E `e2e/test_fuzzy_reselect_order.py::test_末尾1かな落ちの選び直しは候補を消さずに狙う語を前に並べる`（parametrize 5語）で確認。テスト本体を読んだ。N6: 位置を読む経路を確認
- **Observed**: ledger（98d3149、exit 0）に `test_fuzzy_reselect_order.py .....`（5件 pass）。テストは `sekka_session_factory(dict_path=fulldict_db)` の隔離 fcitx5 にローマ字と Ctrl-J 2回を送り、`UpdateClientSideUI` を Ctrl-N で `hasPrev` が偽になるまで集めた全候補列から位置を取り、`assert 位置 < 前の位置`（厳密な小なり、E5）で判定する。N6（judgment）: 位置は SC1 と同じフル辞書の隔離 fcitx5 の候補ウィンドウから読み、内部 API や別の辞書は使っていない（`inspect-candidates` は基準線の作成スクリプト `e2e/make_fuzzy_reselect_baseline.py` にだけ使う）
- **Reference**: `e2e/test_fuzzy_reselect_order.py:89-169`、`/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行）
- **Finding**: none
- **Fix direction**: none

### SC3 — 候補を消さない: SC1・SC2 の5つの入力それぞれで、選び直しの候補の表示文字列の多重集合（件数を含む）が HEAD `950fadf` と同じ（件数は Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）。変わるのは並びだけ。SymSpell の段に件数の上限を設けない（D-97 のまま）。

- **Verdict**: met
- **Surface**: キー入力（選び直しの候補ウィンドウに並ぶ候補の順）
- **Check**: Walkthrough 3（5語の全ページの候補を集め、件数と中身を `e2e/fixtures/fuzzy-reselect-baseline.json` と比べる）を、記録済みの同じ E2E（`sorted(first) == expected_sorted`、`baseline["source_commit"].startswith("950fadf")`）で確認。`python3 -c` で fixture の `source_commit` と各語の件数を読んだ。context.rs の diff で件数の上限の経路を読んだ
- **Observed**: fixture は `source_commit` 950fadf67de578df4ed6fd5cdf5aef4390938872、件数 `{'Henka': 270, 'Jika': 660, 'Shinbu': 363, 'Setsume': 95, 'Benkyo': 40}`。E2E は候補ウィンドウ全ページのソート列が fixture と一致することを5語で判定し、ledger で5件 pass。wave-1 レビューは `git archive 950fadf libsekka` を別にビルドした `inspect-candidates` で fixture を独立に再生成し5語とも一致を確かめている。libsekka の変更はソートのキーだけで候補の追加・削除の経路は無く、ledger で `no_cap_is_placed_on_the_symspell_count ... ok`（D-97）
- **Reference**: `e2e/fixtures/fuzzy-reselect-baseline.json`、`e2e/test_fuzzy_reselect_order.py:144-163`、`.project/review/wave-1.cycle1.md`（T002/AC3）
- **Finding**: none
- **Fix direction**: none

### SC4 — 今の並びの決まりを保つ: 完全一致の候補はいつもあいまい一致の候補より前（D-144）。最近選んだ（学習した）候補はその段の先頭に来る（D-191）。完全一致がある入力の第1候補は変わらない（`Henka` → 変化 など）。既存の E2E が固定している第1候補（`Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は ほか）は変わらない。同じ入力を2回変換すると同じ並びになる。

- **Verdict**: met
- **Surface**: キー入力（選び直しの候補ウィンドウに並ぶ候補の順）
- **Check**: Walkthrough 1（`Henka` の第1候補 変化）、3（2回変換して同じ並び）、4（`Nihogno`・`Nihonngo`・`Kanzi`・`Konnitiha` の第1候補）を記録済み E2E で確認。`git diff --stat 950fadf 98d3149 -- libsekka/src/candidate.rs fcitx5-sekka/src fcitx5-sekka/test libsekka/tests e2e/conftest.py` と `e2e/test_fuzzy_search.py` の diff を読んだ
- **Observed**: `candidate.rs`（`sort_candidates`: 段 D-144 → 学習 D-191 → tier → score）は diff が空で未変更、その単体テストを含む `cargo test` は ledger で `568 passed; 0 failed`。既存 E2E の期待値は SC6 の2か所以外は変わらず、`test_fuzzy_search.py` の第1候補を固定するテスト（`Nihogno`・`Nihonngo`・`Kanzi`・`Konnitiha`・`Shizengengos`）を含めて `364 passed`、ctest `100% tests passed, 0 tests failed out of 120`。`Henka` の第1候補は1回目の Ctrl-J で 変化（`test_埋没_Henka…`）、全候補列の先頭も `collected[0] == "変化"`。`test_fuzzy_reselect_order.py` は同じ入力を BackSpace で捨てて2回集め `first == second` を5語で判定し pass
- **Reference**: `libsekka/src/candidate.rs`（未変更）、`e2e/test_fuzzy_search.py`、`e2e/test_fuzzy_reselect_order.py:159`、ledger の最後の行
- **Finding**: none
- **Fix direction**: none

### SC5 — README: `fcitx5-sekka/README.md` の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」（`:37` 付近）に「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」旨の例外があり、同じ README の Ctrl-J の直後の記述（`:70-71` 付近）と食い違わない。`README.en.md` の対応する箇所（`:40-41` 付近、`:79-80` 付近）も同じ内容。DOCS-AUDIT #13・#14 の Planned が担当の task 番号になる。

- **Verdict**: met
- **Surface**: README（`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）
- **Check**: Walkthrough 1・2 を sidecar で実施: `sed -n 30,45p` と `sed -n 66,76p fcitx5-sekka/README.md`、`sed -n 36,46p` と `sed -n 78,86p fcitx5-sekka/README.en.md` を読み、`grep -nE '^\| *#?1[34] ' .project/research/DOCS-AUDIT.md`。N8: `e2e/test_staged_kana_switch.py` の `test_切り替えた後のCtrlJは切り替えた候補を選んだ状態で選び直しを始める` を読んだ
- **Observed**: `README.md:37-39`「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる。ただし、Ctrl-J で第1候補を置いた直後に Ctrl-U・Ctrl-I・Ctrl-K で表示を替えてから開いたときは（後述）、替えた候補を選び、その候補のあるページを開く。」、`:72-73`「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」と合う。`README.en.md:41-44`「The exception is when the display was switched with Ctrl-U, Ctrl-I or Ctrl-K right after Ctrl-J placed the first candidate (see below): then the switched candidate is selected and the window opens on the page that holds it.」、`:82-83`「Pressing Ctrl-J next starts reselection with the switched candidate selected.」と合い、日英は同じ内容。DOCS-AUDIT の User rulings 表 #13・#14 の Planned は `T002`。N8（judgment）: 足した例外は `test_staged_kana_switch.py` が確かめる動き（Ctrl-K の後の Ctrl-J で候補ウィンドウが開き `candidates[cursor] == "カンジ"`、同テストは ledger で `test_staged_kana_switch.py ................` pass）の範囲内で、実装に無い動きは書いていない。日英の食い違いも無い
- **Reference**: `fcitx5-sekka/README.md:37-39,72-73`、`fcitx5-sekka/README.en.md:41-44,82-83`、`.project/research/DOCS-AUDIT.md:758-759`、`e2e/test_staged_kana_switch.py:205-226`
- **Finding**: none
- **Fix direction**: none

### SC6 — project Verify（M013 と同じコマンド、`.project/archive/013-candidate-window-paging/plan/PLAN.md`）がレビュー対象 HEAD ですべて通る。既存のテストの期待値を変えてよいのは、`test_脱落_Henka…` の `xfail` の印と理由を外す所と、`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する`（rank 262 のページを見る）を「変換 が候補列から消えていない」ことを新しい位置で確かめる形に書き換える所だけ。

- **Verdict**: met
- **Check**: project Verify は再実行せず、orchestrator の記録（ledger の最後の行）と `final-gap-1.md` を確認。N3: `git diff --stat 950fadf 98d3149 -- . ':!.project'` と `git diff 950fadf 98d3149 -- e2e/test_fuzzy_search.py`、`git diff --stat 950fadf 98d3149 -- fcitx5-sekka/test libsekka/tests`。N4: `grep -rn 'dbus-run-session\|\.config/fcitx5' e2e/test_fuzzy_reselect_order.py e2e/make_fuzzy_reselect_baseline.py e2e/test_fuzzy_search.py`
- **Observed**: ledger の最後の行は commit 98d3149c6439d36f1ce257422f094242d016d4b0、exit_code 0、result pass。tools/tests `60 passed`、`cargo test` 全 `test result: ok`（lib 568 passed・1 ignored）、clippy・fmt は `&&` 連鎖の中で通過、ctest `100% tests passed, 0 tests failed out of 120`、E2E `364 passed in 526.97s`（xfail 無し）。`final-gap-1.md` は Gap verdict: pass。N3（judgment）: 製品外の変更は `libsekka/src/context.rs`・`e2e/test_fuzzy_search.py`・新規 `e2e/test_fuzzy_reselect_order.py`・`e2e/make_fuzzy_reselect_baseline.py`・`e2e/fixtures/fuzzy-reselect-baseline.json`・README 日英だけで、`fcitx5-sekka/test`・`libsekka/tests` は diff が空。`test_fuzzy_search.py` の期待値の変更は `test_脱落_Henka…` の xfail 印と理由の削除と、`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する` を `test_埋没_Henkaでは変換が候補列から消えていない`（全ページを集め `"変換" in collected`、第1候補 変化 も確認）に書き換えた所だけで、ほかはモジュール docstring と節コメント。`xfail`・`skip`・`#[ignore]`・`#[allow]` の追加は無い。N4（judgment）: 新しい E2E は `e2e/conftest.py` の `sekka_session_factory`（自前の dbus-daemon、専用 HOME・XDG）だけを使い、grep は該当がモジュール docstring の「実デスクトップの fcitx5 には触れない」等の説明だけで `dbus-run-session` の使用・`~/.config/fcitx5` への書き込みは無い。project Verify の E2E は `--basetemp=/tmp/sekka-e2e-final` で隔離ハーネスを通る
- **Reference**: `/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl`（最後の行）、`/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md`、PLAN.md `Project verify`
- **Finding**: none
- **Fix direction**: none

## What the gates can and cannot prove

- 証明できること: レビュー対象 HEAD 98d3149 で project Verify 全体（tools/tests・cargo test/clippy/fmt・ctest・フル辞書の E2E 364件）が通り、5語の順位・多重集合・2回の並びの一致・Henka の上位5件が隔離 fcitx5 の候補ウィンドウ経由で判定されたこと。
- 証明できないこと: 5語以外の、完全一致の無い入力の第1候補の変化（E2 で「変わってよい」と裁定済み）の良し悪し。実デスクトップのアプリでの見た目（隔離 fcitx5 の DBus 信号で代えている）。
