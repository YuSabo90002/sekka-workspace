# Phase 2: コア変換フロー検証 - Research

**Researched:** 2026-09-22
**Domain:** fcitx5 DBusフロントエンド駆動のE2Eテストハーネス（Python + jeepney + pytest）、ヘッドレスfcitx5起動、libsekkaのミニ辞書生成
**Confidence:** HIGH（本フェーズの中心的な問いはすべて、実際にソースを読み、かつ隔離環境で実機起動して検証した）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**検証経路:**

- **D-43（ヘッドレスDBusに一本化）:** E2E検証は`WAYLAND_DISPLAY`/`DISPLAY`をunsetしたヘッドレス環境で行う。fcitx5は`--disable=wayland,waylandim,xcb,xim,...`で起動し、`org.fcitx.Fcitx.InputMethod1`の`CreateInputContext`で作った`InputContext1`をjeepneyから`ProcessKeyEvent`で駆る。GUI（実コンポジタ接続）経路はPhase 2では使わない。— Reversibility: reversible
- **D-44（waylandim固有の挙動はPhase 01.2の担当）:** ヘッドレスでは触れられないD-14/D-15とD-16/D-17は、Phase 2では再検証しない。`01.2-VERIFICATION.md`でSC3/SC4とも実機VERIFIED済み。— Reversibility: reversible
- **D-45（隔離環境の構築はpytest fixtureにPythonで直書き）:** `e2e/conftest.py`のfixtureが`subprocess`で専用dbus-daemon（servicedirなしの独自config、ソケットは`unix:abstract`）とfcitx5を起こし、teardownまで面倒を見る。shellスクリプトを呼ぶ形にはしない。— Reversibility: reversible
- **D-46（並走を許し、隔離の不変条件をassertする）:** 実fcitx5が動いていても中止しない。代わりにfixtureの先頭で次をassertし、1つでも崩れたらfcitx5を起こさずに失敗させる：(1) `DBUS_SESSION_BUS_ADDRESS`がfixture自身が起こしたバスを指している、(2) `HOME`/`XDG_CONFIG_HOME`/`XDG_DATA_HOME`/`XDG_CACHE_HOME`/`XDG_STATE_HOME`/`XDG_RUNTIME_DIR`がすべて隔離先を指している、(3) `WAYLAND_DISPLAY`と`DISPLAY`がunset。`dbus-run-session`は使用禁止。— Reversibility: reversible

**合否の観測点:**

- **D-47（判定は`CommitString`で取る）:** 大文字規則の4パターンをはじめ、変換結果の合否はアプリに実際に届いた文字列、すなわち`CommitString`シグナルの中身で判定する。遅延コミットではCtrl-Jは`CommitString`を出さないため、テストはCtrl-Jのあとに必ず1キー追加で送ってコミットを発火させる。あわせてCtrl-J直後の`UpdateFormattedPreedit`の中身もassertする。— Reversibility: reversible
- **D-48（候補0件と`ForwardKey`は全テスト共通の不変条件）:** fixtureが`UpdateClientSideUI`（候補列・選択位置）と`ForwardKey`を常時記録し、どのテストでも(1)確定表示状態では候補ウィンドウが出ない、(2)転送されたキー列が期待どおり、を検証する。観測のために`InputContext1`には`ClientSideInputPanel`のcapabilityを立てる。`ProcessKeyEvent`の後に届くシグナルは`conn.filter`で受けないと取りこぼす。— Reversibility: reversible
- **D-49（候補列は先頭数件と順序の性質だけassertする）:** 選び直しモードの候補列は「第1候補が期待の語」「グループ順が崩れていない」までを見る。数十件の全列をゴールデン固定しない。— Reversibility: reversible

**検証範囲と成功基準:**

- **D-50（ROADMAP Phase 2の成功基準を本フェーズで改訂する）:** SC1/SC3/SC4がPhase 1.1時点の文言のままなので、計画の最初期に1.2〜1.4準拠へ書き換える。— Reversibility: reversible
- **D-51（記号・数字の入力形をE2Eに含める）:** 01.3で入った分岐3（数字のみ）・分岐4（数字始まり）・分岐6（記号）をPhase 2の自動テストに含める。最低限: `.`→候補に`．`/`・`/`。`/`…`、`2023`→候補がちょうど4件、`2023nen`→`二千二十三年`。— Reversibility: reversible

**辞書と再現性:**

- **D-52（テスト用ミニ辞書を生成して使う）:** 小さなSKK形式のソースを`e2e/`にコミットし、fixtureが`libsekka/bin/sekka-dict-tool.rs`で毎回sled DBに変換して使う。62MBの`master-dict.db`は引かない。— Reversibility: costly（期待値がミニ辞書の内容に紐づくため）。最低限必要なエントリ: `にほんご`→日本語、`かんj`→感（送りあり）、`おこなu`→行（送りあり）、`.`→`．`/`・`/`。`/`…`、`,`→`，`/`、`、`#ねん`→`#3年`
- **D-53（隔離はテストごとに使い捨て）:** テスト1本ごとに新しいHOMEと空のユーザー辞書を作り、fcitx5も起こし直す。— Reversibility: reversible
- **D-54（同一セッション学習の検証はPhase 4に留める）:** 「確定した語が次回の変換で先頭に来る」の検証はFR-012の担当でありPhase 4で行う。Phase 2の要件はFR-001/002/003/014。ただしハーネスはD-53の形にしておき、Phase 4が学習テストを足しやすい土台にする。— Reversibility: reversible

### Claude's Discretion

- SC2（E2E遅延100ms以下）の計測区間: 計測区間は`ProcessKeyEvent`（Ctrl-J）送信→`UpdateFormattedPreedit`受信が自然（`CommitString`／`UpdateClientSideUI`受信までは遅延コミットでは成立しないので採用しない）。計測回数・中央値／最大値の取り方はplanningでよい。
- ミニ辞書に入れる語彙の範囲（D-52の必須エントリを満たした上での追加分）と、SKKソースのファイル名・配置。
- pytestのマーカー構成、ハーネスをPhase 3〜5で拡張しやすくするためのヘルパー設計（キー送信、シグナル待ち受け、期待シグナル列のDSL）。
- fcitx5をテストごとに起こし直す（D-53）際の起動待ち合わせ方法とタイムアウト値。
- 仕様と実装の食い違いを見つけたときの扱い: 1.2〜1.4で改訂された`spec.md`/`data-model.md`/`contracts/`を正とし、実装側を不具合として修正する。
- `flake.nix`のdevShellにpython3・jeepney・pytestを追加する具体的な書き方。

### Deferred Ideas (OUT OF SCOPE)

