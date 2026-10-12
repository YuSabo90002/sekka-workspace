# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.5 — スラッシュ区切りとリアルタイムガイド

**Shipped:** 2026-10-12
**Phases:** 3 | **Plans:** 7 | **Tasks:** 17 | **Commits:** 76 | **Sessions:** 記録なし

### What Was Built

- **ローマ字の負債整理** — 逆表の ゐ→wi／ゑ→we を意図どおり（D-217）として `yuwe` の到達を公開 API の統合テストで固定し、`romaji_to_kana` を `romaji.rs` の自由関数にして写しの `kana_of` を削除、`xyi`/`lyi`→ぃ・`vyi`→う゛ぃ を足した（Phase 14）
- **スラッシュ区切り（案 B）** — バッファがあるときの `/` で左を変換せず確定して `/` を保留し、Ctrl-J なら `/` を外して後ろだけを変換、それ以外なら `/` を文字として確定する。`dispatch_input` の分岐1つと数行で入り、C ABI 統合テスト18本と E2E 18本で打鍵数ごとに固定（Phase 15）
- **リアルタイムガイド** — 最後の Ctrl-J から30秒、Ctrl-J と同じ第1候補を auxUp に `[日本語]` で出す。期限は libsekka、表示と1回きりのタイマーは C++。Ctrl-G・フォーカス喪失・IM 切替・30秒で止まる。目視 UAT M1〜M8 PASS（Phase 16）

### What Worked

- **共有ファイルの covered_files を「最後に触るフェーズだけ」にしたこと** — 4つの共有ファイルを3フェーズが順に変えたが、Phase 16 だけが入れる規則を ROADMAP に書いたので、3フェーズとも指紋が一致したまま閉じた。v1.4 と違い restamp も要らなかった（2回目の `verified_closeout`）
- **covered_files を小さくするためにフェーズ固有のテストを新規ファイルに置いたこと** — `libsekka/tests/` の統合テスト3本と E2E 2本を新規ファイルにしたので、先行フェーズの covered に「そのフェーズだけが変えるファイル」を載せられた
- **時計を引数で差し替える設計** — ガイドの期限を `now: Instant` で受けたので、30秒の境界を単体テストで実時間を待たずに固定でき、E2E だけが実時間の30秒を担った
- **操作モデルを打鍵数で先に決めたこと** — 案 A〜D を本家との打鍵数（`and/or/Z/c/` 11打）で比べて milestone 開始時に案 B に決めたので、Phase 15 は2プランで済んだ

### What Was Inefficient

- **レビューの Warning が毎フェーズ「テストが退行を検出できない」だった** — 15-REVIEW WR-01（打鍵数の検証が自明な式）、16-REVIEW WR-01（タイマーの組み直し経路が未テスト）・WR-02（退行を検出できないアサーション2つ）。実装より、テストが主張どおりに赤くなるかの確認が後回しになった
- **state 系の進捗の誤加算が続いた** — `begin-phase` と `phase.complete` が `completed_phases` を 5〜8 に書き、Phase 14・15 で手で直した。close 時の `milestone.complete` も 8 を書いた
- **監査後の文書修正でまた誤置換** — VALIDATION の `nyquist_compliant` を直すコミットが注釈行を誤って置き換え、もう1コミット要った（`9acfe50`）

### Patterns Established

- **共有ファイルは最後に触るフェーズだけが covered_files に入れる** — 先行フェーズは挙動（単体テスト・E2E）で検証し、VERIFICATION に入れていない理由を書く
- **時間依存の挙動は時刻を引数で受ける** — 単体テストで境界を固定し、実時間は E2E の少数のテストにだけ任せる
- **UAT の記録は最初から `status:` 付き** — `16-UAT.md` は作成時から frontmatter を持ち、audit-open に読めた（5 milestone 目で初めて手直し不要）

### Key Lessons

1. **covered_files の境界は「最後に触るフェーズ」の規則にすれば、フェーズ数が増えても守れる。** v1.4 の「交差を列挙する」より単純で、3フェーズでも restamp なしで閉じた
2. **テストは「主張する退行で赤くなるか」を書いた時点で確かめる。** 2フェーズ続けてレビューの Warning がこれだった。RED を見てから GREEN にする手順をプランに入れる
3. **state 系の自動書き込みは毎回疑う。** `completed_phases` の誤加算は v1.4 から続いており、フェーズ完了と milestone close のたびに手で確かめる必要がある

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は10日（2026-10-03 → 2026-10-12）、76 commits
- Notable: 製品コードは16ファイル +3,587 / −71。うち新規テスト（統合3本・ctest 1本・E2E 2本）が約2,800行で、実装は `context.rs` +477 を中心に小さい

