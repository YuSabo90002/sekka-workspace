# Phase 2: コア変換フロー検証 - Context

**Gathered:** 2026-09-22（2026-09-19 版を Phase 1.2〜1.4 の完了を受けて全面改訂）
**Status:** Ready for planning

<domain>
## Phase Boundary

隔離 fcitx5 環境の実機で、コア変換フロー（ローマ字入力 → Ctrl-J → 入力形に応じた変換 →
選び直し・確定）が**現行の仕様どおり**に動作することを検証し、見つかった不具合を修正して
再検証する。検証手順は使い捨てにせず、リポジトリにコミットした E2E ハーネスとして残す。

**「現行の仕様」とは Phase 1.1 → 1.2 → 1.3 → 1.4 の累積結果である。** 本フェーズの基準は
Phase 1.1 の CONTEXT 単体ではない:

| 由来 | 内容 |
|---|---|
| Phase 01.1 | 候補の構成と並び（D-07）、選び直しモードのキーマップ（D-09）、ローマ字はプリエディットに溜める（D-02）、選び直せるのは確定直後のみ（D-06） |
| Phase 01.2 | **遅延コミット**（D-08改）。Ctrl-J は第1候補を preedit に置くだけで `commitString` を呼ばない。実コミットは Ctrl-J 以外の次のキーで1回だけ。`deleteSurroundingText` / BackSpace 転送 / `pending_delete` は記号ごと撤去済み（D-18） |
| Phase 01.3 | ASCII 記号 `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` と数字 `0-9` が**文字キー**になった（D-20 / D-21）。入力形ディスパッチャの5分岐（D-22） |
| Phase 01.4 | 確定した候補が `flush_last_commit` からユーザー辞書へ記録される（D-34）。同一セッション内で候補順が変わる |

**スコープ外:**

- ユーザー辞書の永続化と学習の実機検証（FR-012）— Phase 4
- マスター辞書の生成・あいまい検索・辞書エラー通知（FR-005/009/010/011/015/016）— Phase 3
- 設定フレームワーク経由の辞書パス／トリガーキー変更、モジュール登録、起動時間 — Phase 5
- waylandim 固有の挙動（フォーカス移動時の非コミット、プリエディットの見え方）— D-48 のとおり Phase 01.2 で検証済み

</domain>

<decisions>
## Implementation Decisions

**決定番号は Phase 01.4 の D-42 から継続する（D-43 以降）。** 2026-09-19 版の本ファイルは
D-01〜D-09 というフェーズ内独自番号を使っていたが、Phase 01.1 の D-01〜D-09 と衝突して
読み手を誤らせるため、本改訂で全廃した。旧番号との対応は末尾の「旧番号からの対応表」を参照。

### 検証経路

- **D-43（ヘッドレス DBus に一本化）:** E2E 検証は `WAYLAND_DISPLAY` / `DISPLAY` を unset した
  ヘッドレス環境で行う。fcitx5 は `--disable=wayland,waylandim,xcb,xim,...` で起動し、
  `org.fcitx.Fcitx.InputMethod1` の `CreateInputContext` で作った `InputContext1` を jeepney から
  `ProcessKeyEvent` で駆る。GUI（実コンポジタ接続）経路は Phase 2 では使わない。
  — **Reversibility:** reversible — fixture の環境変数と `--disable` リストの差し替えで済む

  採用理由: 別 DBus バスに閉じるため**実デスクトップの fcitx5 を止めずに並走でき**、
  成功基準5の「修正 → 同じコマンドで再検証」ループが実際に回る。01.3 / 01.4 で使った
  `/tmp/sekka-uat/start.sh` は実コンポジタに接続する GUI 手動 UAT で、Wayland の
  input-method-v2 が1クライアント占有のため毎回実 fcitx5 を停止する必要があり、
  自動テストの土台にはならない。

