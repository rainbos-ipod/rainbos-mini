# 0229 EQ cost

`probe/` builds `eq-cost`, which runs a rainbow-emu script on a firmware area and then counts the instructions each
core retires over a stretch of virtual time. `core/test_eq_speed.py` uses it to compare the core's fast EQ with
Apple's on the mini, as rainbos-4g's `research/0048-audio-path` probe does on the 4G mono, which cannot run the mini.

```sh
cd probe && cargo build --release
target/release/eq-cost --model mini2g --firmware area.bin --disk long.img --script walk.txt --out run \
    --measure-ms 5000
```

It builds against rainbow-emu at a committed revision, so work in progress on the emulator does not change it.
Nothing here holds Apple's bytes.

Measured in ticket 0229, 5 s of a 1 kHz tone at 44.1 kHz, CPU instructions a second:

| Preset | Software stages | Apple's EQ | The core's | Saved |
|---|---|---|---|---|
| Off | 0 | 1.28 M | 1.28 M | 0 |
| Bass Booster | 1 | 3.81 M | 2.79 M | 1.02 M |
| Classical | 3 | 6.33 M | 4.66 M | 1.67 M |
| R & B | 3 | 6.34 M | 4.68 M | 1.66 M |
