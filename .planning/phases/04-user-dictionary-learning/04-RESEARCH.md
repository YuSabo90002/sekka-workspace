# Phase 4: ユーザー辞書・学習機能検証 - Research

**Researched:** 2026-09-26
**Domain:** fcitx5アドオンのライフサイクル（save/unload）、sledのCAS更新、隔離E2Eハーネスの再起動対応
**Confidence:** HIGH（5つの未確認点すべてを実際のソース読了・自セッションでの確認で解消。実機での動的確認（strace/mtime）は未実施であり、その旨を明記する）

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

決定番号は Phase 03.1 の D-97 から継続する（D-98 以降）。

- **D-98（保存タイミングは実測を見てから決める）:** Phase 4 の最初の作業は「現状のまま」fcitx5を再起動して学習が残るかを隔離環境で実測することである。その結果を見てから、明示保存の形を次の3案から選ぶ：①本家準拠（`record_selection`直後に`db.flush()`）、②`save()`フックのみ（`SekkaEngine::save()`をoverride）、③ハイブリッド（既定フラッシュ＋`save()`override＋辞書リロード直前の明示flush）。Reversibility: reversible。
- **D-99（自動E2Eを本体とし、実GUI UATを1回加える）:** pytestのE2E（`test_command`の3層目）に再起動テストを書く。加えて実WaylandでのUATを1回行う。必要な前提工事: `e2e/conftest.py:785`の`sekka_session_factory`「1テストにつき1回」assertを開ける。Reversibility: reversible。
- **D-100（gracefulは合否、SIGKILLは記録のみ）:** 合否に含めるのは`fcitx5 -r`とSIGTERM→終了待ち→再起動の2つ。SIGKILLは別テストで記録するのみで合否に含めない。Reversibility: reversible。
- **D-101（SC2はダンプ手段を足して中身で検証する）:** `sekka-dict-tool`に`dump`サブコマンド（または小さな検査用バイナリ）を足し、fcitx5終了後の`user-dict.db`を開いて「読み→語→頻度」を直接確かめる。Reversibility: reversible。
- **D-102（戻り値を生かし、C++側はログのみ）:** `sekka_context_save_dictionaries()`は実際の成否を返す（0=成功/非0=エラー）。C++側は非0を`FCITX_WARN`に出すだけで入力は止めない。Reversibility: reversible。
- **D-103（lost updateはsledの`fetch_and_update`で原子化する）:** `UserDict::record_selection`のread-modify-writeをCASベースのリトライで1つの原子操作にまとめる。読み単位のMutex案は不採用。Reversibility: reversible。落としてはいけないもの: `roman_index`（D-73）と`symspell_index`（D-95）への増分追加フック2本。

### Claude's Discretion

- D-99のfixture工事の具体的な形（`sekka_session_factory`のassertを外すか、再起動専用の新fixtureを足すか、`fcitx5_launcher`を直接使うか）
- 再起動E2Eをミニ辞書（`mini_dict_db`）とフル辞書（`fulldict_db`）のどちらで回すか
- D-101のダンプ手段の形（`sekka-dict-tool dump`か専用バイナリか）と出力フォーマット
- D-103の`fetch_and_update`のクロージャ内でシリアライズ失敗をどう扱うか
- SC1（繰り返し選択で上位表示）の実機検証の範囲。両機構（`sort_candidates`経由と辞書リスト順経由）を実機で見るか片方をRustテストに委ねるかは実装側の判断でよい
- テスト名・テスト配置の細部（言語ポリシーは日本語のまま）

### Deferred Ideas (OUT OF SCOPE)

- 保存タイミングの最終決定（①②③の選択）— D-98により実測タスクの後に置く
- 保存失敗のユーザー通知 — D-102でログのみと決定。notifications連携はFR-009/Phase 5
- 本家のMRU丸ごと上書き方式への統一 — D-40で疎オーバーレイ維持と決定済み、Phase 4で揃えない
- 分岐4/6での明示的な学習優先ソート — D-38で2機構併存を是とする
- `sled::Db`の明示的な`close()` — `Dictionary`トレイトへの`close()`追加は本フェーズのスコープ外
- 設定APIのスタブ（`sekka_context_set_trigger_key()`/`sekka_context_set_fuzzy_threshold()`）— Phase 5
- 辞書エラー・保存失敗のユーザーへの通知（notificationsアドオン経由）— FR-009/Phase 5
- RSS 20MB制約の解釈確定 — Phase 5
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FR-012 | ユーザーの候補選択をユーザー辞書に記録し、選択頻度の高い候補を優先提示する | 記録配線自体はPhase 01.4で完了済み。本研究は「lost update」（D-103、下記Code Examples）と、SC1実機検証の範囲確認（Claude's Discretion）に必要な情報を提供する |
| FR-013 | ユーザー辞書はファイルに永続化し、fcitx5再起動後も学習データを保持する | 本研究の中心。D-98(a)の所有権グラフの確定（下記「D-98(a) 所有権グラフの確定」節）、fcitx5 5.1.16の`save()`/`unload()`呼び出し経路の確定（下記「fcitx5のsave/unloadフック経路」節）、D-99のfixture工事の具体案（下記「D-99: `sekka_session_factory`の1テスト1起動制限を開ける」節）を提供する |
</phase_requirements>

## Summary

Phase 4はほぼ「検証フェーズ」であり、新規実装は3箇所に限定される：(1) `sekka_context_save_dictionaries()`への実効付与（D-102）、(2) `record_selection`のCAS原子化（D-103）、(3) `sekka-dict-tool dump`サブコマンド（D-101）。CONTEXT.mdが「未確認」と明記した5点はすべて本セッションでソースを直読・実測可能な形で解消した。

もっとも重要な発見は **D-98(a) の所有権グラフが、当初の懸念とは逆に「安全」側で確定した**ことである。`fcitx5-sekka/src/sekka.cpp`と`libsekka/src/capi.rs`を突き合わせると、`SekkaEngine`が保持する`SekkaDictionaryFfi`（Box）と各`SekkaState`が保持する`SekkaContextFfi`内部の`Arc<dyn Dictionary>`クローンは別個の参照である。fcitx5 5.1.16（**本プロジェクトのflake.nixが実際にピン留めしているバージョン。CONTEXT.mdが引用する5.1.19ではない**——下記「重要な訂正」参照）の`Instance::~Instance()`は`icManager_.finalize()`を`addonManager_.unload()`より**先に**呼ぶ。`finalize()`は全`InputContext`を同期的に`delete`し、これが各`SekkaState`（`InputContextProperty`）のデストラクタを連鎖させ、`sekka_context_free`経由で各コンテキストの`Arc`クローンを先に落とす。その後`addonManager_.unload()`が`SekkaEngine`を破棄し、`closeDictionaries()`が最後の`Arc`を落として`UserDict`（ひいては`sled::Db`）を実際にDropする。**つまりgraceful shutdownの経路では、`Instance`のデストラクタが最後まで走りさえすれば、sledのDropフラッシュは確実に発火する。** 未確認だったのは「発火するか」ではなく「`Instance`のデストラクタが本当にfcitx5 -r / SIGTERMの経路で走るか」であり、これも`main.cpp`・`dbusmodule.cpp`のソースで裏取りした（後述）。

2つ目の重要な発見は、sledの`fetch_and_update`のクロージャに`None`を返すと**キーが削除される**という罠である（D-103の実装で確実に踏む）。シリアライズ失敗時に安易に`None`を返すと学習データそのものが消える。

3つ目は、sledの排他ロック（`fs2::FileExt::try_lock_exclusive`、非ブロッキング）が**常に**有効であり（sekkaは`testing`フィーチャを有効化していない）、`sekka-dict-tool dump`は fcitx5 プロセスが同じ`user-dict.db`を開いている間は原理的に開けないことを確定した（D-101の制約として計画に明記が必要）。

