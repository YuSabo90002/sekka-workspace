# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-08（Audited HEAD 95da0edee163d3b5587f75db851a2e44dec2bf76、検証用 sidecar で実施）
Checks run:
- `cd libsekka && cargo test --offline`（sidecar）→ lib 586 passed / 0 failed / 1 ignored、bin `sekka-dict-tool` 21 passed、`tests/realtime_guide.rs` 14、`tests/romaji_debt.rs` 3、`tests/slash_separator.rs` 18、`tests/uppercase_rescue.rs` 1、doctest 0。全緑。
- Windows ターゲットでのビルド確認 → unverifiable（この環境の Rust 1.100.1 は `lib/rustlib/` に `x86_64-unknown-linux-gnu` のみ、rustup なし）。
- fcitx5-sekka の CMake ビルド・GoogleTest・`e2e/` の pytest は実行していない（静的根拠のみ）。

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1 に固定、edition 2021）の `libsekka`（crate 名 `sekka` 0.13.0、`crate-type = ["cdylib","staticlib","rlib"]`、依存は `sled 0.34`・`strsim`・`serde`/`serde_json`・`memmap2 0.9`・`encoding_rs`）。C ABI は cargo-c（`cargo cinstall`）＋ cbindgen でヘッダ・pkg-config を出す。C++ の `fcitx5-sekka`（CMake、`find_package(Fcitx5Core 5.1.13)`・`Fcitx5ModuleNotifications`・Gettext、`pkg_check_modules(SEKKA ... sekka>=0.13.0)`、GoogleTest）。E2E は Python pytest＋jeepney で隔離 dbus-daemon 上の fcitx5 に接続。開発環境は Nix flake（ルート `flake.nix` は `system = "x86_64-linux"` 固定）。パッケージは nfpm（deb/rpm）と各サブツリーの `flake.nix`。
- **Entry points**: `libsekka/src/capi.rs` の `#[no_mangle] extern "C"` 関数群（`sekka_context_new` … `sekka_context_trigger`、計 40 弱）。`libsekka/bin/sekka-dict-tool.rs`（SKK 辞書 → 独自バイナリ形式 `SEKKADI1` への変換 CLI）。fcitx5 側は `fcitx5-sekka/src/sekka.cpp` の `SekkaEngine`（`InputMethodEngineV2`、`keyEvent`/`activate`/`reset`/`reloadConfig`）と `SekkaState::keyEvent`。
- **Architecture**: 変換の状態機械・ローマ字・候補・辞書・SandS/sticky shift（`key_options.rs`）・ヒント・ガイドはすべて libsekka にあり、`SekkaContextFfi` を不透明ポインタとして C ABI で公開する。キー入力は X11 keysym＋fcitx5 と同じ修飾ビット（Shift 0x1・Ctrl 0x4・Alt 0x8・Super 0x40）で渡し、結果はプリエディット文字列・カーソル位置・確定文字列キュー（`poll_output`）・候補配列・forward フラグで取り出す（文字列はすべて UTF-8 の `char*`、`sekka_free_string` で解放）。fcitx5-sekka は fcitx5 の KeyEvent を keysym/修飾に写し、トリガーキー判定・設定・辞書パス解決・通知・候補ウィンドウ（ページ・ラベル）・ガイドのタイマーを担う薄い層。マスター辞書は読み取り専用 mmap（`ImmutableFileDict`）、ユーザー辞書は sled DB。
- **Conventions**: Rust は snake_case／C++ は fcitx5 流 camelCase。FFI 関数は全部 `catch_unwind` で包み、NULL は no-op、失敗は 0/NULL/エラーコード（`SEKKA_DICT_*`）。`unsafe` は `capi.rs` と `immutable_dict.rs` の `Mmap::map` のみ（`// SAFETY:` 付き）。公開サブツリー内のコメントは英語、その他の文書・e2e・コミットは日本語。コミットは Conventional Commits＋GSD Path の `T###:`/`plan:`/`ship:`/`integrate:`（`tools/commitlint.py`）。設計判断は `D-NNN`・`M0NN` の番号でコメントに引用する。テストは Rust の `#[cfg(test)]`、C ABI テストは `capi.rs` 内、C++ は GoogleTest、統合は `e2e/`。
- **Maturity**: libsekka は単体テスト 586＋統合 37 が緑（実測）。e2e は `e2e/test_*.py` 43 ファイル・`def test_` 294 件（静的計数）。公開リリース済み（libsekka/fcitx5-sekka v0.13.0、deb/rpm/flake）。足場だけの領域は見当たらない。Windows 向けのコード・ビルド設定・CI ジョブは存在しない（後述）。
- **Recent activity**: 直近 60 コミット（M017〜M022）は版上げ・公開手順・パッケージ・SONAME の運用（M017〜M020、M022）と、変換後のヒント（M021）に集中。2026-11 以降の変更ファイル数は `.project` 794、`fcitx5-sekka` 93、`libsekka` 83、`e2e` 44、`tools` 16。HEAD は M022 の PR #22 マージ（95da0ed）。

