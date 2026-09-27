# Phase 9: 確定直後のキー転送と候補選択中BackSpaceの修正 - Pattern Map

**Mapped:** 2026-09-27
**Files analyzed:** 6（変更3 + 新規/追記2 + 手順スクリプト1）
**Analogs found:** 6 / 6（全件、変更対象自身の現行実装か直接の姉妹ファイル）

このフェーズは新規モジュールを持たないリファクタリング＋既存テスト書き換えである。RESEARCH.md がすでに変更対象2ファイル（`capi.rs`/`context.rs`）と関連テスト・E2Eを行番号付きで直読・引用済みのため、以下は「analog＝変更対象自身の現行コード」を PATTERNS.md の形式に整理し、新規追加分（E2E・UATログ手順）だけ姉妹ファイルから analog を取った。09-RESEARCH.md 記載の行番号のうち fcitx5 本体（WebFetch経由）のものは Pitfall 1 により信頼度が低いため、本ファイルではそれらを転記しない。

## File Classification

| 変更・新規ファイル | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `libsekka/src/capi.rs`（`dispatch_input` 関数） | controller相当（キー分岐） | event-driven | 同関数の現行実装（`capi.rs:183-219`） | exact（自己置換） |
| `libsekka/src/capi.rs`（`handle_selecting_key` 関数） | controller相当（キー分岐） | event-driven | 同関数の現行実装（`capi.rs:95-156`）と「その他のキー」フォールバック（`capi.rs:381-394`） | exact（自己置換） |
| `libsekka/src/context.rs`（`LastCommit` 構造体・`confirm`/`convert_and_stage`/`begin_reselect`） | model / service | CRUD（状態保持） | 同ファイルの現行実装（`context.rs:244-257`, `546-581`, `670-716`, `726-737`） | exact（自己置換） |
| `libsekka/src/capi.rs` 新規/書き換えテスト | test | event-driven | 既存の同型テスト5件（Test Inventory、下記） | exact |
| `e2e/`（`test_key_operations.py`/`test_edge_cases.py` の書き換え＋D-161新規テスト） | test | request-response（DBus IPC） | 同ファイルの既存パラメトライズテスト（`test_key_operations.py:303-370`, `439-452`；`test_edge_cases.py:120-145`） | exact |
| 実機UATログ取得手順（COMMIT-04） | test（manual） | file-I/O（ログ） | `/tmp/sekka-uat/start.sh`/`app.sh`/`stop.sh`（既存、リポジトリ外の隔離環境スクリプト） | exact |

**Tracked-source 注記:** `/tmp/sekka-uat/*.sh` は git 管理外（`/tmp` 配下、隔離検証用の使い捨て環境）であり、`git ls-files` の対象にはならない。これはリポジトリのソース analog ではなく、D-156 が指定する「これまでの目視 UAT と同じ手順」の現物であるため、そのまま参照してよい（コード変更の analog としては使わない。UAT 手順の土台としてのみ使う）。それ以外に本フェーズで挙げる analog（`capi.rs`/`context.rs`/`e2e/*.py`）は全て `git ls-files` で追跡確認可能な通常のリポジトリソースである。

## Pattern Assignments

### `libsekka/src/capi.rs` の `dispatch_input`（controller相当, event-driven）— D-158/D-160

**Analog:** 同関数の現行実装（`capi.rs:183-219`）。

