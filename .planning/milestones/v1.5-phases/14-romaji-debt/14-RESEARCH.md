# Phase 14: ローマ字の負債整理 - Research

**Researched:** 2026-10-11
**Domain:** Rust 製の状態機械 `RomajiConverter`（`libsekka/src/romaji.rs`）に規則を3本足し、本番の `romaji_to_kana` を自由関数へ移し、逆表 `kana_romaji.rs` の ゐ/ゑ の到達を公開 API 経由の統合テストで固定する小さな負債整理。
**Confidence:** HIGH（現行ツリーの該当ファイルはこのセッションで読んだ。変更後の挙動は、リポジトリ外の scratch コピーに D-213・D-216・D-218 を当てて `cargo test` 全件・`cargo fmt --check`・`cargo clippy --all-targets` を通し、旧表／新表の `RomajiConverter` を並べた差分走査（28 文字 × 長さ 1〜4 の全 637,420 文字列）で実測した。fcitx5 の `ctest` と `pytest` はこのセッションでは走らせていない。ただし変更が及ぶのは `xyi`/`lyi`/`vyi` を含む入力だけで、`e2e/*.py` にそれらの綴りは無い）

<user_constraints>
## User Constraints (from CONTEXT.md)

> `.planning/phases/14-romaji-debt/14-CONTEXT.md` の Decisions / Claude's Discretion / Deferred Ideas を逐語コピー。

### Locked Decisions

ユーザーは3論点すべてについて「推奨で進める」と回答した（2026-10-11）。ROADMAP の Cross-cutting constraints（covered_files の境界、逆表の向きを変えない、FORMAT_VERSION・マスター辞書再生成・README・`spec.md` に触らない、3層ゲート緑）はそのまま有効で、ここでは繰り返さない。

#### ROMA-09: `xyi`／`lyi`／`vyi`
- **D-213（直す。Mozc に寄せて3規則を足す）:** `xyi`→ぃ、`lyi`→ぃ、`vyi`→う゛ぃ（U+3046 U+309B U+3043。D-207 の字形で、U+3094・U+3099 は使わない）を `romaji.rs` の `rule!` に足す。現在の「字＋ゐ」（`x`/`l`/`v` が素通しされ、残りの `yi` が D-205 の `yi`→ゐ に当たる副作用）は、旧字体のかなが紛れる誤出力なので固定しない。
  - 根拠（実測 2026-10-11）: Mozc `src/data/preedit/romanji-hiragana.tsv` は `xyi`/`lyi`→ぃ、`vyi`→ゔぃ、`cyi`→ちぃ、`xye`/`lye`→ぇ、`vya/vyu/vye/vyo`→ゔゃ… を持つ。本家 kiyoka/sekka `emacs/sekka-roman-lib.el` にはこれらの規則が無い（`("ゐ" "yi")` のみ）。本家は判断材料であって準拠先ではない（v1.2 以降の方針）。
  - 足すのは要件が名指しした3本だけ。既存の規則の出力は変えない（D-210 のスナップショットは緑のまま）。規則入力の一意性（D-209）を守る。
- **D-214（名指し外の同類は現状を固定する）:** `fyi`→`fゐ`、`cyi`→`cゐ`、`qyi`→`qゐ` は今回直さず、`rules_left_out_keep_their_current_output` に現状の出力として期待値を足し、コメントに「ROMA-F 系の持ち越し。直すときに期待値を変える」と書く（IN-03 の Fix の趣旨。将来の変化を判別する足場）。
- **D-215（`vy` の前方一致の広がりを確かめる）:** `vyi` を足すと `vy` が前方一致の途中状態になる（`xy`/`ly` は `xya`/`lya` で既に途中状態）。`vya`・`vyu`・`vye`・`vyo`・`vy` 単独・`vy`＋子音など、`vy` で始まる入力の `convert()` が足す前と同じ出力になることを、v1.4 と同じ旧表／新表の差分走査（長さ1〜4）で実測し、変化があれば意図した変化として個別の期待値で固定する。差分が `xyi`/`lyi`/`vyi` とそれを部分文字列に含む入力以外に出たら、計画を止めて報告する。

#### ROMA-08: 本番の `romaji_to_kana` の出し方
- **D-216（`romaji.rs` の自由関数へ移す）:** `SekkaContext::romaji_to_kana`（`context.rs:1682`、`self` を使っていない）を `romaji.rs` の公開自由関数（名前は planner の裁量。例 `romaji::to_kana(&str) -> String`）へ移し、`context.rs` の呼び出し4箇所（1281・1285・1391・1418 付近）をそれに置き換えて、メソッドは削除する。`conversion.rs` のテストは `kana_of` を消してこの関数を呼ぶ。可視性を上げる案と `SekkaContext` 経由のテスト案は採らない（前者は使わない `self` を残し、後者は語幹と送りを別々に検証できない）。
  - `context.rs` の変更はこの置き換えだけに限る（ROADMAP の covered_files 方針により Phase 14 の VERIFICATION には入れず、検証は `cargo test` の挙動で取る。入れない理由を VERIFICATION 本文に書く）。

#### ROMA-07: ゐ/ゑ の逆表と到達テスト
- **D-217（決定の記録）:** 逆表の ゐ→wi／ゑ→we は意図どおり。`kana_romaji.rs` の該当行にコメント（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿。入力側は v1.4 から `yi`/`wyi`/`wye`。向きを直す話は ROMA-F2 とマスター辞書の再生成で扱う）を書き、PROJECT.md の Key Decisions に1行足す。
- **D-218（到達テストは `libsekka/tests/` の新規統合テスト）:** 読み「ゆゑ」の語を含む小さな辞書を読み込み、`Yuwe` から変換して、あいまい一致の候補に その語が出ることを確かめる（成功基準1をそのまま検証）。`context.rs` の `#[cfg(test)]` には置かない。辞書は既存の `libsekka/tests/fixtures/mini-dict.skk` を変えず、新規フィクスチャかテスト内の一時ファイルで用意する（どちらにするかは planner の裁量）。補助として `kana_romaji.rs` の単体テストで `kana_to_hepburn("ゆゑ")`=`yuwe` を固定してよい。

### Claude's Discretion
- D-216 の関数名・置き場所（`romaji.rs` 内の位置）
- D-218 の辞書の用意の仕方、テストファイル名、候補の確かめ方（候補一覧の中に含まれる、で足りる。順位は問わない）
- プランの分け方（1プランで足りる見込み）

### Deferred Ideas (OUT OF SCOPE)
- `cyi`→ちぃ、`fyi`、`qyi` の修正、`xye`/`lye`→ぇ、`vya`/`vyu`/`vye`/`vyo`（Mozc にある）— ROMA-F 系の持ち越し（今回は D-214 で現状を固定）
- 逆表の ゐ/ゑ の向き・欠落エントリ — ROMA-F2（マスター辞書の再生成と同時）
- `wha`/`whu`、`ye` — ROMA-F1

