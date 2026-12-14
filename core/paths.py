"""Where the builds and tests find the shared tools, and where the tests find Apple's firmware for the iPod mini 2G
and the emulator. Each path can be overridden by its variable; Apple's firmware is never in this repository.
rainbos-tools and rainbow-emu are separate repositories, looked for beside this one.

Importing this puts rainbos-tools on sys.path, so core/build.py and the tests can import its modules: build_ext,
models and toolchain. RAINBOS_TOOLS names a checkout somewhere else.

RAINBOW_DISK_FORMAT picks the format of every disk testlib builds: fat32 (the default), an MBR and FAT32, or hfs, an
Apple partition map and HFS+ (rainbos-tools' testlib/README.md has the layouts). The mini's suites run on FAT32;
Mac-formatted minis are ticket 0189's."""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SDK = REPO / "sdk"
# The shared tools, rainbos-tools, by default checked out beside this repository.
TOOLS = Path(os.environ.get("RAINBOS_TOOLS", REPO.parent / "rainbos-tools")).expanduser().resolve()
if not (TOOLS / "build_ext.py").is_file():
    sys.exit(f"{TOOLS} is not rainbos-tools: check out https://github.com/rainbos-ipod/rainbos-tools beside this "
             "repository, or name it with RAINBOS_TOOLS")
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
# This repository's model, by its id in rainbos-tools' models.py.
MODEL = "ipod-mini-2g"
# The extension builder's command after the interpreter, building against this repository's sdk/:
# run(sys.executable, *BUILD_EXT, "--stock", STOCK, "--out", OUT, FOLDER).
BUILD_EXT = (TOOLS / "build_ext.py", "--model", MODEL, "--firmware", REPO)
HOME = Path.home()
STOCK = Path(os.environ.get("RAINBOW_STOCK", HOME / "ipod-research/mini-2g/stock/Firmware-7.2.6.1"))
EMU = Path(os.environ.get("RAINBOW_EMU", REPO.parent / "rainbow-emu/target/release/rainbow-emu"))
# rainbow-emu's break_log example, which logs registers and memory at breakpoints (cargo build --release --example
# break_log in rainbow-emu); test_shuffle.py reads the play lists with it.
BREAK_LOG = Path(os.environ.get("RAINBOW_BREAK_LOG",
                                REPO.parent / "rainbow-emu/target/release/examples/break_log"))
# rainbow-emu's options for this model: the mini 2G, its PP5022, panel and codec, at its default board revision.
EMU_MODEL = ("--model", "mini2g")
TESTLIB = TOOLS / "testlib/target/release/testlib"
HELLO = REPO / "extensions/hello"
# The format of testlib's disks, read by testlib itself; a test looks at it only where the formats differ.
DISK_FORMAT = os.environ.get("RAINBOW_DISK_FORMAT") or "fat32"
