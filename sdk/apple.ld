/* The RainbOS mini symbol file: Apple's 1.4.1 functions for the iPod mini 2G and the named hook sites, by address
 * in the code alias at 0, where osos runs. Names and addresses only, never Apple's bytes. It is a linker script, so
 * the core and extensions bind to it directly.
 *
 * 1.4.1 is the same code base as the 4G mono's 3.1.1, compiled again: each name here is the 3.1.1 function or site
 * of the same name in rainbos-4g's sdk/apple.ld, found by matching instructions and checked against the mini's image
 * (docs/research/mini-2g-core-address-map.md, ticket 0176). The research notes that describe each function are
 * rainbos-4g's: the file layer in docs/research/osos-runtime-capabilities.md, the script engine in
 * menu-item-extension-code.md. Script IDs and native member numbers differ between the builds; the ones in these
 * comments are 1.4.1's. Names rainbos-4g has that are not here have no checked address on the mini yet; the ticket
 * that ports the extension using one adds it. */

/* Files. Paths are volume-relative, with backslashes and no leading separator. */
apple_current_volume = 0x9d37c; /* () -> the data volume */
apple_open           = 0x9da78; /* (vol, path, mode) -> fd >= 0 or a negative error; mode 1 reads, 2 writes */
apple_read           = 0x9db0c; /* (fd, buf, len) -> bytes read or a negative error */
apple_write          = 0x9df00; /* (fd, buf, len) -> bytes written or a negative error */
apple_close          = 0x9cc68; /* (fd) */
apple_opendir        = 0x9ddac; /* (vol, path, 0, 0, 0) -> handle >= 0 or a negative error */
apple_readdir        = 0x9d18c; /* (handle, buf, chars) -> >= 0 and the next name in buf as UTF-8, < 0 at the end */
apple_closedir       = 0x9d2ac; /* (handle) */

/* Resources. */
apple_resource       = 0x6f6a0; /* (type, id) -> the resource in the current context's chain, or 0 */

/* Memory. */
apple_alloc          = 0xd2354; /* (bytes, 2) -> block or 0; the 2 is what Apple's own malloc passes */
apple_free           = 0xd253c; /* (block) */

/* The script engine. */
apple_new_function   = 0x12580c; /* (0, C entry, nargs, flags, scope, tagged ID) -> a function object or 0 */
apple_store_ref      = 0xdfbf0;  /* (slot, value): stores a VM value, releasing the old one and retaining the new */

/* The script engine's globals, and calling bytecode from C. The word apple_script_scope holds the scope. */
apple_script_scope   = 0x1041b13c; /* a word: the scope apple_find_global and apple_call take */
apple_find_global    = 0x8fc5c;  /* (scope, tagged ID, &slot): slot holds nil first and gets the global with a
                                    reference the caller releases; a native's C object is at [slot + 0x2c] with
                                    bit 0 set */
apple_call           = 0x124fe0; /* (scope, [function + 0x34], nargs, argv, &result) runs a script function */

/* Script IDs extensions use, ticket 0231. A script's functions and globals are numbered per build, so each
   model's numbers are its own; extensions write APPLE_LD(name) for them. */
apple_global_controller      = 0x8a9;  /* G[0x8a9], the screen controller */
apple_global_list            = 0x8aa;  /* G[0x8aa], the list */
apple_global_browse          = 0x8b9;  /* G[0x8b9], the browse object */
apple_function_default_keys  = 0x70a;  /* restores Play/Pause's default keys */
apple_function_push          = 0x6b6;  /* (screen) pushes a screen */
apple_function_back          = 0x6b0;  /* Menu's back */
apple_function_artists       = 0x7a6;  /* Music > Artists, the item's action */
apple_function_artists_click = 0x7a9;  /* Artists' handler for (3, 0x6f), a click on a row */
apple_function_artists_2_6f  = 0x7aa;  /* Artists' handler for (2, 0x6f) */
apple_function_artists_3_10  = 0x7ab;  /* Artists' handler for (3, 0x10) */
apple_function_audiobooks    = 0x77e;  /* Music > Audiobooks, the item's action */
apple_function_now_playing   = 0x748;  /* opens Now Playing */
apple_function_time_bar      = 0x75a;  /* Now Playing's Select after the rating: the time bar */
apple_function_show_notes    = 0x7bf;  /* the podcast show notes' step */
apple_function_notes_screen  = 0x7c0;  /* the show notes screen's on-enter handler */
apple_function_notes_select  = 0x7c1;  /* Select on the show notes */
apple_member_podcast_test    = 0x137;  /* the browse object's member that tests for a playing podcast */
apple_menu_music             = 0x25ee; /* Menu: Music */
apple_view_artists           = 0x2610; /* View: the Artists list screen */
apple_view_albums            = 0x260f; /* View: the Albums list screen */
apple_view_genres            = 0x2612; /* View: the Genres list screen */
apple_view_playlists         = 0x260d; /* View: the Playlists list screen */
apple_view_list_header       = 0x261d; /* View: the header above a list */
apple_view_title             = 0x261f; /* View: the title element a list screen's title goes in */
apple_string_np_counter      = 0x3326; /* Str: Now Playing's counter, such as 3 of 12 */
apple_string_notes_title     = 0x5001; /* Str: the show notes' title */
apple_string_notes_length    = 0x5002; /* Str: the show notes' length */
apple_string_notes_text      = 0x5004; /* Str: the show notes' description */

