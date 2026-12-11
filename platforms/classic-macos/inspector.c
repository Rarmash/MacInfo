#include "snapshot.h"

#include <Multiverse.h>
#include <string.h>

enum { AppleMenu = 128, FileMenu, EditMenu };
/* Documented QuickDraw gdFlags bit indices absent from Multiversal. */
enum { ScreenDeviceBit = 13, ScreenActiveBit = 15 };
static Snapshot snapshot;
static WindowPtr window;
static ListHandle navigation, details;
static unsigned section, selection;
static Boolean detail_focus, done;
static char export_text[SectionCount * RowLimit * 120 + 512];

static void text(unsigned group, const char *label, const char *value, State state)
{
    Reading *row = add_reading(&snapshot, group, label, state, 0);
    if (row && value) {
        size_t length = strlen(value);
        if (length >= sizeof(row->value))
            length = sizeof(row->value) - 1;
        memcpy(row->value, value, length);
        row->value[length] = 0;
    }
}

static void number(unsigned group, const char *label, uint64_t value)
{
    char output[21];
    decimal(output, value);
    text(group, label, output, Available);
}

static State gestalt_state(OSErr error)
{
    return !error ? Available : error == gestaltUndefSelectorErr ? Unavailable : ReadingError;
}

static void missing(unsigned group, const char *label, OSErr error)
{
    add_reading(&snapshot, group, label, gestalt_state(error), error);
}

static const char *cpu_name(long value)
{
    switch (value) {
    case gestaltCPU601: return "PowerPC 601";
    case gestaltCPU603: return "PowerPC 603";
    case gestaltCPU603e: return "PowerPC 603e";
    case gestaltCPU603ev: return "PowerPC 603ev";
    case gestaltCPU604: return "PowerPC 604";
    case gestaltCPU604e: return "PowerPC 604e";
    case gestaltCPU604ev: return "PowerPC 604ev";
    case gestaltCPU750: return "PowerPC 740/750 (G3)";
    /* Apple Gestalt.h identifiers absent from Multiversal. */
    case 0x010C: case 0x0110: case 0x0111: case 0x0112: return "PowerPC G4";
    case 0x0120: return "PowerPC 750FX (G3)";
    default: return NULL;
    }
}

static const char *machine_family(long value)
{
    /* Apple Gestalt.h machine identifiers. NewWorld is a shared identifier. */
    switch (value) {
    case 312: case 313: case 314: return "PowerBook G3";
    case 406: return "NewWorld Macintosh";
    case 510: return "Power Macintosh G3";
    default: return NULL;
    }
}

