---
id: T001
title: Windows 向けのマスター辞書をそろえる（ルート CI の ubuntu のジョブで固定の SKK-JISYO.L から master-dict.db を作って Windows のジョブに渡し、Windows でそれを開くテスト、libsekka の Windows での共有モード FILE_SHARE_READ とそのテスト、固定値の写しの一致の検査、windows-sekka の LICENSE と DICTIONARY）
wave: 1
deps: []
status: done
agent: build_T001
base: 0d7b2f3b56e2fdeca9c7c847ea8dd0465680d59e
worktree: null
task_branch: null
files:
  - libsekka/src/dictionary/immutable_dict.rs
  - windows-sekka/installer/master-dict.sh
  - windows-sekka/LICENSE
  - windows-sekka/DICTIONARY
  - windows-sekka/server/tests/full_dict.rs
  - .github/workflows/ci.yml
  - tools/tests/test_windows_dictionary.py
  - tools/tests/test_public_workflows.py
---

# T001 — Windows 向けのマスター辞書（生成・受け渡し・書き込み防止・告知）

## Context

SYNTHESIS「マスター辞書の生成・同梱・書き込み防止」: 生成は Linux。ルート CI に ubuntu のジョブを置き、libsekka の `sekka-dict-tool`（`libsekka/bin/sekka-dict-tool.rs`、`convert <input> --output <path> [--encoding auto]`）で、固定コミットと SHA256 の SKK-JISYO.L から `master-dict.db` を作り、artifact で Windows のジョブに渡す（約 62MB、生成は数分）。固定値の正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake` の `SEKKA_SKKJISYO_COMMIT`（`14a1df7e…`）・`SEKKA_SKKJISYO_SHA256`（`c791f578…`）で、windows-sekka に写しを置き、一致（手順書 `windows-sekka/docs/manual-check.md` の準備 3 の写しを含む）を `tools/tests/` で縛る（E14。前例は `tools/tests/test_fcitx5_sekka_flake.py::test_dictionary_pin_matches_fetch_skk_jisyo` と `.github/ci/e2e.sh` の `cmake_value`）。libsekka の `ImmutableFileDict::open`（`libsekka/src/dictionary/immutable_dict.rs`）は `File::open` で Windows の既定の共有モード（READ・WRITE・DELETE を許す）のまま開いて `Mmap::map` しているので、`#[cfg(windows)]` のときだけ std の安全な `std::os::windows::fs::OpenOptionsExt::share_mode` で `FILE_SHARE_READ`（0x1）に絞る（E13）。辞書の形式はリトルエンディアン固定で（`dict_format.rs`）、Linux で作った辞書が Windows で読めることを新しい CI のテストで確かめる（E12）。windows-sekka にはまだ `LICENSE` も `DICTIONARY` も無い（INTENT Q3 (a): M027 で置き setup.exe に同梱、README は M028）。

## Approach

