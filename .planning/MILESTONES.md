# Milestones

## v1.5 スラッシュ区切りとリアルタイムガイド (Shipped: 2026-10-12)

**Phases completed:** 3 phases, 7 plans, 17 tasks
**Timeline:** 2026-10-03 → 2026-10-12（10日、76 commits）
**Git range:** `3d27f24`（docs: start milestone v1.5）→ `50b9c89`
**Closeout type:** `verified_closeout`（v1.4 に続き2回目。restamp なし）

**Delivered:** 英字と日本語を `/` で区切って1文節ずつ変換できるようにし（案 B。`Linux/nihongo` Ctrl-J → 「Linux日本語」の14打で本家と同じ）、最後の Ctrl-J から30秒の間は打っているローマ字の第1候補を auxUp に `[日本語]` の形で出すリアルタイムガイドを入れた（Ctrl-G・フォーカス喪失・IM 切替・30秒で止まり、30秒の時点は打鍵が無くてもタイマーで消える）。あわせて v1.4 監査が持ち越したローマ字の負債（13-REVIEW IN-01〜03）を閉じた。ガイドは隔離 fcitx5 を実 Hyprland に繋いだ gedit で目視確認した（M1〜M8 PASS）。

**Code:** 16 files, +3,587 / −71（`libsekka` の `context.rs` / `capi.rs` / `romaji.rs` / `kana_romaji.rs` / `conversion.rs`、統合テスト新規3ファイル `romaji_debt.rs` / `slash_separator.rs` / `realtime_guide.rs`、`fcitx5-sekka/src/sekka.{cpp,h}` と ctest `guide_test.cpp`、E2E 新規2ファイル `test_slash_separator.py` / `test_realtime_guide.py`、README 日英）

**Key accomplishments:**

- `xyi`/`lyi`→ぃ・`vyi`→う゛ぃ の専用規則で「字＋ゐ」の誤出力を直し、本番の `romaji_to_kana` を `romaji.rs` の自由関数にして `conversion.rs` のテストの写し `kana_of` を削除した。逆表の ゐ→wi／ゑ→we は意図どおり（D-217）と記録し、`yuwe` の到達を公開 API だけの統合テストで固定した（14-01）
- ローマ字バッファ先頭の `/` を保留として使うスラッシュ区切りを、`dispatch_input` の分岐1つと `commit_and_hold_slash`・`convert_and_stage` の数行で実装し、C ABI の統合テスト18本と隔離 fcitx5 の E2E 18本（D-224 の9行と D-220〜D-227 の各場面を打鍵数ごとに固定）で締めた（15-01〜15-02）
- 最後の Ctrl-J から30秒の間、Ctrl-J と同じ第1候補を auxUp に `[日本語]` で出す。期限と非破壊の候補計算は top-level `SekkaContext` に置き、時計は `now: Instant` の引数で差し替える（16-01）
- Ctrl-G（状態を問わず）・フォーカス喪失・IM 切替・明示リセットで窓を閉じ、Ctrl-G の確定・転送・取消は変えない。残り時間を C ABI に出し、30秒の時点で打鍵が無くても消える1回きりのタイマー（実測 30.001 秒）を `SekkaState` に入れた（16-02〜16-03）
- フル辞書で Ctrl-J と1打鍵の遅れが100ms の予算を大きく下回ることを記録し（1打鍵往復の記録値 3.2ms 以下）、README（日英）に `/` 区切りとガイドを書いた（16-03）
- 隔離 fcitx5 を実 Hyprland に繋いだ gedit で、auxUp だけのポップアップの描画・30秒の時点の消え方・単語登録中の表示を含む確認表 M1〜M8 が全て ok（16-04）

**Requirements:** 15/15 充足（SLASH-01〜05、GUIDE-01〜05、ROMA-07〜09、TEST-07〜08）

