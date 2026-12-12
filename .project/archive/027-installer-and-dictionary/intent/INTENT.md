# Intent — installer-and-dictionary

<!-- Written by /gsd-path-define milestone mode (brownfield) from
     .project/ROADMAP.md M027 — installer-and-dictionary. Program: windows-sekka
     (.project/CHARTER.md). Bound branch gsd-path/M027. -->

Lane: milestone   <!-- ROADMAP.md の承認済みの M027 から導いた。entry の Open questions は None なので、research・decide を経ずに plan に進む。 -->

Review panel: off   <!-- CHARTER.md の Review panel: off を写した。 -->

Finding skeptics: off

Surfaces: setup.exe のインストーラ, Windows のインストールされているアプリの一覧, スタートメニューの設定のショートカット, Win11 仮想環境のメモ帳, Win11 仮想環境の Edge, Notepad++ の 32 ビット版, AppContainer のストアアプリ

## Summary

Inno Setup の setup.exe で、x64 と x86 の TIP・辞書サーバ・設定のダイアログ・生成したマスター辞書を入れて登録し、
削除もでき、入れた版でメモ帳・Edge・32 ビットのアプリ・ストアアプリの全操作と性能の上限を確かめられるようにする。
マスター辞書は CI の ubuntu のジョブで固定の SKK-JISYO.L から作って Windows のジョブに渡し、libsekka は Windows で
マップ中の辞書への書き込みと置き換えを拒むよう開く。削除・更新のためにサーバに停止の要求を足し、サーバは利用者辞書を
書き出してから終わる。program「windows-sekka」の5番目の milestone（ROADMAP.md M027）で、署名・公開ミラー・README は M028。

## Problem

M026 までの Windows 版は、作者が DLL を手で置いて regsvr32 で登録し、Linux で作ったマスター辞書を手でサーバの隣に置き、
ログオン時のサーバの起動を HKCU の Run に手で書く、開発者向けの段階にある。一般の利用者が入れる手段も消す手段も無く、
CHARTER の program の成功基準 1（setup.exe で入れて変換できる）・2・3（入れた版で全操作）と、憲章 IV の Windows の
性能の数値（M027 で計測する）を満たせない。サーバを止める手段も無いので、入れ直しや削除で使用中のファイルを置き換えられない。
libsekka は Windows ではマスター辞書を既定の共有モードで開くので、マップ中の辞書をほかのプロセスが書き換えられる。

## Users

作者（唯一のメンテナ、日本語話者、Linux と Rust と C++ に通じる）。この milestone の Windows の成果を使うのは作者が
Windows 11 / x64 の仮想環境（WinBoat、UAC が切れている）で手で確かめるときだけで、一般の利用者に配るのは M028（署名と公開）から。
Linux の利用者には何も変わらない。

## Success criteria

