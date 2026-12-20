# Intent — sekka-fcitx5 M029 ibus-walking-skeleton

<!-- Written by /gsd-path-define (milestone + brownfield mode). Derived from
     .project/ROADMAP.md entry M029 and .project/CHARTER.md (2026-12-19
     Corrections). Constraints and vetoes here override everything downstream. -->

Lane: milestone   <!-- ROADMAP の M029 から起こした。Open questions があるので research と decide を通る -->

Review panel: off

Finding skeptics: off

Surfaces: IBus の入力ソースの一覧, IBus が既定のデスクトップのテキストエディタ

## Summary

憲章を改訂して第4のサブツリー `ibus-sekka/` を足し、IBus のエンジンを登録して `Kanji` + Ctrl-J → 漢字 の
変換と確定ができる最も細い一本道を作る。隔離した ibus-daemon の E2E を最初から並列で CI のゲートに載せ、
IBus 版の危険な前提（実装の言語と IBus へのつなぎ方、IBus のキーを libsekka のキーに直す方法、隔離した
ibus-daemon での打鍵）を実物で確かめる。出発点は公開リポジトリ `YuSabo90002/fcitx5-sekka` の issue #8
「IBus 版を作る」。

## Problem

Linux の Sekka は fcitx5 のアドオン（fcitx5-sekka）しか無い。GNOME の既定や Ubuntu・Fedora の標準の入力
メソッドフレームワークは IBus なので、利用者は fcitx5 に切り替えないと Sekka を使えない。

## Users

IBus を使っている Linux の日本語の利用者（GNOME・Ubuntu・Fedora の既定の構成）。この milestone で触れるのは、
エンジンを手で入れて試せる開発者と作者。

## Success criteria

1. 隔離した ibus-daemon の E2E で、エンジン Sekka を選んで `Kanji` + Ctrl-J を打つとプリエディットが 漢字 になり、
   続けて Enter を打つと 漢字 が確定し、Enter はアプリへ渡る（fcitx5 版と同じく改行が入る）。fcitx5-sekka の
   `docs/usage.md` の打鍵表の5行（`kanji`・`Kanji`・`kanJi`・`OkonaU`・`KAnji` + Ctrl-J）が fcitx5 版と同じ
   プリエディットになる。
2. IBus の E2E のジョブがルート CI で並列（`pytest-xdist`）に走って緑で、fcitx5 版・Windows 版・libsekka の
   既存のジョブも緑のまま。IBus の E2E は各テストが自前の dbus-daemon と ibus-daemon を持ち、テスト同士で何も
   共有しない。
3. 憲章に ibus-sekka が加わり（構成・責務分離・原則 I〜III・品質ゲートの表）、`CLAUDE.md` の構成表とコマンドに
   `ibus-sekka/` がある。
4. IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト
   エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。
5. 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの
   Enter・BackSpace は、Sekka が何もせずアプリへ渡る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | ordering | criterion SC1 | 第1候補の表示中の Enter は、漢字 を確定してから Enter をアプリへ渡す（確定の文字が改行より先） |
| E2 | SC1 | encoding | held-out | プリエディットのカーソルの位置は、libsekka が返すバイトの位置を IBus の文字（コードポイント）の位置に直して渡す。`Kanji` + Ctrl-J の後のカーソルは 2（漢字 の後ろ）、`kanj` の途中は 4 |
| E3 | SC1 | boundary | held-out | IBus が渡す Ctrl 付きの英字の keyval は、小文字でも大文字でも（Shift・CapsLock の有無で変わっても）fcitx5 版と同じキーとして libsekka に渡す。`j`+Ctrl と `J`+Ctrl+Shift の扱いは fcitx5 版の `normalize()` 後と同じ |
| E4 | SC1 | idempotency | held-out | キーの離し（`IBUS_RELEASE_MASK`）で変換や確定が2度起きない。`Kanji` + Ctrl-J の押しと離しで、変換は1回 |
| E5 | SC5 | empty | criterion SC5 | 何も打っていないときの Ctrl-J・Enter・BackSpace は Sekka が食べずにアプリへ渡る（Ctrl-J は fcitx5 版と同じ扱い） |
| E6 | SC1 | concurrency | held-out | プリエディットがあるままフォーカスが外れたときは fcitx5 版と同じ: 本当にフォーカスが外れたときは何も確定せずに消し、`reset` のときは確定してから消す |
| E7 | SC2 | concurrency | criterion SC2 | テストごとに自前の dbus-daemon と ibus-daemon を立て、並列に走らせても互いに干渉しない |
| E8 | SC3 | none | dismissed | 文書の中身の基準で、データの形を持たない |
| E9 | SC4 | boundary | held-out | 入れた直後の最初の起動で、入力ソースの一覧に Sekka が出て `Kanji` + Ctrl-J → 漢字、Enter で確定になること。検証役（エージェント）は手で確かめる環境に届かないので、作者が手確認の手順書の記録欄に書いた結果を証拠にする（C1: 推しの (a)）。環境は GNOME と IBus を有効にした NixOS の仮想環境（C1: 2は(A)） |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC2 | 実デスクトップの IBus・fcitx5 の設定（`~/.config/ibus`・`~/.config/fcitx5`・dconf）や、動いている ibus-daemon に触れる | judgment | E2E と試作は専用の HOME・XDG・自前の dbus-daemon だけを使い、`dbus-run-session` を使わず、`DISPLAY`・`WAYLAND_DISPLAY` を外す。レビューはハーネスの環境変数と起動の引数を見る |
| N2 | SC1 | 打った文字・変換した語をログやファイルに出す | judgment | エンジンのログ（デバッグ出力を含む）に打鍵・プリエディット・確定の中身を出さない（fcitx5 版の FCITX_DEBUG と同じ方針） |
| N3 | SC3 | none | dismissed | 憲章と `CLAUDE.md` の文面の基準で、人の値・安全・プライバシーに触れない |
| N4 | SC4 | 手で入れる手順が、作者の実デスクトップの入力メソッドの設定を書き換えたまま戻せなくなる | judgment | 手確認の手順書は、入れる前の設定（入力ソース・使っているフレームワーク）を記録し、外す手順を含む |
| N5 | SC5 | Sekka が使わないキーを黙って食べてアプリに届かなくする | criterion SC5 | |

