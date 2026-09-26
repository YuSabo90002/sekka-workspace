# Roadmap: fcitx5-sekka

## Overview

Sekka日本語入力エンジンの中核実装（libsekka + fcitx5-sekka）は`001-fcitx5-sekka-impl`の全52タスク（T001〜T052）としてすでに完成している（Phase 1、完了済み）。本ロードマップはその実装を隔離fcitx5環境の実機で検証し、spec.mdの機能要件（FR-001〜FR-016）と成功基準（SC-001〜SC-007）を満たすことを確認しながら、検証中に見つかった不具合を修正していく4フェーズ（Phase 2〜5）で構成される。新規の大きな機能追加は行わない。ただし例外として、Phase 2の議論で本家Sekka（kiyoka/sekka）の操作仕様とspec.mdの乖離が判明したため、操作モデルを本家準拠に変更するPhase 1.1を挿入した（2026-09-19）。その後、Phase 1.1の実機UATで選び直しの実現方式そのものが移植先で成立しないと判明してPhase 1.2（遅延コミットへの再設計、2026-09-20）を、Phase 2の議論で句読点変換の乖離が残っていると判明してPhase 1.3（2026-09-20）を、それぞれ検証フェーズの前に挿入した。さらにPhase 3の議論で、あいまい検索の方式（本家はローマ字同士のJaro-Winkler、我々はかな同士）とマスター辞書のフォーマット（sledは読み取り専用ディレクトリを開けず、既定の配布先である `/usr/share` に置けない）の乖離が判明し、Phase 2.1（2026-09-23）を挿入した。いずれも「検証フェーズの前に仕様を固める」ための挿入である。

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

- [x] **Phase 1: 実装済みベースライン（001-fcitx5-sekka-impl）** - libsekka＋fcitx5-sekkaの中核機能一式がRust/C++20として実装済み（全52タスク完了）
- [x] **Phase 1.1: 操作モデルを本家Sekka準拠に変更** (INSERTED) - Ctrl-Jで第1候補を即確定・直後の再Ctrl-Jで選び直し、本家どおりの候補構成と選択キーに変更し、spec.mdを更新 (completed 2026-09-20)
- [x] **Phase 1.2: 選び直しの実現方式を再設計** (INSERTED) - 確定済み文字列をアプリから取り返すことに依存しない形で選び直しを実現し、SurroundingText非対応アプリでもフォーカス移動時にも文字列が壊れない・漏れないようにする (completed 2026-09-20)
- [x] **Phase 1.3: 句読点・ASCII記号の変換を本家Sekka準拠にする** (INSERTED) - `.` / `,` などのASCII記号をローマ字バッファに受け入れ、Ctrl-Jの辞書引きで「。」「、」に変換できるようにする (completed 2026-09-22)
- [x] **Phase 1.4: 候補選択の学習をユーザー辞書へ配線する** (INSERTED) - 確定した候補の選択頻度が実際にユーザー辞書へ記録され、同一セッション内で優先表示されるようにする（配線のみ。永続化はPhase 4） (completed 2026-09-22)
- [x] **Phase 2: コア変換フロー検証** - ローマ字入力→Ctrl-J変換→大文字規則による4パターン変換→候補選択・確定が実機で正しく動作することを検証 (completed 2026-09-23)
- [x] **Phase 2.1: あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す** (INSERTED) - あいまい検索をローマ字同士のJaro-Winkler（閾値0.94・ビルド時索引）に直し、マスター辞書を読み取り専用で置ける不変フォーマットへ移して生成をビルドプロセスに載せる (completed 2026-09-23)
- [x] **Phase 3: 辞書・あいまい検索検証** - マスター辞書読み込み、辞書エラーの検知、あいまい検索、ローカル完結性を実機で検証 (completed 2026-09-23)
- [x] **Phase 3.1: 訓令式ローマ字のあいまい検索をSymSpell第2層で本家準拠に戻す** (INSERTED) - 本家と同じ「完全一致 → JW=1.0 → SymSpell → JW<1.0」の4段構造へ戻し、D-58でDeferredにした第2層を埋めて、訓令式ローマ字を含むタイプミスから意図した語に戻れるようにする (completed 2026-09-25)
- [x] **Phase 4: ユーザー辞書・学習機能検証** - 選択頻度の記録と優先提示、fcitx5再起動後の永続化を実機で検証 (completed 2026-09-26)
- [x] **Phase 5: fcitx5統合・設定検証** - 設定フレームワーク経由の辞書パス/トリガーキー変更、モジュール登録、UI表示、起動時間を実機で検証 (completed 2026-09-26)

## Phase Details

### Phase 1: 実装済みベースライン（001-fcitx5-sekka-impl）

**Goal**: libsekka（Rust 2021）とfcitx5-sekka（C++20）としてSekka日本語入力エンジンの中核機能一式が実装されている
**Depends on**: Nothing (first phase)
**Requirements**: FR-001〜FR-016（コード実装ベースライン。実機検証と不具合修正はPhase 2〜5が担当）
**Success Criteria** (what must be TRUE):

  1. `cargo build` / `cargo cbuild --release`でlibsekkaがビルドでき、`cmake --build`でfcitx5-sekkaがビルドできる
  2. `cargo test`（libsekka）と`ctest`（fcitx5-sekka、`ENABLE_TEST=ON`時）の既存自動テストスイートがパスする
  3. 辞書の二重解放クラッシュとCtrl+J不動作の不具合は修正済みである（commit `6c714f3`）

**Plans**: 0 plans（本ロードマップ作成前にspec-kit `001-fcitx5-sekka-impl`として実装・完了済み。計画不要）

### Phase 01.1: 操作モデルを本家Sekka準拠に変更 (INSERTED)

**Goal**: fcitx5-sekkaの操作が本家Sekka（kiyoka/sekka Emacs版）と同じ打鍵感になる — Ctrl-Jで第1候補が即確定し、確定直後の再Ctrl-Jで候補を選び直せ、候補の構成・並びと選択モードのキーが本家に一致する
**Depends on**: Phase 1.1
**Requirements**: FR-001, FR-002, FR-003, FR-014（spec.mdの該当記述を本家準拠に改訂）
**Success Criteria** (what must be TRUE):

  1. ローマ字はプリエディットに溜まり、Ctrl-Jで第1候補が即コミットされる（候補ウィンドウは出ない）。辞書に一致がない語はひらがなが第1候補として確定される
  2. 確定直後（他のキーを挟まず）の再Ctrl-Jで確定語が消え、候補選択モード（プリエディット＋候補ウィンドウ）に入る。次=Ctrl-J/Ctrl-N/Space、前=Ctrl-P、確定=Enter、取消=Ctrl-G/q/Esc（元の確定語に戻る）、直接切替=Ctrl-A/U/I/K/L/E、その他のキー=確定して入力継続
     - **部分達成（2026-09-20 実機 UAT）**: SurroundingText 対応アプリでは成立する。非対応アプリでの確定語削除（G-01.1-2）と、選び直し中のフォーカス移動時のコミット先（G-01.1-4）は成立せず、**Phase 1.2 へ移管**した。実現方式そのものの再設計が必要なため（`01.1-CONTEXT.md` の追記を参照）
  3. 候補の構成と並びが本家どおりになる（大文字あり: 漢字→ひらがな→カタカナ→全角英字→半角英字、全小文字: ひらがな→カタカナ→英字→漢字）
  4. プリエディットにローマ字がある状態でCtrl-J以外の非文字キー（Enter/Space/記号/Esc等）を押すと、ローマ字のまま確定しキーもアプリに渡る
  5. spec.md（FR-003、受け入れシナリオ、エッジケース）が新しい操作モデルに合わせて更新され、cargo test / ctest がパスする

