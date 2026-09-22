# Phase 2: コア変換フロー検証 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-22
**Phase:** 02-core-conversion-flow
**Areas discussed:** 検査経路の分担、合否の観測点、成功基準の改訂、辞書と再現性

**前提:** 既存の `02-CONTEXT.md`（2026-09-19 作成）は Phase 1.2〜1.4 より前のもので、
D-04 / D-06 / D-07 が `DeleteSurroundingText` による確定語削除と「Ctrl-J 即確定」を前提に
していた。「更新する」を選択して全面改訂した。

---

## 既存 CONTEXT.md の扱い

| Option | Description | Selected |
|--------|-------------|----------|
| 更新する | 既存の決定を引き継ぎつつ、Phase 1.2〜1.4 で変わった前提に合わせて議論し直し書き換える | ✓ |
| 中身を見る | 既存の CONTEXT.md を表示してから判断する | |
| スキップ | 議論せず既存のまま `/gsd-plan-phase 2` へ進む | |

**User's choice:** 更新する

---

## ペンディング todo の扱い

| Option | Description | Selected |
|--------|-------------|----------|
| 据え置く | 3件とも frontmatter どおり Phase 3 / 4 のままにし、「見たが折り込まない」として記録する | ✓ |
| 折り込むものを選びたい | どれかを Phase 2 のスコープに入れる | |

**User's choice:** 据え置く
**Notes:** 照合スコアはいずれも 0.2（キーワード "phase" のみの弱一致）。`suggested_phase` は
Phase 3 / 4 / 4。CONTEXT.md の `<deferred>` § Reviewed Todos に理由付きで記録した。

---

## 検査経路の分担

### Q1: E2E 検証をどの経路で組むか

| Option | Description | Selected |
|--------|-------------|----------|
| 二段構え | ヘッドレス DBus で自動化しつつ、見え方とフォーカス挙動は GUI 手動 UAT | |
| GUI 実機に一本化 | 実コンポジタに繋ぐ fcitx5 だけを使う。毎回実 fcitx5 を停止する必要あり | |
| ヘッドレスに一本化 | DBus 経路だけで完結。waylandim 固有の挙動は検証対象外になる | ✓ |

**User's choice:** ヘッドレスに一本化

### Q2: ヘッドレスで触れられない waylandim 固有の挙動（D-14/D-15/D-16）の扱い

| Option | Description | Selected |
|--------|-------------|----------|
| 01.2 で検証済みとする | `01.2-VERIFICATION.md` で SC3/SC4 とも実機 VERIFIED、`focus_policy_test.cpp` で固定済み | ✓ |
| Phase 5 へ送る | fcitx5 統合・設定検証で GUI 手動 UAT をまとめて行う | |
| Phase 2 末尾に1本残す | 自動テストが通ったあと、見え方だけ目視する手動 UAT を1本置く | |

**User's choice:** 01.2 で検証済みとする
**Notes:** 裏取りとして `01.2-VERIFICATION.md` の成功基準表（SC3 / SC4 とも ✓ VERIFIED）と
`fcitx5-sekka/test/focus_policy_test.cpp` の GoogleTest 3件を確認した上で提示した。

### Q3: 隔離環境の立ち上げをどこに置くか

| Option | Description | Selected |
|--------|-------------|----------|
| pytest fixture に Python で直書き | `e2e/conftest.py` が subprocess で dbus-daemon と fcitx5 を起こし teardown で回収 | ✓ |
| shell スクリプトを e2e/ に取り込む | `/tmp/sekka-uat/start.sh` を版管理し fixture から呼ぶ | |
| 両方置く | ヘッドレス fixture と GUI 起動スクリプトを並べて置く | |

**User's choice:** pytest fixture に Python で直書き

### Q4: 実 fcitx5 との並走と安全ガード

| Option | Description | Selected |
|--------|-------------|----------|
| 並走を許し不変条件を assert する | バス・HOME・XDG_*・WAYLAND_DISPLAY/DISPLAY を fixture 先頭で検証し、崩れたら fcitx5 を起こさず失敗 | ✓ |
| 実 fcitx5 が動いていたら中止 | 既存 start.sh と同じ保守的ガード。テストのたびにデスクトップの日本語入力を止めることになる | |

**User's choice:** 並走を許し不変条件を assert する

---

## 合否の観測点

### Q1: 大文字規則4パターンの合格判定をどこで取るか

| Option | Description | Selected |
|--------|-------------|----------|
| CommitString まで見る | Ctrl-J のあと1キー追加でコミットを発火させ、CommitString の中身で判定。preedit も併せて assert | ✓ |
| preedit だけで判定 | Ctrl-J 直後の UpdateFormattedPreedit だけを見る | |
| 独立した2テストに分ける | 「preedit に出る」と「1回だけコミットされる」を別テストにする | |

**User's choice:** CommitString まで見る
**Notes:** preedit だけの案は「変換は正しいのにコミットされない」種の不具合
（`flush_last_commit` の抜け）を見逃すため退けた。

### Q2: D-16/D-17（候補ウィンドウが出ない）と D-12（キー転送）の押さえ方

| Option | Description | Selected |
|--------|-------------|----------|
| 全テスト共通の不変条件 | fixture が UpdateClientSideUI と ForwardKey を常時記録し、どのテストでも検証 | ✓ |
| 専用テストを立てる | それぞれにテストを割り当て、他のテストは見ない | |
| 候補だけ不変条件化 | 候補ウィンドウの有無は共通、ForwardKey は専用テスト | |

**User's choice:** 全テスト共通の不変条件

### Q3: 選び直しモードの候補列をどこまで assert するか

