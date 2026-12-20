---
id: T007
title: プリエディットに下線の属性を1つ付け、E2E で属性を確かめ、手確認の手順書の準備5と記録欄を直す
wave: 3
deps: []
status: done
agent: build_T007
base: 5208de7aacf5669abc9af644c379ee59c1a16f11
worktree: null
task_branch: null
files:
  - ibus-sekka/src/ibus_text.rs
  - ibus-sekka/src/engine.rs
  - e2e-ibus/ibus_helpers.py
  - e2e-ibus/test_preedit_underline.py
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
---

# T007 — プリエディットに下線の属性を1つ付け、E2E で属性を確かめ、手確認の手順書の準備5と記録欄を直す

## Context

final review（`.project/review/FINAL.md`、Reviewed HEAD 6f098762ec94fba9fb7da07178ec6dc09ec71934）で SC4 が not-met になった。パッチの所見 P001（`.project/review/PATCH-FINDINGS.md`、Locator SC4）をそのまま写す:

- **Evidence**: surface の Walkthrough の行 SC4-2 が手順書に書いた期待を満たさない: プリエディットに下線が無く、未確定の文字と確定した文字の見分けがつかない（エンジンが `UpdatePreeditText` の IBusText に空の IBusAttrList を送る）。あわせて、E9 の証拠の置き場所である手順書の記録欄が空で、N4 の「入れる前の設定」の記録も空。準備5のマスター辞書の確かめ方（journalctl）は実機で使えない。
- **Fix direction**: パッチの task を1つ立てる。(1) SYNTHESIS.md:60 の決定を利用者の裁定どおりに改め、`ibus-sekka/src/ibus_text.rs` でプリエディットの IBusText に下線の IBusAttribute を1つ付ける（`("IBusAttribute", {}, type=1 underline, value=1 single, start_index=0, end_index=プリエディットの文字（コードポイント）の数)`、シグネチャ `(sa{sv}uuuu)`。確定の `CommitText` は属性なしのまま、空のプリエディットは属性なし）。(2) ibus-sekka の単体テストで属性の型・値・範囲（`漢字` で end 2、`kanj` で end 4）を縛り、`e2e-ibus/` に `UpdatePreeditText` の属性を読んで下線1つ・0〜文字数を確かめるテストを足す（N2 の否定の検査はそのまま）。(3) `ibus-sekka/docs/manual-check.md` の準備5を直す: ibus-daemon はエンジンの標準エラーを捨てるので、`pgrep -f ibus-engine-sekka` の pid の `/proc/<pid>/maps` で `master-dict.db` のパスを見る形にし、`tools/tests/test_ibus_manual_check.py` も合わせる。(4) 作者の記録（E9-1・SC4-1〜3・SC5-1〜3 の合否、日付・コミット・nixpkgs の rev・ibus と GNOME の版・マスター辞書のパス・気づいたこと）と、N4 の「入れる前の設定」の2項を記録欄に書き、外す手順を行った結果も残す。(5) パッチの land の後、作者が VM で SC4-2 を打ち直して下線付きのプリエディットを確かめ、記録欄と milestone の PR のコメントの両方に載せる。

Fix direction の (1) のうち SYNTHESIS の改訂は済んでいる（`.project/research/SYNTHESIS.md:60` の決定「プリエディットのカーソルの位置（E2）と表示の形」: 「プリエディットの IBusText には、全体（0 からプリエディットの文字（コードポイント）の数まで）に下線（single）の IBusAttribute（`(sa{sv}uuuu)`）を1つ付ける。確定の IBusText と空のプリエディットは属性なし（User rulings R2）」）。利用者の裁定 R2（SYNTHESIS User rulings）: "M029 で直す (Recommended) — 未確定と確定の見分けがつかず、fcitx5 版とも揃わない。直すのはプリエディット全体に下線の属性を1つ付けるだけで小さい。E2E で属性を確かめる。SYNTHESIS の決定を改め、パッチの task で入れてから、VM で SC4-2 を打ち直す"。この task は (1) のコード・(2)・(3)・(4) のうちコーダーが書ける分を持つ。(5) と、(4) のうち作者しか書けない分（入れる前の設定の2項、外す手順を行った結果、パッチの後の SC4-2 の打ち直し）は land の後の作者の手順で、この task の AC ではない（PLAN.md の Wave 3 の注）。

