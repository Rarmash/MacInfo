#ifndef MACINFO_CLASSIC_NATIVE_COMPATIBILITY_H
#define MACINFO_CLASSIC_NATIVE_COMPATIBILITY_H

#include <Multiverse.h>
#include "compatibility.h"

#if defined(__m68k__)
static inline uintptr_t classic_trap_address(uint16_t trap, int toolbox)
{
    return (uintptr_t)(toolbox ? GetToolboxTrapAddress(trap & 0x03ff) :
                                     GetOSTrapAddress(trap & 0x00ff));
}
#endif

static inline ClassicCapabilities classic_capabilities(void)
{
    ClassicCapabilities result = {0};
    result.sysenvirons_status = ClassicEnvironmentUnavailable;
#if defined(__m68k__)
    result.gestalt = classic_trap_available(classic_trap_address, TrapGestalt);
    result.wait_next_event = classic_trap_available(classic_trap_address, TrapWaitNextEvent);
    long version = 0;
    /* Use SysEnvirons on the early native systems only. Its processor
       identifiers cannot establish the hardware ISA under PPC emulation. */
    if ((!result.gestalt || (!Gestalt(gestaltSystemVersion, &version) && version < 0x0700)) &&
        classic_trap_available(classic_trap_address, TrapSysEnvirons)) {
        SysEnvRec environment = {0};
        result.sysenvirons_status = SysEnvirons(1, &environment);
        if (!result.sysenvirons_status) {
            result.system_version = environment.systemVersion;
            result.machine = environment.machineType;
            result.processor = environment.processor;
            result.fpu = environment.hasFPU;
            result.color = environment.hasColorQD;
        }
    }
#else
    result.gestalt = 1;
    result.wait_next_event = 1;
#endif
    return result;
}

static inline Boolean classic_event(int wait_next_event, EventRecord *event)
{
#if defined(__m68k__)
    if (!wait_next_event) {
        SystemTask();
        return GetNextEvent(everyEvent, event);
    }
#else
    (void)wait_next_event;
#endif
    return WaitNextEvent(everyEvent, event, 30, NULL);
}

#endif
