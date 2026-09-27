# Phase 6: 辞書パスのStandardPaths探索化 - Context

**Gathered:** 2026-09-26
**Status:** Ready for planning

<domain>
## Phase Boundary

マスター辞書とユーザー辞書の既定パスを fcitx5 の新 `StandardPaths` API で解決する。
`DictionaryPath` 未指定時は `StandardPaths::locate` 系（PkgData, `sekka/master-dict.db`）で探索し、
`UserDictionaryPath` 未指定時は `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` を使う。
`/usr/share` を持たない環境（NixOS 等）でも設定なしで変換できることが到達点。
明示指定の優先・v1.0 旧設定値との互換・CR-01 ガード・辞書エラー通知（D-105）・再起動なしのパス差し替えは維持する。
fcitx5 の下限を 5.1.13 に上げる。

E2E による固定と README/spec 文書の更新は Phase 7 の範囲（本フェーズでは既存テストゲートを壊さないことまで）。

</domain>

<decisions>
## Implementation Decisions

### v1.0 旧既定値の扱い（PATH-05）
- **D-121:** `DictionaryPath` の値が v1.0 の旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` と**完全一致**する場合は、空（未指定）と同じに扱い、常に StandardPaths 探索を行う。ファイルの有無では分岐しない（通常ディストロの v1.0 利用者にも PATH-03 の `XDG_DATA_HOME` 優先が効くようにするため）。明示指定のパスが存在しないときに探索へフォールバックする方式は採らない（PATH-04 に反し、打ち間違いを隠すため）。前提: fcitx5 は設定UIで保存すると既定値を含む全項目を conf に書き出すので、一度でも保存した v1.0 利用者の `sekka.conf` にはこの文字列が明示値として残っている（fcitx5 の仕様。research で `Configuration::save` の挙動を確認すること）
- **D-122:** 旧既定値の読み替えは**メモリ上の設定値だけ**を空に置き換える。`sekka.conf` への書き戻し（起動時マイグレーション）はしない。これにより設定UIには空欄（＝自動探索）が表示され、ユーザーが次に保存したとき自然に空で書かれる。表示と実際の挙動が食い違わないことが目的。読み替えは設定を読み込む全経路（起動時・`reloadConfig()`・`setConfig()`）で効くこと
- **D-123:** 旧既定値は `DictionaryPath` の新しい既定値（空文字列）とは別の定数として持つ（比較対象としてのみ使う）

### 探索と CR-01 ガードの衝突
- **D-124:** 探索は `StandardPaths::locateAll`（またはそれに相当する全候補の優先順走査）で行い、候補を優先順（`XDG_DATA_HOME` → `XDG_DATA_DIRS` → fcitx5 のインストール先）に試す。**書き込み可能（CR-01 で拒否対象）な候補は読まずに飛ばし、次の候補を試す**。飛ばした候補ごとに既存の CR-01 拒否の文面で通知する。CR-01 ガード自体は緩めない（拒否したパスは一切読まない）
- **D-125:** 書き込み可能に加え、D-64 の失敗種別（見つからない以外の「開けない（権限）」「壊れている（形式/バージョン不一致）」「その他」）で失敗した候補も**同じく飛ばして次候補を試し**、飛ばした候補ごとに既存の種別文面で通知する。使える最初の候補を読み込む。D-105 の「失敗しても入力を止めない」に沿う（例: 古いフォーマットの辞書を `XDG_DATA_HOME` に残していてもシステム辞書で変換が続く）
- **D-126:** 飛ばす・次候補へ進む挙動は**探索時だけ**。`DictionaryPath` を明示指定した場合は v1.0 と同じくそのパスだけを試し、失敗したら辞書なし（PATH-04）
- **D-127:** 全候補が見つからない／全候補が飛ばされたときは「見つからない」通知を出す（PATH-06）。通知には探した場所が含まれること（ROADMAP SC4）

### 設定UIでの空欄の見せ方
- **D-128:** `DictionaryPath` と `UserDictionaryPath` の両方に `ToolTipAnnotation` を付け、「空欄なら自動で探す／既定の場所を使う」旨を説明する。項目名（ラベル）は変えない。`po/ja.po` に訳を足す。`UserDictionaryPath` は v1.0 から既定が空で同じ説明の欠落があるため、併せて直す

### Claude's Discretion
- 「見つからない」通知本文に探した場所をどこまで載せるか（ユーザーはこの論点を選ばず Claude に委ねた）。方針: ログ（`FCITX_WARN`）には全候補パスを出し、通知本文は簡潔にする。ただし SC4「探した場所を含む」は満たすこと（例: ユーザー側の置き場所 `userDirectory(PkgData)/sekka/` を明示し、残りは件数や先頭数件に畳む等）。NixOS では `XDG_DATA_DIRS` が十数件の `/nix/store` パスになり得る点を考慮する。文面はパスと種別のみでユーザーの入力履歴を含めない（D-105）
- D-124/D-125 で1回の `openDictionaries()` 中に複数の候補を飛ばして通知するときの重複抑止（`notifyDictionaryError` はドメインごとに直近1件の (path, body) しか覚えておらず、成功時にスロットをクリアする）。`reloadDictionaries()` の繰り返しで同じ通知が積み上がらない範囲で planner が設計してよい
- 実際に読み込んだマスター辞書のパスをログ（INFO 相当）に出すかどうか
- `HOME` / `XDG_DATA_HOME` がどちらも無い等で `userDirectory(PkgData)` が空になった場合の扱い（v1.0 は `HOME` 未設定ならユーザー辞書なし）
- 探索のタイミングは `openDictionaries()` が呼ばれるとき（起動時と設定保存時の `reloadDictionaries()`）のみ。ファイル監視はしない

### 既に確定している前提（REQUIREMENTS.md / PROJECT.md 由来。本 discuss では再決定していない）
- 探索 API・探索順は PATH-01、ユーザー辞書の既定パスは USER-01〜03、新 `StandardPaths` API のみ使用・下限 5.1.13 は BUILD-01/02 が正
- 旧 `StandardPath` との両対応（`__has_include` 分岐）はしない、Nix パッケージは作らない、旧パスからのユーザー辞書自動移行はしない、CR-01 は緩めない（REQUIREMENTS.md § Out of Scope）

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 要件・スコープ
- `.planning/REQUIREMENTS.md` — PATH-01〜07 / USER-01〜03 / BUILD-01〜02 の本文と Out of Scope
- `.planning/ROADMAP.md` § Phase 6 — Success Criteria 1〜5
- `.planning/PROJECT.md` § Current Milestone / Key Decisions — CR-01（書き込み可能パス拒否）、D-64（3種別の失敗検知）、D-105（notifications 任意依存・文面にパスと種別のみ）の決定理由と参照実装（fcitx5-anthy / fcitx5-hangul / fcitx5-skk）

### 変更対象の既存コード
- `fcitx5-sekka/src/sekkaconfig.h` — `DictionaryPath` の既定値（現在 `/usr/share/fcitx5/sekka/master-dict.db`）と `UserDictionaryPath`
- `fcitx5-sekka/src/sekka.cpp` `openDictionaries()`（L411〜）— CR-01 の `access(W_OK)`、D-64 の3種別分岐、ユーザー辞書の `$HOME` 手組み立て（L494〜501）
- `fcitx5-sekka/src/sekka.cpp` `reloadDictionaries()` / `reloadConfig()` / `setConfig()`（L287〜370）— 再起動なしのパス差し替え経路（PATH-07）と D-122 の読み替えを入れる場所
- `fcitx5-sekka/src/sekka.cpp` `notifyDictionaryError()`（L393〜）— ドメイン別の重複抑止スロット（05-REVIEW CR-01）
- `fcitx5-sekka/CMakeLists.txt` L8〜13 — `find_package(Fcitx5Core 5.1.12 REQUIRED)` とその理由コメント（BUILD-02）
- `fcitx5-sekka/po/ja.po` — D-128 のツールチップ訳

### fcitx5 API（5.1.13+）
- `fcitx-utils/standardpaths.h`（例: `/nix/store/*-fcitx5-5.1.19/include/Fcitx5/Utils/fcitx-utils/standardpaths.h`）— `StandardPathsType::PkgData`、`locate` / `locateAll` / `userDirectory` / `directories`
- `fcitx-config/option.h` — `ToolTipAnnotation`、`Option::isDefault`

### 既存テスト（壊さないこと）
- `fcitx5-sekka/test/dict_error_test.cpp` — D-64 3種別の GTest
- `e2e/conftest.py` L204〜230 — E2E は `DictionaryPath` / `UserDictionaryPath` を明示指定している（明示指定経路は v1.0 と同じ挙動を保つ）
- `e2e/test_config_dictionary_path.py` / `e2e/test_dict_error_e2e.py` / `e2e/test_dict_error_notification.py` — パス差し替えと通知の既存 E2E

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `notifyDictionaryError(dedupSlot, path, body)`: CR-01 拒否・D-64 3種別の文面がそのまま使える。飛ばした候補ごとの通知（D-124/D-125）もこの経路に載せる
- `sekka_file_dict_new_with_error()` の `SekkaDictError`: 候補を試して種別を得る判定にそのまま使える
- `reloadDictionaries()`: 設定保存 → 全コンテキストの辞書参照を外す → close/open の既存経路。PATH-07 は新しい経路を足さずにここで満たせる

### Established Patterns
- 失敗しても入力を止めない（D-35 / D-105）。例外を投げず、ログ＋任意の通知
- 通知文面はパスと失敗種別のみ、入力履歴は含めない（D-105）
- ドメイン（マスター/ユーザー）ごとに独立した重複抑止スロット（05-REVIEW CR-01）
- ソースコメントは英語、長めの設計理由コメントを決定IDつきで書く

### Integration Points
- `openDictionaries()` のマスター辞書ブロックを「明示指定（D-121 の読み替え後に非空）ならそのパスだけ／空なら候補列を走査」に分ける
- ユーザー辞書の既定パス組み立てを `StandardPaths::global().userDirectory(StandardPathsType::PkgData) / "sekka/user-dict.db"` に置き換える（`XDG_DATA_HOME` 未設定なら `~/.local/share/fcitx5/sekka/user-dict.db` で v1.0 と一致する — USER-02。research で確認）
- 設定の読み込み直後（D-122）に旧既定値を空へ置き換えるフック

</code_context>

<specifics>
## Specific Ideas

- 典型シナリオ（D-125）: 古い FORMAT_VERSION の辞書を `~/.local/share/fcitx5/sekka/master-dict.db` に残したまま v1.1 に上げても、システム辞書で変換が続き、古い辞書を飛ばした旨が通知で分かる
- 典型シナリオ（D-124）: `~/.local/share/fcitx5/sekka/` に 0644 で辞書を置いた場合、CR-01 拒否の通知が出てシステム辞書で動く。0444 にすれば優先される（PATH-03）

</specifics>

<deferred>
## Deferred Ideas

- 設定UIに「今読み込んでいる辞書のパス」を表示する — 本 discuss では選ばれず、新しい表示機能になるため扱わない

</deferred>

---

*Phase: 06-standardpaths*
*Context gathered: 2026-09-26*
