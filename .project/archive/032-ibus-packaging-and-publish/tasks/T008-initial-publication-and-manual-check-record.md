---
id: T008
title: ibus-sekka の初回公開とリリース v0.1.0 を gh で確かめて PUBLISHING.md に記録し、作者の Ubuntu 26.04 での手確認の記録を手順書の M032 の表と記録欄にそのまま写す
wave: 3
deps: [T005, T006, T007]
status: done
agent: build_T008
base: 7be596590835fee68d65968a7621167ec01f8985
worktree: null
task_branch: null
files:
  - PUBLISHING.md
  - ibus-sekka/docs/manual-check.md
  - tools/tests/test_ibus_manual_check.py
  - e2e-ibus/test_word_registration.py
  - e2e-ibus/test_config.py
---

# T008 — ibus-sekka の初回公開とリリース v0.1.0 を gh で確かめて PUBLISHING.md に記録し、作者の Ubuntu 26.04 での手確認の記録を手順書の M032 の表と記録欄にそのまま写す

## Context

wave 2 の review の pass の後、作者が H3（空の public リポジトリ `YuSabo90002/ibus-sekka` の作成、secret `CACHIX_AUTH_TOKEN` の登録、T007 の PUBLISHING.md のとおり `git commit-tree HEAD:ibus-sekka` の初回公開、公開 CI・Nix が `master` で緑、`pub/ibus-sekka:refs/tags/v0.1.0` の push、Release の run が緑）と H4（Ubuntu 26.04 の仮想環境でリリースの deb を入れて手順書の M032 の行を打ち、`#### 作者の返答の形` のとおりに `wip/m032-ci` の draft PR のコメントに貼る）を済ませる（PLAN.md「公開の順序」）。この task は、3つの surface（公開リポジトリの GitHub ページ＝SC1、リリースのページ＝SC2、テキストエディタ＝SC3）の証拠をそろえる: 公開側の状態を gh で確かめ、作者の記録を手順書に写し（INTENT E6: 検証役は手で確かめる環境に届かないので、作者が記録欄に書いた結果と PR のコメントが証拠、LESSONS 023・024・030）、`PUBLISHING.md` の「初回公開（済み）」に ibus-sekka を足す（M028 T006 と同じ）。dispatch の前提: 作者の記録（M032 の各行の合否と備考、日付・Ubuntu・IBus・GNOME の版・リリースの URL・deb のファイル名・`sha256sum -c` の結果・マスター辞書のパス・PR のコメントの URL・入れる前の2項・外す手順の4項・気づいたこと）と、公開側の ci・nix・release の run の URL がオーケストレーターから brief に渡されていること。

## Approach

