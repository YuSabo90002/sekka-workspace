# Intent — fcitx5-sekka M018

Lane: quick   <!-- 2 task・1 wave に収まる: T001 は libsekka のユーザー辞書を開くときのロック待ち（libsekka/src のみ）、T002 は配布の準備（.deb のファイル名・文書・テスト・fcitx5-sekka/flake.lock）。両者のファイルは重ならず、wave をまたぐ統合リスクも RESEARCH・NEEDS-USER の未決も無い。 -->

Review panel: off

Finding skeptics: off

Surfaces: none   <!-- キー入力・候補ウィンドウ・設定画面の挙動や表示は変わらない（ロック待ちは、今は失敗する開き直しが成功するようになるだけ）。.deb のファイル名と README の記述が利用者に見えるのは ship・merge・公開の後の手作業の時で、この milestone の成果物は文書とスクリプトの文字列までである。 -->

## Summary

公開 libsekka v0.12.0（M017）の公開で3つのことが分かった。(1) 公開 CI の `nix build`（checkPhase の cargo test）で、ユーザー辞書（sled）を閉じた直後に開き直すテストが `could not acquire lock … WouldBlock` で断続的に落ちる（v0.12.0・master とも1回目が失敗、再実行で通過）。sled 0.34 は閉じた後もしばらくファイルのロックを持つことがあり、同じ形は製品のコード（設定の保存で fcitx5-sekka が辞書を閉じてすぐ開き直す `fcitx5-sekka/src/sekka.cpp:615-624`）にもある。(2) GitHub が添付のファイル名の `~` を `.` に替えるので、.deb は `libsekka_0.12.0-1.ubuntu26.04_amd64.deb` として公開され、`SHA256SUMS`・README・release-notes の `…-1~ubuntu26.04…` と合わなかった（公開中の v0.12.0 の Release は orchestrator が手で `SHA256SUMS` と本文を `.` の名前に直した）。(3) `fcitx5-sekka/flake.lock` は公開 libsekka に flake 付きの `v0.12.0` ができた今、作れる。M018 は、libsekka がユーザー辞書を開くときにロックが外れるのを上限つきで待つようにし（回帰テスト付き）、.deb のファイル名から `~` を外して文書・テストを合わせ、`fcitx5-sekka/flake.lock` を作る。版は上げない。fcitx5-sekka の v0.12.0 の公開、libsekka の直しの公開 master への push は ship と merge の後の手作業。

## Problem

- 断続的に失敗するテストが既定ブランチにある（憲章 II「不安定なテストは許容されない」、DOCS-AUDIT #40）。CPU を絞ると手元でも 200〜300 回に1回起きる（evidence-codebase.md）。閉じた直後に開き直すのは `libsekka/src/dictionary/user_dict.rs` の 11 件（`write_v13_dictionary`・`raw_snapshot` の補助を含む）、`libsekka/bin/sekka-dict-tool.rs` の 3 件、`libsekka/src/capi.rs:6460` の 1 件。
- 公開 CI の `nix.yml` は checkPhase でこのテストを走らせるので、公開側の Nix のビルドが断続的に失敗し、Cachix に載らないときは利用者の手元の `nix build` でも同じことが起きうる。
- 設定を保存すると fcitx5-sekka はユーザー辞書を閉じてすぐ開き直す。ロックが残っているとユーザー辞書の読み込みに失敗し、通知が出る（実機で起きるかは未確認）。
- .deb のファイル名に `~` があり、GitHub の Release の添付では `.` に替わるので、`SHA256SUMS`・README（日英、両サブツリー）・release-notes の名前と合わない（DOCS-AUDIT #31〜#36）。README のとおり `sha256sum -c --ignore-missing SHA256SUMS` を打つと Ubuntu では検証するファイルが無く失敗する。
- `fcitx5-sekka/flake.lock` が無く、公開 fcitx5-sekka の flake は入力を固定していない（`PUBLISHING.md:94-112` の手順）。

## Users

開発者本人（単独）と、公開ミラー（libsekka・fcitx5-sekka）の利用者（Nix・.deb・.rpm）と公開 CI。

## Success criteria

