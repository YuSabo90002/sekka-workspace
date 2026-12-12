# windows-sekka 手確認の手順書（仮想環境）

Windows 版 Sekka（TIP の `sekka_tip.dll` と辞書サーバの `sekka-server.exe`）を、Windows 11 / x64
の仮想環境で手で確かめる手順と、その記録欄。メモ帳・Edge・入力方式の一覧での動きは自動テストでは
確かめられないので、この手順書の表の各行を作者が手で確かめ、末尾の記録欄に結果を書く。記録欄は
PR にも貼る。

この段階にはインストーラが無い。登録は `regsvr32` で手で行い、マスター辞書は Linux で作った
`master-dict.db` を手で置く。表示属性（入力中と変換対象で違う下線）・候補ウィンドウ・リアルタイムの
ガイドは M024 で足した（確かめるのは「M024 の確認の表」）。単語登録（Ctrl-R）の表示と、32 ビットの
アプリのための x86 の TIP は M025 で足した（確かめるのは「M025 の確認の表」）。M025 の途中で、
IMM32 互換の層（CUAS）で動く 32 ビットのアプリ（Notepad++ など）で Enter の確定の後の改行が届かない
不具合を直し、確かめに使う IMM32 の診断アプリ（準備 9）を足した（確かめるのは「M025 の IMM32 の確認の
表」）。今の直し（案B）は、CUAS の文脈でだけ、確定してから素通しするキーを本番段で食べて確定を書き、
元のキーを確定の結果の後ろに届くようアプリの窓へ返す。M026 の最初に、設定の
ダイアログより先に設定ファイルを手で書いて SandS を確かめる先行確認を足した（確かめるのは「M026 の
SandS の先行確認」）。設定ファイル（`%APPDATA%\Sekka\config.json`）と設定のダイアログ
（`sekka-settings.exe`）、SandS と sticky shift、候補ウィンドウの横並び、設定の不正な値の知らせは M026 で
足した（確かめるのは「M026 の確認の表」。準備 10・11）。M026 でパイプのプロトコルが版 4 になった。
インストーラ（設定のダイアログのスタートメニューの入口を含む）は M027 で足す。M027 の最初に、手で入れた版を
外して setup.exe で入れ直す先行確認を足した（確かめるのは「M027 のインストーラの先行確認」）。

確認の表は milestone ごとに分けてある。「確認の表」（M023）の行は M024 でも同じ期待のまま残す
（M024 の変更で壊れていないことを確かめるときに使う）。M023・M024 の表は M025 でも同じ期待のまま
残す。

## 準備

### 1. 仮想環境

- Windows 11 / x64 の仮想環境を用意する。Office は要らない。
- `Win+R` で `winver` を開き、ビルド番号（例: `26100.xxxx`）を控える。記録欄に書く。
- 既定の入力方式（Microsoft IME など）と、設定 → 時刻と言語 → 言語と地域 → 日本語 → 言語の
  オプション → キーボード に並ぶものを、登録の前に控えておく（`N5` の行で比べる）。

### 2. バイナリを取る

- 確かめる PR の GitHub Actions の run を開き、`windows-sekka (Rust, Windows)` ジョブが緑で
  あることを確かめる。
- その run の artifact `windows-sekka-x64` をダウンロードして展開し、`sekka_tip.dll`（x64 の TIP）と
  `sekka-server.exe` を取り出す（ほかの exe はテスト用で、使わない）。
- 同じ run の artifact `windows-sekka-x86` もダウンロードして展開し、`sekka_tip.dll`（x86 の TIP、
  32 ビットのアプリ用）と `sekka-imm-probe.exe`（IMM32 の診断アプリ、準備 9）を取り出す。x64 の TIP と
  同じファイル名なので、別のフォルダに展開する。
- M026 からは、同じ run の artifact `windows-sekka-x64` の `sekka-settings.exe`（設定のダイアログ、
  準備 10）も取る。M026 で取るのは4つ（x64 の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`、
  x86 の `sekka_tip.dll`）で、入れ替えの順は準備 11 に書いた。
- TIP（x64 と x86 の2つ）とサーバは、必ず同じ CI の run から3つとも取り、3つとも入れ替える。M024 で
  パイプのプロトコルが版 2 になり、M025 で版 3 に、M026 で版 4 になった。版の違う TIP とサーバは話せない（版が違うと、
  つながらないときと同じ知らせが出て英字がそのまま入る。`M024-E14` の行）。入れ替える前に、タスク
  マネージャーで `sekka-server.exe` を終了させ、TIP を読み込んでいるアプリ（メモ帳・Edge・Notepad++・
  ストアアプリ）を閉じておく。
- run の URL を控える。記録欄に書く。
- VC++ の再頒布可能パッケージ（Visual C++ Redistributable）は要らない。`sekka_tip.dll` と
  `sekka-server.exe` は C ランタイムを静的にリンクしている（CI の `windows-sekka` ジョブが、
  `VCRUNTIME*` や `api-ms-win-crt-*` を import していたら落ちる）。確かめは、再頒布可能パッケージを
  入れていない新しい仮想環境で行い、入れていないことを記録欄に書く。

### 3. マスター辞書（`master-dict.db`）を Linux で作る

Windows 版の辞書の生成と同梱は M027 の範囲なので、いまは Linux（このリポジトリの dev shell）で
作って仮想環境へ写す。辞書の形式は OS に依らない。

```sh
# リポジトリの根で
nix develop
(cd libsekka && cargo build --release --bin sekka-dict-tool)

# SKK-JISYO.L を fcitx5-sekka/cmake/FetchSkkJisyo.cmake と同じ固定コミットから取り、SHA256 を確かめる
COMMIT=14a1df7ec8f84410f5fb006978cf00878768150a
curl -fL -o SKK-JISYO.L "https://raw.githubusercontent.com/skk-dev/dict/$COMMIT/SKK-JISYO.L"
echo "c791f578d1b4040fce282db29bc22b2cc7ea46f83e269fab2e0fa779e2967e40  SKK-JISYO.L" | sha256sum -c -

# EUC-JP のまま渡してよい（--encoding auto が読み分ける）。数分かかる
libsekka/target/release/sekka-dict-tool convert SKK-JISYO.L --output master-dict.db
```

コミットと SHA256 は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_COMMIT`・
`SEKKA_SKKJISYO_SHA256` と同じ値を使う（変わっていたらそちらに合わせる）。代わりに
`cmake -S fcitx5-sekka -B build-dict -DSEKKA_BUILD_DICT=ON -DSEKKA_DICT_TOOL=libsekka/target/release/sekka-dict-tool`
と `cmake --build build-dict --target sekka-dict` で作ってもよい（`build-dict/master-dict.db` に出る）。

### 4. 置く