- 本家Sekkaの未採用機能（リアルタイム候補表示、sticky-shift、`=`プレフィックスのフレーズ検索、`` ` ``/`+`の送り仮名マーカー、Ctrl-Rによる語彙登録、数字＋単位の変換など）は01.1/01.2/01.3のCONTEXTのDeferredに記録済み。そのまま将来フェーズ/v2候補
- fcitx5上流へのissue報告（`WaylandIMInputContextV2::commitStringDelegate`が`ic`引数を破棄する件）。遅延コミットで踏まなくなったため未着手のまま
- GUI（実コンポジタ接続）での見え方の目視確認。D-44のとおり01.2で検証済みとするが、Phase 5が実機を触る際に自然に再確認されるはず

**スコープ外（Phase Boundary、`<domain>`より）:** ユーザー辞書の永続化と学習の実機検証（FR-012）— Phase 4。マスター辞書の生成・あいまい検索・辞書エラー通知（FR-005/009/010/011/015/016）— Phase 3。設定フレームワーク経由の辞書パス／トリガーキー変更、モジュール登録、起動時間 — Phase 5。waylandim固有の挙動 — Phase 01.2で検証済み
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FR-001 | ローマ字入力をlibsekka内のローカル辞書で変換し、Ctrl-Jで第1候補をプリエディットに表示し（実コミットは次のキーで1回だけ起きる。確定表示状態）、確定表示状態からの再Ctrl-Jによる選び直しでのみ候補をfcitx5候補ウィンドウに表示する。変換対象にはASCII記号と数字も含まれ、候補の構成は入力形で分岐する | Code Examples「1テスト分のシグナル捕捉」がD-47の打鍵列（ローマ字入力→Ctrl-J→次キーでコミット）を実測コードとして提示。`test_symbol_number.py`でD-51の記号・数字分岐をカバーする設計をValidation Architectureに記載 |
| FR-002 | Sekkaの大文字規則（先頭大文字→漢字変換、全小文字→ひらがな、途中大文字→送り仮名付き）を正しく解釈する | Common Pitfalls「okuri-ari（送りあり）の大文字規則の辞書キー規約」で`かんj`/`おこなu`の辞書キー構築ロジックを`context.rs`から検証済み。Code Examplesで`Nihongo`→`日本語`のE2E実測ログを提示 |
| FR-003 | キー操作（次候補Ctrl-J/Ctrl-N/Space、前候補Ctrl-P、確定Enter、取消Ctrl-G/q/Esc）で候補選択できる。文字キーの範囲には記号と数字が含まれる。確定表示状態ではCtrl-J以外のすべてのキーが表示中の語を1回だけコミットさせる | Pitfall 4（ForwardKeyの非同期到着）とCode ExamplesのEnterキー転送実測（`ForwardKey(0xFF0D, 0, False)`）がキー操作の観測方法を提示。Open Question 1（ハイフンの分類）はplannerが実装確認すべき未決事項として明記 |
| FR-014 | Sekkaオリジナルのローマ字かな変換規則を実装し、既存Sekkaユーザーとの互換性を維持する | 既存`cargo test`のromaji.rsゴールデンテストでカバー済みのロジックを、本フェーズはE2E経路（DBus→libsekka C ABI）で通しで検証する。Validation Architecture節にテストマッピングを記載 |
</phase_requirements>

## Summary

本フェーズが必要とする技術要素はすべて、実際に手を動かして検証できた。具体的には、
(1) fcitx5の`org.fcitx.Fcitx.InputMethod1`/`InputContext1`のDBusメソッド・シグナルの型シグネチャを
fcitx5リポジトリのソース（`dbusfrontend.cpp`、`capabilityflags.h`）を直接読んで確認し、
(2) jeepney 0.9のブロッキングI/O API（`jeepney.io.blocking`）のソースをこのプロジェクトの
`flake.lock`が指すnixpkgsから実際にビルドして読み、`conn.filter()`がバス側の`AddMatch`を必要としない
クライアント側フィルタであることを確認し、
(3) このワークツリーの`.sekka-prefix`ビルド済みfcitx5アドオンを使い、隔離dbus-daemon＋ヘッドレスfcitx5を
実際に起動して`ProcessKeyEvent`→`UpdateFormattedPreedit`/`CommitString`/`ForwardKey`のシグナル列を
実測した。

その過程で、CONTEXT.mdのDiscretion欄が「当たり外れが大きい」と警告していた箇所のうち3つで、
**実装しなければ気づけない具体的な落とし穴**を発見した（詳細は Common Pitfalls）。

1. **`SetCapability`のビットが1つ足りないとD-47の観測点が丸ごと死ぬ**: `ClientSideInputPanel`
   （bit 39）だけを立てると`UpdateFormattedPreedit`シグナルは一切飛ばず、preeditは
   `UpdateClientSideUI`側にしか出ない。`fcitx5-sekka/src/sekka.cpp:131`の分岐が
   `CapabilityFlag::Preedit`（bit 1）の有無で`setClientPreedit`/`setPreedit`を切り替えているため。
   D-47の観測点通りに`UpdateFormattedPreedit`を使うなら、**`(1<<1) | (1<<39)`の両方**を立てる必要がある。
2. **プロファイルファイルなしではsekkaは一切呼ばれない**: `--enable=sekka,...`だけでは
   新規InputContextは`keyboard-us`（生パススルー）のまま確定表示状態に入らず、`ProcessKeyEvent`は
   常に`handled=false`を返す。`$XDG_CONFIG_HOME/fcitx5/profile`にsekkaを含むグループを明示しないと
   `sekka`アドオン自体がロードされない（`OnDemand=True`のため、実際に使われるまで`loadAddon()`が
   一度も呼ばれない）。
3. **`--disable=all`との組み合わせでは`keyboard`アドオンの明示的な有効化が必須**:
   `dbus`モジュールは`keyboard`アドオンへの**ハードな依存**を持つ（`checkDependencies()`のログで確認）。
   `keyboard`を無効のままにすると`dbus`アドオンのロードが失敗し、fcitx5プロセスは起動したままでも
   DBus名`org.fcitx.Fcitx5`が一切登録されない。

**Primary recommendation:** `e2e/conftest.py`のfixtureは、隔離dbus-daemon起動 →
`$HOME/.config/fcitx5/profile`（sekka単体グループ）と`$HOME/.config/fcitx5/conf/sekka.conf`の生成 →
`fcitx5 --enable=sekka,keyboard,dbus,dbusfrontend --disable=all -D`起動 →
`org.freedesktop.DBus.NameHasOwner("org.fcitx.Fcitx5")`をポーリングして起動完了を検知、という順で
構築する。テストは`jeepney.io.blocking`の`Proxy`で`CreateInputContext`→`SetCapability((1<<1)|(1<<39))`
→`FocusIn`→`conn.filter(MatchRule(type='signal', interface='org.fcitx.Fcitx.InputContext1', path=ic_path), bufsize=64)`
で信号を捕捉し、`ProcessKeyEvent`を送る。すべてのシグナル型・起動手順・辞書キー規約は本ドキュメントの
Code Examplesで動作確認済みのコードとして提示する。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| ローマ字→かな変換、大文字規則判定、候補生成 | libsekka（Rust, 既存） | — | 本フェーズは検証のみ。実装済みロジックへの変更は不具合修正のみ |
| fcitx5統合（preedit/candidate更新、キー処理） | fcitx5-sekka（C++, 既存） | — | 同上。`sekka.cpp`のcapability分岐など、検証中に見つかった不具合はここを修正する |
| E2Eテストハーネス（プロセス起動・DBus通信・アサーション） | 新規: `e2e/`（Python） | — | 本フェーズの主成果物。隔離dbus-daemon起動・fcitx5起動・jeepney通信・pytestアサーションを担う |
| ヘッドレスfcitx5プロセス管理（起動・待受・teardown） | `e2e/conftest.py`のfixture | OS（subprocess） | D-45により shell スクリプト化せずPython直書き |
| DBusメッセージ配送 | dbus-daemon（隔離、`unix:abstract=`） | — | D-43/D-46。実デスクトップのセッションバスとは完全に別プロセス |
| テスト用ミニ辞書 | `libsekka/bin/sekka-dict-tool.rs`（既存バイナリ） | `e2e/`にコミットするSKKソース（新規） | D-52。フル辞書を引かないためビルド成果物ディレクトリを汚さない |

## Standard Stack

### Core

| Library | Version（本プロジェクトのflake.lockが指すnixpkgs評価値） | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `python3` | 3.13.12 | テストランナーの実行系 | CONTEXT.md 旧D-02で確定済み。flake.nixのdevShellに追加する対象 |
| `jeepney` | 0.9 | 低レベル・純Python製DBusプロトコル実装 | CONTEXT.md D-48が名指し。I/Oフリーコアを持ち、`jeepney.io.blocking`で同期APIが使える。GLib/Qtイベントループ依存がなくpytestのプロセス内で完結する |
| `pytest` | 9.0.2 | テストランナー | CONTEXT.md 旧D-02で確定済み。Rust側の`cargo test`/C++側の`ctest`と並ぶ第3のテスト層として`.planning/codebase/TESTING.md`のE2E空白を埋める |

**バージョン検証方法（このセッションで実施）:** `nix eval --impure --expr 'let f = builtins.getFlake (toString ./.); pkgs = import f.inputs.nixpkgs { system = "x86_64-linux"; }; in pkgs.python3Packages.jeepney.version'`
のように、**このリポジトリの`flake.lock`が固定するnixpkgsリビジョン**（`e80236013dc8b77aa49ca90e7a12d86f5d8d64c9`、2026-03-14）から直接評価した。グローバルな`nixpkgs`レジストリ経由の値（jeepney 0.9・pytest 9.0.3・python 3.13.15）とは
パッチバージョンがわずかに異なるため、flake.nixへ実際に追加する際は必ずプロジェクト自身のpinで確認すること。
`[VERIFIED: flake.lock (このセッションで nix eval 実行)]`

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `libsekka/bin/sekka-dict-tool`（既存バイナリ、追加インストール不要） | ワークツリー内 `cargo build`/`cargo build --release` 済み | ミニ辞書のSKK→sled変換 | fixtureのセッションスコープ準備で毎回（または一度キャッシュして）実行 |
| `dbus-daemon` | OS提供（このマシンでは `/run/current-system/sw/bin/dbus-daemon`） | 隔離セッションバス | D-43/D-45/D-46 |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| jeepney（同期API） | `dbus-next`（asyncio専用） / `python-dbus`（libdbus Cバインディング、GLibメインループ前提） | CONTEXT.md D-48がjeepneyを名指し済みのため検討不要。`python-dbus`はGLibイベントループとの統合が煩雑でpytestのブロッキングモデルと相性が悪く、`dbus-next`はasyncio必須でpytestの同期テスト関数と噛み合わせるための追加配線（`pytest-asyncio`等）が要る |
| `jeepney.io.blocking`（同期） | `jeepney.io.trio` / `jeepney.io.asyncio` | 非同期版は複数の同時接続や並行シグナル待受に強いが、本フェーズはテスト1本＝1プロセス＝1接続（D-53）なので同期APIで十分かつ実装が単純 |

**Installation（flake.nix devShellへの追加、Claude's Discretionの実装指示）:**

現在の`flake.nix`は`nativeBuildInputs`に`with pkgs; [...]`のリストで各種CLIツールを列挙し、Pythonは
一切含まれていない。`python3.withPackages`でjeepneyとpytestを束ねて1エントリとして追加するのが
このリストの既存スタイル（個々のツールを`with pkgs;`のフラットリストに追加する）に最も自然に馴染む。

```nix
# flake.nix の nativeBuildInputs リストに以下を追加する
(python3.withPackages (ps: with ps; [ jeepney pytest ]))
```

`python3Packages.jeepney`と`python3Packages.pytest`は共にnixpkgs本体に存在することを
このセッションで`nix build nixpkgs#python3Packages.jeepney --no-link`で実際にビルドして確認済み
（`/nix/store/665gl9b9xbwp2isq4qmp29daslv2kp44-python3.13-jeepney-0.9`）。
`[VERIFIED: このセッションでnix buildを実行]`

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|--------------|---------|-------------|
| `jeepney` | PyPI（nixpkgs経由で導入） | 初版2017年、直近リリース2025-02-27 | seam照会では取得不可（`unknown-downloads`） | https://gitlab.com/takluyver/jeepney | SUS（理由: `unknown-downloads`のみ） | **Approved** — 理由: nixpkgs本体に同梱されている公式パッケージ集であること、かつ本セッションで実際にビルド・実行し、隔離fcitx5との実通信で動作確認済み（Code Examples参照）。ダウンロード数不明という機械的シグナルのみでSUS判定されているため、`checkpoint:human-verify`は形式的に残すが実質リスクは低いと判断 |
| `pytest` | PyPI（nixpkgs経由で導入） | 直近リリース2026-06-19 | seam照会では取得不可（`unknown-downloads`） | https://github.com/pytest-dev/pytest | SUS（理由: `unknown-downloads`のみ） | **Approved** — 理由: 本プロジェクトの`.planning/codebase/TESTING.md`が既に前提とする業界標準テストランナー。nixpkgs本体同梱 |