**重要な訂正（CONTEXT.mdへ）:** CONTEXT.mdの「fcitx5側のAPI」節は「行番号はfcitx5-5.1.19の公開ヘッダ」と明記しているが、本プロジェクトの`flake.nix`（54行目 `fcitx5`）がピン留めするnixpkgsは**5.1.16**である。`pkg-config --modversion Fcitx5Core`は`5.1.16`を返し、`sekka-fcitx5`は実際に`/nix/store/.../fcitx5-5.1.16/include/...`のヘッダでコンパイルされ、e2eテストも`command -v fcitx5`が指す同じ5.1.16バイナリで動く。システムには別途home-manager管理の5.1.19（ユーザーの実デスクトップ用、`hm_fcitx5profile`由来）も存在するが、これはビルド・E2Eには使われない。本セッションで5.1.16タグの該当ソース（`instance.cpp`/`addonmanager.cpp`/`inputcontextmanager.cpp`/`dbusmodule.cpp`/`globalconfig.cpp`）を直接fetchして5.1.19タグと突き合わせたところ、本研究が依拠する箇所（デストラクタの呼び出し順序、`AddonManager::unload`/`saveAll`、`InputContextManager::finalize`、D-Bus名交代ウォッチャ）はバイト単位で同一だった。したがって**結論には影響しない**が、今後このフェーズ・後続フェーズでfcitx5の行番号を引用する際は5.1.16タグを一次情報として使うこと。

**Primary recommendation:** D-98は③ハイブリッド案（sledの既定フラッシュに任せつつ、`SekkaEngine::save()`をoverrideしてidle saveタイマー・fcitx5終了時・`reloadDictionaries()`直前に明示`flush()`を挟む）を推奨する。理由：グレースフルシャットダウンでは所有権グラフの検証によりDropフラッシュだけで十分だが、fcitx5のidle saveタイマー既定間隔は30分（後述）であり、これに頼るだけでは「頻繁に確定するが一度もfcitx5を終了しないセッション」で学習が長時間ディスクに落ちない窓ができる。`sekka_context_save_dictionaries()`への実効付与（D-102）と`SekkaEngine::save()`のoverrideは同じ実装（`UserDict::save()`を呼ぶ）を指すため、両者を1つの経路に統一できる。

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| 選択頻度の記録（record_selection） | API/Backend（libsekka Rust） | — | 既にPhase 01.4で`SekkaContext::flush_last_commit`から配線済み。Phase 4はCAS原子化のみ |
| ディスクへの永続化タイミング制御 | API/Backend（libsekka Rust） | Frontend統合層（fcitx5-sekka C++） | `UserDict::save()`はRust側に実装済み。「いつ呼ぶか」の判断（idle save/終了時/reload前）はfcitx5のアドオンライフサイクルフック（C++側）が握る |
| fcitx5アドオンのライフサイクル（save/unload） | Frontend統合層（fcitx5-sekka C++） | — | `AddonInstance::save()`のoverrideとdestructorの責務。fcitx5コアが持つ既存の仕組みに乗るだけで、独自の永続化スケジューラを作らない |
| 再起動後の検証（E2E/UAT） | 検証層（e2e/pytest + 実機Wayland UAT） | — | プロセス境界を跨ぐ検証はDB/API層のユニットテストでは代替できない |
| ダンプツール（SC2の検証手段） | CLIツール（libsekka/bin） | — | 別プロセスからの読み取り専用アクセス。fcitx5・libsekkaいずれの実行時パスにも影響しない独立ツール |

## Standard Stack

本フェーズは新規の外部パッケージを導入しない。既存の`sled = "0.34"`（`fs2`は`sled`の推移的依存としてCargo.lockに既に存在、バージョン0.4.3）をそのまま使う。fcitx5側もアドオンAPI（`AddonInstance::save()`）を使うのみで、新規モジュール追加はない。

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `fetch_and_update`によるCAS原子化（D-103が既に選定） | 読み単位のMutex（`HashMap<String, Mutex<()>>`等） | D-103の決定どおり不採用。ロック表自体の寿命管理（いつエントリを消すか）が必要になり、sledが想定する「値そのものに原子操作を持たせる」設計から外れる |
| `sled::Db::flush()`（同期・全木フラッシュ） | `flush_async()`（非同期） | `record_selection`はFFI境界を越える同期呼び出し内で完結する必要があり、非同期化はcapi.rsの契約（`int`を即座に返す）と相性が悪い。同期`flush()`のまま据え置く |

## Package Legitimacy Audit

本フェーズは新規の外部クレート・パッケージを一切追加しない（`sled`は既存依存の再利用、`fs2`はsledの既存の推移的依存）。したがってPackage Legitimacy Gateの対象パッケージはない。

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### D-98(a) 所有権グラフの確定（未確認点1の解消）

CONTEXT.mdが懸念していたのは「`SekkaState`が保持する`SekkaContextFfi*`の中の`Vec<Arc<dyn Dictionary>>`も同じ`UserDict`を握っているため、`sekka_free_dictionary`が参照カウントを1つ落としても`sled::Db`はDropされないかもしれない」という点である。ソースを直読して確定した所有権グラフは次のとおり：

```
SekkaEngine (C++, fcitx5-sekka/src/sekka.h)
 └─ userDict_: SekkaDictionaryFfi* ──┐
                                      │ Box<SekkaDictionaryFfi { dict: Arc<dyn Dictionary> }>
                                      │ （libsekka/src/capi.rs:224-226、sekka_user_dict_new内でArc::new）
                                      ▼
                                  Arc強参照カウント = 1（エンジン自身の所有分）

各 SekkaState (C++, InputContextProperty、InputContextの数だけ存在)
 └─ ctx_: SekkaContextFfi* ──┐
                              │ SekkaContextFfi { ctx: SekkaContext { dictionaries: Vec<Arc<dyn Dictionary>> } }
                              │ sekka_context_set_dictionaries内で Arc::clone（capi.rs:699-701）
                              ▼
                          Arc強参照カウント += 1（コンテキストごとに1つずつ増える）
```

`sekka_context_set_dictionaries`（`libsekka/src/capi.rs:689-729`）は`Arc::clone(unsafe { &(*p).dict })`でクローンを作り、`ctx.ctx.set_dictionaries(dict_list)`へ渡す [VERIFIED: libsekka/src/capi.rs:699-701（本セッションでRead）] `let dict_list = dict_ptrs.iter().filter(|p| !p.is_null()).map(|&p| Arc::clone(unsafe { &(*p).dict })).collect();`。つまり`SekkaEngine`の`Box<SekkaDictionaryFfi>`と各`SekkaState`の`Arc`クローンは独立した強参照であり、`sekka_free_dictionary`（`closeDictionaries()`が呼ぶ、`capi.rs:659-667`）は**エンジン自身が持つ1本**を落とすだけである。

破棄順序は`fcitx5-sekka/src/sekka.cpp`から直接読める：

- `SekkaEngine::~SekkaEngine()`（`sekka.cpp:182`）: `{ closeDictionaries(); }` — `masterDict_`/`userDict_`それぞれに`sekka_free_dictionary`を呼ぶだけ [VERIFIED: fcitx5-sekka/src/sekka.cpp:182,338-347（本セッションでRead）]
- `SekkaState::~SekkaState()`（`sekka.cpp:34-39`）: `if (ctx_) { sekka_context_free(ctx_); ctx_ = nullptr; }` [VERIFIED: fcitx5-sekka/src/sekka.cpp:34-39（本セッションでRead）] — `sekka_context_free`は`SekkaContextFfi`（＝`SekkaContext`＝`dictionaries: Vec<Arc<...>>`）をまるごとdropし、そのコンテキスト分のArcクローンを1つ落とす

したがって「`sled::Db`が実際にDropされる」ためには、**すべての`SekkaState`が先に破棄され、その後`SekkaEngine`が破棄される**必要がある。fcitx5 5.1.16（本プロジェクトが実際にビルド・テストするバージョン。上記Summary「重要な訂正」参照）の`Instance::~Instance()`はまさにこの順序を保証している：

```cpp
// fcitx5 5.1.16 src/lib/fcitx/instance.cpp:1261-1267（本セッションでcurl取得・Read）
Instance::~Instance() {
    FCITX_D();
    d->icManager_.finalize();     // ← 全 InputContext（＝全 SekkaState）を先に破棄
    d->addonManager_.unload();    // ← その後 SekkaEngine を破棄
    d->notifications_ = nullptr;
    d->icManager_.setInstance(nullptr);
}
```

[VERIFIED: fcitx5 5.1.16 src/lib/fcitx/instance.cpp:1261-1267（本セッションで`curl https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx/instance.cpp`により取得・grep確認）]

`icManager_.finalize()`が本当に全`InputContext`を同期的に破棄するかも確認した：

