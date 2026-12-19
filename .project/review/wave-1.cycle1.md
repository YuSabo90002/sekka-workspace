# Review — wave 1, cycle 1

Wave verdict: pass
Cycle: 1
Depth: full
Tasks reviewed: 5

Inspection mode: immutable patch。sidecar は 0499cb2（5つの landing を含む結合の checkout）。各 task は `git diff <landing>^ <landing>` で見た。同一性の証明:
(a) T001 の 498642f^ = 837d339、T003 の 313e5e9^ = dbbbdf6、T005 の 6bd9c7a^ = 6cd255e で、いずれも記録の base と一致する。T002 の 027fd1e^ は 498642f（記録の base 837d339 ではない）だが、`git diff --name-only 837d339 498642f` は T001 の3つのパス（`.specify/memory/constitution.md`・`CLAUDE.md`・T001 の task ファイル）だけで、T002 の files とは交わらない。したがって base に patch を当てた結果の blob は landing の blob と同じになる。T004 の ef9bf8e^ は 6bd9c7a（記録の base は 6cd255e）だが、`git diff --name-only 6cd255e 6bd9c7a` は T005 のパスだけで、T004 の files とは交わらない。
(b) `git diff --name-only <landing> HEAD -- ':!.project'` は、各 task の files について、後の task のパスしか出さない。T004 から HEAD は空。T005 から HEAD は T004 のパスだけ。T003 の `flake.nix` は T005 が後で変えたので、T003 の分は T003 のコミットの diff で判断した。ほかに判断に使ったファイルはどれも、HEAD の blob が landing の blob と同じである。
ルート CI: run 50481253119 を `gh run view` で読んだ。head は eda1acc で conclusion は success、12ジョブすべて success（`e2e-ibus (isolated ibus-daemon)`・`ibus-sekka (Rust)` と、既存の10ジョブ）。`git diff --stat eda1acc 0499cb2` で違うのは T004 の task ファイルの1行だけである。

## T001 — 憲章を 6.5.0 に改訂して第4のサブツリー ibus-sekka と e2e-ibus の規約を足し、CLAUDE.md の構成表・コマンド・E2E の安全に足す: pass

