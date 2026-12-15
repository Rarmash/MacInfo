/*
 * Native wrapper. Never loads code into its own address space or uses a shell.
 * The executing slice selects an era-specific existing app executable.
 */
#include "macho.h"
#include "selector.h"

#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#if !defined(__APPLE__)
#error This launcher needs Darwin process and bundle APIs. The selector and verifier tests are portable.
#endif

#include <sys/sysctl.h>
#ifndef MI_LEGACY_APPLE_VECTOR
#include <mach-o/dyld.h>
#endif

#if defined(__arm64__) || defined(__aarch64__)
#define MI_CURRENT_CPU MI_ARM64
#elif defined(__x86_64__)
#define MI_CURRENT_CPU MI_X86_64
#elif defined(__i386__)
#define MI_CURRENT_CPU MI_I386
#elif defined(__ppc64__) || defined(__powerpc64__)
#define MI_CURRENT_CPU MI_PPC64
#elif defined(__ppc__) || defined(__powerpc__)
#define MI_CURRENT_CPU MI_PPC
#else
#error No MacInfo dispatch policy for this slice
#endif

static int macos_version(struct mi_version *version)
{
    char v[32] = {0};
    size_t n = sizeof v - 1;
    if (sysctlbyname("kern.osproductversion", v, &n, NULL, 0) == 0 &&
        n < sizeof v && mi_parse_version(v, version)) return 1;
    /* Historical fallback. No shell, sw_vers, environment substitution,
       or ProductUserVisibleVersion compatibility spoofing. */
    {
        char xml[8192];
        FILE *fp = fopen("/System/Library/CoreServices/SystemVersion.plist", "rb");
        int ok;
        if (!fp) return 0;
        n = fread(xml, 1, sizeof xml - 1, fp);
        ok = !ferror(fp) && feof(fp) && !memchr(xml, '\0', n);
        fclose(fp);
        if (!ok) return 0;
        xml[n] = '\0';
        return mi_xml_product_version(xml, version);
    }
}

static int executable_path(char out[PATH_MAX], const char *legacy_path)
{
    char raw[PATH_MAX];
#ifdef MI_LEGACY_APPLE_VECTOR
    const char prefix[] = "executable_path=";
    if (!legacy_path) return 0;
    if (!strncmp(legacy_path, prefix, sizeof prefix - 1))
        legacy_path += sizeof prefix - 1;
    /* Historical CRT uses the kernel's apple vector, not caller argv[0].
       A relative or absent path must not consult PATH or the working directory. */
    if (*legacy_path != '/' || strlen(legacy_path) >= sizeof raw) return 0;
    strcpy(raw, legacy_path);
#else
    uint32_t size = sizeof raw;
    (void)legacy_path;
    if (_NSGetExecutablePath(raw, &size) != 0) return 0;
#endif
    return raw[0] == '/' && realpath(raw, out) != NULL;
}

static int fail(const char *reason, const char *profile, int code)
{
    /* The historical Apple GCC variadic stdio ABI can import $LDBLStub
       symbols absent from some early libSystem builds. These are plain strings. */
    fputs("MacInfo: ", stderr);
    fputs(reason, stderr);
    if (profile) {
        fputs(" (", stderr);
        fputs(profile, stderr);
        fputs("). Re-extract the original package.\n", stderr);
    } else {
        fputs(".\n", stderr);
    }
    return code;
}

static int payload_path(char path[PATH_MAX], const char *profile)
{
    static const char *const parts[] = {"/Helpers/", ".app/Contents/MacOS/MacInfo"};
    static const char tail[] = "/MacOS/MacInfo";
    struct stat st;
    char *start, *p;
    const size_t n = strlen(path), suffix = sizeof tail - 1;
    const size_t extra = strlen(parts[0]) + strlen(profile) + strlen(parts[1]);
    if (n <= suffix || strcmp(path + n - suffix, tail)) return -1;
    path[n - suffix] = '\0';
    if (strlen(path) + extra >= PATH_MAX) return -1;
    start = path + strlen(path);
    strcpy(start, parts[0]);
    strcat(start, profile);
    strcat(start, parts[1]);
    /* Reject symlinks and special files inside the selected helper path.
       The entire signed or user-owned .app still has to be trusted. */
    for (p = start + 1; *p; ++p) {
        if (*p != '/') continue;
        *p = '\0';
        if (lstat(path, &st) != 0) return errno == ENOENT ? 0 : -1;
        if (!S_ISDIR(st.st_mode)) return -1;
        *p = '/';
    }
    if (lstat(path, &st) != 0) return errno == ENOENT ? 0 : -1;
    if (!S_ISREG(st.st_mode) || !(st.st_mode & (S_IXUSR | S_IXGRP | S_IXOTH))) return -1;
    return 1;
}

