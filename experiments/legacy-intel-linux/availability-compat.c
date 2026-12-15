#include <stdint.h>
#include <limits.h>
/* Bridge newer compiler spelling to the supplied Xcode 9.4.1 runtime's
   original OS availability check. These product objects target macOS only. */
extern int32_t __isOSVersionAtLeast(int32_t, int32_t, int32_t);
int32_t __isPlatformVersionAtLeast(uint32_t platform, uint32_t major,
    uint32_t minor, uint32_t patch)
{
    if (platform != 1 || major > INT32_MAX || minor > INT32_MAX || patch > INT32_MAX)
        return 0;
    return __isOSVersionAtLeast((int32_t)major, (int32_t)minor, (int32_t)patch);
}
