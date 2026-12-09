# Review — wave 3, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

Inspection mode: immutable patch — 渡された sidecar はレビュー基点 3edfb0a3b218c8d1d8bc49d0694704a6ac5d6c2f（後の wave を含む結合の checkout）なので、T006 の landing 601bc08c4d9ff7b25755fcb2ebccfc0b8534535c の不変のオブジェクトを `git show --format=fuller --stat --patch 601bc08` と `git diff 1c00c65 601bc08`、`git show 601bc08:<path>` で直接見た。同一性: (a) `601bc08^` = 1c00c65c076ce15e7656ebab6949d66216f0965f が task ファイルの `base` と一致。(b) 判定に使ったファイルはすべて landing commit の blob（`git show 601bc08:<path>`）から読み、結合の checkout の内容（後の wave で `tsf-testhost/src/host/mod.rs`・`script.rs`・`main.rs`・`ci.yml`・`manual-check.md` などが変わっている）は証拠にしていない。Verify の証拠は T006 の `## Log` の orchestrator Verify と regression Verify（T002・T004・T005）で、すべて `pass, exit 0`（sidecar gsd-path-verify/task-t006-verify）。Verify は再実行していない。build recovery（INTENT の訂正 C3・C4、2026-12-09）の後の再レビューで、以前の `build-recovery-66a4e59…/review/wave-3.cycle1.md` は参考のみとした。

## T006 — TSF を通すテスト用ホストの spike をゲートに入れない CI ジョブで回し、手順書に前提の記録の節を作る: pass

- ✅ T006/AC1 — `windows-sekka/docs/manual-check.md`（601bc08、旧 126 行目の後に 24 行を追記のみ）に `## 前提の記録` があり、表の列は `| id | 前提 | 確かめ方 | 結果 | 根拠（CI の run の URL・手順書の行） | 作り直した決定と理由 |`。行 A1（Windows での libsekka のテスト、`libsekka-windows`、sled・memmap2・`is_lock_contention`）、A2（メモ帳・Edge の読み込み、SC2〜SC4 の行）、A3（パイプと AppContainer、`windows-sekka` ジョブ）、A4（`[SPIKE] child-token`）、A5（Test 段 TRUE・本番段 pfEaten=FALSE と順序、SC3・SC5-1・SC5-2・E7 の行）、A6（Ctrl・Alt、SC5-3・SC5-4）、A7（`windows-sekka-tsf` の `[TSF-HOST] summary`、ゲートに入れたか）、A8（Defender・SmartScreen）が SC10 の8つの前提に1つずつ対応する。結果の欄はすべて空（作者が書く）。前置きが結果の値・根拠・「作り直した決定と理由」（program SYNTHESIS のどの決定をどう作り直したかと理由、「崩れた前提を記録せずに決定を変えてはならない」）と、同じ表を PR に貼ることを説明する。A1・A3・A4 の根拠の欄の CI の観測は「観測」と明記され、結果の欄を先取りしていない。既存の行は差分に無い（追記のみ）。orchestrator Verify の grep（見出し、A1〜A8、`libsekka-windows`、`[SPIKE] child-token`、`[TSF-HOST] summary`、Defender、SmartScreen、作り直した決定と理由）: pass、exit 0。
- ✅ T006/AC2 — `.github/workflows/ci.yml` の差分は最後の既存ジョブの下への追記のみ（hunk `@@ -209,3 +209,41 @@`）で、`windows-sekka-tsf`（name「windows-sekka TSF test host (spike, not a gate)」、`runs-on: windows-latest`、`continue-on-error: true`、working-directory `windows-sekka`、`cargo build --workspace --release --locked`、`regsvr32 /s` で `target\release\sekka_tip.dll` を登録し終了コードを確かめる、`target\release\sekka-tsf-testhost.exe` を実行、`if: always()` の手順で `regsvr32 /s /u`）を足す。`on:` と既存ジョブは変わらない（Verify の Python が 205d4f2 と比べて assert）。テスト用のマスター辞書とサーバの起動はホストの中（`host/mod.rs` の辞書の書き出しと `sekka_tip::launch::launch_server`、Hello を待つ）で、Approach の「テスト用ホストか小さな手順で作る」の範囲。`test_public_workflows.py` は orchestrator Verify で通過（exit 0）。
- ✅ T006/AC3 — landing の `tsf-testhost/src/host/mod.rs`: `ActivateProfile(... TF_IPPMF_FORPROCESS)`（280〜289 行）と `GetActiveProfile`（294 行）で `CLSID_TEXT_SERVICE`・`GUID_PROFILE` を有効にして確かめ、各打鍵を `ITfKeystrokeMgr` の `TestKeyDown`→`KeyDown`（399〜404 行）、`TestKeyUp`→`KeyUp`（413 行〜）で流す。`script.rs` は `RUNS = 5`（12 行）、`run_line` が `[TSF-HOST] run <n>: ok|fail <理由>`、`summary_line` が `[TSF-HOST] summary ok=<n> fail=<m>`（94〜104 行、単体テスト `report_lines`・`the_script_types_kanji_then_ctrl_j_then_enter`・`lparam_carries_the_scan_code_and_the_release_bits`）。Linux の `main` は「runs on Windows only」で失敗を返す。`unsafe` は COM・Win32 の呼び出しだけで、`host/mod.rs` 26 箇所・`host/store.rs` 6 箇所すべての直前に `// SAFETY:` がある。orchestrator Verify: `cargo fmt --check`、clippy（ホストと `--target x86_64-pc-windows-msvc`、`-D warnings`）、`cargo test --workspace`（`sekka_tsf_testhost` の単体テストを含む）が pass、exit 0。T004・T005 の regression Verify も pass、exit 0。
- ✅ T006/IF1 — `tools/tests/test_public_workflows.py::test_root_ci_jobs` の期待が `["libsekka", "fcitx5-sekka", "commitlint", "tools-tests", "e2e", "nix", "libsekka-windows", "windows-sekka", "windows-sekka-tsf"]` になり（317〜321 行）、ci.yml のジョブの並びと一致。既存の6つのジョブと `on:` は不変（AC2）。
- ✅ T006/IF2 — `sekka-server` の契約は使うだけで変えていない: ホストは自分のフォルダ（CI の release ビルドで `target/release/`）の `sekka-server.exe` を契約の引数 `--master-dict`・`--user-dict` で起こす。`windows-sekka/server` 配下は差分に無い。
- ✅ T006/IF3 — `sekka_tip::CLSID_TEXT_SERVICE`・`sekka_tip::GUID_PROFILE` と `target\release\sekka_tip.dll` を使い、手順書の末尾に `| <id> |` で始まる行 A1〜A8 の `## 前提の記録` を足し、T005 の SC・E・N の行は変えていない。`windows-sekka/tip` 配下は差分に無い。

