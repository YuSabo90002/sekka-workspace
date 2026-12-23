"""tools/mirror.sh の --messages と停止の挙動を確かめる（INTENT SC1、held-out E1・E2・E4・E5）。

すべて tmp_path の一時リポジトリで行う。公開 remote（libsekka-public・windows-sekka-public・ibus-sekka-public）は tmp_path の bare
リポジトリを指すので、本物の公開リポジトリ・origin・このリポジトリの pub/*・mirror/* には
触れない。
"""

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MIRROR = REPO_ROOT / "tools" / "mirror.sh"

AUTHOR_NAME = "Monorepo Author"
AUTHOR_EMAIL = "author@example.com"


class Mono:
    """公開ミラーの状態（pub/<prefix>・mirror/<prefix>・<prefix>-public）を持つ一時モノレポ。"""

    def __init__(self, tmp_path: Path, prefix: str = "libsekka"):
        self.tmp = tmp_path
        self.prefix = prefix
        self.remote = f"{prefix}-public"
        self.path = tmp_path / "mono"
        self.bare = tmp_path / "public.git"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            HOME=str(tmp_path / "home"),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_AUTHOR_NAME="Mirror Operator",
            GIT_AUTHOR_EMAIL="operator@example.com",
            GIT_COMMITTER_NAME="Mirror Committer",
            GIT_COMMITTER_EMAIL="committer@example.com",
        )
        (tmp_path / "home").mkdir()
        self.path.mkdir()
        self._n = 0
        self.git("init", "-q", "-b", "master")
        (self.path / prefix).mkdir()
        (self.path / "e2e").mkdir()
        self.write(f"{prefix}/lib.rs", "// v0\n")
        self.write("e2e/test.py", "# v0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "chore: 最初のコミット")
        # 英語の root commit を公開の起点にする（PUBLISHING.md の初回公開と同じ形）
        root = self.git("commit-tree", f"HEAD:{prefix}", "-m", "Initial commit")
        self.git("branch", f"pub/{prefix}", root)
        self.git("tag", f"mirror/{prefix}", "HEAD")
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "master", str(self.bare)],
            check=True,
            env=self.env,
            capture_output=True,
        )
        self.git("remote", "add", self.remote, str(self.bare))
        self.git("push", "-q", self.remote, f"pub/{prefix}:refs/heads/master")

    def git(self, *args, env=None):
        r = subprocess.run(
            ["git", *args],
            cwd=self.path,
            check=True,
            capture_output=True,
            text=True,
            env=env or self.env,
        )
        return r.stdout.strip()

    def write(self, rel, text):
        p = self.path / rel
        p.write_text(text, encoding="utf-8")

    def commit(self, message, rel=None, date=None):
        """rel（既定は <prefix>/lib.rs）を書き換えてコミットし、完全な SHA を返す。"""
        rel = rel or f"{self.prefix}/lib.rs"
        self._n += 1
        self.write(rel, f"// change {self._n}\n")
        self.git("add", "-A")
        env = dict(self.env)
        # 再生する側の環境（self.env）と違う author で作り、元の author が写ることを確かめる
        env["GIT_AUTHOR_NAME"] = AUTHOR_NAME
        env["GIT_AUTHOR_EMAIL"] = AUTHOR_EMAIL
        if date:
            env["GIT_AUTHOR_DATE"] = date
        subprocess.run(
            ["git", "commit", "-q", "-F", "-"],
            cwd=self.path,
            check=True,
            capture_output=True,
            input=message,
            text=True,
            env=env,
        )
        return self.git("rev-parse", "HEAD")

    def run_mirror(self, *args):
        return subprocess.run(
            ["bash", str(MIRROR), *args],
            cwd=self.path,
            capture_output=True,
            text=True,
            env=self.env,
        )

    def pub(self):
        return self.git("rev-parse", f"pub/{self.prefix}")

    def bare_master(self):
        return subprocess.run(
            ["git", "--git-dir", str(self.bare), "rev-parse", "refs/heads/master"],
            check=True,
            capture_output=True,
            text=True,
            env=self.env,
        ).stdout.strip()

    def pub_log(self, fmt, rev=None):
        return self.git("log", "-1", f"--format={fmt}", rev or f"pub/{self.prefix}")


@pytest.fixture
def mono(tmp_path):
    return Mono(tmp_path)


@pytest.fixture
def msgdir(tmp_path):
    d = tmp_path / "messages"
    d.mkdir()
    return d


