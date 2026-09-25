# Phase 4: ユーザー辞書・学習機能検証 - Context

**Gathered:** 2026-09-26
**Status:** Ready for planning

<domain>
## Phase Boundary

ユーザーが選択した変換候補の頻度が学習され、**fcitx5 を再起動しても優先候補として表示され続ける**
ことを隔離 fcitx5 の実機で検証する（FR-012 / FR-013）。あわせて、検証に必要な実装の穴
——`sekka_context_save_dictionaries()` のスタブ（`libsekka/src/capi.rs:887`）——に実効を与え、
保存タイミングを自分の制御下に置く。

**このフェーズの性格:** 検証フェーズである。学習の**記録配線**は Phase 01.4 で完了済み
（`record_selection` が `flush_last_commit` から呼ばれる。D-34）。ここで作るのは「永続化を
ゼロから」ではなく「明示的なタイミング制御」と「実機での確認」である（D-42 の読み替え）。

**スコープ外（変えない）:**

- 設定APIのスタブ（`sekka_context_set_trigger_key()` / `sekka_context_set_fuzzy_threshold()`）
  — Phase 5
- 辞書エラー・保存失敗の**ユーザーへの通知**（notifications アドオン経由）— FR-009 / Phase 5（D-65）
- RSS 20MB 制約の解釈確定 — Phase 5（pending todo あり）
- 本家の MRU 丸ごと上書き方式への統一 — D-40 で疎オーバーレイ維持と決定済み
- 候補の構成・並び・`group_rank` の規則そのもの（D-07 / D-24 / D-96 は温存）

</domain>

<decisions>
## Implementation Decisions

決定番号は Phase 03.1 の D-97 から継続する（D-98 以降）。

### 保存タイミング（決定を実測に後置する）

- **D-98（保存タイミングは実測を見てから決める）:** Phase 4 の最初の作業は
  「**現状のまま** fcitx5 を再起動して学習が残るか」を隔離環境で実測することである。
  その結果を見てから、明示保存の形を次の3案から選ぶ:

  | 案 | 内容 | 得られる保証 |
  |---|---|---|
  | ① 本家準拠 | `flush_last_commit` の `record_selection` 直後に `db.flush()` | 確定した瞬間にディスクにある。SIGKILL でも直前の確定は残る |
  | ② `save()` フックのみ | `SekkaEngine::save()` を override（fcitx5 終了時＋idle save timer） | graceful な終了では残る |
  | ③ ハイブリッド | 日常は sled の既定フラッシュに任せ、`save()` override ＋ 辞書リロード直前に明示 flush | ②＋辞書差し替え時の取りこぼし防止 |

  — **Reversibility:** reversible — 呼び出し点の追加・削除で済む

  **この決定に至った前提（計画時に前提ごと検証すること）:**

  - `UserDict::open` は `sled::open(&path)` をカスタム `Config` なしで呼んでいる
    （`libsekka/src/dictionary/user_dict.rs:44`）。したがって sled 0.34.7 の既定値
    `flush_every_ms: Some(500)`（`sled-0.34.7/src/config.rs:238`）と、`TreeInner` の
    `Drop` 時の同期フラッシュ（`sled-0.34.7/src/tree.rs:98-111`）が効く
  - **これはソースを読んだだけの推定で、実機では一度も確かめていない。** 未確認なのは
    (a) fcitx5 のアドオン unload 経路が `~SekkaEngine()` → `closeDictionaries()` →
    sled の Drop フラッシュまで本当に通るか、(b) SIGKILL では直近500ms が失われること
  - **(a) の具体的な疑い点:** `SekkaEngine::~SekkaEngine()` は `closeDictionaries()` を
    呼ぶだけ（`fcitx5-sekka/src/sekka.cpp:182`）。しかし `SekkaState` が保持する
    `SekkaContextFfi*` の中の `Vec<Arc<dyn Dictionary>>` も同じ `UserDict` を握っている
    （`context.rs:203`）。`sekka_free_dictionary` が参照カウントを1つ落としても、状態側が
    残っていれば `sled::Db` は Drop されず、**フラッシュは走らない**。破棄の順序に依存する
  - 「500ms」は我々が選んだ値ではなく、sled の既定値が入ってきているだけである
  - 本家は暗黙の保存機構を持たないため確定ごとに書いている。本家の**結論**をそのまま移すか、
    本家の**目的**（確定した学習を失わない）を我々のスタックで満たすかで答えが割れる

