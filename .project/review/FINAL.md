# Final Review — sekka-fcitx5 M029 ibus-walking-skeleton

Reviewed HEAD: 6f098762ec94fba9fb7da07178ec6dc09ec71934
Overall verdict: blocked

## Success criteria

### SC1 — 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、 続けて Enter を打つと 漢字 が確定し、Enter はアプリへ渡る（fcitx5 版と同じく改行が入る）。fcitx5-sekka の `docs/usage.md` の打鍵表の5行（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J）が fcitx5 版と同じ プリエディットになる。

- **Verdict**: met
- **Check**: project Verify（`.project/plan/PLAN.md` の Project verify、記録済みの sidecar 実行）の最後の段 `(cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto)` と、T006 の isolated Verify（verify.json の stdout）を引いた。held-out の E2 `e2e-ibus/test_preedit_cursor.py`・E3 `e2e-ibus/test_ctrl_letter_case.py`・E4 `e2e-ibus/test_release_once.py`・E6 `e2e-ibus/test_focus_and_reset.py`（PLAN の Held-out checks の4行）はこの両方に入っている。N2（judgment）は `grep -n -A2 -E 'eprintln!|println!|log::|tracing' ibus-sekka/src/*.rs` を sidecar で走らせて見た。
- **Observed**: 6f09876 の project Verify は exit 0 で、出力に「16 workers [57 items]」「57 passed in 1.68s」がある（ledger の最新の行）。T006 の isolated Verify は 6ファイル指定で 20 passed、全体で 57 passed。打鍵表の5行（`test_conversion_table.py:14-20`、kanji→かんじ・Kanji→漢字・kanJi→感じ・OkonaU→行う・KAnji→漢字）と Enter での確定（`("commit","漢字")` が `("reply", False)` より先、E1）が緑。E2: `kanj` の後のカーソル 4、`Kanji`+Ctrl-J の後 2。E3: `j`+CONTROL・`J`+CONTROL|LOCK・`j`+CONTROL|MOD2 は 漢字、`J`+CONTROL|SHIFT は fcitx5 版の `normalize()` 後と同じく `Kanji` を確定して素通し。E4: 離しは `[("reply", False)]` だけで変換は1回。E6: `focus_out` は確定なしで消し、`reset` は 漢字 を確定してから消す。N2: エンジンの出力は `eprintln!` の13か所だけで、どれも固定の文言・辞書のパス・エラーの種類で、keyval・プリエディット・確定の文字列は渡していない（`engine.rs:153,166,193,348,351`、`main.rs:47-127`）。E2E の `_assert_log_has_no_content` も中身が無いことを確かめる（ただし作者の手確認の備考のとおり ibus-daemon がエンジンの標準エラーを捨てるなら、この E2E の検査は空でも通る否定の形で、N2 の判断はコードの読みに拠る）。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（commit 6f098762ec94fba9fb7da07178ec6dc09ec71934、result pass）、.project/review/wave-2.cycle1.md（T006/AC1〜AC6、E2・E3・E4・E6・N2）、e2e-ibus/test_conversion_table.py、ibus-sekka/src/engine.rs、ibus-sekka/src/main.rs
- **Finding**: none
- **Fix direction**: none

### SC2 — IBus の E2E のジョブがルート CI で並列（`pytest-xdist`）に走って緑で、fcitx5 版・Windows 版・libsekka の 既存のジョブも緑のまま。IBus の E2E は各テストが自前の dbus-daemon と ibus-daemon を持ち、テスト同士で何も 共有しない。

- **Verdict**: met
- **Check**: STATE の Log（2026-12-19、T004 AC6/SC2 の CI の証拠）にある root CI run 50481253119 の結論を見た。`git diff --stat eda1acc HEAD -- . ':!.project'` で、CI を回した後のプロダクトの変更を確かめた。N1（judgment）は `e2e-ibus/conftest.py` の起動の環境と引数を wave 1 のレビューの引用と合わせて見た。
- **Observed**: draft PR #61（wip/m029-ci、head eda1acc）の root CI run 50481253119 は success（12 jobs）。`e2e-ibus (isolated ibus-daemon)` は Arch の ibus 1.5.35 で `-n auto` の 4 workers、37 passed。libsekka・libsekka (Windows)・fcitx5-sekka・e2e・nix・master-dict・windows-sekka・windows-sekka TSF・tools・commitlint も success。eda1acc から HEAD までのプロダクトの差は `e2e-ibus/test_*.py` の6ファイル（310行の追加）だけで、CI のジョブ・ハーネス・エンジンは変わっていない。HEAD の57件は project Verify で `-n auto`（16 workers）で 57 passed。E7: `test_同時に起こした2つの隔離は何も共有せず互いに干渉しない` が root・バス・アドレス・pid が別々で混ざらないことを確かめる。N1: ハーネスは環境を空から組み（`_ALLOWED_ENV`）、`DISPLAY`・`WAYLAND_DISPLAY`・`IBUS_ADDRESS` を持たず、HOME・XDG は `/tmp/sekka-ibus-*` の下、自前の dbus-daemon は servicedir なし、`dbus-run-session` と `--replace` を使わない。`test_isolation_invariants.py` と `/proc/PID/environ`・`cmdline` の検査がこれを強制する。project Verify の `git diff --quiet 01c61ac -- e2e .github/ci/e2e.sh fcitx5-sekka/src/sekka.cpp windows-sekka` も通っている。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:513、.project/review/wave-1.cycle1.md（T004/AC1・AC4、SC2、N1）、e2e-ibus/conftest.py、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl
- **Finding**: none
- **Fix direction**: none

