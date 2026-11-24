# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

検査の方式: Reconstructed product（verify sidecar `b790ee5fd1c5396d7cb36d6ad88a4a8a69383bf4`、bound branch `gsd-path/M001`）。各 task の diff は `git show <landing>`（landing^..landing）で読み、Verify の証拠は各 task の Log の `orchestrator Verify (isolate gsd-path-task/T00N): pass, exit 0` と `.git/gsd-path/dispatch/gsd-path-M001/T00N/*/verify.json`（3件とも `"base": "c6f0b1f1…"`、`"location": "isolate gsd-path-task/T00N"`、`"exit_code": 0`）を使った。task Verify と Project verify は再実行していない。

SHA の確認: 3 task とも task file の `base` は `c6f0b1f1c8872219c05e6ca0ae5291c2ba13dcdf`。landing の親は T002 `cf011e8^`=`c6f0b1f`、T003 `a85a0f7^`=`cf011e8`、T001 `ac71859^`=`a85a0f7`（直列の landing）。`git diff --stat c6f0b1f a85a0f7 -- libsekka/src/conversion.rs libsekka/tests e2e` と `git diff --stat c6f0b1f cf011e8 -- CLAUDE.md PUBLISHING.md .planning .claude .specify` はどちらも空なので、各 landing の宣言ファイルの blob は base＋その task の patch と一致する。`ac71859..b790ee5` の差分は `.project/build/verify-ledger.jsonl` の1行だけ。

## T001 — 先頭2文字が大文字の入力（KAnji）を SKK と同じ規則で救い、単体テストと隔離 E2E で固定する: pass

