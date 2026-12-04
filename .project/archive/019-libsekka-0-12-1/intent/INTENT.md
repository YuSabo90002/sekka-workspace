# Intent — fcitx5-sekka M019

Lane: quick   <!-- 1 wave・最大2 task に収まる: libsekka の版上げ（libsekka/Cargo.toml・Cargo.lock）と PUBLISHING.md の「PR の取り込み」の節。ファイルは重ならず、wave をまたぐ統合リスクも RESEARCH・NEEDS-USER の未決も無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない。0.12.1 が利用者に届くのは ship・merge の後の手作業の公開の時で、この milestone の成果物は版の文字列と文書までである。 -->

## Summary

M018 のロック待ちの修正（ユーザー辞書を開くときに sled のロックが外れるのを上限つきで待つ）は、モノレポと公開 libsekka の master（`8546562`）にはあるが、公開 libsekka の `v0.12.0` タグ（`e6c8133`）とその Release、`fcitx5-sekka/flake.lock` が固定する libsekka には入っていない。M019 は libsekka の版を 0.12.1 に上げ、merge の後に libsekka `v0.12.1` として手作業で公開できる状態にする。SONAME は `libsekka.so.0.12` のままで、fcitx5-sekka の .deb・.rpm は libsekka に `>= 0.12.0` で依存するので、.deb・.rpm の利用者は libsekka 0.12.1 だけで修正を受け取れる。fcitx5-sekka は変えず、fcitx5-sekka の 0.12.1（CMake・metainfo・下限・`flake.nix`・`flake.lock`）は libsekka `v0.12.1` の公開の後の次の milestone（M020）で行う。あわせて、PR #18 が CI の完了の前に merge された件（DOCS-AUDIT #41）を受け、`PUBLISHING.md` に「checks の完了を待ってから merge する」手順を書く。

## Problem

- 配布中の 0.12.0（公開 libsekka の `v0.12.0` タグ・Release の .deb・.rpm、`fcitx5-sekka/flake.lock` の libsekka）にロック待ちの修正が無い。設定を保存すると fcitx5-sekka はユーザー辞書を閉じてすぐ開き直す（`fcitx5-sekka/src/sekka.cpp:623-624`）ので、ロックが残るとユーザー辞書の読み込みに失敗しうる（実機での発生は未確認、evidence-codebase.md）。
- 同じ「0.12.0」に、修正あり（モノレポ・公開 master）と修正なし（公開タグ・Release）の2つの中身がある。
- `fcitx5-sekka/bin/check_libsekka_tag.sh` は fcitx5-sekka の版と `flake.nix`・`flake.lock` の libsekka のタグの一致を求める。`flake.lock` は公開済みのタグでしか作れないので、fcitx5-sekka の版上げは libsekka `v0.12.1` の公開の後でないとできない。
- 憲章は「CIパイプラインはマージ前に通過しなければならない（MUST）」と定めるが、PR #18 は CI の実行が作られる約9分前に merge された（DOCS-AUDIT #41）。`master` は保護されておらず、private のままでは rulesets も使えないので、仕組みで強制できない。merge の手順はどの文書にも書かれていない。

## Users

開発者本人（単独。PR の merge と公開を手作業で行う）と、公開 libsekka の利用者（.deb・.rpm・Nix・ソースからのビルド）。

## Success criteria

