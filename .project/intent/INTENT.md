# Intent — word-registration-everywhere

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M025 — word-registration-everywhere. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M025. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M025 から導いた。entry の Open questions は None なので、research・decide を経ずに plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Notepad++ の 32 ビット版, AppContainer のストアアプリ

## Summary

Ctrl-R の単語登録を Windows で使えるようにし、x86 の TIP とストアアプリでの動作を整えて、メモ帳・Edge・
32 ビットのアプリ・ストアアプリの間で登録した語と学習が1つのユーザー辞書で共有されることを確かめる。
単語登録の判断は libsekka に既にあるので、登録の状態・読み・プロンプトをプロトコル・サーバ・TIP に通し、
読みは composition に、プロンプトと組み立て中の語（と候補）は自前のポップアップに出す。x86 の TIP を
CI でビルドし、辞書サーバのログオン時の起動を手順書で前倒しする。program「windows-sekka」の3番目の
milestone（ROADMAP.md M025）で、設定は M026、インストーラは M027、公開は M028 に回す。

## Problem

M024 までの Windows 版では、Ctrl-R を押しても登録の状態がプロトコルに無いため、composition に読みでなく
組み立て中の語が書かれ（Ctrl-R の直後は語が空なので composition が終わる）、読みとプロンプトはどこにも
出ない。32 ビットのアプリには TIP が無く、Sekka を選べない。ストアアプリでの動作も実物で確かめていない。
CHARTER の program の成功基準 3（32 ビットのアプリとストアアプリでも単語登録・学習が共有される）を満たす
ための milestone である。

## Users

作者（唯一のメンテナ、日本語話者、Linux と Rust と C++ に通じる）。この milestone の Windows の成果を使うのは
作者が Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）で手で確かめるときだけで、一般の利用者に
配るのは M027（インストーラ）と M028（公開）から。Linux の利用者には何も変わらない。

## Success criteria

1. 仮想環境のメモ帳で、辞書に無い読みを Ctrl-J で変換して Ctrl-R を押すと、読み（composition の中）・プロンプトと組み立て中の語（ポップアップ）が見分けられる形で出て、語を打って確定すると登録が終わり、同じ読みの Ctrl-J でその語が出る。登録の途中の Esc・Ctrl-G で登録が取り消されて元の表示に戻る。登録中にフォーカスを別のアプリへ移すと、何も登録・確定されずに登録が終わり、TIP が終えた composition の読みは消える（アプリが自分で composition を終えた場合に残るのは許す）。そのほかの結果は fcitx5-sekka の README の単語登録の手順と同じ。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
2. メモ帳で登録した語と学習した候補の順が、続けて Edge・Notepad++ の 32 ビット版・選んだストアアプリで同じ読みの Ctrl-J に出る。逆に、ストアアプリと Notepad++ の 32 ビット版で登録した語がメモ帳に出る。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
3. Notepad++ の 32 ビット版と選んだストアアプリで、M023 の成功基準 3 の打鍵表がメモ帳と同じ結果になり、Test 段 TRUE・本番段 FALSE のキー（素通しのキー）も Notepad++ に届く。サーバが動いていない状態で Notepad++ の 32 ビット版で最初に打つと、x86 の TIP が 64 ビットのサーバを起こして変換できる。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
4. 手順書の手順でサーバをログオン時に起動するよう登録した環境で、辞書サーバを止めて起こし直した後と、サインインし直した後に、登録した語と学習した候補の順が残っている（確定から1秒以上待ってから止める）。サインインし直した後、ログオン時の起動（Run）でサーバが起きていれば、最初にストアアプリで打っても最初の打鍵から変換でき、知らせは出ない。Run の起動の遅延の間（サーバが起きる前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない、M023 の SC6 と同じ）。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残し、PR にも貼る。
5. 選んだストアアプリの名前と、それが AppContainer で LPAC でないこと（Process Explorer の Integrity 列が AppContainer で、そのアプリで Sekka の変換ができること。サーバのパイプは AppContainer に ALL APPLICATION PACKAGES〔AC〕だけを許すので、LPAC のアプリはつながれない）、Notepad++ 8.9.9.1 の 32-bit x86 版が32ビットで動いていること（タスクマネージャ）が、手順書と milestone の記録（PR のコメント）に残っている。
6. Windows の CI のジョブ（x86 の TIP の i686 のビルド・clippy・C ランタイムの import の検査と、単語登録と2つのクライアント〔1つは AppContainer の中〕の間の登録と学習の共有の打鍵列を含むサーバの統合テスト）と、Linux の既存の CI のジョブが緑のまま。

