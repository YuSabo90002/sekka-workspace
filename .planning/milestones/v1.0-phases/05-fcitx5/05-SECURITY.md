---
phase: "5"
slug: "fcitx5"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
register_authored_at_plan_time: true
created: "2026-09-26"
---

# Phase 5 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> Built in State B from the six `05-0N-PLAN.md` `<threat_model>` blocks (all six plans carried
> one, so `register_authored_at_plan_time: true`). ASVS level 1 → grep-depth verification;
> `workflow.security_block_on: high`.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `fcitx5-configtool`（別プロセス）↔ `org.fcitx.Fcitx.Controller1` | D-Bus セッションバス。同一 UID の任意プロセスが `SetConfig` を呼べる（fcitx5 本体の既存モデル。バスの UID 分離が唯一の境界） | 設定値（辞書パス・トリガーキー） |
| `Controller1` ↔ `SekkaEngine::setConfig()` | 外から来た `RawConfig` がここで初めて Sekka の設定になる | 信頼できない入力（`DictionaryPath` / `TriggerKey`） |
| C++（fcitx5-sekka）↔ Rust（libsekka） | C ABI 境界。Rust 側のパニックが越えると fcitx5 プロセス全体が落ちる | 生ポインタ・キーイベント |
| `setConfig()` ↔ ディスク上の `conf/sekka.conf` | `safeSaveAsIni` がユーザーの設定ファイルを書き換える。失敗しても入力を止めない | 設定ファイル |
| CMake の `configure_file` ↔ install 先 | 置換ステップが漏れるとプレースホルダのままのファイルが配布される（D-107③ が実際に踏んだ） | 配布メタデータ |
| classicui ↔ `CandidateWord::select()` | クリックは fcitx5 コアが `select()` を呼ぶ形で届く。呼び出し中に候補リスト自身が差し替わりうる | 候補インデックス |
| `SekkaEngine` ↔ notifications アドオン | `AddonManager` 経由の**任意**依存。null になりうる。呼び出しの失敗が入力経路へ波及してはならない | 通知文面 |
| notifications ↔ `org.freedesktop.Notifications` | セッションバス上の外部サービス。存在しない・応答しないことが普通にありうる | 通知文面（デスクトップ通知履歴・スクリーン共有に残る） |
| 隔離 fcitx5 ↔ 実デスクトップ fcitx5 / 実セッションバス | E2E と目視 UAT の隔離境界。`dbus-run-session` は実デスクトップの設定を書き換えた実績があり使用禁止 | HOME / XDG_* / DBus アドレス |
| 仕様ドキュメント ↔ 実装 | 仕様が実装より弱くなると、達成できなかった MUST が文面の改訂で消える経路が生まれる | 契約（公開 API の約束） |

---

## Threat Register

44 threats across six plans. Severity/disposition are as authored at plan time; Status/Evidence
are this audit's verification.

### 05-01（FR-007 トリガーキー経路）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-01-01 | Denial of Service | `SetConfig` 経由の `DictionaryPath`（書き込み可能パスの mmap → SIGBUS） | high | mitigate | `openDictionaries()` の `::access(W_OK) == 0` 拒否を無変更で通す | closed — `sekka.cpp:403` に guard 現存、`sekka.cpp:424` に `dictPath.clear();` 現存 |
| T-05-01-02 | Denial of Service | Rust パニックの C ABI 越境（`sekka_context_trigger`） | high | mitigate | `catch_unwind(AssertUnwindSafe(..)).unwrap_or(0)`、NULL は 0 | closed — `capi.rs:976` に `ctx.is_null()` 早期 return + `catch_unwind` 現存。`sekka_context_triggerはNULLで0を返す` が cargo test で green |
| T-05-01-03 | Tampering | `setConfig()` 時の未確定入力が黙って消える | high | mitigate | 既存 `reloadDictionaries()` の `reset(true)`（D-15）経路をそのまま通す | closed — `reloadDictionaries()` 内に `state->reset(true)` 現存 |
| T-05-01-04 | Input Validation (ASVS V5) | `SetConfig` の `TriggerKey` 値 | medium | accept | D-111 が「普通の文字キーでも弾かない」と決定済み。`Option<KeyList>` がパース不能値を落とす | closed — accept（下記 Accepted Risks R-05-01） |
| T-05-01-05 | Information Disclosure | `setConfig()` / `safeSaveAsIni` 失敗時の警告ログ | medium | mitigate | 読み・語・候補列を出さず、パスと戻り値だけを `FCITX_WARN` へ | closed — 警告ログにユーザー入力なし（code review 3パスでも確認） |
| T-05-01-06 | Repudiation | `SetConfig` の反映を推測で決め込む | low | mitigate | RESEARCH Open Question #1 を実測で決着させ SUMMARY に記録 | closed — `05-01-SUMMARY.md` に `Key::normalize()` の実測経緯を記録 |
| T-05-01-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージを一切追加しない | closed — `Cargo.toml` / `find_package` とも増えていない |