---

## Milestone: v1.4 — MRU 学習とローマ字規則の補完

**Shipped:** 2026-10-03
**Phases:** 2 | **Plans:** 8 | **Tasks:** 18 | **Commits:** 75 | **Sessions:** 記録なし

### What Was Built

- **MRU 学習** — ユーザー辞書の値を回数から辞書全体で単調増加する通し番号 `last_selected` に替え、段（完全一致 > あいまい一致）の中を最後に選んだ順で並べる。第1候補のままの確定も記録する（D-190〜D-193）
- **単語登録の統合** — Ctrl-R の登録も通常の確定と同じ `record_selection` で記録し、v1.3 の `record_registration`（最大頻度＋1）を消した（D-194）
- **一度きりの移行** — v1.3 以前の `frequency` 形式を `open` の中の1回の `sled::Batch` で順位を保って移行し、何も通知しない（D-195〜D-199）。`sekka-dict-tool dump` は新旧どちらも書き換えずに3列で出す。ダウングレード非対応と退避・戻し方を README（日英）に書いた
- **ローマ字規則の補完** — 本家の非 AZIK 表の46規則を足して197本にし、割れる規則は ddskk・libskk・Mozc に寄せた（`wi`/`we` → うぃ/うぇ）。v 行は「う゛」2文字、カタカナ候補だけ「ヴ」に合成（D-205〜D-212）
- **E2E と実機 UAT** — `test_mru_learning.py`・`test_romaji_rules.py`、v1.3 形式の fixture ビルダー `make-legacy-user-dict`。隔離 fcitx5 の gedit で MRU の M1〜M6 を目視確認

### What Worked

- **covered_files の境界を ROADMAP で先に決めたこと** — Phase 12 と 13 が交差するのは `candidate.rs` だけと見て、どちらの covered_files に何を入れないかを ROADMAP に書いた。v1.0〜v1.3 で毎回起きた「後続フェーズによる stale」が初めて起きず、v1.0 以来はじめて `verified_closeout` で閉じた
- **規則を足す前にガードを緑にしたこと** — 既存151規則のスナップショットと一意性のガードを先に固めてから46本を足したので、「`wi`/`we` 以外は不変」が機械的に示せた
- **移行の互換を実バイナリで記録したこと** — README の更新の注意を、v1.3 と v1.4 のバイナリで実際に開いた記録（red-evidence）から書いたので、推測の記述が入らなかった
- **割れる規則の判断を他 IME の多数派という基準で決めたこと** — R1〜R7 を milestone 開始時にユーザー回答で決着させたので、Phase 13 は2プランで済んだ

### What Was Inefficient

- **監査の後の文書修正で Phase 13 の指紋が外れた** — 監査が指摘した README の追記（`0cb00af`）が Phase 13 の covered_files に入っていた README を変えた。ROADMAP は「文書は Phase 12 だけが書く」としていたが、13-02 が `wi`/`we` の告知を README に書き、それが covered に入っていた。原因の切り分け（旧版での再計算）と restamp が close 時に要った
- **実機 UAT の記録がまた audit-open に読めなかった** — `12-UAT.md` は判定 PASS なのに frontmatter の `status:` が無く unknown 扱い。4 milestone 連続
- **STATE.md の古い記述** — `completed_phases: 6`（実際は2）、「SECURITY.md 未作成」（実際は作成済み）が close まで残った

### Patterns Established

- **covered_files の境界を ROADMAP の制約として書く** — フェーズ間で触るファイルが交差する箇所を列挙し、どちらの covered に入れないかを先に決める
- **ガード先行の表追加** — 表を足す変更は、既存の出力のスナップショットと一意性の検査を先に緑にしてから足す
- **一度きりの移行は open の中の1バッチ** — 外部マーカーや version キーを持たず、値の形だけで旧形式を判別する

### Key Lessons

1. **covered_files の境界は ROADMAP で決めれば守れる。** ただし監査後の修正も covered を触りうる。close 前の修正は「どのフェーズの covered に入っているか」を先に確かめ、触るなら restamp までを同じ作業にする
2. **実機 UAT の記録は作る時点で frontmatter（`status:`）を付ける。** UAT のテンプレートを使わない手順書型の記録でも同じ
3. **フェーズの「触らない」約束は covered_files と同じく検査できる形にする。** 「文書は Phase 12 だけ」は守られなかったが、それに気づいたのは close の時だった

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は2日（2026-10-02 → 2026-10-03）、75 commits
- Notable: 製品コードは23ファイル +2,759 / −496。うち `user_dict.rs` が +1,073 行（移行とテスト）。Phase 13 は2プランで、規則の追加より先にガードとテストを固める作業が大半だった

