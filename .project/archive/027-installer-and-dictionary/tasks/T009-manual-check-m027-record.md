---
id: T009
title: 作者が wave 2 の Windows の CI の artifact の setup.exe で打った「M027 の確認の表」の結果と、windows-sekka-tsf ジョブのログの [PERF] の3行を、手順書の合否・備考の列と「M027 の記録」「M027 の性能の記録」欄に書き写す（否の行・上限を超えた値があればそのまま書いて止まる）
wave: 3
deps: [T003, T008]
status: done
agent: build_T009
base: c0cc851e4423062302f814e481928f99dfd29b5f
worktree: null
task_branch: null
files:
  - windows-sekka/docs/manual-check.md
---

# T009 — 手順書に作者の M027 の通しの手確認と性能の記録を書き写す

## Context

INTENT SC1〜SC5・SC9・SC10 は、作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れていてアプリは High）で setup.exe で入れた環境の手順書の行を打って確かめ、結果を手順書の記録欄（md）に残す（INTENT Constraints、LESSONS 024: 作者の記録が会話だけにあると final review が unverifiable にする）。SC6 は合否に入らない `windows-sekka-tsf` ジョブのログの `[PERF]` の行で判定する（INTENT Q2 (a)）。T008 が手順書 `windows-sekka/docs/manual-check.md` に「## M027 の確認の表」（`M027-SC<n>-<m>` の行）と「### M027 の記録」「### M027 の性能の記録」の欄を足した。T003 が `[PERF]` の3行の形を決めた。作者は wave 2 の land の後の Windows の CI の run（使い捨てのブランチ `wip/m027-ci` の draft PR）の artifact `windows-sekka-setup` で表を打って結果を報告し、orchestrator は同じコミットの run の `windows-sekka-tsf` ジョブのログの `[PERF]` の3行を取る。

この task の正の入力は、orchestrator が brief で渡す作者の報告（日付・Windows のビルド番号・CI の run の URL・前の版を外したこと・再起動の案内・SmartScreen と Defender の反応・各行の合否と備考・気づいたこと）と、`windows-sekka-tsf` ジョブの run の URL と `[PERF]` の3行（ログからそのまま）。どちらかが無いうちは dispatch しない（PLAN の Dependency notes）。

## Approach

- 「## M027 の確認の表」の各行の「合否」の列に作者の報告の値（`合` か `否`）を、「備考」の列に作者の言葉（無ければ空。表ごとの行で否の行があればその id）を書く。手順・期待の列、行の数と id は変えない。
- 「### M027 の記録」の各項目の値を報告から書く。日付は `YYYY-MM-DD`、Windows のビルド番号は `winver` の値、CI の run の URL は `https://github.com/` で始まり `/actions/runs/` を含む URL。報告に無い項目は推し量らず「報告なし」と書く。
- 「### M027 の性能の記録」: run の URL と、`[PERF] memory …`・`[PERF] activate …`・`[PERF] latency …` の3行をログのまま（1文字も変えず、バッククォートで囲んでよい）`memory の行:`・`activate の行:`・`latency の行:` に写し、`判定:` に上限との比べ（`sum_kib` ≤ 45000、activate の `ms` ≤ 200、`median_ms` と `max_ms` が 100 未満、E10）を書く。
- E11（記録の行が出ないとき）: orchestrator が渡したログに `[PERF]` の3行が無い（`[PERF] fail` だけ、またはジョブが途中で落ちた）ときは書かずに止まり、orchestrator は同じコミットで `windows-sekka-tsf` ジョブを再実行して行が出た run の値を渡す。3 回続けて出なければ NEEDS-USER（作者に聞く）。
- 否の行があれば、否のまま書き写し、「気づいたこと」に作者の言葉をそのまま書いて止まる（Verify が落ち、orchestrator は build-repair か NEEDS-USER に回す）。上限を超えた値があれば、値をそのまま写して `判定:` に超えたことを書いて止まる（Verify が落ち、E10: 憲章 IV の見直しは作者の判断、NEEDS-USER）。否を合に・期待の列を結果に合わせて・ログの値を書き替えない。
- 表の中で `|` を書くときは `\|` と書く。ほかの節（準備、M023〜M026 の表と記録、M027 の先行確認と記録、前提の記録）は変えない。

## Interface contract