/* Natives of the screen controller G[0x8a9], the list G[0x8aa] and the browse object G[0x8b9], called with their
 * C object as this. Keys are a phase and a code, the RAINBOS_KEY_ names in rainbos.h: (3, 0x6e) is releasing Menu
 * and (3, 0x6f) releasing Select, a click on a row. Handlers are tagged function IDs.
 * rainbos-4g's docs/research/list-key-codes.md has the table. */
apple_title_save     = 0x1bde4;  /* (controller, element) */
apple_title          = 0x1bc1c;  /* (controller, element, string ID, provider) sets the next screen's title */
apple_clear_key      = 0x1bdb4;  /* (controller, phase, code): saves the key's handler for that phase on the screen
                                    showing, which gets it back when Menu returns to that screen */
apple_on_key         = 0x1bd38;  /* (controller, group, code, handler) */
apple_on_enter       = 0x1bcf8;  /* (controller, handler) */
apple_on_return      = 0x1be70;  /* (controller, handler): runs when the next screen is pushed over the screen
                                    showing, before that screen's on-enter; Apple's 0x70a restores Play's keys */
apple_list_header    = 0x1beac;  /* (list, view) shows the header view above a list */
apple_artists_count  = 0xd8b2c;  /* (browse): sets the Artists list's row count from its table */
apple_browse_mode    = 0xdb440;  /* (browse, 1): the browse object's member, as Artists' on-enter calls it */

/* The music database. The manager holds the database at +0xa70, and the database its string pools, the artists'
 * at +0xdc. Strings are UTF-16, and a pool hands one out as a count of units followed by the units. */
apple_read_string_element = 0xb2114; /* (stream, 1, kind, pool, &slot): reads an mhod string into the pool and
                                        writes its index to slot */
apple_pool_text      = 0x731c0;  /* (pool, index, buf): buf[0] the length, then up to 255 units */
apple_hold_pools     = 0x93a78;  /* (database), before reading pools, as Apple's table builder does */
apple_release_pools  = 0xd8170;  /* (database), after */
apple_browse_list    = 0x693d0;  /* (manager) -> the list the browse screens are showing */
apple_browse_node    = 0x6b6c0;  /* (list, order, 0, i) -> the list's i-th node in sort order, or 0; the track's
                                    record is at node + 0x20 */
apple_browse_keep    = 0x4c5ec;  /* (manager, node) -> nonzero if the node counts, loading it if need be */
apple_record_artist  = 0x74b28;  /* (record, &text, &units): the record's artist from the artists' pool, reading
                                    only the database at [record] and the pool index at [record + 0x28] */

/* Named hook sites, each the address of one instruction that a hook replaces. The core holds the resource
 * lookup's exit, 0x71c54, and serves extensions' strings and menu items through the API instead. It holds Apple's
 * Artists count at 0xd8b30, and the browse object's row text word 0x26380, for the lists it opens for extensions.
 * It holds 0x72c80, where the About screen's version has just been formatted as a C string at sp + 4, and makes it
 * "RainbOS 0.1" (ticket 0115). It holds the DSP chain's output, 0x10cb18, where the EQ has run on an output slot,
 * and runs extensions' audio stages there through the API's add_audio (ticket 0107). It holds Apple's exception
 * vectors at 0x4, 0xc and 0x10 for the crash screen (ticket 0098). It holds Apple's hold-Select add,
 * 0xaba60, and opens Options there through the API's add_option (ticket 0134). */
site_about_version_counted = 0x72c90; /* About's version has been copied to a counted string at sp + 0x68, its
                                   length in the first byte and at most 255 characters, for Apple to convert for
                                   the screen; mov r1, r4 */
