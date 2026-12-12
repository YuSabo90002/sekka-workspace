---
id: T004
title: PUBLISHING.md に windows-sekka の公開を足し、憲章を 6.2.4 に改訂し、CLAUDE.md を公開ミラーのある形に直す
wave: 2
deps: [T001, T002]
status: done
agent: build_T004
base: bd2543809a23f121638ca6b66f05572e72dd2c55
worktree: null
task_branch: null
files:
  - PUBLISHING.md
  - .specify/memory/constitution.md
  - CLAUDE.md
  - tools/tests/test_readme_install.py
---

# T004 — PUBLISHING.md に windows-sekka の公開を足し、憲章を 6.2.4 に改訂し、CLAUDE.md を公開ミラーのある形に直す

## Context

公開の手順書 `PUBLISHING.md` は libsekka と fcitx5-sekka の2つだけを書く。SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」(2) のとおり、表・公開の順序・`mirror/*` タグに windows-sekka を足し、初回公開（公開リポジトリの作成は作者、`git remote add`、`git commit-tree HEAD:windows-sekka` の英語の initial commit、`pub/windows-sekka`・`mirror/windows-sekka`）を手順に書く。wave 3 の初回公開はこの手順のとおりに行う。憲章（`.specify/memory/constitution.md`、6.2.3）と `CLAUDE.md` は windows-sekka について「公開ミラーはまだ無く、M028 で立ち上げる予定」と書くので、公開ミラー `YuSabo90002/windows-sekka` で公開する（M028）形に直す。憲章 IV の Windows の数値には、M027 の初回の実測（ルート CI の run 48936185790、head 07ae984: サーバの Working Set とテスト用ホストの Sekka 有りと無しの差の和 43876 KiB ≒ 43.9MB〔MB は 1000 KiB〕・Activate 7.122ms・遅延の中央値 1.811ms と最大値 2.060ms）と、5MB 刻みの見直しの結果（上限は 45MB のまま。43.9MB を 5MB 刻みで切り上げると 45MB）を書き足す（INTENT Q7 (a)、PATCH 改訂 6.2.4、承認は milestone の PR のコメント）。数値の出どころは `windows-sekka/docs/manual-check.md` の「M027 の性能の記録」。

## Approach

