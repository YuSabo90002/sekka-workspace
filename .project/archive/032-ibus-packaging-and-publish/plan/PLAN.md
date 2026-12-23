# Plan — sekka-fcitx5 M032（IBus 版の配布と公開: ibus-packaging-and-publish）

<!-- Written by the planner role (milestone mode, program の IBus 版 M029〜M032 の4番目で最後). Executed wave-by-wave by /gsd-path-build. -->

Project verify: `T="$(mktemp -d)" && git archive HEAD ibus-sekka | tar -x -C "$T" && nix build ./libsekka --no-link && nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link && nix build "path:$T/ibus-sekka" --no-link && nix build .#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel --override-input ibus-sekka "path:$T/ibus-sekka" --no-write-lock-file --no-link && nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath --override-input ibus-sekka "path:$T/ibus-sekka" --no-write-lock-file && rm -rf "$T" && nix develop --command rustc --version | grep -qF 'rustc 1.100.1' && nix develop --command bash -c 'set -e && export SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && command -v ibus-daemon && python3 -c "import xdist" && ls "$(rustc --print sysroot)/lib/rustlib" | grep -qx i686-pc-windows-msvc && python3 -m pytest -p no:cacheprovider tools/tests && (cd libsekka && cargo build && cargo build --release --bin sekka-dict-tool && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check && cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings) && cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -I"$SEKKA_PREFIX/include" libsekka/tests/c/header_check.c && (cd windows-sekka && cargo fmt --all --check && cargo clippy --locked --workspace --all-targets -- -D warnings && cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings && cargo clippy --locked -p sekka-imm-probe --bins --tests --target i686-pc-windows-msvc -- -D warnings && cargo test --locked --workspace) && (cd ibus-sekka && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked && sh bin/check_libsekka_tag.sh) && M="$(mktemp -d)" && git archive HEAD ibus-sekka | tar -x -C "$M" && (cd "$M/ibus-sekka" && cargo update --workspace && grep -qF "git+https://github.com/YuSabo90002/libsekka?tag=v0.19.1" Cargo.lock && cargo fmt --check && cargo clippy --locked --all-targets -- -D warnings && cargo build --release --locked && cargo test --locked) && rm -rf "$M" && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final) && (cd e2e-ibus && python3 -m pytest -p no:cacheprovider -n auto -rA)' && git diff --quiet d3b9f69faff0ac332d507f93cbd9749750553024 -- e2e .github/ci/e2e.sh fcitx5-sekka libsekka/src windows-sekka ":(exclude)windows-sekka/Cargo.lock"`
<!-- M031 の project Verify（archive/031-ibus-registration-sands-settings/plan/PLAN.md）の形を引き継ぎ、次を変えた。
     - 先頭で `git archive HEAD ibus-sekka` のサブツリーだけの木を作り、公開 flake（T004）を `nix build "path:$T/ibus-sekka"`
       で作り、その木の flake を `--override-input ibus-sekka` で差したルートの NixOS の構成（T004 の
       `ibus-sekka-engines-check` の toplevel と、手確認の仮想環境の vm の drvPath）を作る（SC4・E9）。モノレポの
       `libsekka/` の path には頼らない（公開 libsekka v0.19.1 を flake の入力で取る）。`.#ibus-sekka-dev` は T004 が消すので
       外した。
     - dev shell の中で、ミラーの木（`git archive HEAD ibus-sekka`、ルートの `.cargo/config.toml` の `[patch]` が無い）を
       `cargo update --workspace` の後に `--locked` で fmt・clippy・build・test する（SC2 の公開 CI と同じ手順、E5）。
       `sh bin/check_libsekka_tag.sh` で Cargo.toml・flake.nix・flake.lock の libsekka のタグの一致を見る。
     - 最後の `git diff --quiet` の base を M032 の base d3b9f69（M031 の取り込み、PR #66）にし、守る範囲を
       e2e/・`.github/ci/e2e.sh`・fcitx5-sekka/（アイコンは写すだけで fcitx5-sekka は変えない）・`libsekka/src`・
       windows-sekka/（`Cargo.lock` だけは除く）にした（N6、CHARTER veto）。`libsekka/Cargo.toml`・`Cargo.lock` と
       `windows-sekka/Cargo.lock` は、INTENT Corrections C1 の libsekka 0.19.1 の版上げ（T001）で変わる（C1: N6 の製品のコードの変更に当たらない）。
       `CLAUDE.md` と `.specify/memory/constitution.md` は C2 で T007 が直す（守る範囲に入れない）。
     - パッケージの deb・rpm のコンテナでの作成と入れた確かめは、このコマンドに入れない（docker とネットワークと
       数十分が要る）。T003 の Verify（`tools/ibus_packages.sh`）の記録と、公開 ibus-sekka の release の run
       （install-check のジョブ、T008 の Verify）が証拠。公開側の状態（SC1・SC2）は T008 の Verify（gh）の記録、
       ルート CI の緑（SC7）は `wip/m032-ci` の draft PR と milestone の PR の run、SC3 の手確認は作者の記録（T008）。
     - worktree の根から一般ユーザーで実行する。E2E は e2e/conftest.py と e2e-ibus/conftest.py の隔離ハーネスだけを通る。 -->

## Config

- max_review_cycles: 3
- wave_budget: none
- review_panel: off
- finding_skeptics: off

## Wave 1 — 前提を潰し、歩く骨組みを通す（公開の道具・libsekka 0.19.1・SIGTERM・ミラーの木のビルドとパッケージ・公開 flake）

