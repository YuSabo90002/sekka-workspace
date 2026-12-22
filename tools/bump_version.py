#!/usr/bin/env python3
"""libsekka・fcitx5-sekka・windows-sekka・ibus-sekka の版を書き換える（版上げのコマンド。公開しない）。

使い方（monorepo の根で打つ）:

    python3 tools/bump_version.py [--root DIR] libsekka <X.Y.Z>
    python3 tools/bump_version.py [--root DIR] fcitx5-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>] [--date YYYY-MM-DD]
    python3 tools/bump_version.py [--root DIR] windows-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]
    python3 tools/bump_version.py [--root DIR] ibus-sekka [<X.Y.Z>] [--libsekka <X.Y.Z>]

- libsekka: `libsekka/Cargo.toml` の `[package]` の `version` と、`libsekka/Cargo.lock` の
  `name = "sekka"` の項の `version` を書き換える。`windows-sekka/Cargo.lock` があれば、その
  `name = "sekka"` の項の `version` も同じ版に書き換える（windows-sekka は root の
  `.cargo/config.toml` の `[patch]` で手元の `libsekka/` を使い、`--locked` でビルドするため。
  項が無ければ誤り、ファイルが無ければ飛ばす）。`ibus-sekka/Cargo.lock` も同じ扱いで、
  その `name = "sekka"` の項の `version` を同じ版に書き換える。メジャー・マイナーが変わって SONAME
  （cargo-c の規則: メジャーが 0 なら `libsekka.so.0.<minor>`、1 以上なら
  `libsekka.so.<major>`）が変わるときだけ、SONAME を書いた箇所も書き換える。
- fcitx5-sekka: 自分の版を指定すると `project(fcitx5-sekka VERSION …)` と、metainfo の
  `<releases>` の直後に新しい `<release>` 行（日付は `--date`、無ければ今日）を足す。
  `--libsekka` を指定すると `GITHUB_ACTION_BUILD_SEKKA_VERSION`・`pkg_check_modules` の下限・
  `flake.nix` の libsekka のタグを書き換え、`fcitx5-sekka/flake.lock` があれば消す。
- windows-sekka: 自分の版を指定すると `windows-sekka/Cargo.toml` の `[workspace.package]` の
  `version` と、`windows-sekka/Cargo.lock` の workspace の crate（各 member の `Cargo.toml` の
  `[package]` の `name`）の項の `version` を書き換える（`--locked` でビルドするため。`sekka` の
  項は変えない）。`--libsekka` を指定すると、4つの crate の `Cargo.toml` の
  `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }` のタグの版を
  書き換える（4つが同じ URL・同じタグで1行ずつあることを先に確かめる）。SONAME は扱わない。
- ibus-sekka: 自分の版を指定すると `ibus-sekka/Cargo.toml` の `[package]` の `version`、
  `ibus-sekka/data/sekka.xml.in` の `<version>…</version>` の1行、`ibus-sekka/Cargo.lock` の
  `name = "ibus-sekka"` の項の `version` を書き換える（3つの今の版がそろっていなければ誤り）。
  `--libsekka` を指定すると `ibus-sekka/Cargo.toml` の
  `sekka = { git = "https://github.com/YuSabo90002/libsekka", tag = "v<X.Y.Z>" }` のタグの版と、
  `ibus-sekka/flake.nix` があればその libsekka のタグを書き換え、`ibus-sekka/flake.lock` が
  あれば消す。SONAME は扱わない。

書き換えは決まった行の数字だけで、ほかの行は変えない。書き換え先を全部読み、検証が全部
通ってから書き込む。成功すると書き換えた・消したファイルの根からの相対パスを1行に1つ
標準出力に出して終了コード 0。誤り（版の形・今と同じかより古い版・行が見つからない等）は
理由を標準エラーに出して終了コード 1 で、ファイルを1つも変えない。
コミット・push・タグ・ネットワークは使わない。
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]

VERSION_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

CARGO_TOML = "libsekka/Cargo.toml"
CARGO_LOCK = "libsekka/Cargo.lock"
WINDOWS_CARGO_LOCK = "windows-sekka/Cargo.lock"
# SONAME（libsekka.so.<接尾辞>）を書いた箇所。
SONAME_FILES = [
    "libsekka/docs/install.md",
    "libsekka/docs/install.en.md",
    ".github/ci/packages.sh",
    "fcitx5-sekka/packaging/nfpm.yaml",
]
CMAKELISTS = "fcitx5-sekka/CMakeLists.txt"
METAINFO = "fcitx5-sekka/org.fcitx.Fcitx5.Addon.Sekka.metainfo.xml.in"
FLAKE_NIX = "fcitx5-sekka/flake.nix"
FLAKE_LOCK = "fcitx5-sekka/flake.lock"
WINDOWS_CARGO_TOML = "windows-sekka/Cargo.toml"
# 公開 libsekka に git 依存する windows-sekka の crate の Cargo.toml。
WINDOWS_SEKKA_DEP_FILES = [
    "windows-sekka/config/Cargo.toml",
    "windows-sekka/server/Cargo.toml",
    "windows-sekka/settings/Cargo.toml",
    "windows-sekka/tip/Cargo.toml",
]

PROJECT_RE = re.compile(r"^(project\(fcitx5-sekka VERSION )([^ ]+)( LANGUAGES CXX\))$", re.M)
BUILD_SEKKA_RE = re.compile(r"^(# GITHUB_ACTION_BUILD_SEKKA_VERSION=)(.*)$", re.M)
PKG_CHECK_RE = re.compile(
    r"^(pkg_check_modules\(SEKKA REQUIRED IMPORTED_TARGET sekka>=)([^)]+)(\))$", re.M
)
FLAKE_URL_RE = re.compile(
    r'^(\s*libsekka\.url = "github:YuSabo90002/libsekka/v)([^"]+)(";)$', re.M
)
RELEASES_RE = re.compile(r"^(\s*)<releases>\n", re.M)
WINDOWS_SEKKA_DEP_RE = re.compile(
    r'^(sekka = \{ git = "https://github\.com/YuSabo90002/libsekka", tag = "v)([^"]+)(" \})$', re.M
)
IBUS_CARGO_TOML = "ibus-sekka/Cargo.toml"
IBUS_CARGO_LOCK = "ibus-sekka/Cargo.lock"
IBUS_COMPONENT = "ibus-sekka/data/sekka.xml.in"
IBUS_FLAKE_NIX = "ibus-sekka/flake.nix"
IBUS_FLAKE_LOCK = "ibus-sekka/flake.lock"
IBUS_COMPONENT_VERSION_RE = re.compile(r"^(\s*<version>)([^<]*)(</version>)$", re.M)
IBUS_LOCK_ENTRY_RE = re.compile(r'^\[\[package\]\]\nname = "ibus-sekka"\n(version = ")([^"]*)(")$', re.M)
# 4つのほかの書き方も含めて、公開 libsekka への依存の行を数える。
LIBSEKKA_URL_RE = re.compile(r"YuSabo90002/libsekka")


class BumpError(Exception):
    """版上げを中止する理由。"""


def parse_version(text: str, what: str) -> tuple:
    """`X.Y.Z`（各部は先頭 0 なしの10進）を数の組にする。形が違えば BumpError。"""
    m = VERSION_RE.fullmatch(text)
    if not m:
        raise BumpError(f"{what} の版 {text!r} が X.Y.Z の形ではない")
    return tuple(int(p) for p in m.groups())


def require_newer(new: str, current: str, what: str) -> None:
    """new が current より新しくなければ BumpError。"""
    new_t = parse_version(new, what)
    cur_t = parse_version(current, f"今の{what}")
    if new_t <= cur_t:
        raise BumpError(f"{what} の版 {new} は今の版 {current} より新しくない")


def soname_suffix(version: str) -> str:
    """cargo-c の規則の SONAME の接尾辞（メジャー 0 なら 0.<minor>、1 以上なら <major>）。"""
    major, minor, _ = parse_version(version, "libsekka")
    return f"0.{minor}" if major == 0 else f"{major}"


class Tree:
    """書き換えを溜めておき、全部の検証が通ってから書き込む。"""

    def __init__(self, root: Path):
        self.root = root
        self.texts = {}
        self.changed = []
        self.deleted = []

    def read(self, rel: str) -> str:
        if rel not in self.texts:
            path = self.root / rel
            if not path.is_file():
                raise BumpError(f"{rel} が無い")
            self.texts[rel] = path.read_bytes().decode("utf-8")
        return self.texts[rel]

    def write(self, rel: str, text: str) -> None:
        self.texts[rel] = text
        if rel not in self.changed:
            self.changed.append(rel)

    def delete(self, rel: str) -> None:
        if (self.root / rel).exists() and rel not in self.deleted:
            self.deleted.append(rel)

    def commit(self) -> list:
        for rel in self.changed:
            (self.root / rel).write_bytes(self.texts[rel].encode("utf-8"))
        for rel in self.deleted:
            (self.root / rel).unlink()
        return self.changed + self.deleted


def one_match(pattern: re.Pattern, text: str, rel: str, what: str) -> re.Match:
    """pattern にちょうど1か所で合う行を返す。"""
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise BumpError(f"{rel} に {what} の行がちょうど1つ無い（{len(matches)} 個）")
    return matches[0]


def replace_value(text: str, m: re.Match, value: str) -> str:
    """一致した行の2つ目のグループ（版の数字）だけを value に替える。"""
    return text[: m.start(2)] + value + text[m.end(2) :]


def bump_libsekka(tree: Tree, version: str) -> None:
    parse_version(version, "libsekka")

    toml = tree.read(CARGO_TOML)
    section = re.search(r"^\[package\]\n(.*?)(?=^\[|\Z)", toml, re.M | re.S)
    if not section:
        raise BumpError(f"{CARGO_TOML} に [package] の節が無い")
    ver_re = re.compile(r'^(version = ")([^"]*)(")$', re.M)
    m = ver_re.search(toml, section.start(1), section.end(1))
    if not m:
        raise BumpError(f"{CARGO_TOML} の [package] に version の行が無い")
    current = m.group(2)
    require_newer(version, current, "libsekka")
    tree.write(CARGO_TOML, replace_value(toml, m, version))

    lock = tree.read(CARGO_LOCK)
    lock_re = re.compile(r'^\[\[package\]\]\nname = "sekka"\n(version = ")([^"]*)(")$', re.M)
    lm = one_match(lock_re, lock, CARGO_LOCK, 'name = "sekka" の項の version')
    if lm.group(2) != current:
        raise BumpError(
            f"{CARGO_LOCK} の sekka の版 {lm.group(2)} が {CARGO_TOML} の {current} と違う"
        )
    tree.write(CARGO_LOCK, lock[: lm.start(2)] + version + lock[lm.end(2) :])

    # windows-sekka の lock は [patch] で手元の libsekka を指すので、同じ版にそろえる。
    if (tree.root / WINDOWS_CARGO_LOCK).is_file():
        wlock = tree.read(WINDOWS_CARGO_LOCK)
        wm = one_match(lock_re, wlock, WINDOWS_CARGO_LOCK, 'name = "sekka" の項の version')
        if wm.group(2) != current:
            raise BumpError(
                f"{WINDOWS_CARGO_LOCK} の sekka の版 {wm.group(2)} が {CARGO_TOML} の {current} と違う"
            )
        tree.write(WINDOWS_CARGO_LOCK, wlock[: wm.start(2)] + version + wlock[wm.end(2) :])

    # ibus-sekka の lock も [patch] で手元の libsekka を指すので、同じ版にそろえる。
    if (tree.root / IBUS_CARGO_LOCK).is_file():
        ilock = tree.read(IBUS_CARGO_LOCK)
        im = one_match(lock_re, ilock, IBUS_CARGO_LOCK, 'name = "sekka" の項の version')
        if im.group(2) != current:
            raise BumpError(
                f"{IBUS_CARGO_LOCK} の sekka の版 {im.group(2)} が {CARGO_TOML} の {current} と違う"
            )
        tree.write(IBUS_CARGO_LOCK, ilock[: im.start(2)] + version + ilock[im.end(2) :])

    old_suffix = soname_suffix(current)
    new_suffix = soname_suffix(version)
    if old_suffix == new_suffix:
        return
    # 旧い SONAME の後ろに数字が続くもの（libsekka.so.0.<minor> に対する .0.<minor>0 や
    # .0.<minor>.1）は別の名前なので替えない。
    soname_re = re.compile(re.escape(f"libsekka.so.{old_suffix}") + r"(?!\.?[0-9])")
    for rel in SONAME_FILES:
        text = tree.read(rel)
        new_text, count = soname_re.subn(f"libsekka.so.{new_suffix}", text)
        if count == 0:
            raise BumpError(f"{rel} に libsekka.so.{old_suffix} が無い")
        tree.write(rel, new_text)


def bump_fcitx5_sekka(tree: Tree, version, libsekka, date) -> None:
    if version is None and libsekka is None:
        raise BumpError("fcitx5-sekka の版か --libsekka のどちらかを指定する")
    if date is not None and version is None:
        raise BumpError("--date は fcitx5-sekka の版を指定したときだけ使える")
    if version is not None:
        parse_version(version, "fcitx5-sekka")
    if libsekka is not None:
        parse_version(libsekka, "--libsekka")
    if date is None:
        date = datetime.date.today().isoformat()
    elif not DATE_RE.fullmatch(date):
        raise BumpError(f"--date {date!r} が YYYY-MM-DD の形ではない")
    else:
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            raise BumpError(f"--date {date!r} は無い日付") from None

    cmake = tree.read(CMAKELISTS)
    if version is not None:
        m = one_match(PROJECT_RE, cmake, CMAKELISTS, "project(fcitx5-sekka VERSION …)")
        require_newer(version, m.group(2), "fcitx5-sekka")
        cmake = replace_value(cmake, m, version)

        meta = tree.read(METAINFO)
        if f'<release version="{version}"' in meta:
            raise BumpError(f"{METAINFO} に版 {version} の <release> 行がもうある")
        rm = one_match(RELEASES_RE, meta, METAINFO, "<releases>")
        line = f'{rm.group(1)}  <release version="{version}" date="{date}"/>\n'
        tree.write(METAINFO, meta[: rm.end()] + line + meta[rm.end() :])

    if libsekka is not None:
        m = one_match(BUILD_SEKKA_RE, cmake, CMAKELISTS, "# GITHUB_ACTION_BUILD_SEKKA_VERSION=")
        require_newer(libsekka, m.group(2), "--libsekka")
        cmake = replace_value(cmake, m, libsekka)
        m = one_match(PKG_CHECK_RE, cmake, CMAKELISTS, "pkg_check_modules(SEKKA … sekka>=…)")
        cmake = replace_value(cmake, m, libsekka)

        flake = tree.read(FLAKE_NIX)
        m = one_match(FLAKE_URL_RE, flake, FLAKE_NIX, "libsekka.url")
        flake = replace_value(flake, m, libsekka)
        tree.write(FLAKE_NIX, flake)
        tree.delete(FLAKE_LOCK)

    tree.write(CMAKELISTS, cmake)
    # 出力の順を CMakeLists.txt → metainfo → flake.nix → flake.lock にそろえる。
    tree.changed.sort(key=[CMAKELISTS, METAINFO, FLAKE_NIX].index)


def section_body(text: str, header: str, rel: str) -> re.Match:
    """`[header]` の節の中身（次の節の見出しの手前まで）をグループ1に持つ一致を返す。"""
    m = re.search(r"^" + re.escape(f"[{header}]") + r"\n(.*?)(?=^\[|\Z)", text, re.M | re.S)
    if not m:
        raise BumpError(f"{rel} に [{header}] の節が無い")
    return m


def bump_windows_sekka(tree: Tree, version, libsekka) -> None:
    if version is None and libsekka is None:
        raise BumpError("windows-sekka の版か --libsekka のどちらかを指定する")
    if version is not None:
        parse_version(version, "windows-sekka")
    if libsekka is not None:
        parse_version(libsekka, "--libsekka")

    if version is not None:
        toml = tree.read(WINDOWS_CARGO_TOML)
        section = section_body(toml, "workspace.package", WINDOWS_CARGO_TOML)
        ver_re = re.compile(r'^(version = ")([^"]*)(")$', re.M)
        m = ver_re.search(toml, section.start(1), section.end(1))
        if not m:
            raise BumpError(f"{WINDOWS_CARGO_TOML} の [workspace.package] に version の行が無い")
        current = m.group(2)
        require_newer(version, current, "windows-sekka")
        tree.write(WINDOWS_CARGO_TOML, replace_value(toml, m, version))

        workspace = section_body(toml, "workspace", WINDOWS_CARGO_TOML).group(1)
        members_m = re.search(r"^members = \[(.*?)\]", workspace, re.M | re.S)
        if not members_m:
            raise BumpError(f"{WINDOWS_CARGO_TOML} の [workspace] に members の行が無い")
        members = re.findall(r'"([^"]+)"', members_m.group(1))
        if not members:
            raise BumpError(f"{WINDOWS_CARGO_TOML} の members が空")
        lock = tree.read(WINDOWS_CARGO_LOCK)
        for member in members:
            rel = f"windows-sekka/{member}/Cargo.toml"
            package = section_body(tree.read(rel), "package", rel).group(1)
            nm = re.search(r'^name = "([^"]+)"$', package, re.M)
            if not nm:
                raise BumpError(f"{rel} の [package] に name の行が無い")
            name = nm.group(1)
            entry_re = re.compile(
                r'^\[\[package\]\]\nname = "' + re.escape(name) + r'"\n(version = ")([^"]*)(")$', re.M
            )
            lm = one_match(entry_re, lock, WINDOWS_CARGO_LOCK, f'name = "{name}" の項の version')
            if lm.group(2) != current:
                raise BumpError(
                    f"{WINDOWS_CARGO_LOCK} の {name} の版 {lm.group(2)} が {WINDOWS_CARGO_TOML} の {current} と違う"
                )
            lock = lock[: lm.start(2)] + version + lock[lm.end(2) :]
        tree.write(WINDOWS_CARGO_LOCK, lock)

    if libsekka is not None:
        found = []
        for rel in WINDOWS_SEKKA_DEP_FILES:
            text = tree.read(rel)
            m = one_match(WINDOWS_SEKKA_DEP_RE, text, rel, "sekka の公開 libsekka への git 依存")
            others = len(LIBSEKKA_URL_RE.findall(text))
            if others != 1:
                raise BumpError(f"{rel} に公開 libsekka への依存の行が {others} 個ある（1つのはず）")
            found.append((rel, text, m))
        tags = sorted({m.group(2) for _, _, m in found})
        if len(tags) != 1:
            raise BumpError(f"windows-sekka の4つの sekka の依存のタグがそろっていない（{', '.join(tags)}）")
        require_newer(libsekka, tags[0], "--libsekka")
        for rel, text, m in found:
            tree.write(rel, replace_value(text, m, libsekka))


def bump_ibus_sekka(tree: Tree, version, libsekka) -> None:
    if version is None and libsekka is None:
        raise BumpError("ibus-sekka の版か --libsekka のどちらかを指定する")
    if version is not None:
        parse_version(version, "ibus-sekka")
    if libsekka is not None:
        parse_version(libsekka, "--libsekka")

    toml = tree.read(IBUS_CARGO_TOML)
    if version is not None:
        section = section_body(toml, "package", IBUS_CARGO_TOML)
        ver_re = re.compile(r'^(version = ")([^"]*)(")$', re.M)
        m = ver_re.search(toml, section.start(1), section.end(1))
        if not m:
            raise BumpError(f"{IBUS_CARGO_TOML} の [package] に version の行が無い")
        current = m.group(2)
        require_newer(version, current, "ibus-sekka")

        component = tree.read(IBUS_COMPONENT)
        cm = one_match(IBUS_COMPONENT_VERSION_RE, component, IBUS_COMPONENT, "<version>")
        if cm.group(2) != current:
            raise BumpError(
                f"{IBUS_COMPONENT} の版 {cm.group(2)} が {IBUS_CARGO_TOML} の {current} と違う"
            )
        lock = tree.read(IBUS_CARGO_LOCK)
        lm = one_match(IBUS_LOCK_ENTRY_RE, lock, IBUS_CARGO_LOCK, 'name = "ibus-sekka" の項の version')
        if lm.group(2) != current:
            raise BumpError(
                f"{IBUS_CARGO_LOCK} の ibus-sekka の版 {lm.group(2)} が {IBUS_CARGO_TOML} の {current} と違う"
            )
        toml = replace_value(toml, m, version)
        tree.write(IBUS_COMPONENT, replace_value(component, cm, version))
        tree.write(IBUS_CARGO_LOCK, replace_value(lock, lm, version))

    if libsekka is not None:
        m = one_match(WINDOWS_SEKKA_DEP_RE, toml, IBUS_CARGO_TOML, "sekka の公開 libsekka への git 依存")
        others = len(LIBSEKKA_URL_RE.findall(toml))
        if others != 1:
            raise BumpError(f"{IBUS_CARGO_TOML} に公開 libsekka への依存の行が {others} 個ある（1つのはず）")
        require_newer(libsekka, m.group(2), "--libsekka")
        toml = replace_value(toml, m, libsekka)
        if (tree.root / IBUS_FLAKE_NIX).is_file():
            flake = tree.read(IBUS_FLAKE_NIX)
            fm = one_match(FLAKE_URL_RE, flake, IBUS_FLAKE_NIX, "libsekka.url")
            tree.write(IBUS_FLAKE_NIX, replace_value(flake, fm, libsekka))
        tree.delete(IBUS_FLAKE_LOCK)

    tree.write(IBUS_CARGO_TOML, toml)
    # 出力の順を Cargo.toml → sekka.xml.in → Cargo.lock → flake.nix → flake.lock にそろえる。
    tree.changed.sort(key=[IBUS_CARGO_TOML, IBUS_COMPONENT, IBUS_CARGO_LOCK, IBUS_FLAKE_NIX].index)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bump_version.py",
        description="libsekka・fcitx5-sekka・windows-sekka・ibus-sekka の版を書き換える（コミット・push・タグはしない）。",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_ROOT,
        help="monorepo の根（既定はこのスクリプトの1つ上）",
    )
    sub = parser.add_subparsers(
        dest="subtree", required=True, metavar="{libsekka,fcitx5-sekka,windows-sekka,ibus-sekka}"
    )
    lib = sub.add_parser("libsekka", help="libsekka の版を上げる")
    lib.add_argument("version", metavar="X.Y.Z", help="新しい libsekka の版")
    fx = sub.add_parser("fcitx5-sekka", help="fcitx5-sekka の版・依存する libsekka の版を上げる")
    fx.add_argument("version", metavar="X.Y.Z", nargs="?", help="新しい fcitx5-sekka の版")
    fx.add_argument("--libsekka", metavar="X.Y.Z", help="依存する libsekka の新しい版")
    fx.add_argument("--date", metavar="YYYY-MM-DD", help="metainfo の <release> の日付（既定は今日）")
    win = sub.add_parser("windows-sekka", help="windows-sekka の版・依存する公開 libsekka のタグを上げる")
    win.add_argument("version", metavar="X.Y.Z", nargs="?", help="新しい windows-sekka の版")
    win.add_argument("--libsekka", metavar="X.Y.Z", help="依存する公開 libsekka の新しいタグの版")
    ibus = sub.add_parser("ibus-sekka", help="ibus-sekka の版・依存する公開 libsekka のタグを上げる")
    ibus.add_argument("version", metavar="X.Y.Z", nargs="?", help="新しい ibus-sekka の版")
    ibus.add_argument("--libsekka", metavar="X.Y.Z", help="依存する公開 libsekka の新しいタグの版")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    tree = Tree(args.root)
    try:
        if args.subtree == "libsekka":
            bump_libsekka(tree, args.version)
        elif args.subtree == "fcitx5-sekka":
            bump_fcitx5_sekka(tree, args.version, args.libsekka, args.date)
        elif args.subtree == "windows-sekka":
            bump_windows_sekka(tree, args.version, args.libsekka)
        else:
            bump_ibus_sekka(tree, args.version, args.libsekka)
    except BumpError as e:
        print(f"bump_version: {e}（何も書き換えていない）", file=sys.stderr)
        return 1
    for rel in tree.commit():
        print(rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
