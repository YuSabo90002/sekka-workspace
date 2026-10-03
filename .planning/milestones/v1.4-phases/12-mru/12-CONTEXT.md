# Phase 12: MRU 学習 - Context

**Gathered:** 2026-10-02
**Status:** Ready for planning

<domain>
## Phase Boundary

候補の学習を「選んだ回数（frequency）」から「最後に選んだ順（MRU）」へ替える。確定のたびに全体で単調増加する通し番号を記録し、段（完全一致／あいまい一致、D-144）の中を通し番号の降順で並べる。単語登録（Ctrl-R）は通常の確定と同じ記録に統合する。v1.3 以前のユーザー辞書は、各読みの順位を保ったまま `open` 時に一度だけ新形式へ移行する。仕様文書と README の学習の説明を MRU に直し、主要な流れをユニットテストと隔離 fcitx5 の E2E で固定する。

対象の要件: LEARN-01〜LEARN-08、TEST-05。ローマ字規則（ROMA-*、ヴ合成）は Phase 13。学習の単位（読み → 語）は変えない（RANK-F1 は持ち越し）。

</domain>

<decisions>
## Implementation Decisions

milestone 開始時の決定 A1〜A5（`PROJECT.md` Current Milestone）と R6・R7（`REQUIREMENTS.md`）を、このフェーズの実装決定として D 番号で引き直した（D-190〜D-197）。今回の discuss で新たに決めたのは D-198・D-199。

### 通し番号と並べ方（LEARN-01〜03）
- **D-190（通し番号の記録。A1）:** `frequency` の代わりに、確定のたびに全体で単調増加する通し番号を `last_selected: u64` として（読み, 語）のエントリに書く。通し番号は `UserDict` が `AtomicU64` で持ち、`open` 時に全エントリの最大値から再構成する（永続カウンタ・専用キー・別 tree・sled の `generate_id`・時刻採番は使わない）。1 始まりで、0 は「未学習」を表す。発番はクロージャの外で 1 回だけ行い、`fetch_and_update` のクロージャの中は `max(旧, seq)` にする（クロージャを副作用なしとする既存規約を保つ）。`as u32` の切り詰めは禁止。JSON のキーは旧 `frequency` と衝突させない。
- **D-191（並べ方。A2 / LEARN-02）:** `sort_candidates` の比較順を `group_rank → 段 → last_selected 降順 → tier → score` にする（D-144〜D-146 の frequency の位置を置き換えるだけ）。完全一致の段は学習の有無にかかわらず常にあいまい一致の段より上。あいまい一致の段では、読みの違う語どうしも最後に選んだ順に並ぶ（D-145 を MRU で表す）。`UserDict::lookup` / `prefix_search` の並びも `last_selected` 降順にする。
- **D-192（第1候補の確定も記録する。LEARN-03）:** すでに第1候補の語をそのまま確定した場合も通し番号を新しく振る。記録点は v1.0 の D-34/D-37 どおり `SekkaContext::flush_last_commit` の1か所のまま。
- **D-193（重複マージ。A4）:** `merge_candidate` は現行ですでに同じ段の最大値を採っているので、ロジックは変えない。改名・doc・テスト名の更新と、D-147 の3分岐（段を跨いだ値を持ち越さない）と `learn_pair` の先勝ちが不変であることの確認に留める。

### 単語登録の統合（LEARN-04）
- **D-194（登録は通常の確定と同じ記録。A3）:** `finish_registration` は `record_selection` を呼ぶ。`Dictionary::record_registration`（D-182 の「最大＋1」）はトレイト・`UserDict`・`MockDictionary` から削除し、別名も残さない。登録直後の明示 `save()`（REG-09、SIGKILL 後も残る）は残す。学習の出口は `flush_last_commit` と `finish_registration` の2か所のまま。REG-06〜09（重複なし・次の変換で第1候補・あいまい一致でも出る・再起動後も残る）がそのまま成り立つこと。