作者の手確認の記録（`.project/STATE.md` の Log、2026-12-19 ship）: NixOS の仮想環境、IBus 1.5.33、GNOME Shell 49.4、nixpkgs e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、VM 内に fcitx5 のプロセスなし。E9-1 OK、SC4-1 OK、SC4-2「変換は出るが下線なし」（手順書の期待「下線付きの未確定の文字」を満たさない。エンジンが IBusAttrList を空で送るため）、SC4-3 OK、SC5-1 OK、SC5-2 OK、SC5-3 OK。マスター辞書は /proc の maps で `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`（`IBUS_SEKKA_DATADIR` の側）。準備 5 の journalctl では ibus-engine-sekka の行が出ない（ibus-daemon がエンジンの標準エラーを捨てるとみられる、`--verbose` で起こしたときだけ残る）。作者の記録に確かめたコミットの明記は無い。仮想環境にはホストのクリップボードが無く、端末のコマンドは手で打つ。

現状のコード: `ibus-sekka/src/ibus_text.rs` の `ibus_text(text)` が `("IBusText", {}, text, <("IBusAttrList", {}, [])>)` を作り、モジュールの doc（11〜12行）に「M029 sends no attributes (no underline), so the list is always empty」とある。`ibus-sekka/src/engine.rs` の `emit`（146行付近）が確定（`commit_text`）とプリエディット（`update_preedit_text`）の両方に同じ `ibus_text` を使う。E2E のハーネス `e2e-ibus/ibus_helpers.py` の `IBusSession._move_signals` は `UpdatePreeditText` の IBusText から本文だけを取り出し（`_ibus_text`）、属性は捨てている。

## Approach

