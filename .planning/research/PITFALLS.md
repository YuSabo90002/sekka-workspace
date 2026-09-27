# Pitfalls Research

**Domain:** fcitx5 IME 拡張への機能追加（IME内単語登録モード／Alt素通し転送） — milestone v1.3
**Researched:** 2026-09-27
**Confidence:** MEDIUM（fcitx5公式リポジトリのソース・Issueで裏付けた項目、および本リポジトリのコード直接確認は根拠が強い。本家Sekka側の一次資料が薄い項目・一般的なIME論の項目はLOWと明記）

このドキュメントは v1.3 の2機能（IME内単語登録モード、Alt素通し）を**既存の** fcitx5-sekka / libsekka に追加するときの落とし穴に絞る。ゼロからのIME実装一般論は扱わない。

---

## Critical Pitfalls

### Pitfall 1: 登録コミットが「学習の出口は1箇所」という既存の不変条件を破る

**What goes wrong:**
登録モードの Enter を、既存の確定経路（`SekkaContext::flush_last_commit`、`libsekka/src/context.rs:498`）を通さない**別のコミット出口**として実装してしまう。その結果、通常の確定と登録確定とで学習（頻度記録）の呼び出し回数・タイミングが変わり、二重カウントや記録漏れが起きる。

**Why it happens:**
`ConversionState` は現状 `Input` / `Converting` / `Selecting` の3値（`context.rs:36-45`）で、登録モードはこのどれにも当てはまらない新しい状態になる。「Ctrl-R で入ってEnterで確定してアプリへコミット」という要求を素直に実装しようとすると、登録モード専用の新しい commit 関数をつい書いてしまう。D-34/D-37 が「記録点は確定の唯一の出口1箇所」に置いた設計意図（`.planning/PROJECT.md` Key Decisions）を知らないと、この一枚岩の前提を無意識に破る。

**How to avoid:**
登録モードの Enter も最終的には既存の `flush_last_commit` / `record_selection`（`libsekka/src/dictionary/user_dict.rs:160-232`）を呼ぶ一本の経路に合流させる。登録モードは「確定前にユーザー辞書へ書き込む語を通常と違う方法（Sekkaの変換で組み立てる）で決める」だけの前段階とし、実際の確定・学習・コミットは既存の1箇所に委譲する設計にする。

**Warning signs:**
- `context.rs` に `flush_last_commit` 以外の `commit` 系メソッドが増えている
- 登録モードのテストと通常確定のテストで学習頻度の初期値・増分ロジックが重複している（同じロジックを2箇所に書いている兆候）

**Phase to address:**
IME内登録モードを実装するフェーズ（設計フェーズで真っ先に固めるべき）

---

### Pitfall 2: 登録語の検証漏れ（空・空白・ローマ字残り）

**What goes wrong:**
Ctrl-R を押したときの読みが空（変換対象がまだ何も確定していない preedit 段階での Ctrl-R）だったり、登録モード中に何も入力せず Enter を押して空文字列を登録したり、あるいは登録モード内の Sekka 変換が未確定ローマ字（例: `ny` のような送り仮名の途中）を残したまま Enter で確定してしまうと、`UserDict` に空語・ローマ字混じりの壊れたエントリが永続化される。

**Why it happens:**
`DictEntry::new(word)`（`user_dict.rs:196`）は渡された文字列をそのまま受け取り、空文字列やASCII文字列であることをチェックしない。登録モード内の変換も内部的には同じロマ字バッファ機構を使うため、通常の変換中と同様に「未確定ローマ字が残ったまま次の操作に進む」余地がある。

**How to avoid:**
登録確定（Enter）の直前に、(1) 読みが非空のひらがな列であること、(2) 登録モード内の変換結果が未確定ローマ字を含まないこと（登録モード内で `flush` 相当の処理を先に済ませる）、(3) 組み立てた語が非空であることの3点を確定関数の入口でガードする。ガードに失敗した場合は登録をキャンセルしてEnterを通常のキー入力として扱わない（無言で失敗させない）。

**Warning signs:**
- ユーザー辞書ダンプに空文字列キー・空文字列語のエントリが混じる
- E2Eテストで「preedit が空の状態で Ctrl-R」のケースが用意されていない

**Phase to address:**
IME内登録モードを実装するフェーズ

---

### Pitfall 3: フォーカスアウト・InputContextReset で登録モードの状態が漏れる/固まる

