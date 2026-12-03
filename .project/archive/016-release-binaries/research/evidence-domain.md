# Evidence — domain

<!-- Written by one researcher role. Consumed by the decider. -->

Dimension: domain
Questions assigned: Debian・Ubuntu・Fedora・RHEL（EPEL）・openSUSE など Debian 系・Red Hat 系の各版で、fcitx5（Fcitx5Core）5.1.13 以降を持つのはどれか（2026-12 時点）。; Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。

## Finding: Debian の安定版（13 trixie・12 bookworm）はどれも 5.1.13 に届かない。届くのは testing（14 forky）と sid だけ

- **Claim**: 2026-12-03 時点の Debian の fcitx5 は bullseye 5.0.5-1、bookworm 5.0.21-3、bookworm-backports 5.1.12-2~bpo12+1、trixie 5.1.12-2（trixie-backports に fcitx5 は無い）、forky（testing）5.1.23-1、sid 5.1.25-1。サポート中の安定版（13・12、11 は LTS）は全部 5.1.13 未満。
- **Source**: https://qa.debian.org/madison.php?package=fcitx5&text=on （2026-12-03 に取得）、repology API https://repology.org/api/v1/project/fcitx5 （debian_13 5.1.12・debian_14 5.1.23）、サポート期間は https://endoflife.date/api/debian.json （13 は 2030-06-30 まで、12 は 2028-06-30 まで）
- **Confidence**: high
- **Why it matters here**: SC6 の範囲で、Debian の安定版の利用者には配っても動かない（`find_package(Fcitx5Core 5.1.13 REQUIRED)` で配布側のビルドもできない）。Debian は testing/sid だけが対象になりうる。

## Finding: Ubuntu で 5.1.13 以上は 26.04 LTS（5.1.19）・26.10（5.1.22）と開発版だけ。24.04 LTS は 5.1.7

- **Claim**: Launchpad の公開ソースは noble（24.04 LTS）5.1.7-1build3、questing（25.10、2026-07-01 に EOL）5.1.14-1、resolute（26.04 LTS、2031-05 まで）5.1.19-1、stonking（26.10、2027-07-15 まで）5.1.22-1、tenacious（27.04 開発中）5.1.24-1（proposed に 5.1.25-1）。jammy（22.04）は 5.0.14。サポート中で 5.1.13 以上は 26.04 と 26.10。
- **Source**: https://api.launchpad.net/1.0/ubuntu/+archive/primary?ws.op=getPublishedSources&source_name=fcitx5&exact_match=true&status=Published （2026-12-03 に取得）、https://endoflife.date/api/ubuntu.json 。注記: リポジトリの `fcitx5-sekka/README.md:196` と `fcitx5-sekka/CMakeLists.txt:14-15` のコメントは Ubuntu 24.04 を「5.1.2」と書くが、Launchpad の noble Release は 5.1.7。どちらでも 5.1.13 未満で結論は変わらない（文書の数字のずれは別に扱う）。
- **Confidence**: high
- **Why it matters here**: Debian 系で実際に対象になりうるのは Ubuntu 26.04 LTS と 26.10 だけで、24.04 LTS の利用者は対象外になる（N8: 対応しない版を対応済みに書かない）。

## Finding: Fedora はサポート中の 44・45 がともに 5.1.24（5.1.25 が testing 待ち）。43 は 2026-12-01 で EOL

- **Claim**: Fedora の mdapi で f44 5.1.24-1.fc44、f45 5.1.24-1.fc45、rawhide 5.1.24（bodhi では F46 に 5.1.25 が stable、F44・F45 に 5.1.25 が pending）。repology では fedora_43 が 5.1.21。Fedora 43 は 2026-12-01 に EOL、44 は 2027-06-02 まで、45 は 2027-12-08 まで。
- **Source**: https://mdapi.fedoraproject.org/f44/srcpkg/fcitx5 ・ https://mdapi.fedoraproject.org/f45/srcpkg/fcitx5 ・ https://bodhi.fedoraproject.org/updates/?packages=fcitx5 ・ https://endoflife.date/api/fedora.json （いずれも 2026-12-03 に取得）
- **Confidence**: high
- **Why it matters here**: Red Hat 系で確実に対象になるのは Fedora の現行版。ただし Fedora は約13か月で版が入れ替わるので、版ごとのビルドを続ける手間がかかる。

## Finding: RHEL・EPEL（8・9・10）には fcitx5 のビルド済みパッケージが無い

