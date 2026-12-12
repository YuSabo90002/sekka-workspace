# Synthesis — publish-windows-sekka (M028)

<!-- Milestone mode (Lane: milestone). ROADMAP.md の M028 に Open questions が無いので research・decide は
     走らせず、program の .project/SYNTHESIS.md の決定と CHARTER・ROADMAP・INTENT から Settled だけを写した。 -->

## Settled

- libsekka への依存の張り方 — `windows-sekka/` の Cargo.toml は `sekka` を公開 `YuSabo90002/libsekka` の版タグへの git 依存で書き、モノレポではルートの `.cargo/config.toml` の `[patch]` で `libsekka/` の path に差し替える（変えない）。公開ミラーは公開タグの libsekka で単独にビルドする。公開の順は libsekka が先、windows-sekka が後（program SYNTHESIS「libsekka への依存の張り方」、INTENT Scope: out「`[patch]` をやめない」）
- `Cargo.lock` — `windows-sekka/Cargo.lock` は1つのまま（モノレポの path の項）。公開側の ci と release は最初に `cargo update --workspace` で `sekka` の項だけを解き直し、その後を `--locked` で走らせる（INTENT Q4 (a)・E7）
- 公開ミラー・版上げ・リリースの広げ方 — (1) `tools/mirror.sh` の case に `windows-sekka) remote=windows-sekka-public ;;`。(2) `PUBLISHING.md` の表・公開の順序・`mirror/*` タグに windows-sekka を足し、初回公開（公開リポジトリの作成は作者、`git remote add`、`git commit-tree HEAD:windows-sekka` の英語の initial commit、`pub/windows-sekka`・`mirror/windows-sekka`）を手順に書く。(3) `tools/bump_version.py` に `windows-sekka [版] [--libsekka 版]`（SONAME の規則は流用しない）。(4) `SUBTREES` は Linux の2つのままにし、windows-sekka の検査（release の形、README の節）を別に足し、`test_mirror.py` に windows-sekka の prefix の検査。(5) `windows-sekka/.github/workflows/` に ci と release（`v*` タグ → check-version → ubuntu で辞書の生成 → `windows-latest` で x64／x86 のビルドとインストーラ → `softprops/action-gh-release@v3` でインストーラと `SHA256SUMS`）。(6) ルート CI の Windows ジョブは `[patch]` のまま、公開タグでの単独ビルドは公開側の ci が受け持つ。日英の README は windows-sekka/ に置き同じ内容に保つ（program SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」、INTENT E1・E6・E8・E9・E10）
- 署名 — 最初の公開リリースは未署名で出し、README（日英）に未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意を書く。SignPath Foundation への申し込みは公開の後の人の操作で、CI の署名は成功基準に入れない（program SYNTHESIS「署名」、INTENT N1）
- インストーラとマスター辞書 — M027 の Inno Setup 6.5.4 の `windows-sekka/installer/sekka.iss` と `installer/master-dict.sh`（SKK-JISYO.L の固定値の写し）をそのまま公開側の release で使う。辞書は ubuntu で公開 libsekka の版タグの `sekka-dict-tool` で作る（program SYNTHESIS「インストーラ」「マスター辞書の生成・同梱・書き込み防止」、ROADMAP M028）
- ビルドの場所と Windows の CI — 合否は `windows-latest`。ルート CI のジョブを変えるときは `tools/tests/test_public_workflows.py` のジョブ名の集合も直す（program SYNTHESIS「ビルドの場所と Windows の CI」、INTENT E11）
- 版 — libsekka は上げてある 0.14.0 のまま公開（タグ `v0.14.0`）、windows-sekka の初版は 0.1.0（タグ `v0.1.0`）。`bump_version.py windows-sekka --libsekka 0.14.0` で5つの git 依存のタグを `v0.14.0` にする（INTENT Q1 (a)・Q2 (a)、CHARTER「版と公開」）
- fcitx5-sekka — libsekka 0.14.0 の公開の直後に、PUBLISHING.md のいつもの手順（`flake.lock` の作り直しを含む）で fcitx5-sekka 0.14.0 も出す。成功基準には入れない（INTENT Q3 (a)、PUBLISHING.md「版の運用」）
- 文書 — 手順書と `docs/settings.md` はそのまま公開し、手順書の「未署名のため（署名は M028）」だけ直す（DOCS-AUDIT #1 fix-doc、INTENT Q5 (a)）。手順書に M028 のリリースの確かめの表と記録欄を足す（INTENT SC2）。憲章と `CLAUDE.md` の「公開ミラーはまだ無く、M028 で立ち上げる予定」を直し、憲章 IV に M027 の初回の実測と5MB刻みの見直しの結果（上限 45MB のまま）を書き足す（INTENT Q7 (a)、PATCH 6.2.4、承認は PR のコメント）
- 人の操作 — 公開リポジトリの作成（README・workflow・道具ができた後の公開の task の時点、INTENT Q6）、push の許可の ref、PR のマージ、憲章の承認のコメント、仮想環境での確かめは作者。agent の task にはせず成功基準の walkthrough に置く（program SYNTHESIS「人の操作が要るもの」）
- 成功基準 — ROADMAP M028 の基準 1〜5 を、define の裁定を足して INTENT の SC1〜SC5 に写した（INTENT.md）

