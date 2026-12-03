# Evidence — codebase

<!-- Written by the codebase mapper during /gsd-path-inspect. Read by define
     (brownfield mode), researchers (fifth standard dimension), the planner
     (conventions are binding), and reviewers. -->

Repo root: /home/yuta/Documents/sekka-fcitx5
Scanned: 2026-12-04（Audited HEAD fb8e39b8855db53e256b0ce5b0f45c0bc36bbe3a、検証用サイドカーで実施）
Checks run: `nix develop --command python3 -B -m pytest -p no:cacheprovider -q tools/tests` → 147 passed（`test_e4_check_passes_on_real_tree` を含み、`fcitx5-sekka/bin/check_libsekka_tag.sh` は実ツリーで exit 0）。`python3 -m pytest tools/tests`（dev shell 外）→ `ModuleNotFoundError: yaml` で収集エラー（dev shell 前提）。`git ls-remote --tags libsekka-public` / `fcitx5-sekka-public` → 両方に `v0.11.0` まで（v0.12.0 なし）。`git ls-remote <public> master` → libsekka 842cca7、fcitx5-sekka 4c84138（= `pub/*` の先頭）。cargo・cmake・ctest・E2E・`nix build` は走らせていない（版上げの inspect には過剰、M016 ship の verify-ledger が直近の証拠）。

## Map

- **Stack**: Rust（`rust-toolchain.toml` で 1.100.1、`libsekka/Cargo.toml` edition 2021、crate 名 `sekka` 版 0.11.0、cbindgen + cargo-c）／C++20 の fcitx5 アドオン（`fcitx5-sekka/CMakeLists.txt`: CMake ≥3.13、`Fcitx5Core 5.1.13` 以上、`pkg_check_modules(SEKKA ... sekka>=0.11.0)`）／Python pytest の E2E（`e2e/`）と tools テスト（`tools/tests/`、PyYAML が要り dev shell 前提）／Nix flake（ルート `flake.nix` の dev shell、M016 で `libsekka/flake.nix`+`flake.lock`、`fcitx5-sekka/flake.nix` を追加）／公開 CI は GitHub Actions（各サブツリーの `.github/workflows/{ci,nix,release}.yml`）、パッケージは nfpm 2.49.0 で deb/rpm（`*/packaging/`）。
- **Entry points**: C ABI `libsekka/src/capi.rs`（`sekka_version` は `CARGO_PKG_VERSION` を返す、capi.rs:809）、CLI `libsekka/bin/sekka-dict-tool.rs`、fcitx5 アドオン `fcitx5-sekka/src/sekka.cpp`（`FCITX_ADDON_FACTORY_V2`）。配布経路は (a) flake の `packages.x86_64-linux.default`／`fcitx5-with-sekka`、(b) `v*` タグ push で動く `release.yml`（Ubuntu 26.04・Fedora 44/45 のコンテナで deb/rpm と SHA256SUMS を GitHub Release へ）、(c) `nix.yml`（master/`v*` push で `nix build` → Cachix `sekka`）。
- **Architecture**: libsekka（状態機械・ローマ字・候補・辞書）を fcitx5-sekka が C ABI 経由で fcitx5 UI に写す二層。モノレポ（private）が canonical で、`tools/mirror.sh` が `mirror/<name>..HEAD` のサブツリーのコミットを英語メッセージ付きで `pub/<name>` に再生して公開リポジトリへ push する（PUBLISHING.md）。公開 fcitx5-sekka の CI は公開 libsekka の `v<版>` タグを参照するため、公開順は libsekka → タグ → fcitx5-sekka の flake.lock 作成 → fcitx5-sekka → タグ。
- **Conventions**: Rust は clippy 警告ゼロ・fmt、C++ は `-Wall -Wextra -Werror`。公開サブツリーのコメントは英語、それ以外の文書・E2E・コミットは日本語。コミット件名は Conventional Commits か GSD Path の `T###:`/`plan:`/`build:`/`ship:`（`tools/commitlint.py`）。版上げの前例（M015 T001、271a0ef）は1 task・quick lane で、触ったのは `libsekka/Cargo.toml`・`Cargo.lock`・`fcitx5-sekka/CMakeLists.txt`（project VERSION・`GITHUB_ACTION_BUILD_SEKKA_VERSION`・`sekka>=`）・metainfo の `<release>` 追加・README。Project verify は M016 PLAN の形（flake build 2種 + dev shell 内の tools/tests・cargo・cmake・ctest・E2E）。
- **Maturity**: M001〜M016 出荷済み（`milestone/001`〜`016` タグ）。tools/tests は 147 件緑。M016 の MANIFEST は全 SC met・project verify pass。`libsekka/src/`・`fcitx5-sekka/src/` は M015 ship（884769e）から HEAD まで変更なし（`git diff --stat 884769e fb8e39b -- libsekka/src fcitx5-sekka/src` が空）。
- **Recent activity**: 直近は M016 release-binaries（f7c42c1〜cfbce84: 両サブツリーの flake、deb/rpm スクリプト、nix.yml・release.yml、README のインストール節、`FetchSkkJisyo.cmake` の CACHE STRING 修正 T007）、その前が M015 の 0.11.0 版上げ、M014 の SymSpell 段の並び替え。

