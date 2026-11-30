---
id: T002
title: 候補ウィンドウで5語の順位と候補の多重集合を確かめる E2E を足し、Henka の xfail を外して埋没のテストを書き換え、README 日英の #13・#14 を直す
wave: 1
deps: [T001]
status: done
agent: build_T002
base: b9211168be30418e6ec23e97db2aa73d8210ca5a
worktree: null
task_branch: null
files:
  - e2e/test_fuzzy_search.py
  - e2e/test_fuzzy_reselect_order.py
  - e2e/fixtures/fuzzy-reselect-baseline.json
  - e2e/make_fuzzy_reselect_baseline.py
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T002 — 候補ウィンドウで5語の順位と候補の多重集合を確かめる E2E を足し、Henka の xfail を外して埋没のテストを書き換え、README 日英の #13・#14 を直す

## Context

T001 が libsekka の tier1（SymSpell の段）のキーの並べ方を「距離 → 送りあり後 → 末尾足しを先 → Hepburn の Levenshtein → |長さの差| → かなキー昇順」に変える（Interface contract）。C ABI 経路の実測では、2回目の Ctrl-J で開く候補列の狙う語の位置（0始まり）は Henka 変換 262→3、Jika 時間 629→19、Shinbu 新聞 340→2、Setsume 説明 72→0、Benkyo 勉強 34→0 で、候補の件数（270・660・363・95・40）と表示の多重集合は変わらない。ただし隔離 fcitx5 経由の候補ウィンドウでは未確認で、それを確かめるのがこの task（SYNTHESIS For the planner の Wave-1 blocker (1)）。`e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は `xfail(strict=True)` のままなので、T001 が land すると XPASS で落ちる。`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する` は rank 262 のページ（`262 // 7` ページ送り）を見ている。README の候補ウィンドウの記述は DOCS-AUDIT #13・#14 で stale（`fcitx5-sekka/README.md:37` の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」が、`:70-71` の「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」と食い違う。`README.en.md` は `:40-41` と `:79-80`）。

## Approach

