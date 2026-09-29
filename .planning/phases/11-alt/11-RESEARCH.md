# Phase 11: Alt 素通しと統合検証 - Research

**Researched:** 2026-09-29
**Domain:** fcitx5 IME アドオン（C++20, fcitx5-sekka）＋ Rust 変換エンジン（C ABI, libsekka）へのキー分岐追加（Alt 修飾の扱い）。加えて、Wayland（input-method-v2）/ DBus 両フロントエンドでの修飾キー転送の仕組みの調査と、隔離 fcitx5 E2E・実機 UAT の設計
**Confidence:** HIGH（fcitx5-sekka/libsekka の該当コードと、`/tmp/fcitx5-repo` の fcitx5 コア該当ファイルは全てこのセッションで直接読んだ。行番号付き引用は `[VERIFIED: path:lines]`。インストール済み 5.1.16/5.1.19 との差分は `git diff <tag> HEAD` で直接確認した（下記 D-184 節で詳述、`[VERIFIED: /tmp/fcitx5-repo git diff]`だが「nixpkgs のビルドがタグから無改変」という一段の仮定が乗る旨を明記する）。11-CONTEXT.md の決定はそのまま採用した箇所を `[CITED: ...]` とする）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions（D-184〜D-189、`.planning/phases/11-alt/11-CONTEXT.md` より逐語コピー）

#### 前提（fcitx5 の実装と既定値から導かれる制約。我々の選択ではない）
- **D-184 [informational]（Alt を外す手段は、テキストとしての確定だけ）:** fcitx5 の Wayland（input-method-v2）フロントエンドでは、`forwardKey` は仮想キーボードのキーとして送られ、修飾キーの状態は物理的に押されているものがそのまま付く（`/tmp/fcitx5-repo/src/frontend/waylandim/waylandimserverv2.cpp:630-651`、`sendKeyToVK`）。`PreferKeyEvent` は **fcitx5 の既定値**で `true` なので（`waylandim.h:37-40`）、Alt を外したキーを `forwardKey` しても、Alt を押している間は Alt+d としてアプリに届く。したがって Alt を外す手段は `commitString` で文字として確定することだけになる。文字にできないキー（Enter・Esc・BS・Tab・矢印）からは Alt を外せない。fcitx5 自身も `\n \b \r \t \033 \x7f` はテキストにしない（`waylandimserverbase.cpp:35-48`）。
  - 研究担当は、インストール済みの fcitx5（5.1.16 / 5.1.19）でもこの動作が同じか、DBus フロントエンド（GTK/Qt の im-module）では `commitString` がどう届くかを確かめること。

#### Alt＋印字キー（ALT-01 / ALT-02）
- **D-185（Alt＋印字キーは、Alt を外した文字をテキストとして確定する）:** 対象は、Alt 以外に Shift しか付いていない印字キー。preedit の状態ごとの動作は次のとおり。

  | 状態 | 打鍵 | 今の動作 | 新しい動作 |
  |---|---|---|---|
  | 空 | `Alt+d` | 未消費で、アプリに Meta-d が届く（端末なら `ESC d`） | `d` を確定 |
  | ローマ字入力中 `Kanj` | `Alt+d` | `Kanj` を確定して Meta-d を転送 | `Kanjd` を1回で確定（D-03 どおりローマ字のまま） |
  | 確定表示中（漢字） | `Alt+d` | 漢字を確定・学習して Meta-d を転送 | `漢字d` を1回で確定（D-12 の学習はそのまま） |
  | 候補ウインドウ中 | `Alt+d` | 選んでいる候補で決めて Meta-d を転送 | `候補d` を1回で確定 |
  | 登録中 | `Alt+d` | 何もしない | 何もしない（D-177 のまま） |

  - 前の文字列と同じ確定にまとめるのは D-158 と同じ形。確定文字列と転送キーの競合（D-155）が起きない。
  - 空のときも消費して確定する（D-158 の「空なら未消費で素通し」とは違う）。未消費にすると、アプリに Alt 付きのまま届いてしまうため。
  - 候補ウインドウ中の D-09 の表のキー（`Alt+Space`・`Alt+n` など）も、Alt 付きなので表には当たらず、上の「候補ウインドウ中」の行に従う（今の `handle_selecting_key` が Alt 付きを「その他のキー」として扱うのと同じ）。
  - — **Reversibility:** reversible — libsekka の分岐と、C++ 側の確定経路に閉じている。公開 C ABI の意味を変える場合でも、戻り値の範囲の中で済む見込み。

- **D-186（Alt+Shift＋キーは、Shift を効かせた文字にする。S1）:** `Alt+Shift+d` → `D`、`Alt+Shift+;` → `:`。keysym がすでに Shift を効かせた値（`D`、`colon`）で届くので、それを文字にする。Vim の `D` `G` `A` `:` を使うための前提。
  - 採らなかった案: S2（Shift も外して `d`）、S3（今までどおり Alt 付きで届ける）。

#### Alt＋文字でないキーと、修飾キーの重なり（ALT-03）
- **D-187（Alt＋文字でないキーは今までどおり。N1）:** Enter・Esc・BS・Tab・矢印・F キーなどに Alt が付いていたら、D-162 のまま扱う。preedit があれば確定してから Alt 付きのまま転送し、空なら未消費でアプリがそのまま受け取る。
  - 代償（承知済み）: Vim で `:wq` を打ったあと Alt を押したまま Enter を押すと、Alacritty は `ESC CR` を送るので、コマンドが取り消される。Enter の前に Alt を離す必要がある。
  - 採らなかった案: N2（消費して捨てる）、N3（`\r` などの制御文字をテキストとして確定する。アプリによって結果が違い、fcitx5 自身も避けている形）。
- **D-188（Ctrl+Alt・Super+Alt は今までどおり）:** Alt に Ctrl か Super が重なっていたら、D-185 の対象にしない。D-03/D-162 のまま、確定してから Alt 付きのまま転送するか、空なら未消費にする。D-184 により、Alt だけを外して Ctrl+d として届けることはできない。

#### 検証（TEST-04 / TEST-05）
- **D-189（TEST-05 の目視確認の項目）:** ROADMAP の2点に4点を足して、合わせて6点を確認する。
  1. Alacritty 上の Vim で `Alt+d` `Alt+d` → `dd`（ROADMAP の項目）
  2. Alacritty 上の Vim で `Alt+3` `Alt+d` `Alt+d` → `3dd`
  3. Alacritty 上の Vim で `Alt+Shift+;` `Alt+w` `Enter`（Alt を離して）→ `:w`
  4. Alacritty 上の Vim で `Alt+j` を押しっぱなしにする → キーリピートで `j` が続く
  5. 確定表示中の `Alt+d` → `漢字d`（Alacritty と gedit の両方）
  6. gedit で単語を登録し、登録した語をもう一度変換する（ROADMAP の項目）
  - 隔離 fcitx5 の実機接続の手順は、既存の UAT（`09-D156-UAT.md`・`10-D170-UAT.md`）と同じ。実 fcitx5 の停止と再開、アプリを隔離 fcitx5 の起動後に立ち上げること、`/proc/*/exe` による判定。

### Claude's Discretion（逐語コピー）

- **「印字キー」の範囲:** D-158 と同じ ASCII 0x20–0x7E に限るか、`Key::keySymToUnicode` で文字になる keysym（Latin-1 や、JIS 配列の `¥` など）まで広げるか。推奨は D-158 と揃えること。
- **C ABI の形:** 今の `sekka_context_process_key_event` と `committed_output` の経路の中で、Alt を外した文字を確定するか。それとも C++ 側で Alt を判定して、専用の関数を呼ぶか。トリガーキーの判定（`sekka.cpp:131-138`）と同じ層に置くかどうかも含む。空のときに確定するため、`commit_with_trailing_char`（空なら false）とは別の経路が要る。
- **キーを離したときのイベントの扱い:** 消費した Alt+d を離したイベントがアプリへどう届くか。研究で確かめ、問題があれば直す。
- **E2E の置き場所と分け方:** 既存の `e2e/test_printable_key_commit.py`・`e2e/test_key_operations.py` に足すか、`e2e/test_alt_passthrough.py` を新しく作るか。単語登録の E2E を Phase 10 のものからどこまで広げるか。

