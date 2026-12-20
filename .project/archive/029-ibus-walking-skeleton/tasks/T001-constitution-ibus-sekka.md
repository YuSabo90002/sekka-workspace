---
id: T001
title: 憲章を 6.5.0 に改訂して第4のサブツリー ibus-sekka と e2e-ibus の規約を足し、CLAUDE.md の構成表・コマンド・E2E の安全に足す
wave: 1
deps: []
status: done
agent: build_T001
base: 837d339f6cdad79b47908ca40f2f4ab2c9fa3eb3
worktree: null
task_branch: null
files:
  - .specify/memory/constitution.md
  - CLAUDE.md
---

# T001 — 憲章を 6.5.0 に改訂して第4のサブツリー ibus-sekka と e2e-ibus の規約を足し、CLAUDE.md の構成表・コマンド・E2E の安全に足す

## Context

M029 は IBus 版（issue #8）の最初の milestone。IBus 版は第4のサブツリー `ibus-sekka/`（Rust で書き、zbus 5 で IBus の私設バスに DBus を直接話すエンジン。libsekka は windows-sekka と同じく公開タグへの git 依存をルートの `.cargo/config.toml` の `[patch]` で手元の `libsekka/` に差し替えて rlib で静的にリンクし、C ABI `sekka::capi::sekka_*` だけを呼ぶ）として作り、E2E は新しい最上位の `e2e-ibus/`（テストごとに自前の dbus-daemon と ibus-daemon、`pytest-xdist` で並列）に置く（SYNTHESIS 決定「IBus へのつなぎ方と実装の言語」「libsekka の結び方と呼ぶ面」「隔離した ibus-daemon の E2E のハーネス」）。今の憲章 6.4.0 はサブツリーを3つと定め、統合テストを `e2e/` に、品質ゲートの表を3列に限るので、`ibus-sekka/` に触れる最初のコミットより前に MINOR 改訂（6.5.0）が要る（INTENT Scope: in の1項目目、SYNTHESIS 決定「憲章の改訂の中身」）。この task は ibus-sekka の全 task の前提で、PR の履歴で `ibus-sekka/` に触れる最初のコミット（T003）より前に land する。

## Approach

- 改訂の中身は SYNTHESIS 決定「憲章の改訂の中身」の (1)〜(6) に従う（`.project/research/SYNTHESIS.md` の同名の節を読む）。要点:
  - (1) 基本方針・プロジェクト構成: 冒頭の「三つのサブディレクトリ」を4つにし、`ibus-sekka/`（Rust、zbus で IBus の DBus を直接話すエンジン、libsekka を rlib でリンク。公開ミラーは M032 で立ち上げる予定）を足す。構成図に `ibus-sekka/` と `e2e-ibus/`（隔離した ibus-daemon に DBus で接続する pytest の E2E）の行を足す。公開サブツリーのコメントを英語にする規定と `README.en.md`・`docs/*.en.md` の例外を ibus-sekka にも当てる。
  - (2) 責務分離の表: 「IBus のエンジン（Factory・Engine の DBus）」「IBus のキーの値を集めること（keyval・keycode・state）」「プリエディットのカーソルの文字単位への換算（IBus）」「辞書のパスの解決（IBus）」を ibus-sekka に置く。「IBus のキーの写像の規則」は既存の「判断」の行（libsekka）に含まれることを、その行の括弧の中か新しい行で明示する。
  - (3) 原則 I: Rust の規則（命名・clippy 警告ゼロ・fmt・doc コメント）を ibus-sekka にも当てる。ibus-sekka の `unsafe` は `sekka::capi` の `sekka_*` の呼び出しと、libsekka のハンドルをスレッドをまたいで持たせる包み（`unsafe impl Send`）に限り、各ブロックの直前に `// SAFETY:` を付ける。DBus のメソッドの処理はパニックを捕捉し、`ProcessKeyEvent` は FALSE（キーをアプリへ渡す）で答えてエンジンを落とさない。エンジンのログ（デバッグ出力を含む）に打鍵・プリエディット・確定の中身を出さない（INTENT Prohibitions N2、fcitx5 版の FCITX_DEBUG と同じ方針）。libibus・GObject・C の殻を使う `unsafe` の例外は足さない（SYNTHESIS「憲章の改訂の中身」の runner-up を採らない）。
  - (4) 原則 II: ibus-sekka の Linux の単体テスト（`#[cfg(test)]`）、`e2e-ibus/` の隔離した ibus-daemon の E2E（テストごとに自前の dbus-daemon と ibus-daemon、servicedir なし、専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし、`pytest-xdist` で並列、`ibus-daemon --replace` と `dbus-run-session` の禁止、実の `~/.config/ibus`・dconf・動いている ibus-daemon に触れない）、IBus が既定のデスクトップでの手確認の手順書（打鍵と期待結果の表、記録欄）。libsekka の C ABI の三層の検証（`capi.rs`・GoogleTest・E2E）に `e2e-ibus/` も数える。
  - (5) 原則 III: IBus での表示は IBus の標準の DBus のシグナル（`UpdatePreeditText`・`CommitText` など）で行い、自前で描かない。libsekka の結果を忠実に表示する規定とサイレント障害の禁止を ibus-sekka にも当てる。具体の通知の手段は M031 の改訂で足す旨を書く（User rulings R1）。fcitx5-sekka と windows-sekka についての既存の文は変えない。
  - (6) 品質ゲートの表: 見出しの行を `| ゲート | libsekka | fcitx5-sekka | windows-sekka | ibus-sekka |` にし、既存の各行に ibus-sekka の列を足す（フォーマット `cargo fmt --check`、静的解析 `cargo clippy` 警告ゼロ、ビルド `cargo build --release`、ユニットテスト `cargo test`、統合テスト `e2e-ibus/`（隔離した ibus-daemon、`pytest-xdist`）、Windows の行は `-`、コミット件名は同左）。既存の3列の中身は変えない。
