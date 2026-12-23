"""公開 ibus-sekka の CI・Release・Nix の workflow を静的に検査する（M032 の INTENT SC2、E3・E4・E5）。

公開サブツリーの `.github/workflows/` は公開リポジトリでだけ走り、モノレポの中では動かせない。そこで PyYAML で
workflow を読み、トリガー・段・ジョブの順・権限・Release の形を確かめる。`test_public_workflows.py`
（libsekka・fcitx5-sekka）と `test_windows_public_workflows.py` とは別のファイルに置く。
- ci.yml: master・`v*` の push と master への pull_request。ubuntu-latest で `cargo update --workspace` の後に
  sekka の source の確かめ・fmt・clippy・build・test（`--locked`）。
- release.yml: `push.tags: ['v*']` だけ。check-version → packages → install-check → release。
- nix.yml: Cachix `sekka`、PR では push しない、token は `authToken` だけ、タグの検査がビルドの前。
- E3: check-version が最初でほかに依らない。その run を一時の木で実際に走らせ、版の不一致で落ちることを確かめる。
- E4: softprops@v3・`fail_on_unmatched_files: true`・同じタグの `concurrency`・Release のジョブだけ `contents: write`。
- E5: ci と release（`packaging/build-packages.sh` の中）で `cargo update --workspace` が `--locked` より前、
  `.cargo/config.toml`・`[patch]` を参照しない。

YAML 1.1 では `on` キーが真偽値 True に読まれるので、`_on()` で両方を見る。
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
IBUS = REPO_ROOT / "ibus-sekka"
WORKFLOWS = IBUS / ".github" / "workflows"
CI = WORKFLOWS / "ci.yml"
RELEASE = WORKFLOWS / "release.yml"
NIX = WORKFLOWS / "nix.yml"
NOTES = IBUS / ".github" / "release-notes.md"
BUILD_PACKAGES = IBUS / "packaging" / "build-packages.sh"
IMAGES = ["ubuntu:26.04", "fedora:44", "fedora:45"]
TOKEN_RE = re.compile(r"secrets\.CACHIX_AUTH_TOKEN")
AUTH_LINE_RE = re.compile(r"^\s*authToken:\s*\$\{\{\s*secrets\.CACHIX_AUTH_TOKEN\s*\}\}\s*$")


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


def _matrix_images(job: dict) -> list:
    matrix = job["strategy"]["matrix"]
    if "image" in matrix:
        return list(matrix["image"])
    return [entry["image"] for entry in matrix["include"]]


# ---- ci.yml（SC2） ----


def test_ci_triggers():
    """ci.yml は master への push・`v*` のタグの push・master への pull_request で動き、既定は `contents: read`。"""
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


def test_ci_runs_on_ubuntu_with_pinned_toolchain():
    """1つのジョブが ubuntu-latest で toolchain 1.100.1（clippy・rustfmt）を入れ、サブツリーの根から走る。"""
    job = _ci_job()
    assert job["runs-on"] == "ubuntu-latest"
    assert "defaults" not in job
    _, tc = _find_step(job, "dtolnay/rust-toolchain@")
    assert tc["with"]["toolchain"] == "1.100.1"
    for comp in ("clippy", "rustfmt"):
        assert comp in tc["with"]["components"]


CI_COMMANDS = [
    "cargo update --workspace",
    "cargo metadata --locked",
    "cargo fmt --check",
    "cargo clippy --all-targets --locked -- -D warnings",
    "cargo build --release --locked",
    "cargo test --locked",
]


def test_ci_steps_in_order():
    """update → sekka の source の確かめ → fmt → clippy → build → test の順に段がある。"""
    job = _ci_job()
    idx = [_run_index(job, c) for c in CI_COMMANDS]
    assert idx == sorted(idx), idx
    assert len(set(idx)) == len(idx), idx


def test_ci_checks_sekka_source_is_published_tag():
    """`cargo update --workspace` の後に `cargo metadata --locked` で sekka の source が公開タグの git であることを確かめる。"""
    job = _ci_job()
    meta = _run_index(job, "cargo metadata --locked")
    assert "git+https://github.com/YuSabo90002/libsekka?tag=v" in _steps(job)[meta]["run"]


def test_ci_does_not_use_monorepo_paths():
    """ci はモノレポのパス（`ibus-sekka/`・`../libsekka`）を持たない。"""
    text = CI.read_text(encoding="utf-8")
    assert "working-directory" not in text
    assert "ibus-sekka/" not in text
    assert "../libsekka" not in text


# ---- E5: cargo update --workspace が --locked より前、[patch] を参照しない ----


def test_e5_ci_update_before_every_locked_step():
    """ci の `cargo update --workspace` はちょうど1つで、`--locked` の段のどれよりも前にある。"""
    job = _ci_job()
    steps = _steps(job)
    updates = [i for i, s in enumerate(steps) if "cargo update" in _run(s)]
    assert len(updates) == 1
    assert _run(steps[updates[0]]) == "cargo update --workspace"
    locked = [i for i, s in enumerate(steps) if "--locked" in _run(s)]
    assert locked and updates[0] < min(locked)


@pytest.mark.parametrize("path", [CI, RELEASE], ids=lambda p: p.name)
def test_e5_cargo_steps_are_locked(path):
    """`cargo update` は `--workspace` だけ（`-p` は無い）で `generate-lockfile` も無く、cargo の build・clippy・test・metadata は `--locked`。"""
    text = path.read_text(encoding="utf-8")
    assert not re.search(r"cargo update\s+(-p|--package)\b", text)
    assert "generate-lockfile" not in text
    for name, job in _load(path)["jobs"].items():
        for step in _steps(job):
            for line in step.get("run", "").splitlines():
                if "cargo update" in line:
                    assert line.strip() == "cargo update --workspace", f"{name}: {line}"
                if re.search(r"\bcargo (build|clippy|test|metadata)\b", line):
                    assert "--locked" in line, f"{name}: {line}"


def test_e5_release_builds_through_build_packages_with_update_first():
    """release の cargo は `packaging/build-packages.sh` の中だけで、そこでは `cargo update --workspace` が `--locked` のビルドより前。"""
    text = RELEASE.read_text(encoding="utf-8")
    assert not re.search(r"^\s*cargo ", text, re.M)
    script = BUILD_PACKAGES.read_text(encoding="utf-8")
    code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    update = code.index("cargo update --workspace")
    build = code.index("cargo build --release --locked")
    assert update < build
    assert not re.search(r"cargo update\s+(-p|--package)\b", code)


@pytest.mark.parametrize("path", [CI, RELEASE, BUILD_PACKAGES], ids=lambda p: p.name)
def test_e5_no_monorepo_cargo_config_or_patch(path):
    """公開の ci・release（build-packages.sh を含む）はモノレポの `.cargo/config.toml` も `[patch]` も参照しない。"""
    text = path.read_text(encoding="utf-8")
    assert ".cargo/config.toml" not in text
    assert "[patch" not in text


# ---- release.yml（SC2・E3・E4） ----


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
    """check-version → packages → install-check → release の順で、release は packages と install-check を `needs` に持つ。"""
    jobs = _load(RELEASE)["jobs"]
    assert list(jobs) == ["check-version", "packages", "install-check", "release"]
    assert _needs(jobs["packages"]) == ["check-version"]
    assert _needs(jobs["install-check"]) == ["packages"]
    assert sorted(_needs(jobs["release"])) == ["install-check", "packages"]


def test_e3_check_version_gates_every_build():
    """E3: check-version は `needs` を持たず、パッケージ・入れた確かめ・Release のジョブはどれもそれを（直接か間接に）`needs` に持つ。"""
    jobs = _load(RELEASE)["jobs"]
    assert "needs" not in jobs["check-version"]
    for name in ("packages", "install-check", "release"):
        assert "check-version" in _ancestors(jobs, name), name


def _check_version_step() -> dict:
    job = _load(RELEASE)["jobs"]["check-version"]
    step = _steps(job)[_run_index(job, "Cargo.toml")]
    assert re.fullmatch(r"\$\{\{\s*github\.ref_name\s*\}\}", step["env"]["TAG"])
    assert "::error::" in step["run"] and "exit 1" in step["run"]
    assert "data/sekka.xml.in" in step["run"]
    return step


def _tree(tmp_path: Path, component_version: str | None = None) -> Path:
    """ibus-sekka の Cargo.toml と data/sekka.xml.in を写した一時の木（component の版だけ差し替えもできる）。"""
    root = tmp_path / "tree"
    (root / "data").mkdir(parents=True)
    shutil.copy(IBUS / "Cargo.toml", root / "Cargo.toml")
    xml = (IBUS / "data" / "sekka.xml.in").read_text(encoding="utf-8")
    if component_version is not None:
        xml, n = re.subn(r"<version>[^<]*</version>", f"<version>{component_version}</version>", xml)
        assert n == 1
    (root / "data" / "sekka.xml.in").write_text(xml, encoding="utf-8")
    return root


def _cargo_version() -> str:
    toml = (IBUS / "Cargo.toml").read_text(encoding="utf-8")
    section = toml.split("[package]", 1)[1].split("\n[", 1)[0]
    m = re.search(r'^version = "([0-9]+\.[0-9]+\.[0-9]+)"$', section, re.M)
    assert m
    return m.group(1)


def _run_check(root: Path, tag: str) -> subprocess.CompletedProcess:
    step = _check_version_step()
    return subprocess.run(
        ["bash", "-e", "-c", step["run"]],
        cwd=root, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "TAG": tag},
        capture_output=True, text=True, check=False,
    )


def test_e3_check_version_passes_matching_tag(tmp_path):
    """E3: タグ `v<Cargo の版>` で、component の版も同じなら 0 で終わる（今の版は 0.1.0）。"""
    version = _cargo_version()
    result = _run_check(_tree(tmp_path), f"v{version}")
    assert result.returncode == 0, result.stdout + result.stderr


def test_e3_check_version_fails_other_tag(tmp_path):
    """E3: Cargo の版と違うタグ（例: 版 0.1.0 にタグ v0.1.1）では 0 以外で終わり、`::error::` を出す。"""
    version = _cargo_version()
    major, minor, patch = version.split(".")
    other = f"v{major}.{minor}.{int(patch) + 1}"
    result = _run_check(_tree(tmp_path), other)
    assert result.returncode != 0
    assert "::error::" in result.stdout


def test_e3_check_version_fails_component_mismatch(tmp_path):
    """E3: タグと Cargo の版が合っても、component の `<version>` だけが違えば 0 以外で終わる。"""
    version = _cargo_version()
    result = _run_check(_tree(tmp_path, component_version="9.9.9"), f"v{version}")
    assert result.returncode != 0
    assert "::error::" in result.stdout


def test_e3_concrete_example(tmp_path):
    """E3 の例: 版 0.1.0 の木で、タグ v0.1.0 は通り v0.1.1 は落ちる。"""
    root = _tree(tmp_path)
    toml = (root / "Cargo.toml").read_text(encoding="utf-8")
    toml = re.sub(r'(\[package\][^\[]*?^version = )"[^"]*"', r'\1"0.1.0"', toml, count=1, flags=re.M | re.S)
    (root / "Cargo.toml").write_text(toml, encoding="utf-8")
    xml = (root / "data" / "sekka.xml.in").read_text(encoding="utf-8")
    xml = re.sub(r"<version>[^<]*</version>", "<version>0.1.0</version>", xml)
    (root / "data" / "sekka.xml.in").write_text(xml, encoding="utf-8")
    assert _run_check(root, "v0.1.0").returncode == 0
    assert _run_check(root, "v0.1.1").returncode != 0


def test_release_check_version_checks_libsekka_tag():
    """check-version は `sh bin/check_libsekka_tag.sh` も走らせる。"""
    job = _load(RELEASE)["jobs"]["check-version"]
    _run_index(job, "sh bin/check_libsekka_tag.sh")


def test_release_packages_matrix():
    """packages は3つのイメージのコンテナで `bash packaging/build-packages.sh dist` を走らせ、成果物を上げる。"""
    job = _load(RELEASE)["jobs"]["packages"]
    assert _matrix_images(job) == IMAGES
    assert re.fullmatch(r"\$\{\{\s*matrix\.image\s*\}\}", job["container"])
    i_co, _ = _find_step(job, "actions/checkout@")
    i_build = _run_index(job, "bash packaging/build-packages.sh dist")
    i_up, up = _find_step(job, "actions/upload-artifact@")
    assert i_co < i_build < i_up
    assert up["with"]["name"].startswith("packages-")
    assert up["with"]["path"] == "dist/*"
    assert up["with"]["if-no-files-found"] == "error"


def test_release_install_check_in_fresh_container():
    """install-check は同じ3つのイメージの新しいコンテナで成果物を取り、`bash packaging/check-installed.sh` を呼ぶ。"""
    job = _load(RELEASE)["jobs"]["install-check"]
    assert _matrix_images(job) == IMAGES
    assert re.fullmatch(r"\$\{\{\s*matrix\.image\s*\}\}", job["container"])
    packages = {e["image"]: e["package"] for e in job["strategy"]["matrix"]["include"]}
    assert packages == {
        "ubuntu:26.04": "*.ubuntu26.04_amd64.deb",
        "fedora:44": "*.fc44.x86_64.rpm",
        "fedora:45": "*.fc45.x86_64.rpm",
    }
    i_co, _ = _find_step(job, "actions/checkout@")
    i_dl, dl = _find_step(job, "actions/download-artifact@")
    assert dl["with"]["pattern"] == "packages-*"
    assert dl["with"]["path"] == "dist"
    i_check = _run_index(job, "bash packaging/check-installed.sh")
    assert i_co < i_check and i_dl < i_check
    assert (IBUS / "packaging" / "check-installed.sh").is_file()
    # 同じジョブでパッケージを作らない（作ったコンテナとは別の、新しいコンテナで入れる）。
    assert not any("build-packages.sh" in _run(s) for s in _steps(job))


def test_release_attaches_packages_and_sums():
    """Release のジョブは deb・rpm を落として SHA256SUMS を作り、softprops@v3 で添付する。"""
    job = _load(RELEASE)["jobs"]["release"]
    i_co, _ = _find_step(job, "actions/checkout@")
    i_dl, dl = _find_step(job, "actions/download-artifact@")
    assert dl["with"]["pattern"] == "packages-*"
    assert dl["with"]["path"] == "dist"
    assert dl["with"]["merge-multiple"] is True
    i_sums = _run_index(job, "sha256sum")
    assert "sha256sum -- *.deb *.rpm > SHA256SUMS" in _run(_steps(job)[i_sums])
    assert _steps(job)[i_sums]["working-directory"] == "dist"
    i_rel, rel = _find_step(job, "softprops/action-gh-release@v3")
    assert i_co < i_dl < i_sums < i_rel
    w = rel["with"]
    assert w["files"].split() == ["dist/*.deb", "dist/*.rpm", "dist/SHA256SUMS"]
    assert re.fullmatch(r"ibus-sekka \$\{\{\s*github\.ref_name\s*\}\}", w["name"])
    assert w["body_path"] == ".github/release-notes.md"
    assert NOTES.is_file()


def test_e4_rerun_updates_the_same_release():
    """E4: 同じタグの再実行は既存の Release を更新し添付を置き換えるだけ: softprops@v3 が1つ・fail_on_unmatched_files・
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
    for name in ("check-version", "packages", "install-check"):
        assert "concurrency" not in jobs[name]
    text = RELEASE.read_text(encoding="utf-8")
    assert "gh release" not in text


