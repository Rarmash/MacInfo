#include "macho.h"
#include <limits.h>

static uint32_t word(const unsigned char *p, int little)
{
    if (little) return (uint32_t)p[0] | (uint32_t)p[1]<<8 |
                       (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
    return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 |
           (uint32_t)p[2]<<8 | (uint32_t)p[3];
}

static int read_at(FILE *fp, unsigned long off, unsigned char *buf, size_t size)
{
    return off <= (unsigned long)LONG_MAX &&
           fseek(fp, (long)off, SEEK_SET) == 0 && fread(buf, 1, size, fp) == size;
}

static int supports(struct mi_version os, uint32_t encoded)
{
    unsigned a = encoded >> 16, b = (encoded >> 8) & 255U, c = encoded & 255U;
    return os.major > a || (os.major == a &&
           (os.minor > b || (os.minor == b && os.patch >= c)));
}

static uint64_t wide_word(const unsigned char *p, int little)
{
    uint64_t a = word(p, little), b = word(p + 4, little);
    return little ? a | b << 32 : a << 32 | b;
}

static int thin(FILE *fp, unsigned long off, unsigned long length, enum mi_cpu cpu,
                struct mi_version os)
{
    unsigned char h[32], cmd[48];
    uint32_t magic, count, commands, i, header, pos, end;
    int little, entry = 0, segment = 0;
    if (length < 28 || !read_at(fp, off, h, 28)) return 0;
    magic = word(h, 0);
    little = magic == 0xcefaedfeU || magic == 0xcffaedfeU;
    if (!little && magic != 0xfeedfaceU && magic != 0xfeedfacfU) return 0;
    header = magic == 0xfeedfacfU || magic == 0xcffaedfeU ? 32U : 28U;
    if (word(h + 4, little) != (uint32_t)cpu ||
        word(h + 12, little) != 2 || length < header) return 0;
    if ((header == 32) != (((uint32_t)cpu & 0x01000000U) != 0)) return 0;
    count = word(h + 16, little);
    commands = word(h + 20, little);
    if (!count || count > 4096 || commands > length - header || count > commands / 8 ||
        commands > 4U * 1024U * 1024U) return 0;
    pos = header;
    end = header + commands;
    for (i = 0; i < count; ++i) {
        uint32_t kind, size;
        if (end - pos < 8 || !read_at(fp, off + pos, cmd, 8)) return 0;
        kind = word(cmd, little);
        size = word(cmd + 4, little);
        if (size < 8 || (size & 3) || size > end - pos) return 0;
        if (kind == 1 || kind == 0x19) {
            uint64_t start, bytes;
            if (size < (kind == 1 ? 56U : 72U) ||
                !read_at(fp, off + pos, cmd, kind == 1 ? 40 : 48)) return 0;
            start = kind == 1 ? word(cmd + 32, little) : wide_word(cmd + 40, little);
            if (kind == 1) bytes = word(cmd + 36, little);
            else {
                if (!read_at(fp, off + pos + 48, cmd, 8)) return 0;
                bytes = wide_word(cmd, little);
            }
            if (start > length || bytes > length - start) return 0;
            if (bytes) segment = 1;
        }
        if (kind == 5 || kind == 0x80000028U) {
            if (size < (kind == 5 ? 16U : 24U)) return 0;
            if (kind == 0x80000028U) {
                if ((os.major == 10 && os.minor < 8) ||
                    !read_at(fp, off + pos, cmd, 16) ||
                    wide_word(cmd + 8, little) >= length) return 0;
            }
            entry = 1;
        }
        if (kind == 0x25 || kind == 0x2f || kind == 0x30) return 0;
        if (kind == 0x24 || kind == 0x32) {
            uint32_t v;
            if (size < (kind == 0x24 ? 16U : 24U) || !read_at(fp, off + pos, cmd, 16))
                return 0;
            if (kind == 0x32 && word(cmd + 8, little) != 1) return 0; /* macOS, not iOS */
            v = word(cmd + (kind == 0x24 ? 8 : 12), little);
            if (!supports(os, v)) return 0;
        }
        pos += size;
    }
    return pos == end && entry && segment;
}

int mi_macho_executable(FILE *fp, enum mi_cpu cpu, struct mi_version os)
{
    unsigned char h[32];
    long end;
    uint32_t magic, count, i, stride, kinds[32];
    unsigned long offsets[32], lengths[32];
    unsigned long match_offset = 0, match_length = 0;
    int wide;
    if (fseek(fp, 0, SEEK_END) != 0 || (end = ftell(fp)) < 28 ||
        !read_at(fp, 0, h, 8)) return 0;
    magic = word(h, 0);
    if (magic != 0xcafebabeU && magic != 0xcafebabfU)
        return thin(fp, 0, (unsigned long)end, cpu, os);
    wide = magic == 0xcafebabfU;
    stride = wide ? 32U : 20U;
    count = word(h + 4, 0);
    if (!count || count > 32 || (unsigned long)end < 8 + count * stride) return 0;
    for (i = 0; i < count; ++i) {
        uint32_t kind, align, j;
        unsigned long off, length;
        if (!read_at(fp, 8 + i * stride, h, stride)) return 0;
        kind = word(h, 0);
        /* Reject values outside the deliberately bounded 32-bit file domain. */
        if (wide && (word(h + 8, 0) || word(h + 16, 0) || word(h + 28, 0))) return 0;
        off = word(h + (wide ? 12 : 8), 0);
        length = word(h + (wide ? 20 : 12), 0);
        align = word(h + (wide ? 24 : 16), 0);
        if (off < 8 + count * stride || off > (unsigned long)end ||
            length < 28 || length > (unsigned long)end - off ||
            align >= 32 || (off & ((1UL << align) - 1))) return 0;
        for (j = 0; j < i; ++j)
            if (kinds[j] == kind ||
                (off < offsets[j] + lengths[j] && offsets[j] < off + length)) return 0;
        kinds[i] = kind; offsets[i] = off; lengths[i] = length;
        if (kind == (uint32_t)cpu) { match_offset = off; match_length = length; }
    }
    return match_offset != 0 && thin(fp, match_offset, match_length, cpu, os);
}