- 冒頭の同期影響レポートのコメントを 6.4.0 → 6.5.0（MINOR）の内容（変更した原則 I・II・III、責務分離と品質ゲートの表、追加の節があればそれ）に書き換え、版の行を `**Version**: 6.5.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-19`（land する日が違えば orchestrator が直す）にする。
- 原則 IV（性能の数値と指標）・FFI 境界規約・開発ワークフロー・ガバナンスと、fcitx5-sekka・windows-sekka の既存の規定は変えない（MINOR の範囲。IBus の性能の指標は INTENT に無い）。
- `CLAUDE.md`: 構成の表に `ibus-sekka/`（Rust の IBus のエンジン。zbus で IBus の DBus を直接話し、`libsekka` を rlib でリンクする。公開ミラーは M032）と `e2e-ibus/`（隔離した ibus-daemon に DBus で接続する pytest の E2E。テストごとに自前の dbus-daemon と ibus-daemon、`pytest-xdist`）の行を足す。コマンドの節に下の Interface contract のコマンドを足す。「E2E の安全」に、IBus の E2E は `e2e-ibus/` の conftest.py（T004 が作る隔離ハーネス）だけを通すこと、`ibus-daemon --replace` を使わないこと、`~/.config/ibus`・dconf・動いている ibus-daemon に触れないことを足す（既存の3項目は残す）。先頭の `@.specify/memory/constitution.md` は残す。
- `ibus-sekka/`・`e2e-ibus/` のファイルは作らない（後の task が作る）。文書はすべて日本語。

## Interface contract

- IBus 版の手元のコマンド（`CLAUDE.md` のコマンドの節に書く。T004 のハーネスはこの形で動く）:
  - `(cd ibus-sekka && cargo build --release --locked)`
  - `(cd ibus-sekka && cargo test --locked)`
  - `(cd ibus-sekka && cargo clippy --locked --all-targets -- -D warnings)`
  - `(cd ibus-sekka && cargo fmt --check)`
  - `(cd libsekka && cargo build --release --bin sekka-dict-tool)`
  - `(cd e2e-ibus && pytest -n auto)`
  - E2E のハーネスは、上の2つの build の成果物 `ibus-sekka/target/release/ibus-engine-sekka` と `libsekka/target/release/sekka-dict-tool` を使い、無ければ skip でなく失敗にする。

## Intent coverage

- SC3

## Acceptance criteria

1. SC3: `.specify/memory/constitution.md` の版が `**Version**: 6.5.0`。基本方針が4つのサブディレクトリを挙げて `ibus-sekka/` を含み、構成図に `ibus-sekka/` と `e2e-ibus/` の行がある。責務分離の表に ibus-sekka の行（IBus のエンジン、IBus のキーの値を集めること、カーソルの文字単位への換算、辞書のパスの解決）があり、IBus のキーの写像の規則が libsekka の担当と書かれている。
2. SC3: 原則 I に ibus-sekka の `unsafe` の範囲（`sekka_*` の呼び出しと Send の包み）と `// SAFETY:`、パニックを捕捉して `ProcessKeyEvent` を FALSE で答えること、ログに打鍵の中身を出さないことがある。原則 II に ibus-sekka の単体テストと `e2e-ibus/` の隔離した ibus-daemon の E2E（テストごとの dbus-daemon と ibus-daemon、`pytest-xdist`、`--replace` と `dbus-run-session` の禁止）と手確認の手順書がある。原則 III に IBus の標準の DBus のシグナルで表示し自前で描かないこと、サイレント障害の禁止を ibus-sekka にも当てること、通知の手段は M031 で足すことがある。品質ゲートの表の見出しが `| ゲート | libsekka | fcitx5-sekka | windows-sekka | ibus-sekka |` で、各行が5つのセルを持ち、統合テストの行の ibus-sekka の列に `e2e-ibus` がある。
3. SC3: `CLAUDE.md` の構成の表に `ibus-sekka/` と `e2e-ibus/` の行があり、コマンドの節に Interface contract のコマンド（`(cd e2e-ibus && pytest -n auto)` を含む）があり、「E2E の安全」に `e2e-ibus/conftest.py` と `--replace` を使わないことと `~/.config/ibus` がある。先頭の `@.specify/memory/constitution.md` と既存の「E2E の安全」の3項目が残る。
4. 原則 IV の数値（5ms・1ms・100ms・45MB・200ms）と fcitx5-sekka・windows-sekka についての既存の規定、FFI 境界規約、ガバナンスは変わらない。差分は files の2つだけで、`ibus-sekka/`・`e2e-ibus/` にファイルは無い。
5. 改訂へのメンテナ全員の承認（作者が milestone の PR のコメントに書く、憲章「ガバナンス」）は、この task の外（作者と orchestrator）で行う。

