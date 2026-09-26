# Phase 5: fcitx5統合・設定検証 - Context

**Gathered:** 2026-09-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Sekka が fcitx5 の入力メソッドとして正しく登録・表示され、設定画面から辞書パスと
変換トリガーキーを変更でき（fcitx5 再起動なしに反映され）、候補ウィンドウ・プリエディットが
fcitx5 標準 API を通じて他の入力メソッドと同じ操作感で表示され、Sekka モジュールが
fcitx5 全体の起動を遅延させないことを、隔離 fcitx5 環境と実 Wayland で検証し、
検証で見つかった不具合を修正する。

**対象要件:** FR-004 / FR-006 / FR-007 / FR-008、および FR-009 の第二相（提示側。D-108 で
本フェーズに正式に取り込む）。ROADMAP 成功基準 1〜5（SC-004 / SC-005 / SC-006 に対応）。

**このフェーズで実装する（検証の結果ではなく、着手前から分かっている欠落）:**

- `SekkaEngine::getConfig()` / `setConfig()` — 現状 override が無く、設定 UI が存在しない
- 変換トリガーキーの設定反映 — 現状 Ctrl-J が `libsekka/src/capi.rs` にハードコード
- 辞書ロード失敗・パス拒否のユーザーへの提示（notifications アドオン連携）
- 配布メタデータの欠落（InputMethod の `Configurable=True`、`[Addon/Dependencies]`）

**このフェーズでやらないこと:** 新しい入力機能・操作モデルの変更。候補生成・あいまい検索・
学習のロジック（Phase 2〜4 で確定済み）。アイコンの作成と i18n（D-107）。

</domain>

<decisions>
## Implementation Decisions

### 設定フレームワークの器

- **D-104（設定はアドオン設定1本にまとめる）:** `SekkaEngine` に
  `const Configuration *getConfig() const` と `void setConfig(const RawConfig &)` を
  override し、`sekka.conf.in`（InputMethod メタデータ）に `Configurable=True` を追加する。
  fcitx5 の `InputMethodEngine::getConfigForInputMethod()` の既定実装が `getConfig()` へ
  委譲する（`Fcitx5/Core/fcitx/inputmethodengine.h:126-129`、ただし **entry 側に
  `Configurable=True` が必要**）ため、入力メソッドの歯車とアドオンタブの両方から同じ設定が
  開く。入力メソッド別設定（`getConfigForInputMethod` の独自実装）は Sekka の入力メソッドが
  1つしかないため作らない。配布物としての形は fcitx5-skk 5.1.10 と同一になる。
  — **Reversibility:** reversible — override 2本と conf 1行の追加であり、
  呼び出し側は fcitx5 コアだけ

- **D-105（書き込み可能なマスター辞書パスは拒否したうえで通知する）:** `openDictionaries()` の
  `access(W_OK) == 0` による拒否（02.1-REVIEW CR-01、mmap 中の書き換えによる SIGBUS 回避）は
  **振る舞いを一切変えない**。変えるのは見せ方で、notifications アドオン経由で
  「辞書を読み込めなかった」をユーザーへ伝える。D-64 の辞書ロード失敗3種別
  （`SEKKA_DICT_ERROR_NOT_FOUND` / `_UNREADABLE` / `_CORRUPT`）も同じ経路に乗せる。
  これにより **FR-009 の提示側が本フェーズで完結する**（D-108 参照）。
  — **Reversibility:** reversible — 通知は既存の `FCITX_WARN` 分岐に足す出力経路