site_parse_start     = 0xcc014; /* the database parse driver's first instruction; r0 is the manager */
site_import_skip     = 0xb0a20; /* the importer is about to seek past an element it does not read: its header
                                   length at sp + 0x410, its length at sp + 0x414, its kind at sp + 0x418; the
                                   stream in r6, the record in r4, the artist pool at [sp + 0x5c0] */
site_artist_row_name = 0x6b820; /* (manager, row, buf): the Artists table's row to its name */
site_artist_count    = 0x6e470; /* the Artists table's count is read from [r4 + 0xa90], r4 the manager */
site_artist_choose   = 0xbeaa0; /* choosing an Artists row checks it against the count in r0; r4 the manager */
site_keep_artist     = 0x4c68c; /* the browse keep test has read the track's artist to compare with the chosen
                                   artist at manager + 0x270: the text at [sp + 8], its length in units at
                                   [sp + 4]; r5 the manager, r4 the node */
site_shuffle_albums  = 0xc99e0; /* starting a shuffled play list, 0xc996c, about to load Albums, the settings' +0x92:
                                   r3 already holds +0x93, the flag that also shuffles the songs within each
                                   album, which the shuffle 0x4a0a8 then gets; r0 the settings */
site_eq_presets_made = 0x93140; /* the library load's preset step, 0x930c8, has made Apple's EQ presets and the
                                   unnamed one: r4 the library, whose list of preset nodes starts at + 0xbbc */
/* EQ presets, ticket 0073. A preset's name is a count of UTF-16 units and the units; its node holds the name at
   + 0x1c. The library's + 4 is the player object, which holds the current preset's name at + 0x14. */
apple_eq_preset_add  = 0xb4208;  /* (library, preset) -> the node, placed in name order, or 0: preset is 0x218
                                    bytes, the name at + 2 and ten halfwords at + 0x204, the first five each 100
                                    times a filter number */
apple_eq_preset_find = 0x61eb8;  /* (library, name) -> the node with that name, or 0 */
apple_eq_preset_choose = 0xbf1e0; /* (library, name, 0) applies the named preset, as choosing it in Settings > EQ
                                    does */
apple_list_row       = 0x1bb2c;  /* (list): the list's member that gives the highlighted row */
apple_view_find      = 0x5b224;  /* (view, kind) -> the view's part of that kind, or 0: the list's screen view, at
                                    list + 0x24, holds its list view as kind 0x1700 */
apple_list_select    = 0xbf59c;  /* (list view, row) highlights the row and redraws it, asking for its text again */

/* Quick Scroll, ticket 0104. Apple's list view: vtable apple_list_vtable, whose words hold offsets from it as the
   browse object's do; + 0x14 the commander that answers its rows, + 0x1c the halfword ID of its count, + 0x58 its
   content and + 0x78 its visible part as {top, left, bottom, right}, + 0x90 the highlight, whose vtable + 0x11c gives
   the highlighted row, + 0x9c and + 0xa0 its first row and row count, + 0xa4 the way it last moved, + 0xe4 its wheel
   accelerator. The accelerator: + 0xc the multiplier, doubled every 350 ms of fast turning up to 16, + 0x10 the last
   movement times the multiplier, + 0x18 the wheel positions to a row, 5, + 0x28 the slowest speed it accelerates. */
apple_list_vtable    = 0x28e24;  /* the list view's vtable, the word at the start of each list view */
site_list_wheel      = 0x824f0; /* the list wheel handler 0x82460 has turned the wheel's movement into rows after
                                   acceleration: r4 the list, r5 the rows to move, signed, r6 the wheel's speed, the
                                   time a position has taken of late in microseconds; cmp r5, #0 */
apple_list_event     = 0x7d4c8;  /* (list, event): the list's vtable + 0x24, which takes its events */
apple_list_draw      = 0x5ab04;  /* (list, model, clip rect): the list's vtable + 0x60, which draws it */
apple_list_to_top    = 0xa5804;  /* (list, row) scrolls the list so the row shows at the top, or as near as the last
                                    page, which stays full, lets it */
apple_view_invalidate = 0x8c2dc; /* (view) marks the whole view to be drawn again */
apple_view_shown     = 0xdc470;  /* (view) -> nonzero while the view shows */
apple_wheel_click    = 0x6019c;  /* (rows) the click of a list moved by the wheel */
apple_ms             = 0x69604;  /* () -> milliseconds since boot, as the accelerator keeps time */
apple_timer_init     = 0x87184;  /* (owner, timer, 0) makes a stopped timer in 40 bytes, whose events go to the
                                    owner's vtable + 0x24 with + 4 'time' and the timer at + 8 of the event's part
                                    0xd00 (apple_view_find) */