**現行コード（置き換え対象。D-12「単一flush点」とD-13のBS分岐、D-03の「その他のキー」分岐）:**
```rust
// Source: libsekka/src/capi.rs:183-219（このセッションでRead。09-RESEARCH.md に逐語引用済み）
fn dispatch_input(ctx: &mut SekkaContextFfi, keysym: u32, modifiers: u32) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;

    // The single flush point of D-12: commit any unsent staged candidate exactly
    // once, here (following the Anti-Patterns entry "flushing in several places"
    // in RESEARCH.md, this happens once per key event and only here).
    let flushed = ctx.ctx.flush_last_commit();

    if !ctrl && !other && keysym == 0xFF08 {
        if flushed {
            // D-13: commit the word and then forward the BackSpace to the application.
            ctx.forward_key = true;
            return 1;
        }
        return if ctx.ctx.backspace() { 1 } else { 0 };
    }

    if !ctrl && !other && is_romaji_char(keysym) {
        ctx.ctx.process_key(keysym as u8 as char, false);
        return 1;
    }

    // Anything else (non-character keys, including keys with Ctrl/Alt/Super):
    // commit the romaji as it is and forward the key too (D-03).
    if ctx.ctx.commit_raw_romaji() {
        ctx.forward_key = true;
        return 1;
    }
    if flushed {
        ctx.forward_key = true;
        return 1;
    }
    0
}
```

**構造変更の要点（順序を変えるのが本質。09-RESEARCH.md Pattern 2）:**
- BackSpace 判定（`keysym == 0xFF08`）を、無条件 `flush_last_commit()` 呼び出しより**前**に移動する（D-160「確定しない」を成立させるため）。`last_commit` が `Some` のときは新設メソッド（例: `take_staged_romaji_for_backspace`）でローマ字へ復元し、`None` のときは既存の `ctx.ctx.backspace()` にそのまま委ねる（Pitfall 3: ここを壊すと `backspace_deletes_one_romaji_character` が赤くなる）。
- D-158 の連結分岐は「その他のキー」（D-03）の**手前**に挿入する。範囲は `!ctrl && !other && (0x20..=0x7E).contains(&keysym)`。`is_romaji_char` が既に受理する文字（`capi.rs:67-84`、`keysym as u8 as char` という同じ前提）はそちらが先に拾うため、D-158 の新分岐にはスペースや `is_romaji_char` 対象外の記号だけが残る。
- 新設メソッド（`commit_with_trailing_char` 等、命名は Discretion）は、既存 `commit_raw_romaji()`（`context.rs:360-374` 相当）の戻り値だけを見て `self.committed_output` に文字を `push` する型に倣う。内部で `flush_last_commit()` を再度呼ばない（Pitfall 2、二重flushの罠）。

**その他のキー分岐（D-03、無変更のまま維持する部分）:**
```rust
// 現状維持（D-162、Enter/Esc/Tab/矢印/Ctrl系はここを素通りする）
if ctx.ctx.commit_raw_romaji() {
    ctx.forward_key = true;
    return 1;
}
if flushed {
    ctx.forward_key = true;
    return 1;
}
0
```

---

### `libsekka/src/capi.rs` の `handle_selecting_key`（controller相当, event-driven）— D-161

**Analog:** 同関数の現行実装（`capi.rs:95-156`）と「その他のキー」フォールバック（`capi.rs:381-394`、`confirm()` してから `dispatch_input` に同じキーを再投入するD-09の型）。

**挿入パターン（Ctrl分岐の直後、Space/Enter/Escの判定と並ぶ位置。`capi.rs:142` 付近）:**
```rust
// 09-RESEARCH.md Pattern 3 のスケッチを踏襲
if !ctrl && !other && keysym == 0xFF08 {
    // D-161: ウインドウを閉じ、元のローマ字（末尾1文字削る）へ戻る。
    // 確定しない・転送しない。confirm() を経由しない専用の窓口を新設する。
    ctx.ctx.cancel_reselection_to_romaji_backspace();
    return 1;
}
```
`begin_reselect()`（`context.rs:726-737`）が `last_commit` を `clone` するだけで `take` しないため、Selecting 状態でも `self.last_commit` は `Some` のままである、という既存の性質をそのまま利用できる。Pattern 2（`dispatch_input` 側）の復元ロジックと大部分が重複するため、共通の private ヘルパー（`revert_last_commit_to_romaji` 等）へ切り出すことを推奨する（命名は Discretion）。

---

### `libsekka/src/context.rs` の `LastCommit`／`confirm`／`convert_and_stage`／`begin_reselect`（model, CRUD）— D-160