- **Claim**: EPEL の公開ミラー（`/pub/epel/{8,9,10,10.2,10.3,10.4}/Everything/x86_64/Packages/f/`）に `fcitx5-<版>` の rpm は無く、bodhi に EPEL の fcitx5 の update も無い。dist-git には `epel10`・`epel10.2`・`epel10.3` のブランチがあり spec は Version 5.1.17 だが、出荷された形跡は見つからない。RHEL 本体は fcitx5 を持たない（repology の一覧にも RHEL/EPEL/CentOS/Alma の fcitx5 が無い）。
- **Source**: https://dl.fedoraproject.org/pub/epel/10/Everything/x86_64/Packages/f/ （ほか 8・9・10.x を同様に確認）、https://src.fedoraproject.org/api/0/rpms/fcitx5/git/branches 、https://src.fedoraproject.org/rpms/fcitx5/raw/epel10/f/fcitx5.spec 、https://bodhi.fedoraproject.org/updates/?packages=fcitx5&releases=EPEL-10.3&releases=EPEL-10.2&releases=EPEL-10.1 （結果 0 件）、repology API
- **Confidence**: medium
- **Why it matters here**: RHEL 系（Alma・Rocky を含む）では fcitx5 本体から自前で用意しない限り Sekka は入らない。SC6 の範囲から外す根拠になる。EPEL10 のブランチがあるので将来入る可能性はある（出荷の有無は将来再確認が要る）。

## Finding: openSUSE は Leap 16.0 が 5.1.13 ちょうど、Tumbleweed が 5.1.23。Leap 15.6 は 5.1.1 で 2026-04 に EOL

- **Claim**: Leap 16.0 の OSS リポジトリに `fcitx5-5.1.13-bp160.2.1`・`fcitx5-5.1.13-bp160.3.1`、Tumbleweed に `fcitx5-5.1.23-1.1`。Leap 16.0 は 2027-10-31 まで。repology で opensuse_leap_15_6 は 5.1.1。
- **Source**: https://download.opensuse.org/distribution/leap/16.0/repo/oss/x86_64/ ・ https://download.opensuse.org/tumbleweed/repo/oss/x86_64/ （2026-12-03 に取得）、https://endoflife.date/api/opensuse.json 、repology API
- **Confidence**: high
- **Why it matters here**: Leap 16.0 はちょうど下限なので、Leap 16.0 でビルドしたものは下限の fcitx5 で動く確認にもなる。Tumbleweed はローリングで、版の差に追従し続ける必要がある。

## Finding: fcitx5 のアドオンの互換は SONAME `libFcitx5Core.so.7` で、CMake の版判定は AnyNewerVersion。古い本体で新しい本体向けにビルドしたアドオンが動く保証は無い

- **Claim**: fcitx5 の `src/lib/fcitx/CMakeLists.txt` は `ecm_setup_version(... SOVERSION 7)` で、COMPATIBILITY を指定していないので ECM の既定 `AnyNewerVersion` になる（5.1.13 を要るアドオンは 5.1.25 の開発ファイルでも configure を通る）。ライブラリは 5.x の間 SONAME 7 のまま。アドオンの読み込み時の版の確認は `[Addon/Dependencies]` に `core:<版>` と書いたときだけ行われ（`addonmanager.cpp` の `checkDependencies` が `depVersion <= version_` を見る）、Sekka の `sekka-addon.conf.in.in` は `0=core` と版なしで書いている。したがって、新しい fcitx5 でビルドしたアドオンを古い fcitx5 に入れると、版の確認では落ちず、新しいシンボルの解決で失敗しうる。
- **Source**: https://raw.githubusercontent.com/fcitx/fcitx5/master/src/lib/fcitx/CMakeLists.txt （68-80 行）、https://raw.githubusercontent.com/KDE/extra-cmake-modules/master/modules/ECMSetupVersion.cmake （「defaults to AnyNewerVersion」）、https://raw.githubusercontent.com/fcitx/fcitx5/master/src/lib/fcitx/addonmanager.cpp （85-110 行）、https://raw.githubusercontent.com/fcitx/fcitx5/master/src/lib/fcitx/addoninfo.cpp 、リポジトリ `fcitx5-sekka/src/sekka-addon.conf.in.in`
- **Confidence**: medium
- **Why it matters here**: バイナリの .deb・.rpm は「その版のディストリの fcitx5 でビルドしたもの」を版ごとに配るのが安全で、1つのバイナリを全ディストリに配る tarball は ABI の保証が弱い。`core:5.1.13` を conf に足すと古い本体で明示的に読み込みを拒否できる（ただし M016 は `fcitx5-sekka/src/` を変えない制約 SC8 があり、conf は `src/` 内）。