apple_timer_period   = 0xc6db4;  /* (timer, ms) stops it and sets its period */
apple_timer_start    = 0xcba30;  /* (timer) */
apple_timer_stop     = 0xcc7f4;  /* (timer), which also drops an event it has posted */
apple_gc_clip        = 0xc2df4;  /* (view, rect) limits the view's drawing to the rect */
apple_gc_new         = 0xeef50;  /* (gc) makes a graphics context in 68 bytes */
apple_gc_view        = 0x64848;  /* (view, gc) sets the context to draw into the view, its origin the view's content's
                                    top left */
apple_gc_colour      = 0xc3da4;  /* (gc, &rgb): 0 black, 0xffffff white */
apple_gc_fill        = 0x9f054;  /* (gc, rect) fills a {top, left, bottom, right} rect */
apple_gc_done        = 0xf98a4;  /* (gc, 0) */

/* Album art, ticket 0079. Files: seek's whence is -1 from the start, 0 from the current position, 1 from the end, as
   Apple's own callers use it. Drawing: copybits takes its last four arguments on the stack. */
apple_seek           = 0x9dbec;  /* (fd, offset, whence) -> the new position, or a negative error */
apple_heap_free      = 0x103ca028; /* a word: the free bytes of Apple's heap, which the core's heap report reads */
apple_copybits       = 0xcfc44;  /* (src bitmap, dst bitmap, src rect, dst rect, colour, colour, mode, clip rect):
                                    rects are {top, left, bottom, right}; a bitmap is {base, rowbytes, depth,
                                    shift, top, left, bottom, right}; mode 0 copies. Pushes what it drew to the LCD
                                    when the target is the screen */
/* Now Playing. Its title, artist and album lines are text views whose string IDs, the halfword at view + 0x1c, are
   0x3320, 0x3321 and 0x3322; a view's frame is {top, left, bottom, right} at view + 0x58 and its graphics context
   at view + 0x68, with the bitmap at [gc + 0x1c] + 4 and the origin at gc + 0x2c (x) and gc + 0x30 (y). */
site_np_string       = 0x70fa8; /* Now Playing's string provider answers a lookup: r0 the provider, r1 the type, r2 the
                                   ID. The playing track's artist is at provider + 0x428 and its album at + 0x628, a
                                   halfword count of UTF-16 units (at most 255) and the units */
site_view_draw       = 0x5aa98; /* a view is about to draw, before its frame is read for its clip: r0 the view, r1
                                   what it shows (a text view's UTF-8 text), r2 the rectangle to redraw */
site_text_drawn      = 0x59800; /* a text view has drawn its text: r4 the view */
/* Update Album Art, ticket 0089. The event loop 0x78f64 runs in more than one task; the core's own hook is on the
   instruction before. */
site_event           = 0x78f90; /* a task's event loop has received an event, the event at sp + 24 and its
                                   handler table in r4, before it dispatches; cmp r4, #0 */
/* A normal USB connection, ticket 0117. Once a computer has set the player's configuration, 0xcc988 stops the
   music and calls 0xb4fa8 in the interface task, which unmounts the data volume for disk mode and retries every
   millisecond while any file on it is open; only then does the player answer as a disk. The core holds 0xb4fb0,
   where 0xb4fa8 is about to unmount, and calls every function extensions gave the API's on_unmount (ticket 0125),
   so it is no site for an extension. */

/* Gapless playback, ticket 0077, on the findings of ticket 0049 (rainbos-4g's docs/research/gapless-between-
   tracks.md). The engine runs on the COP; its object holds the output queue at + 0x2e80 and, from + 0x1000, the
   command byte at + 0x314 and its arguments from + 0x318. */
apple_ring_empty     = 0x1238d0; /* (queue) -> 1 when the output ring holds nothing */
apple_engine_wait    = 0x120574; /* (engine) one wait step of the end-of-file drain 0x10dd90 */
apple_ring_count     = 0x11a4ac; /* (ring, &slots): the slots the output ring holds, the ring at the queue's + 0x60 */
apple_request_position = 0xd51c0; /* (request + 0x14, &ms) -> 0 and the request's play position in ms */
site_gl_request      = 0x85330;  /* the music tick looks at a request r4 (r6 = r4 + 0x14), whose length in ms is at
                                    + 0x294; mov r0, r6 */
