# Pitfalls Research

**Domain:** 既存の fcitx5 日本語 IME（libsekka + fcitx5-sekka）への機能追加 — milestone v1.4「MRU 学習」と「ローマ字規則の補完」
**Researched:** 2026-10-02
**Confidence:** HIGH（コード直読・本家 `0f73ee9` の実物・sled 0.34.7 のソース・使い捨てプローブでの実測で裏付けた項目が大半）。MEDIUM の項目は本文で明記する。

このドキュメントは v1.4 の2機能を**既存の**コードへ足すときの落とし穴に絞る。決定済みの A1〜A5（MRU）と -ye 拗音ほかの規則リストは再検討しない。決定そのものではなく、**決定を実装に落とすときに踏む穴**と、**決定リストと本家表のあいだに残っている差**を扱う。

**調べ方と確度の区別（出どころ）**
- 「コードで確認」＝ `libsekka/src/{romaji,kana_romaji,candidate,context,conversion}.rs`、`dictionary/{mod,user_dict}.rs`、`bin/sekka-dict-tool.rs`、`e2e/*.py` を直接読んだ。
- 「実測」＝ `libsekka` を path 依存で呼ぶ使い捨てプローブ（リポジトリ無変更、ビルド先はスクラッチパッド）で現行の挙動を出した。新規ルールを足した後の出力は、現行 Rust 実装と同じ結果を再現できることを確かめた同型アルゴリズムの Python 再実装での予測（MEDIUM。実装後に Rust の単体テストで必ず固定すること）。
- 「本家」＝ kiyoka/sekka `0f73ee9` の `emacs/sekka-roman-lib.el` と `emacs/sekka-jisyo.el`（判断材料。準拠は必須ではない）。
- sled の 500ms 周期の自動 flush は**我々が選んだ値ではなく crate の既定値**（`sled-0.34.7/src/config.rs:238`、`flush_every_ms: Some(500)`）。

---

## Critical Pitfalls

### Pitfall 1: 移行の「一度だけ」を外部マーカーに頼り、クラッシュ・再実行で順位が壊れる

**What goes wrong:**
`frequency` の u32 を `seq` として同じフィールドへ再解釈し、「移行済み」を別キーのマーカーで管理する設計にすると、(a) マーカーを `user-dict.db` の既定ツリーに置いた時点で `prefix_search("")`・`open()` の索引構築・`sekka-dict-tool dump`・E2E の3列パーサに「読み」として混ざる（`prefix_search` は UTF-8 でないキーを `Err` で返す: `user_dict.rs:213-215`）、(b) 移行を1キーずつ書くと途中クラッシュでキーごとに新旧が混ざり、マーカーが無いまま再実行すると**移行済みのキーを frequency として再解釈**して通し番号を振り直す。読みごとの順位は保たれるが、移行後に積み上がった読みをまたぐ新しさの関係（D-145 の段内学習順）が黙って消える。

**Why it happens:**
「一度だけ」を「フラグを1つ立てる」と読み替えるため。sled には `Batch` があるが、`Tree::apply_batch` は CAS ではなく盲目の insert で、複数ツリー（既定ツリー＋メタツリー）を原子にするにはトランザクションが要る（`sled-0.34.7/src/tree.rs:376-394`）。

**How to avoid（推奨形。実装の自由度はあるが、ここまで決めておくと下の落とし穴がまとめて消える）:**
- **自己記述の新形式にする。** `DictEntry` に `#[serde(default)] seq: u64` を足し、`frequency` はそのまま残す（Pitfall 3 の理由）。「seq の無いエントリがある」＝未移行、がそのまま状態判定になる。マーカーも別ツリーも要らず、再実行しても何も起きない。
- 移行は `UserDict::open()` の中で、`Self` を返す（＝他スレッドと共有される）**前に**、全キーを走査して**1個の `sled::Batch`** にまとめて `apply_batch` する（クラッシュ時は全か無か。`apply_batch` は blind insert なので、共有後に走らせると並行する `record_selection` の更新を踏み潰す）。`apply_batch` の後に `flush()` を呼ぶ。
- 未移行のキーが1つも無ければ**何も書かない**（起動のたびの書き込み・読み取り専用 FS での新たな失敗モードを作らない）。
- バッチは `insert` のみ。**`remove` を使わない／デコードできない値は触らない**（`update_entries_atomically` が「`None` を返すとキーが消える」教訓で書いた規律と同じ。既存テスト `record_selection_returns_an_error_without_deleting_a_key_holding_a_broken_value` と同じ `b"not json"` を移行にも通すこと）。UTF-8 でないキー・JSON でない値は件数だけ数えて素通しする。
- 全エントリの `seq` の最大値を `open()` で取り、これを通し番号の起点にする（Pitfall 4）。

**Warning signs:**
- 移行用のメタキー／メタツリー／ファイルが設計に出てくる。
- 移行テストが「1回開いて順位が保たれる」だけで、(a) 2回目の `open` でバイト列が1つも変わらない、(b) 一部のキーだけ移行済みの辞書を開いても移行済みキーの `seq` が不変、(c) 壊れた値を含む辞書でも `open` が成功し壊れた値のバイト列が残る、のどれかを検証していない。

**Phase to address:** MRU フェーズ（データモデルと移行を最初のプランに置く。`record_*` を書き換える前に）。

---

### Pitfall 2: 同じフィールド名・同じ型に別の意味を載せ、静かな意味変化が全層に漏れる

**What goes wrong:**
`DictEntry.frequency` と `Candidate.frequency` に通し番号を入れても**コンパイルが通り、既存テストの多くも通る**（`sort_candidates` は「大きいほうが先」しか見ない）。結果、コメント・doc・spec が「頻度」と言い続けるまま意味だけ変わり、次に触る人が `+= 1` や合算を足し戻す。`candidate.rs:150-163` のソート doc、`context.rs:82-111` の merge doc、`dictionary/mod.rs:174-186` の trait doc、`data-model.md:85,108,176,239`、`spec.md:330,454,496,513`（FR-012 の **MUST「選択頻度の高い候補を優先」**）、`libsekka/README.md:38`（と `.en`）がすべて頻度の語で書かれている。

**Why it happens:**
フィールドの意味を変えるのにフィールド名を変えない最小差分が「楽」に見えるため。

**How to avoid:**
- **`Candidate.frequency` は `recency`（または `seq`）へ改名する。** 改名すると `candidate.rs` のテスト内の構造体リテラル 49 箇所と `context.rs` の読み出し箇所がコンパイルエラーで全部列挙され、「意味が変わったことに気づかない箇所」が残らない。改名は**意味を変える変更と別コミット（機械的な改名のみ）**にして、レビューで差分が読めるようにする。
- `DictEntry` は `seq` を足す（Pitfall 1）。`frequency` はレガシー専用と doc に書き、ソートや候補には**使わない**（旧形式の読み込みと下位互換のためだけに残す）。
- spec の MUST 文言（FR-012）を MRU に書き換える。`PROJECT.md` の Constraints にある「KVS辞書形式との互換性」の読みも確認する（ユーザー辞書は元から sled+JSON で本家と形式が違うので実害は無いが、文言を残すと将来誤読される）。
- **A4 の前提を先に確かめる:** 「重複マージで頻度の合算をやめ大きいほうを採る」は、現行コードが**すでに最大値で畳んでいる**（`context.rs:125-129` の `candidate.frequency > existing.frequency`、同ファイル内に頻度の合算は無い。合算があるのは `user_dict.rs:248` の `record_selection` の `+= 1` だけ）。A4 は「新規実装」ではなく「意味づけと doc とテスト名の更新」で、プランに「合算→最大」の変更タスクを立てると、変えるものが無いまま架空の差分を作る。