**Audit:** `milestones/v1.5-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 15/15、フェーズ 3/3、統合 9/9、E2Eフロー 3/3、Nyquist 3/3 compliant、SECURITY 3/3）

### Known verification overrides

`Known verification overrides: 0 newly acknowledged, 7 carried forward from a prior close (see STATE.md Deferred Items)`

- **covered_files の境界は2回目も機能した** — 共有ファイル（`context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h`）は最後に触る Phase 16 だけが covered_files に入れる、と ROADMAP の段階で決めた。Phase 14・15 は挙動（単体テスト・E2E）で検証し、3フェーズとも指紋が現行ツリーと一致したまま閉じた。監査後のコミットは `.planning/` の文書（VALIDATION・SECURITY・監査）だけ
- **v1.4 Phase 13 の VERIFICATION が stale** — Phase 16 の README（日英）追記がアーカイブ済みの covered_files を変えた。v1.5 の範囲外として監査で受け入れ、restamp していない

### Known Gaps / Technical Debt

v1.5 監査の `tech_debt`（全文は `milestones/v1.5-MILESTONE-AUDIT.md`）:

- クロスフェーズ（15×16）: `syncGuideTimer` は候補ウィンドウのクリック確定（`checkAndCommit` → `updatePreedit`）では呼ばれない。選び直し中はガイドが出ないので観測できる不整合は無い
- 16-REVIEW IN-02/IN-03/IN-05: `guide_remaining_ms` の doc（切り上げ）と実装（常に +1ms）のずれ、`extend_guide_at`・`GUIDE_WINDOW` が `pub`、テストとヘッダにプラン番号が残る。研究 A2（Ctrl+Alt+G・Ctrl+Super+G はガイドを閉じない、ユーザー未確認）・A3・A5、GUIDE-05 の最大値は記録のみ
- 15-REVIEW IN-01〜04: `/` の例外と D-221/D-221a の doc 不足、登録中の Ctrl-J／保留 `/` の BackSpace／FocusOut 後の状態が未固定、緩い assert
- 14-REVIEW IN-01/IN-02: `fuzzy.rs` のテストに変換手順の写しが残る、`romaji_to_kana` が `pub`

---

## v1.4 MRU 学習とローマ字規則の補完 (Shipped: 2026-10-03)

**Phases completed:** 2 phases, 8 plans, 18 tasks
**Timeline:** 2026-10-02 → 2026-10-03（2日、75 commits）
**Git range:** `e9c7824`（docs: start milestone v1.4）→ `d282613`
**Closeout type:** `verified_closeout`（v1.0 以来はじめて。下記「Known verification overrides」参照）

**Delivered:** 候補の学習を回数から MRU（最後に選んだ語が各段の先頭）へ切り替え、単語登録も同じ記録に統合し、v1.3 以前のユーザー辞書を順位を保ったまま起動時に一度だけ黙って移行するようにした。あわせて本家 kiyoka/sekka の非 AZIK 表にある46規則（-ye 拗音・v 行・w 系・-yi 系・`thu`/`dhu`・`l` 小書き）を足し、本家と他 IME で割れる規則は ddskk・libskk・Mozc に寄せた（`wi`/`we` → うぃ/うぇ）。MRU は隔離 fcitx5 の gedit で目視確認した。

**Code:** 23 files, +2,759 / −496（`libsekka` の `dictionary/user_dict.rs` / `context.rs` / `romaji.rs` / `candidate.rs` / `conversion.rs` / `bin/sekka-dict-tool.rs`、fixture ビルダー `examples/make-legacy-user-dict.rs`、E2E 新規2ファイル `test_mru_learning.py` / `test_romaji_rules.py`、README 日英）

**Key accomplishments:**

- ユーザー辞書の値を「選んだ回数」から辞書全体で単調増加する通し番号 `last_selected` に替え、同じコミットで v1.3 以前の値を `open` の中の1回の `sled::Batch` で順位を保って一度だけ移行した。隔離 fcitx5 の E2E で「赤化×5 → 石火×1 で石火が第1候補」まで通した（12-01）
- 単語登録（Ctrl-R）の記録を通常の確定と同じ `record_selection` に統合し、v1.3 の「読みの最大＋1」の `record_registration` を削除した（12-02）
- 移行を5本の統合テストと隔離 E2E で固め、`sekka-dict-tool dump` を新旧どちらの辞書でも書き換えずに3列で出すようにし、v1.3 形式の fixture ビルダーを足した。`spec.md`・`data-model.md`・README（日英）を MRU に直し、ダウングレード非対応と手動の退避・戻し方を実バイナリの互換記録に基づいて書いた（12-03〜12-05）
- v1.3 形式の fixture で隔離 fcitx5 を2回起動する実機 UAT で M1〜M6 が全て ok（移行後も順位が残る、1回の選択で先頭が替わる、登録語が第1候補、再起動で不変、通知もログも無い）（12-06）
- 本家の46規則を `build_romaji_rules` に足して `wi`/`we` を うぃ/うぇ に変え、カタカナ候補だけ「う゛」を1文字の「ヴ」に合成した。既存151規則のスナップショットと一意性のガードを規則追加の前に緑にして固めた。`Vaiorin` → Ctrl-K が「ヴァイオリン」になる（13-01）
- 隔離 fcitx5 の E2E 4本（`Vaiorin`・`tye`→ちぇ・小文字 `java` がひらがな優先・`vim` は Symbol のまま）と README（日英）の `wi`/`we` の告知で締めた（13-02）

**Requirements:** 16/16 充足（LEARN-01〜08、ROMA-01〜06、TEST-05〜06）

**Audit:** `milestones/v1.4-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 16/16、フェーズ 2/2、統合 6/6、E2Eフロー 3/3）

### Known verification overrides

`Known verification overrides: 0 newly acknowledged, 7 carried forward from a prior close (see STATE.md Deferred Items)`

- **Phase 13 の VERIFICATION を restamp した** — 監査後の README 追記（`0cb00af`、各1行を2行に）が covered_files の `fcitx5-sekka/README*.md` を変え stale になった。`0cb00af` の直前のツリーで再計算すると記録値 `b111323e…` と一致し、原因がこの README だけであることを確かめたうえで、ユーザー承認で指紋を再計算した（判定・証拠は不変、README 行に注記、`d282613`）
- **`12-UAT.md` に frontmatter を足した** — 先頭に `status:` が無く audit-open が `unknown` と読んでいた。本文の判定は PASS（M1〜M6 ok、`99d8c9c`）で、`status: complete` を足しただけ
- **covered_files の境界は機能した** — ROADMAP の段階で Phase 12 と 13 の covered_files が交差しないよう決めておいたため、v1.0〜v1.3 で毎回起きた「後続フェーズによる先行フェーズの stale」（covered-digest モード3）は起きなかった