site_gl_tick         = 0x7d0c0;  /* the music tick restarts its timer r1, whose period in ms is at + 4; mov r0, r1 */
site_gl_prefs_save   = 0xa1cc0;  /* the once-a-play Preferences save 0xa1cb0 tests its flag r1; cmpne r1, #0 */
site_gl_eof_drain    = 0x10dda8; /* the end-of-file drain 0x10dd90 has tested the ring, r0 nonzero when empty; r4 the
                                    engine, whose + 0x1940 is set while the output runs; cmp r0, #0 */
site_gl_tx_mode      = 0x11aefc; /* the TX's play-mode query has tested for state 2, r0 nonzero when stopped;
                                    cmp r0, #0 */
site_gl_command      = 0x10d670; /* the engine takes a command: r6 the engine, r4 the engine + 0x1000;
                                    ldrb r0, [r4, #0x314] */
site_gl_play_stop    = 0x10dd2c; /* the play command's stop 0x10dd08 tests the running flag r0; cmp r0, #0 */
site_gl_output_mode  = 0x10cefc; /* the track set-up is about to call 0x109f8c(output, r1, 2); ldr r0, [r4, #0xe80] */
site_gl_ring_setup   = 0x143d04; /* 0x143c80 is about to call the ring set-up 0x144aec with the slot stride r5; its
                                    caller at [sp, #28]; mov r3, r5 */
apple_ring_setup_from_track = 0x10d308; /* 0x143c80's return address in the track set-up, the caller
                                    site_gl_ring_setup finds at [sp, #28] when the track set-up called it */
site_gl_track_start  = 0x10d37c; /* the track set-up is about to zero the decoder-output counters at engine r5 +
                                    0x1948; mov r0, r5 */
site_gl_track_started = 0x10d388; /* the track set-up marks the output stopped, r8 the engine + 0x1000;
                                    str r0, [r8, #0x940] */
site_gl_other_decoder = 0x10ce5c; /* the next track needs another decoder, and stock stops the output: r5 the engine;
                                    ldr r0, [r4, #0xe80] */
site_gl_wav_short    = 0x4d694;  /* the WAV decoder's last read is short: r8 the slot, r6 its real bytes; mov r5, r6 */
site_gl_worker_dsp   = 0x15135c; /* the output worker is about to run the DSP on slot r2 of r3 bytes;
                                    add r1, r4, #0x88 */
site_gl_worker_bytes = 0x151364; /* the output worker has run the DSP, r0 the bytes to submit, r4 the output queue,
                                    whose slot is at + 0xdc; mov r5, r0 */
site_gl_mp3_open     = 0xd3e10;  /* the MP3 decoder's open has read the first bytes at the audio offset through the
                                    engine's file reader: r8 the buffer, r0 the bytes read, r5 the decoder, r4 the
                                    decoder + 0x3000, whose + 0xbc4 is the audio offset it seeks to next; on the COP;
                                    mov r1, r8 */
site_gl_aac_open     = 0xd46f4;  /* the AAC decoder's open has opened the engine's file reader, at [r5 + 0x18], r5
                                    the decoder; on the COP; ldr r0, [r6, #4] */
site_gl_import       = 0xb0498;  /* the importer has made track record r0, or 0, from the mhit header at sp + 0x424,
                                    in the CPU's byte order; movs r4, r0 */

/* The playing queue, ticket 0075. The music manager holds the playing queue at + 0x44, On-The-Go at + 0x48, the
   database at + 0xa70 and the browse filter byte at + 0xa78; [manager] is the preferences object and its + 4 the
   audio object, whose + 0x2a4 is the queue it plays and + 0x2a8 the playing entry. A list's root entry is at + 0x24
   and holds its track count, a halfword, at + 0x2e; an entry holds its list at + 0, its next entry at + 8 and its
   track record at + 0x20. See rainbos-4g's docs/research/up-next-queue.md. */
/* Podcast descriptions, ticket 0133 (rainbos-4g's docs/research/podcasts-on-3-1-1.md). The track importer
   0xb02a4(stream) reads the tracks' section once an import; the stream's file is the word at stream + 0x40000, and its
   byte at + 0x40083 is set when the database is big-endian. */
site_import_tracks   = 0xb02a4;  /* the track importer's first instruction, on every import: r0 the stream; push */
site_import_kind     = 0xb0770;  /* the importer has read an mhod's header and is about to switch on its kind, r0:
                                    the file is at the mhod's body, the header length at sp + 0x410, the total
                                    length at sp + 0x414, r4 the track record, r6 the stream, r7 the stream +
                                    0x40000; kind 0 seeks past the body, as for every kind Apple skips; cmp r0, #17 */
