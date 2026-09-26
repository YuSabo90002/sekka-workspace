---
id: rss-20mb-constraint-interpretation-for-full-dictionary
created: 2026-09-23
source: 03-06
severity: info
status: completed
suggested_phase: 5
origin: "03-04-SUMMARY.md（RSS実測記録）/ 03-06-PLAN.md Task 1（棚卸し）"
related_threat: null
completed: 2026-09-26
completed_in: 05-04
---

# フル辞書ロード時のRSSがPROJECT.mdの20MB制約を超過している。総RSSかanonymousのみかの解釈が未確定

## 問題

`.planning/PROJECT.md` §Constraints は次のように定める:

> RSS 20MB以下

Phase 3（03-04）の実機実測で、フル辞書（175,789キー・21,741,302バイトの単一ファイル）を
mmapした状態のfcitx5プロセスのRSSは次のとおりだった（`e2e/test_full_dict_latency.py`の
`_rss_breakdown`ヘルパー、`/proc/<pid>/smaps_rollup`から算出）:

| 内訳 | 値 |
|---|---|
| 合計RSS | **28,628kB** |
| file-backed（mmapされたページ） | 12,924kB |
| anonymous（ヒープ等） | 15,704kB |

合計は20MBを**超過**している。ただしfile-backed分（マスター辞書のmmapページ）は
メモリ圧迫時にOSが回収可能であり、anonymous分のみなら15,704kB（約15.3MB）で
20MB以下に収まる。

## なぜ今は処置していないか（D-87の決定）

Phase 3のdiscuss（`03-CONTEXT.md` D-87）は、この数値を**測って記録するだけに留め、
Phase 3の合否判定には加えない**と決めた。理由は以下のとおり:

- マスター辞書は21MBの単一ファイルをmmapしている。mmapはファイルバックドであり、
  触ったページ分（二分探索が実際にアクセスした範囲）しかRSSに乗らない
- メモリ圧迫時にはOSがfile-backed分を回収できる。sledのような書き込みバッファを
  持つ構造と異なり、mmapされた読み取り専用ファイルは「メモリを恒久的に消費している」
  とは言い切れない
- RSS 20MBはROADMAP Phase 3のSuccess Criteria（1〜6）に含まれておらず、SC-006系
  （fcitx5全体の起動を遅延させない、Phase 5の担当）に近い制約である

このため03-04・03-06とも合否判定としては緑のまま閉じている。ただし
「20MB制約に対して実測値が超過している」という**事実そのものは未処置**であり、
記録に留めたことと制約が満たされているかどうかの判断は別問題である。

## 踏む条件・実害

現時点では実害は観測されていない（フル辞書での変換遅延・候補生成いずれも
100ms未満、CONTEXT.md実測参照）。ただし将来、より大きな辞書（例: Wikipedia
コーパス統合、v2のDICT-V2-01/02）を載せる場合、file-backed分が線形に増え、
「回収可能だから問題ない」という前提が崩れる可能性がある。

## 直し方の方針（Phase 5が判断すること）

1. **PROJECT.mdの「RSS 20MB以下」が何を指すかを確定する。** 選択肢:
   - (a) 合計RSSを指す → 現状は超過しており、mmapの使い方自体を見直す必要がある
     （辞書サイズの上限、ストリーミング検索、トライ最適化。いずれも
     `.planning/codebase/CONCERNS.md`「Scaling Limits」に既出の対症療法）
   - (b) 実質的なメモリ消費（anonymous分）を指す → 現状（15,704kB）で制約内に収まる。
     file-backed分は「ディスク上のファイルのキャッシュ」であり、プロセス固有の
     消費とは区別できるという解釈
2. **起動時間検証（Phase 5、ROADMAP SC-006）と合わせて測る。** 03-04の実測値
   （ウォーム定常・コールド初回・RSS内訳）はPhase 5が参照できるよう
   `03-06-SUMMARY.md`の実測値まとめ節に集約済み
3. 解釈を確定したら、`.planning/PROJECT.md` §Constraintsの「RSS 20MB以下」の
   記述を曖昧さの無い形（例: 「anonymous RSS 20MB以下」）に改訂することも
   併せて検討する

## 関連ファイル

- `e2e/test_full_dict_latency.py` — `_rss_breakdown`ヘルパー（記録専用、assertなし、D-87）
- `.planning/phases/03-dictionary-fuzzy-search/03-04-SUMMARY.md` — 実測値の原記録
- `.planning/phases/03-dictionary-fuzzy-search/03-CONTEXT.md` D-87 — 記録のみとした決定と根拠
- `.planning/PROJECT.md` §Constraints — 制約の原文（「RSS 20MB以下（SC-006）」）

## 決着（Phase 5 / D-120）

「直し方の方針」が挙げた選択肢 (a)（合計RSSを指す）と (b)（anonymous分を指す）の
**どちらも選ばず**、`.planning/PROJECT.md` §Constraints からRSS上限の記述自体を
取り下げた。これはユーザー判断である。解釈を確定するより、D-87の「測って記録に
止める。合否にはしない」という扱いを恒久化する方が、将来辞書サイズが変わるたびに
解釈を再確認する必要がなく筋が良いと判断した。

計測自体は続く。`_rss_breakdown`（`e2e/test_full_dict_latency.py`、assertなしの
記録専用ヘルパー）はそのまま残し、Phase 5で新設した `e2e/test_startup_timing.py`
の `test_初回アクティベート時間とRSS内訳を記録する`（`@pytest.mark.record_only`）
が同じ内訳をミニ辞書に対して測って記録する。

`specs/001-fcitx5-sekka-impl/spec.md` にはRSSに関する記述が無いことを確認した
（`grep`で該当なしを確認）。したがってspec側の改訂は不要である（D-120が明記した
とおり）。

将来v2で辞書を拡大する場合（`DICT-V2-01`／`DICT-V2-02`）は、メモリ上限の議論を
改めて立てる必要がある。`.planning/codebase/CONCERNS.md` §Scaling Limitsは
Deferredのまま残る。
