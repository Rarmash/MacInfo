/* A compact native inspector sharing the Classic product and reading states.
   Do not add optional/future traps here. No Gestalt, List Manager, TextEdit,
   dynamic Controls or large persistent Snapshot. */
#include <Multiverse.h>
#include "early_model.h"

enum { AppleMenu = 128, FileMenu, EditMenu, ViewMenu };
enum { FirstRow = 64, RowHeight = 19 };
typedef struct {
    WindowPtr window;
    unsigned section, selection;
    Boolean done, active, accessories_initialized;
    EarlySnapshot current;
} Inspector;
typedef char EarlyVolumeLayout[
    offsetof(VolumeParam, ioVolIndex) == 28 &&
    offsetof(VolumeParam, ioVNmAlBlks) == 46 &&
    offsetof(VolumeParam, ioVAlBlkSiz) == 48 &&
    offsetof(VolumeParam, ioVFrBlk) == 62 ? 1 : -1];

static void number(EarlySnapshot *s, const char *label, uint32_t n)
{
    char out[11];
    early_decimal(out, n);
    early_add(s, label, Available, 0, out);
}

static void add_version(EarlySnapshot *s, int16_t rom)
{
    uint16_t bcd = early_system_version(rom, LMGetSysVersion());
    char out[6];
    early_version_text(out, bcd);
    early_add(s, "Reported System version", bcd ? Available : Unavailable, 0, out);
}

static void read_volume(EarlySnapshot *s)
{
    /* The early screen intentionally describes the first mounted logical
       volume, not the physical device or the filesystem type. */
    unsigned char name[256];
    name[0] = 0;
    char value[EarlyTextSize];
    ParamBlockRec pb;
    /* The synchronous request reads only these documented input fields.
       Avoid pulling a full-block memset into the resident CODE segment. */
    pb.volumeParam.ioCompletion = NULL;
    pb.volumeParam.ioVRefNum = 0;
    pb.volumeParam.ioNamePtr = name;
    pb.volumeParam.ioVolIndex = 1;
    OSErr error = PBGetVInfoSync(&pb);
    if (error) {
        early_add(s, "First mounted volume", error == nsvErr ? Unavailable : ReadingError, error, 0);
        return;
    }
    early_pascal(value, name);
    early_add(s, "First mounted volume", Available, 0, value);
    uint32_t total, free_bytes;
    const long bytes = pb.volumeParam.ioVAlBlkSiz;
    if (bytes <= 0 ||
        !early_volume_bytes(pb.volumeParam.ioVNmAlBlks, pb.volumeParam.ioVFrBlk,
                            (uint32_t)bytes, &total, &free_bytes)) {
        early_add(s, "Volume allocation", ReadingError, 0, 0);
        return;
    }
    number(s, "Bytes per allocation block", bytes);
    number(s, "Reported volume bytes", total);
    number(s, "Reported free bytes", free_bytes);
}

static void collect(EarlySnapshot *s, unsigned section)
{
    s->count = 0;
    const int16_t rom = LMGetROM85();
    const int original = rom < 0;
    switch (section) {
    case 0:
        add_version(s, rom);
        early_add(s, "ROM generation", original ? Available : Unavailable, 0, "Original 64 KiB");
        early_add(s, "Exact Macintosh model", Unavailable, 0, 0);
        early_add(s, "Compiled architecture", Available, 0, "Motorola 68000");
        break;
    case 1:
        early_add(s, "ROM hardware class", original ? Available : Unavailable, 0, "Motorola 68000");
        early_add(s, "Exact processor", Unavailable, 0, 0);
        early_add(s, "CPU clock", Unavailable, 0, 0);
        break;
    case 2: {
        uint32_t address;
        if (original && early_address24((uint32_t)(uintptr_t)LMGetMemTop(), &address))
            number(s, "MemTop address (decimal)", address);
        else early_add(s, "MemTop address", Unavailable, 0, 0);
        early_add(s, "Addressing", original ? Available : Unavailable, 0, "24-bit");
        early_add(s, "Installed physical RAM", Unavailable, 0, 0);
        Size bytes = FreeMem();
        if (bytes >= 0) number(s, "Application heap free (bytes)", bytes);
        else early_add(s, "Application heap free", ReadingError, 0, 0);
        break;
    }
    case 3:
        early_add(s, "Drawing interface", Available, 0, "Basic QuickDraw");
        early_add(s, "Video adapter", Unavailable, 0, 0);
        early_add(s, "Video memory", Unavailable, 0, 0);
        break;
    case 4:
        read_volume(s);
        early_add(s, "Physical drive identity", Unavailable, 0, 0);
        break;
    case 5: {
        Rect b = qd.screenBits.bounds;
        if (b.right > b.left && b.bottom > b.top) {
            number(s, "Logical width (pixels)", b.right - b.left);
            number(s, "Logical height (pixels)", b.bottom - b.top);
        } else early_add(s, "Screen bounds", ReadingError, 0, 0);
        early_add(s, "Pixel depth (bits)", original ? Available : Unavailable, 0, "1");
        break;
    }
    case 6:
        early_add(s, "Power source", Unavailable, 0, 0);
        early_add(s, "Battery status", Unavailable, 0, 0);
        break;
    default:
        early_add(s, "Product", Available, 0, "MacInfo 0.7.1 (build 25)");
        early_add(s, "Profile", Available, 0, "Classic Early 68k");
        early_add(s, "License", Available, 0, "MIT, 2026 Rarmash");
        break;
    }
}

