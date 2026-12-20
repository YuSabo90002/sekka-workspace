# Plan — sekka-fcitx5 M029（IBus 版の最初: ibus-walking-skeleton）

<!-- Written by the planner role (milestone mode, program windows-sekka の IBus 版 M029〜M032 の最初). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && nix build .#ibus-sekka-dev --no-link && nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'set -e && export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && command -v ibus-daemon && python3 -c "import xdist" && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build && cargo build --release --bin sekka-dict-tool && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check && cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --locked --workspace --all-targets -- -D warnings && cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --locked --workspace) && (cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto)' && git diff --quiet 01c61ac02b12f07c6db24cb75b5799e27c591f58 -- e2e .github/ci/e2e.sh fcitx5-sekka/src/sekka.cpp windows-sekka`
<!-- M028 の project Verify（archive/028-publish-windows-sekka/plan/PLAN.md）の形を引き継ぎ、次のように変えた。
     - 足したもの: ibus-sekka の fmt・clippy（警告ゼロ）・release の build・test（--locked）、sekka-dict-tool の release の build
       （e2e-ibus のハーネスが読む）、`(cd e2e-ibus && python3 -m pytest -n auto)`（SC1・SC2・SC5 の E2E、pytest-xdist）、
       dev shell に ibus-daemon と pytest-xdist があること、手確認の package（`.#ibus-sekka-dev`）の build と仮想環境の
       derivation の評価（SC4 の手確認の環境。GNOME の仮想環境の閉包は数 GB なので build はせず drvPath の評価に留める）。
     - 残したもの: libsekka・fcitx5-sekka の flake の build、libsekka の全ゲートと C ヘッダの検査、windows-sekka の Linux で回せる
       ゲート（M029 は libsekka に関数を足すので、libsekka を rlib でリンクする windows-sekka を落とさないことを確かめる。
       Windows のビルドとテストは CI が正）、fcitx5-sekka の build・GoogleTest、e2e/ の全テスト、tools/tests。
     - 落としたもの: M028 の公開ミラーの木の単独 build（`git archive ... | nix build "path:..."`）。M029 は公開ミラーに触れない
       （公開は M032）。M028 の `--offline`・`CARGO_NET_OFFLINE` も外した（ibus-sekka の zbus など新しい crate を取るため。
       `--locked` で lock の変化は止める）。
     - 最後の `git diff --quiet` は、milestone の base 01c61ac（M028 の取り込み後、ROADMAP の PR #60）から e2e/・
       `.github/ci/e2e.sh`・`fcitx5-sekka/src/sekka.cpp`・windows-sekka/ を変えていないこと（INTENT Scope: out「e2e/conftest.py の
       変更」・CHARTER veto「fcitx5 版と Windows 版の挙動・E2E を壊す」）。ルート ci.yml の既存のジョブを変えていないことは
       `tools/tests/test_public_workflows.py`（T004 が新しい2つのジョブを足した一覧に直す）と T004 の Verify が見る。
     - worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py と e2e-ibus/conftest.py の隔離ハーネスだけを通る。
       ルート CI（Arch の ibus 1.5.35 での e2e-ibus を含む）の緑は PR の CI の run が証拠（SC2）。SC4 の証拠は作者の手確認の記録
       （ibus-sekka/docs/manual-check.md の記録欄と PR のコメント、E9）。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰し、歩く骨組みを通す

