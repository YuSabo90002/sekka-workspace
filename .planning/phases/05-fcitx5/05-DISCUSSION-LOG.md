# Phase 5: fcitx5統合・設定検証 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-26
**Phase:** 5-fcitx5統合・設定検証
**Areas discussed:** 設定面をどこまで作るか, トリガーキー判定の層, あいまい検索閾値を開くか閉じるか, SC2 UI・操作感の測り方, SC4 起動時間とRSS解釈

---

## 灰色領域の選択

| Option | Description | Selected |
|--------|-------------|----------|
| 設定面をどこまで作るか | getConfig()/setConfig() が未実装なので設定UIがゼロから | ✓ |
| トリガーキー判定の層 | C++ の KeyList か libsekka への push か | ✓ |
| あいまい閾値を開くか閉じるか | 本家は defconst 0.94、我々の既定は 80 で不整合 | ✓ |
| FR-009（通知）の所属 | ROADMAP と REQUIREMENTS の食い違い | |
| SC2（UI・操作感）の測り方と候補UIの不一致 | classicui 無し環境での検証方法 | ✓（「おすすめ」として Claude が選択） |
| SC4（起動時間）の物差しとRSS解釈 | OnDemand=True の下で何を測るか | ✓（「おすすめ」として Claude が選択） |
| SC1（登録・表示）の自動化範囲 | Controller1 DBus での自動化 | （設定面の議論に統合） |

**User's choice:** 設計3件は明示選択、検証側は「おすすめ」＝Claude 裁量で SC2 と SC4 を選択
**Notes:** FR-009 は独立の領域としては選ばれなかったが、設定面の議論（拒否の見せ方）で
実質的に Phase 5 の範囲に入り、あいまい閾値の議論（仕様改訂）で ROADMAP / REQUIREMENTS の
改訂として明示的に決着した

---

## 保留中 todo の取り込み

| Option | Description | Selected |
|--------|-------------|----------|
| RSS 20MB 制約の解釈確定 | Phase 3 が明示的に Phase 5 へ送ったもの | ✓ |
| merge_candidate の learn_pair 先勝ちを文書化 | suggested_phase は 4 だったが未処理で残存。Phase 5 のドメインとは無関係 | ✓ |

**User's choice:** 2件とも取り込む

---

## 設定面をどこまで作るか

### 設定の「器」をどこに置くか

| Option | Description | Selected |
|--------|-------------|----------|
| アドオン設定1本（推奨） | getConfig/setConfig を override、InputMethod に Configurable=True。fcitx5-skk 5.1.10 と同形 | ✓ |
| アドオン＋入力メソッド別の2層 | getConfigForInputMethod も独自実装。Sekka の IM は1つなので使い道が無い | |
| UIを作らずファイル直編集のみ | ROADMAP SC3 と spec.md FR-004 の MUST を満たせない | |

### 書き込み可能なマスター辞書パスを入れられたときの振る舞い

| Option | Description | Selected |
|--------|-------------|----------|
| 拒否するが通知で見せる（推奨） | 拒否（02.1-REVIEW CR-01、SIGBUS回避）はそのまま、notifications で伝える。FR-009 の提示側がここで埋まる | ✓ |
| 拒否するがログのまま | 現状維持。FR-009 は持ち主の無い Pending のまま残る | |
| 設定保存時点で弾く | fcitx5 の設定フレームワークに保存エラーをUIへ返す経路が無く、黙って巻き戻される見た目になる | |

### SC3「再起動なしに反映」の合否をどこで取るか

| Option | Description | Selected |
|--------|-------------|----------|
| 変換挙動が変わるところまで（推奨） | SetConfig 後に実キーを流し、新トリガー・旧Ctrl-J・新辞書パスの語まで assert | ✓ |
| reloadConfig が走ったところまで | 配線の抜け落ちを拾えない | |
| GUI目視UATに寄せる | 回帰にならない | |

### 配布メタデータの棚卸しの範囲

| Option | Description | Selected |
|--------|-------------|----------|
| 履行に必要なものだけ（推奨） | InputMethod に Configurable=True、[Addon/Dependencies]、dictionary_list 削除、Icon 行を外す | ✓ |
| アイコンも作る | hicolor 5サイズ＋エイリアス。デザイン作業が入る | |
| i18nまで揃える | fcitx5_translate_desktop_file の導入。移管を見据えるならいずれ必要 | |

