# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28（Audited HEAD f1a7854c6f761590e07e0d8cfa85231f3b64484a、M006 の PR #6 の merge）
Checks run:
- sidecar の `libsekka/` で `cargo test --offline` → lib `481 passed; 0 failed; 1 ignored`、bin（sekka-dict-tool）21 passed、tests/realtime_guide 14・romaji_debt 3・slash_separator 18・uppercase_rescue 1 passed、doc-tests 0
- sidecar の `libsekka/` で `cargo fmt --check` → 差分なし（exit 0）
- sidecar の `libsekka/` で `cargo clippy --offline --all-targets -- -D warnings` → 警告なしで Finished
- sidecar で `wc -l`（公開サブツリー・e2e・tools の追跡ファイル）、`grep -rn -i 'TODO|FIXME|XXX|HACK|unimplemented!|todo!'`、`grep -rn 'xfail|skip(|#[ignore'`、`grep -n -i append libsekka/src/capi.rs`、`git log --format= --name-only af0ddd7..HEAD -- libsekka fcitx5-sekka e2e tools .github`
- primary（読み取りのみ）で `git for-each-ref refs/tags/mirror refs/heads/pub refs/remotes/*-public`、`git log mirror/libsekka..f1a7854 -- libsekka fcitx5-sekka`（0件）
- ctest・e2e の pytest・tools/tests は実行していない（`cargo cinstall` と `cmake --install` を要し、隔離 fcitx5 を起動するため）。M006 ship 時の project Verify の記録は「tools/tests 60 passed、lib 481 passed、clippy・fmt 通過、ctest 通過、e2e 269 passed + 1 xfailed」（`.project/archive/006-release-0-7-1/review/FINAL.md:32`）

## Map

