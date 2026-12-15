#include "snapshot.h"

#include "native_compatibility.h"
#include <string.h>

enum { AppleMenu = 128, FileMenu, EditMenu };
enum { LeftMargin = 10, NavWidth = 100, DetailLeft = 121, ListTop = 25,
       DetailPadding = 19, ListBottom = 33, CellHeight = 17, DetailColumn = 452 };
/* Documented QuickDraw gdFlags bit indices absent from Multiversal. */
enum { ScreenDeviceBit = 13, ScreenActiveBit = 15 };
#if defined(__m68k__)
/* File Manager parameter blocks use two-byte alignment on the 68k ABI. */
typedef char CheckVolumeParamLayout[
    offsetof(HVolumeParam, ioVolIndex) == 28 &&
    offsetof(HVolumeParam, ioVNmAlBlks) == 46 &&
    offsetof(HVolumeParam, ioVAlBlkSiz) == 48 &&
    offsetof(HVolumeParam, ioVFrBlk) == 62 &&
    offsetof(VolumeParam, ioVolIndex) == 28 &&
    offsetof(VolumeParam, ioVNmAlBlks) == 46 &&
    offsetof(VolumeParam, ioVAlBlkSiz) == 48 &&
    offsetof(VolumeParam, ioVFrBlk) == 62 ? 1 : -1];
#endif
static Snapshot snapshot;
static ClassicCapabilities capabilities;
static WindowPtr window;
static ListHandle navigation, details;
static unsigned section, selection;
static Boolean detail_focus, done;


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

static OSErr query(OSType selector, long *value)
{
#if defined(__m68k__)
    if (!capabilities.gestalt)
        return ClassicSelectorUnavailable;
#endif
    return Gestalt(selector, value);
}

static State gestalt_state(OSErr error)
{
    return !error ? Available : error == gestaltUndefSelectorErr ? Unavailable : ReadingError;
}

static void missing(unsigned group, const char *label, OSErr error)
{
    add_reading(&snapshot, group, label, gestalt_state(error), error);
}

static void read_display(Rect bounds, const char *role, short depth)
{
    text(5, "Display", role, Available);
    if (bounds.right > bounds.left && bounds.bottom > bounds.top) {
        char width[21], height[21], dimensions[45];
        decimal(width, bounds.right - bounds.left);
        decimal(height, bounds.bottom - bounds.top);
        strcpy(dimensions, width);
        strcat(dimensions, " x ");
        strcat(dimensions, height);
        text(5, "Logical bounds", dimensions, Available);
    } else text(5, "Logical bounds", NULL, ReadingError);
    if (depth > 0)
        number(5, "Pixel depth (bits)", depth);
    else text(5, "Pixel depth", NULL, Unavailable);
}

#if defined(__m68k__)
static long system_release(long toolbox_version)
{
    /* System 6.0.8 can return 6.0.7 via the Toolbox. Correct it only
       when the boot System file's own release resource confirms 6.0.8. */
    if (toolbox_version != 0x0607) return toolbox_version;
    short previous = CurResFile();
    short system_file = LMGetSysMap();
    UseResFile(system_file);
    if (ResError() == noErr) {
        Handle version = Get1Resource('vers', 1);
        if (version && !*version) LoadResource(version);
        if (version && ResError() == noErr && *version) {
            long size = GetHandleSize(version);
            if (MemError() == noErr && size >= 8) {
                const unsigned char *bytes = (const unsigned char *)*version;
                long long_name = 7 + bytes[6];
                if (long_name < size && bytes[long_name] <= size - long_name - 1 &&
                    bytes[0] == 0x06 && bytes[1] == 0x08 && bytes[2] == 0x80)
                    toolbox_version = 0x0608;
            }
        }
        /* This System resource is shared; it is not owned by MacInfo. */
    }
    UseResFile(previous);
    return toolbox_version;
}
#endif

