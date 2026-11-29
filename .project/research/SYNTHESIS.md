# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- 絞り込みの規則 — 本体の読みの候補のうち、ヒントの読みのぴったり一致の候補に含まれる字を1文字でも持つものだけを、元の順で残す。0件なら絞り込まない（INTENT SC1・SC2、「2: a」「3: a」「4: a」、ddskk `skk-hint-limit`）
- 区切りと範囲 — 区切りは設定 `HintKey`（既定 `;`）の最初の1つ。先頭が大文字・送り仮名なし・本体の読みにかながあるときだけ働き、それ以外は今と同じ（INTENT SC1・SC3、「1: a」「5: a」）
- 表示と読み — プリエディットは打ったとおり、ガイドは絞り込んだ第1候補、学習・登録・切り替えは本体の読み、Ctrl-L は打ったローマ字全体（INTENT SC4、「6: a」「7: a」「8: a」）
- 設定と C ABI — `HintKey` は英字・数字・空白・`-`・`/`・`>` を選べない。`StickyShiftKey` と同じなら sticky shift を優先。ヒントのキーは新しい C ABI 関数で渡し、`sekka_context_set_key_options` は変えない（INTENT SC5、「9: a」「11: a」）
- 版 — 両サブツリー 0.9.0、SONAME `libsekka.so.0.9`、下限 `>=0.9.0`。書き換える所は M011 と同じ（INTENT SC7、「10: a」、`.project/archive/011-version-0-8-0/tasks/T001-version-0-8-0.md`）
- 既存の仕組み — 候補は `libsekka/src/context.rs` の `build_candidate_list_for`（Ctrl-J とガイドが共用）が作り、ぴったり一致の引きは `lookup_dictionary_exact` がある。`;` は `is_romaji_char`（`libsekka/src/capi.rs`）でローマ字バッファに入る文字。sticky shift の状態は `capi.rs` の `SekkaContextFfi.keys`（`key_options.rs` の `KeyState`）（evidence-codebase.md、orchestrator の確認）
- 検証の安全・言語・project Verify — M011 と同じ。`readelf` を grep するところは `LC_ALL=C`（INTENT Constraints・N5）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が libsekka にヒントの分割・ぴったり一致の引き・絞り込み・新しい C ABI 関数・版 0.9.0 を入れ、T002 が fcitx5-sekka の設定 `HintKey`・C ABI の呼び出し・GoogleTest・E2E・README・版 0.9.0 を入れて SC1〜SC8 を確かめる（M010 と同じ形）。
- **Pitfalls → tasks**: ヒントのローマ字を大文字のまま `analyze_input` に通すと送り仮名と読まれる（`Kandou;Aida`）→ T001 は区切りで分けてから本体だけを判定する。`romaji_to_kana` に区切りごと通すと読みに `;` が混ざり学習・登録が汚れる（N3）→ T001。`;` 以外の `HintKey`（`+` など）は今は `commit_with_trailing_char` で確定してしまう → T001 はヒントの対象になる入力のときだけ区切りをバッファに入れる。新しい設定キーは `e2e/test_config_trigger_key.py` のちょうど一致の集合とぶつかる（LESSONS.md）→ T002 は SC8 の例外として集合に `HintKey` を足す。SONAME が変わるので fcitx5-sekka は cinstall の後に再ビルドが要る → project Verify の順。

## User rulings

- 「1:SKKにある機能で、多数の候補の中からヒントを与えて絞り込む機能を実装します。ただし通常;を使いますがsticky shiftとキーが重複するので、キーバインドを変更する機能をまだ持っていないのであればそれを検討する必要が有るかもしれないです。 2:Issue#1は閉じます」（2026-11-29、define）
- 「1: a 2: a 3: a 4: a 5: a」（2026-11-29、define）
- 「6: a 7: a 8: a 9: a 10: a 11: a」（2026-11-29、define）
- 「端のケース: 全部おすすめ、禁止事項: 全部おすすめ」（2026-11-29、define）
- 「#11 accept-drift, #12 accept-drift approve」（2026-11-29、define の INTENT 承認）

## Still unknown

- なし
