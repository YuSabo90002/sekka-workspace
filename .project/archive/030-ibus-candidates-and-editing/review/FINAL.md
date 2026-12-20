# Final Review — sekka-fcitx5 M030 ibus-candidates-and-editing

Reviewed HEAD: b0060bd4c871b578383a57f13ee06903ced9640f
Overall verdict: pass

## Success criteria

### SC1 — 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の操作表のうち候補・ページ送り・ラベル・選び直し・ 文字種の切り替え・取消・ヒント・Ctrl-X の行が、fcitx5 版と同じ結果になる（候補表の中身・ページ・ラベル、プリエディット、 確定の文字、確認のプロンプトの文）。

- **Verdict**: met
- **Check**: `project Verify の記録（verify-ledger.jsonl の b0060bd の行、exit 0）の e2e-ibus の部分 (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA) の出力を読み、held-out の E1・E2・E3・E4 のテストと judgment の N1・N2 の箇所をソースで確かめた`
- **Observed**: e2e-ibus は `221 passed in 7.24s`（FAILED・ERROR・SKIPPED は0）。操作表の各行のファイル（test_candidate_paging.py・test_reselect_and_cancel.py・test_kana_switch.py・test_hint_narrowing.py・test_hint_after_conversion.py・test_purge_candidate.py）がすべて PASSED。E1: `test_SC3_E1_E3_CtrlJとCtrlNは次のページの先頭でCtrlPは前のページの先頭で端は反対の端`・`test_E1_1ページしかないときの次と前は同じページの先頭` が PASSED（最初のページの前は最後のページ、最後の次は最初、fcitx5 版の e2e/test_candidate_paging.py と同じ期待）。E2: `test_E2_ローマ字の間と第1候補の表示中と確定と取消の後は候補表を出さない`・`test_E2_候補が1つだけの候補表は候補1つとラベルa1つとpage_size7`・`test_E7_E2_ページを移った後のEscとCtrlGは…候補表を隠す[Esc]/[Ctrl-G]` が PASSED。E3: `test_SC3_E1_E3_…`（libsekka の順のまま、前後のページの候補を含まない）が PASSED。E4: `test_E4_送り仮名付きの感じのCtrlXのプロンプトはfcitx5版と1文字も違わない`（期待 `削除 感じ（かん*）を辞書から消す？（Enter: 消す／Esc: やめる）`）が PASSED。N1: ibus-sekka/src の `eprintln!` を全部読んだ（engine.rs:70,73,377,393,402,408,416,432,529,749,752、main.rs:49,67,69,71,91,99,111,133,137,141）。出すのは固定の文・辞書のパス・io のエラーの種類だけで、候補・ガイド・プロンプト・プリエディット・確定の文は出さない。N2: engine.rs:231-247 の `current_page` は libsekka の `page_start`・`page_candidate_count`・`candidates`・`page_label`・`candidate_index` をそのまま `Lookup::from_page` に渡し、並べ替え・絞り込みが無い（engine.rs:14-15 の doc も同じ）。CI の e2e-ibus（run 50617252745・50622897917）も success
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit b0060bd の行）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、e2e-ibus/test_candidate_paging.py:416-530、e2e-ibus/test_purge_candidate.py:18-55、ibus-sekka/src/engine.rs:231-247、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC2 — 隔離した ibus-daemon の E2E で、リアルタイムガイドが打鍵のたびに Ctrl-J で出る第1候補を示し、子音の打ちかけでは前の ガイドを保ち、約 0.4 秒止まると切り替わる。

- **Verdict**: met
- **Check**: `project Verify の記録の e2e-ibus（-rA）の test_realtime_guide.py の結果と [GUIDE-E5] の行を読み、E5・E6 の判定の幅をテストのソースで、N3 をエンジンの時計のソースで確かめた`
- **Observed**: test_realtime_guide.py の全テストが PASSED（`test_CtrlJを押す前からauxに日本語のガイドが出る`・`test_子音を打ちかけている間は直前のガイドを保つ`・`test_子音で止まると打鍵なしでCtrlJの結果が出る`・`test_子音で止まると打鍵なしで英字のままのガイドが消える` など）。E5: `[GUIDE-E5] elapsed=0.401` が2行（2つのテスト）、判定は `E5_MIN = 0.35 ≤ 経過 ≤ E5_MAX = 1.0`（test_realtime_guide.py:51-53、上限は広げていない）。CI の run 50617252745 の e2e-ibus 3回でも 0.401〜0.402 s（STATE の Log・wave-1 の review）。E6: `test_時計が鳴る前の操作の後に古いガイドが届かない[確定（Enter）/取消（Ctrl-G）/取消（Esc）/次の打鍵/reset]`・`test_時計が鳴る前のフォーカスの喪失の後に古いガイドが届かない`・`test_Destroyの後に時計が鳴ってもエンジンは落ちない` が PASSED（操作は 0.3 秒より前、その後 1.2 秒 `[θ]` が届かないことを見る）。N3: 時計（engine.rs の `GuideClock::arm` と `emit_aux`）が送るのは `UpdateAuxiliaryText` だけで、CommitText・プリエディット・キーの処理に触れない
- **Reference**: e2e-ibus/test_realtime_guide.py:1-60,243-290,378-480、ibus-sekka/src/engine.rs:411-470、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-1.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC3 — IBus が既定のデスクトップの候補ウィンドウに、libsekka の今のページの候補がラベル付きで出て、ページ送りで次のページに 変わる。

