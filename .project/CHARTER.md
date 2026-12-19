# Charter — windows-sekka

<!-- Written by /gsd-path-define program mode. Enduring program intent:
     vetoes and constraints here override every milestone. Amended only by an
     explicit user ruling recorded under Corrections. Lives at .project/
     top level and persists across milestones; it never archives. -->

Review panel: off

## Vision

Windows 11 のメモ帳・ブラウザ・32 ビットのアプリ・ストアアプリで、fcitx5-sekka と同じ打鍵で
Sekka を使って入力できる。変換の中身は libsekka のまま共有し、Windows 側は TSF（Text Services
Framework）の薄い層にとどめる。出発点は公開リポジトリ `YuSabo90002/fcitx5-sekka` の issue #2
「Windows版」（本文は空）。2026-12-03 に取りやめた同名の program（ローカルブランチ
`windows-sekka-plan`）は参考資料とし、本 charter は 2026-12-08 時点（HEAD 95da0ed、v0.13.0）から
定め直したものである。

## Full scope: in

<!-- Everything the program will deliver, grouped by capability area. The
     roadmap slices this list; every item must map to at least one milestone. -->
- 憲章の改訂: 第3のサブツリー（`windows-sekka/`）と Windows の規約（命名・テスト・自前で描く候補ウィンドウの扱い・CI のゲート）を憲章に足す。最初のサブツリーのコミットより前に済ませる。
- libsekka の Windows 対応: Windows でのビルドとテスト（ルート CI に Windows のジョブ）、ユーザー辞書などの置き場所を `%APPDATA%` にする、Windows のキーを libsekka の keysym に読み替える方法。
- 判断の libsekka への移設: fcitx5-sekka（`fcitx5-sekka/src/sekka.cpp`）にある判断のうち Windows でも要るもの（変換キーの判定・SandS の分岐・キーを離したことの扱い・修飾キー付きのキーの扱い・ラベルとページの組み立て・ガイドの時間の扱いなど）を、C ABI に関数を足す形で libsekka へ移し、Linux と Windows で共有する。
- 変換と確定: Ctrl-J の変換、プリエディット（TSF の composition）、確定。
- 候補ウィンドウ: ページ送りとラベルを含む。
- 選び直し・文字種の切り替え（Ctrl-U・Ctrl-I・Ctrl-K・Ctrl-L・Ctrl-E）・取消。
- 単語登録（Ctrl-R）。
- SandS と sticky shift。
- ヒントによる候補の絞り込み（M021 の変換後のヒントを含む、現行の fcitx5-sekka の README の操作表のとおり）。
- マスター辞書: Windows 版での生成と同梱。
- 設定: 設定ファイルと設定のダイアログ（fcitx5-sekka の設定項目に相当するもの）。
- インストーラ: DLL の登録と削除。
- 公開: `windows-sekka` の公開ミラー、日英の README、リリース。
- IBus 版（2026-12-19 の Corrections で追加、出発点は公開リポジトリ `YuSabo90002/fcitx5-sekka` の issue #8「IBus 版を作る」）:
  - 憲章の改訂: 第4のサブツリー `ibus-sekka/` と IBus 版の規約（構成・責務分離・テスト・品質ゲート）を憲章に足す。最初のサブツリーのコミットより前に済ませる。
  - IBus のエンジン: エンジンの登録（component の XML）、変換と確定（プリエディット）、候補（`IBusLookupTable` のページ送りとラベル）、選び直し・文字種の切り替え・取消、ヒント、リアルタイムガイド、辞書の項目の削除（Ctrl-X）、単語登録（Ctrl-R）、SandS と sticky shift。打鍵は fcitx5-sekka の `docs/usage.md` と同じ結果にする。
  - 設定とエラーの通知: 設定の置き場所と形式、辞書を開けないときの知らせ方。
  - E2E: 自前の dbus-daemon と隔離した ibus-daemon に打鍵するテスト。最初から並列（`pytest-xdist`）で動く形にし、CI のゲートに入れる。
  - 配布と公開: deb・rpm・Nix flake、`ibus-sekka` の公開ミラー、日英の README、リリース。

## Full scope: out (vetoes)

<!-- Hard limits. No milestone, research dispatch, plan, or task may include
     these. -->
