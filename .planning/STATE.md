---
gsd_state_version: "1.0"
current_phase: 05
status: completed
stopped_at: Phase 05 complete — all phases complete
last_updated: "2026-09-26T08:21:14.341Z"
last_activity: 2026-09-26
last_activity_desc: Phase 05 complete
state_head: c1b33d31f80b524795145339683b81ac57ffe222
progress:
  total_phases: 11
  completed_phases: 11
  total_plans: 52
  completed_plans: 52
  percent: 100
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-09-26)

**Core value:** ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。
**Current focus:** 本milestone完了（11/11 phases, 52/52 plans）— 次の milestone は未設定

## Current Position

Phase: 05
Plan: Not started
Status: All phases complete
Last activity: 2026-09-26 — Phase 05 complete

Progress: [████████████████████] 52/52 plans (100%) — 11/11 phases complete

Phase 01.3（句読点・ASCII記号の本家準拠化）と Phase 01.4（学習の記録配線）をともに完了扱いにした
（2026-09-22）。01.3 は UAT 16 pass / 1 issue / 1 skip・VERIFICATION passed 8/8 で実体は完了済み
だったが ROADMAP のチェックが未更新のまま残っていた。唯一の issue（学習が同一セッション内でも
効かない）は 01.4 を挿入した原因そのもので、01.4-UAT テスト1 の実機再検証で解消を確認した。

Phase 01.4 は 4/4 plans 完了・VERIFICATION passed（7/7 truths、実機leg含む）・UAT 1/1 pass・
SECURITY threats_open 0（18脅威すべて closed）・VALIDATION nyquist-compliant。学習は
`flush_last_commit` 一箇所から記録され、同一セッション内の再変換で先頭に来る。ただし
`sekka_context_save_dictionaries()` は未実装スタブ（D-42）のままで、プロセス終了で学習は消える
—— 永続化の検証は Phase 4 の担当。

Phase 02.1（あいまい検索と辞書フォーマットの本家準拠化）は 6/6 plans 完了・UAT 23/23 pass・
SECURITY threats_open 0・VALIDATION 済み。コードレビューの Critical 1件（CR-01: 書き込み可能な
パスをmmapするとSIGBUSでfcitx5ごと落ちる）と Warning 5件は修正済み（`02.1-REVIEW-FIX.md`、6/6）。
その修正6コミットが検証後に着地したため `02.1-VERIFICATION.md` は一度 stale になり、
2026-09-23 に現行コードに対して作り直して passed 8/8 を再確認した（covered_digest 再スタンプ済み）。
あいまい検索・辞書配置・CMake統合の**実機**検証は Phase 3 の担当。

## Performance Metrics

**Velocity:**

- Total plans completed: 52
- Average duration: N/A (本ロードマップ配下ではまだplan実行なし)
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 1. 実装済みベースライン | 0 (pre-existing) | - | - |
| 01.2 | 5 | - | - |
| 01.1 | 5 | - | - |
| 01.3 | 3 | - | - |
| 01.4 | 4 | - | - |
| 02 | 7 | - | - |
| 02.1 | 6 | - | - |
| 03 | 6 | - | - |
| 03.1 | 5 | - | - |
| 04 | 5 | - | - |
| 05 | 6 | - | - |

**Recent Trend:**

