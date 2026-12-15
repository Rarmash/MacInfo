#include "snapshot.h"
#include <string.h>

const char *const section_names[SectionCount] = {
    "Overview", "Processor", "Memory", "Graphics", "Storage", "Displays", "Power"
};

WindowSize window_size(short screen_width, short screen_height)
{
    short width = screen_width - 24;
    short height = screen_height - 64;
    return (WindowSize){width < 568 ? width : 568, height < 320 ? height : 320};
}

const char *addressing_mode(uint32_t attributes)
{
    return attributes & 1 ? "32-bit" : "24-bit";
}

int has_color_quickdraw(long version)
{
    return version >= 0x0100;
}

const char *cpu_name(long value)
{
    switch (value) {
    case 0: return "Motorola 68000";
    case 1: return "Motorola 68010";
    case 2: return "Motorola 68020";
    case 3: return "Motorola 68030";
    case 4: return "Motorola 68040 family";
    case 0x0101: return "PowerPC 601";
    case 0x0103: return "PowerPC 603";
    case 0x0106: return "PowerPC 603e";
    case 0x0107: return "PowerPC 603ev";
    case 0x0104: return "PowerPC 604";
    case 0x0109: return "PowerPC 604e";
    case 0x010A: return "PowerPC 604ev";
    case 0x0108: return "PowerPC 740/750 (G3)";
    /* Apple Gestalt.h identifiers absent from Multiversal. */
    case 0x010C: case 0x0110: case 0x0111: case 0x0112: return "PowerPC G4";
    case 0x0120: return "PowerPC 750FX (G3)";
    default: return NULL;
    }
}

const char *machine_family(long value)
{
    /* Apple Gestalt.h machine identifiers. NewWorld is a shared identifier. */
    switch (value) {
    case 4: return "Macintosh Plus";
    case 5: return "Macintosh SE";
    case 9: return "Macintosh SE/30";
    case 17: return "Macintosh Classic";
    case 23: return "Macintosh Classic II";
    case 6: case 7: case 8: case 11: case 13: case 18: return "Macintosh II family";
    case 10: return "Macintosh Portable";
    case 19: case 27: case 37: return "Macintosh LC family";
    case 21: case 24: case 25: case 33: case 34: case 50: case 54: case 71: case 84:
        return "Early Macintosh PowerBook";
    case 75: case 100: return "Power Macintosh 6100 family";
    case 47: case 112: return "Power Macintosh 7100 family";
    case 12: case 40: case 55: case 65: return "Power Macintosh 8100 family";
    case 20: case 22: case 26: case 35: case 36: case 53: case 78: case 94: return "Macintosh Quadra";
    case 98: return "Macintosh 630 family";
    case 30: case 52: return "Macintosh Centris";
    case 60: return "Macintosh Centris/Quadra 660AV";
    case 89: return "Macintosh LC / Performa 47x";
    case 72: return "PowerBook 500 series";
    case 85: return "PowerBook 190 series";
    case 312: case 313: case 314: return "PowerBook G3";
    case 406: return "NewWorld Macintosh";
    case 510: return "Power Macintosh G3";
    default: return NULL;
    }
}

const char *architecture_name(int32_t value)
{
    switch (value) {
    case 1: return "Motorola 68k";
    case 2: return "PowerPC";
    default: return NULL;
    }
}

const char *process_architecture(int process_68k)
{
    return process_68k ? "Motorola 68k (32-bit CODE)" : "PowerPC (32-bit CFM)";
}

const char *execution_mode(int32_t hardware, int process_68k)
{
    return hardware == 2 && process_68k ? "68k emulation" : "Native";
}

const char *fpu_name(int32_t value)
{
    switch (value) {
    case 0: return "Absent";
    case 1: return "Motorola 68881";
    case 2: return "Motorola 68882";
    case 3: return "68040 integrated FPU";
    default: return NULL;
    }
}

static const unsigned row_offset[SectionCount + 1] = {
    0, 8, 16, 24, 28, 28 + RowLimit, 28 + 2 * RowLimit, SnapshotRows
};

const Reading *snapshot_row(const Snapshot *snapshot, unsigned section, unsigned row)
{
    return &snapshot->rows[row_offset[section] + row];
}

Reading *add_reading(Snapshot *snapshot, unsigned section, const char *label,
                     State state, int32_t error)
{
    if (snapshot->count[section] == row_offset[section + 1] - row_offset[section])
        return NULL;
    Reading *row = &snapshot->rows[row_offset[section] + snapshot->count[section]++];
    *row = (Reading){ .label = label, .state = state, .error = error };
    return row;
}

int allocation_bytes(uint64_t count, uint64_t block, uint64_t *result)
{
    if (!block || count > UINT64_MAX / block)
        return 0;
    *result = count * block;
    return 1;
}

void decimal(char output[21], uint64_t value)
{
    char reversed[20];
    size_t count = 0;
    do {
        reversed[count++] = '0' + value % 10;
        value /= 10;
    } while (value);
    for (size_t i = 0; i < count; ++i)
        output[i] = reversed[count - i - 1];
    output[count] = 0;
}

void pascal_text(unsigned char output[256], const char *text)
{
    size_t length = strlen(text);
    if (length > 255)
        length = 255;
    output[0] = (unsigned char)length;
    memcpy(output + 1, text, length);
}

void set_pascal_reading(Reading *row, const unsigned char *text)
{
    if (!row)
        return;
    size_t length = text[0];
    if (length >= sizeof(row->value))
        length = sizeof(row->value) - 1;
    memcpy(row->value, text + 1, length);
    row->value[length] = 0;
}

const char *reading_value(const Reading *row)
{
    switch (row->state) {
    case Available: return row->value;
    case Unavailable: return "Unavailable";
    case NotApplicable: return "Not applicable";
    case ReadingError: return "Error";
    }
    return "Error";
}

static void append(char *output, size_t capacity, size_t *used, const char *text)
{
    if (!output) {
        *used += strlen(text);
        return;
    }
    while (*text && *used < capacity - 1)
        output[(*used)++] = *text++;
    output[*used] = 0;
}

size_t summary(const Snapshot *snapshot, int diagnostics, char *output, size_t capacity)
{
    if (output && !capacity)
        return 0;
    size_t used = 0;
    if (output)
        output[0] = 0;
    append(output, capacity, &used, diagnostics ? "MacInfo Diagnostic Summary - 0.7.1 (25)\r" :
                                                 "MacInfo System Summary - 0.7.1 (25)\r");
    for (unsigned section = 0; section < SectionCount; ++section) {
        append(output, capacity, &used, "\r");
        append(output, capacity, &used, section_names[section]);
        append(output, capacity, &used, "\r");
        for (unsigned i = 0; i < snapshot->count[section]; ++i) {
            const Reading *row = snapshot_row(snapshot, section, i);
            append(output, capacity, &used, row->label);
            append(output, capacity, &used, ": ");
            append(output, capacity, &used, reading_value(row));
            if (diagnostics && row->error) {
                char number[21];
                int64_t error = row->error;
                append(output, capacity, &used, error < 0 ? " (-" : " (");
                decimal(number, error < 0 ? -error : error);
                append(output, capacity, &used, number);
                append(output, capacity, &used, ")");
            }
            append(output, capacity, &used, "\r");
        }
    }
    return used;
}

char *allocate_summary(const Snapshot *snapshot, int diagnostics, size_t *length,
                       char *(*allocate)(size_t))
{
    *length = summary(snapshot, diagnostics, NULL, 0);
    char *report = allocate(*length + 1);
    if (report)
        summary(snapshot, diagnostics, report, *length + 1);
    return report;
}
