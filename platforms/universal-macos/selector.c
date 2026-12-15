#include "selector.h"

#include <string.h>

/* Product version, not Darwin's kernel release or a floating-point number. */
int mi_parse_version(const char *text, struct mi_version *version)
{
    unsigned v[3] = {0, 0, 0}, i;
    for (i = 0; i != 3; ++i) {
        unsigned n = 0;
        if (*text < '0' || *text > '9') return 0;
        if (*text == '0' && text[1] >= '0' && text[1] <= '9') return 0;
        do {
            n = n * 10 + (unsigned)(*text++ - '0');
            if (n > 999) return 0;
        } while (*text >= '0' && *text <= '9');
        v[i] = n;
        if (*text != '.') break;
        ++text;
        if (i == 2) return 0;
    }
    if (*text || i == 0 || !v[0]) return 0;
    version->major = v[0]; version->minor = v[1]; version->patch = v[2];
    return 1;
}

int mi_xml_product_version(const char *xml, struct mi_version *version)
{
    const char key[] = "<key>ProductVersion</key>";
    const char *s = strstr(xml, key), *end;
    char value[12];
    size_t n;
    if (!s || strstr(s + sizeof key - 1, key)) return 0;
    s += sizeof key - 1;
    while (*s == ' ' || *s == '\r' || *s == '\n' || *s == '\t') ++s;
    if (strncmp(s, "<string>", 8) != 0) return 0;
    s += 8;
    end = strstr(s, "</string>");
    if (!end || (n = (size_t)(end - s)) >= sizeof value) return 0;
    memcpy(value, s, n); value[n] = '\0';
    return mi_parse_version(value, version);
}

/* Policy is based on the executing slice, not uname's idea of the hardware.
 * A translated x86_64 process remains x86_64 for dispatch. The table encodes
 * candidate profile floors, not blanket runtime claims. */
const char *mi_select(enum mi_cpu cpu, struct mi_version os)
{
    if (os.major >= 11) {
        if (cpu != MI_ARM64 && cpu != MI_X86_64) return NULL;
        return os.major == 11 ? "big-sur" : "modern";
    }
    if (os.major != 10) return NULL;
    switch (cpu) {
    case MI_PPC:
        switch (os.minor) {
        case 0: return os.patch >= 4 ? "legacy-cheetah" : NULL;
        case 1: return os.patch >= 5 ? "legacy-puma" : NULL;
        case 2: return os.patch >= 8 ? "legacy-jaguar" : NULL;
        case 3: return os.patch >= 9 ? "legacy-panther" : NULL;
        case 4: return "legacy-tiger";
        case 5: return "legacy-leopard";
        default: return NULL;
        }
    case MI_PPC64:
        return os.minor == 5 ? "legacy-leopard" : NULL;
    case MI_I386:
        if (os.minor == 4 && os.patch >= 4) return "legacy-tiger";
        if (os.minor == 5) return "legacy-leopard";
        if (os.minor >= 6 && os.minor < 15) return "legacy-snow-leopard";
        return NULL;
    case MI_X86_64:
        if (os.minor == 5) return "legacy-leopard";
        if (os.minor == 6) return "legacy-snow-leopard";
        if (os.minor >= 7 && os.minor <= 12) return "legacy-lion";
        if (os.minor >= 13 && os.minor <= 15) return "legacy-intel";
        return NULL;
    default:
        return NULL;
    }
}
