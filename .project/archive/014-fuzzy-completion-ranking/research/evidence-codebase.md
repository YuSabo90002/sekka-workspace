# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-11-29（Audited HEAD `950fadf67de578df4ed6fd5cdf5aef4390938872`、M013 取り込み後）
Checks run: すべて verify sidecar（`.../verify/inspect-codebase`、HEAD `950fadf`、作業ツリーはクリーン、実行後も `git status --short` は空）で `nix develop --command` の中から実行。M013 の Project verify と同じ順。
- `rustc --version` → `rustc 1.100.1 (20ddd0171 2026-11-25)`（dev shell の表示は fcitx5 5.1.16・cmake 4.1.2）
- `python3 -m pytest -p no:cacheprovider -q tools/tests` → 60 passed
- `(cd libsekka && cargo build --offline)` → rc 0
- `cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib` → rc 0、`pkg-config --modversion sekka` → `0.10.0`
- `cargo test --offline` → lib 565 passed・1 ignored、bin（sekka-dict-tool）21、tests/realtime_guide 14、romaji_debt 3、slash_separator 18、uppercase_rescue 1、doctest 0。合計 622 passed、0 failed、rc 0
- `cargo clippy --offline --all-targets -- -D warnings` → rc 0
- `cargo fmt --check` → rc 0
- `cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX"`・`cmake --build ... --parallel`・`cmake --install ...` → いずれも rc 0
- `ctest --test-dir fcitx5-sekka/build --output-on-failure` → 120/120 passed
- `SEKKA_E2E_REQUIRE_FULLDICT=1 pytest -p no:cacheprovider -q -rsx --basetemp=/tmp/inspect-codebase-m014-e2e -s`（`e2e/` で、`e2e/conftest.py` の隔離ハーネス経由）→ 358 passed, 1 xfailed in 518.02s、rc 0。`[RSS]` 差 = 61584kB − 21380kB = 40204kB（40.2MB）、うち辞書 33436kB
- 読み取りのみ: `gh issue list --state all`（3 リポジトリ）、`gh issue view 2 -R YuSabo90002/fcitx5-sekka`、`gh run list`（3 リポジトリ）、`gh release list`（公開2リポジトリ、結果は空）、`git ls-remote --tags`（公開2リモート）
- ログ: `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/0dc8bd3c-483a-4add-9f52-0a3aceb7f0fd/scratchpad/inspect-codebase-m014-{rust,cpp,e2e}.log`

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1 固定、edition 2021）の crate `sekka` 0.10.0（`libsekka/Cargo.toml`、cdylib/staticlib/rlib、依存は sled 0.34・strsim 0.11・serde/serde_json・memmap2 0.9・encoding_rs 0.8、dev は criterion・tempfile）。cbindgen + cargo-c で C ヘッダと pkg-config（`sekka`）を出す。C++20 の fcitx5 アドオン `fcitx5-sekka` 0.10.0（`fcitx5-sekka/CMakeLists.txt`、Fcitx5Core ≥ 5.1.13、Fcitx5ModuleNotifications、`pkg_check_modules(SEKKA ... sekka>=0.10.0)`、`-Wall -Wextra -Werror`、GoogleTest）。E2E は Python（pytest + jeepney、自前 dbus-daemon）。開発環境は Nix flake（nixpkgs-unstable + fenix）。
- **Entry points**: fcitx5 がアドオン `sekka.so` を読み込む（`fcitx5-sekka/src/sekka.cpp` の `SekkaEngine`、`FCITX_ADDON_FACTORY_V2`）。キーは `SekkaEngine::keyEvent` → `SekkaState::keyEvent` から C ABI `sekka_context_process_key_event` へ。辞書変換 CLI `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`）。C ABI は `extern "C"` 33 関数（`capi.rs`、M013 で `sekka_context_set_selection_keys`（`capi.rs:1000`）が増えた）。
- **Architecture**: libsekka が状態機械（`context.rs` の `SekkaContext`、M013 で `next_page`・`prev_page`・`select_by_label`・`page_start`・`page_size` が入った）・ローマ字（`romaji.rs`・`roman_index.rs`・`kana_romaji.rs`）・候補構築（`candidate.rs`・`conversion.rs`、あいまい検索 `fuzzy.rs`（Jaro-Winkler）と `symspell.rs`）・ヒント（`hint.rs`）・キー設定（`key_options.rs`：SandS・sticky shift・ヒントのキー・選ぶキー）・辞書（mmap のマスター辞書 `immutable_dict.rs`/`dict_format.rs`、sled のユーザー辞書 `user_dict.rs`）を持つ。選び直し中のキーは `capi.rs` の `handle_selecting_key` が振り分ける。fcitx5-sekka は設定（`sekkaconfig.h`）・辞書パス探索（`sekkadictpath.cpp`）・候補リスト表示（`sekkacandidatelist.cpp`、ページは `(cursorIndex_ / pageSize_) * pageSize_` で libsekka の選ぶ位置を写すだけ）・通知の薄い層。E2E は隔離 fcitx5 に DBus の `ProcessKeyEvent` を送ってプリエディット・確定文字列・`UpdateClientSideUI` を見る。
- **Conventions**: Rust は snake_case・clippy 警告ゼロ・fmt。`unsafe` は `capi.rs` と `immutable_dict.rs:63` の `Mmap::map` だけ（grep で確認）。C++ は fcitx5 流の camelCase。公開サブツリー内のコメントは英語、`e2e/` と文書は日本語。テストは Rust 内蔵の `#[cfg(test)]`（`capi.rs` に 184、`context.rs` に 154 の `#[test]`）＋ `libsekka/tests/` の統合、GoogleTest（`fcitx5-sekka/test/*_test.cpp` 12 ファイル、M013 で `selection_keys_test.cpp`）、E2E（`e2e/test_*.py` 40 ファイル、`def test_` 274 個、マーカー `e2e`・`fulldict`・`slow`）。期待値を弱めずに赤を残すときは `xfail(strict=True)`。コミット件名は Conventional Commits と GSD Path の `T###:`・`plan:`・`build:`・`ship:`・`integrate:`（`tools/commitlint.py`）。1 milestone ＝ 1 機能（＋版上げ）、quick lane の 2 task（libsekka → fcitx5-sekka の直列）、両サブツリーの版を同じ番号にそろえる。
- **Maturity**: 全ゲートが緑（Checks run）。公開ミラー libsekka・fcitx5-sekka はともに `v0.10.0` タグがあり（`git ls-remote --tags`、GitHub Release は作っていない）、公開側 CI とモノレポ CI の直近の push 実行は success（2026-11-29 07:44〜07:46Z）。シナリオの大半が E2E で固定されている（変換・確定・登録・選び直し・ページ送り・ラベル・ガイド・SandS・sticky shift・ヒント・辞書エラー通知・起動時間・遅延・RSS）。足場だけのものは見当たらない。`.planning/`・`specs/` は凍結履歴。
- **Recent activity**: 1009 コミット。2026-11-25〜11-29 に M001〜M013 をすべて出荷（M010〜M013 は 11-29 の1日）。直近は M012 SKK ヒント絞り込み（issue #3、0.9.0）→ M013 候補ウィンドウのページ送り（0.10.0）。M012→M013 の差分は `.project/` を除いて 34 ファイル +2045/−538（`git diff --stat 830e9d6 950fadf`）、中心は `libsekka/src/context.rs`・`capi.rs`・`key_options.rs`・`fcitx5-sekka/src`・E2E の書き換え・両 README。