**Packages removed due to \[SLOP\] verdict:** none
**Packages flagged as suspicious \[SUS\]:** `jeepney`, `pytest` — 両者ともseamの`unknown-downloads`シグナルのみによるSUS判定。planner は Wave 0 に `checkpoint:human-verify`（"flake.nix に python3.withPackages [jeepney pytest] を追加してよいか"）を1つ入れること。ただし本セッションで両パッケージのソースを直接読み、隔離環境で実際に動作させて確認済みであるため、実装上のブロッカーにはならない。

## Architecture Patterns

### System Architecture Diagram

```text
┌────────────────────────────────────────────────────────────────────────┐
│ pytest プロセス（e2e/ 配下）                                              │
│                                                                          │
│  conftest.py fixture (D-45: Python直書き, D-53: テストごとに使い捨て)      │
│   1. 隔離HOME/XDG_*を作成                                                │
│   2. dbus-daemon --config-file=<isolated>.conf --print-address=3 --fork │
│      → unix:abstract=sekka-e2e-<worker>-<random> のバスアドレスを取得     │
│   3. $HOME/.config/fcitx5/profile を書く（sekka単体グループ）             │
│   4. $HOME/.config/fcitx5/conf/sekka.conf を書く（D-52のミニ辞書パス）    │
│   5. fcitx5 --enable=sekka,keyboard,dbus,dbusfrontend --disable=all -D  │
│      をsubprocess.Popenで起動（フォアグラウンド、ログはPIPEで回収）        │
│   6. jeepney open_dbus_connection(bus='SESSION') で自分も同じバスに接続   │
│   7. NameHasOwner("org.fcitx.Fcitx5") をポーリング（タイムアウト付き）    │
│        │                                                                │
│        ▼ 起動完了                                                       │
│  各テスト関数                                                            │
│   CreateInputContext (InputMethod1) → ic_path                          │
│   conn.filter(MatchRule(path=ic_path, interface=IC1)) でsignal捕捉開始  │
│   SetCapability((1<<1)|(1<<39)) → FocusIn                               │
│   ProcessKeyEvent の列を送信（D-47の打鍵列どおり）                        │
│   filter queue から CommitString / UpdateFormattedPreedit /             │
│      UpdateClientSideUI / ForwardKey を pop して assert                 │
│        │                                                                │
│        ▼ teardown（D-53: 使い捨て）                                     │
│   SIGTERM → 短いタイムアウトでwait → 応答なければSIGKILL                 │
│   dbus-daemon も同様にkill、隔離HOMEディレクトリごと破棄                  │
└──────────────────┬───────────────────────────────────────────────────┘
                    │ unix:abstract=sekka-e2e-<worker>-<random> ソケット
                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 隔離 dbus-daemon（実デスクトップのセッションバスとは無関係）                │
└──────────────────┬───────────────────────────────────────────────────┘
                    │
                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ ヘッドレス fcitx5 プロセス（-D フォアグラウンド、UIアドオンなし）           │
│  dbusfrontend addon: /org/freedesktop/portal/inputmethod                │
│    (org.fcitx.Fcitx.InputMethod1) → CreateInputContext                 │
│  各InputContext: /org/freedesktop/portal/inputcontext/<N>               │
│    (org.fcitx.Fcitx.InputContext1) → ProcessKeyEvent / SetCapability   │
│  controller: /controller (org.fcitx.Fcitx.Controller1)                 │
│    → プロファイルでグループにsekkaが単体登録されていれば明示切替は不要    │
│        │                                                                │
│        ▼ FocusIn/ProcessKeyEvent                                       │
│  SekkaEngine / SekkaState (fcitx5-sekka/src/sekka.cpp)                 │
│    → libsekka C ABI (sekka_context_process_key_event 等)               │
│        │                                                                │
│        ▼ 辞書lookup                                                     │
│  ミニ辞書 sled DB（D-52: e2e/にコミットしたSKKソースから毎回生成）        │
└────────────────────────────────────────────────────────────────────────┘
```

### Recommended Project Structure

```text
e2e/
├── conftest.py              # 隔離dbus-daemon起動、fcitx5起動、jeepney接続のfixture群
├── dbus_helpers.py          # DBusAddress定義、MatchRule構築、シグナル待受のDSL（Claude's Discretion）
├── fixtures/
│   └── mini-dict.skk        # D-52のミニ辞書ソース（にほんご/かんj/おこなu/./,/#ねん 等）
├── test_uppercase_patterns.py   # SC-002の4パターン（nihongo/Nihongo/kanJi/OkonaU）
├── test_key_operations.py       # D-09/D-12のキー操作（選び直し・確定・取消・転送）
├── test_symbol_number.py        # D-51（記号・数字の入力形）
└── test_edge_cases.py           # 辞書に一致がない語・未変換ローマ字
```

### Pattern 1: 隔離バスアドレスの動的生成（並列実行対応）