### 05-02（FR-004 / FR-008 配布メタデータ）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-02-01 | Denial of Service | `SetConfig` 経由の `DictionaryPath` の mmap → SIGBUS | high | mitigate | `::access(W_OK)` 拒否を無変更、E2E 回帰を追加 | closed — guard 現存 + `test_config_dictionary_path.py` green |
| T-05-02-02 | Tampering | 設定保存時の未確定入力が無音で失われる | high | mitigate | `reset(true)` 経路 + `CommitString` の E2E 観測 | closed — E2E green（C++ 単体テスト不能なのでこの E2E が唯一の検証手段） |
| T-05-02-03 | Denial of Service | `[Addon/Dependencies]` 書式誤りで sekka がロードされない | high | mitigate | install 後の `addon/sekka.conf` と `GetAddonsV2` の両方で実測 | closed — `[Addon/Dependencies] 0=core` 現存、`test_addon_registration.py` green、隔離実機で sekka アドオンのロードも確認 |
| T-05-02-04 | Tampering | `configure_file` 置換漏れの配布 | medium | mitigate | install 先ツリー全体の `! grep -rqF '@FCITX_INSTALL_PKGDATADIR@'` | closed — `.sekka-prefix/` 全体に未置換プレースホルダなし（本監査で再実行） |
| T-05-02-05 | Repudiation | `GetAddonsV2` のフィールド意味を推測で assert | medium | mitigate | `unicode` / `clipboard` を同経路で実測して意味を確定し SUMMARY に記録 | closed — `05-02-SUMMARY.md` に添字 `-2` の確定根拠を記録、05-05 が再利用 |
| T-05-02-06 | Information Disclosure | `GetConfig` が返す辞書パス | low | accept | fcitx5 設定フレームワークの既存振る舞い、同一 UID のバスに限定 | closed — accept（R-05-02） |
| T-05-02-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージ追加なし | closed |

### 05-03（FR-006 候補UI）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-03-01 | Denial of Service | `sekka_context_select_candidate` の無限ループ（fcitx5 全体フリーズ） | high | mitigate | libsekka 側の二重の歯止めをそのまま使い、C++ 側で独自ループを書かない | closed — ctest `SelectCommitsTheClickedCandidateNotTheFirst` / `SelectWithoutCallbackDoesNotCrash` green |
| T-05-03-02 | Denial of Service | `select()` 実行中の候補リスト差し替え（自分自身が破棄されうる） | high | mitigate | コールバックを最後に1回だけ呼び、戻り後 `this` に触れない | closed — code review 3パスが `selectAt()` の "delete-this" 規律を追跡確認。**実 classicui のクリックで実際に踏んで破れなかった**（05-UAT / 05-06-SUMMARY） |
| T-05-03-03 | Tampering | クリック確定で別の候補がコミットされる | high | mitigate | `pageStart_ + i` の絶対インデックス + ctest 固定 | closed — `sekkacandidatelist.cpp:79,85` に `pageStart_ + i` 現存。実機目視で2番目クリック→`幹事` 確定 |
| T-05-03-04 | Repudiation | 実装されていない番号選択を UI が示唆したまま緑にする | medium | mitigate | 空ラベルを ctest + E2E の二重で固定し、数字キーの本家挙動も E2E で固定 | closed — `test_候補のラベルがすべて空文字列である` / `test_選び直し中の数字キーは番号選択ではなく確定して数字を入力する` green |
| T-05-03-05 | Repudiation | headless で観測できないことを理由に見た目の検証を省略する | medium | mitigate | 自動側の範囲を docstring に明記し、テーマ追従・操作感を 05-06 の human-verify に残す | closed — 05-06 Task 3 で実施、`05-UAT.md` に pass 記録 |
| T-05-03-06 | Information Disclosure | テスト失敗メッセージに候補文字列が出る | low | accept | フィクスチャ由来の固定値でありユーザーの入力履歴ではない | closed — accept（R-05-03） |
| T-05-03-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージ追加なし | closed |

