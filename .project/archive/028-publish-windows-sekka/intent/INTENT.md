# Intent — publish-windows-sekka

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M028 — publish-windows-sekka. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M028. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M028 から導いた。entry の Open questions は None なので、research・decide を経ずに plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: 公開リポジトリ windows-sekka の GitHub ページ, windows-sekka のリリースのページ

## Summary

公開 libsekka に 0.14.0（この program で足した C ABI の関数を含む）を出し、続けていつもの手順で fcitx5-sekka 0.14.0 も出した後に、
公開ミラー `windows-sekka` を立ち上げる。公開ミラーはモノレポの `[patch]` なしで公開 libsekka の `v0.14.0` に依存して単独でビルドとテストが通り、
日英の README（入れ方・消し方・打鍵表と操作表・設定・未署名の警告の回避）を持ち、`v0.1.0` のタグで公開の CI が作った setup.exe と
`SHA256SUMS` をリリースに載せる。公開の道具（`mirror.sh`・`bump_version.py`・PUBLISHING.md・tools のテスト）を3つ目のサブツリーに広げる。
program「windows-sekka」の6番目で最後の milestone（ROADMAP.md M028）。最初のリリースは未署名で、SignPath への申し込みは公開の後の人の操作。

## Problem

M027 までで Windows 版の機能とインストーラはそろったが、setup.exe はモノレポの CI の artifact としてしか作られず、一般の利用者が取りに行ける
場所が無い。windows-sekka の git 依存は公開 libsekka の `v0.13.0` を指すが、その版には windows-sekka が呼ぶ C ABI の関数が 15 個無く、
`Cargo.lock` もモノレポの `[patch]` の path を記録しているので、サブツリーをそのまま公開しても単独でビルドできない。公開の道具は libsekka と
fcitx5-sekka の2つにしか対応しておらず、windows-sekka には README・公開側の CI・リリースの仕組みが無い。CHARTER の program の成功基準
（公開ミラー・日英の README・リリース）を満たせない。

## Users

作者（唯一のメンテナ、日本語話者）が公開の作業を行い、Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）でリリースの setup.exe を
確かめる。公開の後は、GitHub のリリースのページから setup.exe を取って入れる Windows の一般の利用者（日本語話者）。Linux の利用者には
fcitx5-sekka 0.14.0 の公開（libsekka 0.14.0 への追従）が届くだけで、挙動は変わらない。

## Success criteria

