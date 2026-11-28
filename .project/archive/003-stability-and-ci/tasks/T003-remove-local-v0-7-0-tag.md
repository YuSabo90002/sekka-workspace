---
id: T003
title: モノレポのローカルタグ v0.7.0 を消し、PUBLISHING.md に公開リモートの fetch は --no-tags と一行足す
wave: 1
deps: []
status: done
agent: build_T003
base: e4aec3190d1a18eb3307deec5117e0ab45b143a3
worktree: null
task_branch: null
files:
  - PUBLISHING.md
---

# T003 — モノレポのローカルタグ v0.7.0 を消し、PUBLISHING.md に公開リモートの fetch は --no-tags と一行足す

## Context

モノレポに、公開 libsekka のコミット `18616ff` を指すローカル軽量タグ `v0.7.0` がある。PUBLISHING.md の「公開の順序とタグ」は「ローカルにタグを作らず refspec で直接押す」と定め、`v0.1.0`〜`v0.6.0` はモノレポのコミットを指す（INTENT Problem、DOCS-AUDIT User rulings #1 fix-code: 「Q2(a): モノレポのローカルタグ v0.7.0 を消す。公開側の v0.7.0 と PUBLISHING.md は変えない」）。SC3 は、ローカルの `v0.7.0` が無いこと（search space はモノレポのローカルのタグ、check は `git tag -l v0.7.0`、absent result は出力が空）と、公開2リポジトリの `v0.7.0` とローカルの `v0.1.0`〜`v0.6.0` が変わらないことを求める。やり方は SYNTHESIS D6: 消す前後の `git show-ref --tags` を Log に写し、`git tag -d v0.7.0` を実行する。ref はコミットに載らないので、task のファイルとしては PUBLISHING.md の「公開の順序とタグ」に一行足す: 公開リモートを fetch するときは `--no-tags` を付ける（既定のタグの自動追従は、取り込んだコミット `18616ff` を指す公開の `v0.7.0` をローカルに作り直すため）。D6 はこの一行を「再発を防ぐための追加で、ルーリング #1 の範囲を広げない（タグの規則そのものは変えない）」とする。2026-11-28 時点の値: ローカルの `v0.1.0` e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b、`v0.2.0` 03d5106977930a5feda0d4f755418b222beac58c、`v0.3.0` c6042caeab65e9e499232e835a12a707c53b9f5d、`v0.4.0` 7843b89c9dbb562b2d0e1d7015fde480f53a335a、`v0.5.0` bd48c2576b44102f9a65f9c73c51d95014dc3b9c、`v0.6.0` 2bf154ca22bf7aa35c969ecde4eb6129755703df。公開の `v0.7.0` は libsekka-public 18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6、fcitx5-sekka-public a9101b77f0637e0d185fd8e9e4abe39691c78047。

## Approach

- 消す前に `git show-ref --tags` の全行を Log に写す。`git tag -d v0.7.0` を実行し、消した後の `git show-ref --tags` を Log に写す。前後の差分が `v0.7.0` の1行だけであることが E4 の証拠。
- ガードが `git tag -d` を拒んだら、別の方法（`update-ref -d`、`.git` の直接編集など）で回避せず、task を blocked として返す。その場合はユーザーがチャットで `! git tag -d v0.7.0` を実行し、Log にその旨と前後の `git show-ref --tags` を書く（D6、INTENT Risks）。
- 消すのはローカルの `v0.7.0` だけ。`v0.1.0`〜`v0.6.0`、接頭辞付きタグ（`libsekka-v*`・`fcitx5-sekka-v*`・`mirror/*`・`milestone/*`）、`v1.*`、古いリモート追跡 ref は変えない（INTENT Scope: out、E4）。公開リポジトリのタグを消したり動かしたりしない。`git push`（特に `--tags`）を打たない（N3）。公開リモートの確認は読み取りの `git ls-remote --tags` だけ。
- task の完了後、最終レビューまでの間に公開リモートを `--no-tags` なしで fetch しない（`v0.7.0` が戻る）。この task の中でも fetch しない。
- PUBLISHING.md は「公開の順序とタグ」の節に、公開リモート（`libsekka-public`・`fcitx5-sekka-public`）を fetch するときは `--no-tags` を付けること、その理由（既定のタグの自動追従が公開の版タグ（例: `v0.7.0`）をローカルに作り直す）を一行で足す。既存の規則の文「ローカルにタグを作らず refspec で直接押す」とほかの手順は変えない（ルーリング #1 は fix-code で、規則は正しいまま）。文書は日本語。

