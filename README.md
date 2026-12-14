# RainbOS mini

RainbOS is firmware for the iPod mini 2nd generation. It keeps Apple's own software for that iPod, version 1.4.1, so
the menus, syncing and playback you know stay the same, and lets you add the features you want, each one a file you
can add or remove without rewriting the iPod's software again.

This is the first release's groundwork: RainbOS mini 0.1 runs in the emulator, and no one has installed it on a mini
yet. The installer takes a mini from ticket 0184 on.

## In every install

- **Safe start.** To run RainbOS with no features, hold Menu and Play from the reset until the menu shows. About then
  reads Safe start.
- **A crash screen.** If a feature crashes, the iPod names it and leaves it out at the next start, instead of
  restarting over and over.
- **About** reads RainbOS and its version, such as RainbOS 0.1, where Apple's says 1.4.1.

- **Fixes for Apple's bugs**, the 4G mono's, each found in 1.4.1 too (ticket 0229):
  - Shuffle by album no longer plays some songs twice and loses others, and a timer read of 0 at start-up no longer
    makes shuffle play a word past the end of the list.
  - WAV tracks play to their end; Apple stops each one 1,152 frames, 26 ms, early.
  - The EQ presets no longer clip: each preset that boosts is lowered by its peak, and the EQ costs the CPU about
    1.6 million fewer instructions a second.
  - Long audiobooks: books with a version 1 `mdhd` play, seeks and bookmarks land where they should, chapter times
    are right at any timescale, Next reaches chapters past the 127th, and a book resumed near its end plays to it.
  - The Now Playing list costs 20 bytes a track less in Shuffle Songs, so large libraries keep more heap.

The features come after that (tickets 0230 to 0232).

# For developers