- 3つ（`sekka_tip.dll`・`sekka-server.exe`・`master-dict.db`）を `C:\Program Files\Sekka\` に置く。
  サーバは自分と同じフォルダの `master-dict.db` を開き、TIP は自分と同じフォルダの
  `sekka-server.exe` を起こす。
- x86 の TIP（artifact `windows-sekka-x86` の `sekka_tip.dll`）は `C:\Program Files (x86)\Sekka\` に置く
  （フォルダは作る）。サーバと辞書はここには置かない。x86 の TIP はサーバに届かないとき、自分のフォルダ
  でなく `%ProgramW6432%\Sekka\sekka-server.exe`（64 ビットの Program Files、通常
  `C:\Program Files\Sekka\sekka-server.exe`）を起こす。サーバは 64 ビットの1つだけで、32 ビットの
  アプリの TIP も同じサーバにつながる。
- ユーザー辞書は `%APPDATA%\Sekka\user-dict.db` にサーバが作る。
- ダウンロードしたファイルに付く印（Mark of the Web）を外す。PowerShell で:

  ```powershell
  Get-ChildItem "C:\Program Files\Sekka" | Unblock-File
  Get-ChildItem "C:\Program Files (x86)\Sekka" | Unblock-File
  ```

- 未署名のため、ダウンロード・展開・登録・初めての起動で SmartScreen（と Defender）の警告が出うる
  （署名は後の milestone、M028）。出た警告は前提の記録の `A8` の行にそのまま書く。M025 の置き方
  （x86 の TIP と診断アプリ）・登録・初めての起動で出た警告や隔離（出なければ「出ない」）は、「M025 の
  記録」の前提 A8 の項目に書く（前提の記録の表は M023 の記録のまま変えない）。
- `Unblock-File` で `C:\Program Files` の下のファイルの印を外すには、管理者の PowerShell が要る
  （一般ユーザーの PowerShell では書き込みが拒まれる）。

### 5. 登録と削除

管理者の PowerShell（スタート → `PowerShell` → 管理者として実行）で:

```powershell
regsvr32 "C:\Program Files\Sekka\sekka_tip.dll"
```

成功のダイアログが出る。削除は:

```powershell
regsvr32 /u "C:\Program Files\Sekka\sekka_tip.dll"
```

x64 の TIP のこの2つは、PowerShell でもコマンドプロンプトでも同じ形で打てる（管理者のコマンドプロンプト
でもよい）。

登録が書くのは、Sekka の COM のクラスのキー（`HKLM\SOFTWARE\Classes\CLSID\{E33736E7-1F00-45E5-A275-BA13BCDBD607}`）と、
日本語（LANGID 0x0411）の入力方式のプロファイル「Sekka」と、そのカテゴリだけ。既定の入力方式は
変えず、ほかの入力方式には触れない。

x86 の TIP（32 ビットのアプリ用）は、同じ管理者の PowerShell で 32 ビットの `regsvr32`
（`SysWOW64` の下のもの）を使って登録する。PowerShell では、引用符で囲んだパスの exe を `&` で呼ぶ:

```powershell
& "$env:SystemRoot\SysWOW64\regsvr32.exe" "C:\Program Files (x86)\Sekka\sekka_tip.dll"
```

削除は:

```powershell
& "$env:SystemRoot\SysWOW64\regsvr32.exe" /u "C:\Program Files (x86)\Sekka\sekka_tip.dll"
```

x86 の TIP は x64 の TIP と同じ CLSID・同じプロファイルなので、両方を登録しても入力方式の一覧の Sekka は
1つのまま（32 ビットのアプリでは x86 の TIP が、64 ビットのアプリでは x64 の TIP が読み込まれる）。
M025 の手確認は両方を登録した状態で行う。削除するときは両方とも `/u` で外す。

### 6. 入力の確かめ方

- アプリを開いてから `Win+Space` で Sekka を選ぶ（アプリごとに選び直しが要ることがある）。
- プリエディット（未確定の文字）には下線が出る。ローマ字を打っている間（入力中）は点線、Ctrl-J の
  後の第1候補の表示中と選び直し中（変換対象）は太い実線（線の色と文字の色はアプリの既定）。アプリに
  よっては下線の描き方が違うので、見分けにくいときは Enter・Tab で確定されるか、Esc や BackSpace の
  振る舞いでも見分ける。
- `Ctrl-J` は変換キー（既定）。`kanji` などはそのとおりの大文字小文字で打つ（大文字は Shift を
  押しながら）。

### 7. ログオン時の起動（HKCU の Run）

辞書サーバは、サインインのときに起きているのが本筋である（ストアアプリの TIP はサーバを起こさない
ので、サインインの直後に最初にストアアプリで打つときに要る）。インストーラ（M027）が来るまでは、
自分の利用者の `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` に手で登録する。M025 の手確認は
この登録をした状態で行う。

一般ユーザーの PowerShell（管理者として実行しない）で:

```powershell
Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka -Value '"C:\Program Files\Sekka\sekka-server.exe"'
```

値は、パスを二重引用符で囲んだ文字列（`"C:\Program Files\Sekka\sekka-server.exe"`）にする（外側の単引用符は
PowerShell の文字列の区切り）。登録できたことは次で確かめる:

```powershell
Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka | Select-Object -ExpandProperty Sekka
```

出力が `"C:\Program Files\Sekka\sekka-server.exe"`（二重引用符を含む）であればよい。外すときは:

```powershell
Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka
```

- 書くのは自分の利用者の HKCU の Run の値1つだけ。管理者の権限・HKLM・サービス・タスクスケジューラは
  使わず、ほかの利用者の設定には触れない。
- サインインし直すと、サーバが引数なしで起き、ウィンドウは出ない（タスク マネージャーの詳細に
  `sekka-server.exe` が出る）。
- サインインの直後は、Windows が Run の起動を遅らせることがある。サーバが起きる前（タスク マネージャーの
  詳細に `sekka-server.exe` が出る前）に打った打鍵は、英字のまま入り、入力位置の近くに知らせが1回出る
  （黙って失敗しない）。`sekka-server.exe` が出てから打てば、最初の打鍵から変換できる。遅延の無い
  起こし方は M027 のインストーラで決める。
- サーバは利用者ごとに1つだけ動く。TIP が起こしたサーバと Run で起きたサーバが重なっても、後から
  起きた方はすぐ終わり、1つのまま。
- HKLM の Run への登録は M027 のインストーラが行う。そのときはこの HKCU の値を `Remove-ItemProperty` で
  外す。

### 8. 32 ビットのアプリとストアアプリを用意する

- **Notepad++ の 32 ビット版**: Notepad++ 8.9.9.1 の 32-bit x86 版のインストーラを Notepad++ の公式の
  ダウンロードのページから取って入れる（64 ビット版や ARM64 版でなく、32-bit x86 の方）。起動して、
  タスク マネージャーの詳細のタブで、列の見出しを右クリック → 列の選択 で「プラットフォーム」
  （Windows のビルドによっては「アーキテクチャ」）の列を足し、`notepad++.exe` の行が 32 ビット
  （`x86`）と出ることを確かめる。結果を `M025-SC5-2` の行と記録欄に書く。
  続けて、Notepad++ の 設定 → 環境設定 → 入力補完 で「入力補完を有効にする」を外す（入力補完を切る）。
  有効だと、確定した語が先に入った後に補完の一覧が出て、続く Tab・Enter が補完の一覧の選択に使われ、
  タブ文字・改行が入らない。英字を直接打っても同じ Notepad++ の動きで、Sekka の不具合ではない。
- **ストアアプリ**: 次の順に試し、条件に当てはまる最初のものを「選んだストアアプリ」として M025 の表で
  使う。
  1. 付箋（Sticky Notes）のメモの本文
  2. フィードバック Hub の検索欄
  3. Microsoft Store の検索欄

  条件: Process Explorer（Sysinternals、Microsoft の Sysinternals のページから取る）を開き、列の見出しを
  右クリック → Select Columns → Process Image の `Integrity Level` を足して、そのアプリのプロセス
  （文字を打つウィンドウのプロセス）の `Integrity Level` 列が `AppContainer` と出ること。かつ、そのアプリで
  Sekka の変換ができる（打鍵表の `Kanji` + Ctrl-J・Enter で、その時の第1候補が入る）こと。この2つで
  LPAC（Less Privileged AppContainer）でないことも分かる: サーバのパイプは AppContainer には
  ALL APPLICATION PACKAGES（AC）だけを許すので、LPAC のアプリは TIP がサーバにつながれず、変換できない
  （英字のまま入り知らせが出る）。
  - 注: `ALL APPLICATION PACKAGES` はパイプの許可の側（ACL）の SID で、プロセスのトークンのグループには
    出ない。LPAC かどうかもトークンの属性で、Process Explorer のプロパティのグループの一覧では見分け
    られない。見分けは上の「`Integrity Level` 列と変換できること」で行う。

  選んだアプリの名前と `Integrity Level` 列の値、変換できたこと、試した順と、当てはまらなかったものの理由を
  記録欄に書く。どれも当てはまらなければ、その結果を記録欄に書いて止める（作者が先の進め方を判断する）。

### 9. IMM32 の診断アプリ

「M025 の IMM32 の確認の表」で、IMM32 で動く窓がどのキーと IME のメッセージを受けたかを見るのに使う。

- 準備 2 の artifact `windows-sekka-x86` に、`sekka_tip.dll` と並んで `sekka-imm-probe.exe`（x86 版）が
  入っている。登録・インストールは要らない。好きなフォルダ（例: デスクトップの下に作ったフォルダ）に
  置いて、PowerShell で `Unblock-File` で印を外し（`Program Files` の外に置けば一般ユーザーの
  PowerShell でよい）、ダブルクリックで起こす。窓のタイトルは `Sekka IMM probe (x86)`。
- 同じアプリの x64 版が artifact `windows-sekka-x64` にもある（窓のタイトル `Sekka IMM probe (x64)`）。
  表で使うのは x86 版（32 ビットのアプリで Sekka の x86 の TIP が読み込まれる）。
- 窓を前面にして `Win+Space` で Sekka を選んでから打つ。
- 窓の読み方:
  - 1行目の `text: ` の後は、窓が受けた `WM_CHAR` の文字を受けた順に並べたもの。`<CR>` は Enter の
    改行（U+000D）、`<TAB>` は Tab（U+0009）、そのほかの制御文字は `<U+XXXX>`。
  - 2行目から下は、受けたメッセージの行で、新しいものが下（最後の40行）。1行の形は
    `<通し番号> <メッセージ名> <中身>`。
  - キーのメッセージは `vk=0xHH <VK の名前> scan=0xHH` で、離したときは後ろに ` up`、押し続けの
    繰り返しは ` repeat` が付く。`WM_KEYDOWN vk=0x0D VK_RETURN` は Enter が窓に届いたこと、
    `WM_KEYDOWN vk=0x09 VK_TAB` は Tab が届いたこと。`WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` は、IME が
    Test 段でそのキーを取った（キーが `VK_PROCESSKEY` に置き換わり、窓にはそのキーとして届かない）こと。
    CUAS の文脈で Sekka が確定してから素通しするキー（プリエディットがあるときの Enter・Tab など）の
    押下にもこれが出る。案B ではその後に、確定の結果に続けて、Sekka が返した元のキーの `WM_KEYDOWN` と
    `WM_KEYUP` が1つずつ届く（`scan=` は押したキーと同じ値）。離したときの `WM_KEYUP vk=0xE5
    VK_PROCESSKEY … up` が出ることもある。
  - `WM_IME_COMPOSITION lparam=0x… GCS_RESULTSTR|…` のように `GCS_RESULTSTR` が立った行が確定の結果。
    その後に確定した文字の `WM_IME_CHAR ch=U+XXXX` と `WM_CHAR ch=U+XXXX` が続く。`GCS_COMPSTR` は
    未確定の文字の更新。
  - 文字のメッセージ（`WM_CHAR`・`WM_SYSCHAR`・`WM_IME_CHAR`）は `ch=U+XXXX` と、表示できればその文字。
    そのほかの `WM_IME_*` は `wparam=0x… lparam=0x…`。
- 診断アプリは受けたものを窓に出すだけで、ファイル・レジストリ・ネットワークには何も書かない。メッセージは
  すべて既定の処理（`DefWindowProcW`）に渡すので、IME の振る舞いは普通の IMM32 の窓と同じ。

### 10. 設定のダイアログと設定ファイル（M026）

「M026 の確認の表」で使う。設定ファイルの書き方と8項目は、設定の文書 `windows-sekka/docs/settings.md` に
ある。

- **PowerShell の権限**: 作者の仮想環境（WinBoat の Windows 11）は UAC が切れていて、PowerShell は
  管理者として開く。それでよい。UAC が切れていると、管理者の PowerShell も自分の利用者のまま動くので、
  `$env:APPDATA`（`%APPDATA%`）と HKCU は自分の利用者のものを指す。UAC が入っている普通の Windows では、
  設定ファイル（`$env:APPDATA`）と HKCU の Run（準備 7）を触るコマンドは一般ユーザーの PowerShell
  （管理者として実行しない）で打ち、`C:\Program Files` の下を書き換えるコマンド（`Unblock-File`・
  ファイルの置き換え・名前の変更・`regsvr32`）は管理者の PowerShell で打つ。
- **置き方**: `sekka-settings.exe`（artifact `windows-sekka-x64`、準備 2）を `C:\Program Files\Sekka\` に
  置き、準備 4 の `Unblock-File` で印を外す。登録は要らない。
- **起こし方**: エクスプローラで `C:\Program Files\Sekka\` を開き、`sekka-settings.exe` をダブルクリックで
  直接起こす（スタートメニューの入口は M027 のインストーラで足す）。窓のタイトルは「Sekka の設定」。
- **ダイアログの見方**: 上から 辞書のパス・ユーザー辞書のパス（空なら既定の場所）、変換キーの一覧と
  「キーを押して追加」「削除」、SandS のチェック、sticky shift のキーとヒントのキー（それぞれ
  「キーを押して設定」「消す」。空は `なし`）、選択キー（`asdfjkl`・`1234567890`）、候補の配置（縦・横）、
  結果の1行、「保存」「閉じる」。キーは fcitx5 の書き方で出る（Ctrl-J は `Control+j`、`;` は
  `semicolon`）。
  - 「キーを押して…」のボタンを押してから、設定したいキーを押す。ほかの所をクリックするとやめる（Esc も
    キーとして取るので、Esc ではやめない）。文字に含まれる Shift は名前に入らない（US 配列の Shift+`;` は
    `colon`）。Windows が先に使うキー（Win キーとの組み合わせ・Win キーだけ・Alt+Tab・Alt+Esc・
    Ctrl+Esc・Ctrl+Shift+Esc・Ctrl+Alt+Delete）は受け付けない。
  - 「保存」は、不正な値（変換キーが空など）があれば保存せず、その項目を結果の行に出す。保存できたら
    辞書サーバに読み直しを頼み（つながるのを最大2秒、読み直しを最大10秒待つ）、結果を1行で出す:
    「保存しました。次の打鍵から効きます。」（読み直しで問題があれば、その後にサーバの知らせの1行が続く）、
    「保存しました。辞書サーバが動いていないので、次に起きたときに読みます。」など。
  - 「閉じる」は保存せずに閉じる。
- **設定ファイル**: `%APPDATA%\Sekka\config.json`（PowerShell では `"$env:APPDATA\Sekka\config.json"`）。
  読むのは辞書サーバだけで、TIP は読まない。中身は次で見る:

  ```powershell
  Get-Content "$env:APPDATA\Sekka\config.json"
  ```

- **既定値から始める**: 「M026 の確認の表」を打つ前に設定ファイルを消し、サーバを起こし直す
  （「M026 の SandS の先行確認」で書いた `config.json` も消える）:

  ```powershell
  Remove-Item "$env:APPDATA\Sekka\config.json"
  ```

  ファイルが無ければ `Remove-Item` は「見つかりません」のエラーを出すが、それでよい。サーバの起こし
  直しは、タスク マネージャーの詳細で `sekka-server.exe` を終了させ、メモ帳で1文字打つ（最初の打鍵は英字の
  まま入り、知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る。TIP が
  サーバを起こしたら、その1文字を消す）。
- **辞書のパスの確かめに使う2つ目の置き場所**: マスター辞書を `C:\SekkaDict\master-dict.db` に写しておく:

  ```powershell
  New-Item -ItemType Directory -Force "C:\SekkaDict"
  Copy-Item "C:\Program Files\Sekka\master-dict.db" "C:\SekkaDict\master-dict.db"
  ```

### 11. プロトコル版 4 への入れ替えの順（M026）

M026 でパイプのプロトコルが版 4 になった。版 4 のサーバは版 3 以前の TIP をエラーで断り、版 4 の TIP は
版 3 以前のサーバと話せない。入れ替えの途中で版が混ざると、打鍵は英字がそのまま入り、入力位置の近くに
知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る（黙って失敗しない。
`M026-E16` の行）。設定のダイアログも、版の違うサーバには読み直しを頼めず「辞書サーバの版が違います」と
結果の行に出す。そのため、TIP（x64・x86）・サーバ・設定のダイアログの4つは、必ず同じ CI の run から取り、
次の順で入れ替える（ファイルの置き換えは管理者の PowerShell で。準備 10 の PowerShell の権限）。

1. Sekka を使っているアプリ（メモ帳・Edge・Notepad++・ストアアプリ・設定のダイアログ）を閉じる。
2. タスク マネージャーの詳細で `sekka-server.exe` を終了させる。
3. 版の混ざりを確かめる（`M026-E16`）: サーバ（`sekka-server.exe`）だけを新しいもの（版 4）に置き換えて
   準備 4 の `Unblock-File` で印を外し、TIP は前のもの（版 3）のままメモ帳を開いて `kanji` と打つ。英字 `kanji` がそのまま入り、知らせが1回
   出ることを見てから、メモ帳を閉じ、`sekka-server.exe` を終了させる（このメモ帳の打鍵で、版 4 のサーバが
   起きている）。
4. 4つのファイルを置き換える: x64 の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe` を
   `C:\Program Files\Sekka\` に、x86 の `sekka_tip.dll` を `C:\Program Files (x86)\Sekka\` に写し、準備 4 の
   `Unblock-File` で印を外す。`sekka_tip.dll` が「使用中」で置き換えられないときは（エクスプローラなどが
   読み込んでいる）、サインアウトしてサインインし直し、アプリを開く前に置き換える。
5. 登録はそのままでよい（同じ場所・同じ CLSID）。登録を外していたときや、置き場所を変えたときだけ、
   準備 5 の `regsvr32`（x64）と SysWOW64 の `regsvr32`（x86）で登録し直す。
6. アプリを開いて打つ。最初の打鍵から変換できる（サーバが起きていなければ、最初の打鍵で TIP がサーバを
   起こし、その打鍵だけ英字のまま入り知らせが1回出る）。

入れ替えた順と、3 の結果は「M026 の記録」の「入れ替えの順」に書く。

## 確認の表

各行の合否の欄に `合` か `否` を書き、否のときは何が起きたかを備考に書く。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| SC2-1 | 登録（準備 5）の後、設定 → 時刻と言語 → 言語と地域 → 日本語 → 言語のオプション → キーボード を開く | 日本語のキーボードに Sekka が出ている。出ないときは「キーボードの追加」の一覧に Sekka が出るか（出たら追加して以下を続ける）を備考に書く |  |  |
| SC2-2 | メモ帳を開き `Win+Space` を押す | 入力方式の一覧の日本語の下に Sekka が出て、選べる |  |  |
| SC2-3 | `regsvr32 /u` で削除し、設定のキーボードと `Win+Space` の一覧を見る | Sekka が一覧から消える（確かめたら登録し直して以下を続ける） |  |  |
| E2 | 登録した状態で `regsvr32` をもう一度続けて実行し、一覧を見る。次に `regsvr32 /u` で削除した後、登録していない状態でもう一度 `regsvr32 /u` を実行する | `regsvr32` を2回続けても一覧の Sekka は1つ。登録していない状態の `regsvr32 /u` は失敗のダイアログを出しても、一覧と他の IME（Microsoft IME など）を変えない |  |  |
| N5 | 準備 1 で控えた既定の入力方式とキーボードの一覧を、登録の後と削除の後に見比べる | 登録の前後で既定の入力方式と Microsoft IME が変わらない（Sekka が勝手に既定にならない、他の入力方式が消えたり無効になったりしない） |  |  |
| SC3-1 | メモ帳で Sekka を選び、`kanji` と打って Ctrl-J、続けて Enter | プリエディットに かんじ が出て、Enter で かんじ が確定し、その後に改行が1つ入る |  |  |
| SC3-2 | メモ帳で `Kanji` + Ctrl-J、Enter | プリエディットに 漢字 が出て、Enter で 漢字 が確定し、その後に改行が1つ入る |  |  |
| SC3-3 | メモ帳で `kanJi` + Ctrl-J、Enter | プリエディットに 感じ が出て、Enter で 感じ が確定し、その後に改行が1つ入る |  |  |
| SC3-4 | メモ帳で `KAnji` + Ctrl-J、Enter | プリエディットに 漢字 が出て、Enter で 漢字 が確定し、その後に改行が1つ入る |  |  |
| SC4-1 | Edge のアドレスバーで Sekka を選び、`kanji` + Ctrl-J、Enter | アドレスバーのプリエディットに かんじ が出て、Enter で かんじ が確定し、その後に移動（検索）が起きる |  |  |
| SC4-2 | Edge のアドレスバーで `Kanji` + Ctrl-J、Enter | 漢字 が出て確定し、その後に移動が起きる |  |  |
| SC4-3 | Edge のアドレスバーで `kanJi` + Ctrl-J、Enter | 感じ が出て確定し、その後に移動が起きる |  |  |
| SC4-4 | Edge のアドレスバーで `KAnji` + Ctrl-J、Enter | 漢字 が出て確定し、その後に移動が起きる |  |  |
| SC4-5 | Sekka を切った状態で Edge のアドレスバーに `data:text/html,<textarea autofocus></textarea>` を入れて開く（ネットワークは要らない）。ページの中のテキスト欄で Sekka を選び、`kanji` + Ctrl-J、Enter | テキスト欄のプリエディットに かんじ が出て、Enter で かんじ が確定し、その後に改行が1つ入る |  |  |
| SC4-6 | 同じテキスト欄で `Kanji` + Ctrl-J、Enter | 漢字 が確定し、その後に改行が1つ入る |  |  |
| SC4-7 | 同じテキスト欄で `kanJi` + Ctrl-J、Enter | 感じ が確定し、その後に改行が1つ入る |  |  |
| SC4-8 | 同じテキスト欄で `KAnji` + Ctrl-J、Enter | 漢字 が確定し、その後に改行が1つ入る |  |  |
| SC5-1 | メモ帳で `Kanji` + Ctrl-J（プリエディットがある状態）の後に Tab | プリエディットの 漢字 が確定してから Tab が届く（漢字 の後にタブ文字） |  |  |
| SC5-2 | Edge のページの中のテキスト欄（SC4-5 のページ）で `Kanji` + Ctrl-J の後に Tab | 漢字 が確定してから Tab が届く（フォーカスが次へ移るか、テキスト欄の外へ出る） |  |  |
| SC5-3 | メモ帳で、プリエディットが無いときに Ctrl-S と Alt-F を押す | Sekka を使わないときと同じに届く（Ctrl-S で保存のダイアログ、Alt-F でファイルのメニュー） |  |  |
| SC5-4 | Edge で、プリエディットが無いときに Ctrl-S と Alt-F を押す | Sekka を使わないときと同じに届く（Ctrl-S で保存のダイアログ、Alt-F でメニュー） |  |  |
| E7 | メモ帳で `aiu` に続けて間を置かずに Tab を押す（Tab を `u` に重ねるくらい速く）。Ctrl-J は押さない（押さないので `aiu` はローマ字のまま確定する） | `aiu` が確定してから Tab が入り、順序が入れ替わらない（Tab が aiu より前に入らない） |  |  |
| SC6-1 | タスク マネージャーの詳細で `sekka-server.exe` を終了させ、すぐにメモ帳で `kanji` と打つ | 英字 `kanji` がそのまま入り、メモ帳が固まらない |  |  |
| SC6-2 | SC6-1 の直後の画面を見る | 入力位置の近くに小さな知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が約5秒出る。フォーカスはメモ帳のまま（打ち続けられる）。同じ知らせは打つたびには出ない |  |  |
| SC6-3 | 続けてメモ帳で数文字打ち（5秒ほど空けてもう一度打ち）、`Kanji` + Ctrl-J | サーバが起こされ（タスク マネージャーに `sekka-server.exe` が戻る）、変換できるようになる（漢字 がプリエディットに出る） |  |  |

## M024 の確認の表

候補ウィンドウ・選び直し・文字種の切り替え・ヒント・表示属性・ガイドの確かめ。期待は、サーバの
統合テスト（`server/tests/candidates.rs`）で確かめた値と fcitx5-sekka の README（選び直しの操作表、
「ヒントによる候補の絞り込み」、ガイドの段落）と同じ。手確認ではフル辞書（SKK-JISYO.L 由来）を使う
ので、候補の並びそのものは辞書による。下の表はフル辞書でも変わらない語と動きだけを期待に書く。

メモ帳の行は準備 6 のとおりメモ帳で、Edge の行は SC4-5 のページ（`data:text/html,<textarea
autofocus></textarea>`）のテキスト欄で確かめる。「メモ帳と Edge」の行は両方で確かめ、どちらかが否なら
否と書き、備考にどちらで何が起きたかを書く。各行は、前の行の確定が終わった空のプリエディットから
始める。

確定（Enter・ラベルのキー・クリック・ヒントでの確定・次の打鍵での確定）はユーザー辞書に学習され、
同じ読みの第1候補が変わる（学習した語が先に並ぶ）。ヒントでの確定も本体の読み（`Kandou;aida` なら
かんどう）で学習する。表を上から順に打つと、前の行の確定が後の行の第1候補を変える。そのため期待は
特定の語でなく「その時の第1候補」「ヒントのキーを押す前の表示」に対して判定する。表や説明に書いた語
（漢字・間道 など）は、空のユーザー辞書（`%APPDATA%\Sekka\user-dict.db` が無い状態）での例である。
生成したかな（Ctrl-U・Ctrl-I・Ctrl-K で作ったひらがな・カタカナ）の確定は学習しないので、その期待は
学習で変わらない。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M024-SC1-1 | メモ帳で `Kanji` + Ctrl-J + Ctrl-J を打ち、候補ウィンドウを見る。続けて `s`（2つ目のラベルのキー）を押す | プリエディットの近く（下、入らなければ上）に候補ウィンドウが出る。候補は縦に1ページ7件並び、頭に `a. ` `s. ` `d. ` `f. ` `j. ` `k. ` `l. ` のラベルが付き、1ページ目の先頭（その時の第1候補）を選んでいる（色が反転している）。最後の行にページ（`1/2` など）が出る。`s` で2つ目の候補が確定し、改行は入らない。候補ウィンドウは閉じる | 合 |  |
| M024-SC1-2 | メモ帳で `Kanji` + Ctrl-J + Ctrl-J の後、候補ウィンドウの3つ目の候補をマウスでクリックする | クリックした候補が確定し、改行は入らない。候補ウィンドウは閉じる。メモ帳の入力位置にそのまま打ち続けられる | 合 |  |
| M024-SC2-1 | メモ帳と Edge で、`Kou` + Ctrl-J + Ctrl-J（候補ウィンドウが開く）の後に Ctrl-J、Ctrl-N を続けて押し、最後のページで Ctrl-N をもう一度押す | Ctrl-J・Ctrl-N のたびに次のページへ移り、そのページの先頭の候補を選ぶ（プリエディットもその候補になる）。最後のページの次は最初のページに戻る。何も確定しない | 合 |  |
| M024-SC2-2 | メモ帳と Edge で、`Kou` + Ctrl-J + Ctrl-J の後に Ctrl-P、続けてもう一度 Ctrl-P | 最初のページの前は最後のページへ移り、次の Ctrl-P でその前のページへ移る。どちらもそのページの先頭の候補を選ぶ。何も確定しない | 合 |  |
| M024-SC2-3 | メモ帳と Edge で、`Kou` + Ctrl-J + Ctrl-J の後に Ctrl-N、Enter | Ctrl-N で選んだ2ページ目の先頭の候補が確定し、その後に Enter がアプリに届く（メモ帳・Edge のテキスト欄では改行が入る）。候補ウィンドウは閉じる | 合 |  |
| M024-SC2-4 | メモ帳と Edge で、`Kou` + Ctrl-J（第1候補の表示）を見てから Ctrl-J、Ctrl-N、Ctrl-N の後に Esc | 選び直しを始める前の候補（最初の Ctrl-J で出た第1候補）に戻り、候補ウィンドウが閉じる。何も確定しない。プリエディットは変換対象の下線のまま | 合 |  |
| M024-SC2-5 | M024-SC2-4 を Esc の代わりに Ctrl-G で行う | M024-SC2-4 と同じ（選び直しを始める前の候補に戻り、候補ウィンドウが閉じ、何も確定しない） | 合 |  |
| M024-SC2-6 | メモ帳と Edge で、`Kanji` + Ctrl-J + Ctrl-J の後に BackSpace | 候補ウィンドウが閉じ、プリエディットが元のローマ字の最後の1文字を消した `Kanj` になる（入力中の下線）。何も確定しない | 合 |  |
| M024-SC2-7 | メモ帳と Edge で、`Kanji` + Ctrl-J + Ctrl-J の後に Ctrl-L、続けて Ctrl-A | Ctrl-L で `Kanji`（半角英字）の候補に、Ctrl-A で漢字の候補（Ctrl-L の前に選んでいたその時の第1候補）に切り替わる。どちらも候補ウィンドウはその候補を選んだまま開いていて、何も確定しない | 合 |  |
| M024-SC2-8 | メモ帳と Edge で、`Kanji` + Ctrl-J + Ctrl-J の後に、Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E のどれか1つを押す。1つ確かめるたびに Enter で確定し、次のキーは `Kanji` + Ctrl-J + Ctrl-J からやり直す | Ctrl-U → かんじ、Ctrl-I → カンジ、Ctrl-K → カンジ、Ctrl-L → Kanji、Ctrl-E → Ｋａｎｊｉ の候補に切り替わり、候補ウィンドウはその候補を選ぶ。何も確定しない | 合 |  |
| M024-SC2-9 | メモ帳と Edge で、`Kanji` + Ctrl-J（第1候補の表示中、候補ウィンドウは閉じている）の後に Ctrl-K、続けて Enter | Ctrl-K で候補ウィンドウを開かずにプリエディットが カンジ に替わり、Enter で カンジ が確定してから改行が入る | 合 |  |
| M024-SC3-1 | メモ帳と Edge で、`Kandou;aida` + Ctrl-J、続けて Enter | 打っている間のプリエディットは `Kandou;aida` のまま。Ctrl-J で 間道 になり、Enter で 間道 が確定して改行が入る | 合 |  |
| M024-SC3-2 | メモ帳と Edge で、`Kandou` + Ctrl-J（第1候補の表示）の後に `;aida` + Ctrl-J、続けて Enter | `;` で何も確定せずプリエディットが `Kandou;` に戻り（入力中の下線）、`aida` + Ctrl-J で 間道 になる。Enter で 間道 が確定して改行が入る（`Kandou` + Ctrl-J で出た第1候補は確定しない） | 合 |  |
| M024-SC3-3 | メモ帳と Edge で、`Kandou` + Ctrl-J（第1候補の表示）の後に `;ai` を打ち、Esc、続けて Enter | Esc でヒントのキーを押す前の表示（`Kandou` + Ctrl-J で出た第1候補）に戻る（変換対象の下線）。何も確定しない。Enter でその候補が確定して改行が入る | 合 |  |
| M024-SC4-1 | メモ帳と Edge で `Kanji` を打ち（下線を見る）、Ctrl-J を押し（下線を見る）、Ctrl-J でもう一度（下線を見る）、Esc、Enter | 打っている間（入力中）は点線の下線、Ctrl-J の後の第1候補（変換対象）は太い実線の下線で、見た目が違う。選び直し中も太い実線。Enter で確定した候補には下線が残らない | 合 |  |
| M024-SC4-2 | メモ帳と Edge で `Kanji` + Ctrl-J の後に `Nihongo` を打ち、その後は何も押さずに待つ | `N` を打った時点で `Kanji` + Ctrl-J で出た第1候補が確定する。ローマ字を打つたびにプリエディットの近く（候補ウィンドウと同じ場所・同じ見た目の小さな窓）に、いま Ctrl-J を押したら出る第1候補が `[日本語]` の形で出る（`nihongo` なら `[にほんご]`）。最初の Ctrl-J から約30秒たつと、何も押さなくてもガイドが消える。消えたときにプリエディット（Nihongo）も文書の文字も変わらない | 合 |  |
| M024-SC5-1 | Edge のテキスト欄で `Kou` + Ctrl-J + Ctrl-J の後、ラベルのキー（例: `d`）で確定する。同じことを、Ctrl-N・Ctrl-P でページを移ってからラベルのキーで、候補のクリックで、それぞれ行う。最後に続けて `aiu` と打つ | どの選び方の間も、Edge のテキスト欄のフォーカスとカーソル（点滅）が保たれ、候補ウィンドウが前面のウィンドウにならない（Edge のタイトルバーが非活性の色にならない）。最後の `aiu` がそのままテキスト欄に入る | 合 |  |
| M024-E8 | メモ帳で `Kanji` + Ctrl-J の後に `Nihongo` を打ち、ガイドが出ている間に Alt-Tab で別のアプリ（Edge のテキスト欄。何か文字を入れておく）へ切り替え、30秒以上待ってから両方の文字を見る | 切り替えた時点でガイドが消える。30秒たっても、時間が来ても、メモ帳の文字・Edge の文字のどちらも書き換わらない（何も消えない・増えない） | 合 |  |
| M024-E9 | メモ帳で `Kanji` + Ctrl-J の後に `Kou` と打ち、ガイドを見ながら数秒おきに1文字ずつ打ち足す（`Kous` → `Kousi` など）。その後は何も押さずに待つ | 打つたびにガイドが新しい第1候補に置き換わる（重ならない）。打ち足しても時間は延びず、最初の Ctrl-J から約30秒でガイドが消える | 合 |  |
| M024-E14 | わざと違う版の組を置く: 準備 2 で取った `sekka_tip.dll` と、M023 の run の artifact の `sekka-server.exe`（版 1）を置いてメモ帳で `Kanji` + Ctrl-J と打つ。確かめたら、同じ artifact の2つに戻す | 英字 `Kanji` がそのまま入り、Ctrl-J もそのままメモ帳に届く（メモ帳が固まらない）、入力位置の近くに知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る。黙って何も起きないことは無い | 合 |  |

## M025 の確認の表

単語登録（Ctrl-R）の表示、登録と学習の共有（メモ帳・Edge・Notepad++ の 32 ビット版・選んだストアアプリ）、
32 ビットのアプリ、ストアアプリ、サーバを起こし直した後とサインインし直した後の永続の確かめ。準備 1〜8
（x64 と x86 の TIP の登録、HKCU の Run への登録、Notepad++ の 32 ビット版と選んだストアアプリ）を
済ませてから、表を上から順に打つ（準備 9 の診断アプリは、この表でなく「M025 の IMM32 の確認の表」で
使う）。各行は、前の行の確定が終わった空のプリエディットから始める。
Edge の行は SC4-5 のページ（`data:text/html,<textarea autofocus></textarea>`）のテキスト欄で、ストアアプリの
行は準備 8 で選んだストアアプリの文字の欄で確かめる。

学習の注: 確定（Enter・ラベルのキー・クリック・次の打鍵での確定）はユーザー辞書に学習され、同じ読みの
第1候補が変わる。登録（Ctrl-R から Enter）した語は、次にその読みを変換したときの第1候補になる。表を
上から順に打つと、前の行の確定・登録が後の行の第1候補を変える（M023・M024 の表を先に打った後でも
変わる）。そのため期待は特定の語でなく「その時の第1候補」「Ctrl-R を押す直前の表示」に対して判定する。
表や説明に書いた語（石・席・漢字 など）は、空のユーザー辞書（`%APPDATA%\Sekka\user-dict.db` が無い
状態）とフル辞書（SKK-JISYO.L 由来、準備 3）での例である。組み立て中の語を作る段の確定も学習されうる。

登録に入る打ち方と前提: 期待は fcitx5-sekka の README の単語登録の節と、サーバの統合テスト
（`server/tests/registration.rs`。テスト用の辞書で `Sekka` + Ctrl-J + Ctrl-R、`Seki` + Ctrl-J、`Ka` +
Ctrl-J、Enter で 石火 を登録する打鍵列など）で確かめた値から書いた。手確認はフル辞書なので、次を前提に
する。

- 「辞書に無い読み」には、SKK-JISYO.L（準備 3 の固定コミット）に見出しが無いことを確かめた読み
  `いしび`（`Ishibi`）・`いしか`（`Ishika`）・`いしいし`（`Ishiishi`）・`ひいし`（`Hiishi`）を使う。辞書に
  無い読みの Ctrl-J の第1候補は、あいまい検索で近い読みの語か、読みのひらがな（例: いしび）になる。
  どちらでも Ctrl-R で登録に入れる（変換中であればよい）。
- 組み立てる語は Sekka 自身の変換で作る。空のユーザー辞書なら `Ishi` + Ctrl-J は 石、`Seki` + Ctrl-J
  は 席、`Hi` + Ctrl-J + Ctrl-J の2つ目（ラベル `s`）は 火 になる（フル辞書の並び）。学習の後は
  その時の第1候補・その時の2つ目になる。
- 表示: 登録中は、アプリの入力位置（composition）に読み（いちばん外側の段の読み、入力中の点線の下線、
  カーソルは末尾）が出る。プリエディットの近くのポップアップ（候補ウィンドウと同じ場所・同じ見た目の
  窓）の1行目に灰色のプロンプト（libsekka のまま。いちばん外側の段は `登録 `、入れ子の段は
  `<その段の読み> 登録 `）、2行目に組み立て中の語と縦棒のカーソルが出る。組み立て中に Ctrl-J を
  もう一度押すと、同じポップアップにプロンプト・語・ラベル付きの候補（libsekka の順のまま）とページの
  行が出る。
- 登録中にサーバに届かなくなったときは、見えている読みが確定する（`SC6-1` と同じく英字がそのまま入り、
  知らせが1回出る）。この表では確かめない。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M025-E1 | メモ帳で `Kanji` + Ctrl-J（その時の第1候補の表示）を見てから Ctrl-R を押す。ポップアップと composition を見たら Esc | Ctrl-R の直後（語が空）も composition は終わらず、読み かんじ が入力中の下線で残る。ポップアップの1行目に灰色の `登録 `、2行目は空で左端に縦棒のカーソル。何も確定しない。Esc でポップアップが消え、Ctrl-R を押す直前の表示（その時の第1候補、変換対象の下線）に戻る | 合 |  |
| M025-SC1-1 | メモ帳で `Ishibi` + Ctrl-J（その時の第1候補を控える）、Ctrl-R。続けて `Ishi` + Ctrl-J、`Hi` + Ctrl-J + Ctrl-J を打ち、ポップアップの候補から 火（空のユーザー辞書なら2つ目、ラベル `s`）をラベルのキーで選ぶ。Enter。続けて `Ishibi` + Ctrl-J、Enter | Ctrl-R で composition に いしび（入力中の下線）、ポップアップに `登録 ` と空の語（カーソル）が出る。`Ishi` を打つ間は語の行が いし（カーソルは末尾）、Ctrl-J で その時の第1候補（例: 石）になる。`Hi` + Ctrl-J + Ctrl-J でポップアップにプロンプト・語・ラベル付きの候補とページの行が出て、ラベルのキーで選んだ候補が語の末尾に入る（例: 石火）。この間 composition は いしび のまま。Enter で composition が組み立てた語（例: 石火）に替わって確定し、ポップアップが消え、改行は入らない（Enter はアプリに届かない）。次の `Ishibi` + Ctrl-J では、その語がその時の第1候補に出る（Ctrl-R の前に控えた候補ではない）。Enter でその語が確定する | 合 |  |
| M025-SC1-2 | メモ帳で `Kanji` + Ctrl-J（その時の第1候補を控える）、Ctrl-R、`Seki` + Ctrl-J、Esc。続けて Enter | Esc でポップアップが消え、composition が Ctrl-R を押す直前の表示（控えたその時の第1候補、変換対象の下線）に戻る。何も確定・登録されない。Enter でその候補が確定して改行が入る | 合 |  |
| M025-SC1-3 | M025-SC1-2 を Esc の代わりに Ctrl-G で行う | M025-SC1-2 と同じ（Ctrl-R を押す直前の表示に戻り、何も確定・登録されない。Enter でその候補が確定して改行が入る） | 合 |  |
| M025-SC1-4 | メモ帳で `Ishika` + Ctrl-J（その時の第1候補を控える）、Ctrl-R、`Kanji` + Ctrl-J（語の行にその時の第1候補）を打ち、Alt+Tab で別のアプリ（Edge）へ移り、数秒してメモ帳へ戻る。続けて `Ishika` + Ctrl-J | 別のアプリへ移った時点でポップアップが消え、メモ帳には何も確定されない（読み いしか も、組み立てていた語も、Ctrl-R の前の候補も残らない）。戻った後の `Ishika` + Ctrl-J は控えた候補と同じで、組み立てていた語が第1候補にならない（何も登録されていない）。アプリが自分で composition を終えた場合に読みが残るのは許す（備考に書く） | 合 | 1回目（2026-12-10、run 48404473586）: 合 — 「Alt+Tab で Edge へ移ると、メモ帳が自分で composition を終え、Ctrl-R で composition に出ていた読み いしか（平仮名）を確定して残した。戻った後の `Ishika` + Ctrl-J は控えた候補と同じで、登録はされていない。裁定（2026-12-10）『(1)で良いと思う』: 合・備考に記録。登録中の OnKillThreadFocus で読みを消す直しは後の milestone へ」 |
| M025-E2 | メモ帳で `Kanji` + Ctrl-J（その時の第1候補を控える）、Ctrl-R、`Seki` + Ctrl-J、Ctrl-R（入れ子）。続けて `Ishi` + Ctrl-J、Enter、Esc、Enter。次に、もう一度 `Kanji` + Ctrl-J、Ctrl-R、`Seki` + Ctrl-J、Ctrl-R、`Ishi`、Esc、Esc、Enter | 2回目の Ctrl-R で composition は かんじ のまま、ポップアップの1行目が `せき 登録 `、語は空になる。`Ishi` + Ctrl-J で語が その時の第1候補（例: 石）、プロンプトは `せき 登録 ` のまま。Enter で内側の段が終わり（その語を せき に登録、何も確定しない）、1行目が `登録 `、語が内側で登録した語に戻る。Esc で外側の段も取り消され、Ctrl-R を押す直前の表示（控えた候補）に戻り、Enter でそれが確定する（かんじ には何も登録されない）。2回目の手順では、最初の Esc で `せき 登録 ` の段だけが取り消され、1行目が `登録 `、語が `Seki` + Ctrl-J で出た候補に戻る。次の Esc で Ctrl-R を押す直前の表示に戻り、Enter でそれが確定する | 合 |  |
| M025-E3 | メモ帳で `Kanji` + Ctrl-J、Ctrl-R の後に、語が空のまま Enter。続けて Esc、Enter。次に `OkonaU` + Ctrl-J、Ctrl-R、Enter | 語が空の Enter は何もしない（登録のまま、ポップアップと composition の かんじ はそのまま、何も確定せず改行も入らない）。Esc で Ctrl-R の前の表示に戻り、Enter でその候補が確定する。`OkonaU` + Ctrl-J（送り仮名付きの変換、その時の第1候補。空のユーザー辞書なら 行う）の Ctrl-R は何もしない（ポップアップが出ず、表示は変わらず、何も確定しない）。Enter でその候補が確定して改行が入る（fcitx5-sekka の README と同じ） | 合 |  |
| M025-SC2-1 | メモ帳で `Kou` + Ctrl-J + Ctrl-J を打ち、候補ウィンドウの2つ目をラベル `s` で確定する（その語を控える）。1秒以上待ってから Edge のテキスト欄で `Ishibi` + Ctrl-J、Enter、`Kou` + Ctrl-J + Ctrl-J を見て Esc、Enter | Edge の `Ishibi` + Ctrl-J のその時の第1候補が M025-SC1-1 でメモ帳で登録した語。`Kou` の候補ウィンドウの先頭（その時の第1候補）がメモ帳で控えた語で、並びがメモ帳で次に `Kou` + Ctrl-J + Ctrl-J を打ったときと同じ | 合 |  |
| M025-SC2-2 | M025-SC2-1 の Edge の手順を Notepad++ の 32 ビット版で行う | Edge と同じ（登録した語と、学習した語がその時の第1候補に出て、並びがメモ帳と同じ） | 合 |  |
| M025-SC2-3 | M025-SC2-1 の Edge の手順を選んだストアアプリで行う | Edge と同じ | 合 |  |
| M025-SC2-4 | 選んだストアアプリで `Hiishi` + Ctrl-J、Ctrl-R、`Hi` + Ctrl-J、`Ishi` + Ctrl-J、Enter（組み立てた語を控える）。Notepad++ の 32 ビット版で `Ishiishi` + Ctrl-J、Ctrl-R、`Ishi` + Ctrl-J、`Ishi` + Ctrl-J、Enter（組み立てた語を控える）。1秒以上待ってからメモ帳で `Hiishi` + Ctrl-J、Enter、`Ishiishi` + Ctrl-J、Enter | ストアアプリと Notepad++ でそれぞれ控えた語が確定する。メモ帳の `Hiishi` + Ctrl-J のその時の第1候補がストアアプリで登録した語、`Ishiishi` + Ctrl-J のその時の第1候補が Notepad++ で登録した語 | 合 |  |
| M025-SC3-1 | Notepad++ の 32 ビット版の新しいタブで、`kanji` + Ctrl-J、Enter、`Kanji` + Ctrl-J、Enter、`kanJi` + Ctrl-J、Enter、`KAnji` + Ctrl-J、Enter（「確認の表」の SC3-1〜SC3-4 と同じ打鍵） | メモ帳と同じ結果: `kanji` は かんじ、`Kanji`・`KAnji` は その時の第1候補（空のユーザー辞書なら 漢字）、`kanJi` は その時の第1候補（空のユーザー辞書なら 感じ）がプリエディットに出て、Enter でそれが確定し、その後に改行が1つ入る | 合 | 1回目（2026-12-10、run 48404473586）: 否 — 「Enter で候補は確定するが、改行が入らない（Notepad++ 32 ビット版）。M025-SC3-3 の Tab は確定の後に届いた」。INTENT C3 で M025 の中で直すと裁定。2回目（2026-12-11、run 48564363146、案A）: 否 — 「Enter を押すと変換後の文字が下へずれるように見える」（改行が確定した語の前に入った）。3回目（2026-12-11、run 48785436791、案B）: 合 — 入力補完を切った状態。1回目は否（改行が入らない）、2回目（案A）は否（改行が語の前に入る） |
| M025-SC3-2 | M025-SC3-1 と同じ打鍵を選んだストアアプリで行う（1行の欄なら改行の代わりに、そのアプリの Enter の働きが起きる） | メモ帳と同じ候補がプリエディットに出て、Enter でそれが確定し、その後に Enter がアプリに届く | 合 |  |
| M025-SC3-3 | Notepad++ の 32 ビット版で `Kanji` + Ctrl-J（プリエディットがある状態）の後に Tab。続けて、プリエディットが無いときに Ctrl-S と Alt-F を押す | Tab: プリエディットのその時の第1候補が確定してから Tab が届く（候補の後にタブ文字）。Ctrl-S・Alt-F: Sekka を使わないときと同じに届く（Ctrl-S で保存のダイアログ、Alt-F でファイルのメニュー） | 合 | 1回目（2026-12-10、run 48404473586）: 合。2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 — 入力補完を切った状態 |
| M025-E9 | タスク マネージャーの詳細で `sekka-server.exe` を終了させる（サインインし直さない）。すぐに Notepad++ の 32 ビット版で `kanji` と打ち、5秒ほど空けて数文字打ち、`Kanji` + Ctrl-J、Enter | 最初の打鍵は英字 `kanji` がそのまま入り、Notepad++ が固まらず、入力位置の近くに知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出る。x86 の TIP が 64 ビットのサーバを起こし、タスク マネージャーの詳細に `sekka-server.exe` が戻る（プラットフォームの列が 64 ビット）。続く `Kanji` + Ctrl-J でその時の第1候補に変換でき、Enter で確定する | 合 |  |
| M025-SC4-1 | ここまでの登録と学習の後、最後の確定から1秒以上待ってから、タスク マネージャーの詳細で `sekka-server.exe` を終了させる。メモ帳で数文字打ってサーバを起こし（最初の打鍵は英字のまま入り知らせが出る）、5秒ほど空けて `Ishibi` + Ctrl-J、Enter、`Kou` + Ctrl-J + Ctrl-J を見て Esc、Enter | サーバが起き直り、`Ishibi` + Ctrl-J のその時の第1候補が M025-SC1-1 で登録した語、`Kou` の候補ウィンドウの先頭が M025-SC2-1 で学習した語で、並びが止める前と同じ（登録と学習が残っている） | 合 |  |
| M025-SC4-2 | サインアウトしてサインインし直す。ほかのアプリで何も打たずに、タスク マネージャーの詳細に `sekka-server.exe` が出た（HKCU の Run でサーバが起きた）のを見てから、最初に選んだストアアプリを開いて `Kanji` + Ctrl-J、Enter | 最初の打鍵から変換できる（Run で起きたサーバにつながる。英字がそのまま入らず、知らせも出ない）。その時の第1候補が確定する。サインインの直後の Run の起動の遅延の間（`sekka-server.exe` が出る前）に打った打鍵は、英字のまま入り知らせが1回出る（黙って失敗しない。遅延の間に打ってしまったときは備考に書く） | 合 | 1回目（2026-12-10、run 48404473586）: 否 — 「サインインの直後は Run の起こし方の遅延でサーバが未起動で、最初の打鍵で『辞書サーバにつながりません』の知らせが出た（その後すぐ変換できた）。`sekka-server.exe` が起きるまで待てば知らせは出ず、最初の打鍵から変換できた。裁定（2026-12-10）『(1) 遅延を受け入れ SC4・E11 の書き方を直す』」（INTENT C2 で期待を直した）。2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 — 1回目は否（遅延の間に打って知らせが出た。INTENT C2 で書き方を直した） |
| M025-SC4-3 | M025-SC4-2 の後、メモ帳で `Ishibi` + Ctrl-J、Enter、`Hiishi` + Ctrl-J、Enter、`Ishiishi` + Ctrl-J、Enter、`Kou` + Ctrl-J + Ctrl-J を見て Esc、Enter | サインインし直す前に登録した語（M025-SC1-1・M025-SC2-4）がそれぞれの読みのその時の第1候補に出て、`Kou` の候補ウィンドウの先頭と並びがサインインし直す前と同じ | 合 |  |
| M025-SC5-1 | 準備 8 の選び方で選んだストアアプリについて、Process Explorer の `Integrity Level` 列を見て、そのアプリで `Kanji` + Ctrl-J、Enter と打ち、Sekka で変換できることを確かめる | 選んだストアアプリの名前と、`Integrity Level` 列が `AppContainer` であること、そのアプリで変換できた（その時の第1候補が確定した）こと（サーバのパイプは AppContainer に AC だけを許すので、変換できれば LPAC でない）を記録欄に書いてある | 合 | 1回目（2026-12-10、run 48404473586）: 合 — 「付箋（`Microsoft.Notes.exe`）。Integrity 列は AppContainer。…。サーバのパイプは AC だけを許すので、付箋で変換できたことから LPAC でない」（中略は、手順書の旧い見分け方〔プロパティのグループの一覧〕が誤りだったという指摘で、INTENT C4 で見分け方を直した。全文は PR #28 の1回目の記録）。2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 — Process Explorer の列の名前は `Integrity Level`（View → Select Columns → Process Image）。付箋（Microsoft.Notes.exe）は AppContainer で、変換できた |
| M025-SC5-2 | Notepad++ を起動した状態で、タスク マネージャーの詳細のプラットフォーム（またはアーキテクチャ）の列を見る | Notepad++ の版（8.9.9.1 の 32-bit x86 版）と、`notepad++.exe` が 32 ビットと出ることを記録欄に書いてある | 合 |  |

注:

- `M025-SC1-4`: TIP が composition を終えたときは、TIP が composition の読みを消してから終えるので、
  何も残らない。アプリが自分で composition を終えた場合（フォーカスの移り方による）は、読みが文書に
  残ることがある。そのときも登録はされない。
- `M025-SC4-1`・`M025-SC4-3`: 学習と登録は、確定のたびに sled の背景の書き出し（約 500ms）で
  `user-dict.db` に書かれる。サーバを止める直前（約 500ms）の学習と登録は失われうる（受け入れた
  制約）。そのため確定から1秒以上待ってから止める。
- `M025-E9`: HKCU の Run は、サインインのときにだけ働く。この行はサインインし直さずに、x86 の TIP が
  サーバを起こすことを確かめる。ストアアプリの TIP はサーバを起こさないので、ストアアプリで最初に打つ
  確かめはサインインし直した直後（`M025-SC4-2`）だけで行う。
- `M025-SC4-2`: サインインの直後は Windows が Run の起動を遅らせることがある（準備 7）。この行は
  サーバが起きたのを見てから打つ。遅延の無い起こし方は M027 のインストーラで決める。

## M025 の IMM32 の確認の表

1回目の手確認で `M025-SC3-1` が否だった（Notepad++ の 32 ビット版で、Enter で確定はするが改行が入らない。
`M025-SC3-3` の Tab は届いた）。直しは2回あった。

- 1回目の直し（案A）: TIP は CUAS の文脈でだけ、libsekka が「確定してから素通し」と判定したキー
  （プリエディットがあるときの Enter・Tab など）を Test 段で確定して、キーをアプリへ素通しした。2回目の
  手確認（2026-12-11、CI の run 48564363146 の artifact）で `M025-IMM-1`・`M025-SC3-1` が否だった:
  Notepad++ で改行が確定した語の**前**に入り、診断アプリでは元のキー（`WM_KEYDOWN vk=0x09 VK_TAB`）が
  確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`・`WM_IME_CHAR`・`WM_IME_ENDCOMPOSITION`）より先に出た。
