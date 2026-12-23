# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 3

Inspection mode: immutable patch。checkout は b82ae94087efa4b3f0f029e7b6175f5397c70dbe。INTENT C3 の後の build recovery の再 review で、保存された前の review は証拠に使っていない。

identity: T006（81eb439）と T007（b1d15a7）は landing commit の親が task の `base` と同じ。T005（6357386）の親は 0ed6b9f で `base` faac103 と違うが、faac103 から 0ed6b9f までの差に T005 の `files` は1つも無い（T006 の land と ledger だけ）ので、宣言したファイルの blob は base に patch を当てたものと同じ。3つの task の `files` は landing commit から HEAD まで差が無い。どの commit の変更も `files` と自分の task ファイル（orchestrator の欄と Log）だけ。

## T005 — 公開 ibus-sekka の ci・release・nix の workflow と release-notes を書き、版の照合・パッケージ・新しいコンテナでの入れた確かめ・SHA256SUMS・Cachix の形を検査で縛る: pass

- ✅ T005/AC1 — `test_e3_check_version_gates_every_build` が check-version に `needs` が無く後のジョブがすべてそれに依ることを、`test_e3_concrete_example` と `test_e3_check_version_fails_component_mismatch` が workflow の run を一時の木で実際に走らせて v0.1.0 は 0、v0.1.1 と component の版違いは 0 以外になることを確かめる（tools/tests/test_ibus_public_workflows.py:242-324）。Log の isolated Verify は 522 passed。
- ✅ T005/AC2 — ibus-sekka/.github/workflows/release.yml の release ジョブに `softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・`group: release-${{ github.ref }}`・`cancel-in-progress: false` がある。`test_e4_rerun_updates_the_same_release`（同 389-408）が縛り、isolated Verify で緑。
- ✅ T005/AC3 — ci.yml:29-48 は `cargo update --workspace` の後の metadata・clippy・build・test がすべて `--locked`。packaging/build-packages.sh も `cargo update --workspace` の後に `cargo build --release --locked`。`test_e5_*`（同 168-211）が順と、`.cargo/config.toml`・`[patch]` を参照しないことを縛る。
- ✅ T005/AC4 — トリガー・3つのイメージ・install-check の新しいコンテナ・`needs`・添付の glob・Cachix の `skipPush`・token の場所・タグの検査の順を同じ検査が縛る（同 103-467）。isolated Verify の `tools/tests` 全体は 522 passed。公開側の実際の run も緑（下の SC2）。
- ✅ T005/IF1, T005/IF2, T005/IF3, T005/IF4, T005/IF5, T005/IF6 — workflow は `build-packages.sh dist` と `check-installed.sh` を契約の引数で呼び、nix.yml:43-56 と release-notes.md の置き場所は packaging/nfpm.yaml と同じ。SKK の commit と SHA256 は fcitx5-sekka/cmake/FetchSkkJisyo.cmake:30-32 と一致。Release run 51097983600 の3つの install-check が「installs and ibus reads its component」「depends: ibus」を出した。`tools/ibus_packages.sh` は T005 では変えていない。
- ✅ T005/IF7, T005/IF8, T005/IF9, T005/IF10 — nix.yml は `sh bin/check_libsekka_tag.sh` をビルドの前に走らせ、`nix build .#default` の後に ibus-sekka/flake.nix の出力の置き場所を確かめる。Cargo.toml・flake.nix・flake.lock のタグはどれも v0.19.1。公開の Nix run 51097983884 は success。
- ✅ T005/IF11, T005/IF12 — 3つの workflow の名前・トリガー・ジョブの順は契約どおり。公開リリースの名前は `ibus-sekka v0.1.0`、添付はちょうど契約の4つ。

Warnings (non-blocking):
- none

## T006 — ibus-sekka の日英の README と docs/usage の日英（fcitx5 版への参照を公開 URL に）を書き、日英の組と README の中身を検査で縛る: pass