### SC3 — 憲章に ibus-sekka が加わり（構成・責務分離・原則 I〜III・品質ゲートの表）、`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` がある。

- **Verdict**: met
- **Check**: `grep -n -c ibus-sekka .specify/memory/constitution.md CLAUDE.md` と `grep -n Version .specify/memory/constitution.md` を sidecar で走らせ、両ファイルを読んだ。
- **Observed**: 憲章は Version 6.5.0（Last Amended 2026-12-19）で、ibus-sekka が29か所。基本方針の4つめのサブディレクトリ、構成の木、責務分離の表（IBus のエンジン・キーの値を集めること・カーソルの換算・辞書のパスの解決）、原則 I（ibus-sekka の `unsafe` の範囲・パニックの捕捉・ログの方針）、原則 II（単体テストと `e2e-ibus/` の隔離ハーネス）、原則 III（IBus での表示）、品質ゲートの表の ibus-sekka の列がある。`CLAUDE.md` は8か所で、構成表の `ibus-sekka/`・`e2e-ibus/` の行、コマンドの「# ibus-sekka（Rust）」と「# IBus の E2E」の節、E2E の安全の IBus の2項がある。
- **Reference**: .specify/memory/constitution.md:415、CLAUDE.md、.project/review/wave-1.cycle1.md（T001/AC1〜AC3）
- **Finding**: none
- **Fix direction**: none

### SC4 — IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。

