#include "native_compatibility.h"

/* Inspect these values in a debugger or use the window for a basic smoke test. */
volatile ClassicCapabilities observed;
volatile int short_toolbox_table, later_trap_available, list_package;
static volatile long startup_bss;
static const char *volatile startup_data = "Startup: initialized data and zero BSS";

int main(void)
{
    const int startup_ok = startup_bss == 0 && startup_data[0] == 'S';
    observed = classic_capabilities();
    short_toolbox_table = classic_trap_address(0xAA6E, 1) == classic_trap_address(0xA86E, 1);
    /* Slot aliases InitGraf on a 512-entry table. Never execute it. */
    later_trap_available = classic_trap_available(classic_trap_address, 0xAA6E);
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    TEInit();
    InitDialogs(0);
    InitCursor();

    list_package = classic_list_package();
    Rect bounds = {50, 20, 205, 447};
    WindowPtr window = NewWindow(NULL, &bounds, "\pMacInfo System 3-6 probe (press Q)",
                                 1, documentProc, (WindowPtr)-1, 0, 0);
    if (!window)
        return 1;
    int use_wait = observed.wait_next_event;
    for (;;) {
        EventRecord event;
        if (!classic_event(use_wait, &event))
            continue;
        if (event.what == keyDown) {
            if ((event.message & charCodeMask) == 'q')
                break;
            if ((event.message & charCodeMask) == 'f') {
                use_wait = 0;
                InvalRect(&window->portRect);
            }
        }
        if (event.what == updateEvt) {
            SetPort(window);
            BeginUpdate(window);
            MoveTo(12, 22);
            DrawString(startup_ok ? "\pStartup BSS/data OK" : "\pStartup BSS/data failed");
            MoveTo(12, 43);
            DrawString(observed.gestalt ? "\pGestalt trap available" : "\pGestalt trap unavailable");
            MoveTo(12, 64);
            DrawString(!observed.sysenvirons_status ? "\pSysEnvirons succeeded" : "\pSysEnvirons unused or unavailable");
            MoveTo(12, 85);
            DrawString(short_toolbox_table && later_trap_available ? "\pUnexpected Toolbox alias" :
                                                                     "\pNo false positive on short Toolbox table");
            MoveTo(12, 106);
            DrawString(use_wait ? "\pWaitNextEvent (F forces polling)" : "\pSystemTask and GetNextEvent");
            MoveTo(12, 127);
            DrawString(observed.early_rom ? "\pROM/System fallback active" : "\pGestalt/SysEnvirons or no fallback");
            MoveTo(12, 148);
            DrawString(list_package ? "\pList Manager package and LDEF present" : "\pList Manager resources unavailable");
            EndUpdate(window);
        }
    }
    DisposeWindow(window);
    return 0;
}