- ✅ T006/AC1 — tools/tests/test_docs_pairs.py の `SUBTREES` に `ibus-sekka`、`JA_ONLY` に `ibus-sekka/docs/manual-check.md` があり、検査の規則は変わっていない。Log の isolated Verify は 515 passed。日英の README と usage を読み比べ、節・表・コードブロック・説明の中身が対応していた（違いは日本語の README だけが手順書に案内する1項で、JA_ONLY の裁定どおり）。
- ✅ T006/AC2 — ibus-sekka/docs/usage.md の2つの参照は公開 fcitx5-sekka の URL で、`test_registration_and_sands_link_fcitx5_usage` が URL と `../../fcitx5-sekka/` の不在を、`test_links_to_usage_docs` が `../../` で始まるリンクの不在を縛る。Verify の grep も通った。
- ✅ T006/AC3 — tools/tests/test_ibus_readme.py が入れ方・NixOS・足し方・消し方・文書へのリンク・ライセンス・禁止の語を日英の両方で確かめ、isolated Verify で緑（`tools/tests` 全体 515 passed）。
- ✅ T006/IF1, T006/IF2, T006/IF3, T006/IF4, T006/IF5, T006/IF6 — README.md:19-50 と README.en.md:21-55 のファイル名と入る先は packaging/nfpm.yaml・build-packages.sh と同じで、固定した辞書の commit の在りか（build-packages.sh と flake.nix）も正しい。T006 はパッケージの側を変えていない。
- ✅ T006/IF7, T006/IF8, T006/IF9, T006/IF10 — README の NixOS の例は `github:YuSabo90002/ibus-sekka` と `ibus.engines = [ ibus-sekka.packages.x86_64-linux.default ]` で、flake.nix の出力と合う。Cachix の公開鍵の値は書かずページの鍵を写すよう案内する。

Warnings (non-blocking):
- README.md:102 と README.en.md:109 の「日本語 → Sekka」の道筋は、Ubuntu 26.04 では日本語の段が出ず1つのリストに `Japanese (sekka)` と出るので合わない（作者の記録 IC-1・E9-1）。一覧には出て足せるので SC1 の「入力ソースへの足し方」は満たす。公開済みなので次の版に回す。直しは sekka-workspace の #68 のコメント（2026-12-23）に書いてある。

## T007 — PUBLISHING.md に ibus-sekka の公開（初回公開・secret・タグ・2回目以降・版の運用）を足し、手順書に Ubuntu 26.04 の仮想環境でリリースの deb を入れて全行を打つ M032 の節と記録欄・作者の返答の形を足す: pass

- ✅ T007/AC1 — ibus-sekka/docs/manual-check.md の `## M032 の確かめ` に6つの小節、23行・5列の表（PK-1・PK-2・IC-1 と既存の20行が同じ順）、外す手順の4項、記録の16項目と返答の枠がある。`test_m032_*`（tools/tests/test_ibus_manual_check.py:570 から）が縛り、isolated Verify は 563 passed。
- ✅ T007/AC2 — PUBLISHING.md に表の行・`## ibus-sekka の初回公開` の8手順と注・2回目以降・版の運用・版上げの例・公開の順序 9〜11 がある。tools/tests/test_ibus_publishing.py の7件が縛り、`tools/tests` 全体が 563 passed。
- ✅ T007/AC3 — 古い文は CLAUDE.md と憲章に0件。d3b9f69 からの numstat は CLAUDE.md が 1/1、憲章が 4/4。憲章は公開ミラー `YuSabo90002/ibus-sekka` を名指し、版の行は 6.6.1・Ratified 2026-03-03・Last Amended 2026-12-22。CLAUDE.md は Verify が求める「公開ミラーあり」の形で公開を書く（リポジトリの名前は書かない）。
- ✅ T007/IF1, T007/IF2, T007/IF3, T007/IF4 — PUBLISHING.md のリモート・ブランチ・タグの名前は tools/mirror.sh:57 と、版上げの説明は tools/bump_version.py:353-402 の動き（書き換える3か所、`--libsekka` で flake.nix を書き換え flake.lock を消す）と合う。Cargo.toml の依存は v0.19.1。
- ✅ T007/IF5, T007/IF6, T007/IF7, T007/IF8, T007/IF9, T007/IF10 — 手順書の deb の名前・M032-PK-2 の6つのファイルと読み取り専用・`<exec>`・`<icon>` は nfpm.yaml・build-packages.sh・data/sekka.xml.in と同じ。
- ✅ T007/IF11, T007/IF12, T007/IF13, T007/IF14 — PUBLISHING.md は flake の入力のタグ、`nix flake lock ./ibus-sekka` と `check_libsekka_tag.sh` での作り直しを実際のファイルどおりに書く。T004 の regression Verify も T007 の Log で pass。
- ✅ T007/IF15, T007/IF16 — PUBLISHING.md の3つの workflow とリリースの説明は T005 の landing の中身と一致する。
- ✅ T007/IF17 — 列・行・順は契約どおりで、合否と備考は空。表の id は backtick なし。契約の文は id の値を示すとも読め（後半の `M032-E9-1` は普通の code span）、既存の表も backtick なしなので、満たす読みを採った（下の警告）。
- ✅ T007/IF18, T007/IF19 — 記録の16項目が1行ずつ空の値であり、返答の枠に23行と16項目がある（`test_m032_record_fields_and_reply_form`）。