- ✅ T001/AC1 — `libsekka/src/conversion.rs` の `find_okuri_start_after_uppercase_head`（ac71859 の +214〜227 行付近）は、先頭が大文字のときだけ使われ、`RomajiConverter::new()` に1文字ずつ `feed`（`flush` なし）し、「それまでに出力があるか」（`settled`）を feed の前に見る1回の走査で、SYNTHESIS「SC1 の判定方式」どおり。`raw_input` は書き換えない。`uppercase_rescue_lowers_a_second_capital_after_a_consonant_only_stem` が `KAnji`・`SHIneru`・`KYOu`・`NAka` を `Kanji` 等と同じ `KanjiConvert`・`None`、`raw_input == "KAnji"` と固定し、recorded output で `... ok`。
- ✅ T001/AC2 — E2: `uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant` が `assert_same_decision("NAka", "Naka")` と `okuri_position == None` を固定。recorded output `test conversion::tests::uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant ... ok`。
- ✅ T001/AC3 — E3: `uppercase_rescue_rechecks_after_lowering_the_first_hit` が `KAnJi` を `KanJi` と同じ `OkuriMarker`・`Some(3)` と固定。recorded output `... ok`。
- ✅ T001/AC4 — E4: `uppercase_rescue_leaves_a_lowercase_head_unchanged` が `kAnji` → `KanjiWithOkuri`・`Some(1)`。先頭が小文字の分岐は従来の `find_second_uppercase` のまま（`if first_is_upper { … } else { find_second_uppercase(raw_input) }`）。recorded output `... ok`。
- ✅ T001/AC5 — E5: `uppercase_rescue_reads_all_caps_as_second_letter_lowered` が `KANJI` を `KaNJI` と同じ `OkuriMarker`・`Some(2)` と固定。recorded output `... ok`。
- ✅ T001/AC6 — E6: `libsekka/tests/uppercase_rescue.rs::rescued_input_shares_learning_with_the_lowered_input` は C ABI で辞書 `かんじ /漢字/幹事/` とユーザー辞書を開き、`Kanji` の第1候補が 漢字 であることを確かめたうえで、`KAnji` の選び直しで第1候補でない 幹事 を選んで確定し、その後の `Kanji` の preedit と候補の先頭が 幹事 であることを assert する。recorded output `rescued_input_shares_learning_with_the_lowered_input ... ok`、`Running tests/uppercase_rescue.rs`、`test result: ok. 1 passed`。置き場所が crate 内の `mod tests` でなく統合テストであることは、PLAN.md `## Held-out checks` の E6 行（`libsekka/tests/uppercase_rescue.rs::rescued_input_shares_learning_with_the_lowered_input`）と task の Approach・AC6 が名指ししている場所そのもので、契約どおり。
- ✅ T001/AC7 — `uppercase_rescue_counts_passed_through_characters_as_output` が `XnAka`・`K1Anji`・`KSHIneru` を `OkuriMarker`・`Some(2)`（救済しない、送りありのまま）、`uppercase_rescue_keeps_okurigana_once_kana_is_settled` が `AU`→`Some(1)`、`OkonaU`→`Some(5)`、`KaNji`→`Some(2)`、`KanJi`→`Some(3)`、`KKa`→`KanjiConvert`・`None` を固定し、どちらも recorded output で `ok`。既存の `conversion.rs` のテストに `-` 行は無い（diff の `-` は `find_second_uppercase` の呼び出しとそのコメント2行だけ）。AC7 の「現行どおり位置1」は字句どおりには満たさないが、判定は次のとおり: (1) base `c6f0b1f` の `find_second_uppercase` は2文字目以降の最初の大文字の位置を返すので、`XnAka`・`K1Anji` は変更前から位置2であり、「現行どおり」と「位置1」は AC の中で両立しない。(2) `KSHIneru` は、上位の SYNTHESIS「SC1 の判定方式」の左から順の述語（`K` の feed は出力0 → `S` は救って小文字 → `ks` の feed が `k` を素通しで出す → `H` が送りの開始）で位置2になる。位置1を返すには、出力0の時点の `S` を送りの開始にする必要があり、AC1 が求める SYNTHESIS の述語と INTENT E3（「条件に当たった最初の1文字だけを小文字にしてから判定し直し」）に反する。(3) User ruling D1 の文言は「`XnAka`・`K1Anji`・`KSHIneru` は救わず、現行どおり送りありになる」で、位置ではなく「救わない（`KanjiConvert` にしない）・送りあり」を決めている。実装はその3例とも `OkuriMarker` のままで D1 (a) を満たす。AGENTS.md の権威順（SYNTHESIS は task file より上）により、AC7 の数字の誤りは planner の書き損じと判断し、達成と読める合理的な読み（救わず送りあり）で pass にする。下の Warnings に記す。
- ✅ T001/AC8 — `e2e/test_uppercase_rescue.py` の `SC1_CASES`（`KAnji`→漢字、`SHIneru`→死ねる、`KYOu`→今日、`NAka`→中、`KAnJi`→感じ）を、1セッションで typed と intended を続けて変換し、preedit の一致、CommitString の一致、期待の語であることの3つを assert する。recorded output `test_uppercase_rescue.py .........` `15 passed`（skip・xfail なし）。変更前の赤は Log（AC13）にある。
- ✅ T001/AC9 — `test_語幹にかながある入力の送りあり変換は変わらない` が `[("合う","合う"),("行う","行う"),("感じ","感じ")]` を assert。recorded output で cargo `459+21+14+3+18+1 = 516 passed`（既存 508＋新規 8）、`1 ignored`、ctest `100% tests passed, 0 tests failed out of 85`、`test_uppercase_patterns.py ......`（6 passed）。
- ✅ T001/AC10 — `test_リアルタイムガイドでもKAnjiはKanjiと同じ第1候補を出す` は素通しの Ctrl-J（`handled is False`）で窓を開け、`KAnji` の auxUp と `Kanji` の auxUp を比べ、後者が `[漢字]` であることも assert。`test_スラッシュ区切りの後でもKAnjiはKanjiと同じ確定結果になる` は `Linux/KAnji` と `Linux/Kanji` の確定の連結を比べ、`Linux漢字` を assert。recorded output で両方 passed（9本すべて `.`）。
- ✅ T001/AC11 — `test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる` が Ctrl-J → Ctrl-J → Ctrl-L で preedit `KAnji`、続く打鍵で CommitString `["KAnji"]`、Ctrl-G で CommitString `["KAnji"]` を assert。recorded output passed。
- ✅ T001/AC12 — `e2e/conftest.py` の diff は `_skip_or_fail_without_fulldict`（`os.environ.get("SEKKA_E2E_REQUIRE_FULLDICT") == "1"` のとき `pytest.fail`、それ以外は `pytest.skip`）の追加、`fulldict_db`・`cmake_master_dict` の `pytest.skip(` 2か所の置き換え、`uppercase_rescue_dict_db` の追加だけ。fixture の名前・scope・戻り値は不変。`_DBUS_CONF_TEMPLATE`・`isolated_env`・`assert_isolation_invariants` に hunk は無い。
- ✅ T001/IF1 — Interface contract（`SEKKA_E2E_REQUIRE_FULLDICT` が `1` のとき fail、未設定・`1` 以外は skip、fixture の名前・scope・戻り値は不変）を、上の conftest の diff が実装している。
- ✅ T001/AC13 — Log「変更前のコードで赤（AC13）」に、`cargo test --offline --lib uppercase_rescue` の 7本中6本失敗（E2・E3・E5・SC1 の失敗の要旨つき、E4 は現行固定なので緑）、`--test uppercase_rescue` の失敗（候補に 幹事 が無い）、E2E の `8 failed, 1 passed`（`KAnji`→'kあんじ' != '漢字' など）が、実行したコマンドとともに記録されている。
- ✅ T001/AC14 — `git diff c6f0b1f b790ee5 -- fcitx5-sekka/src fcitx5-sekka/data libsekka/src/romaji.rs libsekka/src/context.rs libsekka/src/capi.rs` は0行。landing の stat は files の5つと task file だけ。`conversion.rs`・`tests/uppercase_rescue.rs` の追加コメントとテスト名は英語、`e2e/` の追加（テスト名・docstring・fixture のコメント）は日本語。

