---
id: T005
title: 隔離 fcitx5 で RSS を測るテストを入れ、その実測と裁定どおりに憲章のコメント言語・unsafe・RSS を書き直す
wave: 2
deps: [T001]
status: done
agent: build_T005
base: b6522dbb7d177fcfb58b78f68a789f49ad09baed
worktree: null
task_branch: null
files:
  - e2e/test_rss_budget.py
  - .specify/memory/constitution.md
---

# T005 — 隔離 fcitx5 で RSS を測るテストを入れ、その実測と裁定どおりに憲章のコメント言語・unsafe・RSS を書き直す

## Context

憲章 `.specify/memory/constitution.md` の3か所が実態と食い違う（INTENT SC6、DOCS-AUDIT User rulings）。(1) コメント言語（ruling「— (evidence-codebase: コメント言語) fix-doc」、原文「憲章を公開サブツリーは英語に直す（fix-doc）」）: :41-43 は「コード内のコメント、およびコミットメッセージは日本語で作成しなければならない（MUST）」とするが、`libsekka/src`・`fcitx5-sekka/src` のコメントは 2026-09-26〜27 の `7e8740c`・`88aa5b1`・`d81e61e` で意図的に英訳されている。→「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外（文書・`e2e/`・モノレポのコミットメッセージ）は日本語」に書き直す（SYNTHESIS Settled「コメント言語」）。(2) unsafe（ruling 行21、「R1-R7: 全部 recommended」— R4(a)）: :93-94 は `unsafe` を `capi.rs` に限るが、`libsekka/src/dictionary/immutable_dict.rs:63` に `unsafe { Mmap::map(&file) }` がある。→ これを例外として記し、`// SAFETY:` コメントを条件にする。そのコメントは `immutable_dict.rs:49-62` に英語で既に実在するので、コードは変えない（SYNTHESIS Settled「憲章の `unsafe`」）。(3) RSS（ruling 行22、R4(a)「E2E 時に隔離 fcitx5 で RSS を実測し、超過なら上限を実測に合わせて書き直す」、User ruling D2「D2: (b)」）: :178-179「libsekka + fcitx5-sekka合計で通常運用時にRSS 20MBを超えてはならない」。指標は「Sekka 有りと無しの、隔離 fcitx5 の VmRSS の差を、フル辞書の定常状態で測る」。研究の実測（kB）: Sekka 無し（`enable_addons=("keyboard","dbus","dbusfrontend")`、FocusIn 後）VmRSS 21,368。Sekka＋フル辞書の FocusIn 後 26,564 → 最初の Ctrl-J 後 31,300 → 20語後 61,648 → 60回変換後 61,788（辞書 33,436、RssAnon 17,248）。差 +40,420 kB（約 40.4MB）で 20MB を超えるので、上限は build で計測し直した増分を切り上げた値に書き直す（研究の値では 45MB が目安）。内訳は anon＋コードで約 7MB、辞書の mmap で約 33MB（file-backed の読み取り専用 mapping なので OS が回収できる）。計測は SYNTHESIS の決定「RSS の計測方法」に従い、新しいテスト `e2e/test_rss_budget.py` としてリポジトリに入れる（過去に「何を・いつ測ったか」が分からなくなって上限を取り下げた D-120 の再発を防ぐ）。

## Approach