- ✅ T001/AC1 — 498642f の `.specify/memory/constitution.md` には次がある: `**Version**: 6.5.0 | ... | **Last Amended**: 2026-12-19`、基本方針の「以下の四つの サブディレクトリ」と `- **ibus-sekka/**` の項、構成図の `├── e2e-ibus/` と `└── ibus-sekka/` の行、責務分離の4行（IBus のエンジン（Factory・Engine の DBus）／IBus のキーの値を集めること／プリエディットのカーソルの文字単位への換算（IBus）／辞書のパスの解決（IBus）。すべて ibus-sekka）。「判断」の行は「キーの写像の規則（IBus のキーの写像の規則を含む）」を libsekka の担当として明示している。
- ✅ T001/AC2 — 原則 I には次の3項がある: ibus-sekka の `unsafe` を `sekka_*` の呼び出しと `unsafe impl Send` の包みに限ること、`// SAFETY:` を付けること、libibus・GObject の例外を MUST NOT とすること。パニックを捕捉し、`ProcessKeyEvent` は FALSE で答えること。ログに打鍵・プリエディット・確定の中身を出さないこと。原則 II には **ibus-sekka（Rust）** の節があり、単体テスト、`e2e-ibus/`（テストごとの dbus-daemon と ibus-daemon、`pytest-xdist`、`ibus-daemon --replace` と `dbus-run-session` の MUST NOT）、手確認の手順書を定める。原則 III には **IBus（ibus-sekka）** の節があり、標準の DBus のシグナルで表示して自前で描かないこと、サイレント障害の禁止を当てること、通知は M031 で足すことを定める。品質ゲートの見出しは `| ゲート | libsekka | fcitx5-sekka | windows-sekka | ibus-sekka |` で、各行は5セル、統合テストの行は `e2e-ibus/` である。T001 の Verify（Python の節ごとの検査を含む）は orchestrator の記録で pass、exit 0。
- ✅ T001/AC3 — `CLAUDE.md` の構成表には `` `ibus-sekka/` `` と `` `e2e-ibus/` `` の行がある。コマンドの節には Interface contract の6つのコマンド（`(cd e2e-ibus && pytest -n auto)` を含む）と、成果物が無ければ失敗にするという注記がある。「E2E の安全」には `e2e-ibus/conftest.py`・`ibus-daemon --replace`・`~/.config/ibus`・dconf の2項が足され、既存の3項は残っている。先頭の `@.specify/memory/constitution.md` も残っている。
- ✅ T001/AC4 — diff で見ると、原則 IV、FFI 境界規約、開発ワークフロー、ガバナンス、fcitx5-sekka・windows-sekka の既存の文は変わっていない（品質ゲートの既存の3列の中身も同じ）。コミットが変えたのは files の2つと task ファイルだけ。`git log --reverse -- ibus-sekka e2e-ibus` の最初のコミットは 313e5e9（T003）で、憲章を変えた 498642f はそれより前にある（PLAN の Dependency notes）。
- ✅ T001/IF1, T001/IF2, T001/IF3, T001/IF4, T001/IF5, T001/IF6, T001/IF7, T001/IF8 — `CLAUDE.md` の「# ibus-sekka（Rust）」と「# IBus の E2E」の節には、6つのコマンドが字句どおりにある。直後の段落「IBus の E2E のハーネスは `ibus-sekka/target/release/ibus-engine-sekka` と `libsekka/target/release/sekka-dict-tool` を使い、無ければ skip でなく失敗にする。」もある（498642f）。T004 のハーネス（`_require_executable`）とその CI のスクリプトは、この形で動いている。
- ✅ T001/AC5 — メンテナの承認は、AC のとおりこの task の外（milestone の PR のコメント）で行う。同期影響レポートにも「承認は milestone の PR のコメント」と書いてある。コード上の義務は無い。

Warnings (non-blocking):
- none

## T002 — libsekka に IBus のキーを keysym・修飾・離しに写す keysym_from_ibus_key と C ABI sekka_keysym_from_ibus_key を足し、三層で検証する: pass