## Verify

```bash
set -e
export LC_ALL=C.UTF-8
grep -qF '**Version**: 6.5.0' .specify/memory/constitution.md
grep -qE '^(├|└)── ibus-sekka/' .specify/memory/constitution.md
grep -qE '^(├|└)── e2e-ibus/' .specify/memory/constitution.md
grep -qF '| ゲート | libsekka | fcitx5-sekka | windows-sekka | ibus-sekka |' .specify/memory/constitution.md
grep -qF '5ms' .specify/memory/constitution.md
grep -qF '1ms' .specify/memory/constitution.md
grep -qF '45MB' .specify/memory/constitution.md
python3 -c '
t = open(".specify/memory/constitution.md", encoding="utf-8").read()
def sec(head, stop="\n## "):
    return t.split(head, 1)[1].split(stop, 1)[0]
assert "ibus-sekka" in sec("## 基本方針"), "基本方針に ibus-sekka が無い"
assert "ibus-sekka" in sec("### 責務分離"), "責務分離に ibus-sekka が無い"
i = sec("### I.", "\n### ")
assert "ibus-sekka" in i and "// SAFETY:" in i and "ProcessKeyEvent" in i, "原則 I に ibus-sekka の規定が無い"
ii = sec("### II.", "\n### ")
assert "e2e-ibus" in ii and "pytest-xdist" in ii and "--replace" in ii and "dbus-run-session" in ii, "原則 II に IBus の E2E が無い"
iii = sec("### III.", "\n### ")
assert "IBus" in iii and "M031" in iii, "原則 III に IBus の表示と通知の扱いが無い"
gate = sec("## 品質ゲート")
rows = [l for l in gate.splitlines() if l.startswith("|") and not set(l) <= set("|- ")]
assert len(rows) >= 2 and all(l.strip().strip("|").count("|") == 4 for l in rows), "品質ゲートの表の行が5列でない"
assert "e2e-ibus" in gate, "品質ゲートに e2e-ibus が無い"
'
grep -qE '^\| `ibus-sekka/` \|' CLAUDE.md
grep -qE '^\| `e2e-ibus/` \|' CLAUDE.md
grep -qF '(cd e2e-ibus && pytest -n auto)' CLAUDE.md
grep -qF '(cd ibus-sekka && cargo build --release --locked)' CLAUDE.md
grep -qF '(cd libsekka && cargo build --release --bin sekka-dict-tool)' CLAUDE.md
grep -qF 'e2e-ibus/conftest.py' CLAUDE.md
grep -qF -- '--replace' CLAUDE.md
grep -qF '~/.config/ibus' CLAUDE.md
grep -qF 'dbus-run-session' CLAUDE.md
grep -qxF '@.specify/memory/constitution.md' CLAUDE.md
```
<!-- 差分が files の2つだけであること（AC4）は reviewer が diff で見る。後の task が ibus-sekka/・e2e-ibus/ を作った後に再実行しても落ちないよう、Verify ではそれらの有無を見ない（LESSONS 022）。 -->

Heavy: no

## Log

- 2026-12-19 — created by planner
- 2026-12-19 — coder: 憲章を 6.5.0（Last Amended 2026-12-19）に改訂。同期影響レポートを 6.4.0 → 6.5.0 に書き換え、基本方針を四つのサブディレクトリにして ibus-sekka/ を足し（公開サブツリーの英語コメントの規定と日本語の対象に e2e-ibus/ を含めた）、構成図に e2e-ibus/・ibus-sekka/ の行、責務分離に ibus-sekka の4行と「判断」の行に IBus のキーの写像の規則を明示、原則 I（unsafe の範囲・// SAFETY:・パニック捕捉と ProcessKeyEvent の FALSE・ログに中身を出さない）、原則 II（単体テスト・e2e-ibus/ の隔離 E2E・手確認の手順書、三層の検証に e2e-ibus/）、原則 III（「IBus（ibus-sekka）」の太字小見出し: 標準の DBus のシグナルで表示・自前描画禁止・通知は M031）、品質ゲートの表に ibus-sekka の列。原則 IV・FFI 境界規約・開発ワークフロー（Cargo の行も含め）・ガバナンスは不変。CLAUDE.md の構成表に ibus-sekka/・e2e-ibus/、コマンドに Interface contract の6コマンドと成果物の注記、「E2E の安全」に2項目を追加。Verify（dispatch_driver verify）: pass（exit 0）。
- 2026-12-19 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0