## Finding: 版の文字列は Cargo.toml・CMakeLists.txt の3か所・flake.nix・metainfo に分散し、パッケージ・release.yml はそこから導出する

- **Claim**: 0.11.0 を直書きしている現役の箇所は `libsekka/Cargo.toml:3`、`libsekka/Cargo.lock:667`、`fcitx5-sekka/CMakeLists.txt:2`（project VERSION）・`:28`（`# GITHUB_ACTION_BUILD_SEKKA_VERSION=`）・`:29`（`sekka>=0.11.0`）、`fcitx5-sekka/flake.nix:7`（`libsekka.url = "github:YuSabo90002/libsekka/v0.11.0"`）、`fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:17`（`<release version="0.11.0" date="2026-12-03"/>`）。nfpm の版・libsekka 依存の下限・`release.yml` のタグ照合・flake の `version` はいずれも Cargo.toml / CMakeLists.txt / `bin/sekka_version.sh` から読むので直書きは無い。
- **Source**: `git grep -n -E '0\.11\.0|0\.10\.0'`、`libsekka/flake.nix:45`、`fcitx5-sekka/flake.nix:21-26`、`*/packaging/nfpm.yaml`、`*/.github/workflows/release.yml`（check-version ジョブ）
- **Confidence**: high
- **Why it matters here**: M015 の版上げ task の files に無かった `fcitx5-sekka/flake.nix` が今回は必須。flake.nix のタグと `GITHUB_ACTION_BUILD_SEKKA_VERSION` がずれると `tools/tests/test_fcitx5_sekka_flake.py::test_e4_check_passes_on_real_tree` と公開側の `nix.yml`・`release.yml` の `check_libsekka_tag.sh` が落ちる。

## Finding: 0.11.0 の SONAME（libsekka.so.0.11）が README 日英と nfpm.yaml のコメントに直書きされている

- **Claim**: cargo-c の SONAME は 0.x では `libsekka.so.0.<minor>` なので 0.12.0 で `libsekka.so.0.12` に変わるが、`libsekka/README.md:66`・`libsekka/README.en.md:77` が `lib/libsekka.so.0.11` と書き、`fcitx5-sekka/packaging/nfpm.yaml:14` のコメントも `libsekka.so.0.11` と書く。公開 CI（`libsekka/.github/workflows/nix.yml:40-46`）は版から SONAME を計算するので CI は壊れない。
- **Source**: `git grep -n -E 'so\.0\.|libsekka\.so\.'`
- **Confidence**: high
- **Why it matters here**: grep を `0.11.0` で切ると拾えない。README 日英の同期義務（憲章）があり、版上げ task の files に README 日英と nfpm.yaml を入れるか、define で「記述は版に依存しない書き方に直す」かを決める必要がある。一方 `libsekka/README*.md` の「0.11.0 からの SymSpell の段の並べ方」（README.md:242、README.en.md:260）は履歴の記述で上げてはいけない。

