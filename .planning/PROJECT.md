# fcitx5-sekka

## What This Is

日本語入力メソッドエンジン「Sekka」をfcitx5向けに実装するプロジェクト。変換ロジックと辞書アクセスを担うRustライブラリ`libsekka`（C ABI公開）と、それをfcitx5フレームワークに統合するC++20アドオン`fcitx5-sekka`の二層構成。開発用メタリポジトリ（sekka-fcitx5）としてspec-kit（`specs/001-fcitx5-sekka-impl/`）で仕様管理されている。将来的に`libsekka`は独立リポジトリへ、`fcitx5-sekka`はfcitx5 organizationへそれぞれ分離する前提で設計されている。

## Core Value

ローマ字入力からSekka独自の大文字規則に基づくローカルなかな漢字変換が、外部サーバー通信なしに高速・正確に動作すること。

## Current State

**Shipped: v1.5 スラッシュ区切りとリアルタイムガイド**（2026-10-12） — 3フェーズ・7プラン・17タスク。`.planning/milestones/v1.5-ROADMAP.md` に全文をアーカイブ。

ローマ字バッファがあるときの `/` は左を変換せずに確定して `/` を preedit に保留し、次が Ctrl-J なら `/` を捨てて後ろだけを変換、それ以外のキーなら `/` を文字として確定する（案 B。`Linux/nihongo` Ctrl-J → 「Linux日本語」の14打で本家と同じ。`Z//nihongo` → 「Z/日本語」、`https://` はそのまま）。最後の Ctrl-J から30秒の間は、打っているローマ字の第1候補（Ctrl-J と同じ `build_candidate_list_for` の先頭）を入力パネルの auxUp に `[日本語]` の形で出し、Ctrl-G・フォーカス喪失・IM 切替・30秒で止め、Ctrl-J のたびに30秒に戻す。30秒の時点では打鍵が無くても1回きりのタイマー `syncGuideTimer` で消す。第1候補の表示中・選び直し中・単語登録中は出さず、`/` の保留中は後ろのローマ字だけについて出す。設定トグルは無い。あわせて v1.4 のローマ字の負債（13-REVIEW IN-01〜03）を閉じた: 逆表の ゐ→wi／ゑ→we は意図どおり（D-217）、`romaji_to_kana` を `romaji.rs` の自由関数にして写しの `kana_of` を削除、`xyi`/`lyi`→ぃ・`vyi`→う゛ぃ。ガイドは隔離 fcitx5 を実 Hyprland に繋いだ gedit で目視確認した（`16-UAT.md` M1〜M8 PASS）。フル辞書の Ctrl-J と1打鍵の遅れは100ms の予算を大きく下回る（1打鍵往復の記録値 3.2ms 以下）。`libsekka`（Rust `src/` 19,548行）＋`fcitx5-sekka`（C++ `src/` 1,247行 / ヘッダ 806行）＋E2E（Python 11,155行）。3層テストゲートは `cargo test` lib 452＋bin 21＋統合 35・`ctest` 85・`pytest` 230 passed + 1 xfailed。

**閉じ方**: `verified_closeout`（v1.4 に続き2回目、restamp なし）。共有ファイル（`context.rs`・`capi.rs`・`sekka.cpp`・`sekka.h`）は最後に触る Phase 16 だけが covered_files に入れる、と ROADMAP の段階で決めた境界が守られ、3フェーズとも VERIFICATION の指紋が現行ツリーと一致したまま閉じた。唯一、Phase 16 の README（日英）追記でアーカイブ済みの v1.4 Phase 13 の指紋が stale になったが、v1.5 の範囲外として監査で受け入れた（restamp はしていない）。新たな acknowledge は0件、過去の close で acknowledge した7件は引き続き抑止中。監査は `tech_debt`（要件15/15・統合9/9・フロー3/3、Nyquist 3/3 compliant、SECURITY 3/3）。

<details>
<summary>v1.4 MRU 学習とローマ字規則の補完（2026-10-03）</summary>

**Shipped: v1.4 MRU 学習とローマ字規則の補完**（2026-10-03） — 2フェーズ・8プラン・18タスク。`.planning/milestones/v1.4-ROADMAP.md` に全文をアーカイブ。

候補の学習は回数ではなく「最後に選んだ」で決まる。ユーザー辞書の値は辞書全体で単調増加する通し番号 `last_selected` になり、完全一致の段は常にあいまい一致の段より上、各段の中は最後に選んだ語が先頭（第1候補のままの確定も記録する）。単語登録（Ctrl-R）も同じ `record_selection` で記録する。v1.3 以前のユーザー辞書は `open` の中の1回の `sled::Batch` で順位を保って一度だけ移行し、何も通知しない。ダウングレードは非対応で、手順は `libsekka` の README（日英）の「更新の注意（v1.4）」にある。ローマ字は本家 kiyoka/sekka の非 AZIK 表の46規則（-ye 拗音・v 行・w 系・-yi 系・`thu`/`dhu`・`l` 小書き）を足し、`wi`/`we` は他3 IME に合わせて うぃ/うぇ にした（ゐ/ゑ は `yi`/`wyi`/`wye`。v1.3 までに ゐ/ゑ の読みで学習した語もこの打ち方で引く）。v 行は「う゛」2文字で出し、カタカナ候補だけ「ヴ」に合成する。MRU は隔離 fcitx5 の gedit で目視確認した（`12-UAT.md` M1〜M6 PASS）。`libsekka`（Rust `src/` 18,984行）＋`fcitx5-sekka`（C++ `src/` 1,173行 / ヘッダ 750行）＋E2E（Python 9,656行）。3層テストゲートは `cargo test` lib 438＋bin 21・`ctest` 76・`pytest` 196 passed + 1 xfailed。

**閉じ方**: `verified_closeout`（v1.0 以来はじめて）。Phase 12 と 13 の covered_files が交差しないよう ROADMAP の段階で境界を決めておいたため、後続フェーズによる stale は起きなかった。監査後の README 追記（`0cb00af`）が Phase 13 の指紋を変えたが、原因がその README だけであることを旧版での再計算で確かめて restamp した（`d282613`）。`12-UAT.md` は先頭に `status:` が無く未完了扱いだったので、判定（PASS）は変えずに frontmatter を足した。過去の close で acknowledge した7件は引き続き抑止中（新たな acknowledge は0件）。監査は `tech_debt`（要件16/16・統合6/6・フロー3/3）。

</details>

<details>
<summary>v1.3 単語登録と Alt 素通し（2026-10-01）</summary>

**Shipped: v1.3 単語登録と Alt 素通し**（2026-10-01） — 2フェーズ・11プラン・23タスク。`.planning/milestones/v1.3-ROADMAP.md` に全文をアーカイブ。

変換中に Ctrl-R で IME 内の登録モードに入り、Sekka 自身の変換で単語を組み立てて（読み, 単語）をユーザー辞書へ登録できる。登録は変換状態を丸ごと入れ子にした再帰のセッション（`RegistrationSession.inner`）で、段数に制限は無い（D-171）。登録語はその読みの最大頻度＋1 で書かれ、次の変換の第1候補になり、あいまい一致でも出て、SIGKILL 後も残る（D-182）。取消は C-r 直前の状態へ戻り、フォーカス喪失は何も出さず、明示リセットはいちばん外側の読みだけを確定する（D-174/D-180/D-181）。Sekka が有効な間、`Alt+印字キー` は Alt を外した文字として `commitString` で確定し、preedit・確定表示・候補が残っていればその末尾に連結する（D-184〜D-188）。両機能は実 Hyprland 上の Alacritty（nvim）と gedit で目視確認した。`libsekka`（Rust `src/` 17,432行）＋`fcitx5-sekka`（C++ `src/` 1,173行 / ヘッダ 750行）＋E2E（Python 9,209行）。3層テストゲートは `cargo test` 408・`ctest` 76・`pytest` 189 passed + 1 xfailed。

**閉じ方**: `override_closeout`。Phase 10 の VERIFICATION は、検証後に Phase 11 が covered_files の `capi.rs` / `context.rs` / `sekka.cpp` を変えたため指紋が stale（frontmatter は passed、restamp はしていない）。`10-D170-UAT.md` / `11-D189-UAT.md`（UAT 形式でない実機記録、どちらも PASS）と pending todo 2件を acknowledge した。現行ツリーの判定は v1.3 監査（要件15/15・統合7/7・フロー6/6、`tech_debt`）と Phase 11 の検証が担う。

</details>

<details>
<summary>v1.2 確定挙動と候補順位の不具合修正（2026-09-27）</summary>

**Shipped: v1.2 確定挙動と候補順位の不具合修正**（2026-09-27） — 2フェーズ・7プラン・17タスク。`.planning/milestones/v1.2-ROADMAP.md` に全文をアーカイブ。