- **D-106（SC3 の合否は「変換挙動が変わる」ところまで取る）:** `fcitx5-configtool` は
  `org.fcitx.Fcitx.Controller1` の `GetConfig` / `SetConfig` / `AvailableInputMethods` /
  `ReloadAddonConfig` を叩くだけの薄い DBus クライアント（fcitx5 5.1.19
  `lib/fcitx5/libdbus.so` のシンボルで確認）。したがって既存の隔離 E2E から configtool と
  **同じ経路**を再現できる。合否は「ファイルが書かれた」「`reloadConfig()` が走った」では
  止めず、SetConfig 後に実際にキーを流して ①新しいトリガーキーで変換する ②旧 Ctrl-J では
  変換しない ③新しい辞書パスの語が引ける、まで assert する。Phase 2〜4 と同じ
  「候補列で見る」粒度（D-84 の系統）。SC1（入力メソッド一覧への表示）も
  `AvailableInputMethods` / `GetAddonsV2` で同じ枠内に自動化する。
  — **Reversibility:** reversible — テストの粒度の話

- **D-107（配布メタデータの棚卸しは履行に必要なものだけ）:** 次の4点だけを直す。
  ① `sekka.conf.in`（InputMethod）に `Configurable=True` を追加（無いと歯車が出ず D-104 が
  効かない）。② `sekka-addon.conf.in.in` に `[Addon/Dependencies]` の core 依存を追加。
  ③ `fcitx5-sekka/data/dictionary_list.in` を削除する — `@FCITX_INSTALL_PKGDATADIR@` が
  未置換のまま install されており（`fcitx5-sekka/CMakeLists.txt:26-28` は `configure_file` を
  通していない）、かつ C++ 側は一度も読まず実際には `config_.dictionaryPath` を使っている
  （`sekka.cpp:297`）。④ `sekka.conf.in` の `Icon=fcitx-sekka` 行を外し fcitx5 の既定に任せる
  — 対応するアイコンファイルがリポジトリに1つも存在しない。アイコンの作成と
  `fcitx5_translate_desktop_file` による i18n は本フェーズではやらない（Deferred へ）。
  — **Reversibility:** reversible — メタデータの編集と1ファイルの削除

### トリガーキー（FR-007）

- **D-108（トリガーキーの合致判定は C++ 側で `KeyList` で行う）:** `SekkaState::keyEvent` で
  `config_.triggerKey.value()`（`fcitx::KeyList`）を fcitx5 の `Key::checkKeyList` にかけ、
  一致したら libsekka には抽象化した「トリガー」の合図を渡す。fcitx5 がキーボード配列と
  修飾キーの正規化を引き受けるため、`capi.rs:24-32` の `ctrl_letter()` / `MOD_CTRL` 相当の
  自前正規化を Rust 側に二重に持たずに済み、`KeyList`（複数キー割り当て）もそのまま扱える。
  libsekka に keysym/modifiers を押し込む案（既存スタブの形）は、`KeyList` の先頭1件しか
  表現できず正規化も二重化するため採らない。
  — **Reversibility:** costly — C ABI の形（D-110）とキー処理の入口が一緒に動く

- **D-109（トリガーキーを変えると選び直し中の「次候補」も追従する）:** 本家は
  `defvar sekka-rK-trans-key "\C-j"` という**1個の変数**を `sekka-mode-map`（変換）と
  `sekka-select-mode-map`（次候補）の**両方**に束縛している（`emacs/sekka.el:123, 127, 143`）。
  この構造に合わせ、設定を Ctrl-Space に変えたら変換も次候補も Ctrl-Space になる。
  Ctrl-N（次）・Ctrl-P（前）・Space は本家どおり固定のまま残るので、旧 Ctrl-J が完全に
  使えなくなっても Ctrl-N で次候補へ進める。設定項目を「変換キー」と「次候補キー」の
  2つに割る案は、spec.md FR-007 が「変換トリガーキー」1件しか要求しておらず、本マイルストーンの
  「新規機能を追加しない」方針（PROJECT.md §Key Decisions）からも外れるため採らない。
  — **Reversibility:** reversible — 判定を呼ぶ箇所の数の問題