- 写すのは作者の記録の文だけ。観察を作らない・合否を推し量らない。記録に欠けがあれば（行の合否が無い、URL が無い、外す手順のどれかが無いなど）、その欄を埋めずに NEEDS-ORCHESTRATOR で止まる（LESSONS 030）。「否」の行もそのまま写す（final review が not-met として patch に回す。この task は直さない）。
- 手順書: `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` の表の各行の合否と備考を埋め、`### M032 の記録` の各項目（Interface contract）を埋める。`#### 作者の返答の形` の block は空の形のまま残す。M029〜M031 の行・記録・T007 が書いた手順と期待は、次の IC-1 のほかは変えない。期待の訂正が要るときは作者の言葉を引いて備考に書く。書き方は `tools/tests/test_ibus_manual_check.py` の抜き出しの規則に合わせ、64 桁の16進（SHA-256 の値）は写さず `sha256sum -c` の結果の文を写す（LESSONS 028）。表の値に `|` を入れない。表の id は、T007 が書いた手順書のとおり backtick なし（`| M032-PK-1 |`）のまま変えない。
- INTENT C3（SC3 の「アイコン付きで出て足せ」を「出て足せ」に改める裁定）: 手順書の `M032-IC-1` の期待から「アイコン付きで」を外し、GNOME 50 の一覧は日本語の段を出さず1つのリストに `Japanese (sekka)` と出ることがあることと、アイコンの表示は確かめの対象にしないこと（sekka-workspace の #68）を1文で足す。`M032-E9-1` の期待は変えない。`tools/tests/test_ibus_manual_check.py` の `test_m032_table_rows_content` の IC-1 の検査を、期待に「アイコン付き」が無く「Sekka」と「#68」があることに改め、docstring も合わせる。
- 説明文の直し（wave 1 の review の warning、T002 で古くなった）: `e2e-ibus/test_word_registration.py` と `e2e-ibus/test_config.py` の docstring の「エンジンは SIGTERM を捕まえない」の文を、エンジンは SIGTERM・SIGINT でユーザー辞書を保存して終わり（M032 T002）、再起動をまたいで残ることは `e2e-ibus/test_sigterm_save.py` が確かめる、という事実に直す。docstring のほかは変えない。
- 作者の記録の「マスター辞書のパス」は「記録したが残っていない」と書かれている（answer.txt を写す前に仮想環境ごと消したため）。欠けとして止まらず、そのまま写す。PR のコメントの URL は空なので、オーケストレーターが渡す URL を埋める。
- N4（judgment: 「手確認は Ubuntu 26.04 の仮想環境だけで行い、手順書に入れる前の設定と外す手順（仮想環境のイメージを消す）を持つ」）: 記録の外す手順の4項が、入力ソースの一覧が戻ったこと・パッケージを外したこと・仮想環境を止めたこと・イメージと ISO と共有フォルダを消したことを書いているかを見て、書いていなければ NEEDS-ORCHESTRATOR で止まる。
- `tools/tests/test_ibus_manual_check.py`: E6 の記録の検査を足す — M032 の各行の合否が「合」か「否」で空でない、`### M032 の記録` の日付（`YYYY-MM-DD`）・Ubuntu の版（`26.04` を含む）・IBus の版・GNOME の版・リリースの URL（`https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0`）・deb のファイル名・`sha256sum -c` の結果（`OK` を含む）・PR のコメントの URL（`https://github.com/YuSabo90002/sekka-workspace/pull/` で始まる）・入れる前の2項・外す手順の4項の値が空でない。T004・T007 の検査と M029〜M031 の記録の検査は緑のまま。
- `PUBLISHING.md`: 「初回公開（済み）」の節に ibus-sekka（初回公開の日付、元のモノレポの commit、初回の commit、`pub/ibus-sekka`・`mirror/ibus-sekka`、タグ `v0.1.0`）と、既存の確かめのコマンドの例に ibus-sekka の3行を足す。T007 が書いた `## ibus-sekka の初回公開` の小節と、ほかのサブツリーの文は変えない。値はオーケストレーターから渡された事実と `git rev-list --max-parents=0 pub/ibus-sekka`・`git rev-parse mirror/ibus-sekka` の手元の結果だけ。
- N2・N3（judgment、final review が見る）: 公開リポジトリの根に `LICENSE` と `DICTIONARY` があり、deb・rpm がそれを含むこと（N2）、公開の履歴の各コミットの木が `ibus-sekka/` の中身だけであること（N3）。この task の Verify は機械で見られる分（根のファイル、初回の commit が親を持たない、根に `.project`・`tools`・`.cargo`・`nix` が無い）を見る。
- この task の変更（手順書の記録・PUBLISHING.md）は初回公開の後のコミットになる。公開ミラーへは ship の取り込みの後に `master` から `tools/mirror.sh ibus-sekka --push` で出す（PLAN.md の H5、成功基準に入らない）。この task では公開リモートにも origin にも push しない。
- 文書は日本語。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- C4: 公開の workflow とリリース（T005 が定める。T007・T008 が使う） -->

- 公開リポジトリの根の `.github/workflows/ci.yml`（`name: CI`、`master` の push・`v*` タグの push・`master` への pull_request、`cargo update --workspace` の後に `--locked` で fmt・clippy・build・test）、`ibus-sekka/.github/workflows/release.yml`（`name: Release`、`v*` タグの push だけ、ジョブ `check-version` → `packages` → `install-check` → `release`）、`ibus-sekka/.github/workflows/nix.yml`（`name: Nix`、`master` の push・`v*` タグの push・pull_request、Cachix `sekka` に push、PR では push しない、secret `CACHIX_AUTH_TOKEN`）。
- リリース: タグ `v<版>`（`<版>` は Cargo.toml の `[package]` の `version` と `ibus-sekka/data/sekka.xml.in` の `<version>`）、Release の名前 `ibus-sekka v<版>`、本文 `ibus-sekka/.github/release-notes.md`、添付はちょうど `ibus-sekka_<版>-1.ubuntu26.04_amd64.deb`・`ibus-sekka-<版>-1.fc44.x86_64.rpm`・`ibus-sekka-<版>-1.fc45.x86_64.rpm`・`SHA256SUMS`（`sha256sum` の出力の形）の4つ。ページは `https://github.com/YuSabo90002/ibus-sekka/releases/tag/v<版>`。同じタグの再実行は既存の Release を更新し同じ名前の添付を置き換える。

