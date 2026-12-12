# Plan — sekka-fcitx5 M028（windows-sekka M006: publish-windows-sekka）

<!-- Written by the planner role (milestone mode, program windows-sekka). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && T="$(mktemp -d)" && git archive HEAD libsekka fcitx5-sekka | tar -x -C "$T" && nix build "path:$T/libsekka" --no-link && nix build "path:$T/fcitx5-sekka" --override-input libsekka "path:$T/libsekka" --no-write-lock-file --no-link && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && bash -n windows-sekka/installer/master-dict.sh && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --offline --locked --workspace --all-targets -- -D warnings && cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --offline --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --offline --locked --workspace) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)' && git diff --quiet 79c54f981b7b944c39fd604ec3f123fdf7a649ba -- libsekka fcitx5-sekka e2e .github/workflows/ci.yml`
<!-- M027 の project Verify（archive/027-installer-and-dictionary/plan/PLAN.md）の形をそのまま使い、最後の確かめだけを「libsekka/・fcitx5-sekka/・e2e/・ルートの .github/workflows/ci.yml を milestone の base 79c54f9（M027 の取り込み）から変えていない」（N4・CHARTER veto 1・2、SC5 のルート CI のジョブを変えない）にした。M028 は libsekka を上げず（0.14.0 のまま公開、INTENT Q2 (a)）、fcitx5-sekka の flake.lock は PUBLISHING.md のいつもの手順で別の PR から master に入れる（下の「公開の順序」）ので、bound branch の差分には libsekka/・fcitx5-sekka/ が出ない。新しい tools の検査（test_windows_publish.py・test_windows_public_workflows.py・test_windows_readme.py）は `pytest tools/tests` が拾う。windows-sekka の cargo はモノレポのルートの `[patch]` で手元の libsekka を使い、`--offline` は T001・T002 の Verify が取った公開 libsekka v0.14.0 の git のキャッシュ（~/.cargo/git）を使う。worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py の隔離ハーネスだけを通る。公開側の状態（SC1〜SC4 の公開リポジトリ・CI・リリース）はこのコマンドでは見ず、T002・T006 の Verify（gh・git ls-remote）の記録が証拠。Windows でのビルド・テストと setup.exe の作成はルート CI（使い捨てのブランチの draft PR）と公開 windows-sekka の CI の run が証拠。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰す（公開 libsekka v0.14.0 の上でのミラーの木の単独ビルド）と公開の道具

Goal: SYNTHESIS「For the planner」の wave-1 blocker を潰す。dispatch の前に、作者の承認の上で既存の公開の経路を一度通す（LESSONS 016、下の「公開の順序」P1）: `origin/master` から libsekka 0.14.0 を公開してタグ `v0.14.0` を付け、公開 libsekka の `nix.yml`・`release.yml` が緑になる。続けて P2（fcitx5-sekka 0.14.0 の flake.lock の PR と公開）を wave 1 の間に済ませる（どの task もこれに依らない）。T001 が `tools/mirror.sh`・`tools/bump_version.py` を windows-sekka に広げ（E9・E10）、`bump_version.py windows-sekka --libsekka 0.14.0` で5つの git 依存のタグを `v0.14.0` にし、モノレポの `[patch]` での `--locked` が通ることを確かめる。T002 が公開側の ci・release・release-notes・`.gitignore` を書き（E6・E7・E8）、Verify で `git archive` したミラーの木（ルートの `[patch]` 無し）が `cargo update --workspace` の後に公開 libsekka v0.14.0 で `--locked` の fmt・clippy（Linux・x86_64 と i686 の Windows のターゲット）・test を通すことを Linux で確かめる（Windows のターゲットの clippy が、windows-sekka が呼ぶ C ABI の関数が公開 v0.14.0 にあることを型で縛る）。否なら（`cargo update --workspace` が想定と違う解き方をする、関数が足りない）、Cargo.lock の扱い（Q4 (a)）か libsekka の公開の版を作り直す（NEEDS-USER）。層: P1 → T001 → T002。公開の流れと CI の定義（公開物の形）に触れ、wave 1 なので full。land の後のルート CI（使い捨てのブランチ `wip/m028-ci` の draft PR）の Windows のジョブが `[patch]` とタグ `v0.14.0` で緑であることを、run が結論を出してから判定する（LESSONS 024、SC5）。
Review depth: full

