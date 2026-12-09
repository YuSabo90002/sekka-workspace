---
id: T012
title: 手順書の行 E7 の期待を「aiu が確定してから Tab」に直し、手順に Ctrl-J を押さないことを添える（P001）
wave: 6
deps: [T005, T010]
status: done
agent: build_T012
base: 81491960c74f390eade2d05fe664df93c1d0454e
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T012 — 手順書の行 E7 の期待を「aiu が確定してから Tab」に直し、手順に Ctrl-J を押さないことを添える（P001）

## Context

final review（Reviewed HEAD c46e51396da34024643d86868ad792d98e0781b1）の patch。この task は PATCH-FINDINGS.md の **P001**（`.project/plan/build-recovery-66a4e5974e0933fbd25f3e6449fffb62f01668bd/review/FINAL.md` SC5。build recovery で移った）を直す。手順書 `windows-sekka/docs/manual-check.md` の行 E7 の期待（と INTENT の E7 の Detail）が「あいう の後に Tab」だが、libsekka は Ctrl-J を押さない限りローマ字のまま確定するので、実際の動き（`aiu` を確定してから Tab を転送）と食い違い、作者の観察（`aiu` の後に Tab、順序は正しい）を書かれた E7 の check の合とは判定できなかった。

**この task は INTENT の訂正 C4 が承認されるまで dispatch してはならない。** 利用者の裁定（verbatim、2026-12-09）は進め方について「(1)」— この patch の計画をまず承認し、build を始めてすぐ block し、build recovery で define に戻って INTENT に訂正 C3（E11 を「(b)」のとおりに）と C4（E7 の Detail: `aiu` が確定してから Tab）を入れ、plan の build-repair の再承認を経て build する。今の INTENT の E7 の Detail（「あいう の後に Tab が入り順序が入れ替わらない」）のままではこの task の期待の文は Detail と食い違うので、C4 が INTENT.md の `## Corrections` に載り define が承認された後にだけ走らせる。

P001 の Evidence（verbatim）: insufficient spec evidence: E7 手順書の行 E7 の期待（と INTENT の E7 の Detail）が「あいう の後に Tab」で、libsekka の実際の動き（Ctrl-J 無しでは `aiu` を確定してから Tab を転送）と食い違うため、作者の観察（`aiu` の後に Tab、順序は正しい）を書かれた E7 の check の合とは判定できない。SC5 のほかの行（SC5-1〜SC5-4、E6、N7）は合。

P001 の Fix direction（verbatim）: `windows-sekka/docs/manual-check.md` の行 E7 の期待を「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」に直す（手順の文も「Ctrl-J を押さないので aiu はローマ字のまま確定する」旨を添える）。INTENT の E7 の Detail も、E11 の訂正と同じ define の訂正で同じ意味に直す。直した期待に対して作者が行 E7 の合否を記録欄に書き直し PR に貼る（コメント 7521521714 の観察は直した期待と一致するので、同じ観察の再確認でよい）。

## Approach

- 変えるのは `windows-sekka/docs/manual-check.md` の確認の表の行 `| E7 |` だけ。期待の列をちょうど「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」にする。手順の列には今の文（`aiu` に続けて間を置かずに Tab を押す、Tab を `u` に重ねるくらい速く）を残し、「Ctrl-J は押さない（押さないので `aiu` はローマ字のまま確定する）」旨を足す。
- 行の id `E7`、列の数、合否と備考の列（空のまま。作者が書く）は変えない。他の行（SC2-1〜SC6-3・E2・N5・A1〜A9）、準備、記録欄、前提の記録の節は変えない（T005・T006・T008・T010 の Verify は行の id と語（`aiu`・`Tab` など）を見ている）。前提の記録の行 `A5` の「E7 の行」への参照はそのまま。
- 手順書の中に「あいう の後に Tab」の文が残らないようにする（今は行 E7 にだけある）。
- 言語は日本語（憲章: 文書は日本語）。`windows-sekka/` のほかのファイル、`.project/`、INTENT.md は触らない（INTENT の E7 の Detail の訂正 C4 は define が持つ）。

## Interface contract

- None

## Intent coverage

- SC5

## Acceptance criteria

1. （SC5、P001、E7 held-out、INTENT の訂正 C4 による E7 の Detail: `aiu` に続けて間を置かずに Tab を押しても、Ctrl-J を押さないので `aiu` がローマ字のまま確定してから Tab が入り、順序が入れ替わらない。手順書の手確認の行で確かめる）`windows-sekka/docs/manual-check.md` の行 `| E7 |` の期待が「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」で、手順に Ctrl-J を押さない（`aiu` はローマ字のまま確定する）旨がある。手順書に「あいう の後に Tab」が無い。直した期待に対する行 E7 の合否は作者が記録欄に書き直し PR に貼る（コメント 7521521714 の観察の再確認、INTENT C2）。
2. 確認の表と前提の記録の既存の行 SC2-1〜SC6-3・E2・E7・N5・A1〜A9 の id は残り、行 E7 以外の行は変わらない。

## Verify