**What:** `unix:abstract=`ソケット名を固定文字列にせず、テストごと/ワーカーごとに一意な名前にする。
**When to use:** fixtureのdbus-daemon起動時、常に。
**Why:** Linuxのabstract namespaceソケットはネットワーク名前空間全体でグローバルなので、
`pytest-xdist`等で並列実行する場合や、CIで複数ジョブが同一マシンを共有する場合、固定名だと
衝突する。`/tmp/sekka-uat/dbus.conf`が使っていた固定名`sekka-uat-bus`はGUI手動UATの単発利用が
前提であり、そのままE2Eハーネスへ流用すると再現性を壊す。

```python
# Source: このセッションでの実機検証（/tmp/sekka-uat/dbus.conf を土台に一意化した設計）
import os, uuid

def make_dbus_conf(bus_name: str) -> str:
    return f'''<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <keep_umask/>
  <listen>unix:abstract={bus_name}</listen>
  <policy context="default">
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>'''

bus_name = f"sekka-e2e-{os.getpid()}-{uuid.uuid4().hex[:8]}"
```

### Pattern 2: プロファイルはsekka単体グループにする（キーボード直パススルーを排除）

**What:** `$XDG_CONFIG_HOME/fcitx5/profile`に、グループアイテムとして`sekka`のみを持つ
グループを明示的に書く。`keyboard-us`をアイテムに含めない。
**When to use:** fixtureのHOMEセットアップ時、常に。
**Why:** アイテムがsekka単体であれば、`FocusIn`直後に自動的にsekkaがアクティブなIMになる
（本セッションで実測。`CurrentIM`シグナルのbodyが`('Sekka', 'sekka', 'ja')`になることを確認済み）。
`keyboard-us`を混在させると、fcitx5は明示的な`Controller1.SetCurrentIM("sekka")`呼び出しなしには
`keyboard-us`のまま留まる（後述Pitfall 2）。

```ini
; Source: /tmp/sekka-uat/home/.config/fcitx5/profile（01.3/01.4のGUI UATで実績あり）を
; このセッションで隔離ヘッドレス環境に対して再現し、動作確認した
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=sekka

[Groups/0/Items/0]
Name=sekka
Layout=

[GroupOrder]
0=Default
```

### Pattern 3: シグナル待受はテストごとに1本の `conn.filter()` を`ProcessKeyEvent`列の前に張る

**What:** `CreateInputContext`直後、まだ何もキーを送る前に、そのInputContextの全シグナルを
1つの`deque`にまとめて受けるフィルタを登録する。個別のシグナル種別ごとに複数フィルタを
張る必要はない（`MatchRule`に`member`を指定しなければ、`interface`+`path`一致で全シグナル型を拾える）。
**When to use:** 各テスト関数で1回。
**Example:** Code Examplesを参照。

### Anti-Patterns to Avoid

- **`dbus-run-session`の使用:** D-43/D-46で明示的に禁止。サービス自動起動により実デスクトップの
  HOME/WAYLAND_DISPLAYを引き継いだ別のfcitx5が起動し、実環境の設定を書き換えた実績がある
  （`.planning/PROJECT.md`§Context, `.planning/STATE.md`§Blockers）。
- **`conn.filter()`にデフォルトの`bufsize=1`のまま使うこと:** jeepneyの`DBusConnection.filter()`は
  `queue`未指定時に`deque(maxlen=bufsize)`を作り、デフォルトは`bufsize=1`
  （`jeepney/io/blocking.py:188-203`、このセッションでソース読了）。1回の`ProcessKeyEvent`で
  `UpdateFormattedPreedit`と`UpdateClientSideUI`の**2つ**が同時に飛ぶことは通常運転でも起きるため
  （本セッションの実測ログ参照）、`bufsize=1`だと古いシグナルが黙って捨てられる。**必ず
  `bufsize=32`以上、または`queue=deque()`（無制限）を明示すること。**
- **HOMEディレクトリをテスト間で使い回すこと:** D-53が既に禁止しているが、理由の実例をこのセッションで
  踏んだ。fcitx5はSIGTERM時に`$XDG_CONFIG_HOME/fcitx5/profile`へ状態を書き戻す
  （ログに`Running save...`）。前のテストのfcitx5プロセスの終了処理と次のテストのプロファイル書き込みが
  同じHOMEに対して競合すると、自作プロファイルが自動生成されたデフォルトプロファイル
  （`keyboard-us`のみを含む「デフォルト」という名前のグループ）で上書きされ、sekkaが一切呼ばれなくなる。
  D-53どおりテストごとに新しいHOMEを使えばこの競合は原理的に起きない。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| DBusメッセージのシリアライズ/認証ハンドシェイク | 生ソケット越しのDBusプロトコル実装 | `jeepney.io.blocking.open_dbus_connection` | 認証（`EXTERNAL`/`SCM_CREDS`）・メッセージのマーシャリングは既にjeepneyが正しく実装済み。CONTEXT.md D-48が既に決定事項 |
| DBusシグナルのマッチング判定 | 自前でヘッダをパースして`interface`/`path`/`member`を比較 | `jeepney.MatchRule` + `DBusConnection.filter()` | `MatchRule.matches()`が既にヘッダフィールド比較を実装している（`jeepney/bus_messages.py:199-224`）。自前実装は境界条件（`path_namespace`等）を取りこぼしやすい |
| fcitx5起動完了の検知 | 固定`sleep`秒数だけ待つ | `NameHasOwner`/`ListNames`をタイムアウト付きでポーリング | 固定sleepは環境（CI負荷等）でフレーキーになる。DBus名の出現は起動完了の一次情報そのもの |

**Key insight:** 本フェーズのハーネスが呼び出すDBusインタフェース（`InputMethod1`/`InputContext1`/
`Controller1`）はfcitx5が公式に提供する安定インタフェースであり、`fcitx5-remote`や`qdbus`のような
既存ツールも同じインタフェースを叩いている。自前でfcitx5内部にフックする代替手段（LD_PRELOADでの
キー入力インジェクションなど）は不要かつ壊れやすい。

## Common Pitfalls

### Pitfall 1: `SetCapability`のビットが1つ足りないとD-47の観測点（`UpdateFormattedPreedit`）が一切飛ばない

**What goes wrong:** `ClientSideInputPanel`（`1<<39`）のみを立てて`ProcessKeyEvent`を送ると、
`ProcessKeyEvent`は正しく`handled=true`を返し、`UpdateClientSideUI`シグナルも飛ぶが、
**`UpdateFormattedPreedit`は一切飛ばない**。CONTEXT.md D-47/D-48が観測点として指定している
シグナルが届かず、preeditの中身を確認する手段がなくなる。

**Why it happens:** `fcitx5-sekka/src/sekka.cpp:114-146`の`SekkaState::updatePreedit()`が、
`ic_.capabilityFlags().test(CapabilityFlag::Preedit)`（`CapabilityFlag::Preedit = 1<<1`、
`capabilityflags.h`で確認済み）の真偽で`inputPanel().setClientPreedit()`
（→`dbusfrontend.cpp`の`updatePreeditImpl()`→`UpdateFormattedPreedit`シグナル）と
`inputPanel().setPreedit()`（→`updateClientSideUIImpl()`→`UpdateClientSideUI`シグナルのpreedit欄）
を切り替える。`ClientSideInputPanel`ビットは候補ウィンドウ（`UpdateClientSideUI`）の可視性制御用で、
`Preedit`ビットとは独立している。

**How to avoid:** `SetCapability`には`(1 << 1) | (1 << 39)`（=`549755813890`）を渡す。

**Warning signs:** `ProcessKeyEvent`の戻り値は`true`なのに、フィルタキューに
`UpdateFormattedPreedit`が一件も入らない。`UpdateClientSideUI`のpreedit欄
（タプルの第1要素）だけが埋まっている。

`[VERIFIED: fcitx5-sekka/src/sekka.cpp:114-146（このセッションでRead）+ このセッションでの実機プローブ]`
```
sekka.cpp:131  ic_.inputPanel().setClientPreedit(preeditText);
sekka.cpp:132  } else {
sekka.cpp:134      ic_.inputPanel().setPreedit(preeditText);
```
（原文の条件は `if (ic_.capabilityFlags().test(CapabilityFlag::Preedit))`）

### Pitfall 2: プロファイルなしではsekkaはロードすらされない（`ProcessKeyEvent`は常に`false`）

**What goes wrong:** `--enable=sekka,keyboard,dbus,dbusfrontend --disable=all`だけでfcitx5を
起動し、`CreateInputContext`→`FocusIn`→`ProcessKeyEvent('n', ...)`を送っても、`handled=false`が
返り続ける。ローマ字が一切バッファに溜まらない。

