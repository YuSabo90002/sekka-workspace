# Intent — fcitx5-sekka M010

Lane: quick   <!-- libsekka の SandS・sticky shift と C ABI（1 task）、fcitx5-sekka の離しイベントの受け渡し・設定・E2E・README（1 task、前者に依存）の2つで1 wave に収まる。RESEARCH・NEEDS-USER の未決が無く、wave をまたぐ統合リスクも無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: fcitx5 でのキー入力（アプリに確定する文字列）, fcitx5 の Sekka の設定（fcitx5-configtool）, fcitx5-sekka の README

## Summary

公開 fcitx5-sekka の Issue #1「SandSとsticky key」（2026-11-28、本人が作成）を実装する。Sekka は大文字の位置で変換の種類を決める（`Kanji`・`kanJi`・`OkonaU`）ため、Shift を打つ回数が多い。M010 は、Space を押している間を Shift にする SandS と、`;` の次の1文字を大文字にする sticky shift を libsekka に入れ、fcitx5-sekka は離しイベントと設定を libsekka に渡すだけにする。どちらも設定で ON/OFF でき、既定は OFF。IM の機能なので、IM を無効にすれば（ゲームなど）SandS も効かなくなる。

## Problem

- Sekka の操作は大文字の位置に依存し（`fcitx5-sekka/README.md:12`、`libsekka/README.md:12-19`）、Shift の押し下げが多い。Issue #1 の本文: 「LinuxのSKK等の実装ではこれらの機能をインプットメソッド側に持たせていないが、インプットメソッドに持たせるメリットが高そう。」
- 本家 Sekka（`kiyoka/sekka` の `emacs/sekka.el:109`・`:226-242`・`:1031-1042`）には sticky shift（`;`、既定 OFF）があるが SandS は無い。本実装では sticky shift を v1.0 の Phase 01.1 で将来の候補として見送った（`.planning/milestones/v1.0-phases/01.1-original-sekka-operation-model/01.1-CONTEXT.md:125`）。
- 今は fcitx5-sekka が離しイベントを捨て（`fcitx5-sekka/src/sekka.cpp:82`）、libsekka も無視する（`libsekka/src/capi.rs:851`）。C ABI の `sekka_context_process_key_event` には既に `is_release` 引数がある。設定を libsekka に渡す C ABI の関数は無い。

## Users

開発者本人（yuta、単独）と、公開 fcitx5-sekka・libsekka の利用者（日本語話者）。

## Success criteria

