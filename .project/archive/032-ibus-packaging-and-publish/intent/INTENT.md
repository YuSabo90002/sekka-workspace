# Intent — sekka-fcitx5 M032 ibus-packaging-and-publish

<!-- Written by /gsd-path-define (milestone + brownfield mode). Derived from
     .project/ROADMAP.md entry M032 and .project/CHARTER.md. Constraints and
     vetoes here override everything downstream. -->

Lane: milestone   <!-- ROADMAP の M032 から起こした。ROADMAP の Open questions は None なので research と decide は通らない -->

Review panel: off

Finding skeptics: off

Surfaces: 公開リポジトリ ibus-sekka の GitHub ページ, ibus-sekka のリリースのページ, IBus が既定のデスクトップのテキストエディタ

## Summary

IBus 版（ibus-sekka）を、fcitx5-sekka・windows-sekka と同じ「モノレポを canonical にした公開ミラー + タグで動く公開 CI の
Release + Cachix の Nix」の型に載せて配る。M031 までで機能は揃ったが、`ibus-sekka/` には README・公開 CI・パッケージの
定義・公開 flake が無く、`tools/` の公開の道具にも ibus-sekka の枝が無い。M032 は公開ミラー `ibus-sekka` を立ち上げ、
deb（Ubuntu 26.04）・rpm（Fedora 44・45）・Nix flake を公開の CI で作り、初版 0.1.0 のリリースを出す。あわせて、
エンジンが SIGTERM で終わるときにユーザー辞書を保存し、アイコンを同梱して component に書く（表示は SC3 に含めない、Corrections C3）。作者は Ubuntu 26.04 の
仮想環境でリリースの deb を入れて手順書の全項目を確かめる。

## Problem

IBus が既定のデスクトップ（Ubuntu・Fedora の GNOME など）の利用者が Sekka を使うには、今はモノレポを clone して自分で
ビルドするしかない。公開リポジトリもリリースも無く、NixOS でも flake の入れ口が無い。さらに、エンジンは SIGTERM を
受けても何もせず、ユーザー辞書は IBus のバスが閉じたときにしか保存しないので、ログアウトや `ibus restart` の終わらせ方
次第で登録・学習が消えるおそれがある（inspect、`ibus-sekka/src/main.rs`）。

## Users

Ubuntu 26.04・Fedora 44・45・NixOS で IBus を既定の入力メソッドフレームワークとして使う日本語話者。作者自身が
Ubuntu 26.04 の仮想環境で、リリースから入れた版を確かめる。

## Success criteria

1. 公開リポジトリ `ibus-sekka` の GitHub ページに、日本語の `README.md` と英語の `README.en.md` があり、同じ内容（同じ
   節の並びと同じ表）で、入れ方（リリースのページから deb・rpm を取り `SHA256SUMS` で確かめる手順、NixOS の flake の
   入れ方）・入力ソースへの足し方・消し方・使い方の文書（`docs/usage.md` と `docs/usage.en.md`）への案内・ライセンス
   （GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知）が書かれている。
2. 公開 `ibus-sekka` のリリースのページ（タグ `v0.1.0`）に、公開の CI で作った deb（Ubuntu 26.04）・rpm（Fedora 44・
   45）と `SHA256SUMS` がある。公開の CI（`master` への push とタグの push で動く）は、モノレポの `[patch]` なしで
   公開 libsekka のタグへの git 依存だけで、fmt・clippy・build・test とパッケージの作成を通して緑。
3. IBus が既定のデスクトップ（Ubuntu 26.04 の仮想環境）で、作者がリリースのページから deb を取り `SHA256SUMS` と
   一致することを確かめて入れると、入力ソースの一覧に Sekka が出て足せ、テキストエディタで手順書の
   全項目（M029〜M031 の行）が fcitx5 版と同じ結果になる。作者が手順書の記録欄に結果を残す。rpm は公開の CI の
   Fedora のコンテナで入れて、実行ファイル・component・マスター辞書・アイコンが置かれ、component の `exec` と
   `icon` の絶対パスが在ることを確かめる。
