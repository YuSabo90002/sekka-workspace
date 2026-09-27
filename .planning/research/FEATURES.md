# Feature Research

**Domain:** 日本語IME（fcitx5アドオン）— ユーザー単語登録モードと Alt 素通し
**Researched:** 2026-09-27
**Confidence:** MEDIUM（本家Sekkaのソースは直読で HIGH 相当。他IME・端末慣習は Web 検索ベースで LOW〜MEDIUM）

## 前提: PROJECT.md がすでに確定した設計判断

このmilestoneでは以下が**ユーザー判断として確定済み**（`.planning/PROJECT.md` Current Milestone / Key context）であり、本ドキュメントはこれを覆す提案をしない。あくまで「確定した設計の中で、細部（打鍵・エッジケース）をどう詰めるか」の判断材料を並べる。

- 登録UIは **IME内の登録モード**（案A採用、外部ツール/まとめて登録は不採用）
- Alt素通しは**常時有効・設定トグルなし**（モードレス優先、Meta用途は犠牲にする）
- **削除機能はスコープ外**（本家にも無い）

## Feature Landscape

### Table Stakes（無いと "IME内単語登録" と呼べない）

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| 変換中に未知語へ気づいた時点で登録モードに入れる（Ctrl-R） | SKK系IME（本家Sekka、ddskk、libskk系すべて）の共通体験。「候補に出ない→その場で入力→登録」が一連の流れであることが期待値 | LOW | 本家は候補選択モード(`sekka-select-mode-map`)の`C-r`に`sekka-add-new-word`をbind。Sekkaも同じ状態（`Selecting`相当）で受ける設計が自然 |
| 読みは登録対象の変換キー（ひらがな）を自動で引き継ぐ | ユーザーに読みを再入力させるのは本家にも他IMEにも無い冗長操作。読み間違いの温床にもなる | LOW | 本家は`kouho`の`hiragana`（現在の候補の読み）をそのまま`yomi`として使う |
| 登録モード内でSekka自身の変換（ローマ字→かな漢字）が使える | 「単語」を漢字で登録したいのに平仮名しか打てないのでは登録の価値が半減する。本家もlibskkも登録中に通常の変換機構を再利用する | MEDIUM | libskkのCLI実例 `▼かぱ【▼蚊】` が示す通り、登録モード中の変換は**入れ子（再帰）**になり得る。Sekkaで同じ挙動を狙うなら、登録モードのpreedit内部でもう一段の変換状態を持つ必要がある |
| Enterで登録し、同時にアプリへ確定（コミット）される | 「登録だけして画面に何も入力されない」は達成感がなく手戻りになる。本家も登録完了と同時に元のバッファへ`sekka-replace-kakutei-word`で確定 | LOW〜MEDIUM | v1.2で確立した「確定は`flush_last_commit`の一本道」（D-34/D-37）にどう合流させるかが設計の肝。学習記録（`record_selection`相当）にも同じ経路で乗せるのが一貫する |
| キャンセル操作（登録を取りやめて元の変換状態に戻る） | ddskk・fcitx5-skk(libskk)・skk.vimいずれもC-gまたはEscでキャンセルを提供。「登録モードに入ったが気が変わった/間違えた」を救えないと事故率が高い | LOW | ddskk: C-g。skk.vim: 独自にC-cも追加した実績あり（ユーザーの要望で後から足された経緯＝キャンセルキーの需要は実証済み）。Sekkaの既存操作体系（Escでキャンセル）と揃えるのが一貫性が高い |
| 空の単語での登録試行を弾く（登録しない） | 本家は`(> (length yomi) 0) (> (length tango) 0)`を両方満たさないと`sekka-jisyo-register-word`を呼ばない。空登録はゴミエントリになり以後の変換候補を汚染する | LOW | Sekkaでも同条件（読み非空 かつ 単語非空）をEnter時のガードにするのが妥当 |