Goal: SYNTHESIS「For the planner」の wave-1 blocker を潰す。T001 が憲章を 6.5.0 に改訂して `CLAUDE.md` に ibus-sekka・e2e-ibus を足し、`ibus-sekka/` に触れる最初のコミット（T003）より前に land する（INTENT Scope: in の1項目目）。T002 が libsekka に IBus のキーの写像 `sekka_keysym_from_ibus_key`（純粋な関数と C ABI、`capi.rs`・GoogleTest の三層の検証）を足す。T003 が zbus で IBus の DBus を直接話すエンジン `ibus-engine-sekka`（決定「IBus へのつなぎ方」、confidence medium）と component の雛形を作り、dev shell に `ibus` と `pytest-xdist` を足す。T004 が隔離した ibus-daemon の E2E のハーネスと歩く骨組みのテスト（`Kanji` + Ctrl-J → 漢字、Enter で確定）を `pytest -n` で通し、ルート CI に `ibus-sekka` と `e2e-ibus` のジョブを足す。T005 が手元の木から ibus-sekka の Nix の package（決定「Nix の組み方」、confidence low）と手確認の NixOS の仮想環境、手確認の手順書を作る。層: T001・T002 → T003 → T004・T005（T004 と T005 は並行）。否のとき: T003・T004 で zbus のエンジンが ibus-daemon（1.5.33）に登録されない・打鍵が通らないなら、決定「IBus へのつなぎ方」の runner-up（C／C++ ＋ libibus）に切り替えて plan に戻す（build recovery、憲章の (1)(3) の文言も直す）。T005 で `[patch]` 込みの木が Nix の vendoring で通らないなら、まず derivation の中で `ibus-sekka/Cargo.toml` の `sekka` を `path = "../libsekka"` に書き換える形、それも駄目なら SYNTHESIS の runner-up（impure の包み）に切り替え、task の Log に残す。T004 の land の後、ルート CI（Arch の ibus 1.5.35 の e2e-ibus を含む）を使い捨てのブランチ `wip/m029-ci` の draft PR で回し（ガードが `gsd-path/M029` の push を止めるため、LESSONS 023。push には作者の許可が要る）、run が結論を出してから wave 1 の review を判定する（LESSONS 024）。憲章の改訂と並行・プロセス（ibus-daemon の隔離、E7）に触れ、wave 1 なので full。
Review depth: full

## Wave 2 — 打鍵表・素通し・held-out の E2E

Goal: wave 1 の歩く骨組みの上に、SC1 の打鍵表の5行と Enter での確定の順（E1）、SC5 の素通し（E5・N5）、held-out の E2（カーソル）・E3（Ctrl 付きの英字の大小）・E4（離しで2度起きない）・E6（フォーカスの喪失と reset）の E2E を `e2e-ibus/` に足し、N2（エンジンのログに打鍵の中身を出さない）を E2E でも確かめる（T006）。E2E で見つかったエンジンの不具合は同じ task が `ibus-sekka/src/engine.rs` で直す（T003 の単体テストは緑のまま）。フォーカスの喪失（E6、INTENT の category は concurrency）と並列の E2E に触れるので full。
Review depth: full

## Wave 3 — パッチ: プリエディットの下線と手確認の記録（PATCH-FINDINGS P001、SC4）

Goal: final review の SC4 not-met（`.project/review/PATCH-FINDINGS.md` P001）を T007 で直す。プリエディットの IBusText に下線（single）の IBusAttribute を1つ付け（SYNTHESIS「プリエディットのカーソルの位置（E2）と表示の形」、User rulings R2）、単体テストと `e2e-ibus/test_preedit_underline.py` で属性を縛り、手順書の準備5（journalctl → `/proc/<pid>/maps`）と記録欄（作者の 2026-12-19 の記録）を直す。land の後の作者の手順（task の AC ではない）: 作者が新しいディスクのイメージから仮想環境を起動し直し、「入れる前の設定」の2項を記録してから SC4-2 を打ち直して下線付きのプリエディットを確かめ、外す手順を行い、結果を手順書の記録欄（T007 が残す空の欄）と milestone の PR のコメントの両方に載せる（Fix direction の (5)、LESSONS 023・024）。final review の SC4 はこの記録を証拠に引く。T007 は T003（`ibus_text.rs`・`engine.rs`）・T004/T006（`e2e-ibus/ibus_helpers.py`）・T005（手順書・`tools/tests/test_ibus_manual_check.py`）のファイルに触れるので、land ではそれらの Verify も通す。プリエディットの全 E2E に触れるので full。
Review depth: full

## Surface contract

