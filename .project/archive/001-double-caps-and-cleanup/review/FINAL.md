# Final Review — fcitx5-sekka M001

Reviewed HEAD: 4e12fe15912c8b351dad00bdd5ef5af971eb82fa
Overall verdict: pass

## Success criteria

### SC1 — 先頭が大文字で、2つ目の大文字より前の部分（語幹）から完成したかなが1文字もできない入力（子音だけ。単独の `n` も未確定の子音として扱う）は、その2つ目の大文字を小文字にした入力と同じ変換結果になる。隔離 fcitx5 の E2E で、`KAnji`・`SHIneru`・`KYOu`・`NAka` を Ctrl-J で変換したときの第1候補が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を Ctrl-J で変換したときの第1候補と一致する。直すのは条件に当たった最初の1文字だけで、そのあと通常どおり判定し直す（`KAnJi` は `KanJi` と同じ）。

- **Verdict**: met
- **Surface**: fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド）
- **Check**: Surface contract の Walkthrough 1〜5 を実施。(1) 記録済み Verify 出力（project Verify の ledger 行 4e12fe1、および T004 の ledger 行 c9cfe7a）で `test_uppercase_rescue.py .........`（9 passed、skip・xfail なし）を確認。(2) sidecar で `e2e/test_uppercase_rescue.py` を読み、SC1 の parametrize（`KAnji`/`SHIneru`/`KYOu`/`NAka`/`KAnJi`）が「意図した入力と同じ preedit」と「期待の語（漢字・死ねる・今日・中・感じ）との CommitString 一致」の両方を assert していることを確認。(5) T001 Log の変更前の赤の記録を確認。held-out E2〜E6 は PLAN.md `## Held-out checks` のテストを ledger 4e12fe1 の stdout で確認。N2 は sidecar で `git diff --stat c6f0b1f HEAD -- fcitx5-sekka/src fcitx5-sekka/data libsekka/src/capi.rs libsekka/src/romaji.rs`（0行）と `ConversionMode` の定義を確認。
- **Observed**: Ctrl-J 後の preedit が `KAnji`→漢字＝`Kanji`→漢字、`SHIneru`→死ねる、`KYOu`→今日、`NAka`→中、`KAnJi`→感じ＝`KanJi` で、続く1キーで同じ語が CommitString として届くことをテストが assert し、project Verify で passed（`test_uppercase_rescue.py` 9件緑、全体 241 passed, 1 xfailed）。変更前のコードでは同じ E2E が 8 failed（`KAnji`→'kあんじ'、`NAka`→'んあか' など、T001 Log）。E2（held-out）: `conversion::tests::uppercase_rescue_treats_a_lone_n_stem_as_a_pending_consonant ... ok`。E3（held-out）: `uppercase_rescue_rechecks_after_lowering_the_first_hit ... ok`（`KAnJi`→OkuriMarker・位置3）。E4（held-out）: `uppercase_rescue_leaves_a_lowercase_head_unchanged ... ok`（`kAnji`→KanjiWithOkuri・位置1、raw_input 不変）。E5（held-out）: `uppercase_rescue_reads_all_caps_as_second_letter_lowered ... ok`（`KANJI`＝`KaNJI`、位置2）。E6（held-out）: `libsekka/tests/uppercase_rescue.rs` の `rescued_input_shares_learning_with_the_lowered_input ... ok`（`KAnji` で 幹事 を選んで確定 → `Kanji` の第1候補が 幹事）。N2（judgment）: Detail「設定項目・トグル・新しい状態が足されていないか、`sekka.conf` の設定定義と `SekkaConfig` に差分が無いか」に照らし、`fcitx5-sekka/src/sekka.conf.in`・`sekkaconfig.h` を含む fcitx5-sekka/src に差分0、`ConversionMode` に新しい値は無く、救済後の mode は既存の `KanjiConvert`／`OkuriMarker` だけ。違反なし。
- **Reference**: e2e/test_uppercase_rescue.py:106-138; libsekka/src/conversion.rs:571-604; libsekka/tests/uppercase_rescue.rs; .project/build/verify-ledger.jsonl（commit 4e12fe15912c8b351dad00bdd5ef5af971eb82fa の stdout: lines "uppercase_rescue_* ... ok"、"rescued_input_shares_learning_with_the_lowered_input ... ok"、"test_uppercase_rescue.py .........", "241 passed, 1 xfailed"）; .project/tasks/T001-uppercase-rescue.md Log（変更前の赤）
- **Finding**: none
- **Fix direction**: none

