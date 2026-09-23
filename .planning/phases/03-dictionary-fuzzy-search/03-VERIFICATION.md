---
phase: 03-dictionary-fuzzy-search
verified: 2026-09-23T23:45:00Z
status: gaps_found
score: 5/6 truths verified (Success Criteria 1-5); Success Criterion 6 failed as literally worded
covered_files:
  - ".planning/REQUIREMENTS.md"
  - ".planning/ROADMAP.md"
  - ".planning/codebase/CONCERNS.md"
  - ".planning/codebase/STRUCTURE.md"
  - ".planning/config.json"
  - ".planning/phases/03-dictionary-fuzzy-search/03-01-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-01-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-02-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-02-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-03-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-03-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-04-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-04-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-05-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-05-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-06-PLAN.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-06-SUMMARY.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md"
  - ".planning/phases/03-dictionary-fuzzy-search/03-REVIEW.md"
  - ".planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md"
  - ".planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md"
  - "e2e/conftest.py"
  - "e2e/pytest.ini"
  - "e2e/test_dict_error_e2e.py"
  - "e2e/test_dict_load.py"
  - "e2e/test_full_dict_latency.py"
  - "e2e/test_fuzzy_search.py"
  - "e2e/test_no_network.py"
  - "fcitx5-sekka/test/dict_error_test.cpp"
  - "libsekka/bin/sekka-dict-tool.rs"
  - "libsekka/src/dictionary/dict_format.rs"
  - "libsekka/src/fuzzy.rs"
covered_digest: "v1:sha256:08e181f60f7f3048233af6453318fc77bbc28dc3ad707bf24339d9fd449ec87d"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Success Criterion 6: 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである"
    status: failed
    reason: >
      文字どおりには満たされていない。03-02で赤スタートとして固定した訓令式ローマ字
      `Konnitiha`（→「今日は」に届かない、D-82）は、03-05のTask 1で本家調査つきの根本原因
      （索引側は正準ヘボン1本、本家はJW層に加えSymSpell層で拾っている。我々はD-58で
      SymSpellをDeferredにしたためこの安全網を持たない）まで確定し、Task 2のcheckpoint:decision
      で人間が④（SymSpell第2層をDeferredから引き上げる）を選んだが、**実装はこのフェーズ内で
      行われず**、人間の追加判断により独立した「Phase 3.1」へ切り出された。`e2e/test_fuzzy_search.py`
      の`Konnitiha`テストは`xfail(strict=True)`のまま（`skip`への格下げなし）で赤く残っている。
      これは意図的で十分に記録された判断（checkpoint:decision・WINDOWS.md id2=open・
      引き渡しtodo）であり、隠蔽ではない。しかし (a) ROADMAP.md のSC6本文は「すべて修正され」
      のままで、FR-016がv2へ移管された際のような取り消し線・再スコープの編集を受けていない、
      (b) Phase 3.1はまだROADMAP.mdに挿入されていない（ロードマップCRUDは別工程扱い）、
      (c) 03-06-SUMMARY.md自身が「成功基準6...充足」と述べているが、これは「原因特定と
      方針決定までを完了」という人間が定義した縮小版の充足であり、ROADMAP.mdの文言どおりの
      充足ではない。検証者として、文言どおりの基準と実態の間のこのギャップを緑色に丸めず、
      人間の明示的な受理（override）または ROADMAP.md 側のSC6文言改訂のいずれかを求める。
    artifacts:
      - path: "e2e/test_fuzzy_search.py"
        issue: "test_訓令式_Konnitihaの第1候補が今日はになる が xfail(strict=True) のまま（意図的、正しい状態だが「1〜5がすべて修正済み」ではない）"
      - path: ".planning/ROADMAP.md"
        issue: "Phase 3 Success Criterion 6 の文言が「検証で発見した不具合はすべて修正され」のままで、D-82/Konnitihaの縮小クローズを反映した改訂を受けていない"
    missing:
      - "Phase 3.1をROADMAP.mdへ正式に挿入し、SC6の文言（またはFR-011の記述）をKonnitiha/SymSpellをスコープ外として明示する形に改訂する。あるいは"
      - "このVERIFICATION.mdのfrontmatterにoverrides エントリを人間が追記し、D-82の縮小クローズ（原因特定＋方針決定＋Phase 3.1への引き渡しをもってSC6充足とみなす）を明示的に受理する"
      - "REQUIREMENTS.mdのFR-011 Statusを、Phase 3.1完了までPendingへ戻すか、上記のいずれかの受理を条件に現状のCompleteを維持するかを人間が決める"
---