**What goes wrong:**
登録モードに入ったまま別ウィンドウにフォーカスが移動した後、同じ入力欄に戻ってきたときに登録モードの内部状態（読み・組み立て中の語・preedit表示）が残っていたり、逆にfcitx5側からの `InputContextReset`（IME切り替えなど）で中途半端に状態が破棄されてアプリへの部分的な文字列漏れが起きたりする。

**Why it happens:**
既存の `ConversionState` はフォーカス変化やリセットイベントを意識した設計になっていない（そもそも通常の変換は短命なので気づきにくい）。fcitx5本体の他のアドオンは、この種の問題を `InputContextFocusOut` / `InputContextReset` イベントに明示的なリセットコールバックを登録することで解決している。実装例として `fcitx5/src/modules/quickphrase/quickphrase.cpp` は `instance_->watchEvent(EventType::InputContextFocusOut, EventWatcherPhase::Default, reset)` と `EventType::InputContextReset` の両方を購読し、モーダルなバッファ状態をフォーカス変化の度に強制的にクリアしている（fcitx5公式リポジトリ、MEDIUM確信度）。fcitx5-sekka がこの種のイベント購読を持っていない場合、登録モードだけが「フォーカスをまたいで生き残るモーダル状態」になる。

**How to avoid:**
quickphrase と同じパターンで、登録モードに入った時点で `InputContextFocusOut` と `InputContextReset` の両方を購読し、どちらが来ても登録モードを強制終了（preeditもバッファも破棄、アプリへの中途コミットはしない）する。D-155/D-158 で確定文字列の消失原因をアプリ側の反映競合と特定した経緯（`.planning/PROJECT.md` Key Decisions）を踏まえ、モード終了時に半端な文字列を転送しないことを最優先にする。

**Warning signs:**
- 登録モード中に Alt-Tab やマウスクリックで別ウィンドウに切り替えるE2Eケースが無い
- `fcitx5-sekka/src/sekka.cpp` に `InputContextFocusOut` / `InputContextReset` のハンドラが登録モード用に追加されていない

**Phase to address:**
IME内登録モードを実装するフェーズ

---

### Pitfall 4: `record_selection` を経由しない書き込みで、あいまい検索・ローマ字索引が更新されない

**What goes wrong:**
登録した語が、完全一致では出るのにあいまい検索では出ない（またはその逆）。原因は、登録処理が `UserDict::record_selection`（`user_dict.rs:160-232`）を経由せず、`sled::Db` へ直接書き込むような近道を取った場合に起きる。

**Why it happens:**
現行コードのコメントがまさにこの罠を予告している。`user_dict.rs:213-223` は次のように書いている:「D-73/D-95 currently have no observable effect (... libsekka has no word-registration feature, so every user dictionary key also exists in the master dictionary. The structure mirrors upstream as the foundation for a future word-registration feature)」。つまり、ローマ字索引（D-73）とSymSpell索引（D-95）への `insert` フックは**この機能のためにすでに仕込まれている**が、これは `record_selection` 関数の中でのみ呼ばれる（`user_dict.rs:224-229`）。登録処理を新しい `sled` 書き込みパスとして別実装すると、このフックを素通りしてしまい、インメモリの `roman_index` / `symspell_index`（`RwLock` で保持、`UserDict::open` 時に1回だけ全件から構築、`user_dict.rs:53-61`）が更新されない。結果、fcitx5を再起動してユーザー辞書を再読込するまで、登録した語はあいまい検索・ローマ字前方一致に出てこない。

**How to avoid:**
Pitfall 1 と同じ結論に帰着する：登録確定は `record_selection(reading, word)` をそのまま呼ぶ。この関数はCAS方式（`fetch_and_update`）で重複排除・頻度加算・索引更新を1回のトランザクションでまとめて行うよう既に設計されており、新しい語（reading, word の組み合わせが未登録）でも `DictEntry::new(word).with_frequency(1)` として正しく追加される（`user_dict.rs:187-197`）。**この関数を再利用する**ことが、Pitfall 1・4・重複排除の3つを一挙に解決する最短経路であり、逆に新しい書き込み経路を作ることが3つの罠を同時に生む最短経路でもある。

**Warning signs:**
- `dictionary/user_dict.rs` に `record_selection` 以外から `db.insert` や `db.fetch_and_update` を呼ぶ新しい関数が増えている
- 登録直後のあいまい検索テストが「同一プロセス内」でのみ検証されておらず、プロセス再起動を挟まないと通らない

