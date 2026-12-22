# Plan — sekka-fcitx5 M031（IBus 版の単語登録・SandS・設定・知らせ: ibus-registration-sands-settings）

<!-- Written by the planner role (milestone mode, program の IBus 版 M029〜M032 の3番目). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && nix build .#ibus-sekka-dev --no-link && nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'set -e && export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && command -v ibus-daemon && python3 -c "import xdist" && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build && cargo build --release --bin sekka-dict-tool && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check && cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --locked --workspace --all-targets -- -D warnings && cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --locked --workspace) && (cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA)' && git diff --quiet f495727ba6cb8c947ed31b0c5448623a5ed7b9c9 -- e2e .github/ci/e2e.sh fcitx5-sekka/src fcitx5-sekka/test libsekka/src libsekka/Cargo.toml libsekka/Cargo.lock windows-sekka ":(exclude)windows-sekka/docs"`
<!-- M030 の project Verify（archive/030-ibus-candidates-and-editing/plan/PLAN.md）の形をそのまま引き継ぎ、次だけを変えた。
     - 最後の `git diff --quiet` の base を M031 の base f495727（M030 の取り込み、PR #64）にした。守る範囲は M030 と同じ
       （e2e/・`.github/ci/e2e.sh`・fcitx5-sekka のソースとテスト・libsekka のソース（`libsekka/src`・Cargo.toml・
       Cargo.lock）・windows-sekka（文書を除く））。INTENT Scope: out「既存の e2e/conftest.py の変更」・CHARTER veto
       「fcitx5 版と Windows 版の挙動・E2E を壊す」「libsekka の C ABI の既存の関数の形を変える」と、SYNTHESIS Settled
       「C ABI — libsekka は変えず、版も上げない」。
     - `nix build .#ibus-sekka-dev` は T001 が Cargo.lock に serde_json を直の依存として足すので、Nix の vendoring
       （`cargoLock.lockFile`）も確かめる。e2e-ibus の `-n auto -rA` には M031 で足す SandS・sticky・設定・知らせ・登録の
       E2E が入る。tools/tests には T007・T009 の手順書と使い方の文書の検査が入る。
     - 憲章の改訂（T008）は `.specify/memory/constitution.md` だけで、守る範囲の外。
     - worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py と e2e-ibus/conftest.py の隔離ハーネスだけを通る。
       ルート CI の緑は CI の run が証拠（SC5、Dependency notes の「CI の証拠」）。SC4 と3つの surface の証拠は作者の
       手確認の記録（ibus-sekka/docs/manual-check.md の記録欄と PR のコメント、E11）。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰し、歩く骨組みを通す（設定・SandS の送り返し・ハーネス・知らせ）