## Edge coverage

<!-- 裁定: 「承認（E1〜E14・N1〜N8 は推奨どおり）」（2026-12-10）。 -->

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | empty | held-out | Ctrl-R の直後（組み立て中の語が空）も composition は終わらず読みを保ち、ポップアップはプロンプトと空の語（カーソル）を出す。サーバの統合テスト（登録中の `Output` の読み・プロンプト・語・カーソル）と、TIP の edit の単体テスト（登録中は語が空でも composition を終えない）で縛る |
| E2 | SC1 | idempotency | held-out | 組み立てている途中の Ctrl-R（入れ子の登録）は、いちばん内側の段の読み・プロンプト・語を出し、確定・取消で1段ずつ外へ戻る（libsekka のまま）。サーバの統合テストの打鍵列で縛る |
| E3 | SC1 | empty | held-out | 語が空のまま Enter を押したときと、送り仮名付きの変換で Ctrl-R を押したとき（何もしない）は Linux 版と同じ結果（libsekka のまま）。サーバの統合テストの打鍵列で縛る |
| E4 | SC1 | encoding | held-out | 組み立て中の語のカーソルは libsekka のバイト位置で届き、TIP はポップアップに描くとき UTF-16 の位置に換える（サロゲート対を含む語でもカーソルが文字の間に出る）。M023 の E3 の換算関数の単体テストに語のカーソルの例を足して縛る |
| E5 | SC1 | concurrency | criterion SC1 | 登録中のフォーカスの移動（SC1 に明記: 何も登録・確定せず終わり、TIP が終えた composition の読みは消す。アプリが終えた場合は残ってよい） |
| E6 | SC2 | concurrency | held-out | 2つの接続（1つは AppContainer の中のクライアント）の片方で登録・学習した語が、もう片方の同じ読みの変換に出る。サーバの統合テスト（パイプ越し、AppContainer のプローブを含む）の打鍵列で縛る |
| E7 | SC2 | ordering | criterion SC2 | 学習した候補の順が他のアプリでも同じ（SC2 に明記） |
| E8 | SC3 | boundary | criterion SC3 | Test 段 TRUE・本番段 FALSE の素通しのキーが Notepad++ の 32 ビット版に届く（SC3 に明記） |
| E9 | SC3 | empty | held-out | サーバが居ないとき、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし、x64 の TIP は今のとおり自分と同じフォルダの exe を起こす（AppContainer・Low の TIP は起こさない、M023 のまま）。exe のパスを決める純粋な関数の単体テストで縛り、手順書の行（サーバを止めて Notepad++ の 32 ビット版で最初に打つ）で確かめる |
| E10 | SC4 | idempotency | held-out | サーバの統合テストで、登録・学習の後にサーバを正しく止めて（Shutdown）起こし直すと、登録した語と学習した順が残っている。手確認は確定から1秒以上待ってから止める（sled の背景の書き出し、約 500ms） |
| E11 | SC4 | concurrency | criterion SC4 | サインインし直した後、Run でサーバが起きていれば最初にストアアプリで打っても変換できる。Run の起動の遅延の間の打鍵は英字のまま入り知らせが1回出る（ログオン時の起動、SC4 に明記、C2） |
| E12 | SC5 | none | dismissed | アプリの名前と動作の形（AppContainer・32 ビット）の記録で、扱うデータの形が無い |
| E13 | SC6 | boundary | held-out | i686 の `sekka_tip.dll` も x64 と同じく C ランタイムの DLL を import しない（`+crt-static`）。CI の import の検査を i686 の DLL に広げて縛る |
| E14 | SC6 | concurrency | held-out | プロトコルの版を上げたとき（2→3）、サーバは前の版のクライアントにエラーの応答を返し、TIP は版の違いを M023 の知らせ（つながらない）として見せる（黙って失敗しない）。サーバの統合テストで縛る |

## Prohibitions