**Notes:** SC1 の自動化（AvailableInputMethods / GetAddonsV2）はこの領域の一部として
D-106 に吸収した

---

## トリガーキー判定の層

### 合致判定をどの層でやるか

| Option | Description | Selected |
|--------|-------------|----------|
| C++ 側で KeyList 判定（推奨） | fcitx5 が配列・修飾キー正規化を担い、KeyList をそのまま扱える。C ABI は新しい形になる | ✓ |
| libsekka に keysym を押し込む | 既存スタブのまま。KeyList の先頭1件しか使えず、正規化が二重化する | |
| 両方を残す | libsekka 単体でも変えられるが、真実の所在が2か所になる | |

### 選び直し中の「次候補」も追従させるか

| Option | Description | Selected |
|--------|-------------|----------|
| 追従させる（本家準拠、推奨） | 本家 sekka-rK-trans-key が両方のキーマップに束縛される構造に合わせる。Ctrl-N/Ctrl-P/Space は固定のまま残る | ✓ |
| 変換トリガーだけ変える | 確定直後の再トリガーをどちらにするかが新しい曖昧点になる | |
| 設定項目を2つに分ける | spec.md FR-007 は1件しか要求せず、「新規機能を追加しない」方針から外れる | |

### C ABI の形

| Option | Description | Selected |
|--------|-------------|----------|
| sekka_context_trigger() を1本足す（推奨） | 状態依存の3つの意味を libsekka 内部で分岐。本家のキーマップ構造と同型 | ✓ |
| process_key_event にフラグを足す | 全キー呼び出しのシグネチャが変わり、既存テスト・E2E・手書きヘッダが広く影響を受ける | |
| 予約 keysym で渡す | 変更は最小だが、ログとデバッグで実キーと内部表現が一致しなくなる | |

### 普通の文字キーをトリガーに割り当てられたとき

| Option | Description | Selected |
|--------|-------------|----------|
| 受け入れてトリガー優先（推奨） | 判定順を固定しユーザーの選択を尊重。回帰テストで1件固定 | ✓ |
| 修飾キー必須にする | 保存エラーをUIへ返す経路が無く、黙って戻される見た目になる | |
| 今回は決めない | テストも置かない | |

---

## あいまい検索閾値を開くか閉じるか

### 閾値をユーザーに開くか

| Option | Description | Selected |
|--------|-------------|----------|
| UIから外して固定にする（推奨） | 本家 defconst 0.94（非カスタマイズ）に揃える。FuzzyThreshold と set_fuzzy_threshold を削除。spec.md FR-007 の改訂が必要 | ✓ |
| UIに開き既定を94に直す | spec.md をそのまま履行するが、索引と長さ差足切りが 0.94 前提である説明が必要 | |
| 隠し設定にする | conf には残すが configtool には出さない | |

### 仕様側ドキュメントのずれをどこまで直すか

| Option | Description | Selected |
|--------|-------------|----------|
| 3件とも Phase 5 で直す（推奨） | spec.md FR-007 / ROADMAP Phase 5 の Requirements と成功基準（FR-009 追加）/ CONCERNS.md | ✓ |
| ROADMAP と CONCERNS だけ | spec.md に「未配線のスタブ」記述が残り、実装とずれたままになる | |
| FR-009 は別フェーズにする | 実装は Phase 5、宣言は Phase 6。Note の宛先を書き換える必要がある | |

### FR-009 の phase.complete 誤書き戻し対策

| Option | Description | Selected |
|--------|-------------|----------|
| 宣言禁止を解除して普通に扱う（推奨） | 提示側が Phase 5 で完結するので禁止は役目を終える。Note を「二相だった履歴」に書き換える | ✓ |
| Phase 4 と同じ GUARD を置く | 安全だが全プランの frontmatter を毎回監視する手間 | |
| 今回は決めず plan-phase に渡す | | |

---

## SC2 UI・操作感の測り方

### 候補ラベル 1.〜0. と番号選択が効かない不一致

