# Milestones

## v1.0 実機検証と本家Sekka準拠化 (Shipped: 2026-09-26)

**Phases completed:** 10 phases（ROADMAP上は11フェーズ。Phase 1 はプラン0本のベースライン）, 52 plans, 122 tasks
**Timeline:** 2026-09-19 → 2026-09-26（8日、426 commits）
**Git range:** `be547c1`（feat: fcitx5-sekka と libsekka の初期実装）→ `c37755a`
**Closeout type:** `override_closeout`（下記「Known verification overrides」参照）

**Delivered:** 既存実装（`specs/001-fcitx5-sekka-impl` の全52タスク）を隔離fcitx5環境の実機で検証し、検証の前提として判明した本家Sekka（kiyoka/sekka）との仕様乖離を5本の挿入フェーズで潰した。新規機能の追加はゼロ。

**Code:** Rust 13,065行（libsekka）／ C++ 1,441行＋ヘッダ 402行（fcitx5-sekka）／ Python 5,624行（E2Eハーネス）

**Key accomplishments:**

- **操作モデルを本家Sekka準拠へ作り直した（Phase 1.1 / 1.2）** — Ctrl-Jで第1候補をpreeditへ置く遅延コミット（D-08改）と、確定表示状態からの再Ctrl-Jによる選び直しを実装。当初案の「即コミット→アプリから文字列を取り返す」は SurroundingText 非対応アプリとフォーカス移動で成立しないことが実機UATで判明したため撤回し、`deleteSurroundingText`／BackSpace転送の経路を両端から完全撤去した
- **記号・数字の変換分岐を本家準拠で揃えた（Phase 1.3）** — `.` `,` などのASCII記号をローマ字バッファに受け入れ、5variantの入力形ディスパッチャ（`InputShape`）を通して本家の辞書格納順（．・。…／，、）と数字4分岐（全角／素の半角／各桁漢数字／位取り漢数字、上限を本家20桁から52桁へ拡張）を実装
- **あいまい検索を本家準拠の4段構造へ戻した（Phase 2.1 / 3.1）** — 比較対象を「かな同士・閾値0.8・Ctrl-Jごとに辞書全走査」から「ローマ字同士・閾値0.94・索引バケットを1回引く」へ作り直し、さらにSymSpell第2層（削除バリアントのCSRハッシュ索引、FORMAT_VERSION=2）を埋めて「完全一致 → JW=1.0 → SymSpell → JW<1.0」を完成させた。訓令式 `Konnitiha` → `今日は` が実機で通る
- **マスター辞書を書き込み権限不要の不変フォーマットへ移し、生成をビルドに載せた（Phase 2.1）** — 単一ファイル・mmap・二分探索・ローマ字索引同梱（175,789キー / 21.7MB / 索引133,292件）。sledは `/usr/share/fcitx5/sekka/` のような読み取り専用ディレクトリを開けないため配布と両立しなかった（D-61）。SKK-JISYO.L は固定コミット＋SHA256で取得し、既定OFFの `SEKKA_BUILD_DICT` でビルドの重さは不変
- **学習を配線して永続化まで通した（Phase 1.4 / 4）** — 記録点を確定の唯一の出口 `flush_last_commit` 一箇所に置き、`record_selection` を sled の `fetch_and_update` で CAS 原子化。`sekka_context_save_dictionaries()` の常時0返却スタブを実効化し、`AddonInstance::save()` フック（D-98②）で `fcitx5 -r` 再起動後も学習済みの優先順位が保持されることを自動E2Eで固定した
- **fcitx5統合と設定・通知を完結させた（Phase 5）** — トリガーキー判定をC++側の `Key::checkKeyList` へ移して libsekka は引数なしの `sekka_context_trigger()` だけを公開（D-110、既定のControl+jすら一致していなかった正規化バグを検出・修正）、辞書パスの再起動なし差し替え、番号ラベル廃止とクリック確定（D-115/D-116）、辞書ロード失敗6分岐からの `org.freedesktop.Notifications.Notify` 発報（D-105）
- **3層テストを1コマンドの自動ゲートに載せた（Phase 3、D-80）** — `cargo test` / `ctest` / `pytest e2e` が `workflow.test_command` で一括実行される。E2Eは隔離dbus-daemon＋ヘッドレスfcitx5に実キーイベントを流す方式（実デスクトップのfcitx5設定を書き換えない）
- **フル辞書での遅延を実測で固定した** — Ctrl-JのE2E遅延は中央値0.64〜1.70ms（100ms予算に対し97ms以上の余裕）。RSSは記録専用として測るだけにし、上限制約自体をD-120で取り下げた

**Requirements:** 15/15 充足（FR-001〜FR-015）。FR-016 は v2 へ正式移管（`DICT-V2-01` / `DICT-V2-02`、2026-09-23 Phase 3 discuss D-72）

