# Evidence — codebase

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-28（Audited HEAD 9ffeca26bc3e44a14844446c618a8c9adf0c7b78）
Checks run:
- sidecar で `grep -rn "0\.7\.0\|0\.6\.\|0\.7\.1"`（.git・.project・.planning・specs・target・.claude・.gsd-path を除く）→ 版文字列の一覧（下の Finding 1）
- sidecar の `libsekka/` で `cargo pkgid --offline` → `sekka@0.7.0`
- sidecar の `libsekka/` で `cargo test --offline --lib` → `481 passed; 0 failed; 1 ignored`
- primary（読み取りのみ）で `git tag -l`、`git for-each-ref refs/heads/pub refs/remotes refs/tags/mirror`、`git log mirror/<prefix>..9ffeca2 -- <prefix>`（`--stat` 付き）、`git diff mirror/libsekka 9ffeca2 -- libsekka/src/capi.rs fcitx5-sekka/src/sekka.cpp fcitx5-sekka/test/registration_test.cpp`、`git log --graph -14 9ffeca2`
- ctest・e2e の pytest・cargo clippy/fmt は実行していない（M005 の ship 時の project Verify が同じ HEAD 系列で通っている記録は `.project/archive/005-affix-input/MANIFEST.md:18` にある）

## Map

- **Stack**: Rust の crate `sekka` 0.7.0（`libsekka/Cargo.toml:3`、edition 2021、依存 sled 0.34・strsim 0.11・serde・memmap2 0.9・encoding_rs 0.8、crate-type cdylib/staticlib/rlib、cbindgen + cargo-c）。C++ の fcitx5 アドオン `fcitx5-sekka` 0.7.0（`fcitx5-sekka/CMakeLists.txt:2`、fcitx5 >= 5.1.13、`pkg_check_modules(SEKKA ... sekka>=0.1)` `:29`）。E2E は pytest（`e2e/`）、公開ミラー用ツールは bash（`tools/mirror.sh`）と Python（`tools/commitlint.py`、テスト `tools/tests/`）。開発環境は Nix flake。
- **Entry points**: libsekka の C ABI（`libsekka/src/capi.rs`、`sekka_` 関数30個、`sekka_version` 相当が `CARGO_PKG_VERSION` を返す `capi.rs:684`）と `bin/sekka-dict-tool.rs`。fcitx5-sekka は `src/sekka.cpp` のアドオン（アドオン設定の `Version=@PROJECT_VERSION@` が `src/sekka-addon.conf.in.in:4`）。公開は `tools/mirror.sh <prefix> [--messages <dir>] [--push]`。
- **Architecture**: モノレポ（private の `sekka-workspace`）が canonical で、`libsekka/`・`fcitx5-sekka/` を公開2リポジトリ（`YuSabo90002/libsekka`・`YuSabo90002/fcitx5-sekka`）へ commit 単位で再生してミラーする。再生の起点は `mirror/<prefix>` タグ（モノレポ側の最後に公開したコミット）と `pub/<prefix>` ブランチ（公開側の先頭）。公開 fcitx5-sekka の CI は、`CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` を `bin/sekka_version.sh` で読み、公開 libsekka をタグ `v<版>` で checkout してビルドする。モノレポのルート CI はサブツリーの libsekka を直接ビルドするのでタグに依存しない。
- **Conventions**: モノレポのコミットは日本語（GSD Path の `T###:`・`plan:`・`build:`・`ship:` など、`tools/commitlint.py` で判定）。公開履歴は英語の Conventional Commits でスコープ付き（`feat(libsekka): …`・`chore(fcitx5-sekka): release 0.7.0` など、`git log pub/libsekka`・`pub/fcitx5-sekka`）。版上げは公開側で `chore(<prefix>): release <版>` の1コミット（0.4.0〜0.7.0 の前例）。公開サブツリー内のコメントは英語。両サブツリーの版は同じ番号（M002 INTENT の veto「libsekka と fcitx5-sekka を別の番号にすること」）。
- **Maturity**: libsekka の lib テストは 481 passed / 1 ignored（今回実行）。M005 ship 時は project Verify（tools/tests・cargo test・clippy・fmt・ctest・e2e）が全通過、E2E 269 passed の記録（`.project/archive/005-affix-input/MANIFEST.md:15,18`）。CHANGELOG・NEWS の類は無い（`find -iname 'CHANGELOG*' -o -iname 'NEWS*'` で0件）。
- **Recent activity**: `mirror/*`（= `cb44cff`、M002 の merge）以降、M003（stability-and-ci、サブツリーに触れない）・M004（registration-cursor）・M005（affix-input）が出荷され、`9ffeca2` が M005 の PR #5 の merge。サブツリーに触れたコミットは M004 の2本と M005 の2本だけ（Finding 3）。