This repository holds the mini's core, its extension SDK, the hello example extension, the core's tests, and the
mini's research notes. It is [rainbos-4g](https://github.com/rainbos-ipod/rainbos-4g) copied and adapted: the two
share no source, and each has its own versions. The shared tools, the extension builder, the release scripts,
testlib and the regression runner, live in [rainbos-tools](https://github.com/rainbos-ipod/rainbos-tools), checked
out beside this repository; this model's entry there is `ipod-mini-2g`. The tests run in
[rainbow-emu](https://github.com/rainbos-ipod/rainbow-emu)'s mini 2G.

## Building

The core and extensions are C and assembly built with Apple's clang for the ARM7TDMI, with `ld.lld` and GNU binutils
for `arm-none-eabi`, on a Mac (`brew install lld arm-none-eabi-binutils`). Every build reads Apple's firmware,
`Firmware-7.2.6.1`, from inside `iPod_7.1.4.1.ipsw`, which Apple still serves. Apple's bytes never go into this
repository or a release.

```sh
cd ~/code
git clone https://github.com/rainbos-ipod/rainbos-mini
git clone https://github.com/rainbos-ipod/rainbos-tools
git clone https://github.com/rainbos-ipod/rainbow-emu        # for the tests
mkdir -p ~/ipod-research/mini-2g/stock && cd ~/ipod-research/mini-2g/stock
curl -O https://secure-appldnld.apple.com/iPod/SBML/osx/bundles/061-2690.20060912.PdMin/iPod_7.1.4.1.ipsw
unzip iPod_7.1.4.1.ipsw Firmware-7.2.6.1
cd ~/code/rainbos-mini
S=~/ipod-research/mini-2g/stock/Firmware-7.2.6.1 T=../rainbos-tools
python3 core/build.py --stock $S                                                 # the core, into build/core
python3 $T/build_ext.py --model ipod-mini-2g --firmware . --stock $S extensions/hello   # into build/ext
python3 $T/release.py --model ipod-mini-2g --firmware . --tag v0.1.0 --stock $S --core-only   # into build/release
```

`release.py` writes the folder the installer reads: `release.json`, the core's patch `rainbos-core.json`, and the
manifest `rainbos-mini-manifest.json`, whose `compatibility.target` is `ipod-mini-2g` and whose Apple firmware is
`Firmware-7.2.6.1` with its SHA-256. The manifest's format is rainbos-4g's
[docs/release-manifest.md](https://github.com/rainbos-ipod/rainbos-4g/blob/main/docs/release-manifest.md).

## Contents

- [`core/`](core/): the core: safe start, the extension loader and its API, the crash screen, the heap report and
  About's version. Its README says how it differs from the 4G's and lists the tests.
- [`core/area.py`](core/area.py): builds a firmware area from Apple's binary and a patch, as the installer does, for
  the tests until the installer takes a mini.
- [`core/test-extensions/`](core/test-extensions/): extensions the tests load, never released.
- [`sdk/`](sdk/): `rainbos.h`, the API, the same as the 4G's, and `apple.ld`, 1.4.1's functions and hook sites.
- [`extensions/hello`](extensions/hello/): shows "Hello" as the version in About and ends Music with a Hello item.
- [`docs/research/`](docs/research/): [the mini's firmware layout](docs/research/mini-2g-firmware-layout.md) and
  [the core's address map](docs/research/mini-2g-core-address-map.md). Findings, not design.
- [`tools/regress.py`](tools/regress.py): runs every suite, six at a time, through rainbos-tools' `regress.py`.

## Running the tests

The tests boot the firmware in rainbow-emu with `--model mini2g`. They need Apple's `Firmware-7.2.6.1`, a release
build of rainbow-emu (`cargo build --release`), and rainbos-tools with testlib built (`cargo build --release` in
`testlib/`). [`core/paths.py`](core/paths.py) finds each, and a variable overrides each default:

| Variable | Default |
|---|---|
| `RAINBOS_TOOLS` | `rainbos-tools` beside this repository; testlib is its `testlib/target/release/testlib` |
| `RAINBOW_EMU` | `rainbow-emu/target/release/rainbow-emu` beside this repository |
| `RAINBOW_STOCK` | `~/ipod-research/mini-2g/stock/Firmware-7.2.6.1` |
| `RAINBOW_BREAK_LOG` | `rainbow-emu/target/release/examples/break_log` beside this repository, for `test_shuffle.py` |
| `RAINBOW_EQ_COST` | `research/0229-eq-cost/probe/target/release/eq-cost`, for `test_eq_speed.py`'s count |

```sh
python3 core/test_e2e.py          # the core and extensions booted end to end
python3 tools/regress.py -j 4     # every suite, four at a time
```

Point `RAINBOW_EMU` at a copy of the binary that no rebuild changes, so a run is not affected by work on the
emulator. The suites build their firmware areas with `core/area.py`; the installer's own tests take a mini once
ticket 0184 adds its model entry.

## Finding the tools

| From | Finds | Variable | Default |
|---|---|---|---|
| this repository | rainbos-tools, for `build_ext.py`, `models.py`, `toolchain.py`, testlib and `regress.py` | `RAINBOS_TOOLS` | `../rainbos-tools` |
| rainbos-tools | this repository, the firmware of `--model ipod-mini-2g`, unless `--firmware` names it | `RAINBOS_MINI_FIRMWARE` | `../rainbos-mini` |

## Firmware releases

A tag `vX.Y.Z` pushed to GitHub runs [`.github/workflows/release.yml`](.github/workflows/release.yml), which fetches
`Firmware-7.2.6.1` from a private location named by the repository secret `RAINBOS_STOCK_URL`, builds the core with
rainbos-tools' `release.py --model ipod-mini-2g --core-only`, and attaches the manifest and the core's patch to a
draft GitHub Release. About shows "RainbOS X.Y", which on the mini's screen holds 3 characters, so `1.10` is too
wide. Extensions come from the extensions catalog, not the release.

## Thanks

RainbOS is inspired by [RepriseOS](https://github.com/RepriseOS). The mini's addresses were checked against
[Pixo Plus](https://github.com/Rosselman/ipod-mini-pixo-plus), whose sources named 60 of them first.

## Licence

GPL-3.0. See [LICENSE](LICENSE).