## Finding: レビュー対象 HEAD で全テストが緑、件数は M013 の出荷時と一致

- **Claim**: HEAD `950fadf` で tools/tests 60、cargo test 622 passed（1 ignored）、ctest 120/120、E2E 358 passed + 1 xfailed。M013 の wave review が記す isolated Verify（cargo lib 565・tests 21+14+3+18+1、ctest 120、E2E 358 + 1 xfailed）と同じ。M012 時点（cargo 614、ctest 110、E2E 337）から cargo +8、ctest +10、E2E +21。
- **Source**: Checks run の各コマンド、`.project/archive/013-candidate-window-paging/review/wave-1.cycle1.md:21,49,92`
- **Confidence**: high
- **Why it matters here**: M014 の「既存の期待値を変えない」の基準線になる数。

## Finding: 唯一の xfail は「Henka で 変換 が上位5件に入らない」のまま。ページ送りで到達の打鍵数は減った

- **Claim**: `e2e/test_fuzzy_search.py:176-199` の `test_脱落_Henkaでは変換が上位5件に含まれる` が `xfail(strict=True)` のまま（M013 で不変）。tier1 が 270 件、「変換」は rank 262。M013 で同ファイル `:244-290` の到達テストはページ単位（1ページ7件）で `262 // 7` = 37 ページ進めて見る形に書き換わった。理由文は解消の方向として「SymSpell層の件数上限」（D-97）か「tier1内ソート基準の見直し」（D-96）を挙げる。
- **Source**: `e2e/test_fuzzy_search.py:176-199,229-290`、E2E 実行の `XFAIL` 行
- **Confidence**: high
- **Why it matters here**: 直すと strict xfail が XPASS で落ちるので、マーカーの変更を成功基準で先に許す必要がある。ページ送りとヒント（M012）が入った今、この不変条件（「実用的な打鍵数で到達できる」）をどう測るかを define で決め直す余地がある（推測）。

