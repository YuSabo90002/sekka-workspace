---
phase: 02-core-conversion-flow
verified: 2026-09-23T00:00:00Z
status: passed
score: 6/6 must-haves verified (ROADMAP SC1〜SC6)
covered_files:
  - .planning/REQUIREMENTS.md
  - .planning/ROADMAP.md
  - .planning/config.json
  - .planning/phases/02-core-conversion-flow/02-CONTEXT.md
  - .planning/phases/02-core-conversion-flow/02-PATTERNS.md
  - .planning/phases/02-core-conversion-flow/02-RESEARCH.md
  - .planning/phases/02-core-conversion-flow/02-VALIDATION.md
  - .planning/phases/02-core-conversion-flow/02-REVIEW.md
  - .planning/phases/02-core-conversion-flow/deferred-items.md
  - .planning/phases/02-core-conversion-flow/02-01-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-01-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-02-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-02-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-03-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-03-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-04-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-04-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-05-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-05-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-06-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-06-SUMMARY.md
  - .planning/phases/02-core-conversion-flow/02-07-PLAN.md
  - .planning/phases/02-core-conversion-flow/02-07-SUMMARY.md
  - libsekka/src/capi.rs
  - libsekka/src/conversion.rs
  - libsekka/src/romaji.rs
  - flake.nix
  - e2e/pytest.ini
  - e2e/conftest.py
  - e2e/dbus_helpers.py
  - e2e/fixtures/mini-dict.skk
  - e2e/test_smoke.py
  - e2e/test_isolation_invariants.py
  - e2e/test_uppercase_patterns.py
  - e2e/test_latency.py
  - e2e/test_key_operations.py
  - e2e/test_symbol_number.py
  - e2e/test_edge_cases.py
  - specs/001-fcitx5-sekka-impl/spec.md
  - specs/001-fcitx5-sekka-impl/data-model.md
  - specs/001-fcitx5-sekka-impl/contracts/libsekka-capi.md
covered_digest: "v1:sha256:070d19bd9a4b8439155eea6af20893c420ce823457f60ce5d729a855395501fb"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 2: コア変換フロー検証 Verification Report

**Phase Goal:** ユーザーがローマ字を入力しCtrl-Jで変換すると、Sekka独自の大文字規則に従って正しい候補が低遅延で表示され、キー操作で選択・確定できる
**Verified:** 2026-09-23
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

すべての検証は、SUMMARY.md の記述を鵜呑みにせず、このセッション内で独立に再実行して確認した（下記「独立実行による裏付け」参照）。

