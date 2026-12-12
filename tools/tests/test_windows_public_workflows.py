"""公開 windows-sekka の CI と Release の workflow を静的に検査する（M028 の INTENT SC2・SC3、E6・E7・E8、N2）。

公開サブツリーの `.github/workflows/` は公開リポジトリでだけ走り、モノレポの中では動かせない。そこで PyYAML で
workflow を読み、トリガー・段・ジョブの順・権限・Release の形を確かめる。Linux の `SUBTREES`
（`test_public_workflows.py`）とは別のファイルに置く。
- ci.yml: master・`v*` の push と master への pull_request。`windows-latest` で fmt・clippy 3つ・build
  （x64 の debug と release、x86 の TIP と IMM32 の診断アプリ）・C ランタイムの検査・test。
- release.yml: `push.tags: ['v*']` だけ。check-version → master-dict → windows → release。
  Inno Setup 6.5.4 を `DisplayVersion` で確かめ、`installer/sekka.iss` で setup.exe を作る。
- E6: softprops@v3・`fail_on_unmatched_files: true`・Release のジョブ1つ・`concurrency`。
- E7: `--locked` を使うジョブでは `cargo update --workspace` が最初の `--locked` の段より前にあり、`cargo update -p sekka` は無い（C3）。
- E8: check-version が最初で、辞書とビルドのジョブは（直接か間接に）それを `needs` に持つ。

YAML 1.1 では `on` キーが真偽値 True に読まれるので、`_on()` で両方を見る。
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WINDOWS = REPO_ROOT / "windows-sekka"
CI = WINDOWS / ".github" / "workflows" / "ci.yml"
RELEASE = WINDOWS / ".github" / "workflows" / "release.yml"
NOTES = WINDOWS / ".github" / "release-notes.md"


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _on(wf: dict):
    """YAML 1.1 で True に化けた `on` キーも拾う。"""
    if "on" in wf:
        return wf["on"]
    return wf[True]


def _steps(job: dict) -> list:
    return job.get("steps", [])


def _uses(step: dict) -> str:
    return step.get("uses", "")


def _run(step: dict) -> str:
    return " ".join(step.get("run", "").split())


def _find_step(job: dict, prefix: str) -> tuple[int, dict]:
    for i, step in enumerate(_steps(job)):
        if _uses(step).startswith(prefix):
            return i, step
    raise AssertionError(f"{prefix} のステップが無い")


def _run_index(job: dict, needle: str) -> int:
    for i, step in enumerate(_steps(job)):
        if needle in _run(step):
            return i
    raise AssertionError(f"{needle!r} を run に持つステップが無い")


def _needs(job: dict) -> list:
    needs = job.get("needs", [])
    return [needs] if isinstance(needs, str) else list(needs)


def _ancestors(jobs: dict, name: str) -> set:
    seen = set()
    stack = _needs(jobs[name])
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            stack += _needs(jobs[n])
    return seen


def _workspace_locked_steps(job: dict) -> list:
    """作業木の Cargo.lock を使う `--locked` の段の位置。`cargo install --git` は取り込む側の lock を使うので除く。"""
    return [
        i for i, s in enumerate(_steps(job))
        if "--locked" in _run(s) and "cargo install" not in _run(s)
    ]


# ---- ci.yml（SC3） ----


def test_ci_triggers():
    """ci.yml は master への push・`v*` のタグの push・master への pull_request で動く。"""
    wf = _load(CI)
    assert wf["name"] == "CI"
    assert _on(wf) == {
        "push": {"branches": ["master"], "tags": ["v*"]},
        "pull_request": {"branches": ["master"]},
    }
    assert wf["permissions"] == {"contents": "read"}


def _ci_job() -> dict:
    jobs = _load(CI)["jobs"]
    assert len(jobs) == 1, list(jobs)
    (job,) = jobs.values()
    return job


def test_ci_runs_on_windows_with_x86_target():
    """1つのジョブが windows-latest で、toolchain 1.100.1 と i686 のターゲットを入れる。サブツリーの根から走る。"""
    job = _ci_job()
    assert job["runs-on"] == "windows-latest"
    assert "defaults" not in job
    _, tc = _find_step(job, "dtolnay/rust-toolchain@")
    assert tc["with"]["toolchain"] == "1.100.1"
    assert "i686-pc-windows-msvc" in tc["with"]["targets"]
    for comp in ("clippy", "rustfmt"):
        assert comp in tc["with"]["components"]


CI_COMMANDS = [
    "cargo fmt --all --check",
    "cargo clippy --workspace --all-targets --locked -- -D warnings",
    "cargo clippy -p sekka-tip --lib --locked --target i686-pc-windows-msvc -- -D warnings",
    "cargo clippy -p sekka-imm-probe --bins --tests --locked --target i686-pc-windows-msvc -- -D warnings",
    "cargo build --workspace --locked",
    "cargo build --workspace --release --locked",
    "cargo build -p sekka-tip --release --locked --target i686-pc-windows-msvc",
    "cargo build -p sekka-imm-probe --release --locked --target i686-pc-windows-msvc",
    "cargo test --workspace --locked",
]


def test_ci_steps_in_order():
    """fmt → clippy 3つ → debug・release・x86 のビルド → C ランタイムの検査 → test の順に段がある。"""
    job = _ci_job()
    idx = [_run_index(job, c) for c in CI_COMMANDS]
    crt = _run_index(job, "api-ms-win-crt-")
    # debug のビルドがテストより前（テストが target/debug の exe を起動する）。
    assert idx == sorted(idx), idx
    assert idx[-2] < crt < idx[-1]
    run = _run(_steps(job)[crt])
    for needle in (
        "VCRUNTIME",
        "target/release/sekka_tip.dll",
        "target/release/sekka-server.exe",
        "target/release/sekka-settings.exe",
        "target/i686-pc-windows-msvc/release/sekka_tip.dll",
        "target/i686-pc-windows-msvc/release/sekka-imm-probe.exe",
    ):
        assert needle in run, needle


def test_ci_does_not_build_installer_or_use_monorepo_paths():
    """ci は setup.exe を作らず、モノレポのパス（`windows-sekka/`・`../libsekka`）と [patch] の検査を持たない。"""
    text = CI.read_text(encoding="utf-8")
    assert "iscc" not in text.lower() and "innosetup" not in text.lower()
    assert "working-directory" not in text
    assert "windows-sekka/" not in text
    assert "../libsekka" not in text


def test_ci_checks_sekka_source_is_published_tag():
    """`cargo update --workspace` の後に `cargo metadata --locked` で sekka の source が公開タグの git であることを確かめる。"""
    job = _ci_job()
    upd = _run_index(job, "cargo update --workspace")
    meta = _run_index(job, "cargo metadata --locked")
    assert upd < meta
    assert "git+https://github.com/YuSabo90002/libsekka?tag=v" in _steps(job)[meta]["run"]


# ---- E7: cargo update --workspace が --locked より前 ----


def _locked_jobs() -> list:
    out = []
    for path in (CI, RELEASE):
        for name, job in _load(path)["jobs"].items():
            if _workspace_locked_steps(job):
                out.append((f"{path.name}:{name}", job))
    return out


def test_e7_locked_jobs_are_the_windows_jobs():
    """作業木の lock で `--locked` を使うのは ci と release の Windows のジョブ。"""
    assert sorted(n for n, _ in _locked_jobs()) == ["ci.yml:windows", "release.yml:windows"]


@pytest.mark.parametrize("name,job", _locked_jobs(), ids=lambda v: v if isinstance(v, str) else "")
def test_e7_update_sekka_before_first_locked(name, job):
    """各ジョブで `cargo update --workspace` の段が、最初の `--locked` の段より前にちょうど1つある（C3）。"""
    steps = _steps(job)
    updates = [i for i, s in enumerate(steps) if "cargo update" in _run(s)]
    assert len(updates) == 1, name
    assert _run(steps[updates[0]]) == "cargo update --workspace", name
    assert updates[0] < min(_workspace_locked_steps(job)), name


@pytest.mark.parametrize("path", [CI, RELEASE], ids=lambda p: p.name)
def test_e7_no_other_lock_rewrite(path):
    """`cargo update` は `--workspace` だけ（`-p sekka` は無い、C3）で `cargo generate-lockfile` も無く、cargo の段はすべて `--locked` か fmt か update。"""
    text = path.read_text(encoding="utf-8")
    assert "cargo update -p sekka" not in text
    assert not re.search(r"cargo update\s+(-p|--package)\b", text)
    assert "generate-lockfile" not in text
    for name, job in _load(path)["jobs"].items():
        for step in _steps(job):
            for line in step.get("run", "").splitlines():
                if "cargo update" in line:
                    assert line.strip() == "cargo update --workspace", f"{name}: {line}"
                if re.search(r"\bcargo (build|clippy|test|metadata|install)\b", line):
                    assert "--locked" in line, f"{name}: {line}"


# ---- release.yml（SC2・E6・E8） ----


def test_release_triggers_only_on_v_tags():
    """release.yml の `on` は `push.tags: ['v*']` だけ。"""
    wf = _load(RELEASE)
    assert wf["name"] == "Release"
    assert _on(wf) == {"push": {"tags": ["v*"]}}


def test_release_permissions():
    """既定は `contents: read`、`contents: write` は Release のジョブにだけある。"""
    wf = _load(RELEASE)
    assert wf["permissions"] == {"contents": "read"}
    writers = [name for name, job in wf["jobs"].items() if "permissions" in job]
    assert writers == ["release"]
    assert wf["jobs"]["release"]["permissions"] == {"contents": "write"}


def test_release_job_order():
    """check-version → master-dict → windows → release の順で、ubuntu・ubuntu・windows・ubuntu。"""
    jobs = _load(RELEASE)["jobs"]
    assert list(jobs) == ["check-version", "master-dict", "windows", "release"]
    assert [jobs[n]["runs-on"] for n in jobs] == [
        "ubuntu-latest", "ubuntu-latest", "windows-latest", "ubuntu-latest",
    ]
    assert "master-dict" in _needs(jobs["windows"])
    assert _needs(jobs["release"]) == ["windows"]


def test_e8_check_version_gates_every_build():
    """check-version は `needs` を持たず、辞書・ビルド・Release のジョブはどれも直接か間接にそれを `needs` に持つ。"""
    jobs = _load(RELEASE)["jobs"]
    assert "needs" not in jobs["check-version"]
    assert _needs(jobs["master-dict"]) == ["check-version"]
    for name in ("master-dict", "windows", "release"):
        assert "check-version" in _ancestors(jobs, name), name


def test_e8_check_version_compares_workspace_package_version():
    """タグを `Cargo.toml` の `[workspace.package]` の version と比べ、違えば `::error::` を出して 1 で終わる。"""
    job = _load(RELEASE)["jobs"]["check-version"]
    i = _run_index(job, "Cargo.toml")
    step = _steps(job)[i]
    run = step["run"]
    assert r"^\[workspace\.package\]" in run
    assert '"v$version"' in run
    assert "::error::" in run and "exit 1" in run
    assert re.fullmatch(r"\$\{\{\s*github\.ref_name\s*\}\}", step["env"]["TAG"])
    # sed の式が [workspace.package] の version を拾い、タグとの一致を判定できること。
    toml = (WINDOWS / "Cargo.toml").read_text(encoding="utf-8")
    section = toml.split("[workspace.package]", 1)[1].split("\n[", 1)[0]
    assert re.search(r'^version = "[0-9]+\.[0-9]+\.[0-9]+"$', section, re.M)


def test_release_dictionary_from_published_libsekka_tag():
    """辞書は5つの依存の行から読んだタグの公開 libsekka の sekka-dict-tool と installer/master-dict.sh で作る。"""
    job = _load(RELEASE)["jobs"]["master-dict"]
    i_tag = _run_index(job, "tag = ")
    run = _steps(job)[i_tag]["run"]
    for crate in ("config", "server", "settings", "tip", "tsf-testhost"):
        assert f"{crate}/Cargo.toml" in run, crate
    assert "https://github.com/YuSabo90002/libsekka" in run
    i_tool = _run_index(job, "--bin sekka-dict-tool")
    tool = _run(_steps(job)[i_tool])
    assert "cargo install --git https://github.com/YuSabo90002/libsekka" in tool
    assert re.search(r"--tag \"\$\{\{\s*steps\.libsekka\.outputs\.tag\s*\}\}\"", tool)
    i_dict = _run_index(job, "bash installer/master-dict.sh")
    i_up, up = _find_step(job, "actions/upload-artifact@")
    assert i_tag < i_tool < i_dict < i_up
    assert up["with"]["name"] == "sekka-master-dict"


def test_release_windows_builds_installer_with_inno_setup():
    """Windows のジョブは x64・x86 のリリースビルド、C ランタイムの検査、Inno Setup 6.5.4 の `DisplayVersion` の確かめ、
    `installer/sekka.iss` での setup.exe（`/DSourceDir` は根で LICENSE・DICTIONARY を含む）を作って上げる。"""
    job = _load(RELEASE)["jobs"]["windows"]
    assert job["env"]["INNO_SETUP_VERSION"] == "6.5.4"
    i_x64 = _run_index(job, "cargo build --workspace --release --locked")
    i_x86 = _run_index(job, "cargo build -p sekka-tip --release --locked --target i686-pc-windows-msvc")
    i_crt = _run_index(job, "api-ms-win-crt-")
    i_dl, dl = _find_step(job, "actions/download-artifact@")
    assert dl["with"]["name"] == "sekka-master-dict"
    i_inno = _run_index(job, "choco install innosetup --version=$env:INNO_SETUP_VERSION")
    inno = _steps(job)[i_inno]["run"]
    assert "DisplayVersion" in inno and "throw" in inno
    i_iscc = _run_index(job, "installer\\sekka.iss")
    iscc = _run(_steps(job)[i_iscc])
    for flag in ("/DAppVersion=", "/DSourceDir=$root", "/DBinDir=", "/DX86Dir=", "/DDictDir="):
        assert flag in iscc, flag
    assert "sekka-$version-setup.exe" in iscc
    i_up, up = _find_step(job, "actions/upload-artifact@")
    assert up["with"]["path"] == "target/installer/sekka-*-setup.exe"
    assert i_x64 < i_x86 < i_crt < i_iscc < i_up
    assert i_dl < i_iscc and i_inno < i_iscc
    # N2: sekka.iss が LICENSE と DICTIONARY を SourceDir から入れる（M027 のまま）。
    iss = (WINDOWS / "installer" / "sekka.iss").read_text(encoding="utf-8-sig")
    assert 'Source: "{#SourceDir}\\LICENSE"' in iss
    assert 'Source: "{#SourceDir}\\DICTIONARY"' in iss
    assert (WINDOWS / "LICENSE").is_file() and (WINDOWS / "DICTIONARY").is_file()


def test_release_attaches_setup_and_sums():
    """Release のジョブは setup.exe を落として SHA256SUMS を作り、softprops@v3 で2つを添付する。"""
    job = _load(RELEASE)["jobs"]["release"]
    i_co, _ = _find_step(job, "actions/checkout@")
    i_dl, dl = _find_step(job, "actions/download-artifact@")
    assert dl["with"]["name"] == "windows-sekka-setup"
    assert dl["with"]["path"] == "dist"
    i_sums = _run_index(job, "sha256sum")
    assert "sha256sum -- *.exe > SHA256SUMS" in _run(_steps(job)[i_sums])
    i_rel, rel = _find_step(job, "softprops/action-gh-release@v3")
    assert i_co < i_dl < i_sums < i_rel
    w = rel["with"]
    assert w["files"].split() == ["dist/sekka-*-setup.exe", "dist/SHA256SUMS"]
    assert re.fullmatch(r"windows-sekka \$\{\{\s*github\.ref_name\s*\}\}", w["name"])
    assert w["body_path"] == ".github/release-notes.md"
    assert NOTES.is_file()


def test_e6_rerun_updates_the_same_release():
    """同じタグの再実行は既存の Release を更新し添付を置き換えるだけ: softprops@v3 が1つ・fail_on_unmatched_files・
    上書きを切らない・Release のジョブは1つで `if` と `concurrency`（cancel-in-progress: false）を持つ。"""
    jobs = _load(RELEASE)["jobs"]
    users = [
        (name, s) for name, job in jobs.items() for s in _steps(job)
        if _uses(s).startswith("softprops/action-gh-release")
    ]
    assert [(n, _uses(s)) for n, s in users] == [("release", "softprops/action-gh-release@v3")]
    w = users[0][1]["with"]
    assert w["fail_on_unmatched_files"] is True
    assert "overwrite_files" not in w or w["overwrite_files"] is True
    rel = jobs["release"]
    assert rel["if"] == "startsWith(github.ref, 'refs/tags/v')"
    assert rel["concurrency"]["cancel-in-progress"] is False
    assert re.fullmatch(r"release-\$\{\{\s*github\.ref\s*\}\}", rel["concurrency"]["group"])
    for name in ("check-version", "master-dict", "windows"):
        assert "concurrency" not in jobs[name]
    # gh release create など別の経路で Release を作らない。
    text = RELEASE.read_text(encoding="utf-8")
    assert "gh release" not in text


# ---- release-notes.md・.gitignore（N2） ----


def test_release_notes_contents():
    """本文は英語で、添付・対象・未署名・ライセンス（GPL-3.0-or-later、辞書 GPL-2.0-or-later）を書き、警告を全体で切る手順を書かない。"""
    text = NOTES.read_text(encoding="utf-8")
    assert text.isascii()
    for needle in (
        "sekka-<version>-setup.exe", "SHA256SUMS", "Windows 11", "x64", "x86", "32-bit",
        "not code-signed", "docs/install.en.md#unsigned-binaries-and-warnings", "GPL-3.0-or-later", "GPL-2.0-or-later", "SKK-JISYO.L",
        "https://github.com/skk-dev/dict", "LICENSE", "DICTIONARY", "Get-FileHash",
    ):
        assert needle in text, needle
    for banned in ("Set-MpPreference", "DisableRealtimeMonitoring", "Add-MpPreference", "turn off", "disable"):
        assert banned.lower() not in text.lower(), banned


def test_gitignore_target():
    """公開リポジトリのビルドの出力 `target/` を無視する。"""
    lines = (WINDOWS / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "target/" in lines