Warnings (non-blocking):
- IF17 の契約の文は、最初の3つの id だけ backtick を含む形にも読めてあいまい。T008 の Verify はすでに backtick なしに直してあるが、T008 に写された同じ契約の文は元のまま。
- M032-IC-1 の期待（ibus-sekka/docs/manual-check.md:369）はまだ「アイコン付きで出て」と書き、test_ibus_manual_check.py の `test_m032_table_rows_content` がその文を縛る。INTENT C3 で SC3 からアイコンの表示が外れたので古い。T007 の AC はこの文を求めておらず、直しは承認済みの計画で T008 AC3 と Verify に入っている。
- PUBLISHING.md の「1〜8 は作者が手で行う（agent は行わない）」に対し、STATE の Log では作者の依頼で orchestrator が初回公開を行った。成功基準には触れない。

## Intent coverage

### SC1 — 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ 節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の 入れ方）・入力ソースへの足し方・消し方・使い方の文書（`docs/usage.md` と `docs/usage.en.md`）への案内・ライセンス （GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。: pass
- ✅ README.md と README.en.md は SC1 の各項目（リリースのページと `SHA256SUMS`、NixOS の flake、足し方、消し方、usage への案内、2つのライセンス）を同じ節の並びと表で持つ。公開 `master` の commit 0fc52ef の木 c58cd29 は `HEAD:ibus-sekka` の木と同じなので、公開ページの中身はこの checkout と1字も違わない。
- ✅ E1（held-out）: tools/tests/test_docs_pairs.py が ibus-sekka の2つの組を見て緑（T006 の Log 515 passed、ルート CI run 51090780275 の tools ジョブ 563 passed）。
- ✅ E2（held-out）: tools/tests/test_ibus_usage.py が公開 URL と相対パスの不在を見て緑（同じ2つの出力）。
- ✅ N1（judgment）: 日英のライセンスの節は GPL-3.0-or-later と GPL-2.0-or-later の両方と `LICENSE`・`DICTIONARY` を指す。入れ方と消し方は設定の画面とパッケージ管理（NixOS は flake）だけで、`--replace`・dconf・gsettings の案内は無い。