**Phase to address:**
IME内登録モードを実装するフェーズ

---

### Pitfall 5: `sled` の保存タイミング（30分タイマー任せ）に登録を委ねると、強制終了で消える

**What goes wrong:**
ユーザーが手間をかけて Ctrl-R で単語登録したのに、直後にセッションがクラッシュ（fcitx5のOOM kill、Waylandコンポジタのクラッシュ、電源断など正常終了経路を通らない停止）すると、登録した語が消えている。

**Why it happens:**
`sled::Db::flush()` は明示的に呼ばれない限りディスクへの耐久性を保証しない。本プロジェクトの現行実装では、`UserDict::save()`（`user_dict.rs:71-75`、内部で `self.db.flush()`）は `SekkaEngine::save()`（`fcitx5-sekka/src/sekka.cpp:362-370`）から呼ばれ、その `save()` はfcitx5コアの `AddonInstance::save()` フック経由で「シャットダウン時・アイドル保存タイマー（既定 `AutoSavePeriod` 30分）・D-Busからの明示的な保存要求」のいずれかでしか発火しない（`sekka.cpp:350-355` のコメントに明記）。これは既存の「学習」（候補選択の頻度記録）にも同じ露出があり、D-35で「記録の失敗はコミットをブロックしない」として意図的に許容された設計だが、学習は**背景で自動的に起きる**行為であるのに対し、単語登録は**ユーザーが明示的に時間をかけて行う**行為であり、消えたときの体感的な損失がまったく違う。同じ猶予（最大30分、または次回保存まで）を無条件に流用してよいかは要判断。

**How to avoid:**
登録が完了した直後（Enterで確定した直後）に、通常の学習とは別に明示的な `save_dictionaries()` 呼び出し（`context.rs:560`、`capi.rs:1019` の `sekka_context_save_dictionaries`）を追加で発火させるかどうかをこのフェーズの設計判断として明記する。「毎回のCtrl-J確定でも即flushする」設計にはしない（キー入力のたびにディスクI/Oが挟まるのは既存の学習の考え方と矛盾する）が、「明示的な登録操作の直後だけは即flushする」非対称な扱いは合理的であり、既存の30分タイマーとは独立した経路として実装できる。

**Warning signs:**
- 登録直後に `kill -9` でプロセスを落として再起動するテストが無い
- 「登録は成功した」という通知やUIフィードバックはあるのに、実際のディスク書き込みタイミングの検証が無い

**Phase to address:**
IME内登録モードを実装するフェーズ（設計判断は discuss-phase で明示的に決める）

---

### Pitfall 6: Alt素通しの `forwardKey` が、修飾子の状態とキーリリースの扱いでアプリに矛盾した信号を送る

**What goes wrong:**
Alt を押しながら打ったキーを「Alt を外した素のキー」としてアプリへ転送する実装で、(a) キー押下(press)だけ転送してキー解放(release)を転送し忘れる、または逆に解放だけ転送する、(b) 転送するキーの `keysym`/文字コードからは Alt を外したのに、実際にアプリ（あるいはコンポジタ）が見る修飾子の状態ビットには Alt が立ったままになる、のいずれかが起きると、アプリ側でモディファイアが「論理的に押しっぱなし」になったり、押していないはずのキーリピートが起きたりする。

**Why it happens:**
fcitx5の `InputContext::forwardKey` はキーをそのままクライアントへ転送するだけで、転送後にそのキーが自分の入力メソッドを再び通ることはない（fcitx5公式Issue #1692、MEDIUM確信度：`forwardKey` の効果を発行元のアドオン自身が観測できないため、Backspaceで確定文字列を訂正するIME実装ですら別プロセス（uinputデーモン）を必要としたという実例）。また、fcitx5のXIMフロントエンドでは「preedit（本ケースでは変換中の状態）が表示されている間に、印字可能キーのキーリリースイベントを転送すると、`FABRICATED`/`COMPOUND_TEXT` の競合でCJKロケールのクライアントに文字が漏れる」という既知の不具合が報告されている（fcitx5公式Issue #1693、MEDIUM確信度）。Alt素通しは press と release の両方の扱いを対称に設計しないと、この種の非対称な転送漏れ・二重送信を生みやすい。