1. libsekka の版が 0.12.1 になる: `libsekka/Cargo.toml` の `[package]` の `version = "0.12.1"`、`libsekka/Cargo.lock` の `name = "sekka"` の項の `version = "0.12.1"`。`Cargo.lock` の変化はこの1行だけ。開発環境で `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` の後、`pkg-config --modversion sekka` が `0.12.1` を返し、`$SEKKA_PREFIX/lib/libsekka.so.0.12.1` があって、その SONAME が `libsekka.so.0.12` である（0.12.0 と同じ。0.13 ではない）。`nix build ./libsekka` の出力にも `lib/libsekka.so.0.12.1` と `lib/libsekka.so.0.12` がある。
2. fcitx5-sekka は変わらない: `git diff <M019 の base> <レビュー対象 HEAD> -- fcitx5-sekka` が空で、`fcitx5-sekka/CMakeLists.txt` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules(… sekka>=0.12.0)`、`fcitx5-sekka/flake.nix` の `v0.12.0`、`fcitx5-sekka/flake.lock`（libsekka `v0.12.0`＝`e6c8133`）はそのまま。0.12.1 で cinstall した libsekka に対して fcitx5-sekka の cmake（`sekka>=0.12.0` を満たす）・ビルド・install・ctest が通り、install した `sekka.so` の `NEEDED` に `libsekka.so.0.12` がある。`fcitx5-sekka` の根で `sh bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link` と、lock のとおりの `nix build ./fcitx5-sekka --no-link` がどちらも成功する。
3. `PUBLISHING.md` の「### 公開の順序とタグ」より前に、PR の取り込みの節が1つ増え、次を書く: (i) ship が作った PR は、`gh pr checks <PR> --watch` などで checks の完了を待ち、すべて成功してから merge する。(ii) checks がまだ1つも出ていない（CI の実行が作られていない）ときも待つ。checks が無いことを「通過」とみなさない（PR #18 はこの状態で merge された）。(iii) 取り込みは merge commit か rebase merge で行う（GSD Path の pull-request モードの条件）。(iv) 例外は、PR に文書化されたメンテナの明示的な承認があるときだけ（憲章の文言）。`master` が保護されておらず必須チェックで強制できないことも1文で書く。`PUBLISHING.md` のほかの行は変わらない。
4. 差分は `libsekka/Cargo.toml`・`libsekka/Cargo.lock`・`PUBLISHING.md` と `.project/` だけ。`libsekka/src/` は変わらず、`libsekka/src/dictionary/user_dict.rs` に `LOCK_WAIT_LIMIT` がある（修正が 0.12.1 に入る）。C ABI・変換の挙動は変わらない。project Verify（M018 と同じコマンド: flake のビルド・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版はちょうど 0.12.1（パッチ）。SONAME は major.minor の `libsekka.so.0.12` のままで、0.13 にしない |
| E2 | SC1 | adjacency | criterion SC1 | `Cargo.lock` は `sekka` の版の1行だけ変わる。依存の版を動かさない |
| E3 | SC2 | boundary | criterion SC2 | fcitx5-sekka の下限 `sekka>=0.12.0` は 0.12.1 で満たされ、下限は上げない |
| E4 | SC2 | adjacency | criterion SC2 | `fcitx5-sekka/flake.lock` は `v0.12.0` を指したまま。M019 では作り直さない（`v0.12.1` は公開前で lock できない） |
| E5 | SC3 | ordering | criterion SC3 | 新しい節は「### 公開の順序とタグ」より前（merge の後に公開するので） |
| E6 | SC3 | empty | criterion SC3 | checks がまだ1つも無いときは待つ。checks が無いことを通過とみなさない |
| E7 | SC4 | none | dismissed | 差分のファイルの集合とコマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | milestone の中で公開リポジトリへ push・タグを付けること、公開済みの `v0.12.0` のタグ・Release を変えること、origin の `mirror/*` を動かすこと、Cachix のトークンの値をどこかに書くこと | judgment | task の記録・コマンド・差分に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンが無いか |
| N2 | SC2 | fcitx5-sekka の版・下限・`flake.nix`・`flake.lock` を変えること | criterion SC2 | |
| N3 | SC3 | CI の完了を待たない merge・auto-merge を手順として許すこと、ブランチ保護や GitHub の設定をこの milestone で変えること | judgment | 新しい節が待たない merge や auto-merge を勧めていないか。task の記録に `gh api` での保護・設定の変更が無いか |
| N4 | SC4 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

裁定: 目的と #41 は「1. (a) 2. (a)」（2026-12-04。1: 修正入りの版を出す、2: #41 は fix-doc）。範囲と書く場所は「1. (a) 2. (a)」（2026-12-05。1: M019 は libsekka だけ 0.12.1、fcitx5-sekka の 0.12.1 は libsekka `v0.12.1` の公開の後の M020、2: merge の手順は `PUBLISHING.md`）。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-05）。

## Scope: in

- `libsekka/Cargo.toml`・`libsekka/Cargo.lock`: libsekka の版を 0.12.1 に（SC1）。
- `PUBLISHING.md`: PR の取り込みの節（SC3、DOCS-AUDIT #41 の fix-doc）。

## Scope: out (vetoes)

- fcitx5-sekka の 0.12.1（`CMakeLists.txt` の版・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・下限、metainfo の `<release>`、`flake.nix`・`flake.lock`）— 「1. (a)」（2026-12-05）。libsekka `v0.12.1` の公開の後、次の milestone（M020）で行う。
- `check_libsekka_tag.sh` の「版＝タグ」の規則を緩めること — 「1. (a)」を選び (b) を退けた。
- 公開（libsekka の公開 master への push と `v0.12.1` のタグ、origin の `mirror/*` の push、GitHub Release）— ship と merge の後の手作業。公開済みの `v0.12.0` のタグと Release は変えない。
- `CLAUDE.md` への merge 手順の記載 — 「2. (a)」（2026-12-05、`PUBLISHING.md` に書く）。
- ブランチ保護・rulesets・リポジトリの公開設定の変更。
- `libsekka/src/`・C ABI・変換の挙動の変更、sled の版上げ。
- 憲章 IV の 5ms・1ms を測る計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- issue #2「Windows版」・fcitx5-sekka issue #4（変換した後のヒント）。
- 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方・M016 の flake・パッケージ・CI・M018 のロック待ちを壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI の checks がすべて完了・成功してから merge する（憲章、#41）。
- Cachix のトークンの値はどこにも書かない（M016 N1）。
- Project verify は M018 と同じコマンド（`.project/archive/018-release-prep-0-12-0/plan/PLAN.md`）。deb/rpm のコンテナのビルド（`.github/ci/packages.sh`）は Project verify に入れない。

## Current state (brownfield only)

- **What exists**: `2cfa07c`（M018 取り込み後）。版は libsekka・fcitx5-sekka とも 0.12.0、SONAME `libsekka.so.0.12`。公開 libsekka は master `8546562`（ロック待ちの修正を含む）・`v0.12.0`＝`e6c8133`（含まない）、公開 fcitx5-sekka は master と `v0.12.0` が `7e15d6e`。`fcitx5-sekka/flake.lock` は libsekka `v0.12.0`（`e6c8133`）を固定。fcitx5-sekka の nFPM は libsekka に `>= ${SEKKA_LIB_VERSION}`（0.12.0）で依存し、libsekka を同梱しない。project Verify は `2cfa07c` で通る（E2E 366 passed、ctest 120/120、cargo test 失敗 0）。Cachix への push は動いている（evidence-codebase.md・DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方、ユーザー辞書の開き方（M018 のロック待ちを含む）、C ABI、M016 の flake・パッケージ・公開 CI、公開ミラーの手順。
- **Doc-vs-code rulings**: #9・#10 → accept-drift（M011）。#39 → accept-drift（M018、次の公開で確かめるまで）。#41（PR #18 が CI の完了の前に merge された）→ fix-doc（「1. (a) 2. (a)」の「2. (a)」、2026-12-04、M019 define。書く場所は「1. (a) 2. (a)」の「2. (a)」、2026-12-05: `PUBLISHING.md`）。#18・#21・#23〜#38・#40 は M018 と 0.12.0 の公開で verified になった。User rulings の #31〜#36・#40 の Planned は `no` のままだが、M018 の T002・T001 で扱われた（plan で整理する）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 0.12.1 の公開から M020 の公開までの間、Nix で fcitx5-sekka の flake を使う利用者には修正が届かない（`flake.lock` が libsekka `v0.12.0` を固定）。`--override-input libsekka github:YuSabo90002/libsekka/v0.12.1` で回避はできる。
- `PUBLISHING.md` の公開の手順は libsekka と fcitx5-sekka を同じ版で出す前提で書かれている。0.12.1 は libsekka だけを出すので、手順 2 の後の `flake.lock` の作り直しと手順 3〜4（fcitx5-sekka）は今回は行わない（fcitx5-sekka のサブツリーに公開するコミットが無い）。
- `release.yml` の同じタグでの再実行（#39）は 0.12.1 の公開でも確かめる機会があるが、この milestone では確かめない。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