static void collect(void)
{
    memset(&snapshot, 0, sizeof(snapshot));
    long value = 0;
#if defined(__m68k__)
    const int legacy = capabilities.sysenvirons_status == 0;
#else
    const int legacy = 0;
#endif
    const int early = capabilities.early_rom;
    const int historical_cpu = legacy || early;
    OSErr error = query(gestaltSystemVersion, &value);
    if (!legacy && !capabilities.gestalt &&
        capabilities.sysenvirons_status != ClassicEnvironmentUnavailable)
        error = capabilities.sysenvirons_status;
    if (error == ClassicSelectorUnavailable && (legacy || early)) {
        value = capabilities.system_version;
        error = noErr;
    }
    if (!error) {
#if defined(__m68k__)
        value = system_release(value);
#endif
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
    error = query(gestaltMachineType, &value);
    if (!error) {
        const char *family = machine_family(value);
        number(0, "Machine identifier", (uint32_t)value);
        text(0, "Macintosh family", family, family ? Available : Unavailable);
    } else if (error == ClassicSelectorUnavailable && legacy) {
        const char *family = sysenvirons_machine(capabilities.machine);
        if (capabilities.machine > 0) number(0, "SysEnvirons machine identifier", capabilities.machine);
        text(0, "Macintosh family", family, family ? Available : Unavailable);
    } else {
        missing(0, "Machine identifier", error);
        text(0, "Macintosh family", NULL, Unavailable);
    }
    error = query(gestaltSysArchitecture, &value);
    if (error == ClassicSelectorUnavailable && historical_cpu && sysenvirons_processor(capabilities.processor)) {
        value = gestalt68k;
        error = noErr;
    }
    const char *hardware = error ? NULL : architecture_name(value);
    if (!error) text(0, "Hardware architecture", hardware, hardware ? Available : Unavailable);
    else missing(0, "Hardware architecture", error);
#if defined(__m68k__)
    const int process_68k = 1;
#else
    const int process_68k = 0;
#endif
    text(0, "Process architecture", process_architecture(process_68k), Available);
    if (!error && hardware)
        text(0, "CPU execution", execution_mode(value, process_68k), Available);
    else text(0, "CPU execution", NULL, Unavailable);
    if (!error && value == gestalt68k) {
        long fpu;
        OSErr fpu_error = query(gestaltFPUType, &fpu);
        if (!fpu_error) {
            const char *kind = fpu_name(fpu);
            text(1, "Hardware FPU (Gestalt)", kind, kind ? Available : Unavailable);
        } else if (fpu_error == ClassicSelectorUnavailable && legacy) {
            text(1, "Hardware FPU", capabilities.fpu ? "Present" : "Absent", Available);
        } else missing(1, "Hardware FPU (Gestalt)", fpu_error);
    } else text(1, "68k hardware FPU", NULL, hardware ? NotApplicable : Unavailable);

    error = query(gestaltNativeCPUtype, &value);
    const char *cpu_label = "Gestalt CPU identifier";
    if (error == gestaltUndefSelectorErr && hardware && !strcmp(hardware, "Motorola 68k")) {
        error = query(gestaltProcessorType, &value);
        if (!error) {
            number(1, "Legacy Gestalt CPU identifier", (uint32_t)value);
            value = value >= 1 && value <= 5 ? value - 1 : -1;
        }
        cpu_label = NULL;
    }
    if (!error) {
        const char *name = cpu_name(value);
        text(1, "Processor", name, name ? Available : Unavailable);
        if (cpu_label) number(1, cpu_label, (uint32_t)value);
    } else if (error == ClassicSelectorUnavailable && historical_cpu) {
        const char *name = sysenvirons_processor(capabilities.processor);
        text(1, "Processor", name, name ? Available : Unavailable);
    } else missing(1, "Processor", error);
    text(1, "Clock frequency", NULL, Unavailable);

    error = query(gestaltPhysicalRAMSize, &value);
    if (!error) number(2, "Physical RAM (bytes)", (uint32_t)value);
#if defined(__m68k__)
    else if (error == ClassicSelectorUnavailable && legacy) {
        uint32_t bytes = classic_plus_ram(capabilities.machine, (uintptr_t)LMGetMemTop());
        if (bytes) number(2, "RAM boundary (MemTop bytes)", bytes);
        else missing(2, "Physical RAM (bytes)", error);
    }
#endif
    else missing(2, "Physical RAM (bytes)", error);
    if (early && capabilities.mem_top)
        number(2, "Address boundary (MemTop)", capabilities.mem_top);
    error = query(gestaltLogicalRAMSize, &value);
    if (!error) number(2, "Logical RAM (bytes)", (uint32_t)value);
    else missing(2, "Logical RAM (bytes)", error);
    error = query(gestaltVMAttr, &value);
    if (!error) text(2, "Virtual memory", value & gestaltVMPresent ? "Enabled" : "Disabled", Available);
    else missing(2, "Virtual memory", error);
    error = query(gestaltAddressingModeAttr, &value);
    if (!error) text(2, "Addressing mode", addressing_mode((uint32_t)value), Available);
    else if (error == ClassicSelectorUnavailable && historical_cpu && capabilities.processor == 1)
        text(2, "Addressing mode", "24-bit", Available);
    else missing(2, "Addressing mode", error);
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
        Str255 name;
        unsigned blocks = 0, available = 0;
        long bytes = 0;
        if (capabilities.legacy_hfs) {
            HParamBlockRec block = {0};
            block.volumeParam.ioNamePtr = name;
            block.volumeParam.ioVolIndex = index;
            error = PBHGetVInfoSync(&block);
            blocks = block.volumeParam.ioVNmAlBlks;
            available = block.volumeParam.ioVFrBlk;
            bytes = block.volumeParam.ioVAlBlkSiz;
        } else error = paramErr;
#if defined(__m68k__)
        if (!capabilities.legacy_hfs || (historical_cpu && error == paramErr)) {
            ParamBlockRec basic = {0};
            basic.volumeParam.ioNamePtr = name;
            basic.volumeParam.ioVolIndex = index;
            error = PBGetVInfoSync(&basic);
            blocks = basic.volumeParam.ioVNmAlBlks;
            available = basic.volumeParam.ioVFrBlk;
            bytes = basic.volumeParam.ioVAlBlkSiz;
        }
#endif
        if (error == nsvErr)
            break;
        if (error) {
            add_reading(&snapshot, 4, "Volume enumeration", ReadingError, error);
            break;
        }
        set_pascal_reading(add_reading(&snapshot, 4, "Mounted volume", Available, 0), name);
        uint64_t total, free;
        if (bytes > 0 && available <= blocks &&
            allocation_bytes(blocks, bytes, &total) &&
            allocation_bytes(available, bytes, &free)) {
            number(4, "Reported capacity (bytes)", total);
            number(4, "Reported free (bytes)", free);
        } else add_reading(&snapshot, 4, "Volume allocation", ReadingError, 0);
    }

    error = query(gestaltQuickdrawVersion, &value);
    const int color = (!error && has_color_quickdraw(value)) ||
                      (error == ClassicSelectorUnavailable && legacy && capabilities.color);
    const int mono = (!error && value == gestaltOriginalQD) ||
                     (error == ClassicSelectorUnavailable && historical_cpu && !capabilities.color);
    if (color || mono)
        text(3, "Drawing system", color ? "Color QuickDraw" : "Basic QuickDraw", Available);
    else missing(3, "Drawing system", error ? error : ClassicSelectorUnavailable);
    if (color) {
        for (GDHandle device = GetDeviceList(); device && snapshot.count[5] + 3 <= RowLimit;
             device = GetNextDevice(device)) {
            if (!TestDeviceAttribute(device, ScreenDeviceBit) ||
                !TestDeviceAttribute(device, ScreenActiveBit))
                continue;
            const Rect rect = (**device).gdRect;
            PixMapHandle pixmap = (**device).gdPMap;
            read_display(rect, device == GetMainDevice() ? "Main" : "Additional",
                         pixmap ? (**pixmap).pixelSize : 0);
        }
    }
    if (!snapshot.count[5])
        read_display(qd.screenBits.bounds, "Main (QuickDraw screen)",
                     mono ? 1 : 0);
    error = query(gestaltPowerMgrAttr, &value);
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
    const unsigned rows = (*details)->dataBounds.bottom;
    for (unsigned index = 0; index < rows; ++index) {
        const Reading *row = snapshot_row(&snapshot, section, index);
        char line[180];
        strcpy(line, row->label);
        strcat(line, ": ");
        strcat(line, reading_value(row));
        set_cell(details, index, line);
    }
    selection = 0;
    if (rows)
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

static char *allocate_report(size_t size)
{
    return NewPtr(size);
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
    } else if (menu == EditMenu && item == 1 && FrontWindow() != window) {
        (void)SystemEdit(3); /* Desk Manager Copy selector, not this menu item index. */
    } else if (menu == EditMenu && item == 1 && selection < snapshot.count[section]) {
        const char *value = reading_value(snapshot_row(&snapshot, section, selection));
        copy(value, strlen(value));
    } else if (menu == EditMenu && (item == 3 || item == 4) && FrontWindow() == window) {
        size_t length;
        Ptr report = allocate_summary(&snapshot, item == 4, &length, allocate_report);
        if (report) {
            copy(report, length);
            DisposePtr(report);
        } else SysBeep(1);
    }
    HiliteMenu(0);
}