### SC2 — 語幹から完成したかなが1文字以上できる入力の送りあり変換は変わらない。E2E で `AU`→合う、`OkonaU`→行う、`KanJi`→感じ（現行と同じ第1候補）が保たれ、既存のテスト（cargo・ctest・pytest）は期待値を変えずにすべて通る。

- **Verdict**: met
- **Surface**: fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド）
- **Check**: Walkthrough 1・2 を実施し、`test_語幹にかながある入力の送りあり変換は変わらない` を読み、記録済み project Verify 出力でその passed を確認。N3 は sidecar で `git diff c6f0b1f HEAD -- e2e libsekka fcitx5-sekka | grep -E '^-.*(assert|xfail|skip|mark\.)'` と `grep -E '^\+.*(xfail|pytest\.skip|mark\.skip|#\[ignore\])'`、および `e2e/conftest.py`・`e2e/test_realtime_guide.py` の diff を読んだ。
- **Observed**: E2E が `AU`→("合う","合う")、`OkonaU`→("行う","行う")、`KanJi`→("感じ","感じ") を preedit と CommitString の両方で assert し passed。project Verify（4e12fe1、exit 0）で cargo test 460+21+14+3+18+1 passed・1 ignored（ignored は milestone 前からの1件）、ctest 100% 85/85、pytest 241 passed・1 xfailed（既存の strict xfail `test_脱落_Henkaでは変換が上位5件に含まれる` のみ）、SKIPPED 0。`test_uppercase_patterns.py ......` も緑。N3（judgment）: Detail「既存テストの期待値・マーカーの差分を見て、弱める変更が無いか。SC9 の最大値 assert も同様」に照らし、削除行に assert・xfail・マーカーは無い。削除された `pytest.skip(` 2行は `_skip_or_fail_without_fulldict(` に置き換わっただけで、`SEKKA_E2E_REQUIRE_FULLDICT=1` のとき fail に強め、未設定時は skip のまま（D-81）。追加行に xfail・skip・`#[ignore]` は無い。GUIDE-05 は中央値 assert を残したまま最大値 assert を足した（閾値 100.0 不変）。弱める変更なし。
- **Reference**: e2e/test_uppercase_rescue.py:144-155; e2e/conftest.py（`_skip_or_fail_without_fulldict`）; .project/build/verify-ledger.jsonl（4e12fe1: "100% tests passed, 0 tests failed out of 85", "241 passed, 1 xfailed"）; .project/review/wave-1.cycle1.md, .project/review/wave-2.cycle1.md（N3 観察）
- **Finding**: none
- **Fix direction**: none

### SC3 — SC1 の救済はリアルタイムガイドと `/` 区切りでも同じに効く。隔離 fcitx5 の E2E で、Ctrl-J から30秒以内に `KAnji` を打つと auxUp に `Kanji` と同じ `[…]`（第1候補）が出て、`Linux/KAnji` を Ctrl-J で変換すると `Linux/Kanji` と同じ確定結果になる。

- **Verdict**: met
- **Surface**: fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド）
- **Check**: Walkthrough 1・3 を実施。`test_リアルタイムガイドでもKAnjiはKanjiと同じ第1候補を出す` と `test_スラッシュ区切りの後でもKAnjiはKanjiと同じ確定結果になる` を読み、記録済み project Verify 出力でファイル全体の passed を確認。
- **Observed**: 素通しの Ctrl-J（バッファ空、handled=False）で窓を開けた直後に `KAnji` を打つと auxUp（UpdateClientSideUI body[2]）が `Kanji` を打ったときの値と等しく、その値が `[漢字]` であることを assert。`Linux/KAnji`+Ctrl-J と `Linux/Kanji`+Ctrl-J の確定の連結がどちらも `Linux漢字` であることを assert。両テストとも passed（project Verify 4e12fe1）。変更前は '[kあんじ]' != '[漢字]'、'Linuxkあんじ' != 'Linux漢字' で赤（T001 Log）。
- **Reference**: e2e/test_uppercase_rescue.py:161-221; .project/build/verify-ledger.jsonl（4e12fe1: "test_uppercase_rescue.py ........."）; .project/tasks/T001-uppercase-rescue.md Log
- **Finding**: none
- **Fix direction**: none