### 05-04（SC-006 起動時間）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-04-01 | Tampering | 独自起動コードで D-46 隔離不変条件検査と鮮度検査を迂回する | high | mitigate | `enable_addons` / `poll_interval` を既存 launcher の引数として足すだけにする | closed — `assert_isolation_invariants(isolated_env)` は `conftest.py` に1箇所のみ。`_wait_for_fcitx5_name` は定義1 + 呼び出し1（起動経路は単一） |
| T-05-04-02 | Tampering | `--disable=all` の差し替え可能化 | high | mitigate | `--disable=all` は引数化せずベタ書きのまま | closed — argv 中のリテラルは `conftest.py:758` の1箇所のみ（もう1件は同ファイル706行の説明コメント。引数化されていない） |
| T-05-04-03 | Repudiation | 許容差をテストが通るまで広げる | high | mitigate | 10ms の根拠を実測としてコメントに明記、構造的観測（`/proc/<pid>/maps`）を主判定に併置 | closed — verifier が独立再測定して中央値差 −0.003ms（閾値 10ms） |
| T-05-04-04 | Repudiation | 記録専用のものを合否へ昇格させる | medium | mitigate | `@pytest.mark.record_only` を付け、以降に `assert` が無いことを verify で固定 | closed — `test_startup_timing.py:179` に marker 現存 |
| T-05-04-05 | Denial of Service | 同一隔離バス上の fcitx5 多重起動で計測が偽陰性・孤児プロセス | medium | mitigate | `fcitx5_launcher` の `ExitStack` teardown が `Popen` 直後に登録済み | closed — 本監査時の全 E2E 実行後に孤児 fcitx5 プロセスなし |
| T-05-04-06 | Information Disclosure | `/proc/<pid>/maps` の内容をテスト出力に出す | low | accept | 出すのは有無（bool）だけ、maps 全体は印字しない | closed — accept（R-05-04） |
| T-05-04-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージ追加なし（`statistics` / `pathlib` は標準ライブラリ） | closed |

### 05-05（FR-009 通知）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-05-01 | Information Disclosure | 通知文面にユーザーの読み・語・候補列が残る | high | mitigate | 文面はパスと失敗種別だけ。E2E で `Nihongo` / `にほんご` / `日本語` の不在を assert | closed — E2E green。**実デスクトップの通知描画でも人間が本文を目視確認**（05-UAT / 05-06-SUMMARY、ただし再生方式） |
| T-05-05-02 | Denial of Service | 通知送信が入力経路をブロックする | high | mitigate | `notifications()` の null チェックで早期 return、戻り値を見ず例外も投げない | closed — `notifyDictionaryError()` に `if (!n) return;` 現存。`test_通知デーモンが居なくても入力は止まらない` green |
| T-05-05-03 | Denial of Service | notifications を必須依存にして sekka が丸ごとロードされなくなる | high | mitigate | `[Addon/OptionalDependencies]` に置く | closed — `sekka-addon.conf.in.in:13-14` に `[Addon/OptionalDependencies] 0=notifications` 現存。notifications を含まない `--enable` の E2E も green |
| T-05-05-04 | Denial of Service | 通知が `openDictionaries()` 毎に積み上がりデスクトップを埋める | medium | mitigate | 直前と同一の (パス, 本文) なら抑制 | closed — **code review CR-01 で回帰が見つかり修正済み**。単一共有キーをドメイン別（`lastNotifiedMasterDictError_` / `lastNotifiedUserDictError_`）へ分離（`6dd1c77`）、回帰テスト `test_無関係な設定変更を挟んでも同一失敗は再通知されない` 追加（`8b301b5`、修正前バイナリで落ちることを実測済み） |
| T-05-05-05 | Tampering | 通知を足すついでに `::access(W_OK)` 拒否の振る舞いを変える | high | mitigate | `dictPath.clear();` の残存を固定し、「通知は飛ぶが辞書はロードされない」を両方 assert | closed — `sekka.cpp:424` に現存。code review 3パスでも無変更を確認 |
| T-05-05-06 | Spoofing | テストが `org.freedesktop.Notifications` を名乗り実デーモンと競合する | medium | mitigate | 隔離バス上でのみ名乗る。隔離バスに `<servicedir>` が無くサービス自動起動は起きない | closed — `dbus.conf` に `<servicedir>` なしを本監査で確認 |
| T-05-05-07 | Repudiation | 偽デーモンが `Notify` を待ち損ねて flaky になる | medium | mitigate | 締切付き `receive()` ループ + `threading.Event`、固定 `time.sleep` のポーリング禁止（`grep -c 'time.sleep'` == 0） | **open — below `high` threshold（非ブロッキング）**。下記参照 |
| T-05-05-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージ追加なし | closed |