## Finding: 憲章 IV のメモリ上限 45MB に対し実測は 40.2MB で M012 時点から変わらない

- **Claim**: `e2e/test_rss_budget.py` の実測は差 40204kB（40.2MB）、うち辞書の mmap 33436kB、libsekka.so 1544kB、sekka.so 156kB。M012 時点の 40176kB とほぼ同じ。
- **Source**: E2E ログの `[RSS]` 行、`.specify/memory/constitution.md` 原則 IV
- **Confidence**: high
- **Why it matters here**: 余裕は約 4.8MB。辞書や索引を増やす機能（ヒントの別索引、あいまい検索ヒント、SymSpell の拡張）はこの枠に当たる。テストは記録専用で合否に入らない。

## Finding: 設定できる項目は8つの個別キーで、汎用のキー割り当ては作っていない

- **Claim**: `fcitx5-sekka/src/sekkaconfig.h:40-95` の項目は `DictionaryPath`・`UserDictionaryPath`・`TriggerKey`（KeyList）・`SandS`・`StickyShiftKey`・`HintKey`・`SelectionKeys`（enum `asdfjkl`/`1234567890`）・`CandidateLayout`（Vertical/Horizontal）。`SelectionKeys` は2択の enum で任意の文字列ではない（`sekkaconfig.h:27`）。M012 の Scope out が見送った「汎用のキー割り当て」「区切りキーをプリエディットで隠す」「送り仮名のある変換でのヒント」「ヒントの読みにあいまい検索」は M013 でも未着手。
- **Source**: `fcitx5-sekka/src/sekkaconfig.h:27,37,40-95`、`.project/archive/012-skk-hint-narrowing/intent/INTENT.md:80-88`、`.project/archive/013-candidate-window-paging/intent/INTENT.md:73-83`
- **Confidence**: high
- **Why it matters here**: 汎用のキー割り当てを作るなら取り込む対象が `TriggerKey`・`StickyShiftKey`・`HintKey` に加えて `SelectionKeys` と選び直しの固定キー（Ctrl-N・Ctrl-P・Enter・Ctrl-M など）に増えた。設定キーを足すと `e2e/test_config_trigger_key.py:123-124` 付近のちょうど一致の集合とぶつかる（`.project/LESSONS.md` の M010 の教訓）。

## Finding: M013 の wave review が残した非ブロッキングの読みが2つある

- **Claim**: (1) 単語登録の中の候補ウィンドウの Ctrl-M が、D-173 の「決定だけ」から「選んでいる候補を単語に確定する」に変わった。INTENT は登録の中の Ctrl-M を名指ししていない。(2) 選び直し中の Ctrl-M は Ctrl-M そのものをアプリへ転送する（第1候補の表示中と同じ経路）。Ctrl-M を改行として扱わないアプリでは改行にならない。加えて、2番目以降の候補で確かめていた一部の E2E が先頭の候補で確かめる形になり、その性質は libsekka の単体テストだけが保つ。
- **Source**: `.project/archive/013-candidate-window-paging/review/wave-1.cycle1.md:26-28,48-52,98`
- **Confidence**: high
- **Why it matters here**: 選び直し・単語登録に触れる milestone では、この読みを保つか締めるかを決める必要がある。触れる E2E を task の files に並べるときは M013 の教訓（`.project/LESSONS.md`）どおり打鍵する箇所から探す。