- **Stack**: Rust の crate `sekka` 0.7.1（`libsekka/Cargo.toml:3`、edition 2021、crate-type cdylib/staticlib/rlib、依存 sled 0.34.7・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、dev に criterion 0.5・tempfile）。C ABI は cbindgen + cargo-c（`[package.metadata.capi]`）。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.7.1（`fcitx5-sekka/CMakeLists.txt:2`、`find_package(Fcitx5Core 5.1.13 REQUIRED)` `:17`、`Fcitx5ModuleNotifications`、`pkg_check_modules(SEKKA ... sekka>=0.7.1)` `:29`、`-Wall -Wextra -Werror` `:33`、GoogleTest は `-DENABLE_TEST=ON`）。E2E は Python の pytest + jeepney（`flake.nix` の dev shell）。ツールは bash（`tools/mirror.sh`）と Python（`tools/commitlint.py`）。開発環境は Nix flake（fenix の latest ツールチェーン、`flake.nix`）、CI は GitHub Actions（ubuntu の Rust ジョブ、archlinux コンテナの C++・e2e ジョブ）。
- **Entry points**: (1) libsekka の C ABI — `libsekka/src/capi.rs` の `extern "C" fn sekka_*` 30個（`sekka_context_new` `:695` 〜 `sekka_context_trigger` `:1652`）。(2) `libsekka/bin/sekka-dict-tool.rs` — サブコマンドは `convert`（SKK 辞書 → マスター辞書）と `dump`（ユーザー辞書の表示）の2つだけ（`:381`・`:449`）。(3) fcitx5 アドオン `fcitx5-sekka/src/sekka.cpp` — `SekkaEngine`（activate/deactivate/keyEvent/reset/reloadConfig/setConfig/save、辞書の open/close/apply、通知）と入力コンテキストごとの `SekkaState::keyEvent` `:77`。(4) `libsekka/examples/`（inspect-candidates・make-legacy-user-dict）と `benches/conversion_bench.rs`。
- **Architecture**: fcitx5 の `SekkaState::keyEvent` がキーを keysym と修飾ビットに直し、設定のトリガーキー（既定 Ctrl+J、`sekkaconfig.h`）なら `sekka_context_trigger`、それ以外は `sekka_context_process_key_event` を呼ぶ（`sekka.cpp:144-155`）。消費されたら `checkAndCommit`（`sekka_context_poll_output` の確定文字列）・`updatePreedit`・候補リスト・登録パネル・ガイドのタイマーを fcitx5 の標準 API に写し、`sekka_context_take_forward_key` が立っていれば `forwardKey` する（`:157-185`）。libsekka 側は、キーの振り分け（選び直し表 `handle_selecting_key`、入力 `dispatch_input`、`route_key`、登録 `handle_registration_key`）が `capi.rs:128-980` にあり、状態と変換は `context.rs`（`SekkaContext`、登録は入れ子の `registration` セッション）、候補の組み立ては `candidate.rs`・`conversion.rs`、ローマ字は `romaji.rs`・`kana_romaji.rs`、あいまい検索は `symspell.rs`・`fuzzy.rs`（Jaro-Winkler）・`roman_index.rs`、辞書は `dictionary/`（mmap の不変マスター辞書 `immutable_dict.rs`・形式 `dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）。モノレポ（private）が canonical で、`tools/mirror.sh` が `libsekka/`・`fcitx5-sekka/` を公開2リポジトリへ commit 単位で再生する。
- **Conventions**: Rust は snake_case／PascalCase、公開サブツリー内のコメントは英語で、決定番号（`D-158`・`D-177` など、`.planning/` 時代の番号）を根拠として本文に書く。FFI は `catch_unwind`、`unsafe` は `capi.rs` と `immutable_dict.rs` の `Mmap::map` 1か所だけ（`grep -c unsafe` で context.rs・candidate.rs は0、immutable_dict.rs は1）。テストは各モジュール末尾の `#[cfg(test)]`（説明的な英語の関数名）と `libsekka/tests/`、C++ は GoogleTest（`TEST`/`TEST_F` 86本）、E2E は日本語の関数名の pytest（206本の `def test_`、マーカー `e2e`・`fulldict`・`slow`）。モノレポのコミットは日本語で、GSD Path の件名（`T###:`・`plan:`・`build:`・`ship:`）と Conventional Commits を `tools/commitlint.py` が判定する。公開ミラーへは英語の Conventional Commits（`chore(libsekka): release 0.7.1` など）を `--messages` で渡す。両サブツリーの版は同じ番号。
- **Maturity**: libsekka の Rust テストは全通過（481 + 1 ignored、ほか 57、今回実行）、clippy・fmt も通過（今回実行）。ctest と E2E は M006 ship 時に全通過（E2E 269 passed + 1 xfailed、未実行・記録の参照）。ソースの TODO/FIXME/`todo!`/`unimplemented!` は0件（`capi.rs` の "folded todo" は `.planning` 時代の申し送りを片付けた記録のコメント）。スキャフォールドに見える未到達のコードは見つからなかった。CHANGELOG・NEWS は無い。
- **Recent activity**: GSD Path へ移行（`af0ddd7`）してから M001〜M006 を 2026-11-25〜28 に出荷。M001 double-caps-and-cleanup（`KAnji` の救済、RSS 計測、文書整理）、M002 release-0-7-0-prep（mirror.sh の `--messages`、commitlint、0.7.0）、M003 stability-and-ci（ルート CI に tools-tests・e2e ジョブ、ガイドのテストの不安定の修正）、M004 registration-cursor（登録ポップアップのカーソル）、M005 affix-input（`>` の接頭辞・接尾辞、混入の修正）、M006 release-0-7-1（版上げと下限 `sekka>=0.7.1`、公開）。`af0ddd7..HEAD` でもっとも多く触れたのは README 4本（各4回）、次に `context.rs`（3）・ルート CI（3）。`mirror/libsekka` と `mirror/fcitx5-sekka` はどちらも `f1a7854` を指し、`pub/*` と `*-public/master` は公開の 0.7.1 のコミット（`2878e88`・`6840dc1`）で一致する。公開待ちのサブツリーのコミットは0本。

## Finding: 公開待ちは無く、モノレポと公開ミラーは 0.7.1 で一致している

- **Claim**: `refs/tags/mirror/libsekka` と `refs/tags/mirror/fcitx5-sekka` はともに `f1a7854`。`pub/libsekka` = `refs/remotes/libsekka-public/master` = `2878e88`「chore(libsekka): release 0.7.1」、`pub/fcitx5-sekka` = `refs/remotes/fcitx5-sekka-public/master` = `6840dc1`「chore(fcitx5-sekka): release 0.7.1 and require libsekka >= 0.7.1」。`git log mirror/libsekka..f1a7854 -- libsekka fcitx5-sekka` は0件。
- **Source**: primary で `git for-each-ref --format='%(refname) %(objectname:short) %(subject)' refs/tags/mirror refs/heads/pub refs/remotes/libsekka-public refs/remotes/fcitx5-sekka-public`、`git log --oneline mirror/libsekka..f1a7854 -- libsekka fcitx5-sekka`
- **Confidence**: high（ローカル参照）／公開リモートの現在の状態は fetch していないので最後の fetch 時点
- **Why it matters here**: M007 はまっさらな状態から始まる。サブツリーに触れる変更をすれば、次の公開（0.7.2 か 0.8.0）で M002・M006 と同じ版上げと英語メッセージが要る。