- 手順書の形（T008 が定義し、T009 が埋める）: 見出し `## M027 の確認の表`（列は `| id | 手順 | 期待 | 合否 | 備考 |`、id は `M027-SC<n>-<m>` の形で、`M027-SC1-`・`M027-SC2-`・`M027-SC3-`・`M027-SC4-`・`M027-SC5-`・`M027-SC9-`・`M027-SC10-` の行がそれぞれ1つ以上、`M027-SC2-1`〜`M027-SC2-3`・`M027-SC3-1`〜`M027-SC3-3`・`M027-SC4-1`・`M027-SC5-1`・`M027-SC5-2`・`M027-SC9-1`・`M027-SC10-1`・`M027-SC10-2` がある、合否と備考は空、節の中に `##`・`###` の見出しが無い）、見出し `### M027 の記録`（`- 日付:`・`- Windows のビルド番号（`winver`）:`・`- CI の run の URL…:`・`- 前の版を外したこと:`・`- 再起動の案内…:`・`- SmartScreen・Defender の反応:`・`- 各行の合否:`・`- 気づいたこと:`、値は空）、見出し `### M027 の性能の記録`（`- CI の run の URL（windows-sekka-tsf ジョブ）:`・`- memory の行:`・`- activate の行:`・`- latency の行:`・`- 判定:`、値は空）。
- 記録の行（T003 が定義し、T008 の手順書の「M027 の性能の記録」の欄と T009 の書き写しが読む）。値は 10 進、KiB は バイト ÷ 1024 の整数、ms は小数 3 桁、`tip_delta_kib`・`sum_kib` は負もありうる:
  ```
  [PERF] memory server_working_set_kib=<n> server_private_usage_kib=<n> host_without_sekka_kib=<n> host_with_sekka_kib=<n> tip_delta_kib=<n> sum_kib=<n> limit_kib=45000
  [PERF] activate ms=<x.xxx> limit_ms=200
  [PERF] latency count=23 dropped=3 median_ms=<x.xxx> max_ms=<x.xxx> limit_ms=100
  ```
  `tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib`、`sum_kib = server_working_set_kib + tip_delta_kib`。判定（T009）: `sum_kib <= 45000`（45MB、MB は 1000 KiB と数える、Linux の `e2e/test_rss_budget.py` と同じ）、`activate ms <= 200`、`median_ms < 100` かつ `max_ms < 100`（E10）。測れなかったときは `[PERF] fail <理由>`。

## Intent coverage

- SC1
- SC2
- SC3
- SC4
- SC5
- SC6
- SC9
- SC10

## Acceptance criteria

1. SC1〜SC5・SC9・SC10（通しの手確認の記録）: 「## M027 の確認の表」のすべての行（`M027-SC1-*`〜`M027-SC5-*`・`M027-SC9-*`・`M027-SC10-*`）の合否の列が作者の報告の値で埋まり、すべて `合`。「### M027 の記録」の日付（`YYYY-MM-DD`）・Windows のビルド番号・CI の run の URL（`https://github.com/…/actions/runs/…`）・前の版を外したこと・再起動の案内・SmartScreen と Defender の反応・各行の合否・気づいたこと の値が埋まる。否の行があれば否のまま書き写して止まる（Verify が落ちる）。
2. SC6（性能の記録）: 「### M027 の性能の記録」に `windows-sekka-tsf` ジョブの run の URL と `[PERF]` の3行がログのまま写され、`sum_kib = server_working_set_kib + tip_delta_kib`・`tip_delta_kib = host_with_sekka_kib - host_without_sekka_kib` が成り立ち、`sum_kib` ≤ 45000・activate ≤ 200ms・latency の中央値と最大値が 100ms 未満（E10、ちょうど 100 は否）で、`判定:` が埋まる。超えていればそのまま書いて止まる（Verify が落ち、NEEDS-USER）。

## Verify