## Finding: 残る未解決 issue は fcitx5-sekka の #2「Windows版」だけで、本文は空のまま

- **Claim**: issue は公開リポジトリ `YuSabo90002/fcitx5-sekka` にだけある（#1 SandS・#3 絞り込みは CLOSED、#2「Windows版」は OPEN、2026-11-28T10:34:53Z 作成・更新なし、本文とコメントは空）。`sekka-workspace`・`libsekka` に issue は無い。M013 は issue に紐づかない改善だった。
- **Source**: `gh issue list -R YuSabo90002/{sekka-workspace,libsekka,fcitx5-sekka} --state all`、`gh issue view 2 -R YuSabo90002/fcitx5-sekka --json title,body,comments,createdAt,updatedAt`
- **Confidence**: high
- **Why it matters here**: #2 が次の対象なら、何を「Windows版」と呼ぶかは issue から読み取れない。

## Finding: Windows 対応は fcitx5-sekka の延長ではなく、新しいフロントエンドと憲章の構成変更を要する（M013 で変化なし）

- **Claim**: fcitx5-sekka は fcitx5 ≥ 5.1.13 の API と Linux の DBus E2E に依存し、ルート CI（`.github/workflows/ci.yml`）のジョブは ubuntu-latest と archlinux コンテナだけ（Windows ジョブ無し）。libsekka の OS 依存は `sekka-dict-tool.rs:337,770` の `#[cfg(unix)]`（生成辞書を 0444 にする）だけで、`cfg(windows)`・`cfg(target_os)` は無い。憲章はサブディレクトリを libsekka と fcitx5-sekka の2つに定める。
- **Source**: `.github/workflows/ci.yml:10-100`（`runs-on`・`container` の行）、`grep -rn 'cfg(unix)\|cfg(windows)\|cfg(target_os' libsekka`、`.specify/memory/constitution.md`「基本方針」「プロジェクト構成」
- **Confidence**: medium（Windows でのビルドは試していない。libsekka の可搬性は静的な確認だけ）
- **Why it matters here**: Windows 版が「Windows の IME（TSF など）として動く Sekka」なら、第3のサブツリーか別リポジトリ、Windows CI、E2E の別方式、憲章の改訂（全員一致）が要り、quick lane には収まらない。「libsekka を Windows でビルド・テストできるようにする」なら範囲は小さい。

## Finding: C ABI と状態機械の2ファイルがさらに大きくなった

- **Claim**: `libsekka/src/capi.rs` 8392 行（M012 時点 7945、33 関数、`#[test]` 184）、`libsekka/src/context.rs` 7514 行（同 7399、`#[test]` 154）。次は `user_dict.rs` 1525 行、`candidate.rs` 1322 行。fcitx5-sekka は `sekka.cpp` 913 行。
- **Source**: `wc -l`、`grep -c '#\[test\]'`、`grep -c 'extern "C" fn'`
- **Confidence**: high
- **Why it matters here**: 新機能はほぼ必ずこの2ファイルに触れ、task の `files` が重なりやすい（M010〜M013 はどれも libsekka → fcitx5-sekka の2 task 直列）。

## Finding: 憲章 IV の 5ms・1ms は測っていない（accept-drift のまま）

- **Claim**: fcitx5-sekka 側オーバーヘッド 5ms・libsekka ローカル処理 1ms を分けて測るテストは無く、M011 の裁定「#9 accept-drift, #10 accept-drift」が M013 でも Scope out に置かれた。測っているのは E2E の起動時間・フル辞書の遅延（今回 `Kanji` Ctrl-J 中央値 1.752ms・最大 2.500ms）・RSS。
- **Source**: `.project/archive/013-candidate-window-paging/intent/INTENT.md:82`、E2E ログの `[SC5]` 行
- **Confidence**: high
- **Why it matters here**: 性能に触れる milestone を選ぶと、この drift の扱いを再び決める必要がある。

## Finding: 計時用の ignored テストと doctest 0 件（M012 時点と同じ）

