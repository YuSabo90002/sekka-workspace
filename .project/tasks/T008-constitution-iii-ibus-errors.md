---
id: T008
title: 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）を書き、版を 6.6.0（MINOR）に上げる
wave: 2
deps: []
status: pending
agent: null
base: null
worktree: null
task_branch: null
files:
  - .specify/memory/constitution.md
---

# T008 — 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）を書き、版を 6.6.0（MINOR）に上げる

## Context

憲章 6.5.0 の III の「IBus（ibus-sekka）」の節は「エラーの伝え方（通知の具体の手段）は、M031の改訂で足す。それまでも、入力状態に影響する操作のサイレント障害は禁止する。」と保留している（`.specify/memory/constitution.md` 276〜286 行、冒頭の同期影響レポートの「保留TODO」）。INTENT SC6: 憲章 III の IBus の節に、エラーの伝え方（通知の手段・知らせる範囲・通知が届かないときの代わり）が書かれ、憲章の版が MINOR で上がる。INTENT Constraints「憲章の改訂」: 上で決めた通知の手段・範囲・代わりを憲章 III の IBus の節に書き、版を MINOR で上げる。承認は milestone の PR のマージで取る（これまでの改訂と同じ）。SYNTHESIS Settled「憲章の改訂」: 6.5.0 → 6.6.0、IBus の節と版・日付だけを変える。書く中身は SYNTHESIS の決定から: (a) 手段 — セッションバスの `org.freedesktop.Notifications` の `Notify`（デスクトップの通知）を返事を待たずに送り、通知の送りで打鍵・起動を止めない。IBus 内の `SendMessage` は使わない。(b) 範囲 — マスター辞書が無い・開けない、ユーザー辞書を開けない（fcitx5 版と同時に動かしたときを含む）、設定の誤り。同じ知らせは状態が変わるまで1回。(c) 代わり — 通知に加えて、最初の打鍵で候補の上の1行（補助の文字、`UpdateAuxiliaryText`）に短い知らせを出す。通知のサーバーが無い・応えないときもサイレントにならない。(d) 知らせの文に打鍵・辞書の中身を入れない（INTENT N4）。ログの規定は原則 I のまま。Windows 版の節（262〜274 行）の書き方（MUST／MUST NOT の粒度）を手本にする。

## Approach

- `.specify/memory/constitution.md` の III の「**IBus（ibus-sekka）:**」の節の、保留の箇条（「エラーの伝え方（通知の具体の手段）は、M031の改訂で足す。…」）を、Context の (a)〜(d) を MUST／MUST NOT で書いた箇条に置き換える。節の見出しと冒頭の段落（「IBusにはfcitx5のテーマ機構と設定フレームワークが無いので、…」）と表示の箇条（標準の DBus のシグナル、自前で描かない）は残す（Verify の比較はその見出しと段落の始まりで節を見つける）。
- 版と日付: 末尾の `**Version**: 6.5.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-19` を `6.6.0`・Last Amended をこの task の日付にする。冒頭の同期影響レポートのコメントを、これまでの改訂と同じ形で 6.5.0 → 6.6.0 の内容（変更した箇所は III の IBus の節だけ、不変の箇所、保留TODO の解消）に書き換える。
- 変えてよいのは、III の IBus の節（「**IBus（ibus-sekka）:**」から III の「**理由**」の前まで）・末尾の版の行・冒頭の同期影響レポートのコメントだけ（INTENT N7、judgment: 「改訂は憲章 III の IBus の節（とそれに伴う版・日付）だけ」）。fcitx5-sekka・windows-sekka の規定、ほかの原則、責務分離の表、品質ゲートの表は変えない。
- 文書は日本語（憲章の本文の文体に合わせる）。コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

- None

## Intent coverage

- SC6

## Acceptance criteria

1. SC6: `.specify/memory/constitution.md` の III の IBus の節に、エラーの伝え方として、デスクトップの通知（セッションバスの `org.freedesktop.Notifications`、返事を待たず打鍵・起動を止めない）の手段、知らせる範囲（マスター辞書が無い・開けない、ユーザー辞書を開けない、設定の誤り。状態が変わるまで1回）、通知が届かないときの代わり（最初の打鍵で候補の上の1行に短い知らせ）、知らせに打鍵・辞書の中身を入れないことが MUST／MUST NOT で書かれ、「M031の改訂で足す」の保留の文が無い。
2. SC6: 末尾の版が `6.6.0` で Last Amended が改訂の日付になり、冒頭の同期影響レポートが `6.5.0 → 6.6.0`（MINOR）を書いている。III の IBus の節・版の行・冒頭のコメントの外に変更が無いことを Verify の比較が確かめる（N7）。

## Verify

```bash
nix develop --command bash -c 'set -e
f=.specify/memory/constitution.md
grep -qF "**Version**: 6.6.0" "$f"
grep -qF "org.freedesktop.Notifications" "$f"
if grep -qF "M031の改訂で足す" "$f"; then exit 1; fi
git show f495727ba6cb8c947ed31b0c5448623a5ed7b9c9:.specify/memory/constitution.md > /tmp/t008-constitution-base.md
python3 - "$f" /tmp/t008-constitution-base.md <<"PYEOF"
import re, sys
def strip(t):
    t = re.sub(r"\A<!--.*?-->\s*", "", t, flags=re.S)
    t, n = re.subn(r"\*\*IBus（ibus-sekka）:\*\*\n\nIBusにはfcitx5のテーマ機構.*?(?=\*\*理由\*\*: 入力メソッドは)", "<IBUS-III>", t, flags=re.S)
    assert n == 1, "III の IBus の節が1つ見つからない"
    return re.sub(r"(?m)^\*\*Version\*\*:.*$", "<VERSION>", t)
new, base = (open(p, encoding="utf-8").read() for p in sys.argv[1:3])
assert strip(new) == strip(base), "III の IBus の節・版の行・冒頭のコメントの外に変更がある（N7）"
assert "6.5.0 → 6.6.0" in new[: new.index("-->")], "冒頭の同期影響レポートが 6.5.0 → 6.6.0 を書いていない"
PYEOF
rm -f /tmp/t008-constitution-base.md'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
