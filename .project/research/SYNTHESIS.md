# Synthesis — ibus-packaging-and-publish (M032)

<!-- Milestone mode (Lane: milestone). ROADMAP.md の M032 に Open questions が無いので research・decide は
     走らせず、program の .project/SYNTHESIS.md の決定と CHARTER・ROADMAP・INTENT・evidence-codebase.md から
     Settled だけを写した。 -->

## Settled

- 置き場所と公開 — モノレポの第4のサブツリー `ibus-sekka/`、公開ミラー `ibus-sekka` を `tools/mirror.sh` の流れに載せる（CHARTER Constraints「IBus 版の置き場所」、ROADMAP M032 Scope: in）
- libsekka への依存の張り方 — `ibus-sekka/Cargo.toml` は `sekka` を公開 `YuSabo90002/libsekka` のタグへの git 依存で書き、モノレポではルートの `.cargo/config.toml` の `[patch]` で `libsekka/` の path に差し替える（変えない）。公開ミラーは公開タグの libsekka で単独にビルドする。公開 v0.19.0 には ibus-sekka が呼ぶ `sekka_keysym_from_ibus_key` が無いので、タグは `v0.19.1`（INTENT C1）（program SYNTHESIS「libsekka への依存の張り方」、evidence-codebase.md § Map「Stack」）
- `Cargo.lock` — `ibus-sekka/Cargo.lock` は1つのまま（モノレポの path の項）。公開側の ci と release は最初に `cargo update --workspace` で解き直し、その後を `--locked` で走らせる（windows-sekka と同じ）。公開 flake はモノレポの path の項に頼らない（INTENT E5、evidence-codebase.md § ibus-sekka/Cargo.lock の sekka は path の項）
- 公開ミラー・版上げ・リリースの広げ方 — `tools/mirror.sh` の case に `ibus-sekka) remote=ibus-sekka-public ;;`、`PUBLISHING.md` に初回公開（公開リポジトリの作成は作者、`git commit-tree HEAD:ibus-sekka` の initial commit、`pub/ibus-sekka`・`mirror/ibus-sekka`、secret `CACHIX_AUTH_TOKEN`）、`tools/bump_version.py` に `ibus-sekka [版] [--libsekka 版]`（`Cargo.toml` と `data/sekka.xml.in` の版、`--libsekka` で git 依存のタグ）と、libsekka の枝での `ibus-sekka/Cargo.lock` の書き換え、`tools/tests/` の検査（program SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」、INTENT SC6・E12・E13、版上げの道具の裁定）
- パッケージ — fcitx5-sekka の型（`release.yml` の check-version → `ubuntu:26.04`・`fedora:44`・`fedora:45` のコンテナで nFPM → `SHA256SUMS` と `softprops/action-gh-release@v3`、同じタグの `concurrency`）に倣う。実行ファイルは両方 `/usr/libexec/ibus-engine-sekka`、component は `/usr/share/ibus/component/sekka.xml`（`<exec>`・`<icon>` は絶対パス）、マスター辞書は ibus-sekka 自身のパッケージの `/usr/share/ibus-sekka/master-dict.db`（0444、公開 libsekka のタグの `sekka-dict-tool` で作る）、`LICENSE` と辞書の告知は `/usr/share/doc/ibus-sekka/`。libsekka・fcitx5-sekka のパッケージに依存しない（INTENT Scope: in・E7・実行ファイルの場所と辞書の裁定、evidence-codebase.md § fcitx5-sekka の配布の型）
- Nix — 公開 `ibus-sekka/flake.nix` の `packages.default` を NixOS の `i18n.inputMethod.ibus.engines` で入れられる形（`meta.isIbusEngine`）にし、公開の nix.yml で Cachix の `sekka` に push（PR では push しない）。ルート CI の nix ジョブはサブツリーだけの木で flake と、engines に足した NixOS の構成を作る。手確認の仮想環境は公開 flake のパッケージで入れる形にする（INTENT SC4・E9・Cachix の裁定、evidence-codebase.md § ルート CI の nix ジョブ）
- アイコン — fcitx5-sekka と同じ絵の SVG を ibus-sekka に置き、パッケージで入れ、component の `<icon>` に絶対パスを書く（INTENT アイコンの裁定）。表示の確かめは SC3 に含めず、SVG の修正は次の版（INTENT C3、#68・#69）
- SIGTERM — エンジンが SIGTERM（と SIGINT）を受けたらユーザー辞書を保存して閉じて終わる。`unsafe` を足さない手段で受ける（憲章 I の ibus-sekka の規定）。回帰の E2E を足す（INTENT SC5・E10・E11・N5）
- 文書 — README（日英）、`docs/usage.md` の fcitx5 版への参照を公開 URL に、`docs/usage.en.md` を足し、`docs/manual-check.md` は日本語だけ（`JA_ONLY`）。`tools/tests/test_docs_pairs.py` の `SUBTREES` に ibus-sekka を足す（INTENT 文書の裁定・E1・E2）
- 版 — ibus-sekka の初版は今の 0.1.0（タグ `v0.1.0`）。libsekka は 0.19.1（パッチ版、SONAME は変わらない）に上げて wave 1 の途中で作者が公開し、ibus-sekka は `v0.19.1` に依存する。fcitx5-sekka・windows-sekka の版は変えない（INTENT 初版の版の裁定・C1、CHARTER Constraints「版と公開」、PUBLISHING.md「版の運用」）
- 文の更新 — CLAUDE.md と憲章の「ibus-sekka の公開ミラーは M032 で立ち上げる予定」を公開済みの文に直す。憲章は PATCH（6.6.0 → 6.6.1）、承認は milestone の PR（INTENT C2、M028 の前例）
- 手確認 — 作者が Ubuntu 26.04 の仮想環境でリリースの deb を入れ、手順書の全項目を打つ。rpm は公開 CI の Fedora のコンテナでの入れた確かめだけ（INTENT 手確認の裁定・SC3・E6）
- 人の操作 — 公開リポジトリの作成・初回の push・push の許可の ref・secret の登録・`v0.1.0` のタグ・PR のマージ・仮想環境での確かめは作者が行う。agent の task にはせず、build の途中で作者に頼む（program SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」、INTENT Constraints「公開の順と人の操作」、M028 と同じ）
- 言語 — 公開サブツリーのコードコメントと公開 workflow のコメントと `README.en.md`・`docs/usage.en.md` は英語、それ以外の文書・`e2e-ibus/`・`tools/`・モノレポのコミットは日本語。公開ミラーのメッセージはモノレポの日本語のまま（CHARTER Constraints「言語」、CLAUDE.md）
- ルート CI — ジョブを変えるときは `tools/tests/test_public_workflows.py` のジョブ名の集合も直す。e2e-ibus は xdist で並列のまま（program SYNTHESIS「ビルドの場所と Windows の CI」、CHARTER Constraints「IBus 版の E2E の CI」、INTENT E14）
- 統合 — `gsd-path/M032` から `master` への PR（CHARTER Constraints「統合」、STATE.md `integration: pull-request`）
- 成功基準 — ROADMAP M032 の基準 1〜5 を、define の裁定を足して INTENT の SC1〜SC7 に写した（INTENT.md）

