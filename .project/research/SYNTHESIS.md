# Synthesis

<!-- Written by the decider role. The planner treats Decisions as settled. -->

## Settled

- コメント言語 — 公開サブツリー（`libsekka/`・`fcitx5-sekka/`）内のコードのコメントは英語。`e2e/`・文書・モノレポのコミットメッセージは日本語。Path が付ける件名の接頭辞は英語のまま。憲章 `.specify/memory/constitution.md:43` をこの規則に書き直す（INTENT Constraints「言語」・DOCS-AUDIT User rulings「— (evidence-codebase: コメント言語) fix-doc」）
- 救済を入れる場所 — `libsekka/src/conversion.rs` の `analyze_input`（`find_second_uppercase` 周辺）だけを変える。`romaji.rs`・`context.rs`・`capi.rs`・`fcitx5-sekka/src` は変えない。本番で `analyze_input` を呼ぶのは `context.rs:1413` の `build_candidate_list_for` だけで、Ctrl-J・リアルタイムガイド・`/` 区切りがすべてここを通る（INTENT Scope: in (E)・evidence-domain.md §一つの変更で Ctrl-J・リアルタイムガイド・`/` 区切りのすべてに効く）
- 打った文字を書き換えない — `raw_input` は変えず、`okuri_position` と `mode` だけを選び直す。これで SC4・E6・N1 は満たされる（INTENT SC4・N1・evidence-domain.md §`okuri_position` だけを変えれば…）
- 先頭が小文字の入力 — `(false, Some(pos))`（`KanjiWithOkuri`）の分岐は変えない（INTENT E4・Scope: out）
- 設定は足さない — `sekka.conf` の定義・`SekkaConfig` に差分を入れない（INTENT N2・Scope: out）
- B1（SC8） — `convert_and_stage` の候補が空の分岐で、保留中の `/` が `committed_output` に入る現行挙動を、`context.rs` の `#[cfg(test)]` 内の単体テストで固定する。挙動は変えない（INTENT SC8・evidence-codebase.md §Phase 15 WR-02 の修正は…）
- B3（SC9） — `e2e/test_realtime_guide.py` の GUIDE-05 テストで、既にある中央値の assert に加えて、ガイド無し・有りのそれぞれで `max_ms < LATENCY_BUDGET_MS` を assert する（ちょうど 100ms は不合格）。最大値を合否から外すとしている、すぐ上のコメントと docstring も直す。実測の最大値は 2.72ms で、余裕は 37 倍ある（INTENT SC9・E7・evidence-pitfalls.md §GUIDE-05 の最大値は…）
- 削除（SC7） — `.planning/codebase/`、`.claude/commands/speckit.*`、`.specify/scripts/`、`.specify/templates/`、`.planning/todos/pending/2026-09-27-restore-worktree-isolation-despite-missing-origin-remote.md` を `git rm` する。`.specify/memory/constitution.md` は残す。それ以外の `.planning/`・`specs/` は書き換えない（INTENT SC7・Scope: out・DOCS-AUDIT rulings 11〜17・7〜10・18〜20）
- 憲章の `unsafe` — `immutable_dict.rs` の `Mmap::map` を例外として記し、`// SAFETY:` コメントを条件にする。そのコメントは `immutable_dict.rs:49-62` に英語で既に実在するので、コードは変えない（INTENT SC6・DOCS-AUDIT ruling 21・`libsekka/src/dictionary/immutable_dict.rs:49`）
- README の操作節（SC5） — `fcitx5-sekka/README.md`（日本語）と `README.en.md`（英語）の「操作」節に、`KAnji` + Ctrl-J → 漢字 の行、Ctrl-R による単語登録、Alt の素通しを足す（INTENT SC5・Problem B7）
- README のビルド手順 — 日英・両サブツリーの該当するコードブロックで、開始ディレクトリを書き、cwd が一貫するように直す（`cd build` のあとの `build/build`、`cd libsekka` のあとの `cmake -S .` を直す）（INTENT SC6・DOCS-AUDIT rulings 1・2）
- `PUBLISHING.md` — 理由の文を `.project/`（GSD Path）に書き換え、`.project/` が公開ミラーに出ないことを書く（INTENT SC6・DOCS-AUDIT ruling 5）
- ルートの `CLAUDE.md` — spec-kit のスタブを、実際の構成（`libsekka/`・`fcitx5-sekka/`・`e2e/`・`tools/`）、コマンド、`@.specify/memory/constitution.md` の import に書き換える（INTENT SC6・DOCS-AUDIT ruling 6）
- 辞書規模の表記の単位 — README の既存の書き方（「約 21.7 MB」= 21,741,302 バイトの10進 MB）に合わせ、10進の MB で書く（libsekka/README.md:37・evidence-stack.md §再生成した辞書は 175,789 キー・36,597,042 バイトで…）
- integration — pull-request 方式。build の前に `pipeline_state.py configure-integration --mode pull-request` を実行する。PR は merge commit で取り込む（INTENT Constraints「integration」）
- 隔離 — E2E と RSS の計測は `e2e/conftest.py` のハーネス（自前 dbus-daemon、servicedir なし、専用 HOME/XDG、DISPLAY・WAYLAND_DISPLAY の削除、`--disable=all`）だけで行う。`dbus-run-session` は使わず、`~/.config/fcitx5` には書かない（INTENT Constraints「検証の安全」・N11・evidence-pitfalls.md §`e2e/conftest.py` の隔離は禁止事項を構造的に守っており…）
- strict xfail — `test_fuzzy_search.py` の strict xfail 1件は現状のまま。入力 `Henka` は救済の規則に当たらない（INTENT Scope: out B5・evidence-pitfalls.md §strict xfail は1本だけで…）
- コミット — Conventional Commits。本文と件名は日本語（INTENT Constraints）