Reviewed Todos (not folded): Claude Code chat input loses committed text when a non-printable key is forwarded right after the commit（キーワードの偶然一致）／ Decide whether a retyped misspelling should surface the previously chosen fuzzy candidate first（学習単位の話）／ Decide phase branch model and restore worktree isolation without origin（開発運用）。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ROMA-07 | 逆表の ゐ→wi／ゑ→we を「意図どおり」と決定して記録し、`yuwe` で「ゆゑ」の語があいまい候補に出ることをテストで固定する | コードは変えず、コメント1か所＋PROJECT.md 1行＋テスト。`libsekka/tests/` の統合テストで、`write_dict` → `ImmutableFileDict::open` → `SekkaContext` の公開 API だけで到達を確かめられる（scratch で実測: 読み「ゆゑ」の語は tier 2・score 1.0 で候補に出る）。逆表の ゑ を `we` 以外に変えるとこのテストと単体テストが赤くなることも実測済み（空振りしないテスト） |
| ROMA-08 | `conversion.rs` のテストが本番の `romaji_to_kana` を使い、写しの `kana_of` が無い | `SekkaContext::romaji_to_kana` は `self` を使わない（context.rs:1682-1694）。`romaji.rs` の自由関数へ移すだけで済み、`context.rs` は呼び出し4か所と `use` 1行の変更に閉じる。本番の出力と `kana_of` の出力は、テストが使う全入力で一致することを実測済み |
| ROMA-09 | `xyi`／`lyi`／`vyi` の出力がテストで固定されている | D-213 により `rule!` を3本足して固定する。旧表／新表の差分走査（長さ1〜4、637,420 件）で、`convert()` の出力が変わる入力は 171 件、すべて `xyi`/`lyi`/`vyi` を部分文字列に含む。D-215 の「止める条件」には当たらない |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- `./CLAUDE.md` は自動生成の雛形で、実質の指示は「標準の慣習に従う」だけ（`Active Technologies` は空、`Commands` も空）。この phase に効く制約は無い。
- `.claude/skills/`・`.agents/skills/` は無い。
- プロジェクトのメモリ（`MEMORY.md`）から、このフェーズの計画に効くもの:
  - 計画文書は日本語（識別子・パス・コマンドはそのまま）。
  - `git show --numstat` を `awk 'NF==3'` で絞る verify は、git の user.name が1語のため必ず落ちる。numstat を使う verify を書くなら列数で絞らない。
  - `record-session` / `begin-phase` / `advance-plan` が実行中フェーズを `completed_phases+1` にする。executor へのプロンプトで 0 のままであることの確認を指示する。
  - VERIFICATION の `covered_files` に共有文書を入れると milestone close が必ず override になる。ROADMAP の境界（`romaji.rs`・`kana_romaji.rs`・`conversion.rs`＋新規テストファイル）を守る。
  - verify コマンドは過去のフェーズに倣い `cd "$(git rev-parse --show-toplevel)" && …` で始める（`verify-paths` プローブが全件 warning を出すのは既知で、絶対パス化は退行）。

## Summary

Phase 14 は新機能を足さず、v1.4 の 13-REVIEW が持ち越した3件の負債を閉じる。実装は小さく、変更ファイルは `romaji.rs`（規則3本・自由関数・テスト）、`context.rs`（`use` 1行と呼び出し4か所、メソッド削除）、`conversion.rs`（テストの `kana_of` 削除）、`kana_romaji.rs`（コメントと単体テスト）、新規の統合テスト 1 ファイル、`PROJECT.md`（Key Decisions 1 行）に限られる。scratch コピーで D-213・D-216・D-218 をすべて当てて `cargo test` を通したところ、既存テストで赤くなったのは規則数の assert（`197`→`200`）の 1 件だけで、それは D-213 から機械的に決まる更新である。

3つの懸念を実測で潰した。(1) D-215: 旧表・新表の差分走査で `convert()` の出力が変わる入力は 171 件（長さ 3 が `xyi`/`lyi`/`vyi` の 3 件、長さ 4 が 168 件 = 3 綴り × 前後に 28 文字を付けた 56 件ずつ）で、すべて `xyi`/`lyi`/`vyi` を部分文字列に含む。`vya`/`vyu`/`vye`/`vyo`/`vy`/`vyn`/`vyk`/`vyy` の出力は変わらない。`is_strictly_convertible` が変わる 48 件も `false→true` だけで、同じく 3 綴りを含む入力に限る。(2) `RomajiConverter::buffer()`（途中状態）は `vy` で終わる 813 件で `y`→`vy` に変わるが、`buffer()` を呼ぶのは `romaji.rs` のテストだけで、本番は `romaji_to_kana` の最終出力しか使わないので影響しない。(3) D-218: `libsekka/tests/` にはフィクスチャしか無く統合テストの前例は無いが、`examples/inspect-candidates.rs` が同じ公開 API（`SekkaContext`・`ImmutableFileDict`）を外から使っており、`dict_format::write_dict` も `pub` なので、テスト内で `BTreeMap` から辞書ファイルを書いて開ける。SKK テキストを読む関数は `bin/` 側にしか無いので、新規フィクスチャ（SKK テキスト）より「テスト内で `BTreeMap` を組んで一時ディレクトリへ `write_dict`」のほうが素直である。

**Primary recommendation:** 1 プラン・3 タスクで進める。(A) `romaji.rs` に `xyi`/`lyi`/`vyi` の 3 規則と自由関数 `romaji_to_kana` を足し、テストを更新する。(B) `context.rs` を置き換え、`conversion.rs` の `kana_of` を消す。(C) `kana_romaji.rs` のコメントと `kana_to_hepburn("ゆゑ")` の単体テスト、`libsekka/tests/romaji_debt.rs` の統合テスト（`yuwe`／`Yuwe` と `Vyi`→ヴィ）、PROJECT.md の Key Decisions 1 行。ゲートは `build_command` → `cargo test` → `ctest` → `pytest` の順。

## Architectural Responsibility Map