## Wave 2 — 公開する中身（README・手順書の表・公開の手順・憲章）

Goal: 初回公開に出す中身と公開の手順をそろえる。T003 が windows-sekka の日英の README（入れ方・消し方・打鍵表と操作表・設定・ライセンス・未署名と SmartScreen・Smart App Control）と日英の一致の検査（E1）を書く。T004 が `PUBLISHING.md` に windows-sekka（表・公開の順序・初回公開の手順・2回目以降・`mirror/*` タグ・版上げのコマンド）を足し、憲章を 6.2.4 に改訂（公開ミラーの文と IV の M027 の初回の実測と見直しの結果）、`CLAUDE.md` の公開ミラーの文と版上げのコマンドを直す。T005 が手順書の「未署名のため（署名は M028）」を直し（DOCS-AUDIT #1）、「M028 のリリースの確かめ」の表と「M028 の記録」欄（空）を足す。層: T003・T004 → T005。README の N1（警告を全体で切る手順を書かない）と憲章の改訂を見るので full。この wave の review が pass してから初回公開を行う（README を review の前に公開しない）。
Review depth: full

## Wave 3 — 初回公開とリリース、作者の確かめの記録

Goal: wave 2 の review の pass の後に、作者が空の public リポジトリ `YuSabo90002/windows-sekka` を作り、作者の承認の上で初回公開（英語の initial commit を `pub/windows-sekka` として push）→ 公開側の ci が `master` で緑 → `pub/windows-sekka:refs/tags/v0.1.0` の push で release が setup.exe と `SHA256SUMS` を載せる → 作者が仮想環境でリリースから入れて手順書の「M028 のリリースの確かめ」を打つ（下の「公開の順序」P3〜P6）。T006 が、作者の報告を手順書の合否の列と「M028 の記録」欄に書き写し、`PUBLISHING.md` の「初回公開（済み）」に windows-sekka を足す。Verify は公開側の GitHub のページ・CI・リリース（2つの surface）を gh で見る。否の行や公開側の CI の失敗があれば、そのまま書いて止まり（Verify が落ちる）、build-repair か作者への問いに回す。文書の記録だけの変更で、Verify が公開側の状態と記録を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- 2つの surface はどちらも初回公開（wave 3 の P3〜P5、作者の承認の上で行う公開の操作）で初めてできる。README（T003）と release の workflow（T002）はその中身で、surface を作る能力は公開そのもの。T006 が公開の後に surface を gh で確かめ、作者の仮想環境での確かめを手順書に書き写す。リリースのページの setup.exe での入れ方の確かめは作者の Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）でしかできない（INTENT Users・Constraints）。final reviewer は walkthrough の 1〜3（ブラウザか gh）を自分で行え、仮想環境の行は手順書の「M028 の記録」で判定する。 -->

### 公開リポジトリ windows-sekka の GitHub ページ — T006

Criteria: SC1
Entry: ブラウザで `https://github.com/YuSabo90002/windows-sekka` を開く（または `gh api repos/YuSabo90002/windows-sekka/readme`）。英語の README は同じページのファイル一覧の `README.en.md`
States: 空: 公開の前は 404（リポジトリが無い）か、作者が作った直後の空のリポジトリ（README も既定のブランチも無い）。読み込み中: GitHub が README を描くまでの一瞬（状態として待つものは無い）。誤り: README.md と README.en.md の節がずれている（E1）、入れ方にリリースのページと `SHA256SUMS` が無い（E2）、SmartScreen・Smart App Control・Defender を全体で切るよう書いている（N1）、`LICENSE`・`DICTIONARY` が無い（N2）、履歴に日本語のメッセージや `windows-sekka/` の外のファイルがある（N3）。成功: 既定のブランチ `master` の根に `README.md`（日本語）が描かれ、`README.en.md`・`LICENSE`・`DICTIONARY`・`Cargo.toml`・`.github/workflows/ci.yml`・`release.yml` があり、README に入れ方（リリースのページから `sekka-0.1.0-setup.exe` と `SHA256SUMS` を取り `Get-FileHash` で確かめる）・消し方（インストールされているアプリの一覧から削除、`%APPDATA%\Sekka` は残る）・打鍵表と操作表・設定・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意が書かれ、`README.en.md` が同じ節の並びと同じ表を持つ。コミットの一覧は英語のメッセージだけ
Walkthrough:
1. `https://github.com/YuSabo90002/windows-sekka` を開き、根のファイル一覧に `README.md`・`README.en.md`・`LICENSE`・`DICTIONARY` があり、描かれた README の節（入れ方・消し方・打鍵表と操作表・設定・未署名であることと警告・ライセンス）を上から読み、SC1 の各項目があることを見る。
2. `README.en.md` を開き、節の並びと表の行数が日本語と同じで、SmartScreen・Smart App Control・Defender を切る手順が日英のどちらにも無いことを見る（N1）。
3. コミットの一覧（`https://github.com/YuSabo90002/windows-sekka/commits/master`）を開き、メッセージがすべて英語で、各コミットの木が windows-sekka の中身だけ（`.project/`・`tools/`・ルートの `.cargo/config.toml` が無い）であることを見る（N3）。

