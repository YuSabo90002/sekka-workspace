# Final Review — reused full wave

Reviewed HEAD: a1661171584b41e5b96856b58d55bf9b31413f8b
Overall verdict: pass
Source review: .project/review/wave-1.cycle1.md
Source commit: dc1c2a53471a87751871d05f251064a9f1db4482

## Success criteria

### SC1 — SandS を ON にすると、`Space押す → k → Space離す → a n j i → Ctrl-J` で、`Kanji` + Ctrl-J と同じ「漢字」の候補が出て確定できる（E2E で確定文字列を確かめる）。

- **Verdict**: met
- **Check**: Walkthrough 1 — 隔離 fcitx5 で `SandS` を true にし、`Space押す → k → Space離す → a n j i → Ctrl-J` を DBus の `ProcessKeyEvent` で送り、Return で確定（`e2e/test_sands_sticky.py::test_SC1_…`、T002 の orchestrator Verify の E2E で実行）
- **Observed**: Space の押しは handled=True で何も出ず、`k` の後のプリエディットが `K`、Space の離しで確定も転送も無い。`anji` + Ctrl-J でプリエディット `漢字`、Return で `CommitString` が `["漢字"]`。
- **Reference**: .project/review/wave-1.cycle1.md — SC1; evidence: `test_SC1_SandSでSpaceを押している間のkが大文字になり漢字に変換して確定できる` が pass（ledger の E2E、20件の `test_sands_sticky.py` すべて pass）。確定文字列 `["漢字"]` を確かめている。held-out E1（`test_E1_Spaceを押している間の英字以外はShiftなしで処理し離してもSpaceを出さない`）、E2（`test_E2_押しが重なる打鍵は英字の押しの時点でSpaceが押されているかで決まる`）、E3（`test_E3_候補ウィンドウを開いている間のSandSはShift英字またはSpaceと同じ`）はすべて pass。judgment N1: libsekka・fcitx5-sekka の差分に keysym・押し下げの状態・打鍵列を書き出すログ（`FCITX_INFO`・`FCITX_DEBUG`・`eprintln!`・`println!`・`log::`・`dbg!`・`std::cerr`）の追加は無い（`git diff 4415ca4 dc1c2a5 -- libsekka fcitx5-sekka e2e` の grep で0件）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）

### SC2 — SandS が ON でも、Space を単独で押して離すと Space が1つ入る（OFF のときの Space と同じ結果）。押しっぱなしのオートリピートで押しイベントが繰り返し来ても Space は増えず、離したときに1つだけ入る。

- **Verdict**: met
- **Check**: Walkthrough 2 — SandS OFF の `ka` + Space の確定を基準にし、SandS を ON にして `ka` の後に Space の押しを4回送ってから離す。空の状態でも押し4回の後に離す（`e2e/test_sands_sticky.py::test_SC2_…`）
- **Observed**: 押している間は確定も転送も無く、離しで OFF のときと同じ確定列が1回だけ出た。空の状態では離しで Space の押しの転送がちょうど1つ（確定なし）。
- **Reference**: .project/review/wave-1.cycle1.md — SC2; evidence: `test_SC2_SandSでもSpaceの単独の押し離しはSpaceが1つでオートリピートでも増えない` が pass（ledger）。held-out E4（`test_E4_変換キーがSpaceでSandSもONなら単独の押し離しで変換し押している間の英字は大文字`）、E5（`test_E5_Spaceを押している間のフォーカスアウトとリセットで押している状態を捨てる`）、E6（`test_E6_押しを見ていないSpaceの離しは素通しする`）、E7（`test_E7_修飾キーと一緒に押したSpaceはSandSの対象外`）はすべて pass。judgment N3: Space の押し・離しの状態を書き出すログの追加は無い（N1 と同じ grep で0件。`key_options.rs` に出力の呼び出しは無い）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）

### SC3 — sticky shift のキーを `;` にすると、`; k a n j i → Ctrl-J` で「漢字」になり、`; ;` で `;` が1つ入る。

