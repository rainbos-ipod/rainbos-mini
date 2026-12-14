@ The hook stubs. Each Apple site holds `bl <stub>` in place of one instruction. A stub saves what C may change,
@ calls the core, restores, runs the instruction the bl replaced, and returns after the site. Each site is chosen so
@ that lr is free there and the replaced instruction does not depend on where it runs.
@
@ The words after each `_displaced` label must equal the stock instruction at the site; build.py checks them.

    .syntax unified
    .arm
    .section .text.hooks, "ax"

.macro HOOK name, func, displaced:vararg
    .global \name
\name:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    bl      \func
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global \name\()_displaced
\name\()_displaced:
    \displaced
    mov     pc, lr
.endm

@ The database parse driver, after its push: the data volume is mounted, and this task's stack is large.
@ r0 still holds the driver's argument, which core_boot takes.
HOOK hook_boot, core_boot, mov r4, r0

@ The importer's normal exit, after the library is in memory.
HOOK hook_import, core_import, add r0, sp, #0x64

@ The interface task's event loop, after it receives an event: several times a second, in the task that runs
@ the parse driver and most of Apple's file access.
HOOK hook_event, core_event, ldr r4, [r5, #0x20]

@ The output's audio stages (ticket 0107, audio.c). The DSP chain 0x10ca64, on the CPU's output worker, has run the
@ EQ on the slot: r6 the slot, r0 its length in bytes. core_audio(slot, bytes) runs the stages on it in place. The
@ chain pushed lr on entry and its call at 0x10cb14 spent it, so it is free.
    .global hook_dsp_out
hook_dsp_out:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    mov     r1, r0
    mov     r0, r6
    bl      core_audio
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_dsp_out_displaced
hook_dsp_out_displaced:
    mov     r4, r0
    mov     pc, lr

@ Apple's Artists count 0xd8b2c, after its push, as Artists or Album Artists opens: the extension list (list.c)
@ has gone.
HOOK hook_artists_recount, core_artists_recount, mov r4, r0

@ Disk mode's unmount, 0xb4fa8, after its push and the call that found the data volume, which spent lr: a computer
@ has set the player's configuration over USB, and 0xb4fa8 is about to unmount the volume, retrying while any file
@ on it is open (ticket 0125). core_unmount tells the extensions that asked, so that each closes its files.
HOOK hook_unmount, core_unmount, mov r4, r0

@ Apple's hold-Select add to On-The-Go, 0xaba60, at its first instruction, from every browse list: r0 the manager,
@ r1 the row, or -1 for the chosen album or artist (ticket 0133, list.c). A `b` replaces the push, since lr still
@ holds the caller's return there. core_hold(&r0) may open Options and point r0 at a stand-in that makes the add
@ return at once. Then this runs the push and goes on after it.
    .global hook_hold
hook_hold:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    add     r0, sp, #4
    bl      core_hold
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_hold_displaced
hook_hold_displaced:
    push    {r1-r7, lr}
    ldr     pc, =0xaba64
    .ltorg

@ The resource lookup 0x71c00 at its exit, before it loads the result: r5 the type, r6 the ID, and the result at
@ sp + 4, 0 if nothing in the chain answered. core_resource(type, id, &result) may replace the result. The
@ function pushed lr on entry and pops pc, so lr is free here.
    .global hook_resource
hook_resource:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    mov     r0, r5
    mov     r1, r6
    add     r2, sp, #(8 * 4 + 4)
    bl      core_resource
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_resource_displaced
hook_resource_displaced:
    ldr     r0, [sp, #4]
    mov     pc, lr

@ The About screen's version, 0x72c58, after 0x11faac has formatted Apple's version as a C string at sp + 4, in a
@ buffer of 100 bytes, and before Apple converts it for the screen (ticket 0115). core_about_version(text)
@ rewrites it. The call to 0x11faac spent lr, so it is free here.
    .global hook_about_version
hook_about_version:
    stmfd   sp!, {r0-r4, r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    add     r0, sp, #(8 * 4 + 4)
    bl      core_about_version
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r4, r12, lr}
    .global hook_about_version_displaced
hook_about_version_displaced:
    mov     r2, #0xff
    mov     pc, lr

@ The script engine's global lookup, 0x8fa5c, at its not-found exit. A `b` replaces the exit's first instruction,
@ so this runs the whole exit: it asks the core for a function object for the ID, and stores that, or nil as the
@ stock exit does, in the caller's slot. Registers as the lookup leaves them: r4 the slot, r5 the found flag, r6
@ 0, and either the untagged ID in r0 with r7 = 1, or the tagged ID in r7 when 0x126388 rejected it.
    .global hook_lookup
hook_lookup:
    cmp     r7, #1
    movne   r0, r7, asr #2
    bl      core_function_object
    movs    r1, r0
    movne   r6, #1
    ldreq   r1, =0x80000001
    mov     r0, r4
    bl      apple_store_ref
    str     r6, [r5]
    mov     r0, #1
    ldmfd   sp!, {r4-r8, pc}
    .ltorg

@ void core_sync_code(void)
@ Commits the CPU's cache to memory and then discards it, so that the next fetch of code the core wrote through
@ the window at 0x10000000 reads what it wrote. The commit does what Apple's flush at 0x642b8 does. The discard is
@ Rockbox's commit_discard_idcache for the PP502x: it points every line's status word at an address nothing uses,
@ marked valid and clean. Interrupts stay off from the commit to the end of the discard, and nothing here writes
@ to memory, so no dirty line is lost.
    .global core_sync_code
core_sync_code:
    mrs     r12, cpsr
    orr     r3, r12, #0xc0
    msr     cpsr_c, r3
    ldr     r0, =0x6000c000
    ldr     r1, [r0]
    tst     r1, #1
    beq     2f
    ldr     r1, =0xf000f044
    ldr     r2, [r1]
    orr     r2, r2, #2
    str     r2, [r1]
1:  ldr     r2, [r0]
    tst     r2, #0x8000
    bne     1b
    ldr     r0, =0xf0004000
    add     r1, r0, #0x2000
    ldr     r2, =0x009fffff
1:  str     r2, [r0], #16
    cmp     r0, r1
    bne     1b
2:  msr     cpsr_c, r12
    mov     pc, lr
    .ltorg

@ The trampoline the loader copies for each extension hook. The site holds `b` to the copy. It saves the
@ registers and the flags, calls the handler with a pointer to r0-r12 and lr, restores them, runs the
@ instruction the site held and returns after the site. The loader fills the three words marked.
    .section .rodata.trampoline, "a"
    .global ext_trampoline, ext_trampoline_end
    .global ext_trampoline_displaced, ext_trampoline_return, ext_trampoline_handler
ext_trampoline:
    stmfd   sp!, {r0-r12, lr}
    mrs     r4, cpsr
    stmfd   sp!, {r4}
    add     r0, sp, #4
    mov     lr, pc
    ldr     pc, ext_trampoline_handler
    ldmfd   sp!, {r4}
    msr     cpsr_f, r4
    ldmfd   sp!, {r0-r12, lr}
ext_trampoline_displaced:
    .word   0                       @ the site's instruction
    ldr     pc, ext_trampoline_return
ext_trampoline_return:
    .word   0                       @ the site's address plus 4
ext_trampoline_handler:
    .word   0                       @ the handler
ext_trampoline_end:
