#!/usr/bin/env python3
"""The EQ pre-cut and the WAV fix on the iPod mini 2G in rainbow-emu, recorded at the I2S output (the 4G's tickets
0069 and 0077, on 1.4.1 in ticket 0229).

    python3 core/test_eq.py

Builds the core, builds a firmware area with it (core/area.py), and boots stock 1.4.1 and the core in rainbow-emu's
mini 2G on testlib disks whose songs are 100 Hz, 1 kHz and 10 kHz sines at -6 dBFS. Each run chooses one row of
Settings > EQ, plays the first song and records 4 s of what the I2S output plays with rainbow-emu's `record`. Each
stock run at 1 kHz then waits for GDB, and the test reads Apple's EQ block out of fast RAM: the filters 1.4.1 runs
for that preset. The test compares the recordings: clipped samples, sample-for-sample equality, and the level at
each frequency against the gain of the filters in the block.

The 4G's test computes the gain from the 4G's filter records in the image. 1.4.1 holds that table too (image
0x318704), but plays its presets through another, of software filters only: 0x14ab38 stores the table data
0x103925c0 (image 0x317e6c) in 0x1041ac48 on a mini, whose hardware ID 0x1058bc maps to 1, and the 4G's table only
when it maps to 2 (ticket 0230). So Bass Booster, a codec record on the 4G, is a software shelf on the mini, and
Acoustic plays 4.2 dB more at 100 Hz than the 4G's records give. The block holds what 1.4.1 actually runs, and its
gain matches the stock recordings to 0.05 dB wherever stock does not clip.

Needs what test_e2e.py needs. Runs in parallel, one per processor; it takes about four minutes. Everything it
writes goes under build/eq.
"""

import cmath
import math
import os
import shutil
import struct
import subprocess
import sys
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import EMU, EMU_MODEL, REPO, STOCK, TESTLIB  # noqa: E402
from test_crash import Gdb, free_port  # noqa: E402
import area  # noqa: E402

WORK = REPO / "build/eq"
TONES = (100, 1000, 10000)
FULL_SCALE = (-32768, 32767)
# testlib's songs are 1 s long and start with a zero sample, which songs() does not count; Apple's WAV decoder
# reads 1,152 frames a slot.
SONG_FRAMES = 44100 - 1
WAV_SLOT_FRAMES = 1152

# Settings > EQ, row 0 Off, then the 22 presets in the order Apple keeps them, which is the menu's.
PRESETS = ["Acoustic", "Bass Booster", "Bass Reducer", "Classical", "Dance", "Deep", "Electronic", "Flat", "Hip Hop",
           "Jazz", "Latin", "Loudness", "Lounge", "Piano", "Pop", "R & B", "Rock", "Small Speakers", "Spoken Word",
           "Treble Booster", "Treble Reducer", "Vocal Booster"]
OFF, DANCE, RNB = 0, PRESETS.index("Dance") + 1, PRESETS.index("R & B") + 1

# Apple's EQ block in 1.4.1's fast RAM (docs/research/mini-2g-core-address-map.md, and eq.c): lock, ready, one flag a
# stage (1 for a software biquad), then the five stages at 44.1 kHz, each b0 b1 b2 -a1 -a2 in Q24.
EQ_BLOCK = 0x40001190
EQ_STAGES = 5
EQ_BLOCK_BYTES = 0x1C + 4 * 5 * EQ_STAGES


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"{' '.join(map(str, cmd))} failed:\n{r.stdout}{r.stderr}")
    return r.stdout


def eq_script(row):
    """Choose English, then Settings > EQ, its seventh row, and its row `row`; back to Music > Songs; record the first
    song."""
    turns = "turn 5\nwait 300ms\n" * row
    return ("wait 12s\npress select\nwait 1s\nturn 14\nwait 300ms\npress select\nwait 1s\nturn 30\nwait 300ms\n"
            "press select\nwait 1s\n" + turns + "screenshot eq.png\npress select\nwait 1s\npress menu\nwait 1s\n"
            "press menu\nwait 1s\nturn -20\nwait 300ms\npress select\nwait 1s\nturn 15\nwait 300ms\npress select\n"
            "wait 1s\nrecord out.wav\npress select\nwait 4s\nrecord-stop\n")


