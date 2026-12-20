---
id: T007
title: 文書の監査の fix-doc（1〜4・9・13〜16）を直す — CLAUDE.md の英語コメントの規則に ibus-sekka、release-notes の README 参照、usage の Ctrl-X の送り仮名の例、Windows の settings.md の CI artifact
wave: 2
deps: []
status: done
agent: build_T007
base: 7768fa29262f5888365b74ba042686625376b3eb
worktree: null
task_branch: null
files:
  - CLAUDE.md
  - fcitx5-sekka/.github/release-notes.md
  - libsekka/.github/release-notes.md
  - fcitx5-sekka/docs/usage.md
  - fcitx5-sekka/docs/usage.en.md
  - windows-sekka/docs/usage.md
  - windows-sekka/docs/usage.en.md
  - windows-sekka/docs/settings.md
  - windows-sekka/docs/settings.en.md
---

# T007 — 文書の監査の fix-doc（1〜4・9・13〜16）を直す — CLAUDE.md の英語コメントの規則に ibus-sekka、release-notes の README 参照、usage の Ctrl-X の送り仮名の例、Windows の settings.md の CI artifact

## Context

inspect の文書の監査（DOCS-AUDIT の Remediation queue）の stale のうち、利用者が fix-doc と裁定したもの（User rulings、裁定の文: 「すべて fix-doc (Recommended) — どれも実装が正しく文書が古い。M030 の計画で task に入れて直す（planned: no でキューに載って plan で取り込む）」）をこの task で直す。IBus の手順書の 5〜8 は T004 が直し、10〜12 は accept-drift で触らない。どれも実装が正しく文書が古い。

- 1 `CLAUDE.md`「言語」の「公開サブツリー（`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`）内のコードコメントは英語」— 憲章 6.5.0 は `ibus-sekka/` も英語のコメントの公開サブツリーに含める。`ibus-sekka/` を足す。
- 2 `fcitx5-sekka/.github/release-notes.md` と 9 `libsekka/.github/release-notes.md`「build from source as described in the README ... use the flake in this repository (see the README)」— README を短い概要と `docs/` に分けたので、手順は各サブツリーの docs の build.md（ビルド、`fcitx5-sekka/docs/build.md`・`libsekka/docs/build.md`）と install.md（Nix と NixOS を含む入れ方、`fcitx5-sekka/docs/install.md`・`libsekka/docs/install.md`）にある。参照先をそれらに直す。
- 3 `fcitx5-sekka/docs/usage.en.md`・4 `fcitx5-sekka/docs/usage.md`・15 `windows-sekka/docs/usage.en.md`・16 `windows-sekka/docs/usage.md`「送り仮名付きの語は、読みを語幹と `*` で出す（感（かん*））」— libsekka のプロンプトは語に送り仮名を付けて `感じ（かん*）` と出す（INTENT E4 の `削除 感じ（かん*）を…`）。例を `感じ（かん*）` に直す。
- 13 `windows-sekka/docs/settings.en.md`・14 `windows-sekka/docs/settings.md`「`sekka-settings.exe` は、GitHub Actions の run の artifact `windows-sekka-x64` に入っている ... ダブルクリックして直接起こす」— 公開の利用者は setup.exe（M027）で入れ、スタートメニューの「Sekka の設定」から開く。CI の artifact から起こす道を消し、スタートメニュー（入口の exe は `C:\Program Files\Sekka\sekka-settings.exe`）を案内する。

## Approach

- 直すのは監査の行が指す文だけにし、ほかの文は変えない（release-notes の対応する版・ライセンスの節、usage の操作の表、settings の項目の表など）。release-notes の本文は GitHub の Release にそのまま出るので、相対リンクでなく公開リポジトリの docs の build.md・install.md（`fcitx5-sekka/docs/build.md` などの公開ミラーでの場所）を名指す（今の本文が libsekka の Releases を URL で書いている形に合わせる。書き方はコーダーが決める）。
- 日英の組（`usage.md` と `usage.en.md`、`settings.md` と `settings.en.md`）は同じ内容に保つ（憲章「基本方針」: 英語版は同じディレクトリの日本語版と同じ内容）。`tools/tests/test_docs_pairs.py`（見出しの列・表の行数・コードブロックの数・リンク）と `tools/tests/test_windows_readme.py`（settings の `%APPDATA%\Sekka\config.json` と docs へのリンク）、`tools/tests/test_public_workflows.py`・`tools/tests/test_readme_install.py`（release-notes の対応する版・`.deb` のファイル名・辞書のライセンス）が緑のままの形にする（見出し・表の行・コードブロックを増減しない）。
- settings の「起こし方」の節は、置き方と入れ替えの順を手確認の手順書（`windows-sekka/docs/manual-check.md` の準備 10・11）へ案内するリンクを、開発者向けとして残してよい（リンクが切れないこと）。Windows の手順書そのもの（10〜12 は accept-drift）は変えない。
- `CLAUDE.md` は「言語」の行の公開サブツリーの並びに `ibus-sekka/` を足すだけにする（ほかの節は変えない）。
- 文書は日本語（英語版の `*.en.md` と release-notes は英語のまま）。プロダクトのコードには触れない。

