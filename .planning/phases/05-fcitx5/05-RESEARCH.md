# Phase 5: fcitx5統合・設定検証 - Research

**Researched:** 2026-09-26
**Domain:** fcitx5設定フレームワーク（`Configuration`/`Option<>`/D-Bus `Controller1`）、fcitx5標準候補UI（`CandidateList`）、notificationsアドオン連携、起動時間計測
**Confidence:** HIGH（4つの優先事項すべてを、隔離fcitx5環境上でのライブプローブ、または `nix store` 上のヘッダファイルの直読で実測・確認済み）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-104（設定はアドオン設定1本にまとめる）:** `SekkaEngine` に
  `const Configuration *getConfig() const` と `void setConfig(const RawConfig &)` を
  override し、`sekka.conf.in`（InputMethod メタデータ）に `Configurable=True` を追加する。
  fcitx5 の `InputMethodEngine::getConfigForInputMethod()` の既定実装が `getConfig()` へ
  委譲する（`Fcitx5/Core/fcitx/inputmethodengine.h:126-129`、ただし **entry 側に
  `Configurable=True` が必要**）ため、入力メソッドの歯車とアドオンタブの両方から同じ設定が
  開く。入力メソッド別設定（`getConfigForInputMethod` の独自実装）は Sekka の入力メソッドが
  1つしかないため作らない。配布物としての形は fcitx5-skk 5.1.10 と同一になる。
  — Reversibility: reversible — override 2本と conf 1行の追加であり、呼び出し側は fcitx5 コアだけ

- **D-105（書き込み可能なマスター辞書パスは拒否したうえで通知する）:** `openDictionaries()` の
  `access(W_OK) == 0` による拒否（02.1-REVIEW CR-01、mmap 中の書き換えによる SIGBUS 回避）は
  **振る舞いを一切変えない**。変えるのは見せ方で、notifications アドオン経由で
  「辞書を読み込めなかった」をユーザーへ伝える。D-64 の辞書ロード失敗3種別
  （`SEKKA_DICT_ERROR_NOT_FOUND` / `_UNREADABLE` / `_CORRUPT`）も同じ経路に乗せる。
  これにより **FR-009 の提示側が本フェーズで完結する**（D-108 参照）。
  — Reversibility: reversible — 通知は既存の `FCITX_WARN` 分岐に足す出力経路

- **D-106（SC3 の合否は「変換挙動が変わる」ところまで取る）:** `fcitx5-configtool` は
  `org.fcitx.Fcitx.Controller1` の `GetConfig` / `SetConfig` / `AvailableInputMethods` /
  `ReloadAddonConfig` を叩くだけの薄い DBus クライアント（fcitx5 5.1.19
  `lib/fcitx5/libdbus.so` のシンボルで確認）。したがって既存の隔離 E2E から configtool と
  **同じ経路**を再現できる。合否は「ファイルが書かれた」「`reloadConfig()` が走った」では
  止めず、SetConfig 後に実際にキーを流して ①新しいトリガーキーで変換する ②旧 Ctrl-J では
  変換しない ③新しい辞書パスの語が引ける、まで assert する。Phase 2〜4 と同じ
  「候補列で見る」粒度（D-84 の系統）。SC1（入力メソッド一覧への表示）も
  `AvailableInputMethods` / `GetAddonsV2` で同じ枠内に自動化する。
  — Reversibility: reversible — テストの粒度の話

- **D-107（配布メタデータの棚卸しは履行に必要なものだけ）:** 次の4点だけを直す。
  ① `sekka.conf.in`（InputMethod）に `Configurable=True` を追加（無いと歯車が出ず D-104 が
  効かない）。② `sekka-addon.conf.in.in` に `[Addon/Dependencies]` の core 依存を追加。
  ③ `fcitx5-sekka/data/dictionary_list.in` を削除する — `@FCITX_INSTALL_PKGDATADIR@` が
  未置換のまま install されており（`fcitx5-sekka/CMakeLists.txt:26-28` は `configure_file` を
  通していない）、かつ C++ 側は一度も読まず実際には `config_.dictionaryPath` を使っている
  （`sekka.cpp:297`）。④ `sekka.conf.in` の `Icon=fcitx-sekka` 行を外し fcitx5 の既定に任せる
  — 対応するアイコンファイルがリポジトリに1つも存在しない。アイコンの作成と
  `fcitx5_translate_desktop_file` による i18n は本フェーズではやらない（Deferred へ）。
  — Reversibility: reversible — メタデータの編集と1ファイルの削除

- **D-108（トリガーキーの合致判定は C++ 側で `KeyList` で行う）:** `SekkaState::keyEvent` で
  `config_.triggerKey.value()`（`fcitx::KeyList`）を fcitx5 の `Key::checkKeyList` にかけ、
  一致したら libsekka には抽象化した「トリガー」の合図を渡す。fcitx5 がキーボード配列と
  修飾キーの正規化を引き受けるため、`capi.rs:24-32` の `ctrl_letter()` / `MOD_CTRL` 相当の
  自前正規化を Rust 側に二重に持たずに済み、`KeyList`（複数キー割り当て）もそのまま扱える。
  libsekka に keysym/modifiers を押し込む案（既存スタブの形）は、`KeyList` の先頭1件しか
  表現できず正規化も二重化するため採らない。
  — Reversibility: costly — C ABI の形（D-110）とキー処理の入口が一緒に動く

- **D-109（トリガーキーを変えると選び直し中の「次候補」も追従する）:** 本家は
  `defvar sekka-rK-trans-key "\C-j"` という**1個の変数**を `sekka-mode-map`（変換）と
  `sekka-select-mode-map`（次候補）の**両方**に束縛している（`emacs/sekka.el:123, 127, 143`）。
  この構造に合わせ、設定を Ctrl-Space に変えたら変換も次候補も Ctrl-Space になる。
  Ctrl-N（次）・Ctrl-P（前）・Space は本家どおり固定のまま残るので、旧 Ctrl-J が完全に
  使えなくなっても Ctrl-N で次候補へ進める。設定項目を「変換キー」と「次候補キー」の
  2つに割る案は、spec.md FR-007 が「変換トリガーキー」1件しか要求しておらず、本マイルストーンの
  「新規機能を追加しない」方針（PROJECT.md §Key Decisions）からも外れるため採らない。
  — Reversibility: reversible — 判定を呼ぶ箇所の数の問題

- **D-110（C ABI は `sekka_context_trigger()` を1本足す形にする）:** トリガーは状態で意味が
  3通りある（初期状態＝変換、確定表示状態＝選び直しに入る、選び直し中＝次候補）。この分岐は
  libsekka 内部に閉じ、C++ は「トリガーが押された」とだけ伝える。本家の「1つのキーを
  モード別のキーマップが受ける」構造と同型。`sekka_context_process_key_event` の
  シグネチャは**変えない**（全キーの呼び出し経路・既存の Rust テスト・pytest E2E・
  手書きヘッダ `fcitx5-sekka/src/sekka.h` への影響を避けるため）。
  no-op スタブ `sekka_context_set_trigger_key` は削除する。
  — Reversibility: costly — C ABI の追加と手書きヘッダ（`sekka.h`）の同期が必要
    （02.1-RESEARCH.md Pitfall 1: cbindgen 生成ヘッダは C++ 側が参照しないので手で直す）

- **D-111（普通の文字キーをトリガーに割り当てられたら受け入れ、トリガーを優先する）:**
  Space 単独や `a` のように、ローマ字バッファへの入力と衝突するキーを設定されても弾かない。
  判定順を「トリガーが先」に固定し、ユーザーの選択をそのまま尊重する（fcitx5 の他の入力
  メソッドと同じ振る舞い）。修飾キー必須にする案は、fcitx5 の設定フレームワークに
  保存エラーを UI へ返す経路が無く「黙って巻き戻される」見た目になるため採らない。
  この振る舞いを回帰テストで1件固定する。
  — Reversibility: reversible

