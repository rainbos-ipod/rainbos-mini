# Album Mix's play-list probe on the mini 2G (ticket 0231)

`probe/` is rainbos-4g's `research/0047-album-shuffle/probe`, shufprobe, with one option more, `--model mini2g`, and
built against the rainbow-emu checked out beside this repository instead of a pinned clone. rainbos-extensions'
`album-mix/test_album_mix.py` runs it with `RAINBOS_MODEL=ipod-mini-2g` to read the play list 1.4.1's shuffle starts
from (r4 at `0x4a108`) and the one it builds (r0 at `0xc99ec`), each track by its item ID, the word at + 0x10.

```sh
cd probe && cargo build --release
```

The test finds `probe/target/release/shufprobe` here, or the file `RAINBOW_SHUFPROBE` names.