**Plans**: 5/5 plans executed（UAT で見つかった gap を閉じる 01.1-05 を追加。01.1-06 は Phase 1.2 に置き換えられ破棄）

Plans:
**Wave 1**

- [x] 01.1-01-PLAN.md — Ctrl-J 即確定と確定直後の選び直し（tracer: libsekka 状態機械 → C ABI → fcitx5-sekka の確定語削除・候補ウィンドウ）
- [x] 01.1-04-PLAN.md — spec.md と data-model.md を本家準拠の操作モデルに改訂（Wave 1 で 01.1-01 と並行）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01.1-02-PLAN.md — 候補の構成と並びを本家どおりに（D-07）＋選び直しの直接切替キー Ctrl-A/U/I/K/L/E

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01.1-03-PLAN.md — 選び直しの残りのキーとその他のキー（D-09）、入力中の非文字キーでローマ字確定＋キー転送（D-03）、修飾キー・BackSpace

**Gap closure（実機 UAT 2026-09-20 の指摘。`/gsd-execute-phase 01.1 --gaps-only`）**

- [x] 01.1-05-PLAN.md — 送りあり辞書引きキーを SKK okuri-ari 慣習に合わせ、辞書候補の表示を重複除去する（G-01.1-6a / G-01.1-6b）
- ~~01.1-06-PLAN.md~~ — **破棄（Phase 1.2 に置き換え）** — BackSpace フォールバックを1回呼びに戻す対症療法。守ろうとしていた経路が再設計で消える可能性が高いため実行しない

> **G-01.1-2 と G-01.1-4 は D-08（確定済みを取り返して選び直す設計）に帰着するため、Phase 1.2 へ移管した。** 対症療法では同じ種類の不具合が出続ける。分析は `01.1-CONTEXT.md` の追記と `.planning/codebase/CONCERNS.md` の Architectural Concerns を参照。

### Phase 1.2: 選び直しの実現方式を再設計 (INSERTED)

**Goal**: 確定済み文字列をアプリから取り返すことに依存しない形で選び直しを実現し、SurroundingText 非対応アプリでも、選び直し中にフォーカスが移っても、文字列が壊れない・他アプリへ漏れない
**Depends on**: Phase 1.1
**Requirements**: FR-001, FR-002, FR-003（D-08 の改訂に伴い spec.md の該当記述も改訂）
**Success Criteria** (what must be TRUE):

  1. 選び直しの実現方式が `deleteSurroundingText` にも BackSpace 転送にも依存しない（または、依存する場合は SurroundingText 対応アプリに限定され、非対応アプリでは選び直しが安全に無効化される）
  2. SurroundingText 非対応アプリ（端末など）で確定直後の再 Ctrl-J を行っても、文字列が二重になったり消え残ったりしない（G-01.1-2）
  3. 選び直し中に別ウィンドウへフォーカスを移しても、選択中だった候補が**他のアプリへ着弾しない**。元のアプリに入るか、安全に破棄されるかのいずれかで、挙動が文書化されている（G-01.1-4）
  4. Ctrl-J で第1候補が即座に確定したように**見える**（候補ウィンドウが出ない）という SC1 の打鍵感が維持されている
  5. D-08 の改訂内容が `01.1-CONTEXT.md` / `spec.md` に反映され、cargo test / ctest がパスする

**Background**: Phase 01.1 の実機 UAT（2026-09-20）で見つかった 4 gap のうち 2 件が D-08 に帰着した。本家 Sekka は Emacs バッファ内で動くため「確定 → 取り消して再変換」が原子的に成立するが、fcitx5 移植では確定済み文字列が別プロセスのプロトコル境界の向こう側にあり、取り返す確実な手段が存在しない。同フェーズの D-02 / D-06 はまさにこの SurroundingText 依存を理由に本家方式を退けているのに、D-08 が削除の段でそれを再導入していた。

**検討する設計案**（`01.1-CONTEXT.md` の追記より。discuss-phase で決定する）:

  - **遅延コミット案**: 第1候補をプリエディットに置いたまま候補ウィンドウを出さず、Ctrl-J 以外のキーが来た時点で初めて本当にコミットする。選び直しが純粋にプリエディット内の操作になり、削除も取り返しも不要。代償はプリエディットの下線表示と端末のプリエディット対応差
  - **正直な機能縮退**: SurroundingText 対応アプリでのみ選び直しを提供し、非対応アプリでは無効化する
  - **都度実体化（本家 Emacs 相当）**: 候補を動かすたびに削除＋再コミット。漏れはないが BackSpace 転送への依存が激増し、undo 履歴も汚す（非推奨）

**移管された gap**: G-01.1-2（BackSpace フォールバック破綻）、G-01.1-4（フォーカス先へ誤コミット）。根本原因は `.planning/debug/g-01.1-2-backspace-fallback.md` と `.planning/debug/g-01.1-4-focus-commit-wrong-ic.md` に診断済み。

