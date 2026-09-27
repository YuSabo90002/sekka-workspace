# Project Research Summary

**Project:** fcitx5-sekka — milestone v1.3（単語登録と Alt 素通し）
**Domain:** fcitx5 IME アドオン（C++20）＋ Rust 変換エンジン（C ABI、libsekka）への機能追加
**Researched:** 2026-09-27
**Confidence:** HIGH〜MEDIUM（4本とも本プロジェクト自身のソースコード直読が中心。競合IME調査と一部のfcitx5挙動はWeb検索ベースでMEDIUM〜LOW）

## Executive Summary

v1.3で追加する2機能（IME内の単語登録モード、Alt素通し）は、いずれも新しい依存や新しいストレージ層を必要とせず、既存の設計・既存のAPIをそのまま再利用することで実装できるという結論で4本の研究が一致している。単語登録の要は`libsekka/src/dictionary/user_dict.rs`の`UserDict::record_selection(reading, word)`で、このコード自体が「libsekkaに単語登録機能が無いので現状は無効な仕込みだが、将来の単語登録機能の土台としてある」と明言しており、ローマ字索引・SymSpell索引への同期反映まで含めて既に実装済みである。Alt素通しは`fcitx5-sekka/src/sekka.cpp`側で転送直前の`Key`からAltビットを1行外すだけで完結し、libsekka側は無変更でよい。

推奨アプローチは、単語登録を「読みをキャプチャして、Sekka自身の変換ロジックをネストして再利用し、確定時に既存の`record_selection`一本に合流させる」設計（ARCHITECTURE.mdの案C: `SekkaContext`が`Option<Box<RegistrationSession>>`として自分自身をネストして持つ）。C ABI（`sekka.h`）は無改修で済ませられ、C++側は登録モードに関して1行も変更不要という見立てが最も詳細だが、後述のとおりSTACK.mdはこの点で異なる想定を示しており、要検証事項として残る。Alt素通しは登録モードと完全に独立したレイヤー（C++のみ）なので並行実装が可能。

最大のリスクは「既存の一本道の原則（学習の記録点は`flush_last_commit`一箇所、D-34/D-37）を、登録モード実装時にうっかり別の書き込み経路として複製してしまうこと」（PITFALLS.mdのPitfall 1/4）。これを避けるため、登録確定は必ず`record_selection`を直接呼ぶ設計に固定し、新しいsled書き込みパスを作らないことが4本すべての研究で共通の警告になっている。次点のリスクはフォーカスアウト時の状態漏れ（Pitfall 3、モードレス設計との整合が崩れる）と、Alt素通しにおける`forwardKey`のpress/release非対称・fcitx5コアのグローバルホットキー先取り（Pitfall 6/7、「到達後保証」として仕様を明確化する必要がある）。

## Key Findings

### Recommended Stack

新しいコア技術・新規ライブラリは不要（STACK.md）。既存のRust 2021（libsekka）／C++20（fcitx5-sekka、fcitx5 >= 5.1.13）の上で完結する。

核となる既存要素:
- `fcitx::Key` / `fcitx::Flags<KeyState>::unset()` — Alt素通しの転送キー再構築に使う。`Key::normalize()`は設定比較用でありcodeを保持しないため転送用途には不適
- `fcitx::InputPanel::setAuxUp/setAuxDown` — 登録モードのプロンプト表示に使える未使用の既存API（STACK.mdの提案。ARCHITECTURE.mdはこの案を採らず、単一preedit文字列への合成を推奨——後述の相違点）
- `UserDict::record_selection(reading, word)`（既存、`user_dict.rs:160`）— 単語登録の書き込み経路そのもの。無ければ新規作成、CASで衝突安全、成功後にroman_index（D-73）とsymspell_index（D-95）へ同期挿入まで一括実行済み

### Expected Features

FEATURES.mdより。PROJECT.mdで既に確定済みの設計判断（案A: IME内登録モード、案X: Alt素通し常時ON・トグルなし、削除機能スコープ外）を前提に、細部の判断材料を提示している。

Must have（v1.3の最小範囲）:
- 候補選択中にCtrl-Rで登録モードに入る
- 読みは現在の変換対象のひらがなを自動採用（再入力させない）
- 登録モード内でSekka自身の変換（ローマ字→かな漢字）が使える
- Enterで登録＋アプリへ確定（登録だけして何も残らないのは未完成）
- キャンセル操作（Esc）
- 空の読み/空の単語は登録しない
- 重複登録は無視（no-op、コミットはする）— 本家一次情報（`sekka-jisyo.el:600`）で確認済みの安全な既定動作
- Alt+キーの常時素通し（設定なし）