### 再起動検証の形と合否ライン

- **D-99（自動E2E を本体とし、実GUI UAT を1回加える）:** pytest の E2E
  （`test_command` の3層目、既に自動ゲートに載っている）に再起動テストを書く。加えて実 Wayland
  の候補ウィンドウで「本当に上位に出る」ことを目で見る UAT を1回行う。Phase 3 と同じ構成。
  — **Reversibility:** reversible

  **必要な前提工事:** `e2e/conftest.py:785` の
  `assert not called, "sekka_session_factory は1テストにつき1回しか呼べません"` を開ける。
  隔離 HOME とプロファイルを共有するための制限で、**同一 HOME で2回起動する再起動テストは
  現状書けない**。`fcitx5_launcher`（`conftest.py:603`）自体は複数回呼べる構造になっており、
  teardown も `ExitStack.callback` で積まれるので、制限は `sekka_session_factory` 側にしかない。

- **D-100（graceful は合否、SIGKILL は記録のみ）:** 合否に含めるのは
  `fcitx5 -r`（`--replace`。ROADMAP SC3 が名指ししている形）と SIGTERM→終了待ち→再起動
  （`_terminate_process`、`conftest.py:127` が既にやっている形）の2つ。SIGKILL は別テストで
  「どこまで残るか」を記録するだけで合否には含めない。Phase 3 が RSS で採った D-87 と同じ扱い。
  — **Reversibility:** reversible

  **この線引きの理由:** SIGKILL を合否に含めると、sled の定期フラッシュでは原理的に足りない
  （直近の窓が必ず消える）ため、実測を待たずに D-98 の①が確定してしまう。実測に基づいて
  選ぶ余地を残すために graceful に留める。

- **D-101（SC2 はダンプ手段を足して中身で検証する）:** `sekka-dict-tool` に `dump`
  サブコマンド（または小さな検査用バイナリ）を足し、fcitx5 終了後の `user-dict.db` を開いて
  **「読み → 語 → 頻度」を直接確かめる**。
  — **Reversibility:** reversible — 検査用の読み取り専用ツールの追加

  **この決定が必要な理由:** SC2 は「選択頻度データが**ユーザー辞書ファイルに実際にディスクへ**
  永続化される」というファイルレベルの主張で、SC3 の「再起動後も優先順位が保持されている」という
  順序レベルの主張とは**別物**である。候補順だけで示すと間接論法になり、失敗したときに
  「記録が違う」のか「並べ方が違う」のかを切り分けられない。現状 `libsekka/bin/sekka-dict-tool.rs`
  は `convert` サブコマンドしか持たない（`:286-358`）。

  副次的な利得: D-33 が定めた「記録される読みの正しさ」（送りあり `kanJi` → `("かんj", "感")`、
  分岐4 `2023nen` → `("#ねん", "#年")`）をダンプで目視できる。

### 保存失敗の扱い

- **D-102（戻り値を生かし、C++ 側はログのみ）:** `sekka_context_save_dictionaries()` は
  実際の成否を返す（C ABI 契約どおり 0=成功 / 非0=エラー。
  `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md:242-243`）。C++ 側は非0を
  `FCITX_WARN` に出すだけで、**入力は一切止めない**。ユーザーへの通知は FR-009 / Phase 5 の
  担当という線引きを維持する。
  — **Reversibility:** reversible

  **D-35 との関係:** D-35（記録の失敗はコミットをブロックしない）は変えない。保存の失敗も
  入力を止めないという点で D-35 と同じだが、**戻り値を捨てずにログに残す**点だけ足す。
  現状 `save_dictionaries` は常に `0` を返すので契約が死んでおり、読み取り専用FS・ディスク満杯で
  学習が永久に落ちない状態がログにも残らない。

### 折り込んだ todo の直し方