- **D-44（waylandim 固有の挙動は Phase 01.2 の担当）:** ヘッドレスでは触れられない
  D-14 / D-15（フォーカス移動では何も送らない・同一アプリ内 reset ではコミットする）と
  D-16 / D-17（候補ウィンドウが出ない見え方、状態を見た目で区別しない）は、Phase 2 では
  再検証しない。`01.2-VERIFICATION.md` で SC3 / SC4 とも実機 VERIFIED 済みで、
  `fcitx5-sekka/test/focus_policy_test.cpp` の GoogleTest 3件が構造を固定している。
  — **Reversibility:** reversible

- **D-45（隔離環境の構築は pytest fixture に Python で直書き）:** `e2e/conftest.py` の fixture が
  `subprocess` で専用 dbus-daemon（servicedir なしの独自 config、ソケットは `unix:abstract`）と
  fcitx5 を起こし、teardown まで面倒を見る。shell スクリプトを呼ぶ形にはしない。
  — **Reversibility:** reversible

  採用理由: 途中で落ちても fixture の teardown で必ず回収され、テストごとの HOME 差し替え
  （D-53）も Python 側で制御できる。

- **D-46（並走を許し、隔離の不変条件を assert する）:** 実 fcitx5 が動いていても中止しない。
  代わりに fixture の先頭で次を assert し、**1つでも崩れたら fcitx5 を起こさずに失敗させる**。
  — **Reversibility:** reversible

  1. `DBUS_SESSION_BUS_ADDRESS` が fixture 自身が起こしたバスを指している
  2. `HOME` / `XDG_CONFIG_HOME` / `XDG_DATA_HOME` / `XDG_CACHE_HOME` / `XDG_STATE_HOME` /
     `XDG_RUNTIME_DIR` がすべて隔離先を指している
  3. `WAYLAND_DISPLAY` と `DISPLAY` が unset

  `dbus-run-session` は**使用禁止**（DBus のサービス自動起動により実デスクトップの
  HOME / WAYLAND_DISPLAY を引き継いだ別の fcitx5 を起動し、実環境の
  `~/.config/fcitx5/conf` を書き換えた実績がある。PROJECT.md §Context / STATE.md Blockers）。

### 合否の観測点

- **D-47（判定は `CommitString` で取る）:** 大文字規則の4パターンをはじめ、変換結果の合否は
  **アプリに実際に届いた文字列**、すなわち `CommitString` シグナルの中身で判定する。遅延コミットでは
  Ctrl-J は `CommitString` を出さないため、テストは Ctrl-J のあとに必ず1キー追加で送って
  コミットを発火させる。あわせて Ctrl-J 直後の `UpdateFormattedPreedit` の中身も assert する。
  — **Reversibility:** reversible

  遅延コミット後の1語あたりのシグナル列（期待値の形）:

  ```
  キー           libsekka の状態          InputContext1 のシグナル
  ─────────────────────────────────────────────────────────────────────
  N i h o n g o  ローマ字入力中            UpdateFormattedPreedit("Nihongo")
  Ctrl-J         確定表示状態              UpdateFormattedPreedit("日本語")   ← CommitString は出ない
  d              コミット → 新ローマ字入力  CommitString("日本語") + UpdateFormattedPreedit("d")
  Enter          コミット → 転送           CommitString("です") + ForwardKey(Enter)
  ```

  preedit だけで判定する案は採らなかった。変換は正しいのにコミットされない種の不具合
  （`flush_last_commit` の抜け）を見逃すため。

- **D-48（候補0件と `ForwardKey` は全テスト共通の不変条件）:** fixture が
  `UpdateClientSideUI`（候補列・選択位置）と `ForwardKey` を常時記録し、どのテストでも
  次の2つを検証する。専用テストに閉じ込めない。
  — **Reversibility:** reversible

  1. **確定表示状態では候補ウィンドウが出ない**（Ctrl-J 直後の候補数が0）— D-16 / D-17
  2. **転送されたキー列が期待どおり**（非文字キーはコミット後にアプリへ転送され、文字キーは
     転送されず新しいローマ字入力の1文字目になる）— D-12 / 01.3 の分類

  観測のために `InputContext1` には `ClientSideInputPanel` の capability を立てる。
  `ProcessKeyEvent` の後に届くシグナルは `conn.filter` で受けないと取りこぼす。