1. 仮想環境で（手で登録した開発中の版を手順書の手順で外した後で）setup.exe を管理者の権限で実行すると（UAC が有効な環境では管理者の確認の後に）、ライセンス（GPL-3.0-or-later）が示されて Sekka が入り、Program Files\Sekka に LICENSE と辞書の告知 DICTIONARY が置かれ、案内どおりにした後で入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。辞書を手で置く手順も手でサーバを起こす手順も要らず、サインインし直してもサーバが起きている。 作者が手順書の記録欄に結果（日付・Windows のビルド番号・各行の合否）を残す。
2. Windows のインストールされているアプリの一覧から Sekka を削除すると、サーバが動いていても止まり、入力方式の一覧から消え、Program Files と Program Files (x86) の下の Sekka のファイルが（再起動を案内された場合は再起動の後に）無くなり、`%APPDATA%\Sekka` の利用者のデータは残る。 作者が手順書の記録欄に結果を残す。
3. メモ帳を開いたまま（サーバが動いたまま）setup.exe で同じ版を入れ直すと失敗せずに終わり（使用中の DLL は再起動時の置き換えと案内され）、再起動の後も変換できて、登録した語が残っている。 作者が手順書の記録欄に結果を残す。
4. setup.exe で入れた環境で、手順書の全項目（変換の打鍵表・候補ウィンドウの操作表・選び直し・文字種の切り替え・取消・ヒント・単語登録・SandS・sticky shift）がメモ帳で fcitx5-sekka の README と同じ結果になり、スタートメニューの設定のショートカットから開いた設定のダイアログで変えた変換キーが次の打鍵から効く。 作者が手順書の記録欄に結果を残す。
5. setup.exe で入れた環境で、Notepad++ の 32 ビット版で M025 の成功基準 2 が同じ結果になる（M026 E7 の CUAS の文脈の Space のタップの合否もここで問う）。 作者が手順書の記録欄に結果を残す。
6. 性能の記録の行が CI（合否に入らない `windows-sekka-tsf` ジョブの run のログ）に出て、サーバの Working Set とテスト用ホスト1つの TIP の増分の和が 45MB 以下、TIP の Activate から入力できるまで（サーバ起動済み）が 200ms 以下、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てる）の中央値と最大値が 100ms 未満。`PrivateUsage` も記録の行に出る。
7. Windows の CI のテストで、マップ中のマスター辞書への書き込みと置き換えが拒まれ（読み取りの共有は許される）、Linux で生成した `master-dict.db` が Windows で読めることが確かめられている。サーバの統合テストで、停止の要求を受けたサーバが利用者辞書を書き出して終わり、開き直すと登録した語が残っていることが確かめられている。windows-sekka の SKK-JISYO.L の固定値の写しと `FetchSkkJisyo.cmake` の一致を縛る検査が `tools/tests/` にあって緑。
8. Windows の CI のジョブ（x86 の TIP のビルドと setup.exe の作成を含む）と Linux の既存の CI のジョブ（fcitx5-sekka の GoogleTest と E2E を含む）が緑のまま。
9. setup.exe で入れた環境で、手順書の全項目（SC4 と同じ表）が Edge で fcitx5-sekka の README と同じ結果になる。 作者が手順書の記録欄に結果を残す。
10. setup.exe で入れた環境で、AppContainer のストアアプリで M025 の成功基準 3 が同じ結果になる。 作者が手順書の記録欄に結果を残す。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | idempotency | criterion SC1 | 作者の仮想環境には M023〜M026 で手で登録した版（regsvr32 の DLL と HKCU の Run）が残っている。SC1 は手順書の「手で入れた版を外す」手順の後に行う（SC1 に明記）。手順書の HKCU の Run の暫定手順は外す |
| E2 | SC1 | concurrency | dismissed | 他の利用者への入力方式の追加: `InstallLayoutOrTip` はインストールした利用者だけに効き、ほかの利用者は Windows の設定で Sekka を足す（手順書に書く）。確かめる環境は利用者1人の仮想環境（CHARTER の Constraints）で、複数の利用者の同時サインインは起きない |
| E3 | SC1 | boundary | criterion SC1 | 作者の仮想環境は UAC が切れているので管理者の確認は出ない。SC1 は「管理者の権限で（UAC が有効な環境では確認の後に）」と書き直した。`PrivilegesRequired=admin` を setup の記述で縛る検査は plan で決める |
| E4 | SC2 | concurrency | held-out | 削除・入れ直しのとき、インストーラはまず `sekka-server.exe --stop` で停止の要求を送り、応じない・版の違うサーバ（M026 までのプロトコル 4 の開発版）で通じないときは時間切れ（数秒、plan で決める）の後に強制終了する。setup の記述にこの順と強制終了の落とし所があることを `tools/tests/` の検査で縛り、`--stop` の振る舞いはサーバの統合テストで縛る |
| E5 | SC2 | empty | criterion SC2 | `%APPDATA%\Sekka`（利用者辞書・`config.json`）は削除でも残す（SC2 に明記） |
| E6 | SC3 | concurrency | held-out | 停止の要求を受けたサーバは、処理中の打鍵を終えてから利用者辞書を書き出し（sled の flush）、パイプを閉じて終わる。停止の後に来た TIP の打鍵は M023 の「つながらない」の扱い（素通しと1回の知らせ）。サーバの統合テストで、語を登録 → 停止の要求 → 開き直し → 語が残る、を縛る |
| E7 | SC3 | idempotency | criterion SC3 | 同じ版の入れ直しは失敗せずに終わる（SC3 に明記）。辞書とサーバの exe はサーバを止めてから置き換え、置き換えられない（使用中の）ファイルだけ再起動時の置き換えにする（Q5 の (a)） |
| E8 | SC4 | none | dismissed | 打鍵表と操作表は M023〜M026 の手順書の表をそのまま使い、この基準で新しいデータの形は無い（入れた版で同じ結果になるかだけを問う） |
| E9 | SC5 | none | dismissed | M025 の成功基準 2・3 の表をそのまま使い、新しいデータの形は無い |
| E10 | SC6 | boundary | criterion SC6 | 上限の境目: メモリは 45MB 以下（ちょうどは合）、Activate は 200ms 以下（ちょうどは合）、遅延は 100ms 未満（ちょうどは否）。上限を超えたら milestone を止めて作者に聞く（憲章 IV の見直しの改訂は作者の判断、初回の実測の後に5MB刻みで見直す） |
| E11 | SC6 | concurrency | held-out | `windows-sekka-tsf` ジョブは合否に入らず不安定でありうる。記録の行が出なかった run は同じコミットで再実行し、行が出た run で判定する。3 回続けて出なければ止めて作者に聞く。行の形（`[PERF]` などの接頭辞、項目名、単位）を計測コードの単体テストで縛る |
| E12 | SC7 | encoding | criterion SC7 | Linux（ubuntu のジョブ）で生成した `master-dict.db` を artifact で Windows のジョブに渡して開く（SC7 に明記）。辞書の形式はリトルエンディアン固定 |
| E13 | SC7 | concurrency | held-out | Windows で `ImmutableFileDict::open` は `FILE_SHARE_READ` だけを許す: マップ中の書き込みのための開き・置き換え（rename）・削除は拒まれ、別のプロセス（別の利用者のサーバ）の読み取りの開きは通る。Windows の CI の libsekka のテストで縛る。Linux の動き（`#[cfg(unix)]` の 0444 と fcitx5-sekka の `access(W_OK)`）は変えない |
| E14 | SC7 | adjacency | held-out | SKK-JISYO.L の固定値（commit・SHA256）の正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`。windows-sekka の写しが1文字でも違えば `tools/tests/` の検査が落ちる。手順書の写しも同じ検査に含める |
| E16 | SC9 | none | dismissed | SC4 と同じ手順書の表を Edge で使い、新しいデータの形は無い |
| E17 | SC10 | none | dismissed | M025 の成功基準 3 の表をそのまま使い、新しいデータの形は無い |
| E15 | SC8 | none | dismissed | CI のジョブが緑かどうかだけを問い、データの形は無い。ジョブを足すときは `tools/tests/test_public_workflows.py` のジョブ名の集合も更新する |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | GPL のバイナリと GPL-2.0-or-later の辞書を、ライセンスと辞書の告知を付けずに配る | criterion SC1 | SC1 の「ライセンスが示され、LICENSE と DICTIONARY が置かれる」で縛る |
| N2 | SC2 | 削除で利用者の辞書と設定（`%APPDATA%\Sekka`）を消す | criterion SC2 | SC2 の「利用者のデータは残る」で縛る |
| N3 | SC3 | サーバの停止・置き換えで登録した語を黙って失う | criterion SC3 | SC3 の「登録した語が残っている」と SC7 の停止のテストで縛る |
| N4 | SC1 | インストーラやサーバがネットワークにつなぐ・利用者の情報や打鍵を外に出す | judgment | setup の記述とサーバの停止のコードにネットワークへの接続・ダウンロード・送信が無いことを最終レビューが確かめる（辞書は setup.exe に同梱、憲章 III の Windows の知らせの規定と M023〜M026 の N2 を引き継ぐ） |
| N5 | SC1 | TSF の登録をレジストリの直書きで行う | judgment | 登録は TIP の `DllRegisterServer`（`RegisterProfile` とカテゴリ）と `InstallLayoutOrTip` だけで、setup の記述に TSF の `CLSID`・`TIP` のキーを直接書く行が無いことを最終レビューが確かめる（SYNTHESIS「インストーラ」。COM のクラスのキーは `DllRegisterServer` が書く） |
| N6 | SC6 | 計測の数値を良く見せるために、測る範囲を黙って狭める（辞書の mmap を外す・遅い回を捨てる） | judgment | 記録の行が `WorkingSetSize` と `PrivateUsage` の生の値と、23 回のうち先頭 3 回だけを捨てた中央値と最大値を出していることを最終レビューがコードで確かめる |
| N8 | SC4 | スタートメニューのショートカットが設定のダイアログを管理者の権限や別の利用者として起こし、作者でない利用者の `%APPDATA%\Sekka\config.json` に書く | judgment | ショートカットが利用者の権限で設定 exe を起こす（setup の記述に `runas` や管理者の昇格が無い）ことを最終レビューが確かめる |
| N9 | SC5 | ストアアプリ（AppContainer）や 32 ビットのアプリの中で、TIP がファイルやレジストリを読み書きする | judgment | 入れた版でも TIP の読み書きはパイプだけで、設定と辞書を読むのはサーバだけであることを最終レビューがコードで確かめる（M025 の N4・M026 の N5 を引き継ぐ） |
| N10 | SC8 | none | dismissed | CI のジョブが緑かどうかだけを問い、人が直接触れるものは無い |
| N11 | SC9 | Edge の中で TIP がファイルやレジストリを読み書きする・打鍵を外に出す | judgment | Edge でも TIP の読み書きはパイプだけであることを最終レビューがコードで確かめる（N9 と同じ確かめ方） |
| N12 | SC10 | ストアアプリ（AppContainer）の中で TIP がファイルやレジストリを読み書きする | judgment | 入れた版でも TIP の読み書きはパイプだけで、設定と辞書を読むのはサーバだけであることを最終レビューがコードで確かめる（M025 の N4 を引き継ぐ） |
| N7 | SC7 | libsekka の共有モードの変更で fcitx5-sekka の挙動を変える | judgment | 変更は `#[cfg(windows)]` の安全な std の API（`OpenOptionsExt::share_mode`）だけで、`unsafe` も C ABI の変更も無く、`fcitx5-sekka/` に差分が無いことを最終レビューが確かめる（CHARTER veto 1・2、憲章 I） |

