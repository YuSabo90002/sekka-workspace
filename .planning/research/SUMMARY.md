# Project Research Summary

**Project:** fcitx5-sekka
**Domain:** 既存 fcitx5 IME エンジン（Rust `libsekka` + C++20 `fcitx5-sekka`）の不具合修正 — 新規スタック導入なし
**Researched:** 2026-09-27
**Confidence:** MEDIUM（コードパスの構造的事実はHIGH。Bug Aの「なぜWayland上のAlacritty/WezTermで起きるか」の最終原因は未検証の仮説を含みMEDIUM）

## Executive Summary

本 milestone は2つの独立した不具合を扱う。**不具合A**（確定＋キー転送で確定文字列が消える。症状: 候補ウインドウ表示中のBackSpace、preedit「Ctrl」の後の`+`）と、**不具合B**（学習したあいまい候補が読みの完全一致候補を追い越す。例: `Moto`→元 の学習後に`Ato`で「元」が「後」より優先される）である。4本の並列リサーチ（Stack/Features/Architecture/Pitfalls）はいずれも、原本Sekka（kiyoka/sekka）の実ソースコード、fcitx5本体・Hyprland・ddskkの実ソースコードを直接確認した上で、**原本Sekkaを「仕様の基準」ではなく「判断材料の一つ」として扱う**という milestone の前提（PROJECT.md）に沿って選択肢を提示している。原本準拠を強制する結論は出していない。

不具合Aの根本原因はコード構造として明確に特定できた: `sekka.cpp:142-154`の1箇所が「commit → updatePreedit → forwardKey」を同一イベント内・同一関数内で直列に呼んでおり、この経路を通るキーはBackSpaceと`+`だけでなく、Enter・Escape・Tab・矢印・Ctrl系ショートカット・多くの記号キーに及ぶ（Architecture調査が5系統のテストで裏付け）。fcitx5本体が「commitがforwardより先に届く」ことを保証するのはC++呼び出し順としてのみであり、実際にクライアントへ届く順序まで保証するものではない——fcitx5自身がD-Busフロントエンド向けに`KeyEventOrderFix`という別の後付け機構を用意している事実がこれを裏付ける（Stack調査、HIGH）。ところが`waylandim`（Wayland上のフロントエンド）にはこの機構が一切なく、commitとforwardKeyは別々のWaylandプロトコル（`zwp_input_method_v2` vs `zwp_virtual_keyboard_v1`）で送られる。さらにHyprlandの`InputMethodRelay::onCommit`は、フォーカス中アプリがtext-input-v3を実装していなければcommitを無言で破棄する構造になっている。これらはいずれもソース直読によるHIGH confidenceの構造的事実だが、「これが実際に本プロジェクトの再現条件（Alacritty/WezTerm）で起きているか」はMEDIUM（未検証の仮説）である。また、fcitx5生態系の他5エンジン（skk/cskk/anthy/rime/mozc）はいずれも「確定＋転送」の二段階操作を一度も使っておらず、未消費キーは`filterAndAccept()`を呼ばずにfcitx5本体の通常配送に委ねている——これはSekka固有の設計が生態系の標準から外れていることを示す根拠になる。

最大のリスクは、**既存の隔離E2E（D-Busフロントエンド限定）がこのクラスのバグを構造的に観測できない**ことである（Architecture/Pitfalls両調査が一致）。D-Bus上の`ProcessKeyEvent`は同期的にブロックするため、Wayland waylandim経路特有の順序崩れがそもそも再現しない。したがって「隔離E2Eが緑」を修正の根拠にすると見せかけの成功（false green）になる。実機Wayland確認（隔離dbus-daemon、実デスクトップ非接触）を別途行う必要があり、恒久自動化するにはヘッドレスWaylandコンポジタ（sway --backend=headless等、MEDIUM confidence・未検証）の新設が要る。この投資をmilestoneの納品物にするか、検証専用スパイクに留めるかはロードマップ判断が必要。不具合Bは`candidate.rs`の`sort_candidates`比較順（tierとfrequencyの優先順位）1箇所に閉じており、影響範囲・検証範囲ともに不具合Aよりはるかに小さい。

## Key Findings

### Recommended Stack

新規ライブラリ導入は不要（不具合修正のみ）。関与する既存レイヤは fcitx5 の `InputContext::commitString`/`forwardKey`/`updatePreedit`（同期dispatch、HIGH）、`CapabilityFlag::KeyEventOrderFix`（D-Busフロントエンドのみが使用、waylandimは未使用、HIGH）、`waylandim`の`zwp_input_method_v2`/`zwp_virtual_keyboard_v1`（別プロトコル、HIGH構造/MEDIUM帰結）、Hyprlandの`CInputMethodRelay`（text-input-v3非対応アプリではcommitを無言破棄、HIGH構造）。