### Differentiators（Sekkaとして選べる差別化）

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| 登録語がローマ字索引経由のあいまい検索にも即座に乗る | 本家はJaro-Winklerインデックスへの追加を`sekka-jisyo-register-word`内で明示的に行っており（新規キーのみ）、これはSekkaのD-73（ローマ字索引）と直接対応する。他IME（Mozc/Anthy）の外部辞書ツール登録では「次回起動時に反映」等のタイムラグがある実装も珍しくないため、即時反映は体感差になる | MEDIUM | PROJECT.mdのActive要件に明記済み（「登録した語が以後の変換で候補に出る」）。実装はユーザー辞書のsledエントリ追加＋ローマ字索引再構築のオンライン更新 |
| 登録後の候補順位付け（重複マージ・段別ソート）にそのまま乗る | Phase 8のD-144〜D-147で確立した「group_rank→段→frequency→tier→score」の比較ロジックに登録語も自然に参加する設計なら、学習語と登録語が同じ土俵で競合しユーザーの体感が一貫する | MEDIUM | 本家は「学習は読みキー内で先頭に移すだけ」で完全一致/あいまい一致の境界を跨がない設計だったが、Sekkaは既にそれより強く学習を効かせる方針（D-145）を選んでいる。新規登録語も学習と同じ扱い（tier 0・frequencyで先頭寄せ）にするのが一貫する |
| 常時Alt素通し（設定トグルなし） | SKKやMozc、macOS IMEはいずれも「Alt/OptionをMetaとして使うか」を**端末やOS側の設定**に委ねており、IME自身がAlt素通しを謳う例は見当たらなかった（本検索の範囲）。IME側で常時・無条件に素通しするのは、Vimライクなモーダル編集を主眼に置いたSekka独自の割り切り | LOW〜MEDIUM | 実装は薄い（Alt修飾ビットが立っていれば`filterAndAccept`せず素のキーとしてforward）。差別化の源泉は「実装の巧妙さ」ではなく「設定を作らない」という意思決定そのもの |

### Anti-Features（本家や他IMEにあるが、Sekkaでは採らない、または慎重にすべき）

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|------------------|-------------|
| 登録候補のポップアップメニュー選択（本家の`popup-menu*`：ひらがな候補＋既存候補＋「(自分で入力する)」から選ぶUI） | 本家がこの3択メニューを経由するのは、Emacsミニバッファ/popup.elという土台があるため。「候補から選ぶ」体験は一見親切に見える | fcitx5の候補ウィンドウは通常の変換候補表示の使い回しであり、"登録用の別メニュー"を新設すると状態機械が複雑化する。またSekkaは既に「候補ラベルを空文字列にし番号選択を実装しない」（D-115）の方針を持っており、メニュー選択UIはこの方針と衝突する | 登録モードでは読み（ひらがな）が固定表示され、単語入力欄だけをSekka自身の変換で組み立てさせる。「自分で入力する」一択に相当する動線のみを持つ（PROJECT.mdの決定と整合） |
| 送り仮名(okurigana)の明示的な指定UI（大文字境界で送りあり/なしを区別する本家SKK方式） | SKK系の伝統的な精度向上策。送り仮名を分離登録すると「読み書きすいません」→「読み書きすいませ」＋送り「ん」のように活用形を横断して効く語幹登録ができる | Sekkaはそもそも「大文字＝変換開始」というローマ字入力ルールを持つが、送り仮名境界を大文字で明示する運用は本家Sekka自体が既に採用していない可能性が高く（D-25以降の記号・変換ルールとの整合を要確認）、v1.3で新規に送り仮名体系を持ち込むのはスコープ外の複雑化。PROJECT.mdのActive要件も「読みに対する単語」の単純な組にとどまる | v1.3では送り仮名を区別しない単純な読み↔単語の登録のみとする。okuriganaの精緻化は将来のv2候補として明示的に保留する |
| 誤登録の削除（本家のXキー＋yes確認、ddskkの`skk-check-okurigana-on-touroku`系の周辺機能） | 「間違えて登録してしまった」を救う手段は本家にも存在し、UXとしては欲しくなる | PROJECT.mdで明示的にOut of Scopeとして確定済み（「登録語の削除 — 本家にも削除操作は無い。v1.3は登録のみ」）。本家の削除は候補選択モード中に対象語を表示させてからのX操作で、Ctrl-R登録モードとは別の独立した機能であり、今回追加するCtrl-R実装に必須の依存ではない | 誤登録した場合はユーザー辞書ファイルを直接編集する（ddskkの`M-x skk-edit-private-jisyo`相当の運用）。IME内削除はv1.3の後で検討 |
| 重複登録時の「上書き確認ダイアログ」 | 一見親切だが、本家の一次情報（`sekka-jisyo-register-word`, `sekka-jisyo.el:600`）を直接確認した結果、重複登録は**確認なしで単に無視**（既存候補があれば何もせずnilを返し「既に登録済です」とメッセージするだけ）という設計だった | 確認ダイアログを挟むと登録モードにさらにネストした状態が増え、Enterの意味がその都度変わる。SKK系の哲学（キー入力の意味を状態で変えすぎない）に反する | Sekkaも同様に「同じ読み+同じ単語が既存候補にあれば黙って何もしない（コミットはする）」merge挙動にする。エラーではなく無害な no-op として扱う |
| Alt素通しの対象を設定ファイルで絞り込む（特定アプリだけ、特定キーだけ） | fcitx5は本来 per-input-context（per-application）の状態を持てる設計で、「Vimの時だけ」という条件分岐は技術的には可能に見える | PROJECT.mdで明示的に不採用（「設定トグルを設けない」「モードを一つ増やすことになりSekkaのモードレス設計に反する」）。Wayland text-inputはそもそもグローバル入力コンテキストの制約がありper-app判定の信頼性も低い | Alt+キーは常に・無条件に・全アプリに対して素通しする。副作用（readlineのM-b/M-f、tmuxのM-x等が使えなくなる）は許容済みの代償として明記済み |