Warnings (non-blocking):
- AC7 の文言（「現行どおり位置1」）は、base の実挙動（`XnAka`・`K1Anji` は位置2）とも、SYNTHESIS の述語が出す `KSHIneru` の位置2とも食い違う。D1 (a) の決定（救わず送りあり）は満たしている。次に計画を直す機会に、AC7 を「`OkuriMarker` のまま（位置2）」に締めるとよい。
- 既存の e2e 全体の pytest（SC2 の「pytest すべて」）は task Verify の範囲外で、ship の Project verify で1回だけ回る（AGENTS.md・SYNTHESIS「task の Verify の範囲」）。静的には、`e2e/*.py` に `[A-Z]` の後に子音だけが続いてまた大文字になる文字列リテラルを grep し、打鍵入力に当たるものは無かった（`CtrlAlt` は pytest の id）。

Contract violations (blocking):
- none（変更 path は files と task file だけ。task file の差分は `status`・`agent`・`base` と Log の追記だけで、契約本文の `-` 行は無い）

## T002 — 両サブツリーの README（日英）に救済・Ctrl-R・Alt の説明を足し、ビルド手順の cwd と辞書規模の実測値を直す: pass

- ✅ T002/AC1 — `fcitx5-sekka/README.md` の「## 操作」節に `| \`KAnji\` + Ctrl-J | 漢字（Shift を押しすぎたときの救済。\`Kanji\` と同じ） |` の行（既存の行と同じ2列の形）、救済の規則の段落、Ctrl-R の「単語登録」の段落、Alt 素通しの段落がある。`README.en.md` の「## Usage」節に同じ3点が英語である。Ctrl-R の段落の各事実（読みは打ったローマ字をかなにしたもの・入力位置に出る、単語は上の行、内側でまた Ctrl-R、Enter で登録して次の第1候補、取消は直前へ、フォーカス喪失は何も出さない、送りありでは何もしない）は `.planning/PROJECT.md` の Phase 10 の行（D-167〜D-183）と `libsekka/src/context.rs:5535` の D-169（`begin_registration` refuses okuri-ari）、Alt の段落は Phase 11 の行（D-184〜D-188）と食い違わない。recorded Verify（`sed -n '/^## 操作/,/^## 依存/p' … | grep -qF` の各節を含む1行）は exit 0。
- ✅ T002/AC2 — 両 README の「ビルド」／「Building」節で、各ブロックの前に「libsekka のリポジトリ（チェックアウト）の根で」「fcitx5-sekka のリポジトリ（チェックアウト）の根で」／「from the root of the … repository (checkout)」があり、`cd libsekka` の行は削除、`cd build && ctest` は `(cd build && ctest)` になった。書かれた順に打つと cwd は fcitx5-sekka の根のままで、`sudo cmake --install build` が正しい `build` を指す。recorded Verify の `! grep -qx 'cd libsekka'`・`! grep -qx 'cd build && ctest'`・節内の `の根で`／`root of` は exit 0。
- ✅ T002/AC3 — `libsekka/README.md` が「175,789 キー / 約 36.6 MB」、`README.en.md` が「175,789 keys / about 36.6 MB」になり、`21.7 MB` は残っていない。Log に原本のパス、sha256 `c791f578…`、`headwords:            175789`、`dictionary file size: 36597042 bytes`、出力の sha256 `52d2e439…` がある。recorded Verify は `sha256sum -c` の `SKK-JISYO.L: OK` を出し、その場で再生成した `headwords`・バイト数の grep を含めて exit 0。
- ✅ T002/AC4 — `libsekka/README.md` の「ビルド」と「辞書の生成」、`README.en.md` の Building と Generating a dictionary に、libsekka のリポジトリの根から打つ旨の文がある（diff の +2 行・+1 行）。
- ✅ T002/AC5 — diff の hunk は「操作」／「Usage」、「ビルド」／「Building」、「構成」／「Structure」の辞書規模の1行、「辞書の生成」／「Generating a dictionary」の文だけ。バージョン番号・ライセンスの記述に差分は無い。
- ✅ T002/IF1 — Interface contract は `None`（交換する形が無い）。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（変更 path は files の4つと task file だけ。task file の差分は `status`・`agent`・`base` と Log の追記だけ）