## Interface contract

- None

## Intent coverage

- SC3

## Acceptance criteria

1. SC3: `git tag -l v0.7.0` の出力が空（モノレポのローカルのタグに `v0.7.0` が無い）。ローカルの `v0.1.0`〜`v0.6.0` は Context の値のまま。`git ls-remote --tags libsekka-public v0.7.0` が 18616ff…、`git ls-remote --tags fcitx5-sekka-public v0.7.0` が a9101b7… のまま（E4・N3）。
2. Log に、消す前と後の `git show-ref --tags` の全行があり、差分が `v0.7.0` の1行だけ。ガードに拒まれてユーザーが消した場合は、その旨が書いてある。
3. PUBLISHING.md の「公開の順序とタグ」に、公開リモートの fetch では `--no-tags` を付けることとその理由の一行がある。「ローカルにタグを作らず refspec で直接押す」の文は残っている。PUBLISHING.md のほかの行は変わらない。

## Verify

```bash
grep -qF -- '--no-tags' PUBLISHING.md && grep -qF 'ローカルにタグを作らず refspec で直接押す' PUBLISHING.md && test -z "$(git tag -l v0.7.0)" && test "$(git rev-parse v0.1.0)" = e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b && test "$(git rev-parse v0.2.0)" = 03d5106977930a5feda0d4f755418b222beac58c && test "$(git rev-parse v0.3.0)" = c6042caeab65e9e499232e835a12a707c53b9f5d && test "$(git rev-parse v0.4.0)" = 7843b89c9dbb562b2d0e1d7015fde480f53a335a && test "$(git rev-parse v0.5.0)" = bd48c2576b44102f9a65f9c73c51d95014dc3b9c && test "$(git rev-parse v0.6.0)" = 2bf154ca22bf7aa35c969ecde4eb6129755703df && git ls-remote --tags libsekka-public v0.7.0 | grep -q '^18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6' && git ls-remote --tags fcitx5-sekka-public v0.7.0 | grep -q '^a9101b77f0637e0d185fd8e9e4abe39691c78047'
```

Heavy: no

## Log

- 2026-11-28 — created by planner
- 2026-11-28 — build_T003: 消す前の `git show-ref --tags`（全行）:

  ```text
  e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b refs/tags/fcitx5-sekka-v0.1.0
  b980abc4a00a09562d201a1a61548754c6d9aa58 refs/tags/fcitx5-sekka-v0.2.0
  4ea6fd42e85c8c619ca5c46e98645a52a010a7d0 refs/tags/fcitx5-sekka-v0.3.0
  ae9257ea3c27b3733b04feef5ee3d1d3a8e58d39 refs/tags/libsekka-v0.1.0
  03d5106977930a5feda0d4f755418b222beac58c refs/tags/libsekka-v0.2.0
  c6042caeab65e9e499232e835a12a707c53b9f5d refs/tags/libsekka-v0.3.0
  9a3f76d75043df35e6ab306d84c0126d31b866ae refs/tags/milestone/001-double-caps-and-cleanup
  03462fb22996be0097ac4c6ba8776119d61e065e refs/tags/milestone/002-release-0-7-0-prep
  cb44cffd9ef74dfb256e71ae2c78fce5ac650a24 refs/tags/mirror/fcitx5-sekka
  cb44cffd9ef74dfb256e71ae2c78fce5ac650a24 refs/tags/mirror/libsekka
  e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b refs/tags/v0.1.0
  03d5106977930a5feda0d4f755418b222beac58c refs/tags/v0.2.0
  c6042caeab65e9e499232e835a12a707c53b9f5d refs/tags/v0.3.0
  7843b89c9dbb562b2d0e1d7015fde480f53a335a refs/tags/v0.4.0
  bd48c2576b44102f9a65f9c73c51d95014dc3b9c refs/tags/v0.5.0
  2bf154ca22bf7aa35c969ecde4eb6129755703df refs/tags/v0.6.0
  18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6 refs/tags/v0.7.0
  e2759f5381c3f33de60d6f210155cadf4237347a refs/tags/v1.0
  c90dfd6bfc603716e66f72446dfab1de47a0eaa2 refs/tags/v1.1
  443e107b8a17e128988c9b6b4ec1dbb8998fb591 refs/tags/v1.2
  266ce59639d5b70b6d7f18eb559e4207f392bf8c refs/tags/v1.3
  3524f9aa3b1ec7d7cf8e6dbd549f2fca6ecd9de2 refs/tags/v1.4
  b6c1ebc31f29d6c236152922a5e942674c8e723e refs/tags/v1.5
  ```

