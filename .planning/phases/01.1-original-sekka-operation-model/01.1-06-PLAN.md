---
superseded_by: "Phase 1.2"
superseded_at: 2026-09-20
superseded_reason: "G-01.1-2 の根本原因が D-08（確定済みをアプリから取り返して選び直す設計）にあり、Phase 1.2 で実現方式ごと再設計する。本プランが守ろうとしている applyPendingDelete() の BackSpace フォールバック経路は再設計で消える可能性が高いため実行しない"
phase: 01.1-original-sekka-operation-model
plan: 06
type: execute
wave: 2
depends_on: ["01.1-05"]
files_modified:
  - fcitx5-sekka/src/sekka.cpp
  - fcitx5-sekka/test/check_backspace_fallback.sh
  - fcitx5-sekka/test/CMakeLists.txt
  - tools/uat/sekka-uat-start-gui.sh
  - tools/uat/sekka-uat-stop.sh
  - tools/uat/README.md
autonomous: true
gap_closure: true
gap_ids: [G-01.1-2]
requirements: [FR-001, FR-003]

estimate:
  tokens: 55000
  raw_tokens: 55000
  tasks: 3
  confidence: low

must_haves:
  truths:
    - "SurroundingText 非対応アプリ向けの BackSpace フォールバックは、削除する1文字につき forwardKey を1回だけ呼ぶ（fcitx5-keyman 参照実装と同じ形。01.1-RESEARCH.md Pattern 1）"
    - "fcitx5 の Wayland v2 フロントエンドが press 呼び出しから PRESSED+RELEASED を自動送出する仕様と二重にならず、zwp_virtual_keyboard_v1 へ余分な RELEASE イベントが流れない"
    - "削除経路（deleteSurroundingText / BackSpace フォールバック）のどちらを通ったかと削除文字数が fcitx5 のログに Info レベルで残り、実機検証でどちらの経路を検証したのか事後に確認できる"
    - "同じ逸脱（press/release を明示して2回呼ぶ形）が再び入ったら ctest が失敗する。そのガードが欠陥入りのソースに対して実際に失敗することを確認済みである"
    - "隔離 fcitx5 の起動・停止手順がリポジトリに固定され、dbus-run-session を使わず、実デスクトップのセッションバスと ~/.config/fcitx5 に触れない"
    - "開発ビルドのインストール先は <repo>/.sekka-prefix 配下だけで、システム領域には一切書き込まない"
    - "この gap は自動テストでは閉じない。実 Wayland の非 SurroundingText アプリでの手動確認が 01.1-UAT.md に残り、ユーザーが pass を報告するまで open のままである"
  artifacts:
    - path: "fcitx5-sekka/src/sekka.cpp"
      provides: "applyPendingDelete() の BackSpace フォールバック（1回呼びループ）と、削除経路のログ出力"
      contains: "forwardKey(Key(FcitxKey_BackSpace))"
    - path: "fcitx5-sekka/test/check_backspace_fallback.sh"
      provides: "BackSpace フォールバックの呼び出し形を固定するソース契約テスト（ctest から実行）"
      contains: "FcitxKey_BackSpace"
    - path: "tools/uat/sekka-uat-start-gui.sh"
      provides: "隔離 HOME/XDG・専用 dbus-daemon・実 Wayland ソケット接続で開発ビルドの fcitx5 を起動する手順（リポジトリ固定版）"
      contains: "dbus-daemon"
  key_links:
    - from: "fcitx5-sekka/test/CMakeLists.txt"
      to: "fcitx5-sekka/test/check_backspace_fallback.sh"
      via: "add_test でソース契約テストを ctest に登録する"
      pattern: "add_test\\(NAME BackSpaceFallbackContract"
    - from: "tools/uat/sekka-uat-start-gui.sh"
      to: ".sekka-prefix/lib64/fcitx5"
      via: "FCITX_ADDON_DIRS で開発ビルドのアドオンを先に探索させる"
      pattern: "FCITX_ADDON_DIRS"
  prohibitions:
    - statement: "実デスクトップのセッションバス（org.fcitx.Fcitx5 が activatable な DBus）に触れてはならない。dbus-run-session は使用禁止（DBus activation が実環境 HOME の fcitx5 を起動して設定を壊した実績がある）"
      status: resolved
      verification: judgment
    - statement: "実行エージェント（executor）は fcitx5・dbus-daemon を起動しない。起動は手動検証（UAT）の担当で、リポジトリに固定したスクリプト経由で行う"
      status: resolved
      verification: judgment
    - statement: "cmake --install の書き込み先は <repo>/.sekka-prefix 配下に限る。システム領域や ~/.config/fcitx5 へは書き込まない"
      status: resolved
      verification: command
