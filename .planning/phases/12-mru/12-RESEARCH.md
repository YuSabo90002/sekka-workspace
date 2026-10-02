# Phase 12: MRU 学習 - Research

**Researched:** 2026-10-02
**Domain:** Rust ユーザー辞書（sled 0.34.7 + serde_json）の学習方式を「選択回数」から「最後に選んだ通し番号（MRU）」へ替え、既存ユーザー辞書を一度だけ原子的に移行する。加えて `sekka-dict-tool dump` の無移行化、仕様文書・README の更新、隔離 fcitx5 E2E での固定。
**Confidence:** HIGH（現行ツリーの該当ファイルは全てこのセッションで読んだ。sled の API はソースで確認、serde の挙動と `open` の走査時間は scratch crate で実測。E2E の予想値のみ「コード読みからの導出」で、実行はしていない）

<user_constraints>
## User Constraints (from CONTEXT.md)

> `.planning/phases/12-mru/12-CONTEXT.md` の Decisions / Claude's Discretion / Deferred Ideas を逐語コピー。

### Locked Decisions

milestone 開始時の決定 A1〜A5（`PROJECT.md` Current Milestone）と R6・R7（`REQUIREMENTS.md`）を、このフェーズの実装決定として D 番号で引き直した（D-190〜D-197）。今回の discuss で新たに決めたのは D-198・D-199。

#### 通し番号と並べ方（LEARN-01〜03）
- **D-190（通し番号の記録。A1）:** `frequency` の代わりに、確定のたびに全体で単調増加する通し番号を `last_selected: u64` として（読み, 語）のエントリに書く。通し番号は `UserDict` が `AtomicU64` で持ち、`open` 時に全エントリの最大値から再構成する（永続カウンタ・専用キー・別 tree・sled の `generate_id`・時刻採番は使わない）。1 始まりで、0 は「未学習」を表す。発番はクロージャの外で 1 回だけ行い、`fetch_and_update` のクロージャの中は `max(旧, seq)` にする（クロージャを副作用なしとする既存規約を保つ）。`as u32` の切り詰めは禁止。JSON のキーは旧 `frequency` と衝突させない。
- **D-191（並べ方。A2 / LEARN-02）:** `sort_candidates` の比較順を `group_rank → 段 → last_selected 降順 → tier → score` にする（D-144〜D-146 の frequency の位置を置き換えるだけ）。完全一致の段は学習の有無にかかわらず常にあいまい一致の段より上。あいまい一致の段では、読みの違う語どうしも最後に選んだ順に並ぶ（D-145 を MRU で表す）。`UserDict::lookup` / `prefix_search` の並びも `last_selected` 降順にする。
- **D-192（第1候補の確定も記録する。LEARN-03）:** すでに第1候補の語をそのまま確定した場合も通し番号を新しく振る。記録点は v1.0 の D-34/D-37 どおり `SekkaContext::flush_last_commit` の1か所のまま。
- **D-193（重複マージ。A4）:** `merge_candidate` は現行ですでに同じ段の最大値を採っているので、ロジックは変えない。改名・doc・テスト名の更新と、D-147 の3分岐（段を跨いだ値を持ち越さない）と `learn_pair` の先勝ちが不変であることの確認に留める。

#### 単語登録の統合（LEARN-04）
- **D-194（登録は通常の確定と同じ記録。A3）:** `finish_registration` は `record_selection` を呼ぶ。`Dictionary::record_registration`（D-182 の「最大＋1」）はトレイト・`UserDict`・`MockDictionary` から削除し、別名も残さない。登録直後の明示 `save()`（REG-09、SIGKILL 後も残る）は残す。学習の出口は `flush_last_commit` と `finish_registration` の2か所のまま。REG-06〜09（重複なし・次の変換で第1候補・あいまい一致でも出る・再起動後も残る）がそのまま成り立つこと。

#### 移行と新形式（LEARN-05〜07）
- **D-195（一度きりの移行。A5 / R7 / LEARN-05）:** `UserDict::open` の中で、`Self` を返す前に1回の `sled::Batch` で移行する。新旧は値の形で判別する（`frequency` を持ち `last_selected` を持たない要素がある → 旧形式）。外部マーカーや version キーは使わない。採番は全キーの旧エントリをまとめて frequency 昇順に並べて 1 から振る（読みをまたぐ順も保つ）。同じ読みで同じ頻度のときは保存位置の降順を守る（旧 `lookup` の並びと逆転させない）。frequency 0 のエントリにも 1 以上を振る（オーバーレイにある以上は学習済み）。JSON として読めない値は飛ばし、消さない。旧形式のエントリが1件も無ければ何も書かない（起動のたびの書き込み・読み取り専用 FS での新しい失敗を作らない）。何度起動しても結果は同じで、Batch の途中で落ちても次の `open` で完了する。 — **Reversibility:** one-way — 移行後の辞書から旧 frequency は復元できず、v1.3 以前のバイナリは新形式を読めない（D-196）。
- **D-196（新形式は旧 `frequency` を残さない。R6 (a) / LEARN-07）:** 移行後のエントリは `last_selected` だけを持ち、`frequency` を素通しでも二重書きでも残さない。ダウングレード（NixOS の世代ロールバックで v1.3 以前に戻す）は非対応で、旧バイナリでは学習と並べ替えが効かなくなる。このことを README（日英）に書く。 — **Reversibility:** one-way — ユーザー辞書は Nix store の外にあり、ロールバックしても新形式のまま残る。
- **D-197（`dump` は移行しない。LEARN-06）:** `sekka-dict-tool dump` は移行しない入口（研究案の `open_with(migrate: false)` 相当）で開き、辞書を書き換えない。新形式・旧形式のどちらでも3列のタブ区切り（読み, 語, 3列目）を出す（D-101 の3列契約）。

#### 退避と知らせ方（今回の discuss）
- **D-198（移行前に旧辞書を退避しない）:** 移行の前に `user-dict.db` のコピー（例 `user-dict.db.v1.3-backup`）を自動で作ることはしない。代わりに README（日英）の更新の注意に、v1.4 へ更新する前に `user-dict.db` を手でコピーしておくこと、コピーが無いまま旧バイナリへ戻すと学習と登録語が使えなくなることを書く。手元の `~/.local/share/fcitx5/sekka/master-dict.db.v0-backup` はコードではなく手で作ったもので、自動退避の前例ではない。
- **D-199（移行は何も知らせない）:** 移行が成功したときは、ログにも通知にも何も出さない（モードレス・静かに動く）。C ABI と C++（`fcitx5-sekka/src`）は変えない。移行の書き込みが失敗した場合の扱いは下の Claude's Discretion。

#### 文書と検証（LEARN-08 / TEST-05）
- **D-200（文書の更新。LEARN-08）:** `specs/001-fcitx5-sekka-impl/spec.md` の FR-012、`specs/001-fcitx5-sekka-impl/data-model.md`（DictEntry の `frequency` 行・並び順の節・値の制約）、`libsekka/README.md` と `libsekka/README.en.md` の学習の説明を「頻度」から MRU に直す。D-196・D-198 の注意も README に入れる。文書は Phase 12 だけが書き、Phase 13 は触らない。
- **D-201（テストの棚卸し。TEST-05）:** 頻度の意味に依存するテストを MRU の意味へ書き直す。「8 スレッド × 100 回でちょうど 800」の2本（`record_selection` / `record_registration`）は、別語 × 8 スレッドで「ちょうど 8 件、通し番号が一意」の形へ替える。E2E で MRU でも偶然通る絶対値の assert（`test_learning_persistence.py` / `test_word_registration.py` の「幹事/3」「石火/2」など）は相対比較に書き直す。旧形式の辞書は、単体テストでは旧 JSON を `dict.db.insert` で直接書き、E2E の煙テスト用には fixture を作る。LEARN-01 の例（赤化 ×5 → 石火 ×1 → 次の `Sekka` で石火が先頭）をテストで固定する。
- **D-202（ゲート）:** D-165 相当。各プランの終わりに3層ゲート（`cargo test` / `ctest` / `pytest e2e`）が全て緑。
- **D-203 [informational]（covered_files の境界）:** Phase 12 の VERIFICATION の covered_files に `libsekka/src/candidate.rs`・`libsekka/src/romaji.rs`・Phase 13 の E2E を入れない（Phase 13 が `candidate.rs` のヴ合成を触るため）。共有プランニング文書（`REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md`）も入れない（STATE.md Blockers/Concerns の v1.4/検証）。

### Claude's Discretion
- **移行の書き込みが失敗したとき:** 研究案どおり `DictError::BackendError` として `open` から返す（`sekka_user_dict_new` が null → C++ の既存の辞書エラー通知経路）。学習なしで黙って動き続けるより、既存の失敗と同じ形で見える方を採る。D-199 の「何も出さない」は成功時の話で、失敗はこの既存経路に乗る。
- **旧形式を `dump` したときの3列目:** 研究案どおり 0 を出し、`--help` に1行書く。新形式では `last_selected` を出す。
- **実機確認の範囲:** 隔離 fcitx5 の E2E と、隔離 fcitx5 での UAT（研究のプラン案 12-05）。ユーザーの実ユーザー辞書や実 Hyprland での目視は必須にしない。
- **`open` の走査時間:** 1k / 10k / 100k キーで記録専用に計測し、合否にしない（SC-006。D-87/D-120 と同じ扱い）。
- **プランの割り方・旧値の受け方:** 研究のプラン案（12-01 機械的改名 → 12-02 カウンタと登録の統合 → 12-03 移行 → 12-04 順位のテストと文書 → 12-05 E2E と UAT）を出発点にしてよい。旧値は私有の `StoredEntry` などで受け、`serde(alias)` で意味の違う値を流用しない。`DictEntry` に旧フィールドを持ち込まない。マスター辞書の `FORMAT_VERSION` と再生成は不要の見込み（`DictEntry` をマスター辞書と共有している点は planner が確認する）。

### Folded Todos
- **`2026-09-28-switch-learning-to-mru.md`**（Switch candidate learning from frequency count to MRU）: このフェーズそのもの（`resolves_phase: 12`）。todo の検討事項（登録の扱い・既存データの移行・D-144〜D-147 との整合・D-145 の表し方・D-40 の維持）は A1〜A5 と D-190〜D-196 で決着した。D-40（選んだ語だけの疎オーバーレイ）は維持する。