#if defined(MI_WITH_LAUNCH_SERVICES) && defined(MI_WITH_MODERN_EXEC_BRIDGE)
#error Choose either the in-process or the separately linked GUI bridge
#endif
#ifdef MI_WITH_LAUNCH_SERVICES
int mi_open_gui(const char *path);
#endif

#if defined(MI_WITH_LAUNCH_SERVICES) || defined(MI_WITH_MODERN_EXEC_BRIDGE)

static int should_open_gui(int argc, char **argv, struct mi_version os)
{
    if (argc != 1 && !(argc == 2 && !strncmp(argv[1], "-psn_", 5))) return 0;
    if (os.major < 11 && (os.major != 10 || os.minor < 15)) return 0;
    if (MI_CURRENT_CPU == MI_X86_64 && os.major >= 11) {
        int translated = 0;
        size_t size = sizeof translated;
        if (sysctlbyname("sysctl.proc_translated", &translated, &size, NULL, 0) == 0 &&
            size == sizeof translated && translated != 0) return 0;
    }
    return 1;
}
#endif

#ifdef MI_WITH_MODERN_EXEC_BRIDGE
static int exec_gui_bridge(char *payload, const char *profile)
{
    static const char leaf[] = "/MacOS/MacInfoGUIBridge";
    size_t suffix = sizeof("/Helpers/") - 1 + strlen(profile) +
                    sizeof(".app/Contents/MacOS/MacInfo") - 1;
    size_t n = strlen(payload);
    char sibling[PATH_MAX];
    char *args[] = {sibling, payload, NULL};
    struct stat st;

    /* payload_path already constructed and verified this payload path.
       Strip its fixed suffix, not an arbitrary matching parent directory. */
    if (n <= suffix || n - suffix + sizeof leaf > sizeof sibling)
        return fail("invalid GUI bridge path", profile, 70);
    memcpy(sibling, payload, n - suffix);
    memcpy(sibling + n - suffix, leaf, sizeof leaf);
    if (lstat(sibling, &st) || !S_ISREG(st.st_mode) ||
        !(st.st_mode & (S_IXUSR | S_IXGRP | S_IXOTH)))
        return fail("missing or invalid GUI bridge", profile, 70);
    execv(sibling, args);
    return fail("cannot start the GUI bridge", profile, 70);
}
#endif

static int run(int argc, char **argv, const char *legacy_path)
{
    struct mi_version os;
    const char *profile;
    char path[PATH_MAX];
    FILE *fp;
    int availability, valid;
    if (!macos_version(&os)) return fail("cannot identify this macOS version", NULL, 69);
    profile = mi_select(MI_CURRENT_CPU, os);
    if (!profile) return fail("unsupported operating system or architecture", NULL, 69);
    if (!executable_path(path, legacy_path))
        return fail("cannot locate the MacInfo bundle", NULL, 69);
    availability = payload_path(path, profile);
    if (!availability) return fail("missing payload", profile, 66);
    if (availability < 0) return fail("invalid payload path or execute permission", profile, 65);
    fp = fopen(path, "rb");
    if (!fp) return fail("cannot read payload", profile, 66);
    valid = mi_macho_executable(fp, MI_CURRENT_CPU, os);
    fclose(fp);
    if (!valid) return fail("invalid or incompatible Mach-O payload", profile, 65);
    if (argc == 2 && !strcmp(argv[1], "--macinfo-check")) {
        fputs("profile=", stdout);
        fputs(profile, stdout);
        fputs("\n", stdout);
        return 0;
    }
#ifdef MI_WITH_LAUNCH_SERVICES
    if (should_open_gui(argc, argv, os)) {
        int result = mi_open_gui(path);
        if (result >= 0) return result;
    }
#elif defined(MI_WITH_MODERN_EXEC_BRIDGE)
    if (should_open_gui(argc, argv, os)) return exec_gui_bridge(path, profile);
#endif
    argv[0] = path;
    execv(path, argv);
    {
        const int error = errno;
        fputs("MacInfo: cannot launch ", stderr);
        fputs(profile, stderr);
        fputs(": ", stderr);
        fputs(strerror(error), stderr);
        fputs("\n", stderr);
    }
    return 126;
}

#ifdef MI_LEGACY_APPLE_VECTOR
int main(int argc, char **argv, char **envp, char **apple)
{
    (void)envp;
    return run(argc, argv, apple ? apple[0] : NULL);
}
#else
int main(int argc, char **argv)
{
    return run(argc, argv, NULL);
}
#endif