- ✅ T002/AC1 — `libsekka/src/key_map.rs` の `pub fn keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32) -> Option<(u32, u32, bool)>` は Interface contract どおりである: 4ビットのマスク、MOD4 と SUPER から Super、Ctrl か Super のときの小文字から大文字、ISO_Left_Tab から Tab、`1 << 30` から離し、keyval 0 から None。`IBUS_TABLE` は Approach の全行を持つ（j+Ctrl、J+Ctrl+Shift → (J, Shift|Ctrl)、J+Ctrl+LOCK、NumLock、MOD4・SUPER、Alt、離し、ISO_Left_Tab、Return・BackSpace、HANDLED・FORWARD・ボタン）。ほかに、keycode を無視することと4ビットだけを残すことのテストがある。E3 の3行も含む。T002 の Verify の `cargo test` は coder の記録で 704 passed、orchestrator の記録で exit 0。
- ✅ T002/AC2 — `libsekka/src/capi.rs` の `sekka_keysym_from_ibus_key` は、まず出力の NULL を見て 0 を返し、`catch_unwind(...).unwrap_or(0)` で包み、doc に Arguments・Returns・Safety がある。テストは3つ: `ibus_key_map_matches_the_pure_function`（表の各行が純粋な関数と一致）、`ibus_key_map_null_outputs_and_keyval_zero`（3通りの NULL と keyval 0 で 0 を返し、何も書かない）、`ibus_key_map_feeds_the_key_entry_point`（j+Ctrl と J+Ctrl+LOCK は押しと離しで1回だけ CONVERTED／漢字。J+Ctrl+Shift は fcitx5 版のキーを直接流したときと同じプリエディットで、`Kanji` を確定する。辞書なしでも CONVERTED）。J+Ctrl+Shift の扱いは、orchestrator の裁定 (a)（INTENT E3「fcitx5 版の `normalize()` 後と同じ」）に従う。
- ✅ T002/AC3 — `fcitx5-sekka/src/sekka.h` に `int sekka_keysym_from_ibus_key(uint32_t keyval, uint32_t keycode, uint32_t state, uint32_t *out_keysym, uint32_t *out_modifiers, int *out_is_release);` の宣言があり、注記「Not called by fcitx5-sekka」が付いている。`TEST(FrontendAbiTest, KeysymFromIbusKey)` は表の7行、NULL の3通り、keyval 0、写した Ctrl-J による変換を確かめる。Verify の `ctest -R FrontendAbiTest\.KeysymFromIbusKey` は pass（coder の記録で ctest 138/138）。`git diff --quiet 01c61ac HEAD -- fcitx5-sekka/src/sekka.cpp` は差なし。
- ✅ T002/AC4 — `libsekka/docs/c-abi.md` と `c-abi.en.md` の「キー」の節に、同じ形の項が1つずつある。Verify の `test_docs_pairs.py` は pass（68 passed）。
- ✅ T002/IF1, T002/IF2, T002/IF3, T002/IF4, T002/IF5, T002/IF6, T002/IF7, T002/IF8 — Rust の signature `pub unsafe extern "C" fn sekka_keysym_from_ibus_key(keyval: u32, keycode: u32, state: u32, out_keysym: *mut u32, out_modifiers: *mut u32, out_is_release: *mut c_int) -> c_int` は `#[no_mangle]` 付きで、純粋な関数を `catch_unwind` で包んでいる。C の宣言は `sekka.h`・`c-abi.md` と同じで、cbindgen の生成ヘッダにもあることを Verify の grep が確かめる。戻り値は 1、または 0 で何も書かない。`out_is_release` は `1 << 30` から作る。修飾は4ビットで、Super は bit 6 か bit 26 から作る。keysym は Ctrl か Super のときの英小文字を大文字にし、ISO_Left_Tab を Tab にする。keycode は `let _ = keycode;` で使っていない。どれも T002/AC1・AC2 のテストの表で縛られている。
- ✅ T002/AC5 — diff は追加だけで、`normalize_key`・`keysym_from_windows_key`・既存の C ABI の関数には触れていない（import の行の並べ替えだけ）。Verify には libsekka の `cargo fmt --check`・`cargo clippy --all-targets -D warnings`・`cargo test`・cinstall・header_check と fcitx5-sekka の ctest の全体が含まれ、orchestrator の isolated Verify で exit 0。新しい `unsafe` は `capi.rs` の中だけで、`key_map.rs` には無い。

Warnings (non-blocking):
- landing の親（498642f）は、記録の base（837d339）と違う。間の差は T001 のパスだけで T002 の files とは交わらないので、同一性は保たれる（冒頭を参照）。

## T003 — ibus-sekka を新設し、zbus で IBus の DBus を直接話すエンジン ibus-engine-sekka と component の雛形を作り、dev shell に ibus と pytest-xdist を足す: pass