def frames(path):
    with wave.open(str(path)) as w:
        n = w.getnframes()
        s = struct.unpack(f"<{2 * n}h", w.readframes(n))
    return list(zip(s[0::2], s[1::2]))


def audio(fr):
    """The recording from its first sound on."""
    start = next((i for i, f in enumerate(fr) if f != (0, 0)), len(fr))
    return fr[start:]


def level_db(fr):
    """RMS of the left channel over 0.1 s to 0.9 s of the first song, in dB of full scale."""
    seg = [f[0] for f in audio(fr)[4410:39690]]
    return 20 * math.log10(math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768)


def clipped(fr):
    return sum(1 for f in fr for x in f if x in FULL_SCALE)


def songs(fr, gap=64):
    """The recording cut at each silence of `gap` frames or more, the gaps between songs."""
    out, cur, zeros = [], [], 0
    for f in fr:
        if f == (0, 0):
            zeros += 1
            continue
        if zeros >= gap and cur:
            out.append(cur)
            cur = []
        elif cur:
            cur += [(0, 0)] * zeros
        zeros = 0
        cur.append(f)
    if cur:
        out.append(cur)
    return out


class Block:
    """The software stages of one of Apple's EQ blocks, as read from fast RAM."""

    def __init__(self, data):
        words = struct.unpack_from(f"<{2 + EQ_STAGES + 5 * EQ_STAGES}i", data)
        flags, coef = words[2:2 + EQ_STAGES], words[2 + EQ_STAGES:]
        self.ready = words[1]
        self.biquads = [[x / (1 << 24) for x in coef[5 * i:5 * i + 5]] for i in range(EQ_STAGES) if flags[i] == 1]

    def gain_db(self, hz):
        """What the stages do to a tone at `hz`, at 44.1 kHz."""
        z = cmath.exp(-2j * math.pi * hz / 44100)
        return sum(20 * math.log10(abs((b0 + b1 * z + b2 * z * z) / (1 - na1 * z - na2 * z * z)))
                   for b0, b1, b2, na1, na2 in self.biquads)

    def peak_db(self):
        if not self.biquads:
            return 0.0
        return max(self.gain_db(hz) for hz in range(10, 22050, 5))