```bash
set -e
export LC_ALL=C && G=windows-sekka/docs/manual-check.md && R="$(grep -E '^\| E7 \|' "$G")" && test "$(printf '%s\n' "$R" | wc -l)" -eq 1 && printf '%s\n' "$R" | grep -qF '`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）' && printf '%s\n' "$R" | grep -qF 'Ctrl-J' && ! grep -qF 'あいう の後に Tab' "$G" && for id in SC2-1 SC2-2 SC2-3 E2 N5 SC3-1 SC3-2 SC3-3 SC3-4 SC4-1 SC4-8 SC5-1 SC5-2 SC5-3 SC5-4 E7 SC6-1 SC6-2 SC6-3 A1 A5 A8 A9; do grep -qE "^\| $id \|" "$G" || { echo "manual-check lacks row $id"; exit 1; }; done
```
<!-- 修正を飛ばすと行 E7 の期待の文・Ctrl-J の語が無く、「あいう の後に Tab」が残って落ちる。行 E7 以外の行が変わっていないことは reviewer が diff で見る（後の task が手順書を変えても落ちないよう、Verify では差分の行数を縛らない）。行 E7 の合否は作者の手確認の記録が証拠。 -->

Heavy: no

## Log

- 2026-12-09 — created by planner (final-review patch mode, finding P001)
- 2026-12-09 — build_T012: 手順書の行 E7 だけを直した（期待を「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」に、手順に「Ctrl-J は押さない（押さないので `aiu` はローマ字のまま確定する）」を足した）。INTENT の C4 が `## Corrections` に載っていることを確かめた。Verify（dispatch_driver verify）: pass, exit 0。行 E7 の合否は作者が記録欄に書く。
- 2026-12-09 — orchestrator Verify (sidecar gsd-path-verify/task-t012-verify): pass, exit 0
- 2026-12-09 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
     Compiling sled v0.34.7
     Compiling serde v1.0.229
     Compiling serde_json v1.0.157
     Compiling sekka-protocol v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/protocol)
     Compiling sekka-tip v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/tip)
     Compiling sekka v0.13.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/libsekka)
     Compiling sekka-server v0.1.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify/windows-sekka/server)
      Finished `test` profile [unoptimized + debuginfo] target(s) in 2.38s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/94cf83e318cbea2c/out/sekka_server-94cf83e318cbea2c)
       Running unittests src/main.rs (target/debug/build/sekka-server/eaaec41236b83bf9/out/sekka_server-eaaec41236b83bf9)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/d20d409493416ce6/out/appcontainer-d20d409493416ce6)
       Running tests/sessions.rs (target/debug/build/sekka-server/320e62f9de2a6a60/out/sessions-320e62f9de2a6a60)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ccc6f6bc5db97e38/out/sekka_tip-ccc6f6bc5db97e38)
       Running tests/client.rs (target/debug/build/sekka-tip/85f2d74ecb35c3c3/out/client-85f2d74ecb35c3c3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-09 — orchestrator regression Verify of T006 (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
  
  .......................................                                  [100%]
  39 passed in 0.13s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/94cf83e318cbea2c/out/sekka_server-94cf83e318cbea2c)
       Running unittests src/main.rs (target/debug/build/sekka-server/eaaec41236b83bf9/out/sekka_server-eaaec41236b83bf9)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/d20d409493416ce6/out/appcontainer-d20d409493416ce6)
       Running tests/sessions.rs (target/debug/build/sekka-server/320e62f9de2a6a60/out/sessions-320e62f9de2a6a60)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ccc6f6bc5db97e38/out/sekka_tip-ccc6f6bc5db97e38)
       Running tests/client.rs (target/debug/build/sekka-tip/85f2d74ecb35c3c3/out/client-85f2d74ecb35c3c3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-09 — orchestrator regression Verify of T008 (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
  running 0 tests
  
  test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
  
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.02s
      Finished `test` profile [unoptimized + debuginfo] target(s) in 0.02s
       Running unittests src/lib.rs (target/debug/build/sekka-protocol/e8f16109216e55ed/out/sekka_protocol-e8f16109216e55ed)
       Running unittests src/lib.rs (target/debug/build/sekka-server/94cf83e318cbea2c/out/sekka_server-94cf83e318cbea2c)
       Running unittests src/main.rs (target/debug/build/sekka-server/eaaec41236b83bf9/out/sekka_server-eaaec41236b83bf9)
       Running tests/appcontainer.rs (target/debug/build/sekka-server/d20d409493416ce6/out/appcontainer-d20d409493416ce6)
       Running tests/sessions.rs (target/debug/build/sekka-server/320e62f9de2a6a60/out/sessions-320e62f9de2a6a60)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/ccc6f6bc5db97e38/out/sekka_tip-ccc6f6bc5db97e38)
       Running tests/client.rs (target/debug/build/sekka-tip/85f2d74ecb35c3c3/out/client-85f2d74ecb35c3c3)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_tip
  ```
- 2026-12-09 — orchestrator regression Verify of T010 (sidecar gsd-path-verify/task-t012-verify): pass, exit 0; output tail:
  ```
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  .......................................                                  [100%]
  39 passed in 0.11s
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify' is dirty
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t012-verify' is dirty
      Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.03s
  ```