static Boolean menus(void)
{
    MenuHandle apple = GetMenu(AppleMenu);
    MenuHandle file = GetMenu(FileMenu);
    MenuHandle edit = GetMenu(EditMenu);
    if (!apple || !file || !edit)
        return 0;
    AppendResMenu(apple, 'DRVR');
    InsertMenu(apple, 0);
    InsertMenu(file, 0);
    InsertMenu(edit, 0);
    DrawMenuBar();
    return 1;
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
        int next = (int)(detail_focus ? selection : section) + delta;
        unsigned limit = detail_focus ? (*details)->dataBounds.bottom : SectionCount;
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
        Rect screen = qd.screenBits.bounds;
        Rect limits = { 190, 342, screen.bottom - screen.top - 48, screen.right - screen.left - 10 };
        long size = GrowWindow(hit, event->where, &limits);
        if (size) {
            SizeWindow(hit, (uint16_t)size, ((uint32_t)size >> 16), 1);
            short height = (uint32_t)size >> 16;
            LSize(NavWidth, height - ListTop - ListBottom, navigation);
            LSize((uint16_t)size - DetailLeft - DetailPadding,
                  height - ListTop - ListBottom, details);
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
        detail_focus = local.h >= DetailLeft;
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
    capabilities = classic_capabilities();
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    TEInit();
    InitDialogs(0);
    InitCursor();
#if defined(__m68k__)
    if (capabilities.system_version && capabilities.system_version < 0x0410 && !classic_list_package()) {
        SysBeep(1);
        return 3;
    }
#endif
    if (!menus()) return 1;
    window = GetNewWindow(128, NULL, (WindowPtr)-1);
    if (!window) return 1;
    Rect screen = qd.screenBits.bounds;
    WindowSize size = window_size(screen.right - screen.left, screen.bottom - screen.top);
    MoveWindow(window, screen.left + 12, screen.top + 44, 1);
    SizeWindow(window, size.width, size.height, 0);
    SetPort(window);
    TextFont(0);
    TextSize(12);
    Rect nav_view = { ListTop, LeftMargin, size.height - ListBottom, LeftMargin + NavWidth };
    Rect detail_view = { ListTop, DetailLeft, size.height - ListBottom, size.width - DetailPadding };
    Rect nav_cells = { 0, 0, SectionCount, 1 };
    Rect detail_cells = {0, 0, 0, 1};
    navigation = LNew(&nav_view, &nav_cells, (Point){CellHeight, NavWidth}, 0, window, 1, 0, 0, 0);
    details = LNew(&detail_view, &detail_cells, (Point){CellHeight, DetailColumn}, 0, window, 1, 0, 1, 1);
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
        if (!classic_event(capabilities.wait_next_event, &event))
            continue;
        switch (event.what) {
        case mouseDown: mouse(&event); break;
        case keyDown: case autoKey: handle_key(&event); break;
        case updateEvt:
            if ((WindowPtr)event.message != window) break;
            SetPort(window);
            BeginUpdate(window);
            /* DrawString does not erase the previous, possibly longer title. */
            Rect header = window->portRect;
            header.bottom = ListTop;
            EraseRect(&header);
            MoveTo(LeftMargin, 17); DrawString("\pSections");
            Str255 title;
            pascal_text(title, section_names[section]);
            MoveTo(DetailLeft, 17); DrawString(title);
            LUpdate(window->visRgn, navigation);
            LUpdate(window->visRgn, details);
            DrawGrowIcon(window);
            EndUpdate(window);
            break;
        case activateEvt:
            if ((WindowPtr)event.message != window) break;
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