## Finding: 版 0.7.0 が書かれている場所は5か所（README・CHANGELOG には無い）

- **Claim**: `libsekka/`・`fcitx5-sekka/` で 0.7.0 が書かれているのは、`libsekka/Cargo.toml:3`（`version = "0.7.0"`）、`libsekka/Cargo.lock:667`（`name = "sekka"` の直後の `version = "0.7.0"`）、`fcitx5-sekka/CMakeLists.txt:2`（`project(fcitx5-sekka VERSION 0.7.0 LANGUAGES CXX)`）、`fcitx5-sekka/CMakeLists.txt:28`（`# GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.0`）、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:17`（`<release version="0.7.0" date="2026-11-26"/>`、`:18`〜`:23` に 0.6.0〜0.1.0 の過去の行）の5か所だけ。README（4本）には版の記載が無く、CHANGELOG も無い。モノレポ側では `PUBLISHING.md:81,84,88` が `v0.7.0` を例として書いている。metainfo の release 行は日付だけで説明（`<description>`）を持たない。
- **Source**: sidecar での `grep -rn "0\.7\.0\|0\.6\.\|0\.7\.1"`、`cat -n fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in`、`sed -n 660,670p libsekka/Cargo.lock`、README 4本の `grep -i 'version|版'`
- **Confidence**: high
- **Why it matters here**: M002 の SC3 と同じ5か所を 0.7.1 にすれば版はそろう。版は `CARGO_PKG_VERSION`（`capi.rs:684`、テスト `capi.rs:1742` は同じマクロと比べるので版の値に依存しない）と `@PROJECT_VERSION@`（`sekka-addon.conf.in.in:4`）から派生し、ほかに手で直す場所は無い。

## Finding: 公開 fcitx5-sekka の CI は libsekka の `v<版>` タグを checkout し、0.7.0 のままでは M004 の新テストが落ちる見込み

- **Claim**: `fcitx5-sekka/.github/workflows/ci.yml:25-34` は `bin/sekka_version.sh`（`CMakeLists.txt` の `# GITHUB_ACTION_BUILD_SEKKA_VERSION=` を sed で読む）の値で `YuSabo90002/libsekka` を `ref: v<版>` で checkout し、`cargo cinstall` してから ctest を走らせる。M004 が足した `fcitx5-sekka/test/registration_test.cpp` の `LeftMovesTheCursorIntoTheMiddleOfTheWord` は、登録中に Left で `sekka_context_get_preedit_cursor_pos` が語の途中（6）を返すことを期待する。libsekka 0.7.0 の同関数は登録中は常に語のバイト長を返していた（`git diff mirror/libsekka 9ffeca2 -- libsekka/src/capi.rs` の `-            Some(word) => word.len() as c_int,`）。よって `GITHUB_ACTION_BUILD_SEKKA_VERSION` が 0.7.0 のまま公開 fcitx5-sekka を push すると、その CI はこのテストで失敗すると推定する（実行はしていない、推論）。
- **Source**: `fcitx5-sekka/.github/workflows/ci.yml:25-34`、`fcitx5-sekka/bin/sekka_version.sh:5`、`fcitx5-sekka/test/registration_test.cpp`（M004 の追加分）、`libsekka/src/capi.rs` の diff
- **Confidence**: high（CI の参照の仕組み）／medium（テストが落ちるという推論）
- **Why it matters here**: 公開の順序（libsekka を push → 公開 libsekka に `v0.7.1` → fcitx5-sekka を push）を守り、`GITHUB_ACTION_BUILD_SEKKA_VERSION=0.7.1` にしてから fcitx5-sekka を出す必要がある。一方 `pkg_check_modules` は `sekka>=0.1`（`CMakeLists.txt:29`）のままなので、利用者が libsekka 0.7.0 と組み合わせてもビルドは通り、登録ポップアップのカーソルが常に末尾に出るだけになる（コード上の観察）。下限を上げるかは define の問い。