- **D-110（C ABI は `sekka_context_trigger()` を1本足す形にする）:** トリガーは状態で意味が
  3通りある（初期状態＝変換、確定表示状態＝選び直しに入る、選び直し中＝次候補）。この分岐は
  libsekka 内部に閉じ、C++ は「トリガーが押された」とだけ伝える。本家の「1つのキーを
  モード別のキーマップが受ける」構造と同型。`sekka_context_process_key_event` の
  シグネチャは**変えない**（全キーの呼び出し経路・既存の Rust テスト・pytest E2E・
  手書きヘッダ `fcitx5-sekka/src/sekka.h` への影響を避けるため）。
  no-op スタブ `sekka_context_set_trigger_key` は削除する。
  — **Reversibility:** costly — C ABI の追加と手書きヘッダ（`sekka.h`）の同期が必要
    （02.1-RESEARCH.md Pitfall 1: cbindgen 生成ヘッダは C++ 側が参照しないので手で直す）

- **D-111（普通の文字キーをトリガーに割り当てられたら受け入れ、トリガーを優先する）:**
  Space 単独や `a` のように、ローマ字バッファへの入力と衝突するキーを設定されても弾かない。
  判定順を「トリガーが先」に固定し、ユーザーの選択をそのまま尊重する（fcitx5 の他の入力
  メソッドと同じ振る舞い）。修飾キー必須にする案は、fcitx5 の設定フレームワークに
  保存エラーを UI へ返す経路が無く「黙って巻き戻される」見た目になるため採らない。
  この振る舞いを回帰テストで1件固定する。
  — **Reversibility:** reversible

### あいまい検索閾値と仕様の整合

- **D-112（あいまい検索閾値はユーザーに開かず固定する）:** 本家は
  `(defconst sekka-jarowinkler-default-threshold 0.94)`（`emacs/sekka-jarowinkler.el:322`）で
  **`defcustom` ではない** — customize 画面にも出ない。これに揃え、`SekkaConfig` から
  `FuzzyThreshold`（現状の既定 `80` = 0.8 は D-57 が固定した 0.94 と不整合なまま放置されている）を
  削り、no-op スタブ `sekka_context_set_fuzzy_threshold` も削除する。
  なお `FuzzySearchConfig.threshold` は Rust 側の実在フィールドとして残す
  （`libsekka/src/fuzzy.rs:16`。テストが 0.7 を注入して使っている）。閾値を可変にしても
  ローマ字プレフィックス索引と長さ差足切り `min/max ≥ 0.70`（本家 `(>= (* 100 mn) (* 70 mx))`
  の移植、`roman_index.rs:76`）は 0.94 前提で作られており、下げても取りこぼしは増え切らない。
  — **Reversibility:** costly — spec.md FR-007 の MUST 文面の改訂を伴う（D-113）

- **D-113（仕様側ドキュメントのずれ3件を本フェーズで直す）:**
  ① `specs/001-fcitx5-sekka-impl/spec.md` FR-007 の第一段階／第二段階の記述を改訂する
  （`set_fuzzy_threshold` の配線を MUST から外し = D-112、`set_trigger_key` を
  `sekka_context_trigger` に書き換える = D-110）。
  ② `ROADMAP.md` Phase 5 の Requirements 行に **FR-009 を追加**し、通知の成功基準を1本足す。
  現状は `REQUIREMENTS.md`「Note on FR-009」が「**Phase 5 の成功基準**が満たされるまで
  Pending」と書いているのに、ROADMAP Phase 5 の Requirements 行にも成功基準1〜5にも
  FR-009 が存在せず、FR-009 は持ち主のいない Pending として永久に残る構造になっている。
  ③ `.planning/codebase/CONCERNS.md`「Configuration APIs Not Implemented」を実態へ更新する。
  — **Reversibility:** costly — 仕様・ロードマップ・要件表の3層を同時に動かす