## Feature Dependencies

```
[Ctrl-R 登録モードへの遷移]
    └──requires──> [候補選択状態(Selecting)からの現在読みの取得]
                       └──requires──> [既存の Ctrl-J 遅延コミット機構（D-08改）]

[登録モード内での単語組み立て]
    └──requires──> [Sekka の通常変換ロジック（ローマ字→かな漢字）の登録モード内再利用]
                       └──enhances──> [登録語の精度（漢字を直接組み立てられる）]

[Enter による登録確定]
    └──requires──> [ユーザー辞書への書き込み（既存 record_selection 相当の永続化経路）]
    └──requires──> [ローマ字索引の即時更新（D-73 のあいまい検索対象化）]
    └──enhances──> [flush_last_commit 一本化（D-34/D-37）との合流]

[重複登録の無視（no-op マージ）]
    └──requires──> [読み+単語の完全一致判定]

[Alt 素通し]
    └──conflicts──> [Alt を Meta として使う既存アプリ慣習（readline/Emacs/tmux）]
    └──独立: 登録モードとは状態を共有しない（別機能）]
```

### Dependency Notes

- **Ctrl-R登録モードは候補選択状態(Selecting)からの現在読みの取得に依存する:** 本家は`sekka-select-mode-map`の`C-r`にbindしており、変換候補が出ている状態でのみ登録に入れる。Sekkaも同様に「変換中（preeditに候補がある状態）」を前提にすれば、読みの取得元が一意になり曖昧さが減る。discuss-phaseで詰めるべき論点（「第1候補のpreedit状態でも受けるか」）はPROJECT.mdのKey contextに明記済み
- **登録モード内での単語組み立てはSekkaの通常変換ロジックの再利用に依存する:** libskkのCLI実例（`▼かぱ【▼蚊】`）が示すように、登録中の変換は入れ子になり得る。Sekkaの状態機械（`SekkaContext`）に登録用のネスト状態を持たせるか、既存の変換状態をスタックさせるかは実装判断が要る
- **Enter確定はユーザー辞書への書き込みとローマ字索引の即時更新の両方に依存する:** 前者だけでは「登録したのに次回変換で出ない」という不具合になる（v1.0のFR-012二相要件と同種の罠）。実装時はこの2つを同一トランザクション的に扱うのが望ましい
- **Alt素通しはAltをMetaとして使う既存アプリ慣習と衝突する:** これはPROJECT.mdで承知の上で採用した代償（readlineのM-b/M-f、EmacsのM-x、tmuxのプレフィックスキー等）。登録モードとは技術的に独立した機能であり、実装順序の制約はない

## MVP Definition

### Launch With（v1.3で実装すべき最小範囲）

- [ ] 変換候補選択中にCtrl-Rで登録モードに入る — 「候補に出ない語をその場で登録したい」という動機に直接応える最小機能
- [ ] 登録モードの読みは現在の変換対象のひらがなを自動採用 — 読み再入力は本家にも他IMEにも無い冗長さで、削ると事故率が下がる
- [ ] 登録モード内でSekka自身の変換が使える（ローマ字→かな漢字） — 平仮名の丸暗記でなく漢字を直接組み立てられることが「登録」の価値の大半
- [ ] Enterで登録＋アプリへ確定 — 登録だけして手元に何も残らないのはUXとして未完成
- [ ] キャンセル操作（Escで登録前の状態に戻る） — 事故時の逃げ道が無いと登録モードへの遷移自体が怖くて使われなくなる
- [ ] 空の読み/空の単語では登録しない — ゴミエントリの流入を防ぐ最低限のガード
- [ ] 重複登録は無視（エラーにせずno-op、コミットはする） — 本家一次情報で確認済みの安全な既定動作
- [ ] Alt+キーの常時素通し（設定なし） — PROJECT.mdで確定済みのスコープ、実装自体は薄い

