# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 2

## T001 — 憲章を PATCH 6.2.1 に改訂し（DOCS-AUDIT: pass

検査方式: reconstructed product（verify sidecar、review base 8bb10e5。plan build-repair 後の再レビュー: `git diff accca28 8bb10e5` で T001・T002 の task file と INTENT.md は不変、PLAN.md の変更は wave 3 の Goal の追記と Intent coverage の `| SC8 | T009 | AC1 |` の1行だけで、wave 1 の task・持ち分・Held-out checks は変わらない。landing 8d35504・67582fc は 8bb10e5 の祖先）。landing 8d35504 の親は記録された base 481f293 と一致。`git diff 481f293 8d35504` を検査した。Verify の証拠は orchestrator の isolated Verify（`.git/gsd-path/dispatch/gsd-path-M024/T001/manual-2026-12-09T131512+0000/verify.json`、sidecar task-t001-verify、base 481f293、exit_code 0、stderr 空）と task の Log の「orchestrator Verify ... pass, exit 0」。

- ✅ T001/AC1 — Verify（exit 0）が `**Version**: 6.2.1`、HTML コメントの外に「公開ミラーあり」も M005 も無いこと、構成図の `└── windows-sekka/` の行に M028、原則 IV に M027、保留TODO の行が M027 であることを assert して通った。diff でも `constitution.md:38` の基本方針「公開ミラーはまだ無く、M028で立ち上げる予定。」、`:74` の構成図の行、`:259` の「計測はM027で行い」、`:18` の「保留TODO: Windows の指標の計測は M027 で行う」、`:349` の版の行「6.2.1 | Ratified 2026-03-03 | Last Amended 2026-12-09」を確かめた。同期影響レポートは 6.2.0 → 6.2.1（PATCH、DOCS-AUDIT の裁定 #3・#4 を引用）に書き換わり、旧い文言を引いていない。基本方針の冒頭の「windows-sekkaは公開ミラーで公開する」と原則の公開サブツリーのコメントを英語にする規定は変わっていない（diff の hunk にない）。
- ✅ T001/AC2 — Verify が `CLAUDE.md` の `| \`windows-sekka/\` |` の行に「公開ミラーあり」が無く M028 があること、「言語」の節の行が `libsekka/`・`fcitx5-sekka/`・`windows-sekka/` の3つを挙げること、`@.specify/memory/constitution.md` の行が残ることを確かめて通った。diff は `CLAUDE.md:14` と `:71` の2行だけで、`libsekka/`・`fcitx5-sekka/` の行の「公開ミラーあり」は不変。
- ✅ T001/AC3 — `git diff 481f293 8d35504` の hunk は同期影響レポート（1〜21行）・基本方針の windows-sekka の1行・構成図の1行・原則 IV の1行・版の行だけで、45MB・200ms・100ms・5ms・1ms の文、品質ゲートの表、他の原則は触れていない。`--numstat` の変更は `.project/tasks/T001-constitution-6-2-1.md`・`.specify/memory/constitution.md`・`CLAUDE.md` のみ（task file は frontmatter の `status`/`agent`/`base` と Log の追記だけで、契約の本文は不変）。
- ✅ T001/AC4 — 作者の PR での承認と DOCS-AUDIT の Planned の記入は task の外と明記された作業で、landing の diff に DOCS-AUDIT は含まれない（範囲外を触っていない）。参考: sidecar の `.project/research/DOCS-AUDIT.md:643` 以降の User rulings の Planned は既に `T001` が入っている。PR での承認は final review の対象。
- ✅ T001/IF1 — Interface contract は `None`。文書だけを変え、他の task と受け渡すものは無い（diff で確認）。
- ✅ 憲章の改訂ルール（ガバナンス）: 明確化だけなので PATCH（6.2.0 → 6.2.1）、Ratified は据え置き、Last Amended は land の日 2026-12-09、同期影響レポートは版・変更箇所・理由・DOCS-AUDIT の裁定・保留TODO を新しい版に合わせている。文書は日本語。

Warnings (non-blocking):
- none

Contract violations (blocking):
- none

