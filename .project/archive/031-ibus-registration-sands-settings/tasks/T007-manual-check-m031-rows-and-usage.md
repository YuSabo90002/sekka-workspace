---
id: T007
title: 手確認の手順書に M031 の行（単語登録・設定の変換キー・SandS・マスター辞書を外したときの通知）と記録欄・作者の返答の形を足し、IBus 版の使い方の文書に設定の項目と効く時期を書く
wave: 2
deps: [T001, T003]
status: done
agent: build_T007
base: 53b7765be81d133550d86151e7097a2ef77b786c
worktree: null
task_branch: null
files:
  - ibus-sekka/docs/manual-check.md
  - ibus-sekka/docs/usage.md
  - tools/tests/test_ibus_manual_check.py
  - tools/tests/test_ibus_usage.py
---

# T007 — 手確認の手順書に M031 の行（単語登録・設定の変換キー・SandS・マスター辞書を外したときの通知）と記録欄・作者の返答の形を足し、IBus 版の使い方の文書に設定の項目と効く時期を書く

## Context

INTENT の3つの surface（IBus が既定のデスクトップのテキストエディタ・IBus 版の設定・デスクトップの通知）は、作者が M029・M030 と同じ GNOME と IBus の NixOS の仮想環境（`nixosConfigurations.ibus-sekka-manual-check`、手元の木から作る `ibus-sekka-dev` を使うので M031 のエンジンがそのまま入る）で手で確かめる（INTENT SC4、E11、Constraints「手確認の環境」）。この task は `ibus-sekka/docs/manual-check.md` に M031 の確認の行と記録欄・作者の返答の形を足し、IBus 版の使い方の文書（新しい `ibus-sekka/docs/usage.md`）に設定の項目と効く時期を書く（INTENT Scope: in「IBus 版の使い方の文書に設定の項目と効く時期を書く」「手確認の手順書に M031 の行を足す。「Ctrl-R は M031 まで使わない」の行を改める」）。PLAN.md の Surface contract の3つのブロックが、この task が出す行の手順と期待（Entry・States・Walkthrough）を定めている。期待の文は SYNTHESIS の決定（登録の表示の配置「プリエディット＝組み立て中の語・区切りの下線・カーソル、候補の上の1行＝読み＋プロンプト」、SandS の単打は `ForwardKeyEvent` の Space、設定の形式と効く時期、知らせの文と「1回」と候補の上の1行）と、T001・T003・T004 の Interface contract と突き合わせる（LESSONS 029）。期待は libsekka の実際の動きと突き合わせてから書く（LESSONS 023: 登録の打鍵とプロンプトの文は fcitx5 版の `fcitx5-sekka/docs/usage.md` の単語登録の節と `e2e/test_word_registration.py` の期待から写す）。手確認の表を上から順に打つと前の行の確定が学習されるので、期待は「その時の第1候補」の相対の書き方にする（LESSONS 024）。作者に記録を頼むときは、外す手順の3項と入れる前の2項を別々の欄にした返答の形を先に渡す（LESSONS 030）。手で打つコマンドは短くする（QEMU にクリップボードが届かない、LESSONS 029）。

## Approach

- M031 の行（`## 確認の表`、Interface contract の id と順と5列）: PLAN.md の Surface contract の Walkthrough の手順と期待を写す。
  - `M031-RG-1`（SC4）: 既定の設定（変換キー Ctrl-J）で、読みを打って Ctrl-J、Ctrl-R、語を区切りごとに打って変換、Enter → 候補の上の1行に「読み 登録 」（例 `せっか 登録 `）、プリエディットに組み立て中の語、今打っている区切りだけに下線とカーソル、Enter で語が文書に確定し、同じ読みの次の変換の第1候補になる。打鍵の語は fcitx5 版の usage と E2E の例（石火など）から選ぶ。
  - `M031-RG-2`（SC4）: Ctrl-R から語を組み立てかけて Esc、もう一度 Ctrl-R から Ctrl-G → 何も文書に入らず、登録の前の表示に戻る。
  - `M031-CF-1`（SC2）: `mkdir -p ~/.config/ibus-sekka` の後にテキストエディターで `$HOME/.config/ibus-sekka/config.json` に `{"TriggerKey": ["Control+space"], "SandS": true}` を保存し、ほかの窓へ切り替えて戻る → `Kanji` + Ctrl+Space で第1候補に変わり、`Kanji` + Ctrl-J では変換しない。保存しただけ（フォーカスを動かす前）では変わらないことも書く。
  - `M031-SS-1`（SC4）: Space を押したまま `k`、離して `anji`、Ctrl+Space → 大文字の付いた `Kanji` として変換でき、Space の離しで空白が入らない。
  - `M031-SS-2`（SC4）: Space を押して離すだけ（単打）→ 空白がちょうど1つ入り、止まらず続けて打てる（空白が2つ以上入る・止まらない往復は「否」、SYNTHESIS Still unknown「送り返した Space が空白になり往復しないか」）。
  - `M031-NT-1`（SC3）: 設定ファイルに `"DictionaryPath": "/nonexistent/master-dict.db"` を足して保存し、`ibus restart`、テキストエディターに戻って `Kanji` → GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回、最初の打鍵で候補の上の1行に同じ知らせ、打鍵は止まらない。ほかの窓へ切り替えて戻り続けて打っても通知は繰り返さない。最後に `DictionaryPath` の行を消して `ibus restart` し、漢字に戻ることを見る。
