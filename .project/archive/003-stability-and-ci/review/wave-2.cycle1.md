# Review — wave 2, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 1

Inspection mode: reconstructed product（brief の verify sidecar `wave-2-cycle-1` は review base `c8a7ad1`）。T004 の記録 base は `c67f6c9`、landing `c3959fe` の親は `c67f6c9`（`git log --format='%H %P' -1 c3959fe`）。`c8a7ad1` は `.project/build/verify-ledger.jsonl` の1行の追加だけなので、sidecar の `.github/` の blob は landing のものと同じ。task Verify と project Verify は再実行せず、podman も使っていない。証拠は task Log の `orchestrator Verify (sidecar gsd-path-verify/task-t004-verify)`（exit 0）と、その全出力を持つ `.git/gsd-path/dispatch/gsd-path-M003/T004/manual-2026-11-28T012630+0000/verify.json`（`exit_code` 0、base `c67f6c9`、regression に T002 の Verify を含む）。Log の output tail は cinstall の出力で終わっているが、verify.json の stdout に3回分の pytest の要約と `e2e.sh run N` の行がある（Warnings 参照）。

## T004 — ルート CI に archlinux コンテナの e2e ジョブを足し、手順を1本のスクリプトにまとめて手元の 2 CPU コンテナで3回通す: pass

- ✅ T004/AC1 — `git diff c67f6c9 c3959fe -- .github/workflows/ci.yml` は末尾に `e2e` ジョブを足す +19 行だけで、`-` の行は無い（`tools-tests`・`libsekka`・`fcitx5-sekka`・`commitlint` と `on:` は不変）。`ci.yml:94-110`: `runs-on: ubuntu-latest`、`container: archlinux:latest`、`if:` なし、steps は `actions/checkout@v4`、鍵の SHA256 を `bash .github/ci/e2e.sh --skkjisyo-sha256` から取る step、`actions/cache@v4`（path `.e2e-ci/SKK-JISYO.L`、key `skkjisyo-l-${{ steps.skkjisyo.outputs.sha256 }}`）、`bash .github/ci/e2e.sh` の4つだけ。pacman・cinstall・cmake・pytest は YAML の e2e ジョブに無く、スクリプトにだけある。T002 の Verify は verify.json の regression で exit 0（`test_commitlint.py` 44 passed、`tools/tests` 60 passed）。
- ✅ T004/AC2 — `.github/ci/e2e.sh` は mode 100755（`git diff --summary` の `create mode 100755`）。`e2e.sh:44-46` の pacman に `python-pytest python-jeepney dbus strace` がある。`:66-71` で `-DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" -DCMAKE_INSTALL_LIBDIR=lib64` で構成・install し、`:72` で `lib64/fcitx5/sekka.so` の存在を確かめる（conftest `:686` の固定パスと一致）。`:19-29` で `FetchSkkJisyo.cmake:30,32` の `SEKKA_SKKJISYO_COMMIT`・`SEKKA_SKKJISYO_SHA256` を sed で読み（スクリプトに値の二重書きは無い、空なら exit 1）、`:75-84` で既存ファイルは SHA256 一致時のみ使い、それ以外は固定コミットの raw URL から取得して `sha256sum -c`（`set -euo pipefail` で不一致は失敗）。verify.json に3回とも `/work/.e2e-ci/SKK-JISYO.L: OK`。`:89-98` で `runuser -u tester -- env HOME=/home/tester ... SEKKA_SKKJISYO_SOURCE="$skkjisyo" SEKKA_E2E_REQUIRE_FULLDICT=1 python3 -m pytest -p no:cacheprovider -rA e2e` を回す（root ではない）。
- ✅ T004/AC3 — verify.json の command は task の Verify そのもの（`podman run --rm --cpus=2 -v "$PWD":/src:ro docker.io/library/archlinux:latest ...` を3回、どれかが非0なら `exit 1`）で exit_code 0。stdout に `244 passed, 1 xfailed in 304.05s` / `301.45s` / `304.73s` と `e2e.sh run 1: 343s`・`run 2: 337s`・`run 3: 343s`。`-rA` の要約に `SKIPPED` は0件で、フル辞書のテストの `[SC5]`・`[GUIDE-05]`・`[RSS]` の行が3回とも出ている。xfail は既存の strict な `test_脱落_Henkaでは変換が上位5件に含まれる`（範囲外の veto 項目）。
- ✅ T004/AC4 — Log に1回目の時間の閾値を持つテストの結果と実測値（`[SC-006]` 差 1.171ms／閾値 10ms、`[SC2]` 中央値 0.728ms 最大 3.593ms／100ms、`[SC5]`・`[SC5-cold]`、GUIDE-05 の3語、`[D-229]` 30.001 秒、`[RSS]` 41.5MB）と3回の所要時間（352s・351s・352s）がある。orchestrator の verify.json の実測（例: `[SC-006]` 差 0.153/1.280/1.025ms、run 343/337/343s）もすべて閾値内。`git diff --stat c67f6c9 c3959fe -- e2e fcitx5-sekka libsekka tools` は空で、閾値・テスト・マーカー・conftest は変わっていない（N1）。外れたテストが無いので blocked の分岐は不要。
- ✅ T004/AC5 — `.github/ci/e2e.sh`・`ci.yml` に `dbus-run-session`・`.config/fcitx5` は0件。スクリプトは root かつコンテナ（`/.dockerenv`・`/run/.containerenv`・`GITHUB_ACTIONS=true`）以外では `:38-42` で拒んで終わる。Verify はホストの木を `-v "$PWD":/src:ro` で読み取り専用に写し、`cp -a /src /work` の写しの中で `chown` するので、ホスト側の所有者は変わらない。E2E は conftest の隔離ハーネスを通る pytest だけ。
- ✅ T004/IF1 — `tools-tests` ジョブは差分に無く（ID・`runs-on`・`if:` なし・`fetch-depth: 0`・コマンドとも不変）、`e2e` は別ジョブとして同じファイルに足された。名前で範囲を切り出す CI の形のテストは regression Verify で 44 passed。