### Observable Truths（ROADMAP Phase 2 §Success Criteria、D-50改訂後の正文）

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 (SC1) | 大文字規則4パターン（`nihongo`→にほんご / `Nihongo`→日本語 / `kanJi`→感じ / `OkonaU`→行う）が `UpdateFormattedPreedit` として現れ、この時点で `CommitString` は出ず、続く1キーで同じ文字列が `CommitString` として届く | ✓ VERIFIED | `e2e/test_uppercase_patterns.py` の4パラメータテストを独立実行し4/4 PASS。`_convert_and_check_committed` 相当のアサーションが `UpdateFormattedPreedit` の内容一致・`CommitString` 未到着・候補0件を明示的に検証している |
| 2 (SC2) | Ctrl-Jの `ProcessKeyEvent` 送信から `UpdateFormattedPreedit` 受信までのE2E遅延が100ms以下（実測） | ✓ VERIFIED | `e2e/test_latency.py` を独立実行し PASS。20サンプルの中央値・最大値ともに閾値未満をassertし、実測値をprintで残す設計（02-07 SUMMARYの再計測値: 中央値0.441ms／最大値0.662ms、02-04時点: 中央値0.532ms／最大値0.700ms。いずれも実測、閾値100msに2桁以上の余裕） |
| 3 (SC3) | Ctrl-Jは第1候補をプリエディットへ置くのみ・実コミットは次のキーで1回だけ・確定表示状態からの再Ctrl-Jで選び直しへ・次=Ctrl-J/Ctrl-N/Space・前=Ctrl-P・確定=Enter（改行を送らない）・取消=Ctrl-G/q/Esc（確定表示状態のプリエディットに戻る）・直接切替=Ctrl-A/U/I/K/L/E・その他のキーは確定して入力継続 | ✓ VERIFIED | `e2e/test_key_operations.py`（452行）を独立実行し全PASS。次候補3・前候補1・確定2・取消3・直接切替6・その他のキー1・01.1 D-06の1、計17ケース以上が候補列indexベースで固定されている |
| 4 (SC4) | 確定表示状態ではCtrl-J以外のすべてのキーが表示中の語を1回だけコミットさせ、非文字キーは転送、文字キー（英数字・記号 `.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）は転送せず新しいローマ字の1文字目になる。辞書に一致がない語はひらがなが第1候補、未変換ローマ字は非文字キーでそのまま確定 | ✓ VERIFIED | `e2e/test_key_operations.py`（非文字キー5種・文字キー13種の単一フラッシュ点テスト）と `e2e/test_edge_cases.py`（`wakarimasen`→ひらがな第1候補、`Wakarimasen`→漢字候補なしのためひらがな、未変換ローマ字のraw確定、記号のみバッファのraw確定）を独立実行し全PASS。ハイフン `-` が文字キーであることは `libsekka/src/capi.rs`/`conversion.rs`/`romaji.rs` の追加回帰テスト3件（`cargo test` で独立実行しPASS）でも二重に固定されている |
| 5 (SC5) | `.`+Ctrl-J+Ctrl-Jの先頭4候補が `．` `・` `。` `…`、`2023`+Ctrl-Jがちょうど4件（`２０２３`/`2023`/`二〇二三`/`二千二十三`）、`2023nen`+Ctrl-Jが`二千二十三年` | ✓ VERIFIED | `e2e/test_symbol_number.py` を独立実行し7/7 PASS。`2023` の4件は等値（`==`）で厳密検証、`#` 残留なし・混在バッファが記号分岐へ落ちることも同ファイルで検証 |
| 6 (SC6) | 検証で発見した不具合はすべて修正され、SC1〜SC5が再検証済み | ✓ VERIFIED | `git diff ff7f5ba..HEAD -- libsekka fcitx5-sekka` は `#[cfg(test)]` 内の34行追加のみ（02-01の回帰テスト3件）で、Wave 3〜4を通じてproductionコード変更はゼロ。`.planning/debug/` にこのフェーズの診断ファイルは存在せず、`e2e/` にxfail/skipマーカーも存在しない。「不具合ゼロ」という事実がSUMMARYに捏造なく記録されており、独立実行でも3層すべて緑（下記参照） |

**Score:** 6/6 truths verified（0 present-behavior-unverified）

### 独立実行による裏付け（このセッションで実行、SUMMARY.mdの主張を検証者自身の実行で裏付け）

| レイヤ | コマンド | 結果 |
|---|---|---|
| Rust単体テスト | `cargo test --release`（libsekka） | 218 + 9 = 227 passed, 0 failed |
| C++単体テスト | `ctest`（fcitx5-sekka, `build/`） | 18/18 passed |
| E2E | `direnv exec . pytest e2e/ -q` | 66/66 passed（25.71秒） |
| Lint | `cargo clippy --release -- -D warnings` | 警告0 |
| フォーマット | `cargo fmt --check` | 差分なし |
| ビルド成果物の鮮度 | `.sekka-prefix/lib64/fcitx5/sekka.so` の mtime vs `libsekka/src/*.rs` / `fcitx5-sekka/src/*.cpp` | `.so` が全ソースより新しい（鮮度ガード満たす） |
| プロセス残留確認 | `ps aux \| grep -E 'dbus-daemon\|fcitx5'` （テスト実行前後） | 残っているのはユーザーの実デスクトップfcitx5（PID起動日時が本セッション開始前）のみ。孤児化した隔離dbus-daemon/fcitx5は0件 |