## Finding: 中止された Windows 版 program の成果物がローカルブランチに残っている

- **Claim**: ローカルブランチ `windows-sekka-plan`（1 コミット 097f44f、base 9f597a2 = M014 のマージ）に、Windows 版 program の CHARTER.md・ROADMAP.md・SYNTHESIS.md・research 一式（evidence-capability-map/codebase/domain/pitfalls/similar/stack、DOCS-AUDIT）がある。CHARTER は第3サブツリー `windows-sekka/`、TSF の薄い層、「C ABI の既存関数の形を変えない（足すだけ）」「変換処理を Windows 側に複製しない」を veto として記録し、実装言語・候補ウィンドウ・VK→keysym・32bit/ストアアプリ・インストーラ・CI テスト方法を RESEARCH として未決のまま残している。STATE.md のログは「Windows版 program (097f44f) cancelled by user, kept on local branch windows-sekka-plan」（2026-12-03）。
- **Source**: `git branch -a`、`git log windows-sekka-plan`、`git diff --stat HEAD...windows-sekka-plan`（12 ファイル・+2175 行）、`git show windows-sekka-plan:.project/CHARTER.md`、`.project/STATE.md` の 2026-12-03 inspect 行
- **Confidence**: high
- **Why it matters here**: 再利用できる調査とユーザー裁定（確認環境は Windows 11 x64 の VM、Office なし → メモ帳と Edge）がある。ただし base は M014 で、その後の M015〜M022（版の運用・パッケージ・ヒント拡張）を反映していない。流用するか作り直すかは define で決める必要がある。

## Finding: `.planning/WINDOWS.md` は Windows OS とは無関係

- **Claim**: `.planning/WINDOWS.md` は GSD Core 時代の「Broken Windows Ledger」（欠陥台帳、open 2 件・fixed 1 件）で、Windows 対応の資料ではない。
- **Source**: `.planning/WINDOWS.md:1-20`
- **Confidence**: high
- **Why it matters here**: ファイル名検索で Windows 対応の先行資料と誤認しやすい。凍結履歴なので書き換えもしない。

## Finding: C ABI のキー表現は X11 keysym と fcitx5 の修飾ビットに直結している

- **Claim**: `sekka_context_process_key_event(ctx, keysym, modifiers, is_release)` の `keysym` は「X11 key symbol value」で、libsekka 内部は X11 keysym の値域（修飾キー判定 0xFFE1–0xFFEE・0xFE01–0xFE13・0xFF7E/0xFF7F、BackSpace 0xFF08、Enter 0xFF0D、矢印 0xFF51–0xFF54、印字可能 ASCII 0x20–0x7E）でハードコードされている。修飾ビットは fcitx5 の `KeyState` と同値（`MOD_CTRL 0x4` 等）。Ctrl+英字は fcitx5 の正規化で大文字になる前提（`ctrl_letter`）。Alt 単独押下時は正規化前の `rawKey().sym()` を渡す約束（D-185/D-186）。`set_key_options`・`set_hint_key` も keysym を受ける。
- **Source**: `libsekka/src/capi.rs:30-114`、`capi.rs:1087-1124`、`fcitx5-sekka/src/sekka.cpp:96-126`
- **Confidence**: high
- **Why it matters here**: Windows（TSF の `ITfKeyEventSink` は VK コード＋スキャンコード、文字は `ToUnicode` 経由）では、フロントエンドが VK→X11 keysym と修飾ビットの変換、fcitx5 の `normalize()` と同じ大文字化規則、Alt の raw キーの扱いを再現しなければならない。既存関数の形を変えない制約（旧 CHARTER の veto）の下では、この写像の実装場所（libsekka に追加関数か Windows 側か）が設計の焦点になる。