- libsekka（E13・N7）: `ImmutableFileDict::open` で、`#[cfg(windows)]` のときだけ `OpenOptions::new().read(true).share_mode(FILE_SHARE_READ)` で開く（定数は std にも windows crate にも依らず `const FILE_SHARE_READ: u32 = 0x1;` を `#[cfg(windows)]` で置いてよい）。`#[cfg(not(windows))]` は今の `File::open` のまま。`NotFound` → `DictError::NotFound`、ほかの I/O エラー → `DictError::IoError` の写し方は変えない。`unsafe` は `Mmap::map` の1か所のまま（憲章 I の唯一の例外）で、その直前の `// SAFETY:` コメントに Windows の前提（共有モードが `FILE_SHARE_READ` だけなので、マップしている間はほかのプロセスが書き込みのために開くことも、置き換え〔rename〕・削除もできない）を英語で書き足す。`unsafe` を足さない、C ABI（`capi.rs`）を変えない、`libsekka/bin/sekka-dict-tool.rs` の `#[cfg(unix)]`（出力の 0444）を残す、`fcitx5-sekka/` に触れない（N7・CHARTER veto 1・2、憲章 I の「libsekka の `#[cfg(windows)]` のコードは安全な std の API に限る」）。
- libsekka のテスト（E13、`immutable_dict.rs` の `#[cfg(test)]` の中の `#[cfg(windows)]` のテスト、名前は `e13_` で始め、3つ以上）: テストの中で小さな辞書を書いて `ImmutableFileDict::open` した後、(a) 同じパスを書き込みのために開く（`OpenOptions::new().write(true)`）と失敗する、(b) `std::fs::rename` で置き換え（別の辞書をその名前へ・その名前を別の名前へ）が失敗する、(c) `std::fs::remove_file` が失敗する、(d) もう1つ `ImmutableFileDict::open`（読み取りの開き）は通り、両方から引ける。落とした後（drop の後）は rename・削除が通る。Linux ではこのテストは走らない（Windows の CI の `libsekka-windows` ジョブが走らせる）。libsekka のほかのテスト（`tests/*.rs`・`capi.rs`・`sekka-dict-tool` のテスト）が開いたままの辞書を書き換えて Windows で落ちたら、この task の files の外なので NEEDS-ORCHESTRATOR で止まる（推し量って直さない）。
- 辞書を作るスクリプト `windows-sekka/installer/master-dict.sh`（bash、`set -euo pipefail`）: `bash windows-sekka/installer/master-dict.sh <sekka-dict-tool のパス> <出力フォルダ>` で `<出力フォルダ>/master-dict.db` を作る。固定値はスクリプトの中の `SKKJISYO_COMMIT="<40桁>"` と `SKKJISYO_SHA256="<64桁>"` の2行だけに書く。`https://raw.githubusercontent.com/skk-dev/dict/$SKKJISYO_COMMIT/SKK-JISYO.L` から取り、`sha256sum` で確かめ、違えば止まる。環境変数 `SEKKA_SKKJISYO` が SHA256 の合う既存のファイルを指していればそれを使う（CI のキャッシュ、`.github/ci/e2e.sh` の `SEKKA_E2E_SKKJISYO` と同じ考え）。変換は `--encoding auto`。スクリプトのコメントは英語（公開サブツリー）。
- `windows-sekka/DICTIONARY`（英語、公開サブツリーの告知）: `fcitx5-sekka/packaging/LICENSE.dictionary` を下敷きにし、インストール先を `C:\Program Files\Sekka\master-dict.db`、生成を CI の `sekka-dict-tool` に、本体のライセンスを同じフォルダの `LICENSE`（GPL-3.0-or-later）に書き換える。`Commit:` と `SHA256:` の行に固定値を書き、`GPL-2.0-or-later` と SKK-JISYO.L の著作権表示をそのまま残す。
- `windows-sekka/LICENSE`: `libsekka/LICENSE`（GPL-3.0 の本文）と1バイトも違わない写し。
- ルート CI（`.github/workflows/ci.yml`）:
  - 新しいジョブ `master-dict`（`name:` は英語、`runs-on: ubuntu-latest`）: checkout、rust 1.100.1、`(cd libsekka && cargo build --release --bin sekka-dict-tool)`、SKK-JISYO.L を SHA256 をキーに `actions/cache` で持つ（任意）、`bash windows-sekka/installer/master-dict.sh libsekka/target/release/sekka-dict-tool <出力>`、`actions/upload-artifact@v4` で artifact `sekka-master-dict`（`master-dict.db` を artifact の根に、`if-no-files-found: error`）。
  - `windows-sekka` ジョブに `needs: master-dict` を足し、`actions/download-artifact@v4` で `sekka-master-dict` を `windows-sekka/target/master-dict/` に取る段を Test の前に置き、Test の後に E12 の段（`cargo test -p sekka-server --test full_dict --locked -- --ignored`、環境変数 `SEKKA_FULL_MASTER_DICT` にその `master-dict.db` の絶対パス）を足す。既存の段（fmt・clippy・x86 のビルド・C ランタイムの import の検査・Test・2つの upload）は変えない。`libsekka`・`fcitx5-sekka`・`e2e`・`nix`・`libsekka-windows`・`windows-sekka-tsf` ジョブは変えない（`windows-sekka-tsf` は T003）。
  - `tools/tests/test_public_workflows.py::test_root_ci_jobs` のジョブ名の集合に `master-dict` を足す（INTENT E15、SYNTHESIS「ビルドの場所と Windows の CI」）。ほかのテストは変えない。
