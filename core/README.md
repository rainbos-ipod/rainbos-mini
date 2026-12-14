# The RainbOS mini core

The core is the part of RainbOS written into Apple's firmware image, here the iPod mini 2G's 1.4.1
(`Firmware-7.2.6.1` from `iPod_7.1.4.1.ipsw`). It is rainbos-4g's core, copied and ported (ticket 0228): the same C
and assembly, with 1.4.1's addresses from [the mini's address map](../docs/research/mini-2g-core-address-map.md),
the crash record moved in fast RAM, and the crash screen laid out for the mini's 138 by 110 panel.
[rainbos-4g's core/README.md](https://github.com/rainbos-ipod/rainbos-4g/blob/main/core/README.md) describes each
part in full; this file says what the mini's core holds and where it differs.

What it does:

- **Safe-boot check.** At the database parse driver the core asks the click wheel for the buttons held now and
  reads the ones Apple's driver holds at `0x10419784`. Menu and Play held mean a safe boot: the loader loads
  nothing, and About's Version row reads `Safe start`.
- **Extension loader.** It loads every `.rbx` in `RainbOS\ext\` and logs what it loaded or refused, with the reason,
  to `RainbOS\load.txt`. The API is 1.8, as on the 4G mono: functions, strings, menu items, Settings items,
  resources, lists, Options, audio stages, heap and the unmount notice.
- **Crash screen.** An undefined instruction, prefetch abort or data abort on either core shows a screen naming the
  extension or "The firmware crashed", keeps a record, and restarts at a button press; the next start writes
  `RainbOS\crash.txt` and leaves that extension out until its file changes. See [The crash screen](#the-crash-screen).
- **Disk type, one file read and the heap report.** As on the 4G: `RainbOS\heap.txt` names the disk and samples
  Apple's heap at boot, after the import and at each tick; `RainbOS\hello.txt` is read through Apple's file layer.
  Apple's minis came with CF Microdrives, so Seagate's `ST` models count as hard disks beside the 4G's list.
- **About.** The Version row reads `RainbOS <version>` in place of Apple's `1.4.1`.
- **The 4G core's fixes for Apple's bugs** (ticket 0229), each bug found in 1.4.1's code and each fix's test failing
  on stock 1.4.1: the two shuffle fixes and the WAV fix, rewritten in place; the long audiobook fixes in `hooks.S`;
  the Now Playing list's trimmed order caches in `now_playing.c`; the EQ pre-cut and the fast EQ in `eq.c` and
  `eqfast.S`. Each is described in rainbos-4g's core/README.md; `build.py` gives 1.4.1's sites and the SHA-256 of
  the stock bytes each replaces.

## Build and test

```sh
S=~/ipod-research/mini-2g/stock/Firmware-7.2.6.1
python3 core/build.py --stock $S [--version 0.1]
python3 ../rainbos-tools/build_ext.py --stock $S --model ipod-mini-2g --firmware . extensions/hello
python3 core/area.py --stock $S --patch build/core/rainbos-core.json --out build/area.bin
python3 tools/regress.py        # every test below
```

`build.py` compiles `core.c`, `eq.c`, `list.c`, `now_playing.c`, `crash.c`, `audio.c`, `hooks.S`, `eqfast.S` and
`crash.S` with the flags and the
ARMv4T check from rainbos-tools' `toolchain.py`, links them with `ld.lld` at `0x33ec4c`, 12 bytes past the end of
1.4.1's `osos` as the 4G core sits past 3.1.1's, and writes `build/core/rainbos-core.json`, a patch in the
installer's format. Each hook write carries the SHA-256 of the stock instruction it replaces, so the patch holds no
Apple bytes; `--stock` also checks every site against the stock binary. The core is 41,608 bytes, so `osos` outgrows
the 448 bytes before `aupd`, and `aupd` moves to `0x34f600`, where it leaves 50,112 bytes for `osos` to grow
(docs/research/mini-2g-firmware-layout.md). `--version` takes up to 3 characters: on the mini's row "RainbOS 0.1"
leaves the label "Version" whole and "RainbOS 1.10" cuts it to "Vers…".

`area.py` builds the firmware area the tests boot: Apple's binary with the patch's writes in `osos`, its length and
byte sum in the directory, and `aupd` moved, as the installer's `build` does. The installer takes a mini only once
ticket 0184 adds its model entry; until then the emulator tests build their areas here.

The tests boot the core in rainbow-emu's mini 2G (`--model mini2g`, from paths.py's `EMU_MODEL`) on testlib disks.
They need Apple's firmware outside this repository, rainbow-emu, and rainbos-tools with its testlib built;
`paths.py` finds each and names the variable that overrides it.

| Test | What it checks | Time |
|---|---|---|
| `test_e2e.py` | the loader and each refusal, safe boot, About's Version row (stock, `dev`, `0.1`, `Safe start`, Hello) against hashes recorded from screens checked by eye, a menu item, a Settings item, French, the logs of the boot before, no report on USB power, reproducible builds | 15 s |
| `test_crash.py` | the crash screen's text, read off the screenshot with its font, for faults in an extension on the CPU and the COP, as it loads and in Apple's code; the record in fast RAM and SDRAM; `crash.txt`, `skip.txt` and a changed file loading again | 45 s |
| `test_list_keys.py` | an extension list and a list from a list open on Apple's screens, and Apple's keys work again after Menu | 15 s |
| `test_memory.py` | flash and a hard disk named in the report, Apple's cache left as it is, in safe boot too | 5 s |
| `test_report.py` | the report's tick during playback: every track plays, a pause and resume at the tick are honoured, no write powers the disk on while music plays | 55 s |
| `test_usb.py` | a USB connection as on stock, before and during playback, and extensions closing their files before disk mode unmounts | 55 s |
| `test_shuffle.py` | Bug 3's album shuffle loses 8 of 40 songs on stock and plays each once with the core; a seed of 0 plays a word past the list on stock and not with the core; Songs and Albums shuffle as on stock. Needs rainbow-emu's `break_log` example | 1 min |
| `test_eq.py` | Dance and R & B clip on stock and not with the core; every preset keeps the shape of the filters Apple's EQ block holds, lowered by their peak; stock stops each WAV song 1,152 frames early and the core plays them, sample for sample | 4 min |
| `test_eq_speed.py` | the fast EQ plays Apple's samples for Off, Bass Booster, Classical and R & B, clamps as Apple does, and falls back to SDRAM; it saves 1.0 to 1.7 million CPU instructions a second, counted by `research/0229-eq-cost`'s probe | 3 min |
| `test_audiobooks.py` | the long audiobook fixes against stock 1.4.1, as on the 4G: version 1 books, bookmarks, a resume near the end, scrubbing, reopening, switching books, chapters at timescale 44,100 and past the 127th, Play Counts | 10 min |
| `test_now_playing_list.py` | 20 bytes a track less in Shuffle Songs and 16 in order than Apple's list functions, and Previous, Next and Repeat as without the fix | 3 min |

The 4G core's other suites need extensions not yet built for the mini: `test_ext_memory.py`, and the Custom EQ runs
of `test_eq_speed.py` and the Up Next run of `test_now_playing_list.py`.

## Where it runs

| What | Where |
|---|---|
| Code and initialised data | `0x33ec4c` up, appended to `osos` |
| `.bss`, about 60 KiB | after the code, not in the image; the first hook zeroes it |
| The crash record's second copy | `.noinit`, after `.bss`, below Apple's statics at `0x390000` |
| Apple's functions | bound by address in [`sdk/apple.ld`](../sdk/apple.ld), addresses only |
| Extensions | in the heap, one block each |

| Site | Replaced | When | Calls |
|---|---|---|---|
| `0xcc018` | `mov r4, r0` | the database parse driver starts | `core_boot` |
| `0xb0f44` | `add r0, sp, #0x64` | the importer's normal exit | `core_import` |
| `0x78f8c` | `ldr r4, [r5, #0x20]` | the interface task's event loop receives an event | `core_event` |
| `0x8fc08` | `mov r1, #0x80000001` | the script engine looks up a global ID it does not know (`b`) | `core_function_object` |
| `0x71c54` | `ldr r0, [sp, #4]` | the resource lookup's exit | `core_resource` |
| `0xfc8d0` | `mov r0, #1` | the EQ loader, on the COP, before it marks the block ready | `core_eq_precut` |
| `0xd8b30` | `mov r4, r0` | Apple's Artists count | `core_artists_recount` |
| `0x72c80` | `mov r2, #0xff` | About has formatted Apple's version | `core_about_version` |
| `0x10cb18` | `mov r4, r0` | the DSP chain has run the EQ on an output slot | `core_audio` |
| `0xb4fb0` | `mov r4, r0` | disk mode is about to unmount the data volume | `core_unmount` |
| `0xaba60` | `push {r1-r7, lr}` | Apple's hold-Select add (`b`) | `core_hold` |
| `0x4`, `0xc`, `0x10` | `b` to Apple's handlers | undefined instruction, prefetch abort, data abort | `crash.S` |

Each site holds 3.1.1's instruction with the same registers around it, so the stubs in `hooks.S` are the 4G's. The
script IDs `list.c` uses are 1.4.1's (`G[0x8a9]`, `G[0x8aa]`, `G[0x8b9]`, functions `0x70a`, `0x6b6`, `0x6b0` and the
four screens' on-enter handlers); the view, string, menu and Settings IDs are the 4G's.

## Fast RAM

The mini's PP5022 has 128 KiB of fast RAM. A run that filled it with `0xa5` before the first instruction and dumped
it after the menus and 8 s each of MP3, AAC and WAV playback found 16,084 bytes from `0x4001747c` to `0x4001b350`
never written, among other ranges (docs/research/mini-2g-core-address-map.md). The crash record takes its top 336
bytes, `0x4001b200` to `0x4001b350`; the list-keys test's probe uses a mailbox at `0x4001b100`. The fast EQ writes its
filter passes over Apple's EQ code where the boot copies it, `0x40000334` and `0x400008cc`. The core uses no other
fast RAM. 3.1.1's home for the record, `0x40015200`, is inside a block 1.4.1 zero-fills.

## The crash screen

As on the 4G: `crash.S` takes the three vectors on both cores, and `crash.c` keeps a checksummed record in fast RAM
and in SDRAM, draws its own screen, and restarts at a button press. What differs:

- **The panel.** 1.4.1 drives the HD66753 through the LCD bridge a byte at a time, as 3.1.1 does, into the
  controller's rows 0 to 109 and the last 138 of each row's 168 pixels (rainbow-emu). The screen draws there: 13
  lines of 23 characters, 8 pixels a line and 6 a character from 1 pixel in. A player has to show whether its boot
  loader leaves the panel as 1.4.1 finds it in the emulator; Rockbox drives the mini through the bridge's serial path
  with the rows flipped.
- **The backlight.** GPIO B3, as Rockbox drives the minis. The 4G core also sets a PWM at `0x7000a010`, which
  neither of Apple's images names; the mini's core leaves it.
- **The record** is at `0x4001b200`, and `crash.txt` names the mini and 1.4.1.

```text
RainbOS stopped                 RainbOS stopped

crash-test.rbx                  The firmware crashed:
crashed the player:             undefined instruction
undefined instruction           at 0x00078f98 (CPU)
at 0x01f2bab8 (CPU)
                                If it happens again,
It stays off until its          hold Menu and Play as
file changes. Report:           the Apple logo shows to
RainbOS\crash.txt               start with no
                                extensions.
Any button restarts.
                                Any button restarts.
```

## Extensions

An extension is built for this model with rainbos-tools' `build_ext.py --model ipod-mini-2g --firmware` this
repository, against [`sdk/rainbos.h`](../sdk/rainbos.h) and [`sdk/apple.ld`](../sdk/apple.ld). The container, the
loader's checks and the API are the 4G's. `extensions/hello` shows "Hello" in About and adds Hello to the end of
Music; its Audiobooks action is 1.4.1's script `0x77e`. The tests' other extensions are in
[`test-extensions/`](test-extensions/).
