# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-29（Audited HEAD 1920540e52c3f2dd5e2205019e29c25e30b83db1、検証は割り当てられた sidecar `verify/inspect-codebase` で実施）
Checks run:
- `nix develop --offline --command rustc --version` → rustc 1.100.1（`rust-toolchain.toml` と一致。dev shell の外の PATH の rustc は 1.96.0-nightly）
- `(cd libsekka && cargo fmt --check)` → 差分なし（FMT_OK）
- `(cd libsekka && cargo clippy --offline --all-targets -- -D warnings)` → 警告なしで終了
- `(cd libsekka && cargo test --offline)` → 599 passed / 0 failed（lib 542・1 ignored、sekka-dict-tool 21、tests/ 4本 計36）
- `cargo cinstall --release --prefix="$SEKKA_PREFIX" --libdir=lib`（sidecar の `.sekka-prefix`）→ libsekka.so.0.8.0 を配置
- `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON …` と `cmake --build` → 成功、`ctest --test-dir fcitx5-sekka/build` → 101/101 pass
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 60 passed
- `(cd e2e && pytest)` → 本 sidecar での実行は、docs auditor の並行実行と出力先（共有 scratchpad の `verify.log`）が衝突したため途中で止め、取り直していない。同じ HEAD の別 sidecar（`verify/inspect-docs`、`SEKKA_E2E_REQUIRE_FULLDICT=1`）の実行結果は 313 passed / 1 xfailed（343秒、EXIT=0）。本 mapper 自身の e2e 結果としては `unverifiable`
- `gh issue list -R YuSabo90002/sekka-workspace --state all` → 0件。`gh issue list -R YuSabo90002/libsekka --state all` → 0件。`gh issue list -R YuSabo90002/fcitx5-sekka --state all` → open 3件（#1〜#3、後述）

## Map

