# Final Review — sekka-fcitx5 M029 ibus-walking-skeleton

Reviewed HEAD: 8230e7ae055c2702c8b9ee055639bd1b9caebfe6
Overall verdict: pass

## Success criteria

### SC1 — 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、 続けて Enter を打つと 漢字 が確定し、Enter はアプリへ渡る（fcitx5 版と同じく改行が入る）。fcitx5-sekka の `docs/usage.md` の打鍵表の5行（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J）が fcitx5 版と同じ プリエディットになる。

- **Verdict**: met
- **Check**: 8230e7a の project Verify（`.project/plan/PLAN.md` の Project verify、sidecar project-verify で記録済み）の最後の段 `(cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto)` の出力を ledger の最新の行で引いた（再実行していない）。held-out の E2 `e2e-ibus/test_preedit_cursor.py`・E3 `e2e-ibus/test_ctrl_letter_case.py`・E4 `e2e-ibus/test_release_once.py`・E6 `e2e-ibus/test_focus_and_reset.py`（PLAN の Held-out checks の4行）が HEAD にあることを `ls` で確かめた。N2（judgment）は `grep -n -E 'eprintln!|println!|log::|tracing' ibus-sekka/src/*.rs` を sidecar（HEAD 8230e7a）で走らせ、`git diff --stat 6f09876 HEAD -- . ':!.project'` で前回の final review からのプロダクトの差を見た。
- **Observed**: project Verify は exit 0 で、出力に「16 workers [60 items]」「60 passed in 1.59s」がある（前回の 57 件に T007 の `test_preedit_underline.py` の3件が加わった）。打鍵表の5行（`test_conversion_table.py`、kanji→かんじ・Kanji→漢字・kanJi→感じ・OkonaU→行う・KAnji→漢字）と Enter での確定（`("commit","漢字")` が `("reply", False)` より先、E1）がこの 60 件に入る。E2: `kanj` の後のカーソル 4、`Kanji`+Ctrl-J の後 2。E3: `j`+CONTROL・`J`+CONTROL|LOCK・`j`+CONTROL|MOD2 は 漢字、`J`+CONTROL|SHIFT は fcitx5 版の `normalize()` 後と同じ扱い。E4: 離しは `[("reply", False)]` だけで変換は1回。E6: `focus_out` は確定なしで消し、`reset` は 漢字 を確定してから消す。6f09876 からのプロダクトの差は T007 の6ファイル（`ibus_text.rs`・`engine.rs` の `emit` のプリエディットの側・`ibus_helpers.py`・`test_preedit_underline.py`・手順書・tools の検査）だけで、キーの写像・確定・カーソルの処理は変わっていない。N2: エンジンの出力は `eprintln!` の15行（`engine.rs:153,166,193,348,351`、`main.rs:47-127`）だけで、どれも固定の文言・辞書のパス・エラーの種類で、keyval・プリエディット・確定の文字列を渡していない。T007 の `test_preedit_underline.py` も各テストで `daemon_log` に `kanj`・`Kanji`・`漢字` が無いことを確かめる（ibus-daemon がエンジンの標準エラーを捨てるので、この否定の検査は補助で、N2 の判断はコードの読みに拠る）。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（最新の行、commit 8230e7ae055c2702c8b9ee055639bd1b9caebfe6、exit_code 0）、/home/yuta/Documents/sekka-fcitx5/.project/review/final-gap-1.md（pass、waves 1〜3）、.project/review/wave-2.cycle1.md（T006/AC1〜AC6、E2・E3・E4・E6・N2）、e2e-ibus/test_conversion_table.py、ibus-sekka/src/engine.rs、ibus-sekka/src/main.rs
- **Finding**: none
- **Fix direction**: none

### SC2 — IBus の E2E のジョブがルート CI で並列（`pytest-xdist`）に走って緑で、fcitx5 版・Windows 版・libsekka の 既存のジョブも緑のまま。IBus の E2E は各テストが自前の dbus-daemon と ibus-daemon を持ち、テスト同士で何も 共有しない。