- **D-114（FR-009 の宣言禁止は解除し、通常の要件として扱う）:** `REQUIREMENTS.md`
  「Note on FR-009」の「Phase 5 完了まで `requirements: [FR-009]` を PLAN の frontmatter に
  持たせないこと」という禁止は、提示側が本フェーズで完結する以上、役目を終える。
  通知を実装・検証する PLAN で普通に FR-009 を宣言し、Note は「二相要件だった履歴」として
  書き換える。Phase 4 が置いた GUARD 形式（全 PLAN の frontmatter を監視して差し戻す）は
  本フェーズでは置かない。
  — **Reversibility:** reversible — ドキュメント上の注記の書き換え

### 候補ウィンドウ・プリエディット（FR-006 / SC-005）

- **D-115（候補ラベル `1. 〜 0. ` をやめる）:** 現状 `sekkacandidatelist.cpp:54-55` が
  番号ラベルを出しているが、選び直し中の数字キーは本家どおり「表示中の候補を確定して
  数字を挿入」であり（本家 doc「その他 現在表示されている候補で確定・終了し、継続して
  文字入力を行えます」、我々の D-12 / D-13 / Phase 01.3 D-29）、番号選択は効かない。
  UI が存在しない操作を示唆しないよう、非数字ラベルまたは空ラベルにする。
  番号選択を実装する案は本家の操作モデルと D-12 / D-13 に反するため採らない。
  — **Reversibility:** reversible

- **D-116（候補のマウスクリックで確定するよう `select()` を実装する）:**
  `SekkaCandidateWord::select()`（`sekkacandidatelist.cpp:17-20`）は現在空実装で、
  classicui で候補をクリックしても無反応。`sekka_context_select_candidate` +
  `confirm_candidate` を呼び、確定出力とプリエディットを更新する。本家（Emacs）には
  候補ウィンドウ自体が無いため対応操作が存在せず、これは**移植先固有の判断**である。
  fcitx5 では候補をクリックで選べるのが標準であり、SC-005「他の fcitx5 入力メソッドと
  同じ操作感」に直接効く。
  — **Reversibility:** reversible

- **D-117（SC2 は自動側を主にし、実 Wayland の目視 UAT を1回加える）:** Phase 4 の D-99 と
  同じ形。既存 E2E は `--enable=sekka,keyboard,dbus,dbusfrontend --disable=all`
  （`e2e/conftest.py:718-722`）で classicui を積んでいないため、候補ウィンドウの見た目は
  headless では観測できない。自動側では DBus の `InputContext1` シグナル（プリエディット更新・
  候補列の通知）で「fcitx5 標準 API に乗っていること」を固め、テーマ追従と見た目・
  クリック確定・ラベル表示は実 Wayland の目視 UAT 1回で見る。入れ子コンポジタ
  （cage / weston）で自動化する案は、フォント・テーマ差で壊れやすく、PROJECT.md の
  隔離規律（`dbus-run-session` 禁止）の周辺を再検討することになるため採らない。
  — **Reversibility:** reversible

### 起動時間とメモリ（SC-006）

- **D-118（SC4 は「起動」と「初回アクティベート」の2本立てで測る）:**
  `sekka-addon.conf.in.in:7` の `OnDemand=True` により、21MB のマスター辞書を mmap する
  `SekkaEngine` のコンストラクタは fcitx5 起動時ではなく**アドオンが初めて要求されたとき**に
  走る（`sekka.cpp:170-180`）。したがって ① fcitx5 が `org.fcitx.Fcitx5` を名乗るまでの時間を
  `--enable` に sekka を含む場合と含まない場合で比べる（OnDemand が効いているという主張
  そのものを測る）、② 辞書 mmap のコストは初回アクティベート時間として別に測る
  （Phase 3 のコールド初回実測とつながる）。
  — **Reversibility:** reversible

- **D-119（SC4 の合否は絶対値ではなく sekka ありなしの差で取る）:** spec.md SC-006 は
  「十分に短く」としか書いておらず、数値は我々が決めることになる。マシン性能に依存する
  絶対値（例「200ms 以下」）は CI や遅いマシンで不安定になるため置かず、
  「sekka を有効にした場合と無効にした場合の起動時間の差」で判定する。具体的な許容差は
  plan-phase が実測を見てから置く。
  — **Reversibility:** reversible