この phase はブラウザ／サーバー階層を持たない。層は「ライブラリ内の責務」で分ける。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| ローマ字→かなの規則表と状態機械 | `libsekka/src/romaji.rs` | — | 規則の追加（D-213）も、本番の変換手順を公開する自由関数（D-216）も、ここが持つ。`conversion.rs`・`context.rs` は呼ぶ側 |
| 語幹／送りの分割とテスト | `libsekka/src/conversion.rs` | `romaji.rs`（かなへの変換） | `split_okuri` は分割だけを担い、かなへの変換は `romaji_to_kana` に任せる。テストは分割結果を本番の変換に通して検証する |
| 変換結果から辞書を引く | `libsekka/src/context.rs` | `romaji.rs` | 呼び出しを自由関数に置き換えるだけ。候補生成の構造は変えない（Phase 15・16 がここを変える） |
| 逆表（かな→正準ヘボン式。索引側の綴り） | `libsekka/src/kana_romaji.rs` | `dictionary/dict_format.rs`（索引の書き込み）、`fuzzy.rs`（JW 比較） | ゐ/ゑ の向きは変えない。コメントと単体テストだけ足す |
| ゐ/ゑ の到達テスト | `libsekka/tests/`（統合テスト、公開 API のみ） | — | `context.rs` の `#[cfg(test)]` に置かず、辞書の書き出し〜候補取得を外から通す（D-218） |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust（`libsekka` 自身の `romaji` / `conversion` / `context` / `kana_romaji` モジュール） | cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13) `[VERIFIED: cargo --version]` | 規則表・自由関数・テスト | 既存コードの変更だけで、新しい依存は無い |
| `tempfile` | `3`（`libsekka/Cargo.toml` の `[dev-dependencies]`）`[VERIFIED: libsekka/Cargo.toml:29-31]` | 統合テストで辞書ファイルを書く一時ディレクトリ | 既に dev-dependency。追加の依存は要らない |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `sekka::dictionary::dict_format::write_dict` | 同ツリー（`pub fn write_dict(path: &Path, entries: &BTreeMap<String, Vec<DictEntry>>)`, dict_format.rs:267） | テスト用の小さなマスター形式辞書を書く（索引は本番と同じ `kana_to_hepburn` で作られる） | D-218 の統合テスト |
| `sekka::dictionary::immutable_dict::ImmutableFileDict::open` | 同ツリー（immutable_dict.rs:40） | 書いた辞書を本番と同じ読み出し経路で開く | 同上 |
| `sekka::context::SekkaContext` | 同ツリー（`process_key`・`set_dictionaries`・`get_candidates`・`get_preedit`・`select_katakana` はすべて `pub`） | 打鍵の駆動 | 同上。`examples/inspect-candidates.rs` が同じ使い方の前例 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| テスト内で `BTreeMap` を組んで `write_dict` | 新規 SKK フィクスチャ（`libsekka/tests/fixtures/*.skk`） | SKK テキストを `DictEntry` に変える関数 `parse_skk_line` は `bin/sekka-dict-tool.rs:136` にあり、ライブラリからは使えない。フィクスチャを選ぶとテスト側にパーサを写すことになり、IN-02 と同じ「写し」を作る。採らない |
| `write_dict`＋`ImmutableFileDict` | `UserDict`（sled、ReadWrite） | `UserDict` は sled の DB を作り、`MemoryRomanIndex` 経由になる。マスター辞書と同じ索引の作り方（`write_dict`）を通すほうが、逆表が効く本番の経路に近い |
| 自作の `Dictionary` モック | — | モックの `roman_bucket` で `kana_to_hepburn` を自分で呼ぶことになり、索引の作り方をテストが再実装する。採らない |

**Installation:** 追加なし（`tempfile` は既に dev-dependency）。

**Version verification:** 新しい外部パッケージは無い。`cargo --version` = `cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13)`、`cargo clippy --version` = `clippy 0.1.96`。`libsekka/clippy.toml` は `msrv = "1.70.0"` を宣言している `[VERIFIED: libsekka/clippy.toml]` ので、新しい標準 API は使わない（今回のコードは `String`・`chars`・`BTreeMap` だけ）。

## Package Legitimacy Audit

この phase は外部パッケージを新たに入れない（`tempfile = "3"` は既存の dev-dependency）。`package-legitimacy` の対象は無い。

**Packages removed due to [SLOP] verdict:** なし
**Packages flagged as suspicious [SUS]:** なし

## Architecture Patterns

### System Architecture Diagram

```
打鍵（Yuwe / Vyi など）
   │
   ▼
SekkaContext::process_key ──► romaji_buffer（打った生のローマ字。ここでは変換しない）
   │ Ctrl-J
   ▼
build_candidate_list  [context.rs:1270 付近]
   │  classify_input_shape ── is_strictly_convertible（romaji.rs。規則表の前方一致で判定）
   │  analyze_input / split_okuri ──► stem_romaji, okuri_romaji   [conversion.rs]
   ▼
romaji::romaji_to_kana(&str)   ◄── Phase 14 で SekkaContext のメソッドから自由関数へ（D-216）
   │  fresh RomajiConverter: feed 1文字ずつ → flush
   │  規則表 build_romaji_rules: xyi / lyi / vyi を Phase 14 で追加（D-213）
   ▼
stem_kana / okuri_kana / reading
   │
   ▼
lookup_dictionary [context.rs:1512]
   ├─ 完全一致: kana キー（"ゆうぇ" は辞書の "ゆゑ" に当たらない）
   ├─ SymSpell: levenshtein ≤ 1 のみ（"ゆうぇ"↔"ゆゑ" は 2 で落ちる）
   └─ あいまい: 打った生のローマ字 "yuwe" と索引側 kana_to_hepburn("ゆゑ")="yuwe" を JW で比べる
                   │   索引は write_dict が kana_to_hepburn で作る  [dict_format.rs]
                   ▼
              逆表 KANA_TO_HEPBURN の ("ゑ","we") ← ROMA-07 はこの向きを「意図どおり」と記録して固定
```

### Recommended Project Structure
```
libsekka/
├── src/
│   ├── romaji.rs        # D-213 の3規則、pub fn romaji_to_kana、テスト更新（D-214/D-215）
│   ├── context.rs       # use と呼び出し4か所の置き換え、メソッド削除（これだけ）
│   ├── conversion.rs    # テストの kana_of を削除し romaji_to_kana を呼ぶ
│   └── kana_romaji.rs   # ゐ/ゑ 行のコメント（D-217）、kana_to_hepburn("ゆゑ") の単体テスト
└── tests/
    └── romaji_debt.rs   # 新規の統合テスト（公開 API のみ）。ファイル名は planner の裁量
```
`candidate.rs` は触らない（後述 Pitfall 5）。

### Pattern 1: 本番の変換手順を自由関数として `romaji.rs` に置く（D-216）
**What:** `context.rs:1682-1694` のメソッドは `self` を使わない（`RomajiConverter::new()` → 1 文字ずつ `feed` → `flush`）。本体を逐語で `romaji.rs` へ移し、`pub fn` にする。
**When to use:** ROMA-08。
**名前の推奨:** `romaji_to_kana`（現行メソッドと同名）。理由は、ROMA-08・13-REVIEW IN-02・ROADMAP がすべて「本番の `romaji_to_kana`」と書いており、`grep -n "fn romaji_to_kana" libsekka/src/romaji.rs` で検証できること。CONTEXT の例 `to_kana` も裁量の範囲内で、どちらでもテストは通る。`clippy::module_name_repetitions` は pedantic でデフォルトでは出ない（scratch の `cargo clippy --all-targets` は警告 0）。
**置き場所の推奨:** `is_strictly_convertible`（romaji.rs:193）の直後、`build_romaji_rules`（250）の前。公開の自由関数が並ぶ位置で、テストモジュールより前。
**Example:**
```rust
// Source: libsekka/src/context.rs:1682-1694 の本体を移したもの（scratch で cargo test 全件緑を確認）
/// Converts a whole romaji string into kana (what production does for a stem, an
/// okurigana, a replaced reading and the romaji buffer)
///
/// Feeds every character through a fresh `RomajiConverter`, then flushes.
pub fn romaji_to_kana(romaji: &str) -> String {
    let mut converter = RomajiConverter::new();
    let mut result = String::new();
    for ch in romaji.chars() {
        for s in converter.feed(ch) {
            result.push_str(&s);
        }
    }
    for s in converter.flush() {
        result.push_str(&s);
    }
    result
}
```
`context.rs` 側は `use crate::romaji::RomajiConverter;`（context.rs:21）を `use crate::romaji::romaji_to_kana;` に替え、`self.romaji_to_kana(` を `romaji_to_kana(` に置き換える（4 か所）。`RomajiConverter` は context.rs の他の場所で使われていない（`grep -n RomajiConverter` で 21 と 1683 のみ）ので、`use` を残すと未使用警告になる。