## Scope: in

- 憲章の改訂（MINOR）: 第4のサブツリー `ibus-sekka/` と責務分離の表、原則 I（つなぎ方に応じた `unsafe` の扱い）、
  原則 II（IBus 版の単体テストと隔離した ibus-daemon の E2E）、原則 III（IBus での表示とエラーの伝え方）、品質ゲートの
  表の ibus-sekka の列。`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` を足す。`ibus-sekka/` に触れる最初のコミット
  より前に landing させる
- `ibus-sekka/` の骨組み: エンジンの本体、component の XML、ビルド、単体テスト、ルート CI のビルドとテストのジョブ
- IBus のキー（keyval・keycode・state）を libsekka のキー（keysym・修飾・離し）に直す方法（libsekka に関数を足すか
  どうかは research と decide で決める）
- エンジンの登録と、変換と確定: ローマ字の打鍵がプリエディットに出て、Ctrl-J で変換し、Enter などで確定する
  （打鍵表の変換の5行）。Sekka が使わないキーの素通し
- E2E: 自前の dbus-daemon と隔離した ibus-daemon（専用の HOME・XDG、`DISPLAY`・`WAYLAND_DISPLAY` なし）にエンジンを
  登録して打鍵し、プリエディットと確定の文字を読み取る。テストごとに隔離して `pytest-xdist` で並列に走らせ、ルート
  CI のゲートに入れる
- 手確認の手順書（打鍵と期待結果の表、記録欄）の最初の版

## Scope: out (vetoes)

- 候補ウィンドウ・選び直し・文字種の切り替え・取消・ヒント・リアルタイムガイド・Ctrl-X（M030）
- 単語登録・SandS・sticky shift・設定・エラーの通知（M031）
- deb・rpm・Nix flake・公開ミラー・リリース（M032）
- fcitx5 版の E2E の並列化と、既存の `e2e/conftest.py` の変更（「fcitxのE2Eの修正は別の機会に」、2026-12-19）
- Linux の fcitx5 版と Windows 版の挙動・E2E を壊すこと — 「program を続ける」（2026-12-19、CHARTER の veto）
- libsekka の C ABI の既存の関数の形を変えること（足すことだけを許す） — CHARTER の veto
- 変換の処理を IBus 側に複製すること（要る判断は libsekka へ移す） — CHARTER の veto
- E2E や試作で実デスクトップの IBus・fcitx5 の設定に触れること — CHARTER の veto

## Constraints

- 置き場所: モノレポの第4のサブツリー `ibus-sekka/`（公開ミラーは M032）。
- 言語: 公開サブツリー内のコードコメントは英語、それ以外の文書・`e2e/`・モノレポのコミットは日本語。
- E2E の CI: ゲートから外さず、`pytest-xdist` で並列にする（2026-12-19「1で進める。一旦IbusのE2Eをその方針で
  進めfcitxのE2Eの修正は別の機会に修正するのが正しいだろう」）。
- E2E の安全: `CLAUDE.md` の「E2E の安全」と同じ（自前の dbus-daemon、servicedir なし、専用の HOME/XDG、
  `DISPLAY`・`WAYLAND_DISPLAY` は unset、`dbus-run-session` は使わない）。