Goal: SYNTHESIS「For the planner」の wave-1 blocker (1)〜(4) と、計画で見つけた前提の誤り（公開 libsekka v0.19.0 に、ibus-sekka が呼ぶ C ABI `sekka_keysym_from_ibus_key` が無い。INTENT Corrections C1 で libsekka 0.19.1 を出すと裁定済み）を潰し、歩く骨組み（ミラーの木 → `cargo update --workspace` → `--locked` のビルド → nFPM の deb・rpm → 新しいコンテナに入れて `/usr/libexec/ibus-engine-sekka`・component・辞書・アイコンが置かれ、ibus が component を読む）を通す。T001 が `tools/mirror.sh`・`tools/bump_version.py` を ibus-sekka に広げ（E12・E13）、その道具で libsekka を 0.19.1 に、ibus-sekka の git 依存のタグを `v0.19.1` にする（INTENT C1）。T001 の land の後、作者が libsekka 0.19.1 を公開する（下の「公開の順序」H1。LESSONS 016 の「既存の公開の経路を一度通す」もここで満たす）。H1 の後、T002（SIGTERM でユーザー辞書を保存して 0 で終わる、`unsafe` なし、E10・E11）と T003（ミラーの木の単独ビルド、パッケージ、コンテナでの入れた確かめ、アイコン、component の公開 URL、E7・E8）が並行に走り、T003 の land の後に T004（公開 flake・ルートの flake の入力・NixOS の構成・ルート CI の nix ジョブ、E9）が走る。層: T001 →（H1）→ T002 ∥ T003 → T004。否のとき: ミラーの木が v0.19.1 でも解けない・ビルドできないなら、T003 は NEEDS-ORCHESTRATOR で止まり、libsekka の公開の版（INTENT C1）を作り直す。Ubuntu 26.04 で ibus が component を読まない・`/usr/libexec` が通らないなら、T003 は止まり、INTENT の「両方 /usr/libexec」の裁定を利用者に問い直す（計画の前に ubuntu:26.04 のコンテナで ibus-anthy 1.5.18-2 が `/usr/libexec/ibus-engine-anthy`・`/usr/share/ibus/component/anthy.xml` を持つことを確かめてある）。公開 flake の libsekka の入力と `[patch]` の組み方が通らない、またはルートの flake の `path:./ibus-sekka` の入力が評価できないなら、T004 は止まり、別の組み方を利用者に諮る。SIGTERM と bus の終わりの並行（E11 の category は idempotency だが、シグナルと接続の終わりの競り合い）と公開物の形に触れ、wave 1 なので full。T004 の land の後、ルート CI を `wip/m032-ci` の draft PR で回し、run の結論を引いてから wave 1 の review を判定する（LESSONS 023・024、Dependency notes の「CI の証拠」）。
Review depth: full

## Wave 2 — 公開する中身（公開 CI・README と使い方の日英・公開の手順と Ubuntu の手確認の手順書）

Goal: 初回公開に出す中身と、作者の操作の手順をそろえる。T005 が公開側の `ci.yml`・`release.yml`・`nix.yml`・`release-notes.md` を書き（check-version が Cargo.toml と component の版とタグを照らす、パッケージ、新しいコンテナでの入れた確かめ、`SHA256SUMS`、Cachix、E3・E4・E5）、T006 が日英の README と `docs/usage.md`（fcitx5 版への参照を公開 URL に）・`docs/usage.en.md` と日英の組の検査（E1・E2、N1）を書く。T005 の land の後、T007 が `PUBLISHING.md` に ibus-sekka（表・初回公開・secret・タグの refspec・2回目以降・版の運用・`flake.lock` の作り直し）を足し、手順書に Ubuntu 26.04 の仮想環境の用意（イメージはリポジトリの外、共有フォルダでの受け渡し）・入れる前の設定・リリースの deb の入れ方と `SHA256SUMS` の確かめ・M029〜M031 の全行の打ち直しの表・外す手順・記録欄と作者の返答の形を足す（SC3 の手順、SC6 の PUBLISHING.md、LESSONS 025・029・030・031）。T007 は INTENT Corrections C2 により `CLAUDE.md` と `.specify/memory/constitution.md` の「ibus-sekka の公開ミラーは M032（で立ち上げる予定）」の4か所を直し、憲章を 6.6.1 にする（両ファイルは同じ wave のほかの task の files に無い）。層: T005 ∥ T006 → T007（T007 は T005 の Interface contract を写す）。README の N1（実デスクトップの入力メソッドの設定を壊す手順を書かない）と公開 CI の形と手順書の期待を見るので full。この wave の review が pass してから初回公開を行う（README・CI を review の前に公開しない）。wave 2 の land の後にもう一度 `wip/m032-ci` を回す。
Review depth: full

## Wave 3 — 初回公開とリリース v0.1.0、作者の Ubuntu 26.04 での手確認の記録

