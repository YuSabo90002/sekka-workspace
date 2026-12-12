---
id: T006
title: windows-sekka の初回公開とリリース v0.1.0 を記録し、作者の仮想環境での確かめを手順書に書き写す
wave: 3
deps: [T003, T004, T005]
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - PUBLISHING.md
  - windows-sekka/docs/manual-check.md
---

# T006 — windows-sekka の初回公開とリリース v0.1.0 を記録し、作者の仮想環境での確かめを手順書に書き写す

## Context

wave 2 の review の pass の後に、作者が空の public リポジトリ `YuSabo90002/windows-sekka` を作り、作者の承認の上で PUBLISHING.md の `## windows-sekka の初回公開`（T004）のとおりに初回公開する（PLAN の P3〜P5）: 英語の initial commit（`git commit-tree HEAD:windows-sekka`）を `pub/windows-sekka` として `master` に push → 公開側の ci（T002）が緑 → `pub/windows-sekka:refs/tags/v0.1.0` の push で release が `sekka-0.1.0-setup.exe` と `SHA256SUMS` を載せる。続けて作者が仮想環境で手順書の「M028 のリリースの確かめ」（T005）を打って報告する（P6）。この task は、その報告を手順書の合否の列と「M028 の記録」欄に書き写し（INTENT Constraints: 手確認の証拠は作者の報告をもとに手順書の記録欄〔md〕に書く、LESSONS 024・025）、`PUBLISHING.md` の「初回公開（済み）」に windows-sekka を足す。Verify は2つの surface（公開リポジトリの GitHub ページ、リリースのページ）と公開側の CI を gh で見る。orchestrator は P3〜P6 が済み、作者の報告と公開側の ci・release の run の URL がそろうまでこの task を dispatch しない。

## Approach

- 書き写すのは作者の報告だけ。報告に無い項目は「報告なし」と書き、推測で埋めない。否の行があれば否のまま書き、備考に作者の観察を書いて止まる（Verify が落ちる。orchestrator は NEEDS-USER として作者に返す）。SmartScreen の警告が出なかったときは「出なかった」と書いて合（E4）。
- 手順書: 「M028 のリリースの確かめ」の各行の合否と備考を埋め、`### M028 の記録` の各項目（日付・Windows のビルド番号・リリースの URL `https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0`・UAC の状態・M027 の版を削除したこと・SHA-256 の値〔`Get-FileHash` と `SHA256SUMS` の値、一致したこと〕・SmartScreen と Defender の反応・各行の合否・気づいたこと）を書く。公開側の release の run の URL と ci の run の URL を記録に足してよい。ほかの節（M023〜M027 の表と記録、T005 が書いた表の手順と期待）は変えない。期待の訂正が要るときは作者の言葉を引いて備考に書く（M027 T005 と同じ扱い）。
- `PUBLISHING.md`: 「初回公開（済み）」の節に windows-sekka を足す（libsekka・fcitx5-sekka の文は変えない）。`pub/windows-sekka` が公開リポジトリの現在の先頭を指し、ルート commit は `git rev-list --max-parents=0 pub/windows-sekka`、`mirror/windows-sekka` はモノレポ側の公開したコミットであることを、既存の確かめのコマンドの例に並べる。T004 が書いた `## windows-sekka の初回公開` の小節は変えない。
- N1・N2・N3（judgment、final review が見る）: 公開された README が全体で警告を切る手順を書かないこと、公開リポジトリの根に `LICENSE`・`DICTIONARY` があり setup.exe がそれを含むこと、公開の履歴が英語の initial commit とその後の英語のメッセージだけで、各コミットの木が windows-sekka の中身だけであること。この task の Verify は機械で見られる分（根のファイル、全コミットのメッセージが ASCII）を見る。
- この task の変更（手順書の記録）は windows-sekka のサブツリーを触るので、初回公開の後のコミットになる。公開ミラーへは ship の取り込みの後に `master` から `tools/mirror.sh windows-sekka --messages <dir> --push` で出す（PLAN の P7、成功基準に入らない）。この task では公開リモートに push しない。
- 文書は日本語。

## Interface contract

- リリース（T002 が作り、T003・T004・T006 が書く・確かめる）: タグ `v<版>`（`<版>` は `Cargo.toml` の `[workspace.package] version`）、Release の名前 `windows-sekka v<版>`、添付はちょうど `sekka-<版>-setup.exe` と `SHA256SUMS` の2つ、`SHA256SUMS` は `sha256sum` の出力の形（`<64 桁の16進>  sekka-<版>-setup.exe`）、ページは `https://github.com/YuSabo90002/windows-sekka/releases/tag/v<版>`、公開側の workflow はモノレポの `windows-sekka/.github/workflows/ci.yml`（`name: CI`）と `windows-sekka/.github/workflows/release.yml`（`name: Release`）で、公開リポジトリでは根の `.github/workflows/` の同じ名前。
- 手順書の形（T005 が書き、T006 が埋める）: 節 `## M028 のリリースの確かめ` の表は列 `| id | 手順 | 期待 | 合否 | 備考 |` で、行の id は `` `M028-SC2-<n>` ``（n は 1 からの連番、5 行以上）。合否の欄は `合` か `否`。記録の節は `### M028 の記録` で、項目は `日付`・`Windows のビルド番号（`winver`）`・`リリースの URL`・`UAC の状態`・`M027 の版を削除したこと`・`SHA-256 の値`・`SmartScreen・Defender の反応`・`各行の合否`・`気づいたこと`（各 `- <項目名>: ` で始まる行）。
- PUBLISHING.md の windows-sekka の初回公開の手順は節 `## windows-sekka の初回公開`（`## 初回公開（済み）` の後に置く。T004 が書き、T006 は変えずに `## 初回公開（済み）` に windows-sekka の記録を足す）。

