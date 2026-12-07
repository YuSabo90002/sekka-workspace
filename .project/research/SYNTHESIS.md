# Synthesis

<!-- Quick lane（INTENT.md「Lane: quick」）: research と decide は飛ばした。INTENT.md と
     evidence-codebase.md・DOCS-AUDIT.md と define での読み直しが既に決めていることだけを
     Settled として写す。新しい決定は置かない。 -->

## Settled

- 目標 — 公開の仕組みの作り直しと、M021 を出す 0.13.0 の版上げを1つの milestone で行う（INTENT Summary、裁定「1. (a) 2. (a) 3. (a) 4. (a)」の 1）
- 版の関係 — 利用者は自分の版を持ち、libsekka には `GITHUB_ACTION_BUILD_SEKKA_VERSION`（`fcitx5-sekka/CMakeLists.txt:28`）で依存する。この1行が `bin/sekka_version.sh` を通して flake のタグ・lock・CMake の下限・.deb/.rpm の依存の下限の元になり、`check_libsekka_tag.sh` はこれと flake（と lock）を照らすだけで fcitx5-sekka 自身の版は見ない。確認の仕組みは変えない（INTENT SC6・Scope: out、裁定の 2）
- 今回の版 — libsekka・fcitx5-sekka ともに 0.13.0、依存も 0.13.0（INTENT SC1・SC2、裁定の 3）
- lock — `fcitx5-sekka/flake.lock` は消し、公開の手順 2 と 3 の間に `nix flake lock` と PR で入れ直す（INTENT SC2・SC5、裁定の 4）。lock 無しの `nix build path:<木>/fcitx5-sekka --override-input libsekka path:<木>/libsekka --no-write-lock-file` は plan の前に `f16c486` の書き出しで成功した（nixpkgs は `libsekka/nixpkgs` の follows で libsekka の lock から決まる）。`e2e/conftest.py:1359` の nixpkg の E2E も `--override-input libsekka ./libsekka --no-write-lock-file` を使う
- 上限 — .deb `libsekka (<< 0.14)`・.rpm `libsekka < 0.14`。`GITHUB_ACTION_BUILD_SEKKA_VERSION` から計算し、版の行を増やさない（INTENT SC3、裁定「1. (a) 2. (a)」の 1）
- 版上げのコマンド — `tools/` に置き公開しない（INTENT SC4、同じ裁定の 2）
- 文書の制約 — `README.md`・`README.en.md`（両サブツリー）・`PUBLISHING.md` の `e186de3` の行は同じ順で残す（`tools/tests/test_readme_install.py:243`）。`PUBLISHING.md` の `nix flake lock ./fcitx5-sekka`・`git add fcitx5-sekka/flake.lock`・`git commit` は手順 2 と 3 の間に残す（同 `:250`）。「同じ版」を書いた行（`libsekka/README.md:142`・`fcitx5-sekka/README.md:313`、英語版と release-notes の対応行）は `e186de3` に無いので書き換えてよい
- 検証の安全・言語・project Verify — M021 と同じ。task の Verify は固定の base SHA（`f16c486`）と比べる（INTENT Constraints）

## Decisions

- None

## For the planner

- **Wave-1 blockers**: なし（quick lane、未決なし）
- **Walking skeleton**: 1つの wave に2つの task。T001 が版上げのコマンドとテスト、それで作る libsekka・fcitx5-sekka 0.13.0、lock の削除、.deb/.rpm の上限とテスト。T002 が文書（`PUBLISHING.md`・`CLAUDE.md`・README 日英・release-notes）で、T001 のコマンドの使い方を書くので T001 に依存する。
- **Pitfalls → tasks**: libsekka README の SONAME の行は T001 のコマンドが書き換え、「同じ版」の段落は T002 が書き換える（依存でつないで同じファイルを順に触る）。`test_readme_install.py` の `e186de3` の行を変えない（M021 P001）。task の Verify に HEAD 比較の `git diff --quiet` を使わない（M019）。