1. libsekka がユーザー辞書を開くとき（`UserDict::open`・`UserDict::open_with`）、sled がファイルのロックを取れなかったとき（`could not acquire lock` の I/O エラー）に限り、短い間隔で開き直しを繰り返し、合計 1 秒以内にロックが外れれば開くのに成功する。1 秒を過ぎても取れなければ、今と同じ `DictError::BackendError` を返す（待ち続けない）。ほかのエラー（パスが無効・権限が無い・壊れたデータなど）は待たずに今と同じく返す。ロックがすぐ取れるとき（今の普通の起動）は待たない。回帰テストがこの3つ（別のハンドルが少し後にロックを放すと成功する／放さなければ上限の後に BackendError を返し、かかった時間が上限を大きく超えない／ロック以外のエラーは待たずに返る）を確かめ、待つ処理を外すと1つ目が失敗する。
2. 閉じた直後に開き直すテスト（`libsekka/src/dictionary/user_dict.rs` の該当テストと補助 `write_v13_dictionary`・`raw_snapshot`、`libsekka/bin/sekka-dict-tool.rs` の 3 件、`libsekka/src/capi.rs` の `set_dictionaries_during_registration_drops_the_inner_steps`）が、ロックの残りで落ちない。テストの補助が生の `sled::open` を使う所も、SC1 と同じ待ち方を通る。CPU を1つに絞った（`taskset -c 0`）`user_dict` のテストの 300 回の繰り返しと、`sekka-dict-tool` のテスト・capi の該当テストの各 100 回の繰り返しで、失敗が 0 回である。
3. .deb のファイル名から `~` を外す: `libsekka/packaging/build-packages.sh` と `fcitx5-sekka/packaging/build-packages.sh` が作る .deb のファイル名は `libsekka_<版>-1.ubuntu26.04_amd64.deb`・`fcitx5-sekka_<版>-1.ubuntu26.04_amd64.deb`。パッケージの中の版（`dpkg-deb -f … Version`）は今と同じ `<版>-1~ubuntu26.04` のまま。`.rpm` の名前と中身は変わらない。`.github/ci/packages.sh` の期待するファイル名も同じ名前になり、`release.yml` の添付の名前と `SHA256SUMS` の行がファイル名と一致する（`~` を含む名前が出ない）。
4. 文書とテストが SC3 の名前に合う: `libsekka/README.md`・`libsekka/README.en.md`・`fcitx5-sekka/README.md`・`fcitx5-sekka/README.en.md`・`libsekka/.github/release-notes.md`・`fcitx5-sekka/.github/release-notes.md` の .deb のファイル名（表と `sudo apt install` の例）が `…-1.ubuntu26.04_amd64.deb` になり、これらのファイルに `-1~ubuntu26.04_amd64.deb` が残らない。`tools/tests/test_readme_install.py` の期待も同じ名前になる。README 日英は同じ内容を保つ。`nfpm.yaml` の `SEKKA_RELEASE` の説明（パッケージの release の値 `1~ubuntu26.04`）は事実のまま残す。
5. `fcitx5-sekka/flake.lock` ができ、入力 `libsekka` の `original.ref` が `v0.12.0`、`locked.rev` が公開 libsekka の `v0.12.0` のコミット `e6c8133`（完全な SHA）を指す。`fcitx5-sekka` の根で `./bin/check_libsekka_tag.sh` が終了コード 0。`nix build ./fcitx5-sekka --no-link`（`--override-input` なし、lock のとおり公開 libsekka v0.12.0 を取る）が成功する。`libsekka/flake.lock` は変わらない。
6. 版は変わらない（libsekka・fcitx5-sekka とも 0.12.0、SONAME `libsekka.so.0.12`）。C ABI・変換の挙動・`fcitx5-sekka/src/` は変わらない。project Verify（M017 と同じコマンド: flake のビルド4つ・tools/tests・cargo build/cinstall/test・clippy・fmt・cmake・ctest・`e2e/` の pytest）がレビュー対象 HEAD ですべて通る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 待つのは合計 1 秒まで。上限ちょうどの前後で、上限の後は BackendError を返し、待ち続けない |
| E2 | SC1 | adjacency | criterion SC1 | ロック以外の sled のエラー（権限・無効なパス・壊れたデータ）は待たずに今と同じく返す。ロックがすぐ取れるときは待たない |
| E3 | SC1 | concurrency | criterion SC1 | 別のハンドル（同じプロセス内）がロックを持っていて、上限より前に放すと開くのに成功する。2つのハンドルが同時に開いたままにはならない（sled の排他ロックを弱めない） |
| E4 | SC2 | concurrency | criterion SC2 | CPU を1つに絞った繰り返しで 0 回の失敗（`user_dict` 300 回、`sekka-dict-tool`・capi の該当テスト各 100 回） |
| E5 | SC3 | encoding | criterion SC3 | ファイル名に `~` を含めない。パッケージの中の版の `~`（dpkg の版の順序）は変えない |
| E6 | SC4 | adjacency | criterion SC4 | `nfpm.yaml` の `SEKKA_RELEASE` の説明の `1~ubuntu26.04` はパッケージの release の値なので変えない |
| E7 | SC5 | boundary | criterion SC5 | lock の libsekka はちょうど `v0.12.0`（`e6c8133`）。`master` や別のタグを指さない |
| E8 | SC6 | none | dismissed | コマンドの合否と版の文字列だけで、境界になる値が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC1 | sled のロックを外す・弱める・共有にすること（2つのハンドルが同じ辞書を同時に書けるようにすること） | criterion SC1 | |
| N2 | SC1 | 上限なしに待つこと、ロック以外のエラーで待つこと | criterion SC1 | |
| N3 | SC2 | 不安定なテストを `#[ignore]`・削除・期待値を緩める・`sleep` を足すだけで通すこと | judgment | 差分にテストの無効化・削除・期待値の緩め・固定の sleep が無いか。待ちは SC1 の仕組みを通っているか |
| N4 | SC3 | パッケージの中の版（release の値 `1~ubuntu26.04`）を変えること | criterion SC3 | |
| N5 | SC6 | 版を上げること、C ABI・変換の挙動・`fcitx5-sekka/src/` を変えること | criterion SC6 | |
| N6 | SC5 | milestone の中で公開リポジトリへ push・タグを付けること、公開済みの v0.12.0 のタグ・Release を変えること、origin の `mirror/*` を動かすこと、Cachix のトークンの値をどこかに書くこと | judgment | task の記録・コマンド・差分に `--push`・公開リモートへの push・`gh release`・`mirror/*` の push・トークンが無いか |
| N8 | SC4 | README 日英の内容を食い違わせること、.deb の名前の外の行を書き換えること | judgment | README・release-notes の差分が .deb の名前の文字だけで、日英で同じ名前になっているか |
| N7 | SC6 | `dbus-run-session` を使うこと、`~/.config/fcitx5` に書き込むこと、実デスクトップの fcitx5 に触れること | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |

裁定（2026-12-04）: 公開の後の手当ては「1. (a) 2. (a)」（1: v0.12.0 の Nix を再実行し、Release の `SHA256SUMS` と本文を `.` の名前に直す、2: M018 は flake.lock・不安定なテスト・.deb の名前・文書）。範囲は「1. (a) 2. (a) 3. (b) 4. (a)」（1: ユーザー辞書を開くときに上限つきでロックを待つ、回帰テスト付き、2: パッケージの版はそのままでファイル名だけ `.ubuntu26.04` にし、文書・テストを合わせ、#39 は次の公開まで accept-drift、3: Cachix の 403 は作者が token を作り直して登録し直すだけで、`nix.yml` は変えず、#18・#21・#37・#38 は直るまで accept-drift、4: 版を上げず、flake.lock は公開済みの libsekka v0.12.0 で作り、fcitx5-sekka は M018 の merge の後に v0.12.0 として公開する）。端と禁止事項・承認は「端と禁止事項: 全部おすすめ approve」（2026-12-04）。

## Scope: in

- `libsekka/src/dictionary/user_dict.rs`: ユーザー辞書を開くときのロック待ち（SC1）と、テストの補助・該当テストの直し（SC2）。
- `libsekka/bin/sekka-dict-tool.rs`・`libsekka/src/capi.rs` の、閉じた直後に開き直すテストの直し（SC2。製品のコードの変更は `user_dict.rs` の開き方だけ）。
- `libsekka/packaging/build-packages.sh`・`fcitx5-sekka/packaging/build-packages.sh`・`.github/ci/packages.sh`: .deb のファイル名（SC3）。
- README 日英（両サブツリー）・両 `release-notes.md`・`tools/tests/test_readme_install.py`: .deb の名前（SC4、DOCS-AUDIT #31〜#36 の fix-doc）。
- `fcitx5-sekka/flake.lock` の作成（SC5、`PUBLISHING.md:94-112` の手順をこの milestone の task で行う）。

## Scope: out (vetoes)