<!-- 裁定: 「承認（E1〜E14・N1〜N8 は推奨どおり）」（2026-12-10）。 -->

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | 登録中の候補ウィンドウが候補を並べ替える・絞り込む・省く（libsekka の結果を改変する） | judgment | TIP とサーバが登録の段の候補・ページ・ラベル・読み・プロンプト・語を libsekka の関数の結果のまま写し、並べ替え・絞り込み・独自の文言のコードが無いことを最終レビューがコードで確かめる（憲章 III、CHARTER veto 3） |
| N2 | SC2 | 登録した語・読み・打鍵をファイル・ログ・ネットワークに出す | judgment | TIP とサーバに、ユーザー辞書（sled）への書き込みとパイプ以外の出力（ログ・ファイル・ネットワーク）が無いことを最終レビューが確かめる（M023・M024 の N2 を引き継ぐ） |
| N3 | SC1 | フォーカスの移動や取消で、利用者が確定していない語を黙って登録する・アプリに確定する | criterion SC1 | SC1 の「何も登録・確定されずに登録が終わり」で縛る |
| N4 | SC2 | ストアアプリの中の TIP がファイルやレジストリを読み書きする（パッケージごとの振り替えに当たる） | judgment | TIP に辞書・設定のファイルとレジストリの読み書きが無い（全部サーバ側）ことを最終レビューがコードで確かめる（SYNTHESIS の 32 ビット・ストアアプリの決定）。x86 の TIP が `%ProgramW6432%` の環境変数を読むのは除く |
| N5 | SC6 | libsekka の単語登録の状態機械とユーザー辞書の保存方式を変えて、Linux 版の挙動を変える | judgment | `libsekka/src` の差分に登録の状態機械とユーザー辞書の保存方式の変更が無いことを最終レビューが確かめる（ROADMAP の Scope: out、CHARTER veto 1） |
| N6 | SC3 | x86 の TIP が、利用者や他のプログラムが書き換えられる場所（作業フォルダ・PATH・`%ProgramFiles%` が指す32ビット側の取り違えなど）の exe を起こす | judgment | x86 の TIP が起こす exe が `%ProgramW6432%\Sekka\sekka-server.exe`（管理者だけが書ける 64 ビットの Program Files）の絶対パスだけで、PATH の検索や相対パスを使わないことを最終レビューがコードで確かめる |
| N7 | SC4 | ログオン時の起動の手順が、管理者の権限や他の利用者の設定（HKLM）を要する・変える | judgment | 手順書のログオン時の起動の登録が HKCU の Run だけで、HKLM・サービス・タスクスケジューラを使わないことを最終レビューが手順書で確かめる（HKLM の Run は M027 のインストーラ） |
| N8 | SC5 | 記録に利用者の個人の情報を残す | dismissed | 記録するのはアプリの名前・版・Integrity 列・32 ビットかどうかと Windows のビルド番号だけで、個人の情報を扱わない |

## Scope: in

