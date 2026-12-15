#import <Foundation/Foundation.h>
#ifndef __has_feature
#define __has_feature(feature) 0
#endif

#if __has_feature(objc_arc)
#define MI_BRIDGE __bridge
#else
#define MI_BRIDGE
#endif

// Factories and borrowed UI objects return +0 in both ownership modes.
#if __has_feature(objc_arc)
#define MIAutorelease(object) (object)
#else
#define MIAutorelease(object) [(object) autorelease]
#endif

// Some GNU Darwin frontends mark non-ASCII constant CFStrings as ASCII.
static inline NSString *MIUTF8(const char *text) {
    return [NSString stringWithUTF8String:text];
}

static inline id MITransferCF(CFTypeRef object) {
#if __has_feature(objc_arc)
    return CFBridgingRelease(object);
#else
    return MIAutorelease((id)object);
#endif
}

#if defined(MI_TIGER)
// Tiger's Objective-C runtime lacks the compiler's synthesized ownership helpers.
#define MI_TIGER_ACCESSORS(type, getter, setter, ivar, ownership) \
    - (type)getter { return ivar; } \
    - (void)setter:(type)value { \
        type owned = [value ownership]; \
        [ivar release]; \
        ivar = owned; \
    }
#endif