- **D-49（候補列は先頭数件と順序の性質だけ assert する）:** 選び直しモードの候補列は、
  「第1候補が期待の語」「グループ順（大文字あり: 漢字→ひらがな→カタカナ→全角英字→半角英字／
  全小文字: ひらがな→カタカナ→英字→漢字）が崩れていない」までを見る。数十件の全列を
  ゴールデン固定しない。並びの規則そのものは `libsekka` の `cargo test` ゴールデンテストが
  既に固定しており、E2E で二重に固めると辞書を差し替えるたびに全部書き直しになる。
  — **Reversibility:** reversible

### 検証範囲と成功基準

- **D-50（ROADMAP Phase 2 の成功基準を本フェーズで改訂する）:** SC1 / SC3 / SC4 が Phase 1.1
  時点の文言のままなので、計画の最初期に 1.2〜1.4 準拠へ書き換える。Phase 01.3 の D-30 と
  同じやり方（物差しを先に正してから測る）。
  — **Reversibility:** reversible

  改訂の要点:

  | SC | 現在の文言の問題 | 改訂の方向 |
  |---|---|---|
  | 1 | 「変換される」の観測点が遅延コミット後は曖昧 | D-47 のとおり「Ctrl-J で第1候補が preedit に出て、次のキーで `CommitString` として届く」と明示する |
  | 3 | 「Ctrl-J 即確定」「取消 → 元の確定語に戻る」がどちらも 1.2 で成立しなくなった | 遅延コミット（D-08改）、D-12 のキー規則、取消は「確定表示状態のプリエディットに戻る」へ差し替える |
  | 4 | 「非文字キー」の範囲が 01.3 で変わった | `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` と `0-9` は文字キーであることを反映する |
  | （新規） | 記号・数字分岐が成功基準に無い | D-51 のぶんを1項目として追加する |

- **D-51（記号・数字の入力形を E2E に含める）:** 01.3 で入った分岐3（数字のみ）・分岐4
  （数字始まり）・分岐6（記号）を Phase 2 の自動テストに含める。いずれも FR-003 の範囲内で、
  01.3 の UAT は手動一回きりのため回帰が効いていない。
  — **Reversibility:** reversible

  最低限押さえる打鍵列:
  - `.` → Ctrl-J → 候補に `．` `・` `。` `…`（01.3-UAT テスト1 と同じ並び）
  - `2023` → Ctrl-J → 候補がちょうど4件（`２０２３` / `2023` / `二〇二三` / `二千二十三`）
  - `2023nen` → Ctrl-J → `二千二十三年`（`#` の個数と数字列の個数が合わない候補が出ないこと）

### 辞書と再現性

- **D-52（テスト用ミニ辞書を生成して使う）:** 小さな SKK 形式のソースを `e2e/` にコミットし、
  fixture が `libsekka/bin/sekka-dict-tool.rs` で毎回 sled DB に変換して使う。62MB の
  `master-dict.db`（`.sekka-prefix/share/sekka/`、git 管理外のビルド成果物）は引かない。
  — **Reversibility:** costly — 期待値がミニ辞書の内容に紐づくため、後からフル辞書へ替えると
  候補列の期待値を全面的に見直すことになる

  採用理由: 辞書の中身が版管理されるので期待値を言い切れる。クリーンクローンからでも
  1コマンドで回る（D-43 の系譜。旧 D-01）。辞書そのものの正しさは Phase 3 の担当。

  ミニ辞書に最低限必要なエントリ: `にほんご`→日本語、`かんj`→感（送りあり）、
  `おこなu`→行（送りあり）、`.`→`．`/`・`/`。`/`…`、`,`→`，`/`、`、`#ねん`→`#3年`。

