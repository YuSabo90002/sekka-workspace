---
id: T002
title: 公開 windows-sekka の ci・release・release-notes を書き、ミラーの木が公開 libsekka v0.14.0 で単独に通ることを確かめる
wave: 1
deps: [T001]
status: done
agent: build_T002
base: 9b2af9a680c0a842d64ce61c4b22ab6388c5d5da
worktree: null
task_branch: null
files:
  - windows-sekka/.github/workflows/ci.yml
  - windows-sekka/.github/workflows/release.yml
  - windows-sekka/.github/release-notes.md
  - windows-sekka/.gitignore
  - tools/tests/test_windows_public_workflows.py
---

# T002 — 公開 windows-sekka の ci・release・release-notes を書き、ミラーの木が公開 libsekka v0.14.0 で単独に通ることを確かめる

## Context

公開ミラー `windows-sekka` は、モノレポのルートの `.cargo/config.toml` の `[patch]` 無しで、公開 libsekka の `v0.14.0` への git 依存だけでビルドとテストが通らなければならない（SC3）。`windows-sekka/Cargo.lock` は1つのまま（`sekka` の項はモノレポの path で source の行が無い）で、公開側の ci と release は最初に `cargo update --workspace` で `sekka` の項だけを解き直し、その後を `--locked` で走らせる（INTENT Q4 (a)・E7、SYNTHESIS「Cargo.lock」）。release は `v*` タグで、タグと `Cargo.toml` の版の一致 → ubuntu で公開 libsekka の版タグの `sekka-dict-tool` と `windows-sekka/installer/master-dict.sh` で辞書を作る → `windows-latest` で x64・x86 のビルドと Inno Setup 6.5.4 で setup.exe → `softprops/action-gh-release@v3` でインストーラと `SHA256SUMS` を載せる（SYNTHESIS「公開ミラー・版上げ・リリースの広げ方」(5)、「インストーラとマスター辞書」）。公開のサブツリーの `.github/workflows/` はモノレポでは動かないので、形は PyYAML の静的な検査で縛り（`tools/tests/test_public_workflows.py` と同じやり方、Linux の `SUBTREES` とは別のファイル）、実際に解けることはこの task の Verify がミラーの木を `git archive` して Linux で確かめる（wave-1 blocker (1)）。Windows での run は初回公開の後の公開側の CI（T006 の Verify）。この task の dispatch の前に公開 libsekka にタグ `v0.14.0` があり（PLAN の P1）、T001 が5つのタグを `v0.14.0` にしてある。

## Approach