## Finding: 状態機械の「キーの振り分け」は context.rs ではなく capi.rs にある

- **Claim**: `capi.rs`（6004行、うち `#[cfg(test)]` は `:1692` 以降）の FFI 以外の関数 `handle_selecting_key` `:128`・`is_selecting_table_key` `:219`・`dispatch_input` `:313`・`route_key` `:427`・`would_forward_outside_registration` `:481`・`registration_cursor_key` `:503`・`handle_registration_key` `:566` が、どの状態でどのキーを何に割り当てるか（Ctrl-J/N/P/M/G/A/U/I/K/L/E/R の表 `:150-186`、登録中の手順1〜6）を決める。`context.rs`（7122行、テストは `:2038` 以降）は状態とその操作（`push_registration_draft` など）を持つ。
- **Source**: `grep -n -E '^fn ' libsekka/src/capi.rs`、`grep -n '#\[cfg(test)\]' libsekka/src/capi.rs libsekka/src/context.rs`、`sed -n 140,190p libsekka/src/capi.rs`
- **Confidence**: high
- **Why it matters here**: キー操作を変える task は `capi.rs` と `context.rs` の両方を files に入れることになる（M004 T001・M005 T001 がそうだった）。この2ファイルは並行 task で衝突しやすい。

## Finding: "append" の古い英語コメントは capi.rs に1か所、context.rs に1か所

- **Claim**: M004 の wave レビューが挙げた2か所（`.project/archive/004-registration-cursor/review/wave-1.cycle1.md:27,77`）は今も残る。1つは `libsekka/src/capi.rs:638-639`「6. Everything else -> the inner step; a printable-ASCII miss appends to the word instead (D-177/D-158).」、もう1つは `libsekka/src/context.rs:1089-1091` の `push_registration_draft` の doc「but always appending since there is no per-key commit to attach to here」。実装は `session.insert_at_cursor(...)`（`context.rs:1105`）でカーソル位置に挿入する。2つとも capi.rs にあるのではなく、ファイルが分かれている。同じ doc の `:1088` は1行が100字を超える（rustfmt はコメントを折り返さないので `cargo fmt --check` は通る）。
- **Source**: `sed -n 630,645p libsekka/src/capi.rs`、`sed -n 1085,1105p libsekka/src/context.rs`、`grep -n 'always appending' libsekka/src/*.rs`
- **Confidence**: high
- **Why it matters here**: コメントだけの修正で挙動・テストは変わらないが、公開サブツリーに入るので公開ミラーの次の版に乗る。task の files は capi.rs と context.rs の2つ。

## Finding: 登録ポップアップで変換の直後（第1候補の表示・選び直し中）は ←/→/Home/End/Delete が何もしない

- **Claim**: M004 の D3 (a) の決定どおり、登録する単語の中のカーソルキーは、ローマ字の打ちかけ・変換の表示・選び直しの間は何もしない（何も確定しない）。README にもそう書いてある（`fcitx5-sekka/README.md:78-79`、`libsekka/README.md:44-45`）。D3 (b)（先に確定してから動く）は M004 で選ばれず、Scope: out に記録された（`.project/archive/004-registration-cursor/intent/INTENT.md:65`、SYNTHESIS `:9`）。M004 の wave レビューも「変換直後は ←/→ などが効かず、別のキーで確定するまで待つ」を非ブロッキングの注意として残した（`wave-1.cycle1.md:77`）。
- **Source**: 上記ファイルと行
- **Confidence**: high
- **Why it matters here**: これを変えるのは、README に書いた既存の挙動の変更（D3 の決定のやり直し）で、E2E `e2e/test_registration_cursor.py` の期待値と README 4本の記述も変わる。

## Finding: E2E に strict の xfail が1本残る（`Henka` で「変換」が上位5件に入らない）