候補の比較順は `group_rank` → 段（完全一致 / あいまい一致）→ frequency → tier → score になり、あいまい一致で学習した候補が完全一致の候補を追い越さなくなった（D-144〜D-147）。確定と同時に押した印字できるキーは確定文字列に連結して転送せず（D-158）、変換後の BackSpace は状態によらず「元のローマ字に戻して1文字削る」（D-160 / D-161）。確定文字列の消失は fcitx5 の送出順序ではなく Alacritty 側の反映競合が原因と実機ログで特定した（D-155）。修正後のアドオンは、実デスクトップの fcitx5 設定を書き換えない手順（隔離 fcitx5 を実 Hyprland にだけ繋ぐ、`milestones/v1.2-phases/09-backspace/uat/`）で Alacritty と gedit の目視確認を通した。`libsekka`（Rust `src/` 13,848行）＋`fcitx5-sekka`（C++ `src/` 1,077行 / ヘッダ 732行）＋E2E（Python 7,091行）。3層テストゲートは `cargo test` 346・`ctest` 70・`pytest` 134 passed + 1 xfailed。

**閉じ方**: `override_closeout`。Phase 8 の VERIFICATION は、検証後にレビュー修正と Phase 9 が `libsekka/src/context.rs` を変えたため指紋が stale（frontmatter は passed）。`09-D156-UAT.md`（UAT 形式でない実機記録）と pending todo 4件を acknowledge した。現行ツリーの判定は v1.2 監査（要件6/6・統合6/6・フロー4/4、`tech_debt`）と Phase 9 の検証が担う。COMMIT-02 は Claude Code チャット入力欄の例外つき、COMMIT-04 は Alacritty（`cat`）と gedit の範囲で受理した。

</details>

<details>
<summary>v1.1 辞書パスの StandardPaths 探索化（2026-09-27）</summary>

**Shipped: v1.1 辞書パスの StandardPaths 探索化**（2026-09-27） — 2フェーズ・9プラン・19タスク。`.planning/milestones/v1.1-ROADMAP.md` に全文をアーカイブ。

マスター辞書は `DictionaryPath` が空なら `fcitx::StandardPaths::locateAll(PkgData, "sekka/master-dict.db")` の候補を順に CR-01（書き込み可能なら拒否）で判定して読み、ユーザー辞書の既定パスは `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db`。`/usr/share` を持たない環境（`XDG_DATA_DIRS` 上の別 prefix にだけ辞書がある NixOS 相当）でも設定なしで変換できることを隔離 fcitx5 の E2E で固定した。v1.0 の旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` はメモリ上で空に読み替える（`sekka.conf` へは書き戻さない）。fcitx5 の下限は 5.1.13。`fcitx5-sekka`（C++ `src/` 1,799行、うち新規 `sekkadictpath.{h,cpp}` 451行）。

**閉じ方**: `override_closeout`。Phase 6 の VERIFICATION は、`covered_files` の README（日英）を Phase 7（DOC-01）が書き換えたため指紋が stale（v1.0 と同じ構造的原因。frontmatter は passed）。`06-UAT.md` の `diagnosed` は gap 修正済み（06-05）のまま status が古かったものを acknowledge した。現行ツリーの判定は v1.1 監査（要件16/16・統合16/16・フロー6/6、`tech_debt`）と Phase 7 の検証が担う。

</details>

<details>
<summary>v1.0 実機検証と本家Sekka準拠化（2026-09-26）</summary>

**v1.0 実機検証と本家Sekka準拠化**（2026-09-26） — 10フェーズ・52プラン・122タスク。`.planning/milestones/v1.0-ROADMAP.md` に全文をアーカイブ。

`libsekka`（Rust 13,065行）＋`fcitx5-sekka`（C++ 1,441行 / ヘッダ 402行）＋E2Eハーネス（Python 5,624行）。テストは3層（`cargo test` / `ctest` / `pytest e2e`）が `workflow.test_command` で一括実行される（D-80）。マスター辞書はSKK-JISYO.L由来175,789キーの不変単一ファイル（mmap・21.7MB・ローマ字索引133,292件・SymSpell削除バリアント索引同梱、FORMAT_VERSION=2）、ユーザー辞書はsled。Ctrl-JのE2E遅延はフル辞書で中央値0.64〜1.70ms（予算100msに対し97ms以上の余裕）。

**閉じ方**: `override_closeout`。11フェーズ中9フェーズの `*-VERIFICATION.md` は `covered_digest` 指紋照合で `stale` だが、これは後続フェーズが同じソースを触ることによる構造的帰結で、判定の否認ではない。現行ツリーに対する判定は v1.0 milestone監査（要件15/15・クロスフェーズBLOCKER 0・フロー6/6、`tech_debt`）とPhase 5の検証（45ファイルの指紋が現行と一致）が担っている。詳細は `.planning/MILESTONES.md` と `STATE.md` の Deferred Items。

</details>

## Next Milestone Goals

未定（`/gsd-new-milestone` で決める）。候補は pending todo 3件（Claude Code チャット欄で確定直後の非印字キー転送により確定文字列が消える件、打ち直したミスタイプで前に選んだあいまい候補を先に出すかの判断＝RANK-F1、phase ブランチと worktree 分離の運用）、REQUIREMENTS の Future（ROMA-F1 `wha`/`whu`・`ye`、ROMA-F2 逆表の非対称の残り、LEARN-F1 学習の上限とオン／オフ、CI-F1 E2E の CI 化、CAND-F1 SymSpell 層の件数上限）と下記 Backlog。

## Backlog（v1.0〜v1.5 からの持ち越し）

milestone 監査が tech debt として明示的に持ち越した項目（`.planning/milestones/v1.0-MILESTONE-AUDIT.md` / `v1.1-MILESTONE-AUDIT.md` / `v1.2-MILESTONE-AUDIT.md` / `v1.3-MILESTONE-AUDIT.md` / `v1.4-MILESTONE-AUDIT.md` / `v1.5-MILESTONE-AUDIT.md` の `tech_debt` セクションが正）。

**v1.5 から:**

- **ガイドの小項目**（16-REVIEW IN-02/IN-03/IN-05）: `guide_remaining_ms` の doc は「切り上げ」だが実際は常に +1ms。`extend_guide_at` と `GUIDE_WINDOW` は `pub`（`pub(crate)` で足りる）。`guide_test.cpp` と `sekka.h` のコメントにプラン番号が残る
- **Ctrl+Alt+G / Ctrl+Super+G**（16-RESEARCH A2）: ガイドを閉じない（既存の取消条件「Ctrl あり・Alt/Super なし」に揃えた）。ユーザー未確認
- **v1.4 Phase 13 の VERIFICATION**: Phase 16 の README 編集でアーカイブ済みの指紋が stale になった（v1.5 の範囲外として受け入れ、restamp していない）
- **ガイドのタイマーとクリック確定**（v1.5 監査の integration WARNING）: `syncGuideTimer` は `keyEvent` の末尾と `reset` からしか呼ばれず、候補ウィンドウのクリック確定（`checkAndCommit` → `updatePreedit`）では呼ばれない。選び直し中はガイドが出ないので観測できる不整合は見つかっていない
- **ガイドのテストの穴**（16-RESEARCH A3/A5、16-REVIEW IN-04）: 期限直前の競合の再現テストが無い（IN-01 の組み直しで吸収）。sd-event 以外のイベントループのバックエンドは未確認。GUIDE-05 の1打鍵往復 E2E は中央値だけ assert し、最大値は記録だけ
- **スラッシュ区切りの小項目**（15-REVIEW IN-01〜04）: `capi.rs` の `is_romaji_char`／D-158 の doc が `/` の例外を書いていない。`convert_and_stage`／`process_key` の doc が D-221/D-221a を説明していない。登録中の Ctrl-J と `TCP/` Enter・登録中の保留 `/` の BackSpace・FocusOut 後の状態がテストで未固定。緩い assert（preedit 無信号を許容、`c` の期待値定数なし）

**v1.4 から:**

- **ゐ/ゑ の読みで学習した語**: v1.3 までに ゐ/ゑ を含む読みで学習・登録した語は `wi`/`we` では完全一致で届かない（`yi`/`wyi`/`wye` で届く）。移行は読みキーを書き換えない。README（日英）に記載済み
- **逆表の向き**（13-REVIEW IN-01）: Phase 14 で「意図どおり」として閉じた（D-217）。非対称の残り（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ` が無い等）はマスター辞書の再生成と同時の ROMA-F2 として持ち越し
- **ローマ字テストの写し**（14-REVIEW IN-01/IN-02）: `kana_of` と `xyi`/`lyi`/`vyi` は Phase 14 で解消。`fuzzy.rs` のテストのローカル `convert` が `RomajiConverter` の手順をまだ写している。`romaji_to_kana` は `pub`（クレート内だけなら `pub(crate)` で足りる）
- **MRU 移行**（12-REVIEW IN-01/IN-05）: `StoredEntry` が厳格すぎる行は移行されず、あとで1回選ぶと静かに順位を失う。D-199（移行は何も出さない）のログ確認が弱い
- **小項目**（12-REVIEW IN-02〜04）: `sekka-dict-tool.rs` の import と型表記の不統一、古いコメント、LEARN-03 の E2E が「そのまま確定」の経路を踏んでいない（単体テストで固定済み）