- ✅ T003/AC1 — T003 の Verify（fmt・clippy `--locked --all-targets -D warnings`・`cargo test --locked`・`cargo build --release --locked`・`test -x target/release/ibus-engine-sekka`・`cargo metadata` で `sekka` の source が None かつ manifest が `../libsekka/Cargo.toml`）は orchestrator の記録で pass、exit 0（出力の末尾に `Compiling sekka v0.19.0 (.../task-t003-verify/libsekka)`）。ルート CI の `ibus-sekka (Rust)` ジョブも success。
- ✅ T003/AC2 — 単体テストは次のとおり（coder の記録で 29件緑）。`bus.rs`: 番地探しの順と `unix-0`。`dict_path.rs`: 辞書の探し方。`engine.rs` の `cursor_bytes_become_characters` と `cursor_outside_or_inside_a_character_goes_to_the_end`: 漢字 のバイト 6 → 2、かんj の 7 → 3、kanj の 4 → 4、範囲外・負・文字の途中は末尾（E2）。`ibus_text.rs`: `(sa{sv}sv)` と `(sa{sv}av)`。打鍵の5テスト: aiu、kanji+Ctrl-J → かんじ、Enter で確定して FALSE、空のときの Ctrl-A・Enter・BackSpace・Ctrl-J は pass、離しは pass。
- ✅ T003/AC3 — `ibus-sekka/data/sekka.xml.in` の根は `component` で、name は `org.freedesktop.IBus.Sekka`、`<exec>@ENGINE_EXEC@ --ibus</exec>` を持つ。engine はちょうど1つで、sekka／ja／default／Sekka。Verify の ElementTree の検査は pass。
- ✅ T003/AC4 — コードで見たことを並べる。`factory.rs` の `create_engine` は `sekka` だけを受け、それ以外は `fdo::Error::InvalidArgs` を返す。呼ぶたびに `/org/freedesktop/IBus/Engine/N` を作り、作る処理は `catch_unwind` で包む。`engine.rs` の `process_key` は3通りの返し方を持つ（pass、handled、consumed+forward → commit と preedit を出してから FALSE）。`emit` は返答より前に `CommitText` と `UpdatePreeditText` を出す。`PREEDIT_MODE_CLEAR = 0`。`focus_out` は reset して何も確定しない。`reset` は finalize → commit → reset。`disable` は focus_out と同じ扱い。Approach の no-op のメソッドはすべてあり、`FocusId`・`FocusInId`・`FocusOutId` は無い。`main.rs` は `connection.closed().await` の後に save → free して終わる。`unsafe` は `sekka_ffi.rs` にしかなく（`grep -n unsafe src/*.rs` で、ほかのファイルには0件）、各ブロックの直前に `// SAFETY:` がある。DBus のメソッドは `with_ctx` の `catch_unwind` を通り、パニックのときの `ProcessKeyEvent` は `false`。N2: `eprintln!` は12か所あり、どれもパス・失敗の種類・コードだけを出す。keyval・プリエディット・確定の文字列は渡していない。SPDX `GPL-3.0-or-later` は7つのソースすべてにあり、コメントは英語。
- ✅ T003/AC5 — `flake.nix` の diff（313e5e9）は、devShell の `python3.withPackages` に `pytest-xdist` を、`nativeBuildInputs` に `ibus` を足しただけで、qemu・PyGObject は足していない。Verify の `ibus-daemon --version` と `python3 -c "import xdist, jeepney"` は pass。
- ✅ T003/IF1, T003/IF2, T003/IF3, T003/IF4, T003/IF5, T003/IF6, T003/IF7, T003/IF8（C ABI `sekka_keysym_from_ibus_key` を呼ぶ側。形と意味は T002/IF1〜IF8 の証拠のとおり）— `sekka_ffi.rs` の `key_from_ibus` は、T002 の宣言と同じ引数の並び（keyval, keycode, state, &mut u32, &mut u32, &mut c_int）で呼び、戻り値 1 のときだけ値を使う。
- ✅ T003/IF9, T003/IF10, T003/IF11, T003/IF12, T003/IF13, T003/IF14（エンジンの成果物: crate・起動・component・辞書・ログ）— crate `ibus-sekka`、bin `ibus-engine-sekka`、`sekka = { git = ".../libsekka", tag = "v0.19.0" }`、`--ibus` が無ければ usage を出して終わる、`COMPONENT_NAME` は `org.freedesktop.IBus.Sekka`、辞書の探し方（`dict_path.rs`、`option_env!("IBUS_SEKKA_DATADIR")`）、ログは標準エラーだけ。T004 のハーネスと T005 の package は、この形のまま使えている（T004 の e2e 37 passed、T005 の `nix build` は pass）。

Warnings (non-blocking):
- `sekka_ffi.rs` の `take_string` は、`sekka_*` が返した C 文字列を `CStr::from_ptr` で読んでから `sekka_free_string` で解放する。`CStr::from_ptr` は字面では `sekka_*` の呼び出しではないが、C ABI の戻り値を受け取るのに欠かせない部分で、`// SAFETY:` も付いている。憲章 6.5.0 原則 I の範囲（C ABI の呼び出し）に含まれると読んだ。