# ---- nix.yml（SC2） ----


def test_nix_triggers():
    """nix.yml は master への push・`v*` のタグの push・pull_request で動き、既定は `contents: read`。"""
    wf = _load(NIX)
    assert wf["name"] == "Nix"
    on = _on(wf)
    assert set(on) == {"push", "pull_request"}
    assert on["push"] == {"branches": ["master"], "tags": ["v*"]}
    assert wf["permissions"] == {"contents": "read"}


def _nix_job() -> dict:
    jobs = _load(NIX)["jobs"]
    assert len(jobs) == 1, list(jobs)
    (job,) = jobs.values()
    return job


def test_nix_cachix_and_order():
    """タグの検査 → install-nix → cachix（`sekka`、PR では skipPush）→ `nix build .#default` → 中身の確かめの順。"""
    job = _nix_job()
    i_tag = _run_index(job, "sh bin/check_libsekka_tag.sh")
    i_nix, _ = _find_step(job, "cachix/install-nix-action@v32")
    i_cachix, cachix = _find_step(job, "cachix/cachix-action@v17")
    i_build = _run_index(job, "nix build .#default")
    assert i_tag < i_nix < i_cachix < i_build
    w = cachix["with"]
    assert w["name"] == "sekka"
    assert re.fullmatch(r"\$\{\{\s*github\.event_name == 'pull_request'\s*\}\}", w["skipPush"])
    assert re.fullmatch(r"\$\{\{\s*secrets\.CACHIX_AUTH_TOKEN\s*\}\}", w["authToken"])
    run = _steps(job)[i_build + 1]["run"]
    for needle in (
        "libexec/ibus-engine-sekka",
        "share/ibus/component/sekka.xml",
        "share/ibus-sekka/icons/ibus-sekka.svg",
        "share/ibus-sekka/master-dict.db",
        "share/doc/ibus-sekka/LICENSE",
        "share/doc/ibus-sekka/DICTIONARY",
        "<exec>",
        "<icon>",
        "= 444",
    ):
        assert needle in run, needle