# Phase 3: 辞書・あいまい検索検証 Verification Report

**Phase Goal:** マスター辞書が正しく読み込まれ、タイプミスを含む入力にもあいまい検索で適切な候補が提示され、辞書障害時もユーザー操作がブロックされない
**Verified:** 2026-09-23T23:45:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## 総括（先に結論）

Phase 3の実体（E2Eハーネスの拡張5ファイル・`conftest.py`拡張・コードレビュー1件の修正）は
**質・裏取りの密度ともに高い**。ROADMAP Success Criteria 1〜5は、SUMMARY.mdの記述を鵜呑みに
せず、検証者自身が現在のHEADで`cargo test`・`ctest`・`pytest`の3層を独立に再実行し（下記
「独立再実行」節）、いずれも実測で確認した。CR-01（`sekka_session_factory`のビルド鮮度チェック
欠落）は`33e682c`で修正済みであることをdiffで確認し、修正後の状態で3層すべてが緑であることも
自ら再実行して確かめたため、CR-01修正前に得られていた個々のプラン内測定値がこの検証の結論を
左右することはない。

一方、**Success Criterion 6（発見した不具合はすべて修正され、1〜5が再検証済みである）は、
文字どおりには満たされていない**。D-82（訓令式ローマ字`Konnitiha`の不到達）は、本家調査に基づく
原因特定と、人間による方針決定（④SymSpell第2層の引き上げ）までは完了したが、**実装はこの
フェーズで行われず**、独立した「Phase 3.1」へ切り出された（まだROADMAP.mdには挿入されていない）。
`e2e/test_fuzzy_search.py`の該当テストは`xfail(strict=True)`のまま赤く残る。これは意図的で
十分に記録された判断であり隠蔽ではないが、ROADMAP.mdのSC6の文言そのものは未改訂であり、
03-06-SUMMARY.mdが「成功基準6...充足」と述べているのは人間が定義した**縮小版**の充足であって、
文言どおりの充足ではない。この不一致を緑色に丸めず、`gaps_found`として報告する。

## Goal Achievement

### Observable Truths（ROADMAP Success Criteria 1〜6）

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC1: ビルド時にSKK-JISYO.Lから生成されたマスター辞書がロードされ、かな漢字変換に使用される（`-DSEKKA_BUILD_DICT=ON`明示） | ✓ VERIFIED | `e2e/test_dict_load.py::test_CMakeが生成したマスター辞書がロードされ変換に使われる`を検証者が独立に再実行し合格を確認。`cmake_master_dict`フィクスチャ（`e2e/conftest.py:367-465`）はソースコードを読んで確認済み — `tmp_path_factory.mktemp`で作った**空の**ビルド・installディレクトリに対し`-DSEKKA_BUILD_DICT=ON`で`cmake`構成→`sekka-dict`/`sekka-module`をビルド→`master-dict.db`を生成する経路であり、既存キャッシュや既存生成物の再利用は無い。**ただし** 文字どおりの「クリーンなワークツリー」（`git worktree`の新規切り出し）ではなく、既存ワークツリー内の新規ビルドディレクトリで代替している（03-01-SUMMARY.mdが理由を明記: 別ワークツリーだと`cargo cinstall`からやり直しになりSC1が測りたい「CMake辞書生成統合」以外の要因で落ちうるため）。生成物の再利用が無いという実質は満たされているが、文言との差分として記録する |
| 2 | SC2: タイプミスを含むローマ字入力に対しJaro-Winklerあいまい検索で意図した候補が提示される（代表的な数件をE2Eで確認） | ✓ VERIFIED | `e2e/test_fuzzy_search.py`を検証者が独立に再実行。D-83の6類型のうち5件（転置`Nihogno`→日本語、訓令式`Kanzi`→漢字、撥音重複`Nihonngo`→日本語、脱落`Henka`、途中停止`Shizengengos`）が合格。SC2の文言は「代表的なタイプミス**数件**」であり全類型の充足を要求していないため、6件目（`Konnitiha`）が`xfail(strict=True)`であることはSC2自体を失敗させない（ただしSC6は失敗させる。下記truth 6） |
| 3 | SC3: 辞書が見つからない/開けない/壊れている場合でも入力操作がブロックされず、3種別がC ABI経由で識別できる（通知はPhase 5対象外） | ✓ VERIFIED | 両半分を確認。(a) 3種別の識別: `fcitx5-sekka/test/dict_error_test.cpp`の`NotFoundPath`/`UnreadableFile`/`CorruptHeader`3ケースを`ctest`で検証者が独立に再実行し3/3合格。(b) 非ブロック確認: `e2e/test_dict_error_e2e.py`（辞書無し・壊れているの2ケース、D-90により権限ケースはE2E対象外でctestに一任）を独立に再実行し2/2合格。`_assert_blocks_nothing`が`send_text`全キーのhandled=True・`UpdateFormattedPreedit`/`CommitString`の到達・`session.proc.poll() is None`の3点で多重に検証している（コード読取りで確認） |
| 4 | SC4: 変換処理中に外部ネットワーク通信が発生しない（静的監査＋動的strace確認の二段） | ✓ VERIFIED | `e2e/test_no_network.py`を独立に再実行し2/2合格。静的監査（`cargo tree`の禁止クレート集合との交差判定）と動的確認（`strace -f -e trace=socket,connect`配下起動）の両方を確認。動的確認には観測成立ガード（`all_socket_lines`が空なら`pytest.fail`）が実装されており、ログが空のまま黙って緑になる経路が無いことをソースで確認した |
| 5 | SC5: フル辞書（175,789キー）でもCtrl-JのE2E遅延が100ms以下である | ✓ VERIFIED | `e2e/test_full_dict_latency.py`を独立に再実行し3/3合格（ウォーム定常Nihongo/Kanji・コールド初回）。03-04-SUMMARY.mdの実測（中央値0.64〜1.70ms、最大2.05ms、コールド初回0.746ms）はいずれも100ms未満。RSS実測（28,628kB）はPROJECT.mdの20MB制約を超過しているが、D-87の決定によりSC5自体の合否対象ではなく（SC5は遅延のみを問う）、解釈確定は`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`としてPhase 5へ正しく`status: pending`のまま送付されている（「解決済み」への誤ラベルなし） |
| 6 | SC6: 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである | ✗ FAILED | D-82（`Konnitiha`不到達）は原因特定・人間の方針決定（④SymSpell引き上げ）までで止まり、**実装は本フェーズ内で行われず**Phase 3.1（未挿入）へ切り出された。`e2e/test_fuzzy_search.py`の該当テストは`xfail(strict=True)`のまま。「すべて修正され」の文言を満たしていない。人間による意図的・記録済みの縮小判断ではあるが、ROADMAP.mdのSC6文言は未改訂であり、03-06-SUMMARY.mdの「成功基準6...充足」という自己申告は縮小版の充足を指しているに過ぎない。詳細は上記「総括」とgapsセクション参照 |