### Folded Todos
- **Pass through Alt-modified keys as plain keys for Vim**（`.planning/todos/pending/2026-09-27-pass-through-alt-modified-keys-as-plain-keys-for-vim.md`）: このフェーズそのもの。todo に挙がっていた論点は、次のように決着した。
  - Meta 用途との衝突: 設定トグルは作らず、代償を承知で常に有効（PROJECT.md）。
  - バッファ中の扱い: D-185。
  - Shift との組み合わせ: D-186。
  - 実装箇所: Claude の裁量。D-184 の制約の範囲で決める。

### Deferred Ideas（OUT OF SCOPE、逐語コピー）

- Alt＋文字でないキーから Alt を外すこと（D-184 により、fcitx5 の IME の API ではできない）。必要になれば、`PreferKeyEvent` や仮想キーボードの修飾キーを扱う別の手段を調べる。
- 採らなかった案（記録として）: Alt 素通しの設定トグル（Out of Scope）、N2・N3（D-187）、S2・S3（D-186）。
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ALT-01 | Alt+印字キーが Alt を外した素のキーとしてアプリへ届く。設定項目なし | D-185。Architecture Patterns の Pattern 1（`dispatch_input` への新分岐と `commit_alt_passthrough_char`）。既存 C ABI（`sekka_context_process_key_event`/`poll_output`/`take_forward_key`）を無改修で再利用できることを capi.rs 実測で確認済み |
| ALT-02 | preedit にローマ字や候補が残っているときに Alt+キーで確定してから Alt を外したキーを送る（未確定入力を失わない） | D-185 の状態別表。`commit_raw_romaji()`（既存、D-12 flush を内包）を土台にした `commit_alt_passthrough_char` の設計（Pattern 1）。候補ウインドウ中は `route_key` の既存「other key」フォールバック（`ctx.confirm()` → `dispatch_input`）がそのまま Alt 分岐に落ちることを確認済み（Pattern 2） |
| ALT-03 | Alt+Shift・Alt+非印字キーの扱いが決まっていて、そのとおりに動く | D-186（Shift は keysym に織り込み済みなので追加コードなしで満たされる、Pattern 1 内で説明）。D-187/D-188（`other`/`ctrl` 判定は既存の「anything else」分岐がそのまま担当、変更不要。Pitfall 1 で明示） |
| TEST-04 | 両機能の主要な流れが隔離 fcitx5 の E2E で固定され、3層テストゲートが全通過する | Validation Architecture 節。新規 `e2e/test_alt_passthrough.py`（Pattern 4）＋ 既存 `libsekka/src/capi.rs` の単体テスト改修（Pitfall 2）＋ 既存 Phase 10 登録 E2E の無改修維持（Pitfall 3） |
| TEST-05 | 実デスクトップ（Hyprland/Wayland）で目視確認する | D-189 の6項目。Validation Architecture 節の Wave 0 Gaps / 手順は既存 `09-D156-UAT.md`・`10-D170-UAT.md` の `uat/{start,app,stop}.sh` パターンを踏襲（Pattern 5） |
</phase_requirements>

## Summary

このフェーズの核心は、fcitx5 の Wayland／DBus 双方のフロントエンドを実ファイルで確認し、「Alt を外す唯一の方法はテキストとしての確定である」という D-184 の前提を確定的な証拠（このセッションでの `/tmp/fcitx5-repo` 読了と、インストール済み 5.1.16/5.1.19 タグとの `git diff`）で裏づけたうえで、libsekka の既存キー分岐（`dispatch_input`）に1つの新しい分岐を足すだけで ALT-01〜03 が実現できることを示す点にある。**C++ 側（`fcitx5-sekka/src/sekka.cpp`・`sekka.h`）は一切変更不要**であり、Phase 10 が必要とした新規 C ABI（`sekka_context_is_registering` 等）とは対照的に、Phase 11 は既存の `sekka_context_process_key_event` → `committed_output`（`poll_output` 経由）→ `take_forward_key` の3点セットだけで完結する。これは D-185 の Reversibility 注記（「公開 C ABI の意味を変える場合でも、戻り値の範囲の中で済む見込み」）を上回る結果で、実際には C ABI のシグネチャも戻り値の意味も一切変わらない。

具体的な変更点は、`libsekka/src/capi.rs::dispatch_input`（`[VERIFIED: libsekka/src/capi.rs:277-341]`）に、既存の D-158 印字キー分岐（`!ctrl && !other && is_printable_ascii(keysym)`）の直後・「anything else」分岐（D-03/D-162、Ctrl/Alt/Super を全部まとめて forward する分岐）より前に、「Alt だけが立っていて Ctrl・Super は立っていない」場合の新分岐を1つ挿入することである。この分岐は、D-158 の `commit_with_trailing_char`（何も確定するものが無ければ `false` を返し未消費になる）ではなく、新設する `commit_alt_passthrough_char`（何も無くても常に `ch` 1文字を確定し `true` を返す）を呼ぶ。この差が D-185 の表の「空」行（新しい動作: `d` を確定）を実現する部分であり、CONTEXT.md の Claude's Discretion「`commit_with_trailing_char`（空なら false）とは別の経路が要る」に対する具体的な答えになる。

もう一つの重要な発見は、**`would_forward_outside_registration`（`capi.rs:391-407`）と `handle_registration_key`（`capi.rs:451-502`）は一切変更してはならない**ことである。この2関数はすでに「Alt か Super が立っていれば無条件に `true`（＝登録中は消費して何もしない）」という判定を持っており、これは D-177 が要求する「登録中は Alt 素通ししない」と完全に一致する。実際、Phase 10 の E2E（`e2e/test_word_registration.py:929-984` の `test_登録中にアプリへ送られるはずのキーは何もしない`）はすでに `(KEYSYM["a"], 1 << 3)  # Alt-a` を打鍵列に含み、登録中の Alt+a が無視されることを固定している。新しい Alt 分岐を `dispatch_input` だけに閉じ込めることで、この既存テストは無改修のまま通り続ける。逆に、もし Alt 分岐を `route_key` や `would_forward_outside_registration` 自体に埋め込むと、登録中にも Alt 分岐が働いてしまい、この既存テストを壊す（Pitfall 1 で詳述）。

キーを離したイベントの扱い（Claude's Discretion）については、fcitx5 コアのソースを読み、`SekkaState::keyEvent`（`sekka.cpp:79-82`）がリリースイベントを常に「未消費」のまま返している（`event.filterAndAccept()` を呼ばない）ことと、Wayland フロントエンド側に「未消費のイベントは仮想キーボードへ自動転送する」という汎用ロジック（`waylandimserverv2.cpp:539-543`）が存在することを確認した。この組み合わせにより、Alt+d の press を Sekka がテキスト確定で消費しても、その後の release は常にフロントエンドが仮想キーボードへ転送する——これは Phase 11 で新しく生じる挙動ではなく、D-158（Phase 9）以降、記号キーの確定のたびにすでに起きている挙動である。したがって「対になる press が無い release がアプリに届く」現象は Alt 固有の新規リスクではなく、既存の未修正・未報告の性質であり、Phase 11 で新たに直す必要はないと判断した（Common Pitfalls / Open Questions で詳述、経験的な最終確認は TEST-05 に委ねる）。

