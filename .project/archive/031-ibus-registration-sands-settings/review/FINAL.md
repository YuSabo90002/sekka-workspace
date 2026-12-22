# Final Review — sekka-fcitx5 M031 ibus-registration-sands-settings

Reviewed HEAD: 4903a8529e1cc8f5da971c8713ed24174c2e5230
Overall verdict: pass

## Success criteria

### SC1 — 隔離した ibus-daemon の E2E で、fcitx5-sekka の `docs/usage.md` の単語登録（Ctrl-R、送り仮名付き、入れ子、登録中の カーソルと下線、Enter・Esc・Ctrl-G・フォーカスの移動）・SandS・sticky shift の行が、fcitx5 版の E2E と同じ結果になる （確定の文、登録した語が次の変換の第1候補になること、SandS の Space の単打で Space のキーが1回だけアプリへ送り返される こと、Shift の効いた文字）。登録中の表示は、プリエディットが組み立て中の語（今打っている区切りに下線、カーソル付き）、 候補の上の1行（補助の文字）が「読み 登録 」（入れ子では libsekka のプロンプトのとおり）。

- **Verdict**: met
- **Check**: `project Verify の記録（verify-ledger.jsonl の commit 4903a85 の行、exit 0）の e2e-ibus の部分 (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA) の出力から test_word_registration.py・test_sands_sticky.py の PASSED の行を抜き出し、held-out の E1・E2・E3・E4 のテストを PLAN の Held-out checks と突き合わせ、judgment の N1・N2 をソースで確かめた`
- **Observed**: e2e-ibus は `328 passed in 14.71s`（FAILED・ERROR・SKIPPED なし）。登録: `test_石火を登録してアプリへ確定し次の変換で第1候補になる`・`test_登録中の単語は打っている途中と変換中の部分だけに下線が付く`・`test_登録中のBackSpaceは打ちかけを消してから語の末尾を消す`・`test_登録中の候補ウィンドウは同時に出てEscはウィンドウだけを閉じる` が PASSED。E1: `test_M031_E1_SandSのSpaceの単打は押しと離しを1回ずつ送り返し押したままの英字は大文字でSpaceを送らない`・`test_SandSでSpaceを単打すると押しと離しを1回ずつ送り返し離しにTRUEで答える` PASSED（fcitx5 版から写した `test_SC1_…`〜`test_SC5_…`・`test_E1_…`〜`test_E15_…` も全 PASSED）。E2: `test_M031_E2_離しの順が押しの順と違っても英字の押しの時点でSpaceが押されているかで決まる`・`test_E2_押しが重なる打鍵は…` PASSED。E3: `test_M031_E3_送り仮名付きの登録は読みが星印付きで語幹を登録する`・`test_M031_E3_フル辞書の送り仮名付きの変換から入った登録の読みは星印付き[ShiraBeru]/[kanJi]`・`test_M031_E3_再帰登録で石を登録してから石火を登録する`・`test_M031_E3_再帰登録の内側の取消は外側のCtrlRの直前に戻る` PASSED。E4: `test_M031_E4_EscとCtrlGの取消は登録の前の表示に戻り何も確定も登録もしない[Esc]/[Ctrl-G]`・`test_M031_E4_語を組み立てずにEnterしても何も確定も登録もせず登録に留まる`・`test_M031_E4_登録中のフォーカスの移動は何も出さずに終わり登録もしない` PASSED（空の Enter で登録に留まるのは libsekka の判断で fcitx5 版の `test_単語欄が空のEnterは何もしない` と同じ、何も登録しない点で E4 を満たす。wave-2 review で判定済み）。N1: ibus-sekka/src の `eprintln!` を全部読んだ（main.rs:76,104-110,120-124,152-218、engine.rs:114-128,551-602,619,744,764,1018-1021、notify.rs:396,424,466）。出すのは固定の文・辞書のパス・設定の項目名・通知の種類・zbus のエラーの種類だけで、打鍵・プリエディット・登録の読みと語・確定の文は出さない。登録の各 E2E は daemon のログに中身が無いことも確かめる。N2: SandS の送り返しは libsekka の `ctx.take_forward_key()` の要求を写すだけ（engine.rs:511-517、856-857）、登録の表示は `is_registering`・`registration_reading`・`registration_prompt`・`registration_segment_start` を読んで写すだけ（wave-2 review の N2）。ibus-sekka に SandS・sticky・登録の判断は無い
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit 4903a85 の行）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、e2e-ibus/test_word_registration.py:152,205,231,256,315,349,363,405、e2e-ibus/test_sands_sticky.py:135,176,209、ibus-sekka/src/engine.rs:505-520,586-595、.project/review/wave-1.cycle1.md、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC2 — 隔離した ibus-daemon の E2E で、IBus 版の設定ファイルに書いた fcitx5 版と同じ8項目（`DictionaryPath`・ `UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`、名前と 既定値は fcitx5 版・Windows 版と同じ）が効く: 変えた変換キーで変換でき、キーの設定は次にフォーカスしたときから、 辞書の場所2つはエンジンの再起動から効く。設定ファイルが無ければ既定値で動く。