## Decisions

### SC1 の判定方式（どの大文字を送り仮名の開始にするか）

- **Decision**: 先頭が大文字の入力について、2文字目以降の大文字を左から順に見る。それより前の部分（小文字にしたもの）を `crate::romaji::RomajiConverter::new()` に1文字ずつ `feed` し、`flush` は呼ばずに、それまでに出力が1つも出ていなければ、その大文字は小文字として扱って次へ進む。出力が1つ以上出たあとに現れた最初の大文字を `okuri_position` にする。最後まで見つからなければ `okuri_position = None`、`mode = KanjiConvert` にする。1回の走査で済む（各文字を feed する前に「出力済みか」のフラグを見る）。結果は `KAnji`→`None`（`Kanji` と同じ）、`SHIneru`→`None`、`KYOu`→`None`、`NAka`→`None`（単独 `n` は `feed` では `[]`）、`KAnJi`→位置3（`KanJi` と同じ）、`KANJI`→位置2（`KaNJI` と同じ）、`AU`→位置1、`OkonaU`→位置5、`KKa`→`None`（`kk` は 2 文字目を feed する前の時点では出力 0）。INTENT E3 の「条件に当たった最初の1文字だけを直し、そのあと通常どおり判定し直す」は、「判定し直す」にこの規則自体が含まれると読む。そう読まないと、SC1 が名指す `SHIneru`（語幹 `s`→`H` を救ったあと、次の語幹 `sh` もかな 0）と `KYOu`（同じく `ky`）が `Shineru`・`Kyou` と一致しない。SKK の4実装も大文字を1打鍵ごとに同じ条件で判定するので、結果は同じになる。`KAnJi` では `J` の時点でかなが出ているので、直すのは `A` の1文字だけで、E3 の例とも合う
- **Runner-up**: evidence-domain の回答にある「最初の2つ目の大文字だけを判定し、救ったら、その次の大文字をそのまま `okuri_position` にする」方式。`SHIneru` が語幹 `sh`・送り `ineru`、`KYOu` が語幹 `ky`・送り `ou` になり、SC1 の4例のうち2例を満たさないので落とした
- **Evidence**: evidence-domain.md §`RomajiConverter::feed` の戻り値を `flush` せずに見る方法が、SKK の「完成したかな」と一致する、§ddskk は、未確定の接頭辞（単独 `n`・促音前の子音を含む）しか無いときの大文字を、送り仮名の開始にしない、§libskk・skkeleton・AquaSKK も「確定した出力が空なら送り仮名を始めない」…、§Assigned questions — answers。INTENT SC1・E2・E3・E5。`libsekka/src/romaji.rs:61-69`（`feed` は小文字にしてから足す）
- **Confidence**: high
- **Confidence note**: （コードの読解と INTENT の例による。E2〜E6 の単体テストで wave 1 から固定する）

