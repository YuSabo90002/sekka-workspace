# Patch Findings

Reviewed HEAD: 83f2bd347672a59d08b069af96b19fad9fc8b3bb
State: ship/blocked

## Findings

### P001 — SC1 の作者の記録が手順書と PR に無い

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC1
- **Evidence**: 作者の記録が、基準の求める場所（手順書の記録欄と PR）のどちらにも無い。合否は中継の記録だけにあり、M023 の PR #24 のコメント 7549793450 にあたる永続した記録が無い。挙動について、反対を示す証拠は無い。
- **Fix direction**: 作者が、自分のアカウントで PR のコメントに M024 の記録を貼る。貼る先は M024 の CI の draft PR #26（M023 は同じ形の draft PR #24 に貼った）か、統合で作る milestone の PR。中身は、日付 2026-12-10、Windows のビルド 25H2・26200.8037、artifact を取った run https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272（TIP とサーバは同じ artifact。M024-E14 のサーバだけ M023 の版 1）、確かめた表の版（c907897）、M024 の確認の表の20行の合否。その後、そのコメントの ID を引いて final review をやり直す。基準を字どおりに満たすには、手順書の「M024 の記録」欄と「合否」列も埋める必要がある。その場合は、文書だけの patch task が要る（HEAD が変わる）。M023 は PR のコメントだけで pass にした前例がある。どちらにするかは利用者が決める。

### P002 — SC2 の作者の記録が手順書と PR に無い

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC2
- **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無く、中継の記録だけにある。
- **Fix direction**: SC1 と同じ。作者が PR #26（または milestone の PR）のコメントに、M024 の表の20行の合否を含む記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### P003 — SC3 の作者の記録が手順書と PR に無い

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC3
- **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無く、中継の記録だけにある。
- **Fix direction**: SC1 と同じ。作者が PR のコメントに記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### P004 — SC4 の作者の記録が手順書と PR に無い

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC4
- **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無い。held-out の E8・E9 の手確認の行の合否も、中継の記録だけにある。
- **Fix direction**: SC1 と同じ。作者が PR のコメントに、M024-SC4-1・SC4-2・E8・E9 を含む表の合否を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。

### P005 — SC5 の作者の記録が手順書と PR に無い

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC5
- **Evidence**: SC1 と同じ。作者の記録が手順書の記録欄にも PR にも無い。
- **Fix direction**: SC1 と同じ。作者が PR のコメントに記録を貼り、final review をやり直す。字どおりに満たすなら、手順書の記録欄も文書だけの patch task で埋める。