**Primary recommendation:** `libsekka/src/capi.rs::dispatch_input` 1関数に、Alt 単独（Ctrl・Super 不在）かつ印字キー（`is_printable_ascii`、D-158 と同じ 0x20–0x7E）の場合だけを拾う新分岐を追加し、新設する `SekkaContext::commit_alt_passthrough_char`（`commit_with_trailing_char` の「空なら false」を「空でも常に true」に変えた姉妹メソッド）を呼ぶ。C++ 側（`sekka.cpp`/`sekka.h`）・`would_forward_outside_registration`・`handle_registration_key`・`handle_selecting_key` は無改修。既存テスト `a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards`（`capi.rs:1822-1857`）は Alt ケースの期待値が変わるため分割・改修が必要（Pitfall 2）。E2E は新規ファイル `e2e/test_alt_passthrough.py` を追加し（Pattern 4）、Phase 10 の登録 E2E は無改修のまま両方が3層ゲートを通ることを確認する。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Alt+印字キーの判定・確定（D-185/D-186） | libsekka（Rust, `capi.rs::dispatch_input`） | — | 既存の D-158/D-162 の分岐点にコードを足すだけで済む。C++側は「確定するか転送するか」の2値判断を一切持たない既存設計をそのまま継続 |
| Alt+非印字キー・Ctrl+Alt・Super+Alt の据え置き（D-187/D-188） | libsekka（Rust, `capi.rs::dispatch_input`「anything else」分岐） | — | 変更不要。既存分岐がすでに正しい |
| 登録中の Alt の無視（D-177、Phase 10 からの継続） | libsekka（Rust, `capi.rs::would_forward_outside_registration`） | — | 変更禁止。既に正しく、既存 E2E が固定済み |
| キーの物理的な修飾状態の維持・転送（forwardKey / VK送出） | フロントエンド層（fcitx5コア, `waylandimserverv2.cpp`。fcitx5-sekka は無関与） | — | Sekka はここに手を出せない（D-184 の核心）。C++/Rust どちらの層でも変更不可能な既存の fcitx5 コアの仕様 |
| release イベントの自動転送（対になる press が無い場合を含む） | フロントエンド層（fcitx5コア） | fcitx5-sekka（`event.isRelease()` の早期 return、既存・無改修） | Sekka 側は press だけを見る設計を Phase 1 から継続。release の転送可否は fcitx5 コアの汎用ロジックが担う |
| 隔離 fcitx5 E2E（DBus）でのAlt送出・観測 | テスト層（`e2e/`） | — | 新規ファイルで、既存の `process_key`/`drain_all` ヘルパーを再利用 |
| 実機 UAT（Wayland/Hyprland、classicui描画・実際のアプリ挙動） | テスト層（`uat/` シェルスクリプト、手動） | — | 隔離 DBus E2E では見えない、仮想キーボード経由の実際のキー配送とアプリ側の反応はここでしか確認できない |

## Standard Stack

新しいコア技術・新規ライブラリは不要（Phase 10 の `STACK.md`/`10-RESEARCH.md` の結論を継承。このセッションでバージョンを再確認済み）。

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Rust 2021 (libsekka) | `version = "0.3.0"`, `edition = "2021"` [VERIFIED: libsekka/Cargo.toml:2-4] | Alt+印字キーの判定・確定ロジック | 既存の `dispatch_input`/`commit_with_trailing_char` の隣に1メソッド・1分岐を足すだけで完結する |
| fcitx5 core (`fcitx-utils`/`fcitx`) | `>= 5.1.13`（既存下限） [VERIFIED: fcitx5-sekka/CMakeLists.txt:17] | `Key`/`KeyStates`（Ctrl/Alt/Super の判定）。C++ 側は無改修だが、下限バージョンの `Key::states()`/`KeyState::Alt` API に依存する既存コードをそのまま使う | 新しい API は不要。既存の `sekka.cpp:95-104` のビット変換がそのまま Alt を C ABI へ渡している |

### Supporting
新規の Supporting ライブラリは無い。cbindgen/cargo-c 等の既存ツールチェーンも、C ABI のシグネチャが変わらないため使う機会が無い見込み（Pattern 1 参照）。

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `dispatch_input` 内の分岐（libsekka側で完結） | C++ 側で Alt を判定し、専用の新規 C ABI 関数（例: `sekka_context_process_alt_key`）を呼ぶ | 新しい公開関数・`sekka.h` の宣言追加・`cbindgen`/手書きヘッダ同期のコストが発生する。判定材料（preedit の状態・staged candidate の有無）は全て libsekka 側にしか無いため、C++ 側で判定しようとすると getter を複数追加する必要が出て、かえって複雑になる。Phase 10 の Pattern 2（Ctrl-R の判定を capi.rs 側に集約した理由）と同じ理由で、libsekka 側への集約を推奨する |
| `forwardKey` で Alt を外そうとする案 | `PreferKeyEvent` を `false` に設定変更する、または独自に仮想キーボードの修飾ビットを操作する | D-184 により実現不可能（`PreferKeyEvent=false` でも `mayCommitAsText` は printable かつ**無修飾**のときしか使われず、Alt 付きには適用されない。加えて `PreferKeyEvent` はユーザーの `waylandim` アドオン設定であり、Sekka から変更できない・変更すべきでない）。Deferred Ideas に記載のとおり範囲外 |

**Installation:**
```bash
# 新規パッケージは無い。既存のビルドコマンドのまま。
export SEKKA_PREFIX="$(git rev-parse --show-toplevel)/.sekka-prefix"
export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
(cd libsekka && cargo build && cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib)
cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"
cmake --build fcitx5-sekka/build && cmake --install fcitx5-sekka/build
```
（`.planning/config.json` の `workflow.build_command` と同一 [VERIFIED: .planning/config.json:4]）

## Package Legitimacy Audit

**このフェーズは外部パッケージを一切インストールしない。** libsekka/fcitx5-sekka双方とも既存の依存関係のみで実装できる（Standard Stack節参照）。Package Legitimacy Gate の対象外につき、監査テーブルは省略する。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
物理キーボード（Alt を押したまま d を押す）
        │
        ▼
┌─────────────── Hyprland（Wayland compositor） ───────────────┐
│ input-method-v2 プロトコルで全キーイベントを fcitx5 へ渡す       │
└───────────────────────────┬───────────────────────────────────┘
                             ▼
┌────────── fcitx5コア: WaylandIMInputContextV2::keyCallback ──────────┐
│ KeyEvent 生成（keysym, modifiers, isRelease）                        │
│   press: ic->keyEvent(event) を呼ぶ → fcitx5-sekka::keyEvent() へ    │
│   release: 同じく ic->keyEvent(event) を呼ぶが、Sekka は常に未消費で  │
│            返す（sekka.cpp:79-82, event.isRelease() で早期return）   │
│                                                                        │
│ if (!ic->keyEvent(event)) {                       ← [VERIFIED         │
│     sendKeyToVK(time, event.rawKey(), ...state...)   waylandimserverv2│
│ }                                                     .cpp:539-543]   │
│   press が「未消費」で返った場合と、release は常に、ここを通って      │
│   仮想キーボード（vk_）へ生の物理キーが転送される（D-184の核心：      │
│   ここでは修飾キーの状態は物理状態そのまま。Sekkaが操作できない）      │
└───────────────────────────┬───────────────────────────────────────────┘
                             │ press が「消費された」場合はここへは来ない
                             ▼（Sekkaが消費した場合のみ進む経路）
┌────────────── fcitx5-sekka (C++20) SekkaState::keyEvent ─────────────┐
│ event.isRelease() → return（何もしない、無改修）                     │
│ Ctrl/Alt/Super をビットへ変換 [VERIFIED: sekka.cpp:95-104]            │
│   Ctrl=0x4  Alt=0x8  Super=0x40（Shiftは渡さずkeysym側に反映済み）    │
│ トリガーキー判定 → 非トリガーは sekka_context_process_key_event へ    │
│                                                                        │
│ consumed の場合:                                                      │
│   checkAndCommit()  → poll_output() があれば commitString()           │
│   updatePreedit()   → 残りの preedit/panel を再描画                   │
│   take_forward_key() が真のときだけ ic_.forwardKey(rawKey, false)     │
│     ← Phase 11 の新分岐は forward_key を立てないので、ここは常に false │
└───────────────────────────┬────────────────────────────────────────────┘
                             │ C ABI（sekka.h、無改修。既存の3関数のみ再利用）
