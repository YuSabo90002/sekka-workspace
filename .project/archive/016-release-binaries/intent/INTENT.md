# Intent — fcitx5-sekka M016

Lane: standard   <!-- Debian 系・Red Hat 系の対応範囲（fcitx5 5.1.13 以降を持つ版と配り方）と、Nix のパッケージの作り方・リリースの workflow が RESEARCH として未決。公開2リポジトリの flake・CI・README と E2E にまたがり、2 task に収まらない。 -->

Review panel: off

Finding skeptics: off

Surfaces: Nix の CLI（公開 flake の `nix build`・`nix profile install`）, NixOS の設定（`i18n.inputMethod.fcitx5.addons`）, Cachix のバイナリキャッシュ（`cachix use sekka`）, 公開リポジトリの GitHub Release のページ, 公開リポジトリの README のインストールの節

## Summary

Sekka（libsekka・fcitx5-sekka）は公開リポジトリにタグを付けて出しているだけで、利用者は libsekka を `cargo cinstall` し、fcitx5-sekka を cmake でビルドし、マスター辞書を別に用意しなければ使えない。GitHub Release も flake も無い。M016 はリリースのときにバイナリを公開する仕組みを作る。Nix flake は必ず対応する: 公開リポジトリ2つにそれぞれ flake を置き（fcitx5-sekka の flake は libsekka の flake を入力にする）、fcitx5-sekka のパッケージにはマスター辞書を含め、Cachix の公開キャッシュ `sekka` にビルド済みのものを載せる。Debian 系・Red Hat 系は research で各ディストリの fcitx5 の版（5.1.13 以降か）と配り方を調べ、decide で範囲を決める。公開リポジトリに `v*` のタグを push すると、公開側の CI が GitHub Release を作って成果物を添付する。最初の実際のリリース（版上げと `v0.12.0` の push）は ship と merge の後の手作業。

## Problem

- 公開リポジトリ（`YuSabo90002/libsekka`・`YuSabo90002/fcitx5-sekka`）には GitHub Release が1つも無く（`gh release list` が空）、公開はタグだけ（evidence-codebase.md）。
- 利用者が使うには、libsekka を `cargo cinstall --release --prefix=/usr --libdir=lib`、fcitx5-sekka を cmake でビルド・install し、マスター辞書を `-DSEKKA_BUILD_DICT=ON` で生成するか自分で置く必要がある（`fcitx5-sekka/README.md:194-262`）。
- モノレポの `flake.nix` は開発環境（`devShells`）だけで `packages` が無く、しかも公開しない（`PUBLISHING.md`）。公開リポジトリには flake が無い。
- fcitx5-sekka は fcitx5 5.1.13 以降を要る（`fcitx5-sekka/CMakeLists.txt:17`）。Ubuntu 24.04 の 5.1.2 では足りない（README）。Debian 系・Red Hat 系でどの版に配れるかが分からない。

## Users

作者本人（NixOS、Nix flake の開発環境）と、公開リポジトリから Sekka を入れる利用者（日本語話者、Linux の fcitx5 利用者。Nix・NixOS の利用者、Debian 系・Red Hat 系の利用者）。

## Success criteria

