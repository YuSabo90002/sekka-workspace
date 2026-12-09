"""tools/commitlint.py の判定を確かめる（INTENT SC2、held-out E6）。

CI（.github/workflows/ci.yml の commitlint ジョブ）は同じ tools/commitlint.py を呼ぶので、
ここで確かめる判定がそのまま CI の判定になる。
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "tools" / "commitlint.py"
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"

_spec = importlib.util.spec_from_file_location("commitlint", SCRIPT)
commitlint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(commitlint)


ACCEPTED = [
    # Conventional の11種類（スコープなし・あり）
    "feat: x",
    "fix: x",
    "docs: x",
    "style: x",
    "refactor: x",
    "perf: x",
    "test: x",
    "build: x",
    "ci: x",
    "chore: x",
    "revert: x",
    "feat(libsekka): x",
    "fix(fcitx5-sekka): 日本語の説明",
    # GSD Path の件名
    "plan: build plan approved",
    "ship: M001 — double-caps-and-cleanup",
    "integrate: M002 — merge gsd-path/M002 into master",
    "plan(patch): x",
    "roadmap: program roadmap approved",
    "roadmap(scope): x",
    "attest: T004 — x",
    # T + 数字ちょうど3桁 + ": "
    "T001: 先頭2文字が大文字の入力を救う",
    "T999: x",
    "T000: x",
]

REJECTED = [
    # E6 の境界
    "T12: x",
    "T0001: x",
    "Plan: x",
    "update stuff",
    # その他の規則に合わないもの
    "Ship: x",
    "integrate x",
    "T001 x",
    "T001:x",
    "t001: x",
    "T00a: x",
    "feat:x",
    "feat: ",
    "Feat: x",
    "feature: x",
    "inspect: x",
    "T001(scope): x",
    "Roadmap: x",
    "attest x",
    "Merge pull request #1 from YuSabo90002/gsd-path/M001",
    "",
]


@pytest.mark.parametrize("subject", ACCEPTED)
def test_規則に合う件名は通る(subject):
    assert commitlint.is_valid_subject(subject)


@pytest.mark.parametrize("subject", REJECTED)
def test_規則に合わない件名は弾く(subject):
    assert not commitlint.is_valid_subject(subject)


# 履歴を読むテストが前提にするコミット（M001 の範囲の両端）
M001_RANGE_COMMITS = ("af0ddd7", "4dd6b58")


def _M001の履歴があることを確かめる(repo):
    """repo に M001 の範囲の両端のコミットが無ければ、skip でなく失敗させる（held-out E3）。"""
    missing = [
        c
        for c in M001_RANGE_COMMITS
        if subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{c}^{{commit}}"],
            capture_output=True,
            text=True,
        ).returncode
        != 0
    ]
    if missing:
        pytest.fail(
            f"履歴が足りない（{', '.join(missing)} が無い）。"
            "fetch-depth: 0 で checkout すること（浅い clone では M001 の範囲を読めない）。"
        )


def test_M001の範囲の件名はすべて通る():
    _M001の履歴があることを確かめる(REPO_ROOT)
    out = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "log", "--no-merges", "--format=%s", "af0ddd7..4dd6b58"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    subjects = [s for s in out.splitlines() if s]
    # M001 の着地（T001〜T005）、plan・build・ship の件名がそろっている
    assert len(subjects) >= 14
    assert any(s.startswith("T005: ") for s in subjects)
    assert any(s.startswith("ship: ") for s in subjects)
    bad = [s for s in subjects if not commitlint.is_valid_subject(s)]
    assert bad == []


def test_スクリプトはM001の範囲で0を返す():
    _M001の履歴があることを確かめる(REPO_ROOT)
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "af0ddd7..4dd6b58"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _git_env(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        HOME=str(tmp_path),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_AUTHOR_NAME="tester",
        GIT_AUTHOR_EMAIL="tester@example.com",
        GIT_COMMITTER_NAME="tester",
        GIT_COMMITTER_EMAIL="tester@example.com",
    )
    return env


def test_スクリプトは不合格の件名を出して0以外で終わる(tmp_path, monkeypatch):
    env = _git_env(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_"):
            monkeypatch.delenv(k)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "master")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "chore: base")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "T001: 通る")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "update stuff")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "T12: x")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "ship: M001 — x")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "HEAD~4..HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode != 0
    assert "update stuff" in r.stdout
    assert "T12: x" in r.stdout
    assert "T001: 通る" not in r.stdout
    assert "ship: M001" not in r.stdout


def test_CIのcommitlintジョブはこのスクリプトを呼ぶ():
    text = CI_YML.read_text(encoding="utf-8")
    assert "commitlint:" in text
    assert 'python3 tools/commitlint.py "origin/${GITHUB_BASE_REF}..HEAD"' in text
    # 古いシェルの判定が残っていない（判定は1か所）
    assert "grep -qE" not in text


def test_履歴が足りない浅いcloneではskipせず失敗する(tmp_path, monkeypatch):
    env = _git_env(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_"):
            monkeypatch.delenv(k)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", REPO_ROOT.as_uri(), str(shallow)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    assert _git(shallow, "rev-parse", "--is-shallow-repository") == "true"
    try:
        _M001の履歴があることを確かめる(shallow)
    except pytest.skip.Exception:
        raise AssertionError("履歴が足りないのに skip した（失敗させるべき）")
    except pytest.fail.Exception as e:
        assert "fetch-depth: 0" in str(e)
    else:
        raise AssertionError("履歴が足りないのに失敗しなかった")


def _ジョブの範囲(text, job):
    """ci.yml の jobs の下から、名前で job の範囲（次のジョブの見出しまで）を切り出す。"""
    lines = text.splitlines()
    start = lines.index(f"  {job}:")
    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line.startswith("  ") and not line.startswith("   ") and line.rstrip().endswith(":"):
            end = i
            break
        if line and not line.startswith(" "):
            end = i
            break
    return "\n".join(lines[start:end])


def test_CIのtools_testsジョブはpushとpull_requestで履歴をすべて取り込んで回す():
    text = CI_YML.read_text(encoding="utf-8")
    job = _ジョブの範囲(text, "tools-tests")
    assert "fetch-depth: 0" in job
    assert "python3 -m pytest -p no:cacheprovider tools/tests" in job
    # if: があると push か pull_request の片方でしか走らない（E2）
    assert not any(line.strip().startswith("if:") for line in job.splitlines())
    # 失敗を握りつぶさない
    assert "continue-on-error" not in job
    assert "|| true" not in job
    on = text.split("\njobs:", 1)[0]
    assert "\non:" in on
    assert "\n  push:" in on
    assert "\n  pull_request:" in on