Should have（差別化）:
- 登録語がローマ字索引経由のあいまい検索に即座に乗る（本家・他IMEに対する体感差）
- 登録語が既存の候補順位付け（D-144〜D-147の段別ソート）にそのまま参加する

Defer（v2以降、v1.3では明示的にスコープ外）:
- 登録語の削除（本家にも相当機能なし、PROJECT.mdで確定）
- 送り仮名(okurigana)の分離登録
- Alt素通しの対象アプリ／キー限定（モードレス設計に反するため意図的に不採用）

### Architecture Approach

`SekkaContext`（Rust側の状態機械）が登録モードを`Option<Box<RegistrationSession>>`として自分自身をネストして持つ設計（案C採用、ARCHITECTURE.md）。`RegistrationSession { reading, inner: SekkaContext, draft }`とすることで、登録モード内の変換を既存の変換ロジック（romaji→かな漢字、候補生成、confirm/cancel/backspace）を一切複製せずに再利用できる。`get_preedit`/`get_candidates`等のgetterは登録モード中は`inner`へ委譲するだけなので、C ABI（`sekka.h`）とC++側（`sekka.cpp`、`sekkacandidatelist.{h,cpp}`）は登録モードに関して無改修という結論。Alt素通しは`sekka.cpp::keyEvent()`の`forwardKey`直前でAltビットを外した`Key`を再構築する1箇所の変更のみで、libsekka側は無変更。

主要コンポーネント（変更/新規）:
1. `libsekka/src/context.rs` — `LastCommit`に`reading: String`追加、`RegistrationSession`新設、`begin_registration`/`finish_registration`/`cancel_registration`/`is_registering`新設
2. `libsekka/src/capi.rs` — `dispatch_input`/`handle_selecting_key`のシグネチャ一般化（`&mut SekkaContextFfi` → `&mut SekkaContext, &mut bool`、挙動不変）、`handle_registration_key`新設
3. `fcitx5-sekka/src/sekka.cpp` — `SekkaState::keyEvent`の`forwardKey`直前でAltビットを外す1変更のみ

### Critical Pitfalls

1. 学習出口の単一原則を破る（Pitfall 1） — 登録確定を`flush_last_commit`/`record_selection`以外の新しいコミット経路として実装してしまう。既存の一本道に合流させる設計で防ぐ
2. 登録語の検証漏れ（Pitfall 2） — 空の読み・空の単語・未確定ローマ字混じりのまま`UserDict`に永続化される。Enter確定の入口で3点ガードする
3. フォーカスアウト/リセットでの状態漏れ（Pitfall 3） — 登録モードがフォーカス変化をまたいで生き残る/固まる。`InputContextFocusOut`/`InputContextReset`購読で強制終了する（`quickphrase.cpp`のパターンを参照）
4. あいまい索引の更新漏れ（Pitfall 4） — `record_selection`を経由しない書き込みだと索引フックを素通りし、再起動するまで登録語があいまい検索に出ない
5. sledのflushタイミング（Pitfall 5） — 登録直後に強制終了すると消える可能性。既存の30分タイマー任せでよいか、明示的flushを足すかはdiscuss-phase判断
6. Alt素通しのpress/release非対称・二重配送（Pitfall 6/7） — `forwardKey`は一方向・fire-and-forget（fcitx5 Issue #1692）。press/releaseを対で転送し、fcitx5コアのグローバルホットキー先取りは仕様上「到達後保証」と明記して対象外にする

## 研究間の相違点（要discuss-phase/plan-phase確認）

4本の研究は概ね一致しているが、以下は無視できない食い違いがあり、本サマリーでは判定を保留する。

### 相違点1: 単語登録の確定を新しいC ABI関数として公開するか