### 移行と新形式（LEARN-05〜07）
- **D-195（一度きりの移行。A5 / R7 / LEARN-05）:** `UserDict::open` の中で、`Self` を返す前に1回の `sled::Batch` で移行する。新旧は値の形で判別する（`frequency` を持ち `last_selected` を持たない要素がある → 旧形式）。外部マーカーや version キーは使わない。採番は全キーの旧エントリをまとめて frequency 昇順に並べて 1 から振る（読みをまたぐ順も保つ）。同じ読みで同じ頻度のときは保存位置の降順を守る（旧 `lookup` の並びと逆転させない）。frequency 0 のエントリにも 1 以上を振る（オーバーレイにある以上は学習済み）。JSON として読めない値は飛ばし、消さない。旧形式のエントリが1件も無ければ何も書かない（起動のたびの書き込み・読み取り専用 FS での新しい失敗を作らない）。何度起動しても結果は同じで、Batch の途中で落ちても次の `open` で完了する。 — **Reversibility:** one-way — 移行後の辞書から旧 frequency は復元できず、v1.3 以前のバイナリは新形式を読めない（D-196）。
- **D-196（新形式は旧 `frequency` を残さない。R6 (a) / LEARN-07）:** 移行後のエントリは `last_selected` だけを持ち、`frequency` を素通しでも二重書きでも残さない。ダウングレード（NixOS の世代ロールバックで v1.3 以前に戻す）は非対応で、旧バイナリでは学習と並べ替えが効かなくなる。このことを README（日英）に書く。 — **Reversibility:** one-way — ユーザー辞書は Nix store の外にあり、ロールバックしても新形式のまま残る。
- **D-204（マスター辞書の逆互換も非対応。plan-phase で決定、2026-10-02）:** `DictEntry` はマスター辞書の値ブロブとも共有されている（`dict_format.rs:295`、12-RESEARCH Pitfall 1）。改名後の `last_selected` に `#[serde(default)]` を付け、既存の master-dict.db を再生成なし・`FORMAT_VERSION` 据え置きで読めるようにする。v1.4 の `sekka-dict-tool` で作り直した master-dict.db を v1.3 以前が読めないこと（案 B の「書き出しを v1.3 とバイト同一に保つ」は不採用）は、D-196 の注意と並べて README（日英）に書く。 — **Reversibility:** one-way — 作り直したマスター辞書は旧バイナリで読めない。
- **D-197（`dump` は移行しない。LEARN-06）:** `sekka-dict-tool dump` は移行しない入口（研究案の `open_with(migrate: false)` 相当）で開き、辞書を書き換えない。新形式・旧形式のどちらでも3列のタブ区切り（読み, 語, 3列目）を出す（D-101 の3列契約）。

### 退避と知らせ方（今回の discuss）
- **D-198（移行前に旧辞書を退避しない）:** 移行の前に `user-dict.db` のコピー（例 `user-dict.db.v1.3-backup`）を自動で作ることはしない。代わりに README（日英）の更新の注意に、v1.4 へ更新する前に `user-dict.db` を手でコピーしておくこと、コピーが無いまま旧バイナリへ戻すと学習と登録語が使えなくなることを書く。手元の `~/.local/share/fcitx5/sekka/master-dict.db.v0-backup` はコードではなく手で作ったもので、自動退避の前例ではない。
- **D-199（移行は何も知らせない）:** 移行が成功したときは、ログにも通知にも何も出さない（モードレス・静かに動く）。C ABI と C++（`fcitx5-sekka/src`）は変えない。移行の書き込みが失敗した場合の扱いは下の Claude's Discretion。

### 文書と検証（LEARN-08 / TEST-05）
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### フェーズの範囲と要件
- `.planning/ROADMAP.md` §Phase 12 — ゴール・成功基準5点・研究からの引き継ぎ・プラン案
- `.planning/REQUIREMENTS.md` §MRU 学習（LEARN）・§検証（TEST-05）・Future Requirements・Out of Scope
- `.planning/PROJECT.md` §Current Milestone — 決定 A1〜A5 の原文
- `.planning/STATE.md` §Blockers/Concerns の v1.4 項目 — covered_files の境界、`phase.complete` の要件誤書き戻し、`completed_phases` の誤加算

### 研究（v1.4）
- `.planning/research/SUMMARY.md` — 研究間の食い違いと推奨（カウンタ・`fetch_add` の位置・フィールド名・`dump`）
- `.planning/research/ARCHITECTURE.md` — `frequency` の全参照、移行の判別と失敗時の方針
- `.planning/research/PITFALLS.md` — Pitfall 1〜5（移行・改名・カウンタ・同頻度の採番順・テストの棚卸し）
- `.planning/research/STACK.md` — sled 0.34.7 の `apply_batch` / `fetch_and_update` / `flush` の確認、`generate_id` 不採用の理由
- `.planning/research/FEATURES.md` — 本家・ddskk・libskk・Mozc の学習方式

### 既存の決定（このフェーズで置き換え・維持するもの）
- `.planning/milestones/v1.2-phases/08-candidate-ranking/08-CONTEXT.md` — D-144〜D-147（段・同段マージ）。比較順の frequency を `last_selected` に置き換え、段は維持
- `.planning/milestones/v1.3-phases/10-word-registration/10-CONTEXT.md` — D-182（登録は最大＋1）。D-194 で通常の記録へ統合
- `.planning/milestones/v1.0-phases/01.4-learning-wiring/01.4-CONTEXT.md` — D-34/D-35/D-37/D-40（記録点・記録失敗は確定を止めない・疎オーバーレイ）
- `.planning/todos/pending/2026-09-28-switch-learning-to-mru.md` — 元の todo