static void collect(void)
{
    memset(&snapshot, 0, sizeof(snapshot));
    long value = 0;
    OSErr error = Gestalt(gestaltSystemVersion, &value);
    if (!error) {
        char version[32], major[21];
        decimal(major, (value >> 8 & 15) + 10 * (value >> 12 & 15));
        size_t length = strlen(major);
        memcpy(version, major, length);
        version[length++] = '.';
        version[length++] = '0' + (value >> 4 & 15);
        version[length++] = '.';
        version[length++] = '0' + (value & 15);
        version[length] = 0;
        text(0, "System version", version, Available);
    } else missing(0, "System version", error);
    error = Gestalt(gestaltMachineType, &value);
    if (!error) {
        const char *family = machine_family(value);
        number(0, "Machine identifier", (uint32_t)value);
        text(0, "Macintosh family", family, family ? Available : Unavailable);
    } else {
        missing(0, "Machine identifier", error);
        text(0, "Macintosh family", NULL, Unavailable);
    }
    error = Gestalt(gestaltSysArchitecture, &value);
    if (!error)
        text(0, "Hardware architecture", value == gestaltPowerPC ? "PowerPC" : NULL,
             value == gestaltPowerPC ? Available : Unavailable);
    else missing(0, "Hardware architecture", error);
    text(0, "Process architecture", "PowerPC (32-bit CFM)", Available);

    error = Gestalt(gestaltNativeCPUtype, &value);
    if (!error) {
        const char *name = cpu_name(value);
        text(1, "Processor", name, name ? Available : Unavailable);
        number(1, "Gestalt CPU identifier", (uint32_t)value);
    } else missing(1, "Processor", error);
    text(1, "Clock frequency", NULL, Unavailable);

    error = Gestalt(gestaltPhysicalRAMSize, &value);
    if (!error) number(2, "Physical RAM (bytes)", (uint32_t)value);
    else missing(2, "Physical RAM (bytes)", error);
    error = Gestalt(gestaltLogicalRAMSize, &value);
    if (!error) number(2, "Logical RAM (bytes)", (uint32_t)value);
    else missing(2, "Logical RAM (bytes)", error);
    error = Gestalt(gestaltVMAttr, &value);
    if (!error) text(2, "Virtual memory", value & gestaltVMPresent ? "Enabled" : "Disabled", Available);
    else missing(2, "Virtual memory", error);
    Size free_bytes = FreeMem();
    if (free_bytes >= 0) number(2, "Application heap free (bytes)", (uint32_t)free_bytes);
    else add_reading(&snapshot, 2, "Application heap free (bytes)", ReadingError, 0);
    text(2, "Application partition size", NULL, Unavailable);
    text(2, "System-wide free RAM", NULL, Unavailable);

    text(3, "Video adapter", NULL, Unavailable);
    text(3, "Video memory", NULL, Unavailable);
    text(3, "Metal", NULL, NotApplicable);

    text(4, "Physical drives", NULL, Unavailable);
    for (short index = 1; snapshot.count[4] + 3 <= RowLimit; ++index) {
        HParamBlockRec block = {0};
        Str255 name;
        block.volumeParam.ioNamePtr = name;
        block.volumeParam.ioVolIndex = index;
        error = PBHGetVInfoSync(&block);
        if (error == nsvErr)
            break;
        if (error) {
            add_reading(&snapshot, 4, "Volume enumeration", ReadingError, error);
            break;
        }
        set_pascal_reading(add_reading(&snapshot, 4, "Mounted volume", Available, 0), name);
        uint64_t total, free;
        long bytes = block.volumeParam.ioVAlBlkSiz;
        if (bytes > 0 && block.volumeParam.ioVFrBlk <= block.volumeParam.ioVNmAlBlks &&
            allocation_bytes(block.volumeParam.ioVNmAlBlks, bytes, &total) &&
            allocation_bytes(block.volumeParam.ioVFrBlk, bytes, &free)) {
            number(4, "Reported capacity (bytes)", total);
            number(4, "Reported free (bytes)", free);
        } else add_reading(&snapshot, 4, "Volume allocation", ReadingError, 0);
    }

    error = Gestalt(gestaltQuickdrawVersion, &value);
    if (!error && value >= gestalt8BitQD) {
        for (GDHandle device = GetDeviceList(); device && snapshot.count[5] + 3 <= RowLimit;
             device = GetNextDevice(device)) {
            if (!TestDeviceAttribute(device, ScreenDeviceBit) ||
                !TestDeviceAttribute(device, ScreenActiveBit))
                continue;
            const Rect rect = (**device).gdRect;
            PixMapHandle pixmap = (**device).gdPMap;
            text(5, "Display", device == GetMainDevice() ? "Main" : "Additional", Available);
            if (rect.right > rect.left && rect.bottom > rect.top) {
                char width[21], height[21], dimensions[45];
                decimal(width, rect.right - rect.left);
                decimal(height, rect.bottom - rect.top);
                strcpy(dimensions, width);
                strcat(dimensions, " x ");
                strcat(dimensions, height);
                text(5, "Logical bounds", dimensions, Available);
            } else text(5, "Logical bounds", NULL, ReadingError);
            if (pixmap && (**pixmap).pixelSize > 0)
                number(5, "Pixel depth (bits)", (**pixmap).pixelSize);
        }
    }
    if (!snapshot.count[5])
        text(5, "Display inventory", NULL, Unavailable);
    error = Gestalt(gestaltPowerMgrAttr, &value);
    if (!error) {
        text(6, "Power Manager", value & 1 ? "Present" : "Absent", Available);
        number(6, "Power Manager attributes", (uint32_t)value);
    }
    else missing(6, "Power Manager attributes", error);
    text(6, "Battery inventory", NULL, Unavailable);
    text(6, "Power-source state", NULL, Unavailable);
}