### SC4 — SC1 の救済は打った文字そのものを書き換えない。隔離 fcitx5 の E2E で、`KAnji` を Ctrl-J のあと選び直しで Ctrl-L（半角英字）にすると `KAnji` が、Ctrl-G でローマ字のまま確定すると `KAnji` が出る。

- **Verdict**: met
- **Surface**: fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド）
- **Check**: Walkthrough 1・4 を実施。`test_KAnjiの半角英字とローマ字のままの確定は打ったとおりのKAnjiになる` を読み、記録済み project Verify 出力で passed を確認。
- **Observed**: `KAnji` Ctrl-J で preedit 漢字 → Ctrl-J（選び直し）→ Ctrl-L で preedit `KAnji` → Enter → 次の打鍵で CommitString `["KAnji"]`。続いて `KAnji` Ctrl-G で CommitString `["KAnji"]`。いずれも assert され passed（project Verify 4e12fe1）。実装は `raw_input` を書き換えず（E4 テストの `raw_input == "kAnji"` 等）、N1（criterion SC4）とも整合。
- **Reference**: e2e/test_uppercase_rescue.py:227-259; .project/build/verify-ledger.jsonl（4e12fe1）
- **Finding**: none
- **Fix direction**: none

### SC5 — `fcitx5-sekka/README.md` と `README.en.md` の「操作」節に、`KAnji` + Ctrl-J → 漢字 の行と、Ctrl-R による単語登録・Alt 素通しの説明がある。どちらもその README を開いて読める。

- **Verdict**: met
- **Surface**: 利用者向け README（fcitx5-sekka/README.md・README.en.md）
- **Check**: Walkthrough 1〜3 を実施。(1) T002 の記録済み Verify（ledger 行 cf011e8、exit 0、`sed -n '/^## 操作/,/^## 依存/p' … | grep` 群を含む）を確認。(2) sidecar で `sed -n '/^## 操作/,/^## 依存/p' fcitx5-sekka/README.md` と `sed -n '10,84p' fcitx5-sekka/README.en.md` で両節を開いて読んだ。(3) Ctrl-R・Alt の記述を `.planning/PROJECT.md:35,249-250`、`e2e/test_word_registration.py:534-571`、`e2e/test_alt_passthrough.py` のテスト名と突き合わせた。
- **Observed**: 「## 操作」節の表に `| \`KAnji\` + Ctrl-J | 漢字（Shift を押しすぎたときの救済。\`Kanji\` と同じ） |` が既存行と同じ2列の形で並び、表は崩れていない。救済規則の段落（E4・設定項目なし）、Ctrl-R による「単語登録」の段落、Alt を押したままの印字キー（Alt 素通し）の段落がある。英語版「## Usage」節にも `| \`KAnji\` + Ctrl-J | 漢字 (rescues a Shift held too long; same as \`Kanji\`) |`、Ctrl-R の word registration、Alt の段落がある。記述（読みはアプリの入力位置・単語は入力パネルの上の行、段数無制限、登録語が次の第1候補、取消は Ctrl-R 直前へ、フォーカス喪失は何も出さない、送り仮名付きでは Ctrl-R は何もしない、Alt+印字キーは Alt を外して確定し保留中の preedit/候補に連結、文字にならないキーと Ctrl/Super 併用は転送）は PROJECT.md の D-168〜D-188 と e2e テスト（`test_送り仮名つきの入力ではCtrlRは何もしない`、`test_CtrlやSuperが重なったAlt印字キーは確定してから修飾キー付きのまま転送する` ほか）と食い違わない。
- **Reference**: fcitx5-sekka/README.md:10-62; fcitx5-sekka/README.en.md:10-84; .project/build/verify-ledger.jsonl（commit cf011e869b04e34d0be45266d90a9768b0ad2b0a, exit 0）
- **Finding**: none
- **Fix direction**: none

### SC6 — 文書の修正（DOCS-AUDIT の fix-doc 裁定）が反映されている: README（日英、両サブツリー該当分）のビルド手順が開始ディレクトリを明示し cwd が一貫している／libsekka README（日英）の辞書規模がこの milestone で再生成して測った値になっている／`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いている／ルートの `CLAUDE.md` が実際の構成・コマンドと憲章の `@` import になっている／憲章（`.specify/memory/constitution.md`）が「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」、`immutable_dict.rs` の mmap を `unsafe` の例外（`// SAFETY:` コメント必須、その箇所に実在）、RSS の上限を隔離 fcitx5 での実測に基づく値（実測が 20MB 以下なら 20MB のまま）として記している。