## Interface contract

None

## Intent coverage

- None

## Acceptance criteria

1. DOCS-AUDIT 1: `CLAUDE.md` の「言語」の行が `ibus-sekka/` を英語のコメントの公開サブツリーに含める。
2. DOCS-AUDIT 2・9: `fcitx5-sekka/.github/release-notes.md` と `libsekka/.github/release-notes.md` に「described in the README」「see the README」が無く、ビルドと Nix の入れ方の参照先が docs の build.md・install.md になっている。
3. DOCS-AUDIT 3・4・15・16: `fcitx5-sekka/docs/usage*.md` と `windows-sekka/docs/usage*.md` の Ctrl-X の送り仮名の例が `感じ（かん*）` で、`（感（かん*））` が残っていない。
4. DOCS-AUDIT 13・14: `windows-sekka/docs/settings*.md` に GitHub Actions の artifact `windows-sekka-x64` から起こす道が無く、スタートメニューの「Sekka の設定」（英語版は同じ内容）が起こし方として書かれている。
5. `tools/tests/test_docs_pairs.py`・`tools/tests/test_windows_readme.py`・`tools/tests/test_public_workflows.py`・`tools/tests/test_readme_install.py` と `tools/tests` の全体が緑。

## Verify

```bash
nix develop --command bash -c 'set -e
grep -qF "\`ibus-sekka/\`）内のコードコメントは英語" CLAUDE.md
for f in fcitx5-sekka/.github/release-notes.md libsekka/.github/release-notes.md; do
  if grep -qE "described in the README|see the README" "$f"; then echo "$f: README 参照が残っている" >&2; exit 1; fi
  grep -qF "docs/build.md" "$f"; grep -qF "docs/install.md" "$f"
done
for f in fcitx5-sekka/docs/usage.md fcitx5-sekka/docs/usage.en.md windows-sekka/docs/usage.md windows-sekka/docs/usage.en.md; do
  grep -qF "感じ（かん*）" "$f"
  if grep -qF "(感（かん*）)" "$f" || grep -qF "（感（かん*））" "$f"; then echo "$f: 古い例が残っている" >&2; exit 1; fi
done
for f in windows-sekka/docs/settings.md windows-sekka/docs/settings.en.md; do
  if grep -qF "windows-sekka-x64" "$f"; then echo "$f: CI の artifact の道が残っている" >&2; exit 1; fi
done
grep -qF "スタートメニュー" windows-sekka/docs/settings.md
grep -qiF "start menu" windows-sekka/docs/settings.en.md
python3 -m pytest -p no:cacheprovider tools/tests/test_docs_pairs.py tools/tests/test_windows_readme.py tools/tests/test_public_workflows.py tools/tests/test_readme_install.py
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
- 2026-12-20 — build_T007: DOCS-AUDIT 1（CLAUDE.md の言語の行に `ibus-sekka/`）、2・9（release-notes の README 参照を公開リポジトリの docs/build.md・docs/install.md の URL に）、3・4・15・16（usage 日英×2 の Ctrl-X の例を `感じ（かん*）` に）、13・14（settings 日英の起こし方から CI の artifact の道を消し、setup.exe で入れたスタートメニューの「Sekka の設定」を案内。manual-check.md の準備 10・11 へのリンクは開発者向けとして残す）を直した。見出し・表・コードブロックは増減なし。dispatch_driver verify: pass（指名の4ファイル 190 passed、tools/tests 全体 433 passed）。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_fcitx5_sekka_flake.py .......                           [ 40%]
  tools/tests/test_fetch_skkjisyo.py ...                                   [ 41%]
  tools/tests/test_ibus_manual_check.py ...........................        [ 47%]
  tools/tests/test_icon.py ............                                    [ 50%]
  tools/tests/test_libsekka_flake.py .....                                 [ 51%]
  tools/tests/test_mirror.py ................                              [ 55%]
  tools/tests/test_package_deps.py .............                           [ 58%]
  tools/tests/test_public_workflows.py ................................... [ 66%]
  .....                                                                    [ 67%]
  tools/tests/test_readme_install.py ..................................... [ 76%]
  .....                                                                    [ 77%]
  tools/tests/test_windows_dictionary.py ........                          [ 79%]
  tools/tests/test_windows_installer.py .........................          [ 84%]
  tools/tests/test_windows_public_workflows.py .....................       [ 89%]
  tools/tests/test_windows_publish.py ....                                 [ 90%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 433 passed in 3.83s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  ```