### Pattern 2: 規則は既存の節に1行ずつ足す（D-213）
**What:** `vyi` は V 行の節（romaji.rs:492-499、`vo` の次）、`xyi` は `xyo`（514）の次、`lyi` は `lyo`（522）の次に置く。各行にコメントを付ける。置き場所は planner の裁量。
**Example:**
```rust
// Source: scratch で cargo test 全件緑を確認（出力は \u エスケープで書く。D-207）
    // xyi / lyi / vyi (D-213, ROMA-09): without them yi (-> ゐ, D-205) matched on its
    // own and left a bare x, l or v in front.
    rule!("xyi", "ぃ");
    rule!("lyi", "ぃ");
    rule!("vyi", "\u{3046}\u{309B}\u{3043}");
```

### Pattern 3: 旧表／新表の差分走査（D-215 の測り方）
**What:** `romaji.rs` の本体（`#[cfg(test)]` より前）を `old.rs`／`new.rs` として 2 部コピーし、`new.rs` にだけ 3 規則を足した別クレート（リポジトリ外）で、28 文字（`a`〜`z`、`-`、`'`）× 長さ 1〜4 の全 637,420 文字列に `convert()`（feed→flush）と `is_strictly_convertible` を並べて差を取る。
**結果（このセッションの実測）:** 下の表。再実行は不要で、結果を計画の根拠にしてよい。
**注意:** release ビルドで約 40 秒。debug だと数分かかる。

### Anti-Patterns to Avoid
- **`SekkaContext` のメソッドの可視性を上げてテストから呼ぶ:** 使わない `self` が残る（D-216 が不採用と決めた）。
- **統合テストで `RomajiConverter` を自分でループして変換する:** IN-02 と同じ「写し」になる。必ず `romaji_to_kana` か `SekkaContext` を通す。
- **`xyi`→`xゐ` を期待値として固定する:** D-213 が「固定しない」と決めた。固定するのは D-214 の `fyi`/`cyi`/`qyi` だけ。
- **ゐ/ゑ の逆表の向きを直す:** ROMA-F2（マスター辞書の再生成と同時）。この phase では触らない。直すと統合テストが赤くなる（実測済み）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| テスト用の小さな辞書 | SKK テキストのパーサ、`Dictionary` のモック、索引の手作り | `dict_format::write_dict` ＋ `ImmutableFileDict::open` | 索引（`kana_to_hepburn` の逆表）を本番と同じ手順で作る。モックは索引を再実装して逆表の向きを検証できなくなる |
| 一時ファイル | `std::env::temp_dir` に固定名で書く | `tempfile::tempdir()`（dev-dependency） | 並列テストで衝突しない。後始末が自動 |
| 本番の変換手順の再現 | テスト側の `kana_of` | `romaji::romaji_to_kana` | IN-02 の本体。本番が変わると写しは外れる |
| 規則の影響範囲の確認 | 目視・勘 | 旧表／新表の `convert()` 差分走査 | v1.4 の確立した手順（Pattern 3） |

**Key insight:** この phase の価値は「写しを作らず本番の経路を通すこと」にある。テスト側で変換や索引を再実装した時点で IN-02 と同じ負債を作り直す。

## Runtime State Inventory

> ROMA-08 は関数の移動（リファクタ）、ROMA-09 は規則の追加であり、文字列の rename や migration ではない。ただしリファクタを含むので 5 分類を明示する。

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — ユーザー辞書（sled）やマスター辞書に保存された読みは、`xyi`/`lyi`/`vyi` を打って登録した語があっても変わらない。`romaji_to_kana` が `x`／`l`／`v` を素通しした読み（`xゐ` など）は ASCII を含むので `is_registrable_reading`（context.rs:320）が登録を拒否する。`[VERIFIED: context.rs:320-322 — !reading.is_empty() && !reading.chars().any(|c| c.is_ascii())]` | なし（データ移行不要） |
| Live service config | None — 外部サービス・UI 設定にこの綴りは無い | なし |
| OS-registered state | None — systemd・タスクスケジューラ等にこの綴りは無い | なし |
| Secrets/env vars | None — 環境変数・鍵にこの綴りは無い | なし |
| Build artifacts / installed packages | `.sekka-prefix` の `libsekka.so`／`sekka.so` は `libsekka/src` の編集後に古くなる。E2E の `sekka_addon_fresh` がこれを弾く（e2e/conftest.py:640 が `libsekka/src` の `**/*.rs` を監視）`[VERIFIED: e2e/conftest.py:640]` | ゲートは必ず `workflow.build_command` を先に走らせる。新規の `libsekka/tests/*.rs` は監視対象外 |

**ゐ/ゑ の学習済み語:** v1.3 までに ゐ/ゑ を含む読みで学習した語は読みキーを書き換えない（PROJECT.md:81）。この phase でも変えない。

## Common Pitfalls

### Pitfall 1: 規則数の assert を更新し忘れる
**What goes wrong:** `every_rule_input_is_unique_so_rule_map_never_drops_a_rule`（romaji.rs:956-967）の `assert_eq!(conv.rules.len(), 197);` が赤くなる。scratch で、3 規則だけ足してこの行を戻すと、この 1 件だけが `left: 200 / right: 197` で落ちることを確認した。
**How to avoid:** `197`→`200` に更新し、直前のコメント（964-965、「151 (v1.3 table) + 46 (D-205): …」）に `+ 3 (D-213: xyi lyi vyi)` を足す。一意性の assert（`rule_map.len() == rules.len()`）は残す。
**Warning signs:** `PROJECT.md:190` にも「`build_romaji_rules` は197本」とある。文書側の `197` は `200` に直す（PROJECT.md を触る D-217 の編集と同じ機会に）。

### Pitfall 2: 古いコメントが嘘になる
**What goes wrong:** romaji.rs:1077 のコメント `// ROMA-05 / D-205. lyi is not in D-205 and is not added.` は、`lyi` を足すと事実に反する。テストは通るのでレビューまで見つからない。
**How to avoid:** コメントを `// ROMA-05 / D-205.` に縮める（`lyi` は ROMA-09 のテストが持つ）。あわせて 1104-1105 の `rules_left_out_keep_their_current_output` のコメントに D-214 の趣旨を足す。

### Pitfall 3: `vy` の前方一致の広がりを「途中状態の変化」として誤って拾う
**What goes wrong:** `vyi` を足すと `vy` が前方一致の途中状態になるため、`RomajiConverter::buffer()` は `vy` で終わる入力（813 件）で `y`→`vy` に変わる。これを D-215 の「`vy` で始まる入力の出力が変わった」と取り違えると、不要な期待値を足したり、止まる必要の無い所で止まったりする。
**Why it happens:** 差分走査を最終出力（`convert()`）だけでなく途中のバッファでも取ると見える。`.buffer()` を呼ぶのは `romaji.rs` のテストだけで、本番（`context.rs`・`fuzzy.rs`・`capi.rs`）は呼ばない `[VERIFIED: grep "\.buffer()" libsekka/src — romaji.rs 以外に該当なし]`。本番が使うのは `romaji_to_kana` の最終出力だけ。
**How to avoid:** D-215 の確認は `convert()`（最終出力）と `is_strictly_convertible` で行う。途中バッファは参考値として記録するに留め、期待値には入れない。