1. 公開リポジトリ `windows-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ節の並びと同じ表）で、入れ方（リリースのページから setup.exe を取り `SHA256SUMS` で確かめる手順を含む）・消し方・打鍵表と操作表・設定・ライセンス（GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意が書かれている。
2. 公開 `windows-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った setup.exe と `SHA256SUMS` があり、作者が Win11 x64 の仮想環境で（M027 で入れた版をインストールされているアプリの一覧から削除した後に）リリースのページから setup.exe を取り、`SHA256SUMS` の値と一致することを確かめ、SmartScreen の警告が出たら README の手順で越えて入れると、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。警告が出なかったときは「出なかった」と記録する。作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否・リリースの URL）を残す。
3. 公開 `windows-sekka` の CI（`master` への push とタグの push で動く）が、モノレポの `[patch]` なしで公開 libsekka の `v0.14.0` への git 依存だけで、`sekka` の lock の項だけを解き直した（`cargo update --workspace`。C3）後に `--locked` で fmt・clippy・build（x64 のサーバ・TIP・設定 exe、x86 の TIP）・test を通して緑。
4. 公開 libsekka に `v0.14.0` のタグがあり、その `capi.rs` がこの program で足した C ABI の関数（windows-sekka が呼ぶ `sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key` など）を含み、公開 libsekka の release が緑。`tools/bump_version.py` の windows-sekka の枝と `tools/tests/` の windows-sekka の検査（`mirror.sh` の prefix、公開側の ci・release の形、README の節）があって緑。
5. ルート CI の Windows のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | adjacency | held-out | 「同じ内容」の読み: `README.md` と `README.en.md` は、見出し（`#`・`##`・`###`）の数と並びが同じで、打鍵表・操作表・設定の表の行数が同じ。`tools/tests/` の windows-sekka の README の検査で縛る（Linux の `SUBTREES` の検査とは別、SYNTHESIS (4)） |
| E2 | SC1 | empty | criterion SC1 | 入れ方の節に、リリースのページからの取り方と `SHA256SUMS` での確かめ方が無いものは不可（SC1 に明記）。消し方の節は「インストールされているアプリの一覧から削除、`%APPDATA%\Sekka` は残る」を書く |
| E3 | SC2 | idempotency | criterion SC2 | 作者の仮想環境には M027 の手確認で入れた同じ版 0.1.0 が残っている。SC2 は、それをインストールされているアプリの一覧から削除した後のまっさらな入れ方で確かめる（SC2 に明記） |
| E4 | SC2 | boundary | criterion SC2 | 仮想環境では SmartScreen の警告が出ないことがある（M027 の記録は「出ない」）。出たら README の手順で越え、出なかったら「出なかった」と記録して合とする（SC2 に明記）。README の手順そのものの正しさは SC1 と N1 で見る |
| E5 | SC2 | adjacency | criterion SC2 | リリースの setup.exe の SHA-256 が同じリリースの `SHA256SUMS` の値と一致することを、作者が仮想環境で `Get-FileHash` で確かめる（SC2 に明記） |
| E6 | SC2 | idempotency | held-out | 同じタグで release の workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない（libsekka の release と同じ `softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`）。`tools/tests/` の windows-sekka の release の形の検査で縛る |
| E7 | SC3 | concurrency | held-out | `Cargo.lock` の扱い（Q4 の (a)、C3 で言い換え）: 公開側の ci と release は、最初に `cargo update --workspace` で lock を解き直し（ミラーの木では `sekka` の path の項に公開 libsekka のタグの `source` が付くだけで、ほかの依存は動かない）、その後の build・clippy・test は `--locked` で走る。ほかの依存は lock のまま固定する。モノレポの `[patch]` と `windows-sekka/Cargo.lock` は変えない。`tools/tests/` の windows-sekka の ci・release の形の検査で、`cargo update --workspace` が `--locked` の段より前にあり、`cargo update -p sekka` が無いことを縛る |
| E8 | SC3 | boundary | held-out | release の版の一致: `v*` のタグの版と `windows-sekka/Cargo.toml` の `[workspace.package]` の版が違えば、release はビルドの前に失敗する（例: タグ `v0.1.0` と版 `0.1.0` は通り、`v0.1.1` と `0.1.0` は落ちる）。`tools/tests/` の release の形の検査で、check-version の段が辞書の生成とビルドの段より前にあることを縛る |
| E9 | SC4 | boundary | held-out | `bump_version.py windows-sekka [<版>] [--libsekka <版>]`: 自分の版は `windows-sekka/Cargo.toml` の `[workspace.package]` を、`--libsekka` は windows-sekka の5つの `Cargo.toml` の `tag = "v<版>"` をすべて書き換える。版が `X.Y.Z` でない・今と同じかより古いときは何も書き換えずに 0 以外で終わる（既存の枝と同じ）。SONAME の書き換えは行わない。`tools/tests/` の bump の検査で縛る |
| E10 | SC4 | adjacency | held-out | windows-sekka の5つの `Cargo.toml` の `sekka` の git 依存は、すべて同じ `https://github.com/YuSabo90002/libsekka` の同じタグを指す。1か所でも違えば `tools/tests/` の検査が落ちる（モノレポの libsekka の版との一致は縛らない。公開前に版を上げて据え置く期間があるため） |
| E11 | SC5 | none | dismissed | CI のジョブが緑かどうかだけを問い、データの形は無い。ルート CI のジョブを変えるときは `tools/tests/test_public_workflows.py` のジョブ名の集合も更新する |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | README が SmartScreen・Smart App Control・Defender を Windows 全体で切るよう案内する、または未署名であることを隠す | judgment | 日英の README が、未署名であることをはっきり書き、警告の回避はそのファイルについてだけ（「詳細情報」→「実行」など）で、SmartScreen・Smart App Control・Defender を切る手順を書いていないことを最終レビューが確かめる |
| N2 | SC2 | GPL-3.0-or-later のバイナリと GPL-2.0-or-later の辞書を、ライセンスと辞書の告知を付けずに配る | judgment | リリースの setup.exe が `LICENSE` と `DICTIONARY` を含み（M027 の `sekka.iss`）、公開リポジトリの直下に `LICENSE`・`DICTIONARY` があり、README のライセンスの節が両方を指すことを最終レビューが確かめる |
| N3 | SC3 | 公開の履歴にモノレポの日本語のコミットメッセージや `windows-sekka/` の外のファイル（`.project/`・`tools/`・ルートの `.cargo/config.toml`）を出す | judgment | 公開 `windows-sekka` の履歴が英語の initial commit とその後の英語のメッセージだけで、各コミットの木が `windows-sekka/` の中身だけであることを、最終レビューが公開リポジトリの `git log` と木で確かめる（PUBLISHING.md の「`git subtree split --onto` は使えない」の事故を繰り返さない） |
| N4 | SC4 | 公開のために libsekka の C ABI の既存の関数の形や fcitx5-sekka の挙動を変える | judgment | M028 の差分で `libsekka/src/`・`e2e/` に変更が無く、`fcitx5-sekka/` の変更は `flake.lock`（公開の手順の lock の作り直し）だけであることを最終レビューが確かめる（CHARTER veto 1・2） |
| N5 | SC5 | none | dismissed | CI のジョブが緑かどうかだけを問い、人が直接触れるものは無い |

