# Plan — sekka-fcitx5 M030（IBus 版の候補と変換の直し: ibus-candidates-and-editing）

<!-- Written by the planner role (milestone mode, program の IBus 版 M029〜M032 の2番目). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && nix build .#ibus-sekka-dev --no-link && nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'set -e && export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && command -v ibus-daemon && python3 -c "import xdist" && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build && cargo build --release --bin sekka-dict-tool && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check && cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --locked --workspace --all-targets -- -D warnings && cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --locked --workspace) && (cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA)' && git diff --quiet ed0b3afb12b25ebfccf20524ea0cbdee026aba71 -- e2e .github/ci/e2e.sh fcitx5-sekka/src fcitx5-sekka/test libsekka/src libsekka/Cargo.toml libsekka/Cargo.lock windows-sekka ":(exclude)windows-sekka/docs"`
<!-- M029 の project Verify（archive/029-ibus-walking-skeleton/plan/PLAN.md）の形を引き継ぎ、次のように変えた。
     - e2e-ibus は `-n auto -rA` で走らせる（M030 で足す候補表・ページ・ラベル・選び直し・文字種・取消・ヒント・Ctrl-X・
       リアルタイムガイドの E2E を含む。-rA で E5 の経過時間の記録の行 `[GUIDE-E5]` が出る）。e2e-ibus はフル辞書
       （SKK-JISYO.L、FetchSkkJisyo.cmake の pin と SHA256）を使い、見つからなければ skip でなく失敗にする（T002 の
       fixture。dev shell の中では nix store の skk-jisyo-l か fcitx5-sekka/build/SKK-JISYO.L で見つかる）。
     - 最後の `git diff --quiet` の base を M030 の base ed0b3af（M029 の取り込み、PR #62）にし、守る範囲を e2e/・
       `.github/ci/e2e.sh`・fcitx5-sekka のソースとテスト・libsekka のソース（`libsekka/src`・Cargo.toml・Cargo.lock）・
       windows-sekka（文書 `windows-sekka/docs` を除く）にした。INTENT Scope: out「既存の e2e/conftest.py の変更」・
       CHARTER veto「fcitx5 版と Windows 版の挙動・E2E を壊す」「libsekka の C ABI の既存の関数の形を変える」と、
       SYNTHESIS Settled「C ABI — libsekka は変えない」。DOCS-AUDIT の fix-doc（T007）が変える文書（CLAUDE.md・
       release-notes・usage・settings）は守る範囲の外。
     - 残したもの: libsekka・fcitx5-sekka の flake の build、手確認の package（`.#ibus-sekka-dev`、T003 が Cargo.lock に
       async-executor を足すので Nix の vendoring も確かめる）と仮想環境の drvPath の評価、libsekka の全ゲートと C ヘッダの
       検査、windows-sekka の Linux で回せるゲート、ibus-sekka の fmt・clippy・release の build・test（--locked）、
       fcitx5-sekka の build・GoogleTest、e2e/ の全テスト、tools/tests。
     - worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py と e2e-ibus/conftest.py の隔離ハーネスだけを通る。
       ルート CI（Arch の ibus 1.5.35 での e2e-ibus を含む）の緑は CI の run が証拠（SC5、Dependency notes の「CI の証拠」）。
       SC3・SC4 の証拠は作者の手確認の記録（ibus-sekka/docs/manual-check.md の記録欄と PR のコメント、E7・E8）。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰し、歩く骨組みを通す（候補表・補助の文字・ガイドの時計・ハーネス・フル辞書・手順書）