- STACK.md（Alternatives Considered）: 「単語登録用にlibsekkaへ薄いC ABI関数（例: `sekka_context_confirm_registration`のような専用エントリ）を1本足し、内部で既存`UserDict::record_selection`を呼ぶ」ことを推奨案として明記している。理由は「fcitx5-sekkaは`SekkaDictionaryFfi`/`SekkaContextFfi`という不透明ポインタしか持たず、sledやDictionaryトレイトを知らない」境界の維持
- ARCHITECTURE.md: より詳細な状態設計（`RegistrationSession`のネスト）を検討した上で、「新規`#[no_mangle]`エクスポートは不要という結論になる（登録モードの開始・終了・状態はすべて`sekka_context_process_key_event`/`get_preedit`/`get_candidates`という既存関数の内部で完結する）」「`sekka.h`のC ABI関数シグネチャは1つも変わらない」と明記している
- 評価: 両者は矛盾しない大枠（「境界は保つ、`record_selection`は直接C++から呼ばない」）では一致しているが、「新しいC ABI関数を1本足す」か「既存関数の内部分岐だけで済ませる」かは実装コストとC++側の変更量に直結する具体的な差である。ARCHITECTURE.mdの方が状態設計まで踏み込んで導出しているため確度は高いと見るが、STACK.mdは「境界を保つ」という原則の例示として書いており厳密な設計案ではない可能性もある。plan-phaseで両案を比較し、どちらを採るか明示的に決定すること

### 相違点2: 登録モードのUI表示に`setAuxUp`を使うか、単一preedit文字列に合成するか

- STACK.md: 「登録モードであることの表示は`ic_.inputPanel().setAuxUp(...)`（未使用の既存API）を使う。preedit本体は今まで通り」と、aux行と preedit の2枠に分ける設計を提案
- ARCHITECTURE.md: 「登録モード用の複数セグメント描画をC++側に新設しない」ことを明示的に推奨し、Rust側の`get_preedit()`が「プロンプト＋読み＋確定済み下書き＋inner未確定プリエディット」を1本の文字列に合成して返す設計を採る。理由はC++側（`sekka.cpp`、`sekkacandidatelist.cpp`）を無改修に保つため
- 評価: これは相違点1と表裏一体で、「C++無改修」を徹底するARCHITECTURE.mdの設計だと`setAuxUp`（C++側のAPI呼び出し追加）は使わない方針に自然となる。UXの見やすさ（2枠に分ける）と実装コスト（1枠に文字列合成する）のトレードオフとして、discuss-phaseで打鍵列・見た目の両方を確認しながら決めるべき

### 相違点3: `LastCommit`への`reading`フィールド新設の要否

- STACK.mdは「読みは`SekkaContext`が保持している対象（`context.rs`の変換状態、`LastCommit`/`romaji_buffer`相当の情報）から取り出す。新しいデータ型は不要」と述べ、既存フィールドの再利用で足りるという書きぶり
- ARCHITECTURE.mdはより踏み込んで、「`last_commit.candidates[last_commit.index].reading`をそのまま使いたくなるが、これは辞書検索キーであってひらがなそのものではない場合がある」（送り仮名あり変換・数字ブランチ・記号ブランチで表現が異なる）ことをコード読解で具体的に示し、`LastCommit`に`reading: String`を新設し`build_candidate_list`の戻り値を`(Vec<Candidate>, String)`に変える設計を明確に提案している
- 評価: これは相違というより解像度の差——ARCHITECTURE.mdの指摘（既存の`Candidate.reading`は辞書キーであり素のひらがなと必ずしも一致しない）は具体的なコード根拠を伴っており、STACK.mdの「既存フィールドで足りる」という前提は成立しない可能性が高い。新規フィールド追加が必要という結論を採用すべきだが、4分岐すべて（CaseBased/HiraganaConvertible・NumberOnly・NumberPrefixed・Symbol）で実際に素のひらがなを返せるかはplan-phaseでのコード確認が必要

### 相違点4: Alt素通しがC++側のみで完結するかどうか

STACK.md・ARCHITECTURE.md・PITFALLS.mdの3本は明確に一致している（libsekka側は無変更、`fcitx5-sekka/src/sekka.cpp`のみで完結）。相違ではなく確認事項として記す。ただしPITFALLS.mdは「変換中（Sekkaの変換中）にAlt+keyが来たときの扱い」（先に確定してから転送するか、変換を中断して転送するか）をdiscuss-phase判断としており、ARCHITECTURE.mdも同じ論点を「discuss-phaseに委ねる論点」に挙げている——この一点は3本の技術的結論とは別に、挙動の仕様として未確定である

## Implications for Roadmap

研究から見えるビルド順序（ARCHITECTURE.mdの「ビルド順序」節を土台に、PITFALLS.mdの警告を各段階に埋め込む）:

