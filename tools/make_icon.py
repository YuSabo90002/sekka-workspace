#!/usr/bin/env python3
"""Windows 版のアイコン（`windows-sekka/assets/sekka.ico`）を SVG から作る（公開しない）。

使い方（monorepo の根で打つ。Inkscape が要る）:

    python3 tools/make_icon.py [--svg windows-sekka/assets/sekka.svg] [--ico windows-sekka/assets/sekka.ico]

- SVG を Inkscape で `SIZES` の大きさごとに PNG に描き、1つの `.ico` にまとめる。大きさごとに
  描き直すので、大きい絵を縮めるより小さい大きさの見た目がよい。
- 256 の項は PNG のまま入れ、ほかは 32 ビットの BMP（BGRA と AND マスク）に直して入れる
  （古い読み手は小さい項の PNG を読めないため）。
- 元の SVG は `fcitx5-sekka/data/icons/fcitx-sekka.svg` と同じものにしておく
  （`tools/tests/test_icon.py` が確かめる）。

外部のライブラリは使わない（PNG の読み取りは zlib だけで行う）。
"""

import argparse
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

SIZES = (16, 20, 24, 32, 40, 48, 64, 256)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def decode_png_rgba(data: bytes) -> tuple[int, int, bytes]:
    """8 ビット RGBA・インターレース無しの PNG を (幅, 高さ, 行を上から並べた RGBA) にする。"""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("PNG ではない")
    pos = len(PNG_SIGNATURE)
    width = height = None
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if (depth, color, interlace) != (8, 6, 0):
                raise ValueError(f"8 ビット RGBA・インターレース無しでない（{depth}, {color}, {interlace}）")
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
    if width is None:
        raise ValueError("IHDR が無い")
    raw = zlib.decompress(bytes(idat))
    stride = width * 4
    out = bytearray()
    prev = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1 : start + 1 + stride])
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
            elif kind == 4:
                p = left + up - upleft
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - upleft)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else upleft)
            else:
                raise ValueError(f"未知のフィルタ {kind}")
            line[i] = (line[i] + pred) & 0xFF
        out += line
        prev = line
    return width, height, bytes(out)


def bmp_entry(width: int, height: int, rgba: bytes) -> bytes:
    """ICO の 1 項の BMP（BITMAPINFOHEADER、下の行から並べた BGRA、AND マスク）を作る。"""
    header = struct.pack("<IiiHHIIiiII", 40, width, height * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = bytearray()
    for y in reversed(range(height)):
        row = rgba[y * width * 4 : (y + 1) * width * 4]
        for x in range(width):
            r, g, b, a = row[x * 4 : x * 4 + 4]
            pixels += bytes((b, g, r, a))
    mask_stride = ((width + 31) // 32) * 4
    mask = bytearray()
    for y in reversed(range(height)):
        bits = bytearray(mask_stride)
        for x in range(width):
            if rgba[(y * width + x) * 4 + 3] == 0:
                bits[x // 8] |= 0x80 >> (x % 8)
        mask += bits
    return header + bytes(pixels) + bytes(mask)


def build_ico(pngs: dict[int, bytes]) -> bytes:
    """大きさ → PNG のバイト列から ICO を作る。256 以上は PNG のまま、ほかは BMP にする。"""
    entries = []
    for size in sorted(pngs):
        png = pngs[size]
        width, height, rgba = decode_png_rgba(png)
        if (width, height) != (size, size):
            raise ValueError(f"{size} の PNG が {width}x{height}")
        entries.append((size, png if size >= 256 else bmp_entry(width, height, rgba)))
    out = bytearray(struct.pack("<HHH", 0, 1, len(entries)))
    offset = 6 + 16 * len(entries)
    for size, data in entries:
        dim = 0 if size >= 256 else size
        out += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    for _, data in entries:
        out += data
    return bytes(out)


def render(svg: Path, size: int, workdir: Path) -> bytes:
    """Inkscape で SVG を size×size の PNG に描く。"""
    png = workdir / f"{size}.png"
    subprocess.run(
        ["inkscape", str(svg), "--export-type=png", f"--export-filename={png}", "-w", str(size), "-h", str(size)],
        check=True,
        capture_output=True,
    )
    return png.read_bytes()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--svg", type=Path, default=Path("windows-sekka/assets/sekka.svg"))
    parser.add_argument("--ico", type=Path, default=Path("windows-sekka/assets/sekka.ico"))
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        pngs = {size: render(args.svg, size, Path(tmp)) for size in SIZES}
    args.ico.write_bytes(build_ico(pngs))
    print(args.ico)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