```cpp
// fcitx5 5.1.16 src/lib/fcitx/inputcontextmanager.cpp:296-302
void InputContextManager::finalize() {
    FCITX_D();
    d->finalized_ = true;
    d->dummyInputContext_.reset();
    while (!d->inputContexts_.empty()) {
        delete &d->inputContexts_.front();
    }
}
```

[VERIFIED: fcitx5 5.1.16 src/lib/fcitx/inputcontextmanager.cpp:296-302（本セッションでcurl取得・Read）] — `delete`によりInputContextのデストラクタが走り、そこに紐づく`InputContextProperty`（＝`SekkaState`）のデストラクタも連鎖する（fcitx5コアの`InputContextProperty`ライフサイクル契約。`SekkaState::~SekkaState()`が`sekka_context_free`を呼ぶことは既に確認済み）。

`addonManager_.unload()`が実際に`SekkaEngine`のデストラクタを走らせることも確認した：

```cpp
// fcitx5 5.1.16 src/lib/fcitx/addonmanager.cpp:297-312
void AddonManager::unload() {
    FCITX_D();
    if (d->unloading_) { return; }
    d->unloading_ = true;
    for (auto iter = d->loadOrder_.rbegin(), end = d->loadOrder_.rend();
         iter != end; iter++) {
        FCITX_INFO() << "Unloading addon " << *iter;
        d->addons_.erase(*iter);   // ← unique_ptr<Addon>が消え、AddonInstance（SekkaEngine）が破棄される
    }
    d->loadOrder_.clear();
    d->requested_.clear();
    d->unloading_ = false;
}
```

[VERIFIED: fcitx5 5.1.16 src/lib/fcitx/addonmanager.cpp:297-312（本セッションでcurl取得・Read）]

**結論（D-98(a)解消）:** `Instance`のデストラクタが最後まで走る経路（＝プロセスがgracefulに終了する経路）では、`icManager_.finalize()` → 各`SekkaState`のArcクローンが先に落ちる → `addonManager_.unload()` → `SekkaEngine`が最後のArcを落とす、という順序が**構造的に保証されている**。CONTEXT.mdが懸念した「状態側が握ったままDropが起きない」という事態は、`Instance`のデストラクタが走る限り発生しない。残る論点は「`Instance`のデストラクタが`fcitx5 -r`/SIGTERMの経路で本当に走るか」であり、これは次節で確定した。

### fcitx5のsave/unloadフック経路（未確認点2の解消）

CONTEXT.mdは`AddonInstance::save()`（`addoninstance.h:85`）がいつ呼ばれるか、特に`fcitx5 -r`で置き換えられる**側**（古いプロセス）がsave/正常終了の経路を通るかを未確認としていた。`main.cpp`・`dbusmodule.cpp`・`instance.cpp`を直読して確定した：

**1. プロセスの入り口・出口（`main()`）:**

```cpp
// fcitx5 5.1.19 src/server/main.cpp（本セッションでcurl取得。5.1.16との差分は本節の結論に無関係な範囲のみ）
try {
    Instance instance(argc, argv);   // スタック変数（ヒープではない）
    instance.setBinaryMode();
    instance.setSignalPipe(selfPipe[0]);
    instance.addonManager().registerDefaultLoader(&getStaticAddon());
    ret = instance.exec();           // イベントループ。exit()が呼ばれるまでブロック
    restart = instance.isRestartRequested();
    canRestart = instance.canRestart();
} catch (...) { ... }
// ↑ tryブロックの閉じ括弧でinstanceがスコープを抜け、~Instance()が同期的に走る
if (restart && canRestart) { ... }
return ret;
```

[VERIFIED: fcitx5 src/server/main.cpp（本セッションで`curl https://raw.githubusercontent.com/fcitx/fcitx5/5.1.19/src/server/main.cpp`により取得・確認）] `instance`は`try`ブロック内のローカル変数（スタック確保）であり、`instance.exec()`が戻った直後、`if (restart && canRestart)`より**前**（tryブロックの閉じ括弧）で`~Instance()`が確実に走る。

**2. `fcitx5 -r`（`--replace`）が古いプロセスを終了させる経路:**

```cpp
// fcitx5 5.1.16 src/modules/dbus/dbusmodule.cpp:807-844
Flags<RequestNameFlag> requestFlag = instance->canRestart()
                                         ? RequestNameFlag::AllowReplacement
                                         : RequestNameFlag::None;
if (instance_->willTryReplace()) {
    requestFlag |= RequestNameFlag::ReplaceExisting;   // -r 指定時
}
...
if (!bus_->requestName(FCITX_DBUS_SERVICE, requestFlag)) {
    instance_->exit();
    throw std::runtime_error(...);
}
...
selfWatcher_ = serviceWatcher_->watchService(
    FCITX_DBUS_SERVICE, [uniqueName, instance](const std::string &service,
                                               const std::string &oldName,
                                               const std::string &newName) {
        FCITX_INFO() << "Service name change: " << service << " " << oldName << " " << newName;
        if (newName != uniqueName) {
            instance->exit();   // ← 古い側：自分のuniqueNameでなくなったら exit()
        }
    });
```

[VERIFIED: fcitx5 5.1.16 src/modules/dbus/dbusmodule.cpp:807-844（本セッションでcurl取得・Read。5.1.19と行内容一致を確認）]

古いプロセスは自身が登録した`org.fcitx.Fcitx5`のD-Bus所有者監視（`watchService`）を持っており、新しいプロセスが`ReplaceExisting`で名前を奪うと、この監視コールバックが発火して**古いプロセス自身が`instance->exit()`を呼ぶ**。つまり`fcitx5 -r`の「置き換えられる側」は強制killされるのではなく、**通常の`Instance::exit()`経路**（後述）を通る。

**3. `Instance::exit()`から`~Instance()`まで:**

```cpp
// fcitx5 5.1.16 src/lib/fcitx/instance.cpp:1993-1999
void Instance::exit(int exitCode) {
    FCITX_D();
    d->exit_ = true;
    d->exitCode_ = exitCode;
    if (d->running_) {
        d->eventLoop_.exit();   // イベントループを終了させる
    }
}
```

`eventLoop_.exit()`により`exec()`内の`eventLoop().exec()`が戻り、`Instance::exec()`が呼び出し元（`main()`）へ`return`する。`main()`側では前述のとおり`instance`のスコープが尽きて`~Instance()`が走る。SIGTERMも同様に`handleSignal()`（`signo == SIGTERM`）→`exit()`を呼ぶため、同じ経路をたどる [VERIFIED: fcitx5 5.1.16 src/lib/fcitx/instance.cpp（`handleSignal`実装、本セッションでRead）]。

**4. `save()`自体の呼び出し元（`AddonInstance::save()`が実際に呼ばれる箇所）:**

```cpp
// fcitx5 5.1.16 src/lib/fcitx/instance.cpp:1935-1941
void Instance::save() {
    FCITX_D();
    d->idleStartTimestamp_ = now(CLOCK_MONOTONIC);
    d->imManager_.save();
    d->addonManager_.saveAll();   // ← 全アドオンのAddonInstance::save()を呼ぶ
}
```

`Instance::save()`は3箇所から呼ばれる：
- **idle saveタイマー**（`periodicalSave_`。既定`AutoSavePeriod=30`分、`globalconfig.cpp:239-243` [VERIFIED: fcitx5 5.1.16 src/lib/fcitx/globalconfig.cpp:239-243（本セッションでcurl取得・Read）] `autoSavePeriod{this, "AutoSavePeriod", _("Interval of saving user data in minutes"), 30, IntConstrain(0, 1440)}`。1分ごとにアイドル時間をチェックし、アイドルが続けば`save()`を呼んで次の30分間隔をセットし直す仕組み）
- **`exitEvent_`**（イベントループのexit event。`instance.cpp:1468-1472`: `d->exitEvent_ = d->eventLoop_.addExitEvent([this](EventSource *) { FCITX_DEBUG() << "Running save..."; save(); return false; });` — `eventLoop_.exit()`が呼ばれてループが実際に止まる**前**に発火する、fcitx5のイベントループ機構上のフック）
- 手動の`SetLogRule`等と同じ経路にある`DBusModule`の`Save`メソッド（D-Bus経由の明示保存要求。本フェーズでは使わない）