┌───────────────────────── libsekka (Rust) ─────────────────────────────┐
│ sekka_context_process_key_event()                                     │
│   is_registering() == true → handle_registration_key()（無改修）      │
│     Alt/Super は would_forward_outside_registration が                │
│     無条件 true を返すため、登録中は何も起きない（D-177、継続）        │
│   state()==Selecting → handle_selecting_key()（無改修。Alt/Superは     │
│     other=true で即 false を返し、下のroute_keyのフォールバックへ）    │
│   → route_key() → dispatch_input()                                    │
│                                                                        │
│ dispatch_input()  ← Phase 11 の変更はここ1関数のみ                    │
│   D-160: BackSpace（無改修）                                          │
│   flush_last_commit()（D-12、無改修）                                 │
│   is_romaji_char（無改修）                                             │
│   D-158: !ctrl && !other && is_printable_ascii → commit_with_trailing_char│
│   ★NEW★ alt_only(=Alt有りCtrl/Super無し) && is_printable_ascii(keysym)│
│         → commit_alt_passthrough_char(ch)  ※常にtrueを返す新設メソッド │
│           （D-185/D-186。Shiftはkeysymにすでに反映済みなので無追加）   │
│   anything else（D-03/D-162, Ctrl+Alt・Super+Alt・非印字Altを含む）    │
│         → commit_raw_romaji() + forward_key=true（無改修、D-187/D-188）│
└──────────────────────────────────────────────────────────────────────┘
```

### Recommended Project Structure

新規ファイルは E2E のみ。libsekka は既存ファイルへの追記のみで、C++ 側は無改修。

```
libsekka/src/
├── capi.rs             # dispatch_input に新分岐を1つ追加（alt_only && is_printable_ascii）
│                       # 既存テスト a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards
│                       # をAlt/Ctrl+Alt/Super+Altケースへ分割・改修（Pitfall 2）
└── context.rs          # commit_with_trailing_char の隣に commit_alt_passthrough_char を新設

fcitx5-sekka/src/        # 無改修（sekka.h・sekka.cpp とも変更なし）

e2e/
└── test_alt_passthrough.py   # 新規（Pattern 4）。ALT-01〜03 の主要フローを固定
```

### Pattern 1: `dispatch_input` への Alt 専用分岐（D-185/D-186 の核）

**What:** 既存の `dispatch_input`（`[VERIFIED: libsekka/src/capi.rs:277-341]`）で、`ctrl`/`other` の判定はすでに次の形で確立している:

```rust
// [VERIFIED: libsekka/src/capi.rs:283-284]
let ctrl = (modifiers & MOD_CTRL) != 0;
let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
```

D-158 の印字キー分岐（`[VERIFIED: libsekka/src/capi.rs:318-324]`）:

```rust
if !ctrl && !other && is_printable_ascii(keysym) {
    return if ctx.commit_with_trailing_char(keysym as u8 as char) {
        1
    } else {
        0
    };
}
```

はすでに `!other`（＝ Alt も Super も無い）を要求しているため、Alt が絡むキーはこの分岐を素通りして「anything else」分岐（`commit_raw_romaji()` + `forward_key = true`、D-03/D-162）に落ちる。ここへ、**新しい判定変数**（`other` とは別に、Alt だけを見て Ctrl・Super の有無を区別する変数）を導入し、D-158 分岐のすぐ後、「anything else」分岐の前に挿入する。

**When to use:** D-185/D-186 の全パターン（空・ローマ字入力中・確定表示中・候補ウインドウ中×Alt+印字キー、Alt+Shift+印字キー）を1箇所で処理する。

**Example:**
```rust
// スケッチ（未実装）。既存の ctrl/other 変数の直後に追加する。
let alt = (modifiers & MOD_ALT) != 0;
let alt_only = alt && !ctrl && (modifiers & MOD_SUPER) == 0;
// ...
// D-158 分岐の直後、D-03/D-162の「anything else」分岐より前:
//
// D-185/D-186 (Phase 11): Alt単独（Ctrl・Superは付かない）の印字キーは、
// Alt を外した文字を常に確定する。preedit が空でも消費して確定する点が
// D-158 (commit_with_trailing_char) との違い（D-158は空なら0を返し未消費）。
// Shift は modifiers に乗らずすでに keysym 側に反映されている
// （sekka.cpp:95-104 の既存コメントのとおり）ので、Alt+Shift+d は
// keysym='D'(0x44) として is_printable_ascii に普通に一致し、追加の
// 分岐は不要（D-186）。
if alt_only && is_printable_ascii(keysym) {
    return if ctx.commit_alt_passthrough_char(keysym as u8 as char) {
        1
    } else {
        0
    };
}
```

新設する `SekkaContext::commit_alt_passthrough_char`（`context.rs` の `commit_with_trailing_char` の隣、`[VERIFIED: libsekka/src/context.rs:465-474]` の直後が自然な位置）:

```rust
// スケッチ（未実装）。commit_with_trailing_char (context.rs:465-474) との
// 唯一の違いは、committed_output が None のときの扱い（D-185「空のときも
// 消費して確定する」）。
pub fn commit_alt_passthrough_char(&mut self, ch: char) -> bool {
    self.commit_raw_romaji(); // D-12 flush を含む。二重flushは既存メソッドと
                               // 同じ理由で無害（committed_outputの有無で判定）
    match &mut self.committed_output {
        Some(text) => text.push(ch),
        None => self.committed_output = Some(ch.to_string()),
    }
    true // 常に消費（D-158と違い、空でも「未消費」を返さない）
}
```

`forward_key` は一切立てない（新分岐は `*forward_key = true` を呼ばない）ので、C++ 側 `sekka_context_take_forward_key` は常に 0 を返し、`ic_.forwardKey(...)` は呼ばれない——Alt が外れた文字だけが `commitString` で届く。

### Pattern 2: 候補ウインドウ中の Alt+印字キーは無改修の `route_key` フォールバックに乗る

**What:** `handle_selecting_key`（`[VERIFIED: libsekka/src/capi.rs:119-124]`）は:

```rust
let ctrl = (modifiers & MOD_CTRL) != 0;
let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
if other {
    return false;
}
```

Alt が付いたキーは無条件に `false`（「その他のキー」）を返す。呼び出し元 `route_key`（`[VERIFIED: libsekka/src/capi.rs:353-373]`）は miss のとき:

```rust
ctx.confirm();
let result = dispatch_input(ctx, forward_key, keysym, modifiers);
```

を実行する。つまり、候補ウインドウ中の `Alt+d` は「候補を確定 → `dispatch_input` へ同じキーを再投入」という既存の経路をそのまま通り、`dispatch_input` 側で `flush_last_commit()` が確定した候補を `committed_output` に積んだ直後に、Pattern 1 の新分岐が `d` を追記する。結果は「候補d」の1回確定（D-185 表の「候補ウインドウ中」行）。**`handle_selecting_key` 自体は無改修でよい。**

**When to use:** ALT-02（preedit/候補が残っている状態での Alt+キー）の候補ウインドウケースを実装する際、`handle_selecting_key` に手を入れたくなる誘惑を避けるために参照する。

### Pattern 3: 登録中は `would_forward_outside_registration` が既に Alt を弾いている（変更禁止）

**What:** `would_forward_outside_registration`（`[VERIFIED: libsekka/src/capi.rs:391-407]`）:

```rust
fn would_forward_outside_registration(active: &SekkaContext, keysym: u32, modifiers: u32) -> bool {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
    if other {
        return true;
    }
    ...
}
```

`other`（Alt か Super）が立っていれば、他の判定より先に無条件で `true`（＝「登録の外なら forward されるはずのキー」）を返す。`handle_registration_key`（`[VERIFIED: libsekka/src/capi.rs:486-491]`）はこの `true` を受けて:

```rust
if would_forward_outside_registration(ctx.active(), keysym, modifiers) {
    ctx.absorb_registration_output();
    return;
}
```

つまり、登録中の Alt+d は `route_key`/`dispatch_input` に一切渡らず、単語欄・内側の状態を変えずに消費だけする。これは D-177（Phase 10 で確定、「Phase 11 への申し送り」として明記）そのものであり、**Phase 11 でこの2関数に手を入れてはならない**。実際、既存 E2E がすでにこれを固定している:

```python
# [VERIFIED: e2e/test_word_registration.py:954-958]
for keysym, state in [
    (0xFF09, 0),  # Tab
    (0xFF53, 0),  # Right
    (KEYSYM["b"], CONTROL),  # Ctrl-B, D-09の表に無い
    (KEYSYM["a"], 1 << 3),  # Alt-a
]:
```

このテストの `(KEYSYM["a"], 1 << 3)` ケースは、Phase 11 実装後も無改修で PASS し続けなければならない。`1 << 3` = `0x8` は `sekka.cpp:100`（`modifiers |= 0x8; // the Alt bit`）と一致する Alt ビット値であり、新規 E2E でもこの値をそのまま使う。