### windows-sekka のリリースのページ — T006

Criteria: SC2
Entry: ブラウザで `https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0` を開く（または `gh release view v0.1.0 --repo YuSabo90002/windows-sekka`）。仮想環境ではこのページから setup.exe と `SHA256SUMS` を取る
States: 空: タグを push する前はリリースが無い（404）。読み込み中: タグの push の後、公開側の release の workflow（check-version → 辞書 → Windows のビルドと setup.exe → Release）が走っている間はリリースが無いか添付がそろっていない（Actions のページで進み具合が見える）。誤り: タグと `Cargo.toml` の版が違えば release はビルドの前に落ちてリリースはできない（E8）。添付が見つからなければ落ちる（`fail_on_unmatched_files`）。再実行しても Release も添付も重複しない（E6）。未署名なので、ダウンロードや実行のときに SmartScreen の警告が出うる（README の手順で越える。仮想環境では出ないこともある、E4）。成功: リリース `v0.1.0` に `sekka-0.1.0-setup.exe` と `SHA256SUMS` の2つがあり、本文は `.github/release-notes.md`。仮想環境で M027 の版を削除した後に、このページから取った setup.exe の SHA-256 が `SHA256SUMS` の値と一致し（`Get-FileHash`）、入れるとメモ帳で `Kanji` + Ctrl-J がその時の第1候補（漢字）になる
Walkthrough:
1. リリースのページを開き、`sekka-0.1.0-setup.exe` と `SHA256SUMS` の2つが添付され、公開側の release の workflow の run（タグ `v0.1.0`）が緑であることを見る。
2. 行 `M028-SC2-1`〜: 仮想環境で、手順書の「M028 のリリースの確かめ」のとおりに、M027 の版をインストールされているアプリの一覧から削除し、リリースのページから setup.exe と `SHA256SUMS` を取り、`Get-FileHash` の値が `SHA256SUMS` と一致することを見る（E5）。
3. 行の続き: setup.exe を実行し、SmartScreen の警告が出たら README の手順（そのファイルについてだけ「詳細情報」→「実行」）で越え、出なければ「出なかった」と書き（E4）、入れた後にメモ帳で `Kanji` + Ctrl-J がその時の第1候補になることを見る。各行の合否と日付・Windows のビルド番号・リリースの URL を「M028 の記録」に書く。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T003 | AC1 |
| SC1 | T003 | AC2 |
| SC1 | T006 | AC1 |
| SC2 | T002 | AC2 |
| SC2 | T005 | AC1 |
| SC2 | T006 | AC2 |
| SC3 | T002 | AC1 |
| SC3 | T002 | AC4 |
| SC3 | T006 | AC3 |
| SC4 | T001 | AC1 |
| SC4 | T001 | AC2 |
| SC4 | T002 | AC5 |
| SC5 | T001 | AC4 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T003 | tools/tests/test_windows_readme.py::test_e1_ |
| E6 | T002 | tools/tests/test_windows_public_workflows.py::test_e6_ |
| E7 | T002 | tools/tests/test_windows_public_workflows.py::test_e7_ |
| E8 | T002 | tools/tests/test_windows_public_workflows.py::test_e8_ |
| E9 | T001 | tools/tests/test_bump_version.py::test_e9_ |
| E10 | T001 | tools/tests/test_windows_publish.py::test_e10_ |

<!-- E7 は静的な形（各ジョブで `cargo update --workspace` が `--locked` の段より前）を test_e7_ で縛り、実際に解けることは T002 の Verify がミラーの木を `git archive` して Linux で確かめ、Windows では公開側の CI の run（T006 の Verify）が確かめる。E9・E10 は tmp の木（fixture）と実の木の両方で縛る。 -->