**Score:** 5/6 truths verified（SC1〜5）。SC6は上記理由でFAILED。

### 独立再実行（このセッションで検証者自身が実行した結果）

CLAUDE.mdの規約どおり隔離fcitx5環境を用い、実デスクトップのfcitx5には一切触れていない。

| レイヤ | コマンド | 結果 |
|---|---|---|
| Rust unit | `cd libsekka && cargo test --release` | `268 passed; 0 failed`（`sekka` lib）+ `17 passed; 0 failed`（`sekka-dict-tool` bin） |
| C++ (ctest) | `ctest --test-dir fcitx5-sekka/build --output-on-failure` | `100% tests passed, 0 tests failed out of 21` |
| E2E (pytest) | `cd e2e && pytest -ra` | `80 passed, 1 xfailed in 60.35s`（xfailは`Konnitiha`、意図どおり） |

実行前に`find libsekka/src fcitx5-sekka/src -newer .sekka-prefix/lib64/fcitx5/sekka.so`でソースが
ビルド成果物より新しくないことを確認し、`git status --porcelain`で追跡対象ファイルに変更が無い
（tree clean）ことも確認した。CR-01修正（`sekka_addon_fresh`依存の追加、commit `33e682c`）は
`git show 33e682c`のdiffで存在を確認済みであり、上記の再実行はその修正が有効な状態（現在の
HEAD）で行われている。したがって、CR-01修正**前**に個々のプラン内（03-01〜03-04）で得られていた
測定値がstaleなsekka.soに対するものだった可能性は、この独立再実行の結果によって実質的に
上書き・再確認されている。

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `e2e/test_dict_load.py` | SC1: フル辞書ロードとCMake生成物ロードの2経路 | ✓ VERIFIED | 2テストとも存在・独立再実行で合格 |
| `e2e/test_fuzzy_search.py` | SC2: D-83の6類型 | ✓ VERIFIED（5緑+1xfail） | 意図どおりのxfail 1件を含め6テスト全て存在 |
| `e2e/test_dict_error_e2e.py` | SC3後半: 非ブロック確認2件 | ✓ VERIFIED | 2テストとも存在・合格 |
| `fcitx5-sekka/test/dict_error_test.cpp` | SC3前半: 3種別識別 | ✓ VERIFIED | 3ケースとも存在・ctestで合格 |
| `e2e/test_no_network.py` | SC4: 静的+動的の二段 | ✓ VERIFIED | 2テストとも存在・合格。観測成立ガード実装確認済み |
| `e2e/test_full_dict_latency.py` | SC5: ウォーム2件+コールド1件+RSS記録 | ✓ VERIFIED | 3テストとも存在・合格 |
| `.planning/config.json` (`workflow.test_command`) | D-80: 3層を1コマンドへ統合 | ✓ VERIFIED | `(cd libsekka && cargo test) && ctest ... && (cd e2e && pytest)`。`-m "not fulldict"`フィルタは埋め込まれていない（全フル辞書テストが自動ゲート対象） |
| `.planning/todos/pending/symspell-second-layer-for-kunreisiki-fuzzy-match.md` | D-82の引き渡しtodo | ✓ VERIFIED（存在・内容充実） | `status: pending`、4案比較・回帰リスク・本家参照箇所まで詳細に記録 |
| `.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md` | D-87のRSS制約解釈todo | ✓ VERIFIED（存在・`status: pending`のまま） | 「解決済み」への誤ラベルなし |