### Add After Validation（v1.3の中で様子を見ながら判断、discuss-phaseで詰める）

- [ ] 登録モード中のBackSpaceの扱い（v1.2で確立した「元のローマ字に戻す」方式を登録モードにも適用するか、それとも単純な1文字削除にとどめるか）
- [ ] 登録モード中に転送すべきでない非印字キー（Tab/矢印等）の扱い — v1.2のD-158/D-162と同じ論点が登録モードにも生じる
- [ ] Ctrl-Rを「第1候補がpreeditに置かれた状態」でも受けるか、候補ウィンドウ表示中に限定するか

### Future Consideration（v2以降、v1.3では明示的にスコープ外）

- [ ] 登録語の削除（IME内・外部ツールとも） — 本家にも削除操作の相当品はCtrl-Rとは別系統。PROJECT.mdでOut of Scope明記
- [ ] 送り仮名(okurigana)の分離登録（大文字境界での送りあり/なし区別） — SKK系の伝統機能だが、Sekkaの既存ローマ字ルールとの整合を別途検討する必要があり、v1.3の単純な読み↔単語登録では手を出さない
- [ ] Alt素通しの対象アプリ／キー限定 — モードレス設計の原則に反するため意図的に採らない方針（設定トグル自体を将来も作らない前提）

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Ctrl-R登録モード遷移＋読み自動採用 | HIGH | LOW | P1 |
| 登録モード内でのSekka変換の再利用 | HIGH | MEDIUM | P1 |
| Enter確定＋ユーザー辞書書き込み＋索引更新 | HIGH | MEDIUM | P1 |
| キャンセル（Esc） | HIGH | LOW | P1 |
| 空登録ガード・重複no-op | MEDIUM | LOW | P1 |
| Alt常時素通し | HIGH | LOW | P1 |
| 登録モード中のBackSpace/非印字キー詳細 | MEDIUM | MEDIUM | P2（discuss-phaseで確定） |
| 送り仮名分離登録 | LOW（現行スコープでは不要） | HIGH | P3（v2以降） |
| 登録語削除 | LOW（PROJECT.mdでOut of Scope） | MEDIUM | P3（対象外） |

**Priority key:**
- P1: v1.3で必須
- P2: v1.3内でdiscuss-phaseにより詳細を詰める対象
- P3: v1.3のスコープ外、将来検討

## Competitor Feature Analysis

| Feature | 本家 kiyoka/sekka (Emacs) | ddskk / libskk 系（fcitx5-skk, skk.vim） | Mozc/Anthy | Sekka (fcitx5) の方針 |
|---------|---------------------------|-------------------------------------------|------------|------------------------|
| 登録の入口 | 候補選択モードの`C-r`（`sekka.el:150`） | 未知語で自動的に▼【】登録モードへ（＋強制入場キー`.`） | IME外の独立ダイアログ（`mozc_tool --mode=word_register_dialog`） | 候補選択中のCtrl-R（本家に準拠、自動遷移は採らない） |
| 単語の入力方法 | ポップアップメニュー（既存候補＋ひらがな候補＋「自分で入力する」→ミニバッファ） | 【】内に直接文字を打ち込み、内部でSKK変換をそのまま使う（入れ子可） | 独立フォームに読み・語句・品詞を入力 | 登録モード内でSekka自身の変換を使い直接組み立てる（本家のメニュー選択は不採用、libskk方式に近い） |
| 送り仮名の扱い | 型判定（大文字/小文字パターン）で漢字直接入力かひらがな選択かを分岐 | 大文字境界で送りあり/なしを明示、確認プロンプト（わたs /渡/?） | 品詞・活用型を別途フォームで指定 | v1.3では送り仮名を区別しない単純な読み↔単語（将来検討） |
| キャンセル | ポップアップのキャンセル操作に依存（Emacs標準） | C-g（ddskk）、独自にC-c追加（skk.vim） | ダイアログのキャンセルボタン | Esc（Sekka既存の操作体系に合わせる） |
| 重複登録 | 無視（no-op、既存候補は変えない） | 明記した一次情報なし（本家調査結果を参考値として採用） | 別レコードとして両立、または明示エラー（要追加調査） | 本家に準拠：無視（no-op）＋コミットは実行 |
| 確定との関係 | 登録と同時に元のバッファへ確定（`sekka-replace-kakutei-word`） | 登録完了後にコミット | 登録のみ（別操作としてのコミットは発生しない） | 登録と同時にアプリへ確定（本家に準拠、PROJECT.mdのActive要件） |
| 削除 | 無し（Ctrl-R系には無い、別機能） | ddskkはXキーで削除確認 | 辞書ツールGUIで削除可能 | v1.3スコープ外（PROJECT.md確定） |
| Alt/Meta素通し相当 | 無し（Emacsバッファへローマ字を平文で書くため問題自体が起きない） | 端末側の設定に依存（SKKアプリ自体は関与しない） | OS/端末側の設定に依存 | Sekka独自：常時・無条件・設定なしでAlt+キーを素通し（他IMEに前例が見当たらない差別化） |