---

<objective>
UAT gap **G-01.1-2** を閉じる。`fcitx5-sekka/src/sekka.cpp` の `applyPendingDelete()` が、SurroundingText 非対応アプリ向けの BackSpace フォールバックで `forwardKey` を press 用・release 用に明示して2回呼んでいる（175-178 行）。ところが fcitx5 5.1.16 の Wayland v2 フロントエンド `WaylandIMInputContextV2::forwardKeyDelegate` は、press 側の1回の呼び出しだけで PRESSED と RELEASED の2イベントを自動送出する実装になっている（上流ソースで直接確認済み）。結果として zwp_virtual_keyboard_v1 へ PRESS→RELEASE→RELEASE という不正な3イベント列が流れ、BackSpace が1文字削除として成立せず、確定済みの「蚊」が残ったまま選び直し後の「果」が追記されて「蚊果」になる。

修正は 01.1-RESEARCH.md Pattern 1 が引用した fcitx5-keyman 参照実装と同じ「1回呼びを n 回ループ」に戻すこと。

**検証方法の固有の制約（重要）:** この不具合は **DBus フロントエンドでも自動テストでも再現できない**。`dbusfrontend.cpp` の `forwardKeyImpl` は呼び出しを 1:1 で DBus シグナルへ中継するだけで、Wayland v2 のような press+release 自動展開を持たないためである（診断セッションで対照実験済み）。したがってこの gap の受け入れ基準には **実 Wayland の非 SurroundingText アプリでの手動確認が必ず含まれ、自動テストで閉じたことにしてはならない**。本プランは (1) 修正、(2) 同じ逸脱の再発を捕まえるソース契約テスト、(3) 手動確認を再現可能にする環境の固定、の 3 点を行い、最終判定は 01.1-UAT.md に残る手動項目に委ねる。

**01.1-05 に依存する理由:** 手動確認は隔離 fcitx5 に開発ビルドをインストールして行う 1 回きりの実機セッションで、同じセッションで UAT test 6（候補の重複と第1候補、= 01.1-05 が直す G-01.1-6a / G-01.1-6b）も再確認する。ファイルの競合はないが、インストールするビルドに 01.1-05 の修正が入っている必要があるため wave 2 に置く。

Purpose: 非 SurroundingText アプリでも選び直しが成立するようにし、参照実装から逸脱した呼び出し形が再び入り込まないようにする。
Output: 1回呼びに戻した `applyPendingDelete()`、削除経路のログ、ctest に登録したソース契約テスト、リポジトリに固定した隔離 fcitx5 の起動・停止スクリプト、そして UAT へ引き渡す手動検証項目。
</objective>

<execution_context>
@/home/yuta/Documents/sekka-fcitx5/.claude/gsd-core/workflows/execute-plan.md
@/home/yuta/Documents/sekka-fcitx5/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.planning/ROADMAP.md
@.planning/STATE.md
@.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md
@.planning/phases/01.1-original-sekka-operation-model/01.1-UAT.md
@.planning/debug/g-01.1-2-backspace-fallback.md
@.planning/phases/01.1-original-sekka-operation-model/01.1-01-SUMMARY.md
@fcitx5-sekka/src/sekka.cpp
@fcitx5-sekka/test/CMakeLists.txt

<interfaces>
既存の契約（このプランが前提にする）:
- `SekkaState::applyPendingDelete()`（sekka.cpp:165-179）は `sekka_context_take_pending_delete(ctx_)` で削除すべき **Unicode スカラー値の個数** n を取り出し、`ic_.capabilityFlags().test(CapabilityFlag::SurroundingText)` で 2 経路に分岐する。呼び出し元は `keyEvent` で、`checkAndCommit()` / `updatePreedit()` より **前**に実行される（sekka.cpp:79-81）
- `InputContext::forwardKey(const Key &rawKey, bool isRelease = false, int time = 0)` — isRelease は既定値 false
- fcitx5 5.1.16 `WaylandIMInputContextV2::forwardKeyDelegate` は `sendKeyToVK(..., isRelease ? RELEASED : PRESSED)` のあと `if (!isRelease) sendKeyToVK(..., RELEASED);` を行う（press 1 回の呼び出し = 打鍵 1 回分の 2 イベント）
- sekka.cpp:87 の `ic_.forwardKey(event.rawKey(), false)`（D-03 のキー転送）は **1 回の呼び出しで打鍵 1 回分**になるため正しい。本プランでは変更しない
- ログ: sekka.cpp は既に `FCITX_WARN()` を使っている。fcitx5 の LogLevel は Info=4 / Debug=5 で、隔離起動スクリプトは `--verbose='default=4,...'`（= Info まで）を渡す
- ビルド/インストール: `.planning/config.json` の workflow.build_command と、`fcitx5-sekka/build` の CMakeCache に記録された CMAKE_INSTALL_PREFIX（= <repo>/.sekka-prefix）