- **Verdict**: met
- **Surface**: IBus の候補ウィンドウ
- **Check**: Surface contract の Walkthrough（手順書の準備から仮想環境を起動 → 行 M030-CW-1: `Kanji` + Ctrl-J + Ctrl-J で縦の候補ウィンドウにラベル `a. `〜`l. ` → 行 M030-CW-2（E7）: Ctrl-N で次のページ、Ctrl-P で戻る、Esc で消える → 記録と外す手順）。検証役は仮想環境に届かないので、INTENT の E7 のとおり作者がこの walkthrough を行った記録（手順書の確認の表と「### M030 の記録」、PR #63 のコメント）を読んで確かめた
- **Observed**: 作者の記録（2026-12-20、GNOME Shell 49.4・IBus 1.5.33、確かめたコミット 67eadd7、product は 2e5f6c3 と同じ。`git diff --stat 2e5f6c3 67eadd7 -- . ':(exclude).project'` は空、`git diff --stat 2e5f6c3 b0060bd` は ibus-sekka/docs/manual-check.md と tools/tests/test_ibus_manual_check.py だけ）: M030-CW-1 合（今のページの候補が縦にラベル付き、先頭が選ばれ矢印なし）、M030-CW-2 合（E7: Ctrl-N で次のページの候補とラベルに入れ替わり、Ctrl-P で戻り、Esc で消える）。備考「候補の総ページ数が分からない（今のページだけを送る決定どおり）」は SYNTHESIS の決定どおりで不具合ではない。N4: 手順書に「入れる前の設定」（manual-check.md:102-120）と「外す手順」（:165-）があり、記録は入れる前 US、外した後 US だけに戻り、ディスクのイメージと out-link を消した。作者の実デスクトップではなく仮想環境で確かめた。E7 の記録欄の検査は tools/tests/test_ibus_manual_check.py にあり、project Verify の tools/tests（435 passed）に含まれる
- **Reference**: ibus-sekka/docs/manual-check.md:157-158,218-235、https://github.com/YuSabo90002/sekka-workspace/pull/63#issuecomment-7886785440、.project/review/wave-3.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC4 — IBus が既定のデスクトップのテキストエディタで、ラベルのキーで選んだ候補が確定し、リアルタイムガイドと Ctrl-X の確認の プロンプトが見える。

- **Verdict**: met
- **Surface**: IBus が既定のデスクトップのテキストエディタ
- **Check**: Surface contract の Walkthrough（行 M030-ED-1（E8）: ラベル `a` で確定 → M030-ED-2（E8）: ラベル `l` で7番目を確定 → M030-ED-3: `Nihongo` で `[日本語]` のガイド、`h` で止めて約 0.4 秒後に切り替わる → M030-ED-4: Ctrl-X のプロンプト、Esc でやめる → M030-ED-5: Ctrl-R は打たない）。INTENT の E8 のとおり、作者がこの walkthrough を行った記録（手順書の確認の表と PR #63 のコメント）を読んで確かめた
- **Observed**: 作者の記録: M030-ED-1 合（E8: `a` で最初の候補が文書に確定、改行なし）、M030-ED-2 合（E8: `l` で1ページ目の7番目が確定）、M030-ED-3 合（ガイドが候補の上の1行に出て、`h` の後約 0.4 秒で切り替わり、文書にガイドは入らない）、M030-ED-4 合（「削除 その時の第1候補（かんじ）を辞書から消す？…」が出て、Esc で消え文書に何も入らない）、M030-ED-5 合（Ctrl-R は打たずに終えた）。N5: 文書にガイドもプロンプトも入らなかったこと（ED-3・ED-4 の期待）を作者が合とした。コードでも CommitText に送るのは `ctx.take_commits()` の文だけ（engine.rs `emit` と `reset`）、ガイドとプロンプトは `UpdateAuxiliaryText` だけ。E2E でも test_purge_candidate.py:117 が確定にプロンプト・ガイドが入らないことを確かめて PASSED
- **Reference**: ibus-sekka/docs/manual-check.md:159-163,218-235、https://github.com/YuSabo90002/sekka-workspace/pull/63#issuecomment-7886785440、ibus-sekka/src/engine.rs:360-417
- **Finding**: none
- **Fix direction**: none

### SC5 — ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。

- **Verdict**: met
- **Check**: `gh run view 50617252745 / 50622897917 --repo YuSabo90002/sekka-workspace --json conclusion,headSha,jobs`
- **Observed**: run 50617252745（head 984702d、wave 1 の後）: success、12ジョブ（e2e-ibus・e2e・ibus-sekka・libsekka・libsekka Windows・windows-sekka・TSF test host・fcitx5-sekka・nix・master dictionary for Windows・tools tests・Commit Message Lint）すべて success。run 50622897917（head 2e5f6c3、wave 2 の後）: success、同じ12ジョブすべて success。b0060bd と 2e5f6c3 の差は .project/ の外では ibus-sekka/docs/manual-check.md と tools/tests/test_ibus_manual_check.py だけ（文書と tools のテスト）で、そのテストは project Verify の tools/tests（435 passed、exit 0）で通った。PLAN の Dependency notes のとおり、milestone の PR（`gsd-path/M030` → `master`）の run は ship で作る PR で出る最終の証拠で、この review の時点ではまだ無い（ship の integration で確かめる）
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/pull/63、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、.project/plan/PLAN.md の Dependency notes「CI の証拠」
- **Finding**: none
- **Fix direction**: none