**How to avoid:**
(1) Alt+key の press と release を必ず対で転送する（片方だけ転送しない）。(2) 転送する `Key` オブジェクトはAltビットを外した状態を明示的に構築し、元のイベントは `filter()`/`accept()` で消費済みとしてマークし、二重配送（元のAlt付きキー＋転送した素のキーの両方がアプリに届く）を避ける。(3) preedit表示中（＝Sekkaの変換中）にAlt+keyが来たときの扱いを固める。Alt素通しは常時有効という要求（PROJECT.md）だが、変換中に割り込むと確定処理と競合しうるので、「変換中のAlt+keyは先に確定してから転送する」のか「変換を中断して転送する」のかを discuss-phase で明示的に決める。

**Warning signs:**
- 転送処理が `isRelease` を見ずに press 相当の処理だけ書かれている
- Alt+key を連打するE2Eケース、あるいはAlt+keyの最中に別のキーが挟まるケースが無い

**Phase to address:**
Alt素通しを実装するフェーズ

---

### Pitfall 7: AltGr（ISO_Level3_Shift）やCtrl+Alt remapとの誤判定、fcitx5コア側のグローバルホットキーとの競合

**What goes wrong:**
「Alt+key を素通しする」判定を modifier ビットのAlt(Mod1)だけで単純に行うと、(a) 一部のキーボードレイアウト・環境設定でCtrl+AltがAltGr(ISO_Level3_Shift相当)として扱われるよう remap されているケースで、ユーザーが意図したAltGr合成入力（欧文アクセント記号など）まで「素通し対象」に巻き込んでしまう可能性がある。(b) fcitx5コア自身がAltを含むグローバルホットキー（既定でグループ切り替えに `Alt+Shift` が割り当てられる環境がある、Unicode入力アドオンの既定は `Ctrl+Shift+Alt+U` など）を、個々の入力メソッドの `keyEvent()` より**先**に処理してしまうため、それらの組み合わせは Sekka の Alt素通しロジックに到達する前にfcitx5コアに消費される。

**Why it happens:**
AltGr自体は多くの環境で `Alt_L`/`Alt_R` とは別の `ISO_Level3_Shift` キーシムとして届くため、Alt判定そのものを誤ることは少ない（fcitx5公式Issue #503・複数のディストリビューションのフォーラム記録、MEDIUM確信度）。しかし、fcitx5のキーボードエンジンが「オプション無しのキーマップでキーコードを再変換する」ことでコンポジタのXKBオプション（例: `ctrl:swapcaps`）と食い違いを起こす既知の不具合（fcitx5公式Issue #1675、MEDIUM確信度）があり、fcitx5内部で見える「Altが押されている」状態が、コンポジタ・アプリ側の実際の解釈と完全に一致する保証はない。またfcitx5のイベント処理順序上、コアのグローバルホットキー処理は入力メソッドアドオンより前段にあるため、「常時有効・例外なし」という設計方針（PROJECT.md）は文字通りには成立しない場面が最初から存在する。

**How to avoid:**
「Alt素通しは常時有効」という要件を、実装時は「Sekkaの `keyEvent()` に到達したAlt+keyはすべて素通しする」という**到達後の**保証として定義し直し、fcitx5コアのグローバルホットキーに先取りされるケースは仕様の対象外（fcitx5本体の設定の問題）として明記する。ドキュメント・UAT記録にもこの限界を明示し、「Alt+Shift や Ctrl+Shift+Alt+U が効かない」という報告が来ても不具合として扱わないようにする。AltGrについては、判定ロジックが `ISO_Level3_Shift` を独立したキーシムとして扱い、Mod1(Alt)ビットのみで判定していることをユニットテストで固定する。

**Warning signs:**
- 「Alt+Shift でグループ切り替えができない」「Ctrl+Alt+U が効かない」という報告を、Alt素通し機能の不具合として調査してしまう
- AltGr配列（独・仏・ポーランド語配列など）でのE2E・実機確認が一度も行われていない