- `e2e/test_rss_budget.py`（日本語、`@pytest.mark.e2e`・`fulldict`・`record_only`）。研究の一時プローブ `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/research-stack/test_zz_rss_probe_tmp.py` を下書きにしてよい（研究専用のファイルで、そのまま入れず、名前・コメント・構成をこのリポジトリの e2e の書き方に揃える）。`sekka_session_factory` で (1) Sekka 無し（`enable_addons=("keyboard","dbus","dbusfrontend")`）、(2) Sekka＋フル辞書（`fulldict_db`）の FocusIn 後・最初の Ctrl-J 後・20語×3周の後を測る。各段で `/proc/{pid}/status`（VmRSS・VmHWM・RssAnon・RssFile）と `/proc/{pid}/smaps` を読み、mapping を libsekka.so・sekka.so・辞書に振り分け、`[RSS]` で始まる行に出す。差（定常の VmRSS − Sekka 無しの VmRSS）も `[RSS]` の行に出す。
- 合否には含めない（憲章の値は利用者が裁定したので、テストの assert にはしない）。ただし、計測が成り立ったこと（pid が読めた、各段の値が出た）は assert してよい。Private_Dirty は使わず、Rss と Anonymous で書く（生成直後の辞書は Private_Dirty に見える、evidence-stack.md）。
- 憲章の RSS の項は、指標（Sekka 有りと無しの隔離 fcitx5 の VmRSS の差）、測る時点（フル辞書の定常＝20語×3周の後）、基準（Sekka 無しは `enable_addons=("keyboard","dbus","dbusfrontend")`）、内訳（anon＋コード、辞書の mmap。辞書の分は OS が回収できる）、計測するテスト（`e2e/test_rss_budget.py`、VmRSS）を併記する。上限の値は、この task の Verify で測った差を 5MB 刻みで切り上げた値（研究の 40.4MB なら 45MB）。差が 20MB 以下なら 20MB のまま。測った値（`[RSS]` の行）と、上限をそれから決めた計算を Log に残す。
- 憲章のコメント言語の項と `unsafe` の項は、上の Context の裁定どおりに書く。`unsafe` の例外は `libsekka/src/dictionary/immutable_dict.rs` の `Mmap::map`（読み取り専用の mmap）で、その箇所に `// SAFETY:` コメントがあることを条件にする。`immutable_dict.rs` は変えない。
- 憲章の他の節（プロジェクト構成、FFI 境界規約、開発ワークフロー、品質ゲートなど）は、この milestone の裁定の対象外なので変えない。冒頭の「同期影響レポート」のコメントは、今回の変更（バージョン、変更した原則）に合わせて更新してよい。憲章は日本語。
- N11（judgment）— Must not: 検証で `dbus-run-session` を使う、または `~/.config/fcitx5` に書き込むこと。Detail: E2E と RSS 計測が `e2e/conftest.py` の隔離（自前 dbus-daemon、専用 HOME/XDG）を通り、実デスクトップの fcitx5 設定に触れていないか。→ RSS は conftest の `sekka_session_factory` が起動した隔離 fcitx5 の pid だけを読む。実デスクトップの fcitx5（pid を探す、`pgrep` するなど）は測らない。
- N3: 既存のテストの期待値・マーカーは変えない（この task の files に既存のテストは無い）。
- Verify は SYNTHESIS「task の Verify の範囲」の前置き（cinstall から）に `SEKKA_E2E_REQUIRE_FULLDICT=1` を付け、`-s` で `[RSS]` の行を記録に残す。`--basetemp=/tmp/sekka-e2e-T005`。

## Interface contract

- `e2e/conftest.py` の `fulldict_db` fixture（と `cmake_master_dict` fixture）: 環境変数 `SEKKA_E2E_REQUIRE_FULLDICT` が `1` のとき、SHA256 の一致する SKK-JISYO.L が見つからなければ `pytest.skip` ではなく `pytest.fail` する。未設定（または `1` 以外）のときは現行どおり `pytest.skip`（D-81）。fixture の名前・scope・戻り値（生成した辞書の `Path`）は変えない。

## Intent coverage

- SC6

## Acceptance criteria

1. `e2e/test_rss_budget.py` が、隔離 fcitx5 で Sekka 無しと、Sekka＋フル辞書の3つの時点（FocusIn 後・最初の Ctrl-J 後・20語×3周の後）の VmRSS・VmHWM・RssAnon・RssFile と mapping ごとの内訳（libsekka.so・sekka.so・辞書）、および定常の差を `[RSS]` の行に出す。マーカーは `e2e`・`fulldict`・`record_only`。`SEKKA_E2E_REQUIRE_FULLDICT=1` の下で skip されずに走る。
2. 計測は `e2e/conftest.py` の隔離 fixture 経由だけで行い、`dbus-run-session` を使わず、`~/.config/fcitx5` に書かない（N11）。
3. SC6（憲章分）: 憲章が (a)「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」と記し、「コード内のコメント、およびコミットメッセージは日本語で作成しなければならない」の文が残っていない。(b) `immutable_dict.rs` の mmap を `unsafe` の例外として記し、`// SAFETY:` コメントを条件にしている（その箇所 `immutable_dict.rs` に `// SAFETY:` が実在する）。(c) RSS の上限を、この task で測った差（VmRSS、Sekka 有り−無し、フル辞書の定常）を 5MB 刻みで切り上げた値（差が 20MB 以下なら 20MB）として記し、指標・時点・基準・内訳と計測するテスト `e2e/test_rss_budget.py` を併記している。Log に `[RSS]` の行と上限の計算がある（DOCS-AUDIT 行21・22、コメント言語の行）。
4. 憲章の他の節と `libsekka/src/dictionary/immutable_dict.rs` に差分が無い。

## Verify

