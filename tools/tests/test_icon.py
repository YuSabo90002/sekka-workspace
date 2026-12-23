"""Sekka のアイコン（2026-12-14）を静的に検査する。

- fcitx5-sekka の `data/icons/fcitx-sekka.svg` と windows-sekka の `assets/sekka.svg` と ibus-sekka の
  `data/icons/ibus-sekka.svg`（M032）が同じで、
  メッシュグラデーション・script を含まない素の SVG であること（Inkscape のメッシュは librsvg・Qt・
  Windows で描かれず、背景が抜ける）。
- windows-sekka の `assets/sekka.ico` が `tools/make_icon.py` の大きさを全部持ち、256 は PNG、ほかは
  32 ビットの BMP であること。
- アイコンが使われる場所（fcitx5 の入力メソッドの定義・インストール・パッケージ、TIP と設定 exe の
  リソース、setup.exe、IBus の component とパッケージ）がそのファイルを指していること。
- `tools/make_icon.py` の PNG の読み取りと ICO の組み立て。
"""

import importlib.util
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
FCITX5 = REPO_ROOT / "fcitx5-sekka"
WINDOWS = REPO_ROOT / "windows-sekka"
IBUS = REPO_ROOT / "ibus-sekka"
FCITX5_SVG = FCITX5 / "data" / "icons" / "fcitx-sekka.svg"
WINDOWS_SVG = WINDOWS / "assets" / "sekka.svg"
WINDOWS_ICO = WINDOWS / "assets" / "sekka.ico"
IBUS_SVG = IBUS / "data" / "icons" / "ibus-sekka.svg"
IBUS_ICON_PATH = "/usr/share/ibus-sekka/icons/ibus-sekka.svg"

_spec = importlib.util.spec_from_file_location("make_icon", REPO_ROOT / "tools" / "make_icon.py")
make_icon = importlib.util.module_from_spec(_spec)
sys.modules["make_icon"] = make_icon
_spec.loader.exec_module(make_icon)


def ico_entries(data: bytes) -> list[tuple[int, bytes]]:
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1), "ICO の見出しでない"
    entries = []
    for i in range(count):
        width, height, _, _, planes, bits, size, offset = struct.unpack(
            "<BBBBHHII", data[6 + 16 * i : 22 + 16 * i]
        )
        assert width == height, f"{i} 番目の項が正方形でない"
        assert (planes, bits) == (1, 32), f"{i} 番目の項が 32 ビットでない"
        entries.append((width or 256, data[offset : offset + size]))
    return entries


def test_二つのSVGが同じ():
    assert FCITX5_SVG.read_bytes() == WINDOWS_SVG.read_bytes()


def test_ibus_sekkaのSVGも同じ():
    assert IBUS_SVG.read_bytes() == FCITX5_SVG.read_bytes()


def test_SVGはメッシュとscriptを含まない素のSVG():
    root = ET.parse(FCITX5_SVG).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    tags = {el.tag.rsplit("}", 1)[-1] for el in root.iter()}
    assert not tags & {"meshgradient", "meshrow", "meshpatch", "script"}, sorted(tags)
    assert all(el.tag.startswith("{http://www.w3.org/2000/svg}") for el in root.iter()), (
        "SVG 以外の名前空間（Inkscape など）の要素がある"
    )


def test_ICOが全部の大きさを持つ():
    entries = ico_entries(WINDOWS_ICO.read_bytes())
    assert [size for size, _ in entries] == sorted(make_icon.SIZES)
    for size, data in entries:
        if size >= 256:
            assert data.startswith(make_icon.PNG_SIGNATURE), "256 の項が PNG でない"
        else:
            header = struct.unpack("<IiiHH", data[:16])
            assert header == (40, size, size * 2, 1, 32), f"{size} の項の BMP の見出し: {header}"


