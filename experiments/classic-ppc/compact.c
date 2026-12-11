#include <Multiverse.h>
#include <string.h>

int main(void)
{
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    TEInit();
    InitDialogs(0);
    InitCursor();

    long quickdraw;
    Boolean monochrome = Gestalt(gestaltQuickdrawVersion, &quickdraw) == noErr &&
                         quickdraw == gestaltOriginalQD;
    Rect screen = qd.screenBits.bounds;
    Rect bounds = {screen.top + 44, screen.left + 12,
                   screen.bottom - 20, screen.right - 12};
    WindowPtr window = NewWindow(NULL, &bounds, "\pSystem 7 Toolbox probe", 1,
                                 documentProc, (WindowPtr)-1, 1, 0);
    if (!window)
        return 1;
    SetPort(window);
    Rect view = {25, 16, 145, 226};
    Rect cells = {0, 0, 1, 1};
    ListHandle list = LNew(&view, &cells, (Point){17, 350}, 0, window, 1, 0, 1, 1);
    if (!list) {
        DisposeWindow(window);
        return 2;
    }
    const char *label = monochrome ? "Original QuickDraw: 1-bit" : "QuickDraw screen";
    LSetCell((Ptr)label, strlen(label), (Cell){0, 0}, list);
    Boolean done = 0;
    while (!done) {
        EventRecord event;
        if (!WaitNextEvent(everyEvent, &event, 30, NULL))
            continue;
        if (event.what == updateEvt && (WindowPtr)event.message == window) {
            BeginUpdate(window);
            LUpdate(window->visRgn, list);
            DrawGrowIcon(window);
            EndUpdate(window);
        } else if (event.what == activateEvt) {
            LActivate(event.modifiers & activeFlag, list);
        } else if (event.what == keyDown && (event.modifiers & cmdKey) &&
                   (event.message & charCodeMask) == 'q') {
            done = 1;
        }
    }
    LDispose(list);
    DisposeWindow(window);
    return 0;
}