- Last 5 plans: N/A
- Trend: N/A (未開始)

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01.1 P01 | N/A (continuation) | 2 tasks | 8 files |
| Phase 01.1 P04 | 6 min | 2 tasks | 2 files |
| Phase 01.1 P02 | 15min | 3 tasks | 3 files |
| Phase 01.1 P03 | 5min | 3 tasks | 6 files |
| Phase 01.1 P05 | 55min | 2 tasks | 1 files |
| Phase 01.2 P01 | N/A(2 sessions) | 2 tasks | 4 files |
| Phase 01.2 P05 | 2min | 2 tasks | 5 files |
| Phase 01.2 P02 | N/A | 2 tasks | 5 files |
| Phase 01.2 P03 | N/A | 2 tasks | 2 files |
| Phase 01.2 P04 | single-session | 3 tasks | 6 files |
| Phase 01.3 P01 | single-session | 3 tasks | 4 files |
| Phase 01.3 P02 | single-session | 3 tasks | 4 files |
| Phase 01.3 P03 | single-session | 2 tasks | 5 files |
| Phase 01.4 P01 | single-session | 3 tasks | 5 files |
| Phase 01.4 P02 | single-session | 2 tasks | 6 files |
| Phase 01.4 P03 | single-session | 3 tasks | 2 files |
| Phase 01.4 P04 | single-session | 3 tasks | 4 files |
| Phase 02 P01 | 25min | 2 tasks | 4 files |
| Phase 02 P02 | 15min | 2 tasks | 2 files |
| Phase 02 P03 | 45min | 2 tasks | 7 files |
| Phase 02 P04 | 25min | 2 tasks | 2 files |
| Phase 02 P05 | single-session | 2 tasks | 1 files |
| Phase 02 P06 | single-session | 2 tasks | 2 files |
| Phase 02 P07 | single-session | 2 tasks | 2 files |
| Phase 02.1 P01 | single-session | 2 tasks | 7 files |
| Phase 02.1 P02 | 単一セッション | 3 tasks | 4 files |
| Phase 02.1 P03 | 単一セッション | 2 tasks | 3 files |
| Phase 02.1 P04 | single-session | 3 tasks | 7 files |
| Phase 02.1 P05 | 単一セッション | 2 tasks | 2 files |
| Phase 02.1 P06 | 単一セッション | 3 tasks | 5 files |
| Phase 03 P01 | single-session | 2 tasks | 3 files |
| Phase 03-dictionary-fuzzy-search P02 | single-session | 2 tasks | 1 files |
| Phase 03 P03 | single-session | 2 tasks | 2 files |
| Phase 03 P04 | single-session | 2 tasks | 1 files |
| Phase 03 P05 | 継続実行(single-session) | 3 tasks | 5 files |
| Phase 03 P06 | single-session | 2 tasks | 4 files |
| Phase 03.1 P01 | N/A (continuation) | 2 tasks | 8 files |
| Phase 03.1 P03 | single-session | 2 tasks | 1 files |
| Phase 03.1 P02 | single-session | 3 tasks | 5 files |
| Phase 03.1 P04 | N/A | 2 tasks | 1 files |
| Phase 03.1 P05 | single-session | 2 tasks | 3 files |
| Phase 04 P01 | 10 min | 2 tasks | 5 files |
| Phase 04 P02 | single-session | 3 tasks | 5 files |
| Phase 04 P03 | single-session | 2 tasks | 4 files |
| Phase 04 P04 | 35min | 3 tasks | 5 files |
| Phase 04 P05 | 84 min | 3 tasks | 6 files |
| Phase 05 P01 | single-session (deep debug) | 3 tasks | 8 files |
| Phase 05 P02 | single-session | 2 tasks | 6 files |
| Phase 05 P03 | single-session | 2 tasks | 6 files |
| Phase 05-fcitx5 P04 | single-session | 2 tasks | 2 files |
| Phase 05-fcitx5 P05 | single-session | 2 tasks | 7 files |
| Phase 05 P06 | 31 min | 3 tasks | 8 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Ingest]: 本milestoneでは新規機能を追加せず、既存実装（001-fcitx5-sekka-impl、全52タスク完了）の実機検証と不具合修正に専念する（ユーザー指定）
- [Ingest]: sled（辞書KVS）/strsim（Jaro-Winkler）/cbindgen+cargo-c（C ABI）/C++20の技術選定はすでに確定済み。実機検証待ち（Pending）
- [Phase 01.1]: ConversionStateは3値のまま変更せず、last_commit: Option<LastCommit>フィールドで「確定直後」の一時的な条件を表現した — 4値化は状態遷移表が複雑化するため、3値+キャッシュの方がresetで一箇所クリアするだけで無効化ロジックが単純になる（RESEARCH.md推奨設計）
- [Phase 01.1]: reset()はsekka_context_resetの前にsekka_context_confirm_candidateとcheckAndCommitを呼び、選び直し中の選択候補を確定してから状態を消す — 選び直し中は確定語をアプリから削除済みなので、フォーカス移動・IME切替で黙って状態を消すと語が失われる（D-08）
- [Phase 01.1]: spec.mdの「候補の構成と並び」小節はFR-002直後に新設した（PLAN.mdの指定どおり）
- [Phase 01.1]: REQUIREMENTS.mdはshared-idゲートに従い、両方の宣言元プラン（01.1-01/01.1-04）が完了したFR-001のみをこのプランでcomplete化した。FR-002/003/014は01.1-02・01.1-03の完了待ち
- [Phase 01.1]: 候補の並びはモード別group_rankを最優先キーにし、頻度・スコアはグループ内でのみ比較する（学習頻度がグループを越えて候補を繰り上げない、D-07）
- [Phase 01.1]: TDDのRED-evidenceチェッカーがNode/TAP形式専用のため、cargo test出力をTAP互換形式へ変換するスクリプトで検証した（分類ロジック自体はランタイム非依存）
- [Phase 01.1]: [Phase 01.1-03]: commit_raw_romaji/backspaceはどちらも、確定・削除が成立しない場合でも先にlast_commitをNoneにしてからfalseを返す設計にした — バッファが空の非文字キー（右矢印など）でもD-06どおり直前確定が無効化されるようにするため
- [Phase 01.1]: [Phase 01.1-03]: 選び直し中の「その他のキー」処理はhandle_selecting_keyの外（process_key_event側）に置き、confirm()してから同じキーをdispatch_inputへ再ディスパッチする単一ロジックにした — RESEARCH.md Open Question 1 / A2の推奨に沿い、handle_selecting_keyはD-09の明示的キー表の判定だけに専念させるため
- [Phase 01.1]: Split G-01.1-6a (dedup) and G-01.1-6b (okuri-ari key construction) fixes into two atomic commits in the same function, verifying RED independently for each before implementing
- [Phase 01.1]: Verified C++/ctest leg against this worktree's own .sekka-prefix, overriding ambient PKG_CONFIG_PATH which pointed at the main worktree's process-locked prefix
- [Phase 01.2]: Ctrl-Jはcommitted_outputを出さずpreeditに第1候補を置くだけにし、実コミットは次のキーのflush_last_commit()が1回だけ行う（D-08改/D-10/D-12）
- [Phase 01.2]: 旧削除経路の不活性化を生成点（begin_reselect）と呼び出し点（keyEvent）の両方で行い、記号の完全撤去は01.2-05に委譲する2段階アプローチを採用（D-18第1段）
- [Phase 01.2]: 実機観察でSekkaEngine::reset()は0/33回しか呼ばれないことが判明。D-14/D-15の分岐はreset()ではなくdeactivate()のevent.type()（4100=FocusOut/4106=SwitchInputMethod）一本に置くべきと01.2-02へ申し送り
- [Phase 01.2]: SC3（フォーカス移動時の文字混入防止）は現時点でNG。原因はG-01.1-4（fcitx5 waylandim-v2の上流バグ）でありD-14未実装の中間状態として想定内。機能縮退案への退避は行わず01.2-02で解消する方針
- [Phase 01.2]: D-18の記号完全撤去をC++→Rustの2段撤去順序で実施し、各段でcargo cinstall→cmake --build→ctestのフルパイプライン検証を必須にしてリンク破壊を機械的に防いだ（01.2-05）
- [Phase 01.2]: D-14/D-15の分岐先をSekkaEngine::deactivate()一本に置き、実機で死にコードになると判明したreset()には置かなかった
- [Phase 01.2]: commitPendingOnDeactivateを否定リストでなく許可リストで実装し、未知のEventTypeが自動的に安全側（コミットしない）へ落ちるようにした
- [Phase 01.2]: SekkaState::reset()の引数なしオーバーロードを残さず、シグネチャ変更で全呼び出し元にcommitPendingの明示を強制した
- [Phase 01.2]: [Phase 01.2]: convert_and_stageの不変条件debug_assert!をRED評価で検証したところ、last_commit代入がromaji_buffer.clear()より前に行われる順序バグ（Pitfall 2）を実際に検出し、mem::takeによる早期クリアへ修正した
- [Phase 01.2]: [Phase 01.2]: capi.rsの確定表示状態キー種別テスト8件はRED評価で実装変更なしに全件成功した。01.2-01のdispatch_input単一フラッシュ点設計がPitfall1をすでに解消済みであることをUnexpected Green調査で確認した
- [Phase 01.2]: data-model.md/contracts/libsekka-capi.md/spec.mdを遅延コミット(D-08改)の状態機械に一致させ、確定表示状態を明示した
- [Phase 01.2]: 01.1-CONTEXT.mdにD-08→D-08改の改訂結末を追記し、REQUIREMENTS.mdのFR-001/FR-003説明文をspec.mdと同期した（SC5）
- [Phase 01.2]: cbindgen.tomlの[fn]prefix誤設定による生成ヘッダ非コンパイル問題を発見し、設定修正はfiles_modified外のため契約書と.planning/WINDOWS.mdへの記録に留めた
- [Phase 01.3]: Task 1で分岐2/5の候補列ゴールデンテストを先に書き、実際にcargo testを走らせて得た値をそのまま期待値にした（推測で書かない）。あいまい検索由来の「かん」系候補（缶/勘/間/感/観）が混入する実測値を採用し、ディスパッチャ導入後もこの列が1文字も変わらないことをTask 2/3のverifyで再確認した
- [Phase 01.3]: is_strictly_convertibleはRomajiConverterの独立メソッドにせず、romaji.rs内のpub fn（自由関数）としてRomajiConverter::new()の私有フィールド（同一モジュール内アクセス）を直接読み、build_romaji_rulesの再構築コストを避けた
- [Phase 01.3]: InputShapeはRESEARCH.mdが提案したCaseBased(ConversionMode)ペイロード付き案ではなく、CONTEXT.mdで確定していたペイロードなし3variant案を採用した。分岐2/5の腕がanalyze_input呼び出しを含む既存本体をそのまま実行することで、D-24（既存挙動を変えない）の保証をコード構造上も明確にした
- [Phase 01.3]: build_candidate_listはclassify_input_shapeでmatchし、CaseBased/HiraganaConvertible腕には現行の本体をそのまま埋め込んだ（別関数への抽出はしなかった）。プランの「現行の本体をそのまま実行する腕に入れ」という指示を最短距離で満たす形を選んだ
- [Phase 01.3]: [Phase 01.3]: sharp_numberの#2とkansuuji_senの桁取り出しはchar::to_digit(10)をunwrap_or等でフォールバックし、数字以外の文字が混ざっても該当文字だけ無変換で通す実装にした（NumberOnly/NumberPrefixed経由でしか呼ばれないため実運用では届かない）
- [Phase 01.3]: [Phase 01.3]: kansuujiの53桁以上フォールバックはKURAI2.get(gi)がNoneを返した時点でnum_strをそのまま返す設計にした（京の上13要素・上限52桁を超えたグループが非ゼロのときだけ発火）
- [Phase 01.3]: [Phase 01.3]: build_number_prefixed_candidatesはlookup_dictionaryにokuri_kana/okuri_romajiとも空文字列を渡す送りなし扱いにした。数字キーの文字キー化に伴い既存capi.rsテストの'1'を非文字キー例から除き文字キー側のテストへ統合した
- [Phase 01.3]: [Phase 01.3]: 候補の構成と並び節は旧2分岐（大文字あり／全小文字）の箇条書きを残さず5行の入力形分岐表に完全差し替えた（documents_must_match_codeの原則。旧記述を残すと実装済みのNumberOnly/NumberPrefixed/Symbol分岐と矛盾するため）
- [Phase 01.3]: [Phase 01.3]: 文字キー/非文字キーの定義はspec.mdのFR-003本文とエッジケース箇条書きの両方を改訂した（実際の唯一の明示的定義リストがエッジケース側にあったため）
- [Phase 01.3]: [Phase 01.3]: REQUIREMENTS.mdのTraceability表は既存の書き方（Phase 01.1・01.2）に01.3を追記する形にし、別行を起こさなかった
- [Phase 01.4]: 01.4-01: learn_pairはOption<(String,String)>で保持し、build_candidates一箇所だけでSomeを設定する（D-33）
- [Phase 01.4]: 01.4-01: UserDict::record_selectionは固有メソッドではなくimpl Dictionary for UserDict側へ一本化した
- [Phase 01.4]: 01.4-01: flush_last_commitの記録ブロックはself.dictionariesの不変借用をcommitted_output代入より前に閉じる形にし、借用衝突を回避した
- [Phase 01.4]: SC4/D-42: CONCERNS.mdとROADMAP Phase4 SC2/SC4を実態（記録配線自体が無かった／sledの既定flush_every_ms=500ms+Drop時flushで副作用として永続化される見込み／実機未検証）に訂正
- [Phase 01.4]: D-40: 本家sekka-jisyo-kakuteiの丸ごと上書き方式と我々の疎なオーバーレイ方式の意図的な差をspec.mdに明記
- [Phase 01.4]: REQUIREMENTS.md FR-012のTraceabilityをPhase 01.4（記録配線・完了）/Phase 4（永続化・pending）の2フェーズに広げ、Statusを誤ったCompleteからPendingへ訂正（shared-idゲートで裏取り済み）
- [Phase 01.4]: D-25の打鍵列3行を実測値（8/13/11打鍵）へ差し替え、例示語を「漢字」に変更（旧「にほんごです」はmaster-dict.db不在）
- [Phase 01.4]: 学習後の測定は学習前と同一コンテキストで継続測定（学習という状態遷移を経由する必要があるため）
- [Phase 01.4]: 01.4-04（gap closure）: REQUIREMENTS.md FR-012のStatusをPendingへ戻し（D-GC-01）、spec.mdのD-33分岐4記録例を実測値#3年へ訂正（Gap 2）、01.4-01/03-SUMMARYの誤ったrequirements-completed宣言を訂正（Gap 1の構造的根本原因）。本プランのfrontmatterにrequirements宣言を持たせず、update_requirementsの決定的skipで再発を構造的に遮断（D-GC-04）
- [Phase 01.4]: 01.4-04: PLAN.mdのTask 1/2 <verify>にあるgit show --numstatawkパースチェックが、git user.nameがスペース無し単語1つの環境でAuthor行のNF==3衝突により構造的に必ず失敗するバグを発見。git config変更・verifyコマンド弱体化はいずれも行わず、生のnumstat行で真の不変条件（削除行数1）を直接確認した
- [Phase 02]: [Phase 02-01]: spec.md FR-003/FR-014・REQUIREMENTS.md FR-003・実装（is_romaji_char/classify_input_shape/romaji.rsのrule!）の三者はすでに一致しており、ハイフン`-`の文字キー分類に実装修正は不要だった。回帰テスト3件で固定した
- [Phase 02]: [Phase 02-01]: ROADMAP.md Phase 2節はEditツールによる区間置換のみで書き換え、Write全体置換は行わなかった（T-02-01-01のmitigation）
- [Phase 02]: jeepney/pytest の Package Legitimacy Gate をユーザー承認で通過 — 02-RESEARCH.md Package Legitimacy Audit の[SUS]2件（unknown-downloadsのみ）を人間が明示的に承認したことで、flake.nix devShellへの追加を実行した
- [Phase 02]: dbus_helpers.pyのシグナル待受ヘルパーはconnを第一引数に取りconn.recv_messages()で能動受信する設計にした(Pitfall 4対応) — 02-RESEARCH.mdのCode Examplesは簡略版であり、ProcessKeyEventの同期応答直後にはまだシグナルがキューに無いことがあるため能動受信が必須
- [Phase 02]: dbus-daemonの--print-address=3(固定fd)方式を採らず--print-address(標準出力)+subprocess.PIPEに変更した — fd3固定方式がpytest自身の低位fd予約と衝突しセッション終了時のstdout復元が壊れる事故を実際に踏んだため
- [Phase 02]: assert_isolation_invariantsはHOMEを基準点にし他5つのXDG_*変数がHOME配下かで判定する設計にした — HOME自身が壊れても他5変数の不整合として検出できる単一ピボット設計にするため
- [Phase 02]: 群順序テストの代表語はlibsekka/src/candidate.rsのgroup_rank/alphabet_zenkaku_candidate/alphabet_hankaku_candidateを直接読んで決定した（Nihongoの全角=Ｎｉｈｏｎｇｏ、nihongoの全角=ｎｉｈｏｎｇｏ）
- [Phase 02]: 遅延計測ループはmeasure_ctrl_j_latency呼び出し直前に必ずqueue.clear()する設計にした（前段の残留シグナルをdrain_untilが即座に拾って計測が0msに張り付く実装ミスを実際に踏んだため）
- [Phase 02]: [Phase 02-05]: 選び直しモードの候補移動テストはcandidates_from_client_side_uiで取得した候補列とcursor indexで判定する設計にした — D-49の粒度をキー操作テストにも適用し、フュジー検索が候補数を変動させても壊れないようにするため
- [Phase 02]: [Phase 02-05]: D-48の共通不変条件（候補0件・DeleteSurroundingText不到着）は_assert_common_invariantsという単一のヘルパーに集約した — 個別テストに散らさずD-48が「専用テストに閉じ込めない」と定めている粒度に合わせるため
- [Phase 02]: [Phase 02-05]: 01.1 D-06のテストはコミット発火に非文字キー（Enter）を使い、ローマ字バッファを空のまま保つ設計にした — 文字キーでコミットを発火させると新しいローマ字バッファが残り次のCtrl-Jが別の変換を開始してしまうため
- [Phase 02]: D-51の記号・数字の入力形分岐（分岐3/4/6）と混在バッファの記号分岐フォールバックをE2Eで固定した（e2e/test_symbol_number.py、6件）。2023の候補はD-51の例外としてちょうど4件を等値検証し、他の分岐は先頭数件のみのD-49粒度に留めた。
- [Phase 02]: 辞書に一致がない語・未変換ローマ字・記号のみバッファ・空バッファの4種のエッジケースをE2Eで固定した（e2e/test_edge_cases.py、5件）。11件すべて実装変更なしで初回緑になった。
- [Phase 02]: Wave 3が記録した不具合はゼロ件であることを確認し、修正を捏造せずその事実をそのまま記録した。SC1〜SC5とテスト関数の対応表を作成し、3層（cargo test/ctest/pytest e2e）を同一の再ビルド成果物に対して一括グリーンにしてSC6を充足した
- [Phase 02]: assigned_handoffに従い、.planning/config.jsonのworkflow.build_commandにcmake --installステップを追加し、02-03由来のdeferred item（fcitx5-sekka/src/変更後にsekka.soが更新されない不備）を解消した
- [Phase 02.1]: [Phase 02.1] 02.1-01: 不変マスター辞書のオンディスクレイアウト（Task 1 checkpoint、one-way）は人間が sorted-tables を選択（上書き指示なし）。固定長レコード4テーブル構成（ヘッダ40B＋かなキー表16B/レコード＋ローマ字キー表12B/レコード＋文字列・値領域）で実装した
- [Phase 02.1]: [Phase 02.1] 02.1-01: かな→正準ヘボン変換表は本家emacs/sekka-jarowinkler.elを全文転記（自己流の追加・変更・省略なし）。ローマ字索引の適格性はD-74どおり「正準ローマ字長2以上」かつ「かなキー末尾がASCII英字でない」の両方を満たすキーのみとし、SKK-JISYO.Lのokuri-ari慣習キー（かんj/おこなu）を除外した
- [Phase 02.1]: D-77実測: かん(kan,3文字)はkanji/Kanji(5文字)に対し長さ差足切りで落ち、缶/勘/間/感/観の5件がゴールデンテストの候補列から消えた（第1候補は不変）
- [Phase 02.1]: D-77実測（プラン未記載の追加発見）: 行い(okonai)はjaro_winkler(okonau,okonai)=0.9333が閾値0.94未満のため候補から消えた（第1候補は不変、送りありキー非混入の核心は変わらず）
- [Phase 02.1]: [Phase 02.1]: 02.1-03: write_dictの戻り値型は広げず、書き出し後にファイルを読み直してDictView::new(&bytes).roman_count()でローマ字索引件数を取得する方式にした（files_modified境界がdict_format.rsを含まないため）
- [Phase 02.1]: [Phase 02.1]: 02.1-03: sekka-dict-tool convertの出力先削除ロジックはファイル・ディレクトリ両対応のまま維持した（旧sled形式ディレクトリを新形式の単一ファイルで上書きできる必要があるため）
- [Phase 02.1]: [Phase 02.1]: 02.1-04: Task 1のverify negative-grepが自己矛盾していた（新設必須の関数名sekka_file_dict_new_with_error自体が'file_dict'を含む）ため、file_dict::のモジュールパス一致へPLAN.mdを修正した
- [Phase 02.1]: [Phase 02.1]: 02.1-04: sekka_context_get_candidatesのcount/free契約不一致（01.2-REVIEW WR-01 → 01.4-REVIEW WR-01で2度指摘）をNULLスロットも含めた書き込みスロット数を返す形に統一して解消した
- [Phase 02.1]: 固定コミットのSKK-JISYO.LのSHA256を実装時点で実測し直したところ既存の実測値と完全一致（4,489,815バイト）。値の更新は不要だった
- [Phase 02.1]: [Phase 02.1] 02.1-06: REQUIREMENTS.mdのFR-005/FR-009/FR-011/FR-015はチェックボックス・Statusとも無変更のまま維持。shared-ID gateがPhase 3という未来のフェーズを考慮できずreadyと誤判定するため、update_requirementsのrequirements.mark-complete呼び出しを本プランでは意図的にスキップした（FR-012と同型の事故を予防）
- [Phase 02.1]: [Phase 02.1] 02.1-06: e2e/conftest.pyは無修正で通った（sekka-dict-tool convert --outputの契約が変わっていないため）
- [Phase 02.1]: [Phase 02.1] 02.1-06: spec.md/data-model.md/contracts/libsekka-capi.md/REQUIREMENTS.mdをPhase 02.1の実装に合わせて改訂し、ミニ辞書E2E 11件を含むE2E 27件・cargo test 277件・ctest 21件が期待値無変更で全緑であることを確認した（SC8/D-77）

