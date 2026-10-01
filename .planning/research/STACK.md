# Stack Research

**Domain:** fcitx5 IME アドオン（C++20）＋ Rust 変換エンジン（C ABI） — v1.4「MRU 学習とローマ字規則の補完」
**Researched:** 2026-10-02
**Confidence:** HIGH（sled 0.34.7 のソースを `Cargo.lock` 固定版そのまま `~/.cargo/registry/src/` で読んで確認。`libsekka/src/dictionary/{mod,user_dict}.rs`・`candidate.rs`・`context.rs`・`capi.rs`・`romaji.rs`・`bin/sekka-dict-tool.rs`・`e2e/` を直接読んだ。crates.io API で 2026-10-02 時点の最新版を確認。Context7 はこのセッションに無く、sled のドキュメントは vendored ソースが一次情報）

## 結論

**新しい crate は 1 つも要らない。`Cargo.toml` は無変更。** 既存の sled 0.34.7 / serde 1 / serde_json 1 だけで、(1) 単調増加カウンタ、(2) 値フォーマットの版管理と一度きりの移行、(3) ローマ字規則の追加、がすべて完結する。

| 論点 | 推奨 | 一行の理由 |
|------|------|------------|
| 全体で単調増加する通し番号の保持 | **`UserDict` に `AtomicU64` を持ち、`open` で全エントリの `max(seq)` から初期化する。sled には永続カウンタを持たない** | 真実の源をエントリ自身 1 つに保てる。クラッシュ後に「エントリより小さいカウンタ」が原理的に作れない。追加の書き込み・追加の key・追加の tree が要らない |
| sled `generate_id` | **不採用** | 連続でなく、再起動のたびに +2,000,000 飛ぶ。最初の戻り値が 0 で「未学習」の番兵と衝突する。永続カウンタとエントリの二重管理になる |
| 専用 key ＋ CAS | **不採用** | 学習 1 回に sled 書き込みが 2 回になる。デフォルト tree に置くと `prefix_search("")` / `open` の索引構築 / `sekka-dict-tool dump` に混ざる。別 tree は別 CAS で原子性が切れる |
| 値フォーマットの版管理 | **値の形そのものを版とする（旧 = `"frequency"` キーを持つ、新 = `"seq"` キーを持つ）。別の version key / 別 tree は作らない** | 移行が構造的に冪等になる。クラッシュしても再オープンで続きができる |
| 一度きりの移行 | **`UserDict::open` の中で、全旧エントリを 1 回の `sled::Batch`（`apply_batch`）で書き換え、`flush()` してから戻る** | sled の `apply_batch` は復旧時に all-or-nothing（ソース確認済み）。半端な移行状態が残らない |
| 新 crate | **なし** | 下の「追加しないもの」参照 |

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| sled | **0.34.7**（`Cargo.lock` 固定。crates.io の最新安定版でもある。1.0.0-alpha.124 は alpha で 0.34 と互換性のないオンディスク形式なので載せない） | ユーザー辞書の KVS、`fetch_and_update`（CAS）、`apply_batch`（原子的な一括書き込み）、`flush` | 既存。MRU 化に必要な操作 3 つ（CAS の read-modify-write・原子的な全件書き換え・耐久化）がすべて 0.34.7 に揃っている |
| serde / serde_json | serde 1.0.229 / serde_json 1.0.151（crates.io 最新安定。`Cargo.toml` は `"1"` のまま） | 値の JSON シリアライズ。旧形式を読む専用構造体の `#[serde(default)]` | 既存。`Option` フィールド＋`default` で「旧・新・混在」を 1 つの読み取り用構造体で受けられる。バイナリ形式へ替える理由が無い（下記） |
| `std::sync::atomic::AtomicU64` | std（Rust 2021、新しい MSRV 要件なし） | 通し番号の発番 | ロックフリーで `fetch_add` が単調増加を保証する。`update_entries_atomically` のクロージャ内から呼んでも安全（副作用は番号の消費だけ） |

### Supporting Libraries

追加なし。既存の `tempfile`（dev-dependencies）でテスト用の一時 DB を作る。

