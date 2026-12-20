# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

検査の形: reconstructed product（verify sidecar、HEAD e7b8f332e6bf911ef5f2b65e36c538f6a6a5be2e）。T007 の `base` は 5208de7aacf5669abc9af644c379ee59c1a16f11、land のコミットは ed20de75cfc2018c357e86a55a3c9e7c453fcb9e（`git log` で親が 5208de7 であることを確かめた）。差分は `git diff 5208de7 ed20de7` で読んだ。Verify の証拠は `.project/build/verify-ledger.jsonl` の T007 の行（commit ed20de7、base 5208de7、cwd は sidecar task-t007-verify、result pass、recorded_at 2026-12-19T16:06:51Z）と、task の Log の orchestrator Verify（pass、exit 0）と T003〜T006 の regression Verify（どれも pass、exit 0。cargo test 33 件、e2e-ibus 全体 60 件 passed）。task の Verify は再実行していない。

## T007 — プリエディットに下線の属性を1つ付け、E2E で属性を確かめ、手確認の手順書の準備5と記録欄を直す: pass

- ✅ T007/AC1 — `ibus-sekka/src/ibus_text.rs` の `preedit_ibus_text` が空でない本文に `underline_attribute(0, chars().count())` を1つ入れた `IBusAttrList`（`attr_list(vec![underline])`、`(sa{sv}av)` の外形は不変）を付け、空の本文は `ibus_text`（空の属性）を返す。`underline_attribute` は `("IBusAttribute", {}, 1u32, 1u32, start, end)` の `Structure`（`(sa{sv}uuuu)`）で、`Value::new` で variant に包まれる。単体テスト `preedit_kanji_has_one_single_underline_to_2`・`preedit_romaji_has_one_single_underline_to_4`（属性ちょうど1つ、シグネチャ `(sa{sv}uuuu)`、型名・空の attachments・1・1・0・end）・`empty_preedit_has_no_attributes`・`committed_text_has_no_attributes` が regression Verify of T003 の出力で `ok`、`test result: ok. 33 passed; 0 failed`。モジュールの doc の「no underline」「always empty」は消え、Verify の `grep -qE "no underline|always empty"` の否定の検査も通った（ledger pass）。
- ✅ T007/AC2 — `e2e-ibus/test_preedit_underline.py` は fixture `ibus_sekka`（`e2e-ibus/conftest.py` の隔離ハーネス、変更なし）で、`IBusSession._move_signals` が `UpdatePreeditText` の IBusText の variant から `_ibus_text_attrs` で `(type, value, start, end)` を読んだ `preedit_attrs` を比べる（シグナルの実の属性を読んでいる。`ibus_helpers.py` の差分）。`kanj` で `[(1, 1, 0, 4)]`、`Kanji` + Ctrl-J の 漢字 で `[(1, 1, 0, 2)]`、Enter の確定（`[("commit", "漢字")]`）の後の空のプリエディットで `[]`、各テストで `daemon_log` に `kanj`・`Kanji`・`漢字` が無いこと（N2）を確かめる。`events` のタプルの形は変えていない。Log の regression Verify of T006 の出力で e2e-ibus 全体が `60 passed`（`-n auto`、16 workers）、coder の Log で新しい E2E 3 件が緑。
- ✅ T007/AC3 — `ibus-sekka/docs/manual-check.md` の準備5から journalctl の手順が消え、`grep -i dic /proc/$(pgrep -f engine-sekka)/maps` と「行の末尾のパスに `master-dict.db`」の判定、ibus-daemon がエンジンの標準エラーを捨てる理由の1行がある。`tools/tests/test_ibus_manual_check.py` の `test_preparation_finds_master_dict_via_proc_maps` がコマンド・`/proc/`・`maps`・`pgrep -f engine-sekka`・`master-dict.db` と手順書全体に `journalctl` が無いことを確かめる。Verify の `grep -q journalctl` の否定と `tools/tests/test_ibus_manual_check.py` の実行が ledger の pass に含まれる。
- ✅ T007/AC4 — 確認の表の合否は E9-1・SC4-1・SC4-3・SC5-1・SC5-2・SC5-3 が「合」、SC4-2 だけ「否」で備考「変換は出るが下線なし（パッチの前）。パッチの後の打ち直しは記録欄」（表は5列のまま）。「M029 の記録」に日付 2026-12-19、確かめたコミット「記録なし（final review の Reviewed HEAD は 6f09876）」、nixpkgs の rev e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、ibus 1.5.33、GNOME 49.4、マスター辞書のパス `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`（`IBUS_SEKKA_DATADIR` の側、/proc の maps）、気づいたこと（journalctl で行が出ない・VM 内に fcitx5 なし・下線なし）があり、作者の 2026-12-19 の記録（task の Context に写された STATE の Log）と一致する。作者が書く欄（「パッチの後の SC4-2 の打ち直し」の日付・確かめたコミット・合否・備考、「外す手順を行った結果」の結果、「入れる前の設定」の入力ソースの一覧・動いている入力メソッドのフレームワーク）は値が空のまま残り、作者の観察は作られていない。`test_e9_table_results_recorded`・`test_e9_m029_record_filled`・`test_e9_author_fields_after_land_exist`（欄の有無だけを見る）が足され、Verify の tools の実行が pass。
- ✅ T007/AC5 — ledger の T007 の行（pass）の command が `cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo test --locked && cargo build --release --locked` を `set -e` で走らせ、Log の出力の末尾に `Finished release profile`。`git diff 5208de7 ed20de7 --name-only` は task の `files` の6つと T007 の task ファイルだけで、`e2e/`・`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`・`flake.nix`・`flake.lock` の変更は無い。
- ✅ 憲章の確認 — `ibus-sekka/` の追加・変更したコメントと doc は英語、`e2e-ibus/` と手順書・tools の検査は日本語。`ibus_text.rs`・`engine.rs` に `unsafe` は無い。`engine.rs` の差分は `emit` のプリエディットの側を `preedit_ibus_text` に替えた1か所と use の行だけで、`CommitText` は `ibus_text`（属性なし）のまま、ログの行（`failed to send ...`）に中身は出ない。表示は IBus の標準のシグナル `UpdatePreeditText` の属性で行う。