### Known Gaps / Technical Debt

v1.4 監査の `tech_debt`（全文は `milestones/v1.4-MILESTONE-AUDIT.md`）:

- クロスフェーズ: v1.3 までに ゐ/ゑ を含む読みで学習・登録した語は `wi`/`we` では完全一致で届かない（`yi`/`wyi`/`wye` で届く）。移行は読みキーを書き換えない。README（日英）に記載済み（`0cb00af`）
- 13-REVIEW IN-01: 逆表 `kana_romaji.rs` の ゐ→wi / ゑ→we が入力側と逆向き（ROMA-F2）。IN-02 テストの `kana_of` が本番の写し。IN-03 `xyi`/`lyi`/`vyi` の副作用が未固定
- 12-REVIEW IN-01: `StoredEntry` が厳格すぎる行は移行されず、あとで1回選ぶと静かに順位を失う（修正対象外と決定）。IN-02〜05（import と型表記の不統一、古いコメント、LEARN-03 の E2E の打鍵と docstring の不一致、D-199 のログ確認が弱い）

---

## v1.3 単語登録と Alt 素通し (Shipped: 2026-10-01)

**Phases completed:** 2 phases, 11 plans, 23 tasks
**Timeline:** 2026-09-27 → 2026-10-01（5日、74 commits）
**Git range:** `b9a1236`（docs: start milestone v1.3）→ `9a480d3`
**Closeout type:** `override_closeout`（下記「Known verification overrides」参照）

**Delivered:** 変換中に Ctrl-R で登録モードに入り、Sekka 自身の変換で組み立てた語を（読み, 単語）としてユーザー辞書へ登録できるようにした（段数無制限の再帰登録、取消・フォーカス喪失時の巻き戻し、SIGKILL 後も残る永続化）。あわせて Alt+印字キーを Alt を外した文字として確定し、IME を切り替えずに Vim などを操作できるようにした。両機能は隔離 fcitx5 の E2E と実 Hyprland 上の Alacritty（nvim）・gedit の目視 UAT で確認した。

**Code:** 11 files, +6,225 / −233（`libsekka` の `context.rs` / `capi.rs` / `dictionary/user_dict.rs`、`fcitx5-sekka/src/sekka.cpp` と ctest `registration_test.cpp`、E2E 新規2ファイル `test_word_registration.py` / `test_alt_passthrough.py`）

**Key accomplishments:**

- Ctrl-R で登録モードに入り、入れ子の SekkaContext で内側の変換を隠し、Enter で読みと単語をユーザー辞書へ「その読みの先頭」として登録してアプリへ確定する経路を、libsekka → C ABI → fcitx5 アドオン → 隔離 DBus E2E まで端から端まで通した
- 候補ウインドウ中の Ctrl-R（D-167）と受け付けない形の拒否（D-169）、取消の正確な巻き戻し（D-174/D-179）、空の Enter の無視（REG-05）、内側の3状態からの Enter 登録（D-172/D-176）、候補問い合わせ・選択・クリックの active() 委譲（REG-02/D-116）を libsekka から C ABI・ctest・隔離 fcitx5 の E2E まで固定した
- BackSpace（D-175）・アプリへ送るはずのキー（D-177）・記号（D-177/D-158）・C-m（D-173）を `handle_registration_key` の最終形に組み込み、段数に制限の無い再帰登録（D-171）を単体・E2Eで固定した — 再帰の構造自体は10-01の入れ子で既に満たされており、本プランは主に確認とテスト固定の作業になった
- 新しい C ABI `sekka_context_finalize_for_reset`（D-181）で `SekkaState::reset(true)` を付け替え、登録中のフォーカス喪失（D-180）は全段を捨てて何も出さず、明示リセット（入れ子を含む）はいちばん外側の段の読みだけを確定することを libsekka・ctest・隔離 fcitx5 の E2E 3本まで固定した
- 隔離fcitx5を実際に終了・起動し直すE2E 5本で、登録した語がユーザー辞書ファイルの中身として重複なく残り、学習済みの読みでも第1候補になり、あいまい一致でも見つかり、SIGTERMでもSIGKILLでも再起動後に生き残ることを固定した
- 実 Hyprland 上の隔離 fcitx5（classicui）で gedit と Alacritty の両方について D-170/D-171 の見た目を目視確認し、全18セル ok で PASS。確認表 U7/U9 の期待値の記載ミスを実機挙動に合わせて訂正した
- `Alt+印字キー` を、Alt を外した文字として1回の CommitString で確定する経路（空のときも消費、転送なし）を、fcitx5 アドオンの keysym の選び方・libsekka の `dispatch_input` の新分岐・隔離 DBus E2E まで通した。
- ローマ字入力中・確定表示中・候補ウインドウ中（D-09 の表のキー Space/n/q/j を含む）の `Alt+印字キー` が、残っていた内容に Alt を外した文字を足して1回で確定し転送しないこと、確定した候補の学習が残ることを、capi・context・隔離 DBus E2E で固定し、コメントを D-185〜D-188 に合わせた。
- `Alt+Shift+キー`（Shift を効かせた文字）と `Alt+非印字キー`（確定してから Alt 付きで転送）、Ctrl / Super が重なった Alt（Alt を外さない）、キーリピート、消費した Alt+キーの release の扱いを、capi テスト6本と隔離 DBus E2E 21ケースで固定した（本体の変更なし）。
- 登録中の Alt 印字キーは何もせず、登録した語の確定表示では Alt を外して「幹事d」と連結し、登録後は空の Alt+d も「d」を確定する、という両機能をまたぐ流れを隔離 DBus E2E 1本で固定し、3層ゲートの全通過で TEST-04 を閉じた。
- Alt 素通し（Alt を外した文字をテキストで確定）が、実 Hyprland 上の Alacritty（nvim）と gedit で D-189 の6項目すべて目視 ok。判定 PASS（TEST-05 クローズ）