**関与する既存要素:**
- `fcitx::InputContext` の公開API（commitString/forwardKey/updatePreedit）— sekka.cppが直接呼ぶ3関数。呼び出し順自体は保証されるが、クライアント到達順は別問題
- fcitx5生態系の他エンジン（skk/cskk/anthy/rime/mozc）— 「確定＋転送」の前例が無いことの参照点
- 不具合B側は既存Rust依存（strsim等）に変更不要。`candidate.rs`のソートロジックのみで完結

### Expected Features（不具合修正の方向性）

**Table stakes（複数調査が一致して推奨）:**
- Topic 3: `sort_candidates`でtierをfrequencyより先に比較する（案a）— 原本の「完全一致/曖昧一致は構造的に別リストで学習はtierを跨がない」に最も忠実。実装は2行の順序入れ替えのみ
- Topic 2: `` ` ``/`+` を`is_romaji_char`に追加し、ローマ字バッファへの蓄積対象にする — 原本の`sekka-skip-chars`にタイプ中の挙動として一致。confirm+forward経路そのものを回避できる
- Topic 1: 候補選択中BackSpaceを「Selectingのキャンセル（Input状態へ戻る、preedit保持）」として扱う — 原本にもddskkにも直接の対応物はないが、「BSがアプリへキー漏れしない」という共通不変条件を満たす

**Differentiator（弱、検討の余地あり）:**
- BackSpaceで前候補へ戻る（ddskkの`skk-delete-implies-kakutei=nil`相当）— 既存の`Ctrl+p`と機能重複するため優先度は低い

**Defer / Anti-feature:**
- `=`/`` ` ``/`+`の変換時解釈（送り仮名マーカー・フレーズ検索）— 新機能追加になるためスコープ外
- 現状維持（frequencyがtierより先、confirm+forwardのまま）— いずれも複数バグの直接原因でありAnti-feature

### Architecture Approach

不具合Aの唯一の統合点は`sekka.cpp:142-154`。設計選択肢は(a)印字可能キーは連結してまとめてcommit、(b)flush相当API調査（優先度低）、(c)非挿入キーは`filterAndAccept()`を呼ばず未消費のまま返す、(d)遅延転送（緩和策止まり）。Architecture調査の推奨は**(a)+(c)の併用**——印字可能キーは連結commit、BackSpace等の非挿入キーはfilterせず素通し。いずれもC ABI契約（`forward_key`フラグ自体）は変更不要だが、既存E2Eのforward系アサーション（ForwardKeyシグナル待受）は書き換えが必要になる可能性が高い。

**主要コンポーネント:**
1. `fcitx5-sekka/src/sekka.cpp` `SekkaState::keyEvent()` — 不具合A修正の主戦場、commit/forward/filterAndAcceptの呼び出し順序を再構成
2. `libsekka/src/capi.rs` `handle_selecting_key()` — BackSpace再決定（Topic 1）の実装箇所
3. `libsekka/src/candidate.rs` `sort_candidates()` — 不具合B修正の単一箇所
4. （任意・spike）ネストヘッドレスWaylandコンポジタ — 不具合Aの実フロントエンド経路検証専用、恒久E2E化はロードマップで判断

### Critical Pitfalls

1. **「commitがforwardより先に届く」保証を額面通り信じる** — DBusフロントエンドでのみ構造的に成立する保証であり、waylandim経路では未検証。修正が`libsekka`/`fcitx5-sekka`側だけで完結し実機Wayland確認が無いのは危険信号
2. **隔離E2E（D-Bus限定）だけで「直った」と判定する見せかけの緑** — 症状の再現条件（Wayland waylandim経由のAlacritty/WezTerm）そのものを隔離E2Eが構造的にカバーしない。実機Wayland確認とセットで扱う
3. **症状ごとの個別分岐で対症療法にする** — BackSpaceと`+`は同じ「その他のキー」分岐（confirm→forward）を通る同一原因。キー個別の特例を増やさず分岐全体を設計し直す
4. **BackSpaceの「正常系（末尾1文字消え）」と「バグ（全消え）」を混同する** — 実装バグ修正と設計判断（D-09見直し）を同じコミットに混ぜない
5. **tier/frequency入れ替え時に既存テスト・コメント（D-96由来）を書き換えずに残す** — 新しいD-番号を発行し、意図の記録を更新すること。`merge_candidate`がtierを更新しない副作用（Pitfall 7）も要確認

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: 本家調査と不具合Bの実装（tier優先順位の決め直し）
**Rationale:** 影響範囲が`candidate.rs`一関数に閉じており、Bug Aのような複数レイヤー・複数フロントエンドの調査を要さないため、独立して早く倒せる（Architecture調査の推奨順）。ただし本家の学習単位（読み単位かtier単位か）の確認は両バグ共通の前提でありPhase開始前に必須
**Delivers:** `sort_candidates`の比較順変更（案a: tierをfrequencyより先に）、`merge_candidate`のtier扱い確認、既存テスト・コメントのD-番号更新、新規回帰テスト（Moto→元→Ato順序固定）
**Addresses:** Topic 3（FEATURES.md）
**Avoids:** Pitfall 6/7/8（PITFALLS.md）— テスト意味の書き換え漏れ、merge時のtier未更新、あいまい候補学習可否のトレードオフ記録漏れ

