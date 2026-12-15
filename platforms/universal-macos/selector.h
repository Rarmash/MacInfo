#ifndef MACINFO_UNIVERSAL_SELECTOR_H
#define MACINFO_UNIVERSAL_SELECTOR_H

#include <stdint.h>

enum mi_cpu {
    MI_I386 = 7,
    MI_X86_64 = 0x01000007,
    MI_PPC = 18,
    MI_PPC64 = 0x01000012,
    MI_ARM64 = 0x0100000c
};

struct mi_version { unsigned major, minor, patch; };

int mi_parse_version(const char *text, struct mi_version *version);
const char *mi_select(enum mi_cpu cpu, struct mi_version os);
int mi_xml_product_version(const char *xml, struct mi_version *version);

#endif