<!-- INTENT の Surfaces は2つ（IBus の入力ソースの一覧、IBus が既定のデスクトップのテキストエディタ）。どちらも作者が
     NixOS の仮想環境（GNOME と IBus、INTENT Constraints「手確認の環境」、C1 の2）で手で確かめる surface で、検証役は
     その環境に届かない（E9: 証拠は作者が手順書の記録欄に書いた結果、C1 の3）。仮想環境・package・手順書は T005
     （wave 1、エンジンの能力 T003 と同じ wave）が出す。
     gate は1つの成功基準を2つの surface に置けない。SC4 は一覧とエディタの両方にまたがる文なので一覧の surface に置き
     （Walkthrough はエディタでの変換まで通す）、エディタの surface には、エディタで観察できる SC5（Sekka が使わないキーの
     素通し）を置いた。SC5 の E2E は T006 が持ち、エディタでの手確認の行（SC5-1〜3）は T005 の手順書が持つ。final では
     SC5 も作者のエディタでの記録を walkthrough の証拠に引く。 -->

### IBus の入力ソースの一覧 — T005

Criteria: SC4
Entry: リポジトリの根で `nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link /tmp/sekka-ibus-vm` を作り、`NIX_DISK_IMAGE="$HOME/.cache/sekka-ibus-vm/sekka-ibus.qcow2" /tmp/sekka-ibus-vm/bin/run-sekka-ibus-vm` で起動した GNOME にログインし、GNOME の「設定 → キーボード → 入力ソース → ＋（入力ソースを追加）→ 日本語」を開く
States: 空: 仮想環境を初めて起動した直後は、入力ソースが既定の英語（US）だけで、Sekka は「追加」の一覧に出るまで入力ソースに無い（手順書の「入れる前の設定」に記録する）。読み込み中: 初回のログインの後、GNOME Shell と ibus-daemon が上がるまで入力ソースのメニューが出ない、または一覧の取得に数秒かかる。誤り: 「日本語」の下に Sekka が出ない（component が登録されていない、`i18n.inputMethod` の設定の誤り）、選んでも変換されず英字のまま入る（エンジンが起動しない、マスター辞書が見つからない）、Enter で改行が 漢字 より先に入る（E1 の実機の順のずれ）。成功: 入れた直後の最初の起動（E9）で「日本語」の下に Sekka が出て追加でき、トップバーの入力ソースのメニュー（Super+Space）で Sekka に切り替えられ、テキストエディタで `Kanji` + Ctrl-J がプリエディットに 漢字（その時の第1候補）を出し、Enter で 漢字 が確定してから改行が1つ入る
Walkthrough:
1. 手順書（`ibus-sekka/docs/manual-check.md`）の「準備」どおりに仮想環境を作って起動し、ログインしたら「入れる前の設定」（入力ソースの一覧・使っている入力メソッドのフレームワーク）を記録する。
2. 行 E9-1・SC4-1: 「設定 → キーボード → 入力ソース → ＋ → 日本語」に Sekka が出ることを見て追加し、Super+Space で Sekka に切り替えられることを見る。
3. 行 SC4-2・SC4-3: GNOME の「テキストエディター」で `Kanji` + Ctrl-J を打ってプリエディットに 漢字 が出ることを見て、Enter で 漢字 が確定してから改行が1つ入ることを見る。
4. 各行の合否と、日付・確かめたコミット・仮想環境の ibus と GNOME の版を手順書の記録欄に書き、同じ表を milestone の PR のコメントにも貼る。最後に「外す手順」で入力ソースを外し、仮想環境を止めてディスクのイメージと out-link を消す（N4）。

### IBus が既定のデスクトップのテキストエディタ — T005