**結論（未確認点2の解消）:** `fcitx5 -r`で置き換えられる側は「強制終了」ではなく、D-Bus名監視 → `instance->exit()` → イベントループ終了 → `exitEvent_`（`save()`呼び出し）→ `main()`のtryブロックを抜ける → `~Instance()`（`icManager_.finalize()` → `addonManager_.unload()`）という**正規の終了シーケンス**を通る。`SekkaEngine::save()`をoverrideしていなくても、`~Instance()`の破棄順序だけでsledのDropフラッシュは発火する（前節）。overrideする価値は「`~Instance()`を待たず、より早いタイミング（idle save/明示save要求）で確実にflushしたい」場合にある。

### D-99: `sekka_session_factory`の1テスト1起動制限を開ける（未確認点4の解消）

`fcitx5_launcher`（`e2e/conftest.py:603-698`）自体は複数回呼べる構造になっている（`stack.callback(_terminate_process, proc, ...)`を呼び出しごとに積むだけで、単発呼び出しを強制するガードは無い）。制限は`sekka_session_factory`（`:751-820`）の`nonlocal called`ガード1本だけである：

```python
# e2e/conftest.py:783-785（本セッションでRead）
nonlocal called
assert not called, "sekka_session_factory は1テストにつき1回しか呼べません"
called = True
```

`sekka_session_factory`は`fcitx5_launcher`呼び出しに加えて、DBus接続・`CreateInputContext`・`SetCapability`・`FocusIn`・`queue.clear()`という「セッション組み立て」ロジックを1回分だけ持っている（`:790-813`）。これをそのまま2回呼べるようにするのではなく、**セッション組み立て部分を独立ヘルパーへ切り出し、再起動用の新規フィクスチャから2回呼ぶ**形を推奨する（`sekka_session_factory`自体の1回制限は変えない。他のテストの前提を壊さないため）：

```python
def _attach_sekka_session(isolated_env, stack, proc, log_path, *, dict_path):
    """DBus接続からFocusInまでを済ませ、SekkaSessionを返す（sekka_session_factory
    の :790-813 を再利用可能な形に切り出したもの）。"""
    bus_address = isolated_env["DBUS_SESSION_BUS_ADDRESS"]
    conn = open_dbus_connection(bus=bus_address)
    stack.callback(conn.close)
    ic_path = create_input_context(conn, "sekka-e2e-test")
    addr = ic_addr(ic_path)
    rule = match_rule_for(ic_path)
    queue = stack.enter_context(conn.filter(rule, bufsize=64))
    conn.send_and_get_reply(new_method_call(addr, "SetCapability", "t", (CAPS_FOR_E2E,)))
    conn.send_and_get_reply(new_method_call(addr, "FocusIn", "", ()))
    queue.clear()
    return SekkaSession(conn=conn, addr=addr, queue=queue, proc=proc,
                        dict_path=dict_path, log_path=log_path)


@pytest.fixture()
def sekka_restart_session_factory(isolated_env, fcitx5_launcher):
    """同一 user_dict_path で複数回 fcitx5 を起動し、その都度 SekkaSession を返す
    ファクトリ。D-99: sekka_session_factory の1回制限を迂回するために新設する。
    """
    stack = contextlib.ExitStack()

    def _factory(*, dict_path, user_dict_path, extra_args: tuple = (),
                 launch_prefix: tuple = (), startup_timeout: float = 10.0):
        proc, log_path = fcitx5_launcher(
            dict_path=dict_path, user_dict_path=user_dict_path,
            launch_prefix=launch_prefix, startup_timeout=startup_timeout,
            extra_args=extra_args,
        )
        return _attach_sekka_session(isolated_env, stack, proc, log_path, dict_path=dict_path)

    try:
        yield _factory
    finally:
        stack.close()
```

`fcitx5_launcher`の`_launch`（`:632-680`）には現状argvを拡張する口が無いため、`extra_args: tuple = ()`を追加し、`"-D"`の後ろに展開する必要がある（`fcitx5 -r`のテストで`extra_args=("-r",)`を渡すため）。**この変更は追加専用（デフォルト値`()`で既存呼び出しはすべて無変更で通る）であり、03-REVIEW.md CR-01が修正した「起動ロジックの二重化」を再発させない**（新フィクスチャは`fcitx5_launcher`を呼ぶだけで、起動そのものを再実装しない）。

再起動テストの具体的な流れ（graceful SIGTERM案、D-100①）：

```python
def test_学習が再起動後も保持される(sekka_restart_session_factory, mini_dict_db, isolated_home):
    user_dict_path = isolated_home / ".local/share/sekka/user-dict-restart.db"
    session1 = sekka_restart_session_factory(dict_path=mini_dict_db, user_dict_path=user_dict_path)
    # ... 候補選択で学習させる（session1経由でキー送信） ...
    _terminate_process(session1.proc, name="fcitx5-restart-1", log_path=session1.log_path)
    session2 = sekka_restart_session_factory(dict_path=mini_dict_db, user_dict_path=user_dict_path)
    # ... 同じ読みを変換し、先頭候補が学習済みの語であることを確認 ...
```

`fcitx5 -r`案（D-100②）は`session1`をterminateせず、`extra_args=("-r",)`で`session2`を起動する。前節の確認により、古いプロセスは自発的に終了するため、`fcitx5_launcher`内の`_wait_for_fcitx5_name`が新プロセスの名乗りを検出すれば、旧プロセスはその時点までに（またはその直後に）`~Instance()`を通過している。ただし**旧プロセスの終了を明示的に待つコードが無いと、テスト終了時のstack.close()で旧プロセスに対する`_terminate_process`が「既に死んでいるプロセスへの安全なno-op」として働く**ことを確認する必要がある（`_terminate_process`は`proc.poll() is None`で既に終了済みかを判定するため、通常は安全 [VERIFIED: e2e/conftest.py:127-147（本セッションでRead）]）。プランには「`-r`後、旧プロセスの終了を`proc.wait(timeout=...)`等で明示的に待ってからダンプツールを走らせる」ステップを含めること（D-101のsled排他ロックにより、旧プロセスが完全に終了していないとダンプが失敗するため）。

`assert_isolation_invariants`（`:79-115`）は`fcitx5_launcher`の`_launch`内で毎回呼ばれる構造（`:775`）のため、複数回起動しても自動的に毎回検査される。新フィクスチャがこの検査を回避する経路を作らないことを確認済み。

### D-101: ダンプ手段とsledの単一プロセス排他ロック（未確認点5の解消）

`sekka-dict-tool`の`main()`（`bin/sekka-dict-tool.rs:277-360`）は`args[1]`で`"convert"` / `"--help"|"-h"|"help"`のみを`match`しており、追加は`match`アームを1つ増やすだけで済む単純な構造である [VERIFIED: libsekka/bin/sekka-dict-tool.rs:277-360（本セッションでRead）]。`sekka::dictionary::user_dict::UserDict`と`sekka::dictionary::Dictionary`トレイトは`libsekka/src/lib.rs`の`pub mod dictionary;`経由でこのバイナリから利用できる [VERIFIED: libsekka/src/lib.rs:11（本セッションでRead）`pub mod dictionary;`、libsekka/Cargo.toml:12-14（本セッションでRead）`[[bin]]\nname = "sekka-dict-tool"\npath = "bin/sekka-dict-tool.rs"`]。

**sledの単一プロセス排他ロックは常時有効:**

```rust
// sled 0.34.7 src/config.rs:578-606（本セッションでRead）
fn try_lock(&self, file: File) -> Result<File> {
    #[cfg(all(not(miri), any(windows, target_os = "linux", target_os = "macos")))]
    {
        use fs2::FileExt;
        let try_lock = if cfg!(feature = "testing") {
            file.lock_exclusive()       // ブロッキング（testing featureのみ）
        } else {
            file.try_lock_exclusive()   // 非ブロッキング（既定）
        };
        if let Err(e) = try_lock {
            return Err(Error::Io(io::Error::new(
                ErrorKind::Other,
                format!("could not acquire lock on {:?}: {:?}", self.db_path().to_string_lossy(), e),
            )));
        }
    }
    Ok(file)
}
```

`libsekka/Cargo.toml:17`の`sled = "0.34"`は`features`を指定していない（既定フィーチャのみ）ため [VERIFIED: libsekka/Cargo.toml:17（本セッションでRead）]、`testing`フィーチャは無効であり、`try_lock_exclusive()`（非ブロッキングOSアドバイザリロック、Linux上は`flock(LOCK_EX | LOCK_NB)`相当）が常に使われる。**fcitx5プロセスが`user-dict.db`を開いている間、`sekka-dict-tool dump`が同じパスで`sled::open()`しようとすると即座に`Err`を返す。** このエラーは`sled::Error::Io(...)`として伝播し、`UserDict::open`経由で`DictError::BackendError(sled::Error::Io(...))`になる [VERIFIED: libsekka/src/dictionary/mod.rs:68（本セッションでRead）`BackendError(sled::Error)`]。