### 規則に当たらずに素通しされた文字を「完成したかな」に数えるか

- **Decision**: (a)「`feed` が返した出力は、かなでも素通しの文字でも1つと数える」（User rulings D1）。`XnAka`・`K1Anji`・`KSHIneru` は救わず、現行どおり送りありになる。理由: 素通しの文字も `RomajiConverter` が確定させた出力で、未確定のバッファ（SKK の接頭辞）とは違う。(a) なら救済の対象は「子音だけ」の語幹（INTENT SC1 の括弧書き）に限られ、現行の挙動が変わる入力の範囲が最も狭い（SC2 の趣旨）。Shift を押しすぎたときに、語幹へ数字・記号・規則に無い文字の並び（`xn` など）が入ることは考えにくい。選択肢: (a) 出力があれば数える（`XnAka`・`K1Anji`・`KSHIneru` は救わず、現行どおり送りありになる）。(b) 出力に非 ASCII 文字（かな）があるときだけ数える（上の3例も救い、それぞれ `Xnaka`・`K1anji`・`Kshineru` と同じになる）。INTENT の定義は「完成したかなが1文字もできない」（(b) 寄り）と「子音だけ」（(a) 寄り）の二通りに読め、`xn`・数字・記号を含む語幹では答えが分かれる。evidence はどちらにも決めきれない。ddskk には「直前の文字が数字なら送り仮名にしない」という別の条件があり、(b) に近いが、それは本件の判定とは違う規則である
- **Runner-up**: (b)。かなだけを数える方が、字面では「完成したかな」に近い。ただし、規則に無い文字を含む入力の挙動まで変わり、どの形を救うかが「規則表に何があるか」で決まってしまうので、推奨にはしなかった
- **Evidence**: evidence-domain.md §`RomajiConverter::feed` の戻り値を `flush` せずに見る方法が…（`xn`→`["x"]`、`k1`→`["k","1"]`、`q`→`["q"]`）、§ddskk は…（`skk.el:3018-3031` の数字の条件）、§Assigned questions — answers「decide が決めることは2点」(1)。INTENT SC1・SC2
- **Confidence**: medium
- **Confidence note**: （どちらでも SC1〜SC4 の例と E1〜E6 は同じ結果になる。分かれるのは例に無い入力だけ）

### SC1〜SC4 の E2E の置き場所と辞書