### Deferred Ideas (OUT OF SCOPE)
- 移行前の自動退避（D-198 で不採用）・移行のログ／デスクトップ通知（D-199 で不採用）
- LEARN-F1: 学習エントリ数の上限（LRU）、学習のオン／オフ
- 頻度と新しさの混合スコア（A1 で純粋な MRU に決定、Out of Scope）

Reviewed Todos (not folded): RANK-F1（学習の単位を変える話。v1.4 対象外）、`tye`→`che` 系ローマ字（Phase 13）、Claude Code chat のコミット欠落（対象外）、worktree 隔離の復元（tooling。範囲外）。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LEARN-01 | 確定した回数に関係なく、最後に選んだ語が同じ読みの次の変換で第1候補になる（赤化×5→石火×1→石火が先頭） | `record_selection` を「通し番号を `max(旧, seq)` で書く」に替えるだけで成立する（`sort_candidates` の比較は改名のみで不変、下記 Pattern 1/2）。単体: `user_dict.rs` と `context.rs`、E2E: 新規 `e2e/test_mru_learning.py` |
| LEARN-02 | 完全一致は常にあいまい一致の上、各段の中は最後に選んだ語ほど上、あいまい段では読み違いの語も選んだ順 | 比較順 `group_rank → match_stage → last_selected 降順 → tier → score` は現行コードの `frequency` を改名するだけで D-191 と一致する（candidate.rs:151-156 を引用）。読み横断の MRU は context テストで固定（レシピは Pattern 2） |
| LEARN-03 | すでに第1候補の語をそのまま確定しても記録される | 記録点 `flush_last_commit` は候補の位置（index）を見ず `learn_pair` が `Some` なら常に記録する（context.rs:593-603）。現行コードで既に満たされており、新規ロジックは不要。回帰テストを足す |
| LEARN-04 | 単語登録は通常の確定と同じ記録で、REG-06〜09 がそのまま成り立つ | `finish_registration`（context.rs:764-772）の呼び先を `record_selection` に替え、`record_registration` をトレイト・`UserDict`・テストから削除。`MockDictionary` に `record_registration` の override は無い（grep で確認）ので削除は 2 箇所だけ。REG-09 の明示 `save()` は残す |
| LEARN-05 | v1.3 以前の辞書が各読みの順位を保って一度だけ移行され、冪等で、途中で落ちても次の起動で完了する | `open` 内の 1 回の `sled::Batch`（`apply_batch` は復旧時 all-or-nothing）。順序規則は純関数 `plan_migration` に切り出して単体テスト可能にする（Pattern 3）。混在状態（ダウングレード→再アップグレード）の採番基点は `max+1`（Open Question 2） |
| LEARN-06 | `dump` は辞書を書き換えず移行せず、新旧どちらでも3列タブ区切り | `open_with(path, migrate: false)` で開く。旧形式の 3 列目は 0（`DictEntry` の `#[serde(default)]` で自然にそうなる）。`dump` を `dump_lines()` に分けて stdout 無しで単体テストする（Pattern 5） |
| LEARN-07 | 新形式は v1.3 以前のバイナリで読めない（ダウングレード非対応）ことが README に書かれている | README（日英）に新しい「更新の注意」節を書く（現行 README に該当節は無い。grep で確認）。**マスター辞書も v1.4 のツールで作り直すと v1.3 では読めない**点も併記する（Pitfall 1、Open Question 1） |
| LEARN-08 | 仕様文書・README の学習の説明が「頻度」から MRU に更新されている | 更新箇所は spec.md 330/454/458/496/513、data-model.md 85/87/108/176/239、README.md:38、README.en.md:42（全て grep で現行番号を確認。`tasks.md` の完了済みタスク文は履歴なので触らない） |
| TEST-05 | MRU の主要な流れ（LEARN-01〜06）がユニットと隔離 E2E で固定され、3層ゲートが通る | Validation Architecture 節のマップ。**E2E の絶対値 assert の書き直しは意味を替えるプラン（12-02）に入れる**（12-05 に回すと 12-02 のゲートが赤になる。Pitfall 3） |
</phase_requirements>

## Summary

このフェーズの挙動の変更は実質 2 か所に集約される。(1) `UserDict::record_selection` が「回数を +1」から「`UserDict` が持つ全体で単調増加な通し番号を書く」に替わる。(2) `UserDict::open` が旧形式を一度だけ移行する。並び順を決める `sort_candidates`（candidate.rs:151-156）と `UserDict::lookup` / `prefix_search`（user_dict.rs:199, 218）は、比較キーの識別子を `frequency` から `last_selected` に改名するだけで D-191 と一致する（比較は「降順」のまま）。C ABI（`capi.rs`）と C++（`fcitx5-sekka/src`）は `frequency` を一切参照せず無変更。`Cargo.toml` も無変更（新規依存 0）。

**マイルストーン研究と現行コードが食い違う点が 1 つある。** STACK.md:113 は「マスター辞書は独自のバイナリ形式で `frequency` を持たない。`DictEntry` の JSON シリアライズを使うのはユーザー辞書だけ」と書き、ARCHITECTURE.md:12 も「`DictEntry.frequency` は `dict_format.rs` に現れない」と書く。**これは誤りまたは不完全。** マスター辞書の値ブロブは `serde_json::to_vec(dict_entries)`（dict_format.rs:295）で `Vec<DictEntry>` をそのまま JSON にしたもので、読み出しも `serde_json::from_slice::<Vec<DictEntry>>`（dict_format.rs:673）。つまり既存の `master-dict.db`（v1.3 のツール製）の各エントリは `{"word":"…","annotation":null,"frequency":0}` を持つ。`DictEntry` の `frequency` を改名して `#[serde(default)]` を付けないと、**既存のマスター辞書が全キーで読めなくなる**（scratch 実測: `missing field \`last_selected\``）。`#[serde(default)]` を付ければ旧ブロブは読め（`frequency` は未知フィールドとして無視される）、`FORMAT_VERSION` の bump も再生成も不要という CONTEXT の見込みは**成り立つ**。ただし逆向き（v1.4 のツールで作ったマスター辞書を v1.3 のバイナリで読む）は `missing field \`frequency\`` で全滅する（実測）。ダウングレード注意に含める（Open Question 1）。

もう一つ、CONTEXT の「E2E で MRU でも偶然通る絶対値の assert（幹事/3、石火/2）」は、コードを読む限り**半分しか当たらない**。通し番号は辞書全体で共有されるので、登録中の内側の確定が番号を食う。`test_learning_persistence.py:212` の `("かんj","感",1)` は 4 になって落ち、`test_word_registration.py:1290` の `石火 == 2` も、1 回目の登録で 石(せき)・火(か)・石火 が順に 1・2・3、2 回目で 4・5・6 となるため 6 になって落ちる（導出は Pitfall 2。実行はしていないので A1 として確認が要る）。`幹事/3` だけが偶然通る。したがって E2E の書き直しは「相対比較に直せば後でもよい」ものではなく、`record_selection` を替えるプランのゲートを通すために同じプランで必須になる。

**Primary recommendation:** `DictEntry.last_selected: u64`（`#[serde(default)]`）＋私有の `StoredEntry` で旧値を受け、`UserDict` に `AtomicU64` を持たせる。移行の順序規則は純関数 `plan_migration` に切り出して単体テストし、`open_with(path, migrate: bool)` から呼ぶ。`dump` は `migrate: false` で開く。E2E の絶対値 assert の書き直しは `record_selection` を替える 12-02 に入れ、毎プランのゲートの前に `workflow.build_command` を走らせる（`sekka_addon_fresh` が古い `.so` を弾く）。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 通し番号の発番と保持 | libsekka `UserDict`（Rust, `AtomicU64`） | sled（各エントリの `last_selected`） | 通し番号は辞書の性質。`flush_last_commit` も `finish_registration` も同じ `Arc<dyn Dictionary>` を共有するので、`UserDict` に置けば統合が構造的に保証される |
| 並び順（段 → last_selected → tier → score） | libsekka `candidate.rs::sort_candidates` | `UserDict::lookup`/`prefix_search`（辞書内の並び） | 既存の比較に識別子の改名だけ。C++ は並びに関与しない |
| 記録点（確定／登録） | libsekka `context.rs`（`flush_last_commit` / `finish_registration`） | — | D-34/D-37 の「出口は 2 か所」を維持。C ABI 経由で C++ からは見えない |
| 旧形式の検出と一度きりの移行 | libsekka `UserDict::open`（sled `Batch`） | — | 全体順位が要るのでキー単位の lazy ではなく eager。`Self` を返す前に行う |
| 移行しない閲覧 | `sekka-dict-tool dump`（`open_with(migrate:false)`） | — | T-04-03-02「dump は書き換えない」を守る |
| マスター辞書の値ブロブ（`DictEntry` の JSON） | libsekka `dict_format.rs`（`serde_json`） | `sekka-dict-tool convert` | **`DictEntry` の serde 形がここにも効く**（Pitfall 1）。形式の bump は不要だが `#[serde(default)]` が必須 |
| 失敗の通知（`open` 失敗） | C ABI（`sekka_user_dict_new` → null） | C++ `notifyDictionaryError` | 既存経路。無変更 |
| 旧形式 fixture の生成 | libsekka `examples/`（新規）＋ E2E fixture | — | 生の sled を書く必要があり Python からは書けない（Pattern 6） |
| 仕様・README | `specs/001-fcitx5-sekka-impl/`、`libsekka/README*.md` | — | Phase 12 だけが書く（D-200） |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| sled | 0.34.7 `[VERIFIED: libsekka/Cargo.lock]`（`name = "sled"` / `version = "0.34.7"`） | ユーザー辞書の KVS。`apply_batch`（移行）、`fetch_and_update`（CAS）、`flush` | 既存。`pub fn apply_batch(&self, batch: Batch) -> Result<()> {`（tree.rs:376）の doc は「Create a new batched update that can be atomically applied.」（tree.rs:349-350）。クラッシュ時の all-or-nothing は STACK.md の確認（sled ソースの読解）による `[CITED: .planning/research/STACK.md]`。1.0 alpha はオンディスク互換が無いので不採用（SUMMARY） |
| serde / serde_json | `serde = { version = "1", features = ["derive"] }`、`serde_json = "1"` `[VERIFIED: libsekka/Cargo.toml]`。ローカルレジストリは serde 1.0.229 / serde_json 1.0.151 | `DictEntry` の JSON、私有 `StoredEntry` で旧新混在を受ける | 既存。`#[serde(default)]` と `Option` の組み合わせのみで足りる（実測、Code Examples 1） |
| tempfile | `tempfile = "3"`（dev-dependency） | 単体テストの一時辞書 | 既存 |

