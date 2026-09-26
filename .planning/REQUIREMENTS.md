# Requirements: fcitx5-sekka

**Defined:** 2026-09-19
**Core Value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## v1 Requirements

Sekka入力メソッドの中核機能（`specs/001-fcitx5-sekka-impl/spec.md` FR-001〜FR-016）はすでに実装済み（全52タスクT001〜T052完了、commit `be547c1`ほか）。本v1スコープは、それらの機能が実機（隔離fcitx5環境）で仕様通りに動作することを検証し、検証中に発見した不具合を修正することを指す。各requirementの説明文は元のFR番号・文言をそのまま保持し、トレーサビリティを維持する（PRD層が存在しないため、REQ IDはspec.mdのFR-IDをそのまま採用）。ただしPhase 1.1/1.2の設計改訂に伴い、FR-001/FR-003の説明文はspec.mdの改訂後の本文に合わせて更新した（IDは不変）。Phase 01.3でも、記号・数字を文字キーに含める改訂（D-29）に伴いFR-001/FR-003の説明文をspec.mdの改訂後の本文に合わせて更新した。

### 変換エンジン (Conversion Engine)

- [x] **FR-001**: ローマ字入力をlibsekka内のローカル辞書（Sekka KVS形式）で変換し、Ctrl-Jで第1候補をプリエディットに表示し（実コミットは次のキーで1回だけ起きる。確定表示状態）、確定表示状態からの再Ctrl-Jによる選び直しでのみ候補をfcitx5候補ウィンドウに表示する。変換対象にはASCII記号と数字も含まれ、候補の構成は入力形（大文字あり／数字のみ／数字始まり／ローマ字変換可能／それ以外）で分岐する
- [x] **FR-002**: Sekkaの大文字規則（先頭大文字→漢字変換、全小文字→ひらがな、途中大文字→送り仮名付き）を正しく解釈する
- [x] **FR-003**: キー操作（次候補 Ctrl-J/Ctrl-N/Space、前候補 Ctrl-P、確定 Enter、取消 Ctrl-G/q/Esc）で候補選択できる。文字キーの範囲には記号（`.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）と数字（0-9）が含まれる。確定表示状態ではCtrl-J以外のすべてのキーが表示中の語を1回だけコミットさせ、キー自身の扱いは種別で分かれる（非文字キーはアプリへ転送、文字キー（記号・数字を含む）は転送せず新しいローマ字入力の1文字目になる）
- [x] **FR-014**: Sekkaオリジナルのローマ字かな変換規則を実装し、既存Sekkaユーザーとの互換性を維持する

### 辞書・あいまい検索 (Dictionary & Fuzzy Search)

- [x] **FR-005**: Sekkaオリジナルの KVS形式辞書を読み込み、かな漢字変換に使用する。マスター辞書は読み取り専用の不変フォーマット（単一ファイル、mmap、正準ヘボンローマ字の索引同梱、書き込み権限不要）、ユーザー辞書は読み書き可能なsledのKVSと、フォーマットが分かれる（D-61）
- [x] **FR-009**: 辞書ロードエラー時にfcitx5の通知機構でユーザーに伝達する
- [x] **FR-010**: libsekkaはすべての変換処理をローカルで完結し、外部サーバーへのネットワーク通信を行わない
- [x] **FR-011**: Jaro-Winkler類似度によるあいまい検索を実装し、タイプミス・文字転置にも適切な候補を提示する
- [x] **FR-015**: ビルドプロセスはSKK-JISYO.Lからsekka KVS形式のマスター辞書を生成・同梱する
- [ ] ~~**FR-016**: ビルドプロセスはWikipedia日本語コーパス・IPADICからの語彙抽出に対応する（SHOULD）~~ — **v2へ移管**（2026-09-23、Phase 3のdiscuss D-72）。`PROJECT.md`「Out of Scope」が当初から「初期リリースはSKK-JISYO.L変換を優先、将来フェーズに繰越（v2）」と定めており、Phase 3のRequirementsに残っていたのは矛盾だった。下記 v2 Requirements の DICT-V2-01 / DICT-V2-02 が引き継ぐ

### ユーザー辞書・学習 (User Dictionary & Learning)

- [x] **FR-012**: ユーザーの候補選択をユーザー辞書に記録し、選択頻度の高い候補を優先提示する
- [x] **FR-013**: ユーザー辞書はファイルに永続化し、fcitx5再起動後も学習データを保持する

### fcitx5統合・設定 (fcitx5 Integration & Configuration)

- [x] **FR-004**: fcitx5設定フレームワークを通じて辞書ファイルパスの設定を提供する
- [x] **FR-006**: fcitx5標準API（InputContext、CandidateList、プリエディット）を通じてUI表示する
- [x] **FR-007**: 変換トリガーキー（デフォルト: Ctrl-J）はユーザーが設定で変更可能である
- [x] **FR-008**: fcitx5モジュールとして正しく登録され、入力メソッド選択画面に表示される

## v2 Requirements

Deferred（spec.md記載の将来フェーズ・スコープ外事項）:

### 辞書拡充

- **DICT-V2-01**: Wikipedia日本語コーパスからの語彙抽出によるマスター辞書拡充（FR-016の本格実装、初期リリースはSKK-JISYO.L優先）
- **DICT-V2-02**: IPADICからの語彙抽出

## Out of Scope

| Feature | Reason |
|---------|--------|
| 辞書エディタ/管理GUI | spec.md「スコープ外」に明記 |
| ibus等、fcitx5以外の入力フレームワーク対応 | spec.md「スコープ外」に明記 |
| ユーザー辞書の暗号化 | CONCERNS.md記載の将来検討事項、現行スコープ外 |
| 辞書サイズ上限・ストリーミング検索・トライ最適化 | CONCERNS.mdのスケーリング課題、現行スコープ外 |
| 大規模な新機能追加全般 | 本milestoneは既存実装の検証と不具合修正が目的（ユーザー指定） |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| FR-001 | Phase 2（実装）/ Phase 01.1・01.2・01.3（操作モデル改訂） | Complete |
| FR-002 | Phase 2 | Complete |
| FR-003 | Phase 2（実装）/ Phase 01.1・01.2・01.3（操作モデル改訂） | Complete |
| FR-014 | Phase 2 | Complete |
| FR-005 | Phase 02.1（不変フォーマットへの移行）/ Phase 3（実機検証） | Complete |
| FR-009 | Phase 02.1（3種別の検知）/ Phase 3（検知の実機検証）/ Phase 5（ユーザーへの提示） | Complete |
| FR-010 | Phase 3 | Complete |
| FR-011 | Phase 02.1（ローマ字同士のJWへ作り直し）/ Phase 3（実機検証）/ Phase 03.1（SymSpell第2層） | Complete |
| FR-015 | Phase 02.1（CMakeへのビルド統合）/ Phase 3（実機検証） | Complete |
| FR-016 | v2（DICT-V2-01 / DICT-V2-02 へ移管） | Deferred |
| FR-012 | Phase 01.4（学習の記録配線）/ Phase 4（永続化検証） | Complete |
| FR-013 | Phase 4 | Complete |
| FR-004 | Phase 5 | Complete |
| FR-006 | Phase 5 | Complete |
| FR-007 | Phase 5 | Complete |
| FR-008 | Phase 5 | Complete |

**Coverage:**

- v1 requirements: 16 total
- Mapped to phases: 16
- Unmapped: 0 ✓

**Note on success criteria (SC-001〜SC-007):** spec.mdの成功基準はREQ IDとしてではなく、対応する各フェーズの`ROADMAP.md` Success Criteriaに測定可能な受け入れ基準として展開されている（SC-001/SC-002→Phase 2、SC-003/SC-007→Phase 3、SC-004/SC-005/SC-006→Phase 5）。

**Note on Phase 1:** Phase 1（実装済みベースライン）はFR-001〜FR-016すべてのコード実装をすでに含むが、上記トレーサビリティ表はPhase 2〜5（実機検証・不具合修正）への割り当てを示す。実装は完了済みだが、検証・修正が完了するまで各FRは「Pending」として扱う。

**Note on FR-012:** FR-012はPhase 01.4（記録配線。実装と回帰テストは完了）とPhase 4（永続化検証。未着手）にまたがる。したがって**Phase 4 の成功基準**（ROADMAP.md §Phase 4 SC2/SC4）が満たされるまで、この行のStatusは`Pending`が正である（D-42が本フェーズの境界を「確定したら記録される」配線までと定めている）。自動化（`.claude/gsd-core/workflows/execute-plan.md` :495-522の`update_requirements`が呼ぶ`requirements.mark-complete`）がこのセルを完了側の値へ書き換えることがあるが、Phase 4が未着手である限りそれは誤りであり`Pending`へ戻すこと。そうなる理由は、FR-012を要件として宣言したPLANのSUMMARYが出そろうと`requirements.ready-ids`がreadyを返すためである（Phase 01.4では01.4-01/01.4-02/01.4-03がそれに当たる）。

**Note on FR-009（FR-012と同じ二相要件だった履歴）:** FR-009はPhase 02.1（辞書ロード失敗の3種別をC ABIへ上げる検知側）→ Phase 3（検知の実機検証）→ Phase 5（notificationsアドオン経由でユーザーへ提示する提示側、D-105）の三段で完成した。`.planning/ROADMAP.md` §Phase 5 の成功基準6が提示側の完了に対応する。以前ここにあった、`requirements.mark-complete`による誤った完了書き戻しを避けるためFR-009をPLAN frontmatterに宣言することを禁じる文は、提示側がPhase 5（05-05 / 05-06）で実装として完結し役目を終えたため解除した（D-114）。D-114はPhase 4が置いたGUARD形式（全PLANのfrontmatterを監視して差し戻すファイル）を本フェーズには置かないと決めており、その代わりオーケストレータが`phase.complete`の実行前後で`.planning/REQUIREMENTS.md`を退避してdiffを取ることが、下記の再発記録が示す誤った書き戻し現象への引き続き唯一有効な防御である。この現象は禁止の解除とは無関係に続いており、結論（当面の唯一有効な防御は検出と差し戻しである）は変わらない。

**Note on FR-005 / FR-011 / FR-015（実装と検証の分離）:** これら3件はPhase 02.1が実装し、Phase 3が実機で検証する。Phase 02.1の完了だけでは検証が済んでいないため、同様に Phase 3 完了まで`Pending`が正である。

**FR-011 の追記（2026-09-23、Phase 3 検証の結果）:** FR-011 だけは Phase 3 完了でも `Pending` が正である。Phase 3 の検証で、訓令式ローマ字 `Konnitiha` → `今日は` が届かない1類型が残ることが確定した（D-82）。原因は JW の調整不足ではなく、D-58 で本家の SymSpell 第2層を Deferred にした設計判断そのものである（実測 `jaro_winkler_similarity("konnitiha","konnichiha")` = 0.9333 < 0.94。本家も JW 層だけなら届かないが、本家は SymSpell 層で「こんいちは」→「こんにちは」を編集距離1で拾っている）。FR-011 の文言「タイプミス・文字転置にも適切な候補を提示する」を字義どおり読むと未充足ケースが現存するため、**Phase 03.1（SymSpell 第2層）の完了まで `Pending` を維持する**。03-06 が一度 `Complete` 化したが、03-VERIFICATION.md の指摘を受けて人間の判断で差し戻した。

**再発記録（2026-09-22、2度目）:** `01.4-04-PLAN.md`からrequirements宣言を外す対策（D-GC-04）は、そのプラン自身の`update_requirements`しか止められなかった。フェーズ完了時の`gsd_run query phase.complete 01.4`が**フェーズ配下の全PLANのrequirements宣言を集約して**`requirements.mark-complete`を呼ぶため、宣言を残している01.4-01/02/03経由で同じ書き換えが再び発火し、チェックボックス行とStatusセルの両方がCompleteになった。手動で`Pending`へ戻した。恒久的に塞ぐには、Phase 4完了まで01.4-01/02/03のPLAN frontmatterからも`requirements: [FR-012]`を外すか、FR-012をフェーズ横断要件として扱える仕組みが要る。

**再発記録（2026-09-23、3度目 — frontmatter を外す対策は効かないことが確定）:** Phase 02.1 完了時の `gsd_run query phase.complete 02.1` が、**FR-005 / FR-009 / FR-011** の3件をチェックボックス行・Statusセルとも `Complete` へ書き換えた（FR-015 だけは書き換わらなかった）。オーケストレータが実行前後で差分を取って検出し、`Pending` へ差し戻した。

この回で確定した重要な事実: **FR-009 はこのフェーズのどのPLANの frontmatter にも `requirements: [FR-009]` を持っていなかったにもかかわらず書き換わった。** つまり上の「Note on FR-009」が前提にしていた予防策（宣言を frontmatter から外す）も、D-GC-04（該当PLANから宣言を外す）も、**この書き換えを止められない**。発火源は PLAN frontmatter の集約だけではない。

**再発記録（2026-09-23、4度目 — 検出と差し戻しが実際に機能した回）:** Phase 3 完了時の `gsd_run query phase.complete 03` が、**FR-009 / FR-011** の2件をチェックボックス行・Status セルとも `Complete` へ書き換えた（FR-005 / FR-010 / FR-015 は正しく `Complete`、FR-012 は無変更）。オーケストレータが実行前に REQUIREMENTS.md を退避し、実行後に `diff` を取って検出、両件を `Pending` へ差し戻した。

この回で分かった追加の事実: **FR-011 は直前に人間の判断で `Complete` から `Pending` へ意図的に差し戻したばかりだった**（Phase 03.1 に未解決の `Konnitiha` が残るため。03-VERIFICATION.md の指摘による）。`phase.complete` はその意図的な差し戻しを無視して再び `Complete` にした。つまり「直前に人間が明示的に設定した値」であっても保護されない。FR-009 は相変わらずどの PLAN の frontmatter にも宣言が無いまま書き換わっており、3度目の観測と一致する。

したがって当面の唯一有効な防御は**検出と差し戻し**である。フェーズ境界をまたぐたびに、`phase.complete` の実行**前**に `.planning/REQUIREMENTS.md` を退避し、実行**後**に `diff` を取り、二相要件（FR-005 / FR-009 / FR-011 / FR-012 / FR-015）が `Pending` のままであることを確認すること。書き換わっていたら退避から戻す。

**再発記録（2026-09-23、4度目 — stale検証の再生成でも同じ書き換えが起きる）:** `02.1-VERIFICATION.md` が stale（検証後に着地した code-review 修正6コミットが covered_files を書き換えたため）になり、`/gsd-execute-phase 02.1` の末尾ゲートから検証を作り直した。その `update_roadmap` で再度 `gsd_run query phase.complete 02.1` が走り、**FR-005 / FR-009 / FR-011** の3件が再びチェックボックス行・Statusセルとも `Complete` になった（今回も FR-015 は無傷）。`roadmap_updated: false`（ROADMAP は既にチェック済み）で**実質やることが無い再実行だったにもかかわらず** requirements への書き戻しだけは発火している。実行前の退避との `diff` で検出し、退避から差し戻した。

この回で足された知見: 書き換えは「フェーズを初めて完了させる時」だけの現象ではない。**`phase.complete` を呼ぶたびに毎回**発火するので、再検証・再開・やり直しのように同じフェーズで2度目以降に呼ぶ場合も、必ず退避と diff を取ること。

---
*Requirements defined: 2026-09-19*
*Last updated: 2026-09-19 after ingest of specs/001-fcitx5-sekka-impl*