| Library / API | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `sled::Tree::apply_batch` + `sled::Batch` | sled 0.34.7 | 旧形式 → 新形式の全件移行 | `open` 内で旧エントリが 1 件でもあったときだけ。1 回の呼び出しで全キーを書く |
| `sled::Tree::fetch_and_update`（既存） | sled 0.34.7 | 1 読みの CAS 更新 | `update_entries_atomically` がすでに使用。**そのまま使う**（下の「CAS との合成」） |
| `sled::Db::flush` | sled 0.34.7 | 移行直後の耐久化 | `apply_batch` の直後に 1 回。以後の通常書き込みは従来どおり（500ms のバックグラウンド flush ＋ `save()`） |

## 1. 通し番号をどう持つか（詳細）

### 1.1 推奨: 記憶上のカウンタ ＋ `open` 時に `max(seq)` で再構成

```text
struct UserDict { ..., next_seq: AtomicU64 }   // 「最後に発番した値」を保持

open():
    db = sled::open(path)
    全エントリを走査（既存の db.iter() ループに相乗り）
      → 読みごとに索引へ insert（既存）
      → 値をパースして max(seq) を取る（新規）
    旧形式が 1 件でもあれば移行（後述）→ max(seq) を更新
    next_seq = AtomicU64::new(max_seq)

次の番号 = next_seq.fetch_add(1, Relaxed) + 1      // 最小値は 1
```

**なぜこれで足りるか**

- 真実の源がエントリの `seq` だけになる。カウンタを別に永続化すると「カウンタとエントリの食い違い」という新しい故障モードを自分で作ることになる。ここでは構造的に起きない。
- クラッシュ・電源断で sled が末尾の書き込みを失っても、残ったエントリの `max(seq)` からカウンタが再開するので、**生き残ったどのエントリより大きい番号**が必ず次に出る。失った書き込みの番号が再利用されても、その書き込み自体が消えているので観測できない。
- 追加の sled 書き込みがゼロ。学習 1 回の I/O は今のまま（CAS 1 回）。D-35「記録の失敗はコミットをブロックしない」にも影響しない。
- 起動時コスト: `open` はすでに `db.iter()` で全 key を走査している（値も読んでいる）。値の JSON パースが増えるだけ。ユーザー辞書はキー千件オーダー（`user_dict.rs` のコメント）で SC-006 に影響しない。**要確認**: 長期利用で 10^4〜10^5 キーになる場合は走査のベンチを 1 本取る（criterion は dev-dependency にある）。
- 値の型は **`u64`**。`u32` でも 40 億回までは持つが、`Candidate`/`DictEntry` の型を替えるのはどのみち全箇所の機械的な書き換えになるので、上限を気にしなくてよい `u64` にする。JSON の数値としても問題ない。

**番号の意味**: `0` = 未学習（マスター辞書由来の候補はすべて 0）。学習済みは 1 以上。`sort_candidates` の「大きいほうが先」比較と、今の `frequency` の比較は同じ向きなので、比較の向きは変わらない。

### 1.2 CAS（`update_entries_atomically`）との合成

既存の `fetch_and_update` クロージャは CAS 競合のたびに**再実行される**。ここで次の規則を守る。

- **`fetch_add` はクロージャの中で呼ぶ**（外で先に取らない）。競合して再実行されたら新しい（より大きい）番号を取り直すので、**同じ読みに対して CAS が成功した順 = 番号の大小順**になる。外で先に取ると、先に番号を取ったスレッドが後から書き込みに成功し、「新しいのに番号が小さい」逆転が起きうる。
- 競合の再実行で番号が捨てられるのは問題ない（連続は不要。MRU に必要なのは大小だけ）。
- クロージャに副作用があってよいかの懸念: 既存の docstring は「`apply` は副作用を持たないこと」と書いている。`AtomicU64::fetch_add` は番号を消費するだけで冪等性は要らないので、**docstring を「番号の消費は許す」と書き換える**。
- 既存の「シリアライズ失敗時は元のバイト列を `Some` で返す（`None` を返すとキーが消える）」「`serialize_error` を毎回リセット」の規律は**そのまま**。新しい分岐を足さない。

**並行性の実態**: sled は `fs2::try_lock_exclusive` でプロセス単位の排他ロックを取る（`config.rs:576-587`、ソース確認済み）ので、同じ DB を開く `UserDict` はプロセス内に 1 つだけ。fcitx5 本体は単一スレッドのイベントループなので、競合は実運用では理論上の話。既存の「8 スレッド × 100 回」の回帰テストを、新しい不変条件（下の「テストへの影響」）に作り替えて守る。

