#!/usr/bin/env python3
"""Builds the RainbOS mini core, for the iPod mini 2G's 1.4.1, into a patch file for the installer.

    python3 core/build.py [--stock Firmware-7.2.6.1] [--version 0.1] [--out build/core]

Compiles core.c, list.c, crash.c, audio.c, hooks.S and crash.S for the ARM7TDMI in ARM state with Apple's clang,
links them at 0x33ec4c, 12 bytes past the end of 1.4.1's osos, with ld.lld against the symbol file sdk/apple.ld,
refuses any instruction the ARM7TDMI cannot run, and writes `rainbos-core.json`: the linked core appended to osos,
and a `bl` or `b` into it at each hook site. Each hook site's write carries the SHA-256 of the stock instruction it
replaces, which the installer checks before writing. With --stock, the build also checks those instructions against
the stock binary itself.

The hook sites are the 4G mono core's, each found in 1.4.1 holding the same instruction
(docs/research/mini-2g-core-address-map.md). The 4G core's fixes for Apple's bugs (shuffle, WAV, audiobooks, the Now
Playing list and the EQ) are not in this core yet: ticket 0229 ports them with their tests.

The About screen's Version row reads "RainbOS <version>" in place of Apple's 1.4.1. rainbos-tools' release.py passes
the release's version with --version; a developer build without it reads "RainbOS dev". The version is part of the
core, so cores built with different versions differ.
"""

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import MODEL, REPO, SDK  # noqa: E402, puts rainbos-tools on sys.path
from models import model  # noqa: E402
from toolchain import CFLAGS, check_instructions, run, symbols  # noqa: E402

# osos's length, 0x33ec40, plus 12, as the 4G mono's core sits 12 bytes past its osos.
BASE = 0x33EC4C
# Apple's Firmware-7.2.6.1, from the model table in rainbos-tools: its SHA-256 and where Apple's code image is in it
# (image offset 0 is file offset 0x4600).
STOCK_SHA256 = model(MODEL).stock_sha256
STOCK_IMAGE_AT = model(MODEL).image_at
STOCK_IMAGE_LEN = model(MODEL).image_len

# Each hook site: image offset, the stock instruction there, the stub, and how the site enters it. A `bl` stub
# runs the instruction it replaces and returns after the site; a `b` stub replaces the path from the site on.
HOOKS = [
    (0x0CC018, 0xE1A04000, "hook_boot", "bl"),    # mov r4, r0: the database parse driver, after its push
    (0x0B0F44, 0xE28D0064, "hook_import", "bl"),  # add r0, sp, #0x64: the importer's normal exit
    (0x078F8C, 0xE5954020, "hook_event", "bl"),   # ldr r4, [r5, #0x20]: the interface task's event loop
    (0x08FC08, 0xE3A01360, "hook_lookup", "b"),   # mov r1, #0x80000001: the global lookup's not-found exit
    (0x071C54, 0xE59D0004, "hook_resource", "bl"),  # ldr r0, [sp, #4]: the resource lookup's exit
    (0x0D8B30, 0xE1A04000, "hook_artists_recount", "bl"),  # mov r4, r0: Apple's Artists count, after its push
    (0x072C80, 0xE3A020FF, "hook_about_version", "bl"),  # mov r2, #0xff: About's version text has been formatted
    (0x10CB18, 0xE1A04000, "hook_dsp_out", "bl"),  # mov r4, r0: the DSP chain has run the EQ on an output slot
    (0x0B4FB0, 0xE1A04000, "hook_unmount", "bl"),  # mov r4, r0: disk mode is about to unmount the data volume
    (0x0ABA60, 0xE92D40FE, "hook_hold", "b"),  # push {r1-r7, lr}: Apple's hold-Select add, which opens Options
    # Apple's exception vectors, on both cores (ticket 0098, crash.S): each `b` to Apple's handler, which reboots on
    # the CPU and stops the COP, becomes a `b` to the crash screen's entry. 1.4.1's handlers are where 3.1.1's are.
    (0x000004, 0xEA000066, "crash_undef", "b"),     # b 0x1a4: undefined instruction
    (0x00000C, 0xEA00006A, "crash_prefetch", "b"),  # b 0x1bc: prefetch abort
    (0x000010, 0xEA00006F, "crash_data", "b"),      # b 0x1d4: data abort
]
# What the About screen calls a core built without a release's version, and the versions that fit beside the label
# "Version" on the mini's 138-pixel row: 3 characters, where the 4G's row holds 4.
DEV_VERSION = "dev"
VERSION_RE = re.compile(r"[0-9A-Za-z.\-]{1,3}")