- **Verdict**: met
- **Surface**: IBus 版の設定
- **Check**: Surface contract「IBus 版の設定」の Walkthrough（行 M031-CF-1: 仮想環境の `~/.config/ibus-sekka/config.json` に `{"TriggerKey": ["Control+space"], "SandS": true}` を保存し、ほかの窓へ切り替えて戻ってから `Kanji` + Ctrl+Space で変換、`Kanji` + Ctrl-J では変換しないことを見る → 合否を作者の返答の形で PR のコメントに書く）。検証役は仮想環境に届かないので、INTENT の E11 のとおり作者がこの walkthrough を行った記録（ibus-sekka/docs/manual-check.md の確認の表と「### M031 の記録」、PR #65 のコメント）を `gh pr view 65 --json comments` と手順書で読んで確かめた。8項目の効き目は project Verify の e2e-ibus の test_config.py の結果で確かめた
- **Observed**: 作者の記録（2026-12-22、GNOME Shell 49.4・IBus 1.5.33、確かめたコミット edd085a。`git diff --stat edd085a 4903a85 -- ':!.project'` は ibus-sekka/docs/manual-check.md と tools/tests/test_ibus_manual_check.py だけで product は同じ）: M031-CF-1 合（保存しただけでは効かず、次のフォーカスから Ctrl+Space で変換し Ctrl-J では変換しない、知らせは出ない）。E2E: `test_SC2_TriggerKeyに書いた変換キーで変換し書いていないCtrlJでは変換しない[Control+space]/[2件]/[2件の逆順]`・`test_SC2_SandS…`・`test_SC2_StickyShiftKey…`・`test_SC2_HintKey…`・`test_SC2_SelectionKeys…`・`test_SC2_CandidateLayout…[Horizontal-0]/[Vertical-1]`・`test_SC2_DictionaryPath…`・`test_SC2_UserDictionaryPath…`・`test_設定を書いた後は次のフォーカスから変換キーが変わる` が PASSED（8項目すべて）。E5: `test_M031_E5_設定ファイルが無い空のときは8項目すべて既定値で知らせは出ない[無い]/[0バイト]/[空白だけ]` PASSED。E6: `test_M031_E6_キーの書き方の誤りはTriggerKeyだけ既定値に戻り…`・`…選択キーにできない文字はSelectionKeysだけ…[スペース]/[大文字]/[重なり]`・`…CandidateLayoutの知らない値は縦に戻り…`・`…JSONとして読めない設定は8項目すべて既定値で同じ知らせ[JSONでない]/[UTF-8でない]/[オブジェクトでない]`・`…型の誤りはその項目だけ既定値に戻り知らせる` PASSED。E7: `test_M031_E7_打っている途中に書き換えても次のフォーカスまでその入力の変換キーは変わらない`・`test_M031_E7_DictionaryPathはフォーカスの出入りでは変わらずエンジンの再起動から効く`・`test_M031_E7_UserDictionaryPathは…` PASSED。N3: `config_path`（ibus-sekka/src/config.rs:62-72）は `$XDG_CONFIG_HOME` か `$HOME/.config` の下の `ibus-sekka/config.json` を読むだけで書かない。E2E の設定は隔離した `XDG_CONFIG_HOME` の下だけに書き（`write_config`、test_isolation_invariants.py）、fcitx5 の設定ディレクトリを作らないことを `_assert_no_fcitx5_config` で確かめる（wave-1・wave-2 review の N3）。手確認の設定ファイルは仮想環境の中だけ（`test_m031_config_only_inside_vm` が project Verify の tools/tests `451 passed` に含まれる）
- **Reference**: ibus-sekka/docs/manual-check.md:192,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、e2e-ibus/test_config.py:84,468,515,528,546,561,575,591,624,645、ibus-sekka/src/config.rs:62-72、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC3 — 隔離した ibus-daemon の E2E で、マスター辞書が無い・開けない、ユーザー辞書を開けない、設定に受け付けない値がある とき、打鍵が黙って素通しにならず、`org.freedesktop.Notifications` の通知が1回送られ、最初の打鍵で候補の上の1行に 短い知らせが出る。同じ知らせは状態が変わるまで繰り返さない。