- **Verdict**: met
- **Check**: STATE の Log（2026-12-19、T004 AC6/SC2 の CI の証拠）の root CI run 50481253119 の結論を引いた。`git diff --stat 6f09876 HEAD -- . ':!.project'` で、前回の final review（CI の run の後のプロダクトの差が `e2e-ibus/test_*.py` だけだったことを確かめた時点）から HEAD までのプロダクトの差を見た。N1（judgment）は `e2e-ibus/conftest.py` が 6f09876 から変わっていないことをこの diff で確かめ、wave 1 のレビューの起動の環境と引数の引用と合わせた。8230e7a の project Verify の出力を ledger で見た。
- **Observed**: draft PR #61（wip/m029-ci、head eda1acc）の root CI run 50481253119 は success（12 jobs）。`e2e-ibus (isolated ibus-daemon)` は `-n auto` の 4 workers で緑、libsekka・libsekka (Windows)・fcitx5-sekka・e2e・nix・master-dict・windows-sekka・windows-sekka TSF・tools・commitlint も success。その後のプロダクトの差は、e2e-ibus のテストの追加と T007 の6ファイル（エンジンのプリエディットの属性・E2E のヘルパーとテスト・手順書・tools の検査）だけで、CI の定義・`e2e-ibus/conftest.py`・`e2e/`・windows-sekka・libsekka は変わっていない。8230e7a の project Verify で e2e-ibus は `-n auto`（16 workers）で 60 passed、fcitx5 の ctest 138 件・`e2e/`・libsekka・windows-sekka の Linux で回せるゲートも exit 0 の中で通り、`git diff --quiet 01c61ac -- e2e .github/ci/e2e.sh fcitx5-sekka/src/sekka.cpp windows-sekka` も通った。E7: `test_同時に起こした2つの隔離は何も共有せず互いに干渉しない` が root・バス・アドレス・pid が別々であることを確かめる。N1: ハーネスは環境を空から組み（`_ALLOWED_ENV`）、`DISPLAY`・`WAYLAND_DISPLAY`・`IBUS_ADDRESS` を持たず、HOME・XDG は `/tmp/sekka-ibus-*` の下、自前の dbus-daemon は servicedir なし、`dbus-run-session` と `--replace` を使わない（`test_isolation_invariants.py` と `/proc/PID/environ`・`cmdline` の検査が強制する）。milestone の PR の run は ship の後に作られる PR で回る最終の確認で、この判定は draft PR の run と変わらないハーネス・CI の定義に拠る。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:513、.project/review/wave-1.cycle1.md（T004/AC1・AC4、SC2、N1）、e2e-ibus/conftest.py、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl
- **Finding**: none
- **Fix direction**: none

### SC3 — 憲章に ibus-sekka が加わり（構成・責務分離・原則 I〜III・品質ゲートの表）、`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` がある。

- **Verdict**: met
- **Check**: `grep -c ibus-sekka .specify/memory/constitution.md CLAUDE.md` と `grep -n '^\*\*Version' .specify/memory/constitution.md` を sidecar（HEAD 8230e7a）で走らせ、6f09876 からの差に両ファイルが無いことを `git diff --stat 6f09876 HEAD -- . ':!.project'` で確かめた。
- **Observed**: 憲章は Version 6.5.0（Last Amended 2026-12-19、:415）で ibus-sekka が29か所、`CLAUDE.md` は8か所。前回の final review で確かめた中身（基本方針の4つめのサブディレクトリ、構成の木、責務分離の表の IBus の4行、原則 I の ibus-sekka の `unsafe` の範囲・パニックの捕捉・ログの方針、原則 II の単体テストと `e2e-ibus/` の隔離ハーネス、原則 III の IBus での表示、品質ゲートの表の ibus-sekka の列、`CLAUDE.md` の構成表・コマンド・E2E の安全の IBus の項）から変わっていない。
- **Reference**: .specify/memory/constitution.md:415、CLAUDE.md、.project/review/wave-1.cycle1.md（T001/AC1〜AC3）
- **Finding**: none
- **Fix direction**: none

### SC4 — IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。