- **Decision**: 新しいファイル `e2e/test_uppercase_rescue.py`（日本語）に SC1〜SC4 の E2E をまとめる。辞書は専用のミニ辞書 `e2e/fixtures/uppercase-rescue-dict.skk` を足し、`conftest.py` に、既存の `learning_dict_db`・`guide_dict_db` と同じ形の fixture を足して使う。収める見出しは少なくとも `かんじ /漢字/`、`かんj /感/`、`しねる /…/`、`きょう /今日/`、`なか /中/`、`あu /合/`、`おこなu /行/`。SC2 の `AU`・`OkonaU`・`KanJi` も同じ辞書で確かめる。SC1 と SC3 は「`KAnji` の結果が `Kanji` の結果と同じ」ことを assert し、さらに期待の語（例: 漢字）であることも assert する。こうして、変更前のコードではテストが赤になることを保証する。救済の前の `KAnji`（語幹 `k`・送り `anji`）が、あいまい検索で偶然同じ語を出さないことを、計画の段階で確かめる。既存の `test_uppercase_patterns.py` と `mini-dict.skk`（`かんじ` も `あu` も無い）は変えない
- **Runner-up**: フル辞書（`fulldict_db`）で確かめる案。SKK-JISYO.L が見つからない環境では黙って skip され、第1候補も 17 万見出しの並び順に左右されて決まりにくいので落とした。既存のミニ辞書に見出しを足す案は、ミニ辞書を使う既存の E2E の結果を変えうるので落とした（`conftest.py` の D-149 の注記と同じ理由）
- **Evidence**: evidence-pitfalls.md §フル辞書の SKK-JISYO.L は nix store にあり…（skip すると判定が黙って抜ける）。`libsekka/tests/fixtures/mini-dict.skk`（6見出しだけ）。`e2e/conftest.py:356-420`（fixture ごとに辞書を分ける既存の形）。evidence-domain.md §既存のテストで…該当する入力は無かった（Dead ends）
- **Confidence**: high

### 辞書規模の再生成元と記録（SC6、libsekka README）

- **Decision**: 原本は nix store の SKK-JISYO.L のうち、sha256 が `FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_SHA256`（`c791f578…`）と一致するもの（いまは `0z0b15x7…-skk-jisyo-l-0-unstable-2026-04-11`）を使う。`cargo build --release --offline --bin sekka-dict-tool` のあと、`sekka-dict-tool convert {原本} --output {scratch}` で再生成する。task のログには、原本のパスとその `sha256sum`、`headwords:` の行、`dictionary file size:` の行、出力の sha256 を残す。README（日英）の値は、その実測（研究の時点では 175,789 キー・36,597,042 バイト＝約 36.6 MB）に置き換える。その task の Verify は、README の数値と、その場で再生成した `headwords`・バイト数が一致することを確かめる
- **Runner-up**: CMake の経路（`-DSEKKA_BUILD_DICT=ON -DSEKKA_SKKJISYO_SOURCE=…`）。同じバイト列ができるが、オフラインの経路は原本の SHA256 を照合しないので、出所を示すのに別の手間がかかる。そのため落とした
- **Evidence**: evidence-stack.md §固定コミットの SKK-JISYO.L がローカルの nix store にあり、ハッシュも一致する、§再生成した辞書は 175,789 キー・36,597,042 バイトで…、§CMake のオフライン経路は SHA256 を照合しない…
- **Confidence**: high
- **Confidence note**: （store path が GC で消えたときの扱いは Still unknown に残す）

### 憲章の RSS の指標と値（SC6）

- **Decision**: (b)「Sekka 有りと無しの、隔離 fcitx5 の VmRSS の差を、フル辞書の定常状態で測る」（User rulings D2）。上限は build で計測し直した増分を切り上げた値に書き直す。理由: 憲章の文言は「libsekka + fcitx5-sekka 合計で、通常運用時に RSS」で、fcitx5 本体を含めない（(a)・(d) は外れる）。「通常運用時」は、使ううちに辞書の 94% が常駐した定常に当たる。RSS は定義上、file-backed のページも数えるので、辞書の mmap を除く (c) は RSS ではない別の量になる。(b) の実測は +40.4MB で 20MB を超えるので、DOCS-AUDIT ruling 22「超過なら上限を実測に合わせて書き直す」により、上限を書き直す。値は build で計測し直した増分を切り上げた値にする（研究の時点の値では 45MB が目安）。憲章には、指標・測る時点・基準（Sekka 無しは `enable_addons=("keyboard","dbus","dbusfrontend")`）と内訳（anon＋コードの約 7MB、辞書の mmap 約 33MB。辞書の分は OS が回収できる）を併記する。選択肢: (b) 推奨。(c) 増分から回収できる辞書の mmap を除いた量（約 7.0MB）を指標にして、上限を 20MB のまま残す。(a) プロセス全体の VmRSS（約 61.8MB。fcitx5 本体だけで 21.4MB あるので、Sekka の分を表さない）。(d) プロセス全体の anon（17.2MB）。どの量を縛りたいかは値の判断なので利用者に問い、(b) と裁定された
- **Runner-up**: (c)。20MB を残せて、回収できない分を縛るという意味では筋が通る。ただし、それは RSS という語の定義から外れ、D-120 で上限を取り下げることになった「解釈で数値が反転する」問題をまた持ち込むので、推奨にはしなかった
- **Evidence**: evidence-stack.md §隔離 fcitx5 の RSS は、fcitx5 本体だけで 20MB を超える…、§「libsekka + fcitx5-sekka の RSS」は、差分と内訳に分けてでなければ定義できない、§生成した直後の辞書は、smaps で Private_Dirty に見える。`.specify/memory/constitution.md:178-179`。DOCS-AUDIT ruling 22。INTENT SC6
- **Confidence**: medium
- **Confidence note**: （数値は2回の計測で再現した。「通常運用」の代表として20語×3周の合成負荷を使ったことは medium）