- **Verdict**: met
- **Surface**: デスクトップの通知
- **Check**: Surface contract「デスクトップの通知」の Walkthrough（行 M031-NT-1: 設定ファイルに `"DictionaryPath": "/nonexistent/master-dict.db"` を足して `ibus restart`、テキストエディターで `Kanji` を打ち GNOME の通知と候補の上の1行の知らせを見る、窓を切り替えて戻っても繰り返さないことを見る → 元に戻して `ibus restart` し漢字に戻ることを見る）。INTENT の E11 のとおり、作者がこの walkthrough を行った記録（手順書の確認の表と「### M031 の記録」、PR #65 のコメント）を読んで確かめた。通知・1行・「1回」は project Verify の e2e-ibus の test_dict_error_notification.py と test_config.py の結果で確かめた
- **Observed**: 作者の記録（2026-12-22、確かめたコミット edd085a、product は HEAD と同じ）: M031-NT-1 合（GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回、最初の打鍵で候補の上の1行に同じ知らせ、打鍵は止まらず、繰り返さない、戻した後は日本語に変換）。E2E: `test_マスター辞書が無い壊れているとき通知が1つ届き最初の押しで候補の上の1行に知らせが出る[無い]/[壊れている]` PASSED。E8: `test_M031_E8_辞書の知らせは打鍵確定フォーカスエンジンの作り直しを挟んでも繰り返さない`・`test_M031_E8_設定の誤りは直るまで1回で直した後に再び誤るともう1回知らせる` PASSED。E9: `test_M031_E9_通知のサーバーが応えない無いときも打鍵は待たず候補の上の1行に知らせが出る[黙る]/[持ち主なし]`・`test_通知のサーバーの形によらずSekkaが選ばれ打鍵がすぐ処理される[None]/[reply]/[silent]` PASSED（送りは `Flags::NoReplyExpected` で返事を待たず、セッションバスへの接続は 5 秒の時間切れ付きで spawn、notify.rs:387-450）。E10: `test_M031_E10_ユーザー辞書をほかのプロセスが握っていると知らせてマスター辞書で変換を続ける` PASSED。設定の誤りの知らせは test_config.py の E6 の各テストが通知1つと1行を確かめる。N4: 知らせの文は固定の定数（notify.rs:76-86 の `MASTER_NOT_FOUND`・`MASTER_CANNOT_OPEN`・`USER_CANNOT_OPEN`・`CONFIG_INVALID`）で、本文は失敗の種類と対処に辞書のパス・設定の項目名を足すだけ（notify.rs:140-200）。打鍵・辞書の中身は入らない（単体テスト `notices_and_the_line_hold_no_typed_text`、E2E の `_assert_no_typed_text`）。打鍵のたびには出ず E8 のとおり状態が変わるまで1回
- **Reference**: ibus-sekka/docs/manual-check.md:195,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、e2e-ibus/test_dict_error_notification.py:152,194,245,288、ibus-sekka/src/notify.rs:67-200,387-475、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-1.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC4 — IBus が既定のデスクトップの仮想環境で、作者がテキストエディタで単語登録（Ctrl-R で語を組み立てて Enter、登録中の 下線が見える）と SandS（Space を押しながらの大文字、Space の単打で空白）を確かめ、設定ファイルで変えた変換キーが 効くこと（IBus 版の設定）と、マスター辞書を外したときにデスクトップの通知が出ること（デスクトップの通知）を 確かめる。