**クラッシュ・耐久性**: 学習（`record_selection`）は即時 `save()` しない（500ms のバックグラウンド flush と `save_dictionaries` 任せ）。単語登録（`finish_registration`）は従来どおり直後に `save()`。MRU 化後もこの二本立ては変えない。クラッシュで末尾が失われても、上のとおりカウンタは再構成されるので、整合性は壊れない。

### 1.3 なぜ `generate_id` ではないか（ソース確認済み）

`sled-0.34.7/src/pagecache/mod.rs:1802-1853`、`:728-737`、`config.rs:239`。

| 性質 | `Db::generate_id` | 推奨（記憶上カウンタ） |
|------|-------------------|------------------------|
| 連続性 | 保証なし（ドキュメントに "Not guaranteed to be contiguous"） | 競合の再実行以外では連続 |
| 再起動後 | 復旧時に `最後に永続化した値 + 2 × idgen_persist_interval(1,000,000)` へ飛ぶ。**再起動のたびに約 200 万ずつ増える**。`u32` なら約 2,100 回の再起動で枯渇する | `max(seq)` から再開。増え方は学習回数だけ |
| 初回の戻り値 | **0**（`fetch_add` の旧値）。「未学習 = 0」の番兵と衝突するので毎回 `+1` が要る | 1 から |
| 永続化 | 100 万回ごとに別ページへ書いて**ブロッキング flush**。エントリとは別の真実の源になる | 追加書き込みなし |
| 利点 | エントリの flush が遅れても「同じ ID を二度出さない」ことが保証される | （上の再構成で、観測できる範囲では同等） |
| 移行との相性 | 移行で割り当てる 1..N と、`generate_id` が返す 200 万台の値が混ざる | 1..N の続きから出せる |

`generate_id` の唯一の利点（永続カウンタの独立性）は、エントリ自身の `max(seq)` で代替でき、そのうえで「カウンタとエントリの食い違い」という余計な故障モードを持たないので、採らない。**ただし**、将来「エントリの外にも番号が要る」設計（例: 削除を許す、tombstone を持つ）に変わるなら、そのとき `generate_id` か専用 key を再検討する。v1.4 の範囲（削除なし、登録語の削除は Out of Scope）では不要。

### 1.4 なぜ専用 key ＋ CAS ではないか

- 学習 1 回が「カウンタ CAS → エントリ CAS」の 2 回の書き込みになる。2 つは別の CAS なので原子的でない（間でクラッシュすれば番号が欠けるだけだが、得るものが無い）。
- デフォルト tree に置くと `open` の索引構築（`db.iter()`）・`prefix_search("")`（`sekka-dict-tool dump` と E2E が使う）・`MemorySymSpellIndex` に番兵 key が混入する。除外処理を 3 か所に足すことになる。
- 別 tree（`open_tree("meta")`）にすると混入は避けられるが、tree をまたぐ原子性は `transaction` が要る。得るものに対して重い。

### 1.5 なぜ時刻（ナノ秒 epoch）ではないか

ユーザー決定 A1 は「通し番号」。補足すると、システム時計は NTP やスリープ復帰で巻き戻りうる・同一ナノ秒の衝突がありうる・テストが時計に依存する。カウンタにはこれらが無い。

## 2. 値フォーマットの版管理と移行（詳細）

### 2.1 現状（`user_dict.rs` を読んで確認）

- key = 読み（UTF-8 のかな文字列）、value = `serde_json::to_vec(&Vec<DictEntry>)`。
- `DictEntry { word: String, annotation: Option<String>, frequency: u32 }` が `#[derive(Serialize, Deserialize)]`。**`#[serde(default)]` も `deny_unknown_fields` も無い**ので、`frequency` は必須フィールド。
- 版を示すものは**どこにも無い**（マーカー key も、値の包みも無い）。
- マスター辞書（`dict_format.rs`）は独自のバイナリ形式で、**`frequency` を持たない**（`grep` で確認。マスター由来の候補は常に 0）。`DictEntry` の JSON シリアライズを使うのはユーザー辞書だけ。つまり移行の影響範囲はユーザー辞書の値フォーマットに限られる。

### 2.2 推奨する新形式

```json
[{"word":"漢字","annotation":null,"seq":42}, ...]
```

