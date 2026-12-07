---
id: T001
title: 憲章を 6.2.0 に改訂し（windows-sekka の規約・Windows のゲート・DOCS-AUDIT #1・#3）、CLAUDE.md の構成表と tools/ 行（#4）を直す
wave: 1
deps: []
status: done
agent: build_T001
base: 4d2cfc8cf13cb84158edb5f24ca42ec7c04314a7
worktree: null
task_branch: null
files:
  - .specify/memory/constitution.md
  - CLAUDE.md
---

# T001 — 憲章を 6.2.0 に改訂し（windows-sekka の規約・Windows のゲート・DOCS-AUDIT #1・#3）、CLAUDE.md の構成表と tools/ 行（#4）を直す

## Context

program「windows-sekka」の最初の milestone（M001）。Windows 版は第3のサブツリー `windows-sekka/`（Rust の x64 の TIP と、利用者ごとに1つの辞書サーバ、名前付きパイプ）として作る（program SYNTHESIS「実装言語と libsekka の結び方」「プロセス構成」）。今の憲章 6.1.0 はサブツリーを2つと定め、`unsafe` を `capi.rs` と `immutable_dict.rs` に限り、統合テストを `e2e/` に限り、UI を fcitx5 の標準 API に限るので、`windows-sekka/` に触れる最初のコミットより前に MINOR 改訂（6.2.0）が要る（CHARTER Constraints「憲章」、program SYNTHESIS「憲章改訂の中身」(1)〜(8)）。DOCS-AUDIT の User rulings #1・#3・#4 は fix-doc（`planned: no`）で、この task が吸収する（#2 は accept-drift なので触れない）。この task は windows-sekka の全 task の前提で、PR の履歴で `windows-sekka/` に触れる最初のコミットより前に land する（INTENT SC1・E1）。

## Approach

- 改訂の中身は program SYNTHESIS「憲章改訂の中身」の (1)〜(8) に従う（`.project/SYNTHESIS.md` の同名の節を読む）。要点:
  - (1) 基本方針・プロジェクト構成の図・責務分離の表に `windows-sekka/`（Rust の TIP・辞書サーバ、後の milestone で設定 exe とインストーラ、公開ミラーあり）を足す。TSF の実装・Windows の OS の状態を集めること・候補ウィンドウの描画・Windows の設定は windows-sekka、判断（キーの写像の規則・変換キーの判定・Test 段の問い合わせを含む）は libsekka と書く。`README.en.md` の例外を windows-sekka にも当てる。冒頭の「二つのサブディレクトリ」の記述も3つに直す。
  - (2) 原則 I: Rust の規則（命名・clippy 警告ゼロ・fmt・doc コメント）を windows-sekka にも当てる。`unsafe` は windows-sekka では COM・Win32 と libsekka の C ABI（`sekka::capi`。辞書サーバは program SYNTHESIS の決定で `sekka::capi::sekka_*` だけを呼ぶので、その呼び出しも FFI 境界に数える）の呼び出しの境界に限って許し、各ブロックの直前に `// SAFETY:` を付ける。TIP の COM のメソッドはパニックを捕まえて失敗の HRESULT に変え、ホストのアプリを落とさない。libsekka の `#[cfg(windows)]` は安全な std の API に限る。
  - (3) 原則 II: windows-sekka の単体テスト（Linux でも走るもの）、辞書サーバの統合テスト（パイプで打鍵表を流す、AppContainer の中のクライアントからの接続）を Windows の統合テストとし、`windows-latest` で回す。TSF を通すテスト用ホストは安定したときだけゲートに入れる。メモ帳・Edge・（後の milestone の）32 ビット・ストアアプリは仮想環境の手確認の手順書で確かめる。
  - (4) 原則 III: Windows には fcitx5 のテーマ機構が無いので、自前で描く候補ウィンドウを Microsoft の IME 要件（owned window・`ITfCandidateListUIElement`・DPI 非宣言・`EVENT_OBJECT_IME_SHOW`／`HIDE`／`CHANGE`）に従うことを条件に許す。Windows の設定は設定ファイルとダイアログで行う（後の milestone）。Windows でのエラーの伝え方（Still unknown を埋める方針）は Interface contract の形で書く。fcitx5-sekka についての既存の文は変えない。
  - (5) 原則 IV: Windows の指標を足す（program SYNTHESIS「メモリと起動時間の測り方と上限」: サーバの `GetProcessMemoryInfo` の `WorkingSetSize`・`PrivateUsage` と、テスト用ホストの Sekka 有り無しの差、起動時間は `ITfTextInputProcessor::Activate` から入力できるまで、遅延は Ctrl-J の `KeyDown` から composition の更新まで）。数値は Linux と同じ 45MB・200ms・100ms（User rulings「2. (a)」）。測るのは M005 と書く。既存の 5ms・1ms の文は変えない（DOCS-AUDIT #2 は accept-drift）。
  - (6) FFI 境界規約: 既存の関数の形と意味を変えず、新しい判断は新しい関数で足すだけ、を明文にする。
  - (7) 品質ゲートの表: 見出しの行を `| ゲート | libsekka | fcitx5-sekka | windows-sekka |` にし、windows-sekka の列（`cargo fmt --check`・`cargo clippy` 警告ゼロ・`windows-latest` での build と test・辞書サーバの統合テスト）と、libsekka を `windows-latest` で fmt・clippy・`build --release`・`test` する行（または libsekka の列の中の Windows の記述）を足す。コミット件名の行は残す。
  - (8) DOCS-AUDIT #1: 構成図の `tools/` 行の説明に版上げ（`bump_version.py`）を足す。#3: 開発ワークフローの「CIパイプラインはマージ前に通過しなければならない」に、GitHub のブランチ保護が使えない間は、マージする人が PR の CI の緑を確かめてからマージする手順で守る旨を書く。