- **Verdict**: met
- **Surface**: IBus が既定のデスクトップのテキストエディタ
- **Check**: Surface contract「IBus が既定のデスクトップのテキストエディタ」の Walkthrough（準備から新しいディスクのイメージで仮想環境を起動し入れる前の2項を記録 → 行 M031-RG-1: `Sekka` Ctrl-J、Ctrl-R、`Ishi` Ctrl-J、`Ka` Ctrl-J、Enter、`Sekka` Ctrl-J で登録した語が第1候補 → M031-RG-2: Esc・Ctrl-G でやめる → M031-CF-1 の後 M031-SS-1: Space を押したまま `k`、`anji` Ctrl+Space → M031-SS-2: Space の単打で空白1つ → 記録と外す手順の3項）。INTENT の E11 のとおり、検証役は仮想環境に届かないので、作者がこの walkthrough を行った記録（手順書の確認の表と「### M031 の記録」、PR #65 のコメント）を読んで確かめた
- **Observed**: PR #65 のコメント（issuecomment-7950002093）と手順書の記録欄が一致: M031-RG-1 合、M031-RG-2 合、M031-CF-1 合、M031-SS-1 合、M031-SS-2 合、M031-NT-1 合、日付 2026-12-22、確かめたコミット edd085ad5b0b105d8f0a258f568137ebae4ea602（`git diff --stat b671b4d edd085a -- ':!.project'` は空、edd085a から HEAD までの product 外の差は T009 の手順書と検査だけ）、nixpkgs e80236013dc8、ibus 1.5.33、gnome-shell 49.4、気づいたこと なし。E11: 記録欄の検査 tools/tests/test_ibus_manual_check.py（`test_m031_rows_registration`・`test_m031_rows_sands`・`test_m031_row_config`・`test_m031_row_notification`・`test_m031_record_fields`・`test_m031_table_results_recorded`・`test_m031_record_filled`）が project Verify の tools/tests（`451 passed`、失敗なし）に含まれ、PLAN の Held-out checks の E11 の行（T009）と一致する。N5: 手順書に入れる前の2項（入れる前の入力ソース US、入れる前のフレームワーク ibus-daemon）と外す手順の3項（入力ソースの一覧が元に戻った 合、仮想環境を止めた、ディスクのイメージと out-link を消した）が別々の行で記録され、確かめたのは作者の実デスクトップでなく仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）。手順書は `.config/ibus`・`.config/fcitx5`・dconf を書き換えない（`test_no_host_input_method_settings`、`test_m031_config_only_inside_vm`）。wave-3 review でオーケストレーターが `$HOME/.cache/sekka-ibus-vm` と `/tmp/sekka-ibus-vm` が無いことを確かめた
- **Reference**: ibus-sekka/docs/manual-check.md:190-195,272-290、https://github.com/YuSabo90002/sekka-workspace/pull/65#issuecomment-7950002093、tools/tests/test_ibus_manual_check.py:385-510、.project/review/wave-3.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC5 — ルート CI のジョブ（e2e-ibus を含む）がすべて緑のまま。

