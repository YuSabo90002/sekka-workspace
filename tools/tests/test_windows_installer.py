"""Windows 版の setup.exe（`windows-sekka/installer/sekka.iss`）とルート CI での作成を静的に検査する
（M027 の INTENT SC1・SC4・SC8、E3、N4・N5・N8）。

- SC1（E3・N1）: 管理者の権限（`PrivilegesRequired=admin`）・64 ビットのモードで、`LICENSE` をライセンスの
  画面に出し、x64 の TIP・サーバ・設定 exe・`master-dict.db`・`LICENSE`・`DICTIONARY` を
  `{commonpf64}\\Sekka` に、x86 の TIP を `{commonpf32}\\Sekka` に置き、両方の TIP を `regserver` で登録し、
  HKLM の Run にサーバを書き、元の利用者の権限で `--add-profile` を呼んでからサーバを起こし、
  入力方式の一覧に出ないときの案内を日本語で出す。版は直に書かず CI から受ける。
- N4（judgment）: URL・ダウンロードが無い。
- N5（judgment）: `[Registry]` に TSF の `CLSID`・`CTF`・`TIP` のキーが無く、HKLM の Run の1つだけ。
- SC4・N8（judgment）: スタートメニューの「Sekka の設定」が `{app}\\sekka-settings.exe` を指し、
  `runas`・昇格を伴わない。
- SC8: ルート CI の `windows-sekka` ジョブが版を固定した Inno Setup を入れ、`windows-sekka/Cargo.toml` の版を
  `/DAppVersion=` に渡して `sekka.iss` から作り、artifact `windows-sekka-setup` に上げる。

削除の道（`[UninstallRun]` の `--stop`・`[Code]` など）は T007 が足すので、ここでは入れる道だけを見て、
項目が増えても落ちない書き方にする。
"""

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ISS = REPO_ROOT / "windows-sekka" / "installer" / "sekka.iss"
ROOT_CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"

X64_FILES = {
    "sekka_tip.dll",
    "sekka-server.exe",
    "sekka-settings.exe",
    "master-dict.db",
    "LICENSE",
    "DICTIONARY",
}
TEST_EXES = ("sekka-tsf-testhost.exe", "sekka-pipe-probe.exe", "sekka-imm-probe.exe")


def _text() -> str:
    return ISS.read_text(encoding="utf-8-sig")


def split_entry(line: str) -> dict[str, str]:
    """`Key: value; Key: "value"` の項目を辞書にする（`"…"` の中の `;` と `""` を扱う）。"""
    fields: dict[str, str] = {}
    i, n = 0, len(line)
    while i < n:
        while i < n and line[i] in " \t;":
            i += 1
        if i >= n:
            break
        colon = line.index(":", i)
        key = line[i:colon].strip()
        i = colon + 1
        while i < n and line[i] in " \t":
            i += 1
        if i < n and line[i] == '"':
            i += 1
            value = []
            while i < n:
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        value.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                value.append(line[i])
                i += 1
            fields[key] = "".join(value)
            while i < n and line[i] != ";":
                i += 1
        else:
            end = line.find(";", i)
            end = n if end < 0 else end
            fields[key] = line[i:end].strip()
            i = end
    return fields