- **D-112（あいまい検索閾値はユーザーに開かず固定する）:** 本家は
  `(defconst sekka-jarowinkler-default-threshold 0.94)`（`emacs/sekka-jarowinkler.el:322`）で
  **`defcustom` ではない** — customize 画面にも出ない。これに揃え、`SekkaConfig` から
  `FuzzyThreshold`（現状の既定 `80` = 0.8 は D-57 が固定した 0.94 と不整合なまま放置されている）を
  削り、no-op スタブ `sekka_context_set_fuzzy_threshold` も削除する。
  なお `FuzzySearchConfig.threshold` は Rust 側の実在フィールドとして残す
  （`libsekka/src/fuzzy.rs:16`。テストが 0.7 を注入して使っている）。閾値を可変にしても
  ローマ字プレフィックス索引と長さ差足切り `min/max ≥ 0.70`（本家 `(>= (* 100 mn) (* 70 mx))`
  の移植、`roman_index.rs:76`）は 0.94 前提で作られており、下げても取りこぼしは増え切らない。
  — Reversibility: costly — spec.md FR-007 の MUST 文面の改訂を伴う（D-113）

- **D-113（仕様側ドキュメントのずれ3件を本フェーズで直す）:**
  ① `specs/001-fcitx5-sekka-impl/spec.md` FR-007 の第一段階／第二段階の記述を改訂する
  （`set_fuzzy_threshold` の配線を MUST から外し = D-112、`set_trigger_key` を
  `sekka_context_trigger` に書き換える = D-110）。
  ② `ROADMAP.md` Phase 5 の Requirements 行に **FR-009 を追加**し、通知の成功基準を1本足す。
  現状は `REQUIREMENTS.md`「Note on FR-009」が「**Phase 5 の成功基準**が満たされるまで
  Pending」と書いているのに、ROADMAP Phase 5 の Requirements 行にも成功基準1〜5にも
  FR-009 が存在せず、FR-009 は持ち主のいない Pending として永久に残る構造になっている。
  ③ `.planning/codebase/CONCERNS.md`「Configuration APIs Not Implemented」を実態へ更新する。
  — Reversibility: costly — 仕様・ロードマップ・要件表の3層を同時に動かす

- **D-114（FR-009 の宣言禁止は解除し、通常の要件として扱う）:** `REQUIREMENTS.md`
  「Note on FR-009」の「Phase 5 完了まで `requirements: [FR-009]` を PLAN の frontmatter に
  持たせないこと」という禁止は、提示側が本フェーズで完結する以上、役目を終える。
  通知を実装・検証する PLAN で普通に FR-009 を宣言し、Note は「二相要件だった履歴」として
  書き換える。Phase 4 が置いた GUARD 形式（全 PLAN の frontmatter を監視して差し戻す）は
  本フェーズでは置かない。
  — Reversibility: reversible — ドキュメント上の注記の書き換え

- **D-115（候補ラベル `1. 〜 0. ` をやめる）:** 現状 `sekkacandidatelist.cpp:54-55` が
  番号ラベルを出しているが、選び直し中の数字キーは本家どおり「表示中の候補を確定して
  数字を挿入」であり（本家 doc「その他 現在表示されている候補で確定・終了し、継続して
  文字入力を行えます」、我々の D-12 / D-13 / Phase 01.3 D-29）、番号選択は効かない。
  UI が存在しない操作を示唆しないよう、非数字ラベルまたは空ラベルにする。
  番号選択を実装する案は本家の操作モデルと D-12 / D-13 に反するため採らない。
  — Reversibility: reversible

- **D-116（候補のマウスクリックで確定するよう `select()` を実装する）:**
  `SekkaCandidateWord::select()`（`sekkacandidatelist.cpp:17-20`）は現在空実装で、
  classicui で候補をクリックしても無反応。`sekka_context_select_candidate` +
  `confirm_candidate` を呼び、確定出力とプリエディットを更新する。本家（Emacs）には
  候補ウィンドウ自体が無いため対応操作が存在せず、これは**移植先固有の判断**である。
  fcitx5 では候補をクリックで選べるのが標準であり、SC-005「他の fcitx5 入力メソッドと
  同じ操作感」に直接効く。
  — Reversibility: reversible

- **D-117（SC2 は自動側を主にし、実 Wayland の目視 UAT を1回加える）:** Phase 4 の D-99 と
  同じ形。既存 E2E は `--enable=sekka,keyboard,dbus,dbusfrontend --disable=all`
  （`e2e/conftest.py:718-722`）で classicui を積んでいないため、候補ウィンドウの見た目は
  headless では観測できない。自動側では DBus の `InputContext1` シグナル（プリエディット更新・
  候補列の通知）で「fcitx5 標準 API に乗っていること」を固め、テーマ追従と見た目・
  クリック確定・ラベル表示は実 Wayland の目視 UAT 1回で見る。入れ子コンポジタ
  （cage / weston）で自動化する案は、フォント・テーマ差で壊れやすく、PROJECT.md の
  隔離規律（`dbus-run-session` 禁止）の周辺を再検討することになるため採らない。
  — Reversibility: reversible

- **D-118（SC4 は「起動」と「初回アクティベート」の2本立てで測る）:**
  `sekka-addon.conf.in.in:7` の `OnDemand=True` により、21MB のマスター辞書を mmap する
  `SekkaEngine` のコンストラクタは fcitx5 起動時ではなく**アドオンが初めて要求されたとき**に
  走る（`sekka.cpp:170-180`）。したがって ① fcitx5 が `org.fcitx.Fcitx5` を名乗るまでの時間を
  `--enable` に sekka を含む場合と含まない場合で比べる（OnDemand が効いているという主張
  そのものを測る）、② 辞書 mmap のコストは初回アクティベート時間として別に測る
  （Phase 3 のコールド初回実測とつながる）。
  — Reversibility: reversible

- **D-119（SC4 の合否は絶対値ではなく sekka ありなしの差で取る）:** spec.md SC-006 は
  「十分に短く」としか書いておらず、数値は我々が決めることになる。マシン性能に依存する
  絶対値（例「200ms 以下」）は CI や遅いマシンで不安定になるため置かず、
  「sekka を有効にした場合と無効にした場合の起動時間の差」で判定する。具体的な許容差は
  plan-phase が実測を見てから置く。
  — Reversibility: reversible

- **D-120（`PROJECT.md` の「RSS 20MB以下」制約は取り下げる）:** Phase 3 実測は
  合計 28,628kB / file-backed 12,924kB / anonymous 15,704kB（`03-04-SUMMARY.md`）で、
  合計値では制約を超過している。ユーザー判断により、**解釈を確定するのではなく制約自体を
  取り下げる**。`PROJECT.md` §Constraints から「RSS 20MB以下」を外し、D-87 の
  「測って記録に止める。合否にはしない」という扱いを恒久化する。
  `e2e/test_full_dict_latency.py` の `_rss_breakdown`（assert なしの記録専用ヘルパー）は
  そのまま残し、Phase 5 でも測って記録する。spec.md には RSS の記述が無いので
  spec 側の改訂は不要。`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`
  はこの決定で解決済みとして閉じる。
  — Reversibility: costly — PROJECT.md の Constraints を1行削る決定であり、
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