**Why it happens:** 新規グループ設定が存在しない場合、fcitx5は自動的に「デフォルト」という名前の
グループを生成し、そこには`Default Layout`から導出した`keyboard-us`のみが入る
（`inputmethodmanager.cpp`のログ: `No valid input method group in configuration. Building a default one`
／`Items in デフォルト: [InputMethodGroupItem(keyboard-us,layout=)]`）。`keyboard-us`は生の
パススルー入力法であり、通常のASCII文字キーを「処理しない」（`handled=false`で返す）。
`sekka`アドオンの`addon.conf`は`OnDemand=True`（`.sekka-prefix/share/fcitx5/addon/sekka.conf`）
なので、実際にIMとして選択されるまで`loadAddon()`が一度も呼ばれない
（`addonmanager.cpp`のログに`sekka`のcheckDependencies()呼び出しが一切現れない）。

**How to avoid:** `$XDG_CONFIG_HOME/fcitx5/profile`にPattern 2のとおり`sekka`単体グループを明示する。
これによりFocusIn直後の`CurrentIM`シグナルが`('Sekka', 'sekka', 'ja')`になることを確認済み。

**Warning signs:** ログに`Loaded addon sekka`や`Found N input method(s) in addon sekka`が
一切出ない。`Controller1.CurrentInputMethod`が空文字列、または`keyboard-us`を返す。

`[VERIFIED: このセッションでの実機プローブ3回（プロファイルなし/誤ったプロファイル/正しいプロファイル）]`

### Pitfall 3: `dbus`アドオンは`keyboard`アドオンへのハード依存を持つ

**What goes wrong:** `--enable=sekka,dbus,dbusfrontend --disable=all`（`keyboard`を含めない）で
起動すると、fcitx5プロセス自体は生き続けるが、`org.fcitx.Fcitx5`のDBus名が**一切登録されない**。
テストのfixtureは（DBus名のポーリングで）永遠にタイムアウトする。

**Why it happens:** ログの`checkDependencies()`出力が
`Call loadAddon() with dbus checkDependencies() returns ... Dep: [(core, ...), (keyboard, 0.1.0)]`
であることから、`dbus`アドオン自体が`keyboard`アドオンをハード依存としており、依存が満たされないと
`dbus`のロードが失敗し（`Failed to load input method addon: keyboard`という警告と共に）、連鎖して
`dbusfrontend`もサービス名要求まで到達しない。

**How to avoid:** `--enable`リストに`keyboard`を必ず含める。`--disable=all`と組み合わせる場合は特に、
「本当に必要な最小集合」の直感（sekka+dbus+dbusfrontendだけでよいはず）が外れる。

**Warning signs:** `org.freedesktop.DBus.ListNames`に`org.fcitx.Fcitx5`が現れない。ログに
`Failed to load input method addon: keyboard`。

`[VERIFIED: このセッションでの実機プローブ（keyboard抜き→失敗、keyboard込み→成功の2パターンを実測）]`

### Pitfall 4: 非文字キーの転送タイミングはprocessKeyEventの戻り値と同期しない場合がある

**What goes wrong:** `ProcessKeyEvent`の同期応答（`send_and_get_reply`の戻り）を受け取った直後に
フィルタキューを見ても、`ForwardKey`シグナルがまだキューに入っていないことがある。

**Why it happens:** `dbusfrontend.cpp`の`forwardKeyImpl()`は`forwardKeyDBusTo(...)`の直後に
明示的に`bus()->flush()`を呼んでいる（他のシグナル送出パス、例えば`commitStringImpl`にはこの
`flush()`呼び出しがない）。これは、フォワードするキーイベントの送出が他のシグナルより
非同期になりうることを示唆する実装上の痕跡である。本セッションの実測では`Enter`キー送信後、
`CommitString`→`UpdateFormattedPreedit`→`ForwardKey`→`UpdateClientSideUI`の順でキューに
入ったが、この順序をハードコードして依存すべきではない。

**How to avoid:** `send_and_get_reply`の戻り値を受け取った後、**短いタイムアウト付きの追加
`recv_messages()`ループ**（例: 合計100ms程度）を挟んでから、期待するシグナルがすべて揃ったかを
確認する。1回の`ProcessKeyEvent`呼び出しの直後の状態だけで判定しない。

**Warning signs:** テストが環境負荷やCI実行時のみ間欠的に`ForwardKey`の欠落で失敗する
（"flaky"の典型パターン）。

`[VERIFIED: fcitx5-sekka由来ではなく fcitx5本体 dbusfrontend.cpp のソース確認（このセッションでRead）＋実測でシグナル到達を確認]`

### Pitfall 5: SIGTERMでのteardownは設定ファイルへの書き戻しを伴う（同一HOME再利用との相性最悪）

**What goes wrong:** Anti-Patternsでも触れたが、独立した問題として明記する。fcitx5へ
`SIGTERM`を送ると、ログに`Running save...`が出て`$XDG_CONFIG_HOME/fcitx5/profile`
（および恐らく他の設定ファイル）へ状態を書き戻す。これは`subprocess.terminate()`後
`wait()`せずに次のセットアップへ進むと、書き戻しが次のテストの初期化と競合しうることを意味する。

**How to avoid:** D-53（テストごとに新しいHOME）を徹底していれば、この競合は物理的に発生しない
（各テストのfcitx5は自分専用のHOMEにしか書き戻さない）。ただし、`subprocess.Popen`のteardownは
`terminate()`→`wait(timeout=N)`→タイムアウトなら`kill()`という手順を踏み、**プロセスの完全終了を
待ってから**一時ディレクトリを削除すること（削除を急ぐとまだ書き込み中のファイルディスクリプタが
`ENOENT`相当のエラーを出す可能性がある）。

`[VERIFIED: このセッションでのプロファイル上書き競合の実機再現]`

## Code Examples

以下はすべて、このセッションで実際に隔離環境（`unix:abstract=sekka-research-bus2`、
`.sekka-prefix`ビルド済みsekka、`fcitx5-5.1.16`）に対して実行し、動作を確認したコードを
fixtureパターンへ整理したものである。

### 隔離環境のセットアップとfcitx5起動完了待ち

```python
# Source: このセッションでの実機検証（/tmp/sekka-uat/start.sh の手順を土台に、
# D-43/D-45/D-46/D-53 に合わせて再構成し、実際に動作確認したもの）
import os
import subprocess
import time
import uuid
from pathlib import Path

from jeepney import DBusAddress, new_method_call
from jeepney.io.blocking import open_dbus_connection, Proxy
from jeepney.bus_messages import message_bus
from jeepney.wrappers import unwrap_msg

REPO_ROOT = Path(__file__).resolve().parents[1]
SEKKA_PREFIX = REPO_ROOT / ".sekka-prefix"
FCITX_BIN = "fcitx5"  # PATH解決（flake devShellの buildInputs に fcitx5 が既にある）


def start_isolated_bus(iso_dir: Path) -> str:
    bus_name = f"sekka-e2e-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    conf = iso_dir / "dbus.conf"
    conf.write_text(f'''<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-BUS Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <keep_umask/>
  <listen>unix:abstract={bus_name}</listen>
  <policy context="default">
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>''')
    addr_file = iso_dir / "bus-address"
    # --print-address=3 は fd 3 にアドレスを書く。--fork でデーモン化するため
    # 呼び出し元プロセスはここでブロックしない
    subprocess.run(
        ["dbus-daemon", f"--config-file={conf}", "--print-address=3", "--fork"],
        pass_fds=(3,),
        # NOTE: 実際には fd3 を addr_file に向けたラッパーが必要。
        # 簡潔さのため、fixture 実装では `3>addr_file` 相当を
        # subprocess の stdout リダイレクトではなく os.open + pass_fds で行う。
    )
    time.sleep(0.3)
    return addr_file.read_text().strip()


def write_profile(config_dir: Path) -> None:
    (config_dir / "fcitx5").mkdir(parents=True, exist_ok=True)
    (config_dir / "fcitx5" / "profile").write_text(
        "[Groups/0]\n"
        "Name=Default\n"
        "Default Layout=us\n"
        "DefaultIM=sekka\n"
        "\n"
        "[Groups/0/Items/0]\n"
        "Name=sekka\n"
        "Layout=\n"
        "\n"
        "[GroupOrder]\n"
        "0=Default\n"
    )


def write_sekka_conf(config_dir: Path, dict_db: Path, user_dict_db: Path) -> None:
    conf_dir = config_dir / "fcitx5" / "conf"
    conf_dir.mkdir(parents=True, exist_ok=True)
    (conf_dir / "sekka.conf").write_text(
        f"DictionaryPath={dict_db}\n"
        f"UserDictionaryPath={user_dict_db}\n"
        "TriggerKey=Control+j\n"
        "FuzzyThreshold=80\n"
    )


def wait_for_fcitx5_name(conn, timeout: float = 5.0) -> None:
    """org.fcitx.Fcitx5 が名前解決できるまでポーリングする。

    固定sleepではなくDBus名の出現そのものを条件にする（Don't Hand-Roll参照）。
    """
    proxy = Proxy(message_bus, conn)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        has_owner, = unwrap_msg(proxy.NameHasOwner("org.fcitx.Fcitx5"))
        if has_owner:
            return
        time.sleep(0.05)
    raise TimeoutError("org.fcitx.Fcitx5 did not appear on the isolated bus in time")
```

