# Plan — fcitx5-sekka M003（stability-and-ci）

<!-- Written by the planner role. Executed wave-by-wave by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- worktree の根から、sidecar が受け継ぐ flake の dev shell（IN_NIX_SHELL=impure）の中で
     実行する。nix develop では包まない。受け継いだ SEKKA_PREFIX・PKG_CONFIG_PATH は主作業
     ツリーを指すので、$PWD から決め直し、PKG_CONFIG_PATH は前に足す。M002 の Project verify
     と同じコマンド（SYNTHESIS Settled「project Verify」、INTENT SC4）。所要は約6分。
     E2E は e2e/conftest.py の隔離（自前 dbus-daemon・servicedir なし・専用 HOME/XDG・
     DISPLAY/WAYLAND_DISPLAY の削除）だけを通る。dbus-run-session は使わない。
     ship の前に `git tag -l v0.7.0` が空であることも確かめる（SYNTHESIS「Pitfalls → tasks」、T003）。 -->

## Config

- max_review_cycles: 3   <!-- review→fix→re-review loops per wave before escalating -->
- wave_budget: none      <!-- none | optional per-wave resource cap -->
- review_panel: off      <!-- INTENT.md「Review panel: off」の写し -->
- finding_skeptics: off  <!-- INTENT.md「Finding skeptics: off」の写し -->

## Wave 1 — 原因の修正・tools/tests の CI・ローカルタグ

Goal: 計画を覆しうる前提を先に確かめながら、互いに独立な3つを並べて届ける。(1) T001: E2E のガイドのテストが落ちた原因（fcitx5 本体が起動時に出す入力メソッド名の表示 `'石'`）を、隔離プロファイルで `ShowInputMethodInformation=False` を書いて止め、CPU を1つに固定した再現で red-before・green-after を示し、SC1 の同時実行3回・単独20回を通す。回帰テストの第一案（決定的なきっかけ）が成り立つかはこの task の最初に確かめる（SYNTHESIS D2、confidence low）。(2) T002: ルート CI に `tools-tests` ジョブを足し、履歴が足りない checkout で commitlint のテストが skip せず失敗することを held-out テストで固定する。(3) T003: ローカルタグ `v0.7.0` を消し、PUBLISHING.md に `--no-tags` の一行を足す。ガードが `git tag -d` を拒むかはここで分かる（拒まれたらユーザーの `!` に回す）。T001 が通らなければ、wave 2 の CI の E2E は不安定なまま載ることになるので、wave 2 を dispatch しない。
Review depth: full

<!-- T001（e2e/conftest.py と回帰テスト）、T002（ci.yml と tools/tests/test_commitlint.py）、
     T003（PUBLISHING.md とローカルの ref）。3つの files は互いに素で、deps も無い。 -->

## Wave 2 — E2E の CI ジョブ

Goal: ルート CI に `e2e` ジョブ（archlinux コンテナ、手順は `.github/ci/e2e.sh` の1本）を足し、手元の `podman run --cpus=2` で同じスクリプトを3回通す。2 CPU で時間の閾値（起動差 10ms・往復 100ms）が通るかを最初に実測する（SYNTHESIS D7、confidence low）。外れたら閾値を緩めず blocked で返し、ユーザーの裁定を求める（INTENT N1）。ユーザーの裁定「Q2: (1)」により、この wave は INTENT の成功基準を持たず、task の受け入れ基準と wave のレビューで確かめる。GitHub のランナー上の結果は M003 の PR の CI で確かめ、緑になるまで merge しない。
Review depth: full

<!-- T004。ci.yml を T002 と共有するので wave 2 に置き、T002・T001 に依存する（Dependency notes）。 -->

## Surface contract

### ルート CI（GitHub Actions の PR・push のチェック） — T002

Criteria: SC2
Entry: GitHub の PR の Checks 欄（または master への push の Actions の実行）で、ワークフロー `CI` のジョブ `tools-tests` を開く。定義は `.github/workflows/ci.yml` の `tools-tests` ジョブ。
States: empty — 該当なし（tools/tests には常に58件以上のテストがあり、集めたテストが0件の状態は無い）。loading — ジョブが queued・in progress の間、Checks 欄は黄色の実行中の表示。error — テストが1件でも落ちるか、履歴が足りない checkout で commitlint のテストが失敗すると、ジョブが赤（failure）になり、ログに pytest の失敗の要約（履歴不足なら「`fetch-depth: 0` で checkout すること」という日本語のメッセージ）が出る。success — `python3 -m pytest -p no:cacheprovider tools/tests` が全件 passed で、ジョブが緑になる。pull_request と master への push の両方で同じジョブが出る。
Walkthrough:
1. `.github/workflows/ci.yml` を開き、`tools-tests` ジョブが `if:` を持たず、`actions/checkout@v4` に `fetch-depth: 0` を渡し、`python3 -m pytest -p no:cacheprovider tools/tests` を回すことを読む。ファイル先頭の `on:` が `push`（`master` を含む）と `pull_request`（`master`）の両方を持つことを確かめる。
2. T002 の Verify の記録された出力で、`tools/tests` の全件 passed（skip が無い）と、E3 の held-out テストが passed であることを見る。
3. M003 の PR の Checks 欄で `tools-tests` ジョブが緑であることを見る（GitHub のランナー上の初回の結果。SYNTHESIS D4）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC6 |
| SC2 | T002 | AC1 |
| SC3 | T003 | AC1 |
| SC4 | T001 | AC7 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E3 | T002 | tools/tests/test_commitlint.py |

## Dependency notes

- T004 → T002: どちらも `.github/workflows/ci.yml` を変える（files の重なり）。T004 は T002 が足した `tools-tests` ジョブを残したまま `e2e` ジョブを足し、T002 の Verify（`tools/tests/test_commitlint.py` の CI の形のテストを含む）も通す。レビューでは、T004 の base が T002 の landing を含み、T004 の差分が `tools-tests` ジョブに触れていないことで見える。
- T004 → T001: 着地した効果に依存する。T001 が `e2e/conftest.py` の隔離プロファイルで `fcitx5/config` に `[Behavior]` の `ShowInputMethodInformation=False` を書くようになっていないと、2 CPU のコンテナ（`podman run --cpus=2`）とランナーでは CPU が混み、fcitx5 本体の入力メソッド名の表示 `'石'` が FocusIn の後に届いて `e2e/test_realtime_guide.py` のガイドのテストが落ちる（evidence-pitfalls.md「CPU を奪い合う条件では、このテストは毎回 auxUp の `'石'` で落ちる」）。T004 の Verify の3回の実行は、その修正が着地していることを前提にしている。レビューでは、T004 の base の `e2e/conftest.py` に `ShowInputMethodInformation=False` があること（`grep -F`）と、T001 の回帰テストのファイルが base にあることで見える。
- wave 1 の T001・T002・T003 は互いに data も files も受け渡さない。T002 の `tools-tests` ジョブも T003 のタグの削除も、T001 の修正を前提にしない。