## T002 — libsekka の C ABI にページ・ラベル・UI のページ送り・SandS と sticky・ヒントのキーの設定・プリエディットの状態の関数を足し、capi.rs の単体テストで fcitx5-sekka の今の結果と同じことを固める: pass

検査方式: reconstructed product（verify sidecar、review base 8bb10e5。plan build-repair 後の再レビュー: `git diff accca28 8bb10e5` で T001・T002 の task file と INTENT.md は不変、PLAN.md の変更は wave 3 の Goal の追記と Intent coverage の `| SC8 | T009 | AC1 |` の1行だけで、wave 1 の task・持ち分・Held-out checks は変わらない。landing 8d35504・67582fc は 8bb10e5 の祖先）。landing 67582fc の親は 8d35504（T001 の landing）で、記録された base 481f293 とは異なるが、T001 と files が重ならないので task の patch（`libsekka/src/capi.rs`・`libsekka/src/key_options.rs`・task file）は base 481f293 にそのまま当たり、orchestrator の isolated Verify も base 481f293 の sidecar で走った（`verify.json` の `base` が 481f293、`location` が `sidecar gsd-path-verify/task-t002-verify`、exit_code 0）。Verify の証拠はその verify.json と task の Log。

- ✅ T002/AC1 — verify.json の stdout に `capi::tests::page_functions_after_kanji_and_two_ctrl_j ... ok` と `capi::tests::e1_page_functions_follow_the_candidate_list_formula ... ok`。テストの中身（diff）: `page_` は `Kanji` + Ctrl-J + Ctrl-J の直後（16件）に `page_of == (0, 7, 3, 0)`、ラベル `a. `〜`l. `、選択位置 0、Ctrl-N/Ctrl-P でページをまたぐと選択位置を含むページを返す。`e1_` は 0件（未入力・入力中・第1候補）・1件（`Kandou;aida` の 間道）・7・8・14・15件の全位置と `1234567890` で、`sekkacandidatelist.cpp:47`（`(cursorIndex_ / pageSize_) * pageSize_`）・`:63`（`min(pageSize_, totalSize_ - pageStart_)`）と同じ式で先頭・件数・総ページ・現在ページ・ラベルを比べ、範囲外の位置（件数・-1・k）は NULL、最後のページ（15件の3ページ目）は `(14, 1, 3, 2)` とラベル1つ。E1（held-out、PLAN の Held-out checks `libsekka/src/capi.rs::e1_`）は通過。
- ✅ T002/AC2 — verify.json の stdout に `e13_ui_page_moves_stop_at_the_first_and_last_page`・`e12_sticky_and_hint_keys_with_modifiers_are_turned_off`・`sands_trigger_order_does_not_change_a_space_tap`・`preedit_state_follows_input_and_conversion`・`preedit_state_while_registering_follows_the_innermost_step` がいずれも ok、全体で `617 passed; 0 failed; 1 ignored`（ignored は既存の `user_dict.rs:1576` の計時テストで、この diff に `#[ignore` の追加は無い）。`new_functions_on_a_null_context_return_their_defaults` が NULL の既定値を確かめる。E12（held-out）: `e12_` は sticky に Ctrl・Shift・Alt・Super を付けると 0 で sticky_keysym 0、打鍵が無効の結果と一致、修飾無しの `(0x3B, 0)` は 1 で効く。ヒントは Ctrl・Shift 付きで 0 と `hint_key() == None` と 間道 に絞り込まれないこと、修飾無しで絞り込まれることを確かめる。E13（held-out）: `e13_` は最初のページの `prev_page`・最後のページの `next_page`・`select_page` の 3/-1/`c_int::MAX` が 0 を返し、選択・候補・プリエディットが変わらず、`sekka_context_poll_output` が NULL。途中のページでは新しいページの先頭が選ばれ、何も確定しない（`sekkacandidatelist.cpp:165-171` の `hasPrev`/`hasNext`/`moveToPage` と同じ）。
- ✅ T002/AC3 — Verify の python の部分（base c7bb533 の `capi.rs` と全 `pub extern "C" fn` のシグネチャを比べ、37件以上で変化なし、12関数と3定数の存在）と、`cargo cinstall` のヘッダの grep（12関数と `SEKKA_PREEDIT_CONVERTED`）が exit 0 で通った（verify.json の stderr に `Building header file using cbindgen`・`Installing header file`）。diff でも既存の関数は `sekka_context_set_hint_key`・`sekka_context_get_preedit`・`sekka_context_select_candidate` の本体を内部関数（`set_hint_keysym`・`preedit_text`・`select_candidate_at`）に括り出しただけで、元のロジックはそのまま移っている（`select_candidate_at` は戻り値 bool を足したが、`sekka_context_select_candidate` はそれを捨てる）。`sekka_context_set_selection_keys` の doc はページの関数への案内を足しただけ。
- ✅ T002/AC4 — `sands_trigger_order_` は `set_sands` を先・後の両方の順と、変換キーに修飾無しの Space を含む・含まないの4通りで、`space_is_trigger` が `set_trigger_keys` の結果のまま、単独の Space が含むときは変換（`漢字`）、含まないときは空白（`Kanji ` を確定）になることを確かめて ok。`preedit_state_` は空 → 0、ローマ字 → 1、Ctrl-J の後 → 2、選び直し・Ctrl-N・Esc で戻った後・Ctrl-G で戻った後 → 2、Enter の後 → 0、第1候補にローマ字を打ち足した直後（`Kandou^ka`）→ 1、ヒントの入力中（Ctrl-J の前と後）→ 1、保留の sticky だけ → 1、単語登録中は一番内側の段に従う値（空 0・入力 1・変換 2）を固定し、その値を `sekka_context_get_preedit_state` の doc に書いている。
- ✅ T002/AC5 — Verify の `cargo fmt --check`・`cargo clippy --all-targets -- -D warnings`・`cargo clippy --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings`・`cargo test` が `set -euo pipefail` の下で exit 0。既存のテストの期待値: `capi.rs` のテストの module への変更は `use crate::key_options::KeyOptions;` と末尾への追加だけで、既存のテストの行の削除は無い。N7: `new_functions_on_a_null_context_return_their_defaults` が新しいコンテキストの `hint_key() == None` と `KeyOptions::default()` を確かめ、`context.rs` は変更なし（diff に無い）。`e2e/` は Verify の `git diff --quiet c7bb533020cae5bea93c90f9da203b9482d66161 -- e2e` で base と同じ。
- ✅ T002/IF1 — 12関数と3定数が契約のとおりの名前・引数・戻り値で `capi.rs` にある（diff の `sekka_context_get_preedit_state(ctx: *mut SekkaContextFfi) -> c_int` から `sekka_context_set_hint_key_with_modifiers(ctx, keysym: u32, modifiers: u32) -> c_int` まで、`SEKKA_PREEDIT_EMPTY/INPUT/CONVERTED: c_int = 0/1/2`）。どれも `#[no_mangle] pub unsafe extern "C"`、NULL で早く返し、本体を `catch_unwind` で包む。`unsafe` は `capi.rs` の中だけ（`key_options.rs` の追加は safe なメソッドと単体テストだけ）。docコメントは英語で全関数・定数・`KeyState::set_sands`・`set_sticky_keysym` に付く。
- ✅ T002/IF2 — 意味の総則（n・k・i の定義、`active()` に従うこと、開いている = n > 0）: `page_view`（diff）が `ctx.ctx.active()` の `get_candidates().len()`（`sekka_context_get_candidate_count` と同じ、`capi.rs:1724`）・`page_size()`（`context.rs:581`、選択キーの文字数）・`get_candidate_index()` を使い、n = 0 なら `None`（閉じている）。単語登録中に一番内側の段に従うことは `preedit_state_while_registering_follows_the_innermost_step`（ok）で `get_page_count > 0` を確かめる。
- ✅ T002/IF3 — `sekka_context_get_page_start`: `page_view` の `start = i ≥ 0 ? (i / k) * k : 0`、閉じている・NULL・パニックは -1（`map_or(-1, ...)`・`unwrap_or(-1)`）。`e1_`・`page_` ok、NULL テストで -1。
- ✅ T002/IF4 — `sekka_context_get_page_candidate_count`: `count = size.min(total.saturating_sub(start))`、閉じている・NULL・パニックは 0。`e1_` の最後のページ `(14, 1, 3, 2)`・`page_` の `(14, 2, 3, 2)` で確認、NULL テストで 0。
- ✅ T002/IF5 — `sekka_context_get_page_count`: `(total + size - 1) / size`、閉じている・NULL・パニックは 0。`e1_` の全件数で式と一致、NULL テストで 0。
- ✅ T002/IF6 — `sekka_context_get_current_page`: `start / size`（0 始まり）、閉じている・NULL・パニックは -1。`e1_`・`page_` で一致、NULL テストで -1。
- ✅ T002/IF7 — `sekka_context_get_page_label`: `0 ≤ position < count` のとき `format!("{}. ", selection_keys()[position])`、負の position は先に NULL、範囲外・閉じている・NULL・パニックは NULL。`e1_` の `assert_page_matches_formula` が全ラベルと位置 count・-1・k の NULL を確かめ、`page_` が `a. `〜`l. ` を確かめる。解放は既存の `sekka_free_string`（テストの `page_label` がそれで解く）。
- ✅ T002/IF8 — `sekka_context_next_page`・`prev_page`・`select_page`: 条件は `start + size < total`・`start > 0`・`checked_mul` で `page * size < total`（負の page は先に 0）。選ぶのは `select_candidate_at`（`sekka_context_select_candidate` と同じ本体）で何も確定しない。それ以外は何も変えず 0。`e13_` ok（端・範囲外・`c_int::MAX` で 0 と状態不変、途中のページで先頭を選び `poll_output` が NULL）。
- ✅ T002/IF9 — `sekka_context_get_preedit_state`: `preedit_text(ctx)`（`sekka_context_get_preedit` と同じ文字列）が空なら `SEKKA_PREEDIT_EMPTY`、`active().has_staged_candidate()` か候補ありなら `SEKKA_PREEDIT_CONVERTED`、ほかは `SEKKA_PREEDIT_INPUT`、NULL・パニックは `SEKKA_PREEDIT_EMPTY`。単語登録中の値は doc に書かれている。`preedit_state_` の2本が ok。
- ✅ T002/IF10 — `sekka_context_set_sands`: `KeyState::set_sands`（`key_options.rs`、SandS だけ変えて `clear()` で押されたままの Space と保留の sticky を捨てる）を呼んで 1、NULL・パニックは 0。`sands_trigger_order_` と `set_sands_changes_only_sands_and_drops_the_state` が ok、N7 のテストで新しい context は `KeyOptions::default()`（SandS 無効）。
- ✅ T002/IF11 — `sekka_context_set_sticky_key`: `modifiers != 0` なら `set_sticky_keysym(0)` で無効にして 0、ほかは `set_sticky_keysym(keysym)`（0 は 1、`is_valid_sticky_keysym` で受け付け、受け付けなければ無効にして 0、`clear()` で状態を捨てる、SandS と `space_is_trigger` は不変）の後に `apply_hint_key()`（同じキーなら sticky が勝つ）。NULL・パニックは 0。`e12_` が修飾付き 0・修飾無し 1・`a` で 0・SandS と trigger の保持・ヒントと同じキーで `hint_key() == None` を確かめて ok。
- ✅ T002/IF12 — `sekka_context_set_hint_key_with_modifiers`: `modifiers != 0` なら `set_hint_keysym(ctx, 0)` で無効にして 0、ほかは `set_hint_keysym(ctx, keysym)`（`sekka_context_set_hint_key` と同じ本体・戻り値）。NULL・パニックは 0。`e12_` が Ctrl・Shift で 0 と `hint_key() == None`、修飾無しの `;` で 1 と絞り込み、`a` で 0 を確かめて ok。
- ✅ T002/IF13 — M023 の4関数（`sekka_context_set_trigger_keys`・`sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key`）は diff で変更されていない（`sekka_keysym_from_windows_key` は hunk の文脈行にしか現れない）うえ、Verify のシグネチャ比較が base c7bb533 と同じことを確かめた。この bullet の契約文の `sekka_keysym_from_windows_key` の6引数の形は、実物（`capi.rs:2424-2433`、`out_keysym`・`out_modifiers` を加えた8引数で戻り値 `c_int`）と違う記述の誤りだが、T002 はこの関数を作りも呼びもせず「形と意味のまま変えない」ことだけを負うので、T002 の合否には影響しない。後の task（T005・T006）の契約文は accca28 で直されている（8bb10e5 でも同じ）。