- 開発環境: Nix flake の dev shell。nixpkgs の ibus は 1.5.33、pytest-xdist は 3.8.0（inspect で確認）。dev shell に
  ibus・pytest-xdist・PyGObject は今は入っていない。
- 統合: `gsd-path/M029` から `master` への PR（integration: pull-request）。
- 憲章の改訂は PR で行い、メンテナ全員一致の承認が要る（憲章のガバナンス）。
- 手確認の環境: GNOME と IBus を有効にした NixOS の仮想環境（`nixos-rebuild build-vm` の形、qemu は Nix が用意し、開発環境の dev shell には入れない）に、手元の ibus-sekka を入れて確かめる。仮想環境のイメージはリポジトリの外に置き、設定をリポジトリに入れるかは plan で決める（C1: 2は(A)）。
- ユーザー辞書: fcitx5 版と同じ置き場所で共有する。fcitx5 と IBus を同時に動かして後から開いた方が辞書を開けないときは、黙らずに知らせる（C1: 推しの (a)）。

## Current state (brownfield only)

- **What exists**: libsekka（Rust、C ABI 57 関数、単体テスト 753 件緑）を、fcitx5-sekka は pkg-config で共有
  ライブラリとして、windows-sekka は公開タグへの git 依存を `[patch]` で手元に差し替えて rlib として使う。判断は
  すべて libsekka にあり、フロントエンドはキーを (keysym, 修飾, 離し) に直して `sekka_context_handle_key` に渡し、
  確定・転送・プリエディットを読み出すだけ。IBus に関するコード・設定・CI・依存はどこにも無い。E2E は fcitx5 専用の
  隔離ハーネス（`e2e/conftest.py`、Arch のコンテナで CI）で、xdist は使っていない。
- **Must not break**: fcitx5 版の挙動と E2E、Windows 版の挙動と CI、libsekka の既存の C ABI、`tools/mirror.sh`・
  `tools/bump_version.py`・`tools/tests/` の既存の3サブツリーの扱い。
- **Doc-vs-code rulings**: DOCS-AUDIT #1（`windows-sekka/docs/manual-check.md` のプロトコル版 5 の節）・#2（憲章の TIP のパニックを HRESULT に変える）・#3（憲章の RSS の実測値）は、いずれも accept-drift（C1「全部推しで(2は(A))」）
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`
- **注目点**: fcitx5 版のキーの写像は fcitx5 の `normalize()`・`rawKey()` に頼っている（`fcitx5-sekka/src/sekka.cpp:89-121`）。
  IBus は正規化していない keyval を渡すので、そのまま写すと Ctrl 付きの英字の大小・Super・離しがずれる。Windows 版は
  `sekka_keysym_from_windows_key` を libsekka に足した前例がある。

## Risks

- 隔離した ibus-daemon が実デスクトップの IBus・dconf に触れずには動かず、隔離のやり方を作り直すことになる
- libibus を FFI で呼ぶ場合、GObject のサブクラスを Rust から作る `unsafe` が広がる
- IBus の DBus を直接話す場合、IBusText・IBusLookupTable の直列化が IBus の版で変わる
- IBus のキーの写像を IBus 側に書くと「判断は libsekka」の veto に触れうる
- IBus が既定のデスクトップの手確認の環境が用意できず、成功基準 4 が確かめられない

## Open questions

- [RESEARCH] 実装の言語と IBus へのつなぎ方（Rust で libsekka を rlib でリンクし (a) libibus を FFI で呼ぶ（前例 akaza）か
  (b) zbus で DBus を直接話す（前例 librush）か、C（GObject）か）
- [RESEARCH] 隔離した ibus-daemon にエンジンを登録して打鍵し、プリエディットと確定を読み取れるか。テストごとの隔離で
  並列に走らせられるか。CI のどのコンテナ・ランナーで動かすか
- [RESEARCH] IBus の keyval・state を libsekka のキーに直す処理の置き場所（libsekka に関数を足すか）
- [RESEARCH] 手確認の NixOS の仮想環境に、手元の ibus-sekka を入れる最小の Nix の組み方

## Corrections

<!-- Verbatim user corrections from playback and later phases. Append-only. -->
- C1 2026-12-19: "全部推しで(2は(A))" — 確認の1〜5をすべて推しで承認。1: DOCS-AUDIT #1〜#3 は accept-drift。2: 手確認の環境は (A) NixOS の仮想環境。3: 成功基準4の証拠は作者の手確認の記録（held-out、E9）。4: ユーザー辞書は fcitx5 版と共有。5: Edge coverage E1〜E9 と Prohibitions N1〜N5 は下書きのまま。
