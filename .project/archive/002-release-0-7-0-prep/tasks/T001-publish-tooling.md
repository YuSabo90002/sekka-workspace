---
id: T001
title: mirror.sh に公開用メッセージの指定を足し、commitlint を GSD Path の件名に対応させ、公開手順・CLAUDE.md・憲章を直す
wave: 1
deps: []
status: done
agent: build_T001
base: 844fd82bd6b09c1d7f0f0ca404658147946abe7b
worktree: null
task_branch: null
files:
  - tools/mirror.sh
  - tools/commitlint.py
  - tools/tests/test_mirror.py
  - tools/tests/test_commitlint.py
  - .github/workflows/ci.yml
  - PUBLISHING.md
  - CLAUDE.md
  - .specify/memory/constitution.md
---

# T001 — mirror.sh に公開用メッセージの指定を足し、commitlint を GSD Path の件名に対応させ、公開手順・CLAUDE.md・憲章を直す

## Context

`tools/mirror.sh <prefix> [--push]` は `mirror/<prefix>..HEAD` のうちサブツリーに触れたコミットを `pub/<prefix>` の上に1本ずつ再生し、メッセージ・author・author date をそのまま写す。GSD Path のコミット件名は日本語（`T001: …`）なので、そのまま `--push` すると日本語が公開履歴に出る（DOCS-AUDIT #1・#2）。M001 は手作業で `git commit-tree` に英語メッセージを渡して公開した。ルート CI（`.github/workflows/ci.yml` の `commitlint` ジョブ）は `^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?: .+` だけを通すので、Path の件名（`T###:`・`plan:`・`ship:`・`integrate:`）で毎回失敗する（#4・#9）。憲章 `.specify/memory/constitution.md` には実在しない `libsekka/c_tests/`（#5）、誤った `-DGOOGLETEST=on`（#6、正しくは `-DENABLE_TEST=ON`）、CI に無い clang-format・clang-tidy のゲート（#7）、`###-feature-name`・main の開発ワークフロー（#8）、例外の無い Conventional Commits（#9）が残る。CLAUDE.md は検証コマンドの正を `.project/plan/PLAN.md` とだけ書き、計画の無い期間に辿れない（#3）。

## Approach

- `tools/mirror.sh` の引数を `tools/mirror.sh <prefix> [--messages <dir>] [--push]`（順不同でよい）にする。`<dir>/<モノレポのコミットの完全な SHA>.txt` があればその内容をメッセージにし、author 名・メール・日時は元のコミットのものを使う（現行と同じ GIT_AUTHOR_* の渡し方）。
- 再生する前に、再生対象の全コミットについてメッセージを決める。指定ファイルが無く元のメッセージ（件名か本文）に ASCII 以外のバイトが1つでもあるコミット、または指定ファイルが空（空白のみ）のコミットがあれば、その SHA をすべて stderr に出して 0 以外で終わり、`pub/<prefix>` もタグも変えない（E1〜E3）。ASCII だけのメッセージでファイルが無いコミットは元のまま（E4）。既存の再開の仕組み（`pub/<prefix>` の tree と一致するところから再開）は残す（E5）。`--push` が無いときは push もタグ更新もしない（N1）。
- commitlint の判定は `tools/commitlint.py` の1か所に置く。コミットの範囲（CI では base ブランチから HEAD まで）を引数に取り、`git log --no-merges --format=%s` の各件名を判定し（GitHub が作る merge commit は PR の範囲に入らないので対象外）、不合格の件名を出して 0 以外で終わる。通すのは Conventional の11種類（任意の `(scope)`）、`plan`・`ship`・`integrate`（任意の `(scope)`）、`T` + 数字ちょうど3桁 + `: `（E6）。`.github/workflows/ci.yml` の `commitlint` ジョブはこのスクリプトを呼ぶ形にする。ジョブを外したり、何でも通す形にしない（N2）。
- テストは `tools/tests/` に pytest で置く。`test_mirror.py` は `tmp_path` に一時の git リポジトリ（`libsekka/` サブツリー、`pub/libsekka` ブランチ、`mirror/libsekka` タグ、bare リポジトリを指す `libsekka-public` remote）を作り、`tools/mirror.sh` を subprocess で実行する。`test_commitlint.py` は `tools/commitlint.py` の判定関数を import するか subprocess で呼び、モノレポの `af0ddd7..4dd6b58` の件名がすべて通ること（`git -C <repo root> log` で読む）と、規則に合わない見本（`T12: x`・`T0001: x`・`Plan: x`・`update stuff`）が弾かれることを確かめる。テストの名前・コメントは日本語でよい（`tools/` は公開サブツリーではない）。スクリプトのコメントは既存の mirror.sh に合わせて英語。
- PUBLISHING.md: 「モノレポのメッセージは日本語、公開には `--messages` で英語メッセージを渡す」手順（SHA ごとにファイルを書く → `--push` なしで確認 → `--push`）、公開の順序（libsekka を push して公開 libsekka に `v<版>` → fcitx5-sekka を push して `v<版>`。fcitx5-sekka の公開 CI が libsekka のタグでビルドするため）、`mirror/*` タグを origin に更新することを書く。「コミットメッセージは英語で書く」は「公開に出るメッセージは英語」に直す（#2）。
- CLAUDE.md: コミットの節に GSD Path の件名（`T###:`・`plan:`・`ship:`・`integrate:`）が例外として通ることを書き、検証の正を「現在の milestone の `.project/plan/PLAN.md` の Project verify（出荷後は `.project/archive/<NNN>-<slug>/plan/PLAN.md`）」のように計画の無い期間でも辿れる書き方にする（#3）。
- 憲章: #5（C ABI は `capi.rs` の単体テストと fcitx5-sekka の GoogleTest で検証する。プロジェクト構成・品質ゲートの `c_tests/` を外す）、#6（`-DENABLE_TEST=ON`）、#7（clang-format・clang-tidy は手元で通す確認とし、CI ゲートの表から外す）、#8（milestone ごとの `gsd-path/M###` ブランチから PR で既定ブランチ `master` に取り込む）、#9（Conventional Commits に GSD Path の件名の例外）を直す。憲章自身のバージョニング規則に従って版と Last Amended を上げる。日本語で書く。
- 安全: `dbus-run-session` を使わない、`~/.config/fcitx5` に書かない。テストは本物の公開 remote に触れない（一時リポジトリの bare remote だけ）。

