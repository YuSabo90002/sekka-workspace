---
phase: "02"
slug: "core-conversion-flow"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-23"
---

# Phase 02 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

本フェーズの脅威モデルは、7本の PLAN の `<threat_model>` ブロックとして**計画時点で**書かれている
（`register_authored_at_plan_time: true`）。監査は「登録済み緩和策が実装に存在するか」の検証であり、
新規の脅威探索ではない。監査対象は `dc947e2`（フェーズ完了コミット `166bf77` にコードレビュー修正6件を
積んだ状態）。

本フェーズ固有の事情として、E2E ハーネスは**ユーザーの実デスクトップ上で動く**。home-manager 管理の
`fcitx5-with-addons`（skk）が常用の入力メソッドとして常駐しているため、隔離の破れは理論上のリスクでは
なく実害である。過去2回の実例が T-02-01 / T-02-03 の severity 設定の根拠になっている。

- 2026-09-19: `dbus-run-session` が DBus service activation を誘発し、実 `HOME` / `WAYLAND_DISPLAY` を
  継いだ2つ目の fcitx5 が起動、実デスクトップに接続して `~/.config/fcitx5/conf` を書き換えた
- 2026-09-22: `pgrep -x fcitx5` が実インスタンスを取りこぼした（home-manager のラッパー経由で `comm` が
  `.fcitx5-wrapped` になるため）。隔離できていない状態を「できている」と誤認した

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| テストプロセス → 実デスクトップのセッションバス | 隔離に失敗するとユーザーの常用 fcitx5 とその設定に到達する（過去に実害あり） | DBus メソッド呼び出し・シグナル |
| テストプロセス → 実デスクトップの `$HOME` | HOME / XDG_* の差し替え漏れでユーザーの `~/.config/fcitx5/conf` を書き換えうる | 設定ファイル |
| abstract ソケット名前空間 → 並行実行中の他プロセス | 固定ソケット名だと別テスト／別プロセスの fcitx5 へ誤接続しうる。abstract socket はファイルシステム権限で保護されない | DBus 接続 |
| PyPI / nixpkgs → devShell | 外部由来のパッケージが開発機の実行環境へ入る | 実行コード |
| `flake.nix` → 全開発者の PATH | devShell の変更はこのリポジトリで作業する全員に効く | 実行環境 |
| 修正したソース → `.sekka-prefix` のビルド成果物 | 再ビルドを忘れると E2E が修正前のバイナリを検証する（緑の偽陽性） | ビルド成果物 |
| `.planning/` ドキュメント → 後続プランの期待値 | 成功基準の文言が誤っていると、後続の E2E テストが誤った期待値を固定する | 仕様文 |
| `spec.md` → 実装 | どちらを正とするかの裁定を誤ると、不具合が仕様として固定される | 仕様文 |
| `e2e/fixtures/mini-dict.skk` → sled DB → libsekka | 版管理された固定入力。外部入力ではない | 辞書データ |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-02-01 | Tampering | `e2e/conftest.py` の fixture が起こす fcitx5 | critical | mitigate | `conftest.py:417` の `assert_isolation_invariants(isolated_env)` が `subprocess.Popen`(431行) より**前**に呼ばれ、D-46 の3条件が1つでも崩れたら fcitx5 を起こさずに失敗する。`dbus-run-session` は本文コード中0件。門番の発火は `e2e/test_isolation_invariants.py` の10件（fcitx5 非起動）が独立に実証 | closed |
| T-02-SC | Tampering | nixpkgs 経由の PyPI パッケージ導入（jeepney / pytest） | high | mitigate | `02-02-PLAN.md` Task 1 の `checkpoint:human-verify` `gate="blocking-human"` を通し、`02-02-SUMMARY.md` に承認記録（`human_judgment: true`）。承認内容が `flake.nix` に反映済み | closed |
| T-02-04-01 | Repudiation | テスト期待値の実測への追随 | high | mitigate | `git log` 上 `e2e/test_uppercase_patterns.py` に 02-04 コミット後の期待値変更なし。`.planning/debug/g-02-*.md` 0件、`xfail` 0件 | closed |
| T-02-05-01 | Repudiation | テスト期待値の実測への追随 | high | mitigate | `e2e/test_key_operations.py` の履歴に 02-07 由来の期待値変更なし | closed |
| T-02-05-02 | Tampering | 確定した語の二重コミット | high | mitigate | `test_key_operations.py:398-` が `CommitString` の出現回数を直接カウントし、D-12 の単一フラッシュ点を観測 | closed |
| T-02-06-01 | Repudiation | テスト期待値の実測への追随 | high | mitigate | `test_symbol_number.py` / `test_edge_cases.py` に 02-07 由来の変更なし | closed |
| T-02-07-01 | Repudiation | 再ビルドなしの E2E 実行による緑の偽陽性 | high | mitigate | `.planning/config.json` の `build_command` に `cmake --install` と `-DCMAKE_INSTALL_PREFIX` を追加済み（02-03 が発見した欠落を 02-07 で解消、`deferred-items.md` status: resolved）。`sekka_addon_fresh` fixture が `sekka.so` の mtime 鮮度も検査 | closed |
| T-02-07-02 | Repudiation | 一時マーカーの放置による未修正の隠蔽 | high | mitigate | `e2e/` 配下の `xfail` grep 0件 | closed |
| T-02-07-04 | Tampering | `.planning/REQUIREMENTS.md` FR-012 の誤った Complete 化 | high | mitigate | HEAD の `REQUIREMENTS.md` 実体で FR-012 が `[ ]` 未チェック・Status `Pending` であることを直接確認（SUMMARY の主張ではなくファイル実体で検証）。過去2度の再発記録あり | closed |
| T-02-01-01 | Tampering | `.planning/ROADMAP.md` の whole-file 置換 | medium | mitigate | `git show a5c6b6a --stat` が `.planning/ROADMAP.md` のみ 8+/5- の区間差分。whole-file rewrite ではない | closed |
| T-02-01-02 | Repudiation | 仕様と実装の食い違いの裁定 | medium | mitigate | `02-01-SUMMARY.md` に裁定結果（spec / REQUIREMENTS / 実装の三者一致・実装修正不要）を明記 | closed |
| T-02-02-01 | Denial of Service | `pytest.ini` の watch モードフラグ | medium | mitigate | `e2e/pytest.ini` の `addopts` は `-ra` のみ。`--looponfail` / `-f` 系の grep 0件 | closed |
| T-02-02-02 | Tampering | `flake.nix` 既存エントリの消失 | medium | mitigate | 既存9エントリ全件の現存を確認（WR-01 の `dbus` 追加も追加のみ） | closed |
| T-02-02 | Tampering | 隔離バスの abstract ソケット名 | medium | mitigate | `conftest.py:341` の `bus_name = f"sekka-e2e-{os.getpid()}-{uuid.uuid4().hex[:8]}"` で一意化。固定名を流用しない。加えて WR-04 でバスポリシーを起動 uid 限定へ縮小 | closed |
| T-02-03 | Denial of Service | fcitx5 / dbus-daemon の teardown | medium | mitigate | `_terminate_process` が terminate → wait(5) → kill → wait の順を踏む。CR-01 修正（`5247b29`）で `isolated_fcitx5` 全体が単一 `try/finally` になり、`TimeoutError` 以外の例外でも teardown が必ず走る。WR-03（`c616b0a`）で unread-PIPE デッドロックも構造的に解消 | closed |
| T-02-04-02 | Denial of Service | 遅延テストのフレーク | medium | mitigate | `e2e/test_latency.py` が `TOTAL_ROUNDS=23` / `WARMUP_ROUNDS=3`、median と max の両方で 100ms 未満を判定。実測は中央値 0.532ms / 最大 0.700ms | closed |
| T-02-05-03 | Information Disclosure | 文字キー／非文字キー分類の誤り | medium | mitigate | `NON_CHAR_KEYS`(5件) / `CHAR_KEYS`(13件、`-` を含む) の parametrize を実ファイルで確認 | closed |
| T-02-06-02 | Tampering | ミニ辞書への語の追加によるエッジケーステストの無効化 | medium | mitigate | `e2e/fixtures/mini-dict.skk` に `わかりません` / `wakarimasen` が不在であることを直接確認 | closed |
| T-02-07-03 | Tampering | スコープ外要件の巻き込み修正 | medium | mitigate | `git log libsekka/src fcitx5-sekka/src` 上、Phase 2 内で production コードを触ったコミットは `bdf7d83`（02-01 のテスト追加のみ）だけ。`.planning/todos/pending/` の3件はすべて Phase 01.2 由来 | closed |
| T-02-07-05 | Information Disclosure | 修正コードでのユーザー入力のログ出力 | medium | mitigate | `bdf7d83`（Phase 2 内で唯一の production コード変更）の diff に `println!` / `log::` / `dbg!` / `eprintln!` の追加なし | closed |
| T-02-01-03 | Information Disclosure | ユーザー入力文字列のログ出力 | low | accept | R-02-01 として受容（下記 Accepted Risks Log） | closed |
| T-02-02-03 | Elevation of Privilege | Python 環境が実デスクトップ設定へ触れる | low | accept | R-02-02 として受容 | closed |
| T-02-04 | Information Disclosure | fcitx5 のログと pytest 出力 | low | accept | R-02-03 として受容 | closed |
| T-02-05 | Spoofing | テストが送るキーイベント | low | accept | R-02-04 として受容 | closed |
| T-02-06-03 | Denial of Service | 位取り漢数字の桁数上限 | low | accept | R-02-05 として受容 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

