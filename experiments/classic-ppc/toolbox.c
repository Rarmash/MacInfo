#include <Dialogs.h>
#include <Events.h>
#include <Fonts.h>
#include <Gestalt.h>
#include <Menus.h>
#include <Quickdraw.h>
#include <Resources.h>
#include <TextEdit.h>
#include <Windows.h>

int main(void)
{
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    TEInit();
    InitDialogs(0);
    InitCursor();

#if PROBE_GESTALT
    long version = 0;
    if (Gestalt(gestaltSystemVersion, &version) != noErr || version == 0)
        return 1;
#endif

#if PROBE_RESOURCE
    Handle marker = GetResource('MInf', 128);
    if (!marker)
        return 2;
    ReleaseResource(marker);
#endif

#if PROBE_WINDOW
    Rect bounds;
    SetRect(&bounds, 50, 60, 410, 220);
    WindowPtr window = NewWindow(0, &bounds, "\pMacInfo Toolbox probe", 1,
                                 documentProc, (WindowPtr)-1, 1, 0);
    if (!window)
        return 3;
#if PROBE_MENU
    MenuHandle menu = NewMenu(128, "\pFile");
    if (!menu) {
        DisposeWindow(window);
        return 4;
    }
    AppendMenu(menu, "\pQuit/Q");
    InsertMenu(menu, 0);
    DrawMenuBar();
#endif

    Boolean done = 0;
    while (!done) {
        EventRecord event;
        if (!WaitNextEvent(everyEvent, &event, 30, 0))
            continue;
        if (event.what == updateEvt) {
            SetPort(window);
            BeginUpdate(window);
            MoveTo(16, 30);
            DrawString("\pClassic Mac OS");
            EndUpdate(window);
        }
        if (event.what == keyDown && (event.modifiers & cmdKey) &&
            (event.message & charCodeMask) == 'q')
            done = 1;
        if (event.what == mouseDown) {
            WindowPtr hit;
            short part = FindWindow(event.where, &hit);
            if (part == inGoAway && hit == window && TrackGoAway(hit, event.where))
                done = 1;
#if PROBE_MENU
            if (part == inMenuBar) {
                unsigned long choice = MenuSelect(event.where);
                if (choice == ((128UL << 16) | 1UL))
                    done = 1;
                HiliteMenu(0);
            }
#endif
        }
    }
#if PROBE_MENU
    DeleteMenu(128);
    DisposeMenu(menu);
#endif
    DisposeWindow(window);
#endif
    return 0;
}