## Interface contract

- `tools/tests/`（pytest のテストディレクトリ）は、リポジトリの根で `python3 -m pytest -p no:cacheprovider tools/tests` として実行でき、T002 の Verify（project Verify）がこのコマンドを使う。

## Intent coverage

- SC1
- SC2
- SC4

## Acceptance criteria

1. SC1: `tools/mirror.sh <prefix> --messages <dir>` が INTENT SC1 のとおりに振る舞い、`tools/tests/test_mirror.py` がそれを固定する。held-out の E1（件名・本文のどこかに ASCII 以外の文字が1つでもあれば、メッセージ指定が無い限り止める）、E2（指定のメッセージファイルが空・空白だけならエラーとして止める）、E4（ASCII だけのメッセージでファイルが無いコミットは元のまま再生）、E5（`--push` なしで2回続けて実行すると2回目は再生するものなし）をそれぞれ別のテストで確かめ、E3（停止時に `pub/<prefix>` が変わらない）、author 名・メール・日時の保持、`--push` なしでは bare remote の master が動かないこと、`--push` ありでは動くことも確かめる。
2. SC2: `.github/workflows/ci.yml` の commitlint が `tools/commitlint.py` を呼び、`tools/tests/test_commitlint.py` が held-out の E6（通すのは Conventional の11種類（任意のスコープ）、`plan`・`ship`・`integrate`、`T` に数字ちょうど3桁＋`: `。`T12:`・`T0001:`・`Plan:` は弾く）と、`af0ddd7..4dd6b58` の件名がすべて通ることを確かめる。
3. SC4: PUBLISHING.md・CLAUDE.md・憲章が、Approach の各項目（DOCS-AUDIT #2・#3・#5〜#9）どおりに直っている。

## Verify

```bash
python3 -m pytest -p no:cacheprovider tools/tests/test_mirror.py tools/tests/test_commitlint.py && grep -qF -- '--messages' tools/mirror.sh && grep -qF -- '--messages' PUBLISHING.md && grep -qF 'tools/commitlint.py' .github/workflows/ci.yml && grep -qF 'ENABLE_TEST=ON' .specify/memory/constitution.md && ! grep -qF 'GOOGLETEST=on' .specify/memory/constitution.md && ! grep -qF 'c_tests' .specify/memory/constitution.md && grep -qF 'gsd-path/M' .specify/memory/constitution.md && grep -qF 'T###' CLAUDE.md && grep -qF 'T###' .specify/memory/constitution.md
```

Heavy: no

## Log

- 2026-11-26 — created by orchestrator (quick lane)
- 2026-11-26 — build_T001: 実装。`tools/mirror.sh` に `--messages <dir>`（順不同の引数解析）を追加し、再生対象の全コミットを先に調べて、ファイルの無い非 ASCII メッセージ・空（空白のみ）のファイルを SHA ごとに stderr へ出して exit 1（pub/タグ/push は変えない）。既存の再開の仕組みは維持。既存の不具合も修正: GIT_AUTHOR_* がパイプラインの先頭（`git log`）にかかっていて `commit-tree` に届かず、author・author date が写っていなかった（`test_メッセージファイルの内容で再生しauthorは元のまま` が修正前に失敗）→ `commit-tree` 側に付け替え。`tools/commitlint.py`（判定は1か所、`git log --no-merges --format=%s <range>`）を新設し、ci.yml の commitlint ジョブはこれを呼ぶだけにした。`tools/tests/test_mirror.py`（16件、tmp_path の一時リポジトリと bare remote のみ）・`tools/tests/test_commitlint.py`（42件、af0ddd7..4dd6b58 の非 merge 14件名すべて通過、T12/T0001/Plan/update stuff ほかを拒否）。PUBLISHING.md（--messages 手順、公開順序、`v<版>` は refspec で直接 push、`mirror/*` を origin へ）、CLAUDE.md（T###・plan・ship・integrate の例外、PLAN.md の参照を archive まで辿れる形に）、憲章（c_tests 削除→capi.rs 単体テスト＋GoogleTest、`-DENABLE_TEST=ON`、clang-format/tidy は手元確認で CI ゲート表から外す、`gsd-path/M###` から PR で master、Conventional の例外、原則の削除・再定義のため MAJOR 6.0.0・Last Amended 2026-11-26）。
- 2026-11-26 — build_T001: Verify（task の Verify そのまま、WORKTREE で実行）→ pytest 58 passed、grep 群すべて成立、EXIT=0。`python3 -m pytest -p no:cacheprovider tools/tests` も 58 passed。
- 2026-11-26 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
  ============================= test session starts ==============================
  platform linux -- Python 3.13.12, pytest-9.0.2, pluggy-1.6.0
  rootdir: /home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t001-verify
  collected 58 items
  
  tools/tests/test_mirror.py ................                              [ 27%]
  tools/tests/test_commitlint.py ......................................... [ 98%]
  .                                                                        [100%]
  
  ============================== 58 passed in 0.63s ==============================
  ```