### Supporting
新規なし。`std::sync::atomic::AtomicU64`（標準ライブラリ）だけを使う。

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `AtomicU64` を `open` の最大値から再構成 | sled `generate_id` | 不連続で再起動ごとに飛び、初回が 0 で「未学習 = 0」と衝突する。D-190 で不採用確定 |
| 私有 `StoredEntry` | `serde(alias = "frequency")` | 意味の違う値（回数）を番号として黙って流用する。禁止（D-195 / Claude's Discretion） |
| `examples/` の旧形式ビルダー（生成） | 旧形式の sled ディレクトリを fixture として commit | sled の空に近い DB は `conf` 62 バイト・`db` 167 バイト程度と小さいが（scratch 実測）、中身が不透明で sled 版に依存する。生成のほうが旧 JSON が読めて、レビューしやすい（推奨） |

**Installation:** なし（`Cargo.toml` 無変更）。

**Version verification:** 新規パッケージが無いので registry 照会は不要。`Cargo.lock` の sled 0.34.7 とローカルレジストリ `~/.cargo/registry/src/*/sled-0.34.7/` のソースを直接読んだ。

## Package Legitimacy Audit

このフェーズは外部パッケージを一切追加しない（`Cargo.toml` 無変更）。監査対象なし。

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| （追加なし） | — | — | — | — | — | — |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
                    ┌───────────────────────── 書き込み側（変更後）─────────────────────────┐
 通常の確定 ────────▶ SekkaContext::flush_last_commit ─ learn_pair が Some ─┐
 (Enter / 次の文字)   (context.rs:589。候補の index は見ない = LEARN-03)     │
                                                                            ▼
 単語登録 Ctrl-R … Enter ▶ SekkaContext::finish_registration ──▶ dict.record_selection(reading, word)
                          (context.rs:738。成功時 dict.save() = REG-09)            │（最初の ReadWrite 辞書だけ。D-37）
                                                                                    ▼
                                                  seq = next_seq.fetch_add(1)+1   （クロージャの外・1 回）
                                                  update_entries_atomically(reading): fetch_and_update
                                                    該当語あり → last_selected = max(旧, seq)
                                                    なし      → push(語, last_selected = seq)   （D-40 疎オーバーレイ）
                                                  CAS 成功後に roman_index / symspell_index へ insert（既存フック）

                    ┌───────────────────────── 起動時（open）─────────────────────────────┐
 UserDict::open(path) ─ sled::open ─ db.iter() を 1 回走査 ─┬─ キー(UTF-8) → roman_index / symspell_index（既存）
        │                                                    └─ 値 → Vec<StoredEntry>（JSON として読めなければ skip。消さない）
        │                                                          ├ last_selected の最大値 → next_seq の初期値
        │                                                          └ frequency だけを持つ要素（旧形式）を収集
        ├─ migrate == true かつ旧形式あり → plan_migration（純関数）→ 1 個の sled::Batch → apply_batch → flush
        │                                    （Self を返す前。旧形式 0 件なら何も書かない）
        └─ Self { db, next_seq, roman_index, symspell_index } を返す
 UserDict::open_with(path, migrate=false) ← sekka-dict-tool dump（走査と最大値の再構成だけ。書かない）

                    ┌───────────────────────── 読み出し側（識別子の改名のみ）──────────────┐
 lookup / prefix_search ─ sort_by_key(Reverse(last_selected)) ─▶ build_candidates ─▶ merge_candidate（同段は最大値） ─▶
 sort_candidates: group_rank → match_stage(tier) → last_selected 降順 → tier → score
```

### Recommended Project Structure
```
libsekka/
├── src/dictionary/mod.rs          # DictEntry.last_selected(u64, #[serde(default)])・with_last_selected・record_registration 削除
├── src/dictionary/user_dict.rs    # next_seq / open_with / StoredEntry / plan_migration / record_selection
├── src/candidate.rs               # Candidate.last_selected: u64、sort_candidates は識別子の改名のみ（covered_files に入れない: D-203）
├── src/context.rs                 # merge_candidate の改名・doc、finish_registration → record_selection、MockDictionary の改名
├── bin/sekka-dict-tool.rs         # dump_lines 切り出し、open_with(false)、convert の DictEntry リテラル、--help
├── examples/inspect-candidates.rs # candidate.frequency の改名（3 行）
└── examples/make-legacy-user-dict.rs   # 新規: 旧形式（v1.3 の JSON）の user-dict.db を書く E2E fixture 用
e2e/
├── test_mru_learning.py           # 新規: LEARN-01/03/05/06 の隔離 E2E（fixture もこのファイル内に置く）
├── test_learning_persistence.py   # ダンプの絶対値 assert を相対へ（212 行付近）
├── test_word_registration.py      # reg06 の `== 2` を相対へ（1290 行付近）、docstring の「頻度」
├── test_user_dict_default_path.py # 110 行の ("かんじ","幹事",3) を相対へ
└── test_candidate_ranking.py      # docstring の `frequency` のみ（挙動は無変更）
specs/001-fcitx5-sekka-impl/{spec.md,data-model.md}、libsekka/README.md、libsekka/README.en.md
```

### Pattern 1: `record_selection` が MRU の全て
**What:** 並べ替えの比較は不変で、「何を書くか」だけが変わる。現行の `record_selection`（user_dict.rs:243-257）と `record_registration`（user_dict.rs:268-284）を 1 本にする。
**When to use:** 通常の確定も登録も。
**Example:**
```rust
// 設計案（現行 update_entries_atomically を再利用。クロージャは副作用なし・再実行可）
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let seq = self.next_seq(); // クロージャの外で 1 回だけ発番（D-190）
    self.update_entries_atomically(reading, |entries| {
        match entries.iter_mut().find(|e| e.word == word) {
            Some(e) => e.last_selected = e.last_selected.max(seq),
            None => entries.push(DictEntry::new(word).with_last_selected(seq)),
        }
    })
}

fn next_seq(&self) -> u64 {
    // 飽和で止める（PITFALLS Pitfall 3）。`as u32` 等の切り詰めは使わない。
    let prev = self
        .next_seq
        .fetch_update(Ordering::SeqCst, Ordering::SeqCst, |v| Some(v.saturating_add(1)))
        .expect("the closure always returns Some");
    prev.saturating_add(1)
}
```
`fetch_and_update` のクロージャが CAS 競合で再実行されること、`None` を返すとキーが消えること、`serialize_error` を毎回リセットすること（WR-01）は既存の doc に書いてある（user_dict.rs:97-121）。この規律は変えない。

### Pattern 2: 並び順は識別子の改名で D-191 になる／読み横断の MRU の固定
**What:** `sort_candidates` の現行比較（`[VERIFIED: libsekka/src/candidate.rs:151-156]`）:
```rust
        group_rank(&a.kind, mode)
            .cmp(&group_rank(&b.kind, mode))
            .then_with(|| match_stage(a.tier).cmp(&match_stage(b.tier)))
            .then_with(|| b.frequency.cmp(&a.frequency))
            .then_with(|| a.tier.cmp(&b.tier))