- **Stack**: Rust 1.100.1（`rust-toolchain.toml`、edition 2021）の `sekka` crate 0.8.0（`libsekka/Cargo.toml`。依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、crate-type は cdylib/staticlib/rlib）。cargo-c と cbindgen で C ABI とヘッダと pkg-config を出す。C++20 の fcitx5 アドオン fcitx5-sekka 0.8.0（`fcitx5-sekka/CMakeLists.txt:2`、Fcitx5Core ≥ 5.1.13、Fcitx5ModuleNotifications、`pkg_check_modules(SEKKA … sekka>=0.8.0)`、`-Wall -Wextra -Werror`）。テストは cargo test・GoogleTest（`fcitx5-sekka/test/`）・pytest + jeepney の E2E（`e2e/`）。開発環境は Nix flake（fenix で toolchain を固定、fcitx5 5.1.16）。CI は GitHub Actions（ルート `.github/workflows/ci.yml`、各サブツリーにも公開ミラー用の `ci.yml`）。
- **Entry points**: fcitx5 が読む共有ライブラリ `sekka.so`（`fcitx5-sekka/src/sekka-addon.conf.in.in`: `Library=sekka`、`FCITX_ADDON_FACTORY_V2` で登録、`sekka.cpp`）。libsekka の C ABI は `sekka_` 接頭辞の 31 関数（`libsekka/src/capi.rs`。context の生成・キーイベント・プリエディット・候補・辞書・登録・ガイド・`set_key_options` など）。補助バイナリ `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`、SKK 辞書から master-dict.db を作る）、examples 2本、criterion ベンチ 1本。
- **Architecture**: 変換の状態機械（`context.rs` 7246行、`ConversionState`）・ローマ字（`romaji.rs`・`roman_index.rs`・`kana_romaji.rs`）・候補構築（`candidate.rs`・`conversion.rs`）・あいまい検索（`fuzzy.rs` の Jaro-Winkler、`symspell.rs`）・辞書（mmap の読み取り専用 master `immutable_dict.rs`／自前バイナリ形式 `dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）・キー設定（`key_options.rs`、SandS・sticky shift）がすべて libsekka にある。`capi.rs`（7406行、テスト込み）がそれを C ABI に写し、fcitx5-sekka の `SekkaEngine`/`sekka.cpp`（888行）はキーイベントを `sekka_context_process_key_event` に渡し、結果のプリエディット・候補・ガイドを fcitx5 の InputPanel/CandidateList に写す薄い層。設定は `sekkaconfig.h` の `FCITX_CONFIGURATION`（DictionaryPath・UserDictionaryPath・TriggerKey・SandS・StickyShiftKey の5項目）。辞書の探索は `sekkadictpath.cpp`（fcitx::StandardPaths）。
- **Conventions**: 公開サブツリーのコメントは英語、`e2e/` とモノレポのコミットは日本語。Rust は snake_case、`#[allow]` は理由付きで2箇所のみ（`context.rs:820`・`context.rs:2097`）。`unsafe` は `capi.rs` と、例外として憲章に明記された `immutable_dict.rs:63` の `Mmap::map` だけ。FFI はパニックを捕捉してエラーコードを返す。E2E は `e2e/conftest.py` の隔離ハーネス（自前 dbus-daemon）経由のみ。コミット件名は Conventional Commits と GSD Path の `T###:`・`plan:`・`ship:`・`integrate:`（`tools/commitlint.py`）。テストの名前に日本語を使う（例: `test_脱落_Henkaでは変換が上位5件に含まれる`）。設定のキーを足すと `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（`.project/LESSONS.md`）。
- **Maturity**: すべての層のテストが通る（上の Checks run）。E2E は 37 ファイル・テスト関数 241 個（`grep` 計数）で、遅延・起動時間・RSS・ネットワーク無し・隔離の不変条件まで含む。GoogleTest は 11 ファイル 101 ケース。xfail(strict=True) が1件（`test_fuzzy_search.py` の「Henka で 変換 が上位5件」。SymSpell 層で候補が rank262 へ埋没する既知の問題を赤のまま残す）。TODO/FIXME/`todo!`/`unimplemented!` は `libsekka/src`・`fcitx5-sekka/src`・`e2e`・`tools` に0件。足場だけのコードは見つからなかった。
- **Recent activity**: 2026-11-25〜11-29 に GSD Path の M001〜M011 を出荷（`.project/STATE.md` の Log）。直近は M008（Ctrl-J 直後の Ctrl-U/I/K 切り替え、選び直しのスペースと q を外す）・M009（Rust 1.100.1 固定、CI）・M010（SandS と sticky shift、libsekka の `key_options.rs` と C ABI `sekka_context_set_key_options`）・M011（両サブツリーの版を 0.8.0 にそろえる）。11-24 以降の変更は libsekka/src（14）と README（日英）と版の表記に集まる。`mirror/libsekka`・`mirror/fcitx5-sekka` のタグは HEAD 1920540 を指し、`pub/*` は「release 0.8.0」で、公開ミラーは最新（`git log mirror/libsekka..1920540 -- libsekka` は空）。

## Finding: 出荷済みで未着手の作業が残っていない

- **Claim**: HEAD 1920540 は M011 の取り込み（PR #11）そのもので、STATE.md は `phase: shipped / status: done`、両公開ミラーも 0.8.0 まで出ている。コードに TODO 類は無く、テストは全層で緑（e2e は他 sidecar の実行で 313 passed / 1 xfailed）。
- **Source**: `.project/STATE.md` 冒頭、`git log -1 mirror/libsekka`、`git branch --list 'pub/*' -v`、Checks run
- **Confidence**: high
- **Why it matters here**: M012 の目標はコードの中の積み残しからは決まらない。ユーザーの意図（下の open issue など）を define で聞く必要がある。

## Finding: fcitx5-sekka の issue #1「SandSとsticky key」は M010 で実装済みなのに open のまま