static void set_cell(ListHandle list, short row, const char *value)
{
    Cell cell = { row, 0 };
    LSetCell((Ptr)value, strlen(value), cell, list);
}

static void fill_details(void)
{
    LSetDrawingMode(0, details);
    LDelRow(0, 0, details);
    LAddRow(snapshot.count[section], 0, details);
    for (unsigned index = 0; index < snapshot.count[section]; ++index) {
        const Reading *row = &snapshot.rows[section][index];
        char line[180];
        strcpy(line, row->label);
        strcat(line, ": ");
        strcat(line, reading_value(row));
        set_cell(details, index, line);
    }
    selection = 0;
    if (snapshot.count[section])
        LSetSelect(1, (Cell){0, 0}, details);
    LSetDrawingMode(1, details);
    InvalRect(&window->portRect);
}

static void choose_section(unsigned index)
{
    LSetSelect(0, (Cell){section, 0}, navigation);
    section = index;
    LSetSelect(1, (Cell){section, 0}, navigation);
    fill_details();
}

static void copy(const char *text, size_t length)
{
    if (ZeroScrap() || PutScrap(length, 'TEXT', (Ptr)text))
        SysBeep(1);
}

static void menu_choice(long result)
{
    short menu = (uint32_t)result >> 16, item = (uint16_t)result;
    if (menu == AppleMenu && item == 1) {
        DialogPtr about = GetNewDialog(128, NULL, (WindowPtr)-1);
        if (about) {
            short button;
            do ModalDialog(NULL, &button); while (button != 1);
            DisposeDialog(about);
            SetPort(window);
        }
    } else if (menu == AppleMenu && item > 2) {
        Str255 name;
        GetMenuItemText(GetMenuHandle(AppleMenu), item, name);
        OpenDeskAcc(name);
    } else if (menu == FileMenu && item == 1) {
        collect();
        fill_details();
    } else if (menu == FileMenu && item == 3) {
        done = 1;
    } else if (menu == EditMenu && item == 1 && selection < snapshot.count[section]) {
        const char *value = reading_value(&snapshot.rows[section][selection]);
        copy(value, strlen(value));
    } else if (menu == EditMenu && (item == 3 || item == 4)) {
        size_t length = summary(&snapshot, item == 4, export_text, sizeof(export_text));
        copy(export_text, length);
    }
    HiliteMenu(0);
}

static void menus(void)
{
    MenuHandle apple = NewMenu(AppleMenu, "\p\024");
    AppendMenu(apple, "\pAbout MacInfo;(-");
    AppendResMenu(apple, 'DRVR');
    InsertMenu(apple, 0);
    MenuHandle file = NewMenu(FileMenu, "\pFile");
    AppendMenu(file, "\pRefresh/R;(-;Quit/Q");
    InsertMenu(file, 0);
    MenuHandle edit = NewMenu(EditMenu, "\pEdit");
    AppendMenu(edit, "\pCopy Value/C;(-;Copy System Summary;Copy Diagnostic Summary");
    InsertMenu(edit, 0);
    DrawMenuBar();
}

static void select_detail(unsigned index)
{
    LSetSelect(0, (Cell){selection, 0}, details);
    selection = index;
    LSetSelect(1, (Cell){selection, 0}, details);
    LAutoScroll(details);
}

static void handle_key(const EventRecord *event)
{
    char key = event->message & charCodeMask;
    if (event->modifiers & cmdKey) {
        menu_choice(MenuKey(key));
    } else if (key == '\t') {
        detail_focus = !detail_focus;
    } else if (key == 30 || key == 31) {
        int delta = key == 30 ? -1 : 1;
        int next = (detail_focus ? selection : section) + delta;
        unsigned limit = detail_focus ? snapshot.count[section] : SectionCount;
        if (next >= 0 && (unsigned)next < limit) {
            if (detail_focus) select_detail(next);
            else choose_section(next);
        }
    }
}