## Scope: in

- マスター辞書の生成: ルート CI に ubuntu のジョブを足し、libsekka の `sekka-dict-tool` で、固定コミットと SHA256 の SKK-JISYO.L から `master-dict.db` を作り、artifact で Windows のジョブに渡す。固定値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` が正で、windows-sekka には写しを置き、一致（手順書の写しを含む）を `tools/tests/` の検査で縛る（E14）。GPL-2.0-or-later の派生物としての `DICTIONARY` の告知を `fcitx5-sekka/packaging/LICENSE.dictionary` を下敷きに windows-sekka に置き、setup.exe に同梱する
- libsekka の `ImmutableFileDict::open` で `#[cfg(windows)]` のときだけ共有モードを `FILE_SHARE_READ` に絞る（std の安全な `OpenOptionsExt::share_mode`、`unsafe` も C ABI の変更も無い）。`Mmap::map` の `// SAFETY:` コメントに Windows の前提を書き足す。マップ中の辞書への書き込み・置き換えが拒まれ、読み取りの開きは通ることを Windows の CI のテストで確かめる（E13）。Linux で生成した辞書を Windows の CI で開くテスト（E12）。`sekka-dict-tool` の `#[cfg(unix)]` は残す
- サーバの停止: プロトコルに停止の要求を足し（版を 5 に上げる）、`sekka-server.exe --stop` がその利用者のサーバに送る。サーバは処理中の打鍵を終え、利用者辞書を書き出してから終わる（Q1 の (a)、E6）。サーバの統合テストで縛る
- Inno Setup の 64 ビットのインストーラ1つを `windows-latest` で作る（Inno Setup の版を CI で固定して記録）: x64 の TIP・サーバ・設定 exe・マスター辞書・`LICENSE`・`DICTIONARY` を Program Files\Sekka に、x86 の TIP を Program Files (x86)\Sekka に置く（TIP とサーバのコードに焼き込まれた配置どおり）。ライセンス（GPL-3.0-or-later）をインストールの途中で示す。64 ビットと 32 ビットの regsvr32 で `DllRegisterServer`、利用者の入力方式への追加は `InstallLayoutOrTip`、サーバは HKLM の Run に登録してインストールの最後に起こす。スタートメニューに設定のダイアログの入口を置く。setup.exe の版は windows-sekka の版（いまは 0.1.0）をそのまま使う（Q4 の (a)）
- 削除と更新: `--stop` でサーバを止め（応じなければ時間切れの後に強制終了、E4）、`DllUnregisterServer` と入力方式からの削除を呼ぶ。辞書とサーバの exe は止めてから置き換え、使用中で消せない・置き換えられないファイルだけ再起動時の削除・置き換えにして再起動を求める（Q5 の (a)）。`%APPDATA%\Sekka` の利用者のデータは残す
- `windows-sekka/LICENSE`（GPL-3.0-or-later の本文）を置く（Q3 の (a)。README は M028）
- 性能の記録（記録専用の行、合否に入らない `windows-sekka-tsf` ジョブに出す、Q2 の (a)）: フル辞書の定常状態（20語×3周の変換の後）のサーバの `WorkingSetSize`・`PrivateUsage` とテスト用ホストの Sekka 有り無しの差、サーバ起動済みでの TIP の Activate から入力できるまでの時間、Ctrl-J の `KeyDown` から composition の更新までの遅延（23 回、先頭 3 回を捨てた中央値と最大値）。上限は 45MB・200ms・100ms で、初回の実測の後に5MB刻みで見直す
- 入れた版での通しの手確認: 手順書の全項目（M023〜M026 の打鍵表と操作表）を、setup.exe で入れた環境のメモ帳・Edge・Notepad++ の 32 ビット版・ストアアプリで確かめる。手順書には手で入れた版を外す手順・インストール・削除・入れ直し・再起動を含め、HKCU の Run の暫定手順は外す。M026 E7（CUAS の文脈の Space のタップ）の合否もここで問う
- 文書の直し（DOCS-AUDIT の裁定）: 憲章の「後のmilestoneで設定exeとインストーラを加える」「設定は設定ファイルと設定のダイアログで行う（後のmilestone）」を、設定は M026 で、インストーラは M027 で入った形に直す（#2・#3、PATCH 改訂 6.2.3、承認は PR のコメント）。手順書の M023 の表・記録欄・前提 A1〜A9 に「M023 の結果は PR #24 のコメントに記録した」と注記する（#4）