## T003 — ルートの CLAUDE.md と PUBLISHING.md を GSD Path の実態に直し、GSD Core・spec-kit の古い成果物を削除する: pass

- ✅ T003/AC1 — recorded Verify（先頭の `! git ls-files … | grep -E …` を含む1行）は exit 0。レビュー HEAD でも `git ls-tree -r --name-only b790ee5 -- .planning/codebase .claude/commands .specify .planning/todos/pending` の出力は `.planning/todos/pending/2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md`・`.planning/todos/pending/2026-09-27-decide-learning-unit-for-retyped-misspelling.md`・`.specify/memory/constitution.md` の3行だけで、SC7 の grep に当たる path は無く、憲章は残っている。削除は landing の stat で 28 件（`.claude/commands/speckit.*` 9、`.planning/codebase/` 7、todo 1、`.specify/scripts/` 5、`.specify/templates/` 6）。削除の手段が `rm` から `git rm` になった経緯（guard が `rm` を拒否 → Log の `Orchestrator answer: guard permits git rm …` → `git rm -r`）は Log に記録されており、SYNTHESIS Settled「削除（SC7）」の「`git rm` する」と一致する。guard を回避した形跡は無い。
- ✅ T003/AC2 — `CLAUDE.md`（a85a0f7）は1行目が `@.specify/memory/constitution.md`、構成表に `libsekka/`・`fcitx5-sekka/`・`e2e/`・`tools/`・`.project/`、コマンドは PLAN.md の Project verify と同じ順（cargo build・cinstall・test・clippy・fmt、cmake configure/build/install、ctest、pytest）、E2E の安全（`dbus-run-session` は使わない、`~/.config/fcitx5` に書かない）、言語の規則がある。`# Add commands for`・`src/`・`tests/` の雛形は無い。`PUBLISHING.md` は理由が `.project/`（GSD Path）を名指しし、「`.project/` は公開ミラーに出ない」と書き、旧文「GSD はコードと `.planning/` を1コミットで進める前提」は削除。表の「公開しない」に `.project/` が入った。recorded Verify の CLAUDE.md・PUBLISHING.md の grep は exit 0。
- ✅ T003/AC3 — `git diff --stat c6f0b1f b790ee5 -- .planning specs .claude` は 17 files・3477 deletions で、中身は `.planning/codebase/` 7、対象 todo 1、`.claude/commands/speckit.*` 9 だけ。`specs/`、ほかの `.planning/`（`config.json`・残りの todo 2件）、`.claude/CLAUDE.md`・`.claude/settings.json` に差分は無い。
- ✅ T003/IF1 — Interface contract は `None`（交換する形が無い）。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none（変更 path は files の7つと task file だけ。task file の差分は `status`・`agent`・`base` と Log の追記だけ）

## Intent coverage