static void mouse(EventRecord *event)
{
    WindowPtr hit;
    short part = FindWindow(event->where, &hit);
    if (part == inMenuBar) {
        menu_choice(MenuSelect(event->where));
    } else if (part == inSysWindow) {
        SystemClick(event, hit);
    } else if (part == inDrag) {
        DragWindow(hit, event->where, &qd.screenBits.bounds);
    } else if (part == inGoAway && hit == window && TrackGoAway(hit, event->where)) {
        done = 1;
    } else if (part == inGrow && hit == window) {
        Rect limits = { 180, 400, 900, 1200 };
        long size = GrowWindow(hit, event->where, &limits);
        if (size) {
            SizeWindow(hit, (uint16_t)size, ((uint32_t)size >> 16), 1);
            LSize(106, ((uint32_t)size >> 16) - 44, navigation);
            LSize((uint16_t)size - 152, ((uint32_t)size >> 16) - 44, details);
            LCellSize((Point){17, (uint16_t)size - 152}, details);
            InvalRect(&window->portRect);
        }
    } else if (part == inContent && hit == window) {
        if (FrontWindow() != hit) {
            SelectWindow(hit);
            return;
        }
        Point local = event->where;
        SetPort(window);
        GlobalToLocal(&local);
        Cell cell = {0, 0};
        detail_focus = local.h >= 137;
        if (detail_focus) {
            LClick(local, event->modifiers, details);
            if (LGetSelect(1, &cell, details)) selection = cell.v;
        } else {
            LClick(local, event->modifiers, navigation);
            if (LGetSelect(1, &cell, navigation)) choose_section(cell.v);
        }
    }
}

int main(void)
{
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    TEInit();
    InitDialogs(0);
    InitCursor();
    menus();
    Rect bounds = { 50, 36, 370, 604 };
    window = NewWindow(NULL, &bounds, "\pMacInfo", 1, documentProc, (WindowPtr)-1, 1, 0);
    if (!window) return 1;
    SetPort(window);
    TextFont(0);
    TextSize(12);
    Rect nav_view = { 25, 10, 301, 116 };
    Rect detail_view = { 25, 137, 301, 553 };
    Rect nav_cells = { 0, 0, SectionCount, 1 };
    Rect detail_cells = {0, 0, 0, 1};
    navigation = LNew(&nav_view, &nav_cells, (Point){17, 106}, 0, window, 1, 0, 0, 0);
    details = LNew(&detail_view, &detail_cells, (Point){17, 410}, 0, window, 1, 0, 0, 1);
    if (!navigation || !details) {
        if (navigation) LDispose(navigation);
        if (details) LDispose(details);
        DisposeWindow(window);
        return 2;
    }
    (*navigation)->selFlags = lOnlyOne;
    (*details)->selFlags = lOnlyOne;
    for (unsigned i = 0; i < SectionCount; ++i)
        set_cell(navigation, i, section_names[i]);
    collect();
    choose_section(0);
    while (!done) {
        EventRecord event;
        if (!WaitNextEvent(everyEvent, &event, 30, NULL))
            continue;
        switch (event.what) {
        case mouseDown: mouse(&event); break;
        case keyDown: case autoKey: handle_key(&event); break;
        case updateEvt:
            if ((WindowPtr)event.message != window) break;
            SetPort(window);
            BeginUpdate(window);
            MoveTo(10, 17); DrawString("\pSections");
            Str255 title;
            pascal_text(title, section_names[section]);
            MoveTo(137, 17); DrawString(title);
            LUpdate(window->visRgn, navigation);
            LUpdate(window->visRgn, details);
            DrawGrowIcon(window);
            EndUpdate(window);
            break;
        case activateEvt:
            LActivate(event.modifiers & activeFlag, navigation);
            LActivate(event.modifiers & activeFlag, details);
            break;
        }
    }
    LDispose(details);
    LDispose(navigation);
    DisposeWindow(window);
    return 0;
}