```
`b.frequency.cmp(&a.frequency)` を `b.last_selected.cmp(&a.last_selected)` にするだけ。`sort_by`（安定）なので未学習どうし（0 と 0）は従来どおり `tier → score → 辞書の登録順`。
**読み横断の MRU を context テストで固定するレシピ（A2: 未実行）:** `MockDictionary` に `かく /核/`、`かど /角/`、`かぎ /鍵/`（かく との編集距離はいずれも 1）を置き、`UserDict` を併用する。`Kaku` で 鍵 を確定 → 角 を確定 → `Kaku` の候補列は [核（完全一致の段の先頭）, 角, 鍵]。もう一度 鍵 を確定 → [核, 鍵, 角]。完全一致の 核 は一度も学習していないのに常に先頭である点（LEARN-02 の前半）も同じテストで見られる。既存の `かく/かど` テスト（context.rs:4386-4459）が同じ形で SymSpell 経由の hit を前提にしているので、同じ作りに倣う。

### Pattern 3: 移行の順序規則は純関数にする
**What:** 「全キーの旧エントリを frequency 昇順に並べて採番、同じ読みで同じ頻度は保存位置の降順」を sled から切り離した純関数 `plan_migration(rows, base) -> Option<(Vec<(String, Vec<DictEntry>)>, u64)>` にする。`open_with` は走査結果を渡して `Batch` を組むだけ。これで「旧形式 0 件なら `None`（何も書かない）」「順序」「frequency 0」「混在」「壊れた値は渡さない」を sled 無しで表駆動テストできる。
**順序規則の正しさ:** 旧 `lookup` は `entries.sort_by_key(|e| std::cmp::Reverse(e.frequency))`（user_dict.rs:199）で、安定ソートなので同頻度は保存順（添字の昇順）が先に出る。新形式では番号が大きいほど先なので、同じ読み・同じ頻度では**添字の大きいものに先に小さい番号を振る**（添字の降順で採番）と旧順が再現される。整列キーは `(frequency 昇順, 読みのバイト列 昇順, 添字 降順)` を推奨。異なる読み・同頻度の相対順は旧コードでは `tier → score` で決まり、移行時点ではクエリが無いので再現できない（読みのバイト列で決め打ち。Pitfall 6）。
**採番の基点:** `base = 新形式エントリの last_selected の最大値`（旧のみの辞書なら 0 なので D-195 の「1 から」と一致）。ダウングレード中に v1.3 が新しいキーだけ書いた混在辞書でも、既存の新番号と衝突せず、旧エントリが「より新しい」側に積まれる（Open Question 2）。

### Pattern 4: `open` の入口を分ける
**What:** `pub fn open(path) -> Result<Self>` は `open_with(path, true)` を呼ぶ。`pub fn open_with(path, migrate: bool)`。`open_with(path, false)` も走査して `next_seq` を再構成するが書かない。呼び出し元は `open`（`capi.rs:992`、`context.rs` のテスト、`sekka-dict-tool.rs:797-817` の既存テスト）と、`dump` のみ `open_with(false)`。`capi.rs:992` は `match UserDict::open(path_str) {` のままで、`Err(_) => ptr::null_mut(),` を返す（無変更）。

### Pattern 5: `dump` を `dump_lines` に分ける
**What:** 現行 `dump`（sekka-dict-tool.rs:79-97）は `println!` を直接呼ぶ。`dump_lines(path) -> Result<Vec<String>, DictError>` を足し、`dump` はそれを出力するだけにする。`open_with(false)` + `prefix_search("")` + `format_dump_line`（sekka-dict-tool.rs:62-64）。テストは stdout を捕まえずに行を直接比べられる。**書き換えが無いことの検証**は、`sled::open` で生の `(key, value)` を旧 JSON で書き、`dump_lines` の前後で生バイトの全件スナップショットが等しいことを見る（`bin` のテストは別 crate なので `UserDict` の `db` は private で触れない。`sled` は同一パッケージの依存なので `sled::open` を直接使える。`dump` が drop した後に開き直す＝ロックは解放済み）。既存の `dump_walks_every_entry_without_writing`（sekka-dict-tool.rs:789-821）は前後とも `UserDict::open`（移行する）で比べているので、旧形式では何も保証しなくなる。旧形式用に書き直す。

### Pattern 6: 旧形式の fixture（E2E 煙テスト）
**What:** `libsekka/examples/make-legacy-user-dict.rs`（新規）が `sled::open(path)` で生の旧 JSON（v1.3 の `DictEntry` の直列化形 `{"word":…,"annotation":null,"frequency":N}`。フィールド順は mod.rs:22-30 の `word, annotation, frequency`）を書く。E2E 側は `cargo build --release --example make-legacy-user-dict` でビルドして実行する（`learning_dict_db` が `cargo build --release --bin sekka-dict-tool` を呼ぶのと同じ作法、conftest.py:383-410）。fixture は**新規テストファイル内**に置き、`conftest.py` は触らない（Phase 13 の E2E との covered_files の交差を避ける）。内容案: `かんじ`: `[漢字 f=1, 幹事 f=5]`（旧順は 幹事 → 漢字）、`かんj`: `[感 f=2]`。`learning-dict.skk` の `かんじ /漢字/幹事/` は辞書順が 漢字 先頭なので、移行後に `Kanji` の第1候補が 幹事 であれば、移行済みのオーバーレイが効いていると言える。

### Anti-Patterns to Avoid
- **`DictEntry` に旧 `frequency` フィールドを持ち込む／`serde(alias)` で流用する:** 回数を番号として読む（D-195 禁止）。旧値は私有 `StoredEntry` だけで受ける。
- **`#[serde(default)]` を付けずに改名する:** 既存のマスター辞書が全滅する（Pitfall 1）。
- **移行を `Self` を返した後に行う:** `apply_batch` は blind insert なので、共有後だと並行する `record_selection` の更新を踏み潰す（PITFALLS:29）。
- **`dump` で `open`（移行する）を呼ぶ:** 閲覧コマンドが辞書を書き換える（T-04-03-02 違反）。
- **発番をクロージャの内側で行う:** CAS 競合の再実行ごとに番号を消費する。外で 1 回、内は `max`。
- **旧 `record_registration` の別名を残す:** A3 の目的（経路 1 本）に反する（D-194）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 複数キーの原子的な書き換え | 手書きの 2 相コミット／マーカーキー／version キー | `sled::Batch` + `apply_batch` | sled 0.34.7 の `apply_batch` は「atomically applied」（tree.rs:349-350 の doc）で、クラッシュ時の all-or-nothing は STACK.md の読解による。外部マーカー不要・冪等 |
| 読み取り-変更-書き込みの競合回避 | `Mutex` で囲う、自前のリトライ | 既存の `update_entries_atomically`（`fetch_and_update`） | 索引フックと CAS 規律が 1 か所に集約済み。登録も通常確定もここを通す |
| 通し番号の採番器 | 永続カウンタキー／別 tree／時刻／`generate_id` | `AtomicU64` を `open` の最大値から再構成 | 状態の真実を辞書の値 1 か所に保つ。削除機能が無いので最大値は戻らない |
| 新旧形式の判別 | 外部マーカー | `Vec<StoredEntry>` の `frequency.is_some() && last_selected.is_none()` | 値の形そのものが状態。再実行しても何も起きない |
| 旧辞書の E2E fixture | バイナリの sled ディレクトリを commit | `examples/` の生成プログラム | 中身が読める。sled 版に依存しない |
| stdout の捕捉 | プロセスを起動して出力を読む単体テスト | `dump_lines()` を直接呼ぶ | 速く、安定 |

**Key insight:** この phase に「新しい仕組み」は要らない。既存の CAS・索引フック・3 列契約・`save()` を全て再利用し、書き込む値を替えて、一度だけ旧値を新値に写す。

## Runtime State Inventory

このフェーズはデータ形式の移行を含むので、コードの grep では見つからない実行時状態を明示的に洗った。

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | (1) 利用者の実ユーザー辞書 `~/.local/share/fcitx5/sekka/user-dict.db`（CONTEXT の記載で 520KB）: v1.4 の最初の起動で `open` が移行する（one-way）。(2) マスター辞書 `master-dict.db`（v1.3 のツール製）の値ブロブは `{"word":…,"annotation":null,"frequency":0}` を持つ（dict_format.rs:295 の `serde_json::to_vec(dict_entries)`） | (1) **データ移行**（コード側の `open` 内の 1 回の Batch）。E2E は絶対に実辞書を触らない（`isolated_home`）。バックアップは README の手順に委ねる（D-198）。(2) データ移行は不要。**コード編集**: `DictEntry.last_selected` に `#[serde(default)]` を付け、旧ブロブが読めることを単体テストで固定する |
| Live service config | なし — `fcitx5-sekka/src` に `frequency` / 頻度は 0 件（grep で確認）。設定 `sekka.conf` にも学習関係のキーは無い | なし |
| OS-registered state | なし — systemd/launchd 等への登録は無い（fcitx5 のアドオン共有ライブラリのみ）。ただし NixOS の世代ロールバックは「旧バイナリが新形式を読めない」という形でユーザー辞書に効く（D-196） | README の注意のみ |
| Secrets/env vars | なし — `SEKKA_*` 環境変数は辞書パス類のみで `frequency` を指す名前は無い | なし |
| Build artifacts / installed packages | `.sekka-prefix/lib/libsekka.so.0.4.0`（`libsekka/Cargo.toml` は `version = "0.4.0"`）は Rust 変更後に古くなる。E2E は `LD_LIBRARY_PATH=.sekka-prefix/lib`（conftest.py:804）でこれを読む。`sekka_addon_fresh`（conftest.py:621）が `libsekka/src/**/*.rs` と `fcitx5-sekka/src/**/*` の mtime を `sekka.so` と比べて古ければ失敗させる。`libsekka/target/release/sekka-dict-tool` は conftest が毎回ビルドする | 毎プランの E2E の前に `workflow.build_command` を実行する。`bin/` と `examples/` の編集は `sekka_addon_fresh` の監視対象外だが `sekka-dict-tool` は conftest が再ビルドする |

**The canonical question — リポジトリの全ファイルを更新したあと、旧い値を保持している実行時システムは何か:** ① 実ユーザー辞書（移行が処理）、② 既存のマスター辞書（`serde(default)` で読める）、③ `.sekka-prefix` の古い `libsekka.so`（再ビルドで解消）。それ以外は無い。

## Common Pitfalls

### Pitfall 1: `DictEntry` はマスター辞書の値ブロブとも共有されている（マイルストーン研究の見落とし）
**What goes wrong:** `frequency` を改名して `#[serde(default)]` を付けないと、既存の `master-dict.db` が全キーで読めなくなり、変換が静かに平仮名のままになる。逆に、v1.4 のツールで作ったマスター辞書は v1.3 では全滅する。
**Why it happens:** STACK.md:113 は「マスター辞書は `frequency` を持たない」と書いたが、`write_dict` は `serde_json::to_vec(dict_entries)` で `DictEntry` を丸ごと JSON にしている（dict_format.rs:295）。`sekka-dict-tool.rs:146,152` が `frequency: 0` を入れて渡している。ARCHITECTURE.md:12 の「`DictEntry.frequency` は `dict_format.rs` に現れない」は文字列としては真だが、serde の derive 経由で効いている。
**How to avoid:** `#[serde(default)] pub last_selected: u64`。実測（scratch crate、`serde 1`/`serde_json 1`）:
```
old master blob -> DictEntry (default + unknown frequency ignored): DictEntry { word: "東京", annotation: None, last_selected: 0 }
without #[serde(default)]: Some("missing field `last_selected` at line 1 column 49")
new json = {"word":"x","annotation":null,"last_selected":5}
v1.3 DictEntry reading new json: Some("missing field `frequency` at line 1 column 48")
```
`ImmutableFileDict` は値ブロブを `lookup` のたびに読む（dict_format.rs:668-673 の `entries_at`）ので、壊れても `open` では分からず、変換の最中に辞書エラーとして現れる。単体テストで旧ブロブの JSON リテラル `[{"word":"東京","annotation":null,"frequency":0}]` を `Vec<DictEntry>` として読めることを固定する。`mod.rs` の既存テスト `restoring_from_json`（mod.rs:283-290）は `"frequency":100` を `DictEntry` に読んで `entry.frequency == 100` を見ているので、**これは改名時に意味が変わる**（旧 JSON は `last_selected == 0` で読まれる）。旧ブロブ互換テストに書き直す。
**Warning signs:** `ImmutableFileDict` の `lookup` が `SerializationError("missing field …")` を返す。

### Pitfall 2: 通し番号は辞書全体で共有されるので、読みごとに 1 から数える旧テストの絶対値が落ちる
**What goes wrong:** 旧 `record_registration` は読みごとの `max+1` だったので値が小さく決定的だった。MRU では他の読みの確定も同じカウンタを進める。登録中の内側の確定（`K` を打った時点の D-12 の `flush_last_commit`、`finish_registration` 内の `commit_raw_romaji` → `flush_last_commit`。context.rs:430-443）が別の読みに番号を使う。
**Why it happens:** 例 `_石火を登録する`（`Sekka C-j C-r Seki C-j Ka C-j Enter`）の 1 回目は (せき,石)=1、(か,火)=2、(せっか,石火)=3、2 回目は 4・5・6。外側の `Sekka C-j` の確定表示（赤化/石火）は D-179/D-181 で学習されない。
**How to avoid（落ちると予想される assert。導出であって未実行、A1）:**

| 場所 | 現行の assert | MRU での予想 | 書き直し方 |
|---|---|---|---|
| `e2e/test_learning_persistence.py:209` | `("かんじ","幹事",3) in rows` | 3（偶然通る） | 相対へ |
| `e2e/test_learning_persistence.py:212` | `("かんj","感",1) in rows` | **4 で落ちる**（幹事×3 の後に 感） | `感` の値 > `幹事` の値、かつ両方 ≥ 1 |
| `e2e/test_word_registration.py:1290` | `ishibi_rows[0][2] == 2` | **6 で落ちる** | 石火の行は 1 行、`石火` の値が全行の最大（登録が最後）かつ ≥ 2 |
| `e2e/test_user_dict_default_path.py:110` | `("かんじ","幹事",3) in rows` | 3（偶然通る） | 相対へ（1 行・値 ≥ 1） |
| `libsekka/src/context.rs:4984-4986` | 石火 3 / 赤化 2 | **落ちる**（赤化 2、石 3、火 4、石火 5 の見込み） | 石火の `last_selected` > 赤化 の `last_selected` |
| `libsekka/src/context.rs:5074` | `vec![DictEntry::new("石火").with_frequency(1)]` | **落ちる**（石火は 3） | 語と `last_selected >= 1` を個別に見る |
| `libsekka/src/context.rs:5384` | `sekka_entries[0].frequency == 1` | **落ちる** | 同上 |
| `libsekka/src/context.rs:5578, 5657` | `with_frequency(1)` の等値 | 通る（その辞書の最初の記録） | 相対／`>= 1` に（脆い） |
| `libsekka/src/dictionary/user_dict.rs` の回数前提のテスト群（335-400, 611-682, 710-830） | `frequency == 2/5/800/4` | 全面書き直し | 下の「テスト書き直し表」 |

**Warning signs:** 3 層ゲートの第 1/3 層で `left: 4, right: 1` のような値の食い違い。

### Pitfall 3: E2E の書き直しを後のプランに回すと、意味を替えたプランのゲートが赤になる
**What goes wrong:** ROADMAP のプラン案では E2E の相対比較化が 12-05 にあるが、`record_selection` の意味が替わる 12-02 の時点で上の E2E 3 本が落ちる（D-202「各プランの終わりに 3 層ゲートが緑」に反する）。
**How to avoid:** E2E の既存 assert の書き直し（`test_learning_persistence.py`、`test_word_registration.py`、`test_user_dict_default_path.py` の 3 ファイル）は 12-02 に含める。12-05 は新規 E2E と UAT に絞る。

### Pitfall 4: 古い `libsekka.so` で E2E を回すと「緑に見える／赤になる」の両方が起きる
**What goes wrong:** E2E は `.sekka-prefix` の `libsekka.so` を使う。Rust を直しても再ビルドしないと旧ロジックのまま走る。一方 `sekka-dict-tool` は conftest が最新を作るので、新ツールの `dump` が旧ライブラリの書いた辞書を読む食い違いが出る。
**How to avoid:** `sekka_addon_fresh` が `libsekka/src` の mtime で弾く（conftest.py:639-661 付近）ので、失敗メッセージが出たら `workflow.build_command` を実行する。プランの verify は常に `build_command` → `test_command` の順にする。`bin/` と `examples/` の編集は監視対象外なので、その場合も念のため build_command を先に走らせる。

### Pitfall 5: 12-01 の「機械的改名」は JSON の鍵を替えると機械的ではなくなる
**What goes wrong:** `DictEntry.frequency` を `last_selected` に改名すると serde のキーも `"last_selected"` になり、12-01 の時点で既存の辞書（利用者のものも E2E の旧 fixture も）の読み書きが変わる。
**How to avoid:** 12-01 は識別子だけを替え、`#[serde(rename = "frequency")]` を一時的に付けて**書式を不変**に保つ（型も `u32` のまま）。12-02 でこの属性を外し、`#[serde(default)]` を付けて型を `u64` に替える（意味を替えるプランに鍵の変更を置く）。こうすると 12-01 は `git diff` が純粋な改名で、既存テストも E2E も無改修で緑のまま通る。

### Pitfall 6: 移行で異なる読みの同頻度の相対順は再現できない
**What goes wrong:** 旧コードのあいまい段では、同頻度で読みの違う語どうしは `tier → score` で並んでいた。移行時点にはクエリが無く、番号は一意に振るので、旧い tier/score の決着は再現できない。
**How to avoid:** 同じ読みの順位は完全に保たれる（LEARN-05 の主張）。読み横断の同頻度は整列キーの 2 番目（読みのバイト列）で決め打ち、決定的にする。ユーザーに影響が出るのは「あいまい段で、頻度が全く同じ別の読みの語が複数ある」場合だけで、以後の確定で MRU が上書きする。D-195 はこれを許容している（「読みをまたぐ順も保つ」は頻度の違いに対して）。

### Pitfall 7: `read_only_dictionaries_refuse_record_registration` を消すと、読み取り専用の拒否を見るテストが無くなる
**What goes wrong:** ReadOnly の既定実装 `Err(DictError::ReadOnlyViolation)` を検査するテストは mod.rs:295-311 のこの 1 本だけで、`record_selection` 側の同種テストは無い（`ReadOnlyViolation` の grep で確認。context.rs:4179 は別のモック）。
**How to avoid:** 削除せず `record_selection` を対象にした `read_only_dictionaries_refuse_record_selection` に書き替える。

### Pitfall 8: sled のロックとテストの開き直し
**What goes wrong:** sled はプロセス単位の排他ロックを持つ。`UserDict` を drop せずに同じパスを開き直すとテストが失敗する。
**How to avoid:** 既存テスト（user_dict.rs:460-474 の `{ … }` ブロックで閉じてから reopen する形）に倣う。移行の冪等テスト（2 回 open）も同じ。

## Code Examples

### 1. 旧・新・混在を受ける私有 `StoredEntry`（実測済み）
```rust
// scratch で動作確認した形（serde 1 / serde_json 1）
#[derive(Deserialize)]
struct StoredEntry {
    word: String,
    #[serde(default)] annotation: Option<String>,
    #[serde(default)] frequency: Option<u32>,      // 旧形式にだけある
    #[serde(default)] last_selected: Option<u64>,  // 新形式にだけある
}
// 実測:
//   旧 {"word":"東京","annotation":null,"frequency":0}  -> frequency: Some(0), last_selected: None
//   新 {"word":"x","annotation":null,"last_selected":5} -> frequency: None,    last_selected: Some(5)
//   {"word":"a","annotation":null,"frequency":-1}        -> Err("invalid value: integer `-1`, expected u32 …")  ← 壊れた値は skip（消さない）
```
旧形式の判定は要素ごと: `e.last_selected.is_none() && e.frequency.is_some()`。両方 `None`（`{"word":…}` だけ）は v1.3 が書けない形（`frequency` は必須だった）なので、そのまま触らない。

### 2. `plan_migration`（設計案。順序規則の核）
```rust
struct Legacy { row: usize, pos: usize, frequency: u32 }

/// 旧エントリが 1 件も無ければ None（何も書かない）。
fn plan_migration(rows: &[(String, Vec<StoredEntry>)], base: u64)
    -> Option<(Vec<(String, Vec<DictEntry>)>, u64)>
{
    let mut legacy: Vec<Legacy> = Vec::new();
    for (row, (_, entries)) in rows.iter().enumerate() {
        for (pos, e) in entries.iter().enumerate() {
            if e.last_selected.is_none() {
                if let Some(frequency) = e.frequency { legacy.push(Legacy { row, pos, frequency }); }
            }
        }
    }
    if legacy.is_empty() { return None; }
    // frequency 昇順 → 読みのバイト列 昇順 → 保存位置 降順（旧 lookup の安定ソートと逆転させない）
    legacy.sort_by(|a, b| a.frequency.cmp(&b.frequency)
        .then_with(|| rows[a.row].0.as_bytes().cmp(rows[b.row].0.as_bytes()))
        .then_with(|| b.pos.cmp(&a.pos)));
    let mut assigned = std::collections::HashMap::new();           // (row, pos) -> seq
    for (rank, l) in legacy.iter().enumerate() {
        assigned.insert((l.row, l.pos), base + 1 + rank as u64);   // frequency 0 でも base+1 以上
    }
    // 旧要素を含む行だけを DictEntry で組み直す（新形式の要素はそのまま、annotation は保つ）
    // …（省略）… 戻り値の u64 は新しい最大値 = base + legacy.len()
    unimplemented!()
}
```
採番基点 `base` は `open_with` の走査が求めた「新形式の最大 `last_selected`」。移行後の `next_seq` の初期値は `base + legacy.len()`。

### 3. `open_with` の骨格（走査は 1 回に統合）
```rust
// 現行の走査 [VERIFIED: libsekka/src/dictionary/user_dict.rs:55-61]:
//     for item in db.iter().flatten() {
//         let (key, _) = item;
//         if let Ok(reading) = std::str::from_utf8(&key) {
//             roman_index.insert(reading);
//             symspell_index.insert(reading);
//         }
//     }
// 変更後: 同じループで値も読む（UTF-8 でないキーは従来どおり skip。値が JSON として読めなければ skip）
//   if let Ok(entries) = serde_json::from_slice::<Vec<StoredEntry>>(&value) { max = max.max(...); rows.push((reading.to_string(), entries)); }
// ループ後:
//   if migrate { if let Some((writes, new_max)) = plan_migration(&rows, max) {
//       let mut batch = sled::Batch::default();
//       for (k, v) in writes { batch.insert(k.as_bytes(), serde_json::to_vec(&v)?); }
//       db.apply_batch(batch).map_err(DictError::BackendError)?;   // 失敗は open の Err（Discretion）
//       db.flush().map_err(DictError::BackendError)?;               // 移行を即座に永続化（PITFALLS:29）
//       max = new_max; } }
//   Ok(Self { …, next_seq: AtomicU64::new(max) })
```
`sled::Batch::insert<K: Into<IVec>, V: Into<IVec>>(&mut self, key: K, value: V)`（batch.rs:46-52）。`&[u8]` と `Vec<u8>` はどちらも `IVec` に変換できる。

### 4. `dump_lines`
```rust
fn dump_lines(path: &str) -> Result<Vec<String>, sekka::dictionary::DictError> {
    let dict = sekka::dictionary::user_dict::UserDict::open_with(path, false)?;
    let results = sekka::dictionary::Dictionary::prefix_search(&dict, "")?;
    Ok(results.iter().flat_map(|(r, es)| es.iter().map(move |e| format_dump_line(r, e))).collect())
}
// format_dump_line の 3 列目だけ変える。現行 [VERIFIED: libsekka/bin/sekka-dict-tool.rs:63]:
//     format!("{}\t{}\t{}", reading, entry.word, entry.frequency)
//   -> format!("{}\t{}\t{}", reading, entry.word, entry.last_selected)
```
`--help` の 1 行（sekka-dict-tool.rs:38 の `dump  print the contents of a user dictionary (reading, word, frequency) as tab-separated columns`）を「(reading, word, last-selected sequence number; 0 for a dictionary written by v1.3 or earlier, which dump does not migrate)」に替える。open 失敗時に `process::exit(1)` する既存の挙動（sekka-dict-tool.rs:80-87）は `dump_lines` ではなく呼び出し側に残す。

### 5. 旧形式ビルダー（E2E fixture 用、設計案）
```rust
// libsekka/examples/make-legacy-user-dict.rs  使い方: make-legacy-user-dict <出力パス>
fn main() {
    let path = std::env::args().nth(1).expect("usage: make-legacy-user-dict <path>");
    let db = sled::open(path).expect("open");
    db.insert("かんじ".as_bytes(), r#"[{"word":"漢字","annotation":null,"frequency":1},{"word":"幹事","annotation":null,"frequency":5}]"#.as_bytes()).unwrap();
    db.insert("かんj".as_bytes(), r#"[{"word":"感","annotation":null,"frequency":2}]"#.as_bytes()).unwrap();
    db.flush().unwrap();
}
```
旧 JSON の文字列は v1.3 の直列化形そのもの（`DictEntry` のフィールド順 `word, annotation, frequency`。scratch で同形の構造体の出力と一致を確認）。実行者は実装前のコミットの `UserDict::record_selection` で作った実 JSON と一致することを一度確かめておく。

### 6. 新規 E2E の打鍵列（`e2e/test_mru_learning.py`、docstring の慣例どおり打鍵列を書く）
- `test_回数ではなく最後に選んだ語が第1候補になる`（LEARN-01）: `learning_dict_db`（`かんじ /漢字/幹事/`）。`Kanji` → `幹事` を 5 回確定 → `Kanji` → `漢字` を 1 回確定 → `_第1候補を読む("Kanji")` が `漢字`。続けて `幹事` を 1 回確定すると第1候補が `幹事` に入れ替わる（A1 の帰結として受け入れ済み）。helper は `test_user_dict_default_path.py:37-43` と同じく `from test_learning_persistence import _学習を1回記録する, _第1候補を読む, _ダンプする` で再利用できる。
- `test_第1候補の語を確定しても記録される`（LEARN-03）: 辞書順で先頭の `漢字` を確定 → fcitx5 を終了 → `dump` に `("かんじ","漢字", ≥1)` が出る（未学習の語が確定だけでオーバーレイに載る）。さらに `幹事` を確定した後の dump で `幹事` の値 > `漢字` の値。
- `test_旧形式の辞書が順位を保って一度だけ移行される`（LEARN-05/06）: 旧形式 fixture に対し (a) `dump` を 2 回 → どちらも 3 列目が全行 `0` で同一（書き換えていない）、(b) fcitx5 を起動して `Kanji` の第1候補が `幹事`、(c) 終了後の `dump` は全行 ≥ 1 で `幹事` > `漢字`、(d) もう一度起動・終了して `dump` が (c) と一致（一度きり）。fcitx5 を起動している間に `dump` するとロック競合で失敗する（既存の記録専用テスト test_learning_persistence.py:222-254 が見ている性質）ので、必ず終了後に `dump` する。

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| 選択回数（`frequency += 1`）で並べる | 最後に選んだ通し番号（MRU） | Phase 12（本フェーズ） | 取り違えて 1 回選ぶと先頭が入れ替わる（A1 の帰結。受け入れ済み） |
| 登録は読みごとの「最大＋1」（D-182）で別経路 | 登録も `record_selection` | Phase 12 | 経路 1 本。`record_registration` は削除 |
| `dump` は `open` で開く | 移行しない `open_with(false)` | Phase 12 | 閲覧が辞書を書き換えない |

本家 Sekka の `sekka-jisyo-kakutei` は確定した語を候補列の先頭へ移す方式で、MRU はそれに近い `[CITED: 12-CONTEXT.md の canonical_refs（kiyoka/sekka 0f73ee9 emacs/sekka-jisyo.el:479-509）。このセッションでは本家を再確認していない]`。ddskk・libskk・Mozc の学習方式は FEATURES.md にある `[CITED: .planning/research/FEATURES.md]`。

**Deprecated/outdated:**
- `Dictionary::record_registration`（D-182 の「最大＋1」）: 削除。`libsekka` は lib crate なので公開 API の破壊だが、`0.x` のマイナーであり C ABI には出ていない（capi.rs に `record_` の参照は無い。grep で確認）。

## テスト書き直し表（`user_dict.rs` の単体テスト）

現行テスト名（`[VERIFIED: libsekka/src/dictionary/user_dict.rs]` の行）と推奨:

| 現行（行） | 扱い | 新テストの趣旨（英語のテスト名で書く。リポジトリの規約） |
|---|---|---|
| `recording_a_selection_increases_the_frequency`（335） | 書き直し | `recording_a_selection_stamps_a_nonzero_last_selected`、2 回目は 1 回目より大きい |
| `lookup_results_are_sorted_by_descending_frequency`（358） | 書き直し | `lookup_results_are_sorted_by_most_recently_selected`: 感じ×3、漢字×5、幹事×1 の後は 幹事 → 漢字 → 感じ の順（回数ではない） |
| `recording_the_same_word_repeatedly_accumulates_frequency`（388） | 書き直し | 同じ語を 10 回 → 1 件のまま、`last_selected` が単調増加 |
| `calling_record_selection_twice_yields_a_frequency_of_2`（611） | 書き直し／統合 | 同上と重複するので統合してよい |
| `record_selection_keeps_existing_frequencies_when_adding_another_word`（625） | 書き直し | 別語を足しても既存語の `last_selected` は不変、新語はより大きい |
| `record_selection_lands_on_exactly_800_with_8_threads_of_100`（655） | **D-201 の置換** | `concurrent_selection_of_distinct_words_keeps_every_entry_with_unique_numbers`: 8 スレッドが同じ読みに別語を 100 回ずつ → ちょうど 8 件、`last_selected` が全て異なる、最大値 = 800。同じ語を 8×100 回でも最終値が 800（`max` が効く）になる補助テストを足してよい |
| `record_registration_*`（710-830, 833） | 削除 or `record_selection` へ移す | 新規登録＝1 件、再登録で重複なし（REG-06）、索引に入る（REG-08）、壊れた値を消さない。`...broken_value` は `record_selection` 版（685）が既にあるので 1 本に統合 |
| 新規 | 追加 | 再起動で通し番号が戻らない（`open` → `record` → `save` → 閉じて `open` → 次の `record` が前より大きい）、旧ブロブ互換、`plan_migration` の表駆動（順序・同頻度・0・混在・壊れた値）、`open` 2 回の冪等、旧形式 0 件で `None` |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | E2E の絶対値 assert の MRU での値（`感`=4、石火=6、context.rs の石火=5/3 など）はコード読みからの導出で、実行していない | Pitfall 2 | 値は書き直し後（相対比較）には効かないので実害は小さい。どのテストが落ちるかの一覧が多少ずれる可能性 |
| A2 | 読み横断の MRU レシピ（かく/かど/かぎ、核/角/鍵）が SymSpell 経由で期待どおりあいまい段に出る | Pattern 2 | レシピの読みを既存テスト（context.rs:4386-4459 の かく/かど）に合わせて調整が要る |
| A3 | マスター辞書は `serde(default)` だけで足り、v1.4 のツールで作り直したマスター辞書を v1.3 で読めない点は README に書くだけでよい（形式側で互換を保つ案は採らない） | Open Question 1 | ユーザーが「マスター辞書はロールバックで壊したくない」と考えるなら、`dict_format.rs` に私有の書き出し用構造体（`frequency: 0` を出す）を足す案に替える（6 行程度） |
| A4 | 混在状態（ダウングレード中に v1.3 が新しいキーだけ書いた辞書）の採番基点を `max+1` にしてよい（D-195 は「1 から」だが、旧のみの辞書では同じ） | Pattern 3 / Open Question 2 | 基点を 0 固定にすると、新形式の既存番号と衝突して順位が崩れる混在辞書が出る。実害は稀 |
| A5 | `open` の走査時間: 下の実測は warm cache・release・手元の SSD で 100k キーでも約 32 ms。cold start や HDD の値ではない | Validation / 12-03 | 計測は記録専用でゲートに入れない（Discretion）。実機の値は 12-03 の計測で採る |
| A6 | `README` の「更新の注意」は現行 README に節が無いので新設になる | LEARN-07 | 既存の見出し構成に合わせた位置の調整のみ |
| A7 | Cargo の crate version（0.4.0）の bump と SONAME は触らない。C ABI は不変で、`cinstall` は同名の `libsekka.so.0.4.0` を上書きする | Runtime State | リリース時に利用者が見分けられない。リリース作業の話でフェーズ範囲外（Open Question 4） |

## Open Questions

1. **マスター辞書の逆互換（Pitfall 1）をどこまで守るか**
   - What we know: `#[serde(default)]` で旧マスター辞書は v1.4 で読める。v1.4 のツールで作ったマスター辞書は v1.3 で読めない（`missing field frequency`、実測）。D-196 が明示的に許容しているのはユーザー辞書の片道移行で、マスター辞書は範囲外。
   - What's unclear: マスター辞書の再生成は `convert` 1 コマンドなので影響は小さいが、NixOS ロールバックで旧バイナリに戻ったときに「v1.4 で作り直した master-dict.db」だけが残っていると、変換が静かに落ちる。
   - Recommendation: 既定は案 A（`serde(default)` のみ。README の注意に「v1.4 のツールで作り直した master-dict.db も v1.3 以前では読めない」を併記）。確実にしたければ案 B（`dict_format.rs:295` を私有の書き出し構造体にして `"frequency":0` を出し続ける。ブロブがバイト単位で v1.3 と同一になり、`FORMAT_VERSION` も再生成も本当に不要になる。ただし `frequency` の名が配線上の定数として残る）。plan-phase か discuss で一言確認してよい。
2. **混在辞書の採番基点**
   - What we know: D-195 は「1 から振る」。旧のみの辞書ではこれと `max+1`（max=0）が一致する。
   - What's unclear: ダウングレード→再アップグレードで新旧が混在した場合。
   - Recommendation: `base = 新形式の最大 last_selected`（Pattern 3）。D-195 の通常ケースを変えず、混在の衝突だけを避ける。
3. **`open_with` の形（bool か名前付きか）**
   - Recommendation: CONTEXT の `open_with(migrate: false)` どおり `open_with(path, migrate: bool)` + `open`（= `true`）。呼び出しが `dump` 1 か所なので列挙型は過剰。
4. **crate version の扱い（A7）**
   - Recommendation: このフェーズでは触らない。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo / rustc | 単体テスト・ビルド | ✓ | cargo 1.96.0-nightly (cbb9bb8bd 2026-03-13) | — |
| cargo-c (`cargo cinstall`) | `workflow.build_command`（E2E 前の `.so` 更新） | ✓ | cargo-c 0.10.19（nix store） | — |
| cmake / ctest | 第 2 層 | ✓ | cmake 4.1.2。`ctest --test-dir fcitx5-sekka/build` は 76/76 緑（このセッションで実行） | — |
| pytest / python3 | 第 3 層 | ✓ | pytest 9.0.2、Python 3.13.12。`pytest --collect-only` は 190 件を収集 | — |
| fcitx5 / dbus-daemon | 隔離 E2E | ✓ | fcitx5 5.1.16、dbus 1.16.2 | — |
| sled 0.34.7 ソース | API 確認 | ✓ | `~/.cargo/registry/src/*/sled-0.34.7/` | — |

**ベースライン（実行済み）:** `cd libsekka && cargo test --offline` は libsekka 408 件 + `sekka-dict-tool` 19 件が緑。E2E のフルは未実行（長いため。各プランのゲートで走らせる）。

**Missing dependencies with no fallback:** なし。
**Missing dependencies with fallback:** なし。

**実測（scratch crate、release、warm cache、手元環境。A5）:** キー 1k/10k/100k の user dict に対する `sled::open` / キーのみ走査 / 走査＋`Vec<StoredEntry>` の JSON 解析:
```
n=1000:   sled::open=1.39ms,  key-only scan=0.34ms,  scan+parse=0.31ms
n=10000:  sled::open=3.46ms,  key-only scan=3.00ms,  scan+parse=3.15ms
n=100000: sled::open=12.45ms, key-only scan=32.16ms, scan+parse=31.75ms
```
値の解析を足しても走査時間はほぼ変わらない（ページキャッシュが効いた 2 周目の数字である点に注意）。ユーザー辞書の実規模は千キー台（user_dict.rs:44 の doc）なので問題にならない見込み。12-03 で `#[ignore]` 付きの記録専用テストとして `cargo test --release -- --ignored --nocapture` で採り、SUMMARY に値を書く（ゲートには入れない）。

## Validation Architecture

> `.planning/config.json` に `workflow.nyquist_validation` の記載は無い（`build_command` / `test_command` と `git.branching_strategy` のみ）ので、有効として扱う。

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3 層: `cargo test`（Rust 単体・統合、408+19 件が現状緑）／ `ctest`（GTest、76 件）／ `pytest`（隔離 DBus E2E、190 件収集） |
| Config file | `libsekka/Cargo.toml`、`fcitx5-sekka/CMakeLists.txt`（`-DENABLE_TEST=ON`）、`e2e/pytest.ini`（マーカー `e2e` / `record_only` / `ダンプ` など） |
| Quick run command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test dictionary::user_dict)` |
| Full suite command | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json` の `workflow.test_command` と同一） |
| E2E の前提 | **先に `workflow.build_command` を実行**（`.sekka-prefix` の `libsekka.so` と `sekka.so` を更新。`sekka_addon_fresh` が古ければ失敗させる） |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| LEARN-01 | 赤化×5→石火×1→次の `Sekka` で石火が先頭 | unit（`UserDict`）＋ context ＋ E2E | `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test last_selected)` ／ `(cd libsekka && cargo test mru_)`（context の新規テスト名を `mru_` で始める）／ `(cd e2e && pytest test_mru_learning.py -k 回数ではなく)` | ❌ Wave 0（新規テスト。E2E は新規ファイル） |
| LEARN-02 | 完全一致が常に上、各段は選んだ順、あいまい段は読み横断 | unit（`sort_candidates`、既存の段テストは改名）＋ context（読み横断のレシピ）＋ 既存 E2E | `(cd libsekka && cargo test sort)` ／ `(cd libsekka && cargo test mru_fuzzy)` ／ `(cd e2e && pytest test_candidate_ranking.py)` | ✅ 段のテスト・RANK E2E は既存（改名のみ）／❌ 読み横断の context テストは新規 |
| LEARN-03 | 先頭の語を確定しても記録される | context ＋ E2E | `(cd libsekka && cargo test mru_first_candidate)` ／ `(cd e2e && pytest test_mru_learning.py -k 第1候補)` | ❌ Wave 0 |
| LEARN-04 | 登録＝通常の記録（REG-06〜09） | context（既存 `finish_registration_*` を相対比較へ）＋ unit（再登録で重複なし）＋ 既存 E2E | `(cd libsekka && cargo test finish_registration)` ／ `(cd libsekka && cargo test record_selection)` ／ `(cd e2e && pytest test_word_registration.py)` | ✅ 既存を書き換え（12-02） |
| LEARN-05 | 旧辞書が順位を保って一度だけ移行（冪等・混在・壊れた値・途中で落ちても完了） | unit（`plan_migration` の表駆動＋ `dict.db.insert` で旧 JSON を直接書く統合）＋ E2E 煙テスト | `(cd libsekka && cargo test migrat)` ／ `(cd e2e && pytest test_mru_learning.py -k 旧形式)` | ❌ Wave 0 |
| LEARN-06 | `dump` は移行せず書かず、新旧とも 3 列 | unit（`dump_lines` と生バイトのスナップショット、`format_dump_line`）＋ E2E | `(cd libsekka && cargo test --bin sekka-dict-tool dump)` ／ 同 E2E | ✅ `dump_walks_every_entry_without_writing` は書き直し／❌ 旧形式用は新規 |
| LEARN-07 | 新形式は旧バイナリで読めない旨が README にある | doc grep（日英） | `cd "$(git rev-parse --show-toplevel)" && grep -n "v1.3" libsekka/README.md libsekka/README.en.md`（ダウングレード非対応・バックアップ手順の行が出ること） | ❌ Wave 0（README 追記） |
| LEARN-08 | 仕様文書・README に「頻度」が残らない | doc grep（否定） | `cd "$(git rev-parse --show-toplevel)" && ! grep -nE "選択頻度\|学習頻度\|頻度" specs/001-fcitx5-sekka-impl/spec.md specs/001-fcitx5-sekka-impl/data-model.md libsekka/README.md && ! grep -n "frequency" specs/001-fcitx5-sekka-impl/data-model.md libsekka/README.en.md`（`tasks.md` の完了済みタスク文は履歴なので対象外） | ❌ Wave 0（文書更新） |
| TEST-05 | LEARN-01〜06 が単体と隔離 E2E で固定され 3 層が緑 | 3 層フル | 上の Full suite command（先に `build_command`） | ❌ Wave 0（上記の新規・書き換えの集合） |
| （記録専用）| `open` の走査時間（1k/10k/100k） | `#[ignore]` の単体 | `(cd libsekka && cargo test --release -- --ignored --nocapture open_scan)` | ❌ 12-03。合否に含めない |