- **Verdict**: met
- **Check**: sidecar で `sed -n '/^## ビルド/,/^## マスター辞書/p' fcitx5-sekka/README.md`、`sed -n '/^## Building/,/^## The master dictionary/p' fcitx5-sekka/README.en.md`、`git diff c6f0b1f HEAD -- libsekka/README.md libsekka/README.en.md PUBLISHING.md .specify/memory/constitution.md`、`cat CLAUDE.md`、`grep -n SAFETY libsekka/src/dictionary/immutable_dict.rs` を実行。T002（ledger cf011e8）と T005（ledger 73c8844）の記録済み Verify 出力を確認。
- **Observed**: fcitx5-sekka README（日英）: 各コードブロックの前に「libsekka／fcitx5-sekka のリポジトリ（チェックアウト）の根で」「from the root of the … repository」、ブロックは `cmake -S . -B build` → `cmake --build build` → `(cd build && ctest)` → `sudo cmake --install build` で cwd が一貫し、単独の `cd libsekka`・`cd build && ctest` は無い。libsekka README（日英）: 「ビルド」「辞書の生成」節に根から打つ旨を追加、ブロック内に `cd` 無し。辞書規模は「175,789 キー / 約 36.6 MB」「175,789 keys / about 36.6 MB」で、T002 の Verify が再生成して `headwords: 175789`・`dictionary file size: 36597042 bytes` を grep で固定し exit 0。PUBLISHING.md: 表の「公開しない」行に `.project/`、理由が GSD Path の `.project/` を名指しし「`.project/` は公開ミラーに出ない」と明記、旧文は削除。CLAUDE.md: 行頭 `@.specify/memory/constitution.md`、構成表（libsekka/・fcitx5-sekka/・e2e/・tools/・.project/）、PLAN の Project verify と同順のコマンド、spec-kit 雛形なし。憲章: :38-41 で文書・`e2e/`・コミットメッセージは日本語、公開サブツリー内のコメントは英語（旧文「コード内のコメント、およびコミットメッセージは日本語で」は削除）。:91-94 で `immutable_dict.rs` の `Mmap::map` を唯一の例外とし `// SAFETY:` を条件化、実コードの :49 に `// SAFETY:`、:63 に `unsafe { Mmap::map(&file) }`（immutable_dict.rs は差分なし）。:179-190 で RSS の上限を 45MB とし、指標（Sekka 有り−無しの隔離 fcitx5 の VmRSS 差）・時点（フル辞書の 20語×3周後）・基準・内訳・`e2e/test_rss_budget.py` を併記。実測は T005 ledger 73c8844 の `[RSS] 差 = 61508kB − 21432kB = 40076kB（40.1MB）`、coder 実測 40.5〜40.8MB で、いずれも 20MB 超、5MB 刻みの切り上げで 45MB。
- **Reference**: fcitx5-sekka/README.md:81-97; fcitx5-sekka/README.en.md:95-111; libsekka/README.md; libsekka/README.en.md; PUBLISHING.md:7-19; CLAUDE.md:1-56; .specify/memory/constitution.md:38-41,91-94,179-190; libsekka/src/dictionary/immutable_dict.rs:49,63; .project/build/verify-ledger.jsonl（cf011e8, 73c8844）; .project/tasks/T002-readme-update.md Log; .project/tasks/T005-rss-and-constitution.md Log
- **Finding**: none
- **Fix direction**: none

### SC7 — 古い成果物が無い。search space はレビュー対象 HEAD の `git ls-files`、check は `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)'`、absent result は出力0行。`.specify/memory/constitution.md` は残っている。

- **Verdict**: met
- **Check**: `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)' | wc -l` と `git ls-files .specify/memory/constitution.md`（sidecar、HEAD 4e12fe1）
- **Observed**: 出力 0 行。`git ls-files .specify/memory/constitution.md` は `.specify/memory/constitution.md` を返す（残存）。
- **Reference**: commit a85a0f7（T003、28 件削除）; .project/tasks/T003-dev-docs-cleanup.md
- **Finding**: none
- **Fix direction**: none