def test_fcitx5の入力メソッドがアイコンを指す():
    conf = (FCITX5 / "src" / "sekka.conf.in").read_text(encoding="utf-8").splitlines()
    assert "Icon=fcitx-sekka" in conf
    cmake = (FCITX5 / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "install(FILES data/icons/fcitx-sekka.svg" in cmake
    assert '"${CMAKE_INSTALL_DATADIR}/icons/hicolor/scalable/apps"' in cmake
    nfpm = (FCITX5 / "packaging" / "nfpm.yaml").read_text(encoding="utf-8")
    assert nfpm.count("dst: /usr/share/icons/hicolor/scalable/apps/fcitx-sekka.svg") == 2, "deb と rpm の両方"


def test_IBusのcomponentとパッケージがアイコンを指す():
    engine = ET.parse(IBUS / "data" / "sekka.xml.in").getroot().find("engines/engine")
    assert engine.findtext("icon") == "@ENGINE_ICON@"
    build = (IBUS / "packaging" / "build-packages.sh").read_text(encoding="utf-8")
    assert f"engine_icon={IBUS_ICON_PATH}" in build
    assert 'install -Dm0644 "$src_dir/data/icons/ibus-sekka.svg" "$stage$engine_icon"' in build
    nfpm = (IBUS / "packaging" / "nfpm.yaml").read_text(encoding="utf-8")
    assert nfpm.count(f"dst: {IBUS_ICON_PATH}") == 1, "deb と rpm で共通の1項"
    conftest = (REPO_ROOT / "e2e-ibus" / "conftest.py").read_text(encoding="utf-8")
    assert 'ENGINE_ICON = REPO_ROOT / "ibus-sekka" / "data" / "icons" / "ibus-sekka.svg"' in conftest
    assert '.replace("@ENGINE_ICON@", str(ENGINE_ICON))' in conftest


def test_Windowsのリソースとsetupがアイコンを指す():
    tip_rc = (WINDOWS / "tip" / "tip.rc").read_text(encoding="utf-8")
    assert '1 ICON "..\\\\assets\\\\sekka.ico"' in tip_rc
    assert tip_rc.count(" ICON ") == 1, "TIP の DLL のアイコンは1つ（register.rs が番号 0 を渡す）"
    tip_build = (WINDOWS / "tip" / "build.rs").read_text(encoding="utf-8")
    assert 'compile_for_cdylib("tip.rc"' in tip_build
    register = (WINDOWS / "tip" / "src" / "register.rs").read_text(encoding="utf-8")
    assert "const PROFILE_ICON_INDEX: u32 = 0;" in register
    assert "&icon_file,\n            PROFILE_ICON_INDEX," in register
    settings_rc = (WINDOWS / "settings" / "settings.rc").read_text(encoding="utf-8")
    assert 'IDI_SEKKA ICON "..\\\\assets\\\\sekka.ico"' in settings_rc
    assert "#define IDI_SEKKA 1" in settings_rc
    lib = (WINDOWS / "settings" / "src" / "lib.rs").read_text(encoding="utf-8")
    assert "pub const IDI_SEKKA: u16 = 1;" in lib
    iss = (WINDOWS / "installer" / "sekka.iss").read_text(encoding="utf-8").splitlines()
    assert r"SetupIconFile={#SourceDir}\assets\sekka.ico" in iss
    assert r"UninstallDisplayIcon={app}\sekka-settings.exe" in iss


def _png(width: int, height: int, rgba: bytes, filters: list[int]) -> bytes:
    """試験用に、行ごとに決めたフィルタで PNG を作る。"""
    stride = width * 4
    raw = bytearray()
    prev = bytes(stride)
    for y in range(height):
        line = rgba[y * stride : (y + 1) * stride]
        kind = filters[y]
        out = bytearray()
        for i in range(stride):
            left = line[i - 4] if i >= 4 else 0
            up = prev[i]
            upleft = prev[i - 4] if i >= 4 else 0
            if kind == 0:
                pred = 0
            elif kind == 1:
                pred = left
            elif kind == 2:
                pred = up
            elif kind == 3:
                pred = (left + up) // 2
            else:
                p = left + up - upleft
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - upleft)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else upleft)
            out.append((line[i] - pred) & 0xFF)
        raw += bytes([kind]) + out
        prev = line

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    return (
        make_icon.PNG_SIGNATURE
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


def _pixels(size: int) -> bytes:
    return bytes((x * 37 + y * 11 + c * 53) % 256 if c < 3 else (0 if x == y else 255)
                 for y in range(size) for x in range(size) for c in range(4))


@pytest.mark.parametrize("kind", [0, 1, 2, 3, 4])
def test_PNGの読み取りは5つのフィルタを戻す(kind):
    rgba = _pixels(5)
    width, height, decoded = make_icon.decode_png_rgba(_png(5, 5, rgba, [kind] * 5))
    assert (width, height, decoded) == (5, 5, rgba)


def test_ICOのBMPは下の行からBGRAで透明はマスクが立つ():
    rgba = _pixels(16)
    ico = make_icon.build_ico({16: _png(16, 16, rgba, [0, 1, 2, 3, 4] * 3 + [0]),
                               256: _png(256, 256, _pixels(256), [0] * 256)})
    (size16, bmp), (size256, png) = ico_entries(ico)
    assert (size16, size256) == (16, 256)
    assert png.startswith(make_icon.PNG_SIGNATURE)
    pixels = bmp[40 : 40 + 16 * 16 * 4]
    top_left = pixels[15 * 16 * 4 : 15 * 16 * 4 + 4]
    r, g, b, a = rgba[:4]
    assert top_left == bytes((b, g, r, a)), "BMP の最後の行が絵の最初の行"
    mask = bmp[40 + 16 * 16 * 4 :]
    assert len(mask) == 16 * 4
    # 絵の最初の行は x == 0 が透明。マスクの最後の行の最初のビットが立つ。
    assert mask[15 * 4] & 0x80 and not mask[15 * 4] & 0x40


def test_大きさが合わないPNGは断る():
    with pytest.raises(ValueError):
        make_icon.build_ico({16: _png(8, 8, _pixels(8), [0] * 8)})