**Requirements:** 15/15 充足（REG-01〜10、ALT-01〜03、TEST-04〜05）

**Audit:** `milestones/v1.3-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 15/15、フェーズ 2/2、統合 7/7、E2Eフロー 6/6、Nyquist compliant）

### Known verification overrides

`Known verification overrides: 4 newly acknowledged, 5 carried forward from a prior close (see STATE.md Deferred Items)`

- **Phase 10 の `verification_status` が `stale`** — covered-digest のモード3。検証（`9a5ca76` 時点）の後に Phase 11 が covered_files の `libsekka/src/capi.rs` / `context.rs`、`fcitx5-sekka/src/sekka.cpp` を変更したため。frontmatter は `status: passed`。restamp はしていない。現行ツリーに対する判定は v1.3 監査と 11-VERIFICATION（passed）が担う
- **uat_gaps: `10-D170-UAT.md` / `11-D189-UAT.md`（status: unknown）** — UAT 形式でない実機記録のため audit-open が status を読めない。記録自体はそれぞれ `D-170 表示 UAT 判定: PASS`（18セル ok）・`D-189 実機 UAT 判定: PASS`、open scenario 0
- **todos 2件** — 次 milestone 候補（学習を頻度から MRU へ切り替え、`tye`→`ちぇ` 等の欠けているローマ字規則の追加）
- 持ち越し5件は v1.1 の `06-UAT.md`、v1.2 の `09-D156-UAT.md` と todos 3件

### Known Gaps / Technical Debt

v1.3 監査の `tech_debt`（全文は `milestones/v1.3-MILESTONE-AUDIT.md`）:

- 11-REVIEW WR-01: Meta/Hyper 修飾が modifiers に入らず alt_only 判定に見えない（Alt+Hyper+d が Alt+d として消費される）。D-158 と同形の既存の限界
- 11-REVIEW WR-02: rawKey／正規化後の keysym 選択に C++ 単体テストが無く、E2E が唯一の回帰ガード
- クロスフェーズ: トリガーキー判定が Alt の keysym 置換より先に走るため、Alt 付きトリガー（例 Alt+j）を設定すると Alt 素通しより優先される。D-111 どおりの意図だが組み合わせは未テスト
- 10-REVIEW info 3件（`updateRegistrationPanel` の重複、Esc/Ctrl-G 分岐の防御アサート欠如、未使用の cursor-pos 分岐）、11-REVIEW IN-01〜03（コメント重複、`would_forward_outside_registration` の名称/doc、テストコメントの決定 ID 誤記）
- 10-02-SUMMARY.md の frontmatter に `requirements-completed` が無い（他プランの SUMMARY で全件カバー済み）

---

## v1.2 確定挙動と候補順位の不具合修正 (Shipped: 2026-09-27)

**Phases completed:** 2 phases, 7 plans, 17 tasks
**Timeline:** 2026-09-27（1日、70 commits）
**Git range:** `c088e38`（docs: start milestone v1.2）→ `ea548a1`
**Closeout type:** `override_closeout`（下記「Known verification overrides」参照）

**Delivered:** 学習したあいまい候補が読みの完全一致の候補を追い越さないように候補の比較順を直し、確定と同時に押した印字できるキーを確定文字列へ連結して転送しないようにし、変換後の BackSpace を「元のローマ字に戻して1文字削る」1通りにまとめた。修正後のアドオンは実 Hyprland 上の Alacritty と gedit で目視確認した。本家 Sekka は判断材料に留め、新機能は入れていない。

**Code:** 12 files, +2,088 / −132（`libsekka` の `candidate.rs` / `context.rs` / `capi.rs`、`fcitx5-sekka/src/sekka.cpp` のコメント訂正、E2E 新規3ファイル）

**Key accomplishments:**

- `sort_candidates` の比較連鎖に `match_stage(tier)` という段を1つ挟み（group_rank → 段 → frequency → tier → score）、あいまい一致で学習した候補が未学習の完全一致の候補を追い越す不具合（RANK-01）を、context テストと隔離fcitx5のE2E（全層）の両方で赤→緑を確認して修正した。完全一致の中の学習優先（RANK-02）は退行なし。
- `merge_candidate` に `match_stage`（08-01）による段判定を挟み、`かど`で学習した頻度が`かく`の完全一致候補「角」へ持ち越されるバグ（D-147）を、単体テスト3本と`Kado`/`Kaku`のcontextテストで赤→緑を確認して修正し、アドオン再構築込みの3層テストゲート（cargo test 330件/ctest 70件/pytest 127件収集）を全て緑で通した。
- PROJECT.md の Key Decisions に本家調査・選んだ比較順・学習を強く効かせた理由を1行で記録し（D-153）、D-144導入で意味が変わった RANK-F1 と todo の記述を「完全一致の候補が無い綴りに限り残る」という正しい意味に訂正した（D-154）。コードは変更していない。
- 修正前の実機ログ（隔離fcitx5 5.1.16 + 実Hyprland、Alacritty 0.17.0/gedit 50.0）から、確定文字列消失はfcitx5のWayland送出順序ではなくAlacritty側の反映競合に起因すると特定し、COMMIT-02判定をLOSSと確定した
- 確定と同時に押した記号・スペースを転送せず確定文字列へ連結する`commit_with_trailing_char`をlibsekka単独で実装し、ローマ字入力中・確定表示中・選び直し中の全状態と境界値・修飾キーに広げて3層ゲート（cargo test 339件・ctest 70件・pytest e2e 130件+xfail1件）を緑にした。
- 確定表示中・候補ウインドウ表示中のBackSpaceを「元のローマ字に戻して1文字削るだけで確定・転送・学習しない」の1規則へ統一し、`backspace()`1箇所に集約。隔離DBus E2E 4本と3層ゲート（cargo test 346・ctest 70・pytest e2e 134+xfail1）を緑にした。
- D-155の実機ログの結論に合わせてsekka.cppの順序保証コメントを訂正し（コードは無変更）、修正後アドオンを実Hyprland上のAlacritty・geditで目視確認した結果をCOMMIT-04判定PASSとして記録、PROJECT.mdのKey DecisionsにPhase 9の決定（D-166）を1行追加した。

**Requirements:** 6/6 充足（RANK-01〜02、COMMIT-01〜04）。COMMIT-02 は Alacritty 上の Claude Code チャット入力欄の例外つき、COMMIT-04 は Alacritty（`cat`）と gedit の範囲で受理

**Audit:** `milestones/v1.2-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 6/6、フェーズ 2/2、統合 6/6、E2Eフロー 4/4、Nyquist compliant）

