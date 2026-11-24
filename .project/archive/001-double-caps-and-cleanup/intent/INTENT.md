# Intent — fcitx5-sekka M001

Lane: standard   <!-- 3つ以上の成果物（libsekka の判定変更＋E2E、文書の一括修正、古い成果物の削除、テストの強化）にまたがり、RESEARCH の未決（E2E を Path の検証 sidecar で安全に回せるか）がある。quick の上限（1 wave・2 task 以内、未決なし）を超える。 -->

Review panel: off

Finding skeptics: off

Surfaces: fcitx5 での入力（プリエディット・候補・auxUp のリアルタイムガイド）, 利用者向け README（fcitx5-sekka/README.md・README.en.md）

## Summary

GSD Core から GSD Path へ移したあとの最初の milestone。移行の取り込み記録 `/home/yuta/gsd-path-import-20261111-sekka/IMPORT.md` を supplied spec とし、その作業表（A・B1〜B8・C1〜C28・D1〜D5）を本書で突き合わせた。中身は二つ。(A) 移行の後片付けと小さな負債（文書と実態のずれの修正、Core／spec-kit の残骸の削除、B1・B3・B7）を片づけ、pull-request 方式で origin へ一度通す。(E) 先頭2文字を大文字で打ってしまった入力（`KAnji`）を、SKK（ddskk・libskk・skkeleton・AquaSKK）と同じ規則で「2文字目は小文字」とみなして救う。本家 kiyoka/sekka は `33408ff` で `AU`→合う の半分だけを取り入れ、`KAnji` は救っていない。

## Problem

- `Kanji` と打つつもりで Shift を押しすぎて `KAnji` になると、今の Sekka（本家も本実装も）は語幹 `k`・送り仮名 `anji` の送りあり変換として辞書を引き、漢字が出ない。打ち直しが要る。SKK の主要4実装は「かながまだ1文字もできていないときの大文字は送り仮名の開始にしない」規則でこれを救っている（ddskk `skk.el:3009` のコメント `;; for KAnji, KanJIru`、libskk `state.vala:1117-1122`、skkeleton `input.ts` `henkanPoint`、AquaSKK `SKKStateComposing-inl.h:186`）。
- 移行直後のリポジトリには、もう存在しないコード（`file_dict.rs`、sled のマスター辞書）を説明する GSD Core の地図、spec-kit の雛形の CLAUDE.md、実態と食い違う憲章（コメント言語、`unsafe` の範囲、RSS）、手順どおりに打つと失敗する README のビルド手順が残っている。agent と利用者の両方を誤らせる。
- 利用者向け README に Ctrl-R（単語登録）と Alt 素通しの説明が無い（B7、2026-11-25 に `fcitx5-sekka/README.md` の「操作」節で確認）。

## Users

開発者本人（yuta、単独）と、公開ミラー（`libsekka-public`・`fcitx5-sekka-public`）経由の少数の利用者。Linux デスクトップで fcitx5 を使う日本語入力の利用者で、技術的。開発者自身は Hyprland 上で home-manager 管理の fcitx5（日常は SKK）を使っている。

## Success criteria