本プランで新設する契約:
- `fcitx5-sekka/test/check_backspace_fallback.sh <path-to-sekka.cpp>` — 契約違反なら非 0 終了＋理由を stderr に出す
- ctest 名 `BackSpaceFallbackContract`
- `tools/uat/sekka-uat-start-gui.sh` / `tools/uat/sekka-uat-stop.sh` — 隔離 fcitx5 の起動・停止
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Task 1: BackSpace フォールバックを参照実装どおりの1回呼びに戻し、削除経路をログに残す（sekka.cpp）</name>
  <files>fcitx5-sekka/src/sekka.cpp</files>
  <read_first>
    - fcitx5-sekka/src/sekka.cpp（`SekkaState::applyPendingDelete()` 165-179 行、呼び出し元 `keyEvent` 79-90 行、既存の `FCITX_WARN()` 使用箇所 262 行付近）
    - .planning/debug/g-01.1-2-backspace-fallback.md（Resolution の root_cause、Evidence の fcitx5 5.1.16 forwardKeyDelegate 実装と fcitx5-keyman の参照実装）
    - .planning/phases/01.1-original-sekka-operation-model/01.1-RESEARCH.md（Pattern 1 の参照実装コードと deleteSurroundingText の UCS4 文字数の注意）
    - .planning/phases/01.1-original-sekka-operation-model/01.1-UAT.md（Gaps の G-01.1-2、missing の 2 項目）
  </read_first>
  <action>
fcitx5-sekka/src/sekka.cpp の `SekkaState::applyPendingDelete()`:

(1) SurroundingText 非対応側の分岐を、n 回のループの中で `ic_.forwardKey(Key(FcitxKey_BackSpace));` を**1 回だけ**呼ぶ形にする（第2引数の isRelease は既定値 false のまま渡さない）。01.1-RESEARCH.md Pattern 1 が引用した fcitx5-keyman `engine.cpp` の `while (numOfDelete) { ic->forwardKey(Key(FcitxKey_BackSpace)); numOfDelete -= 1; }` と同じ形に戻すこと。

(2) その直上のコメントを次の趣旨に書き換える（根拠を残す。ただし**旧コードの断片をコメントに写さないこと** — 契約テストの grep が誤検出するため）:「SurroundingText 非対応アプリ向けのベストエフォートのフォールバック。fcitx5 の Wayland v2 フロントエンドは押下側の1回の呼び出しから押下と解放の2イベントを自動送出するため、ここでは1文字につき1回だけ呼ぶ。参照実装: fcitx5-keyman engine.cpp（01.1-RESEARCH.md Pattern 1）。根拠: .planning/debug/g-01.1-2-backspace-fallback.md」

(3) 両方の分岐に `FCITX_INFO()` で 1 行ずつログを出す。`deleteSurroundingText` 側は `"sekka: applyPendingDelete n=" &lt;&lt; n &lt;&lt; " path=deleteSurroundingText"`、フォールバック側は `"sekka: applyPendingDelete n=" &lt;&lt; n &lt;&lt; " path=forwardBackSpace"` とする（文字列 `path=forwardBackSpace` は実機検証でフォールバック経路を通ったことを確認するための目印なので、この綴りのまま使うこと）。ログは削除が必要なとき（n &gt; 0）だけ出るので常時のノイズにはならない。確定文字列そのものはログに出さない。Info レベルを使う理由は、隔離起動スクリプトが `--verbose='default=4'`（Info まで）で動いており Debug は既定で出ないため。ビルドが `FCITX_INFO` で通らない場合のみ `#include &lt;fcitx-utils/log.h&gt;` を足す。

