<!--
  同期影響レポート
  ==================
  バージョン変更: 6.1.0 → 6.2.0（MINOR: 第3のサブツリー windows-sekka/ の追加と原則の拡張。
  program「windows-sekka」の SYNTHESIS「憲章改訂の中身」(1)〜(8)、DOCS-AUDIT の裁定
  「3. #1 fix-doc, #2 accept-drift, #3 fix-doc, #4 fix-doc」）
  変更された原則:
    - 基本方針・プロジェクト構成・責務分離: 第3のサブツリー windows-sekka/（Rust の TIP・
      辞書サーバ、後に設定 exe とインストーラ、公開ミラーあり）を追加。TSF の実装・Windows の
      OS の状態の収集・候補ウィンドウの描画・Windows の設定は windows-sekka、判断は libsekka。
      README.en.md の例外を windows-sekka にも適用。構成図の tools/ に bump_version.py を明記（#1）
    - 原則 I: Rust の規則を windows-sekka に適用。windows-sekka の unsafe は COM・Win32・libsekka の
      C ABI の呼び出しの境界に限り // SAFETY: を必須とし、TIP の COM メソッドはパニックを HRESULT に
      変える。libsekka の #[cfg(windows)] は安全な std の API に限定
    - 原則 II: windows-sekka の単体テスト・辞書サーバの統合テスト（windows-latest）と、
      仮想環境の手確認の手順書を追加
    - 原則 III: Microsoft の IME 要件に従う自前の候補ウィンドウを条件付きで許可。Windows の設定と
      エラーの伝え方（ポップアップ）を追加。fcitx5-sekka の既存の規定は不変
    - 原則 IV: Windows の指標（WorkingSetSize・PrivateUsage、Activate から入力可能まで、Ctrl-J の
      KeyDown から composition の更新まで）に 45MB・200ms・100ms を適用。5ms・1ms の文は不変（#2）
    - FFI境界規約: 既存の関数の形と意味を変えず、足すだけとする規定を追加
    - 開発ワークフロー: ブランチ保護が使えない間の CI 通過の確かめ方を追加（#3）
    - 品質ゲート: windows-sekka の列と、libsekka の windows-latest のゲートを追加
  追加セクション: なし（既存セクション内の追加のみ）
  削除セクション: なし
  テンプレート更新状況: .specify/templates/ は削除済み（対象なし）。CLAUDE.md の構成表と
    tools/ 行を同じ task で更新（#4）
  保留TODO: Windows の指標の計測は M005 で行う
-->

# sekka-fcitx5 憲章

## 基本方針

本プロジェクトは、日本語入力変換システムSekka（石火）のfcitx5実装を開発する。
本リポジトリ（sekka-workspace）は開発用メタリポジトリであり、以下の三つの
サブディレクトリを含む。fcitx5-cskkと同様のスキームを採用する。
将来、各サブディレクトリは独立リポジトリに分離する前提で設計する
（libsekkaは作者個人アカウント、fcitx5-sekkaはfcitx5 organizationに移管、
windows-sekkaは公開ミラーで公開する）。

