#!/usr/bin/env python3
"""The core's faster EQ filter on the iPod mini 2G in rainbow-emu: the same samples as Apple's, for fewer CPU
instructions (the 4G's ticket 0069, amended 2026-12-06, on 1.4.1 in ticket 0229).

    python3 core/test_eq_speed.py

Builds the core and five firmware areas from one core build (core/area.py):

- fast: the whole core, whose EQ runs the core's filter passes from fast RAM;
- apple: the same patch without the fast EQ writes (build.FAST_EQ_OFFSETS), so Apple's EQ code runs;
- fallback: without the fast RAM writes only, so the core finds Apple's code where it wants its own, logs it, and
  runs its filter passes from SDRAM;
- fast-raw and apple-raw: fast and apple without the EQ pre-cut hook, so R & B clips and the clamp is exercised.

Each run chooses a row of Settings > EQ, plays the first song and records 3 s of the I2S output. The recordings of
each pair must be the same sample for sample, song by song. Then research/0229-eq-cost's probe counts the
instructions each core retires over 5 s of a 12 s song for fast and apple under R & B, Bass Booster and Classical,
and the fast EQ must cost the CPU less by the margins below. The 4G's five-band Custom EQ runs are left out: Custom
EQ is not built for the mini here. Needs what test_e2e.py needs and the probe, built with `cargo build --release` in
research/0229-eq-cost/probe or named with RAINBOW_EQ_COST; the counting part is skipped without it. Writes under
build/eq-speed.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
from paths import EMU, EMU_MODEL, REPO, STOCK, TESTLIB  # noqa: E402
from test_eq import clipped, eq_script, frames, songs  # noqa: E402
import area  # noqa: E402

WORK = REPO / "build/eq-speed"
PROBE = Path(os.environ.get("RAINBOW_EQ_COST", REPO / "research/0229-eq-cost/probe/target/release/eq-cost"))
PRECUT_HOOK = next(site for site, _, stub, _ in build.HOOKS if stub == "hook_eq_precut")
FAST_EQ = set(build.FAST_EQ_OFFSETS)
FAST_EQ_IRAM = set(build.FAST_EQ_IRAM_OFFSETS)

# Settings > EQ rows: 0 Off, 2 Bass Booster (one software stage on the mini), 4 Classical (three), 16 R & B (three).
OFF, BASS_BOOSTER, CLASSICAL, RNB = 0, 2, 4, 16
FALLBACK_LOG = "eq: fast RAM at 0x40000334 does not hold the core's filter passes; the EQ runs them from SDRAM"

# The least the fast EQ must save, in CPU instructions a second, at 44.1 kHz. Apple's EQ costs about 28 a frame to
# be on and 28 a frame a software stage (the 4G's ticket 0048); the fast passes about 21 a stage and nothing to be
# on. Measured on the mini: 1.65 M for R & B and Classical, 1.02 M for Bass Booster.
SAVING = {"rnb": 1.4e6, "classical": 1.4e6, "bass": 0.8e6}
MEASURED = (("rnb", RNB), ("classical", CLASSICAL), ("bass", BASS_BOOSTER))


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(f"{' '.join(map(str, cmd))} failed:\n{r.stdout}{r.stderr}")
    return r.stdout


def make_area(name, patch, drop):
    p = dict(patch, writes=[w for w in patch["writes"] if int(w["offset"], 16) not in drop])
    path = WORK / f"{name}.bin"
    path.write_bytes(area.build(STOCK.read_bytes(), [p]))
    return path


def measure_script(row):
    """eq_script's walk to Settings > EQ row `row` and the first song, which then plays 2 s before the count."""
    return eq_script(row).split("record out.wav")[0] + "press select\nwait 2s\n"


