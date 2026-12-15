#ifndef MACINFO_TEST_MULTIVERSE_H
#define MACINFO_TEST_MULTIVERSE_H

/* Declarations for the native compatibility adapter's host fixtures. */
#include <stddef.h>
#include <stdint.h>

typedef short OSErr;
typedef int Boolean;
typedef struct { int what; } EventRecord;
typedef struct {
    short systemVersion, machineType, processor;
    Boolean hasFPU, hasColorQD;
} SysEnvRec;

enum { gestaltSystemVersion = 1, everyEvent = -1 };
uintptr_t GetToolboxTrapAddress(uint16_t index);
uintptr_t GetOSTrapAddress(uint16_t index);
OSErr Gestalt(int selector, long *value);
OSErr SysEnvirons(int version, SysEnvRec *result);
short LMGetROM85(void);
short LMGetSysVersion(void);
short LMGetFSFCBLen(void);
unsigned LMGetCPUFlag(void);
void *LMGetMemTop(void);
void *GetResource(uint32_t type, short id);
void Delay(long ticks, long *result);
void SystemTask(void);
Boolean GetNextEvent(int mask, EventRecord *event);
Boolean WaitNextEvent(int mask, EventRecord *event, int sleep, void *region);

#endif
