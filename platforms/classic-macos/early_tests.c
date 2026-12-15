#include "early_model.h"
#include <assert.h>
#include <string.h>

static int clear_ok, put_ok, clear_calls, put_calls;
static int clear(void) { ++clear_calls; return clear_ok; }
static int put(const char *bytes, size_t n)
{
    assert(n == 1 && bytes[0] == '0');
    ++put_calls;
    return put_ok;
}

int main(void)
{
    assert(early_system_version(-1, 0x0085) == 0x0085);
    assert(early_system_version(-1, 0x0097) == 0x0097);
    assert(!early_system_version(-1, 0x0070) && !early_system_version(-1, 0x009f));
    char version[6];
    early_version_text(version, 0x0097);
    assert(!strcmp(version, "0.97"));
    early_version_text(version, 0x0110);
    assert(!strcmp(version, "1.1"));
    early_version_text(version, 0x0211);
    assert(!strcmp(version, "2.1.1"));
    assert(early_system_version(-1, 0x0100) == 0x0100);
    assert(early_system_version(-1, 0x0110) == 0x0110);
    assert(early_system_version(-1, 0x0200) == 0x0200);
    assert(!early_system_version(-1, 0) && !early_system_version(+1, 0x0100));
    assert(!early_system_version(-1, 0x019f) && !early_system_version(-1, 0x0300));
    uint32_t address, total, available;
    assert(early_address24(0x84020000, &address) && address == 131072);
    assert(early_address24(0x00080000, &address) && address == 524288);
    assert(!early_address24(0xff000000, &address));
    assert(early_volume_bytes(391, 0, 1024, &total, &available));
    assert(total == 400384 && available == 0);
    assert(!early_volume_bytes(1, 2, 1024, &total, &available));
    assert(!early_volume_bytes(65535, 0, 0x40000000, &total, &available));
    assert(!early_volume_bytes(1, 0, 0, &total, &available));
    char value[EarlyTextSize];
    early_decimal(value, UINT32_MAX);
    assert(!strcmp(value, "4294967295"));
    early_decimal(value, 0);
    assert(!strcmp(value, "0"));
    const unsigned char p[] = {4, 'T', 'e', 's', 't', '!'};
    early_pascal(value, p);
    assert(!strcmp(value, "Test"));
    EarlySnapshot s = {0};
    early_add(&s, "Zero", Available, 0, "0");
    early_add(&s, "Missing", Unavailable, 0, 0);
    early_add(&s, "Error", ReadingError, -50, 0);
    early_add(&s, "NA", NotApplicable, 0, 0);
    assert(!strcmp(early_value(&s.rows[0]), "0"));
    assert(!strcmp(early_value(&s.rows[1]), "Unavailable"));
    assert(!strcmp(early_value(&s.rows[2]), "Error") && s.rows[2].error == -50);
    assert(!strcmp(early_value(&s.rows[3]), "Not applicable"));
    for (unsigned i = 0; i < 10; ++i) early_add(&s, "Overflow", Available, 0, "");
    assert(s.count == EarlyRows);
    /* Both the complete worst-case payload and the terminator must fit,
       even with the formatter's truncation reserve withheld. */
    char maximum_payload[938], maximum_report[EarlyReportBytes];
    memset(maximum_payload, 'x', sizeof(maximum_payload) - 1);
    maximum_payload[sizeof(maximum_payload) - 1] = 0;
    EarlyReport full = {maximum_report, 0, sizeof(maximum_report), 0};
    early_append(&full, maximum_payload);
    early_report_finish(&full);
    assert(!full.truncated && full.length == sizeof(maximum_payload) - 1);
    assert(!strcmp(maximum_report, maximum_payload));
    char bytes[28];
    EarlyReport report = {bytes, 0, sizeof(bytes), 0};
    early_append(&report, "A long sentence that exceeds the bound");
    early_report_finish(&report);
    assert(report.truncated && report.length < sizeof(bytes));
    assert(strstr(bytes, "[Report truncated]") && bytes[report.length] == 0);
    assert(!early_copy_text(NULL, 12, clear, put) && !clear_calls && !put_calls);
    assert(!early_copy_text("", 0, clear, put) && !clear_calls && !put_calls);
    assert(!early_copy_text("0", 1, clear, put) && clear_calls == 1 && !put_calls);
    clear_ok = 1;
    assert(!early_copy_text("0", 1, clear, put) && clear_calls == 2 && put_calls == 1);
    put_ok = 1;
    assert(early_copy_text("0", 1, clear, put) && clear_calls == 3 && put_calls == 2);
    return 0;
}