- 今の直し（案B）: TIP は CUAS の文脈でだけ、確定してから素通しするキーを Test 段・本番段とも食べ、
  本番段で確定を書いた後、元のキー（押下の `WM_KEYDOWN` と、離したときの `WM_KEYUP`）を同じスレッドの
  フォーカスのある窓へ post で返す。Test 段で食べるので押下は `VK_PROCESSKEY` に置き換わり、返したキーは
  確定の結果の後に届く。メモ帳・Edge・ストアアプリなどの普通の TSF の文脈では何も変わらない（キーを
  食べず、返しもしない）。

この表は、案B の直しの入った同じ CI の run の artifact から、x64 と x86 の TIP・サーバ・診断アプリ
（`sekka-imm-probe.exe`、準備 9）を取り、準備 2・4 のとおり入れ替えてから打つ（入れ替えの前にサーバを
終了させ、TIP を読み込んでいるアプリを閉じる。登録はそのままでよい）。Notepad++ の行は、Notepad++ の
32 ビット版の新しい空のタブで、行の頭から打つ（準備 8 で入力補完を切ってある）。期待は「その時の第1候補」
に対して判定する（「M025 の確認の表」の学習の注）。

再確認の範囲（3回目、案B の直しの後）: 打ち直すのは、この表の7行と、「M025 の確認の表」の `M025-SC3-1`・
`M025-SC3-3`（直しが効く行）・`M025-SC4-2`・`M025-SC5-1`（2回目に報告が無かった、期待を直した行）の4行。
「M025 の確認の表」のほかの行は1回目の記録のまま。再確認した行の1回目・2回目の否は備考に残す。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M025-IMM-1 | Notepad++ の 32 ビット版で `kanji` + Ctrl-J、Enter、`Kanji` + Ctrl-J、Enter | それぞれ確定した語（かんじ、その時の第1候補）の後に改行が1つ入り、次の語は次の行の頭に入る（改行が語の前に入らない、改行が抜けない・二重にならない） | 合 | 2回目（2026-12-11、run 48564363146、案A）: 否 — 「Enter を押すと変換後の文字が下へずれるように見える」（Notepad++ の 32 ビット版で、Enter の改行が確定した語の前に入った）。3回目（2026-12-11、run 48785436791、案B）: 合 — 入力補完を切った状態。2回目（案A）は否（改行が語の前に入った） |
| M025-IMM-2 | Notepad++ の 32 ビット版で `Kanji` + Ctrl-J、Tab | その時の第1候補の後にタブ文字が1つだけ入る（タブ文字が語の前に入らない、抜けない・二重にならない） | 合 | 2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 — 入力補完を切った状態で、語の後にタブが1つ入った。入力補完が有効なときは、語が先に入って補完の一覧が出るので、その Tab は補完の選択に使われタブ文字は入らない（英字を直接打ったときと同じ Notepad++ の動き。診断アプリでは語の後に Tab が1つ届くことを M025-IMM-4 で確かめた）。作者の判断で合とし、手順書の Notepad++ の準備に「入力補完を切る」を足す。利用者の裁定（2026-12-11）「(1) IMM-2 は合、手順書に入力補完を切るを足す」 |
| M025-IMM-3 | 診断アプリ（x86、`Sekka IMM probe (x86)`）の窓で Sekka を選び、`Kanji` + Ctrl-J、Enter | `text:` の行が、その時の第1候補の後に `<CR>` が1つ。Enter の押下では、まず `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` が出て、続いて確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`、その語の `WM_IME_CHAR`、`WM_IME_ENDCOMPOSITION`）が出て、その後に返したキーの `WM_KEYDOWN vk=0x0D VK_RETURN scan=0x1C` がちょうど1つ出る。`WM_CHAR ch=U+000D` はその語の `WM_CHAR` の後に1つ。最後に `WM_KEYUP vk=0x0D VK_RETURN scan=0x1C up` がちょうど1つ（返した `WM_KEYDOWN` の後）出る。その前に離したときの `WM_KEYUP vk=0xE5 VK_PROCESSKEY … up` が出てもよい。備考に Enter の押下から後のメッセージの行をそのまま書き写す | 合 | 2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 — `text:` の行は `漢字<CR>…`（画面写しの1行目） |
| M025-IMM-4 | 診断アプリ（x86）で `Kanji` + Ctrl-J、Tab | `text:` の行が、その時の第1候補の後に `<TAB>` が1つ。Tab の押下では、まず `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` が出て、続いて確定の結果（`WM_IME_COMPOSITION … GCS_RESULTSTR`、その語の `WM_IME_CHAR`、`WM_IME_ENDCOMPOSITION`）が出て、その後に返したキーの `WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F` がちょうど1つ出る。`WM_CHAR ch=U+0009` はその語の `WM_CHAR` の後に1つ。最後に `WM_KEYUP vk=0x09 VK_TAB scan=0x0F up` がちょうど1つ（返した `WM_KEYDOWN` の後）出る。その前に離したときの `WM_KEYUP vk=0xE5 VK_PROCESSKEY … up` が出てもよい。備考に Tab の押下から後の行をそのまま書き写す | 合 | 2回目（2026-12-11、run 48564363146、案A）: 合否の報告なし。診断アプリの `Kanji` + Ctrl-J、Tab の記録（作者の画面写しから書き写したもの）: `106 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F` / `107 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE\|GCS_RESULTSTR\|GCS_RESULTCLAUSE` / `108 WM_IME_CHAR ch=U+6F22 漢` / `109 WM_IME_CHAR ch=U+5B57 字` / `110 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0` / `111 WM_IME_NOTIFY wparam=0xF lparam=0x1404F7` / `112 WM_IME_NOTIFY wparam=0x10E lparam=0x0` / `113 WM_CHAR ch=U+0009` / `114 WM_CHAR ch=U+6F22 漢` / `115 WM_CHAR ch=U+5B57 字` / `116 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up`。3回目（2026-12-11、run 48785436791、案B）: 合 — Tab の押下から後の行: `487 WM_KEYDOWN vk=0xE5 VK_PROCESSKEY scan=0x0F` / `488 WM_IME_COMPOSITION lparam=0x1C00 GCS_RESULTREADCLAUSE\|GCS_RESULTSTR\|GCS_RESULTCLAUSE` / `489 WM_IME_CHAR ch=U+6F22 漢` / `490 WM_IME_CHAR ch=U+5B57 字` / `491 WM_IME_ENDCOMPOSITION wparam=0x0 lparam=0x0` / `492 WM_IME_NOTIFY wparam=0xF lparam=0x1506AD` / `493 WM_IME_NOTIFY wparam=0x10E lparam=0x0` / `494 WM_CHAR ch=U+6F22 漢` / `495 WM_CHAR ch=U+5B57 字` / `496 WM_KEYDOWN vk=0x09 VK_TAB scan=0x0F` / `497 WM_CHAR ch=U+0009` / `498 WM_KEYUP vk=0xE5 VK_PROCESSKEY scan=0x0F up` / `499 WM_KEYUP vk=0x09 VK_TAB scan=0x0F up` |
| M025-IMM-5 | メモ帳で `Kanji` + Ctrl-J、Enter と `Kanji` + Ctrl-J、Tab | 直しの前と同じ（その時の第1候補が確定し、その後に改行が1つ、タブ文字が1つ入る） | 合 | 2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 |
| M025-IMM-6 | Edge（SC4-5 のページのテキスト欄）で M025-IMM-5 と同じ打鍵 | M025-IMM-5 と同じ | 合 | 2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 |
| M025-IMM-7 | 選んだストアアプリ（付箋）で M025-IMM-5 と同じ打鍵 | M025-IMM-5 と同じ（1行の欄なら、改行の代わりにそのアプリの Enter の働きが起きる） | 合 | 2回目: 報告なし。3回目（2026-12-11、run 48785436791、案B）: 合 |

注:

- 次のどれかに当たるときは否とし、診断アプリの窓の行（`text:` の行と、押下から後のメッセージの行）を
  備考にそのまま書き写す: 改行・タブが語の前に入る・抜ける・二重になる。返したキー（`WM_KEYDOWN vk=0x0D`・
  `WM_KEYDOWN vk=0x09`）が確定の結果より先に出る・2つ出る・出ない。返したキーの `WM_KEYUP`
  （`WM_KEYUP vk=0x0D`・`WM_KEYUP vk=0x09`）が無い・2つ出る・返した `WM_KEYDOWN` より先に出る。
- 押下に `WM_KEYDOWN vk=0xE5 VK_PROCESSKEY` が出るのは案B の期待どおりで、否としない（案A の期待とは
  違う）。
- 診断アプリの行の並びは、窓が受けた順のまま。並びも見る。
- 続けて速く打ったとき、Enter を押し続けたとき、Ctrl+Enter など修飾つきのキーで気づいたことがあれば、
  記録の「気づいたこと」に書く。

## M026 の SandS の先行確認

M026 の最初に、SandS の Space の単独タップを文字の確定で出す方式（サーバは、libsekka が離しの時点で
「Space を届けて」と返すキーを、必ずその文字の確定に替える）が、メモ帳と Edge で Linux（fcitx5-sekka）と
同じ結果になるかを確かめる。確かめるのは、Space だけを押して離すと空白が1つ入るか（押しっぱなしの
リピートでも1つ）、Space を押している間の英字が大文字になるか、Space を押している間の英字以外のキーと
プリエディットがあるときのタップが Linux と同じか、の3つ。期待は fcitx5-sekka の README の「SandS と
sticky shift」の節と、サーバの統合テスト（`server/tests/settings.rs` の `e6_sands`）で確かめた打鍵列から
書いた。どれかの行が否なら、残りの行を打った後に作者がそこで止めて相談する（キーの送り返しの決定を
作り直すことになる）。

設定のダイアログはまだ無い（M026 の後の wave で足す）。この確かめでは `config.json` を手で書いて SandS を
on にし、サーバを起こし直して読ませる（サーバは起動のときに設定ファイルを読む）。

準備:

- バイナリ: M026 の wave 1 の Windows の CI の run の artifact `windows-sekka-x64`（`sekka_tip.dll`・
  `sekka-server.exe`）と `windows-sekka-x86`（`sekka_tip.dll`）を、準備 2〜5 のとおり3つとも同じ run から
  取って入れ替える（入れ替えの前にサーバを終了させ、TIP を読み込んでいるアプリを閉じる。登録はそのまま
  でよい）。パイプのプロトコルは版 3 のまま（M025 と同じ）。
- 設定ファイルを書く。一般ユーザーの PowerShell（管理者として実行しない。UAC が切れている WinBoat の
  仮想環境では PowerShell が管理者として開くが、それでよい。`$env:APPDATA` は同じ利用者のものを指す。
  準備 10 の PowerShell の権限）で次を打つ（`%APPDATA%` と
  `\"` はコマンドプロンプトの書き方で、PowerShell ではそのまま打てないので、`$env:APPDATA` と単引用符を
  使う）:

  ```powershell
  New-Item -ItemType Directory -Force "$env:APPDATA\Sekka"
  Set-Content -Encoding utf8 -Path "$env:APPDATA\Sekka\config.json" -Value '{"SandS": true}'
  Get-Content "$env:APPDATA\Sekka\config.json"
  ```

  最後の行の出力が `{"SandS": true}` であればよい。Windows PowerShell 5.1 の `-Encoding utf8` は先頭に
  BOM を付けるが、サーバは BOM 付きのファイルも読む。書いていない項目（変換キー・ヒントのキー・選択キー
  など）は既定値のまま（変換キーは Ctrl-J）。
