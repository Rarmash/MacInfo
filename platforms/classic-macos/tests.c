#include "snapshot.h"
#include <assert.h>
#include <string.h>

static char *limited_heap(size_t size)
{
    static char space[256];
    return size <= sizeof(space) ? space : NULL;
}

int main(void)
{
    Snapshot snapshot = {0};
    uint64_t bytes;
    char number[21], report[512];
    unsigned char pascal[256];
    assert(!strcmp(cpu_name(0), "Motorola 68000"));
    assert(!strcmp(cpu_name(2), "Motorola 68020"));
    assert(!strcmp(cpu_name(3), "Motorola 68030"));
    assert(!strcmp(cpu_name(4), "Motorola 68040 family"));
    assert(!strcmp(cpu_name(0x10c), "PowerPC G4"));
    assert(cpu_name(-1) == NULL);
    assert(!strcmp(machine_family(35), "Macintosh Quadra"));
    assert(!strcmp(machine_family(60), "Macintosh Centris/Quadra 660AV"));
    assert(architecture_name(0) == NULL);
    assert(!strcmp(architecture_name(2), "PowerPC"));
    assert(!strcmp(process_architecture(1), "Motorola 68k (32-bit CODE)"));
    assert(!strcmp(execution_mode(2, 1), "68k emulation"));
    assert(!strcmp(execution_mode(1, 1), "Native"));
    assert(!strcmp(fpu_name(0), "Absent") && fpu_name(-1) == NULL);
    assert(sizeof(snapshot) < 20 * 1024);
    WindowSize compact = window_size(512, 342);
    assert(compact.width == 488 && compact.height == 278);
    assert(!has_color_quickdraw(0) && has_color_quickdraw(0x100));
    assert(!strcmp(machine_family(4), "Macintosh Plus"));
    assert(!strcmp(machine_family(10), "Macintosh Portable"));
    assert(!strcmp(machine_family(75), "Power Macintosh 6100 family"));
    assert(!strcmp(addressing_mode(0), "24-bit"));
    assert(!strcmp(addressing_mode(4), "24-bit"));
    assert(!strcmp(addressing_mode(5), "32-bit"));
    for (unsigned i = 0; i < RowLimit; ++i)
        assert(add_reading(&snapshot, 5, "Display", Available, 0));
    assert(add_reading(&snapshot, 5, "Overflow", Available, 0) == NULL);
    snapshot.count[5] = 0;
    assert(allocation_bytes(0, 512, &bytes) && bytes == 0);
    assert(allocation_bytes(2880, 512, &bytes) && bytes == 1474560);
    Reading *ram = add_reading(&snapshot, 2, "Physical RAM (bytes)", Available, 0);
    decimal(ram->value, 2 * 1024 * 1024);
    assert(!strcmp(reading_value(ram), "2097152"));
    assert(!strcmp(reading_value(add_reading(&snapshot, 2, "Virtual memory", Unavailable, -5551)),
                   "Unavailable"));
    assert(allocation_bytes(65535, 131072, &bytes) && bytes == 8589803520ULL);
    assert(!allocation_bytes(UINT64_MAX, 2, &bytes));
    assert(!allocation_bytes(5, 0, &bytes));
    decimal(number, UINT64_MAX);
    assert(!strcmp(number, "18446744073709551615"));
    pascal_text(pascal, "Disque \216");
    assert(pascal[0] == 8);
    Reading *name = add_reading(&snapshot, 4, "Volume", Available, 0);
    set_pascal_reading(name, pascal);
    assert(!strcmp(reading_value(name), "Disque \216"));
    add_reading(&snapshot, 0, "Optional selector", Unavailable, -5551);
    add_reading(&snapshot, 3, "Metal", NotApplicable, 0);
    add_reading(&snapshot, 6, "Provider", ReadingError, -50);
    summary(&snapshot, 0, report, sizeof report);
    assert(strstr(report, "Volume: Disque \216"));
    assert(strstr(report, "Optional selector: Unavailable\r"));
    assert(strstr(report, "Metal: Not applicable"));
    assert(!strstr(report, "-50"));
    summary(&snapshot, 1, report, sizeof report);
    assert(strstr(report, "Optional selector: Unavailable (-5551)"));
    assert(strstr(report, "Provider: Error (-50)"));
    assert(summary(&snapshot, 1, NULL, 0) == strlen(report));
    assert(summary(&snapshot, 1, report, 10) == 9 && report[9] == 0);
    size_t length;
    char *prepared = allocate_summary(&snapshot, 0, &length, limited_heap);
    assert(prepared && strlen(prepared) == length);
    for (unsigned index = snapshot.count[4]; index < RowLimit; ++index)
        assert(add_reading(&snapshot, 4, "Additional mounted volume", Unavailable, 0));
    assert(!allocate_summary(&snapshot, 1, &length, limited_heap) && length > 256);
    return 0;
}