- **Verdict**: met
- **Surface**: IBus の入力ソースの一覧
- **Check**: 作者が PLAN の Surface contract の Walkthrough（手順書 `ibus-sekka/docs/manual-check.md` の準備と「入れる前の設定」、確認の表の E9-1・SC4-1・SC4-2・SC4-3、外す手順）を、2026-12-20 にパッチ後のエンジン（8230e7a）で、新しいディスクのイメージの NixOS の仮想環境（GNOME、IBus 1.5.33）で行った。検証役は仮想環境に届かないので（E9、C1 の3）、作者の記録（STATE の Log の 2026-12-20 の項、2026-12-19 の項）と、HEAD の手順書の記録欄（2026-12-19 の行）を証拠に引く。E9 の held-out の検査 `tools/tests/test_ibus_manual_check.py` は 8230e7a の project Verify の `python3 -m pytest -p no:cacheprovider tools/tests` の段の出力を ledger で見た。下線の実装は `ibus-sekka/src/ibus_text.rs`（`preedit_ibus_text`・`underline_attribute`）と `e2e-ibus/test_preedit_underline.py` を sidecar で読んだ。
- **Observed**: 作者の 2026-12-20 の記録（原文）:「入れる前の入力ソース「US」、入れる前のフレームワーク「pgrep -a ibus-daemon → /nix/store/83xqwqrhkb2vbnlq2hm5mqz15d08aznp-ibus-with-plugins-1.5.33/bin/ibus-daemon --cache=refresh --panel disable、pgrep -a fcitx・fcitx5 → なし」、E9-1 OK、SC4-1 OK、SC4-2（下線）OK、SC4-3 OK、SC5-1〜3 OK、外す手順「一覧が元に戻った。VMを止めた」」。空: 入れる前の入力ソースは US だけ（Surface contract の「空」の状態どおり）。成功: 新しいイメージの最初の起動で「日本語」の下に Sekka が出て（E9-1）、Super+Space で切り替えられ（SC4-1）、テキストエディターで `Kanji` + Ctrl-J のプリエディットに下線付きで 漢字 が出て（SC4-2）、Enter で 漢字 が確定してから改行が1つ入った（SC4-3）。前回の final review の not-met（SC4-2 の下線なし）は、T007 がプリエディットの IBusText に `("IBusAttribute", {}, 1, 1, 0, 文字数)` を1つ付けたこと（確定と空のプリエディットは属性なし、SYNTHESIS の R2 で決定を改めた）で直り、実機の打ち直しで確かめられた。E2E でも `kanj` で `[(1, 1, 0, 4)]`、漢字 で `[(1, 1, 0, 2)]`、確定の後で `[]`（8230e7a の e2e-ibus 60 passed に入る）。2026-12-19 の記録（パッチの前、IBus 1.5.33、GNOME Shell 49.4、nixpkgs e80236013dc8b77aa49ca90e7a12d86f5d8d64c9、マスター辞書は /proc の maps で `/nix/store/gsbx694t7aydnzibbwv75z5bg1fzbvxd-ibus-sekka-dev-0.1.0/share/ibus-sekka/master-dict.db`）は HEAD の手順書の確認の表と「M029 の記録」に写されている。E9（held-out）: PLAN の Held-out checks の `tools/tests/test_ibus_manual_check.py`（手順書の構造・準備5の /proc の maps・確認の表の合否の値・記録欄の有無の検査）は 8230e7a の project Verify の `tools/tests` の段で「426 passed」。E9 の裁定は「作者が手確認の手順書の記録欄に書いた結果を証拠にする」で、パッチの後の打ち直しの結果は HEAD の手順書の欄（「パッチの後の SC4-2 の打ち直し」「入れる前の設定」「外す手順を行った結果」）にはまだ無く、STATE の Log にある。これで E9 を満たすと判断した理由: (1) 承認された計画（T007 AC4・PLAN の Wave 3 の注）が、これらの欄を land の後に作者が書く空の欄として残すことを決めており、ship はプロダクトのコミットを許さないので HEAD に入る道が計画に無い。(2) 手順書の 2026-12-19 の行も STATE の Log の作者の記録から写したもので、手順書の欄に写しても証拠の出どころ（作者の手確認）は同じで、重みは変わらない。(3) E9 の中身（入れた直後の最初の起動で一覧に Sekka が出て `Kanji` + Ctrl-J → 漢字、Enter で確定）は、新しいディスクのイメージで行った 2026-12-20 の記録の E9-1・SC4-1〜3 がそのまま述べている。手順書の欄への写しと PR のコメントは ship の後に作者が行う（PR は ship のコミットの後に作られる）。N4（judgment）: 手順書は「入れる前の設定」（入力ソースの一覧と `pgrep -a ibus-daemon`・`pgrep -a fcitx5`）と「外す手順」（入力ソースから外す、VM を止める、イメージと out-link を消す）を持ち、「作者の実デスクトップの入力メソッドの設定には、作る・起動する・消すのどの手順も何も書かない」（:158-160）。作者は入れる前の設定（US、ibus-daemon だけで fcitx・fcitx5 なし）を記録し、外す手順を行って一覧が元に戻ったことと VM を止めたことを記録した。変更はすべて VM のディスクのイメージの中で、ホストの入力メソッドの設定は書き換えられていないので、戻せなくなることは起きていない（イメージと out-link を消したかは記録に無いが、ホストの入力メソッドの設定には関わらない）。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:521（2026-12-20 の作者の打ち直しの記録）、/home/yuta/Documents/sekka-fcitx5/.project/STATE.md:515（2026-12-19 の記録と下線の裁定）、ibus-sekka/docs/manual-check.md:82-97,99-115,132-140,142-161,165-193、ibus-sekka/src/ibus_text.rs（`underline_attribute`・`preedit_ibus_text`）、e2e-ibus/test_preedit_underline.py、tools/tests/test_ibus_manual_check.py、.project/research/SYNTHESIS.md:60,139（R2）、.project/review/wave-3.cycle1.md（T007/AC1〜AC5、SC4・E9・N4）、.project/review/PATCH-FINDINGS.md（P001）、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl（8230e7a、tools/tests 426 passed、e2e-ibus 60 passed）
- **Finding**: none
- **Fix direction**: none