- プロトコルの版を 3 に上げ、`Output` に登録中かどうか・読み・プロンプト・組み立て中の語とそのカーソルを足す（libsekka の `sekka_context_is_registering`・`_get_registration_reading`・`_get_registration_prompt`・`_get_preedit`・`_get_preedit_cursor_pos`）。サーバは前の版のクライアントにエラーの応答を返す（E14）
- TIP の登録中の表示: composition には読みを書き（語が空でも composition を終えない、E1）、自前のポップアップにプロンプトの行と組み立て中の語とカーソルの行を出し、候補があるときは同じポップアップの下に候補を並べる（問い 1 の (a)）。ポップアップの内容の型を広げ、UI 要素（`ITfCandidateListUIElement` など）の届け出を合わせる。登録中の入れ子の打鍵、登録の確定と取消が libsekka の状態機械どおりに写ること
- 登録中のフォーカスの移動: 登録を取り消し、TIP が終える composition の読みを消してから終える（問い 2 の (a)、fcitx5 の D-180 に TSF でできる範囲で合わせる）
- x86 の TIP（`i686-pc-windows-msvc`、同じ CLSID・同じファイル名）: `rust-toolchain.toml` の targets と `windows-sekka/.cargo/config.toml` の `+crt-static` に i686 を足し、CI で i686 のビルド・clippy・C ランタイムの import の検査を回し、artifact に入れる（問い 4 の (a)。i686 で TIP のテストは回さない）。Program Files (x86)\Sekka に置いて 32 ビットの regsvr32 で登録する手順を手順書に書く。libsekka とサーバは 64 ビットだけで、x86 の TIP も同じサーバにつなぐ
- サーバの起動: ログオン時の起動（SYNTHESIS の本筋、M027 でインストーラが HKLM の Run に登録）を手順書で前倒しし、手で HKCU の Run に `sekka-server.exe` を登録する手順を足す。手確認はこの状態で行う。予備の起こしは x86 の TIP にも持たせ、`%ProgramW6432%\Sekka\sekka-server.exe` を起こす（問い 3 の (a)、E9）
- サーバの永続: sled の背景の書き出しに任せ、打鍵の列に同期の保存を積まない（問い 5 の (a)、LESSONS 024）。サーバの統合テストに、正しく止めて起こし直した後も残ることの確かめを足す（E10）
- ストアアプリ: カテゴリ（`GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` を含む5つ）と Program Files への配置は M023 で済んでいる。この milestone の最初に、仮想環境で付箋 → フィードバック Hub の検索欄 → Microsoft Store の検索欄の順に試し、Process Explorer の Integrity 列が AppContainer で LPAC でなく文字を自由に打てるものを1つ選んで記録する。Notepad++ 8.9.9.1 の 32-bit x86 版がタスクマネージャで 32 ビットと出ることも記録する（問い 6 の (a)）
- サーバの統合テストに、単語登録の打鍵列（E1〜E3）と、2つのクライアント（1つは AppContainer の中）の間での登録と学習の共有の打鍵列（E6）を足す。AppContainer のプローブ（`sekka-pipe-probe`）に打鍵列を渡せるようにするか、別のプローブを足す
- 手確認の手順書に、単語登録の行、32 ビットのアプリとストアアプリの行、ログオン時の起動の登録と永続の行、選んだアプリの記録を足す
- `PUBLISHING.md:115` の版上げの注に、`tools/bump_version.py libsekka` が `windows-sekka/Cargo.lock` の `sekka` の版も書き換えることを足す（DOCS-AUDIT #1、fix-doc）

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す）。候補の並び替えや絞り込みを windows-sekka で行うこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3、憲章 III）
- 単語登録の状態機械とユーザー辞書の保存方式の変更（libsekka 済み。変えると Linux のユーザー辞書に響き CHARTER veto 1 に触れる、ROADMAP M025）
- ユーザー辞書の置き場所を設定で変えること（M026）
- インストーラでの x86 の TIP の配置と登録、HKLM の Run への登録（M027。この milestone は手順書の手での登録）
- LPAC のアプリ・ARM64（SYNTHESIS で範囲外）
- 32 ビットのサーバ・32 ビットの libsekka（SYNTHESIS: libsekka とサーバは 64 ビットだけ）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/`、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で・Office 無し、期限なし、32 ビットのアプリとストアアプリでも同じに動くことを完了の条件にする「4. (b)」、言語の規則、統合は `gsd-path/M025` から `master` への PR、版上げは機能の milestone の最後の task、Linux の既存のゲートは緑のまま、性能 100ms）。
- program の SYNTHESIS.md の決定に従う（プロセス構成、辞書サーバの起動〔本筋はログオン時、TIP の起こしは予備〕、32 ビットとストアアプリ、GDI の自前のポップアップ、`[patch]`、自動テストの方法など）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。gsd-path/M025 の push はガードが止めるので、Windows の CI は M023・M024 と同じく使い捨てのブランチと draft PR で回す（LESSONS 023）。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
- 作者の仮想環境は UAC が切れていて、アプリは High で動く。
- 永続の受け入れ: サーバを止める直前（約 500ms）の学習・登録は失われうる。sled の背景の書き出しに任せる（問い 5 の (a)「すべて推奨」2026-12-10）。手確認は確定から1秒以上待ってから止める。
- 手確認の証拠（SC1〜SC5）は作者が仮想環境で行い、手順書の記録欄と PR のコメントの両方に残す（LESSONS 024）。
- TSF のテスト用ホストは M023 で崩れた（前提 A7）。ゲートに入れず記録だけのまま。

## Current state (brownfield only)

- **What exists**: libsekka 0.14.0 に単語登録の C ABI（登録中か・読み・プロンプト、登録中の preedit は組み立て中の語）が既にある。windows-sekka は M023・M024 の x64 の TIP と辞書サーバで、プロトコル版 2 の `Output` は commit・preedit・cursor・state・候補ページ・ガイドだけで登録の情報が無く、TIP は preedit が空になると composition を終える。ポップアップは候補か1行のテキストのどちらか一方だけ。x86 の TIP・i686 のビルドの土台（target・crt-static・CI）は無く、TIP は自分と同じフォルダのサーバの exe だけを起こす。ストアアプリ向けのカテゴリと Program Files への配置は M023 で済み。サーバを止める正規の方法は無く、永続は sled の背景の書き出し（約 500ms）と Shutdown の保存に頼る。単語登録・共有・永続のテストは無い。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）、M023・M024 で確かめた Windows の挙動（変換と確定・素通しと順序・サーバの起動と知らせ・表示属性・候補ウィンドウ・ガイド・選び直し・ヒント、手順書の M023・M024 の表）。
- **Doc-vs-code rulings**: 「すべて推奨」（2026-12-10）— #1 `PUBLISHING.md:115` の版上げの注（fix-doc、Scope: in）、#2 憲章 IV の 5ms・1ms を分けて測る計測が無い（accept-drift、計測は M027）、#3・#5 ブランチ保護が無いこと（accept-drift）、#4 Cachix のキャッシュと secret（accept-drift）、#6 手順書の手確認の記録（accept-drift、作者の記録として受け入れる）。DOCS-AUDIT の User rulings に記録した。
- **Define rulings on the mapper's open questions**: 「すべて推奨」（2026-12-10）— 問い 1 (a) 読みは composition・プロンプトと語と候補は1つのポップアップ、問い 2 (a) 登録中のフォーカスの移動は取り消して読みを消す、問い 3 (a) ログオン時の起動を手順書で前倒しし予備の起こしを x86 の TIP にも持たせる（作者の問い「やっぱログイン時にサーバ起動すべきかな……」を受けて書き直した案）、問い 4 (a) i686 は build・clippy・import の検査、問い 5 (a) sled の背景の書き出しに任せる、問い 6 (a) ストアアプリは milestone の最初に選んで記録。作者の問い「そもそもx86必要なんか？」には CHARTER の「4. (b)」を示し、x86 を残す（「すべて推奨」）。Scope: in と SC1・SC3・SC4・E9・E10 に反映した。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 付箋などの候補がどれも AppContainer でないか LPAC で、基準 3 のストアアプリが見つからない（SYNTHESIS confidence low）
- 32 ビットのレガシーのアプリ（IMM32 互換の層）で Test 段と本番段の扱いが違い、キーが消える — 手確認（PR #28 issuecomment-7566249631）で起きた: Notepad++ の 32 ビット版で、Enter は確定するが改行が届かない（Tab は届く）。C3 で M025 の中で直す
- ストアアプリの中で TIP がパイプにつながっても、Microsoft の規則の回避として将来阻止されうる（accept risk、SYNTHESIS Still unknown）
- 単語登録の3つの表示が置き場所の決定に合わず、M024 の決定を見直すことになる
- 32 ビットのプロセスから 64 ビットの exe を起こすときの環境変数（`%ProgramW6432%`）や、HKCU の Run で起きたサーバとインストーラの HKLM の Run（M027）が二重に起動しないか（サーバは利用者ごとの mutex で1つだけ）
- 範囲が広い（プロトコル・TIP の表示・x86 のビルドと CI・サーバの統合テストとプローブ・手順書）

## Open questions

- None

## Corrections

- C1 2026-12-10: 「承認（E1〜E14・N1〜N8 は推奨どおり）」— Edge coverage E1〜E14 と Prohibitions N1〜N8 を推奨の裁定のとおり確定し、INTENT を承認。
- C2 2026-12-10: 「(1) 遅延を受け入れ SC4・E11 の書き方を直す」— 手確認の M025-SC4-2 で、サインインの直後は Windows の Run の起動の遅延でサーバが未起動で知らせが出た（待てば出ない）。SC4 と E11 を「Run でサーバが起きていれば最初の打鍵から変換でき、遅延の間の打鍵は英字のまま入り知らせが1回出る」に直した。遅延の無い起こし方は M027（インストーラ）で決める。
- C3 2026-12-10: 「(A) M025 の中で直す（まず原因を調べる）」— 手確認の M025-SC3-1 で、Notepad++ の 32 ビット版で Enter は確定するが改行が入らない（M025-SC3-3 の Tab は届く）。SC3 は変えず、原因を調べて TIP を直す修正の task を計画に足す。
- C4 2026-12-10: 手確認で、準備 8 の LPAC の見分け方（Security のタブの ALL APPLICATION PACKAGES）が誤りと分かった（そのグループはトークンには出ない）。SC5 の確かめ方を「Integrity 列が AppContainer で、そのアプリで変換できること（パイプは AC だけを許す）」に直した（この直しの承認をもって確定）。
- C5 2026-12-10: 「承認（C2〜C4 の INTENT の直し）」— C2〜C4 の直しを承認。