**Analog:** 同ファイルの現行実装。

**`LastCommit` 構造体（`raw_romaji` を追加する対象）:**
```rust
// Source: libsekka/src/context.rs:244-257（このセッションでRead。09-RESEARCH.md に逐語引用済み）
struct LastCommit {
    /// The string placed in the preedit in the commit display state.
    text: String,
    /// The candidate list as of staging (restored on reselection).
    candidates: Vec<Candidate>,
    /// The index that was selected at staging time.
    index: usize,
}
```
→ ここに `raw_romaji: String` を追加する。

**`convert_and_stage` が現在 `raw_romaji` を捨てている箇所（保存先を作る対象）:**
```rust
// Source: libsekka/src/context.rs:688 付近（このセッションでRead）
let raw_romaji = std::mem::take(&mut self.romaji_buffer);
// ↓ この後、raw_romaji は committed_output の空リスト時フォールバックにしか
//   使われず、last_commit には保存されずに破棄されている
```
→ `LastCommit { text, candidates, index, raw_romaji }` の構築時にここで確保した値を渡す。

**`confirm()`（選び直しでEnter/C-mを押したときの遷移。古い `last_commit` の `raw_romaji` を引き継ぐ必要がある箇所）:**
```rust
// Source: libsekka/src/context.rs:546-581（このセッションでRead。09-RESEARCH.md に逐語引用済み）
pub fn confirm(&mut self) {
    if self.state != ConversionState::Selecting {
        return;
    }
    let index = /* ... */;
    let output = /* ... */;
    self.preedit = output.clone();
    self.last_commit = Some(LastCommit {
        text: output,
        candidates: std::mem::take(&mut self.candidates),
        index,
    });
    self.romaji_buffer.clear();
    self.state = ConversionState::Input;
    self.candidates.clear();
    self.candidate_index = -1;
}
```
→ `self.last_commit` を上書きする**直前**に、古い `last_commit`（`begin_reselect` 経由で Selecting に入る前のもの、`convert_and_stage` 由来の `raw_romaji` を持つ）からその値を取り出し、新しい `LastCommit` に引き継ぐ。

**不変条件（変えない）:**
```rust
// Source: libsekka/src/context.rs:572-575, 602-605（debug_assert）
debug_assert!(self.last_commit.is_none() || self.romaji_buffer.is_empty(), ...);
```
新メソッドは「`last_commit` を `take` した直後に `romaji_buffer` へ値を設定する」順序を守ること（`take` の時点で `last_commit` は既に `None` のため違反しない）。

---

### `libsekka/src/capi.rs` 新規/書き換えテスト（test, event-driven）— D-158/D-160/D-161

**Analog（書き換え対象そのものが analog。09-RESEARCH.md「Test Inventory」節で全件精査済み）:**

| テスト | 場所 | 扱い |
|---|---|---|
| `non_character_keys_during_input_commit_the_romaji_and_forward` | `capi.rs:1146-1166` | 全面書き換え（D-158、Spaceの連結・forward無し） |
| `other_keys_in_the_commit_display_state_commit_and_forward` | `capi.rs:1358-1382` | **変更不要**（矢印キーのみ、D-162対象外） |
| `other_non_character_keys_in_selection_mode_commit_and_forward` | `capi.rs:2014-2039` | BS部分のみ分離・書き換え（D-161）。Right/Tabは維持 |
| `a_non_character_key_in_the_commit_display_state_commits_and_forwards` | `capi.rs:2083-2122` | Space部分のみ分離・書き換え（D-158）。他5件は維持 |
| `backspace_in_the_commit_display_state_commits_the_word_and_forwards` | `capi.rs:2125-2145` | 全面書き換え（D-160、CommitStringなし・forward無し・preeditが元のローマ字から1文字減） |
| `backspace_deletes_one_romaji_character` | `capi.rs:1384-1409` | **変更不要**（回帰確認の基準として維持、Pitfall 3） |