## Sources

- `emacs/sekka.el:140-160`（候補選択モードのキーマップ、`C-r`→`sekka-add-new-word`）— 一次情報、直接読了（スクラッチパッドの `kiyoka/sekka` クローン）
- `emacs/sekka.el:668-745`（`sekka-add-new-word` / `sekka-add-new-word-sub` の実装）— 一次情報、直接読了
- `emacs/sekka-jisyo.el:590-620`（`sekka-jisyo-register-word` の重複判定ロジック）— 一次情報、直接読了
- [ddskk 17.1 ドキュメント 6. 便利な応用機能](https://ddskk.readthedocs.io/ja/latest/06_apps.html) — 強制登録キー・誤登録削除（confidence: MEDIUM、tavily経由・複数独立ソースと整合）
- [Trying out SKK for Japanese Input (zenn.dev)](https://zenn.dev/kusaremkn/articles/5ebd0bdfdcfed0) — ▼【】登録モードの具体例、送り仮名の大文字境界（confidence: MEDIUM）
- [ueno/libskk (GitHub)](https://github.com/ueno/libskk) — CLI実行例による入れ子登録の確認（confidence: LOW、単独ソース）
- [fcitx/fcitx5-skk (GitHub)](https://github.com/fcitx/fcitx5-skk) — libskkラッパー構成の確認（confidence: LOW）
- [Mozc ArchWiki](https://wiki.archlinux.org/title/Mozc) / [google/mozc (GitHub)](https://github.com/google/mozc) — `mozc_tool --mode=word_register_dialog` の存在確認（confidence: LOW、Anthy側は未確認のため推定）
- [fcitx-im.org: Develop an simple input method](https://fcitx-im.org/wiki/Develop_an_simple_input_method) — 修飾キー付きイベントの素通し設計指針（confidence: MEDIUM）
- [Fcitx5 - ArchWiki](https://wiki.archlinux.org/title/Fcitx5) — per-application状態とWayland text-inputの制約（confidence: MEDIUM）
- [IBusEngine ドキュメント](https://ibus.github.io/docs/ibus-1.5/IBusEngine.html) / [ibus/ibus#1713](https://github.com/ibus/ibus/issues/1713) — `forward_key_event`とイベント順序の既知問題（confidence: LOW）
- [xterm: Notes on the Meta-key](https://invisible-island.net/xterm/xterm-meta-key.html) / [XTerm "Other" Modified Keys](https://invisible-island.net/xterm/modified-keys.html) — Meta慣習（ESCプレフィックス）とmodifyOtherKeysの断片化（confidence: MEDIUM）
- [MacOS X Option/Alt key in Vim/NeoVim (alacritty#4048)](https://github.com/alacritty/alacritty/issues/4048) / [vim/vim#11913](https://github.com/vim/vim/issues/11913) — 端末ごとのOption as Meta設定の必要性（confidence: LOW）
- [Vim Tips Wiki: Fix meta-keys that break out of Insert mode](https://vim.fandom.com/wiki/Fix_meta-keys_that_break_out_of_Insert_mode) — Alt→ESC曖昧性によるInsertモード離脱の既知問題（confidence: LOW）
- `.planning/PROJECT.md`（本milestoneの確定済み設計判断、Active要件、Out of Scope） — プロジェクト内一次情報

---
*Feature research for: 日本語IME（fcitx5アドオン）ユーザー単語登録＋Alt素通し*
*Researched: 2026-09-27*
