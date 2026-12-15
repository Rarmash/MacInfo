#ifndef MACINFO_CLASSIC_EARLY_MODEL_H
#define MACINFO_CLASSIC_EARLY_MODEL_H

#include "snapshot.h"

/* Diagnostic TEXT bound with all current fields: 69-byte preamble,
   65 bytes of section headings and separators, and at most
   142+87+141+88+198+93+54 bytes of rows = 937 bytes. This includes a
   33-byte copied volume name, the widest numeric readings, and signed
   16-bit error text wherever applicable. Keep room for the truncation
   marker and final NUL as well. */
/* Storage is the largest section: name, three allocation readings, drive. */
enum { EarlyRows = 5, EarlyTextSize = 34, EarlyReportBytes = 1024 };
typedef struct {
    const char *label;
    State state;
    int16_t error;
    char value[EarlyTextSize];
} EarlyReading;
typedef struct { unsigned count; EarlyReading rows[EarlyRows]; } EarlySnapshot;
typedef struct { char *bytes; size_t length, capacity; int truncated; } EarlyReport;

uint16_t early_system_version(int16_t rom, uint16_t bcd);
void early_version_text(char out[6], uint16_t bcd);
int early_address24(uint32_t raw, uint32_t *address);
int early_volume_bytes(uint16_t blocks, uint16_t free_blocks, uint32_t block_size,
                       uint32_t *total, uint32_t *free_bytes);
void early_decimal(char out[11], uint32_t n);
void early_pascal(char out[EarlyTextSize], const unsigned char *p);
void early_add(EarlySnapshot *s, const char *label, State state, int16_t error, const char *value);
const char *early_value(const EarlyReading *row);
void early_append(EarlyReport *report, const char *text);
void early_report_finish(EarlyReport *report);
int early_copy_text(const char *value, size_t length, int (*clear)(void),
                    int (*put)(const char *, size_t));

#endif