### Known verification overrides

`Known verification overrides: 5 newly acknowledged, 1 carried forward from a prior close (see STATE.md Deferred Items)`

- **Phase 8 の `verification_status` が `stale`** — 検証（`bddee1b`）の後に covered_files の `libsekka/src/context.rs` をコードレビュー修正（`89f2069` WR-01・`aff1e34` WR-02）と Phase 9（`921300a`・`2e271b0`）が変更したため。frontmatter は `status: passed`。restamp はしていない
- **uat_gaps: `09-D156-UAT.md`（status: unknown）** — UAT 形式でない実機記録のため audit-open が status を読めない。記録自体は `COMMIT-04 判定: PASS`、open scenario 0
- **todos 4件** — 次 milestone 候補（単語登録、RANK-F1 の学習単位、Claude Code チャット入力欄の例外）と tooling（worktree 分離）。Phase 8 で解決済みの todo 1件は close 前に `todos/done/` へ移した
- 持ち越し1件は v1.1 の `06-UAT.md`（diagnosed）

### Known Gaps / Technical Debt

v1.2 監査の `tech_debt`（全文は `milestones/v1.2-MILESTONE-AUDIT.md`）:

- 09-REVIEW WR-01: 選び直し中の BackSpace 分岐が `backspace()` の戻り値を無視し `debug_assert!` のみに依存（現状の不変条件下では実害なし）
- E2E ヘルパーの重複（08-REVIEW WR-03、09-REVIEW IN-01）、ウインドウを閉じる3行の重複（09-REVIEW IN-02）、候補選択ループの境界の緩さ（08-REVIEW IN-01）
- COMMIT-04 の実機確認は Alacritty（`cat`）と gedit のみ。raw mode の TUI（nano 等）の記録は無い
- ROADMAP の Phase 9 成功基準2・4 の文言は受理した範囲に合わせて直していない。`09-VERIFICATION.md` 本文の Status 行が human_needed のまま（frontmatter は passed）
- Tooling: `gsd-tools query verification status` が 08/09 とも `missing` を返す

---

## v1.1 辞書パスの StandardPaths 探索化 (Shipped: 2026-09-27)

**Phases completed:** 2 phases, 9 plans, 19 tasks
**Timeline:** 2026-09-26 → 2026-09-27（2日、79 commits）
**Git range:** `649b489`（docs: start milestone v1.1）→ `7026efc`
**Closeout type:** `override_closeout`（下記「Known verification overrides」参照）

**Delivered:** マスター辞書とユーザー辞書の既定パスを fcitx5 の `StandardPaths` で解決するようにし、`/usr/share` を持たない環境（NixOS 等）でも設定なしで Sekka が変換できるようにした。明示指定・v1.0 旧既定値との互換と、書き込み可能な辞書を拒否する CR-01 ガードは維持した。

**Code:** 24 files, +2,973 / −180（`fcitx5-sekka` / `e2e` / `specs` / CI。新規 `sekkadictpath.{h,cpp}` と GTest 1,050行、E2E 3ファイル）

**Key accomplishments:**

