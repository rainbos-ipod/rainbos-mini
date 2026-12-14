#!/usr/bin/env python3
"""The core's two shuffle fixes on the iPod mini 2G in rainbow-emu (the 4G's ticket 0083, on 1.4.1 in ticket 0229).

    python3 core/test_shuffle.py

Builds the core and a firmware area with it (core/area.py), and a 40-track testlib library with audio: four albums
of 8, 10, 10 and 12 tracks. rainbow-emu's break_log example drives stock 1.4.1 and the core through Settings >
Shuffle and Shuffle Songs, and logs the play list twice: as the shuffle 0x4a0a8 starts (r4 at 0x4a108) and as
0xc996c gets it back (r0 at 0xc99ec), each its count at + 0xc and its 40 track pointers from + 0x10. Each run sets
the random state at 0x104198a8 to 0x1e3779b1, seeded, after the presses, as the 4G's runs do, so each shuffle is
the same every time. The runs, each on stock and on the core:

- songs and albums: Shuffle set to Songs, and to Albums.
- mix: Shuffle set to Albums, with Apple's hidden mode, the settings byte + 0x93 that no menu sets, set to 1 as
  0xc99dc reads it: Bug 3's album shuffle, the one Album Mix uses on the 4G.
- seed0: Shuffle set to Songs, with the seed read 0x5d0 made to answer 0 before boot and no state set: Bug 2.

Needs what test_e2e.py needs and break_log: build it in rainbow-emu with `cargo build --release --example
break_log`, or name it with RAINBOW_BREAK_LOG. Everything it writes goes under build/shuffle.
"""

import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import BREAK_LOG, EMU_MODEL, REPO, STOCK, TESTLIB  # noqa: E402
from test_e2e import run  # noqa: E402
import area  # noqa: E402

WORK = REPO / "build/shuffle"
TRACKS = 40
SOURCE_AT, PLAYED_AT = 0x4A108, 0xC99EC
# 0xc99dc, ldrb r3, [r0, #0x93], reads the hidden mode from the settings object in r0. The word at + 0x90 holds
# + 0x92, Shuffle (2, Albums), and + 0x93 in its top byte; + 0x90 and + 0x91 read 0 in these runs.
MODE_READ = 0xC99DC
MIX = f"--break {MODE_READ:#x} --set {MODE_READ:#x}:r0:0x90:0x01020000"
# The random state 0x1e3779b1 and the stock seeded flag after it.
STATE = "--do poke:0x104198a8:b179371e01000000"
# The seed read, 0x5d0, answers 0: mov r0, #0; mov pc, lr, written through SDRAM's window before the first step.
SEED_ZERO = "--do poke:0x100005d0:0000a0e30ef0a0e1"


def steps(shuffle, before="", after=STATE):
    """Choose English and Settings, go down to Shuffle and press Select `shuffle` times (1 Songs, 2 Albums), then
    back to the main menu, down one row to Shuffle Songs, and choose it with the breakpoints armed."""
    return (f"{before} --do wait:12000 --do press:select --do wait:1000 --do turn:14 --do press:select --do wait:1000 "
            "--do turn:10 --do wait:500 " + "--do press:select --do wait:500 " * shuffle
            + f"{after} --do press:menu --do wait:500 --do turn:9 --do arm --do press:select --do wait:2000").split()


RUNS = {
    "songs": steps(1),
    "albums": steps(2),
    "mix": steps(2) + MIX.split(),
    "seed0": steps(1, before=SEED_ZERO, after=""),
}


def lists(log):
    """The source list and the played list a break_log log shows, each its count and its track pointers."""
    out, want = {}, None
    for line in log.splitlines():
        if line.startswith("hit "):
            pc = int(line.split("pc=")[1].split()[0], 16)
            want = {SOURCE_AT: ("source", "[r4"), PLAYED_AT: ("played", "[r0")}.get(pc)
        elif want and line.strip().startswith(want[1]):
            words = [int(w, 16) for w in line.split(":", 1)[1].split()]
            out.setdefault(want[0], (words[0], words[1:1 + words[0]]))
            want = None
    return out


class ShuffleInEmulator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (STOCK, BREAK_LOG, TESTLIB):
            if not p.exists():
                raise unittest.SkipTest(f"{p} is missing; see the docstring")
        WORK.mkdir(parents=True, exist_ok=True)
        run(sys.executable, HERE / "build.py", "--stock", STOCK, "--out", WORK / "core")
        core_area = WORK / "area.bin"
        core_area.write_bytes(area.from_files(STOCK, WORK / "core/rainbos-core.json"))
        disk = WORK / f"lib{TRACKS}.img"
        run(TESTLIB, "--tracks", TRACKS, "--audio", "--out", disk)
        firmware = {"stock": STOCK, "core": core_area}

        def probe(job):
            name, fw = job
            mem = ["--mem", "r4:0xc:41", "--mem", "r0:0xc:41"]
            r = subprocess.run([str(BREAK_LOG), *EMU_MODEL, "--firmware", str(firmware[fw]), "--disk", str(disk),
                                "--max", "20", "--break", f"{SOURCE_AT:#x}", "--break", f"{PLAYED_AT:#x}", *mem,
                                *RUNS[name]], capture_output=True, text=True)
            (WORK / f"{name}-{fw}.log").write_text(r.stdout + r.stderr)
            return job, lists(r.stdout)

        with ThreadPoolExecutor(os.cpu_count()) as pool:
            cls.lists = dict(pool.map(probe, [(name, fw) for name in RUNS for fw in firmware]))

    def play(self, name, fw):
        got = self.lists[name, fw]
        log = WORK / f"{name}-{fw}.log"
        self.assertIn("source", got, f"no source list; see {log}")
        self.assertIn("played", got, f"no played list; see {log}")
        (n, source), (m, played) = got["source"], got["played"]
        self.assertEqual((n, m, len(set(source))), (TRACKS, TRACKS, TRACKS), log)
        return source, played

    def test_album_shuffle_loses_songs_on_stock_and_plays_each_once_with_the_core(self):
        source, played = self.play("mix", "stock")
        # With this state the unfixed inner shuffle plays 32 distinct tracks of 40, as on the 4G's 3.1.1.
        self.assertEqual(len(set(played)), 32)
        source, played = self.play("mix", "core")
        self.assertEqual(sorted(played), sorted(source))
        self.assertNotEqual(played, source)

    def test_a_seed_of_zero_plays_a_word_past_the_list_on_stock_and_every_song_once_with_the_core(self):
        source, played = self.play("seed0", "stock")
        self.assertEqual(len([t for t in played if t not in source]), 1)
        source, played = self.play("seed0", "core")
        self.assertEqual(sorted(played), sorted(source))
        self.assertNotEqual(played, source)

    def test_songs_and_albums_shuffle_as_stock_does(self):
        for name in ("songs", "albums"):
            self.assertEqual(self.play(name, "core"), self.play(name, "stock"), name)
            source, played = self.play(name, "core")
            self.assertEqual(sorted(played), sorted(source), name)
            self.assertNotEqual(played, source, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