- 版の行を `**Version**: 6.2.0 | **Ratified**: 2026-03-03 | **Last Amended**: <land する日>` にし、冒頭の同期影響レポートのコメントを 6.1.0 → 6.2.0 の内容（変更された原則・追加セクション）に書き換える。
- `CLAUDE.md`: 構成の表に `windows-sekka/`（Rust の TIP と辞書サーバ。libsekka を rlib でリンク。Windows のビルドとテストは GitHub Actions の `windows-latest`）の行を足す。`tools/` 行（#4）に `bump_version.py`（版上げ）と `commitlint.py` を足す。コマンドの節に windows-sekka の手元の確かめ方（`(cd windows-sekka && cargo test --workspace)` と `cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings`、合否は Windows の CI が正）を足す。先頭の `@.specify/memory/constitution.md` は残す。
- 憲章の他の原則・ガバナンス・既存の fcitx5-sekka の規定は変えない（MINOR 改訂の範囲）。`windows-sekka/` のファイルは作らない（この task の後の task が作る）。
- 文書はすべて日本語。

## Interface contract

- Windows でのエラーの伝え方（憲章 6.2.0 の原則 III に書き、T005 の TIP が実装する）: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello` の `notice`）とき、TIP は自前の小さなポップアップ（owned window、`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、入力位置の近く）に日本語の1行を約5秒出す。出すのは状態が変わったとき（つながらないと分かった最初の打鍵、notice を受けたとき）に1回で、つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに素通しだけすることはしない（サイレント障害の禁止）。ファイル・ログ・ネットワークには出さない。

## Intent coverage

- SC1

## Acceptance criteria

1. SC1: `.specify/memory/constitution.md` の版が `**Version**: 6.2.0`。構成図に `windows-sekka/` の行があり、`tools/` 行の説明に `bump_version.py` がある（DOCS-AUDIT #1）。品質ゲートの表の見出しが `| ゲート | libsekka | fcitx5-sekka | windows-sekka |` で、品質ゲートの節に `windows-latest` で回す libsekka と windows-sekka のゲートがある。原則 III に自前の候補ウィンドウの条件付きの許可（`ITfCandidateListUIElement` などの条件を含む）と、Interface contract の Windows でのエラーの伝え方（ポップアップ）がある。原則 I に windows-sekka の `unsafe` の範囲と `// SAFETY:`、原則 IV に `WorkingSetSize` を含む Windows の指標と 45MB・200ms・100ms、FFI 境界規約に「足すだけ」、開発ワークフローにブランチ保護が無い間の手順（DOCS-AUDIT #3）がある。
2. `CLAUDE.md` の構成の表に `windows-sekka/` の行があり、`tools/` の行に `bump_version.py` と `commitlint.py` がある（DOCS-AUDIT #4）。先頭の `@.specify/memory/constitution.md` が残る。
3. 憲章の 5ms・1ms の文（DOCS-AUDIT #2、accept-drift）と fcitx5-sekka についての既存の規定は変わらない。`windows-sekka/` にファイルは無い（この task の差分は files の2つだけ）。
4. PR の承認（作者が PR のコメントに書く）と DOCS-AUDIT の User rulings の #1・#3・#4 の Planned への `T001` の記入は、この task の外（作者と orchestrator）で行う。