- サーバを起こし直す: タスク マネージャーの詳細で `sekka-server.exe` を終了させ、メモ帳で1文字打つ。
  最初の打鍵は英字のまま入り、入力位置の近くに知らせ「Sekka: 辞書サーバにつながりません（英字をそのまま
  入力しています）」が1回出る（M023 のまま）。TIP がサーバを起こし、`sekka-server.exe` が詳細に戻ったら、
  その1文字を消してから表を打つ。HKCU の Run（準備 7）でサーバが起きる環境なら、サインアウトして
  サインインし直してもよい。
- 確かめ終わったら設定を戻す: `Remove-Item "$env:APPDATA\Sekka\config.json"`（または
  `Set-Content -Encoding utf8 -Path "$env:APPDATA\Sekka\config.json" -Value '{"SandS": false}'`）の後、
  同じようにサーバを起こし直す。

メモ帳の行は準備 6 のとおりメモ帳で、Edge の行は SC4-5 のページ（`data:text/html,<textarea
autofocus></textarea>`）のテキスト欄で確かめる。各行は、前の行の確定が終わった空のプリエディットから
始める（`M026-W1-7` はその行の手順でプリエディットを置く）。

学習の注: 確定はユーザー辞書に学習され、同じ読みの第1候補が変わる（M023〜M025 の表を先に打った後でも
変わる）。そのため変換の期待は特定の語でなく「その時の第1候補」に対して判定する。表や説明に書いた語
（漢字 など）は、空のユーザー辞書（`%APPDATA%\Sekka\user-dict.db` が無い状態）とフル辞書（SKK-JISYO.L
由来、準備 3）での例である。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M026-W1-1 | メモ帳で Space を押したまま `k` を押して離し、Space を離す。続けて `anji` + Ctrl-J、Enter | Space を離した時点でプリエディットが `K` で、空白は入らない。`anji` の後はプリエディットが `Kanji`（Shift を押して `K` を打ったときと同じ）、Ctrl-J でその時の第1候補（漢字の語、空のユーザー辞書なら 漢字）になり、Enter で確定する（README の SandS の節の「スペースを押す → `k` → スペースを離す → `anji` + Ctrl-J」と同じ） | 合 |  |
| M026-W1-2 | メモ帳でプリエディットが無い状態で Space だけを押して離す | 空白が1つ入る（Space を押した時点では何も入らず、離した時点で入る）。知らせは出ない | 合 |  |
| M026-W1-3 | メモ帳でプリエディットが無い状態で Space を押しっぱなしにし、リピートが出るほど（1秒ほど）待ってから離す | 空白が1つだけ入る（リピートで増えない） | 合 |  |
| M026-W1-4 | Edge のテキスト欄（`data:text/html,<textarea autofocus></textarea>`）で `M026-W1-1` と同じ打鍵 | `M026-W1-1` と同じ（プリエディットが `K`・`Kanji` の形で、Ctrl-J でその時の第1候補になり、Enter で確定する） | 合 |  |
| M026-W1-5 | Edge のテキスト欄で `M026-W1-2` と同じ打鍵、続けて `M026-W1-3` と同じ打鍵 | どちらも空白が1つだけ入る（合わせて2つ）。ページがスクロールしない・テキスト欄の外へフォーカスが移らない | 合 |  |
| M026-W1-6 | メモ帳でプリエディットが無い状態で、Space を押したまま Enter を押して離し、Space を離す。同じことを Enter の代わりに `1` で行う | Linux と同じ（`e6_sands` で確かめた打鍵列）: Enter・`1` は Shift なしでいつもどおり働き（Space を押さずに Enter・`1` を打ったときと同じ。Enter なら改行が1つ入る）、Space を離しても空白は入らない | 合 |  |
| M026-W1-7 | メモ帳で `kanji` と打ってプリエディットに置いたまま、Space だけを押して離す | Linux と同じ（`e6_sands` で確かめた打鍵列）: Space を押した時点では何も起きず、離した時点でプリエディットが確定し、その後に空白が1つだけ入る（空白が確定した文字の前に入らない、2つ入らない）。プリエディットは空になる | 合 |  |