### Sampling Rate
- **Per task commit:** `cd "$(git rev-parse --show-toplevel)" && (cd libsekka && cargo test)`（約 2 秒。実測 1.7 秒）
- **Per wave merge / プランの終わり:** `build_command` → Full suite command（D-202）
- **Phase gate:** Full suite が緑のうえで `/gsd-verify-work`。VERIFICATION は `code-review --fix` の後に回す（STATE.md の Blockers/Concerns）

### Wave 0 Gaps
- [ ] `e2e/test_mru_learning.py` — LEARN-01/03/05/06 の隔離 E2E（旧形式 fixture の fixture 関数もこのファイル内）
- [ ] `libsekka/examples/make-legacy-user-dict.rs` — 旧形式ビルダー（E2E fixture 用）
- [ ] `libsekka/src/dictionary/user_dict.rs` の `#[cfg(test)]` — `plan_migration`／冪等／混在／壊れた値／旧ブロブ互換／カウンタの再構成／並行の置換テスト
- [ ] `libsekka/bin/sekka-dict-tool.rs` の `#[cfg(test)]` — 旧形式用の `dump_lines`（生バイトのスナップショット）
- [ ] `libsekka/src/context.rs` の `#[cfg(test)]` — `mru_` 系（LEARN-01 の赤化/石火、LEARN-03、読み横断）
- [ ] Framework install: 不要（全て既存環境に揃っている）