- `e2e/test_fuzzy_search.py`（SC1・SC6）: `test_脱落_Henka…` は `@pytest.mark.xfail(...)` の印（理由の文字列を含む）だけを外す。関数本体（`def` の行から docstring・判定の最後の行まで）は1文字も変えない（Verify が HEAD `950fadf` と比べる）。`test_埋没_Henka…` は「変換 が候補列から消えていない」ことを新しい位置で確かめる形に書き換える（例: 候補ウィンドウを全ページ送って集め、変換 があることと、第1候補が 変化 のままであることを見る。位置を固定するなら新しい実測の位置で）。名前と docstring は新しい事実に合わせて直してよい。モジュールの docstring と節のコメントの「xfail で赤いまま残している」旨の記述は事実に合わせて直してよい（期待値ではない）。このファイルのほかのテストの期待値は変えない。
- 多重集合の基準線 `e2e/fixtures/fuzzy-reselect-baseline.json`（SC3）: HEAD `950fadf` の libsekka で採る。作業ツリーの libsekka（T001 が land 済み）から作ってはならない（自己参照で SC3 が空になる）。手順の例: `git archive 950fadf libsekka | tar -x -C <scratch>` で取り出した libsekka を `nix develop` の中でビルドし、既存の `libsekka/examples/inspect-candidates.rs`（2回目の Ctrl-J と同じ経路で候補の全列を出す）を、`sekka-dict-tool convert` で SKK-JISYO.L（`e2e/conftest.py` の SHA256 照合と同じもの）から作った辞書に対して `Henka Jika Shinbu Setsume Benkyo` で走らせ、その出力を `e2e/make_fuzzy_reselect_baseline.py` で JSON にする。`git worktree add` は使わない。
- 基準線のファイルの形（Verify が読む。この task の中で閉じる）: UTF-8 の JSON オブジェクトで、`"source_commit"`（基準線を採った libsekka のコミットの完全な SHA、`950fadf` で始まる）、`"procedure"`（採った手順を日本語で書いた文字列。辞書の SHA256 を含む）、`"candidates"`（ローマ字の入力 `Henka`・`Jika`・`Shinbu`・`Setsume`・`Benkyo` をキー、その入力の候補の表示文字列をソートしたリストを値とする。重複は残す）。`e2e/make_fuzzy_reselect_baseline.py` は `inspect-candidates` の出力（`=== input: <romaji> ===` の見出しと `rank\ttier\tscore\tlast_selected\tdisplay` の行）を読んでこの JSON を書く小さな道具で、使い方を docstring に書く（日本語）。pytest には集められない名前のまま置く。
- 新しい E2E `e2e/test_fuzzy_reselect_order.py`（SC2・SC3・SC4、日本語のテスト名・コメント）: `@pytest.mark.e2e`・`@pytest.mark.fulldict`（必要なら `slow`）を付け、`sekka_session_factory(dict_path=fulldict_db)` で隔離 fcitx5 を起動する。5語それぞれを `send_text` で打ち、Ctrl-J を2回押して開いた候補ウィンドウを、Ctrl-N で1ページずつ送りながら `drain_until(conn, queue, "UpdateClientSideUI")` で消費して全ページの候補を集める（`candidates_from_client_side_ui` は表示中の1ページしか返さず、フィルタキューは bufsize=64。`e2e/test_affix_input.py` の `_候補をすべて集める`、`e2e/test_hint_narrowing.py` の `_全候補_から` と同じ手順。最初のページに戻ったら止める）。確かめること: (i) `Jika` の 時間 < 629、`Shinbu` の 新聞 < 340、`Setsume` の 説明 < 72、`Benkyo` の 勉強 < 34（同じ位置は不合格、E5）。(ii) 5語それぞれで、集めた候補の表示文字列をソートしたリストが基準線の JSON と等しい（件数 270・660・363・95・40 を含む）。(iii) 同じ入力を2回変換して（2回目は捨ててからもう一度打つ、または新しいセッションで）同じ並び。各語の位置と件数を `print` で記録する（記録専用）。
- N6（judgment）: SC2 の位置は、SC1 と同じくフル辞書の隔離 fcitx5 にキーを送り、候補ウィンドウ（`UpdateClientSideUI`）の候補列から読む。内部 API（ctypes や `inspect-candidates`）で位置を測らない。基準線の多重集合を `950fadf` の `inspect-candidates` で採るのは位置の測り方ではない（SYNTHESIS が定めた基準線の作り方）。
- README（SC5）: `fcitx5-sekka/README.md` の `:37` 付近の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」に、「Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは、替えた候補（のページ）を選んで開く」旨の例外を足し、`:70-71` 付近と食い違わないようにする。`fcitx5-sekka/README.en.md` の `:40-41` 付近に同じ例外を英語で足し、`:79-80` 付近と揃える。N8（judgment）: 実装に無い動きを書かない。根拠は `e2e/test_staged_kana_switch.py` の `test_切り替えた後のCtrlJは切り替えた候補を選んだ状態で選び直しを始める`（`:207` 付近）と実装。日英で内容を食い違わせない。README のほかの記述は変えない（完全一致の無い入力の第1候補が変わることは README に書かない、SYNTHESIS Still unknown）。
- N3（judgment）: 期待値を変えてよい既存テストは、`test_脱落_Henka…` の `xfail` の印と理由を外す所と、`test_埋没_Henka…` の書き換えの2か所だけ。ほかの E2E・GoogleTest・Rust の単体テストの期待値を緩めない。`xfail`・`skip` を足して通さない。files に無いテストが新しい並びで落ちたら、そのテストを直さず `NEEDS-ORCHESTRATOR:` で止める（並べ方の側の問題で、T001 の範囲）。
- N4（judgment）: E2E は `e2e/conftest.py` の隔離ハーネス（自前の dbus-daemon、専用の HOME/XDG）だけを通す。`dbus-run-session` を使わない。`~/.config/fcitx5` に書き込まない。実デスクトップの fcitx5 に触れない。
- N5（judgment）: fcitx5-sekka のソース（`fcitx5-sekka/src/`）には触れない。候補の順は libsekka のものをそのまま写す（憲章 III）。
- 版は上げない。公開（`tools/mirror.sh --push`、公開リポジトリへのタグ・push）をしない。

## Interface contract