## T004 — e2e-ibus に隔離した ibus-daemon の E2E のハーネスと歩く骨組みのテストを作って pytest-xdist で通し、ルート CI に ibus-sekka と e2e-ibus のジョブを足す: pass

- ✅ T004/AC1 — `e2e-ibus/conftest.py` の `start_isolated_ibus` の作りは次のとおり。一時ディレクトリは `tempfile.mkdtemp(dir="/tmp", prefix="sekka-ibus-")`。dbus-daemon は servicedir の無い自前のもので、policy は写しである。ibus-daemon の環境は `build_daemon_env` で空から組み、`_ALLOWED_ENV` の assert を通す。引数は `build_daemon_argv`（`--panel=disable --emoji-extension=disable --config=disable --cache=none --address=unix:tmpdir=<root>/s --verbose`、`--replace` なし）。起動の前に `assert_ibus_isolation` を呼び、後始末は `_stop_group` が `os.killpg` で止め、`shutil.rmtree` で消す。T004 の Verify の `pytest -n 4 test_walking_skeleton.py test_isolation_invariants.py` は orchestrator の記録で exit 0（coder の記録で 37 passed）。E7 は `test_同時に起こした2つの隔離は何も共有せず互いに干渉しない` で確かめる（root・バス・IBus のアドレス・アドレスファイル・pid が別々で、交互に打っても混ざらない）。
- ✅ T004/AC2 — `test_walking_skeleton.py` は、`global_engine_name() == "sekka"`、`Kanji` の5打鍵が True、Ctrl-J の後の最後のプリエディットが `("preedit", "漢字", 2, True)`、Enter の返答が False で `("commit", "漢字")` の位置が `("reply", False)` より前であることを確かめる。Arch の ibus 1.5.35 での CI（e2e-ibus のジョブ）でも、4 workers で 37 passed。
- ✅ T004/AC3 — `.github/workflows/ci.yml` の diff は末尾に2ジョブを足すだけ。`ibus-sekka` は ubuntu-latest、rust 1.100.1、fmt・clippy `--locked -D warnings`、`[patch]` の検査、release の build、test `--locked`。`e2e-ibus` は `container: archlinux:latest` で、`bash .github/ci/e2e-ibus.sh` の1段だけ。Verify の YAML の比較（既存のジョブは base 01c61ac と同じで、新しいのは `{ibus-sekka, e2e-ibus}` だけ）は pass。`.github/ci/e2e-ibus.sh` は `set -euo pipefail` を持ち、`runuser -u tester -- ... python3 -m pytest -p no:cacheprovider -rA -n auto` を走らせる。`test_public_workflows.py::test_root_ci_jobs` の一覧は12ジョブになり、Verify で pass。
- ✅ T004/AC4 — `test_isolation_invariants.py` が拒むことを確かめるのは次のとおり: IBUS_ADDRESS・DISPLAY・WAYLAND_DISPLAY の漏れ、HOME・XDG・IBUS_ADDRESS_FILE が隔離先の外を指すことと欠けること、自前でないバス、`--replace`・`-r`・`--xim`・`--single`、4つの必須の引数の欠け、`--cache=auto`、隔離先の外のソケット、隔離の一時ディレクトリでない root。さらに `/proc/PID/environ`・`/proc/PID/cmdline` で、起こした daemon とエンジンが不変条件を満たすことを確かめる。N1: `grep -rn 'dbus-run-session\|\.config/ibus\|\.config/fcitx5' e2e-ibus/` で当たるのは docstring の「使わない」の1行だけ。実のパスは無い。
- ✅ T004/AC5 — `git diff --quiet 01c61ac HEAD -- e2e .github/ci/e2e.sh fcitx5-sekka/src/sekka.cpp windows-sekka` は差なし。`e2e-ibus/` の import は `ibus_helpers`・`conftest`・標準ライブラリ・jeepney・pytest だけで、`.planning` を読む行は無い。`e2e/fixtures/uppercase-rescue-dict.skk` は読むだけ（`sekka-dict-tool convert` の入力）。
- ✅ T004/AC6 — Log に orchestrator の CI の証拠がある。run 50481253119 は success、e2e-ibus は job 155763592614、ibus-sekka は job 155763592703。`gh run view` で読み直すと、head eda1acc、12ジョブすべて success だった。
- ✅ T004/IF1, T004/IF2, T004/IF3, T004/IF4, T004/IF5, T004/IF6, T004/IF7, T004/IF8（手元のコマンド。`.github/ci/e2e-ibus.sh` は IF6 と IF2 の2つの build をこの形で走らせる）— ハーネスは `ibus-sekka/target/release/ibus-engine-sekka` と `libsekka/target/release/sekka-dict-tool` を使い、無ければ `_require_executable` が build のコマンドを示して `pytest.fail` する（skip にはしない）。
- ✅ T004/IF9, T004/IF10, T004/IF11, T004/IF12, T004/IF13, T004/IF14（T003 の成果物を使う側）— `sekka.xml.in` の `@ENGINE_EXEC@` を置き換えて `IBUS_COMPONENT_PATH/sekka.xml` に置き、辞書は `XDG_DATA_DIRS/ibus-sekka/master-dict.db` から本番と同じ探し方で見つけさせる。`test_...不変条件を満たす` は、エンジンの cmdline が `["--ibus"]` であることを確かめる。
- ✅ T004/IF15, T004/IF16, T004/IF17, T004/IF18, T004/IF19, T004/IF20, T004/IF21, T004/IF22, T004/IF23（T006 に渡すハーネスの API）— `ibus_sekka` の fixture は `IBusSession` を返し、`process_key`・`tap`・`type_text`・`events`（commit・preedit・reply）・`clear_events`・`focus_out`・`focus_in`・`reset`・`daemon_log` と、定数 `SHIFT_MASK`〜`RELEASE_MASK`・`KEYVAL_RETURN`・`KEYVAL_BACKSPACE`・`keycode_of` がある。返答より前に届いたシグナルは `_call` の `_move_signals` が先に `events` に入れる。