- **D-120（`PROJECT.md` の「RSS 20MB以下」制約は取り下げる）:** Phase 3 実測は
  合計 28,628kB / file-backed 12,924kB / anonymous 15,704kB（`03-04-SUMMARY.md`）で、
  合計値では制約を超過している。ユーザー判断により、**解釈を確定するのではなく制約自体を
  取り下げる**。`PROJECT.md` §Constraints から「RSS 20MB以下」を外し、D-87 の
  「測って記録に止める。合否にはしない」という扱いを恒久化する。
  `e2e/test_full_dict_latency.py` の `_rss_breakdown`（assert なしの記録専用ヘルパー）は
  そのまま残し、Phase 5 でも測って記録する。spec.md には RSS の記述が無いので
  spec 側の改訂は不要。`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`
  はこの決定で解決済みとして閉じる。
  — **Reversibility:** costly — PROJECT.md の Constraints を1行削る決定であり、
    将来 v2 で辞書を拡大する際にメモリ上限の議論を一から立て直すことになる

### Claude's Discretion

以下は議論で明示的に決めなかった。plan-phase / 実装側の裁量で決めてよい。

- 通知の文面・通知レベル（`Notification::Type`）・重複抑制の有無、notifications アドオンが
  無効な環境での退避（`FCITX_WARN` のみに落とす想定）
- 設定変更（`setConfig`）時の未確定入力の扱い。既存の `reloadDictionaries()` は
  `reset(true)` でコミットしてから捨てる規律（D-15 準拠、`sekka.cpp:273-286`）を持っており、
  トリガーキー変更時も同じ規律に揃えるのが自然
- 設定項目の表示名・説明文、`UserDictionaryPath` の既定値の扱い
- 候補ウィンドウのページング（現状 1ページ10件固定）とレイアウトヒント（現状 `Vertical`）
- 起動時間の測定回数・ばらつきの扱い・測定コードの置き場所
- 非数字ラベルの具体（空ラベルか記号か）

### Folded Todos

- **`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`**
  — Phase 3（03-06）が「合計RSSか anonymous 分かの解釈確定」を Phase 5 へ明示的に送ったもの。
  D-120 で「制約自体を取り下げる」という形で解決する。todo は本フェーズ完了時に閉じる。

- **`.planning/todos/pending/merge-candidate-learn-pair-asymmetry.md`**
  — `libsekka/src/context.rs:71-88` の `merge_candidate` で `frequency` / `score` は最大値を
  採るのに `learn_pair` だけ先勝ちで、その理由（最初の辞書引きの読みが記録対象として正しい）が
  コードに書かれていない。`suggested_phase` は 4 だったが Phase 4 で処理されずに残った。
  コード変更は不要で、doc コメントと `specs/001-fcitx5-sekka-impl/data-model.md` の
  `Candidate.learn_pair` 行への1行追記のみ。**本フェーズのドメイン（fcitx5統合・設定）とは
  無関係**だが、ユーザー判断により取り込む。

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 本フェーズの要件・成功基準

- `.planning/ROADMAP.md` §Phase 5（406〜420行） — ゴール・依存・成功基準1〜5。
  **D-113 でこのフェーズの Requirements 行と成功基準を改訂する**（FR-009 の追加）
- `.planning/REQUIREMENTS.md` — FR-004 / FR-006 / FR-007 / FR-008 の本文、
  「Note on FR-009」（D-114 で書き換える）、Traceability 表
- `specs/001-fcitx5-sekka-impl/spec.md` FR-004（368-369行）/ FR-006（390-391行）/
  FR-007（392-402行、二相の記述。**D-113 で改訂**）/ FR-008（403-404行）/ FR-009、
  および SC-004 / SC-005 / SC-006（502-507行）

