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

static inline id MITransferCF(CFTypeRef object) {
#if __has_feature(objc_arc)
    return CFBridgingRelease(object);
#else
    return MIAutorelease((id)object);
#endif
}