```bash
export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && (cd e2e && pytest -s -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T005 test_rss_budget.py) && grep -qF '公開サブツリー' .specify/memory/constitution.md && ! grep -qF 'コード内のコメント、およびコミットメッセージは日本語で' .specify/memory/constitution.md && grep -qF 'immutable_dict.rs' .specify/memory/constitution.md && grep -qF '// SAFETY:' .specify/memory/constitution.md && grep -qF '// SAFETY:' libsekka/src/dictionary/immutable_dict.rs && grep -qF 'VmRSS' .specify/memory/constitution.md && grep -qF 'test_rss_budget.py' .specify/memory/constitution.md
```

Heavy: yes

## Log

- 2026-11-25 — created by planner
- 2026-11-25 — build_T005: `e2e/test_rss_budget.py` を新設（`e2e`・`fulldict`・`record_only`。`sekka_session_factory` の隔離 fcitx5 の pid だけを読む。Sekka 無しは `enable_addons=("keyboard","dbus","dbusfrontend")`、Sekka＋フル辞書は FocusIn 後・最初の Ctrl-J 後・20語×3周後。`/proc/<pid>/status` の VmRSS・VmHWM・RssAnon・RssFile と smaps の libsekka.so・sekka.so・辞書の Rss を `[RSS]` 行に出し、定常の差を出す。assert は pid と値の取得だけ）。憲章を更新（4.0.0→5.0.0）: コメント言語（公開サブツリー内は英語、それ以外は日本語。旧文は削除）、`unsafe` の例外 `immutable_dict.rs` の `Mmap::map`（`// SAFETY:` 必須、:49-62 に実在、コードは無変更）、RSS の上限 20MB→45MB と指標・時点・基準・内訳・`e2e/test_rss_budget.py`。他の節は無変更。
- 2026-11-25 — build_T005 RSS 実測（隔離 fcitx5、3回、他の coder なし）。1回目: `[RSS] Sekka無し/FocusIn後 VmRSS=21344kB VmHWM=23208kB RssAnon=11876kB RssFile=9468kB` / `[RSS] Sekka+フル辞書/FocusIn後 VmRSS=26336kB ... 内訳 libsekka.so=1440kB sekka.so=124kB 辞書=64kB` / `[RSS] Sekka+フル辞書/最初のCtrl-J後 VmRSS=31136kB ... 辞書=4800kB` / `[RSS] Sekka+フル辞書/20語x3周後（定常） VmRSS=61920kB VmHWM=61920kB RssAnon=17396kB RssFile=44524kB 内訳 libsekka.so=1504kB sekka.so=124kB 辞書=33436kB` / `[RSS] 差 = 61920kB − 21344kB = 40576kB（40.6MB）`。2回目: 定常 62156kB − 21364kB = 40792kB（40.8MB）。3回目（Verify 本体）: 定常 61872kB − 21376kB = 40496kB（40.5MB）。上限の計算: 最大 40.8MB（1MB=1000kB）を 5MB 刻みで切り上げ → 45MB（>20MB なので書き換え）。内訳: RssAnon 増 約5.5MB＋libsekka.so/sekka.so 約1.6MB ≈ 7MB、辞書 mmap 33,436kB ≈ 33MB。
- 2026-11-25 — build_T005 Verify: pass（exit 0、pytest 2 passed、SEKKA_E2E_REQUIRE_FULLDICT=1 で skip なし、grep 7件すべて成立）。ready。
- 2026-11-24 — orchestrator Verify (sidecar gsd-path-verify/task-t005-verify): pass, exit 0; output tail:
  ```
     Compiling core_detect v1.0.0
     Compiling multiversion_no_op v1.0.0
     Compiling simdutf8 v0.1.5
     Compiling log v0.4.29
     Compiling fxhash v0.2.1
     Compiling strsim v0.11.1
     Compiling encoding_rs v0.8.41
     Compiling crossbeam-epoch v0.9.18
     Compiling syn v3.0.6
     Compiling syn v2.0.117
     Compiling fs2 v0.4.3
     Compiling memmap2 v0.9.11
     Compiling parking_lot v0.11.2
     Compiling sled v0.34.7
     Compiling serde_derive v1.0.228
     Compiling multiversion-macros v0.9.0
     Compiling multiversion v0.9.0
     Compiling sekka v0.6.0 (/home/yuta/.gsd-path/projects/e02add6e82256ac8c8453b59d0d0ce5577b9b54812ce657dc63c2fa205a2a8e8/92c8130e6b40bf312828bfb261531df2c3361b99ea73f753fe90e7e7985a862b/verify/task-t005-verify/libsekka)
      Finished `release` profile [optimized] target(s) in 3.90s
      Finished `release` profile [optimized] target(s) in 0.02s
  ```