- E12 のテスト `windows-sekka/server/tests/full_dict.rs`（名前は `e12_` で始め、`#[ignore]` を付ける。理由のコメントを付ける）: `SEKKA_FULL_MASTER_DICT` の辞書で `sekka_server::Server::start`（プロセス内、利用者辞書は一時フォルダ）につなぎ、`Kanji` + Ctrl-J の第1候補が `漢字`、`kanJi` + Ctrl-J の候補に `感じ` が入ることを確かめる。環境変数が無いときは skip せず panic で落ちる（`--ignored` で走らせたのに辞書が無いことを黙って通さない）。`windows-sekka/server/tests/common/mod.rs` を使うなら変えずに使う（files に無い）か、このファイルの中だけで書く。`ServerConfig` に項目を足さない（LESSONS 026）。
- `tools/tests/test_windows_dictionary.py`（日本語の docstring、成功基準と edge の id を名指す）: (1) `test_e14_*`: `FetchSkkJisyo.cmake` の commit と SHA256 を読み、`master-dict.sh` の `SKKJISYO_COMMIT`・`SKKJISYO_SHA256`、`DICTIONARY` の `Commit:`・`SHA256:`、手順書 `windows-sekka/docs/manual-check.md` の写し（`COMMIT=`・`skk-dev/dict/` に続く 40 桁と、`SHA256`・`sha256sum` を含む行の 64 桁。どちらも1つ以上あり、すべて正と同じ）が正と一致すること。比べる関数に1文字だけ変えた写しを渡すと不一致を返す否定のケースも置く。(2) CI の形: `master-dict` ジョブが ubuntu で `master-dict.sh` を呼び artifact `sekka-master-dict` を上げる、`windows-sekka` ジョブが `needs: master-dict` で同じ名前を取り、`full_dict` を `--ignored` で `SEKKA_FULL_MASTER_DICT` 付きで走らせる。(3) `windows-sekka/LICENSE` が `libsekka/LICENSE` と同じ、`DICTIONARY` が `GPL-2.0-or-later` と `SKK-JISYO.L` を書く。

## Interface contract


- マスター辞書の artifact（T001 が定義し、T002・T003 が使う）: ルート CI のジョブ `master-dict`（ubuntu-latest）が artifact `sekka-master-dict` を上げ、その根に `master-dict.db` がある。Windows のジョブ（`windows-sekka`・`windows-sekka-tsf`）は `needs: master-dict` と `actions/download-artifact@v4`（`name: sekka-master-dict`）で取り、`windows-sekka/target/master-dict/` の下に `master-dict.db` として置く（`windows-sekka` ジョブの iscc はここから同梱する）。
- 告知のファイル（T001 が定義し、T002 が同梱する）: `windows-sekka/LICENSE`（GPL-3.0 の本文）と `windows-sekka/DICTIONARY`（辞書の告知、英語）は windows-sekka の根に置く。インストーラのスクリプト（T002 の `sekka.iss`）がこの2つを `{app}`（`C:\Program Files\Sekka`）に置き、`LICENSE` をライセンスの画面に出す。
- 辞書の固定値の写し（T001 が定義し、T008 が手順書を書き直すときも守る）: `windows-sekka/docs/manual-check.md` に、`COMMIT=<40桁>` か `skk-dev/dict/<40桁>` の形の SKK-JISYO.L のコミットと、`SHA256` か `sha256sum` を含む行の 64 桁の SHA256 が1つ以上あり、すべて `FetchSkkJisyo.cmake` と同じ。`tools/tests/test_windows_dictionary.py` がこれを縛る。

## Intent coverage

- SC1
- SC7
- SC8

## Acceptance criteria

1. SC7（E13 held-out、ruling「Windows で `ImmutableFileDict::open` は `FILE_SHARE_READ` だけを許す: マップ中の書き込みのための開き・置き換え（rename）・削除は拒まれ、別のプロセス（別の利用者のサーバ）の読み取りの開きは通る。Windows の CI の libsekka のテストで縛る。Linux の動き（`#[cfg(unix)]` の 0444 と fcitx5-sekka の `access(W_OK)`）は変えない」）: `immutable_dict.rs` が `#[cfg(windows)]` で `share_mode` に `FILE_SHARE_READ` を渡して開き、`#[cfg(windows)]` のテスト `e13_*`（3つ以上）が書き込みの開き・rename・削除の失敗と読み取りの開きの成功を確かめる（Windows の CI の `libsekka-windows` ジョブで走る）。`unsafe` は1か所のままで `// SAFETY:` に Windows の前提があり、`capi.rs`・`libsekka/bin/`・`fcitx5-sekka/`・`e2e/` は base ed6ed2c のまま（N7）。
2. SC7（E14 held-out、ruling「SKK-JISYO.L の固定値（commit・SHA256）の正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`。windows-sekka の写しが1文字でも違えば `tools/tests/` の検査が落ちる。手順書の写しも同じ検査に含める」）: `tools/tests/test_windows_dictionary.py` の `test_e14_*` が `master-dict.sh`・`DICTIONARY`・手順書の写しと正の一致を確かめ、1文字違いの写しを不一致とする否定のケースを持ち、緑。
3. SC7（E12）: `windows-sekka/server/tests/full_dict.rs` の `#[ignore]` のテスト `e12_*` が、`SEKKA_FULL_MASTER_DICT` の（CI の ubuntu のジョブが Linux で作った）辞書で `Kanji` + Ctrl-J → 漢字 を確かめ、環境変数が無ければ落ちる。`windows-sekka` ジョブがそれを `--ignored` で走らせる。
4. SC1: `windows-sekka/LICENSE` が `libsekka/LICENSE` と同じ GPL-3.0 の本文で、`windows-sekka/DICTIONARY` が SKK-JISYO.L の派生物としての GPL-2.0-or-later の告知（取得元・commit・SHA256・著作権表示・インストール先）を英語で書く。
5. SC8: ルート CI に `master-dict` ジョブ（ubuntu、`master-dict.sh` で作って artifact `sekka-master-dict` を上げる）があり、`windows-sekka` ジョブが `needs: master-dict` でそれを取る。`test_public_workflows.py` のジョブ名の集合に `master-dict` が入り、tools/tests の既存のテストが緑のまま。