### RSS の計測方法

- **Decision**: 計測するテストを `e2e/test_rss_budget.py`（日本語、`@pytest.mark.e2e`・`fulldict`・`record_only`）としてリポジトリに入れる。中身は研究の一時プローブと同じで、`sekka_session_factory` で (1) Sekka 無し（`keyboard`・`dbus`・`dbusfrontend`）、(2) Sekka＋フル辞書の FocusIn 後・最初の Ctrl-J 後・20語×3周の後、を測る。各段で `/proc/{pid}/status`（VmRSS・VmHWM・RssAnon・RssFile）と `/proc/{pid}/smaps` を読み、mapping を libsekka.so・sekka.so・辞書に振り分け、`[RSS]` の行に出す。合否には含めない（憲章の値は利用者が決めるので、テストの assert にはしない）。Private_Dirty は使わず、Rss と Anonymous で書く。憲章の値と内訳は、このテストの出力（project Verify の記録）から書く
- **Runner-up**: リポジトリの外の一時プローブで1回だけ測り、ログに残す案。研究ではこの方法で測ったが、計測の手順がリポジトリに残らない。過去に「何を・いつ測ったか」が分からなくなって上限を取り下げた（D-120）ことの再発を防げないので落とした。既存の `test_full_dict_latency.py` の `_rss_breakdown` を使い回す案は、1点しか測らず、基準も mapping ごとの内訳も無いので落とした
- **Evidence**: evidence-stack.md §隔離 fcitx5 の RSS は…（一時プローブの方法、2回とも `3 passed`、約 30 秒）、§「libsekka + fcitx5-sekka の RSS」は…（D-120 の経緯、`_rss_breakdown` の限界）、§Dead ends。研究のプローブ `/tmp/claude-1000/-home-yuta-Documents-sekka-fcitx5/e0534791-dd14-4caa-b0eb-3a1aba6c0a53/scratchpad/research-stack/test_zz_rss_probe_tmp.py`（下書きとして使える）
- **Confidence**: medium
- **Confidence note**: （pytest が約 30 秒延びる）

### project Verify のコマンドの形（SC10）

