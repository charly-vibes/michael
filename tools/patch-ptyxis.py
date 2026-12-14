#!/usr/bin/env python3
"""Patch michael palettes into a Ptyxis binary — no rebuild needed.

Ptyxis stores palettes as uncompressed keyfile blocks inside the gresource
([Palette] / Name= / Background= / Color0..15, all #rrggbb). This script
overwrites two sacrificial palettes byte-for-byte (same length) with the
michael ramp, so `palette`-named entries appear in Preferences like any
built-in. Original binary is left untouched; the patched copy goes to
~/.pi/agent/bin/ptyxis (PATH wins over /usr/bin).

Usage: python3 tools/patch-ptyxis.py [src-binary] [dst-path]
"""
import os
import sys

DARK = {
    "name": None,  # keep the sacrificial palette's name — invisible swap
    "background": "#070707", "foreground": "#9B9B9B", "cursor": "#F5F5F5",
    "colors": ["#161616", "#C4C4C4", "#9B9B9B", "#7A7A7A", "#9B9B9B",
               "#7A7A7A", "#7A7A7A", "#9B9B9B", "#5D5D5D", "#F5F5F5",
               "#F5F5F5", "#C4C4C4", "#F5F5F5", "#C4C4C4", "#C4C4C4",
               "#F5F5F5"],
}
LIGHT = {
    "name": None,
    "background": "#F5F5F5", "foreground": "#505050", "cursor": "#070707",
    "colors": ["#EBEBEB", "#2E2E2E", "#505050", "#707070", "#505050",
               "#707070", "#707070", "#505050", "#8D8D8D", "#070707",
               "#070707", "#2E2E2E", "#070707", "#2E2E2E", "#2E2E2E",
               "#070707"],
}
# Sacrificial Gogh palettes (user's pick: 3024 → michael dark).
SACRIFICES = [
    ("Name=3024", DARK),
]


def pad_name(want: str, have: str) -> str:
    """Same-length Name line value; pad with spaces if shorter."""
    if len(want) > len(have):
        raise SystemExit(f"name too long for slot: {want!r} > {have!r}")
    return want + " " * (len(have) - len(want))


def swap_span(block: bytearray, start: int, end: int, theme: dict) -> None:
    """Overwrite Background/Foreground/Cursor/Color0..15 within one span."""
    def swap(tag: str, hexval: str) -> None:
        key = tag.encode() + b"=#"
        i = block.find(key, start, end)
        if i < 0:
            raise SystemExit(f"missing {tag!r} in span {start}:{end}")
        block[i + len(key):i + len(key) + 6] = hexval[1:].encode()

    swap("Background", theme["background"])
    swap("Foreground", theme["foreground"])
    swap("Cursor", theme["cursor"])
    for n, hexval in enumerate(theme["colors"]):
        swap(f"Color{n}", hexval)


def patch_block(data: bytes, start: int, end: int, theme: dict) -> bytearray:
    block = bytearray(data[start:end])

    # Name line: only swapped when the theme defines one (same length + pad)
    if theme["name"] is not None:
        name_line = block.find(b"Name=")
        eol = block.find(b"\n", name_line)
        newname = pad_name(theme["name"], block[name_line + 5:eol].decode()).encode()
        block[name_line + 5:eol] = newname

    dark_i = block.find(b"\n[Dark]")
    if dark_i > 0:
        # two-section palette file: [Light] half gets michael light
        light_i = block.find(b"\n[Light]")
        if light_i < 0:
            light_i = block.find(b"Name=")
        swap_span(block, light_i, dark_i, LIGHT)
        swap_span(block, dark_i, len(block), DARK)
    else:
        swap_span(block, 0, len(block), theme)
    return block


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else "/usr/bin/ptyxis"
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(
        "~/.pi/agent/bin/ptyxis")
    with open(src, "rb") as fh:
        data = bytearray(fh.read())

    for anchor, theme in SACRIFICES:
        i = data.find(anchor.encode())
        if i < 0:
            raise SystemExit(f"anchor not found: {anchor!r}")
        # block spans from Name= to the next palette/comment marker
        markers = [data.find(b"\n(uuay)", i), data.find(b"\n# This file", i)]
        end = min(m for m in markers if m > 0)
        data[i:end] = patch_block(data, i, end, theme)
        print(f"patched at offset {i}")

    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as fh:
        fh.write(data)
    os.chmod(dst, 0o755)
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