**既存テストの落ち方の予告:** Pitfall 2 の表のテストは 12-02 で必ず直す（直さないとそのプランのゲートが赤になる）。

## Security Domain

> `security_enforcement` は `.planning/config.json` に明示的な `false` が無いので有効として扱う。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | ファイルは利用者自身の `$XDG_DATA_HOME` 配下。sled の排他ロックで同時書き込みを防ぐ（既存） |
| V5 Input Validation | yes | ディスク上の JSON は信頼しない: `serde_json` の `Result` を `?`/skip で扱い panic しない。`as u32` の切り詰めを使わない。壊れた値は消さず `Err`／skip |
| V6 Cryptography | no | — |
| V8 Data Protection | yes | 学習データは利用者の入力履歴。移行・`open` はログ／通知／エラー文に読み・語を出さない（D-199。既存の T-02.1-09 の方針）。`dump` の出力と README のバックアップコピーが履歴を平文で含む点を README／`--help` に残す（既存の dump の注意と同じ） |
| V12 Files | yes | sled ディレクトリ。`apply_batch` は復旧時 all-or-nothing。移行前の自動退避はしない（D-198）ので README で手動コピーを案内 |

### Known Threat Patterns for Rust + sled + serde_json

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 移行でデータを失う／順位を壊す | Tampering / Denial | 1 個の `Batch`（all-or-nothing）、`Self` を返す前、壊れた値は書き込み対象にしない、旧形式 0 件なら何も書かない、README で手動バックアップ |
| ダウングレードで学習が静かに死ぬ | Denial | README に明記（LEARN-07）。マスター辞書側も併記（Pitfall 1） |
| 通し番号の逆行／衝突（並行・再実行） | Tampering | 発番はクロージャの外で 1 回、クロージャ内は `max`、`open` で最大値から再構成、`saturating` |
| `fetch_and_update` が `None` を返してキーを消す | Tampering | 既存の規律: 読めない値は元バイトを `Some` で返す（user_dict.rs:104-111）。新コードでも守る |
| 入力履歴の漏えい（ログ・dump・バックアップ） | Information disclosure | 移行は無音（D-199）、エラー文に内容を出さない、README の注意 |
| 巨大／不正な数値（`frequency: -1`、u32 超過） | Tampering | `Option<u32>` として読んで失敗 → その値は skip（実測で `invalid value: integer -1` を確認） |