def sections(text: str) -> dict[str, list[str]]:
    """`[Section]` ごとの行（空行・`;` のコメント・`#` の前処理の行を除く）。"""
    found: dict[str, list[str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        m = re.fullmatch(r"\[([A-Za-z]+)\]", line)
        if m:
            current = m.group(1).lower()
            found.setdefault(current, [])
        elif current is not None:
            found[current].append(line)
    return found


def setup_directives(text: str) -> dict[str, str]:
    """`[Setup]` の `Key=Value`（キーは小文字）。"""
    result = {}
    for line in sections(text).get("setup", []):
        key, _, value = line.partition("=")
        result[key.strip().lower()] = value.strip()
    return result


def entries(text: str, section: str) -> list[dict[str, str]]:
    """`[Files]`・`[Run]` などの項目（キーは小文字）。"""
    return [
        {k.lower(): v for k, v in split_entry(line).items()}
        for line in sections(text).get(section, [])
    ]


def flags(entry: dict[str, str]) -> set[str]:
    return {f.lower() for f in entry.get("flags", "").split()}


def _server_runs(text: str) -> list[dict[str, str]]:
    return [e for e in entries(text, "run") if e.get("filename") == r"{app}\sekka-server.exe"]


# ---- SC1 ----


def test_sc1_parser_reads_quoted_fields():
    """`.iss` の項目の読み取りが `"…"` の中の `;`・`""` と、引用の無い値を正しく読む。"""
    got = split_entry('Root: HKLM64; ValueData: """{app}\\a;b.exe"""; Flags: x y')
    assert got == {"Root": "HKLM64", "ValueData": '"{app}\\a;b.exe"', "Flags": "x y"}


def test_sc1_setup_requires_admin_in_64bit_mode():
    """E3: 管理者の権限（UAC が有効なら確認が出る）と 64 ビットのモード。"""
    d = setup_directives(_text())
    assert d["privilegesrequired"] == "admin"
    assert d["architecturesallowed"] == "x64compatible"
    assert d["architecturesinstallin64bitmode"] == "x64compatible"
    assert "privilegesrequiredoverridesallowed" not in d


def test_sc1_license_page_shows_windows_sekka_license():
    """N1: ライセンスの画面に windows-sekka の `LICENSE`（GPL-3.0-or-later）を出す。"""
    d = setup_directives(_text())
    assert d["licensefile"] == r"{#SourceDir}\LICENSE"
    assert (REPO_ROOT / "windows-sekka" / "LICENSE").is_file()


def test_sc1_installs_to_the_fixed_program_files_folder():
    """TIP が焼き込んだ配置（Program Files\\Sekka）から動かせない。"""
    d = setup_directives(_text())
    assert d["defaultdirname"] == r"{commonpf64}\Sekka"
    assert d["disabledirpage"].lower() == "yes"
    assert d["closeapplications"].lower() == "no"


def test_sc1_files_layout():
    """x64 の6つが `{app}`、x86 の TIP が `{commonpf32}\\Sekka`（`32bit`）。テスト用の exe は入れない。"""
    text = _text()
    files = entries(text, "files")
    in_app = {e["source"].rsplit("\\", 1)[-1] for e in files if e.get("destdir") == "{app}"}
    assert X64_FILES <= in_app, in_app
    x86 = [e for e in files if e.get("destdir") == r"{commonpf32}\Sekka"]
    assert len(x86) == 1
    assert x86[0]["source"] == r"{#X86Dir}\sekka_tip.dll"
    assert "32bit" in flags(x86[0])
    sources = {e["source"] for e in files}
    assert r"{#BinDir}\sekka_tip.dll" in sources
    assert r"{#DictDir}\master-dict.db" in sources
    for exe in TEST_EXES:
        assert exe not in text, exe


def test_sc1_both_tips_are_registered_with_regserver():
    """両方の TIP を `DllRegisterServer`（`regserver`）で登録し、使用中なら再起動時に置き換える。"""
    tips = [e for e in entries(_text(), "files") if e["source"].endswith(r"\sekka_tip.dll")]
    assert len(tips) == 2
    for tip in tips:
        assert {"regserver", "restartreplace", "uninsrestartdelete"} <= flags(tip), tip


def test_sc1_run_key_starts_the_server_at_sign_in():
    """HKLM の Run の値 `Sekka` がサーバを指し、削除で消える。"""
    regs = entries(_text(), "registry")
    run = [e for e in regs if e.get("subkey") == r"Software\Microsoft\Windows\CurrentVersion\Run"]
    assert len(run) == 1
    assert run[0]["root"] == "HKLM64"
    assert run[0]["valuename"] == "Sekka"
    assert run[0]["valuedata"] == r'"{app}\sekka-server.exe"'
    assert "uninsdeletevalue" in flags(run[0])


def test_sc1_add_profile_runs_as_the_original_user_before_the_server_starts():
    """`--add-profile` を元の利用者の権限で待って呼び、その後でサーバを起こす。"""
    runs = _server_runs(_text())
    add = [i for i, e in enumerate(runs) if e.get("parameters") == "--add-profile"]
    serve = [i for i, e in enumerate(runs) if not e.get("parameters")]
    assert len(add) == 1 and len(serve) == 1, runs
    assert add[0] < serve[0]
    assert {"runasoriginaluser", "runhidden", "waituntilterminated"} <= flags(runs[add[0]])
    assert {"runasoriginaluser", "nowait", "runhidden"} <= flags(runs[serve[0]])
    for e in entries(_text(), "run"):
        assert "runascurrentuser" not in flags(e), e


def test_sc1_remove_profile_on_uninstall():
    """削除で `--remove-profile` を呼ぶ（`RunOnceId` 付き）。"""
    removes = [
        e for e in entries(_text(), "uninstallrun")
        if e.get("filename") == r"{app}\sekka-server.exe" and e.get("parameters") == "--remove-profile"
    ]
    assert len(removes) == 1
    assert removes[0].get("runonceid")


def test_sc1_version_comes_from_the_ci():
    """版は直に書かず、`/DAppVersion=` で受ける。"""
    text = _text()
    d = setup_directives(text)
    assert d["appversion"] == "{#AppVersion}"
    assert d["outputbasefilename"] == "sekka-{#AppVersion}-setup"
    assert re.search(r"^#ifndef AppVersion$", text, re.MULTILINE)
    assert not re.search(r"\d+\.\d+\.\d+", text)


def test_sc1_japanese_with_sign_in_guidance():
    """日本語の画面で、終わりの画面に入力方式の一覧に出ないときの案内（サインインし直す・Win+Space）を出す。"""
    text = _text()
    langs = entries(text, "languages")
    assert [e["messagesfile"] for e in langs] == [r"compiler:Languages\Japanese.isl"]
    messages = sections(text).get("messages", [])
    finished = [m for m in messages if m.split("=", 1)[0] in ("FinishedLabel", "FinishedLabelNoIcons")]
    assert len(finished) == 2
    for m in finished:
        assert "サインインし直" in m and "Win+Space" in m, m


def test_sc1_script_has_a_utf8_bom():
    """日本語を含む script を Inno Setup が UTF-8 として読むよう、BOM で始まる。"""
    assert ISS.read_bytes().startswith(b"\xef\xbb\xbf")


# ---- N4 ----


def test_n4_no_network_access():
    """N4: URL も、ダウンロード（`DownloadTemporaryFile`・`idp`・`ITD_`）も書かない。"""
    text = _text()
    assert not re.search(r"https?://", text, re.IGNORECASE)
    assert "downloadtemporaryfile" not in text.lower()
    assert "createdownloadpage" not in text.lower()
    assert not re.search(r"\bidp\b", text, re.IGNORECASE)
    assert "ITD_" not in text.upper()


# ---- N5 ----


def test_n5_registry_has_only_the_run_key():
    """N5: `[Registry]` は HKLM の Run の1つだけで、TSF の `CLSID`・`CTF`・`TIP` のキーを直に書かない。"""
    text = _text()
    regs = entries(text, "registry")
    assert len(regs) == 1
    for e in regs:
        parts = {p.lower() for p in e.get("subkey", "").split("\\")}
        assert not parts & {"clsid", "ctf", "tip"}, e
    for line in sections(text).get("registry", []):
        assert not re.search(r"\\(CLSID|CTF|TIP)(\\|\"|$)", line, re.IGNORECASE), line


# ---- SC4・N8 ----


def test_n8_settings_shortcut_runs_unelevated():
    """SC4・N8: スタートメニューの「Sekka の設定」が設定 exe を指し、`runas`・昇格を伴わない。"""
    text = _text()
    icons = entries(text, "icons")
    settings = [e for e in icons if e.get("name") == r"{autoprograms}\Sekka の設定"]
    assert len(settings) == 1
    assert settings[0]["filename"] == r"{app}\sekka-settings.exe"
    for line in sections(text).get("icons", []):
        assert "runas" not in line.lower(), line
        assert "verb" not in line.lower(), line
    for e in entries(text, "run"):
        if e.get("filename", "").endswith("sekka-settings.exe"):
            assert "runascurrentuser" not in flags(e), e
            assert e.get("verb", "").lower() != "runas", e


# ---- SC8（ルート CI） ----


def _job() -> dict:
    return yaml.safe_load(ROOT_CI.read_text(encoding="utf-8"))["jobs"]["windows-sekka"]


def _index(job: dict, name: str) -> int:
    names = [s.get("name", "") for s in job["steps"]]
    assert name in names, names
    return names.index(name)


def test_ci_installs_pinned_inno_setup():
    """版は ci.yml の1か所（ジョブの `env:` の `INNO_SETUP_VERSION`）に固定し、それで入れる。

    入った版は ISCC.exe のファイルの版の情報（`VersionInfo`、0.0.0.0 と出る）でなく、
    アンインストールのレジストリの `Inno Setup 6_is1` の `DisplayVersion`（64 ビットの Windows では
    WOW6432Node の下）から読んでログに出し、固定の版と一致しないとき・読めないときに落とす。
    """
    job = _job()
    version = str(job["env"]["INNO_SETUP_VERSION"])
    assert re.fullmatch(r"6\.\d+\.\d+", version), version
    assert ROOT_CI.read_text(encoding="utf-8").count(version) == 1
    run = job["steps"][_index(job, "Install Inno Setup")]["run"]
    assert "choco install innosetup --version=$env:INNO_SETUP_VERSION" in run
    assert "VersionInfo" not in run
    after_install = run.split("choco install", 1)[1].split("\n", 1)[1]
    assert "Inno Setup 6_is1" in after_install and "DisplayVersion" in after_install
    assert "WOW6432Node" in after_install
    assert re.search(r"Write-Output \"Inno Setup \$version", after_install)
    # 一致しないとき（固定の版と比べる）と、読めないとき（版が無い）の両方で throw する。
    assert re.search(
        r"if \(\$version -ne \$env:INNO_SETUP_VERSION\) \{\s*throw ", after_install
    )
    assert re.search(r"if \(-not \$version\) \{\s*throw ", after_install)


def test_ci_builds_setup_from_the_cargo_version():
    """`windows-sekka/Cargo.toml` の版を `/DAppVersion=` に渡し、`sekka.iss` が求める定義をすべて渡して作る。"""
    job = _job()
    assert job["defaults"]["run"]["working-directory"] == "windows-sekka"
    run = job["steps"][_index(job, "Build the installer (setup.exe)")]["run"]
    assert "tomllib" in run and "Cargo.toml" in run and "['workspace']['package']['version']" in run
    assert "ISCC.exe" in run
    assert r"installer\sekka.iss" in run
    required = re.findall(r"^#ifndef (\w+)$", _text(), re.MULTILINE)
    assert "AppVersion" in required
    for name in required:
        assert f'"/D{name}=' in run, name
    assert r"/DX86Dir=$root\target\i686-pc-windows-msvc\release" in run
    assert r"/DBinDir=$root\target\release" in run
    assert r"/DDictDir=$root\target\master-dict" in run
    assert "sekka-$version-setup.exe" in run


def test_ci_uploads_the_setup_artifact():
    """artifact `windows-sekka-setup` に setup.exe を上げ、無ければ落ちる。既存の2つの artifact は残る。"""
    job = _job()
    uploads = {
        s["with"]["name"]: s
        for s in job["steps"]
        if s.get("uses", "").startswith("actions/upload-artifact@")
    }
    assert {"windows-sekka-x64", "windows-sekka-x86", "windows-sekka-setup"} <= set(uploads)
    setup = uploads["windows-sekka-setup"]
    assert setup["uses"] == "actions/upload-artifact@v4"
    assert setup["with"]["if-no-files-found"] == "error"
    assert setup["with"]["path"] == "windows-sekka/target/installer/sekka-*-setup.exe"


def test_ci_installer_steps_come_after_the_builds_and_the_dictionary():
    """setup.exe を作る段は release のビルド（x64・x86）・C ランタイムの検査・辞書のダウンロードの後で、
    上げる段はその後。"""
    job = _job()
    steps = job["steps"]
    install = _index(job, "Install Inno Setup")
    build = _index(job, "Build the installer (setup.exe)")
    upload = next(
        i for i, s in enumerate(steps)
        if s.get("with", {}).get("name") == "windows-sekka-setup"
    )
    dictionary = next(
        i for i, s in enumerate(steps)
        if s.get("uses", "").startswith("actions/download-artifact@")
        and s["with"]["name"] == "sekka-master-dict"
    )
    crt = next(i for i, s in enumerate(steps) if "C runtime" in s.get("name", ""))
    for before in (
        _index(job, "Build (release)"),
        _index(job, "Build the x86 TIP (release)"),
        crt,
        dictionary,
        install,
    ):
        assert before < build
    assert build < upload
