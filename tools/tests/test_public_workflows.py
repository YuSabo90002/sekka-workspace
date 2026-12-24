"""公開2リポジトリの CI（Cachix への push と Release）とルート CI を静的に検査する（INTENT SC4・SC5・SC6・SC8、N1・N8）。

公開サブツリーの `.github/workflows/` はミラーされて公開リポジトリでだけ走り、モノレポの中では
動かせない。そこで PyYAML で workflow を読み、トリガー・権限・Cachix・Release の形を確かめる。
- nix.yml: master・`v*` の push と pull_request、既定 `contents: read`、cachix-action の
  `name: sekka`・`authToken`・PR での `skipPush`、fcitx5-sekka はタグの検査が `nix build` より前。
- release.yml: `push.tags: ['v*']` だけ、タグと版の検査が最初、行列のイメージがちょうど3つ、
  Release のジョブ1つだけが `contents: write`・`concurrency`・`if` を持ち、softprops で添付。
- N1: `secrets.CACHIX_AUTH_TOKEN` は `authToken:` の値としてだけ現れる。
- N8: release-notes.md は対応する3版と対応しない版を理由とともに書く。
- SC8: 公開2つの ci.yml は e186de3 と同じジョブ名・`on`。
- ルート ci.yml: Nix のジョブと tools-tests の pyyaml、e2e-ibus の SKK-JISYO.L のキャッシュ。

YAML 1.1 では `on` キーが真偽値 True に読まれるので、`_on()` で両方を見る。
"""

import re
import subprocess
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SUBTREES = ["libsekka", "fcitx5-sekka"]
BASELINE = "e186de3"
IMAGES = ["ubuntu:26.04", "fedora:44", "fedora:45"]
TOKEN_RE = re.compile(r"secrets\.CACHIX_AUTH_TOKEN")
AUTH_LINE_RE = re.compile(r"^\s*authToken:\s*\$\{\{\s*secrets\.CACHIX_AUTH_TOKEN\s*\}\}\s*$")


def _path(subtree: str, name: str) -> Path:
    return REPO_ROOT / subtree / ".github" / "workflows" / name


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


def _find_step(job: dict, prefix: str) -> tuple[int, dict]:
    for i, step in enumerate(_steps(job)):
        if _uses(step).startswith(prefix):
            return i, step
    raise AssertionError(f"{prefix} のステップが無い")


def _run_index(job: dict, needle: str) -> int:
    for i, step in enumerate(_steps(job)):
        if needle in step.get("run", ""):
            return i
    raise AssertionError(f"{needle!r} を run に持つステップが無い")


# ---- nix.yml（SC4・E6・N1） ----


@pytest.mark.parametrize("subtree", SUBTREES)
def test_nix_triggers(subtree):
    """nix.yml は master への push・`v*` のタグの push・pull_request で動く。"""
    on = _on(_load(_path(subtree, "nix.yml")))
    assert on["push"]["branches"] == ["master"]
    assert on["push"]["tags"] == ["v*"]
    assert "pull_request" in on
    assert set(on) == {"push", "pull_request"}


@pytest.mark.parametrize("subtree", SUBTREES)
def test_nix_permissions_read_only(subtree):
    """nix.yml の既定の権限は `contents: read` だけで、ジョブで広げない。"""
    wf = _load(_path(subtree, "nix.yml"))
    assert wf["permissions"] == {"contents": "read"}
    for job in wf["jobs"].values():
        assert "permissions" not in job