**When to use:** 「Alt 分岐をどこに置くか」を設計するときの境界確認。Pattern 1 のとおり `dispatch_input` 単体に閉じ込める限り、この Pattern 3 の既存ガードは自動的に効き続ける。

### Pattern 4: 新規 E2E ファイル `e2e/test_alt_passthrough.py`（D-158/D-09 系ファイルの慣例を踏襲）

**What:** 既存の E2E は「1決定クラスタ = 1ファイル」の慣例（`test_printable_key_commit.py`＝D-158、`test_key_operations.py`＝D-09、`test_word_registration.py`＝Phase 10 全体）で構成されている。Phase 11 は新しい決定クラスタ（D-184〜D-189）なので、既存ファイルへの追記ではなく新規ファイルを推奨する。既存ファイルは以下のとおりすでに大きい:

```
$ wc -l e2e/test_printable_key_commit.py e2e/test_key_operations.py e2e/test_word_registration.py
     152 e2e/test_printable_key_commit.py
     464 e2e/test_key_operations.py
    1513 e2e/test_word_registration.py
```
[VERIFIED: このセッションで `wc -l` 実行]

再利用できる既存ヘルパー（`dbus_helpers.py`）:

```python
# [VERIFIED: e2e/dbus_helpers.py:86, 119-134]
CONTROL = 1 << 2  # 既存の Ctrl 定数（比較用の前例）
def process_key(conn, addr, keyval, state=0, is_release=False) -> bool: ...
```

`dbus_helpers.py` には Alt 用の共有定数がまだ無い。`e2e/test_word_registration.py:958` のようにファイルローカルでマジックナンバー `1 << 3` を書く前例があるが、Alt 素通しの新ファイルは Alt を多用するため、`dbus_helpers.py` に `ALT = 1 << 3` を追加して共有することを推奨する（`CONTROL` と同じ扱い）。

**Example:**
```python
# スケッチ（未実装）。既存 test_printable_key_commit.py のパターンを踏襲。
import pytest
from dbus_helpers import ALT, CONTROL, KEYSYM, drain_all, process_key, send_text

def _コミット列(step) -> list:
    return [sig.body for sig in step.get("CommitString", [])]

@pytest.mark.e2e
def test_空のときのAlt印字キーはAltを外して確定する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("d",)]
    assert "ForwardKey" not in step

@pytest.mark.e2e
def test_ローマ字入力中のAlt印字キーは連結して1回で確定する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "Kanj"))
    drain_all(conn, queue, settle=0.1); queue.clear()
    assert process_key(conn, addr, KEYSYM["d"], state=ALT) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("Kanjd",)]
    assert "ForwardKey" not in step

# Ctrl+Alt / Super+Alt は D-188 どおり据え置き（既存 capi.rs テストの
# 分割後の期待値と対応させる）:
@pytest.mark.e2e
def test_CtrlAltの印字キーはAltを外さずに転送する(sekka_session):
    conn, addr, queue = sekka_session.conn, sekka_session.addr, sekka_session.queue
    assert all(send_text(conn, addr, "k"))
    drain_all(conn, queue, settle=0.1); queue.clear()
    assert process_key(conn, addr, KEYSYM["d"], state=ALT | CONTROL) is True
    step = drain_all(conn, queue, settle=0.1)
    assert _コミット列(step) == [("k",)]
    assert "ForwardKey" in step  # rawKeyがAlt+Ctrl+dのまま転送される
```

`ForwardKey` シグナルの `body` を検証する場合は `key.rawKey().states()` がそのまま乗る（`[VERIFIED: /tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp:277-291]`、`forwardKeyDBusTo(name_, sym, states, isRelease)`）ため、Alt ビット（`0x8`）が消えていないことも確認できる。

### Pattern 5: TEST-05 実機 UAT のスクリプト再利用（`uat/{common,start,app,stop}.sh`）

**What:** Phase 9・Phase 10 の実機 UAT は同一のスクリプト一式を共有している（`.planning/milestones/v1.2-phases/09-backspace/uat/`）。Phase 10 はこのディレクトリを変更せず、隔離ディレクトリだけを `SEKKA_UAT_DIR=/tmp/sekka-uat-p10` に切り替えて再利用した:

```bash
# [VERIFIED: .planning/phases/10-word-registration/10-D170-UAT.md:25-49 の手順を再掲]
systemctl --user stop app-org.fcitx.Fcitx5@autostart.service
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/start.sh
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh alacritty
# ... D-189 の6項目を打鍵して確認表に記録 ...
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/app.sh gedit
# ... 続けて確認 ...
SEKKA_UAT_DIR=/tmp/sekka-uat-p11 bash .planning/milestones/v1.2-phases/09-backspace/uat/stop.sh
systemctl --user start app-org.fcitx.Fcitx5@autostart.service
```

安全規則（`[VERIFIED: .planning/milestones/v1.2-phases/09-backspace/uat/common.sh:1-40]`、`10-D170-UAT.md:11-21` に要約が再掲されている）:
- 自前の dbus-daemon を servicedir 無しの `dbus.conf` で起動（`dbus-run-session` は使わない——実デスクトップの fcitx5 設定を書き換えた実績があるため禁止、STATE.md Blockers）
- HOME/XDG_* は `/tmp/sekka-uat-pNN`（`SEKKA_UAT_DIR`、`/tmp` 配下必須・実HOME外必須を `common.sh` がガード）
- 隔離 fcitx5 本体は `SEKKA_UAT_FCITX`（既定 `/nix/store/d17c4m029sddinzj9768k6ghdqdxlkss-fcitx5-5.1.16`）で実デスクトップ（5.1.19）と別バージョン
- 実 fcitx5 の稼働判定は `/proc/*/exe` の実体名（`fcitx5`/`.fcitx5-wrapped`/`fcitx5-wrapped`）。`pgrep -x`（comm完全一致）は使わない（home-manager/NixOSのラッパー経由起動で `comm` が `.fcitx5-wrapped` になり取りこぼす実績あり）
- アプリ（Alacritty・gedit）は隔離 fcitx5 起動後に `app.sh`（`env -i` で隔離環境変数だけ渡す）で起動する
- executor は `setup.sh` だけを実行し、`start.sh`/`app.sh`/`stop.sh`/`systemctl` はユーザーが対話的に実行する（このセッションでも同じ規律を守り、これらのコマンドは実行していない）

**When to use:** TEST-05 の checkpoint:human-verify タスクを書くときに、この手順をそのまま踏襲する（`SEKKA_UAT_DIR=/tmp/sekka-uat-p11` のように、フェーズ番号だけ変えた新しい隔離ディレクトリを使う）。

### Anti-Patterns to Avoid

