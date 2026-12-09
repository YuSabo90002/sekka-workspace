# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/CHARTER.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — TSF のテキストサービスの決まり事（composition・キー・候補 UI・32 ビット／ストアアプリの条件・AppContainer からのプロセス間通信）を調べる
- `stack` — dispatched → `.project/research/evidence-stack.md` — 実装言語と libsekka との結び方、インストーラ、設定ダイアログ、Windows CI、公開ミラーとリリースの広げ方を制約に照らして比べる
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — 32 ビット・低整合性・ユーザー辞書の複数プロセス共有・署名・自動テスト・性能の落とし穴と、現在のコードで既に踏んでいるものを調べる
- `similar` — dispatched → `.project/research/evidence-similar.md` — CorvusSKK・PIME・MS のサンプル・azooKey-Windows など既存の Windows IME から学べることを調べる
- `capability-map` — dispatched → `.project/research/evidence-capability-map.md` — program の範囲（CHARTER の Full scope）について、現在の HEAD（95da0ed）で既にある物と作る物、fcitx5-sekka から libsekka へ移す判断、辞書の生成と置き場所、公開の仕組みを地図にする

## Question assignments

- `[RESEARCH] Windows 側の実装言語は Rust（windows crate）か C++ か。libsekka との結び方（C ABI の DLL か、Rust ならクレートを直接か）。` → `stack`, `similar`
- `[RESEARCH] TSF のテキストサービスの最小構成（composition・キーの受け取り・言語バーなど）と、参考になる既存の実装（CorvusSKK・PIME・MS のサンプルなど）。` → `domain`, `similar`
- `[RESEARCH] 候補ウィンドウをどう描くか（Win32 の自前描画か、TSF の UI の仕組みか）。` → `domain`, `similar`
- `[RESEARCH] Windows の仮想キーを libsekka の keysym に読み替える方法と、fcitx5-sekka から libsekka へ移す判断の範囲。` → `capability-map`, `domain`
- `[RESEARCH] ユーザー辞書（sled、単一プロセスの排他ロック）を、各アプリのプロセスに読み込まれる TIP から、32 ビットとストアアプリを含めてどう共有するか（プロセス構成・プロセス間通信・AppContainer からの接続の許可）。` → `pitfalls`, `domain`, `similar`
- `[RESEARCH] 32 ビットのアプリ、ストアアプリ（低い整合性レベル）で IME が動くための条件（32 ビット DLL・DLL の ACL など）と、基準 3 で確かめるアプリの選定。` → `pitfalls`, `domain`
- `[RESEARCH] インストーラの方式（MSI・WiX・Inno Setup など）と、DLL の署名が要るか。` → `stack`, `pitfalls`
- `[RESEARCH] Windows での自動テストの方法（TSF を通した E2E を CI でどこまでできるか）。` → `pitfalls`, `stack`
- `[RESEARCH] 設定のダイアログの作り方と、設定ファイルの形式・置き場所。` → `stack`
- `` [RESEARCH] マスター辞書を Windows でどう生成・同梱するか（`sekka-dict-tool` の `#[cfg(unix)]` とマスター辞書の書き込み防止の扱いを含む）。 `` → `capability-map`
- `[RESEARCH] Windows でのメモリと起動時間の測り方と上限。` → `pitfalls`
- `` [RESEARCH] 公開ミラーとリリースの仕組み（`tools/mirror.sh`・`tools/bump_version.py`・リリースの CI）を3つ目のサブツリーにどう広げるか。 `` → `capability-map`, `stack`