- 属性（`ibus-sekka/src/ibus_text.rs`）: プリエディット用の IBusText を作る関数を足し（名前はコーダーが決める）、空でない本文には IBusAttrList の `av` に IBusAttribute を1つだけ入れる: `("IBusAttribute", {}, 1u32 /* IBUS_ATTR_TYPE_UNDERLINE */, 1u32 /* IBUS_ATTR_UNDERLINE_SINGLE */, 0u32, 本文の文字（コードポイント、`chars().count()`）の数 as u32)`、シグネチャ `(sa{sv}uuuu)`、variant に包む。空の本文は属性なし（今の空の IBusAttrList）。確定の `CommitText` は今の `ibus_text`（属性なし）のまま。IBusText と IBusAttrList の外形（`(sa{sv}sv)`・`(sa{sv}av)`）は変えない。モジュールの doc の「no underline」の文を新しい形に直す。コメントは英語（公開サブツリー）。`unsafe` は足さない（このファイルは C ABI の呼び出しでない）。
- エンジン（`ibus-sekka/src/engine.rs`）: `emit` のプリエディットの側だけ新しい関数に替える。確定・素通し・フォーカスの喪失・reset の振る舞い（決定「確定と素通しの返し方」「フォーカスの喪失と reset」）とカーソルの換算（`cursor_chars`）は変えない。判断を IBus 側に書かない（CHARTER veto）。ログに打鍵・プリエディット・確定の中身を足さない（N2、judgment）。
- 単体テスト（`ibus_text.rs` の `#[cfg(test)]`）: プリエディットの IBusText の属性が型名 `IBusAttribute`・空の attachments・type 1・value 1・start 0・end（`漢字` で 2、`kanj` で 4）で、ちょうど1つで、シグネチャ `(sa{sv}uuuu)` であること。空のプリエディットと確定の IBusText（`ibus_text`）は属性の配列が空であること。既存の4つのテストは確定の側の形を縛るものとして緑のまま残す。
- E2E のハーネス（`e2e-ibus/ibus_helpers.py`）: 属性を読めるようにする。ただし T004 の Interface contract の `events` の要素の形（`("preedit", text, cursor_pos, visible)` など）と既存の名前・形は変えない（既存の E2E はタプルの形で比べている）。たとえば `IBusSession` に、`preedit` の事象ごとに属性の列 `[(type, value, start_index, end_index), ...]` を届いた順に足す並びの記録（`preedit_attrs: list[list[tuple[int, int, int, int]]]`、`clear_events()` で一緒に空にする）を足す形。jeepney の variant は `(signature, value)` の組で、IBusText の4番目が IBusAttrList の variant、その3番目が IBusAttribute の variant の配列、各 IBusAttribute の値の3〜6番目が type・value・start・end。
- E2E のテスト（`e2e-ibus/test_preedit_underline.py`、新しいファイル、テストとコメントは日本語）: fixture `ibus_sekka` を使い、(a) `kanj` を打った後の最後のプリエディットの属性がちょうど `[(1, 1, 0, 4)]`、(b) `Kanji` + Ctrl-J の後の最後のプリエディット（漢字）の属性がちょうど `[(1, 1, 0, 2)]`、(c) 続く Enter での確定の後の空のプリエディットの属性が `[]`。各テストの後に `daemon_log` に打ったローマ字と 漢字 が無いこと（N2 の否定の検査を同じ形で）。`-n auto` で並列に走り、テスト同士で何も共有しない。`e2e/` のファイルは読むだけで変えない。
- 手順書（`ibus-sekka/docs/manual-check.md`）の準備5: journalctl の手順を消し、ibus-daemon はエンジンの標準エラーを捨てる（`--verbose` で起こしたときだけ残る）ので見えないことを1行で書き、代わりに端末で `grep -i dic /proc/$(pgrep -f engine-sekka)/maps` を打って、行の末尾のパスに `master-dict.db` があれば見つかっている、と書く（`IBUS_SEKKA_DATADIR` の側なら `/nix/store/...-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`、`XDG_DATA_DIRS` の側ならそちらの `share` の下）。何も出なければ見つかっていない（エンジンが起動していないなら SC4-1 の後か確かめる）。仮想環境にはホストのクリップボードが無く手で打つので、コマンドは短いまま保つ。SC4-2 の期待（下線付きの未確定の文字）は変えない。
- 手順書の記録: 確認の表の合否・備考に作者の 2026-12-19 の記録を写す（E9-1・SC4-1・SC4-3・SC5-1〜3 は「合」、SC4-2 は「否」で備考に「変換は出るが下線なし（パッチの前）。パッチの後の打ち直しは記録欄」）。「M029 の記録」に、日付 2026-12-19、確かめたコミット「記録なし（final review の Reviewed HEAD は 6f09876）」、nixpkgs の rev e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、ibus 1.5.33、GNOME Shell 49.4、マスター辞書のパス（上の `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-.../master-dict.db`、`IBUS_SEKKA_DATADIR` の側、/proc の maps で見た）、気づいたこと（journalctl では行が出なかった・VM 内に fcitx5 のプロセスなし・下線が無かった）を書く。PR のコメントの URL は「未（PR は ship の後に作る）」。作者が land の後に書く欄をはっきり残す: 「パッチの後の SC4-2 の打ち直し」（日付・コミット・合否・備考）、「入れる前の設定」の2項（新しいイメージで打ち直すときに記録）、「外す手順を行った結果」。コーダーはこれらの欄を空のまま（作者が書く、と明記して）残し、作者の観察を作らない。
- 記録の書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則（`_section`・`_table_rows`・記録欄の欄の名前）に合わせる（LESSONS 028: 手順書に写す値の形が別の検査の抜き出しに当たることがある）。表の行は5列のまま、`|` を値に入れない。
- 検査（`tools/tests/test_ibus_manual_check.py`）: 準備5の検査を新しい形に直す（準備に `/proc/` と `maps` と `pgrep -f engine-sekka` と `master-dict.db` があり、`journalctl` が手順書に無い）。E9（held-out、T005 の行）の検査を足す: 確認の表の7行の合否がどれも「合」か「否」で空でない、「M029 の記録」の日付・nixpkgs の rev・ibus の版・GNOME の版・マスター辞書のパスの欄が埋まっている、パッチの後の SC4-2 の打ち直しの欄・入れる前の設定の欄・外す手順の結果の欄が記録欄（または入れる前の設定の節）にある。既存の検査（N4 のホストの設定に触れない・ユーザー辞書の注・節の順など）は緑のまま。作者が後で欄を埋めても落ちない形にする（欄の有無を見て、作者の欄の空・非空は見ない）。

## Interface contract

None

## Intent coverage

- SC4

## Acceptance criteria