- `PUBLISHING.md`:
  - 冒頭の「公開しているのは2つのサブディレクトリだけ」と表を3つにする（`windows-sekka/` → `YuSabo90002/windows-sekka`、public）。
  - 「初回公開」: libsekka・fcitx5-sekka の済みの記録はそのまま残し、windows-sekka の初回公開の手順を書く（作者が空の public リポジトリを作る〔README・LICENSE・.gitignore を足さない〕→ `git remote add windows-sekka-public https://github.com/YuSabo90002/windows-sekka.git` → `git commit-tree HEAD:windows-sekka` に英語のメッセージ〔`-m` か `-F`〕で親なしの commit → `git branch pub/windows-sekka <root>` → `git push windows-sekka-public pub/windows-sekka:refs/heads/master` → `git tag mirror/windows-sekka HEAD` → 公開側の ci の緑を待つ → `git push windows-sekka-public pub/windows-sekka:refs/tags/v<版>`）。secret は要らない（release は `GITHUB_TOKEN`）。「済み」の記録は wave 3 の T006 が足すので、この task は「初回公開（済み）」の見出しの下の libsekka・fcitx5-sekka の文を変えず、windows-sekka の手順を別の小節にする。
  - N3（judgment）: 公開の履歴にモノレポの日本語のメッセージや `windows-sekka/` の外のファイル（`.project/`・`tools/`・ルートの `.cargo/config.toml`）を出さない。手順は `git commit-tree HEAD:windows-sekka`（木はサブツリーだけ）と英語のメッセージ、`git subtree split --onto` を使わない、公開リモートは `--no-tags` で fetch する、を書く。
  - **ローカルのタグと公開のタグの名前の重なり**: モノレポにはローカルタグ `v0.1.0` が既にある（古い版）。windows-sekka のタグは必ず refspec `pub/windows-sekka:refs/tags/v<版>` で押し、`git push windows-sekka-public v<版>`・`--tags` を使わないことを書く（既存の「ローカルにタグを作らず refspec で直接押す」の注意を windows-sekka の例でも書く）。
  - 「2回目以降」: `tools/mirror.sh windows-sekka --messages <dir> --push` が使えること。
  - 「版の運用」: windows-sekka は自分の版を持ち、libsekka に5つの Cargo.toml の git 依存のタグ（`tag = "v<版>"`）で依存する。モノレポではルートの `.cargo/config.toml` の `[patch]` が手元の libsekka に差し替えるので、公開する前にタグを上げてよい（公開 libsekka にそのタグが無い間は公開 windows-sekka の CI は落ちる。libsekka を先に出す）。`python3 tools/bump_version.py windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]` の例と、自分の版は `Cargo.toml` の `[workspace.package]` と `Cargo.lock` の workspace の crate、`--libsekka` は5つのタグを書き換えること。SONAME の規則は無い。公開側の ci と release は `cargo update --workspace` で `sekka` の項だけを解き直してから `--locked`（`windows-sekka/Cargo.lock` はモノレポの path の項のまま1つ）。
  - 「公開の順序とタグ」: libsekka → fcitx5-sekka → windows-sekka の順。既存の手順の番号と文（`2. 公開 libsekka に軽量タグ`・`3. fcitx5-sekka を`、2 と 3 の間の flake.lock の段、`5. モノレポの mirror/* タグ`）と `test_PUBLISHING_のリリースの段` が見る字面を壊さずに、windows-sekka の公開（`--messages` 付きの `--push`、`pub/windows-sekka:refs/tags/v<版>`）を足し、`mirror/*` タグの push に `mirror/windows-sekka` を足す。windows-sekka の公開 CI（`ci.yml` は `master` の push・`v*` タグ・pull_request、`release.yml` は `v*` タグで check-version → 辞書 → setup.exe → Release に `sekka-<版>-setup.exe` と `SHA256SUMS`、再実行で重複しない、Release を手で作らない）を書く（T002 の Interface contract）。
  - **ガードと `mirror/*` タグ**: `mirror.sh --push` は HEAD を `mirror/<name>` にする。HEAD が未出荷の milestone のコミット（`.project/STATE.md` が shipped でない）だと、GSD Path の pre-push のガードは origin への `mirror/<name>` の push を止める（タグは許可の ref で通らない）。milestone の途中で bound branch から出したとき（M028 の windows-sekka の初回公開）は、取り込みの後に `master` で `mirror.sh <name> --messages <dir> --push` を打ち直してから `git push -f origin mirror/<name>` する、と書く。公開リモートへの push は公開のコミットが STATE を持たないのでガードに止められない。
- `.specify/memory/constitution.md`（6.2.3 → 6.2.4、PATCH）:
  - 基本方針の windows-sekka の説明の「公開ミラーはまだ無く、M028で立ち上げる予定。」と、構成図の `└── windows-sekka/` の行の「公開ミラーは M028 で立ち上げる予定」を、公開ミラー（`YuSabo90002/windows-sekka`、M028 で立ち上げた）で公開している形に直す。基本方針の冒頭の「windows-sekkaは公開ミラーで公開する」と、公開サブツリーのコメントを英語にする規定は変えない。
  - 原則 IV の Windows の箇条（「計測はM027で行い、初回の実測の後にLinuxと同じく5MB刻みで見直す。」）に、M027 の初回の実測（ルート CI の run 48936185790 の `[PERF]` の行: 和 43876 KiB ≒ 43.9MB・Activate 7.122ms・遅延の中央値 1.811ms・最大値 2.060ms）と、5MB 刻みの見直しの結果（上限 45MB のまま、Activate 200ms・遅延 100ms も変えない）を書き足す。数値の上限と指標は変えない。
  - 先頭の同期影響レポートを 6.2.3 → 6.2.4（PATCH、INTENT Q7 (a) の裁定「7a」）の内容に書き換え（変更した箇所、変更された原則: なし、テンプレート: CLAUDE.md を同じ task で更新）、保留TODO の行があれば今の状態に合わせる。
  - 末尾の版の行を `**Version**: 6.2.4 | **Ratified**: 2026-03-03 | **Last Amended**: <この task を書いた日、YYYY-MM-DD>` にする。