Goal: SYNTHESIS「For the planner」の wave-1 blocker の4つを潰し、歩く骨組みを通す。T001 がエンジンに表示を足す: libsekka の今のページの候補・ラベルを `UpdateLookupTable`（`(sa{sv}uubbiavav)`）に、Ctrl-X のプロンプトとリアルタイムガイドを `UpdateAuxiliaryText` に写し、ヒント `;` と選択キー `asdfjkl` を context に設定する（決定「写し先」「表示の送り方」「IBusLookupTable に入れる値」）。T002 がハーネスを作り替え（capabilities の2つのビット・別の記録の列・待つ補助・フル辞書の fixture）、歩く骨組みの E2E（`Kanji` + Ctrl-J Ctrl-J → 候補表 → Ctrl-N → ラベルで確定 → 候補表が隠れる）を隔離した ibus-daemon で通し、CI の `e2e-ibus` ジョブにフル辞書の取得と `actions/cache` を足す（blocker (2)(4)）。T003 がガイドの時計（`async_executor` の executor・世代の番号・`InterfaceRef::get_mut` の下での照合、決定「ガイドの時計のタスクの置き場所」「E6 の守り方」、confidence medium）と、SC2・E5・E6 の E2E を入れ、E5 の時間の幅を `-n auto` で繰り返し測る（blocker (1)(3)）。T004 が手確認の手順書に M030 の行（候補ウィンドウ・ラベル・ページ・ガイド・Ctrl-X）を SYNTHESIS の表示の決定と突き合わせて足し、DOCS-AUDIT の 5〜8（M029 の 2026-12-20 の記録と PR #62 のコメント）を写す（surface の2つ。能力の T001・T003 と同じ wave）。層: T001・T004 → T002 → T003。否のとき: T003 で時計がデッドロックする・`Destroy` の後に落ちる・E6 を守れないなら、決定「ガイドの時計」の runner-up (a)（`serve` の中で1つのスケジューラを race させる形）に切り替えて task の Log に残す（ほかの task の契約は変えない）。E5 の上限 1.0 秒が CI の `-n auto` で破れたら、上限を黙って広げず、wave 1 の review の前に INTENT の E5 の幅について利用者の裁定を求める（決定「ガイドの時間の判定の幅」）。T002 で `archlinux:latest` の `actions/cache` が tar・zstd の不足で動かないなら、cache の前のステップでそれらを入れる形にする（SYNTHESIS の決定のとおり）。T003 の land の後、ルート CI を使い捨てのブランチ `wip/m030-ci` の draft PR で回し（Dependency notes の「CI の証拠」）、run が結論を出し E5 の分布を記録してから wave 1 の review を判定する（LESSONS 024）。ガイドの時計（並行、E6 の category は concurrency）に触れ、wave 1 なので full。
Review depth: full

## Wave 2 — fcitx5 版の操作表の行を同じ期待で写す・文書の fix-doc

Goal: wave 1 の表示の上に、SC1 の E2E を fcitx5 版の E2E と同じ期待で `e2e-ibus/` に足す。T005 が候補・ページ送り・ラベル・選び直し（Ctrl-J・Ctrl-N・Ctrl-P、1ページだけのとき）・取消（Esc・Ctrl-G）・文字種の切り替え（Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-J の直後と打っている途中）の行と held-out の E1（最初のページの前・最後のページの次）・E2（候補の無い状態で隠す、候補が1つのとき）・E3（今のページだけ、libsekka の順とラベルのまま）を持ち、E2E で見つかったエンジンの不具合は同じ task が ibus-sekka で直す。T006 がヒント（変換する前・変換した後）と Ctrl-X（確認のプロンプト・ラベルのキー・Esc でやめる・消せない語、送り仮名付きの E4）の行を持つ。T007 が DOCS-AUDIT の fix-doc の 1〜4・9・13〜16（`CLAUDE.md` の英語コメントの規則に ibus-sekka、release-notes の README 参照×2、usage の Ctrl-X の送り仮名の例×4、Windows の settings.md の CI artifact×2）を直す。3つの task は files が交わらず並行に走る。T005 はエンジンのファイル（T001・T003 のもの）に触れうるので、land では T001・T003 の Verify も通す。SC1 の判定の中心で、エンジンの修正がガイドの時計（並行）に触れうるので full。wave 2 の land の後、もう一度 `wip/m030-ci` を回して全ジョブの緑を確かめ、作者に手確認（T004 の手順書の M030 の行）を頼む（Dependency notes の「手確認の記録」）。
Review depth: full

## Wave 3 — 作者の手確認の記録を手順書に写す