## For the planner

- **Wave-1 blockers**: (1) 公開 libsekka v0.14.0 の上で、`[patch]` を外したミラーの木が `cargo update --workspace` の後に `--locked` で fmt・clippy・build・test を通るか（モノレポの Windows の CI に、ミラーの木を `[patch]` なしで組む使い捨てのジョブや手元の `git commit-tree HEAD:windows-sekka` の木で確かめる。libsekka の公開より前は v0.14.0 が無いので順序に注意）。(2) SC1〜SC4 は公開側の状態を問うので、公開は ship より前に `gsd-path/M028` のブランチから行う。PUBLISHING.md の「最新の `master` から」の手順（fcitx5-sekka の `flake.lock` の PR）と `mirror/*` タグ・後の `master` からの公開との整合を先に決める。(3) LESSONS 016: 手順を書く前に既存の公開の経路を一度通す。
- **Walking skeleton**: libsekka v0.14.0 を公開 → windows-sekka の5つのタグを `v0.14.0` に → 公開 `windows-sekka` に英語の initial commit を push → 公開側の ci が `[patch]` なしで緑 → `v0.1.0` のタグで release が setup.exe と `SHA256SUMS` を載せる → 作者が仮想環境でリリースから入れて `Kanji` + Ctrl-J → 漢字。
- **Pitfalls → tasks**: `git subtree split --onto` を使って日本語の履歴を公開する（N3）; 公開リモートを `--no-tags` なしで fetch して版タグをローカルに作る; ローカルにタグを作って公開タグと名前が重なる; libsekka の公開より前に windows-sekka の ci を走らせて v0.14.0 が無く落ちる（E10、Risks）; 既存の `SUBTREES` に windows-sekka を入れて Linux の検査を弱める（Scope: out）; ルート CI のジョブを変えて `test_public_workflows.py` の集合を直し忘れる（E11）; README の日英の節がずれる（E1）; README で SmartScreen を全体で切るよう書く（N1）; 公開の task で作者の操作（リポジトリの作成・push の許可）を待たずに進める; Windows の CI の結論の前に wave を pass にする（LESSONS 024）; 手確認の結果を PR のコメントでなく手順書の記録欄に書く（LESSONS 025）。

## User rulings

- inspect の問いと DOCS-AUDIT → 「1a 2a 3a 4a 5a 6 はい 7a」（2026-12-12、INTENT C1）
- define の確認 → 「承認（E1〜E11・N1〜N5 はすべて推奨どおり）」（2026-12-12、INTENT C2）

## Still unknown

- SignPath Foundation の審査に通るか — 公開の後の人の操作で、通らなければ未署名のまま配る（INTENT Risks、accept risk）