### Deferred Ideas (OUT OF SCOPE)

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
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FR-004 | fcitx5設定フレームワークを通じて辞書ファイルパスの設定を提供する | `getConfig()`/`setConfig()`のoverride（Pattern 1）で実現。実機で現状の失敗モード（`GetConfig`が`"Failed to get addon config."`を返す）を確認済み。`SetConfig`のワイヤ形状・反映確認手順はCode Examples節に実測例あり |
| FR-006 | fcitx5標準API（InputContext、CandidateList、プリエディット）を通じてUI表示する | 既存`SekkaCandidateList`/`updatePreedit()`が標準APIに乗っていることを確認済み（D-115/D-116のギャップのみ残る）。自動検証は既存`InputContext1`シグナル待受ヘルパー（`dbus_helpers.py`）を再利用する方針（D-117） |
| FR-007 | 変換トリガーキー（デフォルト: Ctrl-J）はユーザーが設定で変更可能である | `Key::checkKeyList`によるC++側判定（Pattern 3、D-108）と新設`sekka_context_trigger()`（D-110）で実現。`SekkaConfig::triggerKey`は既に`Option<KeyList>`型で用意されている |
| FR-008 | fcitx5モジュールとして正しく登録され、入力メソッド選択画面に表示される | `Configurable=True`の欠落を実機`AvailableInputMethods`の実測値（末尾bool=`False`）で確認済み（Pitfall 3）。`[Addon/Dependencies]`欠落も`GetAddonsV2`の実測値（空配列2つ）で確認済み（Pitfall 4） |
</phase_requirements>

## Summary

このフェーズが未確定として名指しした4項目は、いずれも**このセッション内で実機（隔離fcitx5環境）または `nix store` 上のヘッダファイルを直接読んで検証済み**である。要点は次の3つ。

第一に、`fcitx5-sekka/src/sekkaconfig.h` の `SekkaConfig`（`Option<std::string>` の辞書パス、`Option<KeyList>` のトリガーキー）は型としてすでに configtool 向けの標準的な形をしており、**追加の `Option` 型やアノテーションは不要**。欠けているのは `SekkaEngine::getConfig()`/`setConfig()` の override（`AddonInstance` の既定実装は `nullptr` を返すだけ）と、`sekka.conf.in`（InputMethod）への `Configurable=True` の1行だけである。これは実機プローブで**現在の失敗モードそのもの**として確認できた：`GetConfig("fcitx://config/addon/sekka")` は `org.freedesktop.DBus.Error.Failed: "Failed to get addon config."` を返し、`GetConfig("fcitx://config/im/sekka")` は `org.freedesktop.DBus.Error.InvalidArgs: "Configuration does not exist."` を返す。

第二に、`org.fcitx.Fcitx.Controller1` の `GetConfig`/`SetConfig` の実際のワイヤ形状を、隔離fcitx5に対する `Introspect` と、動作している `keyboard` アドオンへの実際の `GetConfig` 呼び出しで確定した（下記 Code Examples 参照）。RawConfig は D-Bus 上では **文字列オンリーの `a{sv}`**（Boolean/Integer もすべて文字列"True"/"5"として運ばれる）に落ちる。この事実は `.planning/todos` 化するべき重要な発見で、pytest 側のアサーションは「文字列としての値」を比較する必要がある。

第三に、fcitx5-skk 5.1.10 の配布物比較（D-107①の裏取り）と `org.freedesktop.Notifications` の偽装（D-105検証用）も、それぞれ `nix store` 上の実ファイル読み取りとライブなjeepneyサーバプローブで確認済み。

**Primary recommendation:** `SekkaEngine` に `getConfig()`/`setConfig()`（`reloadConfig()`に合流）を追加し、`sekka.conf.in` に `Configurable=True` を足す。C++側の `SekkaState::keyEvent` で `key.checkKeyList(engine_->config().triggerKey.value())` によりトリガー判定を行い、一致時のみ新設する `sekka_context_trigger()` を呼ぶ。E2Eは既存 `fcitx5_launcher`/jeepney を流用し、`GetConfig`/`SetConfig` は文字列比較でアサートする。

## Architectural Responsibility Map

fcitx5-sekkaはWebアプリではなくデスクトップIMEなので、GSD標準のブラウザ/API/DBティアをこのドメインへ次のように対応させる。

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 設定画面の表示・入力（`fcitx5-configtool`） | Client（GUIプロセス、fcitx5-sekkaとは別プロセス） | — | configtoolは`Controller1`の薄いDBusクライアントに過ぎず（D-106、実機確認済み）、Sekka側は関与しない |
| 設定の永続化・配布（`GetConfig`/`SetConfig`/`.conf`） | API/Backend（fcitx5コア `dbus` アドオン＝`org.fcitx.Fcitx.Controller1`） | Addon（`SekkaEngine::getConfig()`/`setConfig()`） | Controller1はRawConfigのマーシャリングとURI解決を担い、実体は各アドオンの`Configuration`に委譲する |
| キー判定・トリガー分岐（D-108） | Addon（`SekkaState::keyEvent`、C++） | Rust Core（libsekka、トリガー後の状態遷移） | fcitx5の`Key`/`KeyList`正規化はC++側にしか無く、二重実装を避けるため判定はC++に置く（D-108の根拠） |
| 候補・プリエディット表示（FR-006） | Addon（`SekkaCandidateList`/`updatePreedit()`） | Client（classicui、テーマ追従） | UIウィジェット自体はfcitx5コアの標準API任せで、Sekka側は`CandidateList`/`InputPanel`のデータだけ供給する |
| 辞書読み込み失敗の提示（FR-009/D-105） | Addon（`SekkaEngine::openDictionaries()`） | 外部サービス（`notifications`アドオン＝`org.freedesktop.Notifications`） | 検知はSekka内、提示は別アドオンへの任意依存（`FCITX_ADDON_DEPENDENCY_LOADER`） |
| 起動時間（SC-006） | Addon（`OnDemand=True`によりfcitx5本体の起動パスから除外） | fcitx5コア（`org.fcitx.Fcitx5`名の取得タイミング） | 「起動」はfcitx5コア、「初回アクティベート」はSekkaアドオン自身の責任と切り分ける（D-118） |
| 辞書ファイル（マスター・ユーザー） | Database/Storage（ファイルシステム、mmap／sled） | — | Phase 2〜4で確定済み。本フェーズはパスの**設定経路**だけを扱う |

## Standard Stack

このフェーズは新規パッケージを導入しない。既存スタック（fcitx5 5.1.16/5.1.19、jeepney 0.9.0、pytest）をそのまま使う。

### Core（既存、追加インストール不要）

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fcitx5（Core/Config） | 5.1.16（devShell実測。CONTEXT.mdが指す`nix store`ヘッダは5.1.19系だが、`getConfig`/`setConfig`/`Configurable=True`の該当行は両バージョンで同一内容・同一行番号だったことをこのセッションで直接確認済み） | 設定フレームワーク（`Configuration`/`Option<>`）、`Controller1` D-Bus API | プロジェクトの前提技術（`.planning/PROJECT.md`） |
| jeepney | 0.9.0（`nix develop`内で実測） | 隔離D-BusのクライアントかつFR-009検証用フェイクdaemonのサーバ側実装 | Phase 2でPackage Legitimacy Gate通過済み（`STATE.md`「jeepney/pytest の Package Legitimacy Gate をユーザー承認で通過」） |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| jeepneyでの手動サーバ実装（`RequestName`+`receive()`+`new_method_return`） | `dbus-python`や`python-dbus-next`の高レベルサービスAPI | 既存依存を増やす。jeepneyの低レベルAPIだけで`org.freedesktop.Notifications`名を取得し`Notify`呼び出しを捕まえられることを本セッションで実証済み（下記Code Examples）ため、追加ライブラリは不要 |

**Installation:** 不要（既存の`flake.nix`devShellのみ）。

**Version verification:**
```
$ nix develop --command fcitx5 --version   # devShell解決版
fcitx5: 5.1.16
$ python3 -c "import jeepney; print(jeepney.__version__)"
0.9.0
```

## Package Legitimacy Audit

このフェーズは外部パッケージを新規導入しない。jeepney/pytestはPhase 2でPackage Legitimacy Gateを通過済み（`.planning/STATE.md`「[Phase 02]: jeepney/pytest の Package Legitimacy Gate をユーザー承認で通過」）。**新規追加なし。**