## For the planner

- **Wave-1 blockers**: (1) 公開 libsekka v0.19.0 の上で、`[patch]` を外したミラーの木（`git commit-tree HEAD:ibus-sekka` 相当）が `cargo update --workspace` の後に `--locked` で fmt・clippy・build・test を通るか。(2) 公開 flake の `cargoLock` の解き方（git 依存の `outputHashes` か libsekka の flake 入力か）と、サブツリーだけの木での `nix build`。(3) Ubuntu 26.04 の ibus のエンジンの実際の配置（`/usr/libexec` か）と、ibus が `/usr/share/ibus/component/` の XML の `<exec>`・`<icon>` を読むこと。(4) SIGTERM を `unsafe` なしで受ける手段。(5) SC1〜SC3 は公開側の状態を問うので、公開は ship より前に `gsd-path/M032` から行う（M028 と同じ。LESSONS 016: 手順を書く前に既存の公開の経路を一度通す）。
- **Walking skeleton**: 公開ミラーの木で `cargo update --workspace` → `--locked` のビルド → nFPM で deb を1つ作り、コンテナで入れて `/usr/libexec/ibus-engine-sekka`・component・辞書が置かれる → 公開 `ibus-sekka` に initial commit を push → 公開 ci が緑 → `v0.1.0` のタグで release が deb・rpm・`SHA256SUMS` を載せる → 作者が Ubuntu 26.04 の仮想環境でリリースの deb を入れ `Kanji` + Ctrl-J → 漢字。
- **Pitfalls → tasks**: `git subtree split --onto` を使う（N3）; 公開リモートを `--no-tags` なしで fetch する; libsekka の lock を `bump_version.py libsekka` が書き換えないまま残す（E13）; check-version が `Cargo.toml` と component XML の片方しか見ない（E3）; component の `<homepage>` にモノレポの URL が残る（E8）; usage.md の相対リンクが公開ミラーで切れる（E2）; ルート CI のジョブを変えて `test_public_workflows.py` の集合を直し忘れる（E14）; 公開の task で作者の操作（リポジトリの作成・push の許可・secret）を待たずに進める; CI の結論の前に wave を pass にする（LESSONS 024）; 手確認の返答の形を先に渡さない（LESSONS 030）; コーダーに試しのファイルを残させる・コミットさせる（LESSONS 030）; final reviewer に gap の写しを sidecar に置かせる（LESSONS 031）; 仮想環境とホストの受け渡しの手段を手順に書かない（LESSONS 031）。

## User rulings

- define の裁定9つ（初版 0.1.0、実行ファイルは両方 `/usr/libexec`、辞書は自前のパッケージ、SIGTERM は M032 で直す、文書は公開 URL と usage.en.md、版上げは windows-sekka と同じ形、Cachix に push、手確認は Ubuntu 26.04 の VM で deb、アイコンを付ける）→ INTENT Constraints に原文（2026-12-22）
- INTENT の承認 →「承認 (Recommended)」（2026-12-22）

## Still unknown

- Ubuntu 26.04 の仮想環境の作り方（イメージの入手と起動）— plan で手順を決める（INTENT Risks）