### Key Link Verification

| From | To | Via | Status | Details |
|---|---|---|---|---|
| `e2e/conftest.py::sekka_session_factory` | `e2e/conftest.py::sekka_addon_fresh` | ビルド鮮度チェックの依存注入 | ✓ WIRED | CR-01修正（`33e682c`）により依存追加済み。diffで確認 |
| `e2e/conftest.py::cmake_master_dict` | `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` | `-DSEKKA_SKKJISYO_SOURCE`引き渡し＋SHA256照合 | ✓ WIRED | ソース読取りで確認 |
| `e2e/test_dict_error_e2e.py` | `fcitx5-sekka/src/sekka.cpp`（`access(W_OK)`ガード） | 壊れた辞書ファイルを0444にしてから渡す | ✓ WIRED | CR-01対策ガードを回避する正しい手順がコメントと実装の両方で確認できる |
| `e2e/test_no_network.py` | `strace`ログ | 観測成立ガード（`all_socket_lines`空ならfail） | ✓ WIRED | ソース確認済み。黙って緑になる経路が無い |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| FR-005 | 03-01, 03-06 | KVS形式辞書のロード・不変フォーマット | ✓ SATISFIED | SC1で実機検証済み。REQUIREMENTS.md上もComplete（03-06で書き戻し）。既知の未解決不具合なし |
| FR-009 | （どのPLANのfrontmatterにも `requirements: [FR-009]` は無い。意図的） | 辞書ロードエラーの通知（三相要件） | **Pending のまま**（正しい） | REQUIREMENTS.md確認: `- [ ] **FR-009**`・Statusセル`Pending`とも無変更。Phase 02.1（検知実装）→本フェーズ（検知の実機検証、SC3で確認）→Phase 5（提示）の三相のうち、提示が未着手のため`Pending`が正しい。誤ってComplete化されていないことを確認した |
| FR-010 | 03-03, 03-06 | ローカル完結・外部通信なし | ✓ SATISFIED | SC4で実機検証済み。REQUIREMENTS.md上もComplete |
| FR-011 | 03-02, 03-05, 03-06 | Jaro-Winklerあいまい検索・タイプミス対応 | ⚠️ **要人間判断** | REQUIREMENTS.md上はComplete化されているが、FR-011自身のスコープ内に既知の未解決不具合（`Konnitiha`、D-82、xfail(strict=True)のまま）がある。SC6の未充足と同一の根。「JW実装自体は正しく動いており、1類型だけが本家同様SymSpellを要する」という限定的な解釈ならComplete相当だが、「タイプミス・文字転置にも適切な候補を提示する」という文言を字義どおりに読むなら未充足ケースが現存する。人間の判断（override受理かPending差し戻しか）を推奨する |
| FR-015 | 03-01, 03-06 | ビルド時マスター辞書生成・同梱 | ✓ SATISFIED | SC1で実機検証済み（CMake生成物経路）。REQUIREMENTS.md上もComplete |