## Architecture Patterns

### System Architecture Diagram

```
[fcitx5-configtool GUI]                          [pytest E2E (jeepney)]
        |                                                  |
        | D-Bus method call                                | D-Bus method call
        v                                                  v
  org.fcitx.Fcitx5  /controller  org.fcitx.Fcitx.Controller1
        GetConfig(uri) -> (v value, a(sa(sssva{sv})) desc)
        SetConfig(uri, v value)
        ReloadAddonConfig(addonName)
        AvailableInputMethods() -> a(ssssssb)   [最後のbがConfigurable]
        GetAddonsV2() -> a(sssibbbasas)
        |
        | URIを "fcitx://config/addon/<name>" / "fcitx://config/im/<name>" で解決
        v
  [AddonManager] --(Configurable=True 必須)--> SekkaEngine（InputMethodEngineV2）
        |                                          |
        | getConfigForInputMethod(entry)           | getConfig() / setConfig()
        | ※既定実装はgetConfig()/setConfig()へ委譲    | override (D-104, 本フェーズで新設)
        v                                          v
                                          SekkaConfig config_
                                     (DictionaryPath / UserDictionaryPath / TriggerKey)
                                                    |
                                setConfig() 内で config_.load() -> safeSaveAsIni()
                                -> reloadConfig() -> readAsIni() + reloadDictionaries()
                                                    |
                    +-------------------------------+-------------------------------+
                    v                                                               v
      openDictionaries() (mmap, 02.1-REVIEW CR-01ガード)                 SekkaState::keyEvent
                    |                                                               |
        SEKKA_DICT_ERROR_*（3種別、既存）                          key.checkKeyList(triggerKey) 判定 (D-108, 新設)
                    |                                                    /                \
                    v                                          一致: sekka_context_trigger()   不一致: 既存process_key_event
      [notifications アドオン] <--- FCITX_ADDON_DEPENDENCY_LOADER (D-105, 任意依存)
        org.freedesktop.Notifications.Notify(...)                                    |
                                                                                        v
                                                                          SekkaCandidateList / updatePreedit()
                                                                          -> InputContext1 のシグナル
                                                                          （UpdateFormattedPreedit / UpdateClientSideUI）
                                                                          -> classicui（実Wayland、テーマ追従、目視UAT）
```

### Recommended Project Structure

新規ファイルは不要。既存ファイルの拡張のみ（後述の実装対象ファイル一覧を参照）。

### Pattern 1: `getConfig()`/`setConfig()` を `reloadConfig()` に合流させる（D-104）

**What:** `AddonInstance::getConfig()`/`setConfig()` をoverrideし、`setConfig()`は`config_.load()`でRawConfigを取り込んだ後、既存の`reloadConfig()`相当の処理（ファイルへの保存＋`reloadDictionaries()`）へ合流させる。
**When to use:** 設定項目が単一（アドオン設定1本）で、入力メソッド別設定を持たない場合（D-104が「入力メソッドが1つしかないため作らない」と明記）。
**Example:**
```cpp
// Source: fcitx5 5.1.16/5.1.19 include/Fcitx5/Core/fcitx/addoninstance.h:88,91
//   (このセッションで両バージョンとも同一行番号・同一内容を確認)
//   virtual const Configuration *getConfig() const { return nullptr; }
//   virtual void setConfig(const RawConfig & /*unused*/) {}
// sekka.h への追加（override宣言）
const Configuration *getConfig() const override { return &config_; }
void setConfig(const RawConfig &config) override {
    config_.load(config, true);
    safeSaveAsIni(config_, "conf/sekka.conf");
    reloadConfig();
}
```
`reloadConfig()`は既存実装（`sekka.cpp:237-240`、`readAsIni(config_, "conf/sekka.conf"); reloadDictionaries();`）をそのまま再利用できる。辞書パス変更の「再起動なしの反映」はこの経路で**配線済み**（CONTEXT.md Reusable Assets）。

### Pattern 2: `InputMethodEntry` の `Configurable=True` は getConfigForInputMethod の委譲を有効化するだけのフラグ

**What:** `sekka.conf.in`（`[InputMethod]`セクション）に`Configurable=True`を追加する。
**When to use:** 入力メソッド一覧（`AvailableInputMethods`）やconfigtoolの歯車アイコンから設定を開けるようにしたい場合に必須。
**Example:**
```cpp
// Source: fcitx5 5.1.16 include/Fcitx5/Core/fcitx/inputmethodengine.h:118-129
//   （このセッションで実ファイルを読んで確認。5.1.19でも同一）
/**
 * Return the configuration for this input method entry.
 * The entry need to have Configurable=True
 * By default it will return the addon's config.
 */
virtual const Configuration *
getConfigForInputMethod(const InputMethodEntry &entry) const {
    FCITX_UNUSED(entry);
    return getConfig();
}
```
`fcitx5-skk-5.1.10`の配布物は両方の`.conf`（`share/fcitx5/addon/skk.conf`と`share/fcitx5/inputmethod/skk.conf`）に`Configurable=True`を持つ（下記Sources参照、`nix store`上の実ファイルをこのセッションで直接読んで確認）。D-107①が「両方に必要」と述べているのはこの事実と一致する。

### Pattern 3: トリガーキー判定はC++側で`Key::checkKeyList`

**What:** `SekkaState::keyEvent`で、libsekkaへ渡す前に`key.checkKeyList(engine_->config().triggerKey.value())`でトリガー一致を判定する。
**When to use:** D-108の対象（トリガーキーが`KeyList`＝複数キー割り当てをサポートする必要がある場合）。
**Example:**
```cpp
// Source: fcitx5 5.1.19 include/Fcitx5/Utils/fcitx-utils/key.h:220-224
//   (このセッションで実ファイルを読んで確認)
/// Check the current key against a key list.
template <typename Container>
bool checkKeyList(const Container &c) const {
    return std::find_if(c.begin(), c.end(), [this](const Key &toCheck) {
               return check(toCheck);
           }) != c.end();
}
```
呼び出し側（`sekka.cpp`、`SekkaState::keyEvent`の既存`keysym`/`modifiers`計算の直後に挿入する想定）:
```cpp
int consumed;
if (key.checkKeyList(engine_->config().triggerKey.value())) {
    consumed = sekka_context_trigger(ctx_);  // D-110 新設のC ABI
} else {
    consumed = sekka_context_process_key_event(ctx_, keysym, modifiers, 0);
}
```
既存の`sekka_context_process_key_event`のシグネチャは変えない（D-110の要件）。

### Anti-Patterns to Avoid

- **RawConfigの値をbool/intとして直接パースする（jeepney側）**: 下記Pitfall 1参照。fcitx5のRawConfig値は**すべて文字列**として`a{sv}`の`v`内に入る。`Boolean`型オプションの値も`"True"`/`"False"`という文字列で届く。
- **`sekka_context_set_trigger_key()`を配線して使う**: D-110がこのスタブを**削除**すると決めている。既存no-opスタブへの実装を試みるのは決定と矛盾する。
- **入力メソッド別設定（`getConfigForInputMethod`の独自override）を作る**: D-104が明示的に不要と判断（入力メソッドが1つしかない）。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| configtoolとの同一経路での設定変更テスト | GUIオートメーション（xdotool等でconfigtoolを操作） | `org.fcitx.Fcitx.Controller1`への直接jeepney呼び出し | configtoolは`Controller1`の薄いクライアントであることを実機Introspectで確認済み（D-106） |
| 通知の送達確認 | 実際の通知デーモン（`libnotifications.so`の相手側）をインストール | `org.freedesktop.Notifications`をjeepneyで自ら`RequestName`して名乗るフェイクデーモン | このセッションで動作実証済み（下記Code Examples）。隔離バスにはservicedirが無く実デーモンは存在しない |
| RawConfigのDBusシリアライズ形式の推測 | 独自に「boolはb、intはi」と決めてassertを書く | 実機`GetConfig`の生の戻り値をそのまま文字列比較する | 実測でBoolean/Integer/List|Keyがすべて`"s"`型のvariantとして運ばれることを確認済み（下記Pitfall 1） |
| 起動遅延の絶対値基準 | 「200ms以下」のような固定閾値 | sekka有効/無効の**差**（D-119） | マシン依存のノイズを避けるための既定方針 |