- libsekka の選び直しの候補列（`SekkaContext::lookup_dictionary` の結果。C ABI `sekka_context_get_candidate_count`・`sekka_context_get_candidate` 等を通って fcitx5-sekka の候補ウィンドウにそのまま写る。シグネチャは変えない）の順:
  - 段の順は今と同じ: 完全一致（tier0）→ tier1（SymSpell、距離1のかなキー）→ tier2（ローマ字の Jaro-Winkler）。学習した候補はその段の先頭（D-144・D-191・D-146、`sort_candidates` は不変）。
  - tier1 のキーの順（学習していない候補どうし）: 距離昇順 → 送りありキー（`roman_index::ends_with_ascii_alpha` が真）を後ろ → 末尾足しのキー（`stem_kana` で始まり文字数がちょうど1多い）を先 → `levenshtein(kana_to_hepburn(stem_kana), kana_to_hepburn(key))` 昇順 → |文字数の差| 昇順 → かなキー昇順。同じキーの中の候補は辞書の順。
  - 候補の表示文字列の多重集合と件数は HEAD `950fadf` と同じ（並べ替えだけ）。同じ辞書・同じ入力では毎回同じ並び。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6

## Acceptance criteria

1. SC1: `e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` から `xfail` の印と理由だけが外れ、関数本体は HEAD `950fadf` と1文字も違わず、フル辞書（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で通る（`Henka` の第1候補は 変化、2回目の Ctrl-J の候補ウィンドウの先頭5件に 変換）。
2. SC2: `e2e/test_fuzzy_reselect_order.py` が、フル辞書の隔離 fcitx5 の候補ウィンドウを全ページ送って読んだ位置（0始まり）で、`Jika` の 時間 < 629、`Shinbu` の 新聞 < 340、`Setsume` の 説明 < 72、`Benkyo` の 勉強 < 34 を確かめる（同じ位置は不合格、E5。N6）。
3. SC3: 同じファイルが、5語それぞれの候補の表示文字列のソート済みリストが `e2e/fixtures/fuzzy-reselect-baseline.json`（`source_commit` が `950fadf` で始まり、HEAD `950fadf` の libsekka から `e2e/make_fuzzy_reselect_baseline.py` で採った基準線。件数 Henka 270・Jika 660・Shinbu 363・Setsume 95・Benkyo 40）と等しいことを確かめる（E3・N2）。
4. SC4: 同じファイルが、5語それぞれで同じ入力を2回変換して同じ並びになることを確かめ、`e2e/test_fuzzy_search.py` の既存の第1候補のテスト（`Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は）と `test_途中停止_Shizengengos…` が期待値そのままで通る（E2・E6）。書き換えた `test_埋没_Henka…` は第1候補が 変化 であることと、変換 が候補列から消えていないことを新しい位置で確かめる。
5. SC5: `fcitx5-sekka/README.md` の `:37` 付近に Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは替えた候補（のページ）を選んで開く旨の例外があり、`:70-71` 付近と食い違わない。`fcitx5-sekka/README.en.md` の `:40-41` 付近と `:79-80` 付近が同じ内容（N8）。
6. SC6: project Verify（M013 と同じコマンド）がすべて通る。既存のテストの期待値の変更は `test_脱落_Henka…` の `xfail` の印と理由を外す所と `test_埋没_Henka…` の書き換えだけで、変えた所を Log に書く（N3）。

## Verify

```bash
test -f e2e/test_fuzzy_reselect_order.py && test -f e2e/make_fuzzy_reselect_baseline.py && ! grep -qF 'pytest.mark.xfail' e2e/test_fuzzy_search.py && python3 -c "import subprocess,sys; old=subprocess.run(['git','show','950fadf:e2e/test_fuzzy_search.py'],capture_output=True,text=True,check=True).stdout; new=open('e2e/test_fuzzy_search.py',encoding='utf-8').read(); body=lambda s: s[s.index('def test_脱落_Henka'):].split('\n\n\n',1)[0]; sys.exit(0 if body(old)==body(new) else 1)" && python3 -c "import json,sys; d=json.load(open('e2e/fixtures/fuzzy-reselect-baseline.json',encoding='utf-8')); n={k:len(v) for k,v in d['candidates'].items()}; sys.exit(0 if d['source_commit'].startswith('950fadf') and d['procedure'] and all(v==sorted(v) for v in d['candidates'].values()) and n=={'Henka':270,'Jika':660,'Shinbu':363,'Setsume':95,'Benkyo':40} else 1)" && grep -qF 'fuzzy-reselect-baseline.json' e2e/test_fuzzy_reselect_order.py && ! git diff --quiet 950fadf -- fcitx5-sekka/README.md && ! git diff --quiet 950fadf -- fcitx5-sekka/README.en.md && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'
```
<!-- 前半で新しい E2E・基準線の道具・xfail の印が無いこと・test_脱落_Henka の関数本体が 950fadf と同じこと・基準線の JSON の形と件数・README 日英が変わったことを確かめ、後半は project Verify と同じ順で全層を流す（SC6 は project Verify を名指しする）。SEKKA_E2E_REQUIRE_FULLDICT=1 でフル辞書の E2E（SC1〜SC4）を skip させない。 -->

Heavy: yes

## Log

- 2026-11-30 — created by planner
- 2026-11-30 — build_T002 実装: (1) `e2e/make_fuzzy_reselect_baseline.py` を新設（inspect-candidates の出力を読み、件数を照合して基準線 JSON を書く。使い方は docstring）。(2) 基準線は `git archive 950fadf libsekka` をスクラッチで `nix develop` の中でビルドし（`cargo build --offline --release --example inspect-candidates --bin sekka-dict-tool`）、SHA256 c791f578…7e40 の SKK-JISYO.L を convert した辞書で `Henka Jika Shinbu Setsume Benkyo` を流して `e2e/fixtures/fuzzy-reselect-baseline.json` を作った（source_commit 950fadf67de578df4ed6fd5cdf5aef4390938872、件数 270・660・363・95・40、950fadf での位置 262・629・340・72・34 を再現）。(3) `e2e/test_fuzzy_reselect_order.py` を新設（5語で parametrize、候補ウィンドウを Ctrl-N で全ページ集めるのを2回、BackSpace で捨てる。2回の並びが同じ・ソート列が基準線と等しい・4語の位置が前の実測より小さい）。(4) 既存テストの期待値の変更（N3）: `test_脱落_Henkaでは変換が上位5件に含まれる` の `@pytest.mark.xfail(strict=True, reason=…)` だけを削除（関数本体は 950fadf と同一、Verify の比較で確認）。`test_埋没_Henkaでは変換がSymSpellブロックの奥に存在する` を `test_埋没_Henkaでは変換が候補列から消えていない` に書き換え（第1候補 変化 のプリエディット確認は維持、rank262 のページを見る代わりに全ページを集めて 変換 の実在と先頭が 変化 であることを確かめる）。モジュール docstring と節のコメントの xfail の記述を事実に合わせた。ほかのテストの期待値は変えていない。(5) README.md の `:37` の直後と README.en.md の `:41` の直後に、Ctrl-J 直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは替えた候補を選びそのページを開く旨の例外を日英同内容で追加（根拠: `test_staged_kana_switch.py` の `test_切り替えた後のCtrlJは…` と `sekkacandidatelist.cpp` の `pageStart_ = (cursorIndex_ / pageSize_) * pageSize_`）。
- 2026-11-30 — build_T002 Verify: pass（EXIT=0）。tools/tests 60 passed、cargo test 568+21+14 ほか全 ok（ignored 1）、clippy・fmt 通過、ctest 120/120、E2E 364 passed（xfail 0）。候補ウィンドウ経由の実測（0始まり）: Henka 変換 3（270件）、Jika 時間 19（660件）、Shinbu 新聞 2（363件）、Setsume 説明 0（95件）、Benkyo 勉強 0（40件）。多重集合は5語とも基準線と一致、2回の並びも一致。
- 2026-11-30 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
      Checking parking_lot_core v0.8.6
      Checking fs2 v0.4.3
      Checking memmap2 v0.9.11
      Checking is-terminal v0.4.17
      Checking getrandom v0.4.2
      Checking criterion-plot v0.5.0
      Checking parking_lot v0.11.2
      Checking sled v0.34.7
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.10.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t002-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 2.78s
  ```