**結論（D-101の制約）:** `dump`サブコマンドは**fcitx5終了後にのみ動作する**という制約をコードコメント・使い方メッセージ・E2Eテストの実行順序（`_terminate_process`または`-r`後の完全終了待ちの後にダンプを呼ぶ）の両方に明記する必要がある。ロック競合時のエラーメッセージ（`"could not acquire lock on ..."`）はsled側がそのまま出すため、`dump`サブコマンド側で「fcitx5が起動中の可能性があります」等の補足メッセージを追加すると診断性が上がる（Claude's Discretionの範囲）。

`dump`サブコマンドの最小骨格（`Dictionary`トレイトの`prefix_search("")`で全件走査できる。`UserDict::prefix_search`は`db.scan_prefix(prefix.as_bytes())`を使っており空文字列プレフィックスは全キー一致になる [VERIFIED: libsekka/src/dictionary/user_dict.rs:103-119（本セッションでRead）、`for item in self.db.scan_prefix(prefix.as_bytes())`]）:

```rust
"dump" => {
    if args.len() < 3 {
        eprintln!("エラー: ユーザー辞書のパスが指定されていません。");
        process::exit(1);
    }
    let path = &args[2];
    match sekka::dictionary::user_dict::UserDict::open(path) {
        Ok(dict) => match sekka::dictionary::Dictionary::prefix_search(&dict, "") {
            Ok(results) => {
                for (reading, entries) in results {
                    for entry in entries {
                        println!("{}\t{}\t{}", reading, entry.word, entry.frequency);
                    }
                }
            }
            Err(e) => { eprintln!("エラー: {}", e); process::exit(1); }
        },
        Err(e) => {
            eprintln!("エラー: ユーザー辞書を開けません: {}", e);
            eprintln!("（fcitx5がこのファイルを使用中の可能性があります。終了後に再試行してください）");
            process::exit(1);
        }
    }
}
```

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 頻度カウンタの原子的な読み書き | 読み単位のMutex表、独自のリトライループ | `sled::Tree::fetch_and_update`（D-103で既に選定） | sledが提供するCAS一発呼び出し。リトライ・エラーハンドリングの土台が既にテスト済み |
| fcitx5終了時のデータ保存トリガー | 独自のシグナルハンドラ・タイマー | `AddonInstance::save()`のoverride＋fcitx5コアのidle saveタイマー/exitEvent | fcitx5コアが既に終了検知・idle検知を持っている。二重に検知ロジックを作ると`Instance::exit()`系のイベント順序と競合するリスクがある |
| 辞書ファイルの中身の直接検査 | ライブプロセスへのデバッガアタッチ、sledファイルの生バイナリ解析 | `sekka-dict-tool dump`（D-101） | `UserDict`は既にAPIを持っており、それを再利用するCLIツールが最短経路 |

**Key insight:** 本フェーズで「作る」べきものはすべて既存の型・トレイト・fcitx5コアAPIの上に薄く乗るだけで済む。独自の永続化スケジューラや独自ロック機構を作る必要は無い——それを作ろうとした瞬間、fcitx5コア自身が持つidle save/exitEventと二重管理になり、かえって「どちらが実際に保存したか分からない」という診断不能な状態を生む。

## Common Pitfalls

### Pitfall 1: `fetch_and_update`のクロージャが`None`を返すとキーが削除される

**What goes wrong:** `Tree::fetch_and_update<K, V, F>`のシグネチャは`F: FnMut(Option<&[u8]>) -> Option<V>`であり、クロージャの戻り値`None`は「このキーを削除する」という意味を持つ（内部で`compare_and_swap(key, tmp, next)`を呼び、`next: Option<V>` が `None` なら削除としてCASされる）[VERIFIED: sled-0.34.7/src/tree.rs:715-738（本セッションでRead）、`match self.compare_and_swap(key_ref, tmp, next)?`]。JSON serializeに失敗した場合に「変更を諦める」つもりで`None`を返すと、**そのユーザーの学習データそのものが消える**。

**Why it happens:** `Option<V>`という型が「値がない＝削除」という意味を自然に持ってしまうため、「エラーだから変更しない」という意図と型レベルで区別できない。

**How to avoid:** シリアライズ失敗を検出したら、**変更前のバイト列をそのまま`Some(...)`として返す**（実質的なno-op更新。CASは`tmp == next`でも成功する）。エラー自体は外側の`Cell`/`RefCell`等でキャプチャし、`fetch_and_update`の呼び出し後にチェックして`DictError::SerializationError`として呼び出し元へ伝播する。

**Warning signs:** テストで「シリアライズが壊れたら頻度がリセットされる／エントリが消える」という現象が出たら、このパターンを疑う。

### Pitfall 2: `record_selection`内の索引フックをクロージャの外に出す

`roman_index`/`symspell_index`への`insert(reading)`呼び出し（`user_dict.rs:164-171`）は`reading`のみに依存し、書き込まれた`entries`の中身には依存しない。CASリトライで`fetch_and_update`のクロージャが複数回呼ばれても、`MemoryRomanIndex::insert`/`MemorySymSpellIndex::insert`はどちらも「同じ`reading`が既に入っていればpushしない」という重複排除を内部で行っている [VERIFIED: libsekka/src/roman_index.rs:107-123（本セッションでRead）`if !readings.iter().any(|r| r == reading) { readings.push(reading.to_string()); }`、libsekka/src/symspell.rs:90-97（本セッションでRead）同様のパターン] ため、**クロージャ内に置いても実害はない（冪等）**。ただし意図の明確化のため、`fetch_and_update`呼び出しの**外**（CAS成功が確定した後）に1回だけ置くことを推奨する——「索引更新はCASのリトライ回数と無関係な、1回きりの事後処理である」という設計意図をコードで表現できる。

### Pitfall 3: `sekka_session_factory`をそのまま2回呼ぼうとする

`assert not called`を単純に消すと、`sekka_session_factory`の他の全既存呼び出し元（ミニ辞書・フル辞書のE2E多数）が「1テスト1起動」という前提の上に書かれているため、意図せず複数起動を許してしまい、`_write_sekka_conf`が2回目の呼び出しで同じ`xdg_config_home`に対して設定ファイルを上書きする副作用が既存テストに紛れ込む恐れがある。D-99の対応は既存フィクスチャを**変更しない**新設フィクスチャ（本ドキュメント「D-99」節）が安全。

### Pitfall 4: `-r`直後にダンプツールを走らせる

`fcitx5 -r`は非同期のD-Bus名監視で古いプロセスの終了をトリガーするため、`_wait_for_fcitx5_name`が新プロセスの名乗りを検出した時点で旧プロセスがまだ`~Instance()`を完了していない可能性がある。sledの排他ロック（Pitfall前掲）はこの「まだ完全に終了していない」旧プロセスに対しても効くため、`dump`を焦って呼ぶとロック競合で失敗する。旧プロセスの`proc.wait(timeout=...)`（または`psutil`等でのプロセス消滅確認）をダンプ前に挟むこと。

### Pitfall 5: idle saveタイマー（既定30分）だけに頼る

`AutoSavePeriod`の既定値は30分であり [VERIFIED: fcitx5 5.1.16 src/lib/fcitx/globalconfig.cpp:239-243（本セッションでRead）]、E2Eテストの実行時間スケール（数秒〜数十秒）では絶対に発火しない。D-98の③案で「idle saveタイマーに任せる」ことを検証の主軸にしてはならない——E2Eで確認できるのはあくまで「終了時（`~Instance()`のDropフラッシュ、または`save()`override）」の経路のみ。idle saveタイマーの動作そのものはfcitx5コアの既存機能であり、本フェーズでの検証対象外とする。

## Code Examples

### `Dictionary`トレイトへの`save()`追加とUserDictでのoverride

既存の`record_selection`（既定実装は`DictError::ReadOnlyViolation`）と同じパターンで、読み取り専用辞書には無害な既定実装を与える：

