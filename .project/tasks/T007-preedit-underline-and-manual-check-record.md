---
id: T007
title: プリエディットに下線の属性を1つ付け、E2E で属性を確かめ、手確認の手順書の準備5と記録欄を直す
wave: 3
deps: []
status: pending
agent: null
base: null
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