Goal: wave 2 の review の pass の後、作者が公開リポジトリ `YuSabo90002/ibus-sekka` を作り、secret `CACHIX_AUTH_TOKEN` を登録し、T007 の PUBLISHING.md のとおり初回公開（`git commit-tree HEAD:ibus-sekka`）→ 公開 ci・nix が `master` で緑 → `pub/ibus-sekka:refs/tags/v0.1.0` の push で release が deb・rpm・`SHA256SUMS` を載せる（H3）→ 作者が Ubuntu 26.04 の仮想環境でリリースの deb を入れて手順書の M032 の行を打ち、作者の返答の形で `wip/m032-ci` の draft PR のコメントに貼る（H4）。T008 が、公開側の GitHub のページ・CI・リリース（3つの surface のうち2つ）を gh で確かめ、作者の記録を手順書の M032 の表と記録欄にそのまま写し（3つ目の surface、E6）、`PUBLISHING.md` の「初回公開（済み）」に ibus-sekka を足す。あわせて INTENT C3（SC3 からアイコンの表示を外す）に手順書の `M032-IC-1` の期待と検査を合わせ、T002 で古くなった `e2e-ibus/` の2つの説明文（エンジンは SIGTERM を捕まえない）を直す（wave 1 の review の warning）。dispatch の前提: H3・H4 が済み、作者の記録と公開側の run の URL がオーケストレーターから brief に渡されていること。無ければ build は wave 3 の dispatch の前で止まり、作者に頼む（コーダーは作者の観察を作らない）。否の行や公開 CI の失敗はそのまま写し、Verify が落ちて final review が not-met として patch に回す。文書の記録と説明文だけの変更で、Verify が公開側の状態と記録の欄を確かめるので verify-only。
Review depth: verify-only

## Surface contract

<!-- INTENT の Surfaces は3つ。公開リポジトリの GitHub ページとリリースのページは、初回公開と `v0.1.0` のタグ（H3、作者の
     操作）で初めてできる。README（T006）・公開 CI（T005）・パッケージ（T003）はその中身で、surface を作る能力は公開そのもの
     （M028 と同じ形）。T008 が公開の後に2つの surface を gh で確かめる。テキストエディタの surface は、作者が Ubuntu 26.04 の
     仮想環境でリリースの deb を入れて手順書（T007 が書く M032 の表）を打つことでしか確かめられず、検証役はその環境に
     届かない（INTENT E6）。証拠は作者の記録（手順書の記録欄と PR のコメント）で、T008 がそれを写す。final reviewer は
     2つの公開の surface の walkthrough（ブラウザか gh）を自分で行え、テキストエディタの surface は記録で判定する。 -->

### 公開リポジトリ ibus-sekka の GitHub ページ — T008

Criteria: SC1
Entry: ブラウザで `https://github.com/YuSabo90002/ibus-sekka` を開く（または `gh api repos/YuSabo90002/ibus-sekka/readme`）。英語の README は同じページのファイル一覧の `README.en.md`
States: 空: 公開の前は 404（リポジトリが無い）か、作者が作った直後の空のリポジトリ（README も既定のブランチも無い）。読み込み中: GitHub が README を描くまでの一瞬（状態として待つものは無い）。誤り: `README.md` と `README.en.md` の節・表・コードブロックの数がずれている（E1）、`docs/usage.md` の fcitx5 版への参照がモノレポの相対パスで切れている（E2）、入れ方に `SHA256SUMS` の確かめ・NixOS の flake の入れ方が無い、入力ソースへの足し方・消し方が無い、ライセンスの節が GPL-3.0-or-later か辞書の GPL-2.0-or-later を欠く、`ibus-daemon --replace` や dconf・gsettings の直接の書き換えを案内している（N1）、根に `LICENSE`・`DICTIONARY` が無い（N2）、履歴に `ibus-sekka/` の外のファイル（`.project/`・`tools/`・ルートの `.cargo/config.toml`・`nix/`）がある（N3）。成功: 既定のブランチ `master` の根に日本語の `README.md` が描かれ、`README.en.md`・`LICENSE`・`DICTIONARY`・`Cargo.toml`・`flake.nix`・`.github/workflows/{ci,release,nix}.yml`・`docs/usage.md`・`docs/usage.en.md`・`docs/manual-check.md` があり、README に入れ方（リリースのページから deb か rpm と `SHA256SUMS` を取り `sha256sum -c` で確かめて入れる、NixOS では flake の `packages.x86_64-linux.default` を `i18n.inputMethod.ibus.engines` に足す）・入力ソースへの足し方（設定の画面で日本語の Sekka を足す）・消し方（入力ソースから外してパッケージを消す）・使い方の文書への案内・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれ、`README.en.md` が同じ節の並びと同じ表を持つ
Walkthrough:
1. `https://github.com/YuSabo90002/ibus-sekka` を開き、根のファイル一覧に `README.md`・`README.en.md`・`LICENSE`・`DICTIONARY`・`flake.nix` があり、描かれた README の節（入れ方・入力ソースへの足し方・消し方・使い方・ライセンス）を上から読み、SC1 の各項目があることを見る。
2. `README.en.md` と `docs/usage.en.md` を開き、節の並びと表の行数が日本語と同じで、`ibus-daemon --replace` や dconf・gsettings の書き換えの手順が日英のどちらにも無いことを見る（N1）。`docs/usage.md` の fcitx5 版へのリンクを押し、公開 `fcitx5-sekka` の `docs/usage.md` が開くことを見る（E2）。
3. コミットの一覧（`https://github.com/YuSabo90002/ibus-sekka/commits/master`）を開き、最初のコミットが親の無い初回の公開のコミットで、どのコミットの木にも `ibus-sekka/` の外のファイル（`.project/`・`tools/`・`.cargo/`・`nix/`）が無いことを見る（N3）。

### ibus-sekka のリリースのページ — T008