static void draw_text(short x, short y, const char *s)
{
    short n = 0;
    while (s[n]) ++n;
    MoveTo(x, y);
    DrawText((Ptr)s, 0, n);
}

static void draw_value(short y, const char *s)
{
    short n = 0;
    while (s[n]) ++n;
    MoveTo(225, y);
    const short column = 193;
    if (TextWidth((Ptr)s, 0, n) <= column) {
        DrawText((Ptr)s, 0, n);
    } else {
        const short dots = TextWidth((Ptr)"...", 0, 3);
        while (n > 0 && TextWidth((Ptr)s, 0, n) + dots > column) --n;
        if (n) DrawText((Ptr)s, 0, n);
        DrawText((Ptr)"...", 0, 3);
    }
}

static void redraw(const Inspector *ui)
{
    SetPort((GrafPtr)ui->window);
    EraseRect(&ui->window->portRect);
    TextFont(0); TextSize(12); TextFace(bold);
    draw_text(16, 25, ui->section < SectionCount ? section_names[ui->section] : "About MacInfo");
    TextFace(0);
    draw_text(16, 44, "View: choose a section. Click a value to select it.");
    for (unsigned i = 0; i < ui->current.count; ++i) {
        const EarlyReading *row = &ui->current.rows[i];
        short y = FirstRow + i * RowHeight;
        draw_text(20, y, row->label);
        draw_value(y, early_value(row));
        if (ui->active && i == ui->selection) {
            Rect selection = {y - 14, 219, y + 3, 425};
            InvertRect(&selection);
        }
    }
}

static void set_section(Inspector *ui, unsigned n)
{
    ui->section = n;
    ui->selection = 0;
    collect(&ui->current, n);
    redraw(ui);
}

static int clear_text_scrap(void) { return ZeroScrap() == 0; }

static int put_text_scrap(const char *text, size_t length)
{
    return PutScrap((long)length, 'TEXT', (Ptr)text) >= 0;
}

static void copy_text(const char *value, size_t length)
{
    if (!early_copy_text(value, length, clear_text_scrap, put_text_scrap)) SysBeep(1);
}

static void copy_report(int diagnostic)
{
    /* Acquire scratch space before touching the prior Clipboard. Collect one
       section at a time; the result is not an atomic system snapshot. */
    char *bytes = (char *)NewPtr(EarlyReportBytes);
    if (!bytes) { SysBeep(1); return; }
    EarlyReport report = {bytes, 0, EarlyReportBytes, 0};
    early_append(&report, "MacInfo 0.7.1\r");
    early_append(&report, diagnostic ? "Early 68k diagnostic summary\r" : "Early 68k system summary\r");
    early_append(&report, "Sections read separately.\r");
    for (unsigned section = 0; section < SectionCount && !report.truncated; ++section) {
        EarlySnapshot s;
        collect(&s, section);
        early_append(&report, "\r");
        early_append(&report, section_names[section]);
        early_append(&report, "\r");
        for (unsigned i = 0; i < s.count; ++i) {
            const EarlyReading *row = &s.rows[i];
            early_append(&report, row->label);
            early_append(&report, ": ");
            early_append(&report, early_value(row));
            if (diagnostic && row->state == ReadingError && row->error) {
                char code[11];
                int32_t n = row->error;
                early_decimal(code, n < 0 ? -n : n);
                early_append(&report, n < 0 ? " (-" : " (");
                early_append(&report, code);
                early_append(&report, ")");
            }
            early_append(&report, "\r");
        }
    }
    early_report_finish(&report);
    copy_text(report.bytes, report.length);
    DisposePtr((Ptr)bytes);
}