### Pitfall 4: 統合テストが空振りする（逆表と無関係に通る）
**What goes wrong:** 辞書に `ゆうえ`（SymSpell で拾われる）など別経路で当たる語しか無いと、ゑ→we を壊しても緑のままになる。
**How to avoid:** 辞書の「ゆゑ」は、完全一致（かな `ゆうぇ`≠`ゆゑ`）にも SymSpell（`levenshtein("ゆうぇ","ゆゑ")` = 2 で、context.rs の `dist > 1` で落ちる）にも当たらない。あいまい経路でだけ当たる。scratch で逆表の ゑ を `"ye"` に変えると統合テストと単体テストが赤くなることを確認した（空振りしない）。辞書にはデコイ（`ゆうえ`→夕絵）を 1 つ足し、デコイが tier 1 で出ても「故」の有無で判定する。

### Pitfall 5: `candidate.rs` に `Vyi`→ヴィ のテストを足して covered_files の境界を破る
**What goes wrong:** `hiragana_to_katakana` は `candidate.rs` の非公開関数（candidate.rs:294）で、単体テストは `candidate.rs` の `mod tests` に置きたくなる。だが ROADMAP は Phase 14 の `covered_files` を `romaji.rs`・`kana_romaji.rs`・`conversion.rs` と新規テストファイルに限っている。
**How to avoid:** `Vyi` → Ctrl-J → Ctrl-J → `select_katakana()` → `get_preedit()` は公開 API だけで書ける。統合テスト（新規ファイル）に置く（scratch で緑を確認。ヴィ = U+30F4 U+30A3）。`candidate.rs` は触らない。

### Pitfall 6: E2E の `.so` が古い
**What goes wrong:** `libsekka/src` を編集したあと `build_command` を走らせずに `pytest` を流すと、`sekka_addon_fresh` が「ビルド成果物が古い」で失敗する。
**How to avoid:** ゲートは `build_command` → `cargo test` → `ctest` → `pytest` の順にする。

### Pitfall 7: 一時ディレクトリの寿命
**What goes wrong:** `tempfile::tempdir()` の `TempDir` を辞書を開いた直後に drop すると、mmap 済みのファイルが先に消える（Linux では mmap が生きているので通るが、意図が読めない）。
**How to avoid:** `TempDir` は `SekkaContext` と同じスコープで保持し、宣言順で `ctx` より先に作る（drop は宣言の逆順）。

## Code Examples

### 差分走査で確定した「変わる入力」の一覧（D-215）
`[VERIFIED: scratch の旧表・新表差分走査、28 文字 × 長さ 1〜4 の全 637,420 文字列]`

| 項目 | 結果 |
|------|------|
| `convert()` の出力が変わる入力 | **171 件**。長さ 3 が `lyi`・`vyi`・`xyi` の 3 件、長さ 4 が 168 件（= 3 綴り × 前に 28 文字／後ろに 28 文字） |
| 上のうち `xyi`/`lyi`/`vyi` を部分文字列に含まない入力 | **0 件**（D-215 の「止める条件」には当たらない） |
| 長さ 3 の差分に含まれない長さ 4 の差分 | 0 件 |
| `is_strictly_convertible` が変わる入力 | **48 件、すべて `false→true`**（`true→false` は 0 件）。3 綴りを含まない入力は 0 件。内訳は 3 綴りそのもの 3 件、後ろに `a`/`e`/`i`/`o`/`u`/`n`/`-` が付く 21 件（`xyia` など）、前に母音・`n`・同じ子音・`-` が付く 24 件（`axyi`・`nvyi`・`xxyi`・`-lyi` など） |
| `vy` で始まる入力 | `vy`→`vy`、`vya`→`vや`、`vyu`→`vゆ`、`vye`→`vyえ`、`vyo`→`vよ`、`vyn`→`vyん`、`vyk`→`vyk`、`vyy`→`vっy`。**足す前と同じ** |
| 参考: `RomajiConverter::buffer()`（途中状態） | `vy` で終わる 813 件（`vy`、`?vy` 28 件、`??vy` 784 件）で `y`→`vy`。本番は使わない（Pitfall 3） |

追加後の出力（実測）:

| 入力 | 現行 | 追加後 |
|------|------|--------|
| `xyi` | `xゐ` | `ぃ` |
| `lyi` | `lゐ` | `ぃ` |
| `vyi` | `vゐ` | `\u{3046}\u{309B}\u{3043}`（う゛ぃ） |
| `xyia` | `xゐあ` | `ぃあ` |
| `vyia` | `vゐあ` | `\u{3046}\u{309B}\u{3043}あ` |
| `fyi` / `cyi` / `qyi`（D-214 で現状固定） | `fゐ` / `cゐ` / `qゐ` | 変わらない（`fゐ` / `cゐ` / `qゐ`） |
| `tsyi`（参考） | `tしぃ` | 変わらない |
| `vyvi` | `vyう゛ぃ` | 変わらない |

### ROMA-09 の単体テスト（romaji.rs の `mod tests` に足す）
```rust
// Source: scratch で cargo test 全件緑を確認（442 件 passed。基線 438 + 4）
#[test]
fn xyi_lyi_vyi_have_their_own_rules_so_yi_no_longer_leaks_a_wi_kana() {
    for (input, expected) in [
        ("xyi", "ぃ"),
        ("lyi", "ぃ"),
        ("vyi", "\u{3046}\u{309B}\u{3043}"),
        ("Xyi", "ぃ"),                                  // feed が小文字化する
        ("Vyi", "\u{3046}\u{309B}\u{3043}"),
        ("vyia", "\u{3046}\u{309B}\u{3043}あ"),
    ] {
        assert_eq!(convert(input), expected, "input={:?}", input);
        assert!(is_strictly_convertible(input), "input={:?}", input);
    }
    let out = convert("vyi");
    assert!(!out.contains('\u{3094}') && !out.contains('\u{3099}') && !out.contains('ゐ'));
}

#[test]
fn vy_becoming_a_prefix_does_not_change_the_other_vy_inputs() {
    // D-215: vyi makes `vy` a prefix. The final output of every other vy input is unchanged.
    for (input, expected) in [
        ("vy", "vy"), ("vya", "vや"), ("vyu", "vゆ"), ("vye", "vyえ"),
        ("vyo", "vよ"), ("vyn", "vyん"), ("vyk", "vyk"), ("vyy", "vっy"),
    ] {
        assert_eq!(convert(input), expected, "input={:?}", input);
    }
}
```
`rules_left_out_keep_their_current_output`（romaji.rs:1103-1127）の配列末尾に D-214 の 3 行を足す:
```rust
            // D-214: same-kind spellings the phase names no rule for. yi (ゐ) matches on
            // its own after the pass-through letter. Carried over to ROMA-F; change these
            // expectations when one of them is fixed.
            ("fyi", "fゐ"),
            ("cyi", "cゐ"),
            ("qyi", "qゐ"),
```