```rust
// libsekka/src/dictionary/mod.rs — trait Dictionary への追加案
/// 辞書の保留中の変更をディスクへ確定させる
///
/// 既定実装は読み取り専用辞書向けに何もしない（Ok(())を返す）。
/// 書き込み可能な辞書（UserDict）だけがこれをオーバーライドする。
fn save(&self) -> Result<(), DictError> {
    Ok(())
}
```

```rust
// libsekka/src/dictionary/user_dict.rs — impl Dictionary for UserDict へ追加
fn save(&self) -> Result<(), DictError> {
    // 既存の UserDict::save()（:64-67、self.db.flush()）へ委譲する
    UserDict::save(self)
}
```

### `SekkaContext::save_dictionaries`と`capi.rs`側の実装

`dictionaries`フィールドは`context.rs`内でのみ可視のprivateフィールドのため [VERIFIED: libsekka/src/context.rs:202（本セッションでRead）`dictionaries: Vec<Arc<dyn Dictionary>>,`]、`capi.rs`から直接触れない。`SekkaContext`自身にpublicメソッドを足す：

```rust
// libsekka/src/context.rs — impl SekkaContext への追加案
/// 保持しているすべての辞書へ保存を指示する
///
/// 1つでも失敗すれば最初のエラーを返す（他の辞書への保存は試行し続ける）。
pub fn save_dictionaries(&self) -> Result<(), DictError> {
    let mut first_err = None;
    for dict in &self.dictionaries {
        if let Err(e) = dict.save() {
            if first_err.is_none() {
                first_err = Some(e);
            }
        }
    }
    match first_err {
        Some(e) => Err(e),
        None => Ok(()),
    }
}
```

```rust
// libsekka/src/capi.rs:887 — 既存スタブの置き換え
#[no_mangle]
pub unsafe extern "C" fn sekka_context_save_dictionaries(ctx: *mut SekkaContextFfi) -> c_int {
    if ctx.is_null() {
        return 1;
    }
    catch_unwind(std::panic::AssertUnwindSafe(|| {
        let ctx = unsafe { &*ctx };
        match ctx.ctx.save_dictionaries() {
            Ok(()) => 0,
            Err(_) => 1,
        }
    }))
    .unwrap_or(1)
}
```

（D-102の「戻り値を生かす」契約どおり0/非0を返す。エラー種別の詳細な区別が必要になった場合は将来`sekka_context_save_dictionaries`を`sekka_file_dict_new_with_error`と同じ`out_error`パターンへ拡張できるが、現状の契約書（`libsekka-capi.md:242-243`）は単純な0/非0のみを約束しているため、本フェーズではこの粒度で十分）

### `SekkaEngine::save()`のoverride（D-98③ハイブリッド案）

```cpp
// fcitx5-sekka/src/sekka.h — public: セクションへ追加
void save() override;

// fcitx5-sekka/src/sekka.cpp — reloadConfig()の近く（既存のoverrideパターンに倣う）
void SekkaEngine::save() {
    // 全入力コンテキストではなく、エンジンが保持する辞書ハンドル自身から辞書を
    // 辿る必要はない——各 SekkaState の SekkaContextFfi が同じ Arc をクローンして
    // 保持しているため、どの SekkaContext 経由で save_dictionaries() を呼んでも
    // 実体（sled::Db）は1つに集約される。ただし save_dictionaries() は
    // SekkaContextFfi* を要求するAPIなので、代表として1つの SekkaState から呼ぶ
    // か、あるいは辞書ハンドル自身（masterDict_/userDict_）に対して直接
    // sekka_context_save_dictionaries 相当のAPIを別途用意するかは実装時に選ぶ。
    icManager_->foreachFocused(...);  // 具体形はPlan側で確定
}
```

（このoverrideの具体的な実装形——「代表コンテキスト経由」か「エンジンが持つ辞書ハンドルに直接`save()`を呼ぶ新規FFI関数を足すか」——はClaude's Discretionの範囲。後者（`sekka_dictionary_save(SekkaDictionaryFfi*)`のような辞書ハンドル単位のAPIを新設し、`closeDictionaries()`と対称な`saveDictionaries()`をC++側に足す）の方が、複数`SekkaState`が存在する状況で「どのコンテキスト経由で呼ぶか」という曖昧さを避けられるため望ましい可能性が高い——次節の「Open Questions」参照。**計画で後者に確定済み: `sekka_dictionary_save` を 04-02 Task 1 が新設し、`SekkaEngine::save()` は `userDict_` に対してそれを呼ぶ（04-04 Task 1）。上のコード例の `foreachFocused` 経由は採らない。** Open Questions #1 の `RESOLVED` 行を参照）

### `record_selection`のCAS原子化（D-103）

```rust
// libsekka/src/dictionary/user_dict.rs — record_selection の置き換え案
fn record_selection(&self, reading: &str, word: &str) -> Result<(), DictError> {
    let mut serialize_error: Option<DictError> = None;

    self.db
        .fetch_and_update(reading.as_bytes(), |old: Option<&[u8]>| {
            let mut entries: Vec<DictEntry> = match old {
                Some(bytes) => match serde_json::from_slice(bytes) {
                    Ok(v) => v,
                    Err(e) => {
                        // デシリアライズ失敗: 元のバイト列を変更せずそのまま返す
                        // （Pitfall 1: Noneを返すとキーが削除される）
                        serialize_error = Some(DictError::SerializationError(e.to_string()));
                        return old.map(|b| b.to_vec());
                    }
                },
                None => Vec::new(),
            };

            let mut found = false;
            for entry in entries.iter_mut() {
                if entry.word == word {
                    entry.frequency += 1;
                    found = true;
                    break;
                }
            }
            if !found {
                entries.push(DictEntry::new(word).with_frequency(1));
            }

            match serde_json::to_vec(&entries) {
                Ok(json) => Some(json),
                Err(e) => {
                    serialize_error = Some(DictError::SerializationError(e.to_string()));
                    old.map(|b| b.to_vec())  // 変更前のバイト列を返す（Pitfall 1回避）
                }
            }
        })
        .map_err(DictError::BackendError)?;

    if let Some(e) = serialize_error {
        return Err(e);
    }

    // D-73/D-95のフック（Pitfall 2: CASの外、成功確定後に1回だけ）
    if let Ok(mut idx) = self.roman_index.write() {
        idx.insert(reading);
    }
    if let Ok(mut idx) = self.symspell_index.write() {
        idx.insert(reading);
    }

    Ok(())
}
```

**並行性のリグレッションテスト（Wave 0で必要）:** N個のスレッドが同じ`reading`/`word`で`record_selection`を同時に呼び、最終的な`frequency`が正確に`N`であることを確認するテストが必要。現行の（CAS化前の）実装ではこのテストは`N`未満になるはず（folded todo `record-selection-lost-update`が指摘する現象そのもの）。

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `cargo test`（Rust単体）+ `ctest`（C++、CMake経由）+ `pytest`（Python E2E、`pytest 9.0.2`確認済み） |
| Config file | `.planning/config.json`の`workflow.test_command`（3層を1コマンドで実行） |
| Quick run command | `cd libsekka && cargo test record_selection` （新規テストのみ絞り込み） |
| Full suite command | `(cd libsekka && cargo test) && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest)`（`.planning/config.json`の`workflow.test_command`そのもの [VERIFIED: .planning/config.json（本セッションでRead）]） |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FR-012 | 同時実行下でも選択頻度のインクリメントが失われない（D-103） | unit | `cargo test -p sekka record_selection` （複数スレッド同時記録テストを新設） | ❌ Wave 0 |
| FR-012 | 繰り返し選択した候補が優先表示される（SC1） | unit（既存の`sort_candidates`/`build_candidates`回帰） + 実機UAT1回 | 既存の`cargo test`群＋UAT | 既存テストは存在、実機UAT新規 |
| FR-013 | `sekka_context_save_dictionaries()`が実際にsledをflushし0/非0を正しく返す（D-102） | unit | `cargo test -p sekka save_dictionaries` | ❌ Wave 0 |
| FR-013 | graceful再起動（SIGTERM/`fcitx5 -r`）後も学習が保持される（SC3、D-99/D-100） | e2e | `cd e2e && pytest test_learning_persistence.py -k restart` | ❌ Wave 0（新規ファイル） |
| FR-013 | ユーザー辞書ファイルへ実際に頻度が書かれている（SC2、D-101） | e2e（dumpツール経由） + cargo test（dumpの出力パース） | `cd e2e && pytest test_learning_persistence.py -k dump` | ❌ Wave 0 |
| FR-013 | SIGKILLでの残存状況（記録のみ、合否対象外、D-100） | e2e（xfail/記録専用マーカー） | `cd e2e && pytest test_learning_persistence.py -k sigkill` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `cd libsekka && cargo test`（Rust側の変更が中心のため、最も速いフィードバックループ）
- **Per wave merge:** フルの`workflow.test_command`（3層）
- **Phase gate:** フルスイート緑 + 実機UAT（Wayland、`fcitx5 -r`を実際に実行）1回