**v1.3 から:**

- **Alt と Meta/Hyper**（11-REVIEW WR-01）: Meta/Hyper 修飾が modifiers に入らず alt_only 判定に見えないため、Alt+Hyper+d が Alt+d として消費される。D-158 と同形の既存の限界
- **keysym 選択の単体テスト**（11-REVIEW WR-02）: `rawKey`／正規化後の keysym の選び方に C++ 単体テストが無く、E2E が唯一の回帰ガード
- **Alt 付きトリガー**: トリガーキー判定が Alt の keysym 置換より先に走るので、Alt 付きトリガー（例 Alt+j）を設定すると Alt 素通しより優先される。D-111 どおりの意図だが組み合わせは未テスト
- **小項目**: 10-REVIEW info 3件（`updateRegistrationPanel` の重複、Esc/Ctrl-G 分岐の防御アサート、未使用の cursor-pos 分岐）、11-REVIEW IN-01〜03（コメント重複、`would_forward_outside_registration` の名称/doc、テストコメントの決定 ID 誤記）
- **covered_digest の運用（再発）**: Phase 10 の covered_files に後続の Phase 11 が触るソースが入り stale。v1.0〜v1.3 の全 close が override_closeout になった

**v1.2 から:**

- **選び直し中の BackSpace 分岐**（09-REVIEW WR-01）: `handle_selecting_key` が `backspace()` の戻り値を無視し `debug_assert!` のみに依存（現状の不変条件下では実害なし）
- **重複**: E2E ヘルパー（08-REVIEW WR-03、09-REVIEW IN-01）、`backspace()` の選び直しウインドウを閉じる3行（09-REVIEW IN-02）。候補選択ループの境界が緩い（08-REVIEW IN-01）
- **実機確認の範囲**: COMMIT-04 は Alacritty（`cat`）と gedit のみ。raw mode の TUI（nano 等）は未記録。waylandim 経路の自動 E2E（COMMIT-F1、ヘッドレス Wayland コンポジタ）は未着手
- **文言のずれ**: v1.2 ROADMAP の Phase 9 成功基準2・4 は無条件のまま。`09-VERIFICATION.md` 本文の Status 行が human_needed のまま（frontmatter は passed）
- **Tooling**: phase ブランチの運用と worktree 分離（origin 名の remote が無い。todo `restore-worktree-isolation-despite-missing-origin-remote`）。`gsd-tools query verification status` が VERIFICATION.md があっても `missing` を返す

**v1.1 から:**

- **CR-01 ガードの TOCTOU**（06-REVIEW WR-01）: `walkDictionaryCandidates` の `access(W_OK)` と読み込みの間に隙がある。v1.0 由来だが、探索化で露出面が候補全体へ広がった
- **CI に E2E が無い**: GitHub Actions（ルート／fcitx5-sekka／libsekka の `ci.yml`）に pytest e2e ジョブが無い。3層ゲートは `test_command` でのみ走り、公開ミラー側の PR では探索挙動の回帰を検出できない
- **E2E ハーネスの小項目**: `e2e/conftest.py` `_write_sekka_conf` が `user_dict_db` を検証なしに `mkdir(parents=True)`（07-REVIEW WR-02）ほか Info 級数件
- **covered_digest の運用**: 後続フェーズが触るファイルを `covered_files` に入れると先行フェーズが必ず stale になる。v1.0・v1.1 とも override_closeout になった

**v1.0 から:**


- **文書ドリフト**: `specs/001-fcitx5-sekka-impl/data-model.md:135` のヘッダ長が `40バイト固定` のまま（実装は `HEADER_LEN = 48`）。SymSpellハッシュ表・ポスティング配列の節が未追記。`tasks.md:124`（T042）に削除済みC ABIセッター2本の名前が残る
- **D-97 Deferred**: SymSpell層に件数上限がなく `かんじ` 等で候補が564〜602件に膨張する。遅延予算には余裕があるが選び直しの打鍵数に効くUX判断
- **検証カバレッジ**: Nyquist VALIDATION.md が 01.1/01.2/01.3/03.1/04 で `draft` のまま（03 は未作成）。SECURITY.md は 01.4/02/02.1/03.1/05 の5フェーズのみ
- **回帰テストの穴**: `fcitx5-sekka/test/candidate_list_test.cpp:67-97` がコールバック中の候補リスト破棄/差し替えを通していない（3レビュー連続で持ち越し。ASan/UBSan下のテスト追加が推奨）
- **UAT honesty caveat**: 候補ウィンドウのページング（>10候補）は mini-dict が7候補しか出さないため未観測。辞書エラー通知の実デスクトップ描画は `Notify` 引数のreplayで確認したもので、fcitx5自身が実セッションバスへ発報するところは未観測
- **`phase.complete` の二相要件誤書き戻し**: 4回再発、恒久対策なし（上記 Key Decisions 参照）
- **v2 要件**: `DICT-V2-01` / `DICT-V2-02`（Wikipedia日本語コーパス・IPADICからの語彙抽出、旧FR-016）。辞書を拡大する場合はメモリ上限の議論を改めて立てる（D-120）

## Requirements

### Validated

- ✓ FR-001〜FR-016（`specs/001-fcitx5-sekka-impl/spec.md`） — 全52タスク（T001〜T052）が実装済み（commit `be547c1` 初期実装、`44167f2` fmt、`6c714f3` 辞書二重解放/Ctrl+J不具合修正、2026-09-19）。onboarding 時点で未確認としていた3つのスタブはすべて決着した: `sekka_context_save_dictionaries()` は Phase 4 で実効化（`sekka_dictionary_save` を新設し `SekkaEngine::save()` から呼ぶ）、`sekka_context_set_trigger_key()` と `sekka_context_set_fuzzy_threshold()` は Phase 5 で**削除**された（D-110: トリガー判定は C++ の `Key::checkKeyList` へ移り libsekka 側は引数なしの `sekka_context_trigger()` を公開する。D-112: あいまい検索閾値は設定面から落とし `FuzzySearchConfig::default()` の 0.94 固定）。
- ✓ 実機（隔離fcitx5環境）でのコア変換フロー（ローマ字→かな漢字変換、候補選択・確定） — FR-001/FR-002/FR-003/FR-014、Phase 2 — v1.0
- ✓ 辞書読み込み・あいまい検索・エラー通知 — FR-005/FR-010/FR-011/FR-015/FR-016、Phase 3（FR-009 は Phase 5 で第二相が完結） — v1.0
- ✓ ユーザー辞書の学習・永続化 — FR-012/FR-013、Phase 4 — v1.0
- ✓ fcitx5統合・設定機能 — FR-004/FR-006/FR-007/FR-008、Phase 5 — v1.0
- ✓ マスター辞書を StandardPaths（PkgData）の探索で見つける。`DictionaryPath` の明示指定は最優先（旧既定値は探索へ読み替え） — PATH-01〜07、Phase 6 — v1.1
- ✓ ユーザー辞書の既定パスを `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db` へ揃える — USER-01〜03、Phase 6 — v1.1
- ✓ 新 `StandardPaths` API へ移行し、fcitx5 の下限を 5.1.13 にする — BUILD-01/02、Phase 6 — v1.1
- ✓ 新しいパス解決を隔離 fcitx5 の E2E で固定する（`XDG_DATA_DIRS` の一時 prefix での探索、`XDG_DATA_HOME` へのユーザー辞書作成と学習の永続化）。3層テストゲートは変更後も全通過 — TEST-01〜03、Phase 7 — v1.1
- ✓ README（日英）と spec 文書に、辞書の探索順・明示指定による上書き・0444 の条件を書く — DOC-01、Phase 7 — v1.1

- ✓ 学習したあいまい候補が、完全一致の読みの候補を追い越さない。完全一致の中では学習した候補が上 — RANK-01/02、Phase 8 — v1.2
- ✓ 未変換のローマ字の直後の記号キーで入力が消えない。確定と同時の Enter・Esc・Tab・矢印・Ctrl 系で確定文字列とキーの効果の両方が届く — COMMIT-01/02、Phase 9 — v1.2（Alacritty 上の Claude Code チャット入力欄は例外として todo へ）
- ✓ 候補ウインドウ表示中の BackSpace がアプリへ漏れない（元のローマ字に戻して1文字削る） — COMMIT-03、Phase 9 — v1.2
- ✓ 上記を Wayland（Hyprland）上で実デスクトップの設定を書き換えずに目視確認 — COMMIT-04、Phase 9 — v1.2（Alacritty の `cat` と gedit で確認）

- ✓ 変換中に Ctrl-R で IME 内の登録モードに入り、読みに対する単語を Sekka の変換で組み立てて登録できる（段数に制限の無い再帰登録、取消・空の Enter・フォーカス喪失・明示リセットの後始末を含む） — REG-01〜05・REG-10、Phase 10 — v1.3（gedit と Alacritty で見た目を目視確認、`10-D170-UAT.md`）
- ✓ 登録した語が以後の変換（完全一致・あいまい一致）で候補に出て、重複を作らず、fcitx5 の再起動後も残る — REG-06〜09、Phase 10 — v1.3