- **D-103（lost update は sled の `fetch_and_update` で原子化する）:**
  `UserDict::record_selection`（`user_dict.rs:135-173`）の read-modify-write を
  CAS ベースのリトライで1つの原子操作にまとめる。読み単位の Mutex 案は、ロック表の寿命管理が
  必要になり sled の想定した使い方から外れるため不採用。
  — **Reversibility:** reversible

  **落としてはいけないもの（コード側が名指しで警告している）:** `user_dict.rs:156-171` は
  `store_entries` 成功直後に `roman_index`（D-73）と `symspell_index`（D-95）の**両方**へ
  増分追加している。コメント自身が「Phase 4 で `fetch_and_update` により原子化する予定なので、
  修正の際はどちらの索引追加のフックも落とさないこと」と書いている。

### Claude's Discretion

- D-99 の fixture 工事の具体的な形（`sekka_session_factory` の1テスト1起動 assert を外すのか、
  再起動専用の新 fixture を足すのか、`fcitx5_launcher` を直接使うのか）
- 再起動E2E をミニ辞書（`mini_dict_db`）とフル辞書（`fulldict_db`）のどちらで回すか。
  学習の検証に辞書サイズは本質的でないので、速いほうでよい
- D-101 のダンプ手段の形（`sekka-dict-tool dump` か専用バイナリか）と出力フォーマット
- D-103 の `fetch_and_update` のクロージャ内でシリアライズ失敗をどう扱うか
- SC1（繰り返し選択で上位表示）の実機検証の範囲。候補順序は2機構で決まる（D-38: 分岐2/5 は
  `sort_candidates`、分岐4/6 は辞書リスト順）。両方を実機で見るか片方を Rust テストに委ねるかは
  実装側の判断でよい。Phase 03.1 で SymSpell 層が入り `かんじ` で候補が 12→602 件になった
  （D-97）状態でも第1候補が動かないことは、tier が frequency の**後ろ**にある（D-96）ため
  設計上は保証されているが、実機で1回確かめる価値はある
- テスト名・テスト配置の細部（言語ポリシーは日本語のまま）

### Folded Todos

- **`record-selection-lost-update`**（`.planning/todos/pending/record-selection-lost-update.md`、
  severity: major、origin: `01.4-REVIEW.md WR-02`）— `record_selection` の read-modify-write が
  非アトミックで、同じ読みを複数の `SekkaContext` からほぼ同時に確定すると加算が1回分失われる。
  todo 自身が「実害が観測できるのは永続化が入る Phase 4 以降」「Phase 4 で併せて直すのが自然」と
  書いている。**D-103 で `fetch_and_update` により原子化する。**
  関連する脅威受理: `01.4-SECURITY.md` の `T-01.4-02` / `R-01.4-01`（受理根拠は「sled の `Db` は
  `Send + Sync`」でメモリ安全性にしか答えておらず、lost update はカバーしていない。2026-09-22 に
  受理根拠を訂正済み）。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 本フェーズの前提（必読）

- `.planning/ROADMAP.md` §Phase 4（`:370-385`）— Goal、Requirements（FR-012 / FR-013）、
  成功基準 SC1〜SC4。SC2 に D-42 の読み替えが既に反映されている
- `.planning/phases/01.4-learning-wiring/01.4-CONTEXT.md` — **本フェーズの直接の前身**。
  D-32（学習対象は辞書由来の候補のみ）、D-33（`learn_pair` に学習用の組を持たせる。
  送りあり・分岐4 で壊れる2ケースの表）、D-34（記録点は `flush_last_commit`）、
  D-35（記録の失敗はコミットをブロックしない）、D-36〜D-39（ユーザー辞書への到達経路と
  頻度が順序に効く2機構）、D-40（疎オーバーレイ維持。本家との意図的な差）、
  **D-42（`save()` は実装せず Phase 4 へ引き継ぐ。本フェーズの出発点）**
- `.planning/todos/pending/record-selection-lost-update.md` — D-103 の対象。問題・契約違反の
  説明・踏む条件・直し方の方針
- `.planning/codebase/CONCERNS.md` §Unimplemented/Stub APIs（`:24-29`）と
  §User Dictionary Persistence Relies on sled's Default Flush Behavior（`:54-59`）—
  D-98 の未確認部分の切り分けが書いてある

### 直前のフェーズから引き継ぐ制約