## Project Constraints (from CLAUDE.md)

`./CLAUDE.md` は自動生成のひな形で、実質的な指示は無い（Active Technologies 空欄、Code Style は「標準的な慣習に従う」のみ）。`.claude/skills` と `.agents/skills` は存在しない。以下はリポジトリの実際の慣習と、ユーザーの auto-memory に記録された運用上の拘束で、**CLAUDE.md の指示ではないが** planner は同じ権威で扱うとよい:

- libsekka の Rust は**コメント・テスト名・メッセージを英語**で書く（コミット `7e8740c` `refactor(libsekka): write comments, test names and messages in English`、既存ファイルも英語）。E2E の Python は日本語の関数名・docstring で「打鍵列:」を書く。計画文書は日本語。
- verify コマンドは `cd "$(git rev-parse --show-toplevel)"` で始める（直前のフェーズ群の慣習）。
- 隔離 fcitx5 のみを使い、ユーザーの実 fcitx5・実 `~/.local/share/fcitx5/sekka/user-dict.db` を触らない（`e2e/conftest.py` の `isolated_home`）。
- GSD の運用上の注意（auto-memory）: phase は逐次実行（worktree 隔離は降格する）。`record-session` / `begin-phase` / `advance-plan` が実行中フェーズを `completed_phases+1` に誤加算することがあるので executor プロンプトで 0 を確認させる。`phase.complete` が要件を誤って Complete 化することがあるので diff の正当性を見る。VERIFICATION は `code-review --fix` の後。`covered_files` に共有文書（`REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` / `STATE.md`）を入れない。決定カバレッジの除外タグ `[informational]` は `- **D-NN [informational]（…）:**` の位置でしか効かない。
- covered_files の候補（推奨）: `libsekka/src/dictionary/mod.rs`、`libsekka/src/dictionary/user_dict.rs`、`libsekka/src/context.rs`、`libsekka/bin/sekka-dict-tool.rs`、`libsekka/examples/*.rs`、`e2e/test_learning_persistence.py`、`e2e/test_word_registration.py`、`e2e/test_user_dict_default_path.py`、`e2e/test_mru_learning.py`、`libsekka/README.md`、`libsekka/README.en.md`、`specs/001-fcitx5-sekka-impl/spec.md`、`specs/001-fcitx5-sekka-impl/data-model.md`。**入れない:** `libsekka/src/candidate.rs`・`libsekka/src/romaji.rs`・Phase 13 の E2E（D-203）、`e2e/conftest.py`（Phase 13 が fixture を足す可能性があるので、Phase 12 は新規ファイル内に fixture を置いて触らない）、`.planning/intel/constraints.md`（取り込みの派生物。更新しない）。