- 2026-11-28 — build_T003: `git tag -d v0.7.0` を実行（ガードの拒否なし）。出力: `Deleted tag 'v0.7.0' (was 18616ff)`。
- 2026-11-28 — build_T003: 消した後の `git show-ref --tags`（全行）:

  ```text
  e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b refs/tags/fcitx5-sekka-v0.1.0
  b980abc4a00a09562d201a1a61548754c6d9aa58 refs/tags/fcitx5-sekka-v0.2.0
  4ea6fd42e85c8c619ca5c46e98645a52a010a7d0 refs/tags/fcitx5-sekka-v0.3.0
  ae9257ea3c27b3733b04feef5ee3d1d3a8e58d39 refs/tags/libsekka-v0.1.0
  03d5106977930a5feda0d4f755418b222beac58c refs/tags/libsekka-v0.2.0
  c6042caeab65e9e499232e835a12a707c53b9f5d refs/tags/libsekka-v0.3.0
  9a3f76d75043df35e6ab306d84c0126d31b866ae refs/tags/milestone/001-double-caps-and-cleanup
  03462fb22996be0097ac4c6ba8776119d61e065e refs/tags/milestone/002-release-0-7-0-prep
  cb44cffd9ef74dfb256e71ae2c78fce5ac650a24 refs/tags/mirror/fcitx5-sekka
  cb44cffd9ef74dfb256e71ae2c78fce5ac650a24 refs/tags/mirror/libsekka
  e20bfa6c11aa9ceb48e46313b6cb446bab42bb0b refs/tags/v0.1.0
  03d5106977930a5feda0d4f755418b222beac58c refs/tags/v0.2.0
  c6042caeab65e9e499232e835a12a707c53b9f5d refs/tags/v0.3.0
  7843b89c9dbb562b2d0e1d7015fde480f53a335a refs/tags/v0.4.0
  bd48c2576b44102f9a65f9c73c51d95014dc3b9c refs/tags/v0.5.0
  2bf154ca22bf7aa35c969ecde4eb6129755703df refs/tags/v0.6.0
  e2759f5381c3f33de60d6f210155cadf4237347a refs/tags/v1.0
  c90dfd6bfc603716e66f72446dfab1de47a0eaa2 refs/tags/v1.1
  443e107b8a17e128988c9b6b4ec1dbb8998fb591 refs/tags/v1.2
  266ce59639d5b70b6d7f18eb559e4207f392bf8c refs/tags/v1.3
  3524f9aa3b1ec7d7cf8e6dbd549f2fca6ecd9de2 refs/tags/v1.4
  b6c1ebc31f29d6c236152922a5e942674c8e723e refs/tags/v1.5
  ```

- 2026-11-28 — build_T003: 前後の diff は `< 18616ff76117b8f67d2e12dc7d6f6c438cb2e6e6 refs/tags/v0.7.0` の1行だけ。fetch・push は行っていない（公開リモートは Verify の `git ls-remote --tags` で読んだだけ）。
- 2026-11-28 — build_T003: PUBLISHING.md の「公開の順序とタグ」の手順リストの後に、公開リモートの fetch では `--no-tags` を付けることとその理由の一行（と区切りの空行）を足した。既存の行は変えていない（diff は +2 行のみ）。
- 2026-11-28 — build_T003: Verify を実行し exit 0（pass）。
- 2026-11-28 — orchestrator Verify (isolate gsd-path-task/T003): pass, exit 0