### 05-06（5層同期・目視UAT）

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-06-01 | Repudiation | 仕様の MUST を弱めてフェーズを緑にする | high | mitigate | 改訂した MUST に根拠を文面へ残し、`spec.md` の `defconst` / `checkKeyList` を verify で固定 | closed — 05-06 Task 1 の verify 全件 green |
| T-05-06-02 | Repudiation | 実 Wayland の目視を自動テスト緑を理由に省略する | high | mitigate | `checkpoint:human-verify` `gate="blocking"` + `autonomous: false` | closed — checkpoint が実際に発火し、人間が実施して pass |
| T-05-06-03 | Tampering | `phase.complete` 誤書き戻しの再発記録4本を「きれいに」消す | high | mitigate | 再発記録の見出しが4本以上残ることと `phase.complete` / `diff` への言及を verify で固定 | closed — 05-06 Task 1 verify green、`05-06-SUMMARY.md` に「一切消していない」と記録 |
| T-05-06-04 | Tampering | `merge_candidate` の挙動を doc 追記のついでに変える | high | mitigate | region-scoped verify（`sed -n '/^fn merge_candidate/,/^}/p'`）で本体の無変更を固定 | closed — verify green、`cargo test` 319 全件通過 |
| T-05-06-05 | Tampering | 改訂でスコープ外の記述を巻き添えで消す | medium | mitigate | 残すべき記述（SC-004/005/006、`sekka_dictionary_save`、CONCERNS の3項）の存在を個別に verify | closed — verify green |
| T-05-06-06 | Spoofing | 目視 UAT で実デスクトップの fcitx5 設定・ユーザー辞書が書き換わる | high | mitigate | 隔離 HOME・隔離 DBus の規律、`dbus-run-session` 禁止 | closed — 実 fcitx5 は検証中のみ `systemctl --user stop` で停止し検証後に復帰。configtool / gedit も `env -i` + 隔離変数で起動し、`/proc/<pid>/environ` と隔離バスの name owner で隔離を実測確認 |
| T-05-06-07 | Information Disclosure | 実デスクトップ通知としてユーザーの入力履歴が表示される | high | mitigate | 手順5(b) で「文面に打った文字列が1つも含まれない」をユーザー自身が確認 | closed — 人間が実デーモンの描画を目視し、`漢字`/`幹事`/`Kanji`/`かんじ` のいずれも無いことを確認（再生方式） |
| T-05-06-SC | Tampering | npm/pip/cargo installs | high | accept | 外部パッケージ追加なし | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above `workflow.security_block_on` (= high) count toward `threats_open`*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Open Threats (below block threshold — non-blocking)

### T-05-05-07 — 偽通知デーモンの待ち損ね flaky（Repudiation, medium, mitigate）

**宣言された mitigation が成立していない。** プランは「固定 `time.sleep` のポーリングを禁止する
（`grep -c 'time.sleep'` が 0 であることを verify で固定）」と定めていたが、現在
`e2e/test_dict_error_notification.py` に `time.sleep(0.3)` が1箇所ある（490行目）。