Warnings (non-blocking):
- T002 の Interface contract の M023 の4関数の bullet に残る `sekka_keysym_from_windows_key` の6引数の形は誤記（実物は8引数・戻り値 `c_int`）。T002 には影響しないが、T003（サーバ、Rust で呼ぶ）を含む後の task が T002 の契約文を引くときは実物の `capi.rs` に従うこと。
- `e1_` の比較の式（`candidate_list_formula`）はテストの中の書き写しで、fcitx5-sekka の C++ を実行して比べるものではない。式は `sekkacandidatelist.cpp:47`・`:63`・`:165-168` と一致することをこのレビューで読んで確かめた。実の C++ との一致は T005（既存の E2E を期待値を変えずに通す）で縛られる。

Contract violations (blocking):
- none

## Intent coverage

### SC1 — 仮想環境のメモ帳で `Kanji` + Ctrl-J + Ctrl-J を打つと、プリエディットの近くに候補ウィンドウが出て、既定の選択キー `a` `s` `d` `f` `j` `k` `l` のラベルが付いた1ページ7件の候補が縦に並び、1ページ目の先頭を選んでいる。ラベルのキーを押すとそのページのその位置の候補が確定し、改行は入らない。候補をマウスでクリックしてもその候補が確定する。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。: pass
- ✅ wave 1 の持ち分（PLAN の Intent coverage で T002/AC1）: libsekka のページ・ラベルの関数が `Kanji` + Ctrl-J + Ctrl-J の直後にページの先頭 0・7件・ラベル `a. `〜`l. `・選択位置 0 を返し、ラベルのキー `s` がそのページの位置の候補を確定する（`page_functions_after_kanji_and_two_ctrl_j` ok、T002 の verify.json）。E1（held-out）: `e1_page_functions_follow_the_candidate_list_formula` ok（候補 0・1・7・8・14・15 件と最後のページ）。N1（judgment）: libsekka の関数は候補を並べ替えず、ページは選択位置からの式だけで決まる（diff の `page_view`）。メモ帳での表示・クリック・手順書の記録（surface）と E2・N4 は T004・T007（wave 2）の持ち分で、この wave の失敗ではない。