1. 先頭が大文字で、2つ目の大文字より前の部分（語幹）から完成したかなが1文字もできない入力（子音だけ。単独の `n` も未確定の子音として扱う）は、その2つ目の大文字を小文字にした入力と同じ変換結果になる。隔離 fcitx5 の E2E で、`KAnji`・`SHIneru`・`KYOu`・`NAka` を Ctrl-J で変換したときの第1候補が、それぞれ `Kanji`・`Shineru`・`Kyou`・`Naka` を Ctrl-J で変換したときの第1候補と一致する。直すのは条件に当たった最初の1文字だけで、そのあと通常どおり判定し直す（`KAnJi` は `KanJi` と同じ）。
2. 語幹から完成したかなが1文字以上できる入力の送りあり変換は変わらない。E2E で `AU`→合う、`OkonaU`→行う、`KanJi`→感じ（現行と同じ第1候補）が保たれ、既存のテスト（cargo・ctest・pytest）は期待値を変えずにすべて通る。
3. SC1 の救済はリアルタイムガイドと `/` 区切りでも同じに効く。隔離 fcitx5 の E2E で、Ctrl-J から30秒以内に `KAnji` を打つと auxUp に `Kanji` と同じ `[…]`（第1候補）が出て、`Linux/KAnji` を Ctrl-J で変換すると `Linux/Kanji` と同じ確定結果になる。
4. SC1 の救済は打った文字そのものを書き換えない。隔離 fcitx5 の E2E で、`KAnji` を Ctrl-J のあと選び直しで Ctrl-L（半角英字）にすると `KAnji` が、Ctrl-G でローマ字のまま確定すると `KAnji` が出る。
5. `fcitx5-sekka/README.md` と `README.en.md` の「操作」節に、`KAnji` + Ctrl-J → 漢字 の行と、Ctrl-R による単語登録・Alt 素通しの説明がある。どちらもその README を開いて読める。
6. 文書の修正（DOCS-AUDIT の fix-doc 裁定）が反映されている: README（日英、両サブツリー該当分）のビルド手順が開始ディレクトリを明示し cwd が一貫している／libsekka README（日英）の辞書規模がこの milestone で再生成して測った値になっている／`PUBLISHING.md` の理由が `.project/`（GSD Path）を名指しし、`.project/` が公開ミラーに出ないことを書いている／ルートの `CLAUDE.md` が実際の構成・コマンドと憲章の `@` import になっている／憲章（`.specify/memory/constitution.md`）が「公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語、それ以外は日本語」、`immutable_dict.rs` の mmap を `unsafe` の例外（`// SAFETY:` コメント必須、その箇所に実在）、RSS の上限を隔離 fcitx5 での実測に基づく値（実測が 20MB 以下なら 20MB のまま）として記している。
7. 古い成果物が無い。search space はレビュー対象 HEAD の `git ls-files`、check は `git ls-files .planning/codebase .claude/commands .specify/scripts .specify/templates .planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md | grep -E '^(\.planning/codebase/|\.claude/commands/speckit\.|\.specify/scripts/|\.specify/templates/|\.planning/todos/pending/2026-09-27-restore-worktree)'`、absent result は出力0行。`.specify/memory/constitution.md` は残っている。
8. B1: 候補が空の防御分岐（`convert_and_stage`、`ac0d4a6`）でも保留中の `/` が確定文字列に入る現行挙動を、crate 内部の単体テストが固定している（その挙動を消すと赤になる）。
9. B3: GUIDE-05 の E2E が、中央値に加えて最大値も 100ms 未満（ちょうど 100ms は不合格）であることを assert している。
10. project Verify（`cargo test`、`cargo clippy --all-targets -- -D warnings`、`cargo fmt --check`、ctest、`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 規則が働くのは語幹から完成したかなが0文字のときだけ（`k`・`sh`・`ky`）。1文字以上なら従来どおり送り仮名（`AU`、`KaNji`）。SC1・SC2 に記載 |
| E2 | SC1 | adjacency | held-out | 単独の `n` の語幹（`NAka`）は、今のローマ字変換では「ん」になるが、SKK と同じく未確定の子音として扱い `Naka`（中）と同じ結果にする。単体テストで固定 |
| E3 | SC1 | ordering | held-out | 大文字が続く `KAnJi` は、条件に当たった最初の1文字だけを小文字にしてから判定し直し、`KanJi`（感じ）と同じ結果にする。単体テストで固定 |
| E4 | SC1 | boundary | held-out | 先頭が小文字の `kAnji` は規則の対象外で、現行の結果のまま（SKK の ▽ に当たる始まり方ではない）。単体テストで固定 |
| E5 | SC1 | encoding | held-out | 全部大文字の `KANJI` は特別扱いせず、規則どおり `KaNJI` として判定する（SKK と同じ）。単体テストで固定 |
| E6 | SC1 | idempotency | held-out | `KAnji` で選んだ語は、読みが同じなので `Kanji` で変換したときにも学習どおり先頭に出る。単体テストで固定 |
| E7 | SC9 | boundary | criterion SC9 | ちょうど 100ms は不合格（未満が合格） |
| E8 | SC2 | none | dismissed | 現行挙動の保存で、新しい入力形を持たない（SC1 の境界は E1 が持つ） |
| E9 | SC3 | none | dismissed | SC1 と同じ判定を別の経路で使うだけで、固有の境界は E1〜E6 が持つ |
| E10 | SC4 | none | dismissed | 打った文字をそのまま返すことの確認で、境界になる値が無い |
| E11 | SC5 | none | dismissed | 文書の記載の有無だけで、境界になる値が無い |
| E12 | SC6 | none | dismissed | 文書の記載の有無だけで、境界になる値が無い |
| E13 | SC7 | none | dismissed | search space・check・absent result は SC7 に記載済み |
| E14 | SC8 | none | dismissed | 単一の防御分岐の挙動を固定するだけ |
| E15 | SC10 | none | dismissed | コマンドの合否だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 半角英字の候補やローマ字のままの確定で、利用者が打った文字を書き換えること | criterion SC4 | |
| N2 | SC1 | 設定のオン／オフやモードを増やすこと（モードレス優先） | judgment | 救済に設定項目・トグル・新しい状態が足されていないか。`sekka.conf` の設定定義と `SekkaConfig` に差分が無いか |
| N3 | SC2 | 期待値を緩めたり xfail・skip を足したりしてテストを通すこと | judgment | 既存テストの期待値・マーカーの差分を見て、弱める変更が無いか。SC9 の最大値 assert も同様 |
| N4 | SC3 | none | dismissed | SC1 と同じ判定を別経路で使うだけで、固有の価値・安全上の懸念は N1〜N3 が持つ |
| N5 | SC4 | none | dismissed | SC4 自体が N1 の禁止を成功基準にしたもの |
| N6 | SC5 | none | dismissed | 利用者向け説明の追記で、事実の記述以外に損ねうるものが無い |
| N7 | SC6 | none | dismissed | 開発文書の修正で、人に直接影響する価値の問題が無い |
| N8 | SC7 | none | dismissed | 古い開発成果物の削除で、内容は git 履歴と移行バンドルに残る |
| N9 | SC8 | none | dismissed | 既存挙動を固定するテストの追加だけ |
| N10 | SC9 | none | dismissed | 判定を強める変更で、弱める方向の懸念は N3 が持つ |
| N11 | SC10 | 検証で `dbus-run-session` を使う、または `~/.config/fcitx5` に書き込むこと | judgment | E2E と RSS 計測が `e2e/conftest.py` の隔離（自前 dbus-daemon、専用 HOME/XDG）を通り、実デスクトップの fcitx5 設定に触れていないか |

## Scope: in

- (E) `libsekka/src/conversion.rs` の送り仮名の判定（`analyze_input` / `find_second_uppercase` 周辺）に SKK 方式の規則を入れる。単体テスト（E2〜E6）と E2E（SC1〜SC4）を足す。
- (A-doc) DOCS-AUDIT の fix-doc 裁定をすべて反映（SC6）。B7 の README 追記と `KAnji` の行（SC5）。
- (A-clean) `.planning/codebase/`、期限切れ todo、spec-kit のコマンド・スクリプト・テンプレートを削除（SC7）。
- (A-debt) B1 の単体テスト（SC8）、B3 の最大値 assert（SC9）。
- 辞書規模の実測（libsekka README）と RSS の実測（憲章）。
- ship を pull-request 方式で origin（`YuSabo90002/sekka-workspace`）へ通す。

## Scope: out (vetoes)

- IMPORT C 表のうち上に挙げていないもの（C1 RANK-F1、C2、C3〜C5 ローマ字、C6 LEARN-F1、C7 CI の E2E ジョブ、C8 CAND-F1、C9、C11、C12 WINDOWS id3、C13〜C20、C22〜C28）はこの milestone に入れない — 質問1の回答「1: A + E」。
- C10 REG-F1（登録語の削除）— 「REG-F1 は Out of Scope のまま close」。
- C6 の学習オン／オフ — 「LEARN-F1 は上限（LRU）だけ候補に残す」（モードレス）。
- D1〜D5、B4、B6、B8 — 「D1〜D5・B4・B6・B8 は close」。B2 — 「Ctrl+Alt+G / Ctrl+Super+G で閉じないのは受け入れ」。B5 の strict xfail は現状維持（C8 を入れないため）。
- `.planning/` と `specs/` の残り（凍結した履歴）を書き換えること — R1(a)・P1(a)。
- 英訳工程を `mirror.sh` に組み込むこと — 「(a) 現行運用」。
- 公開ミラーへの push、公開タグ、バージョン番号の更新・リリース。
- 救済に設定トグルを足すこと（N2）。
- 先頭が小文字の入力（`kAnji`）の挙動を変えること（E4）。

## Constraints

- 検証の安全: 「`dbus-run-session`は…**使用禁止**」、「ユーザーの実デスクトップfcitx5設定を書き換えない」、D-156「`~/.config/fcitx5` には一切書き込まない」。E2E と RSS 計測は `e2e/conftest.py` の隔離ハーネス（自前 dbus-daemon、servicedir なし、専用 HOME/XDG、DISPLAY・WAYLAND_DISPLAY は unset）だけで行う。
- 言語: 文書・モノレポのコミットメッセージは日本語。公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコメントは英語（「憲章を公開サブツリーは英語に直す（fix-doc）」）。`e2e/` は日本語のまま。Path が付ける件名の接頭辞（`build:` など）は英語のまま。
- 公開: 「(a) 現行運用」— モノレポは日本語のまま、ミラーへ出す直前に `pub/<name>` を英訳で作り直す。「(b) ship 後に --push なしで試す」— ship 後の手作業として `tools/mirror.sh` を `--push` なしで試し、結果を記録する。成功基準には入れない。
- integration: 「基本的にはpull-request」。define 承認後・build 前に `pipeline_state.py configure-integration --mode pull-request` で設定する。PR の取り込みは merge commit（squash 不可）。origin は private の GitHub.com、`gh` は認証済み。
- 本家 kiyoka/sekka は判断材料であり準拠対象ではない（v1.2 以降）。
- 既存のテストの判定を弱めない（N3）。時間に依存する挙動は時刻を引数で受け取る（RETROSPECTIVE の教訓）。
- コミットは Conventional Commits（ルート CI の commitlint）。

## Current state (brownfield only)

- **What exists**: Rust 2021 の `libsekka` 0.6.0（C ABI 30 関数、状態機械 `context.rs`、ローマ字・候補・あいまい検索・mmap のマスター辞書・sled のユーザー辞書）と、それを fcitx5 の UI に写す C++20 の薄いアドオン `fcitx5-sekka` 0.6.0。Nix flake の開発環境、pytest + jeepney の隔離 E2E。v1.0〜v1.5 を GSD Core で出荷済み（v0.6.0 タグ）。
- **Must not break**: 大文字の位置で変換の種類を決めるモードレスの操作モデル（`kanji`／`Kanji`／`kanJi`／`OkonaU`）、`AU`→合う、`/` 区切り、リアルタイムガイド（30秒・Ctrl-G・フォーカス喪失で止まる）、MRU 学習、Ctrl-R 登録、Alt 素通し、確定の遅延。cargo 508（1 ignored）・ctest 85/85 の全緑、strict xfail 1件。
- **Doc-vs-code rulings**: DOCS-AUDIT の User rulings 表のとおり。1・2・3・4・5・6・11〜17・21・22 は fix-doc、7・8・9・10・18・19・20 は accept-drift（凍結した履歴）、コメント言語は fix-doc（憲章を直す）。原文: 「R1-R7: 全部 recommended」「P1-P2, E1-E8, N1-N4: 全部 recommended」「憲章を公開サブツリーは英語に直す（fix-doc）」。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- E2E を Path の検証 sidecar（使い捨て worktree）で回すには、そこで `libsekka` の cinstall と `fcitx5-sekka` のビルドを行い、conftest の鮮度チェックを通す必要がある。inspect では回していない。
- 語幹が「かなを作るか」の判定が `romaji.rs` の変換規則（単独 `n`→ん、促音、`n'`）とずれると、E1・E2 の境界で誤判定する。
- GUIDE-05 の最大値 assert（SC9）は、マシンの負荷で揺れて偽の赤になりうる。
- 辞書の再生成（SKK-JISYO.L）と RSS の実測は環境に依存し、ネットワークや辞書ファイルの有無で測れない可能性がある。

## Open questions

- [RESEARCH] `e2e/` の pytest を Path の検証 sidecar で、隔離を保ったまま回す具体的な手順（ビルド・環境変数・所要時間）。
- [RESEARCH] `romaji.rs` で「完成したかなが1文字以上か」を判定する最小の方法（既存の `romaji_to_kana`／バッファ判定の再利用で足りるか）。
- [RESEARCH] SKK-JISYO.L からの辞書再生成と RSS 計測が、このマシンでオフラインで行えるか。

## Corrections