- [Phase 02.1]: 読み取り専用の不変条件は**生成した道具**が担保する。`sekka-dict-tool convert` は辞書を0444で書き、CMakeのinstallもPERMISSIONSを読み取り専用に明示する。CR-01のロード側ガード（書き込み可能パスの拒否）だけだと、自分で生成した辞書が自分でロード拒否される（pytest E2E 31/66 fail で発覚、`c9bfcda` で解消）
- [Phase 03]: [Phase 03-01]: fulldict_db/cmake_master_dict/sekka_session_factoryは既存のisolated_fcitx5/sekka_session/mini_dict_dbに一切触れず別名で新設した（D-77継承）
- [Phase 03]: [Phase 03-01]: 期待SHA256はFetchSkkJisyo.cmakeから読み取り、e2e/conftest.pyには64桁ハッシュ文字列を直書きしていない（D-79）
- [Phase 03]: [Phase 03-01]: cmake_master_dictはgit worktreeを切らず、tmp_path_factory.mktempの空ビルドディレクトリへ構成し直す方式にした（Claude's Discretion）
- [Phase 03]: [Phase 03-01]: [Rule 1] cmake --installがCOMPONENT指定のないinstall()ルールを全件対象にするため、sekka-dictだけでなくsekka-moduleも明示的にビルドするよう修正した（未修正だとaddon未ビルドでinstallが失敗し、CMake統合の問題ではない偽陽性が出ていた）
- [Phase 03]: [Phase 03-01]: FR-005/FR-015はshared-idゲート（requirements.ready-ids、0/2 ready）により本プランではrequirements.mark-completeを実行しなかった。両者を宣言する03-04/03-06の完了を待つ
- [Phase 03-02]: 実機観測は03-CONTEXT.md §Ⅰの実測値と全6本で一致したため、Rust層とfcitx5層の差分記録は不要だった
- [Phase 03-02]: 6本すべてにfulldict/slowマーカーを付け、sekka_session_factory(dict_path=fulldict_db)のみを使い、既存のミニ辞書E2Eのfixture解決・期待値に触れなかった（D-77継承）
- [Phase 03]: 壊れた辞書ファイルのケースはchmod 0444してから渡した（CR-01のaccess(W_OK)ガードを先に踏まないため）
- [Phase 03]: 静的監査の禁止クレート判定は行頭トークンの集合一致にし、部分文字列一致（serde_json⊃serde）による偽陽性を避けた
- [Phase 03]: strace動的確認はlaunch_prefix経由の配下起動のみを使い、-pアタッチは使わなかった（D-88の1項）
- [Phase 03]: FR-010はshared-idゲート（03-06と共有宣言、0/1 ready）により本プランではrequirements.mark-completeを実行しなかった
- [Phase 03]: [Rule 1] straceのPIDプレフィックス形式が実機観測（strace 7.2）で[pid NNNN]ではなく裸のNNNN形式だったため両形式を許容する正規表現に修正した
- [Phase 03]: [Rule 1] launch_prefix起動時のsession.procはstrace自身のプロセスであり、terminate()直後waitがタイムアウトすることがあったためterminate→wait→kill→waitの順に修正した
- [Phase 03]: [Phase 03-04] sekka_session_factoryがFocusInまで済ませてqueueをクリア済みの状態を返す設計を確認したうえで、コールド初回テストはsend_text以外の操作を挟まずmeasure_ctrl_j_latencyを1回だけ呼ぶ設計にした
- [Phase 03]: [Phase 03-04] RSS内訳はsmaps_rollup優先・statusフォールバックとし、取得失敗時も例外にせず空辞書を返すことでD-87（RSSは合否ではない）の性質をコード構造でも保った
- [Phase 03]: [Phase 03-04] 閾値はLATENCY_BUDGET_MS=100.0の1つに統一し、語ごと・テストごとの分岐を作らなかった（D-86: 最悪ケースで満たさないと意味がない）
- [Phase 03]: [Phase 03-05]: Task 2で人間は④（SymSpell第2層をD-58のDeferredから引き上げる）を選択した。本家はJW層に加えてSymSpell層を並行して呼んでおり、Konnitihaは本家ではSymSpellが拾っているため③（本家準拠として受け入れる）は不採用となった。さらに実装は03-05プラン内で続けず、独立したPhase 3.1へ切り出す追加決定を行った（D-58を覆す設計変更にはdiscuss-phaseからのサイクルが相応しいため）
- [Phase 03]: [Phase 03-05]: D-82の「Kanziが通るのは長さの変わらない1文字差だから」という記述は誤りだった。実測ではJW(kanzi,kanji)=0.9066666666666667で閾値未満であり、実際の到達経路はromaji.rsのzi/jiルールが同じかな「かんじ」を出すことによる完全一致（JW=1.0相当）である。03-CONTEXT.mdのD-82直後に訂正を追記した
- [Phase 03]: Phase 3成功基準6（不具合の棚卸しと処置）: 03-01〜03-05が記録した6件（cmake install失敗・straceプレフィックス形式・strace自身wait timeout・Konnitiha未到達・RSS制約超過・codebase-drift）をD-89の境界で処置。うち3件は各プラン内で修正済みを再確認、1件はPhase 3.1へ送付済みを確認、1件をPhase 5へ新規送付（RSS 20MB制約の解釈確定）、1件は本フェーズ内でcommit-validationフックにより自動解消。
- [Phase 03]: pytest E2Eをworkflow.test_commandへ追加し、cargo test / ctest / pytest e2eの3層を1コマンドで自動ゲート化した（D-80）。フル辞書除外フィルタは埋め込まず、build_commandは無変更。拡張後のtest_commandを1回実行し60秒で3層すべて緑（cargo test 268+17 passed / ctest 100%・21/21 / pytest 80 passed・1 xfailed）を確認した。
- [Phase 03.1]: [Phase 03.1] 03.1-01: Task 1 checkpointで人間がcsr-fnv1a（推奨案）をそのまま承認。ヘッダ40→48バイト、CSR 12バイト行+番兵、FNV-1a 64bit自前実装（one-way確定）
- [Phase 03.1]: [Phase 03.1] 03.1-01: 本プランの担当範囲はSymSpell経路4（クエリの削除バリアントが索引にヒット）のみ。経路2・経路3・本家準拠の送りありキー後回しソート・ユーザー辞書索引は03.1-02以降
- [Phase 03.1]: [Phase 03.1] 03.1-01: MockDictionaryにはsymspell_bucketを実装せず、トレイト既定実装（空）に任せる。ゴールデンテストの期待値を1文字も動かさない（SC4/D-89①）
- [Phase 03.1]: [Phase 03.1] 03.1-01: SymSpell tier1候補のscoreは定数1.0（SYMSPELL_TIER_SCORE）。merge_candidateの最大値束ねでtier2との衝突時に並びが崩れるのを防ぐ
- [Phase 03.1]: [Phase 03.1] 03.1-03: e2e/conftest.pyのfcitx5起動ロジック二重化（03-REVIEW.md WR-01）を共通フィクスチャfcitx5_launcherへ統合。sekka_addon_fresh（鮮度検査）とD-46隔離不変条件の検査を共通側の1箇所だけに宣言し、isolated_fcitx5・sekka_session_factoryのどちらから起動しても必ず通る構造にした（CR-01の再発防止）
- [Phase 03.1]: [Phase 03.1] 03.1-03: _terminate_processは削除せず維持。grepで実際に3箇所（isolated_busの起動失敗時・teardown、fcitx5_launcherのteardown登録）から呼ばれていることを確認し、CONTEXT.md/RESEARCH.mdの「デッドコード」という記述は関数そのものには当てはまらないと判断した。実際にデッドだったのはfinally節の標準ストリームクローズループのみで、そこだけ削除した（03-REVIEW.md IN-01）
- [Phase 03.1]: 03.1-02: SymSpell経路2をdict.lookup()の直接引き当てとして本家準拠で実装した結果、ゴールデンテスト「実辞書に近い構成での分岐2と分岐5の候補列固定」がMockDictionaryの実在キー「かん」経由で新候補（缶/勘/間/感/観）を得た。第1候補は不変のため実測値で期待値を更新した（D-89②、RESEARCH.md Pitfall 1が予測済み）
- [Phase 03.1]: 03.1-02: UserDictにMemorySymSpellIndex（D-95）を配線。除外規則を持たずMemoryRomanIndexと非対称。ends_with_ascii_alphaをroman_index.rsへ共有述語として切り出しSymSpellの後回しソートから呼ぶ
- [Phase 03.1]: 03.1-02: Wave1後のtest_脱落_Henkaでは変換が上位5件に含まれる はSymSpell4経路実装後も戻らず。候補列は実装前と完全一致['変化','返歌','安価','行火','案下']。原因切り分けと可否判断は03.1-04のcheckpoint:decisionへ委譲、e2e/test_fuzzy_search.pyは無変更
- [Phase 03.1]: checkpoint:decision(03.1-04 Task2)を人間がproceedで解決。第1候補はKonnitiha以外で不変、消えた候補0件、増えた候補は本家4経路で説明可能、候補数はD-97の桁に収まることを確認して03.1-05へ進行を承認 — 第1候補が変わると打鍵数が変わるためD-89③は人間の判断を要求する。実測（inspect-candidatesツール、フル辞書9入力）がすべての承認条件を満たしたためproceedを選択した
- [Phase 03.1]: Henkaの変換埋没は候補数膨張による埋没で確定（tier2閾値問題ではない）。D-96のtier順序は本家sekka-henkan--okuri-nashi準拠の帰結であり移植ミスではないが、tier1内ソートキーは本家（distance/送りありキーの2キー）より多い（長さ差・かなキーを加えた4キー、D-89③の決定性要件による） — 本家ソースとの照合により、埋もれること自体は本家準拠の帰結だが、埋もれた正確な位置（rank）までは本家と一致するとは限らないことを明確化するため
- [Phase 03.1]: [Phase 03.1] 03.1-05: HenkaテストをSymSpell実測（270件中rank262埋没）に基づき上位5件包含から選び直しカーソルでの到達可能性判定へ改めた。03.1-04のcheckpoint:decisionでproceedを選んだ人間の承認を反映するdispatch指示によるスコープ追加
- [Phase 03.1]: [Phase 03.1] 03.1-05: DBusのUpdateClientSideUIカーソル値はページ内相対位置（pageStart_からのオフセット）であり絶対rankではないと判明。絶対rank一致ではなく絶対rank%pageSize(10)との一致で判定する設計にした
- [Phase 04]: D-98の保存タイミングは②（SekkaEngine::save()フックのみ）。sledの既定flush_every_ms=500msとDrop時フラッシュ、およびreloadDictionaries()のArc Drop経由の保存経路がすでに構造的に永続化を保証しているため、③のリロード直前明示保存は新しい保証を追加せず、①の確定毎同期flushはD-35/D-102のno-block prohibitionと衝突する
- [Phase 04]: D-98ベースライン実測: SIGTERM再起動・fcitx5 -r置き換えの両経路とも実装ゼロの状態で学習が残存した。この結果が①③を積極的に要求しないという判断の一次根拠になった
- [Phase 04]: sekka_dictionary_save(SekkaDictionaryFfi*)を新設する側で確定（RESEARCH Open Questions #1 RESOLVED）。SekkaEngine::save()のoverride（04-04）はこの新APIでuserDict_を直接保存し、代表コンテキスト経由は採らない — 入力コンテキストが1つも無い瞬間にsekka_context_save_dictionariesが辿る先を持たない問題（A1）を構造的に回避するため
- [Phase 04]: record_selectionのCAS化で呼び出し元を失ったUserDict::store_entriesを削除した。load_entriesはlookupが使うため残した — cargo clippy -- -D warningsがdead_codeで落ちるため放置できない（プランTask 3 action(d)どおり）
- [Phase 04]: sekka-dict-tool dump サブコマンド（D-101）を追加し、fcitx5を完全終了させたあとのuser-dict.dbを直接開いてSC2（かんじ/幹事/3、かんj/感/1）をファイルの中身として検証した
- [Phase 04]: 04-SAVE-TIMING.mdの選択②（save()フックのみ）をそのまま実装した。①③は実装しない — D-98の禁止事項（選択を実装の都合で読み替えない）を守るため
- [Phase 04]: SekkaEngineにuserDictPath_メンバを追加した — save()の警告ログでどのファイルへの保存が失敗したか示すためopenDictionaries()のローカル変数を配線した
- [Phase 04]: FR-012/FR-013をmark-completeせず、判断をオーケストレータへ差し戻した — requirements.ready-idsが2/2 readyを返したが、Phase 4の検証(/gsd-verify-work等)が未実施のため、要件Completeへの書き換えはREQUIREMENTS.mdの再発パターン(4度観測)を自ら起こすことになる
- [Phase 04]: 実Wayland隔離環境でのSC1/SC3目視UATが人間報告passで確定した — Kanji→幹事の3回選択後、第1候補が幹事のままであることと、fcitx5 -r前後で変化しないことを人間が目視。オーケストレータ捕捉のsekka-dict-tool dump(幹事=3、かんj/感=1)が裏付け
- [Phase 04]: [Phase 04 GAP-WR01]: record_selectionのserialize_errorをfetch_and_updateクロージャの先頭で毎回Noneへリセットするよう修正した（04-REVIEW.md WR-01、04-VERIFICATION.md SC4ギャップの解消）。CASリトライ毎にクロージャが再実行されるのに変数がクロージャ外で1つしか無く、負けた試行のエラーが後の勝った試行の結果に化けて残っていた（データ損失は無い偽陰性）。WR-01が示す1行修正どおりリセットのみを追加し、record_selectionの他の挙動（クロージャがNoneを返さない不変条件、roman_index/symspell_indexフックの1回きり発火）は変更していない。競合の正確な再現（負けた試行が壊れた値を読み、後の試行が正しい値を読んで勝つ）はスレッド races依存で決定的なテストを書けないため、新規リグレッションテストは追加せず、既存の壊れた値テストと8スレッド800テストが変更後も通ることで確認した（正直に報告する方針、04-04-SUMMARYのUnexpected Green節に倣う）。
- [Phase 05]: [Phase 05-01]: sekka_context_trigger()はkeysym/modifiersを受け取らない引数なしAPI。トリガーかどうかの判定はC++側のKey::checkKeyListの責務（D-110）
- [Phase 05]: [Phase 05-01]: dispatch_input内のリテラルCtrl-Jハードコードを削除した。C++がcheckKeyList不一致キーをこの関数へ流す設計である以上、内部にCtrl-J特別扱いが残るとTriggerKeyを変えても旧Ctrl-Jが効き続けてしまう。既存のRust単体テスト27箇所・ctest10箇所はsekka_context_trigger()呼び出しへ機械的に移行し、Selecting状態でのCtrl-J/Ctrl-N別名（D-109の固定キー）はそのまま残した
- [Phase 05]: [Phase 05-01]: Key::checkKeyListの比較には両辺（フロントエンドの生キーとconfig由来KeyListの各要素）のnormalize()が必須と実機ログで確認した。片方だけでは既定のControl+jトリガーすら機能しなかった
- [Phase 05]: [Phase 05-01]: e2e/test_config_trigger_key.pyの変換確認語をプラン本文の例示"Ka"から"Nihongo"へ差し替えた。ミニ辞書の1文字記号見出し語とのSymSpell経路4衝突（既存バグ、.planning/WINDOWS.md id 3に記録）を回避するため
- [Phase 05]: [Phase 05-01]: e2e/conftest.pyの_write_sekka_confが書くTriggerKey行を平文形式から[TriggerKey]セクション+0=形式へ修正した。平文形式はfcitx5のOption<KeyList>が読めるini形式ではなく、readAsIni後に空リストになっていた
- [Phase 05]: [Phase 05-02] [Addon/Dependencies]はバージョン無しの0=coreで解決した。既存E2E（fulldict除く91件）が無改変で全緑のまま通ったため、fcitx5-skkと同じバージョン付き書式への切り替えは不要だった
- [Phase 05]: [Phase 05-02] GetAddonsV2の末尾2つのas配列のうち、必須依存側は添字-2（後ろから2番目）と実測で確定した（unicode: core:5.1.19必須+clipboard任意 / clipboard: coreを含む任意依存のみ、の対比から）
- [Phase 05]: [Phase 05-02] e2e/dbus_helpers.pyのSEKKA_IM_URIが誤ったプレフィックス(fcitx://config/im/)を使っていたバグを発見・修正した。正しいプレフィックスはfcitx://config/inputmethod/（libdbus.soの文字列テーブルで確認）。05-01ではConfigurable=Trueが無く常にエラーだったため誤りが顕在化していなかった
- [Phase 05]: [Phase 05-03] D-115の非数字ラベルのうち空文字列を採用した（記号ラベルは「列挙されている＝選べる」という示唆が残るため不採用）
- [Phase 05]: [Phase 05-03] select()実行中の候補リスト差し替え対策として、libsekka呼び出しを先に済ませコールバックを最後に1回だけ呼ぶ実装にした。InputPanel::candidateList()がstd::shared_ptrを返す（5.1.16 inputpanel.h:67）という前提へのbackstop依存は解消しておらず、実Waylandでのクリック確定は05-06の目視UATで初めて実際に踏まれる
- [Phase 05]: [Phase 05-03] C++でのTDD RED/GREENは、ヘッダの新シグネチャ確定→挙動未変更の中間実装（RED、5本中3本失敗）→実際の挙動実装（GREEN）の順で行い、gtestログをTAP互換形式へ変換してgsd_run check tdd-red-evidenceで検証した（Phase 01.1のcargo test変換と同じ手法をctestへ適用）
- [Phase 05-fcitx5]: [Phase 05-04] enable_addonsをfcitx5_launcher/sekka_session_factory双方に足し、--disable=allは差し替え不可のまま固定した（D-118①の対照条件を作りつつD-46の隔離不変条件を緩めない）
- [Phase 05-fcitx5]: [Phase 05-04] D-120: PROJECT.mdのRSS 20MB以下制約は解釈確定ではなく取り下げを選んだ（ユーザー判断）。_rss_breakdownとe2e/test_startup_timing.pyのrecord_onlyテストで計測は恒久的に続ける
- [Phase 05]: [Phase 05-fcitx5] [Phase 05-05] notifications_public.hはFcitx5ModuleNotificationsConfig.cmakeのINTERFACE_INCLUDE_DIRECTORIESがnotificationsディレクトリそのものを指すため、短い形<notifications_public.h>でincludeした（長い形<fcitx-module/notifications/notifications_public.h>はこのビルドで解決しない、実測確認）
- [Phase 05]: [Phase 05-fcitx5] [Phase 05-05] fcitx5-sekka/test/CMakeLists.txt（files_modified外）にFcitx5::Module::Notificationsを追加した。05-03のctestがsekka.hを直接includeするパターンのため、sekka.hがnotifications_public.hを要求するとsekka_testのビルドも壊れる
- [Phase 05]: [Phase 05-fcitx5] [Phase 05-05] 重複抑制は「直前と同一の(パス, 本文)の組」に限定した。ReloadAddonConfigを2回連続で呼んでも通知が1件のままであることを一時プローブで実測確認した
- [Phase 05]: [Phase 05-fcitx5] [Phase 05-05] FR-009はshared-idゲート（requirements.ready-ids、0/1 ready）により本プランでは完了化しなかった。05-06も同じFR-009を宣言しており、05-06完了まではPendingのまま。Phase 5完了時のphase.complete実行では、REQUIREMENTS.mdを事前退避してdiffを取り、FR-009が意図どおりComplete化されること・他の二相要件が巻き添え変更されないことを確認すること
- [Phase 05]: D-113/D-114実装: spec.md/C ABI契約書/ROADMAP/REQUIREMENTS.md/CONCERNS.mdの5層をPhase 5の実装実態へ改訂し、FR-009をROADMAP §Phase 5のRequirements行と成功基準6に編入して持ち主のいないPendingを解消した
- [Phase 05]: Task 3(D-117/D-105)の辞書エラー通知目視は、隔離バスに通知デーモンの持ち主がいないため再生方式（05-05実測のNotify引数をバイト同一で実バスへ送信し描画のみ確認）で実施した。fcitx5自身の発火経路そのものは目視していない

### Pending Todos

None yet.

### Blockers/Concerns

- ✓ 解消（Phase 4）: `sekka_context_save_dictionaries()` の no-op スタブ。`sekka_dictionary_save` を新設し `SekkaEngine::save()` の override から呼ぶ形で実効化（D-42 決着）
- ✓ 解消（Phase 5）: `sekka_context_set_trigger_key()` / `sekka_context_set_fuzzy_threshold()` の未実装スタブ。修正ではなく**削除**で決着した — トリガー判定は C++ の `Key::checkKeyList` へ移り libsekka は引数なしの `sekka_context_trigger()` を公開（D-110）、あいまい検索閾値は設定面から除去し 0.94 固定（D-112）
- [Context]: 実機検証はユーザーの実デスクトップfcitx5（Hyprland/Wayland常駐）に影響を与えないよう、隔離dbus-daemon＋専用HOME/XDG_*環境で実施すること。`dbus-run-session`はDBusサービス自動起動により実デスクトップのfcitx5設定を書き換えた実績があるため使用禁止
- [Phase 01.4]: `requirements.mark-complete` による FR-012 の誤った完了書き戻しが**2度**発生した（2026-09-22）。1度目は各プランの `update_requirements`、2度目は `phase.complete 01.4` がフェーズ配下の全PLANの requirements 宣言を集約して発火させた。`01.4-04-PLAN.md` から宣言を外す対策（D-GC-04）はそのプラン自身しか止められない。Phase 4 完了までは `.planning/REQUIREMENTS.md` の FR-012 が `Pending` であることを、フェーズ境界をまたぐたびに確認すること
- [Phase 4]: `UserDict::record_selection` が排他制御のない read-modify-write で、複数コンテキストの同時記録で頻度の加算を取りこぼす（lost update）。`01.2-REVIEW` WR-02 → `01.4-REVIEW` WR-02 で2度指摘され未解消。`01.4-SECURITY.md` の受理（R-01.4-01）はメモリ安全性にしか答えていなかったため受理範囲を訂正し、`.planning/todos/pending/record-selection-lost-update.md` として Phase 4 へ送った（sled の `fetch_and_update` で原子化するのが筋）
- ✓ 解消（Phase 5）: `reloadDictionaries()` の未コミット語ロスト。C++ 単体テストは依然書けないが、実経路（`Controller1.SetConfig` による辞書パス変更）を `e2e/test_config_dictionary_path.py` が `CommitString` の到着として外から観測する形で検証した（T-05-02-02）
- [全フェーズ] `gsd_run query phase.complete <phase>` は二相要件を勝手に `Complete` へ書き戻す。2026-09-23 の Phase 02.1 完了時に FR-005 / FR-009 / FR-011 が書き換わり（3度目）、同日の stale 検証やり直しで `phase.complete 02.1` を再実行した際にも**同じ3件が再度**書き換わった（4度目）。FR-009 はどのPLANの frontmatter にも宣言されていないのに書き換わるため、宣言を外す対策は効かない。**`phase.complete` を呼ぶ前に `.planning/REQUIREMENTS.md` を退避し、実行後に diff を取って FR-005 / FR-009 / FR-011 / FR-012 / FR-015 が `Pending` のままであることを確認し、書き換わっていたら差し戻すこと**（再実行時も毎回発火する）。経緯は REQUIREMENTS.md 末尾の再発記録。
  **2026-09-26 の `phase.complete 05` では誤書き戻しは起きなかった**（退避して diff を取った実測）。
  変わったのは Phase 5 が正当に所有する FR-004 / FR-006 / FR-007 / FR-008 / FR-009 の5件だけで、
  FR-005 / FR-011 / FR-012 / FR-015 は1文字も動いていない。無条件に差し戻すのではなく、
  diff が「そのフェーズが所有する要件だけか」を毎回判定すること
- [Phase 03.1] 03.1-01: 辞書FORMAT_VERSIONを2へ上げたため、sekka-dict-toolが生成する既存の辞書ファイル・e2eフィクスチャ（ミニ辞書・フル辞書、すべてv1）はCorruptFormatで読めなくなった。CMake統合ビルドとe2eフィクスチャの再生成は本プランのスコープ外。ctest/pytestは03.1-01時点では未実行（実行してもv1フィクスチャに対してはCorruptFormatで失敗する見込み）。後続プランで再生成が必要

### Roadmap Evolution

- Phase 1.1 inserted after Phase 1: 操作モデルを本家Sekka準拠に変更（Phase 2 discuss で spec.md と本家の乖離が判明） (URGENT)
- Phase 1.2 inserted after Phase 1.1 (2026-09-20): 選び直しの実現方式を再設計。実機 UAT の 4 gap のうち 2 件が決定 D-08（確定済みをアプリから取り返して選び直す）に帰着し、対症療法では同じ種類の不具合が出続けると判断したため (URGENT)
- Phase 01.3 inserted after Phase 1.2: 句読点・ASCII記号の変換を本家Sekka準拠にする。Phase 2 の discuss で、検証フェーズの前に仕様を固める方針から分離した (URGENT)
- Phase 01.4 inserted after Phase 01.3: 候補選択の学習をユーザー辞書へ配線する（01.3-UAT テスト2で学習が同一セッション内でも効かないと判明。D-25 の前提が崩れていたため Phase 2 の前に挿入） (URGENT)
- Phase 02.1 inserted after Phase 2: あいまい検索と辞書フォーマットを本家Sekka準拠へ作り直す（Phase 3 のdiscussで、本家はローマ字同士のJW 0.94・我々はかな同士のJW 0.8で実測タイプミス復帰が効かないこと、sledが読み取り専用ディレクトリを開けず既定の/usr/share配布先が原理的に動かないこと、FR-015のビルド統合が存在しないことが判明） (URGENT)

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| Gap | G-01.1-2 — SurroundingText 非対応アプリで BackSpace フォールバックが効かず確定語が消えない | Phase 1.2 へ移管 | 2026-09-20 | 現行 |
| Gap | G-01.1-4 — 選び直し中のフォーカス移動で候補がフォーカス先ウィンドウへ着弾 | Phase 1.2 へ移管 | 2026-09-20 | 現行 |
| Plan | 01.1-06-PLAN.md — BackSpace フォールバックの対症療法 | 破棄（Phase 1.2 に置き換え） | 2026-09-20 | 現行 |
| Upstream | fcitx5 の `WaylandIMInputContextV2::commitStringDelegate` が `ic` 引数を破棄する件の報告 | 未着手 | 2026-09-20 | 現行 |

## Session Continuity

Last session: 2026-09-26T08:25:00.000Z
Stopped at: Phase 05 complete — milestone complete (11/11 phases, 52/52 plans)
Resume file: None

本milestone（既存実装の実機検証と不具合修正）は全フェーズ完了。次は `/gsd-audit-milestone` で
当初意図との突き合わせ、`/gsd-complete-milestone` でアーカイブ、`/gsd-new-milestone` で次サイクル。