- `frequency` を**書かない**（旧形式との判別がフィールドの有無だけでつく）。
- 順序は保存しない（`lookup` / `prefix_search` で `seq` の降順にソート。今の `Reverse(frequency)` ソートを置き換えるだけ）。

**読み取り専用の私有構造体を `user_dict.rs` に置く**（`DictEntry` 自体は公開型なので旧フィールドを混ぜない）:

```rust
// 読み取り専用。旧（frequency）・新（seq）・混在のどれも受ける。
#[derive(Deserialize)]
struct StoredEntry {
    word: String,
    #[serde(default)] annotation: Option<String>,
    #[serde(default)] frequency: Option<u32>, // 旧形式にだけある
    #[serde(default)] seq: Option<u64>,       // 新形式にだけある
}
```

- **`#[serde(alias = "frequency")]` で `seq` に読み替えてはいけない**。旧の頻度 3 を通し番号 3 として読むと、旧データの順位が壊れる（意味が違う値を黙って流用する）。
- 旧エントリの判定は**エントリ単位**: `seq` が無い（= `frequency` があるか、どちらも無い）エントリを旧とする。どちらも無いものは `frequency = 0` として扱う（手編集の保険）。
- 書き込み側は常に `DictEntry`（新形式）をシリアライズする。`DictEntry` のフィールド名は **`frequency` から `seq` 相当（例 `recency`、JSON 名は `seq`）へ改名することを推奨**する。型のうえで「頻度として使う」誤用を、コンパイルエラーで全箇所に出せるため（`with_frequency(1)` のような旧呼び出しが黙って通るのを防ぐ）。機械的な書き換えで済む（下記「統合点」）。

### 2.3 移行の手順（`UserDict::open` 内、`db.iter()` の走査に相乗り）

1. 全エントリを走査して `StoredEntry` へ読む。**パースできない値は黙って飛ばす**（今の `open` が非 UTF-8 キーを飛ばすのと同じ方針。壊れた 1 件で辞書全体の `open` を失敗させない。値は書き換えず、元のバイト列のまま残す）。
2. 既存の新形式エントリから `max_seq` を取る。
3. 旧エントリが 1 件も無ければここで終了（通常の起動はここまで）。
4. 旧エントリを全キー横断で一列に並べ、**`(frequency 昇順, key 昇順, 保存位置の降順)`** でソートして、`max_seq + 1, +2, …` を割り当てる。
   - 読みごとの frequency 降順は保たれる（A5）。同点は旧 `lookup` の安定ソート（保存順が前のものが先頭）と同じ並びになるよう、保存位置の降順で番号を振る。
   - **これは A5 の字面（「読みごと」）より 1 段広い選択**: 読みをまたぐ相対順も frequency の高いものほど新しくなる。理由は、あいまい一致の段では D-145 により読みをまたいで学習順で並ぶため、旧の「頻度の高い方が上」を可能な限り保つのが、移行前後で並びが変わらない最小の驚きになるから。読みごとに独立に 1..k を振る案では、読みをまたぐ順位が key 順という無意味な基準になる。**ロードマップ／discuss 段階でユーザーの確認を取る（Claude の裁量で決めた点）**。
5. 変更された読みだけを `sled::Batch` に積み、**1 回の `apply_batch`** で書く。続けて `db.flush()`。
6. `max_seq` を移行で割り当てた最大値へ更新してから `next_seq` を初期化する。

**クラッシュ安全性（ソース確認済み）**: `apply_batch` は `pin_log` の `RecoveryGuard` で包まれ、「ログに書かれた更新を復旧時に原子的に回復する」（`pagecache/mod.rs:883-889`, `tree.rs:376-396`）。移行バッチの途中でクラッシュしても、再起動時には「全部旧のまま」か「全部新」のどちらかになる。さらに、判定が値の形だけなので、何度 `open` しても冪等（2 回目は手順 3 で終わる）。version key と値の書き換えの間にクラッシュ窓が生まれる設計（別 key のマーカー）より安全。

**混在状態への耐性**: ダウングレード→旧版で学習→再アップグレード、のような経路で旧・新のエントリが混ざっても、手順 4 が「旧エントリだけを既存の `max_seq` の続きに割り当てる」ので壊れない（旧エントリの方が新しい扱いになる点だけは割り切り。この経路は想定外で、データは失われない）。

