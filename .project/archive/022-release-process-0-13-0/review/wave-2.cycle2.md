# Review — wave 2, cycle 2

Wave verdict: pass
Cycle: 2
Depth: full
Tasks reviewed: 1

検査の形: reconstructed product（verify sidecar `gsd-path-verify/wave-2-cycle-2`、HEAD `02b7fac505c548e604a50c6f593d3879a25568c6` で clean）。wave scope のレビューで、final scope ではない（final scope は `wave-1.cycle2.md` が受け持つ）。この cycle は cycle 1 が final scope で書かれ、T003 が持たない成功基準の見出しを含んだために作り直したもので、product は cycle 1 から変わっていない: `git diff --stat de20fd3 02b7fac` は `.project/build/verify-ledger.jsonl`・`.project/review/wave-1.cycle2.md`・`.project/review/wave-2.cycle1.md` の3つだけ。T003 の landing `de20fd375f8c9345a5ebe1497c7eb9daafb61e50` の親は `fbe11ce20d645f14791a7e962ce0c7aca2a6efa4`（task の `base` と一致）。Verify の証拠は T003 の Log の最後の `orchestrator Verify (sidecar gsd-path-verify/task-t003-verify): pass, exit 0` と `orchestrator regression Verify of T002 ...: pass, exit 0`（Log の 164 行目）で、T001 の regression Verify は `orchestrator regression Verify of T001 retired: superseded by T003`（179 行目）なので T003 の受け入れ基準で判断した。task Verify と project Verify は再実行していない。cycle 1 の証拠（`wave-2.cycle1.md` の T003 の節）を再利用し、sidecar で除外なしの grep だけ確かめ直した。

## T003 — Fix wave 1 cycle 1 review findings in T001: pass

- ✅ T003/AC1 — sidecar（HEAD 02b7fac）で `git grep -n -F 'libsekka.so.0.12' -- . ':(exclude).planning' ':(exclude)specs' ':(exclude).project'` は何も出さず終了コード 1。wave 1 の所見の5行（`tools/bump_version.py:162` のコメント、`tools/tests/test_bump_version.py` の期待値4か所）は `de20fd3` で消えた。版（`libsekka/Cargo.toml` の `version = "0.13.0"`）・`Cargo.lock` の numstat `1 1`・cinstall 後の `pkg-config --modversion sekka` = `0.13.0`・`readelf` の `Library soname: [libsekka.so.0.13]`・`nix build ./libsekka` の `lib/libsekka.so.0.13.0` と `lib/libsekka.so.0.13` は、記録された T003 の Verify（exit 0）の中の検査。SONAME の箇所（`libsekka/README.md:66`・`libsekka/README.en.md:77`・`.github/ci/packages.sh:15`・`:158`・`fcitx5-sekka/packaging/nfpm.yaml:16`）は cycle 1 で `libsekka.so.0.13` を確認済みで、その後 product は変わっていない。
- ✅ T003/AC2 — AC1 と同じ観察: `version = "0.13.0"`、`Cargo.lock` の変化は `sekka` の項の1行（Verify の numstat 検査）、cinstall・SONAME・nix build は記録された Verify（exit 0）、`.planning/`・`specs/`・`.project/` 以外に `libsekka.so.0.12` は無い（上の grep）。
- ✅ T003/AC3 — cycle 1 の比較を再利用: T003 の Verify は T001 の Verify に (1) 先頭の除外なしの旧 SONAME の grep、(2) README の2つを `cmp` から外す（SONAME の行は (1) が見る）、(3) 変わったファイルの一覧に T002 の files を許す、を足し、それ以外（lock の削除、CMakeLists.txt の3行、flake.nix のタグ、metainfo、`sekka_version.sh`・`check_libsekka_tag.sh`、`bump_version.py` に `git commit|push|tag`・`gh` が無いこと、f16c486 の書き出しへのコマンドの実行と6ファイルの `cmp`、凍結パスの不変、2つの nix build、pytest、cinstall・cmake・ctest・`sekka.so` の `NEEDED`）は同じ。T001 の files はすべて T003 の files にある。T003 の Log に T001 の regression Verify の retire（`superseded by T003`）と T002 の regression Verify の pass（exit 0）がある。
- ✅ T003/IF1 — Interface contract は `None`。`git show --stat de20fd3` の product の変更は `tools/bump_version.py`（コメントの2行）と `tools/tests/test_bump_version.py` だけで、T001 のコマンドの引数・出力・終了コードを変えない。

テストを弱めていないこと（cycle 1 の観察を再利用）: `tools/tests/test_bump_version.py` は `_base_soname()` を足して固定文字列 `"libsekka.so.0.12"` の4か所を置き換え、`assert` を1つ足しただけで、消えた `assert`・テスト関数は無い。

変更パス: `de20fd3` の変更は `tools/bump_version.py`・`tools/tests/test_bump_version.py`（どちらも T003 の files）と task ファイルだけ。task ファイルの変化は orchestrator の欄（`status`・`agent`・`base`）と Log の追記だけ。

Warnings (non-blocking):
- T003 の Verify の後半には T001 の写しの除外つき grep（`':(exclude)tools/bump_version.py' ':(exclude)tools/tests/test_bump_version.py'`）が残るが、先頭の除外なしの grep が同じ条件をより強く見るので、Verify が落ちなくなることはない（cycle 1 から引き継ぎ）。
- T003 の Verify の先頭の `if git grep …; then exit 1; fi` は、git grep が当たり以外の理由（例: 終了コード 128）で失敗したときにも先へ進む。今回の HEAD では私が同じ grep を走らせ終了コード 1（当たり無し）を確かめた（cycle 1 から引き継ぎ）。

Contract violations (blocking):
- none

## Fixed since last cycle

- cycle 1 に失敗した基準は無い（cycle 1 は pass）。この cycle は cycle 1 の書式（final scope の記載と、wave 2 が持たない成功基準の見出し）を直したもの。product は `de20fd3` から変わっておらず（`.project/` だけの3コミット）、regressed: none。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: T003 の Verify の後半に T001 の写しの除外つき grep が残る（先頭の除外なしの grep が上位の検査なので無害）。