<!-- C5: 手順書の M032 の節と記録欄（T007 が定める。T008 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## M032 の確かめ（Ubuntu 26.04 とリリースの deb）` の確認の表は列 `| id | 手順 | 期待 | 合否 | 備考 |` で、行の id は `` `M032-PK-1` ``・`` `M032-PK-2` ``・`` `M032-IC-1` `` と、既存の `## 確認の表` の全行の id に `M032-` を付けたもの（`M032-E9-1`〜`M032-M031-NT-1`、既存の表と同じ順）。合否と備考は T007 では空で、T008 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` の `### M032 の記録` は項目 `- 日付:`・`- Ubuntu の版（/etc/os-release の PRETTY_NAME）:`・`- IBus の版（ibus version）:`・`- GNOME の版（gnome-shell --version）:`・`- リリースの URL:`・`- deb のファイル名:`・`- deb の SHA256SUMS の確かめ（sha256sum -c の結果）:`・`- マスター辞書のパス（/proc の maps）:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順: 入力ソースの一覧が元に戻ったか:`・`- 外す手順: パッケージを外したか:`・`- 外す手順: 仮想環境を止めたか:`・`- 外す手順: ディスクのイメージと ISO と共有フォルダを消したか:`・`- 気づいたこと:` を1行ずつ持つ（T007 では値は空）。
- 同じ節に `#### 作者の返答の形` を置き、作者が PR のコメントにそのまま貼って埋める fenced code block（M032 の各行の `<id>: 合否= / 備考=` の行と、上の記録の項目を1行ずつ）を持つ。

## Intent coverage

- SC1
- SC2
- SC3

## Acceptance criteria

1. SC1: 公開リポジトリ `YuSabo90002/ibus-sekka` の既定のブランチ `master` の根の `README.md`・`README.en.md`・`ibus-sekka/docs/usage.md`・`ibus-sekka/docs/usage.en.md` がモノレポの同じファイルと1字も違わず（T006 の SC1・E1・E2 の中身がそのまま公開されている）、根に `LICENSE`・`DICTIONARY` があり（N2）、根に `.project`・`tools`・`.cargo`・`nix` が無く、最初のコミットが親を持たない（N3 の機械で見られる分）。`PUBLISHING.md` の「初回公開（済み）」に ibus-sekka（`pub/ibus-sekka`・`mirror/ibus-sekka`）がある。
2. SC2: 公開リポジトリのリリース `v0.1.0` の添付がちょうど `SHA256SUMS`・`ibus-sekka-0.1.0-1.fc44.x86_64.rpm`・`ibus-sekka-0.1.0-1.fc45.x86_64.rpm`・`ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb` で、取ってきた4つで `sha256sum -c SHA256SUMS` が通り、`release.yml` のタグ `v0.1.0` の run（install-check の Fedora のコンテナでの入れた確かめを含む、SC3 の rpm の分）が success、`master` の先頭のコミットで `ci.yml` と `nix.yml` の run が success。
3. SC3・E6（held-out、裁定は「作者が Ubuntu 26.04 の仮想環境でリリースの deb を入れ、手順書の全項目を打ち、記録欄に結果（日付・Ubuntu と IBus と GNOME の版・deb の SHA-256 の一致・各行の合否・リリースの URL・入れる前の設定と外す手順の各項を別の欄で）を書き、PR のコメントにも貼る。検証役は手で確かめる環境に届かない（M029〜M031 と同じ形、LESSONS 030）」）: `ibus-sekka/docs/manual-check.md` の M032 の表の全行の合否と備考と `### M032 の記録` の各項目が作者の記録どおりに埋まり、`tools/tests/test_ibus_manual_check.py` が全行の合否が「合」か「否」で、記録の日付・版・リリースの URL・deb のファイル名・`sha256sum -c` の結果・PR のコメントの URL・入れる前の2項・外す手順の4項が空でないことを確かめて緑。`M032-IC-1` の期待が INTENT C3 のとおり（アイコンの表示を求めない）。`tools/tests` の全体が緑。
4. `e2e-ibus/test_word_registration.py` と `e2e-ibus/test_config.py` に「SIGTERM を捕まえ」ないという文が無く、変更は docstring だけ。

