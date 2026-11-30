# Plan — fcitx5-sekka M014（fuzzy-tier1-order）

<!-- Written by the planner role. Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)'`
<!-- M013 と同じコマンド（INTENT Constraints・SC6、SYNTHESIS Settled）。worktree の根から実行する。E2E は e2e/conftest.py の隔離だけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — tier1 の並べ方の置き換えと、候補ウィンドウでの確かめ

Goal: libsekka の `lookup_dictionary` の tier1（SymSpell の段）のキーの並べ方を SYNTHESIS の案 d（距離 → 送りあり後 → 末尾足しを先 → Hepburn どうしの Levenshtein → |長さの差| → かなキー昇順）に置き換え、新しい並びを単体テストで全列固定する（T001）。そのうえで、隔離 fcitx5 の候補ウィンドウで Henka の 変換 が上位5件に入り、同じ類の4語が前に出て、5語の候補の多重集合が HEAD `950fadf` と同じであることを E2E で確かめ、`test_脱落_Henka…` の xfail を外し、`test_埋没_Henka…` を書き換え、README 日英の #13・#14 を直す（T002）。wave 1 で崩れうる前提は、C ABI 経路で測った順位（3・19・2・0・0）が fcitx5 経由でも同じになるかと、既存の単体テスト・E2E の期待値を変えずに通るか。崩れたら並べ方を直し、期待値は直さない（SC6・N3）。それでも満たせなければ NEEDS-USER で止める。
Review depth: full

## Surface contract

### キー入力（選び直しの候補ウィンドウに並ぶ候補の順） — T002

Criteria: SC1, SC2, SC3, SC4
Entry: Sekka を有効にした入力コンテキストへのキーの押し（隔離 fcitx5 に DBus の `ProcessKeyEvent` で送る。実機ではアプリでのタイピング）、フル辞書（SHA256 照合済みの SKK-JISYO.L 由来、`e2e/conftest.py` の `fulldict_db`）
States: ローマ字の入力中 → 1回目の Ctrl-J で第1候補のプリエディット（候補ウィンドウは0件）→ 2回目の Ctrl-J で候補ウィンドウ（1ページ目・ラベル `a s d f j k l` 付き7件）→ Ctrl-N で次のページ。空（あいまい一致の候補が0件の入力、例 `Nihogno`）は完全一致と tier2 の候補だけが出る。エラーは無い（候補が無ければ第1候補のプリエディットのまま）
Walkthrough:
1. `Henka` を打って Ctrl-J を押し、プリエディットが 変化 のままであることを見る。もう一度 Ctrl-J を押し、候補ウィンドウの1ページ目の先頭5件に 変換 があるのを見る（SC1・SC4）。
2. `Jika`・`Shinbu`・`Setsume`・`Benkyo` で同じく Ctrl-J を2回押し、候補ウィンドウを Ctrl-N で最後まで送って、時間・新聞・説明・勉強 の位置（0始まり）がそれぞれ 629・340・72・34 より前であるのを見る（SC2）。
3. 5語それぞれの全ページの候補の表示文字列を集め、件数（270・660・363・95・40）と中身が `e2e/fixtures/fuzzy-reselect-baseline.json`（HEAD `950fadf` の libsekka で採った基準線）と同じであること、同じ入力を2回変換して同じ並びであることを見る（SC3・SC4）。
4. `Nihogno`・`Nihonngo` → 日本語、`Kanzi` → 漢字、`Konnitiha` → 今日は の第1候補が今と同じであることを、既存の `e2e/test_fuzzy_search.py` が通ることで見る（SC4）。

### README（`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`） — T002

Criteria: SC5
Entry: `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md`
States: 両方の「候補ウィンドウを開いたときは1ページ目の先頭の候補を選んでいる」の段落に、Ctrl-J の直後に Ctrl-U・Ctrl-I・Ctrl-K で替えてから開いたときは替えた候補（のページ）を選んで開く例外があり、同じ README の Ctrl-J の直後の段落と食い違わない
Walkthrough:
1. `fcitx5-sekka/README.md` の `:37` 付近の段落を読み、例外の記述が `:70-71` 付近の「続けて Ctrl-J を押すと、替わった候補を選んだ状態で選び直しが始まる」と合っているのを見る。
2. `fcitx5-sekka/README.en.md` の `:40-41` 付近と `:79-80` 付近を読み、日本語版と同じ内容であるのを見る（SC5・N8）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC1 |
| SC1 | T002 | AC1 |
| SC2 | T002 | AC2 |
| SC3 | T002 | AC3 |
| SC4 | T001 | AC3 |
| SC4 | T002 | AC4 |
| SC5 | T002 | AC5 |
| SC6 | T002 | AC6 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T001 | libsekka/src/context.rs::the_symspell_order_is_deterministic |

## Dependency notes

- T002 → T001: T002 の E2E（`test_脱落_Henka…` の xfail を外した判定、新しい `e2e/test_fuzzy_reselect_order.py` の SC2 の順位、`test_埋没_Henka…` の新しい位置）は、T001 が `libsekka/src/context.rs` の `lookup_dictionary` に入れる tier1 の新しい並び（Interface contract）が land していることに頼る。T001 が無いと、T002 の Verify（project Verify を含む）で `test_脱落_Henka…` と SC2 の位置の判定が落ちる。逆に T001 だけが land した時点では strict xfail が XPASS で落ちるので、T002 は同じ wave で T001 の直後に land する。files は重ならない（T001 は libsekka、T002 は `e2e/` と README）。
- 多重集合の基準線（`e2e/fixtures/fuzzy-reselect-baseline.json`）は HEAD `950fadf` の libsekka から採る。T002 は T001 の後に走るので、作業ツリーの libsekka ではなく `git archive 950fadf libsekka` で取り出した別の場所でビルドした `inspect-candidates` から採る（SYNTHESIS「新しい E2E（SC2・SC3）の形と、多重集合の基準線」、For the planner の Wave-1 blocker (2)）。
- DOCS-AUDIT.md の User rulings 表の #13・#14 の Planned は、plan の担当として T002 にする（SC5、SYNTHESIS For the planner）。