- `CLAUDE.md`: 構成の表の `windows-sekka/` の行の「公開ミラーはまだ無く、M028 で立ち上げる予定」を「公開ミラーあり」（libsekka・fcitx5-sekka の行と同じ言い方）に直す。版上げのコマンドの例に `python3 tools/bump_version.py windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]` を足す。構成の表の `tools/` の行と、ほかの規定は変えない。
- `tools/tests/test_readme_install.py`: `test_既存の文面は変わっていない` は `PUBLISHING.md` の base（e186de3）の行がすべて順に残ることを見る。windows-sekka を足すために書き換えざるを得ない行（「2つのサブディレクトリ」の文など、事実でなくなる行）だけを、その行の字面を名指した除外にする（除外は最小。ほかの行と README の検査は変えない）。`test_PUBLISHING_のリリースの段` は変えずに通す（通らないなら PUBLISHING の書き方を直す）。
- N4（judgment）: `libsekka/`・`fcitx5-sekka/`・`e2e/` に触れない。fcitx5-sekka の flake.lock は PUBLISHING.md のいつもの手順（別の PR で `master` へ）で入るので、この milestone の bound branch には載せない（PLAN「決めたこと」）。
- 文書は日本語（憲章「言語」）。

## Interface contract

- `tools/mirror.sh windows-sekka [--messages <dir>] [--push]`: リモート名 `windows-sekka-public`、push 先 `pub/windows-sekka:refs/heads/master`、タグ `mirror/windows-sekka`（既存の2つと同じ形。T001 が作り、T004 が PUBLISHING.md と CLAUDE.md に書く）。
- `python3 tools/bump_version.py [--root DIR] windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]`: 自分の版は `windows-sekka/Cargo.toml` の `[workspace.package] version` と `windows-sekka/Cargo.lock` の workspace の crate の版、`--libsekka` は5つの Cargo.toml のタグを書き換える（T001 が作り、T004 が PUBLISHING.md と CLAUDE.md に書く）。
- リリース（T002 が作り、T003・T004・T006 が書く・確かめる）: タグ `v<版>`（`<版>` は `Cargo.toml` の `[workspace.package] version`）、Release の名前 `windows-sekka v<版>`、添付はちょうど `sekka-<版>-setup.exe` と `SHA256SUMS` の2つ、`SHA256SUMS` は `sha256sum` の出力の形（`<64 桁の16進>  sekka-<版>-setup.exe`）、ページは `https://github.com/YuSabo90002/windows-sekka/releases/tag/v<版>`、公開側の workflow はモノレポの `windows-sekka/.github/workflows/ci.yml`（`name: CI`）と `windows-sekka/.github/workflows/release.yml`（`name: Release`）で、公開リポジトリでは根の `.github/workflows/` の同じ名前。
- PUBLISHING.md の windows-sekka の初回公開の手順は節 `## windows-sekka の初回公開`（`## 初回公開（済み）` の後に置く。T004 が書き、T006 は変えずに `## 初回公開（済み）` に windows-sekka の記録を足す）。

## Intent coverage

- None

## Acceptance criteria

1. `PUBLISHING.md` の表に `windows-sekka/` → `YuSabo90002/windows-sekka` があり、`## windows-sekka の初回公開` の小節が、作者による空の public リポジトリの作成・`git remote add windows-sekka-public https://github.com/YuSabo90002/windows-sekka.git`・`git commit-tree HEAD:windows-sekka` の英語の initial commit・`pub/windows-sekka`・`git push windows-sekka-public pub/windows-sekka:refs/heads/master`・`mirror/windows-sekka`・CI の緑の後の `pub/windows-sekka:refs/tags/v<版>` を、この順に書く。`--no-tags`・`git subtree split --onto` を使わないこと・ローカルタグ `v0.1.0` との重なり（`--tags` や `git push windows-sekka-public v<版>` を使わない）・ガードと `mirror/*` タグの扱いを書く（N3）。
2. `PUBLISHING.md` の「版の運用」「公開の順序とタグ」に windows-sekka（`bump_version.py windows-sekka`、`cargo update --workspace` の後の `--locked`、libsekka → fcitx5-sekka → windows-sekka、公開側の ci と release、`mirror/windows-sekka`）があり、既存の libsekka・fcitx5-sekka の手順の文は変わらない。`tools/tests/test_readme_install.py` が緑（除外は事実でなくなった行の字面だけ）。
3. 憲章の版の行が `**Version**: 6.2.4` で、HTML コメントの外に「公開ミラーはまだ無」が無く、基本方針と構成図の windows-sekka が公開ミラー `YuSabo90002/windows-sekka` を書く。原則 IV の Windows の箇条が M027 の初回の実測（43.9MB・7.122ms・中央値 1.811ms・最大値 2.060ms、run 48936185790）と、見直しの結果（上限 45MB のまま）を書き、数値の上限（45MB・200ms・100ms）は変わらない。同期影響レポートが 6.2.3 → 6.2.4。
4. `CLAUDE.md` に「公開ミラーはまだ無く」が無く、`windows-sekka/` の行が公開ミラーありを書き、版上げのコマンドに `bump_version.py windows-sekka` がある。`libsekka/`・`fcitx5-sekka/`・`e2e/` は base 79c54f9 から変わらない。