## Scope: out (vetoes)

- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08、CHARTER veto 1）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 2）
- 変換の処理を Windows 側に複製すること（要る判断は libsekka へ移す） — 「2. 3つとも残す」（2026-12-08、CHARTER veto 3）
- 署名（M028。この milestone の setup.exe と DLL は未署名）
- 公開 `windows-sekka` のリリースのジョブ、windows-sekka の README（日英）、`tools/bump_version.py` への windows-sekka の枝と版上げ（M028。この milestone はモノレポの CI で setup.exe を作る）
- WiX の MSI・MSIX（SYNTHESIS で落とした案）、ARM64
- Windows で `sekka-dict-tool` をビルドして辞書を生成すること（SYNTHESIS で落とした案）
- TSF のテスト用ホストを合否に入れること（Q2 の (a)。憲章 II の「安定して動くときだけゲートに入れる」）

## Constraints

- CHARTER.md の Constraints をすべて引き継ぐ（置き場所 `windows-sekka/`、憲章の改訂は PR でメンテナ全員一致、確認は作者の Windows 11 / x64 の仮想環境で手で・Office 無し、期限なし、言語の規則、統合は `gsd-path/M027` から `master` への PR、版上げは機能の milestone の最後の task、Linux の既存のゲートは緑のまま、性能 100ms）。
- program の SYNTHESIS.md の決定に従う（「インストーラ」「マスター辞書の生成・同梱・書き込み防止」「メモリと起動時間の測り方と上限」「辞書サーバの起動」「自動テストの方法」「ビルドの場所と Windows の CI」など）。
- この開発環境は Linux（NixOS）だけで、Windows のビルドとテストの合否は GitHub Actions の `windows-latest` が正。gsd-path/M027 の push はガードが止めるので、Windows の CI は M023〜M026 と同じく使い捨てのブランチと draft PR で回す（LESSONS 023）。wave review は Windows の CI の run が結論を出してから判定する（LESSONS 024）。
- 作者の仮想環境は UAC が切れていて、アプリは High で動く。
- 手確認の証拠（SC1〜SC5・SC9・SC10）は作者が仮想環境で行い、結果を作者の報告をもとに手順書の記録欄（md）に書く。
- 憲章の改訂（#2・#3、6.2.3）の承認は、M024・M026 と同じく PR のコメントに残す。
- プロトコルを 5 に上げるので、M026 までの開発版（プロトコル 4）のサーバに `--stop` は通じない。インストーラは時間切れの後の強制終了で落とす（E4）。