### ROMA-08: `conversion.rs` のテスト
`kana_of` の定義（conversion.rs:415-425）を消し、使用 3 か所（485・486・500 行）を `romaji_to_kana` に替える。行が長くなり `cargo fmt --check` が落ちる（scratch で確認）ので、`mod tests`（conversion.rs:215）の `use super::*;`（216）の下に `use crate::romaji::romaji_to_kana;` を置く。
```rust
// Source: conversion.rs:485-486, 500 の置き換え。本番と同じ関数を通す
assert_eq!(romaji_to_kana(&stem), stem_kana, "input={:?}", input);
assert_eq!(romaji_to_kana(&okuri), okuri_kana, "input={:?}", input);
```
**本番出力と `kana_of` の一致:** `kana_of` は `kana.extend(converter.feed(ch))`、`converter.flush()` の手順で、`romaji_to_kana` の `push_str` のループと手順が同じ。テストの入力（`ka`／`tye`／`va`／`Tye`→`tye` の小文字化後 …）はすべて scratch で置き換え後に緑。
任意の強化: `okurigana_boundary_splits_a_new_rule_into_stem_and_okuri` の入力に `("kaVyi", "か", "\u{3046}\u{309B}\u{3043}")` を足すと、`vyi` が語幹／送りの境界をまたがず送り側で変換されることを本番の経路で確かめられる（`classify_input_shape` が `CaseBased` になることは実装時に実測してから足す。未実測のため推奨に留める）。

### ROMA-07: 逆表のコメントと単体テスト（kana_romaji.rs）
現行（kana_romaji.rs:172-176）:
```rust
    // WA row
    ("わ", "wa"),
    ("ゐ", "wi"),
    ("ゑ", "we"),
    ("を", "wo"),
```
D-217 のコメントを `ゐ` の行の前に足す（向きは変えない）:
```rust
    // WA row
    ("わ", "wa"),
    // ゐ -> wi and ゑ -> we are intended (Phase 14, ROMA-07). This table is the index
    // side of the fuzzy layer: a word whose reading has ゐ/ゑ (learned or registered up
    // to v1.3) is found by typing it with the old spellings wi/we, which the input side
    // no longer turns into ゐ/ゑ (v1.4 types them with yi, wyi, wye). The remaining
    // asymmetries of this table are ROMA-F2, with the master dictionary regeneration.
    ("ゐ", "wi"),
    ("ゑ", "we"),
```
単体テスト（補助。`kana_to_hepburn` は kana_romaji.rs の `mod tests` の `use super::*;` から呼べる）:
```rust
// Source: scratch で緑（kana_romaji の単体テスト 8 件が緑。ゑ を ye に変えると赤）
#[test]
fn yuwe_romanizes_the_old_we_kana_as_we() {
    assert_eq!(kana_to_hepburn("ゆゑ"), "yuwe");
    assert_eq!(kana_to_hepburn("あゐ"), "awi");
}
```

### ROMA-07: 統合テスト `libsekka/tests/romaji_debt.rs`（新規。ファイル名は裁量）
```rust
// Source: scratch で cargo test --test <名前> が緑（3 件）。逆表の ゑ を "ye" に変えると yuwe のテストが赤になる（実測）
use std::collections::BTreeMap;
use std::sync::Arc;

use sekka::candidate::Candidate;
use sekka::context::SekkaContext;
use sekka::dictionary::dict_format;
use sekka::dictionary::immutable_dict::ImmutableFileDict;
use sekka::dictionary::{DictEntry, Dictionary};

/// 辞書を一時ディレクトリへ本番と同じ手順で書き、`typed` を打って Ctrl-J を2回押し
/// （1回目で第1候補をステージ、2回目で選び直し）、候補一覧を返す。
fn candidates_for(entries: &[(&str, &str)], typed: &str) -> Vec<Candidate> {
    let mut map: BTreeMap<String, Vec<DictEntry>> = BTreeMap::new();
    for (reading, word) in entries {
        map.entry(reading.to_string()).or_default().push(DictEntry::new(*word));
    }
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("mini.dict");
    dict_format::write_dict(&path, &map).unwrap();
    let dict: Arc<dyn Dictionary> = Arc::new(ImmutableFileDict::open(&path).unwrap());
    let mut ctx = SekkaContext::new();
    ctx.set_dictionaries(vec![dict]);
    for ch in typed.chars() {
        ctx.process_key(ch, false);
    }
    assert!(ctx.process_key('\0', true));
    assert!(ctx.process_key('\0', true));
    ctx.get_candidates().to_vec()
}

#[test]
fn yuwe_reaches_a_word_whose_reading_is_yuwe_through_the_fuzzy_layer() {
    for typed in ["yuwe", "Yuwe"] {
        let c = candidates_for(&[("ゆゑ", "故"), ("ゆうえ", "夕絵")], typed);
        assert!(
            c.iter().any(|x| x.display == "故" && x.reading == "ゆゑ"),
            "typed={typed}"
        );
    }
}

#[test]
fn awi_and_wido_reach_words_whose_readings_have_wi() {
    let entries = [("あゐ", "藍"), ("ゐど", "井戸")];
    assert!(candidates_for(&entries, "awi").iter().any(|x| x.display == "藍"));
    assert!(candidates_for(&entries, "wido").iter().any(|x| x.display == "井戸"));
}

#[test]
fn vyi_reaches_the_katakana_vi_candidate() {
    // ROMA-09: hiragana keeps the two-character う゛, katakana is the single U+30F4.
    let mut ctx = SekkaContext::new();
    for ch in "Vyi".chars() {
        ctx.process_key(ch, false);
    }
    assert!(ctx.process_key('\0', true));
    assert_eq!(ctx.get_preedit(), "\u{3046}\u{309B}\u{3043}");
    assert!(ctx.process_key('\0', true));
    assert!(ctx.select_katakana());
    assert_eq!(ctx.get_preedit(), "\u{30F4}\u{30A3}");
}
```
実測した候補（`yuwe`、辞書 `ゆゑ→故`・`ゆうえ→夕絵`）: `ゆうぇ`（Hiragana, tier 0）、`ユウェ`（Katakana, tier 0）、`ｙｕｗｅ`、`yuwe`、`夕絵`（reading `ゆうえ`, **tier 1** = SymSpell）、`故`（reading `ゆゑ`, **tier 2**, score 1.0 = あいまい）。順位は問わず「含まれる」で判定する（CONTEXT の裁量どおり）。`Yuwe` も同じ集合（並びだけ異なる）。
**テスト名にコードポイントを書く規則:** 文字列リテラルの「う゛」「ヴ」は見た目で区別できないので、期待値は `\u{…}` エスケープで書く（D-207 の流儀）。上の例はそれに従っている。

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `xyi`→`xゐ`、`lyi`→`lゐ`、`vyi`→`vゐ`（v1.4 の副作用） | `xyi`/`lyi`→ぃ、`vyi`→う゛ぃ（Mozc に寄せる） | Phase 14（D-213） | 旧字体のかなが紛れる誤出力が消える |
| テストの `kana_of`（本番の写し） | `romaji::romaji_to_kana`（本番と同一の関数） | Phase 14（D-216） | 本番の手順が変わるとテストも追従する |
| 逆表 ゐ→wi／ゑ→we が「入力側と逆向きの疑い」 | 意図どおりと決定して記録し、到達をテストで固定 | Phase 14（D-217/D-218） | ROMA-F2 の対象から「向き」を外す。欠落側は ROMA-F2 のまま |