- 冒頭の説明と注: 「Ctrl-R（単語登録）は M031 まで使わない」の注を、M031 で単語登録の行を足したことに改める。`M030-ED-5` の行は M030 の記録（合否・備考）を変えず、期待の文に M030 の時点の行であることを括弧で足す。ユーザー辞書の注（「fcitx5 と IBus を同時に動かす…知らせは M031 で」）を、M031 で知らせ（`Sekka: ユーザー辞書を開けません`）が出るようになったことに改める（`test_user_dictionary_note_r1` を合わせて直す）。表の前の注に、設定ファイルを書いた行の後は変換キーが Ctrl+Space になること、学習で第1候補が変わること、往復の見分け方を書く。
- 入れる前の設定と外す手順（INTENT N5、judgment: 「M029・M030 と同じ仮想環境で確かめ、入れる前の設定と外す手順を手順書に持つ」）: M029・M030 のまま使い、ホストの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れる手順を足さない。設定ファイルは仮想環境の中の `~/.config/ibus-sekka/` だけで、ディスクのイメージを消せば消える、と書く。
- M031 の記録欄（Interface contract）: 値は空のまま置き、「作者が全ての product の task の land の後・final review の前に打ち、`#### 作者の返答の形` を `wip/m031-ci` の draft PR（と ship で作る milestone の PR）のコメントに貼る」と書く。コーダーは作者の観察を作らない。
- 使い方の文書 `ibus-sekka/docs/usage.md`（新しい、日本語。公開ミラーと英語版は M032）: 設定ファイルの置き場所と JSON の例、8項目の名前・型・既定値（T001 の Interface contract「設定ファイル」のとおり）、効く時期（キーの6項目は次のフォーカスから、辞書の場所2つは `ibus restart` の後）、受け付けない値の扱い（その項目だけ既定値と知らせ）、知らせの種類と出方（デスクトップの通知と候補の上の1行、状態が変わるまで1回）、単語登録・SandS・sticky shift の操作は fcitx5 版と同じ打鍵であること（fcitx5 版の `fcitx5-sekka/docs/usage.md` へのリンク）と IBus での表示（登録の読みとプロンプトは候補の上の1行）、既知の制限（キーの離しを渡さないアプリでは SandS が働かない、古い Qt5・XIM のアプリで ForwardKeyEvent が届かないことがある、SYNTHESIS Still unknown）。
- 検査: `tools/tests/test_ibus_manual_check.py` に、M031 の6行が5列で M030 の行の後にこの順にあること、期待の文に SYNTHESIS の決定の要の語（`読み 登録` の形・下線・カーソル・`Control+space`・次のフォーカス・単打で空白が1つ・`Sekka: マスター辞書が見つかりません`・`ibus restart`・繰り返さない）があること、`### M031 の記録` に Interface contract の全ての項目と `#### 作者の返答の形` があること（値の空・非空は見ない。T009 が埋めても落ちない形）、改めた注を足し、既存の検査のうち M031 で改めた注を見るもの（`test_m030_notes`・`test_m030_editor_rows`・`test_user_dictionary_note_r1`）を新しい文に合わせる。M029・M030 の記録の検査は緑のまま。新しい `tools/tests/test_ibus_usage.py` に、使い方の文書が8項目の名前と既定値・置き場所・効く時期（次のフォーカス・`ibus restart`）・知らせの文を持つことを足す。記録の書き方は検査の抜き出しの規則に合わせる（LESSONS 028）。表の行は5列のまま、値に `|` を入れない。
- コミットしない。試しのファイルを作業ツリーに残さない（LESSONS 030）。