**移行失敗時**: `apply_batch` / `flush` の失敗は `open` から `Err(DictError::BackendError)` で返す。`sekka_user_dict_new` が NULL を返し、既存の D-64 の 3 種別通知（ユーザー辞書が開けない）に乗る。バッチは原子的なので、辞書は旧形式のまま無傷で残り、次回起動で再試行される。

### 2.4 ダウングレードは非対応

新形式の値を v0.4.0 以前の libsekka が読むと、`frequency` 必須の `DictEntry` のデシリアライズに失敗する（`lookup` が `Err`、`record_selection` が `Err`、キーは消えない）。プロジェクトは 0.x で利用者は事実上 1 人。**README/変更履歴に「v1.4 でユーザー辞書の値形式が変わる。戻す場合は事前に `user-dict.db` ディレクトリをコピーしておく」と 1 行書く**だけにとどめ、前方互換のための二重書き（`frequency` も同時に書く）はしない。やるとしても移行前の `cp -r` 相当のバックアップ 1 回が上限で、v1.4 の範囲では不要。

### 2.5 バイナリ形式（bincode / postcard / rmp）へ替えない理由

- 値の大きさ（読み 1 つにつき数エントリ、数十〜数百バイト）が小さく、JSON のパース・サイズはボトルネックではない。
- 移行と同時に形式まで替えると、旧 JSON の読み取り＋新バイナリの書き込みの 2 経路になり、`sekka-dict-tool dump` や E2E が `sled` の生バイトを見るテスト（壊れた値のテスト `b"not json"`）の書き換えが増える。
- 新 crate が要る。**今回の変更の目的（順序の意味を替える）に対して不釣り合い**。

## 3. 他の層への統合点（スタック視点の確認事項）

新 crate は無いが、型の意味が変わるので、影響箇所を拾っておく（`grep` で確認済み）。

| 箇所 | 変更内容 |
|------|----------|
| `dictionary/mod.rs` | `DictEntry.frequency: u32` → `u64` の通し番号フィールドへ（JSON 名 `seq`）。`with_frequency` も改名。`Dictionary::record_registration` は `record_selection` に**統合**（A3。どちらも「`seq = 次の番号` にする」ので同じ操作）。トレイトに 1 メソッドだけ残すのが素直（`record_registration` の docstring が「将来 MRU 化で置き換えられる」と予告済み） |
| `dictionary/user_dict.rs` | 上の全体。`update_entries_atomically` のクロージャに番号の発番を渡す。`lookup`/`prefix_search` のソートを `Reverse(seq)` へ。`open` に移行と `next_seq` 初期化。2 つの書き込み API の統合 |
| `candidate.rs` | `Candidate.frequency: u32` → `u64`。`sort_candidates` の比較（`b.frequency.cmp(&a.frequency)`、`:155`）は向きが同じなので論理は不変。`merge_candidate` は**すでに「同じ段なら最大を採る」**（`:126-128`）なので、A4 は実質的に意味づけと名前の更新（合算は無い）。テスト内の struct リテラル約 60 か所が機械的な書き換え対象 |
| `context.rs` | `flush_last_commit`（`:595-601`）は `record_selection` を呼ぶだけで変更不要。`finish_registration`（`:769`）は `record_registration` → 統合後の呼び出しへ。登録時の明示 `save()` はそのまま |
| `bin/sekka-dict-tool.rs` | `dump` の 3 列目（`format_dump_line`）が seq になる。**列数は 3 のまま**（E2E が `reading, word, frequency = line.split("\t")` で読む）。`convert` 側の `frequency: 0` 2 か所は改名のみ |
| `e2e/test_learning_persistence.py` / `test_word_registration.py` | `dump` の 3 列目を `int()` で読んで値を比較している箇所は、絶対値（例「頻度 2」）ではなく**相対順（大小）**の断言に直す。通し番号は発番順で決まる値であり、固定値を書くとテストが脆い |
| `capi.rs` / C++ | **変更なし**（`frequency` は C ABI に出ていない。`grep` で確認） |

### テストへの影響（新しい不変条件）