Warnings (non-blocking):
- task Log の `orchestrator Verify` の output tail は cinstall の出力（stderr）で終わり、3回の結果を示していない。合否の証拠は同じ記録の verify.json の stdout（3回の pytest 要約と所要時間）で確かめた。今後は tail を stdout から取ると読みやすい。
- GitHub の実ランナーでは、e2e ジョブは git を入れる前に `actions/checkout@v4` を走らせるので、checkout は REST API のアーカイブ取得になり `.git` が無い（既存の `fcitx5-sekka` ジョブは先に git を入れている）。conftest・`fcitx5-sekka/CMakeLists.txt`・スクリプトに git を呼ぶ箇所は見当たらないので影響は無いと判断したが、手元の Verify はこの条件を再現していない。`actions/cache@v4` が要る `tar`（base）と `zstd`（pacman の依存）は archlinux イメージにある見込み（推論、イメージは未確認）。キャッシュの保存は job の最後に root で走り、`chown -R tester:` 後のファイルも読める。ランナー上の結果は Q2 の裁定どおり M003 の PR の CI で確かめる（blocking にしない）。
- `curl --retry 3` は辞書の取得のネットワーク再試行で、テストの retry ではない（N1 に当たらない）。

Contract violations (blocking):
- none。変わったのは `files` の2件と、自分の task ファイル（`status`・`agent`・`base` と Log の追記だけ）。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 実ランナーの e2e ジョブは git 無しの checkout（REST API）になり、手元の podman の Verify はこの条件を再現していない。PR の CI で `e2e` が緑になることを merge 前に確かめる（Q2）。Log の output tail は cinstall の stderr で、合否は verify.json の stdout で確かめた。
