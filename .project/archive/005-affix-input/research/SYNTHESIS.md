# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md が既に決めていることだけを Settled として写す。新しい決定は置かない。 -->

## Settled

- `>` の扱い — `>` はローマ字のバッファにためる（何も無いところ・ローマ字の後ろ・変換した語の直後）。意味を持つのは Ctrl-J のときだけで、Ctrl-J を押さなければ今と同じ文字のまま確定する（INTENT SC1〜SC3・N1、ユーザーの裁定 M1・E3）
- 引き方 — `>` を含む読みはバッファ全体をそのまま1つの読みとして辞書で引く。完全一致と D-05 の生成候補だけで、あいまい検索（SymSpell・Jaro-Winkler）はかけない（INTENT SC1、M8・M9）
- 接頭辞と後ろの語は2回の変換に分ける（INTENT Scope: out、M2 (a)）
- 接尾辞 — 変換した語の表示中に `>` を打つと、その語を D-12 のとおり確定・学習してから `>` をためる（INTENT SC2・E4）
- 混入の修正 — `>` を含まない読みの変換では、`>` を含むキーにしか無い語を SymSpell・Jaro-Winkler を含めて出さず、`>` を含む読みで学習しない（INTENT SC4・E7、M3）。既存のユーザー辞書の記録は消さない・書き換えない（N5）
- 混入の経路 — SymSpell は全キーを索引に入れ（`dict_format.rs:284-286`、ユーザー辞書は `user_dict.rs:203-214`）、`あの>` の削除変形 `あの` が `lookup_dictionary` の経路3（`context.rs:1874-1890`）で当たる。ローマ字の索引は末尾が英字の見出しだけを除くので、接頭辞（`chou>`）は Jaro-Winkler の対象にもなる（`dict_format.rs:241-249`・`roman_index.rs:130-145`）。学習は候補の来たキー（`learn_pair.0`、`candidate.rs:195`）で記録する（evidence-codebase.md）
- 前例 — 区切りの `/`（D-219〜D-222）は、ローマ字があるときに前を確定して `/` をバッファの頭に置き、Ctrl-J で1つ外して変換し、BackSpace で戻せる（`context.rs:520-532`・`:1429-1462`、`capi.rs:334-337`）。`>` は外さずに読みに含める点が違う（evidence-codebase.md）
- 今の `>` — `is_romaji_char`（`capi.rs:72-88`）に無く、D-158 で確定の後ろに付けて出す（`capi.rs:350-356`、`context.rs:553-561`）。確定するものが無ければアプリへ素通し（evidence-codebase.md）
- 範囲外 — 送りありの接尾辞、Ctrl-R での登録と D-169 の変更、ガイドの特別表示、印を `>` 以外にすること、公開ミラー（INTENT Scope: out、M4〜M6）
- C ABI — 既存の関数の型と意味を変えない（INTENT N3、憲章「FFI境界規約」）
- 文書 — README（日英）に接頭辞・接尾辞の打ち方と登録中のカーソルキーを書く（INTENT SC5、DOCS-AUDIT #1 の fix-doc「R1-R3: 全部 recommended」）
- 検証の安全・言語・project Verify — M004 と同じ（INTENT Constraints・N4・SC6）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が libsekka（`>` をためる・引く、混入の修正）と隔離 fcitx5 の E2E（E7 の隠しテストを含む、フル辞書）を縦に通す（SC1〜SC4・SC6）。T002 が README の日英（SC5）。files は互いに素。
- **Pitfalls → tasks**: SymSpell とローマ字の索引の片方だけ直して漏れが残る → T001（2つの索引、master とユーザー辞書の両方の経路をそろえる）。索引の作り方を変えて既存の辞書ファイルとの互換を壊す → T001（検索の側で除き、辞書ファイルの形式は変えない）。`>` の判定を D-12 のフラッシュの前に置いて表示中の語を落とす → T001（E4）。`/` の経路や D-158 のほかの記号を変える → T001（N2）。E7 の隠しテストがフル辞書の不在で黙って skip する → T001（`SEKKA_E2E_REQUIRE_FULLDICT=1`）。

## User rulings

- 「M1-M7: 全部 recommended   R1-R3: 全部 recommended」（2026-11-28、define）
- 「M8-M9, E1-E8, N1-N5: 全部 recommended」（2026-11-28、define）

## Still unknown

- なし