apple_browse_nth     = 0x6b614;  /* (list, order, filter, i) -> the list's i-th node in that order, or 0, as Apple's
                                    add of a row walks it with apple_browse_keep */
apple_file_tell      = 0x39a2c;  /* (file, &position): position a 64-bit byte offset; -> 0, or a negative error */
apple_text_width     = 0xd0f4c;  /* (0, text, &font, style) -> the width in pixels of UTF-8 text in the font, a pair
                                    of words, such as the one Apple's list rows measure with */

site_append          = 0x46fac;  /* apple_append's first instruction: r0 the entry to copy, r1 the target list, r2 the
                                    position; push */
apple_hold_add       = 0xaba60;  /* (manager, row) -> 0, or -0x29 when On-The-Go would pass 1,000 songs */
apple_append         = 0x46fac;  /* (entry, list, position, 0) -> the copy, or 0: position 0 is the end, or points at
                                    {parent, after}, after 0 first, -1 last, or an entry to go after */
apple_add_row        = 0x463f8;  /* (manager, browse list, order, filter, row, target): copies the row's song into
                                    target, at its end, holding the database around it */
apple_add_all        = 0x47980;  /* (manager, browse list, order, filter, target): copies every song the browse
                                    list keeps, as for an album or artist, at the end */
apple_count_all      = 0x4c440;  /* (manager, browse list, 1, &count, 0, 0): how many songs apple_add_all adds */
apple_play_order     = 0x7593c;  /* (manager) -> the order the browse list is walked in */
apple_remove         = 0x4f610;  /* (entry) -> 0, or -0x32 for an entry not in a list: sends 'dpli', unlinks the entry
                                    from its parent and its track, takes it off the counts, drops the list's order
                                    caches and frees it; a group's children first */

/* A list's order caches, ticket 0095. See rainbos-4g's docs/research/now-playing-list-memory.md. A list caches its
   tracks in order o at + 0x264 + 4 * o, each array a count at + 0xc and the entries from + 0x10. */
apple_list_build_order = 0x3a404; /* (list, order) -> 0 once + 0x264[order] holds the tracks in that order */
apple_list_resolve_order = 0x95ebc; /* (list, &order, &reverse): turns 0x27, the play order, into the list's order,
                                    2 when it is shuffled (+ 0xe4 bit 0), and sets reverse */
apple_list_valid     = 0xa47cc;  /* (list) -> nonzero for a live list */
apple_list_free_cache = 0x51788; /* (array): frees an order cache array */

/* Long names, ticket 0102. A scrolling text view, class 0x3180, keeps its step interval at + 0xe0, its start pause at
   + 0xe4, its step at + 0xe8, its offset (0 or less) at + 0xec, its text's width at + 0xf0, that plus the gap at
   + 0xf4 and the gap at + 0xf8, and at + 0x124 a byte that asks for a pause before the next step. Both functions
   hold its frame at sp + 4, {top, left, bottom, right}. */
site_marquee_stepped = 0xbd860; /* 0xbd7d8 has stepped the text and set the pause byte, and put the offset back to 0
                                   if the text and gap have gone past: r4 the view, r5 the offset after the step and
                                   before that; mov r0, r4 */
site_marquee_pause   = 0xcb934; /* 0xcb8d8 times a pause with the offset not 0, as r0 * 3 / 10: r0 the start pause,
                                   r4 the view; add r0, r0, r0, lsl #1 */

/* Chapters, ticket 0136, on ticket 0135's findings (rainbos-4g's docs/research/podcasts-on-3-1-1.md, the database
   chapter object). A track record holds its database chapter list (kind 17) as an object at + 0xa8, or 0, and its path
   below iPod_Control\Music at + 0xb0, NUL-terminated, at most 35 characters, with backslashes. */
apple_chapter_count  = 0x3d124;  /* (object) -> how many chapters */
apple_chapter_start  = 0x3d0e0;  /* (object, n) -> chapter n's start in ms, n from 1 */
apple_chapter_name   = 0x3cc40;  /* (object, ms, 'name', 0, bytes, buf) -> 0 and the name of the chapter playing at ms
                                    in buf, a halfword count of UTF-16 units and the units; -50 when the list's hedr
                                    says it has no names */
apple_play_row       = 0xa1af4;  /* (manager, row): Select on an episode, which makes the playing queue of the browse
                                    list's row alone and starts it, "1 of 1" */