**Key insight:** fcitx5の設定・D-Bus層は歴史的事情（RawConfigは元々iniファイルの値をそのまま持つ文字列ベースの木構造）により、DBus上でも型情報を保持したまま値は文字列で運ぶ。この非直感的な事実を知らずにテストを書くと、`isinstance(value, bool)`のようなアサートで静かに失敗する。

## Common Pitfalls

### Pitfall 1: RawConfigのDBusワイヤ形状は「型ごとの箱」ではなく「文字列＋型タグ」
**What goes wrong:** `GetConfig`の戻り値をPythonで受け取り、`Boolean`型のオプションを`bool`だと想定してassertすると失敗する。
**Why it happens:** fcitx5の`RawConfig`はもともとINIファイルの値をそのまま持つ木構造で、DBusへのマーシャリングも「文字列を`s`型のvariantで包む」方式を保っている。実機`GetConfig("fcitx://config/addon/keyboard")`の戻り値（このセッションで実測）:
```
value: ('a{sv}', {'PageSize': ('s', '5'), 'EnableEmoji': ('s', 'True'), ...,
                   'PrevCandidate': ('a{sv}', {'0': ('s', 'Shift+Tab')}), ...})
desc:  [('KeyboardEngineConfig', [
           ('PageSize', 'Integer', 'ページサイズ', ('s', '5'), {'IntMin': ('s','3'), 'IntMax': ('s','10')}),
           ('PrevCandidate', 'List|Key', '前の候補', ('a{sv}', {'0': ('s', 'Shift+Tab')}), {...}),
           ('EnableEmoji', 'Boolean', '絵文字のヒントを有効にする', ('s', 'True'), {}),
           ('Choose Modifier', 'Enum', ..., {'EnumI18n': (...), 'Enum': (...)}),
           ...])]
```
`KeyList`（`triggerKey`相当）は`a{sv}`のネストされた辞書で、キーは**文字列化されたインデックス**（`'0'`, `'1'`, ...）、値は`Key::toString()`相当の文字列（例`"Shift+Tab"`、`"Control+Alt+H"`）。
**How to avoid:** jeepney側で`GetConfig`の戻り値を検証するときは、期待値も文字列（`'True'`/`'5'`/`'Control+j'`）で書く。`SekkaConfig`の各`Option<T>`について期待される`typeString()`は、`fcitx-config/optiontypename.h`（このセッションで実読み）から`std::string` → `"String"`、`fcitx::KeyList`（`std::vector<Key>`） → `"List|Key"`、`int` → `"Integer"`。
**Warning signs:** pytestのassertで`AssertionError: ('s', 'True') != True`のような型ミスマッチが出る。

### Pitfall 2: `Configurable=True`が無いと`GetConfig`は「addon not found」ではなく別の2種類のエラーを返す
**What goes wrong:** 実装前の現状で`GetConfig`を叩くと、addon URIとim URIで**異なる**エラーが返る。これを「単に失敗する」と一括りにテストすると、D-104とD-107①のどちらが未実装かを切り分けられない。
**Why it happens:** 実機プローブ（このセッション、隔離fcitx5・fcitx5 5.1.16）で確認した現状の挙動:
- `GetConfig("fcitx://config/addon/sekka")` → `org.freedesktop.DBus.Error.Failed: ('Failed to get addon config.',)` — `SekkaAddonInstance::getConfig()`が（override無しの既定実装で）`nullptr`を返すため、DBus層が「取得失敗」として扱う。
- `GetConfig("fcitx://config/im/sekka")` → `org.freedesktop.DBus.Error.InvalidArgs: ('Configuration does not exist.',)` — `sekka.conf.in`に`Configurable=True`が無いため、URI解決自体が「そのIMには設定が存在しない」と判定される。
- 対照実験: `GetConfig("fcitx://config/addon/keyboard")`（`Configurable=True`済みの既存アドオン）は正常に値を返す（上記Pitfall 1参照）。
**How to avoid:** D-104（addon側override）とD-107①（`sekka.conf.in`への`Configurable=True`追加）を**両方**実装後、`fcitx://config/addon/sekka`と`fcitx://config/im/sekka`の両URIが成功することを別々にアサートする。片方だけの修正では他方のエラーメッセージが残り、検知漏れになる。
**Warning signs:** `GetConfig`のエラーメッセージ文字列を見ずに「例外が飛んだ＝未実装」としか記録しないと、この切り分けができない。

### Pitfall 3: `AvailableInputMethods`の末尾boolはConfigurable、しかし現状は`False`
**What goes wrong:** SC1（入力メソッド一覧への表示）を「一覧に`sekka`が出るか」だけで判定すると、D-104が未実装でも常にpassしてしまう。
**Why it happens:** `AvailableInputMethods() -> a(ssssssb)`の実測値（このセッション、隔離fcitx5）:
```
('sekka', 'Sekka', '', 'fcitx-sekka', '石', 'ja', False)
```
最後の`False`が現状の`Configurable`状態。一覧への出現自体はD-104/D-107①の実装前から成立している（`sekka.conf.in`の`[InputMethod]`セクションが存在する限り）ため、この項目だけでSC1を確認するのは不十分。
**How to avoid:** D-106が既に指示する通り、SC1の合否判定は`AvailableInputMethods`の**7番目の要素（bool）**が`True`になることも含める。
**Warning signs:** テストが「タプルの長さ」や「name一致」だけをチェックしていて、`tuple[6]`（0-indexで6番目、Configurable）を見ていない。

### Pitfall 4: `GetAddonsV2`の依存配列は現状空、D-107②の効果はここで見える
**What goes wrong:** `[Addon/Dependencies]`追加の効果を`sekka-addon.conf.in.in`のテキスト差分だけで確認し、実際に読み込まれるかを見ないと、CMakeの`configure_file`変換ミス（D-107③が指摘する`dictionary_list.in`と同種の事故）を見逃す。
**Why it happens:** 実測（このセッション、隔離fcitx5、修正前）:
```
GetAddonsV2 の sekka 行: ('sekka', 'Sekka', '', 0, True, True, True, [], [])
```
末尾2つの`as`（文字列配列）が両方とも空。`[Addon/Dependencies]`が無いことと一致する。
**How to avoid:** D-107②実装後、この行の末尾配列のいずれかに`'core'`相当の文字列が現れることを同じ経路（`GetAddonsV2`）で確認する。テキストファイルの差分確認だけでなく、実際にfcitx5が読み込んだ結果を見る。
**Warning signs:** `.conf.in.in`の二重拡張子ファイルはCMakeの`configure_file`を2段階通す設計であり、片方の変換ステップが漏れると値が展開されないまま設置される（D-107③の`dictionary_list.in`未置換問題と同じ失敗パターン）。

### Pitfall 5: 偽の通知デーモンへの`send_and_get_reply`は他のバス活動と競合しうる
**What goes wrong:** `RequestName`直後にクライアント側で`conn.receive()`を1回呼ぶだけだと、`Notify`への`method_return`より先に別の signal（`NameAcquired`等）を受け取ってしまう。
**Why it happens:** 実機確認（このセッション）で、`new_method_return`で手動構築した応答をクライアントが`receive()`すると、`MessageType.signal`（`(':1.1',)`という別のメッセージ）を先に受け取った。
**How to avoid:** `e2e/dbus_helpers.py`が既に確立している`conn.filter(match_rule)` + `recv_until_filtered`のパターン（Pitfall 4、`02-RESEARCH.md`由来）をここにも適用する。`send_and_get_reply`のように`reply_serial`一致で待つラッパーを自作するか、同じヘルパーを再利用する。
**Warning signs:** テストがまれに（他のバス活動のタイミング次第で）flakyになる。