- **Decision**: project Verify は、worktree の根から実行する1行のコマンドにする。コマンド置換 `$(...)`・`bash {file}`・`find -exec`・`xargs` は使わない。`SEKKA_PREFIX` は `$PWD` から決め直し、`PKG_CONFIG_PATH` はその前に足す（上書きすると dev shell の fcitx5 などの `.pc` が消えるので、前に足す）。必ず cinstall からビルドし直してから、テストを回す。`nix develop` では包まず、sidecar が受け継ぐ dev shell（`IN_NIX_SHELL=impure`）の中で実行する。形は次のとおり（`-j"$(nproc)"` は `--parallel` に替える）:
  `export CARGO_NET_OFFLINE=true SEKKA_PREFIX="$PWD/.sekka-prefix" && export PKG_CONFIG_PATH="$SEKKA_PREFIX/lib/pkgconfig:$PKG_CONFIG_PATH" SEKKA_E2E_REQUIRE_FULLDICT=1 && (cd libsekka && cargo build --offline && cargo cinstall --offline --release --prefix="$SEKKA_PREFIX" --libdir=lib && cargo test --offline && cargo clippy --offline --all-targets -- -D warnings && cargo fmt --check) && cmake -S fcitx5-sekka -B fcitx5-sekka/build -DENABLE_TEST=ON -DCMAKE_INSTALL_PREFIX="$SEKKA_PREFIX" && cmake --build fcitx5-sekka/build --parallel && cmake --install fcitx5-sekka/build && ctest --test-dir fcitx5-sekka/build --output-on-failure && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-final)`
  所要は約 5 分（研究の実測 278 秒＋新しい E2E と RSS のテスト）なので、sidecar のタイムアウトは 10 分以上にする。この形を guard と sidecar が受け付けるかは wave 1 で確かめる。`$PWD` が拒まれたときは、リポジトリに入れたスクリプトを平叙なパスで呼ぶ形（`tools/verify.sh`。`bash` を前に付けない）を試し、それも拒まれたら blocked として利用者に問う
- **Runner-up**: `.planning/config.json` の旧 `build_command`／`test_command` をそのまま使う案。`$(git rev-parse --show-toplevel)` と `$(nproc)` が guard に拒まれ、clippy・fmt も含まれず、受け継いだ `SEKKA_PREFIX` が主作業ツリーを指したまま cinstall する危険があるので落とした。`nix develop --offline -c` で包む案は、bootstrap 系の大量の評価エラーを出し、ネットワークの状況によって長引くおそれがあるので落とした
- **Evidence**: evidence-pitfalls.md §新しい worktree の根から、5 つのゲートを含む project Verify はネットワーク無しで全部通る…、§親シェルから受け継ぐ `SEKKA_PREFIX`・`PKG_CONFIG_PATH` が、主作業ツリーの `.sekka-prefix` を指している、§鮮度チェック `sekka_addon_fresh` は sekka.so の mtime だけを見ていて…、§2 つの worktree が同時に E2E を回しても…、§Dead ends（guard の拒否）。evidence-codebase.md §Nix 開発環境はオフラインでも起動したが…。evidence-stack.md §開発環境・cargo・CMake のビルドはすべてオフラインで通る
- **Confidence**: low
- **Confidence note**: （各段が通ることは high。この1行を guard と sidecar が受け付けるかは未確認）⇒ wave 1 で確かめる

### フル辞書が見つからないときの skip を、検証では不合格にする

- **Decision**: `e2e/conftest.py` の `fulldict_db`（`_find_skkjisyo` が見つけられないときの `pytest.skip`）に、環境変数 `SEKKA_E2E_REQUIRE_FULLDICT=1` のときは skip せずに `pytest.fail` する分岐を足す。既定（変数が無い）の挙動は変えない（D-81 を保つ）。project Verify と、GUIDE-05（SC9）・RSS のテストを持つ task の Verify は、この変数を付けて実行する。判定を強める変更なので、N3 には当たらない
- **Runner-up**: 変更はせず、レビュアーが記録された出力の `-ra` に SKIPPED が無いことを読んで確かめる案。終了コードが 0 のまま SC9 の判定が抜けても、コマンドの結果としては気づけない（AGENTS.md「Silent partial success is the worst outcome」）。`SEKKA_SKKJISYO_SOURCE` に store path を固定する案は、store のハッシュがマシンごとに違い、コマンドに埋め込めないので落とした
- **Evidence**: evidence-pitfalls.md §フル辞書の SKK-JISYO.L は nix store にあり、fulldict のテストは skip せずに走った（見つからなければ終了コード 0 のまま判定が抜ける）。evidence-stack.md §CMake のオフライン経路は SHA256 を照合しない。E2E の fixture は照合する。`e2e/pytest.ini`（`fulldict` マーカー、D-81）
- **Confidence**: medium

### task の Verify の範囲