- ✓ Sekka が有効な間、`Alt+印字キー` が Alt を外した文字としてアプリへ届く。preedit にローマ字・確定表示・候補が残っていれば、それを確定した末尾に連結する。設定項目は無い — ALT-01/02、Phase 11 — v1.3
- ✓ `Alt+Shift+キー` は Shift を効かせた文字にし、`Alt+非印字キー` と Ctrl/Super が重なった Alt は今までどおり（確定して Alt 付きで転送、空なら未消費） — ALT-03、Phase 11 — v1.3
- ✓ 単語登録と Alt 素通しの主要な流れを隔離 fcitx5 の E2E で固定し、Wayland（Hyprland）上の Alacritty（nvim）と gedit で目視確認 — TEST-04/05、Phase 11 — v1.3（`11-D189-UAT.md` V1〜V6 PASS）

- ✓ 候補を確定すると回数ではなく「最後に選んだ」で順位が決まる（完全一致の段が常にあいまい一致の段より上、各段の中は最後に選んだ語が先頭。第1候補のままの確定も記録） — LEARN-01〜03、Phase 12 — v1.4
- ✓ 単語登録（Ctrl-R）を通常の確定と同じ `record_selection` に統合（`record_registration` は削除） — LEARN-04、Phase 12 — v1.4
- ✓ v1.3 以前のユーザー辞書を各読みの順位を保って `open` の中で一度だけ移行し、`sekka-dict-tool dump` は辞書を書き換えない。ダウングレード非対応と更新の注意を README と仕様文書に書く — LEARN-05〜08、Phase 12 — v1.4
- ✓ MRU 学習の主要な流れを隔離 fcitx5 の E2E とユニットテストで固定し、隔離 fcitx5 の gedit で目視確認 — TEST-05、Phase 12 — v1.4（`12-UAT.md` M1〜M6 PASS）
- ✓ 本家 kiyoka/sekka の非 AZIK 表にある -ye 拗音・v 行（「う゛」2文字、カタカナ候補は「ヴ」に合成）・w 系・-yi 系・`thu`/`dhu`・`l` 小書きの46規則を補い、本家と他 IME で割れる規則は他3 IME に寄せた（`wi`/`we`→うぃ/うぇ、ゐ/ゑ は `yi`/`wyi`/`wye`）。既存151規則の出力は `wi`/`we` 以外不変 — ROMA-01〜06・TEST-06、Phase 13 — v1.4
- ✓ 逆表の ゐ→wi／ゑ→we を意図どおり（あいまい層で v1.3 以前の ゐ/ゑ 読みの語を拾う受け皿）として閉じ、`yuwe`／`awi`／`wido` の到達を公開 API の統合テストで固定。本番の `romaji_to_kana` を `romaji.rs` の自由関数にして `conversion.rs` のテストの写し `kana_of` を削除。`xyi`/`lyi`→ぃ、`vyi`→う゛ぃ の3規則を足し（200本）、`fyi`/`cyi`/`qyi` は現状を固定 — ROMA-07〜09、Phase 14 — v1.5
- ✓ ローマ字バッファがあるときの `/` で左を変換せずに確定して `/` を保留し、Ctrl-J なら `/` を外して後ろだけを変換、それ以外のキーなら `/` を文字として確定する（案 B）。保留中の `/` の直後の `/` は前の `/` を文字にして新しく保留し、バッファが空の `/` は従来どおり。BackSpace は `/` ごと元のローマ字へ戻る。打鍵数は本家と同じ（`Linux/Nihongo` C-j 14打、`and/or/Z/c/` 11打）— SLASH-01〜05・TEST-07、Phase 15 — v1.5
- ✓ 最後の Ctrl-J から30秒の間、ローマ字バッファの第1候補を auxUp に `[日本語]` の形で出し、打つたびに更新する。Ctrl-G・フォーカス喪失・IM 切替・30秒で止まり、Ctrl-J のたびに30秒に戻る。第1候補の表示中・選び直し中・単語登録中は出さず、`/` の保留中は後ろのローマ字だけについて出す。打鍵ごとの遅れはフル辞書で中央値 1〜2ms 台 — GUIDE-01〜05・TEST-08、Phase 16 — v1.5（`16-UAT.md` M1〜M8 PASS）

### Active

（v1.5 の要件はすべて Validated。次のマイルストーンで定める）

### Out of Scope

- 辞書エディタ/管理GUI — spec.mdで明示的にスコープ外
- fcitx5以外の入力フレームワーク対応（ibus等） — spec.mdで明示的にスコープ外
- Wikipedia日本語コーパス・IPADICからの語彙抽出（FR-016の本格実装） — 初期リリースはSKK-JISYO.L変換を優先、将来フェーズに繰越（v2）
- ユーザー辞書の暗号化 — CONCERNS.md記載の将来検討事項。現行スコープ外
- 辞書サイズ上限・ストリーミング検索・トライ最適化 — CONCERNS.mdのスケーリング課題。現行スコープ外
- 大規模な新機能追加全般 — v1.0 の方針（既存実装の検証と不具合修正に専念。例外は操作モデルの本家Sekka準拠化 Phase 1.1）。v1.1 は可搬性修正、v1.2 は不具合修正に限った。v1.3 は単語登録と Alt 素通しの2機能だけを加えた。v1.4 は学習の MRU 化とローマ字規則の補完に限った。v1.5 は `/` 区切りとリアルタイムガイドの2機能とローマ字の負債整理に限った。新機能は milestone ごとに明示して入れる
- Nix パッケージ（flake の packages / derivation）の作成 — v1.1 はアプリ側の可搬性修正に限る（ユーザー指定、2026-09-26）
- 旧 `StandardPath` との両対応 — fcitx5 の下限を 5.1.13 に上げたので不要（v1.1）
- CR-01 ガードの緩和（ユーザー書き込み可能な辞書の許可） — mmap 中の書き換えで fcitx5 ごと SIGBUS で落ちる（v1.1）
- 登録語の削除（IME 内・外部ツールとも） — 本家にも削除操作は無い。v1.3 は登録のみ（ユーザー指定、2026-09-27）
- 外部ツールでの単語登録・「直前の確定をまとめて登録」 — v1.3 の登録 UI は IME 内の登録モードに絞った。登録を思い立つのは変換中で、読みがまだ preedit にあるため（2026-09-27 のユーザー判断）
- Alt 素通しの設定トグル — モードを一つ増やすことになり、Sekka のモードレス設計に反する（v1.3、ユーザー判断）
- リアルタイムガイドの設定トグル（本家の `sekka-realtime-guide-running-seconds 0` 相当） — モードを一つ増やすことになる（v1.5、ユーザー判断、2026-10-03）
- リアルタイムガイドの「最後に変換した行から2行離れたら止める」条件 — IME からアプリの行番号が見えない。Enter 回数での代替も状態を増やすので入れず、30秒・Ctrl-G・フォーカス喪失で止める（v1.5、ユーザー判断、2026-10-03）
- 入力中常時のガイド表示 — 英文を打つ間も `[あんd]` のようなガイドが出続ける。本家どおり変換後30秒に限る（v1.5、ユーザー判断、2026-10-03）
- `/` を常に区切りにし文字の `/` を2回打たせる案（案 C）・確定済みの `/` を surrounding text で後から消す案（案 D） — C は `/` を含む文字列で本家より打鍵が増え、D は端末で surrounding text が効かず環境で挙動が割れる（v1.5、案 B を採用、2026-10-03）
- fcitx5 本体・Hyprland・端末エミュレータ（Alacritty 等）側の修正 — 本プロジェクトの管理外。必要なら upstream 報告に留める（v1.2。確定文字列消失の原因は Alacritty 側の反映競合だった、D-155）

## Context