1. SC4: `ibus-sekka` の単体テストが、プリエディットの IBusText の IBusAttrList に IBusAttribute がちょうど1つあり、その形が `("IBusAttribute", {}, 1, 1, 0, n)`（シグネチャ `(sa{sv}uuuu)`、n は本文の文字（コードポイント）の数で `漢字` → 2、`kanj` → 4）であることと、空のプリエディットと確定の IBusText（`CommitText` に渡すもの）の属性の配列が空であることを確かめて緑。`ibus-sekka/src/ibus_text.rs` のモジュールの doc に「no underline」「always empty」が残っていない。
2. SC4: `e2e-ibus/test_preedit_underline.py` が、隔離した ibus-daemon で `UpdatePreeditText` の属性を読み、`kanj` のプリエディットで `[(1, 1, 0, 4)]`、`Kanji` + Ctrl-J の 漢字 で `[(1, 1, 0, 2)]`、Enter の確定の後の空のプリエディットで `[]` であることと、`daemon_log` に打ったローマ字と 漢字 が無いこと（N2）を確かめて緑。`(cd e2e-ibus && python3 -m pytest -n auto)` の全体（T004・T006 のテストを含む）が緑。
3. SC4: `ibus-sekka/docs/manual-check.md` の準備5に `journalctl` が無く、`grep -i dic /proc/$(pgrep -f engine-sekka)/maps` で行の末尾の `master-dict.db` のパスを見る手順があり、`tools/tests/test_ibus_manual_check.py` がそれを確かめて緑。
4. SC4・E9（held-out の辺で、裁定は「入れた直後の最初の起動で、入力ソースの一覧に Sekka が出て `Kanji` + Ctrl-J → 漢字、Enter で確定になること。検証役（エージェント）は手で確かめる環境に届かないので、作者が手確認の手順書の記録欄に書いた結果を証拠にする」）: 手順書の確認の表の7行の合否が作者の 2026-12-19 の記録どおり（SC4-2 だけ「否」、備考に下線なし・パッチの前）で、「M029 の記録」に日付・nixpkgs の rev・ibus 1.5.33・GNOME Shell 49.4・マスター辞書のパス・気づいたことが書かれ、作者が land の後に書く欄（パッチの後の SC4-2 の打ち直し、入れる前の設定の2項、外す手順の結果）が空の欄として残っている。`tools/tests/test_ibus_manual_check.py` がこれらの欄の有無と表の合否の値を確かめて緑。
5. `ibus-sekka` の `cargo fmt --check`・`cargo clippy --locked --all-targets -- -D warnings`・`cargo test --locked`・`cargo build --release --locked` が緑。`git diff` に `e2e/`・`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`・`flake.nix`・`flake.lock` の変更が無い。

## Verify

```bash
nix develop --command bash -c 'set -e
(cd libsekka && cargo build --release --bin sekka-dict-tool)
(cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked)
if grep -qE "no underline|always empty" ibus-sekka/src/ibus_text.rs; then exit 1; fi
if grep -q journalctl ibus-sekka/docs/manual-check.md; then exit 1; fi
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py
python3 -m pytest -p no:cacheprovider -c e2e-ibus/pytest.ini --rootdir e2e-ibus -n auto e2e-ibus/test_preedit_underline.py
cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto'
```

Heavy: yes

## Log