## Current state (brownfield only)

- **What exists**: windows-sekka は Cargo workspace 8 crate（config・imm-probe・protocol・server・settings・testsupport・tip・tsf-testhost）で、TIP（x64・x86、libsekka をリンクしない）が名前付きパイプ（JSON、プロトコル版 4）で利用者ごとに1つの x64 辞書サーバに打鍵を送る。x64 の TIP は DLL と同じフォルダの `sekka-server.exe`、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし、サーバは exe と同じフォルダの `master-dict.db` と `%APPDATA%\Sekka\user-dict.db`・`config.json` を開く。インストーラ・HKLM の Run・`InstallLayoutOrTip`・サーバの停止手段・性能の計測コード・辞書の CI での生成は無く、windows-sekka に LICENSE・README・DICTIONARY も無い。libsekka（0.14.0、未公開）は Windows でマスター辞書を既定の共有モードの `File::open` で開く。SKK-JISYO.L の固定値の写しは4か所にあり、一致検査の前例が2つある。TSF のテスト用ホストは `continue-on-error: true` の spike で、前提 A7 の記録は空。Linux でのテストはすべて緑（windows-sekka 199・libsekka 683・tools/tests 206）。
- **Must not break**: Linux 版（fcitx5-sekka）の挙動と E2E、C ABI の既存の関数の形（CHARTER vetoes 1・2）、M023〜M026 で確かめた Windows の挙動（変換と確定・素通しと順序・サーバの起動と知らせ・候補ウィンドウ・選び直し・ヒント・単語登録・x86 の TIP・CUAS でのキーの返却・設定のダイアログと読み直し・SandS と sticky shift、手順書の M023〜M026 の表）。
- **Doc-vs-code rulings**: 「#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)」（2026-12-12）— #1 `PUBLISHING.md` の「`master` は保護されておらず…」（accept-drift）、#2・#3 憲章の「後のmilestoneで設定exeとインストーラを加える」「設定は…（後のmilestone）」（fix-doc、PATCH 改訂 6.2.3、承認は PR のコメント）、#4 手順書の M023 の表・記録欄・A1〜A9 が空（fix-doc、「M023 の結果は PR #24 のコメントに記録した」と注記）。DOCS-AUDIT の User rulings に記録した。
- **Define rulings on the mapper's open questions**: 同じ返答（2026-12-12）— Q1 (a) プロトコルに停止の要求を足し `sekka-server.exe --stop` で送り、サーバは利用者辞書を書き出して終わる、応じなければ強制終了、Q2 (a) 性能の記録は合否に入らない `windows-sekka-tsf` ジョブに出し SC6 はその run のログで判断、Q3 (a) `windows-sekka/LICENSE` と `DICTIONARY` を M027 で置き setup.exe に同梱（README は M028）、Q4 (a) setup.exe の版は windows-sekka の版（0.1.0）で `bump_version.py` は触らない、Q5 (a) 辞書はサーバを止めてから置き換え、置き換えられないときだけ再起動時。Scope: in と SC1〜SC3・SC6・SC7・E4・E6・E11 に反映した。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- 未署名の setup.exe と DLL は SmartScreen の警告が出て、Smart App Control が有効な環境では止められうる（M028 の署名まで accept risk）
- マップ中の辞書の置き換えが Windows で想定と違う形で拒まれ、更新の手順を作り直すことになる
- 初回の実測が上限を超えると、憲章 IV の Windows の数値の見直し（改訂の PR）が要る（E10）
- HKLM の Run と `InstallLayoutOrTip` の組み合わせで、インストール直後とサインインし直した後の振る舞いが違いうる
- `windows-sekka-tsf` ジョブのテスト用ホストが不安定で、性能の記録の行が出ない（E11）
- インストーラは管理者の権限で動くが、`InstallLayoutOrTip` は利用者の権限で呼ぶ必要がある（Inno Setup の `runasoriginaluser`）。UAC が切れた作者の環境では、この違いが手確認で見えない
- ubuntu → windows の辞書の受け渡し（約 62MB の artifact）で CI の時間が延びる

## Open questions

- None

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
- C1 2026-12-12: 「#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)」— DOCS-AUDIT #1〜#4 と inspect の問い Q1〜Q5 の裁定。Scope: in・SC1〜SC3・SC6・SC7 に反映した。
- C2 2026-12-12: 「承認（E1〜E15・N1〜N10 はすべて推奨どおり）」— Edge coverage E1〜E15 と Prohibitions N1〜N10 を推奨の裁定のとおり確定し、INTENT を承認。
- C3 2026-12-12: 「(a) SC4・SC5 を分けて SC9・SC10 を足す」— 計画の検査が surface ごとに別の成功基準を求めるため、SC4 から Edge を SC9 に、SC5 からストアアプリを SC10 に分けた（E16・E17、N11・N12 を足した）。確かめる中身は変えない。