Goal: SYNTHESIS「For the planner」の wave-1 blocker の (1)〜(4) を潰し、歩く骨組み（設定ファイルの `SandS: true` を読んで context に当て、Space の単打で `ForwardKeyEvent` の押しと離しが1回ずつ出て、離しに TRUE で答えることを、ハーネスの forward の記録で確かめる1本）を通す。T001 がエンジンに設定ファイル（`$XDG_CONFIG_HOME/ibus-sekka/config.json`、Windows 版と同じ JSON の8項目、決定「設定ファイルの形式と置き場所」）・FocusIn での読み直し（決定「設定の読み直しの仕組み」、confidence medium）・選択キーと候補の並びの引数化（決定「選択キーと候補の並びの持ち方」）・SandS の送り返し（決定「SandS の送り返しの細部」）を足す。T002 がハーネスに `ForwardKeyEvent` の記録・設定ファイルの書き込み・偽の通知のサーバー（応える／黙る）・マスター辞書を置かない口・準備の口・エンジンの再起動を足し（決定「E2E での ForwardKeyEvent と通知の観測」）、歩く骨組みの E2E と FocusIn の読み直しの E2E を隔離した ibus-daemon で通す（blocker (2)(4)）。T003 が失敗の知らせ（セッションバスへの2つ目の接続、spawn と NoReplyExpected、プロセスで1つの「1回」の状態、候補の上の1行の知らせ、決定「通知の送り方」「知らせの「1回」の状態の置き場所」「候補の上の1行の知らせの出し方」）を足し、E8・E9・E10 を E2E で縛る（blocker (1)(3)）。層: T001 → T002 → T003（files と data で直列）。否のとき: FocusIn が付け直しのたびに来ず次のフォーカスで設定が効かないなら、T002 は NEEDS-ORCHESTRATOR で止まり、INTENT の「次のフォーカスから」の裁定を利用者に問い直す（黙って CreateEngine だけに落とさない）。E10 で pytest の flock が sled の失敗の道を通らないなら、T003 は SYNTHESIS の替えの形（1回目のエンジンに実の sled の DB を作らせてから flock する）に切り替えて task の Log に残す。偽の通知のサーバーが起動直後の Notify を取り逃すなら、T002 の準備の口の順（dbus-daemon → 偽サーバー → ibus-daemon）を見直す。T003 の land の後、ルート CI を `wip/m031-ci` の draft PR で回し、run の結論を引いてから wave 1 の review を判定する（LESSONS 023・024、Dependency notes の「CI の証拠」）。通知の送りのタスクと共有の状態（並行、E10 の category は concurrency）に触れ、wave 1 なので full。
Review depth: full

## Wave 2 — fcitx5 版と同じ期待の E2E・単語登録の表示・手順書と使い方・憲章の改訂

Goal: wave 1 のエンジンとハーネスの上に、SC1・SC2 の E2E を fcitx5 版の E2E と同じ期待で足し、単語登録の表示を入れ、3つの surface の手確認の行と使い方の文書、憲章 III の改訂を用意する。T004 が登録中の表示（プリエディット＝組み立て中の語・区切りの下線・カーソル、補助の文字＝読み＋「 」＋プロンプト、決定「登録中の表示の作り方」）をエンジンに足し、登録・送り仮名・入れ子・カーソル・取消・フォーカスの移動の E2E（E3・E4）を持つ。入れ子の補助の文字の正確な文（SYNTHESIS Still unknown、medium）は T004 の中で fcitx5 版の E2E の期待と突き合わせ、INTENT E3 を正として組み立てを合わせる。T005 が SandS・sticky shift の E2E（E1・E2、fcitx5 版の `e2e/test_sands_sticky.py` と同じ期待）を、T006 が設定の E2E（8項目・既定値・誤り・効く時期、E5・E6・E7）を持つ。T007 が手確認の手順書に M031 の行（単語登録・SandS・設定の変換キー・マスター辞書を外したときの通知）と記録欄・作者の返答の形を足し、IBus 版の使い方の文書（`ibus-sekka/docs/usage.md`）に設定の項目と効く時期を書く（3つの surface。登録の能力の T004・設定の E2E の T006 と同じ wave）。T008 が憲章 III の IBus の節にエラーの伝え方を書き、版を 6.6.0 に上げる（SC6、N7）。5つの task は files が交わらず並行に走る。T005・T006 は ibus-sekka のファイルに触れず、エンジンの不具合を見つけたら NEEDS-ORCHESTRATOR で止まる（fix の task になる）。T004 はエンジンのファイル（T001・T003 のもの）に触れるので、land では T001・T003 の Verify も通す。SC1 の判定の中心で、エンジンの修正が知らせ・ガイドの時計（並行）に触れうるので full。wave 2 の land の後、もう一度 `wip/m031-ci` を回して全ジョブの緑を確かめ、作者に手確認（T007 の手順書の M031 の行）を頼む（Dependency notes の「手確認の記録」）。
Review depth: full

## Wave 3 — 作者の手確認の記録を手順書に写す