- **Decision**: E2E を持つ task の Verify は、project Verify と同じ前置き（環境変数を決め直す → cargo build → cinstall → cmake の build・install）を必ず付け、そのあとは task の `files` にあるテストだけを回す。例: `… && (cd libsekka && cargo test --offline conversion) && (cd e2e && pytest -p no:cacheprovider --basetemp=/tmp/sekka-e2e-T00N test_uppercase_rescue.py)`。`--basetemp` は task ごとに一意で短い `/tmp` の下のパスにする（worktree の下は使わない）。`e2e/` 全体と clippy・fmt を含む5つのゲートは、ship の project Verify で1回だけ回す（INTENT と AGENTS.md の「task Verify は project のコマンドを写さない」）。文書だけの task は、ビルドの前置きを付けず、`grep` などでその文書のパスを名指して確かめる。Rust だけの task（B1）は `cd libsekka && cargo test --offline {テスト名}` で足りる（E2E を通らないので cinstall は要らない）
- **Runner-up**: すべての task で `e2e/` 全体を回す案。1回あたり4分以上かかり、並列の worktree では `/tmp/pytest-of-yuta` の片づけがぶつかるおそれがあるので落とした
- **Evidence**: evidence-pitfalls.md §所要時間の大半は 30 秒タイマーの実時間待ちで…、§2 つの worktree が同時に E2E を回しても、バス名はぶつからない。pytest の一時ディレクトリは共有される、§鮮度チェック `sekka_addon_fresh` は…。AGENTS.md「A task Verify must not copy the project command…」
- **Confidence**: high
- **Confidence note**: （`--basetemp` を並列で使ったときの挙動は medium）

## For the planner

- **Wave-1 blockers**: (1) project Verify と、E2E を持つ task の Verify の前置きを、Path の guard と検証 sidecar が受け付けて、隔離を保ったまま通るか（Decision「project Verify のコマンドの形」、confidence low）。wave 1 の task の Verify に、この前置きと1本の E2E をそのまま使って確かめる。拒まれたら、平叙なパスで呼ぶ `tools/verify.sh` に切り替える。(2) 救済の判定（Decision「SC1 の判定方式」）を `conversion.rs` に入れ、E2〜E6 と SC1 の4例を単体テストで固定する。変更前のコードで赤になることを、テストで示す。(3) `SEKKA_E2E_REQUIRE_FULLDICT` を conftest に入れる（以後の Verify が使うので、最初に要る）。(4) 素通しの文字の数え方（D1: (a)）と RSS の指標（D2: (b)）は裁定済み（User rulings）
- **Walking skeleton**: `analyze_input` の変更と単体テスト → 専用ミニ辞書 `uppercase-rescue-dict.skk` と fixture → `e2e/test_uppercase_rescue.py` の1本（`KAnji` + Ctrl-J の第1候補が `Kanji` + Ctrl-J と同じで、漢字である）を、cinstall から始まる前置きつきの Verify で sidecar の中で通す。これが通れば、SC1〜SC4 の残りの E2E、文書、削除、B1・B3、計測は、互いに独立に足せる
- **Pitfalls → tasks**:
  - 受け継いだ `SEKKA_PREFIX`・`PKG_CONFIG_PATH` が主作業ツリーを指す → E2E を持つすべての task と project Verify。`$PWD` から決め直し、`PKG_CONFIG_PATH` は前に足す。主作業ツリーの `.sekka-prefix` に書いていないことを、レビューで確かめる
  - 鮮度チェックが `libsekka.so` を見ない → SC1〜SC4・SC9・RSS の task。Verify は毎回 cargo build と cinstall から始める。cinstall を抜いた Verify は不可
  - フル辞書が無いと GUIDE-05 と RSS が黙って skip される → conftest の task が `SEKKA_E2E_REQUIRE_FULLDICT` を足し、SC9・RSS の task と project Verify がそれを付ける
  - guard が `$(...)`・`bash {file}`・`find -exec`・`xargs` を拒む → すべての Verify。`--parallel`・`$PWD`・相対パスで書く。`git ls-files | grep`（SC7 の check）のようなパイプは、wave 1 で guard が受け付けるかを確かめる
  - pytest の一時ディレクトリの共有 → 並列で E2E を回す task。task ごとに `--basetemp=/tmp/sekka-e2e-{task}` を使う
  - pytest の所要時間（約 5 分）→ project Verify と sidecar のタイムアウト（10 分以上）
  - 単独 `n`・促音・`n'` の扱いのずれ（INTENT Risks）→ 救済の task。判定には `romaji_to_kana`（`flush` で `n`→ん）も `is_strictly_convertible` も使わず、`RomajiConverter::feed` を `flush` せずに使う。`romaji.rs` は変えない
  - 救済前の `KAnji` があいまい検索で偶然同じ語を出し、E2E が変更前でも緑になる → E2E の task。期待の語（漢字など）も assert し、変更前のコードで赤になることを task のログに残す
  - 言語の取り違え → `libsekka/`・`fcitx5-sekka/` を触る task はコメントを英語で書く（`conversion.rs` の単体テストを含む）。`e2e/` のテスト名・コメント、文書、コミットメッセージは日本語。`README.en.md`・`libsekka/README.en.md` は英語
  - 期待値を緩める・xfail や skip を足す（N3）→ すべてのテストの task。既存の期待値とマーカーの差分を出さない。B3 の最大値の assert も、閾値を緩めない
  - 設定を足す（N2）→ 救済の task。`sekka.conf` と `SekkaConfig` に差分を出さない
  - RSS を測る時点と辞書の生成直後の Private_Dirty → RSS の task。Rss と Anonymous で書き、Private_Dirty は使わない。指標・時点・基準を憲章に併記する
  - 辞書の値は再生成で確かめる → libsekka README の task。原本の sha256 を記録し、値は10進の MB で書く
  - 旧 `.planning/config.json` の build/test コマンドを写す → project Verify。clippy・fmt を足し、`$(...)` を外す