### Wave 0 Gaps
- [ ] `libsekka/src/dictionary/user_dict.rs`内のテストモジュールに、並行`record_selection`のlost update回帰テストを追加（D-103、上記Code Examples参照）
- [ ] `libsekka/src/context.rs`または`capi.rs`のテストに、`save_dictionaries`が辞書の`save()`を呼ぶことを確認するモックテストを追加
- [ ] `e2e/test_learning_persistence.py`（新規ファイル）— graceful再起動2種（SIGTERM/`-r`）・SC2のdump検証・SIGKILL記録専用テストをまとめる
- [ ] `e2e/conftest.py`への追加: `fcitx5_launcher`の`_launch`に`extra_args: tuple = ()`パラメータ、`_attach_sekka_session`ヘルパー、`sekka_restart_session_factory`フィクスチャ（上記「D-99」節参照）
- [ ] `libsekka/bin/sekka-dict-tool.rs`への`dump`サブコマンド追加（上記「D-101」節参照）

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V1 Architecture | yes | 本ドキュメントの所有権グラフ確定そのもの（Drop順序の保証） |
| V5 Input Validation | 限定的 | `record_selection`の`word`/`reading`は既にDictionary層の既存経路を通っており、新規の外部入力面は無い |
| V6 Cryptography | no | ユーザー辞書は暗号化しない（`PROJECT.md`の既存スコープ外事項） |
| V7 Error Handling and Logging | yes | D-102（戻り値を生かしログのみ、入力を止めない） |
| V12 File and Resources | yes | sledの排他ロック（D-101の制約）、`user-dict.db`のパーミッション（下記） |

### Known Threat Patterns for fcitx5/libsekka（本フェーズ関連分）

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| `record_selection`の並行read-modify-writeによるlost update | Tampering（データ整合性の破壊、悪意ではなく設計欠陥） | D-103の`fetch_and_update`によるCAS原子化 |
| `fetch_and_update`クロージャが誤って`None`を返し学習データを消す | Tampering（実装バグによる自己データ破壊） | Pitfall 1のパターン厳守（変更前バイト列をSomeで返す） |
| ディスク満杯・読み取り専用FSで`save`が黙って失敗し続ける | Denial of Service（学習機能が静かに無効化） | D-102: 戻り値を捨てずログに残す。ユーザー通知はFR-009/Phase 5の担当と明記済み（本フェーズでは意図的にスコープ外） |
| `user-dict.db`のファイルパーミッションがumask依存（明示的な0600指定なし） | Information Disclosure（同一マシンの他ユーザーが入力履歴を読める可能性。umaskが緩い環境限定） | Phase 01.4以前からの既存状態で、本フェーズはこれを変更するスコープに含まれていない（ROADMAP Phase 4の成功基準に明記なし）。**要確認事項として計画側に申し送り済み**（下記 Open Questions #3 で解決: 04-05 Task 1 が `CONCERNS.md` に記録、コード変更はしない） |
| `sekka-dict-tool dump`の出力が入力履歴を平文でstdoutに出す | Information Disclosure（意図された機能。シェル履歴・ログへの意図しない残留リスク） | 使い方メッセージに「機密性の高い入力を含みうる出力である」旨を明記する程度に留める（デバッグ・検証専用ツールのため、暗号化やアクセス制御はスコープ外） |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `SekkaEngine::save()`のoverride実装形（代表コンテキスト経由 or 辞書ハンドル直接API新設）はどちらでも動作上等価だが、コードの明確さでは辞書ハンドル直接API新設が優る、という評価 | Code Examples「SekkaEngine::save()のoverride」 | 実装時に代表コンテキスト経由を選んだ場合、複数`SekkaState`が同時に存在しない（＝1つも入力コンテキストがフォーカスされていない）瞬間に`save()`が呼ばれると辿る先が無く何もされない可能性がある。辞書ハンドル直接APIならこの問題が起きない |
| A2 | `fcitx5_launcher`の`_launch`に`extra_args`パラメータを追加する変更が、既存のstrace起動（`launch_prefix`利用箇所、03-03由来）と衝突しないという評価 | 「D-99」節 | `launch_prefix`（コマンドの前）と`extra_args`（fcitx5自身の引数の後）は挿入位置が異なるため独立のはずだが、実装時にargv全体を目視確認すること |
| A3 | `Instance::exec()`のスタック変数`instance`が`try`ブロックのスコープを抜ける際に確実に同期的にデストラクトされる（例外・シグナル割り込みで迂回されない）という評価 | 「fcitx5のsave/unloadフック経路」節 | C++の通常のスコープ規則上ほぼ確実だが、`instance.exec()`実行中に`abort()`やクラッシュが起きた場合はデストラクタが走らない。これはSIGKILL相当でありD-100の合否対象外なので実害は無い |

**A1〜A3はいずれも実装方針の評価であり、実測（strace/mtime）を要する事実主張ではない。** D-98(a)本体（Arc所有権グラフとfcitx5デストラクタ順序）は`[VERIFIED]`済みのソース読了であり、Assumptions Logには含めていない——ただし**実機での動的確認は本研究では未実施**であることに注意。この動的確認は 04-01 Task 1 のベースライン実測が担当する（後述 Open Questions #2。計画側で解決済み）。

## Open Questions (RESOLVED)

**本節の3項目は、2026-09-26 の Phase 4 計画作成時にすべて disposition が確定している。**
後続工程はここを未解決の宿題として扱わないこと。各項の末尾の `RESOLVED:` 行が、確定した内容と
その決着がついているプランの参照先である。`What was unclear` は研究時点の記録であり、現在の
未解決事項ではない。

1. **`SekkaEngine::save()`のoverride実装形**
   - What we know: 辞書ハンドル（`masterDict_`/`userDict_`）はエンジンが直接持っている。`Dictionary`トレイトに`save()`を足す設計自体はA1で評価済み
   - What was unclear（研究時点）: 辞書ハンドル単位で直接flushするFFI（例: `sekka_dictionary_save(SekkaDictionaryFfi*)`）を新設するか、既存の`sekka_context_save_dictionaries`を代表コンテキスト経由で呼ぶだけにするか
   - Recommendation（研究時点）: 実装時に選択。契約書（`libsekka-capi.md`）の改訂範囲が変わるため、Plan作成時に確定すること
   - **RESOLVED: 辞書ハンドル直接APIを新設する側で確定（A1 の評価どおり）。** `sekka_dictionary_save(SekkaDictionaryFfi*)` を新設し（04-02 Task 1。`libsekka/src/capi.rs`）、`SekkaEngine::save()` の override は `userDict_` に対してこれを呼ぶ（04-04 Task 1 の (1)(2)。手書き前方宣言の追加を含む）。この override は D-98 の①②③のどれを選んでも共通で実装する（04-04-PLAN.md「Planner reading: D-102 と D-98 の独立性」）。代表コンテキスト経由は採らないため、A1 が挙げた「`SekkaState` が1つも存在しない瞬間に辿る先が無い」問題は構造的に起きない。既存の `sekka_context_save_dictionaries` も 04-02 Task 1 で実効化されるが、`save()` の経路はそちらを通らない。契約書（`libsekka-capi.md`）の改訂は 04-05 Task 1 が担当する