## Verify

```bash
set -e
R=YuSabo90002/ibus-sekka
for f in ibus-sekka/README.md ibus-sekka/README.en.md ibus-sekka/docs/usage.md ibus-sekka/docs/usage.en.md; do gh api "repos/$R/contents/${f#ibus-sekka/}" --jq .content | base64 -d | cmp - "$f"; done
for f in LICENSE DICTIONARY flake.nix Cargo.toml; do gh api "repos/$R/contents/$f" --jq .name | grep -qxF "$f"; done
if gh api "repos/$R/contents" --jq '.[].name' | grep -qxE '\.project|tools|\.cargo|nix'; then exit 1; fi
test "$(gh api --paginate "repos/$R/commits?sha=master&per_page=100" --jq '.[] | select((.parents | length) == 0) | .sha' | wc -l)" -eq 1
H="$(git ls-remote "https://github.com/$R" refs/heads/master | cut -f1)"
test -n "$H"
test "$(gh run list --repo "$R" --workflow ci.yml --commit "$H" --json conclusion --jq '[.[] | select(.conclusion == "success")] | length')" -ge 1
test "$(gh run list --repo "$R" --workflow nix.yml --commit "$H" --json conclusion --jq '[.[] | select(.conclusion == "success")] | length')" -ge 1
test "$(gh release view v0.1.0 --repo "$R" --json assets --jq '[.assets[].name] | sort | join(",")')" = 'SHA256SUMS,ibus-sekka-0.1.0-1.fc44.x86_64.rpm,ibus-sekka-0.1.0-1.fc45.x86_64.rpm,ibus-sekka_0.1.0-1.ubuntu26.04_amd64.deb'
test "$(gh run list --repo "$R" --workflow release.yml --branch v0.1.0 --limit 1 --json conclusion --jq '.[0].conclusion')" = success
(cd "$(mktemp -d)" && gh release download v0.1.0 --repo "$R" && sha256sum -c SHA256SUMS)
grep -q "pub/ibus-sekka" PUBLISHING.md
grep -q "mirror/ibus-sekka" PUBLISHING.md
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py
for id in PK-1 PK-2 IC-1 E9-1 SC4-1 SC5-1 M030-CW-1 M030-ED-5 M031-RG-1 M031-NT-1; do grep -qE "^\| M032-$id \|.*\| (合|否) \|" ibus-sekka/docs/manual-check.md; done
sed -n "/^### M032 の記録/,/^#### 作者の返答の形/p" ibus-sekka/docs/manual-check.md > /tmp/t008-m032-record.txt
grep -qE "^- 日付: 20[0-9]{2}-[0-9]{2}-[0-9]{2}" /tmp/t008-m032-record.txt
grep -qF "https://github.com/YuSabo90002/ibus-sekka/releases/tag/v0.1.0" /tmp/t008-m032-record.txt
grep -qE "^- PR のコメントの URL: https://github.com/YuSabo90002/sekka-workspace/pull/[0-9]+#issuecomment-[0-9]+" /tmp/t008-m032-record.txt
grep -qE "^- Ubuntu の版.*26\.04" /tmp/t008-m032-record.txt
grep -qE "^- 外す手順: ディスクのイメージと ISO と共有フォルダを消したか: .+" /tmp/t008-m032-record.txt
rm -f /tmp/t008-m032-record.txt
if grep -E "^\| M032-IC-1 \|" ibus-sekka/docs/manual-check.md | cut -d"|" -f4 | grep -q "アイコン付き"; then exit 1; fi
if grep -n "SIGTERM を捕まえ[なず]" e2e-ibus/test_word_registration.py e2e-ibus/test_config.py; then exit 1; fi
python3 -c "import ast, sys; [ast.parse(open(f, encoding=\"utf-8\").read()) for f in sys.argv[1:]]" e2e-ibus/test_word_registration.py e2e-ibus/test_config.py
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-22 — created by planner
- 2026-12-24 — build の直し: INTENT C3 で IC-1 の期待を改め、古い SIGTERM の説明文2か所と、表の行の形に合わない Verify を直した。`set -e` の下で落ちない `! grep` を `if …; then exit 1; fi` に直した。
- 2026-12-24 — coder: 作者の記録（PR #67 のコメント）を手順書の M032 の表の23行と記録の16項目に写し、IC-1 の期待を INTENT C3 に合わせた。E6 の記録の検査2件を足し、PUBLISHING.md の「初回公開（済み）」に ibus-sekka を足し、e2e-ibus の docstring 2か所を直した（docstring のほかは AST が同じ）。マスター辞書のパスは作者の記録どおり「記録したが残っていない」。Verify（dispatch_driver verify）は pass（tools/tests 565 passed、リリースの3つのパッケージの sha256sum -c は OK）。
- 2026-12-23 — orchestrator Verify (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_publishing.py .......                              [ 55%]
  tools/tests/test_ibus_readme.py ..............                           [ 58%]
  tools/tests/test_ibus_usage.py .......                                   [ 59%]
  tools/tests/test_icon.py ..............                                  [ 61%]
  tools/tests/test_libsekka_flake.py .....                                 [ 62%]
  tools/tests/test_mirror.py .................                             [ 65%]
  tools/tests/test_package_deps.py .............                           [ 68%]
  tools/tests/test_public_workflows.py ................................... [ 74%]
  .....                                                                    [ 75%]
  tools/tests/test_readme_install.py ..................................... [ 81%]
  .....                                                                    [ 82%]
  tools/tests/test_windows_dictionary.py ........                          [ 84%]
  tools/tests/test_windows_installer.py .........................          [ 88%]
  tools/tests/test_windows_public_workflows.py .....................       [ 92%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 565 passed in 4.11s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  ```