- **Claim**: `user_dict.rs:1494` の `open_scan_time_is_recorded_for_1k_10k_100k_keys` は `#[ignore = "records timings for SC-006; not a pass/fail gate"]`。doctest は 0 件。
- **Source**: `libsekka/src/dictionary/user_dict.rs:1492-1495`、`cargo test` の出力
- **Confidence**: high
- **Why it matters here**: 「1 ignored」は意図どおりで不具合ではない。

## Finding: HEAD の STATE は M013 shipped、主作業ツリーは gsd-path/M014 で STATE.md が未コミット

- **Claim**: HEAD の `.project/STATE.md` は `milestone: candidate-window-paging`・`phase: shipped`・`branch: gsd-path/M013`・`integration_default: pull-request`・`default_branch: master`。主作業ツリーは `gsd-path/M014` にいて `.project/STATE.md` が変更済み（git status の ` M`）。CHARTER.md・ROADMAP.md は無く、単一 milestone の流れ。`.project/LESSONS.md` は2行（M010・M013）。
- **Source**: sidecar の `.project/STATE.md:1-16`、`.project/LESSONS.md`、会話冒頭の git status、`ls .project`
- **Confidence**: high
- **Why it matters here**: M014 の目標はどの成果物にも書かれていない。define が一から決める。

## Apparent intent

- 作者本人の要望を小さな milestone で1つずつ入れ、そのたびに両サブツリーの版をそろえて公開する運用に落ち着いている — M010（#1）・M011（版）・M012（#3）・M013（issue なし）がすべて 2026-11-29 に出荷、公開 v0.10.0（推測）。
- SKK（ddskk）の操作感を取り込みつつ、操作モデルを作者の好みで整理している — sticky shift・skk-hint（M010・M012）に続き、M013 は ddskk の `x` のような別キーを拒んで「基本的にページ送りを使うUI」とした（INTENT の裁定）（推測）。
- 次の候補として見えるもの（推測）: (a) issue #2「Windows版」、(b) M012 からの見送り（汎用キー割り当て・区切りキーを隠す表示・送り仮名ヒント・あいまい検索ヒント）、(c) 長く赤い xfail（Henka → 変換 の埋没、rank 262 ＝ 38 ページ目）の解消、(d) M013 の非ブロッキングの読み（登録中・選び直し中の Ctrl-M）の締め、(e) 憲章 IV の 5ms・1ms の計測。

## Open questions for define

- M014 の目標は何か。issue #2「Windows版」か、M012 の見送り項目か、Henka の xfail か、M013 の残りの読みか、それ以外か。
- #2 を選ぶなら「Windows版」はどれを指すか: (1) libsekka が Windows でビルド・テストできること（CI の追加と `#[cfg(unix)]` の扱い）、(2) Windows の IME として動くフロントエンド（TSF など）、(3) 他の手段（WSL 上の fcitx5 など）。(2) なら第3のサブツリー・別リポジトリ・憲章の改訂・Windows での E2E の方式を決める必要がある。
- 汎用のキー割り当てを作るなら、既存の `TriggerKey`・`StickyShiftKey`・`HintKey`・`SelectionKeys` と選び直しの固定キー（Ctrl-N・Ctrl-P・Enter・Ctrl-M・Ctrl-G など）を取り込むか、既存の設定ファイルの互換を保つか。`SelectionKeys` を2択から任意の文字列へ広げるか。
- Henka の埋没を直すなら、tier 設計（D-96）や SymSpell 層の件数上限（D-97）に手を入れてよいか。ページ送り（7件/ページ）とヒントが入った今、「上位5件」という判定基準を保つか。strict xfail を外すことを成功基準で許すか。
- 選び直し中の Ctrl-M が Ctrl-M そのものを転送すること、単語登録の候補ウィンドウの Ctrl-M が単語に確定することを、そのまま認めるか締めるか。
- 版上げ（0.11.0 など）をこの milestone に含めるか（M012・M013 は含めた）。

## Blocked areas

- Windows でのビルド・実行 — この環境は Linux のみで、試していない（静的な確認だけ）。
- 公開ミラー側の CI の PR 実行・Windows 相当のジョブ — 存在しないので確認対象なし。push 実行の直近3件だけ読んだ。