## Dependency notes

- build recovery（2026-12-12、INTENT C3）: T002 の試行1でミラーの木の `cargo update -p sekka` が lock の path の項に合わず止まったので、E7 と T002・T004・T006 の `cargo update -p sekka` を `cargo update --workspace` に言い換えた。task の構成・依存・wave は変えない。T002 の試行1の成果物（ci.yml・release.yml・release-notes.md・.gitignore・test_windows_public_workflows.py）は再試行の下書きとして渡す。

- P1（公開 libsekka v0.14.0、前提の効果）→ T001・T002: T001 がタグを `v0.14.0` にした後、モノレポの `[patch]` があっても cargo は git の依存の元（`https://github.com/YuSabo90002/libsekka` のタグ `v0.14.0`）を一度取りにいく（M023 T004 の記録: 初回の解決でネットワークが要る）。公開の前はタグが無く、T001 の Verify の `cargo metadata --locked` が落ちる。T002 の Verify はミラーの木を公開 v0.14.0 で解く。orchestrator は P1 が済み、`git ls-remote https://github.com/YuSabo90002/libsekka refs/tags/v0.14.0` が SHA を返し、公開 libsekka の `release.yml` の run が緑になってから T001 を dispatch する。
- T002 → T001（data と前提の効果）: T002 の release は T001 の Interface contract の依存の行の形（`tag = "v<X.Y.Z>"`）から libsekka のタグを読んで `sekka-dict-tool` を取る。T002 の Verify の単独ビルドは T001 が land したタグ `v0.14.0` の木を `git archive` する。reviewer は release.yml のタグの読み方と5つの Cargo.toml の行が合うことで見る。
- T003 → T002（data）: README の入れ方は T002 の Interface contract のリリースのタグの形（`v<版>`）と添付の名前（`sekka-<版>-setup.exe`・`SHA256SUMS`、`sha256sum` の形）を書く。
- T004 → T001（data）: PUBLISHING.md と CLAUDE.md は T001 の Interface contract のリモート名 `windows-sekka-public`・`pub/windows-sekka`・`mirror/windows-sekka` と `bump_version.py windows-sekka` のコマンドの形を書く。
- T004 → T002（data）: PUBLISHING.md の windows-sekka の公開 CI の説明（ci・release のトリガーと段、`SHA256SUMS`、再実行で重複しない）は T002 の Interface contract を書く。
- T005 → T003（data）: 手順書の M028 の表は README の節の見出し（T003 の Interface contract）を「README の『未署名であることと警告』の手順で越える」のように名指す。
- T006 → T004（files の重なり）: T006 は `PUBLISHING.md` の「初回公開（済み）」に windows-sekka を足す。T004 が書いた windows-sekka の節は変えない。T006 の land には T004 の Verify も走る（T004 の Verify は自分が足した字面の有無だけを見るので、T006 の追記で落ちない）。
- T006 → T005（files の重なりと前提の効果）: T006 は T005 が形を決めた「M028 のリリースの確かめ」の合否・備考の列と「M028 の記録」欄を埋める。T006 の land には T005 の Verify も走る（T005 の Verify は表の行の id と節の有無と base から消した行の数だけを見るので、合否が埋まっても落ちない）。
- T006 → T003（data と前提の効果）: T006 の Verify は公開 README が `windows-sekka/README.md`・`README.en.md` と1字も違わないことを見る。加えて、wave 2 の review の pass の後に P3〜P6（作者のリポジトリの作成、初回公開、公開 CI の緑、タグ `v0.1.0` とリリース、作者の仮想環境での確かめの報告）が済んでいること（前提の効果）が要る。orchestrator はその報告（日付・Windows のビルド番号・リリースの URL・前の版を外したこと・`Get-FileHash` の値と一致・SmartScreen と Defender の反応・各行の合否と備考・気づいたこと）と、公開側の ci と release の run の URL を T006 の brief に渡し、無いうちは T006 を dispatch せず作者に頼む。
- files を後の task と共有する task（T004 → T006、T005 → T006）の Verify は、自分が足した・直した行・節・名前の有無と、base 79c54f981b7b944c39fd604ec3f123fdf7a649ba から消した行の数だけを見て、後の task が合否の列と記録欄を埋めても、節を足しても落ちないようにした（LESSONS 022）。

