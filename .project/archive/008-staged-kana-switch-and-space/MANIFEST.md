# Archive — 008-staged-kana-switch-and-space

Milestone: staged-kana-switch-and-space
Shipped: 2026-11-28
Final verdict: all criteria met; project verify passed
Waves: 1  Tasks: 2 done / 2 total  Review cycles used: 1
Carried forward: 1 DOCS-AUDIT ruling(s)

## Success criteria at ship

| Criterion | Verdict | Evidence |
|-----------|---------|----------|
| Ctrl-J で第1候補を置いた直後（確定表示、候補ウインドウは閉じている）に、Ctrl-U を押すとその読みのひらがなの候補に、Ctrl-I か Ctrl-K を押すとカタカナの候補に、候補ウインドウを開かずに表示が替わる。何も確定せず、アプリには何も渡らない。表示が替わった後は、今の確定表示と同じく、次のキーで替わった語が確定する（生成したひらがな・カタカナは今と同じく学習しない）。例（フル辞書、学習の無い隔離プロファイル）: `Kanji` Ctrl-J で「漢字」、続けて Ctrl-U で「かんじ」、Ctrl-K で「カンジ」になり、続けてスペースを打つと「カンジ 」が確定する。これらを隔離した fcitx5 の E2E で確かめる。 | met | .project/review/wave-1.cycle1.md — SC1; evidence: T001/AC1 の証拠（受領 `/home/yuta/Documents/sekka-fcitx5/.git/gsd-path/dispatch/gsd-path-M008/T001/manual-2026-11-28T115309+0000/verify.json` の `test_staged_kana_switch.py` 16 passed、`:138`・`:160`・`:182`・`:207`・`:231`・`:251`・`:272`）。E1（`:207`、選び直しのカーソルが「カンジ」）・E2（`:231`、`Kanj`）・E3（`:182`）・E4（`:251`）・N1（`:272`、C-a/C-l/C-e は確定して ForwardKey。既存の `test_key_operations.py` 等の Ctrl+英字の期待値は無変更）を確認。N3（judgment）: `restage_first_of`（`libsekka/src/context.rs:1469-1486`）は何も出力・記録せず、`staged_kana_switch_commits_nothing_and_records_no_learning`（`context.rs` テスト）で切り替え時の `poll_output` が None、カンジの確定後もユーザー辞書の「かんじ」が空、対照の辞書候補は学習される — 選び直しで同じ候補を選んだときと同じ（生成候補は `learn_pair` なし）。N4（judgment）: `extern`/`no_mangle` の変更なし、`fcitx5-sekka/src/sekka.h` 無変更、cbindgen の入力の公開関数も無変更。 |
| 選び直しの間（候補ウインドウが開いている）、スペースと `q` は特別なキーでなくなる。スペースを押すと、選んでいる候補が確定し、その後ろに空白が付いて確定する。`q` を押すと、選んでいる候補が確定し、`q` は次の入力のローマ字になる。例: `Kanji` Ctrl-J Ctrl-J（ウインドウが開き「漢字」を選んでいる）の後にスペースで「漢字 」が確定する。次の候補へは Ctrl-J・Ctrl-N、取り消しは Esc・Ctrl-G で今までどおりできる。これを隔離した fcitx5 の E2E で確かめる。 | met | .project/review/wave-1.cycle1.md — SC2; evidence: T001/AC2 の証拠（E2E `:307` Space → `("漢字 ",)`、`:328` `q` → 選んでいる候補の確定と preedit `q`、`:357` N2、`:407` E5、一致テスト `capi.rs:5829` 通過）。N2: 選び直しの他のキーの分岐は差分で無変更（`capi.rs:153-205`）、既存 E2E は Space・q の param 行の削除だけで他の期待値は無変更、E2E 全体 293 passed。 |
| README 4本（`libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`）のうち、選び直しと確定表示のキーを説明している箇所が、選び直しの間のキーを一覧で書き（Ctrl-J・Ctrl-N 次候補、Ctrl-P 前候補、Enter・Ctrl-M 確定、Esc・Ctrl-G 取消、BackSpace、Ctrl-A・Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E、Ctrl-R）、Ctrl-J の直後の Ctrl-U・Ctrl-I・Ctrl-K を書き、スペースと `q` が選んだ候補を確定してから入ることを書いている。「本家に準拠する」の記述は無い。日本語版と英語版がそろっている。 | met | .project/review/wave-1.cycle1.md — SC3; evidence: T001/AC3 の証拠。N6（judgment）: README の表は `handle_selecting_key`（`capi.rs:133-208`）の分岐と一致（Ctrl-J/N → next、Ctrl-P → prev、Enter/KP_Enter/Ctrl-M → confirm、Esc/Ctrl-G → cancel（`context.rs:1379-1386` で選び直し前の `last.text` に戻る）、BackSpace → D-161、Ctrl-A/U/I/K/L/E → select_*、Ctrl-R → begin_registration）。Space・`q` は表に無く「その他のキー」の経路。確定表示の Ctrl-U/I/K の記述は `dispatch_input`（`capi.rs:340-352`）と一致し、ほかの Ctrl+英字は確定して渡すと書いている。日本語版と英語版は段落・表の行・例（`Kanji` Ctrl-J Ctrl-J Space → 「漢字 」、`Kanji` Ctrl-J Ctrl-K → カンジ）・登録中の一文まで対応。libsekka の2本には選び直し・確定表示のキーの説明が無く（キーに触れるのは登録のカーソルの段落 `libsekka/README.md:45`・`README.en.md:53` だけ）、変更不要。 |
| 版の5か所が 0.7.2 にそろう: `libsekka/Cargo.toml`、`libsekka/Cargo.lock` の sekka の項目、`fcitx5-sekka/CMakeLists.txt` の `project(fcitx5-sekka VERSION 0.7.2 ...)` と `# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.2`、metainfo の `<releases>` の先頭に足した `<release version="0.7.2" date="…"/>`（日付は版を上げるコミットの日付、既存の行は残す）。`pkg_check_modules` の下限は `sekka>=0.7.1` のまま。 | met | .project/review/wave-1.cycle1.md — SC4 |
| project Verify（tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。 | met | .project/review/wave-1.cycle1.md — SC5 |
| 単語登録のポップアップ（隔離した fcitx5 の入力パネル）の中でも、SC1 と同じに動く: いちばん内側の段で Ctrl-J の後に Ctrl-U・Ctrl-I・Ctrl-K を押すと、その段の確定表示がひらがな・カタカナに替わり、候補ウインドウは開かず、単語は変わらない。次のキーで替わった語が単語のカーソルの位置に入る（M007 と同じ経路）。これを隔離した fcitx5 の E2E で、ポップアップの文字列として確かめる。 | met | .project/review/wave-1.cycle1.md — SC6; evidence: T001/AC5 の証拠（E2E `:474`・`:520`・`:561`、単体 `staged_switch_inside_registration_switches_the_innermost_step`（Ctrl-K/U/I の各キーでウインドウ0件・単語不変）・`staged_switch_in_nested_registration_switches_only_the_innermost_step`・`ctrl_u_i_k_inside_registration_with_nothing_staged_do_nothing`）。E9: `:520` で内側だけ「ニホンゴ」、Esc 後の外側は「漢字」・`登録 `。N9: `would_forward_outside_registration` の変更は staged のときの U/I/K の例外だけ（`capi.rs:516-523`）、既存の `test_word_registration.py`・`test_registration_cursor.py` と登録の単体テストの期待値は Esc/q のループの `q` 行（SC2 の変更）以外無変更で通過。 |

## Contents

- build/evidence.json
- build/verify-ledger.jsonl
- intent/INTENT.md
- plan/PLAN.md
- research/DOCS-AUDIT.md
- research/SYNTHESIS.md
- research/evidence-codebase.md
- review/FINAL.md
- review/final-gap-1.md
- review/wave-1.cycle1.md
- tasks/T001-staged-switch-and-space.md
- tasks/T002-version-0-7-2.md

## Notes

- none