- **Claim**: `YuSabo90002/fcitx5-sekka` の #1（2026-11-28 作成）は、M010（sands-sticky-shift）で `SandS`・`StickyShiftKey` 設定、`libsekka/src/key_options.rs`、`e2e/test_sands_sticky.py` として出荷済みで、v0.8.0 で公開済み。issue は閉じられていない。
- **Source**: `gh issue view 1 -R YuSabo90002/fcitx5-sekka`、`fcitx5-sekka/src/sekkaconfig.h`（sands・stickyShiftKey）、`fcitx5-sekka/README.md:111` 以降
- **Confidence**: high
- **Why it matters here**: open issue をそのまま次の候補と読むと、済んだ作業をもう一度計画してしまう。閉じるのはリモート操作なので本 inspect では行わない。

## Finding: 残る open issue は「Windows版」（#2）と「検索候補絞り込み機能」（#3）で、どちらも本文が空

- **Claim**: #2・#3 はタイトルだけで本文もコメントも無い（2026-11-28 作成）。リポジトリに「候補の絞り込み」に当たる機能は無い（`libsekka/src`・`fcitx5-sekka/src`・README を `絞り|narrow` で検索して該当なし。選び直しは Ctrl-J/N/P と種類切り替えだけ、数字選択も無い: README「操作」）。Windows 向けのコードも無い（`cfg(windows)`・`target_os` が libsekka に0件、フロントエンドは fcitx5 専用）。
- **Source**: `gh issue view 2|3 -R YuSabo90002/fcitx5-sekka`、`grep -rln '絞り\|narrow' libsekka/src fcitx5-sekka/src fcitx5-sekka/README.md`、`grep -rn 'cfg(windows)\|target_os' libsekka/src`
- **Confidence**: high（中身が空であること）／意図は推測
- **Why it matters here**: どちらも範囲が決まっていない。特に「Windows版」は fcitx5 アドオンの外（TSF など別フロントエンド）になりうる大きさで、charter 規模の話になりうる。

## Finding: libsekka 側は Windows に持っていけそうな依存だが、2点の Unix 前提がある

- **Claim**: libsekka の依存（sled・memmap2・strsim・serde・encoding_rs）はいずれもクロスプラットフォームの crate で、C ABI も OS 非依存の形。一方、master 辞書の書き換え防止は fcitx5-sekka 側の `access(path, W_OK)` に頼り（`immutable_dict.rs:55-62` のコメント）、辞書パスは XDG/fcitx::StandardPaths 前提（`sekkaconfig.h`・`sekkadictpath.cpp`）。いずれも Windows では別の実装が要る（推測を含む。ビルドは試していない）。
- **Source**: `libsekka/Cargo.toml`、`libsekka/src/dictionary/immutable_dict.rs:55-63`、`fcitx5-sekka/src/sekkadictpath.cpp`
- **Confidence**: medium
- **Why it matters here**: #2 を扱うなら、libsekka を共通核に保ち別フロントエンドを足す形が自然に見える。範囲（ライブラリだけか、IME 本体までか）は define で決める必要がある。

## Finding: xfail(strict=True) で残している既知の候補埋没がある

- **Claim**: `e2e/test_fuzzy_search.py` の `test_脱落_Henkaでは変換が上位5件に含まれる` は xfail(strict=True)。SymSpell 第2層で tier1 が 270 件に膨らみ、「変換」が rank262 に沈む。理由文は「解消の方向は SymSpell 層の件数上限か tier1 内ソート基準の見直し」と書く。
- **Source**: e2e の実行結果の short test summary（`verify/inspect-docs` での実行、313 passed / 1 xfailed）
- **Confidence**: high
- **Why it matters here**: issue #3「検索候補絞り込み」は、この埋没（候補が多すぎて目当てに届かない）と関係する可能性がある（推測）。M012 を候補の絞り込みにするなら、この xfail が XPASS に変わるかが観測点になりうる。

## Finding: 開発シェルの外の rustc は版が違う