- Linux 版（fcitx5-sekka）の挙動と E2E を壊すこと — 「2. 3つとも残す」（2026-12-08）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — 「2. 3つとも残す」（2026-12-08）
- 変換の処理を Windows 側に複製すること（憲章 III と同じ考え方。要る判断は libsekka へ移す） — 「2. 3つとも残す」（2026-12-08）
- IBus 版でも上の3つを当てはめる: Linux の fcitx5 版と Windows 版の挙動・E2E を壊すこと、C ABI の既存の関数の形を変えること、変換の処理を IBus 側に複製すること — 「program を続ける」（2026-12-19）
- E2E や試作で、実デスクトップの IBus・fcitx5 の設定（`~/.config/ibus`・`~/.config/fcitx5`・dconf）に触れること（`CLAUDE.md` の「E2E の安全」と同じ） — 「program を続ける」（2026-12-19）

## Constraints

- 置き場所: モノレポ（sekka-workspace）の第3のサブツリー `windows-sekka/`。公開ミラーは `windows-sekka` という名前で、`tools/mirror.sh` の subtree の流れに載せる（旧 charter から引き継いだ範囲。「範囲は旧CHARTERどおり」）。
- 憲章: 現行の憲章 6.1.0 はサブディレクトリを2つと定めている。改訂は PR で行い、メンテナ全員一致の承認が要る（憲章のガバナンス）。program の最初の milestone に入れる。
- 確認する環境: 作者の Windows 11 / x64 の仮想環境で手で確かめる。Office は無い（「3. 前回どおり」）。この開発環境は Linux（NixOS、Nix flake の dev shell）だけで、Windows のビルドとテストは GitHub Actions の Windows のランナーと仮想環境で行う。
- 期限: なし（「3. 前回どおり、期限なし」）。
- 32 ビットのアプリとストアアプリ（AppContainer・低い整合性レベル）でも、学習・単語登録を含めて通常のアプリと同じに動くことを完了の条件にする（「4. (b)」）。
- 言語: 公開サブツリー内のコードコメントと `README.en.md` は英語、それ以外の文書とモノレポのコミットは日本語。README は日英同じ内容（憲章「基本方針」）。
- 統合: 各 milestone は `gsd-path/M###` から `master` への PR（integration: pull-request）。
- 版と公開: 版上げは機能の milestone の最後の task で `tools/bump_version.py` を使って行い、版上げだけの milestone は作らない（`CLAUDE.md`）。libsekka の公開と SONAME の運用（M017〜M022）を守る。
- 既存のゲート: Linux の CI（cargo fmt・clippy・test、fcitx5-sekka のビルドと GoogleTest、E2E、commitlint）は緑のまま。
- research: 旧 program の evidence（`windows-sekka-plan` の `.project/research/`・`SYNTHESIS.md`）は参考資料として渡すが、結論は現在の HEAD で検証し直す（「1. (a)」）。
- 文書と実装の食い違いの裁定（`.project/research/DOCS-AUDIT.md` の User rulings、2026-12-08「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」）: #1 憲章の `tools/` の説明（`bump_version.py`）は fix-doc、#2 憲章 IV の 5ms・1ms は accept-drift、#3 憲章の「CI はマージ前に通過」は fix-doc（ブランチ保護が無い間は手順で守る旨を書く）、#4 `CLAUDE.md` の `tools/` 行（`bump_version.py`・`commitlint.py`）は fix-doc。#1・#3 は憲章の改訂と同じ milestone で扱える。
- 性能: 憲章 IV のエンドツーエンド 100ms 以下は Windows 版にも当てはめる。メモリと起動時間の Windows での測り方は未定（Open questions）。
- IBus 版の置き場所: モノレポの第4のサブツリー `ibus-sekka/`。公開ミラーは `ibus-sekka` という名前で `tools/mirror.sh` の流れに載せる（#8 の決めること 1）。
- IBus 版の E2E の CI: CI のゲートから外さず、`pytest-xdist` で並列にして速くする。IBus 版の E2E を最初からこの形で作り、fcitx5 の E2E の並列化はこの program の外で別に行う（2026-12-19「1で進める。一旦IbusのE2Eをその方針で進めfcitxのE2Eの修正は別の機会に修正するのが正しいだろう」）。
- IBus 版の確認する環境: 隔離した ibus-daemon の E2E（CI と手元の NixOS）に加え、IBus が既定のデスクトップ（GNOME）で手で確かめる。手で確かめる環境の用意の仕方は未定（Open questions）。

## Program success criteria