Warnings (non-blocking):
- landing の親（6bd9c7a）は、記録の base（6cd255e）と違う。間の差は T005 のパスだけで T004 の files とは交わらない（冒頭を参照）。
- 門番は、`XDG_DATA_DIRS` に読むだけの `/nix/store/` の要素があることを許す（nix の ibus-daemon のラッパーが前に足すため）。書き込みのできない場所なので、N1 には反しない。

## T005 — 手元の木から ibus-sekka の Nix の package と GNOME・IBus の NixOS の仮想環境を作り、手確認の手順書と記録欄を書く: pass

- ✅ T005/AC1 — `nix/ibus-sekka-dev.nix` は `[patch]` のまま組む（Log に記録がある）。`cargoRoot`・`buildAndTestSubdir` は `ibus-sekka`。`postInstall` で `libexec/ibus-engine-sekka` に移し、`share/ibus/component/sekka.xml` の exec を `$out/libexec/ibus-engine-sekka --ibus` に置き換え、`share/ibus-sekka/master-dict.db` を作る。SKK-JISYO.L の commit 14a1df7… と sha256 c791f578… は `FetchSkkJisyo.cmake` の30行目・32行目と同じ。`meta.isIbusEngine = true`。T005 の Verify（`nix build`、出力の検査、`isIbusEngine` の eval）は orchestrator の記録で exit 0。
- ✅ T005/AC2 — `nix/ibus-sekka-manual-check-vm.nix` の中身: gdm と gnome を有効にし、`i18n.inputMethod` は type ibus で `engines = [ ibusSekkaDev ]`、hostName `sekka-ibus`、`users.users.sekka.isNormalUser`、`vmVariant` の memorySize 4096。Verify の drvPath の eval と hostName の検査は pass。`git diff --stat 01c61ac HEAD -- flake.lock` は空。flake.nix の T005 の diff は packages と nixosConfigurations を足すだけで、devShell は変えていない（qemu なし）。
- ✅ T005/AC3 — `ibus-sekka/docs/manual-check.md` には次がある: 準備1〜5（`nix build ... --out-link /tmp/sekka-ibus-vm`、`NIX_DISK_IMAGE="$HOME/.cache/sekka-ibus-vm/..."`、`run-sekka-ibus-vm`、マスター辞書の確かめ方）、確認の表の E9-1・SC4-1・SC4-2（「その時の第1候補」の書き方）・SC4-3（確定の文字が改行より先で、改行は1つ）、記録欄（日付・コミット・nixpkgs の rev・ibus と GNOME の版・PR のコメントの URL）。合否と備考の欄は空。
- ✅ T005/AC4 — 確認の表に SC5-1（Enter で改行）・SC5-2（BackSpace で1文字消える）・SC5-3（Ctrl-A で全選択）の行があり、どれも期待は「Sekka を使わないときと同じ」。
- ✅ T005/AC5 — 「入れる前の設定」の節（入力ソースの一覧、`pgrep -a ibus-daemon`／`fcitx5` の記録欄）と「外す手順」の節（入力ソースを外す、poweroff、qcow2 と out-link を消す）がある。手順はすべて仮想環境の中か、ホストの `/tmp`・`~/.cache/sekka-ibus-vm` だけを扱い、ホストの `~/.config/ibus`・`~/.config/fcitx5`・dconf に触れる手順は無い。R1 の注（「後から開いた方はユーザー辞書を開けず学習しない…知らせは M031 で足す」）もある。
- ✅ T005/AC6 — `tools/tests/test_ibus_manual_check.py` には17のテストがあり、節、5列、行、SC4 と SC5 の期待、学習の注、仮想環境とディスク、入れる前の設定、外す手順、ホストの設定に触れないこと、記録欄、R1、2か所への記録、SKK-JISYO.L の固定値、`isIbusEngine`、VM のモジュール、flake の出力を確かめる。Verify の `pytest tools/tests/test_ibus_manual_check.py tools/tests` は orchestrator の記録で 422 passed。
- ✅ T005/IF1, T005/IF2, T005/IF3, T005/IF4, T005/IF5, T005/IF6（T003 の成果物を使う側。ログの規定は T003/IF14 の証拠のとおり）— package は `ibus-sekka/data/sekka.xml.in` の `<exec>@ENGINE_EXEC@ --ibus</exec>` を `--replace-fail` で置き換え、`env.IBUS_SEKKA_DATADIR = $out/share` で辞書の探し方の最後の口を満たす。