新規テストは、上記いずれかのテスト関数の構造（`SekkaContextFfi` 生成→キー列投入→`poll_output`/`take_forward_key`/preedit を assert する型）をそのまま複製する。境界値（`0x1F`/`0x20`、`0x7E`/`0x7F`）テストの追加も同型で書く（Security Domain 節の推奨）。

---

### `e2e/test_key_operations.py` / `test_edge_cases.py`（test, request-response IPC）— D-158/D-160/D-161

**Analog:** 同ファイルの既存パラメトライズテストと `e2e/dbus_helpers.py` のヘルパー。

**キー送信・シグナル待受のヘルパー（既存、そのまま流用）:**
```python
# Source: e2e/dbus_helpers.py:119, 137, 250, 273（このセッションでRead）
def process_key(conn, addr, keysym, state=0, ...): ...
def send_text(conn, addr, text: str) -> List[bool]: ...
def drain_until(conn, queue, member: str, timeout: float = 1.0): ...
def drain_all(conn, queue, settle: float = 0.1, hard_timeout: float = 5.0) -> Dict[...]: ...
```
`drain_until` は指定 member（`CommitString`/`ForwardKey`/`UpdateClientSideUI`）のシグナルが来るまで待つ。`drain_all` は settle 秒静かになるまで待ってから member ごとに分類する（Pitfall 4「ForwardKey の非同期到着」を踏まえた設計、コメントに明記されている）。新規テストはこの2関数をそのまま使い、`queue.clear()` を打鍵ごとに呼ぶ既存の型を踏襲する。

**書き換え対象（09-RESEARCH.md Test Inventory「e2e」節で確認済み）:**

| テスト | 場所 | 対象キー | 扱い |
|---|---|---|---|
| NON_CHAR_KEYSパラメトライズ | `test_key_operations.py:317-336` | Enter/Space/Esc/Tab/Right | Spaceのみ除外し専用テストへ（D-158） |
| ローマ字入力中の非文字キー確定転送 | `test_key_operations.py:439-452` | Space | 全面書き換え（"nihongo " が1回commit、forward無し） |
| 記号のみバッファのSpace確定 | `test_edge_cases.py:120-145` | Space | 全面書き換え（". " が1回commit、forward無し） |
| （D-161新規） | 新規ファイル or 既存への追記 | BackSpace（候補ウインドウ表示中） | 既存に同型シナリオ無し。上記2ファイルのテスト関数を型として複製する |

**変更不要（09-RESEARCH.mdで確認済み、誤って触らない）:** `test_key_operations.py:349-370`（CHAR_KEYS、確定直後の空バッファへの新規文字入力）、`test_edge_cases.py:95-115`（Esc単体）、`test_candidate_ui.py`（BS固有アサーション無し）、`test_latency.py:57`・`test_full_dict_latency.py:97`（単純バッファ編集中のBS）。

---

### 実機UATログ取得手順（manual, file-I/O）— D-155/D-156/COMMIT-04

**Analog:** `/tmp/sekka-uat/start.sh`（既存、隔離fcitx5起動。安全確認ロジックを含む）。

**安全確認の型（既存、そのまま踏襲する。`/proc/*/exe` の実体名判定）:**
```bash
# Source: /tmp/sekka-uat/start.sh:1-28（このセッションでRead。git管理外のためtracked-sourceではないが
# D-156が指定する既存手順そのもの）
others=""
for d in /proc/[0-9]*; do
  pid=${d#/proc/}
  [ "$pid" = "$$" ] && continue
  exe=$(readlink -f "$d/exe" 2>/dev/null) || continue
  case "${exe##*/}" in
    fcitx5|.fcitx5-wrapped|fcitx5-wrapped) others="$others $pid($exe)" ;;
  esac
done
if [ -n "$others" ]; then
  echo "ABORT: fcitx5 が既に稼働中:$others" >&2
  exit 1
fi
```
D-155 が要求するログ取得は、この起動コマンド行に `--verbose waylandim=5,key_trace=5` を追加するだけで足りる（09-RESEARCH.md「Code Examples」節に具体的な起動コマンド例あり、`key_trace` は `fcitx5 --help` で確認済みの標準カテゴリ）。クライアント側は `WAYLAND_DEBUG=1` を `app.sh` の実行時に環境変数として付与する。恒久化する場合の置き場所（`docs/` 配下等）は Claude's Discretion。