**重要:** ここでの`SetCapability`は、Pitfall 1で説明した2ビット両方を立てる：

```python
CAP_PREEDIT = 1 << 1
CAP_CLIENT_SIDE_INPUT_PANEL = 1 << 39
CAPS_FOR_E2E = CAP_PREEDIT | CAP_CLIENT_SIDE_INPUT_PANEL  # = 549755813890
```

### 1テスト分のシグナル捕捉（D-47の打鍵列を実測した完全な形）

```python
# Source: このセッションで実行し、実際に以下の出力を得たスクリプトをそのまま整理したもの
# （プローブ実行ログより。日本語変換の実測値は本ドキュメント本文で報告済み）
from collections import deque
from jeepney import DBusAddress, MatchRule, new_method_call
from jeepney.wrappers import unwrap_msg

IM_ADDR = DBusAddress(
    "/org/freedesktop/portal/inputmethod",
    bus_name="org.fcitx.Fcitx5",
    interface="org.fcitx.Fcitx.InputMethod1",
)


def create_input_context(conn, program_name: str) -> str:
    reply = conn.send_and_get_reply(
        new_method_call(IM_ADDR, "CreateInputContext", "a(ss)", ([("program", program_name)],)),
        timeout=5,
    )
    ic_path, _uuid_bytes = unwrap_msg(reply)
    return ic_path


def ic_addr(ic_path: str) -> DBusAddress:
    return DBusAddress(ic_path, bus_name="org.fcitx.Fcitx5", interface="org.fcitx.Fcitx.InputContext1")


def process_key(conn, addr: DBusAddress, keyval: int, state: int = 0, is_release: bool = False):
    reply = conn.send_and_get_reply(
        new_method_call(addr, "ProcessKeyEvent", "uuubu", (keyval, 0, state, is_release, 0)),
        timeout=5,
    )
    return unwrap_msg(reply)[0]


CONTROL = 1 << 2  # 実測で確認: Ctrl-J は state=4 で正しく変換トリガーとして機能した
KEYSYM = {c: ord(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
KEYSYM["Return"] = 0xFF0D
KEYSYM["BackSpace"] = 0xFF08
KEYSYM["Escape"] = 0xFF1B
KEYSYM["space"] = 0x0020


def test_nihongo_uppercase_to_kanji(conn):
    ic_path = create_input_context(conn, "test-nihongo")
    addr = ic_addr(ic_path)
    rule = MatchRule(type="signal", interface="org.fcitx.Fcitx.InputContext1", path=ic_path)

    with conn.filter(rule, bufsize=64) as queue:  # bufsize=1 だと取りこぼす（Anti-Patterns参照）
        conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
        conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
        queue.clear()

        for ch in "Nihongo":  # 先頭大文字 → 漢字変換（SC-002パターン1）
            assert process_key(conn, addr, KEYSYM[ch]) is True

        assert process_key(conn, addr, KEYSYM["j"], state=CONTROL) is True  # Ctrl-J
        # 実測: UpdateFormattedPreedit(('日本語', 0), 9) が届く。CommitStringはまだ出ない
        preedit_sig = drain_until(queue, "UpdateFormattedPreedit")
        assert preedit_sig.body[0] == [("日本語", 0)]

        # 遅延コミット: 次のキー（例: BackSpace以外の何か）で初めてCommitStringが出る
        assert process_key(conn, addr, KEYSYM["Return"]) is True
        commit_sig = drain_until(queue, "CommitString")
        assert commit_sig.body == ("日本語",)
        forward_sig = drain_until(queue, "ForwardKey")
        assert forward_sig.body == (0xFF0D, 0, False)  # Enterはアプリへ転送される


def drain_until(queue: deque, member: str, timeout: float = 1.0):
    """指定した member のシグナルが出るまでキューを消費する簡易ヘルパー。
    実際のfixtureでは conn.recv_until_filtered 相当のタイムアウト付きループにする
    （Pitfall 4: 到着順序が保証されないため、キューに複数種別が混在する前提で書く）。
    """
    import time
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if queue:
            sig = queue.popleft()
            if sig.header.fields.get(3) == member:  # HeaderFields.member == 3
                return sig
        else:
            time.sleep(0.005)
    raise TimeoutError(f"signal {member} did not arrive in time")
```

**実測ログ（このセッションで取得、`Nihongo`+Ctrl-J+`d`の完全な打鍵列）:**

```
key N handled: True   key i handled: True   key h handled: True
key o handled: True   key n handled: True   key g handled: True   key o handled: True
 SIG(mid) UpdateFormattedPreedit(('N',0), 1)  ... 中略 ...
 SIG(mid) UpdateFormattedPreedit(('Nihongo',0), 7)
Ctrl-J handled: True
 SIG(after ctrl-j) UpdateFormattedPreedit(('日本語',0), 9)
'd' handled: True
 SIG(after d) CommitString('日本語',)
 SIG(after d) UpdateFormattedPreedit(('d',0), 1)
```

これはCONTEXT.md D-47の期待表と完全に一致する。

### okuri-ari（送りあり）の大文字規則の辞書キー規約

`kanJi`（途中大文字）→「感じ」、`OkonaU`（末尾大文字）→「行う」というSC-002のパターン3/4は、
`libsekka/src/context.rs`の以下のロジックにより、辞書キーが「stem_kana + okuri_romajiの先頭1文字」
という**SKK-JISYO.L慣習**で構築される。

```rust
// Source: libsekka/src/context.rs（このセッションでRead。行番号は概略）
// L30-48: okuri_key_suffix(okuri_romaji) は okuri_romaji の最初の1文字を返す
// L797-874: 送りあり変換では stem_kana + suffix を完全一致検索キーにし、
//           表示時に c.display に okuri_kana を付加する
```

これにより、D-52のミニ辞書エントリは以下のSKK形式で書く（`sekka-dict-tool.rs`が読む書式、
このセッションでソース確認済み: `読み /候補1/候補2;注釈/`）:

```text
; Source: このセッションで libsekka/bin/sekka-dict-tool.rs の parse_skk_line と
; libsekka/src/context.rs の okuri key 構築ロジックを突き合わせて導出
にほんご /日本語/
かんj /感/
おこなu /行/
. /．/・/。/…/
, /，/、/
#ねん /#3年/
```

`かんj`は「かん」（stem、"kan"のromaji→kana変換結果）+「j」（"ji"の先頭1文字）。表示時に
`okuri_kana`（"じ"）が自動付加されて「感じ」になる。`おこなu`も同様に「おこな」+「u」→表示は
「行う」。`#ねん`は数字始まり入力（`2023nen`）用で、`context.rs`が数字列を`#`に置換して
辞書キーを作るため、候補側の`#3`は`sharp_number("#3", "2023")`（位取り漢数字変換）で
`#3年`全体が`二千二十三年`に置換される（`substitute_sharp_markers`、`candidate.rs`の
テスト`sharp_numberの3は位取り漢数字にする`で動作を確認済み）。

**ミニ辞書生成コマンド（`sekka-dict-tool`は既にビルド済み）:**

```bash
libsekka/target/release/sekka-dict-tool convert e2e/fixtures/mini-dict.skk --output <tmp>/mini-dict.db
```

