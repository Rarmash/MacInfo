#import <AppKit/AppKit.h>
#import <ApplicationServices/ApplicationServices.h>
#import <IOKit/IOKitLib.h>
#import <IOKit/pwr_mgt/IOPMLib.h>
#include <stdarg.h>
#if !defined(MI_CHEETAH)
#include <stdint.h>
#endif
#include <string.h>

typedef struct { uint64_t bytes; long double ratio; } Sample;

static __attribute__((noinline)) Sample sample(int marker, ...) {
    va_list args;
    va_start(args, marker);
    Sample result;
    result.bytes = va_arg(args, uint64_t);
    result.ratio = va_arg(args, long double);
    va_end(args);
    return result;
}

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    NSView *view = [[NSView alloc] initWithFrame:NSMakeRect(0, 0, 16, 16)];
    uint32_t marker = 0x01020304;
    const unsigned char expected[] = {1, 2, 3, 4};
    volatile uint64_t bytes = UINT64_C(0x100000005);
    Sample result = sample(0, bytes, 1.25L);
    CFStringRef label = CFStringCreateWithCString(kCFAllocatorDefault, "MacInfo probe", kCFStringEncodingASCII);
    CFMutableDictionaryRef media = IOServiceMatching("IOMedia");
    CFArrayRef power = NULL;
    mach_port_t master = MACH_PORT_NULL;
    if (IOMasterPort(MACH_PORT_NULL, &master) == KERN_SUCCESS) {
        IOPMCopyBatteryInfo(master, &power);
        mach_port_deallocate(mach_task_self(), master);
    }
    CGDisplayCount count = 0;
    (void)CGGetActiveDisplayList(0, NULL, &count);
    BOOL valid = view && label && media && sizeof(void *) == 4 && sizeof(long double) == 8 &&
        memcmp(&marker, expected, sizeof(expected)) == 0 && result.bytes == bytes && result.ratio == 1.25L;
    if (power) CFRelease(power);
    if (media) CFRelease(media);
    if (label) CFRelease(label);
    [view release];
    [pool release];
    return valid ? 0 : 1;
}