<!-- Observable statements checked when the last milestone ships. -->
1. Windows 11 / x64 の仮想環境で、インストーラから Sekka を入れて、削除もできる。
2. メモ帳と Edge で、fcitx5-sekka の README の打鍵表（`Kanji` + Ctrl-J → 漢字、`kanJi` + Ctrl-J → 感じ など）と操作表のキー（ページ送り・ラベル・選び直し・文字種の切り替え・取消・単語登録・SandS・sticky shift・ヒント）が、Linux 版と同じ結果になる。
3. 32 ビットのアプリ1つとストアアプリ（AppContainer）1つでも、基準 2 の打鍵表と、単語登録・学習した語が他のアプリと共有されることが、メモ帳と同じ結果になる。
4. 設定のダイアログで変えた変換キーが、すぐに効く。
5. 公開リポジトリ `windows-sekka` に、リリースと日英の README がある。
6. ルートの CI に Windows のジョブが加わって緑で、Linux の既存のジョブも緑のまま。
7. IBus が既定のデスクトップ（GNOME）で ibus-sekka を入れて入力ソースに Sekka を足すと、テキストエディタで fcitx5-sekka の `docs/usage.md` の打鍵表と操作表のキーが fcitx5 版と同じ結果になる。
8. ルートの CI に、隔離した ibus-daemon の E2E のジョブが並列で加わって緑で、fcitx5 版と Windows 版の既存のジョブも緑のまま。
9. 公開リポジトリ `ibus-sekka` に、リリース（deb・rpm）と日英の README があり、Nix flake からも入れられる。

## Open questions

<!-- Unresolved at program define end. Tags: RESEARCH (program research
     answers it), NEEDS-USER (a human decision, surface at next checkpoint). -->
- [RESEARCH] Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。
- [RESEARCH] TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。
- [RESEARCH] 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。
- [RESEARCH] Windows の仮想キーを libsekka の keysym に読み替える方法と、fcitx5-sekka から libsekka へ移す判断の範囲。
- [RESEARCH] ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。
- [RESEARCH] 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。
- [RESEARCH] インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。
- [RESEARCH] Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。
- [RESEARCH] 設定のダイアログの作り方と、設定ファイルの形式・置き場所。
- [RESEARCH] マスター辞書を Windows でどう生成・同梱するか（`sekka-dict-tool` の `#[cfg(unix)]` とマスター辞書の書き込み防止の扱いを含む）。
- [RESEARCH] Windows でのメモリと起動時間の測り方と上限。
- [RESEARCH] 公開ミラーとリリースの仕組み（`tools/mirror.sh`・`tools/bump_version.py`・リリースの CI）を3つ目のサブツリーにどう広げるか。
- [RESEARCH] IBus 版の実装の言語と IBus へのつなぎ方: Rust で libsekka を rlib でリンクし、(a) libibus（GObject）を FFI で呼ぶ（前例 akaza）か、(b) IBus の DBus を zbus で直接話す（前例 librush）か、C（GObject）か。(a) なら憲章の `unsafe` の例外を足す。
- [RESEARCH] 自前の dbus-daemon と隔離した ibus-daemon（専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし）にエンジンを登録して打鍵し、プリエディット・候補・確定を読み取れるか。テストごとに隔離して並列に走らせられるか。
- [RESEARCH] fcitx5 版の表示のうち IBus で形が変わるもの（単語登録の2行・リアルタイムガイド・候補のラベル）の写し方と、SandS・sticky shift のキーの離し（`IBUS_RELEASE_MASK`）の扱い。
- [RESEARCH] IBus 版の設定（設定ファイルか GSettings か）とエラーの通知（`org.freedesktop.Notifications` など）の手段。
- [NEEDS-USER] IBus が既定のデスクトップで手で確かめる環境（仮想環境・別のマシンなど）。

## Corrections

<!-- Verbatim user rulings that amend this charter. Append-only. -->
- 2026-12-08: 「1. (b)」— 旧 charter（`windows-sekka-plan`）を下書きにせず定め直す。ただし「2. 範囲は旧CHARTERどおり」。
- 2026-12-08: 「4. (b)」— 32 ビットのアプリとストアアプリでも全部同じに動くことを完了の条件にする（基準 3 を足した）。
- 2026-12-19: 「人間が閉じていないことにする」「program を続ける」— M028 で完了した program を閉じていないものとし、IBus 版（issue #8）を Full scope: in・vetoes・Constraints・Program success criteria（基準 7〜9）・Open questions に足して、M029 から続ける。GSD Path 1.7.1 に完了した program の後で新しい program を始める手順が無いための扱い。