- **メタリポジトリ構成**: `libsekka/`（Rust 2021、C ABI公開、将来独立リポジトリ化）＋`fcitx5-sekka/`（C++20、fcitx5フロントエンド、将来fcitx5 organizationへ移管）。speckit管理はメタリポジトリに一元化。
- **開発環境**: Nix flakes（`flake.nix`、`.envrc`/direnv）でRust（Fenix）・CMake・GCC・pkg-config・gtestを提供。手動セットアップの場合はcargo/cargo-c/cbindgen/CMake 3.13+/C++20対応コンパイラ（GCC 10+/Clang 10+）が必要。
- **検証環境の制約（重要）**: ユーザーのデスクトップはHyprland（Wayland）＋home-manager管理のfcitx5（skk使用）が常駐しており、`~/.config/fcitx5/profile`と`config`はNix storeへの読み取り専用symlink。`dbus-run-session`はDBusのサービス自動起動（activation）により実デスクトップのHOME/WAYLAND_DISPLAYを引き継いだ別のfcitx5を起動し、実環境の`~/.config/fcitx5/conf`を書き換えてしまう実績があるため**使用禁止**。実機検証は、自前のdbus-daemon（servicedirなし、ソケットはunix:abstract）＋専用HOME/XDG_*/XDG_RUNTIME_DIR＋DISPLAY/WAYLAND_DISPLAYをunsetした隔離環境で`fcitx5 --disable=wayland,waylandim,xcb,xim,...`を起動し、DBusの`InputContext1`をjeepneyから操作する手順で行う（`ProcessKeyEvent`後のシグナルは`conn.filter`で受信する必要あり）。
- **テスト三層構成**: `cargo test`（libsekka Rustユニット/統合）、`c_tests/`（C ABI境界テスト — CONCERNS.mdによれば現状未実装）、GoogleTest（`fcitx5-sekka/build/`で`ctest`、`ENABLE_TEST=ON`時）。
- **既知の技術的懸念**（詳細は`.planning/codebase/CONCERNS.md`）: ユーザー辞書保存API・トリガーキー設定API・あいまい検索閾値設定APIが未実装スタブ。候補選択がO(N)ループ実装。辞書ロードエラーの詳細（no-entry vs backend-error）が区別されず伝達されない。候補数に上限がない。C ABI統合テストとモジュール間結合テストが欠如。
- **確定と BackSpace**（v1.2 以降）: 確定と同時に押した印字できるキーは確定文字列に連結して転送しない（D-158）。非印字キー（Enter/Esc/Tab/矢印/Ctrl 系）は commit_string の後に転送する（D-162、アプリ側の反映競合に依存する）。変換後の BackSpace は `LastCommit.raw_romaji` から元のローマ字に戻して1文字削り、確定・転送・学習をしない（D-160 / D-161）。
- **実機（Wayland）確認の手順**（v1.2）: 隔離 fcitx5 を実 Hyprland にだけ繋ぎ、実 fcitx5 は `systemctl --user stop/start` で一時停止する（`milestones/v1.2-phases/09-backspace/uat/README.md`）。既存の隔離 E2E は Wayland を無効化しているため waylandim 経路は通らない。
- **単語登録**（v1.3 以降）: 変換中（確定表示・候補ウインドウ中）の Ctrl-R で登録モード。読みは client preedit、組み立て中の単語は panel（auxUp）に出る（D-170）。登録中の内側の確定はアプリへ出ず単語欄に足され、Enter で登録してアプリへ確定する。登録は v1.4 から通常の確定と同じ `Dictionary::record_selection`（D-194、通し番号を進めてその読みの先頭にする）の直後に明示 `save()` する（v1.3 の `record_registration`「最大頻度＋1」は削除）。
- **学習**（v1.4 以降）: ユーザー辞書の値は `last_selected`（辞書全体で単調増加する通し番号）。並びは段（完全一致 > あいまい一致）→ 各段の中で `last_selected` の大きい順。v1.3 以前の `frequency` 形式は `open` の中で一度だけ移行する（D-190〜D-204）。`sekka-dict-tool dump` は辞書を書き換えずに3列で出す。
- **ローマ字規則**（v1.4 以降）: `build_romaji_rules` は200本（Phase 14 で `xyi`/`lyi`→ぃ、`vyi`→う゛ぃ を足した、D-213）。本家の非 AZIK 表に合わせ、割れる規則は ddskk・libskk・Mozc の多数派に寄せる（D-205〜D-212）。逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we は意図どおり（D-217）、欠落側は未更新（ROMA-F2）。
- **`/` 区切り**（v1.5 以降）: ローマ字バッファがあるときの `/` は `capi.rs` の `dispatch_input` で左を変換せずに確定し、`/` をバッファ先頭に保留する（D-220、D-158 の「記号はバッファに入れない」の唯一の例外）。Ctrl-J は `convert_and_stage` が先頭の `/` を外して後ろだけを変換し（D-221/D-221a/D-222）、それ以外のキーは `/` を文字として確定する。BackSpace は保留中の `/` ごと元のローマ字の扱いに乗る（D-160）。
- **リアルタイムガイド**（v1.5 以降）: 窓の期限は top-level `SekkaContext` の `guide_deadline`（Ctrl-J で30秒に延長、時計は `now: Instant` の引数で差し替え）。第1候補は Ctrl-J と同じ `build_candidate_list_for` で非破壊に引き、C ABI は `sekka_context_get_guide` / `sekka_context_guide_remaining_ms`。C++ は auxUp に `[第1候補]` を出し、1回きりのタイマー `syncGuideTimer` を期限に合わせる（早く鳴れば残りで組み直す）。Ctrl-G（状態を問わず、Ctrl あり・Alt/Super なし）・フォーカス喪失・IM 切替・明示リセットで窓を閉じ、Esc・`q` では閉じない。
- **Alt 素通し**（v1.3 以降）: Alt だけが付いた印字キー（0x20〜0x7E）は Alt を外した文字を確定して転送しない。Alt+非印字キーと Ctrl/Super が重なった Alt は従来どおり。代償として Sekka 有効中は Alt を Meta として使えない（readline の `M-b` 等）。
- **辞書パス**（v1.1 以降）: マスター辞書は `DictionaryPath` 明示指定、空なら `StandardPaths` の PkgData 探索（`$XDG_DATA_HOME` → `$XDG_DATA_DIRS` → fcitx5 のインストール先、各 `fcitx5/sekka/master-dict.db`、書き込み可能なものは拒否）。ユーザー辞書は既定 `$XDG_DATA_HOME/fcitx5/sekka/user-dict.db`（未設定なら `~/.local/share/...` で v1.0 と同じ）。設定 `~/.config/fcitx5/conf/sekka.conf`。

## Constraints

- **Tech stack**: Rust 2021 edition（libsekka）／C++20（fcitx5-sekka、fcitx5-cskkの実装パターンに準拠） — plan.md技術コンテキストで確定済み
- **Performance**: ローカル変換遅延1ms以下、FFIオーバーヘッド5ms以下、Ctrl-J押下〜候補表示のE2E遅延100ms以下（SC-001）、fcitx5全体の起動を遅延させない起動時間（SC-006）
  - **RSS上限制約について（D-120）**: 旧版はこの節にRSSの上限値を数値で明記していたが、Phase 3の実機実測（`03-04-SUMMARY.md`: 合計 28,628kB / file-backed 12,924kB / anonymous 15,704kB）で合計値が当初の上限値を超過し、file-backed分（21MBのマスター辞書のmmapページ、メモリ圧迫時にOSが回収可能）を数えるかどうかで結論が反転する状態だった。Phase 5のD-120で**解釈を確定するのではなく制約自体を取り下げる**判断をした。D-87の「測って記録に止める。合否にはしない」という扱いを恒久化し、計測は`e2e/test_full_dict_latency.py`の`_rss_breakdown`と`e2e/test_startup_timing.py`の記録専用テストで続ける。将来v2で辞書を拡大する場合（`DICT-V2-01`／`DICT-V2-02`）はメモリ上限の議論を改めて立てる。この文は「制約が守られている」とも「守られていない」とも主張しない。測った値と、合否に使わないという決定を書くだけである