4. NixOS で ibus-sekka の flake のパッケージを `i18n.inputMethod.ibus.engines` に足すと、Sekka を選べる: ルート CI の
   nix ジョブが、サブツリーだけの木から ibus-sekka の flake を作り、それを `i18n.inputMethod.ibus.engines` に足した
   NixOS の構成を作る。手確認の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`）は公開の flake のパッケージで
   入れる形に変わる。
5. エンジンが SIGTERM を受けて終わるとき、ユーザー辞書を保存する: 隔離した ibus-daemon の E2E で、語を登録した後に
   エンジンを SIGTERM で止めて起動し直すと、登録した語が次の変換の第1候補になる。
6. `tools/mirror.sh`・`PUBLISHING.md`・`tools/bump_version.py` に ibus-sekka の枝があり（`bump_version.py ibus-sekka
   [<版>] [--libsekka <版>]` が `Cargo.toml` と component の版、`--libsekka` で `Cargo.toml` の libsekka のタグを
   書き換え、`bump_version.py libsekka` が `ibus-sekka/Cargo.lock` の libsekka の版も書き換える）、`tools/tests/` の
   ibus-sekka の検査（ミラーの prefix、公開の ci・nix・release の形、パッケージの中身、日英の組）が緑。
7. ルート CI のジョブ（ibus-sekka・e2e-ibus・nix を含む）がすべて緑のまま。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | adjacency | held-out | 「同じ内容」の読み: `ibus-sekka/README.md` と `README.en.md`、`docs/usage.md` と `docs/usage.en.md` は、見出しの数と並び・表の行数・コードブロックの数・切り替えリンクが同じ。`tools/tests/test_docs_pairs.py` の `SUBTREES` に ibus-sekka を足して縛る。`docs/manual-check.md` は windows-sekka と同じく日本語だけ（`JA_ONLY`） |
| E2 | SC1 | adjacency | held-out | `docs/usage.md` の fcitx5 版への参照は公開 `fcitx5-sekka` の URL（`https://github.com/YuSabo90002/fcitx5-sekka/blob/master/docs/usage.md`）で、モノレポの相対パス（`../../fcitx5-sekka/`）は残らない。`tools/tests/test_ibus_usage.py` と日英の組の検査の相対リンクの確かめで縛る |
| E3 | SC2 | boundary | held-out | release の版の一致: `v*` のタグの版と `ibus-sekka/Cargo.toml` の版と component（`data/sekka.xml.in`）の `<version>` が1つでも違えば、release はビルドの前に失敗する（例: タグ `v0.1.0` と版 `0.1.0` は通り、`v0.1.1` と `0.1.0` は落ちる）。`tools/tests/` の release の形の検査で、check-version の段がパッケージの段より前にあることを縛る |
| E4 | SC2 | idempotency | held-out | 同じタグで release の workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで重複しない（fcitx5-sekka と同じ `softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・同じタグの `concurrency`）。`tools/tests/` の release の形の検査で縛る |
| E5 | SC2 | concurrency | held-out | `Cargo.lock` の扱い: 公開側の ci・release・flake は、モノレポの path の `sekka` の項をそのまま使わない。ci と release は最初に `cargo update --workspace` で lock を解き直し、その後の build・clippy・test は `--locked`（windows-sekka と同じ）。モノレポの `[patch]` と `ibus-sekka/Cargo.lock` の path の項は変えない。`tools/tests/` の公開の ci・release の形の検査で縛る |
| E6 | SC3 | boundary | held-out | 作者が Ubuntu 26.04 の仮想環境でリリースの deb を入れ、手順書の全項目を打ち、記録欄に結果（日付・Ubuntu と IBus と GNOME の版・deb の SHA-256 の一致・各行の合否・リリースの URL・入れる前の設定と外す手順の各項を別の欄で）を書き、PR のコメントにも貼る。検証役は手で確かめる環境に届かない（M029〜M031 と同じ形、LESSONS 030） |
| E7 | SC3 | adjacency | held-out | deb と rpm の中身: 実行ファイルは両方 `/usr/libexec/ibus-engine-sekka`、component は `/usr/share/ibus/component/sekka.xml` で `<exec>` と `<icon>` が入る先の絶対パス、マスター辞書は `/usr/share/ibus-sekka/master-dict.db`（0444）、`LICENSE` と辞書の告知は `/usr/share/doc/ibus-sekka/`。fcitx5-sekka と libsekka のパッケージには依存しない。`tools/tests/` のパッケージの定義の検査と、公開 CI のコンテナでの入れた確かめで縛る |
| E8 | SC3 | encoding | held-out | component の `<version>` と `<homepage>`（公開 `ibus-sekka` の URL）は Cargo の版と公開の URL に一致し、モノレポの URL は残らない。`tools/tests/` の component の検査で縛る |
| E9 | SC4 | boundary | held-out | ルート CI の nix ジョブは `git archive` などでサブツリーだけの木を作り、そこで ibus-sekka の flake のパッケージを作り、`i18n.inputMethod.ibus.engines` に足した NixOS の構成（`system.build.toplevel` など）を作る。モノレポの木の path の libsekka には頼らない。`tools/tests/` の CI と flake の形の検査で縛る |
| E10 | SC5 | boundary | held-out | 語を登録した直後（ほかの打鍵なし）にエンジンを SIGTERM で止めて起動し直しても、登録した語が第1候補になる。e2e-ibus のテスト（`restart_engine` は SIGTERM）で縛る |
| E11 | SC5 | idempotency | held-out | SIGTERM の後に IBus のバスが閉じても、またはその逆の順でも、ユーザー辞書の保存と閉じはちょうど1回で、エンジンはパニックせずに 0 で終わる。単体テストか E2E で縛る |
| E12 | SC6 | boundary | held-out | `bump_version.py ibus-sekka [<版>] [--libsekka <版>]`: 自分の版は `ibus-sekka/Cargo.toml` と `data/sekka.xml.in` の両方を、`--libsekka` は `ibus-sekka/Cargo.toml` の `tag = "v<版>"` を書き換える。版が `X.Y.Z` でない・今と同じかより古いときは何も書き換えずに 0 以外で終わる（既存の枝と同じ）。`tools/tests/test_bump_version.py` で縛る |
| E13 | SC6 | adjacency | held-out | `bump_version.py libsekka <版>` は `libsekka/Cargo.lock`・`windows-sekka/Cargo.lock` に加えて `ibus-sekka/Cargo.lock` の `sekka` の版も書き換える。`tools/mirror.sh` は prefix `ibus-sekka` を remote `ibus-sekka-public` に写す。`tools/tests/` で縛る |
| E14 | SC7 | none | dismissed | CI のジョブが緑かどうかだけを問い、データの形は無い。ルート CI のジョブを変えるときは `tools/tests/test_public_workflows.py` のジョブ名の集合も更新する |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | README が GPL-3.0-or-later と辞書の GPL-2.0-or-later の告知を欠く、または実デスクトップの入力メソッドの設定を壊す手順（`ibus-daemon --replace` の常用、dconf の直接の書き換えなど）を案内する | judgment | 日英の README のライセンスの節が両方を指し、入れ方・消し方が入力ソースの一覧とパッケージ管理だけで済むことを最終レビューが確かめる |
| N2 | SC2 | GPL のバイナリと辞書を、ライセンスと辞書の告知を付けずに配る | judgment | deb・rpm が `LICENSE` と辞書の告知を含み、公開リポジトリの直下に `LICENSE` と辞書の告知があることを最終レビューが確かめる |
| N3 | SC2 | 公開の履歴に `ibus-sekka/` の外のファイル（`.project/`・`tools/`・ルートの `.cargo/config.toml`・`nix/`）を出す | judgment | 公開 `ibus-sekka` の各コミットの木が `ibus-sekka/` の中身だけであることを、最終レビューが公開リポジトリの木と `git log` で確かめる（`git subtree split --onto` は使わない、PUBLISHING.md） |
| N4 | SC3 | 手確認が作者の実デスクトップに deb を入れる、または実デスクトップの入力メソッドの設定を書き換える | judgment | 手確認は Ubuntu 26.04 の仮想環境だけで行い、手順書に入れる前の設定と外す手順（仮想環境のイメージを消す）を持つ |
| N8 | SC4 | 公開 flake が NixOS の利用者の設定に入れる以外の副作用（ほかのモジュールの有効化、実デスクトップの IBus の設定の書き換え）を持つ | judgment | flake の出力がパッケージ（と必要なら overlay）だけで、利用者が `i18n.inputMethod.ibus.engines` に足すだけで入ることを最終レビューが読む |
| N5 | SC5 | SIGTERM の扱いのログに打鍵・プリエディット・辞書の中身を出す、またはシグナルの扱いのために libibus・GObject・C の殻の `unsafe` を足す | judgment | 憲章 I の ibus-sekka の規定（`unsafe` は libsekka の C ABI と Send の包みだけ、ログに中身を出さない）に沿うことを最終レビューが読む |
| N6 | SC6 | 公開のために libsekka の C ABI の既存の関数の形や、fcitx5-sekka・windows-sekka の挙動を変える | judgment | M032 の差分で `libsekka/src/`・`e2e/`・`fcitx5-sekka/src`・`windows-sekka/` の製品のコードに変更が無いことを最終レビューが確かめる（CHARTER の veto） |
| N7 | SC7 | none | dismissed | CI のジョブが緑かどうかだけを問い、人が直接触れるものは無い |

## Scope: in

- 公開サブツリーとしての土台: `ibus-sekka/README.md`・`README.en.md`、`docs/usage.en.md`、`.gitignore`、サブツリー単体での Rust の版の固定、`Cargo.toml` の `repository`・`homepage`、辞書の告知、component の `<homepage>` を公開 URL に
- パッケージ: deb（Ubuntu 26.04）・rpm（Fedora 44・45）を nFPM で、fcitx5-sekka の `release.yml`・`packaging/` の型に倣う。実行ファイルは両方 `/usr/libexec/ibus-engine-sekka`。マスター辞書は ibus-sekka 自身のパッケージに入れる（`/usr/share/ibus-sekka/master-dict.db`、libsekka のタグの `sekka-dict-tool` で作る）
- 公開 CI: ci（fmt・clippy・build・test）・release（check-version → パッケージ → `SHA256SUMS` と Release）・nix（Cachix の `sekka` に push、PR では push しない）
- 公開 flake: `packages.default`（NixOS の `i18n.inputMethod.ibus.engines` で入れられる形、`meta.isIbusEngine`）。手確認の仮想環境は公開 flake のパッケージで入れる形にする
- アイコン: fcitx5-sekka と同じ絵の SVG を ibus-sekka に置き、パッケージで入れ、component の `<icon>` に絶対パスを書く
- SIGTERM: エンジンが SIGTERM（と SIGINT）を受けたらユーザー辞書を保存して閉じ、終わる。回帰の E2E を足す
- 文書: `docs/usage.md` の fcitx5 版への参照を公開 URL に替え、`docs/usage.en.md` を作る。手順書（`docs/manual-check.md`）に Ubuntu 26.04 の仮想環境で deb を入れる準備・入れる前の設定・外す手順を足す
- 公開の道具: `tools/mirror.sh`（prefix `ibus-sekka`、remote `ibus-sekka-public`）・`PUBLISHING.md`（初回公開の人の操作、secret `CACHIX_AUTH_TOKEN` の登録を含む）・`tools/bump_version.py`（ibus-sekka の枝、libsekka の枝の `ibus-sekka/Cargo.lock`）・`tools/tests/` の検査
- ルート CI: nix ジョブにサブツリーだけの木での ibus-sekka の flake と NixOS の構成を足す
- 初回公開と `v0.1.0` のタグ: 人の操作（公開リポジトリの作成・push の許可・タグ）を手順に書き、作者が行う

## Scope: out (vetoes)

- ディストリビューションの公式リポジトリへの登録 — ROADMAP
- fcitx5-sekka・windows-sekka の公開（通常の公開の流れで別に行う） — ROADMAP
- マスター辞書を共通のパッケージに分けて fcitx5-sekka と共有すること（「自前のパッケージに入れる」の裁定、2026-12-22）
- 手確認を Fedora の仮想環境や NixOS の仮想環境でも全項目打つこと（「Ubuntu 26.04 の VM で deb」の裁定、2026-12-22）
- Linux の fcitx5 版と Windows 版の挙動・E2E を壊すこと — CHARTER の veto
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — CHARTER の veto
- 変換の処理を IBus 側に複製すること — CHARTER の veto
- E2E や試作で実デスクトップの IBus・fcitx5 の設定に触れること — CHARTER の veto
- M029〜M031 の E2E を壊すこと

## Constraints

- 置き場所: `ibus-sekka/`（公開サブツリー）・`e2e-ibus/`・`tools/`・`PUBLISHING.md`・ルートの `.github/workflows/ci.yml`・`flake.nix`・`nix/`。
- 言語: `ibus-sekka/` のコードコメントと公開 workflow のコメントは英語、`README.en.md`・`docs/usage.en.md` は英語で日本語版と同じ内容。`e2e-ibus/`・`tools/`・文書・モノレポのコミットは日本語。公開ミラーに出るメッセージは 2026-12-14 からモノレポの日本語のメッセージをそのまま使い、差し替えたいものだけ `tools/mirror.sh --messages <dir>`。
- 初版の版: 「0.1.0 (Recommended) — 今の 0.1.0 のまま初版にする。windows-sekka と同じく、libsekka と独立した版の列で始める」（2026-12-22）。初版は今の 0.1.0 なので、milestone の終わりの版上げで ibus-sekka の版は変えない（libsekka・fcitx5-sekka・windows-sekka の版も変えない）。
- 実行ファイルの場所: 「両方 /usr/libexec (Recommended) — Fedora の ibus のエンジンの慣習で、Debian も policy で /usr/libexec を認める。deb と rpm で同じパスになり、手順書も1つで済む。research で Ubuntu 26.04 の実例を確かめる」（2026-12-22）。ROADMAP に Open questions が無いので research の phase は通らず、Ubuntu 26.04 の実例は plan で確かめる。
- 辞書: 「自前のパッケージに入れる (Recommended) — ibus-sekka を fcitx5-sekka なしで単独で入れられる。両方入れると辞書が2つになるが、普通は片方の入力メソッドしか使わない」（2026-12-22）
- SIGTERM: 「M032 で直す (Recommended) — パッケージで実デスクトップに出す前に、ログアウトや ibus restart で登録・学習が消えるおそれを潰す。回帰の E2E（エンジンの再起動で登録が残る）を足す」（2026-12-22）
- 文書: 「公開 URL に替え usage.en.md を作る (Recommended) — fcitx5 版への参照は公開 fcitx5-sekka の URL にし、usage.en.md を同じ内容で作る。manual-check.md は windows-sekka と同じく日本語だけ（JA_ONLY）。日英の組の検査に ibus-sekka を足す」（2026-12-22）
- 版上げの道具: 「windows-sekka と同じ形 (Recommended) — ibus-sekka の枝を足し（Cargo.toml と component XML の版、--libsekka で Cargo.toml の tag）、libsekka の枝は ibus-sekka/Cargo.lock の版も書き換える」（2026-12-22）
- Cachix: 「push する (Recommended) — fcitx5-sekka と同じ nix.yml（PR では push しない）。NixOS の利用者がビルドせずに入れられる。secret の登録は初回公開の手順に書く」（2026-12-22）
- 手確認: 「Ubuntu 26.04 の VM で deb (Recommended) — Ubuntu は GNOME で IBus が既定。deb 1つで全項目を打つ。rpm は CI のコンテナでの入れた確かめ（ファイルの配置と component の読み込み）だけにする」（2026-12-22）
- アイコン: 「付ける（既存の SVG を流用） (Recommended) — fcitx5-sekka と同じ絵の SVG を ibus-sekka に置き、パッケージで share/ibus-sekka/icons などに入れ、component の <icon> に絶対パスを書く。他の版と見た目が揃う」（2026-12-22）
- 公開の順と人の操作: libsekka v0.19.0 は公開済みで、ibus-sekka はそのタグに git で依存する。公開リポジトリ `YuSabo90002/ibus-sekka` の作成・初回の push（PUBLISHING.md の windows-sekka の初回公開と同じ `git commit-tree HEAD:ibus-sekka` の手順）・push の許可の ref・secret の登録・`v0.1.0` のタグ・PR のマージは作者が行う。公開リモートは `--no-tags` で fetch し、`git subtree split --onto` は使わない。
- 手確認の仮想環境: Ubuntu 26.04 の仮想環境はリポジトリの外にイメージを置き、作者の実デスクトップの入力メソッドの設定に触れない。ホストとの文字の受け渡しは共有フォルダなど、リポジトリを変えない手段を手順に書く（LESSONS 031）。作者に返してもらう記録の形（入れる前の項・外す手順の各項を別の欄）を先に渡す（LESSONS 030）。
- E2E の安全: `CLAUDE.md` の「E2E の安全」と同じ。SIGTERM の E2E は隔離したハーネスの `restart_engine` を使う。
- build: コーダーにはコミットさせず、試しのファイルを作業ツリーに残させない（LESSONS 030）。final reviewer には gap の写しを sidecar に置かせない（LESSONS 031）。
- 統合: `gsd-path/M032` から `master` への PR（integration: pull-request）。

## Current state (brownfield only)

- **What exists**: ibus-sekka 0.1.0（zbus 5 で IBus の DBus を直接話す Rust のエンジン、libsekka v0.19.0 を rlib でリンク）は M029〜M031 で変換・候補・ページ・ガイド・Ctrl-X・単語登録・SandS・設定・失敗の知らせまで揃い、ルート CI の ibus-sekka と e2e-ibus（xdist）で走る。配布は無く、`ibus-sekka/` には README・`.github/`・`packaging/`・`flake.nix`・`.gitignore`・アイコンが無い。手確認用の `nix/ibus-sekka-dev.nix`（ルート flake の `packages.ibus-sekka-dev`、出力は `libexec/ibus-engine-sekka`・`share/ibus/component/sekka.xml`・`share/ibus-sekka/master-dict.db`）だけがある。`tools/mirror.sh`・`bump_version.py`・`test_docs_pairs.py` に ibus-sekka の枝が無い。`ibus-sekka/Cargo.lock` の `sekka` はルートの `[patch]` による path の項で、`bump_version.py libsekka` はこの lock を書き換えない。版 0.1.0 は `Cargo.toml` と `data/sekka.xml.in` の2か所にあり、component の `<homepage>` はモノレポの URL。エンジンは SIGTERM を扱わず、ユーザー辞書はバスが閉じたときにだけ保存する。`docs/usage.md` は fcitx5 版へ相対リンクし、`tools/tests/test_ibus_usage.py` がそれを縛る。倣う型は fcitx5-sekka の `release.yml`・`nix.yml`・`packaging/nfpm.yaml`・`flake.nix` と、windows-sekka の公開（`cargo update --workspace` の後に `--locked`、release の master-dict のジョブ）。
- **Must not break**: M029〜M031 の e2e-ibus、fcitx5 版と Windows 版と libsekka の既存のジョブと公開の流れ。
- **Doc-vs-code rulings**: inspect の文書の監査は 174 件すべて verified で、stale・NEEDS-USER は無い（新しい裁定なし）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- Ubuntu・Fedora の IBus の版の違いで、component の置き場所や表示が変わる（ROADMAP）
- Ubuntu 26.04 の IBus のエンジンの実例が `/usr/libexec` でない（Debian 系は `/usr/lib/ibus/` などの例がある）。plan で Ubuntu 26.04 の ibus のパッケージの配置を確かめる
- 公開 flake の `cargoLock` は git 依存の `outputHashes` か、libsekka の flake 入力を差し込む仕組みが要る（dev.nix をそのまま流用できない）
- Ubuntu 26.04 の仮想環境の作り方（イメージの入手と起動、ホストとの受け渡し）が今の手順書に無い。作者の手間が大きくなる
- SIGTERM を扱う手段（シグナルを受ける crate）を足すと依存が増える。`unsafe` を足さずに済む手段を選ぶ必要がある（憲章 I）
- 公開リポジトリの作成と初回の push は人の操作で、build の途中で作者に頼むことになる（M028 と同じ）

## Open questions

- None

## Corrections

<!-- Verbatim user corrections from playback and later phases. Append-only. -->
- C1 2026-12-22: 公開 libsekka v0.19.0 に `sekka_keysym_from_ibus_key` が無く（公開タグ f20ec80 の capi.rs に0件、M029 の 027fd1e で足した未公開の関数）、公開ミラーの ibus-sekka が v0.19.0 ではビルドできないことへの裁定: 「0.19.1 を出す (Recommended) — パッチ版なので SONAME は変わらず、PUBLISHING の規則で libsekka だけ出せる。T001 で版を上げ、ibus-sekka のタグを v0.19.1 にし、作者が wave 1 の途中で公開する。windows-sekka/Cargo.lock の版の行も変わる」。Constraints の「libsekka v0.19.0 は公開済みで、ibus-sekka はそのタグに git で依存する」と「libsekka・fcitx5-sekka・windows-sekka の版も変えない」は、libsekka を 0.19.1 に上げて公開し ibus-sekka を `v0.19.1` に依存させる、に改める（fcitx5-sekka・windows-sekka の版は変えない。windows-sekka は `Cargo.lock` の `sekka` の版の行だけが変わり、N6 の製品のコードの変更には当たらない）。
- C2 2026-12-22: 公開の後に古くなる CLAUDE.md と憲章の「ibus-sekka の公開ミラーは M032 で立ち上げる予定」への裁定: 「M032 で直す (Recommended) — M028 で windows-sekka について同じ文を直した前例どおり。憲章は表現の修正なので PATCH（6.6.0 → 6.6.1）、承認は milestone の PR で取る。T007 に足す」。
- C3 2026-12-24: 手確認（H4）で、リリース v0.1.0 の SVG が Ubuntu 26.04 で SVG と判定されず（`<svg` が 259 バイト目から始まり `application/xml` になる）`ibus-setup` にアイコンが出ないこと、GNOME 50 の「設定 → 入力ソース」はどの IBus エンジンのアイコンも表示しないことが分かった。それへの裁定: 「v0.1.0 で出荷、修正は後で (Recommended) — M032 は v0.1.0 のまま進め、SC3 は「一覧に出て足せる」だけにします。SVG の修正と「ibus-setup でアイコンが出ること」の確かめは issue に書き、次の版で行います。変換に影響がなく、今の手確認をそのまま続けられます。」SC3 の「アイコン付きで出て足せ」を「出て足せ」に改める。アイコンのファイルを入れ component の `<icon>` に絶対パスを書くことと、rpm・deb のコンテナでの確かめは変えない。SVG の修正は YuSabo90002/sekka-workspace の #68（ibus-sekka）、ほかの版の確かめは #69。