## 公開の順序（P1〜P7、人の操作と作者の承認の上での操作）

INTENT Constraints・Scope: in と PUBLISHING.md「公開の順序とタグ」に合わせ、次の順で行う。agent の task にはしない（program SYNTHESIS「人の操作が要るもの」）。どの push も、作者がその場で承認してから行う（orchestrator が打つときも、作者の承認を会話で得てから）。

- **P1（wave 1 の dispatch の前）libsekka 0.14.0**: `origin/master`（79c54f9、M027 までの取り込み済み。libsekka の未公開の 8 コミット〔M023〜M027 の C ABI の関数と版 0.14.0〕はすべて `master` にあり、M028 は libsekka を変えない）から、PUBLISHING.md の「2回目以降」のとおりに `tools/mirror.sh libsekka --messages <dir> --push`（8 コミットの英語のメッセージを `<dir>/<SHA>.txt` に用意）→ `git push libsekka-public pub/libsekka:refs/tags/v0.14.0`（ローカルにタグを作らない）→ 公開 libsekka の `nix.yml`・`release.yml` の run が緑。`mirror.sh` は HEAD を `mirror/libsekka` にするので、`origin/master` を HEAD にした作業場所（例: 作者が作る linked worktree `git worktree add --detach <dir> origin/master`）で打つ。bound branch の primary worktree では打たない。
- **P2（wave 1 の間、どの task もこれに依らない）fcitx5-sekka 0.14.0**: PUBLISHING.md の手順 2 の 1〜4 のとおり、`origin/master` から `build/flake-lock-v0.14.0` を切り、`nix flake lock ./fcitx5-sekka` と `bin/check_libsekka_tag.sh` → コミット → PR で `master` へ（checks がすべて緑を確かめてから作者が merge commit か rebase merge）→ 更新した `origin/master` で `tools/mirror.sh fcitx5-sekka --messages <dir> --push`（2 コミットと flake.lock のコミットの英語のメッセージ）→ `git push fcitx5-sekka-public pub/fcitx5-sekka:refs/tags/v0.14.0` → 公開 fcitx5-sekka の `nix.yml`・`release.yml` が緑 → `git push -f origin mirror/libsekka mirror/fcitx5-sekka`（2つのタグは `master` のコミットを指し、そのコミットの STATE は M027 の shipped なのでガードは通す）。
- **P3（wave 2 の review の pass の後）**: 作者が GitHub で空の public リポジトリ `YuSabo90002/windows-sekka` を作る（README・LICENSE・.gitignore を足さない。既定のブランチは push で `master` になる）。secret は要らない（release は `GITHUB_TOKEN`）。
- **P4 初回公開**: bound branch の primary worktree（wave 2 の land の後の HEAD）で、T004 が書いた PUBLISHING.md の初回公開の手順のとおり: `git remote add windows-sekka-public https://github.com/YuSabo90002/windows-sekka.git` → `git commit-tree HEAD:windows-sekka` に英語のメッセージで親なしの initial commit → `git branch pub/windows-sekka <root>` → `git push windows-sekka-public pub/windows-sekka:refs/heads/master` → `git tag mirror/windows-sekka HEAD`（ローカルだけ。下の P7）。`git subtree split --onto` は使わない（N3）。公開リモートは `--no-tags` で fetch する。
- **P5 CI とリリース**: 公開 `windows-sekka` の ci（`master` への push）の run が緑になってから、`git push windows-sekka-public pub/windows-sekka:refs/tags/v0.1.0`。**モノレポにはローカルタグ `v0.1.0`（古い fcitx5-sekka の版のタグ）があるので、`git push windows-sekka-public v0.1.0` や `--tags` は使わない**（違うコミットが公開される）。release の run が緑で、リリース `v0.1.0` に `sekka-0.1.0-setup.exe` と `SHA256SUMS` が載る。ci が赤なら、直す task（build-repair）を land し、`tools/mirror.sh windows-sekka --messages <dir> --push` で載せ直して ci が緑になってからタグを付ける（公開したタグを付け替えない）。
- **P6 作者の確かめ**: 作者が仮想環境で手順書の「M028 のリリースの確かめ」を打って結果を報告する。T006 が書き写す。
- **P7（ship の取り込みの後、milestone の外）**: `mirror/windows-sekka` は bound branch のコミット（STATE が未出荷）を指すので、pre-push のガードは origin への push を止める（ガードはタグの push を許可の ref で通さない）。M028 の PR を作者が merge した後、`master` で `tools/mirror.sh windows-sekka --messages <dir> --push`（T006 の手順書の記録のコミットなど、初回公開の後に windows-sekka を触ったコミットを英語のメッセージで載せる）→ `git push -f origin mirror/windows-sekka`。libsekka・fcitx5-sekka のタグは P2 で origin に出してある。この段は成功基準に入らず、PUBLISHING.md の windows-sekka の節（T004）に書く。