## Finding: fcitx5-sekka/flake.lock はまだ無く、公開 libsekka の v0.11.0 には flake が無い

- **Claim**: `fcitx5-sekka/flake.lock` はツリーに無い（`libsekka/flake.lock` はある）。PUBLISHING.md:94-112 は、公開 libsekka に `v<版>` タグを付けた後、fcitx5-sekka を公開する前に作者が手で `nix flake lock ./fcitx5-sekka` → `check_libsekka_tag.sh` → `build:` コミットを作る手順を定め、「`v0.11.0` には flake が無いので、最初の lock はこの手作業で作る」と書く。M016 の MANIFEST の SC2 文言は「fcitx5-sekka に flake.nix と flake.lock がある」だが、met の根拠は INTENT Corrections C5・C6 経由。
- **Source**: `ls fcitx5-sekka/flake.lock` → 無し、PUBLISHING.md:94-112、`.project/archive/016-release-binaries/MANIFEST.md:14`、`e2e/conftest.py:1359`（E2E は `--override-input libsekka ./libsekka --no-write-lock-file` で lock を要しない）
- **Confidence**: high
- **Why it matters here**: 0.12.0 は flake 付きの初の公開版になる見込みで、flake.lock は公開 libsekka v0.12.0 タグの存在が前提。milestone の中（ship 前）では作れない（タグを打つのは公開作業）。lock を milestone の範囲に入れるか、ship 後の公開手順に残すかで計画が変わる。lock が無いまま公開 fcitx5-sekka の `nix.yml` が走ると Nix が都度 lock を解決する（`check_libsekka_tag.sh` は lock 不在を許す、check_libsekka_tag.sh:28）。

## Finding: M016 の成果（flake・CI・パッケージ）はまだ公開ミラーに出ていない

- **Claim**: `mirror/libsekka` と `mirror/fcitx5-sekka` はともに e186de3（M015 の merge）を指し、`mirror/*..HEAD` には M016 のサブツリーのコミット（libsekka 4本: f7c42c1・176af8b・a4fa5f9・cfbce84、fcitx5-sekka 5本: 5e7ecb0・176af8b・02e126f・a4fa5f9・cfbce84）が未公開で残る。公開リポジトリの master と `v0.11.0` は `pub/*` の先頭（libsekka 842cca7、fcitx5-sekka 4c84138）と一致。
- **Source**: `git log --oneline mirror/libsekka..HEAD -- libsekka`、`git log --oneline mirror/fcitx5-sekka..HEAD -- fcitx5-sekka`、`git ls-remote --tags` / `git ls-remote <remote> master`
- **Confidence**: high
- **Why it matters here**: v0.12.0 の公開は、release.yml・nix.yml が初めて実タグで動く機会。これらの英語メッセージ（`--messages`）の準備と、Cachix のキャッシュ・secret `CACHIX_AUTH_TOKEN` の手作業（PUBLISHING.md:78-87、「GSD Path の milestone の中では行わない」）が前提。release.yml の再実行では版や workflow の誤りは直らない（PUBLISHING.md:132-133）ので、タグを打つ前の確認が重い。

## Finding: 0.11.0 からの製品コードの差分は無く、0.12.0 に入る変更は配布まわりと FetchSkkJisyo の修正だけ

- **Claim**: `libsekka/src/`・`fcitx5-sekka/src/` は 884769e（M015 ship）以降変更なし。M015 ship 以降にサブツリーへ入ったのは flake・packaging・`.github/`・README のインストール節・`fcitx5-sekka/cmake/FetchSkkJisyo.cmake`（02e126f、`SEKKA_BUILD_DICT` の辞書取得の修正）。
- **Source**: `git diff --stat 884769e fb8e39b -- libsekka/src fcitx5-sekka/src`（空）、`git log --format='%h %ad %s' -- libsekka/src fcitx5-sekka/src`（最新 55e8d8d 2026-11-30）
- **Confidence**: high
- **Why it matters here**: metainfo の `<release>` や release-notes、公開コミットの英語メッセージに「何が変わったか」を書くときの事実。libsekka 単体は挙動が 0.11.0 と同じで、SONAME だけが変わる（下流の再リンクが要る）。