## Verify

```bash
set -e; export LC_ALL=C; B=ed6ed2c1a6d3a88ae0b8926588b98b47ea1404c7; D=libsekka/src/dictionary/immutable_dict.rs ; S=windows-sekka/installer/master-dict.sh ; for f in "$D" "$S" windows-sekka/LICENSE windows-sekka/DICTIONARY windows-sekka/server/tests/full_dict.rs tools/tests/test_windows_dictionary.py ; do test -f "$f" || { echo "missing $f"; exit 1; }; done; grep -qF 'share_mode' "$D"; grep -qF 'FILE_SHARE_READ' "$D"; [ "$(grep -cE 'fn e13_[A-Za-z0-9_]*\(' "$D")" -ge 3 ] || { echo "need at least 3 e13_ tests"; exit 1; }; [ "$(grep -cF 'unsafe {' "$D")" -eq 1 ] || { echo "the unsafe count of immutable_dict.rs changed"; exit 1; }; git diff --quiet "$B" -- fcitx5-sekka e2e libsekka/src/capi.rs libsekka/bin || { echo "N7: fcitx5-sekka/, e2e/, the C ABI or sekka-dict-tool changed"; exit 1; }; cmp -s libsekka/LICENSE windows-sekka/LICENSE || { echo "windows-sekka/LICENSE is not libsekka/LICENSE"; exit 1; }; grep -qF 'GPL-2.0-or-later' windows-sekka/DICTIONARY ; grep -qF 'SKK-JISYO.L' windows-sekka/DICTIONARY ; bash -n "$S"; grep -qE 'SKKJISYO_COMMIT="[0-9a-f]{40}"' "$S"; grep -qE 'SKKJISYO_SHA256="[0-9a-f]{64}"' "$S"; nix develop --command bash -c 'set -euo pipefail; export CARGO_NET_OFFLINE=true; python3 -m pytest -p no:cacheprovider -q tools/tests/test_windows_dictionary.py tools/tests/test_public_workflows.py; C="$(python3 -m pytest -p no:cacheprovider -q --collect-only tools/tests/test_windows_dictionary.py)"; printf "%s\n" "$C" | grep -qF "::test_e14_" || { echo "missing test_e14_"; exit 1; }; (cd libsekka && cargo fmt --check && cargo clippy --offline --all-targets -- -D warnings && cargo clippy --offline --target x86_64-pc-windows-msvc --lib --bins --tests -- -D warnings && cargo test --offline); cd windows-sekka; cargo fmt --all --check; cargo clippy --offline --locked --workspace --all-targets -- -D warnings; cargo clippy --offline --locked --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings; cargo test --offline --locked --workspace; L="$(cargo test --offline --locked -p sekka-server --test full_dict -- --list --ignored 2>/dev/null)"; printf "%s\n" "$L" | grep -qE "(^|::)e12_[A-Za-z0-9_]*: test$" || { echo "missing ignored e12_ test"; exit 1; }; echo ok'
```
<!-- 手元では E13 のテストのコンパイル（x86_64-pc-windows-msvc の clippy --tests）、E14 と CI の定義の検査、E12 のテストの有無、N7 の不変を確かめる。E13・E12 のテストが走る（合否が出る）のは Windows の CI の libsekka-windows・windows-sekka ジョブで、その run のログが証拠。master-dict ジョブの辞書の生成も CI の run が証拠。 -->

