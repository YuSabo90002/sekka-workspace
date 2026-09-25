# Phase 4: ユーザー辞書・学習機能検証 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-09-26
**Phase:** 4-user-dictionary-learning
**Areas discussed:** 折り込む todo の選択、保存タイミング、再起動検証の形と合否ライン、保存失敗の扱い、lost update の直し方

---

## 折り込む todo の選択（cross_reference_todos）

`todo.match-phase 4` が3件を返した（score: 0.6 / 0.2 / 0.2）。

| Option | Description | Selected |
|--------|-------------|----------|
| `record-selection-lost-update` | major。`record_selection` の read-modify-write が非アトミックで加算が1回分失われる。todo 自身が「実害が観測できるのは Phase 4 以降」「Phase 4 で併せて直すのが自然」と書いている | ✓ |
| `merge-candidate-learn-pair-asymmetry` | info。コード変更不要で doc コメントと data-model.md への追記のみ | |
| `rss-20mb-constraint-interpretation` | info。`suggested_phase` は 5。学習・永続化とは無関係 | |

**User's choice:** `record-selection-lost-update` のみ折り込み

---

## 保存タイミング

**議論の経過:** 最初の提示で「sled の500ms周期」を前提なしに選択肢へ入れてしまい、ユーザーから
「500ms周期ってなんの仕様の話？」「500ms周期を私把握していない」と差し戻された。sled crate
（`sled-0.34.7/src/config.rs:238` の `flush_every_ms: Some(500)`）の既定値であり Sekka の仕様でも
本家の仕様でもないこと、`sled::open()` を素で呼んだ結果ついてきていることを説明し直した。

続いて「フェーズ4って何の検証？」と訊かれ、マイルストーン全体（Phase 2〜5 = 実装済みコードの
実機検証）における Phase 4 の位置づけと、なぜ検証フェーズで実装（`save_dictionaries` のスタブ埋め）
が必要になるのかを説明した。

その上で進め方を問い直した。

| Option | Description | Selected |
|--------|-------------|----------|
| 先に実機で現状を見る | 保存タイミングを今決めず、現状のまま再起動して学習が残るかを実測してから①②③を選ぶ | ✓ |
| 保存タイミングの議論を続ける | ①確定ごとに同期flush（本家準拠）/ ②`SekkaEngine::save()` の override だけ / ③ハイブリッド から先に決める | |
| 別のところから始める | 再起動検証の形から話す | |

**User's choice:** 先に実機で現状を見る（→ D-98）
**Notes:** 前提を説明しない質問は2度差し戻された。調査結果を先にテキストで示してから訊く規律が
必要だったことの記録。

---

## 再起動検証の形と合否ライン

### 検証の土俵

| Option | Description | Selected |
|--------|-------------|----------|
| 自動E2E＋実GUI UAT の両方 | pytest E2E を本体（fixture の1テスト1起動制限を開ける工事を含む）とし、実 Wayland の候補ウィンドウでの UAT を1回加える。Phase 3 と同じ構成 | ✓ |
| 自動E2E だけ | pytest に閉じる。速いが「DBus では通るが実アプリでは違う」類の事故を見逃す | |
| 手動UAT だけ | 一度見て終わり。回帰テストが残らない | |

**User's choice:** 自動E2E＋実GUI UAT の両方（→ D-99）

### 合否ライン

提示時に「SIGKILL を合否に含めると保存タイミングの決定が実質①に固定される」という結合を明示した。

| Option | Description | Selected |
|--------|-------------|----------|
| graceful は合否、SIGKILL は測るだけ | `fcitx5 -r` と SIGTERM→再起動を合否に。SIGKILL は記録のみ（Phase 3 の D-87 と同じ扱い） | ✓ |
| SIGKILL も合否に含める | 本家と同じ保証レベル。ただし保存タイミングは実質①に確定し、D-98 の「実測してから決める」が無効になる | |
| graceful のみ、SIGKILL は見ない | テストが最小。クラッシュ時にどれだけ消えるかが最後まで分からない | |

**User's choice:** graceful は合否、SIGKILL は測るだけ（→ D-100）

### SC2 の証拠

`libsekka/bin/sekka-dict-tool.rs` が `convert` サブコマンドしか持たず、ユーザー辞書の中身を外から
読む手段が無いことを提示した上で訊いた。

| Option | Description | Selected |
|--------|-------------|----------|
| ダンプ手段を足して中身を検証 | `sekka-dict-tool dump` か専用バイナリを足し、「読み→語→頻度」を直接確かめる。失敗時に「記録が違う」か「並べ方が違う」かを切り分けられる | ✓ |
| 再起動後の候補順だけで示す | 工事ゼロだが間接論法になり、原因を切り分けられない | |
| ファイルの外形だけ見る | 存在・サイズ・mtime＋生バイト列への学習語の出現。新ツール不要だが頻度値が見えない | |

**User's choice:** ダンプ手段を足して中身を検証（→ D-101）

---

## 保存失敗の扱い

D-35（記録の失敗はコミットをブロックしない）と FR-009 / Phase 5 の線引きを先に提示した上で訊いた。

| Option | Description | Selected |
|--------|-------------|----------|
| 戻り値を生かして C++ 側でログ | `save_dictionaries` は契約どおり 0/非0 を返し、C++ は `FCITX_WARN` のみ。入力は止めない。通知は Phase 5 のまま | ✓ |
| D-35 と完全に揃えて黙って無視 | 常に 0 を返したまま。読み取り専用FS・ディスク満杯がログにも残らない | |
| 通知まで Phase 4 でやる | notifications アドオン経由。FR-009 の提示経路は Phase 5（D-65）に割り当て済みでフェーズ境界が二重になる | |

**User's choice:** 戻り値を生かして C++ 側でログ（→ D-102）

---

## lost update の直し方

`user_dict.rs:156-171` のコメントが「Phase 4 で `fetch_and_update` により原子化する予定なので、
どちらの索引追加のフックも落とさないこと」と既に書いていることを提示した上で訊いた。

| Option | Description | Selected |
|--------|-------------|----------|
| sled の `fetch_and_update` | CAS ベースのリトライで read-modify-write を1つの原子操作に。`&self` のまま実現でき、`Dictionary` トレイトの doc コメントの主張と整合する | ✓ |
| 読み単位のロック | `UserDict` 内部に読みごとの Mutex。直感的だがロック表の寿命管理が要り、sled の想定した使い方から外れる | |
| 実機で再現してから決める | 先に回帰テストで取りこぼしを固定し、直し方は実装側の判断に任せる | |

**User's choice:** sled の `fetch_and_update`（→ D-103）

---

## Claude's Discretion

- fixture 工事の具体的な形（assert を外すか、再起動専用の新 fixture を足すか）
- 再起動E2E をミニ辞書とフル辞書のどちらで回すか
- ダンプ手段の形（`sekka-dict-tool dump` か専用バイナリか）と出力フォーマット
- `fetch_and_update` のクロージャ内でシリアライズ失敗をどう扱うか
- SC1（優先提示）の実機検証の範囲。ユーザーは討議領域として選ばなかった
- テスト名・テスト配置の細部

## Deferred Ideas

- 保存タイミングの最終決定（①②③）— D-98 により実測タスクの後に置いた
- 保存失敗のユーザー通知 — FR-009 / Phase 5（D-65）
- 本家の MRU 丸ごと上書き方式への統一 — D-40 で疎オーバーレイ維持と決定済み
- 分岐4/6 での明示的な学習優先ソート — D-38 で併存を是とした
- `sled::Db` の明示的な `close()` — `Dictionary` トレイトへの追加は本フェーズ外