## Verify

```bash
set -e; export LC_ALL=C; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_readme_install.py ; P=PUBLISHING.md ; for s in 'YuSabo90002/windows-sekka' '## windows-sekka の初回公開' 'git remote add windows-sekka-public https://github.com/YuSabo90002/windows-sekka.git' 'git commit-tree HEAD:windows-sekka' 'pub/windows-sekka:refs/heads/master' 'pub/windows-sekka:refs/tags/v' 'mirror/windows-sekka' 'bump_version.py windows-sekka' 'cargo update --workspace' '--no-tags'; do grep -qF -- "$s" "$P"; done; C=.specify/memory/constitution.md; grep -qF '**Version**: 6.2.4' "$C"; python3 -c "import re,sys; t=re.sub(r'<!--.*?-->','',open('$C',encoding='utf-8').read(),flags=re.S); assert '公開ミラーはまだ無' not in t; assert 'YuSabo90002/windows-sekka' in t; assert '43.9MB' in t and '48936185790' in t and '45MB' in t, 'IV'"; ! grep -qF '公開ミラーはまだ無' CLAUDE.md; grep -qF 'bump_version.py windows-sekka' CLAUDE.md; git diff --quiet 79c54f981b7b944c39fd604ec3f123fdf7a649ba -- libsekka fcitx5-sekka e2e
```

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T004: PUBLISHING.md に windows-sekka を足した（表の行、`## windows-sekka の初回公開` の節〔空の public リポジトリ→`git remote add`→`git commit-tree HEAD:windows-sekka` の英語の initial commit→`pub/windows-sekka`→`master` へ push→`mirror/windows-sekka`→CI の緑→`pub/windows-sekka:refs/tags/v<版>`、`--no-tags`・`subtree split --onto` を使わない・ローカルタグ `v0.1.0` との重なり・ガードと `mirror/*` タグ〕、「2回目以降」の `<name>`、「版の運用」の git 依存のタグ・`[patch]`・`cargo update --workspace` の後の `--locked`・`bump_version.py windows-sekka`、「公開の順序とタグ」の手順 6〜8 と公開側の ci・release）。既存の libsekka・fcitx5-sekka の手順の文は変えていない。憲章を 6.2.4 に（同期影響レポート、基本方針と構成図の公開ミラー、IV に M027 の実測〔run 48936185790、43.9MB・7.122ms・1.811ms・2.060ms〕と見直しの結果〔45MB のまま、200ms・100ms も不変〕、版の行）。CLAUDE.md の windows-sekka の行を「公開ミラーあり」に、版上げの例に windows-sekka を足した。test_readme_install.py は e186de3 の PUBLISHING.md の2行（「private」「2つのサブディレクトリ」）だけを `REWORDED` で字面で除いた。
- 2026-12-12 — build_T004: モノレポが 2026-12-12 に public になったので、PUBLISHING.md の古い文を最小限直した: 冒頭の「（`sekka-workspace`、private）」（上の除外の1行）と、「PR の取り込み」の「private のままでは rulesets も使えないので」（e186de3 に無い行）を、ブランチ保護も rulesets も設定していない旨に。憲章・CLAUDE.md には private の記述は無かった。
- 2026-12-12 — build_T004: Verify を primary worktree で実行し pass（pytest 40 passed、grep と憲章の python の検査、`git diff --quiet 79c54f9 -- libsekka fcitx5-sekka e2e` すべて通過、終了コード 0）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t004-verify): pass, exit 0; output tail:
  ```
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........................................                                 [100%]
  40 passed in 0.05s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t004-verify' is dirty
  ```