1. 公開 libsekka のツリー（モノレポの `libsekka/`）に `flake.nix` と `flake.lock` があり、`packages.x86_64-linux.default` が libsekka を出す。モノレポの根で `nix build ./libsekka` が通り、結果に `lib/libsekka.so.0.11`（SONAME）・`lib/pkgconfig/sekka.pc`（`pkg-config --modversion sekka` が `0.11.0`）・C ヘッダ・`bin/sekka-dict-tool` がある。
2. 公開 fcitx5-sekka のツリー（モノレポの `fcitx5-sekka/`）に `flake.nix` と `flake.lock` があり、入力 `libsekka` は公開 libsekka の flake（`github:YuSabo90002/libsekka`、タグで固定）。`packages.x86_64-linux.default` が fcitx5 のアドオン（`sekka.so`、addon・inputmethod の `sekka.conf`）と、SKK-JISYO.L（今の `FetchSkkJisyo.cmake` と同じ固定コミット・SHA256）から生成した `share/fcitx5/sekka/master-dict.db`（0444）を出す。モノレポの根で `nix build ./fcitx5-sekka --override-input libsekka path:./libsekka` がネットワークを固定ハッシュの取得以外に使わずに通る。
3. SC2 で build したパッケージだけを使った隔離 fcitx5（`e2e/conftest.py` の隔離ハーネス）で、Sekka を選んで `Kanji` + Ctrl-J を打つと 漢字 がプリエディットに出て、続けて Enter で確定する。辞書は SC2 のパッケージに入っているものが使われ、手で置いた辞書や `.sekka-prefix` の辞書は使われない。
4. 公開2リポジトリの CI に、`master` への push と `v*` のタグの push で `nix build` を行い、結果を Cachix の公開キャッシュ `sekka` へ push するジョブがある（`cachix/cachix-action`、`authToken` は secret `CACHIX_AUTH_TOKEN`）。fork からの PR では push しない。
5. 公開2リポジトリの CI に、`v*` のタグの push で GitHub Release を作り、decide で決めた成果物を添付するジョブがある。同じタグで再実行しても Release や添付が重複しない。
6. Debian 系・Red Hat 系について、research が示した「fcitx5 5.1.13 以降を持つディストリの版」と配り方の比較から decide が範囲を決め、決めた範囲の成果物（例: .deb・.rpm、リポジトリ、tarball のどれか）を SC5 のジョブが作る。決めた範囲が空のときは、README に対応しない理由（fcitx5 の版など）と手でビルドする手順を書く。
7. 公開2リポジトリの README（日英）のインストールの節に、Nix flake での入れ方（`nix profile install`・`nix build`）、NixOS で `i18n.inputMethod.fcitx5.addons` に入れる設定例、Cachix の使い方（`cachix use sekka`、または `substituters` と `trusted-public-keys`）、SC6 で決めた Debian 系・Red Hat 系の入れ方（または対応しない理由）、GitHub Release の成果物の説明がある。日英は同じ内容。
8. 既存の挙動と検証を変えない: 版は 0.11.0 のまま、`libsekka/src/`・`fcitx5-sekka/src/`・C ABI は変わらない。モノレポの開発環境（`nix develop`）と M015 の Project verify（tools/tests・cargo・cmake・ctest・E2E）が通り、既存のテストの期待値は変わらない。公開2リポジトリの既存の CI ジョブ（archlinux コンテナのビルドとテスト）は残る。

## Edge coverage

| Edge | Criterion | Category | Disposition | Detail |
|------|-----------|----------|-------------|--------|
| E1 | SC1 | boundary | criterion SC1 | 版はちょうど 0.11.0（`Cargo.toml` から取り、flake に版を二重に書かない）。SONAME は `libsekka.so.0.11` |
| E2 | SC2 | concurrency | criterion SC2 | Nix の sandbox はネットワークを持たない。SKK-JISYO.L は固定コミット・SHA256 の fixed-output で取り、ほかの取得はしない |
| E3 | SC2 | boundary | criterion SC2 | `master-dict.db` は 0444（アドオンは書き込み可能な辞書を拒否する）。Nix store の読み取り専用で足りても、パッケージ内のモードは 0444 |
| E4 | SC2 | ordering | held-out | fcitx5-sekka の flake が固定する libsekka のタグは、`GITHUB_ACTION_BUILD_SEKKA_VERSION` と同じ版（今は v0.11.0）。CI のチェックで不一致を落とす |
| E5 | SC3 | adjacency | criterion SC3 | 隔離ハーネスの `XDG_DATA_DIRS`・アドオンの探索先に `.sekka-prefix` や `~/.local/share` が混ざらず、SC2 の結果だけが読み込まれる |
| E6 | SC4 | idempotency | criterion SC4 | 同じ store path を再び push しても成功する（再実行で落ちない）。fork の PR には secret が渡らないので push のステップを動かさない |
| E7 | SC5 | idempotency | criterion SC5 | 同じタグの再実行で Release を作り直さず、同名の添付を重複させない（上書きか skip） |
| E8 | SC5 | empty | criterion SC5 | `v*` 以外のタグ・ブランチへの push では Release を作らない |
| E9 | SC6 | empty | criterion SC6 | decide で決めた範囲が空なら成果物は作らず、README に理由と手順を書く |
| E10 | SC7 | encoding | criterion SC7 | README の日英が同じ内容（手順・コマンド・対象の版が同じ） |
| E11 | SC8 | none | dismissed | 既存の検証の再実行で、新しい入力の形が無い |

## Prohibitions