導入経緯: code review CR-01（通知 dedup のドメイン跨ぎ regression）を捕まえるために追加された
回帰テスト `test_無関係な設定変更を挟んでも同一失敗は再通知されない` の中にある。このテストの
アサーションは `len(notifications) == 1`、すなわち「2件目が**来ない**こと」の否定的主張であり、
`threading.Event` で「来ないもの」を待つことは原理的にできない。有界に待ってから数える以外に
手段がないため、固定 sleep は技術的には妥当な選択でもある。

**それでもこれは T-05-05-07 が名指しした失敗クラスそのものである。** 遅いマシンで2件目が 0.4 秒
後に届けば、このテストは「通知が出ていないのに緑になる」。0.3 秒という固定値は測定に基づく
根拠を持っていない。

- **severity medium < block_on high** のため `threats_open` には数えず、フェーズ進行はブロックしない
- 閉じ方: 偽デーモン側に「N件目が届いたら set する Event」を持たせ、`wait(timeout)` が
  **タイムアウトすること**を以て「来なかった」と判定する形にすれば、固定 sleep を排除しつつ
  否定的主張を有界に検証できる。`e2e/test_dict_error_notification.py` のみの変更で閉じられる

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| R-05-01 | T-05-01-04 | `TriggerKey` に普通の文字キーを割り当てられることは D-111 が明示的に決定した仕様（他の fcitx5 入力メソッドと同じ振る舞い）。`Option<KeyList>` がパース不能な文字列を落とすため、不正値は設定に入らない | plan-phase 5（D-111、人間承認済みの決定） | 2026-09-26 |
| R-05-02 | T-05-02-06 | `GetConfig` が辞書パスを返すのは fcitx5 設定フレームワークが全アドオンに対して行う既存の振る舞い。同一 UID のセッションバスに限られ（UID 分離が境界）、読み・語・候補列は含まれない | plan-phase 5 | 2026-09-26 |
| R-05-03 | T-05-03-06 | ctest / E2E の失敗メッセージに出る候補文字列はフィクスチャ由来の固定値（`か` / `カ` / `日本語`）であり、ユーザーの実際の入力履歴ではない | plan-phase 5 | 2026-09-26 |
| R-05-04 | T-05-04-06 | `/proc/<pid>/maps` から出すのは `sekka.so` と辞書パスの有無（bool）だけで maps 全体は印字しない。隔離 HOME は `tmp_path_factory` 由来の使い捨て | plan-phase 5 | 2026-09-26 |
| R-05-SC | T-05-0N-SC（6件） | 本フェーズは外部パッケージを一切追加していない。`libsekka/Cargo.toml` の `[dependencies]` も `fcitx5-sekka` の `find_package` も増えていない（`find_package(Fcitx5ModuleNotifications)` は既に環境にある fcitx5 の同梱モジュールで新規の外部取得を伴わない）。jeepney / pytest は Phase 2 で Package Legitimacy Gate を人間承認で通過済み | plan-phase 5（RESEARCH Package Legitimacy Audit: `[SLOP]` 0件・`[SUS]` 0件） | 2026-09-26 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-26 | 44 | 43 | 1（medium、block 閾値未満） | `/gsd-secure-phase 05` orchestrator（ASVS L1 grep-depth、State B） |

**短絡条件の適用:** `threats_open: 0` かつ `register_authored_at_plan_time: true` かつ
`asvs_level == 1` のため、ワークフロー §3 の短絡規則に従い `gsd-security-auditor` は起動していない
（L1 の grep 深度で十分という規約）。`asvs_level` を 2 以上へ上げた場合は境界配置・エンドツー
エンド追跡の検証が必要になり、この短絡は適用されなくなる。

**本監査で実際に再実行した確認:** `::access(W_OK)` guard と `dictPath.clear();` の現存、
`sekka_context_trigger` の `is_null` + `catch_unwind`、`reloadDictionaries()` の `reset(true)` と
null チェック、`[Addon/Dependencies]` / `[Addon/OptionalDependencies]` の内容、install 先ツリーの
未置換プレースホルダ不在、`pageStart_ + i` の絶対インデックス、`assert_isolation_invariants` と
`--disable=all` の出現箇所、`record_only` marker、`notifyDictionaryError()` の null 早期 return、
`dbus.conf` の `<servicedir>` 不在。

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed（block 閾値 high 以上の open threat は無し。medium の T-05-05-07 は非ブロッキングとして記録）
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-26