## Finding: Windows でも要るキー判断の一部が fcitx5-sekka 側にある

- **Claim**: トリガーキー判定（`key.normalize().checkKeyList(normalizedTriggerKeys())` → `sekka_context_trigger`）、SandS 有効時に Space をトリガー判定より先に libsekka へ渡す分岐、単独修飾キーを渡さない判定、forward されたキー（SandS の Space の press/release 合成を含む）の再送、候補ウィンドウのページ開始 `(index/len)*len` とラベルの組み立て（`sekkacandidatelist.cpp`）、ガイド表示のタイマー（`sekka_context_guide_remaining_ms` を読んで fcitx5 のイベントループで再描画）が fcitx5-sekka にある。
- **Source**: `fcitx5-sekka/src/sekka.cpp:78-215`、`sekka.cpp:334`（`syncGuideTimer`）、`sekka.cpp:852-893`、`fcitx5-sekka/src/sekkacandidatelist.cpp:99-212`、`capi.rs:1005-1016`（ページの計算をフロントエンドに委ねる doc）
- **Confidence**: high
- **Why it matters here**: Windows 版でこれらを C++/Rust で再実装すると憲章 III の「変換結果の改変をフロントエンドでしない」趣旨と旧 CHARTER の「複製しない」veto に触れうる。libsekka へ移すなら C ABI 追加と fcitx5-sekka・e2e の回帰確認が同じ milestone に入る。

## Finding: C++ 側の C ABI 宣言は手書きで、cbindgen 生成ヘッダは使われていない

- **Claim**: `fcitx5-sekka/src/sekka.h:34-115` は libsekka の C ABI を手書きで宣言し、生成ヘッダ（`.sekka-prefix/include/sekka/sekka.h`）を参照も同期もしない。`SekkaDictError` の値も手で一致させている。cbindgen.toml にはかつて生成ヘッダが C としてコンパイル不能だった経緯のコメントがある（既に修正済み、`.planning/WINDOWS.md` #1 fixed）。`Cargo.toml` の `[package.metadata.capi.library]` には `language`・`cpp_compat`・`style` 等の cbindgen 用キーが置かれている（cargo-c のキーではない）。
- **Source**: `fcitx5-sekka/src/sekka.h:34-38`、`libsekka/cbindgen.toml`（`[fn]` 付近のコメント）、`libsekka/Cargo.toml` の `[package.metadata.capi.*]`
- **Confidence**: high（生成ヘッダが現在 C/C++ として通るかは未検証 → medium）
- **Why it matters here**: 第2のフロントエンド（Windows）が加わると、手書き宣言の二重管理か生成ヘッダへの移行かを決める必要がある。生成ヘッダの健全性は CI で検査されていない。

## Finding: ユーザー辞書の sled は単一プロセス排他ロックで、TSF の in-process DLL モデルと衝突しうる

- **Claim**: `UserDict` は `sled::open` が取る非ブロッキングの排他ファイルロックに依存し、競合時は最大 1 秒だけ再試行する（`LOCK_WAIT_LIMIT`）。競合判定 `is_lock_contention` はエラーメッセージが `could not acquire lock on` で始まり `WouldBlock` を含むことを条件にしている。
- **Source**: `libsekka/src/dictionary/user_dict.rs:155-210`、`:261`
- **Confidence**: high（コードの事実）／medium（Windows での帰結は推論）
- **Why it matters here**: fcitx5 は単一デーモンなので 1 プロセス 1 ハンドルで成立しているが、TSF のテキストサービスは入力を受ける各アプリのプロセスに DLL としてロードされる（推論、一般的な TSF の構造）。メモ帳と Edge を同時に使うと 2 つ目以降のプロセスはユーザー辞書を開けない。さらに Windows の `LockFileEx` 失敗は通常 `WouldBlock` ではなく OS エラー 33（ERROR_LOCK_VIOLATION）として現れるため、再試行判定自体が効かない可能性がある（未検証）。ユーザー辞書の共有方式（単一サーバープロセス、別ストレージ、読み取り専用で開く等）は Windows 版の構造を左右する。

## Finding: マスター辞書の安全策が Unix のパーミッションに依存している