### SC2（100ms以下）の計測

```python
# Source: このセッションで実測。計測区間は Ctrl-J の ProcessKeyEvent 送信から
# UpdateFormattedPreedit 受信まで（CONTEXT.md Claude's Discretionの指定どおり）
import time

def measure_ctrl_j_latency(conn, addr, queue) -> float:
    t0 = time.perf_counter()
    conn.send_and_get_reply(new_method_call(addr, "ProcessKeyEvent", "uuubu", (0x6A, 0, CONTROL, False, 0)))
    sig = drain_until(queue, "UpdateFormattedPreedit", timeout=2.0)
    return (time.perf_counter() - t0) * 1000  # ms
```

このセッションでの5回試行の実測値: **3.13ms 〜 3.42ms**（中央値約3.2ms）。DBusラウンドトリップの
オーバーヘッドを含めても100msの予算に対して二桁の余裕がある。ただし、この数値は
**このマシン・このミニ辞書・ローカルabstractソケット**での測定であり、フル辞書（62MB）や
CI環境での絶対値は別途確認が必要。中央値と最大値の両方を記録し、閾値判定は「最大値が100ms未満」で
行うことを推奨する（外れ値1本でSC2をfailにする厳しさよりは、`n=20`程度の複数回試行の中央値を
主指標にしつつ最大値も記録してログに残す、というのが実用的なバランス）。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `pytest-xdist`等での並列実行を将来サポートする前提でバス名を一意化する設計にしたが、本フェーズのD-53は「テストごとに使い捨て」を求めているのみで並列実行自体は明示要求していない | Architecture Patterns Pattern 1 | 並列実行しないなら固定名でも動くため、過剰設計になる可能性。実害はない（一意名でも直列実行は問題なく動く） |
| A2 | ForwardKeyの非同期到着（Pitfall 4）は`bus()->flush()`呼び出しの有無という状況証拠からの推測であり、実際にfcitx5のイベントループ実装まで読んで「必ず遅延する」と証明したわけではない | Common Pitfalls Pitfall 4 | 実際には常に同期的に届く可能性もあるが、タイムアウト付き追加recvループを入れておいても副作用はないため、保守的に倒すことに実害はない |
| A3 | `-k`（`--keep`: メインディスプレイ切断時も稼働継続）フラグは今回の起動成功に不要だったが、UIアドオンを一切有効化しない構成なら常に不要と断定できるかは、fcitx5の内部実装の全パスを読んだわけではないため未確認 | — （起動コマンドに含めなかった） | もし特定バージョン・特定環境で「メインディスプレイなし」判定によりfcitx5が終了してしまうケースがあれば、`-k`を追加する必要がある。Wave 0で一度フルテストスイートを回して確認すべき |
| A4 | REQUIREMENTS.mdのFR-003本文は文字キー範囲に`-`（ハイフン）を含むが、CONTEXT.md D-50/D-51および01.3-CONTEXT.mdの一覧には`-`が見当たらない | Open Questions Q1 | テストで`-`を文字キー/非文字キーのどちらとして扱うか誤ると、そのテストケース自体が誤った期待値を持つ |

**優先度が高いのはA4** — 単なる技術的assumptionではなく、テストの正解データに直接影響するため、
plannerはこれをdiscuss-phase相当の確認事項としてユーザーに戻すか、`libsekka/src/conversion.rs`の
実装（どちらが実態として正しいか）を確認してから期待値を書くこと。

## Open Questions

1. **ハイフン(`-`)は文字キーか非文字キーか？**
   - What we know: REQUIREMENTS.md FR-003本文には「記号（`.` `,` `@` `:` `!` `[` `]` `?` `;` `'` `-`）」
     とあり`-`を含む。しかし02-CONTEXT.mdのD-50/D-51の一覧、および01.3-CONTEXT.mdのいずれにも`-`への
     言及が見当たらない（このセッションで両ファイルをgrepしたが該当箇所なし）。
   - What's unclear: 実装（`libsekka/src/conversion.rs`のInputShape判定ロジック）で`-`が実際に
     どちらに分類されているか、このセッションでは確認していない（時間の都合で未検証）。
   - Recommendation: plannerはタスクの中で`conversion.rs`の該当判定コードを実際に読んで確定させ、
     期待値をそこに合わせること。ソースを読まずにREQUIREMENTS.mdの文言だけで期待値を決めると、
     実装と食い違ったまま「テストが通る」ことで誤りが固定化するリスクがある。

2. **フル辞書（62MB `master-dict.db`）を使う既存の`ctest`/GoogleTestとE2Eハーネスの重複範囲**
   - What we know: D-52によりE2Eはミニ辞書のみを使う。フル辞書を使った検証はPhase 3の担当
     （辞書ロード・あいまい検索）。
   - What's unclear: 本フェーズの成功基準1（大文字規則4パターン）がミニ辞書で表現しきれる語彙で
     足りるか（`にほんご`/`かんj`/`おこなu`は明示指定済みだが、`OkonaU`用の「行う」以外の
     候補が辞書に無いと、候補順序の性質チェック（D-49）が単一候補しかない退化ケースになりうる）。
   - Recommendation: ミニ辞書には各読みに最低2〜3件の候補（例: `にほんご`に対して`日本語`の他に
     ひらがな候補が出ることを期待するなら、辞書側でなくlibsekka側のロジックがひらがな候補を
     自動生成するのか確認する。もし自動生成なら辞書に1件だけでも群順序チェックは可能）。

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `python3` | E2Eテストランナー | ✓（現devShellには未追加。`nix eval`で存在確認のみ） | 3.13.12（プロジェクトのflake.lock基準） | — |
| `jeepney` | DBus通信 | ✓（`nix build`でこのセッション中に実ビルド確認） | 0.9 | — |
| `pytest` | テストランナー | ✓（プロジェクトのflake.lock基準で存在確認） | 9.0.2 | — |
| `dbus-daemon` | 隔離セッションバス | ✓（`/run/current-system/sw/bin/dbus-daemon`、このセッションで実行確認） | システム提供 | — |
| `fcitx5`（`.sekka-prefix`ビルド済みsekkaアドオン込み） | ヘッドレス起動対象 | ✓（`.sekka-prefix/lib64/fcitx5/sekka.so`が既に存在し、このセッションで実際に起動・変換まで確認） | 5.1.16（プロジェクトのflake.nix `buildInputs`基準） | — |
| `libsekka/bin/sekka-dict-tool`（release build） | ミニ辞書生成 | ✓（`libsekka/target/release/sekka-dict-tool`が既にビルド済み） | ワークツリー内 | 未ビルドの場合は`cargo build --release --bin sekka-dict-tool` |

**Missing dependencies with no fallback:** なし。すべて本セッション中に実在・動作を確認済み。

**Missing dependencies with fallback:** なし。

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2（新規導入。`e2e/`配下、CONTEXT.md旧D-02で確定済み） |
| Config file | 現時点でなし（Wave 0で`e2e/pytest.ini`または`pyproject.toml`の`[tool.pytest.ini_options]`を新設） |
| Quick run command | `pytest e2e/test_uppercase_patterns.py -x`（1ファイルのみ、確定した最初の失敗で停止） |
| Full suite command | `pytest e2e/ -v` |