- **Alt 分岐を `handle_selecting_key`・`would_forward_outside_registration`・`handle_registration_key` に追加すること:** Pattern 2/3 で示したとおり、これらは無改修のままで正しい。手を入れると、候補ウインドウ中のフォールバック経路が二重化したり（`handle_selecting_key` に足すと `route_key` のフォールバックとの整合が崩れる）、登録中に Alt 素通しが誤って有効化されて D-177 の既存 E2E を壊す。
- **新しい C ABI 関数を追加すること:** 既存の `sekka_context_process_key_event`/`poll_output`/`take_forward_key` で完結する（Pattern 1）。新規関数は `sekka.h` の手書き宣言・C++側呼び出しの追加が必要になり、変更範囲が不必要に広がる。
- **`other`（`MOD_ALT | MOD_SUPER`）をそのまま Alt 判定に流用すること:** D-188（Ctrl+Alt・Super+Alt は据え置き）と衝突する。必ず「Alt は立っているが Ctrl も Super も立っていない」という3ビット全部を見る新しい条件を使うこと。

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 印字可能 ASCII の判定 | 新しい範囲チェック関数 | 既存の `is_printable_ascii`（`capi.rs:90-101`、D-158 と同じ 0x20–0x7E） | CONTEXT.md の Claude's Discretion が明示的に「推奨は D-158 と揃えること」としている。範囲を独自に広げると、D-158 との整合が崩れ、`is_printable_ascii_covers_exactly_0x20_to_0x7e` などの既存テストとも矛盾しうる |
| Ctrl/Alt/Super のビット判定 | 新しいビットマスク定数 | 既存の `MOD_CTRL`/`MOD_ALT`/`MOD_SUPER`（`capi.rs:37-41`） | `sekka.cpp:95-104` の C++側変換と値を合わせる必要があり、独自定義は値のズレのリスクを生む |
| Alt を外して forward する仕組み | `forwardKey` に細工をする、`PreferKeyEvent` を操作する | `commitString`（テキスト確定）のみ | D-184 により fcitx5 の IME API では不可能。唯一の手段が `commitString` であることは、このセッションで fcitx5 コアのソースを読み確認済み |

**Key insight:** このフェーズは「新しい仕組みを作る」フェーズではなく、「既存の D-158/D-162/D-177 の分岐構造に、もう1つの条件分岐を正しい位置に差し込む」フェーズである。既存のテスト・E2E・C++コードへの依存が非常に密なため、変更範囲を1関数＋1メソッドに絞り込めるかどうかが実装の質を左右する。

## Common Pitfalls

### Pitfall 1: Alt 分岐を「登録中も効く」ように書いてしまう
**What goes wrong:** `dispatch_input` ではなく `would_forward_outside_registration` や `handle_registration_key` に Alt 判定を足すと、登録中の Alt+d が「d を確定して単語欄に足す」ように誤動作する。
**Why it happens:** ALT-01 と D-177 は表面上似た「Alt+キーの特別扱い」に見えるため、実装を一箇所にまとめたくなる。
**How to avoid:** Pattern 3 のとおり、`would_forward_outside_registration` の `if other { return true; }` は Alt を無条件で「登録の外なら forward されるキー」＝消費のみ、に固定する既存ガードであり、これを一切変更しないことで登録中は自動的に何もしない状態を維持できる。
**Warning signs:** `e2e/test_word_registration.py::test_登録中にアプリへ送られるはずのキーは何もしない`（`1 << 3` ケースを含む）が失敗する。

### Pitfall 2: 既存の `capi.rs` 単体テストが新しい Alt の挙動と矛盾したまま残る
**What goes wrong:** `a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards`（`[VERIFIED: libsekka/src/capi.rs:1822-1857]`）は `for modifiers in [MOD_CTRL, MOD_ALT, MOD_SUPER]` の3通りすべてで「`k` を確定して forward する」ことを期待している。Phase 11 実装後、`MOD_ALT` 単独のケースは D-185 により「`k` ではなく `k+` を確定して forward しない」に変わるため、このテストは実装後に失敗する（＝先に気づかず実装を進めると、テストが red になった理由を誤診しやすい）。
**Why it happens:** D-162（Phase 9）時点では Ctrl・Alt・Super は「その他の修飾キー」として一律に扱われていたが、D-185/D-188 でこの前提が Alt 単独のケースだけ変わる。
**How to avoid:** このテストを実装前に次の形へ分割する: (1) `MOD_CTRL`/`MOD_SUPER`/`MOD_CTRL|MOD_ALT`/`MOD_SUPER|MOD_ALT` の4通りは既存どおり「確定して forward」を期待するテストとして残す（D-188 の固定）、(2) `MOD_ALT` 単独は新しいテスト（期待値: `k+` を確定し forward しない）として書き直す。
**Warning signs:** `cargo test` の該当テストが red になる。3層ゲートの第1層（`cargo test`）で必ず検出される。

### Pitfall 3: `forward_key` を立てたまま Alt 分岐から抜けてしまう
**What goes wrong:** 新分岐の実装でコピペミスなどにより `*forward_key = true;` を呼んでしまうと、`commitString` で "d" を確定した直後に `forwardKey(Alt+d)` も送られ、アプリには「d」と「Alt+d（端末なら ESC d）」の両方が届いてしまう（D-155 型の二重出力）。
**Why it happens:** 「anything else」分岐（D-03/D-162）が `commit_raw_romaji()` の後に必ず `*forward_key = true` を立てる書き方をしているため、新分岐をこのすぐ近くに書くときに同じパターンを機械的にコピーしてしまうリスクがある。
**How to avoid:** 新分岐は `return if ctx.commit_alt_passthrough_char(...) { 1 } else { 0 };` のみで完結させ、`forward_key` に一切触れない（`commit_with_trailing_char` のD-158分岐と同じ書き方に揃える）。
**Warning signs:** 新規 E2E で `"ForwardKey" in step` が偽陽性で成立してしまう（`assert "ForwardKey" not in step` が失敗する）。

### Pitfall 4: 対になる press が無い release イベントを「バグ」として過剰に対処してしまう
**What goes wrong:** Alt+d の press を Sekka が `commitString` で消費すると、その後の d の release イベントは（`SekkaState::keyEvent` が `event.isRelease()` で常に未消費のまま返すため）fcitx5 コアの汎用ロジック（`[VERIFIED: /tmp/fcitx5-repo/src/frontend/waylandim/waylandimserverv2.cpp:539-543]`、`if (!ic->keyEvent(event)) sendKeyToVK(...)`）により、対応する press が無いまま仮想キーボードへ「d の release」として転送される。これを「Phase 11 特有の不具合」と誤認し、release イベントの特別処理を作り込んでしまうと、Sekka の設計（release は一切見ない、Phase 1 から一貫した方針）から逸脱する。
**Why it happens:** Alt+d が新たに「press だけ消費・release は素通し」という非対称な扱いになるため、一見バグに見える。しかし記号キーの確定（D-158、Phase 9）でもまったく同じ非対称性がすでに生じており、これは Sekka 全体の既存の性質である。
**How to avoid:** この節の Open Questions に記載のとおり、コード上の根拠（`sekka.cpp:79-82` が常に release を無視する設計）を確認し、新しい対処を作らない。実機での見た目に問題が出ないかだけを TEST-05（D-189 の項目、特に1・4）で確認する。
**Warning signs:** 無し（現時点では実害の報告なし）。もし TEST-05 で異常（例: 対象アプリが Alt+d 押下中に予期しない反応をする）が見つかった場合のみ、対処を検討する。

## Code Examples

### `dispatch_input` への新分岐（完全な位置関係）

```rust
// Source: libsekka/src/capi.rs（既存部分は [VERIFIED]、新分岐は未実装スケッチ）
fn dispatch_input(
    ctx: &mut SekkaContext,
    forward_key: &mut bool,
    keysym: u32,
    modifiers: u32,
) -> c_int {
    let ctrl = (modifiers & MOD_CTRL) != 0;
    let other = (modifiers & (MOD_ALT | MOD_SUPER)) != 0;
    let alt_only = (modifiers & MOD_ALT) != 0 && !ctrl && (modifiers & MOD_SUPER) == 0; // NEW

    if ctrl && !other && ctrl_letter(keysym, b'r') && ctx.has_staged_candidate() {
        ctx.begin_registration();
        return 1;
    }

    if !ctrl && !other && keysym == 0xFF08 {                 // D-160 BackSpace（無改修）
        return if ctx.backspace() { 1 } else { 0 };
    }

    let flushed = ctx.flush_last_commit();                    // D-12 単一flush点（無改修）

    if !ctrl && !other && is_romaji_char(keysym) {             // 無改修
        ctx.process_key(keysym as u8 as char, false);
        return 1;
    }

    if !ctrl && !other && is_printable_ascii(keysym) {         // D-158（無改修）
        return if ctx.commit_with_trailing_char(keysym as u8 as char) { 1 } else { 0 };
    }

    if alt_only && is_printable_ascii(keysym) {                 // ★D-185/D-186 NEW★
        return if ctx.commit_alt_passthrough_char(keysym as u8 as char) { 1 } else { 0 };
    }

    if ctx.commit_raw_romaji() {                                // D-03/D-162（無改修）
        *forward_key = true;                                    // Ctrl+Alt・Super+Alt・
        return 1;                                                // Alt+非印字キーはここに来る
    }
    if flushed {
        *forward_key = true;
        return 1;
    }
    0
}
```