Criteria: SC2
Entry: ブラウザで `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0` を開く（または `gh release view v0.1.0 --repo YuSabo90002/ibus-sekka`）。Actions のページ `https://github.com/YuSabo90002/ibus-sekka/actions` で CI・Release・Nix の run を見る
States: 空: タグを push する前はリリースが無い（404）。読み込み中: タグの push の後、公開側の release の workflow（check-version → 3つのコンテナでパッケージ → 新しいコンテナで入れた確かめ → Release）が走っている間はリリースが無いか添付がそろっていない（Actions のページで進み具合が見える）。誤り: タグと `Cargo.toml` の版と component の `<version>` が1つでも違えば、release はビルドの前に落ちてリリースはできない（E3）。入れた確かめ（ファイルの配置・component の `<exec>`・`<icon>`・辞書の 0444）が落ちれば Release は作られない。添付が見つからなければ落ちる（`fail_on_unmatched_files`）。再実行しても Release も添付も重複しない（E4）。公開 CI がモノレポの `[patch]` に頼れば落ちる（E5）。成功: リリース `v0.1.0`（名前 `ibus-sekka v0.1.0`）に `ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb`・`ibus-sekka-0.1.0-1.fc44.x86_64.rpm`・`ibus-sekka-0.1.0-1.fc45.x86_64.rpm`・`SHA256SUMS` の4つがあり、本文は `.github/release-notes.md`。`master` の先頭の CI と Nix、タグ `v0.1.0` の Release の run がどれも緑
Walkthrough:
1. リリースのページを開き、4つの添付があることを見る。添付を取り、`sha256sum -c SHA256SUMS` が全部 OK になることを見る。
2. Actions のページで、タグ `v0.1.0` の Release の run が緑で、`install-check` の各コンテナ（ubuntu:26.04・fedora:44・fedora:45）で入れた確かめの段が通っていることを見る（SC3 の rpm の確かめ）。
3. `master` の先頭のコミットの CI（fmt・clippy・build・test、`cargo update --workspace` の後に `--locked`）と Nix（Cachix の `sekka` への push）の run が緑であることを見る。

### IBus が既定のデスクトップのテキストエディタ — T008

Criteria: SC3
Entry: 作者の Ubuntu 26.04 の仮想環境（手順書 `ibus-sekka/docs/manual-check.md` の「M032 の確かめ」の準備のとおり、リポジトリの外のディスクのイメージから起動）で、リリースのページから deb と `SHA256SUMS` を取って入れ、ログインし直してから、「設定 → キーボード → 入力ソース」で日本語の Sekka を足し、GNOME の「テキストエディター」の新しい文書を開く
States: 空: 新しい文書は空で、何も打たなければプリエディットも候補も無い。入力ソースの一覧は入れる前の設定（英語だけなど）。読み込み中: deb を入れた直後は ibus-daemon が component を読み直すまで（ログインし直すまで）一覧に Sekka が出ない。Sekka に切り替えた直後は、最初の打鍵までエンジンが起動しておらず、最初の打鍵がわずかに遅れて届く（失われない）。誤り: `sha256sum -c` が一致しない、`apt install` が依存で失敗する、入力ソースの一覧に Sekka が出ない、`Kanji` + Ctrl-J で漢字にならない、手順書の M029〜M031 の行のどれかが期待と違う（fcitx5 版と違う結果）、ログアウトや `ibus restart` の後に登録した語が消えている（SC5 の実の環境での現れ）。成功: deb の SHA-256 が `SHA256SUMS` と一致して入り、入力ソースの一覧に Sekka が出て足せ、テキストエディタで `Kanji` + Ctrl-J がその時の第1候補（漢字）になり、M029〜M031 の全行が期待どおりになる
Walkthrough:
1. 手順書の「M032 の確かめ」の準備どおりに Ubuntu 26.04 の仮想環境を起動し、「入れる前の設定（M032）」の2項を記録してから、仮想環境の中でリリースのページから deb と `SHA256SUMS` を取り、`sha256sum -c --ignore-missing SHA256SUMS` が OK になることを見て（行 `M032-PK-1`）、`sudo apt install ./ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb` で入れる（行 `M032-PK-2`）。
2. ログインし直し、「設定 → キーボード → 入力ソース → ＋」に Sekka が出て足せることを見る（行 `M032-IC-1`。アイコンの表示は見ない、INTENT C3）。
3. テキストエディターで、手順書の `M032-` を前に付けた M029〜M031 の全行（`M032-E9-1`〜`M032-M031-NT-1`）を表の順に打ち、期待どおりかを見る。
4. 各行の合否と備考と環境の項目を、手順書の「作者の返答の形」の欄のとおりに `wip/m032-ci` の draft PR のコメントに書く（T008 が手順書の記録欄に写す）。最後に「外す手順（M032）」で入力ソースを外し、パッケージを消し、仮想環境を止め、ディスクのイメージと ISO を消して、外す手順の各項を別々の欄に書く（N4）。

## Intent coverage

| Criterion | Task | Acceptance |
|-----------|------|------------|
| SC1 | T006 | AC1 |
| SC1 | T006 | AC2 |
| SC1 | T006 | AC3 |
| SC1 | T008 | AC1 |
| SC2 | T005 | AC1 |
| SC2 | T005 | AC2 |
| SC2 | T005 | AC3 |
| SC2 | T005 | AC4 |
| SC2 | T008 | AC2 |
| SC3 | T003 | AC1 |
| SC3 | T003 | AC2 |
| SC3 | T003 | AC3 |
| SC3 | T007 | AC1 |
| SC3 | T008 | AC3 |
| SC4 | T004 | AC1 |
| SC4 | T004 | AC2 |
| SC4 | T004 | AC3 |
| SC5 | T002 | AC1 |
| SC5 | T002 | AC2 |
| SC6 | T001 | AC1 |
| SC6 | T001 | AC2 |
| SC6 | T001 | AC3 |
| SC6 | T007 | AC2 |
| SC7 | T004 | AC4 |