**手順を書き残す先:** COMMIT-04 の「実デスクトップの fcitx5 設定を書き換えない手順」は、PLAN内のタスク記述または `docs/` への恒久化として残す（09-RESEARCH.md Environment Availability 節）。`checkpoint`（D-155 のログ取得、ユーザー実施）と `checkpoint:decision`（D-163 の止まる条件、D-155 のログ結果次第）の2種のタスクとして計画する（09-VALIDATION.md:72 に既に `checkpoint:decision` という語が使われている）。

---

## Shared Patterns

### 単一flush点の順序制約（D-12/D-160の交差点）
**Source:** `libsekka/src/capi.rs:190`（`dispatch_input` 冒頭の `flush_last_commit()`）
**Apply to:** `dispatch_input` の BackSpace 分岐、`handle_selecting_key` の新設BS分岐
```rust
// 順序の鉄則: BackSpace 判定は必ずこの呼び出しより前に置く
let flushed = ctx.ctx.flush_last_commit(); // ← BS判定はこれより前
```

### keysym範囲チェックによる印字可能判定（D-158）
**Source:** `libsekka/src/capi.rs:67-84`（`is_romaji_char`、既存の前提を踏襲）
**Apply to:** D-158の新規分岐
```rust
// is_romaji_char と同じ前提（keysym as u8 as char）をASCII印字可能域全体に広げるだけ
(0x20..=0x7E).contains(&keysym)
```
BackSpace(0xFF08)・Enter(0xFF0D)・Tab(0xFF09)・Esc(0xFF1B)・矢印(0xFF51-54)はこの範囲外にあり自然に除外される。

### DBus E2Eのシグナル待受（新規E2E全般）
**Source:** `e2e/dbus_helpers.py:250-300`（`drain_until`/`drain_all`）
**Apply to:** D-158/D-161の新規E2E、既存テストの書き換え
```python
sig = drain_until(conn, queue, "UpdateClientSideUI")
queue.clear()
```
打鍵ごとに `queue.clear()` を呼ぶ既存の型を必ず踏襲する（取りこぼし防止、Pitfall 4）。

### コメントの履歴保存（D-166、全変更ファイル共通）
**Source:** CONTEXT.md D-166
**Apply to:** `capi.rs`/`context.rs`/`sekka.cpp:148-150` の D-13/D-09/D-03 関連コメント
D-13/D-09/D-03 のコメントは削除せず「D-16x で置き換えた」という履歴が追える形に書き換える。`sekka.cpp:148-150` の「commit が forward より先に届くことを fcitx5 が保証する」というコメントは、D-155 の実機ログ取得**後**に、ログの結果に合わせて訂正する（Pitfall 5、断定的な表現を先に書かない）。

## No Analog Found

該当なし。本フェーズの全対象ファイルは既存コードの直接の書き換え、または既存テストファイルへの追記であり、姉妹ファイルが analog として存在する。

## Metadata

**Analog search scope:** `libsekka/src/capi.rs`、`libsekka/src/context.rs`、`fcitx5-sekka/src/sekka.cpp`、`e2e/test_key_operations.py`、`e2e/test_edge_cases.py`、`e2e/test_candidate_ui.py`、`e2e/test_latency.py`、`e2e/test_full_dict_latency.py`、`e2e/dbus_helpers.py`、`/tmp/sekka-uat/*.sh`（09-RESEARCH.mdがこのセッションで既に全件`Read`済みのため、本エージェントは追加のGlob/Grep探索を行わず、その引用を整理した）
**Files scanned:** 上記10ファイル（09-RESEARCH.md「Sources」節のPrimary/HIGH confidence群と一致）
**Pattern extraction date:** 2026-09-27