---

## Milestone: v1.3 — 単語登録と Alt 素通し

**Shipped:** 2026-10-01
**Phases:** 2 | **Plans:** 11 | **Tasks:** 23 | **Commits:** 74 | **Sessions:** 記録なし

### What Was Built

- **IME 内の単語登録モード** — 変換中の Ctrl-R で登録モードに入り、Sekka 自身の変換（ローマ字・C-j・選び直し）で単語を組み立て、Enter で（読み, 単語）を登録してアプリへ確定する。変換状態を丸ごと入れ子にした `RegistrationSession.inner` で、段数無制限の再帰登録が構造からそのまま出た（D-171）
- **登録の辞書操作** — `Dictionary::record_registration` が CAS でその読みの最大頻度＋1 を書き、重複を作らない。登録直後の明示 `save()` で SIGTERM・SIGKILL 後も残る（D-182、REG-06〜09）
- **後始末の3分岐** — 取消は C-r 直前へ段ごとに戻す（D-174/D-179）、フォーカス喪失は全段を捨てて何も出さない（D-180）、明示リセット・IM 切替はいちばん外側の読みだけを確定（新 C ABI `sekka_context_finalize_for_reset`、D-181）
- **Alt 素通し** — Alt だけが付いた印字キーを、Alt を外した文字として `commitString` で確定し、preedit・確定表示・候補が残っていれば末尾に連結する（D-184〜D-188）。fcitx5 の正規化（英小文字→大文字）を避けて `rawKey().sym()` を渡す C++ の変更を加えた
- **E2E と実機 UAT** — `test_word_registration.py`（1,513行）・`test_alt_passthrough.py`（605行）。実 Hyprland 上の gedit / Alacritty で表示（D-170 UAT、18セル）、Alacritty の nvim と gedit で Alt 素通しと両機能の連携（D-189 UAT、V1〜V6）を目視確認

### What Worked

- **トレーサー（10-01）で端から端まで先に通したこと** — `Sekka C-j C-r Seki C-j Ka C-j Enter` 1本を libsekka → C ABI → preedit/panel の振り分け → E2E まで最初に通したので、後続5プランは表の行を埋める作業になった。10-03 は「再帰の構造は 10-01 の入れ子で既に満たされていた」と分かり、テスト固定だけで済んだ
- **赤を先に実測したこと** — 研究段階の「C++ 無改修」を、11-01 の run 2 で `Alt+d` が `D` になる赤を見て覆した。机上の推論のまま進めていれば実機 UAT まで気づかなかった
- **打鍵列で操作モデルを決めたこと** — Ctrl-R の受け付け・Esc/BackSpace・Alt+Shift などの細部を discuss で打鍵列表にしてから決めたので、実装中に操作モデルの議論が戻らなかった
- **モードレスを先に決めたこと** — Alt 素通しを設定トグルにしない判断（2026-09-27）を milestone 開始時に固定したので、Meta が使えなくなる代償も含めて議論が1回で終わった

### What Was Inefficient

- **covered_files の stale を4回目も踏んだ** — Phase 10 の covered_files に `capi.rs` / `context.rs` / `sekka.cpp` が入り、同じファイルを触る Phase 11 で stale。STATE.md に「close 前にどちらで扱うか決めること」と書いたまま、決めずに close まで来た
- **UAT の確認表に期待値の誤りがあった** — 10-D170 の U7/U9 は「登録した語が第1候補になる」仕様を反映しておらず、実機で ok なのに表の方を直した。確認表は仕様から機械的に導くか、作った時点でトレーサーの E2E と突き合わせる
- **実機 UAT の記録形式がまた audit-open に読めなかった** — 10-D170・11-D189 とも frontmatter の status が無く unknown 扱いで acknowledge が要った（v1.2 の 09-D156 と同じ）
- **小さな記録漏れ** — 10-02-SUMMARY の `requirements-completed` 欠落、解決済みの Alt todo が STATE.md の Pending Todos に close まで残った

### Patterns Established