**Phase to address:**
Alt素通しを実装するフェーズ（仕様文書に「到達後保証」であることを明記するのはdiscuss-phase）

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|-----------------|------------------|
| 登録確定を `record_selection` に完全委譲せず、専用の新しい辞書書き込み関数を書く | 登録専用のロジックを1箇所に閉じ込められて見通しが良く見える | Pitfall 1/4 のとおり学習の二重化・索引更新漏れを生む。修正には2箇所の整合性を取り直す作業が要る | 何らかの理由で登録の頻度初期値や重複規則が通常の学習と本質的に異なる場合のみ（v1.3の要求には現時点でその差分は無い） |
| 登録直後は即 `flush` せず、既存の30分タイマー・シャットダウン保存に相乗りする | 実装コストがゼロ（何もしなくていい） | クラッシュで登録した語が消える体験は、暗黙の学習が消えるより心理的コストが高い（Pitfall 5） | プロトタイプ段階、または「登録は失われても良い」とユーザーが明示的に受け入れた場合のみ |
| Alt素通しのE2E検証をDBus層（`ProcessKeyEvent`とforwardKeyの引数確認）だけで済ませ、waylandim経路の実機確認を先送りする | 既存のE2Eハーネス（Wayland無効化）をそのまま使い回せる | 「アプリに実際に届く」ところまでは検証していないため、v1.2のCOMMIT-04と同種の手作業UATが結局必要になる | 一次リリースの範囲を「fcitx5がforwardKeyを正しい引数で呼ぶこと」までに区切り、実機確認をUATの手順書として明示的に別立てする場合 |
| 登録モードの状態を新しい `enum` バリアントとして `ConversionState` に直接足す | 状態遷移の分岐を1箇所（既存のmatch文）に集約でき、コード量が少ない | 既存の `Selecting` 状態向けに書かれた分岐条件と混線しやすく、レビューコスト（IN-01/IN-02のような境界の緩さの再発）が上がる | 登録モードの状態遷移が本当に単純（読み確定→組み立て→Enter/Escの2〜3遷移のみ）であることを設計時に確認できた場合 |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|-----------------|-------------------|
| fcitx5 `InputContext::forwardKey` | 転送したキーが自分の `keyEvent()` に戻ってくると期待して、転送後に状態を更新するロジックを書く | `forwardKey` はfire-and-forgetであり、効果は観測できない（fcitx5公式Issue #1692）という前提で設計する。転送後の状態確定は転送前に済ませておく |
| fcitx5 XIMフロントエンド（レガシーXアプリ・一部のXWayland経由アプリ） | preedit表示中に印字可能キーのキーリリースまで律儀に転送する | Issue #1693 の推奨どおり、変換中は印字可能キーのリリース転送を抑制するか、その挙動が自分のAlt素通し実装と衝突しないか個別に確認する |
| Wayland（waylandim, virtual-keyboardプロトコル） | Altを外した`Key`オブジェクトを作れば転送先のコンポジタも正しく解釈すると仮定する | コンポジタは生のキーコード列から修飾子状態を追跡するため、`keysym`/状態ビットだけを書き換えてもキーコードが元のままだと期待通りに解釈されない場合がある（fcitx5-osk実装の既知の回避策を参照）。実機（Hyprland）での目視確認をUATに組み込む |
| sled (`libsekka/src/dictionary/user_dict.rs`) | `db.insert()` を直接呼んで登録を実装し、`record_selection` の索引更新フックを素通りする | 常に `record_selection(reading, word)` を通す。新しい書き込みパスを追加しない |
| fcitx5コアのグローバルホットキー処理 | Alt絡みの挙動不良をすべてSekkaのバグとして調査する | fcitx5コアがAlt系ホットキーを先取りする既知の順序（Issue #333関連の議論も参照）を理解し、Sekkaの`keyEvent()`に到達する前の話かどうかを切り分ける |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|-----------------|
| 登録モード内の語組み立てにSekka自身の変換をフルに使う | 長い語を登録しようとすると候補生成が遅くなる（既知のD-97: SymSpell層に件数上限がなく候補が500件超に膨張することがある） | 登録モード内の変換も通常の変換と同じ候補生成パスを使う以上、D-97の制約をそのまま引き継ぐことを認識し、登録モード専用の追加最適化はしない（既存の遅延予算内に収まることを実測で確認する） | 長い読み・多義的な読みを登録しようとしたとき（頻度は低いが、キー入力の反応が遅れるとユーザーが登録操作自体を疑う） |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| 登録処理が誤ってマスター辞書のパスに書き込もうとする | マスター辞書は不変・mmap前提（CR-01のSIGBUSガード対象）であり、書き込み可能なファイルとして扱うとfcitx5デーモン全体がSIGBUSで落ちるリスクの再発になる | 登録の書き込み先は常に `UserDict`（sled）のみであることをアーキテクチャ上明示し、`ImmutableDict`（マスター辞書）に書き込みメソッドを一切生やさない設計を維持する |
| 登録語の長さ・内容を無制限に受け入れる | 極端に長い文字列や制御文字を含む語がユーザー辞書に永続化され、後続のシリアライズ（`serde_json`）や表示（Text）で異常系を引き起こす可能性がある | 登録確定時に語の長さの妥当性チェックと、制御文字を含まないことの検証をPitfall 2のガードと合わせて行う |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|--------------|-------------------|
| モードレス設計（Sekkaの一貫した売り）と登録モードの共存で、今どちらのモードにいるか分かりにくい | ユーザーが登録モード中に通常の変換キー操作をしてしまい、意図しない語を登録する、あるいはEscで抜けたつもりが実は語が確定していた、という誤操作が起きる | 登録モード中は候補ウインドウ・preedit表示を通常の変換と明確に区別できる見た目にし、Escで「必ず何も変更せずに抜けられる」ことをテストで固定する |
| Alt+key常時素通しの代償（AltがMetaとして使えなくなる）をユーザーが後から知る | readlineの `M-b`/`M-f`、Emacsの `M-x`、tmuxのプレフィックスなど、Alt(Meta)を多用するツールを併用しているユーザーが不意打ちを食らう | PROJECT.mdに明記されている既知のトレードオフを、README・リリースノートなど利用者が実際に読む場所にも明示する（実装フェーズの成果物として文書更新を含める） |
| 登録した語を削除する手段が無い（v1.3のスコープ外) | 誤字・不要語を登録してしまうと、本人にはUI上取り消す手段が無いままユーザー辞書に残り続ける | 実装フェーズの範囲外だが、少なくとも「登録前に必ず確認・キャンセルできる」（Enterを押すまでは何も書き込まれない）ことを保証し、誤登録の入口を絞る |