| Option | Description | Selected |
|--------|-------------|----------|
| 先頭数件と順序の性質だけ | 第1候補とグループ順が崩れていないことだけ見る。辞書やあいまい検索のゆらぎで壊れない | ✓ |
| 全列をゴールデン固定 | UpdateClientSideUI の候補列を丸ごと期待値にする | |
| 候補列は見ない | ウィンドウの開閉と選択位置の移動だけ見て、中身は cargo test に任せる | |

**User's choice:** 先頭数件と順序の性質だけ
**Notes:** 並びの規則そのものは `libsekka` の cargo test ゴールデンテストが既に固定している
（01.3-01 で実測値を期待値にした経緯がある）。

---

## 成功基準の改訂

### Q1: ROADMAP Phase 2 の成功基準をどうするか

| Option | Description | Selected |
|--------|-------------|----------|
| 今のうちに書き換える | SC1/SC3/SC4 を 1.2〜1.4 準拠の文言へ改訂する（Phase 01.3 の D-30 と同じやり方） | ✓ |
| 検証での食い違いとして扱う | ROADMAP は触らず、落ちたものを仕様との食い違いとして報告する | |
| CONTEXT に読み替え表だけ置く | ROADMAP はそのままにし、対応表を CONTEXT に置く | |

**User's choice:** 今のうちに書き換える
**Notes:** 「物差しを作りながら目盛りを動かす」のを避けるのは Phase 01.3 を挿入した理由そのもの
（ROADMAP §Phase 01.3 Background）。

### Q2: 01.3 の記号・数字の入力形を E2E に含めるか

| Option | Description | Selected |
|--------|-------------|----------|
| 含める | 分岐3/4/6 を自動テスト化し ROADMAP SC に1項目追加する | ✓ |
| 文字キー分類だけ含める | D-12 の分類だけ E2E で押さえ、候補の中身は cargo test に任せる | |
| 含めない | 大文字規則4パターンと選び直しに絞る | |

**User's choice:** 含める
**Notes:** いずれも FR-003 の範囲内で、01.3 の UAT は手動一回きりのため回帰が効いていない。

---

## 辞書と再現性

### Q1: E2E が引くマスター辞書

| Option | Description | Selected |
|--------|-------------|----------|
| テスト用ミニ辞書を生成 | 小さな SKK ソースを e2e/ にコミットし、fixture が sekka-dict-tool で毎回変換する | ✓ |
| フル master-dict.db | 62MB の実辞書を引く。本番に近いが git 管理外で環境依存になる | |
| 両方（ミニ主・フルはスモーク） | ミニで assert し、フル辞書があれば4パターンだけ追試する | |

**User's choice:** テスト用ミニ辞書を生成

### Q2: ユーザー辞書の隔離粒度（01.4 で学習が効くため）

| Option | Description | Selected |
|--------|-------------|----------|
| テストごとに使い捨て | テスト毎に新しい HOME と空のユーザー辞書を作り fcitx5 も起こし直す | ✓ |
| セッション1回起動し辞書だけ消す | fcitx5 は使い回し、辞書再読み込みに頼る | |
| クラス単位で使い捨て | 速さと隔離の中間。クラス内のテスト間には学習が漏れる | |

**User's choice:** テストごとに使い捨て
**Notes:** セッション使い回し案は辞書の再読み込み経路（commit `9d565cc` で直したばかりの箇所）に
依存するため退けた。

### Q3: 同一セッション学習（01.4）を Phase 2 の E2E に含めるか

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 4 に留める | FR-012 は Phase 4 の担当。ハーネスは Phase 4 が学習テストを足しやすい形にしておく | ✓ |
| 回帰用に1本だけ含める | 01.4-UAT の手動検証を自動テスト1本にする（SC には入れない） | |
| Phase 2 で見る | 学習の振る舞いを検証対象に入れ ROADMAP SC にも追加する | |

**User's choice:** Phase 4 に留める

---

## Claude's Discretion

- SC2（E2E 遅延 100ms 以下）の計測区間と計測回数・統計の取り方（遅延コミットでは
  `ProcessKeyEvent`(Ctrl-J) → `UpdateFormattedPreedit` が自然。旧 CONTEXT の「`CommitString`
  受信まで」は成立しない）
- ミニ辞書に入れる語彙の範囲（必須エントリを満たした上での追加分）と SKK ソースの配置
- pytest のマーカー構成、キー送信・シグナル待ち受け・期待シグナル列のヘルパー設計
- fcitx5 をテストごとに起こし直す際の起動待ち合わせ方法とタイムアウト値
- 仕様と実装の食い違いを見つけたときは 1.2〜1.4 改訂版の `spec.md` / `data-model.md` /
  `contracts/` を正とし、実装側を不具合として修正する
- `flake.nix` の devShell への python3・jeepney・pytest 追加の書き方

## Deferred Ideas

- 本家 Sekka の未採用機能（リアルタイム候補表示、sticky-shift、`=` フレーズ検索、
  `` ` `` / `+` の送り仮名マーカー、Ctrl-R 語彙登録、数字＋単位の変換）— 01.1 / 01.2 / 01.3 の
  Deferred に記録済み
- fcitx5 上流への issue 報告（`WaylandIMInputContextV2::commitStringDelegate` の `ic` 破棄）
- GUI（実コンポジタ接続）での見え方の目視確認 — Phase 5 が実機を触る際に自然に再確認される見込み
- ペンディング todo 3件（`get-candidates-count-mismatch` → Phase 3、
  `record-selection-lost-update` → Phase 4、`merge-candidate-learn-pair-asymmetry` → Phase 4）