### SC2 — 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・ 45）と `SHA256SUMS` がある。公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで 公開 libsekka のタグへの git 依存だけで、fmt・clippy・build・test とパッケージの作成を通して緑。: pass
- ✅ 公開リリース v0.1.0 の添付は deb・rpm 2つ・`SHA256SUMS` のちょうど4つで、取ってきて `sha256sum -c SHA256SUMS` が3つとも OK。0fc52ef での run は master の CI 51096407120 と Nix 51096407048、タグの Release 51097983600・CI 51097983729・Nix 51097983884 がすべて success。タグの CI のログで sekka の source は `git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1`、test は 94 passed。
- ✅ E3（held-out）: test_ibus_public_workflows.py の `test_e3_*` が緑（T005 の Log 522 passed）。Release run の check-version も success。
- ✅ E4（held-out）: `test_e4_rerun_updates_the_same_release` が緑（同じ出力）。
- ✅ E5（held-out）: `test_e5_*` が緑（同じ出力）。
- ✅ N2（judgment）: 公開の根に `LICENSE` と `DICTIONARY` があり、nfpm.yaml が両方を `/usr/share/doc/ibus-sekka/` に入れ、3つの install-check が在ることを確かめて緑。
- ✅ N3（judgment）: 公開 `master` の commit は 0fc52ef の1つだけで、木は `HEAD:ibus-sekka` と同じ SHA。`ibus-sekka/` の外のファイルは無い。

### SC3 — IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と 一致することを確かめて入れると、入力ソースの一覧に Sekka が出て足せ、テキストエディタで手順書の 全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と `icon` の絶対パスが在ることを確かめる。: pass
- ✅ この wave の持ち分（T007 AC1 の手順書・表・記録欄・返答の形）は満たす。作者の PR #67 のコメント 7997986780 は Ubuntu 26.04.1・IBus 1.5.34-rc2・GNOME Shell 50.1 で全23行が「合」、`sha256sum -c` が OK、IC-1 は一覧から選んで追加できたと書く。記録欄への写しと E6 の検査は計画どおり wave 3 の T008 に残っていて、まだ済んでいない。
- ✅ rpm: Release run 51097983600 の Fedora 44・45 の install-check が新しいコンテナで packaging/check-installed.sh を通した。実行ファイル・component・辞書・アイコンの在ることと、`<exec>`・`<icon>` の絶対パスを確かめるスクリプトである。
- ✅ E6（held-out）: 検査の持ち主は PLAN.md の Held-out checks で T008（未実行）。作者の記録は上のコメントにあり、この wave は記録の形だけを持つ。
- ✅ E7・E8（held-out）: tools/tests/test_ibus_packaging.py が T007 の Log の 563 passed とルート CI の tools ジョブの両方で緑。3つの install-check が置き場所・0444・依存 `ibus` だけ・版・公開の homepage を確かめた。
- ✅ N4（judgment）: 手順書の M032 の節は作業の場所をリポジトリの外の `~/.cache/sekka-ubuntu-vm/` に限り、実デスクトップに入れないと書き、入れる前の設定と、イメージを消すまでの外す手順4項を持つ。

### SC6 — `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを 書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。: pass
- ✅ tools/mirror.sh:57 に ibus-sekka の枝、PUBLISHING.md に T007 の節、tools/bump_version.py:353-402 に ibus-sekka の枝がある。`bump_version.py libsekka` の `ibus-sekka/Cargo.lock` の書き換えは `test_e13_libsekka_bump_rewrites_ibus_sekka_lock` が縛る。`tools/tests` 全体は T007 の isolated Verify とルート CI run 51090780275 で 563 passed。
- ✅ E12（held-out）: test_bump_version.py の `test_e12_*` が同じ2つの出力で緑。
- ✅ E13（held-out）: test_bump_version.py の `test_e13_*` と test_mirror.py の `test_E13_*` が同じ2つの出力で緑。
- ✅ N6（judgment）: d3b9f69 から HEAD までの `libsekka/`・`fcitx5-sekka/`・`windows-sekka/`・`e2e/` の差は libsekka の Cargo.toml と Cargo.lock、windows-sekka の Cargo.lock の各1行だけ（INTENT C1 の版上げ）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: M032-IC-1 の期待と検査が C3 の前のまま（T008 で直す）。README の「日本語 → Sekka」の道筋が Ubuntu 26.04 と合わない（次の版、#68）。T007 と T008 の契約の表の id の backtick があいまい。作者の手確認の記録はイメージを消した後に記憶から書かれ、マスター辞書のパスは残っていない（T008 と final review で見る）。
