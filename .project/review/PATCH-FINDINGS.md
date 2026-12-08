# Patch Findings

Reviewed HEAD: 1917fe22a881ab8565488a99227e99c5f8fca450
State: ship/blocked

## Findings

### P001 — TIP が Ctrl などの修飾を読めず Ctrl+文字が普通の文字になる

- **Source**: `.project/review/final-gap-2.md`
- **Locator**: Risk: TIP が集めた Windows のキー（修飾を含む）が、libsekka の sekka_keysym_from_windows_key と変換キーの判定を通って、メモ帳などの実アプリで Ctrl-J の変換として働くこと
- **Evidence**: リスクは実環境で顕在化している。TIP が集めたキーに Ctrl の修飾が載らず（windows-sekka/tip/src/tsf/keys.rs:33-50 が `GetKeyboardState` だけに頼る）、メモ帳で Ctrl-J が変換にならず `j` が入る。Ctrl-S などアプリのショートカットも TIP に食べられる。libsekka の写像と変換キーの判定（Ctrl 付きの入力なら変換する）とサーバは正しく、壊れているのは TIP の収集の段。ゲートの単体・パイプのテストとテスト用ホストは、修飾を最初から正しく渡す（またはスレッドの状態を `SetKeyboardState` で作る）ため、この不具合を通してしまった。TSF テスト用ホストの全失敗（Shift-K が素通し）は別の原因の見込みで、未診断。
- **Fix direction**: (1) `keys::collect` の修飾の読み取りを、各修飾キーについて `GetKeyState`（上位ビット）で読む形に替える（`GetKeyboardState` を使い続ける場合も、先に `GetKeyState` を呼んでスレッドの状態を同期させ、得た Ctrl/Alt の状態で `ToUnicodeEx` 用の配列を作り直す）。原因の確定のため、Ctrl を押した Notepad で `GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState` の値を比べた記録を手確認の記録に残す。(2) 回帰テスト: 修飾の読み取りを関数（例: `fn modifiers(read: impl Fn(VIRTUAL_KEY) -> bool) -> u32` と配列の組み立て）に分けて Linux でも走る単体テストを足し、「Ctrl が読み取り関数で立っているとき CTRL が入り、`ch_plain='j'`・`ch=0x0A` になる」ことを確かめる（現行の `GetKeyboardState` 配列だけの経路では表せない形にし、読み取りの差し替え前の実装では落ちること）。さらにテスト用ホストに、`SetKeyboardState` ではなく `SendInput` で実の Ctrl+J をメッセージループに流す打鍵を足し、Ctrl-J の後に preedit が変換されることを確かめる（これが今の実装で落ちることを Windows CI で確認する）。(3) テスト用ホストの Shift-K 素通しは、失敗時にクライアントの接続状態・キーシンクの登録の有無・サーバのプロセスの生死を `[TSF-HOST]` 行に出して原因を分け、同じ修正で直るか別の修正が要るかを記録する。(4) 修正の後、手確認の A 手順（メモ帳で Kanji + Ctrl-J → 漢字、Ctrl-S で保存ダイアログ）を取り直す。

### P002 — バイナリが動的な C ランタイムに依存し新しい Windows で登録できない

- **Source**: `.project/review/final-gap-3.md`
- **Locator**: Risk: CI がビルドした sekka_tip.dll と sekka-server.exe（artifact windows-sekka-x64）を、手順書の準備どおりに新しい Windows 11 x64 に置いて regsvr32 で登録し、起動できること
- **Evidence**: CI がビルドした sekka_tip.dll と sekka-server.exe は MSVC の C ランタイム（`VCRUNTIME140.dll` と `api-ms-win-crt-*.dll`）を動的にリンクしている。そのため、手順書の準備どおりに新しい Windows 11 x64 に置くと `regsvr32` が「指定されたモジュールが見つかりません」で失敗する。作者の実環境で再現し、再頒布可能パッケージを入れると成功したことで原因が確かめられた。リポジトリには crt-static の設定も、CI で import を確かめる段も、手順書に再頒布可能パッケージの前提も無く、SC2 の「手順書どおり登録すると」は成り立たない。あわせて、未署名で Mark of the Web 付きの sekka-server.exe は SmartScreen に止められるが、手順書には `Unblock-File` の段が無い（A8 は記録欄だけ）。署名そのものは範囲外で、警告は accept risk。
- **Fix direction**: 利用者の裁定（a）のとおり C ランタイムを静的にリンクする。ルートの `.cargo/config.toml`（公開ミラーの単独ビルドでも効かせるなら `windows-sekka/.cargo/config.toml` にも）に `[target.x86_64-pc-windows-msvc] rustflags = ["-C", "target-feature=+crt-static"]` を足す。target で範囲を絞るので、Linux の libsekka・fcitx5-sekka のビルドには効かない。CI の `windows-sekka` ジョブでは release ビルドの後、upload の前に段を足す。`dumpbin /dependents`（または `objdump -p`）で `target/release/sekka_tip.dll` と `sekka-server.exe` を調べ、`VCRUNTIME*` か `api-ms-win-crt-*` を import していたら失敗させる。手順書の準備 2 か 4 には、ダウンロードして展開したファイルに `Unblock-File`（PowerShell で `Get-ChildItem "C:\Program Files\Sekka" | Unblock-File`）をかけることを足す。未署名のため SmartScreen の警告が出うることも1行で注記する（署名は M006）。直した後、新しい VM で準備 1〜5 をやり直し、再頒布可能パッケージを入れずに `regsvr32` が通ることを記録欄に残す。

### P003 — 手順書どおりの登録が新しい Windows で失敗する

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC2
- **Evidence**: 手順書どおりでは新しい Windows で登録が失敗する（gap 3 blocked）。E2・N5 の手確認の記録も無い。
- **Fix direction**: gap 3 のとおり、利用者の裁定（a）に従って `.cargo/config.toml` の `[target.x86_64-pc-windows-msvc]` に `rustflags = ["-C", "target-feature=+crt-static"]` を足す。CI では、artifact が `VCRUNTIME*`・`api-ms-win-crt-*` を import していたら落とす段を足す。手順書には `Unblock-File` の段を足す。そのうえで、再頒布可能パッケージを入れていない新しい VM で SC2-1〜SC2-3・E2・N5 を取り直し、記録欄に書いて PR に貼る。

### P004 — メモ帳で Ctrl-J が変換されず j が入る

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC3
- **Evidence**: メモ帳で Ctrl-J が `j` になり、4つの打鍵のどれも変換されない（gap 2 blocked）。記録欄の SC3-1〜SC3-4 も空。
- **Fix direction**: gap 2 の Fix direction のとおりにする。`keys::collect` では各修飾を `GetKeyState` で読み、その状態で `ToUnicodeEx` 用の配列を作る。読み取りを差し替えられる関数に分け、Linux で走る回帰テストを足す（Ctrl が立てば CTRL が入り、`ch=0x0A` になる）。テスト用ホストには `SendInput` で実の Ctrl+J を流す打鍵を足す。直した後に SC3-1〜SC3-4 を取り直し、記録欄に書いて PR に貼る。

### P005 — Ctrl-S がメモ帳に届かず s が入る

- **Source**: `.project/review/FINAL.md`
- **Locator**: SC5
- **Evidence**: Ctrl-S がメモ帳に届かず `s` として入る。アプリのショートカットが横取りされている（N7）。E7 の記録も無い。
- **Fix direction**: gap 2 の修正（修飾を `GetKeyState` で読む）の後、メモ帳と Edge で SC5-1〜SC5-4・E7 を取り直し、記録欄に書いて PR に貼る。