隔離実行の安全制約（host_safety_constraints）に従い、`dbus-run-session` は使わず、既存の `e2e/conftest.py` フィクスチャをそのまま `direnv exec . pytest` 経由で使った。ユーザーの実デスクトップfcitx5には一切触れていない。

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `e2e/conftest.py` | 隔離dbus-daemon/HOME/XDG_*/ミニ辞書/fcitx5起動とteardown | ✓ VERIFIED | 473行、実行して隔離fcitx5が正しく起動・終了することを確認済み |
| `e2e/dbus_helpers.py` | DBusヘルパーAPI（`drain_until`等） | ✓ VERIFIED | 218行、全E2Eテストから使用されている |
| `e2e/test_uppercase_patterns.py` | SC1のE2Eテスト | ✓ VERIFIED | 156行、4パターン+群順序2件が独立実行でPASS |
| `e2e/test_latency.py` | SC2のE2Eテスト | ✓ VERIFIED | 79行、実測ロジックが妥当（計測区間の選択根拠がdocstringに明記） |
| `e2e/test_key_operations.py` | SC3/SC4のE2Eテスト | ✓ VERIFIED | 452行、最大のテストファイル。キーマップ全分岐を網羅 |
| `e2e/test_symbol_number.py` | SC5のE2Eテスト | ✓ VERIFIED | 192行、記号・数字の入力形分岐を網羅 |
| `e2e/test_edge_cases.py` | エッジケースのE2Eテスト | ✓ VERIFIED | 176行 |
| `libsekka/src/{capi,conversion,romaji}.rs` | ハイフンの文字キー分類回帰テスト | ✓ VERIFIED | 3ファイルとも純粋なテスト追加（`#[cfg(test)]`内）、実装は無変更 |
| `.planning/ROADMAP.md` | D-50改訂後のPhase 2成功基準6項目 | ✓ VERIFIED | 上記Observable Truthsがこの改訂後の文言と一致することを確認 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|-----|-----|--------|---------|
| `ProcessKeyEvent`(Ctrl-J) | `UpdateFormattedPreedit`/`CommitString` | `sekka.cpp` の `SekkaState::keyEvent` → libsekka C ABI → `updatePreedit()` | ✓ WIRED | E2E実行で実際にシグナルの到着順序（Preedit先行→次キーでCommit）を観測 |
| `flake.nix` devShell | `direnv exec . pytest e2e/` | `nativeBuildInputs` の `python3.withPackages(jeepney,pytest)` | ✓ WIRED | 独立実行で `pytest --version` 相当がdevShell内で機能することを確認（テスト実行自体が成功） |
| `e2e/fixtures/mini-dict.skk` | E2Eテストの期待値 | `sekka-dict-tool convert` → sled DB → `SekkaContext` | ✓ WIRED | 記号・数字・大文字規則の全テストが実際のミニ辞書引きに依存し、成功している |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| FR-001 | 02-01, 02-02, 02-06 | ローマ字→ローカル辞書変換、Ctrl-J遅延コミット、入力形分岐 | ✓ SATISFIED | SC1/SC4/SC5のE2E実測で確認 |
| FR-002 | 02-04 | Sekka大文字規則の解釈 | ✓ SATISFIED | SC1の4パターンE2E実測 |
| FR-003 | 02-01, 02-05, 02-06 | キー操作による候補選択、文字キー範囲（記号・数字含む） | ✓ SATISFIED | SC3/SC4のE2E実測、ハイフンの三者一致回帰テスト |
| FR-014 | 02-01, 02-04 | Sekka独自ローマ字かな変換規則 | ✓ SATISFIED | `ra-men`→`らーめん`の回帰テスト、大文字4パターンのE2E |