## Held-out checks

| Edge | Task | Test |
|------|------|------|
| E1 | T006 | tools/tests/test_docs_pairs.py |
| E2 | T006 | tools/tests/test_ibus_usage.py |
| E3 | T005 | tools/tests/test_ibus_public_workflows.py |
| E4 | T005 | tools/tests/test_ibus_public_workflows.py |
| E5 | T005 | tools/tests/test_ibus_public_workflows.py |
| E6 | T008 | tools/tests/test_ibus_manual_check.py |
| E7 | T003 | tools/tests/test_ibus_packaging.py |
| E8 | T003 | tools/tests/test_ibus_packaging.py |
| E9 | T004 | tools/tests/test_ibus_flake.py |
| E10 | T002 | e2e-ibus/test_sigterm_save.py |
| E11 | T002 | ibus-sekka/src/shutdown.rs |
| E12 | T001 | tools/tests/test_bump_version.py |
| E13 | T001 | tools/tests/test_bump_version.py |

<!-- E7 は静的な形（nfpm.yaml の中身・パス・0444・依存）を test_ibus_packaging.py で縛り、実際にパッケージを作って新しい
     コンテナに入れた確かめは T003 の Verify（tools/ibus_packages.sh、docker）と、公開 release の install-check のジョブ
     （T005 が書き、T008 の Verify が run の緑を見る）が持つ。E13 の mirror.sh の分は tools/tests/test_mirror.py が縛る
     （T001 の Verify が両方を走らせる）。E11 は ibus-sekka/src/shutdown.rs の単体テスト（cargo test）。E6 は作者の記録が
     揃っていることを T008 が test_ibus_manual_check.py に足す検査で縛る。 -->

## Dependency notes

- T001 → T002（files）: T002 は T001 が書き換えた `ibus-sekka/Cargo.toml`（libsekka のタグ `v0.19.1`・`repository`・`homepage`）と `ibus-sekka/Cargo.lock`（`sekka` 0.19.1）に、シグナルを受ける crate の依存を足す。T002 の land では T001 の Verify も走る（T001 の Verify は自分が書き換えた行の有無と tools の検査だけを見るので、依存の追加で落ちない）。
- T001 → T003（data）: T003 のミラーの木の単独ビルドと `packaging/build-packages.sh` は、T001 の Interface contract の依存の行（`sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v0.19.1" }`）からタグを読み、公開 libsekka v0.19.1 を取る。
- H1（libsekka 0.19.1 の公開、前提の効果）→ T002・T003・T004: T001 の land の後、作者が下の H1 を済ませるまで、`cargo` は git の依存の元（公開 libsekka のタグ `v0.19.1`）を取れず、モノレポの `[patch]` があっても `--locked` の解決が落ちる（M023 T004・M028 P1 の記録）。オーケストレーターは `git ls-remote https://github.com/YuSabo90002/libsekka refs/tags/v0.19.1` が SHA を返し、公開 libsekka の `release.yml`・`nix.yml` の run（タグ `v0.19.1`）が緑になってから T002・T003 を dispatch する。
- T003 → T004（data）: 公開 flake は T003 の Interface contract の component の雛形（`@ENGINE_EXEC@`・`@ENGINE_ICON@`）・アイコン（`data/icons/ibus-sekka.svg`）・辞書の告知（`DICTIONARY`）・SKK-JISYO.L の固定（`packaging/build-packages.sh` の `SKKJISYO_COMMIT`・`SKKJISYO_SHA256`）と同じ置き場所（`share/ibus-sekka/icons/ibus-sekka.svg` など）を使う。
- T001 → T004（data）: 公開 flake の入力 `libsekka` のタグは T001 の Cargo.toml のタグ（`v0.19.1`）と同じで、T001 の `bump_version.py ibus-sekka --libsekka` が書き換える行の形（Interface contract）で書く。
- T003・T004 → T005（data）: release は T003 の `packaging/build-packages.sh <out-dir>` と `packaging/check-installed.sh <package>` を呼び、nix.yml は T004 の `bin/check_libsekka_tag.sh` と flake の出力の置き場所を確かめる。
- T003・T004 → T006（data）: README の入れ方は T003 のパッケージのファイル名と入る先、T004 の flake の出力と NixOS の書き方（Interface contract）を書く。
- T001・T003・T004・T005 → T007（data、T004 とは files）: PUBLISHING.md は T001 のリモート名・`bump_version.py ibus-sekka` の形、T004 の `flake.lock` と `bin/check_libsekka_tag.sh`、T005 の workflow の名前・トリガー・添付を書く。手順書は T003 の deb のファイル名と入る先、T004 が書き換えた `ibus-sekka/docs/manual-check.md` の準備の節の上に M032 の節を足す（T007 の land では T004 の Verify も走る。T004 の Verify は手順書の準備の package の行の有無だけを見る）。
- T005・T006・T007 → T008（data と files と前提の効果）: T008 の Verify は公開 README が T006 の `ibus-sekka/README.md`・`README.en.md` と1字も違わないこと、T005 の workflow の名前の run、T007 の手順書の M032 の表と記録欄（Interface contract）を見る。T008 は T007 の手順書と `PUBLISHING.md` を書き足すので、land では T004・T007 の Verify も走る（どちらも自分が足した節・行の有無だけを見て、合否の列と記録欄が埋まっても落ちないようにする。LESSONS 022）。加えて、wave 2 の review の pass の後の H3（初回公開・公開 CI の緑・タグ `v0.1.0` とリリース）と H4（作者の Ubuntu 26.04 での手確認と PR のコメント）が済んでいること（前提の効果）が要る。オーケストレーターは作者の記録（PR のコメントの URL を含む）と公開側の ci・nix・release の run の URL を T008 の brief に渡し、無いうちは T008 を dispatch しない。
- T002 と T003 は files が交わらない（T002 は `src/main.rs`・`src/shutdown.rs`・`Cargo.toml`・`Cargo.lock`・`e2e-ibus/test_sigterm_save.py`、T003 は `packaging/`・`data/`・`DICTIONARY`・`.gitignore`・`rust-toolchain.toml`・`e2e-ibus/conftest.py`・tools の2つ）ので並行に走る。T005 と T006 も交わらない。
- CI の証拠（SC7）: ガードが `gsd-path/M032` の push を止めるので（LESSONS 023）、ルート CI は使い捨てのブランチ `wip/m032-ci` から出す draft PR（`master` 向け）で回す。push には作者が push の許可の ref（`refs/gsd-path/authorizations/sekka-fcitx5/push/refs/heads/wip/m032-ci` をその時の HEAD の完全な SHA に）を作る（M029〜M031 と同じ）。(1) wave 1 の land の後に回し、全ジョブ（ibus-sekka・e2e-ibus・nix・tools-tests を含む）の結論と run の id を STATE の Log に残す。wave 1 の review は run の結論を引いてから判定する（LESSONS 024）。(2) wave 2 の land の後にもう一度回す。(3) milestone の PR（ship で作る）の run が最終の証拠。
- 手確認の記録（SC3、E6）: H4 で作者が手順書の「作者の返答の形」（行ごとの合否と備考、日付・Ubuntu と IBus と GNOME の版・リリースの URL・deb のファイル名と `sha256sum -c` の結果・入れる前の2項・外す手順の4項を別々の欄）のとおりに `wip/m032-ci` の draft PR のコメントに貼る（LESSONS 030）。ホストと仮想環境の受け渡しは手順書の共有フォルダ（リポジトリの外）を使う（LESSONS 031）。ship で milestone の PR を作ったら、同じ表をそのコメントにも貼る。
- コーダーの作法（INTENT Constraints「build」、LESSONS 030）: どの task のコーダーもコミットせず（land が作る）、試しのファイルを作業ツリーに残さない（作ったら Verify の前に自分で消す。一時のファイルは `/tmp` か scratchpad に置く）。公開リモート・origin へ push しない（公開は作者の操作）。
- final review の brief（LESSONS 031）: final reviewer は gap の写しを sidecar に置かない（検査は本体の gap を読む形で回す。置くなら終える前に自分で消す）。
- build の直し（2026-12-24、INTENT C3）: 変えたのは T008 の契約（IC-1 の期待、`e2e-ibus/` の2つの説明文、Verify の表の行の形）と、この PLAN.md の wave 3・テキストエディタの surface だけ。land 済みの T001〜T007 は変えない。T008 の Verify は、T007 が表の id を backtick なしで書いたのに backtick 付きの行を探していて必ず落ちるので直した。アイコンの SVG の修正は sekka-workspace の #68・#69 で次の版に回す。wave 1 と wave 2 は INTENT が変わったので、build の再開の後に review をやり直す（コードは変わらない）。
- DOCS-AUDIT の取り込み: キューは空（inspect の 174 件はすべて verified、新しい裁定なし）。