- **Claim**: `e2e/test_fuzzy_search.py:177-215` の `test_脱落_Henkaでは変換が上位5件に含まれる` は `@pytest.mark.xfail(strict=True)`。理由は、SymSpell 第2層の導入で tier1 が 270件に膨らみ、「変換」が rank 262 に沈んだこと（候補は消えていない）。解消の方向として「SymSpell 層の件数上限」か「tier1 内のソート基準の見直し」が理由文に書かれている。M006 ship 時の E2E も `269 passed + 1 xfailed`（`.project/archive/006-release-0-7-1/review/FINAL.md:32`）。ほかの skip は、フル辞書が無いとき（`conftest.py:355-365`、`SEKKA_E2E_REQUIRE_FULLDICT=1` なら fail）と strace が無いとき（`test_no_network.py:179`）だけ。Rust の `#[ignore]` は計測専用の1本（`user_dict.rs:1494`）。
- **Source**: `grep -rn -E 'xfail|skip\(|skipif|#\[ignore' e2e libsekka`、`sed -n 170,215p e2e/test_fuzzy_search.py`
- **Confidence**: high
- **Why it matters here**: 候補の並び（tier 設計）に手を入れると、この xfail が XPASS に変わって strict のため失敗する。逆に並びを直す milestone なら、これが受け入れの判定に使える。

## Finding: ユーザー辞書の語を消す・直す手段が無い

- **Claim**: `sekka-dict-tool` のサブコマンドは `convert` と `dump` だけ（`libsekka/bin/sekka-dict-tool.rs:381,449,464`）。`user_dict.rs` に `fn delete`・`fn remove` は無い。C ABI 30個にも削除の関数は無い（`grep -n 'extern "C" fn sekka_' libsekka/src/capi.rs`）。README は登録（Ctrl-R）と MRU の学習を書くが、誤って登録・学習した語の消し方は書いていない（`grep -n -E '削除|消す|delete|remove'` は登録中の BackSpace/Delete の記述だけ）。
- **Source**: 上記コマンド
- **Confidence**: high
- **Why it matters here**: 登録（M004 以前から）と学習があるのに取り消しが無い。M005 は既存の `>` 付きの学習の記録を消さない（N5）と決めており、残った記録を利用者が掃除する手段も無い。

## Finding: SKK の機能のうち、意図的に入れていないものが README と M005 の Scope: out に列挙されている

- **Claim**: 対応していないと README が明記するのは、送り仮名付きの接尾辞、Ctrl-R での接頭辞・接尾辞の登録、送り仮名付きの変換での Ctrl-R（何もしない）、数字キーによる候補の番号選択（本家に無いため）、全角「＞」を印にすること（`fcitx5-sekka/README.md:37-39,59-60,74`）。M005 の Scope: out はさらに、接頭辞と後ろの語を1回の変換でつなぐこと（`chou>kousoku` → 超高速、M2 (b)）、接頭辞・接尾辞の入力中のガイドの特別な表示（M6）、`>` を含む読みのあいまい検索（M9）を挙げる（`.project/archive/005-affix-input/intent/INTENT.md:71-76`）。フル辞書の送りありの接尾辞は 332 件（同 `:17`）。
- **Source**: 上記ファイルと行
- **Confidence**: high
- **Why it matters here**: 次の機能の候補は、これらの「選ばなかった案」から選ぶことになる。どれも M005 で user が選ばなかった記録があるので、define で改めて裁定が要る。

## Finding: 設定項目は3つだけで、トリガー以外の独自キーは固定

- **Claim**: `SekkaConfig` は `DictionaryPath`・`UserDictionaryPath`・`TriggerKey`（既定 `Control+j`）の3つ（`fcitx5-sekka/src/sekkaconfig.h:23-52`）。選び直し中の Ctrl-N/P/M/G/A/U/I/K/L/E/R は `capi.rs:150-186` に固定。トリガーキーの変更は選び直しの「次候補」にも効く（`e2e/test_config_trigger_key.py:131`）。あいまい検索の閾値は設定に出さないことを E2E が固定している（同 `:100`）。
- **Source**: 上記ファイルと行
- **Confidence**: high
- **Why it matters here**: 憲章 原則 III は変換キーだけ設定可能を求め、ほかは文書化でよい。ユーザーの記憶（モードレス優先、設定トグルは「モードを一つ作る」扱い）とも合わせ、設定を増やす案は慎重に扱われてきた。