- `DictionaryPath` が空のとき `fcitx::StandardPaths::locateAll(PkgData, "sekka/master-dict.db")` の全候補を CR-01/D-64 で1件ずつ判定して読み込む経路を、TDD で実 `StandardPaths` インスタンス相手に実証し、fcitx5 の下限を 5.1.13 へ引き上げた。
- 候補の順序・書き込み可能/壊れた/開けない候補の飛ばし・明示指定の非フォールバックを実 `fcitx::StandardPaths` の10本の回帰テストで固定し、探索で見つからないときの「探索場所に見つかりません」通知（探索場所を先頭3件＋件数に畳んだ要約付き）を、1回の読み込み分をまとめて重複抑止する束として `SekkaEngine::notifyDictionaryErrors()` に実装した。
- `DictionaryPath` の既定値を空文字列にし、v1.0の旧固定パスと完全一致する値だけをメモリ上で空へ読み替える機構（`sekka.conf` へは書き戻さない）を、設定読み込みの唯一の入口 `readSekkaConfig()` に集約して起動時・`reloadConfig()`・`setConfig()` の全経路に配線し、2つのパス項目にツールチップと日本語訳を付けた。
- `UserDictionaryPath` が空のときのユーザー辞書の既定パスを、v1.0 の `HOME` 環境変数の手組みから `fcitx::StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` へ置き換え、`XDG_DATA_HOME` 未設定なら v1.0 と文字列として完全一致するパスで学習データを引き継ぐようにした。provider 例外・空・非絶対パスのいずれでも落ちない例外境界を実 `fcitx::StandardPaths`（ローカルインスタンスと本番の `global()` の両方）で固定し、`sekka.cpp` から環境変数の直読みと例外を投げるディレクトリ作成を除いた。
- `resolveMasterDictionaryCandidates()` の探索分岐を locate と searched 列挙の2つの独立した例外境界に分離し、列挙側の失敗でも locate 済みの候補を破棄しないよう修正（G-06-1 / 06-REVIEW.md CR-01）。挙動不変リファクタ→故障注入によるRED→分離によるGREENのTDDサイクルを踏み、分離の反対側（locate失敗）とCR-01の維持も characterization テストで固定した。
- `DictionaryPath`を書かず`XDG_DATA_DIRS`を一時prefixだけに向けた隔離fcitx5が、その prefixの辞書で変換できることを実fcitx5で初めて確認し、`env_overrides`の門番と「見つからない」通知（D-132）を独立テストで固定した。
- v1.0旧既定値の読み替え（PATH-05）、SetConfigでの再起動なし切り替え（PATH-07）、`$XDG_DATA_HOME`の0444優先とCR-01拒否フォールバック（PATH-03）の3件を実fcitx5のE2Eで固定し、製品側のgapは見つからなかった。
- `XDG_DATA_HOME`を隔離HOME配下の別名ディレクトリへ向けると、ユーザー辞書がそこ（`fcitx5/sekka/user-dict.db`）に作られ、学習がSIGTERM再起動後も第1候補・ダンプの両方に残ることを実fcitx5で確認し、`sekka_restart_session_factory`に`env_overrides`/`OMIT_LINE`を追加配線した。
- README（日英）の設定表の既定値を実態（辞書パスは空で自動探索、ユーザー辞書パスは `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`）に訂正し、探索順・明示指定による上書き・0444の条件を説明する「辞書の探索」節を新設。libsekka の `dump` 例と spec 文書3本（spec.md/quickstart.md/research.md）も同じ仕様に揃えた。

**Requirements:** 16/16 充足（PATH-01〜07、USER-01〜03、BUILD-01〜02、TEST-01〜03、DOC-01）