class FastEqInEmulator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (STOCK, EMU, TESTLIB):
            if not p.exists():
                raise unittest.SkipTest(f"{p} is missing; see test_e2e.py's docstring")
        WORK.mkdir(parents=True, exist_ok=True)
        run(sys.executable, HERE / "build.py", "--stock", STOCK, "--out", WORK / "core")
        patch = json.loads((WORK / "core/rainbos-core.json").read_text())
        cls.areas = {
            "fast": make_area("fast", patch, set()),
            "apple": make_area("apple", patch, FAST_EQ),
            "fallback": make_area("fallback", patch, FAST_EQ_IRAM),
            "fast-raw": make_area("fast-raw", patch, {PRECUT_HOOK}),
            "apple-raw": make_area("apple-raw", patch, FAST_EQ | {PRECUT_HOOK}),
        }
        # Any file in RainbOS gives the core the folder its load.txt goes in.
        (WORK / "hello.txt").write_bytes(b"hello\n")
        run(TESTLIB, "--tracks", 5, "--tone", 100, "--add", f"RainbOS/hello.txt={WORK / 'hello.txt'}",
            "--out", WORK / "tone100.img")

        jobs = [(fw, row) for fw in ("fast", "apple") for row in (OFF, BASS_BOOSTER, CLASSICAL, RNB)]
        jobs += [("fallback", RNB), ("fast-raw", RNB), ("apple-raw", RNB)]

        def record(job):
            fw, row = job
            out = WORK / f"{fw}-{row}"
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir()
            (out / "script.txt").write_text(eq_script(row))
            saved = out / "disk.img"
            r = subprocess.run([str(EMU), *EMU_MODEL, "--firmware", str(cls.areas[fw]), "--disk",
                                str(WORK / "tone100.img"), "--quiet", "--script", str(out / "script.txt"),
                                "--out", str(out), "--save-disk", str(saved)], capture_output=True, text=True)
            if not (out / "out.wav").exists():
                raise AssertionError(f"{out.name} recorded nothing:\n{r.stdout}{r.stderr}")
            log = subprocess.run([str(TESTLIB), "cat", str(saved), "RainbOS/load.txt"], capture_output=True, text=True)
            saved.unlink()
            return job, (frames(out / "out.wav"), log.stdout)

        with ThreadPoolExecutor(os.cpu_count()) as pool:
            cls.runs = dict(pool.map(record, jobs))

    def assert_same(self, a, b, what):
        """The two recordings play the same songs sample for sample, as far as both go."""
        sa, sb = songs(self.runs[a][0]), songs(self.runs[b][0])
        self.assertGreaterEqual(min(len(sa), len(sb)), 2, what)
        for i, (x, y) in enumerate(zip(sa[:2], sb[:2])):
            n = min(len(x), len(y)) if i == 1 else len(x)
            self.assertEqual(len(x[:n]), n, what)
            self.assertTrue(x[:n] == y[:n], f"{what}: song {i + 1} differs")

    def test_every_eq_setting_plays_the_same_samples_as_apples_eq(self):
        for row in (OFF, BASS_BOOSTER, CLASSICAL, RNB):
            self.assert_same(("fast", row), ("apple", row), f"row {row}")

    def test_clipping_is_clamped_exactly_as_apple_clamps_it(self):
        fast, apple = ("fast-raw", RNB), ("apple-raw", RNB)
        self.assertGreater(clipped(self.runs[fast][0]), 10_000)
        self.assert_same(fast, apple, "R & B without the pre-cut")

    def test_without_its_fast_ram_code_the_core_logs_it_and_filters_from_sdram(self):
        self.assertIn(FALLBACK_LOG, self.runs["fallback", RNB][1])
        self.assertNotIn(FALLBACK_LOG, self.runs["fast", RNB][1])
        self.assert_same(("fallback", RNB), ("apple", RNB), "fallback")


class FastEqCost(unittest.TestCase):
    """CPU instructions a second with the fast EQ and with Apple's, counted by research/0229-eq-cost's probe."""

    @classmethod
    def setUpClass(cls):
        if not PROBE.exists():
            raise unittest.SkipTest("needs research/0229-eq-cost's probe (cd research/0229-eq-cost/probe && "
                                    "cargo build --release)")
        if not hasattr(FastEqInEmulator, "areas"):
            FastEqInEmulator.setUpClass()
        areas = FastEqInEmulator.areas
        run(TESTLIB, "--tracks", 3, "--tone", 1000, "--seconds", 12, "--out", WORK / "long.img")

        def measure(job):
            fw, name, row = job
            out = WORK / f"measure-{fw}-{name}"
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir()
            (out / "script.txt").write_text(measure_script(row))
            text = run(PROBE, *EMU_MODEL, "--firmware", areas[fw], "--disk", WORK / "long.img", "--script",
                       out / "script.txt", "--out", out, "--measure-ms", 5000)
            cpu = int(re.search(r"cpu (\d+)", text).group(1))
            frames_played = int(re.search(r"i2s_frames (\d+)", text).group(1))
            return job, (cpu / 5, frames_played)

        jobs = [(fw, name, row) for fw in ("fast", "apple") for name, row in MEASURED]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            cls.cost = dict(pool.map(measure, jobs))
        for (fw, name, _), (ips, n) in sorted(cls.cost.items()):
            print(f"{fw:5} {name:9} {ips / 1e6:6.2f} M instructions/s, {n} frames", file=sys.stderr)

    def test_the_output_plays_every_frame(self):
        for job, (_, n) in self.cost.items():
            self.assertEqual(n, 5 * 44100, job)

    def test_the_fast_eq_costs_the_cpu_less(self):
        for name, row in MEASURED:
            saved = self.cost["apple", name, row][0] - self.cost["fast", name, row][0]
            self.assertGreater(saved, SAVING[name], name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
