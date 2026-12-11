#include <Multiverse.h>
#include <string.h>

int main(void)
{
    static const char expected[] = "MacInfo 68k";
    Handle contents = NewHandle(0);
    if (!contents)
        return 1;
    long offset = 0;
    long result = ZeroScrap();
    if (result == noErr)
        result = PutScrap(sizeof(expected) - 1, 'TEXT', (Ptr)expected);
    if (result == noErr) {
        long size = GetScrap(contents, 'TEXT', &offset);
        if (size != sizeof(expected) - 1 ||
            memcmp(*contents, expected, sizeof(expected) - 1))
            result = 2;
    }
    DisposeHandle(contents);
    return result != noErr;
}