## Finding: ディストリ自身は fcitx5 のアドオンを SONAME の自動依存だけで縛り、本体の更新に合わせてアドオンをまとめて出し直す

- **Claim**: Fedora の `fcitx5-skk.spec` は `BuildRequires: pkgconfig(Fcitx5Core)` だけで、fcitx5 本体の版への明示の `Requires` は無い（実行時の依存は rpm の自動依存 `libFcitx5Core.so.7` に任せる）。一方 bodhi では fcitx5 5.1.25 の update が fcitx5-anthy・fcitx5-skk・fcitx5-rime などのアドオンと1つの update にまとめられている。Debian の fcitx5 は `libfcitx5core7` を分けて出し、`debian/` に symbols ファイルを持たない（依存は shlibs による）。
- **Source**: https://src.fedoraproject.org/rpms/fcitx5-skk/raw/rawhide/f/fcitx5-skk.spec 、https://bodhi.fedoraproject.org/updates/?packages=fcitx5 、https://sources.debian.org/api/src/fcitx5/5.1.25-1/debian/ ・ https://sources.debian.org/data/main/f/fcitx5/5.1.25-1/debian/control
- **Confidence**: medium
- **Why it matters here**: サードパーティの .deb・.rpm も、依存は `libfcitx5core7`／`libFcitx5Core.so.7` で書けば足りるが、本体の版上げのたびに出し直すのが現場の慣行で、保守の手間は「ディストリの版の数 × 本体の版上げ」に比例する。

## Finding: Launchpad PPA は署名したソースパッケージだけを受け付け、ビルド中はネットワークが無い。Rust の依存は vendoring が要る

- **Claim**: PPA はソースとバイナリの混ざった upload を拒み、ソースのみ（`debuild -S` の `_source.changes`）を受け付ける。upload は Launchpad のアカウントに登録した鍵で署名が要る。同じ版の再 upload は拒否される。Launchpad のビルドは外部ネットワークを意図的に許さないので、cargo の依存は `cargo vendor` でソースに含める必要がある。Ubuntu の版ごとに upload する。
- **Source**: https://ubuntu.com/docs/launchpad/user/explanation/packaging/package-upload-errors/ （WebSearch の要約経由）、https://bugs.launchpad.net/launchpad/+bug/1812282 、https://domcyrus.github.io/rust/networking/ubuntu/packaging/2025/10/14/linux-packaging-ubuntu-ppa.html （「By far the most complex and time-consuming process」、WebSearch の要約経由）
- **Confidence**: medium
- **Why it matters here**: PPA なら apt で更新が届くが、GPG 鍵の管理・Rust の vendoring・Ubuntu 26.04/26.10 の版ごとの upload・libsekka と辞書（GPL の SKK-JISYO.L）の同梱をまとめて抱えることになり、M016 の範囲では重い。

## Finding: ディストリの Rust は 1.100.1 より古い（Ubuntu 26.04 は 1.93、Debian trixie は 1.85、Fedora 44/45 は 1.100.1）

- **Claim**: Ubuntu の `rust-defaults` は resolute（26.04）1.93.1、stonking（26.10）1.97.1。Debian trixie の rustc は 1.85.1（trixie-backports 1.97.1）、forky 1.99.1。Fedora f44・f45 の rust は 1.100.1。libsekka は `rust-toolchain.toml` で 1.100.1 に固定し、`Cargo.toml` に `rust-version` は書いていない。
- **Source**: https://api.launchpad.net/1.0/ubuntu/+archive/primary?ws.op=getPublishedSources&source_name=rust-defaults&exact_match=true&status=Published 、https://qa.debian.org/madison.php?package=rustc&text=on 、https://mdapi.fedoraproject.org/f44/srcpkg/rust ・ https://mdapi.fedoraproject.org/f45/srcpkg/rust 、リポジトリ `rust-toolchain.toml`・`libsekka/Cargo.toml:4`
- **Confidence**: medium
- **Why it matters here**: ネットワークの無いディストリのビルダー（PPA・OBS・Copr の既定）でディストリの rustc を使うと、libsekka がその版でビルドできるか未確認（MSRV が宣言されていない）。GitHub Actions のコンテナで rustup を使ってビルドする方式なら、この問題を避けられる。

## Finding: Copr は Fedora・EPEL・openSUSE（Tumbleweed・Leap 16.0）の chroot を1つの SRPM からビルドし、リポジトリは署名される。GitHub のタグの webhook で再ビルドできる