## 公開の順序（H1〜H5、人の操作と作者の承認の上での操作）

INTENT Constraints「公開の順と人の操作」と PUBLISHING.md「公開の順序とタグ」に合わせ、次の順で行う。agent の task にはしない（SYNTHESIS「人の操作」、M028 と同じ）。どの push も作者がその場で承認してから行う。

- **INTENT C1（裁定済み、2026-12-22）**: libsekka 0.19.1 を出す。T001 で版を上げ、H1 で作者が公開する。
- **H1（T001 の land の後、T002・T003 の dispatch の前）libsekka 0.19.1**: bound branch の primary worktree の HEAD（T001 の land の後）で、PUBLISHING.md の「2回目以降」のとおり `./tools/mirror.sh libsekka` → `git log --format='%h %an %aI %s' pub/libsekka` で再生されるコミット（M029 T002 の `sekka_keysym_from_ibus_key`・M029 T007 の文書・T001 の版上げ）を確かめる → `./tools/mirror.sh libsekka --push`（メッセージはモノレポの日本語のまま。差し替えたいものだけ `--messages`）→ `git push libsekka-public pub/libsekka:refs/tags/v0.19.1`（ローカルにタグを作らない）→ 公開 libsekka の `nix.yml`・`release.yml` の run（タグ `v0.19.1`）が緑。`mirror/libsekka` は未出荷の bound branch のコミットを指すので、origin への push は H5 まで待つ。fcitx5-sekka・windows-sekka は出さない（INTENT Scope: out）。
- **H2（wave 1 と wave 2 の land の後）**: 作者が push の許可の ref を作り、`wip/m032-ci` を push して draft PR で CI を回す（Dependency notes の「CI の証拠」）。
- **H3（wave 2 の review の pass の後）初回公開とリリース**: T007 が書いた PUBLISHING.md の「ibus-sekka の初回公開」のとおり、作者が (1) GitHub に空の public リポジトリ `YuSabo90002/ibus-sekka` を作る（README・LICENSE・.gitignore を足さない）、(2) Cachix の token を `gh secret set CACHIX_AUTH_TOKEN --repo YuSabo90002/ibus-sekka` で登録する（値は標準入力、どこにも書かない）、(3) `git remote add ibus-sekka-public https://github.com/YuSabo90002/ibus-sekka.git`（fetch は `--no-tags`）、(4) bound branch の HEAD で `git commit-tree HEAD:ibus-sekka` の親なしの初回の commit を作り `pub/ibus-sekka` にして `git push ibus-sekka-public pub/ibus-sekka:refs/heads/master`、`git tag mirror/ibus-sekka HEAD`（ローカルだけ）、(5) 公開側の CI と Nix の run が `master` で緑になってから `git push ibus-sekka-public pub/ibus-sekka:refs/tags/v0.1.0`（モノレポにはローカルタグ `v0.1.0` があるので、`git push ibus-sekka-public v0.1.0` や `--tags` は使わない）、(6) Release の run が緑で、リリース `v0.1.0` に deb・rpm 2つ・`SHA256SUMS` が載る。`git subtree split --onto` は使わない（N3）。公開 CI が赤なら、直す task（build-repair）を land し、`tools/mirror.sh ibus-sekka --push` で載せ直して緑になってからタグを付ける（公開したタグを付け替えない）。
- **H4（H3 の後、wave 3 の dispatch の前）作者の手確認**: 作者が T007 の手順書の「M032 の確かめ」で Ubuntu 26.04 の仮想環境を用意し、リリースのページから deb を入れて全行を打ち、作者の返答の形で `wip/m032-ci` の draft PR のコメントに貼る。T008 が写す。
- **H5（ship の取り込みの後、milestone の外）**: `master` で `tools/mirror.sh ibus-sekka --push`（初回公開の後に ibus-sekka を触ったコミット、T008 の手順書の記録など）→ `git push -f origin mirror/libsekka mirror/ibus-sekka`。成功基準に入らない。T007 が PUBLISHING.md の ibus-sekka の節に書く。

