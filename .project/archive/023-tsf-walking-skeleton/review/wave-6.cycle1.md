# Review — wave 6, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

検査の形: immutable patch。review の sidecar（review base 726ea9c742f70c62fe32a619e7f69ad2a58d059e、clean）で、記録したコミットを `git show`・`git diff` で直接見た。同一性: (a) T011 の landing d5ad1048084e1ae300a430941e154af759add994 の親は caaa9c9dc8a3e23a5fe2d502581bf4bd14fc98ac、T012 の landing 524479247bbc8204d2370b937b5e6e51e26e13df の親は 81491960c74f390eade2d05fe664df93c1d0454e で、どちらも task file の `base` と一致。(b) `git diff --stat <landing> HEAD` が T011 の宣言ファイル（`windows-sekka/tip/src/start_policy.rs`・`windows-sekka/tip/src/launch.rs`）でも T012 の宣言ファイル（`windows-sekka/docs/manual-check.md`）でも空で、review base の blob は landing の blob と同じ。Verify は orchestrator の記録（各 task の Log と `.project/build/verify-ledger.jsonl` の両 commit の `result: pass`、`exit_code: 0`）を証拠とし、再実行していない。直す対象は `.project/plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/PATCH-FINDINGS.md` の P001（T012）・P002（T011）。

## T011 — TIP のサーバの起動判定を「AppContainer でなく整合性が Medium 以上」に改め、High（昇格したアプリを含む）の TIP からもサーバを起こす（P002、C3）: pass

- ✅ T011/AC1 — `windows-sekka/tip/src/start_policy.rs:32-34` の `may_start_server(integrity_rid: u32, is_app_container: bool) -> bool` は形を変えず本体が `!is_app_container && integrity_rid >= MEDIUM_RID` で、`(MEDIUM_RID..HIGH_RID)` の上限は消えた（diff `@@ -23,9 +27,10 @@`）。関数とモジュールに `#[cfg(windows)]` は無い。`launch.rs` の diff は `this_process_may_start_server` の doc の3行だけで、`token_level` と `unsafe` のブロック（各ブロックの直前に `// SAFETY:`、`launch.rs:49-76`）は不変、`TokenElevationType` は読まない。整合性が読めないときは `None => false` のまま（E11「整合性を読めないときは起こさない」）。テスト（`start_policy.rs:76-111`）: `e11_a_medium_tip_starts_the_server`（`MEDIUM_RID`・`MEDIUM_PLUS`・`HIGH_RID - 1`）、`e11_a_high_tip_starts_the_server`（`HIGH_RID`・`HIGH_RID + 0x100`）、`e11_system_and_above_tips_start_the_server`（`SYSTEM`・`PROTECTED`）、`e11_low_and_untrusted_tips_do_not`（`UNTRUSTED`・`LOW`・`MEDIUM_RID - 1`）、`e11_an_app_container_tip_does_not_at_any_level`（`LOW`〜`SYSTEM` で `true` を渡す）、`e11_one_start_per_interval` は不変。`e11_a_high_tip_run_as_administrator_does_not` は無い。ledger の T011 の stdout に `running 6 tests` と6件すべて `ok`。UAC の切れた VM での SC6-1〜SC6-3 の取り直しと Windows CI のログは AC の文言どおり作者の記録が証拠で、この review の範囲外（INTENT C2）。
- ✅ T011/AC2 — orchestrator Verify（sidecar task-t011-verify、exit 0、ledger `result: pass`）が `cargo fmt --all --check`、ホストと `x86_64-pc-windows-msvc` の `cargo clippy --workspace --all-targets -- -D warnings`、`cargo test -p sekka-tip e11_`、`--list` での6件の存在、`windows-sekka/tip/src` の `OutputDebugString|println!|eprintln!|dbg!|std::fs` の不在、`git diff --quiet c46e513 -- windows-sekka/Cargo.lock windows-sekka/tip/Cargo.toml windows-sekka/tip/src/client.rs windows-sekka/tip/tests` を確かめた。旧い規則の文（「Only a medium-integrity」「medium integrity and not」「must run as the user at medium integrity」）は両ファイルに無く、残る `medium` は新しい規則（「medium integrity or above」）と定数の doc だけ（`grep -ni medium`）。T005・T008 の regression Verify も exit 0。
- ✅ T011/IF1 — Interface contract は `None`。`may_start_server`・`this_process_may_start_server` の形は変わらず、`client.rs` の `ClientConfig.may_start_server: bool` は無変更。

Warnings (non-blocking):
- High（UAC の切れた環境の普通のアプリ）の TIP が実際にサーバを起こすかは Windows でしか見られず、PR の Windows CI の `windows-sekka` ジョブのログと作者の SC6-1〜SC6-3 の取り直しの記録で確かめる必要がある。
- task file の名前 `T011-tip-start-elevation-type.md` は C3 で捨てた旧案（昇格の種類を読む）の名残り。内容は C3 どおりで判定に影響しない。