- **入れ子の状態機械で再帰を表す** — 登録モードの内側を新しい状態ではなく `SekkaContext` そのものにすると、内側で使える操作が自動的に外側と同じになる
- **入口を用途で分ける C ABI** — クリック確定（`confirm_candidate`）とリセット（`finalize_for_reset`）を別関数にし、既存の経路を無改修のまま残した
- **Wayland で修飾キーを外すのはテキスト確定だけ** — `forwardKey` は物理的な修飾状態を引き継ぐ。修飾を外したい場合は `commitString` を使う（D-184）

### Key Lessons

1. **covered_files の扱いはフェーズ完了直後に決めて実行する。** STATE.md に「決めること」と書くだけでは close まで持ち越される。後続フェーズが同じソースを触るなら、完了直後に restamp するか covered から外す
2. **実機 UAT の記録は audit-open が読める形（frontmatter の status）で作る。** 3 milestone 続けて acknowledge で済ませている
3. **研究の「無改修で済む」は赤の実測で確かめるまで仮説として扱う。**
4. **UAT の期待値表は、前の項目の副作用（登録・学習）を反映して作る。**

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は5日（2026-09-27 → 2026-10-01）、74 commits
- Notable: 製品コードの変更は11ファイル +6,225 / −233 のうち E2E 2ファイルが 2,118行、`capi.rs` / `context.rs` の大半もテスト。11-03 は本体の変更なしで capi テスト6本と E2E 21ケースの固定だけだった

---

## Milestone: v1.2 — 確定挙動と候補順位の不具合修正

**Shipped:** 2026-09-27
**Phases:** 2 | **Plans:** 7 | **Tasks:** 17 | **Commits:** 70 | **Sessions:** 記録なし

### What Was Built

- **候補の比較順の再設計** — `group_rank` → 段（完全一致 / あいまい一致）→ frequency → tier → score（D-144〜D-146）。`Moto`→元 を学習しても `Ato` の先頭は 後。完全一致の中の学習優先は維持
- **段を跨がない重複マージ** — `merge_candidate` が別の読みの頻度を完全一致の候補へ持ち越さない（D-147、`Kado`→角 / `Kaku`）
- **印字できるキーの確定連結** — 確定と同時に押した記号・スペースを確定文字列に連結し、転送しない（`commit_with_trailing_char`、D-158）。`C t r l +` → 「Ctrl+」
- **変換後 BackSpace の1規則化** — 確定表示中・選び直し中とも「元のローマ字に戻して1文字削る」、確定・転送・学習なし（`LastCommit.raw_romaji`、`backspace()` 1か所、D-160 / D-161）
- **実 Wayland での確認手順** — 隔離 fcitx5 を実 Hyprland にだけ繋ぐ `uat/` スクリプト一式（D-156）。修正前の48セルの実機ログで原因を特定（D-155）、修正後を Alacritty・gedit 各14項目で目視確認（09-D156-UAT）

### What Worked

- **直す前に実機ログで原因を確定したこと** — 09-01 の D-155 ログで「fcitx5 の送出順序は正しく、Alacritty 側の反映競合」と分かったので、fcitx5 側で順序を保証しようとする案（flush 相当の探索など）に時間を使わずに済んだ。D-158 は原因に依存しない形（確定直後にキーを送らない）を選べた
- **本家を「準拠先」でなく「判断材料」にしたこと** — 本家は学習が読みキーを跨がない。そのまま真似ると RANK-F1 の挙動（打ち間違いの綴りで前回のあいまい候補が先頭）を失うことが分かり、本家より学習を強く効かせる案（D-145）を打鍵数の代償（4→11）を示したうえで選べた
- **checkpoint で前提を再確認したこと** — D-163 は当初 `workaround` だったが、トレーサー確認時の再確認で消失が Claude Code のチャット入力欄に限られると分かり `proceed` に変わった。Enter/Esc 等の挙動を無理に変えずに済んだ
- **小さく切ったこと** — v1.1 に続き2フェーズ・挿入0本で、1日で閉じた

### What Was Inefficient

- **covered_files の教訓をまた踏んだ（3回目）** — Phase 8 の VERIFICATION が `libsekka/src/context.rs` を covered に入れ、レビュー修正と Phase 9 が触って stale。v1.0・v1.1 に続き `override_closeout`。今回は共有プランニング文書ではなくソースファイルで、逐次フェーズが同じファイルを触る限り避けられない
- **解決した todo を pending に残した** — Phase 8 が解決した todo が close 時の監査まで pending にあった（v1.1 の `06-UAT.md` の status 更新漏れと同じ型）
- **実機記録の形式** — `09-D156-UAT.md` は UAT 形式でないため audit-open が status を読めず、acknowledge が要った
- **受理範囲の限定を文言に戻さなかった** — COMMIT-02/04 は範囲を限定して受理したが、ROADMAP の成功基準と 09-VERIFICATION 本文の Status 行は無条件のまま残った