- **Claim**: マスター辞書は mmap 中に書き換えられると SIGBUS になるため、fcitx5-sekka は `::access(path, W_OK) == 0`（`<unistd.h>`）の書き込み可能なパスを拒否し、`sekka-dict-tool` は `#[cfg(unix)]` で出力を 0444 にする。対応する単体テスト `the_convert_output_is_read_only` も `#[cfg(unix)]`。辞書ファイル形式自体はリトルエンディアン固定・境界チェック付きで、プラットフォーム非依存。
- **Source**: `fcitx5-sekka/src/sekkadictpath.cpp:99`、`libsekka/src/dictionary/immutable_dict.rs:49-63`、`libsekka/bin/sekka-dict-tool.rs:337-345`、`:770-790`、`libsekka/src/dictionary/dict_format.rs:1-55`
- **Confidence**: high
- **Why it matters here**: libsekka のプラットフォーム依存コードは実質この `#[cfg(unix)]` 2 箇所だけで、ライブラリ本体（`src/`）には `cfg(unix)`/`cfg(windows)`/`std::os::unix` が無い。Windows では読み取り専用属性の付与と「書き込み可能なら拒否」の判定を別の手段で作るかを決める必要がある（Windows ではマップ中のファイルは上書き・削除が拒否されるので SIGBUS 相当の危険は小さい、という点も推論として検討材料）。

## Finding: 辞書・設定の置き場所は fcitx5 の StandardPaths（XDG）経由で決まる

- **Claim**: マスター辞書の探索とユーザー辞書の既定パス（`userDirectory(PkgData)/sekka/user-dict.db` = `~/.local/share/fcitx5/sekka/user-dict.db`）は `fcitx::StandardPaths` が担い、`HOME`/`XDG_*` が無いと例外 → ユーザー辞書なしに落ちる。libsekka 側はパスを UTF-8 の `char*` で受け（`CStr::to_str`）、パス解決を一切しない。設定は fcitx5 の `Configuration` マクロ（`sekkaconfig.h`：DictionaryPath・UserDictionaryPath・TriggerKey・SandS・StickyShiftKey ほか）。
- **Source**: `fcitx5-sekka/src/sekkadictpath.h:18-60`、`sekkadictpath.cpp:20-60,158-180`、`fcitx5-sekka/src/sekkaconfig.h:50-77`、`libsekka/src/capi.rs:1461-1490`
- **Confidence**: high
- **Why it matters here**: Windows 版は置き場所（`%APPDATA%` 等）・設定の保存形式・設定 UI をすべて自前で用意する必要がある。libsekka はパスを UTF-8 で受けるので日本語ユーザー名のパスも Rust 側では扱える（Rust の `Path` は Windows で UTF-16 に変換する）。

## Finding: ビルド・CI・配布・公開の仕組みはすべて Linux 前提

- **Claim**: ルート CI（`.github/workflows/ci.yml`）の全ジョブ（libsekka・fcitx5-sekka・commitlint・tools-tests・e2e・nix）が `runs-on: ubuntu-latest`。各サブツリーの ci/nix/release ワークフローも全部 ubuntu-latest。ルート flake は `x86_64-linux` のみ。リリースは nfpm の deb/rpm と flake。`tools/mirror.sh` の公開先は `libsekka`/`fcitx5-sekka` の 2 つにハードコード、`tools/bump_version.py` も 2 サブツリー専用で SONAME（`libsekka.so.0.<minor>`）を書き換える。cargo-c の配布単位は `.so`＋pkg-config。
- **Source**: `.github/workflows/ci.yml`（runs-on 行）、`libsekka/.github/workflows/*.yml`、`fcitx5-sekka/.github/workflows/*.yml`、`flake.nix:13`、`tools/mirror.sh:55-56`、`tools/bump_version.py:2-43`
- **Confidence**: high
- **Why it matters here**: Windows のビルド・テストは開発機（NixOS）では行えず、GitHub Actions の Windows ランナーと VM が前提になる。第3サブツリーを足すなら mirror.sh・bump_version.py・commitlint 以外の tools テスト・憲章の構成（サブディレクトリ 2 つと規定）・CLAUDE.md の構成表が変更対象になる。Windows 上で libsekka を DLL（cdylib）として配るのか、Rust フロントエンドから rlib として直接リンクするのかで cargo-c の要否が変わる。

## Finding: 統合テスト（e2e）は fcitx5＋DBus 専用で、Windows では流用できない