- **Claim**: このホストの既定 PATH の `rustc` は 1.96.0-nightly、`nix develop` の中は 1.100.1（`rust-toolchain.toml` と CI に一致）。また親シェルの `SEKKA_PREFIX`/`PKG_CONFIG_PATH` は主 worktree の `.sekka-prefix` を指していた。
- **Source**: `rustc --version`（親シェル）と `nix develop --offline --command rustc --version`、`echo $SEKKA_PREFIX`
- **Confidence**: high
- **Why it matters here**: task の Verify を `nix develop` を通さずに走らせると、clippy の結果が CI と食い違ったり、別 worktree の libsekka を拾ったりしうる。sidecar では `nix develop` が `SEKKA_PREFIX` をその sidecar に設定し直すことを確認した。

## Finding: 並行する検証が共有 scratchpad の同じファイル名を使うと出力が壊れる

- **Claim**: inspect の2つの子（codebase mapper と docs auditor）は同じ session scratchpad を共有しており、両者が `verify.log` に書いたため本 mapper の e2e 出力は失われた。e2e の隔離ハーネス自体は `--basetemp` を分ければ並行に動いた。
- **Source**: scratchpad の `verify.log`（`inspect-docs` sidecar のパスと本 sidecar の出力が混在）、`ps` で両 pytest の並行実行を確認
- **Confidence**: high
- **Why it matters here**: 並行に検証を走らせる段（build の並行 round、ship の reviewer）でも、出力先は子ごとに分ける必要がある。遅延・RSS を測る e2e は並行実行の負荷で揺れうる（今回の他 sidecar の実行は通った）。

## Apparent intent

- 推測: Sekka は「モードレスのローマ字かな漢字変換」を fcitx5 上で完成させ、本家 Sekka の判断を材料により良い操作を選ぶ方向で小さな milestone を積み重ねている — M001〜M011 がそれぞれ1つの操作改善か版上げで、2〜3日で11件出荷している（STATE.md Log）。
- 推測: 次の候補は fcitx5-sekka の open issue #3「検索候補絞り込み機能」と #2「Windows版」 — ユーザー自身が 2026-11-28 に #1 と同時に起票し、#1 は M010 で実装された。
- 推測: libsekka を独立した変換エンジン（crate・C ABI）として保ち、フロントエンドを増やせる形を意図している — 憲章の「将来独立リポジトリ」、C ABI と pkg-config の公開、公開ミラーの分離。

## Open questions for define

- M012 で何をするか。候補は (a) #3「検索候補絞り込み機能」、(b) #2「Windows版」、(c) それ以外。どれか。
- #3 の「絞り込み」は何を指すか。選び直しの候補ウィンドウで打った文字で候補を絞る機能か、あいまい検索（SymSpell 層）の候補数の上限・並び順の見直し（xfail の「変換」埋没の解消）か、別のものか。モードレスの方針（設定トグルを増やさない）との関係はどうするか。
- #2「Windows版」の範囲はどこまでか。libsekka を Windows でビルド・テストできるようにするだけか、Windows の IME（TSF など）のフロントエンドまで作るか。後者なら複数 milestone の program（CHARTER）として切るか。
- M010 で実装済みの fcitx5-sekka #1 を閉じるか（リモート操作なのでユーザーが行うか、許可が要る）。
- 新しい機能を出したら版を 0.9.0 にして公開するところまでを M012 に含めるか、M011 のように版上げを別 milestone にするか。

## Blocked areas

- 本 sidecar での `(cd e2e && pytest)` — docs auditor と scratchpad の出力ファイル名が衝突して止め、取り直していない。同じ HEAD の `verify/inspect-docs` での実行結果（313 passed / 1 xfailed）だけがある。
- `.project/archive/` — brief の除外規則と guard（archive context の read-only 判定）により読んでいない。過去 milestone の詳細は STATE.md の Log と git 履歴だけから読んだ。
- Windows でのビルド可否 — 試していない（静的な依存の確認のみ）。
