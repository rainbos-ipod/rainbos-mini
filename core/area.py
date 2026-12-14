#!/usr/bin/env python3
"""Builds a mini 2G firmware area from Apple's Firmware-7.2.6.1 and patch files, for rainbow-emu.

    python3 core/area.py --stock Firmware-7.2.6.1 --patch build/core/rainbos-core.json --out build/area.bin

The installer builds the area a player gets, from the model entry ticket 0184 adds for the mini. Until it has that
entry, the emulator tests build their areas here, the way the installer's `build` does for the 4G mono: each write
is checked against the stock bytes it expects (`expect_sha256`) or must lie past the stock image (`expect: new`), no
two writes may touch the same byte, osos grows to the end of the last write, and its directory entry gets the new
length and byte sum. When osos would run into aupd, aupd moves whole, its leading block with it, to 0x34f600, where
Rockbox's installer puts it (docs/research/mini-2g-firmware-layout.md), and the bytes it left are zeroed.

Apple's bytes come from --stock and go only to --out, outside the repository (build/ is ignored).
"""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

IMAGE_BASE = 0x200
ENTRY_BYTES = 40
MOVED_AUPD = 0x34F600
# osos runs at image offsets, and Apple's statically addressed data begins at 0x390000.
MAX_OSOS = 0x390000


def directory(area):
    """The directory's offset and its entries, each a list of the ten words: '!ATA', the kind, the id, the offset,
    the length, the address, the entry, the checksum, the version and the load address."""
    if area[0x100:0x104] != b"]ih[":
        raise ValueError("no firmware header (]ih[ at 0x100)")
    at = struct.unpack_from("<I", area, 0x104)[0] + 0x200
    entries = []
    while area[at + ENTRY_BYTES * len(entries):][:4] == b"!ATA":
        entries.append(list(struct.unpack_from("<10I", area, at + ENTRY_BYTES * len(entries))))
    return at, entries


def kind(entry):
    return struct.pack(">I", entry[1]).decode("latin-1")


def patched_osos(stock_osos, patches):
    """The osos image with every patch's writes."""
    writes = []
    for p in patches:
        for w in p["writes"]:
            if w["image"] != "osos":
                raise ValueError(f"{p['name']}: writes into {w['image']}, not osos")
            offset, data = int(w["offset"], 16), bytes.fromhex(w["data"])
            if w.get("expect") == "new":
                if offset < len(stock_osos):
                    raise ValueError(f"{p['name']}: new bytes at {offset:#x}, inside the stock image")
            elif hashlib.sha256(stock_osos[offset:offset + len(data)]).hexdigest() != w["expect_sha256"]:
                raise ValueError(f"{p['name']}: the stock bytes at {offset:#x} are not the ones it expects")
            writes.append((offset, data, p["name"]))
    writes.sort(key=lambda w: w[0])
    for (a, da, na), (b, _, nb) in zip(writes, writes[1:]):
        if a + len(da) > b:
            raise ValueError(f"{na} and {nb} both write osos {b:#x}")
    osos = bytearray(stock_osos)
    end = max([len(osos)] + [o + len(d) for o, d, _ in writes])
    osos.extend(bytes(end - len(osos)))
    for o, d, _ in writes:
        osos[o:o + len(d)] = d
    if len(osos) > MAX_OSOS:
        raise ValueError(f"osos would be {len(osos):#x} bytes, past {MAX_OSOS:#x}")
    return bytes(osos)


def build(stock, patches):
    """The firmware area: the stock binary with osos patched and aupd moved if it has to."""
    at, entries = directory(stock)
    if [kind(e) for e in entries] != ["osos", "aupd"]:
        raise ValueError(f"expected the images osos and aupd, found {[kind(e) for e in entries]}")
    osos_e, aupd_e = entries
    stock_osos = stock[osos_e[3] + IMAGE_BASE:osos_e[3] + IMAGE_BASE + osos_e[4]]
    osos = patched_osos(stock_osos, patches)
    aupd_extent = stock[aupd_e[3]:aupd_e[3] + IMAGE_BASE + aupd_e[4]]
    osos_end = osos_e[3] + IMAGE_BASE + len(osos)
    aupd_at = aupd_e[3] if osos_end <= aupd_e[3] else MOVED_AUPD
    if osos_end > aupd_at:
        raise ValueError(f"osos would end at {osos_end:#x}, past {aupd_at:#x}, where aupd moves")
    area = bytearray(stock)
    area[osos_e[3]:aupd_e[3] + len(aupd_extent)] = bytes(aupd_e[3] + len(aupd_extent) - osos_e[3])
    area.extend(bytes(max(0, aupd_at + len(aupd_extent) - len(area))))
    area[osos_e[3]:osos_e[3] + IMAGE_BASE] = stock[osos_e[3]:osos_e[3] + IMAGE_BASE]
    area[osos_e[3] + IMAGE_BASE:osos_end] = osos
    area[aupd_at:aupd_at + len(aupd_extent)] = aupd_extent
    osos_e = osos_e[:4] + [len(osos)] + osos_e[5:7] + [sum(osos) & 0xFFFFFFFF] + osos_e[8:]
    aupd_e = aupd_e[:3] + [aupd_at] + aupd_e[4:]
    struct.pack_into("<10I", area, at, *osos_e)
    struct.pack_into("<10I", area, at + ENTRY_BYTES, *aupd_e)
    return bytes(area)


def from_files(stock, *patches):
    """build() from the stock binary's path and patch files' paths."""
    return build(Path(stock).read_bytes(), [json.loads(Path(p).read_text()) for p in patches])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stock", type=Path, required=True, help="Apple's Firmware-7.2.6.1")
    ap.add_argument("--patch", type=Path, action="append", default=[], help="a patch file, such as rainbos-core.json")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    stock = a.stock.read_bytes()
    patches = [json.loads(p.read_text()) for p in a.patch]
    for p in patches:
        if p["stock_sha256"] != hashlib.sha256(stock).hexdigest():
            sys.exit(f"{p['name']} is for another firmware build than {a.stock}")
    try:
        area = build(stock, patches)
    except ValueError as e:
        sys.exit(str(e))
    a.out.write_bytes(area)
    print(f"wrote {a.out}: osos {directory(area)[1][0][4]:#x} bytes, aupd at {directory(area)[1][1][3]:#x}")


if __name__ == "__main__":
    main()