- **No network**: libsekkaの変換処理はすべてローカルで完結し、外部サーバーへの通信を行わない（FR-010、MUST NOT）
- **Compatibility**: 既存Sekkaユーザーとのローマ字かな変換規則・KVS辞書形式との互換性を維持する（FR-005, FR-014）
- **Language policy**: ドキュメント・コメント・コミットメッセージはすべて日本語（憲章準拠、plan.md品質ゲート）
- **Platform**: Linux（X11／Wayland）、fcitx5 5.1.13+（v1.1 で StandardPaths API のため 5.1.12 から引き上げ。5.1.12 は `FCITX_ADDON_FACTORY_V2` のため、`09308fd`）
- **Verification safety**: 実機検証は必ず隔離dbus-daemon環境で実施し、ユーザーの実デスクトップfcitx5設定を書き換えない（上記Context参照）

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| 辞書KVSバックエンドにsledを採用 | 組み込み・純Rust・BTreeベースで前方一致検索に適する（rocksdb/独自形式/SQLiteを比較検討の上で選定） | ⚠️ Phase 02.1で**マスター辞書のみ撤回**。sledは存在しないパスに空DBを黙って作り、読み取り専用ディレクトリでは開けないため、`/usr/share/fcitx5/sekka/` への配布と原理的に両立しなかった（D-61）。ユーザー辞書はsledのまま |
| あいまい検索にstrsim（Jaro-Winkler）を採用 | Rustエコシステムで広く使われる文字列類似度ライブラリ、タイプミス検出に有効 | ◆ Phase 02.1で比較対象を**かな同士からローマ字同士へ**作り直し（閾値0.8→0.94、長さ差足切り min/max≥0.70）。実機検証はPhase 3 |
| C ABI公開にcbindgen + cargo-cを採用 | libcskkと同一ツールチェーン、実績あるFFI設計パターン（不透明ポインタ、`sekka_`プレフィックス、`catch_unwind`） | ✓ v1.0 完了。C ABI境界（ctest 21件）と隔離fcitx5のE2Eを通った。副次的に `cbindgen.toml` の生成ヘッダが単体ではコンパイルできない問題をPhase 01.2で検出・記録 |
| C++20採用（fcitx5-cskkはC++17） | ユーザー指定。fcitx5コアはC++17対応だがC++20と後方互換 | ✓ v1.0 完了。fcitx5 5.0.0+ と共存し、ビルド・ctest・実Waylandの目視UATすべて通過 |
| 本milestoneでは新規機能を追加せず、既存実装の実機検証と不具合修正に専念する | ユーザー指定の方針。tasks.mdは全52タスク完了マーク済みだが、実機（隔離fcitx5環境）での動作は未検証 | ✓ v1.0 完了。新規機能の追加はゼロ。例外として「検証フェーズの前に仕様を固める」ための挿入フェーズを5本立てた（1.1 操作モデル / 1.2 選び直しの再設計 / 1.3 句読点・ASCII記号 / 2.1 あいまい検索と辞書フォーマット / 3.1 SymSpell第2層） |
| 例外として操作モデルを本家Sekka（kiyoka/sekka）準拠に変更する（Phase 1.1） | Phase 2の議論（2026-09-19）で、spec.mdの操作仕様（候補ウィンドウ＋Enter確定、Space/n・x/p・Esc）が本家（Ctrl-J即確定・再Ctrl-Jで選び直し）と乖離していると判明。ユーザー判断で本家準拠を採用。spec.mdの改訂もPhase 1.1に含む | ✓ Phase 1.1 完了、ただし実現方式はPhase 1.2で差し替え。「Ctrl-Jで即コミット→確定済み文字列をアプリから取り返す」当初案はSurroundingText非対応アプリとフォーカス移動で成立しないことが実機UATで判明し（G-01.1-4）、「第1候補をpreeditへ置く遅延コミット」（D-08改）へ再設計した |
| 記号の第1候補は辞書の格納順のままにし、先頭化は学習に任せる（D-25、Phase 01.3） | 本家が読む`SKK-JISYO.L`の該当行が`. /．/・/。/…/`の順で、本家も確定前は`。`が先頭ではない。候補生成側に句読点の特例を作らない | ✓ Phase 01.3 完了。打鍵列は実測で 8 / 13 / 11 打鍵（`01.3-CONTEXT.md` D-25） |
| 学習の記録点を確定の唯一の出口`SekkaContext::flush_last_commit`一箇所に置く（D-34 / D-37、Phase 01.4） | 記録点が複数あると分岐ごとに漏れる。遅延コミット（D-08改）で確定の出口がすでに1本化されていたため、そこに相乗りできた | ✓ Phase 01.4 完了。`cargo test --lib` 214/214、隔離fcitx5の実機UATもpass |
| 記録の失敗はコミットをブロックしない（D-35） | IMEの確定が辞書書き込みの失敗（読み取り専用FS・sledエラー）で止まるのは許容できない。戻り値は`let _ =`で明示的に捨てる | ✓ Phase 01.4 完了。0件・複数・記録失敗の3ケースを回帰テストで固定 |
| FR-012 は Phase 01.4（記録の配線）と Phase 4（永続化の検証）にまたがる二相要件として扱う | 配線だけでは`sekka_context_save_dictionaries()`が未実装スタブ（D-42）のため、プロセス終了で学習が消える。配線完了をもってFR-012完了とすると実態を偽る | ⚠️ Phase 4 完了をもって Complete が正になった。ただし自動化（`phase.complete` / `requirements.mark-complete`）がこの行を含む二相要件（FR-005/FR-009/FR-011/FR-012/FR-015）をCompleteへ誤って書き戻す事象が計**4回**再発しており（2026-09-22〜09-26、`REQUIREMENTS.md`再発記録）、**恒久的な防御は無い**。唯一有効な策は `04-REQUIREMENTS-GUARD.md` の手運用（実行前に退避 → 実行後に diff → 差し戻し）で、v2へ持ち越す |
| あいまい検索を本家Sekka準拠の**ローマ字同士**のJaro-Winklerへ作り直す（D-57、Phase 02.1） | かな同士の比較では `Nihogno` が「にほgの」という別物になり、意図した「日本語」に戻れなかった（実測）。本家 `sekka-jarowinkler.el` は閾値0.94・2/3/4文字プレフィックス索引・長さ差足切りでローマ字同士を比較している | ✓ Phase 02.1 完了。本家テストベクタ（JW 3件・かな→ヘボン 5件）が `cargo test` で完全一致。実機での候補件数はPhase 3で検証 |
| マスター辞書を**書き込み権限を要求しない不変フォーマット**（単一ファイル・mmap・二分探索・ローマ字索引同梱）にする（D-61、Phase 02.1） | root所有・読み取り専用の `/usr/share/fcitx5/sekka/` に置けることが配布の前提。sledでは開けない。索引をビルド時に焼き込めばCtrl-Jごとの辞書全走査も消える（D-59） | ✓ Phase 02.1 完了。フル辞書175,789キー→21.7MBの単一ファイル、ローマ字索引133,292件。ユーザー辞書はsledのまま |
| 辞書生成をCMakeビルドに統合し、SKK-JISYO.Lは固定コミット＋SHA256で取得する（D-62 / D-63、Phase 02.1） | FR-015の実体が無く、62MBの `master-dict.db` は手動の `nkf` ＋ `sekka-dict-tool` で作られたgit管理外の成果物だった | ✓ Phase 02.1 完了。既定OFF（`SEKKA_BUILD_DICT`）でビルドの重さは不変、オフライン逃げ道（`SEKKA_SKKJISYO_SOURCE`）つき |
| 辞書ロード失敗を「存在しない／開けない／壊れている」の3種別でC ABIへ上げる（D-64、Phase 02.1） | sledが存在しないパスに空DBを黙って作る挙動は、辞書が無いことを利用者にもログにも伝えないまま変換だけが効かない状態を作る | ✓ Phase 02.1 完了。`SekkaDictError` 3値と `openDictionaries` の3分けログ、GTest 3件。ユーザーへの提示（notifications）はPhase 5（D-65） |
| マスター辞書のパスが実行ユーザーから書き込み可能なら読み込みを拒否する（`02.1-REVIEW` CR-01、Phase 02.1） | mmap中にファイルを切り詰め・書き換えられるとSIGBUSでfcitx5デーモン全体が落ち、`catch_unwind` では捕捉できない。`dictionaryPath` は設定UIから任意のパスに変えられる | ✓ Phase 02.1 のコードレビュー修正で対処（`sekka.cpp` の `access(W_OK)` チェック）。ただしこれだけでは `sekka-dict-tool` が0644で生成する辞書が自分でロード拒否され、pytest E2Eが31/66 failした。生成側を0444にし（`c9bfcda`）、installのPERMISSIONSも読み取り専用に固定して解消 |
| §ConstraintsのRSS上限制約（旧版は数値を明記していた）を取り下げる（D-120、Phase 5） | Phase 3実測（合計28,628kB/file-backed 12,924kB/anonymous 15,704kB）が合計値では超過し、file-backedを数えるかどうかで結論が反転する状態だった（`.planning/todos/pending/rss-20mb-constraint-interpretation-for-full-dictionary.md`）。解釈を確定するより、D-87の「測って記録に止める」を恒久化する方を選んだ | ✓ Phase 5 / D-120 で取り下げ。`_rss_breakdown`（記録専用）はそのまま残り、`e2e/test_startup_timing.py`でも測って記録する |
| トリガーキー判定を C++（fcitx5-sekka）側へ移し、libsekka は引数なしの `sekka_context_trigger()` だけを公開する（D-110、Phase 5） | キー判定は fcitx5 の責務（`Key::checkKeyList` と `Option<KeyList>` 設定）、状態遷移は libsekka の責務、という境界を C ABI の形で表現する。`set_trigger_key` スタブに keysym を渡す旧設計では、設定の解釈が2箇所に分かれる | ✓ Phase 5 で実装。旧スタブ2本を削除。副作用として `Key::checkKeyList` が**既定の Control+j すら一致していなかった**ことが判明（fcitx5 はフロントエンドのキーを正規化済みで渡すが config 由来キーは ini の字面のまま）。両辺 `.normalize()` で解消 |
| あいまい検索閾値を設定面から落とし `FuzzySearchConfig::default()` の 0.94 固定にする（D-112、Phase 5） | 本家 Sekka 準拠の 0.94（Phase 02.1 で確定）から動かす根拠が無く、0〜100 の整数を 0.x へ丸める唯一の数値変換を設定経路に残す理由も無い | ✓ Phase 5 で `SekkaConfig` から削除。`libsekka/src/fuzzy.rs` の `threshold` フィールド自体は残る |
| 辞書ロード失敗を notifications アドオンへの**任意**依存で提示する（D-105、Phase 5） | FR-009 は Phase 02.1（3種別の検知）/ Phase 3（検知の実機検証）/ Phase 5（提示）の三相要件。検知だけでは `FCITX_WARN` のログに埋もれ、ユーザーは辞書が読めていないことに気づけない。必須依存にすると notifications を無効にした環境で sekka 自体がロードされなくなる | ✓ Phase 5 で実装。文面はパスと失敗種別のみ（ユーザーの入力履歴を含めない）。コードレビューで dedup の regression（CR-01: 単一共有キーをマスター/ユーザー両辞書で共有していたため片方の成功が他方の抑制を消す）を検出し、ドメイン別キーへ構造分離して解消 |
| 候補ラベルを空文字列にし、番号選択を実装しない（D-115、Phase 5） | 本家 Sekka では選び直し中の数字キーは「表示中の候補で確定して数字を挿入」であり番号選択は存在しない（D-12/D-13、Phase 01.3 D-29）。番号ラベルを出すと、実装されていない操作を UI が示唆することになる | ✓ Phase 5 で実装。ctest と E2E の二重で固定し、実 Wayland の目視でも確認 |
| マスター辞書の候補解決（StandardPaths に触れる）と候補ウォーク（CR-01 書き込み可能判定・D-125 飛ばし）を別関数に分け、候補解決は「locate」と「探索場所の列挙」を別々の例外境界で守る（Phase 6 / G-06-1） | 通知用の表示情報にすぎない探索場所の列挙が失敗しただけで、読める辞書が候補0件に格下げされるのを防ぐ。fcitx5 5.1.16 では到達しない経路だが、ユーザーは UAT で fcitx5 の実装に依存しない防御的修正を選んだ | ✓ Phase 6 完了（06-05）。回帰テストは修正前の意味で CR-01 の理由で赤になることを RED 記録で確認。TOCTOU（06-REVIEW WR-01）は意図的に持ち越し |
| USER-02（`XDG_DATA_HOME` 未設定時に v1.0 と同じパスになること）は E2E にせず GTest 2本で担保する（D-137、Phase 7） | E2E で `XDG_DATA_HOME` を外すと、隔離 HOME の外（実ユーザーのホーム）へ書く経路を開くことになり、D-46(2) の隔離不変条件と衝突する。E2E の環境変数上書きは `XDG_DATA_DIRS` / `XDG_DATA_HOME` の許可リストと `assert_isolation_invariants(env)` の1か所の門番に限った | ✓ Phase 7 完了。`SekkaUserDictPathTest` 2本が ctest で緑。E2E 側の門番は `test_launcher_env_overrides.py` の2本で起動前に落ちることを固定 |
| 候補の比較順を `group_rank` → 段（完全一致 / あいまい一致）→ frequency → tier → score にし、重複マージの頻度は同じ段からだけ畳む（D-144〜D-147、Phase 8。D-96 の「frequency を tier より先に比べる」を置き換えた） | (1) 本家 kiyoka/sekka（`0f73ee9`）は、完全一致とあいまい一致の結果リストを別々に作って `append` で連結するだけ（`emacs/sekka-henkan.el:137`）。学習（`sekka-jisyo-kakutei`、`emacs/sekka-jisyo.el:479-509`）は、確定した語をその読みキー自身の候補リストの先頭へ移すだけ。したがって本家では、学習が完全一致とあいまい一致の境界を跨がない。(2) D-96 は frequency を tier より先に比べていたため、`Moto`→元 を1回学習すると、元（もと ↔ あと の SymSpell、tier 1）が `Ato` の第1候補に跳んだ（RANK-01 の不具合）。段（tier 0 か否か）を frequency の前に挟んで直した。tier 1 と tier 2 は、頻度を比べるときは一つの段として扱う（D-146）。重複マージでも、別の読みの頻度が完全一致の候補を押し上げないようにした（D-147。`Kado`→角 の学習が `Kaku` の完全一致の 角 を押し上げる経路が、full 辞書でも実在した）。(3) 本家より学習を強く効かせ、あいまい一致の段の中でも学習頻度で並べる理由（D-145）: 打ち間違いの綴りに完全一致の候補が無い場合に、前回選んだあいまい候補を第1候補にする現行の挙動を残せるのは、この案だけだった（RANK-F1）。本家どおり読みキーの中だけで動かす案では、`Ato` で 元 は index 348 のまま動かない。(4) 代償: 学習済みの 元 を `Ato` で選ぶ打鍵は 4 → 11 に増える（元 は index 6。辞書由来の完全一致6件の直後、あいまい一致の段の先頭）。ユーザーはこの打鍵列を見たうえで受け入れた | ✓ Phase 8 で実装。`sort_candidates` の単体テスト6本（RANK-01・RANK-02・D-145・D-146を固定）、`merge_candidate` の単体テスト3本と context テスト1本（D-147）、`Moto`→元→`Ato` の context テスト（`a_fuzzy_candidate_learned_under_another_reading_never_outranks_exact_matches`）と E2E（`e2e/test_candidate_ranking.py`）で固定した。3層テストゲート（`cargo test` 330 passed／`ctest` 70 passed／`pytest` 127 collected・126 passed + 1 xfailed）は全て緑で、学習の無い既存テストの期待値は1件も変わっていない（D-150） |
| 変換後の BackSpace を「元のローマ字に戻して1文字削る」の1通りにし（D-160 が D-13 を、D-161 が D-09 の BackSpace の扱いを置き換えた）、確定と同時に押した印字できるキーは確定文字列に連結して転送しない（D-158、Phase 9） | (1) D-155 の実機ログ（2026-09-27、隔離fcitx5 5.1.16・実Hyprland）で、fcitx5 から Wayland コンポジタへの送出順序（commit_string→forward key）自体は確認した全事例で正しかったが、Alacritty が commit_string の反映を終える前に転送キーを処理してしまう非決定的な競合状態が確定文字列消失の原因と判断した（`09-D155-LOG.md` `## 原因`）。(2) BackSpace の扱いを比較: 本家 kiyoka/sekka に BackSpace の割り当ては無く Emacs のバッファで1文字消えるだけ、ddskk の既定は「1文字削って確定」、現行 D-13 は「確定して転送」。選んだ案（元のローマ字に戻して1文字削る）は読みの打ち間違いを3打鍵で直せる（`K a n j o C-j BS i C-j`）、選び直し中も4→3打鍵に揃う。(3) 印字できるキー（D-158）は原因の如何に関係なく確定直後にキーを送らない形を採る決定（D-159）。`+`/`` ` ``/`=` をバッファに溜める本家の入力中の挙動は、C-j の挙動が未定義のまま残り `(` などの記号を救えないため不採用。(4) D-163 は proceed。消失は Alacritty 上の Claude Code のチャット入力欄（TUI）に限定されると実機再確認で判明し、Enter/Esc/Tab/矢印/Ctrl 系の Sekka 側の挙動（D-162）は変えず Phase 9 の外の todo へ切り出した | ✓ Phase 9。`09-D156-UAT.md` の実機記録（Alacritty・gedit 各14項目）で `COMMIT-04 判定: PASS`。COMMIT-01〜03 の実機での成否の根拠はこの実機記録であり、隔離 DBus E2E（`cargo test` 346・`ctest` 70・`pytest` 134 passed + 1 xfailed）の緑はその補助証拠に留める（D-157） |
| 単語登録を、変換状態を丸ごと入れ子にする再帰の登録セッション（`RegistrationSession.inner`）として実装し、登録は「その読みの中の最大頻度＋1」を CAS で書く（D-167〜D-183、Phase 10） | (1) 本家 kiyoka/sekka の登録は候補選択中の Ctrl-R からミニバッファで単語を打つ方式（`emacs/sekka.el:150,668-745`）。IME にはミニバッファが無いので、登録モードの中で Sekka 自身の変換（ローマ字入力・C-j・選び直し）をそのまま使い、内側の確定をアプリへ出さず単語欄に足す形にした（REG-02）。内側の段がまた登録できる再帰にしたのは、単語の一部がまた辞書に無いときに登録を中断させないため（D-171）。(2) 読みは打ったローマ字をかなにしたもの（`LastCommit.reading`）で、候補の辞書見出しではない（D-168）。(3) 表示は、読みをアプリの入力位置（client preedit）、単語をポップアップ（auxUp）に分けた（D-170）。(4) 登録は +1 ではなく最大＋1 にして、別の語を学習済みの読みでも登録語が次の変換の第1候補になるようにした（D-182、REG-07）。(5) フォーカス喪失は全段を捨てて何も出さず（D-180）、明示リセットと IM 切替はいちばん外側の段の読みだけを確定する（D-181） | ✓ Phase 10。`cargo test` 395・`ctest` 75・`pytest` 158 passed + 1 xfailed。実 Hyprland 上の gedit と Alacritty で D-170/D-171 の見た目を目視確認して PASS（`10-D170-UAT.md`）。10-VERIFICATION は 5/5・16/16 決定 |
| Alt＋印字キーは Alt を外した文字を `commitString` で確定する（転送ではなく）。fcitx5 の正規化を避けるため Alt だけが付いたキーは `event.rawKey().sym()` を libsekka に渡す（D-184〜D-188、Phase 11） | (1) Wayland の input-method-v2 では `forwardKey` が仮想キーボード経由で物理的な修飾キーの状態を引き継ぐので（fcitx5 既定の `PreferKeyEvent=true`）、Alt を外す手段はテキストとしての確定しか無い（D-184）。文字にできない Enter・Esc・BS・Tab・矢印などは今までどおり（D-187）。(2) Ctrl/Super が重なった Alt も今までどおり（D-188）。Alt だけを外して Ctrl+d として届けることはできないため。(3) 研究段階では C++ 側は無改修としていたが、libsekka だけを変えた段階で `Alt+d` が `D` になる赤を実測し（fcitx5 の `KeyEvent::key()` が英小文字を大文字に正規化する）、C++ 側で正規化前の keysym を選ぶ変更を加えた | ✓ Phase 11。`cargo test` 408・`ctest` 76・`pytest` 189 passed + 1 xfailed。実 Hyprland 上の Alacritty（nvim の `dd`・`3dd`・`:w`・キーリピート・確定表示中の `Alt+d`）と gedit（登録→再変換）で D-189 の6項目を目視確認して PASS（`11-D189-UAT.md`）。11-VERIFICATION は 5/5。11-REVIEW の WR-01（Hyper/Meta が重なった Alt を Alt+キーと同じに扱う）・WR-02（keysym の選び方に C++ 単体テストが無い）は参考として残す |
| 学習を頻度から MRU（全体で単調増加する通し番号 `last_selected`）へ切り替え、v1.3 以前のユーザー辞書は `open` の中の1回の `sled::Batch` で順位を保って一度だけ移行する。単語登録も同じ記録に統合（D-190〜D-204、Phase 12） | (1) 本家 kiyoka/sekka の学習は確定した語を読みキーの候補リストの先頭へ移すだけ（MRU）で、回数は数えない。頻度では一度多く選んだ語が居座り、最後に選んだ語へ切り替えるのに何度も選び直す必要があった（todo `2026-09-28-switch-learning-to-mru`）。(2) 段（D-144、完全一致を常にあいまい一致より上）は残し、各段の中を MRU で並べる（D-191）。(3) 通し番号は永続カウンタを持たず `open` 時に全エントリの最大値から再構成する（D-190）。(4) 新旧の判別は値の形で行い、移行は旧要素を frequency 昇順でまとめて採番するので各読みの v1.3 の並びが保たれる（R7）。古い `frequency` は残さずダウングレードは非対応（R6 (a)）。`dump` は移行しない読み取り専用の入口で開く（D-197、レビュー WR-02 で書き込みも拒否） | ✓ Phase 12。`cargo test` 423・`ctest` 76・`pytest` 192 passed + 1 xfailed。隔離 fcitx5 の gedit で M1〜M6 を目視確認して PASS（`12-UAT.md`）。12-VERIFICATION は 5/5。レビュー WR-01（走査の読み取りエラーを捨てない）・WR-02 は修正済み、INFO 5件は参考として残す |
| ローマ字規則を本家の非 AZIK 表に合わせて46本補い、割れる規則は他3 IME（ddskk・libskk・Mozc）に寄せる。v 行は「う゛」（U+3046 U+309B）で出し、カタカナ候補だけ「ヴ」に合成する（D-205〜D-212、Phase 13） | (1) 本家 `0f73ee9` の `sekka-roman-lib.el` の非 AZIK 表にあって我々に無い -ye 拗音・v 行・w 系・-yi 系・t/d 系・`l` 小書きを足した（todo `2026-09-29-add-missing-ye-romaji-rules-such-as-tye-to-che`）。(2) 本家と他 IME で割れる `tyi`/`dyi`/`thu`/`dhu` と `wi`/`we` は他3表に寄せ、ゐ/ゑ は `yi`/`wyi`/`wye` で打つ（R1/R2）。既存の打ち方が変わるのは `wi`/`we` だけなので fcitx5-sekka の README に書いた（D-211）。(3) SKK-JISYO.L の見出しが「う゛」なので v 行のひらがなは2文字のまま、カタカナ候補だけ U+30F4 に合成（D-207）。(4) 既存151規則は変更前の表から機械生成したスナップショットと全件比較し、入力綴りの一意性もテストで固定した（D-209/D-210）。(5) 小文字の英単語の一部（`java` など）が Ctrl-J でひらがな優先に移ることは受け入れた（D-212） | ✓ Phase 13。`cargo test` 438・`ctest` 76・`pytest` 196 passed + 1 xfailed。13-VERIFICATION は 5/5。レビュー WR-01（E2E の字形定数）を修正、INFO 3件（逆表の `ゐ→wi`/`ゑ→we`、テストの `kana_of` の写し、`xyi`/`lyi`/`vyi` が「字＋ゐ」になる副作用の未固定）は持ち越し |
| `/` を区切りとして保留し、次が Ctrl-J なら捨て、それ以外なら文字として確定する（案 B、v1.5）。D-158（記号はバッファに入れない）に `/` だけ例外を作る | (1) SKK 由来の「区切りはユーザーが指定し1文節ずつ変換する」体験を保つため、`/` の時点で左側を確定し、Ctrl-J が変換するのは常に1文節にする（`/` を含めてまとめて Ctrl-J する案 A は2文節を一度に変換する体験になる）。(2) 打鍵数がどの場面でも本家と同じ（`and/or/Z/c/` 11打、案 C は15打）。(3) 変換する語の直前に文字の `/` を残すには本家同様 `//` と打つ | ✓ Phase 15。`capi.rs` の `dispatch_input` に D-220 の分岐（D-12 の flush の後、`is_romaji_char` の前）を足し、`context.rs` の `convert_and_stage` が先頭の `/` を外して後ろだけを変換する（D-221/D-221a/D-222）。D-224 の9行と SLASH-05 の各場面を `libsekka/tests/slash_separator.rs`（18本）と `e2e/test_slash_separator.py`（18本、打鍵数は handled の実測）で固定した。`cargo test` 483・`ctest` 76・`pytest` 214 passed + 1 xfailed |
| リアルタイムガイドを本家どおり「最後の Ctrl-J から30秒」に限り、auxUp に `[第1候補]` で出す。止める条件は30秒・Ctrl-G・フォーカス喪失（v1.5） | (1) 常時表示は英文入力中もガイドが出続ける。本家が変換後しばらくに限っているのと同じ理由。(2) 本家の「2行離れたら止める」は IME から行番号が見えず再現できない。(3) fcitx5 に Emacs のオーバーレイ相当は無く、カーソル下の入力パネルの1行目（auxUp、単語登録のプロンプトと同じ位置）が最も近い。登録中はプロンプトを優先する | ✓ Phase 16。`context.rs` に窓の期限 `guide_deadline` と `guide_text_at`（Ctrl-J と同じ `build_candidate_list_for` で第1候補を引く）、`capi.rs` に `sekka_context_get_guide` / `sekka_context_guide_remaining_ms`、`sekka.cpp` で auxUp への表示と1回きりのタイマー `syncGuideTimer`（期限で再描画、早く鳴れば残りで組み直す）。`libsekka/tests/realtime_guide.rs`（14本）・`guide_test.cpp`・`e2e/test_realtime_guide.py`（16本、30秒の打ち切りとタイマーの組み直しを実時間で）で固定し、目視 UAT M1〜M8 PASS。`cargo test` lib 452・`ctest` 85・`pytest` 230 passed + 1 xfailed |
| 逆表 `kana_romaji.rs` の ゐ→wi／ゑ→we を意図どおりとして残し、あいまい層で v1.3 以前の ゐ/ゑ 読みの語を `wi`/`we` の綴りで拾う受け皿にする（D-217/D-218、Phase 14） | 入力側は v1.4 から ゐ/ゑ を `yi`/`wyi`/`wye` で打つが、あいまい層は打った生のローマ字と索引側の正準ヘボン式（`kana_to_hepburn`）を JW で比べるので、旧来の `wi`/`we` で打つと ゐ/ゑ を読みに持つ語（v1.3 までに学習・登録した語を含む）に届く。向きを入力側に揃えるとこの到達が無くなる。欠落側（`ぢぇ/うぃ/うぇ/うぉ/てぅ/でぅ`、3文字キー）は ROMA-F2 としてマスター辞書の再生成と同時に直す | ✓ Phase 14。`yuwe`／`Yuwe` で読み「ゆゑ」の語があいまい候補に出ることを `libsekka/tests/romaji_debt.rs` で固定した（逆表の ゑ を変えると赤になることを確認）。あわせて `xyi`/`lyi`/`vyi` の3規則（D-213）と `romaji_to_kana` の自由関数化（D-216）。`cargo test` lib 441・`ctest` 76・`pytest` 196 passed + 1 xfailed |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-10-12 after v1.5 milestone*