Warnings (non-blocking):
- テスト用ホストはこの task の Verify では Windows で実行されていない（Windows 専用のコードは x86_64-pc-windows-msvc の clippy でコンパイルのみ）。初めての実行はゲートに入れない `windows-sekka-tsf` ジョブで、PLAN の Wave 3 の設計どおり。AC3 の Windows での動作はコードの読みで判定した。
- A3 の行の文言「Medium のサーバへ名前付きパイプでつながる」は訂正 C3 の前の E11（Medium だけがサーバを起こす）を前提にしている。C3 で High（昇格したアプリを含む）の TIP もサーバを起こすようになり、PLAN.md `## Wave 6` の T011 がその判定を直す。A3 の前提（AppContainer の中の TIP からサーバへつながる）自体は変わらないので、行の文言は作者が結果を書くときに合わせればよい。A5 が参照する手順書の行 E7 の期待は訂正 C4 により Wave 6 の T012 が直す（参照先の行 id は変わらない）。

Contract violations (blocking):
- none。変更したパス: `.github/workflows/ci.yml`、`tools/tests/test_public_workflows.py`、`windows-sekka/Cargo.toml`、`windows-sekka/Cargo.lock`、`windows-sekka/docs/manual-check.md`、`windows-sekka/tsf-testhost/**`（すべて `files` の中）と task ファイル。task ファイルは `status`・`agent`・`base` と追記のみの Log 以外は変わっていない。

## Intent coverage

### SC10 — この milestone の最初に確かめた前提の結果（Windows での libsekka のテスト、メモ帳と Edge での読み込み、パイプと AppContainer、AppContainer から起こした子のトークン、素通しと順序、Ctrl・Alt のキー、TSF のテスト用ホストの安定性とゲートに入れたか、Defender・SmartScreen の反応）が milestone の記録（手順書・PR）に残り、決定を作り直したものはその理由が残っている。: pass
- ✅ 記録の場所が手順書（`windows-sekka/docs/manual-check.md` の `## 前提の記録`）にあり、A1〜A8 が SC10 の8つの前提に1対1で対応し、結果・根拠・作り直した決定と理由の列があり、同じ表を PR に貼ることを求めている。N10（criterion SC10、崩れた前提を記録せずに黙って決定を変える）: 前置きが「崩れた前提を記録せずに決定を変えてはならない」と書き、作り直した program SYNTHESIS の決定と理由を書かせる。E16 は dismissed。PLAN の証拠の出どころ（156〜158 行）により、結果の記入は作者の操作で agent の task にしないため、この wave では結果の欄が空であることを否としない。PR 側の記録と記入済みの結果は final review で確かめる。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: TSF のテスト用ホストは Windows で未実行（初回は `windows-sekka-tsf` の run）。A3 の文言は C3 前の「Medium のサーバ」で、Wave 6 の T011 後に作者が結果の記入時に合わせるとよい。A1〜A8 の結果の欄は final review 前に作者が埋める必要がある。