1. SandS を ON にすると、`Space押す → k → Space離す → a n j i → Ctrl-J` で、`Kanji` + Ctrl-J と同じ「漢字」の候補が出て確定できる（E2E で確定文字列を確かめる）。
2. SandS が ON でも、Space を単独で押して離すと Space が1つ入る（OFF のときの Space と同じ結果）。押しっぱなしのオートリピートで押しイベントが繰り返し来ても Space は増えず、離したときに1つだけ入る。
3. sticky shift のキーを `;` にすると、`; k a n j i → Ctrl-J` で「漢字」になり、`; ;` で `;` が1つ入る。
4. 既定は両方 OFF で、OFF のときは Space の長押し・`;` の入力を含め、挙動が今と同じ（既存の単体テスト・ctest・E2E の期待値を変えずに通る）。例外は1か所だけ: 設定のキーの集合をちょうど一致で固定する `e2e/test_config_trigger_key.py:117` の期待の集合に、SC5 の `SandS`・`StickyShiftKey` を足す（C2）。そのテストの他の assert と、ほかの既存テストの期待値は変えない。
5. fcitx5 の Sekka の設定に「SandS」（真偽、既定 OFF）と「sticky shift のキー」（空なら OFF、既定は空）が出て、値を変えて設定を読み直すとすぐ効く（E2E で隔離 fcitx5 の設定を変え、SC1・SC3 の打鍵の結果が変わることを確かめる）。sticky shift のキーには印字できる記号（英数字・Space 以外）だけを受け付ける。
6. `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に、2つの機能・設定項目・打鍵の例（SC1・SC3 と同じもの）・端の挙動（E1・E8・E9）が同じ内容で書かれている（憲章 III「独自バインディングは文書化」、README.en.md は README.md と同じ内容）。
7. project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | adjacency | held-out | Space を押している間に英字以外（数字・記号・Enter・BackSpace・Ctrl-J など）を打つと、そのキーは Shift なしで通常どおり処理し、Space を離したときに Space は出さない（Space は修飾キーとして使われた扱い） |
| E2 | SC1 | ordering | held-out | 押しが重なる打鍵（`a` 押す・離す、Space 押す、`b` 押す、Space 離す、`b` 離す）は `aB` になる。Shift を掛けるかは英字の押しの時点で Space が押されているかだけで決め、時間（タイムアウト）は見ない |
| E3 | SC1 | adjacency | held-out | 候補ウィンドウを開いている間の SandS は、その時点で Shift+英字（押している間に英字を打った場合）または Space（単独で押して離した場合）を打ったのと同じに扱う |
| E4 | SC2 | adjacency | held-out | 変換キー（TriggerKey）に Space を設定し SandS も ON のとき、Space を単独で押して離すと、離した時点で変換キーとして働く。押している間の英字には Shift が掛かる |
| E5 | SC2 | concurrency | held-out | Space を押している間にフォーカスが外れるかリセットされると、押している状態を捨てる。後から来る Space の離しは無視し、何も出さない |
| E6 | SC2 | empty | held-out | 押しを見ていない Space の離し（IM を有効にする前から押していた場合など）は食わずにアプリへ素通しする |
| E7 | SC2 | adjacency | held-out | 本物の Shift・Ctrl・Alt・Super と一緒に押した Space は SandS の対象外で、今と同じ処理 |
| E8 | SC3 | adjacency | held-out | `;` の次に英字以外の印字キー（数字・記号）を打つと、`;` を入れてから、そのキーを通常どおり処理する（打ったものは失わない） |
| E9 | SC3 | empty | held-out | `;` の次の BackSpace は sticky を取り消すだけで、何も消さない（本家の `;` + C-h と同じ） |
| E10 | SC3 | adjacency | held-out | `;` の次に Enter・Ctrl-J・Esc など文字にならないキーを打つと、`;` を入れてから、そのキーを通常どおり処理する（E8 と同じ規則） |
| E11 | SC3 | empty | held-out | `;` を押して次を打つ前は、プリエディットに `;` を仮に表示し、次の英字で大文字に置き換える |
| E12 | SC3 | concurrency | held-out | `;` の後にフォーカスが外れると sticky を捨てる（何も確定しない） |
| E13 | SC5 | encoding | criterion SC5 | |
| E14 | SC3 | idempotency | held-out | sticky と SandS の両方が ON で `;` → Space 押す → `k` は `K` が1つ（Shift は二重に掛からず、sticky はそこで消費される） |
| E15 | SC5 | concurrency | held-out | キーを押している最中に設定が変わったら、設定を反映するときに Space を押している状態と sticky を捨てる |
| E16 | SC4 | boundary | criterion SC4 | |
| E17 | SC6 | none | dismissed | 文書の記述の有無だけで、データの形が無い |
| E18 | SC7 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

裁定（2026-11-28）: 「端のケース: 全部おすすめ」（E1〜E15 のおすすめ案）。E16〜E18 は SC4・SC6・SC7 の行を埋めるために足したもので、内容は各 SC の文言そのまま。

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | キー入力の内容（どのキーを押したか・離したか、その時刻）をログに残すこと | judgment | libsekka・fcitx5-sekka の差分に、keysym・押し下げの状態・打鍵列を書き出すログ（`FCITX_INFO`・`eprintln!`・`log` など）が足されていないか |
| N2 | SC7 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N3 | SC2 | 離しイベントの扱いとして、キー入力の内容をログに残すこと | judgment | N1 と同じ（Space の押し・離しの状態を書き出すログが足されていないか） |
| N4 | SC3 | sticky の状態の扱いとして、キー入力の内容をログに残すこと | judgment | N1 と同じ（sticky の状態・打鍵列を書き出すログが足されていないか） |
| N5 | SC4 | 既定 OFF のまま既存の利用者の Space 長押しや `;` の挙動を黙って変えること | criterion SC4 | |
| N6 | SC5 | 設定を、fcitx5 の設定フレームワーク以外（独自のファイルや環境変数）に隠すこと | criterion SC5 | |
| N7 | SC6 | none | dismissed | 文書の追記で、人に害を与えうる振る舞いが無い（内容の正しさは SC6 で確かめる） |

裁定（2026-11-28）: 「N1: judgment」。N2 は M009 と同じ検証の安全の制約（Constraints）を禁止事項として写したもの。

## Scope: in

- libsekka: SandS（Space の押しと離しの順で Shift を掛ける状態）と sticky shift（設定したキーの次の英字を大文字にする状態）を、キーの解釈の層に入れる。英字 a–z だけに Shift を掛ける。リセット・設定の反映で両方の状態を捨てる。
- libsekka の C ABI: SandS の ON/OFF と sticky shift のキーを渡す関数を1つ足し（`sekka_` 接頭辞、パニックを捕捉）、`sekka_context_process_key_event` の `is_release` を実際に使う。`capi.rs` の単体テスト。
- fcitx5-sekka: 離しイベントを捨てずに `is_release` 付きで渡す。設定2項目（`sekkaconfig.h`）と、その値を libsekka に渡すこと。GoogleTest。
- `e2e/`: SC1〜SC5 の E2E（隔離ハーネスの `process_key` の `is_release` を使う）。
- `fcitx5-sekka/README.md`・`README.en.md` の追記（SC6）。

## Scope: out (vetoes)

- タイムアウト（押している時間）で SandS を判断すること — Q2「おすすめ案のとおり（タイムアウト無し、英字のみ Shift）」。
- 英字以外（数字・記号）に Shift を掛けること、配列（JIS・US）ごとの Shift 記号表 — 同上。本家の sticky の数字・記号の表も入れない。
- fcitx5-sekka（C++）側で SandS・sticky shift を判断すること — Q1「A（libsekka）」。
- 既定を ON にすること、設定なしで常に有効にすること — Q4「A（両方とも設定で ON/OFF、既定 OFF）」。
- Windows 対応・TSF のフロントエンド（2026-11-28 の相談は実現性の確認で、M010 では実装しない）。
- 性能の上限 #7・#8 の計測を足すこと — accept-drift。
- 版の文字列の変更と公開ミラーへの push（公開は ship と merge の後の手作業）。
- `.planning/`・`specs/` の書き換え。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。
- 憲章: キーの解釈は libsekka の責務。FFI 関数はパニックを捕捉する。`unsafe` は `capi.rs` に限る。fcitx5-sekka は libsekka の結果を改変しない。設定は fcitx5 の設定フレームワーク（`Configuration` マクロ）で持つ。独自のバインディングは文書化する（原則 III）。
- 将来の Windows 対応（TSF）で、フロントエンドが押しと離しを渡すだけで同じ挙動になるように、判断に時計やプラットフォーム固有のイベントを使わない。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントは英語。
- integration は pull-request。CI が通ってから merge する（憲章）。
- Project verify は M009 と同じコマンド（`.project/archive/009-ci-rust-toolchain-pin/plan/PLAN.md`）。

## Current state (brownfield only)

- **What exists**: master `dbed14a`（M009 取り込み後）、公開は v0.7.2 で未公開の差分なし。project verify がすべて通る（tools/tests 60、cargo test 557 passed・1 ignored、ctest 86/86、E2E 293 passed + 1 xfailed、RSS の差 40.2MB）。libsekka の状態機械と C ABI は `context.rs`（7,246行）・`capi.rs`（6,663行）に集中している。fcitx5-sekka は約2,100行で、`keyEvent` は離しイベントと単独の修飾キーを libsekka に渡さない。入力中の Space は確定文字列に足される（D-158）。`;` はローマ字の文字（`capi.rs` の `is_romaji_char`）。変換キーは `TriggerKey`（既定 Ctrl-J、Space にもできる、D-111）。
- **Must not break**: 両方 OFF のときの変換・確定・登録・選び直しの挙動（M001〜M009）、既存の C ABI の関数のシグネチャ、公開ミラーの手順。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。#7・#8 は accept-drift。原文: 「#7 accept-drift, #8 accept-drift」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- `context.rs`・`capi.rs` が大きく、キーの解釈の入口（`sekka_context_process_key_event` の分岐）に状態を足すと既存の分岐（D-03・D-158・D-185 など）と絡む。両方 OFF のときに既存の期待値が変わらないこと（SC4）で守る。
- fcitx5 が離しイベントを IM に渡す順序・オートリピートの送り方は、隔離 fcitx5 の E2E（DBus の `ProcessKeyEvent`）と実機で違うかもしれない。E2E は DBus から押し・離しを直接送るので、実機の確認は ship 前に手で行う。

## Open questions

- none

## Corrections

- C1 2026-11-28: 「前提: むしろ、ゲームで遊ぶ時など無効化しないといけないシチュエーションが容易に想像できるので、IMを無効にすることによってSandSなどを無効化できた方が取り回しが良いだろう」
- C2 2026-11-29: 「1: test_config_trigger_key.py:117 の期待集合に SandS・StickyShiftKey を足すのを SC4 の例外として認める」（build の T002 で、SC5 の設定2項目を足すと `test_設定スキーマにあいまい検索閾値の項目が無い` の `assert set(value[1].keys()) == {"DictionaryPath", "UserDictionaryPath", "TriggerKey"}` が必ず落ち、SC4 と衝突したため。SC4 に例外を1か所足した）