### SC1 — 先頭が大文字で、2つ目の大文字より前の部分（語幹）から完成したかなが1文字もできない入力（子音だけ。単独の `n` も未確定の子音として扱う）は、その2つ目の大文字を小文字にした入力と同じ変換結果になる。隔離 fcitx5 の E2E で、`KAnji`・`SHIneru`・`KYOu`・`NAka` を Ctrl-J で変換したときの第1候補が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を Ctrl-J で変換したときの第1候補と一致する。直すのは条件に当たった最初の1文字だけで、そのあと通常どおり判定し直す（`KAnJi` は `KanJi` と同じ）。: pass
- ✅ T001 の recorded isolated Verify で `test_uppercase_rescue.py .........`（SC1 の5例のパラメータ化を含む9本）が passed、skip・xfail なし。各例は「typed と intended の preedit・CommitString が一致」と「期待の語」の両方を assert し、変更前は `8 failed`（T001 Log）。判定は `conversion.rs` の `find_okuri_start_after_uppercase_head` で、`context.rs:1413` の `build_candidate_list_for` 経由ですべての経路に効く（`context.rs` は無変更）。
- ✅ E2（held-out）: `conversion::tests::uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant ... ok`（recorded output）。E2E の `NAka_Naka_中` も passed。
- ✅ E3（held-out）: `conversion::tests::uppercase_rescue_rechecks_after_lowering_the_first_hit ... ok`（`KAnJi` → `OkuriMarker`・位置3＝`KanJi`）。E2E の `KAnJi_KanJi_感じ` も passed。
- ✅ E4（held-out）: `conversion::tests::uppercase_rescue_leaves_a_lowercase_head_unchanged ... ok`。
- ✅ E5（held-out）: `conversion::tests::uppercase_rescue_reads_all_caps_as_second_letter_lowered ... ok`。
- ✅ E6（held-out）: `rescued_input_shares_learning_with_the_lowered_input ... ok`（`Running tests/uppercase_rescue.rs`、`1 passed`）。PLAN.md `## Held-out checks` の E6 行が指すテストそのもの。
- ✅ E1（criterion SC1）: `uppercase_rescue_keeps_okurigana_once_kana_is_settled ... ok`（`AU`・`OkonaU`・`KaNji`・`KanJi` は送りあり）。
- ✅ N2（judgment）: 観察 — 救済に設定項目・トグル・新しい状態は無い。`ConversionMode` に新しい値は無く、救済後の mode は既存の `KanjiConvert` か `OkuriMarker`。`git diff c6f0b1f b790ee5 -- fcitx5-sekka/src fcitx5-sekka/data` は0行で、`sekka.conf` の定義と `SekkaConfig`（`fcitx5-sekka/src/sekkaconfig.h`）に差分は無い。
- ✅ N1（criterion SC4）は SC4 の下で判定。D1 (a)（素通しの文字も出力に数える）は `uppercase_rescue_counts_passed_through_characters_as_output ... ok` が固定。

### SC2 — 語幹から完成したかなが1文字以上できる入力の送りあり変換は変わらない。E2E で `AU`→合う、`OkonaU`→行う、`KanJi`→感じ（現行と同じ第1候補）が保たれ、既存のテスト（cargo・ctest・pytest）は期待値を変えずにすべて通る。: pass
- ✅ E2E `test_語幹にかながある入力の送りあり変換は変わらない` が `合う`・`行う`・`感じ` を assert して passed。recorded output で cargo `516 passed; 1 ignored`、ctest `0 tests failed out of 85`、`test_uppercase_patterns.py ......`。既存テストの期待値に差分は無い（`conversion.rs` の diff の `-` 行は呼び出しとコメントだけ、既存の e2e ファイル・`mini-dict.skk` に差分なし）。既存 e2e 全体の pytest は、AGENTS.md と SYNTHESIS「task の Verify の範囲」により ship の Project verify で1回だけ回る（T004/AC3・SC10）。静的には既存の e2e の打鍵入力に、変更した述語に当たる形（先頭大文字の後に子音だけが続いて大文字）は無い。
- ✅ N3（judgment）: 観察 — 既存テストの期待値・マーカーを弱める差分は無い。xfail・skip の追加は無い。conftest の変更は `fulldict_db`・`cmake_master_dict` の skip を `SEKKA_E2E_REQUIRE_FULLDICT=1` のとき fail にする、判定を強める方向だけで、変数が無いときの skip は不変（D-81）。

### SC3 — SC1 の救済はリアルタイムガイドと `/` 区切りでも同じに効く。隔離 fcitx5 の E2E で、Ctrl-J から30秒以内に `KAnji` を打つと auxUp に `Kanji` と同じ `[…]`（第1候補）が出て、`Linux/KAnji` を Ctrl-J で変換すると `Linux/Kanji` と同じ確定結果になる。: pass
- ✅ `test_リアルタイムガイドでもKAnjiはKanjiと同じ第1候補を出す`（素通しの Ctrl-J の直後に `KAnji` を打ち、auxUp を `Kanji` の `[漢字]` と比べる）と `test_スラッシュ区切りの後でもKAnjiはKanjiと同じ確定結果になる`（どちらも `Linux漢字`）が、T001 の recorded Verify で passed。変更前はガイド `'[kあんじ]' != '[漢字]'`、`'Linuxkあんじ' != 'Linux漢字'` で赤（T001 Log）。