Criteria: SC5
Entry: 上の仮想環境で GNOME の「テキストエディター」（gnome-text-editor）を開き、入力ソースを Sekka にする（Super+Space）
States: 空: 新しい文書は空で、Sekka を選んでもプリエディットは無い。読み込み中: エディタの起動の直後や入力ソースの切り替えの直後は、最初の打鍵までエンジンが起動していないことがある（打鍵が遅れて届くだけで失われない）。誤り: プリエディットが無いのに Ctrl-A で全選択されない・Enter で改行が入らない・BackSpace で1文字消えない（Sekka がキーを黙って食べる、N5）、Sekka が使わないキーで何かが確定・表示される。成功: プリエディットが無いとき、Ctrl-A は全選択になり、Enter は改行を1つ入れ、BackSpace は直前の1文字を消し、どれも Sekka を使わないときと同じ結果になる
Walkthrough:
1. 行 SC5-1: 一覧の surface の行 SC4-3 の後（文書に 漢字 と改行があり、プリエディットが無い）で、何も打たずに Enter を押し、改行がもう1つ入ることを見る。
2. 行 SC5-2: 続けて何も打たずに BackSpace を押し、直前の1文字（いま入れた改行）が消えることを見る。
3. 行 SC5-3: 続けて Ctrl-A を押し、文書の全体が選ばれることを見る。各行の合否を手順書の記録欄と PR のコメントに書く。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T006 | AC1 |
| SC1 | T006 | AC2 |
| SC2 | T004 | AC1 |
| SC2 | T004 | AC3 |
| SC3 | T001 | AC1 |
| SC3 | T001 | AC2 |
| SC3 | T001 | AC3 |
| SC4 | T005 | AC3 |
| SC5 | T005 | AC4 |
| SC5 | T006 | AC7 |
| SC4 | T007 | AC1 |
| SC4 | T007 | AC2 |
| SC4 | T007 | AC3 |
| SC4 | T007 | AC4 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E2 | T006 | e2e-ibus/test_preedit_cursor.py |
| E3 | T006 | e2e-ibus/test_ctrl_letter_case.py |
| E4 | T006 | e2e-ibus/test_release_once.py |
| E6 | T006 | e2e-ibus/test_focus_and_reset.py |
| E9 | T005 | tools/tests/test_ibus_manual_check.py |

## Dependency notes

- T001 → T003（landed effect）: 憲章 6.5.0 と `CLAUDE.md` の ibus-sekka の規定が、`ibus-sekka/` に触れる最初のコミットより前に land していること（INTENT Scope: in の1項目目、SYNTHESIS Settled「憲章の改訂」）。reviewer は `git log --reverse -- .specify/memory/constitution.md ibus-sekka` で T001 の landing のコミットが T003 のものより前にあることを見る。T004・T005・T006 は T003 を通して後に並ぶ。
- T002 → T003（data）: T003 のエンジンは T002 の C ABI `sekka_keysym_from_ibus_key`（Interface contract の形）を呼ぶ。T002 が land していないと ibus-sekka は link できない。
- T003 → T004（data と effect）: T004 のハーネスは T003 の実行ファイル `ibus-sekka/target/release/ibus-engine-sekka`・component の雛形 `ibus-sekka/data/sekka.xml.in`（`@ENGINE_EXEC@`）・エンジンの名前 `sekka`・辞書の探し方を使う。さらに T003 が dev shell に足した `ibus`・`pytest-xdist` が無いと T004 の Verify（`pytest -n`）が走らない。
- T003 → T005（data と files）: T005 の package は T003 の crate・実行ファイル・雛形・ビルド時の環境変数 `IBUS_SEKKA_DATADIR` を使う。両方が `flake.nix` を変える（T003 は devShell、T005 は packages と nixosConfigurations）。
- T004 → T006（data と files）: T006 の E2E は T004 の fixture `ibus_sekka` と `IBusSession`（Interface contract のハーネスの API）を使い、`e2e-ibus/ibus_helpers.py` を必要なら足す。T006 は `ibus-sekka/src/engine.rs`（T003）も直しうるので、T003 の Verify も通す必要がある。
- T004 と T005 は files が交わらず、互いのものを使わないので wave 1 の同じ層で並行に走る。T001 と T002 も同じ。
- CI の証拠（SC2）: ルート CI の `ibus-sekka`・`e2e-ibus` と既存のジョブの緑は、T004 の land の後に使い捨てのブランチ `wip/m029-ci` から出す draft PR の run で見る（作者の push の許可が要る）。milestone の PR（`gsd-path/M029` → `master`）の run が最終の証拠。
- 手確認の記録（SC4・SC5 の surface、E9）: final review の前に、作者が仮想環境で手順書の表を打って記録欄と PR のコメントの両方に結果を載せる（LESSONS 023・024）。
- T007（wave 3、deps なし）: wave 1・2 の task はすべて done で、T007 はその landed のファイルを直す。同じ wave にほかの task は無い。