**transfer について:** 02-04 / 02-05 / 02-06 / 02-07 は T-02-01（隔離 fcitx5 の起動）と T-02-03（teardown）を
disposition `transfer` で 02-03 の fixture へ委譲している。上表は所有プラン（02-03）の実体1件に統合済みで、
委譲元4プランについては「fixture を使うのみで起動構成を自前で書いていない」ことを確認した。

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| R-02-01 | T-02-01-03 | 02-01 はテスト追加のみで、ログ出力経路を新設しない。`bdf7d83` の diff にログマクロの追加がないことを監査で確認済み | 計画時 disposition（02-01-PLAN.md `<threat_model>`）、監査で追認 | 2026-09-23 |
| R-02-02 | T-02-02-03 | 02-02 は devShell 環境の用意のみでプロセスを起動しない。隔離の不変条件は 02-03 の T-02-01 が担保する | 計画時 disposition（02-02-PLAN.md）、監査で追認 | 2026-09-23 |
| R-02-03 | T-02-04 | 隔離 HOME 内の固定テスト語彙しか通らないため、ログに出るのはミニ辞書由来の語のみ。失敗診断のためログ出力は残す | 計画時 disposition（02-03-PLAN.md）、監査で追認 | 2026-09-23 |
| R-02-04 | T-02-05 | キーイベントの送信側はテスト自身であり信頼された入力。古典的なインジェクション面ではない（02-RESEARCH.md Security Domain V5） | 計画時 disposition（02-03-PLAN.md）、監査で追認 | 2026-09-23 |
| R-02-05 | T-02-06-03 | 53桁以上の位取り漢数字の無変換フォールバックは、01.3 の `cargo test` が本家テストベクタで固定済み。E2E で二重に固めない | 計画時 disposition（02-06-PLAN.md）、監査で追認 | 2026-09-23 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-23 | 25 | 25 | 0 | gsd-security-auditor (ASVS L1, block_on: high) |

