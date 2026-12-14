/* A test extension, from the 4G's ticket 0035: Music > Composers runs an extension function. Not part of the core.
 * It registers one function, points the Composers item's action word at its ID, counts calls in a debug block, and
 * logs the first calls to RainbOS\load.txt. */

#include "rainbos.h"

/* Free RAM above the core, below Apple's statics: magic, calls, the value to return, nargs, argv[0], receiver. */
#define dbg ((volatile rainbos_u32 *)0x10381000)
/* The Composers item's action word in 1.4.1's Menu 0x25ee, which holds script 0x790. */
#define COMPOSERS_ACTION 0x19de40
#define LOGGED_CALLS 3

static const struct rainbos_api *rb;

static int choose(rainbos_u32 receiver, rainbos_u32 nargs, rainbos_u32 *argv, rainbos_u32 *result)
{
    (void)result;
    dbg[1]++;
    dbg[3] = nargs;
    dbg[4] = nargs ? argv[0] : 0;
    dbg[5] = receiver;
    if (dbg[1] <= LOGGED_CALLS)
        rb->log("menu: Composers chosen, the extension function ran");
    return (int)dbg[2];
}

void rainbos_init(const struct rainbos_api *api)
{
    unsigned id = api->register_function(choose);
    rb = api;
    dbg[0] = 0x35353535;
    dbg[1] = 0;
    dbg[2] = 1;
    if (!id || api->patch_word(COMPOSERS_ACTION, RAINBOS_TAG_ID(0x790), RAINBOS_TAG_ID(id)))
        return;
    api->log("menu: Composers runs an extension function");
}
