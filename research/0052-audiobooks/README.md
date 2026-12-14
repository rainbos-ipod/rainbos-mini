# 0052 audiobooks

Three scripts from rainbos-4g's `research/0052-audiobooks`, copied unchanged for `core/test_audiobooks.py` (ticket
0229). They edit testlib disks and media only and hold nothing of Apple's; the mini's iTunesDB and MP4 files are the
4G's formats.

| File | What it does |
|---|---|
| `bookmark.py` | sets every audiobook's bookmark in a testlib image's iTunesDB, minutes before its end or at a time |
| `chapters.py` | adds a QuickTime chapter track of n chapters at a timescale to an `.m4b` |
| `dbpatch.py` | points one track of a testlib image's iTunesDB at another file and renames it |