Goal: 全ての product の task（wave 1・2）の land の後、final review の前に、作者が GNOME と IBus の NixOS の仮想環境で T007 の手順書の M031 の行を打った記録（SC2・SC3・SC4 の surface、E11）を、T009 が手順書の確認の表と記録欄に写し、記録が揃っていることを検査に足す（LESSONS 023・024・029・030）。T009 の dispatch の前提: 作者の記録（各行の合否と備考、日付・確かめたコミット・版・PR のコメントの URL、入れる前の2項、外す手順の3項を別々の欄で）が `wip/m031-ci` の draft PR のコメントにあること。無ければ build は wave 3 の dispatch の前で止まり、作者に手確認を頼む（コーダーは作者の観察を作らない）。記録に「否」の行があれば、T009 はそのまま写し、final review が not-met として patch に回す（patch の後の打ち直しは、patch の task の land の前に作者に打ってもらい、記録は PR のコメントと STATE の Log に置く、LESSONS 029）。文書の記録だけで低リスク、Verify が記録の欄を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- INTENT の Surfaces は3つ。どれも作者が M029・M030 と同じ NixOS の仮想環境（GNOME と IBus、
     `nixosConfigurations.ibus-sekka-manual-check`。手元の木から作る `ibus-sekka-dev` を使うので M031 のエンジンが
     そのまま入る）で手で確かめる surface で、検証役はその環境に届かない（E11: 証拠は作者が手順書の記録欄に書いた
     結果と PR のコメント）。INTENT SC4 が3つの surface を名指しているので、テキストエディタ＝SC4、IBus 版の設定＝SC2
     （SC4 の「設定ファイルで変えた変換キーが効くこと（IBus 版の設定）」）、デスクトップの通知＝SC3（SC4 の「マスター
     辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）」）に割り当てる。SC2・SC3 の E2E の証拠は
     T006・T003 の E2E が別に持ち、surface の walkthrough は手確認の行が持つ。手順書の M031 の行は T007（wave 2、
     登録の能力の T004 と設定の E2E の T006 と同じ wave。知らせの能力の T003 は wave 1 で先に land する）が出し、作者の
     記録は T009（wave 3）が写す。期待の文は SYNTHESIS の決定（登録の表示の配置、SandS の送り返し、設定の形式と効く
     時期、知らせの文と「1回」）と突き合わせ、「その時の第1候補」の相対の書き方にする（LESSONS 023・024・029）。 -->

### IBus が既定のデスクトップのテキストエディタ — T007