### Patterns Established

- **クライアント側の競合は「送らない」形で避ける** — 順序を保証できない相手には、確定直後にキーを送らない設計（連結）を選ぶ
- **実 Wayland 確認は隔離 fcitx5 を実コンポジタにだけ繋ぐ** — 実 fcitx5 は `systemctl --user stop/start` で一時停止し、設定には触らない。隔離 DBus E2E の緑は補助証拠に留める（D-157）
- **本家との違いを選ぶときは打鍵列で代償を示す** — D-145 は 4→11 の打鍵増を見せたうえで決めた

### Key Lessons

1. **covered_files に、後続フェーズが触る可能性のあるソースを入れるなら、フェーズ完了直後の restamp を運用に入れる。** 入れない運用だけでは逐次 milestone で必ず stale が出る
2. **フェーズで todo を解決したら、同じコミットで `todos/done/` へ移す。** `resolves_phase` を付けただけでは移らない
3. **要件を範囲限定で受理したら、ROADMAP の成功基準と VERIFICATION 本文も同時に直す。**
4. **不具合の原因が外部（端末エミュレータ等）にあると分かったら、原因に依存しない回避を先に探す。**

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は1日（2026-09-27）、70 commits
- Notable: 製品コードの変更は `libsekka` の3ファイル＋`sekka.cpp` のコメントのみ（12 files, +2,088 / −132、うち大半がテスト）。時間の多くは実機ログ取得（48セル）と目視確認（28項目）の手作業に使った

---

## Milestone: v1.1 — 辞書パスの StandardPaths 探索化

**Shipped:** 2026-09-27
**Phases:** 2 | **Plans:** 9 | **Tasks:** 19 | **Commits:** 79 | **Sessions:** 記録なし

### What Was Built

- **マスター辞書の StandardPaths 探索** — `DictionaryPath` が空なら `locateAll(PkgData, "sekka/master-dict.db")` の全候補を CR-01（書き込み可能なら拒否）と D-64 の種別で1件ずつ判定して読む。候補解決とウォークを `sekkadictpath.{h,cpp}` に分離し、実 `fcitx::StandardPaths` 相手の GTest で順序・飛ばし・非フォールバックを固定
- **見つからないときの通知** — 探索場所を先頭3件＋件数に畳んだ要約を、1回の読み込み分の束として重複抑止（D-127）
- **v1.0 設定との互換** — 旧既定値 `/usr/share/fcitx5/sekka/master-dict.db` の完全一致だけをメモリ上で空に読み替え（`sekka.conf` へ書き戻さない）。入口は `readSekkaConfig()` 1か所で起動・reload・SetConfig の全経路に効く
- **ユーザー辞書の既定パス** — `StandardPaths::userDirectory(PkgData)/sekka/user-dict.db`。`XDG_DATA_HOME` 未設定なら v1.0 と文字列として同一
- **E2E での固定** — `XDG_DATA_DIRS` を一時 prefix だけに向けた NixOS 相当、`XDG_DATA_HOME` の 0444 優先と CR-01 フォールバック、旧既定値の読み替え、SetConfig での切り替え、ユーザー辞書の作成と再起動後の学習保持。環境変数上書きは許可リスト＋門番1か所
- **文書** — README（日英）に「辞書の探索」節、spec.md / quickstart.md / research.md を探索仕様へ

### What Worked

- **小さく切ったこと** — 「一つのサブシステムの可搬性修正」を2フェーズ（実装／検証・文書）に分け、2日で閉じた。v1.0 のような挿入フェーズは0本
- **参照実装を先に決めたこと** — fcitx5-anthy / hangul（`locate(PkgData)`）と fcitx5-skk（`userDirectory(PkgData)`）を最初から基準にしたので、API 選択の議論がほぼ無かった
- **コードレビューの Critical を UAT の判断に載せたこと** — 06-REVIEW CR-01（列挙失敗で候補0件）は「現行 fcitx5 では到達しない」経路だったが、UAT でユーザーが防御的修正を選び、gap closure（06-05）として RED 記録つきで直した
- **隔離不変条件を E2E の門番に落としたこと** — `XDG_DATA_HOME` を外す E2E は実ホームへ書く経路を開くので、GTest に回した（D-137）。代わりに E2E 側の上書きを許可リストと `assert_isolation_invariants` 1か所に絞った