### 引き継いだ決定（読まずに再発明しないこと）

- `.planning/phases/02.1-fuzzy-search-dictionary-format/02.1-CONTEXT.md` — D-64（辞書ロード
  失敗3種別を C ABI へ上げる）、D-65（ユーザーへの提示は Phase 5）、D-66（FR-009 の二相扱い）
- `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md` — D-57 / D-58 /D-59（あいまい検索を
  ローマ字同士の JW・閾値0.94・ビルド時索引へ）、D-84（合否の粒度）、D-87（RSS は記録のみ）
- `.planning/phases/04-user-dictionary-learning/04-CONTEXT.md` — D-99（自動E2Eを本体とし
  実GUI UAT を1回加える）、D-102（保存失敗はログのみ・入力を止めない）
- `.planning/phases/01.2-reselection-redesign/01.2-CONTEXT.md` — D-14 / D-15（フォーカス喪失で
  捨てる／明示的な状態変更ではコミットしてから消す）。設定保存時の未確定入力の扱いの土台
- `.planning/phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md` — D-01（操作仕様は
  本家 Sekka を正とする）、D-09（選び直し中の直接切替キー）
- `.planning/phases/03-dictionary-fuzzy-search/03-06-SUMMARY.md` §「Phase 5参照用」実測値まとめ
  — 辞書生成／フル辞書遅延（ウォーム・コールド）／RSS内訳／strace／あいまい検索候補数

### 本家 Sekka（操作仕様の基準。PROJECT.md §Key Decisions の D-01 により常に正）

- `https://github.com/kiyoka/sekka/blob/master/emacs/sekka.el` — `sekka-rK-trans-key`
  （123行、`defvar` で `"\C-j"`）、`sekka-mode-map`（125-129行）、
  `sekka-select-mode-map`（131-151行）。**D-109 の根拠**（1つの変数が両方のキーマップに束縛）
- `https://github.com/kiyoka/sekka/blob/master/emacs/sekka-jarowinkler.el` —
  `sekka-jarowinkler-default-threshold`（322行、`defconst` 0.94）。**D-112 の根拠**
  （本家は閾値をカスタマイズ対象にしていない）
- `https://github.com/kiyoka/sekka/blob/master/doc/Sekka.Emacs.md` §キーマップ一覧（159-210行）
  — 「その他 現在表示されている候補で確定・終了し、継続して文字入力を行えます」。
  **D-115 の根拠**（番号選択は存在しない）。§カスタマイズ（215-222行）— customize-group に
  出るのは `defcustom` のみ

### fcitx5 側の機構（バージョンを明記すること）

- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Core/fcitx/inputmethodengine.h`
  120-143行 — `getConfigForInputMethod` / `setConfigForInputMethod` が `getConfig()` /
  `setConfig()` へ委譲すること、および「The entry need to have `Configurable=True`」。
  **D-104 / D-107① の根拠**
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/lib/fcitx5/libdbus.so` —
  `org.fcitx.Fcitx.Controller1` の `GetConfig` / `SetConfig` / `AvailableInputMethods` /
  `GetAddons` / `GetAddonsV2` / `ReloadAddonConfig`。**D-106 の根拠**
  （configtool と同じ経路を E2E から再現できる）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/lib/fcitx5/libnotifications.so` —
  `org.freedesktop.Notifications` / `Notify`。**D-105 の実装先**。隔離バスには通知デーモンが
  居ないため、E2E では jeepney で偽の通知デーモンを名乗らせて `Notify` 呼び出しを捕まえる
- `/nix/store/*/fcitx5-skk-5.1.10/share/fcitx5/addon/skk.conf` および
  `.../inputmethod/skk.conf` — 配布物の比較対象。`Configurable=True` が **両方**に居ること、
  `[Addon/Dependencies] 0=core:5.1.13` があること。**D-107 の比較基準**

### 実装対象ファイル

- `fcitx5-sekka/src/sekka.h`（112-169行 `SekkaEngine`、21-71行の手書き C ABI 宣言）
- `fcitx5-sekka/src/sekka.cpp`（237-240行 `reloadConfig`、295-366行 `openDictionaries`、
  268-293行 `reloadDictionaries`、41-88行 `SekkaState::keyEvent`）
- `fcitx5-sekka/src/sekkaconfig.h`（14-29行 `FCITX_CONFIGURATION(SekkaConfig, ...)`）
- `fcitx5-sekka/src/sekkacandidatelist.cpp`（17-20行 `select()`、54-55行 ラベル生成）
- `fcitx5-sekka/src/sekka.conf.in` / `sekka-addon.conf.in.in` / `src/CMakeLists.txt`
- `fcitx5-sekka/CMakeLists.txt`（26-28行 `dictionary_list` の install）
- `libsekka/src/capi.rs`（87-157行 `handle_selecting_key`、159-190行 `dispatch_input`、
  944-957行 設定API スタブ2本）
- `libsekka/src/fuzzy.rs`（16-22行 `FuzzySearchConfig`）
- `e2e/conftest.py`（652-750行 `fcitx5_launcher`。`--enable` / `--disable` の指定箇所）
- `.planning/codebase/CONCERNS.md` §Unimplemented/Stub APIs（22-43行）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- **`SekkaEngine::reloadConfig()`（`sekka.cpp:237-240`）** — すでに
  `readAsIni(config_, "conf/sekka.conf")` + `reloadDictionaries()` を行う。`setConfig()` は
  この関数に合流させればよく、辞書パス変更の「再起動なしの反映」は**配線済み**である。
  未配線なのはトリガーキーと（D-112 で削除する）あいまい閾値だけ
- **`SekkaEngine::reloadDictionaries()`（`sekka.cpp:268-293`）** — 全入力コンテキストを
  `reset(true)` でコミットしてから辞書を差し替える規律（D-15 準拠）が既にある。
  トリガーキー変更時もこの形を流用できる
- **`FuzzySearchConfig.threshold`（`fuzzy.rs:16`）** — 実在のフィールドで、テストが 0.7 を
  注入して使っている。D-112 で UI から外しても Rust 側のテスト用の口は残る
- **`e2e/conftest.py` の `fcitx5_launcher`** — 隔離 HOME / XDG / 自前 dbus-daemon / 鮮度検査
  （`sekka_addon_fresh`）/ 隔離不変条件検査（D-46）が揃った共通フィクスチャ。
  `extra_args` と `--enable` を差し替えるだけで classicui / notifications を足せる
- **`e2e/test_full_dict_latency.py` の `_rss_breakdown`** — `/proc/<pid>/smaps_rollup` から
  file-backed / anonymous を分けて取るヘルパー（assert なし）。D-118 / D-120 でそのまま使える

### Established Patterns

- **C ABI の手書きヘッダは自動同期されない** — `fcitx5-sekka/src/sekka.h:18-20` が明記。
  C ABI を変えたら必ず手で直す（02.1-RESEARCH.md Pitfall 1）。D-110 が直接踏む
- **失敗は入力を止めない** — D-35（記録失敗）/ D-102（保存失敗）が「戻り値は捨てるか
  警告ログに出すだけで、コミット・変換・プリエディットのいずれもブロックしない」を
  確立している。D-105 の通知も同じ規律に従う（通知の失敗が入力を止めてはならない）
- **ログにユーザーの入力を載せない** — `sekka.cpp:262-264` / `199-201` のコメントが明示。
  読み・語・候補列は出さず、パスと戻り値だけ。通知の文面も同じ
- **テストは3層 + E2E** — `.planning/config.json` の `test_command` が
  `cargo test` → `ctest` → `pytest` を1コマンドで回す（D-80）。新しい検証はこの3層のどこかに
  必ず載せる

### Integration Points

- **`SekkaEngine` ↔ fcitx5 設定フレームワーク** — `getConfig()` / `setConfig()` の override が
  唯一の接続点（現状は存在しない）。`Configurable=True` は `sekka-addon.conf.in.in` には
  あるが `sekka.conf.in`（InputMethod）には無い
- **`SekkaState::keyEvent` ↔ libsekka** — 現在は全キーが
  `sekka_context_process_key_event(ctx, keysym, modifiers, 0)` の1本に流れる。
  D-108 / D-110 でここにトリガー判定の分岐が入る
- **`SekkaEngine` ↔ notifications アドオン** — 未接続。fcitx5 では
  `FCITX_ADDON_DEPENDENCY_LOADER(notifications, ...)` で任意依存として引く形が標準。
  `sekka-addon.conf.in.in` の `[Addon/Dependencies]` にも現れる
- **`openDictionaries()` の3分岐ログ（`sekka.cpp:316-336`）** — D-64 の3種別がすでに
  switch で分かれている。D-105 の通知はこの switch に足す形になる

</code_context>

<specifics>
## Specific Ideas

- **configtool を GUI として動かさずに検証する** — `fcitx5-configtool` は
  `org.fcitx.Fcitx.Controller1` の薄いクライアントに過ぎないので、jeepney から同じ
  `SetConfig` / `GetConfig` を叩けば「設定画面から変更した」と同じ経路を隔離環境で再現できる。
  GUI を起動する必要があるのはテーマ追従の目視だけ（D-106 / D-117）
- **偽の通知デーモンで FR-009 を自動検証する** — 隔離バスには `servicedir` が無く
  `org.freedesktop.Notifications` を名乗るものが居ない。jeepney でテスト側がその名前を取り、
  `Notify` 呼び出しの引数を記録すれば、通知の発火を合否にできる
- **「OnDemand が効いている」こと自体を主張として測る** — SC-006 の本質は
  「21MB の辞書 mmap が fcitx5 の起動に乗っていない」こと。sekka ありなしの起動時間差で
  それを直接示す（D-118 / D-119）

</specifics>

<deferred>
## Deferred Ideas

- **アイコン `fcitx-sekka` の作成と install** — hicolor 16/22/24/48/64 と
  `org.fcitx.Fcitx5.*` エイリアス（fcitx5-skk と同じ形）。D-107 で本フェーズでは
  `Icon=` 行を外して既定に任せると決めた。デザイン作業を伴うため別途
- **`fcitx5_translate_desktop_file` による addon / inputmethod メタデータの i18n** —
  `.in.in` を使っているのに翻訳工程が無い。fcitx5 organization への移管を見据えるなら
  いずれ必要（PROJECT.md §What This Is）。D-107 で本フェーズ外とした
- **設定項目を「変換キー」と「次候補キー」に分割する** — D-109 で見送り。
  spec.md FR-007 は1件しか要求しておらず、本マイルストーンの「新規機能を追加しない」方針から外れる
- **候補ウィンドウのページング・レイアウトの見直し**（1ページ10件固定・`Vertical` 固定）
  — D-117 の目視 UAT で問題が見えたら改めて判断する
- **ユーザー辞書ファイルのパーミッション（umask 依存）** — `CONCERNS.md`
  「User Dictionary File Permissions Depend on umask」。Phase 4 でも見送られており、
  本フェーズの成功基準にも無い
- **辞書サイズ上限・ストリーミング検索・トライ最適化** — `CONCERNS.md` §Scaling Limits。
  D-120 で RSS 制約を取り下げたため、当面の動機は消えた。v2 で辞書を拡大する場合に再浮上する

### Reviewed Todos (not folded)

なし（保留中の todo 2件はいずれも D-120 / Folded Todos として取り込んだ）

</deferred>

---

*Phase: 5-fcitx5統合・設定検証*
*Context gathered: 2026-09-26*