static void choose_menu(Inspector *ui, long result)
{
    short menu = (uint32_t)result >> 16, item = (uint16_t)result;
    if (menu == AppleMenu && item == 1) set_section(ui, SectionCount);
    else if (menu == AppleMenu && item > 2) {
        Str255 name;
        GetMenuItemText(GetMenuHandle(AppleMenu), item, name);
        /* Apple accessories may use TextEdit or dialogs; none of those
           managers need initialization just to open the inspector. */
        if (!ui->accessories_initialized) {
            TEInit();
            InitDialogs(NULL);
            ui->accessories_initialized = true;
        }
        OpenDeskAcc(name);
    } else if (menu == FileMenu && item == 1) set_section(ui, ui->section);
    else if (menu == FileMenu && item == 3) ui->done = true;
    else if (menu == ViewMenu && item > 0 && item <= SectionCount) set_section(ui, item - 1);
    else if (menu == EditMenu && item == 1 && FrontWindow() != ui->window) {
        (void)SystemEdit(3); /* Original Desk Manager's Copy selector. */
    } else if (menu == EditMenu && item == 1 && ui->selection < ui->current.count) {
        const char *s = early_value(&ui->current.rows[ui->selection]);
        size_t len = 0;
        while (s[len]) ++len;
        copy_text(s, len);
    } else if (menu == EditMenu && (item == 3 || item == 4) && FrontWindow() == ui->window) {
        /* Summary commands belong to MacInfo, not a front desk accessory. */
        copy_report(item == 4);
    }
    HiliteMenu(0);
}

static void mouse(Inspector *ui, EventRecord *event)
{
    WindowPtr hit = NULL;
    short part = FindWindow(event->where, &hit);
    if (part == inMenuBar) choose_menu(ui, MenuSelect(event->where));
    else if (part == inSysWindow) SystemClick(event, hit);
    else if (part == inDrag && hit == ui->window) DragWindow(hit, event->where, &qd.screenBits.bounds);
    else if (part == inGoAway && hit == ui->window) ui->done = TrackGoAway(hit, event->where);
    else if (part == inContent && hit == ui->window) {
        if (FrontWindow() != hit) { SelectWindow(hit); return; }
        Point where = event->where;
        SetPort((GrafPtr)hit);
        GlobalToLocal(&where);
        const short row_top = FirstRow - 14;
        if (where.v >= row_top && where.v < row_top + (short)ui->current.count * RowHeight) {
            ui->selection = (where.v - row_top) / RowHeight;
            redraw(ui);
        }
    }
}

int main(void)
{
    InitGraf(&qd.thePort);
    InitFonts();
    InitWindows();
    InitMenus();
    InitCursor();
    for (short id = AppleMenu; id <= ViewMenu; ++id) {
        MenuHandle menu = GetMenu(id);
        if (!menu) return 1;
        if (id == AppleMenu) AppendResMenu(menu, 'DRVR');
        InsertMenu(menu, 0);
    }
    DrawMenuBar();
    Inspector ui;
    ui.done = false;
    ui.active = true;
    ui.accessories_initialized = false;
    ui.window = GetNewWindow(128, NULL, (WindowPtr)-1);
    if (!ui.window) return 1;
    set_section(&ui, 0);
    while (!ui.done) {
        EventRecord event;
        SystemTask();
        if (!GetNextEvent(everyEvent, &event)) {
            LONGINT ticks;
            Delay(1, &ticks);
            continue;
        }
        switch (event.what) {
        case mouseDown: mouse(&ui, &event); break;
        case keyDown:
        case autoKey:
            if (event.modifiers & cmdKey) choose_menu(&ui, MenuKey(event.message & charCodeMask));
            break;
        case updateEvt:
            if ((WindowPtr)event.message == ui.window) {
                BeginUpdate(ui.window);
                redraw(&ui);
                EndUpdate(ui.window);
            }
            break;
        case activateEvt:
            if ((WindowPtr)event.message == ui.window) {
                ui.active = (event.modifiers & activeFlag) != 0;
                redraw(&ui);
            }
            break;
        }
    }
    DisposeWindow(ui.window);
    return 0;
}