### SC8 — B1: 候補が空の防御分岐（`convert_and_stage`、`ac0d4a6`）でも保留中の `/` が確定文字列に入る現行挙動を、crate 内部の単体テストが固定している（その挙動を消すと赤になる）。

- **Verdict**: met
- **Check**: sidecar で `grep -n "fn empty_candidates_branch_keeps_the_held_slash_in_committed_output" -A30 libsekka/src/context.rs` と `grep -n "raw_romaji.insert(0, '/')" libsekka/src/context.rs` を実行し、記録済み project Verify 出力でテスト結果を確認。T004 Log の変異確認を確認。
- **Observed**: `#[cfg(test)]` 内のテスト（context.rs:2272）が `stage_built_candidates(true, …)` を候補空で呼び、`poll_output() == Some("/kanji")`・`last_commit` None・preedit 空・state Input を等値で assert。`/` を戻す行は context.rs:1343。project Verify で `test context::tests::empty_candidates_branch_keeps_the_held_slash_in_committed_output ... ok`。T004 Log: その行を一時的に消すと `left: Some("kanji") right: Some("/kanji")` で FAILED。
- **Reference**: libsekka/src/context.rs:1343,2272-2289; .project/build/verify-ledger.jsonl（4e12fe1 stdout）; .project/tasks/T004-test-hardening.md Log
- **Finding**: none
- **Fix direction**: none

### SC9 — B3: GUIDE-05 の E2E が、中央値に加えて最大値も 100ms 未満（ちょうど 100ms は不合格）であることを assert している。

- **Verdict**: met
- **Check**: sidecar で `git diff c6f0b1f HEAD -- e2e/test_realtime_guide.py` を読み、記録済み project Verify 出力で `test_realtime_guide.py` の結果を確認。
- **Observed**: ガイド無し・有りのループ内で `assert median_ms < LATENCY_BUDGET_MS` を残したまま `assert max_ms < LATENCY_BUDGET_MS` を追加。比較は `<` で、ちょうど 100ms は不合格（E7）。閾値・標本数・マーカーは不変、docstring とコメントは「中央値と最大値の両方」に修正。project Verify（`SEKKA_E2E_REQUIRE_FULLDICT=1`）で `test_realtime_guide.py ................` 全件緑、SKIPPED 0。
- **Reference**: e2e/test_realtime_guide.py:738-815; .project/build/verify-ledger.jsonl（4e12fe1）
- **Finding**: none
- **Fix direction**: none

### SC10 — project Verify（`cargo test`、`cargo clippy --all-targets -- -D warnings`、`cargo fmt --check`、ctest、`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: 記録済み project Verify（.project/review/final-gap-1.md、gap verdict pass、ledger 最終行 commit 4e12fe15912c8b351dad00bdd5ef5af971eb82fa）を読み、stdout を確認（再実行はしていない）。N11 は sidecar で `git grep -n "dbus-run-session\|\.config/fcitx5\|pgrep" HEAD -- e2e/test_rss_budget.py e2e/test_uppercase_rescue.py e2e/conftest.py` と conftest の diff を確認。
- **Observed**: exit 0。cargo test 460+21+14+3+18+1 passed・1 ignored、clippy `-D warnings`・`cargo fmt --check` 通過、ctest 85/85、pytest 241 passed・1 xfailed・SKIPPED 0（`SEKKA_E2E_REQUIRE_FULLDICT=1`）。N11（judgment）: Detail「E2E と RSS 計測が `e2e/conftest.py` の隔離（自前 dbus-daemon、専用 HOME/XDG）を通り、実デスクトップの fcitx5 設定に触れていないか」に照らし、Verify コマンドに `dbus-run-session` は無く、E2E は pytest から conftest の `sekka_session_factory` だけで起動する。conftest の milestone 差分は `_skip_or_fail_without_fulldict` と `uppercase_rescue_dict_db` の追加だけで、dbus 設定・`isolated_env`・`assert_isolation_invariants` に差分なし。新規テストでの `dbus-run-session`・`.config/fcitx5` の出現は、それを禁じる docstring/コメント（conftest.py:101、test_rss_budget.py:27）だけで、`pgrep` は無い。`test_isolation_invariants.py ..........`（10件）が project Verify で緑。違反なし。
- **Reference**: .project/review/final-gap-1.md; .project/build/verify-ledger.jsonl（最終行）; e2e/conftest.py; e2e/test_rss_budget.py:27
- **Finding**: none
- **Fix direction**: none