(4) `sekka_context_take_pending_delete()` の戻り値の扱い（n &lt;= 0 なら何もしない）と deleteSurroundingText 側の `(-n, n)` は変更しない。
  </action>
  <verify>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; cmake --build fcitx5-sekka/build</automated>
    <fails_when>non-zero exit, or any "error:" line from the compiler</fails_when>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; test "$(grep -v '^[[:space:]]*//' fcitx5-sekka/src/sekka.cpp | grep -c 'forwardKey(Key(FcitxKey_BackSpace))')" = 1</automated>
    <fails_when>non-zero exit (the single-argument BackSpace forward appears zero times or more than once outside comments)</fails_when>
  </verify>
  <acceptance_criteria>
    - `cd "$(git rev-parse --show-toplevel)" && cmake --build fcitx5-sekka/build` が成功する
    - `grep -v '^[[:space:]]*//' fcitx5-sekka/src/sekka.cpp | grep -c 'forwardKey(Key(FcitxKey_BackSpace))'` が 1
    - `grep -v '^[[:space:]]*//' fcitx5-sekka/src/sekka.cpp | grep -cE 'forwardKey\(Key\(FcitxKey_BackSpace\)[[:space:]]*,'` が 0（コメント行は除外して数える）
    - `grep -c 'path=forwardBackSpace' fcitx5-sekka/src/sekka.cpp` が 1 かつ `grep -c 'path=deleteSurroundingText' fcitx5-sekka/src/sekka.cpp` が 1
    - `grep -c 'ic_.forwardKey(event.rawKey()' fcitx5-sekka/src/sekka.cpp` が 1（D-03 のキー転送は変更していない）
  </acceptance_criteria>
  <done>BackSpace フォールバックが1文字につき forwardKey を1回だけ呼ぶ形に戻り、どちらの削除経路を通ったかが fcitx5 のログで確認できる。</done>
</task>

