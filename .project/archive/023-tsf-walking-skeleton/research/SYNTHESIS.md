# Synthesis — tsf-walking-skeleton（M001、milestone mode）

<!-- Written by /gsd-path-plan milestone mode. Settled-only: every line cites
     the program .project/SYNTHESIS.md, .project/CHARTER.md, or the
     .project/ROADMAP.md M001 entry. No new decisions or runner-ups. -->

## Settled

- 実装言語と libsekka の結び方 — Rust・windows crate 0.62 系に固定・`Cargo.lock` をコミット、libsekka は x64 の辞書サーバに rlib で静的にリンクして `sekka::capi::sekka_*` だけを呼び、libsekka の状態は1本の所有スレッドが持つ。TIP は libsekka を持たず状態を `RefCell`／`Cell` で持つ（program SYNTHESIS「実装言語と libsekka の結び方」）
- プロセス構成 — 利用者ごとに1つの Medium のサーバ、TIP の文脈ごとに libsekka の context を1つ、利用者 SID を含む名前のパイプ、SDDL は AC・SY・BA・利用者 SID と Low の必須ラベル、時間切れで素通しして知らせる（program SYNTHESIS「プロセス構成とユーザー辞書の共有」）
- 辞書サーバの起動 — この milestone は TIP の側だけ（サーバが居なければ同じフォルダの exe を起こす）。起こすのは Medium の TIP だけで、High・AppContainer・Low は起こさない（program SYNTHESIS「辞書サーバの起動」、INTENT E11・C1）。HKLM の Run は M005（ROADMAP M001 Scope: out）
- TSF の最小構成 — `ITfTextInputProcessorEx`・前面のキーシンク（Test・本番・KeyUp）・`ITfCompositionSink`・スレッドとフォーカスのシンク・edit session、LANGID 0x0411、モードアイコン無し、`OnCompositionTerminated` で reset 相当。表示属性・UIElement・カテゴリ8つは M002 以降（program SYNTHESIS「TSF の最小構成と参照実装」）
- キーの読み替え — TIP は VK・lParam・`GetKeyboardState`・状態を変えない `ToUnicodeEx` 2回・VK_PACKET を集め、写像は libsekka に足す純粋な関数（program SYNTHESIS「キーの読み替え（VK から keysym へ）」）
- libsekka へ移す判断（この milestone の分） — 変換キーの集合の設定関数・変換キーの判定込みの新しい入口・状態を変えない問い合わせ関数（押下と離し）・キーの写像の関数を C ABI に足す。既存の関数は変えず、fcitx5-sekka はまだ乗り換えない（program SYNTHESIS「libsekka へ移す判断の範囲と C ABI の足し方」、ROADMAP M001 Scope: in）
- OnTestKeyDown への答え方 — Test 段は問い合わせ関数、本番段は新しい入口、確定してから素通しのキーは確定を書いてから pfEaten=FALSE（program SYNTHESIS「OnTestKeyDown への答え方」）
- libsekka への依存の張り方 — `windows-sekka/Cargo.toml` は公開 libsekka の版タグへの git 依存、ルートの `.cargo/config.toml` の `[patch]` で `libsekka/` に差し替える（program SYNTHESIS「libsekka への依存の張り方」）
- ビルドの場所と Windows の CI — `windows-latest`・MSVC の x64、`rust-toolchain.toml` 1.100.1 に Windows のターゲットを足す、ルート CI に libsekka と windows-sekka の Windows のジョブ、既存の Linux のジョブには触れない（program SYNTHESIS「ビルドの場所と Windows の CI」）
- ユーザー辞書のロック待ち — `is_lock_contention` が ERROR_LOCK_VIOLATION（33）も競合と見る（program SYNTHESIS「ユーザー辞書のロック待ちの Windows 対応」）
- 自動テストの方法 — 単体テスト・パイプで打鍵表を流すサーバの統合テスト・AppContainer の中のテスト用クライアント、TSF のテスト用ホストは安定したときだけゲート、メモ帳・Edge は手順書の手確認（program SYNTHESIS「自動テストの方法」）
- 憲章改訂の中身 — 6.2.0（MINOR）で (1)〜(8)、DOCS-AUDIT #1・#3 を同じ改訂、#4 と `CLAUDE.md` の構成表も同じ milestone、`windows-sekka/` の最初のコミットより前に landing（program SYNTHESIS「憲章改訂の中身」、CHARTER Constraints「憲章」）
- メモリと起動時間の上限の数値 — 憲章 IV の改訂に 45MB・200ms・100ms を書く。測るのは M005（program SYNTHESIS「メモリと起動時間の測り方と上限」、User rulings「2. (a)」）
- 範囲外 — 候補ウィンドウ（M002）、単語登録・x86・ストアアプリ（M003）、設定・SandS の機能（M004）、インストーラ・辞書の同梱・測定（M005）、公開・版上げ（M006）、ARM64・ナレーターの UIA（ROADMAP M001 Scope: out）
- vetoes — Linux 版の挙動と E2E を壊さない、C ABI の既存の関数の形を変えない、変換の処理を Windows 側に複製しない（CHARTER Full scope: out）
- 成功基準 — INTENT.md の SC1〜SC10（ROADMAP M001 Success criteria を C2 で言い直したもの）と Edge coverage E1〜E16・Prohibitions N1〜N10（INTENT C1）

## For the planner

- **Walking skeleton**: 憲章 6.2.0 の改訂 → libsekka の Windows ジョブと `is_lock_contention` → libsekka に入口・問い合わせ・写像の関数 → `windows-sekka/` の x64 サーバ（パイプ・SDDL）と x64 TIP（キーの状態を集める・2段・composition・確定・サーバの起動・時間切れの素通し）→ `regsvr32` で手で登録 → メモ帳と Edge で `Kanji` + Ctrl-J → 漢字、Enter で確定（program SYNTHESIS「For the planner」の Walking skeleton）。
- **Wave-1 blockers**: program SYNTHESIS「For the planner」の Wave-1 blockers と「Still unknown」の wave-1 spike の行（sled・memmap2 の Windows、AppContainer からのパイプと起こした子のトークン、2段のキーの素通しと順序、Ctrl・Alt のキー、`[patch]`、TSF のテスト用ホストの安定性、Windows でのエラーの伝え方）。結果は手順書と PR に残す（INTENT SC10）。
- **人の操作**: 憲章改訂の承認（作者が PR のコメントに書く）と仮想環境での手確認・記録（INTENT SC1〜SC6、C2）は作者の操作で、agent の task にしない。