## Finding: 依存の sled は 0.34.7 で、ユーザー辞書の形式に結びついている

- **Claim**: ユーザー辞書は sled（`Cargo.lock:735-736` で 0.34.7）。README は新形式への自動移行と「ダウングレードはできない」を書く（`libsekka/README.md:86-103`）。
- **Source**: `grep -n -A1 '^name = "sled"' libsekka/Cargo.lock`、`libsekka/README.md`
- **Confidence**: high（版）／sled の上流の保守状況は未確認（ネットワークを使っていない）
- **Why it matters here**: バックエンドを替える案が出ると、利用者のユーザー辞書の移行が必須になる。今の形式のまま進むなら関係しない。

## Finding: 凍結した履歴（`.planning/`・`specs/`）への参照がコードとテストのコメントに多数ある

- **Claim**: コメントとテストの理由文は `D-158`・`D-177`・`03.1-04-SUMMARY.md` のように `.planning/` 時代の決定番号とファイルを根拠として引く（例 `e2e/test_fuzzy_search.py:192`、`fcitx5-sekka/CMakeLists.txt:15`「06-RESEARCH.md Don't Hand-Roll」）。`.planning/` と `specs/` は書き換えない凍結した履歴（CLAUDE.md）。
- **Source**: 上記ファイルと行、`ls .planning`
- **Confidence**: high
- **Why it matters here**: 公開ミラーの利用者からは `.planning/` が見えないので、英語コメントの D-番号は公開側では辿れない。整理するかどうかは value の判断で、凍結した履歴そのものは触れない。

## Apparent intent

- 個人の日常用の IME として、本家 Sekka のモードレス入力を SKK 辞書の資産（接頭辞・接尾辞・送りあり）に寄せて広げている — 推論、根拠は M001（SKK と同じ救済規則）・M005（SKK と同じ `>`）と README の「SKK と同じ」の記述。
- 機能 milestone と版上げ・公開 milestone を交互に回す形が定着している — 推論、根拠は M002（0.7.0）・M006（0.7.1）がそれぞれ機能 milestone の後に置かれていること。
- 品質の仕組み（隔離 E2E、CI、commitlint、ミラー）は一通りそろい、M003 以降は機能に戻っている — 推論、根拠は Recent activity。

## Open questions for define

- M007 の目標は何か。観察から出る候補（どれも未裁定）:
  1. 登録ポップアップで変換の直後に ←/→/Home/End/Delete を効かせる（M004 D3 を (b)「先に確定してから動く」へ変える）。README 4本と `e2e/test_registration_cursor.py` の期待値が変わる。
  2. `capi.rs:638-639` と `context.rs:1089-1091` の "append" のコメントをカーソル位置への挿入に合わせて直す（コメントだけ、2ファイル）。
  3. `Henka` で「変換」が tier1 の奥（rank 262）に沈む問題 — SymSpell 層の件数上限か tier1 内のソート基準の見直しで、strict xfail を XPASS にする。
  4. ユーザー辞書の語（誤登録・誤学習、M005 以前の `>` 付きの学習の記録）を消す手段（`sekka-dict-tool` のサブコマンド、またはキー操作）。
  5. SKK 機能の続き: 送り仮名付きの接尾辞（332 件）、Ctrl-R での接頭辞・接尾辞の登録、送り仮名付きの変換での Ctrl-R、`chou>kousoku` を1回で変換、接頭辞・接尾辞中のガイド表示、`>` を含む読みのあいまい検索。
  6. 公開サブツリーの英語コメントにある `.planning/` 時代の D-番号の扱い。
- サブツリーに触れる場合、0.7.2 か 0.8.0 の版上げと公開を M007 に含めるか、M002・M006 と同じく別 milestone にするか。
- 単一 milestone の流れを続けるか、program（CHARTER・ROADMAP）にして複数の候補を並べるか（今は CHARTER.md が無い）。

## Blocked areas

- ctest・e2e の pytest・tools/tests — 今回は実行していない（install と隔離 fcitx5 の起動を要する）。M006 ship 時の記録（`.project/archive/006-release-0-7-1/review/FINAL.md:32`）を参照。
- 公開リモートと origin の現在の状態 — fetch・ls-remote をしていないため、ローカルの remote-tracking ref（最後の fetch の時点）でしか見ていない。
- sled の上流の保守状況 — ネットワークを使っていないため未確認。