## "Looks Done But Isn't" Checklist

- [ ] **単語登録**: Enterで確定したように見えても、`record_selection` を経由していなければローマ字索引・SymSpell索引が更新されず — 同一プロセス内で再度あいまい検索して出てくるか確認する
- [ ] **単語登録**: 登録直後は正しく候補に出ても、`kill -9` 相当の強制終了後に再起動すると消えていないか確認する（Pitfall 5）
- [ ] **単語登録**: フォーカスを外して戻る、あるいは他アプリへ切り替えるE2Eケースを踏んでいるか（Pitfall 3）
- [ ] **Alt素通し**: 隔離DBus E2Eで `forwardKey` の引数（Altビットが落ちていること）を確認しただけで満足していないか — 実機（Hyprland）でVimのノーマルモード操作が実際に機能するかを目視確認する
- [ ] **Alt素通し**: press/release の両方を転送するテストになっているか（片方だけのテストで緑になっていないか）
- [ ] **Alt素通し**: AltGr配列環境（独・仏・ポーランド語配列など）で誤爆しないことを、少なくとも一度は確認しているか

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|----------------|------------------|
| 登録済みだが誤字・重複だった語が残る（削除機能なし） | HIGH | `user-dict.db`（sled）を直接停止中に検査・編集するか、当該エントリだけ除いて再構築する。UIからの復旧手段は無いことをユーザーに周知する |
| インメモリのローマ字/SymSpell索引が古いまま反映されない | LOW | fcitx5（Sekkaアドオン）を再起動する。`UserDict::open` が起動時に全件から索引を再構築するため、プロセス再起動だけで直る |
| 強制終了で直近の登録が消えた（sledのflushタイミング問題） | MEDIUM | 再登録してもらうしかない。恒久対策は Pitfall 5 の「登録直後の明示的flush」を実装すること |
| 登録モードが固まって抜けられない | MEDIUM | フォーカスを外す（別ウィンドウをクリック）操作で `InputContextFocusOut` を発火させ、登録モードの強制終了ハンドラ（Pitfall 3の対策）に頼る。それでも直らない場合はfcitx5の再起動が最終手段 |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|-------------------|----------------|
| 学習出口の単一原則を破る（Pitfall 1） | IME内登録モード実装フェーズ | `flush_last_commit`/`record_selection` 以外にコミット・記録経路が増えていないことをコードレビューで確認、既存の学習系ユニットテストが全て緑のまま |
| 登録語の検証漏れ（Pitfall 2） | IME内登録モード実装フェーズ | 空読み・空語・未確定ローマ字混入の3ケースを回帰テストで固定 |
| フォーカスアウト/リセットでの状態漏れ（Pitfall 3） | IME内登録モード実装フェーズ | 隔離fcitx5 E2Eでフォーカス切り替えを挟むケースを追加、`InputContextFocusOut`/`InputContextReset` 発火時に登録モードが必ず終了することを確認 |
| あいまい索引の更新漏れ（Pitfall 4） | IME内登録モード実装フェーズ | 登録直後・同一プロセス内であいまい検索に出ることをテストで固定（プロセス再起動を挟まずに） |
| sledのflushタイミング（Pitfall 5） | IME内登録モード実装フェーズ（設計判断はdiscuss-phase） | 登録直後に強制終了→再起動して残っていることを確認するテスト（実機またはE2E） |
| forwardKeyのpress/release非対称・二重配送（Pitfall 6） | Alt素通し実装フェーズ | press/release双方を転送するユニットテスト、実機での連打・組み合わせ入力の目視確認 |
| AltGr誤判定・グローバルホットキー競合（Pitfall 7） | Alt素通し実装フェーズ | AltGrキーシム(`ISO_Level3_Shift`)を独立して扱うユニットテスト、仕様書に「到達後保証」である旨を明記 |