- **D-53（隔離はテストごとに使い捨て）:** テスト1本ごとに新しい HOME と空のユーザー辞書を作り、
  fcitx5 も起こし直す。テストの実行順に依存せず、1本だけ単独で回しても同じ結果になる。
  — **Reversibility:** reversible

  必要な理由: 01.4 で学習が効くようになったため、ユーザー辞書に前回の記録が残っていると
  2回目以降の候補順が変わる。セッション使い回し案は辞書の再読み込み経路（commit `9d565cc`
  で直したばかりの箇所）に依存するため採らなかった。

- **D-54（同一セッション学習の検証は Phase 4 に留める）:** 「確定した語が次回の変換で先頭に
  来る」の検証は FR-012 の担当であり Phase 4 で行う。Phase 2 の要件は FR-001 / 002 / 003 / 014。
  ただしハーネスは D-53 の形（テストごとに新しいユーザー辞書）にしておき、Phase 4 が学習
  テストを足しやすい土台にする。
  — **Reversibility:** reversible

### Claude's Discretion

- **SC2（E2E 遅延 100ms 以下）の計測区間**: 遅延コミットでは Ctrl-J が `CommitString` を
  出さないため、計測区間は `ProcessKeyEvent`（Ctrl-J）送信 → `UpdateFormattedPreedit` 受信が
  自然。2026-09-19 版が書いていた「`CommitString`／`UpdateClientSideUI` 受信まで」は遅延コミット
  では成立しないので採用しないこと。計測回数・中央値／最大値の取り方は planning で決めてよい。
- ミニ辞書に入れる語彙の範囲（D-52 の必須エントリを満たした上での追加分）と、SKK ソースの
  ファイル名・配置。
- pytest のマーカー構成、ハーネスを Phase 3〜5 で拡張しやすくするためのヘルパー設計
  （キー送信、シグナル待ち受け、期待シグナル列の DSL）。
- fcitx5 をテストごとに起こし直す（D-53）際の起動待ち合わせ方法とタイムアウト値。
- 仕様と実装の食い違いを見つけたときの扱い: **1.2〜1.4 で改訂された `spec.md` /
  `data-model.md` / `contracts/` を正とし、実装側を不具合として修正する。**
- `flake.nix` の devShell に python3・jeepney・pytest を追加する具体的な書き方。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 検証する操作仕様（本フェーズの物差し。この4つが累積で現行仕様）

- `.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md` — D-02 / D-06 / D-07 / D-09
  （候補の構成と並び、選び直しのキーマップ）。**ただし D-08 は 01.2 で改訂済み**。末尾の追記を必ず読むこと
- `.planning/phases/01.2-reselection-redesign/01.2-CONTEXT.md` — D-08改（遅延コミット）、D-12 / D-13
  （キー規則）、D-14 / D-15（フォーカス）、D-16 / D-17（表示）、D-18（旧経路の撤去）
- `.planning/phases/01.3-ascii-punctuation-conversion/01.3-CONTEXT.md` — D-20 / D-21（受け入れる ASCII と
  数字）、D-22（入力形ディスパッチャの5分岐表）、D-23（記号・数字分岐ではひらがな/カタカナ候補と
  あいまい検索を流さない）
- `.planning/phases/01.4-learning-wiring/01.4-CONTEXT.md` — D-32〜D-38（学習の来歴と記録点、
  分岐ごとに順序の決まり方が違うこと）
- `specs/001-fcitx5-sekka-impl/spec.md` — FR-001 / 002 / 003 / 014、SC-001 / SC-002。**1.2〜1.4 で
  改訂された版**を読むこと