## Finding: metainfo の release 行と release-notes.md は版に依存しない／する書き方が混在

- **Claim**: metainfo は版ごとに `<release version=... date=...>` を先頭に足す慣習（0.5.0〜0.11.0 が並ぶ、metainfo.xml.in:17-25）。`*/.github/release-notes.md` は `<version>` のプレースホルダで書かれ版の直書きが無い（タグごとの変更点の節も無い）。
- **Source**: `fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in:17-25`、`libsekka/.github/release-notes.md`、`fcitx5-sekka/.github/release-notes.md`
- **Confidence**: high
- **Why it matters here**: 版上げで metainfo に 0.12.0 の行（日付つき）を足すのが前例。Release 本文に版ごとの変更点を載せたいなら release-notes.md の更新が別途要る（現状は全タグで同じ本文）。

## Finding: tools/tests は dev shell の外では収集エラーになる

- **Claim**: `tools/tests/test_public_workflows.py` が `yaml` を import し、システムの python3 では `ModuleNotFoundError: No module named 'yaml'` で収集エラー。`nix develop --command` 内では 147 passed。
- **Source**: 上記 Checks run の2コマンド
- **Confidence**: high
- **Why it matters here**: 版上げ task の Verify に tools/tests を入れるなら `nix develop --command` 経由で書く必要がある（M015/M016 の Project verify はそうなっている）。

## Apparent intent

- 0.12.0 は「バイナリ配布（flake・Cachix・GitHub Release の deb/rpm）を初めて実際に出す版」になろうとしている — 製品コードの差分が無く、M016 の成果が未公開で、PUBLISHING.md に初回 lock の手作業が明記されていることから（推測）。
- 版上げ milestone は M015 と同じ quick lane・1 task 規模を想定しているように見える — 前例 271a0ef と、触る箇所が設定ファイル中心であることから（推測）。

## Open questions for define

- 0.12.0 の版上げで、libsekka の版も 0.12.0 に上げるか（libsekka は挙動の変更なしだが、`release.yml`・flake を公開するには新しいタグが要り、既存の `v0.11.0` は付け替えられない）。両サブツリーをそろえる前例（M015）に従うか。
- README 日英と `fcitx5-sekka/packaging/nfpm.yaml` の `libsekka.so.0.11` を 0.12 に書き換えるか、版に依存しない書き方に直すか。
- `fcitx5-sekka/flake.lock` の作成（公開 libsekka v0.12.0 タグが前提）を milestone の範囲に入れるか、ship 後の公開手順（PUBLISHING.md の作者の手作業）に残すか。
- 公開（mirror.sh・タグ push・Cachix の準備）は milestone の外で作者が行う前提でよいか。
- metainfo の 0.12.0 の日付をいつにするか（前例は版上げのコミット日）。Release 本文に版ごとの変更点を足すか。

## Blocked areas

- 公開リポジトリの GitHub Actions の実行結果・secret `CACHIX_AUTH_TOKEN` の有無・Cachix キャッシュ `sekka` の存在 — 認証付き API を叩いておらず未確認（unverifiable）。
- cargo・cmake・ctest・E2E・`nix build` は今回走らせていない — 製品コードは M016 ship から不変で、直近の証拠は `.project/archive/016-release-binaries/build/verify-ledger.jsonl`。
- `fcitx5-sekka/bin/check_libsekka_tag.sh` の単独実行は pre-tool ガードが `sh <file>` の形を拒んだため未実施（tools/tests 内の `test_e4_check_passes_on_real_tree` が同じスクリプトを実ツリーで exit 0 と確かめている）。