apple_play_seek      = 0xa3eec;  /* (audio, ms): moves the playing track to ms, as Next does to a chapter */
/* The chapter counter on Now Playing, ticket 0141. Now Playing's string provider 0x70fa8 answers 'Str ' 0x3326, the
   counter "3 of 12" at the top left, by formatting the playing item's place in its queue into provider + 0x1480, a
   64-byte UTF-8 buffer, and 0x3323, the elapsed time, about six times a second while Now Playing shows; it asks for
   0x3326 only as Now Playing builds or redraws the counter's text view. Inside 0x70fa8 the view that asked is the
   word at sp + 0x428, and a text view's string ID is the halfword at view + 0x1c. Both chapter calls take the
   database object when the playing track has one and the AAC chapter table otherwise. */
site_np_counter      = 0x71588;  /* the provider has formatted the counter at r5, provider + 0x1480; mov r0, r5 */
site_np_elapsed      = 0x714f0;  /* the provider answers the elapsed time, r5 the provider; mov r0, r5 */
apple_audio_chapters = 0xa2384;  /* (audio, &count) -> 0 and the playing track's chapter count, or an error when it
                                    has none */
apple_audio_chapter  = 0xa2480;  /* (audio, &index, &start) -> 0, the playing chapter from 0 and its start in ms, or
                                    an error */
/* Lyrics, ticket 0142. A podcast's show notes, view 0x3309, take their title, release date, length
   and description from the provider 0x71778, 'Str ' 0x5001 to 0x5004, whose + 0x14 is the browse object. Each getter
   answers only while a podcast plays, browse object + 0x1999, and ends by passing a string object, a word holding a
   UTF-8 pointer, to 0xbca14, which gives the text. */
site_notes_title     = 0x6f030;  /* 0x5001's getter: r4 the title's string object, provider + 0x44, r5 the provider;
                                    mov r0, r4 */
site_notes_length    = 0x6eee0;  /* 0x5002's getter: r5 the length's string object, provider + 0x48, r4 the provider;
                                    mov r0, r5 */
site_notes_text      = 0x6ef88;  /* 0x5004's getter: r7 the description's string object, provider + 0x4c, r4 the
                                    provider; mov r0, r7 */
/* Script words Lyrics rewrites, ticket 0231, by address: each is bytecode, not an instruction, so none is a site.
   1.4.1's scripts are 3.1.1's with other IDs (docs/research/mini-2g-core-address-map.md): 0x767's push of script
   0x75a has its operand at the start of apple_script_rating_done; 0x7c1's podcast test, "3b 08 b9 35 01 37 39", fills
   apple_script_notes_test and half the next word; 0x7c2's push of the timer's script, "3b 07 c1", spans
   apple_script_notes_timer and the next word. */
apple_script_rating_done = 0x1a5108;
apple_script_notes_test = 0x1a6e68;
apple_script_notes_test_next = 0x1a6e6c;
apple_script_notes_timer = 0x1a6ed0;
apple_script_notes_timer_next = 0x1a6ed4;
/* A word holding the preferences object, whose + 4 is the audio object, ticket 0231: 3.1.1's 0x103c99a8, read
   from the 16 literal loads of it whose code maps to 1.4.1's. */
apple_preferences    = 0x103c9948;
site_music_tick      = 0xcaafc;  /* 0xcaae0, the browse object's music tick while something plays, about twice a
                                    second on any screen: r4 the browse object; ldrb r0, [r5, #0x91c] */

/* Hold Menu, ticket 0081 (rainbos-4g's docs/research/hold-menu.md). Script 1972, which start-up script 1780 binds to
   holding Menu, has its code-length half-word and first 14 code bytes in the four words from here. Bytecode, not an
   instruction, so not a site. */
apple_script_hold_menu = 0x1a6a08;
/* The IDs its bytecode names, ticket 0231: 1.4.1's for 3.1.1's G[0x9ac], member 0xcd and scripts 1868 and 1855,
   read from script 1972 and the alignment of the script program (docs/research/mini-2g-core-address-map.md). */
apple_global_hold      = 0x8b8;   /* G[0x8b8], the hold handler's object */
apple_member_backlight = 0xcb;    /* its member, the backlight toggle 1972 runs */
apple_function_quiet   = 0x6b8;   /* script 1720, (function): runs it with screen animations off */
apple_function_home    = 0x6ab;   /* script 1707: unwinds the screen history to the main menu's node */

