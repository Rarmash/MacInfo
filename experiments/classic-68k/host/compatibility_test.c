#include <assert.h>
#include <string.h>
#include <Multiverse.h>

/* Exercise the 68k adapter with Toolbox calls simulated below. */
#define __m68k__ 1
#include "native_compatibility.h"
#undef __m68k__

static int short_table, wait_trap, gestalt_trap, environs_trap, environs_error;
static int task_calls, poll_calls, wait_calls, gestalt_calls;
static long system_version;
static short rom, sys_version, fcb_length;
static int pack_trap, pack_resource, ldef_resource, no_event, delay_calls;

short LMGetROM85(void) { return rom; }
short LMGetSysVersion(void) { return sys_version; }
short LMGetFSFCBLen(void) { return fcb_length; }
unsigned LMGetCPUFlag(void) { return 0; }
void *LMGetMemTop(void) { return (void *)(uintptr_t)(512 * 1024); }

void *GetResource(uint32_t type, short id)
{
    assert(pack_trap && id == 0);
    return (void *)(uintptr_t)(type == 'PACK' ? pack_resource : ldef_resource);
}

void Delay(long ticks, long *result)
{
    assert(no_event && ticks == 1 && result);
    delay_calls++;
}

uintptr_t GetToolboxTrapAddress(uint16_t index)
{
    assert(index < 1024);
    if (short_table)
        index &= 511;
    if (index == 0x06e || index == 0x26e)
        return index + 10;
    if (index == 0x1e7 && pack_trap)
        return 4;
    if (index == 0x060 && wait_trap)
        return 2;
    return 1;
}

uintptr_t GetOSTrapAddress(uint16_t index)
{
    assert(index < 256);
    return (index == 0xad && gestalt_trap) || (index == 0x90 && environs_trap) ? 3 : 1;
}

OSErr Gestalt(int selector, long *value)
{
    assert(gestalt_trap && selector == gestaltSystemVersion);
    gestalt_calls++;
    *value = system_version;
    return 0;
}

OSErr SysEnvirons(int version, SysEnvRec *result)
{
    assert(environs_trap && version == 1);
    *result = (SysEnvRec){0x0603, 2, 1, 0, 0};
    return environs_error;
}

void SystemTask(void) { task_calls++; }

Boolean GetNextEvent(int mask, EventRecord *event)
{
    assert(mask == everyEvent && task_calls == poll_calls + 1);
    poll_calls++;
    event->what = 1;
    return !no_event;
}

Boolean WaitNextEvent(int mask, EventRecord *event, int sleep, void *region)
{
    assert(wait_trap && mask == everyEvent && sleep == 30 && !region);
    wait_calls++;
    event->what = 2;
    return 1;
}

int main(void)
{
    short_table = environs_trap = 1;
    assert(!classic_trap_available(classic_trap_address, 0xAA6E));
    assert(classic_trap_available(classic_trap_address, 0xA86E));
    ClassicCapabilities early = classic_capabilities();
    assert(!early.gestalt && !early.wait_next_event && !early.sysenvirons_status && !gestalt_calls);
    assert(early.system_version == 0x0603 && !early.color && !early.fpu);
    assert(!strcmp(sysenvirons_machine(early.machine), "Macintosh Plus"));
    assert(!strcmp(sysenvirons_processor(early.processor), "Motorola 68000"));
    assert(!sysenvirons_machine(0) && !sysenvirons_processor(6));
    assert(classic_plus_ram(early.machine, 1024 * 1024) == 1024 * 1024);
    assert(!classic_plus_ram(9, 1024 * 1024) && !classic_plus_ram(2, 1024 * 1024 + 1));
    EventRecord event;
    assert(classic_event(early.wait_next_event, &event) && event.what == 1);
    assert(task_calls == 1 && poll_calls == 1 && !wait_calls);

    environs_error = -50;
    assert(classic_capabilities().sysenvirons_status == -50);
    environs_trap = 0;
    assert(classic_capabilities().sysenvirons_status == ClassicEnvironmentUnavailable);

    rom = 0x7fff;
    sys_version = 0x0320;
    fcb_length = -1;
    ClassicCapabilities system3 = classic_capabilities();
    assert(system3.early_rom && system3.system_version == 0x0320);
    assert(system3.processor == 1 && !system3.machine && !system3.color);
    assert(system3.mem_top == 512 * 1024 && !system3.legacy_hfs);
    fcb_length = 94;
    assert(classic_capabilities().legacy_hfs);
    rom = -1;
    assert(!classic_capabilities().early_rom);
    assert(!classic_early_version(0x7fff, 0x03a0));
    assert(!classic_list_package());
    pack_trap = 1;
    assert(!classic_list_package());
    pack_resource = 1;
    assert(!classic_list_package());
    ldef_resource = 1;
    assert(classic_list_package());
    no_event = 1;
    assert(!classic_event(system3.wait_next_event, &event) && delay_calls == 1);
    no_event = 0;

    short_table = 0;
    environs_trap = wait_trap = gestalt_trap = 1;
    system_version = 0x0608;
    environs_error = 0;
    assert(classic_trap_available(classic_trap_address, 0xAA6E));
    ClassicCapabilities late = classic_capabilities();
    assert(late.gestalt && late.wait_next_event && !late.sysenvirons_status && gestalt_calls == 1);
    assert(classic_event(late.wait_next_event, &event) && event.what == 2);
    assert(task_calls == 2 && poll_calls == 2 && wait_calls == 1);
    system_version = 0x0755;
    assert(classic_capabilities().sysenvirons_status == ClassicEnvironmentUnavailable);
    return 0;
}