def test_メッセージファイルの内容で再生しauthorは元のまま(mono, msgdir):
    date = "2026-11-25T10:20:30+09:00"
    sha = mono.commit("T001: 大文字の救済を足す\n\n本文も日本語。\n", date=date)
    (msgdir / f"{sha}.txt").write_text(
        "feat: rescue a doubled capital\n\nBody in English.\n", encoding="utf-8"
    )
    before = mono.pub()
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub() != before
    assert mono.git("rev-parse", "pub/libsekka~1") == before
    assert mono.pub_log("%B").strip() == "feat: rescue a doubled capital\n\nBody in English."
    assert mono.pub_log("%an") == AUTHOR_NAME
    assert mono.pub_log("%ae") == AUTHOR_EMAIL
    assert mono.pub_log("%aI") == mono.git("log", "-1", "--format=%aI", sha)
    assert mono.pub_log("%aI") == date
    assert mono.git("rev-parse", "pub/libsekka^{tree}") == mono.git("rev-parse", f"{sha}:libsekka")


def test_E1_日本語の件名と本文はファイルが無ければそのまま再生(mono, msgdir):
    msg = "feat: 大文字の救済を足す\n\n本文も日本語。é も通す。\n"
    sha = mono.commit(msg)
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub_log("%B").strip() == msg.strip()
    assert mono.pub_log("%aI") == mono.git("log", "-1", "--format=%aI", sha)


def test_E1_messages無しでも日本語のメッセージをそのまま再生(mono):
    mono.commit("T001: 日本語の件名\n")
    r = mono.run_mirror("libsekka")
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub_log("%s") == "T001: 日本語の件名"


def test_E1_ファイルがあれば日本語の別のメッセージに差し替える(mono, msgdir):
    sha = mono.commit("chore: libsekka・fcitx5-sekka を 0.16.0 にする\n")
    (msgdir / f"{sha}.txt").write_text("chore(libsekka): 0.16.0 にする\n", encoding="utf-8")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub_log("%s") == "chore(libsekka): 0.16.0 にする"


@pytest.mark.parametrize("content", ["", "   \n\t\n"], ids=["空", "空白だけ"])
def test_E2_メッセージファイルが空なら止める(mono, msgdir, content):
    before = mono.pub()
    sha = mono.commit("T001: 日本語の件名\n")
    (msgdir / f"{sha}.txt").write_text(content, encoding="utf-8")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode != 0
    assert sha in r.stderr
    assert mono.pub() == before


def test_E3_途中のコミットで止まるとき1本も再生しない(mono, msgdir):
    before = mono.pub()
    ok = mono.commit("fix: plain ascii message\n")
    bad1 = mono.commit("T001: 日本語その1\n")
    (msgdir / f"{bad1}.txt").write_text("", encoding="utf-8")
    mid = mono.commit("T002: 日本語でファイル無し\n")
    bad2 = mono.commit("T003: 日本語その2\n")
    (msgdir / f"{bad2}.txt").write_text("  \n", encoding="utf-8")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode != 0
    # 該当する SHA をすべて出し、問題の無いコミットは出さない
    assert bad1 in r.stderr
    assert bad2 in r.stderr
    assert ok not in r.stderr
    assert mid not in r.stderr
    assert "replayed" not in r.stdout
    assert mono.pub() == before
    assert mono.git("rev-parse", "mirror/libsekka") == mono.git("rev-parse", "HEAD~4")


def test_E4_ASCIIだけでファイルが無いコミットは元のメッセージで再生(mono, msgdir):
    sha = mono.commit("fix: keep this message\n\nPlain ASCII body.\n")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub_log("%B").strip() == "fix: keep this message\n\nPlain ASCII body."
    assert mono.pub_log("%aI") == mono.git("log", "-1", "--format=%aI", sha)


def test_E4_messages無しでもASCIIなら元のまま再生(mono):
    mono.commit("fix: keep this message\n")
    r = mono.run_mirror("libsekka")
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub_log("%s") == "fix: keep this message"


def test_E5_pushなしで2回続けて実行すると2回目は再生するものなし(mono, msgdir):
    a = mono.commit("T001: 日本語その1\n")
    b = mono.commit("T002: 日本語その2\n")
    (msgdir / f"{a}.txt").write_text("feat: one\n", encoding="utf-8")
    (msgdir / f"{b}.txt").write_text("feat: two\n", encoding="utf-8")
    r1 = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert "2 commit(s) replayed" in r1.stdout
    first = mono.pub()
    r2 = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r2.returncode == 0, r2.stdout + r2.stderr
    assert "nothing new to replay" in r2.stdout
    assert mono.pub() == first
    assert mono.git("log", "--format=%s", "pub/libsekka").splitlines() == [
        "feat: two",
        "feat: one",
        "Initial commit",
    ]


