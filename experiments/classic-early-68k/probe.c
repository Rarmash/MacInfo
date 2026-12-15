#include <Multiverse.h>

static volatile uint32_t initialized = 0x12345678;
static volatile uint32_t zeroed[8];
static volatile uint32_t *volatile relocated = zeroed;

static int check(void)
{
    if (initialized != 0x12345678 || relocated != zeroed || zeroed[7])
        return 0;
    zeroed[7] = 100000u / (initialized & 0x0fu);
    if (zeroed[7] != 12500u) return 0;
    /* The original lookup is itself documented. Never ask it to determine
       availability of later calls: old OS/Toolbox trap numbers can collide. */
    if (LMGetROM85() < 0) {
        ProcPtr fallback = GetTrapAddress(0xA89F); /* Unimplemented */
        ProcPtr allocation = GetTrapAddress(0xA11E); /* NewPtr */
        ProcPtr graphics = GetTrapAddress(0xA86E); /* InitGraf */
        if (!fallback || !allocation || !graphics || allocation == fallback ||
            graphics == fallback || allocation == graphics) return 0;
    }
    return 1;
}

int main(void)
{
    const int good = check();
#ifndef MACINFO_EARLY_WINDOW_PROBE
    SysBeep(good ? 8 : 35);
#else
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitCursor();
    const Rect bounds = {64, 54, 155, 425};
    const unsigned char title[] = {13, 'M','a','c','I','n','f','o',' ','P','r','o','b','e'};
    WindowPtr window = NewWindow(NULL, &bounds, title, true, noGrowDocProc,
                                 (WindowPtr)-1, false, 0);
    if (!window) { SysBeep(35); return 1; }
    SetPort((GrafPtr)window);
    const char *status = good ? "Startup checks passed. Click to quit." : "Startup checks FAILED. Click to quit.";
    for (;;) {
        EventRecord event;
        SystemTask();
        if (!GetNextEvent(everyEvent, &event)) continue;
        if (event.what == mouseDown) break;
        if (event.what != updateEvt || (WindowPtr)event.message != window) continue;
        BeginUpdate(window);
        MoveTo(12, 35);
        short count = 0;
        while (status[count]) ++count;
        DrawText((Ptr)status, 0, count);
        EndUpdate(window);
    }
    DisposeWindow(window);
#endif
    return !good;
}
