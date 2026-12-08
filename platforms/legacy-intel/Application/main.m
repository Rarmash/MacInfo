#import "../Views/Inspector.h"
#import "../Models/Ownership.h"
#import "../Providers/SystemProvider.h"

int main(void) {
    @autoreleasepool {
        NSApplication *application = NSApplication.sharedApplication;
        __attribute__((objc_precise_lifetime)) MIInspector *inspector = MIAutorelease([[MIInspector alloc] initWithProvider:MIAutorelease([MISystemProvider new])]);
        application.delegate = inspector;
        [application run];
        application.delegate = nil;
    }
    return 0;
}
