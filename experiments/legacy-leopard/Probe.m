#import <AppKit/AppKit.h>
#import <CoreFoundation/CoreFoundation.h>
#import <ApplicationServices/ApplicationServices.h>
#import <DiskArbitration/DiskArbitration.h>
#import <IOKit/IOKitLib.h>
#import <OpenGL/OpenGL.h>
#include <IOKit/ps/IOPowerSources.h>
#include <stdint.h>
#include <string.h>

extern CGLContextObj CGLGetCurrentContext(void) __attribute__((weak_import));

int main(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    uint32_t marker = UINT32_C(0x01234567);
    unsigned char bytes[sizeof(marker)];
#if defined(__BIG_ENDIAN__)
    const unsigned char expected[] = { 0x01, 0x23, 0x45, 0x67 };
#else
    const unsigned char expected[] = { 0x67, 0x45, 0x23, 0x01 };
#endif
    CFStringRef label = CFStringCreateCopy(kCFAllocatorDefault, CFSTR("MacInfo Leopard probe"));
    CFMutableDictionaryRef matching = IOServiceMatching("IOService");
    DASessionRef session = DASessionCreate(kCFAllocatorDefault);
    if (CGLGetCurrentContext != NULL) (void)CGLGetCurrentContext();
    (void)CGMainDisplayID();
    BOOL valid = [NSView class] != Nil && label != NULL && matching != NULL && session != NULL;
    CFTypeRef power = IOPSCopyPowerSourcesInfo();
    if (power) CFRelease(power);
    if (session) CFRelease(session);
    if (matching) CFRelease(matching);
    if (label) CFRelease(label);
    memcpy(bytes, &marker, sizeof(bytes));
    [pool release];
    return valid && memcmp(bytes, expected, sizeof(bytes)) == 0 ? 0 : 1;
}