## 決めたこと（planner）

- **libsekka と fcitx5-sekka は `master` から出す**: INTENT Risks の「公開は ship より前に `gsd-path/M028` から」は windows-sekka にだけ当てはまる。libsekka の未公開のコミット（8）と fcitx5-sekka の未公開のコミット（2）はすべて `origin/master` にあり、M028 の bound branch は libsekka/・fcitx5-sekka/ を変えない。そこで両者は PUBLISHING.md のいつもの手順（`master` から、flake.lock は別の PR で `master` へ）をそのまま通す（LESSONS 016 の「既存の経路を一度通す」もこれで満たす）。flake.lock を `gsd-path/M028` に載せる案は採らない: (1) `mirror.sh` は HEAD を `mirror/<name>` にするので、bound branch から出すと `mirror/fcitx5-sekka` が未出荷の STATE のコミットを指し、ガードが origin への push を止める（タグは許可の ref で通らない、`git_guard.py` の `authorized_publication` は `refs/heads/` だけ）、(2) PUBLISHING.md の手順を M028 のために曲げずに済み、(3) N4 の「fcitx5-sekka の変更は flake.lock だけ」は M028 の差分では「変更なし」として満たされ、project Verify の `git diff --quiet 79c54f9 -- libsekka fcitx5-sekka` が成り立つ。
- **windows-sekka だけ bound branch から出す**: README・workflow・タグ `v0.14.0` は M028 の bound branch にしか無い。初回公開と `v0.1.0` は wave 2 の review の pass の後に bound branch の HEAD から行い、`mirror/windows-sekka` の origin への push は取り込みの後（P7）。
- **push の許可**: 公開リモートへの push（`pub/<name>` のブランチとタグ）は、公開のコミットが `.project/STATE.md` を持たない（`git commit-tree HEAD:<prefix>` の木はサブツリーだけ）ので pre-push のガードに止められず、許可の ref は要らない（`git_guard.py` の `pre_push_violations` は push するコミットの STATE を見る）。要るのはルート CI を回す使い捨てのブランチの許可だけ: 作者が各 wave の land の後に `git update-ref refs/gsd-path/authorizations/sekka-fcitx5/push/refs/heads/wip/m028-ci <その時の HEAD の完全な SHA>` を作り、そのコミットを `wip/m028-ci` に push して `master` への draft PR で CI を回す（M027 の `refs/gsd-path/authorizations/sekka-fcitx5/push/refs/heads/wip/m027-ci` と同じ形）。P2 の `build/flake-lock-v0.14.0` は `origin/master`（STATE が M027 の shipped）から切るので許可は要らない。ship の PR の `gsd-path/M028` の push は ship の手順（M027 と同じく `refs/gsd-path/authorizations/sekka-fcitx5/push/refs/heads/gsd-path/M028`）。Claude Code の PreToolUse のガードが公開リモートへの `git push` や `git worktree add` をどう扱うかは、この plan では確かめていない（不明。止められたら作者がその操作を自分の端末で打つ）。
- **windows-sekka の自分の版を上げると Cargo.lock も書き換える**: `--locked` でビルドするので、`bump_version.py windows-sekka <版>` は `[workspace.package]` の版に加えて `windows-sekka/Cargo.lock` の8つの workspace の crate の項の版も書き換える（`sekka` の項は変えない）。E9 の Detail の範囲を越えないよう、`--libsekka` は5つの Cargo.toml のタグだけを書き換える（`[patch]` で path なので lock は変わらない。変わるなら T001 の Verify の `cargo metadata --locked` が落ちて分かる）。M028 では自分の版は上げない（0.1.0 のまま、INTENT Q1 (a)）。
- **公開側の ci は `master` への push・`master` への pull_request・`v*` タグの push で動く**（SC3 の「master への push とタグの push」を含む）。setup.exe は release だけが作る（ci は fmt・clippy・build・test）。release は libsekka の release と同じ形（`check-version` が最初、`softprops/action-gh-release@v3`、`fail_on_unmatched_files: true`、`concurrency`）。辞書は ubuntu で公開 libsekka の、Cargo.toml に書いたタグの `sekka-dict-tool` と `installer/master-dict.sh` で作る。Inno Setup はルート CI と同じ 6.5.4 と同じ版の確かめ方（`DisplayVersion`、LESSONS 027）。
- **README の節の見出し**（T003 の Interface contract）: 日本語 `## 入れ方`・`## 消し方`・`## 未署名であることと警告`、英語 `## Installation`・`## Uninstallation`・`## Unsigned binaries and warnings`。手順書と PUBLISHING.md はこの見出しを名指す。
- **Smart App Control**: 未署名の setup.exe は Smart App Control が有効な環境では止められ、それを越える方法は Smart App Control を切ることしか無い。N1 に従い README は切る手順を書かず、「有効な環境では入れられない（署名の後に対応する予定）」と書く。

