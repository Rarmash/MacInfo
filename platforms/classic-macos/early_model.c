#include "early_model.h"

/* ROM85 is negative in the original 64 KiB ROM. The System file
   supplies SysVersion separately; zero or malformed BCD means unknown. */
uint16_t early_system_version(int16_t rom, uint16_t bcd)
{
    if (rom >= 0) return 0;
    if (bcd == 0x0085 || bcd == 0x0097) return bcd;
    return bcd >= 0x0100 && bcd < 0x0300 &&
           (bcd & 15u) <= 9 && ((bcd >> 4) & 15u) <= 9 ? bcd : 0;
}

void early_version_text(char out[6], uint16_t bcd)
{
    out[0] = '0' + (bcd >> 8);
    out[1] = '.';
    out[2] = '0' + ((bcd >> 4) & 15);
    if (bcd < 0x0100) {
        /* The two documented pre-1 System file versions are .85 and .97. */
        out[3] = '0' + (bcd & 15);
        out[4] = 0;
    } else if (bcd & 15) {
        out[3] = '.';
        out[4] = '0' + (bcd & 15);
        out[5] = 0;
    } else out[3] = 0;
}

int early_address24(uint32_t raw, uint32_t *address)
{
    uint32_t low = raw & UINT32_C(0x00ffffff);
    if (!low) return 0;
    *address = low;
    return 1;
}

int early_volume_bytes(uint16_t blocks, uint16_t free_blocks, uint32_t block_size,
                       uint32_t *total, uint32_t *free_bytes)
{
    /* Classic File Manager reports a signed long; stay within that
       representable positive range at the Toolbox boundary, then widen. */
    if (!block_size || free_blocks > blocks ||
        (blocks && block_size > UINT32_MAX / blocks)) return 0;
    *total = block_size * blocks;
    *free_bytes = block_size * free_blocks;
    return 1;
}

void early_decimal(char out[11], uint32_t n)
{
    char reversed[10];
    unsigned len = 0;
    do {
        uint32_t quotient = n / 10u;
        reversed[len++] = (char)('0' + (n - quotient * 10u));
        n = quotient;
    } while (n);
    for (unsigned i = 0; i < len; ++i) out[i] = reversed[len - i - 1];
    out[len] = '\0';
}

void early_pascal(char out[EarlyTextSize], const unsigned char *p)
{
    unsigned n = *p++;
    if (n >= EarlyTextSize) n = EarlyTextSize - 1;
    for (unsigned i = 0; i < n; ++i) out[i] = (char)p[i];
    out[n] = '\0';
}

void early_add(EarlySnapshot *s, const char *label, State state, int16_t error, const char *value)
{
    if (s->count >= EarlyRows) return;
    EarlyReading *row = &s->rows[s->count++];
    row->label = label;
    row->state = state;
    row->error = error;
    unsigned n = 0;
    if (value) while (n < EarlyTextSize - 1 && value[n]) { row->value[n] = value[n]; ++n; }
    row->value[n] = '\0';
}

const char *early_value(const EarlyReading *row)
{
    switch (row->state) {
    case Available: return row->value;
    case NotApplicable: return "Not applicable";
    case ReadingError: return "Error";
    default: return "Unavailable";
    }
}

static const char truncation[] = "\r[Report truncated]\r";

void early_append(EarlyReport *r, const char *s)
{
    if (r->truncated) return;
    while (*s) {
        if (r->capacity <= sizeof(truncation) ||
            r->length >= r->capacity - sizeof(truncation)) {
            r->truncated = 1;
            return;
        }
        r->bytes[r->length++] = *s++;
    }
}

void early_report_finish(EarlyReport *r)
{
    if (!r->capacity) return;
    if (r->truncated) {
        if (r->capacity < sizeof(truncation)) { r->bytes[0] = 0; r->length = 0; return; }
        for (size_t i = 0; truncation[i]; ++i) r->bytes[r->length++] = truncation[i];
    }
    r->bytes[r->length] = 0;
}

int early_copy_text(const char *value, size_t length, int (*clear)(void),
                    int (*put)(const char *, size_t))
{
    return value != 0 && length != 0 && clear() && put(value, length);
}