| Option | Description | Selected |
|--------|-------------|----------|
| ラベルをやめる（本家準拠、推奨） | 本家に番号選択は無く、数字キーは「確定して数字を挿入」。存在しない操作を示唆しない | ✓ |
| 番号選択を実装する | fcitx5 の他IMとは揃うが、本家の操作モデルと D-12/D-13 に反する | |
| 現状のまま受理する | ユーザーが 1 を押すと意図しない確定＋「1」挿入が起きる | |

### SekkaCandidateWord::select() の空実装

| Option | Description | Selected |
|--------|-------------|----------|
| クリックで確定するよう実装（推奨） | fcitx5 では候補をクリックで選べるのが標準。SC-005 に直接効く。本家に対応操作は無く移植先固有の判断 | ✓ |
| 空実装のままで理由を書く | 実装は増えないが、ユーザーからは壊れて見える | |
| 候補ウィンドウをクリック不可にする | fcitx5 の標準から離れる | |

### SC2 の合否の取り方

| Option | Description | Selected |
|--------|-------------|----------|
| 自動側を主にし目視を1回（推奨） | Phase 4 の D-99 と同形。DBus シグナルで標準APIを固め、見た目は実Wayland目視1回 | ✓ |
| 入れ子コンポジタで自動化する | 安定すれば強いが、フォント・テーマ差で壊れやすく隔離規律の再検討を伴う | |
| 目視UATだけにする | 回帰が取れない | |

---

## SC4 起動時間とRSS解釈

### SC4 を何で測るか

| Option | Description | Selected |
|--------|-------------|----------|
| 起動と初回アクティベートの2本立て（推奨） | OnDemand=True が効いていることを起動時間差で示し、辞書mmapのコストは初回アクティベートで別に測る | ✓ |
| 起動時間だけ測る | 「初めて Sekka に切り替えたとき」を見逃す | |
| OnDemand を外して最悪を測る | 配布形態と違うものを測ることになる | |

### RSS 20MB 制約の解釈

| Option | Description | Selected |
|--------|-------------|----------|
| anonymous RSS で見る（Claude 推奨） | mmap は回収可能。anonymous 15,704kB なら制約内。PROJECT.md を「anonymous RSS 20MB以下」へ改訂 | |
| 合計RSS で見る | 現状 28,628kB は超過。対症療法はいずれも PROJECT.md でスコープ外 | |
| 制約を取り下げる | SC-006 の制約から外し、D-87 の「測って記録に止める」を恒久化 | ✓ |

**User's choice:** 制約を取り下げる（Claude の推奨とは異なる選択）
**Notes:** `PROJECT.md` §Constraints から「RSS 20MB以下」を削り、`_rss_breakdown` による
測定と記録は Phase 5 でも継続する。spec.md には RSS の記述が無いため spec 側の改訂は不要

### SC4 の合否閾値

| Option | Description | Selected |
|--------|-------------|----------|
| sekka ありなしの差で見る（推奨） | マシン性能に依らず、OnDemand が効いているという主張そのものを測る。具体値は plan-phase が実測後に置く | ✓ |
| 絶対値で置く | CI や遅いマシンで不安定 | |
| 記録のみにする | ROADMAP 成功基準4 の改訂が必要 | |

---

## Claude's Discretion

- 通知の文面・通知レベル・重複抑制、notifications アドオン不在時の退避
- 設定変更時の未確定入力の扱い（既存の `reset(true)` 規律に揃えるのが自然）
- 設定項目の表示名・説明文、`UserDictionaryPath` の既定値の扱い
- 候補ウィンドウのページング（1ページ10件固定）とレイアウトヒント（`Vertical`）
- 起動時間の測定回数・ばらつきの扱い・測定コードの置き場所
- 非数字ラベルの具体（空ラベルか記号か）

## Deferred Ideas

- アイコン `fcitx-sekka` の作成と install（hicolor 5サイズ＋`org.fcitx.Fcitx5.*` エイリアス）
- `fcitx5_translate_desktop_file` による addon / inputmethod メタデータの i18n
- 設定項目を「変換キー」と「次候補キー」に分割する案
- 候補ウィンドウのページング・レイアウトの見直し
- ユーザー辞書ファイルのパーミッション（umask 依存）
- 辞書サイズ上限・ストリーミング検索・トライ最適化（D-120 で当面の動機は消滅）
