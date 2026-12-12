# Synthesis — settings-and-sands (M026)

<!-- Milestone mode (Lane: milestone). ROADMAP.md の M026 に Open questions が無いので research・decide は
     走らせず、program の .project/SYNTHESIS.md の決定と CHARTER・ROADMAP・INTENT から Settled だけを写した。 -->

## Settled

- 設定ファイルと設定のダイアログ — `%APPDATA%\Sekka\config.json`（UTF-8 の JSON、serde_json）に fcitx5-sekka の8項目を置き、既定値は fcitx5-sekka と同じ。キーは fcitx5 と同じ文字列の書き方で、libsekka に足す読み取り関数で (keysym, modifiers) にする。読むのはサーバだけで、TIP は候補の配置などをサーバの応答で受け取る。ダイアログは Rust の別の exe（`embed-resource` の `.rc` のダイアログリソースと `DialogBoxParamW`）で、一時ファイル＋置き換えで保存し、パイプでサーバに読み直しを送る。サーバは全 context に既存の設定関数と足した関数で当て直す（fcitx5-sekka の `reloadConfig` の型）。キーの欄は「キーを押して設定」の捕捉を自前で作る。スタートメニューの入口は M027（program SYNTHESIS「設定ファイルと設定のダイアログ（すぐ効くこと）」、ROADMAP M026、INTENT N5・N7・E13〜E15）
- キーを送り返せないことへの対応 — その場の転送は本番段の pfEaten=FALSE のまま。離しの時点の転送（SandS の Space の単独タップ）は、libsekka に足す設定（既定は off、fcitx5-sekka は使わない）を Windows で on にし、libsekka が転送の代わりに文字として確定キューに出す（`type_sticky_key` の `commit_alt_passthrough_char` と同じ考え方）。Test 段の問い合わせ（`query_key_event` の写し）にも設定を渡して答えを揃える。SendInput は使わない。テキストでない場所での Space タップの差は受け入れる。milestone の最初にメモ帳と Edge で Space タップが Linux と同じかを確かめる（program SYNTHESIS「キーを送り返せないことへの対応」・「OnTestKeyDown への答え方」、INTENT 問い 1 (a)・E6・E7・N4）
- キーの文字列の読み取り — fcitx5 の書き方（修飾 `Control`・`Alt`・`Shift`・`Super` を `+` でつなぎ、キー名は xkb の名前）を読む。受ける名前の範囲は `keysym_from_windows_key` の表で読み替えられるキー全部。読めない文字列は不正（INTENT 問い 4 (a)・E9）
- 判断の置き場所と C ABI — 判断は libsekka、C ABI は足すだけで既存の関数の形を変えない。設定関数は「1 で適用、0 で不正値」の戻り値の型に倣い、`# Arguments`・`# Returns`・`# Safety` の doc と `catch_unwind` を付ける（program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」、憲章の FFI 境界規約、CHARTER veto 2・3、INTENT N6）
- 不正な値の知らせ — ダイアログは不正な値を保存しない。サーバは読み込み・読み直しで見つけた不正値（項目ごと、壊れた JSON は全項目）を既定値に戻し、接続中の TIP にプロトコルで送る。TIP は M023 の知らせのポップアップ（owned window、フォーカスを奪わない、日本語の1行、約5秒）に1回出し、直すまで同じ知らせを繰り返さない。ファイル・ログ・ネットワークに出さない（憲章 III の Windows のエラーの伝え方、INTENT 問い 2 (a)・SC5・N2・N3）
- 辞書のパスの変更 — 読み直しで開き直し、開けなければ前の辞書のまま続けて知らせる。開き直しを owner スレッドの列に積むと打鍵の上限 100ms を超えうる（LESSONS 024）ので、打鍵を待たせない形を plan で選ぶ（INTENT 問い 5 (a)・E4）
- プロトコル — JSON の名前付きパイプ、版 4 に上げて読み直しの要求・候補の配置・接続中の知らせを運ぶ。版の不一致は `Response::Error` で TIP は M023 の知らせに落とす。手順書に TIP（x64・x86）とサーバを入れ替える順を書く（M024・M025 の版上げの形、INTENT 問い 3 (a)・E16）
- 候補ウィンドウの描き方 — TIP のプロセスの中の自前の Win32 のポップアップ（GDI、DPI を宣言しない、`EVENT_OBJECT_IME_*`、`ITfCandidateListUIElement`）。横並びは描画・寸法・クリックの当たり判定を横にも作り、libsekka の候補・ページ・ラベルをそのまま写す（program SYNTHESIS「候補ウィンドウの描き方」、M024 の決定、INTENT E11・N1）
- ビルドの場所と Windows の CI — `windows-latest` が正。`+crt-static`、C ランタイムの import の検査、`[patch]` で手元の libsekka、i686 は TIP の build・clippy・import の検査。新しい exe も Linux の `cargo test --workspace` と手元の clippy を通す（imm-probe の非 Windows の分岐に倣う）（program SYNTHESIS「ビルドの場所と Windows の CI」、M025 の決定）
- 自動テストの方法 — `capi.rs` の単体テスト、windows-sekka の単体テスト（設定の読み込み・ポップアップのヒットテスト）、実のサーバにパイプで打鍵列を流す統合テスト（設定の読み込み・読み直し・不正な値・SandS・sticky shift）。TSF のテスト用ホストはゲートに入れない（program SYNTHESIS「自動テストの方法」、憲章 II、M023 の前提 A7）
- 手確認 — 手順書（`windows-sekka/docs/manual-check.md`）の打鍵と期待結果の表と記録欄。結果は作者の報告をもとに手順書の記録欄（md）に書く（M025 の作者の指示、INTENT Constraints）
- 設定の文書 — `windows-sekka/docs/` の日本語の文書に設定ファイルの書き方と8項目を書く。日英の README は M028（INTENT 問い 6 (a)）
- 版 — 版上げしない。libsekka 0.14.0 は未公開なので足す関数はそのまま 0.14.0 に入り、依存タグ v0.13.0 は M028 で上げる（INTENT 問い 7 (a)、ROADMAP M028）
- 文書の直し — 憲章の windows-sekka の記述を x64 と x86 の TIP に直す（DOCS-AUDIT #1〜#3、PATCH 6.2.2、承認は PR のコメント）、`CLAUDE.md` の構成の表を直す（#4）。#5・#6 は accept-drift（INTENT Current state）
- 成功基準 — ROADMAP M026 の基準 1〜6 を、define の裁定を足して INTENT の SC1〜SC6 に写した（INTENT.md）