REQUIREMENTS.md を確認した結果、Phase 2 にマッピングされている要件ID（FR-001, FR-002, FR-003, FR-014）と、7本のPLANが宣言した `requirements` フィールドの合計集合が完全に一致しており、ORPHANED要件は無い。REQUIREMENTS.md 上のステータスはすでに `Complete` と記載されているが、本検証で独立に再確認した内容と矛盾しない。

### Anti-Patterns Found

このフェーズが変更・新規作成した全ファイル（`libsekka/src/{capi,conversion,romaji}.rs`、`e2e/*.py`、`flake.nix`、`e2e/pytest.ini`、`.planning/config.json`）を `TBD|FIXME|XXX|TODO|HACK|PLACEHOLDER` でスキャンした結果、該当なし。stub化されたハンドラ・空実装・xfail/skipマーカーも無し。

**唯一の懸念（WARNING、フェーズゴールをブロックしない）:** `02-REVIEW.md`（commit `6152787`）が `status: issues_found`（critical 1・warning 4・info 1）を報告している。全6件が新規 `e2e/` ハーネスと `flake.nix` に限定されており、production コード（libsekka/fcitx5-sekka）には0件。

- **CR-01 (critical)**: `e2e/conftest.py` の `isolated_fcitx5` が起動待ちで `TimeoutError` 以外の例外（DBus接続エラー等）を捕捉しないため、その経路では `_terminate_process` が一度も呼ばれず、隔離fcitx5プロセスが未終了のまま残り得る。`_terminate_process` 自身の terminate→wait→kill の実装（02-03 must-have "Pitfall 5"）は正しく、通常の成功/タイムアウト経路では機能する（本検証の独立実行でも孤児プロセスは残らなかった）。ただし稀な例外経路は未対処のまま。
- WR-01〜04（`dbus-daemon`のdevShell未宣言、`drain_all`の絶対タイムアウト欠如、stdout pipeデッドロックリスク、隔離バスポリシーの緩さ）、IN-01（docstringの参照先誤り）。

これらは02-CONTEXT.mdのスコープノート（「実デスクトップへの接続」「隔離バス/HOME/XDG_*からの逸脱」の回避）の主眼には抵触しておらず、いずれもテストハーネス自身の堅牢性に関するものであり、ROADMAP Phase 2のSC1〜SC6（コア変換フローの正しさ）のいずれの充足にも影響しない。ただし、`02-REVIEW.md` の `status: issues_found` に対応するフォローアップTODO（`.planning/todos/pending/` への記録）がまだ作成されていない点は、プロセス上の未クローズ事項として指摘する。

### Human Verification Required

なし。SC1〜SC6すべてが自動テスト（3層）と本検証セッションでの独立再実行の両方で機械的に確認できており、視覚確認・実機UATが必要な項目は無い（waylandim固有の挙動はD-44によりPhase 01.2で実機VERIFIED済みとして本フェーズのスコープ外）。

### Gaps Summary

Gapなし。ROADMAP Phase 2のSC1〜SC6すべてが、SUMMARY.mdの主張どおりに実装され、かつ本検証セッションでの独立実行（`cargo test`・`ctest`・`pytest e2e/`・`clippy`・`fmt`）でも再現された。Wave 3（02-04/05/06）はproductionコードを一切変更せず不具合ゼロを報告し、02-07がその事実を確認して3層フェーズゲートを再実行した、という経緯もgit diffで裏付けられた。

唯一のフォローアップ候補は、02-REVIEW.mdのCritical/Warning findings（特にCR-01のプロセスリーク経路）に対する修正todoが未作成であること。これはPhase 2のSC1〜SC6の達成を妨げないためgapには分類しないが、次フェーズ着手前に `.planning/todos/pending/` へ記録するか、明示的に許容する判断をすることを推奨する。

---

_Verified: 2026-09-23_
_Verifier: Claude (gsd-verifier)_