## 決めたこと（planner）

- **公開 libsekka v0.19.0 では ibus-sekka は単独でビルドできない（INTENT C1 の根拠）**: 公開 libsekka の `v0.19.0`（f20ec80、`pub/libsekka` の先頭）の `src/capi.rs` には `sekka_keysym_from_windows_key` はあるが `sekka_keysym_from_ibus_key` が無い（`git show f20ec80:src/capi.rs`）。この関数は M029 T002（027fd1e、2026-12-19）でモノレポの `libsekka/` に足され、`git log mirror/libsekka..HEAD -- libsekka` の2コミット（027fd1e・e68cace）として未公開で、`ibus-sekka/src/sekka_ffi.rs:38` が呼ぶ。モノレポでは `[patch]` で手元の libsekka を使うので気づかれなかった。SYNTHESIS の wave-1 blocker (1) はこのままでは必ず落ちる。そこで、libsekka をパッチ版 0.19.1（関数を足すだけ、SONAME `libsekka.so.0.19` は変わらない）として先に公開し、ibus-sekka をそのタグに依存させる案を採る。利用者の裁定 INTENT Corrections C1（2026-12-22）が、Constraints の「libsekka v0.19.0 は公開済みで、ibus-sekka はそのタグに git で依存する」「libsekka・fcitx5-sekka・windows-sekka の版も変えない」を、libsekka を 0.19.1 に上げて公開し ibus-sekka を `v0.19.1` に依存させる、に改めた（fcitx5-sekka・windows-sekka の版は変えない）。
- **版上げの順**: INTENT C1 の libsekka 0.19.1 の版上げは、公開の前提なので機能の milestone の最後でなく最初の task（T001）で行う（CLAUDE.md「版上げは機能の milestone の最後の task」の例外。C1 の裁定に含まれる）。ibus-sekka の版は 0.1.0 のまま、fcitx5-sekka・windows-sekka の版も変えない。`bump_version.py libsekka` は既存の振る舞いどおり `windows-sekka/Cargo.lock` の `sekka` の項も書き換える（ルート CI の windows-sekka の `--locked` のため。C1 により版の行だけの変更で N6 の製品のコードの変更に当たらない）。fcitx5-sekka の `GITHUB_ACTION_BUILD_SEKKA_VERSION` は 0.19.0 のまま（下限なので 0.19.1 も満たす）。
- **Ubuntu 26.04 の ibus のエンジンの配置（blocker (3) の前確認）**: 2026-12-22 に `docker.io/library/ubuntu:26.04`（resolute）で `apt-get download ibus-anthy ibus-mozc ibus` を `dpkg -c` で見た: ibus-anthy 1.5.18-2 は `/usr/libexec/ibus-engine-anthy`・`/usr/share/ibus/component/anthy.xml`・`/usr/share/icons/hicolor/scalable/apps/ibus-anthy.svg`、ibus 1.5.34~rc2-1ubuntu0.1 の自身のヘルパーも `/usr/libexec/`。ibus-mozc は `/usr/lib/ibus-mozc/ibus-engine-mozc`。INTENT の「両方 /usr/libexec」の裁定は Ubuntu 26.04 の実例と合う。ibus が component を読むことの確かめは T003 がコンテナの中で `ibus write-cache` と `ibus read-cache`（daemon なしで component を読む）で行う。
- **手元のコンテナは docker**: この host の rootless podman は `/etc/subuid` が無く、ubuntu:26.04 で `apt-get update` が「Method http has died unexpectedly」で落ちた（apt の sandbox の利用者を切り替えられない）。docker（root の daemon）では fedora:44 が動いた。T003 の `tools/ibus_packages.sh` は `SEKKA_CONTAINER_ENGINE`（既定は docker、無ければ podman）で選び、Verify は docker で走らせる。
- **アイコンの置き場所**: `/usr/share/ibus-sekka/icons/ibus-sekka.svg`（Nix では `$out/share/ibus-sekka/icons/ibus-sekka.svg`）。component の `<engine>` に `<icon>` を絶対パスで書く。SVG は `fcitx5-sekka/data/icons/fcitx-sekka.svg` と1バイトも違わない写しを `ibus-sekka/data/icons/ibus-sekka.svg` に置く（fcitx5-sekka は変えない）。
- **辞書の告知は根の `DICTIONARY`**: windows-sekka と同じく公開リポジトリの根に置き（N2）、パッケージと flake は同じファイルを `/usr/share/doc/ibus-sekka/DICTIONARY`（Nix は `$out/share/doc/ibus-sekka/DICTIONARY`）に入れる。SKK-JISYO.L の commit と SHA256 は `ibus-sekka/packaging/build-packages.sh` と `ibus-sekka/flake.nix` に写し、`fcitx5-sekka/cmake/FetchSkkJisyo.cmake` との一致を tools の検査で縛る（ミラーの木に FetchSkkJisyo.cmake は無い）。
- **公開 flake の cargoLock の解き方（blocker (2) の主案）**: `ibus-sekka/Cargo.lock` の `sekka` は path の項（source なし）のまま1つ。公開 flake は入力 `libsekka`（`github:YuSabo90002/libsekka/v0.19.1`、fcitx5-sekka と同じ形）の源の木を `[patch."https://github.com/YuSabo90002/libsekka"] sekka = { path = <入力の源> }` で差し込み、`cargoLock.lockFile = ./Cargo.lock` の vendoring は path の項を取りに行かない（dev.nix が `[patch]` で通した形を、ルートの `.cargo/config.toml` の代わりにビルドの中で書く）。`sekka-dict-tool` は入力の `packages.default` の `bin/sekka-dict-tool`。`outputHashes` は path の項には使えないので採らない。`ibus-sekka/flake.lock` はコミットする（libsekka v0.19.1 は H1 で公開済み）。タグの一致は `ibus-sekka/bin/check_libsekka_tag.sh`（fcitx5-sekka と同じ役目）が見る。
- **ルートの flake と NixOS の構成**: ルートの flake は入力 `ibus-sekka`（`path:./ibus-sekka`）を持ち、手確認の仮想環境 `nixosConfigurations.ibus-sekka-manual-check` と、CI 用の小さな構成 `nixosConfigurations.ibus-sekka-engines-check`（`boot.isContainer = true`、`i18n.inputMethod` を ibus にして engines に公開 flake のパッケージ）の両方に、その入力の `packages.x86_64-linux.default` を渡す。ルート CI の nix ジョブはサブツリーだけの木を `--override-input ibus-sekka "path:$tree/ibus-sekka"` で差して toplevel を作る（E9。GNOME の閉包を CI で取らないため、toplevel は小さな構成で作り、手確認の仮想環境は drvPath の評価だけ）。`nix/ibus-sekka-dev.nix` と `packages.ibus-sekka-dev` は使われなくなるので消す（憲章「デッドコード」）。
- **初回の公開のコミットのメッセージ**: 2026-12-14 からの方針（公開のメッセージはモノレポの日本語のまま）に合わせ日本語にする。文は T007 が PUBLISHING.md に書く（例 `初回の公開: ibus-sekka 0.1.0`）。
- **`CLAUDE.md` と憲章の古い文は T007 が直す（INTENT C2）**: 「ibus-sekka の公開ミラーは M032（で立ち上げる予定）」の4か所（`CLAUDE.md` の構成の表の ibus-sekka の行、憲章の基本方針の括弧書き・ibus-sekka の箇条・プロジェクト構成の木）を「公開ミラー `YuSabo90002/ibus-sekka` で公開している（M032 で立ち上げた）」の趣旨に直し、憲章は表現の修正なので PATCH で `**Version**: 6.6.1`、`**Last Amended**` を直した日にする。ほかの文は変えない。M028 で windows-sekka について同じ文を直した前例どおりで、承認は milestone の PR で取る。両ファイルは wave 2 の T007 だけが持ち、同じ wave のほかの task の files に無い。
- **fcitx5-sekka の次の公開の注意（範囲外）**: `fcitx5-sekka/test/frontend_abi_test.cpp` は `sekka_keysym_from_ibus_key` を試すので、次に fcitx5-sekka を公開するときは依存の下限を 0.19.1 以上にする必要がある。M032 では fcitx5-sekka を変えない・出さない（INTENT Scope: out）。

## 利用者の判断が要る点

1. H1: libsekka 0.19.1 の公開（再生されるコミットとメッセージの確かめ、タグの push）を承認してほしい。
2. H2: 各 wave の land の後、`wip/m032-ci` の push の許可の ref を作ってほしい。
3. H3: 空の public リポジトリ `YuSabo90002/ibus-sekka` の作成、secret `CACHIX_AUTH_TOKEN` の登録、初回公開とタグ `v0.1.0` の push を承認してほしい。
4. H4: Ubuntu 26.04 の仮想環境でリリースの deb を入れて手順書の M032 の行を打ち、作者の返答の形で PR のコメントに貼ってほしい。
5. H5（ship の後）: `master` での ibus-sekka の2回目の公開と `mirror/libsekka`・`mirror/ibus-sekka` の origin への push。