- **libsekka/**: Rustで実装するSekka変換ライブラリ。C ABIを公開し、
  辞書管理、入力状態管理、候補リスト構築を担当する。
- **fcitx5-sekka/**: C++で実装するfcitx5フロントエンドモジュール。
  libsekkaのC ABIを介してfcitx5フレームワークと統合する。
- **windows-sekka/**: Rustで実装するWindows版。x64のTSFテキストサービス（TIP）と、
  利用者ごとに1つの辞書サーバ（libsekkaをrlibでリンクし、名前付きパイプでTIPと
  つながる）からなる。後のmilestoneで設定exeとインストーラを加える。公開ミラーあり。

開発の管理（意図、計画、タスク、レビュー等）はGSD Pathのパイプラインとして本メタ
リポジトリの`.project/`に一元化し、各サブディレクトリにまたがる作業を統合的に
追跡する。spec-kit時代の`specs/`とGSD Core時代の`.planning/`は凍結した履歴として残す。

本プロジェクトは日本語入力変換システムであり、利用者は日本語話者に限定される。
したがって、すべてのドキュメント（仕様書、計画書、タスク一覧、チェックリスト等）、
`e2e/` のテストとコメント、および本メタリポジトリのコミットメッセージは日本語で
作成しなければならない（MUST）。ただし、公開サブツリー（`libsekka/`・`fcitx5-sekka/`・`windows-sekka/`）
内のコメントは、公開ミラーの利用者に向けて英語で書かなければならない（MUST）。
また、公開サブツリーの英語版README（`README.en.md`）は、公開ミラーの利用者に向けた
英語の文書として例外とし、同じディレクトリの日本語版`README.md`と同じ内容に保たなければ
ならない（MUST）。

## プロジェクト構成

```
sekka-workspace/                   # 開発用メタリポジトリ
├── .specify/memory/               # 本憲章（constitution.md）
├── .project/                      # GSD Path のパイプラインの状態と成果物
├── .planning/ ・ specs/           # GSD Core・spec-kit 時代の凍結した履歴
├── e2e/                           # 隔離した fcitx5 に DBus で接続する pytest の E2E
├── tools/                         # 公開ミラー用のスクリプト・版上げ（bump_version.py）・commitlint
├── libsekka/                      # Rust ライブラリ（将来独立リポジトリ化）
│   ├── src/
│   │   ├── lib.rs                 # ライブラリエントリポイント
│   │   ├── capi.rs                # C ABI バインディング（C ABI の単体テストを含む）
│   │   └── ...                    # 内部モジュール
│   └── Cargo.toml
├── fcitx5-sekka/                  # fcitx5 フロントエンド（将来fcitx orgに移管）
│   ├── src/
│   │   ├── sekka.h / sekka.cpp
│   │   └── ...
│   ├── test/                      # GoogleTest
│   └── CMakeLists.txt
└── windows-sekka/                 # Windows 版（Rust の TIP・辞書サーバ、公開ミラーあり）
```

### 責務分離

| 責務 | 担当 |
|------|------|
| 辞書管理（マスター辞書・ユーザー辞書） | libsekka |
| 入力状態管理・変換ロジック | libsekka |
| ローマ字かな変換・大文字規則解釈 | libsekka |
| Jaro-Winklerあいまい検索 | libsekka |
| 候補リスト構築・管理 | libsekka |
| C ABI の公開 | libsekka（cbindgen + cargo-c） |
| fcitx5 InputMethodEngineV2 実装 | fcitx5-sekka |
| fcitx5 UI統合（候補表示、プリエディット） | fcitx5-sekka |
| fcitx5 設定フレームワーク統合 | fcitx5-sekka |
| 判断（キーの写像の規則・変換キーの判定・Test 段の問い合わせを含む） | libsekka |
| TSF の実装（TIP） | windows-sekka |
| Windows の OS の状態を集めること（キーボードの状態・文字・修飾） | windows-sekka |
| 辞書サーバと名前付きパイプ | windows-sekka |
| 候補ウィンドウの描画（Windows） | windows-sekka |
| Windows の設定（設定ファイルとダイアログ） | windows-sekka |

## 基本原則

### I. コード品質

すべてのソースコードは以下の基準を遵守しなければならない（MUST）：

**Rust（libsekka・windows-sekka）:**

- Rustの標準命名規約に従わなければならない（MUST）：関数・変数は
  `snake_case`、型・トレイトは`PascalCase`、定数は`UPPER_SNAKE_CASE`。
- `cargo clippy`を警告ゼロで通過しなければならない（MUST）。
  `#[allow(...)]`による抑制にはインラインで理由コメントを付記する。
- `cargo fmt`によるフォーマットチェックを通過しなければならない（MUST）。
- `unsafe`ブロックはC ABI境界（`capi.rs`）に限定しなければならない（MUST）。
  唯一の例外は、マスター辞書を読み取り専用でmmapする
  `libsekka/src/dictionary/immutable_dict.rs`の`Mmap::map`であり、その直前に
  安全である条件を説明する`// SAFETY:`コメントがあることを条件とする（MUST）。
  それ以外での`unsafe`使用にはPRレビューでの正当性確認を必要とする。
- libsekkaの`#[cfg(windows)]`のコードは、安全なstdのAPIに限らなければ
  ならない（MUST）。Windows向けに`unsafe`を足してはならない（MUST NOT）。
- windows-sekkaの`unsafe`ブロックは、COM・Win32のAPIと、libsekkaのC ABI
  （`sekka::capi`の`sekka_*`。辞書サーバはこれだけを呼ぶ）の呼び出しの
  FFI境界に限定しなければならない（MUST）。各ブロックの直前に、安全である
  条件を説明する`// SAFETY:`コメントを付けなければならない（MUST）。
- windows-sekkaのTIPのCOMのメソッドは、パニックを捕捉して失敗のHRESULTに
  変えなければならない（MUST）。ホストのアプリを落としてはならない（MUST NOT）。
- すべての公開型・関数にはdocコメントを付与しなければならない（MUST）。

**C++（fcitx5-sekka）:**

- fcitx5フレームワークの命名規約に従わなければならない（MUST）：
  メンバ関数・変数は`camelCase`、型・クラスは`PascalCase`。
- clang-format・clang-tidyは、マージ前に手元で通すことを確認しなければ
  ならない（MUST）。CIのゲートには含めない。
- コンパイラ警告は`-Wall -Wextra -Werror`でエラーとして扱う（MUST）。

**共通:**

- デッドコード、未使用のインポート/インクルード、コメントアウトされた
  コードブロックはマージ前に削除しなければならない（MUST）。
- すべての関数は単一の明確な責務を持たなければならない（MUST）。
  fcitx5コールバック（`keyEvent()`等）やRustのFFI関数においては、
  状態遷移の可読性を優先し、機械的な行数制限は適用しない。

**理由**: 二言語にまたがるプロジェクトでは、各言語のエコシステム規約に従う
ことが最も重要である。Rustエコシステムの規約に従うことでcrateとしての
品質を保ち、fcitx5の規約に従うことで他のアドオンとの一貫性を確保する。

### II. テスト標準

すべての成果物コードは以下のテスト要件を満たさなければならない（MUST）：

**libsekka（Rust）:**

- コアロジック（入力状態管理、候補構築、辞書検索、ローマ字変換、
  あいまい検索）に対してRustのユニットテスト（`#[cfg(test)]`モジュール）を
  作成しなければならない（MUST）。
- C ABI関数は、`capi.rs`の単体テスト（`#[cfg(test)]`モジュール）と
  fcitx5-sekkaのGoogleTestで、FFI境界の正しさを検証しなければならない（MUST）。

**fcitx5-sekka（C++）:**

- GoogleTestフレームワークを使用し、`-DENABLE_TEST=ON`でビルドする。
- 統合テストで、入力シーケンスから候補表示までの一連のフローを検証
  しなければならない（MUST）。統合テストは、隔離した fcitx5 に DBus で接続する
  `e2e/` の pytest（`e2e/conftest.py` の隔離ハーネス）で満たす。

**windows-sekka（Rust）:**

- Linuxでも走る単体テスト（`#[cfg(test)]`モジュール）を作成しなければ
  ならない（MUST）。
- Windowsの統合テストは、実の辞書サーバに名前付きパイプで打鍵表を流すテストと、
  AppContainerの中のクライアントからの接続のテストで満たし、GitHub Actionsの
  `windows-latest`で回さなければならない（MUST）。
- TSFを通すテスト用ホストのテストは、`windows-latest`で安定して動くときだけ
  ゲートに入れる。
- メモ帳・Edge・（後のmilestoneの）32ビットのアプリ・ストアアプリでの動作は、
  仮想環境での手確認の手順書（打鍵と期待結果の表、記録欄）で確かめなければ
  ならない（MUST）。

**共通:**

- すべてのバグ修正には回帰テストを含めなければならない（MUST）。
- 既定ブランチ（`master`）での不安定なテストは許容されない（MUST NOT）。
  断続的に失敗するテストは隔離し、1開発サイクル以内に修正する。

**理由**: 二つのサブプロジェクト間のFFI境界は最もバグが生じやすい箇所
である。Rust側のユニットテスト、`capi.rs`のC ABIテスト、fcitx5-sekkaのGoogleTestと
`e2e/`の統合テストの三層で
カバーすることで、境界をまたぐリグレッションを防止する。

### III. ユーザーエクスペリエンスの一貫性

すべてのユーザー向け動作は一貫性と予測可能性を維持しなければならない（MUST）：

- 本モジュールは、libsekkaから受け取った変換結果を忠実に表示
  しなければならない（MUST）。候補の並び替えやフィルタリング等、
  ライブラリ結果を改変する処理をfcitx5-sekka側で行ってはならない（MUST NOT）。
- UI要素（候補ウィンドウ、ステータスインジケータ）はfcitx5の標準API
  （InputContext、CandidateList等）を通じて表示しなければならない（MUST）。
  fcitx5のテーマ機構を迂回する独自描画を行ってはならない（MUST NOT）。
- エラー状態（辞書ロード失敗等）は、fcitx5の標準通知メカニズムを通じて
  ユーザーに伝達しなければならない（MUST）。入力状態に影響する操作の
  サイレント障害は禁止する。
- 設定管理はfcitx5の設定フレームワーク（`RawConfig`/`Configuration`マクロ）を
  使用しなければならない（MUST）。
- キーボードショートカットバインディングは、fcitx5のグローバルデフォルトと
  競合してはならない（MUST NOT）。変換キーはユーザーが設定可能でなければ
  ならない（MUST）。ほかの独自バインディング（Ctrl-R・Ctrl-G・選び直しのキー等）は
  文書化しなければならない（MUST）。

**Windows（windows-sekka）:**

Windowsにはfcitx5のテーマ機構と設定フレームワークが無いので、上のfcitx5の
APIについての規定に代えて、windows-sekkaには次を適用する（fcitx5-sekkaについての
上の規定は変わらない）。libsekkaの結果を忠実に表示する規定とサイレント障害の禁止は
windows-sekkaにも適用する。

- 候補ウィンドウは自前で描いてよい（MAY）。ただし、MicrosoftのIME要件に
  従うことを条件とする（MUST）: アプリのウィンドウに所有されるowned window、
  `ITfCandidateListUIElement`の実装、DPIを宣言しないこと、
  `EVENT_OBJECT_IME_SHOW`／`EVENT_OBJECT_IME_HIDE`／`EVENT_OBJECT_IME_CHANGE`の発行。
- 設定は設定ファイルと設定のダイアログで行う（後のmilestone）。
- エラーの伝え方: 辞書サーバにつながらない（接続の失敗・応答の時間切れ・途中で
  切れた）、またはサーバが辞書を開けないと知らせてきた（`Response::Hello`の
  `notice`）とき、TIPは自前の小さなポップアップ（owned window、
  `WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`、フォーカスを奪わない、
  入力位置の近く）に日本語の1行を約5秒出さなければならない（MUST）。出すのは状態が
  変わったとき（つながらないと分かった最初の打鍵、noticeを受けたとき）に1回で、
  つながり直すまで同じ知らせを繰り返さない。キーは食べずにアプリへ素通しし、知らせずに
  素通しだけすることはしてはならない（MUST NOT、サイレント障害の禁止）。知らせを
  ファイル・ログ・ネットワークに出してはならない（MUST NOT）。

**理由**: 入力メソッドはユーザーが継続的に依存するインフラストラクチャである。
fcitx5の標準APIと設定機構に従うことで、ユーザーは他のfcitx5アドオンと
同じ操作感で本モジュールを利用できる。

### IV. パフォーマンス要件

すべてのコードは以下のパフォーマンス制約を満たさなければならない（MUST）：

- fcitx5-sekka側のオーバーヘッド（キーイベント受信からlibsekka呼び出し、
  およびlibsekka応答からfcitx5への候補反映まで）は合計5ms以下で
  なければならない（MUST）。
- libsekka内のローカル処理（入力状態遷移、キャッシュ参照等）は
  1ms以下でなければならない（MUST）。
- エンドツーエンド遅延（キー入力から候補表示まで）は100ms以下で
  なければならない（MUST）。すべての処理はローカルで完結する。
- メモリ使用量は、Sekka（libsekka + fcitx5-sekka）による増分で45MBを
  超えてはならない（MUST NOT）。指標・測る時点・基準は次のとおりとする。
  - 指標: Sekka有りと無しの、隔離fcitx5のVmRSSの差。
  - 測る時点: フル辞書（SKK-JISYO.L由来）の定常状態（20語×3周の変換の後）。
  - 基準: Sekka無しは`enable_addons=("keyboard","dbus","dbusfrontend")`で
    起動した隔離fcitx5の、FocusIn後のVmRSS。
  - 内訳: anonymous分とコード（libsekka.so・sekka.so）で約7MB、辞書のmmapで
    約33MB。辞書の分は読み取り専用のfile-backed mappingなので、メモリが
    足りなくなればOSが回収できる。
  - 計測するテスト: `e2e/test_rss_budget.py`（VmRSSを`[RSS]`の行に出す。
    記録専用で合否には含めない）。2026-11-25の実測は差40.5〜40.8MB
    （3回）で、上限はこれを5MB刻みで切り上げた値である。
- 起動時間（fcitx5モジュール読み込みから入力可能状態まで）は200msを
  超えてはならない（MUST NOT）。辞書の遅延ロードを許容する（MAY）。
- Windows（windows-sekka）では、上の数値を次の指標に当てる。計測はM005で行い、
  初回の実測の後にLinuxと同じく5MB刻みで見直す。
  - メモリ: 辞書サーバのプロセスの`GetProcessMemoryInfo`の`WorkingSetSize`と、
    テスト用ホストでのSekka有りと無しの`WorkingSetSize`の差（TIPの増分）の和が
    45MBを超えてはならない（MUST NOT）。`PrivateUsage`も記録する。測る時点は
    フル辞書の定常状態（20語×3周の変換の後）で、記録専用の行に出す。
  - 起動時間: 辞書サーバが動いている状態で、`ITfTextInputProcessor::Activate`から
    入力できる状態まで（パイプの接続を含む）が200msを超えてはならない（MUST NOT）。
  - 遅延: Ctrl-Jの`KeyDown`からcompositionの更新までが100ms以下でなければ
    ならない（MUST）。

**理由**: FFI境界を越える呼び出しは遅延の主要因となりうる。
libsekkaとfcitx5-sekkaそれぞれのオーバーヘッドを分離して計測可能にする
ことで、ボトルネックの特定と最適化を容易にする。

## FFI境界規約

libsekkaが公開するC ABIは以下の規約に従わなければならない（MUST）：

- 関数名は`sekka_`プレフィックスを使用する（例: `sekka_context_new()`、
  `sekka_context_process_key_event()`）。
- 不透明型は`SekkaXxxFfi`の命名規約に従う
  （例: `SekkaContextFfi`、`SekkaDictionaryFfi`）。
- C ABIヘッダーの生成にはcbindgenを使用し、ライブラリの配布には
  cargo-c（`cargo cinstall`）を使用する。
- pkg-configファイルを提供し、fcitx5-sekka側は`pkg_check_modules()`で
  libsekkaを検出しなければならない（MUST）。
- FFI関数でのパニックは禁止する（MUST NOT）。すべてのFFI関数は
  `catch_unwind`等でパニックを捕捉し、エラーコードとして返す。
- 既存の関数の形（名前・引数・戻り値）と意味を変えてはならない（MUST NOT）。
  新しい判断や機能は、新しい関数として足すだけとする。

## 開発ワークフロー

すべての貢献者は以下のワークフローに従わなければならない（MUST）：

- 開発はGSD Pathのmilestoneごとに、既定ブランチ`master`から作る
  `gsd-path/M###`ブランチ（例: `gsd-path/M002`）で行わなければならない（MUST）。
- すべての変更は`gsd-path/M###`からのプルリクエストで`master`に取り込まなければ
  ならない（MUST）。`master`への直接プッシュは禁止する。
- マージ前に少なくとも1名のメンテナによるコードレビューが
  必要である（REQUIRED）。
- CIパイプラインはマージ前に通過しなければならない（MUST）。
  PRに文書化されたメンテナの明示的な承認なしに例外は認めない。
  GitHubのブランチ保護（必須チェック）が使えない間は、マージする人がPRのCIが
  すべて緑であることを確かめてからマージする手順で、この規定を守る。
- コミットメッセージはConventional Commitsフォーマット
  （`type: description`）に従わなければならない（MUST）。例外として、GSD Pathが
  付ける件名 `T###:`（`T`に数字ちょうど3桁）・`plan:`・`ship:`・`integrate:`・
  `roadmap:`・`attest:` を認める。判定は`tools/commitlint.py`にあり、ルートCIのcommitlintジョブで強制する。
- ビルドシステムはlibsekkaとwindows-sekkaにCargo、fcitx5-sekkaにCMakeを使用する。
  fcitx5-sekkaのCMakeはfcitx5のCMakeモジュール
  （`Fcitx5CompilerSettings.cmake`等）を活用しなければならない（MUST）。

## 品質ゲート

以下のゲートはCIパイプラインで強制しなければならない（MUST）：

| ゲート | libsekka | fcitx5-sekka | windows-sekka |
|--------|----------|-------------|---------------|
| フォーマット | `cargo fmt --check` | - | `cargo fmt --check` |
| 静的解析 | `cargo clippy` 警告ゼロ | - | `cargo clippy` 警告ゼロ（`windows-latest`） |
| ビルド | `cargo build --release` | `-Wall -Wextra -Werror` | `windows-latest` で x64 の辞書サーバと TIP をビルド |
| ユニットテスト | `cargo test`（`capi.rs`のC ABIテストを含む） | GoogleTest 全通過 | `windows-latest` で `cargo test` 全通過 |
| 統合テスト | - | `e2e/`（隔離した fcitx5 に DBus で接続）で全通過 | `windows-latest` で辞書サーバの統合テスト（パイプで打鍵表、AppContainer からの接続）全通過 |
| Windows | `windows-latest` で `cargo fmt --check`・`cargo clippy` 警告ゼロ・`cargo build --release`・`cargo test` | - | （上の各行が `windows-latest`） |
| コミット件名 | `tools/commitlint.py`（リポジトリ全体） | 同左 | 同左 |

fcitx5-sekkaのclang-format・clang-tidyはCIのゲートではなく、原則Iのとおり
マージ前に手元で通すことを確認する。

## ガバナンス

本憲章はfcitx5-sekkaプロジェクトの開発基準に関する最上位の
権威ある文書である。本文書と他のガイダンスの間に矛盾がある場合、
本憲章が優先する。

- **改訂**: 本憲章へのすべての変更はプルリクエストを通じて提案し、
  すべてのアクティブメンテナによるレビューを経て、全員一致の承認を
  得た場合のみマージしなければならない（MUST）。
- **バージョニング**: 本憲章はセマンティックバージョニングに従う：
  - MAJOR: 原則の削除または互換性のない再定義。
  - MINOR: 新しい原則の追加またはガイダンスの実質的な拡張。
  - PATCH: 明確化、表現改善、誤字修正。
- **コンプライアンスレビュー**: すべてのプルリクエストは、該当する原則への
  準拠を確認する自己評価を含まなければならない（MUST）。
  レビュアーはこの評価を検証しなければならない（MUST）。
- **違反の処理**: マージ後に発見された違反は、高優先度の課題として追跡し、
  現在の開発サイクル内で解決しなければならない（MUST）。

**Version**: 6.2.0 | **Ratified**: 2026-03-03 | **Last Amended**: 2026-12-08