## DOCS-AUDIT の吸収

- User rulings の #1（`windows-sekka/docs/manual-check.md` の「未署名のため（署名は M028）」、fix-doc、5a）は T005 が吸収する。T005 の Verify が主張の確かめ（古い字面が無い）を走らせる。DOCS-AUDIT.md の User rulings の #1 の Planned を `T005` にした。
- 憲章の改訂（6.2.4、PATCH）の承認は M024・M026・M027 と同じく milestone の PR のコメントに残す（INTENT Constraints。task にしない）。

## 証拠の出どころ

- この環境（Linux・NixOS）で走るもの: 全 task の Verify と project Verify（tools の静的な検査〔E1・E6〜E10、mirror.sh・bump_version.py〕、ミラーの木の単独の解決と Linux の test と Windows のターゲットの clippy〔T002、E7・SC3 の Linux の分〕、モノレポの `[patch]` での windows-sekka の build・test と libsekka・fcitx5-sekka・E2E の不変）。公開側の状態（公開 libsekka のタグと capi.rs と release の run、公開 windows-sekka の README・ci の run・リリースの添付と `SHA256SUMS` の一致・コミットのメッセージ）は gh と `git ls-remote` で T002・T006 の Verify が見る（ネットワークと gh の認証が要る）。
- Windows の CI でだけ確かめられるもの: SC5（ルート CI の Windows のジョブと Linux のジョブ。各 wave の land の後の `wip/m028-ci` の draft PR の run と ship の PR の run）、SC3 の Windows の分（公開 windows-sekka の ci の run）、SC2 のリリースの作成（公開 windows-sekka の release の run）。wave review は run が結論を出してから、その conclusion と run の id を引いて判定する（LESSONS 024）。
- 作者の仮想環境でだけ確かめられるもの: SC2 の入れ方とメモ帳の変換。証拠は手順書の「M028 の記録」（T006 が作者の報告をもとに書き写す、LESSONS 024・025）。final review の前に記録をそろえる。

## 利用者の判断が要る点

1. P1（wave 1 の前）: libsekka 0.14.0 の公開を承認し、8 コミットの英語のメッセージを確かめてほしい（orchestrator が用意する）。公開 libsekka の release が緑になったら wave 1 を始める。
2. P2（wave 1 の間）: fcitx5-sekka の flake.lock の PR の merge と、fcitx5-sekka 0.14.0 の公開・タグ・`mirror/*` タグの push を承認してほしい。
3. 各 wave の land の後: 使い捨てのブランチ `wip/m028-ci` の push の許可の ref（その時の HEAD）を作ってほしい。
4. P3〜P5（wave 2 の review の pass の後）: 空の public リポジトリ `YuSabo90002/windows-sekka` を作り、初回公開とタグ `v0.1.0` の push を承認してほしい。
5. P6: リリースのページから入れて手順書の「M028 のリリースの確かめ」を打ち、結果を報告してほしい（T006 が書き写す）。
6. ship の後（P7）: `master` での windows-sekka の2回目の公開と `mirror/windows-sekka` の origin への push。SignPath Foundation への申し込みは公開の後の人の操作で、この milestone の成功基準に入らない。