- 2026-12-19 — created by planner (patch mode, PATCH-FINDINGS P001)
- 2026-12-20 — build_T007（coder）: `ibus_text.rs` に `preedit_ibus_text`（空でない本文に `("IBusAttribute", {}, 1, 1, 0, 文字数)` を1つ、空は属性なし）・`underline_attribute` を足し、モジュールの doc を直し、単体テスト4件（漢字→end 2、kanj→end 4、空のプリエディットと確定は属性なし）を足した。`engine.rs` の `emit` のプリエディットの側だけ `preedit_ibus_text` に替えた。`ibus_helpers.py` に `preedit_attrs`（`clear_events()` で一緒に空にする）を足し、`events` の形は変えていない。`e2e-ibus/test_preedit_underline.py` を新しく足した（テスト名に打ったローマ字・漢字を入れない。tmp のパスがログに出ても N2 の検査に当たらないように）。手順書の準備5を /proc の maps の形に直し（journalctl を消した）、確認の表の合否・M029 の記録を作者の 2026-12-19 の記録から写し、作者が書く欄（パッチの後の SC4-2 の打ち直し・外す手順を行った結果・入れる前の設定の2項）を空のまま残した。`test_ibus_manual_check.py` の準備5の検査を差し替え、E9 の検査3件を足した。Verify（dispatch_driver verify）: pass（cargo test 33 件・tools 21 件・新しい E2E 3 件・e2e-ibus 全体 60 件が緑、clippy・fmt・release build 緑）。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
     Compiling serde_derive v1.0.230
     Compiling tracing-attributes v0.1.32
     Compiling async-trait v0.1.92
     Compiling serde_repr v0.1.21
     Compiling async-recursion v1.2.0
     Compiling tracing v0.1.45
     Compiling polling v3.12.0
     Compiling async-signal v0.2.15
     Compiling async-process v2.6.0
     Compiling zvariant_utils v4.2.0
     Compiling enumflags2 v0.7.12
     Compiling zcheapstr v1.4.0
     Compiling zvariant_derive v5.15.1
     Compiling zvariant v5.15.1
     Compiling sekka v0.19.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/libsekka)
     Compiling zbus_names v4.3.5
     Compiling zbus_macros v5.19.0
     Compiling zbus v5.19.0
     Compiling ibus-sekka v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/ibus-sekka)
      Finished `release` profile [optimized] target(s) in 9.93s
  ```
- 2026-12-19 — orchestrator regression Verify of T003 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  test factory::tests::engine_paths_are_numbered ... ok
  test ibus_text::tests::attr_list_is_empty_with_the_ibus_signature ... ok
  test ibus_text::tests::committed_text_has_no_attributes ... ok
  test ibus_text::tests::empty_preedit_has_no_attributes ... ok
  test ibus_text::tests::empty_text_keeps_the_same_shape ... ok
  test ibus_text::tests::ibus_text_has_the_ibus_signature ... ok
  test ibus_text::tests::ibus_text_holds_type_name_attachments_text_and_attr_list ... ok
  test ibus_text::tests::preedit_kanji_has_one_single_underline_to_2 ... ok
  test ibus_text::tests::preedit_romaji_has_one_single_underline_to_4 ... ok
  test engine::tests::reset_commits_then_clears ... ok
  test engine::tests::ctrl_j_converts_and_enter_commits_then_passes_the_key ... ok
  test engine::tests::focus_out_commits_nothing_and_clears ... ok
  
  test result: ok. 33 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/3e50731349f99219/out/ibus_engine_sekka-3e50731349f99219)
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-19 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  plugins: xdist-3.8.0
  collected 39 items
  
  tools/tests/test_public_workflows.py ................................... [ 89%]
  ....                                                                     [100%]
  
  ============================== 39 passed in 0.17s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/e2e-ibus
  configfile: pytest.ini
  plugins: xdist-3.8.0
  created: 4/4 workers
  4 workers [37 items]
  
  .....................................                                    [100%]
  ============================== 37 passed in 0.69s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
- 2026-12-19 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_public_workflows.py ................................... [ 66%]
  ....                                                                     [ 67%]
  tools/tests/test_readme_install.py ..................................... [ 75%]
  .....                                                                    [ 76%]
  tools/tests/test_windows_dictionary.py ........                          [ 78%]
  tools/tests/test_windows_installer.py .........................          [ 84%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 426 passed in 3.50s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  this derivation will be built:
    /nix/store/yymw2jqha1xppbd23pci74gsk600b0bv-ibus-sekka-dev-0.1.0.drv
  building '/nix/store/yymw2jqha1xppbd23pci74gsk600b0bv-ibus-sekka-dev-0.1.0.drv'...
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  ```
- 2026-12-19 — orchestrator regression Verify of T006 (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  
  ....................                                                     [100%]
  ============================== 20 passed in 1.12s ==============================
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify/e2e-ibus
  configfile: pytest.ini
  testpaths: .
  plugins: xdist-3.8.0
  created: 16/16 workers
  16 workers [60 items]
  
  ............................................................             [100%]
  ============================== 60 passed in 1.59s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
      Finished `release` profile [optimized] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.03s
       Running unittests src/main.rs (target/debug/build/ibus-sekka/3e50731349f99219/out/ibus_engine_sekka-3e50731349f99219)
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
