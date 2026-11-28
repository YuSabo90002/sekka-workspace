---
id: T001
title: Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K で直接切り替え、選び直しのスペースと q を外し、README にキーを一覧で書く
wave: 1
deps: []
status: done
agent: build_T001
base: 0615f6d0cb5fb16ba1e90337e495505adb137d2c
worktree: null
task_branch: null
files:
  - libsekka/src/capi.rs
  - libsekka/src/context.rs
  - libsekka/tests/realtime_guide.rs
  - e2e/test_staged_kana_switch.py
  - e2e/test_key_operations.py
  - e2e/test_edge_cases.py
  - e2e/test_realtime_guide.py
  - e2e/test_affix_input.py
  - e2e/test_slash_separator.py
  - e2e/test_romaji_rules.py
  - e2e/test_word_registration.py
  - e2e/test_registration_cursor.py
  - libsekka/README.md
  - libsekka/README.en.md
  - fcitx5-sekka/README.md
  - fcitx5-sekka/README.en.md
---

# T001 — Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K で直接切り替え、選び直しのスペースと q を外し、README にキーを一覧で書く

## Context

切り替えのキー（`select_hiragana`・`select_katakana` ほか、`libsekka/src/context.rs:1415-1450`）は `select_first_of` が Selecting でなければ何もしないため、選び直しの中でしか効かない。Ctrl-J の直後（確定表示、候補ウインドウなし）の Ctrl-U・Ctrl-K は `dispatch_input` の D-12 のフラッシュで語を確定・学習してからアプリへ渡る。選び直しの間はスペースが次候補、`q` が取り消し（`libsekka/src/capi.rs:195-203`）で、写しの `is_selecting_table_key`（`:219-240`）と一致することをテスト（`:5802`）が固定している。登録中は `would_forward_outside_registration`（`:481-500`）が、内側に語があるときの Ctrl+英字を「何もしない」にしている（Ctrl-R だけ例外）。`begin_reselect`（`context.rs:1557-1568`）は `last_commit.index` から始まる。生成したひらがな・カタカナは `learn_pair: None` で学習しない。ユーザーの裁定「1-7: 全部 recommended」と「E1-E8, N1-N8: 全部 recommended   approve」（INTENT、Corrections C1 で登録ポップアップの分を SC6 に分けた）で、確定表示の Ctrl-U・Ctrl-I・Ctrl-K を「ウインドウを開かずに表示を替える」にし、選び直しのスペースと `q` を表から外す。本家 Sekka とは違う挙動になる（INTENT Constraints）。README（`fcitx5-sekka/README.md:35-38`、`README.en.md:38-42`）は「選び直し中のキー割り当ては本家に準拠する」と書き、Space・Ctrl-N・Ctrl-P・Ctrl-M・`q`・BackSpace を挙げていない（DOCS-AUDIT #3、fix-doc）。

## Approach

