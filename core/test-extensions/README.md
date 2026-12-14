# Test extensions

Extensions the core's emulator tests load. None is released, and none is built by a release.

| Folder | What it does | Test |
|---|---|---|
| `crash-test` | Crashes the player the way `RainbOS\crash-test.txt` says: an undefined instruction or a data abort in the extension on the CPU, one as it loads, one on the COP, or one in Apple's event loop at `0x78f98` | `core/test_crash.py` |
| `menu` | Points Music > Composers at an extension function, through the Composers item's action word at `0x19de40` in 1.4.1's Music menu | `core/test_e2e.py` |
| `setting` | Adds an On/Off item, Stub Setting, to Settings after Sound Check, and keeps its value in `RainbOS\setting.set` | `core/test_e2e.py` |
| `list-keys-probe` | Adds Keys to Music, a list whose second row opens a second list, and writes each key event Apple's dispatcher takes to a mailbox in fast RAM at `0x4001b100` | `core/test_list_keys.py` |
| `unmount` | `hold-a` and `hold-b`, one source: each keeps `RainbOS\hold.txt` open and, when the file says `close`, closes it through the core's unmount notice | `core/test_usb.py` |

Each is rainbos-4g's test or research extension of the same purpose (`research/0098-crash-test`,
`0035-menu-function`, `0046-setting-item`, `0125-unmount-notice` and `core/list-keys-probe`), with 1.4.1's addresses
and script IDs where the 4G's differ.