class EqInEmulator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (STOCK, EMU, TESTLIB):
            if not p.exists():
                raise unittest.SkipTest(f"{p} is missing; see test_e2e.py's docstring")
        WORK.mkdir(parents=True, exist_ok=True)
        run(sys.executable, HERE / "build.py", "--stock", STOCK, "--out", WORK / "core")
        core_area = WORK / "area.bin"
        core_area.write_bytes(area.from_files(STOCK, WORK / "core/rainbos-core.json"))
        for hz in TONES:
            run(TESTLIB, "--tracks", 5, "--tone", hz, "--out", WORK / f"tone{hz}.img")

        firmware = {"stock": STOCK, "core": core_area}
        jobs = [(fw, row, hz) for fw in firmware for row in range(len(PRESETS) + 1) for hz in TONES]
        cls.blocks = {}

        def record(job):
            fw, row, hz = job
            name = f"{fw}-{row}-{hz}"
            out = WORK / name
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir()
            read_block = fw == "stock" and hz == 1000
            port = free_port() if read_block else None
            (out / "script.txt").write_text(eq_script(row) + (f"gdb {port}\n" if read_block else ""))
            p = subprocess.Popen([str(EMU), *EMU_MODEL, "--firmware", str(firmware[fw]), "--disk",
                                  str(WORK / f"tone{hz}.img"), "--quiet", "--script", str(out / "script.txt"),
                                  "--out", str(out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if read_block:
                try:
                    gdb = Gdb(port, p)
                    cls.blocks[row] = Block(gdb.read(EQ_BLOCK, EQ_BLOCK_BYTES))
                    gdb.detach()
                except BaseException:
                    p.kill()
                    raise
            output = p.communicate()[0]
            wav = out / "out.wav"
            if not wav.exists():
                raise AssertionError(f"{name} recorded nothing:\n{output}")
            return job, frames(wav)

        with ThreadPoolExecutor(os.cpu_count()) as pool:
            cls.wav = dict(pool.map(record, jobs))

    def gain(self, fw, row):
        return {hz: level_db(self.wav[fw, row, hz]) - level_db(self.wav["stock", OFF, hz]) for hz in TONES}

    def test_loud_tracks_clip_under_dance_and_r_and_b_on_stock_and_not_with_the_core(self):
        for row in (DANCE, RNB):
            self.assertGreater(clipped(self.wav["stock", row, 100]), 10_000, PRESETS[row - 1])
            self.assertEqual(clipped(self.wav["core", row, 100]), 0, PRESETS[row - 1])

    def test_with_eq_off_the_core_plays_what_stock_plays_and_the_end_stock_loses(self):
        # The core's other work moves where each song starts by a few ms, and its longer songs meet Apple's 500 ms
        # music tick at other times, so the gaps differ: compare song by song, as far as both recordings go. Stock
        # stops each WAV song one slot, 1,152 frames, short of its end; the core's WAV fix plays them.
        for hz in TONES:
            stock, core = songs(self.wav["stock", OFF, hz]), songs(self.wav["core", OFF, hz])
            both = min(len(stock), len(core))
            self.assertGreaterEqual(both, 3, hz)
            for i, (s, c) in enumerate(zip(stock[:both], core[:both])):
                last = i == len(stock) - 1 or i == len(core) - 1
                n = min(len(s), len(c)) if last else len(s)
                self.assertGreater(n, 0, (hz, i))
                self.assertTrue(c[:n] == s[:n], f"song {i + 1} of the {hz} Hz disk differs")
                if not last:
                    self.assertEqual(len(s), SONG_FRAMES - WAV_SLOT_FRAMES, (hz, i))
                    self.assertEqual(len(c), SONG_FRAMES, (hz, i))

    def test_apples_eq_blocks_give_what_stock_plays(self):
        for row, name in enumerate(PRESETS, 1):
            block = self.blocks[row]
            # Flat has no stage, and Apple leaves its block not ready.
            self.assertEqual(block.ready, 1 if block.biquads else 0, name)
            gain = self.gain("stock", row)
            for hz in TONES:
                # A tone that clips on stock plays quieter than its filters make it.
                if clipped(self.wav["stock", row, hz]):
                    continue
                self.assertAlmostEqual(gain[hz], block.gain_db(hz), delta=0.05, msg=(name, hz))

    def test_every_preset_keeps_its_shape_lowered_by_its_peak_and_nothing_clips(self):
        for row, name in enumerate(PRESETS, 1):
            block = self.blocks[row]
            cut = max(block.peak_db(), 0)
            gain = self.gain("core", row)
            for hz in TONES:
                expected = block.gain_db(hz)
                self.assertEqual(clipped(self.wav["core", row, hz]), 0, (name, hz))
                # The shape: each tone against 1 kHz, as the block gives it.
                self.assertAlmostEqual(gain[hz] - gain[1000], expected - block.gain_db(1000), delta=0.05,
                                       msg=(name, hz))
                # The level: lowered by the software stages' peak and up to 0.2 dB more, or untouched without a boost.
                self.assertLessEqual(gain[hz], expected - cut + 0.02, (name, hz))
                self.assertGreaterEqual(gain[hz], expected - cut - (0.2 if cut else 0.02), (name, hz))


if __name__ == "__main__":
    unittest.main(verbosity=2)