### Phase 1: 単語登録モードの基盤（データモデルと状態機械）
**Rationale:** 登録モードの状態設計（`RegistrationSession`ネスト案）と`LastCommit.reading`の追加は他のすべての作業の土台であり、依存なしで着手できる
**Delivers:** `LastCommit`への`reading`フィールド追加、`build_candidate_list`の戻り値変更、`RegistrationSession`とその開始/終了/キャンセルメソッド、`flush_last_commit`への防御ガード
**Addresses:** FEATURES.mdのMust have「読みは変換対象のひらがなを自動採用」
**Avoids:** Pitfall 1（学習出口の単一原則）— `record_selection`への合流を最初から設計に組み込む。相違点3（`reading`フィールド新設の要否）をここで実装しながら確定させる

### Phase 2: 単語登録モードのキー処理とC ABI接続
**Rationale:** Phase 1が公開するメソッドに依存するため直列。相違点1・2（新規C ABI関数の要否、UI合成方式）をここで決定・実装する
**Delivers:** `capi.rs`のシグネチャ一般化、`handle_registration_key`、Ctrl-R/Enter/Esc分岐、（採用案次第で）登録確定用C ABI関数
**Uses:** `UserDict::record_selection`（既存、無変更）
**Implements:** ARCHITECTURE.mdの案C（ネストしたSekkaContext）
**Avoids:** Pitfall 2（検証漏れ）— Enter確定入口での3点ガードをこの段階で実装。Pitfall 4（索引更新漏れ）— `record_selection`直接呼び出しを徹底

### Phase 3: 単語登録モードのフォーカス/永続化耐性
**Rationale:** キー処理が動いた後でないとフォーカス遷移・強制終了のテストが書けない
**Delivers:** `InputContextFocusOut`/`InputContextReset`購読による強制終了、登録直後の明示的flush判断の実装（discuss-phase判断次第）
**Avoids:** Pitfall 3（フォーカスアウトでの状態漏れ）、Pitfall 5（sledのflushタイミング）

### Phase 4: Alt素通し
**Rationale:** Phase 1〜3のどの成果物にも依存せず、ファイルも重ならないため並行着手可能
**Delivers:** `sekka.cpp::keyEvent()`でのAltビット除去、press/release対称転送のユニットテスト
**Uses:** `fcitx::Key`/`Flags::unset`（既存API）
**Avoids:** Pitfall 6（press/release非対称）、Pitfall 7（AltGr誤判定・グローバルホットキー競合）— 「到達後保証」であることを仕様書に明記

### Phase 5: 実機UAT
**Rationale:** 全機能の統合確認は最終工程
**Delivers:** 隔離fcitx5環境での単語登録（Ctrl-R→変換→Enter→再変換で候補に出る）、Alt素通し（Vimノーマルモード操作、実アプリでの目視確認）の両方の実機検証
**Addresses:** FEATURES.mdの全Must have項目の受け入れ確認

### Phase Ordering Rationale

- Phase 1→2→3は`RegistrationSession`のデータモデル→キー処理→耐性、という直列の依存関係（ARCHITECTURE.mdのビルド順序1〜4に対応）
- Phase 4（Alt素通し）はファイルレベルで他と重ならないため、実装リソースが複数あればPhase 1〜3と並行可能
- Phase 5は全フェーズの成果物に依存するため必ず最終

### Research Flags

Phases likely needing deeper research during planning:
- Phase 1/2（単語登録の基盤・キー処理）: 相違点1〜3（C ABI関数の要否、UI合成方式、`reading`抽出の4分岐すべての妥当性）が未決着。discuss-phase/plan-phaseで実コードを再確認しながら決定する必要がある
- Phase 3（フォーカス/永続化耐性）: Pitfall 5（sledのflushタイミング）の設計判断（登録直後だけ即flushするか）はPROJECT.mdにもまだ明記がなく、discuss-phaseでの新規判断が要る

Phases with standard patterns (skip research-phase):
- Phase 4（Alt素通し）: 4本の研究が一致して「C++側1箇所の変更のみ」という具体的な実装形（`Flags::unset(KeyState::Alt)`）まで示しており、標準的な実装として進められる。ただし「到達後保証」の仕様文言化はdiscuss-phaseで一言決めておく

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | 新規依存なし。既存コード（`sekka.cpp`/`capi.rs`/`context.rs`/`user_dict.rs`）とfcitx5本体ソース（5.1.13〜5.1.23）を直読して確認済み |
| Features | MEDIUM | 本家kiyoka/sekkaのソース直読（`sekka.el`/`sekka-jisyo.el`）はHIGH相当だが、他IME（ddskk/libskk/Mozc）の比較はWeb検索ベースでLOW〜MEDIUM。PROJECT.mdの確定判断を前提にしているため大枠のブレは無い |
| Architecture | HIGH（ただし一部MEDIUM） | 既存コードの詳細な読解（`context.rs`全1245行、`capi.rs`全1085行）に基づく設計案。ただしSTACK.mdとの相違点1〜3で示したとおり、具体的な実装形の選択はまだ収束していない |
| Pitfalls | MEDIUM | fcitx5公式Issue（#1692/#1693/#1675/#503）と`quickphrase.cpp`の直接確認はMEDIUM。本リポジトリのコード内コメント（`user_dict.rs`のD-73/D-95予告コメント）はHIGH相当。sledのdurabilityは一般論からの類推でLOW |