- 2026-12-23 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  .....                                                                    [ 82%]
  tools/tests/test_windows_dictionary.py ........                          [ 84%]
  tools/tests/test_windows_installer.py .........................          [ 88%]
  tools/tests/test_windows_public_workflows.py .....................       [ 92%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 565 passed in 3.85s ==============================
  /nix/store/lpry8ayxwj55llf6yqin8dx9vs72xli0-nixos-vm.drvwarning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.q0E1TRLzAA/ibus-sekka?lastModified=1798039900&narHash=sha256-wqBF8r0cVhcNGX%2B1zsKyXnWrUQRnD1e4Cry01uqvdzA%3D' (2026-12-23)
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  warning: not writing modified lock file of flake 'git+file:///home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify':
  • Updated input 'ibus-sekka':
      'path:./ibus-sekka'
    → 'path:/tmp/tmp.q0E1TRLzAA/ibus-sekka?lastModified=1798039900&narHash=sha256-wqBF8r0cVhcNGX%2B1zsKyXnWrUQRnD1e4Cry01uqvdzA%3D' (2026-12-23)
  ```
- 2026-12-23 — orchestrator regression Verify of T007 (sidecar gsd-path-verify/task-t008-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_publishing.py .......                              [ 55%]
  tools/tests/test_ibus_readme.py ..............                           [ 58%]
  tools/tests/test_ibus_usage.py .......                                   [ 59%]
  tools/tests/test_icon.py ..............                                  [ 61%]
  tools/tests/test_libsekka_flake.py .....                                 [ 62%]
  tools/tests/test_mirror.py .................                             [ 65%]
  tools/tests/test_package_deps.py .............                           [ 68%]
  tools/tests/test_public_workflows.py ................................... [ 74%]
  .....                                                                    [ 75%]
  tools/tests/test_readme_install.py ..................................... [ 81%]
  .....                                                                    [ 82%]
  tools/tests/test_windows_dictionary.py ........                          [ 84%]
  tools/tests/test_windows_installer.py .........................          [ 88%]
  tools/tests/test_windows_public_workflows.py .....................       [ 92%]
  tools/tests/test_windows_publish.py ....                                 [ 92%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 565 passed in 3.85s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t008-verify' is dirty
  ```