注:

- 否のときは、何が入ったか（空白の数と位置、プリエディットの形、知らせが出たか）を備考に書く。
- メモ帳と Edge で結果が違うときは、両方の行に何が起きたかを書く。

## M026 の確認の表

設定のダイアログ（`sekka-settings.exe`）で8項目を変えて保存すると次の打鍵から効くこと、設定ファイルの
既定値と不正な値の知らせ、SandS と sticky shift、数字の選択キーと横並びの候補ウィンドウ、プロトコル版 4 の
入れ替えの順を確かめる。準備 1〜11 を済ませ（準備 11 の順で4つのファイルを同じ run から入れ替え、準備 10 の
「既定値から始める」で `config.json` を消してサーバを起こし直してから）、表を上から順に打つ。期待は
fcitx5-sekka の README（SandS と sticky shift・ヒント・候補ウィンドウの節）と、サーバの統合テスト
（`server/tests/settings.rs`・`server/tests/reload.rs` の打鍵列）で確かめた結果から書いた。

- 各行は、前の行の確定が終わった空のプリエディットから始める（`M026-E3` はその行の手順でプリエディットを
  置く）。
- 設定は行ごとにダイアログで変えて「保存」する。保存した設定は次の行に残る（表を上から打つと、各行の
  始めの設定は前の行までに保存したもの）。メモ帳・Edge は開いたままでよく、開き直さない。
