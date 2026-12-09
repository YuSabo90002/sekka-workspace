# Patch Findings

Reviewed HEAD: c46e51396da34024643d86868ad792d98e0781b1
State: ship/blocked

## Findings

### P001 — 手順書と INTENT の E7 の期待が libsekka の動きと食い違う

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC5
- **Evidence**: insufficient spec evidence: E7 手順書の行 E7 の期待（と INTENT の E7 の Detail）が「あいう の後に Tab」で、libsekka の実際の動き（Ctrl-J 無しでは `aiu` を確定してから Tab を転送）と食い違うため、作者の観察（`aiu` の後に Tab、順序は正しい）を書かれた E7 の check の合とは判定できない。SC5 のほかの行（SC5-1〜SC5-4、E6、N7）は合。
- **Fix direction**: `windows-sekka/docs/manual-check.md` の行 E7 の期待を「`aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない）」に直す（手順の文も「Ctrl-J を押さないので aiu はローマ字のまま確定する」旨を添える）。INTENT の E7 の Detail も、E11 の訂正と同じ define の訂正で同じ意味に直す。直した期待に対して作者が行 E7 の合否を記録欄に書き直し PR に貼る（コメント 7521521714 の観察は直した期待と一致するので、同じ観察の再確認でよい）。

### P002 — UAC が切れた環境で TIP がサーバを起こさない

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC6
- **Evidence**: SC6-3 否。UAC が切れた（昇格の種類が既定の）環境では、利用者が普通に開いたアプリの TIP も High で動き、E11 の起動判定がサーバを起こさないため、メモ帳から打ち始めてもサーバが起こされず変換できるようにならない。
- **Fix direction**: 利用者の裁定「(b)」を define の訂正で INTENT の E11 に入れたうえで（このレビューでは適用しない）、TIP の起動判定をトークンの昇格の種類も見る形に直す: `launch.rs` で `GetTokenInformation(TokenElevationType)` を読み、`may_start_server` を「AppContainer でなく、Medium、または High でも昇格の種類が `TokenElevationTypeDefault`」なら起こし、`TokenElevationTypeFull`（管理者として実行）・Low・AppContainer は起こさない形にする。`start_policy.rs` の `e11_` テストに High + Default は起こす・High + Full は起こさないの行を足す。直した artifact で作者が UAC の切れた VM で SC6-1〜SC6-3 を取り直し、記録欄に書いて PR に貼る。