| Prohibition | Criterion | Must not | Disposition | Detail |
|-------------|-----------|----------|-------------|--------|
| N1 | SC4 | Cachix の auth token をリポジトリ・ログ・flake に書く | judgment | token は secret `CACHIX_AUTH_TOKEN` からだけ渡り、workflow・README・flake に値が無いこと、`echo` などでログに出していないことを final review が確かめる |
| N2 | SC5 | milestone の中で公開リポジトリへ push・タグを付ける、origin の `mirror/*` を動かす、Release を作る | judgment | task の記録・コマンドに公開リモートへの push・タグ・`tools/mirror.sh --push`・`gh release create` の実行が無いか（公開は ship と merge の後の手作業） |
| N3 | SC2 | SKK-JISYO.L（GPL-2.0 以降）由来の辞書を、ライセンスの表示なしに配る | judgment | パッケージ・Release の成果物・README が辞書の出典とライセンスを示していること（今の README の辞書データのライセンスの節と同じ扱い） |
| N4 | SC3 | `dbus-run-session` を使う、`~/.config/fcitx5` に書き込む、実デスクトップの fcitx5 に触れる | judgment | E2E が `e2e/conftest.py` の隔離ハーネスだけを通っているか |
| N5 | SC8 | テストの期待値を緩める・xfail・skip・`#[allow]` を足して通す | judgment | 差分に期待値やマーカーを弱める変更が無いか |
| N6 | SC7 | 利用者に `trusted-users` への追加や `accept-flake-config` を、影響の説明なしに勧める | judgment | README が Cachix を信頼することの意味（その公開鍵で署名されたものを入れる）を一言添えているか |
| N7 | SC1 | none | dismissed | flake の出力の形の基準で、N1〜N3 以外に人に効く懸念は無い |
| N8 | SC6 | 対応しないディストリの版（fcitx5 が 5.1.13 より古いなど）を対応済みであるかのように README や Release に載せる | judgment | README と Release の説明が、対応する版を decide で決めた範囲だけに限り、それ以外は対応しない理由とともに書いていること |

## Scope: in

- 公開2リポジトリのツリー（`libsekka/`・`fcitx5-sekka/`）に `flake.nix`・`flake.lock` を足す（SC1・SC2）。
- fcitx5-sekka のパッケージにマスター辞書を含める（SC2）。
- flake のパッケージを使う E2E（SC3）。
- 公開2リポジトリの CI に Cachix への push と、`v*` タグでの GitHub Release の作成を足す（SC4・SC5）。
- Debian 系・Red Hat 系: research と decide で範囲を決め、決めた範囲の成果物を作る（SC6）。
- 公開2リポジトリの README（日英）のインストールの節（SC7）。

## Scope: out (vetoes)

- 最初の実際のリリース（版上げと `v0.12.0` の push、Release の作成）— 「1. (a)」: ship と merge の後の手作業。
- Cachix のアカウント・キャッシュ `sekka` の作成と secret `CACHIX_AUTH_TOKEN` の登録 — 作者の手作業（milestone の中では行わない。README と workflow はそれを前提にする）。
- aarch64-linux ほか x86_64-linux 以外のシステム — 「3. (a)」。
- NixOS モジュール — 「4. (a)」（`i18n.inputMethod.fcitx5.addons` の設定例だけ）。
- nixpkgs 本体へのパッケージの登録。
- issue #2「Windows版」— 「6. (a)」: 開いたままにして M016 では扱わない。
- 変換・確定などの挙動、`libsekka/src/`・`fcitx5-sekka/src/`・C ABI の変更、版上げ。
- 憲章 IV の 5ms・1ms の計測 — 「#9 accept-drift, #10 accept-drift」（M011 の裁定を保つ）。

## Constraints

- 検証の安全: E2E は `e2e/conftest.py` の隔離ハーネスだけで行う。`dbus-run-session` は使わない。`~/.config/fcitx5` に書き込まない。実デスクトップの fcitx5 の設定に触れない（CLAUDE.md）。
- 言語: 公開サブツリー内のコメント・workflow のコメント・`README.en.md` は英語、`README.md` は日本語（日英同じ内容）。`e2e/`・文書・モノレポのコミットは日本語。公開ミラーに出るメッセージは英語（`tools/mirror.sh --messages`）。
- 公開サブツリーの `.github/workflows/` はミラーされて公開リポジトリで走る。モノレポのルート CI はそれを走らせない。公開側の CI は ship と merge と公開の後にしか確かめられない。
- fcitx5 5.1.13 以降が要る（`fcitx5-sekka/CMakeLists.txt:17`）。辞書の取得は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の固定コミット・SHA256（`c791f578…`）と同じものを使う。
- モノレポの `flake.nix`（開発環境、公開しない）は残す。Rust の版は `rust-toolchain.toml`（1.100.1）。
- integration は pull-request。PR は merge commit か rebase merge で取り込む。CI が通ってから merge する（憲章）。
- Project verify は M015 と同じコマンド（`.project/archive/015-version-0-11-0/plan/PLAN.md`）に、この milestone の flake のビルドと E2E を足したもの。

## Current state (brownfield only)