## Intent coverage

- SC1
- SC2
- SC3

## Acceptance criteria

1. SC1: 公開リポジトリ `YuSabo90002/windows-sekka` の既定のブランチ `master` の根の `README.md` と `README.en.md` が、モノレポの `windows-sekka/README.md`・`windows-sekka/README.en.md` と1字も違わず（T003 の SC1 の中身と E1 がそのまま公開されている）、根に `LICENSE` と `DICTIONARY` がある（N2）。公開リポジトリのすべてのコミットのメッセージが ASCII だけ（N3 の機械で見られる分）。`PUBLISHING.md` の「初回公開（済み）」に windows-sekka（`pub/windows-sekka`・`mirror/windows-sekka`）がある。
2. SC2: 公開リポジトリのリリース `v0.1.0` の添付がちょうど `sekka-0.1.0-setup.exe` と `SHA256SUMS` で、取ってきた2つで `sha256sum -c SHA256SUMS` が通り、公開側の `release.yml` のタグ `v0.1.0` の run が success。手順書の「M028 のリリースの確かめ」の `M028-SC2-` の全行の合否が `合` で、`### M028 の記録` に日付（YYYY-MM-DD）・Windows のビルド番号・リリースの URL `https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0`・SmartScreen と Defender の反応（出なかったときは「出なかった」）が作者の報告のとおりに書かれている。
3. SC3: 公開リポジトリの `master` の先頭のコミットで、公開側の `ci.yml` の run が success（モノレポの `[patch]` なしで、`cargo update --workspace` の後に `--locked` で fmt・clippy・build・test）。

## Verify

```bash
set -e; export LC_ALL=C; R=YuSabo90002/windows-sekka; M=windows-sekka/docs/manual-check.md ; test "$(gh api "repos/$R/readme" --jq .path)" = README.md; gh api "repos/$R/contents/README.md" --jq .content | base64 -d | cmp - windows-sekka/README.md; gh api "repos/$R/contents/README.en.md" --jq .content | base64 -d | cmp - windows-sekka/README.en.md; gh api "repos/$R/contents/LICENSE" --jq .name | grep -qx LICENSE; gh api "repos/$R/contents/DICTIONARY" --jq .name | grep -qx DICTIONARY; ! gh api --paginate "repos/$R/commits?sha=master&per_page=100" --jq '.[].commit.message' | grep -q '[^[:print:][:space:]]'; H="$(git ls-remote "https://github.com/$R" refs/heads/master | cut -f1)"; test -n "$H"; test "$(gh run list --repo "$R" --workflow ci.yml --commit "$H" --json conclusion --jq '[.[] | select(.conclusion == "success")] | length')" -ge 1; test "$(gh release view v0.1.0 --repo "$R" --json assets --jq '[.assets[].name] | sort | join(",")')" = 'SHA256SUMS,sekka-0.1.0-setup.exe'; test "$(gh run list --repo "$R" --workflow release.yml --branch v0.1.0 --limit 1 --json conclusion --jq '.[0].conclusion')" = success; D="$(mktemp -d)"; gh release download v0.1.0 --repo "$R" --dir "$D"; (cd "$D" && sha256sum -c SHA256SUMS); python3 -c "import re; t=open('$M',encoding='utf-8').read(); s=t[t.index('## M028 のリリースの確かめ'):]; s=s[:s.index('## 記録欄')]; rows=[l for l in s.splitlines() if l.startswith('| \`M028-SC2-')]; assert len(rows)>=5, rows; bad=[l for l in rows if [c.strip() for c in l.split('|')][4]!='合']; assert not bad, bad; r=t[t.index('### M028 の記録'):]; r=r[:r.index('## 前提の記録')]; assert re.search(r'^- 日付: 20[0-9]{2}-[0-9]{2}-[0-9]{2}', r, re.M), 'date'; assert re.search(r'^- Windows のビルド番号.*: [0-9]{5}\.[0-9]+', r, re.M), 'build'; assert 'https://github.com/YuSabo90002/windows-sekka/releases/tag/v0.1.0' in r, 'url'"; python3 -c "t=open('PUBLISHING.md',encoding='utf-8').read(); s=t[t.index('## 初回公開（済み）'):]; s=s[:s.index('\n## ',1)]; assert 'pub/windows-sekka' in s and 'mirror/windows-sekka' in s, s"
```

Heavy: no

## Log

- 2026-12-12 — created by planner