```bash
set -e; export LC_ALL=C; F=windows-sekka/docs/manual-check.md ; test -f "$F"; python3 - "$F" <<'PY'
import re, sys
new = open(sys.argv[1], encoding="utf-8").read().split("\n")
def part(head):
    out, on = [], False
    for line in new:
        if line == head:
            on = True
            out.append(line)
            continue
        if on and re.match(r"^##+ ", line):
            break
        if on:
            out.append(line)
    return "\n".join(out).rstrip("\n")
rows = {}
for line in part("## M027 の確認の表").split("\n"):
    cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)]
    if len(cells) >= 7 and re.fullmatch(r"M027-SC\d+-\d+", cells[1]):
        rows[cells[1]] = cells[4]
for p in ("M027-SC1-", "M027-SC2-", "M027-SC3-", "M027-SC4-", "M027-SC5-", "M027-SC9-", "M027-SC10-"):
    assert any(k.startswith(p) for k in rows), "no rows " + p
bad = {k: v for k, v in rows.items() if v != "合"}
assert not bad, "rows not 合: %r" % bad
rec = part("### M027 の記録")
def value(text, key):
    m = re.search(r"^- " + re.escape(key) + r"[^:\n]*:\s*(\S.*)$", text, re.M)
    assert m, "no value for " + key
    return m.group(1)
assert re.match(r"20\d\d-\d\d-\d\d", value(rec, "日付")), "date"
assert re.search(r"\d+\.\d+", value(rec, "Windows のビルド番号")), "build number"
u = value(rec, "CI の run の URL")
assert "https://github.com/" in u and "/actions/runs/" in u, "run URL"
for key in ("前の版を外したこと", "再起動の案内", "SmartScreen・Defender の反応", "各行の合否", "気づいたこと"):
    value(rec, key)
perf = part("### M027 の性能の記録")
u = value(perf, "CI の run の URL")
assert "https://github.com/" in u and "/actions/runs/" in u, "perf run URL"
m = re.search(r"\[PERF\] memory server_working_set_kib=(\d+) server_private_usage_kib=(\d+) host_without_sekka_kib=(\d+) host_with_sekka_kib=(\d+) tip_delta_kib=(-?\d+) sum_kib=(-?\d+) limit_kib=45000", perf)
assert m, "no memory line"
ws, pu, wo, wi, d, s = (int(x) for x in m.groups())
assert d == wi - wo and s == ws + d, "memory line does not add up"
assert s <= 45000, "memory over 45MB (E10, NEEDS-USER): %d KiB" % s
a = re.search(r"\[PERF\] activate ms=(\d+\.\d{3}) limit_ms=200", perf)
assert a, "no activate line"
assert float(a.group(1)) <= 200.0, "activate over 200ms (E10, NEEDS-USER)"
l = re.search(r"\[PERF\] latency count=23 dropped=3 median_ms=(\d+\.\d{3}) max_ms=(\d+\.\d{3}) limit_ms=100", perf)
assert l, "no latency line"
assert float(l.group(1)) < 100.0 and float(l.group(2)) < 100.0, "latency not under 100ms (E10, NEEDS-USER)"
value(perf, "判定")
print("ok")
PY
```
<!-- 作者の記録と性能の記録の書き写しと、上限（E10）を確かめる。どれかが否・超過なら落ちて止まる。 -->

Heavy: no

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T009: 作者の報告（brief）から「## M027 の確認の表」の27行の合否をすべて 合、備考に SC1-1（準備 4 の A の後に空の `C:\Program Files\Sekka` が残り手で消した）・SC1-5（サインインし直した: はい）・SC5-2（期待どおり）・SC3-2／SC2-1（再起動を求められた、案内の文は控えていない）・SC2-3（空のフォルダ: 無し）を書いた。「### M027 の記録」の10項目を埋めた（winver 26200.10248、setup.exe の run 48936185790 / 07ae984、UAC 切れている、SmartScreen・Defender 出ない、気づいたこと なし）。「### M027 の性能の記録」に setup.exe と同じコミットの run 48936185790 の `windows-sekka-tsf` ジョブの `[PERF]` の3行を `gh run view --log` のログからそのまま写し（brief の値と一致）、判定を書いた（sum_kib 43876 ≤ 45000、activate 7.122ms ≤ 200、latency 中央値 1.811ms・最大 2.060ms < 100）。参考に run 48932665246（b05b163）の3行も判定の後に書いた。古い表の合否の列は変えていない。Verify（dispatch_driver verify）: pass（stdout `ok`）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T004 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T005 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  ok
  ```
- 2026-12-12 — orchestrator regression Verify of T008 (sidecar gsd-path-verify/task-t009-verify): pass, exit 0; output tail:
  ```
  manual-check ok
  sekka-fcitx5 開発環境
    Rust:   rustc 1.100.1 (20ddd0171 2026-11-25)
    CMake:  cmake version 4.1.2
    fcitx5: 5.1.16
  
  ビルド手順:
    cd libsekka && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib
    cd fcitx5-sekka && cmake -S . -B build -DENABLE_TEST=ON && cmake --build build
  ........                                                                 [100%]
  8 passed in 0.05s
  ok
  warning: Git tree '/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t009-verify' is dirty
  ```