2. **D-98の実測結果次第で①②③のどれを採るか**
   - What we know: グレースフル終了経路ではDropフラッシュだけで十分なことがソース読了で確定した。sledの500ms周期フラッシュも並行して効いている
   - What was unclear（研究時点）: SIGKILL直前500ms窓のデータ欠落が実運用上どの程度気にすべきか（D-100によりSIGKILLは合否対象外だが「記録」は要る）。実機での`fcitx5 -r`実行・ログ・`user-dict.db`のmtime確認は本研究では未実施（コード読了のみ）
   - Recommendation（研究時点）: Phase 4の最初のタスクとして、D-98が指示するとおり「現状のまま」の実測（`FCITX_DEBUG`ログでの`~SekkaEngine`/`~SekkaState`到達確認、または`strace -e trace=file`でsledのflushに伴うfsync呼び出しの検出、または`user-dict.db`のmtime変化の確認）を先に行い、本研究が示した所有権グラフの理論的結論と一致するかを確認すること
   - **RESOLVED: 確定したのは*解決経路*であって、①②③の答えそのものではない。**——**①②③をここで選ばないこと自体が、ユーザーが明示的に下した決定である**（D-98。「discuss で先に決めなかったのはユーザーの明示的な判断（2026-09-26）」と `04-CONTEXT.md` § Deferred Ideas が記録している）。確定した経路: (1) 04-01 Task 1 が `libsekka/` と `fcitx5-sekka/` を1行も変更しないまま、SIGTERM 経路と `fcitx5 -r` 経路それぞれのベースラインを実測し `[D-98ベースライン] 経路=...` の行として残す（上記 Recommendation の実測手順がそのまま採用されている）。(2) その2行と本研究の所有権グラフの結論を材料に、04-01 Task 2 の `checkpoint:decision`（`gate="blocking"`）で**ユーザーが**①②③を選ぶ。(3) 選択は `.planning/phases/04-user-dictionary-learning/04-SAVE-TIMING.md` に `選択: ①` の形の機械可読な1行として記録され、04-04 Task 1 がその行を読んで実装を分岐する。**本研究の Primary recommendation（③）は判断材料であって選択ではなく、研究・計画・実装のいずれの側も①②③をここで確定させてはならない。**

3. **`user-dict.db`のファイルパーミッション（Information Disclosureリスク）**
   - What we know: 明示的な`chmod`/`set_permissions`呼び出しはコード上どこにも無い（umask依存）
   - What was unclear（研究時点）: これがPhase 4のスコープに含まれるべきか（ROADMAP Phase 4の成功基準には明記が無い）
   - Recommendation（研究時点）: Phase 4の計画には含めず、CONCERNS.mdまたはtodoとして記録するに留める（既存のPhase 01.4時点から変わらない状態であり、本フェーズが新規に持ち込む問題ではないため）
   - **RESOLVED: 上記 Recommendation どおり、Phase 4 のスコープに含めないことで確定。** コードは変更しない。04-05 Task 1 が `.planning/codebase/CONCERNS.md` に「User Dictionary File Permissions Depend on umask」の項を新設し、Issue・Files・Impact・「Phase 4 のスコープ外である理由」を記録する（同プランの `T-04-05-04` として Information Disclosure / low / accept を明示済み）。04-01-PLAN.md の `## Flagged assumptions` にも FA-02 として同じ申し送りがある。対応そのものは別途判断する

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| fcitx5（devShellがPATHに置くバイナリ） | E2E実行・実機UAT | ✓ | 5.1.16（`flake.nix`のnixpkgsピン。CONTEXT.mdの5.1.19引用は誤り、上記Summary参照） | — |
| pkg-config Fcitx5Core ヘッダ | fcitx5-sekkaのビルド | ✓ | 5.1.16（`/nix/store/.../fcitx5-5.1.16/include/...`） | — |
| cargo | Rust単体テスト・ビルド | ✓ | 1.96.0-nightly | — |
| ctest | C++テスト | ✓ | 4.1.2 | — |
| pytest | E2E | ✓ | 9.0.2 | — |
| sled（`fs2`推移的依存込み） | ユーザー辞書永続化・ロック | ✓ | 0.34.7（`Cargo.toml`の`sled = "0.34"`、`fs2 = 0.4.3`は`Cargo.lock`で確認） | — |
| home-manager管理のfcitx5 5.1.19（ユーザーの実デスクトップ） | 実機UAT時の隔離対象からの分離のみ（ビルド・E2Eには不使用） | ✓（存在するが無関係） | 5.1.19 | 触れない（MEMORY.md「fcitx5の隔離実行」の既存方針どおり） |

**Missing dependencies with no fallback:** なし
**Missing dependencies with fallback:** なし

## Sources

### Primary (HIGH confidence — 本セッションで直接Read/curl確認)
- `fcitx5-sekka/src/sekka.h` / `sekka.cpp` — `SekkaEngine`/`SekkaState`のライフサイクル、`closeDictionaries`/`applyDictionaries`/`reloadDictionaries`
- `libsekka/src/capi.rs` — `SekkaDictionaryFfi`定義、`sekka_free_dictionary`、`sekka_context_set_dictionaries`（Arc::clone箇所）、`sekka_context_save_dictionaries`スタブ
- `libsekka/src/context.rs` — `SekkaContext`の`dictionaries`フィールド可視性
- `libsekka/src/dictionary/user_dict.rs` — `UserDict::open`/`save`/`record_selection`（CAS化対象の現行実装）
- `libsekka/src/dictionary/mod.rs` — `Dictionary`トレイト定義、`DictError`列挙、`DictEntry`構造体
- `libsekka/src/roman_index.rs` / `libsekka/src/symspell.rs` — `insert`の冪等性
- `libsekka/bin/sekka-dict-tool.rs` — `main()`の`match`構造（`dump`追加の土台）
- `libsekka/Cargo.toml` / `libsekka/src/lib.rs` — `sled`のフィーチャ既定、`dictionary`モジュールの可視性
- `e2e/conftest.py` — `fcitx5_launcher`、`sekka_session_factory`（1テスト1起動assert）、`_terminate_process`、`assert_isolation_invariants`、`SekkaSession`
- `.planning/config.json` — `workflow.test_command`/`build_command`
- `~/.cargo/registry/src/index.crates.io-*/sled-0.34.7/src/tree.rs` — `fetch_and_update`/`compare_and_swap`/`CompareAndSwapError`の完全な実装
- `~/.cargo/registry/src/index.crates.io-*/sled-0.34.7/src/config.rs` — `try_lock`（排他ロックの実装、testing feature分岐）
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx/instance.cpp`（本セッションでcurl取得） — `Instance::~Instance`、`Instance::save`、`Instance::exit`、`exitEvent_`、`periodicalSave_`
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx/addonmanager.cpp`（本セッションでcurl取得） — `AddonManager::unload`/`saveAll`
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx/inputcontextmanager.cpp`（本セッションでcurl取得） — `InputContextManager::finalize`
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/modules/dbus/dbusmodule.cpp`（本セッションでcurl取得） — D-Bus名要求・`ReplaceExisting`・所有者監視による`instance->exit()`
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.16/src/lib/fcitx/globalconfig.cpp`（本セッションでcurl取得） — `AutoSavePeriod`既定値30分
- `https://raw.githubusercontent.com/fcitx/fcitx5/5.1.19/src/server/main.cpp`（本セッションでcurl取得） — `Instance`のスタック確保・`try`ブロックのスコープ
- `pkg-config --modversion Fcitx5Core`／`command -v fcitx5`（本セッションで実行） — 実際にビルド・実行される版が5.1.16であることの確認

### Secondary (MEDIUM confidence)
- 5.1.19タグの上記各ファイルとの`diff`比較（本セッションで実行） — 本研究が依拠する箇所はバイト単位で5.1.16と一致することの確認（周辺の無関係な差分のみ存在）

### Tertiary (LOW confidence)
- なし（本フェーズの調査対象はすべて一次情報の直読で解消できた）

## Metadata

**Confidence breakdown:**
- 所有権グラフ・fcitx5ライフサイクル（D-98(a)、未確認点2）: HIGH — ソース直読・複数バージョンでのクロスチェック済み。ただし実機動的確認（strace/mtime）は未実施
- sledの`fetch_and_update`セマンティクス（D-103）: HIGH — sled 0.34.7ソース直読
- sledの排他ロック・D-101の制約: HIGH — sled 0.34.7ソース直読＋`Cargo.toml`のフィーチャ確認
- E2Eフィクスチャ工事（D-99）: HIGH（設計の実現可能性） / MEDIUM（実装の細部はClaude's Discretion）
- fcitx5バージョン訂正: HIGH — `pkg-config`/`command -v`実行結果とflake.nixの直接確認

**Research date:** 2026-09-26
**Valid until:** 2026-10-26（fcitx5/sledのバージョンが変わらない限り30日。nixpkgs入力が更新されバージョンが変わった場合は本ドキュメントの行番号引用を再確認すること）