## Finding: C ABI の関数の型は不変、`sekka_context_get_preedit_cursor_pos` の登録中の意味だけが変わった

- **Claim**: `mirror/libsekka..9ffeca2` の `capi.rs` の diff に `extern "C" fn` の追加・削除・型変更は無い（`grep -E '^[+-].*fn sekka_'` で0件、関数は30個のまま）。変わったのは内部関数（`route_key` の引数追加、`handle_registration_key` など）と、`sekka_context_get_preedit_cursor_pos` が登録中に返す値（語の末尾 → 表示カーソルの UTF-8 バイト位置、doc コメントも更新）。fcitx5-sekka 側は `src/sekka.cpp` の `updateRegistrationPanel` が、その値を `Text::setCursor` に渡すようになった（範囲外なら語の末尾）。
- **Source**: `git diff mirror/libsekka 9ffeca2 -- libsekka/src/capi.rs`（hunk `@@ -811,8 +902,11 @@`・`@@ -824,8 +918,8 @@`）、`git diff mirror/fcitx5-sekka 9ffeca2 -- fcitx5-sekka/src/sekka.cpp`
- **Confidence**: high
- **Why it matters here**: 0.7.1（patch）という番号づけは、ABI の型が変わらないことと整合する。M004（カーソル）・M005（`>` 入力）は機能追加だが、番号は利用者がすでに 0.7.1 と決めている（ユーザーの目標）。意味の変化をリリースのどこに書くか（metainfo の説明、GitHub Release など）は define の問い。

## Finding: 公開待ちのコミットは各サブツリーに4本で、4本とも両サブツリーにまたがり、件名は日本語

- **Claim**: `git log --reverse mirror/libsekka..9ffeca2 -- libsekka` と `mirror/fcitx5-sekka..9ffeca2 -- fcitx5-sekka` は同じ4本を返す（rev-list の順）:
  1. `f61fb3e22d2eb39b9da2d78318fe0e774b42d8d3` M004 T002「文書監査で fix-doc と裁定した…公開 README の食い違いを直す」— README 4本だけ
  2. `87df59c1d2b3f4c39b4ce7407dee711732f3b064` M004 T001「単語登録のポップアップでカーソルを動かせるように…」— `libsekka/src/capi.rs`・`context.rs`、`fcitx5-sekka/src/sekka.cpp`・`test/registration_test.cpp`
  3. `b5318b0a14a6d0c8afec2f6218e930a735a3c02a` M005 T002「README の日英に接頭辞・接尾辞の打ち方と単語登録中のカーソルキーを書く」— README 4本だけ
  4. `ccd32a29cec2c44b03e0e0b22d1512ad44a4f65b` M005 T001「接頭辞・接尾辞を `>` で入力できるように…」— `libsekka/src/capi.rs`・`context.rs`・README 2本、`fcitx5-sekka/README*.md`（fcitx5-sekka 側は README だけ）
  いずれも author は `yuta <yusabo90002@gmail.com>`、件名が日本語。M005 では T002 が T001 より先に land している（`git log --graph`）。M003 のコミットはサブツリーに触れていない。