**Audit:** `milestones/v1.1-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 16/16、フェーズ 2/2、統合 16/16、E2Eフロー 6/6、Nyquist compliant）

### Known verification overrides

`Known verification overrides: 1 newly acknowledged, 0 carried forward from a prior close (see STATE.md Deferred Items)`

- **uat_gaps: `06-UAT.md`（status: diagnosed）** — UAT で報告した CR-01 の gap は 06-05（G-06-1）で修正し、06-VERIFICATION の再検証で passed 済み。UAT ファイルの status だけが更新されていなかったため acknowledge した
- **Phase 6 の `verification_status` が `stale`** — `covered_files` に入っていた `fcitx5-sekka/README.md` / `README.en.md` を Phase 7（DOC-01）が書き換えたため指紋が外れた（v1.0 と同じ構造的な原因）。frontmatter は `status: passed`。現行ツリーの判定は v1.1 監査と Phase 7 の検証が担う。再検証を伴わない restamp はしなかった

### Known Gaps / Technical Debt

v1.1 監査の `tech_debt`（全文は `milestones/v1.1-MILESTONE-AUDIT.md`）:

- WR-01: `walkDictionaryCandidates` の `access(W_OK)` と読み込みの間の TOCTOU（v1.0 由来、探索候補全体に露出面が拡大）
- WR-02: `e2e/conftest.py` `_write_sekka_conf` が `user_dict_db` を検証なしに `mkdir(parents=True)`（現状の呼び出しでは踏まれない）
- GitHub Actions CI に pytest e2e ジョブが無い。3層ゲートは `test_command` でのみ走り、公開ミラー側の PR では探索挙動の回帰を検出できない
- USER-02 の「`XDG_DATA_HOME` 本当に未設定」は E2E ではなく GTest 2本で担保（隔離不変条件 D-46(2) と衝突するため、D-137）
- Info 級: `sekka.cpp` の未使用 include、notifyTexts/logTexts の二重構築、`DictionaryErrorNotice::path` の名前と中身の食い違い、conftest のコメント不足ほか
- Tooling: `gsd-tools verification status` が VERIFICATION.md があっても `missing` を返す

---

## v1.0 実機検証と本家Sekka準拠化 (Shipped: 2026-09-26)

**Phases completed:** 10 phases（ROADMAP上は11フェーズ。Phase 1 はプラン0本のベースライン）, 52 plans, 122 tasks
**Timeline:** 2026-09-19 → 2026-09-26（8日、426 commits）
**Git range:** `be547c1`（feat: fcitx5-sekka と libsekka の初期実装）→ `c37755a`
**Closeout type:** `override_closeout`（下記「Known verification overrides」参照）

**Delivered:** 既存実装（`specs/001-fcitx5-sekka-impl` の全52タスク）を隔離fcitx5環境の実機で検証し、検証の前提として判明した本家Sekka（kiyoka/sekka）との仕様乖離を5本の挿入フェーズで潰した。新規機能の追加はゼロ。

**Code:** Rust 13,065行（libsekka）／ C++ 1,441行＋ヘッダ 402行（fcitx5-sekka）／ Python 5,624行（E2Eハーネス）

**Key accomplishments:**

- **操作モデルを本家Sekka準拠へ作り直した（Phase 1.1 / 1.2）** — Ctrl-Jで第1候補をpreeditへ置く遅延コミット（D-08改）と、確定表示状態からの再Ctrl-Jによる選び直しを実装。当初案の「即コミット→アプリから文字列を取り返す」は SurroundingText 非対応アプリとフォーカス移動で成立しないことが実機UATで判明したため撤回し、`deleteSurroundingText`／BackSpace転送の経路を両端から完全撤去した
- **記号・数字の変換分岐を本家準拠で揃えた（Phase 1.3）** — `.` `,` などのASCII記号をローマ字バッファに受け入れ、5variantの入力形ディスパッチャ（`InputShape`）を通して本家の辞書格納順（．・。…／，、）と数字4分岐（全角／素の半角／各桁漢数字／位取り漢数字、上限を本家20桁から52桁へ拡張）を実装
- **あいまい検索を本家準拠の4段構造へ戻した（Phase 2.1 / 3.1）** — 比較対象を「かな同士・閾値0.8・Ctrl-Jごとに辞書全走査」から「ローマ字同士・閾値0.94・索引バケットを1回引く」へ作り直し、さらにSymSpell第2層（削除バリアントのCSRハッシュ索引、FORMAT_VERSION=2）を埋めて「完全一致 → JW=1.0 → SymSpell → JW<1.0」を完成させた。訓令式 `Konnitiha` → `今日は` が実機で通る
- **マスター辞書を書き込み権限不要の不変フォーマットへ移し、生成をビルドに載せた（Phase 2.1）** — 単一ファイル・mmap・二分探索・ローマ字索引同梱（175,789キー / 21.7MB / 索引133,292件）。sledは `/usr/share/fcitx5/sekka/` のような読み取り専用ディレクトリを開けないため配布と両立しなかった（D-61）。SKK-JISYO.L は固定コミット＋SHA256で取得し、既定OFFの `SEKKA_BUILD_DICT` でビルドの重さは不変
- **学習を配線して永続化まで通した（Phase 1.4 / 4）** — 記録点を確定の唯一の出口 `flush_last_commit` 一箇所に置き、`record_selection` を sled の `fetch_and_update` で CAS 原子化。`sekka_context_save_dictionaries()` の常時0返却スタブを実効化し、`AddonInstance::save()` フック（D-98②）で `fcitx5 -r` 再起動後も学習済みの優先順位が保持されることを自動E2Eで固定した
- **fcitx5統合と設定・通知を完結させた（Phase 5）** — トリガーキー判定をC++側の `Key::checkKeyList` へ移して libsekka は引数なしの `sekka_context_trigger()` だけを公開（D-110、既定のControl+jすら一致していなかった正規化バグを検出・修正）、辞書パスの再起動なし差し替え、番号ラベル廃止とクリック確定（D-115/D-116）、辞書ロード失敗6分岐からの `org.freedesktop.Notifications.Notify` 発報（D-105）
- **3層テストを1コマンドの自動ゲートに載せた（Phase 3、D-80）** — `cargo test` / `ctest` / `pytest e2e` が `workflow.test_command` で一括実行される。E2Eは隔離dbus-daemon＋ヘッドレスfcitx5に実キーイベントを流す方式（実デスクトップのfcitx5設定を書き換えない）
- **フル辞書での遅延を実測で固定した** — Ctrl-JのE2E遅延は中央値0.64〜1.70ms（100ms予算に対し97ms以上の余裕）。RSSは記録専用として測るだけにし、上限制約自体をD-120で取り下げた

**Requirements:** 15/15 充足（FR-001〜FR-015）。FR-016 は v2 へ正式移管（`DICT-V2-01` / `DICT-V2-02`、2026-09-23 Phase 3 discuss D-72）

**Audit:** `milestones/v1.0-MILESTONE-AUDIT.md` — 判定 `tech_debt`（要件 15/15、フェーズ 10/10、統合シーム 9/9・BLOCKER 0・WARNING 1、E2Eフロー 6/6）

### Known verification overrides

`Known verification overrides: 0 newly acknowledged, 0 carried forward from a prior close` — 未解決アーティファクト監査（`audit-open`）は全カテゴリ clear、過去クローズからの持ち越し suppression も 0 件。

ただし `init.manager` の `all_phases_verified` は **false** で、この milestone は `override_closeout` として閉じた。11フェーズ中9フェーズ（1.1 / 1.2 / 1.4 / 2 / 2.1 / 3 / 3.1 / 4、および VERIFICATION.md を持たない Phase 1）の `verification_status` が `stale`。

- **原因**: `#4155` の covered-digest 指紋照合。`*-VERIFICATION.md` が `covered_files` + `covered_digest` を宣言すると、以降その一覧のファイル内容を再ハッシュして照合する。逐次実行のマイルストーンでは後続フェーズが同じソース（`libsekka/src/context.rs` `capi.rs`、`fcitx5-sekka/src/sekka.cpp`、`specs/.../spec.md` 等）と共有プランニング文書（`.planning/REQUIREMENTS.md` 等）を必ず触るため、**先行フェーズの指紋は構造的に必ず外れる**。Phase 1.3 が `passed` のままなのは指紋を宣言しておらず旧 mtime 判定だから、Phase 5 が `passed` なのは最終フェーズで指紋を restamp 済みだから
- **判定の否認ではない**: 各 `*-VERIFICATION.md` の frontmatter は全フェーズ `status: passed`。現行ツリーに対する判定は v1.0 milestone監査（要件15/15・クロスフェーズBLOCKER 0・E2Eフロー6/6）と Phase 5 の検証（45ファイルの指紋が現行内容と一致）が担っている
- **選ばなかった策**: 9フェーズの `covered_digest` を `verification.fingerprint` で再計算して `passed` に戻せば `verified_closeout` になるが、再検証を伴わない restamp は「当時の判定が現行内容にも成立する」と暗黙に主張することになるため採らなかった