## For the planner

- **Wave-1 blockers**: Space の単独タップを文字の確定で出す方式がメモ帳と Edge で Linux と同じ結果になるか（program SYNTHESIS confidence medium）。libsekka の設定と TIP の確定の経路を先に作り、使い捨てのブランチの Windows の CI の artifact で作者が仮想環境で確かめる。否ならキーの送り返しの決定を作り直す（NEEDS-USER）。`embed-resource` が Linux の `cargo test --workspace`・clippy と Windows の CI の両方で通るかも早い wave で確かめる。
- **Walking skeleton**: サーバが `config.json` を読んで変換キー・SandS を context に当て、ダイアログで変えて保存すると読み直しが届いて、メモ帳で次の打鍵から新しい変換キーで変換できる。
- **Pitfalls → tasks**: 設定のフラグを `query_key_event` の写しに渡し忘れて Test 段と本番段の答えがずれる; 押しの時点の転送まで文字にして Tab・Enter が Linux と違う結果になる（E6）; 辞書の開き直しを owner の列に積んで打鍵が 100ms を超える（LESSONS 024）; プロトコルの版を上げて古い TIP が黙って失敗する（E16）; 不正な値を黙って戻す（N3）; TIP が設定ファイルを読む（N5）; 横並びのクリックを y 座標のまま引く（E11）; Windows の CI の結論の前に wave を pass にする（LESSONS 024）; 手確認の期待を空のユーザー辞書の固定の語で書く（LESSONS 024）。

## User rulings

- define の確認 → 「承認（問い1〜7・#1〜#6・E1〜E16・N1〜N8 はすべて推奨どおり）」（2026-12-11、INTENT C1）

## Still unknown

- Space の単独タップの文字の確定がメモ帳と Edge で Linux と同じになるか — milestone の最初に作者が確かめる（否なら NEEDS-USER）
- 変換キーにアプリのショートカットと競合するキーを選ばれたときの扱い（憲章 III の Windows での意味） — N7 の範囲で扱い、それ以上は accept risk