- メモ帳の行は準備 6 のとおりメモ帳で、Edge の行は SC4-5 のページ（`data:text/html,<textarea
  autofocus></textarea>`）のテキスト欄で、Notepad++ の行は準備 8 の Notepad++ の 32 ビット版の新しい
  タブで確かめる。

学習の注: 確定（Enter・ラベルのキー・クリック・次の打鍵での確定）はユーザー辞書に学習され、同じ読みの
第1候補が変わる（M023〜M025 の表と先行確認を先に打った後でも変わる）。そのため変換の期待は特定の語で
なく「その時の第1候補」に対して判定する。表や説明に書いた語（漢字・間道 など）は、空のユーザー辞書
（`%APPDATA%\Sekka\user-dict.db` が無い状態）とフル辞書（SKK-JISYO.L 由来、準備 3）での例である。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M026-SC5-1 | 準備 10 の「既定値から始める」の後（`config.json` が無い状態）、`sekka-settings.exe` を起こして各項目を見て、「閉じる」で閉じる。続けてメモ帳で `Kanji` + Ctrl-J、Enter | ダイアログに fcitx5-sekka と同じ既定値が出る: 辞書のパスとユーザー辞書のパスが空、変換キーが `Control+j` の1つ、SandS のチェックが外れている、sticky shift のキーが `なし`、ヒントのキーが `semicolon`、選択キーが `asdfjkl`、候補の配置が 縦。結果の行は空。「閉じる」では `config.json` は作られない。メモ帳の `Kanji` + Ctrl-J でその時の第1候補（空のユーザー辞書なら 漢字）になり、Enter で確定して改行が入る | 合 |  |
| M026-SC5-2 | ダイアログを起こし、何も変えずに「保存」。PowerShell で `Get-Content "$env:APPDATA\Sekka\config.json"`。メモ帳で `Kanji` + Ctrl-J、Enter | 結果の行に「保存しました。次の打鍵から効きます。」。`%APPDATA%\Sekka\config.json` ができ、`Get-Content` の出力に8つの名前（`DictionaryPath`・`UserDictionaryPath`・`TriggerKey`・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`・`CandidateLayout`）と既定値（`"Control+j"`・`false`・`"semicolon"`・`"asdfjkl"`・`"Vertical"` など）が見える。メモ帳の変換は変わらない（その時の第1候補、Enter で確定） | 合 |  |
| M026-SC1-1 | メモ帳を開いたまま、ダイアログで変換キーの一覧の `Control+j` を選んで「削除」、「キーを押して追加」を押して Ctrl+O を押し（一覧が `Control+o` だけになる）、「保存」。メモ帳に戻り（開き直さない）、`Kanji` + Ctrl-O、Enter。続けて `Kanji` + Ctrl-J を打って何が起きたかを見て、Enter（残ったものは消してから次の行へ） | 保存の結果の行は「保存しました。次の打鍵から効きます。」。メモ帳の `Kanji` + Ctrl-O でその時の第1候補（変換対象の太い下線）になり、メモ帳の「開く」のダイアログは出ない。Enter で確定する。`Kanji` + Ctrl-J では変換されない（プリエディットが漢字の候補・変換対象の下線にならない。Ctrl-J のその後の扱いは libsekka のまま）。Ctrl-J で何が起きたかを備考に書く | 合 | Ctrl-J で起きたこと: 報告なし |
| M026-SC1-2 | ダイアログで「キーを押して追加」を押して Ctrl+J を押し（一覧が `Control+o` と `Control+j` の2つ）、「保存」。メモ帳で `Kanji` + Ctrl-J、Enter、`Kanji` + Ctrl-O、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」。Ctrl-J でも Ctrl-O でも、その時の第1候補になり、Enter で確定する（E2） | 合 |  |
| M026-E3 | メモ帳で `Kan` と打ってプリエディットに置いたまま、ダイアログ（起こしていなければ起こす）に移り、何も変えずに「保存」。Alt+Tab（またはタスクバー）でメモ帳に戻り、`ji` + Ctrl-J、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」。メモ帳からダイアログへフォーカスを移した時点で、TIP が composition を終えて `Kan` が打ったまま文書に確定する（TIP の作り。fcitx5 のフォーカスアウトと同じ）。メモ帳に戻った後の `ji` は `Kan` に続かず新しいプリエディットになり、Ctrl-J でその時の第1候補になり、Enter で確定する。プリエディットがあるときの読み直しでプリエディットが残ることは手では見られないので、`server/tests/reload.rs` の `e3_`（Windows の CI の run 48906802794 で実のパイプを通して通った）で確かめる | 合 | 作者の観察（2026-12-12）「ではWindowのフォーカスを移動した時点でpreeditが確定するのでjiはpreeditに続かない」。原因は TIP の作り: フォーカスがほかのアプリへ移ると TIP が composition を終える（`windows-sekka/tip/src/tsf/mod.rs` の `ITfKeyEventSink::OnSetFocus(false)`・`ITfThreadMgrEventSink::OnSetFocus` → `finish_composition`。fcitx5 のフォーカスアウトと同じ、M023 から）ので、ダイアログの「保存」を押す前に `Kan` が確定する。裁定（2026-12-12）「(1)」=「推奨どおり、E3 は合・備考に起きたことを書き、期待は T011 で作りに合わせて直す」。期待を T011 で作りに合わせて直した |
| M026-SC1-3 | ダイアログの辞書のパスに `C:\SekkaDict\master-dict.db`（準備 10 で写したもの）を入れて「保存」。メモ帳で `Kanji` + Ctrl-J、Enter。管理者の PowerShell で `Rename-Item "C:\Program Files\Sekka\master-dict.db" master-dict.db.bak`。メモ帳で `Kanji` + Ctrl-J、Enter。確かめたら `Rename-Item "C:\Program Files\Sekka\master-dict.db.bak" master-dict.db` で名前を戻し、ダイアログの辞書のパスを空にして「保存」、メモ帳で `Kanji` + Ctrl-J、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」だけ（知らせは続かない）。保存の次の打鍵から変換が続く（その時の第1候補、英字のまま入らず、知らせも出ない）。`Rename-Item` がエラーなしで通る（サーバが元の `master-dict.db` を手放した）。名前を変えた後も変換が続く。空に戻した保存も「保存しました。次の打鍵から効きます。」で、変換が続く | 合 |  |
| M026-SC1-4 | ダイアログの辞書のパスに開けないパス（無いファイル `C:\SekkaDict\nai.db`）を入れて「保存」。メモ帳で `Kanji` + Ctrl-J、Enter、続けてもう一度 `Kanji` + Ctrl-J、Enter。終わったらダイアログの辞書のパスを空にして「保存」し、メモ帳で `Kanji` + Ctrl-J、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」の後にサーバの知らせの1行（例:「Sekka: マスター辞書を開けませんでした（C:\SekkaDict\nai.db）。前の辞書のまま変換します。」）。メモ帳の保存の後の最初の打鍵で、入力位置の近くのポップアップに同じ日本語の1行が1回出て、約5秒で消える。変換は前の辞書のまま続く（その時の第1候補、英字のまま入らない）。2回目の `Kanji` + Ctrl-J では知らせは出ない。空に戻した保存の結果の行は「保存しました。次の打鍵から効きます。」だけで、メモ帳でも知らせは出ず、変換が続く | 合 |  |
| M026-SC5-3 | ダイアログで変換キーの一覧のキーを1つずつ選んで「削除」し、一覧を空にして「保存」。PowerShell で `Get-Content "$env:APPDATA\Sekka\config.json"`。ダイアログを「閉じる」で閉じて起こし直し、変換キーの一覧を見る。メモ帳で `Kanji` + Ctrl-J、Enter | 結果の行に「変換キー が正しくないので保存しませんでした。変換キーは1つ以上、16個までです。」が出て、保存されない。`config.json` は前の保存のまま（`TriggerKey` が `Control+o` と `Control+j` の2つ）。起こし直したダイアログの変換キーも2つのまま。メモ帳の `Kanji` + Ctrl-J はその時の第1候補になり、Enter で確定する | 合 |  |
| M026-N7 | ダイアログで「キーを押して追加」を押して Win+J を押し、ダイアログの空いた所をクリックして捕捉をやめる。もう一度「キーを押して追加」を押して Alt+Tab を押す（窓が切り替わったらダイアログに戻る）。変換キーの一覧を見て、「閉じる」 | Win+J: 結果の行に「このキーは Windows が先に使うので設定できません。別のキーを押してください。」が出て、一覧に足されない。または Windows が先にキーを取り（例: スタートメニューが開く）、ダイアログがフォーカスを失って結果の行に「キーの設定をやめました。」が出て、一覧に足されない。Alt+Tab: 一覧に足されない。結果の行は同じ断りの1行か、Windows が窓を切り替えてダイアログがフォーカスを失ったときは「キーの設定をやめました。」（どちらが出たかを備考に書く）。どの場合も一覧は `Control+o` と `Control+j` の2つのままで、保存しないので `config.json` は変わらない | 合 | 作者の観察（2026-12-12）「キーを押して追加ボタンを押し、Win-Jを押したらstartメニューが展開して変換キー追加に入力されない」。結果の行に出た文（Alt+Tab で出た文を含む）: 報告なし。裁定（2026-12-12）「(1) 推奨どおり、一覧に足されず保存もされていなければ合、備考に起きたことと出た文を書き、期待は T011 で直す」。期待を T011 で直した |
| M026-SC5-4 | ダイアログを閉じた状態で、PowerShell で `Set-Content -Encoding utf8 -Path "$env:APPDATA\Sekka\config.json" -Value '{"HintKey": "Ctrl+;", "SelectionKeys": "qwerty"}'`。準備 10 のとおりサーバを起こし直す。メモ帳で `Kanji` + Ctrl-J、Enter、`Kou` + Ctrl-J + Ctrl-J（候補ウィンドウのラベルを見る）、Enter、`Kanji` + Ctrl-J、Enter。ダイアログを起こして結果の行を見て「閉じる」。次に `Set-Content -Encoding utf8 -Path "$env:APPDATA\Sekka\config.json" -Value '{'` で壊れた JSON にし、サーバを起こし直して、メモ帳で `Kanji` + Ctrl-J、Enter を2回。終わったら `Remove-Item "$env:APPDATA\Sekka\config.json"` で消し、サーバを起こし直す | 読めないキーの文字列と範囲外の選択肢: サーバを起こし直した打鍵（英字のまま入り「つながりません」の知らせが1回）の後、TIP がつながり直した打鍵で、入力位置の近くのポップアップに「Sekka: 設定（config.json）の HintKey・SelectionKeys が正しくないので既定値を使っています」が1回出る。その項目は既定値で動く（ヒントのキーは `;`、候補ウィンドウのラベルは `asdfjkl`）。書いていない変換キーは既定の Ctrl-J で変換できる。続く打鍵では知らせを繰り返さない。ダイアログの結果の行は「config.json の ヒントのキー・選択キー が正しくなかったので、既定値で出しています。」。壊れた JSON: つながり直した打鍵でポップアップに「Sekka: 設定（config.json）を読めないので、すべて既定値を使っています」が1回出て、全項目が既定値で動き（Ctrl-J で変換できる）、2回目では出ない。消した後は知らせが出ない | 合 |  |
| M026-SC2-1 | ダイアログを起こし（`config.json` が無いので既定値が出る）、SandS にチェックを入れて「保存」。メモ帳で Space を押したまま `k` を押して離し、Space を離す。続けて `anji` + Ctrl-J、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」。Space を離した時点でプリエディットが `K` で、空白は入らない。`anji` の後はプリエディットが `Kanji`（Shift を押して `K` を打ったときと同じ）、Ctrl-J でその時の第1候補になり、Enter で確定する（README の SandS の節と同じ、`M026-W1-1` と同じ） | 合 |  |
| M026-SC2-2 | メモ帳でプリエディットが無い状態で Space だけを押して離す。続けて Space を押しっぱなしにし、リピートが出るほど（1秒ほど）待ってから離す | どちらも空白が1つだけ入る（合わせて2つ。Space を押した時点では何も入らず、離した時点で入る。リピートで増えない）。知らせは出ない | 合 |  |
| M026-SC2-3 | Edge のテキスト欄で `M026-SC2-1`（保存は済んでいるので打鍵だけ）と `M026-SC2-2` と同じ打鍵 | `M026-SC2-1`・`M026-SC2-2` と同じ（`K`・`Kanji` の形で Ctrl-J でその時の第1候補になり Enter で確定、空白はタップごとに1つ）。ページがスクロールしない・テキスト欄の外へフォーカスが移らない | 合 |  |
| M026-E6 | メモ帳でプリエディットが無い状態で、Space を押したまま Enter を押して離し、Space を離す。同じことを Enter の代わりに `1` で行う。続けて `kanji` と打ってプリエディットに置いたまま、Space だけを押して離す | fcitx5-sekka の README の SandS の節と同じ（`server/tests/settings.rs` の `e6_sands` で確かめた打鍵列、`M026-W1-6`・`M026-W1-7` と同じ）: Enter・`1` は Shift なしでいつもどおり働き（Enter なら改行が1つ、`1` なら `1` が入る）、Space を離しても空白は入らない。プリエディットがあるときのタップは、離した時点でプリエディットが確定し、その後に空白が1つだけ入る（空白が確定した文字の前に入らない、2つ入らない） | 合 |  |
| M026-E7 | Notepad++ の 32 ビット版の新しいタブで、`M026-SC2-1`・`M026-SC2-2` と同じ打鍵と、`kanji` を置いたままの Space のタップ（`M026-E6` の最後と同じ） | 記録だけの行（CUAS の文脈。合否は M027 の通しの確認で問う）。合否の欄には「合」「否」でなく結果を書く（空白の数と位置、プリエディットの形、知らせが出たか）。参考: メモ帳と同じなら、`Kanji` の形で変換・確定し、タップごとに空白が1つ、プリエディットがあるときは確定の後に空白が1つ | 記録: 各テストの期待値の通り（参考に書いたメモ帳と同じ結果。作者の報告） |  |
| M026-SC3-1 | ダイアログで sticky shift の「キーを押して設定」を押して `;` を押し（`semicolon` と出る）、「保存」。メモ帳で `;`、`kanji` + Ctrl-J、Enter。続けて `;`、`;`、Enter | 保存の結果の行は「保存しました。次の打鍵から効きます。」。`;` は入らず、続く `k` が大文字になってプリエディットが `Kanji`、Ctrl-J でその時の第1候補になり、Enter で確定する。`;` を2回でプリエディットに `;` が1つ入り、Enter でその `;` が1つ確定する（README の sticky shift の節と同じ） | 合 |  |
| M026-SC3-2 | Edge のテキスト欄で `M026-SC3-1` の打鍵（保存は済んでいるので打鍵だけ） | `M026-SC3-1` と同じ | 合 |  |
| M026-E8 | メモ帳で `ka`、`;`、BackSpace、`k`、Enter。続けて（ヒントのキーは既定の `semicolon` のまま）`Kandou;aida` + Ctrl-J、Enter | `;` の直後の BackSpace は sticky の取り消しだけで、何も消えない（プリエディットは `ka` のまま）。続く `k` は大文字にならずプリエディットが `kak` の形になり、Enter で確定する。`Kandou;aida` はプリエディットが `KandouAida`（`;` が sticky shift として働く）で、Ctrl-J はヒントの絞り込みにならない（sticky がヒントより優先、README）。その時の第1候補は libsekka のまま | 合 |  |
| M026-SC4-1 | ダイアログで選択キーを `1234567890`、候補の配置を 横 にして「保存」。メモ帳で `Kou` + Ctrl-J、Ctrl-J（候補ウィンドウを見る）、`2`。もう一度 `Kou` + Ctrl-J、Ctrl-J で、3つ目の候補をクリック。もう一度 `Kou` + Ctrl-J、Ctrl-J で、候補と候補の間とページの表示をクリックし、Enter | 候補ウィンドウが1行の横並びで、ラベルが `1.`〜`0.` の数字、1ページ10件（その読みの候補が10件未満のページはその数）で、ページの表示が出る。候補の並びは縦のときと同じ（libsekka の順のまま、並べ替え・省きが無い）。`2` で2つ目の候補が確定する。クリックした候補が確定する。候補と候補の間・ページの表示のクリックでは何も確定せず、窓はそのまま。Enter で選ばれている候補が確定する | 合 |  |
| M026-SC4-2 | ダイアログで sticky shift のキーを「消す」（`なし`）にして「保存」。メモ帳で `Kandou;aida` + Ctrl-J（その時の第1候補を控える）、Enter。次にダイアログでヒントのキーを「消す」（`なし`）にして「保存」し、メモ帳で `Kandou;aida` + Ctrl-J、Enter | 1回目（ヒントのキー `semicolon`）: ヒントの絞り込みが効き、その時の第1候補が読み かんどう のうちヒント あいだ に合う語（例: 間道）。2回目: `;` が普通の文字としてプリエディットに入り（`Kandou;aida`）、Ctrl-J は絞り込まない（1回目の絞り込みの語にならない。出るものは libsekka のまま） | 合 |  |
| M026-E16 | 準備 11 の順のとおりに、TIP（x64・x86）・サーバ・ダイアログの4つを同じ run から入れ替える（表を打つ前に済ませたもの）。準備 11 の 3 の結果を見る | 準備 11 の 3（版 3 の TIP と版 4 のサーバ）では、英字 `kanji` がそのまま入り、入力位置の近くに「Sekka: 辞書サーバにつながりません（英字をそのまま入力しています）」が1回出た（続く打鍵では繰り返さない）。4〜6 の後は最初の打鍵から（またはサーバを起こした打鍵の次から）変換できた。入れ替えた順と run の URL を「M026 の記録」に書いてある | 合 |  |

注:

- 否のときは、何が起きたか（ダイアログの結果の行、知らせの文、プリエディットの形、空白の数と位置）を
  備考に書く。
- メモ帳と Edge で結果が違うときは、両方の行に何が起きたかを書く。
- 表を打ち終わったら、`Remove-Item "$env:APPDATA\Sekka\config.json"` で設定を消し、サーバを起こし直して
  既定値に戻してよい（残してもよい）。

## M027 のインストーラの先行確認

M027 の最初に、Inno Setup の setup.exe（`sekka-0.1.0-setup.exe`）で入れた版が、辞書を手で置かず、サーバを
手で起こさずに変換できるかを確かめる。確かめるのは、setup.exe で入れてメモ帳で変換できるか、管理者として
動くインストーラから自分の利用者の入力方式の一覧に Sekka が足されるか（`sekka-server.exe --add-profile` を
インストーラを起こした利用者の権限で動かす）、x86 の TIP が `C:\Program Files (x86)\Sekka` に置かれて
32 ビットのアプリで読み込まれるか、サインインし直してもサーバが起きているか（HKLM の Run）、の4つ。
どれかの行が否なら、残りの行を打った後に作者がそこで止めて相談する（インストーラの決定を作り直すことになる）。

この確かめは、準備 1〜11 の「置く」「登録と削除」「ログオン時の起動（HKCU の Run）」の手の作業の代わりに
setup.exe を使う。準備 3 の辞書は setup.exe に入っているので作らない。

**準備 A: 手で入れた版を外す**

M023〜M026 で手で入れた版（準備 4 で置いたファイル、準備 5 の `regsvr32` の登録、準備 7 の HKCU の Run の
値 `Sekka`、準備 9 の診断アプリ）を外す。`%APPDATA%\Sekka`（ユーザー辞書の `user-dict.db` と設定の
`config.json`）は消さない（setup.exe で入れた版がそのまま使う）。ただし M026 の確認で変換キーを Ctrl-J から
変えたままなら、この確かめの間は `Remove-Item "$env:APPDATA\Sekka\config.json"` で既定値に戻す。

1. TIP を読み込んでいるアプリ（メモ帳・Edge・Notepad++・ストアアプリ・診断アプリ）を閉じ、タスク
   マネージャーの詳細で `sekka-server.exe` を右クリック → タスクの終了。
2. PowerShell を管理者として開く（スタート → `PowerShell` → 管理者として実行。UAC が切れている WinBoat の
   仮想環境では、普通に開いても管理者で、`$env:APPDATA` は自分の利用者のものを指すので、以下は全部この
   1つの PowerShell で打ってよい）。次を順に打つ:

   ```powershell
   Stop-Process -Name sekka-server -ErrorAction SilentlyContinue
   Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka
   regsvr32 /u "C:\Program Files\Sekka\sekka_tip.dll"
   & "$env:SystemRoot\SysWOW64\regsvr32.exe" /u "C:\Program Files (x86)\Sekka\sekka_tip.dll"
   ```

   `regsvr32` は2回とも成功のダイアログが出る（OK で閉じる）。
3. サインアウトしてサインインし直す（`regsvr32 /u` の後も、エクスプローラーなど動いているプロセスが TIP の
   DLL を掴んだままなので、そのままでは消せない）。サインインし直した後、HKCU の Run の値を外したので
   `sekka-server.exe` は起きない。
4. 管理者の PowerShell で、置いたファイルをフォルダごと消し、消えたことを確かめる:

   ```powershell
   Stop-Process -Name sekka-server -ErrorAction SilentlyContinue
   Remove-Item -Recurse -Force "C:\Program Files\Sekka"
   Remove-Item -Recurse -Force "C:\Program Files (x86)\Sekka"
   Test-Path "C:\Program Files\Sekka", "C:\Program Files (x86)\Sekka"
   Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka -ErrorAction SilentlyContinue
   ```

   `Test-Path` の出力が `False` の2行、最後の行は何も出なければよい。`Remove-Item` が「使用中」で失敗したら、
   その DLL を掴んでいるアプリを閉じるか、もう一度サインインし直してから打ち直す。
5. 準備 9 の診断アプリ（`sekka-imm-probe.exe`、置いたフォルダ）は、置いたフォルダごと消す（登録していない
   ので消すだけでよい。残しても確かめには障らない）。
6. 設定 → 時刻と言語 → 言語と地域 → 日本語の「…」→ 言語のオプション → キーボード の一覧と、メモ帳を開いて
   `Win+Space` の一覧に Sekka が無いことを確かめる（`M027-W1-1`）。

**準備 B: setup.exe で入れる**

1. M027 の wave 1 の PR の GitHub Actions の run を開き、`windows-sekka (Rust, Windows)` ジョブが緑である
   ことを確かめる。その run の artifact `windows-sekka-setup` をダウンロードし、展開する。中身は
   `sekka-0.1.0-setup.exe` の1つ。run の URL を控える（記録欄に書く）。
2. PowerShell で印（Mark of the Web）を外す（展開したフォルダに合わせてパスを直す。例はダウンロードの
   フォルダの下に `windows-sekka-setup` として展開したとき）:

   ```powershell
   Unblock-File "$env:USERPROFILE\Downloads\windows-sekka-setup\sekka-0.1.0-setup.exe"
   ```

3. `sekka-0.1.0-setup.exe` をダブルクリックで実行する。未署名なので SmartScreen（「Windows によって PC が
   保護されました」）が出たら、「詳細情報」→「実行」で進む。出た警告（SmartScreen・Defender、出なければ
   「出ない」）は記録欄に書く。作者の環境は UAC が切れているので、管理者の確認（UAC のダイアログ）は出ない
   （UAC が有効な環境では、ここで管理者の確認が出て、許可した後に進む）。
4. 表の `M027-W1-2` から先は、setup.exe の画面に合わせて上から打つ。

学習の注: 確定はユーザー辞書に学習され、同じ読みの第1候補が変わる（`%APPDATA%\Sekka\user-dict.db` は
M023〜M026 の確認のものを残しているので、空のユーザー辞書とは限らない）。そのため変換の期待は特定の語で
なく「その時の第1候補」に対して判定する。表に書いた語（漢字）は、空のユーザー辞書とフル辞書での例である。

フォーカスの注: TIP は、フォーカスが別の窓（インストーラ・スタートメニュー・タスク マネージャー・
PowerShell・設定のダイアログ）に移ると composition を終える（M026 の確認で確かめたふるまい）。別の窓を
触った後は、メモ帳・Notepad++ の本文をクリックし直してから打つ。`Win+Space` などの OS のキーは Sekka より
先に OS が取る。

| id | 手順 | 期待 | 合否 | 備考 |
|----|------|------|------|------|
| M027-W1-1 | 準備 A のとおりに手で入れた版を外す（`regsvr32 /u` を x64 と x86〔`SysWOW64` の `regsvr32.exe`〕の2回、HKCU の Run の `Remove-ItemProperty`、サインインし直し、`C:\Program Files\Sekka` と `C:\Program Files (x86)\Sekka` の削除）。設定のキーボードの一覧とメモ帳の `Win+Space` の一覧を見て、`Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka -ErrorAction SilentlyContinue` を打つ | どちらの一覧にも Sekka が無い。`Get-ItemProperty` は何も出さない（HKCU の Run に `Sekka` が無い）。`Test-Path` は2つとも `False`。`%APPDATA%\Sekka` は残っている | 合 |  |
| M027-W1-2 | 準備 B のとおりに `sekka-0.1.0-setup.exe` を実行し、画面に従って進める（ライセンスの画面で「同意する」を選んで「次へ」、「インストール」） | 最初の方にライセンスの画面が出て、GPL-3.0-or-later の本文（GNU GENERAL PUBLIC LICENSE Version 3 の文）が出る。同意しないと「次へ」が押せない。インストール先のフォルダを選ぶ画面とスタートメニューのフォルダを選ぶ画面は出ない。終わりの画面に「入力方式の一覧に Sekka が出ないときは、サインインし直してください。Sekka は Win+Space で選びます。」の案内が出て、「完了」で閉じる。エラーのダイアログは出ない | 合 |  |
| M027-W1-3 | PowerShell で `Get-ChildItem "C:\Program Files\Sekka", "C:\Program Files (x86)\Sekka"` を打つ | `C:\Program Files\Sekka` に `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`・`master-dict.db`・`LICENSE`・`DICTIONARY`（と Inno Setup のアンインストーラ `unins000.exe`・`unins000.dat`）があり、`C:\Program Files (x86)\Sekka` に `sekka_tip.dll` がある。`master-dict.db` は数十 MB ある（辞書を手で置いていない） | 合 |  |
| M027-W1-4 | 入れた直後（サインインし直す前）に、タスク マネージャーの詳細で `sekka-server.exe` の行の「ユーザー名」の列を見て、PowerShell で `Get-ItemProperty -Path 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka \| Select-Object -ExpandProperty Sekka` を打つ | `sekka-server.exe` が1つ、自分の利用者名で動いている（setup.exe がその場で起こした。手で起こしていない）。出力が `"C:\Program Files\Sekka\sekka-server.exe"`（二重引用符を含む） | 合 |  |
| M027-W1-5 | 終わりの画面の案内どおりにする（まず一覧を見て、Sekka が出ていなければサインインし直す）。設定のキーボードの一覧とメモ帳の `Win+Space` の一覧を見る | 日本語の下に Sekka が1つだけ出て、`Win+Space` で選べる。既定の入力方式（設定 → 時刻と言語 → 入力 → キーボードの詳細設定 の「既定の入力方式の上書き」）は入れる前と変わらない。サインインし直したかどうかを備考に書く | 合 | サインインし直したか: 未記入（作者の返答は「サインインし直した: はい・いいえ」のまま、どちらか未記入） |
| M027-W1-6 | メモ帳を開き、本文をクリックして `Win+Space` で Sekka を選ぶ。`Kanji` + Ctrl-J、Enter、Enter | Ctrl-J でその時の第1候補（漢字の語、空のユーザー辞書なら 漢字）になり、1つ目の Enter 1 回で第1候補を確定して改行が1つ入る（Enter はアプリへも渡る。README の Enter の仕様）。2つ目の Enter は改行をもう1つ足すだけ。辞書を手で置いていない。「辞書サーバにつながりません」の知らせは出ない | 合 | Enter 1 回で確定と改行が同時に起きた（作者の報告、README の Enter の仕様どおり）。作者の言葉（2026-12-12）「W1-6 は一度目のEnterの時点で確定と改行が同時に行われる。その動きの方が仕様通り」。期待の訂正は作者の指摘による（2026-12-12）（元の期待は「1つ目の Enter で確定し、2つ目の Enter で改行が1つ入る」） |
| M027-W1-7 | Notepad++ の 32 ビット版（準備 8、入力補完を切ったもの）の新しいタブで、本文をクリックして `Win+Space` で Sekka を選び、`M027-W1-6` と同じ打鍵 | メモ帳と同じ（Ctrl-J でその時の第1候補、Enter 1 回で第1候補を確定して改行が1つ入る、次の Enter は改行をもう1つ足すだけ）。x86 の TIP が `C:\Program Files (x86)\Sekka` から読み込まれ、`C:\Program Files\Sekka` のサーバにつながっている（知らせは出ない） | 合 | Enter 1 回で確定と改行が同時に起きた（作者の報告、README の Enter の仕様どおり）。期待の訂正は作者の指摘による（2026-12-12）（元の期待は「Enter で確定、次の Enter で改行が1つ」） |
| M027-W1-8 | スタート → すべてのアプリ → 「Sekka の設定」を開く。何も変えずに「閉じる」で閉じる | 窓のタイトルが「Sekka の設定」の設定のダイアログ（`sekka-settings.exe`）が開き、今の設定（M027-W1-6 の時点の変換キーなど）が出る。管理者の確認は出ない。閉じた後、メモ帳の本文をクリックし直して `Kanji` + Ctrl-J、Enter が `M027-W1-6` と同じに動く | 合 |  |
| M027-W1-9 | サインアウトしてサインインし直す。手でサーバを起こさず、タスク マネージャーの詳細に `sekka-server.exe` が出るのを待ってから、メモ帳を開いて Sekka を選び `Kanji` + Ctrl-J、Enter | `sekka-server.exe` が自分の利用者名で1つ動いている（HKLM の Run で起きた）。最初の打鍵から変換でき、Ctrl-J でその時の第1候補、Enter 1 回で第1候補を確定して改行が1つ入る。知らせは出ない | 合 | 期待の訂正は作者の指摘による（2026-12-12）（元の期待は「Enter で確定する」。`M027-W1-6` と同じ Enter の仕様に合わせた） |

注:

- `M027-W1-9`: サインインの直後は、Windows が Run の起動を遅らせることがある（準備 7 の HKCU の Run と同じ）。
  `sekka-server.exe` が出る前に打った打鍵は英字のまま入り、入力位置の近くに知らせが1回出る（黙って失敗
  しない）。その場合は、出るまで待ったかどうかと、出るまでのおよその時間を備考に書く。待っても1分ほど出ない
  ときは否として備考に書く。
- 否のときは、何が起きたか（画面の文、エラーのダイアログ、知らせの文、プリエディットの形、PowerShell の
  出力）を備考に書く。
- この確かめの後は、setup.exe で入れた版のまま M027 の後の表に進む（手で入れた版には戻さない）。

## 記録欄

### M023 の記録

作者が記入する。同じ内容を PR のコメントにも貼る。

- 日付:
- Windows のビルド番号（`winver`）:
- CI の run の URL（artifact を取った run）:
- VC++ 再頒布可能パッケージを入れていないこと（確かめた方法）:
- 確かめた PR:
- 各行の合否: 上の確認の表の「合否」の欄に書く（表ごと PR に貼る）
- 気づいたこと:

### M024 の記録

作者が記入する。同じ内容を PR のコメントにも貼る。M023 の記録は消さずに残す。

- 日付: 2026-12-10
- Windows のビルド番号（`winver`）: 25H2（OS ビルド 26200.8037、WinBoat の仮想環境）。M023 と同じ
- CI の run の URL（artifact を取った run。TIP とサーバを同じ artifact から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48338862272 （head 32f4fec）。`sekka_tip.dll` と `sekka-server.exe` は同じ artifact（`windows-sekka-x64`）から取った。M024-E14 の確かめの間だけ、表の手順どおりサーバをわざと M023 の版（プロトコル版 1、https://github.com/YuSabo90002/sekka-workspace/actions/runs/47939244866 の artifact）に替え、確かめた後に同じ artifact の版に戻した
- 確かめた PR: PR #26（Windows の CI を回した draft PR）と、統合で作る milestone の PR
- 各行の合否: 上の「M024 の確認の表」の「合否」の欄に書く（表ごと PR に貼る）。確かめた表の版は c907897 で、20行すべて 合
- 「確認の表」（M023）の行を確かめ直したなら、その合否: 確かめ直していない
- 気づいたこと: 表を上から順に打つと、前の行の確定が学習されて第1候補が変わる。そのため表の期待を「その時の第1候補」で書くように直した（T012 の学習の注）

### M025 の記録

作者が記入する。同じ内容を PR のコメントにも貼る。M023・M024 の記録は消さずに残す。

- 日付: 2026-12-10
- Windows のビルド番号（`winver`）: 26200.10248
- CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86` を同じ run から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48404473586 （`windows-sekka-x64` と `windows-sekka-x86` を同じ run から取った）
- 選んだストアアプリ（名前と Process Explorer の `Integrity Level` 列の値、そのアプリで変換できたこと〔LPAC でないことの確かめ〕。試した順と、当てはまらなかったものの理由）: 付箋（`Microsoft.Notes.exe`、1番目に試して条件に当てはまった）。Integrity 列は AppContainer。LPAC でないことは、サーバのパイプが AC（ALL APPLICATION PACKAGES）だけを許すのに付箋で変換できたことで確かめた。3回目の確認で、Process Explorer の列の名前が `Integrity Level`（View → Select Columns → Process Image）で、付箋は AppContainer で変換できたことを確かめた
- Notepad++（版と、タスク マネージャーのプラットフォームの列で 32 ビットと出たこと）: 8.9.9.1 の 32-bit x86 版。タスク マネージャーの詳細で `notepad++.exe` が 32 ビットと出た
- HKCU の Run に登録したこと（`Get-ItemProperty` の結果）: PowerShell の `Set-ItemProperty` で登録し、`Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name Sekka | Select-Object -ExpandProperty Sekka` の出力が `"C:\Program Files\Sekka\sekka-server.exe"`
- 前提 A8（Defender・SmartScreen の反応、M025 の置き方・登録・初めての起動で）: 出ない（x86 の TIP を足した M025 の置き方・登録・初めての起動で、警告も隔離も出なかった）
- 確かめた PR: PR #28（1回目の記録は https://github.com/YuSabo90002/sekka-workspace/pull/28#issuecomment-7566249631 ）
- 各行の合否: 上の「M025 の確認の表」の「合否」の欄に書く（表ごと PR に貼る）。1回目は20行のうち18行が 合、`M025-SC3-1`・`M025-SC4-2` が否（備考に残す）。再確認の4行は3回目の値で、20行すべて 合
- 気づいたこと: 連絡した3行（SC1-4・SC3-1・SC4-2）以外はすべて合。手順書の `%SystemRoot%\SysWOW64\regsvr32.exe` と `reg add` はコマンドプロンプトの書き方で PowerShell ではそのまま打てない（`& "$env:SystemRoot\SysWOW64\regsvr32.exe" ...`・`Set-ItemProperty` で行った）。準備 8 の LPAC の見分け方は誤り（いずれも手順書を直した）
- 再確認（IMM32 の直しの後、案A）の日付: 2026-12-11
- 再確認（案A）の CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48564363146 の artifact（案A の直しと診断アプリ）
- 再確認（案A）の Windows のビルド番号（`winver`）: 報告なし
- 再確認（案A）した行と合否: 「M025 の IMM32 の確認の表」の合否の欄と、「M025 の確認の表」の再確認の行の合否・備考に書く（1回目の否は備考に残す）。`M025-IMM-1` 否・`M025-SC3-1` 否（「Enter を押すと変換後の文字が下へずれるように見える」。Notepad++ の 32 ビット版で、Enter の改行が確定した語の前に入った）。ほかの行（`M025-IMM-2`〜`M025-IMM-7`、`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）は報告なし。裁定（2026-12-11）「(1) 案B を実装するが、corvusSKKのIMM32用実装とか参考にならんだろうか」で案B に直した
- 診断アプリの記録（案A）: M025-IMM-4 の備考に書いた（`Kanji` + Ctrl-J、Tab の記録、行 106〜116）。M025-IMM-3 の場面の記録は報告なし
- 3回目の確認（案B の直しの後）の日付: 2026-12-11
- 3回目の確認の CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48785436791 （#83、head af18308。`windows-sekka-x64` と `windows-sekka-x86`〔診断アプリを含む〕を同じ run から取った）
- 3回目の確認の Windows のビルド番号（`winver`）: 26200.10248
- 3回目の確認した行と合否: 「M025 の IMM32 の確認の表」の合否の欄と、「M025 の確認の表」の再確認の行の合否・備考に書く（1回目・2回目の否は備考に残す）。IMM32 の表の7行と、再確認の4行（`M025-SC3-1`・`M025-SC3-3`・`M025-SC4-2`・`M025-SC5-1`）の11行すべて 合
- 3回目の診断アプリの記録: M025-IMM-3・M025-IMM-4 の備考に書く（2回目〔案A〕の記録と並べる）。M025-IMM-3 は `text:` の行（`漢字<CR>…`）、M025-IMM-4 は Tab の押下から後の行（487〜499）
- 3回目の確認の気づいたこと: 診断アプリでは返したキーが確定の結果の後にちょうど1組届いた（M025-IMM-4）。Notepad++ は入力補完が有効だと、語が先に入った後の Tab・Enter を補完の選択に使う。手順書の Process Explorer の列の名前は「Integrity」ではなく「Integrity Level」（手順書の準備 8 に入力補完を切る手順を足し、列の名前を `Integrity Level` に直した）。3回目の確認の後に、CUAS の文脈で確定の書き込みが失敗したときに、返すと決めたキーの記録が残る不具合を直した。書き込みが成功する通常の経路は変わらないので、3回目の記録はそのまま有効で、4回目の確認はしない

### M026 の先行確認の記録

作者の報告をもとに書き写す。「M026 の SandS の先行確認」の表の結果を残す。M023〜M025 の記録は消さずに
残す。

- 日付: 2026-12-12
- Windows のビルド番号（`winver`）: 26200.10248
- CI の run の URL（`windows-sekka-x64` と `windows-sekka-x86` の3つとも同じ run から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48827292243 （head ac9fb52、T012 の land の後のやり直しの run。`windows-sekka-x64` と `windows-sekka-x86` を同じ run から取った）。仮想環境は WinBoat の Windows 11
- config.json の書き方（打ったコマンドと `Get-Content` の出力）: 報告なし
- 各行の合否: 上の「M026 の SandS の先行確認」の表の「合否」の欄に書く。やり直しの確認で7行すべて 合
- 気づいたこと: なし（作者の報告）。最初の先行確認（https://github.com/YuSabo90002/sekka-workspace/actions/runs/48816601269 、head 4bec83e の artifact）は否だった（作者の言葉〔2026-12-12〕「スペース押下状態で文字を入力した後、その後の全ての文字(確定後も含めて)が大文字固定に成る。」。TIP がキーの離しを文字なしで送っていたので、Space の離しが libsekka に届かなかった）。T012（3ea183c、離しにも押しと同じ文字を載せる直し）の後に、上の run の artifact でやり直した

### M026 の記録

作者の報告をもとに書き写す。「M026 の確認の表」の結果を残す。M023〜M025 の記録と M026 の先行確認の記録は
消さずに残す。

- 日付: 2026-12-12
- Windows のビルド番号（`winver`）: 26200.10248（WinBoat の Windows 11 の仮想環境、UAC は切れている）
- CI の run の URL（4つのファイル〔x64 の `sekka_tip.dll`・`sekka-server.exe`・`sekka-settings.exe`、x86 の `sekka_tip.dll`〕を同じ run から取ったこと）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48906802794 （head 058801b。4つのファイルを同じ run から取った。その後のコミット T009・T010 は文書だけの変更）
- 入れ替えの順（準備 11 のとおりに入れ替えたこと、3 の版の混ざりの結果）: 準備 11 の順で入れ替えた（`M026-E16` 合）。3 では英字がそのまま入り、知らせが1回出た。入れ替えの後は変換できた。それ以上の詳しいこと: 報告なし
- Notepad++ の Space のタップ（M026-E7、記録だけ）: 各テストの期待値の通り（作者の報告。参考に書いたメモ帳と同じ結果）
- 各行の合否: 上の「M026 の確認の表」の「合否」の欄に書く。`M026-E7`（記録だけ）を除く20行すべて 合。`M026-E3`・`M026-N7` は確認の中の裁定（2026-12-12）で合とし、期待を作りに合わせて直した（備考に作者の観察と裁定を残す）
- 気づいたこと: なし（作者の報告）

### M027 の先行確認の記録

作者の報告をもとに書き写す。「M027 のインストーラの先行確認」の表の結果を残す。M023〜M026 の記録は消さずに
残す。

- 日付: 2026-12-12
- Windows のビルド番号（`winver`）: 26200.10248
- CI の run の URL（setup.exe を取った run）: https://github.com/YuSabo90002/sekka-workspace/actions/runs/48927210386 （head 8beede4、T010 の land の後の run。artifact `windows-sekka-setup`）
- UAC の状態: 報告なし
- 手で入れた版を外したこと（準備 A）: `M027-W1-1` 合（作者の報告）。それ以上の詳しいこと: 報告なし
- SmartScreen・Defender の反応: 作者の報告なし
- 各行の合否: 上の「M027 のインストーラの先行確認」の表の「合否」の欄に書く。9行すべて 合。`M027-W1-5` の「サインインし直した」は未記入（備考に書く）
- 気づいたこと: なし（作者の報告）。`M027-W1-6`・`M027-W1-7`・`M027-W1-9` の期待を、Enter 1 回で第1候補を確定して改行が1つ入る（README の Enter の仕様）に直した。期待の訂正は作者の指摘による（作者の言葉〔2026-12-12〕「W1-6 は一度目のEnterの時点で確定と改行が同時に行われる。その動きの方が仕様通り」）

## 前提の記録

この milestone の最初に実物で確かめる program の前提（INTENT の成功基準 10）の結果を残す欄。
CI の run と仮想環境での手確認を見た後に作者が書き、同じ表を PR のコメントにも貼る。

- **結果**: `成り立つ`・`崩れた`・`一部` のどれかと、短い説明。空のままの行は未確認。
- **根拠**: CI の run の URL（ジョブ名とログの行）か、この手順書の確認の表の行の id。下に転記した CI の
  観測は作者が run を見て確かめ、結果の欄に書き移す。
- **作り直した決定と理由**: 前提が崩れたときに、program の SYNTHESIS（`.project/SYNTHESIS.md`）の
  どの決定（例:「プロセス構成とユーザー辞書の共有」「OnTestKeyDown への答え方」「自動テストの方法」）を
  どう作り直したかと、その理由を書く。崩れた前提を記録せずに決定を変えてはならない。成り立った行は
  `なし` と書く。

| id | 前提 | 確かめ方 | 結果 | 根拠（CI の run の URL・手順書の行） | 作り直した決定と理由 |
|----|------|----------|------|--------------------------------------|----------------------|
| A1 | Windows で libsekka のテストが通る（sled 0.34・memmap2 0.9、ユーザー辞書のロック待ちの `is_lock_contention` が ERROR_LOCK_VIOLATION を競合と見る） | ルート CI の `libsekka-windows` ジョブ（`windows-latest`）の fmt・clippy・`build --release`・`test` |  | 観測（PR #24 の先の commit be853dd、run https://github.com/YuSabo90002/sekka-workspace/actions/runs/47928555286）: `libsekka-windows` で libsekka の 608 件のテストが通った（sled・memmap2 の読み書き、ロック待ちの回帰テストを含む） |  |
| A2 | メモ帳と Edge に TIP が読み込まれ、composition が開いて確定できる | この手順書の確認の表の SC2-1〜SC2-3・SC3-1〜SC3-4・SC4-1〜SC4-8 の行 |  |  |  |
| A3 | メモ帳・Edge・AppContainer の中の TIP（クライアント）から Medium のサーバへ名前付きパイプでつながる。`[patch]` で手元の libsekka が使われる | ルート CI の `windows-sekka` ジョブの AppContainer のテスト（`server/tests/appcontainer.rs`）と `[patch]` の確かめのステップ。メモ帳・Edge は A2 の行 |  | 観測（run https://github.com/YuSabo90002/sekka-workspace/actions/runs/47928555286）: `windows-sekka` で AppContainer の中に起こしたクライアントがパイプでサーバにつながった。`[patch]` で `sekka` が手元の `libsekka/` に差し替わった |  |
| A4 | AppContainer の中から起こした子のプロセスのトークン（AppContainer のままか、整合性の段） | ルート CI の `windows-sekka` ジョブのログの `[SPIKE] child-token` の行 |  | 観測（run https://github.com/YuSabo90002/sekka-workspace/actions/runs/47928555286）: `[SPIKE] child-token appcontainer=true integrity=0x1000`（AppContainer から起こした子は AppContainer の中の Low のまま。AppContainer の TIP にサーバを起こさせない決定の裏づけ） |  |
| A5 | Test 段で TRUE・本番段で pfEaten=FALSE を返したキー（確定してから素通し）がアプリに届き、確定した文字の後に届く。速く打っても順序が入れ替わらない | この手順書の確認の表の SC3-1〜SC3-4（Enter）・SC5-1・SC5-2（Tab）・E7 の行 |  |  |  |
| A6 | プリエディットが無いときの Ctrl 付きのキー・Alt だけのキーが前面のキーシンクに届き、Sekka を使わないときと同じにアプリに届く | この手順書の確認の表の SC5-3・SC5-4 の行 |  |  |  |
| A7 | `ITfKeystrokeMgr` で打鍵を流す TSF のテスト用ホスト（`tsf-testhost`）がホスト型ランナーで安定するか、ゲートに入れたか | ルート CI の `windows-sekka-tsf` ジョブ（`continue-on-error: true`、ゲートに入れない spike）のログの `[TSF-HOST] summary ok=<n> fail=<m>` の行を、何度かの run で見比べる。ゲートに入れるなら後の milestone で `continue-on-error` を外す |  |  |  |
| A8 | Defender・SmartScreen の反応（署名の無い `sekka_tip.dll`・`sekka-server.exe` を置いて `regsvr32` で登録し、メモ帳で使ったとき） | 準備 2・4・5 で、ダウンロード・展開・登録・初めての起動のときに出た警告や隔離をそのまま書く（出なければ「出ない」） |  |  |  |
| A9 | TIP の修飾の読み取り（`GetKeyState`・`GetKeyboardState`・`GetAsyncKeyState`）がメモ帳の中で Ctrl を正しく返す | Ctrl を押したメモ帳での3つの値の比較と、`windows-sekka-tsf` ジョブの `[TSF-HOST] diag` の行、確認の表の SC3-1〜SC3-4・SC5-3 |  |  |  |