### Known Gaps / Technical Debt

v1.0 監査が tech debt として記録した項目（全文は `milestones/v1.0-MILESTONE-AUDIT.md` の `tech_debt` セクション）:

- **文書ドリフト**: `specs/001-fcitx5-sekka-impl/data-model.md:135` のヘッダ長が `40バイト固定` のまま（実装は `HEADER_LEN = 48`、`libsekka/src/dictionary/dict_format.rs:58`）。SymSpellハッシュ表・ポスティング配列の節が未追記。`tasks.md:124`（T042）に Phase 5 の D-110/D-112 で削除された C ABI セッター2本の名前が残る
- **D-97 Deferred**: SymSpell層に件数上限がなく `かんじ` 等で候補が564〜602件に膨張する。遅延予算には余裕があるが選び直しの打鍵数に効くUX判断として未決
- **回帰テストの穴**: `fcitx5-sekka/test/candidate_list_test.cpp:67-97` のクリック確定テストが、コールバック中に候補リストを破棄/差し替えるケース（`selectAt()` の安全性コメントが想定するまさにその状況）を通していない。3レビュー連続で持ち越し。ASan/UBSan下のテスト追加が推奨
- **UAT honesty caveat**: 候補ウィンドウのページング（>10候補）は mini-dict が7候補しか出さないため未観測。辞書エラー通知の実デスクトップ描画は 05-05 の `Notify` 引数を replay して確認したもので、fcitx5 自身が実セッションバスへ発報するところは未観測
- **Nyquist検証カバレッジ**: `VALIDATION.md` が 01.1 / 01.2 / 01.3 / 03.1 / 04 で plan-phase の `status: draft` のまま validate-phase に突き合わされていない。03 は `VALIDATION.md` 自体が存在しない
- **セキュリティ検証カバレッジ**: `SECURITY.md` があるのは 01.4 / 02 / 02.1 / 03.1 / 05 の5フェーズのみ
- **`phase.complete` の二相要件誤書き戻し**: FR-005 / FR-009 / FR-011 / FR-012 / FR-015 が Complete へ誤って書き戻される事象が計4回再発。恒久対策なし。唯一有効な策は `04-REQUIREMENTS-GUARD.md` の手運用（実行前に退避 → 実行後に diff → 差し戻し）
- **05-VERIFICATION.md の本文ドリフト**: `## Gaps Summary` に「The phase is not marked passed …」が残り frontmatter の `status: passed`（UAT後に `c1b33d3` で確定）と矛盾。05-UAT.md では該当項目が `result: pass` のため実体は解決済みで、本文の更新漏れ
- **IN-01/IN-02（Info、意図的に未修正）**: `libsekka/bin/sekka-dict-tool.rs:72-88` の `dump` が実際の `DictError` に関わらず固定のロック競合ヒントを出す（診断ツール専用・入力経路外）。`sekka_user_dict_new` のユーザー辞書オープン失敗がエラーコードを区別せず素のNULLに潰れる（既存の非対称性）