Goal: 全ての product の task（wave 1・2）の land の後、final review の前に、作者が GNOME と IBus の NixOS の仮想環境で T004 の手順書の M030 の行を打った記録（SC3・SC4、E7・E8）を、T008 が手順書の記録欄に写す（決定「手確認の記録の時期」、LESSONS 029・024・023）。T008 の dispatch の前提: 作者の記録（各行の合否と備考、日付・確かめたコミット・版・PR のコメントの URL）が `wip/m030-ci` の draft PR のコメントにあること。無ければ build は wave 3 の dispatch の前で止まり、作者に手確認を頼む（コーダーは作者の観察を作らない）。記録に「否」の行があれば、T008 はそのまま写し、final review が not-met として patch に回す（patch の後の打ち直しの扱いは patch の計画で先に決める、LESSONS 029）。文書の記録だけで低リスク、Verify が記録の欄を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- INTENT の Surfaces は2つ（IBus が既定のデスクトップのテキストエディタ、IBus の候補ウィンドウ）。どちらも作者が
     M029 と同じ NixOS の仮想環境（GNOME と IBus、`nixosConfigurations.ibus-sekka-manual-check`。手元の木から作る
     `ibus-sekka-dev` を使うので、M030 のエンジンがそのまま入る）で手で確かめる surface で、検証役はその環境に届かない
     （E7・E8: 証拠は作者が手順書の記録欄に書いた結果と PR のコメント）。手順書の M030 の行は T004（wave 1、能力の
     T001・T003 と同じ wave）が出し、作者の記録は T008（wave 3）が写す。期待の文は SYNTHESIS の表示の決定
     （aux は候補の上の1行・今のページだけを送るので GNOME Shell のポップアップにページ送りの矢印が出ない・ラベルは
     libsekka の文 `a. ` のまま・縦）と突き合わせ、「その時の第1候補」の相対の書き方にする（LESSONS 029・024）。 -->

### IBus の候補ウィンドウ — T004

Criteria: SC3
Entry: M029 と同じ仮想環境（手順書の準備 1〜3: `nix build .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm --out-link /tmp/sekka-ibus-vm`、`NIX_DISK_IMAGE="$HOME/.cache/sekka-ibus-vm/sekka-ibus.qcow2" /tmp/sekka-ibus-vm/bin/run-sekka-ibus-vm`、ユーザー `sekka` でログイン）で、入力ソースに Sekka を足して切り替え、GNOME の「テキストエディター」の新しい文書で `Kanji` + Ctrl-J + Ctrl-J を打つ
States: 空: 候補が無い状態（何も打っていない・Ctrl-J を1回押した第1候補の表示中・確定の後・取消の後）では候補ウィンドウ（候補の並び）は出ない（ローマ字を打っている間はガイドの1行だけのポップアップは出うる）。読み込み中: 入力ソースを切り替えた直後・エディタを開いた直後は、最初の打鍵までエンジンが起動しておらず、最初の打鍵がわずかに遅れて届く（失われない）。誤り: 2回目の Ctrl-J で候補ウィンドウが出ない、候補が全部（全ページ分）並ぶ、ページ送りの矢印が出る、ラベルが無い・`1` `2` `3` の数字になる・`a. ` 以外の形、横に並ぶ、Ctrl-N で中身が変わらない。成功: 縦に今のページの候補（最大7件）が `a. ` `s. ` `d. ` `f. ` `j. ` `k. ` `l. ` のラベル付きで並び、先頭の候補が選ばれていて、ページ送りの矢印は出ず、Ctrl-N で次のページの候補とラベル（再び `a. ` から）に入れ替わり、Ctrl-P で最初のページの候補に戻る
Walkthrough:
1. 手順書（`ibus-sekka/docs/manual-check.md`）の「準備」どおりに新しいディスクのイメージから仮想環境を起動し、「入れる前の設定」を記録してから、入力ソースに Sekka を足して切り替える（M029 の行 E9-1・SC4-1 と同じ）。
2. 行 M030-CW-1: テキストエディターの新しい文書で `Kanji` + Ctrl-J + Ctrl-J を打ち、縦の候補ウィンドウに今のページの候補が `a. `〜`l. ` のラベル付きで出て、ページ送りの矢印が無いことを見る。
3. 行 M030-CW-2（E7）: 続けて Ctrl-N を押し、候補とラベルが次のページのものに入れ替わる（ラベルは `a. ` から）ことを見て、Ctrl-P で最初のページの候補に戻ることを見る。Esc で取消し、候補ウィンドウが消えることを見る。
4. 各行の合否と備考、日付・確かめたコミット・仮想環境の ibus と GNOME の版を手順書の記録欄（M030 の記録）と `wip/m030-ci` の draft PR のコメントの両方に書く（T008 が手順書に写す）。最後に「外す手順」で入力ソースを外し、仮想環境を止めてディスクのイメージと out-link を消す（N4）。

