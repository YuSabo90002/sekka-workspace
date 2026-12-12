# Synthesis — installer-and-dictionary (M027)

<!-- Milestone mode (Lane: milestone). ROADMAP.md の M027 に Open questions が無いので research・decide は
     走らせず、program の .project/SYNTHESIS.md の決定と CHARTER・ROADMAP・INTENT から Settled だけを写した。 -->

## Settled

- インストーラ — Inno Setup で 64 ビットのインストーラ1つ（`ArchitecturesInstallIn64BitMode`）。x64 の TIP・サーバ・設定 exe・マスター辞書・`DICTIONARY`（と INTENT Q3 の `LICENSE`）を Program Files\Sekka に、x86 の TIP を Program Files (x86)\Sekka に置く（`%WINDIR%\IME` には置かない）。登録は TIP の `DllRegisterServer`（中で `RegisterProfile` とカテゴリ）を 64 ビットと 32 ビットの regsvr32 で呼び、利用者の入力方式への追加は `InstallLayoutOrTip` を利用者の権限で呼ぶ。サーバは HKLM の Run に登録し、インストールの最後に起動する。削除はサーバを止め、`DllUnregisterServer` と入力方式からの削除を呼び、使用中で消せないファイルは再起動時の削除にして再起動を求める。Inno Setup の版は CI で固定して記録する（program SYNTHESIS「インストーラ」、ROADMAP M027、INTENT N5・N8）
- 配置 — TIP とサーバのコードに焼き込まれた配置に合わせる: x64 の TIP は DLL と同じフォルダの `sekka-server.exe`、x86 の TIP は `%ProgramW6432%\Sekka\sekka-server.exe` を起こし、サーバは exe と同じフォルダの `master-dict.db` を開く（evidence-codebase.md「x86 の TIP と Program Files の配置はすでにコードに焼き込まれている」）
- 辞書サーバの起動 — HKLM の Run でログオン時に利用者の権限で起こす。TIP は居ないときだけ（AppContainer・Low でなければ）DLL と同じフォルダの exe を起こす（program SYNTHESIS「辞書サーバの起動」）
- サーバの停止 — プロトコルに停止の要求を足して版を 5 に上げ、`sekka-server.exe --stop` がその利用者のサーバに送る。サーバは処理中の打鍵を終え、利用者辞書を書き出し（sled の flush）、パイプを閉じて終わる。インストーラは `--stop` を先に呼び、応じない・版が違うときは時間切れの後に強制終了する（INTENT Q1 (a)・E4・E6・N3）
- 更新の置き換え — 辞書とサーバの exe はサーバを止めてから置き換え、置き換えられない（使用中の）ファイルだけ再起動時の置き換えにする（INTENT Q5 (a)・E7）
- マスター辞書の生成・同梱・書き込み防止 — 生成は Linux。ルート CI に ubuntu のジョブを置き、`sekka-dict-tool` で固定コミットと SHA256 の SKK-JISYO.L から `master-dict.db` を作り、artifact で Windows のジョブに渡してインストーラに同梱する（`DICTIONARY` の告知は `fcitx5-sekka/packaging/LICENSE.dictionary` を下敷き）。固定値は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` が正で、windows-sekka に写しを置き、一致（手順書の写しを含む）を `tools/tests/` で縛る。libsekka の `ImmutableFileDict::open` は `#[cfg(windows)]` のときだけ安全な std の `OpenOptionsExt::share_mode` で `FILE_SHARE_READ` に絞る（`unsafe` も C ABI の変更も無い）。`sekka-dict-tool` の `#[cfg(unix)]` は残す（program SYNTHESIS「マスター辞書の生成・同梱・書き込み防止」、INTENT E12〜E14・N7）
- メモリと起動時間の測り方と上限 — サーバの `GetProcessMemoryInfo` の `WorkingSetSize`・`PrivateUsage`、テスト用ホストの Sekka 有り無しの差、サーバ起動済みでの `ITfTextInputProcessor::Activate` から入力できるまで（`QueryPerformanceCounter`）、Ctrl-J の `KeyDown` から composition の更新まで 23 回で先頭 3 回を捨てた中央値と最大値。フル辞書の定常状態（20語×3周の変換の後）で、記録専用の行に出す。上限は 45MB 以下・200ms 以下・100ms 未満。記録の行は合否に入らない `windows-sekka-tsf` ジョブに出す（program SYNTHESIS「メモリと起動時間の測り方と上限」、INTENT Q2 (a)・SC6・E10・E11・N6）
- 自動テストの方法 — libsekka の `cargo test` を Linux と `windows-latest` で、windows-sekka の単体テスト、実のサーバにパイプで流す統合テスト。TSF のテスト用ホストはゲートに入れない（program SYNTHESIS「自動テストの方法」、憲章 II、INTENT Scope: out）
- ビルドの場所と Windows の CI — `windows-latest` が正。インストーラも `windows-latest` で作る。`+crt-static`、`[patch]` で手元の libsekka。ルート CI にジョブを足すときは `tools/tests/test_public_workflows.py` のジョブ名の集合も更新する（program SYNTHESIS「ビルドの場所と Windows の CI」、evidence-codebase.md「CI の Windows ジョブは artifact を上げるが…」、INTENT E15）
- 署名 — この milestone では署名しない（M028、program SYNTHESIS「署名」、INTENT Scope: out）
- 版 — setup.exe の版は windows-sekka の版（0.1.0）をそのまま使い、`tools/bump_version.py` は触らない（INTENT Q4 (a)、ROADMAP M028）
- ライセンス — `windows-sekka/LICENSE`（GPL-3.0-or-later）と `DICTIONARY` を置き、setup.exe に同梱し、インストールの途中でライセンスを示す。README は M028（INTENT Q3 (a)・SC1・N1）
- 手確認 — 手順書（`windows-sekka/docs/manual-check.md`）の打鍵と期待結果の表と記録欄。手で入れた版を外す手順・インストール・削除・入れ直し・再起動を含め、HKCU の Run の暫定手順は外す。結果は作者の報告をもとに記録欄（md）に書く（INTENT Constraints・E1・E3、LESSONS 024・025・026）
- 文書の直し — 憲章の「後のmilestoneで設定exeとインストーラを加える」「設定は…（後のmilestone）」を直す（DOCS-AUDIT #2・#3、PATCH 6.2.3、承認は PR のコメント）。手順書の M023 の空欄に「M023 の結果は PR #24 のコメントに記録した」と注記する（#4）。#1 は accept-drift
- 成功基準 — ROADMAP M027 の基準 1〜8 を、define の裁定を足して INTENT の SC1〜SC8 に写した（INTENT.md）