**上流への報告**: fcitx5 の `WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を破棄して seat 共有オブジェクトへ書いている件は、どの設計案を選んでも上流へ報告する価値がある。

**採用した案**: **遅延コミット案**（`01.2-CONTEXT.md` の D-08改）。打鍵数は現状と同一（「日本語です」＋改行が 13 打鍵）であることを確認済み。見え方が耐えられなければ機能縮退案へ引き返す判断点を Wave 1 のチェックポイント（D-11）に置いた。

**Plans**: 5/5 plans executed

Plans:
**Wave 1**

- [x] 01.2-01-PLAN.md — 遅延コミットを libsekka から fcitx5-sekka まで1本通し、取り返し経路を両端で切る（tracer: D-08改 / D-10 / D-12 / D-13 / D-18 第1段）＋ 隔離 fcitx5 環境での見え方の目視確認（D-11 のチェックポイント）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01.2-05-PLAN.md — 不活性になった旧経路を記号ごと撤去する（D-18 最終形。手書きヘッダー → C++ 実装 → Rust エクスポートの順でリンクを壊さずに消す）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01.2-02-PLAN.md — フォーカス移動では何も送らず同一アプリ内の reset ではコミットする（D-14 / D-15）＋ 判定関数の GoogleTest
- [x] 01.2-03-PLAN.md — 確定表示状態の不変条件とキー種別ごとの単体・C ABI テスト（VALIDATION.md Wave 0 Gaps 1〜3、Pitfall 1 / 2 の再発防止）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 01.2-04-PLAN.md — spec.md / data-model.md / contracts を遅延コミットの状態機械に改訂し、01.1-CONTEXT.md と REQUIREMENTS.md を同期する（D-19 / SC5）

*注: プラン番号は作成順、実行順は `wave` / `depends_on` に従う。01.2-05 は 01.2-01 の分割で後から追加されたため番号が最後になっているが、実行は Wave 2 である。*

### Phase 01.3: 句読点・ASCII記号の変換を本家Sekka準拠にする (INSERTED)

**Goal**: `.` や `,` などの ASCII 記号がローマ字バッファに入り、Ctrl-J で辞書引きされて「。」「、」などに変換できる — 本家 Sekka と同じ打鍵で句読点が打てる
**Depends on**: Phase 1.2
**Requirements**: FR-001, FR-003（D-12 の「文字キー / 非文字キー」定義の改訂に伴い spec.md / data-model.md / contracts も改訂）
**Success Criteria** (what must be TRUE):

  1. `.` を入力して Ctrl-J を押すと辞書引きが行われ、候補に「。」「．」「・」「…」が現れる。`,` では「、」「，」が現れる。第1候補が何になるか（および学習で「。」が優先されるようになるか）は本家の挙動に合わせる
  2. `master-dict.db` にキー `.` / `,` のエントリが実在することを確認済みである。`libsekka/bin/sekka-dict-tool.rs` の `parse_skk_line` が ASCII キー行を取りこぼしていた場合はそれも修正されている
  3. 入力層が受け入れる ASCII 記号の範囲が、本家 `sekka-skip-chars`（`emacs/sekka.el:122`）から、本家で別の変換分岐を持つ文字（`=` はフレーズ検索、`` ` `` と `+` は送り仮名マーカー）を除いた集合として定義され、文書化されている
  4. Phase 1.2 の D-12「確定表示状態では Ctrl-J 以外のすべてのキーが表示中の語を1回だけコミットさせる」が維持されたまま、その先の「文字キー（転送しない・新しいローマ字入力の1文字目になる）/ 非文字キー（アプリへ転送）」の分類に ASCII 記号が正しく振り分けられる
  5. 01.2-03 が固定した C ABI テストの期待値（確定表示状態で `,` / `.` は `take_forward_key == 1`）が新しい分類に合わせて更新され、spec.md FR-003 / data-model.md / contracts も改訂され、cargo test / ctest がパスする
  6. 数字のみの入力を Ctrl-J で変換すると、全角数字 / 素の半角 / 各桁漢数字 / 位取り漢数字の4件ちょうどが候補になる（`2023` → `２０２３` `2023` `二〇二三` `二千二十三`）
  7. 数字で始まる語を Ctrl-J で変換すると、数字部分を `#` に置換した辞書引きにより数値入りの候補が出る（`2023nen` → `二千二十三年`）。`#` の個数と数字列の個数が一致しない候補は現れない
  8. 位取り漢数字が本家の上限（20桁）を超える桁数でも panic せず、実装した位配列の上限を超えたときは無変換の数字列へフォールバックする。20桁以下の出力は本家 `emacs/sekka-tests.el:139-216` のテストベクタと完全一致する

**Background**: Phase 2（コア変換フロー検証）の discuss で、ペンディング todo `.planning/todos/pending/punctuation-kutouten-conversion.md` の扱いを検討した結果、これを Phase 2 に組み入れないことにした（2026-09-20）。句読点修正は D-12 の「文字キー / 非文字キー」定義そのものの変更であり、`spec.md` FR-003・`data-model.md`・01.2-03 が固定したばかりの C ABI テスト期待値まで連動する。Phase 2 は「仕様どおりか」を測る E2E ハーネスを作るフェーズなので、その最中に仕様が動くと物差しを作りながら目盛りを動かすことになる。性質としても Phase 1.1 / 1.2 と同じ「本家準拠の操作モデルを直す」系統であり、検証フェーズの系統ではない。

**本家の機構**（todo に実測記録あり）: ローマ字変換テーブル経由ではなく**辞書引き**で実現されている。`data/SKK-JISYO.L.201501` に ASCII 記号そのものをキーとするエントリ（`, /，/、/` と `. /．/・/。/…;.../`）があり、Emacs 版では `sekka-select-mode-map` が ASCII 0〜127 を既定で `sekka-kakutei-and-self-insert` に割り当てているため、`.` がバッファに素の ASCII として self-insert され、その上で Ctrl-J を押すとキー `"."` で辞書が引かれる。学習も効く（`emacs/sekka-tests.el:894` に `(sekka-jisyo-kakutei "." "。")` のテストがある）。

**我々の現状**（C ABI プローブで実測、2026-09-20）: `,` / `.` は libsekka が非文字キーとして扱い、`consumed=0` でアプリへ素通しする。ローマ字バッファに残らないため、**Ctrl-J で変換する機会がそもそも存在しない**。

**Plans**: 3/3 plans executed

Plans:
**Wave 1**

- [x] 01.3-01-PLAN.md — 記号を末端まで通すトレーサ（`is_romaji_char` の記号拡張、厳密変換可否述語、入力形ディスパッチャ、分岐6＝完全一致辞書引きのみ。D-20 / D-22 / D-23 / D-25 / D-26 / D-27 / D-28）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01.3-02-PLAN.md — 数字変換の分岐2本（`#1`/`#2`/`#3` の本家テストベクタ移植と桁数上限の拡張、分岐3＝数字のみ、分岐4＝`#` 置換辞書引き、数字キーの受理。D-21 / D-31）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01.3-03-PLAN.md — 仕様・C ABI 契約・要件・ROADMAP 成功基準の改訂と発端 todo のクローズ、フルビルド + ctest のフェーズゲート（D-29 / D-30）

### Phase 01.4: 候補選択の学習をユーザー辞書へ配線する (INSERTED)