**Deprecated/outdated:**
- 13-RESEARCH の Open Question 1 の推奨（「足さない」）: 13 の時点の判断。Phase 14 の discuss で D-213 が「直す」に変えた。13-RESEARCH を根拠に足さない方向へ戻さない。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Mozc `romanji-hiragana.tsv` が `xyi`/`lyi`→ぃ、`vyi`→ゔぃ を持つ（D-213 の根拠） | User Constraints | このセッションでは Mozc の表を再取得していない（CONTEXT.md の実測の引用）。D-213 は locked で、規則の出力自体は研究対象外。誤っていても実装は変わらない |
| A2 | `ctest`（GTest 76 件）と `pytest`（196 passed + 1 xfailed）が変更後も緑になる | Validation Architecture | このセッションでは走らせていない。根拠は「変更が及ぶ入力は `xyi`/`lyi`/`vyi` を含むものだけで、`e2e/*.py` と `fcitx5-sekka` のテストにその綴りが無い」こと（grep で確認）。件数は 13-VALIDATION.md の値で、現時点の実測ではない |
| A3 | `kaVyi` が `classify_input_shape` で `CaseBased`、`split_okuri` が語幹 `ka`・送り `vyi` に割る | Code Examples（任意の強化） | 未実測（`kaVa` と同じ形だが、`vyi` で試していない）。任意項目なので、足すなら実装時に実測してから期待値を書く |

## Open Questions

1. **自由関数の名前を `romaji_to_kana` にするか `to_kana` にするか**
   - What we know: CONTEXT は「名前は planner の裁量。例 `romaji::to_kana`」。ROMA-08・13-REVIEW・ROADMAP は「本番の `romaji_to_kana`」と書く。
   - What's unclear: なし（好みの差）。
   - Recommendation: `romaji_to_kana`（要件の文言と grep の対応を保つため）。`to_kana` を選ぶなら verify の grep も合わせる。

2. **D-218 の辞書の用意はテスト内の `BTreeMap`＋`write_dict`（推奨）か新規 SKK フィクスチャか**
   - What we know: SKK テキストのパーサはライブラリに無い（`bin/sekka-dict-tool.rs:136` の `parse_skk_line` のみ）。フィクスチャを選ぶとテストにパーサを写すことになる。
   - Recommendation: テスト内で組む。`libsekka/tests/fixtures/` は触らない（`mini-dict.skk` は E2E 用で、`libsekka/tests` の Rust からは使われていない）。

3. **`PROJECT.md` の Key Decisions 1 行の文面**
   - What we know: 表の列は `| Decision | Rationale | Outcome |`。Phase 15・16 の行は Outcome が `— Pending` で先に入っている（PROJECT.md:237-238）。
   - 提案（日本語、未確認の文面）: `| 逆表 kana_romaji.rs の ゐ→wi／ゑ→we を意図どおりとして残す。あいまい層で v1.3 以前の ゐ/ゑ 読みの語を wi/we の綴りで拾う受け皿にする（D-217/D-218、Phase 14） | 入力側は v1.4 から yi/wyi/wye に移ったが、索引側の綴りは打った生のローマ字と JW で比べるので、旧来の wi/we で打った入力が旧い読みの語に届く。向きを揃えると届かなくなる。欠落側（ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ、3文字キー）は ROMA-F2 としてマスター辞書の再生成と同時に直す | ✓ Phase 14。yuwe で読み「ゆゑ」の語があいまい候補に出ることを統合テストで固定 |`
   - Recommendation: 追加位置は 238 行目の次（`## Evolution` の前の空行の手前）。同じ編集で PROJECT.md:190 の `197本` を `200本` に直す。PROJECT.md は covered_files に入れない。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo / rustc | 単体・統合テスト、ビルド | ✓ | cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13) | — |
| cargo clippy | 任意の静的検査 | ✓ | clippy 0.1.96 | — |
| cargo-c（`cargo cinstall`） | `workflow.build_command` | ✓ | cargo-c 0.10.19（`cargo cinstall --help` が成功） | — |
| cmake / ctest | `ctest` の層 | ✓ | cmake 4.1.2（nix store のパスで確認） | — |
| pytest | E2E の層 | ✓ | python3.13 環境の pytest（`command -v pytest` が成功） | — |
| `fcitx5-sekka/build` | `ctest --test-dir fcitx5-sekka/build` | ✓ | `CMakeCache.txt` がある（ビルド済みツリー） | `build_command` が再構成する |
| crates.io オフライン | `cargo test --offline` | ✓ | `~/.cargo/registry` にキャッシュあり。scratch で依存（sled・criterion 等）を含めて `--offline` ビルドが通った | — |

**Missing dependencies with no fallback:** なし
**Missing dependencies with fallback:** なし

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3 層: `cargo test`（Rust 単体＋統合。scratch 実測で lib 442 件 passed・1 ignored、bin 21 件、統合テスト 3 件）／ `ctest`（GTest）／ `pytest`（隔離 DBus E2E） |
| Config file | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini` |
| Quick run command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test romaji)` |
| Full suite command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`workflow.test_command` と同一）`[VERIFIED: .planning/config.json workflow.test_command]` |
| E2E の前提 | 先に `workflow.build_command` を実行（`.sekka-prefix` を更新。`sekka_addon_fresh` が古い `.so` を弾く） |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ROMA-09 | `xyi`/`lyi`→ぃ、`vyi`→う゛ぃ（D-213） | unit | `(cd libsekka && cargo test xyi_lyi_vyi_have_their_own_rules)` | ❌ Wave 0（新規テスト。`romaji.rs` に足す） |
| ROMA-09 | `vy` で始まる他の入力が不変（D-215） | unit | `(cd libsekka && cargo test vy_becoming_a_prefix)` | ❌ Wave 0 |
| ROMA-09 | `fyi`/`cyi`/`qyi` が現状どおり（D-214） | unit | `(cd libsekka && cargo test rules_left_out_keep_their_current_output)` | ✅（期待値を足す） |
| ROMA-09 | `Vyi`→カタカナ候補「ヴィ」（U+30F4 U+30A3） | integration | `(cd libsekka && cargo test --test romaji_debt vyi_reaches_the_katakana)` | ❌ Wave 0（新規ファイル） |
| ROMA-06（回帰） | 規則入力の一意性・規則数 200（D-209） | unit | `(cd libsekka && cargo test every_rule_input_is_unique_so_rule_map_never_drops_a_rule)` | ✅（`197`→`200` に更新） |
| ROMA-06（回帰） | 151 規則のスナップショット（D-210） | unit | `(cd libsekka && cargo test legacy_rules_keep_their_outputs_except_wi_and_we)` | ✅（変更なしで緑） |
| ROMA-08 | 語幹／送りの変換が本番の `romaji_to_kana` を通る | unit | `(cd libsekka && cargo test okurigana_boundary_splits_a_new_rule_into_stem_and_okuri)` | ✅（`kana_of` を置き換え） |
| ROMA-08 | `kana_of` が消えている | grep | `! grep -n "fn kana_of" libsekka/src/conversion.rs` | — |
| ROMA-08 | `SekkaContext::romaji_to_kana` が消え、呼び出しが自由関数になっている | grep ＋ build | `! grep -n "self.romaji_to_kana\|fn romaji_to_kana(&self" libsekka/src/context.rs` かつ `grep -n "pub fn romaji_to_kana" libsekka/src/romaji.rs` | — |
| ROMA-07 | `kana_to_hepburn("ゆゑ")`=`yuwe`（補助） | unit | `(cd libsekka && cargo test yuwe_romanizes_the_old_we_kana_as_we)` | ❌ Wave 0（`kana_romaji.rs` に足す） |
| ROMA-07 | `yuwe`／`Yuwe` で読み「ゆゑ」の語があいまい候補に出る | integration | `(cd libsekka && cargo test --test romaji_debt yuwe_reaches)` | ❌ Wave 0（新規ファイル） |
| ROMA-07 | `awi`／`wido` で ゐ を含む読みの語が出る | integration | `(cd libsekka && cargo test --test romaji_debt awi_and_wido)` | ❌ Wave 0 |
| ROMA-07 | 決定の記録（コメントと PROJECT.md） | grep | `grep -n "ROMA-07" libsekka/src/kana_romaji.rs` と `grep -n "ゐ→wi" .planning/PROJECT.md`（Key Decisions の行が増えたこと） | — |
| 全体 | 3 層ゲートが緑 | gate | Full suite command（`build_command` を先に） | ✅ |