Criteria: SC4
Entry: M029・M030 と同じ仮想環境（手順書の準備: `nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link /tmp/sekka-ibus-vm`、`NIX_DISK_IMAGE="$HOME/.cache/sekka-ibus-vm/sekka-ibus.qcow2" /tmp/sekka-ibus-vm/bin/run-sekka-ibus-vm`、ユーザー `sekka` でログイン）で入力ソースに Sekka を足して切り替え、GNOME の「テキストエディター」の新しい文書を開く。確認の表の順は M031-RG-1・M031-RG-2（既定の設定、変換キーは Ctrl-J）→ M031-CF-1（設定ファイル `~/.config/ibus-sekka/config.json` に `"TriggerKey": ["Control+space"]` と `"SandS": true` を書く）→ M031-SS-1・M031-SS-2（変換キーは Ctrl+Space）→ M031-NT-1
States: 空: 新しい文書は空で、何も打たなければプリエディットも候補の上の1行も無い。読み込み中: 入力ソースの切り替えの直後は、最初の打鍵までエンジンが起動しておらず、最初の打鍵がわずかに遅れて届く（失われない）。誤り: Ctrl-R を押しても候補の上の1行に「読み 登録 」が出ない、組み立て中の語に下線やカーソルが見えない・語全体に下線が付く、Enter で登録した語が次の変換の第1候補にならない、Esc でやめたのに語が文書に入る、Space を押しながらの英字が大文字にならない、Space の単打で空白が入らない・2つ以上入る・止まらない（往復）。成功: Ctrl-R で候補の上の1行に「読み 登録 」が出て、プリエディットに組み立て中の語が今打っている区切りだけに下線付き・カーソル付きで出て、Enter で語が文書に確定し、同じ読みの次の変換の第1候補になる。Esc でやめると登録の前の表示に戻る。Space を押したままの英字は大文字になり、離しても空白は入らない。Space の単打で空白がちょうど1つ入る
Walkthrough:
1. 手順書（`ibus-sekka/docs/manual-check.md`）の「準備」どおりに新しいディスクのイメージから仮想環境を起動し、「入れる前の設定」の2項を記録してから、入力ソースに Sekka を足して切り替える。
2. 行 M031-RG-1: テキストエディターの新しい行で手順書の打鍵（読みを打って Ctrl-J、Ctrl-R、語を区切りごとに打って変換、Enter）を打ち、候補の上の1行に「読み 登録 」が出て、プリエディットの組み立て中の語の今打っている区切りだけに下線とカーソルが見え、Enter で語が文書に確定することを見る。続けて同じ読みを打って Ctrl-J し、登録した語が第1候補になることを見る。
3. 行 M031-RG-2: もう一度 Ctrl-R から語を組み立てかけて Esc（と Ctrl-G）でやめ、何も文書に入らず登録の前の表示に戻ることを見る。
4. 行 M031-SS-1・M031-SS-2（M031-CF-1 の後）: Space を押したまま `k` を打って離し、続けて `anji` と Ctrl+Space で大文字の付いた語（`Kanji`）が変換できること、Space を押して離すだけ（単打）で空白がちょうど1つ入り、止まらずに続けて打てることを見る。
5. 各行の合否と備考を、手順書の「作者の返答の形」の欄のとおりに `wip/m031-ci` の draft PR のコメントに書く（T009 が手順書の記録欄に写す）。最後に「外す手順」で入力ソースを外し、仮想環境を止め、ディスクのイメージと out-link を消して、外す手順の3項を別々の欄に書く（N5）。

### IBus 版の設定 — T007

Criteria: SC2
Entry: 上の仮想環境で、ターミナルで `mkdir -p ~/.config/ibus-sekka` を打ち、テキストエディターで `~/.config/ibus-sekka/config.json` を開いて手順書の JSON を書く
States: 空: 設定ファイルが無い・空のときは8項目すべて既定値（変換キーは Ctrl-J）で動き、知らせは出ない。読み込み中: ファイルを保存しただけでは今フォーカスのある窓には効かず、ほかの窓へ切り替えて戻る（次のフォーカス）と効く。辞書の場所2つは `ibus restart` の後に効く。誤り: 次のフォーカスの後も新しい変換キーで変換しない・古い Ctrl-J で変換し続ける、打っている途中に設定が変わる、受け付けない値を書いたのに知らせが出ない、または動かなくなる。成功: `"TriggerKey": ["Control+space"]` と `"SandS": true` を書いて保存し、ほかの窓へ切り替えて戻ると、`Kanji` + Ctrl+Space で変換でき、Ctrl-J では変換しない
Walkthrough:
1. 行 M031-CF-1: 手順書の JSON（`{"TriggerKey": ["Control+space"], "SandS": true}`）を `~/.config/ibus-sekka/config.json` に保存し、テキストエディターからほかの窓へ切り替えて戻ってから、`Kanji` + Ctrl+Space で第1候補に変わること、`Kanji` + Ctrl-J では変換しないことを見る。
2. 合否と備考を作者の返答の形で PR のコメントに書く（T009 が写す）。

### デスクトップの通知 — T007

