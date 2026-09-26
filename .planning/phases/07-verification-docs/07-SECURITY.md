---
phase: "7"
slug: "verification-docs"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-09-27"
---

# Phase 7 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| テストコード → E2E ハーネス（`fcitx5_launcher`）→ fcitx5 プロセスの環境 | テストが渡す上書きが隔離環境を壊すと、実デスクトップのセッションバスや設定に触れる | 環境変数（`XDG_DATA_DIRS` / `XDG_DATA_HOME` のみ許可） |
| テスト → `sekka_restart_session_factory` → fcitx5 の環境 | 再起動用フィクスチャも同じ門番（`fcitx5_launcher`）を通す | 環境変数 |
| 辞書ファイル（一時 prefix / `$XDG_DATA_HOME`）→ fcitx5 の mmap | 書き込み可能な辞書は CR-01 で拒否（製品側は Phase 6 で実装済み） | マスター辞書ファイル |
| `SetConfig` → `sekka.conf` | 旧既定値の読み替えで設定ファイルが書き戻されないこと | 利用者の設定 |
| テストの合否 → 3層ゲート | 選択漏れ・skip・収集漏れが「緑」に紛れる | テスト結果 |
| 文書 → 利用者の操作 / 公開リポジトリ | README・quickstart の手順が誤った配置を誘導しうる。subtree ミラーで外部に公開される | 文書（個人の実パスは含まない） |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-07-01 | Elevation of Privilege / Tampering | `fcitx5_launcher` の `env_overrides` | high | mitigate | `e2e/conftest.py:76` `_OVERRIDABLE_ENV_VARS`、`:856` 許可外キーの拒否、`:867` 上書き後の `env` を `assert_isolation_invariants(env)` に通す。`e2e/test_launcher_env_overrides.py` の2本が PASSED | closed |
| T-07-02 | Tampering | `isolated_env` / `assert_isolation_invariants` の本体 | high | mitigate | 両関数の本体が 58e41bb と同一（AST ソース比較で確認、2026-09-27） | closed |
| T-07-03 | Repudiation | 新しい E2E の選択漏れ・skip・収集漏れ | medium | mitigate | 対象 e2e 16本が PASSED・SKIPPED 無し、`test_dictionary_search.py` は `--collect-only` で6本収集（07-VALIDATION の監査で実行） | closed |
| T-07-04 | Information Disclosure | 通知本文・ログの内容 | low | accept | Accepted Risks Log AR-07-01 | closed |
| T-07-05 | Denial of Service | ユーザー側の書き込み可能な辞書の mmap による SIGBUS | high | mitigate | 製品 `fcitx5-sekka/src/sekkadictpath.cpp:99` の `access(W_OK)`（CR-01）。`test_XDG_DATA_HOMEの辞書が書き込み可能なら拒否通知が出てprefixの辞書で変換できる` が PASSED | closed |
| T-07-06 | Tampering | 旧既定値の読み替えによる `sekka.conf` の書き換え | medium | mitigate | `test_旧既定値のDictionaryPathは探索に読み替えられGetConfigは空を返しconfは書き戻されない` がバイト比較で固定、PASSED | closed |
| T-07-07 | Spoofing | `$XDG_DATA_HOME` の辞書がシステムの辞書より優先される | low | accept | Accepted Risks Log AR-07-02 | closed |
| T-07-08 | Elevation of Privilege / Tampering | `sekka_restart_session_factory` の `env_overrides` | high | mitigate | `e2e/conftest.py:1080` のフィクスチャは `fcitx5_launcher` を引数に取り起動を委譲するだけ（Popen を自前で持たない）。`test_user_dict_default_path.py` が PASSED | closed |
| T-07-09 | Tampering | USER-02 確認のために `XDG_DATA_HOME` を外して起動する | high | mitigate | E2E に `XDG_DATA_HOME` を削る箇所は無い（grep 0件）。担保は GTest `SekkaUserDictPathTest` の2本で、ctest Passed | closed |
| T-07-10 | Denial of Service | 文書が書き込み可能な辞書の配置を誘導する | medium | mitigate | quickstart に `install -D -m 0444` と `chmod 444` があり `sudo cp` の旧例が無い（07-04 Task 2 の `<automated>` 成功）。README（日英）に 0444 の条件を明記 | closed |
| T-07-11 | Tampering | 文書が Out of Scope（Nix パッケージ等）を約束する | low | mitigate | NixOS の行数 ≤2、`systemPackages` / `nix-env` 等の語が無い（07-04 Task 1 の `<automated>` 成功） | closed |
| T-07-12 | Information Disclosure | 文書に載るパスの例 | low | accept | Accepted Risks Log AR-07-03 | closed |
| T-07-SC | Tampering | npm/pip/cargo installs | low | accept | Accepted Risks Log AR-07-04 | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-07-01 | T-07-04 | 通知・ログに出るのは辞書のパスと探索場所だけで、入力履歴は含まない（D-105、`test_通知の文面にユーザーが打った読みや語が含まれない` で固定）。E2E のパスは一時ディレクトリ | 07-01-PLAN threat model | 2026-09-27 |
| AR-07-02 | T-07-07 | PATH-03 の要件そのもの。環境変数とホーム配下はセッションの持ち主が制御する値で、書き込み可能なファイルは T-07-05 で拒否される（06-01 T-06-04 と同じ判断） | 07-02-PLAN threat model | 2026-09-27 |
| AR-07-03 | T-07-12 | 文書に載るのは一般的なパスのテンプレート（`$XDG_DATA_HOME`、`~/.local/share`、`/usr/share`）だけ | 07-04-PLAN threat model | 2026-09-27 |
| AR-07-04 | T-07-SC | 新規パッケージの導入なし（07-RESEARCH.md `## Package Legitimacy Audit`: 対象なし） | 07-01〜07-04 PLAN threat model | 2026-09-27 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-09-27 | 13 | 13 | 0 | secure-phase orchestrator（ASVS L1、grep 深度。plan 時点の register がありブロック対象の open が0のため auditor は省略） |
| 2026-09-27 | 13 | 13 | 0 | secure-phase orchestrator 再監査（State A、ASVS L1、grep 深度）。3107503 以降 `e2e/`・`fcitx5-sekka/src`・文書に変更なし。根拠行（`e2e/conftest.py:76/856/867/1080`、`sekkadictpath.cpp:99`、quickstart の `install -D -m 0444`/`chmod 444`、`sudo cp` 不在、E2E の `XDG_DATA_HOME` 削除 0件、`fcitx5-sekka/test/sekkadictpath_test.cpp` の `SekkaUserDictPathTest`）を再確認。auditor は省略 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-09-27