- **Claim**: `e2e/` は 43 のテストファイル・294 テストで、全部 `e2e/conftest.py` の隔離 dbus-daemon と fcitx5 の DBus フロントエンド経由。RSS・起動時間・遅延の計測（憲章 IV の数値）もこのハーネスに依存する。
- **Source**: `e2e/conftest.py`、`e2e/dbus_helpers.py`、`grep -c 'def test_' e2e/test_*.py` の合計 294
- **Confidence**: high
- **Why it matters here**: 憲章 II は「統合テストは e2e/ の pytest で満たす」と定めており、Windows 版の統合テストの手段（TSF を通した自動テストの可否）と憲章の改訂が要る。憲章 IV のメモリ・起動時間の測り方も Linux の VmRSS 前提。

## Finding: 辞書の Dictionary trait は Send/Sync を要求しない

- **Claim**: `pub trait Dictionary` に `Send + Sync` 境界は無く、`SekkaDictionaryFfi` は `Arc<dyn Dictionary>` を持つ。複数コンテキストでの辞書共有は同一スレッド前提で設計されている（ユーザー辞書内部は `RwLock`）。
- **Source**: `libsekka/src/dictionary/mod.rs:151`、`libsekka/src/capi.rs:834-836`、`libsekka/src/dictionary/user_dict.rs:142-145`
- **Confidence**: medium（スレッド間で使えないことは型から推論、実際の呼び出しスレッドは未確認）
- **Why it matters here**: TSF ではスレッドごとに `ITfThreadMgr` があり、同一プロセス内の複数 UI スレッドから辞書を共有する設計にするとこの前提に当たる可能性がある。

## Apparent intent

- Sekka を Linux（fcitx5）以外にも広げ、libsekka を「プラットフォーム共通の変換エンジン」、各 OS 側を薄い UI 層とする構成を目指している — 根拠: 憲章の責務分離表、`capi.rs` に状態と判断を寄せてきた M010〜M013 の流れ、`windows-sekka-plan` の CHARTER（Vision・veto）、ユーザーが示した次の目標（推論）。
- libsekka のコアは既にほぼ OS 非依存で、Windows 化の主な作業はフロントエンド新設・キー写像・辞書の置き場所と共有・ビルド/CI/配布である — 根拠: `libsekka/src/` に OS 分岐が無いこと、Unix 依存は `sekka-dict-tool` と fcitx5-sekka に限られること（推論）。
- 公開とリリースの手順（M016〜M022）が固まった直後で、次は機能の大きな拡張に移る段階にある — 根拠: 直近コミットの分布と M022 の内容（推論）。

## Open questions for define

- `windows-sekka-plan` の CHARTER・ROADMAP・research（M014 時点）を出発点として再利用するか、M022 後の状態で作り直すか。program（複数 milestone）として進めるか、単一 milestone に絞るか。
- 旧 CHARTER の veto（C ABI 既存関数の形を変えない・変換処理を Windows 側に複製しない・Linux 版を壊さない）を今回も引き継ぐか。
- Windows 側の実装言語（C++ か Rust の windows crate か）と libsekka との結び方（DLL の C ABI か、rlib 直接か）。
- ユーザー辞書を複数のアプリのプロセスからどう共有するか（sled の単一プロセスロックとの関係）。
- 第3サブツリーの追加に伴う憲章 6.1.0 の改訂（サブディレクトリ数、統合テストの定義、性能の測り方、CI ゲート）をどの milestone で行うか。
- 最初の milestone の完了の基準をどこに置くか（例: メモ帳でローマ字→かな→Ctrl-J 変換→確定まで、等）。確認環境は旧 CHARTER の「Windows 11 / x64 の VM、メモ帳と Edge」でよいか。
- 32 ビットアプリ・ストアアプリ（低整合性）対応、インストーラ方式、署名を範囲に入れるか。

## Blocked areas

- Windows ターゲットでの `cargo check`/`cargo build` — この環境に Windows 用の Rust 標準ライブラリが無く、未検証。
- fcitx5-sekka の CMake ビルド・GoogleTest、`e2e/` — 実行していない（静的根拠のみ）。
- sled 0.34 の Windows でのロック失敗時のエラー表現 — 実機確認できず、推論のまま。
- cbindgen 生成ヘッダが現在 C/C++ としてコンパイルできるか — 生成・コンパイルしていない。