### SC4 — SC1 の救済は打った文字そのものを書き換えない。隔離 fcitx5 の E2E で、`KAnji` を Ctrl-J のあと選び直しで Ctrl-L（半角英字）にすると `KAnji` が、Ctrl-G でローマ字のまま確定すると `KAnji` が出る。: pass
- ✅ `test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる` が、Ctrl-J → Ctrl-J → Ctrl-L の preedit `KAnji` と確定 `["KAnji"]`、Ctrl-G の確定 `["KAnji"]` を assert して passed（T001 recorded Verify）。実装は `raw_input` を書き換えない（`assert_same_decision` の `got.raw_input == typed`）。N1（criterion SC4）はこの E2E で満たされる。

### SC5 — `fcitx5-sekka/README.md` と `README.en.md` の「操作」節に、`KAnji` + Ctrl-J → 漢字 の行と、Ctrl-R による単語登録・Alt 素通しの説明がある。どちらもその README を開いて読める。: pass
- ✅ T002/AC1 の evidence のとおり。日本語版「## 操作」節と英語版「## Usage」節に、既存と同じ `| 打鍵 | 結果 |` の2列の形の `KAnji` の行、Ctrl-R の単語登録の段落、Alt 素通しの段落がある。表は既存の行の直後に1行足しただけで、Markdown の形は崩れていない。T002 の recorded Verify は exit 0。

### SC6 — 文書の修正（DOCS-AUDIT の fix-doc 裁定）が反映されている: README（日英、両サブツリー該当分）のビルド手順が開始ディレクトリを明示し cwd が一貫している／libsekka README（日英）の辞書規模がこの milestone で再生成して測った値になっている／`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いている／ルートの `CLAUDE.md` が実際の構成・コマンドと憲章の `@` import になっている／憲章（`.specify/memory/constitution.md`）が「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」、`immutable_dict.rs` の mmap を `unsafe` の例外（`// SAFETY:` コメント必須、その箇所に実在）、RSS の上限を隔離 fcitx5 での実測に基づく値（実測が 20MB 以下なら 20MB のまま）として記している。: pass
- ✅ この wave が持つ部分（PLAN.md Intent coverage の SC6 → T002/AC3・T003/AC2）は満たされている。README のビルド手順の開始ディレクトリと cwd（T002/AC2・AC4）、libsekka README の辞書規模の再生成値 175,789 キー・36,597,042 バイト（T002/AC3、Log と recorded Verify）、`PUBLISHING.md` の `.project/`（GSD Path）と非公開の記述、`CLAUDE.md` の実構成・コマンド・`@.specify/memory/constitution.md`（T003/AC2）。憲章の3点（コメント言語・`unsafe` の例外・RSS）は PLAN.md Intent coverage で T005/AC3（wave 2）の受け持ちで、この wave の task は憲章に触れていない（`.specify/memory/constitution.md` は base と同じ）。その部分は wave 2 のレビューと ship の final review で判定する。

### SC7 — 古い成果物が無い。search space はレビュー対象 HEAD の `git ls-files`、check は `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)'`、absent result は出力0行。`.specify/memory/constitution.md` は残っている。: pass
- ✅ T003 の recorded isolated Verify（SC7 の check を `!` で包んだ先頭の節と `test -f .specify/memory/constitution.md`）は exit 0。レビュー HEAD `b790ee5` の tree でも、対象の path の下に残るのは grep に当たらない todo 2件と `.specify/memory/constitution.md` だけ（`git ls-tree -r --name-only b790ee5 -- …`）。search space は INTENT の定義どおり HEAD の追跡ファイルに限って判定した。

## Fixed since last cycle

- 該当なし（cycle 1）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T001/AC7 の文言「現行どおり位置1」は base の実挙動とも SYNTHESIS の述語とも合わない（実装は D1 (a) どおり3例とも救わず `OkuriMarker`・位置2、`KSHIneru` だけが位置1→2）。AC の締め直しを推奨。SC6 の憲章部分は T005（wave 2）、SC2 の e2e 全体の pytest は ship の Project verify で判定される。N11 は SC10（T004、wave 2）の持ち物だが、T001 の E2E は `sekka_session_factory` 経由だけで起動し、conftest の隔離部分に差分は無い（観察のみ）。