### What Was Inefficient

- **covered_files の運用を v1.0 の教訓どおりに直さなかった** — Phase 6 の VERIFICATION が README（日英）を covered_files に入れ、Phase 7 の DOC-01 が触って stale。v1.0 に続き `override_closeout` になった。Phase 7 でも VALIDATION.md を入れて UAT 直後に stale になった（restamp で解消）
- **UAT の status 更新漏れ** — `06-UAT.md` が gap 修正後も `diagnosed` のまま残り、close 時の監査で acknowledge が必要になった
- **CI に E2E が無いまま** — 3層ゲートはローカルの `test_command` だけ。公開ミラーの PR では探索挙動の回帰を捕まえられない

### Patterns Established

- **表示用の情報取得は、本処理と別の例外境界で守る** — 通知用の「探した場所」の列挙失敗が、読める辞書を捨てさせてはいけない（G-06-1）
- **設定値の互換は「入口1か所でメモリ上だけ読み替える」** — ファイルへは書き戻さない
- **E2E の環境変数上書きは許可リスト＋門番** — 隔離を崩す上書きは起動前に落とす

### Key Lessons

1. **covered_files には「そのフェーズだけが触るファイル」しか入れない。** README・共有プランニング文書・自フェーズの VALIDATION.md は後続の工程が必ず触る。v1.0 で分かっていたのに v1.1 でも踏んだので、次 milestone は plan 段階で明示的に決める
2. **gap を閉じたら、その gap を出した UAT ファイルも同じコミットで閉じる。**
3. **到達しないと思える例外経路でも、壊れ方が「候補0件」のように大きいなら直す価値がある。** 依存ライブラリの実装に依存しない防御は安い

### Cost Observations

- Model mix: 記録なし
- Sessions: 記録なし。git の期間は 2日間（2026-09-26 → 2026-09-27）、79 commits
- Notable: 9プランのうち E2E・文書のプラン（Phase 7 の4本）は製品コードの gap を1件も見つけなかった。Phase 6 の GTest（実 `StandardPaths` 相手）で挙動がほぼ固まっていたため

---

## Milestone: v1.0 — 実機検証と本家Sekka準拠化

**Shipped:** 2026-09-26
**Phases:** 11（うち5本は挿入フェーズ） | **Plans:** 52 | **Tasks:** 122 | **Commits:** 426 | **Sessions:** 記録なし

### What Was Built

- **本家Sekka準拠の操作モデル** — Ctrl-Jで第1候補をpreeditへ置く遅延コミット（D-08改）＋確定表示状態からの再Ctrl-Jで選び直し。`deleteSurroundingText`／BackSpace転送に依存する当初案は撤回・完全撤去
- **不変マスター辞書フォーマット** — 単一ファイル・mmap・二分探索・ローマ字索引＋SymSpell削除バリアント索引同梱（FORMAT_VERSION=2、175,789キー / 21.7MB）。書き込み権限を要求しないので `/usr/share/fcitx5/sekka/` に置ける。生成はCMake統合（既定OFFの `SEKKA_BUILD_DICT`、SKK-JISYO.L は固定コミット＋SHA256）
- **本家準拠4段のあいまい検索** — 完全一致 → JW=1.0 → SymSpell → JW<1.0。比較対象をローマ字同士・閾値0.94・索引バケット1回引きへ作り直した
- **学習の配線と永続化** — 記録点を `flush_last_commit` 一箇所に集約、`record_selection` を sled `fetch_and_update` でCAS原子化、`AddonInstance::save()` フックで `fcitx5 -r` 再起動を越えて保持
- **fcitx5統合の完結** — トリガーキー判定のC++移管（D-110）、辞書パスの再起動なし差し替え、番号ラベル廃止＋クリック確定（D-115/D-116）、辞書ロード失敗6分岐からの通知発報（D-105）
- **隔離実機E2Eハーネス** — 隔離dbus-daemon＋ヘッドレスfcitx5に実キーイベントを流すPython 5,624行。実デスクトップのfcitx5設定に一切触らない

### What Worked