## 推奨するプランの割り方（ROADMAP 案への修正点つき）

| Plan | 内容 | 要件 | 主な修正点（案からの差分） |
|---|---|---|---|
| 12-01 | 機械的改名（識別子のみ）: `DictEntry.frequency→last_selected`、`with_frequency→with_last_selected`、`Candidate.frequency`、`merge_candidate` の doc、`MockDictionary::add_entry_with_frequency`、`sekka-dict-tool` / `inspect-candidates` の参照。`#[serde(rename = "frequency")]` を**一時的に付けて**書式不変、型は `u32` のまま | — | Pitfall 5。12-01 は `git diff` が純粋な改名で、E2E 無改修で緑 |
| 12-02 | 意味を替える: `rename` を外して `#[serde(default)]`、型を `u64`、`UserDict` の `next_seq`（`open` で最大値から再構成）、`record_selection` を MRU に、`record_registration` の削除（トレイト・`UserDict`・mod.rs のテストを `record_selection` 版へ）、`finish_registration` の呼び先、単体・context テストの書き直し（上の表）、**E2E 3 ファイルの絶対値 assert の書き直し**、並行テストの置換、旧ブロブ互換テスト | LEARN-01/03/04（02 は不変の確認） | Pitfall 3: E2E の assert 書き直しをここに入れる |
| 12-03 | 移行: `StoredEntry`、`plan_migration`、`open_with`、`dump_lines`＋`migrate:false`、旧形式 `dump` の 3 列目 0、`--help`、`examples/make-legacy-user-dict.rs`、移行の単体テスト一式、`open` 走査時間の記録専用計測 | LEARN-05/06 | — |
| 12-04 | 順位のテストと文書: 読み横断の context テスト、`sort_candidates` テストの改名、README 日英（MRU の説明＋更新の注意＝ダウングレード非対応・手動バックアップ・マスター辞書）、spec.md・data-model.md | LEARN-02/07/08 | 12-03 の後（README が移行を書くため） |
| 12-05 | 新規 E2E `e2e/test_mru_learning.py`（LEARN-01/03/05/06）、隔離 fcitx5 での UAT | TEST-05 | 既存 E2E の書き直しは 12-02 に移した |

各プランの終わりに `build_command` → 3 層ゲート（D-202）。実行は逐次。

## Sources

### Primary (HIGH confidence — このセッションで直接読んだ)
- `libsekka/src/dictionary/user_dict.rs`（全体）、`libsekka/src/dictionary/mod.rs`（全体）、`libsekka/src/dictionary/dict_format.rs`（68, 295, 668-673 付近）、`libsekka/src/candidate.rs`（1-270 と grep）、`libsekka/src/context.rs`（60-160, 560-790, 1735-1830, 4885-5090, 5325-5390 と grep）、`libsekka/bin/sekka-dict-tool.rs`（1-330, 400-530, 770-850）、`libsekka/src/capi.rs`（960-1010）、`libsekka/examples/inspect-candidates.rs`
- `fcitx5-sekka/src/sekka.cpp`（665-720）、`fcitx5-sekka/src` と `fcitx5-sekka/test` の `frequency|record_|learn` の grep（0 件）
- `e2e/conftest.py`（375-440, 600-660）、`e2e/test_learning_persistence.py`（全体）、`e2e/test_word_registration.py`（100-166, 1225-1390）、`e2e/test_candidate_ranking.py`（1-60, 130-175）、`e2e/test_user_dict_default_path.py`（30-115）、`e2e/fixtures/*.skk`
- `specs/001-fcitx5-sekka-impl/spec.md`、`data-model.md`（該当箇所）、`libsekka/README.md`、`README.en.md`
- sled 0.34.7 ソース（`~/.cargo/registry/src/*/sled-0.34.7/src/tree.rs:376, 715-740, 798`、`batch.rs:40-52`、`db.rs:34-40`）
- `.planning/research/{SUMMARY,ARCHITECTURE,STACK,PITFALLS}.md`、`.planning/REQUIREMENTS.md`、`.planning/STATE.md`、`.planning/config.json`
- scratch crate（`serde`/`serde_json`/`sled` の挙動、`open` 走査時間、sled ディレクトリの大きさ）— このセッションで実行
- `cargo test --offline`（408+19 緑）、`ctest`（76 緑）、`pytest --collect-only`（190 件）

### Secondary (MEDIUM confidence)
- 本家 Sekka・ddskk・libskk・Mozc の学習方式: `.planning/research/FEATURES.md` と `12-CONTEXT.md` の canonical_refs から引用（再確認していない）

### Tertiary (LOW confidence)
- E2E の MRU での予想値（A1）、読み横断レシピ（A2）、`open` 時間の実機値（A5）

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — 新規依存なし。sled・serde の挙動を実測とソースで確認
- Architecture: HIGH — 現行コードの書き込み・読み出し・記録点を全て読んだ。マイルストーン研究との食い違い（マスター辞書の値ブロブ）を 1 件発見し実測で裏付けた
- Pitfalls: HIGH（Pitfall 1・4・5・7）／MEDIUM（Pitfall 2 の具体値は導出、未実行）

**Research date:** 2026-10-02
**Valid until:** 2026-11-01（コードベースが動く間は行番号が古くなる。実装前に `git diff` で再確認すること）