@pytest.mark.parametrize("subtree", SUBTREES)
def test_nix_cachix_push(subtree):
    """install-nix → cachix-action（sekka・authToken・PR で skipPush）→ `nix build .#default` の順。"""
    wf = _load(_path(subtree, "nix.yml"))
    (job,) = wf["jobs"].values()
    assert job["runs-on"] == "ubuntu-latest"
    i_install, _ = _find_step(job, "cachix/install-nix-action@v32")
    i_cachix, cachix = _find_step(job, "cachix/cachix-action@v17")
    i_build = _run_index(job, "nix build .#default")
    assert i_install < i_cachix < i_build
    w = cachix["with"]
    assert w["name"] == "sekka"
    assert re.fullmatch(r"\$\{\{\s*secrets\.CACHIX_AUTH_TOKEN\s*\}\}", w["authToken"])
    assert re.fullmatch(r"\$\{\{\s*github\.event_name\s*==\s*'pull_request'\s*\}\}", w["skipPush"])


def test_libsekka_nix_checks_outputs():
    """libsekka の nix.yml は build の後に SONAME・sekka.pc・sekka-dict-tool を確かめる。"""
    job = next(iter(_load(_path("libsekka", "nix.yml"))["jobs"].values()))
    i_build = _run_index(job, "nix build .#default")
    i_check = _run_index(job, "result/lib/pkgconfig/sekka.pc")
    assert i_build < i_check
    run = _steps(job)[i_check]["run"]
    assert "result/lib/libsekka.so.$soname" in run
    assert "result/bin/sekka-dict-tool" in run


def test_fcitx5_sekka_nix_checks_tag_before_build():
    """fcitx5-sekka の nix.yml は check_libsekka_tag.sh を nix build より前に走らせ（E4）、後で出力を確かめる。"""
    job = next(iter(_load(_path("fcitx5-sekka", "nix.yml"))["jobs"].values()))
    i_tag = _run_index(job, "bin/check_libsekka_tag.sh")
    i_build = _run_index(job, "nix build .#default")
    i_check = _run_index(job, "master-dict.db")
    assert i_tag < i_build < i_check
    run = _steps(job)[i_check]["run"]
    assert "result/lib/fcitx5/sekka.so" in run
    assert "= 444" in run


# ---- N1: token は authToken でだけ参照する ----


def _token_files() -> list[Path]:
    files = [REPO_ROOT / ".github" / "workflows" / "ci.yml"]
    for subtree in SUBTREES:
        files += [_path(subtree, "nix.yml"), _path(subtree, "release.yml")]
    return files


