/* Standalone classic Scrap Manager probe. No MacInfo code or resources. */
#include <Multiverse.h>

#define ROW "CLIP-PROBE|0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ|end\r"
#define FOUR ROW ROW ROW ROW
#define SIXTEEN FOUR FOUR FOUR FOUR
static const char payload[] = SIXTEEN SIXTEEN;

struct Trace {
    unsigned long magic, count;
    long cleared, put, queried;
    short state, volume, volume_status, reserved;
    long scrap_size;
    unsigned long final;
};

void __attribute__((noreturn)) _start(void)
{
    volatile struct Trace trace = {0,0,0,0,0,0,0,0,0,0,0};
    LONGINT offset, until;
    short volume;
    trace.count = PAYLOAD_SIZE;
    trace.cleared = ZeroScrap();
    trace.put = PutScrap(PAYLOAD_SIZE, 'TEXT', (Ptr)payload);
    trace.queried = GetScrap(NULL, 'TEXT', &offset);
    PScrapStuff info = InfoScrap();
    if (info) {
        trace.state = info->scrapState;
        trace.scrap_size = info->scrapSize;
    }
    ParamBlockRec v = {0};
    trace.volume_status = PBGetVolSync(&v);
    volume = v.volumeParam.ioVRefNum;
    trace.volume = volume;
    trace.final = 0x50524245; /* PRBE */
    trace.magic = 0x41534350; /* ASCP */
    __asm__ volatile("" : : "a"(&trace) : "memory");
    Delay(110, &until);
    __asm__ volatile(".short 0xA9F4" : : "a"(&trace) : "memory");
    __builtin_unreachable();
}