- **「検証フェーズの前に仕様を固める」ための挿入フェーズ** — 1.1 / 1.2 / 1.3 / 2.1 / 3.1 の5本はすべて「検証中に本家との乖離が判明 → 検証を止めて仕様側を直す」という同じ形。対症療法を積むより先に仕様の根を直したので、同種の不具合が再発しなかった（Phase 1.2 は Phase 1.1 の UAT gap 4件のうち2件が同じ決定 D-08 に帰着すると判断して立てたフェーズ）
- **実機での観測を単一の真実にしたこと** — 打鍵数（8/13/11）、Ctrl-J遅延（中央値0.64〜1.70ms）、RSS内訳（28,628kB）、候補件数（270件中rank262）など、議論を数値に落とすたびに設計判断が1回で決まった。`inspect-candidates` のように「再現可能に測る道具」を先に作った箇所は特に速かった
- **本家 kiyoka/sekka を仕様の基準に据えたこと** — `sekka-jarowinkler.el` / `sekka-symspell-search` / `sekka-skip-chars` を実際に読んでテストベクタを移植したので、「我々の解釈」と「本家の挙動」を混同せずに済んだ
- **3層テストを1コマンドの自動ゲートに載せたこと（D-80）** — `cargo test` / `ctest` / `pytest e2e` が `workflow.test_command` に揃って以降、フェーズ境界で「どの層を回したか」を毎回考える必要がなくなった

### What Was Inefficient

- **仕様乖離の発見が遅かった** — 5本の挿入フェーズはすべて「検証フェーズの discuss / UAT で初めて気づいた」もの。Phase 1 のベースライン時点で本家との差分を一度棚卸ししていれば、1.1〜3.1 の挿入は1〜2本に減らせた可能性がある
- **`phase.complete` の要件誤書き戻しに4回付き合った** — 毎回「退避 → diff → 差し戻し」の手運用でしのいだだけで、恒久対策を入れないまま v1.0 を閉じた。5回目（Phase 5）は正常だったので、無条件差し戻しではなく「diff がそのフェーズの所有要件だけか」の判定が本来の解
- **covered-digest 指紋の運用を決めずに使い始めた** — `covered_files` に `REQUIREMENTS.md` / `ROADMAP.md` / `PROJECT.md` を含めたため、後続フェーズが触るだけで先行フェーズが `stale` になる。結果 11フェーズ中9フェーズが stale で、milestone を `verified_closeout` で閉じられなかった
- **辞書 FORMAT_VERSION を上げたときフィクスチャ再生成をスコープ外にした（03.1-01）** — 直後の ctest / pytest が全滅する状態を一時的に作った
- **同じレビュー所見を持ち越した** — `candidate_list_test.cpp` のコールバック中リスト破棄テストは3レビュー連続で Info のまま持ち越し。`record_selection` の lost update も2度指摘されてから Phase 4 で解消

### Patterns Established

- **本家調査 → テストベクタ移植 → 実装** の順序。挙動の質問に答える前に kiyoka/sekka の該当 elisp を読む
- **実機検証は必ず隔離環境で** — 隔離dbus-daemon（servicedirなし、unix:abstract）＋専用 HOME/XDG_*＋`DISPLAY`/`WAYLAND_DISPLAY` unset。`dbus-run-session` は使用禁止（実デスクトップの fcitx5 設定を書き換えた実績あり）
- **測れない制約は制約にしない（D-87 → D-120）** — 解釈で結論が反転する数値上限は、上限を決めるのではなく「測って記録に止める」へ降格させる
- **記録点・確定点は1箇所に集約する（D-34/D-37）** — 分岐ごとに漏れる代わりに、遅延コミットで一本化された出口に相乗りする
- **打鍵列を実測して並べる** — 操作モデルの案は打鍵数が変わらないことを省略なしの打鍵列で先に示す

### Key Lessons

1. **同じ種類の不具合が2件出たら、対症療法の前に共通の決定を疑う。** Phase 1.2 はこれで立った（UAT gap 4件のうち2件が D-08 に帰着）。逆に `phase.complete` の誤書き戻しは4回発火しても根本（どの要件を誰が所有するか）に踏み込まなかったため、手運用が v2 へ持ち越しになった
2. **外部仕様に準拠すると決めたら、実装前に本家のテストベクタを取る。** JW 3件・かな→ヘボン 5件の完全一致が取れた時点で、あいまい検索の作り直しは議論が終わった
3. **指紋・digest のような自動ゲートは「何を covered に含めるか」の運用を先に決める。** 共有プランニング文書を含めた時点で、逐次フェーズでは必ず全部 stale になる構造が確定していた
4. **フォーマットのバージョンを上げる変更は、フィクスチャ再生成を同じプランに入れる。** スコープ外にすると次のプランまでテストが全滅する
5. **「測った値」と「合否に使うかの決定」を分けて書く。** RSS制約（D-120）はこれを守ったことで、数値を捨てずに制約だけ取り下げられた

### Cost Observations

