#import "../Views/Inspector.h"
#import "../Providers/SystemProvider.h"

int main(void) {
    @autoreleasepool {
        NSApplication *application = NSApplication.sharedApplication;
        MIInspector *inspector = [[MIInspector alloc] initWithProvider:[MISystemProvider new]];
        application.delegate = inspector;
        [application run];
    }
    return 0;
}