## Interface contract

<!-- 設定ファイル（T001 が定める。T002・T005・T006・T007 が使う） -->

- 置き場所: `$XDG_CONFIG_HOME/ibus-sekka/config.json`（`XDG_CONFIG_HOME` が未設定・空・相対なら `$HOME/.config/ibus-sekka/config.json`）。ibus-sekka は読むだけで書かない。
- 形: UTF-8 の JSON のオブジェクト（先頭の BOM は捨てる）。項目と型と既定値: `"DictionaryPath"`: 文字列（`""`＝今の探し方）、`"UserDictionaryPath"`: 文字列（`""`＝今の `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）、`"TriggerKey"`: 文字列の配列（`["Control+j"]`）、`"SandS"`: 真偽（`false`）、`"StickyShiftKey"`: 文字列（`""`＝なし）、`"HintKey"`: 文字列（`"semicolon"`）、`"SelectionKeys"`: 文字列（`"asdfjkl"`）、`"CandidateLayout"`: `"Vertical"` か `"Horizontal"`（`"Vertical"`）。`DictionaryPath`・`UserDictionaryPath` に書いたパスにファイルが無いときは「見つからない」と同じ扱い（マスター辞書なら `DictOpen::NoPath` の知らせ）。キーの文字列は fcitx5 の書き方（`Control+j`・`semicolon`・`Control+space`）で、libsekka の `sekka_key_from_string` が読む。無い項目は既定値、知らない項目の名前は無視する。
- ファイルが無い（NotFound）・0 バイト・空白だけ: 8項目すべて既定値、問題なし。JSON として読めない・オブジェクトでない・NotFound 以外の読み込みの失敗: 8項目すべて既定値、問題は Unreadable。項目の型の誤り・libsekka が受け付けない値: その項目だけ既定値、問題は Rejected にその項目の名前（上の項目の順）。受け付けの規則はほかは `windows-sekka/config/src/lib.rs` の `load` と同じ。
- 効く時期: キーの6項目（`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）は、`CreateEngine` と各エンジンの `FocusIn` でファイルのバイト列が前回と違うときに読み直して当てる。`ProcessKeyEvent` の間は変わらない。辞書の場所2つはプロセスの起動のときの1回だけ（エンジンの再起動まで前の辞書のまま）。

<!-- 知らせの文と送り方（T003 が定める。T006・T007 が使う） -->

- 知らせの種類と文（日本語の固定の文。打鍵・辞書の中身を入れない）: マスター辞書が見つからない（`DictOpen::NoPath`）＝`マスター辞書が見つかりません`、マスター辞書を開けない（`DictOpen::Failed`）＝`マスター辞書を開けません`、ユーザー辞書を開けない（`DictOpen::Failed`、ほかのプロセスが握っているときを含む）＝`ユーザー辞書を開けません`、設定の問題（`ConfigProblem::Unreadable` か `Rejected`）＝`設定に誤りがあります`。
- デスクトップの通知: 種類ごとに1つ、セッションバスの `org.freedesktop.Notifications` の `Notify(susssasa{sv}i)` を返事を待たずに送る。app_name `"Sekka"`、replaces_id 0、app_icon `""`、summary `"Sekka: " + 文`、body は種類と対処の日本語（辞書はパスを含めてよい、設定は Rejected の項目の名前を `、` でつなぐ。打鍵・辞書の中身・設定の値は入れない）、actions 空、hints `{"urgency": BYTE 1}`、expire_timeout -1。
- 候補の上の1行（補助の文字）の知らせ: `"Sekka: "` に、まだ1行に見せていない今の知らせの文を種類の順（マスター・ユーザー・設定）に `" / "` でつないだもの（例 `Sekka: マスター辞書が見つかりません / 設定に誤りがあります`）。属性なし。
- 「1回」: 知らせの状態はプロセスで1つ（エンジンのオブジェクトに持たない）。種類ごとに最後に知らせた中身の鍵を持ち、同じ鍵なら通知も1行も繰り返さない。設定の問題が消えたら鍵を消し、再び問題になれば（別の中身でも同じ中身でも）もう一度知らせる。辞書の知らせの状態はエンジンの再起動まで変わらない。
- 時点: 辞書の知らせは `main` が IBus に名乗った後に通知を送り、設定の知らせは起動の読み込みと `CreateEngine`・`FocusIn` の読み直しで鍵が変わったときに送る。1行の知らせは、次の押しの `ProcessKeyEvent` の書き出しで出し、そのプリエディットが空に戻るまで（確定・取消・reset・フォーカスの移動で表示が空になるまで）残し、その後は出さない。キーの食べる・素通しの答えは知らせで変えない。