def branch(site, target, link):
    off = (target - (site + 8)) >> 2
    if not -(1 << 23) <= off < (1 << 23):
        sys.exit(f"{target:#x} is out of branch range from {site:#x}")
    return (0xEB000000 if link else 0xEA000000) | (off & 0xFFFFFF)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stock", type=Path, help="Apple's Firmware-7.2.6.1, to check the hook sites against")
    ap.add_argument("--version", default=DEV_VERSION,
                    help=f"the release's version, which About shows; {DEV_VERSION!r} when not a release")
    ap.add_argument("--out", type=Path, default=REPO / "build" / "core")
    a = ap.parse_args()
    if not VERSION_RE.fullmatch(a.version):
        sys.exit(f"--version {a.version!r}: up to 3 letters, digits, dots and hyphens, so the About row keeps "
                 "its label whole on the mini's screen")
    out = a.out
    out.mkdir(parents=True, exist_ok=True)

    run(["clang", *CFLAGS, "-I", SDK, f'-DRAINBOS_VERSION="{a.version}"', "-c", HERE / "core.c", "-o", out / "core.o"])
    run(["clang", *CFLAGS, "-I", SDK, "-c", HERE / "list.c", "-o", out / "list.o"])
    run(["clang", *CFLAGS, "-I", SDK, "-c", HERE / "audio.c", "-o", out / "audio.o"])
    run(["clang", *CFLAGS, "-I", SDK, f'-DRAINBOS_VERSION="{a.version}"', "-c", HERE / "crash.c", "-o", out / "crash.o"])
    run(["clang", "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-c", HERE / "crash.S", "-o", out / "crash_s.o"])
    run(["clang", "--target=arm-none-eabi", "-mcpu=arm7tdmi", "-marm", "-c", HERE / "hooks.S", "-o", out / "hooks.o"])
    elf = out / "core.elf"
    run(["ld.lld", "-T", HERE / "core.ld", "-L", SDK, "--gc-sections", "-Map", out / "core.map",
         "-e", "hook_boot", *(f"--undefined={stub}" for _, _, stub, _ in HOOKS),
         "-o", elf, out / "hooks.o", out / "core.o", out / "list.o", out / "crash.o", out / "crash_s.o",
         out / "audio.o"])
    syms = symbols(elf)
    check_instructions(elf, syms)

    blob_path = out / "core.bin"
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", "-j", ".rodata", "-j", ".data", elf, blob_path])
    # objcopy stops at the last loaded byte; the link's end includes the alignment after it.
    blob = blob_path.read_bytes()
    blob += bytes(syms["__image_end"] - BASE - len(blob))
    if syms["__image_start"] != BASE or len(blob) != syms["__image_end"] - BASE:
        sys.exit(f"the image is {len(blob):#x} bytes but the link says {syms['__image_end'] - BASE:#x}")

    stock = None
    if a.stock:
        raw = a.stock.read_bytes()
        if hashlib.sha256(raw).hexdigest() != STOCK_SHA256:
            sys.exit(f"{a.stock} is not Apple's Firmware-7.2.6.1")
        stock = raw[STOCK_IMAGE_AT:STOCK_IMAGE_AT + STOCK_IMAGE_LEN]

    writes = [{"image": "osos", "offset": f"{BASE:#x}", "data": blob.hex(), "expect": "new"}]
    for site, expected, stub, how in HOOKS:
        if f"{stub}_displaced" in syms:
            at = syms[f"{stub}_displaced"] - BASE
            (displaced,) = struct.unpack_from("<I", blob, at)
            if displaced != expected:
                sys.exit(f"{stub} runs {displaced:#010x} in place of the {expected:#010x} it replaces at {site:#x}")
        old = struct.pack("<I", expected)
        if stock is not None and stock[site:site + 4] != old:
            sys.exit(f"the stock binary does not hold {expected:#010x} at {site:#x}")
        writes.append({
            "image": "osos",
            "offset": f"{site:#x}",
            "data": struct.pack("<I", branch(site, syms[stub], how == "bl")).hex(),
            "expect_sha256": hashlib.sha256(old).hexdigest(),
        })

    patch = {
        "format": 1,
        "name": "RainbOS mini core",
        "description": "Safe-boot check, heap report in RainbOS\\heap.txt, the extension loader, which loads "
                       "RainbOS\\ext\\*.rbx and logs to RainbOS\\load.txt, extension strings, menu items, lists, "
                       "options and audio stages, the crash screen, and About's Version row reading "
                       f"\"RainbOS {a.version}\" (ticket 0228).",
        "stock_sha256": STOCK_SHA256,
        "writes": writes,
    }
    (out / "rainbos-core.json").write_text(json.dumps(patch, indent=2) + "\n")
    end = syms["__noinit_end"]
    print(f"core: {len(blob)} bytes at {BASE:#x}..{BASE + len(blob):#x}, RAM to {end:#x} of 0x390000")
    print(f"osos grows by {BASE + len(blob) - STOCK_IMAGE_LEN} bytes; hooks: "
          + ", ".join(f"{site:#x} -> {stub} {syms[stub]:#x}" for site, _, stub, _ in HOOKS))
    print(f"wrote {out / 'rainbos-core.json'}")


if __name__ == "__main__":
    main()