@pytest.mark.parametrize("path", [CI, RELEASE, NIX], ids=lambda p: p.name)
def test_token_only_in_auth_token(path):
    """`secrets.CACHIX_AUTH_TOKEN` は nix.yml の `authToken:` の行にちょうど1回だけ現れ、env や run には出ない。"""
    lines = path.read_text(encoding="utf-8").splitlines()
    hits = [line for line in lines if TOKEN_RE.search(line)]
    if path == NIX:
        assert len(hits) == 1, hits
        assert AUTH_LINE_RE.match(hits[0]), hits
    else:
        assert hits == [], hits


# ---- release-notes.md ----


def test_release_notes_contents():
    """本文は英語で、添付の4つ・対応する3版・SHA256SUMS の確かめ・README・ライセンスを書く。"""
    text = NOTES.read_text(encoding="utf-8")
    assert text.isascii()
    for needle in (
        "ibus-sekka_<version>-1.ubuntu26.04_amd64.deb",
        "ibus-sekka-<version>-1.fc44.x86_64.rpm",
        "ibus-sekka-<version>-1.fc45.x86_64.rpm",
        "SHA256SUMS",
        "sha256sum -c",
        "Ubuntu 26.04",
        "Fedora 44",
        "Fedora 45",
        "https://github.com/YuSabo90002/ibus-sekka/blob/master/README.en.md",
        "GPL-3.0-or-later",
        "GPL-2.0-or-later",
        "SKK-JISYO.L",
        "https://github.com/skk-dev/dict",
        "/usr/share/doc/ibus-sekka/DICTIONARY",
    ):
        assert needle in text, needle
    # 実デスクトップの入力メソッドの設定を壊す手順を案内しない。
    for banned in ("--replace", "dconf write", "gsettings set"):
        assert banned not in text, banned
