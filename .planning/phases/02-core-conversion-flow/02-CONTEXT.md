# Phase 2: コア変換フロー検証 - Context

**Gathered:** 2026-09-19
**Status:** Ready for planning（Phase 1.1 の完了が前提）

<domain>
## Phase Boundary

隔離 fcitx5 環境の実機で、コア変換フロー（ローマ字入力 → Ctrl-J → 大文字規則による変換 → 選び直し・確定）が **Phase 1.1 で定めた本家 Sekka 準拠の操作モデル**どおりに動作することを検証し、見つかった不具合を修正して再検証する。

- 検証対象の操作仕様は `.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md`（D-02〜D-09）と、Phase 1.1 で改訂された spec.md。
- 当初 ROADMAP にあった「Space/n・x/p・Esc による候補操作」「0件ならひらがなで即コミット」は Phase 1.1 の決定で置き換えられた（ROADMAP の成功基準 3・4 を更新済み）。
- 辞書そのものの検証（SKK-JISYO.L からのマスター辞書生成、あいまい検索、辞書エラー通知）は Phase 3 の範囲。

</domain>

<decisions>
## Implementation Decisions

### 検証ハーネス
- **D-01:** E2E 検証ハーネスは使い捨てにせず**リポジトリにコミット**し、1コマンドで再実行できる形にする。Phase 3〜5 でも流用し、不具合修正後の再検証（成功基準 5）も同じ手順で行う。
- **D-02:** **Python + pytest** で書く。DBus 操作は動作実績のある **jeepney** を使う。隔離環境の立ち上げ・破棄は pytest の fixture にし、成功基準ごとに個別のテストにして assert で合否を出す。必要なツール（python3、jeepney、pytest）は `flake.nix` の devShell に追加する。
- **D-03:** 配置は**メタリポジトリ直下の `e2e/`**。libsekka と fcitx5-sekka の両方のビルド成果物を使う結合テストなので、将来の2リポジトリ分離後もメタリポ側に残す。
- **D-04:** 観測点は **CommitString だけでなく候補リスト・プリエディット・選択位置まで**。InputContext に ClientSideInputPanel の capability を立て、`UpdateClientSideUI` シグナルで候補一覧と選択位置を、`UpdateFormattedPreedit` でプリエディットを、`CommitString` で確定文字列を受けて assert する。Phase 1.1 の選び直しで使う確定語の削除は `DeleteSurroundingText` シグナルで確認する。

### 隔離実行の制約（既定・変更不可）
- **D-05:** 実デスクトップの fcitx5 に絶対に触れない。`dbus-run-session` は**使用禁止**。自前の dbus-daemon（servicedir なしの独自 config、ソケットは `unix:abstract`）、専用の HOME / XDG_* / XDG_RUNTIME_DIR、DISPLAY と WAYLAND_DISPLAY は unset、fcitx5 は `--disable=wayland,waylandim,xcb,xim,...` 付きで起動する。`ProcessKeyEvent` の後に届くシグナルは `conn.filter` で受けないと取りこぼす。（出典: PROJECT.md Context「検証環境の制約」、STATE.md Blockers）

### 検証する挙動（Phase 1.1 の決定を検証項目に落としたもの）
- **D-06:** 大文字規則4パターン（`nihongo` → にほんご、`Nihongo` → 日本語、`kanJi` → 感じ、`OkonaU` → 行う）は、**Ctrl-J 1回で第1候補がそのままコミットされること**で確認する（本家準拠のため候補ウィンドウは出ない）。
- **D-07:** 選び直し: 確定直後の再 Ctrl-J で確定語が削除され、プリエディット＋候補ウィンドウが出ること。次（Ctrl-J/Ctrl-N/Space）・前（Ctrl-P）・確定（Enter）・取消（Ctrl-G/q/Esc → 元の確定語に戻る）・直接切替（Ctrl-A/U/I/K/L/E）・その他キー（確定して入力継続）をそれぞれテストする。候補の並び（大文字あり: 漢字→ひらがな→カタカナ→全角英字→半角英字、全小文字: ひらがな→カタカナ→英字→漢字）も assert する。
- **D-08:** 辞書にない語（例: `Xyzzy`）はひらがなが第1候補として確定されること。未変換のローマ字が非文字キー（Enter/Space/Esc 等）でローマ字のまま確定され、キーもアプリに渡ること。
- **D-09:** 選び直しは「確定直後の次のキー」に限られること（他のキーを挟んだ後の Ctrl-J は新しい変換として扱われる）も確認する。

