"""Windows 版のマスター辞書の固定値・CI の受け渡し・告知を静的に検査する（M027 の INTENT SC1・SC7・SC8、E12・E14）。

- E14（held-out）: SKK-JISYO.L の固定値（commit・SHA256）の正は `fcitx5-sekka/cmake/FetchSkkJisyo.cmake`。
  windows-sekka の写し（`installer/master-dict.sh` の `SKKJISYO_COMMIT`・`SKKJISYO_SHA256`、
  `DICTIONARY` の `Commit:`・`SHA256:`、手順書 `docs/manual-check.md` の写し）が1文字でも違えば落ちる。
- SC7・SC8（E12）: ルート CI の `master-dict` ジョブ（ubuntu）が `master-dict.sh` で辞書を作って
  artifact `sekka-master-dict` を上げ、`windows-sekka` ジョブが `needs: master-dict` でそれを取り、
  `full_dict` の E12 のテストを `--ignored` で `SEKKA_FULL_MASTER_DICT` 付きで走らせる。
- SC1: `windows-sekka/LICENSE` は `libsekka/LICENSE` と同じ GPL-3.0 の本文で、`DICTIONARY` は
  SKK-JISYO.L の派生物としての GPL-2.0-or-later の告知を書く。
"""

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
FETCH_SKK_JISYO = REPO_ROOT / "fcitx5-sekka" / "cmake" / "FetchSkkJisyo.cmake"
MASTER_DICT_SH = REPO_ROOT / "windows-sekka" / "installer" / "master-dict.sh"
DICTIONARY = REPO_ROOT / "windows-sekka" / "DICTIONARY"
WINDOWS_LICENSE = REPO_ROOT / "windows-sekka" / "LICENSE"
LIBSEKKA_LICENSE = REPO_ROOT / "libsekka" / "LICENSE"
MANUAL_CHECK = REPO_ROOT / "windows-sekka" / "docs" / "manual-check.md"
ROOT_CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"


def _canonical_pins() -> tuple[str, str]:
    """FetchSkkJisyo.cmake の commit と SHA256（正）。"""
    cmake = FETCH_SKK_JISYO.read_text(encoding="utf-8")
    commit = re.search(r'set\(SEKKA_SKKJISYO_COMMIT "([0-9a-f]{40})"', cmake)
    sha256 = re.search(r'set\(SEKKA_SKKJISYO_SHA256 "([0-9a-f]{64})"', cmake)
    assert commit and sha256, "FetchSkkJisyo.cmake に固定値が無い"
    return commit.group(1), sha256.group(1)


def script_pins(text: str) -> tuple[list[str], list[str]]:
    """master-dict.sh の `SKKJISYO_COMMIT="…"`・`SKKJISYO_SHA256="…"` の値（すべて）。"""
    commits = re.findall(r'^SKKJISYO_COMMIT="([^"]*)"\s*$', text, re.MULTILINE)
    hashes = re.findall(r'^SKKJISYO_SHA256="([^"]*)"\s*$', text, re.MULTILINE)
    return commits, hashes


def dictionary_pins(text: str) -> tuple[list[str], list[str]]:
    """DICTIONARY の `Commit:`・`SHA256:` の行の値（すべて）。"""
    commits = re.findall(r"^\s*Commit:\s*(\S+)\s*$", text, re.MULTILINE)
    hashes = re.findall(r"^\s*SHA256:\s*(\S+)\s*$", text, re.MULTILINE)
    return commits, hashes


def manual_check_pins(text: str) -> tuple[list[str], list[str]]:
    """手順書の写し: `COMMIT=` か `skk-dev/dict/` に続く 40 桁と、`SHA256`・`sha256sum` を含む行の 64 桁。"""
    commits = re.findall(r"(?:COMMIT=|skk-dev/dict/)([0-9a-f]{40})(?![0-9a-f])", text)
    hashes = []
    for line in text.splitlines():
        if "SHA256" in line or "sha256sum" in line:
            hashes += re.findall(r"(?<![0-9a-f])([0-9a-f]{64})(?![0-9a-f])", line)
    return commits, hashes


