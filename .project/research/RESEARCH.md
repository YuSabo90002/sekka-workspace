# Research Handoff

<!-- Written by the research orchestrator and consumed by decide. -->

Phase: research
Status: complete
Intent: `.project/intent/INTENT.md`

## Dispatch

- `domain` — dispatched → `.project/research/evidence-domain.md` — 各ディストリの fcitx5 の版と、Debian 系・Red Hat 系への配り方の決まり事を調べる
- `stack` — dispatched → `.project/research/evidence-stack.md` — Nix のパッケージの作り方（cargo-c・fcitx5 のアドオン・fixed-output）と、Cachix・Release の workflow の部品を比べる
- `pitfalls` — dispatched → `.project/research/evidence-pitfalls.md` — workflow の再実行・secret・公開の順序の落とし穴と、flake のパッケージを E2E の隔離ハーネスで使うときの罠を調べる
- `similar` — dispatched → `.project/research/evidence-similar.md` — ほかの fcitx5 のアドオン（fcitx5-cskk・fcitx5-skk・mozc など）と Rust の C ライブラリが、flake・deb・rpm・Copr・PPA・OBS でどう配っているかを調べる

## Question assignments

- `[RESEARCH] Debian・Ubuntu・Fedora・RHEL（EPEL）・openSUSE など Debian 系・Red Hat 系の各版で、fcitx5（Fcitx5Core）5.1.13 以降を持つのはどれか（2026-12 時点）。` → `domain`
- `[RESEARCH] Debian 系・Red Hat 系への配り方（GitHub Release に .deb・.rpm を添付、Copr・PPA・OBS のリポジトリ、ディストリを問わない tarball）を、fcitx5 のアドオンの ABI と保守の手間に照らして比べると、どれが実際的か。` → `domain`, `similar`
- `` [RESEARCH] Nix で cargo-c のライブラリ（cdylib・pkg-config・cbindgen のヘッダ）と fcitx5 のアドオンをパッケージにする定石（nixpkgs の rustPlatform・cargo-c、fcitx5 のアドオンの置き方と `fcitx5-with-addons`）と、SKK-JISYO.L の fixed-output の取得。 `` → `stack`, `similar`
- `` [RESEARCH] GitHub Actions で Cachix への push と `v*` タグでの Release の作成を、再実行で重複しない形で書く方法（`cachix/cachix-action`・`cachix/install-nix-action`、Release の作成の action か `gh`）。 `` → `stack`, `pitfalls`
- `` [RESEARCH] flake のパッケージを E2E の隔離ハーネスで使う方法（今の `e2e/conftest.py` は `.sekka-prefix` を前提にしている）。 `` → `pitfalls`