### 更新する文書
- `specs/001-fcitx5-sekka-impl/spec.md` FR-012（453行付近）
- `specs/001-fcitx5-sekka-impl/data-model.md` — 85・87・108・176・239行付近の frequency の記述
- `libsekka/README.md`（38行付近）・`libsekka/README.en.md`

### 外部ソース（リポジトリ外）
- kiyoka/sekka `0f73ee9` `emacs/sekka-jisyo.el:479-509`（`sekka-jisyo-kakutei`: 確定した語を候補列の先頭へ移す）・`:600-612`（登録も先頭へ挿入）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `UserDict::update_entries_atomically`（`libsekka/src/dictionary/user_dict.rs:122`）: CAS（`fetch_and_update`）と索引フック（roman / SymSpell）を1か所に集約済み（Phase 10/10-01）。統合後の `record_selection` もこれを通す
- `UserDict::open`（`user_dict.rs:49`）: すでに全キーを1回走査して索引を作っている。最大値の再構成と旧形式の検出はこの走査に相乗りできる
- `match_stage`（`libsekka/src/candidate.rs:124`）と `sort_candidates`（`candidate.rs:150`）: 段の判定と比較順。frequency の位置を置き換えるだけ
- `format_dump_line` / `dump`（`libsekka/bin/sekka-dict-tool.rs:62` / `:79`）: 3列契約（D-101）

### Established Patterns
- 記録失敗は確定を止めない（D-35、`let _ =`）。`flush_last_commit`（`libsekka/src/context.rs:589`）が通常の確定の唯一の記録点
- `finish_registration`（`context.rs:738`）は記録の成功時に `save()` する（`context.rs:769-770`）
- 壊れた値は消さずに `Err` を返す（`record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value`）。非 UTF-8 キーは `open` を失敗させずに飛ばす
- 読み取り専用辞書のトレイト既定実装は `ReadOnlyViolation`（`libsekka/src/dictionary/mod.rs:167`/`:183`）。`record_registration` の削除でこの既定実装とテスト（`mod.rs:295`）も消える
- `DictEntry.frequency` はマスター辞書の生成（`sekka-dict-tool.rs:146,152` で 0）とも共有している

### Integration Points
- C ABI（`libsekka/src/capi.rs`）と C++（`fcitx5-sekka/src`）は `frequency` を参照しない。`sekka_user_dict_new`（`capi.rs:979`、C++ 側 `sekka.cpp:686`）が `open` の失敗を null で返し、既存の通知経路に乗る
- E2E で frequency/頻度に依存するもの: `e2e/test_learning_persistence.py`、`e2e/test_word_registration.py`、`e2e/test_candidate_ranking.py`。「幹事」「石火」を使うもの: 上記に加え `test_alt_passthrough.py`・`test_config_dictionary_path.py`・`test_user_dict_default_path.py`
- `libsekka/examples/inspect-candidates.rs` も `dump` 系の参照を持つ

</code_context>

<specifics>
## Specific Ideas

- LEARN-01 の基準の例: 赤化を5回選んだあと石火を1回選ぶと、次の `Sekka` で石火が先頭
- 取り違えて1回選ぶと先頭が入れ替わることは A1 の帰結として受け入れ済み（研究の未決 #11）
- ユーザーの実ユーザー辞書（`~/.local/share/fcitx5/sekka/user-dict.db`、520KB）は v1.4 を入れた最初の起動で移行される。退避は README の手順に委ねる（D-198）

</specifics>

<deferred>
## Deferred Ideas

- 移行前の自動退避（D-198 で不採用）・移行のログ／デスクトップ通知（D-199 で不採用）
- LEARN-F1: 学習エントリ数の上限（LRU）、学習のオン／オフ
- 頻度と新しさの混合スコア（A1 で純粋な MRU に決定、Out of Scope）

### Reviewed Todos (not folded)
- `2026-09-27-decide-learning-unit-for-retyped-misspelling.md` — RANK-F1。学習の単位を変える話で v1.4 の対象外
- `2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md` — Phase 13
- `2026-09-27-claude-code-chat-loses-commit-before-forwarded-key.md` — v1.4 の対象外（PROJECT.md Key context）
- `2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` — tooling。フェーズの範囲外

</deferred>

---

*Phase: 12-MRU 学習*
*Context gathered: 2026-10-02*