Warnings (non-blocking):
- `ibus-sekka/docs/manual-check.md` は日本語だけで、`.en.md` の組が無い。PLAN の T005 Approach は、日英の組の検査を公開の M032 に回すと定めているので、その計画どおりである。
- SC4・SC5 の surface の手確認の記録（合否の欄と PR のコメント）はまだ空。E9 のとおり、作者が final の前に書く。

## Intent coverage

### SC2 — IBus の E2E のジョブがルート CI で並列（`pytest-xdist`）に走って緑で、fcitx5 版・Windows 版・libsekka の 既存のジョブも緑のまま。IBus の E2E は各テストが自前の dbus-daemon と ibus-daemon を持ち、テスト同士で何も 共有しない。: pass
- ✅ ルート CI run 50481253119（head eda1acc、wave 1 のプロダクトのコードはすべて入っている）は success で、`e2e-ibus (isolated ibus-daemon)` は `-n auto` の 4 workers で 37 passed。既存の libsekka・libsekka (Windows)・fcitx5-sekka・e2e・nix・master-dict・windows-sekka・windows-sekka TSF・tools・commitlint もすべて success。テストごとの隔離（E7、criterion SC2）は T004/AC1 の `start_isolated_ibus` と、2つの隔離を同時に動かすテストで確かめる。N1（judgment）: ハーネスの環境は空から組み（`_ALLOWED_ENV`）、`DISPLAY`・`WAYLAND_DISPLAY`・`IBUS_ADDRESS` は無く、HOME と XDG は `/tmp/sekka-ibus-*` の下にあり、自前の dbus-daemon は servicedir なしで `dbus-run-session` を使わず、引数に `--replace` は無い。門番と `/proc` の検査がこれを強制している。ハーネスに実の `~/.config/ibus`・`~/.config/fcitx5`・dconf のパスは無い。