## User rulings

- D1（2026-11-25）: 「D1: (a)」— 規則に当たらず素通しされた文字も、`feed` の出力として「完成したかな」に数える。決定「規則に当たらずに素通しされた文字を「完成したかな」に数えるか」に反映
- D2（2026-11-25）: 「D2: (b)」— 憲章の RSS は Sekka 有りと無しの隔離 fcitx5 の VmRSS の差（フル辞書の定常状態）で測り、超過分は build での再計測値を切り上げた上限に書き直す。決定「憲章の RSS の指標と値（SC6）」に反映

## Still unknown

- 検証 sidecar の guard が project Verify の1行（`$PWD`、`&&` の連結、サブシェル）と、SC7 の check のパイプを受け付けるか。guard が sidecar の実行まで覆うかどうか — wave-1 spike
- nix store の SKK-JISYO.L（`0z0b15x7…`）がシステム世代の GC で消えたときの再生成元と、fulldict の E2E の扱い — accept risk（消えたら `SEKKA_E2E_REQUIRE_FULLDICT` の付いた Verify が赤になって表に出る。そのとき、ダウンロードで取り直すかを利用者に問う）
- GUIDE-05 の最大値の assert が、強い負荷の下で偽の赤になる可能性（いまは余裕が 37 倍） — accept risk（INTENT Risks。赤になったら閾値は緩めず、再計測して記録する）
- `--basetemp` を並列の task で使ったときに、fcitx5 のソケットなどが短い `/tmp` の下で問題を起こさないか — wave-1 spike（最初の E2E の task で確かめる）
- 辞書のサイズが 35,635,846 バイト（03.1）から 36,597,042 バイトに増えた理由 — accept risk（README は実測の値を書くだけで、理由は要らない）
- 生成した直後の辞書が smaps で Private_Dirty に見える理由 — accept risk（指標に使わない）
- `tools/mirror.sh` を `--push` なしで試す件 — ship 後の手作業として記録する。成功基準ではない（INTENT Constraints「公開」(b)）
