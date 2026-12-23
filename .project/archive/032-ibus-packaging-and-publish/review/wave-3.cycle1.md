# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: verify-only
Tasks reviewed: 1

検査の形: verify-only（オーケストレーターが書いた。reviewer は立てていない）。T008 の `base` は 7be596590835fee68d65968a7621167ec01f8985、land のコミットは 344fe7749d19a362bf212c070dd0dcec23132da4（親が 7be5965 であることを `git show --format=%P` で確かめた）。Verify の証拠は `build_state.py verify-lookup --command <T008 の Verify> --commit 344fe77…` が `hit: true`・`reuse: true` を返した ledger の行（result pass、recorded_at 2026-12-23T15:31:52+00:00、`tools/tests` 565 passed）と、task の Log の orchestrator Verify と regression Verify of T004・T007（どれも exit 0）。差分は land の前に `git diff` で読んだ（変更は task の `files` の5つと T008 の task ファイルだけ）。

## T008 — ibus-sekka の初回公開とリリース v0.1.0 を gh で確かめて PUBLISHING.md に記録し、作者の Ubuntu 26.04 での手確認の記録を手順書の M032 の表と記録欄にそのまま写す: pass

- ✅ T008/AC1 — Verify が公開リポジトリの根の README 日英・`docs/usage.md`・`docs/usage.en.md` をモノレポの同じファイルと `cmp` し、`LICENSE`・`DICTIONARY` があること、`.project`・`tools`・`.cargo`・`nix` が無いこと、親を持たないコミットが1つだけであることを確かめた（ledger の pass）。`PUBLISHING.md` の「初回公開（済み）」に `pub/ibus-sekka`（0fc52ef）と `mirror/ibus-sekka`（08c1da4）がある。
- ✅ T008/AC2 — Verify がリリース `v0.1.0` の添付がちょうど4つであること、取ってきた添付で `sha256sum -c SHA256SUMS` が通ること、`release.yml` のタグ `v0.1.0` の run と、`master` の先頭の `ci.yml`・`nix.yml` の run が success であることを確かめた（ledger の pass）。
- ✅ T008/AC3 — M032 の表の23行の合否（すべて「合」）と備考、`### M032 の記録` の項目を、作者の記録（PR #67 のコメント issuecomment-7997986780）と突き合わせて一致した。コメントで空だった「PR のコメントの URL」だけは、オーケストレーターが渡した URL で埋めた。`test_m032_table_results_recorded`・`test_m032_record_filled` が縛り、`M032-IC-1` の期待は INTENT C3 のとおりアイコンの表示を求めない。`tools/tests` は 565 passed。
- ✅ T008/AC4 — `e2e-ibus/test_word_registration.py`・`e2e-ibus/test_config.py` の差分は docstring だけで、「SIGTERM を捕まえない」の文は無い（Verify の grep と `ast.parse` が pass）。
- ✅ T008/IF1 — 公開リポジトリの `.github` の木がモノレポの `ibus-sekka/.github` と同じ（`git diff pub/ibus-sekka:.github HEAD:ibus-sekka/.github` が空）で、wave 2 で review した `ci.yml`・`release.yml`・`nix.yml` のまま。公開の run がどれも success（T008/AC2）。
- ✅ T008/IF2 — リリース `v0.1.0` の添付がちょうど契約の4つ（T008/AC2）。`release.yml` の run 51097983600 は8つのジョブがすべて success。
- ✅ T008/IF3 — M032 の表の列と23行の id・順は変わらず、合否と備考だけが埋まった（変えた期待は INTENT C3 の `M032-IC-1` だけ）。`test_m032_table` と `test_m032_table_results_recorded` が pass。
- ✅ T008/IF4 — `### M032 の記録` の契約の16項目が1行ずつあり、値が埋まっている（`test_m032_record_filled` と Verify の grep が pass）。
- ✅ T008/IF5 — `#### 作者の返答の形` の fenced code block は空の形のまま残っている（差分に無い）。

Warnings (non-blocking):
- 作者の記録は、仮想環境のイメージを消した後に記憶から書いたもの（記録の「気づいたこと」）。「マスター辞書のパス（/proc の maps）」は「記録したが残っていない」で、`M032-SC4-1` の期待のうちパスの値は記録では確かめられない。合否は作者が「合」とした。入る先のパスは公開 CI の install-check と `M032-PK-2` が別に見ている。
- 「PR のコメントの URL」は PR #67 のもの。ship で作る milestone の PR のコメントにも記録を貼る。
- 公開リポジトリの `docs/manual-check.md` は初回公開の時点のまま（合否が空）。取り込みの後の H5（`tools/mirror.sh ibus-sekka --push`）で追いつく。成功基準には入らない。
- PUBLISHING.md は初回公開を作者の作業として書いているが、H3 の一部は作者の依頼でオーケストレーターが代行した。

Contract violations (blocking):
- none（変更したパスは task の `files` の5つと T008 の task ファイルだけ）

## Intent coverage

### SC1 — 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ 節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の 入れ方）・入力ソースへの足し方・消し方・使い方の文書（`docs/usage.md` と `docs/usage.en.md`）への案内・ライセンス （GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。: pass
- ✅ 公開リポジトリの README 日英と usage 日英が、wave 2 で review したモノレポの同じファイルと1字も違わない（T008/AC1）。
- ✅ N1（judgment）: README と usage の中身は wave 2 の review のとおりで、公開されたものも同じ。

### SC2 — 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・ 45）と `SHA256SUMS` がある。公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで 公開 libsekka のタグへの git 依存だけで、fmt・clippy・build・test とパッケージの作成を通して緑。: pass
- ✅ リリース `v0.1.0` の添付がちょうど4つで `SHA256SUMS` と一致し、公開の CI・Nix・Release の run が success（T008/AC2）。
- ✅ N2（judgment）: 公開リポジトリの根に `LICENSE` と `DICTIONARY` がある（T008/AC1）。deb・rpm が両方を含むことは wave 1・wave 2 の review と Release の install-check が見ている。
- ✅ N3（judgment）: 公開の履歴はコミット1つ（0fc52ef、親なし）で、`git ls-tree` の根は `ibus-sekka/` の中身だけ。

### SC3 — IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka が出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。: pass
- ✅ E6（held-out、作者の手確認）: M032 の全23行が作者の記録で「合」で、日付・版・リリースの URL・`sha256sum -c` の結果・入れる前の設定・外す手順の各項が別の欄にある。`tools/tests/test_ibus_manual_check.py` が縛る。
- ✅ N4（judgment）: 手確認は Ubuntu 26.04 の仮想環境で行い、入れる前の2項と外す手順の4項（戻った・外した・止めた・消した）が記録されている。
- ✅ rpm の分: 公開の Release の run の install-check（Fedora 44・45 のコンテナ）が success（T008/AC2）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 手確認の記録が記憶から書かれていて、マスター辞書のパスの値が残っていないこと。