### `SekkaState::keyEvent`（C++側、無改修で新挙動を受け取る）

```cpp
// Source: fcitx5-sekka/src/sekka.cpp:142-165（[VERIFIED]、無改修のまま再掲）
if (consumed) {
    event.filterAndAccept();
    checkAndCommit();     // poll_output() が "d" や "Kanjd" を返せば commitString()
    updatePreedit();      // preedit は空になっている（committed_outputに全部出た）
    if (sekka_context_take_forward_key(ctx_)) {  // 新分岐はforward_keyを立てないので常に0
        ic_.forwardKey(event.rawKey(), false);   // 呼ばれない
    }
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|---------------|--------|
| Alt+印字キーは Ctrl+Alt/Super+Alt と同列に「commit_raw_romaji + forward」（D-162, Phase 9） | Alt 単独（Ctrl・Super 不在）の印字キーだけを新分岐で分離し「Alt を外して確定・forward しない」に変える（D-185/D-186, Phase 11） | このフェーズ | 外部ライブラリやAPIの世代交代ではなく、Sekka内部のキー分岐の精緻化。fcitx5コア自体のAPI・バージョンには変化なし |

**Deprecated/outdated:** 無し。fcitx5 コア側の `forwardKey`/`mayCommitAsText`/`PreferKeyEvent` の仕組みは 5.1.13（現行下限）〜HEAD（2026-09-25時点のmaster）まで一貫している（Sources節参照）。

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | インストール済み `/nix/store/*-fcitx5-5.1.16` と `*-fcitx5-5.1.19` のバイナリは、nixpkgs が対応するタグ（`5.1.16`/`5.1.19`）のソースを無改変でビルドしたものである（本セッションはバイナリを逆アセンブルしておらず、ソース同士の `git diff` のみで比較した） | Summary / D-184まわりの全記述 | もし nixpkgs が該当ファイルにパッチを当てていた場合、D-184の前提（PreferKeyEvent既定値=true、mayCommitAsText/forwardKeyの実装）がインストール済みバイナリでは異なる可能性がある。TEST-05（実機UAT）で実際に確認すれば検出できる（D-189の項目1・3などがAlt除去に失敗すれば異常として現れる） |
| A2 | Alt+d の press が確定で消費された後、対になる release イベントが仮想キーボードへ「孤立した release」として転送されても、対象アプリ（Alacritty・gedit）に可視の実害は無い | Common Pitfalls Pitfall 4 / Open Questions | ソースコード上の推論であり、実機での動作確認はしていない（隔離 dbus E2E は release の配送先＝仮想キーボードの実際の挙動を再現できない）。もし実害があれば、TEST-05のいずれかの項目で違和感（例: 意図しない文字入力や表示崩れ）として顕在化するはずなので、TEST-05実施時に注意して確認する必要がある |

**この表が空でない理由:** A1・A2 とも、コードは直接読んで検証したが、「ビルド元の一致」と「実機での可視の実害の有無」という2点は、このセッションの静的な調査だけでは断定できない領域であるため。

## Open Questions (RESOLVED)

1. **孤立した release イベントが実際にアプリへ悪影響を与えないか** — RESOLVED（下の Recommendation を採用）
   - What we know: ソースコード上、Sekka は press のみを処理し release を常に未消費で返す設計であり（Phase 1から一貫）、これは記号キー確定（D-158, Phase 9）以降すでに生じている既存の性質である。fcitx5 コアの汎用転送ロジック（`waylandimserverv2.cpp:539-543`）が release を仮想キーボードへ転送する。
   - What's unclear: Alacritty・gedit・Hyprland の組み合わせで、対応する press の無い release が実際に何らかの見た目の異常（例えば、稀に二重入力やカーソル位置のズレ）を引き起こさないかは、静的な読解だけでは判断できない。
   - RESOLVED: Recommendation — 新しい対処コードは書かず、TEST-05（D-189の項目、特に1「dd」と4「Alt+jの押しっぱなし」）の実施中にこの観点を注意深く確認する。異常が見つかった場合のみ `/gsd-plan-phase 11 --gaps` 相当で追加対応を検討する。（計画での採用先: 11-03 の Task 2 が消費した press の release を未消費のまま E2E で固定し、release を扱う処理を足すことを prohibitions で禁じる。11-05 の実機 UAT の観察メモ（A2）で孤立した release とキーリピートの見た目を確かめる）

2. **`Key::keySymToUnicode` で拾えるが ASCII 範囲外の印字キー（Latin-1 の `¥` など）に Alt が付いた場合の扱い** — RESOLVED（下の Recommendation を採用）
   - What we know: D-158/D-185 はいずれも ASCII 0x20–0x7E に限定する方針が CONTEXT.md の推奨（Claude's Discretion）。
   - What's unclear: JIS配列キーボードの `¥`（Yen sign, keysym `0x00a5` 相当）等は範囲外になるため、Alt+¥ は D-187（Alt+非印字キーと同列、据え置き）の扱いになる。これが直感に反するかどうかは、ユーザーの実キーボード構成に依存する。
   - RESOLVED: Recommendation — D-158 と統一する（CONTEXT.mdの推奨どおり）。範囲拡張は別フェーズで検討する（Deferred Ideasには明記されていないが、Out of Scopeの精神に合致する）。（計画での採用先: 11-01 と 11-02 の prohibitions が範囲を 0x20〜0x7E より広げることを禁じ、11-03 の must_haves と capi テスト `alt_printable_ascii_boundaries_decide_between_committing_and_forwarding` が 0x20・0x7E は確定、0x1F・0x7F・0xA5（`¥`）は D-187 の側であることを固定する）

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| cargo | `libsekka` のビルド・単体テスト | ✓ | 1.96.0-nightly | — |
| cmake / ctest | `fcitx5-sekka` のビルド・GTest実行 | ✓ | 4.1.2 | — |
| pytest | 隔離 E2E（`e2e/`） | ✓ | 9.0.2 | — |
| fcitx5 (`Fcitx5Core >= 5.1.13`) | ビルド時の `find_package` | ✓（隔離E2E/UAT用に `/nix/store/*-fcitx5-5.1.16`・`5.1.19` が利用可能） | 5.1.16 / 5.1.19（両方 nix store に存在） | — |
| Alacritty | TEST-05（Vim操作の目視確認） | ✓ | `/etc/profiles/per-user/yuta/bin/alacritty` | — |
| gedit | TEST-05（単語登録の目視確認） | ✓ | `/etc/profiles/per-user/yuta/bin/gedit` | — |
| Hyprland (`hyprctl`) | TEST-05（実Wayland環境） | ✓ | `/etc/profiles/per-user/yuta/bin/hyprctl` | — |

**Missing dependencies with no fallback:** 無し。
**Missing dependencies with fallback:** 無し。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | 3層（`cargo test`（Rust unit）/ `ctest`（GTest, C++）/ `pytest`（隔離DBus E2E）） |
| Config file | `libsekka/Cargo.toml`（cargo）、`fcitx5-sekka/CMakeLists.txt`（ctest, `ENABLE_TEST=ON`）、`e2e/pytest.ini`（pytest） |
| Quick run command | `(cd libsekka && cargo test dispatch_input)` （新分岐の単体テストのみ） |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` [VERIFIED: .planning/config.json:5 `workflow.test_command` と同一] |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ALT-01 | 空/ローマ字入力中/確定表示中/候補ウインドウ中の Alt+印字キーが Alt を外して確定 | unit + e2e | `(cd libsekka && cargo test dispatch_input)` / `(cd e2e && pytest test_alt_passthrough.py)` | ⚠ Wave 0（`test_alt_passthrough.py`は新規） |
| ALT-02 | 上記のうち preedit/候補が残っている全ケースで未確定入力が失われない | unit + e2e | 同上（表の全状態を網羅するケース） | ⚠ Wave 0 |
| ALT-03 | Alt+Shift＋印字キー／Alt+非印字キー／Ctrl+Alt／Super+Alt が決めたとおりに動く | unit + e2e | `(cd libsekka && cargo test a_printable_symbol_with)` の改修版 / `test_alt_passthrough.py` の該当ケース | ⚠ Wave 0（capi.rsの既存テスト改修＋新規E2E） |
| TEST-04 | 単語登録とAlt素通しの主要フローがE2Eで固定され3層ゲート全通過 | e2e（既存＋新規）+ 3層フルスイート | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)` | ✓ 既存 `test_word_registration.py` は無改修で流用。新規 `test_alt_passthrough.py` のみ Wave 0 |
| TEST-05 | Hyprland実機での目視確認（D-189の6項目） | manual-only | `uat/{start,app,stop}.sh`（Pattern 5） | manual-only（checkpoint:human-verify） |

### Sampling Rate
- **Per task commit:** `(cd libsekka && cargo test)`（新分岐に関わるタスクのたび）
- **Per wave merge:** `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`
- **Phase gate:** フルスイートが green であることを `/gsd-verify-work` 前に確認（TEST-04の必須条件）

### Wave 0 Gaps
- [ ] `e2e/test_alt_passthrough.py` — ALT-01〜03 の主要フローを新規に固定（Pattern 4）
- [ ] `dbus_helpers.py` への `ALT = 1 << 3` 定数追加（新規E2Eファイルが複数ケースで使うため。`CONTROL`と同じ形）
- [ ] `libsekka/src/capi.rs::a_printable_symbol_with_ctrl_alt_or_super_commits_and_forwards` の分割・改修（Pitfall 2） — 既存ファイルの改修であり新規ファイルではないが、実装前に必ず着手しないと3層ゲート第1層でredになる
- [ ] Framework install: 不要（全て既存環境に揃っている、Environment Availability節）

## Security Domain

`security_enforcement` は `.planning/config.json` に明示的な `false` が無いため有効として扱う。

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | IME内蔵機能に認証は存在しない（対象外、Phase 1以来一貫） |
| V3 Session Management | no | 同上 |
| V4 Access Control | no | 同上 |
| V5 Input Validation | yes | `is_printable_ascii`（0x20–0x7E への範囲チェック）と `MOD_CTRL`/`MOD_ALT`/`MOD_SUPER`（既知のビット値のみ）を継続使用。新分岐もこの既存の入力検証の枠内に収まる（新しい未検証入力経路を作らない） |
| V6 Cryptography | no | 対象外 |
| V7 Error Handling and Logging | yes | 既存の規律（D-102/D-105）を継続: ユーザーが打った文字・確定文字列・候補は一切ログに出さない。Phase 11 の新分岐・新規テストのコメント・アサーションでも、実際に打った文字列を`assert`の期待値としてソースに書く（これは既存テストの慣例と同じであり、ログ出力ではないため問題ない） |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| 意図しない情報漏洩（ユーザーの入力履歴がログに残る） | Information Disclosure | 既存の規律を継続。`sekka.cpp`のFCITX_DEBUG/FCITX_WARNは「どのイベント種別か」「成功/失敗」のみを出し、打鍵内容は出さない（D-102/D-105、`sekka.cpp:363-364,388-390`ですでに踏襲されている） |
| 想定外の修飾キー組み合わせによる分岐漏れ（例: Alt+Ctrl+Superの3つ同時） | Tampering（意図しない経路への到達） | `alt_only` の判定は `Alt` かつ `!ctrl` かつ `!super` の3条件をすべて満たす場合のみに限定し、それ以外は既存の「anything else」分岐（D-03/D-162）にフォールバックする設計にする（Pitfall 3で明示した「forward_keyの立て忘れ」もこの一種） |

## Sources

### Primary (HIGH confidence, 全てこのセッションで直接読了)
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/capi.rs`（`is_printable_ascii`・`handle_selecting_key`・`dispatch_input`・`route_key`・`would_forward_outside_registration`・`handle_registration_key`・`sekka_context_process_key_event`・`sekka_context_take_forward_key`・既存テスト群）
- `/home/yuta/Documents/sekka-fcitx5/libsekka/src/context.rs`（`commit_raw_romaji`・`commit_with_trailing_char`・`backspace`）
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.cpp`（`SekkaState::keyEvent`・`reset`・`updatePreedit`）
- `/home/yuta/Documents/sekka-fcitx5/fcitx5-sekka/src/sekka.h`（既存C ABI宣言の網羅確認）
- `/home/yuta/Documents/sekka-fcitx5/e2e/dbus_helpers.py`・`e2e/test_word_registration.py`・`e2e/test_printable_key_commit.py`・`e2e/test_key_operations.py`
- `/tmp/fcitx5-repo/src/frontend/waylandim/waylandimserverv2.cpp`（`keyCallback`・`sendKeyToVK`・`forwardKeyDelegate`・`modifiersCallback`）
- `/tmp/fcitx5-repo/src/frontend/waylandim/waylandimserverbase.cpp`（`mayCommitAsText`）
- `/tmp/fcitx5-repo/src/frontend/waylandim/waylandim.h`（`PreferKeyEvent` の既定値）
- `/tmp/fcitx5-repo/src/frontend/dbusfrontend/dbusfrontend.cpp`（`commitStringImpl`・`forwardKeyImpl`・`processKeyEvent`）
- `git -C /tmp/fcitx5-repo diff 5.1.16 5.1.19 -- <上記ファイル群>` と `git -C /tmp/fcitx5-repo diff 5.1.16 HEAD -- <同>` / `git -C /tmp/fcitx5-repo diff 5.1.19 HEAD -- <同>`（D-184の「インストール済み版と同じ動作か」の直接確認。`waylandimserverbase.cpp`は5.1.16→HEADで0行差分、`waylandim.h`のPreferKeyEvent既定値はtypo修正のみで値は不変、`waylandimserverv2.cpp`/`dbusfrontend.cpp`の該当ロジックは行番号移動はあるが本質的な差分なしを確認済み）
- `.planning/phases/10-word-registration/10-D170-UAT.md`・`.planning/milestones/v1.2-phases/09-backspace/uat/common.sh`（TEST-05手順・安全規則）

### Secondary (MEDIUM confidence)
- なし（今回は全てのソースをこのセッションで直接読了しているため）

### Tertiary (LOW confidence)
- なし

## Metadata

**Confidence breakdown:**
- Standard Stack: HIGH — 新規依存なし、既存バージョンの再確認のみ
- Architecture (Pattern 1〜3): HIGH — 全て既存コードを直接読んで確認した分岐構造への追加であり、C++側変更が不要であることも実際の宣言（`sekka.h`）を確認して結論した
- D-184の実機確認: HIGH（ただしA1の仮定つき） — `git diff`によるタグ間比較で直接確認したが、nixpkgsのビルドがタグと一致するという一段の仮定が残る
- Pitfalls: HIGH — Pitfall 1〜3は全て既存コード・既存テストの実物を確認して導出した。Pitfall 4（release イベント）はコード上の推論であり、実機での最終確認はTEST-05に委ねる（Open Questions 1）

**Research date:** 2026-09-29
**Valid until:** 30日目安（fcitx5・libsekka・fcitx5-sekkaいずれも安定した内部API。ただし `/tmp/fcitx5-repo` のmasterは動く可能性があるため、実装直前に同じ`git diff`確認を再実行することを推奨）