### IBus が既定のデスクトップのテキストエディタ — T004

Criteria: SC4
Entry: 上の仮想環境で GNOME の「テキストエディター」を開き、入力ソースを Sekka にする（Super+Space）
States: 空: 新しい文書は空で、何も打たなければプリエディットも候補ウィンドウもガイドの1行も無い。読み込み中: エディタの起動の直後や入力ソースの切り替えの直後は、最初の打鍵までエンジンが起動していないことがある（打鍵が遅れて届くだけで失われない）。誤り: ラベルのキーで候補が確定しない・ラベルの英字がそのまま文書に入る、ガイドが出ない・プリエディットや文書に入る（N5）、子音で止まっても約 0.4 秒後に切り替わらない、Ctrl-X のプロンプトが出ない・文書に確定される（N5）、Esc でやめたのに語が消える。成功: ラベルの `a`（最初）と `l`（最後）で選んだ候補がその場で文書に確定し（改行は入らない）、ローマ字を打つたびに候補の上の1行に `[` と `]` で囲んだその時の第1候補のガイドが出て（子音の打ちかけでは前のガイドのまま、約 0.4 秒止まると切り替わる）、Ctrl-X で「削除 …（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」のプロンプトが候補の上の1行に出て、Esc でやめると文書には何も入らない
Walkthrough:
1. 行 M030-ED-1（E8）: 新しい行で `Kanji` + Ctrl-J + Ctrl-J を打ち、最初のラベルのキー `a` を押して、最初の候補（その時の第1候補）が文書に確定し、候補ウィンドウが消え、改行が入らないことを見る。
2. 行 M030-ED-2（E8）: 続けて `Kanji` + Ctrl-J + Ctrl-J を打ち、最後のラベルのキー `l` を押して、1ページ目の7番目の候補が文書に確定することを見る。
3. 行 M030-ED-3: 続けて `Nihongo` を1文字ずつ打ち、候補の上の1行に `[日本語]`（その時の第1候補）が出て、プリエディットは打ったローマ字のまま、文書にはガイドが入らないことを見る。続けて `h` を打って止め、`h` を打った直後は前のガイドのまま、約 0.4 秒後に切り替わることを見る。Esc（または Ctrl-G）でローマ字とガイドを消す。
4. 行 M030-ED-4: `Kanji` + Ctrl-J の後に Ctrl-X を押し、候補の上の1行に「削除 その時の第1候補（かんじ）を辞書から消す？（Enter: 消す／Esc: やめる）」が出ることを見て、Esc でやめ、プロンプトが消えて第1候補の表示に戻り、文書に何も入っていないことを見る。最後に Enter で確定する。
5. 行 M030-ED-5: 手順書の注のとおり Ctrl-R（単語登録）は M031 まで使わない（打たない）ことを確かめた、と記録する。各行の合否と備考を手順書の記録欄と PR のコメントに書く（T008 が手順書に写す）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T005 | AC1 |
| SC1 | T005 | AC2 |
| SC1 | T005 | AC3 |
| SC1 | T005 | AC4 |
| SC1 | T006 | AC1 |
| SC1 | T006 | AC2 |
| SC1 | T006 | AC3 |
| SC2 | T003 | AC1 |
| SC2 | T003 | AC2 |
| SC2 | T003 | AC3 |
| SC3 | T004 | AC1 |
| SC3 | T008 | AC1 |
| SC4 | T004 | AC2 |
| SC4 | T008 | AC2 |
| SC5 | T002 | AC5 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T005 | e2e-ibus/test_candidate_paging.py |
| E2 | T005 | e2e-ibus/test_candidate_paging.py |
| E3 | T005 | e2e-ibus/test_candidate_paging.py |
| E4 | T006 | e2e-ibus/test_purge_candidate.py |
| E5 | T003 | e2e-ibus/test_realtime_guide.py |
| E6 | T003 | e2e-ibus/test_realtime_guide.py |
| E7 | T008 | tools/tests/test_ibus_manual_check.py |
| E8 | T008 | tools/tests/test_ibus_manual_check.py |