- `.planning/phases/03.1-symspell-2/03.1-CONTEXT.md` — D-95（ユーザー辞書のキーも SymSpell の
  対象。`UserDict` がオンメモリの削除バリアント索引を持つ → D-103 の修正で落としてはいけない
  フックの一方）、D-96（`sort_candidates` は `group_rank → frequency → tier → score`。
  tier が frequency の**後ろ**なので学習優先は不変）、D-97（SymSpell 層に件数上限なし。
  `かんじ` で 12→602 件）
- `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md` — D-73（`MemoryRomanIndex`。
  D-103 で落としてはいけないフックのもう一方）、D-87（測るだけで合否に加えないという扱い方。
  D-100 の SIGKILL がこれに倣う）

### 本プロジェクトの仕様（本フェーズで改訂するもの）

- `specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md`（`:242-243`）— C ABI 契約。
  `sekka_context_save_dictionaries` の「0=成功、非0=エラー」を D-102 で実際に守らせる。
  呼び出し側の責務（いつ呼ぶか）の追記が必要
- `specs/001-fcitx5-sekka-impl/spec.md` — FR-012 / FR-013 の永続化挙動。保存タイミングの決定
  （D-98 の結果）を明記する
- `.planning/codebase/CONCERNS.md` — §Unimplemented/Stub APIs の
  `sekka_context_save_dictionaries` の項は実装後に解消として書き換える
- `.planning/REQUIREMENTS.md` — FR-012 / FR-013 の Status。**Phase 4 完了時に
  `phase.complete` が二相要件を誤って `Complete` へ書き戻す事故が5回起きている**
  （`:98-112` の再発記録）。実行前に `.planning/REQUIREMENTS.md` を退避し、実行後に `diff` を
  取って差し戻すこと

### 本家 Sekka（仕様の正。2026-09-26 に master を取得して直読）

再取得は `https://raw.githubusercontent.com/kiyoka/sekka/master/emacs/<file>` から。

- `emacs/sekka-jisyo.el:524-546` — `sekka-jisyo--save-user-entry`。**本家の永続化の本体。**
  ユーザー辞書ファイルを毎回全部読み直して全部書き戻す（`with-temp-file`）。定期フラッシュも
  終了時保存も持たない。**D-98 の①の定義元**
- `emacs/sekka-jisyo.el:479-508` — `sekka-jisyo-kakutei`。**確定のたびに**、候補順序が
  変わったときだけ上記を呼ぶ。本家の保存の契機がここ
- `emacs/sekka-jisyo.el:380-386` — `sekka-jisyo-get`。ユーザー辞書があればメイン辞書を
  丸ごと差し替える。**D-40 の比較対象**（我々は疎オーバーレイ）
- `emacs/sekka-jisyo.el:517-522` — `sekka-jisyo--drop-okuri-from-tango`。送り仮名を落として
  照合する。**D-33 の根拠**（D-101 のダンプで目視確認できる）
- `emacs/sekka.el:522-535` — `sekka-select-kakutei`。学習の唯一の呼び出し点。D-34 の定義元

### fcitx5 側の API（本フェーズで初めて使うもの）

行番号は `fcitx5-5.1.19` の公開ヘッダ。

- `include/Fcitx5/Core/fcitx/addoninstance.h:85` — `virtual void save() {}`。
  doc コメントは "Save any relevant data. Usually, it will be invoked when fcitx exits."
  **D-98 の②③が使うフック。`SekkaEngine` は現在 override していない**
- `include/Fcitx5/Core/fcitx/instance.h:491` — `Instance::save()`。
  "Save everything including input method profile and addon data. It also reset the idle save timer."
- `include/Fcitx5/Core/fcitx/addonmanager.h:114` — `AddonManager::saveAll()`
- `fcitx5 --help` — `-r, --replace` = Replace the existing instance。**D-100 が合否に含める形**

### sled の既定挙動（D-98 の前提）

`~/.cargo/registry/src/index.crates.io-*/sled-0.34.7/` を直読（2026-09-26）。

- `src/config.rs:238` — `flush_every_ms: Some(500)`。`Config::default()` の値
- `src/tree.rs:98-111` — `impl Drop for TreeInner`。ダーティページが無くなるまでループで
  同期フラッシュする

