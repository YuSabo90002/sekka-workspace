# Patch Findings

Reviewed HEAD: 6f098762ec94fba9fb7da07178ec6dc09ec71934
State: ship/blocked

## Findings

### P001 — SC4 のプリエディットに下線が無く、手順書の記録欄と準備5が実機に合わない

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC4
- **Evidence**: surface の Walkthrough の行 SC4-2 が手順書に書いた期待を満たさない: プリエディットに下線が無く、未確定の文字と確定した文字の見分けがつかない（エンジンが `UpdatePreeditText` の IBusText に空の IBusAttrList を送る）。あわせて、E9 の証拠の置き場所である手順書の記録欄が空で、N4 の「入れる前の設定」の記録も空。準備5のマスター辞書の確かめ方（journalctl）は実機で使えない。
- **Fix direction**: パッチの task を1つ立てる。(1) SYNTHESIS.md:60 の決定を利用者の裁定どおりに改め、`ibus-sekka/src/ibus_text.rs` でプリエディットの IBusText に下線の IBusAttribute を1つ付ける（`("IBusAttribute", {}, type=1 underline, value=1 single, start_index=0, end_index=プリエディットの文字（コードポイント）の数)`、シグネチャ `(sa{sv}uuuu)`。確定の `CommitText` は属性なしのまま、空のプリエディットは属性なし）。(2) ibus-sekka の単体テストで属性の型・値・範囲（`漢字` で end 2、`kanj` で end 4）を縛り、`e2e-ibus/` に `UpdatePreeditText` の属性を読んで下線1つ・0〜文字数を確かめるテストを足す（N2 の否定の検査はそのまま）。(3) `ibus-sekka/docs/manual-check.md` の準備5を直す: ibus-daemon はエンジンの標準エラーを捨てるので、`pgrep -f ibus-engine-sekka` の pid の `/proc/<pid>/maps` で `master-dict.db` のパスを見る形にし、`tools/tests/test_ibus_manual_check.py` も合わせる。(4) 作者の記録（E9-1・SC4-1〜3・SC5-1〜3 の合否、日付・コミット・nixpkgs の rev・ibus と GNOME の版・マスター辞書のパス・気づいたこと）と、N4 の「入れる前の設定」の2項を記録欄に書き、外す手順を行った結果も残す。(5) パッチの land の後、作者が VM で SC4-2 を打ち直して下線付きのプリエディットを確かめ、記録欄と milestone の PR のコメントの両方に載せる。
