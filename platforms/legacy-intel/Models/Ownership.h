#import <Foundation/Foundation.h>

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