**Audit:** `milestones/v1.0-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 15/15、フェーズ 10/10、統合シーム 9/9・BLOCKER 0・WARNING 1、E2Eフロー 6/6）

### Known verification overrides

`Known verification overrides: 0 newly acknowledged, 0 carried forward from a prior close` — 未解決アーティファクト監査（`audit-open`）は全カテゴリ clear、過去クローズからの持ち越し suppression も 0 件。

ただし `init.manager` の `all_phases_verified` は **false** で、この milestone は `override_closeout` として閉じた。11フェーズ中9フェーズ（1.1 / 1.2 / 1.4 / 2 / 2.1 / 3 / 3.1 / 4、および VERIFICATION.md を持たない Phase 1）の `verification_status` が `stale`。

- **原因**: `#4155` の covered-digest 指紋照合。`*-VERIFICATION.md` が `covered_files` + `covered_digest` を宣言すると、以降その一覧のファイル内容を再ハッシュして照合する。逐次実行のマイルストーンでは後続フェーズが同じソース（`libsekka/src/context.rs` `capi.rs`、`fcitx5-sekka/src/sekka.cpp`、`specs/.../spec.md` 等）と共有プランニング文書（`.planning/REQUIREMENTS.md` 等）を必ず触るため、**先行フェーズの指紋は構造的に必ず外れる**。Phase 1.3 が `passed` のままなのは指紋を宣言しておらず旧 mtime 判定だから、Phase 5 が `passed` なのは最終フェーズで指紋を restamp 済みだから
- **判定の否認ではない**: 各 `*-VERIFICATION.md` の frontmatter は全フェーズ `status: passed`。現行ツリーに対する判定は v1.0 milestone監査（要件15/15・クロスフェーズBLOCKER 0・E2Eフロー6/6）と Phase 5 の検証（45ファイルの指紋が現行内容と一致）が担っている
- **選ばなかった策**: 9フェーズの `covered_digest` を `verification.fingerprint` で再計算して `passed` に戻せば `verified_closeout` になるが、再検証を伴わない restamp は「当時の判定が現行内容にも成立する」と暗黙に主張することになるため採らなかった

### Known Gaps / Technical Debt

v1.0 監査が tech debt として記録した項目（全文は `milestones/v1.0-MILESTONE-AUDIT.md` の `tech_debt` セクション）:

- **文書ドリフト**: `specs/001-fcitx5-sekka-impl/data-model.md:135` のヘッダ長が `40バイト固定` のまま（実装は `HEADER_LEN = 48`、`libsekka/src/dictionary/dict_format.rs:58`）。SymSpellハッシュ表・ポスティング配列の節が未追記。`tasks.md:124`（T042）に Phase 5 の D-110/D-112 で削除された C ABI セッター2本の名前が残る
- **D-97 Deferred**: SymSpell層に件数上限がなく `かんじ` 等で候補が564〜602件に膨張する。遅延予算には余裕があるが選び直しの打鍵数に効くUX判断として未決
- **回帰テストの穴**: `fcitx5-sekka/test/candidate_list_test.cpp:67-97` のクリック確定テストが、コールバック中に候補リストを破棄/差し替えるケース（`selectAt()` の安全性コメントが想定するまさにその状況）を通していない。3レビュー連続で持ち越し。ASan/UBSan下のテスト追加が推奨
- **UAT honesty caveat**: 候補ウィンドウのページング（>10候補）は mini-dict が7候補しか出さないため未観測。辞書エラー通知の実デスクトップ描画は 05-05 の `Notify` 引数を replay して確認したもので、fcitx5 自身が実セッションバスへ発報するところは未観測
- **Nyquist検証カバレッジ**: `VALIDATION.md` が 01.1 / 01.2 / 01.3 / 03.1 / 04 で plan-phase の `status: draft` のまま validate-phase に突き合わされていない。03 は `VALIDATION.md` 自体が存在しない
- **セキュリティ検証カバレッジ**: `SECURITY.md` があるのは 01.4 / 02 / 02.1 / 03.1 / 05 の5フェーズのみ
- **`phase.complete` の二相要件誤書き戻し**: FR-005 / FR-009 / FR-011 / FR-012 / FR-015 が Complete へ誤って書き戻される事象が計4回再発。恒久対策なし。唯一有効な策は `04-REQUIREMENTS-GUARD.md` の手運用（実行前に退避 → 実行後に diff → 差し戻し）
- **05-VERIFICATION.md の本文ドリフト**: `## Gaps Summary` に「The phase is not marked passed …」が残り frontmatter の `status: passed`（UAT後に `c1b33d3` で確定）と矛盾。05-UAT.md では該当項目が `result: pass` のため実体は解決済みで、本文の更新漏れ
- **IN-01/IN-02（Info、意図的に未修正）**: `libsekka/bin/sekka-dict-tool.rs:72-88` の `dump` が実際の `DictError` に関わらず固定のロック競合ヒントを出す（診断ツール専用・入力経路外）。`sekka_user_dict_new` のユーザー辞書オープン失敗がエラーコードを区別せず素のNULLに潰れる（既存の非対称性）