## Verify

```bash
set -e
export LC_ALL=C && C=.specify/memory/constitution.md && grep -qF '**Version**: 6.2.0' "$C" && grep -qE '^(├|└)── windows-sekka/' "$C" && grep -qE '^├── tools/ .*bump_version\.py' "$C" && grep -qF '| ゲート | libsekka | fcitx5-sekka | windows-sekka |' "$C" && grep -qF 'ITfCandidateListUIElement' "$C" && grep -qF '// SAFETY:' "$C" && grep -qF 'WorkingSetSize' "$C" && grep -qF '5ms' "$C" && grep -qF '1ms' "$C" && python3 -c '
t = open(".specify/memory/constitution.md", encoding="utf-8").read()
def sec(head):
    return t.split(head, 1)[1].split("\n## ", 1)[0]
assert "windows-latest" in sec("## 品質ゲート"), "品質ゲートに windows-latest のゲートが無い"
assert "ブランチ保護" in sec("## 開発ワークフロー"), "ブランチ保護が無い間の扱いが無い (#3)"
assert "足す" in sec("## FFI境界規約"), "FFI 境界規約に足すだけの規定が無い"
iii = t.split("### III.", 1)[1].split("\n### ", 1)[0]
assert "ポップアップ" in iii and "Windows" in iii, "原則 III に Windows のエラーの伝え方が無い"
iv = t.split("### IV.", 1)[1].split("\n## ", 1)[0]
assert "45MB" in iv and "200ms" in iv and "100ms" in iv and "WorkingSetSize" in iv
' && grep -qE '^\| `tools/` \|.*bump_version\.py' CLAUDE.md && grep -qE '^\| `tools/` \|.*commitlint\.py' CLAUDE.md && grep -qE '^\| `windows-sekka/` \|' CLAUDE.md && grep -qxF '@.specify/memory/constitution.md' CLAUDE.md
```
<!-- 差分が files の2つだけであること（AC3）は reviewer が diff で見る。後の task が windows-sekka/ を作った後に再実行しても落ちないよう、Verify では windows-sekka/ の有無を見ない（LESSONS 022）。 -->


Heavy: no

## Log

- 2026-12-08 — created by planner
- 2026-12-08 — coder: 憲章を 6.2.0 に改訂（同期影響レポート更新、基本方針・構成図・責務分離に windows-sekka/、tools/ 行に bump_version.py（#1）、原則 I に windows-sekka の unsafe の範囲と `// SAFETY:`・COM のパニック→HRESULT・libsekka の `#[cfg(windows)]` は安全な std のみ、原則 II に Windows の単体・統合テストと手確認の手順書、原則 III に Microsoft の IME 要件付きの自前の候補ウィンドウと Interface contract どおりのエラーのポップアップ、原則 IV に WorkingSetSize 等の Windows の指標と 45MB・200ms・100ms（計測は M005）、FFI 境界規約に「足すだけ」、開発ワークフローにブランチ保護が無い間の手順（#3）、品質ゲートに windows-sekka の列と libsekka の windows-latest の行）。5ms・1ms の文と fcitx5-sekka の既存の規定は不変。Last Amended は 2026-12-08（land 日が異なれば orchestrator が直す）。CLAUDE.md に windows-sekka/ の行、tools/ 行に bump_version.py・commitlint.py（#4）、コマンド節に windows-sekka の手元の確かめ方。Verify（dispatch_driver verify）: pass（exit 0）。
- 2026-12-07 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0