- **Verdict**: met
- **Check**: Walkthrough 3 — `StickyShiftKey` を `semicolon` にし、`; k a n j i → Ctrl-J` → Return、続けて `; ;` → Return（`e2e/test_sands_sticky.py::test_SC3_…`）
- **Observed**: `;kanji` + Ctrl-J でプリエディット `漢字`、Return で `["漢字"]` が確定。`;;` でプリエディット `;`、Return で `[";"]` が確定。
- **Reference**: .project/review/wave-1.cycle1.md — SC3; evidence: `test_SC3_stickyのキーをセミコロンにするとkanjiが漢字になりセミコロン2つでセミコロンが1つ入る` が pass（ledger）。held-out E8（`test_E8_セミコロンの次の数字や記号はセミコロンを入れてから通常どおり`）、E9（`test_E9_セミコロンの次のBackSpaceはstickyを取り消すだけで何も消さない`）、E10（`test_E10_セミコロンの次の文字にならないキーはセミコロンを入れてから通常どおり`）、E11（`test_E11_セミコロンを押した直後はプリエディットにセミコロンを仮に表示し次の英字で大文字に置き換える`）、E12（`test_E12_セミコロンの後のフォーカスアウトでstickyを捨て何も確定しない`）、E14（`test_E14_stickyとSandSが両方ONでセミコロンの後にSpaceを押してkはKが1つ`）はすべて pass。judgment N4: sticky の状態・打鍵列を書き出すログの追加は無い（N1 と同じ grep で0件）。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）

### SC4 — 既定は両方 OFF で、OFF のときは Space の長押し・`;` の入力を含め、挙動が今と同じ（既存の単体テスト・ctest・E2E の期待値を変えずに通る）。例外は1か所だけ: 設定のキーの集合をちょうど一致で固定する `e2e/test_config_trigger_key.py:117` の期待の集合に、SC5 の `SandS`・`StickyShiftKey` を足す（C2）。そのテストの他の assert と、ほかの既存テストの期待値は変えない。

- **Verdict**: met
- **Check**: Walkthrough 4 — 既定の設定で既存の E2E を全部流す（T002 の orchestrator Verify の `(cd e2e && pytest …)`）、および `e2e/test_sands_sticky.py::test_SC4_…`（`ka` の後の Space の長押しと離し、`;k`）
- **Observed**: 既存 E2E を含め `313 passed, 1 xfailed`（xfail は既存の `test_fuzzy_search.py` の1件）。既定では `ka` の後の Space は確定（D-158）、続く押しは確定に足されず、離しは handled=False で何も出ない。`;k` はプリエディット `;k`（`;` はローマ字の文字のまま）。
- **Reference**: .project/review/wave-1.cycle1.md — SC4; evidence: 既存テストの期待値の変更は `e2e/test_config_trigger_key.py:117` の集合への2要素の追加だけ（C2 の例外どおり、`git diff 2592770^ 2592770 -- e2e/test_config_trigger_key.py`）。T001 の `capi.rs` の既存テストの hunk は無く、他の既存の E2E・GoogleTest のファイルは変更なし。ledger: cargo test `542 passed; 0 failed; 1 ignored`、ctest 101/101、E2E `313 passed, 1 xfailed`。`test_SC4_既定ではSpaceの長押しとセミコロンが今と同じ` が pass。コード上も両方 OFF の離しは `is_inactive()` で 0、押しは Shift のビットを除くだけで既存の `process_press` へ流れ、フロントエンドの変換キーの判定は SandS ON の Space 以外は今と同じ。edge E16（criterion SC4）・prohibition N5（criterion SC4）はこの SC の文言どおりで満たす。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 でのキー入力（アプリに確定する文字列）

### SC5 — fcitx5 の Sekka の設定に「SandS」（真偽、既定 OFF）と「sticky shift のキー」（空なら OFF、既定は空）が出て、値を変えて設定を読み直すとすぐ効く（E2E で隔離 fcitx5 の設定を変え、SC1・SC3 の打鍵の結果が変わることを確かめる）。sticky shift のキーには印字できる記号（英数字・Space 以外）だけを受け付ける。