**Orphaned requirements:** なし（REQUIREMENTS.mdのTraceability表でPhase 3にマップされる5件（FR-005/FR-009/FR-010/FR-011/FR-015）が、いずれかのPLAN frontmatterまたは明示的な意図的除外（FR-009）でカバーされている）。

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| `e2e/test_fuzzy_search.py` | ~98 | `test_訓令式_Kanziの第1候補が漢字になる`のdocstringが「これが通るのは`zi`/`ji`が長さの変わらない1文字差だからにすぎない（D-82）」という**03-05 Task 1で事実誤りと判明した**説明を更新していない（正しい経路はJWではなく、かな変換後の完全一致）。`03-CONTEXT.md`のD-82直後には訂正が追記されているが、このテストファイル側のdocstringは古いまま | ℹ️ Info | テストの正当性・合否には影響しない（アサーション自体は正しい）。将来の読者を誤誘導しうるドキュメント上の瑕疵 |
| `03-06-SUMMARY.md` | Deviations節 | 「同一プランを独立に実行していた並行セッションとの衝突」という診断。ユーザー側の調査では`/proc/<pid>/cwd`が他のClaudeプロセスは無関係な3つの別リポジトリで動作していたことを示しており、この診断は誤りだった可能性が高いと申し送られている | ℹ️ Info | 実害（データ損失・内容矛盾）は無かったとSUMMARY自身も記録しており、Phase 3のgit履歴は線形でtreeもclean（本検証でも確認済み）。誤った原因診断がアーティファクトに残っている点のみを記録し、後続フェーズが同じ誤診断を前提にしないよう申し送る |

TBD/FIXME/XXX/TODO/HACK/PLACEHOLDERパターンは、本フェーズで変更された全ファイル（`e2e/*.py`、`libsekka/src/fuzzy.rs`、`libsekka/src/dictionary/dict_format.rs`、`libsekka/bin/sekka-dict-tool.rs`、`.planning/config.json`、`.planning/codebase/{CONCERNS,STRUCTURE}.md`）に1件も検出されなかった。

### Behavioral Spot-Checks / Probe Execution

Probe（`scripts/*/tests/probe-*.sh`）はこのプロジェクトに存在しないため対象外（Step 7c: SKIPPED — no probe scripts found）。

Behavioral spot-checksは上記「独立再実行」節の3層フルラン（`cargo test` / `ctest` / `pytest`）で代替した。各レイヤ1回のみ実行（ワークスペース全体テストコマンドの多重実行はしていない）。

### Human Verification Required

なし。SC1〜SC5はすべて検証者自身の独立再実行と静的なコード確認で裏取りできた。SC6の未充足は
「不確実だから人間に聞く」ケースではなく、証拠に基づき明確にFAILEDと判定できるため、
`human_needed`ではなく`gaps_found`として報告する（決定木の優先順位どおり）。ただし、gapsの
「missing」に記載したとおり、**このgapの解消方法（Phase 3.1のROADMAP挿入／SC6文言改訂／
overrideの明示的受理のいずれか）を選ぶこと自体は人間の意思決定が必要**である。

### Gaps Summary

Phase 3が生み出したE2E資産・修正（CR-01対応含む）そのものは高品質で、ROADMAP Success Criteria
1〜5は実測で裏付けられている。唯一の未充足はSuccess Criterion 6の文言（「発見した不具合は
すべて修正され」）で、D-82（`Konnitiha`）1件が意図的に未修正のまま次フェーズ（Phase 3.1、
未挿入）へ送られていることに起因する。この判断自体は人間が下した正当なスコープ管理判断であり、
プロセスとしての透明性（checkpoint:decision記録、WINDOWS.md id2=open、引き渡しtodo）も十分だが、
ROADMAP.mdのSC6文言・REQUIREMENTS.mdのFR-011 Statusのいずれもこの縮小を正式には反映していない。
この検証はその不一致をそのまま報告し、解消方法の選択を人間に委ねる。

**This looks intentional.** 人間が明示的にこの縮小クローズを受理する場合、次のoverrideを
本VERIFICATION.mdのfrontmatterに追記することで解消できる:

```yaml
overrides:
  - must_have: "Success Criterion 6: 検証で発見した不具合はすべて修正され、上記1〜5が再検証済みである"
    reason: "D-82(Konnitiha)は本家調査つきで根本原因を特定し、人間がcheckpoint:decisionで方針(④SymSpell第2層の引き上げ)を確定した。実装はスコープが検証フェーズを超えるため独立したPhase 3.1へ意図的に切り出した(xfail(strict=True)を維持、skipへの格下げなし、WINDOWS.md id2で追跡)。SC6は「原因特定と方針決定までの完了」として縮小した形で受理する。"
    accepted_by: "<human name>"
    accepted_at: "<ISO timestamp>"
```

---

_Verified: 2026-09-23T23:45:00Z_
_Verifier: Claude (gsd-verifier)_