- Model mix: 記録なし（本プロジェクトではモデル別の利用記録を取っていない）
- Sessions: 記録なし。git の期間は 8日間（2026-09-19 → 2026-09-26）、426 commits
- Notable: 52プラン中、実装変更ゼロで「既存挙動をテストで固めるだけ」のプランが Phase 2 に3本（02-04/02-05/02-06、計85件のE2E）。検証フェーズの実体はほぼこれで、ここは並列化の余地が大きかった

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | 記録なし | 11（挿入5） | 「検証の前に仕様を固める」挿入フェーズの型が確立。3層テストが `workflow.test_command` の単一ゲートに集約（D-80） |
| v1.1 | 記録なし | 2（挿入0） | 実装／検証・文書の2フェーズ構成。参照実装（fcitx5-anthy / hangul / skk）を先に固定。レビューの Critical を UAT 判断経由で gap closure プランに載せた |
| v1.2 | 記録なし | 2（挿入0） | 本家 Sekka を準拠先から判断材料へ。修正前に実機ログで原因を確定し、実 Wayland の目視確認を隔離手順で自動ゲートの外に置いた |
| v1.3 | 記録なし | 2（挿入0） | 新機能2つを milestone 冒頭で明示して入れた。トレーサープランで端から端まで先に通し、後続プランを表の行埋めにした。操作モデルの細部は打鍵列表で discuss 時に確定 |
| v1.4 | 記録なし | 2（挿入0） | covered_files の境界を ROADMAP の制約として先に書き、v1.0 以来はじめて verified_closeout。不可逆な移行を含む変更を先のフェーズに置いた |
| v1.5 | 記録なし | 3（挿入0） | 共有ファイルは最後に触るフェーズだけが covered に入れる規則で、restamp なしの verified_closeout。フェーズ固有のテストを新規ファイルに置いた |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | cargo 319 / ctest 26 / pytest e2e 94+1 xfail（05の各SUMMARY記録値。close時に再実行していない） | 計測なし（カバレッジツール未導入） | jeepney + pytest（E2E用、Package Legitimacy Gate をユーザー承認で通過）、sled / strsim / memmap 系は初期実装から |
| v1.1 | cargo 338 / ctest 70 / pytest e2e 125+1 xfail（07-02 SUMMARY 記録値。close時に再実行していない） | 計測なし | なし（fcitx5 の下限を 5.1.13 に引き上げただけ） |
| v1.2 | cargo 346 / ctest 70 / pytest e2e 134+1 xfail（09-03 SUMMARY 記録値。v1.2 監査時の cargo test は 365。close時に再実行していない） | 計測なし | なし |
| v1.3 | cargo 408 / ctest 76 / pytest e2e 189+1 xfail（11-04 SUMMARY 記録値。close時に再実行していない） | 計測なし | なし |
| v1.4 | cargo lib 438 + bin 21 / ctest 76 / pytest e2e 196+1 xfail（13-02 SUMMARY 記録値。close時に再実行していない） | 計測なし | なし |
| v1.5 | cargo lib 452 + bin 21 + 統合 35 / ctest 85 / pytest e2e 230+1 xfail（16-VERIFICATION 記録値、HEAD 215774b。close時に再実行していない） | 計測なし | なし |

### Top Lessons (Verified Across Milestones)

1. **自動ゲート（covered_digest）は「何を covered に含めるか」を先に決め、逐次フェーズでは restamp の運用も決める。** v1.0〜v1.3 の4回とも、後続フェーズが触るファイルを含めたせいで `override_closeout` になった。v1.4 は ROADMAP で境界を決めて `verified_closeout` を取れた（監査後の README 修正による restamp は1回要った）。v1.5 は「最後に触るフェーズだけが入れる」規則で restamp なしに閉じた
2. **仕様の基準（本家 Sekka／参照実装）を最初に固定すると、議論と挿入フェーズが減る。** v1.0 は後から判明して挿入5本、v1.1〜v1.3 は先に固定して挿入0本
3. **状態を持つ成果物（UAT の status、todo の置き場所）は、解決したコミットで一緒に閉じる。** v1.1（06-UAT）と v1.2（Phase 8 の todo）で close 時に拾い直した。v1.3 でも解決済みの Alt todo が STATE.md に残っていた
4. **実機 UAT の記録は audit-open が読める形で作る。** v1.2・v1.3 とも status を読めず acknowledge で閉じた。v1.4 も `12-UAT.md` に status が無く、close 時に frontmatter を足した。v1.5 は作成時から付けて手直し不要