## Scope: in

- 公開の道具: `tools/mirror.sh` の case に `windows-sekka) remote=windows-sekka-public ;;` を足す。`PUBLISHING.md` の表・公開の順序・`mirror/*` タグの push に windows-sekka を足し、初回公開（公開リポジトリの作成は作者、`git remote add windows-sekka-public`・`git commit-tree HEAD:windows-sekka` の英語の initial commit・`pub/windows-sekka`・`mirror/windows-sekka`・push とタグ）の手順を書く。手順を書く前に既存の公開の経路を一度通す（LESSONS 016）
- `tools/bump_version.py` に `windows-sekka [<版>] [--libsekka <版>]` の枝を足す（E9）。`tools/tests/` に windows-sekka の検査を、Linux の `SUBTREES` とは別に足す: `mirror.sh` の prefix、公開側の ci・release の形（E6・E7・E8）、README の節と日英の一致（E1）、5つの git 依存のタグの一致（E10）
- `windows-sekka/.github/workflows/` の ci（公開 libsekka の版タグへの git 依存だけで、`cargo update --workspace` の後に `--locked` で fmt・clippy・build・test）と release（`v*` タグで、タグと `Cargo.toml` の版の一致 → ubuntu で公開 libsekka の版タグの `sekka-dict-tool` と `installer/master-dict.sh` による辞書の生成 → `windows-latest` で x64・x86 のビルドと Inno Setup 6.5.4 で setup.exe → `softprops/action-gh-release@v3` でインストーラと `SHA256SUMS` を載せる）。release の本文は `windows-sekka/.github/release-notes.md`。`windows-sekka/.gitignore`（`target/` など）
- `windows-sekka/README.md` と `windows-sekka/README.en.md`（同じ内容）: 入れ方（リリースのページ・`SHA256SUMS`）・消し方・打鍵表と操作表・設定の8項目・ライセンス（GPL-3.0-or-later、辞書の告知）・未署名であることと SmartScreen の警告をそのファイルについてだけ越える手順・Smart App Control の注意
- 版: libsekka は上げてある 0.14.0 のまま公開する（Q2 の (a)）。windows-sekka の初版は 0.1.0（Q1 の (a)、`Cargo.toml` の今の版）。`bump_version.py windows-sekka --libsekka 0.14.0` で5つの git 依存のタグを `v0.14.0` にする
- 公開（人の操作と、作者が push の許可を出した上での操作。成功基準の walkthrough に置く）: libsekka 0.14.0 を英語のメッセージで公開してタグ `v0.14.0` → いつもの手順で fcitx5-sekka 0.14.0（`flake.lock` の作り直しを含む）を公開してタグ `v0.14.0`（Q3 の (a)、成功基準には入れない）→ 作者が空の public リポジトリ `YuSabo90002/windows-sekka` を作る → remote の追加・英語の initial commit・push・タグ `v0.1.0`（Q6）→ `mirror/*` タグの更新。公開側の secret は要らない（release は `GITHUB_TOKEN`）
- 文書の直し: 手順書 `windows-sekka/docs/manual-check.md` の「未署名のため（署名は M028）」を ROADMAP の M028 に合わせる（DOCS-AUDIT #1、fix-doc）。手順書と `docs/settings.md` はそのまま公開ミラーに出す（Q5 の (a)）。手順書に M028 のリリースの確かめの表と記録欄（SC2）を足す。憲章と `CLAUDE.md` の「公開ミラーはまだ無く、M028 で立ち上げる予定」を公開済みの形に直し、憲章 IV の Windows の数値に M027 の初回の実測（メモリの和 43.9MB・Activate 7ms・遅延 2ms）と5MB刻みの見直しの結果（上限は 45MB のまま）を書き足す（Q7 の (a)、PATCH 改訂 6.2.4、承認は PR のコメント）

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3）
- 有償のコード署名証明書・Microsoft の Artifact Signing（SYNTHESIS で落とした案）。SignPath Foundation への申し込みは公開の後の人の操作で、通った後の CI での署名はこの program の成功基準に入れない
- crates.io への libsekka の公開（SYNTHESIS で落とした案）
- fcitx5-sekka の公開ミラーとリリースの更新を成功基準に入れること（Q3 の (a): M028 の中でいつもの手順で出すが、成功基準には入れない）
- windows-sekka を既存の `SUBTREES` に入れて Linux の検査を通すこと（SYNTHESIS で落とした案）
- モノレポの `[patch]` をやめて公開タグに直に依存すること（Q4 の (c) を採らない）。`windows-sekka/Cargo.lock` を公開用に別に持つこと
- 手順書をモノレポの側に移すこと（Q5 の (b) を採らない）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/` と公開ミラー `windows-sekka`・`tools/mirror.sh` の流れ、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で、期限なし、言語の規則（公開サブツリーのコメントと `README.en.md` は英語、README は日英同じ内容）、統合は `gsd-path/M028` から `master` への PR、版上げは `tools/bump_version.py`、libsekka の公開と SONAME の運用を守る、Linux の既存のゲートは緑のまま）。
- program の SYNTHESIS.md の決定に従う（「libsekka への依存の張り方」「公開ミラー・版上げ・リリースの広げ方」「署名」「ビルドの場所と Windows の CI」）。
- 公開の順は libsekka の公開とタグが先、fcitx5-sekka、windows-sekka が後（PUBLISHING.md「公開の順序とタグ」）。公開リモートは `--no-tags` で fetch する。`git subtree split --onto` は使わない。公開に出るメッセージは英語で `tools/mirror.sh --messages <dir>` で渡す。
- 公開リポジトリの作成・push の許可（`refs/gsd-path/authorizations/...` の ref）・PR のマージ・憲章の改訂の承認のコメント・仮想環境での確かめは作者が行う。公開リポジトリは、README・workflow・道具ができた後の公開の task の時点で作者が作る（Q6）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。モノレポの Windows の CI は M023〜M027 と同じく使い捨てのブランチと draft PR で回す（LESSONS 023）。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
- 手確認の証拠（SC2）は作者が仮想環境で行い、結果を作者の報告をもとに手順書の記録欄（md）に書く。
- 文書と実装の食い違いの裁定と inspect の問いの裁定は、Current state の「Doc-vs-code rulings」と Corrections C1 に記録した。

## Current state (brownfield only)

- **What exists**: windows-sekka は Cargo workspace 0.1.0 の8 crate（config・imm-probe・protocol・server・settings・testsupport・tip・tsf-testhost、GPL-3.0-or-later）で、M023〜M027 で TIP（x64・x86）・辞書サーバ・候補ウィンドウ・単語登録・設定・SandS・インストーラ（Inno Setup 6.5.4）・マスター辞書の生成がそろい、ルート CI で fmt・clippy・build・test と setup.exe の作成まで回る。各 crate は `sekka` を公開 libsekka の `tag = "v0.13.0"` の git 依存で書き、モノレポではルートの `.cargo/config.toml` の `[patch]` で手元の libsekka（0.14.0、未公開）に差し替える。公開 libsekka v0.13.0 には windows-sekka が呼ぶ C ABI の関数が 15 個無く、`windows-sekka/Cargo.lock` の `sekka` の項は path（source の行が無い）。公開の道具（`mirror.sh`・`bump_version.py`・PUBLISHING.md・tools のテストの `SUBTREES`）は libsekka と fcitx5-sekka だけで、windows-sekka の公開リポジトリ・remote・`pub/`・`mirror/` は無い。windows-sekka に `LICENSE`・`DICTIONARY` はあるが、README・`.github/`・`.gitignore` は無い。署名の仕組みは無い。tools/tests は 239 件緑。fcitx5-sekka も 0.14.0（`flake.lock` は無い）で未公開。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）、libsekka と fcitx5-sekka の公開の流れと Linux の検査（`SUBTREES`）、モノレポの `[patch]` による手元の libsekka でのビルド、ルート CI の Windows のジョブ、M023〜M027 で確かめた Windows の挙動。
- **Doc-vs-code rulings**: 「1a 2a 3a 4a 5a 6 はい 7a」（2026-12-12）— DOCS-AUDIT #1 `windows-sekka/docs/manual-check.md` の「未署名のため（署名は M028）」（stale）は fix-doc（5a: 手順書はそのまま公開し、署名の行だけ直す）。DOCS-AUDIT の User rulings に記録した。
- **Define rulings on the mapper's open questions**: 同じ返答（2026-12-12）— Q1 (a) windows-sekka の初版は 0.1.0、Q2 (a) libsekka は上げてある 0.14.0 のまま公開、Q3 (a) libsekka の公開の直後にいつもの手順で fcitx5-sekka 0.14.0 も出す（成功基準には入れない）、Q4 (a) 公開側の CI は `cargo update -p sekka` で `sekka` の項だけを解き直してから `--locked`（C3 で `cargo update --workspace` に言い換え）、Q5 (a) 手順書と `docs/settings.md` はそのまま公開し署名の行だけ直す、Q6 はい（README・workflow・道具ができた後の公開の task で作者が空の public リポジトリを作り、残りは push の許可の上で行う、secret は要らない）、Q7 (a) 憲章の公開ミラーの文を直すのに合わせて IV に M027 の初回の実測と見直しの結果を書き足す。Scope: in と SC1〜SC4・E7 に反映した。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- libsekka の公開の版と windows-sekka の git 依存の版タグがずれると、公開ミラーが単独でビルドできない（E10）
- 公開リポジトリの作成・push の許可・SignPath への申し込みは人の操作で、待ちが milestone の完了を遅らせる
- SignPath Foundation の審査に通るか分からず、通らなければ未署名のまま配る（accept risk）
- 公開の手順の書き足しが既存の2つのサブツリーの公開の流れを壊す（Linux の検査を弱めない形で足す）
- SC1〜SC4 は公開側の状態を問うので、公開は `master` への取り込み（ship）より前に `gsd-path/M028` のブランチから行うことになる。PUBLISHING.md の「最新の `master` から」の手順（fcitx5-sekka の `flake.lock` の PR）・`mirror/*` タグ・後の `master` からの公開との順序の整合を plan で決める
- 公開 libsekka v0.14.0 の上で `cargo update --workspace` が想定と違う解き方をし、`--locked` が落ちる（E7。`cargo update -p sekka` はミラーの木の lock の path の項に合わず通らないと T002 で分かった、C3）
- 公開側の release の辞書の生成（公開 libsekka の `sekka-dict-tool`）と setup.exe の作成が、モノレポの CI と違う環境で落ちる

## Open questions

- None

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
- C1 2026-12-12: 「1a 2a 3a 4a 5a 6 はい 7a」— inspect の問い（Q1 版 0.1.0、Q2 libsekka 0.14.0 のまま、Q3 fcitx5-sekka も同じ流れで出す、Q4 `cargo update -p sekka` の後に `--locked`、Q5 手順書はそのまま公開し署名の行だけ直す、Q6 公開リポジトリは公開の task で作者が作る、Q7 憲章 IV に実測を書き足す）と DOCS-AUDIT #1（fix-doc）の裁定。Scope: in・SC1〜SC4・E7 に反映した。
- C2 2026-12-12: 「承認（E1〜E11・N1〜N5 はすべて推奨どおり）」— Edge coverage E1〜E11 と Prohibitions N1〜N5 を推奨の裁定のとおり確定し、INTENT を承認。
- C3 2026-12-12: 「1」— ミラーの木（`[patch]` なし）では `windows-sekka/Cargo.lock` の `sekka` が path の項のため `cargo update -p sekka` が「did not match any packages」で止まる（T002 の試行1）。E7・SC3・Scope: in の `cargo update -p sekka` を `cargo update --workspace` に言い換えた（同じ木で lock の `sekka` の項に公開 v0.14.0 の source が付くだけで、ほかの依存は動かず、その後の `--locked` の fmt・clippy・test が通ることを確かめた）。Q4 (a) の「`sekka` の項だけを解き直し、ほかは lock のまま」は変えない。