### E2E ハーネス（D-99 / D-100 / D-101 が触る）

- `e2e/conftest.py:603-698` — `fcitx5_launcher`。起動・待機・teardown の共通フィクスチャ。
  `dict_path` / `user_dict_path` / `launch_prefix` / `startup_timeout` を取る。複数回呼べる
- `e2e/conftest.py:751-820` — `sekka_session_factory`。**`:785` の1テスト1起動 assert が
  D-99 の工事対象**
- `e2e/conftest.py:127-147` — `_terminate_process`。SIGTERM → 5秒待ち → SIGKILL。
  D-100 の graceful 側が使う
- `e2e/conftest.py:203-218` — `_write_sekka_conf`。`dict_db` と `user_dict_db` を書く
- `e2e/conftest.py:79-115` — `assert_isolation_invariants`。隔離不変条件の検査（D-46）

</canonical_refs>

<code_context>
## Existing Code Insights

### そのまま使える資産

- **`UserDict::save()` は実装済み**（`libsekka/src/dictionary/user_dict.rs:65-68` =
  `self.db.flush()`）。**足りないのは呼び出し元だけ。** D-98 のどの案でもこれを呼ぶ
- **`Dictionary::mode()` と `DictionaryMode::ReadWrite`** は Phase 01.4 で使われるように
  なっており、`SekkaContext::set_dictionaries` が ReadWrite 辞書を先頭へ安定並び替えする
  （D-39）。「書き込み可能辞書の先頭1件」という D-37 の規律がそのまま保存側にも使える
- **`SekkaEngine::reloadConfig()` の override が既にある**（`fcitx5-sekka/src/sekka.cpp:237`）。
  `save()` の override も同じ場所に並べればよい
- `e2e/conftest.py` の `fcitx5_launcher` は**複数回呼べる構造になっている**（`ExitStack.callback`
  で teardown を積む）。再起動E2E に必要な土台はほぼ揃っており、塞いでいるのは
  `sekka_session_factory` 側の assert 1行だけ
- `libsekka/bin/sekka-dict-tool.rs` — `convert` のサブコマンド分岐の形（`:286-358`）が
  D-101 の `dump` を足す雛形になる

### 効いている制約・パターン

- **学習が順序に効く機構は2つある（D-38）。** `sort_candidates` を呼ぶのは分岐2/5 だけ。
  分岐4/6 は辞書リスト順＋`merge_candidate` の初出順保持に依存する。SC1 の実機検証で
  「学習が効かない」と見えたとき、どちらの機構の話かを先に切り分けること
- `merge_candidate`（`context.rs:71-88`）は表示文字列で重複除去し、`frequency` と `score` は
  **最大値**、`learn_pair` は**先勝ち**。この非対称性は未文書（見送り todo
  `merge-candidate-learn-pair-asymmetry` が指摘している）
- `group_rank` が最優先キーなので、**頻度はグループを越えて候補を繰り上げない**（D-07）
- tier（D-96）は frequency の**後ろ**なので、SymSpell 層が入っても学習優先の振る舞いは不変
- 言語ポリシー: コード内のドキュメント・コメント・テスト名・コミットメッセージはすべて日本語

### 結合点

- `libsekka/src/capi.rs:885-889` `sekka_context_save_dictionaries` — **本フェーズの実装点**。
  現在は `0` を返すだけ
- `libsekka/src/dictionary/user_dict.rs:135-173` `record_selection` — **D-103 の原子化対象**。
  `:156-171` の索引フック2本を落とさないこと
- `fcitx5-sekka/src/sekka.cpp:182` `~SekkaEngine()` — `closeDictionaries()` を呼ぶだけ。
  D-98 の未確認部分 (a) の現場
- `fcitx5-sekka/src/sekka.cpp:242-267` `reloadDictionaries()` — sled を閉じて開き直す。
  D-98 の③が明示 flush を入れる候補地点。既に「外す前に必ず `reset(true)` を通す」規律がある
- `fcitx5-sekka/src/sekka.h:64` — 手書きの C ABI 前方宣言。**cbindgen 生成ヘッダとは自動同期
  されない**ので、C ABI を変えたらここを手で直すこと（02.1-RESEARCH.md Pitfall 1）