### Sampling Rate
- **Per task commit:** `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`（約 10〜30 秒）
- **Per wave merge:** `build_command` → Full suite command（D-165 相当）
- **Phase gate:** Full suite green before `/gsd-verify-work`（VERIFICATION は `code-review --fix` の後）

### Wave 0 Gaps
- [ ] `libsekka/tests/romaji_debt.rs`（名前は裁量）— ROMA-07・ROMA-09 の統合テスト。`libsekka/tests/` に `.rs` は未だ無い（フィクスチャのみ）ので、これが最初の統合テスト。`Cargo.toml` の変更は不要（`tests/*.rs` は自動検出され、`tempfile` は既に dev-dependency）
- [ ] `romaji.rs` に ROMA-09 の単体テスト 2 本、`kana_romaji.rs` に補助の単体テスト 1 本
- Framework install: 不要

**テストが空振りしないことの確認（実装時にやる使い捨て）:** (1) 統合テストを書いたら、`kana_romaji.rs` の `("ゑ", "we")` を一時的に `("ゑ", "ye")` に変えて赤になることを確かめ、戻す。(2) 規則を 1 本重複させて一意性テストが赤になることは Phase 13 で確認済みなので再確認は不要。

## Security Domain

> `security_enforcement` は `.planning/config.json` に無い（既定で有効）ので節を置く。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes（既存の範囲） | 入力は打鍵（ASCII の文字）で、`RomajiConverter` は未知の文字を素通しする。規則を足しても範囲外のメモリ参照は生じない（`String` 操作のみ、`unsafe` 無し）。新規の入力経路は無い |
| V6 Cryptography | no | — |

### Known Threat Patterns for Rust ライブラリ（ローカル IME）

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| テストが一時ファイルを推測可能な固定パスに書く | Tampering | `tempfile::tempdir()` を使う（Don't Hand-Roll の行） |
| 統合テストで mmap したファイルを書き換える | Tampering / DoS（SIGBUS） | 辞書は `write_dict` で書き終えてから `open` し、以後は書き換えない。`ImmutableFileDict::open` の SAFETY コメントが「呼び出し側が書き換えないこと」を要求している `[VERIFIED: immutable_dict.rs:49-68 付近の SAFETY コメント]`。テストは満たす |

この phase は新しい信頼境界を作らない。

## Sources

### Primary (HIGH confidence)
- `libsekka/src/romaji.rs`（全行を Read。規則表 250-546、`is_strictly_convertible` 193-247、テスト 548-1158。規則数 assert 956-967、`LEGACY_RULES` 570-722、`rules_left_out…` 1103-1127、1077 のコメント）
- `libsekka/src/context.rs`（21、1270-1295、1370-1425、1512-1668、1679-1694、`SekkaContext` の公開メソッド）
- `libsekka/src/conversion.rs`（380-503。`kana_of` 415-425、使用 485・486・500）
- `libsekka/src/kana_romaji.rs`（1-80、160-308。`("ゐ", "wi")` 174、`("ゑ", "we")` 175）
- `libsekka/src/candidate.rs`（`hiragana_to_katakana` 294-307、`vaiorin_typed_through_the_context…` 1295-1321）
- `libsekka/src/fuzzy.rs`（165-260、300-320）、`libsekka/src/roman_index.rs`（1-140）、`libsekka/src/dictionary/{mod,dict_format,immutable_dict}.rs`（公開 API）
- `libsekka/examples/inspect-candidates.rs`（公開 API の外部利用の前例）、`libsekka/Cargo.toml`、`libsekka/clippy.toml`
- `.planning/config.json`（`workflow.test_command`／`build_command`）、`e2e/conftest.py:640`（`.so` 古さの監視範囲）
- 旧表／新表の差分走査（scratch、リポジトリ外・削除済み）、scratch コピーでの `cargo test`（lib 442・bin 21・統合 3 件、全緑）、`cargo fmt --check`、`cargo clippy --all-targets`（警告 0）、逆表を壊す負例の確認
- `.planning/milestones/v1.4-phases/13-romaji/13-REVIEW.md`（IN-01〜03）、`13-RESEARCH.md`（Pitfall 4・Open Question 1・差分走査の方法）、`13-VALIDATION.md`（ゲートの書式）

### Secondary (MEDIUM confidence)
- なし

### Tertiary (LOW confidence)
- Mozc `romanji-hiragana.tsv` の内容（CONTEXT.md D-213 の根拠として引用。再取得していない。Assumptions Log A1）

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新しい依存は無く、既存コードと既存の dev-dependency だけを使う
- Architecture: HIGH — 変更箇所と影響範囲を実測（差分走査、scratch での全件テスト、負例）
- Pitfalls: HIGH — 規則数 assert の赤、古いコメント、`candidate.rs` を触らない境界、`buffer()` の途中状態を実測または実コードで確認
- fcitx5 側（`ctest`／`pytest`）の緑: MEDIUM — 走らせていない。変更が及ぶ入力に既存テストが無いことを grep で確認した根拠のみ（Assumptions Log A2）

**Research date:** 2026-10-11
**Valid until:** 2026-11-10（コードベース内の変更で、Phase 15・16 が `context.rs` を変えるまで有効。行番号は Phase 14 の実装前の値で、`context.rs` は Phase 15・16 の後でずれる）