**Warning signs:**
- PR 差分で `frequency` の語が残っているのに `record_selection` から `+= 1` が消えている。
- doc に「頻度」「frequency」と「通し番号」が同じ段落に混在する。

**Phase to address:** MRU フェーズ（最初の機械的改名プラン＋最後の文書プラン）。

---

### Pitfall 3: ダウングレード（NixOS のロールバック）で学習が静かに死ぬ

**What goes wrong:**
v1.3 の `DictEntry` は `frequency: u32` を**必須**で持つ（`#[serde(default)]` 無し、`dictionary/mod.rs:23-30`）。新形式で `frequency` を消す／改名すると、旧バイナリは**全キーで** `serde_json::from_slice` が `missing field frequency` で失敗する。`lookup` は `Err` を返し、`record_selection` は `Err` を返す（バイト列は保たれる）ので、**データは無傷のまま学習と並べ替えが完全に無効になる**。利用者は NixOS（home-manager）で世代ロールバックが日常的に起き、ユーザー辞書は Nix store の外（`$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）にあるので、ロールバックしても辞書は新形式のまま残る。v1.3 で登録した語は**ユーザー辞書にしか無い取り戻せないデータ**でもある。

**Why it happens:**
前方互換（旧バイナリが新データを読む）を書式の都合で考えないため。serde は未知フィールドを既定で無視する（`DictEntry` に `deny_unknown_fields` は無い）が、必須フィールドの欠落は許さない。

**How to avoid:**
- Pitfall 1 の形（`frequency` を残し `seq` を足す）にすると、旧バイナリは新データを**読める**（未知の `seq` は無視、`frequency` は移行前の値のまま）。順位は移行前の頻度順に戻り、データは失われない。
- 旧バイナリが `record_selection` でそのキーを書き直すと `seq` が落ちるが（serde は未知フィールドを保持しない）、新バイナリが次に開くとそのキーは未移行として Pitfall 1 の手順で再移行され、旧バイナリ側の学習（`frequency` の +1）も順位に反映される。これは**意図した縮退**として doc に書く。
- 回帰ガード: テスト内に **v1.3 の `DictEntry`（word/annotation/frequency）の複製**を置き、新バイナリが書いたバイト列を `Vec<LegacyDictEntry>` で読めることを固定する。`dictionary/mod.rs` の `restoring_from_json`（`{"word":"東京","annotation":"地名","frequency":100}`）は**レガシー形式のフィクスチャとして残す**（移行テストの入力にも使える）。
- 余裕があれば `frequency` も +1 の二重書きにすると、ロールバックで情報が完全に無損失になる（1行。代わりに死んだフィールドの保守が残る）。必須ではない。判断はユーザー。

**Warning signs:**
- 新形式の JSON から `frequency` キーが消えている。
- ダウングレードの検証が計画に無い（「移行は一方通行」と暗黙に決めている）。

**Phase to address:** MRU フェーズ（データモデルのプラン。ここで決めないと後から直せない）。

---

### Pitfall 4: 通し番号カウンタの設計（0 の予約・割当位置・初期化・幅）

**What goes wrong:**
複数のよくある誤りが同じ場所に集まる。
1. **0 の扱い。** マスター辞書の候補とジェネレートされた候補（ひらがな・カタカナ・英字）は `frequency: 0` で「未学習」を表す（`candidate.rs` の各 builder）。カウンタを 0 始まりにすると最初の学習語が未学習と区別できず、D-144/D-146 のテスト（`a_learned_tier_2_candidate_outranks_an_unlearned_tier_1_candidate` など、`frequency: 1` 対 `0`）の前提が崩れる。**1 始まり、0 は未学習の予約値。**
2. **割当を `fetch_and_update` のクロージャ内で行う。** クロージャは CAS 競合のたびに再実行される（`user_dict.rs:122-189` の doc が「副作用を持たせない」と明記している）。クロージャ内でカウンタを進めると、番号が燃えて「最後の `seq` == カウンタ」のような検証が脆くなり、`serialize_error` を毎回リセットする 04-REVIEW WR-01 の規律とも相容れない。**番号は呼び出しごとに1回、クロージャの外で割り当て**、クロージャ内では `entry.seq = max(entry.seq, new_seq)` とする（同じ語への後着の CAS が `seq` を巻き戻さない）。
3. **カウンタを別に永続化する。** 永続カウンタとエントリ書き込みはアトミックに揃わない。クラッシュ後にカウンタだけ進んでいる／戻っている状態が生まれる。**`open()` で全エントリの `seq` の最大値から復元する**（ここで復元元と移行の起点を共通化）。クラッシュで未永続の選択が消えても、番号が再利用されるのは永続化されなかった番号だけなので害が無い。
4. **幅と丸め。** `Candidate.frequency` は `u32`。u64 の `seq` を `as u32` で渡すと無言で切り詰められる。`seq` は **u64 に統一**し、`Candidate` 側も同じ幅にする。`+ 1` は桁あふれしても debug ビルドでしか panic しない（release は wrap）ので、`checked_add`／`saturating_add` を使い、壊れた巨大値（手編集・将来形式）が入っていても `open()` が落ちないようにする（現行 `record_registration` は `saturating_add` を使っている。選択側の `+= 1` は未チェック）。実運用の桁あふれは到達不能（u32 でも 1日1000選択で約1万年）なので、守る対象は**型の切り詰めと壊れた入力**。
5. **壁時計を使わない。** A1 は通し番号（カウンタ）と決めてあるのでそれで正しい。時刻にすると NTP の巻き戻りや同一ミリ秒の書き込みで順序が壊れる。

**How to avoid:** 上記を `UserDict` に `AtomicU64`（`open()` で初期化）として持たせ、`Dictionary` トレイトの `&self` のまま使う。`MockDictionary` 等のテスト用実装には何も要求しない。

**Warning signs:**
- `AtomicU64::fetch_add` が `fetch_and_update` のクロージャ内に見える。
- `seq` の初期値が 0、またはカウンタ用のキー／ツリーが新設されている。
- `as u32` がレビューで見える。

**Phase to address:** MRU フェーズ（データモデル／記録経路のプラン）。

---

### Pitfall 5: 「8スレッド×100回で 800」の CAS 回帰テストが意味を失う

**What goes wrong:**
`user_dict.rs:655-682`（`record_selection`）と `:801-830`（`record_registration`）は、**同じ語を8×100回記録して `frequency == 800`** を期待する。MRU では「同じ語を何度選んでも `seq` はその時点の通し番号」なので 800 にならない。値だけ直すと、このテストが守っていた**「並行記録で更新を取りこぼさない」性質（D-103）の回帰ガードが消える**。`spec.md:458` が書くとおり、この性質は CAS 化前に実測で 800 に対し 204 しか届かない lost update が実在した、**測定された不具合**の再発防止である。

**How to avoid:**
- 取りこぼし検出は「語が消える」ことで観測する。8スレッドが**それぞれ別の語**を同じ読みに100回ずつ記録し、最後に (a) エントリがちょうど8件（lost update ならスレッドの書いた語が欠ける）、(b) `seq` が全て異なる、(c) 全 `seq` ≤ カウンタの現在値、を assert する。
- 同じ語を叩くテストは残してよいが、assert は「エントリがちょうど1件」「`seq` が単調に増えた（最終値 ≥ 最初の呼び出しの値）」に変える。`record_registration` 側も同様（A3 で2経路が1本になるなら**テストも1本に統合**し、両方の呼び口から同じ性質を通す）。
- `Pitfall 4-2` のとおり番号を外で割り当てるなら、クロージャ再実行で結果が揺れないことも同時に保証される。

**Warning signs:**
- 800 を別の数字に書き換えただけの差分。
- テスト名に `exactly_800` が残っているのに `seq` を比べている。

**Phase to address:** MRU フェーズ（記録経路のプラン内。テスト改修を実装と同じプランに置く）。

---

### Pitfall 6: 既存テストの期待値の棚卸し — 壊れるもの、偶然通り続けるもの

**What goes wrong:**
頻度の値を assert しているテストは数が多く、**一部は MRU でも偶然通ってしまい、意味の変わったまま緑で残る**（ゾンビ assert）。

**棚卸し（grep とコード直読。行番号は現行ツリー）:**

| 場所 | 件数 | MRU での挙動 |
|------|------|--------------|
| `user_dict.rs` の `.frequency` を assert するテスト | **10 テスト／17 assert 行**（`:345,354,380,382,384,400,621,646,651,679,723,725,738,758,770,772,825`）。`user_dict.rs` のテスト総数は 25 | 大半が値の意味を変える（加算→通し番号）。書き換え必須 |
| `context.rs` の UserDict 由来の厳密値 | **3 箇所**（`:4984,4986` `finish_registration_puts_the_word_first…` = 3/2、`:5384` = 1） | 壊れる |
| `context.rs` の `>= 1`／`== 0`／リテラル Candidate 融合 | `:4132,4359,4519`（`>= 1`）、`:4453`（`== 0`）、`:2681,2723,2796,2801,2855`（merge の固定値） | 緑のまま。ただし `>= 1` は **seq が 0 始まりでも1以上でも通る弱い assert** なので、0 の予約（Pitfall 4-1）の検出には使えない。テスト名・コメントの「frequency」は直す |
| `context.rs` のフィクスチャ（`with_frequency` / `add_entry_with_frequency`） | `:2138`（10）、`:2670`（7）、`:5074,5578,5657`（1） | 動く。マスター側の値は意味を持たない（マスターは 0 固定のはず）と整理する |
| `candidate.rs` の構造体リテラル `frequency:` | **49 箇所**＋`with_frequency(3)` 1 箇所＋`.frequency` assert 6 箇所 | 改名するとコンパイルで全列挙される（Pitfall 2）。意味は「大きいほうが先」のみで、そのまま通る |
| `dictionary/mod.rs` | `with_frequency(10)` と `restoring_from_json`（100） | **レガシー形式のフィクスチャとして保持**（Pitfall 3） |
| `bin/sekka-dict-tool.rs` | `format_dump_line_…`（`with_frequency(3)`）、usage の文言 | 3列の出力契約（D-101）を保つなら列の中身だけ変わる |
| E2E（`pytest` 189） | **3 テスト**: `test_learning_persistence.py:209-212`（幹事/3 と 感/1）、`test_user_dict_default_path.py:110`（幹事/3）、`test_word_registration.py:1290`（石火/2）。ダンプのパース関数が2つ（`test_learning_persistence.py:148-171`、`test_word_registration.py:167-188`、どちらも `reading, word, int(frequency)` の3列） | **幹事/3 と 石火/2 は偶然通る**（幹事を3回選ぶと `seq` は 1,2,3 で3、石火の再登録は 1,2 で2）。感/1 は4になって落ちる（3回の幹事の後に選ぶので）。「通ったから大丈夫」と見なすと意味の違う assert が残る |
| C++（`ctest` 76） | 0 件（`fcitx5-sekka/` に frequency の参照なし） | 影響なし |

**How to avoid:**
- ゾンビ assert を値の一致でなく**順序・相対関係**の assert に書き直す（「幹事の `seq` ＞ 感の `seq`」ではなく MRU では「最後に選んだ語の `seq` が最大」）。ダンプの3列は維持して E2E のパーサを壊さない。
- テスト名・doc の「frequency」を同じコミットで直す（grep で `frequency` を引いて残りが全部レガシー文脈であることを確認する）。
- 3層ゲート（`test_command`）の件数は変わる想定で、プランに「期待件数の増減」を書いておく。件数が減る側（800 テストの統合など）を黙って受け入れない。

**Phase to address:** MRU フェーズ（各プランが自分の触る assert を同コミットで直す）。

---

### Pitfall 7: D-145 / D-147 の意味が静かに変わる箇所

**What goes wrong:**
段（D-144）は残るが、段の**中**の比較が「カウント」から「読みをまたぐ新しさ」に変わり、現行テストが固定していない挙動が動く。

- **D-145（あいまい一致の段の中の学習順）:** 頻度は読みごとのカウントで、読みをまたぐ比較は事実上恣意的だった。通し番号では**読みをまたいで比較が意味を持つ**ので、あいまい一致の段の先頭は「どの読みの下でも最後に選んだ語」になる。例: `Ato` のあいまい一致で、昔 `もと` の下で5回選んだ 元 より、昨日 `かど` の下で1回選んだ 角 のほうが先に来る。A1/A2 の意図どおりだが、**テストが無い**（既存の D-145 テストは1語だけ学習したケース）。2語を別の読みで学習した順序のテストを足す。
- **移行後の読みをまたぐ順位。** A5 は「読みごとに frequency 降順を保つ」だけを約束し、読みをまたぐ順位は未定義。キー順で番号を振ると、移行直後に D-145 の段内順が**ランダムに見える**。移行は全エントリを (frequency 昇順, キー昇順, 格納 index の降順) で**全体に整列してから** `max_seq+1` 以降を振ると、読みごとの順序が保たれ、読みをまたぐ順序も旧来の「カウントの多い順」に近い形で引き継がれる（Pitfall 8）。
- **D-147（重複マージは同じ段からだけ畳む）:** 構造は変わらず、段が違えば新しさを持ち込まない。ただし `merge_candidate` の「同じ段は最大値」は、マスター（0）とユーザー辞書（seq）の同一表記を畳むときも正しく動く。ここは**変えない**のが正しく、触ると RANK-01 の再発になる（`a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches` が守る）。
- **「すでに先頭なら何もしない」最適化を入れない。** 本家の `sekka-jisyo-kakutei` は順序が変わらなければ保存しない（`sekka-jisyo.el:497-505`）が、我々は `seq` が読みをまたぐ新しさを表すので、**先頭の語を選び直しても `seq` を必ず更新する**。ここを本家どおりにすると D-145 の段内順が古いままになる。
- **再登録（REG-06）。** 本家の `sekka-jisyo-register-word` は登録済みなら nil を返し並べ替えない。A3 は「先頭へ移す」なので再登録でも `seq` を更新する。本家との違いとして doc に残す。

**How to avoid:** 上の4点を、それぞれ名前つきのテスト（あいまい一致2語の読みまたぎ順、先頭の語の再選択で `seq` が増える、再登録で増える、移行後の読みごとの順序＝旧 `lookup` と一致）として固定する。

**Phase to address:** MRU フェーズ（ソート／マージ／移行のプラン）。

---

### Pitfall 8: 移行の整列の向き — 同値の並びが逆転する

**What goes wrong:**
現行の `lookup` は `sort_by_key(Reverse(frequency))`（安定ソート）なので、**同じ頻度の語は格納順の早いものが先**（`user_dict.rs:199,218`）。ユーザー辞書の頻度は 1 が圧倒的に多く（D-40 の疎オーバーレイ＋ +1）、同値は普通に起きる。移行で「頻度の昇順に安定ソートして 1,2,3… を振る」と、同値では格納順の**早い語が小さい `seq` ＝ 古い語**になり、現行の並びが**逆転**する。頻度が全部異なるテストデータでは検出できない。

**How to avoid:**
同値のとき格納 index の**降順**で番号を振る（早い語に大きな `seq`）。テストは必ず**同値を含む**ケース（頻度 1,1,1 の3語、2,2,1 の混在）で「移行前の `lookup` の語の並び == 移行後の `lookup` の語の並び」を、**移行前に実際に `lookup` を呼んで得た並び**と比較する（期待値をテストに手書きしない）。レガシー頻度 0 のエントリ（手編集でしか生まれない）も 1 以上の `seq` を得て学習済み扱いになることを、意図として記述しておく。

**Phase to address:** MRU フェーズ（移行のプラン）。

---

### Pitfall 9: 登録（A3）の統合で REG-07 と索引フックを落とす

**What goes wrong:**
`record_registration` を `record_selection` に統合すると、(a) 索引フック（romaji index／SymSpell index）が `update_entries_atomically` の中に1組だけある設計が崩れる、(b) `finish_registration` が `record_registration` の成功時に `save()` する流れ（`context.rs:769-771`）が選択側にも付いてしまう／逆に登録側で落ちる、(c) トレイトのデフォルト実装（読み取り専用辞書は `ReadOnlyViolation`）と `MockDictionary` が `record_registration` を持たなくなって他のテストがコンパイルエラーになる。

**How to avoid:**
- 経路を1本にするのは `UserDict` の中だけ（`update_entries_atomically` が既にその共有プリミティブ）。トレイトの `record_registration` は**薄い別名として残す**のが差分最小で、トレイトから消すと `context.rs:4146-4180` のモック等が連鎖する。残す場合も doc の「max+1」の記述（`mod.rs:174-186`、`user_dict.rs:259-267`）を直し、テスト名（`…one_above_the_readings_maximum` 等）を変える。
- 登録の明示 `save()` は残す（REG-09、`test_登録した語がSIGKILL後も残る` が決定的に通る根拠）。通常選択の `save()` は従来どおり呼ばない。
- REG-07（登録語が次の変換の第1候補）は「最後に選んだ語が先頭」で自然に満たされるが、**登録の直後に別の語を1回選ぶと登録語は先頭を譲る**。これは A3 の意図どおりの挙動変更（旧: 最大＋1 なので、選択を1回しても登録語が先頭に残りやすかった）。受け入れ条件の文言と E2E の期待に「登録直後の変換で第1候補」を残し、「登録後にずっと先頭」の含意を持ち込まない。
- 索引フックのテスト（`record_registration_adds_the_reading_to_the_roman_and_symspell_indexes`）は統合後も `record_selection` 側から通す。

**Phase to address:** MRU フェーズ（登録統合のプラン。移行のプランの後）。

---

## Moderate Pitfalls

### Pitfall 10: SIGKILL と永続化 — MRU は「直前の選択」を失うと目に見える

**What goes wrong:**
通常の選択は `save()` を呼ばず、sled の自動 flush（既定 500ms、**crate の既定値であり我々の選択ではない**）に任せる。頻度方式では直前の +1 が落ちても第1候補はほとんど変わらなかったが、MRU では**直前に選んだ語が第1候補になる性質そのもの**なので、500ms 以内の SIGKILL で落ちると目に見える。既存の `test_SIGKILL後の学習の残存を記録する` は D-100 により記録専用（合否に使わない）で、これは変わらない。

**How to avoid:**
挙動としては「graceful な終了と登録は残る／SIGKILL 直前の最大約500msは残らない可能性がある」を受け入れ、doc に書く（新しい保証を作らない）。移行バッチは `apply_batch` が原子的で、`flush()` で永続化する。移行直後の SIGKILL は「移行が全部効く」か「全部効かず次回に再移行」のどちらかで、Pitfall 1 の形なら両方が整合する。E2E に移行の SIGKILL を足す必要は無く、**ユニットテストで「バッチを適用していない辞書」と「適用した辞書」の両方を開いて順位が同じ**ことを確かめれば足りる。

**Phase to address:** MRU フェーズ（検証プラン）。

---

### Pitfall 11: `sekka-dict-tool dump` が移行を起こす／3列契約

**What goes wrong:**
`dump` は `UserDict::open` を呼ぶ（`sekka-dict-tool.rs:80`）ので、旧形式の辞書に対して実行すると**書き込み（移行）が起きる**。「読み取りだけの診断コマンド」という前提を破る。さらに出力の3列目は「頻度」と名づけられ、E2E の2つのパーサ（`int(frequency)`）が前提にしている。

**How to avoid:**
(a) 3列は維持し、列名・usage 文言（`sekka-dict-tool.rs:38,57-63`）だけ `seq` に直す。(b) 移行が `dump` でも走ることを usage か doc に1行書くか、移行を行わない読み取り経路を持たせるかをプランで決める（後者は `open` に引数が要り、差分が大きい）。(a) の最小案を推奨。

**Phase to address:** MRU フェーズ（文書／ツールのプラン）。

---

### Pitfall 12: 起動時の走査コスト（SC-006）

**What goes wrong:**
現行の `open()` はキーだけを走査して索引を作る（`user_dict.rs:55-61`）。カウンタ復元と未移行検出のために**全値をデシリアライズ**するようになる。ユーザー辞書は千キー規模の想定（`user_dict.rs:44-47`）なので問題にならないはずだが、登録を多用するとキー数は増える。

**How to avoid:** 走査を `open()` の1周にまとめる（索引構築・カウンタ・未移行検出を同じループで）。千キー規模での `open()` 時間を一度測って記録に残す（合否にはしない。D-87／D-120 の「測って記録に止める」方針）。

**Phase to address:** MRU フェーズ（実装プラン）。

---

### Pitfall 13: 取り違え選択が即座に先頭になる（UX）

**What goes wrong:**
頻度方式では1回の取り違えは習慣の語を動かさなかったが、MRU では次の変換で取り違えた語が先頭になる。決定済みの仕様の帰結で、避ける手段は無い。ただし**学習が走る経路を増やしてはいけない**。学習点は `flush_last_commit` の1箇所のみ（D-34/D-37）で、変換後の BackSpace（D-160/D-161）は学習しない、フォーカス喪失・取消も学習しない（D-174/D-179/D-180）。

**How to avoid:**
MRU 化の差分で `record_selection` の呼び出し元が `flush_last_commit` と `finish_registration` の2つのままであることを grep で確認する（`context.rs:601,769`）。キー挙動の変更を一緒に入れない（このマイルストーンの範囲外）。

**Phase to address:** MRU フェーズ（検証プラン）。

---

### Pitfall 14: spec／README／data-model のドリフト

**What goes wrong:**
`spec.md`（330, 454, 458, 496, 513）、`data-model.md`（85, 108, 176, 239）、`libsekka/README.md:38`・`README.en.md` が「頻度」で書かれている。v1.0〜v1.3 の監査はすでに「文書ドリフト」を tech debt として持ち越している（`PROJECT.md` Backlog）。FR-012 は **MUST** 文なので放置すると仕様と実装の矛盾が正式に残る。

**How to avoid:** 文書の更新を MRU フェーズの**最後のプラン**に明示的に置く。ただし Pitfall 17 のとおり、共有文書を `covered_files` に入れない。

**Phase to address:** MRU フェーズ（最終プラン）。

---

## ローマ字規則（B3）固有の落とし穴

### Pitfall 15: 決定リストの「出力」を取り違える（略記の罠）

**What goes wrong:**
ユーザーの決定リスト（略記）と本家表の**出力**が一致しないものがある。略記のまま実装すると誤った出力を入れる。本家表（`sekka-roman-lib.el`、AZIK 専用キー除く）を正とした場合の対応は次のとおり。

| 入力 | 本家表の出力 | 注意 |
|------|--------------|------|
| `che` `tye` | ちぇ | `cye` は本家に無い（対象外と決定済み） |
| `she` `sye` / `je` `jye` `zye` / `dye` | しぇ / じぇ / ぢぇ | |
| `kye` `gye` `nye` `hye` `bye` `pye` `mye` | きぇ ぎぇ にぇ ひぇ びぇ ぴぇ みぇ | |
| `va` `vi` `vu` `ve` `vo` | う゛ぁ う゛ぃ う゛ う゛ぇ う゛ぉ | `う`+`゛`（U+3046 U+309B）の2文字。`va` 等は3文字出力 |
| `whi` `whe` `who` | うぃ うぇ うぉ | `wha`・`whu` は本家に無い（`whu` は AZIK 除外対象）。`wha` は今までどおり `wは` |
| **`dyi`** | **でぃ**（ぢぃ ではない） | |
| **`thu`** | **てぅ**（`ゅ` ではなく小さい `ぅ`） | |
| **`dhu`** | **でぅ** | |
| **`tyi`** | **ち**（ちぃ ではない。`ti`/`chi`/`ci` と同じ） | 他の主要 IME は ちぃ。**決定リストは出力を書いていない**。本家に揃えるなら ち。要確認 |
| `lya` `lyu` `lyo` / `lwa` | ゃ ゅ ょ / ゎ | `xya` `xyu` `xyo` `xwa` と並ぶ（x 系・l 系の対称性が揃う） |
| `yi` | ゐ | |

**`dyu` は足さない:** 本家では `ぢゅ` 行（`dyu`）と `でぅ` 行（`dyu` `dhu`）の両方に `dyu` が出てくるが、本家のハッシュ構築は**先に登録した値が勝つ**（`sekka--alist-to-roman->kana-hash`: `(unless (gethash r h) …)`）ので `ぢゅ` になる。我々の表は同じ入力の**後勝ち**（`romaji.rs:51-53` の `rule_map.insert`）なので、本家の表をそのまま写すと逆転する。現行 `dyu`→ぢゅ を変えないこと。

**How to avoid:**
- 規則表の追加は**全部をひとつの表（入力→出力）としてプランに書き**、テストも同じ表を使った表駆動で書く（プランの表とテストの表を1つの定数に共有すると食い違わない）。
- 入力の重複を検出する単体テストを足す（`rule_map` は重複を黙って上書きする。現行は 151 規則・重複 0 を実測で確認）。

**Phase to address:** ローマ字フェーズ（最初のプランで表を確定）。

---

### Pitfall 16: 新規の短い規則が「残骸」を拾い直して別の誤出力を作る

**What goes wrong:**
`try_convert` は、規則にも前方一致にも当たらないとき**先頭1文字をそのまま出して残りを再試行する**（`romaji.rs:170-173`）。そこに `yi`→ゐ のような**短い規則**が加わると、「意味の無い残骸」の後ろの `yi` が拾われる。現行の実測は `kyi`→`kyい`、`nyi`→`nyい`、`ayi`→`あyい` だが、`yi` 追加後は `kゐ`、`nゐ`、`あゐ`（Python 再実装での予測）になる。`lyi`・`xyi` も同様に `lゐ`・`xゐ`。いずれも元から誤入力だが、**誤出力が「kyい」から「kゐ」に変わる**（旧字体のかなが紛れる）。拒否する理由は無く、決定済みの規則の自然な帰結なので、テストで固定しておく（意図しない変化として後で報告されないように）。

同じ仕組みの注意点:
- `wha`→`wは`（`whi`/`whe`/`who` だけ入れると `wha` が穴になる。本家も同じ）。`wh` が前方一致の対象になるので、`wh` で止まる（入力途中のバッファに残る）が、変換時は全体を一括処理するので見た目の差は出ない（Sekka は C-j で一括変換する。`context.rs` で `RomajiConverter` を使うのは `romaji_to_kana` だけ）。
- `nye`: 現行の `n`＋`y` の待機（`romaji.rs:128-135`）のおかげで `nya` 行と同じく `nye`→にぇ になる。`kanye`→かにぇ（`n`＋`ye` の読みは取れない。`nya` 行と同じ割り切りで、`nn` を使えば避けられる）。
- 促音: `ttye`→っちぇ、`cche`→っちぇ、`jje`→っじぇ、`vva`→っう゛ぁ、`wwhe`→っうぇ は**汎用の同一子音規則**（`romaji.rs:143-157`）でそのまま動くので、**促音の特例を足さない**。

**How to avoid:** 規則は表だけで足し、`try_convert` と `is_strictly_convertible`（**同じロジックの複製**。`romaji.rs:193-247`）の本体を触らない。本体を触るとこの2箇所の乖離が起きる。やむを得ず触るなら、全規則の入力に対して「`convert(s)` に半角英字が残らない ⇔ `is_strictly_convertible(s)`」を確かめる差分テストを同時に足す。

**Phase to address:** ローマ字フェーズ（表の追加プランと、回帰テストのプラン）。

---

### Pitfall 17: 前方一致の拡大で入力形の分類（Symbol → ひらがな）が変わる

**What goes wrong:**
`is_strictly_convertible` は規則表の前方一致を見るので（`romaji.rs:232-239`）、規則を足すと**小文字だけの入力のうち今まで `Symbol`（分岐6）に分類されていたものが `HiraganaConvertible`（分岐5）に移る**（`conversion.rs:168`、分類は `:149`）。実測: `she`→`sへ`（`strict=false`＝Symbol）が、追加後は `しぇ`（`true`）。つまり `tye`・`che`・`she`・`je`・`va`・`vi`・`whi`・`thu`・`dyi` など、これらの入力は**候補生成の経路が変わる**（記号の完全一致のみ→ひらがな優先順＋あいまい検索）。意図した改善だが、E2E／単体テストに `Symbol` を期待する小文字の入力があれば落ちる（grep では該当無しを確認済み）。英単語を小文字で打つ使い方（`vim`→`う゛ぃm` が第1候補、`video`→`う゛ぃでお`）では第1候補の見た目が変わる。半角英字の候補は残る。

**How to avoid:** `classify_input_shape` の単体テストに新規入力（`che` `she` `tye` `va` など）を `HiraganaConvertible` として足す。回帰ガードとして、**現行の 151 規則すべてで「追加前後の出力が同じ」**を確かめる（旧表のスナップショットとの比較）テストを入れる。

**Phase to address:** ローマ字フェーズ。

---

### Pitfall 18: 「う゛」の合成と逆表の非対称 — v 行がカタカナ候補で「ウ゛」になる

**What goes wrong:**
1. **コードポイント。** 本家表・`kana_romaji.rs`・SKK-JISYO.L（EUC-JP → UTF-8 で `0xA1AB`）はすべて `う`(U+3046)＋`゛`(U+309B、**間隔つき**濁点)の2文字。`ゔ`(U+3094) へ NFC 合成したり結合濁点(U+3099)を使うと、辞書の見出しと一致せず完全一致が**黙って**外れる。`romaji.rs` の出力と `kana_romaji.rs` の表は同じコードポイントで書き、**コードポイントを assert するテスト**を置く（`'\u{3046}','\u{309B}'`）。
2. **カタカナ候補が「ウ゛ァ」になる。** `hiragana_to_katakana`（`candidate.rs:285-296`）は `ぁ`〜`ん`（U+3041〜U+3093）だけを +0x60 するので、`゛`(U+309B) は変換されず、`Vaiorin` のカタカナ候補は `ウ゛ァイオリン`（`ヴァイオリン` ではない）になる。しかも**実辞書は当てにならない**: SKK-JISYO.L（2026-04-11 版を `iconv` で確認）で `う゛` を含む見出しは `ぐるーう゛かん` と `しう゛ぁ` の**2件だけ**で、v 行の実際の価値は辞書ヒットではなくカタカナ候補にある。「う゛（2文字）で出す」と決めた読みはそのままに、**カタカナ候補だけで `ウ゛`→`ヴ`（U+30F4）に合成する**かどうかをプランで決める（合成しないなら v 行は「ひらがな候補でしか役に立たない」ことを受け入れ条件に書く）。合成する場合は `candidate.rs` を触るので Pitfall 21（工程）に影響する。
3. **逆表の死んだエントリ。** `KANA_TO_HEPBURN` の `う゛ぁ`/`う゛ぃ`/`う゛ぇ`/`う゛ぉ`（各3文字）は、`kana_to_hepburn` が**2文字窓**でしか引かない（`kana_romaji.rs:224-243`）ので**一度も当たらない**（`う゛`→`vu` が先に当たり、続く `ぁ` が `a`）。実測: `しう゛ぁ` → `shivua`、`う゛ぁいおりん` → `vuaiorin`（`shiva` / `vaiorin` ではない）。完全一致（かなの見出し）では影響せず、あいまい一致の層（打った生のローマ字と正準ローマ字の JW 比較）でだけ差が出る。ただし v 行が打てるようになるとユーザー辞書の見出しに `う゛` を含む読みが生まれ（登録・学習）、その索引も `vua…` になる。

**How to avoid:** 逆表（`kana_romaji.rs`）は**今回触らない**のが原則（Pitfall 19）。触る場合は「3文字窓を足す」だけにし、`KANA_TO_HEPBURN` の「本家から全件転記、追加・変更・削除なし」という不変条件（ファイル先頭のコメント）を壊さない書き方にする。

**Phase to address:** ローマ字フェーズ（決定を先に取る）。カタカナ側を触るなら MRU フェーズとの調整が要る（Pitfall 21）。

---

### Pitfall 19: 逆表（かな→ローマ字）の非対称は、あいまい検索の層にだけ効く

**What goes wrong:**
順方向の規則（ローマ字→かな）を足しても、逆表（辞書の索引用の正準ヘボン式）は対応して増えない。

- 新規規則の出力かなのうち、**逆表にエントリが無いもの**（`kana_to_hepburn` の実測／再現）: `ぢぇ`（`jie`）、`うぃ`（`ui`）、`うぇ`（`ue`）、`うぉ`、`てぅ`（`teu`）、`でぅ`（`deu`）。逆表にあるもの: `ちぇ` `しぇ` `じぇ` `きぇ` `ぎぇ` `にぇ` `ひぇ` `びぇ` `ぴぇ` `みぇ` `りぇ`、`う゛`、`ゃゅょゎ`、`ゐ`（`wi`）、`てぃ`（`ti`）、`でぃ`（`di`）。
- 打った生のローマ字は**正準でない綴り**（`tye` `sye` `jye` `zye` `dyi` `whe`）のまま JW で索引の正準ローマ字（`che` `she` `je`…）と比べられるので、これらの綴りはあいまい一致で拾いにくい。**完全一致（かなに直した読みで引く）は影響を受けない**。D-82 が既に記録した「訓令式は索引に届かない」と同じ性質で、新規の後退ではない。E2E／単体テストで `tye` 系のあいまいヒットを期待しない。
- 逆表を触ると**マスター辞書の索引（ビルド時に焼き込み、`FORMAT_VERSION=2`）は再生成が必要**になる（旧 `master-dict.db` は古い正準ローマ字のまま、ユーザー辞書は実行時に新しい逆表で索引化されるので、2つの辞書で正準ローマ字が食い違う）。現行の本家由来の転記を守るため、**v1.4 では `kana_romaji.rs` を変更しない**ことを推奨する。

**How to avoid:** 規則追加のプランの受け入れ条件に「逆表は変更しない／変更するなら辞書再生成とバージョン判断を伴う」を書く。上の非対称を**文書化するテスト**（既存の `kani_collision_material_for_d75` の型）を1本足し、将来の変更で意図せず動かさない。

**Phase to address:** ローマ字フェーズ。

---

### Pitfall 20: 大文字規則（Sekka の変換開始）との相互作用

**What goes wrong / 分かったこと:**
- `RomajiConverter::feed` は常に小文字化して処理し（`romaji.rs:65-69`）、大文字の検出は呼び出し側の責任。変換（`romaji_to_kana`）は C-j の時点でバッファ全体を一括で処理する（`context.rs:1276-1282`）。新規規則は**小文字だけ**で書けば大文字入力でも動く（`Che` `Tye` → 先頭だけ大文字＝`KanjiConvert`、読みはちぇ）。
- **okurigana 境界。** 語中の大文字は送り仮名の開始で、`split_okuri`（`conversion.rs:203`）の分割どおりに、語幹と送り仮名を**別々に**かなへ直す（`context.rs:1276-1282`）。規則は境界をまたげない。`SyE` や `TYe` のように語中に大文字が混ざると、`s`+`ye` ではなく語幹 `sy`・送り `e`（またはその類）に割れる。**現行と同じ挙動で後退ではない**が、新規規則を足したことで「打てるはずの綴りが大文字の混入で崩れる」場面が増える。大文字入力のテスト（先頭大文字の `Che`／`Va`、語中大文字の送りあり）を足す。
- **送りありのキー。** `okuri_key_suffix`（`context.rs:58-65`）は送り仮名ローマ字の**先頭の英字**を使う。新規規則の最初の英字は本家の SKK の送り子音の慣習と矛盾しない（`tye` なら `t`）ので、見出し（`かt` など）の作られ方は変わらない。
- **`nn` の癖。** `konnichiha`→`こんいちは`（`nn` が1個の「ん」で消費されて続く `i` が `い`）。`nye` を使うテストデータに `nn` を混ぜると、この既知の挙動が結果を歪める（今回の対象外。踏まない）。

**How to avoid:** 新規規則のテストを「小文字のみ」「先頭大文字」「語中大文字（送りあり）」の3形で書く。`n`＋`ye` の曖昧さは `nya` 行と同じ扱いであることをコメントに残す。

**Phase to address:** ローマ字フェーズ（テストのプラン）。

---

## 決定リストと本家表のあいだに残っている差（再検討ではなく確認事項）

決定リスト（-ye 拗音ほか）は「本家 `0f73ee9` の非 AZIK 表と揃える」が目標なので、**目標に照らしてリストが漏らしている／我々の表が本家と違う**点を示す。判断はユーザー。

| # | 項目 | 本家（非 AZIK） | 我々（現行） | 決定リスト | 備考 |
|---|------|-----------------|--------------|------------|------|
| G1 | `rye`→りぇ | あり | 無し | **無い** | 逆表には `りぇ`→`rye` がある。「-ye 拗音すべて」と書かれているのに `rye` だけ漏れている疑い |
| G2 | `ca` `ci` `cu` `ce` `co` | ちゃ・ち・ちゅ・ちぇ・ちょ（`c` 行を `ち` 行へ） | 無し | 無い | `cye` と同様に意図的な除外なら明記する。`ce`→ちぇ は `che` と近いが意味が違う（本家表の癖） |
| G3 | `wi` `we` | うぃ・うぇ（`whi` `whe` と同じ） | **ゐ・ゑ** | `yi`→ゐ のみ | `whi` を入れると `wi`→ゐ と `whi`→うぃ が並ぶ。SKK-JISYO.L に `うぃ /ゐ/ヰ/`・`うぇ /ゑ/ヱ/` の見出しがあり、`wi`→ゐ（読み `ゐ`）の見出しは確認していない。変更する場合は既存の `wi`/`we` の挙動変更になる |
| G4 | `tyi` の出力 | ち | 無し | 出力未記載 | Pitfall 15 参照 |
| G5 | `xxa` `xxi`… | 小書きかな | 促音規則で `っぁ` 等 | 無い | 低重要 |
| G6 | v 行のカタカナ | （本家は別処理） | `ウ゛ァ` になる | 未記載 | Pitfall 18-2 |

---

## Minor Pitfalls

### Pitfall 21: `covered_files` の指紋が先行フェーズを stale にする（5 milestone 連続の構造問題）

**What goes wrong:**
v1.0〜v1.3 の全 close が `override_closeout`。原因は「先行フェーズの `covered_files` に、後続フェーズが触るファイルが入る」こと（記録済みの壊れ方3）、`VERIFICATION.md` 自身や `NN-VALIDATION.md` を含めること（1・2・4）、検証後の `/gsd-code-review --fix`（5）。v1.4 は2フェーズなので、**後フェーズが触るファイルを先フェーズが入れない**だけで回避できる。

**How to avoid:**
- 2フェーズの変更ファイルの重なりを計画段階で表にする。想定: MRU フェーズ＝`user_dict.rs` `dictionary/mod.rs` `candidate.rs` `context.rs` `sekka-dict-tool.rs` `e2e/test_learning_persistence.py` `test_user_dict_default_path.py` `test_word_registration.py` ＋文書、ローマ字フェーズ＝`romaji.rs`（＋ `conversion.rs` のテスト）。**重なりを作る唯一の候補が `candidate.rs`**（Pitfall 18-2 のカタカナ合成）と、ローマ字側のテストを `context.rs` に足すこと。ローマ字フェーズのテストは `romaji.rs` と `conversion.rs` に閉じ、`context.rs` に足さない。カタカナ合成を採るなら MRU フェーズ**より前**にその1箇所の変更を入れる（先フェーズの `covered_files` に入れない）か、後フェーズへ寄せて先フェーズの `covered_files` から `candidate.rs` を外す。
- `.planning/REQUIREMENTS.md` `ROADMAP.md` `PROJECT.md`、README（日英）、`specs/**` を `covered_files` に入れない。`VERIFICATION.md` 自身・`VALIDATION.md` も入れない。
- 検証（`verification.fingerprint`）は `code-review --fix` の**後**に行う。検証後に review-fix が covered_files を直したら、その事実（時系列）を先に示してから restamp の可否を決める。
- `verification.fingerprint ... --raw` の値を verifier が手で作らないこと。

**Phase to address:** 両フェーズの plan 段階（`covered_files` を宣言する時点）。

---

### Pitfall 22: 要件の書き戻しと進捗カウンタ

**What goes wrong:**
`phase.complete` が複数フェーズにまたがる要件を誤って Complete にする事象が計4回（5回目は正当だった）。`record-session`／`begin-phase`／`advance-plan` が実行中フェーズを `completed_phases+1` にする事象も記録されている。

**How to avoid:** 要件を**フェーズ単位に閉じて**切る（MRU-xx は MRU フェーズ、ROMAJI-xx はローマ字フェーズ。文書更新を別フェーズの要件にしない）。`phase.complete` の前後で `REQUIREMENTS.md` の diff を取り、差分の正当性を判定する（無条件の差し戻しはしない）。executor のプロンプトで `completed_phases` が 0 のままであることを確認させる。

**Phase to address:** 両フェーズ（実行段階）。

---

### Pitfall 23: 議論の出し方（記録済みの規律）

**What goes wrong:**
過去に差し戻された出し方: 前提の出どころを示さない（sled の 500ms は crate の既定値）、操作モデルを打鍵数なしで一括質問する、設定トグルを主案にする。

**How to avoid:** 今回の確認事項（G1〜G6、`tyi` の出力、`ヴ` の合成、移行の整列）は、出どころ（本家／我々の決定／crate 既定値）を先に示し、入力例の打鍵列と結果を表で並べてからテキストで詰める。トグルは作らない（モードレス優先）。

---

## Phase-Specific Warnings

| 作業 | ありがちな落とし穴 | 緩和策 |
|------|---------------------|--------|
| MRU: 改名（機械的） | 意味変更と混ぜて差分が読めない | `Candidate.frequency` → `recency` を別コミットで（Pitfall 2） |
| MRU: データモデル | `frequency` を消して旧バイナリが全キーで失敗／外部マーカーで移行 | `seq` 追加＋`frequency` 残置、自己記述（Pitfall 1・3） |
| MRU: 移行 | 同値の並びが逆転、読みをまたぐ順位が恣意的、壊れた値の削除、起動のたびの書き込み | 全体整列（頻度昇順・キー昇順・index 降順）、`insert` のみ、1 Batch、変更が無ければ書かない（Pitfall 1・7・8） |
| MRU: 記録経路 | カウンタをクロージャ内で進める／0 始まり／`as u32` | クロージャ外で1回割当・`max(existing,new)`・1 始まり・u64（Pitfall 4） |
| MRU: 登録統合 | 索引フックの重複／トレイトからの削除でモックが連鎖／REG-09 の `save()` 脱落 | `UserDict` 内だけ1本化、トレイトは薄い別名で残す（Pitfall 9） |
| MRU: ソート／マージ | 「合算→最大」の架空タスク、先頭再選択の no-op 最適化、段内の意味変化に無テスト | A4 は既に最大（Pitfall 2・7）。読みまたぎ順・再選択・再登録のテストを名前つきで |
| MRU: テスト改修 | 800 の書き換えだけ、ゾンビ assert（幹事/3・石火/2）、`>= 1` の弱い assert | 別語×8スレッドで取りこぼし検出、順序・相対の assert（Pitfall 5・6） |
| MRU: 永続化 | SIGKILL で直前の選択が消えるのが目立つ | 保証を増やさず doc に書く。移行は原子的（Pitfall 10） |
| MRU: ツール／文書 | `dump` が移行を起こす、3列契約の破壊、FR-012 の MUST 文言が頻度のまま | 3列維持・usage に追記、文書は最終プラン（Pitfall 11・14） |
| ローマ字: 表の確定 | 略記の取り違え（`thu`→てぅ、`dyi`→でぃ、`tyi`→ち）、`dyu` の上書き、`rye` の漏れ | 全規則を入力→出力の表にして確認、重複検出テスト（Pitfall 15・G1〜G5） |
| ローマ字: 変換本体 | 規則以外のロジック変更で `try_convert`／`is_strictly_convertible` が乖離 | 表だけで足す。触るなら差分テスト（Pitfall 16） |
| ローマ字: 分類／回帰 | Symbol→ひらがな分類の変更、現行 151 規則の出力変化 | 旧表スナップショットとの全件比較、`classify_input_shape` のテスト追加（Pitfall 17） |
| ローマ字: v 行 | コードポイントの NFC 化、カタカナ候補が「ウ゛」、逆表の死んだエントリ | U+3046 U+309B を assert、`ヴ` 合成の判断、逆表は触らない（Pitfall 18・19） |
| ローマ字: 大文字規則 | 語中大文字で規則が割れる、送りありの境界 | 小文字／先頭大文字／語中大文字の3形でテスト（Pitfall 20） |
| 工程 | `covered_files` の重なり、`code-review --fix` の後の stale、要件の書き戻し | 変更ファイル表を plan 段階で作る、検証は review-fix 後（Pitfall 21・22） |

**Research flags（深掘りが要るフェーズ）:**
- MRU フェーズ: **要**。移行の整列と `seq` の起点・クラッシュ時の整合は設計メモ（plan の実装メモ）で先に固める。実装自体は標準的（sled の `Batch`／`fetch_and_update` は既存パターン）。
- ローマ字フェーズ: 表の確定（G1〜G6）は**議論が要る**（ユーザー確認）。実装は表の追加のみで標準的。

---

## 確認の方法（実測した主な事実）

- 現行挙動（使い捨てプローブ、リポジトリ無変更）: `kyi`→`kyい`、`nyi`→`nyい`、`wha`→`wは`、`whi`→`wひ`、`tye`→`tyえ`、`she`→`sへ`、`va`→`vあ`、`thu`→`tふ`、`dyu`→`ぢゅ`、`shiva`→`しvあ`、`konnichiha`→`こんいちは`（`strict` は `dyu` と `konnichiha` が true、他は false）。`kana_to_hepburn`: `しう゛ぁ`→`shivua`、`う゛ぁいおりん`→`vuaiorin`、`ぢぇ`→`jie`、`うぇ`→`ue`。
- `KANA_TO_HEPBURN` は139エントリ（1文字82・2文字53・3文字4）。3文字のものは `う゛ぁ`/`う゛ぃ`/`う゛ぇ`/`う゛ぉ` で、2文字窓の検索では当たらない。
- 現行 `romaji.rs` は151規則・重複なし。
- SKK-JISYO.L（nixpkgs の `skk-jisyo-l` 2026-04-11 を EUC-JP→UTF-8 変換）で `う゛` を含む見出しは2件、`ゔ`(U+3094) を含む見出しは0件、`゛` は U+309B のみ。`ちぇ` を含む見出し7件、`しぇ` 6件、`じぇ` 7件、`うぃ` 4件、`うぇ` 10件、`うぉ` 1件。
- sled 0.34.7: `flush_every_ms` 既定 500、`apply_batch` はクラッシュ時に原子的に回復され（`seal_batch`）、CAS ではなく blind insert、`db.iter()` は既定ツリーのみ。

## Sources

- `libsekka/src/romaji.rs`、`kana_romaji.rs`、`candidate.rs`、`context.rs`、`conversion.rs`、`dictionary/mod.rs`、`dictionary/user_dict.rs`、`bin/sekka-dict-tool.rs`（HIGH、コード直読）
- `e2e/test_learning_persistence.py`、`test_user_dict_default_path.py`、`test_word_registration.py`（HIGH）
- `.planning/PROJECT.md`、`.planning/todos/pending/2026-09-28-switch-learning-to-mru.md`、`2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che.md`（HIGH）
- kiyoka/sekka `0f73ee9`: `emacs/sekka-roman-lib.el`（非 AZIK 表とハッシュ構築の先勝ち）、`emacs/sekka-jisyo.el:479-509,595-615`（HIGH、実物）
- sled 0.34.7 ソース: `src/config.rs`（`flush_every_ms`）、`src/tree.rs`（`apply_batch`）、`src/db.rs`（`open_tree`）（HIGH、ローカルのレジストリ）
- SKK-JISYO.L（nixpkgs）の見出し統計（MEDIUM。プロジェクトが固定する版とは別の snapshot の可能性）
- 使い捨てプローブと Python 再実装による挙動予測（現行挙動は HIGH、新規規則後の出力は MEDIUM）
- 記録済みのプロジェクト知見: covered_digest の壊れ方、`phase.complete` の要件書き戻し、前提の出どころを示す規律、モードレス優先（メモリ）