**Overall confidence:** MEDIUM〜HIGH（技術的な実現可能性・既存API再利用の方針はHIGH。具体的な実装形の細部——C ABI新設の要否、UI合成方式——はplan-phaseでの決定待ち）

### Gaps to Address

- 相違点1（C ABI新設の要否）: plan-phaseでARCHITECTURE.mdの詳細設計を土台に、STACK.mdの提案（専用C ABI関数）を採らない理由を明示的に記録するか、逆に採用するかを決める
- 相違点2（UI合成方式）: discuss-phaseで打鍵列・見た目のモックを見ながら、`setAuxUp`使用かpreedit文字列合成かを決める
- 相違点3（`reading`フィールド新設）: plan-phaseで`build_candidate_list`の4分岐（CaseBased/HiraganaConvertible、NumberOnly、NumberPrefixed、Symbol）それぞれが素のひらがな読みを実際に持っているかをコードで再確認する
- Pitfall 5（sledのflushタイミング）: discuss-phaseで「登録直後だけ即flushする」非対称設計を採るかどうかを明示的に決める。PROJECT.mdにはまだ記載がない
- discuss-phaseに委ねられた既知の論点（ARCHITECTURE.md/PITFALLS.md共通）: Ctrl-Rを`Selecting`状態限定で受けるか第1候補preedit状態でも受けるか／登録モード中のBackSpace・非印字キーの扱い／`cancel_registration`が外側の`last_commit`を復元するか／Alt+Shiftの扱い／登録モード中にAlt素通しをどう扱うか——これらはPROJECT.mdのKey contextに既に持ち越しとして明記されており、ロードマップのdiscuss-phaseで打鍵列表を示しながら解決する

## Sources

### Primary (HIGH confidence)
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/{context.rs, capi.rs, dictionary/user_dict.rs, dictionary/mod.rs, candidate.rs}` — 状態機械・C ABI・辞書書き込みの一次コード
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/{sekka.cpp, sekka.h, sekkacandidatelist.h/.cpp}` — C++側フロントエンドの一次コード
- `/tmp/fcitx5-repo`（fcitx5 5.1.23ソース）— `key.h`/`keysym.h`/`flags.h`/`inputcontext.h`/`inputpanel.h`/`waylandimserverv2.cpp`/`xim.cpp`/`dbusfrontend.cpp`
- `.planning/PROJECT.md` — v1.3の確定済み設計判断（案A/案X）、Active要件、Out of Scope、Key Decisions（D-34/D-35/D-37/D-73/D-95/D-102/D-110/D-155/D-158）

### Secondary (MEDIUM confidence)
- 本家kiyoka/sekka（`emacs/sekka.el:140-160,668-745`、`emacs/sekka-jisyo.el:590-620`）— 直接読了だが単一ソース
- fcitx5公式リポジトリ Issue #1692/#1693/#1675/#503、`src/modules/quickphrase/quickphrase.cpp` — GitHub上のソース・Issue直接確認
- ddskk 17.1 ドキュメント（https://ddskk.readthedocs.io/ja/latest/06_apps.html）、fcitx-im.org Develop an simple input method（https://fcitx-im.org/wiki/Develop_an_simple_input_method）、Fcitx5 - ArchWiki（https://wiki.archlinux.org/title/Fcitx5）

### Tertiary (LOW confidence)
- ueno/libskk（GitHub）、fcitx/fcitx5-skk（GitHub）、Mozc ArchWiki／google/mozc — 単独ソースまたは推定
- sledのdurability（flush）セマンティクス — sled固有の一次資料なし、一般的なDB durability論からの類推

---
*Research completed: 2026-09-27*
*Ready for roadmap: yes（ただし上記「研究間の相違点」3点はロードマップのdiscuss-phase/plan-phaseで解決すること）*
