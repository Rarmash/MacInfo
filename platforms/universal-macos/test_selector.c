#include "macho.h"
#include "selector.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void expect(enum mi_cpu cpu, const char *version, const char *name)
{
    struct mi_version os;
    const char *got;
    assert(mi_parse_version(version, &os));
    got = mi_select(cpu, os);
    if (!name) assert(!got);
    else assert(got && !strcmp(got, name));
}

static void test_dispatch(void)
{
    struct mi_version v;
    const char *bad[] = {"", "10", "0.1", "10.", "10.0.4.0", "10.0.", "010.3",
                         "10.03", "10.3.03", "11.0x", "1000.0", "-10.8", "10.5\n"};
    size_t i;
    for (i = 0; i < sizeof bad / sizeof *bad; ++i) assert(!mi_parse_version(bad[i], &v));
    assert(mi_xml_product_version("<dict><key>ProductVersion</key>\n\t<string>10.0.4</string></dict>", &v));
    assert(v.major == 10 && v.minor == 0 && v.patch == 4);
    assert(!mi_xml_product_version("<key>ProductUserVisibleVersion</key><string>11.0</string>", &v));
    assert(!mi_xml_product_version("<key>ProductVersion</key><string>10.9</string><key>ProductVersion</key>", &v));
    assert(!mi_xml_product_version("<key>ProductVersion</key><integer>10</integer>", &v));
    expect(MI_PPC, "10.0.3", NULL);
    expect(MI_PPC, "10.0.4", "legacy-cheetah");
    expect(MI_PPC, "10.1.4", NULL);
    expect(MI_PPC, "10.1.5", "legacy-puma");
    expect(MI_PPC, "10.2.7", NULL);
    expect(MI_PPC, "10.2.8", "legacy-jaguar");
    expect(MI_PPC, "10.3.8", NULL);
    expect(MI_PPC, "10.3.9", "legacy-panther");
    expect(MI_PPC, "10.4.11", "legacy-tiger");
    expect(MI_PPC, "10.5.8", "legacy-leopard");
    expect(MI_PPC, "10.6", NULL);
    expect(MI_PPC64, "10.4.11", NULL);
    expect(MI_PPC64, "10.5", "legacy-leopard");
    expect(MI_PPC64, "10.6", NULL);
    expect(MI_I386, "10.4.3", NULL);
    expect(MI_I386, "10.4.4", "legacy-tiger");
    expect(MI_I386, "10.5", "legacy-leopard");
    expect(MI_I386, "10.6", "legacy-snow-leopard");
    expect(MI_I386, "10.14.6", "legacy-snow-leopard");
    expect(MI_I386, "10.15", NULL);
    expect(MI_I386, "11.0", NULL);
    expect(MI_X86_64, "10.4.11", NULL);
    expect(MI_X86_64, "10.5", "legacy-leopard");
    expect(MI_X86_64, "10.6.8", "legacy-snow-leopard");
    expect(MI_X86_64, "10.7", "legacy-lion");
    expect(MI_X86_64, "10.12.6", "legacy-lion");
    expect(MI_X86_64, "10.13", "legacy-intel");
    expect(MI_X86_64, "10.15.7", "legacy-intel");
    expect(MI_X86_64, "11.0", "big-sur");
    expect(MI_ARM64, "10.15", NULL);
    expect(MI_ARM64, "11.7.10", "big-sur");
    expect(MI_ARM64, "12.0.1", "modern");
    expect(MI_X86_64, "12.0", "modern");
    expect(MI_X86_64, "27.3", "modern"); /* x86_64 process under Rosetta on ARM. */
    expect((enum mi_cpu)123, "27.3", NULL);
}

static void put(unsigned char *p, uint32_t v, int little)
{
    unsigned i;
    for (i = 0; i < 4; ++i) p[little ? i : 3 - i] = (unsigned char)(v >> (8 * i));
}

static void make_thin(unsigned char *p, enum mi_cpu cpu)
{
    int ppc = cpu == MI_PPC || cpu == MI_PPC64, little = !ppc;
    int big = ((uint32_t)cpu & 0x01000000U) != 0;
    unsigned h = big ? 32U : 28U, s = big ? 72U : 56U;
    memset(p, 0, 256);
    put(p, big ? 0xfeedfacfU : 0xfeedfaceU, little);
    put(p+4, (uint32_t)cpu, little);
    put(p+12, 2, little);
    put(p+16, 3, little);
    put(p+20, s + 16 + 16, little);
    put(p+h, big ? 0x19 : 1, little);
    put(p+h+4, s, little);
    put(p+h+(big ? (little ? 48 : 52) : 36), 256, little);
    put(p+h+s, 5, little);
    put(p+h+s+4, 16, little);
    put(p+h+s+16, 0x24, little);
    put(p+h+s+20, 16, little);
    put(p+h+s+24, 0x000a0500U, little);
}

static int test_file(const unsigned char *p, size_t n, enum mi_cpu cpu, struct mi_version os)
{
    FILE *f = tmpfile();
    int ok;
    assert(f && fwrite(p, 1, n, f) == n);
    ok = mi_macho_executable(f, cpu, os);
    fclose(f);
    return ok;
}

static void test_format(void)
{
    unsigned char thin[256], fat[8192] = {0};
    struct mi_version good = {10, 5, 0}, old = {10, 4, 11};
    make_thin(thin, MI_X86_64);
    assert(test_file(thin, sizeof thin, MI_X86_64, good));
    assert(!test_file(thin, sizeof thin, MI_X86_64, old));
    assert(!test_file(thin, sizeof thin, MI_ARM64, good));
    assert(!test_file(thin, 255, MI_X86_64, good)); /* segment truncated, header correct */
    thin[36] = 4;
    assert(!test_file(thin, sizeof thin, MI_X86_64, good));
    put(fat, 0xcafebabeU, 0);
    put(fat+4, 2, 0);
    put(fat+8, MI_PPC, 0);
    put(fat+16, 1024, 0); put(fat+20, 256, 0); put(fat+24, 10, 0);
    put(fat+28, MI_X86_64, 0);
    put(fat+36, 4096, 0); put(fat+40, 256, 0); put(fat+44, 12, 0);
    make_thin(fat+1024, MI_PPC);
    make_thin(fat+4096, MI_X86_64);
    assert(test_file(fat, sizeof fat, MI_PPC, good));
    assert(test_file(fat, sizeof fat, MI_X86_64, good));
    assert(!test_file(fat, sizeof fat, MI_I386, good));
    put(fat+28, MI_PPC, 0);
    assert(!test_file(fat, sizeof fat, MI_PPC, good)); /* duplicate CPU */
    put(fat+28, MI_X86_64, 0);
    put(fat+36, 1024, 0); put(fat+44, 10, 0);
    assert(!test_file(fat, sizeof fat, MI_X86_64, good)); /* overlapping ranges */
    put(fat+4, 33, 0);
    assert(!test_file(fat, sizeof fat, MI_PPC, good));
}

int main(void)
{
    test_dispatch();
    test_format();
    puts("Universal selector and Mach-O boundary tests passed");
    return 0;
}
