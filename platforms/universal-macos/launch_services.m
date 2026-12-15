#import <AppKit/AppKit.h>
#include <dispatch/dispatch.h>
#include <stdio.h>
#include <string.h>

/* A native GUI open should be addressed to the helper's bundle, not to an
 * outer process that disappears into exec before it registers with AppKit.
 * Keep historical and explicit command-line execution in the C launcher. */
int mi_open_gui(const char *path)
{
    if (@available(macOS 10.15, *)) {
        @autoreleasepool {
            NSString *name = [[NSFileManager defaultManager]
                stringWithFileSystemRepresentation:path length:strlen(path)];
            if (!name) return 70;
            NSString *bundle = [[name stringByDeletingLastPathComponent]
                stringByDeletingLastPathComponent];
            bundle = [bundle stringByDeletingLastPathComponent];
            NSURL *url = [NSURL fileURLWithPath:bundle isDirectory:YES];
            NSWorkspaceOpenConfiguration *config = [NSWorkspaceOpenConfiguration configuration];
            config.activates = YES;
            config.createsNewApplicationInstance = NO;
            config.allowsRunningApplicationSubstitution = NO;
            config.addsToRecentItems = NO;
            config.promptsUserIfNeeded = NO;
            __block BOOL done = NO;
            __block NSError *error;
            __block NSRunningApplication *app;
            [NSWorkspace.sharedWorkspace openApplicationAtURL:url configuration:config
                completionHandler:^(NSRunningApplication *launched, NSError *failure) {
                    dispatch_async(dispatch_get_main_queue(), ^{
                        app = launched;
                        error = failure;
                        done = YES;
                    });
                }];
            for (unsigned attempt = 0; !done && attempt < 150; ++attempt)
                [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.1]];
            /* Do not fall back if an asynchronous launch has already been
             * submitted: a second attempt could open a duplicate app. */
            if (!done || error || !app) {
                fprintf(stderr, "MacInfo: Launch Services failed: %s\n",
                        error.localizedDescription.UTF8String ?: "no launch completion");
                return 70;
            }
            return 0;
        }
    }
    return -1;
}