Criteria: SC3
Entry: 上の仮想環境で、設定ファイルに `"DictionaryPath": "/nonexistent/master-dict.db"` を足して保存し、ターミナルで `ibus restart` を打ってから、テキストエディターに戻る
States: 空: 失敗が無いときは通知も知らせの1行も出ない。読み込み中: `ibus restart` の直後は、最初の打鍵までエンジンが起動していないことがあり、通知はエンジンが起動して IBus に名乗った後に出る。誤り: 通知が出ない、同じ通知が打鍵やフォーカスのたびに繰り返し出る、打鍵が止まる・文書に何も入らない、通知や1行に打った文字や辞書の中身が入る。成功: GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回出て、最初の打鍵で候補の上の1行に「Sekka: マスター辞書が見つかりません」が出て、打鍵は止まらず（ローマ字がプリエディットに出て、変換しても漢字にならない）、同じ通知は繰り返さない
Walkthrough:
1. 行 M031-NT-1: 設定ファイルに `"DictionaryPath": "/nonexistent/master-dict.db"` を足して保存し、`ibus restart` を打ち、テキストエディターに戻って `Kanji` を打つ。GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回出て、最初の打鍵で候補の上の1行に同じ知らせが出て、打鍵が止まらないことを見る。ほかの窓へ切り替えて戻り、続けて打っても通知が繰り返さないことを見る。
2. 設定ファイルから `DictionaryPath` の行を消して保存し、`ibus restart` を打って、`Kanji` + 変換キーで漢字に戻ることを見る。合否と備考を作者の返答の形で PR のコメントに書く（T009 が写す）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T004 | AC1 |
| SC1 | T004 | AC2 |
| SC1 | T004 | AC3 |
| SC1 | T005 | AC1 |
| SC1 | T005 | AC2 |
| SC1 | T005 | AC3 |
| SC2 | T001 | AC1 |
| SC2 | T001 | AC2 |
| SC2 | T006 | AC1 |
| SC2 | T006 | AC2 |
| SC2 | T006 | AC3 |
| SC2 | T006 | AC4 |
| SC2 | T007 | AC2 |
| SC2 | T009 | AC2 |
| SC3 | T003 | AC1 |
| SC3 | T003 | AC2 |
| SC3 | T003 | AC3 |
| SC3 | T003 | AC4 |
| SC3 | T007 | AC3 |
| SC3 | T009 | AC3 |
| SC4 | T007 | AC1 |
| SC4 | T009 | AC1 |
| SC5 | T002 | AC5 |
| SC6 | T008 | AC1 |
| SC6 | T008 | AC2 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T005 | e2e-ibus/test_sands_sticky.py |
| E2 | T005 | e2e-ibus/test_sands_sticky.py |
| E3 | T004 | e2e-ibus/test_word_registration.py |
| E4 | T004 | e2e-ibus/test_word_registration.py |
| E5 | T006 | e2e-ibus/test_config.py |
| E6 | T006 | e2e-ibus/test_config.py |
| E7 | T006 | e2e-ibus/test_config.py |
| E8 | T003 | e2e-ibus/test_dict_error_notification.py |
| E9 | T003 | e2e-ibus/test_dict_error_notification.py |
| E10 | T003 | e2e-ibus/test_dict_error_notification.py |
| E11 | T009 | tools/tests/test_ibus_manual_check.py |

## Dependency notes