/* Fast RAM that nothing writes, ticket 0231: the bottom of 0x40006100 to 0x40008000, which stayed unwritten through
   boot, the menus and playback in ticket 0228's fill-and-dump (docs/research/mini-2g-core-address-map.md); test
   probes use it as a mailbox, as on the 4G mono. */
apple_fast_spare     = 0x40006100;

/* Ticket 0232: Balance. 1.4.1's headphone gain, the codec driver's mode 2, is 0x146440(driver, 2, left, right): it
   turns the left input alone into a register value, 0x2f for 0 or else 0x3e + 59 v / 121 plus the trim half-word
   0x10412a20, clamped to 0x2f to 0x7f; returns if that equals driver + 0x74; else keeps it there and writes it to
   register [driver + 0xa], R2, with 0x180, the WM8711's LRHPBOTH and zero-cross bits, so both ears get the left
   input's gain and the right input goes unused. Apple's own balance, 0x43580's split, is always 50: the wheel's
   0xc7588 passes 50 at every step. Balance's hook sees the value about to go to R2 and writes R3 itself first. */
site_balance_hp_left = 0x1464f8; /* 0x146440 has built the R2 value at sp + 4, the register number in r1 and the
                                    driver in r0 and r4; it is about to load the value and write it; ldrh r2, [sp, #4] */
apple_wm8711_write   = 0x156e58; /* (driver, register, value) -> 0, or nonzero on an I2C error: sends a 9-bit
                                    register value to the WM8711 and keeps it in the driver's shadow */
/* Balance and Volume Limit (ticket 0230, below) both use these two. */
apple_interface      = 0x1041e7b4; /* a word: the interface object, whose + 0x18 is the preferences object and
                                    + 0x184c the ceiling Now Playing's volume bar is drawn to */
apple_volume_set     = 0xa4008;  /* (audio, level, balance, force): clamps the level to the ceiling and the balance
                                    to 0 to 100 and, if either changed or force is set, stores them and sends the
                                    codec driver the gain, as turning the wheel on Now Playing does */

/* Ticket 0230: playback extensions. Gapless, Custom EQ and Volume Limit, found by 0176's masked matching of the
   3.1.1 code that names each word or holds each site, the code around it compared by hand, and the values read in
   rainbow-emu's mini 2G (docs/research/mini-2g-core-address-map.md, "After ticket 0230"). Gapless's
   apple_preferences is ticket 0231's above, and Volume Limit's apple_interface and apple_volume_set are ticket
   0232's, at the same addresses. */
/* Custom EQ, ticket 0073. 0x14ab38 (3.1.1's 0x154074) stores the default table, 0x103925c0, in the table word, and
   the second, 0x10392e58, only when 0x1058bc returns 2, for hardware ID top halves 5, 6, 8 and 9. The mini 2G is 7,
   so it plays through the first table: 54 software biquads and the empty record 0, no codec bass or treble, which
   its WM8711 lacks. 55 records, as on the 4G. */
apple_eq_filters     = 0x103925c0;
apple_eq_filter_count = 0x103925bc;
apple_eq_filter_table = 0x1041ac48;
/* Volume Limit, ticket 0208. 1.4.1 drives the WM8711 with its own functions: the headphone gain is 0x146440 mode 2,
   which converts the left input alone as 3.1.1's 0x14fae0 does, 0x3e + 59 v / 121 + trim, skips the write when the
   result equals the word at driver + 0x74, and writes register [driver + 0xa], 2, with 0x180, so that bit 8,
   LRHPBOTH, sets the right channel too. 3.1.1's 0x14fae0 and 0x160478 have copies here, 0x1465a4 and 0x156f10, that
   the mini never runs. The driver is the static object 0x14503d54. The interface, preferences and audio objects
   hold the ceiling, the bar's copy, the level and the balance at 3.1.1's offsets. */
apple_codec_hp_cache = 0x14503dc8; /* a word, driver + 0x74: the last headphone register 0x146440 wrote, which it
                                    does not write again while it equals; 0xffff in its low half matches none */
site_codec_write     = 0x156e5c; /* the WM8711 register write 0x156e58(driver, register, value) has pushed: r0 the
                                    codec driver, r1 the register, r2 the 9-bit value it is about to send and keep,
                                    which a hook may change; on every write; mov r4, r0 */
site_reset_all_settings = 0xb81fc; /* Settings > Reset All Settings, Reset chosen: 0xb81f8, the native behind it, has
                                    pushed; r0 the interface object. Next it puts the preferences back to their
                                    defaults (0xb818c) and copies them to the interface (0xcfbd8); mov r4, r0 */