- `specs/001-fcitx5-sekka-impl/data-model.md` — 状態機械（確定表示状態を含む）
- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md` — C ABI 契約（`poll_output` の意味、
  `take_forward_key` の振る舞い）
- https://github.com/kiyoka/sekka/blob/master/doc/Sekka.Emacs.md — 本家のキーマップ一覧（期待値の原典）

### 検証済みとして扱う範囲（D-44 の根拠）

- `.planning/phases/01.2-reselection-redesign/01.2-VERIFICATION.md` — SC3 / SC4 の実機 VERIFIED 記録
- `fcitx5-sekka/test/focus_policy_test.cpp` — D-14 / D-15 / 安全側フォールバックの GoogleTest 3件

### 隔離検証環境

- `.planning/PROJECT.md` §Context「検証環境の制約（重要）」 — 隔離 dbus-daemon の手順と
  `dbus-run-session` 禁止の理由
- `.planning/STATE.md` §Blockers/Concerns — 同上
- `/tmp/sekka-uat/start.sh` — 01.3 / 01.4 で使った GUI 手動 UAT の起動スクリプト。**そのままは使わない**
  （D-43 で GUI 経路を採らないため）が、dbus.conf の作り方・XDG_DATA_DIRS / FCITX_ADDON_DIRS /
  LD_LIBRARY_PATH の指し方・`sekka.conf` の書式は fixture を書く際の実績ある参考になる。
  `/tmp` 配下なので消えている場合がある
- `.planning/phases/01.3-ascii-punctuation-conversion/01.3-UAT.md` — 記号・数字の手動 UAT の
  expected（D-51 の期待値の出どころ）
- `.planning/phases/01.4-learning-wiring/01.4-UAT.md` — 同一セッション学習の手動 UAT（Phase 4 で自動化）

### コードベース

- `.planning/codebase/TESTING.md` — 既存テスト三層（cargo test / c_tests / GoogleTest）。E2E は未整備
- `.planning/codebase/ARCHITECTURE.md` — キーイベントの流れ（`SekkaState::keyEvent` →
  `sekka_context_process_key_event`）
- `.planning/codebase/CONCERNS.md` — 既知のスタブと構造的懸念
- `flake.nix` — devShell（python3・jeepney・pytest を追加する）
- `libsekka/bin/sekka-dict-tool.rs` — ミニ辞書の生成に使う（D-52）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- リポジトリ内に E2E ハーネスは存在しない（`e2e/` ディレクトリ自体が未作成）。`libsekka/c_tests/` は空
- `libsekka/bin/sekka-dict-tool.rs` — SKK 形式から sled DB を生成。D-52 のミニ辞書生成に使う
- `/tmp/sekka-uat/` の `start.sh` / `stop.sh` / `dbus.conf` — 隔離環境の実績ある手順。GUI 前提
  （`WAYLAND_DISPLAY` 設定と実 fcitx5 の abort ガード）を外せば fixture の下敷きになる
- `/tmp/sekka-uat/home/.config/fcitx5/conf/sekka.conf` — 隔離環境の設定ファイル書式の実例:
  `DictionaryPath` / `UserDictionaryPath` / `TriggerKey=Control+j` / `FuzzyThreshold=80`

### Established Patterns

- fcitx5-sekka のビルドは `fcitx5-sekka/build/`（CMake、`-DENABLE_TEST=ON`）。libsekka は
  `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib` でこのワークツリーの
  `.sekka-prefix` へ入れる。周囲の `PKG_CONFIG_PATH` が別ワークツリーの prefix を指していることが
  あるので、必ず自分の `.sekka-prefix` を先頭に置くこと（Phase 01.1 で実際に踏んだ）
- 隔離 fcitx5 にアドオンを読ませるには `FCITX_ADDON_DIRS`（`$PREFIX/lib64/fcitx5` と
  fcitx5 本体の `lib/fcitx5`）と `XDG_DATA_DIRS`（`$PREFIX/share` を含む）が必要
- テスト関数名は日本語可（`.planning/codebase/TESTING.md` の慣習）

### Integration Points

- `org.fcitx.Fcitx.InputMethod1` の `CreateInputContext`
- `org.fcitx.Fcitx.InputContext1` の `ProcessKeyEvent` / `SetCapability` / `FocusIn`、および
  シグナル `CommitString` / `UpdateFormattedPreedit` / `UpdateClientSideUI` / `ForwardKey`
- `DeleteSurroundingText` は**観測対象ではない**。01.2 の D-18 で生成側が撤去されたため、
  このシグナルが飛んできたら退行である

</code_context>

<specifics>
## Specific Ideas

- ハーネスは「修正 → 同じコマンドで再検証」のループを回せることを最重視（成功基準5）。
  実デスクトップの日本語入力を止めずに回せることが、このループが実際に回るかどうかを分ける
  （D-43 / D-46 がこの要求から出ている）
- 設計案を提示するときは打鍵列を並べて示すのが有効（Phase 01.2 からの申し送り）。
  ユーザーは打鍵数の増加に敏感で、打鍵数が増える案は採らない

### 旧番号からの対応表（2026-09-19 版の D-01〜D-09）

| 旧 | 内容 | 現在 |
|---|---|---|
| D-01 | ハーネスはコミットして1コマンドで再実行 | 維持。本フェーズの前提（`<domain>` と D-52 の採用理由に吸収） |
| D-02 | Python + pytest + jeepney、flake devShell に追加 | 維持（Claude's Discretion の最終項に実装の指示として残る） |
| D-03 | 配置はメタリポジトリ直下の `e2e/` | 維持（D-45 / D-52 が前提にしている） |
| D-04 | 観測点に `DeleteSurroundingText` を含める | **破棄** → D-47 / D-48。01.2 D-18 で生成側が撤去済み |
| D-05 | 隔離実行の制約（`dbus-run-session` 禁止、WAYLAND unset） | **改訂** → D-43 / D-46。禁止事項は維持、並走ガードを追加 |
| D-06 | 「Ctrl-J 1回で第1候補がそのままコミットされる」 | **破棄** → D-47。遅延コミットでは成立しない |
| D-07 | 「確定直後の再 Ctrl-J で確定語が削除され」 | **破棄** → D-49。削除は発生しない。取消の意味も変わった |
| D-08 | 辞書にない語／非文字キーでローマ字のまま確定 | **改訂** → D-50 の SC4 改訂と D-51。非文字キーの範囲が 01.3 で変わった |
| D-09 | 選び直せるのは確定直後のみ | 維持（01.1 D-06 として引き継ぐ。検証項目に残す） |

</specifics>

<deferred>
## Deferred Ideas

- 本家 Sekka の未採用機能（リアルタイム候補表示、sticky-shift、`=` プレフィックスのフレーズ検索、
  `` ` `` / `+` の送り仮名マーカー、Ctrl-R による語彙登録、数字＋単位の変換など）は
  01.1 / 01.2 / 01.3 の CONTEXT の Deferred に記録済み。そのまま将来フェーズ / v2 候補
- fcitx5 上流への issue 報告（`WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を
  破棄する件）。遅延コミットで踏まなくなったため未着手のまま。診断は
  `.planning/debug/resolved/g-01.1-4-focus-commit-wrong-ic.md`
- GUI（実コンポジタ接続）での見え方の目視確認。D-44 のとおり 01.2 で検証済みとするが、
  Phase 5（fcitx5 統合・設定検証）が実機を触る際に自然に再確認されるはず

### Reviewed Todos (not folded)

- `get-candidates-count-mismatch`（`sekka_context_get_candidates` の count と実書き込み数のずれ）—
  辞書ロードとエラー通知を扱う **Phase 3** の担当。frontmatter の `suggested_phase: 3` どおり据え置き
- `record-selection-lost-update`（`UserDict::record_selection` の排他制御なし read-modify-write）—
  学習の永続化を実装する **Phase 4** の担当。実害が観測できるのも永続化が入って以降
- `merge-candidate-learn-pair-asymmetry`（`learn_pair` だけ先勝ちなのが未文書）— 記録される読みの
  正しさを確認する文脈なので **Phase 4** の担当

</deferred>

---

*Phase: 02-core-conversion-flow*
*Context gathered: 2026-09-22*