### Phase 2: 不具合Aの原因究明とBackSpace/記号キーの経路修正
**Rationale:** `sekka.cpp:142-154`の1箇所を、BackSpace/`+`個別ではなく「その他のキー」分岐全体に対する設計変更として扱う必要があるため、原因究明と実装を1フェーズにまとめるか、原因究明→実装で細分化するかはdiscuss-phaseで判断
**Delivers:** (a)印字可能キーの連結commit実装（`+`/`` ` ``を`is_romaji_char`へ追加、Topic 2）、(c)非挿入キーのfilterAndAccept見送り実装、BackSpaceのSelectingキャンセル化（Topic 1、D-09/D-13再決定）
**Uses:** fcitx5の`InputContext`公開APIのみ（wayland-client直叩きは避ける、STACK.mdの"What NOT to Use"）
**Implements:** `sekka.cpp`の`SekkaState::keyEvent()`再構成（ARCHITECTURE.md）

### Phase 3: 実機Wayland検証と回帰テスト整備
**Rationale:** 隔離E2Eだけでは不具合Aの修正確認にならない（Pitfall 2）。実機確認とE2Eアサーション書き換えは実装後にまとめて行うのが自然
**Delivers:** 隔離dbus-daemon環境での実機Wayland目視確認（Alacritty/WezTerm）、BackSpace長押しリピートの確認（Pitfall 5）、既存E2E forward系アサーションの書き換え、（任意・spike判断）ヘッドレスWaylandコンポジタでの自動再現ハーネスの要否検討

### Phase Ordering Rationale

- 不具合Bを先行させるのは、複数調査（Architecture）が明示的に推奨する順序であり、独立性が高く低リスクなため早期に完了させ学習効果を得られる
- 不具合Aは複数キー種別・複数レイヤーにまたがるため、原因究明（本家調査含む）→実装→実機検証の順に分け、Pitfall 9（`phase.complete`の二相要件誤Complete化、本プロジェクト既知の再発バグ）を避けるため、各フェーズ境界でActive要件のチェック状態を目視確認する運用を明記する
- 実機Wayland検証（Phase 3）を独立フェーズにするのは、コンポジタ自作というスコープ判断（milestone納品物か検証専用spikeか）をロードマップ時点で明示的に決める必要があるため

### Research Flags

Phases likely needing deeper research during planning:
- **不具合A関連フェーズ（Phase 2/3）:** waylandim経路でのcommit/forward順序の実機ログ確認、本家Sekkaのkakutei/転送に関する挙動確認、fcitx5本体へのflush API有無の調査（(b)案）が未実施。ヘッドレスWaylandコンポジタ構築の技術検証もspikeとして必要
- **不具合B関連フェーズ（Phase 1）:** 本家の学習記録単位（読み単位かtier単位か、案a/b/cのどれが妥当か）の確認が実装前に必須

Phases with standard patterns (skip research-phase):
- **不具合Bの`sort_candidates`変更そのもの:** 比較関数の順序入れ替えのみで、パターンとして十分に文書化済み（ARCHITECTURE.md/PITFALLS.md）

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH（構造）/ MEDIUM（Bug Aの帰結） | fcitx5・Hyprland・5エンジンのソースを直接確認。「なぜAlacritty/WezTermで起きるか」の最終原因は未検証仮説 |
| Features | MEDIUM〜HIGH | 原本Sekka・ddskkは直接clone確認（HIGH）。Mozc/Anthy/libkkc一般挙動は未確認（LOW〜MEDIUM、本文中に明記） |
| Architecture | MEDIUM | コードパス特定はHIGH。Bug Aの真因・実Wayland再現手段はMEDIUM（仮説） |
| Pitfalls | MEDIUM | fcitx5開発者ブログ・GitHub issue複数ソース突合はMEDIUM。Wayland側の具体的競合機構の一部はLOW明記 |

**Overall confidence:** MEDIUM（構造的事実はHIGHだが、不具合Aの実環境での再現メカニズムは未検証）

### Gaps to Address

- **未検証の仮説（Bug A根本原因）**: waylandim経由でのcommit/virtual-keyboard順序、Hyprlandの`InputMethodRelay`ログ出力の実機確認は本リサーチのスコープ外。実装フェーズ前半で`WAYLANDIM_DEBUG`/`FCITX_LOG_LEVEL=debug`ログを用いた検証を推奨
- **本家の学習記録単位が未確定**: Topic 3の案(a)/(b)/(c)のどれを最終選択するかは、原本Sekkaの学習・順位付け仕様の追加確認（読み単位かtier単位か、あいまい候補への学習適用可否）に依存。Architecture/Featuresいずれも「症状2はa/bどちらでも解消するが、症状1（同じ綴り再入力）まで解消するにはcが必要」と指摘しており、症状1の扱いをどこまでこのmilestoneに含めるかは要判断
- **実機Wayland検証ハーネスの要否**: ヘッドレスWaylandコンポジタ（sway --backend=headless）でのIME経路再現は技術的に未検証（MEDIUM）。milestone納品物にするか、手動spikeに留めるかをロードマップで明示的に決める必要がある
- **E2Eアサーションの書き換え範囲**: (c)案（filterAndAccept見送り）を採用した場合、DBusの`ForwardKey`シグナルが「未消費として返す」経路でも同様に発火するかは未確認。発火しない場合はE2E検証プロトコル自体の書き換えが必要（影響大）

## Sources

### Primary (HIGH confidence — ソース直読)
- `fcitx/fcitx5` — `src/lib/fcitx/inputcontext.cpp`, `inputcontext_p.h`, `instance.cpp`, `src/frontend/dbusfrontend/dbusfrontend.cpp`, `src/frontend/waylandim/waylandimserverv2.{h,cpp}`
- `hyprwm/Hyprland` — `src/managers/input/InputMethodRelay.cpp`
- `fcitx/fcitx5-skk`, `fcitx/fcitx5-cskk`, `fcitx/fcitx5-anthy`, `fcitx/fcitx5-rime`, `fcitx-contrib/fcitx5-mozc` — `forwardKey`呼び出し0件のgrep確認
- kiyoka/sekka（`master @ 0f73ee9`、本プロジェクトのポート元コミットと同一）— `emacs/sekka.el`, `emacs/sekka-henkan.el`, `emacs/sekka-jisyo.el`
- skk-dev/ddskk（`master`）— `skk.el`, `skk-vars.el`
- 本プロジェクト内部ソース: `libsekka/src/capi.rs`, `context.rs`, `candidate.rs`, `dictionary/user_dict.rs`, `fcitx5-sekka/src/sekka.cpp`, `e2e/conftest.py`, `e2e/dbus_helpers.py`

### Secondary (MEDIUM confidence)
- fcitx5コミット `b83372a`（`KeyEventOrderFix`導入、GitHub commit API本文確認）
- CS Slayer（fcitx5開発者ブログ）"Get event order right" — commit/forward順序保証の設計意図
- CS Slayer "Key repetition and key event handling issue with Wayland input method protocols" — Waylandクライアント側リピートとIMEの構造的衝突
- LotusInputMethod/fcitx5-lotus PR #510 — DBusフロントエンドでもGTK4アプリでcommit/forward非同期経路差の実例
- wezterm/wezterm#1772 — WezTermのtext-input-v3対応状況（2022年成立）
- sway/wlrootsの`WLR_BACKENDS=headless`とinput-method-v2/text-input-v3対応（web検索、実機未検証）

### Tertiary (LOW confidence — 断定に使わない仮説）
- Hyprland上のInputMethodRelayがcommitを無言破棄する構造が実際に本プロジェクトの再現条件で発火しているかは未検証（未検証の仮説として明示）
- Mozc/Anthy/libkkc等preeditベースIMEのBackSpace・学習優先度の一般的慣習（ソース未確認、一般知識）
- Alacritty issue #6644/#6313/#5065（web検索要約、一次ソース全文未読了）

---
*Research completed: 2026-09-27*
*Ready for roadmap: yes*