- **What exists**: `e186de3`（M015 取り込み後、v0.11.0 公開済み、公開2リポジトリの CI 成功）。全ゲート緑（tools/tests 60、cargo test 625、ctest 120/120、E2E 364 passed・xfail 0、RSS 40.2MB）。モノレポの `flake.nix` は devShell だけ。公開リポジトリに flake と GitHub Release は無い。公開側の CI は ubuntu-latest と archlinux コンテナ（`libsekka/.github/workflows/ci.yml`・`fcitx5-sekka/.github/workflows/ci.yml`）。マスター辞書は `-DSEKKA_BUILD_DICT=ON` のときだけ生成（evidence-codebase.md）。
- **Must not break**: 変換・確定・登録・SandS・sticky shift・ヒント・候補ウィンドウ・あいまい一致の並び（M001〜M015）、C ABI、モノレポの開発環境、公開ミラーの手順、公開側の既存の CI ジョブ。
- **Doc-vs-code rulings**: #9・#10（憲章 IV の 5ms・1ms）→ accept-drift（M011 の裁定を保つ）。新しい食い違いは無い（DOCS-AUDIT: verified 209・unverifiable 2）。
- **Ground truth**: `.project/research/evidence-codebase.md`, `.project/research/DOCS-AUDIT.md`

## Risks

- Debian 系・Red Hat 系で fcitx5 5.1.13 以降を持つ版が少ないと、SC6 の範囲が小さくなるか空になる。
- 公開 fcitx5-sekka の flake が公開 libsekka のタグに依存するので、libsekka を先に公開する順序（`PUBLISHING.md`）を flake でも守る必要がある。モノレポの中では `--override-input` でしか確かめられない。
- 公開側の CI（Cachix・Release）は、ship・merge・公開と Cachix の準備の後にしか本番で動かない。milestone の中では workflow の静的な検査とローカルの `nix build` までしか確かめられない。
- Cachix の公開キャッシュは利用者の nixpkgs が flake の `flake.lock` と同じときだけ効く（`inputs.nixpkgs.follows` で合わせると外れる）。

## Open questions

- [RESEARCH] Debian・Ubuntu・Fedora・RHEL（EPEL）・openSUSE など Debian 系・Red Hat 系の各版で、fcitx5（Fcitx5Core）5.1.13 以降を持つのはどれか（2026-12 時点）。
- [RESEARCH] Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。
- [RESEARCH] Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。
- [RESEARCH] GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。
- [RESEARCH] flake のパッケージを E2E の隔離ハーネスで使う方法（今の `e2e/conftest.py` は `.sekka-prefix` を前提にしている）。

## Corrections

<!-- Verbatim user corrections. Append-only, numbered from C1. -->
- C1 2026-12-03: 「このマイルストーンでは、リリース時にバイナリを公開することについて取り組む。nix flakeは絶対対応し、Redhat系、Debian系への対応は議論する」
- C2 2026-12-03: 「1. (a) 2. (b) 3. (a) 4. (a) 5. (a) 6. (a)」（flake は公開2リポジトリにそれぞれ置く、Cachix のバイナリキャッシュも用意する、パッケージに辞書を含める、Debian 系・Red Hat 系は research で調べて決める、`v*` タグで公開側の CI が Release を作る、issue #2 は開いたまま）
- C3 2026-12-03: 「1. (a) 2. (a) 3. (a) 4. (a)」（最初の実際のリリースは含めない、キャッシュ名 `sekka`（個人アカウント）、x86_64-linux だけ、NixOS はパッケージと設定例だけ）
- C4 2026-12-03: 「端と禁止事項: 全部おすすめ approve」（Edge coverage E1〜E11・Prohibitions N1〜N8 を案のまま承認）
- C5 2026-12-03: 「1. (a)」— SC2・E4 の読み替え: `fcitx5-sekka/flake.nix` の入力 `libsekka` は `github:YuSabo90002/libsekka/v<版>` と書き、`<版>` は `fcitx5-sekka/CMakeLists.txt` の `GITHUB_ACTION_BUILD_SEKKA_VERSION` と同じ（一致を検査で確かめる。E4 はこの形で満たす）。公開 libsekka の `v0.11.0` には flake が無いので、`fcitx5-sekka/flake.lock` は milestone の中では作らず、リリースの手作業（libsekka を公開しタグを push → モノレポで `nix flake lock` → コミット → fcitx5-sekka を公開）で作る。この段を `PUBLISHING.md` に足す。SC2 の「fcitx5-sekka に flake.lock がある」は公開時に満たす（libsekka の `flake.lock` は milestone の中で作る）。
- C6 2026-12-03: 「2. (a)」— SC2 の確かめるコマンドを `nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file` に直す（`path:./libsekka` は git が無視する `libsekka/target` まで store にコピーするため）。
- C7 2026-12-03: 「3. (A)」— SC6 の範囲は Ubuntu 26.04 LTS の .deb と Fedora 44・45 の .rpm。各版のコンテナでビルドして GitHub Release に添付する。Debian の安定版・Ubuntu 24.04・RHEL など fcitx5 が 5.1.13 に届かない版は、README と Release に対応しない理由を書く（N8）。