Warnings (non-blocking):
- task の Log の orchestrator Verify の項目の日付が 2026-12-19 で、coder の項目（2026-12-20）より前に並ぶ。ledger の recorded_at（2026-12-19T16:06:51Z）と合っており、証拠の中身には影響しない。

Contract violations (blocking):
- none（変更したパスは task の `files` と T007 の task ファイルだけ。task ファイルの変更は frontmatter の `status`・`agent`・`base` と Log の追記だけで、契約の本文は変わっていない）

## Intent coverage

### SC4 — IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。: pass
- ✅ コードの部分: プリエディットに下線（single、0〜文字数）の IBusAttribute が1つ付き、確定と空のプリエディットは属性なし（T007/AC1・AC2 の証拠、単体テスト 33 件・e2e-ibus 60 件が緑）。PATCH-FINDINGS P001 の Fix direction (1)〜(4) のうちコーダーの分が入った。
- ✅ E9（held-out、PLAN の Held-out checks で T005 の `tools/tests/test_ibus_manual_check.py`）: T007 が足した E9 の検査3件を含む `tools/tests/test_ibus_manual_check.py` が T007 の Verify（ledger pass）と regression Verify of T005（`426 passed`）で緑。記録欄は作者の 2026-12-19 の記録（E9-1 合、SC4-1 合、SC4-2 否（下線なし、パッチの前）、SC4-3 合）を写している。
- ✅ N4（judgment）: 手順書は「入れる前の設定」の節（入力ソースの一覧・動いている入力メソッドのフレームワークの記録欄）と「外す手順」と「外す手順を行った結果」の欄を持つ。作者の2項と結果は land の後に書く空の欄として残る（PLAN の Wave 3 の注）。
- Excluded by C1: surface の walkthrough の合否（パッチの後に作者が仮想環境で SC4-2 を打ち直して下線付きのプリエディットを確かめた記録、入れる前の設定の2項、外す手順の結果）。C1 の3により SC4 の証拠は作者の手確認の記録で、検証役は届かない。この wave では作者の打ち直しを待つ状態とし、wave の失敗にしない。final review がその記録を証拠に判定する。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: final review の SC4 は、作者が land の後に手順書の記録欄（パッチの後の SC4-2 の打ち直し・入れる前の設定の2項・外す手順の結果）と milestone の PR のコメントに書く結果を待つ。