- **Verdict**: met
- **Check**: Walkthrough 1〜3 — `Controller1.GetConfig`（`fcitx://config/addon/sekka`）で desc と既定値を見て、`SetConfig` で `SandS=True`・`StickyShiftKey=semicolon` にして SC1・SC3 の打鍵を送り、OFF・空に戻して再び送る。`StickyShiftKey=a` で `aka` を打つ（`e2e/test_sands_sticky.py::test_SC5_…`・`test_E13_…`）
- **Observed**: desc で `SandS` は Boolean、`StickyShiftKey` は Key。既定の value は `("s","False")` と `("s","")`。OFF では SC1・SC3 の打鍵が `漢字` にならず、`SetConfig` の直後（fcitx5 の再起動なし）に両方 `漢字` になり、戻すと再び効かなくなった。`StickyShiftKey=a` では `aka` がそのまま `aka`。
- **Reference**: .project/review/wave-1.cycle1.md — SC5; evidence: `test_SC5_設定にSandSとStickyShiftKeyが出て既定はOFFと空で変えるとすぐ効く` と `test_E13_StickyShiftKeyに英字を設定してもstickyは効かず今と同じ入力になる` が pass（ledger）。設定は `fcitx5-sekka/src/sekkaconfig.h` の `FCITX_CONFIGURATION` に `fcitx::Option<bool> sands{…"SandS"…, false}` と `fcitx::Option<fcitx::Key> stickyShiftKey{…"StickyShiftKey"…, fcitx::Key()}` で足され、独自のファイルや環境変数は使っていない（prohibition N6、criterion SC5）。受け付ける値は libsekka の `is_valid_sticky_keysym`（0x21〜0x7E で英数字以外）、`a`・`1`・Space が拒否されることは C ABI テスト `rejected_sticky_keys_disable_sticky_shift_but_keep_sands` と GoogleTest `KeyOptionsTest.RejectedStickyKeyKeepsStickyShiftOff` が pass（edge E13、criterion SC5）。held-out E15（`test_E15_キーを押している最中に設定が変わると押している状態とstickyを捨てる`）が pass。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5 の Sekka の設定（fcitx5-configtool）

### SC6 — `fcitx5-sekka/README.md` と `fcitx5-sekka/README.en.md` に、2つの機能・設定項目・打鍵の例（SC1・SC3 と同じもの）・端の挙動（E1・E8・E9）が同じ内容で書かれている（憲章 III「独自バインディングは文書化」、README.en.md は README.md と同じ内容）。

- **Verdict**: met
- **Check**: Walkthrough 1 — `git show dc1c2a5:fcitx5-sekka/README.md` と `git show dc1c2a5:fcitx5-sekka/README.en.md` を開いて、`SandS`・`StickyShiftKey`・SC1 と SC3 の打鍵の例・E1・E8・E9 の挙動・既定は OFF を探す（`git diff 2592770^ 2592770 -- fcitx5-sekka/README.md fcitx5-sekka/README.en.md` で確認）
- **Observed**: 日本語版・英語版ともに、SandS の表（スペースを押す → `k` → 離す → `anji` + Ctrl-J = 漢字、単独の押し離しでスペース1つ）、E1 の段落（英字以外は Shift なしで働き、離してもスペースは出ない）、sticky shift の表（`;` `kanji` + Ctrl-J = 漢字、`;` `;` = `;` 1つ）、E8（`;` `1` → `;1`）、E9（BackSpace は取り消すだけで何も消さない）、既定 OFF・IM の無効化で効かない、設定表の `SandS`（OFF）と `StickyShiftKey`（空）が同じ内容で書かれていた。
- **Reference**: .project/review/wave-1.cycle1.md — SC6; evidence: 両方の README に「SandS と sticky shift」（`### SandS and sticky shift`）の節と設定表の2行がある。内容を突き合わせて同じであることを確かめた（上の T002/AC6）。edge E17・prohibition N7 は dismissed。
- **Finding**: none
- **Fix direction**: none
- **Surface**: fcitx5-sekka の README

### SC7 — project Verify（tools/tests・cargo build/cinstall/test・`cargo clippy --all-targets -- -D warnings`・`cargo fmt --check`・cmake・ctest・`e2e/` の pytest）が、レビュー対象 HEAD ですべて通る。

- **Verdict**: met
- **Check**: none
- **Observed**: T002 の orchestrator Verify は PLAN.md の Project verify と同じコマンド列（違いは E2E の `--basetemp` だけ）で、base `252e5ce` + T002 の patch（= `2592770` の木）で exit 0（ledger: `result: pass`・`exit_code: 0`、tools/tests `60 passed`、cargo test 542 passed・1 ignored、clippy・fmt 通過、ctest `100% tests passed, 0 tests failed out of 101`、E2E `313 passed, 1 xfailed in 345.87s`）。Reviewed HEAD `dc1c2a5` と `2592770` の差は `.project/build/verify-ledger.jsonl` だけなので、レビュー対象 HEAD の成果物と同一。edge E18 は dismissed。judgment N2: 差分の E2E に `dbus-run-session`・`.config/fcitx5`・`expanduser` は無く（`git diff 4415ca4 dc1c2a5 -- e2e` の grep で0件）、`e2e/test_sands_sticky.py` は `conftest.py` の隔離ハーネスの `sekka_session_factory` だけでセッションを作り、設定は `Controller1.SetConfig` で隔離 fcitx5 に送っている。
- **Reference**: .project/review/wave-1.cycle1.md — SC7
- **Finding**: none
- **Fix direction**: none