- 形の手本: `libsekka/.github/workflows/release.yml`（check-version・`softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・`concurrency`・既定 `contents: read` と Release のジョブだけ `contents: write`・`body_path: .github/release-notes.md`）と、ルートの `.github/workflows/ci.yml` の `master-dict`・`windows-sekka` ジョブ（toolchain 1.100.1 と `i686-pc-windows-msvc`、debug ビルドの後にテスト、x86 の TIP と IMM32 の診断アプリ、C ランタイムの import の検査、辞書の artifact の受け渡し、Inno Setup の版を `DisplayVersion` で確かめる段〔LESSONS 027〕、`iscc` の `/DAppVersion=`・`/DSourceDir=`・`/DBinDir=`・`/DX86Dir=`・`/DDictDir=` と `windows-sekka/installer/sekka.iss`）。公開リポジトリの根は windows-sekka の中身なので、パスはサブツリーの根から書く（`working-directory: windows-sekka` は無い）。ルートの「Check that [patch] uses the local libsekka」の段は写さない（公開側は代わりに、`cargo update --workspace` の後の `cargo metadata --locked` で `sekka` の source が `git+https://github.com/YuSabo90002/libsekka?tag=v` で始まることを確かめてよい）。
- `ci.yml`: トリガーは `push`（`branches: [master]`、`tags: ["v*"]`）と `pull_request`（`branches: [master]`）。`windows-latest` のジョブで fmt（`cargo fmt --all --check`）・clippy（workspace の all-targets、x86 の TIP の `--lib`、x86 の IMM32 の診断アプリ）・build（x64 の workspace の debug と release〔サーバ・TIP・設定 exe〕、x86 の TIP と診断アプリの release）・C ランタイムの import の検査・test（`cargo test --workspace --locked`）。setup.exe は作らない。
- `release.yml`: `push.tags: ["v*"]` だけ。ジョブの順は `check-version`（ubuntu、タグと `Cargo.toml` の `[workspace.package] version` を比べ、違えば `::error::` を出して 1）→ 辞書（ubuntu、`needs: check-version`。5つの依存の行の形〔T001 の Interface contract〕から libsekka のタグを読み、公開 `YuSabo90002/libsekka` のそのタグの `sekka-dict-tool` を作り〔`cargo install --git … --tag … --bin sekka-dict-tool --locked` か checkout してビルド〕、`bash installer/master-dict.sh <tool> <dir>`（モノレポの `windows-sekka/installer/master-dict.sh`） で `master-dict.db` を作って artifact に上げる。SKK-JISYO.L のキャッシュはルートの `master-dict` ジョブと同じ形でよい）→ Windows（`windows-latest`、`needs` に辞書を含む。x64・x86 のリリースビルド、C ランタイムの検査、Inno Setup 6.5.4、`sekka-<版>-setup.exe` を作って artifact に上げる）→ Release（ubuntu、`if: startsWith(github.ref, 'refs/tags/v')`、`contents: write`、`concurrency: { group: release-${{ github.ref }}, cancel-in-progress: false }`、`sha256sum -- *.exe > SHA256SUMS`、`softprops/action-gh-release@v3` で `files:` が setup.exe と `SHA256SUMS`、`fail_on_unmatched_files: true`、`name: windows-sekka ${{ github.ref_name }}`、`body_path: .github/release-notes.md`）。
- E7（held-out、ruling）: cargo で `--locked` を使うジョブ（ci の Windows のジョブ、release の Windows のジョブ）ではどれも、最初の `--locked` の段より前に `cargo update --workspace` の段がある（ジョブは別の runner なので、ジョブごとに要る）。ほかの依存は lock のまま固定する（`cargo update` を `-p sekka` 無しで打たない、`cargo generate-lockfile` を使わない）。モノレポの `[patch]` と `windows-sekka/Cargo.lock` は変えない。
- E8（held-out、ruling）: `check-version` がどのジョブより前にあり、辞書の生成とビルドのジョブは（直接か間接に）`needs: check-version`。
- E6（held-out、ruling）: 同じタグで再実行しても既存の Release を更新し同じ名前の添付を置き換えるだけ（`softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`・Release のジョブは1つだけ・`concurrency`）。
- N2（judgment）: GPL-3.0-or-later のバイナリと GPL-2.0-or-later の辞書を告知なしで配らない。setup.exe は M027 の `windows-sekka/installer/sekka.iss` のまま `LICENSE` と `DICTIONARY` を含む（`/DSourceDir=` をサブツリーの根に向ける）。release-notes はライセンスと辞書の出どころ（SKK-JISYO.L、GPL-2.0-or-later）を書く。
- `release-notes.md`: 英語（libsekka・fcitx5-sekka の release-notes と同じ）。添付（`sekka-<version>-setup.exe`・`SHA256SUMS`）、対象（Windows 11 x64、32 ビットのアプリは x86 の TIP）、未署名であることと README の該当の節への案内、ライセンス。SmartScreen・Smart App Control・Defender を切る手順は書かない。
- `.gitignore`: `target/`（公開リポジトリでのビルドの出力）。
- `tools/tests/test_windows_public_workflows.py`: PyYAML で読み（`on` が True に化ける件は `test_public_workflows.py` の `_on()` と同じ扱い）、ci のトリガー・段（fmt・clippy 3つ・build・x86・test・C ランタイムの検査）、release のトリガー・ジョブの順・権限・`concurrency`・softprops の `files`・`fail_on_unmatched_files`・`body_path`、Inno Setup の版 6.5.4 と `DisplayVersion` の確かめを縛る。held-out の3つは `test_e6_`・`test_e7_`・`test_e8_` で始まる名前にする。既存の `test_public_workflows.py` と `SUBTREES` は変えない。
- 公開のサブツリーの中のコメント（workflow の `#`）は英語。