## Code Examples

すべて `fcitx5 5.1.16`（`nix develop`のdevShellが解決するバージョン。CONTEXT.mdが指す`nix store`パスは5.1.19系だが、該当箇所はこのセッションで両バージョンとも同一内容・同一行番号であることを直接確認済み）を対象に、隔離fcitx5環境への実際のjeepney呼び出しで検証した。

### `Introspect`で確認した`Controller1`のメソッド一覧（実測）

```xml
<!-- Source: このセッションで隔離fcitx5に対し実行した
     conn.send_and_get_reply(new_method_call(
         DBusAddress("/controller", bus_name="org.fcitx.Fcitx5",
                     interface="org.freedesktop.DBus.Introspectable"),
         "Introspect")) の生の戻り値（抜粋） -->
<method name="GetConfig">
 <arg type="s" direction="in"/>
 <arg type="v" direction="out"/>
 <arg type="a(sa(sssva{sv}))" direction="out"/>
</method>
<method name="SetConfig">
 <arg type="s" direction="in"/>
 <arg type="v" direction="in"/>
</method>
<method name="AvailableInputMethods">
 <arg type="a(ssssssb)" direction="out"/>
</method>
<method name="GetAddonsV2">
 <arg type="a(sssibbbasas)" direction="out"/>
</method>
<method name="ReloadAddonConfig">
 <arg type="s" direction="in"/>
</method>
```

### `GetConfig`の実際の呼び出しとエラー（実測、jeepney 0.9.0）

```python
# Source: このセッションでe2e/conftest.pyのfcitx5_launcherフィクスチャを
# 再利用し、実際に隔離fcitx5へ対して実行したコード（一時プローブ、
# 05-RESEARCH.md作成後に削除済み）
from jeepney import DBusAddress, new_method_call
from jeepney.io.blocking import open_dbus_connection
from jeepney.wrappers import unwrap_msg

controller = DBusAddress(
    "/controller", bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.Controller1",
)
conn = open_dbus_connection(bus=isolated_env["DBUS_SESSION_BUS_ADDRESS"])
reply = conn.send_and_get_reply(
    new_method_call(controller, "GetConfig", "s", ("fcitx://config/addon/sekka",)),
    timeout=5,
)
unwrap_msg(reply)
# => jeepney.wrappers.DBusErrorResponse:
#    [org.freedesktop.DBus.Error.Failed] ('Failed to get addon config.',)
# （D-104未実装の現状。getConfig()override追加後はこのエラーが消えるはず）

reply = conn.send_and_get_reply(
    new_method_call(controller, "GetConfig", "s", ("fcitx://config/im/sekka",)),
    timeout=5,
)
unwrap_msg(reply)
# => jeepney.wrappers.DBusErrorResponse:
#    [org.freedesktop.DBus.Error.InvalidArgs] ('Configuration does not exist.',)
# （D-107①未実装の現状。sekka.conf.inにConfigurable=True追加後は消えるはず）
```

### 正常系の参考例（`keyboard`アドオン、`Configurable=True`実装済み）

```python
# 実測（このセッション）。sekkaがD-104/D-107①実装後に返すべき形の参考例
reply = conn.send_and_get_reply(
    new_method_call(controller, "GetConfig", "s", ("fcitx://config/addon/keyboard",)),
    timeout=5,
)
value, desc = unwrap_msg(reply)
# value = ('a{sv}', {'PageSize': ('s', '5'), 'EnableEmoji': ('s', 'True'),
#                     'PrevCandidate': ('a{sv}', {'0': ('s', 'Shift+Tab')}), ...})
# desc  = [('KeyboardEngineConfig', [
#            ('PageSize', 'Integer', 'ページサイズ', ('s', '5'),
#             {'IntMin': ('s', '3'), 'IntMax': ('s', '10')}),
#            ('PrevCandidate', 'List|Key', '前の候補', ('a{sv}', {'0': ('s', 'Shift+Tab')}),
#             {'ListConstrain': ('a{sv}', {'AllowModifierLess': ('s', 'True')})}),
#            ...])]
```
`SekkaConfig`の4フィールドについて予想される`desc`の`TypeString`（`fcitx-config/optiontypename.h`から導出、実際の値は実装後に実機で確認すること）:
- `DictionaryPath` (`Option<std::string>`) → `"String"`
- `UserDictionaryPath` (`Option<std::string>`) → `"String"`
- `TriggerKey` (`Option<KeyList>` = `Option<std::vector<Key>>`) → `"List|Key"`

### `SetConfig`の呼び出し形状（Introspectで確認したシグネチャ）

```python
# シグネチャ "s"（uri, in), "v"（value, in) — 戻り値なし
new_method_call(
    controller, "SetConfig", "sv",
    ("fcitx://config/addon/sekka", ("a{sv}", {
        "DictionaryPath": ("s", "/path/to/new-dict.db"),
        "TriggerKey": ("a{sv}", {"0": ("s", "Control+space")}),
    })),
)
# 反映確認は ReloadAddonConfig("sekka") を叩くか、SetConfig自体が
# setConfig()経由でreloadConfig()を呼ぶため、直後に新しいトリガーキーで
# 変換できるかをProcessKeyEventで確認する（D-106の「変換挙動が変わる」粒度）
```

### `org.freedesktop.Notifications`の偽装（D-105検証、実測・動作確認済み）