監査は HEAD `dc947e2` に対して実施。すべて読み取り専用（`Read` / `grep` / `git log` / `git show`）で行い、
実装ファイルへの書き込みはない。`02-01〜02-07-SUMMARY.md` のいずれにも `## Threat Flags` 見出しはなく、
未登録の脅威フラグはゼロ。監査時に横断確認した追加観点（`shell=True` の有無、tmpdir パーミッション、
production コードへの新規ログ出力、DBus ポリシーの緩さ）でも、レジスタ未収載の新規攻撃面は検出されなかった。

初回監査時、5件の accept 項目は「SECURITY.md の承認済みリスク台帳にエントリが存在するか」で判定されるため
機械的には `absent`（= open）と出た。本ファイルの新規作成（State B）が同時にその台帳の初期登録であるため、
上記 Accepted Risks Log への記載をもって closed とした。いずれも severity `low` で `block_on: high` を
下回り、`threats_open` には計上されない。

### 監査後に実装が変わった点（コードレビュー修正6件、`166bf77`→`dc947e2`）

本フェーズ完了後に入ったレビュー修正のうち3件が、登録済み脅威の緩和を**強化する**方向に効いている。
いずれも新たな脅威やレジスタ未収載の攻撃面を生んでいないことを監査で確認した。

| Commit | 内容 | 影響する脅威 |
|--------|------|-------------|
| `5247b29` | `isolated_fcitx5` の起動待ちを単一 `try/finally` に統合。`TimeoutError` 以外の例外でも fcitx5 が必ず terminate される | T-02-03（teardown 完全性） |
| `c616b0a` | 隔離 dbus-daemon の `--print-address` 出力先を `subprocess.PIPE` から専用一時ファイルへ変更 | T-02-03（unread-PIPE デッドロック） |
| `d9fe988` | 隔離バスの DBus ポリシーを `<policy context="default">` から起動 uid 限定の `<policy user="{uid}">` へ | T-02-01 / T-02-02（abstract socket の露出面） |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-23