- 「8 スレッド × 100 回で頻度がちょうど 800」→「並行に書いたあと、全エントリの `seq` が一意で、最後の勝者が `max(seq)` と一致する」へ。同じ (読み, 語) を並行に登録しても 1 エントリのまま（REG-06）。
- 新規: 再オープン後の最初の学習が、既存の全 `seq` より大きい番号を得る（クラッシュ後の再構成の代理として、`save()` ののち drop → 再 `open`）。
- 新規: 旧形式の値を `sled` へ直接書き込んでから `UserDict::open`（既存の `dict.db.insert(...)` と同じ手口）。(a) 読みごとに frequency 降順が `seq` 降順になる (b) 2 回目の `open` が何も書かない（冪等）(c) 旧・新の混在 (d) 壊れた値は書き換えずに残る。
- 既存の「壊れた値で `Err`、キーを消さない」テスト 2 本は形式が変わらず通るはず（`b"not json"` はどの形式でもパース失敗）。

## 4. ローマ字規則（B3）— 技術面

**新しい技術は不要**。`romaji.rs` の `build_romaji_rules` の `rule!("入力", "出力")` を足すだけ。確認した点:

- 変換器は `rule_map`（完全一致の HashMap）と、未確定バッファが何かの規則の接頭辞かを調べる `rules.iter().any(starts_with)`（線形走査）でできている。規則を約 40 本足しても 1 キーあたりのコストは無視できる。**索引構造の追加は不要**。
- **2 文字の出力は既存の仕組みでそのまま出せる**（`cha` → `ちゃ` など）。v 行の `う゛`（`う` ＋ 濁点 U+309B）は 2 文字、`va` 等は `う゛ぁ` 等の 3 文字で、同じ。`kana_romaji.rs` の逆表（`("う゛","vu")`、`("う゛ぁ","va")`…`:178-182`）はすでにこの綴りなので**対応が取れている**（SKK-JISYO.L の見出しと一致させるため `ゔ` U+3094 は使わない）。
- 規則を足すと、**`is_strictly_convertible`（D-26）の判定結果も変わりうる**（`kye` などが「厳密に変換可能」になる）。`classify_input_shape` の分岐に影響するので、規則追加後に既存の `cargo test`（特に入力形状の分類テスト）が通ることを確認する。新規則の網羅テスト（本家 `sekka-roman-lib.el` との突き合わせ表）を 1 本足す。
- `wi` → `ゐ` は既に存在（`:338`）。足すのは `yi` → `ゐ`（本家表と同じ）。重複 key を足すと `rule_map` が後勝ちか先勝ちかで静かに食い違うので、**追加前に同じ入力キーの既存規則が無いことを機械的に確認する**（テストで規則表の入力キーの一意性を断言するのが安い）。

## 追加しないもの（What NOT to Use）

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `sled::Db::generate_id` | 不連続・再起動ごとに +200 万・初回が 0 で番兵と衝突・永続カウンタとエントリの二重管理 | `AtomicU64` ＋ `open` 時の `max(seq)` 再構成 |
| 専用 key（`__seq` 等）＋ CAS | 学習ごとに書き込み 2 回。デフォルト tree への混入（索引・`dump`・`prefix_search("")`）。別 tree にすると原子性が切れる | 同上 |
| version key / メタ tree で版を管理 | 「マーカー書き込み」と「値の書き換え」の間にクラッシュ窓。結局、値の形での冪等な判定が要る | 値の形（`frequency` あり = 旧、`seq` あり = 新）で判定 |
| `#[serde(alias = "frequency")]` で `seq` に読み替え | 旧の頻度を通し番号として流用してしまい、移行を飛ばせる錯覚を作る | 私有の `StoredEntry` で旧フィールドを別に読む |
| システム時計（タイムスタンプ）を番号に使う | 時計の巻き戻り・同時刻の衝突・テストの非決定性 | 論理カウンタ |
| sled 1.0.0-alpha.* | alpha・0.34 とオンディスク形式の互換なし。移行ツール前提の話になり、この milestone の範囲外 | sled 0.34.7 のまま |
| bincode / postcard / rmp-serde などの追加 | 形式替えと意味替えを同時にやると移行経路が 2 本になる。値が小さく性能上の動機が無い | serde_json のまま |
| 移行用の別バイナリ / `sekka-dict-tool migrate` サブコマンド | A5 は「一度きりの自動移行」。ユーザーに手順を要求しない。`open` 内で自動・冪等・原子的に済む | `UserDict::open` 内の移行 |
| `once_cell` / `parking_lot` など | `AtomicU64` と `RwLock`（std）で足りる。既存の `RwLock<MemoryRomanIndex>` も std | std のみ |

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| 記憶上 `AtomicU64`、`open` で `max(seq)` から再構成 | `Db::generate_id` | エントリ以外（tombstone・削除ログなど）にも単調な番号を振る設計に変わるとき。あるいは「flush 前にクラッシュしても番号を二度出さない」ことが観測可能な要件になったとき |
| 同上 | 専用 key ＋ CAS（別 tree） | 複数プロセスで同じ辞書を共有する設計に変わるとき（sled はプロセス単位ロックなので現状ありえない。その場合は sled 自体を替える話になる） |
| 値の形で版判定（エントリ単位） | 値を `{"v":2,"entries":[...]}` で包む | 将来 v3 以降の変更が見えていて、判定を「フィールドの有無」では表せなくなったとき。今は YAGNI（`frequency` 有無という 1 つの差だけ） |
| 全キー横断の `(frequency 昇順, key, 位置)` で番号を割り当て | 読みごとに独立に 1..k を振る（A5 の字面どおり） | 移行前後で「読みをまたいだあいまい一致の学習順」の保存を気にしない場合。実装は少し単純だが、読みをまたぐ順が key 順という恣意的なものになる。**ユーザー確認事項** |

