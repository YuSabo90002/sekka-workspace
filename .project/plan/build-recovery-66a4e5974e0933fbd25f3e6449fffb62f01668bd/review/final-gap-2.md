# Gap Review — 2: TIP が集めた Windows のキー（修飾を含む）が、libsekka の sekka_keysym_from_windows_key と変換キーの判定を通って、メモ帳などの実アプリで Ctrl-J の変換として働くこと

Reviewed HEAD: c46e51396da34024643d86868ad792d98e0781b1
Gap verdict: pass
Risk: TIP が集めた Windows のキー（修飾を含む）が、libsekka の sekka_keysym_from_windows_key と変換キーの判定を通って、メモ帳などの実アプリで Ctrl-J の変換として働くこと
Waves checked: 1, 2, 3, 4, 5

## Checked evidence

- **Check**: `nix develop --command bash -c 'export CARGO_NET_OFFLINE=true; cd windows-sekka && cargo test --offline --locked -p sekka-tip ctrl_from_key_state_; cd ../libsekka && cargo test --offline -q windows_key_map'`（review-gap-2 の sidecar、HEAD c46e513、Linux）
- **Observed**: sekka-tip: `ctrl_from_key_state_when_the_array_does_not_know_it`・`ctrl_from_key_state_shift_alt_and_win`・`ctrl_from_key_state_overrides_a_stale_array`・`ctrl_from_key_state_keeps_the_other_keys_of_the_array` で `test result: ok. 4 passed; 0 failed`。libsekka: `test result: ok. 7 passed; 0 failed`（`capi::tests::windows_key_map_feeds_the_key_entry_point` は `(0x4A, ch=0x0A, ch_plain=b'j', CTRL)` の写像で変換に入ることを確かめる）。コードの読み取り: `windows-sekka/tip/src/tsf/keys.rs:28-41` の `collect` は 11 の修飾キーを先に `GetKeyState`（`< 0`）で読み、その後の `GetKeyboardState` の配列を土台として `modifiers::key_states` に渡し、修飾のバイトを `GetKeyState` の結果で上書きする。`modifiers` と `ToUnicodeEx` 用の配列（`ch`）、Ctrl・Alt を外した配列（`ch_plain`）はすべてその結果から作られる。前回の blocked（HEAD 1917fe2）の原因だった「`GetKeyboardState` の配列だけに頼る」経路は無くなった。実アプリの証拠（作者の手確認、オーケストレータが中継した記録）: HEAD c46e513 の CI 成果物（run 48082928891 の `windows-sekka-x64`）を Windows 11 x64 25H2（26200.8037）の VM に入れ、メモ帳で `kanji`/`Kanji`/`kanJi`/`KAnji` + Ctrl-J、Enter → かんじ/漢字/感じ/漢字 が改行1つとともに確定（SC3-1〜SC3-4 合）。Edge のアドレスバーと textarea でも SC4-1〜SC4-8 合。Ctrl-S・Alt-F は preedit 無しでメモ帳・Edge に届く（SC5-3・SC5-4 合。前回は Ctrl-S が `s` になった）。PR #24 の手確認の記録（issuecomment-7521521714）の A6・A9 は「T009 で修飾を `GetKeyState` で読むようにした後は正しく働く」。残る弱み: CI の非ゲートの `windows-sekka TSF test host` は準備で `ActivateProfile 0x80004005` により 0/8 で、T009 で足した SendInput の打鍵と `[TSF-HOST] diag` の3つの値の比較は CI では取れていない。Windows の自動テストで Ctrl-J の実打鍵を見る層はまだ無く、実アプリでの成立は手確認が担っている。
- **Reference**: windows-sekka/tip/src/tsf/keys.rs:22-65; windows-sekka/tip/src/modifiers.rs:79, 126-180; libsekka/src/capi.rs（`sekka_keysym_from_windows_key`、`windows_key_map_feeds_the_key_entry_point`）; .project/tasks/T009-tip-modifiers-getkeystate.md; .project/review/wave-5.cycle1.md（Wave verdict: pass）; /tmp/claude-1000/s/222339128926/scratchpad/author-evidence-2.md 1〜4; https://github.com/YuSabo90002/sekka-workspace/pull/24#issuecomment-7521521714（SC3-1〜SC3-4・SC5-1〜SC5-4 合、A6・A9）; CI run 48082928891（ゲートのジョブ緑、TSF test host は準備で失敗）

## Finding

- **Found**: リスクは HEAD c46e513 で成り立つ。T009 で TIP が修飾を `GetKeyState` で読むようになり、Ctrl の取りこぼし（前回の blocked の原因）は単体テストで縛られ、作者の実機（メモ帳・Edge）で Ctrl-J が変換として働き、Ctrl-S・Alt-F がアプリに届くことが記録されている。libsekka の写像と変換キーの判定の側は前回と同じく正しい。TSF テスト用ホストが準備で失敗するため、実打鍵の自動の回帰の検出は手確認に頼っている（非ゲートの既知の弱み、このリスクの成立は妨げない）。
- **Fix direction**: none