def pins_mismatch(
    found: tuple[list[str], list[str]], canonical: tuple[str, str]
) -> list[str]:
    """写し（commit の列・SHA256 の列）と正の食い違いを返す。空なら一致（どちらも1つ以上あり、すべて正と同じ）。"""
    commits, hashes = found
    commit, sha256 = canonical
    problems = []
    if not commits:
        problems.append("commit の写しが無い")
    if not hashes:
        problems.append("SHA256 の写しが無い")
    problems += [f"commit {c} が正の {commit} と違う" for c in commits if c != commit]
    problems += [f"SHA256 {h} が正の {sha256} と違う" for h in hashes if h != sha256]
    return problems


def _one_char_off(value: str) -> str:
    """最後の1文字だけを変えた写し。"""
    last = "0" if value[-1] != "0" else "1"
    return value[:-1] + last


# ---- E14: 固定値の写しと正の一致 ----


def test_e14_master_dict_script_matches_fetch_skk_jisyo():
    """E14: master-dict.sh の SKKJISYO_COMMIT・SKKJISYO_SHA256 が FetchSkkJisyo.cmake と同じで、それぞれ1行だけ。"""
    found = script_pins(MASTER_DICT_SH.read_text(encoding="utf-8"))
    assert len(found[0]) == 1 and len(found[1]) == 1, found
    assert pins_mismatch(found, _canonical_pins()) == []


def test_e14_dictionary_notice_matches_fetch_skk_jisyo():
    """E14: DICTIONARY の Commit:・SHA256: の行が FetchSkkJisyo.cmake と同じ。URL のコミットも同じ。"""
    text = DICTIONARY.read_text(encoding="utf-8")
    canonical = _canonical_pins()
    assert pins_mismatch(dictionary_pins(text), canonical) == []
    urls = re.findall(r"skk-dev/dict/([0-9a-f]+)/SKK-JISYO\.L", text)
    assert urls and all(u == canonical[0] for u in urls), urls


def test_e14_manual_check_matches_fetch_skk_jisyo():
    """E14: 手順書 manual-check.md の commit・SHA256 の写しが1つ以上あり、すべて FetchSkkJisyo.cmake と同じ。"""
    found = manual_check_pins(MANUAL_CHECK.read_text(encoding="utf-8"))
    assert pins_mismatch(found, _canonical_pins()) == []


def test_e14_one_character_off_copies_are_rejected():
    """E14（否定）: 1文字だけ変えた写しは、スクリプト・告知・手順書のどの形でも不一致になる。"""
    commit, sha256 = _canonical_pins()
    canonical = (commit, sha256)
    bad_commit, bad_sha = _one_char_off(commit), _one_char_off(sha256)

    script = f'SKKJISYO_COMMIT="{commit}"\nSKKJISYO_SHA256="{sha256}"\n'
    assert pins_mismatch(script_pins(script), canonical) == []
    assert pins_mismatch(script_pins(script.replace(commit, bad_commit)), canonical)
    assert pins_mismatch(script_pins(script.replace(sha256, bad_sha)), canonical)

    notice = f"  Commit:   {commit}\n  SHA256:   {sha256}\n"
    assert pins_mismatch(dictionary_pins(notice), canonical) == []
    assert pins_mismatch(dictionary_pins(notice.replace(commit, bad_commit)), canonical)
    assert pins_mismatch(dictionary_pins(notice.replace(sha256, bad_sha)), canonical)

    manual = (
        f"COMMIT={commit}\n"
        f'curl -fL "https://raw.githubusercontent.com/skk-dev/dict/{commit}/SKK-JISYO.L"\n'
        f'echo "{sha256}  SKK-JISYO.L" | sha256sum -c -\n'
    )
    assert pins_mismatch(manual_check_pins(manual), canonical) == []
    # 2つの commit の写しのうち1つだけ違っても落ちる
    assert pins_mismatch(
        manual_check_pins(manual.replace(f"COMMIT={commit}", f"COMMIT={bad_commit}")), canonical
    )
    assert pins_mismatch(manual_check_pins(manual.replace(sha256, bad_sha)), canonical)
    # 写しが無いのも不一致
    assert pins_mismatch(manual_check_pins("no pins here\n"), canonical)


