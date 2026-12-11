#include "snapshot.h"
#include <string.h>

const char *const section_names[SectionCount] = {
    "Overview", "Processor", "Memory", "Graphics", "Storage", "Displays", "Power"
};

Reading *add_reading(Snapshot *snapshot, unsigned section, const char *label,
                     State state, int32_t error)
{
    if (snapshot->count[section] == RowLimit)
        return NULL;
    Reading *row = &snapshot->rows[section][snapshot->count[section]++];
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
    while (*text && *used < capacity - 1)
        output[(*used)++] = *text++;
    output[*used] = 0;
}

size_t summary(const Snapshot *snapshot, int diagnostics, char *output, size_t capacity)
{
    if (!capacity)
        return 0;
    size_t used = 0;
    output[0] = 0;
    append(output, capacity, &used, diagnostics ? "MacInfo Diagnostic Summary - 0.5.0 (16)\r" :
                                                 "MacInfo System Summary - 0.5.0 (16)\r");
    for (unsigned section = 0; section < SectionCount; ++section) {
        append(output, capacity, &used, "\r");
        append(output, capacity, &used, section_names[section]);
        append(output, capacity, &used, "\r");
        for (unsigned i = 0; i < snapshot->count[section]; ++i) {
            const Reading *row = &snapshot->rows[section][i];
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