Contract violations (blocking):
- none。`git show --stat d5ad104` の変更は `files` の2つと task file だけで、task file は `status`・`agent`・`base`（`-` 行はこの3つ）と追記の Log。新しい `unsafe` は無く、`windows-sekka/` のコメントは英語。

## T012 — 手順書の行 E7 の期待を「aiu が確定してから Tab」に直し、手順に Ctrl-J を押さないことを添える（P001）: pass

- ✅ T012/AC1 — `windows-sekka/docs/manual-check.md:124` の行 `| E7 |` の期待が「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」で、手順は既存の文の後に「Ctrl-J は押さない（押さないので `aiu` はローマ字のまま確定する）」を足した。手順書に「あいう の後に Tab」は無い（`grep -n 'あいう の後'` が空）。合否と備考の列は空のまま。orchestrator Verify（sidecar task-t012-verify、exit 0、ledger `result: pass`）が行 E7 が1行だけであること・期待の文・`Ctrl-J` の語・旧い文の不在を確かめた。直した期待に対する行 E7 の合否は作者の記録欄と PR への貼り付けが証拠で範囲外（INTENT C2）。
- ✅ T012/AC2 — manual-check.md の diff は行 E7 の1行の置き換えだけ（`1 insertion(+), 1 deletion(-)`、hunk `@@ -121,7 +121,7 @@`）で、他の行は変わらない。Verify が SC2-1〜SC6-3・E2・E7・N5・A1・A5・A8・A9 の行頭を確かめた。T005・T006・T008・T010 の regression Verify も exit 0。
- ✅ T012/IF1 — Interface contract は `None`。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none。`git show --stat 5244792` の変更は `windows-sekka/docs/manual-check.md` と task file（`status`・`agent`・`base` と追記の Log）だけ。文書は日本語。

## Intent coverage

### SC5 — メモ帳と Edge で、プリエディットがある状態で libsekka が確定して転送に回すキー（例: Tab）を押すと、プリエディットが確定してからそのキーがアプリに届く。プリエディットが無いときの Ctrl 付きのキー（例: Ctrl-S）と Alt だけのキー（例: Alt-F）は Sekka を使わないときと同じようにアプリに届く。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ P001（FINAL の SC5 の insufficient spec evidence: 手順書の行 E7 の期待が libsekka の動きと食い違う）は T012/AC1 のとおり除かれた。E7（held-out、`windows-sekka/docs/manual-check.md::E7`、C4）: 行 E7 の期待が INTENT の E7 の Detail（`aiu` が確定してから Tab、Ctrl-J を押さない）と一致し、T012 Verify が行と文を確かめた（exit 0）。E6（criterion SC5）・N7（criterion SC5）: この wave は TIP のキー処理（`tsf/`・`modifiers.rs`）に触れず、wave 5 の判定のまま。
- Excluded by C2: 仮想環境での合否そのもの（メモ帳と Edge での SC5-1〜SC5-4・E7 の取り直しは作者の記録欄と PR への貼り付けが証拠）

### SC6 — 辞書サーバを止めた状態でメモ帳に打つと、英字がそのまま入ってメモ帳が固まらず、サーバにつながらないことが改訂した憲章の方針どおりの形で利用者に見える。メモ帳から打ち始めるとサーバが起こされ、変換できるようになる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ P002（FINAL の SC6-3: UAC の切れた VM で High の TIP がサーバを起こさない）は T011/AC1 のとおり除かれた。E11（held-out、`windows-sekka/tip/src/start_policy.rs::e11_`、C3）: 判定が `!is_app_container && integrity_rid >= MEDIUM_RID` で、T011 Verify の `cargo test -p sekka-tip e11_` が6件 ok（Medium・High・System 以上は起こす、Low・Untrusted は起こさない、AppContainer はどの整合性でも起こさない、間隔の制限）。E8・E9・E10（held-out、`windows-sekka/tip/tests/client.rs::e8_`・`::e9_`・`::e10_`）: `tip/tests/` は無変更（T011 Verify の `git diff --quiet` 通過）で、T005・T008 の regression Verify（`cargo test --workspace` を含む）が exit 0。N3（criterion SC6）: 知らせの経路（`client.rs`・`tsf/`）は無変更。
- Excluded by C2: 仮想環境での合否そのもの（UAC の切れた VM での SC6-1〜SC6-3 の取り直しは作者の記録欄と PR への貼り付けが証拠）

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: High の TIP からのサーバの起動と行 E7 の合否は Windows でしか見られず、PR の Windows CI のログと作者の VM での取り直し（SC6-1〜SC6-3、E7）の記録が要る。
