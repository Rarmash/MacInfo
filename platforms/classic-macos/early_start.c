/* A C-only single-segment application does not need Retro68's generic
   constructor/atexit/newlib exit path. Finder has already established the
   A5 world and stack when the CODE 1 trampoline reaches this frame.
   The inherited relocator initializes BSS; do not touch globals before it. */
#include <Multiverse.h>
#include "Retro68Runtime.h"

int main(void);

void __attribute__((noreturn)) _start(void)
{
    RETRO68_RELOCATE();
    (void)main();
    Retro68FreeGlobals();
    __asm__ volatile(".short 0xA9F4" ::: "memory"); /* ExitToShell */
    __builtin_unreachable();
}