## Interface contract

- 5つの依存の行の形: `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }`（`windows-sekka/{config,server,settings,tip,tsf-testhost}/Cargo.toml` に1行ずつ、同じタグ。T001 が書き、T002 の release がこの形から libsekka のタグを読む）。
- リリース（T002 が作り、T003・T004・T006 が書く・確かめる）: タグ `v<版>`（`<版>` は `Cargo.toml` の `[workspace.package] version`）、Release の名前 `windows-sekka v<版>`、添付はちょうど `sekka-<版>-setup.exe` と `SHA256SUMS` の2つ、`SHA256SUMS` は `sha256sum` の出力の形（`<64 桁の16進>  sekka-<版>-setup.exe`）、ページは `https://github.com/YuSabo90002/windows-sekka/releases/tag/v<版>`、公開側の workflow はモノレポの `windows-sekka/.github/workflows/ci.yml`（`name: CI`）と `windows-sekka/.github/workflows/release.yml`（`name: Release`）で、公開リポジトリでは根の `.github/workflows/` の同じ名前。

## Intent coverage

- SC2
- SC3
- SC4

## Acceptance criteria

1. SC3: `windows-sekka/.github/workflows/ci.yml` が `master` への push・`v*` タグの push・`master` への pull_request で動き、`windows-latest` で fmt・clippy（workspace の all-targets、x86 の TIP、x86 の IMM32 の診断アプリ）・build（x64 のサーバ・TIP・設定 exe、x86 の TIP）・C ランタイムの検査・test を `--locked` で走らせる。`tools/tests/test_windows_public_workflows.py` がこれを縛って緑。
2. SC2: `windows-sekka/.github/workflows/release.yml` が `v*` タグだけで動き、公開 libsekka のタグの `sekka-dict-tool` と `windows-sekka/installer/master-dict.sh` で辞書を作り、`windows-latest` で Inno Setup 6.5.4（`DisplayVersion` で確かめる）の setup.exe を作り、Release に `sekka-<版>-setup.exe` と `SHA256SUMS` を載せる。setup.exe は `windows-sekka/installer/sekka.iss` で `LICENSE`・`DICTIONARY` を含む（N2）。E6（held-out、ruling: 同じタグで release の workflow を再実行しても、既存の Release を更新し同じ名前の添付を置き換えるだけで、Release も添付も重複しない。`softprops/action-gh-release@v3`・`fail_on_unmatched_files: true`）を `test_e6_` が縛って緑。
3. E8（held-out、ruling: `v*` のタグの版と `Cargo.toml` の `[workspace.package]` の版が違えば、release はビルドの前に失敗する。タグ `v0.1.0` と版 `0.1.0` は通り、`v0.1.1` と `0.1.0` は落ちる）: `test_e8_` が、`check-version` の段が辞書の生成とビルドの段より前（`needs`）にあることと、比べる版が `[workspace.package] version` であることを縛って緑。
4. SC3・E7（held-out、ruling: 公開側の ci と release は、最初に `cargo update --workspace` で `sekka` の項だけを解き直し、その後の build・clippy・test は `--locked` で走る。ほかの依存は lock のまま固定し、モノレポの `[patch]` と `windows-sekka/Cargo.lock` は変えない）: `test_e7_` が、`--locked` を使う各ジョブで `cargo update --workspace` がその最初の `--locked` の段より前にあり、`cargo update -p sekka` がどのジョブにも無いことを縛って緑（C3）。さらに Verify が `git archive HEAD windows-sekka` で取り出したミラーの木（ルートの `[patch]` 無し）で、`cargo update --workspace` の後の `cargo metadata --locked` の `sekka` の source が `git+https://github.com/YuSabo90002/libsekka?tag=v0.14.0` で始まり、`--locked` の fmt・clippy（Linux、x86_64-pc-windows-msvc、i686-pc-windows-msvc の TIP）・test が通る。モノレポの `windows-sekka/Cargo.lock` と `.cargo/config.toml` は base 79c54f9 から変わらない（T001 が lock を変えた場合はその内容のまま）。
5. SC4: 公開 libsekka にタグ `v0.14.0` があり、そのタグの `src/capi.rs` が `sekka_context_handle_key`・`sekka_context_query_key`・`sekka_keysym_from_windows_key` を含み、公開 libsekka の `release.yml` のタグ `v0.14.0` の run が success（Verify が gh で見る。ミラーの木の Windows のターゲットの clippy が、windows-sekka が呼ぶ残りの C ABI の関数も公開 v0.14.0 にあることを型で縛る）。
6. `windows-sekka/.github/release-notes.md` が英語で添付・対象・未署名・ライセンス（GPL-3.0-or-later、辞書 GPL-2.0-or-later）を書き、警告を全体で切る手順を書かない。`windows-sekka/.gitignore` が `target/` を無視する。既存の `tools/tests/test_public_workflows.py` は変わらず緑。

## Verify

```bash
set -e; export LC_ALL=C; nix develop --command python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_public_workflows.py tools/tests/test_public_workflows.py ; test -n "$(git ls-remote https://github.com/YuSabo90002/libsekka refs/tags/v0.14.0)"; C="$(mktemp)"; gh api 'repos/YuSabo90002/libsekka/contents/src/capi.rs?ref=v0.14.0' --jq .content | base64 -d > "$C"; for f in sekka_context_handle_key sekka_context_query_key sekka_keysym_from_windows_key; do grep -q "fn $f" "$C"; done; test "$(gh run list --repo YuSabo90002/libsekka --workflow release.yml --branch v0.14.0 --limit 1 --json conclusion --jq '.[0].conclusion')" = success; grep -qxF 'target/' windows-sekka/.gitignore; test -s windows-sekka/.github/release-notes.md; T="$(mktemp -d)"; git archive HEAD windows-sekka | tar -x -C "$T"; nix develop --command bash -c "set -e; cd '$T/windows-sekka'; cargo update --workspace; cargo metadata --locked --format-version 1 > '$T/meta.json'; cargo fmt --all --check; cargo clippy --locked --workspace --all-targets -- -D warnings; cargo clippy --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo clippy --locked -p sekka-tip --lib --target i686-pc-windows-msvc -- -D warnings; cargo test --locked --workspace"; python3 -c "import json; s=[p for p in json.load(open('$T/meta.json'))['packages'] if p['name']=='sekka']; assert len(s)==1 and s[0]['source'].startswith('git+https://github.com/YuSabo90002/libsekka?tag=v0.14.0'), s"; git diff --quiet 79c54f981b7b944c39fd604ec3f123fdf7a649ba -- .cargo/config.toml libsekka fcitx5-sekka e2e .github/workflows/ci.yml
```

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T002: ci.yml・release.yml・release-notes.md・.gitignore・tools/tests/test_windows_public_workflows.py を書いた（workflow はいずれも `cargo update -p sekka` を最初の `--locked` の前に置く形）。tools/tests は全 284 件緑（新規 60 件を含む）。Verify の前半（pytest 60 passed・公開 libsekka の v0.14.0 タグ・capi.rs の3関数・release run success・.gitignore・release-notes）は通った。
- 2026-12-12 — build_T002: BLOCKED（計画の欠陥、INTENT Risks「`cargo update -p sekka` が想定と違う解き方をし…」が実際に起きた）。`git archive HEAD windows-sekka` のミラーの木（`[patch]` 無し）で `cargo update -p sekka` が `error: package ID specification \`sekka\` did not match any packages`（exit 101）で落ちる。`windows-sekka/Cargo.lock` の `sekka` の項は source の行の無い path の項で、`[patch]` 無しでは git の依存と別物とみなされ、前の resolve に `sekka` が居ないため。代わりに同じ木で `cargo update --workspace` を打つと、lock の差分は `sekka` の項への `source = "git+https://github.com/YuSabo90002/libsekka?tag=v0.14.0#67d27c49…"` の1行の追加だけで（ほかの依存は lock のまま）、続く `cargo metadata --locked`（sekka の source は `git+https://github.com/YuSabo90002/libsekka?tag=v0.14.0#…`）・`cargo fmt --all --check`・clippy 3つ（Linux・x86_64-pc-windows-msvc・i686 の TIP）・`cargo test --locked --workspace` はすべて通った。直し方（要承認、E7 の裁定の字面と Verify の両方が `cargo update -p sekka` を名指すため coder は変えない）: (1) INTENT E7・task の Approach/AC4・Verify の `cargo update -p sekka` を `cargo update --workspace`（workspace の member だけを更新し、lock に無い `sekka` の git の項を解き足す。ほかの依存は lock のまま）に替え、ci.yml・release.yml・test_e7_ の字面も同じに直す。あるいは (2) `windows-sekka/Cargo.lock` を変えずに済む別の手（例: `cargo update -p sekka` の前に何か）を計画が選ぶ。Verify の該当箇所の具体的な直し: `cargo update -p sekka;` → `cargo update --workspace;`。
- 2026-12-12 — orchestrator: 試行1（ci.yml・release.yml・release-notes.md・.gitignore・test_windows_public_workflows.py）を退避して primary を基に戻し、task を pending に戻した。E7 の `cargo update -p sekka` がミラーの木で通らないので、作者の裁定「1」（`cargo update --workspace` に言い換え）で INTENT の訂正と計画の直しに回す。
- 2026-12-12 — build_T002（試行2）: 試行1の下書きを写し、C3 に合わせて ci.yml・release.yml の Windows のジョブの段を `cargo update --workspace`（名前とコメントも）にし、`test_e7_` を `cargo update --workspace` がちょうど1つ最初の `--locked` の段より前にあること・`cargo update -p sekka`（と `-p`/`--package` 付きの `cargo update`）がどの workflow にも無いことを縛る形に直した（ci の metadata の検査と冒頭の説明も同じ）。Verify を書かれたとおりに実行して exit 0: pytest 60 passed（test_windows_public_workflows.py と test_public_workflows.py）、公開 libsekka の v0.14.0 タグ・capi.rs の3関数・release run success・.gitignore・release-notes、ミラーの木で `cargo update --workspace`（`Adding sekka v0.14.0 (…?tag=v0.14.0#67d27c49)` の1件だけ）→ metadata --locked・fmt・clippy 3つ・`cargo test --locked --workspace` 全緑、sekka の source の確認、base 79c54f9 からの diff なし。tools/tests 全体も 284 passed。モノレポの `windows-sekka/Cargo.lock` は変えていない。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t002-verify): pass, exit 0; output tail:
  ```
       Running tests/candidates.rs (target/debug/build/sekka-server/9ef49eae5434124b/out/candidates-9ef49eae5434124b)
       Running tests/full_dict.rs (target/debug/build/sekka-server/07b869c1653a4b18/out/full_dict-07b869c1653a4b18)
       Running tests/registration.rs (target/debug/build/sekka-server/87a2352d729c08ae/out/registration-87a2352d729c08ae)
       Running tests/reload.rs (target/debug/build/sekka-server/0130612bd119dbf7/out/reload-0130612bd119dbf7)
       Running tests/sessions.rs (target/debug/build/sekka-server/58d786bfe3bbf1d2/out/sessions-58d786bfe3bbf1d2)
       Running tests/settings.rs (target/debug/build/sekka-server/84cd29f5988b40b5/out/settings-84cd29f5988b40b5)
       Running tests/stop.rs (target/debug/build/sekka-server/230c441f4c9cd3bb/out/stop-230c441f4c9cd3bb)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/4f423a531019eff3/out/sekka_settings-4f423a531019eff3)
       Running unittests src/main.rs (target/debug/build/sekka-settings/d701a6ad1979a8ba/out/sekka_settings-d701a6ad1979a8ba)
       Running tests/keyname.rs (target/debug/build/sekka-settings/676153a552692e9d/out/keyname-676153a552692e9d)
       Running tests/resource.rs (target/debug/build/sekka-settings/b34c3cf1158b526f/out/resource-b34c3cf1158b526f)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/52b5527f3b276a03/out/sekka_tip-52b5527f3b276a03)
       Running tests/client.rs (target/debug/build/sekka-tip/49bec9a1102cd5da/out/client-49bec9a1102cd5da)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