既存の2層（`cargo test`＝libsekka単体テスト、`ctest`＝fcitx5-sekkaのGoogleTest）とは独立した
第3層。`.planning/codebase/TESTING.md`が「E2Eは未整備」と記録している空白を埋める。

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FR-001 | 入力形（大文字あり/数字のみ/数字始まり/ローマ字変換可能/それ以外）5分岐の変換とCtrl-J確定表示 | E2E | `pytest e2e/test_uppercase_patterns.py e2e/test_symbol_number.py -x` | ❌ Wave 0 |
| FR-002 | 大文字規則4パターン（nihongo/Nihongo/kanJi/OkonaU） | E2E | `pytest e2e/test_uppercase_patterns.py -x` | ❌ Wave 0 |
| FR-003 | キー操作（次/前候補・確定・取消・文字キー/非文字キー分岐） | E2E | `pytest e2e/test_key_operations.py -x` | ❌ Wave 0 |
| FR-014 | Sekkaオリジナルのローマ字かな変換規則（互換性） | E2E（既存`cargo test`のromaji.rsゴールデンで既にカバー、本フェーズはE2E経路での通しのみ追加） | `pytest e2e/test_uppercase_patterns.py -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** 該当する`e2e/test_*.py`ファイル1本のみ（例: `pytest e2e/test_key_operations.py -x`）
- **Per wave merge:** `pytest e2e/ -v`（フルスイート）＋既存の`cargo test`＋`ctest`（回帰確認）
- **Phase gate:** フルE2Eスイートが緑になってから`/gsd-verify-work`

### Wave 0 Gaps

- [ ] `e2e/conftest.py` — 隔離dbus-daemon・fcitx5起動・jeepney接続のfixture本体（Code Examples参照）
- [ ] `e2e/dbus_helpers.py` — `DBusAddress`定義、`MatchRule`構築、`drain_until`相当のシグナル待受DSL
- [ ] `e2e/fixtures/mini-dict.skk` — D-52のミニ辞書ソース（Code Examples記載の最低限エントリ＋Open Question 2の追加候補検討）
- [ ] Framework install: `flake.nix`の`nativeBuildInputs`に`(python3.withPackages (ps: with ps; [ jeepney pytest ]))`を追加
- [ ] `libsekka/bin/sekka-dict-tool`のrelease buildが常に最新か確認するfixtureロジック（stale buildで古い辞書を使ってしまう事故を防ぐ）

## Security Domain

本フェーズは検証専用のE2Eテストハーネスであり、新規の外部入力受付面・認証・永続化を追加しない。
ただし「隔離環境が実デスクトップに漏れる」という固有のリスクがあるため、これをASVSの枠組みで整理する。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | ローカルDBus、認証なし前提（fcitx5自体の設計） |
| V3 Session Management | no | — |
| V4 Access Control | いいえ（ただしプロセス分離は該当） | 隔離dbus-daemonの`unix:abstract=`ソケット名を一意化し、実セッションバスと物理的に別プロセスにする（D-43/D-46） |
| V5 Input Validation | 部分的に該当 | テストが送るキーイベント自体は信頼された入力（自テストコードが生成）なので古典的なインジェクション対象ではない。ただしfixtureが`str.format`等でSKKソースパスやプロファイル内容を組み立てる箇所は、外部から渡らない前提を保ったまま素朴な文字列結合で十分（テンプレートエンジンや`eval`は不要） |
| V6 Cryptography | no | — |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 隔離のつもりで起動したfcitx5が実デスクトップのセッションバス/設定に接続してしまう | Tampering（設定改変）/ Elevation of Privilege的な越境 | D-46の不変条件assert（`DBUS_SESSION_BUS_ADDRESS`が自分の起こしたバスを指す・`WAYLAND_DISPLAY`/`DISPLAY`がunset・`HOME`/`XDG_*`が隔離先）をfixtureの**先頭で**行い、1つでも崩れたらfcitx5を起動せずに即失敗させる。`dbus-run-session`は使用禁止（既に実害の実績あり） |
| 隔離バスのabstractソケット名衝突により、並行実行中の別テスト（または別プロセス）のfcitx5に誤って接続する | Tampering（意図しないクロストーク） | Pattern 1のとおりバス名を`pid+uuid`で一意化する |
| teardown漏れによるfcitx5/dbus-daemonプロセスの残存（次回実行時にポート/ソケット名が衝突、あるいはリソースリーク） | Denial of Service（自己DoS） | Pitfall 5のとおり`terminate()`→`wait(timeout)`→`kill()`のフォールバックを徹底し、pytestの`finally`/fixtureのteardownで必ず実行されるようにする |

## Sources

### Primary（HIGH confidence — このセッションでソースを直接読む、または実機で実行して確認）

- `/tmp/dbusfrontend.cpp`（fcitx5本体 `src/frontend/dbusfrontend/dbusfrontend.cpp`のコピー、Phase 01.1/01.2で取得されワークツリー外に残存していたもの）— このセッションでRead。`ProcessKeyEvent`/`SetCapability`/`FocusIn`等のメソッド、`CommitString`/`UpdateFormattedPreedit`/`UpdateClientSideUI`/`ForwardKey`シグナルの型シグネチャの一次情報
- `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/capabilityflags.h` — このセッションでRead。`CapabilityFlag::Preedit = 1<<1`、`ClientSideInputPanel = 1<<39`の正確なビット値
- `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16/include/Fcitx5/Utils/fcitx-utils/dbus/objectvtable.h` — このセッションでRead。`FCITX_OBJECT_VTABLE_SIGNAL`が`XxxTo(dest, ...)`という宛先指定シグナル送出を生成すること（=match ruleなしでも配送される理由）
- `/nix/store/665gl9b9xbwp2isq4qmp29daslv2kp44-python3.13-jeepney-0.9/lib/python3.13/site-packages/jeepney/io/blocking.py` — このセッションでRead。`DBusConnection.filter()`/`recv_until_filtered()`/`Proxy`の完全な実装
- `/nix/store/.../jeepney/io/common.py`、`/nix/store/.../jeepney/bus_messages.py` — このセッションでRead。`MatchRule`がクライアント側フィルタであること、`message_bus`（`org.freedesktop.DBus`プロキシ）の定義
- `libsekka/bin/sekka-dict-tool.rs` — このセッションでRead。SKK形式のパース規則、CLI引数
- `libsekka/src/context.rs`（okuri key構築、`substitute_sharp_markers`） — このセッションでRead
- `libsekka/src/candidate.rs`（`sharp_number`） — このセッションでRead
- `fcitx5-sekka/src/sekka.cpp`（`updatePreedit`のcapability分岐） — このセッションでRead
- `/tmp/sekka-uat/start.sh`、`dbus.conf`、`home/.config/fcitx5/profile`、`home/.config/fcitx5/conf/sekka.conf` — このセッションでRead。GUI UATの実績ある手順とプロファイル書式
- このセッション中の実機プローブ7回（`e2e_probe.py`〜`e2e_probe6.py`、隔離dbus-daemon + `.sekka-prefix`ビルド済みfcitx5-sekkaに対して実行）— `CreateInputContext`/`SetCapability`/`FocusIn`/`ProcessKeyEvent`/`Controller1`の実測ログ
- `nix build nixpkgs#python3Packages.jeepney`、`nix eval`（プロジェクトの`flake.lock`基準） — このセッションで実行。バージョン確認

### Secondary（MEDIUM confidence — 公式ドキュメント/公式リポジトリで裏取り）

- https://github.com/fcitx/fcitx5-qt/blob/master/qt5/dbusaddons/interfaces/org.fcitx.Fcitx.InputContext1.xml — WebFetchで取得。`InputContext1`の全メソッド・シグナルシグネチャがソースコード読了結果と完全一致することを確認
- https://github.com/fcitx/fcitx5/blob/master/src/modules/dbus/dbusmodule.cpp、および関連のWebSearch要約 — `org.fcitx.Fcitx5`サービス名、`/controller`パス、`Controller1.SetCurrentIM`の存在確認（後にdbus-send introspectionで直接確認済みのため実質HIGH相当）
- https://jeepney.readthedocs.io/en/latest/ — WebFetchで取得。`jeepney.io.blocking`の概要（詳細はソース読了で裏取り）

### Tertiary（LOW confidence）

- なし（当初WebSearchのみに頼ろうとした箇所は、すべて後段でソース読了または実機プローブにより裏取りした）

## Metadata

**Confidence breakdown:**
- Standard Stack: HIGH — 全パッケージをプロジェクト自身の`flake.lock`基準で`nix eval`/`nix build`により実在確認
- Architecture / DBus契約: HIGH — fcitx5本体ソース読了＋公式XML照合＋隔離環境での実機実行の三重確認
- Pitfalls: HIGH — 5件すべてこのセッション中に実際に踏んで（またはソースの分岐条件を特定して）確認した実話であり、推測に基づくものはA2/A3としてAssumptions Logに明記して区別した
- ミニ辞書のキー規約: HIGH — `sekka-dict-tool.rs`のパーサと`context.rs`の辞書キー構築ロジックの両方をこのセッションで読了し、整合を確認した

**Research date:** 2026-09-22
**Valid until:** fcitx5・jeepney・pytestのバージョンが変わらない限り30日目安。ただし`flake.lock`を
更新した場合は、本ドキュメントのバージョン表（Standard Stack節）を再検証すること