- 確定表示（`last_commit` があり、ローマ字のバッファが空で、Selecting でない）での Ctrl-U・Ctrl-I・Ctrl-K を、D-12 のフラッシュより前で受け、`last_commit` の候補列から目当ての種類の最初の候補を表示に置く（`index` と表示を替える）。何も確定せず、何も学習せず、アプリへ渡さない。目当ての種類が無ければ何も変えずにキーを使う（E4）。同じキーのくり返しは何も変えない（E3）。実装の形（`select_first_of` を確定表示でも動かす、確定表示用の小さなメソッドを足す等）は coder が決める。
- 切り替えた後は、今の確定表示の仕組みをそのまま使う: 次のキーで替わった語が確定（D-12）、Ctrl-J は `last_commit.index` から選び直し（E1）、BackSpace は D-160（E2）。
- 確定表示の Ctrl-A・Ctrl-L・Ctrl-E とほかの Ctrl+英字は今のまま（確定してアプリへ渡す、N1）。
- 登録中: いちばん内側の段の確定表示でも同じに効くよう、`would_forward_outside_registration` に Ctrl-R と同じ形の例外を足す。切り替えた語は次のキーで単語のカーソルの位置に入る（M007 の経路のまま）。
- 選び直しの表（`handle_selecting_key`）と写し（`is_selecting_table_key`）の両方からスペースと `q` を外す。外した後は「表に無いキー」の今の経路（確定してから `dispatch_input`）に任せる。変換キーを Space にしている場合は C++ 側が先に判定するので変わらない（E5）。選び直しのほかのキーは変えない（N2）。
- C ABI は変えない（N4）。
- 単体テスト（`capi.rs`・`context.rs`）で、確定表示の切り替え（3つのキー、E1〜E4、学習しないこと）、登録中の切り替え、選び直しのスペースと `q`、表と写しの一致を確かめる。今の挙動を固定していた単体テスト（選び直しのスペースが次候補、`q` が取り消し、確定表示の Ctrl-U・Ctrl-K が確定して渡る）は、新しい挙動を確かめる形に置き換える（N5）。
- E2E: 新しいファイル `e2e/test_staged_kana_switch.py`（フル辞書、`SEKKA_E2E_REQUIRE_FULLDICT=1` で skip しない）に、INTENT SC1・SC2 の例（`Kanji` Ctrl-J Ctrl-U → かんじ、Ctrl-K → カンジ、スペースで「カンジ 」、`Kanji` Ctrl-J Ctrl-J スペースで「漢字 」、`q` で「漢字」確定と `q` のローマ字）と E1〜E5・N1・N2、登録中の切り替え（SC6・E9・N9）を置く。例の候補は 2026-11-28 に `inspect-candidates` で確かめた（`Kanji` → 漢字、生成候補 かんじ・カンジ）。既存の E2E のうち古い挙動を固定しているもの（`e2e/test_key_operations.py` の `NEXT_CANDIDATE_KEYS` の Space と `CANCEL_KEYS` の `q` など）は、新しい挙動を確かめる形に置き換えるか、その行だけを外す（N5。ほかのキーの期待値は変えない）。files に挙げたほかの E2E は、スペース・`q`・Ctrl-U/I/K を使っているので、新しい挙動と両立しない箇所があれば同じ方針で直す。files の外のテストが古い挙動を固定していたら、`NEEDS-ORCHESTRATOR:` で止める。テスト名・コメントは日本語。
- README（SC3）: `fcitx5-sekka/README.md`・`README.en.md` の「選び直し中のキー割り当ては本家に準拠する」を、選び直しの間のキーの一覧（Ctrl-J・Ctrl-N 次候補、Ctrl-P 前候補、Enter・Ctrl-M 確定、Esc・Ctrl-G 取消、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R）に置き換え、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K と、スペース・`q` が選んだ候補を確定してから入ることを書く。`libsekka/README.md`・`README.en.md` にキーの説明があれば同じに直す。日英をそろえる。ほかの記述は変えない。
- 検証の安全（N8）: E2E は `e2e/conftest.py` の隔離ハーネスだけ。`dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。

## Interface contract

- None

## Intent coverage

- SC1
- SC2
- SC3
- SC5
- SC6

## Acceptance criteria

1. SC1（E1〜E4、N1）: 隔離 fcitx5 の E2E（`e2e/test_staged_kana_switch.py`、フル辞書）で、`Kanji` Ctrl-J の後の Ctrl-U で preedit が「かんじ」、Ctrl-K で「カンジ」になり、候補ウインドウが出ず、何も確定しない。続くスペースで「カンジ 」が確定する。切り替え後の Ctrl-J は切り替えた候補から選び直しを始め、BackSpace は元のローマ字に戻して1文字消し、同じキーのくり返しは何も変えず、目当ての種類が無いときは何も変えない。確定表示の Ctrl-A・Ctrl-E は今までどおり確定してアプリへ渡る。
2. SC2（E5、N2）: 選び直しの間のスペースで選んだ候補と空白が確定し（`Kanji` Ctrl-J Ctrl-J スペースで「漢字 」）、`q` で選んだ候補が確定して `q` が次のローマ字になる。Ctrl-J・Ctrl-N・Ctrl-P・Enter・Ctrl-M・Esc・Ctrl-G・BackSpace・Ctrl-R・Ctrl-A/U/I/K/L/E の既存の期待値は変わらない。選び直しの表と写しの一致のテストが通る。
3. SC3: README の「本家に準拠する」（選び直しのキー割り当て）が無く、選び直しの間のキーの一覧、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K、スペースと `q` の扱いが日英で書いてある。
4. SC5: project Verify（PLAN.md の Project verify）が、この task の base と差分の上で exit 0 で通る。
5. SC6（E9・N9）: 隔離 fcitx5 の E2E で、単語登録のポップアップのいちばん内側の段で Ctrl-J の後に Ctrl-K を押すと、その段の表示がカタカナに替わり、候補ウインドウが出ず単語は変わらない。続く入力で単語のカーソルの位置にカタカナが入る。入れ子ではいちばん内側だけが替わる。ポップアップのほかのキーと、内側に何も表示していないときの Ctrl-U・Ctrl-K の既存の期待値は変わらない。

## Verify

```bash
! grep -qF '選び直し中のキー割り当ては本家に準拠する' fcitx5-sekka/README.md && ! grep -qF 'The key assignments during reselection follow upstream' fcitx5-sekka/README.en.md && grep -qF 'Ctrl-N' fcitx5-sekka/README.md && grep -qF 'Ctrl-N' fcitx5-sekka/README.en.md && grep -qF 'Ctrl-P' fcitx5-sekka/README.md && grep -qF 'Ctrl-P' fcitx5-sekka/README.en.md && test -f e2e/test_staged_kana_switch.py && grep -qF 'Kanji' e2e/test_staged_kana_switch.py && ! grep -nE 'pytest\.mark\.(skip|xfail)|pytest\.(skip|xfail)\(' e2e/test_staged_kana_switch.py && export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider -rs --basetemp=/tmp/sekka-e2e-T001-staged test_staged_kana_switch.py) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T001-full)
```

Heavy: yes

## Log

- 2026-11-28 — created by orchestrator (quick lane)
- 2026-11-28 — build_T001: 途中まで実装（未完）。`libsekka/src/context.rs` に `restage_hiragana`/`restage_katakana`（確定表示で `last_commit` の index・text だけを替える）、`libsekka/src/capi.rs` の `dispatch_input` に D-12 のフラッシュ前の Ctrl-U/I/K、`would_forward_outside_registration` に Ctrl-U/I/K の例外、`handle_selecting_key`・`is_selecting_table_key` から Space・`q` を外した。capi の単体テストを置き換え・追加（lib 499 passed）。E2E・README は未着手。files の外のテストが古い挙動を固定していて止まった: `cargo test --offline --no-fail-fast` で `libsekka/tests/realtime_guide.rs` の `escape_and_q_while_reselecting_keep_the_window_open`（:360-381、選び直しの `q` を取り消しとして `candidate_count()==0` の後に `Nihongo` で `[日本語]` を期待）だけが失敗。ほかの files の外（fcitx5-sekka/test の GoogleTest、e2e の test_alt_passthrough・test_printable_key_commit・test_config_trigger_key）は Alt 付き・確定表示・変換キーの場合で、影響なしを確認した。
- NEEDS-ORCHESTRATOR: files の外の `libsekka/tests/realtime_guide.rs` の `escape_and_q_while_reselecting_keep_the_window_open` が選び直しの `q` を取り消しとして固定している（N5 の置き換え対象）。この task の files に `libsekka/tests/realtime_guide.rs` を足して、`q` を新しい挙動（選んだ候補を確定して窓は止まらない）か Space に置き換えてよいか — readings: (a) files に足し、`q` の段を「`英語` が確定し `q` が次のローマ字、窓は止まらない」に置き換える（推奨、e2e/test_realtime_guide.py の同じテストも同じ形に直す） (b) files に足し、`q` の段を Space（「英語 」確定、窓は止まらない）に置き換える (c) 別の task に回す
- Orchestrator answer: (1)。`libsekka/tests/realtime_guide.rs` を files に足す（計画の欠陥の修理）。`escape_and_q_while_reselecting_keep_the_window_open` の `q` の段は、新しい挙動（選んでいる候補が確定し、`q` が次のローマ字になる、ガイドのウインドウの扱いはそれに従う）を確かめる形に置き換える。Esc の段と、ほかのテストの期待値は変えない。`e2e/test_realtime_guide.py` の対応するテストも同じ方針で直す — INTENT SC2・N5、PLAN Wave 1。
- 2026-11-28 — orchestrator（parallel の停止、files の修理）: 却下した差分のパスは libsekka/src/capi.rs・libsekka/src/context.rs（2 files, 405+/27-）。控え: /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/M008-T001-wip.patch（sha256 45ddc8ee16d649aeb2e5b239e2e504754f133e8f899ad8436aa4755d1b83e6b6）。差分は契約どおりで、欠けていたのは files だけなので、次の dispatch で coder はこの差分を新しい base に当てて続ける（残り: realtime_guide.rs の直し、E2E、README、学習しないことのテスト、Verify）。isolate は retire する。
- 2026-11-28 — build_T001（再開、base 0615f6d）: 控えの差分 M008-T001-wip.patch（sha256 45ddc8ee…）を `git apply` で当てて続けた。`libsekka/tests/realtime_guide.rs::escape_and_q_while_reselecting_keep_the_window_open` は `q` の段だけを新しい挙動に置き換えた（「英語」が確定し preedit が `q`、ガイドの窓は開いたまま、BackSpace で `q` を消してから `Nihongo` で `[日本語]`）。Esc の段は変えていない。`libsekka/src/context.rs` に `staged_kana_switch_commits_nothing_and_records_no_learning`（N3: 切り替えの時点で何も出ず、カンジの確定後もユーザー辞書の「かんじ」が空。対照として辞書の候補の確定は学習される）を足した。`cargo fmt` で capi.rs・context.rs の整形をそろえた。E2E: 新しい `e2e/test_staged_kana_switch.py`（フル辞書、skip・xfail なし、16本: SC1 の例・Ctrl-I・E1〜E4・N1（Ctrl-A/L/E）・SC2 のスペース／`q`・N2・E5（TriggerKey=space）・SC6・E9・N9）。`e2e/test_key_operations.py` は `NEXT_CANDIDATE_KEYS` の Space と `CANCEL_KEYS` の `q` の行だけを外した。`e2e/test_realtime_guide.py` の `q` のテストは `q` の段を新しい挙動（英語の確定、preedit `q`、BackSpace の後にガイド `[日本語]`）に置き換えた。ほかの files の E2E（affix・slash・romaji_rules・edge_cases・word_registration・registration_cursor）は新しい挙動と両立していたので変えていない。README: `fcitx5-sekka/README.md`・`README.en.md` の「本家に準拠する」の一文を選び直しのキーの表（Ctrl-J・Ctrl-N、Ctrl-P、Enter・Ctrl-M、Esc・Ctrl-G、BackSpace、Ctrl-A/U/I/K/L/E、Ctrl-R）に置き換え、スペース・`q` の扱い、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K、登録中も同じに働くこと（いちばん内側の段だけ）を日英で書いた。`libsekka/README*.md` には選び直し・確定表示のキーの説明が無い（登録のカーソルキーの段落だけ）ので変えていない。files の外の `e2e/test_alt_passthrough.py` は docstring が古い `q` の説明に触れているが、期待値は Alt 付きの経路で変わらず通る（変えていない）。
- 2026-11-28 — build_T001 Verify（task の Verify をリポジトリの根から書いたとおりに `nix develop -c bash -c` で実行）: 1回目は `cargo fmt --check` だけが失敗（新しい context.rs のテストの整形）→ `cargo fmt` の後の2回目は exit 0。tools/tests 60 passed、cargo test lib 500 passed（1 ignored）・realtime_guide 14 passed ほか全通過、clippy・fmt 通過、ctest 86/86、`test_staged_kana_switch.py` 16 passed、E2E 全体 293 passed + 1 xfailed。ログ: /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/T001-verify2.log
- 2026-11-28 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
      Checking memmap2 v0.9.11
      Checking getrandom v0.4.2
      Checking is-terminal v0.4.17
      Checking regex-automata v0.4.14
      Checking parking_lot v0.11.2
      Checking rayon v1.11.0
      Checking sled v0.34.7
      Checking criterion-plot v0.5.0
      Checking clap v4.6.0
      Checking tempfile v3.27.0
      Checking serde v1.0.228
      Checking serde_json v1.0.149
      Checking regex v1.12.3
      Checking tinytemplate v1.2.1
      Checking sekka v0.7.2 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify/libsekka)
      Checking half v2.7.1
      Checking ciborium-ll v0.2.2
      Checking ciborium v0.2.2
      Checking criterion v0.5.1
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 3.32s
  ```