<!-- 登録中の表示（T004 が定める。T007 が手順書の期待に写す） -->

- 登録中（`sekka_context_is_registering` が真）の `UpdatePreeditText`: 文＝`sekka_context_get_preedit`（組み立て中の語）、cursor_pos＝`sekka_context_get_preedit_cursor_pos` を文字数に直した値、属性＝`[segment_start, cursor)` だけに下線（type 1・SINGLE）。segment_start は `sekka_context_get_registration_segment_start` のバイトのオフセットを文字数に直した値で、-1・cursor より後・空の区間なら下線なし。語のほかの部分には属性を付けない。mode は CLEAR（0）。
- 登録中の `UpdateAuxiliaryText`（補助の文字の優先の (1)）: `sekka_context_get_registration_reading` + `" "` + `sekka_context_get_registration_prompt` を属性なしで（トップの段は「読み 登録 」の形、例 `せっか 登録 `。入れ子は INTENT E3 の期待（libsekka のプロンプトのとおり、例 `せき 登録 `）に合う組み立て）。
- 登録中の `UpdateLookupTable` は今の `current_page` のまま同時に送る。登録をやめた後（Enter・Esc・Ctrl-G・フォーカスの移動）は、その後の libsekka の状態から組み立てる（フォーカスの移動では何も確定せず、空のビューを送る）。

<!-- 手順書の M031 の行と記録欄（T007 が定める。T009 が使う） -->

- `ibus-sekka/docs/manual-check.md` の `## 確認の表` に、既存の M029・M030 の行の後に、id が `M031-RG-1`・`M031-RG-2`・`M031-CF-1`・`M031-SS-1`・`M031-SS-2`・`M031-NT-1` の6行をこの順に同じ5列（id・手順・期待・合否・備考）で置く。M031 の行の合否と備考は T007 では空で、T009 が作者の記録を写す（合否は「合」か「否」）。
- `## 記録欄` に `### M031 の記録` を置き、項目 `- 日付:`・`- 確かめたコミット:`・`` - `flake.lock` の nixpkgs の rev: ``・`- 仮想環境の ibus の版:`・`- 仮想環境の GNOME（gnome-shell）の版:`・`- PR のコメントの URL:`・`- 入れる前の入力ソース:`・`- 入れる前のフレームワーク:`・`- 外す手順: 入力ソースの一覧が元に戻ったか:`・`- 外す手順: 仮想環境を止めたか:`・`- 外す手順: ディスクのイメージと out-link を消したか:`・`- 気づいたこと:` を1行ずつ持つ。T007 では値は空で、T009 が作者の記録を写す。
- 同じ節に `#### 作者の返答の形` を置き、作者が PR のコメントにそのまま貼って埋める fenced code block（M031 の6行の `id: 合否 / 備考` の行と、上の記録の項目を1行ずつ）を持つ。

## Intent coverage

- SC2
- SC3
- SC4

## Acceptance criteria

1. SC4: `ibus-sekka/docs/manual-check.md` の確認の表に `M031-RG-1`・`M031-RG-2`・`M031-SS-1`・`M031-SS-2` の行があり、期待が SYNTHESIS の決定どおり（候補の上の1行に「読み 登録 」、プリエディットの今打っている区切りだけに下線とカーソル、Enter で確定し次の変換の第1候補、Esc・Ctrl-G で登録の前に戻る、Space を押したままの英字が大文字で離しても空白なし、単打で空白がちょうど1つで往復しない）で、PLAN.md の Surface contract「IBus が既定のデスクトップのテキストエディタ」の Walkthrough と合っている。冒頭の「Ctrl-R は M031 まで使わない」の注が改められている。突き合わせた SYNTHESIS の決定と libsekka・fcitx5 版の文が task の Log にある。
2. SC2: 同じ表に `M031-CF-1` の行があり、設定ファイルの置き場所と JSON・次のフォーカスから効くこと・Ctrl+Space で変換し Ctrl-J で変換しないことが期待にある（Surface contract「IBus 版の設定」と合う）。`ibus-sekka/docs/usage.md` が8項目の名前・既定値・効く時期を書き、`tools/tests/test_ibus_usage.py` がそれを確かめて緑。
3. SC3: 同じ表に `M031-NT-1` の行があり、`DictionaryPath` を無いパスにして `ibus restart` すると GNOME の通知に「Sekka: マスター辞書が見つかりません」が1回出て、最初の打鍵で候補の上の1行に同じ知らせが出て、打鍵が止まらず、繰り返さないことと、元に戻す手順が期待にある（Surface contract「デスクトップの通知」と合う）。
4. `## 記録欄` に `### M031 の記録` と Interface contract の全ての項目（外す手順の3項と入れる前の2項は別々の行）と `#### 作者の返答の形` の fenced code block が空の値で置かれ、記録を手順書と PR のコメントの両方に載せること・打つ時期が書かれている。ホストの入力メソッドの設定に触れる手順が無い（N5）。
5. `tools/tests/test_ibus_manual_check.py` と `tools/tests/test_ibus_usage.py` が AC1〜4 の構造を確かめて緑で、`tools/tests` の全体も緑。

