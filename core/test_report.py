#!/usr/bin/env python3
"""The core's report during playback, on battery, on the iPod mini 2G in rainbow-emu.

    python3 core/test_report.py

Builds the core and a firmware area with it, and a testlib disk of eight 2-second WAV tones with RainbOS/hello.txt,
so the core writes its report. One run on battery plays the album from Songs, pauses it with Play at or just after
the report's tick at 20 s, and resumes it a second later. It records the audio and logs when Apple
powers the disk on and off.

The 4G's ticket 0077 found the report stopping the player here: the tick's write hung the interface task, so the
pause was lost, and on the gapless album the next track never started. The cause was rainbow-emu's drive, which raised
an interrupt at the start of a DMA write; Apple's driver took it for the end of the five-sector Preferences save and
left the drive waiting for data, so the next disk access, the report's, hung. With the drive fixed, the core still
must not power the disk on for a report while music plays: on the player that is a spin-up with keys and the music
tick waiting. The checks: every track plays, the pause and the resume are honoured, the 20 s sample is written
with no error, once Apple powers the disk off no report powers it on while the music plays, and a sample taken
meanwhile is written once the music has stopped.

Needs what core/test_e2e.py needs, found the same way by core/paths.py. Everything it writes goes under
build/report.
"""

import shutil
import struct
import subprocess
import sys
import unittest

from paths import EMU, EMU_MODEL, REPO, STOCK, TESTLIB
from test_e2e import HELLO, HERE, run, samples
import area

WORK = REPO / "build/report"
TRACKS = 8
SECONDS = 2
RATE = 44100
# Apple's disk power switch 0x105e58: its power-on branch and its power-off branch, 3.1.1's 0x10efa0 and 0x10f004.
POWER_ON = 0x105E8C
POWER_OFF = 0x105EF0
# English, then Music, then Songs, then the first song at about 16.8 s. Play is pressed at 20.3 s, so the tick due at
# 20.05 s and its write come with the press or just before it; then Play again a second later. Without the WAV fix
# (ticket 0228's core) the press is the first event after the tick is due; with it, a playback event at 20.047 s
# brings the tick 0.25 s before the press, while its write may still hold the interface task.
SCRIPT = (f"probe-define x 0x40000000 w32\nprobe-at {POWER_ON:#x} x\nprobe-at {POWER_OFF:#x} x\n"
          "wait 12s\npress select\nwait 2s\npress select\nwait 1s\nturn 19\nwait 300ms\npress select\nwait 1s\n"
          "record play.wav\npress select\nwait 3400ms\nlog pause\npress play\nwait 1000ms\nlog resume\npress play\n"
          "wait 14s\nrecord-stop\nwait 20s\n")


def sound(path):
    """The recording as runs of sound and silence, 10 ms at a time: (sounding, start s, end s)."""
    data = path.read_bytes()
    at = data.index(b"data") + 8
    frames = [abs(left) + abs(right) for left, right in
              struct.iter_unpack("<hh", data[at:at + (len(data) - at) // 4 * 4])]
    step = RATE // 100
    runs = []
    for i in range(0, len(frames), step):
        loud = max(frames[i:i + step]) > 100
        if runs and runs[-1][0] == loud:
            runs[-1][2] = (i + step) / RATE
        else:
            runs.append([loud, i / RATE, (i + step) / RATE])
    return [tuple(r) for r in runs]


def log_times(log, text):
    return [float(line.split("steps")[1].split()[0]) for line in log.splitlines() if text in line]


class ReportDuringPlayback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for p in (STOCK, EMU, TESTLIB):
            if not p.exists():
                raise unittest.SkipTest(f"{p} is missing; see core/test_e2e.py")
        WORK.mkdir(parents=True, exist_ok=True)
        run(sys.executable, HERE / "build.py", "--stock", STOCK, "--out", WORK / "core")
        area_bin = WORK / "area.bin"
        area_bin.write_bytes(area.from_files(STOCK, WORK / "core/rainbos-core.json"))
        (WORK / "hello.txt").write_bytes(HELLO)
        disk = WORK / "tones.img"
        run(TESTLIB, "--tracks", TRACKS, "--tone", 441, "--seconds", SECONDS,
            "--add", f"RainbOS/hello.txt={WORK / 'hello.txt'}", "--out", disk)
        (WORK / "play.txt").write_text(SCRIPT)
        out = WORK / "play"
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir()
        saved = WORK / "play.img"
        r = subprocess.run([str(EMU), *EMU_MODEL, "--firmware", str(area_bin), "--disk", str(disk), "--quiet",
                            "--power", "battery", "--script", str(WORK / "play.txt"), "--out", str(out),
                            "--save-disk", str(saved)], capture_output=True, text=True)
        cls.log = r.stdout + r.stderr + (out / "run.log").read_text()
        cls.runs = sound(out / "play.wav")
        cls.report = run(TESTLIB, "cat", saved, "RainbOS/heap.txt")
        (cls.pause,) = log_times(cls.log, "] pause")
        (cls.resume,) = log_times(cls.log, "] resume")
        # The recording starts at the press that plays the first song, 3.4 s before the pause.
        cls.start = cls.pause - 3.4

    def test_the_run_finishes_its_script(self):
        self.assertIn("end of script", self.log)

    def test_every_track_plays(self):
        sounding = sum(end - start for loud, start, end in self.runs if loud)
        self.assertGreater(sounding, TRACKS * SECONDS - 0.5, self.runs)

    def test_the_pause_pressed_at_the_reports_tick_is_honoured_and_so_is_the_resume(self):
        pause, resume = self.pause - self.start, self.resume - self.start
        gaps = [(start, end) for loud, start, end in self.runs if not loud and end - start > 0.5]
        self.assertTrue(any(pause < start < pause + 0.4 and end > resume for start, end in gaps), self.runs)
        self.assertTrue(any(loud and start < resume + 0.5 < end for loud, start, end in self.runs), self.runs)

    def test_the_sample_taken_at_the_press_is_written_without_error(self):
        ticks = [s for s in samples(self.report) if s["event"] == "tick"]
        self.assertTrue(any(-300 < int(s["ms"]) - self.pause * 1000 < 100 for s in ticks), self.report)
        self.assertTrue(all(s["write_errors"] == "0" for s in ticks), self.report)

    def test_no_report_powers_the_disk_on_while_the_music_plays(self):
        off = [t for t in log_times(self.log, f"at {POWER_OFF:#010x}") if t > self.start]
        on = log_times(self.log, f"at {POWER_ON:#010x}")
        music_end = self.start + max(end for loud, start, end in self.runs if loud)
        self.assertTrue(off and off[0] < music_end, self.log)
        self.assertEqual([t for t in on if off[0] < t < music_end], [])

    def test_a_sample_taken_while_the_disk_was_off_is_written_once_the_music_has_stopped(self):
        off = min(t for t in log_times(self.log, f"at {POWER_OFF:#010x}") if t > self.start)
        music_end = self.start + max(end for loud, start, end in self.runs if loud)
        ticks = [int(s["ms"]) for s in samples(self.report) if s["event"] == "tick"]
        self.assertTrue(any(off * 1000 < ms < music_end * 1000 for ms in ticks), self.report)

if __name__ == "__main__":
    unittest.main()