### SC7 — `capi.rs` の単体テストが足したページ・ラベル・キー・プリエディットの状態の関数を確かめ、Windows の CI のジョブ（候補のページ・ラベル・選び直し・文字種・ヒントの打鍵列を含むサーバの統合テスト）が緑。: pass
- ✅ wave 1 の持ち分（T002/AC2）: T002 の verify.json で `capi::tests::` の `e1_`・`page_`・`e13_`・`e12_`・`sands_trigger_order_`・`preedit_state_`（2本）と NULL の既定値のテストが ok、libsekka 全体 617 passed・0 failed、Windows ターゲットの clippy も通過。E12（held-out）: `e12_sticky_and_hint_keys_with_modifiers_are_turned_off` ok。E13（held-out）: `e13_ui_page_moves_stop_at_the_first_and_last_page` ok。N6（judgment）: Verify のシグネチャ比較（base c7bb533 の全既存関数で変化なし）と diff の読み（既存3関数は本体の括り出しだけで意味不変、doc は案内の追記だけ）で、既存の関数の形と意味は変わっていない。E14 と Windows の CI のジョブ（サーバの統合テスト）の緑は T003 と PR の CI の持ち分で、設計どおり未到来。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye:
  - T002 の契約文の `sekka_keysym_from_windows_key` の6引数の形は誤記（実物は `capi.rs:2424-2433` の8引数）。T005・T006 は accca28 で直ったが、T003 の brief が T002 の契約文を引く場合は実物に従うよう注意。
  - 設計どおり未到来: 憲章 6.2.1 の作者による PR での承認（T001/AC4）、SC1 の surface（T004・T007）、SC7 の Windows の CI の緑（T003・PR の CI）。