## Verify

```bash
nix develop --command bash -c 'set -e
python3 -m pytest -p no:cacheprovider tools/tests/test_ibus_manual_check.py tools/tests/test_ibus_usage.py
for id in M031-RG-1 M031-RG-2 M031-CF-1 M031-SS-1 M031-SS-2 M031-NT-1; do grep -qF "| $id |" ibus-sekka/docs/manual-check.md; done
grep -qF "### M031 の記録" ibus-sekka/docs/manual-check.md
grep -qF "#### 作者の返答の形" ibus-sekka/docs/manual-check.md
grep -qF "Sekka: マスター辞書が見つかりません" ibus-sekka/docs/manual-check.md
if grep -qF "Ctrl-R（単語登録）は M031 まで使わない" ibus-sekka/docs/manual-check.md; then exit 1; fi
for item in DictionaryPath UserDictionaryPath TriggerKey SandS StickyShiftKey HintKey SelectionKeys CandidateLayout; do grep -qF "$item" ibus-sekka/docs/usage.md; done
grep -qF "ibus-sekka/config.json" ibus-sekka/docs/usage.md
python3 -m pytest -p no:cacheprovider tools/tests'
```

Heavy: no

## Log

- 2026-12-20 — created by planner
- 2026-12-21 — build_T007: `ibus-sekka/docs/manual-check.md` に M031 の6行（M031-RG-1・RG-2・CF-1・SS-1・SS-2・NT-1、5列、M030 の行の後、合否と備考は空）、M031 の注（学習・英字は Super+Space で US に切り替えて打つ・効く時期・変換キー・往復の見分け方・知らせ）、`### M031 の記録`（Interface contract の12項目、外す手順の3項と入れる前の2項は別の行、値は空）と `#### 作者の返答の形`（`M031-xx: 合否= / 備考=` の6行と記録の項目の fenced code block）を足した。冒頭の「Ctrl-R（単語登録）は M031 まで使わない」を「M031 から Ctrl-R（単語登録）を打つ」に改め、`M030-ED-5` は合否・備考を変えずに期待の頭に「（M030 の時点の行。…）」を足し、ユーザー辞書の注を M031 からの「Sekka: ユーザー辞書を開けません」に改めた。外す手順と冒頭に、設定ファイルは仮想環境の中の `~/.config/ibus-sekka/config.json` だけでイメージを消せば消えることを書いた（N5、ホストの設定に触れる手順は足していない）。新しい `ibus-sekka/docs/usage.md`（日本語、英語版は M032）に置き場所・JSON の例・8項目の型と既定値・効く時期・受け付けない値・辞書の探し方・知らせの4つの文と出方・単語登録と SandS の IBus での見え方（fcitx5 版 usage へのリンク）・既知の制限を書いた。
- 2026-12-21 — build_T007: 突き合わせ（LESSONS 023・029）。SYNTHESIS と T004 の Interface contract: 登録中はプリエディット＝組み立て中の語・`[segment_start, cursor)` だけに下線・カーソル、候補の上の1行＝読み + " " + プロンプト（`せっか 登録 `）。T001: 8項目・既定値・キーは次のフォーカス（CreateEngine・FocusIn）、辞書の場所は再起動。T003: 文 `マスター辞書が見つかりません` など、`Sekka: ` を付けた通知と1行、状態が変わるまで1回、1行はプリエディットが空に戻るまで。fcitx5 版 `fcitx5-sekka/docs/usage.md` の単語登録の節（Enter で確定し次の第1候補、Esc・Ctrl-G で Ctrl-R の直前へ、`Ishi` Ctrl-J `Bi` なら Bi だけに下線）と SandS の表、`e2e/test_word_registration.py`（Sekka C-j C-r Seki C-j Ka C-j Enter、補助は `登録 `）。libsekka（この worktree の v0.19.0）を /tmp の使い捨ての crate から C ABI で呼び、手確認と同じ SKK-JISYO.L（SHA256 c791f578…、FetchSkkJisyo.cmake と同じ）の辞書で確かめた: `Sekka` C-j → 石化、C-r → reading `せっか`・prompt `登録 `・preedit 空、`Ishi` C-j → 石（seg 0・cur 3）、`Ka` C-j → 石蚊（seg 3・cur 6、蚊だけ）、Enter → 確定「石蚊」・forward なし（改行なし）、次の `Sekka` C-j → 石蚊。Esc・C-g → 石化 に戻り確定なし。TriggerKey Control+space・SandS: Space 押し→k→Space 離し→`anji` → `Kanji`、離しは forward なし、C-Space → 漢字、Enter → 確定と forward（改行）。空のプリエディットで Space 単打 → 離しで forward 1回。`abc` + 単打 → 確定 `abc `。`Kanji` + C-j → `Kanji` を確定して C-j を forward（変換しない）。マスター辞書なしで `Kanji` C-Space → ユーザー辞書の学習から 漢字 になり、`Nihongo` → にほんご、Esc は確定する。
- 2026-12-21 — build_T007: Surface contract からのずれ（期待を libsekka の実際の動きに合わせた）: (1) NT-1 の「変換しても漢字にならない」は、前の行で学習した `Kanji` がマスター辞書なしでもユーザー辞書から 漢字 になるので成り立たない。判定は学習していない `Nihongo` のガイド `[にほんご]`（`[日本語]` にならない）で行い、学習を汚さないよう Ctrl-G で消す形にし、元に戻した後は `Nihongo` + Ctrl+Space → 日本語 で確かめる。(2) RG-1 の例の語は E2E の 石火 でなく、フル辞書の第1候補をつないだ 石蚊（辞書に無い語なので登録の効き目が見分けられる）。(3) CF-1・NT-1 の JSON と端末のコマンドは Super+Space で US に切り替えて打つ（Sekka のまま打つと大文字や `"` が変換の打鍵になる）。検査: `test_no_host_input_method_settings` は `.config/ibus` を `ibus-sekka` が続かないときだけ禁じる形にした（仮想環境の中の IBus 版の設定ファイルは N5 の許す範囲）。`test_m030_notes`・`test_m030_editor_rows`・`test_user_dictionary_note_r1` を新しい文に合わせ、M031 の行・注・記録欄・返答の形の検査と `tools/tests/test_ibus_usage.py` を足した。
- 2026-12-21 — build_T007: Verify（dispatch_driver verify）pass: 対象の2ファイル 43 passed、tools/tests 全体 449 passed、grep の検査もすべて通った。
- 2026-12-20 — orchestrator Verify (sidecar gsd-path-verify/task-t007-verify): pass, exit 0; output tail:
  ```
  tools/tests/test_ibus_manual_check.py .................................. [ 47%]
  ..                                                                       [ 48%]
  tools/tests/test_ibus_usage.py .......                                   [ 49%]
  tools/tests/test_icon.py ............                                    [ 52%]
  tools/tests/test_libsekka_flake.py .....                                 [ 53%]
  tools/tests/test_mirror.py ................                              [ 57%]
  tools/tests/test_package_deps.py .............                           [ 59%]
  tools/tests/test_public_workflows.py ................................... [ 67%]
  .....                                                                    [ 68%]
  tools/tests/test_readme_install.py ..................................... [ 77%]
  .....                                                                    [ 78%]
  tools/tests/test_windows_dictionary.py ........                          [ 79%]
  tools/tests/test_windows_installer.py .........................          [ 85%]
  tools/tests/test_windows_public_workflows.py .....................       [ 90%]
  tools/tests/test_windows_publish.py ....                                 [ 91%]
  tools/tests/test_windows_readme.py ..................................... [ 99%]
  ...                                                                      [100%]
  
  ============================= 449 passed in 3.46s ==============================
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t007-verify' is dirty
  ```