## For the planner

- **Wave-1 blockers**: (1) Inno Setup のスクリプトが `windows-latest` でコンパイルでき、管理者で動くインストーラから `InstallLayoutOrTip` を利用者の権限（`runasoriginaluser` など）で呼べるか。(2) ubuntu → windows の約 62MB の辞書の artifact の受け渡しと、Linux で作った辞書を Windows の CI で開くテスト。(3) `windows-sekka-tsf` ジョブのテスト用ホストで性能の記録の行が出せるか（不安定なら E11 の再実行の扱い）。早い wave で使い捨てのブランチの Windows の CI の artifact（setup.exe）を作者が仮想環境で入れて確かめる。
- **Walking skeleton**: CI が辞書を生成して setup.exe に同梱し、作者が仮想環境で（手で入れた版を外してから）setup.exe を入れると、入力方式の一覧に Sekka が出て、メモ帳で `Kanji` + Ctrl-J → 漢字 になる。
- **Pitfalls → tasks**: 管理者のプロセスから `InstallLayoutOrTip` を呼んで管理者の利用者だけに足される; 設定のショートカットを昇格で起こす（N8）; TSF の登録をレジストリの直書きで行う（N5）; 停止の flush を owner スレッドの打鍵の列に積んで打鍵が上限を超える（LESSONS 024）; 停止の要求を版 4 のサーバに送って黙って失敗する（E4、強制終了に落とす）; 共有モードを絞って別の利用者のサーバの読み取りまで拒む（E13）; 削除で `%APPDATA%\Sekka` を消す（N2）; ジョブを足して `test_public_workflows.py` のジョブ名の集合を更新し忘れる（E15）; 構造体に項目を足すときに全項目のリテラルを `files` に入れ忘れる（LESSONS 026）; README を触らないので `test_readme_install.py` の baseline は無関係だが、手順書の固定値の写しは検査に入れる（E14）; Windows の CI の結論の前に wave を pass にする（LESSONS 024）; 手確認の期待を TIP の OnSetFocus・OS の先取りを無視して書く（LESSONS 026）。

## User rulings

- inspect の問いと DOCS-AUDIT → 「#1 accept-drift / #2・#3 fix-doc（M027 で憲章 6.2.3） / #4 fix-doc（注記） / Q1 (a) / Q2 (a) / Q3 (a) / Q4 (a) / Q5 (a)」（2026-12-12、INTENT C1）
- define の確認 → 「承認（E1〜E15・N1〜N10 はすべて推奨どおり）」（2026-12-12、INTENT C2）

## Still unknown

- 管理者のインストーラから利用者の権限で `InstallLayoutOrTip` を呼ぶ形が、UAC が有効な環境で期待どおりに効くか — 作者の仮想環境は UAC が切れているので手では確かめられない（INTENT Risks、accept risk）
- 初回の実測が上限を超えるか — 超えたら止めて作者に聞く（INTENT E10）