<!-- planner-discipline-allow: forwardKey\(Key\(FcitxKey_BackSpace\)[[:space:]]*, -->

<task type="auto">
  <name>Task 2: 同じ逸脱を自動で捕まえるソース契約テストを ctest に登録する</name>
  <files>fcitx5-sekka/test/check_backspace_fallback.sh, fcitx5-sekka/test/CMakeLists.txt</files>
  <read_first>
    - fcitx5-sekka/test/CMakeLists.txt（全文。`gtest_discover_tests` の下に `add_test` を足す）
    - fcitx5-sekka/src/sekka.cpp（Task 1 適用後の applyPendingDelete）
    - .planning/phases/01.1-original-sekka-operation-model/01.1-UAT.md（G-01.1-2 の missing 2 項目 — DBus でも自動テストでも挙動としては再現できないこと）
  </read_first>
  <action>
この不具合は挙動として自動再現できない（DBus フロントエンドは 1:1 中継で Wayland v2 の自動展開を持たず、GoogleTest のモックには InputContext が無い）。そこで**呼び出し形そのものを固定するソース契約テスト**を回帰ガードとして置く。これは挙動テストの代わりではなく、参照実装からの逸脱の再混入を捕まえるためのものである。その位置づけをスクリプト冒頭のコメントに明記すること。

(1) `fcitx5-sekka/test/check_backspace_fallback.sh` を新規作成する（実行可能にする: `chmod +x`）。
  - shebang は `#!/usr/bin/env bash`、`set -euo pipefail`。
  - 第1引数で検査対象ソースのパスを受け取り、無ければ usage を出して非 0 終了。
  - 行頭が `//` の行（前後の空白を許す）を除外した本文に対して次の 2 つを数える:
    - 単一引数形の出現回数: 固定文字列 `forwardKey(Key(FcitxKey_BackSpace))` — ちょうど 1 でなければ失敗
    - 明示的な第2引数を伴う形の出現回数: ERE `forwardKey\(Key\(FcitxKey_BackSpace\)[[:space:]]*,` — 0 でなければ失敗
  - `grep -c` が 0 件のときに非 0 終了する点は `|| true` で吸収し、件数の比較で判定する。
  - 失敗時は stderr に理由を出す:「fcitx5 の Wayland v2 フロントエンドは押下側の1回の呼び出しで押下・解放の2イベントを送るため、BackSpace フォールバックは1文字につき1回だけ呼ぶこと。参照実装 fcitx5-keyman / 01.1-RESEARCH.md Pattern 1 / .planning/debug/g-01.1-2-backspace-fallback.md」
  - 成功時は検査したパスと件数を 1 行出して 0 で終了する。

(2) `fcitx5-sekka/test/CMakeLists.txt` の末尾に、このスクリプトを ctest に登録する:
  `add_test(NAME BackSpaceFallbackContract COMMAND "${CMAKE_CURRENT_SOURCE_DIR}/check_backspace_fallback.sh" "${CMAKE_SOURCE_DIR}/src/sekka.cpp")`
  （`cmake -S fcitx5-sekka` で構成しているので `CMAKE_SOURCE_DIR` は fcitx5-sekka ディレクトリを指す。既存の `gtest_discover_tests(sekka_test)` は残す）

(3) 登録後に `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON` を再実行してテストリストを更新する。

(4) ガード自体が欠陥を検出できることを確認する（ガードの反証テスト）。リポジトリのソースは書き換えず、scratchpad 上のコピーに逸脱を注入してスクリプトが非 0 で終わることを確かめる（下記 verify の 2 本目）。
  </action>
  <verify>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON &amp;&amp; ctest --test-dir fcitx5-sekka/build -R BackSpaceFallbackContract --output-on-failure --no-tests=error</automated>
    <fails_when>non-zero exit, "***Failed", or "No tests were found"</fails_when>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; tmp=fcitx5-sekka/build/sekka-mutated.cpp.tmp &amp;&amp; sed 's#ic_.forwardKey(Key(FcitxKey_BackSpace));#ic_.forwardKey(Key(FcitxKey_BackSpace), false);\n            ic_.forwardKey(Key(FcitxKey_BackSpace), true);#' fcitx5-sekka/src/sekka.cpp &gt; "$tmp" &amp;&amp; ! fcitx5-sekka/test/check_backspace_fallback.sh "$tmp" &amp;&amp; rm -f "$tmp"</automated>
    <fails_when>non-zero exit — the guard returned 0 on the mutated copy (it failed to detect the reintroduced defect), or the sed produced no change. 一時ファイルは gitignore 済みの build/ 配下に作り、成功時に削除する</fails_when>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; ctest --test-dir fcitx5-sekka/build --output-on-failure --no-tests=error</automated>
    <fails_when>non-zero exit, "***Failed" line, or "No tests were found"</fails_when>
  </verify>
  <acceptance_criteria>
    - `ctest --test-dir fcitx5-sekka/build -R BackSpaceFallbackContract --output-on-failure --no-tests=error` が成功する（"No tests were found" なら未達）
    - 欠陥を注入した一時コピーに対して `fcitx5-sekka/test/check_backspace_fallback.sh` が非 0 で終了する（ガードの反証テスト）
    - `test -x fcitx5-sekka/test/check_backspace_fallback.sh` が成功する
    - `grep -c 'add_test(NAME BackSpaceFallbackContract' fcitx5-sekka/test/CMakeLists.txt` が 1
    - `ctest --test-dir fcitx5-sekka/build --output-on-failure --no-tests=error` が全件成功する（既存 14 件 + 新規 1 件）
  </acceptance_criteria>
  <done>BackSpace フォールバックの呼び出し形が ctest で固定され、参照実装から逸脱した形を注入するとガードが実際に失敗することを確認済みである。</done>
</task>

<task type="auto">
  <name>Task 3: 実機手動検証の環境を固定し、開発ビルドを .sekka-prefix にインストールする</name>
  <files>tools/uat/sekka-uat-start-gui.sh, tools/uat/sekka-uat-stop.sh, tools/uat/README.md</files>
  <precondition>`grep -q "CMAKE_INSTALL_PREFIX:PATH=$(git rev-parse --show-toplevel)/.sekka-prefix" fcitx5-sekka/build/CMakeCache.txt` が成功すること（インストール先がリポジトリ内の .sekka-prefix であることの確認。一致しない場合は install を実行せず停止する）</precondition>
  <read_first>
    - /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/ae744733-a354-41c7-886c-fc149d23e8b2/scratchpad/sekka-uat-start-gui.sh（UAT で実際に使った起動スクリプト。存在すればこれを原本にする）
    - /tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/ae744733-a354-41c7-886c-fc149d23e8b2/scratchpad/sekka-uat-stop.sh（同、停止スクリプト）
    - .planning/STATE.md（Blockers/Concerns の隔離実行の前提条件）
    - .planning/phases/01.1-original-sekka-operation-model/01.1-UAT.md（Notes の「実機検証の前提条件」）
    - .planning/config.json（workflow.build_command）
  </read_first>
  <action>
手動確認はこのプランの受け入れ基準そのものなので、手順を session 依存の一時ディレクトリではなくリポジトリに固定する。

(1) `tools/uat/sekka-uat-start-gui.sh` と `tools/uat/sekka-uat-stop.sh` を作る。上の scratchpad の 2 本が読めるならそれを原本としてコピーし、読めない場合は下記の不変条件を満たすものを書き起こすこと。どちらの場合も次を満たすこと:
  - リポジトリのパスをハードコードせず `REPO="$(cd "$(dirname "$0")/../.." &amp;&amp; pwd)"` で求め、`PREFIX="$REPO/.sekka-prefix"` を使う
  - 専用の HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_CACHE_HOME / XDG_STATE_HOME / XDG_RUNTIME_DIR を `/tmp/sekka-uat` 配下に作る（AF_UNIX の 108 バイト制限のため短いパスを使う）
  - 実環境への接続を切る: `DISPLAY` / `DBUS_SESSION_BUS_ADDRESS` / `DBUS_STARTER_ADDRESS` / `DBUS_STARTER_BUS_TYPE` / `GTK_IM_MODULE` / `QT_IM_MODULE` / `XMODIFIERS` を unset する
  - Wayland ソケットだけは実環境のものを**絶対パス**で `WAYLAND_DISPLAY` に入れて共有する（XDG_RUNTIME_DIR を実環境に戻さないため）
  - **`dbus-run-session` は使わない**。`dbus-daemon --config-file=...` を servicedir なし（＝DBus activation を一切行わない設定）で起動し、`--print-address=3` でアドレスを受け取る
  - 既に `fcitx5` が動いていたら（`pgrep -x fcitx5`）エラーで停止する（input-method-v2 は 1 クライアントのみ）
  - `FCITX_ADDON_DIRS="$PREFIX/lib64/fcitx5:<システムの fcitx5>/lib/fcitx5"` と `XDG_DATA_DIRS="$PREFIX/share:..."` で開発ビルドを先に探索させる
  - `$XDG_CONFIG_HOME/fcitx5/conf/sekka.conf` に `DictionaryPath=$PREFIX/share/sekka/master-dict.db` などを書き、profile の入力メソッドを sekka のみにする
  - fcitx5 は `--ui=classicui`、不要アドオンを `--disable=`、`--enable=dbus,dbusfrontend,wayland,waylandim,classicui,keyboard,sekka`、`--verbose='default=4,sekka=5'`、ログは `/tmp/sekka-uat/log/fcitx5.log` に出す（Info レベルまで出るので Task 1 の削除経路ログが残る）
  - 停止スクリプトは `/tmp/sekka-uat/fcitx5.pid` と `dbus.pid` を kill するだけ
  - 両方 `chmod +x` する

(2) `tools/uat/README.md` に、この 2 本の使い方と**禁止事項**を書く: 実デスクトップのセッションバスに触れないこと、`dbus-run-session` 使用禁止（実環境 HOME の fcitx5 設定を壊した実績がある）、起動前に実デスクトップの fcitx5 を止める必要があること、ログの場所、停止の仕方。あわせて G-01.1-2 の手動確認手順（下記 human-check と同じ内容）を「非 SurroundingText アプリでの選び直し確認」として載せる。

(3) 開発ビルドを `.sekka-prefix` にインストールする（precondition を先に確認すること）:
  `cd libsekka &amp;&amp; SEKKA_PREFIX="$(git rev-parse --show-toplevel)/.sekka-prefix" cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib`、続いて
  `PKG_CONFIG_PATH="$(git rev-parse --show-toplevel)/.sekka-prefix/lib/pkgconfig" cmake --build fcitx5-sekka/build &amp;&amp; cmake --install fcitx5-sekka/build`。
  インストール後に `.sekka-prefix/lib64/fcitx5/libsekka.so`（または `sekka.so`。実際の生成名を `ls` で確認する）と `.sekka-prefix/share/fcitx5/addon/sekka.conf` が存在することを確認する。

(4) **executor は fcitx5 も dbus-daemon も起動しないこと。** 起動は手動検証（UAT）の担当で、ユーザーが実デスクトップの fcitx5 を止めてから行う必要がある。
  </action>
  <verify>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; bash -n tools/uat/sekka-uat-start-gui.sh &amp;&amp; bash -n tools/uat/sekka-uat-stop.sh &amp;&amp; test -x tools/uat/sekka-uat-start-gui.sh &amp;&amp; test -x tools/uat/sekka-uat-stop.sh</automated>
    <fails_when>non-zero exit (syntax error in either script, or missing executable bit)</fails_when>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; test "$(grep -c 'dbus-run-session' tools/uat/sekka-uat-start-gui.sh)" -le 1 &amp;&amp; grep -q 'dbus-daemon --config-file' tools/uat/sekka-uat-start-gui.sh</automated>
    <fails_when>non-zero exit (dbus-run-session appears as anything other than at most one prohibition note, or the isolated dbus-daemon launch is missing)</fails_when>
    <automated>cd "$(git rev-parse --show-toplevel)" &amp;&amp; ls .sekka-prefix/lib64/fcitx5/*sekka*.so &amp;&amp; ls .sekka-prefix/share/fcitx5/addon/sekka.conf &amp;&amp; ls .sekka-prefix/lib/libsekka.so*</automated>
    <fails_when>non-zero exit (the dev build was not installed into the repository-local prefix)</fails_when>
    <human-check>
      <test>
        以下は実 Wayland のデスクトップでのみ実行できる（DBus フロントエンドでも自動テストでも再現不能な不具合のため、この確認をもって初めて G-01.1-2 を閉じる）。

        準備:
        1. 実デスクトップの常駐 fcitx5 を止める（`pkill -x fcitx5`）。起動中だと隔離 fcitx5 が起動を拒否する。
        2. `tools/uat/sekka-uat-start-gui.sh` を実行する。`dbus-run-session` は絶対に使わない。
        3. 使用した fcitx5 のバージョンを記録する（`fcitx5 -v`）。

        (A) G-01.1-2 本体 — 非 SurroundingText アプリでの選び直し:
        4. Alacritty（UAT test 4/5 で非 SurroundingText 経路として使ったアプリ）を隔離環境から起動し、シェルのプロンプトで `Ka` と打つ。
        5. Ctrl-J を押して第1候補（か / 蚊）を確定する。
        6. もう一度 Ctrl-J を押して選び直しモードに入り、Ctrl-J を数回押して別の候補にしてから Enter で確定する。
        7. `grep 'path=' /tmp/sekka-uat/log/fcitx5.log` を実行し、手順 6 の時点のログ行が `path=forwardBackSpace` であることを確認する（`path=deleteSurroundingText` ならそのアプリは SurroundingText 対応であり、この確認は成立していない。別の非対応アプリで再実行すること）。

        (B) 同じセッションで UAT test 6 の再確認（01.1-05 の修正分）:
        8. gedit で `OkonaU` + Ctrl-J + Ctrl-J と打ち、候補ウィンドウをスクリーンショットする。
        9. gedit で `kanJi` + Ctrl-J と打ち、確定された文字列を確認する。

        終了後: `tools/uat/sekka-uat-stop.sh` で停止する。
      </test>
      <expected>
        (A) 手順 6 の結果、確定済みの1文字が**削除されてから**選び直した候補が入り、テキストが「蚊果」のような 2 文字の追記にならない。ログに `path=forwardBackSpace` が出ている（フォールバック経路を通ったことの証拠）。
        (B) 手順 8: 候補ウィンドウに同一表記の重複がなく（「行う」が 1 件）、ひらがな・カタカナ・全角英字・半角英字の 4 候補が 1 ページ目に見える。手順 9: `kanJi` の確定結果が「感じ」であり「缶じ」ではない。
      </expected>
      <why_human>DBus フロントエンドの forwardKeyImpl は呼び出しを 1:1 中継するだけで Wayland v2 の press+release 自動展開を持たないため、この不整合は DBus ドライバでも GoogleTest でも再現できない（診断セッションで対照実験済み）。実際の zwp_virtual_keyboard_v1 への配送とクライアントアプリの反応は実 Wayland コンポジタ上でしか観測できない。(B) の候補ウィンドウの見え方も UI レンダリングであり自動テストでは検証できない（01.1-01-SUMMARY D6 と同じ理由）。</why_human>
    </human-check>
  </verify>
  <done>隔離 fcitx5 の起動・停止手順がリポジトリに固定され、開発ビルド（01.1-05 の修正込み）が .sekka-prefix にインストールされ、実 Wayland での手動確認項目が 01.1-UAT.md に引き渡されている。</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| fcitx5-sekka → クライアントアプリ | forwardKey / deleteSurroundingText がアプリのテキストを直接書き換える |
| 実行エージェント → 開発者のデスクトップ環境 | ビルド・インストール・検証手順が実デスクトップの fcitx5 と DBus セッションに触れうる |
| 隔離 fcitx5 → 実 Wayland コンポジタ | 隔離環境が実環境の Wayland ソケットだけを共有する |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-01.1-20 | Elevation of Privilege | インストール手順（cmake --install / cargo cinstall） | high | mitigate | Task 3 の precondition で `fcitx5-sekka/build` の CMAKE_INSTALL_PREFIX が `<repo>/.sekka-prefix` であることを assert し、一致しなければ install を実行せず停止する。cargo cinstall も `--prefix` を明示する |
| T-01.1-21 | Tampering | 実デスクトップの fcitx5 設定（~/.config/fcitx5） | high | mitigate | `dbus-run-session` を使わない（DBus activation が実環境 HOME の fcitx5 を起動して設定を上書きした実績がある）。起動スクリプトは servicedir なしの dbus-daemon を使い、HOME/XDG_* をすべて /tmp/sekka-uat 配下へ差し替える。executor 自身は fcitx5 も dbus-daemon も起動しない |
| T-01.1-22 | Denial of Service | クライアントアプリへの BackSpace 転送 | medium | mitigate | 削除は `sekka_context_take_pending_delete()` が返す n 回だけ。n は直前の確定文字列の Unicode スカラー値数（libsekka 側でテスト済み）で、上限は確定した候補の長さ。ループ回数を増やす変更は行わない |
| T-01.1-23 | Information Disclosure | 新設したログ出力 | low | mitigate | ログに出すのは削除文字数と経路名だけで、確定文字列・入力文字列は出さない。ログの出力先は隔離環境の /tmp/sekka-uat/log 配下 |
| T-01.1-24 | Repudiation | 回帰ガードの信頼性 | medium | mitigate | ガード自体が欠陥入りソースに対して失敗することを反証テストで確認する（Task 2 verify 2 本目）。挙動テストの代替ではないことをスクリプト冒頭に明記する |

新規パッケージの導入はない（Cargo.toml / CMake の依存を増やさない）ため、パッケージ正当性ゲート（T-*-SC）は該当しない。
</threat_model>

<verification>
Wave 終了時のフルスイート:
- `cd "$(git rev-parse --show-toplevel)/libsekka" && cargo test && cargo clippy -- -D warnings && cargo fmt --check` — 失敗条件: 非 0 終了、"test result: FAILED"、clippy の "error:" 行、rustfmt の "Diff in" 行（01.1-05 の非退行）
- `cd "$(git rev-parse --show-toplevel)" && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON && cmake --build fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure --no-tests=error` — 失敗条件: 非 0 終了、"***Failed" 行、"No tests were found"。既存 14 件に `BackSpaceFallbackContract` が加わって 15 件になること
- 手動項目（`<human-check>`）は verifier が 01.1-UAT.md へ引き渡す。ユーザーが (A) を pass と報告するまで G-01.1-2 は open のままとする
</verification>

<success_criteria>
- BackSpace フォールバックが fcitx5-keyman 参照実装と同じ1回呼びに戻り、Wayland v2 の自動 press+release 展開と二重にならない
- 同じ逸脱が再び入ったら `ctest` が落ちる（ガードの有効性を反証テストで確認済み）
- 実 Wayland の非 SurroundingText アプリでの手動確認手順がリポジトリに固定され、01.1-UAT.md の手動項目として残っている
- UAT gap G-01.1-2 は、ユーザーが手順 (A) を pass と報告した時点で閉じる（自動テストの成功では閉じない）
- ROADMAP Phase 01.1 成功基準 2 の「確定直後の再 Ctrl-J で確定語が消える」が SurroundingText 対応・非対応の両方で成り立つ
</success_criteria>

## Flagged Assumptions

- **コンポジタ側の受け取り方（AND ゲートの片側）**: 診断は「余分な RELEASE イベントを Hyprland（wlroots 系の virtual-keyboard 実装）が無害化できていない」ことを環境要因として挙げているが、zwp_virtual_keyboard_v1 のプロトコル仕様は重複 release を明示的に禁止していない。コード側の逸脱を直せば送出イベント列は正しくなるが、それで症状が消えることの最終確認は手動検証 (A) でしか取れない。(A) が fail の場合は、keycode 解決（`Key(FcitxKey_BackSpace)` が code=0 で渡ること）やフォーカス/シリアルの問題として再診断が必要（デバッグセッションの falsification_test 参照）。
- **非 SurroundingText アプリの同定**: Alacritty を非 SurroundingText アプリとして扱うのは UAT test 4/5 の実績に基づく推定である。手順 6 のログ確認（`path=forwardBackSpace`）が、そのアプリが本当にフォールバック経路を通ったことの一次確認になる。`path=deleteSurroundingText` が出た場合は別のアプリで再実行する。
- **手動検証スクリプトの原本**: `tools/uat/` に固定する 2 本は、UAT セッションで実際に動作した scratchpad のスクリプトを原本とする。scratchpad が消えている場合は action に列挙した不変条件から書き起こすことになり、初回実行時に調整が要る可能性がある。

## Artifacts this plan produces

- `fcitx5-sekka/src/sekka.cpp`: `applyPendingDelete()` の1回呼びループ、削除経路ログ（`path=deleteSurroundingText` / `path=forwardBackSpace`）
- `fcitx5-sekka/test/check_backspace_fallback.sh`: ソース契約テスト（新規、実行可能）
- `fcitx5-sekka/test/CMakeLists.txt`: ctest 登録 `BackSpaceFallbackContract`
- `tools/uat/sekka-uat-start-gui.sh` / `tools/uat/sekka-uat-stop.sh` / `tools/uat/README.md`: 隔離 fcitx5 の起動・停止手順と禁止事項（新規）
- 01.1-UAT.md へ引き渡される手動検証項目（実 Wayland の非 SurroundingText アプリでの選び直し、および UAT test 6 の再確認）

<output>
Create `.planning/phases/01.1-original-sekka-operation-model/01.1-06-SUMMARY.md` when done
</output>