### SC3 — 憲章に ibus-sekka が加わり（構成・責務分離・原則 I〜III・品質ゲートの表）、`CLAUDE.md` の構成表とコマンドに `ibus-sekka/` がある。: pass
- ✅ T001/AC1〜AC3 の証拠を見よ。憲章 6.5.0 は、構成（基本方針と構成図）、責務分離の4行と「判断」の行、原則 I・II・III の ibus-sekka の規定、5列の品質ゲートの表を持つ。`CLAUDE.md` の構成表とコマンドの節に `ibus-sekka/` がある（498642f）。T001 の Verify は exit 0。

### SC4 — IBus が既定のデスクトップで ibus-sekka を手で入れると、IBus の入力ソースの一覧に Sekka が出て、テキスト エディタで `Kanji` + Ctrl-J → 漢字、Enter で確定になる。: pass
- ✅ wave の水準で見たのは、成果物が揃っているかどうか。手で入れる対象（`packages.x86_64-linux.ibus-sekka-dev`、`meta.isIbusEngine = true`）、環境（`nixosConfigurations.ibus-sekka-manual-check`、GNOME と GDM、IBus の engines、drvPath の eval は pass）、手順書（E9-1・SC4-1〜3 の行と記録欄）が揃っている（T005/AC1〜AC3）。エンジンの能力（`Kanji` + Ctrl-J → 漢字、Enter で確定）は、T004 の walking skeleton が隔離した ibus-daemon 1.5.33 と 1.5.35 で通っている。E9（held-out、テストは `tools/tests/test_ibus_manual_check.py`）: T005 の Verify の記録で 422 passed、手順書の構造の検査を含む。仮想環境での作者の記録（E9 の証拠そのもの）はまだ空で、final で引く。brief の指示どおり、この wave ではそれで止めない。N4（judgment）: 「入れる前の設定」と「外す手順」があり、手順は仮想環境の中とリポジトリの外の一時ファイルだけを扱い、ホストの入力メソッドの設定には何も書かないと明記している（T005/AC5）。

### SC5 — 隔離した ibus-daemon の E2E で、Sekka が使わない Ctrl 付きのキー（例: Ctrl-A）と、何も打っていないときの Enter・BackSpace は、Sekka が何もせずアプリへ渡る。: pass
- ✅ この wave で SC5 を持つのは T005/AC4（エディタの surface の手順書の行 SC5-1〜3。期待は「Sekka を使わないときと同じ」）で、揃っている。エンジンの側では、T003 の `keys_with_nothing_typed_pass_without_signals` が、空のときの Ctrl-A・Enter・BackSpace・Ctrl-J が `KeyOutcome::pass()`（返答 FALSE、シグナルなし）になることを縛っている。E5・N5（criterion SC5）の E2E は、PLAN の Intent coverage で wave 2 の T006/AC7 が持つ。その E2E の判定は wave 2 の review で行う。

## Summary for orchestrator

- blocked findings: none
- repeat offenders: none
- warnings worth a human eye: 次の3つ。(1) SC4・SC5 の surface の手確認の記録（`ibus-sekka/docs/manual-check.md` の合否と記録欄、PR のコメント）は、作者が final の前に埋める必要がある（E9）。(2) T002・T004 の landing の親が、記録の base と違う（順に land したため）。間の差は他の task のパスだけで、files とは交わらない。(3) `sekka_ffi.rs` の `CStr::from_ptr` は、C ABI の戻り値を読む部分として憲章 6.5.0 原則 I の範囲内と読んだ。
