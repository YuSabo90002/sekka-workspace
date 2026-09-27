# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.1 — 辞書パスの StandardPaths 探索化

**Shipped:** 2026-09-27
**Phases:** 2 | **Plans:** 9 | **Tasks:** 19 | **Commits:** 79 | **Sessions:** 記録なし

### What Was Built

- **マスター辞書の StandardPaths 探索** — `DictionaryPath` が空なら `locateAll(PkgData, "sekka/master-dict.db")` の全候補を CR-01（書き込み可能なら拒否）と D-64 の種別で1件ずつ判定して読む。候補解決とウォークを `sekkadictpath.{h,cpp}` に分離し、実 `fcitx::StandardPaths` 相手の GTest で順序・飛ばし・非フォールバックを固定
- **見つからないときの通知** — 探索場所を先頭3件＋件数に畳んだ要約を、1回の読み込み分の束として重複抑止（D-127）
- **v1.0 設定との互換** — 旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` の完全一致だけをメモリ上で空に読み替え（`sekka.conf` へ書き戻さない）。入口は `readSekkaConfig()` 1か所で起動・reload・SetConfig の全経路に効く
- **ユーザー辞書の既定パス** — `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db`。`XDG_DATA_HOME` 未設定なら v1.0 と文字列として同一
- **E2E での固定** — `XDG_DATA_DIRS` を一時 prefix だけに向けた NixOS 相当、`XDG_DATA_HOME` の 0444 優先と CR-01 フォールバック、旧既定値の読み替え、SetConfig での切り替え、ユーザー辞書の作成と再起動後の学習保持。環境変数上書きは許可リスト＋門番1か所
- **文書** — README（日英）に「辞書の探索」節、spec.md / quickstart.md / research.md を探索仕様へ

### What Worked

- **小さく切ったこと** — 「一つのサブシステムの可搬性修正」を2フェーズ（実装／検証・文書）に分け、2日で閉じた。v1.0 のような挿入フェーズは0本
- **参照実装を先に決めたこと** — fcitx5-anthy / hangul（`locate(PkgData)`）と fcitx5-skk（`userDirectory(PkgData)`）を最初から基準にしたので、API 選択の議論がほぼ無かった
- **コードレビューの Critical を UAT の判断に載せたこと** — 06-REVIEW CR-01（列挙失敗で候補0件）は「現行 fcitx5 では到達しない」経路だったが、UAT でユーザーが防御的修正を選び、gap closure（06-05）として RED 記録つきで直した
- **隔離不変条件を E2E の門番に落としたこと** — `XDG_DATA_HOME` を外す E2E は実ホームへ書く経路を開くので、GTest に回した（D-137）。代わりに E2E 側の上書きを許可リストと `assert_isolation_invariants` 1か所に絞った

### What Was Inefficient

- **covered_files の運用を v1.0 の教訓どおりに直さなかった** — Phase 6 の VERIFICATION が README（日英）を covered_files に入れ、Phase 7 の DOC-01 が触って stale。v1.0 に続き `override_closeout` になった。Phase 7 でも VALIDATION.md を入れて UAT 直後に stale になった（restamp で解消）
- **UAT の status 更新漏れ** — `06-UAT.md` が gap 修正後も `diagnosed` のまま残り、close 時の監査で acknowledge が必要になった
- **CI に E2E が無いまま** — 3層ゲートはローカルの `test_command` だけ。公開ミラーの PR では探索挙動の回帰を捕まえられない

### Patterns Established

- **表示用の情報取得は、本処理と別の例外境界で守る** — 通知用の「探した場所」の列挙失敗が、読める辞書を捨てさせてはいけない（G-06-1）
- **設定値の互換は「入口1か所でメモリ上だけ読み替える」** — ファイルへは書き戻さない
- **E2E の環境変数上書きは許可リスト＋門番** — 隔離を崩す上書きは起動前に落とす

### Key Lessons

1. **covered_files には「そのフェーズだけが触るファイル」しか入れない。** README・共有プランニング文書・自フェーズの VALIDATION.md は後続の工程が必ず触る。v1.0 で分かっていたのに v1.1 でも踏んだので、次 milestone は plan 段階で明示的に決める
2. **gap を閉じたら、その gap を出した UAT ファイルも同じコミットで閉じる。**
3. **到達しないと思える例外経路でも、壊れ方が「候補0件」のように大きいなら直す価値がある。** 依存ライブラリの実装に依存しない防御は安い

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は 2日間（2026-09-26 → 2026-09-27）、79 commits
- Notable: 9プランのうち E2E・文書のプラン（Phase 7 の4本）は製品コードの gap を1件も見つけなかった。Phase 6 の GTest（実 `StandardPaths` 相手）で挙動がほぼ固まっていたため

---

## Milestone: v1.0 — 実機検証と本家Sekka準拠化

**Shipped:** 2026-09-26
**Phases:** 11（うち5本は挿入フェーズ） | **Plans:** 52 | **Tasks:** 122 | **Commits:** 426 | **Sessions:** 記録なし

### What Was Built

- **本家Sekka準拠の操作モデル** — Ctrl-Jで第1候補をpreeditへ置く遅延コミット（D-08改）＋確定表示状態からの再Ctrl-Jで選び直し。`deleteSurroundingText`／BackSpace転送に依存する当初案は撤回・完全撤去
- **不変マスター辞書フォーマット** — 単一ファイル・mmap・二分探索・ローマ字索引＋SymSpell削除バリアント索引同梱（FORMAT_VERSION=2、175,789キー / 21.7MB）。書き込み権限を要求しないので `/usr/share/fcitx5/sekka/` に置ける。生成はCMake統合（既定OFFの `SEKKA_BUILD_DICT`、SKK-JISYO.L は固定コミット＋SHA256）
- **本家準拠4段のあいまい検索** — 完全一致 → JW=1.0 → SymSpell → JW<1.0。比較対象をローマ字同士・閾値0.94・索引バケット1回引きへ作り直した
- **学習の配線と永続化** — 記録点を `flush_last_commit` 一箇所に集約、`record_selection` を sled `fetch_and_update` でCAS原子化、`AddonInstance::save()` フックで `fcitx5 -r` 再起動を越えて保持
- **fcitx5統合の完結** — トリガーキー判定のC++移管（D-110）、辞書パスの再起動なし差し替え、番号ラベル廃止＋クリック確定（D-115/D-116）、辞書ロード失敗6分岐からの通知発報（D-105）
- **隔離実機E2Eハーネス** — 隔離dbus-daemon＋ヘッドレスfcitx5に実キーイベントを流すPython 5,624行。実デスクトップのfcitx5設定に一切触らない

### What Worked

- **「検証フェーズの前に仕様を固める」ための挿入フェーズ** — 1.1 / 1.2 / 1.3 / 2.1 / 3.1 の5本はすべて「検証中に本家との乖離が判明 → 検証を止めて仕様側を直す」という同じ形。対症療法を積むより先に仕様の根を直したので、同種の不具合が再発しなかった（Phase 1.2 は Phase 1.1 の UAT gap 4件のうち2件が同じ決定 D-08 に帰着すると判断して立てたフェーズ）
- **実機での観測を単一の真実にしたこと** — 打鍵数（8/13/11）、Ctrl-J遅延（中央値0.64〜1.70ms）、RSS内訳（28,628kB）、候補件数（270件中rank262）など、議論を数値に落とすたびに設計判断が1回で決まった。`inspect-candidates` のように「再現可能に測る道具」を先に作った箇所は特に速かった
- **本家 kiyoka/sekka を仕様の基準に据えたこと** — `sekka-jarowinkler.el` / `sekka-symspell-search` / `sekka-skip-chars` を実際に読んでテストベクタを移植したので、「我々の解釈」と「本家の挙動」を混同せずに済んだ
- **3層テストを1コマンドの自動ゲートに載せたこと（D-80）** — `cargo test` / `ctest` / `pytest e2e` が `workflow.test_command` に揃って以降、フェーズ境界で「どの層を回したか」を毎回考える必要がなくなった

### What Was Inefficient

- **仕様乖離の発見が遅かった** — 5本の挿入フェーズはすべて「検証フェーズの discuss / UAT で初めて気づいた」もの。Phase 1 のベースライン時点で本家との差分を一度棚卸ししていれば、1.1〜3.1 の挿入は1〜2本に減らせた可能性がある
- **`phase.complete` の要件誤書き戻しに4回付き合った** — 毎回「退避 → diff → 差し戻し」の手運用でしのいだだけで、恒久対策を入れないまま v1.0 を閉じた。5回目（Phase 5）は正常だったので、無条件差し戻しではなく「diff がそのフェーズの所有要件だけか」の判定が本来の解
- **covered-digest 指紋の運用を決めずに使い始めた** — `covered_files` に `REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` を含めたため、後続フェーズが触るだけで先行フェーズが `stale` になる。結果 11フェーズ中9フェーズが stale で、milestone を `verified_closeout` で閉じられなかった
- **辞書 FORMAT_VERSION を上げたときフィクスチャ再生成をスコープ外にした（03.1-01）** — 直後の ctest / pytest が全滅する状態を一時的に作った
- **同じレビュー所見を持ち越した** — `candidate_list_test.cpp` のコールバック中リスト破棄テストは3レビュー連続で Info のまま持ち越し。`record_selection` の lost update も2度指摘されてから Phase 4 で解消

### Patterns Established

- **本家調査 → テストベクタ移植 → 実装** の順序。挙動の質問に答える前に kiyoka/sekka の該当 elisp を読む
- **実機検証は必ず隔離環境で** — 隔離dbus-daemon（servicedirなし、unix:abstract）＋専用 HOME/XDG_*＋`DISPLAY`/`WAYLAND_DISPLAY` unset。`dbus-run-session` は使用禁止（実デスクトップの fcitx5 設定を書き換えた実績あり）
- **測れない制約は制約にしない（D-87 → D-120）** — 解釈で結論が反転する数値上限は、上限を決めるのではなく「測って記録に止める」へ降格させる
- **記録点・確定点は1箇所に集約する（D-34/D-37）** — 分岐ごとに漏れる代わりに、遅延コミットで一本化された出口に相乗りする
- **打鍵列を実測して並べる** — 操作モデルの案は打鍵数が変わらないことを省略なしの打鍵列で先に示す

### Key Lessons

1. **同じ種類の不具合が2件出たら、対症療法の前に共通の決定を疑う。** Phase 1.2 はこれで立った（UAT gap 4件のうち2件が D-08 に帰着）。逆に `phase.complete` の誤書き戻しは4回発火しても根本（どの要件を誰が所有するか）に踏み込まなかったため、手運用が v2 へ持ち越しになった
2. **外部仕様に準拠すると決めたら、実装前に本家のテストベクタを取る。** JW 3件・かな→ヘボン 5件の完全一致が取れた時点で、あいまい検索の作り直しは議論が終わった
3. **指紋・digest のような自動ゲートは「何を covered に含めるか」の運用を先に決める。** 共有プランニング文書を含めた時点で、逐次フェーズでは必ず全部 stale になる構造が確定していた
4. **フォーマットのバージョンを上げる変更は、フィクスチャ再生成を同じプランに入れる。** スコープ外にすると次のプランまでテストが全滅する
5. **「測った値」と「合否に使うかの決定」を分けて書く。** RSS制約（D-120）はこれを守ったことで、数値を捨てずに制約だけ取り下げられた

### Cost Observations

- Model mix: 記録なし（本プロジェクトではモデル別の利用記録を取っていない）
- Sessions: 記録なし。git の期間は 8日間（2026-09-19 → 2026-09-26）、426 commits
- Notable: 52プラン中、実装変更ゼロで「既存挙動をテストで固めるだけ」のプランが Phase 2 に3本（02-04/02-05/02-06、計85件のE2E）。検証フェーズの実体はほぼこれで、ここは並列化の余地が大きかった

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | 記録なし | 11（挿入5） | 「検証の前に仕様を固める」挿入フェーズの型が確立。3層テストが `workflow.test_command` の単一ゲートに集約（D-80） |
| v1.1 | 記録なし | 2（挿入0） | 実装／検証・文書の2フェーズ構成。参照実装（fcitx5-anthy / hangul / skk）を先に固定。レビューの Critical を UAT 判断経由で gap closure プランに載せた |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | cargo 319 / ctest 26 / pytest e2e 94+1 xfail（05の各SUMMARY記録値。close時に再実行していない） | 計測なし（カバレッジツール未導入） | jeepney + pytest（E2E用、Package Legitimacy Gate をユーザー承認で通過）、sled / strsim / memmap 系は初期実装から |
| v1.1 | cargo 338 / ctest 70 / pytest e2e 125+1 xfail（07-02 SUMMARY 記録値。close時に再実行していない） | 計測なし | なし（fcitx5 の下限を 5.1.13 に引き上げただけ） |

### Top Lessons (Verified Across Milestones)

1. **自動ゲート（covered_digest）は「何を covered に含めるか」を先に決める。** v1.0・v1.1 とも、後続フェーズが触るファイルを含めたせいで `override_closeout` になった
2. **仕様の基準（本家 Sekka／参照実装）を最初に固定すると、議論と挿入フェーズが減る。** v1.0 は後から判明して挿入5本、v1.1 は先に固定して挿入0本