# ---- SC7・SC8（E12）: CI の受け渡し ----


def _root_jobs() -> dict:
    return yaml.safe_load(ROOT_CI.read_text(encoding="utf-8"))["jobs"]


def _needs(job: dict) -> list:
    needs = job.get("needs", [])
    return [needs] if isinstance(needs, str) else list(needs)


def test_ci_master_dict_job_builds_and_uploads_on_ubuntu():
    """SC8: master-dict ジョブは ubuntu で sekka-dict-tool を作り、master-dict.sh で辞書を作って artifact sekka-master-dict を上げる。"""
    job = _root_jobs()["master-dict"]
    assert job["runs-on"] == "ubuntu-latest"
    assert "container" not in job
    steps = job["steps"]
    runs = [s.get("run", "") for s in steps]
    assert any("cargo build --release --bin sekka-dict-tool" in r for r in runs), runs
    script = [i for i, r in enumerate(runs) if "windows-sekka/installer/master-dict.sh" in r
              and "sekka-dict-tool" in r]
    assert script, runs
    uploads = [i for i, s in enumerate(steps) if s.get("uses", "").startswith("actions/upload-artifact@v4")]
    assert len(uploads) == 1
    upload = steps[uploads[0]]
    assert upload["with"]["name"] == "sekka-master-dict"
    assert upload["with"]["path"].endswith("/master-dict.db")
    assert upload["with"]["if-no-files-found"] == "error"
    assert script[0] < uploads[0]


def test_ci_windows_sekka_job_tests_the_linux_dictionary():
    """SC7（E12）: windows-sekka ジョブは needs: master-dict で sekka-master-dict を取り、Test の後に full_dict を --ignored で SEKKA_FULL_MASTER_DICT 付きで走らせる。"""
    job = _root_jobs()["windows-sekka"]
    assert "master-dict" in _needs(job)
    steps = job["steps"]
    downloads = [
        i for i, s in enumerate(steps)
        if s.get("uses", "").startswith("actions/download-artifact@v4")
        and s.get("with", {}).get("name") == "sekka-master-dict"
    ]
    assert len(downloads) == 1
    assert steps[downloads[0]]["with"]["path"] == "windows-sekka/target/master-dict"
    test = next(i for i, s in enumerate(steps) if s.get("name") == "Test")
    full = [
        i for i, s in enumerate(steps)
        if "--test full_dict" in s.get("run", "") and "--ignored" in s.get("run", "")
    ]
    assert len(full) == 1
    run = steps[full[0]]["run"]
    assert "-p sekka-server" in run
    assert "SEKKA_FULL_MASTER_DICT" in run or "SEKKA_FULL_MASTER_DICT" in steps[full[0]].get("env", {})
    assert "target/master-dict/master-dict.db" in run
    assert downloads[0] < test < full[0]


# ---- SC1: LICENSE と DICTIONARY ----


def test_sc1_windows_license_is_libsekka_license():
    """SC1: windows-sekka/LICENSE は libsekka/LICENSE と1バイトも違わない GPL-3.0 の本文。"""
    assert WINDOWS_LICENSE.read_bytes() == LIBSEKKA_LICENSE.read_bytes()
    assert "GNU GENERAL PUBLIC LICENSE" in WINDOWS_LICENSE.read_text(encoding="utf-8")
    assert "Version 3" in WINDOWS_LICENSE.read_text(encoding="utf-8")


def test_sc1_dictionary_notice_names_the_license_and_source():
    """SC1: DICTIONARY は SKK-JISYO.L の派生物として GPL-2.0-or-later を告げ、インストール先・著作権表示・GPL-2 の本文を持つ。"""
    text = DICTIONARY.read_text(encoding="utf-8")
    assert "GPL-2.0-or-later" in text
    assert "SKK-JISYO.L" in text
    assert r"C:\Program Files\Sekka\master-dict.db" in text
    assert "sekka-dict-tool" in text
    assert "GPL-3.0-or-later" in text and "LICENSE" in text
    assert "Copyright (C) 1988-1995, 1997, 1999-2014" in text
    assert "Version 2, June 1991" in text