- **Claim**: Copr の有効な chroot に `fedora-43/44/45/rawhide`、`epel-8/9/10`、`opensuse-tumbleweed`、`opensuse-leap-16.0` などがある（x86_64）。1つのビルドで同じ SRPM を全 chroot に使う。リポジトリは署名される（鍵は Copr 側が管理）。「make srpm」の方式ではネットワークを使えて、`--enable-net` の設定もある。GitHub の webhook でタグ・commit ごとに再ビルドでき、タグは `PKGNAME-VERSION[-RELEASE]` の形が要る。最新以外の古いビルドは 14 日で消える。
- **Source**: https://copr.fedorainfracloud.org/api_3/mock-chroots/list （2026-12-03 に取得）、https://docs.copr.fedorainfracloud.org/user_documentation.html 、https://man.archlinux.org/man/copr-cli.1.en.raw （`--enable-net`、WebSearch の要約経由）
- **Confidence**: medium
- **Why it matters here**: Red Hat 系（Fedora 44/45、openSUSE Leap 16.0・Tumbleweed）を1つの spec で賄え、署名と更新配信を Copr 任せにできる。ただし公開リポジトリのタグ名 `v0.12.0` は Copr の webhook の期待する形と違い、Copr のアカウントと設定は作者の手作業（INTENT の Cachix と同じ扱い）になる。

## Finding: OBS は1つのプロジェクトから Debian・Ubuntu・Fedora・openSUSE 向けを作り、リポジトリを署名する

- **Claim**: openSUSE Build Service は同じソースから Fedora・Debian・Ubuntu・SUSE 向けを出せる。Debian 系はプロジェクトの Repositories に「Add from a Distribution」で Debian_12 などの target を足す。リポジトリの署名鍵は所有者の home プロジェクトから継ぎ、利用者は `signing_keys/download?kind=gpg` の鍵を `signed-by` に置いて apt に足す。Debian 系は `.dsc`、RPM 系は `.spec` の2つのレシピを保つ。
- **Source**: https://wiki.debian.org/OpenSuseBuildService 、https://openbuildservice.org/help/manuals/obs-user-guide/cha-obs-package-formats 、https://build.opensuse.org/ （WebSearch の要約経由）
- **Confidence**: medium
- **Why it matters here**: Debian 系と Red Hat 系を一か所で賄える唯一の方式だが、レシピが2つ（dsc と spec）になり、ビルド中のネットワーク可否は確認できなかった（Rust の vendoring が要る可能性が高い）。

## Finding: GitHub Release に .deb・.rpm を添付する方式は、依存を手で書き、署名は任意。更新は届かない

- **Claim**: nFPM は deb・rpm などを1つの YAML から作るが、`depends` は手書き（共有ライブラリの依存の自動検出は無い）で、deb・rpm の署名は `signature.key_file` を設定したときだけ行う。GitHub Release に置いた単体のパッケージは apt/dnf のリポジトリではないので、利用者に更新は自動では届かない。`dpkg-shlibdeps`／rpmbuild の自動依存を使うには、各ディストリの版のコンテナ（例: ubuntu:26.04・fedora:44・opensuse/leap:16.0）の中でビルドする必要がある。
- **Source**: https://nfpm.goreleaser.com/ 、https://nfpm.goreleaser.com/docs/configuration/
- **Confidence**: medium
- **Why it matters here**: SC5 の Release のジョブの中で完結し（外部アカウントや鍵が要らない）、作者の手作業が増えないのが利点。ABI の Finding から、版ごとのコンテナでビルドした成果物を版名入りで添付するのが安全で、マトリクスの数（例: Ubuntu 26.04・26.10、Fedora 44・45、openSUSE Leap 16.0・Tumbleweed）が保守の手間になる。

## Finding: ディストリを問わない tarball は fcitx5 の ABI を保証できない

- **Claim**: アドオンの互換は SONAME 7 と新しいシンボルの有無だけで決まり（ABI の Finding）、下限 5.1.13 の環境でビルドしたものなら新しい 5.1.x でも読み込める見込みはあるが、libstdc++/glibc の版の差（ビルド環境より古いディストリで失敗）も加わる。tarball は `/usr/lib/fcitx5` などへの配置を利用者の手に任せ、パッケージマネージャの管理外になる。
- **Source**: https://raw.githubusercontent.com/fcitx/fcitx5/master/src/lib/fcitx/CMakeLists.txt 、https://download.opensuse.org/distribution/leap/16.0/repo/oss/x86_64/ （5.1.13 を持つ最古の環境が Leap 16.0 である根拠）。glibc/libstdc++ の版の差は一般的な ELF の仕組みからの推論で、出典は no reliable source found
- **Confidence**: low
- **Why it matters here**: 作るのは最も簡単だが、N8（対応しない版を対応済みに見せない）の点で、動く範囲を README で正確に言いにくい。