- T001 → T002（data）: T002 のハーネスと歩く骨組みの E2E は、T001 が定める設定ファイルの置き場所と JSON の形（Interface contract「設定ファイル」）に書き、T001 が送る `ForwardKeyEvent` の形（Interface contract「SandS の送り返し」）を記録して確かめる。T001 が land していないと、`SandS: true` を書いても Space の単打で forward が出ず歩く骨組みが通らない。
- T001 → T003（files と data）: T003 は T001 が書き換えた `ibus-sekka/src/engine.rs`・`factory.rs`・`main.rs`・`sekka_ffi.rs`・`Cargo.toml`・`Cargo.lock` に知らせを足し、T001 の `SharedConfig`・`ConfigSnapshot`・`ConfigProblem`（Interface contract「設定の共有の入れ物」）から設定の誤りの知らせを作る。
- T002 → T003（data）: T003 の E2E（`e2e-ibus/test_dict_error_notification.py`）は T002 のハーネスの API（`ibus_env_factory`・`start_isolated_ibus` の `master_dict=None`・`config`・`notifications`・`prepare`・`FakeNotificationDaemon`）を使う。
- T002・T003 → T004（files と data）: T004 は T003 が書き換えた `engine.rs`・`sekka_ffi.rs`・`ibus_text.rs` に登録の表示を足し、T003 の補助の文字の優先（Interface contract「補助の文字の優先」）の (1) の段を埋める。E2E は T002 のハーネスの API と `fulldict_db`・`dict_from_skk` を使う。land では T001・T003 の Verify も通す。
- T002 → T005（files と data）: T005 は T002 が作った `e2e-ibus/test_sands_sticky.py`（歩く骨組み）を広げ、ハーネスの `("forward", keyval, keycode, state)` の記録と `config` の口を使う。
- T002・T003 → T006（files と data）: T006 は T002 が作った `e2e-ibus/test_config.py`（FocusIn の読み直しの骨組み）を広げ、`write_config`・`restart_engine`・`notifications` を使い、T003 の設定の誤りの知らせの文（Interface contract「知らせの文と送り方」）を確かめる。
- T001・T003 → T007（data）: T007 の手順書の期待と使い方の文書は、T001 の設定ファイルの置き場所・項目・既定値・効く時期と、T003 の知らせの文（「Sekka: マスター辞書が見つかりません」など）を写す。どちらも wave 1 で land 済み。
- T007 → T009（files と data）: T009 は T007 が足した手順書の M031 の行と記録欄（Interface contract「手順書の M031 の行と記録欄」）に作者の記録を写し、`tools/tests/test_ibus_manual_check.py` に E11 の記録の検査を足す。
- T008 は deps なし（憲章の文は SYNTHESIS の決定「通知の送り方」「知らせる範囲と代わり」から書く）。wave 2 で T004〜T007 と並行に走る。
- CI の証拠（SC5）: ガードが `gsd-path/M031` の push を止めるので（LESSONS 023）、ルート CI は使い捨てのブランチ `wip/m031-ci` から出す draft PR（`master` 向け）で回す。push には作者が push の許可の ref を作る必要がある（M029 の `wip/m029-ci`・M030 の `wip/m030-ci` と同じ手順）。(1) wave 1 の T003 の land の後に回し、全ジョブ（e2e-ibus を含む）の結論と run の id を STATE の Log に残す。wave 1 の review は run の結論を引いてから判定する（LESSONS 024）。(2) wave 2 の land の後にもう一度回し、全ジョブの緑を確かめる。milestone の PR（`gsd-path/M031` → `master`、ship で作る）の run が最終の証拠。
- 手確認の記録（SC2・SC3・SC4 の surface、E11）: wave 2 の land（全ての product の task の land）の後、wave 3 の dispatch の前に、作者が新しいディスクのイメージから仮想環境を起動して T007 の手順書の M031 の行を打ち、手順書の「作者の返答の形」（行ごとの合否と備考、日付・コミット・版、入れる前の2項、外す手順の3項を別々の欄）のとおりに `wip/m031-ci` の draft PR のコメントに貼る（LESSONS 030）。T009 がそれを手順書の記録欄に写す。ship で milestone の PR を作ったら、同じ表をそのコメントにも貼る。final review は手順書の記録欄と PR のコメントを証拠に引く。
- コーダーの作法（INTENT Constraints「build」、LESSONS 030）: どの task のコーダーもコミットせず（land が作る）、試しのファイルを作業ツリーに残さない（作ったら Verify の前に自分で消す。一時のファイルは `/tmp` か scratchpad に置く）。
- DOCS-AUDIT の取り込み: キューは空（inspect の 157 件はすべて verified、新しい裁定なし）。M030 の accept-drift 10〜12 は計画に入れない。
