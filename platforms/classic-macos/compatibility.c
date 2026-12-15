#include "compatibility.h"
#include "snapshot.h"

int classic_trap_available(TrapAddress address, uint16_t trap)
{
    const int toolbox = (trap & 0x0800) != 0;
    const unsigned index = trap & (toolbox ? 0x03ff : 0x00ff);
    if (toolbox && index >= 0x0200 &&
        address(0xAA6E, 1) == address(0xA86E, 1))
        return 0;
    return address(trap, toolbox) != address(0xA89F, 1);
}

const char *sysenvirons_machine(short machine)
{
    switch (machine) {
    case 1: return "Macintosh 512Ke";
    case 2: return "Macintosh Plus";
    case 3: return "Macintosh SE";
    case 4: case 5: case 6: case 9: case 11: return "Macintosh II family";
    case 7: return "Macintosh SE/30";
    case 8: return "Macintosh Portable";
    default: return 0;
    }
}

const char *sysenvirons_processor(short processor)
{
    return processor >= 1 && processor <= 5 ? cpu_name(processor - 1) : 0;
}

uint32_t classic_plus_ram(short machine, uint32_t mem_top)
{
    /* The Plus has contiguous RAM starting at zero. MemTop must be an
       aligned boundary in its documented four-megabyte RAM address range. */
    return machine == 2 && mem_top && mem_top <= 4u * 1024 * 1024 &&
           !(mem_top & (128u * 1024 - 1)) ? mem_top : 0;
}