- **Source**: primary で `git log --stat --format='### %H %an <%ae>' --reverse mirror/libsekka..9ffeca2 -- libsekka fcitx5-sekka`、`git log --oneline --graph -14 9ffeca2`
- **Confidence**: high
- **Why it matters here**: `tools/mirror.sh` は非 ASCII のメッセージで `--messages` のファイルが無いコミットを、再生前に全部挙げて止める（`tools/mirror.sh:83-110`）。4本＋M006 で作る版上げのコミットの全部に英語メッセージが要る。メッセージファイルは `<dir>/<完全な SHA>.txt` でサブツリーを区別しないので、同じ SHA を両方に出すときにスコープ付きの別々の英語（前例: `feat(libsekka): …` と `docs(fcitx5-sekka): …`）を付けるなら、サブツリーごとに別のディレクトリを渡すことになる（スクリプトの仕様からの推論）。

## Finding: ミラーの状態 — `mirror/*` は M002 の merge、`pub/*` は公開の 0.7.0 のコミット

- **Claim**: `refs/tags/mirror/libsekka` と `refs/tags/mirror/fcitx5-sekka` はどちらも `cb44cff`（M002 の PR #2 の merge、2026-11-26）を指す軽量タグ。`pub/libsekka` = `18616ff`「chore(libsekka): release 0.7.0」、`pub/fcitx5-sekka` = `a9101b7`「chore(fcitx5-sekka): release 0.7.0」で、どちらも最後に fetch した `refs/remotes/<prefix>-public/master` と一致する。モノレポのローカルタグに `v0.1.0`〜`v0.6.0`・`v1.0`〜`v1.5`・`libsekka-v0.1.0`〜`v0.3.0`・`fcitx5-sekka-v0.1.0`〜`v0.3.0` があり、`v0.7.0` は無い（PUBLISHING.md の「ローカルにタグを作らず refspec で直接押す」どおり）。`refs/remotes/origin/tags/` には milestone タグだけがあり、origin 上の `mirror/*` タグの位置はローカルの参照からは分からない。
- **Source**: primary で `git for-each-ref --format='%(refname) %(objectname:short) %(objecttype)' refs/remotes refs/heads/pub refs/tags/mirror`、`git tag -l`、`git log -1 pub/libsekka`・`pub/fcitx5-sekka`
- **Confidence**: high（ローカル参照）／公開リモートと origin の現在の状態は未確認（fetch・ls-remote をしていない）
- **Why it matters here**: 0.7.1 の公開は `mirror/*` = `cb44cff` から再生を始める。`--push` のときスクリプトは `git tag -f mirror/<prefix> HEAD` を打つ（`tools/mirror.sh` 末尾）ので、push はサブツリーの変更を含むコミットを checkout した状態で行う必要がある。公開側に 0.7.0 以降の直接のコミットが無いかは fetch（`--no-tags`）でしか確かめられない。

## Finding: 公開の手順と制約は PUBLISHING.md と tools/mirror.sh に固定されている

- **Claim**: `PUBLISHING.md` の「公開の順序とタグ」は、(1) libsekka を `--messages` 付きで `--push`、(2) 公開 libsekka に軽量タグ `v<版>` を refspec で（`git push libsekka-public pub/libsekka:refs/tags/v<版>`）、(3) fcitx5-sekka を `--messages` 付きで `--push`、(4) 公開 fcitx5-sekka に `v<版>` を同様に、(5) `git push -f origin mirror/libsekka mirror/fcitx5-sekka`、の順を定める。公開リモートの fetch は `--no-tags`。`--push` なしの実行は冪等で、`pub/<prefix>` と tree が一致する所から再開する（`tools/mirror.sh` の commits の組み立て）。`--push` は `pub/<prefix>:refs/heads/master` へ push する。GitHub Release は M002 で作らないと決めた（M002 INTENT の Scope: out）。M002 では push とタグ付けを「ship 後の手作業」にして成功基準から外した（M002 INTENT の Constraints・Scope: out）。
- **Source**: `PUBLISHING.md:46-90`、`tools/mirror.sh`、`.project/archive/002-release-0-7-0-prep/intent/INTENT.md:13,67,78`
- **Confidence**: high
- **Why it matters here**: M006 の目標は「0.7.1 を準備して公開する」で、M002 の「公開は ship 後の手作業」と違う。公開の push・タグ付けをパイプラインの中（task・成功基準）でやるか、前例どおり ship 後の手作業にするかで、計画と検証の形が変わる。Verify から外部へ push することは GSD Path のガード（deploy・publish を走らせない規則）とも関わる。