@pytest.mark.parametrize("path", _token_files(), ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_token_only_in_auth_token(path):
    """`secrets.CACHIX_AUTH_TOKEN` は `authToken: ${{ secrets.CACHIX_AUTH_TOKEN }}` の行にだけ現れる。"""
    for line in path.read_text(encoding="utf-8").splitlines():
        if TOKEN_RE.search(line):
            assert AUTH_LINE_RE.match(line), f"authToken 以外で token を参照している: {line!r}"
            assert path.name == "nix.yml", f"{path} は token を参照してはならない"


@pytest.mark.parametrize("path", _token_files(), ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_token_not_in_env_or_run(path):
    """token が `env` や `run` に渡らない（ログに出す経路が無い）。"""
    wf = _load(path)
    assert not TOKEN_RE.search(str(wf.get("env", "")))
    for job in wf["jobs"].values():
        assert not TOKEN_RE.search(str(job.get("env", "")))
        for step in _steps(job):
            assert not TOKEN_RE.search(str(step.get("env", "")))
            assert not TOKEN_RE.search(step.get("run", ""))


# ---- release.yml（SC5・SC6・E7・E8・E9） ----


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_triggers_only_on_v_tags(subtree):
    """release.yml の `on` は `push.tags: ['v*']` だけ（ブランチ・PR・手動起動を持たない）。"""
    on = _on(_load(_path(subtree, "release.yml")))
    assert on == {"push": {"tags": ["v*"]}}


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_permissions(subtree):
    """既定は `contents: read`、`contents: write` は Release のジョブにだけある。"""
    wf = _load(_path(subtree, "release.yml"))
    assert wf["permissions"] == {"contents": "read"}
    writers = [name for name, job in wf["jobs"].items() if "permissions" in job]
    assert writers == ["release"]
    assert wf["jobs"]["release"]["permissions"] == {"contents": "write"}


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_job_order_and_guards(subtree):
    """タグと版の検査 → 行列のパッケージ → Release の順。Release に concurrency と if。"""
    jobs = _load(_path(subtree, "release.yml"))["jobs"]
    assert list(jobs) == ["check-version", "packages", "release"]
    assert "needs" not in jobs["check-version"]
    assert jobs["packages"]["needs"] == "check-version"
    assert jobs["release"]["needs"] == "packages"
    rel = jobs["release"]
    assert rel["if"] == "startsWith(github.ref, 'refs/tags/v')"
    assert rel["concurrency"]["cancel-in-progress"] is False
    assert re.fullmatch(r"release-\$\{\{\s*github\.ref\s*\}\}", rel["concurrency"]["group"])
    for name in ("check-version", "packages"):
        assert "concurrency" not in jobs[name]


def test_release_checks_tag_against_version():
    """最初のジョブがタグを libsekka は Cargo.toml、fcitx5-sekka は CMakeLists.txt の版と比べる。"""
    lib = _load(_path("libsekka", "release.yml"))["jobs"]["check-version"]
    run = _steps(lib)[_run_index(lib, "Cargo.toml")]["run"]
    assert '"v$version"' in run and "exit 1" in run
    fx = _load(_path("fcitx5-sekka", "release.yml"))["jobs"]["check-version"]
    run = _steps(fx)[_run_index(fx, "CMakeLists.txt")]["run"]
    assert "project(fcitx5-sekka VERSION" in run and '"v$version"' in run and "exit 1" in run


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_matrix_images(subtree):
    """行列のイメージはちょうど ubuntu:26.04・fedora:44・fedora:45 で、そのコンテナで T003 のスクリプトを呼ぶ。"""
    job = _load(_path(subtree, "release.yml"))["jobs"]["packages"]
    assert job["strategy"]["matrix"] == {"image": IMAGES}
    assert re.fullmatch(r"\$\{\{\s*matrix\.image\s*\}\}", job["container"])
    expected = (
        "bash packaging/build-packages.sh dist"
        if subtree == "libsekka"
        else "bash packaging/build-packages.sh libsekka-src dist"
    )
    _run_index(job, expected)
    _find_step(job, "actions/upload-artifact@")


def test_fcitx5_sekka_release_builds_libsekka_from_tag():
    """fcitx5-sekka の行列は libsekka を `v$(sekka_version.sh)` のタグからソースで取る。"""
    job = _load(_path("fcitx5-sekka", "release.yml"))["jobs"]["packages"]
    i_ver = _run_index(job, "bin/sekka_version.sh")
    checkouts = [
        (i, s) for i, s in enumerate(_steps(job))
        if _uses(s).startswith("actions/checkout@") and s.get("with", {}).get("repository")
    ]
    assert len(checkouts) == 1
    i_co, co = checkouts[0]
    assert co["with"]["repository"] == "YuSabo90002/libsekka"
    assert re.fullmatch(r"v\$\{\{\s*steps\.sekka\.outputs\.version\s*\}\}", co["with"]["ref"])
    assert co["with"]["path"] == "libsekka-src"
    i_build = _run_index(job, "packaging/build-packages.sh")
    assert i_ver < i_co < i_build


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_attaches_packages_and_sums(subtree):
    """Release のジョブは SHA256SUMS を作り、softprops@v3 に files・fail_on_unmatched_files・body_path を渡す。"""
    job = _load(_path(subtree, "release.yml"))["jobs"]["release"]
    i_dl, dl = _find_step(job, "actions/download-artifact@")
    assert dl["with"]["merge-multiple"] is True
    i_sums = _run_index(job, "sha256sum")
    assert "> SHA256SUMS" in _steps(job)[i_sums]["run"]
    i_rel, rel = _find_step(job, "softprops/action-gh-release@v3")
    assert i_dl < i_sums < i_rel
    w = rel["with"]
    assert w["fail_on_unmatched_files"] is True
    assert w["body_path"] == "release-body.md"
    assert "overwrite_files" not in w or w["overwrite_files"] is True
    files = w["files"].split()
    assert "dist/SHA256SUMS" in files
    assert "dist/*.deb" in files and "dist/*.rpm" in files
    assert (REPO_ROOT / subtree / ".github" / "release-notes.md").is_file()


# ---- release-notes.md（N8・N3） ----


@pytest.mark.parametrize("subtree", SUBTREES)
def test_release_notes_scope(subtree):
    """本文は対応する3版を挙げ、対応しない版を理由とともに書き、x86_64 だけと SHA256SUMS の使い方を書く。"""
    text = (REPO_ROOT / subtree / ".github" / "release-notes.md").read_text(encoding="utf-8")
    for supported in ("Ubuntu 26.04 LTS", "Fedora 44", "Fedora 45"):
        assert supported in text
    unsupported = text.split("## Releases without a package", 1)
    assert len(unsupported) == 2, "対応しない版の節が無い"
    section = unsupported[1]
    for name in ("Debian 13", "Debian 12", "Ubuntu 24.04", "Ubuntu 22.04", "RHEL 8, 9 and 10", "EPEL"):
        assert name in section
    assert "older than 5.1.13" in section
    assert "no fcitx5 packages" in section
    assert "x86_64" in text
    assert "sha256sum -c --ignore-missing SHA256SUMS" in text
    # 対応しない版を対応済みの表に載せない。
    table = unsupported[0]
    for name in ("Debian", "Ubuntu 24.04", "Ubuntu 22.04", "RHEL"):
        assert name not in table


def test_fcitx5_sekka_release_notes_dictionary_license():
    """fcitx5-sekka の本文は辞書の出典（SKK-JISYO.L）と GPL-2.0-or-later を書く（N3）。"""
    text = (REPO_ROOT / "fcitx5-sekka" / ".github" / "release-notes.md").read_text(encoding="utf-8")
    assert "SKK-JISYO.L" in text
    assert "https://github.com/skk-dev/dict" in text
    assert "GPL-2.0-or-later" in text
    assert "LICENSE.dictionary" in text


# ---- SC8: 公開2つの既存の ci.yml ----


@pytest.mark.parametrize("subtree", SUBTREES)
def test_existing_public_ci_unchanged(subtree):
    """公開2つの ci.yml は e186de3 と同じジョブ名・`on` を持つ。"""
    rel = f"{subtree}/.github/workflows/ci.yml"
    base = subprocess.run(
        ["git", "show", f"{BASELINE}:{rel}"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=True,
    ).stdout
    old = yaml.safe_load(base)
    new = _load(REPO_ROOT / rel)
    assert list(new["jobs"]) == list(old["jobs"])
    assert _on(new) == _on(old)


# ---- ルート ci.yml ----


def _root_ci() -> dict:
    return _load(REPO_ROOT / ".github" / "workflows" / "ci.yml")


def test_root_ci_jobs():
    """ルート ci.yml のジョブの一覧。"""
    assert list(_root_ci()["jobs"]) == [
        "libsekka", "fcitx5-sekka", "commitlint", "tools-tests", "e2e", "nix", "nix-ibus",
        "master-dict", "libsekka-windows", "windows-sekka", "windows-sekka-release", "windows-sekka-tsf",
        "ibus-sekka", "e2e-ibus",
    ]


def test_root_ci_tools_tests_installs_pyyaml():
    """tools-tests は pytest と一緒に pyyaml を入れる。"""
    job = _root_ci()["jobs"]["tools-tests"]
    run = _steps(job)[_run_index(job, "pip install")]["run"]
    assert "pyyaml" in run.split()


def test_root_ci_nix_job():
    """nix ジョブは flake を2つ・サブツリーだけのツリーでビルドし、小さな環境で -m nixpkg の E2E を走らせる。
    Cachix へは push しない。"""
    job = _root_ci()["jobs"]["nix"]
    assert job["runs-on"] == "ubuntu-latest"
    assert "container" not in job
    _find_step(job, "cachix/install-nix-action@v32")
    assert not any(_uses(s).startswith("cachix/cachix-action") for s in _steps(job))
    runs = [" ".join(s.get("run", "").split()) for s in _steps(job)]
    joined = "\n".join(runs)
    assert "nix build ./libsekka --no-link" in joined
    assert (
        "nix build ./fcitx5-sekka --override-input libsekka ./libsekka --no-write-lock-file --no-link"
        in joined
    )
    assert "git archive HEAD libsekka fcitx5-sekka" in joined
    assert 'nix build "path:$tree/libsekka"' in joined
    assert 'nix build "path:$tree/fcitx5-sekka" --override-input libsekka "path:$tree/libsekka"' in joined
    assert (
        "nix develop .#e2e-nixpkg --command bash -c 'cd e2e && python3 -m pytest -p no:cacheprovider -m nixpkg'"
        in joined
    )
    # ibus-sekka は nix-ibus ジョブだけが作る。
    assert "ibus-sekka" not in joined


def test_root_ci_nix_ibus_job():
    """nix-ibus ジョブは、サブツリーだけの木と手元の libsekka/ で ibus-sekka の公開 flake と engines に足した NixOS の構成を作る
    （M032 SC4・E9）。Cachix は読むだけで、push の action も secret も使わない。"""
    job = _root_ci()["jobs"]["nix-ibus"]
    assert job["runs-on"] == "ubuntu-latest"
    assert "container" not in job and "needs" not in job
    _, install = _find_step(job, "cachix/install-nix-action@v32")
    conf = install["with"]["extra_nix_config"]
    assert "extra-substituters = https://sekka.cachix.org" in conf
    assert "extra-trusted-public-keys = sekka.cachix.org-1:" in conf
    assert not any(_uses(s).startswith("cachix/cachix-action") for s in _steps(job))
    assert "CACHIX" not in str(job)
    # 行の継ぎ（` \`）を外して1行として読む。
    runs = [" ".join(s.get("run", "").split()).replace(" \\ ", " ") for s in _steps(job)]
    joined = "\n".join(runs)
    assert "git archive HEAD ibus-sekka libsekka" in joined
    assert "sh bin/check_libsekka_tag.sh" in joined
    assert 'nix build "path:$tree/ibus-sekka" --override-input libsekka "path:$tree/libsekka"' in joined
    assert (
        "nix build .#nixosConfigurations.ibus-sekka-engines-check.config.system.build.toplevel"
        ' --override-input ibus-sekka "path:$tree/ibus-sekka"'
        ' --override-input ibus-sekka/libsekka "path:$tree/libsekka" --no-write-lock-file'
        in joined
    )
    assert "nix-store -qR" in joined
    assert (
        "nix eval --raw .#nixosConfigurations.ibus-sekka-manual-check.config.system.build.vm.drvPath"
        ' --override-input ibus-sekka "path:$tree/ibus-sekka"'
        ' --override-input ibus-sekka/libsekka "path:$tree/libsekka" --no-write-lock-file'
        in joined
    )


def test_root_ci_windows_sekka_rejects_dynamic_crt():
    """windows-sekka-release ジョブは release ビルドの後・artifact の upload の前に、sekka_tip.dll と
    sekka-server.exe が動的な C ランタイム（VCRUNTIME*・api-ms-win-crt-*）を import していたら落ちる段を持つ。"""
    job = _root_ci()["jobs"]["windows-sekka-release"]
    steps = _steps(job)
    names = [s.get("name", "") for s in steps]
    release = names.index("Build (release)")
    upload, _ = _find_step(job, "actions/upload-artifact@")
    crt = [i for i, s in enumerate(steps) if "C runtime" in s.get("name", "")]
    assert len(crt) == 1, names
    assert release < crt[0] < upload
    run = steps[crt[0]]["run"]
    for needle in ("VCRUNTIME", "api-ms-win-crt", "sekka_tip.dll", "sekka-server.exe"):
        assert needle in run, needle


def test_root_ci_e2e_runs_in_parallel_and_measures_serially():
    """e2e.sh は計測（serial）以外を pytest-xdist で並列に、計測は並列にせず走らせる。2つを合わせると
    nixpkg 以外の全件になり、片方が落ちてももう片方を走らせて、最後に失敗を返す。"""
    script = (REPO_ROOT / ".github" / "ci" / "e2e.sh").read_text(encoding="utf-8")
    assert "python-pytest-xdist" in script
    runs = re.findall(r"^as_tester python3 -m pytest .*(?:\n .*)*", script, re.M)
    assert len(runs) == 2, runs
    parallel, serial = runs
    assert '-n "$workers"' in parallel and '-m "not nixpkg and not serial"' in parallel
    assert " -n " not in serial and '-m "serial and not nixpkg"' in serial
    assert all(run.endswith("e2e || status=$?") for run in runs), runs
    assert script.rstrip().endswith('exit "$status"')


def test_root_ci_e2e_ibus_caches_skkjisyo_from_the_pin():
    """e2e-ibus ジョブは archlinux:latest で、e2e-ibus.sh の出す pin の SHA256 を key に actions/cache@v4 で
    SKK-JISYO.L を持つ。スクリプトは pin を FetchSkkJisyo.cmake から読み、取得を sha256sum -c で確かめ、
    SEKKA_SKKJISYO_SOURCE を付けて -n auto で走らせる。key と path は e2e ジョブと共有しない。"""
    jobs = _root_ci()["jobs"]
    job = jobs["e2e-ibus"]
    assert job["container"] == "archlinux:latest"
    steps = _steps(job)
    i_key = _run_index(job, "bash .github/ci/e2e-ibus.sh --skkjisyo-sha256")
    key_step = steps[i_key]
    i_cache, cache = _find_step(job, "actions/cache@v4")
    i_run = next(i for i, s in enumerate(steps) if s.get("run", "").strip() == "bash .github/ci/e2e-ibus.sh")
    assert i_key < i_cache < i_run
    assert '>> "$GITHUB_OUTPUT"' in key_step["run"]
    assert f"steps.{key_step['id']}.outputs.sha256" in cache["with"]["key"]

    script_path = REPO_ROOT / ".github" / "ci" / "e2e-ibus.sh"
    script = script_path.read_text(encoding="utf-8")
    assert "fcitx5-sekka/cmake/FetchSkkJisyo.cmake" in script
    assert "sha256sum -c" in script
    assert "SEKKA_SKKJISYO_SOURCE=" in script
    assert "-n auto" in script
    # cache の path は、スクリプトが SKK-JISYO.L を置く既定の場所。
    assert f'SEKKA_E2E_IBUS_SKKJISYO:-{cache["with"]["path"]}' in script

    # スクリプトの出す SHA256 は FetchSkkJisyo.cmake の pin そのもの。
    pin = (REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake").read_text(encoding="utf-8")
    expected = re.search(r'set\(SEKKA_SKKJISYO_SHA256 "([0-9a-f]{64})"', pin).group(1)
    printed = subprocess.run(
        ["bash", str(script_path), "--skkjisyo-sha256"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert printed == expected

    # e2e ジョブとは cache の path と key を共有しない。
    _, e2e_cache = _find_step(jobs["e2e"], "actions/cache@v4")
    assert cache["with"]["path"] != e2e_cache["with"]["path"]
    assert cache["with"]["key"] != e2e_cache["with"]["key"]