```python
# Source: このセッションで実際に動作させたコード（一時プローブ、削除済み）
# クライアント側（Sekka本体役、実際はfcitx5のlibnotifications.soが呼ぶ）と
# サーバ側（テストのフェイクデーモン役）を同じ隔離バスに繋ぐ
from jeepney import new_method_call, new_method_return, MessageType
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import open_dbus_connection, Proxy

server_conn = open_dbus_connection(bus=address)
res = Proxy(message_bus, server_conn, timeout=3).RequestName(
    "org.freedesktop.Notifications"
)
# => (1,)  # 1 = 名前を奪取できた（隔離バスには他に名乗る者がいない）

# --- Sekka側（fcitx5プロセス）が Notify を呼んだとする ---
# 実際のシグネチャは freedesktop.org Notifications仕様どおり "susssasa{sv}i"
# (app_name, replaces_id, app_icon, summary, body, actions, hints, expire_timeout)

msg = server_conn.receive(timeout=5)
assert msg.header.message_type == MessageType.method_call
assert msg.header.fields[3] == "Notify"  # HeaderFields.member
print(msg.body)
# => ('sekka', 0, 'dialog-error', '辞書エラー', 'マスター辞書が見つかりません', [], {}, -1)
#    実測でこの通りの引数が届くことを確認済み（テスト側で組み立てた呼び出しの実測、
#    Sekka本体からの実際の呼び出しはD-105実装後に同じ形で届くはず）

reply = new_method_return(msg, "u", (42,))  # Notify応答は32bit通知ID
server_conn.send_message(reply)
# 注意（Pitfall 5）: クライアント側で応答を受け取るときは、他のバス活動と
# 混ざらないよう conn.filter() + recv_until_filtered を使うこと
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| `sekka_context_set_trigger_key(keysym, modifiers)` （no-opスタブ、単一キー） | `sekka_context_trigger()`（引数なし、判定はC++側の`KeyList`） | 本フェーズ（D-108/D-110） | 複数キー割り当て（`KeyList`）に対応でき、fcitx5本体のキー正規化を再利用できる |
| `FuzzyThreshold`をUIから変更可能にする案 | UIから削除し固定0.94（D-112） | 本フェーズ | 本家Sekka（`defconst`、customize対象外）との整合を取る |
| 候補ラベル`1. `〜`0. ` | 非数字ラベルまたは空ラベル（D-115） | 本フェーズ | 存在しない番号選択操作をUIが示唆しない |

**Deprecated/outdated:**
- `sekka_context_set_trigger_key()` / `sekka_context_set_fuzzy_threshold()`: D-110/D-112でともに削除対象。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `GetAddonsV2`の`a(sssibbbasas)`のうち3つの`bool`の正確な意味（enabled/configurable/onDemand等の割り当て順）は、公式ヘッダやIntrospect XMLに引数名が付いていないため未確定。本ドキュメントは実測タプル`('sekka', 'Sekka', '', 0, True, True, True, [], [])`をそのまま提示するに留め、各フィールド名への対応付けはしていない | Common Pitfalls Pitfall 4 | プランがこのタプルの特定インデックスをD-107②の合否条件にする場合、意図した意味と異なるフィールドを見てしまう可能性がある。実装後に`keyboard`（Dependenciesを持つアドオン）など既知の比較対象で該当インデックスの意味を再確認すべき |
| A2 | `SetConfig`実行後に`reloadConfig()`が呼ばれ、かつ`ReloadAddonConfig`を明示的に呼ばなくても設定が反映されるという想定（D-104のPattern 1のコード例） | Architecture Patterns Pattern 1 / Code Examples | `setConfig()`実装後に実機で「SetConfig単体で足りるか、ReloadAddonConfigも要るか」を確認する必要がある。既存`AddonInstance`のドキュメントには明記が無く、`Controller1.SetConfig`実装（`dbusmodule.cpp`、ソース非公開のバイナリ配布）の内部動作は未確認 |
| A3 | fcitx5-skk 5.1.10のソースコード（`getConfig()`/`setConfig()`の実装方法）は、このマシンにバイナリ配布物としてしか存在せず、C++実装そのものは確認できていない。配布メタデータ（`.conf`ファイル）のみ実ファイルで確認した | Pattern 2 / Sources | fcitx5-skkの実装詳細（例えば`getConfigForInputMethod`を独自overrideしているか）が本フェーズの設計と食い違う可能性は低いが、完全には排除できない |
| A4 | devShellが解決するfcitx5は5.1.16だが、CONTEXT.mdの`## Canonical References`は5.1.19の`nix store`パスを指す。このセッションでは両バージョンの該当ヘッダ内容・行番号が一致することを確認したが、`Controller1`の実際のDBus実装（`libdbus.so`、バイナリ）はバージョン間で異なる可能性があり、5.1.19環境での`GetConfig`/`SetConfig`の挙動は未実測 | Standard Stack / Code Examples | 実装・テストの主戦場はdevShellが解決する5.1.16になる可能性が高い。CI/実行環境でfcitx5のバージョンが変わる場合は同じプローブを再実行して確認すべき |

## Open Questions

1. **`SetConfig`は`setConfig()`実装だけで即時反映されるか、`ReloadAddonConfig`も必要か**
   - What we know: `Controller1.SetConfig(uri, value)`は戻り値なしのメソッドとして存在する。`ReloadAddonConfig(addonName)`という別メソッドも存在する。
   - What's unclear: `SetConfig`が内部で対象アドオンの`setConfig()`を呼ぶところまでは`inputmethodengine.h`の`setConfigForInputMethod`のドキュメントから読み取れるが、fcitx5コアの`dbusmodule.cpp`実装自体はバイナリ配布のみでソースが確認できていない。
   - Recommendation: D-104実装後、実機で`SetConfig`単体を呼んだ直後に`ProcessKeyEvent`で新しいトリガーキーが効くかを確認する（プランの最初のタスクで検証すべき）。効かない場合は`ReloadAddonConfig("sekka")`を続けて呼ぶ2段階の手順をE2Eヘルパーに追加する。

2. **`GetAddonsV2`の`bbb`/`as`/`as`の正確なフィールド意味**
   - What we know: 実測タプルは`('sekka', 'Sekka', '', 0, True, True, True, [], [])`。
   - What's unclear: 3つの`bool`と2つの`as`（文字列配列）が何を表すか、公式ヘッダのコメントやIntrospect XMLには引数名がない。
   - Recommendation: D-107②実装後、`[Addon/Dependencies] 0=core:5.1.13`を追加した状態で再度`GetAddonsV2`を叩き、どちらの`as`配列に値が現れるかを実測して初めて意味を確定する（Assumptions A1と同じ）。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| fcitx5（devShell解決） | 全体 | ✓ | 5.1.16 | — |
| fcitx5（`nix store`直リンク、CONTEXT.md指定） | ヘッダ直読による検証 | ✓ | 5.1.19 | devShellの5.1.16でE2Eを実行（両者のAPI該当箇所は一致確認済み） |
| jeepney | jeepney経由のD-Bus検証全般 | ✓ | 0.9.0 | — |
| dbus-daemon | 隔離バス | ✓ | 1.16.2 | — |
| fcitx5-skk-5.1.10（`nix store`） | D-107①の比較基準 | ✓（バイナリ配布のみ、ソース非公開） | 5.1.10 | 配布メタデータ（`.conf`）比較のみで足りる（D-107の要求範囲） |
| fcitx5-configtool | 実GUIでの目視UAT（D-117） | ✓（`nix store`に5.1.11/5.1.13が存在） | 5.1.11/5.1.13 | 自動化側はjeepneyで`Controller1`を直接叩き、GUI起動はD-117の目視UAT 1回に限定 |

**Missing dependencies with no fallback:** なし。

**Missing dependencies with fallback:**
- fcitx5 5.1.19の実バイナリでの動作確認（devShellは5.1.16を解決するため）。ヘッダ内容の一致確認で代替。

## Validation Architecture

`.planning/config.json`に`workflow.nyquist_validation`キーは存在しない（absent = enabled）ため、本節を含める。

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2（e2e/）+ cargo test（libsekka）+ ctest（fcitx5-sekka/build） |
| Config file | `e2e/pytest.ini`、`.planning/config.json`の`workflow.test_command` |
| Quick run command | `cd e2e && pytest -k "config or trigger or notif" -v` |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FR-004 | `GetConfig`/`SetConfig`で辞書パスを変更でき、再起動なしに反映 | e2e | `pytest e2e/test_config_dictionary_path.py -v` | ❌ Wave 0（新設） |
| FR-006 | `InputContext1`シグナル（`UpdateFormattedPreedit`/`UpdateClientSideUI`）でプリエディット・候補が標準API経由で更新される | e2e（自動側）+ manual-only（目視UAT、D-117） | `pytest e2e/test_candidate_ui.py -v` | ❌ Wave 0（新設、既存`dbus_helpers.py`のシグナル待受を再利用） |
| FR-007 | `SetConfig`でトリガーキー変更 → 新キーで変換・旧Ctrl-Jで変換しない | e2e | `pytest e2e/test_config_trigger_key.py -v` | ❌ Wave 0（新設） |
| FR-008 | `AvailableInputMethods`の`sekka`行のConfigurableが`True`、`GetAddonsV2`の依存配列にcoreが現れる | e2e | `pytest e2e/test_addon_registration.py -v` | ❌ Wave 0（新設） |
| FR-009 | 辞書ロード失敗時に`org.freedesktop.Notifications.Notify`が呼ばれる | e2e（フェイクdaemon） | `pytest e2e/test_dict_error_notification.py -v` | ❌ Wave 0（新設。フェイクdaemonのfixtureは本RESEARCH.mdのCode Examplesパターンを流用） |
| SC-006 | sekka有効/無効での起動時間差、初回アクティベート時間 | e2e（記録＋差分アサート） | `pytest e2e/test_startup_timing.py -v` | ❌ Wave 0（新設。`_wait_for_fcitx5_name`到達までの時間を2条件で比較） |
| D-115/D-116 | 候補ラベル非数字化・クリック確定`select()`実装 | unit（ctest） + e2e | `ctest --test-dir fcitx5-sekka/build -R SekkaCandidateList` | ❌ Wave 0（新設ctestケース） |