- 版上げ（libsekka 0.12.1 など）— 「4. (a)」。
- `nix.yml` を Cachix への push の失敗で失敗させる変更 — 「3. (b)」。Cachix の token の作り直しと secret の登録し直しは作者の手作業。
- `.rpm` の名前・パッケージの中の版の変更 — 「2. (a)」。
- 公開（libsekka の公開 master への push、fcitx5-sekka の公開と `v0.12.0` のタグ、origin の `mirror/*` の push、GitHub Release）— ship と merge の後の手作業。公開済みの libsekka v0.12.0 のタグと Release はこれ以上変えない。
- `fcitx5-sekka/src/`（設定の保存で閉じて開き直す流れ）の変更 — 直すのは libsekka の開き方の側。
- sled の版上げ・別のデータベースへの置き換え。
- `PUBLISHING.md` の書き換え（#37〜#39 は accept-drift）。
- 憲章 IV の 5ms・1ms を測る計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。
- issue #2「Windows版」・fcitx5-sekka issue #4（変換した後のヒント）。
- 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方・M016 の flake・パッケージ・CI を壊すこと。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` には書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 文書・モノレポのコミット・`e2e/` は日本語。公開サブツリー内のコメントと `README.en.md` は英語（README は日英同じ内容）。
- `unsafe` は `capi.rs` と `immutable_dict.rs` の mmap に限る（憲章 I）。バグ修正には回帰テスト（憲章 II）。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- Cachix のトークンの値はどこにも書かない（M016 N1）。
- `fcitx5-sekka/flake.lock` の作成は公開 libsekka（GitHub）を取りに行く。lock は `nix flake lock ./fcitx5-sekka` で作り、手で書かない。
- Project verify は M017 と同じコマンド（`.project/archive/017-version-0-12-0/plan/PLAN.md`）。deb/rpm のコンテナのビルド（`.github/ci/packages.sh`）は Project verify に入れない。

## Current state (brownfield only)

- **What exists**: `367335d`（M017 取り込み後）。版は 0.12.0。公開 libsekka は `v0.12.0`（`e6c8133`、Release に .deb・.rpm 2つ・`SHA256SUMS`）、公開 fcitx5-sekka は `v0.11.0` のまま。project Verify は `367335d` で通る（E2E 366 passed）。ユーザー辞書は `UserDict::open_with`（`libsekka/src/dictionary/user_dict.rs:198`）が `sled::open` を1回だけ呼び、ロックを待たない。sled 0.34.7 はロックを取れないとすぐ `WouldBlock` を返し、ロックは最後の `Arc<File>` が消えたときに外れる（`Db::drop` が返った後のこともある）。.deb の名前の `~` は `build-packages.sh` の `release="1~ubuntu${VERSION_ID}"` から nFPM が既定の名前を作るため（`--target` にディレクトリを渡している）。Cachix への push は 403 で全件失敗している（キャッシュは空、作者の token の問題）（evidence-codebase.md・DOCS-AUDIT.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウのページ送り・M014 の並べ方、ユーザー辞書の一度きりの移行（D-195）と読み取り専用の開き方、C ABI、M016 の flake・パッケージ・公開 CI、公開ミラーの手順。
- **Doc-vs-code rulings**: #9・#10 → accept-drift（M011）。#17・#19・#20・#22 は公開で真になった。#23〜#30（fcitx5-sekka の公開前の記述）→ accept-drift のまま（「3. (a)」、M017）。#18・#21・#37・#38（Cachix）→ accept-drift（「3. (b)」、2026-12-04、token を直すまで）。#31〜#36（.deb の名前）→ fix-doc（「2. (a)」、2026-12-04）。#39（再実行で添付を置き換える記述）→ accept-drift（「2. (a)」、次の公開まで）。#40（不安定なテスト）→ fix-code（「1. (a)」、2026-12-04）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- sled のロックの残りは環境とタイミングで決まり、テストで必ず再現できない。回帰テストは「別のハンドルが少し後にロックを放す」形で待つ処理を確かめ、残りの確かさは CPU を絞った繰り返し（SC2）で見る。
- ロックが別のプロセス（2つ目の fcitx5 など）に握られているときは、今はすぐ失敗するのが、最大 1 秒待ってから失敗するようになる。起動時間の上限（憲章 IV、200ms）はロックがすぐ取れる普通の起動には影響しない。
- `fcitx5-sekka/flake.lock` の作成と `nix build ./fcitx5-sekka`（override なし）はネットワークと GitHub に依存する。
- 公開 CI（`release.yml`）が新しい .deb の名前で Release を作れることは、fcitx5-sekka の `v0.12.0` の公開の後にしか確かめられない。

## Open questions

- none

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
