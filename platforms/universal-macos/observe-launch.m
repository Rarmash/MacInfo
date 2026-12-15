#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#include <libproc.h>
#include <signal.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void tick(void) {
    [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:.1]];
}

static BOOL matches(pid_t pid, const char *want) {
    char image[PROC_PIDPATHINFO_MAXSIZE], normalized[PATH_MAX];
    return pid > 0 && proc_pidpath(pid, image, sizeof image) > 0
        && realpath(image, normalized) && strcmp(normalized, want) == 0;
}

static NSArray<NSNumber *> *payloads(const char *want) {
    int need = proc_listpids(PROC_ALL_PIDS, 0, NULL, 0);
    if (need <= 0) return @[];
    size_t bytes = (size_t)need + 4096;
    pid_t *pids = calloc(1, bytes);
    if (!pids) return @[];
    int count = proc_listpids(PROC_ALL_PIDS, 0, pids, (int)bytes) / (int)sizeof(pid_t);
    NSMutableArray *result = [NSMutableArray new];
    for (int i = 0; i < count; ++i)
        if (matches(pids[i], want)) [result addObject:@(pids[i])];
    free(pids);
    return result;
}

static NSRunningApplication *openApp(NSURL *url, BOOL interrupt) {
    __block BOOL done = NO;
    __block NSError *launchError;
    __block NSRunningApplication *app;
    NSWorkspaceOpenConfiguration *config = [NSWorkspaceOpenConfiguration configuration];
    config.activates = YES;
    config.allowsRunningApplicationSubstitution = NO;
    config.addsToRecentItems = NO;
    config.promptsUserIfNeeded = NO;
    config.createsNewApplicationInstance = NO;
    [NSWorkspace.sharedWorkspace openApplicationAtURL:url configuration:config
        completionHandler:^(NSRunningApplication *value, NSError *error) {
            dispatch_async(dispatch_get_main_queue(), ^{
                app = value;
                launchError = error;
                done = YES;
            });
        }];
    for (unsigned n = 0; !done && n < 150; ++n) tick();
    if (!done || launchError || !app) {
        fprintf(stderr, "%s: %s\n", interrupt ? "reopen" : "launch",
                launchError.localizedDescription.UTF8String ?: "no Launch Services completion");
        return nil;
    }
    printf("%s_pid=%d\n", interrupt ? "reopen" : "launch", app.processIdentifier);
    return app;
}

static NSUInteger windows(pid_t owner) {
    NSArray *rows = CFBridgingRelease(CGWindowListCopyWindowInfo(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID));
    NSUInteger n = 0;
    for (NSDictionary *row in rows) {
        if ([row[(__bridge NSString *)kCGWindowOwnerPID] intValue] != owner ||
            [row[(__bridge NSString *)kCGWindowLayer] intValue] != 0) continue;
        CGRect rect;
        CFDictionaryRef bounds = (__bridge CFDictionaryRef)row[(__bridge NSString *)kCGWindowBounds];
        if (bounds && CGRectMakeWithDictionaryRepresentation(bounds, &rect) &&
            rect.size.width >= 150 && rect.size.height >= 100) ++n;
    }
    return n;
}

static const char *display(NSString *value) { return value.UTF8String ?: "(none)"; }

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 3) return 2;
        char want[PATH_MAX];
        if (!realpath(argv[2], want) || access(want, X_OK) != 0) {
            fprintf(stderr, "expected helper executable not found\n");
            return 2;
        }
        NSURL *url = [NSURL fileURLWithPath:@(argv[1]) isDirectory:YES];
        if (payloads(want).count) {
            fprintf(stderr, "fixture is not cold; exact payload already running\n");
            return 2;
        }
        if (!NSWorkspace.sharedWorkspace.frontmostApplication) {
            fprintf(stderr, "no foreground application reported; GUI session not established\n");
            return 1;
        }
        NSRunningApplication *initial = openApp(url, NO);
        if (!initial) return 1;
        NSArray<NSNumber *> *seen = @[];
        for (unsigned n = 0; n < 150; ++n) {
            seen = payloads(want);
            if (seen.count) break;
            tick();
        }
        if (seen.count != 1) {
            fprintf(stderr, "cold launch produced %lu exact payload processes\n", (unsigned long)seen.count);
            for (NSNumber *item in seen) if (matches(item.intValue, want)) kill(item.intValue, SIGTERM);
            return 1;
        }
        pid_t pid = seen.firstObject.intValue;
        NSRunningApplication *app = [NSRunningApplication runningApplicationWithProcessIdentifier:pid];
        printf("payload_pid=%d\npayload_image=%s\nregistered_bundle=%s\nregistered_identifier=%s\nactivation_policy=%ld\n",
               pid, want, display(app.bundleURL.path), display(app.bundleIdentifier),
               (long)(app ? app.activationPolicy : -1));
        NSUInteger count = 0;
        BOOL active = NO;
        for (unsigned n = 0; n < 150 && matches(pid, want); ++n) {
            count = windows(pid);
            active = NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier == pid;
            if (count && active) break;
            tick();
        }
        printf("normal_onscreen_windows=%lu\nfrontmost=%s\n", (unsigned long)count, active ? "yes" : "no");

        NSRunningApplication *reopened = openApp(url, YES);
        /* The outer app is a short-lived trampoline. Its reported PID need
           not match across requests; the exact helper must remain unique. */
        BOOL stable = reopened != nil;
        for (unsigned n = 0; n < 20; ++n) {
            NSArray *existing = payloads(want);
            if (existing.count != 1 || [existing.firstObject intValue] != pid) stable = NO;
            tick();
        }
        printf("reopen_single_original_payload=%s\n", stable ? "yes" : "no");

        BOOL sent = [app terminate];
        for (unsigned n = 0; n < 150 && payloads(want).count; ++n) tick();
        NSArray<NSNumber *> *left = payloads(want);
        BOOL quit = sent && left.count == 0;
        for (NSNumber *item in left) if (matches(item.intValue, want)) kill(item.intValue, SIGTERM);
        printf("polite_quit=%s\n", quit ? "yes" : "no");
        return count && active && stable && quit ? 0 : 1;
    }
}