Heavy: yes

## Log

- 2026-12-12 — created by planner
- 2026-12-12 — build_T001: 実装。`immutable_dict.rs` に `open_read_only`（`#[cfg(windows)]` は `OpenOptions::new().read(true).share_mode(FILE_SHARE_READ)`、`const FILE_SHARE_READ: u32 = 0x1`、`#[cfg(not(windows))]` は `File::open`）を足し、`// SAFETY:` に Windows の前提を英語で書き足した（`unsafe {` は1か所のまま）。`#[cfg(windows)]` のテスト `e13_*` を4つ（書き込み・追記の開きの失敗、rename の置き換え・移動の失敗、削除の失敗、2つ目の読み取りの開きの成功、drop の後は通る）。`windows-sekka/installer/master-dict.sh`・`LICENSE`（`libsekka/LICENSE` の写し）・`DICTIONARY`・`server/tests/full_dict.rs`（`#[ignore]` の `e12_*`、環境変数が無ければ panic。`common` の `RunningServer` の再輸出が Windows で未使用になるので `mod common;` に理由付きの `#[allow(unused_imports)]`）・`tools/tests/test_windows_dictionary.py`（`test_e14_*` 4つ・`test_ci_*` 2つ・`test_sc1_*` 2つ）を足し、ルート CI に `master-dict` ジョブ（nix の後）と `windows-sekka` ジョブの `needs`・辞書のダウンロード・E12 の段を足し、`test_root_ci_jobs` の集合に `master-dict` を足した。手元で `master-dict.sh` を実際に走らせ（SHA256 一致、36,597,042 バイトの master-dict.db）、その辞書で E12 のテストが Linux で通ること、環境変数なしで落ちることを確かめた。E13 のテストの合否は Windows の CI（libsekka-windows）が出す。
- 2026-12-12 — build_T001: Verify（dispatch_driver.py verify --task-id T001）pass、exit 0（証拠ではない。landing が再実行する）。
- 2026-12-12 — orchestrator Verify (sidecar gsd-path-verify/task-t001-verify): pass, exit 0; output tail:
  ```
       Running tests/appcontainer.rs (target/debug/build/sekka-server/f20897f5e73401d6/out/appcontainer-f20897f5e73401d6)
       Running tests/candidates.rs (target/debug/build/sekka-server/7ff7f74a0022d13c/out/candidates-7ff7f74a0022d13c)
       Running tests/full_dict.rs (target/debug/build/sekka-server/f37c054cc7eee989/out/full_dict-f37c054cc7eee989)
       Running tests/registration.rs (target/debug/build/sekka-server/6478f6d8a12fa54b/out/registration-6478f6d8a12fa54b)
       Running tests/reload.rs (target/debug/build/sekka-server/adcd331bc4d2eaae/out/reload-adcd331bc4d2eaae)
       Running tests/sessions.rs (target/debug/build/sekka-server/cf5da36a372ed6f2/out/sessions-cf5da36a372ed6f2)
       Running tests/settings.rs (target/debug/build/sekka-server/b8274607481fcba8/out/settings-b8274607481fcba8)
       Running unittests src/lib.rs (target/debug/build/sekka-settings/0f83af105a699f4e/out/sekka_settings-0f83af105a699f4e)
       Running unittests src/main.rs (target/debug/build/sekka-settings/b73583b0b9607465/out/sekka_settings-b73583b0b9607465)
       Running tests/keyname.rs (target/debug/build/sekka-settings/778cf21911688687/out/keyname-778cf21911688687)
       Running tests/resource.rs (target/debug/build/sekka-settings/7da6204b91c44b1d/out/resource-7da6204b91c44b1d)
       Running unittests src/main.rs (target/debug/build/sekka-testsupport/087f05a003976196/out/sekka_pipe_probe-087f05a003976196)
       Running unittests src/lib.rs (target/debug/build/sekka-tip/c79870ded0bcba51/out/sekka_tip-c79870ded0bcba51)
       Running tests/client.rs (target/debug/build/sekka-tip/b5225777e7e2aa16/out/client-b5225777e7e2aa16)
       Running unittests src/main.rs (target/debug/build/sekka-tsf-testhost/f6e005476a47be80/out/sekka_tsf_testhost-f6e005476a47be80)
     Doc-tests sekka_config
     Doc-tests sekka_protocol
     Doc-tests sekka_server
     Doc-tests sekka_settings
     Doc-tests sekka_tip
  ```