### Sampling Rate

- **Per task commit:** `pytest -k "config or trigger"`（数秒〜十数秒で完結する範囲）
- **Per wave merge:** フルスイート（`cargo test && ctest && pytest`）
- **Phase gate:** フルスイートが緑であることを`/gsd-verify-work`前に確認

### Wave 0 Gaps

- [ ] `e2e/test_config_dictionary_path.py` — FR-004（`GetConfig`/`SetConfig`の往復、辞書パス変更の反映確認）
- [ ] `e2e/test_config_trigger_key.py` — FR-007（トリガーキー変更、D-109の次候補キー追従含む）
- [ ] `e2e/test_addon_registration.py` — FR-008（`AvailableInputMethods`/`GetAddonsV2`のConfigurable/Dependencies確認）
- [ ] `e2e/test_dict_error_notification.py` — FR-009（フェイクNotificationsデーモン、D-105）
- [ ] `e2e/test_startup_timing.py` — SC-006（D-118/D-119、sekka有効無効の起動時間差）
- [ ] `e2e/test_candidate_ui.py` — FR-006自動側（`InputContext1`シグナルでのプリエディット・候補確認）
- [ ] `fcitx5-sekka/test/`配下への`SekkaCandidateList::select()`単体テスト新設（D-116）
- [ ] Framework install: 不要（既存devShellのjeepney/pytest/ctestで足りる）

## Security Domain

`security_enforcement`のデフォルト（absent = enabled）に従い本節を含める。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | ローカルIMEプロセス間IPC。D-BusセッションバスのUID分離に依存（fcitx5本体の既存モデル） |
| V3 Session Management | no | 該当なし |
| V4 Access Control | yes（限定的） | `openDictionaries()`の`access(W_OK)`ガード（02.1-REVIEW CR-01、既存）。設定UIから任意パスを指定できるため、書き込み可能パスの拒否は本フェーズでも**振る舞いを変えない**（D-105が明記） |
| V5 Input Validation | yes | `SetConfig`経由で受け取る`DictionaryPath`/`UserDictionaryPath`/`TriggerKey`はfcitx5の`Option<T>`の`Constrain`機構（`IntConstrain`/`KeyConstrain`等）で型検証される。パス文字列自体の妥当性（存在確認・パーミッション確認）は既存`openDictionaries()`が担う |
| V6 Cryptography | no | 該当なし |

### Known Threat Patterns for fcitx5設定API

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 書き込み可能な辞書パスをmmapし、実行中に他プロセス（同一UID）が書き換えてSIGBUSを誘発 | Denial of Service | `access(W_OK)`拒否（既存、02.1-REVIEW CR-01。**本フェーズは振る舞いを変えず通知のみ追加**、D-105） |
| 通知文面にユーザーの入力履歴（読み・語・候補）が漏れる | Information Disclosure | 既存の規律「ログにユーザーの入力を載せない」（`sekka.cpp:262-264`等のコメント）を通知文面にも適用（D-105実装時の指針） |
| `SetConfig`で任意のトリガーキー（通常文字キーを含む）を設定できることの悪用余地 | — | D-111が明示的に「弾かない」と決定済み（fcitx5の他IMEと同じ振る舞いのため、悪用というより仕様） |

## Sources

### Primary（HIGH confidence — このセッションで実機・実ファイルを直接検証）

- 隔離fcitx5環境（fcitx5 5.1.16、`nix develop`のdevShellが解決）への実際のjeepney呼び出し（`Introspect`/`GetConfig`/`AvailableInputMethods`/`GetAddonsV2`、`e2e/conftest.py`の`fcitx5_launcher`フィクスチャを再利用した一時プローブ、検証後に削除） — 上記Code Examples/Pitfallsの実測値すべての一次ソース
- `org.freedesktop.Notifications`のjeepneyによる偽装（`RequestName`→`receive()`→`new_method_return`）の動作実証（このセッション）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Core/fcitx/inputmethodengine.h`（120-143行、`getConfigForInputMethod`/`setConfigForInputMethod`、"The entry need to have Configurable=True"）
- `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/Core/fcitx/inputmethodengine.h`（同一内容・同一行番号をこのセッションで確認）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Core/fcitx/addoninstance.h`（88行`getConfig`、91行`setConfig`の既定実装）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Utils/fcitx-utils/key.h`（220-224行、`Key::checkKeyList`）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Config/fcitx-config/option.h`（29-52行`ExternalOption`、199-275行`IntConstrain`/`KeyConstrain`、329行`Option`）
- `/nix/store/kmmbzc2kkjy563lnilhpvy0cgmpj9d4p-fcitx5-5.1.19/include/Fcitx5/Config/fcitx-config/optiontypename.h`（27-56行、型名→`TypeString`対応）
- `/nix/store/jnwhxj2b077zsggi4s3szg73gbvla2r1-fcitx5-skk-5.1.10/share/fcitx5/addon/skk.conf`・`.../inputmethod/skk.conf`（このセッションで実ファイルを読み、両方に`Configurable=True`があることを確認。addon側に`[Addon/Dependencies] 0=core:5.1.13`があることも確認）
- `fcitx5-sekka/src/sekka.h`・`sekka.cpp`・`sekkaconfig.h`・`sekkacandidatelist.h`/`.cpp`・`sekka.conf.in`・`sekka-addon.conf.in.in`（リポジトリ内、このセッションで直接読了）
- `libsekka/src/capi.rs`（80-195行`handle_selecting_key`/`dispatch_input`、944-957行 設定APIスタブ2本）・`libsekka/src/fuzzy.rs`（リポジトリ内、このセッションで直接読了）

### Secondary（MEDIUM confidence）

- `.planning/phases/03-dictionary-fuzzy-search/03-06-SUMMARY.md`§「Phase 3実測値まとめ（Phase 5参照用）」— RSS内訳（合計28,628kB/file-backed 12,924kB/anonymous 15,704kB）、フル辞書遅延（ウォーム・コールド）、strace実測

### Tertiary（LOW confidence — 未検証・推定）

- `GetAddonsV2`の`bbb`/`as`/`as`各フィールドの正確な意味（Assumptions A1）
- fcitx5-skk 5.1.10のC++実装詳細（ソース非公開、配布メタデータのみ確認）

## Metadata

**Confidence breakdown:**
- 設定フレームワーク（D-104/D-107①）: HIGH — 実機プローブで現状のエラーメッセージ2種を直接観測し、修正対象のヘッダAPIも直読で確認
- D-Busワイヤ形状（GetConfig/SetConfig）: HIGH — Introspect XMLと実際の値をこのセッションで取得
- 偽通知デーモン（D-105検証手法）: HIGH — 実際にRequestName/Notify/method_returnの往復を動作させた
- 起動時間計測（SC-006）: MEDIUM — 既存フィクスチャ（`_wait_for_fcitx5_name`/`measure_ctrl_j_latency`/`_rss_breakdown`）の再利用可能性は確認したが、sekka有効/無効2条件を切り替える具体的な計測スクリプトは未作成（プラン側のタスク）
- `GetAddonsV2`のフィールド意味: LOW — 実測タプルは確定だが意味の対応付けは未確定（Assumptions A1）

**Research date:** 2026-09-26
**Valid until:** 30日（fcitx5・jeepneyともに安定版。devShellのnixpkgs pin変更でfcitx5バージョンが変わった場合は再検証すること）