## Dependency notes

- T001 → T002（data）: T002 のハーネスと歩く骨組みの E2E は、T001 が送る `UpdateLookupTable`・`UpdateAuxiliaryText` の形と値（Interface contract「エンジンの表示の信号」）を読み解く。T001 が land していないと、候補表の信号が来ず歩く骨組みが通らない。
- T001 → T003（files と data）: T003 は T001 が書き換えた `ibus-sekka/src/engine.rs`・`factory.rs`・`main.rs`・`sekka_ffi.rs` に時計を足し、時計から同じ `UpdateAuxiliaryText` の形で送る。
- T002 → T003（data）: T003 の E2E（`e2e-ibus/test_realtime_guide.py`）は T002 のハーネスの API（Interface contract「e2e-ibus のハーネスの API」の `aux_state`・`wait_until`・`wait_for`・`ibus_sekka_factory`・`dict_from_skk`）を使う。
- T001・T002・T003 → T005（files と data）: T005 は T002 のハーネスの API と `fulldict_db` を使い、E2E で見つかった不具合を T001・T003 のファイル（`ibus-sekka/src/engine.rs`・`ibus_text.rs`・`sekka_ffi.rs`）で直しうる。land では T001・T003 の Verify も通す。
- T001・T002 → T006（data）: T006 の E2E は T002 のハーネスの API・`fulldict_db`・`dict_from_skk` を使い、T001 の契約の aux の中身（Ctrl-X のプロンプトがガイドに勝つ）を確かめる。T006 は ibus-sekka のファイルに触れない（エンジンの不具合を見つけたら NEEDS-ORCHESTRATOR で止まり、fix の task になる）。
- T004 → T008（files と data）: T008 は T004 が足した手順書の M030 の行と記録欄（Interface contract「手順書の M030 の行と記録欄」）に作者の記録を写し、`tools/tests/test_ibus_manual_check.py` に E7・E8 の記録の検査を足す。
- T004 と T001 は files が交わらず、互いのものを使わないので wave 1 の最初の層で並行に走る。T007 は deps なしで wave 2 の T005・T006 と並行に走る。
- CI の証拠（SC5、E5 の分布）: ガードが `gsd-path/M030` の push を止めるので（LESSONS 023）、ルート CI は使い捨てのブランチ `wip/m030-ci` から出す draft PR（`master` 向け）で回す。push には作者が push の許可の ref を作る必要がある（M029 の `wip/m029-ci`・PR #61 と同じ手順）。(1) wave 1 の T003 の land の後に回し、全ジョブ（e2e-ibus を含む）の結論と run の id を STATE の Log に残す。あわせて e2e-ibus のジョブを少なくとも3回走らせ（再実行を含む）、各回の `[GUIDE-E5]` の行（E5 の経過時間）を集めて STATE の Log と wave 1 の review に書く。上限 1.0 秒を超えた回があれば、wave 1 の review の前に E5 の幅について利用者の裁定を求める。wave 1 の review は run の結論を引いてから判定する（LESSONS 024）。(2) wave 2 の land の後にもう一度回し、全ジョブの緑を確かめる。milestone の PR（`gsd-path/M030` → `master`、ship で作る）の run が最終の証拠。
- 手確認の記録（SC3・SC4 の surface、E7・E8）: wave 2 の land（全ての product の task の land）の後、wave 3 の dispatch の前に、作者が新しいディスクのイメージから仮想環境を起動して T004 の手順書の M030 の行を打ち、結果を `wip/m030-ci` の draft PR のコメントに貼る。T008 がそれを手順書の記録欄に写す（決定「手確認の記録の時期」: 記録は手順書の記録欄と PR のコメントの両方、手順書への書き込みは build の間）。ship で milestone の PR を作ったら、同じ表をそのコメントにも貼る。final review は手順書の記録欄と PR のコメントを証拠に引く。
- DOCS-AUDIT の取り込み: User rulings の 5〜8（`ibus-sekka/docs/manual-check.md`）は T004、1〜4・9・13〜16 は T007。10〜12 は accept-drift で計画に入れない。