- `e2e/conftest.py:785` — D-99 の工事点

</code_context>

<specifics>
## Specific Ideas

### 誤診しやすい点（計画・実装時に意識すること）

- **「`save()` を実装したから永続化が入った」とは言えない。** sled の既定フラッシュが先に
  効いている可能性が高いので、実装の前後で挙動が変わらないことがあり得る。D-98 が
  「まず現状のまま実測する」を最初に置いているのはこのためで、**実装前のベースライン測定を
  取らずに実装に入ると、何が効いたのか永久に分からなくなる**
- **`~SekkaEngine()` の `closeDictionaries()` だけでは sled の Drop フラッシュは走らない
  かもしれない。** `SekkaState` 側も同じ `UserDict` の `Arc` を握っている。「終了時に保存
  される」を前提に置く前に、破棄の順序を実機のログで確かめること
- **SC2 と SC3 は別の主張である。** SC2 はファイルの中身、SC3 は再起動後の候補順。D-101 が
  ダンプ手段を足すのは、片方が落ちたときにもう片方のせいにしないため
- **SIGKILL で消えるのは仕様どおりかもしれない。** D-100 は SIGKILL を合否に含めないと決めた。
  測定結果が「消える」でも、それ自体は不合格ではない。記録して次の判断材料にする

### 本家との意図的な差（Phase 4 で揃えない）

`01.4-CONTEXT.md` D-40 の再掲。Phase 4 の物差しに直接関わるので明記する。

- 本家 `sekka-jisyo-kakutei` はそのキーの候補列を並べ替えて**丸ごと**ユーザー辞書に保存し、
  引き当て時にメイン辞書を見ない
- 我々は疎オーバーレイ＋頻度カウントで、残りの候補はマスタ辞書から `merge_candidate` で合流する
- 「選んだ語が先頭に来る」は両方満たす。内部の機構だけが違う。**この差を Phase 4 で揃えない**

</specifics>

<deferred>
## Deferred Ideas

- **保存タイミングの最終決定（①②③の選択）** — D-98 により Phase 4 の実測タスクの後に置いた。
  discuss で先に決めなかったのはユーザーの明示的な判断（2026-09-26）
- **保存失敗のユーザー通知** — D-102 でログのみと決めた。notifications アドオン経由の提示は
  FR-009 / Phase 5（D-65）
- **本家の MRU 丸ごと上書き方式への統一** — D-40 で現行の疎オーバーレイを維持すると決めた。
  将来揃えるなら、辞書更新でマスタの新候補が届かなくなる代償を再評価する必要がある
- **分岐4/6 での明示的な学習優先ソート** — D-38 で「2機構の併存を是とする」と決めた。
  辞書リスト順への依存が実際に問題を起こしたら再検討する
- **`sled::Db` の明示的な `close()`** — `CONCERNS.md` §Database Resource Lifecycle。
  D-98 の③を採るなら部分的に触れるが、`Dictionary` トレイトへの `close()` 追加は本フェーズの
  スコープ外

### Reviewed Todos (not folded)

`todo.match-phase 4` が3件を拾ったが、ユーザー判断（2026-09-26）で1件だけ折り込んだ。

- **`merge-candidate-learn-pair-asymmetry`**（severity: info）— `merge_candidate` の重複除去で
  `learn_pair` だけ先勝ちである理由が未文書。**コード変更は不要**で doc コメントと
  `specs/001-fcitx5-sekka-impl/data-model.md` への1行追記のみ。todo 自身は「Phase 4 で
  記録される読みの正しさを確認する文脈で併せて処理するのが自然」と書いているが、
  今回は折り込まなかった
- **`rss-20mb-constraint-interpretation-for-full-dictionary`**（severity: info）—
  フル辞書ロード時の RSS 28,628kB が `PROJECT.md` の20MB制約を超過し、合計と anonymous の
  どちらを対象とするかの解釈が未確定。todo の `suggested_phase` は 5（起動時間検証、SC-006）で、
  学習・永続化とは無関係

</deferred>

---

*Phase: 4-user-dictionary-learning*
*Context gathered: 2026-09-26*
