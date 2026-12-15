#ifndef MACINFO_CLASSIC_SNAPSHOT_H
#define MACINFO_CLASSIC_SNAPSHOT_H

#include <stddef.h>
#include <stdint.h>

enum { SectionCount = 7, RowLimit = 64, SnapshotRows = 164 };
typedef struct { short width, height; } WindowSize;
WindowSize window_size(short screen_width, short screen_height);
const char *addressing_mode(uint32_t);
int has_color_quickdraw(long);
typedef enum { Available, Unavailable, NotApplicable, ReadingError } State;
typedef struct {
    const char *label;
    State state;
    int32_t error;
    char value[80];
} Reading;
typedef struct {
    unsigned count[SectionCount];
    Reading rows[SnapshotRows];
} Snapshot;

extern const char *const section_names[SectionCount];
const char *cpu_name(long);
const char *machine_family(long);
const char *architecture_name(int32_t);
const char *process_architecture(int);
const char *execution_mode(int32_t, int);
const char *fpu_name(int32_t);
const Reading *snapshot_row(const Snapshot *, unsigned, unsigned);
Reading *add_reading(Snapshot *, unsigned, const char *, State, int32_t);
int allocation_bytes(uint64_t, uint64_t, uint64_t *);
void decimal(char [21], uint64_t);
void pascal_text(unsigned char [256], const char *);
void set_pascal_reading(Reading *, const unsigned char *);
const char *reading_value(const Reading *);
size_t summary(const Snapshot *, int diagnostics, char *, size_t);
char *allocate_summary(const Snapshot *, int diagnostics, size_t *length,
                       char *(*allocate)(size_t));

#endif