- **Verdict**: not-met
- **Surface**: IBus の入力ソースの一覧
- **Check**: 作者が PLAN の Surface contract の Walkthrough（手順書 `ibus-sekka/docs/manual-check.md` の準備1〜5と確認の表の E9-1・SC4-1・SC4-2・SC4-3）を、2026-12-19 に NixOS の仮想環境（IBus 1.5.33、GNOME Shell 49.4、nixpkgs e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、VM 内に fcitx5 のプロセスなし）で行った。検証役は仮想環境に届かないので（E9、C1）、作者の記録を証拠に引く。
- **Observed**: E9-1 OK（入れた直後の最初の起動で「日本語」の下に Sekka が出る）。SC4-1 OK（追加して Super+Space で Sekka に切り替えられる）。SC4-2 は「変換は出るが下線なし」で、手順書の期待「プリエディット（下線付きの未確定の文字）に その時の第1候補 が出る」を満たさない。原因はエンジンが `IBusAttrList` を空で送ること（`ibus-sekka/src/ibus_text.rs:11-12` の「M029 sends no attributes (no underline), so the list is always empty」、`empty_attr_list()`）。SC4-3 OK（漢字 が確定してから改行が1つ）。マスター辞書は `/proc` の maps で `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`（`IBUS_SEKKA_DATADIR` の側）。準備5の `journalctl` では `ibus-engine-sekka:` の行が出ない（ibus-daemon がエンジンの標準エラーを捨てるとみられ、手順書の誤り）。E9（held-out、`tools/tests/test_ibus_manual_check.py`）: 手順書の構造の検査は project Verify の `tools/tests` の 436 passed に入っているが、手順書の記録欄（確認の表の合否・備考の欄と「M029 の記録」）は HEAD でまだ空で、作者の記録は STATE の Log にしか無い。PR のコメントの写しも無い（PR は ship の後に作る）。N4（judgment）: 手順書に「入れる前の設定」（入力ソースの一覧と `pgrep -a ibus-daemon`・`pgrep -a fcitx5`）と「外す手順」（入力ソースから外す、VM を止める、イメージと out-link を消す、ホストに書かない）があり、手順はホストの入力メソッドの設定を書き換えない。ただし「入れる前の設定」の記録の2項は空で、作者の記録にも入れる前の設定と外した結果は書かれていない。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:515（作者の手確認の記録と、下線についての利用者の裁定「M029 で直す (Recommended) — 未確定と確定の見分けがつかず、fcitx5 版とも揃わない。直すのはプリエディット全体に下線の属性を1つ付けるだけで小さい。E2E で属性を確かめる。SYNTHESIS の決定を改め、パッチの task で入れてから、VM で SC4-2 を打ち直す」）、ibus-sekka/docs/manual-check.md:82-96,99-115,135,162-176、ibus-sekka/src/ibus_text.rs:11-42、.project/research/SYNTHESIS.md:60（「プリエディットの IBusText は属性なし（空の IBusAttrList）で足り、下線などの属性は要るときに足す」）、.project/plan/PLAN.md の Surface contract「IBus の入力ソースの一覧 — T005」
- **Finding**: surface の Walkthrough の行 SC4-2 が手順書に書いた期待を満たさない: プリエディットに下線が無く、未確定の文字と確定した文字の見分けがつかない（エンジンが `UpdatePreeditText` の IBusText に空の IBusAttrList を送る）。あわせて、E9 の証拠の置き場所である手順書の記録欄が空で、N4 の「入れる前の設定」の記録も空。準備5のマスター辞書の確かめ方（journalctl）は実機で使えない。
- **Fix direction**: パッチの task を1つ立てる。(1) SYNTHESIS.md:60 の決定を利用者の裁定どおりに改め、`ibus-sekka/src/ibus_text.rs` でプリエディットの IBusText に下線の IBusAttribute を1つ付ける（`("IBusAttribute", {}, type=1 underline, value=1 single, start_index=0, end_index=プリエディットの文字（コードポイント）の数)`、シグネチャ `(sa{sv}uuuu)`。確定の `CommitText` は属性なしのまま、空のプリエディットは属性なし）。(2) ibus-sekka の単体テストで属性の型・値・範囲（`漢字` で end 2、`kanj` で end 4）を縛り、`e2e-ibus/` に `UpdatePreeditText` の属性を読んで下線1つ・0〜文字数を確かめるテストを足す（N2 の否定の検査はそのまま）。(3) `ibus-sekka/docs/manual-check.md` の準備5を直す: ibus-daemon はエンジンの標準エラーを捨てるので、`pgrep -f ibus-engine-sekka` の pid の `/proc/<pid>/maps` で `master-dict.db` のパスを見る形にし、`tools/tests/test_ibus_manual_check.py` も合わせる。(4) 作者の記録（E9-1・SC4-1〜3・SC5-1〜3 の合否、日付・コミット・nixpkgs の rev・ibus と GNOME の版・マスター辞書のパス・気づいたこと）と、N4 の「入れる前の設定」の2項を記録欄に書き、外す手順を行った結果も残す。(5) パッチの land の後、作者が VM で SC4-2 を打ち直して下線付きのプリエディットを確かめ、記録欄と milestone の PR のコメントの両方に載せる。

### SC5 — 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの Enter・BackSpace は、Sekka が何もせずアプリへ渡る。

- **Verdict**: met
- **Surface**: IBus が既定のデスクトップのテキストエディタ
- **Check**: 作者が PLAN の Surface contract の Walkthrough（手順書の確認の表の SC5-1・SC5-2・SC5-3）を、2026-12-19 に同じ NixOS の仮想環境の GNOME の「テキストエディター」で、SC4-3 の後（プリエディットなし）に行った。あわせて、隔離した ibus-daemon の E2E `e2e-ibus/test_passthrough.py`（T006/AC7）が project Verify の e2e-ibus の段に入っていることを ledger で見た。
- **Observed**: 作者の記録で SC5-1 OK（何も打たずに Enter で改行がもう1つ）、SC5-2 OK（BackSpace で直前の改行が消える）、SC5-3 OK（Ctrl-A で文書の全体が選ばれる）。どれも Sekka を使わないときと同じ。E2E では、何も打っていないときの Ctrl-A・Enter・BackSpace・Ctrl-J の押しと離しが `(False, False)` で、確定も表示のあるプリエディットも無い（E5・N5、criterion SC5）。その後の `Kanji`+Ctrl-J は `("漢字", 2, True)` で状態も壊れない。6f09876 の project Verify で e2e-ibus は 57 passed、exit 0。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:515（作者の手確認の記録）、ibus-sekka/docs/manual-check.md:137-139、e2e-ibus/test_passthrough.py、.project/review/wave-2.cycle1.md（T006/AC7、SC5）、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl
- **Finding**: none
- **Fix direction**: none