## Stack Patterns by Variant

**もし `open` の走査コストが問題になる規模（10^5 キー級）になったら:**
- 通し番号の再構成は `open` 内の既存走査に相乗りしているので、追加の全走査は無い。それでも遅いなら、値のパースを `seq` だけ読む軽量な `Deserialize` に絞る。v1.4 の想定規模（千件オーダー）では不要。

**もし移行後に旧形式のエントリがまた現れる運用が現実になったら（ダウングレード併用）:**
- 混在の取り扱い（2.3 の最後の段落）でデータは失われない。順位だけ割り切り。

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| sled 0.34.7 | Rust 2021（既存） | `apply_batch` / `fetch_and_update` / `flush` は 0.34 系の安定 API。バージョンは `Cargo.lock` 固定のまま |
| sled 0.34.7 | 既存の `user-dict.db`（sled ディレクトリ） | sled 自体のオンディスク形式は不変。変えるのは**値の JSON の形だけ** |
| serde 1 / serde_json 1 | 既存 | `#[serde(default)]` と `Option` の組み合わせのみ。`serde_json` 1.0.151 でも差異なし |
| libsekka v1.4 の値形式 | libsekka ≤ 0.4.0 のユーザー辞書 | **後方互換（旧 → 新）あり（自動移行）／前方互換（新 → 旧）なし** |

## Installation

```bash
# 新規パッケージは無い。libsekka/Cargo.toml は無変更。
cd libsekka && cargo build --release && cargo test
```

## Sources

- sled 0.34.7 ソース（`Cargo.lock` 固定版、`~/.cargo/registry/src/index.crates.io-*/sled-0.34.7/`） — `src/pagecache/mod.rs:1802-1853`（`generate_id_inner`：永続化間隔・初回 0）、`:728-737`（復旧時 +2×interval）、`src/config.rs:239`（`idgen_persist_interval = 1_000_000`）、`:576-587`（`try_lock_exclusive`）、`src/tree.rs:376-396`（`apply_batch`）、`:715-738`（`fetch_and_update`）、`src/pagecache/mod.rs:883-889`（`pin_log` と復旧時の原子性） — **HIGH**（一次情報、使用版そのもの）
- crates.io API（2026-10-02 取得） — sled 最新安定 0.34.7 / 最新 1.0.0-alpha.124、serde 1.0.229、serde_json 1.0.151 — **HIGH**
- 本リポジトリの `libsekka/src/dictionary/{mod,user_dict}.rs`・`candidate.rs`・`context.rs`・`capi.rs`・`romaji.rs`・`kana_romaji.rs`・`bin/sekka-dict-tool.rs`・`e2e/test_learning_persistence.py`・`e2e/test_word_registration.py`・`.planning/PROJECT.md` — **HIGH**
- 設計判断（読みをまたぐ移行順位、`DictEntry` の改名、ダウングレード非対応の割り切り）— **MEDIUM**（推論に基づく推奨。ユーザー確認が要る点は本文に明記）

---
*Stack research for: fcitx5-sekka v1.4（MRU 学習とローマ字規則の補完）*
*Researched: 2026-10-02*