**Goal**: ユーザーが選んで確定した候補の選択頻度がユーザー辞書に実際に記録され、同一セッション内の次回変換でその候補が優先的に上位表示される
**Depends on**: Phase 1.3
**Requirements**: FR-012
**Success Criteria** (what must be TRUE):

  1. 確定パス（`sekka_context_confirm_candidate` → `SekkaContext::finalize_staged`）から `UserDict::record_selection()` が呼ばれ、選択した候補の頻度が記録される（現状は `user_dict.rs` 自身のテスト以外に呼び出し元がゼロ）
  2. `SekkaContext` が書き込み可能なユーザー辞書を識別して保持している（現状は `Vec<Arc<dyn Dictionary>>` としか持たず、どれがユーザー辞書か区別できないため構造上 `record_selection` を呼べない）
  3. 同一セッション内で `.` → Ctrl-J → `。` を確定したあと、再度 `.` → Ctrl-J で `。` が第1候補になる（`01.3-UAT.md` テスト2の再検証。D-25 が前提にしている挙動）
  4. `.planning/codebase/CONCERNS.md`（「`record_selection()` は記録するが `save()` を呼ばない」）と ROADMAP Phase 4 の SC2/SC4（「ユーザー辞書保存が未実装」）の記述が、実態（記録の配線自体が存在しなかった）に訂正されている
  5. `01.3-CONTEXT.md` D-25（181-185行）の打鍵列が実測値に差し替わっている。現行14打鍵 / 学習前20打鍵 / 学習後17打鍵。例示語は `master-dict.db` に実在する語を使い、候補選択中の Enter が確定のみで改行を送らない本家準拠の挙動（`emacs/sekka.el:137`）を反映する

**Scope note**: ディスクへの永続化（`sekka_context_save_dictionaries()` の実装、fcitx5 再起動後も学習が残ること）は Phase 4 のまま。本フェーズは「確定したら記録される」配線までを対象とする。

**Origin**: Phase 01.3 の実機UAT（`01.3-UAT.md` テスト2）で、学習が同一セッション内ですら効かないことをユーザーが発見。D-25 が「一時的なギャップ（Phase 4 で解消）」という前提で採択されていたが、その前提が成立していなかったため、Phase 2 の前に配線を通すことにした（2026-09-22）。

**Plans**: 4/4 plans executed（4本目は `01.4-VERIFICATION.md` の gaps_found（5/7）を閉じる gap closure）

Plans:
**Wave 1**

- [x] 01.4-01-PLAN.md — 学習の配線を末端まで通すトレーサ（`Candidate` の来歴フィールド、`Dictionary` トレイトへの `record_selection`、`flush_last_commit` からの記録、`set_dictionaries` の ReadWrite 先頭化、D-38 の2機構の回帰テストと C ABI 一巡テスト。D-32〜D-39 / D-41層1・層2）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01.4-02-PLAN.md — SC4 の文書訂正と仕様同期（CONCERNS.md / ROADMAP §Phase 4 を sled の実態へ訂正、spec.md に学習挙動と本家との差、data-model.md に来歴フィールド、C ABI 契約書に並び替え振る舞い、REQUIREMENTS.md の FR-012 traceability。D-40 / D-42）
- [x] 01.4-03-PLAN.md — SC5 の打鍵列を実測して差し替え、実機 UAT の準備（`master-dict.db` の検査、C ABI での打鍵数測定、01.3-CONTEXT.md D-25 の3行差し替え、フルパイプライン再ビルドと隔離 fcitx5 での再検証手順。D-41層3）

**Wave 3** *(gap closure — `01.4-VERIFICATION.md` gaps_found 5/7 を閉じる)*

- [x] 01.4-04-PLAN.md — 検証で失敗した must-have 2件の是正（spec.md の D-33 分岐4の記録例を実測値へ訂正＝WR-01 / gap 2、REQUIREMENTS.md の FR-012 Status を Phase 4 完了待ちの Pending へ戻し恒久注記を追加＝gap 1、および 01.4-01/03 SUMMARY の誤った要件完了宣言の訂正＝gap 1 の構造的根本原因）

### Phase 2: コア変換フロー検証