### SC5 — 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの Enter・BackSpace は、Sekka が何もせずアプリへ渡る。

- **Verdict**: met
- **Surface**: IBus が既定のデスクトップのテキストエディタ
- **Check**: 作者が PLAN の Surface contract の Walkthrough（手順書の確認の表の SC5-1・SC5-2・SC5-3）を、2026-12-20 にパッチ後のエンジン（8230e7a）の新しいイメージの仮想環境の GNOME の「テキストエディター」で、SC4-3 の後（プリエディットなし）に行った（2026-12-19 にパッチの前のエンジンでも行った）。あわせて、隔離した ibus-daemon の E2E `e2e-ibus/test_passthrough.py`（T006/AC7）が 8230e7a の project Verify の e2e-ibus の段に入っていることを ledger で見た。
- **Observed**: 作者の記録で 2026-12-20 に「SC5-1〜3 OK」、2026-12-19 にも SC5-1 OK（何も打たずに Enter で改行がもう1つ）・SC5-2 OK（BackSpace で直前の改行が消える）・SC5-3 OK（Ctrl-A で文書の全体が選ばれる）で、どれも Sekka を使わないときと同じ（HEAD の手順書の確認の表 :138-140 も合）。T007 の変更はプリエディットの属性だけで、素通しの経路（`ProcessKeyEvent` の返り値）は変わっていない。E2E では、何も打っていないときの Ctrl-A・Enter・BackSpace・Ctrl-J の押しと離しが `(False, False)` で、確定も表示のあるプリエディットも無い（E5・N5、criterion SC5）。8230e7a の project Verify で e2e-ibus は 60 passed、exit 0。
- **Reference**: /home/yuta/Documents/sekka-fcitx5/.project/STATE.md:521,515（作者の手確認の記録）、ibus-sekka/docs/manual-check.md:138-140、e2e-ibus/test_passthrough.py、.project/review/wave-2.cycle1.md（T006/AC7、SC5）、/home/yuta/Documents/sekka-fcitx5/.project/build/verify-ledger.jsonl
- **Finding**: none
- **Fix direction**: none