## Assigned questions — answers

- Debian・Ubuntu・Fedora・RHEL（EPEL）・openSUSE など Debian 系・Red Hat 系の各版で、fcitx5（Fcitx5Core）5.1.13 以降を持つのはどれか（2026-12 時点）。 → サポート中で 5.1.13 以上を持つのは、Ubuntu 26.04 LTS（5.1.19）・26.10（5.1.22）、Debian testing 14 forky（5.1.23）・sid（5.1.25）、Fedora 44・45（5.1.24、5.1.25 が pending）、openSUSE Leap 16.0（5.1.13 ちょうど）・Tumbleweed（5.1.23）。持たないのは Debian 13 trixie（5.1.12）・12 bookworm（5.0.21、backports 5.1.12）・11、Ubuntu 24.04 LTS（5.1.7）・22.04（5.0.14）、openSUSE Leap 15.6（5.1.1、EOL）、RHEL 8/9/10 と EPEL（fcitx5 の出荷無し）。Fedora 43 は 5.1.21 だが 2026-12-01 に EOL。出典: qa.debian.org madison、Launchpad API、mdapi.fedoraproject.org・bodhi、dl.fedoraproject.org/pub/epel、download.opensuse.org、repology API、endoflife.date（各 Finding）。
- Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。 → ABI は SONAME 7 で、新しい本体でビルドしたアドオンが古い本体で動く保証が無いので、どの方式でも「ディストリの版ごとにその版の fcitx5 でビルド」が要る。保守の手間が最も小さいのは GitHub Release の CI（SC5 のジョブ）で版ごとのコンテナ（ubuntu:26.04/26.10、fedora:44/45、openSUSE Leap 16.0/Tumbleweed）でビルドした .deb・.rpm を添付する方式（外部アカウント・鍵が不要、Rust は rustup で 1.100.1 を使える。ただし更新は届かず、依存は手書きか各コンテナの自動依存）。Copr は Red Hat 系と openSUSE を1つの spec・署名済みリポジトリで賄え更新も届くが、アカウントの準備が作者の手作業。PPA は署名・vendoring・版ごとの upload で最も重い（実例の記述でも「最も複雑」）。OBS は Debian 系・RPM 系を一か所で賄えるがレシピが2つ。tarball は ABI と glibc の保証が弱く N8 に反しやすい。対象の版自体が少ない（Debian 安定版・Ubuntu 24.04・RHEL は対象外）ことも判断材料。結論の選択は decide。出典: 各 Finding。

## Dead ends

- https://docs.pagure.org/copr.copr/user_documentation.html — 404。現行の文書は docs.copr.fedorainfracloud.org に移っていた。
- https://help.launchpad.net/Packaging/PPA/BuildingASourcePackage — documentation.ubuntu.com → ubuntu.com/docs と転送され最後は 404。PPA の決まり事は WebSearch の要約（upload errors の頁と Launchpad bug 1812282）に頼った。
- https://docs.copr.fedorainfracloud.org/faq.html — 404。Copr の EOL chroot の現行の扱いと署名鍵の詳細は確認できなかった。
- mdapi の `epel8`/`epel9`/`epel10`/`epel10.3` の `srcpkg/fcitx5` — 400（パッケージ無し、またはブランチ名の不一致）。代わりに dl.fedoraproject.org の EPEL のディレクトリ一覧で不在を確認した。
- https://build.opensuse.org/distributions.xml ・ api.opensuse.org/distributions — 認証が要り、OBS の target の一覧は取れなかった。OBS のビルド中のネットワーク可否も no reliable source found。
- en.opensuse.org/openSUSE:Build_Service_Debian_builds — 30 秒応答なし。
- fcitx5 の作者（csslayer）によるアドオンの ABI の方針の明文 — WebSearch で見つからず（fcitx-im.org の Addon Type の頁は Fcitx 4 の FCITX_ABI_VERSION の記述）。ABI の結論はソースコード（CMakeLists・addonmanager.cpp）から読んだ。
- trixie-backports の fcitx5 — madison に出ない（backports は rustc のみ）。