- **Verdict**: met
- **Check**: `gh run view 50639361175 --repo YuSabo90002/sekka-workspace --json conclusion,headSha,jobs` と `gh run view 50644445740 …` で全ジョブの結論を読み、product の差を `git diff --stat b671b4d 4903a85 -- ':!.project'` で確かめ、project Verify の記録（ledger の commit 4903a85 の行、exit 0）を読んだ`
- **Observed**: run 50639361175（head 1dc3674、wave 1 の後）success、12 ジョブすべて success。run 50644445740（head b671b4d、wave 2 の後）success、12 ジョブすべて success（libsekka (Rust)・libsekka (Rust, Windows)・master dictionary for Windows・e2e (isolated fcitx5)・e2e-ibus (isolated ibus-daemon)・ibus-sekka (Rust)・fcitx5-sekka (C++)・windows-sekka (Rust, Windows)・windows-sekka TSF test host・nix (flakes and the packaged e2e)・tools tests・Commit Message Lint）。b671b4d から HEAD 4903a85 の product の差は ibus-sekka/docs/manual-check.md と tools/tests/test_ibus_manual_check.py だけ（51 行の追加、18 行の削除）で、その2つを含む tools/tests は HEAD の project Verify で `451 passed`。project Verify（HEAD 4903a85、exit 0）は libsekka・windows-sekka（clippy は Windows の target）・ibus-sekka・fcitx5-sekka・e2e（`436 passed`）・e2e-ibus（`328 passed`）・nix build を通し、`git diff --quiet f495727 -- e2e … windows-sekka` で守る範囲が不変。milestone の PR（`gsd-path/M031` → `master`）の run は ship で PR を作るときに生まれるので、ここでは未確認（PLAN の Dependency notes のとおり最終の証拠はその run）。E12・N6 は dismissed で tag なし
- **Reference**: https://github.com/YuSabo90002/sekka-workspace/actions/runs/50639361175、https://github.com/YuSabo90002/sekka-workspace/actions/runs/50644445740、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none

### SC6 — 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）が書かれ、憲章の版が MINOR で上がる。

- **Verdict**: met
- **Check**: `git diff f495727 4903a85 -- .specify/memory/constitution.md` を読んだ
- **Observed**: 原則 III の IBus（ibus-sekka）の節の保留の箇条「エラーの伝え方（通知の具体の手段）は、M031の改訂で足す」が、知らせる範囲（マスター辞書が無い・開けない、ユーザー辞書を開けない（fcitx5-sekka と同時に動かしたときを含む）、設定ファイルの誤り）、手段（セッションバスの `org.freedesktop.Notifications` の `Notify` を IBus のバスとは別の接続で、返事を待たず打鍵・起動を止めない）、代わり（最初の打鍵で `UpdateAuxiliaryText` の候補の上の1行）、状態が変わるまで1回、文に打鍵・プリエディット・辞書の中身を入れない、の箇条に置き換わった（constitution.md:278-292）。版は `**Version**: 6.5.0 … Last Amended: 2026-12-19` から `**Version**: 6.6.0 | … | **Last Amended**: 2026-12-21`（MINOR、constitution.md:421）。N7: diff の hunk は先頭の同期影響レポートの注釈、III の IBus の節、版の行の3つだけで、fcitx5-sekka・windows-sekka の規定（Windows のエラーの伝え方、constitution.md:259 は不変）とほかの原則・FFI 境界規約・ワークフロー・品質ゲートは変わらない。E13 は dismissed
- **Reference**: .specify/memory/constitution.md:1-25,274-292,421、.project/review/wave-2.cycle1.md
- **Finding**: none
- **Fix direction**: none
