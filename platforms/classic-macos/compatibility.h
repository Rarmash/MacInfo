#ifndef MACINFO_CLASSIC_COMPATIBILITY_H
#define MACINFO_CLASSIC_COMPATIBILITY_H

#include <stdint.h>

typedef uintptr_t (*TrapAddress)(uint16_t trap, int toolbox);

enum { TrapGestalt = 0xA1AD, TrapSysEnvirons = 0xA090, TrapWaitNextEvent = 0xA860 };
int classic_trap_available(TrapAddress address, uint16_t trap);
const char *sysenvirons_machine(short machine);
const char *sysenvirons_processor(short processor);
uint32_t classic_plus_ram(short machine, uint32_t mem_top);

typedef struct {
    int gestalt;
    int wait_next_event;
    int sysenvirons_status;
    uint16_t system_version;
    short machine, processor;
    int early_rom, legacy_hfs;
    uint32_t mem_top;
    int fpu, color;
} ClassicCapabilities;

uint16_t classic_early_version(short rom85, uint16_t sys_version);
int classic_hfs_active(short fcb_length);

enum { ClassicSelectorUnavailable = -5551, ClassicEnvironmentUnavailable = -5500 };

#endif