### Claude's Discretion
- 検証用の辞書: 「日本語」「感じ」「行う」を含むテスト用ミニ辞書を `sekka-dict-tool` 等で生成して使うか、SKK-JISYO.L 由来のフル辞書を使うかは research/planning で決めてよい（ユーザーはこの論点を議論対象に選ばなかった）。辞書の正しさそのものは Phase 3 で扱う。
- SC-001（E2E 遅延 100ms 以下）の計測方法: `ProcessKeyEvent`（Ctrl-J）送信から `CommitString`／`UpdateClientSideUI` 受信までを複数回計測し、中央値・最大値を記録する方式を想定。計測区間・回数の詳細は planning で決めてよい。
- 仕様と実装の食い違いを見つけたときの扱い: Phase 1.1 の CONTEXT と改訂後の spec.md を正とし、実装側を不具合として修正する。
- pytest のマーカー構成や、ハーネスを Phase 3〜5 で拡張しやすくするためのヘルパー（キー送信、シグナル待ち受け）の設計。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 検証する操作仕様
- `.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md` — 本家準拠の操作モデル（D-02〜D-09）。**本フェーズの検証基準**
- `specs/001-fcitx5-sekka-impl/spec.md` — FR-001/002/003/014、SC-001/SC-002（Phase 1.1 で改訂された版を読むこと）
- https://github.com/kiyoka/sekka/blob/master/doc/Sekka.Emacs.md — 本家のキーマップ一覧（期待値の原典）

### 隔離検証環境
- `.planning/PROJECT.md` §Context「検証環境の制約（重要）」 — 隔離 dbus-daemon の手順と dbus-run-session 禁止の理由
- `.planning/STATE.md` §Blockers/Concerns — 同上

### コードベース
- `.planning/codebase/TESTING.md` — 既存テスト三層（cargo test / c_tests / GoogleTest）。E2E は未整備
- `.planning/codebase/ARCHITECTURE.md` — キーイベントの流れ（`SekkaState::keyEvent` → `sekka_context_process_key_event`）
- `flake.nix` — devShell（python3・jeepney・pytest を追加する）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- リポジトリ内に E2E ハーネスは存在しない。`libsekka/c_tests/` は空。以前の手動検証（jeepney で InputContext1 を操作）の知見は PROJECT.md の Context に手順として残っているのみ。
- `libsekka/bin/sekka-dict-tool.rs`: テスト用辞書の生成に使える可能性がある。
- マスター辞書は `/usr/share/fcitx5/sekka/` を既定パスとするが、現環境には存在しない。ハーネスは隔離 HOME 配下の `sekka.conf` で辞書パスを指定する必要がある。

### Established Patterns
- fcitx5-sekka のビルドは `fcitx5-sekka/build/`（CMake）。隔離 fcitx5 にアドオンを読ませるには、ビルド成果物を指す addon ディレクトリ（`FCITX_ADDON_DIRS` 等）と隔離 XDG_DATA_DIRS の設定が必要。

### Integration Points
- fcitx5 の DBus インターフェース `org.fcitx.Fcitx.InputMethod1`（CreateInputContext）と `org.fcitx.Fcitx.InputContext1`（ProcessKeyEvent、SetCapability、FocusIn、各シグナル）。

</code_context>

<specifics>
## Specific Ideas

- ハーネスは「修正→同じコマンドで再検証」のループを回せることを重視（成功基準 5）。

</specifics>

<deferred>
## Deferred Ideas

- 本家 Sekka の未採用機能（リアルタイム候補表示、sticky-shift、数字＋単位変換など）は Phase 1.1 CONTEXT の Deferred に記録済み。

</deferred>

---

*Phase: 02-core-conversion-flow*
*Context gathered: 2026-09-19*