**Goal**: ユーザーがローマ字を入力しCtrl-Jで変換すると、Sekka独自の大文字規則に従って正しい候補が低遅延で表示され、キー操作で選択・確定できる
**Depends on**: Phase 1.3
**Requirements**: FR-001, FR-002, FR-003, FR-014
**Success Criteria** (what must be TRUE):

  1. `nihongo`+Ctrl-J → 「にほんご」、`Nihongo`+Ctrl-J → 「日本語」、`kanJi`+Ctrl-J → 「感じ」、`OkonaU`+Ctrl-J → 「行う」（大文字規則4パターン、SC-002）が、まず `UpdateFormattedPreedit` としてプリエディットに現れ、この時点では `CommitString` は出ず、続く1キーで同じ文字列が `CommitString` としてアプリへ届く（D-47）
  2. ローマ字入力からCtrl-J押下、`UpdateFormattedPreedit` 受信までのE2E遅延が100ms以下であることを実測で確認する（SC-001、変換はローカルで完結）。計測区間はCtrl-Jの `ProcessKeyEvent` 送信から `UpdateFormattedPreedit` 受信までとする（遅延コミットではCtrl-Jが `CommitString` を出さないため。02-CONTEXT.md Claude's Discretion第1項）
  3. Ctrl-Jは第1候補をプリエディットへ置くだけで実コミットはCtrl-J以外の次のキーで1回だけ起きる（D-08改）、確定表示状態からの再Ctrl-Jで選び直しへ入る、次=Ctrl-J/Ctrl-N/Space・前=Ctrl-P・確定=Enter（確定のみで改行は送らない）・取消=Ctrl-G/q/Esc（確定表示状態のプリエディットに戻る。削除も再コミットもしない）・直接切替=Ctrl-A/U/I/K/L/E・その他のキーは確定して入力継続する（D-09/D-12）
  4. 確定表示状態ではCtrl-J以外のすべてのキーが表示中の語を1回だけコミットさせ、キー自身の扱いが種別で分かれる。非文字キー（Enter・Space・Esc・Tab・矢印・Ctrl/Alt/Super付き）は転送され、文字キー（英字a-z・A-Z、数字0-9、記号 `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）は転送されず新しいローマ字入力の1文字目になる（D-12/D-20/D-21/D-28）。辞書に一致がない語はひらがなが第1候補として確定され、未変換のローマ字は非文字キーでローマ字のまま確定される（エッジケース）
  5. 記号・数字の入力形分岐（01.3の分岐3/分岐4/分岐6）がE2Eで回帰する。`.` + Ctrl-J + Ctrl-Jの候補先頭4件が `．` `・` `。` `…` の順、`2023` + Ctrl-Jの候補がちょうど4件（`２０２３` / `2023` / `二〇二三` / `二千二十三`）、`2023nen` + Ctrl-Jが `二千二十三年` になる
  6. 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである

**検証経路**: ヘッドレスDBus一本で行う（D-43。`WAYLAND_DISPLAY` / `DISPLAY` をunsetし、隔離dbus-daemon上のfcitx5を `org.fcitx.Fcitx.InputContext1` の `ProcessKeyEvent` で駆る）。waylandim固有の挙動（D-14〜D-17）は本フェーズでは再検証しない（D-44。根拠は `01.2-VERIFICATION.md` のSC3/SC4実機VERIFIED記録と `fcitx5-sekka/test/focus_policy_test.cpp` のGoogleTest 3件）

**Plans**: 7/7 plans executed

Plans:
**Wave 1**

- [x] 02-01-PLAN.md — 物差しを先に正す（ROADMAP Phase 2 成功基準の D-50 改訂と、ハイフン `-` の分類確定）
- [x] 02-02-PLAN.md — E2E 実行環境の導入（jeepney / pytest の正当性確認チェックポイント、flake.nix devShell、pytest.ini）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02-03-PLAN.md — E2E ハーネスのトレーサ（隔離 dbus-daemon + ヘッドレス fcitx5 の fixture、ミニ辞書、`Nihongo`+Ctrl-J+`d` の疎通1本、D-46 の隔離不変条件テスト）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 02-04-PLAN.md — 大文字規則4パターン（SC1）と E2E 遅延の実測（SC2）
- [x] 02-05-PLAN.md — 選び直しのキーマップと確定表示状態のキー種別（SC3 / SC4）
- [x] 02-06-PLAN.md — 記号・数字の入力形分岐（SC5）とエッジケース

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 02-07-PLAN.md — 検証で見つかった不具合の修正と、3層（cargo test / ctest / pytest e2e）の全面再検証（SC6）

*注: Wave 3 の3プランは production コードを一切変更せず、赤になったケースを `.planning/debug/` の診断として 02-07 へ送る。同じファイルへの同時修正を構造的に防ぐため。*

### Phase 02.1: あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す (INSERTED)

**Goal**: タイプミスを含むローマ字入力から意図した語に戻れるようになり（本家と同じローマ字同士のJaro-Winkler）、マスター辞書がシステム領域に読み取り専用で置けるようになり、その生成がビルドプロセスに載る
**Depends on**: Phase 2
**Requirements**: FR-005, FR-009, FR-011, FR-015（いずれも実装。実機検証はPhase 3）
**Success Criteria** (what must be TRUE):

  1. あいまい検索が**ローマ字同士**のJaro-Winklerで行われる。辞書のひらがなキーは正準ヘボンローマ字に変換して索引され、クエリはユーザーが打った生のローマ字がそのまま使われる。閾値は本家と同じ0.94で、長さ差足切り（min/max ≥ 0.70）が入っている（03-CONTEXT.md D-57）
  2. 本家 `emacs/sekka-tests.el` のJW類似度テストとかな→正準ヘボン変換テストのベクタが `cargo test` に移植され、完全一致で通る（`henka`→`henkan` が0.94以上、`shizengengos`→`shizengengoshori` が0.94以上、`henkan` vs `xyz` が0.5未満、`へんかん`→`henkan`、`しぜんげんごしょり`→`shizengengoshori`、`にっき`→`nikki`、`まっちゃ`→`matcha`、`かんじ`→`kanji`。D-68）
  3. ローマ字プレフィックス（2/3/4文字、クエリ長で適応）の索引が**ビルド時に** `sekka-dict-tool` によってマスター辞書へ焼き込まれ、実行時はバケットを引くだけになる。Ctrl-Jごとの辞書全走査（現状はかな1文字の `prefix_search` ＋全値のJSONデシリアライズ）が消えている（D-59）
  4. マスター辞書が**書き込み権限を要求しない不変フォーマット**（キー順ソート＋mmap＋二分探索、ローマ字索引を同梱）になり、root所有・読み取り専用の `/usr/share/fcitx5/sekka/` に置いた辞書を一般ユーザーのfcitx5が開ける。ユーザー辞書はsledのまま（D-61）
  5. マスター辞書の生成が `fcitx5-sekka/CMakeLists.txt` のビルドプロセスに統合され、SKK-JISYO.Lはバージョンとチェックサムを固定して取得される（オフラインビルドの逃げ道つき）。手動の `nkf` ＋ `sekka-dict-tool` 手順に依存しない（FR-015、D-62 / D-63）
  6. 辞書ロードの失敗が「存在しない／開けない／壊れている」の3種別に区別されてC ABIへ上がる。存在しないパスに対して黙って空の辞書を作る現在の挙動が消えている（D-64）
  7. `sekka_context_get_candidates` の `count` が実際に書き込んだ要素数と常に一致し、`sekka_free_candidate_list` がポインタを解放し損ねない（todo `get-candidates-count-mismatch`。`01.2-REVIEW` WR-01 → `01.4-REVIEW` WR-01 で2度指摘され未解消）
  8. `spec.md` FR-005 / FR-009 / FR-011 / FR-015、`data-model.md`、`contracts/libsekka-capi.md` が上記に合わせて改訂され、cargo test / ctest / 既存のpytest E2E（ミニ辞書の11件）がすべてパスする

**Background**: Phase 3（辞書・あいまい検索検証）のdiscussで、検証を始める前に潰しておくべき設計上の乖離が4件見つかった（2026-09-23）。

**本家の調査結果**（`emacs/sekka-jarowinkler.el` / `emacs/sekka-henkan.el` を読んで確認）: 本家のあいまい検索は**ローマ字同士**のJaro-Winkler（閾値0.94、2/3/4文字プレフィックス索引、長さ差足切り）と SymSpell（かなキー、編集距離≤1）の二段構え。我々は**かな同士**のJW 0.8のみで、件数上限もない。

**実測**（フル辞書175,789キー、release、2026-09-23）: `Nihongo`→295候補/4.6ms、`Kanji`→556候補/24.5ms、タイプミス `Nihogno`→「二歩」6候補（意図した「日本語」に戻れない）。効いてほしい場面で効かず、要らない場面で数百件に膨らむ。原因は比較対象がかなであること（`Nihogno` は「にほgの」という別物になる）と閾値が緩いこと。

**sledの構造的な問題**（実測）: ①辞書パスが存在しないと `sled::open` は**空のDBを黙って新規作成して成功を返す** ②辞書ディレクトリが読み取り専用だと Permission denied で開けない。②により既定の配布先 `/usr/share/fcitx5/sekka/` にroot所有で置くと原理的に動かない。開発環境で動いていたのは `.sekka-prefix` 配下が書き込み可だったからにすぎない。

**FR-015の実体がない**: CMakeにもflakeにも辞書生成ルールがなく、62MBの `master-dict.db` は手動の `nkf` ＋ `sekka-dict-tool` で作られたgit管理外の成果物である。

性質としてはPhase 01.1 / 01.2 / 01.3 / 01.4 と同じ「本家準拠に直す」系統であり、検証フェーズの系統ではない。Phase 3の最中にこれらを直すと、Phase 2のdiscussが句読点について述べたのと同じ「物差しを作りながら目盛りを動かす」状態になる。

**スコープ外**: 辞書エラーのユーザーへの提示（notificationsアドオン連携）はPhase 5（D-65）。SymSpellによる曖昧検索の第2層はDeferred（D-58、`spec.md` FR-011はJaro-Winklerしか要求していない）。候補件数の上限は置かない（D-60、閾値で自然に落ちる）。

**Canonical refs**: `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md`（D-55〜D-72。**本フェーズの決定はすべてここにある**）、`emacs/sekka-jarowinkler.el`、`emacs/sekka-henkan.el`、`emacs/sekka-tests.el`（kiyoka/sekka）

**Plans**: 6/6 plans executed

Plans:
**Wave 1**

- [x] 02.1-01-PLAN.md — 不変辞書フォーマットとローマ字索引（one-way のレイアウト決定チェックポイント＋tracer: ミニ辞書1本を書き出し→mmap→索引→`nihogno` から `にほんご` へ端から端まで。D-68 のかな→正準ヘボン変換ベクタ5件と `DictError` 3種別を含む）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02.1-02-PLAN.md — 変換経路をローマ字クエリへ作り直す（D-57 閾値0.94・長さ差足切り／D-74 送りありはあいまい検索なし／D-73 ユーザー辞書のメモリ索引）
- [x] 02.1-03-PLAN.md — `sekka-dict-tool` を EUC-JP 対応＋不変フォーマットのライターへ（FR-015 の生成側）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 02.1-04-PLAN.md — 辞書エラー3種別の C ABI（D-64）と候補リストの count/free 契約（SC7、folded todo）
- [x] 02.1-05-PLAN.md — 辞書生成の CMake ビルド統合（D-62 / D-63 / D-76、既定OFF）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 02.1-06-PLAN.md — `spec.md` / `data-model.md` / `contracts/libsekka-capi.md` の改訂と、ミニ辞書 E2E 11件を含む全テストの回帰（SC8 / D-77）

*注: FR-009 は Phase 5（ユーザーへの提示）まで二相要件のため、本フェーズのどの PLAN の frontmatter にも `requirements: [FR-009]` を置いていない（REQUIREMENTS.md「Note on FR-009」）。実装（3種別の検知）は 02.1-01 と 02.1-04 が行う。*

### Phase 3: 辞書・あいまい検索検証

**Goal**: マスター辞書が正しく読み込まれ、タイプミスを含む入力にもあいまい検索で適切な候補が提示され、辞書障害時もユーザー操作がブロックされない
**Depends on**: Phase 2.1
**Requirements**: FR-005, FR-009, FR-010, FR-011, FR-015（いずれも実機検証。実装はPhase 2.1。FR-009は検知のみで提示はPhase 5）
**Success Criteria** (what must be TRUE):

  1. ビルド時にSKK-JISYO.Lから生成されたマスター辞書がロードされ、かな漢字変換に使用される（FR-015）。クリーンなワークツリーからビルドして生成された辞書で検証する。**フル辞書はビルド時生成物であり、Phase 2.1 D-76 により辞書生成は既定OFFなので、生成オプション（`-DSEKKA_BUILD_DICT=ON`）を明示してビルドしたうえで検証すること**
  2. タイプミスを含むローマ字入力に対し、Jaro-Winklerあいまい検索により意図した候補が提示される（SC-007）。合否はPhase 2.1が `cargo test` に移植した本家 `emacs/sekka-tests.el` のテストベクタで固定したうえで、E2Eでは代表的なタイプミス数件が実機で意図した語に戻れることを確認する（03-CONTEXT.md D-68）
  3. 辞書ファイルが見つからない、開けない、破損している場合でも**入力操作がブロックされず**（ローマ字入力と確定が平常どおり動く）、その**3種別がC ABI経由で識別できる**（SC-003の前半、FR-009の検知側）。ユーザーへの提示（fcitx5の通知機構）はPhase 5の担当であり本フェーズでは測らない（03-CONTEXT.md D-64 / D-65 / D-66）
  4. 変換処理中に外部ネットワーク通信が発生しないことを確認する（FR-010）。依存クレートの静的監査とE2E実行中の動的確認（`strace` で `connect` / `socket` を観測）の二段で行う。ビルド時のSKK-JISYO.L取得はランタイム要件ではないため対象外（03-CONTEXT.md D-71）
  5. **フル辞書（175,789キー）でも** Ctrl-Jの `ProcessKeyEvent` 送信から `UpdateFormattedPreedit` 受信までのE2E遅延が100ms以下である（SC-001）。Phase 2はミニ辞書でしか測れておらず、SC-001は本来フル辞書での要件である（03-CONTEXT.md D-69）
  6. 検証で発見した不具合がすべて**処置**され（このフェーズ内で修正するか、引き渡し先を明示して後続フェーズへ送る）、上記1〜5が再検証済みである。**D-82（訓令式 `Konnitiha` の不到達）は本フェーズの修正対象外**とする —— 03-05 が本家調査つきで根本原因（本家は SymSpell 第2層で拾っており、我々は D-58 でそれを Deferred にしている）まで特定し、人間が `checkpoint:decision` で方針④（SymSpell 第2層の引き上げ）を採ったうえで、実装は **Phase 03.1** へ切り出した。`e2e/test_fuzzy_search.py` の当該テストは `xfail(strict=True)` のまま残し、Phase 03.1 が緑化した瞬間に XPASS で検知できる状態を維持する

**検証経路**: Phase 2のE2Eハーネス（`e2e/`、隔離dbus-daemon＋ヘッドレスfcitx5）を拡張する。Phase 2が固定したミニ辞書テスト11件はそのまま回帰として残し、Phase 3が追加するテストだけフル辞書を使う（pytestマーカーで分離。03-CONTEXT.md D-67。D-52の「期待値がミニ辞書に紐づく」costly評価を尊重し、既存11件の期待値は書き換えない）。候補列の期待値はD-49の粒度（第1候補とグループ順の性質のみ）を維持する（D-70）。

**Canonical refs**: `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md`（D-55〜D-72、および D-78〜D-90）

**Plans**: 6/6 plans executed

Plans:
**Wave 1**

- [x] 03-01-PLAN.md — フル辞書 E2E の土台とロード検証（tracer: SKK-JISYO.L 探索＋SHA256 照合 → `sekka-dict-tool` 生成 → 隔離 fcitx5 → Ctrl-J。SC1 は `-DSEKKA_BUILD_DICT=ON` の CMake 生成物で固める）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03-02-PLAN.md — SC2: D-83 の6類型のタイプミスベクタを D-84 の2段粒度で固める（`Konnitiha` は `xfail(strict=True)` で赤スタート）
- [x] 03-03-PLAN.md — SC3 / SC4: 辞書が無い・壊れている2ケースで入力がブロックされないこと（D-90）と、`cargo tree` 静的監査＋`strace` 動的確認による FR-010（D-88）
- [x] 03-04-PLAN.md — SC5: フル辞書でのウォーム定常遅延（`Nihongo` / `Kanji`、D-86）とコールド初回遅延（D-85）、RSS の記録（D-87）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 03-05-PLAN.md — SC6: D-82（訓令式 `Konnitiha` の不到達）を本家調査 → 人間の方針決定（checkpoint）→ 実装 → 6類型の緑化で決着させる

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 03-06-PLAN.md — SC6 の締め: 発見した不具合の棚卸しと処置（D-89 の境界）、pytest E2E を自動ゲートへ（D-80）、3層一括グリーン

### Phase 03.1: 訓令式ローマ字のあいまい検索をSymSpell第2層で本家準拠に戻す (INSERTED)

**Goal**: 訓令式ローマ字を含むタイプミスから意図した語に戻れるようになる。本家と同じ「完全一致 → JW=1.0 → SymSpell → JW<1.0」の4段構造へ戻し、D-58 で Deferred にした第2層を埋める
**Depends on**: Phase 3
**Requirements**: FR-011（Phase 02.1 が JW を実装、Phase 3 が実機検証、本フェーズが SymSpell 第2層。Phase 03.1 完了まで FR-011 は `Pending`）
**Success Criteria** (what must be TRUE):

  1. かなキー同士の編集距離1以内を引く SymSpell 第2層が `libsekka/src/context.rs` の `lookup_dictionary` に入り、本家 `emacs/sekka-symspell.el` と同じ「完全一致 → JW=1.0 → SymSpell → JW<1.0」の4段になる（D-58 の Deferred を解除。03-05 Task 2 で人間が選んだ方針④）
  2. `e2e/test_fuzzy_search.py` の `Konnitiha` テストから `xfail(strict=True)` が外れ、D-83 の6ベクタすべてが緑（`xfailed` も `xpassed` も0件）
  3. 03-02 が固定した他5ベクタ（`Nihogno` / `Kanzi` / `Nihonngo` / `Henka` / `Shizengengos`）の第1候補と上位5件包含が無変更
  4. ミニ辞書 E2E 69件と `libsekka/src/context.rs` のゴールデンテストが期待値無変更で緑。候補の並びが変わった場合は、変化した候補が1件ずつ理由（長さ差足切り／閾値未満／新しく索引に当たるようになった）つきで記録されている。**第1候補が変わったベクタが1つでもあれば打鍵数が変わるため人間に相談する**
  5. SC-001（フル辞書での Ctrl-J E2E 遅延 100ms 以下）が SymSpell 索引の追加後も維持される。Phase 3 の実測ベースライン（`Nihongo` 中央値 0.64〜0.67ms / `Kanji` 中央値 1.55〜1.70ms）と比較して記録する
  6. `03-REVIEW.md` の WR-01 / IN-01（`isolated_fcitx5` と `sekka_session_factory` の起動ロジック二重化、`_terminate_process` のデッドコード）が解消されている

**Background**: Phase 3 の 03-05 が D-82（訓令式 `Konnitiha` → `今日は` の不到達）を調査し、原因が JW 閾値の調整不足ではなく **D-58 で SymSpell 第2層を Deferred にした設計判断**そのものであることを実測で確定させた（`jaro_winkler_similarity("konnitiha","konnichiha")` = 0.9333 < 0.94。本家も JW 層だけなら同じく届かないが、本家は SymSpell 層で「こんいちは」→「こんにちは」を編集距離1で拾っている）。人間が方針④を選んだうえで、設計変更には discuss-phase からのサイクルが相応しいとして本フェーズへ切り出した。

**Canonical refs**: `.planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md`（調査結果・4案比較・回帰リスク）、`.planning/todos/pending/e2e-fcitx5-launch-logic-duplicated.md`（SC6 の対象）、`.planning/phases/03-dictionary-fuzzy-search/03-05-SUMMARY.md`、`03-CONTEXT.md` D-58 / D-82 とその訂正

**Plans:** 5/5 plans complete

Plans:

**Wave 1**

- [x] 03.1-01-PLAN.md — SymSpell 索引を辞書ファイルへ同梱し「こんいちは」→「こんにちは」を1本通す（tracer: フォーマット v2 確定の checkpoint → `symspell.rs` 新設 → CSR 索引の書き込みと mmap 読み取り → `Candidate.tier` → `lookup_dictionary` の第2層。D-91〜D-94 / D-96）
- [x] 03.1-03-PLAN.md — SC6: `e2e/conftest.py` の fcitx5 起動ロジックを共通フィクスチャへ寄せ、`_terminate_process` の実体のないストリームクローズ節を落とす（03-REVIEW.md WR-01 / IN-01）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03.1-02-PLAN.md — 本家 `sekka-symspell-search` の残り3経路と送りありキー後回しソート、ユーザー辞書のオンメモリ索引、`Candidate.tier` の仕様反映（D-94 / D-95 / D-96 / D-97）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 03.1-04-PLAN.md — 候補列を再現可能に測るツールを新設してフル辞書で実測し、ベースラインとの差分を1件ずつ理由つきで記録する。第1候補が動いていたら止まる（D-89② / D-89③ の checkpoint）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 03.1-05-PLAN.md — `Konnitiha` の赤いベクタを外して6ベクタを実機で緑にし（SC2 / SC3）、SC-001 の遅延・RSS 内訳・辞書サイズを実測記録してフェーズゲートを通す（SC5）

### Phase 4: ユーザー辞書・学習機能検証

**Goal**: ユーザーが選択した変換候補の頻度が学習され、fcitx5を再起動しても優先候補として表示され続ける
**Depends on**: Phase 3
**Requirements**: FR-012, FR-013
**Success Criteria** (what must be TRUE):

Phase 01.4 で学習の記録配線（`record_selection` が `flush_last_commit` から呼ばれる）は完了済み。以下はそれを前提として読む。

  1. 同じ読みに対し繰り返し選択した候補が、以降の変換で優先的に上位表示される（FR-012）
  2. 選択頻度データがユーザー辞書ファイルに実際にディスクへ永続化される（sled の既定設定（`flush_every_ms: Some(500)` による周期フラッシュ＋`Db` の Drop 時フラッシュ）により副作用としては既に落ちている見込みであり、Phase 4 の課題は `sekka_context_save_dictionaries()` に実効を持たせて明示的なタイミング制御を入れることである。D-42）
  3. fcitx5を再起動（`fcitx5 -r`）した後も学習済みの優先順位が保持されている（FR-013）
  4. 検証で発見した不具合（Phase 01.4 で記録の配線自体は完了しており、残課題は `sekka_context_save_dictionaries()` の明示的なタイミング制御と、実機（`fcitx5 -r` 前後）での学習データの残存確認である）はすべて修正され、上記1〜3が再検証済みである

**Canonical refs**: `.planning/phases/04-user-dictionary-learning/04-CONTEXT.md`（D-98〜D-103）、`04-RESEARCH.md`、`04-PATTERNS.md`、`04-VALIDATION.md`

**Plans**: 5/5 plans executed

Plans:
**Wave 1**

- [x] 04-01-PLAN.md — 再起動E2Eの土台と D-98 のベースライン実測（tracer: 隔離 fcitx5 を2回起動 → 学習 → 終了 → 再起動 → 候補列。実装は1行も変えずに測り、①②③の選択は `checkpoint:decision` でユーザーが決める）

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 04-02-PLAN.md — libsekka の保存経路を完成させる（`Dictionary::save()` / `SekkaContext::save_dictionaries()` / C ABI 2本の実効化 = D-102、`record_selection` の `fetch_and_update` 原子化 = D-103）
- [x] 04-03-PLAN.md — SC2: `sekka-dict-tool dump` を足し（D-101）、fcitx5 終了後のユーザー辞書を「読み → 語 → 頻度」で直接検証する（D-33 の送りあり記録形も併せて目視）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 04-04-PLAN.md — SC3: `04-SAVE-TIMING.md` の選択どおりに保存タイミングを実装し（D-98 / D-102）、`SekkaEngine::save()` の ctest と SIGTERM / `fcitx5 -r` の合否E2E、SIGKILL の記録専用テストを置く（D-99 / D-100）

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 04-05-PLAN.md — SC1 / SC4: 契約書・spec・CONCERNS を実態へ合わせ、実 Wayland での目視 UAT を1回行い、`phase.complete` による二相要件の誤った書き戻しへの検出と差し戻しを備える

### Phase 5: fcitx5統合・設定検証

**Goal**: Sekkaがfcitx5の入力メソッドとして正しく登録・表示され、設定画面から辞書パスとトリガーキーを変更でき、標準UIと一貫した操作感で起動を遅延させない
**Depends on**: Phase 4
**Requirements**: FR-004, FR-006, FR-007, FR-008, FR-009
**Success Criteria** (what must be TRUE):

  1. `fcitx5-configtool`の入力メソッド選択画面にSekkaが表示され、追加・切り替えができる（fcitx5モジュールとして正しく登録、FR-008）
  2. 候補ウィンドウ・プリエディットがfcitx5標準API（InputContext、CandidateList）を通じてUI表示され、ユーザーのデスクトップテーマに従い、他のfcitx5入力メソッドと同じ操作感になっている（FR-006, SC-005）
  3. 設定画面から辞書ファイルパスと変換トリガーキーを変更でき、fcitx5再起動なしに反映される。設定はfcitx5の設定フレームワーク（`GetConfig`/`SetConfig`）経由で反映され、合否は変換挙動が変わるところまで取る（FR-004, FR-007, SC-004。D-106）
  4. Sekkaモジュールの起動時間がfcitx5全体の起動を遅延させない。sekkaを有効にした場合と無効にした場合の起動時間の中央値差で判定する（SC-006。D-118 / D-119）
  5. 辞書ロードに失敗したとき、fcitx5の通知機構（notificationsアドオン）でユーザーに伝達される（FR-009。Phase 02.1 / Phase 3の検知側に対する提示側。D-105）
  6. 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである

**Plans**: 6/6 plans executed
**UI hint**: yes

Plans:

**Wave 1**

- [x] 05-01-PLAN.md — FR-007 tracer: `getConfig()`/`setConfig()` と `Key::checkKeyList` による トリガー判定と `sekka_context_trigger()` を1本の経路として端から端まで通す（D-104 / D-108 / D-110 / D-106）。あいまい検索閾値を設定面から落とす（D-112）。D-109 / D-111 を回帰で固定

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 05-02-PLAN.md — FR-004 / FR-008: 配布メタデータ4点（D-107）と `AvailableInputMethods`/`GetAddonsV2`/両URIの`GetConfig`による登録状態の実測、辞書パス差し替えが候補列に現れるまで（D-106）
- [x] 05-03-PLAN.md — FR-006: 候補ラベルの空文字列化（D-115）とクリック確定（D-116）、`InputContext1` の標準シグナルによる自動側の検証（D-117）
- [x] 05-04-PLAN.md — SC-006: `OnDemand=True` を `/proc/<pid>/maps` で直接観測し、sekka ありなしの起動時間差で判定する（D-118 / D-119）。RSS 制約の取り下げ（D-120）

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 05-05-PLAN.md — FR-009: notifications アドオンへの任意依存と辞書ロード失敗の通知（D-105）、偽の通知デーモンによるE2E

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 05-06-PLAN.md — 仕様・C ABI契約書・ロードマップ・要件表・所見の5層を実態へ合わせ（D-113 / D-114）、`merge_candidate` の doc を足し、実 Wayland の目視 UAT を1回行う（D-117 / D-105）

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 1.1 → 1.2 → 1.3 → 1.4 → 2 → 2.1 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. 実装済みベースライン | 0/0 | Complete | 2026-09-19 |
| 1.1. 操作モデルを本家Sekka準拠に変更 (INSERTED) | 5/5 | Complete    | 2026-09-20 |
| 1.2. 選び直しの実現方式を再設計 (INSERTED) | 5/5 | Complete    | 2026-09-20 |
| 1.3. 句読点・ASCII記号の変換を本家Sekka準拠にする (INSERTED) | 3/3 | Complete    | 2026-09-22 |
| 1.4. 候補選択の学習をユーザー辞書へ配線する (INSERTED) | 4/4 | Complete    | 2026-09-22 |
| 2. コア変換フロー検証 | 7/7 | Complete    | 2026-09-23 |
| 2.1. あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す (INSERTED) | 6/6 | Complete    | 2026-09-23 |
| 3. 辞書・あいまい検索検証 | 6/6 | Complete    | 2026-09-23 |
| 3.1. 訓令式ローマ字のあいまい検索をSymSpell第2層で本家準拠に戻す (INSERTED) | 5/5 | Complete    | 2026-09-25 |
| 4. ユーザー辞書・学習機能検証 | 5/5 | Complete    | 2026-09-26 |
| 5. fcitx5統合・設定検証 | 6/6 | Complete    | 2026-09-26 |