## Finding: 版上げの前例は M002 T002 で、差分を版文字列だけに限った

- **Claim**: M002 は 2 task の quick lane で、T002 が5か所を 0.7.0 にし、metainfo の先頭に `<release version="0.7.0" date="…"/>`（日付は版を上げるコミットの日付）を追記した。SC3 は「`git grep 0.6.0` が metainfo の過去の release 行以外で `libsekka/`・`fcitx5-sekka/` に0件」で判定し、N3（judgment）で「版を上げるコミットで挙動や C ABI を変えない」とした。
- **Source**: `.project/archive/002-release-0-7-0-prep/intent/INTENT.md:30,54`、`.project/archive/002-release-0-7-0-prep/MANIFEST.md`
- **Confidence**: high
- **Why it matters here**: 0.7.1 でも同じ判定（`git grep 0.7.0` が metainfo の過去の行と PUBLISHING.md の例以外で0件）がそのまま使える。PUBLISHING.md の例の `v0.7.0` はモノレポの文書でサブツリーの外にあり、M002 の判定範囲にも入っていなかった。

## Apparent intent

- M006 は M002 と同じ型の「版上げ＋公開」の milestone で、内容は M004（登録ポップアップのカーソル）と M005（`>` の接頭辞・接尾辞）— 推論、根拠はユーザーの目標文、`mirror/*..9ffeca2` の4本、M002 の前例。
- 公開まで milestone に含めたい意向がある（「prepare and publish」）— 推論、M002 の「公開は ship 後の手作業」と異なる。

## Open questions for define

- 公開（`tools/mirror.sh --push`・`v0.7.1` タグの push・`mirror/*` の origin への push）を M006 の task と成功基準に入れるか、M002 と同じく ship 後の手作業にするか。入れる場合、外部への push を誰がどの時点で実行するか（ガードは deploy・publish コマンドを Verify で走らせない）。
- 公開は merge 後の `master`（`origin/master`）から行うか、bound branch から行うか（`mirror.sh --push` は `mirror/<prefix>` を現在の HEAD に打つ）。
- metainfo の `<release version="0.7.1" date="…"/>` の日付（M002 と同じく版を上げるコミットの日付か、公開日か）。release 行に `<description>`（変更点）を足すか、今までどおり日付だけか。
- README に版や変更点の記載を足すか（現状4本とも版の記載なし、CHANGELOG も無い）。
- 公開用の英語メッセージ（4本＋版上げのコミット）を誰が書くか、両サブツリーで別の文面にするか（同じ SHA なので別ディレクトリが要る）。M004 T002（f61fb3e）と M005 T002（b5318b0）・T001（ccd32a2）は fcitx5-sekka 側では README だけの変更で、scope・type が libsekka 側と変わる。
- `pkg_check_modules(SEKKA ... sekka>=0.1)` の下限を 0.7.1 に上げるか（今のままだと libsekka 0.7.0 と組み合わせてもビルドが通り、登録ポップアップのカーソルが末尾に固定される）。
- GitHub Release を作るか（M002 では作らないと決めた）。
- 0.7.1 に M004・M005 以外のもの（PUBLISHING.md の例の `v0.7.0` を一般化するなど）を含めるか。

## Blocked areas

- 公開リモート（`libsekka-public`・`fcitx5-sekka-public`）と origin の現在の状態（公開側の先頭、`v*` タグ、origin 上の `mirror/*`）— fetch・ls-remote を禁じられているため、ローカルの remote-tracking ref（最後の fetch の時点）でしか見ていない。
- 公開 fcitx5-sekka の CI が libsekka 0.7.0 で落ちるかどうか — 推論のみで、実行していない。
- ctest・e2e・clippy・fmt — 今回は走らせていない（M005 ship 時の記録を参照）。