## Sources

- fcitx5公式リポジトリ（GitHub `fcitx/fcitx5`）Issue #1692「Real key events for addons on KDE and GNOME Wayland」— `forwardKey` の一方向性についての一次情報（MEDIUM）
- fcitx5公式リポジトリ Issue #1693「XIM: forwarding printable key-release events while composing causes character leaks」— preedit中のキーリリース転送の既知不具合（MEDIUM）
- fcitx5公式リポジトリ Issue #1675「keyboard engine re-translates raw keycodes with an option-less keymap」— fcitx5内部の修飾子状態とコンポジタの食い違い（MEDIUM）
- fcitx5公式リポジトリ Issue #503、および複数のディストリビューションフォーラム（Fedora Discussion, Arch Linux Forums, KDE Discuss）— `ISO_Level3_Shift`(AltGr)がAltとは別のキーシムとして扱われる一般的挙動（MEDIUM、複数の独立記事で一致）
- fcitx5公式リポジトリ `src/modules/quickphrase/quickphrase.cpp`（GitHub上のソース直接確認）— `InputContextFocusOut`/`InputContextReset` 購読によるモーダル状態リセットの実装パターン（MEDIUM）
- fcitx5-osk（`fortime/fcitx5-osk`, `sglkc/fcitx5-osk`）README/Issue — 「fcitx5はWaylandで修飾子イベントを正しく転送しない」という既知の制約（MEDIUM）
- fcitx5公式Issue #333、Arch Wiki「Fcitx5」— fcitx5コアのグローバルホットキー処理とAlt系キーの競合に関する一般的知見（MEDIUM〜LOW）
- 本リポジトリのソースコード直接確認（`libsekka/src/context.rs`, `libsekka/src/dictionary/user_dict.rs`, `fcitx5-sekka/src/sekka.cpp`）— `ConversionState`、`record_selection`、`flush_last_commit`、`save()`のタイミング、および「D-73/D-95はcurrently no observable effect... foundation for future word-registration feature」というコード内コメント自体が本milestoneの主要な罠を予告している（コードベース直接確認、HIGH相当）
- `.planning/PROJECT.md`（本プロジェクトのKey Decisions: D-34/D-35/D-37/D-73/D-95/D-102/D-110/D-155/D-158、Key context: 本家kiyoka/sekkaのCtrl-R実装への言及）— 本milestoneの意思決定の一次記録（プロジェクト内一次資料、HIGH相当）
- 本家 kiyoka/sekka（`emacs/sekka.el`）のCtrl-R実装については、独立した二次資料を web 検索で見つけられなかった。PROJECT.mdの引用（`emacs/sekka.el:150,668-745`）を唯一の参照点として扱う（LOW、単一情報源）
- sledのdurability（flush）セマンティクスについては、sled固有の一次資料は見つからず、一般的なDB durability論（WAL/fsync解説記事）から類推した。本リポジトリの既存実装（`user_dict.rs:71-75` の明示的`flush()`、D-102）が示す設計意図と矛盾しないことは確認済み（LOW、一般論からの類推）

---
*Pitfalls research for: fcitx5 IME拡張（単語登録モード・Alt素通し）*
*Researched: 2026-09-27*