def test_サブツリーに触れないコミットは対象外(mono, msgdir):
    before = mono.pub()
    mono.commit("T001: e2e だけを直す\n", rel="e2e/test.py")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "nothing new to replay" in r.stdout
    assert mono.pub() == before


def test_pushなしではremoteもタグも動かない(mono, msgdir):
    remote_before = mono.bare_master()
    tag_before = mono.git("rev-parse", "mirror/libsekka")
    sha = mono.commit("T001: 日本語\n")
    (msgdir / f"{sha}.txt").write_text("feat: english\n", encoding="utf-8")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir))
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.pub() != remote_before
    assert mono.bare_master() == remote_before
    assert mono.git("rev-parse", "mirror/libsekka") == tag_before


def test_pushありではremoteとタグが進む(mono, msgdir):
    sha = mono.commit("T001: 日本語\n")
    (msgdir / f"{sha}.txt").write_text("feat: english\n", encoding="utf-8")
    # 引数の順は問わない
    r = mono.run_mirror("--push", "--messages", str(msgdir), "libsekka")
    assert r.returncode == 0, r.stdout + r.stderr
    assert mono.bare_master() == mono.pub()
    assert mono.git("rev-parse", "mirror/libsekka") == sha
    subject = subprocess.run(
        ["git", "--git-dir", str(mono.bare), "log", "-1", "--format=%s", "master"],
        check=True,
        capture_output=True,
        text=True,
        env=mono.env,
    ).stdout.strip()
    assert subject == "feat: english"


def test_止まったときはpushもしない(mono, msgdir):
    remote_before = mono.bare_master()
    tag_before = mono.git("rev-parse", "mirror/libsekka")
    sha = mono.commit("T001: 日本語\n")
    (msgdir / f"{sha}.txt").write_text("", encoding="utf-8")
    r = mono.run_mirror("libsekka", "--messages", str(msgdir), "--push")
    assert r.returncode != 0
    assert mono.bare_master() == remote_before
    assert mono.git("rev-parse", "mirror/libsekka") == tag_before


def test_messagesのディレクトリが無ければ止める(mono, tmp_path):
    before = mono.pub()
    mono.commit("fix: ascii\n")
    r = mono.run_mirror("libsekka", "--messages", str(tmp_path / "missing"))
    assert r.returncode != 0
    assert mono.pub() == before


# --- windows-sekka の prefix（M028 SC4・E10） ------------------------------------------------


def test_windows_sekkaはwindows_sekka_publicのmasterにpushしタグを進める(tmp_path, msgdir):
    win = Mono(tmp_path, prefix="windows-sekka")
    remote_before = win.bare_master()
    sha = win.commit("T001: 日本語\n")
    (msgdir / f"{sha}.txt").write_text("feat: english\n", encoding="utf-8")
    r = win.run_mirror("windows-sekka", "--messages", str(msgdir), "--push")
    assert r.returncode == 0, r.stdout + r.stderr
    assert win.bare_master() != remote_before
    assert win.bare_master() == win.pub()
    assert win.git("rev-parse", "pub/windows-sekka~1") == remote_before
    assert win.git("rev-parse", "pub/windows-sekka^{tree}") == win.git(
        "rev-parse", f"{sha}:windows-sekka"
    )
    assert win.git("rev-parse", "mirror/windows-sekka") == sha
    assert win.pub_log("%s") == "feat: english"


# --- ibus-sekka の prefix（M032 SC6・E13） ---------------------------------------------------


def test_E13_ibus_sekkaはibus_sekka_publicのmasterにpushしタグを進める(tmp_path, msgdir):
    ibus = Mono(tmp_path, prefix="ibus-sekka")
    assert ibus.remote == "ibus-sekka-public"
    remote_before = ibus.bare_master()
    sha = ibus.commit("T001: 日本語\n")
    r = ibus.run_mirror("ibus-sekka", "--messages", str(msgdir), "--push")
    assert r.returncode == 0, r.stdout + r.stderr
    assert ibus.bare_master() != remote_before
    assert ibus.bare_master() == ibus.pub()
    assert ibus.git("rev-parse", "pub/ibus-sekka~1") == remote_before
    assert ibus.git("rev-parse", "pub/ibus-sekka^{tree}") == ibus.git("rev-parse", f"{sha}:ibus-sekka")
    assert ibus.git("rev-parse", "mirror/ibus-sekka") == sha
    assert ibus.pub_log("%s") == "T001: 日本語"
