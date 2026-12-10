#import "../Views/Inspector.h"
#import "../Models/Ownership.h"
#import "../Providers/SystemProvider.h"

int main(void) {
#if defined(MI_LEOPARD)
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
#else
    @autoreleasepool {
#endif
        NSApplication *application = [NSApplication sharedApplication];
#if !defined(MI_LEOPARD)
        __attribute__((objc_precise_lifetime))
#endif
        MIInspector *inspector = MIAutorelease([[MIInspector alloc] initWithProvider:MIAutorelease([MISystemProvider new])]);
        application.delegate = inspector;
        [application run];
        application.delegate = nil;
#if defined(MI_LEOPARD)
    [pool release];
#else
    }
#endif
    return 0;
}
