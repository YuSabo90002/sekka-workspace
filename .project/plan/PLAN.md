# Plan — fcitx5-sekka M001

<!-- Written by the planner role. Executed wave-by-wave by /gsd-path-build. -->

Project verify: `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
<!-- worktree の根から、sidecar が受け継ぐ flake の dev shell（IN_NIX_SHELL=impure）の中で
     実行する。nix develop では包まない。受け継いだ SEKKA_PREFIX・PKG_CONFIG_PATH は主作業
     ツリーを指すので、$PWD から決め直し、PKG_CONFIG_PATH は前に足す（SYNTHESIS「project
     Verify のコマンドの形」）。所要は約5分。sidecar のタイムアウトは10分以上にする。
     SEKKA_E2E_REQUIRE_FULLDICT=1 で、フル辞書が見つからないときの skip を不合格にする（T001）。
     E2E は e2e/conftest.py の隔離（自前 dbus-daemon・servicedir なし・専用 HOME/XDG・
     DISPLAY/WAYLAND_DISPLAY の削除）だけを通る。dbus-run-session は使わない。 -->

## Config

- max_review_cycles: 3   <!-- review→fix→re-review loops per wave before escalating -->
- wave_budget: none      <!-- none | optional per-wave resource cap -->
- review_panel: off      <!-- INTENT.md「Review panel: off」の写し -->
- finding_skeptics: off  <!-- INTENT.md「Finding skeptics: off」の写し -->

## Wave 1 — risk burn-down

Goal: 計画を覆しうる前提を先に確かめる。(1) cinstall から始まる Verify の前置き（`$PWD` から決め直した `SEKKA_PREFIX`、前に足した `PKG_CONFIG_PATH`、`--parallel`、`--basetemp=/tmp/sekka-e2e-T001`）を、GSD Path の guard と検証 sidecar が受け付け、隔離を保ったまま E2E が通るか（SYNTHESIS の confidence low）。(2) SC1 の判定（`RomajiConverter::feed` を `flush` せずに使う述語）が E2〜E6 と SC1〜SC4 を満たすか。(3) 以後の Verify が使う `SEKKA_E2E_REQUIRE_FULLDICT` を conftest に入れる。(4) SC7 の check（`git ls-files | grep` のパイプ）と、README の検証に使う `sed | grep` のパイプを guard が受け付けるか。同じ wave で、救済の機能（T001）とその二つの surface（fcitx5 での入力・利用者向け README）を届け、互いに独立な文書の修正と削除を並べる。ここが通れば、wave 2 の計測・テスト強化は同じ前置きで足せる。前置きが拒まれたら、SYNTHESIS のとおり平叙なパスで呼ぶ `tools/verify.sh`（`bash` を前に付けない）へ切り替える計画の修正を行い、それも拒まれたら blocked として利用者に問う。
Review depth: full

<!-- T001（救済＋E2E＋conftest）、T002（README）、T003（開発文書と古い成果物の削除）。
     3つの files は互いに素で、deps も無い。 -->

## Wave 2 — 計測とテストの強化

Goal: wave 1 で通った前置きと `SEKKA_E2E_REQUIRE_FULLDICT` を使い、フル辞書が要る計測とテストを足す。T004 は B1（SC8）・B3（SC9）を入れ、project Verify（SC10）を通す。T005 は RSS の計測テストを入れ、その実測と裁定済みの規則で憲章を直す（SC6 の憲章分）。どちらも wave 1 の T001 が conftest に入れた `SEKKA_E2E_REQUIRE_FULLDICT` を使う。wave 1 の前置きが拒まれて形が変わったときは、この wave の Verify を同じ形に直してから dispatch する（wave を分けて risk を隔離する理由）。
Review depth: full

<!-- T004、T005。files は互いに素。どちらも T001 に依存する（Dependency notes）。 -->

## Surface contract

### fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド） — T001

Criteria: SC1, SC2, SC3, SC4
Entry: 隔離 fcitx5（`e2e/conftest.py` の `sekka_session_factory` を、T001 が足す専用ミニ辞書 `e2e/fixtures/uppercase-rescue-dict.skk` の fixture で起動したもの）に DBus のテスト用クライアントで接続し、ローマ字を1キーずつ送って Ctrl-J を押す。人が使うのと同じ fcitx5 の入口（`ProcessKeyEvent`）で、`e2e/test_uppercase_rescue.py` がこれを行う。
States: empty — バッファが空のときの Ctrl-J は素通し（handled=False）で、何も確定せず auxUp は空。ガイドの窓だけが開く。loading — 該当なし（変換は Ctrl-J の応答の中で同期的に終わり、途中の表示は無い）。error — 辞書が見つからない・読めないときは既存のとおり通知が出て、ひらがなのまま確定できる（この milestone で変えない）。success — `KAnji` + Ctrl-J でプリエディットに `Kanji` + Ctrl-J と同じ第1候補（漢字）が出て、次の1キーでそれが CommitString になる。Ctrl-J から30秒以内に `KAnji` を打つと auxUp に `[漢字]` が出る。`Linux/KAnji` + Ctrl-J は `Linux/Kanji` + Ctrl-J と同じ確定結果。選び直しで Ctrl-L にすると `KAnji`、Ctrl-G でローマ字のまま確定すると `KAnji` が出る。`AU`→合う、`OkonaU`→行う、`KanJi`→感じ は変わらない。
Walkthrough:
1. T001 の Verify（cinstall → cmake install → `pytest test_uppercase_rescue.py test_uppercase_patterns.py`）の記録された出力で、`test_uppercase_rescue.py` の SC1〜SC4 のテストがすべて passed で、skip・xfail が無いことを見る。
2. `test_uppercase_rescue.py` を読み、SC1 の4例（`KAnji`・`SHIneru`・`KYOu`・`NAka`）が「`Kanji` 等と同じ第1候補」と「期待の語そのもの」の両方を assert していることを確かめる。
3. SC3 のテストが、素通しの Ctrl-J で窓を開けてから `KAnji` を打ち、auxUp の `[…]` を `Kanji` のときの値と比べていること、`Linux/KAnji` の確定結果を `Linux/Kanji` と比べていることを確かめる。
4. SC4 のテストが、Ctrl-J → Ctrl-J（選び直し）→ Ctrl-L の確定と、Ctrl-G の確定で、CommitString が `KAnji` であることを assert していることを確かめる。
5. T001 の Log に、変更前のコードで SC1 の E2E が赤になった記録があることを確かめる。

### 利用者向け README（fcitx5-sekka/README.md・README.en.md） — T002

Criteria: SC5
Entry: `fcitx5-sekka/README.md` の「## 操作」節と、`fcitx5-sekka/README.en.md` の「## Usage」節を、エディタか GitHub の表示で開いて読む。
States: empty — 該当なし（静的な文書で、空の状態は無い）。loading — 該当なし。error — 該当なし（描画できない状態は無い。表の Markdown が崩れていないことは success の中で見る）。success — 「操作」節の表に `KAnji` + Ctrl-J → 漢字 の行があり、同じ節に Ctrl-R による単語登録の説明と、Alt を押したままの印字キー（Alt 素通し）の説明がある。英語版の「Usage」節にも同じ3点が英語である。
Walkthrough:
1. T002 の Verify の記録された出力（`sed -n '/^## 操作/,/^## 依存/p' … | grep` などが通っていること）を見る。
2. 二つの README を開き、表の `KAnji` の行が既存の行と同じ形（`| 打鍵 | 結果 |`）で描画されることを確かめる。
3. Ctrl-R と Alt の説明が、`.planning/PROJECT.md:35,249-250` と `e2e/test_word_registration.py`・`e2e/test_alt_passthrough.py` が固定している挙動と食い違っていないことを読んで確かめる。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T001 | AC8 |
| SC2 | T001 | AC9 |
| SC3 | T001 | AC10 |
| SC4 | T001 | AC11 |
| SC5 | T002 | AC1 |
| SC6 | T002 | AC3 |
| SC6 | T003 | AC2 |
| SC6 | T005 | AC3 |
| SC7 | T003 | AC1 |
| SC8 | T004 | AC1 |
| SC9 | T004 | AC2 |
| SC10 | T004 | AC3 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E2 | T001 | libsekka/src/conversion.rs::tests::uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant |
| E3 | T001 | libsekka/src/conversion.rs::tests::uppercase_rescue_rechecks_after_lowering_the_first_hit |
| E4 | T001 | libsekka/src/conversion.rs::tests::uppercase_rescue_leaves_a_lowercase_head_unchanged |
| E5 | T001 | libsekka/src/conversion.rs::tests::uppercase_rescue_reads_all_caps_as_second_letter_lowered |
| E6 | T001 | libsekka/tests/uppercase_rescue.rs::rescued_input_shares_learning_with_the_lowered_input |

## Dependency notes

- T004 → T001: T004 の Verify（project Verify と同じ形）は `SEKKA_E2E_REQUIRE_FULLDICT=1` を付け、`e2e/test_realtime_guide.py` の GUIDE-05 が使う `fulldict_db` が、フル辞書の無いときに skip でなく fail することを前提にしている。この挙動は T001 が `e2e/conftest.py` に入れる（Interface contract の `SEKKA_E2E_REQUIRE_FULLDICT`）。レビューでは、T001 の landing 後の `e2e/conftest.py` の `fulldict_db` にその分岐があることで見える。
- T005 → T001: T005 の `e2e/test_rss_budget.py` は `fulldict_db` を使い、Verify は `SEKKA_E2E_REQUIRE_FULLDICT=1` を付ける。同じ Interface contract を消費する。見え方は T004 と同じ。
- wave 1 の T002・T003 は T001 に依存しない。README の `KAnji` の行（T002）は T001 の挙動を説明するが、コードも files も受け渡さないので、同じ wave に並べる（narrative order）。
